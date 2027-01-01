# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/http_routes.py
# Status: AIOHTTP route handlers for /ssg/assistant/* endpoints.
# ==========================================================================

from __future__ import annotations

import asyncio
import base64
from typing import Any, Callable

try:
    from ssg_prompt_core import parse_bus_lane
except ImportError:
    from data.core.ssg_prompt_core import parse_bus_lane

try:
    from ..assistant_asset_index import get_asset_index
except ImportError:
    try:
        from modules.assistant_asset_index import get_asset_index
    except ImportError:
        get_asset_index = None

from .assistant_helpers import (
    RECOMMENDED_OLLAMA_MODEL,
    AssistantMarkdownLogger,
    collect_expected_lora_triggers,
    load_catfishin_chip_catalog,
    load_lip_service_chip_catalog,
)
from .mobile_voice_ui import build_mobile_voice_relay_html
from .ollama_client import OllamaCpuClient, VoiceBridgeClient, url_origin, validate_http_endpoint_url
from .pilot_tools import PilotToolExecutor, get_active_pilot_tool_schemas
from .prompt_compiler_engine import compile_prompt_bundle
from .prompt_translator import PromptTranslator
from .ref_sheet_engine import RefSheetHelper, get_ref_sheets_root


_MASKED_SECRET_CHARS = frozenset(("•", "*", "●"))


def _is_masked_or_empty_secret(val: Any) -> bool:
    clean = str(val or "").strip()
    if not clean:
        return True
    return all(ch in _MASKED_SECRET_CHARS for ch in clean)


def _resolve_origin_matched_voice_key(
    request_url: str,
    saved_url: str,
    saved_key: str,
    explicit_key: Any = None,
    has_explicit_key: bool = False,
) -> str:
    """
    Returns an explicit non-empty/non-masked API key if provided, otherwise
    attaches the saved voice_api_key ONLY when request_url origin
    (scheme, hostname, effective port) matches the saved voice_server_url origin.
    """
    if has_explicit_key and not _is_masked_or_empty_secret(explicit_key):
        return str(explicit_key).strip()
    if not saved_key:
        return ""
    req_origin = url_origin(request_url)
    saved_origin = url_origin(saved_url)
    if req_origin is not None and saved_origin is not None and req_origin == saved_origin:
        return saved_key
    return ""


