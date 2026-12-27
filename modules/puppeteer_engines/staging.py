# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/staging.py
# Status: Permanent Jailed Pose Staging Folder Provisioning & Safe Batch Conversion for SSG Puppeteer.
# ==========================================================================

import os
import re
from PIL import Image, ImageOps
from typing import Dict, Any, List, Optional, Tuple

from .library import (
    STAGING_README_FILENAME,
    USER_POSE_TIERS,
    USER_STAGING_MODALITIES,
    _POSE_IMAGE_EXTS,
    ensure_staging_folder_structure,
    ensure_user_pose_folder_structure,
    get_permanent_staging_dir,
)
from .image_processing import convert_pose_image_for_modality

# ==============================================================================
# 1. PERMANENT STAGING FOLDER HELPERS (JAILED TO user/ssg_suite/staging/)
# ==============================================================================


def _is_path_within_root(root_dir: str, candidate_path: str) -> bool:
    if not root_dir or not candidate_path or "\x00" in root_dir or "\x00" in candidate_path:
        return False
    try:
        norm_root = os.path.normcase(os.path.realpath(root_dir))
        norm_cand = os.path.normcase(os.path.realpath(candidate_path))
        return os.path.commonpath([norm_root, norm_cand]) == norm_root
    except (ValueError, OSError):
        return False


def validate_permanent_staging_dir(candidate_dir: Optional[str] = None) -> Tuple[Optional[str], Optional[str], int]:
    """
    Validates that staging operations target ONLY the permanent jailed
    ComfyUI/user/ssg_suite/staging/ directory. Any external path or traversal
    attempt is rejected.
    Returns (real_staging_dir, error_message, http_status).
    """
    permanent_real = os.path.realpath(get_permanent_staging_dir(create=False))
    raw = str(candidate_dir or "").strip().strip('"').strip("'")
    if not raw:
        ensured = os.path.realpath(ensure_staging_folder_structure(permanent_real))
        return ensured, None, 200
    if "\x00" in raw:
        return None, "Invalid staging directory path.", 400
    if any(part == ".." for part in re.split(r"[\\/]+", raw)):
        return None, "Path traversal is not allowed in staging directory.", 403

    cand_real = os.path.realpath(os.path.abspath(os.path.expanduser(raw)))
    if not _is_path_within_root(permanent_real, cand_real) or os.path.normcase(cand_real) != os.path.normcase(permanent_real):
        return (
            None,
            "External staging paths are no longer supported. Staging is permanently locked to ComfyUI/user/ssg_suite/staging/.",
            403,
        )
    ensured = os.path.realpath(ensure_staging_folder_structure(permanent_real))
    return ensured, None, 200


def safe_delete_staging_files(staging_dir: str, file_paths: List[str]) -> Tuple[int, List[str]]:
    """
    Strictly deletes ONLY regular files located inside the jailed permanent
    user/ssg_suite/staging/ directory, never removing README_STAGING.txt or
    any directory/root outside staging_dir.
    """
    deleted = 0
    errors: List[str] = []
    norm_staging = os.path.realpath(staging_dir)
    readme_norm = os.path.normcase(os.path.realpath(os.path.join(norm_staging, STAGING_README_FILENAME)))

    for fp in file_paths:
        if not fp or "\x00" in fp:
            continue
        try:
            if os.path.islink(fp):
                errors.append(f"Refused to delete symlink inside staging: {os.path.basename(fp)}")
                continue
            norm_fp = os.path.realpath(fp)
            if os.path.normcase(norm_fp) == os.path.normcase(norm_staging):
                continue
            if os.path.normcase(norm_fp) == readme_norm:
                continue
            if not _is_path_within_root(norm_staging, norm_fp):
                errors.append(f"Refused to delete path outside staging root: {fp}")
                continue
            if os.path.isfile(norm_fp):
                os.remove(norm_fp)
                deleted += 1
        except OSError as exc:
            errors.append(f"Failed deleting staged file '{os.path.basename(fp)}': {exc}")
    return deleted, errors


