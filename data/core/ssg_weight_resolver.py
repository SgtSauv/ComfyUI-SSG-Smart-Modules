# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_weight_resolver.py
# Status: Shared Best-Available-on-Disk YOLO & SAM Weight Resolver & Override Store
# ==========================================================================

import json
import os
import re
import threading
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from ssg_prompt_core import (
        _MODULE_DEFAULTS_LOCK as _CORE_DEFAULTS_LOCK,
        get_user_ssg_dir as _core_get_user_ssg_dir,
    )
except ImportError:
    try:
        from .ssg_prompt_core import (
            _MODULE_DEFAULTS_LOCK as _CORE_DEFAULTS_LOCK,
            get_user_ssg_dir as _core_get_user_ssg_dir,
        )
    except ImportError:
        _CORE_DEFAULTS_LOCK = None
        _core_get_user_ssg_dir = None

_LOCAL_DEFAULTS_LOCK = threading.RLock()

SAM_DEFAULT_EXTENSIONS: Tuple[str, ...] = (".safetensors", ".pt", ".pth", ".bin")
YOLO_DEFAULT_EXTENSIONS: Tuple[str, ...] = (".pt", ".onnx", ".engine")

_SLOT_ALIASES: Dict[str, str] = {
    "person": "person_seg",
    "person_seg": "person_seg",
    "person_segm": "person_seg",
    "face": "face",
    "faces": "face",
    "eye": "eyes",
    "eyes": "eyes",
    "hand": "hands",
    "hands": "hands",
    "foot": "feet",
    "feet": "feet",
    "hair": "hair",
    "headhair": "hair",
    "clothing": "clothing",
    "clothes": "clothing",
    "outfit": "clothing",
    "garment": "clothing",
    "anatomy": "skin_anatomy",
    "skin": "skin_anatomy",
    "skin_anatomy": "skin_anatomy",
    "breast": "skin_anatomy",
    "breasts": "skin_anatomy",
    "pose": "pose",
    "any": "any",
    "all": "any",
}

# Lower rank is better: yolo26 > yolo11 > yolo10 > yolo9 > yolov8
_YOLO_GEN_RANK: Dict[int, int] = {26: 0, 11: 1, 10: 2, 9: 3, 8: 4}
# Lower rank is better: x > l > c > m > s > n
_YOLO_SIZE_RANK: Dict[str, int] = {"x": 0, "l": 1, "c": 2, "m": 3, "s": 4, "n": 5}
# Lower rank is better: large > base_plus > small > tiny
_SAM_SIZE_RANK: Dict[str, int] = {"large": 0, "base_plus": 1, "small": 2, "tiny": 3}

_SEGM_TOKEN_RE = re.compile(r"(?:^|[\s_-])seg(?:m|ment)?(?:[\s_.-]|$)", re.IGNORECASE)
_POSE_TOKEN_RE = re.compile(r"(?:^|[\s_-])pose(?:[\s_.-]|$)", re.IGNORECASE)
_YOLO_GEN_SIZE_RE = re.compile(
    r"(?:^|[\s_.-])(?:yolo|y)v?(26|11|10|9|8)(?:([xlcmns]))?(?=[\s_.-]|$)",
    re.IGNORECASE,
)
_RES_SIZE_RE = re.compile(
    r"(?:^|[\s_.-])(1280|1024|768|640|512|480|400|384|320)(?:ms|px)?([xlcmns])?(?=[\s_.-]|$)",
    re.IGNORECASE,
)
_STANDALONE_SIZE_RE = re.compile(r"(?:^|[\s_.-])v\d+([xlcmns])(?=[\s_.-]|$)", re.IGNORECASE)
_VERSION_TAG_RE = re.compile(r"(?:^|[\s_.-])v(\d+)(?:[xlcmns])?(?=[\s_.-]|$)", re.IGNORECASE)
_HD_TOKEN_RE = re.compile(r"(?:^|[\s_.-])hd(?:[\s_.-]|$)", re.IGNORECASE)
_GENERIC_YOLO_RE = re.compile(r"^yolov?(?:26|11|10|9|8)[xlcmns]?[-_]?seg", re.IGNORECASE)

