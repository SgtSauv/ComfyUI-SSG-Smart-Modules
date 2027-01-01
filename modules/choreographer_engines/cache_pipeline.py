# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/cache_pipeline.py
# Status: Git-Safe Disk Cache Library & 4-Step Choreographer Extraction Orchestrator.
# ==========================================================================

import hashlib
import json
import os
import re
import shutil
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

from .detectors import discover_detector_weights
from .media_io import (
    _iter_resampled_video_frames,
    _stitch_clip_full_files,
    extract_source_audio_pcm,
    load_mp4_as_tensor,
    load_wav_as_comfy_audio,
    scan_video_temporal_curves,
    solve_smart_chunks,
    write_chunk_wav,
    write_mp4_from_frames,
)
from .preprocessors import (
    _track_face_boxes,
    extract_canny_frames,
    extract_depth_frames,
    extract_face_mask_frames,
    extract_face_video_frames,
    extract_lineart_frames,
    extract_person_mask_frames,
    extract_pose_frames,
)
from .state_and_grid import (
    ALL_CONTROL_PASSES,
    DEFAULT_PASS_CONFIG,
    PREVIEW_VIDEO_PASSES,
    _flush_vram,
    _get_allowed_cache_roots,
    _get_allowed_video_roots,
    _get_input_video_roots,
    _is_path_within_any_root,
    _is_path_within_root,
    _normalize_pixel_budget_tier,
    _set_live_state,
    compute_target_dimensions,
    compute_vram_budget,
    get_default_cache_root,
    single_pass_rescale_frame,
    snap_video_frame_count,
)


# ==============================================================================
# 1. GIT-SAFE DISK CACHE LIBRARY & 4-STEP PIPELINE ORCHESTRATOR
# ==============================================================================

def _has_unsafe_path_segments(raw: str) -> bool:
    if not raw or "\x00" in raw:
        return True
    return any(part == ".." for part in re.split(r"[\\/]+", raw))


def resolve_cache_root(custom_cache_dir: Optional[str] = None) -> str:
    """
    Permanently jails Choreographer's cache root to
    ComfyUI/user/ssg_suite/choreographer_cache/. Any external or traversal
    `custom_cache_dir` override is ignored with a warning.
    """
    default_root = os.path.realpath(get_default_cache_root())
    raw = str(custom_cache_dir or "").strip()
    if raw:
        if _has_unsafe_path_segments(raw):
            print(f"[SSG Choreographer Warning] Rejected unsafe custom cache dir '{raw}', using jailed default root.")
        else:
            expanded = os.path.realpath(os.path.abspath(os.path.expanduser(raw)))
            allowed_roots = _get_allowed_cache_roots()
            if not (
                _is_path_within_any_root(expanded, allowed_roots)
                and os.path.normcase(expanded) == os.path.normcase(default_root)
            ):
                print(
                    f"[SSG Choreographer Warning] Ignored custom cache dir '{raw}' outside "
                    "jailed user/ssg_suite/choreographer_cache/ root."
                )
    os.makedirs(default_root, exist_ok=True)
    return default_root


