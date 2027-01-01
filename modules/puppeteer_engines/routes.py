# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/routes.py
# Status: PromptServer HTTP API Routes for SSG Puppeteer Pose Library, Staging, ControlNet Scanning & Safe Downloads.
# ==========================================================================

import os
import asyncio

from .library import (
    PromptServer,
    USER_POSE_MODALITIES,
    USER_POSE_TIERS,
    _build_pose_categories,
    _build_pose_modalities,
    _build_pose_tiers,
    _list_pose_assets,
    _resolve_controlnet_path,
    _resolve_pose_path,
    ensure_staging_folder_structure,
    ensure_user_pose_folder_structure,
    folder_paths,
    get_or_render_pose_thumbnail_bytes,
    render_pose_thumbnail_bytes,
    save_puppeteer_controlnet_memory,
    search_pose_assets,
    web,
)
from .image_processing import (
    batch_convert_pose_folder,
    process_and_save_uploaded_pose,
)
from .staging import (
    convert_staging_to_user_poses,
    validate_permanent_staging_dir,
)
from .controlnet_catalog import (
    _download_file_atomic,
    _get_controlnet_download_dir,
    _is_safe_controlnet_filename,
    _lookup_recommended_controlnet_download,
    scan_controlnets_for_family,
)

# ==============================================================================
# 1. PROMPTSERVER HTTP ROUTE HANDLERS
# ==============================================================================

_PUPPETEER_ROUTES_REGISTERED = False
MAX_PUPPETEER_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
ALLOWED_PUPPETEER_UPLOAD_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp"})


async def _handle_puppeteer_poses(request):
    user_poses_dir = ensure_user_pose_folder_structure()
    staging_dir = ensure_staging_folder_structure()
    all_poses = _list_pose_assets()
    q = request.query.get("q", "").strip()
    filtered_poses = search_pose_assets(all_poses, q) if q else all_poses
    return web.json_response({
        "status": "success",
        "poses": filtered_poses,
        "tiers": _build_pose_tiers(all_poses),
        "modalities": _build_pose_modalities(all_poses),
        "categories": _build_pose_categories(all_poses),
        "total": len(all_poses),
        "user_poses_dir": user_poses_dir,
        "staging_dir": staging_dir,
        "user_pose_subfolders": [
            f"{t}/{m}" for t in USER_POSE_TIERS for m in USER_POSE_MODALITIES
        ],
    })

async def _handle_puppeteer_thumb(request):
    name = request.query.get("name", "").strip()
    source = request.query.get("source", "").strip().lower() or None
    pose_path = _resolve_pose_path(name, source=source)
    if not pose_path:
        return web.Response(status=404, text="Pose asset not found")
    try:
        png_bytes, cache_status = get_or_render_pose_thumbnail_bytes(
            pose_path,
            size=160,
            renderer=render_pose_thumbnail_bytes,
        )
        return web.Response(
            body=png_bytes,
            content_type="image/png",
            headers={
                "Cache-Control": "public, max-age=300",
                "X-SSG-Thumb-Cache": cache_status,
            }
        )
    except Exception as e:
        print(f"[SSG Puppeteer Error] Thumbnail render error: {e}")
        return web.Response(status=500, text="Thumbnail render failed.")

async def _handle_puppeteer_asset(request):
    name = request.query.get("name", "").strip()
    source = request.query.get("source", "").strip().lower() or None
    pose_path = _resolve_pose_path(name, source=source)
    if not pose_path:
        return web.Response(status=404, text="Pose asset not found")
    return web.FileResponse(pose_path)