_SPECIALIZED_NON_PERSON_TOKENS: Tuple[str, ...] = (
    "face", "eye", "eyes", "hand", "hands", "foot", "feet", "hair", "headhair",
    "head", "cloth", "deepfashion", "outfit", "garment", "dress", "breast", "boob",
    "cleavage", "skin", "anatomy", "nsfw", "nude", "nipple", "vulva", "vagina",
    "pussy", "penis", "cock", "ass", "butt", "mouth", "lip", "lips", "teeth",
    "tongue", "eyebrow", "nose", "ear",
)

_EXT_PRIORITY_SAM: Dict[str, int] = {".safetensors": 0, ".pt": 1, ".pth": 2, ".bin": 3}
_EXT_PRIORITY_YOLO: Dict[str, int] = {".pt": 0, ".safetensors": 1, ".engine": 2, ".onnx": 3}
def _get_defaults_lock():
    return _CORE_DEFAULTS_LOCK if _CORE_DEFAULTS_LOCK is not None else _LOCAL_DEFAULTS_LOCK


def _get_user_ssg_dir() -> str:
    if _core_get_user_ssg_dir is not None:
        try:
            d = _core_get_user_ssg_dir()
            if d:
                return d
        except Exception:
            pass
    if folder_paths is not None:
        fn = getattr(folder_paths, "get_user_directory", None)
        if callable(fn):
            try:
                u = fn()
                if u:
                    return os.path.join(u, "ssg_suite")
            except Exception:
                pass
        base = getattr(folder_paths, "base_path", None)
        if base:
            return os.path.join(base, "user", "ssg_suite")
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    comfy_root = os.path.abspath(os.path.join(repo_root, "..", ".."))
    return os.path.join(comfy_root, "user", "ssg_suite")


def get_module_defaults_path(telemetry_path: Optional[str] = None) -> str:
    if telemetry_path:
        if os.path.basename(telemetry_path).lower().endswith(".json"):
            return telemetry_path
        return os.path.join(telemetry_path, "module_defaults.json")
    return os.path.join(_get_user_ssg_dir(), "telemetry", "module_defaults.json")


def _read_defaults_dict(path: str) -> dict:
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Weight Resolver Warning] Failed reading {os.path.basename(path)}: {e}")
    return {}


def _atomic_write_json(path: str, data: dict) -> bool:
    parent = os.path.dirname(os.path.abspath(path))
    tmp_path = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        os.makedirs(parent, exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, path)
        return True
    except Exception as e:
        print(f"[SSG Weight Resolver Warning] Failed writing {os.path.basename(path)}: {e}")
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def normalize_slot_key(slot_key: Optional[str]) -> str:
    if not slot_key:
        return "any"
    raw = str(slot_key).strip().lower()
    return _SLOT_ALIASES.get(raw, raw)


def get_weight_override(
    module_key: str,
    slot_key: str,
    telemetry_path: Optional[str] = None,
) -> Optional[str]:
    mkey = str(module_key or "").strip()
    skey = normalize_slot_key(slot_key)
    raw_skey = str(slot_key or "").strip().lower()
    if not mkey or not skey:
        return None
    defaults_file = get_module_defaults_path(telemetry_path)
    with _get_defaults_lock():
        data = _read_defaults_dict(defaults_file)
    mod_entry = data.get(mkey)
    if not isinstance(mod_entry, dict):
        return None
    overrides = mod_entry.get("weight_overrides")
    if not isinstance(overrides, dict):
        return None
    val = overrides.get(skey)
    if val is None and raw_skey != skey:
        val = overrides.get(raw_skey)
    if val is None and skey == "skin_anatomy":
        val = overrides.get("anatomy")
    if not val:
        return None
    cleaned = str(val).strip()
    if not cleaned or cleaned.upper() == "AUTO" or cleaned.lower() == "none":
        return None
    return cleaned


