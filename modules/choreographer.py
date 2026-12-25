# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer.py
# Status: Zero-Pin Wireless Video ControlNet Preprocessor (Thin Facade over modules/choreographer_engines/)
# ==========================================================================

import gc
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
import wave
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

try:
    from .choreographer_engines import (
        ALL_CONTROL_PASSES,
        DEFAULT_PASS_CONFIG,
        DETECTOR_ENDPOINTS,
        PIXEL_BUDGET_RES_SCALES,
        PIXEL_BUDGET_TIERS,
        PREVIEW_VIDEO_PASSES,
        PromptServer,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        VIDEO_ARCHITECTURE_ORDER,
        VIDEO_FILE_EXTS,
        YOLO,
        _CHOREOGRAPHER_ROUTES_REGISTERED,
        _COCO17_TO_OPENPOSE18,
        _CUR_DIR,
        _DWPOSE_TS_SHAPE_ERR_RE,
        _FALLBACK_VIDEO_GRID_SPECS,
        _HAND_EDGES,
        _LIVE_EXTRACTION_STATE,
        _LIVE_STATE_LOCK,
        _OPENPOSE_COLORS,
        _OPENPOSE_LIMBS,
        _SUITE_ROOT,
        _WORKING_CV2_FOURCC,
        _cache_has_required_passes,
        _coco17_to_openpose18,
        _dir_size_bytes,
        _draw_openpose_skeleton,
        _dwpose_infer_box,
        _ffmpeg_concat_mp4s,
        _find_ffmpeg_exe,
        _flush_vram,
        _get_custom_nodes_root,
        _get_input_video_roots,
        _get_live_state,
        _get_models_root,
        _is_unsafe_path_token,
        _iter_resampled_video_frames,
        _list_input_videos,
        _make_ort_session,
        _matrix_get_video_grid_spec,
        _matrix_snap_video_frame_count,
        _normalize_pixel_budget_tier,
        _parse_extraction_options,
        _process_single_chunk_passes,
        _resolve_preview_mp4_path,
        _resolve_source_preview_path,
        _run_dwpose_ts_batch,
        _run_pass2_chunk_stream,
        _scan_files_in_dirs,
        _set_live_state,
        _stitch_clip_full_files,
        _stream_download_file,
        _track_face_boxes,
        _write_clip_metadata,
        _yolox_detect_persons,
        av,
        compute_clip_hash,
        compute_target_dimensions,
        compute_vram_budget,
        cv2,
        delete_cached_clip,
        discover_detector_weights,
        ensure_detector_weight,
        extract_and_cache_clip,
        extract_canny_frames,
        extract_depth_frames,
        extract_face_mask_frames,
        extract_face_video_frames,
        extract_lineart_frames,
        extract_person_mask_frames,
        extract_pose_frames,
        extract_source_audio_pcm,
        folder_paths,
        get_default_cache_root,
        get_model_family_spec,
        get_user_ssg_dir,
        get_video_grid_spec,
        get_weight_override,
        list_cached_clips,
        list_video_architectures,
        load_cached_chunk_outputs,
        load_mp4_as_tensor,
        load_wav_as_comfy_audio,
        mm,
        ort,
        parse_bus_lane,
        rank_yolo_weights,
        register_choreographer_routes,
        resolve_active_architecture,
        resolve_best_yolo,
        resolve_cache_root,
        resolve_source_video_path,
        scan_video_temporal_curves,
        single_pass_rescale_frame,
        snap_video_frame_count,
        solve_smart_chunks,
        torchaudio,
        update_bus_lane,
        web,
        write_chunk_wav,
        write_mp4_from_frames,
    )
