# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/staging.py
# Status: Pose Staging Folder Provisioning, Native Directory Picker & Safe Batch Conversion for SSG Puppeteer.
# ==========================================================================

import os
import re
import shutil
from PIL import Image, ImageOps
from typing import Dict, Any, List, Optional

from .library import (
    STAGING_FOLDER_NAME,
    USER_POSE_TIERS,
    _POSE_IMAGE_EXTS,
    ensure_user_pose_folder_structure,
)
from .image_processing import convert_pose_image_for_modality

# ==============================================================================
# 1. STAGING FOLDER WORKFLOW HELPERS
# ==============================================================================

def create_staging_folder_tree(parent_dir: str) -> Dict[str, Any]:
    """Creates <parent_dir>/SSG_Pose_Staging/{SFW,NSFW}/{dwpose,canny,lineart,depth}/."""
    clean_parent = os.path.abspath(str(parent_dir or "").strip().strip('"').strip("'"))
    if not clean_parent or not os.path.isdir(clean_parent):
        return {"status": "error", "error": f"Parent directory does not exist: {parent_dir}"}
    staging_dir = os.path.join(clean_parent, STAGING_FOLDER_NAME)
    created: List[str] = []
    for tier in USER_POSE_TIERS:
        for mod in ("dwpose", "canny", "lineart", "depth"):
            os.makedirs(os.path.join(staging_dir, tier, mod), exist_ok=True)
            created.append(f"{tier}/{mod}")
    return {
        "status": "success",
        "parent_dir": clean_parent,
        "staging_dir": staging_dir,
        "subfolders": created,
    }


def pick_parent_directory_dialog(initial_dir: Optional[str] = None) -> Optional[str]:
    """Opens a native OS directory picker (local desktop execution)."""
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    try:
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        kwargs: Dict[str, Any] = {"title": "Select Parent Folder for SSG_Pose_Staging"}
        if initial_dir and os.path.isdir(initial_dir):
            kwargs["initialdir"] = initial_dir
        chosen = filedialog.askdirectory(**kwargs)
        return os.path.abspath(chosen) if chosen else None
    finally:
        try:
            root.destroy()
        except Exception:
            pass


def safe_delete_staging_folder(parent_dir: str, staging_dir: str) -> bool:
    """Strictly deletes ONLY the leaf SSG_Pose_Staging folder inside parent_dir."""
    if not parent_dir or not staging_dir:
        return False
    norm_parent = os.path.realpath(parent_dir)
    norm_staging = os.path.realpath(staging_dir)
    if not os.path.isdir(norm_staging):
        return False
    if os.path.basename(norm_staging) != STAGING_FOLDER_NAME:
        raise ValueError(f"Refusing to delete unexpected folder name: {norm_staging}")
    if os.path.normcase(os.path.dirname(norm_staging)) != os.path.normcase(norm_parent):
        raise ValueError(f"Refusing to delete folder outside chosen parent: {norm_staging}")
    if os.path.normcase(norm_staging) == os.path.normcase(norm_parent):
        raise ValueError("Refusing to delete the chosen parent directory.")
    if len(norm_staging) <= len(norm_parent):
        raise ValueError("Refusing to delete invalid staging path.")
    shutil.rmtree(norm_staging)
    return True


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
    parent_dir: str,
    dest_user_root: Optional[str] = None,
    delete_after: bool = False,
    max_dim: int = 1024,
    autocrop: bool = False,
) -> Dict[str, Any]:
    """
    Scans <parent_dir>/SSG_Pose_Staging/{SFW,NSFW}/{dwpose,canny,lineart,depth}/,
    converts valid images into RGBA PNGs in ComfyUI/user/ssg_suite/poses/<tier>/<mod>/,
    and optionally deletes ONLY SSG_Pose_Staging/ when errors == 0.
    """
    clean_parent = os.path.abspath(str(parent_dir or "").strip().strip('"').strip("'"))
    if not clean_parent or not os.path.isdir(clean_parent):
        return {
            "status": "error",
            "error": f"Staging parent directory does not exist: {parent_dir}",
            "processed": 0, "skipped": 0, "errors": 0, "deleted_staging": False,
        }
    staging_dir = os.path.join(clean_parent, STAGING_FOLDER_NAME)
    if not os.path.isdir(staging_dir):
        return {
            "status": "error",
            "error": f"Staging folder not found: {staging_dir}",
            "processed": 0, "skipped": 0, "errors": 0, "deleted_staging": False,
        }

    target_root = ensure_user_pose_folder_structure(dest_user_root) if dest_user_root else ensure_user_pose_folder_structure()
    processed = 0
    skipped = 0
    errors = 0
    by_folder: Dict[str, Dict[str, Any]] = {}
    anomalies: List[str] = []

    for tier in USER_POSE_TIERS:
        for mod in ("dwpose", "canny", "lineart", "depth"):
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
                    src_path = os.path.join(dirpath, fn)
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
                    except Exception as e:
                        errors += 1
                        bucket["errors"] += 1
                        anomalies.append(f"Error converting '{folder_key}/{fn}': {e}")

    deleted_staging = False
    if delete_after:
        if errors == 0:
            try:
                deleted_staging = safe_delete_staging_folder(clean_parent, staging_dir)
            except Exception as rm_err:
                anomalies.append(f"Failed deleting staging folder: {rm_err}")
        else:
            anomalies.append("Skipped deleting SSG_Pose_Staging because conversion had errors.")

    return {
        "status": "success",
        "parent_dir": clean_parent,
        "staging_dir": staging_dir,
        "user_poses_dir": target_root,
        "processed": processed,
        "skipped": skipped,
        "errors": errors,
        "deleted_staging": deleted_staging,
        "by_folder": by_folder,
        "anomalies": anomalies,
    }