def save_weight_override(
    module_key: str,
    slot_key: str,
    filename: str,
    telemetry_path: Optional[str] = None,
) -> bool:
    mkey = str(module_key or "").strip()
    skey = normalize_slot_key(slot_key)
    cleaned = os.path.basename(str(filename or "").strip())
    if not mkey or not skey:
        return False
    if not cleaned or cleaned.upper() == "AUTO" or cleaned.lower() == "none":
        return clear_weight_override(mkey, skey, telemetry_path=telemetry_path)
    defaults_file = get_module_defaults_path(telemetry_path)
    with _get_defaults_lock():
        data = _read_defaults_dict(defaults_file)
        mod_entry = data.get(mkey)
        if not isinstance(mod_entry, dict):
            mod_entry = {}
            data[mkey] = mod_entry
        overrides = mod_entry.get("weight_overrides")
        if not isinstance(overrides, dict):
            overrides = {}
            mod_entry["weight_overrides"] = overrides
        overrides[skey] = cleaned
        return _atomic_write_json(defaults_file, data)


def clear_weight_override(
    module_key: str,
    slot_key: str,
    telemetry_path: Optional[str] = None,
) -> bool:
    mkey = str(module_key or "").strip()
    skey = normalize_slot_key(slot_key)
    raw_skey = str(slot_key or "").strip().lower()
    if not mkey or not skey:
        return False
    defaults_file = get_module_defaults_path(telemetry_path)
    with _get_defaults_lock():
        data = _read_defaults_dict(defaults_file)
        mod_entry = data.get(mkey)
        if not isinstance(mod_entry, dict):
            return True
        overrides = mod_entry.get("weight_overrides")
        if not isinstance(overrides, dict):
            return True
        changed = False
        for k in (skey, raw_skey, "anatomy" if skey == "skin_anatomy" else None):
            if k and k in overrides:
                del overrides[k]
                changed = True
        if not changed:
            return True
        if not overrides:
            del mod_entry["weight_overrides"]
        return _atomic_write_json(defaults_file, data)
def get_weight_search_dirs(kind: str = "all") -> List[str]:
    k = str(kind or "all").strip().lower()
    dirs: List[str] = []
    fp_keys: List[str] = []
    rel_subs: List[str] = []

    if k in ("sam", "all"):
        fp_keys.extend(["sam3", "sam2", "sams", "sam", "segmentation"])
        rel_subs.extend(["sam3", "sam2", "sams", "sam", "segmentation"])

    if k in ("yolo", "pose", "all"):
        for key in ("ultralytics", "yolo", "segmentation", "segm", "bbox"):
            if key not in fp_keys:
                fp_keys.append(key)
        for sub in (
            os.path.join("ultralytics", "segm"),
            os.path.join("Ultralytics", "segm"),
            os.path.join("ultralytics", "bbox"),
            os.path.join("Ultralytics", "bbox"),
            os.path.join("ultralytics", "pose"),
            "ultralytics",
            "yolo",
            "yolo26",
            "yolo11",
            "yolov8",
            "segmentation",
            "facedetection",
        ):
            if sub not in rel_subs:
                rel_subs.append(sub)

    if k in ("pose", "all"):
        for sub in (os.path.join("onnx", "dwpose"), "onnx", "dwpose", "detection"):
            if sub not in rel_subs:
                rel_subs.append(sub)

    if folder_paths is not None:
        for key in fp_keys:
            try:
                paths = folder_paths.get_folder_paths(key)
                if paths:
                    dirs.extend(paths)
            except Exception:
                pass
        base_m = getattr(folder_paths, "models_dir", None)
        if base_m:
            for sub in rel_subs:
                dirs.append(os.path.join(base_m, sub))
        if hasattr(folder_paths, "folder_names_and_paths"):
            try:
                for _, (path_list, _) in folder_paths.folder_names_and_paths.items():
                    for p in path_list:
                        for sub in rel_subs:
                            dirs.append(os.path.join(p, sub))
            except Exception:
                pass
    else:
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        fallback_models = os.path.abspath(os.path.join(repo_root, "..", "..", "models"))
        for sub in rel_subs:
            dirs.append(os.path.join(fallback_models, sub))

    unique_dirs: List[str] = []
    seen = set()
    for d in dirs:
        if not d:
            continue
        norm = os.path.normpath(d)
        norm_key = os.path.normcase(os.path.abspath(norm))
        if norm_key not in seen and os.path.isdir(norm):
            seen.add(norm_key)
            unique_dirs.append(norm)
    return unique_dirs


