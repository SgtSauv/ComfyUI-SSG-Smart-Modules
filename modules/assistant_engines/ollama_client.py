# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/ollama_client.py
# Status: Zero-VRAM CPU/System-RAM Ollama HTTP client & two-way Voice Bridge.
# ==========================================================================

from __future__ import annotations

import base64
import gc
import ipaddress
import json
import os
import socket
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlsplit

from .assistant_helpers import (
    RECOMMENDED_OLLAMA_MODEL,
    VRAM_HARD_CUTOFF_PCT,
    _VLM_MODEL_HINTS,
    get_live_vram_usage_pct,
)

# ==========================================================================
# 1B. ENDPOINT URL VALIDATION (HTTP/HTTPS + CLOUD METADATA SSRF GUARD)
# ==========================================================================

_BLOCKED_METADATA_HOSTS = frozenset({
    "metadata.google.internal",
    "metadata.goog",
    "metadata.azure.internal",
    "instance-data",
})

_BLOCKED_METADATA_IPS = frozenset({
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("169.254.170.2"),
    ipaddress.ip_address("169.254.169.253"),
    ipaddress.ip_address("100.100.100.200"),
    ipaddress.ip_address("fd00:ec2::254"),
})


def _is_blocked_metadata_ip(ip_obj: ipaddress._BaseAddress) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped
    return ip_obj in _BLOCKED_METADATA_IPS or bool(ip_obj.is_link_local)


def url_origin(url: str) -> Optional[Tuple[str, str, int]]:
    """Returns normalized (scheme, hostname, effective_port) for http(s) URLs, else None."""
    clean = str(url or "").strip()
    if not clean:
        return None
    try:
        parsed = urlsplit(clean)
        port = parsed.port
    except Exception:
        return None
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if scheme not in ("http", "https") or not host:
        return None
    if port is None:
        port = 443 if scheme == "https" else 80
    return (scheme, host, port)


def validate_http_endpoint_url(url: str, *, allow_empty: bool = False) -> str:
    """
    Validates an Ollama or Voice endpoint URL:
      - Requires explicit http:// or https:// scheme.
      - Allows loopback (127.0.0.1, localhost), private LAN, and Tailscale ranges.
      - Blocks cloud metadata / link-local endpoints (169.254.x.x, fe80::/10, metadata.google.internal, etc.).
    Returns normalized URL without trailing slash, or raises ValueError.
    """
    clean = str(url or "").strip().rstrip("/")
    if not clean:
        if allow_empty:
            return ""
        raise ValueError("Endpoint URL is empty.")
    try:
        parsed = urlsplit(clean)
        _ = parsed.port
    except Exception as exc:
        raise ValueError(f"Invalid endpoint URL: {exc}") from exc
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise ValueError("Endpoint URL must use http:// or https://.")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("Endpoint URL is missing a hostname.")
    if host in _BLOCKED_METADATA_HOSTS:
        raise ValueError(f"Blocked metadata endpoint host: {host}")
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None:
        if _is_blocked_metadata_ip(ip_obj):
            raise ValueError(f"Blocked metadata or link-local IP address: {host}")
    else:
        try:
            infos = socket.getaddrinfo(host, None)
        except OSError:
            infos = []
        for info in infos:
            addr = info[4][0] if info and len(info) > 4 and info[4] else ""
            if not addr:
                continue
            try:
                resolved_ip = ipaddress.ip_address(addr.split("%", 1)[0])
            except ValueError:
                continue
            if _is_blocked_metadata_ip(resolved_ip):
                raise ValueError(f"Blocked host resolving to metadata or link-local IP: {host}")
    return clean