def _save_converted_staging_png(converted_img: Image.Image, dest_dir: str, src_filename: str) -> str:
    raw_stem = os.path.splitext(os.path.basename(src_filename))[0]
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_stem).strip("_") or "pose"
    os.makedirs(dest_dir, exist_ok=True)
    candidate = os.path.join(dest_dir, f"{safe_stem}.png")
    if os.path.exists(candidate):
        suffix = 1
        while os.path.exists(os.path.join(dest_dir, f"{safe_stem}_{suffix}.png")):
            suffix += 1
        candidate = os.path.join(dest_dir, f"{safe_stem}_{suffix}.png")
    tmp_path = f"{candidate}.ssg_tmp.png"
    try:
        converted_img.save(tmp_path, format="PNG")
        with Image.open(tmp_path) as verify_im:
            if verify_im.mode != "RGBA" or verify_im.size != converted_img.size:
                raise ValueError(f"RGBA verification mismatch ({verify_im.mode}, {verify_im.size})")
        os.replace(tmp_path, candidate)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise
    return candidate


def convert_staging_to_user_poses(
    parent_dir: Optional[str] = None,
    dest_user_root: Optional[str] = None,
    delete_after: bool = False,
    max_dim: int = 1024,
    autocrop: bool = False,
) -> Dict[str, Any]:
    """
    Scans the permanent ComfyUI/user/ssg_suite/staging/{SFW,NSFW}/{dwpose,canny,lineart,depth}/
    folders, converts valid images into RGBA PNGs in ComfyUI/user/ssg_suite/poses/<tier>/<mod>/,
    and optionally deletes ONLY the processed raw files inside staging/ when errors == 0
    (keeping the permanent folder tree and README_STAGING.txt intact).
    """
    staging_dir, err, status_code = validate_permanent_staging_dir(parent_dir)
    if err or not staging_dir:
        return {
            "status": "error",
            "error": err or "Invalid staging directory.",
            "http_status": status_code,
            "processed": 0,
            "skipped": 0,
            "errors": 0,
            "deleted_staging": False,
            "deleted_files": 0,
        }

    target_root = ensure_user_pose_folder_structure(dest_user_root) if dest_user_root else ensure_user_pose_folder_structure()
    processed = 0
    skipped = 0
    errors = 0
    by_folder: Dict[str, Dict[str, Any]] = {}
    anomalies: List[str] = []
    processed_src_files: List[str] = []

    for tier in USER_POSE_TIERS:
        for mod in USER_STAGING_MODALITIES:
            src_sub = os.path.join(staging_dir, tier, mod)
            if not os.path.isdir(src_sub):
                continue
            folder_key = f"{tier}/{mod}"
            bucket = by_folder.setdefault(folder_key, {"processed": 0, "skipped": 0, "errors": 0, "actions": {}})
            dest_sub = os.path.join(target_root, tier, mod)
            for dirpath, dirnames, filenames in os.walk(src_sub):
                dirnames.sort()
                for fn in sorted(filenames):
                    if not fn.lower().endswith(_POSE_IMAGE_EXTS):
                        continue
                    raw_src_path = os.path.join(dirpath, fn)
                    src_path = os.path.realpath(raw_src_path)
                    if not _is_path_within_root(staging_dir, src_path):
                        skipped += 1
                        bucket["skipped"] += 1
                        anomalies.append(f"Skipped out-of-root file '{folder_key}/{fn}'.")
                        continue
                    rel_from_sub = os.path.relpath(dirpath, src_sub)
                    out_dir = dest_sub if rel_from_sub == "." else os.path.join(dest_sub, rel_from_sub)
                    try:
                        with Image.open(src_path) as raw_im:
                            orig_rgba = ImageOps.exif_transpose(raw_im).convert("RGBA")
                        converted_img, action = convert_pose_image_for_modality(
                            orig_rgba, modality=mod, autocrop=autocrop, max_dim=max_dim, allow_canny_fallback=False,
                        )
                        _save_converted_staging_png(converted_img, out_dir, fn)
                        processed += 1
                        bucket["processed"] += 1
                        bucket["actions"][action] = bucket["actions"].get(action, 0) + 1
                        if not os.path.islink(raw_src_path):
                            processed_src_files.append(raw_src_path)
                    except Exception as e:
                        errors += 1
                        bucket["errors"] += 1
                        anomalies.append(f"Error converting '{folder_key}/{fn}': {e}")

    deleted_files = 0
    if delete_after:
        if errors == 0:
            if processed_src_files:
                deleted_files, rm_errors = safe_delete_staging_files(staging_dir, processed_src_files)
                anomalies.extend(rm_errors)
        else:
            anomalies.append("Skipped deleting staged source files because conversion had errors.")

    return {
        "status": "success",
        "staging_dir": staging_dir,
        "user_poses_dir": target_root,
        "processed": processed,
        "skipped": skipped,
        "errors": errors,
        "deleted_staging": deleted_files > 0,
        "deleted_files": deleted_files,
        "by_folder": by_folder,
        "anomalies": anomalies,
    }
