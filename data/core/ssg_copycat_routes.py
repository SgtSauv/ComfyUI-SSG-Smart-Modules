# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_copycat_routes.py
# Status: Production Grade. Asynchronous Disk Auditing, Model Matrix Ingestion, Missing Asset Diagnostic Scanning, Secure Local Thumbnail Streaming, and Client Reference Ingestion into ComfyUI/input/ssg_suite/copycat/.
# ==========================================================================

import os
import glob
import json
import uuid
import hashlib
from aiohttp import web
from typing import Dict, Any, List

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    import server
except ImportError:
    server = None
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    IPAdapterSpec,
    ModelFamilySpec
)

try:
    from ssg_prompt_core import get_user_ssg_dir
except ImportError:
    from .ssg_prompt_core import get_user_ssg_dir


def get_copycat_root_dir() -> str:
    if folder_paths is not None and hasattr(folder_paths, "get_input_directory"):
        input_dir = folder_paths.get_input_directory()
    else:
        input_dir = os.path.join(get_user_ssg_dir(), "copycat_input")
    return os.path.join(input_dir, "ssg_suite", "copycat")


def get_copycat_raw_dir(create: bool = False) -> str:
    path = os.path.join(get_copycat_root_dir(), "raw")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def get_copycat_crops_dir(create: bool = False) -> str:
    path = os.path.join(get_copycat_root_dir(), "crops")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def get_copycat_stacks_dir(create: bool = False) -> str:
    path = os.path.join(get_user_ssg_dir(), "stacks", "copycat")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


COPYCAT_ROOT_DIR = get_copycat_root_dir()
COPYCAT_RAW_DIR = get_copycat_raw_dir(create=False)
COPYCAT_CROPS_DIR = get_copycat_crops_dir(create=False)
COPYCAT_STACKS_DIR = get_copycat_stacks_dir(create=False)


ALLOWED_COPYCAT_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
MAX_COPYCAT_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB


def validate_copycat_upload_target(orig_filename: str, byte_size: int, raw_dir: str):
    """Validates extension, byte size, and path confinement strictly inside raw_dir.
    Returns (ok, status_code, error_message, target_filename, target_path).
    """
    if byte_size > MAX_COPYCAT_UPLOAD_BYTES:
        return False, 413, "Uploaded file exceeds maximum allowed size (50 MB).", "", ""

    base_name = os.path.basename(str(orig_filename or ""))
    clean_stem, raw_ext = os.path.splitext(base_name)
    ext = raw_ext.lower() if raw_ext else ".png"
    if ext not in ALLOWED_COPYCAT_IMAGE_EXTS:
        return (
            False,
            400,
            f"Unsupported image extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_COPYCAT_IMAGE_EXTS))}",
            "",
            "",
        )

    safe_stem = "".join(c for c in clean_stem if c.isalnum() or c in ("-", "_")).strip()
    if not safe_stem:
        safe_stem = "ref"

    real_raw_dir = os.path.realpath(raw_dir)
    target_filename = f"{safe_stem}_{uuid.uuid4().hex[:6]}{ext}"
    target_path = os.path.realpath(os.path.join(real_raw_dir, target_filename))
    try:
        if os.path.commonpath([real_raw_dir, target_path]) != real_raw_dir:
            return False, 400, "Invalid upload destination path.", "", ""
    except ValueError:
        return False, 400, "Invalid upload destination path.", "", ""

    return True, 200, "", target_filename, target_path


def calculate_stream_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def find_existing_duplicate(incoming_bytes: bytes, original_name: str) -> tuple[bool, str, str]:
    raw_dir = get_copycat_raw_dir(create=False)
    if not os.path.exists(raw_dir):
        return False, "", ""
    
    incoming_hash = calculate_stream_hash(incoming_bytes)
    incoming_len = len(incoming_bytes)

    for existing_file in os.listdir(raw_dir):
        existing_path = os.path.join(raw_dir, existing_file)
        if not os.path.isfile(existing_path):
            continue

        try:
            if os.path.getsize(existing_path) == incoming_len:
                with open(existing_path, "rb") as ef:
                    if calculate_stream_hash(ef.read()) == incoming_hash:
                        return True, existing_file, existing_path.replace("\\", "/")
        except Exception:
            continue

    return False, "", ""


