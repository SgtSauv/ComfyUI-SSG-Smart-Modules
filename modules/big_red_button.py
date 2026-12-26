# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/big_red_button.py
# Status: One-Button Randomized Chaos Generation Engine, Full 7-Module Pipeline Orchestrator, Model/Cast/Theme Sweep Runner & Executive Report Sidecar Writer
# ==========================================================================

import os
import re
import sys
import gc
import json
import time
import random
import logging
import subprocess
import traceback
import urllib.request
from datetime import datetime
from contextlib import contextmanager

import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F
import folder_paths
import comfy.sd
import comfy.utils
import comfy.model_management as mm
import nodes

import ssg_prompt_core
from ssg_prompt_core import SSG_BACKEND_BUS
try:
    from ssg_safe_stdio import install_safe_stdio_guard
except ImportError:
    from ..data.core.ssg_safe_stdio import install_safe_stdio_guard
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_sampling_defaults,
    is_aux_clip_required,
)
from ssg_sweep_telemetry import record_sweep_guardrail

from . import model_omnibus as mod_omnibus
from . import lora_toolbox as mod_lora
from . import lip_service as mod_lip
from . import hold_my_beer as mod_hmb
from . import catfishin as mod_catfish
from . import spit_shine as mod_spit
from . import money_shot as mod_money

from .brb_engines.ntfy_alerts import (
    BRB_SUBFOLDER,
    _PACK_ROOT,
    _COMFY_APP_ROOT,
    _BRB_NTFY_KEYS,
    _BRB_PHONE_CONTROLS_CONFIG_CANDIDATES,
    _BRB_BATCH_LOCK,
    _BRB_BATCH_TRACKER,
    _read_json_dict_silent,
    _parse_optional_bool,
    _resolve_brb_ntfy_config,
    _sanitize_ntfy_header_value,
    _build_brb_ntfy_request,
    _dispatch_brb_ntfy_async,
    _get_remaining_brb_queue_count,
    _format_brb_duration,
    _reset_brb_batch_tracker,
    _record_brb_batch_completion,
    _notify_brb_failure,
)

from .brb_engines.lora_bias import (
    MAX_PREFERRED_SWEEP_LORAS,
    build_matrix_sweep_character_lora_catalog,
    compute_lora_popularity_score,
    load_preferred_sweep_loras,
    read_lora_popularity_signals,
    rank_lora_candidates_by_popularity,
    resolve_sweep_family_display_label,
    save_preferred_sweep_loras,
    toggle_preferred_sweep_lora,
)
from .brb_engines.matrix_sweep import (
    CANVAS_SWEEP_SUBFOLDER,
    _MATRIX_SWEEP_BASE_MEDIUMS,
    MOBILE_APPS_SUBFOLDER,
    _MOBILE_APP_SUBFOLDERS,
    _SESSION_SUBPATH_RE,
    _SAFE_STEM_RE,
    _MODEL_FILE_EXT_RE,
    _compute_matrix_sweep_counts,
    _notify_matrix_sweep_summary,
    _strip_model_file_ext,
    _sanitize_model_stem,
    _next_session_filename,
    _validate_session_subpath,
    _resolve_canvas_sweep_output_dir,
    _resolve_mobile_session_output_dir,
    _load_sweep_plan,
    _save_sweep_plan,
    _clear_sweep_plan,
    _is_sweep_excluded_family,
    _pick_representative_model,
    _select_sweep_resolution,
    _format_sweep_lora_report,
    _write_matrix_sweep_summary,
    _find_next_pending_sweep_index,
    _build_matrix_sweep_plan,
    build_sweep_runtime_candidate,
    finalize_matrix_sweep_job,
    execute_matrix_sweep_job,
)
from .brb_engines.pipeline_steps import (
    _select_landscape_resolution_for_crowd,
    _pick_best_upscaler,
    _pick_catfish_detectors,
    _next_brb_filename,
    _log_and_format_brb_exception,
    _order_candidates_family_first,
    run_step1_load_model,
    run_step2_cast_loras,
    run_step3_lip_service,
    run_step4_sample,
    run_step5_catfishin,
    run_step6_spit_shine,
    save_stealth_png_and_sidecar,
)
from .brb_engines.surgical_sweep import (
    SURGICAL_SUMMARY_FILENAME,
    list_surgical_sweep_folders,
    list_surgical_sidecars,
    parse_surgical_sidecar,
    build_surgical_sweep_plan,
)

try:
    from server import PromptServer
    from aiohttp import web
except Exception:
    PromptServer = None
    web = None


BRB_LANE = 99
BRB_SOCKET = "SSG_BRB_LANE_99"


def _get_brb_telemetry_dir() -> str:
    return os.path.join(ssg_prompt_core.get_user_ssg_dir(), "telemetry")


def _get_brb_state_file() -> str:
    return os.path.join(_get_brb_telemetry_dir(), "big_red_button_state.json")


def _get_brb_sweep_plan_file() -> str:
    return os.path.join(_get_brb_telemetry_dir(), "brb_matrix_sweep_plan.json")


BRB_TELEMETRY_DIR = _get_brb_telemetry_dir()
BRB_STATE_FILE = _get_brb_state_file()
BRB_SWEEP_PLAN_FILE = _get_brb_sweep_plan_file()
BRB_REAPER_AVATAR_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "assets", "SSG_example.png")
)

_VIDEO_FAMILY_KEYS = frozenset({
    "wan_21_t2v", "wan_21_i2v", "wan_22", "wan_22_ti2v_5b",
    "hunyuan_video", "hunyuan_video_15",
    "ltx_video_1", "ltx_video_2", "ltx_video_23", "ltx_video_25",
    "minimax_h3", "kandinsky_5", "kandinsky_6",
    "cogvideox", "mochi", "cosmos_7b", "cosmos_14b",
    "animatediff_sd15", "animatediff_sdxl",
})

_BRB_MAX_TRAIT_TRIGGERS = 6
_BRB_MULTI_CAST_WIDE_LENSES = ("lens_24mm_f8", "lens_35mm_f4")
_BRB_GENERIC_ANCHOR_TAGS = frozenset({
    "1girl", "1boy", "girl", "boy", "woman", "man",
    "2girls", "2boys", "3girls", "3boys", "4girls", "4boys",
    "solo", "person", "1person",
})
_BRB_GENERIC_COUNT_ANCHOR_RE = re.compile(
    r"^\d+\s*(?:girls?|boys?|women|men|persons?)$",
    re.IGNORECASE,
)
_BRB_OPAQUE_ANCHOR_RE = re.compile(r"^[A-Za-z0-9_-]{16,}$")
_BRB_BOILERPLATE_TRIGGERS = frozenset({
    "masterpiece", "best quality", "highres", "absurdres", "newest",
    "very aesthetic", "aesthetic", "amazing quality", "high quality",
    "ultra detailed", "extremely detailed", "solo", "solo focus",
    "1girl", "1boy", "2girls", "2boys", "3girls", "3boys", "4girls", "4boys",
    "multiple girls", "multiple boys", "couple", "duo", "trio", "group",
    "simple background", "white background", "black background",
    "grey background", "gray background", "gradient background",
    "transparent background", "plain background", "colored background",
    "looking at viewer", "looking away", "looking back", "looking to the side",
    "cowboy shot", "upper body", "portrait", "full body", "lower body",
    "close-up", "closeup", "score_9", "score_8_up", "score_7_up",
    "score_6_up", "score_5_up", "score_4_up", "source_anime",
    "rating_safe", "rating_explicit", "rating_questionable", "nsfw", "sfw",
})

_BRB_README_TEXT = """========================================================================
THE BIG RED BUTTON — EASTER EGG UNLOCKED
========================================================================

You found the Easter egg — the classified BRB manual inside the SSG Hub
Document Viewer (?) has been decrypted.

Open the (?) Document Viewer in ComfyUI (or visit /ssg/docs on your phone)
and select "The Big Red Button" for the full guide, including:
- How the 8-stage randomized pipeline works under the hood
- Batch runs & mobile /ssg/brb access
- Unlocking unfiltered (SFW + NSFW) rolls, model family filters & ntfy alerts
- Hidden Dev Mode (Matrix Sweep) triggers for Desktop & Mobile

By the way — we've noticed you still have another sealed file waiting to
be decrypted. Explore everything this module can do, and you might just
find the key.
========================================================================
"""


_BRB_DEFAULT_EXCLUDED_FAMILIES = frozenset({"ideogram4"})


def _get_matrix_image_family_keys(include_default_excluded: bool = True) -> list[str]:
    """Return all non-video image family keys from SSG_MODEL_MATRIX in matrix order."""
    keys = []
    for family_key, spec in SSG_MODEL_MATRIX.items():
        fk = str(family_key or "").strip()
        if not fk:
            continue
        if (
            fk.lower() in _VIDEO_FAMILY_KEYS
            or bool(getattr(spec, "is_video", False))
            or getattr(spec, "native_comfy_supported", True) is False
            or getattr(spec, "ssg_workflow_supported", True) is False
        ):
            continue
        if not include_default_excluded and fk.lower() in _BRB_DEFAULT_EXCLUDED_FAMILIES:
            continue
        keys.append(fk)
    return keys


def _normalize_family_key_list(raw_list) -> list[str]:
    if not isinstance(raw_list, list):
        return []
    cleaned = []
    seen = set()
    for item in raw_list:
        val = str(item or "").strip()
        if not val:
            continue
        low = val.lower()
        if low not in seen:
            seen.add(low)
            cleaned.append(val)
    return cleaned


def _read_brb_json_forgiving(path: str):
    """
    Read a JSON dict file while tolerating accidental trailing commas before ] or }.
    Returns (data_or_None, parse_error). If the file does not exist, returns (None, False).
    """
    if not path or not os.path.isfile(path):
        return None, False
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_text = f.read()
        sanitized = re.sub(r",\s*([\]}])", r"\1", raw_text)
        data = json.loads(sanitized)
        if isinstance(data, dict):
            return data, False
        print(
            f"[The Big Red Button] Warning: '{path}' did not contain a JSON object; "
            "leaving file untouched on disk."
        )
        return None, True
    except Exception as e:
        print(
            f"[The Big Red Button] Warning: could not parse '{path}' ({e}); "
            "leaving file untouched on disk."
        )
        return None, True


def _write_brb_state_atomic(persisted: dict) -> None:
    telemetry_dir = _get_brb_telemetry_dir()
    state_file = _get_brb_state_file()
    os.makedirs(telemetry_dir, exist_ok=True)
    tmp_path = f"{state_file}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(persisted, f, indent=2)
    os.replace(tmp_path, state_file)


def _load_brb_state() -> dict:
    matrix_families = _get_matrix_image_family_keys(include_default_excluded=True)
    default_allowed_families = _get_matrix_image_family_keys(include_default_excluded=False)
    state = {
        "initialized": False,
        "warning_strikes": 0,
        "allow_nsfw": "NO",
        "brb_manual_unlocked": False,
        "dispensary_drop_animation": False,
        "casting_couch_manual_unlocked": False,
        "matrix_sweep_code_awarded": False,
        "matrix_sweep_review_video": False,
        "allowed_model_families": list(default_allowed_families),
        "known_model_families": list(matrix_families),
    }

    data, parse_error = _read_brb_json_forgiving(_get_brb_state_file())
    if parse_error:
        return state

    needs_save = False
    persisted = {}

    if isinstance(data, dict):
        persisted = dict(data)
        if "initialized" in data:
            state["initialized"] = bool(data["initialized"])
        if "brb_manual_unlocked" in data:
            state["brb_manual_unlocked"] = bool(data["brb_manual_unlocked"])
        if "dispensary_drop_animation" in data:
            state["dispensary_drop_animation"] = _parse_optional_bool(data["dispensary_drop_animation"])
        if "casting_couch_manual_unlocked" in data:
            state["casting_couch_manual_unlocked"] = bool(data["casting_couch_manual_unlocked"])
        if "matrix_sweep_code_awarded" in data:
            state["matrix_sweep_code_awarded"] = bool(data["matrix_sweep_code_awarded"])
        if "matrix_sweep_review_video" in data:
            state["matrix_sweep_review_video"] = _parse_optional_bool(data["matrix_sweep_review_video"])
        if "warning_strikes" in data:
            try:
                state["warning_strikes"] = max(0, int(data["warning_strikes"]))
            except (TypeError, ValueError):
                pass
        if "allow_nsfw" in data:
            state["allow_nsfw"] = "" if data["allow_nsfw"] is None else str(data["allow_nsfw"])

        if "allowed_model_families" not in data or not isinstance(data.get("allowed_model_families"), list):
            state["allowed_model_families"] = list(default_allowed_families)
            state["known_model_families"] = list(matrix_families)
            needs_save = True
        else:
            allowed = _normalize_family_key_list(data["allowed_model_families"])
            if "known_model_families" not in data or not isinstance(data.get("known_model_families"), list):
                known = list(matrix_families)
                needs_save = True
            else:
                known = _normalize_family_key_list(data["known_model_families"])
                known_low = {k.lower() for k in known}
                allowed_low = {k.lower() for k in allowed}
                new_families = [fk for fk in matrix_families if fk.lower() not in known_low]
                if new_families:
                    for fk in new_families:
                        known.append(fk)
                        if (
                            fk.lower() not in allowed_low
                            and fk.lower() not in _BRB_DEFAULT_EXCLUDED_FAMILIES
                        ):
                            allowed.append(fk)
                            allowed_low.add(fk.lower())
                    needs_save = True
            state["allowed_model_families"] = allowed
            state["known_model_families"] = known
    else:
        needs_save = True

    if needs_save:
        persisted["initialized"] = state["initialized"]
        persisted["warning_strikes"] = state["warning_strikes"]
        persisted["allow_nsfw"] = state["allow_nsfw"]
        persisted["brb_manual_unlocked"] = state["brb_manual_unlocked"]
        persisted["dispensary_drop_animation"] = state["dispensary_drop_animation"]
        persisted["casting_couch_manual_unlocked"] = state["casting_couch_manual_unlocked"]
        persisted["matrix_sweep_code_awarded"] = state["matrix_sweep_code_awarded"]
        persisted["matrix_sweep_review_video"] = state["matrix_sweep_review_video"]
        persisted["allowed_model_families"] = list(state["allowed_model_families"])
        persisted["known_model_families"] = list(state["known_model_families"])
        try:
            _write_brb_state_atomic(persisted)
        except Exception as e:
            print(f"[The Big Red Button] Warning persisting telemetry state: {e}")

    return state


