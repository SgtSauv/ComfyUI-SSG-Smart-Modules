# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_vram_lock.py
# Status: Shared Exclusive VRAM Lockout Inspector (SSG Overseer :8097 <-> ComfyUI :8188)
# ==========================================================================

"""
Lightweight exclusive VRAM lockout inspector shared by ComfyUI /prompt queue gate
and SSG Mobile API routes.

Checks the optional lockfile configured via SSG_VRAM_LOCK_FILE (or local user
config under ComfyUI/user/ssg_suite/) AND verifies live against
http://127.0.0.1:11434/api/ps (0.4s timeout, 1.5s TTL cache) so normal ComfyUI
runs add negligible latency and stale lockfiles self-heal automatically.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict


def _resolve_default_lock_file() -> str:
    env_path = os.environ.get("SSG_VRAM_LOCK_FILE", "").strip()
    if env_path:
        return env_path
    try:
        try:
            from ssg_prompt_core import get_user_ssg_dir
        except ImportError:
            from .ssg_prompt_core import get_user_ssg_dir
        cfg_path = os.path.join(get_user_ssg_dir(), "ssg_local_config.json")
        if os.path.isfile(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                val = str(data.get("vram_lock_file") or "").strip()
                if val:
                    return val
    except Exception:
        pass
    return ""


DEFAULT_LOCK_FILE = _resolve_default_lock_file()
DEFAULT_OLLAMA_PS_URL = "http://127.0.0.1:11434/api/ps"
CACHE_TTL_SEC = 1.5
PENDING_LOAD_GRACE_SEC = 15.0
OLLAMA_TIMEOUT_SEC = 0.4

_LOCK = threading.RLock()
_CACHE_TS = 0.0
_CACHE_RESULT: Dict[str, Any] = {
    "locked": False,
    "model": "",
    "vram_mb": 0,
    "reason": "Idle — VRAM clear.",
}


def format_vram_lock_error(lock_info: Dict[str, Any]) -> str:
    model = str((lock_info or {}).get("model") or "unknown").strip() or "unknown"
    return (
        f"OVERSEER IN VRAM — COMFYUI LOCKED: Ollama model '{model}' is currently loaded in VRAM. "
        "Unload VRAM in SSG Overseer (:8097) before queueing ComfyUI renders."
    )


def invalidate_vram_lock_cache() -> None:
    global _CACHE_TS
    with _LOCK:
        _CACHE_TS = 0.0


def _read_lock_file(lock_file: str) -> Dict[str, Any]:
    if not lock_file or not os.path.isfile(lock_file):
        return {}
    try:
        with open(lock_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _self_heal_lock_file(lock_file: str, reason: str) -> None:
    if not lock_file or not os.path.isfile(lock_file):
        return
    payload = {
        "locked": False,
        "model": "",
        "vram_mb": 0,
        "reason": reason,
        "pending_load": False,
        "models": [],
        "updated_at": time.time(),
    }
    try:
        tmp = f"{lock_file}.heal.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, lock_file)
    except OSError:
        pass


def _probe_ollama_ps(ollama_ps_url: str, timeout: float = OLLAMA_TIMEOUT_SEC) -> Dict[str, Any]:
    req = urllib.request.Request(ollama_ps_url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return {"reachable": False, "models": []}
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            models = data.get("models") if isinstance(data, dict) else []
            return {"reachable": True, "models": models if isinstance(models, list) else []}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError):
        return {"reachable": False, "models": []}



def get_overseer_vram_lock(
    force_refresh: bool = False,
    lock_file: str = DEFAULT_LOCK_FILE,
    ollama_ps_url: str = DEFAULT_OLLAMA_PS_URL,
    timeout: float = OLLAMA_TIMEOUT_SEC,
) -> Dict[str, Any]:
    """
    Inspect SSG Overseer lockfile + live Ollama /api/ps.
    Returns {"locked": bool, "model": str, "vram_mb": int, "reason": str}.
    """
    global _CACHE_TS, _CACHE_RESULT

    use_cache = (
        not force_refresh
        and lock_file == DEFAULT_LOCK_FILE
        and ollama_ps_url == DEFAULT_OLLAMA_PS_URL
    )
    now_mono = time.monotonic()
    if use_cache:
        with _LOCK:
            if _CACHE_TS > 0.0 and (now_mono - _CACHE_TS) < CACHE_TTL_SEC:
                return dict(_CACHE_RESULT)

    file_state = _read_lock_file(lock_file)
    file_locked = bool(file_state.get("locked", False))
    file_pending = bool(file_state.get("pending_load", False))
    file_model = str(file_state.get("model") or "").strip()
    file_updated = float(file_state.get("updated_at") or 0.0)
    file_age = time.time() - file_updated if file_updated > 0.0 else 999999.0

    ps = _probe_ollama_ps(ollama_ps_url, timeout=timeout)
    if ps["reachable"]:
        total_vram_bytes = 0
        primary_model = ""
        for entry in ps["models"]:
            if not isinstance(entry, dict):
                continue
            m_name = str(entry.get("name") or entry.get("model") or "").strip()
            size_vram = int(entry.get("size_vram") or 0)
            size_total = int(entry.get("size") or 0)
            vram_bytes = size_vram if size_vram > 0 else (size_total if "size_vram" not in entry else 0)
            if vram_bytes > 0:
                total_vram_bytes += vram_bytes
                if not primary_model and m_name:
                    primary_model = m_name

        vram_mb = int(round(total_vram_bytes / (1024 * 1024)))
        if primary_model or vram_mb > 0:
            res = {
                "locked": True,
                "model": primary_model or file_model or "ollama",
                "vram_mb": vram_mb,
                "reason": format_vram_lock_error({"model": primary_model or file_model or "ollama"}),
            }
        elif file_locked and file_pending and file_age < PENDING_LOAD_GRACE_SEC:
            res = {
                "locked": True,
                "model": file_model or "ollama",
                "vram_mb": int(file_state.get("vram_mb") or 0),
                "reason": format_vram_lock_error({"model": file_model or "ollama"}),
            }
        else:
            if file_locked:
                _self_heal_lock_file(lock_file, "Auto-healed stale lockfile: Ollama /api/ps reports 0 resident models.")
            res = {
                "locked": False,
                "model": "",
                "vram_mb": 0,
                "reason": "Idle — no Ollama model loaded in VRAM.",
            }
    else:
        if file_locked and file_pending and file_age < PENDING_LOAD_GRACE_SEC:
            res = {
                "locked": True,
                "model": file_model or "ollama",
                "vram_mb": int(file_state.get("vram_mb") or 0),
                "reason": format_vram_lock_error({"model": file_model or "ollama"}),
            }
        else:
            if file_locked:
                _self_heal_lock_file(lock_file, "Auto-healed stale lockfile: Ollama service unreachable.")
            res = {
                "locked": False,
                "model": "",
                "vram_mb": 0,
                "reason": "Idle — Ollama not holding VRAM.",
            }

    if use_cache:
        with _LOCK:
            _CACHE_RESULT = dict(res)
            _CACHE_TS = time.monotonic()
    return res
