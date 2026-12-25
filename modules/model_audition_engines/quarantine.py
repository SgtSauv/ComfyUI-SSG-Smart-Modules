# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/quarantine.py
# Status: Sidecar-Aware Asset Companion Discovery & Collision-Safe Quarantine Mover.
# ==========================================================================

from __future__ import annotations

import os
import shutil
from typing import Any, Callable, Dict, List, Optional, Tuple

from .constants import (
    QUARANTINE_COMPANION_SUFFIXES,
    QUARANTINE_DIR_NAME,
    _is_quarantined_rel_path,
    _normalize_rel_path,
)
from .discovery import _resolve_checkpoint_root_and_path


def find_asset_companion_files(asset_abs_path: str) -> List[str]:
    """
    Returns an asset file (checkpoint or LoRA) plus every attached companion/
    sidecar/preview file in the same directory sharing the exact same base stem.
    """
    if not asset_abs_path or not os.path.isfile(asset_abs_path):
        return []

    parent_dir = os.path.dirname(asset_abs_path)
    asset_name = os.path.basename(asset_abs_path)
    base_stem = os.path.splitext(asset_name)[0]
    stem_lower = base_stem.lower()
    asset_lower = asset_name.lower()

    matched_targets = {f"{stem_lower}{suf}" for suf in QUARANTINE_COMPANION_SUFFIXES}
    matched_targets.add(asset_lower)
    for extra_suf in (".metadata.json", ".civitai.info", ".json", ".txt", ".sha256", ".yaml"):
        matched_targets.add(f"{asset_lower}{extra_suf}")

    found: List[str] = []
    seen = set()
    try:
        entries = sorted(os.listdir(parent_dir))
    except OSError:
        entries = [asset_name]

    for fname in entries:
        full_p = os.path.join(parent_dir, fname)
        if not os.path.isfile(full_p):
            continue
        if fname.lower() in matched_targets:
            norm_k = os.path.normcase(os.path.abspath(full_p))
            if norm_k not in seen:
                seen.add(norm_k)
                found.append(full_p)
    return found


def find_checkpoint_companion_files(ckpt_abs_path: str) -> List[str]:
    return find_asset_companion_files(ckpt_abs_path)


def _resolve_non_colliding_dest(dest_dir: str, filename: str) -> str:
    """Computes a collision-safe destination path preserving multi-part sidecar suffixes."""
    target = os.path.join(dest_dir, filename)
    if not os.path.exists(target):
        return target

    fname_lower = filename.lower()
    matched_suffix = ""
    for suf in sorted(QUARANTINE_COMPANION_SUFFIXES, key=len, reverse=True):
        if fname_lower.endswith(suf):
            matched_suffix = filename[len(filename) - len(suf):]
            break
    if not matched_suffix:
        stem, matched_suffix = os.path.splitext(filename)
    else:
        stem = filename[: len(filename) - len(matched_suffix)]

    idx = 1
    while True:
        cand = os.path.join(dest_dir, f"{stem}_{idx}{matched_suffix}")
        if not os.path.exists(cand):
            return cand
        idx += 1


def quarantine_asset_files(
    rel_paths: List[str],
    resolve_fn: Callable[[str], Tuple[Optional[str], Optional[str]]],
    item_label: str = "Asset",
    result_key: str = "quarantined_models",
) -> Dict[str, Any]:
    """
    Shared quarantine mover: moves each asset + all matching sidecar/preview files
    into <asset_root>/_Quarantine/<relative_subfolder>/ without overwriting.
    """
    if not isinstance(rel_paths, list) or not rel_paths:
        return {
            "ok": False,
            "error": f"No {item_label.lower()}s provided for quarantine.",
            result_key: [],
            "moved_files_count": 0,
            "reclaimed_bytes": 0,
            "reclaimed_gb": 0.0,
            "details": [],
            "errors": [],
        }

    quarantined: List[str] = []
    moved_files_count = 0
    reclaimed_bytes = 0
    details: List[Dict[str, Any]] = []
    errors: List[str] = []
    seen_rel = set()

    for raw_rel in rel_paths:
        rel_path = _normalize_rel_path(raw_rel)
        if not rel_path or rel_path in seen_rel:
            continue
        seen_rel.add(rel_path)

        if _is_quarantined_rel_path(rel_path):
            errors.append(f"Already quarantined: {rel_path}")
            continue

        asset_root, asset_abs = resolve_fn(rel_path)
        if not asset_root or not asset_abs or not os.path.isfile(asset_abs):
            errors.append(f"{item_label} not found: {rel_path}")
            continue

        rel_subfolder = os.path.dirname(os.path.relpath(asset_abs, asset_root))
        if rel_subfolder in (".", ""):
            dest_dir = os.path.join(asset_root, QUARANTINE_DIR_NAME)
        else:
            dest_dir = os.path.join(asset_root, QUARANTINE_DIR_NAME, rel_subfolder)
        os.makedirs(dest_dir, exist_ok=True)

        companions = find_asset_companion_files(asset_abs)
        moved_for_asset: List[Dict[str, Any]] = []
        asset_bytes = 0

        for src_path in companions:
            try:
                fsize = int(os.path.getsize(src_path)) if os.path.isfile(src_path) else 0
                dest_path = _resolve_non_colliding_dest(dest_dir, os.path.basename(src_path))
                shutil.move(src_path, dest_path)
                moved_files_count += 1
                reclaimed_bytes += fsize
                asset_bytes += fsize
                moved_for_asset.append({"src": src_path, "dst": dest_path, "size_bytes": fsize})
            except Exception as exc:
                errors.append(f"Failed moving '{os.path.basename(src_path)}': {exc}")

        if moved_for_asset:
            quarantined.append(rel_path)
            details.append({
                "rel_path": rel_path,
                "dest_dir": dest_dir,
                "moved_count": len(moved_for_asset),
                "reclaimed_bytes": asset_bytes,
                "files": [os.path.basename(item["dst"]) for item in moved_for_asset],
            })

    return {
        "ok": len(quarantined) > 0 or len(errors) == 0,
        result_key: quarantined,
        "moved_files_count": moved_files_count,
        "reclaimed_bytes": reclaimed_bytes,
        "reclaimed_gb": round(reclaimed_bytes / float(1024 ** 3), 2),
        "details": details,
        "errors": errors,
    }


def quarantine_checkpoints(models: List[str]) -> Dict[str, Any]:
    return quarantine_asset_files(
        rel_paths=models,
        resolve_fn=_resolve_checkpoint_root_and_path,
        item_label="Checkpoint",
        result_key="quarantined_models",
    )
