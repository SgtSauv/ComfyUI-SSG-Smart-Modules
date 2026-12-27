# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/state_and_grid.py
# Status: Shared Dependency Bindings, Live Telemetry State, Video Grid Specs, VRAM Budget & Pure-Math Geometry.
# ==========================================================================

import gc
import math
import os
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

try:
    import av
except ImportError:
    av = None

try:
    import torchaudio
except ImportError:
    torchaudio = None

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import onnxruntime as ort
except ImportError:
    ort = None

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    import comfy.model_management as mm
except ImportError:
    mm = None

try:
    from ssg_weight_resolver import (
        get_weight_override,
        rank_yolo_weights,
        resolve_best_yolo,
    )
except ImportError:
    try:
        from ...data.core.ssg_weight_resolver import (
            get_weight_override,
            rank_yolo_weights,
            resolve_best_yolo,
        )
    except ImportError:
        from data.core.ssg_weight_resolver import (
            get_weight_override,
            rank_yolo_weights,
            resolve_best_yolo,
        )

try:
    from server import PromptServer
    from aiohttp import web
except ImportError:
    PromptServer = None
    web = None

try:
    from ssg_prompt_core import (
        SSG_BACKEND_BUS,
        get_user_ssg_dir,
        parse_bus_lane,
        update_bus_lane,
    )
except ImportError:
    try:
        from ...data.core.ssg_prompt_core import (
            SSG_BACKEND_BUS,
            get_user_ssg_dir,
            parse_bus_lane,
            update_bus_lane,
        )
    except ImportError:
        from data.core.ssg_prompt_core import (
            SSG_BACKEND_BUS,
            get_user_ssg_dir,
            parse_bus_lane,
            update_bus_lane,
        )

try:
    from ssg_model_matrix import (
        SSG_MODEL_MATRIX,
        get_model_family_spec,
        get_video_grid_spec as _matrix_get_video_grid_spec,
        snap_video_frame_count as _matrix_snap_video_frame_count,
    )
except ImportError:
    try:
        from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
    except ImportError:
        try:
            from ...data.core.ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
        except ImportError:
            from data.core.ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
    _matrix_get_video_grid_spec = None
    _matrix_snap_video_frame_count = None


# ==============================================================================
# 1. PATH PROVISIONING, CONSTANTS & LIVE TELEMETRY STATE
# ==============================================================================

_CUR_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SUITE_ROOT = os.path.dirname(_CUR_DIR)


def get_default_cache_root() -> str:
    return os.path.join(get_user_ssg_dir(), "choreographer_cache")

VIDEO_FILE_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".gif")
ALL_CONTROL_PASSES = ("pose", "depth", "canny", "lineart", "face_mask", "face_video", "person_mask")
PREVIEW_VIDEO_PASSES = ("source", "pose", "depth", "canny", "lineart", "face_video")
DEFAULT_PASS_CONFIG = {
    "pose": True,
    "depth": True,
    "canny": True,
    "lineart": False,
    "face_mask": False,
    "face_video": False,
    "person_mask": False,
}

PIXEL_BUDGET_TIERS = {
    "480p": 832 * 480,      # 399,360 px (e.g. 832x480 / 640x640)
    "720p": 1280 * 720,     # 921,600 px (e.g. 1280x720 / 1280x704 / 960x960)
    "1080p": 1920 * 1080,   # 2,073,600 px (e.g. 1920x1080 / snapped to model grid)
}

PIXEL_BUDGET_RES_SCALES = {
    "480p": 1.00,
    "720p": 0.68,
    "1080p": 0.42,
}


def _normalize_pixel_budget_tier(tier: Any) -> str:
    clean = str(tier or "480p").strip().lower()
    if clean in PIXEL_BUDGET_TIERS:
        return clean
    return "480p"

_LIVE_STATE_LOCK = threading.RLock()
_LIVE_EXTRACTION_STATE: Dict[str, Any] = {
    "state": "idle",
    "clip_hash": "",
    "source_name": "",
    "current_chunk": 0,
    "total_chunks": 0,
    "current_pass": "",
    "progress_pct": 0.0,
    "message": "NOMINAL",
    "live_preview_path": "",
    "live_preview_pass": "",
    "live_preview_chunk": 0,
    "missing_weights": [],
    "updated_at": 0.0,
}


