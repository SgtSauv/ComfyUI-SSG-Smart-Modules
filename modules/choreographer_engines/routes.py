# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/routes.py
# Status: PromptServer HTTP API Routes & Safe Video Preview Path Resolvers for SSG Choreographer.
# ==========================================================================

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from .cache_pipeline import (
    delete_cached_clip,
    list_cached_clips,
    resolve_cache_root,
)
from .detectors import (
    DETECTOR_ENDPOINTS,
    discover_detector_weights,
    ensure_detector_weight,
)
from .state_and_grid import (
    PREVIEW_VIDEO_PASSES,
    PromptServer,
    VIDEO_FILE_EXTS,
    _get_allowed_video_roots,
    _get_input_video_roots,
    _get_live_state,
    _is_path_within_any_root,
    _is_path_within_root,
    compute_vram_budget,
    get_default_cache_root,
    list_video_architectures,
    web,
)


# ==============================================================================
# 1. PROMPTSERVER HTTP API ROUTES (DOM MODAL & NODE-FACE PREVIEW)
# ==============================================================================

MAX_CHOREOGRAPHER_UPLOAD_BYTES = 250 * 1024 * 1024  # 250 MB


def _is_unsafe_path_token(raw: str) -> bool:
    if not raw or "\x00" in raw:
        return True
    parts = re.split(r"[\\/]+", raw)
    return any(p == ".." for p in parts)


def _resolve_source_preview_path(
    clip_hash: str = "",
    raw_path: str = "",
    custom_cache_dir: Optional[str] = None,
) -> Tuple[Optional[str], int]:
    """
    Safely resolves the REAL source video path for /ssg/choreographer/source_preview.
    Returns (abs_file_path, http_status_if_none).
    Strictly jailed to ComfyUI input/, output/, and the jailed cache root.
    Never returns DWPose/Depth/Canny/LineArt passes.
    """
    clean_path = str(raw_path or "").strip()
    clean_clip = str(clip_hash or "").strip()
    cache_root = resolve_cache_root(custom_cache_dir)
    allowed_roots = _get_allowed_video_roots(cache_root)

    if clean_path:
        if _is_unsafe_path_token(clean_path):
            return None, 400
        if os.path.isabs(clean_path):
            cand_real = os.path.realpath(os.path.expanduser(clean_path))
            if _is_path_within_any_root(cand_real, allowed_roots):
                if os.path.isfile(cand_real) and cand_real.lower().endswith(VIDEO_FILE_EXTS):
                    return cand_real, 200
            elif not clean_clip:
                return None, 403
        else:
            for root in allowed_roots:
                root_real = os.path.realpath(root)
                cand_real = os.path.realpath(os.path.join(root_real, clean_path))
                if _is_path_within_root(root_real, cand_real):
                    if os.path.isfile(cand_real) and cand_real.lower().endswith(VIDEO_FILE_EXTS):
                        return cand_real, 200

    if clean_clip:
        if "/" in clean_clip or "\\" in clean_clip or ".." in clean_clip or "\x00" in clean_clip:
            return None, 400
        root_real = os.path.realpath(cache_root)
        clip_real = os.path.realpath(os.path.join(root_real, clean_clip))
        if not _is_path_within_root(root_real, clip_real) or os.path.normcase(clip_real) == os.path.normcase(root_real):
            return None, 400
        if os.path.isdir(clip_real):
            # Serve cached full_source.mp4 or chunk_01_source.mp4 inside the jailed clip dir
            for fallback_name in ("full_source.mp4", "chunk_01_source.mp4"):
                fb_path = os.path.realpath(os.path.join(clip_real, fallback_name))
                if _is_path_within_root(clip_real, fb_path) and os.path.isfile(fb_path):
                    return fb_path, 200

    return None, 404


