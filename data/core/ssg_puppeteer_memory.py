# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_puppeteer_memory.py
# Status: 3-Tier Per-Model ControlNet Memory (Option A: checkpoint name only),
#         Family-Strict ControlNet Compatibility Matching, and Persistent
#         160x160 PNG Thumbnail Disk Cache for SSG Puppeteer.
# ==========================================================================

import glob
import hashlib
import json
import os
import re
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from ssg_prompt_core import (
    get_user_ssg_dir,
    load_module_defaults,
    save_module_defaults,
)

_PUP_MEMORY_LOCK = threading.RLock()
_NON_FAMILY_KEYS = ("", "auto", "unfiltered", "all", "none", "unknown")

# Bare generic filenames shared across unrelated repos in ssg_model_matrix.py
_GENERIC_CN_BASENAMES = {
    "diffusion_pytorch_model.safetensors",
    "diffusion_pytorch_model",
    "model.safetensors",
    "model",
}

# Family compatibility groups and filename marker regexes
_FAMILY_GROUP_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ("flux", re.compile(r"(?:^|[_\-\s/\\.])(flux|chroma)(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("z_image", re.compile(r"(?:z[_\-\s]?image|zimage)", re.IGNORECASE)),
    ("qwen", re.compile(r"(?:^|[_\-\s/\\.])qwen(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("sd35", re.compile(r"(?:sd[_\-\s]?3\.?5|sd35|sd3(?:$|[_\-\s/\\.]))", re.IGNORECASE)),
    ("sd15", re.compile(r"(?:sd[_\-\s]?1\.?5|sd15|control_v11|v11p_sd15)", re.IGNORECASE)),
    ("sdxl", re.compile(r"(?:sd[_\-\s]?xl|sdxl|promax|pony|pdxl|illustrious|noobai|noob[_\-\s]?xl|xl[_\-\s])", re.IGNORECASE)),
    ("anima", re.compile(r"(?:^|[_\-\s/\\.])anima(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("hunyuan", re.compile(r"(?:hunyuan|hy[_\-\s]?dit)", re.IGNORECASE)),
    ("lumina", re.compile(r"(?:lumina)", re.IGNORECASE)),
    ("sana", re.compile(r"(?:^|[_\-\s/\\.])sana(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("krea", re.compile(r"(?:^|[_\-\s/\\.])krea(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("wan", re.compile(r"(?:^|[_\-\s/\\.])wan(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
    ("ltx", re.compile(r"(?:^|[_\-\s/\\.])ltx(?:$|[_\-\s/\\.\d])", re.IGNORECASE)),
)


def _normalize_family_key(raw_family: str) -> str:
    return str(raw_family or "").strip().lower()


def _normalize_model_key(model_name: str) -> str:
    clean = str(model_name or "").replace("\\", "/").strip()
    if clean.lower() in ("", "none", "null", "undefined"):
        return ""
    return clean


def _get_family_group(family_key: str) -> str:
    fam = _normalize_family_key(family_key)
    if not fam or fam in _NON_FAMILY_KEYS:
        return ""
    if any(k in fam for k in ("sdxl", "pony", "illustrious", "noob", "pdxl")):
        return "sdxl"
    if fam in ("sd15", "sd1.5", "sd_15") or fam.startswith("sd15"):
        return "sd15"
    if "sd35" in fam or "sd3.5" in fam or fam.startswith("sd3"):
        return "sd35"
    if "flux" in fam or "chroma" in fam:
        return "flux"
    if "z_image" in fam or "zimage" in fam:
        return "z_image"
    if "qwen" in fam:
        return "qwen"
    for key in ("anima", "hunyuan", "lumina", "sana", "krea"):
        if key in fam:
            return key
    for prefix in ("wan", "ltx"):
        if fam.startswith(prefix):
            return prefix
    return fam


def _detect_cn_family_groups(cn_filename: str) -> List[str]:
    low = str(cn_filename or "").replace("\\", "/").lower()
    if not low:
        return []
    return [group for group, rx in _FAMILY_GROUP_PATTERNS if rx.search(low)]


def _matches_specific_hint(cn_filename: str, hints: List[str]) -> bool:
    low = str(cn_filename or "").replace("\\", "/").lower()
    base = os.path.basename(low)
    for raw_h in hints or ():
        h = str(raw_h or "").strip().lower()
        if not h or h in _GENERIC_CN_BASENAMES:
            continue
        stem = h[:-12] if h.endswith(".safetensors") else h
        if not stem or stem in _GENERIC_CN_BASENAMES:
            continue
        if base == h or low.endswith("/" + h) or stem in low:
            return True
    return False


def match_union_controlnets_for_family(
    family_key: str,
    cn_spec: Any,
    installed_cn: List[str],
) -> List[str]:
    """
    Returns installed Union ControlNets strictly compatible with `family_key`.
    Prevents cross-family leakage (e.g. SDXL Union matching Flux/SD3.5/Z-Image/Qwen).
    """
    fam = _normalize_family_key(family_key)
    if fam in ("unfiltered", "all", "") or cn_spec is None:
        return []
    if not getattr(cn_spec, "union_compatible", False):
        return []

    target_group = _get_family_group(fam)
    union_hints = [str(h) for h in (getattr(cn_spec, "union_filenames", ()) or ())]
    matched: List[str] = []

    for fn in installed_cn or ():
        low = str(fn or "").replace("\\", "/").lower()
        if _matches_specific_hint(low, union_hints):
            cn_groups = _detect_cn_family_groups(low)
            if not cn_groups or not target_group or target_group in cn_groups:
                matched.append(fn)
                continue
        if "union" in low or "promax" in low:
            cn_groups = _detect_cn_family_groups(low)
            if target_group and cn_groups:
                if target_group in cn_groups:
                    matched.append(fn)
            elif target_group == "sdxl" and not cn_groups:
                matched.append(fn)
    return matched


def is_controlnet_compatible_with_family(
    family_key: str,
    cn_spec: Any,
    cn_filename: str,
    matched_union: Optional[List[str]] = None,
) -> bool:
    """
    Checks whether `cn_filename` is compatible with `family_key`.
    Explicit foreign-architecture markers (e.g., SDXL Union on Flux/SD3.5) return False.
    """
    clean_cn = str(cn_filename or "").strip()
    if not clean_cn:
        return False
    fam = _normalize_family_key(family_key)
    if fam in ("unfiltered", "all", ""):
        return True
    if cn_spec is not None and not getattr(cn_spec, "supported", True):
        return False

    if matched_union:
        matched_low = {str(x).replace("\\", "/").lower() for x in matched_union}
        if clean_cn.replace("\\", "/").lower() in matched_low:
            return True

    if cn_spec is not None:
        union_hints = [str(h) for h in (getattr(cn_spec, "union_filenames", ()) or ())]
        if getattr(cn_spec, "union_compatible", False) and _matches_specific_hint(clean_cn, union_hints):
            cn_groups = _detect_cn_family_groups(clean_cn)
            target_group = _get_family_group(fam)
            if not cn_groups or not target_group or target_group in cn_groups:
                return True
        disc_map = getattr(cn_spec, "discrete_filenames", None) or {}
        disc_hints: List[str] = []
        for items in disc_map.values():
            if isinstance(items, (list, tuple)):
                disc_hints.extend(str(x) for x in items)
        if disc_hints and _matches_specific_hint(clean_cn, disc_hints):
            return True

    target_group = _get_family_group(fam)
    cn_groups = _detect_cn_family_groups(clean_cn)
    if cn_groups and target_group:
        return target_group in cn_groups
    return True


def _get_pairings_path() -> str:
    return os.path.join(get_user_ssg_dir(), "telemetry", "model_pairings.json")


def _read_pairings_dict() -> Dict[str, Any]:
    path = _get_pairings_path()
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Puppeteer Memory] Warning reading model_pairings.json: {e}")
    return {}


def _write_pairings_dict(data: Dict[str, Any]) -> bool:
    path = _get_pairings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp_path = f"{path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, path)
        return True
    except Exception as e:
        print(f"[SSG Puppeteer Memory] Warning writing model_pairings.json: {e}")
        return False


def _find_installed_canonical(candidate: str, installed_cn: List[str]) -> str:
    want = str(candidate or "").replace("\\", "/").strip()
    if not want:
        return ""
    want_low = want.lower()
    want_base_low = os.path.basename(want_low)
    for fn in installed_cn or ():
        norm = str(fn or "").replace("\\", "/")
        if norm.lower() == want_low:
            return fn
    for fn in installed_cn or ():
        norm = str(fn or "").replace("\\", "/")
        if os.path.basename(norm.lower()) == want_base_low:
            return fn
    return ""

def load_puppeteer_model_pairing(model_name: str) -> str:
    clean_key = _normalize_model_key(model_name)
    if not clean_key:
        return ""
    base_key = os.path.basename(clean_key)
    with _PUP_MEMORY_LOCK:
        data = _read_pairings_dict()
    rec = data.get(clean_key)
    if not isinstance(rec, dict) and base_key != clean_key:
        rec = data.get(base_key)
    if not isinstance(rec, dict):
        return ""
    pm = rec.get("puppeteer_memory")
    if isinstance(pm, dict):
        return str(pm.get("controlnet_name") or "").strip()
    return ""


def load_puppeteer_family_default(family_key: str) -> str:
    fam = _normalize_family_key(family_key)
    if fam in _NON_FAMILY_KEYS:
        return ""
    try:
        mod_defs = load_module_defaults("puppeteer")
    except Exception:
        return ""
    if not isinstance(mod_defs, dict):
        return ""
    fam_map = mod_defs.get("family_controlnets")
    if isinstance(fam_map, dict):
        return str(fam_map.get(fam) or "").strip()
    return ""


def save_puppeteer_controlnet_memory(
    model_name: str,
    family_key: str,
    controlnet_name: str,
) -> Dict[str, Any]:
    """
    Strict Option A persistence: stores ONLY `controlnet_name` in:
      1. `user/ssg_suite/telemetry/model_pairings.json` -> `[model_key]["puppeteer_memory"]["controlnet_name"]`
      2. `user/ssg_suite/telemetry/module_defaults.json` -> `["puppeteer"]["family_controlnets"][family_key]`
    Never persists strengths, ending_step, start_step, end_step, or curves.
    """
    cn_name = str(controlnet_name or "").strip()
    if not cn_name or cn_name in ("None", "null"):
        return {"saved_model": False, "saved_family": False, "controlnet_name": ""}

    clean_model = _normalize_model_key(model_name)
    fam = _normalize_family_key(family_key)
    saved_model = False
    saved_family = False

    if clean_model:
        with _PUP_MEMORY_LOCK:
            data = _read_pairings_dict()
            rec = data.get(clean_model)
            if not isinstance(rec, dict):
                rec = {}
            rec["puppeteer_memory"] = {"controlnet_name": cn_name}
            data[clean_model] = rec
            saved_model = _write_pairings_dict(data)

    if fam and fam not in _NON_FAMILY_KEYS:
        try:
            save_module_defaults("puppeteer", {"family_controlnets": {fam: cn_name}})
            saved_family = True
        except Exception as e:
            print(f"[SSG Puppeteer Memory] Warning saving module_defaults.json: {e}")

    return {
        "saved_model": saved_model,
        "saved_family": saved_family,
        "controlnet_name": cn_name,
        "model_name": clean_model,
        "family_key": fam,
    }


def resolve_puppeteer_controlnet(
    family_key: str,
    model_name: str,
    cn_spec: Any,
    installed_cn: List[str],
    matched_union: Optional[List[str]] = None,
) -> Dict[str, str]:
    """
    3-tier ControlNet auto-selection for Puppeteer:
      1. Exact checkpoint memory (`model_pairings.json`)
      2. Per-family default (`module_defaults.json`, `module=puppeteer`)
      3. First installed Union ControlNet matching the architecture
    Every tier verifies the checkpoint is installed and compatible with `family_key`.
    """
    fam = _normalize_family_key(family_key)
    union_list = (
        matched_union
        if matched_union is not None
        else match_union_controlnets_for_family(fam, cn_spec, installed_cn)
    )
    union_auto = union_list[0] if union_list else ""

    model_hit = ""
    raw_model_cn = load_puppeteer_model_pairing(model_name)
    if raw_model_cn:
        canon = _find_installed_canonical(raw_model_cn, installed_cn)
        if canon and is_controlnet_compatible_with_family(fam, cn_spec, canon, union_list):
            model_hit = canon

    family_hit = ""
    raw_fam_cn = load_puppeteer_family_default(fam)
    if raw_fam_cn:
        canon = _find_installed_canonical(raw_fam_cn, installed_cn)
        if canon and is_controlnet_compatible_with_family(fam, cn_spec, canon, union_list):
            family_hit = canon

    if model_hit:
        selected, source = model_hit, "model_pairing"
    elif family_hit:
        selected, source = family_hit, "family_default"
    elif union_auto:
        selected, source = union_auto, "union_auto"
    else:
        selected, source = "", "none"

    return {
        "controlnet_name": selected,
        "source": source,
        "model_pairing": model_hit,
        "family_default": family_hit,
        "union_auto": union_auto,
    }


def migrate_puppeteer_thumbs_if_needed(suite_root: Optional[str] = None) -> int:
    """
    One-time safe migration from user/ssg_suite/cache/puppeteer_thumbs/ to
    user/ssg_suite/puppeteer_thumbs/.
    Never overwrites newer existing files, and removes old cache/ dirs only if empty.
    Returns the number of files moved.
    """
    root = suite_root or get_user_ssg_dir()
    old_cache_root = os.path.join(root, "cache")
    old_dir = os.path.join(old_cache_root, "puppeteer_thumbs")
    new_dir = os.path.join(root, "puppeteer_thumbs")
    if not os.path.isdir(old_dir):
        return 0

    import shutil

    moved = 0
    try:
        os.makedirs(new_dir, exist_ok=True)
        for entry in os.listdir(old_dir):
            src = os.path.join(old_dir, entry)
            dst = os.path.join(new_dir, entry)
            if os.path.isdir(src):
                continue
            try:
                if os.path.exists(dst):
                    src_mtime = os.stat(src).st_mtime_ns
                    dst_mtime = os.stat(dst).st_mtime_ns
                    if src_mtime <= dst_mtime:
                        continue
                shutil.move(src, dst)
                moved += 1
            except OSError:
                pass

        if not os.listdir(old_dir):
            os.rmdir(old_dir)
        if os.path.isdir(old_cache_root) and not os.listdir(old_cache_root):
            os.rmdir(old_cache_root)
    except OSError:
        pass
    return moved


def get_puppeteer_thumb_cache_dir(create: bool = False) -> str:
    root = get_user_ssg_dir()
    migrate_puppeteer_thumbs_if_needed(suite_root=root)
    path = os.path.join(root, "puppeteer_thumbs")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def get_or_render_pose_thumbnail_bytes(
    pose_path: str,
    size: int = 160,
    renderer: Optional[Callable[[str, int], bytes]] = None,
) -> Tuple[bytes, str]:
    """
    Returns `(png_bytes, cache_status)` where `cache_status` is `"HIT"`, `"MISS"`,
    or `"BYPASS"`. Cache key encodes absolute path, `st_mtime_ns`, `st_size`, and
    target pixel size. Fails gracefully to in-memory rendering on any disk error.
    """
    if renderer is None:
        raise ValueError("A thumbnail renderer callable is required.")
    abs_path = os.path.abspath(pose_path)
    try:
        st = os.stat(abs_path)
        mtime_ns = int(st.st_mtime_ns)
        file_size = int(st.st_size)
    except OSError:
        return renderer(abs_path, size=size), "BYPASS"

    norm_key = f"{os.path.normcase(abs_path)}|{int(size)}"
    path_hash = hashlib.sha256(norm_key.encode("utf-8")).hexdigest()[:24]
    cache_dir = get_puppeteer_thumb_cache_dir(create=False)
    cache_path = os.path.join(cache_dir, f"{path_hash}_{mtime_ns}_{file_size}.png")

    try:
        if os.path.isfile(cache_path):
            with open(cache_path, "rb") as f:
                cached = f.read()
            if cached:
                return cached, "HIT"
    except OSError:
        pass

    png_bytes = renderer(abs_path, size=size)
    if not png_bytes:
        return png_bytes, "BYPASS"

    tmp_path = ""
    try:
        os.makedirs(cache_dir, exist_ok=True)
        tmp_path = f"{cache_path}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp_path, "wb") as f:
            f.write(png_bytes)
        os.replace(tmp_path, cache_path)
        tmp_path = ""
        stale_pattern = os.path.join(cache_dir, f"{path_hash}_*.png")
        for old_fp in glob.glob(stale_pattern):
            if os.path.normcase(old_fp) != os.path.normcase(cache_path):
                try:
                    os.remove(old_fp)
                except OSError:
                    pass
        return png_bytes, "MISS"
    except OSError:
        if tmp_path:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return png_bytes, "BYPASS"