class _SafeEndpointRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-validates every HTTP redirect target against SSRF guards and strips Authorization cross-origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved_url = urljoin(req.full_url, str(newurl or "").strip())
        try:
            validate_http_endpoint_url(resolved_url)
        except ValueError as exc:
            raise urllib.error.HTTPError(
                resolved_url, code, f"Blocked unsafe redirect target: {exc}", headers, fp
            )
        new_req = super().redirect_request(req, fp, code, msg, headers, resolved_url)
        if new_req is None:
            return None
        try:
            validate_http_endpoint_url(new_req.full_url)
        except ValueError as exc:
            raise urllib.error.HTTPError(
                new_req.full_url, code, f"Blocked unsafe redirect target: {exc}", headers, fp
            )
        old_origin = url_origin(req.full_url)
        new_origin = url_origin(new_req.full_url)
        if new_origin is None:
            raise urllib.error.HTTPError(
                new_req.full_url, code, f"Blocked redirect to unsupported URL scheme: {new_req.full_url}", headers, fp
            )
        if old_origin != new_origin:
            for hdr_dict in (new_req.headers, new_req.unredirected_hdrs):
                for key in list(hdr_dict.keys()):
                    if key.lower() == "authorization":
                        hdr_dict.pop(key, None)
        return new_req


def build_safe_endpoint_opener():
    """Builds a urllib opener that re-validates redirect targets and strips Authorization cross-origin."""
    return urllib.request.build_opener(_SafeEndpointRedirectHandler())


def _safe_urlopen(req: urllib.request.Request, timeout: float):
    """Opens an outbound HTTP(S) request using the SSRF-guarded, auth-stripping opener."""
    return build_safe_endpoint_opener().open(req, timeout=timeout)


# ==========================================================================
# 2. ZERO-VRAM CPU / SYSTEM-RAM OLLAMA CLIENT
# ==========================================================================


