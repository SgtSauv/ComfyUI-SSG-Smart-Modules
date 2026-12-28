# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/ntfy_alerts.py
# Status: Zero-Dependency Stdlib ntfy Config Discovery, Notification Sender & Batch Tracker Helpers for The Big Red Button.
# ==========================================================================

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    import folder_paths
except Exception:
    folder_paths = None

try:
    from server import PromptServer
except Exception:
    PromptServer = None


BRB_SUBFOLDER = "The Big Red Button"

_PACK_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_COMFY_APP_ROOT = os.path.abspath(
    getattr(folder_paths, "base_path", os.path.join(_PACK_ROOT, "..", ".."))
)

_BRB_NTFY_KEYS = (
    "ntfy_enabled",
    "ntfy_server_url",
    "ntfy_topic",
    "ntfy_token",
    "ntfy_click_url",
)
_BRB_PHONE_CONTROLS_CONFIG_CANDIDATES = (
    os.path.abspath(os.path.join(_COMFY_APP_ROOT, "..", "..", "SSG_Phone_Controls", "phone_controls_config.json")),
    os.path.abspath(os.path.join(_PACK_ROOT, "..", "..", "SSG_Phone_Controls", "phone_controls_config.json")),
    os.path.abspath(os.path.join(_PACK_ROOT, "..", "..", "..", "SSG_Phone_Controls", "phone_controls_config.json")),
)

_BRB_BATCH_LOCK = threading.Lock()
_BRB_BATCH_TRACKER = {
    "count": 0,
    "started_at": None,
    "total_render_seconds": 0.0,
    "latest_filename": "",
    "latest_model": "",
    "latest_family": "",
    "latest_cast": 0,
}


def _get_loaded_brb_module():
    parent_pkg = __package__.rsplit(".", 1)[0] if __package__ and "." in __package__ else ""
    if parent_pkg:
        mod = sys.modules.get(f"{parent_pkg}.big_red_button")
        if mod is not None:
            return mod
    return sys.modules.get("modules.big_red_button")


def _resolve_default_brb_state_file() -> str:
    brb_mod = _get_loaded_brb_module()
    if brb_mod is not None and hasattr(brb_mod, "_get_brb_state_file"):
        return brb_mod._get_brb_state_file()
    try:
        import ssg_prompt_core
        return os.path.join(ssg_prompt_core.get_user_ssg_dir(), "telemetry", "big_red_button_state.json")
    except Exception:
        return os.path.join(_COMFY_APP_ROOT, "user", "ssg_suite", "telemetry", "big_red_button_state.json")


def _read_json_dict_silent(path: str) -> dict:
    try:
        if path and os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                raw_text = f.read()
            sanitized = re.sub(r",\s*([\]}])", r"\1", raw_text)
            data = json.loads(sanitized)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _parse_optional_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        clean = value.strip().lower()
        if clean in ("1", "true", "yes", "on", "y"):
            return True
        if clean in ("0", "false", "no", "off", "n", ""):
            return False
    return bool(value)


def _resolve_brb_ntfy_config(state_path: str = None, phone_config_paths=None):
    """
    Resolve optional ntfy alert configuration from big_red_button_state.json
    overrides first, then probe SSG Phone Controls config for any unset fields.
    Returns None when ntfy is disabled or no topic is configured.
    """
    target_state_path = _resolve_default_brb_state_file() if state_path is None else state_path
    state_data = _read_json_dict_silent(target_state_path)

    if phone_config_paths is None:
        env_phone_cfg = os.environ.get("SSG_PHONE_CONTROLS_CONFIG", "").strip()
        phone_candidates = (
            (env_phone_cfg, *_BRB_PHONE_CONTROLS_CONFIG_CANDIDATES)
            if env_phone_cfg
            else _BRB_PHONE_CONTROLS_CONFIG_CANDIDATES
        )
    else:
        phone_candidates = phone_config_paths
    phone_data = {}
    seen_paths = set()
    for cand_path in (phone_candidates or ()):
        if not cand_path:
            continue
        norm_path = os.path.normcase(os.path.abspath(str(cand_path)))
        if norm_path in seen_paths:
            continue
        seen_paths.add(norm_path)
        loaded = _read_json_dict_silent(str(cand_path))
        if loaded:
            phone_data = loaded
            break

    def _pick_str(key: str, default: str = "") -> str:
        if key in state_data and state_data[key] is not None:
            val = str(state_data[key]).strip()
            if val:
                return val
        if key in phone_data and phone_data[key] is not None:
            val = str(phone_data[key]).strip()
            if val:
                return val
        return default

    state_topic_set = bool(str(state_data.get("ntfy_topic") or "").strip())

    if "ntfy_enabled" in state_data and state_data["ntfy_enabled"] is not None:
        enabled = _parse_optional_bool(state_data["ntfy_enabled"])
    elif state_topic_set:
        enabled = True
    elif "ntfy_enabled" in phone_data and phone_data["ntfy_enabled"] is not None:
        enabled = _parse_optional_bool(phone_data["ntfy_enabled"])
    else:
        enabled = False

    if not enabled:
        return None

    topic = _pick_str("ntfy_topic", "")
    if not topic:
        return None

    server_url = _pick_str("ntfy_server_url", "https://ntfy.sh")
    if "://" not in server_url:
        server_url = f"https://{server_url}"

    token = _pick_str("ntfy_token", "")
    click_url = _pick_str("ntfy_click_url", "")

    return {
        "ntfy_enabled": True,
        "ntfy_server_url": server_url,
        "ntfy_topic": topic,
        "ntfy_token": token,
        "ntfy_click_url": click_url,
    }


