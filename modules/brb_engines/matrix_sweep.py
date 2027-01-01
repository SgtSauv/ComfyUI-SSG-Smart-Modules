# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/matrix_sweep.py
# Status: Matrix Sweep Planner, Summary Writer, Session Path Helpers & Sweep Execution Engine for The Big Red Button.
# ==========================================================================

import gc
import json
import os
import random
import re
import time
from datetime import datetime

import folder_paths
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    compute_area_preserving_dimensions,
    get_model_family_spec,
    get_ratio_cast_budget,
)
from ssg_sweep_telemetry import (
    init_sweep_diagnostics,
    record_sweep_guardrail,
    record_sweep_loras,
)

from .lora_bias import (
    load_preferred_sweep_loras as _load_preferred_sweep_loras,
    resolve_sweep_lora_bias_config as _resolve_sweep_lora_bias_config,
)
from .sweep_review_video import (
    build_sweep_review_video,
    is_sweep_review_video_enabled,
)


BRB_SUBFOLDER = "The Big Red Button"
CANVAS_SWEEP_SUBFOLDER = "Matrix_Sweep"
_MATRIX_SWEEP_BASE_MEDIUMS = (
    "medium_photorealistic",
    "medium_anime_illustrated",
)
MOBILE_APPS_SUBFOLDER = "mobile_apps"
_MOBILE_APP_SUBFOLDERS = {
    "brb": "BRB",
    "matrix_sweep": "Matrix_Sweep",
    "casting_couch": "Casting_Couch",
}
_SESSION_SUBPATH_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})/([1-9]\d*)$")
_SAFE_STEM_RE = re.compile(r"[^A-Za-z0-9._-]+")
_MODEL_FILE_EXT_RE = re.compile(
    r"\.(?:safetensors|ckpt|pt|pth|bin|gguf|sft|onnx)$",
    re.IGNORECASE,
)


def _get_brb_module():
    from .. import big_red_button as _brb
    return _brb


def cleanup_sweep_memory(brb_mod=None, label: str = "") -> None:
    """
    Explicitly release cached segmenters, unload ComfyUI models, flush CUDA
    allocator cache, and run Python GC between sweep jobs so marathon sweeps
    do not sit at 93-95% VRAM and OOM during tiled VAE decode.
    """
    try:
        gc.collect()
    except Exception:
        pass

    purged_via_brb = False
    if brb_mod is not None and hasattr(brb_mod, "_purge_vram_and_ram"):
        try:
            brb_mod._purge_vram_and_ram()
            purged_via_brb = True
        except Exception as e:
            tag = f" ({label})" if label else ""
            print(f"[The Big Red Button] Warning during sweep memory purge{tag}: {e}")

    if not purged_via_brb:
        mm_mod = getattr(brb_mod, "mm", None) if brb_mod is not None else None
        if mm_mod is None:
            try:
                import comfy.model_management as mm_mod
            except Exception:
                mm_mod = None
        if mm_mod is not None:
            try:
                mm_mod.unload_all_models()
            except Exception:
                pass
            try:
                mm_mod.soft_empty_cache()
            except Exception:
                pass
        try:
            gc.collect()
        except Exception:
            pass
        torch_mod = getattr(brb_mod, "torch", None) if brb_mod is not None else None
        if torch_mod is None:
            try:
                import torch as torch_mod
            except Exception:
                torch_mod = None
        if torch_mod is not None:
            try:
                if torch_mod.cuda.is_available():
                    torch_mod.cuda.empty_cache()
            except Exception:
                pass


def _compute_matrix_sweep_counts(plan: dict) -> dict:
    jobs = list((plan or {}).get("jobs") or [])
    passed = 0
    failed = 0
    skipped = 0
    total_elapsed = 0.0
    for j in jobs:
        st = str(j.get("status") or "PENDING").upper()
        if st == "PASS":
            passed += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)
        elif st == "FAIL":
            failed += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)
        elif st == "SKIPPED":
            skipped += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)
    completed = passed + failed + skipped
    return {
        "total": len(jobs),
        "completed": completed,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "elapsed": total_elapsed,
    }


def _strip_model_file_ext(name: str) -> str:
    raw_base = os.path.basename(str(name or "").replace("\\", "/").strip())
    return _MODEL_FILE_EXT_RE.sub("", raw_base)


def _sanitize_model_stem(model_stem: str) -> str:
    base = _strip_model_file_ext(model_stem or "model")
    cleaned = _SAFE_STEM_RE.sub("_", base)
    cleaned = re.sub(r"_+", "_", cleaned).strip("._-")
    if not cleaned:
        cleaned = "model"
    return cleaned[:64]


def _next_session_filename(
    output_dir: str,
    model_stem: str,
    cast_count: int,
    now: datetime = None,
) -> str:
    """
    Formats saved image filenames for Mobile BRB, Mobile Matrix Sweep,
    Canvas Matrix Sweep, and Casting Couch as:
      <SafeModelStem>_<cast_count>c_<HH-MM-SS>_<seq:02d>.png
    ensuring neither the PNG nor its matching .txt sidecar collides.
    """
    safe_stem = _sanitize_model_stem(model_stem)
    safe_cast = max(1, int(cast_count or 1))
    hms = (now or datetime.now()).strftime("%H-%M-%S")
    seq = 1
    while True:
        base_name = f"{safe_stem}_{safe_cast}c_{hms}_{seq:02d}"
        png_name = f"{base_name}.png"
        txt_name = f"{base_name}.txt"
        if not os.path.exists(os.path.join(output_dir, png_name)) and not os.path.exists(os.path.join(output_dir, txt_name)):
            return png_name
        seq += 1