class OllamaCpuClient:
    """
    Zero-dependency stdlib HTTP client for local Ollama strictly enforcing
    num_gpu=0 (CPU Only / System RAM Split) and keep_alive=0 sweeps so GPU
    VRAM is never evicted and System RAM never bloats between stages.
    """

    @staticmethod
    def _base_url(url: str) -> str:
        raw = str(url or "http://127.0.0.1:11434").strip()
        if not raw:
            raw = "http://127.0.0.1:11434"
        return validate_http_endpoint_url(raw)

    @staticmethod
    def resolve_num_thread(cpu_thread_mode: str = "physical") -> int:
        mode = str(cpu_thread_mode or "physical").strip().lower()
        logical = int(os.cpu_count() or 8)
        if mode == "max":
            return max(2, logical)
        if mode == "balanced":
            return max(2, int(logical * 0.75))
        return max(2, logical // 2)

    @classmethod
    def build_options(
        cls,
        compute_target: str = "CPU Only (Zero VRAM)",
        cpu_thread_mode: str = "physical",
        num_ctx: int = 2048,
        num_predict: Optional[int] = 180,
        use_gpu: bool = False,
    ) -> Dict[str, Any]:
        _ = compute_target  # Kept for backward compatibility; CPU mode always uses num_gpu=0 + use_mmap=True.
        opts: Dict[str, Any] = {
            "num_thread": cls.resolve_num_thread(cpu_thread_mode),
            "num_ctx": int(max(num_ctx, 4096) if use_gpu else num_ctx),
            "temperature": 0.2,
        }
        if num_predict is not None:
            opts["num_predict"] = int(num_predict)
        if use_gpu:
            # Design / Remote Mode: allow Ollama GPU VRAM acceleration
            opts["num_gpu"] = -1
            return opts
        opts["num_gpu"] = 0
        opts["use_mmap"] = True
        return opts

    @classmethod
    def list_models(cls, ollama_url: str = "http://127.0.0.1:11434", timeout: float = 3.0) -> Dict[str, Any]:
        try:
            url = f"{cls._base_url(ollama_url)}/api/tags"
            req = urllib.request.Request(url, method="GET")
            with _safe_urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            raw_models = data.get("models") if isinstance(data, dict) else []
            models = []
            for entry in (raw_models or []):
                if not isinstance(entry, dict):
                    continue
                name = str(entry.get("name") or entry.get("model") or "").strip()
                if not name:
                    continue
                low = name.lower()
                is_vlm = any(h in low for h in _VLM_MODEL_HINTS)
                models.append({
                    "name": name,
                    "size_gb": round(float(entry.get("size") or 0) / (1024 ** 3), 2),
                    "is_vlm": is_vlm,
                    "family": str((entry.get("details") or {}).get("family") or ""),
                })
            models.sort(
                key=lambda m: (
                    0 if (RECOMMENDED_OLLAMA_MODEL and m["name"].lower() == RECOMMENDED_OLLAMA_MODEL.lower()) else (
                        1 if "qwen3" in m["name"].lower() and m["is_vlm"] else (2 if m["is_vlm"] else 3)
                    ),
                    m["name"].lower(),
                )
            )
            return {"reachable": True, "models": models, "error": None}
        except Exception as exc:
            return {"reachable": False, "models": [], "error": str(exc)}

    @classmethod
    def pick_default_model(cls, ollama_url: str, configured: str = "") -> str:
        clean_cfg = str(configured or "").strip()
        res = cls.list_models(ollama_url=ollama_url, timeout=2.0)
        models = res.get("models") or []
        installed = [str(m.get("name") or "") for m in models if isinstance(m, dict)]
        if clean_cfg:
            return clean_cfg
        if RECOMMENDED_OLLAMA_MODEL:
            for name in installed:
                if name.lower() == RECOMMENDED_OLLAMA_MODEL.lower():
                    return name
        return installed[0] if installed else ""

    @classmethod
    def pull_model(
        cls,
        ollama_url: str = "http://127.0.0.1:11434",
        model_name: str = RECOMMENDED_OLLAMA_MODEL,
        timeout: float = 600.0,
    ) -> Dict[str, Any]:
        chosen = str(model_name or RECOMMENDED_OLLAMA_MODEL).strip()
        if not chosen:
            return {
                "ok": False, "model": "",
                "latency_ms": 0.0,
                "message": "No Ollama model specified to pull.",
                "error": "No model specified.", "models": [],
            }
        t0 = time.perf_counter()
        try:
            url = f"{cls._base_url(ollama_url)}/api/pull"
            body = json.dumps({"name": chosen, "stream": False}).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            with _safe_urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace").strip()
            status_msg = "success"
            if raw:
                last_line = [ln for ln in raw.splitlines() if ln.strip()][-1]
                try:
                    parsed = json.loads(last_line)
                    if isinstance(parsed, dict):
                        if parsed.get("error"):
                            return {
                                "ok": False, "model": chosen,
                                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                                "message": f"Ollama pull failed for '{chosen}': {parsed['error']}",
                                "error": str(parsed["error"]), "models": [],
                            }
                        status_msg = str(parsed.get("status") or "success")
                except Exception:
                    pass
            listed = cls.list_models(ollama_url=ollama_url, timeout=3.0)
            return {
                "ok": True, "model": chosen, "status": status_msg,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Pulled '{chosen}' ({status_msg}).",
                "models": listed.get("models", []), "error": None,
            }
        except Exception as exc:
            return {
                "ok": False, "model": chosen,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Failed to pull '{chosen}': {exc}",
                "error": str(exc), "models": [],
            }

    @classmethod
    def unload_and_sweep(cls, ollama_url: str, model_name: str = "", ram_sweep: bool = True) -> bool:
        unloaded = False
        if model_name:
            try:
                url = f"{cls._base_url(ollama_url)}/api/generate"
                body = json.dumps({"model": model_name, "prompt": "", "keep_alive": 0}).encode("utf-8")
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with _safe_urlopen(req, timeout=2.0):
                    unloaded = True
            except Exception:
                pass
        if ram_sweep:
            gc.collect()
        return unloaded

    @classmethod
    def _query_ps_vram_models(cls, ollama_url: str, timeout: float = 1.5) -> List[str]:
        """Returns list of Ollama model names currently resident in GPU VRAM."""
        try:
            url = f"{cls._base_url(ollama_url)}/api/ps"
            req = urllib.request.Request(url, method="GET")
            with _safe_urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return []
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except Exception:
            return []
        out: List[str] = []
        for entry in (data.get("models") if isinstance(data, dict) else []) or []:
            if not isinstance(entry, dict):
                continue
            m_name = str(entry.get("name") or entry.get("model") or "").strip()
            size_vram = int(entry.get("size_vram") or 0)
            size_total = int(entry.get("size") or 0)
            vram_bytes = size_vram if size_vram > 0 else (size_total if "size_vram" not in entry else 0)
            if m_name and vram_bytes > 0 and m_name not in out:
                out.append(m_name)
        return out

    @classmethod
    def warm_model(cls, ollama_url: str, model_name: str, keep_alive: Any = "5m", timeout: float = 25.0) -> Dict[str, Any]:
        """Reloads an Ollama model into VRAM with the configured keep_alive after ComfyUI finishes."""
        clean_model = str(model_name or "").strip()
        if not clean_model:
            return {"ok": False, "model": "", "error": "No model specified"}
        try:
            url = f"{cls._base_url(ollama_url)}/api/generate"
            body = json.dumps({
                "model": clean_model, "prompt": "",
                "keep_alive": keep_alive if keep_alive is not None else "5m", "stream": False,
            }).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            with _safe_urlopen(req, timeout=timeout) as resp:
                resp.read()
                ok = 200 <= resp.status < 300
        except Exception as exc:
            return {"ok": False, "model": clean_model, "error": str(exc)}
        return {"ok": ok, "model": clean_model}

    @classmethod
    def unload_design_model_for_queue(
        cls,
        ollama_url: str,
        model_name: str = "",
        timeout: float = 3.5,
    ) -> Dict[str, Any]:
        """Releases ALL VRAM-resident Ollama models (keep_alive: 0)."""
        t0 = time.perf_counter()
        clean_model = str(model_name or "").strip()
        resident_before = cls._query_ps_vram_models(ollama_url, timeout=1.2)
        targets: List[str] = ([clean_model] if clean_model else []) + [m for m in resident_before if m != clean_model]
        unloaded_models: List[str] = []
        ollama_error = None
        try:
            base = cls._base_url(ollama_url)
        except ValueError as exc:
            return {
                "ok": False,
                "model": clean_model,
                "previous_vram_model": "",
                "unloaded_models": [],
                "ollama_unloaded": False,
                "error": str(exc),
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }

        for target in targets:
            for ep, payload in (
                ("/api/generate", {"model": target, "prompt": "", "keep_alive": 0, "stream": False}),
                ("/api/chat", {"model": target, "messages": [], "keep_alive": 0, "stream": False}),
            ):
                req = urllib.request.Request(
                    f"{base}{ep}", data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"}, method="POST",
                )
                try:
                    with _safe_urlopen(req, timeout=timeout) as resp:
                        resp.read()
                        if 200 <= resp.status < 300:
                            unloaded_models.append(target)
                            break
                except Exception as exc:
                    ollama_error = str(exc)

        if targets:
            deadline = time.monotonic() + 2.5
            while time.monotonic() < deadline and cls._query_ps_vram_models(ollama_url, timeout=0.6):
                time.sleep(0.2)

        gc.collect()
        prev_vram = resident_before[0] if resident_before else clean_model
        return {
            "ok": bool(unloaded_models or not targets),
            "model": clean_model or prev_vram,
            "previous_vram_model": prev_vram,
            "unloaded_models": unloaded_models,
            "ollama_unloaded": bool(unloaded_models),
            "error": ollama_error,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    @classmethod
    def ping_model(
        cls,
        ollama_url: str,
        model_name: str = "",
        compute_target: str = "CPU Only (Zero VRAM)",
        ram_sweep: bool = True,
        cpu_thread_mode: str = "physical",
        is_remote: bool = False,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        if not str(ollama_url or "").strip():
            return {
                "ok": False,
                "reachable": False,
                "model": model_name,
                "latency_ms": 0.0,
                "message": "Ollama endpoint URL is empty.",
                "models": [],
            }
        listed = cls.list_models(ollama_url=ollama_url, timeout=3.0)
        if not listed.get("reachable"):
            return {
                "ok": False,
                "reachable": False,
                "model": model_name,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Ollama unreachable at {ollama_url}: {listed.get('error')}",
                "models": [],
            }
        available_names = [m["name"] for m in listed.get("models", [])]
        clean_requested = str(model_name or "").strip()
        if not clean_requested and not available_names:
            return {
                "ok": True,
                "reachable": True,
                "model": "",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": "Connected — Ollama online (0 models installed yet).",
                "models": [],
            }
        chosen = clean_requested if clean_requested else cls.pick_default_model(ollama_url, "")
        if available_names and chosen not in available_names:
            return {
                "ok": False,
                "reachable": True,
                "model": chosen,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Ollama online ({len(available_names)} model(s)), but '{chosen}' is not installed.",
                "models": listed.get("models", []),
            }
        opts = cls.build_options(
            compute_target=compute_target,
            cpu_thread_mode=cpu_thread_mode,
            num_ctx=2048,
            num_predict=16,
            use_gpu=bool(is_remote),
        )
        payload = {
            "model": chosen,
            "prompt": "Reply with OK.",
            "stream": False,
            "keep_alive": "5m" if is_remote else (0 if ram_sweep else "2m"),
            "options": opts,
        }
        try:
            url = f"{cls._base_url(ollama_url)}/api/generate"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with _safe_urlopen(req, timeout=25.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            reply = str(data.get("response") or "").strip()
            if ram_sweep and not is_remote:
                cls.unload_and_sweep(ollama_url, chosen, ram_sweep=True)
            mode_desc = (
                f"Remote · {chosen}"
                if is_remote
                else f"Local CPU · num_gpu=0, num_thread={opts['num_thread']}"
            )
            return {
                "ok": True,
                "reachable": True,
                "model": chosen,
                "num_thread": opts["num_thread"],
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Connected ({mode_desc}) · Reply: {reply[:40] or 'OK'}",
                "models": listed.get("models", []),
            }
        except Exception as exc:
            return {
                "ok": False,
                "reachable": True,
                "model": chosen,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": f"Model ping failed for '{chosen}': {exc}",
                "models": listed.get("models", []),
            }

    @classmethod
    def chat(
        cls,
        ollama_url: str,
        model_name: str,
        messages: List[Dict[str, Any]],
        compute_target: str = "CPU Only (Zero VRAM)",
        ram_sweep: bool = True,
        timeout: float = 45.0,
        cpu_thread_mode: str = "physical",
        num_ctx: int = 2048,
        num_predict: Optional[int] = 180,
        response_format: Optional[str] = None,
        use_gpu: bool = False,
        keep_alive: Optional[Any] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        think: Optional[bool] = None,
        is_remote: bool = False,
    ) -> Dict[str, Any]:
        # Only enforce local GPU VRAM hard cutoff when executing on Local Design (VRAM).
        if use_gpu and not is_remote:
            vram_pct = get_live_vram_usage_pct()
            if vram_pct is not None and vram_pct >= VRAM_HARD_CUTOFF_PCT:
                cls.unload_design_model_for_queue(
                    ollama_url=ollama_url,
                    model_name=str(model_name or "").strip(),
                )
                return {
                    "ok": False,
                    "model": str(model_name or "").strip(),
                    "content": "",
                    "tool_calls": [],
                    "use_gpu": False,
                    "vram_cutoff": True,
                    "vram_pct": vram_pct,
                    "done_reason": "",
                    "truncated": False,
                    "options": {},
                    "error": f"VRAM hard cutoff active ({vram_pct:.1f}% >= {VRAM_HARD_CUTOFF_PCT:.0f}%)",
                }
        chosen = str(model_name or "").strip() if is_remote else cls.pick_default_model(ollama_url, model_name)
        if not chosen:
            chosen = cls.pick_default_model(ollama_url, model_name)
        eff_gpu = bool(use_gpu or is_remote)
        opts = cls.build_options(
            compute_target=compute_target,
            cpu_thread_mode=cpu_thread_mode,
            num_ctx=num_ctx,
            num_predict=num_predict,
            use_gpu=eff_gpu,
        )
        effective_keep_alive = (
            keep_alive
            if keep_alive is not None
            else ("5m" if eff_gpu else (0 if ram_sweep else "2m"))
        )
        payload: Dict[str, Any] = {
            "model": chosen,
            "messages": messages,
            "stream": False,
            "keep_alive": effective_keep_alive,
            "options": opts,
        }
        if response_format:
            payload["format"] = response_format
        if tools:
            payload["tools"] = tools
        if think is not None:
            payload["think"] = bool(think)
        try:
            url = f"{cls._base_url(ollama_url)}/api/chat"
        except ValueError as exc:
            return {
                "ok": False,
                "model": chosen,
                "content": "",
                "tool_calls": [],
                "use_gpu": eff_gpu,
                "done_reason": "",
                "truncated": False,
                "options": opts,
                "error": str(exc),
            }

        def _post_chat(body_dict: Dict[str, Any]) -> Dict[str, Any]:
            req = urllib.request.Request(
                url,
                data=json.dumps(body_dict).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with _safe_urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))

        try:
            try:
                data = _post_chat(payload)
            except urllib.error.HTTPError as http_exc:
                # Guard older Ollama versions / models that reject the optional `think` parameter.
                if "think" in payload and int(getattr(http_exc, "code", 0) or 0) == 400:
                    fallback_payload = dict(payload)
                    fallback_payload.pop("think", None)
                    data = _post_chat(fallback_payload)
                else:
                    raise

            msg_obj = data.get("message") if isinstance(data, dict) else {}
            content = str((msg_obj or {}).get("content") or "").strip()
            raw_tool_calls = (msg_obj or {}).get("tool_calls") if isinstance(msg_obj, dict) else None
            tool_calls = raw_tool_calls if isinstance(raw_tool_calls, list) else []
            done_reason = str(data.get("done_reason") or "").strip().lower() if isinstance(data, dict) else ""
            truncated = (done_reason == "length")
            has_thinking = bool(isinstance(msg_obj, dict) and str(msg_obj.get("thinking") or "").strip())

            if ram_sweep and not eff_gpu and not is_remote:
                cls.unload_and_sweep(ollama_url, chosen, ram_sweep=True)

            # Never leak raw internal `thinking` text as the user-facing reply when `content` is empty.
            if not content and not tool_calls:
                if truncated:
                    return {
                        "ok": False,
                        "model": chosen,
                        "content": "",
                        "tool_calls": [],
                        "use_gpu": eff_gpu,
                        "done_reason": done_reason,
                        "truncated": True,
                        "options": opts,
                        "error": "Response hit the token limit before finishing. Try a shorter request or switch to Design Mode.",
                    }
                if has_thinking:
                    return {
                        "ok": False,
                        "model": chosen,
                        "content": "",
                        "tool_calls": [],
                        "use_gpu": eff_gpu,
                        "done_reason": done_reason,
                        "truncated": False,
                        "options": opts,
                        "error": "Model stopped after internal thinking without producing a final reply. Try again or switch to Design Mode.",
                    }

            return {
                "ok": True,
                "model": chosen,
                "content": content,
                "tool_calls": tool_calls,
                "use_gpu": eff_gpu,
                "done_reason": done_reason,
                "truncated": truncated,
                "options": opts,
                "error": None,
            }
        except Exception as exc:
            if ram_sweep and not eff_gpu and not is_remote:
                gc.collect()
            return {
                "ok": False,
                "model": chosen,
                "content": "",
                "tool_calls": [],
                "use_gpu": eff_gpu,
                "done_reason": "",
                "truncated": False,
                "options": opts,
                "error": str(exc),
            }


# ==========================================================================
# 3B. CONFIGURABLE TWO-WAY VOICE BRIDGE (BROWSER / OPENAI / COMPANION :8097)
# ==========================================================================


class VoiceBridgeClient:
    """Zero-dependency stdlib proxy for Custom OpenAI-Compatible or Local Companion (:8097) TTS/STT."""

    DEFAULT_COMPANION_URL = "http://127.0.0.1:8097"

    @classmethod
    def resolve_base_url(cls, provider: str, url: str = "") -> str:
        clean = str(url or "").strip().rstrip("/")
        if not clean and provider == "companion_bridge":
            clean = cls.DEFAULT_COMPANION_URL
        if not clean:
            return ""
        return validate_http_endpoint_url(clean)

    @classmethod
    def ping(cls, provider: str = "browser", url: str = "", api_key: str = "") -> Dict[str, Any]:
        t0 = time.perf_counter()
        prov = str(provider or "browser").strip()
        if prov == "browser":
            return {
                "ok": True, "provider": "browser",
                "url": "window.SpeechRecognition + window.speechSynthesis",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "message": "Browser Built-In Voice ready (zero external server required).",
            }
        try:
            base = cls.resolve_base_url(prov, url)
        except ValueError as exc:
            return {"ok": False, "provider": prov, "url": str(url or "").strip(), "latency_ms": 0.0, "message": str(exc)}
        if not base:
            return {"ok": False, "provider": prov, "url": "", "latency_ms": 0.0, "message": "Voice Server URL is empty."}
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        probes = ["/health", "/api/status", "/v1/models", ""] if prov == "companion_bridge" else ["/v1/models", "/health", ""]
        last_err = "Unreachable"
        for suffix in probes:
            probe_url = base + suffix
            try:
                with _safe_urlopen(urllib.request.Request(probe_url, headers=headers, method="GET"), timeout=4.0) as resp:
                    status = int(getattr(resp, "status", 200) or 200)
                    if status < 500:
                        return {
                            "ok": True, "provider": prov, "url": probe_url,
                            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                            "message": f"Connected ({prov}) at {probe_url} [HTTP {status}].",
                        }
            except urllib.error.HTTPError as he:
                if he.code in (401, 403, 404, 405):
                    return {
                        "ok": True, "provider": prov, "url": probe_url,
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                        "message": f"Endpoint reachable at {base} [HTTP {he.code}].",
                    }
                last_err = f"HTTP {he.code}"
            except Exception as exc:
                last_err = str(exc)
        return {
            "ok": False, "provider": prov, "url": base,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "message": f"Voice server unreachable at {base}: {last_err}",
        }

    @classmethod
    def synthesize_tts(
        cls, text: str, provider: str = "browser", url: str = "", voice_name: str = "alloy", api_key: str = ""
    ) -> Tuple[bool, Optional[bytes], str, Dict[str, Any]]:
        clean_text = str(text or "").strip()
        prov = str(provider or "browser").strip()
        if not clean_text:
            return False, None, "application/json", {"ok": False, "error": "Empty TTS text", "provider": prov}
        if prov == "browser":
            return True, None, "application/json", {
                "ok": True, "provider": "browser", "use_browser_tts": True, "text": clean_text,
            }
        try:
            base = cls.resolve_base_url(prov, url)
        except ValueError as exc:
            return False, None, "application/json", {
                "ok": False, "provider": prov, "use_browser_tts": True,
                "error": str(exc), "text": clean_text,
            }
        if not base:
            return False, None, "application/json", {
                "ok": False, "provider": prov, "use_browser_tts": True,
                "error": "No voice server URL configured.", "text": clean_text,
            }
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        if prov == "custom_openai":
            candidates = [(
                f"{base}/v1/audio/speech",
                {"model": "tts-1", "input": clean_text, "voice": voice_name or "alloy", "response_format": "mp3"},
            )]
        else:
            candidates = [
                (f"{base}/api/tts", {"text": clean_text, "voice": voice_name or "default"}),
                (f"{base}/tts", {"text": clean_text, "voice": voice_name or "default"}),
                (f"{base}/v1/audio/speech", {"model": "tts-1", "input": clean_text, "voice": voice_name or "alloy", "response_format": "mp3"}),
            ]
        last_err = "TTS request failed"
        for endpoint, payload in candidates:
            req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
            try:
                with _safe_urlopen(req, timeout=20.0) as resp:
                    ctype = str(resp.headers.get("Content-Type") or "audio/mpeg")
                    raw = resp.read()
                    if raw and not ctype.lower().startswith("application/json"):
                        return True, raw, ctype, {"ok": True, "provider": prov, "endpoint": endpoint}
                    if raw and ctype.lower().startswith("application/json"):
                        parsed = json.loads(raw.decode("utf-8", errors="replace"))
                        audio_b64 = parsed.get("audio_base64") or parsed.get("audio_b64")
                        if audio_b64:
                            return True, base64.b64decode(audio_b64), parsed.get("content_type") or "audio/mpeg", {"ok": True, "provider": prov}
                        return True, None, "application/json", {
                            "ok": True, "provider": prov, "use_browser_tts": True, "text": clean_text, "server_reply": parsed,
                        }
            except Exception as exc:
                last_err = str(exc)
        return False, None, "application/json", {
            "ok": False, "provider": prov, "use_browser_tts": True, "error": last_err, "text": clean_text,
        }

    @classmethod
    def transcribe_stt(
        cls, audio_bytes: bytes, filename: str = "voice.webm", mime_type: str = "audio/webm",
        provider: str = "browser", url: str = "", api_key: str = "",
    ) -> Dict[str, Any]:
        prov = str(provider or "browser").strip()
        if not audio_bytes:
            return {"ok": False, "text": "", "provider": prov, "error": "Empty audio payload"}
        if prov == "browser":
            return {"ok": False, "text": "", "provider": "browser", "error": "Browser provider performs STT client-side."}
        try:
            base = cls.resolve_base_url(prov, url)
        except ValueError as exc:
            return {"ok": False, "text": "", "provider": prov, "error": str(exc)}
        if not base:
            return {"ok": False, "text": "", "provider": prov, "error": "No voice server URL configured."}
        boundary = f"----SSGVoiceBoundary{int(time.time() * 1000)}"
        safe_fname = os.path.basename(filename or "voice.webm")
        body = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nwhisper-1\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{safe_fname}\"\r\n"
            f"Content-Type: {mime_type or 'audio/webm'}\r\n\r\n"
        ).encode("utf-8") + audio_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        endpoints = [f"{base}/v1/audio/transcriptions"] if prov == "custom_openai" else [
            f"{base}/api/stt", f"{base}/stt", f"{base}/v1/audio/transcriptions",
        ]
        last_err = "STT request failed"
        for ep in endpoints:
            try:
                with _safe_urlopen(urllib.request.Request(ep, data=body, headers=headers, method="POST"), timeout=25.0) as resp:
                    parsed = json.loads(resp.read().decode("utf-8", errors="replace"))
                    return {"ok": True, "text": str(parsed.get("text") or parsed.get("transcript") or "").strip(), "provider": prov, "endpoint": ep}
            except Exception as exc:
                last_err = str(exc)
        return {"ok": False, "text": "", "provider": prov, "error": last_err}
