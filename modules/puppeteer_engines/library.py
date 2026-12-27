# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/library.py
# Status: Shared Dependency Bindings, Dual Pose Library Discovery, Search, Path Resolution & Thumbnail Rendering for SSG Puppeteer.
# ==========================================================================

import io
import os
import re
import numpy as np
from PIL import Image
from typing import Dict, Any, List, Optional, Tuple

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import folder_paths
except ImportError:
    folder_paths = None
try:
    import comfy.controlnet
    import comfy.utils
    import comfy.model_management as mm
except ImportError:
    comfy = None
    mm = None
try:
    import nodes
except ImportError:
    nodes = None
try:
    from server import PromptServer
except ImportError:
    PromptServer = None
from aiohttp import web

from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_controlnet_spec,
    ModelFamilySpec,
    ControlNetSpec,
)
from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    get_user_ssg_dir,
    parse_bus_lane,
    update_bus_lane,
)
from ssg_puppeteer_memory import (
    get_puppeteer_thumb_cache_dir,
    get_or_render_pose_thumbnail_bytes,
    match_union_controlnets_for_family,
    is_controlnet_compatible_with_family,
    resolve_puppeteer_controlnet,
    save_puppeteer_controlnet_memory,
)

# ==============================================================================
# 1. DUAL POSE LIBRARY, ASSET DISCOVERY & SAFE PATH RESOLUTION
# ==============================================================================

_cur_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_suite_root = os.path.dirname(_cur_dir)
BUILTIN_POSES_DIR = os.path.join(_suite_root, "data", "assets", "poses")
LEGACY_BUILTIN_POSES_DIR = os.path.join(_suite_root, "data", "poses")

USER_POSE_TIERS = ("SFW", "NSFW")
USER_POSE_MODALITIES = ("dwpose", "depth", "canny", "lineart")
USER_STAGING_MODALITIES = ("dwpose", "canny", "lineart", "depth")
STAGING_FOLDER_NAME = "staging"
STAGING_README_FILENAME = "README_STAGING.txt"

STAGING_README_TEXT = """SSG PUPPETEER - PERMANENT POSE STAGING FOLDER
=============================================

Permanent staging root: ComfyUI/user/ssg_suite/staging/

1. HOW TO USE
Drop raw .png / .jpg / .webp pose or control map images into the matching
subfolder for their rating and modality:

  SFW/dwpose/    NSFW/dwpose/    (DWPose / OpenPose skeletons)
  SFW/canny/     NSFW/canny/     (Canny edge maps)
  SFW/lineart/   NSFW/lineart/   (Lineart sketches)
  SFW/depth/     NSFW/depth/     (Depth grayscale silhouettes)

Raw maps in the 768px-1536px range work best (outputs are capped at 1024px).
Open Puppeteer's Studio modal and click "Convert" in the right-rail
Conversion card. Converted RGBA PNGs are saved into the live library at:
  ComfyUI/user/ssg_suite/poses/<SFW|NSFW>/<modality>/

2. OPTIONAL: "Delete after conversion finishes"
When checked, Puppeteer deletes the processed raw image files from this
staging folder after conversion completes with zero errors.
- Deletion is strictly locked inside this staging folder only.
- The SFW/NSFW/modality folders and this README_STAGING.txt stay intact.
- If any file fails to convert, deletion is skipped so nothing is lost.

3. HONEST EXPECTATIONS
Automatic conversion is best-effort. Clean, high-contrast maps on solid
black or white backgrounds convert best. Busy backgrounds, soft gradients,
low-res images (<512px), or noisy photos convert poorly — and some source
images will not convert properly with automatic processing at all.

4. MANUAL FALLBACK GUIDE
If an image fails automatic conversion, open it in an image editor
(Photoshop, GIMP, Krita, Photopea, etc.) and manually mask, clean up, or
paint/trace the map:
- DWPose: Colored skeleton lines on pure black (#000000) or transparent bg.
- Canny: Crisp white edges on pure black (#000000) or transparent bg.
- Lineart: High-contrast clean lines with stray noise erased.
- Depth: Grayscale silhouette (bright = close, dark = far) on black/alpha.

Export as PNG and drop it into the matching staging folder (then click
Convert), or directly into ComfyUI/user/ssg_suite/poses/<SFW|NSFW>/<mod>/
if it is already clean RGBA.
"""