def _is_brb_nsfw_unlocked(state: dict) -> bool:
    if not isinstance(state, dict):
        return False
    if state.get("initialized") is not True:
        return False
    raw_val = state.get("allow_nsfw", "NO")
    clean_val = "" if raw_val is None else str(raw_val).strip().lower()
    return "no" not in clean_val


def _save_brb_state(updates: dict) -> dict:
    state_file = _get_brb_state_file()
    existing_raw, parse_error = _read_brb_json_forgiving(state_file)
    state = _load_brb_state()
    persisted = dict(existing_raw) if isinstance(existing_raw, dict) else {}
    persisted["initialized"] = state["initialized"]
    persisted["warning_strikes"] = state["warning_strikes"]
    persisted["allow_nsfw"] = state["allow_nsfw"]
    persisted["brb_manual_unlocked"] = state["brb_manual_unlocked"]
    persisted["dispensary_drop_animation"] = state["dispensary_drop_animation"]
    persisted["casting_couch_manual_unlocked"] = state["casting_couch_manual_unlocked"]
    persisted["matrix_sweep_code_awarded"] = state["matrix_sweep_code_awarded"]
    persisted["matrix_sweep_review_video"] = state["matrix_sweep_review_video"]
    persisted["allowed_model_families"] = list(state.get("allowed_model_families") or [])
    persisted["known_model_families"] = list(state.get("known_model_families") or [])

    if isinstance(existing_raw, dict):
        for ntfy_key in _BRB_NTFY_KEYS:
            if ntfy_key in existing_raw:
                persisted[ntfy_key] = existing_raw[ntfy_key]

    if isinstance(updates, dict):
        if "initialized" in updates:
            state["initialized"] = bool(updates["initialized"])
            persisted["initialized"] = state["initialized"]
        if "brb_manual_unlocked" in updates:
            state["brb_manual_unlocked"] = bool(updates["brb_manual_unlocked"])
            persisted["brb_manual_unlocked"] = state["brb_manual_unlocked"]
        if "dispensary_drop_animation" in updates:
            raw_dda = updates["dispensary_drop_animation"]
            state["dispensary_drop_animation"] = False if raw_dda is None else _parse_optional_bool(raw_dda)
            persisted["dispensary_drop_animation"] = state["dispensary_drop_animation"]
        if "casting_couch_manual_unlocked" in updates:
            state["casting_couch_manual_unlocked"] = bool(updates["casting_couch_manual_unlocked"])
            persisted["casting_couch_manual_unlocked"] = state["casting_couch_manual_unlocked"]
        if "matrix_sweep_code_awarded" in updates:
            state["matrix_sweep_code_awarded"] = bool(updates["matrix_sweep_code_awarded"])
            persisted["matrix_sweep_code_awarded"] = state["matrix_sweep_code_awarded"]
        if "matrix_sweep_review_video" in updates:
            raw_rv = updates["matrix_sweep_review_video"]
            state["matrix_sweep_review_video"] = False if raw_rv is None else _parse_optional_bool(raw_rv)
            persisted["matrix_sweep_review_video"] = state["matrix_sweep_review_video"]
        if "warning_strikes" in updates:
            try:
                state["warning_strikes"] = max(0, int(updates["warning_strikes"]))
                persisted["warning_strikes"] = state["warning_strikes"]
            except (TypeError, ValueError):
                pass
        if "allow_nsfw" in updates:
            state["allow_nsfw"] = "" if updates["allow_nsfw"] is None else str(updates["allow_nsfw"])
            persisted["allow_nsfw"] = state["allow_nsfw"]
        if "allowed_model_families" in updates and isinstance(updates["allowed_model_families"], list):
            state["allowed_model_families"] = _normalize_family_key_list(updates["allowed_model_families"])
            persisted["allowed_model_families"] = list(state["allowed_model_families"])
        if "known_model_families" in updates and isinstance(updates["known_model_families"], list):
            state["known_model_families"] = _normalize_family_key_list(updates["known_model_families"])
            persisted["known_model_families"] = list(state["known_model_families"])
        for ntfy_key in _BRB_NTFY_KEYS:
            if ntfy_key in updates:
                if updates[ntfy_key] is None:
                    persisted.pop(ntfy_key, None)
                else:
                    persisted[ntfy_key] = updates[ntfy_key]

    if parse_error:
        print(
            f"[The Big Red Button] Warning: skipping overwrite of '{state_file}' "
            "because the existing file failed JSON decoding."
        )
        return state

    try:
        _write_brb_state_atomic(persisted)
    except Exception as e:
        print(f"[The Big Red Button] Warning saving telemetry state: {e}")
    return state


_BRB_DESKTOP_HELPER_OPEN_URL = "http://127.0.0.1:8100/api/fs/open"