def resolve_source_video_path(source_video: str, cache_root: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Resolves `source_video` safely within allowed ComfyUI input/output/cache roots either as:
      - an existing cached clip_hash folder inside `cache_root` -> (None, clip_hash)
      - a jailed local video file path inside input/, output/, or cache_root -> (abs_path, None)
    """
    raw = str(source_video or "").strip().strip('"').strip("'")
    if not raw or raw.lower() in ("none", "select clip", ""):
        return None, None
    if _has_unsafe_path_segments(raw):
        return None, None

    real_cache_root = os.path.realpath(cache_root) if cache_root else os.path.realpath(get_default_cache_root())
    safe_clip = os.path.basename(raw)
    if safe_clip == raw and ".." not in raw and "/" not in raw and "\\" not in raw and "\x00" not in raw:
        cand_dir = os.path.realpath(os.path.join(real_cache_root, safe_clip))
        if (
            _is_path_within_root(real_cache_root, cand_dir)
            and os.path.normcase(cand_dir) != os.path.normcase(real_cache_root)
            and os.path.isfile(os.path.join(cand_dir, "metadata.json"))
        ):
            return None, safe_clip

    allowed_roots = _get_allowed_video_roots(real_cache_root)

    if os.path.isabs(raw):
        cand_real = os.path.realpath(os.path.expanduser(raw))
        if _is_path_within_any_root(cand_real, allowed_roots) and os.path.isfile(cand_real):
            return cand_real, None
        return None, None

    for root in allowed_roots:
        cand_real = os.path.realpath(os.path.join(root, raw))
        if _is_path_within_root(root, cand_real) and os.path.isfile(cand_real):
            return cand_real, None

    return None, None


def compute_clip_hash(video_path: str, settings_signature: Dict[str, Any]) -> str:
    """Produces a human-readable deterministic clip hash: <clean_stem>_<sha256_12>."""
    stem = os.path.splitext(os.path.basename(video_path))[0]
    clean_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_")[:32] or "clip"

    h = hashlib.sha256()
    try:
        st = os.stat(video_path)
        h.update(str(st.st_size).encode("utf-8"))
        with open(video_path, "rb") as f:
            h.update(f.read(65536))
            if st.st_size > 65536:
                f.seek(max(0, st.st_size - 65536))
                h.update(f.read(65536))
    except Exception:
        h.update(os.path.abspath(video_path).encode("utf-8"))

    sig_json = json.dumps(settings_signature, sort_keys=True, separators=(",", ":"))
    h.update(sig_json.encode("utf-8"))
    return f"{clean_stem}_{h.hexdigest()[:12]}"


def _dir_size_bytes(path: str) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except Exception:
                pass
    return total


def list_cached_clips(custom_cache_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    cache_root = resolve_cache_root(custom_cache_dir)
    clips: List[Dict[str, Any]] = []
    if not os.path.isdir(cache_root):
        return clips

    for entry in sorted(os.listdir(cache_root)):
        clip_dir = os.path.join(cache_root, entry)
        meta_path = os.path.join(clip_dir, "metadata.json")
        if not os.path.isdir(clip_dir) or not os.path.isfile(meta_path):
            continue
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            if not isinstance(meta, dict):
                continue
            chunks = meta.get("chunks") or []
            avail_passes = set()
            has_audio = False
            for ch in chunks:
                c_idx = int(ch.get("index", 1))
                for p_name in ALL_CONTROL_PASSES:
                    if os.path.isfile(os.path.join(clip_dir, f"chunk_{c_idx:02d}_{p_name}.mp4")):
                        avail_passes.add(p_name)
                if os.path.isfile(os.path.join(clip_dir, f"chunk_{c_idx:02d}_audio.wav")):
                    has_audio = True

            size_b = _dir_size_bytes(clip_dir)
            tw, th = int(meta.get("width", 0)), int(meta.get("height", 0))
            clips.append({
                "clip_hash": entry,
                "name": str(meta.get("source_name") or entry),
                "architecture": str(meta.get("architecture") or "wan_22"),
                "architecture_name": str(meta.get("architecture_name") or meta.get("architecture") or "Wan 2.2"),
                "width": tw,
                "height": th,
                "resolution": f"{tw}x{th}" if (tw and th) else "unknown",
                "fps": float(meta.get("target_fps", 16.0)),
                "source_fps": float(meta.get("source_fps", 30.0)),
                "duration_sec": float(meta.get("duration_sec", 0.0)),
                "total_frames": int(meta.get("total_frames", 0)),
                "chunk_count": len(chunks),
                "chunks": chunks,
                "available_passes": [p for p in ALL_CONTROL_PASSES if p in avail_passes],
                "has_audio": has_audio,
                "has_source_video": (
                    os.path.isfile(os.path.join(clip_dir, "full_source.mp4"))
                    or any(os.path.isfile(os.path.join(clip_dir, f"chunk_{int(ch.get('index', 1)):02d}_source.mp4")) for ch in chunks)
                ),
                "size_bytes": size_b,
                "size_mb": round(size_b / (1024.0 * 1024.0), 2),
                "created_at": float(meta.get("created_at", 0.0)),
                "updated_at": float(meta.get("updated_at", meta.get("created_at", 0.0))),
            })
        except Exception as e:
            print(f"[SSG Choreographer Warning] Skipping malformed cache '{entry}': {e}")

    clips.sort(key=lambda c: c.get("updated_at", 0.0), reverse=True)
    return clips


def delete_cached_clip(clip_hash: str, custom_cache_dir: Optional[str] = None) -> Tuple[bool, str]:
    root_real = os.path.realpath(get_default_cache_root())
    raw_custom = str(custom_cache_dir or "").strip()
    if raw_custom:
        if _has_unsafe_path_segments(raw_custom):
            return False, "External cache_dir overrides are not allowed"
        expanded_custom = os.path.realpath(os.path.abspath(os.path.expanduser(raw_custom)))
        if os.path.normcase(expanded_custom) != os.path.normcase(root_real):
            return False, "External cache_dir overrides are not allowed"

    clean_id = str(clip_hash or "").strip()
    if (
        not clean_id
        or clean_id in (".", "..")
        or "\x00" in clean_id
        or "/" in clean_id
        or "\\" in clean_id
        or ".." in clean_id
    ):
        return False, "Invalid clip_hash"

    raw_target = os.path.join(root_real, clean_id)
    if os.path.islink(raw_target):
        return False, "Refused to delete symlink cache entry"

    target_real = os.path.realpath(raw_target)
    if (
        not _is_path_within_root(root_real, target_real)
        or os.path.normcase(target_real) == os.path.normcase(root_real)
    ):
        return False, "Unsafe cache path"
    if not os.path.isdir(target_real):
        return False, f"Clip '{clean_id}' not found"

    meta_path = os.path.join(target_real, "metadata.json")
    if os.path.islink(meta_path) or not os.path.isfile(meta_path):
        return False, "Target directory is not a valid Choreographer clip cache"

    shutil.rmtree(target_real)
    return True, clean_id


def load_cached_chunk_outputs(
    clip_dir: str,
    chunk_index: int,
    enabled_passes: Dict[str, bool],
    audio_sync: bool = True,
) -> Tuple[
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[torch.Tensor],
    Optional[Dict[str, Any]],
]:
    """
    Dual-Mode Cache Hit Loader: loads active chunk's cached .mp4 tensors and
    .wav audio directly from disk with ZERO detector inference.
    Returns (source_video, pose_video, canny_video, lineart_video, depth_video,
             face_video, face_mask, person_mask, audio).
    """
    idx = max(1, int(chunk_index))
    source_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_source.mp4"))
    pose_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_pose.mp4")) if enabled_passes.get("pose", True) else None
    canny_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_canny.mp4")) if enabled_passes.get("canny", True) else None
    lineart_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_lineart.mp4")) if enabled_passes.get("lineart", False) else None
    depth_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_depth.mp4")) if enabled_passes.get("depth", True) else None
    face_vid_t = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_face_video.mp4")) if enabled_passes.get("face_video", False) else None
    face_m = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_face_mask.mp4"), as_mask=True) if enabled_passes.get("face_mask", False) else None
    person_m = load_mp4_as_tensor(os.path.join(clip_dir, f"chunk_{idx:02d}_person_mask.mp4"), as_mask=True) if enabled_passes.get("person_mask", False) else None
    audio_d = load_wav_as_comfy_audio(os.path.join(clip_dir, f"chunk_{idx:02d}_audio.wav"))
    return source_t, pose_t, canny_t, lineart_t, depth_t, face_vid_t, face_m, person_m, audio_d


def _cache_has_required_passes(
    clip_dir: str,
    meta: Dict[str, Any],
    enabled_passes: Dict[str, bool],
    audio_sync: bool = True,
) -> bool:
    chunks = meta.get("chunks") or []
    if not chunks:
        return False
    for ch in chunks:
        c_idx = int(ch.get("index", 1))
        for p_name, is_on in enabled_passes.items():
            if is_on and not os.path.isfile(os.path.join(clip_dir, f"chunk_{c_idx:02d}_{p_name}.mp4")):
                return False
        if meta.get("source_has_audio", False):
            if not os.path.isfile(os.path.join(clip_dir, f"chunk_{c_idx:02d}_audio.wav")):
                return False
    return True


def _process_single_chunk_passes(
    clip_dir: str,
    chunk_info: Dict[str, Any],
    chunk_frames: List[np.ndarray],
    target_fps: float,
    enabled_passes: Dict[str, bool],
    weights: Dict[str, Any],
    force_reextract: bool,
    auto_fetch: bool,
    canny_low: int,
    canny_high: int,
    lineart_invert: bool,
    total_chunks: int,
    clip_hash: str,
    source_name: str,
) -> List[str]:
    c_idx = int(chunk_info["index"])
    saved_passes: List[str] = []
    pose_face_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None

    # Repeat final frame if final chunk needed modulo padding
    pad_n = int(chunk_info.get("padded_frames", 0))
    if pad_n > 0 and chunk_frames:
        chunk_frames = list(chunk_frames) + [chunk_frames[-1]] * pad_n

    def _need(p_name: str) -> bool:
        if not enabled_passes.get(p_name, False):
            return False
        path = os.path.join(clip_dir, f"chunk_{c_idx:02d}_{p_name}.mp4")
        if not force_reextract and os.path.isfile(path):
            saved_passes.append(p_name)
            return False
        return True

    def _write_pass(p_name: str, frames_out: List[np.ndarray]) -> None:
        out_path = os.path.join(clip_dir, f"chunk_{c_idx:02d}_{p_name}.mp4")
        write_mp4_from_frames(frames_out, target_fps, out_path)
        saved_passes.append(p_name)
        if p_name in PREVIEW_VIDEO_PASSES:
            _set_live_state(
                live_preview_path=out_path,
                live_preview_pass=p_name,
                live_preview_chunk=c_idx,
            )

    if _need("pose"):
        _set_live_state(current_pass="pose", message=f"EXTRACTING C{c_idx}/{total_chunks} • POSE")
        pose_frames, pose_face_boxes = extract_pose_frames(chunk_frames, weights, auto_fetch=auto_fetch)
        _write_pass("pose", pose_frames)
        del pose_frames
        _flush_vram()

    if _need("depth"):
        _set_live_state(current_pass="depth", message=f"EXTRACTING C{c_idx}/{total_chunks} • DEPTH")
        depth_frames = extract_depth_frames(chunk_frames, weights, auto_fetch=auto_fetch)
        _write_pass("depth", depth_frames)
        del depth_frames
        _flush_vram()

    if _need("canny"):
        _set_live_state(current_pass="canny", message=f"EXTRACTING C{c_idx}/{total_chunks} • CANNY")
        canny_frames = extract_canny_frames(chunk_frames, low_threshold=canny_low, high_threshold=canny_high)
        _write_pass("canny", canny_frames)
        del canny_frames

    if _need("lineart"):
        _set_live_state(current_pass="lineart", message=f"EXTRACTING C{c_idx}/{total_chunks} • LINEART")
        line_frames = extract_lineart_frames(chunk_frames, weights, invert_white_on_black=lineart_invert)
        _write_pass("lineart", line_frames)
        del line_frames
        _flush_vram()

    if _need("face_mask"):
        need_fm = True
    else:
        need_fm = False
    need_fv = _need("face_video")
    tracked_face_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None
    if need_fm or need_fv:
        tracked_face_boxes = _track_face_boxes(
            chunk_frames, weights, pose_face_boxes=pose_face_boxes, auto_fetch=auto_fetch
        )

    if need_fm:
        _set_live_state(current_pass="face_mask", message=f"EXTRACTING C{c_idx}/{total_chunks} • FACE MASK")
        fm_frames = extract_face_mask_frames(
            chunk_frames, weights, pose_face_boxes=pose_face_boxes,
            auto_fetch=auto_fetch, tracked_boxes=tracked_face_boxes,
        )
        _write_pass("face_mask", fm_frames)
        del fm_frames
        _flush_vram()

    if need_fv:
        _set_live_state(current_pass="face_video", message=f"EXTRACTING C{c_idx}/{total_chunks} • FACE 512")
        fv_frames = extract_face_video_frames(
            chunk_frames, weights, pose_face_boxes=pose_face_boxes,
            auto_fetch=auto_fetch, tracked_boxes=tracked_face_boxes, out_size=512,
        )
        _write_pass("face_video", fv_frames)
        del fv_frames
        _flush_vram()

    if _need("person_mask"):
        _set_live_state(current_pass="person_mask", message=f"EXTRACTING C{c_idx}/{total_chunks} • PERSON MASK")
        pm_frames = extract_person_mask_frames(chunk_frames, weights)
        _write_pass("person_mask", pm_frames)
        del pm_frames
        _flush_vram()

    return saved_passes


def _parse_extraction_options(
    arch_key: str,
    grid_spec: Dict[str, Any],
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    target_fps = float(cfg.get("target_fps") or grid_spec.get("native_fps", 16))
    step = int(grid_spec.get("frame_modulo_step", 4))
    offset = int(grid_spec.get("frame_modulo_offset", 1))
    spatial_mod = int(grid_spec.get("spatial_grid_modulo", 16))
    pixel_tier = _normalize_pixel_budget_tier(cfg.get("pixel_budget_tier", "480p"))

    raw_max_frames = cfg.get("max_frames")
    if raw_max_frames is None or int(raw_max_frames) <= 0:
        raw_max_frames = compute_vram_budget(arch_key, pixel_tier)["recommended_max_frames"]
    max_frames = snap_video_frame_count(int(raw_max_frames), step, offset)

    passes_cfg = cfg.get("passes") if isinstance(cfg.get("passes"), dict) else {}
    enabled_passes = {
        p: bool(passes_cfg.get(p, cfg.get(f"enable_{p}", DEFAULT_PASS_CONFIG[p])))
        for p in ALL_CONTROL_PASSES
    }
    return {
        "architecture": arch_key,
        "target_fps": target_fps,
        "step": step,
        "offset": offset,
        "spatial_mod": spatial_mod,
        "pixel_tier": pixel_tier,
        "rescale_mode": str(cfg.get("rescale_mode", "crop")).strip().lower(),
        "split_mode": str(cfg.get("split_mode", "smart")).strip().lower(),
        "audio_sync": True,
        "stitch_full_files": bool(cfg.get("stitch_full_files", True)),
        "force_reextract": bool(cfg.get("force_reextract", False)),
        "auto_fetch": bool(cfg.get("auto_fetch_weights", False)),
        "canny_low": int(cfg.get("canny_low", 80)),
        "canny_high": int(cfg.get("canny_high", 180)),
        "lineart_invert": bool(cfg.get("lineart_invert", True)),
        "max_frames": max_frames,
        "enabled_passes": enabled_passes,
    }


def _write_clip_metadata(meta_path: str, payload: Dict[str, Any]) -> None:
    tmp_meta = f"{meta_path}.tmp"
    with open(tmp_meta, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp_meta, meta_path)


def _run_pass2_chunk_stream(
    video_path: str,
    clip_dir: str,
    clip_hash: str,
    source_name: str,
    chunks: List[Dict[str, Any]],
    target_w: int,
    target_h: int,
    opt: Dict[str, Any],
    weights: Dict[str, Any],
    pcm_audio: Optional[np.ndarray],
    audio_sr: int,
) -> List[str]:
    total_chunks = len(chunks)
    source_has_audio = pcm_audio is not None and audio_sr > 0
    source_chunks: List[str] = []
    chunk_ptr = 0
    buf_frames: List[np.ndarray] = []

    def _finalize_chunk(ch_info: Dict[str, Any], frames_list: List[np.ndarray]) -> None:
        c_idx = int(ch_info["index"])
        _set_live_state(
            state="extracting", current_chunk=c_idx, total_chunks=total_chunks,
            progress_pct=round(10.0 + 88.0 * ((c_idx - 1) / max(1, total_chunks)), 1),
            message=f"EXTRACTING C{c_idx}/{total_chunks}",
        )
        if frames_list:
            pad_n = int(ch_info.get("padded_frames", 0))
            src_frames = list(frames_list) + [frames_list[-1]] * pad_n if pad_n > 0 else frames_list
            src_chunk_path = os.path.join(clip_dir, f"chunk_{c_idx:02d}_source.mp4")
            if opt["force_reextract"] or not os.path.isfile(src_chunk_path):
                if write_mp4_from_frames(src_frames, opt["target_fps"], src_chunk_path):
                    source_chunks.append(src_chunk_path)
            else:
                source_chunks.append(src_chunk_path)
        saved_p = _process_single_chunk_passes(
            clip_dir=clip_dir, chunk_info=ch_info, chunk_frames=frames_list,
            target_fps=opt["target_fps"], enabled_passes=opt["enabled_passes"],
            weights=weights, force_reextract=opt["force_reextract"],
            auto_fetch=opt["auto_fetch"], canny_low=opt["canny_low"],
            canny_high=opt["canny_high"], lineart_invert=opt["lineart_invert"],
            total_chunks=total_chunks, clip_hash=clip_hash, source_name=source_name,
        )
        wav_ok = False
        if source_has_audio:
            wav_path = os.path.join(clip_dir, f"chunk_{c_idx:02d}_audio.wav")
            if opt["force_reextract"] or not os.path.isfile(wav_path):
                wav_ok = write_chunk_wav(pcm_audio, audio_sr, ch_info["start_sec"], ch_info["end_sec"], wav_path)
            else:
                wav_ok = True
        ch_info["passes"] = saved_p
        ch_info["has_audio"] = wav_ok
        _flush_vram()

    for f_idx, _t_sec, rgb, _meta in _iter_resampled_video_frames(video_path, opt["target_fps"]):
        if chunk_ptr >= total_chunks:
            break
        cur_ch = chunks[chunk_ptr]
        if f_idx < cur_ch["src_start_frame"]:
            continue
        if f_idx < cur_ch["src_end_frame"]:
            buf_frames.append(single_pass_rescale_frame(rgb, target_w, target_h, rescale_mode=opt["rescale_mode"]))
        if f_idx + 1 >= cur_ch["src_end_frame"]:
            _finalize_chunk(cur_ch, buf_frames)
            buf_frames = []
            chunk_ptr += 1

    if chunk_ptr < total_chunks and buf_frames:
        _finalize_chunk(chunks[chunk_ptr], buf_frames)

    return source_chunks


def extract_and_cache_clip(
    video_path: str,
    cache_root: str,
    arch_key: str,
    grid_spec: Dict[str, Any],
    cfg: Dict[str, Any],
) -> Tuple[str, str, Dict[str, Any], bool]:
    """
    Runs the full 4-Step Pipeline (with Dual-Mode Cache Hit Bypass):
      - Returns (clip_hash, clip_dir, metadata_dict, was_cache_hit).
    """
    opt = _parse_extraction_options(arch_key, grid_spec, cfg)
    settings_sig = {
        k: opt[k] for k in (
            "architecture", "target_fps", "step", "offset", "spatial_mod",
            "pixel_tier", "rescale_mode", "max_frames", "split_mode",
            "canny_low", "canny_high", "lineart_invert",
        )
    }
    clip_hash = compute_clip_hash(video_path, settings_sig)
    clip_dir = os.path.join(cache_root, clip_hash)
    meta_path = os.path.join(clip_dir, "metadata.json")
    source_name = os.path.basename(video_path)

    # Dual-Mode Cache Hit Check (skips Pass 1 & all detector inference completely)
    if not opt["force_reextract"] and os.path.isfile(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                existing_meta = json.load(f)
            if isinstance(existing_meta, dict) and _cache_has_required_passes(
                clip_dir, existing_meta, opt["enabled_passes"], opt["audio_sync"]
            ):
                _set_live_state(
                    state="cached", clip_hash=clip_hash, source_name=source_name,
                    current_chunk=0, total_chunks=len(existing_meta.get("chunks") or []),
                    current_pass="", progress_pct=100.0, message="CACHED PLAYBACK",
                    missing_weights=[],
                )
                return clip_hash, clip_dir, existing_meta, True
        except Exception:
            pass

    os.makedirs(clip_dir, exist_ok=True)
    _set_live_state(
        state="extracting", clip_hash=clip_hash, source_name=source_name,
        current_chunk=0, total_chunks=0, current_pass="scan",
        progress_pct=5.0, message="SCANNING MOTION & CUTS",
        live_preview_path="", live_preview_pass="", live_preview_chunk=0,
        missing_weights=[],
    )

    scan = scan_video_temporal_curves(video_path, opt["target_fps"])
    total_frames = int(scan["total_frames"])
    if total_frames <= 0:
        raise RuntimeError(f"Video '{video_path}' yielded 0 decodable frames.")

    target_w, target_h = compute_target_dimensions(
        scan["src_w"], scan["src_h"],
        spatial_grid_modulo=opt["spatial_mod"],
        pixel_budget_tier=opt["pixel_tier"],
        rescale_mode=opt["rescale_mode"],
    )

    chunks = solve_smart_chunks(
        total_frames=total_frames, max_frames=opt["max_frames"],
        frame_modulo_step=opt["step"], frame_modulo_offset=opt["offset"],
        hard_cut_indices=scan["hard_cut_indices"], motion_energies=scan["motion_energies"],
        split_mode=opt["split_mode"], target_fps=opt["target_fps"],
    )

    pcm_audio, audio_sr = extract_source_audio_pcm(video_path)
    weights = discover_detector_weights()

    missing_weights: List[str] = []
    if not opt["auto_fetch"]:
        en = opt["enabled_passes"]
        if en.get("pose") and not (
            weights.get("dwpose_det") and (weights.get("dwpose_pose_onnx") or weights.get("dwpose_pose_ts"))
        ):
            missing_weights.append("pose")
        if en.get("depth") and not weights.get("depth_onnx"):
            missing_weights.append("depth")
        if (en.get("face_mask") or en.get("face_video")) and not weights.get("face_yolo"):
            missing_weights.append("face")
        if missing_weights:
            missing_str = ", ".join(missing_weights)
            print(
                f"[SSG Choreographer Warning] Missing detector weights for: {missing_str}. "
                "Using fallback extraction. Download weights manually or enable "
                "\"Auto-Fetch Missing Detector Weights\" in Advanced Settings."
            )
            _set_live_state(missing_weights=missing_weights)

    source_chunks: List[str] = []
    stitched_files: Dict[str, str] = {}
    source_chunks = _run_pass2_chunk_stream(
        video_path=video_path, clip_dir=clip_dir, clip_hash=clip_hash,
        source_name=source_name, chunks=chunks, target_w=target_w,
        target_h=target_h, opt=opt, weights=weights,
        pcm_audio=pcm_audio, audio_sr=audio_sr,
    )
    if opt["stitch_full_files"]:
        _set_live_state(
            current_pass="stitch",
            progress_pct=96.0,
            message="STITCHING FULL-LENGTH FILES",
        )
        stitched_files = _stitch_clip_full_files(
            clip_dir=clip_dir,
            chunks=chunks,
            enabled_passes=opt["enabled_passes"],
            target_fps=opt["target_fps"],
            audio_sync=opt["audio_sync"],
            pcm_audio=pcm_audio,
            audio_sr=audio_sr,
            temp_source_chunks=source_chunks,
        )

    now_ts = time.time()
    meta_payload = {
        "clip_hash": clip_hash, "source_name": source_name,
        "architecture": arch_key, "architecture_name": str(grid_spec.get("display_name", arch_key)),
        "width": int(target_w), "height": int(target_h),
        "src_width": int(scan["src_w"]), "src_height": int(scan["src_h"]),
        "target_fps": float(opt["target_fps"]), "source_fps": float(scan["src_fps"]),
        "duration_sec": float(scan["duration_sec"]), "total_frames": int(total_frames),
        "max_frames": int(opt["max_frames"]),
        "frame_modulo_step": int(opt["step"]), "frame_modulo_offset": int(opt["offset"]),
        "spatial_grid_modulo": int(opt["spatial_mod"]),
        "rescale_mode": opt["rescale_mode"], "pixel_budget_tier": opt["pixel_tier"],
        "split_mode": opt["split_mode"], "hard_cut_indices": list(scan["hard_cut_indices"]),
        "source_has_audio": bool(pcm_audio is not None and audio_sr > 0),
        "audio_sample_rate": int(audio_sr),
        "stitch_full_files": bool(opt["stitch_full_files"]),
        "stitched_files": stitched_files,
        "chunks": chunks, "created_at": now_ts, "updated_at": now_ts,
    }
    _write_clip_metadata(meta_path, meta_payload)
    done_msg = (
        f"MISSING WEIGHTS: {', '.join(w.upper() for w in missing_weights)}"
        if missing_weights
        else "NOMINAL"
    )
    _set_live_state(
        state="cached", clip_hash=clip_hash, source_name=source_name,
        current_chunk=len(chunks), total_chunks=len(chunks),
        current_pass="", progress_pct=100.0, message=done_msg,
        missing_weights=missing_weights,
    )
    return clip_hash, clip_dir, meta_payload, False