except ImportError:
    from choreographer_engines import (
        ALL_CONTROL_PASSES,
        DEFAULT_PASS_CONFIG,
        DETECTOR_ENDPOINTS,
        PIXEL_BUDGET_RES_SCALES,
        PIXEL_BUDGET_TIERS,
        PREVIEW_VIDEO_PASSES,
        PromptServer,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        VIDEO_ARCHITECTURE_ORDER,
        VIDEO_FILE_EXTS,
        YOLO,
        _CHOREOGRAPHER_ROUTES_REGISTERED,
        _COCO17_TO_OPENPOSE18,
        _CUR_DIR,
        _DWPOSE_TS_SHAPE_ERR_RE,
        _FALLBACK_VIDEO_GRID_SPECS,
        _HAND_EDGES,
        _LIVE_EXTRACTION_STATE,
        _LIVE_STATE_LOCK,
        _OPENPOSE_COLORS,
        _OPENPOSE_LIMBS,
        _SUITE_ROOT,
        _WORKING_CV2_FOURCC,
        _cache_has_required_passes,
        _coco17_to_openpose18,
        _dir_size_bytes,
        _draw_openpose_skeleton,
        _dwpose_infer_box,
        _ffmpeg_concat_mp4s,
        _find_ffmpeg_exe,
        _flush_vram,
        _get_custom_nodes_root,
        _get_input_video_roots,
        _get_live_state,
        _get_models_root,
        _is_unsafe_path_token,
        _iter_resampled_video_frames,
        _list_input_videos,
        _make_ort_session,
        _matrix_get_video_grid_spec,
        _matrix_snap_video_frame_count,
        _normalize_pixel_budget_tier,
        _parse_extraction_options,
        _process_single_chunk_passes,
        _resolve_preview_mp4_path,
        _resolve_source_preview_path,
        _run_dwpose_ts_batch,
        _run_pass2_chunk_stream,
        _scan_files_in_dirs,
        _set_live_state,
        _stitch_clip_full_files,
        _stream_download_file,
        _track_face_boxes,
        _write_clip_metadata,
        _yolox_detect_persons,
        av,
        compute_clip_hash,
        compute_target_dimensions,
        compute_vram_budget,
        cv2,
        delete_cached_clip,
        discover_detector_weights,
        ensure_detector_weight,
        extract_and_cache_clip,
        extract_canny_frames,
        extract_depth_frames,
        extract_face_mask_frames,
        extract_face_video_frames,
        extract_lineart_frames,
        extract_person_mask_frames,
        extract_pose_frames,
        extract_source_audio_pcm,
        folder_paths,
        get_default_cache_root,
        get_model_family_spec,
        get_user_ssg_dir,
        get_video_grid_spec,
        get_weight_override,
        list_cached_clips,
        list_video_architectures,
        load_cached_chunk_outputs,
        load_mp4_as_tensor,
        load_wav_as_comfy_audio,
        mm,
        ort,
        parse_bus_lane,
        rank_yolo_weights,
        register_choreographer_routes,
        resolve_active_architecture,
        resolve_best_yolo,
        resolve_cache_root,
        resolve_source_video_path,
        scan_video_temporal_curves,
        single_pass_rescale_frame,
        snap_video_frame_count,
        solve_smart_chunks,
        torchaudio,
        update_bus_lane,
        web,
        write_chunk_wav,
        write_mp4_from_frames,
    )


# ==============================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==============================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_choreographer",
    "display_name": "Choreographer",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "allow_unwired_outputs": True,
    "inputs": [],
    "outputs": [
        {"name": "source_video", "type": "IMAGE", "fallback": None},
        {"name": "pose_video", "type": "IMAGE", "fallback": None},
        {"name": "canny_video", "type": "IMAGE", "fallback": None},
        {"name": "lineart_video", "type": "IMAGE", "fallback": None},
        {"name": "depth_video", "type": "IMAGE", "fallback": None},
        {"name": "face_video", "type": "IMAGE", "fallback": None},
        {"name": "face_mask", "type": "MASK", "fallback": None},
        {"name": "person_mask", "type": "MASK", "fallback": None},
        {"name": "audio", "type": "AUDIO", "fallback": None},
    ],
}



# ==============================================================================
# 8. MAIN CHOREOGRAPHER NODE (ZERO-PIN WIRELESS FACTORY MODULE)
# ==============================================================================

def _publish_choreographer_telemetry(
    lane: int,
    unique_id: Any,
    active: bool,
    is_bypassed: bool,
    arch_key: str,
    arch_source: str,
    grid_spec: Dict[str, Any],
    enabled_passes: Dict[str, bool],
    auto_advance: bool,
    clip_hash: str = "",
    meta: Optional[Dict[str, Any]] = None,
    active_chunk: int = 1,
    cache_hit: bool = False,
    status_msg: str = "NOMINAL",
) -> None:
    m = meta or {}
    chunks_list = m.get("chunks") or []
    update_bus_lane(lane, "choreographer", {
        "node_id": str(unique_id or ""),
        "active": bool(active),
        "bypass": bool(is_bypassed),
        "architecture": arch_key,
        "architecture_source": arch_source,
        "clip_hash": clip_hash,
        "source_name": str(m.get("source_name") or ""),
        "width": int(m.get("width", 0)),
        "height": int(m.get("height", 0)),
        "target_fps": float(m.get("target_fps", grid_spec.get("native_fps", 16))),
        "chunk_index": int(active_chunk),
        "chunk_count": len(chunks_list),
        "auto_advance": bool(auto_advance),
        "cache_hit": bool(cache_hit),
        "enabled_passes": dict(enabled_passes),
        "status": status_msg,
    })