def _open_brb_output_folder_path(
    out_dir: str,
    *,
    helper_url: str = _BRB_DESKTOP_HELPER_OPEN_URL,
    timeout: float = 1.2,
) -> str:
    """
    Open the Big Red Button output folder.
    On Windows, first delegate to the logged-in Desktop Session Helper so
    Explorer opens in the interactive desktop session (even if ComfyUI was
    launched headless in Session 0), falling back to a direct local process.
    """
    if os.name == "nt":
        try:
            payload = json.dumps({"path": out_dir}).encode("utf-8")
            req = urllib.request.Request(
                helper_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", None)
                if status is None and hasattr(resp, "getcode"):
                    status = resp.getcode()
                raw_body = resp.read()
            if status == 200:
                data = json.loads(raw_body.decode("utf-8")) if raw_body else {}
                if isinstance(data, dict) and data.get("ok") is True:
                    return "desktop_session_helper"
        except Exception:
            pass

        subprocess.Popen(["explorer.exe", os.path.normpath(out_dir)])
        return "local_process"

    opener = "open" if sys.platform == "darwin" else "xdg-open"
    subprocess.Popen([opener, out_dir])
    return "local_process"


if PromptServer is not None and getattr(PromptServer, "instance", None) is not None and web is not None:
    @PromptServer.instance.routes.get("/ssg/brb/state")
    async def _handle_brb_get_state(request):
        return web.json_response(_load_brb_state())

    @PromptServer.instance.routes.post("/ssg/brb/state")
    async def _handle_brb_post_state(request):
        try:
            body = await request.json()
            if not isinstance(body, dict):
                return web.json_response({"error": "Invalid JSON payload"}, status=400)
            updated = _save_brb_state(body)
            return web.json_response(updated)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    @PromptServer.instance.routes.get("/ssg/brb/reaper_avatar")
    async def _handle_brb_reaper_avatar(request):
        if os.path.isfile(BRB_REAPER_AVATAR_PATH):
            return web.FileResponse(BRB_REAPER_AVATAR_PATH)
        return web.Response(status=404, text="Not found")

    @PromptServer.instance.routes.post("/ssg/brb/open_output_folder")
    async def _handle_brb_open_output_folder(request):
        try:
            out_dir = _ensure_brb_output_and_readme(is_first_init=False)
            handled_by = _open_brb_output_folder_path(out_dir)
            return web.json_response({"success": True, "path": out_dir, "handled_by": handled_by})
        except Exception as e:
            return web.json_response({"success": False, "error": str(e)}, status=500)

    @PromptServer.instance.routes.post("/ssg/brb/arm_matrix_sweep")
    async def _handle_brb_arm_matrix_sweep(request):
        try:
            body = {}
            try:
                raw_body = await request.json()
                if isinstance(raw_body, dict):
                    body = raw_body
            except Exception:
                body = {}
            source = str(body.get("source") or request.query.get("source") or "canvas").strip().lower()
            session_subpath = body.get("session_subpath") or request.query.get("session_subpath")
            plan = _build_matrix_sweep_plan(source=source, session_subpath=session_subpath)
            return web.json_response({
                "success": True,
                "total_runs": int(plan.get("total_runs", 0)),
                "installed_families": int(plan.get("installed_families", 0)),
                "skipped_families": int(plan.get("skipped_families_count", 0)),
                "sweep_subfolder": str(plan.get("sweep_subfolder", "")),
                "session_subpath": str(plan.get("session_subpath", "")),
                "source": str(plan.get("source", source)),
            })
        except Exception as e:
            return web.json_response({"success": False, "error": str(e)}, status=500)

    @PromptServer.instance.routes.post("/ssg/brb/cancel_matrix_sweep")
    async def _handle_brb_cancel_matrix_sweep(request):
        try:
            plan = _load_sweep_plan()
            if isinstance(plan, dict) and plan.get("sweep_dir"):
                counts = _compute_matrix_sweep_counts(plan)
                plan["completed_count"] = counts["completed"]
                plan["passed_count"] = counts["passed"]
                plan["failed_count"] = counts["failed"]
                plan["skipped_count"] = counts["skipped"]
                plan["status"] = "CANCELLED"
                plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                _write_matrix_sweep_summary(plan)
                _notify_matrix_sweep_summary(plan, cancelled=True)
            cancelled = _clear_sweep_plan()
            return web.json_response({"success": True, "cancelled": bool(cancelled)})
        except Exception as e:
            return web.json_response({"success": False, "error": str(e)}, status=500)

    def _enrich_preferred_sweep_items(items: list) -> list:
        return [
            {
                "path": it["path"],
                "family": it["family"],
                "family_label": resolve_sweep_family_display_label(it["family"]) if it.get("family") else "",
                "stem": os.path.splitext(os.path.basename(it["path"]))[0],
            }
            for it in (items or [])
        ]

    @PromptServer.instance.routes.get("/ssg/brb/matrix_sweep_preferences")
    async def _handle_brb_get_sweep_preferences(request):
        try:
            items = load_preferred_sweep_loras()
            enriched = _enrich_preferred_sweep_items(items)
            return web.json_response({
                "status": "success",
                "max_items": MAX_PREFERRED_SWEEP_LORAS,
                "count": len(enriched),
                "items": enriched,
            })
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.post("/ssg/brb/matrix_sweep_preferences")
    async def _handle_brb_post_sweep_preferences(request):
        try:
            body = await request.json()
            if not isinstance(body, dict):
                return web.json_response({"status": "error", "error": "Invalid JSON payload"}, status=400)
            action = str(body.get("action") or "").strip().lower()
            if action == "clear":
                saved = save_preferred_sweep_loras([], strict_cap=False)
                enriched = _enrich_preferred_sweep_items(saved)
                return web.json_response({
                    "status": "success",
                    "max_items": MAX_PREFERRED_SWEEP_LORAS,
                    "count": 0,
                    "items": enriched,
                })
            if action == "toggle":
                path = str(body.get("path") or "").strip()
                family = str(body.get("family") or "").strip()
                res = toggle_preferred_sweep_lora(path=path, family=family)
                enriched = _enrich_preferred_sweep_items(res["items"])
                return web.json_response({
                    "status": "success",
                    "selected": bool(res["selected"]),
                    "max_items": MAX_PREFERRED_SWEEP_LORAS,
                    "count": len(enriched),
                    "items": enriched,
                })
            if "items" in body and isinstance(body["items"], list):
                saved = save_preferred_sweep_loras(body["items"], strict_cap=True)
                enriched = _enrich_preferred_sweep_items(saved)
                return web.json_response({
                    "status": "success",
                    "max_items": MAX_PREFERRED_SWEEP_LORAS,
                    "count": len(enriched),
                    "items": enriched,
                })
            return web.json_response({"status": "error", "error": "Expected 'items' list or 'action' ('toggle'|'clear')"}, status=400)
        except ValueError as ve:
            return web.json_response(
                {"status": "error", "code": "max_limit", "error": str(ve), "max_items": MAX_PREFERRED_SWEEP_LORAS},
                status=400,
            )
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.get("/ssg/brb/matrix_sweep_character_loras")
    async def _handle_brb_get_sweep_character_loras(request):
        try:
            import asyncio
            force_refresh = str(request.query.get("refresh") or "").strip().lower() in ("1", "true", "yes")
            payload = await asyncio.to_thread(build_matrix_sweep_character_lora_catalog, force_refresh)
            return web.json_response(payload)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.get("/ssg/brb/surgical/folders")
    async def _handle_brb_surgical_folders(request):
        try:
            import asyncio
            folders = await asyncio.to_thread(list_surgical_sweep_folders)
            default_dir = folders[0]["sweep_dir"] if folders else ""
            return web.json_response({
                "status": "success",
                "default_sweep_dir": default_dir,
                "count": len(folders),
                "folders": folders,
            })
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.get("/ssg/brb/surgical/sidecars")
    async def _handle_brb_surgical_sidecars(request):
        try:
            import asyncio
            sweep_dir = request.query.get("sweep_dir")
            session_subpath = request.query.get("session_subpath")
            payload = await asyncio.to_thread(
                list_surgical_sidecars,
                sweep_dir=sweep_dir,
                session_subpath=session_subpath,
            )
            return web.json_response({"status": "success", **payload})
        except FileNotFoundError as fnf:
            return web.json_response({"status": "error", "error": str(fnf)}, status=404)
        except ValueError as ve:
            return web.json_response({"status": "error", "error": str(ve)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.post("/ssg/brb/surgical/parse")
    async def _handle_brb_surgical_parse(request):
        try:
            import asyncio
            body = await request.json()
            if not isinstance(body, dict):
                return web.json_response({"status": "error", "error": "Invalid JSON payload"}, status=400)
            sidecar_path = (
                body.get("sidecar_path")
                or body.get("source_sidecar")
                or body.get("filename")
                or ""
            )
            sweep_dir = body.get("sweep_dir")
            session_subpath = body.get("session_subpath")
            parsed = await asyncio.to_thread(
                parse_surgical_sidecar,
                sidecar_path=sidecar_path,
                sweep_dir=sweep_dir,
                session_subpath=session_subpath,
            )
            return web.json_response({"status": "success", **parsed})
        except FileNotFoundError as fnf:
            return web.json_response({"status": "error", "error": str(fnf)}, status=404)
        except ValueError as ve:
            return web.json_response({"status": "error", "error": str(ve)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    @PromptServer.instance.routes.post("/ssg/brb/surgical/arm")
    async def _handle_brb_surgical_arm(request):
        try:
            import asyncio
            body = await request.json()
            if not isinstance(body, dict):
                return web.json_response({"success": False, "status": "error", "error": "Invalid JSON payload"}, status=400)
            raw_jobs = body.get("jobs")
            sweep_dir = body.get("sweep_dir")
            session_subpath = body.get("session_subpath")
            source = str(body.get("source") or request.query.get("source") or "canvas").strip().lower()
            plan = await asyncio.to_thread(
                build_surgical_sweep_plan,
                raw_jobs,
                sweep_dir=sweep_dir,
                session_subpath=session_subpath,
                source=source,
            )
            return web.json_response({
                "success": True,
                "status": "success",
                "surgical_mode": True,
                "total_runs": int(plan.get("total_runs", 0)),
                "parent_sweep_subfolder": str(plan.get("parent_sweep_subfolder", "")),
                "sweep_subfolder": str(plan.get("sweep_subfolder", "")),
                "session_subpath": str(plan.get("session_subpath", "")),
                "source": str(plan.get("source", source)),
                "summary_file": SURGICAL_SUMMARY_FILENAME,
            })
        except FileNotFoundError as fnf:
            return web.json_response({"success": False, "status": "error", "error": str(fnf)}, status=404)
        except ValueError as ve:
            return web.json_response({"success": False, "status": "error", "error": str(ve)}, status=400)
        except Exception as e:
            return web.json_response({"success": False, "status": "error", "error": str(e)}, status=500)


@contextmanager
def _isolated_bus_lane_99():
    orig_core_parse = ssg_prompt_core.parse_bus_lane
    target_modules = (
        ssg_prompt_core,
        mod_omnibus,
        mod_lora,
        mod_lip,
        mod_hmb,
        mod_catfish,
        mod_spit,
        mod_money,
    )
    saved_refs = {}

    def _brb_parse_bus_lane(target_socket="Lane 1", default=1, deck_config=None):
        if target_socket == BRB_LANE or target_socket == BRB_SOCKET:
            return BRB_LANE
        if isinstance(deck_config, dict) and deck_config.get("bus_lane") == BRB_LANE:
            return BRB_LANE
        if isinstance(deck_config, str) and (
            '"bus_lane": 99' in deck_config or '"bus_lane":99' in deck_config
        ):
            return BRB_LANE
        return orig_core_parse(target_socket, default=default, deck_config=deck_config)

    SSG_BACKEND_BUS[BRB_LANE] = {}
    try:
        for mod in target_modules:
            if hasattr(mod, "parse_bus_lane"):
                saved_refs[mod] = getattr(mod, "parse_bus_lane")
                setattr(mod, "parse_bus_lane", _brb_parse_bus_lane)
        yield BRB_LANE
    finally:
        for mod, fn in saved_refs.items():
            try:
                setattr(mod, "parse_bus_lane", fn)
            except Exception:
                pass
        SSG_BACKEND_BUS.pop(BRB_LANE, None)


def _purge_vram_and_ram():
    try:
        if hasattr(mod_hmb, "clear_cached_segmenters"):
            mod_hmb.clear_cached_segmenters()
    except Exception:
        pass
    try:
        from . import mug_shot as _mod_mugshot
        if hasattr(_mod_mugshot, "clear_cached_segmenters"):
            _mod_mugshot.clear_cached_segmenters()
    except Exception:
        pass
    try:
        mm.unload_all_models()
    except Exception:
        pass
    try:
        mm.soft_empty_cache()
    except Exception:
        pass
    gc.collect()
    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def _ensure_brb_output_and_readme(is_first_init: bool = False, state: dict = None) -> str:
    output_dir = os.path.join(folder_paths.get_output_directory(), BRB_SUBFOLDER)
    os.makedirs(output_dir, exist_ok=True)
    telemetry_dir = _get_brb_telemetry_dir()
    state_file = _get_brb_state_file()
    telemetry_readme_path = os.path.join(telemetry_dir, "The_Big_Red_Button.txt")
    if is_first_init:
        readme_path = os.path.join(output_dir, "The_Big_Red_Button.txt")
        if not os.path.exists(readme_path):
            try:
                with open(readme_path, "w", encoding="utf-8") as f:
                    f.write(_BRB_README_TEXT)
            except Exception as e:
                print(f"[The Big Red Button] Warning: could not write readme: {e}")
        if not os.path.exists(telemetry_readme_path):
            try:
                os.makedirs(telemetry_dir, exist_ok=True)
                with open(telemetry_readme_path, "w", encoding="utf-8") as f:
                    f.write(_BRB_README_TEXT)
            except Exception as e:
                print(f"[The Big Red Button] Warning: could not write telemetry readme backup: {e}")
    else:
        if state is None and os.path.isfile(state_file):
            state = _load_brb_state()
        if isinstance(state, dict) and state.get("initialized") is True and not os.path.exists(telemetry_readme_path):
            try:
                os.makedirs(telemetry_dir, exist_ok=True)
                with open(telemetry_readme_path, "w", encoding="utf-8") as f:
                    f.write(_BRB_README_TEXT)
            except Exception as e:
                print(f"[The Big Red Button] Warning: could not write telemetry readme backup: {e}")
    return output_dir


def _is_distilled_model(family_key: str, spec=None) -> bool:
    try:
        from ssg_model_matrix import is_distilled_family
        return bool(is_distilled_family(family_key, spec))
    except Exception:
        fk = str(family_key or "").strip().lower()
        if any(tok in fk for tok in ("turbo", "lightning", "schnell", "fast")):
            return True
        if spec is not None:
            base_steps = int(getattr(spec, "baseline_steps", 25) or 25)
            if base_steps <= 12:
                return True
        return False


def _is_full_base_model_for_crowd(family_key: str, spec=None) -> bool:
    fk = str(family_key or "").strip().lower()
    # Legacy UNets (SD 1.5 / SD 2.1) do not engage V8 Multi-Pass and cannot reliably
    # render 4-cast regional sweeps without empty rooms; keep them on solo/duo slots.
    if fk in ("sd15", "sd2"):
        return False
    if _is_distilled_model(family_key, spec):
        return False
    base_steps = int(getattr(spec, "baseline_steps", 0) or 0) if spec is not None else 0
    return base_steps == 0 or base_steps >= 13


def _inspect_candidate_compatibility(model_name: str, full_path: str = "") -> dict:
    """
    Delegates all file-level compatibility and missing-loader checks directly
    to Model Omnibus's single authoritative gate.
    """
    clean_name = str(model_name or "").replace("\\", "/").strip()
    probe_path = full_path or (mod_omnibus._resolve_model_file_path(clean_name) if clean_name and clean_name != "None" else "")
    info = mod_omnibus._inspect_model_compatibility(probe_path or clean_name, model_identifier=clean_name)
    if isinstance(info, dict):
        return info
    return {"compatible": True, "badge": "", "reason": ""}


_BRB_EXCLUDED_T2I_MODEL_RE = re.compile(
    r"(?:_edit(?=$|[_\-\s./\d])|-edit(?=$|[_\-\s./\d])"
    r"|(?:^|[_\-\s./])(?:edit|kontext|inpaint(?:ing)?|canny|depth|redux|fill|upsampler)(?:$|[_\-\s./\d]))",
    re.IGNORECASE,
)
_BRB_STANDALONE_VAE_RE = re.compile(
    r"(?:^|[_\-\s./])vae(?:$|[_\-\s./\d])",
    re.IGNORECASE,
)


def _is_excluded_t2i_model(clean_str: str, stem: str) -> bool:
    """
    Excludes dedicated image-editing, control, utility, and standalone VAE files
    from random T2I rolls and Matrix Sweeps.
    """
    if _BRB_EXCLUDED_T2I_MODEL_RE.search(stem) or _BRB_EXCLUDED_T2I_MODEL_RE.search(clean_str):
        return True
    stem_low = stem.lower()
    if _BRB_STANDALONE_VAE_RE.search(stem_low) and not any(
        ok in stem_low for ok in ("bakedvae", "baked_vae", "baked-vae", "novae", "no_vae", "no-vae", "withvae", "with_vae")
    ):
        return True
    return False


def _collect_compatible_image_models(cast_count: int = 1, allowed_families=None) -> list:
    raw_models = mod_omnibus.get_aggregated_model_list()
    avail_clips = [c for c in mod_omnibus.get_clean_file_list("clip") if c and c != "None"]
    avail_vaes = [v for v in mod_omnibus._get_available_vae_list() if v and v != "None"]
    clip_set = set(avail_clips)
    vae_set = set(avail_vaes)
    normalized_allowed = (
        {str(fk or "").strip().lower() for fk in allowed_families if str(fk or "").strip()}
        if allowed_families is not None
        else None
    )

    candidates = []
    for model_str in raw_models:
        if not model_str or model_str == "None":
            continue
        clean_str = model_str.replace("\\", "/").strip()
        prefix, _, rel_path = clean_str.partition("/")
        if not rel_path:
            rel_path = prefix

        full_path = mod_omnibus._resolve_model_file_path(clean_str)
        if not full_path or not os.path.isfile(full_path):
            continue

        stem = os.path.splitext(os.path.basename(rel_path))[0]
        if _is_excluded_t2i_model(clean_str, stem):
            continue

        compat_info = _inspect_candidate_compatibility(clean_str, full_path)
        if compat_info.get("compatible") is False:
            continue

        family_key = mod_omnibus._resolve_family_with_priority(full_path, clean_str)

        if normalized_allowed is not None and str(family_key or "").strip().lower() not in normalized_allowed:
            continue

        spec = get_model_family_spec(family_key)
        if (
            bool(getattr(spec, "is_video", False))
            or family_key in _VIDEO_FAMILY_KEYS
            or getattr(spec, "native_comfy_supported", True) is False
            or getattr(spec, "ssg_workflow_supported", True) is False
        ):
            continue

        # Distilled / Turbo guardrail for 3+ character casts: require full base models (baseline_steps >= 16)
        if int(cast_count or 1) >= 3 and not _is_full_base_model_for_crowd(family_key, spec):
            continue

        # Inspect .safetensors header components even for Checkpoints/ so partial checkpoints
        # (_noCLIP, PixArt .pth, etc.) still auto-pair external CLIP/VAE instead of failing later.
        header_comps = mod_omnibus._inspect_checkpoint_components(full_path)
        if header_comps is not None:
            has_embedded_clip, has_embedded_vae = header_comps
        else:
            fmt_dist = str(getattr(spec, "format_distribution", "") or "").strip().lower()
            stem_low = stem.lower()
            is_non_st_monolithic = (
                prefix == "Checkpoints"
                and not rel_path.lower().endswith(".gguf")
                and fmt_dist != "split"
                and not any(tok in stem_low for tok in ("noclip", "no_clip", "no-clip"))
            )
            has_embedded_clip = is_non_st_monolithic
            has_embedded_vae = is_non_st_monolithic

        clip1, clip2, clip3, vae_name = "None", "None", "None", "None"
        is_modular_partial = (prefix != "Checkpoints") and not (has_embedded_clip and has_embedded_vae)

        if not has_embedded_clip or not has_embedded_vae or is_modular_partial:
            suggested = mod_omnibus._suggest_pairings_from_matrix(family_key, avail_clips, avail_vaes)

            def _pick_valid(sugg_val, valid_set):
                g_v = str(sugg_val or "").replace("\\", "/").strip()
                if g_v and g_v != "None" and g_v in valid_set:
                    return g_v
                return "None"

            if not has_embedded_clip:
                topo = str(getattr(spec, "encoder_topology", "single") or "single").lower()
                clip1 = _pick_valid(suggested.get("clip_name1"), clip_set)
                if clip1 == "None":
                    continue
                if is_aux_clip_required(family_key) or topo in ("dual", "triple"):
                    clip2 = _pick_valid(suggested.get("clip_name2"), clip_set)
                    if clip2 == "None" or clip2 == clip1:
                        continue
                if topo == "triple":
                    clip3 = _pick_valid(suggested.get("clip_name3"), clip_set)
                    if clip3 == "None" or clip3 in (clip1, clip2):
                        continue
            if not has_embedded_vae:
                vae_name = _pick_valid(suggested.get("vae_name"), vae_set)
                if vae_name == "None":
                    continue
            elif is_modular_partial:
                # Modular Diffusion_Models/ file with embedded VAE but no CLIP (e.g. sd3.5_large_turbo):
                # prefer explicit matching external VAE (e.g. sd3_vae) when installed; otherwise rely on
                # Pathway B's embedded-VAE extraction.
                ext_vae = _pick_valid(suggested.get("vae_name"), vae_set)
                if ext_vae != "None":
                    vae_name = ext_vae

        candidates.append({
            "model_name": clean_str,
            "stem": stem,
            "family_key": family_key,
            "spec": spec,
            "clip_name1": clip1,
            "clip_name2": clip2,
            "clip_name3": clip3,
            "vae_name": vae_name,
        })

    return candidates


_FIRST_INIT_STANDARD_FAMILIES = frozenset({
    "sdxl_base",
    "sdxl_turbo",
    "sdxl_lightning",
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
    "pony_v6",
})
_FIRST_INIT_FLUX_FAMILIES = frozenset({
    "flux_dev",
    "flux_schnell",
    "flux_fast",
})
_FIRST_INIT_QUANT_TOKENS = (
    "fp8", "q8", "q6", "q5", "q4", "gguf", "nf4", "nvfp4", "int8", "int4",
)
_FIRST_INIT_LORA_BIAS_CONFIG = {
    "enabled": True,
    "mode": "popularity_weighted",
    "min_candidates": 2,
    "min_scored": 1,
    "min_coverage": 0.10,
    "power": 1.25,
}
_FIRST_INIT_FALLBACK_VRAM_GB = 8.0


def _detect_gpu_vram_gb() -> tuple[float, float, str]:
    """
    Query total and free GPU VRAM (in GiB) via ComfyUI's model_management first,
    falling back to torch.cuda, and returning (0.0, 0.0, "unavailable") if neither works.
    """
    total_bytes = 0.0
    free_bytes = 0.0
    source = "unavailable"
    device = None
    try:
        device = mm.get_torch_device() if hasattr(mm, "get_torch_device") else None
    except Exception:
        device = None

    try:
        if hasattr(mm, "get_total_memory"):
            val = float(mm.get_total_memory(device) or 0.0)
            if val > 0.0:
                total_bytes = val
                source = "model_management"
        if hasattr(mm, "get_free_memory"):
            val = float(mm.get_free_memory(device) or 0.0)
            if val > 0.0:
                free_bytes = val
                source = "model_management"
    except Exception:
        pass

    if total_bytes <= 0.0 or free_bytes <= 0.0:
        try:
            if torch.cuda.is_available():
                if free_bytes <= 0.0 or total_bytes <= 0.0:
                    cu_free, cu_total = torch.cuda.mem_get_info()
                    if free_bytes <= 0.0 and float(cu_free or 0.0) > 0.0:
                        free_bytes = float(cu_free)
                        if "torch.cuda" not in source:
                            source = "torch.cuda" if source == "unavailable" else f"{source}+torch.cuda"
                    if total_bytes <= 0.0 and float(cu_total or 0.0) > 0.0:
                        total_bytes = float(cu_total)
                        if "torch.cuda" not in source:
                            source = "torch.cuda" if source == "unavailable" else f"{source}+torch.cuda"
                if total_bytes <= 0.0:
                    props = torch.cuda.get_device_properties(0)
                    cu_prop_total = float(getattr(props, "total_memory", 0.0) or 0.0)
                    if cu_prop_total > 0.0:
                        total_bytes = cu_prop_total
                        if "torch.cuda" not in source:
                            source = "torch.cuda" if source == "unavailable" else f"{source}+torch.cuda"
        except Exception:
            pass

    gib = float(1024 ** 3)
    return (total_bytes / gib if total_bytes > 0.0 else 0.0, free_bytes / gib if free_bytes > 0.0 else 0.0, source)


def _is_first_init_preferred_family(cand: dict) -> bool:
    fk = str(cand.get("family_key") or "").strip().lower()
    if fk in _FIRST_INIT_STANDARD_FAMILIES:
        return True
    if fk in _FIRST_INIT_FLUX_FAMILIES:
        probe = f"{cand.get('model_name') or ''} {cand.get('stem') or ''}".lower()
        return any(tok in probe for tok in _FIRST_INIT_QUANT_TOKENS)
    return False


def _read_model_popularity_score(cand: dict) -> float:
    full_path = str(cand.get("full_path") or "").strip()
    if not full_path:
        model_name = str(cand.get("model_name") or "").strip()
        if model_name:
            try:
                full_path = str(mod_omnibus._resolve_model_file_path(model_name) or "").strip()
            except Exception:
                full_path = ""
    if not full_path or not os.path.isfile(full_path):
        return 0.0
    try:
        sig = read_lora_popularity_signals(full_path)
        if isinstance(sig, dict) and sig.get("has_popularity_data"):
            return float(compute_lora_popularity_score(sig))
    except Exception:
        pass
    try:
        meta = mod_omnibus._read_model_sidecar_metadata(full_path, asset_name=str(cand.get("model_name") or ""))
        raw = meta.get("raw") if isinstance(meta, dict) and isinstance(meta.get("raw"), dict) else {}
        civ = raw.get("civitai") if isinstance(raw.get("civitai"), dict) else {}
        stats = civ.get("stats") if isinstance(civ.get("stats"), dict) else (raw.get("stats") if isinstance(raw.get("stats"), dict) else {})
        if stats:
            fallback_sig = {
                "download_count": stats.get("downloadCount") or stats.get("downloads") or stats.get("download_count") or 0.0,
                "thumbs_up_count": stats.get("thumbsUpCount") or stats.get("thumbs_up_count") or 0.0,
                "favorite_count": stats.get("favoriteCount") or stats.get("favorite_count") or 0.0,
                "rating": stats.get("rating") or 0.0,
                "rating_count": stats.get("ratingCount") or stats.get("rating_count") or 0.0,
            }
            return float(compute_lora_popularity_score(fallback_sig))
    except Exception:
        pass
    return 0.0


def _select_first_init_candidates(candidates: list, rng: random.Random) -> list:
    """
    VRAM-safe, quality-aware candidate ordering for the one-time first BRB run:
    1) Detect total/free GPU VRAM (with conservative fallback).
    2) Filter candidates whose file size + CLIP/VAE runtime headroom comfortably fit.
    3) Prefer higher-scored models when local Civitai sidecar metadata is present,
       falling back cleanly to reliable standard families (SDXL, Illustrious, Flux FP8).
    """
    if not candidates:
        return []

    total_gb, free_gb, vram_src = _detect_gpu_vram_gb()
    if total_gb > 0.0 and free_gb > 0.0:
        budget_gb = min(total_gb, free_gb)
    elif total_gb > 0.0:
        budget_gb = total_gb
    elif free_gb > 0.0:
        budget_gb = free_gb
    else:
        budget_gb = _FIRST_INIT_FALLBACK_VRAM_GB

    enriched = []
    fitting = []
    for cand in candidates:
        full_path = str(cand.get("full_path") or "").strip()
        if not full_path:
            model_name = str(cand.get("model_name") or "").strip()
            if model_name:
                try:
                    full_path = str(mod_omnibus._resolve_model_file_path(model_name) or "").strip()
                except Exception:
                    full_path = ""
        file_gb = 0.0
        if full_path and os.path.isfile(full_path):
            try:
                file_gb = os.path.getsize(full_path) / float(1024 ** 3)
            except OSError:
                file_gb = 0.0

        has_ext_clip = str(cand.get("clip_name1") or "None").strip() not in ("", "None")
        headroom_gb = 1.5 if has_ext_clip else 0.75
        max_file_gb = max(0.5, budget_gb * 0.95 - headroom_gb)

        fk = str(cand.get("family_key") or "").strip().lower()
        name_probe = f"{cand.get('model_name') or ''} {cand.get('stem') or ''}".lower()
        is_quant = any(tok in name_probe for tok in _FIRST_INIT_QUANT_TOKENS)
        is_heavy_dit = fk.startswith(("flux", "qwen_image", "ideogram", "ernie_image", "moss_image", "sd35_large"))
        fits_vram = (file_gb <= 0.0 or file_gb <= max_file_gb) and not (is_heavy_dit and not is_quant and budget_gb < 16.0)

        pop_score = _read_model_popularity_score(cand)
        is_pref_family = _is_first_init_preferred_family(cand)
        row = {
            "cand": cand,
            "file_gb": file_gb,
            "pop_score": pop_score,
            "is_pref_family": is_pref_family,
            "fits_vram": fits_vram,
        }
        enriched.append(row)
        if fits_vram:
            fitting.append(row)

    used_fallback = False
    active_rows = fitting
    if not active_rows:
        used_fallback = True
        active_rows = sorted(
            enriched,
            key=lambda r: (
                0 if r["is_pref_family"] else 1,
                r["file_gb"] if r["file_gb"] > 0.0 else 999.0,
            ),
        )[:3]

    scored_pref = [r for r in active_rows if r["pop_score"] > 0.0 and r["is_pref_family"]]
    scored_other = [r for r in active_rows if r["pop_score"] > 0.0 and not r["is_pref_family"]]
    unscored_pref = [r for r in active_rows if r["pop_score"] <= 0.0 and r["is_pref_family"]]
    unscored_other = [r for r in active_rows if r["pop_score"] <= 0.0 and not r["is_pref_family"]]

    def _sort_scored(rows):
        rng.shuffle(rows)
        rows.sort(key=lambda r: r["pop_score"], reverse=True)
        return [r["cand"] for r in rows]

    ordered = []
    ordered.extend(_sort_scored(scored_pref))
    ordered.extend(_sort_scored(scored_other))
    ordered.extend(_order_candidates_family_first([r["cand"] for r in unscored_pref], rng))
    ordered.extend(_order_candidates_family_first([r["cand"] for r in unscored_other], rng))

    print(
        f"[The Big Red Button] First-init VRAM guard ({vram_src}): "
        f"total={total_gb:.1f}GB, free={free_gb:.1f}GB, budget={budget_gb:.1f}GB, "
        f"fitting={len(fitting)}/{len(enriched)}, scored={len(scored_pref) + len(scored_other)}, "
        f"fallback={used_fallback}"
    )
    return ordered


_BRB_PURE_HAIRSTYLE_TRAIT_RE = re.compile(
    r"^(?:"
    r"(?:(?:very|absurdly|extra|shoulder[\s-]+length|waist[\s-]+length|hip[\s-]+length|long|short|medium|dark|light|pale|bright|deep|pastel|platinum|blonde|black|white|silver|grey|gray|red|blue|pink|purple|green|brown|orange|aqua|multicolored|two[\s-]+tone|gradient|streaked|split[\s-]+color|wavy|curly|straight|spiky|messy|fluffy|flowing|floating|slicked[\s-]+back|braided|tied|parted|drill)[\s-]+)+hair"
    r"|(?:(?:high|low|side|short|long|twin|single|french|crown|double|blunt|swept|parted|crossed|thick|asymmetrical)[\s-]+)*(?:braids?|ponytails?|twin[\s-]*tails?|twintails?|hair[\s-]+buns?|buns?|topknot|chignon|ringlets|bangs|sidelocks|ahoge|undercut|updo|half[\s-]+updo|dreadlocks|cornrows|afro|mohawk|mullet)"
    r"|(?:hime|bob|pixie|wolf|buzz)[\s-]+cut"
    r"|hair[\s-]+(?:between[\s-]+eyes|over[\s-]+(?:one[\s-]+)?eyes?|intakes|bun|rings|tubes|bells|ornament|clip|ribbon|bow|flower)"
    r"|(?:one|two)[\s-]+side[\s-]+up"
    r")$",
    re.IGNORECASE,
)


def _is_valid_brb_character_anchor(anchor) -> bool:
    clean = str(anchor or "").strip()
    if len(clean) < 2:
        return False
    if not any(ch.isalpha() for ch in clean):
        return False
    norm = " ".join(clean.lower().replace("_", " ").split())
    if norm in _BRB_GENERIC_ANCHOR_TAGS or _BRB_GENERIC_COUNT_ANCHOR_RE.fullmatch(norm):
        return False
    if hasattr(mod_lora, "_is_opaque_hash_stem") and mod_lora._is_opaque_hash_stem(clean):
        return False
    if (
        " " not in clean
        and _BRB_OPAQUE_ANCHOR_RE.fullmatch(clean)
        and any(ch.isdigit() for ch in clean)
        and any(ch.isupper() for ch in clean)
    ):
        return False
    is_alnum = hasattr(mod_lora, "_is_alphanumeric_mixed_trigger") and mod_lora._is_alphanumeric_mixed_trigger(clean)
    if not is_alnum:
        base_no_paren = re.sub(r"\s*\([^)]*\)", "", norm).strip()
        if _BRB_PURE_HAIRSTYLE_TRAIT_RE.fullmatch(norm) or (base_no_paren and _BRB_PURE_HAIRSTYLE_TRAIT_RE.fullmatch(base_no_paren)):
            return False
        non_id_exact = getattr(mod_lora, "_CHAR_NON_IDENTITY_EXACT", None)
        if isinstance(non_id_exact, (set, frozenset)) and (
            norm in non_id_exact or (base_no_paren and base_no_paren in non_id_exact)
        ):
            return False
        for regex_attr in (
            "_PHYS_SECONDARY_HAIRSTYLE_RE",
            "_PHYS_CORE_HAIR_COLOR_RE",
            "_PHYS_CORE_EYE_RE",
            "_PHYS_SECONDARY_TRAIT_RE",
            "_PHYS_CORE_STATURE_BUILD_RE",
            "_CHAR_NON_IDENTITY_RE",
        ):
            rx = getattr(mod_lora, regex_attr, None)
            if rx is not None and (rx.fullmatch(norm) or (base_no_paren and rx.fullmatch(base_no_paren))):
                return False
    return True


_BRB_NON_CHARACTER_LORA_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:unlocked|uncensor(?:ed)?|concept|slider|helper|detail(?:er)?|enhancer|styles?|poses?|attire|outfits?|costumes?)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_BRB_MULTI_CHAR_STEM_RE = re.compile(
    r"(?:__and__|_and_|__and_|_and__|(?:^|[\s_\-./()\[\]])(?:duo|trio|group|couple|twins|character[\s_-]*pack|all[\s_-]*in[\s_-]*one|\d+[\s_-]*in[\s_-]*1)(?:$|[\s_\-./()\[\]]))",
    re.IGNORECASE,
)
_BRB_MULTI_CHAR_TAG_RE = re.compile(
    r"\b(?:2girls|3girls|4girls|5girls|2boys|3boys|4boys|5boys|multiple\s+girls|multiple\s+boys|couple|duo|trio|group)\b",
    re.IGNORECASE,
)


def _extract_brb_meta_category_tags(meta: dict) -> list[str]:
    tags = []
    seen = set()

    def _add(val):
        if not val:
            return
        if isinstance(val, str):
            for part in val.split(","):
                clean = part.strip().lower()
                if clean and clean not in seen:
                    seen.add(clean)
                    tags.append(clean)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    _add(item)
                elif isinstance(item, dict):
                    _add(item.get("name") or item.get("tag"))

    _add(meta.get("category_tags"))
    raw_json = meta.get("raw_json")
    if isinstance(raw_json, dict):
        civitai_block = raw_json.get("civitai") if isinstance(raw_json.get("civitai"), dict) else {}
        model_block = raw_json.get("model") if isinstance(raw_json.get("model"), dict) else {}
        if not model_block and isinstance(civitai_block.get("model"), dict):
            model_block = civitai_block.get("model")
        for src in (
            raw_json.get("tags"),
            raw_json.get("category"),
            raw_json.get("sub_type"),
            civitai_block.get("tags"),
            civitai_block.get("category"),
            civitai_block.get("sub_type"),
            model_block.get("tags"),
            model_block.get("category"),
        ):
            _add(src)
    return tags


_BRB_BACKGROUND_TRAIT_RE = re.compile(
    r"(?:background|scenery|indoors|outdoors|landscape|wallpaper|border|letterbox|watermark|signature|artist\s+name|patreon|twitter|pixiv)",
    re.IGNORECASE,
)
_BRB_POSE_OPTICS_TRAIT_RE = re.compile(
    r"\b(?:standing|sitting|seated|kneeling|lying|laying|crouching|squatting|leaning|looking\s+(?:at|away|back|up|down|to\s+the\s+side)|"
    r"portrait|upper\s+body|lower\s+body|full\s+body|cowboy\s+shot|close[\s-]*up|wide\s+shot|medium\s+shot|long\s+shot|"
    r"from\s+(?:above|below|behind|side)|dutch\s+angle|profile|back\s+view|rear\s+view|side\s+view|front\s+view|"
    r"arms\s+up|hands\s+on\s+hips|crossed\s+arms|crossed\s+legs|dynamic\s+pose|action\s+pose|bokeh|depth\s+of\s+field)\b",
    re.IGNORECASE,
)
_BRB_COUNT_QUALITY_TRAIT_RE = re.compile(
    r"^(?:\d+\+?\s*(?:girls?|boys?|women|men|persons?|others?)|score[_\s]*\d+(?:[_\s]*up)?|rating[_\s]*\w+|source[_\s]*\w+)$",
    re.IGNORECASE,
)


def _match_path_or_folder_filters(candidate_path: str, filters) -> bool:
    """Returns True if candidate_path matches any exact path or folder prefix in filters."""
    if not filters:
        return True
    cand_norm = str(candidate_path or "").replace("\\", "/").strip().strip("/").lower()
    if not cand_norm:
        return False
    _, _, cand_after_bucket = cand_norm.partition("/")
    for raw_sel in filters:
        sel = str(raw_sel or "").replace("\\", "/").strip().strip("/").lower()
        if not sel:
            continue
        if cand_norm == sel or cand_norm.startswith(sel + "/"):
            return True
        if cand_after_bucket and (cand_after_bucket == sel or cand_after_bucket.startswith(sel + "/")):
            return True
    return False


def _is_exact_file_filter_match(candidate_path: str, filters) -> bool:
    """Returns True if candidate_path matches an exact file entry in filters (not just a folder prefix)."""
    if not filters:
        return False
    cand_norm = str(candidate_path or "").replace("\\", "/").strip().strip("/").lower()
    if not cand_norm:
        return False
    _, _, cand_after_bucket = cand_norm.partition("/")
    for raw_sel in filters:
        sel = str(raw_sel or "").replace("\\", "/").strip().strip("/").lower()
        if not sel:
            continue
        if cand_norm == sel or (cand_after_bucket and cand_after_bucket == sel):
            return True
    return False


def _clean_lora_trigger_tag(raw_tag: str, preserve_underscores: bool = False) -> str:
    clean_t = (
        mod_lora.strip_raw_lora_syntax(raw_tag)
        if hasattr(mod_lora, "strip_raw_lora_syntax")
        else str(raw_tag or "").strip()
    )
    clean_t = str(clean_t or "").strip().strip(",")
    if not clean_t:
        return ""
    if not preserve_underscores:
        clean_t = re.sub(r"_+", " ", clean_t)
    return " ".join(clean_t.split())


def _is_blocked_physical_trait_tag(
    tag_clean: str,
    *,
    excluded_context_tags: set = None,
    other_slot_anchors: set = None,
    subject_anchor: str = "",
) -> bool:
    if not tag_clean:
        return True
    trig_low = tag_clean.lower()
    trig_norm = " ".join(trig_low.replace("_", " ").split())
    if not trig_norm:
        return True
    if trig_low in _BRB_BOILERPLATE_TRIGGERS or trig_norm in _BRB_BOILERPLATE_TRIGGERS:
        return True
    if _BRB_COUNT_QUALITY_TRAIT_RE.fullmatch(trig_norm) or _BRB_MULTI_CHAR_TAG_RE.search(trig_norm):
        return True
    if _BRB_BACKGROUND_TRAIT_RE.search(trig_norm) or _BRB_POSE_OPTICS_TRAIT_RE.search(trig_norm):
        return True
    if excluded_context_tags and (trig_low in excluded_context_tags or trig_norm in excluded_context_tags):
        return True
    if other_slot_anchors and (trig_low in other_slot_anchors or trig_norm in other_slot_anchors):
        return True
    if subject_anchor == "1girl" and re.search(r"\b(?:1boy|boy|male\s+focus|man)\b", trig_norm):
        return True
    if subject_anchor == "1boy" and re.search(r"\b(?:1girl|girl|female\s+focus|woman)\b", trig_norm):
        return True
    if hasattr(mod_lora, "_is_excluded_physical_descriptor"):
        try:
            if mod_lora._is_excluded_physical_descriptor(tag_clean, trig_norm):
                return True
        except Exception:
            pass
    for mod_set_name in ("SET_ATTIRE", "SET_SCENE", "SET_OPTICS"):
        s_val = getattr(mod_lora, mod_set_name, None)
        if isinstance(s_val, (set, frozenset)) and (trig_norm in s_val or trig_low in s_val):
            return True
    return False


def assemble_character_lora_triggers(
    meta: dict,
    clean_stem: str = "",
    *,
    slot_gender_override: str = None,
    other_slot_anchors: set = None,
    max_traits: int = _BRB_MAX_TRAIT_TRIGGERS,
    trust_explicit_anchor: bool = False,
) -> dict:
    """
    Resolves a Character LoRA's primary_anchor, explicit human subject/gender anchor
    ('1girl' / '1boy', or '' when gender is 'unknown' unless overridden),
    and cleaned non-conflicting physical/appearance trait triggers for both CLIP tag-style
    and DiT natural-prose dialects.
    """
    meta = meta if isinstance(meta, dict) else {}
    meta_primary = _clean_lora_trigger_tag(meta.get("primary_anchor") or "", preserve_underscores=True)
    primary_anchor = meta_primary if _is_valid_brb_character_anchor(meta_primary) else ""
    if not primary_anchor and clean_stem:
        fallback = mod_lora.derive_fallback_anchor_from_stem(clean_stem) if hasattr(mod_lora, "derive_fallback_anchor_from_stem") else clean_stem
        primary_anchor = _clean_lora_trigger_tag(fallback or "", preserve_underscores=True)
    if not primary_anchor and trust_explicit_anchor:
        meta_primary_norm = " ".join(meta_primary.lower().replace("_", " ").split())
        if (
            meta_primary
            and meta_primary_norm not in _BRB_GENERIC_ANCHOR_TAGS
            and not _BRB_GENERIC_COUNT_ANCHOR_RE.fullmatch(meta_primary_norm)
        ):
            primary_anchor = meta_primary
        elif clean_stem:
            stem_fallback = re.sub(r"[_\-]+", " ", str(clean_stem or "")).strip()
            primary_anchor = _clean_lora_trigger_tag(stem_fallback or clean_stem, preserve_underscores=True)

    prov = meta.get("provenance") if isinstance(meta.get("provenance"), dict) else {"gender": "unknown", "cast": None, "is_multi": False}
    prov_gender = str(prov.get("gender") or "unknown").strip().lower()
    raw_author_triggers = list(meta.get("author_triggers") or [])
    if not raw_author_triggers:
        raw_author_triggers = [
            str(it.get("tag") or "").strip()
            for it in (meta.get("structured_triggers") or [])
            if isinstance(it, dict) and it.get("is_author") and str(it.get("tag") or "").strip()
        ]

    override_g = str(slot_gender_override or "").strip().lower()
    if override_g in ("female", "male"):
        subject_anchor = "1boy" if override_g == "male" else "1girl"
    elif prov_gender in ("female", "male"):
        subject_anchor = "1boy" if prov_gender == "male" else "1girl"
    else:
        explicit_girl = any(re.search(r"\b1girl\b", str(t or ""), re.IGNORECASE) for t in raw_author_triggers)
        explicit_boy = any(re.search(r"\b1boy\b", str(t or ""), re.IGNORECASE) for t in raw_author_triggers)
        if explicit_boy and not explicit_girl:
            subject_anchor = "1boy"
        elif explicit_girl and not explicit_boy:
            subject_anchor = "1girl"
        else:
            subject_anchor = ""

    raw_context_buckets = meta.get("context_buckets")
    context_buckets = raw_context_buckets if isinstance(raw_context_buckets, dict) else {"attire": [], "scene": [], "optics": []}
    excluded_context_tags = set()
    for bucket_key in ("scene", "attire", "optics"):
        for ctx_tag in (context_buckets.get(bucket_key) or []):
            ctx_clean = str(ctx_tag or "").strip().lower()
            if ctx_clean:
                excluded_context_tags.add(ctx_clean)
                excluded_context_tags.add(" ".join(ctx_clean.replace("_", " ").split()))

    norm_other_anchors = {
        " ".join(str(a or "").strip().lower().replace("_", " ").split())
        for a in (other_slot_anchors or set())
        if str(a or "").strip()
    }

    selected_triggers, physical_triggers = [], []
    seen_norm = set()
    if primary_anchor:
        selected_triggers.append(primary_anchor)
        seen_norm.add(" ".join(primary_anchor.lower().replace("_", " ").split()))
    if subject_anchor and not re.search(r"\b(1girl|1boy)\b", primary_anchor.lower()):
        selected_triggers.append(subject_anchor)
        seen_norm.add(subject_anchor)
    elif re.search(r"\b(1girl|1boy)\b", primary_anchor.lower()):
        seen_norm.update({"1girl", "1boy"})

    phys_desc = meta.get("physical_descriptors") if isinstance(meta.get("physical_descriptors"), dict) else {}
    structured = meta.get("structured_triggers") if isinstance(meta.get("structured_triggers"), list) else []
    candidate_pool = []
    candidate_pool.extend(meta.get("physical_triggers") or [])
    candidate_pool.extend(phys_desc.get("core") or [])
    candidate_pool.extend(phys_desc.get("secondary") or [])
    candidate_pool.extend(phys_desc.get("all") or [])
    for st_item in structured:
        if isinstance(st_item, dict) and st_item.get("is_physical_descriptor") and st_item.get("tag"):
            candidate_pool.append(st_item["tag"])
    for raw_t in (meta.get("triggers") or []):
        t_clean = _clean_lora_trigger_tag(raw_t, preserve_underscores=False)
        if t_clean and hasattr(mod_lora, "classify_physical_descriptor"):
            try:
                if mod_lora.classify_physical_descriptor(t_clean):
                    candidate_pool.append(t_clean)
            except Exception:
                pass
    candidate_pool.extend(meta.get("triggers") or [])

    for raw_trig in candidate_pool:
        if len(physical_triggers) >= max_traits:
            break
        trig_clean = _clean_lora_trigger_tag(raw_trig, preserve_underscores=False)
        if not trig_clean:
            continue
        trig_norm = " ".join(trig_clean.lower().replace("_", " ").split())
        if not trig_norm or trig_norm in seen_norm:
            continue
        if _is_blocked_physical_trait_tag(
            trig_clean,
            excluded_context_tags=excluded_context_tags,
            other_slot_anchors=norm_other_anchors,
            subject_anchor=subject_anchor,
        ):
            continue
        seen_norm.add(trig_norm)
        physical_triggers.append(trig_clean)

    if hasattr(mod_lora, "deduplicate_hair_eye_traits"):
        physical_triggers = mod_lora.deduplicate_hair_eye_traits(physical_triggers)
    head = list(selected_triggers)
    head_norms = {" ".join(h.lower().replace("_", " ").split()) for h in head}
    physical_triggers = [t for t in physical_triggers if " ".join(t.lower().replace("_", " ").split()) not in head_norms]
    selected_triggers = head + physical_triggers

    return {
        "primary_anchor": primary_anchor or None,
        "subject_anchor": subject_anchor,
        "physical_triggers": physical_triggers,
        "clothing_triggers": list(meta.get("clothing_triggers") or []),
        "other_triggers": list(meta.get("other_triggers") or []),
        "selected_triggers": selected_triggers,
        "context_buckets": context_buckets,
    }


def reconcile_multi_slot_character_triggers(selected_entries: list) -> list:
    """
    Cross-slot conflict filter for multi-character scenes: ensures no active slot
    leaks another slot's primary_anchor or name, and preserves each slot's
    [primary_anchor, 1girl/1boy, ...physical_triggers] structure cleanly.
    """
    if not isinstance(selected_entries, list) or len(selected_entries) <= 1:
        return selected_entries if isinstance(selected_entries, list) else []

    all_anchors_by_idx = {}
    for idx, entry in enumerate(selected_entries):
        terms = set()
        for raw in (entry.get("primary_anchor"), entry.get("name")):
            clean = " ".join(str(raw or "").strip().lower().replace("_", " ").split())
            if len(clean) >= 2:
                terms.add(clean)
        all_anchors_by_idx[idx] = terms

    for idx, entry in enumerate(selected_entries):
        other_terms = set()
        for j, terms in all_anchors_by_idx.items():
            if j != idx:
                other_terms.update(terms)

        own_anchor = str(entry.get("primary_anchor") or "").strip()
        own_anchor_norm = " ".join(own_anchor.lower().replace("_", " ").split())
        sel = list(entry.get("selected_triggers") or [])
        subject_anchor = next((t for t in sel if str(t).strip().lower() in ("1girl", "1boy")), "")

        cleaned_sel, cleaned_phys, seen = [], [], set()
        if own_anchor:
            cleaned_sel.append(own_anchor)
            seen.add(own_anchor_norm)
        if subject_anchor and not re.search(r"\b(1girl|1boy)\b", own_anchor.lower()):
            cleaned_sel.append(subject_anchor)
            seen.add(subject_anchor.lower())

        for tag in sel:
            t_clean = str(tag or "").strip()
            t_norm = " ".join(t_clean.lower().replace("_", " ").split())
            if not t_norm or t_norm in seen or t_norm in other_terms or t_norm in ("1girl", "1boy"):
                continue
            seen.add(t_norm)
            cleaned_sel.append(t_clean)
            cleaned_phys.append(t_clean)

        entry["selected_triggers"] = cleaned_sel
        entry["physical_triggers"] = cleaned_phys
        entry["triggers"] = list(cleaned_sel)

    return selected_entries


def format_character_lora_prompt_fragment(lora_entry: dict, dialect: str = "danbooru_tags") -> str:
    """
    Formats a Character LoRA's cleaned primary_anchor, subject_anchor, and physical
    triggers cleanly for both CLIP tag-style dialects and DiT natural-prose dialects.
    """
    if not isinstance(lora_entry, dict):
        return ""
    anchor = str(lora_entry.get("primary_anchor") or "").strip()
    sel = [str(t or "").strip() for t in (lora_entry.get("selected_triggers") or []) if str(t or "").strip()]
    if not sel and anchor:
        sel = [anchor]
    d_low = str(dialect or "danbooru_tags").strip().lower()
    if d_low == "natural_prose":
        subj = next((t for t in sel if t.lower() in ("1girl", "1boy")), "")
        traits = [t for t in sel if t != anchor and t.lower() not in ("1girl", "1boy")]
        parts = [p for p in (anchor, subj) if p]
        if traits:
            parts.extend(traits)
        return ", ".join(parts)
    return ", ".join(sel)


def _is_z_image_base_excluded_lora(
    lora_file: str = "",
    full_path: str = "",
    clean_stem: str = "",
    base_model: str = "",
    civitai_base_model: str = "",
    model_name: str = "",
    name: str = "",
    category_tags=None,
) -> bool:
    """Returns True if a Z-Image LoRA is Turbo/Fast/Distill-trained and excluded from z_image_base."""
    z_probe_parts = [
        str(lora_file or ""),
        str(full_path or ""),
        str(clean_stem or ""),
        str(base_model or ""),
        str(model_name or ""),
        str(name or ""),
        str(civitai_base_model or ""),
        " ".join(str(t or "") for t in (category_tags or ())),
    ]
    z_probe_blob = " ".join(p for p in z_probe_parts if p).lower()
    return any(tok in z_probe_blob for tok in ("turbo", "fast", "distill"))


def _select_character_loras(
    target_lora_key: str,
    max_count: int,
    rng: random.Random,
    family_key: str = "",
    lora_filters=None,
    popularity_bias_config=None,
    selection_info_out: dict = None,
) -> list:
    try:
        all_loras = list(folder_paths.get_filename_list("loras") or [])
    except Exception:
        all_loras = []
    if not all_loras or max_count <= 0:
        return []

    selected = []
    seen_stems = set()

    clean_target_key = str(target_lora_key or "").strip().lower()
    clean_family_key = str(family_key or "").strip().lower()
    has_explicit_filters = bool(lora_filters and any(str(f or "").strip() for f in lora_filters))
    use_pop_bias = bool(isinstance(popularity_bias_config, dict) and not has_explicit_filters)
    filtered_reasons = {}

    def _record_filter_drop(reason_key: str):
        rk = str(reason_key or "filtered").strip()
        if rk:
            filtered_reasons[rk] = int(filtered_reasons.get(rk, 0)) + 1

    candidate_records = []
    if use_pop_bias:
        pre_pool = []
        for lora_file in all_loras:
            if not lora_file or lora_file == "None":
                continue
            full_path = mod_lora.find_actual_lora_path(lora_file)
            if not full_path or not os.path.isfile(full_path):
                continue
            inferred_family = mod_lora.infer_family_from_path_hierarchy(full_path)
            if clean_target_key and inferred_family:
                if str(inferred_family).strip().lower() != clean_target_key:
                    continue
            clean_stem = os.path.splitext(os.path.basename(lora_file))[0]
            if _BRB_NON_CHARACTER_LORA_RE.search(clean_stem):
                continue
            if _BRB_MULTI_CHAR_STEM_RE.search(clean_stem):
                continue
            sig = read_lora_popularity_signals(full_path)
            if sig.get("is_excluded") or sig.get("is_non_character_hint"):
                continue
            sig_base_model = str(sig.get("base_model") or "").strip()
            if clean_target_key and not inferred_family:
                if not sig_base_model or sig_base_model.lower() == "unknown":
                    continue
                sniffed_fam = mod_omnibus._sniff_family_key(sig_base_model, default="__UNKNOWN__")
                if sniffed_fam == "__UNKNOWN__":
                    continue
                lora_spec = get_model_family_spec(sniffed_fam)
                if str(getattr(lora_spec, "target_lora_key", "") or "").strip().lower() != clean_target_key:
                    continue
            if clean_family_key in ("flux2_klein_4b", "flux2_klein_9b", "flux3_klein", "flux3_klein_distilled"):
                k_ok, k_reason = mod_lora.check_klein_variant_compatibility(
                    clean_family_key,
                    full_path=full_path,
                    lora_file=lora_file,
                    base_model=sig_base_model,
                    stem=clean_stem,
                    inferred_family=inferred_family or "",
                )
                if not k_ok:
                    _record_filter_drop(k_reason)
                    continue
            if clean_family_key == "z_image_base":
                if _is_z_image_base_excluded_lora(
                    lora_file=lora_file,
                    full_path=full_path,
                    clean_stem=clean_stem,
                    base_model=sig_base_model,
                ):
                    _record_filter_drop("z_image_base_excludes_turbo_fast_distill")
                    continue
            pre_pool.append({
                "lora_file": lora_file,
                "full_path": full_path,
                "inferred_family": inferred_family,
                "signals": sig,
            })
        candidate_records, pool_info = rank_lora_candidates_by_popularity(
            pre_pool,
            rng,
            config=popularity_bias_config,
            family_key=clean_family_key,
            target_lora_key=clean_target_key,
            path_matcher=_match_path_or_folder_filters,
        )
        if filtered_reasons and not pre_pool:
            summary_bits = [f"{k}={v}" for k, v in sorted(filtered_reasons.items())]
            print(
                f"[The Big Red Button] LoRA pool empty for family='{clean_family_key}' "
                f"(target='{clean_target_key}'): filtered {', '.join(summary_bits)}"
            )
            if not pool_info.get("fallback_picker_note"):
                pool_info["fallback_picker_note"] = f"filtered_out({', '.join(summary_bits)})"
        if isinstance(selection_info_out, dict):
            selection_info_out.clear()
            selection_info_out.update(pool_info)
            selection_info_out["picked_details"] = []
            if filtered_reasons:
                selection_info_out["filtered_reasons"] = dict(filtered_reasons)
    else:
        rng.shuffle(all_loras)
        candidate_records = [{"lora_file": lf} for lf in all_loras]

    for rec in candidate_records:
        if len(selected) >= max_count:
            break
        lora_file = rec["lora_file"]
        if not lora_file or lora_file == "None":
            continue
        if has_explicit_filters and not _match_path_or_folder_filters(lora_file, lora_filters):
            continue
        full_path = rec.get("full_path") or mod_lora.find_actual_lora_path(lora_file)
        if not full_path or not os.path.isfile(full_path):
            continue

        # Strict exact-architecture Character LoRA matching (no cross-XL pony <-> illustrious <-> sdxl bleed)
        inferred_family = rec.get("inferred_family") if "inferred_family" in rec else mod_lora.infer_family_from_path_hierarchy(full_path)
        if clean_target_key and inferred_family:
            if str(inferred_family).strip().lower() != clean_target_key:
                continue

        is_exact_explicit = has_explicit_filters and _is_exact_file_filter_match(lora_file, lora_filters)
        meta = mod_lora.resolve_local_metadata(lora_file, compute_hash=(not use_pop_bias))
        if not isinstance(meta, dict):
            if not is_exact_explicit:
                continue
            meta = {}

        if not is_exact_explicit and meta.get("classification") != "Subject/Character":
            continue

        if clean_target_key and not inferred_family:
            base_m = str(meta.get("base_model") or "").strip()
            if base_m and base_m.lower() != "unknown":
                sniffed_fam = mod_omnibus._sniff_family_key(base_m, default="__UNKNOWN__")
                if sniffed_fam != "__UNKNOWN__":
                    lora_spec = get_model_family_spec(sniffed_fam)
                    if str(getattr(lora_spec, "target_lora_key", "") or "").strip().lower() != clean_target_key:
                        continue
                else:
                    continue
            else:
                continue

        clean_stem = os.path.splitext(os.path.basename(lora_file))[0]
        if clean_stem.lower() in seen_stems:
            continue

        meta_primary_anchor = str(meta.get("primary_anchor") or "").strip()
        prov = meta.get("provenance") if isinstance(meta.get("provenance"), dict) else {"gender": "unknown", "cast": None, "is_multi": False}

        if not has_explicit_filters:
            if _BRB_NON_CHARACTER_LORA_RE.search(clean_stem):
                continue

            # Block multi-character combo LoRAs from single regional cast slots
            if _BRB_MULTI_CHAR_STEM_RE.search(clean_stem):
                continue

            category_tags = _extract_brb_meta_category_tags(meta)
            if any(_BRB_NON_CHARACTER_LORA_RE.search(tag) for tag in category_tags):
                continue
            if any(_BRB_MULTI_CHAR_TAG_RE.search(tag) for tag in category_tags):
                continue

            civitai_meta = meta.get("civitai") if isinstance(meta.get("civitai"), dict) else {}

            if clean_family_key in ("flux2_klein_4b", "flux2_klein_9b", "flux3_klein", "flux3_klein_distilled"):
                k_ok, k_reason = mod_lora.check_klein_variant_compatibility(
                    clean_family_key,
                    full_path=full_path,
                    lora_file=lora_file,
                    base_model=str(meta.get("base_model") or ""),
                    civitai_base_model=str(civitai_meta.get("baseModel") or ""),
                    stem=clean_stem,
                    inferred_family=inferred_family or "",
                )
                if not k_ok:
                    _record_filter_drop(k_reason)
                    continue

            # Exclude Turbo/Fast/Distill-trained Z-Image LoRAs from z_image_base renders
            if clean_family_key == "z_image_base":
                if _is_z_image_base_excluded_lora(
                    lora_file=lora_file,
                    full_path=full_path,
                    clean_stem=clean_stem,
                    base_model=str(meta.get("base_model") or ""),
                    civitai_base_model=str(civitai_meta.get("baseModel") or ""),
                    model_name=str(meta.get("model_name") or ""),
                    name=str(meta.get("name") or ""),
                    category_tags=category_tags,
                ):
                    _record_filter_drop("z_image_base_excludes_turbo_fast_distill")
                    continue

            if meta_primary_anchor and _BRB_NON_CHARACTER_LORA_RE.search(meta_primary_anchor):
                continue

            primary_anchor = meta_primary_anchor
            if not primary_anchor:
                primary_anchor = mod_lora.derive_fallback_anchor_from_stem(clean_stem)
            primary_anchor = str(primary_anchor or "").strip() or None

            if not _is_valid_brb_character_anchor(primary_anchor):
                continue
            if _BRB_NON_CHARACTER_LORA_RE.search(primary_anchor):
                continue

            if bool(prov.get("is_multi")):
                continue

            raw_author_triggers = list(meta.get("author_triggers") or [])
            if not raw_author_triggers:
                raw_author_triggers = [
                    str(it.get("tag") or "").strip()
                    for it in (meta.get("structured_triggers") or [])
                    if isinstance(it, dict) and it.get("is_author") and str(it.get("tag") or "").strip()
                ]
            if any(_BRB_MULTI_CHAR_TAG_RE.search(str(t or "")) for t in raw_author_triggers):
                continue

        assembled = assemble_character_lora_triggers(
            meta,
            clean_stem=clean_stem,
            trust_explicit_anchor=has_explicit_filters,
        )
        primary_anchor = assembled["primary_anchor"]
        if not has_explicit_filters:
            if not _is_valid_brb_character_anchor(primary_anchor):
                continue
            if _BRB_NON_CHARACTER_LORA_RE.search(primary_anchor):
                continue

        selected_triggers = assembled["selected_triggers"]
        physical_triggers = assembled["physical_triggers"]
        context_buckets = assembled["context_buckets"]
        if not meta_primary_anchor and not physical_triggers and not has_explicit_filters:
            continue

        seen_stems.add(clean_stem.lower())

        selected_entry = {
            "id": f"brb_char_{len(selected) + 1}",
            "name": clean_stem,
            "file": lora_file,
            "full_path": full_path,
            "model_weight": 0.90,
            "clip_weight": 0.90,
            "classification": "Subject/Character",
            "primary_anchor": primary_anchor,
            "physical_descriptors": meta.get("physical_descriptors", {"core": [], "secondary": [], "all": []}),
            "physical_triggers": physical_triggers,
            "stature_tier": meta.get("stature_tier", "standard"),
            "triggers": list(selected_triggers),
            "selected_triggers": selected_triggers,
            "provenance": prov,
            "context_buckets": context_buckets,
            "inferred_family": inferred_family or target_lora_key,
        }
        if isinstance(rec.get("selection_meta"), dict):
            selected_entry["selection_meta"] = dict(rec["selection_meta"])
        selected.append(selected_entry)

    return reconcile_multi_slot_character_triggers(selected)


def _normalize_str_list(raw_val) -> list[str]:
    if raw_val is None:
        return []
    if isinstance(raw_val, str):
        raw_items = [raw_val]
    elif isinstance(raw_val, (list, tuple, set)):
        raw_items = list(raw_val)
    else:
        return []
    out, seen = [], set()
    for item in raw_items:
        s = str(item or "").replace("\\", "/").strip()
        if not s or s == "None":
            continue
        low = s.lower()
        if low not in seen:
            seen.add(low)
            out.append(s)
    return out


_VALID_CAST_PAIRINGS = ("Auto/Any", "Hetero", "Yuri", "BL", "Futa")
_CAST_PAIRING_LOOKUP = {p.lower(): p for p in _VALID_CAST_PAIRINGS}


def _normalize_casting_couch_rating(raw_rating, default: str = "SFW Only") -> str:
    clean = str(raw_rating if raw_rating is not None else default).strip().lower()
    if clean in ("nsfw", "nsfw only", "explicit", "18+"):
        return "NSFW"
    if clean in ("both", "unfiltered", "sfw + nsfw", "sfw+nsfw", "nsfw allowed", "nsfw_allowed", "all"):
        return "Both"
    return "SFW Only"


def _normalize_casting_couch_pairing(raw_pairing, default: str = "Auto/Any") -> str:
    clean = str(raw_pairing if raw_pairing is not None else default).strip().lower()
    return _CAST_PAIRING_LOOKUP.get(clean, default)


def _normalize_theme_parent_category_name(raw_category) -> str:
    raw = str(raw_category or "").replace("\\", "/").strip().strip("/")
    if not raw:
        return ""
    return raw.split("/", 1)[0].strip()


def normalize_casting_couch_config(raw_cfg: dict) -> dict:
    """Validates and normalizes a Casting Couch override payload for Lane 99 execution."""
    cfg = raw_cfg if isinstance(raw_cfg, dict) else {}
    models = _normalize_str_list(cfg.get("models"))
    loras = _normalize_str_list(cfg.get("loras"))
    base_mediums = _normalize_str_list(cfg.get("base_mediums"))
    themes = _normalize_str_list(cfg.get("themes"))

    raw_casts = cfg.get("cast_counts")
    cast_counts = []
    if isinstance(raw_casts, (list, tuple, set)):
        for c in raw_casts:
            try:
                ci = int(c)
                if ci in (1, 2, 3, 4) and ci not in cast_counts:
                    cast_counts.append(ci)
            except (TypeError, ValueError):
                pass
    elif raw_casts is not None:
        try:
            ci = int(raw_casts)
            if ci in (1, 2, 3, 4):
                cast_counts = [ci]
        except (TypeError, ValueError):
            pass
    cast_counts.sort()

    content_rating = _normalize_casting_couch_rating(cfg.get("content_rating"), default="SFW Only")
    cast_pairing = _normalize_casting_couch_pairing(cfg.get("cast_pairing"), default="Auto/Any")

    raw_session = cfg.get("session_subpath")
    session_subpath = _validate_session_subpath(raw_session) if raw_session else ""

    walk_index = None
    if cfg.get("walk_index") is not None:
        try:
            wi = int(cfg.get("walk_index"))
            if wi >= 0:
                walk_index = wi
        except (TypeError, ValueError):
            walk_index = None

    return {
        "models": models,
        "loras": loras,
        "base_mediums": base_mediums,
        "cast_counts": cast_counts,
        "themes": themes,
        "content_rating": content_rating,
        "cast_pairing": cast_pairing,
        "session_subpath": session_subpath,
        "walk_index": walk_index,
    }


def _resolve_casting_couch_theme_ids(theme_selectors: list, content_rating: str = "SFW Only") -> list[str]:
    """Resolves theme IDs and/or parent theme category names against the active theme catalog."""
    if not theme_selectors:
        return []
    wanted = {str(s or "").strip().lower() for s in theme_selectors if str(s or "").strip()}
    if not wanted:
        return []
    try:
        catalog = dict(ssg_prompt_core.get_theme_catalog() or {})
    except Exception:
        catalog = {}
    try:
        benchmark_packs = list(ssg_prompt_core.get_benchmark_packs() or [])
    except Exception:
        benchmark_packs = []
    for bpack in benchmark_packs:
        if not isinstance(bpack, dict):
            continue
        bid = str(bpack.get("theme_id") or "").strip()
        if bid and bid not in catalog:
            catalog[bid] = bpack
    norm_rating = _normalize_casting_couch_rating(content_rating, default="SFW Only")
    resolved = []
    for tid, pack in (catalog or {}).items():
        if not isinstance(pack, dict):
            continue
        parent_cat = _normalize_theme_parent_category_name(pack.get("category")).lower()
        if parent_cat == "keepers":
            continue
        is_nsfw = bool(
            pack.get("_is_nsfw", False)
            or pack.get("is_nsfw", False)
            or pack.get("nsfw", False)
            or str(pack.get("rating") or "").strip().upper() in ("NSFW", "EXPLICIT", "18+")
        )
        if norm_rating == "SFW Only" and is_nsfw:
            continue
        if norm_rating == "NSFW" and not is_nsfw:
            continue
        tid_str = str(pack.get("theme_id") or tid or "").strip()
        cat_str = str(pack.get("category") or "").strip().lower()
        lbl_str = str(pack.get("label") or pack.get("theme_name") or "").strip().lower()
        if (
            tid_str.lower() in wanted
            or (parent_cat and parent_cat in wanted)
            or (cat_str and cat_str in wanted)
            or (lbl_str and lbl_str in wanted)
        ):
            resolved.append(tid_str)
    return resolved


def _resolve_preferred_lora_families_for_filters(lora_filters: list) -> set[str]:
    """Returns matching Character LoRA target_lora_keys for user-selected LoRA paths/folders."""
    if not lora_filters:
        return set()
    try:
        all_loras = list(folder_paths.get_filename_list("loras") or [])
    except Exception:
        return set()
    families = set()
    for lora_file in all_loras:
        if not lora_file or lora_file == "None":
            continue
        if not _match_path_or_folder_filters(lora_file, lora_filters):
            continue
        try:
            full_path = mod_lora.find_actual_lora_path(lora_file)
            inferred = (mod_lora.infer_family_from_path_hierarchy(full_path or lora_file) or "").strip().lower()
            is_exact_explicit = _is_exact_file_filter_match(lora_file, lora_filters)
            meta = mod_lora.resolve_local_metadata(lora_file, compute_hash=False)
            if not isinstance(meta, dict):
                if not is_exact_explicit:
                    continue
                meta = {}
            if not is_exact_explicit and meta.get("classification") != "Subject/Character":
                continue
            if not inferred:
                base_m = str(meta.get("base_model") or "").strip()
                if base_m and base_m.lower() != "unknown":
                    sniffed = mod_omnibus._sniff_family_key(base_m, default="__UNKNOWN__")
                    if sniffed != "__UNKNOWN__":
                        inferred = str(getattr(get_model_family_spec(sniffed), "target_lora_key", "") or "").strip().lower()
            if inferred and inferred != "unknown":
                families.add(inferred)
        except Exception:
            continue
    return families


def _get_active_queue_extra_data(prompt=None) -> dict:
    """Reads extra_data from the currently executing PromptServer queue item if available."""
    try:
        if PromptServer is None:
            return {}
        inst = getattr(PromptServer, "instance", None)
        pq = getattr(inst, "prompt_queue", None) if inst is not None else None
        if pq is None:
            return {}
        if hasattr(pq, "get_current_queue_volatile"):
            running, _ = pq.get_current_queue_volatile()
        elif hasattr(pq, "get_current_queue"):
            running, _ = pq.get_current_queue()
        else:
            return {}
        if not running:
            return {}
        if isinstance(prompt, dict):
            for entry in running:
                if isinstance(entry, (list, tuple)) and len(entry) >= 4 and entry[2] == prompt:
                    if isinstance(entry[3], dict):
                        return entry[3]
        first = running[0]
        if isinstance(first, (list, tuple)) and len(first) >= 4 and isinstance(first[3], dict):
            return first[3]
    except Exception:
        pass
    return {}


def _extract_runtime_request_context(prompt=None, extra_pnginfo=None, unique_id=None, kwargs=None) -> dict:
    """
    Extracts mobile session_subpath, source/app tag, and optional Casting Couch
    override payload from kwargs, extra_pnginfo, active ComfyUI extra_data, or prompt inputs.
    """
    kw = kwargs if isinstance(kwargs, dict) else {}
    png = extra_pnginfo if isinstance(extra_pnginfo, dict) else {}
    queue_extra = _get_active_queue_extra_data(prompt)
    queue_png = queue_extra.get("extra_pnginfo") if isinstance(queue_extra.get("extra_pnginfo"), dict) else {}

    node_inputs = {}
    if isinstance(prompt, dict) and unique_id is not None:
        node_entry = prompt.get(str(unique_id))
        if isinstance(node_entry, dict) and isinstance(node_entry.get("inputs"), dict):
            node_inputs = node_entry["inputs"]

    def _pick(*keys):
        for src in (kw, png, queue_extra, queue_png, node_inputs):
            for k in keys:
                val = src.get(k)
                if val not in (None, ""):
                    return val
        return None

    raw_cc = _pick("casting_couch_config", "ssg_casting_couch")
    if isinstance(raw_cc, str):
        try:
            raw_cc = json.loads(raw_cc)
        except Exception:
            raw_cc = None
    casting_couch = normalize_casting_couch_config(raw_cc) if isinstance(raw_cc, dict) else None

    raw_sub = _pick("session_subpath", "ssg_session_subpath")
    if not raw_sub and isinstance(casting_couch, dict):
        raw_sub = casting_couch.get("session_subpath")
    session_subpath = _validate_session_subpath(raw_sub) if raw_sub else ""

    source = str(_pick("ssg_source", "source") or "").strip().lower()
    app_name = str(_pick("ssg_app", "app") or "").strip().lower()
    if casting_couch is not None:
        source = "casting_couch"
        app_name = "casting_couch"
    elif session_subpath and not app_name:
        app_name = "matrix_sweep" if source == "matrix_sweep" else "brb"

    return {
        "casting_couch": casting_couch,
        "session_subpath": session_subpath,
        "source": source,
        "app": app_name,
    }


class TheBigRedButton:
    CATEGORY = "utils"
    OUTPUT_NODE = True
    FUNCTION = "press_button"
    RETURN_TYPES = ()
    DESCRIPTION = ""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
                "unique_id": "UNIQUE_ID",
            },
        }

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def _run_step1_load_model(
        self,
        rng: random.Random,
        cast_count: int = 1,
        model_name_override: str = None,
        allowed_families=None,
        model_filters=None,
        preferred_lora_families=None,
        first_init_safe: bool = False,
    ):
        return run_step1_load_model(
            rng,
            cast_count=cast_count,
            model_name_override=model_name_override,
            allowed_families=allowed_families,
            model_filters=model_filters,
            preferred_lora_families=preferred_lora_families,
            first_init_safe=first_init_safe,
        )

    def _run_step2_cast_loras(
        self,
        cand: dict,
        model,
        clip,
        cast_count: int,
        rng: random.Random,
        return_applied: bool = False,
        lora_filters=None,
        popularity_bias_config=None,
        return_selection_info: bool = False,
    ):
        return run_step2_cast_loras(
            cand,
            model,
            clip,
            cast_count,
            rng,
            return_applied=return_applied,
            lora_filters=lora_filters,
            popularity_bias_config=popularity_bias_config,
            return_selection_info=return_selection_info,
        )

    def _run_step3_lip_service(
        self, cand: dict, model, clip, cast_count: int, run_seed: int,
        allow_nsfw: bool = False, aspect_target: str = None,
        base_mediums=None, theme_ids=None, walk_index=None,
        content_rating: str = None, cast_pairing: str = "Auto/Any",
        first_init_safe: bool = False,
    ):
        return run_step3_lip_service(
            cand,
            model,
            clip,
            cast_count,
            run_seed,
            allow_nsfw=allow_nsfw,
            aspect_target=aspect_target,
            base_mediums=base_mediums,
            theme_ids=theme_ids,
            walk_index=walk_index,
            content_rating=content_rating,
            cast_pairing=cast_pairing,
            first_init_safe=first_init_safe,
        )

    def _run_step4_sample(
        self, cand: dict, model, positive, negative, clip, vae, exec_seed: int,
        cast_count: int = 1, rng: random.Random = None,
        forced_resolution: tuple = None, forced_aspect: str = None,
        sampling_overrides: dict = None,
        is_regional: bool = None,
    ):
        return run_step4_sample(
            cand,
            model,
            positive,
            negative,
            clip,
            vae,
            exec_seed,
            cast_count=cast_count,
            rng=rng,
            forced_resolution=forced_resolution,
            forced_aspect=forced_aspect,
            sampling_overrides=sampling_overrides,
            is_regional=is_regional,
        )

    def _run_step5_catfishin(
        self, cand: dict, image, model, clip, vae,
        exec_seed: int, base_steps: int, base_cfg: float, base_sampler: str, base_scheduler: str
    ):
        return run_step5_catfishin(
            cand,
            image,
            model,
            clip,
            vae,
            exec_seed,
            base_steps,
            base_cfg,
            base_sampler,
            base_scheduler,
        )

    def _run_step6_spit_shine(self, image):
        return run_step6_spit_shine(image)

    def _save_stealth_png_and_sidecar(
        self, final_img, output_dir: str, fallback_model: str, elapsed: float,
        explicit_filename: str = None, is_matrix_sweep: bool = False,
    ) -> str:
        return save_stealth_png_and_sidecar(
            final_img,
            output_dir,
            fallback_model,
            elapsed,
            explicit_filename=explicit_filename,
            is_matrix_sweep=is_matrix_sweep,
        )

    def _finalize_matrix_sweep_job(self, plan: dict, jobs: list, job_idx: int) -> None:
        return finalize_matrix_sweep_job(plan, jobs, job_idx)

    def _build_sweep_runtime_candidate(self, job: dict) -> dict:
        return build_sweep_runtime_candidate(job)

    def _execute_matrix_sweep_job(self, plan: dict):
        return execute_matrix_sweep_job(self, plan)

    def press_button(self, prompt=None, extra_pnginfo=None, unique_id=None, **kwargs):
        install_safe_stdio_guard()
        explicit_model = kwargs.get("model_name") or kwargs.get("model_override")
        if explicit_model and str(explicit_model).strip() not in ("", "None"):
            compat_info = _inspect_candidate_compatibility(str(explicit_model))
            if compat_info.get("compatible") is False:
                badge = str(compat_info.get("badge") or "INCOMPATIBLE").strip()
                reason = str(compat_info.get("reason") or "Flagged incompatible by SSG Model Omnibus.").strip()
                err_msg = (
                    f"[The Big Red Button] Aborting direct model override '{explicit_model}': [{badge}] {reason}"
                )
                if _get_remaining_brb_queue_count() <= 0:
                    _reset_brb_batch_tracker()
                _notify_brb_failure("Pre-Load Compatibility Gate", f"[{badge}] {reason}")
                raise RuntimeError(err_msg)

        req_ctx = _extract_runtime_request_context(
            prompt=prompt, extra_pnginfo=extra_pnginfo, unique_id=unique_id, kwargs=kwargs
        )
        cc_cfg = req_ctx.get("casting_couch")

        if cc_cfg is None:
            sweep_plan = _load_sweep_plan()
            if (
                isinstance(sweep_plan, dict)
                and isinstance(sweep_plan.get("jobs"), list)
                and int(sweep_plan.get("next_index", 0)) < len(sweep_plan["jobs"])
            ):
                return self._execute_matrix_sweep_job(sweep_plan)

        t_start = time.perf_counter()
        state = _load_brb_state()
        is_first_init = (not state.get("initialized", False)) and (cc_cfg is None)
        if cc_cfg is not None:
            cc_rating = _normalize_casting_couch_rating(cc_cfg.get("content_rating"), default="SFW Only")
            cc_pairing = _normalize_casting_couch_pairing(cc_cfg.get("cast_pairing"), default="Auto/Any")
            allow_nsfw = cc_rating != "SFW Only"
            allowed_families = None
            output_dir, ui_subfolder, _ = _resolve_mobile_session_output_dir(
                "casting_couch", session_subpath=req_ctx.get("session_subpath") or None
            )
            use_session_naming = True
        elif req_ctx.get("session_subpath") or req_ctx.get("source") == "mobile_brb":
            cc_rating = None
            cc_pairing = "Auto/Any"
            allow_nsfw = _is_brb_nsfw_unlocked(state)
            allowed_families = set(state.get("allowed_model_families") or [])
            output_dir, ui_subfolder, _ = _resolve_mobile_session_output_dir(
                "brb", session_subpath=req_ctx.get("session_subpath") or None
            )
            use_session_naming = True
        else:
            cc_rating = None
            cc_pairing = "Auto/Any"
            allow_nsfw = _is_brb_nsfw_unlocked(state)
            allowed_families = set(state.get("allowed_model_families") or [])
            output_dir = _ensure_brb_output_and_readme(is_first_init=is_first_init, state=state)
            ui_subfolder = BRB_SUBFOLDER
            use_session_naming = False

        sys_rng = random.SystemRandom()
        run_seed = sys_rng.randint(1, (1 << 63) - 1)
        rng = random.Random(run_seed)

        cc_models = list(cc_cfg.get("models") or []) if cc_cfg else None
        cc_loras = list(cc_cfg.get("loras") or []) if cc_cfg else None
        cc_mediums = list(cc_cfg.get("base_mediums") or []) if cc_cfg else None
        cc_casts = list(cc_cfg.get("cast_counts") or []) if cc_cfg else []
        cc_themes = (
            _resolve_casting_couch_theme_ids(cc_cfg.get("themes") or [], cc_cfg.get("content_rating", "SFW Only"))
            if cc_cfg else None
        )
        preferred_lora_families = _resolve_preferred_lora_families_for_filters(cc_loras) if cc_loras else None

        with _isolated_bus_lane_99():
            model = clip = vae = positive = negative = None
            sampled_image = sampled_latent = detailed_image = final_image = None
            current_stage = "Step 1: Model Load"
            try:
                install_safe_stdio_guard()
                # Step 0: Purge VRAM/RAM before loading any model/CLIP/VAE
                current_stage = "Step 0: Pre-Run Purge"
                _purge_vram_and_ram()

                # Step 1: Roll 1-4 cast count (capped at 2 on first init; or Casting Couch cast_counts), then select & load a compatible image model
                current_stage = "Step 1: Model Load"
                if cc_casts:
                    cast_count = rng.choice(cc_casts)
                elif is_first_init:
                    cast_count = rng.randint(1, 2)
                else:
                    cast_count = rng.randint(1, 4)
                cand, model, clip, vae, cast_count = self._run_step1_load_model(
                    rng,
                    cast_count=cast_count,
                    model_name_override=explicit_model,
                    allowed_families=allowed_families,
                    model_filters=cc_models,
                    preferred_lora_families=preferred_lora_families,
                    first_init_safe=is_first_init,
                )

                # Step 2: Pick strictly Character LoRAs matching rolled cast_count (prefer popular ones on first init)
                current_stage = "Step 2: Cast LoRAs"
                model, clip = self._run_step2_cast_loras(
                    cand,
                    model,
                    clip,
                    cast_count,
                    rng,
                    lora_filters=cc_loras,
                    popularity_bias_config=(_FIRST_INIT_LORA_BIAS_CONFIG if is_first_init else None),
                )

                # Step 3: Arm Lip Service for fresh scene & regional staging (SFW Only, Both, or NSFW)
                current_stage = "Step 3: Lip Service"
                model, positive, negative, clip, exec_seed = self._run_step3_lip_service(
                    cand, model, clip, cast_count, run_seed,
                    allow_nsfw=allow_nsfw,
                    base_mediums=cc_mediums,
                    theme_ids=cc_themes,
                    walk_index=(cc_cfg.get("walk_index") if isinstance(cc_cfg, dict) else None),
                    content_rating=cc_rating,
                    cast_pairing=cc_pairing,
                    first_init_safe=is_first_init,
                )

                # Step 4: Sample via Hold My Beer (AUTO + forced Tiled VAE + auto V8 + landscape guardrail for 3+ cast)
                current_stage = "Step 4: Sampling"
                sampled_image, sampled_latent, steps, cfg, sampler_name, scheduler = self._run_step4_sample(
                    cand, model, positive, negative, clip, vae, exec_seed, cast_count=cast_count, rng=rng
                )

                # Step 5: Face + Eye detailing via Catfishin'
                current_stage = "Step 5: Catfishin'"
                detailed_image = self._run_step5_catfishin(
                    cand, sampled_image, model, clip, vae,
                    exec_seed, steps, cfg, sampler_name, scheduler
                )

                # Step 6: Purge VRAM/RAM before 2x upscale & finishing via Spit Shine
                current_stage = "Step 6: Spit Shine"
                model = clip = vae = positive = negative = None
                sampled_image = sampled_latent = None
                _purge_vram_and_ram()

                final_image = self._run_step6_spit_shine(detailed_image)

                # Step 7: Save stealth metadata-free PNG + Money Shot executive .txt sidecar
                current_stage = "Step 7: Save Output"
                elapsed = time.perf_counter() - t_start
                explicit_png = (
                    _next_session_filename(output_dir, cand["stem"], cast_count)
                    if use_session_naming
                    else None
                )
                png_filename = self._save_stealth_png_and_sidecar(
                    final_image, output_dir, cand["stem"], elapsed, explicit_filename=explicit_png
                )
                if is_first_init:
                    _save_brb_state({"initialized": True})
                family_label = str(
                    getattr(cand.get("spec"), "display_name", None) or cand.get("family_key") or "unknown"
                ).strip()
                _record_brb_batch_completion(
                    model_stem=cand["stem"],
                    family_label=family_label,
                    cast_count=cast_count,
                    elapsed_seconds=elapsed,
                    png_filename=png_filename,
                    run_started_at=t_start,
                )
                return {
                    "ui": {
                        "images": [
                            {
                                "filename": png_filename,
                                "subfolder": ui_subfolder,
                                "type": "output",
                            }
                        ],
                        "is_first_init": [bool(is_first_init)],
                    }
                }
            except Exception as exc:
                interrupt_exc = getattr(mm, "InterruptProcessingException", None)
                if interrupt_exc is not None and isinstance(exc, interrupt_exc):
                    _reset_brb_batch_tracker()
                    raise
                if _get_remaining_brb_queue_count() <= 0:
                    _reset_brb_batch_tracker()
                prefixed_msg = _log_and_format_brb_exception(current_stage, exc)
                _notify_brb_failure(current_stage, f"{type(exc).__name__}: {exc}")
                raise RuntimeError(prefixed_msg) from exc
            finally:
                # Step 8: Guarantee clean VRAM/RAM purge at end of every press/batch tick
                model = clip = vae = positive = negative = None
                sampled_image = sampled_latent = detailed_image = final_image = None
                _purge_vram_and_ram()


NODE_CLASS_MAPPINGS = {
    "TheBigRedButton": TheBigRedButton,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TheBigRedButton": "The Big Red Button",
}