def _validate_session_subpath(raw_subpath: str) -> str:
    clean = str(raw_subpath or "").replace("\\", "/").strip().strip("/")
    if not clean or "\x00" in clean or ":" in clean or ".." in clean:
        raise ValueError(f"Invalid session_subpath: {raw_subpath!r}")
    m = _SESSION_SUBPATH_RE.fullmatch(clean)
    if not m:
        raise ValueError(f"session_subpath must match '<YYYY-MM-DD>/<session_num>', got: {raw_subpath!r}")
    date_part, sess_part = m.group(1), m.group(2)
    datetime.strptime(date_part, "%Y-%m-%d")
    sess_num = int(sess_part)
    if sess_num < 1:
        raise ValueError(f"session number must be positive: {raw_subpath!r}")
    return f"{date_part}/{sess_num}"


def _resolve_canvas_sweep_output_dir(output_base: str = None) -> tuple[str, str]:
    base_dir = os.path.abspath(output_base) if output_base else folder_paths.get_output_directory()
    sweep_dir = os.path.realpath(os.path.join(base_dir, CANVAS_SWEEP_SUBFOLDER))
    os.makedirs(sweep_dir, exist_ok=True)
    return sweep_dir, CANVAS_SWEEP_SUBFOLDER


def _resolve_mobile_session_output_dir(
    app_name: str,
    session_subpath: str = None,
    output_base: str = None,
) -> tuple[str, str, str]:
    clean_app = str(app_name or "").strip().lower()
    if clean_app not in _MOBILE_APP_SUBFOLDERS:
        raise ValueError(f"Unsupported mobile app scope: {app_name!r}")
    app_dir_name = _MOBILE_APP_SUBFOLDERS[clean_app]
    base_dir = os.path.abspath(output_base) if output_base else folder_paths.get_output_directory()
    app_root = os.path.realpath(os.path.join(base_dir, MOBILE_APPS_SUBFOLDER, app_dir_name))

    if session_subpath:
        rel_session = _validate_session_subpath(session_subpath)
    else:
        try:
            try:
                import ssg_mobile_routes
            except ImportError:
                from ...data.core import ssg_mobile_routes
            sess_info = ssg_mobile_routes.resolve_mobile_session(
                clean_app, create_new=True, output_dir=base_dir, create_dir=True
            )
            rel_session = sess_info["rel_path"]
        except Exception:
            today_str = datetime.now().strftime("%Y-%m-%d")
            day_dir = os.path.join(app_root, today_str)
            os.makedirs(day_dir, exist_ok=True)
            existing = [
                int(e) for e in os.listdir(day_dir)
                if e.isdigit() and int(e) >= 1 and os.path.isdir(os.path.join(day_dir, e))
            ]
            next_num = (max(existing) + 1) if existing else 1
            rel_session = f"{today_str}/{next_num}"

    date_part, sess_part = rel_session.split("/", 1)
    target_dir = os.path.realpath(os.path.join(app_root, date_part, sess_part))
    if os.path.commonpath([app_root, target_dir]) != app_root:
        raise ValueError("Resolved mobile session directory escapes app root")
    os.makedirs(target_dir, exist_ok=True)
    comfy_subfolder = f"{MOBILE_APPS_SUBFOLDER}/{app_dir_name}/{rel_session}"
    return target_dir, comfy_subfolder, rel_session