def _scan_files(search_dirs: Sequence[str], extensions: Tuple[str, ...]) -> List[str]:
    exts_low = tuple(e.lower() for e in extensions)
    found: List[str] = []
    seen = set()
    for d in search_dirs:
        if not d or not os.path.isdir(d):
            continue
        try:
            entries = sorted(os.listdir(d))
        except Exception:
            continue
        for f in entries:
            fl = f.lower()
            if not fl.endswith(exts_low):
                continue
            fp = os.path.join(d, f)
            if not os.path.isfile(fp):
                continue
            norm_key = os.path.normcase(os.path.abspath(fp))
            if norm_key not in seen:
                seen.add(norm_key)
                found.append(fp)
    return found


def _find_override_path(
    override_name: str,
    candidates: Sequence[str],
    search_dirs: Optional[Sequence[str]] = None,
    extensions: Optional[Tuple[str, ...]] = None,
) -> Optional[str]:
    if not override_name:
        return None
    target_base = os.path.basename(override_name)
    target_low = target_base.lower()
    exts_low = tuple(e.lower() for e in extensions) if extensions else None

    if exts_low and not target_low.endswith(exts_low):
        return None

    for c in candidates:
        if os.path.basename(c).lower() == target_low:
            if os.path.isabs(c) and not os.path.exists(c):
                continue
            return c

    if search_dirs:
        for d in search_dirs:
            if not d or not os.path.isdir(d):
                continue
            direct = os.path.join(d, target_base)
            if os.path.isfile(direct):
                return direct
            try:
                for f in os.listdir(d):
                    if f.lower() == target_low:
                        fp = os.path.join(d, f)
                        if os.path.isfile(fp):
                            return fp
            except Exception:
                continue
    return None
# ==========================================================================
# SAM CLASSIFICATION & RANKING
# ==========================================================================

def classify_sam_checkpoint(path_or_name: str) -> Dict[str, object]:
    base = os.path.basename(str(path_or_name or ""))
    bl = base.lower()
    _, ext = os.path.splitext(bl)

    if "sam3" in bl or "sam_3" in bl or "sam-3" in bl:
        tier, tier_rank, tier_group = "sam3", 0, "sam3"
    elif "sam2.1" in bl or "sam2_1" in bl or "sam2-1" in bl:
        tier, tier_rank, tier_group = "sam2.1", 1, "sam2"
    elif "sam2" in bl or "sam_2" in bl or "sam-2" in bl:
        tier, tier_rank, tier_group = "sam2", 2, "sam2"
    else:
        tier, tier_rank, tier_group = "other", 3, "other"

    if "large" in bl or re.search(r"hiera[_-]?l(?:[\s_.-]|$)", bl):
        size_label, size_rank = "large", _SAM_SIZE_RANK["large"]
    elif (
        "base_plus" in bl
        or "base-plus" in bl
        or "base+" in bl
        or "b+" in bl
        or re.search(r"hiera[_-]?b(?:p|_plus|\+)?(?:[\s_.-]|$)", bl)
    ):
        size_label, size_rank = "base_plus", _SAM_SIZE_RANK["base_plus"]
    elif "small" in bl or re.search(r"hiera[_-]?s(?:[\s_.-]|$)", bl):
        size_label, size_rank = "small", _SAM_SIZE_RANK["small"]
    elif "tiny" in bl or re.search(r"hiera[_-]?t(?:[\s_.-]|$)", bl):
        size_label, size_rank = "tiny", _SAM_SIZE_RANK["tiny"]
    else:
        size_label, size_rank = "unknown", 4

    exact_sam3_bonus = 0 if bl == "sam3.safetensors" else 1
    ext_rank = _EXT_PRIORITY_SAM.get(ext, 9)

    return {
        "filename": base,
        "tier": tier,
        "tier_group": tier_group,
        "tier_rank": tier_rank,
        "size": size_label,
        "size_rank": size_rank,
        "ext": ext,
        "ext_rank": ext_rank,
        "exact_sam3_bonus": exact_sam3_bonus,
        "sort_key": (
            tier_rank,
            exact_sam3_bonus if tier == "sam3" else 0,
            ext_rank if tier == "sam3" else size_rank,
            size_rank if tier == "sam3" else ext_rank,
            bl,
        ),
    }


