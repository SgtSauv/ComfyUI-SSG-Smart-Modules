# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/routes.py
# Status: AIOHTTP REST API Handlers & Registration for /ssg/audition/* Endpoints.
# ==========================================================================

from __future__ import annotations

import asyncio
import os
from typing import List, Optional

from .batch_runner import get_audition_manager
from .constants import (
    CURATED_SEED_BANK,
    _SAFE_IMAGE_NAME_RE,
    _SAFE_SESSION_RE,
    get_audition_output_root,
    server,
    web,
)
from .discovery import _get_checkpoint_roots, discover_checkpoints
from .lora_parser import parse_lora_audition_profile
from .presets_and_prompts import translate_preset_for_family
from .quarantine import quarantine_checkpoints


_AUDITION_ROUTES_REGISTERED = False


def _opt_int(val) -> Optional[int]:
    try:
        return int(val) if val not in (None, "", 0, "0") else None
    except Exception:
        return None


def _opt_float(val) -> Optional[float]:
    try:
        return float(val) if val not in (None, "") else None
    except Exception:
        return None


async def _handle_audition_models(request):
    return web.json_response(await asyncio.to_thread(discover_checkpoints))


async def _handle_audition_lora_meta(request):
    lora_name = str(request.query.get("name") or "None").strip()
    nsfw_raw = str(request.query.get("nsfw") or "0").strip().lower()
    nsfw_enabled = nsfw_raw in ("1", "true", "yes", "on")
    data = await asyncio.to_thread(parse_lora_audition_profile, lora_name, nsfw_enabled)
    return web.json_response({"ok": True, **data})


async def _handle_audition_preview_prompt(request):
    preset_id = str(request.query.get("preset") or "").strip() or None
    family_key = str(request.query.get("family") or "illustrious").strip()
    medium_key = str(request.query.get("medium") or "raw").strip()
    nsfw_raw = str(request.query.get("nsfw") or "0").strip().lower()
    nsfw_enabled = nsfw_raw in ("1", "true", "yes", "on")
    lora_name = str(request.query.get("lora") or "None").strip()
    triggers: List[str] = []
    if lora_name and lora_name != "None":
        prof = await asyncio.to_thread(parse_lora_audition_profile, lora_name, nsfw_enabled)
        triggers = list(prof.get("triggers") or [])
    translated = translate_preset_for_family(
        preset_id=preset_id,
        family_key=family_key,
        nsfw_enabled=nsfw_enabled,
        medium_key=medium_key,
        lora_triggers=triggers,
    )
    return web.json_response({"ok": True, **translated})


async def _handle_audition_run(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"ok": False, "error": "Expected JSON object"}, status=400)

    nsfw_enabled = bool(body.get("nsfw_enabled", False))
    seed_locked = bool(body.get("seed_locked", True))
    raw_seed = body.get("seed")
    seed_val = int(raw_seed) if raw_seed not in (None, "") else CURATED_SEED_BANK[0]
    raw_str = body.get("lora_strength")
    lora_strength = _opt_float(raw_str)
    media = body.get("media") if isinstance(body.get("media"), list) else None

    res = get_audition_manager().start_run(
        models=body.get("models") if isinstance(body.get("models"), list) else [],
        lora_name=str(body.get("lora_name") or "None"),
        lora_strength=lora_strength,
        seed=seed_val,
        seed_locked=seed_locked,
        nsfw_enabled=nsfw_enabled,
        preset_id=str(body.get("preset_id") or "").strip() or None,
        media=media,
        positive_prompt=str(body.get("positive_prompt") or ""),
        negative_prompt=str(body.get("negative_prompt") or ""),
        width=_opt_int(body.get("width")),
        height=_opt_int(body.get("height")),
    )
    return web.json_response(res, status=200 if res.get("ok") else 400)


async def _handle_audition_stop(request):
    return web.json_response(get_audition_manager().stop_run())


async def _handle_audition_status(request):
    return web.json_response(get_audition_manager().get_status(include_sessions=True))