def _get_user_poses_dir(create: bool = False) -> str:
    path = os.path.join(get_user_ssg_dir(), "poses")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def get_permanent_staging_dir(create: bool = False) -> str:
    """Returns the permanent Puppeteer staging root: ComfyUI/user/ssg_suite/staging/."""
    path = os.path.join(get_user_ssg_dir(), STAGING_FOLDER_NAME)
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def ensure_staging_folder_structure(staging_dir: Optional[str] = None) -> str:
    """
    Ensures the permanent staging folder tree and README_STAGING.txt exist
    (idempotent; never overwrites an existing README_STAGING.txt or user files).
    """
    root = staging_dir or get_permanent_staging_dir(create=True)
    os.makedirs(root, exist_ok=True)
    for tier in USER_POSE_TIERS:
        for mod in USER_STAGING_MODALITIES:
            os.makedirs(os.path.join(root, tier, mod), exist_ok=True)
    readme_path = os.path.join(root, STAGING_README_FILENAME)
    if not os.path.exists(readme_path):
        try:
            with open(readme_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(STAGING_README_TEXT)
        except OSError:
            pass
    return root


def ensure_user_pose_folder_structure(base_dir: Optional[str] = None) -> str:
    """
    Ensures ComfyUI's user poses/ directory, its pre-built SFW/NSFW modality
    subfolders, and (when using the default user root) the permanent
    user/ssg_suite/staging/ folder tree + README_STAGING.txt exist.
    Strictly additive; never deletes or overwrites user data.
    """
    root = base_dir or _get_user_poses_dir(create=True)
    os.makedirs(root, exist_ok=True)
    for tier in USER_POSE_TIERS:
        for mod in USER_POSE_MODALITIES:
            os.makedirs(os.path.join(root, tier, mod), exist_ok=True)
    if base_dir is None:
        ensure_staging_folder_structure()
    return root


def _get_user_puppeteer_stacks_dir(create: bool = False) -> str:
    path = os.path.join(get_user_ssg_dir(), "stacks", "puppeteer")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


try:
    USER_POSES_DIR = ensure_user_pose_folder_structure()
except Exception:
    USER_POSES_DIR = _get_user_poses_dir(create=False)
try:
    USER_STAGING_DIR = ensure_staging_folder_structure()
except Exception:
    USER_STAGING_DIR = get_permanent_staging_dir(create=False)
USER_PUPPETEER_STACKS_DIR = _get_user_puppeteer_stacks_dir(create=False)

KNOWN_POSE_MODALITIES = (
    "dwpose",
    "openpose",
    "pose",
    "depth",
    "canny",
    "lineart",
    "softedge",
    "scribble",
    "normal",
    "segment",
    "tile",
)

_MODALITY_DISPLAY_NAMES = {
    "dwpose": "DWPose",
    "openpose": "OpenPose",
    "pose": "Pose",
    "depth": "Depth",
    "canny": "Canny",
    "lineart": "LineArt",
    "softedge": "SoftEdge",
    "scribble": "Scribble",
    "normal": "Normal",
    "segment": "Segment",
    "tile": "Tile",
}

_MODALITY_SORT_ORDER = {m: idx for idx, m in enumerate(KNOWN_POSE_MODALITIES)}

_MODALITY_DEFAULT_STRENGTHS = {
    "dwpose": 0.90,
    "openpose": 0.90,
    "pose": 0.90,
    "depth": 0.75,
    "canny": 0.65,
    "lineart": 0.65,
    "softedge": 0.70,
    "scribble": 0.70,
    "normal": 0.70,
    "segment": 0.70,
    "tile": 0.65,
}

# Matches ComfyUI's comfy.cldm.control_types.UNION_CONTROLNET_TYPES indices
_MODALITY_TO_UNION_TYPE_ID = {
    "openpose": 0,
    "dwpose": 0,
    "pose": 0,
    "depth": 1,
    "softedge": 2,
    "scribble": 2,
    "hed": 2,
    "pidi": 2,
    "ted": 2,
    "canny": 3,
    "lineart": 3,
    "anime_lineart": 3,
    "mlsd": 3,
    "normal": 4,
    "segment": 5,
    "tile": 6,
    "repaint": 7,
}

_POSE_STEM_SUFFIX_RE = re.compile(
    r"(?:__|_|-)(?:bone_structure|anime_lineart|openpose|dwpose|softedge|scribble|lineart|canny|depth|normal|segment|tile|pose)(?:_(\d+))?$",
    re.IGNORECASE,
)

_POSE_IMAGE_EXTS = (".png", ".webp", ".jpg", ".jpeg")
_DEPTH_TO_ZINDEX = {"BG": 10, "MG": 20, "FG": 30}


def _normalize_segment(segment: str) -> str:
    return re.sub(r"\s+", "_", str(segment or "").strip()).strip("/")


def _format_display_category(category: str) -> str:
    raw = str(category or "").strip()
    low = raw.lower()
    if low in _MODALITY_DISPLAY_NAMES:
        return _MODALITY_DISPLAY_NAMES[low]
    formatted = raw.replace("_", " ").replace("-", " ").strip().title()
    formatted = re.sub(r"\bSfw\b", "SFW", formatted)
    formatted = re.sub(r"\bNsfw\b", "NSFW", formatted)
    formatted = re.sub(r"\bDwpose\b", "DWPose", formatted)
    formatted = re.sub(r"\bOpenpose\b", "OpenPose", formatted)
    formatted = re.sub(r"\bLineart\b", "LineArt", formatted)
    formatted = re.sub(r"\bSoftedge\b", "SoftEdge", formatted)
    return formatted or "General"


def _extract_pose_stem(filename: str) -> str:
    """
    Normalizes a pose filename into a modality-independent stem so matching
    canny / depth / dwpose / lineart files group reliably into sibling sets.
    Trailing variant indices after modality markers (e.g. __Canny_3, __Depth_3,
    __OpenPose_3) are preserved as _3 so distinct variants never collide.
    """
    base = os.path.splitext(os.path.basename(str(filename or "")))[0].strip()
    if not base:
        return ""

    def _repl(match: re.Match) -> str:
        variant = match.group(1)
        return f"_{variant}" if variant else ""

    stripped = _POSE_STEM_SUFFIX_RE.sub(_repl, base)
    norm = re.sub(r"\s+", "_", stripped).strip("_- ").lower()
    return norm or base.lower()


_DEPTH_MULTI_SAFE_CACHE: Dict[Tuple[str, int, int], bool] = {}


def _is_depth_asset_multi_safe(file_path: str) -> bool:
    """
    Returns True if the Depth asset's outer border contains any transparent
    pixel (alpha < 255), indicating a flood-filled background safe for
    multi-pose compositing. Never modifies any file on disk.
    """
    try:
        abs_path = os.path.abspath(file_path)
        st = os.stat(abs_path)
        cache_key = (abs_path, int(st.st_mtime_ns), int(st.st_size))
        cached = _DEPTH_MULTI_SAFE_CACHE.get(cache_key)
        if cached is not None:
            return cached

        with Image.open(abs_path) as img:
            if img.mode not in ("RGBA", "LA", "PA") and "transparency" not in img.info:
                result = False
            else:
                alpha_img = img.convert("RGBA").getchannel("A")
                alpha = np.array(alpha_img, dtype=np.uint8)
                h, w = alpha.shape
                if h == 0 or w == 0:
                    result = True
                else:
                    has_border_alpha = bool(
                        np.any(alpha[0, :] < 255)
                        or np.any(alpha[h - 1, :] < 255)
                        or np.any(alpha[:, 0] < 255)
                        or np.any(alpha[:, w - 1] < 255)
                    )
                    result = has_border_alpha

        _DEPTH_MULTI_SAFE_CACHE[cache_key] = result
        return result
    except Exception:
        return True


def _parse_pose_rel_path(rel_path: str, source_label: str) -> Dict[str, Any]:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    raw_parts = [p for p in clean.split("/") if p]
    folder_parts = [_normalize_segment(p) for p in raw_parts[:-1] if _normalize_segment(p)]
    filename = raw_parts[-1] if raw_parts else ""

    if folder_parts:
        tier = folder_parts[0]
        category = folder_parts[-1].lower()
    else:
        tier = "custom" if source_label == "user" else "general"
        category = "custom" if source_label == "user" else "general"

    modality = ""
    for seg in folder_parts:
        seg_low = seg.lower()
        if seg_low in KNOWN_POSE_MODALITIES:
            modality = seg_low
            break

    is_nsfw = any("nsfw" in seg.lower() for seg in folder_parts) or ("nsfw" in filename.lower())
    pose_stem = _extract_pose_stem(filename)
    stem_label = re.sub(r"\s+", " ", os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").strip())

    return {
        "name": clean,
        "source": source_label,
        "tier": tier,
        "modality": modality,
        "folder_tags": folder_parts,
        "category": category,
        "display_category": _format_display_category(category),
        "is_nsfw": is_nsfw,
        "pose_stem": pose_stem,
        "siblings": {},
        "label": stem_label or filename,
        "multi_safe": True,
    }


def _list_pose_assets() -> List[Dict[str, Any]]:
    assets: List[Dict[str, Any]] = []
    seen = set()
    user_poses_dir = _get_user_poses_dir(create=False)
    scan_roots = (
        ("user", user_poses_dir),
        ("builtin", BUILTIN_POSES_DIR),
        ("builtin", LEGACY_BUILTIN_POSES_DIR),
    )
    for source_label, root_dir in scan_roots:
        if not root_dir or not os.path.isdir(root_dir):
            continue
        for dirpath, dirnames, filenames in os.walk(root_dir):
            dirnames.sort()
            for fn in sorted(filenames):
                if not fn.lower().endswith(_POSE_IMAGE_EXTS):
                    continue
                full_path = os.path.join(dirpath, fn)
                rel = os.path.relpath(full_path, root_dir).replace("\\", "/")
                dedup_key = (source_label, rel.lower())
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)
                asset = _parse_pose_rel_path(rel, source_label)
                if str(asset.get("modality") or "").lower() == "depth":
                    asset["multi_safe"] = _is_depth_asset_multi_safe(full_path)
                assets.append(asset)

    # Populate sibling maps for poses sharing (source, tier, category, pose_stem)
    groups: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = {}
    for asset in assets:
        stem = asset.get("pose_stem") or ""
        mod = asset.get("modality") or ""
        if not stem or not mod:
            continue
        gkey = (
            str(asset.get("source") or "").lower(),
            str(asset.get("tier") or "").lower(),
            str(asset.get("category") or "").lower(),
            stem,
        )
        groups.setdefault(gkey, []).append(asset)

    for group_items in groups.values():
        if len(group_items) < 2:
            continue
        mod_to_path: Dict[str, str] = {}
        for item in group_items:
            m = item.get("modality") or ""
            if m and m not in mod_to_path:
                mod_to_path[m] = item["name"]
        ordered_mods = sorted(mod_to_path.keys(), key=lambda m: (_MODALITY_SORT_ORDER.get(m, 99), m))
        for item in group_items:
            own_mod = item.get("modality") or ""
            item["siblings"] = {m: mod_to_path[m] for m in ordered_mods if m != own_mod}

    return assets


def _build_pose_tiers(assets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    tier_map: Dict[str, Dict[str, Any]] = {}
    for asset in assets:
        raw_tier = str(asset.get("tier") or "").strip()
        tid = raw_tier.lower()
        if not tid:
            continue
        is_nsfw = bool(asset.get("is_nsfw") or "nsfw" in tid)
        entry = tier_map.get(tid)
        if entry is None:
            tier_map[tid] = {
                "id": tid,
                "name": raw_tier,
                "label": _format_display_category(raw_tier),
                "is_nsfw": bool("nsfw" in tid),
                "count": 1,
                "_nsfw_count": 1 if is_nsfw else 0,
            }
        else:
            entry["count"] += 1
            if is_nsfw:
                entry["_nsfw_count"] += 1

    tiers: List[Dict[str, Any]] = []
    for entry in tier_map.values():
        is_nsfw = bool(entry["is_nsfw"] or entry["_nsfw_count"] == entry["count"])
        tiers.append({
            "id": entry["id"],
            "name": entry["name"],
            "label": entry["label"],
            "is_nsfw": is_nsfw,
            "count": entry["count"],
        })
    tiers.sort(key=lambda t: (0 if t["id"] == "sfw" else (2 if t["is_nsfw"] else 1), t["label"].lower()))
    return tiers


def _build_pose_modalities(assets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    mod_map: Dict[str, int] = {}
    for asset in assets:
        mod = str(asset.get("modality") or "").strip().lower()
        if not mod:
            continue
        mod_map[mod] = mod_map.get(mod, 0) + 1

    modalities = [
        {
            "id": m,
            "label": _format_display_category(m),
            "count": cnt,
            "default_strength": _MODALITY_DEFAULT_STRENGTHS.get(m, 0.75),
        }
        for m, cnt in mod_map.items()
    ]
    modalities.sort(key=lambda m: (_MODALITY_SORT_ORDER.get(m["id"], 99), m["label"].lower()))
    return modalities


def _build_pose_categories(assets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cat_map: Dict[str, Dict[str, Any]] = {}
    for asset in assets:
        cid = str(asset.get("category") or "").strip().lower()
        if not cid:
            continue
        asset_nsfw = bool(asset.get("is_nsfw", "nsfw" in cid))
        asset_tier = str(asset.get("tier") or "").strip().lower()
        entry = cat_map.get(cid)
        if entry is None:
            cat_map[cid] = {
                "id": cid,
                "label": str(asset.get("display_category") or _format_display_category(cid)),
                "is_nsfw": bool("nsfw" in cid),
                "count": 1,
                "_nsfw_count": 1 if asset_nsfw else 0,
                "_tiers": {asset_tier} if asset_tier else set(),
            }
        else:
            entry["count"] += 1
            if asset_nsfw:
                entry["_nsfw_count"] += 1
            if asset_tier:
                entry["_tiers"].add(asset_tier)

    categories: List[Dict[str, Any]] = []
    for entry in cat_map.values():
        is_nsfw = bool(entry["is_nsfw"] or entry["_nsfw_count"] == entry["count"])
        categories.append({
            "id": entry["id"],
            "label": entry["label"],
            "is_nsfw": is_nsfw,
            "count": entry["count"],
            "tiers": sorted(entry["_tiers"]),
        })
    categories.sort(key=lambda c: (c["is_nsfw"], c["label"].lower(), c["id"]))
    return categories


def _segment_matches_term(segment: str, term: str) -> bool:
    """
    Matches a single query token against a normalized folder/modality segment.
    Spaces and underscores are treated interchangeably.
    """
    seg_low = str(segment or "").strip().lower()
    t = str(term or "").strip().lower()
    if not seg_low or not t:
        return False
    seg_spaced = re.sub(r"[_\-\s]+", " ", seg_low).strip()
    t_spaced = re.sub(r"[_\-\s]+", " ", t).strip()
    if seg_low == t or seg_spaced == t_spaced:
        return True
    seg_words = [w for w in re.split(r"[_\-\s]+", seg_low) if w]
    if t in seg_words:
        return True
    if len(t) >= 3 and (seg_low.startswith(t) or any(w.startswith(t) for w in seg_words)):
        return True
    return False


def _asset_folder_segments_excluding_tier(asset: Dict[str, Any]) -> List[str]:
    tags = [str(s) for s in (asset.get("folder_tags") or []) if str(s).strip()]
    tier_low = str(asset.get("tier") or "").strip().lower()
    if tags and tags[0].strip().lower() == tier_low:
        nested = tags[1:]
    else:
        nested = list(tags)
    mod = str(asset.get("modality") or "").strip()
    cat = str(asset.get("category") or "").strip()
    seen = {s.lower() for s in nested}
    if mod and mod.lower() not in seen:
        nested.append(mod)
        seen.add(mod.lower())
    if cat and cat.lower() != tier_low and cat.lower() not in seen:
        nested.append(cat)
    return nested


def search_pose_assets(assets: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    """
    Top-Down 3-Level Waterfall Search:
      Level 1 — Tier (SFW / NSFW / backgrounds / any top-level folder):
        If any term matches a tier name, strictly lock results to that tier branch.
      Level 2 — Nested Folders & Modalities (folder_tags / modality / category):
        For each remaining term, if it matches a folder/modality segment in the
        current pool, strictly lock results to matching folders (no filename pollution).
      Level 3 — Filenames (label / basename / pose_stem):
        Fallback for remaining terms that did not match a tier or folder segment.
    """
    raw_q = str(query or "").strip()
    if not raw_q:
        return list(assets)

    terms = [t.strip().lower() for t in re.split(r"\s+", raw_q) if t.strip()]
    if not terms:
        return list(assets)

    pool = list(assets)

    # Level 1 — Tier Lock
    known_tiers = {
        str(a.get("tier") or "").strip().lower()
        for a in pool
        if str(a.get("tier") or "").strip()
    }
    tier_terms: List[str] = []
    remaining_after_l1: List[str] = []
    for t in terms:
        t_spaced = re.sub(r"[_\-\s]+", " ", t)
        matched_tiers = {
            kt for kt in known_tiers
            if kt == t or re.sub(r"[_\-\s]+", " ", kt) == t_spaced
        }
        if matched_tiers:
            tier_terms.extend(matched_tiers)
        else:
            remaining_after_l1.append(t)

    if tier_terms:
        allowed_tiers = set(tier_terms)
        pool = [a for a in pool if str(a.get("tier") or "").strip().lower() in allowed_tiers]

    # Level 2 — Nested Folders / Modalities Lock
    remaining_after_l2: List[str] = []
    for t in remaining_after_l1:
        folder_matches = [
            a for a in pool
            if any(_segment_matches_term(seg, t) for seg in _asset_folder_segments_excluding_tier(a))
        ]
        if folder_matches:
            pool = folder_matches
        else:
            remaining_after_l2.append(t)

    # Level 3 — Filename / Label / Pose Stem Fallback
    for t in remaining_after_l2:
        t_spaced = re.sub(r"[_\-\s]+", " ", t).strip()
        next_pool = []
        for a in pool:
            basename = os.path.splitext(os.path.basename(str(a.get("name") or "")))[0].lower()
            label = str(a.get("label") or "").lower()
            stem = str(a.get("pose_stem") or "").lower()
            haystack = " ".join([
                basename,
                re.sub(r"[_\-]+", " ", basename),
                label,
                stem,
                re.sub(r"[_\-]+", " ", stem),
            ])
            if t in haystack or (t_spaced and t_spaced in haystack):
                next_pool.append(a)
        pool = next_pool

    return pool


def _safe_join_under(root_dir: str, rel_path: str) -> Optional[str]:
    if not root_dir or not rel_path:
        return None
    clean = str(rel_path).replace("\\", "/").lstrip("/")
    if not clean or ".." in clean.split("/"):
        return None
    root_real = os.path.realpath(root_dir)
    cand_real = os.path.realpath(os.path.join(root_real, clean))
    try:
        if os.path.commonpath([root_real, cand_real]) != root_real:
            return None
    except ValueError:
        return None
    return cand_real if os.path.isfile(cand_real) else None


def _resolve_pose_path(pose_name: str, source: Optional[str] = None) -> Optional[str]:
    if not pose_name or str(pose_name).strip() in ("None", ""):
        return None
    clean = str(pose_name).replace("\\", "/").lstrip("/")
    src = str(source or "").strip().lower()
    user_poses_dir = _get_user_poses_dir(create=False)
    if src == "user":
        search_order = (user_poses_dir,)
    elif src == "builtin":
        search_order = (BUILTIN_POSES_DIR, LEGACY_BUILTIN_POSES_DIR)
    else:
        search_order = (user_poses_dir, BUILTIN_POSES_DIR, LEGACY_BUILTIN_POSES_DIR)

    for root_dir in search_order:
        hit = _safe_join_under(root_dir, clean)
        if hit:
            return hit
    return None


def _resolve_controlnet_path(cn_filename: str) -> Optional[str]:
    if not cn_filename or cn_filename in ("None", ""):
        return None
    clean = cn_filename.replace("\\", "/").lstrip("/")
    p = folder_paths.get_full_path("controlnet", clean)
    if p and os.path.exists(p):
        return p
    base = os.path.basename(clean)
    p = folder_paths.get_full_path("controlnet", base)
    if p and os.path.exists(p):
        return p
    return None


def render_pose_thumbnail_bytes(pose_path: str, size: int = 160) -> bytes:
    tile = 10
    bg_arr = np.empty((size, size, 4), dtype=np.uint8)
    yy, xx = np.indices((size, size))
    checker = ((xx // tile) + (yy // tile)) % 2 == 0
    bg_arr[checker] = (20, 25, 35, 255)
    bg_arr[~checker] = (30, 38, 52, 255)
    bg = Image.fromarray(bg_arr, mode="RGBA")

    src = Image.open(pose_path).convert("RGBA")
    pw, ph = src.size
    if pw > 0 and ph > 0:
        inner = max(1, size - 12)
        scale = min(inner / float(pw), inner / float(ph))
        nw = max(1, int(round(pw * scale)))
        nh = max(1, int(round(ph * scale)))
        resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
        bg.alpha_composite(resized, dest=((size - nw) // 2, (size - nh) // 2))

    buf = io.BytesIO()
    bg.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()