def _load_sweep_plan():
    try:
        sweep_plan_file = _get_brb_module()._get_brb_sweep_plan_file()
        if os.path.isfile(sweep_plan_file):
            with open(sweep_plan_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception as e:
        print(f"[The Big Red Button] Warning reading matrix sweep plan: {e}")
    return None


def _save_sweep_plan(plan: dict) -> None:
    try:
        brb_mod = _get_brb_module()
        telemetry_dir = brb_mod._get_brb_telemetry_dir()
        sweep_plan_file = brb_mod._get_brb_sweep_plan_file()
        os.makedirs(telemetry_dir, exist_ok=True)
        tmp_path = f"{sweep_plan_file}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        os.replace(tmp_path, sweep_plan_file)
    except Exception as e:
        print(f"[The Big Red Button] Warning saving matrix sweep plan: {e}")


def _clear_sweep_plan() -> bool:
    removed = False
    try:
        sweep_plan_file = _get_brb_module()._get_brb_sweep_plan_file()
        if os.path.isfile(sweep_plan_file):
            os.remove(sweep_plan_file)
            removed = True
    except Exception as e:
        print(f"[The Big Red Button] Warning clearing matrix sweep plan: {e}")
    return removed


def _retire_active_sweep_plan(reason: str = "STOPPED") -> bool:
    """
    Cleanly log out any active/stale matrix sweep plan left on disk by updating
    its summary status (if still ARMED / IN PROGRESS) and deleting the plan file.
    """
    plan = _load_sweep_plan()
    if isinstance(plan, dict):
        cur_status = str(plan.get("status") or "").strip().upper()
        if plan.get("sweep_dir") and cur_status in ("", "ARMED", "IN PROGRESS"):
            counts = _compute_matrix_sweep_counts(plan)
            plan["completed_count"] = counts["completed"]
            plan["passed_count"] = counts["passed"]
            plan["failed_count"] = counts["failed"]
            plan["skipped_count"] = counts["skipped"]
            plan["status"] = str(reason or "STOPPED").strip().upper()
            plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _write_matrix_sweep_summary(plan)
    return _clear_sweep_plan()


def _is_sweep_excluded_family(family_key: str, spec) -> bool:
    fk = str(family_key or "").strip().lower()
    brb_mod = _get_brb_module()
    if fk in brb_mod._VIDEO_FAMILY_KEYS:
        return True
    if bool(getattr(spec, "is_video", False)):
        return True
    if getattr(spec, "native_comfy_supported", True) is False:
        return True
    if getattr(spec, "ssg_workflow_supported", True) is False:
        return True
    if fk in brb_mod._BRB_DEFAULT_EXCLUDED_FAMILIES:
        return True
    return False


def _pick_representative_model(family_key: str, spec, fam_candidates: list) -> dict:
    family_is_distilled = _get_brb_module()._is_distilled_model(family_key, spec)
    distilled_tokens = ("turbo", "lightning", "schnell", "fast", "hyper", "lcm", "dmd")
    novelty_tokens = ("pvc", "figure", "doll", "toy", "chibi", "clay", "pixel", "3dcg", "blender")

    def _sort_key(cand):
        model_name = str(cand.get("model_name") or "")
        stem = str(cand.get("stem") or "")
        blob = f"{model_name} {stem}".lower()
        looks_distilled = any(tok in blob for tok in distilled_tokens)
        distilled_penalty = 1 if (not family_is_distilled and looks_distilled) else 0
        novelty_penalty = 1 if any(tok in blob for tok in novelty_tokens) else 0
        is_gguf = 1 if (model_name.startswith("GGUF/") or model_name.lower().endswith(".gguf")) else 0
        is_checkpoint = 0 if model_name.startswith("Checkpoints/") else 1
        return (distilled_penalty, novelty_penalty, is_gguf, is_checkpoint, stem.lower(), model_name.lower())

    return sorted(fam_candidates, key=_sort_key)[0]


def _select_sweep_resolution(spec, aspect_target: str, family_key: str = "", is_regional: bool = False) -> tuple[int, int]:
    """
    Selects a sweep resolution bucket capped at <= 1.35 MP (or the family's tighter
    regional `max_pixel_budget` when `is_regional=True`), preferring native
    16:9 / 9:16 / 3:2 buckets like 1344x768, 1280x768, 1280x720 over 2MP+
    1856x1088 so sweeps complete cleanly within target render budgets.
    When the family has no explicit native bucket matching `aspect_target` within
    the cap, derives area-preserving dimensions from the Model Matrix
    ratio buckets / `spec.native_resolutions[0]` snapped to the model stride
    instead of clamping to square or 3:4 fallbacks.
    """
    import math

    max_sweep_pixels = 1_350_000
    if is_regional and spec is not None:
        reg_ov = getattr(spec, "regional_overrides", None)
        if isinstance(reg_ov, dict) and reg_ov.get("max_pixel_budget"):
            try:
                reg_cap = int(reg_ov["max_pixel_budget"])
                if reg_cap >= 262_144:
                    max_sweep_pixels = min(max_sweep_pixels, reg_cap)
            except (TypeError, ValueError):
                pass
    ratio_log_tol = 0.12
    native_list = list(getattr(spec, "native_resolutions", ()) or ()) if spec is not None else []
    buckets = []
    for entry in native_list:
        raw = str(entry or "").strip().lower()
        if "x" not in raw:
            continue
        try:
            w_s, h_s = raw.split("x", 1)
            bw, bh = int(w_s.strip()), int(h_s.strip())
            if bw >= 256 and bh >= 256:
                buckets.append((bw, bh, bw / float(bh)))
        except Exception:
            continue

    clean_aspect = str(aspect_target or "").strip()
    fk_low = str(family_key or "").strip().lower()
    stride = max(64, int(getattr(spec, "spatial_grid_modulo", 16) or 16)) if spec is not None else 64

    min_native_area = min((b[0] * b[1] for b in buckets), default=0)
    max_native_area = max((b[0] * b[1] for b in buckets), default=0)
    min_native_side = min((min(b[0], b[1]) for b in buckets), default=0)
    is_1024_class = fk_low.startswith("pixart") or (max_native_area >= 1_000_000)
    if is_1024_class:
        min_side_floor = 768
        min_area_floor = max(min_native_area if min_native_area >= 768 * 768 else 0, 768 * 768)
    elif buckets and min_native_side >= 512:
        min_side_floor = 512
        min_area_floor = min_native_area
    else:
        min_side_floor = 256
        min_area_floor = min_native_area

    def _meets_native_floor(w: int, h: int) -> bool:
        return (
            w >= min_side_floor
            and h >= min_side_floor
            and (w * h) >= min_area_floor
            and (w * h) <= max_sweep_pixels
        )

    def _clamp_to_native_floor(w: int, h: int) -> tuple[int, int]:
        if _meets_native_floor(w, h):
            return w, h
        if w <= 0 or h <= 0:
            return w, h
        scale = 1.0
        if min(w, h) < min_side_floor:
            scale = max(scale, min_side_floor / float(min(w, h)))
        if min_area_floor > 0 and (w * h) < min_area_floor:
            scale = max(scale, math.sqrt(min_area_floor / float(w * h)))
        nw = max(min_side_floor, int(math.ceil((w * scale) / stride)) * stride)
        nh = max(min_side_floor, int(math.ceil((h * scale) / stride)) * stride)
        while nw * nh > max_sweep_pixels and max(nw, nh) > min_side_floor:
            if nw >= nh and (nw - stride) >= min_side_floor:
                nw -= stride
            elif (nh - stride) >= min_side_floor:
                nh -= stride
            else:
                break
        if w < h and nw >= nh:
            nw = max(min_side_floor, nh - stride)
        elif w > h and nw <= nh:
            nh = max(min_side_floor, nw - stride)
        return nw, nh

    def _area_preserving_fallback(ratio_label: str, default_wh: tuple[int, int]) -> tuple[int, int]:
        budget = None
        if spec is not None:
            budget_entry = get_ratio_cast_budget(family_key, ratio_label, spec=spec)
            if isinstance(budget_entry, dict):
                bw = int(budget_entry.get("width") or 0)
                bh = int(budget_entry.get("height") or 0)
                bp = bw * bh
                if _meets_native_floor(bw, bh):
                    return bw, bh
                if bp > 0:
                    target_base = max(bp, min(max_native_area, max_sweep_pixels)) if is_1024_class else bp
                    budget = max(min_area_floor, min(target_base, max_sweep_pixels))
        if budget is None:
            if buckets:
                base_area = max_native_area if is_1024_class else buckets[0][0] * buckets[0][1]
                budget = max(min_area_floor, min(base_area, max_sweep_pixels))
            else:
                return _clamp_to_native_floor(default_wh[0], default_wh[1])
        budget = min(budget, max_sweep_pixels)
        rw, rh = compute_area_preserving_dimensions(ratio_label, base_pixel_budget=budget, stride=stride)
        return _clamp_to_native_floor(rw, rh)

    if clean_aspect == "9:16":
        target_ar = 9.0 / 16.0
        matching_portrait = [
            b for b in buckets
            if b[0] < b[1]
            and (b[0] * b[1]) <= max_sweep_pixels
            and abs(math.log(b[2] / target_ar)) <= ratio_log_tol
        ]
        if matching_portrait:
            hd_portrait = [b for b in matching_portrait if (b[0] * b[1]) >= 980_000]
            pool = hd_portrait if hd_portrait else matching_portrait
            chosen = min(pool, key=lambda b: abs(math.log(b[2] / target_ar)))
            return chosen[0], chosen[1]
        return _area_preserving_fallback("9:16", (768, 1344))

    target_ar = 16.0 / 9.0
    if clean_aspect == "16:9":
        matching_landscape = [
            b for b in buckets
            if b[0] > b[1]
            and (b[0] * b[1]) <= max_sweep_pixels
            and abs(math.log(b[2] / target_ar)) <= ratio_log_tol
        ]
    else:
        matching_landscape = [
            b for b in buckets
            if b[0] > b[1] and (b[0] * b[1]) <= max_sweep_pixels
        ]
    if matching_landscape:
        hd_landscape = [b for b in matching_landscape if (b[0] * b[1]) >= 980_000]
        pool = hd_landscape if hd_landscape else matching_landscape
        if clean_aspect == "16:9":
            chosen = min(pool, key=lambda b: abs(math.log(b[2] / target_ar)))
        else:
            chosen = min(pool, key=lambda b: min(abs(b[2] - (16.0 / 9.0)), abs(b[2] - (3.0 / 2.0))))
        return chosen[0], chosen[1]
    return _area_preserving_fallback(clean_aspect or "16:9", (1344, 768))


def _format_sweep_lora_report(lora_names: list, cast_count: int, selection_info: dict = None) -> str:
    clean_names = []
    for raw in (lora_names or []):
        name = _strip_model_file_ext(raw)
        if name:
            clean_names.append(name)
    fallback_slots = max(0, int(cast_count or 1) - len(clean_names))
    if not clean_names:
        base_msg = "None (FALLBACK: Build-a-Bae DNA / Stunt Double — no compatible Character LoRA installed for family)"
        if isinstance(selection_info, dict) and selection_info.get("reason"):
            reason = str(selection_info["reason"])
            fb = str(selection_info.get("fallback_reason") or "").strip()
            tag = f"{reason}: {fb}" if fb else reason
            return f"{base_msg} [{tag}]"
        return base_msg
    if fallback_slots > 0:
        base = f"{', '.join(clean_names)} (Fallback: {fallback_slots} Build-a-Bae DNA / Stunt Double)"
    else:
        base = ", ".join(clean_names)
    if isinstance(selection_info, dict) and selection_info.get("reason"):
        reason = str(selection_info["reason"])
        fb = str(selection_info.get("fallback_reason") or "").strip()
        tag = f"{reason}: {fb}" if fb else reason
        return f"{base} [{tag}]"
    return base


def _write_matrix_sweep_summary(plan: dict) -> None:
    if bool((plan or {}).get("surgical_mode")):
        from .surgical_sweep import write_surgical_sweep_summary
        write_surgical_sweep_summary(plan)
        return

    sweep_dir = str(plan.get("sweep_dir") or "").strip()
    if not sweep_dir:
        return
    try:
        os.makedirs(sweep_dir, exist_ok=True)
    except Exception as e:
        print(f"[The Big Red Button] Warning creating sweep directory: {e}")
        return

    jobs = list(plan.get("jobs") or [])
    jobs_by_key = {}
    runs_passed = 0
    runs_failed = 0
    runs_skipped = 0
    total_elapsed = 0.0
    for j in jobs:
        fk = str(j.get("family_key") or "")
        ms = str(j.get("mode_slug") or "")
        jobs_by_key[(fk, ms)] = j
        st = str(j.get("status") or "PENDING").upper()
        if st == "PASS":
            runs_passed += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)
        elif st == "FAIL":
            runs_failed += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)
        elif st == "SKIPPED":
            runs_skipped += 1
            total_elapsed += float(j.get("elapsed_seconds") or 0.0)

    families = list(plan.get("families") or [])
    total_families = len(families)
    installed_families = int(plan.get("installed_families", 0))
    skipped_families = int(plan.get("skipped_families_count", 0))
    total_runs = len(jobs)
    runnable_runs = sum(1 for j in jobs if str(j.get("status") or "PENDING").upper() != "SKIPPED")
    runs_completed = runs_passed + runs_failed + runs_skipped
    status = str(plan.get("status") or "ARMED").upper()

    queued_runs_line = (
        f"Queued Runs        : {runnable_runs} runnable ({total_runs} total slots; Solo 9:16 + 4-Cast 16:9 for base models, Solo 9:16 + Duo 16:9 for distilled/Turbo)"
    )

    lines = [
        "========================================================================",
        "THE BIG RED BUTTON — MATRIX SWEEP SUMMARY",
        "========================================================================",
        f"Status             : {status}",
    ]
    lines.extend([
        f"Created            : {plan.get('created_at', '')}",
        f"Last Updated       : {plan.get('updated_at', '')}",
        f"Sweep Folder       : {plan.get('sweep_subfolder', '')}",
        f"Image Families     : {total_families} total ({installed_families} installed, {skipped_families} skipped)",
        queued_runs_line,
        "Render Pipeline    : Raw Hold My Beer only (Model Matrix defaults, no Catfishin', no Spit Shine)",
        "========================================================================",
        "",
    ])

    for fam in families:
        f_idx = int(fam.get("index", 0))
        fk = str(fam.get("family_key") or "")
        disp = str(fam.get("display_name") or fk)
        f_status = str(fam.get("status") or "INSTALLED").upper()
        if f_status == "SKIPPED":
            reason = str(fam.get("reason") or "No compatible model / CLIP / VAE installed on disk")
            lines.append(f"[{f_idx:02d}] {fk} — {disp} | Status: SKIPPED")
            lines.append(f"     Reason: {reason}")
            lines.append("")
            continue

        model_stem = _strip_model_file_ext(fam.get("model_stem") or "")
        lines.append(f"[{f_idx:02d}] {fk} — {disp} | Model: {model_stem}")
        multi_slot = (
            ("duo_16x9", "Duo 16:9")
            if (fk, "duo_16x9") in jobs_by_key
            else ("4cast_16x9", "4-Cast 16:9")
        )
        for mode_slug, mode_label in (("solo_9x16", "Solo 9:16"), multi_slot):
            job = jobs_by_key.get((fk, mode_slug)) or {}
            j_status = str(job.get("status") or "PENDING").upper()
            if j_status == "PENDING":
                lines.append(f"     {mode_label:<11}: PENDING")
            else:
                res_str = str(job.get("resolution") or "N/A")
                elapsed_s = float(job.get("elapsed_seconds") or 0.0)
                done_at = str(job.get("completed_at") or "")
                lora_str = str(job.get("lora_report") or "None")
                entry = f"     {mode_label:<11}: {j_status} | {res_str} | Time: {elapsed_s:.2f}s"
                if done_at:
                    entry += f" | Completed: {done_at}"
                entry += f" | LoRAs: {lora_str}"
                err_msg = str(job.get("error") or "").strip()
                if j_status == "FAIL" and err_msg:
                    entry += f" | Error: {err_msg}"
                elif j_status == "SKIPPED" and err_msg:
                    entry += f" | Reason: {err_msg}"
                lines.append(entry)
        lines.append("")

    lines.extend([
        "========================================================================",
        "RUNNING TOTALS",
        "========================================================================",
        f"Families Tested    : {installed_families}",
        f"Families Skipped   : {skipped_families}",
        f"Runs Completed     : {runs_completed} / {total_runs}",
        f"Runs Passed        : {runs_passed}",
        f"Runs Failed        : {runs_failed}",
        f"Runs Skipped       : {runs_skipped}",
        f"Total Elapsed Time : {total_elapsed:.2f}s",
        "========================================================================",
        "",
    ])

    is_mobile_sweep = (
        str(plan.get("source") or "").strip().lower() in ("mobile", "mobile_brb", "matrix_sweep")
        or bool(plan.get("session_subpath"))
    )
    sweep_id = str(plan.get("sweep_subfolder") or plan.get("created_at") or sweep_dir).strip()
    awarded_sweep_id = str(plan.get("awarded_sweep_id") or "").strip()
    should_append_reward = False
    if awarded_sweep_id:
        should_append_reward = True
        if "code_awarded_is_mobile" in plan:
            is_mobile_sweep = bool(plan.get("code_awarded_is_mobile"))
    else:
        brb_mod = _get_brb_module()
        brb_state = brb_mod._load_brb_state()
        if not brb_state.get("matrix_sweep_code_awarded"):
            should_append_reward = True
            plan["awarded_sweep_id"] = sweep_id
            plan["code_awarded_is_mobile"] = is_mobile_sweep
            brb_mod._save_brb_state({"matrix_sweep_code_awarded": True})
            if status in ("ARMED", "IN PROGRESS"):
                try:
                    _save_sweep_plan(plan)
                except Exception:
                    pass

    if should_append_reward:
        if is_mobile_sweep:
            reward_text = (
                "Thank you for finding the Easter egg and giving this module a shot — "
                "I hope you enjoyed what it can do. For somebody who's already using "
                "mobile access, you're truly going to enjoy this next Easter egg. "
                "Here's your code: CASTING COUCH"
            )
        else:
            reward_text = (
                "Thank you for finding the Easter egg and giving this module a shot — "
                "I hope you enjoyed what it can do. When you're ready for the next "
                "sealed file, the code you're looking for is: CASTING COUCH"
            )
        lines.extend([
            "========================================================================",
            reward_text,
            "========================================================================",
            "",
        ])

    summary_path = os.path.join(sweep_dir, "MATRIX_SWEEP_SUMMARY.txt")
    tmp_path = f"{summary_path}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        os.replace(tmp_path, summary_path)
    except Exception as e:
        print(f"[The Big Red Button] Warning writing MATRIX_SWEEP_SUMMARY.txt: {e}")


