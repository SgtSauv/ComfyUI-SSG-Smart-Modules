# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/segmentation.py
# Status: 3-Tier Runtime Segmentation (SAM 3 -> SAM 2.1 -> YOLO-seg), Silhouette Extraction & V8 Refinement, Pose-Silhouette Compatibility Guard, and Segmentation API Routes for Hold My Beer.
# ==========================================================================

import gc
import importlib
import math
import os
import re
import sys

import cv2
import folder_paths
import numpy as np
import torch

from ssg_prompt_core import migrate_box_to_anchor_xy
from ssg_regional_engine import (
    SLOT_STYLE_2D_ANIME,
    apply_depth_ordered_silhouette_subtraction,
    compute_adaptive_dit_dilation,
    normalize_slot_style,
    trim_mask_upper_bounds,
)

try:
    from ssg_weight_resolver import (
        classify_sam_checkpoint,
        clear_weight_override,
        get_weight_override,
        rank_sam_checkpoints,
        rank_yolo_weights,
        resolve_best_segmenter,
        resolve_best_yolo,
        save_weight_override,
    )
except ImportError:
    from ...data.core.ssg_weight_resolver import (
        classify_sam_checkpoint,
        clear_weight_override,
        get_weight_override,
        rank_sam_checkpoints,
        rank_yolo_weights,
        resolve_best_segmenter,
        resolve_best_yolo,
        save_weight_override,
    )

try:
    from ultralytics import YOLO
    try:
        from ultralytics import SAM as ULTRALYTICS_SAM
    except Exception:
        ULTRALYTICS_SAM = None
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    YOLO = None
    ULTRALYTICS_SAM = None
    ULTRALYTICS_AVAILABLE = False

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

_CACHED_YOLO_SEG_MODEL = None
_CACHED_YOLO_SEG_NAME = None
_CACHED_SAM_MODEL = None
_CACHED_SAM_NAME = None
_CACHED_SAM_TIER = None

_SEG_ROUTES_REGISTERED = False


def get_cached_yolo_seg_name():
    return _CACHED_YOLO_SEG_NAME


def clear_cached_segmenters():
    """Releases cached YOLO/SAM segmenter models from VRAM/RAM."""
    global _CACHED_YOLO_SEG_MODEL, _CACHED_YOLO_SEG_NAME
    global _CACHED_SAM_MODEL, _CACHED_SAM_NAME, _CACHED_SAM_TIER
    cleared = []
    for label, model_obj in (("yolo_seg", _CACHED_YOLO_SEG_MODEL), ("sam", _CACHED_SAM_MODEL)):
        if model_obj is not None:
            cleared.append(label)
            try:
                if callable(getattr(model_obj, "reset_predictor", None)):
                    model_obj.reset_predictor()
            except Exception:
                pass
            try:
                inner = getattr(model_obj, "model", None)
                if inner is not None and hasattr(inner, "to"):
                    inner.to("cpu")
                elif hasattr(model_obj, "to"):
                    model_obj.to("cpu")
            except Exception:
                pass
            try:
                predictor = getattr(model_obj, "predictor", None)
                if predictor is not None:
                    pred_model = getattr(predictor, "model", None)
                    if pred_model is not None and hasattr(pred_model, "to"):
                        pred_model.to("cpu")
            except Exception:
                pass
    _CACHED_YOLO_SEG_MODEL = None
    _CACHED_YOLO_SEG_NAME = None
    _CACHED_SAM_MODEL = None
    _CACHED_SAM_NAME = None
    _CACHED_SAM_TIER = None
    gc.collect()
    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    return cleared


def get_yolo_seg_search_dirs():
    dirs = []
    for key in ["ultralytics", "yolo", "segmentation", "segm", "sams", "sam", "sam2", "sam3"]:
        try:
            paths = folder_paths.get_folder_paths(key)
            if paths:
                dirs.extend(paths)
        except Exception:
            pass

    base_m = getattr(folder_paths, "models_dir", None)
    if base_m:
        dirs.extend([
            os.path.join(base_m, "ultralytics", "segm"),
            os.path.join(base_m, "Ultralytics", "segm"),
            os.path.join(base_m, "ultralytics", "bbox"),
            os.path.join(base_m, "ultralytics"),
            os.path.join(base_m, "sams"),
            os.path.join(base_m, "sam"),
            os.path.join(base_m, "sam2"),
            os.path.join(base_m, "sam3"),
            os.path.join(base_m, "yolo"),
            os.path.join(base_m, "yolov8"),
            os.path.join(base_m, "segmentation"),
        ])

    if hasattr(folder_paths, "folder_names_and_paths"):
        for _, (path_list, _) in folder_paths.folder_names_and_paths.items():
            for p in path_list:
                dirs.extend([
                    os.path.join(p, "ultralytics", "segm"),
                    os.path.join(p, "Ultralytics", "segm"),
                    os.path.join(p, "sams"),
                    os.path.join(p, "sam"),
                    os.path.join(p, "sam2"),
                    os.path.join(p, "sam3"),
                    os.path.join(p, "yolo"),
                    os.path.join(p, "segmentation"),
                ])

    unique_dirs = []
    for d in dirs:
        norm = os.path.normpath(d)
        if norm not in unique_dirs and os.path.exists(norm):
            unique_dirs.append(norm)
    return unique_dirs


def _find_checkpoint_in_dirs(search_dirs, predicate):
    for d in search_dirs:
        try:
            for f in sorted(os.listdir(d)):
                if predicate(f.lower()):
                    return os.path.join(d, f)
        except Exception:
            pass
    return None


def _is_auto_weight_request(name) -> bool:
    s = str(name or "").strip()
    return not s or s.upper() == "AUTO"