async def _handle_puppeteer_upload_pose(request):
    try:
        ensure_user_pose_folder_structure()
        reader = await request.multipart()
        file_bytes = None
        filename = "custom_pose.png"
        convert_mode = "dwpose"
        tier = "SFW"
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name in ("file", "image"):
                if part.filename:
                    filename = os.path.basename(str(part.filename))
                    _, raw_ext = os.path.splitext(filename)
                    clean_ext = raw_ext.lower()
                    if clean_ext not in ALLOWED_PUPPETEER_UPLOAD_EXTS:
                        return web.json_response(
                            {
                                "status": "error",
                                "error": (
                                    f"Unsupported image extension '{clean_ext or '(none)'}'. "
                                    f"Allowed: {', '.join(sorted(ALLOWED_PUPPETEER_UPLOAD_EXTS))}"
                                ),
                            },
                            status=400,
                        )
                chunks = bytearray()
                while True:
                    chunk = await part.read_chunk(1048576)
                    if not chunk:
                        break
                    if len(chunks) + len(chunk) > MAX_PUPPETEER_UPLOAD_BYTES:
                        return web.json_response(
                            {"status": "error", "error": "Uploaded image exceeds maximum allowed size (50 MB)."},
                            status=413,
                        )
                    chunks.extend(chunk)
                file_bytes = bytes(chunks)
            elif part.name in ("convert_mode", "modality"):
                convert_mode = (await part.text()).strip().lower()
            elif part.name == "tier":
                tier = (await part.text()).strip().upper()
        if not file_bytes:
            return web.json_response({"status": "error", "error": "No image file uploaded"}, status=400)
        res = process_and_save_uploaded_pose(
            file_bytes,
            filename=filename,
            convert_mode=convert_mode,
            tier=tier,
        )
        return web.json_response({
            "status": "success",
            "asset": res["asset"],
            "action": res.get("action", ""),
            "modality": res.get("modality", convert_mode),
        })
    except Exception as e:
        print(f"[SSG Puppeteer Error] Pose upload failed: {e}")
        return web.json_response({"status": "error", "error": "Failed to process uploaded pose."}, status=500)

async def _handle_puppeteer_batch_convert_user_folders(request):
    try:
        user_poses_dir = ensure_user_pose_folder_structure()
        summary = batch_convert_pose_folder(
            user_poses_dir,
            restrict_to_user_subfolders=True,
            max_dim=1024,
            autocrop=False,
        )
        summary["user_poses_dir"] = user_poses_dir
        return web.json_response(summary)
    except Exception as e:
        print(f"[SSG Puppeteer Error] Batch pose conversion failed: {e}")
        return web.json_response({"status": "error", "error": "Batch pose conversion failed."}, status=500)

async def _handle_puppeteer_scan_controlnets(request):
    raw_family = request.query.get("family", "sdxl_base").strip().lower()
    model_name = request.query.get("model", "").strip()
    return web.json_response(scan_controlnets_for_family(raw_family, model_name=model_name))

async def _handle_puppeteer_save_controlnet_memory(request):
    try:
        body = await request.json() if request.can_read_body else {}
        if not isinstance(body, dict):
            return web.json_response({"status": "error", "error": "Invalid JSON body"}, status=400)
        model_name = str(body.get("model_name") or "").strip()
        family_key = str(body.get("family_key") or "").strip().lower()
        controlnet_name = str(body.get("controlnet_name") or "").strip()
        if not controlnet_name or controlnet_name in ("None", "null"):
            return web.json_response({"status": "error", "error": "controlnet_name is required"}, status=400)
        res = save_puppeteer_controlnet_memory(model_name, family_key, controlnet_name)
        return web.json_response({"status": "success", **res})
    except Exception as e:
        print(f"[SSG Puppeteer Error] Failed saving ControlNet memory: {e}")
        return web.json_response({"status": "error", "error": "Failed to save ControlNet memory."}, status=500)