def _find_next_pending_sweep_index(jobs: list, start_idx: int = 0) -> int:
    idx = max(0, int(start_idx or 0))
    while idx < len(jobs):
        if str(jobs[idx].get("status") or "PENDING").upper() == "PENDING":
            return idx
        idx += 1
    return len(jobs)


_MATRIX_SWEEP_PINNED_FAMILY_POSITIONS = (
    ("ideogram46", 2),  # 3rd position (0-based index 2)
)


def _order_matrix_sweep_families(family_items: list) -> list:
    """
    Preserve SSG_MODEL_MATRIX ordering while moving pinned families to their
    target 0-based positions when present (clamped safely for short lists).
    """
    ordered = list(family_items or [])
    for target_key, target_idx in _MATRIX_SWEEP_PINNED_FAMILY_POSITIONS:
        matches = [item for item in ordered if str(item[0] or "").strip().lower() == target_key]
        if not matches:
            continue
        remaining = [item for item in ordered if str(item[0] or "").strip().lower() != target_key]
        insert_at = max(0, min(int(target_idx), len(remaining)))
        ordered = remaining[:insert_at] + matches + remaining[insert_at:]
    return ordered


def _build_matrix_sweep_plan(source: str = "canvas", session_subpath: str = None) -> dict:
    brb_mod = _get_brb_module()
    # Scan all compatible image models without the cast_count >= 3 distilled filter or user allowlist
    all_compatible = brb_mod._collect_compatible_image_models(cast_count=1, allowed_families=None)
    grouped = {}
    for cand in all_compatible:
        model_name = str(cand.get("model_name") or "").strip()
        if not model_name or model_name == "None":
            continue
        compat_info = brb_mod._inspect_candidate_compatibility(model_name)
        if compat_info.get("compatible") is False:
            continue
        fk = str(cand.get("family_key") or "").strip().lower()
        if fk:
            grouped.setdefault(fk, []).append(cand)

    clean_source = str(source or "canvas").strip().lower()
    is_mobile_sweep = clean_source in ("mobile", "mobile_brb", "matrix_sweep") or bool(session_subpath)
    resolved_session_subpath = ""
    if is_mobile_sweep:
        sweep_dir, sweep_subfolder, resolved_session_subpath = _resolve_mobile_session_output_dir(
            "matrix_sweep", session_subpath=session_subpath
        )
    else:
        sweep_dir, sweep_subfolder = _resolve_canvas_sweep_output_dir()

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    families = []
    skipped_families = []
    jobs = []
    installed_count = 0
    family_idx = 0

    ordered_families = _order_matrix_sweep_families([
        (fk, sp) for fk, sp in SSG_MODEL_MATRIX.items()
        if not _is_sweep_excluded_family(fk, sp)
    ])

    for family_key, spec in ordered_families:
        family_idx += 1
        disp = str(getattr(spec, "display_name", family_key) or family_key)
        fam_cands = grouped.get(family_key, [])

        if not fam_cands:
            skip_entry = {
                "index": family_idx,
                "family_key": family_key,
                "display_name": disp,
                "status": "SKIPPED",
                "reason": "No compatible model / CLIP / VAE installed on disk",
            }
            families.append(skip_entry)
            skipped_families.append(skip_entry)
            continue

        rep = _pick_representative_model(family_key, spec, fam_cands)
        clean_stem = _strip_model_file_ext(rep.get("stem") or rep.get("model_name") or "")
        serializable_cand = {
            "model_name": rep["model_name"],
            "stem": clean_stem,
            "family_key": family_key,
            "clip_name1": rep["clip_name1"],
            "clip_name2": rep["clip_name2"],
            "clip_name3": rep["clip_name3"],
            "vae_name": rep["vae_name"],
        }
        installed_count += 1
        families.append({
            "index": family_idx,
            "family_key": family_key,
            "display_name": disp,
            "status": "INSTALLED",
            "model_stem": clean_stem,
        })

        allow_crowd_4cast = brb_mod._is_full_base_model_for_crowd(family_key, spec)
        family_slots = (
            (
                (1, "9:16", "solo_9x16", "Solo 9:16"),
                (4, "16:9", "4cast_16x9", "4-Cast 16:9"),
            )
            if allow_crowd_4cast
            else (
                (1, "9:16", "solo_9x16", "Solo 9:16"),
                (2, "16:9", "duo_16x9", "Duo 16:9"),
            )
        )
        for cast_count, aspect_target, mode_slug, mode_label in family_slots:
            jobs.append({
                "run_index": len(jobs) + 1,
                "family_index": family_idx,
                "family_key": family_key,
                "display_name": disp,
                "cand": serializable_cand,
                "cast_count": cast_count,
                "aspect_target": aspect_target,
                "mode_slug": mode_slug,
                "mode_label": mode_label,
                "status": "PENDING",
                "resolution": "",
                "elapsed_seconds": 0.0,
                "completed_at": "",
                "lora_report": "",
                "error": "",
            })

    first_pending_idx = _find_next_pending_sweep_index(jobs, 0)
    pending_runs = sum(1 for j in jobs if str(j.get("status") or "PENDING").upper() == "PENDING")

    plan = {
        "created_at": now_str,
        "updated_at": now_str,
        "status": "ARMED" if pending_runs > 0 else "COMPLETED",
        "source": "mobile" if is_mobile_sweep else "canvas",
        "session_subpath": resolved_session_subpath,
        "sweep_dir": sweep_dir,
        "sweep_subfolder": sweep_subfolder,
        "next_index": first_pending_idx,
        "total_runs": pending_runs,
        "installed_families": installed_count,
        "skipped_families_count": len(skipped_families),
        "skipped_families": skipped_families,
        "families": families,
        "jobs": jobs,
    }

    if pending_runs > 0:
        _save_sweep_plan(plan)
    else:
        _clear_sweep_plan()
    _write_matrix_sweep_summary(plan)
    return plan