def _get_mugshot_sam_module():
    """Lazily resolves modules.mug_shot so Hold My Beer reuses Mugshot's SAM 3 / SAM 2 loaders."""
    for mod_name, mod in list(sys.modules.items()):
        if mod is not None and (mod_name == "modules.mug_shot" or mod_name.endswith(".modules.mug_shot")):
            if hasattr(mod, "init_sam_interactive_predictor") or hasattr(mod, "_init_sam3_predictor"):
                return mod
    try:
        from .. import mug_shot as _mug
        return _mug
    except Exception:
        pass
    try:
        return importlib.import_module("modules.mug_shot")
    except Exception:
        return None


def _is_ultralytics_sam_ckpt(ckpt_path: str) -> bool:
    """Returns True only when Ultralytics' SAM builder natively supports the checkpoint filename."""
    if not ckpt_path or not ULTRALYTICS_AVAILABLE or ULTRALYTICS_SAM is None:
        return False
    base = os.path.basename(str(ckpt_path)).lower()
    if not base.endswith(".pt"):
        return False
    try:
        from ultralytics.models.sam import build as _u_sam_build
        supported = tuple(str(k).lower() for k in getattr(_u_sam_build, "sam_model_map", {}).keys())
        if supported:
            return any(base.endswith(k) for k in supported)
    except Exception:
        pass
    return base in (
        "sam_h.pt", "sam_l.pt", "sam_b.pt", "mobile_sam.pt",
        "sam2_t.pt", "sam2_s.pt", "sam2_b.pt", "sam2_l.pt",
        "sam2.1_t.pt", "sam2.1_s.pt", "sam2.1_b.pt", "sam2.1_l.pt",
    )


def _detect_sam_runtimes_for_hmb() -> dict:
    """Checks SAM 3 & SAM 2 runtime readiness via Mugshot's shared detector."""
    mug = _get_mugshot_sam_module()
    if mug is not None:
        if callable(getattr(mug, "detect_sam_runtimes", None)):
            try:
                return dict(mug.detect_sam_runtimes())
            except Exception:
                pass
        if callable(getattr(mug, "_detect_sam3_runtime", None)):
            try:
                sam3_ok, sam3_backend, extra_path = mug._detect_sam3_runtime()
                sam2_ok = ("sam2" in sys.modules) or (importlib.util.find_spec("sam2") is not None)
                return {
                    "sam3_runtime_ok": bool(sam3_ok),
                    "sam3_backend": sam3_backend,
                    "sam3_extra_sys_path": extra_path,
                    "sam2_runtime_ok": bool(sam2_ok),
                }
            except Exception:
                pass
    sam2_ok = ("sam2" in sys.modules) or (importlib.util.find_spec("sam2") is not None)
    return {
        "sam3_runtime_ok": False,
        "sam3_backend": None,
        "sam3_extra_sys_path": None,
        "sam2_runtime_ok": bool(sam2_ok),
    }


def _resolve_default_yolo_seg_name(search_dirs=None, telemetry_path=None):
    dirs = list(search_dirs) if search_dirs is not None else get_yolo_seg_search_dirs()
    best = resolve_best_yolo(
        search_dirs=dirs,
        slot="person_seg",
        task="seg",
        require_task=True,
        module_key="hold_my_beer",
        slot_key="person_seg",
        telemetry_path=telemetry_path,
    )
    return os.path.basename(best) if best else None