def _is_sam_filename(path_or_name: str, extensions: Tuple[str, ...] = SAM_DEFAULT_EXTENSIONS) -> bool:
    bl = os.path.basename(str(path_or_name or "")).lower()
    if not bl.endswith(tuple(e.lower() for e in extensions)):
        return False
    return ("sam3" in bl or "sam_3" in bl or "sam-3" in bl or "sam2" in bl or "sam_2" in bl or "sam-2" in bl)


def rank_sam_checkpoints(
    candidates: Optional[Iterable[str]] = None,
    search_dirs: Optional[Sequence[str]] = None,
    tier_filter: Optional[str] = None,
    extensions: Tuple[str, ...] = SAM_DEFAULT_EXTENSIONS,
) -> List[str]:
    if candidates is None:
        dirs = list(search_dirs) if search_dirs is not None else get_weight_search_dirs("sam")
        raw_list = _scan_files(dirs, extensions)
    else:
        raw_list = [str(p) for p in candidates if p]

    exts_low = tuple(e.lower() for e in extensions)
    tf = str(tier_filter or "").strip().lower() or None

    filtered: List[Tuple[tuple, str]] = []
    seen = set()
    for p in raw_list:
        base = os.path.basename(p)
        bl = base.lower()
        if not bl.endswith(exts_low) or not _is_sam_filename(base, extensions=extensions):
            continue
        info = classify_sam_checkpoint(base)
        if tf == "sam3" and info["tier"] != "sam3":
            continue
        elif tf == "sam2.1" and info["tier"] != "sam2.1":
            continue
        elif tf in ("sam2", "sam2_any") and info["tier_group"] != "sam2":
            continue
        elif tf == "sam2_legacy" and info["tier"] != "sam2":
            continue
        norm_key = os.path.normcase(os.path.abspath(p)) if os.path.isabs(p) else bl
        if norm_key in seen:
            continue
        seen.add(norm_key)
        filtered.append((info["sort_key"], p))

    filtered.sort(key=lambda pair: pair[0])
    return [p for _, p in filtered]


def resolve_best_sam(
    candidates: Optional[Iterable[str]] = None,
    search_dirs: Optional[Sequence[str]] = None,
    module_key: Optional[str] = None,
    slot_key: Optional[str] = None,
    tier_filter: Optional[str] = None,
    extensions: Tuple[str, ...] = SAM_DEFAULT_EXTENSIONS,
    telemetry_path: Optional[str] = None,
) -> Optional[str]:
    dirs = list(search_dirs) if search_dirs is not None else (get_weight_search_dirs("sam") if candidates is None else None)
    ranked = rank_sam_checkpoints(
        candidates=candidates,
        search_dirs=dirs,
        tier_filter=tier_filter,
        extensions=extensions,
    )
    if module_key and slot_key:
        override = get_weight_override(module_key, slot_key, telemetry_path=telemetry_path)
        if override:
            matched = _find_override_path(override, ranked, search_dirs=dirs, extensions=extensions)
            if matched:
                if tier_filter:
                    info = classify_sam_checkpoint(matched)
                    tf = tier_filter.strip().lower()
                    if (
                        (tf == "sam3" and info["tier"] == "sam3")
                        or (tf == "sam2.1" and info["tier"] == "sam2.1")
                        or (tf in ("sam2", "sam2_any") and info["tier_group"] == "sam2")
                    ):
                        return matched
                else:
                    return matched
    return ranked[0] if ranked else None
# ==========================================================================
# YOLO CLASSIFICATION, SLOT MATCHING & RANKING
# ==========================================================================