def _resolve_preview_mp4_path(
    clip_hash: str,
    chunk_idx: int,
    pass_name: str,
    custom_cache_dir: Optional[str] = None,
) -> Optional[str]:
    clean_clip = str(clip_hash or "").strip()
    cache_root = resolve_cache_root(custom_cache_dir)
    if clean_clip.lower() == "live":
        live_p = str(_get_live_state().get("live_preview_path") or "").strip()
        low_p = live_p.lower()
        if not live_p or "\x00" in live_p or low_p.endswith("_face_mask.mp4") or low_p.endswith("_person_mask.mp4"):
            return None
        live_real = os.path.realpath(live_p)
        allowed_roots = _get_allowed_video_roots(cache_root)
        return live_real if (_is_path_within_any_root(live_real, allowed_roots) and os.path.isfile(live_real)) else None

    if not clean_clip or "\x00" in clean_clip or "/" in clean_clip or "\\" in clean_clip or ".." in clean_clip:
        return None

    clean_pass = str(pass_name or "source").strip().lower()
    if clean_pass in ("source", "source_video"):
        clean_pass = "source"
    elif clean_pass == "face":
        clean_pass = "face_video"
    elif clean_pass not in PREVIEW_VIDEO_PASSES:
        return None

    root_real = os.path.realpath(cache_root)
    clip_real = os.path.realpath(os.path.join(root_real, clean_clip))
    if not _is_path_within_root(root_real, clip_real) or os.path.normcase(clip_real) == os.path.normcase(root_real):
        return None
    if not os.path.isdir(clip_real):
        return None

    c_idx = max(1, int(chunk_idx or 1))
    cand = os.path.realpath(os.path.join(clip_real, f"chunk_{c_idx:02d}_{clean_pass}.mp4"))
    if _is_path_within_root(clip_real, cand) and os.path.isfile(cand):
        return cand
    if clean_pass == "source":
        full_src = os.path.realpath(os.path.join(clip_real, "full_source.mp4"))
        if _is_path_within_root(clip_real, full_src) and os.path.isfile(full_src):
            return full_src

    # Fallback: first available video pass for requested chunk (never masks)
    for fallback_p in PREVIEW_VIDEO_PASSES:
        alt = os.path.realpath(os.path.join(clip_real, f"chunk_{c_idx:02d}_{fallback_p}.mp4"))
        if _is_path_within_root(clip_real, alt) and os.path.isfile(alt):
            return alt
    return None


def _list_input_videos() -> List[Dict[str, Any]]:
    videos: List[Dict[str, Any]] = []
    seen = set()
    for root in _get_input_video_roots():
        if not os.path.isdir(root):
            continue
        for fn in sorted(os.listdir(root)):
            if not fn.lower().endswith(VIDEO_FILE_EXTS):
                continue
            full = os.path.join(root, fn)
            if not os.path.isfile(full):
                continue
            key = os.path.normcase(os.path.normpath(full))
            if key in seen:
                continue
            seen.add(key)
            videos.append({
                "name": fn,
                "path": full,
                "size_mb": round(os.path.getsize(full) / (1024.0 * 1024.0), 2),
            })
    return videos


_CHOREOGRAPHER_ROUTES_REGISTERED = False