def detect_available_segmenter_tier(preferred_yolo=None, telemetry_path=None):
    """Unified runtime segmenter sniffer: SAM 3 -> SAM 2.1 -> SAM 2 -> best YOLO-seg."""
    search_dirs = get_yolo_seg_search_dirs()
    seg = resolve_best_segmenter(
        search_dirs=search_dirs,
        module_key="hold_my_beer",
        slot_key="segmenter",
        sam_extensions=(".safetensors", ".pt"),
        yolo_extensions=(".pt", ".onnx", ".engine"),
        telemetry_path=telemetry_path,
    )
    sam3_path = seg["sam3_path"]
    sam2_1_path = seg["sam2_1_path"]
    sam2_path = seg["sam2_best_path"]
    yolo_ranked = list(seg["yolo_candidates"] or [])

    yolo_path = seg["yolo_path"]
    if not _is_auto_weight_request(preferred_yolo) and str(preferred_yolo).strip() != "None":
        pref_clean = os.path.basename(str(preferred_yolo).strip()).lower()
        yolo_pref = _find_checkpoint_in_dirs(search_dirs, lambda fl: fl == pref_clean)
        if yolo_pref:
            yolo_path = yolo_pref
    else:
        saved_yolo = get_weight_override("hold_my_beer", "person_seg", telemetry_path=telemetry_path)
        if saved_yolo:
            saved_clean = os.path.basename(saved_yolo).lower()
            saved_match = _find_checkpoint_in_dirs(search_dirs, lambda fl: fl == saved_clean)
            if saved_match:
                yolo_path = saved_match

    rt = _detect_sam_runtimes_for_hmb()
    sam3_runtime_ok = bool(
        rt.get("sam3_runtime_ok")
        or (sam3_path and _is_ultralytics_sam_ckpt(sam3_path))
    )
    sam2_runtime_ok = bool(
        rt.get("sam2_runtime_ok")
        or (ULTRALYTICS_AVAILABLE and ULTRALYTICS_SAM is not None and (not sam2_path or _is_ultralytics_sam_ckpt(sam2_path)))
    )
    yolo_runtime_ok = bool(ULTRALYTICS_AVAILABLE and YOLO is not None)

    tiers = {
        "sam3": {
            "available": bool(sam3_path and sam3_runtime_ok),
            "model": os.path.basename(sam3_path) if sam3_path else None,
            "path": sam3_path,
            "runtime_ok": sam3_runtime_ok,
        },
        "sam2": {
            "available": bool(sam2_path and sam2_runtime_ok),
            "model": os.path.basename(sam2_path) if sam2_path else None,
            "path": sam2_path,
            "runtime_ok": sam2_runtime_ok,
        },
        "yolo": {
            "available": bool(yolo_path and yolo_runtime_ok),
            "model": os.path.basename(yolo_path) if yolo_path else None,
            "path": yolo_path,
            "runtime_ok": yolo_runtime_ok,
        },
    }

    active_tier = None
    active_path = None
    override_used = False
    override_tier = None

    if seg["override_used"] and seg["path"]:
        ov_group = "sam2" if seg["tier_group"] in ("sam2", "sam2.1") else str(seg["tier_group"] or "")
        if ov_group == "sam3" and (rt.get("sam3_runtime_ok") or _is_ultralytics_sam_ckpt(seg["path"])):
            active_tier, active_path, override_used, override_tier = "sam3", seg["path"], True, "sam3"
        elif ov_group == "sam2" and (rt.get("sam2_runtime_ok") or _is_ultralytics_sam_ckpt(seg["path"])):
            active_tier, active_path, override_used, override_tier = "sam2", seg["path"], True, "sam2"
        elif ov_group == "yolo" and yolo_runtime_ok:
            active_tier, active_path, override_used, override_tier = "yolo", seg["path"], True, "yolo"

    if active_tier is None:
        if tiers["sam3"]["available"]:
            active_tier, active_path = "sam3", sam3_path
        elif tiers["sam2"]["available"]:
            active_tier, active_path = "sam2", sam2_path
        elif tiers["yolo"]["available"]:
            active_tier, active_path = "yolo", yolo_path
        else:
            active_tier, active_path = "radial_fallback", None

    if active_tier == "radial_fallback":
        tier_detail = "radial_fallback"
    elif active_tier == "sam2" and active_path:
        tier_detail = str(classify_sam_checkpoint(active_path).get("tier") or "sam2")
    else:
        tier_detail = active_tier

    return {
        "active_tier": active_tier,
        "tier_detail": tier_detail,
        "active_model": os.path.basename(active_path) if active_path else "Soft Radial Fallback",
        "active_path": active_path,
        "sam3_path": sam3_path,
        "sam2_1_path": sam2_1_path,
        "sam2_path": sam2_path,
        "yolo_path": yolo_path,
        "sam_candidates": list(seg["sam_candidates"] or []),
        "yolo_candidates": yolo_ranked,
        "override_used": override_used,
        "override_tier": override_tier,
        "tiers": tiers,
        "sam3_backend": rt.get("sam3_backend"),
        "sam3_runtime_ok": sam3_runtime_ok,
        "sam2_runtime_ok": sam2_runtime_ok,
        "yolo_runtime_ok": yolo_runtime_ok,
        "ultralytics_available": bool(ULTRALYTICS_AVAILABLE),
        "sam_api_available": bool(ULTRALYTICS_SAM is not None or rt.get("sam3_runtime_ok") or rt.get("sam2_runtime_ok")),
    }


def load_selected_yolo_seg(model_filename=None, telemetry_path=None):
    global _CACHED_YOLO_SEG_MODEL, _CACHED_YOLO_SEG_NAME
    if not ULTRALYTICS_AVAILABLE or YOLO is None or str(model_filename or "").strip() == "None":
        return None

    search_dirs = get_yolo_seg_search_dirs()
    ranked_paths = rank_yolo_weights(
        search_dirs=search_dirs,
        slot="person_seg",
        task="seg",
        require_task=True,
        extensions=(".pt", ".onnx", ".engine"),
    )

    candidate_paths = []
    seen = set()

    def _push(path):
        if not path:
            return
        key = os.path.normcase(os.path.abspath(path))
        if key not in seen:
            seen.add(key)
            candidate_paths.append(path)

    if not _is_auto_weight_request(model_filename):
        target_clean = os.path.basename(str(model_filename).strip()).lower()
        exact = _find_checkpoint_in_dirs(search_dirs, lambda fl: fl == target_clean)
        if exact:
            _push(exact)
    else:
        saved_override = get_weight_override("hold_my_beer", "person_seg", telemetry_path=telemetry_path)
        if saved_override:
            ov_clean = os.path.basename(saved_override).lower()
            ov_path = _find_checkpoint_in_dirs(search_dirs, lambda fl: fl == ov_clean)
            if ov_path:
                _push(ov_path)

    for rp in ranked_paths:
        _push(rp)

    if not candidate_paths:
        return None

    preferred_name = os.path.basename(candidate_paths[0])
    if _CACHED_YOLO_SEG_MODEL is not None and _CACHED_YOLO_SEG_NAME == preferred_name:
        return _CACHED_YOLO_SEG_MODEL

    for target_path in candidate_paths:
        cand_name = os.path.basename(target_path)
        if _CACHED_YOLO_SEG_MODEL is not None and _CACHED_YOLO_SEG_NAME == cand_name:
            return _CACHED_YOLO_SEG_MODEL
        try:
            _CACHED_YOLO_SEG_MODEL = YOLO(target_path)
            _CACHED_YOLO_SEG_NAME = cand_name
            print(f"{AW_BLUE}[SSG V8 Engine]{AW_RESET} Loaded Person Segmentation model (Tier 3 YOLO): {_CACHED_YOLO_SEG_NAME}")
            return _CACHED_YOLO_SEG_MODEL
        except Exception as e:
            print(
                f"{AW_BLUE}[SSG V8 Warning]{AW_RESET} Failed loading YOLO segmentation weight "
                f"'{cand_name}' ({e}); trying next-ranked installed weight."
            )
            _CACHED_YOLO_SEG_MODEL = None
            _CACHED_YOLO_SEG_NAME = None
    return None