def finalize_matrix_sweep_job(plan: dict, jobs: list, job_idx: int) -> None:
    plan["jobs"] = jobs
    plan["next_index"] = _find_next_pending_sweep_index(jobs, job_idx + 1)
    plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    counts = _compute_matrix_sweep_counts(plan)
    plan["completed_count"] = counts["completed"]
    plan["passed_count"] = counts["passed"]
    plan["failed_count"] = counts["failed"]
    plan["skipped_count"] = counts["skipped"]
    if plan["next_index"] >= len(jobs):
        plan["status"] = "COMPLETED"
        _write_matrix_sweep_summary(plan)
        _clear_sweep_plan()
        try:
            brb_mod = _get_brb_module()
            brb_state = brb_mod._load_brb_state()
            if is_sweep_review_video_enabled(brb_state):
                sweep_dir = str(plan.get("sweep_dir") or "").strip()
                if sweep_dir:
                    build_sweep_review_video(sweep_dir)
        except Exception as e:
            print(f"[The Big Red Button] Warning generating sweep review video: {e}")
    else:
        plan["status"] = "IN PROGRESS"
        _save_sweep_plan(plan)
        _write_matrix_sweep_summary(plan)


def build_sweep_runtime_candidate(job: dict) -> dict:
    family_key = str(job.get("family_key") or "sdxl_base").strip().lower()
    spec = get_model_family_spec(family_key)
    raw_cand = dict(job.get("cand") or {})
    clean_stem = _strip_model_file_ext(raw_cand.get("stem") or raw_cand.get("model_name") or "")
    return {
        "model_name": raw_cand.get("model_name", "None"),
        "stem": clean_stem,
        "family_key": family_key,
        "spec": spec,
        "clip_name1": raw_cand.get("clip_name1", "None"),
        "clip_name2": raw_cand.get("clip_name2", "None"),
        "clip_name3": raw_cand.get("clip_name3", "None"),
        "vae_name": raw_cand.get("vae_name", "None"),
    }