def _set_live_state(**kwargs) -> None:
    with _LIVE_STATE_LOCK:
        _LIVE_EXTRACTION_STATE.update(kwargs)
        _LIVE_EXTRACTION_STATE["updated_at"] = time.time()


def _get_live_state() -> Dict[str, Any]:
    with _LIVE_STATE_LOCK:
        return dict(_LIVE_EXTRACTION_STATE)


def _flush_vram() -> None:
    if mm is not None and hasattr(mm, "soft_empty_cache"):
        try:
            mm.soft_empty_cache()
        except Exception:
            pass
    elif torch.cuda.is_available():
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
    gc.collect()


# ==============================================================================
# 3. VIDEO GRID TELEMETRY, VRAM BUDGET & PURE-MATH GEOMETRY
# ==============================================================================

# Tuple schema: (native_fps, frame_step, frame_offset, spatial_mod, has_audio_vae, rec_16gb)
_FALLBACK_VIDEO_GRID_SPECS: Dict[str, Tuple[int, int, int, int, bool, int]] = {
    "wan_21_t2v": (16, 4, 1, 16, False, 97),
    "wan_21_i2v": (16, 4, 1, 16, False, 97),
    "wan_22": (16, 4, 1, 16, False, 97),
    "wan_22_ti2v_5b": (16, 4, 1, 16, False, 121),
    "hunyuan_video": (24, 4, 1, 16, False, 85),
    "hunyuan_video_15": (24, 4, 1, 16, False, 97),
    "ltx_video_1": (24, 8, 1, 32, False, 97),
    "ltx_video_2": (24, 8, 1, 32, False, 97),
    "ltx_video_23": (25, 8, 1, 32, True, 97),
    "ltx_video_25": (25, 8, 1, 32, True, 97),
    "cogvideox": (8, 4, 1, 16, False, 49),
    "mochi": (24, 6, 1, 16, False, 85),
    "minimax_h3": (24, 4, 1, 16, True, 81),
    "kandinsky_5": (24, 4, 1, 16, False, 97),
    "kandinsky_6": (24, 4, 1, 16, True, 81),
    "cosmos_7b": (24, 8, 1, 16, False, 81),
    "cosmos_14b": (24, 8, 1, 16, False, 65),
    "animatediff_sd15": (12, 1, 0, 8, False, 64),
    "animatediff_sdxl": (8, 1, 0, 8, False, 32),
}

VIDEO_ARCHITECTURE_ORDER = list(_FALLBACK_VIDEO_GRID_SPECS.keys())