class SSGChoreographer:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "bypass": ("BOOLEAN", {"default": False}),
                "source_video": ("STRING", {"default": ""}),
                "chunk_index": ("INT", {"default": 1, "min": 1, "max": 9999, "step": 1}),
                "auto_advance": ("BOOLEAN", {"default": True}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    @classmethod
    def IS_CHANGED(
        cls,
        target_socket="None",
        bypass=False,
        source_video="",
        chunk_index=1,
        auto_advance=True,
        deck_config="{}",
        unique_id=None,
        **kwargs,
    ):
        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
            if isinstance(cfg, dict) and cfg.get("force_reextract", False):
                return float(time.time())
        except Exception:
            pass
        return f"{target_socket}|{bypass}|{source_video}|{chunk_index}|{auto_advance}|{deck_config}"

    RETURN_TYPES = ("IMAGE", "IMAGE", "IMAGE", "IMAGE", "IMAGE", "IMAGE", "MASK", "MASK", "AUDIO")
    RETURN_NAMES = (
        "source_video", "pose_video", "canny_video", "lineart_video",
        "depth_video", "face_video", "face_mask", "person_mask", "audio",
    )
    OUTPUT_NODE = True
    FUNCTION = "execute_choreographer"
    CATEGORY = "SSG Network Logic/Modules"

    def execute_choreographer(
        self,
        target_socket="None",
        bypass=False,
        source_video="",
        chunk_index=1,
        auto_advance=True,
        deck_config="{}",
        unique_id=None,
        **kwargs,
    ):
        cfg: Dict[str, Any] = {}
        try:
            parsed = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
            if isinstance(parsed, dict):
                cfg = parsed
        except Exception:
            cfg = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)
        is_bypassed = str(bypass).strip().lower() in ("true", "1")
        arch_key, arch_source, grid_spec = resolve_active_architecture(target_socket, cfg)
        cache_root = resolve_cache_root(cfg.get("custom_cache_dir"))
        opt = _parse_extraction_options(arch_key, grid_spec, cfg)
        empty_out = (None, None, None, None, None, None, None, None, None)

        if is_bypassed:
            _publish_choreographer_telemetry(
                lane, unique_id, False, True, arch_key, arch_source,
                grid_spec, opt["enabled_passes"], auto_advance, status_msg="BYPASS",
            )
            return {"ui": {"ssg_choreo": [{"bypassed": True}]}, "result": empty_out}

        raw_source = str(source_video or cfg.get("active_clip_hash") or cfg.get("source_video") or "").strip()
        abs_video, cached_hash = resolve_source_video_path(raw_source, cache_root)

        clip_hash = ""
        clip_dir = ""
        meta: Dict[str, Any] = {}
        cache_hit = False

        if cached_hash is not None:
            clip_hash = cached_hash
            clip_dir = os.path.join(cache_root, clip_hash)
            meta_path = os.path.join(clip_dir, "metadata.json")
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)

            need_extract = opt["force_reextract"] or not _cache_has_required_passes(
                clip_dir, meta, opt["enabled_passes"], opt["audio_sync"]
            )
            if need_extract:
                orig_src = str(meta.get("source_path") or "").strip()
                if orig_src and os.path.isfile(orig_src):
                    clip_hash, clip_dir, meta, cache_hit = extract_and_cache_clip(
                        orig_src, cache_root, arch_key, grid_spec, cfg
                    )
                else:
                    cache_hit = True
            else:
                cache_hit = True
                _set_live_state(
                    state="cached", clip_hash=clip_hash,
                    source_name=str(meta.get("source_name") or clip_hash),
                    current_chunk=int(chunk_index or 1), total_chunks=len(meta.get("chunks") or []),
                    current_pass="", progress_pct=100.0, message="CACHED PLAYBACK",
                )
        elif abs_video is not None:
            clip_hash, clip_dir, meta, cache_hit = extract_and_cache_clip(
                abs_video, cache_root, arch_key, grid_spec, cfg
            )
        else:
            _publish_choreographer_telemetry(
                lane, unique_id, False, False, arch_key, arch_source,
                grid_spec, opt["enabled_passes"], auto_advance, status_msg="NO SOURCE SELECTED",
            )
            return {"ui": {"ssg_choreo": [{"no_source": True}]}, "result": empty_out}

        total_chunks = max(1, len(meta.get("chunks") or []))
        active_chunk = max(1, min(total_chunks, int(chunk_index or 1)))

        outputs = load_cached_chunk_outputs(
            clip_dir=clip_dir,
            chunk_index=active_chunk,
            enabled_passes=opt["enabled_passes"],
            audio_sync=opt["audio_sync"],
        )
        _publish_choreographer_telemetry(
            lane, unique_id, True, False, arch_key, arch_source,
            grid_spec, opt["enabled_passes"], auto_advance,
            clip_hash=clip_hash, meta=meta, active_chunk=active_chunk,
            cache_hit=cache_hit, status_msg="CACHED PLAYBACK" if cache_hit else "EXTRACTED",
        )
        _flush_vram()
        return {
            "ui": {
                "ssg_choreo": [{
                    "clip_hash": clip_hash,
                    "chunk_index": active_chunk,
                    "chunk_count": total_chunks,
                    "auto_advance": bool(auto_advance),
                    "cache_hit": bool(cache_hit),
                }]
            },
            "result": outputs,
        }


NODE_CLASS_MAPPINGS = {
    "SSGChoreographer": SSGChoreographer,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGChoreographer": "SSG Choreographer",
}


try:
    register_choreographer_routes()
except Exception as _route_err:
    print(f"[SSG Choreographer Warning] Could not register HTTP routes: {_route_err}")