def _sanitize_ntfy_header_value(value: str) -> str:
    text = str(value or "")
    text = text.replace("\u2014", "-").replace("\u2013", "-")
    text = " ".join(text.replace("\r", " ").replace("\n", " ").split())
    return text.encode("latin-1", "ignore").decode("latin-1").strip()


def _build_brb_ntfy_request(
    config: dict,
    title: str,
    message: str,
    priority: str = "4",
    tags: str = "game_die,white_check_mark",
):
    if not isinstance(config, dict):
        return None
    raw_topic = str(config.get("ntfy_topic") or "").strip().lstrip("/")
    if not raw_topic:
        return None
    server_url = str(config.get("ntfy_server_url") or "https://ntfy.sh").strip().rstrip("/")
    if not server_url:
        server_url = "https://ntfy.sh"
    if "://" not in server_url:
        server_url = f"https://{server_url}"
    encoded_topic = urllib.parse.quote(raw_topic, safe="-_")
    target_url = f"{server_url}/{encoded_topic}"

    clean_title = _sanitize_ntfy_header_value(title) or "The Big Red Button"
    clean_priority = _sanitize_ntfy_header_value(priority) or "4"
    clean_tags = _sanitize_ntfy_header_value(tags) or "game_die,white_check_mark"

    headers = {
        "Title": clean_title,
        "Priority": clean_priority,
        "Tags": clean_tags,
        "Content-Type": "text/plain; charset=utf-8",
    }

    click_url = _sanitize_ntfy_header_value(config.get("ntfy_click_url", ""))
    if click_url:
        headers["Click"] = click_url

    token = _sanitize_ntfy_header_value(config.get("ntfy_token", ""))
    if token:
        low_tok = token.lower()
        if low_tok.startswith("bearer ") or low_tok.startswith("basic "):
            headers["Authorization"] = token
        else:
            headers["Authorization"] = f"Bearer {token}"

    body_bytes = str(message or "").encode("utf-8")
    return urllib.request.Request(
        target_url,
        data=body_bytes,
        headers=headers,
        method="POST",
    )


def _dispatch_brb_ntfy_async(
    title: str,
    message: str,
    *,
    is_error: bool = False,
    priority: str = "4",
    tags: str = None,
    config: dict = None,
    opener=None,
    timeout: float = 8.0,
):
    """
    Dispatch an ntfy HTTP POST in a background daemon thread so ComfyUI
    execution and VRAM cleanup are never blocked by network latency.
    """
    resolved = _resolve_brb_ntfy_config() if config is None else config
    if not resolved:
        return None

    effective_tags = (
        tags
        if tags is not None
        else ("warning,game_die" if is_error else "game_die,white_check_mark")
    )
    req = _build_brb_ntfy_request(
        resolved,
        title=title,
        message=message,
        priority=priority,
        tags=effective_tags,
    )
    if req is None:
        return None

    send_fn = urllib.request.urlopen if opener is None else opener

    def _worker():
        try:
            with send_fn(req, timeout=timeout) as resp:
                resp.read(256)
        except Exception as err:
            print(f"[The Big Red Button] Warning sending ntfy alert: {err}")

    thread = threading.Thread(target=_worker, name="brb-ntfy-dispatch", daemon=True)
    thread.start()
    return thread