def register_choreographer_routes() -> bool:
    global _CHOREOGRAPHER_ROUTES_REGISTERED
    if _CHOREOGRAPHER_ROUTES_REGISTERED:
        return True
    if PromptServer is None or web is None:
        return False
    server_inst = getattr(PromptServer, "instance", None)
    app_obj = getattr(server_inst, "app", None)
    router = getattr(app_obj, "router", None)
    if router is None:
        return False

    async def _handle_vram_budget(request):
        arch = request.query.get("arch", "wan_22").strip().lower() or "wan_22"
        tier = request.query.get("tier", "480p").strip().lower() or "480p"
        return web.json_response(compute_vram_budget(arch_key=arch, pixel_budget_tier=tier))

    async def _handle_library(request):
        custom_dir = request.query.get("cache_dir", "").strip() or None
        active_root = resolve_cache_root(custom_dir)
        return web.json_response({
            "status": "success",
            "default_cache_dir": get_default_cache_root(),
            "active_cache_dir": active_root,
            "clips": list_cached_clips(custom_dir),
            "video_architectures": list_video_architectures(),
            "detectors": discover_detector_weights(),
        })

    async def _handle_delete_clip(request):
        try:
            clip_hash = request.query.get("clip_hash", "").strip()
            custom_dir = request.query.get("cache_dir", "").strip() or None
            if not clip_hash:
                try:
                    body = await request.json()
                    if isinstance(body, dict):
                        clip_hash = str(body.get("clip_hash") or body.get("clip_id") or "").strip()
                        if body.get("cache_dir"):
                            custom_dir = str(body.get("cache_dir")).strip()
                except Exception:
                    pass
            if custom_dir:
                jailed_root = os.path.realpath(get_default_cache_root())
                if _is_unsafe_path_token(custom_dir):
                    return web.json_response(
                        {"status": "error", "error": "External cache_dir overrides are not allowed"},
                        status=403,
                    )
                cand_root = os.path.realpath(os.path.abspath(os.path.expanduser(custom_dir)))
                if os.path.normcase(cand_root) != os.path.normcase(jailed_root):
                    return web.json_response(
                        {"status": "error", "error": "External cache_dir overrides are not allowed"},
                        status=403,
                    )
            ok, msg = delete_cached_clip(clip_hash, custom_cache_dir=None)
            if not ok:
                return web.json_response({"status": "error", "error": msg}, status=400)
            return web.json_response({"status": "success", "deleted": msg})
        except Exception as e:
            print(f"[SSG Choreographer Error] Failed deleting cached clip: {e}")
            return web.json_response({"status": "error", "error": "Failed to delete cached clip."}, status=500)

    async def _handle_source_preview(request):
        clip_hash = request.query.get("clip_hash") or request.query.get("clip") or ""
        raw_path = request.query.get("path") or ""
        custom_dir = request.query.get("cache_dir", "").strip() or None
        video_path, status_code = _resolve_source_preview_path(
            clip_hash=clip_hash, raw_path=raw_path, custom_cache_dir=custom_dir
        )
        if not video_path:
            if status_code == 400:
                msg = "Invalid source preview path"
            elif status_code == 403:
                msg = "Source preview path outside allowed directories"
            else:
                msg = "Source video not found"
            return web.Response(status=status_code, text=msg)
        ext = os.path.splitext(video_path)[1].lower()
        mime_map = {
            ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime",
            ".webm": "video/webm", ".mkv": "video/x-matroska", ".avi": "video/x-msvideo",
            ".gif": "image/gif",
        }
        return web.FileResponse(
            video_path,
            headers={
                "Content-Type": mime_map.get(ext, "application/octet-stream"),
                "Accept-Ranges": "bytes",
                "Cache-Control": "no-cache",
            },
        )

    async def _handle_preview(request):
        clip_hash = request.query.get("clip_hash") or request.query.get("clip") or ""
        pass_name = request.query.get("pass", "pose")
        custom_dir = request.query.get("cache_dir", "").strip() or None
        try:
            chunk_idx = int(request.query.get("chunk", "1"))
        except Exception:
            chunk_idx = 1

        mp4_path = _resolve_preview_mp4_path(clip_hash, chunk_idx, pass_name, custom_cache_dir=custom_dir)
        if not mp4_path:
            return web.Response(status=404, text="Preview video not found")
        return web.FileResponse(
            mp4_path,
            headers={
                "Content-Type": "video/mp4",
                "Cache-Control": "no-cache",
            },
        )

    async def _handle_status(request):
        return web.json_response({
            "status": "success",
            "live": _get_live_state(),
            "detectors": discover_detector_weights(),
        })

    async def _handle_detectors(request):
        return web.json_response({
            "status": "success",
            "detectors": discover_detector_weights(),
            "endpoints": DETECTOR_ENDPOINTS,
        })

    async def _handle_download_detector(request):
        try:
            body = await request.json()
            det_key = str((body or {}).get("detector") or (body or {}).get("key") or "").strip()
            if det_key not in DETECTOR_ENDPOINTS:
                return web.json_response({"status": "error", "error": f"Unknown detector '{det_key}'"}, status=400)
            path = ensure_detector_weight(det_key)
            if not path:
                return web.json_response({"status": "error", "error": "Download failed"}, status=500)
            return web.json_response({
                "status": "success",
                "detector": det_key,
                "path": path,
                "detectors": discover_detector_weights(),
            })
        except Exception as e:
            print(f"[SSG Choreographer Error] Failed downloading detector: {e}")
            return web.json_response({"status": "error", "error": "Detector download failed."}, status=500)

    async def _handle_input_videos(request):
        return web.json_response({
            "status": "success",
            "videos": _list_input_videos(),
        })

    async def _handle_upload_video(request):
        try:
            reader = await request.multipart()
            dest_root = _get_input_video_roots()[0]
            os.makedirs(dest_root, exist_ok=True)
            dest_root_real = os.path.realpath(dest_root)
            saved_path = None
            saved_name = None
            while True:
                part = await reader.next()
                if part is None:
                    break
                if part.name in ("file", "video"):
                    orig_name = os.path.basename(str(part.filename or ""))
                    stem, raw_ext = os.path.splitext(orig_name)
                    clean_ext = raw_ext.lower()
                    if clean_ext not in VIDEO_FILE_EXTS:
                        return web.json_response(
                            {
                                "status": "error",
                                "error": (
                                    f"Unsupported video extension '{clean_ext or '(none)'}'. "
                                    f"Allowed: {', '.join(VIDEO_FILE_EXTS)}"
                                ),
                            },
                            status=400,
                        )
                    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_") or "reference_video"
                    cand_name = f"{safe_stem}{clean_ext}"
                    cand_path = os.path.realpath(os.path.join(dest_root_real, cand_name))
                    n = 1
                    while os.path.exists(cand_path):
                        cand_name = f"{safe_stem}_{n}{clean_ext}"
                        cand_path = os.path.realpath(os.path.join(dest_root_real, cand_name))
                        n += 1
                    tmp_path = os.path.realpath(f"{cand_path}.part")
                    if (
                        not _is_path_within_root(dest_root_real, cand_path)
                        or not _is_path_within_root(dest_root_real, tmp_path)
                        or os.path.normcase(cand_path) == os.path.normcase(dest_root_real)
                    ):
                        return web.json_response(
                            {"status": "error", "error": "Invalid upload destination path."},
                            status=400,
                        )
                    total_bytes = 0
                    exceeded = False
                    try:
                        with open(tmp_path, "wb") as out_f:
                            while True:
                                chunk = await part.read_chunk(1048576)
                                if not chunk:
                                    break
                                total_bytes += len(chunk)
                                if total_bytes > MAX_CHOREOGRAPHER_UPLOAD_BYTES:
                                    exceeded = True
                                    break
                                out_f.write(chunk)
                        if exceeded:
                            if os.path.exists(tmp_path):
                                try:
                                    os.remove(tmp_path)
                                except OSError:
                                    pass
                            return web.json_response(
                                {"status": "error", "error": "Uploaded video exceeds maximum allowed size (250 MB)."},
                                status=413,
                            )
                        os.replace(tmp_path, cand_path)
                    except Exception:
                        if os.path.exists(tmp_path):
                            try:
                                os.remove(tmp_path)
                            except OSError:
                                pass
                        raise
                    saved_path = cand_path
                    saved_name = cand_name
                    break
            if not saved_path:
                return web.json_response({"status": "error", "error": "No video file uploaded"}, status=400)
            return web.json_response({
                "status": "success",
                "name": saved_name,
                "path": saved_path,
            })
        except Exception as e:
            print(f"[SSG Choreographer Error] Failed uploading video: {e}")
            return web.json_response({"status": "error", "error": "Failed to upload video."}, status=500)

    router.add_get("/ssg/choreographer/vram_budget", _handle_vram_budget)
    router.add_get("/ssg/choreographer/library", _handle_library)
    router.add_post("/ssg/choreographer/delete_clip", _handle_delete_clip)
    router.add_delete("/ssg/choreographer/delete_clip", _handle_delete_clip)
    router.add_get("/ssg/choreographer/preview", _handle_preview)
    router.add_get("/api/ssg/choreographer/preview", _handle_preview)
    router.add_get("/ssg/choreographer/source_preview", _handle_source_preview)
    router.add_get("/api/ssg/choreographer/source_preview", _handle_source_preview)
    router.add_get("/ssg/choreographer/status", _handle_status)
    router.add_get("/ssg/choreographer/detectors", _handle_detectors)
    router.add_post("/ssg/choreographer/download_detector", _handle_download_detector)
    router.add_get("/ssg/choreographer/input_videos", _handle_input_videos)
    router.add_post("/ssg/choreographer/upload_video", _handle_upload_video)
    _CHOREOGRAPHER_ROUTES_REGISTERED = True
    return True