def _load_sam_checkpoint_for_hmb(ckpt_path: str, cand_tier: str):
    """
    Loads a SAM 3 or SAM 2.1/2 checkpoint for Hold My Beer chest-pin segmentation.
    - SAM 3 (.safetensors or non-Ultralytics .pt) reuses Mugshot's SAM 3 interactive predictor.
    - Meta SAM 2.1/2 (.pt such as sam2.1_hiera_base_plus.pt) reuses Mugshot's SAM 2 predictor.
    - Ultralytics-named SAM .pt weights (sam2.1_b.pt, etc.) use ULTRALYTICS_SAM with Mugshot fallback.
    """
    mug = _get_mugshot_sam_module()
    use_ultralytics = _is_ultralytics_sam_ckpt(ckpt_path)

    if use_ultralytics and ULTRALYTICS_SAM is not None:
        try:
            return ULTRALYTICS_SAM(ckpt_path), "ultralytics"
        except Exception as u_err:
            if mug is None or not callable(getattr(mug, "init_sam_interactive_predictor", None)):
                raise u_err

    if mug is not None:
        if callable(getattr(mug, "init_sam_interactive_predictor", None)):
            return mug.init_sam_interactive_predictor(ckpt_path, tier=cand_tier), f"mugshot_{cand_tier}"
        if cand_tier == "sam3" and callable(getattr(mug, "_detect_sam3_runtime", None)) and callable(getattr(mug, "_init_sam3_predictor", None)):
            sam3_ok, sam3_backend, extra_sys_path = mug._detect_sam3_runtime()
            if sam3_ok:
                return mug._init_sam3_predictor(ckpt_path, sam3_backend, extra_sys_path), f"mugshot_{sam3_backend}"

    if ULTRALYTICS_SAM is not None:
        return ULTRALYTICS_SAM(ckpt_path), "ultralytics"

    raise RuntimeError(f"No compatible SAM runtime available for {os.path.basename(ckpt_path)}")

def load_runtime_segmenter(preferred_yolo=None, telemetry_path=None):
    """Loads highest-priority runtime segmenter: SAM 3 -> SAM 2.1 -> SAM 2 -> best YOLO-seg."""
    global _CACHED_SAM_MODEL, _CACHED_SAM_NAME, _CACHED_SAM_TIER
    info = detect_available_segmenter_tier(preferred_yolo=preferred_yolo, telemetry_path=telemetry_path)
    tier, active_path = info["active_tier"], info["active_path"]

    if tier in ("sam3", "sam2"):
        sam_queue = []
        if active_path:
            sam_queue.append(active_path)
        for sp in info.get("sam_candidates", []):
            if not sp or sp in sam_queue:
                continue
            sp_tier = "sam3" if classify_sam_checkpoint(sp)["tier"] == "sam3" else "sam2"
            if tier == "sam2" and sp_tier == "sam3":
                continue
            sam_queue.append(sp)
        for sp in sam_queue:
            base = os.path.basename(sp)
            cand_tier = "sam3" if classify_sam_checkpoint(sp)["tier"] == "sam3" else "sam2"
            if _CACHED_SAM_MODEL is not None and _CACHED_SAM_NAME == base and _CACHED_SAM_TIER == cand_tier:
                return cand_tier, _CACHED_SAM_MODEL, base
            try:
                if _CACHED_SAM_MODEL is not None:
                    clear_cached_segmenters()
                loaded_model, backend_tag = _load_sam_checkpoint_for_hmb(sp, cand_tier)
                _CACHED_SAM_MODEL = loaded_model
                _CACHED_SAM_NAME = base
                _CACHED_SAM_TIER = cand_tier
                print(
                    f"{AW_BLUE}[SSG V8 Engine]{AW_RESET} Loaded Point-Prompted Segmenter "
                    f"({cand_tier.upper()} via {backend_tag}): {base}"
                )
                return cand_tier, _CACHED_SAM_MODEL, base
            except Exception as e:
                print(
                    f"{AW_BLUE}[SSG V8 Warning]{AW_RESET} Could not load {cand_tier.upper()} "
                    f"({base}): {e}; trying next-ranked segmenter."
                )

    eff_yolo_req = preferred_yolo
    if tier == "yolo" and active_path and (_is_auto_weight_request(preferred_yolo) or info.get("override_used")):
        eff_yolo_req = os.path.basename(active_path)
    yolo_model = load_selected_yolo_seg(eff_yolo_req, telemetry_path=telemetry_path)
    if yolo_model is not None:
        return "yolo", yolo_model, str(_CACHED_YOLO_SEG_NAME or _resolve_default_yolo_seg_name() or "YOLO")
    return "radial_fallback", None, "Soft Radial Fallback"


def _build_seg_tier_payload(telemetry_path=None) -> dict:
    info = detect_available_segmenter_tier(telemetry_path=telemetry_path)
    tiers = info["tiers"]
    return {
        "status": "success",
        "active_tier": info["active_tier"],
        "active_model": info["active_model"],
        "active_path": info["active_path"],
        "has_sam3": bool(tiers["sam3"]["available"]),
        "has_sam2": bool(tiers["sam2"]["available"]),
        "has_yolo": bool(tiers["yolo"]["available"]),
        "override_used": bool(info["override_used"]),
        "override_tier": info["override_tier"],
        "tiers": tiers,
    }


def set_segmenter_tier_override(tier=None, clear: bool = False, telemetry_path=None) -> dict:
    """
    Persists or clears the Hold My Beer segmenter tier override ('hold_my_beer', 'segmenter')
    via ssg_weight_resolver and releases cached segmenters so tier changes take effect immediately.
    """
    req_tier = "" if clear else str(tier or "").strip().lower()
    if req_tier in ("", "auto", "none", "clear", "default"):
        clear_weight_override("hold_my_beer", "segmenter", telemetry_path=telemetry_path)
        clear_cached_segmenters()
        return _build_seg_tier_payload(telemetry_path=telemetry_path)

    if req_tier in ("sam2.1", "sam2_1"):
        req_tier = "sam2"

    if req_tier not in ("sam3", "sam2", "yolo"):
        return {
            "status": "error",
            "error": f"Unsupported segmentation tier '{req_tier}'. Expected 'sam3', 'sam2', 'yolo', or 'auto'.",
        }

    info = detect_available_segmenter_tier(telemetry_path=telemetry_path)
    tier_meta = info["tiers"].get(req_tier)
    if not tier_meta or not tier_meta.get("available") or not tier_meta.get("model"):
        return {
            "status": "error",
            "error": f"Tier '{req_tier}' is unavailable (missing checkpoint or runtime).",
        }

    saved = save_weight_override("hold_my_beer", "segmenter", tier_meta["model"], telemetry_path=telemetry_path)
    if not saved:
        return {
            "status": "error",
            "error": f"Failed to persist override for tier '{req_tier}'.",
        }
    clear_cached_segmenters()
    return _build_seg_tier_payload(telemetry_path=telemetry_path)