def parse_yolo_weight_info(path_or_name: str) -> Dict[str, object]:
    base = os.path.basename(str(path_or_name or ""))
    bl = base.lower()
    stem, ext = os.path.splitext(bl)

    gen: Optional[int] = None
    size: Optional[str] = None

    m = _YOLO_GEN_SIZE_RE.search(stem)
    if m:
        gen = int(m.group(1))
        if m.group(2):
            size = m.group(2).lower()

    resolution = 0
    res_m = _RES_SIZE_RE.search(stem)
    if res_m:
        resolution = int(res_m.group(1))
        if size is None and res_m.group(2):
            size = res_m.group(2).lower()

    if size is None:
        sm = _STANDALONE_SIZE_RE.search(stem)
        if sm:
            size = sm.group(1).lower()

    version = 0
    for vm in _VERSION_TAG_RE.finditer(stem):
        vnum = int(vm.group(1))
        if vnum < 20 and vnum > version:
            start = vm.start()
            prefix = stem[max(0, start - 4):start]
            if prefix.endswith("yolo"):
                continue
            version = vnum

    is_seg = bool(_SEGM_TOKEN_RE.search(stem))
    is_pose = bool(_POSE_TOKEN_RE.search(stem))
    is_hd = bool(_HD_TOKEN_RE.search(stem))
    is_anime = any(tok in stem for tok in ("anime", "anzhc", "illustrious", "pony"))
    is_generic_seg = bool(_GENERIC_YOLO_RE.match(stem))

    return {
        "filename": base,
        "stem": stem,
        "ext": ext,
        "gen": gen,
        "gen_rank": _YOLO_GEN_RANK.get(gen, 99) if gen is not None else 99,
        "size": size,
        "size_rank": _YOLO_SIZE_RANK.get(size, 99) if size is not None else 99,
        "resolution": resolution,
        "version": version,
        "is_seg": is_seg,
        "is_pose": is_pose,
        "is_hd": is_hd,
        "is_anime": is_anime,
        "is_generic_seg": is_generic_seg,
        "ext_rank": _EXT_PRIORITY_YOLO.get(ext, 9),
    }


def _has_specialized_non_person_token(stem: str) -> bool:
    stem_low = stem.lower()
    tok_set = set(re.split(r"[\s_.-]+", stem_low))
    for bad in _SPECIALIZED_NON_PERSON_TOKENS:
        if bad in tok_set:
            return True
        if len(bad) >= 5 and bad in stem_low:
            return True
    return False


def matches_yolo_slot(path_or_name: str, slot: Optional[str]) -> bool:
    norm_slot = normalize_slot_key(slot)
    if norm_slot == "any":
        return True
    info = parse_yolo_weight_info(path_or_name)
    stem = str(info["stem"])
    if _is_sam_filename(path_or_name, extensions=SAM_DEFAULT_EXTENSIONS + YOLO_DEFAULT_EXTENSIONS):
        return False

    if norm_slot == "person_seg":
        if not info["is_seg"] or _has_specialized_non_person_token(stem):
            return False
        return ("person" in stem) or bool(info["is_generic_seg"]) or (info["gen"] is not None and info["is_seg"])
    if norm_slot == "face":
        return ("face" in stem) or (bool(re.search(r"(?:^|[\s_-])head(?:[\s_-]|$)", stem)) and "headhair" not in stem)
    if norm_slot == "eyes":
        return ("eye" in stem) and ("eyebrow" not in stem)
    if norm_slot == "hands":
        return "hand" in stem
    if norm_slot == "feet":
        return ("foot" in stem) or ("feet" in stem)
    if norm_slot == "hair":
        return ("hair" in stem) or ("headhair" in stem)
    if norm_slot == "clothing":
        return any(tok in stem for tok in ("cloth", "deepfashion", "outfit", "garment", "dress", "fashion"))
    if norm_slot == "skin_anatomy":
        return any(tok in stem for tok in ("breast", "boob", "cleavage", "skin", "anatomy", "body", "nsfw", "nude"))
    if norm_slot == "pose":
        return bool(info["is_pose"]) and ("yolo" in stem or info["gen"] is not None)
    return norm_slot in stem


def _yolo_sort_key(
    path_or_name: str,
    task: Optional[str] = None,
    slot: Optional[str] = None,
    style_hint: Optional[str] = None,
) -> tuple:
    info = parse_yolo_weight_info(path_or_name)
    norm_task = str(task or "").strip().lower() or None
    norm_slot = normalize_slot_key(slot)
    hint = str(style_hint or "").strip().lower() or None
    stem = str(info["stem"])

    if norm_task == "seg":
        task_rank = 0 if info["is_seg"] else 1
    elif norm_task == "pose":
        task_rank = 0 if info["is_pose"] else 1
    elif norm_task == "bbox":
        task_rank = 0 if (not info["is_seg"] and not info["is_pose"]) else 1
    else:
        task_rank = 0

    if hint == "anime":
        style_rank = 0 if info["is_anime"] else 1
    elif hint == "realism":
        style_rank = 0 if not info["is_anime"] else 1
    else:
        style_rank = 0

    face_spec = (0 if "face" in stem else 1) if norm_slot == "face" else 0
    slot_spec = (0 if "person" in stem else 1) if norm_slot == "person_seg" else face_spec

    return (
        task_rank,
        style_rank,
        face_spec,
        info["gen_rank"],
        info["size_rank"],
        -int(info["resolution"]),
        -int(info["version"]),
        0 if info["is_hd"] else 1,
        slot_spec,
        info["ext_rank"],
        str(info["filename"]).lower(),
    )