def bind_assistant_routes(
    router: Any,
    *,
    web_mod: Any,
    get_supervisor: Callable[[], Any],
) -> None:
    """Binds all /ssg/assistant/* HTTP handlers onto the provided aiohttp router."""
    web = web_mod
    get_assistant_supervisor = get_supervisor

    async def handle_get_state(request):
        lane = parse_bus_lane(request.query.get("lane", "1"), default=1)
        return web.json_response(
            get_assistant_supervisor().get_state_payload(lane=lane, request=request),
            headers={"Cache-Control": "no-store"},
        )

    async def handle_post_state(request):
        try:
            data = await request.json()
        except Exception:
            data = {}
        return web.json_response(
            get_assistant_supervisor().update_config(data if isinstance(data, dict) else {}),
            headers={"Cache-Control": "no-store"},
        )

    async def handle_list_ollama_models(request):
        cfg = get_assistant_supervisor().get_config()
        if "url" in request.query:
            url = str(request.query.get("url") or "").strip()
            if not url:
                return web.json_response({"reachable": False, "models": [], "error": "No URL configured"})
        else:
            url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip()
        try:
            url = validate_http_endpoint_url(url)
        except ValueError as exc:
            return web.json_response({"reachable": False, "models": [], "error": str(exc)}, status=400)
        return web.json_response(await asyncio.to_thread(OllamaCpuClient.list_models, ollama_url=url))

    async def handle_ping_ollama(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        sup = get_assistant_supervisor()
        cfg = sup.get_config()
        is_remote = bool(body.get("is_remote") or str(body.get("host") or "").strip().lower() in ("cloud", "remote"))
        if "ollama_url" in body:
            target_url = str(body.get("ollama_url") or "").strip()
        else:
            target_url = str(cfg.get("remote_ollama_url") or "").strip() if is_remote else str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip()
        if target_url:
            try:
                target_url = validate_http_endpoint_url(target_url)
            except ValueError as exc:
                return web.json_response({"ok": False, "reachable": False, "error": str(exc), "message": str(exc), "models": []}, status=400)
        if "ollama_model" in body:
            target_model = str(body.get("ollama_model") or "").strip()
        else:
            target_model = (
                str(cfg.get("remote_design_model") or cfg.get("remote_ollama_model") or "").strip()
                if is_remote
                else str(cfg.get("ollama_model") or RECOMMENDED_OLLAMA_MODEL).strip()
            )
        res = await asyncio.to_thread(
            OllamaCpuClient.ping_model,
            ollama_url=target_url,
            model_name=target_model,
            ram_sweep=bool(body.get("ram_sweep_enabled", cfg.get("ram_sweep_enabled", True))),
            cpu_thread_mode=str(body.get("cpu_thread_mode") or cfg.get("cpu_thread_mode") or "physical"),
            is_remote=is_remote,
        )
        if res.get("ok"):
            if is_remote and hasattr(sup, "clear_remote_fallback"):
                sup.clear_remote_fallback()
            mode_note = "Remote" if is_remote else f"Local CPU, num_gpu=0, num_thread={res.get('num_thread')}"
            sup.emit_event(
                "OLLAMA",
                f"Ping OK ({mode_note}): {res.get('model') or target_url} ({res.get('latency_ms')}ms).",
                write_log=False,
            )
        return web.json_response(res)

    async def handle_pull_ollama_model(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        sup = get_assistant_supervisor()
        cfg = sup.get_config()
        url = str(body.get("ollama_url") or cfg.get("ollama_url") or "http://127.0.0.1:11434").strip()
        try:
            url = validate_http_endpoint_url(url)
        except ValueError as exc:
            return web.json_response({"ok": False, "model": "", "error": str(exc), "message": str(exc), "models": []}, status=400)
        model = str(body.get("model") or body.get("ollama_model") or RECOMMENDED_OLLAMA_MODEL).strip() or RECOMMENDED_OLLAMA_MODEL
        set_default = bool(body.get("set_default", True))
        target_field = str(body.get("target_field") or "ollama_model").strip()
        if target_field not in ("ollama_model", "design_model", "remote_ollama_model", "remote_design_model"):
            target_field = "ollama_model"
        sup.emit_event("OLLAMA", f"Pulling '{model}' from Ollama registry ({url})...", banner=f"PULLING {model.upper()}...", level="inspect", write_log=False)
        res = await asyncio.to_thread(OllamaCpuClient.pull_model, ollama_url=url, model_name=model)
        if res.get("ok"):
            if set_default:
                sup.update_config({target_field: model}, persist=True)
            sup.emit_event("OLLAMA", f"Model '{model}' ready ({res.get('latency_ms')}ms).", banner=sup._compute_idle_banner()[0], level="armed", write_log=False)
        else:
            sup.emit_event("OLLAMA", f"Pull failed for '{model}': {res.get('error')}", banner=sup._compute_idle_banner()[0], level="warn", write_log=False)
        return web.json_response(res, status=200 if res.get("ok") else 502)

    async def handle_copilot_chat(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400, headers={"Cache-Control": "no-store"})
        msg = str((body or {}).get("message") or "").strip()
        if not msg:
            return web.json_response({"ok": False, "error": "Empty message"}, status=400, headers={"Cache-Control": "no-store"})
        res = await asyncio.to_thread(
            get_assistant_supervisor().copilot_chat,
            history=(body or {}).get("history") or [],
            user_message=msg,
            include_bus=bool((body or {}).get("include_bus", True)),
            lane=parse_bus_lane((body or {}).get("lane", "1"), default=1),
            source=str((body or {}).get("source") or "copilot"),
            graph_context=(body or {}).get("graph_context") if isinstance((body or {}).get("graph_context"), dict) else None,
            force_small=bool((body or {}).get("force_small", False)),
        )
        return web.json_response(res, headers={"Cache-Control": "no-store"})

    async def handle_audit_prompt(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        return web.json_response(get_assistant_supervisor().audit_or_enhance_prompt(
            lane=parse_bus_lane((body or {}).get("lane", "1"), default=1),
            positive_prompt=(body or {}).get("positive_prompt"),
            regional_prompts=(body or {}).get("regional_prompts"),
            force_mode=(body or {}).get("mode"),
        ))

    async def handle_report_error(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        return web.json_response(get_assistant_supervisor().capture_workflow_error(
            node_id=str((body or {}).get("node_id") or ""),
            node_title=str((body or {}).get("node_title") or (body or {}).get("node_type") or ""),
            message=str((body or {}).get("message") or (body or {}).get("exception_message") or ""),
            tb_text=str((body or {}).get("traceback") or ""),
            source=str((body or {}).get("source") or "comfyui_ws"),
            lane=parse_bus_lane((body or {}).get("lane", "1"), default=1),
        ))

    async def handle_list_logs(request):
        return web.json_response(AssistantMarkdownLogger.list_logs())

    async def handle_read_log(request):
        rel = str(request.query.get("path") or "").strip()
        content = AssistantMarkdownLogger.read_log(rel)
        if content is None:
            return web.json_response({"error": "Log file not found"}, status=404)
        return web.json_response({"path": rel, "content": content})

    async def handle_clear_logs(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        return web.json_response({"status": "ok", "removed": AssistantMarkdownLogger.clear_logs(rel_path=(body or {}).get("path"))})

    async def handle_voice_relay_page(request):
        return web.Response(
            text=build_mobile_voice_relay_html(),
            content_type="text/html",
            charset="utf-8",
            headers={"Cache-Control": "no-store"},
        )

    async def handle_pipeline_command(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400, headers={"Cache-Control": "no-store"})
        cmd = str((body or {}).get("command") or (body or {}).get("text") or "").strip()
        if not cmd:
            return web.json_response({"ok": False, "matched": False, "error": "Empty command"}, status=400, headers={"Cache-Control": "no-store"})
        res = await asyncio.to_thread(
            get_assistant_supervisor().execute_pipeline_command,
            command_text=cmd,
            lane=parse_bus_lane((body or {}).get("lane", "1"), default=1),
            source=str((body or {}).get("source") or "copilot"),
            graph_context=(body or {}).get("graph_context") if isinstance((body or {}).get("graph_context"), dict) else {},
            allow_prompt_overwrite=bool((body or {}).get("allow_prompt_overwrite", False)),
            broadcast=(body or {}).get("broadcast"),
        )
        return web.json_response(res, headers={"Cache-Control": "no-store"})

    async def handle_command_ack(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        msg = str((body or {}).get("message") or "Desktop graph command applied.").strip()
        lane = parse_bus_lane((body or {}).get("lane", "1"), default=1)
        get_assistant_supervisor().emit_event("APPLIED", msg, lane=lane, write_log=True)
        return web.json_response({"ok": True})

    async def handle_voice_tts(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
        body = body if isinstance(body, dict) else {}
        cfg = get_assistant_supervisor().get_config()
        text = str(body.get("text") or "").strip()
        provider = str(body.get("voice_provider") or cfg.get("voice_provider") or "browser").strip()
        saved_url = str(cfg.get("voice_server_url") or "").strip()
        url = str(body.get("voice_server_url") if "voice_server_url" in body else saved_url).strip()
        if provider != "browser" and url:
            try:
                url = validate_http_endpoint_url(url)
            except ValueError as exc:
                return web.json_response({"ok": False, "provider": provider, "error": str(exc)}, status=400)
        voice_name = str(body.get("voice_name") or cfg.get("voice_name") or "alloy").strip()
        saved_key = str(cfg.get("voice_api_key") or "").strip()
        api_key = _resolve_origin_matched_voice_key(
            request_url=url,
            saved_url=saved_url,
            saved_key=saved_key,
            explicit_key=body.get("voice_api_key"),
            has_explicit_key="voice_api_key" in body,
        )
        ok, audio_bytes, ctype, meta = await asyncio.to_thread(
            VoiceBridgeClient.synthesize_tts,
            text=text, provider=provider, url=url, voice_name=voice_name, api_key=api_key,
        )
        if ok and audio_bytes:
            return web.Response(body=audio_bytes, content_type=ctype.split(";")[0].strip())
        return web.json_response(meta, status=200 if ok else 502)

    MAX_VOICE_STT_BYTES = 25 * 1024 * 1024  # 25 MB

    async def handle_voice_stt(request):
        cfg = get_assistant_supervisor().get_config()
        provider = str(cfg.get("voice_provider") or "browser").strip()
        saved_url = str(cfg.get("voice_server_url") or "").strip()
        url = saved_url
        saved_key = str(cfg.get("voice_api_key") or "").strip()
        audio_bytes, filename, mime_type = b"", "voice.webm", "audio/webm"
        ctype = str(request.content_type or "").lower()
        if "multipart/" in ctype:
            reader = await request.multipart()
            while True:
                part = await reader.next()
                if part is None:
                    break
                if part.name in ("file", "audio"):
                    filename = part.filename or filename
                    mime_type = part.headers.get("Content-Type") or mime_type
                    chunks = bytearray()
                    while True:
                        chunk = await part.read_chunk(1048576)
                        if not chunk:
                            break
                        if len(chunks) + len(chunk) > MAX_VOICE_STT_BYTES:
                            return web.json_response(
                                {
                                    "ok": False,
                                    "text": "",
                                    "provider": provider,
                                    "error": "Uploaded audio exceeds maximum allowed size (25 MB).",
                                },
                                status=413,
                            )
                        chunks.extend(chunk)
                    audio_bytes = bytes(chunks)
                elif part.name == "voice_provider":
                    provider = (await part.text()).strip() or provider
                elif part.name == "voice_server_url":
                    url = (await part.text()).strip() or url
        else:
            try:
                body = await request.json()
            except Exception:
                body = {}
            body = body if isinstance(body, dict) else {}
            b64 = str(body.get("audio_b64") or "").strip()
            if b64:
                max_b64_len = ((MAX_VOICE_STT_BYTES + 2) // 3) * 4 + 64
                if len(b64) > max_b64_len:
                    return web.json_response(
                        {
                            "ok": False,
                            "text": "",
                            "provider": provider,
                            "error": "Uploaded audio exceeds maximum allowed size (25 MB).",
                        },
                        status=413,
                    )
                try:
                    audio_bytes = base64.b64decode(b64)
                except Exception:
                    audio_bytes = b""
                if len(audio_bytes) > MAX_VOICE_STT_BYTES:
                    return web.json_response(
                        {
                            "ok": False,
                            "text": "",
                            "provider": provider,
                            "error": "Uploaded audio exceeds maximum allowed size (25 MB).",
                        },
                        status=413,
                    )
            filename = str(body.get("filename") or filename)
            mime_type = str(body.get("mime_type") or mime_type)
            provider = str(body.get("voice_provider") or provider)
            url = str(body.get("voice_server_url") or url).strip()
        if provider != "browser" and url:
            try:
                url = validate_http_endpoint_url(url)
            except ValueError as exc:
                return web.json_response({"ok": False, "text": "", "provider": provider, "error": str(exc)}, status=400)
        api_key = _resolve_origin_matched_voice_key(
            request_url=url,
            saved_url=saved_url,
            saved_key=saved_key,
        )
        return web.json_response(await asyncio.to_thread(
            VoiceBridgeClient.transcribe_stt,
            audio_bytes=audio_bytes, filename=filename, mime_type=mime_type,
            provider=provider, url=url, api_key=api_key,
        ))

    async def handle_voice_ping(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        cfg = get_assistant_supervisor().get_config()
        provider = str(body.get("voice_provider") or cfg.get("voice_provider") or "browser").strip()
        saved_url = str(cfg.get("voice_server_url") or "").strip()
        url = str(body.get("voice_server_url") if "voice_server_url" in body else saved_url).strip()
        if provider != "browser" and url:
            try:
                url = validate_http_endpoint_url(url)
            except ValueError as exc:
                return web.json_response({"ok": False, "provider": provider, "url": url, "latency_ms": 0.0, "message": str(exc)}, status=400)
        saved_key = str(cfg.get("voice_api_key") or "").strip()
        api_key = _resolve_origin_matched_voice_key(
            request_url=url,
            saved_url=saved_url,
            saved_key=saved_key,
            explicit_key=body.get("voice_api_key"),
            has_explicit_key="voice_api_key" in body,
        )
        res = await asyncio.to_thread(
            VoiceBridgeClient.ping,
            provider=provider,
            url=url,
            api_key=api_key,
        )
        return web.json_response(res)

    async def handle_list_ref_sheets(request):
        return web.json_response({"root": get_ref_sheets_root(create=False), "sets": RefSheetHelper.list_ref_sheets()})

    async def handle_load_ref_sheet_copycat(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        raw_total = (body or {}).get("total_angles")
        try:
            slot_start = int((body or {}).get("slot_start", 1) or 1)
        except Exception:
            slot_start = 1
        try:
            total_angles = int(raw_total) if raw_total is not None else None
        except Exception:
            total_angles = None
        res = RefSheetHelper.load_into_copycat(
            folder=str((body or {}).get("folder") or ""),
            slot_start=slot_start,
            family_key=str((body or {}).get("family_key") or ""),
            lane=parse_bus_lane((body or {}).get("lane", "1"), default=1),
            require_ready=bool((body or {}).get("require_ready", False)),
            total_angles=total_angles,
        )
        status_code = 200 if (res.get("ok") or res.get("skipped") or res.get("waiting")) else 400
        return web.json_response(res, status=status_code)

    async def handle_index_status(request):
        idx = get_asset_index() if callable(get_asset_index) else None
        return web.json_response(idx.get_stats() if idx is not None else {"total": 0, "scanning": False, "by_type": {}})

    async def handle_index_refresh(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        idx = get_asset_index() if callable(get_asset_index) else None
        if idx is None:
            return web.json_response({"ok": False, "error": "Asset index module unavailable"}, status=500)
        stats = await asyncio.to_thread(idx.delta_scan, None, bool((body or {}).get("force_full", False)))
        sup = get_assistant_supervisor()
        sup.emit_event(
            "INDEX",
            f"Asset index refreshed: {stats.get('total', 0)} files (+{stats.get('added', 0)} added, ~{stats.get('updated', 0)} updated, {stats.get('skipped', 0)} skipped) in {stats.get('elapsed_ms', 0)}ms.",
            write_log=False,
        )
        sup._broadcast_state()
        return web.json_response(stats)

    async def handle_index_search(request):
        idx = get_asset_index() if callable(get_asset_index) else None
        if idx is None:
            return web.json_response({"ok": False, "matches": [], "error": "Asset index unavailable"}, status=500)
        if request.method == "POST":
            try:
                body = await request.json()
            except Exception:
                body = {}
            body = body if isinstance(body, dict) else {}
            q, atype, fam = str(body.get("query") or ""), str(body.get("asset_type") or "all"), str(body.get("family") or "")
            try:
                lim = max(1, min(100, int(body.get("limit") or 10)))
            except Exception:
                lim = 10
        else:
            q, atype, fam = str(request.query.get("q") or request.query.get("query") or ""), str(request.query.get("asset_type") or request.query.get("type") or "all"), str(request.query.get("family") or "")
            try:
                lim = max(1, min(100, int(request.query.get("limit") or 10)))
            except Exception:
                lim = 10
        matches = idx.search(query=q, asset_type=atype, family=fam, limit=lim)
        return web.json_response({"ok": True, "query": q, "asset_type": atype, "family": fam, "count": len(matches), "matches": matches})

    async def handle_translate_prompt(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
        sup = get_assistant_supervisor()
        lane = parse_bus_lane((body or {}).get("lane", "1"), default=1)
        snap = sup.get_bus_snapshot(lane=lane)
        g_trigs, _ = collect_expected_lora_triggers(snap)
        res = await asyncio.to_thread(
            PromptTranslator.translate_or_expand,
            text=str((body or {}).get("text") or (body or {}).get("prompt") or ""),
            family_key=str((body or {}).get("family_key") or snap.get("family_key") or ""),
            dialect=str((body or {}).get("dialect") or snap.get("dialect") or ""),
            mode=str((body or {}).get("mode") or "auto"),
            preserve_triggers=list((body or {}).get("preserve_triggers") or []) + g_trigs,
            supervisor=sup,
            use_llm=bool((body or {}).get("use_llm", True)),
        )
        return web.json_response(res, status=200 if res.get("ok") else 400)

    async def handle_list_pilot_tools(request):
        sup = get_assistant_supervisor()
        mode_q = str(request.query.get("mode") or "").strip().lower()
        if mode_q in ("design", "run"):
            is_design = (mode_q == "design")
        else:
            is_design = sup.is_design_mode_active(sup.get_config())
        tools = get_active_pilot_tool_schemas(is_design_mode=is_design)
        return web.json_response({"ok": True, "mode": "design" if is_design else "run", "count": len(tools), "tools": tools})

    async def handle_run_pilot_tool(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
        tname = str((body or {}).get("tool") or (body or {}).get("name") or "").strip()
        targs = (body or {}).get("args") if isinstance((body or {}).get("args"), dict) else ((body or {}).get("arguments") if isinstance((body or {}).get("arguments"), dict) else {})
        lane = parse_bus_lane((body or {}).get("lane", "1"), default=1)
        gctx = (body or {}).get("graph_context") if isinstance((body or {}).get("graph_context"), dict) else {}
        res = await asyncio.to_thread(PilotToolExecutor.execute_tool, name=tname, args=targs, supervisor=get_assistant_supervisor(), lane=lane, graph_context=gctx)
        return web.json_response(res, status=200 if res.get("ok") else 400)

    async def handle_assistant_mode(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        sup = get_assistant_supervisor()
        body_dict = body if isinstance(body, dict) else {}
        action_val = str(body_dict.get("action") or "").strip().lower()
        if bool(body_dict.get("queue_swap", False)) or action_val == "queue_auto_swap":
            return web.json_response(await asyncio.to_thread(sup.handle_queue_auto_swap))
        if bool(body_dict.get("idle_recover", False)):
            return web.json_response(await asyncio.to_thread(sup.handle_comfy_idle, str(body_dict.get("reason") or "api_idle")))
        res = await asyncio.to_thread(sup.set_assistant_mode, str(body_dict.get("mode") or "run").strip().lower(), str(body_dict.get("reason") or "api"))
        return web.json_response(res, status=200 if res.get("ok") else 400)

    async def handle_assistant_idle(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        reason = str((body or {}).get("reason") or "comfyui_idle").strip() or "comfyui_idle"
        check_queue = bool((body or {}).get("check_queue", False))
        sup = get_assistant_supervisor()
        if check_queue:
            return web.json_response(await asyncio.to_thread(sup.reconcile_queue_idle_bounce_back, reason))
        return web.json_response(await asyncio.to_thread(sup.handle_comfy_idle, reason))

    async def handle_lip_service_chips(request):
        return web.json_response({"ok": True, **load_lip_service_chip_catalog()})

    async def handle_catfishin_chips(request):
        sup = get_assistant_supervisor()
        is_design = sup.is_design_mode_active(sup.get_config())
        return web.json_response({"ok": True, "design_mode_active": is_design, **load_catfishin_chip_catalog()})

    async def handle_snapshot_restore(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        res = get_assistant_supervisor().restore_command_config_snapshot(
            snapshot_id=(body or {}).get("snapshot_id"),
            clear_only=bool((body or {}).get("clear_only", False)),
        )
        return web.json_response(res, headers={"Cache-Control": "no-store"})

    async def handle_diagnose_generation(request):
        if request.method == "POST":
            try:
                body = await request.json()
            except Exception:
                body = {}
            lane = parse_bus_lane((body or {}).get("lane", "1"), default=1)
            gctx = (body or {}).get("graph_context") if isinstance((body or {}).get("graph_context"), dict) else {}
            allow_online = bool((body or {}).get("allow_online", True))
            focus = str((body or {}).get("focus") or "")
        else:
            lane = parse_bus_lane(request.query.get("lane", "1"), default=1)
            gctx = {}
            allow_online = str(request.query.get("allow_online", "true")).strip().lower() not in ("0", "false", "no")
            focus = str(request.query.get("focus") or "")
        try:
            from ..assistant_design_tools import diagnose_generation
        except ImportError:
            from modules.assistant_design_tools import diagnose_generation
        res = await asyncio.to_thread(
            diagnose_generation,
            supervisor=get_assistant_supervisor(),
            lane=lane,
            graph_context=gctx,
            allow_online=allow_online,
            focus=focus,
        )
        return web.json_response(res, headers={"Cache-Control": "no-store"})

    async def handle_undo_edit(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        lane_raw = (body or {}).get("lane")
        lane_val = parse_bus_lane(lane_raw, default=1) if lane_raw is not None else None
        res = get_assistant_supervisor().pop_edit_undo_snapshot(lane=lane_val, apply_to_bus=True)
        return web.json_response(res, headers={"Cache-Control": "no-store"})

    async def handle_compile_prompt(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400, headers={"Cache-Control": "no-store"})
        sup = get_assistant_supervisor()
        lane = parse_bus_lane((body or {}).get("lane", "1"), default=1)
        snap = sup.get_bus_snapshot(lane=lane)
        res = compile_prompt_bundle(
            positive_text=str((body or {}).get("positive") or (body or {}).get("text") or ""),
            negative_text=(body or {}).get("negative"),
            regional_prompts=(body or {}).get("regional") if isinstance((body or {}).get("regional"), dict) else None,
            family_key=str((body or {}).get("family_key") or ""),
            dialect_hint=str((body or {}).get("dialect") or ""),
            lane=lane,
            bus_snap=snap,
            graph_context=(body or {}).get("graph_context") if isinstance((body or {}).get("graph_context"), dict) else {},
            existing_selectors=(body or {}).get("existing_selectors") if isinstance((body or {}).get("existing_selectors"), dict) else None,
            replace_selectors=bool((body or {}).get("replace_selectors", False)),
            force_overwrite=bool((body or {}).get("force_overwrite", False)),
            auto_quality=bool((body or {}).get("auto_quality", False)),
            apply_to_bus=bool((body or {}).get("apply_to_bus", False)),
        )
        return web.json_response(res, status=200 if res.get("ok") else 409, headers={"Cache-Control": "no-store"})

    router.add_get("/ssg/assistant/state", handle_get_state)
    router.add_post("/ssg/assistant/undo", handle_undo_edit)
    router.add_post("/ssg/assistant/compile_prompt", handle_compile_prompt)
    router.add_post("/ssg/assistant/state", handle_post_state)
    router.add_get("/ssg/assistant/diagnose", handle_diagnose_generation)
    router.add_post("/ssg/assistant/diagnose", handle_diagnose_generation)
    router.add_post("/ssg/assistant/snapshot/restore", handle_snapshot_restore)
    router.add_get("/ssg/assistant/ollama/models", handle_list_ollama_models)
    router.add_post("/ssg/assistant/ollama/ping", handle_ping_ollama)
    router.add_post("/ssg/assistant/pull_model", handle_pull_ollama_model)
    router.add_post("/ssg/assistant/chat", handle_copilot_chat)
    router.add_post("/ssg/assistant/command", handle_pipeline_command)
    router.add_post("/ssg/assistant/command_ack", handle_command_ack)
    router.add_post("/ssg/assistant/audit_prompt", handle_audit_prompt)
    router.add_post("/ssg/assistant/translate_prompt", handle_translate_prompt)
    router.add_get("/ssg/assistant/tools", handle_list_pilot_tools)
    router.add_post("/ssg/assistant/tool", handle_run_pilot_tool)
    router.add_post("/ssg/assistant/mode", handle_assistant_mode)
    router.add_post("/ssg/assistant/idle", handle_assistant_idle)
    router.add_get("/ssg/assistant/chips/lip_service", handle_lip_service_chips)
    router.add_get("/ssg/assistant/chips/catfishin", handle_catfishin_chips)
    router.add_get("/ssg/assistant/index/status", handle_index_status)
    router.add_post("/ssg/assistant/index/refresh", handle_index_refresh)
    router.add_get("/ssg/assistant/index/search", handle_index_search)
    router.add_post("/ssg/assistant/index/search", handle_index_search)
    router.add_post("/ssg/assistant/report_error", handle_report_error)
    router.add_get("/ssg/assistant/logs", handle_list_logs)
    router.add_get("/ssg/assistant/logs/read", handle_read_log)
    router.add_post("/ssg/assistant/logs/clear", handle_clear_logs)
    router.add_get("/ssg/assistant/voice", handle_voice_relay_page)
    router.add_get("/ssg/assistant/voice/", handle_voice_relay_page)
    router.add_post("/ssg/assistant/tts", handle_voice_tts)
    router.add_post("/ssg/assistant/stt", handle_voice_stt)
    router.add_post("/ssg/assistant/voice/ping", handle_voice_ping)
    async def handle_copycat_test_pending(request):
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        lane = parse_bus_lane(body.get("bus_lane") or body.get("lane") or "1", default=1)
        family_key = str(body.get("family_key") or "").strip()
        character_lora_name = str(body.get("character_lora_name") or "").strip()
        character_name = str(body.get("character_name") or "").strip()
        get_assistant_supervisor().set_pending_interaction({
            "kind": "pending_copycat_test",
            "lane": lane,
            "bus_lane": lane,
            "family_key": family_key,
            "character_lora_name": character_lora_name,
            "character_name": character_name,
        })
        return web.json_response({"ok": True, "kind": "pending_copycat_test", "lane": lane})

    router.add_get("/ssg/assistant/ref_sheets", handle_list_ref_sheets)
    router.add_post("/ssg/assistant/ref_sheets/load_copycat", handle_load_ref_sheet_copycat)
    router.add_post("/ssg/assistant/ref_sheets/copycat_test_pending", handle_copycat_test_pending)