def register_segmentation_routes() -> bool:
    global _SEG_ROUTES_REGISTERED
    if _SEG_ROUTES_REGISTERED:
        return True
    try:
        import server
        from aiohttp import web
        _routes = server.PromptServer.instance.app.router

        async def handle_yolo_seg_models_list(request):
            found = []
            for d in get_yolo_seg_search_dirs():
                try:
                    for f in os.listdir(d):
                        fl = f.lower()
                        if (
                            (fl.endswith((".pt", ".onnx", ".engine")) and ("seg" in fl or "sam" in fl))
                            or (fl.endswith(".safetensors") and "sam" in fl)
                        ):
                            if f not in found:
                                found.append(f)
                except Exception:
                    pass
            sam_ranked = [os.path.basename(p) for p in rank_sam_checkpoints(candidates=found, extensions=(".safetensors", ".pt", ".onnx", ".engine"))]
            yolo_ranked = [os.path.basename(p) for p in rank_yolo_weights(candidates=found, task="seg", extensions=(".pt", ".onnx", ".engine"))]
            ordered = []
            for item in [*sam_ranked, *yolo_ranked, *sorted(found)]:
                if item not in ordered:
                    ordered.append(item)
            return web.json_response({"status": "success", "models": ordered})

        async def handle_seg_tier_info(request):
            return web.json_response(_build_seg_tier_payload())

        async def handle_seg_tier_select(request):
            try:
                payload = await request.json()
            except Exception:
                payload = {}
            if not isinstance(payload, dict):
                payload = {}
            req_tier = payload.get("tier")
            clear_flag = bool(payload.get("clear", False))
            result = set_segmenter_tier_override(tier=req_tier, clear=clear_flag)
            status_code = 200 if result.get("status") == "success" else 400
            return web.json_response(result, status=status_code)

        _routes.add_get("/ssg/models/yolo_seg", handle_yolo_seg_models_list)
        _routes.add_get("/ssg/models/seg_tier", handle_seg_tier_info)
        _routes.add_post("/ssg/models/seg_tier", handle_seg_tier_select)
        _SEG_ROUTES_REGISTERED = True
        return True
    except Exception:
        return False


def _refine_silhouette_mask(binary_mask_bool, dilation=22, feather=12):
    """Contour hole-filling, ~20-24px outward morphological dilation, and Gaussian feathering."""
    mask_u8 = (binary_mask_bool.astype(np.uint8) * 255)
    try:
        contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            filled = np.zeros_like(mask_u8)
            cv2.drawContours(filled, contours, -1, 255, thickness=cv2.FILLED)
            mask_u8 = filled
    except Exception:
        pass

    dil = max(0, int(dilation or 0))
    if dil > 0:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dil * 2 + 1, dil * 2 + 1))
        mask_u8 = cv2.dilate(mask_u8, kernel)

    fth = max(0, int(feather or 0))
    if fth > 0:
        ksize = fth * 2 + 1
        mask_f = cv2.GaussianBlur(mask_u8.astype(np.float32), (ksize, ksize), 0)
    else:
        mask_f = mask_u8.astype(np.float32)

    return torch.from_numpy(mask_f / 255.0).clamp(0.0, 1.0)