def rank_yolo_weights(
    candidates: Optional[Iterable[str]] = None,
    search_dirs: Optional[Sequence[str]] = None,
    slot: Optional[str] = None,
    task: Optional[str] = None,
    require_task: bool = False,
    style_hint: Optional[str] = None,
    extensions: Tuple[str, ...] = YOLO_DEFAULT_EXTENSIONS,
) -> List[str]:
    norm_slot = normalize_slot_key(slot)
    if candidates is None:
        dir_kind = "pose" if norm_slot == "pose" or str(task or "").lower() == "pose" else "yolo"
        dirs = list(search_dirs) if search_dirs is not None else get_weight_search_dirs(dir_kind)
        raw_list = _scan_files(dirs, extensions)
    else:
        raw_list = [str(p) for p in candidates if p]

    exts_low = tuple(e.lower() for e in extensions)
    norm_task = str(task or "").strip().lower() or None

    scored: List[Tuple[tuple, str]] = []
    seen = set()
    for p in raw_list:
        base = os.path.basename(p)
        bl = base.lower()
        if not bl.endswith(exts_low):
            continue
        if _is_sam_filename(base, extensions=SAM_DEFAULT_EXTENSIONS + extensions):
            continue
        if norm_slot != "any" and not matches_yolo_slot(base, norm_slot):
            continue
        info = parse_yolo_weight_info(base)
        if require_task:
            if norm_task == "seg" and not info["is_seg"]:
                continue
            if norm_task == "pose" and not info["is_pose"]:
                continue
        norm_key = os.path.normcase(os.path.abspath(p)) if os.path.isabs(p) else bl
        if norm_key in seen:
            continue
        seen.add(norm_key)
        scored.append((_yolo_sort_key(base, task=norm_task, slot=norm_slot, style_hint=style_hint), p))

    scored.sort(key=lambda pair: pair[0])
    return [p for _, p in scored]


def resolve_best_yolo(
    candidates: Optional[Iterable[str]] = None,
    search_dirs: Optional[Sequence[str]] = None,
    slot: Optional[str] = None,
    task: Optional[str] = None,
    require_task: bool = False,
    style_hint: Optional[str] = None,
    module_key: Optional[str] = None,
    slot_key: Optional[str] = None,
    extensions: Tuple[str, ...] = YOLO_DEFAULT_EXTENSIONS,
    telemetry_path: Optional[str] = None,
) -> Optional[str]:
    norm_slot = normalize_slot_key(slot)
    dir_kind = "pose" if norm_slot == "pose" or str(task or "").lower() == "pose" else "yolo"
    dirs = list(search_dirs) if search_dirs is not None else (get_weight_search_dirs(dir_kind) if candidates is None else None)
    ranked = rank_yolo_weights(
        candidates=candidates,
        search_dirs=dirs,
        slot=norm_slot,
        task=task,
        require_task=require_task,
        style_hint=style_hint,
        extensions=extensions,
    )
    eff_slot_key = slot_key or (norm_slot if norm_slot != "any" else None)
    if module_key and eff_slot_key:
        override = get_weight_override(module_key, eff_slot_key, telemetry_path=telemetry_path)
        if override:
            matched = _find_override_path(override, ranked, search_dirs=dirs, extensions=extensions)
            if matched:
                return matched
    return ranked[0] if ranked else None
# ==========================================================================
# UNIFIED RUNTIME SEGMENTER TIER RESOLVER
# ==========================================================================