async def _handle_puppeteer_download_controlnet(request):
    try:
        body = await request.json() if request.can_read_body else {}
    except Exception:
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": "Invalid JSON body."},
            status=400,
        )
    if not isinstance(body, dict):
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": "Request body must be a JSON object."},
            status=400,
        )
    for forbidden_key in ("url", "filename", "path", "dest", "destination"):
        if forbidden_key in body and body.get(forbidden_key):
            return web.json_response(
                {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": f"Field '{forbidden_key}' is not allowed; pass only allowlisted download_id."},
                status=400,
            )

    download_id = str(body.get("download_id") or "").strip()
    family_key = str(body.get("family_key") or "").strip().lower()
    if not download_id or "/" in download_id or "\\" in download_id or ".." in download_id:
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": "Invalid download_id."},
            status=400,
        )

    matched = _lookup_recommended_controlnet_download(download_id, family_key=family_key)
    if matched is None:
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": f"Unknown or disallowed download_id '{download_id}'."},
            status=400,
        )

    _, entry = matched
    filename = str(entry["filename"]).strip()
    url = str(entry["url"]).strip()
    if not _is_safe_controlnet_filename(filename):
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": "Invalid target filename."},
            status=400,
        )

    dest_dir = _get_controlnet_download_dir(create=True)
    dest_dir_real = os.path.realpath(dest_dir)
    dest_path = os.path.realpath(os.path.join(dest_dir_real, filename))
    try:
        if os.path.commonpath([dest_dir_real, dest_path]) != dest_dir_real:
            raise ValueError("Path traversal blocked.")
    except ValueError:
        return web.json_response(
            {"ok": False, "filename": None, "path": None, "bytes": 0, "already_installed": False, "error": "Invalid target path."},
            status=400,
        )

    existing = _resolve_controlnet_path(filename) if folder_paths is not None else None
    if not existing and os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
        existing = dest_path
    if existing and os.path.isfile(existing):
        return web.json_response({
            "ok": True,
            "filename": filename,
            "path": existing,
            "bytes": int(os.path.getsize(existing)),
            "already_installed": True,
            "error": None,
        })

    try:
        loop = asyncio.get_running_loop()
        written = await loop.run_in_executor(None, _download_file_atomic, url, dest_path)
        return web.json_response({
            "ok": True,
            "filename": filename,
            "path": dest_path,
            "bytes": int(written),
            "already_installed": False,
            "error": None,
        })
    except Exception as e:
        print(f"[SSG Puppeteer Error] ControlNet download failed for {filename}: {e}")
        return web.json_response(
            {"ok": False, "filename": filename, "path": dest_path, "bytes": 0, "already_installed": False, "error": "ControlNet download failed."},
            status=502,
        )

async def _handle_puppeteer_convert_staging_folder(request):
    try:
        body = {}
        if request.can_read_body:
            try:
                parsed = await request.json()
                if isinstance(parsed, dict):
                    body = parsed
            except Exception:
                body = {}
        delete_after = bool(body.get("delete_after", False))
        supplied_path = ""
        for key in ("parent_dir", "staging_dir", "path"):
            val = body.get(key)
            if val is not None and str(val).strip():
                supplied_path = str(val).strip()
                break
        jailed_staging, err, err_status = validate_permanent_staging_dir(supplied_path or None)
        if err or not jailed_staging:
            return web.json_response({"status": "error", "error": err or "Invalid staging directory."}, status=err_status)
        res = convert_staging_to_user_poses(
            parent_dir=supplied_path or None,
            delete_after=delete_after,
            max_dim=1024,
            autocrop=False,
        )
        status_code = 200 if res.get("status") == "success" else int(res.get("http_status", 400))
        return web.json_response(res, status=status_code)
    except Exception as e:
        print(f"[SSG Puppeteer Error] Staging conversion failed: {e}")
        return web.json_response({"status": "error", "error": "Staging folder conversion failed."}, status=500)


def register_puppeteer_routes() -> bool:
    """Registers all SSG Puppeteer HTTP routes on PromptServer (idempotent)."""
    global _PUPPETEER_ROUTES_REGISTERED
    if _PUPPETEER_ROUTES_REGISTERED or PromptServer is None:
        return False
    try:
        _pup_routes = PromptServer.instance.app.router
        _pup_routes.add_get("/ssg/puppeteer/poses", _handle_puppeteer_poses)
        _pup_routes.add_get("/ssg/puppeteer/thumb", _handle_puppeteer_thumb)
        _pup_routes.add_get("/ssg/puppeteer/asset", _handle_puppeteer_asset)
        _pup_routes.add_post("/ssg/puppeteer/upload_pose", _handle_puppeteer_upload_pose)
        _pup_routes.add_post("/ssg/puppeteer/batch_convert_user_folders", _handle_puppeteer_batch_convert_user_folders)
        _pup_routes.add_post("/ssg/puppeteer/convert_staging_folder", _handle_puppeteer_convert_staging_folder)
        _pup_routes.add_get("/ssg/puppeteer/scan_controlnets", _handle_puppeteer_scan_controlnets)
        _pup_routes.add_post("/ssg/puppeteer/controlnet_memory/save", _handle_puppeteer_save_controlnet_memory)
        _pup_routes.add_post("/ssg/puppeteer/download_controlnet", _handle_puppeteer_download_controlnet)
        _PUPPETEER_ROUTES_REGISTERED = True
        return True
    except Exception:
        return False