async def _handle_audition_sessions(request):
    sid = str(request.query.get("session") or "").strip()
    mgr = get_audition_manager()
    if sid:
        manifest = await asyncio.to_thread(mgr.load_session, sid)
        if manifest is None:
            return web.json_response({"ok": False, "error": "Session not found"}, status=404)
        return web.json_response({"ok": True, "session": manifest})
    return web.json_response({"ok": True, "sessions": await asyncio.to_thread(mgr.list_sessions)})


async def _handle_audition_image(request):
    sid = str(request.query.get("session") or "").strip()
    fname = str(request.query.get("file") or "").strip()
    if not _SAFE_SESSION_RE.match(sid) or not _SAFE_IMAGE_NAME_RE.match(fname):
        return web.Response(status=400, text="Invalid session or image filename")
    root = os.path.realpath(get_audition_output_root(create=False))
    target = os.path.realpath(os.path.join(root, sid, fname))
    try:
        in_root = os.path.commonpath([root, target]) == root
    except ValueError:
        in_root = False
    if not in_root or not os.path.isfile(target):
        return web.Response(status=404, text="Audition image not found")
    return web.FileResponse(target, headers={"Cache-Control": "no-store"})


ALLOWED_AUDITION_PREVIEW_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".mp4", ".webm", ".mov",
})


async def _handle_audition_preview(request):
    raw_path = str(request.query.get("path") or "").strip()
    if not raw_path or "\x00" in raw_path:
        return web.Response(status=400)
    target = os.path.realpath(raw_path)
    norm_target = os.path.normcase(target)
    allowed = False
    for root in _get_checkpoint_roots():
        norm_root = os.path.normcase(os.path.realpath(root))
        try:
            if os.path.commonpath([norm_root, norm_target]) == norm_root:
                allowed = True
                break
        except ValueError:
            continue
    if not allowed:
        return web.Response(status=403)
    if os.path.splitext(target)[1].lower() not in ALLOWED_AUDITION_PREVIEW_EXTS:
        return web.Response(status=403)
    if not os.path.isfile(target):
        return web.Response(status=404)
    return web.FileResponse(target)


async def _handle_audition_quarantine(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    models = body.get("models") if isinstance(body, dict) and isinstance(body.get("models"), list) else []
    res = await asyncio.to_thread(quarantine_checkpoints, models)
    if res.get("quarantined_models"):
        get_audition_manager().mark_quarantined(res["quarantined_models"])
    return web.json_response(res, status=200 if res.get("ok") else 400)


def register_audition_routes(router=None, force: bool = False) -> bool:
    global _AUDITION_ROUTES_REGISTERED
    if _AUDITION_ROUTES_REGISTERED and not force and router is None:
        return True
    if web is None:
        return False
    if router is None:
        if server is None or getattr(server, "PromptServer", None) is None:
            return False
        inst = getattr(server.PromptServer, "instance", None)
        if inst is None or getattr(inst, "app", None) is None:
            return False
        router = inst.app.router
    if getattr(router, "_ssg_audition_routes_bound", False) and not force:
        return True

    router.add_get("/ssg/audition/models", _handle_audition_models)
    router.add_get("/ssg/audition/lora_meta", _handle_audition_lora_meta)
    router.add_get("/ssg/audition/preview_prompt", _handle_audition_preview_prompt)
    router.add_post("/ssg/audition/run", _handle_audition_run)
    router.add_post("/ssg/audition/stop", _handle_audition_stop)
    router.add_get("/ssg/audition/status", _handle_audition_status)
    router.add_get("/ssg/audition/sessions", _handle_audition_sessions)
    router.add_get("/ssg/audition/image", _handle_audition_image)
    router.add_get("/ssg/audition/preview", _handle_audition_preview)
    router.add_post("/ssg/audition/quarantine", _handle_audition_quarantine)
    try:
        setattr(router, "_ssg_audition_routes_bound", True)
    except Exception:
        pass
    _AUDITION_ROUTES_REGISTERED = True
    return True