def _segment_with_sam_pins(
    sam_model,
    img_bgr,
    pin_targets,
    h,
    w,
    dilation=22,
    feather=12,
    min_canvas_area_ratio=0.025,
    return_raw_core=False,
):
    """Point-prompted SAM 3 / SAM 2.1 silhouette extraction from (cx, cy) chest pins."""
    raw_masks = {}
    canvas_area = float(max(1, h * w))
    is_interactive_predictor = callable(getattr(sam_model, "set_image", None))

    if is_interactive_predictor:
        img_rgb = np.ascontiguousarray(img_bgr[:, :, ::-1])
        sam_model.set_image(img_rgb)

    try:
        for t in pin_targets:
            bid, px, py = t["id"], t["px"], t["py"]
            pts = [[float(px), float(py)]]
            lbls = [1]
            for other in pin_targets:
                if other["id"] != bid:
                    pts.append([float(other["px"]), float(other["py"])])
                    lbls.append(0)
            try:
                if is_interactive_predictor:
                    pts_arr = np.asarray(pts, dtype=np.float32)
                    lbls_arr = np.asarray(lbls, dtype=np.int32)
                    with torch.inference_mode():
                        masks_np, scores_np, _ = sam_model.predict(
                            point_coords=pts_arr,
                            point_labels=lbls_arr,
                            multimask_output=True,
                        )
                    if masks_np is None or len(masks_np) == 0:
                        continue
                    best_idx = int(np.argmax(scores_np)) if (scores_np is not None and len(scores_np) > 0) else 0
                    best = np.asarray(masks_np[best_idx])
                    if best.ndim > 2:
                        best = best[0]
                else:
                    res = sam_model.predict(img_bgr, points=[pts], labels=[lbls], verbose=False)
                    if not res or len(res[0]) == 0 or res[0].masks is None:
                        continue
                    m_data = res[0].masks.data.cpu().numpy()
                    if m_data.shape[0] == 0:
                        continue
                    best = m_data[0]
                if best.shape[0] != h or best.shape[1] != w:
                    best = cv2.resize(best.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
                bm = (best > 0.5)
                area_norm = float(bm.sum()) / canvas_area
                if area_norm < min_canvas_area_ratio or area_norm > 0.90:
                    continue
                raw_masks[bid] = bm
            except Exception as sam_pin_err:
                print(
                    f"{AW_BLUE}[SSG Silhouette Warning]{AW_RESET} SAM pin predict failed for "
                    f"Box [{bid}] ({px},{py}): {sam_pin_err}"
                )
                continue
    finally:
        if is_interactive_predictor and callable(getattr(sam_model, "reset_predictor", None)):
            try:
                sam_model.reset_predictor()
            except Exception:
                pass

    merged_ids = set()
    bids = list(raw_masks.keys())
    for i in range(len(bids)):
        for j in range(i + 1, len(bids)):
            m1, m2 = raw_masks[bids[i]], raw_masks[bids[j]]
            inter = float(np.logical_and(m1, m2).sum())
            union = float(np.logical_or(m1, m2).sum())
            if union > 0 and (inter / union) > 0.72:
                merged_ids.add(bids[i])
                merged_ids.add(bids[j])

    clean_core = {
        bid: bm for bid, bm in raw_masks.items() if bid not in merged_ids
    }
    if return_raw_core:
        return clean_core
    return {
        bid: _refine_silhouette_mask(bm, dilation=dilation, feather=feather)
        for bid, bm in clean_core.items()
    }


def _finalize_segmented_masks_v8(
    raw_core_bool_by_box: dict,
    target_boxes: list,
    base_dilation: int = 22,
    base_feather: int = 12,
    slot_style_map: dict = None,
    cast_count: int = None,
    top_margin_px: int = 10,
):
    """
    Applies V8 precision refinement to raw segmented person masks:
      1. Adaptive overlap dilation clamping (>15% overlap clamps ~40px -> 8-12px;
         2D/Anime slots clamp strictly to 8-10px; 3-/4-cast layouts tighten ceiling).
      2. Sky / upper-bounds trim (head crown + 8-12px margin).
      3. Depth-ordered (FG -> MG -> BG) front-layer core silhouette subtraction.
    """
    core_tensors = {
        bid: torch.from_numpy(bm.astype(np.float32)).clamp(0.0, 1.0)
        for bid, bm in (raw_core_bool_by_box or {}).items()
    }
    if not core_tensors:
        return {}, {}, {"per_box_dilation": {}, "clamped_box_ids": [], "anime_tight_box_ids": []}

    eff_cast = int(cast_count) if cast_count is not None else max(len(target_boxes or []), len(core_tensors))
    per_box_dil, dil_meta = compute_adaptive_dit_dilation(
        core_tensors,
        base_dilation=base_dilation,
        clamped_dilation=10,
        overlap_threshold=0.15,
        slot_style_map=slot_style_map,
        cast_count=eff_cast,
    )
    style_map = slot_style_map if isinstance(slot_style_map, dict) else {}

    refined_masks = {}
    for bid, bm in raw_core_bool_by_box.items():
        box_dil = int(per_box_dil.get(bid, base_dilation))
        is_2d_slot = normalize_slot_style(style_map.get(bid, style_map.get(str(bid)))) == SLOT_STYLE_2D_ANIME
        if is_2d_slot:
            box_fth = min(max(4, int(base_feather or 12)), 5)
        elif eff_cast >= 3 or bid in dil_meta.get("clamped_box_ids", []):
            box_fth = min(max(4, int(base_feather or 12)), 8)
        else:
            box_fth = max(4, int(base_feather or 12))

        m_ref = _refine_silhouette_mask(bm, dilation=box_dil, feather=box_fth)
        m_trimmed = trim_mask_upper_bounds(
            m_ref, core_tensors[bid], top_margin_px=top_margin_px, feather_top_px=4, latent_scale=1.0
        )
        refined_masks[bid] = m_trimmed

    if len(refined_masks) > 1:
        refined_masks = apply_depth_ordered_silhouette_subtraction(
            refined_masks, core_tensors, target_boxes or [], cast_count=eff_cast, same_plane_core_protect=True
        )

    dil_meta["per_box_dilation"] = per_box_dil
    return refined_masks, core_tensors, dil_meta


def _ensure_3ch_image(img):
    """Normalizes image tensor/array to contiguous 3-channel (H, W, 3), dropping alpha if RGBA/BGRA."""
    if img is None:
        return img
    arr = img.detach().cpu().numpy() if torch.is_tensor(img) else np.asarray(img)
    while arr.ndim > 3:
        arr = arr[0]
    if arr.ndim == 2:
        arr = np.repeat(arr[:, :, None], 3, axis=2)
    elif arr.ndim == 3:
        if arr.shape[0] in (1, 3, 4) and arr.shape[-1] not in (1, 3, 4):
            arr = np.transpose(arr, (1, 2, 0))
        if arr.shape[-1] == 1:
            arr = np.repeat(arr, 3, axis=2)
        elif arr.shape[-1] > 3:
            arr = arr[:, :, :3]
    return np.ascontiguousarray(arr)


def _match_yolo_masks_to_pins(
    yolo_model,
    img_bgr,
    pin_targets,
    h,
    w,
    min_canvas_area_ratio=0.025,
    existing_masks_by_box=None,
    max_existing_iou=0.65,
):
    """Runs YOLO-seg and assigns non-overlapping person masks to target chest pins."""
    raw_core_bool = {}
    img_bgr_3ch = _ensure_3ch_image(img_bgr)
    results = yolo_model.predict(img_bgr_3ch, classes=[0], conf=0.25, verbose=False)
    if not results or len(results[0]) == 0 or results[0].masks is None:
        return raw_core_bool, 0, 0

    detected_masks = results[0].masks.data.cpu().numpy()
    canvas_px_area = float(max(1, h * w))
    existing_list = [
        em for em in (existing_masks_by_box or {}).values() if em is not None
    ]
    detections = []
    for idx in range(len(detected_masks)):
        rm = detected_masks[idx]
        if rm.shape[0] != h or rm.shape[1] != w:
            rm = cv2.resize(rm.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
        bm = (rm > 0.5)
        area_norm = float(bm.sum()) / canvas_px_area
        if area_norm < min_canvas_area_ratio:
            continue
        # Skip YOLO masks that duplicate an already-accepted SAM mask
        if existing_list:
            overlaps_existing = False
            for em in existing_list:
                inter = float(np.logical_and(bm, em).sum())
                union = float(np.logical_or(bm, em).sum())
                if union > 0 and (inter / union) > max_existing_iou:
                    overlaps_existing = True
                    break
            if overlaps_existing:
                continue
        ys, xs = np.nonzero(bm)
        if len(xs) == 0:
            continue
        mcx = float(xs.mean()) / float(w)
        mcy = float(ys.mean()) / float(h)
        hits = [t["id"] for t in pin_targets if bm[t["py"], t["px"]]]
        detections.append({"idx": idx, "bm": bm, "mcx": mcx, "mcy": mcy, "area": area_norm, "hits": hits})

    if not detections:
        return raw_core_bool, 0, 0

    merged_det_indices = set()
    if len(pin_targets) >= 2 and len(detections) < len(pin_targets):
        for d in detections:
            if len(d["hits"]) >= 2:
                merged_det_indices.add(d["idx"])

    candidates = []
    for t in pin_targets:
        for d in detections:
            if d["idx"] in merged_det_indices:
                continue
            in_mask = t["id"] in d["hits"]
            dist = math.hypot(t["cx"] - d["mcx"], t["cy"] - d["mcy"])
            if not in_mask and dist > 0.45:
                continue
            candidates.append((0 if in_mask else 1, dist, t["id"], d))

    candidates.sort(key=lambda x: (x[0], x[1]))
    assigned_pins = set()
    assigned_dets = set()
    for _prio, _dist, bid, det in candidates:
        if bid in assigned_pins or det["idx"] in assigned_dets:
            continue
        assigned_pins.add(bid)
        assigned_dets.add(det["idx"])
        raw_core_bool[bid] = det["bm"]
        if len(assigned_pins) == len(pin_targets):
            break
    return raw_core_bool, len(detections), len(merged_det_indices)


def segment_character_silhouettes(
    img_np_h_w_c,
    target_boxes,
    dilation=22,
    feather=12,
    yolo_model_name=None,
    min_area_ratio=0.18,
    min_canvas_area_ratio=0.025,
    min_ioba=0.10,
    min_ioda=0.15,
    min_mask_ratio=0.06,
    slot_style_map=None,
    cast_count=None,
    return_details=False,
):
    """
    Three-tier chest-pin-matched silhouette segmentation (SAM 3 -> SAM 2.1 -> YOLOv11x-seg)
    with V8 adaptive overlap dilation clamping, upper-bounds sky trim, and depth-ordered
    front-layer core silhouette subtraction.
    """
    img_np_h_w_c = _ensure_3ch_image(img_np_h_w_c)

    h, w = img_np_h_w_c.shape[0], img_np_h_w_c.shape[1]
    masks_by_box = {}
    core_by_box = {}
    seg_meta = {
        "seg_ran": False, "tier": "radial_fallback",
        "per_box_dilation": {}, "clamped_box_ids": [], "anime_tight_box_ids": [],
    }
    if not target_boxes:
        return (masks_by_box, core_by_box, seg_meta) if return_details else masks_by_box

    tier, model, model_label = load_runtime_segmenter(preferred_yolo=yolo_model_name)
    if model is None or tier == "radial_fallback":
        return (masks_by_box, core_by_box, seg_meta) if return_details else masks_by_box

    seg_meta["seg_ran"] = True
    seg_meta["tier"] = tier
    seg_meta["model_label"] = model_label
    img_bgr = np.ascontiguousarray((img_np_h_w_c * 255.0).clip(0, 255).astype(np.uint8)[:, :, ::-1])
    pin_targets = []
    for b_data in target_boxes:
        bid = int(b_data.get("id", 0))
        cx, cy = migrate_box_to_anchor_xy(b_data)
        px = max(0, min(w - 1, int(round(cx * w))))
        py = max(0, min(h - 1, int(round(cy * h))))
        pin_targets.append({"id": bid, "cx": cx, "cy": cy, "px": px, "py": py})

    try:
        raw_core_bool = {}
        if tier in ("sam3", "sam2"):
            raw_core_bool = _segment_with_sam_pins(
                model, img_bgr, pin_targets, h, w,
                dilation=dilation, feather=feather,
                min_canvas_area_ratio=min_canvas_area_ratio,
                return_raw_core=True,
            )
            sam_matched_count = len(raw_core_bool)
            yolo_fallback_box_ids = []
            missed_targets = [t for t in pin_targets if t["id"] not in raw_core_bool]
            if missed_targets:
                yolo_fb_model = load_selected_yolo_seg(yolo_model_name)
                if yolo_fb_model is not None:
                    try:
                        fb_raw, fb_dets, _fb_merged = _match_yolo_masks_to_pins(
                            yolo_fb_model,
                            img_bgr,
                            missed_targets,
                            h,
                            w,
                            min_canvas_area_ratio=min_canvas_area_ratio,
                            existing_masks_by_box=raw_core_bool,
                        )
                        for fbid, fbm in fb_raw.items():
                            if fbid not in raw_core_bool:
                                raw_core_bool[fbid] = fbm
                                yolo_fallback_box_ids.append(fbid)
                        if yolo_fallback_box_ids:
                            print(
                                f"{AW_BLUE}[SSG Silhouette Engine]{AW_RESET} YOLO fallback recovered "
                                f"{len(yolo_fallback_box_ids)} box(es) missed by {tier.upper()}: "
                                f"{sorted(yolo_fallback_box_ids)} (yolo_dets={fb_dets})."
                            )
                    except Exception as fb_err:
                        print(
                            f"{AW_BLUE}[SSG Silhouette Warning]{AW_RESET} YOLO fallback after "
                            f"{tier.upper()} miss failed: {fb_err}"
                        )
            masks_by_box, core_by_box, dil_meta = _finalize_segmented_masks_v8(
                raw_core_bool, target_boxes, base_dilation=dilation, base_feather=feather,
                slot_style_map=slot_style_map, cast_count=cast_count,
            )
            seg_meta.update(dil_meta)
            seg_meta["sam_matched_count"] = sam_matched_count
            seg_meta["yolo_fallback_box_ids"] = sorted(yolo_fallback_box_ids)
            print(
                f"{AW_BLUE}[SSG Silhouette Engine]{AW_RESET} {tier.upper()} ({model_label}) matched "
                f"{sam_matched_count}/{len(pin_targets)} chest-pin silhouette(s) "
                f"(+yolo_fallback={sorted(yolo_fallback_box_ids)}, total={len(masks_by_box)}/{len(pin_targets)}, "
                f"dilations={dil_meta.get('per_box_dilation')}, clamped={dil_meta.get('clamped_box_ids')})."
            )
            return (masks_by_box, core_by_box, seg_meta) if return_details else masks_by_box

        raw_core_bool, det_count, merged_count = _match_yolo_masks_to_pins(
            model, img_bgr, pin_targets, h, w, min_canvas_area_ratio=min_canvas_area_ratio,
        )
        if not raw_core_bool and det_count == 0:
            print(f"{AW_BLUE}[SSG Silhouette Engine]{AW_RESET} YOLO found 0 person masks on Pass 0.")
            return (masks_by_box, core_by_box, seg_meta) if return_details else masks_by_box

        masks_by_box, core_by_box, dil_meta = _finalize_segmented_masks_v8(
            raw_core_bool, target_boxes, base_dilation=dilation, base_feather=feather,
            slot_style_map=slot_style_map, cast_count=cast_count,
        )
        seg_meta.update(dil_meta)
        print(
            f"{AW_BLUE}[SSG Silhouette Engine]{AW_RESET} YOLO ({model_label}) chest-pin matched "
            f"{len(masks_by_box)}/{len(pin_targets)} silhouette(s) (detections={det_count}, "
            f"merged_deferred={merged_count}, dilations={dil_meta.get('per_box_dilation')}, "
            f"clamped={dil_meta.get('clamped_box_ids')})."
        )
    except Exception as e:
        print(f"{AW_BLUE}[SSG Silhouette Warning]{AW_RESET} Silhouette segmentation fault: {e}")

    return (masks_by_box, core_by_box, seg_meta) if return_details else masks_by_box


_LOW_FLOOR_POSE_RE = re.compile(
    r"\b(?:"
    r"hands[\s-]+and[\s-]+knees"
    r"|all[\s-]+fours"
    r"|kneeling"
    r"|crouching"
    r"|squatting"
    r"|lying"
    r"|laying"
    r"|prone"
    r"|reclining"
    r"|crawling"
    r"|straddling"
    r"|sitting\s+on\s+(?:the\s+)?floor"
    r"|on\s+(?:the\s+)?bed"
    r"|on\s+(?:the\s+)?ground"
    r"|on\s+(?:the\s+)?floor"
    r")\b",
    re.IGNORECASE,
)


def _check_pose_silhouette_compatibility(box_prompt: str, sil_tensor, pose_hint: str = "") -> tuple[bool, dict]:
    """
    Checks whether a Pass 0 YOLO silhouette mask is geometrically compatible with
    the target regional prompt's posture. When the target prompt requests a low,
    floor, kneeling, crouching, or lying pose, releases tall upright standing
    Pass 0 silhouettes (mask_h / mask_w >= 1.55 and vertical span >= 0.55) so the
    regional sampler can reshape the pose cleanly without being trapped inside a
    standing outline.
    """
    combined_prompt = f"{box_prompt or ''} {pose_hint or ''}".strip()
    if not combined_prompt or sil_tensor is None or not torch.is_tensor(sil_tensor):
        return True, {}

    match = _LOW_FLOOR_POSE_RE.search(combined_prompt)
    if not match:
        return True, {}

    mask_2d = sil_tensor.detach().float()
    while mask_2d.dim() > 2:
        mask_2d = mask_2d[0]
    if mask_2d.dim() != 2 or mask_2d.shape[0] <= 0 or mask_2d.shape[1] <= 0:
        return True, {}

    canvas_h = float(mask_2d.shape[0])
    canvas_w = float(mask_2d.shape[1])
    nz = torch.nonzero(mask_2d > 0.35, as_tuple=False)
    if nz.numel() == 0:
        nz = torch.nonzero(mask_2d > 0.05, as_tuple=False)
    if nz.numel() == 0:
        return True, {}

    min_y = int(nz[:, 0].min().item())
    max_y = int(nz[:, 0].max().item())
    min_x = int(nz[:, 1].min().item())
    max_x = int(nz[:, 1].max().item())

    mask_h = float(max(1, max_y - min_y + 1))
    mask_w = float(max(1, max_x - min_x + 1))
    hw_ratio = mask_h / mask_w
    wh_ratio = mask_w / mask_h
    v_span = mask_h / max(1.0, canvas_h)

    metrics = {
        "matched_pose": match.group(0),
        "mask_w": mask_w,
        "mask_h": mask_h,
        "wh_ratio": wh_ratio,
        "hw_ratio": hw_ratio,
        "v_span": v_span,
        "canvas_h": canvas_h,
        "canvas_w": canvas_w,
    }
    if hw_ratio >= 1.55 and v_span >= 0.55:
        return False, metrics
    return True, metrics