def _get_remaining_brb_queue_count() -> int:
    try:
        brb_mod = _get_loaded_brb_module()
        ps = getattr(brb_mod, "PromptServer", PromptServer) if brb_mod is not None else PromptServer
        if ps is None:
            return 0
        inst = getattr(ps, "instance", None)
        pq = getattr(inst, "prompt_queue", None) if inst is not None else None
        if pq is None or not hasattr(pq, "get_current_queue"):
            return 0
        queue_info = pq.get_current_queue()
        if isinstance(queue_info, (tuple, list)) and len(queue_info) >= 2:
            pending = queue_info[1]
            return len(pending) if pending is not None else 0
    except Exception:
        pass
    return 0


def _format_brb_duration(seconds: float) -> str:
    total = max(0.0, float(seconds or 0.0))
    if total < 60.0:
        return f"{total:.1f}s"
    whole = int(round(total))
    mins, secs = divmod(whole, 60)
    if mins < 60:
        return f"{mins}m {secs:02d}s"
    hours, mins = divmod(mins, 60)
    return f"{hours}h {mins:02d}m {secs:02d}s"


def _reset_brb_batch_tracker() -> None:
    with _BRB_BATCH_LOCK:
        _BRB_BATCH_TRACKER["count"] = 0
        _BRB_BATCH_TRACKER["started_at"] = None
        _BRB_BATCH_TRACKER["total_render_seconds"] = 0.0
        _BRB_BATCH_TRACKER["latest_filename"] = ""
        _BRB_BATCH_TRACKER["latest_model"] = ""
        _BRB_BATCH_TRACKER["latest_family"] = ""
        _BRB_BATCH_TRACKER["latest_cast"] = 0


def _record_brb_batch_completion(
    *,
    model_stem: str,
    family_label: str,
    cast_count: int,
    elapsed_seconds: float,
    png_filename: str,
    run_started_at: float,
    remaining_queue: int = None,
):
    rem = _get_remaining_brb_queue_count() if remaining_queue is None else max(0, int(remaining_queue))
    with _BRB_BATCH_LOCK:
        if _BRB_BATCH_TRACKER["count"] <= 0:
            _BRB_BATCH_TRACKER["started_at"] = run_started_at
        _BRB_BATCH_TRACKER["count"] += 1
        _BRB_BATCH_TRACKER["total_render_seconds"] += max(0.0, float(elapsed_seconds or 0.0))
        _BRB_BATCH_TRACKER["latest_filename"] = str(png_filename or "")
        _BRB_BATCH_TRACKER["latest_model"] = str(model_stem or "")
        _BRB_BATCH_TRACKER["latest_family"] = str(family_label or "")
        _BRB_BATCH_TRACKER["latest_cast"] = int(cast_count or 1)

        if rem > 0:
            return None

        batch_count = _BRB_BATCH_TRACKER["count"]
        started_at = _BRB_BATCH_TRACKER["started_at"]
        total_render_s = _BRB_BATCH_TRACKER["total_render_seconds"]
        _BRB_BATCH_TRACKER["count"] = 0
        _BRB_BATCH_TRACKER["started_at"] = None
        _BRB_BATCH_TRACKER["total_render_seconds"] = 0.0
        _BRB_BATCH_TRACKER["latest_filename"] = ""
        _BRB_BATCH_TRACKER["latest_model"] = ""
        _BRB_BATCH_TRACKER["latest_family"] = ""
        _BRB_BATCH_TRACKER["latest_cast"] = 0

    if batch_count > 1:
        wall_elapsed = (time.perf_counter() - started_at) if started_at is not None else total_render_s
        batch_elapsed = max(total_render_s, wall_elapsed)
        title = "The Big Red Button - Batch Complete"
        message = (
            f"{batch_count} surprises generated in {_format_brb_duration(batch_elapsed)} "
            f"(latest: {png_filename} | {model_stem} [{family_label}], {cast_count} cast)"
        )
    else:
        title = "The Big Red Button - Surprise Ready"
        message = (
            f"Model: {model_stem} ({family_label})\n"
            f"Cast: {cast_count} | Time: {_format_brb_duration(elapsed_seconds)}\n"
            f"File: {png_filename}"
        )

    return _dispatch_brb_ntfy_async(title, message, is_error=False)


def _notify_brb_failure(stage: str, error_text: str):
    clean_stage = str(stage or "Execution").strip()
    concise_err = " ".join(str(error_text or "Unknown error").split())[:240]
    title = "The Big Red Button - Run Failed"
    message = f"Stage: {clean_stage}\nError: {concise_err}"
    return _dispatch_brb_ntfy_async(title, message, is_error=True)