def snap_video_frame_count(raw_frames: int, step: int = 4, offset: int = 1) -> int:
    if _matrix_snap_video_frame_count is not None:
        return int(_matrix_snap_video_frame_count(raw_frames, step, offset))
    raw_i = max(1, int(raw_frames))
    step_i = max(1, int(step))
    off_i = max(0, int(offset))
    if step_i <= 1:
        return raw_i
    return max(off_i + step_i, ((raw_i - off_i) // step_i) * step_i + off_i)


def get_video_grid_spec(family_key: str) -> Dict[str, Any]:
    clean_key = str(family_key or "").strip().lower() or "wan_22"
    if _matrix_get_video_grid_spec is not None:
        spec_dict = dict(_matrix_get_video_grid_spec(clean_key))
        spec_dict.setdefault("family_key", clean_key)
        if "display_name" not in spec_dict:
            spec_obj = SSG_MODEL_MATRIX.get(clean_key)
            spec_dict["display_name"] = spec_obj.display_name if spec_obj else clean_key
        return spec_dict

    row = _FALLBACK_VIDEO_GRID_SPECS.get(clean_key)
    spec_obj = SSG_MODEL_MATRIX.get(clean_key)
    if row is not None:
        fps, step, off, smod, has_aud, rec16 = row
        return {
            "family_key": clean_key,
            "display_name": spec_obj.display_name if spec_obj else clean_key,
            "is_video": True,
            "native_fps": fps,
            "frame_modulo_step": step,
            "frame_modulo_offset": off,
            "spatial_grid_modulo": smod,
            "has_audio_vae": has_aud,
            "recommended_max_frames_16gb": rec16,
            "native_resolutions": list(spec_obj.native_resolutions) if spec_obj else ["832x480", "480x832"],
            "controlnet_spec": spec_obj.controlnet_spec if spec_obj else None,
        }

    return {
        "family_key": clean_key,
        "display_name": spec_obj.display_name if spec_obj else clean_key,
        "is_video": False,
        "native_fps": 16,
        "frame_modulo_step": 4,
        "frame_modulo_offset": 1,
        "spatial_grid_modulo": 16,
        "has_audio_vae": False,
        "recommended_max_frames_16gb": 97,
        "native_resolutions": list(spec_obj.native_resolutions) if spec_obj else ["832x480"],
        "controlnet_spec": spec_obj.controlnet_spec if spec_obj else None,
    }


def list_video_architectures() -> List[Dict[str, Any]]:
    items = []
    for key in VIDEO_ARCHITECTURE_ORDER:
        g = get_video_grid_spec(key)
        items.append({
            "family_key": key,
            "display_name": g.get("display_name", key),
            "native_fps": int(g.get("native_fps", 16)),
            "frame_modulo_step": int(g.get("frame_modulo_step", 4)),
            "frame_modulo_offset": int(g.get("frame_modulo_offset", 1)),
            "spatial_grid_modulo": int(g.get("spatial_grid_modulo", 16)),
            "has_audio_vae": bool(g.get("has_audio_vae", False)),
            "recommended_max_frames_16gb": int(g.get("recommended_max_frames_16gb", 97)),
        })
    return items


def resolve_active_architecture(
    target_socket: str,
    cfg: Dict[str, Any],
) -> Tuple[str, str, Dict[str, Any]]:
    lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)
    is_standalone = (
        not target_socket
        or str(target_socket).strip() in ("", "None", "Unbound", "No Sockets Available")
        or lane == 0
    )

    bus_lane_dict = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
    bus_family = str((bus_lane_dict.get("model") or {}).get("family_key") or "").strip().lower()
    manual_arch = str(
        cfg.get("architecture")
        or cfg.get("manual_architecture")
        or cfg.get("standalone_family")
        or ""
    ).strip().lower()
    force_manual = bool(cfg.get("force_manual_architecture", False))

    if not is_standalone and not force_manual and bus_family:
        bus_grid = get_video_grid_spec(bus_family)
        if bus_grid.get("is_video", False):
            return bus_family, f"bus_lane_{lane}", bus_grid

    if manual_arch and manual_arch not in ("auto", "none", "default"):
        man_grid = get_video_grid_spec(manual_arch)
        if man_grid.get("is_video", False):
            return manual_arch, "manual", man_grid

    if bus_family:
        bus_grid = get_video_grid_spec(bus_family)
        if bus_grid.get("is_video", False):
            return bus_family, f"bus_lane_{lane}", bus_grid

    return "wan_22", "default", get_video_grid_spec("wan_22")


def compute_vram_budget(
    arch_key: str = "wan_22",
    pixel_budget_tier: str = "480p",
) -> Dict[str, Any]:
    """
    Queries CUDA device VRAM and computes Green/Yellow/Red chunk-frame thresholds
    with ~20-25% headroom below the hard GPU ceiling, snapped to model modulo.
    """
    grid = get_video_grid_spec(arch_key)
    step = int(grid.get("frame_modulo_step", 4))
    offset = int(grid.get("frame_modulo_offset", 1))
    base_16gb_safe = int(grid.get("recommended_max_frames_16gb", 97))
    tier_clean = _normalize_pixel_budget_tier(pixel_budget_tier)

    cuda_available = False
    gpu_name = "CPU / No CUDA Device"
    vram_total_gb = 8.0
    vram_free_gb = 8.0

    try:
        if torch.cuda.is_available():
            cuda_available = True
            idx = torch.cuda.current_device()
            props = torch.cuda.get_device_properties(idx)
            gpu_name = str(getattr(props, "name", "CUDA GPU"))
            vram_total_gb = float(props.total_memory) / (1024.0 ** 3)
            try:
                free_b, _ = torch.cuda.mem_get_info(idx)
                vram_free_gb = float(free_b) / (1024.0 ** 3)
            except Exception:
                vram_free_gb = vram_total_gb * 0.85
    except Exception:
        pass

    if vram_total_gb >= 22.0:
        vram_tier, tier_scale = "24GB+", 1.65
    elif vram_total_gb >= 14.5:
        vram_tier, tier_scale = "16GB", 1.00
    elif vram_total_gb >= 10.5:
        vram_tier, tier_scale = "12GB", 0.72
    else:
        vram_tier, tier_scale = "8GB", 0.48

    res_scale = PIXEL_BUDGET_RES_SCALES.get(tier_clean, 1.00)

    raw_safe = max(offset + step, int(round(base_16gb_safe * tier_scale * res_scale)))
    raw_ceiling = max(raw_safe + step, int(round(raw_safe / 0.78)))
    raw_yellow = max(raw_safe, int(round(raw_ceiling * 0.90)))

    recommended_safe = snap_video_frame_count(raw_safe, step, offset)
    yellow_max = max(recommended_safe, snap_video_frame_count(raw_yellow, step, offset))
    hard_ceiling = max(yellow_max, snap_video_frame_count(raw_ceiling, step, offset))

    return {
        "status": "success",
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "vram_total_gb": round(vram_total_gb, 2),
        "vram_free_gb": round(vram_free_gb, 2),
        "vram_tier": vram_tier,
        "architecture": grid.get("family_key", arch_key),
        "display_name": grid.get("display_name", arch_key),
        "pixel_budget_tier": tier_clean,
        "native_fps": int(grid.get("native_fps", 16)),
        "frame_modulo_step": step,
        "frame_modulo_offset": offset,
        "spatial_grid_modulo": int(grid.get("spatial_grid_modulo", 16)),
        "hard_ceiling_frames": int(hard_ceiling),
        "recommended_max_frames": int(recommended_safe),
        "thresholds": {
            "green_max": int(recommended_safe),
            "yellow_max": int(yellow_max),
            "red_above": int(yellow_max),
        },
    }


def compute_target_dimensions(
    src_w: int,
    src_h: int,
    spatial_grid_modulo: int = 16,
    pixel_budget_tier: str = "480p",
    rescale_mode: str = "crop",
) -> Tuple[int, int]:
    """
    Pure-math target (target_w, target_h) computation within the active VRAM
    pixel budget, snapped cleanly to spatial_grid_modulo (mod 32 for LTX, mod 16 for Wan).
    """
    sw = max(16, int(src_w))
    sh = max(16, int(src_h))
    mod = max(8, int(spatial_grid_modulo or 16))
    mode = str(rescale_mode or "crop").strip().lower()
    tier = _normalize_pixel_budget_tier(pixel_budget_tier)
    budget = PIXEL_BUDGET_TIERS[tier]

    if mode == "off":
        tw = max(mod * 2, int(round(sw / float(mod))) * mod)
        th = max(mod * 2, int(round(sh / float(mod))) * mod)
        return tw, th

    aspect = sw / float(sh)
    if sw * sh <= budget:
        ideal_w, ideal_h = float(sw), float(sh)
    else:
        ideal_w = math.sqrt(budget * aspect)
        ideal_h = math.sqrt(budget / aspect)

    tw = max(mod * 2, int(round(ideal_w / float(mod))) * mod)
    th = max(mod * 2, int(round(ideal_h / float(mod))) * mod)

    max_budget = budget if tier == "1080p" else int(budget * 1.05)
    while tw * th > max_budget and (tw > mod * 2 or th > mod * 2):
        if tw >= th and tw > mod * 2:
            tw -= mod
        elif th > mod * 2:
            th -= mod
        else:
            break

    return int(tw), int(th)


def single_pass_rescale_frame(
    frame_rgb: np.ndarray,
    target_w: int,
    target_h: int,
    rescale_mode: str = "crop",
) -> np.ndarray:
    """
    Single-pass aspect-preserving resize + center-crop (or pad/letterbox).
    Guarantees at most ONE resampling operation per frame (zero multi-pass blur).
    """
    sh, sw = frame_rgb.shape[:2]
    if sw == target_w and sh == target_h:
        return frame_rgb

    mode = str(rescale_mode or "crop").strip().lower()

    def _resize_once(img: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
        ih, iw = img.shape[:2]
        if iw == out_w and ih == out_h:
            return img
        if cv2 is not None:
            interp = cv2.INTER_AREA if (out_w < iw or out_h < ih) else cv2.INTER_LANCZOS4
            return cv2.resize(img, (out_w, out_h), interpolation=interp)
        t = torch.from_numpy(img).permute(2, 0, 1).unsqueeze(0).float()
        t_res = torch.nn.functional.interpolate(
            t, size=(out_h, out_w), mode="bilinear", align_corners=False, antialias=True
        )
        return t_res.squeeze(0).permute(1, 2, 0).clamp(0, 255).byte().numpy()

    if mode in ("pad", "letterbox"):
        scale = min(target_w / float(sw), target_h / float(sh))
        fit_w = max(1, min(target_w, int(round(sw * scale))))
        fit_h = max(1, min(target_h, int(round(sh * scale))))
        resized = _resize_once(frame_rgb, fit_w, fit_h)
        canvas = np.zeros((target_h, target_w, 3), dtype=np.uint8)
        ox = (target_w - fit_w) // 2
        oy = (target_h - fit_h) // 2
        canvas[oy:oy + fit_h, ox:ox + fit_w] = resized
        return canvas

    scale = max(target_w / float(sw), target_h / float(sh))
    crop_w = max(1, min(sw, int(round(target_w / scale))))
    crop_h = max(1, min(sh, int(round(target_h / scale))))
    cx = max(0, (sw - crop_w) // 2)
    cy = max(0, (sh - crop_h) // 2)
    cropped = frame_rgb[cy:cy + crop_h, cx:cx + crop_w]
    return _resize_once(cropped, target_w, target_h)


def _get_input_video_roots() -> List[str]:
    roots: List[str] = []
    if folder_paths is not None and hasattr(folder_paths, "get_input_directory"):
        try:
            in_dir = folder_paths.get_input_directory()
            if in_dir:
                roots.append(os.path.join(in_dir, "ssg_choreographer"))
                roots.append(in_dir)
        except Exception:
            pass
    default_in = os.path.abspath(os.path.join(_SUITE_ROOT, "..", "..", "input"))
    for p in (os.path.join(default_in, "ssg_choreographer"), default_in):
        if p not in roots:
            roots.append(p)
    return roots


def _is_path_within_root(root_dir: str, candidate_path: str) -> bool:
    if not root_dir or not candidate_path:
        return False
    if "\x00" in root_dir or "\x00" in candidate_path:
        return False
    try:
        norm_root = os.path.normcase(os.path.realpath(root_dir))
        norm_cand = os.path.normcase(os.path.realpath(candidate_path))
        return os.path.commonpath([norm_root, norm_cand]) == norm_root
    except (ValueError, OSError):
        return False


def _is_path_within_any_root(candidate_path: str, roots: List[str]) -> bool:
    return any(_is_path_within_root(root, candidate_path) for root in roots if root)


def _dedupe_roots(candidates: List[str]) -> List[str]:
    roots: List[str] = []
    seen = set()
    for path in candidates:
        if not path:
            continue
        real = os.path.realpath(path)
        key = os.path.normcase(real)
        if key not in seen:
            seen.add(key)
            roots.append(real)
    return roots


def _get_allowed_cache_roots() -> List[str]:
    """
    Returns allowed ComfyUI roots for Choreographer cache directories:
    ComfyUI user/, output/, and temp/.
    """
    candidates: List[str] = []
    try:
        ssg_user = get_user_ssg_dir()
        if ssg_user:
            candidates.append(ssg_user)
            parent_user = os.path.dirname(os.path.abspath(ssg_user))
            if parent_user:
                candidates.append(parent_user)
    except Exception:
        pass
    if folder_paths is not None:
        for fn_name in ("get_user_directory", "get_output_directory", "get_temp_directory"):
            fn = getattr(folder_paths, fn_name, None)
            if callable(fn):
                try:
                    d = fn()
                    if d:
                        candidates.append(d)
                except Exception:
                    pass
    comfy_base = os.path.abspath(os.path.join(_SUITE_ROOT, "..", ".."))
    for sub in ("user", "output", "temp"):
        candidates.append(os.path.join(comfy_base, sub))
    return _dedupe_roots(candidates)


def _get_allowed_video_roots(cache_root: Optional[str] = None) -> List[str]:
    """
    Returns allowed roots for Choreographer source video lookups and preview serving:
    ComfyUI input/ roots, ComfyUI output/, and the active/default jailed cache root.
    """
    candidates: List[str] = list(_get_input_video_roots())
    if folder_paths is not None and hasattr(folder_paths, "get_output_directory"):
        try:
            out_dir = folder_paths.get_output_directory()
            if out_dir:
                candidates.append(out_dir)
        except Exception:
            pass
    default_out = os.path.abspath(os.path.join(_SUITE_ROOT, "..", "..", "output"))
    candidates.append(default_out)
    if cache_root:
        candidates.append(cache_root)
    try:
        candidates.append(get_default_cache_root())
    except Exception:
        pass
    return _dedupe_roots(candidates)