def resolve_best_segmenter(
    search_dirs: Optional[Sequence[str]] = None,
    sam_search_dirs: Optional[Sequence[str]] = None,
    yolo_search_dirs: Optional[Sequence[str]] = None,
    module_key: Optional[str] = None,
    slot_key: str = "segmenter",
    sam_extensions: Tuple[str, ...] = SAM_DEFAULT_EXTENSIONS,
    yolo_extensions: Tuple[str, ...] = YOLO_DEFAULT_EXTENSIONS,
    allow_sam: bool = True,
    allow_yolo: bool = True,
    telemetry_path: Optional[str] = None,
) -> Dict[str, object]:
    """
    Unified runtime segmenter resolver across standard ComfyUI dirs:
      SAM 3 -> SAM 2.1 -> SAM 2 -> best YOLO *-seg (yolo26x-seg > yolo11x-seg > ...).
    Honors an explicit saved override for (module_key, slot_key) if present on disk.
    """
    if search_dirs is not None:
        eff_sam_dirs = list(search_dirs)
        eff_yolo_dirs = list(search_dirs)
    else:
        eff_sam_dirs = list(sam_search_dirs) if sam_search_dirs is not None else get_weight_search_dirs("sam")
        eff_yolo_dirs = list(yolo_search_dirs) if yolo_search_dirs is not None else get_weight_search_dirs("yolo")

    sam_ranked = rank_sam_checkpoints(search_dirs=eff_sam_dirs, extensions=sam_extensions) if allow_sam else []
    yolo_ranked = (
        rank_yolo_weights(
            search_dirs=eff_yolo_dirs,
            slot="person_seg",
            task="seg",
            require_task=True,
            extensions=yolo_extensions,
        )
        if allow_yolo
        else []
    )

    sam3_path = next((p for p in sam_ranked if classify_sam_checkpoint(p)["tier"] == "sam3"), None)
    sam2_1_path = next((p for p in sam_ranked if classify_sam_checkpoint(p)["tier"] == "sam2.1"), None)
    sam2_path = next((p for p in sam_ranked if classify_sam_checkpoint(p)["tier"] == "sam2"), None)
    sam2_best_path = sam2_1_path or sam2_path
    yolo_path = yolo_ranked[0] if yolo_ranked else None

    override_used = False
    override_filename: Optional[str] = None
    active_tier = "none"
    tier_group = "none"
    active_path: Optional[str] = None

    if module_key and slot_key:
        override = get_weight_override(module_key, slot_key, telemetry_path=telemetry_path)
        if override:
            combined_dirs = list(eff_sam_dirs) + [d for d in eff_yolo_dirs if d not in eff_sam_dirs]
            combined_candidates = list(sam_ranked) + list(yolo_ranked)
            matched = _find_override_path(override, combined_candidates, search_dirs=combined_dirs)
            if matched:
                if _is_sam_filename(matched, extensions=sam_extensions) and allow_sam:
                    info = classify_sam_checkpoint(matched)
                    active_tier = str(info["tier"])
                    tier_group = str(info["tier_group"])
                    active_path = matched
                    override_used = True
                    override_filename = os.path.basename(matched)
                elif allow_yolo and os.path.basename(matched).lower().endswith(tuple(e.lower() for e in yolo_extensions)):
                    active_tier = "yolo"
                    tier_group = "yolo"
                    active_path = matched
                    override_used = True
                    override_filename = os.path.basename(matched)

    if not override_used:
        if sam3_path:
            active_tier, tier_group, active_path = "sam3", "sam3", sam3_path
        elif sam2_1_path:
            active_tier, tier_group, active_path = "sam2.1", "sam2", sam2_1_path
        elif sam2_path:
            active_tier, tier_group, active_path = "sam2", "sam2", sam2_path
        elif yolo_path:
            active_tier, tier_group, active_path = "yolo", "yolo", yolo_path

    return {
        "tier": active_tier,
        "tier_group": tier_group,
        "path": active_path,
        "filename": os.path.basename(active_path) if active_path else None,
        "sam3_path": sam3_path,
        "sam2_1_path": sam2_1_path,
        "sam2_path": sam2_path,
        "sam2_best_path": sam2_best_path,
        "yolo_path": yolo_path,
        "sam_candidates": sam_ranked,
        "yolo_candidates": yolo_ranked,
        "override_used": override_used,
        "override_filename": override_filename,
    }