def register_copycat_api_routes():
    if server is None or not hasattr(server, "PromptServer"):
        return
    prompt_server = getattr(server.PromptServer, "instance", None)
    if prompt_server is None or not hasattr(prompt_server, "app"):
        return

    routes = prompt_server.app.router

    for r in routes.resources():
        if hasattr(r, "canonical") and r.canonical in ("/ssg/copycat/scan_assets", "/api/ssg/copycat/scan_assets"):
            return

    async def handle_scan_assets(request):
        family_key = request.query.get("family", "sdxl_base").strip().lower()
        spec: ModelFamilySpec = get_model_family_spec(family_key)
        ip_spec: IPAdapterSpec = spec.ipadapter_spec

        clip_vision_paths = folder_paths.get_filename_list("clip_vision") if "clip_vision" in folder_paths.folder_names_and_paths else []
        ipadapter_paths = folder_paths.get_filename_list("ipadapter") if "ipadapter" in folder_paths.folder_names_and_paths else []

        found_clip_vision = []
        for expected in ip_spec.clip_vision_filenames:
            for actual in clip_vision_paths:
                if expected.lower() in actual.lower() or actual.lower() in expected.lower():
                    found_clip_vision.append(actual)
        found_clip_vision = sorted(list(set(found_clip_vision)))

        found_adapters = []
        for expected in ip_spec.adapter_filenames:
            for actual in ipadapter_paths:
                if expected.lower() in actual.lower() or actual.lower() in expected.lower():
                    found_adapters.append(actual)
        found_adapters = sorted(list(set(found_adapters)))

        copycat_group = int(getattr(spec, "copycat_group", 1 if ip_spec.supported else 4))
        copycat_mode = str(getattr(spec, "copycat_mode", "ipadapter" if ip_spec.supported else "bypass"))
        if copycat_group in (2, 3):
            is_ready = True
        elif copycat_group == 1:
            is_ready = ip_spec.supported and (len(found_clip_vision) > 0) and (len(found_adapters) > 0)
        else:
            is_ready = False

        response_data = {
            "family_key": family_key,
            "display_name": spec.display_name,
            "copycat_group": copycat_group,
            "copycat_mode": copycat_mode,
            "supported": copycat_group in (1, 2, 3),
            "is_ready": is_ready,
            "clip_vision": {
                "target_model": ip_spec.clip_vision_model,
                "expected_files": list(ip_spec.clip_vision_filenames),
                "found_files": found_clip_vision,
                "status": "FOUND" if len(found_clip_vision) > 0 else "MISSING",
                "repo_url": ip_spec.clip_vision_repo_url or "https://huggingface.co/models"
            },
            "ipadapter": {
                "target_family": ip_spec.adapter_family,
                "expected_files": list(ip_spec.adapter_filenames),
                "found_files": found_adapters,
                "status": "FOUND" if len(found_adapters) > 0 else "MISSING",
                "repo_url": ip_spec.adapter_repo_url or "https://huggingface.co/models"
            },
            "crop_resolution": ip_spec.crop_resolution
        }
        return web.json_response(response_data)

    async def handle_browse_assets(request):
        results = []
        valid_exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
        raw_dir = get_copycat_raw_dir(create=False)

        if os.path.exists(raw_dir):
            for file_name in os.listdir(raw_dir):
                ext = os.path.splitext(file_name)[1].lower()
                if ext in valid_exts:
                    full_p = os.path.join(raw_dir, file_name)
                    if os.path.isfile(full_p):
                        results.append({
                            "filename": file_name,
                            "full_path": full_p.replace("\\", "/"),
                            "size": os.path.getsize(full_p),
                            "modified": os.path.getmtime(full_p)
                        })

        results.sort(key=lambda x: x["modified"], reverse=True)
        return web.json_response({"images": results})

    async def handle_upload_reference(request):
        try:
            reader = await request.multipart()
            field = await reader.next()
            if field is None or field.name != "image":
                return web.json_response({"success": False, "error": "Invalid field identifier"}, status=400)

            orig_filename = field.filename or f"ref_{uuid.uuid4().hex[:8]}.png"
            raw_ext = os.path.splitext(os.path.basename(orig_filename))[1].lower()
            if raw_ext and raw_ext not in ALLOWED_COPYCAT_IMAGE_EXTS:
                return web.json_response(
                    {"success": False, "error": f"Unsupported image extension '{raw_ext}'."},
                    status=400,
                )

            chunks = []
            total_bytes = 0
            while True:
                chunk = await field.read_chunk(65536)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_COPYCAT_UPLOAD_BYTES:
                    return web.json_response(
                        {"success": False, "error": "Uploaded file exceeds maximum allowed size (50 MB)."},
                        status=413,
                    )
                chunks.append(chunk)
            file_bytes = b"".join(chunks)

            is_dup, dup_name, dup_path = find_existing_duplicate(file_bytes, orig_filename)
            if is_dup:
                return web.json_response({
                    "success": True,
                    "filename": dup_name,
                    "full_path": dup_path,
                    "deduplicated": True,
                    "bytes_written": len(file_bytes)
                })

            raw_dir = get_copycat_raw_dir(create=True)
            ok, status_code, err_msg, target_filename, target_path = validate_copycat_upload_target(
                orig_filename, len(file_bytes), raw_dir
            )
            if not ok:
                return web.json_response({"success": False, "error": err_msg}, status=status_code)

            with open(target_path, "wb") as f:
                f.write(file_bytes)

            return web.json_response({
                "success": True,
                "filename": target_filename,
                "full_path": target_path.replace("\\", "/"),
                "deduplicated": False,
                "bytes_written": len(file_bytes)
            })
        except Exception as e:
            print(f"[SSG Copycat Error] Upload reference failed: {e}")
            return web.json_response({"success": False, "error": "Failed to upload reference image."}, status=500)

    for prefix in ("/ssg/copycat", "/api/ssg/copycat"):
        routes.add_get(f"{prefix}/scan_assets", handle_scan_assets)
        routes.add_get(f"{prefix}/browse_assets", handle_browse_assets)
        routes.add_post(f"{prefix}/upload_reference", handle_upload_reference)


register_copycat_api_routes()