def execute_matrix_sweep_job(node, plan: dict):
    brb_mod = _get_brb_module()
    brb_mod.install_safe_stdio_guard()
    t_start = time.perf_counter()
    jobs = list(plan.get("jobs") or [])
    job_idx = _find_next_pending_sweep_index(jobs, int(plan.get("next_index", 0)))
    if job_idx >= len(jobs):
        plan["next_index"] = len(jobs)
        plan["status"] = "COMPLETED"
        _write_matrix_sweep_summary(plan)
        _clear_sweep_plan()
        return {"ui": {"images": [], "is_first_init": [False], "is_sweep": [True]}}
    plan["next_index"] = job_idx
    job = jobs[job_idx]

    if bool(plan.get("surgical_mode") or job.get("surgical_mode")):
        from .surgical_sweep import execute_surgical_sweep_job
        return execute_surgical_sweep_job(node, plan, jobs, job_idx)

    cand = node._build_sweep_runtime_candidate(job)
    family_key = cand["family_key"]
    clean_stem = cand["stem"]
    cast_count = int(job.get("cast_count") or 1)
    aspect_target = str(job.get("aspect_target") or ("9:16" if cast_count == 1 else "16:9")).strip()
    default_mode_slug = "solo_9x16" if cast_count == 1 else ("duo_16x9" if cast_count == 2 else "4cast_16x9")
    mode_slug = str(job.get("mode_slug") or default_mode_slug).strip()
    run_index = int(job.get("run_index") or (job_idx + 1))
    sweep_dir = str(plan.get("sweep_dir") or brb_mod._ensure_brb_output_and_readme(is_first_init=False))
    sweep_subfolder = str(plan.get("sweep_subfolder") or BRB_SUBFOLDER)
    os.makedirs(sweep_dir, exist_ok=True)

    is_regional_job = bool(cast_count >= 2)
    target_w, target_h = _select_sweep_resolution(
        cand["spec"], aspect_target, family_key=family_key, is_regional=is_regional_job
    )
    run_seed = random.SystemRandom().randint(1, (1 << 63) - 1)
    rng = random.Random(run_seed)
    lora_report = "N/A (failed prior to LoRA casting)"
    png_filename = None

    # Pre-load compatibility gate: re-verify cached sweep plan entries before touching Model Omnibus
    compat_info = brb_mod._inspect_candidate_compatibility(cand["model_name"])
    if compat_info.get("compatible") is False:
        badge = str(compat_info.get("badge") or "INCOMPATIBLE").strip()
        reason = str(compat_info.get("reason") or "Flagged incompatible by SSG Model Omnibus.").strip()
        elapsed = time.perf_counter() - t_start
        print(
            f"[The Big Red Button] Matrix Sweep SKIP [{run_index:02d}/{len(jobs)}] "
            f"{family_key} ({mode_slug}) Model={clean_stem}: [{badge}] {reason}"
        )
        job.update({
            "status": "SKIPPED",
            "resolution": f"{target_w}x{target_h}",
            "elapsed_seconds": round(elapsed, 2),
            "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "lora_report": "N/A (skipped incompatible model)",
            "error": f"[{badge}] {reason}"[:300],
        })
        node._finalize_matrix_sweep_job(plan, jobs, job_idx)
        return {"ui": {"images": [], "is_first_init": [False], "is_sweep": [True]}}

    cleanup_sweep_memory(brb_mod, label="matrix pre-job")
    try:
        with brb_mod._isolated_bus_lane_99():
            model = clip = vae = positive = negative = None
            sampled_image = sampled_latent = None
            sweep_aborted = False
            sweep_diag = init_sweep_diagnostics(
                run_index=run_index,
                total_runs=len(jobs),
                family_key=family_key,
                model_stem=clean_stem,
                mode_slug=mode_slug,
                aspect_target=aspect_target,
                target_cast_count=cast_count,
                target_resolution=(target_w, target_h),
            )
            brb_lane_bus = brb_mod.SSG_BACKEND_BUS.setdefault(brb_mod.BRB_LANE, {})
            brb_lane_bus["matrix_sweep"] = sweep_diag
            brb_lane_bus["is_matrix_sweep"] = True
            if (target_w * target_h) <= 1_350_000 and aspect_target == "16:9" and target_w <= target_h:
                record_sweep_guardrail(
                    brb_mod.BRB_LANE,
                    "matrix_sweep.resolution",
                    "native_resolution_square_fallback",
                    f"Requested {aspect_target} but family '{family_key}' clamped to {target_w}x{target_h} from native_resolutions.",
                    kind="clamp",
                )
            elif (target_w * target_h) <= 1_350_000 and aspect_target == "9:16" and target_w >= target_h:
                record_sweep_guardrail(
                    brb_mod.BRB_LANE,
                    "matrix_sweep.resolution",
                    "native_resolution_square_fallback",
                    f"Requested {aspect_target} but family '{family_key}' clamped to {target_w}x{target_h} from native_resolutions.",
                    kind="clamp",
                )
            try:
                omnibus = brb_mod.mod_omnibus.SSGModelOmnibus()
                deck_cfg = json.dumps({"bus_lane": brb_mod.BRB_LANE, "target_model": family_key})
                model, clip, vae, _ = omnibus.load_model_pipeline(
                    target_socket=brb_mod.BRB_SOCKET,
                    model_name=cand["model_name"],
                    clip_name1=cand["clip_name1"],
                    clip_name2=cand["clip_name2"],
                    clip_name3=cand["clip_name3"],
                    vae_name=cand["vae_name"],
                    deck_config=deck_cfg,
                )
                if model is None or clip is None or vae is None:
                    raise RuntimeError(f"SSG Model Omnibus returned incomplete pipeline for '{clean_stem}'.")

                try:
                    brb_state = brb_mod._load_brb_state()
                except Exception:
                    brb_state = None
                preferred_loras = _load_preferred_sweep_loras()
                lora_bias_cfg = _resolve_sweep_lora_bias_config(
                    plan=plan,
                    brb_state=brb_state,
                    preferred_loras=preferred_loras,
                )
                step2_out = node._run_step2_cast_loras(
                    cand, model, clip, cast_count, rng,
                    return_applied=True,
                    popularity_bias_config=lora_bias_cfg,
                    return_selection_info=True,
                )
                if isinstance(step2_out, tuple) and len(step2_out) >= 4:
                    model, clip, applied_loras, lora_selection_info = step2_out[:4]
                else:
                    model, clip, applied_loras = step2_out[:3]
                    lora_selection_info = None
                lora_report = _format_sweep_lora_report(applied_loras, cast_count, selection_info=lora_selection_info)
                record_sweep_loras(brb_mod.BRB_LANE, applied_loras, cast_count, selection_info=lora_selection_info)

                content_rating = brb_mod._resolve_brb_content_rating(brb_state) if brb_state else "SFW Only"
                model, positive, negative, clip, exec_seed = node._run_step3_lip_service(
                    cand, model, clip, cast_count, run_seed,
                    allow_nsfw=(content_rating != "SFW Only"),
                    aspect_target=aspect_target,
                    base_mediums=list(_MATRIX_SWEEP_BASE_MEDIUMS),
                    content_rating=content_rating,
                )

                sampled_image, sampled_latent, _steps, _cfg, _sampler, _scheduler = node._run_step4_sample(
                    cand, model, positive, negative, clip, vae, exec_seed,
                    cast_count=cast_count, rng=rng,
                    forced_resolution=(target_w, target_h), forced_aspect=aspect_target,
                    is_regional=is_regional_job,
                )

                actual_w, actual_h = target_w, target_h
                if brb_mod.torch.is_tensor(sampled_image) and sampled_image.ndim == 4:
                    actual_h, actual_w = int(sampled_image.shape[1]), int(sampled_image.shape[2])
                sweep_diag["actual_resolution"] = [actual_w, actual_h]

                elapsed = time.perf_counter() - t_start
                explicit_png = _next_session_filename(sweep_dir, clean_stem, cast_count)
                png_filename = node._save_stealth_png_and_sidecar(
                    sampled_image, sweep_dir, clean_stem, elapsed,
                    explicit_filename=explicit_png, is_matrix_sweep=True,
                )
                lora_selection_summary = None
                if isinstance(lora_selection_info, dict) and lora_selection_info.get("reason"):
                    lora_selection_summary = {
                        "reason": lora_selection_info.get("reason", ""),
                        "fallback_reason": lora_selection_info.get("fallback_reason", ""),
                        "preferred_override": bool(lora_selection_info.get("preferred_override", False)),
                        "preferred_count": int(lora_selection_info.get("preferred_count") or 0),
                        "pool_size": int(lora_selection_info.get("pool_size") or 0),
                        "scored_pool_size": int(lora_selection_info.get("scored_pool_size") or 0),
                        "picked_details": list(lora_selection_info.get("picked_details") or []),
                    }
                job.update({
                    "status": "PASS",
                    "resolution": f"{actual_w}x{actual_h}",
                    "elapsed_seconds": round(elapsed, 2),
                    "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "lora_report": lora_report,
                    "lora_selection": lora_selection_summary,
                    "error": "",
                })
            except Exception as err:
                interrupt_exc = getattr(brb_mod.mm, "InterruptProcessingException", None)
                if interrupt_exc is not None and isinstance(err, interrupt_exc):
                    sweep_aborted = True
                    plan["jobs"] = jobs
                    counts = _compute_matrix_sweep_counts(plan)
                    plan["completed_count"] = counts["completed"]
                    plan["passed_count"] = counts["passed"]
                    plan["failed_count"] = counts["failed"]
                    plan["skipped_count"] = counts["skipped"]
                    plan["status"] = "ABORTED"
                    plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    _write_matrix_sweep_summary(plan)
                    _clear_sweep_plan()
                    raise
                elapsed = time.perf_counter() - t_start
                err_text = " ".join(str(err).split())[:300]
                print(
                    f"[The Big Red Button] Matrix Sweep FAIL [{run_index:02d}/{len(jobs)}] "
                    f"{family_key} ({mode_slug}) Model={clean_stem}: {err_text}"
                )
                job.update({
                    "status": "FAIL",
                    "resolution": f"{target_w}x{target_h}",
                    "elapsed_seconds": round(elapsed, 2),
                    "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "lora_report": lora_report,
                    "error": err_text,
                })
                sweep_aborted = True
                plan["jobs"] = jobs
                counts = _compute_matrix_sweep_counts(plan)
                plan["completed_count"] = counts["completed"]
                plan["passed_count"] = counts["passed"]
                plan["failed_count"] = counts["failed"]
                plan["skipped_count"] = counts["skipped"]
                plan["status"] = "ABORTED"
                plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                _write_matrix_sweep_summary(plan)
                _clear_sweep_plan()
            finally:
                if not sweep_aborted:
                    node._finalize_matrix_sweep_job(plan, jobs, job_idx)
                model = clip = vae = positive = negative = None
                sampled_image = sampled_latent = None
    finally:
        cleanup_sweep_memory(brb_mod, label="matrix post-job")

    ui_images = [{"filename": png_filename, "subfolder": sweep_subfolder, "type": "output"}] if png_filename else []
    return {"ui": {"images": ui_images, "is_first_init": [False], "is_sweep": [True]}}







