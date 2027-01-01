# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/ref_sheet_engine.py
# Status: Multi-Angle & Custom N-Shot Reference Sheet Engine + Copycat Helper.
# ==========================================================================

from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from ssg_prompt_core import SSG_BACKEND_BUS, get_user_ssg_dir
except ImportError:
    try:
        from data.core.ssg_prompt_core import SSG_BACKEND_BUS, get_user_ssg_dir
    except ImportError:
        SSG_BACKEND_BUS = {}

        def get_user_ssg_dir() -> str:
            if folder_paths is not None:
                get_user_fn = getattr(folder_paths, "get_user_directory", None)
                if callable(get_user_fn):
                    cand = get_user_fn()
                    if cand and str(cand).strip():
                        return os.path.join(os.path.abspath(str(cand).strip()), "ssg_suite")
                attr_user = getattr(folder_paths, "user_directory", None)
                if attr_user and str(attr_user).strip():
                    return os.path.join(os.path.abspath(str(attr_user).strip()), "ssg_suite")
                base_path = getattr(folder_paths, "base_path", None)
                if base_path and str(base_path).strip() and os.path.isdir(str(base_path).strip()):
                    return os.path.join(os.path.abspath(str(base_path).strip()), "user", "ssg_suite")
            import tempfile
            return os.path.join(tempfile.gettempdir(), "ssg_suite_standalone")

try:
    from ssg_model_matrix import get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import get_model_family_spec
    except ImportError:
        def get_model_family_spec(_key: str) -> Any:
            return None


_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_PRESETS_DIR = os.path.abspath(os.path.join(_MODULE_ROOT, "data", "presets"))
REF_SHEET_PRESET_PATH = os.path.join(_PRESETS_DIR, "ref_sheet_angles.json")
_REF_SHEET_PRESET_CACHE: Tuple[float, Dict[str, Any]] = (-1.0, {})

_DIT_PROSE_FAMILIES = frozenset({"flux", "krea", "chroma", "z_image", "qwen", "sd3", "hunyuan", "lumina", "sana", "wan"})
_BOORU_TAG_FAMILIES = frozenset({"illustrious", "illustrious_finetune", "illustrious_pie", "noobai", "pony"})

REF_SHEET_ANGLES: Tuple[Tuple[str, str], ...] = (
    ("01_front_full", "single subject, full body forward character reference view, standing straight facing camera directly, neutral resting face, neutral gray studio seamless backdrop, even softbox studio lighting"),
    ("02_three_quarter_full", "single subject, full body three-quarter 45-degree angle character reference view, neutral resting face, relaxed natural stance, neutral gray studio seamless backdrop, soft directional studio lighting"),
    ("03_side_full", "single subject, full body crisp 90-degree side profile view, clean brightly lit profile showing facial profile and side outfit details, neutral resting expression, neutral gray studio seamless backdrop, even studio lighting"),
    ("04_rear_full", "single subject, full body rear back view showing hairstyle from behind, shoulders, and full back outfit details including wings or back accessories, neutral gray studio seamless backdrop, balanced studio lighting"),
    ("05_waist_up_happy", "single subject, waist-up editorial portrait facing camera, happy warm smiling expression, bright relaxed eyes, clear upper wardrobe detail, neutral gray studio seamless backdrop, clean studio beauty lighting"),
    ("06_face_closeup_stern", "single subject, tight cropped head-and-face close-up portrait facing camera, stern annoyed slightly angry expression with subtle furrowed brow, narrowed eyes, and subtle mouth tension, neutral gray studio seamless backdrop, clean studio key lighting"),
)

_REF_SHEET_ANGLE_PREFIX_RE = re.compile(r"^(0[1-6])_", re.IGNORECASE)
_TRAILING_COUNTER_RE = re.compile(r"_(\d+)$")
_SAFE_SLUG_RE = re.compile(r"[^A-Za-z0-9_-]+")

_WORD_COUNT_MAP: Dict[str, int] = {
    "one": 1,
    "single": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
}

_SHOT_COUNT_RE = re.compile(
    r"\b([1-9]\d*|one|single|two|three|four|five|six)[\s-]*"
    r"(?:angle|angles|shot|shots|image|images|img|imgs|pic|pics|photo|photos|view|views|pose|poses|ref|refs)\b",
    re.IGNORECASE,
)

_ANGLE_KEYWORD_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    (
        "01_front_full",
        re.compile(r"\b(?:front(?:\s+(?:view|full|body))?|forward|straight[\s-]*on|head[\s-]*on|facing\s+camera)\b", re.IGNORECASE),
    ),
    (
        "02_three_quarter_full",
        re.compile(r"(?:(?<!\w)3\s*/\s*4(?!\w)|\b(?:three[\s-]*quarters?|45[\s-]*(?:deg(?:ree)?s?|°))\b)", re.IGNORECASE),
    ),
    (
        "03_side_full",
        re.compile(r"\b(?:side(?:\s+(?:view|profile|full|body))?|profile|90[\s-]*(?:deg(?:ree)?s?|°))\b", re.IGNORECASE),
    ),
    (
        "04_rear_full",
        re.compile(r"\b(?:rear(?:\s+(?:view|full|body))?|back(?:\s+(?:view|full|body))?|from\s+behind|behind)\b", re.IGNORECASE),
    ),
    (
        "05_waist_up_happy",
        re.compile(r"\b(?:waist[\s-]*up|upper[\s-]*body|happy|smil(?:ing|e)|editorial\s+portrait)\b", re.IGNORECASE),
    ),
    (
        "06_face_closeup_stern",
        re.compile(r"\b(?:close[\s-]*up(?:\s+face)?|face(?:\s+close[\s-]*up)?|head[\s-]*shot|stern|annoyed|angry)\b", re.IGNORECASE),
    ),
)

_REF_SHEET_INTENT_RE = re.compile(
    r"\b(?:[1-6][\s-]*angles?|multi[\s-]*angle|turnaround|"
    r"(?:ref(?:erence)?|character)\s*(?:sheet|set|shots?|pack))\b",
    re.IGNORECASE,
)


def _lazy_resolve_model_family_key(**kwargs: Any) -> str:
    try:
        from ..smart_assistant import resolve_model_family_key as _fn
    except ImportError:
        try:
            from modules.smart_assistant import resolve_model_family_key as _fn
        except ImportError:
            return str(kwargs.get("raw_family") or "sdxl_base").strip().lower() or "sdxl_base"
    return _fn(**kwargs)


def _lazy_sanitize_spoken_reply(text: str, max_chars: int = 240) -> str:
    try:
        from ..smart_assistant import sanitize_spoken_reply as _fn
    except ImportError:
        try:
            from modules.smart_assistant import sanitize_spoken_reply as _fn
        except ImportError:
            return str(text or "").strip()[:max_chars]
    return _fn(text, max_chars=max_chars)


def _lazy_emit_event(category: str, message: str, lane: int = 1, write_log: bool = True) -> None:
    try:
        from ..smart_assistant import get_assistant_supervisor
    except ImportError:
        try:
            from modules.smart_assistant import get_assistant_supervisor
        except ImportError:
            return
    try:
        get_assistant_supervisor().emit_event(category, message, lane=lane, write_log=write_log)
    except Exception:
        pass


def matches_ref_sheet_intent(low: str) -> bool:
    """Returns True when a lowercased command targets the reference-sheet planner."""
    return bool(_REF_SHEET_INTENT_RE.search(str(low or "")))


def parse_ref_sheet_shot_request(cmd: str, low: Optional[str] = None) -> Tuple[Optional[int], List[str]]:
    """
    Parses optional N-shot count (1..6) and optional named angle/shot requests
    from a user prompt, preserving the order in which named angles appear.
    """
    text = str(cmd or "")
    text_low = str(low if low is not None else text.lower())

    requested_count: Optional[int] = None
    m_cnt = _SHOT_COUNT_RE.search(text_low)
    if m_cnt:
        tok = m_cnt.group(1).strip().lower()
        if tok.isdigit():
            requested_count = max(1, min(6, int(tok)))
        elif tok in _WORD_COUNT_MAP:
            requested_count = _WORD_COUNT_MAP[tok]

    found_positions: List[Tuple[int, str]] = []
    for angle_id, pattern in _ANGLE_KEYWORD_PATTERNS:
        m = pattern.search(text_low)
        if m:
            found_positions.append((m.start(), angle_id))

    found_positions.sort(key=lambda pair: pair[0])
    requested_angles: List[str] = []
    for _, aid in found_positions:
        if aid not in requested_angles:
            requested_angles.append(aid)

    return requested_count, requested_angles


def select_ref_sheet_angles(
    available_angles: List[Dict[str, Any]],
    requested_count: Optional[int] = None,
    requested_angles: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Selects the final angle subset (1..6) from preset entries.
    Defaults to all 6 angles when neither count nor named angles are specified.
    """
    valid_entries = [e for e in (available_angles or []) if isinstance(e, dict) and str(e.get("angle_id") or "").strip()]
    if not valid_entries:
        return []

    by_id: Dict[str, Dict[str, Any]] = {
        str(e.get("angle_id")).strip(): e for e in valid_entries
    }
    req_ids = [aid for aid in (requested_angles or []) if aid in by_id]

    if req_ids:
        chosen: List[Dict[str, Any]] = [by_id[aid] for aid in req_ids]
        target_n = max(1, min(6, int(requested_count))) if requested_count is not None else len(chosen)
        if len(chosen) > target_n:
            chosen = chosen[:target_n]
        elif len(chosen) < target_n:
            chosen_ids = {str(e.get("angle_id")).strip() for e in chosen}
            for entry in valid_entries:
                aid = str(entry.get("angle_id")).strip()
                if aid not in chosen_ids:
                    chosen.append(entry)
                    chosen_ids.add(aid)
                    if len(chosen) >= target_n:
                        break
        return chosen[:6]

    if requested_count is not None:
        target_n = max(1, min(6, int(requested_count)))
        return valid_entries[:target_n]

    return valid_entries[:6]


def _safe_slug(name: str, fallback: str = "character") -> str:
    cleaned = _SAFE_SLUG_RE.sub("_", str(name or "").strip()).strip("_")
    return cleaned[:48] if cleaned else fallback



def resolve_ref_sheet_dialect_key(
    family_key: str = "",
    dialect_hint: str = "",
    model_hint: str = "",
    bus_lane: Optional[Dict[str, Any]] = None,
    family_resolver: Optional[Callable[..., str]] = None,
) -> str:
    """Maps active model/family/dialect to one of the 4 ref-sheet dialect buckets."""
    raw_dial = str(dialect_hint or "").strip().lower()
    raw_fam = str(family_key or "").strip().lower()

    if raw_dial in ("danbooru_tags", "danbooru", "booru", "score_syntax", "pony"):
        return "danbooru_tags"
    if (
        raw_fam in _BOORU_TAG_FAMILIES
        or raw_fam.startswith("illustrious")
        or "noob" in raw_fam
        or "pony" in raw_fam
        or raw_fam == "danbooru_tags"
    ):
        return "danbooru_tags"

    resolver = family_resolver or _lazy_resolve_model_family_key
    fam = resolver(
        raw_family=family_key, model_hint=model_hint, dialect_hint=dialect_hint, bus_lane=bus_lane
    )
    fam_low = str(fam or "").strip().lower()
    spec = get_model_family_spec(fam_low)
    spec_dial = str(getattr(spec, "prompt_dialect", "") or "").strip().lower()
    lane_dict = bus_lane if isinstance(bus_lane, dict) else {}
    bus_model_dial = str((lane_dict.get("model") or {}).get("prompt_dialect") or "").strip().lower()
    bus_prompt_dial = str((lane_dict.get("prompting") or {}).get("active_dialect") or "").strip().lower()
    combined_dial = f"{raw_dial} {spec_dial} {bus_model_dial} {bus_prompt_dial}".strip()

    if (
        fam_low in _BOORU_TAG_FAMILIES
        or fam_low.startswith("illustrious")
        or "pony" in fam_low
        or "noob" in fam_low
        or any(tok in combined_dial for tok in ("danbooru_tags", "danbooru", "booru", "score_syntax", "score"))
    ):
        return "danbooru_tags"

    if (
        raw_dial in ("dual_clip", "dual-clip", "dual clip", "hybrid_tag_prose")
        or any(tok in combined_dial for tok in ("dual_clip", "dual-clip", "dual clip", "hybrid_tag_prose"))
        or fam_low in ("anima", "anima_turbo", "newbie_image", "hunyuan_dit", "hunyuan_dit_turbo", "dual_clip")
    ):
        return "dual_clip"

    if (
        raw_dial == "dit_prose"
        or fam_low in _DIT_PROSE_FAMILIES
        or any(k in fam_low for k in ("flux", "krea", "chroma", "qwen", "sd3", "z_image", "moss", "ernie", "sana", "lumina", "pixart", "auraflow", "kolors", "ideogram", "wan", "ltx", "cosmos", "kandinsky"))
        or (spec is not None and not getattr(spec, "prompt_weighting_supported", True) and not fam_low.startswith("sdxl"))
        or ("natural" in raw_dial and not fam_low.startswith("sdxl"))
    ):
        return "dit_prose"

    if raw_dial == "sdxl_prose":
        return "sdxl_prose"

    return "sdxl_prose"


def load_ref_sheet_angle_presets(preset_path: Optional[str] = None) -> Dict[str, Any]:
    """Loads data/presets/ref_sheet_angles.json with mtime caching and safe fallback."""
    global _REF_SHEET_PRESET_CACHE
    path = preset_path or REF_SHEET_PRESET_PATH
    try:
        if os.path.isfile(path):
            mtime = float(os.path.getmtime(path))
            if path == REF_SHEET_PRESET_PATH and _REF_SHEET_PRESET_CACHE[0] == mtime and _REF_SHEET_PRESET_CACHE[1]:
                return _REF_SHEET_PRESET_CACHE[1]
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and isinstance(data.get("dialects"), dict):
                if path == REF_SHEET_PRESET_PATH:
                    _REF_SHEET_PRESET_CACHE = (mtime, data)
                return data
    except Exception:
        pass
    fallback_neg = "cluttered background, multiple people, cropped head, text, watermark, blurry, extra limbs"
    fallback_angles = [
        {
            "angle_id": aid,
            "label": aid.replace("_", " ").title(),
            "copycat_mode": "Face" if aid in ("05_waist_up_happy", "06_face_closeup_stern") else "Full Frame",
            "prompt": desc,
            "negative": fallback_neg,
        }
        for aid, desc in REF_SHEET_ANGLES
    ]
    return {
        "schema_version": 1,
        "angle_order": [a["angle_id"] for a in fallback_angles],
        "dialects": {
            key: {
                "label": key,
                "default_negative": "" if key == "dit_prose" else fallback_neg,
                "angles": [
                    {**a, "negative": "" if key == "dit_prose" else a["negative"]}
                    for a in fallback_angles
                ],
            }
            for key in ("danbooru_tags", "sdxl_prose", "dit_prose", "dual_clip")
        },
    }


def get_ref_sheets_root(create: bool = False) -> str:
    """Resolves ComfyUI output/ref_sheets directory."""
    out_dir = None
    if folder_paths is not None and hasattr(folder_paths, "get_output_directory"):
        try:
            out_dir = folder_paths.get_output_directory()
        except Exception:
            out_dir = None
    if not out_dir:
        out_dir = os.path.join(_MODULE_ROOT, "output")
    root = os.path.join(out_dir, "ref_sheets")
    if create:
        os.makedirs(root, exist_ok=True)
    return root


def _resolve_unique_ref_sheet_folder(
    safe_char: str,
    root: Optional[str] = None,
    now: Optional[datetime] = None,
) -> str:
    """Formats <SafeName>_<MMDD> and auto-increments _2, _3 on collision."""
    base_root = root if root is not None else get_ref_sheets_root(create=False)
    mmdd = (now or datetime.now()).strftime("%m%d")
    base_name = f"{_safe_slug(safe_char, 'character')}_{mmdd}"
    if not os.path.exists(os.path.join(base_root, base_name)):
        return base_name
    suffix = 2
    while os.path.exists(os.path.join(base_root, f"{base_name}_{suffix}")):
        suffix += 1
    return f"{base_name}_{suffix}"



def check_copycat_readiness(
    family_key: str = "",
    lane: int = 1,
    bus_lane: Optional[Dict[str, Any]] = None,
    family_resolver: Optional[Callable[..., str]] = None,
) -> Dict[str, Any]:
    """
    Verifies whether SSG Copycat has the required weights/runtime ready for the
    active model family before Auto-Copycat attaches reference slots.
    """
    lane_dict = bus_lane if isinstance(bus_lane, dict) else (
        SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
    )
    resolver = family_resolver or _lazy_resolve_model_family_key
    fam = resolver(raw_family=family_key, bus_lane=lane_dict)
    spec = get_model_family_spec(fam)
    if spec is None:
        return {
            "ready": False,
            "family_key": fam,
            "copycat_group": 4,
            "copycat_mode": "bypass",
            "weights_ready": False,
            "clip_vision_found": None,
            "ipadapter_found": None,
            "missing": ["model_spec"],
            "reason": f"Copycat model spec unavailable for {fam}",
        }

    ip_spec = getattr(spec, "ipadapter_spec", None)
    ip_supported = bool(getattr(ip_spec, "supported", False))
    copycat_group = int(getattr(spec, "copycat_group", 1 if ip_supported else 4))
    copycat_mode = str(getattr(spec, "copycat_mode", "ipadapter" if ip_supported else "bypass"))

    if copycat_group in (2, 3):
        return {
            "ready": True,
            "family_key": fam,
            "copycat_group": copycat_group,
            "copycat_mode": copycat_mode,
            "weights_ready": True,
            "clip_vision_found": None,
            "ipadapter_found": None,
            "missing": [],
            "reason": "Native DiT reference mode ready",
        }

    if copycat_group != 1 or not ip_supported:
        return {
            "ready": False,
            "family_key": fam,
            "copycat_group": copycat_group,
            "copycat_mode": copycat_mode,
            "weights_ready": False,
            "clip_vision_found": None,
            "ipadapter_found": None,
            "missing": ["unsupported_family"],
            "reason": f"Copycat unsupported for {fam} ({copycat_mode})",
        }

    resolved_cv = None
    resolved_ad = None
    if folder_paths is not None:
        cv_names = tuple(getattr(ip_spec, "clip_vision_filenames", ()) or ())
        ad_names = tuple(getattr(ip_spec, "adapter_filenames", ()) or ())
        for cv_name in cv_names:
            try:
                p = folder_paths.get_full_path("clip_vision", cv_name)
                if p and os.path.exists(p):
                    resolved_cv = p
                    break
            except Exception:
                pass
        if not resolved_cv and cv_names:
            try:
                cv_paths = (
                    folder_paths.get_filename_list("clip_vision")
                    if "clip_vision" in getattr(folder_paths, "folder_names_and_paths", {})
                    else []
                )
                for cv_name in cv_names:
                    for actual in cv_paths:
                        if cv_name.lower() in actual.lower() or actual.lower() in cv_name.lower():
                            p = folder_paths.get_full_path("clip_vision", actual)
                            if p and os.path.exists(p):
                                resolved_cv = p
                                break
                    if resolved_cv:
                        break
            except Exception:
                pass

        for ad_name in ad_names:
            try:
                p = folder_paths.get_full_path("ipadapter", ad_name)
                if p and os.path.exists(p):
                    resolved_ad = p
                    break
            except Exception:
                pass
        if not resolved_ad and ad_names:
            try:
                ad_paths = (
                    folder_paths.get_filename_list("ipadapter")
                    if "ipadapter" in getattr(folder_paths, "folder_names_and_paths", {})
                    else []
                )
                for ad_name in ad_names:
                    for actual in ad_paths:
                        if ad_name.lower() in actual.lower() or actual.lower() in ad_name.lower():
                            p = folder_paths.get_full_path("ipadapter", actual)
                            if p and os.path.exists(p):
                                resolved_ad = p
                                break
                    if resolved_ad:
                        break
            except Exception:
                pass

    missing: List[str] = []
    if not resolved_cv:
        missing.append("CLIP-Vision")
    if not resolved_ad:
        missing.append("IP-Adapter")

    weights_ready = bool(resolved_cv and resolved_ad)
    if not weights_ready:
        return {
            "ready": False,
            "family_key": fam,
            "copycat_group": copycat_group,
            "copycat_mode": copycat_mode,
            "weights_ready": False,
            "clip_vision_found": resolved_cv,
            "ipadapter_found": resolved_ad,
            "missing": missing,
            "reason": f"IP-Adapter weights missing for {fam} ({', '.join(missing)})",
        }

    return {
        "ready": True,
        "family_key": fam,
        "copycat_group": copycat_group,
        "copycat_mode": copycat_mode,
        "weights_ready": True,
        "clip_vision_found": resolved_cv,
        "ipadapter_found": resolved_ad,
        "missing": [],
        "reason": "IP-Adapter weights ready",
    }



class RefSheetHelper:
    """Discovers generated N-angle character ref sets and quick-loads them into Copycat."""

    @staticmethod
    def _extract_counter_rank(fname: str) -> int:
        stem = os.path.splitext(fname)[0]
        m = _TRAILING_COUNTER_RE.search(stem)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                return -1
        return -1

    @classmethod
    def select_final_angle_images(cls, src_dir: str) -> List[Tuple[str, str]]:
        """Deduplicates ref-sheet images by angle prefix (01_..06_), picking the highest/final image per angle."""
        if not os.path.isdir(src_dir):
            return []
        all_imgs = sorted(
            f for f in os.listdir(src_dir)
            if os.path.isfile(os.path.join(src_dir, f)) and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        )
        if not all_imgs:
            return []

        by_prefix: Dict[str, List[str]] = {}
        fallback_groups: Dict[str, List[str]] = {}
        for fname in all_imgs:
            m_pref = _REF_SHEET_ANGLE_PREFIX_RE.match(fname)
            if m_pref:
                by_prefix.setdefault(f"{m_pref.group(1)}_", []).append(fname)
            else:
                stem = os.path.splitext(fname)[0]
                base_stem = _TRAILING_COUNTER_RE.sub("", stem) or stem
                fallback_groups.setdefault(base_stem.lower(), []).append(fname)

        chosen_map = by_prefix if by_prefix else fallback_groups

        def _rank(fn: str) -> Tuple[int, str, float]:
            c_val = cls._extract_counter_rank(fn)
            try:
                mt = float(os.path.getmtime(os.path.join(src_dir, fn)))
            except OSError:
                mt = 0.0
            return (c_val, fn.lower(), mt)

        return [(key, max(chosen_map[key], key=_rank)) for key in sorted(chosen_map.keys())][:6]

    @classmethod
    def list_ref_sheets(cls) -> List[Dict[str, Any]]:
        root = get_ref_sheets_root(create=False)
        if not os.path.isdir(root):
            return []
        sets: List[Dict[str, Any]] = []
        for folder in sorted(os.listdir(root), reverse=True):
            fpath = os.path.join(root, folder)
            if not os.path.isdir(fpath):
                continue
            final_pairs = cls.select_final_angle_images(fpath)
            all_imgs = sorted(
                f for f in os.listdir(fpath)
                if os.path.isfile(os.path.join(fpath, f)) and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
            )
            detected_angles = len(final_pairs)
            sets.append({
                "folder": folder, "path": fpath, "count": len(all_imgs),
                "angle_count": detected_angles,
                "total_angles": detected_angles if detected_angles > 0 else 6,
                "images": [fn for _, fn in final_pairs],
            })
        return sets

    @staticmethod
    def lookup_dna_character(hint: str = "") -> Optional[Dict[str, Any]]:
        dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
        if not os.path.isdir(dna_root):
            return None
        low_hint = str(hint or "").strip().lower()
        first_entry = None
        for fname in sorted(os.listdir(dna_root)):
            if not fname.lower().endswith(".json"):
                continue
            try:
                with open(os.path.join(dna_root, fname), "r", encoding="utf-8", errors="ignore") as fh:
                    data = json.load(fh)
            except Exception:
                continue
            if not isinstance(data, dict):
                continue
            stem = os.path.splitext(fname)[0]
            name = str(data.get("name") or stem).strip()
            entry = {"name": name, "id": stem, "data": data}
            if first_entry is None:
                first_entry = entry
            if low_hint and (low_hint in name.lower() or low_hint in stem.lower()):
                return entry
        return first_entry if ("bae" in low_hint or "dna" in low_hint or not low_hint) else None

    @staticmethod
    def summarize_dna_prompt(dna_entry: Optional[Dict[str, Any]]) -> str:
        if not isinstance(dna_entry, dict):
            return ""
        data = dna_entry.get("data") or {}
        if isinstance(data.get("compiled_prompt"), str) and data["compiled_prompt"].strip():
            return data["compiled_prompt"].strip()
        dna = data.get("dna") if isinstance(data.get("dna"), dict) else data
        parts = [
            str(dna.get(k)).strip()
            for k in ("biological_sex", "age_range", "ethnicity", "hair_color", "hair_style", "eye_color", "body_type", "skin_tone", "outfit", "attire")
            if isinstance(dna.get(k), str) and str(dna.get(k)).strip() and str(dna.get(k)).strip().lower() not in ("auto", "none", "default")
        ]
        return ", ".join(parts)


    @classmethod
    def load_into_copycat(
        cls,
        folder: str,
        slot_start: int = 1,
        family_key: str = "",
        lane: int = 1,
        require_ready: bool = False,
        total_angles: Optional[int] = None,
    ) -> Dict[str, Any]:
        expected_total = (
            max(1, min(6, int(total_angles)))
            if total_angles is not None and int(total_angles) > 0
            else None
        )
        default_total = expected_total if expected_total is not None else 6
        raw_folder = str(folder or "").strip()
        clean_folder = os.path.basename(raw_folder)
        if (
            not raw_folder
            or not clean_folder
            or clean_folder in (".", "..")
            or "/" in raw_folder
            or "\\" in raw_folder
            or ".." in raw_folder
            or "\x00" in raw_folder
        ):
            return {
                "ok": False, "waiting": False, "completed_angles": 0,
                "total_angles": default_total, "error": "Invalid ref sheet folder name.",
            }
        ref_root_real = os.path.realpath(get_ref_sheets_root(create=False))
        raw_src_dir = os.path.join(ref_root_real, clean_folder)
        if os.path.islink(raw_src_dir):
            return {
                "ok": False, "waiting": False, "completed_angles": 0,
                "total_angles": default_total, "error": "Invalid ref sheet folder path.",
            }
        src_dir = os.path.realpath(raw_src_dir)
        try:
            in_root = (
                os.path.commonpath([os.path.normcase(ref_root_real), os.path.normcase(src_dir)])
                == os.path.normcase(ref_root_real)
            )
        except ValueError:
            in_root = False
        if not in_root or os.path.normcase(src_dir) == os.path.normcase(ref_root_real):
            return {
                "ok": False, "waiting": False, "completed_angles": 0,
                "total_angles": default_total, "error": "Ref sheet folder outside allowed root.",
            }
        if require_ready:
            cc_status = check_copycat_readiness(family_key=family_key, lane=lane)
            if not cc_status.get("ready"):
                reason = str(cc_status.get("reason") or "IP-Adapter weights missing")
                _lazy_emit_event(
                    "COPYCAT",
                    f"Auto-Copycat skipped for '{clean_folder}': {reason}.",
                    lane=lane,
                    write_log=True,
                )
                return {
                    "ok": False,
                    "skipped": True,
                    "weights_missing": not bool(cc_status.get("weights_ready")),
                    "waiting": False,
                    "folder": clean_folder,
                    "loaded": [],
                    "completed_angles": 0,
                    "total_angles": default_total,
                    "copycat_readiness": cc_status,
                    "status": f"Auto-Copycat skipped ({reason}).",
                    "error": reason,
                }
        if not os.path.isdir(src_dir):
            return {
                "ok": False, "waiting": True, "folder": clean_folder,
                "completed_angles": 0, "total_angles": default_total,
                "error": f"Waiting on renders (0/{default_total} ready — ref_sheets/{clean_folder} not created yet).",
            }
        final_pairs = cls.select_final_angle_images(src_dir)
        if not final_pairs:
            return {
                "ok": False, "waiting": True, "folder": clean_folder,
                "completed_angles": 0, "total_angles": default_total,
                "error": f"Waiting on renders (0/{default_total} ready inside ref_sheets/{clean_folder}).",
            }
        in_dir = None
        if folder_paths is not None and hasattr(folder_paths, "get_input_directory"):
            try:
                in_dir = folder_paths.get_input_directory()
            except Exception:
                in_dir = None
        if not in_dir:
            in_dir = os.path.join(os.path.dirname(get_ref_sheets_root(create=False)), "input")
        copycat_raw = os.path.join(in_dir, "ssg_suite", "copycat", "raw")
        os.makedirs(copycat_raw, exist_ok=True)
        existing_raw = set(os.listdir(copycat_raw)) if os.path.isdir(copycat_raw) else set()
        loaded: List[Dict[str, Any]] = []
        for idx, (angle_key, fname) in enumerate(final_pairs):
            m_num = _REF_SHEET_ANGLE_PREFIX_RE.match(angle_key)
            slot_offset = (int(m_num.group(1)) - 1) if m_num else idx
            slot_num = min(6, max(0, int(slot_start) + slot_offset))
            dst_name = f"ref_{clean_folder}_{fname}"
            if m_num:
                stale_prefix = f"ref_{clean_folder}_{m_num.group(1)}_"
                for prev_fn in list(existing_raw):
                    if prev_fn.startswith(stale_prefix) and prev_fn != dst_name:
                        try:
                            os.remove(os.path.join(copycat_raw, prev_fn))
                            existing_raw.discard(prev_fn)
                        except OSError:
                            pass
            shutil.copy2(os.path.join(src_dir, fname), os.path.join(copycat_raw, dst_name))
            existing_raw.add(dst_name)
            low_fn = fname.lower()
            is_face_mode = any(tok in low_fn for tok in ("closeup", "face", "waist_up", "05_", "06_"))
            loaded.append({
                "slot": slot_num, "angle_prefix": angle_key,
                "filename": dst_name, "source_filename": fname,
                "angle": os.path.splitext(fname)[0],
                "mode": "Face" if is_face_mode else "Full Frame",
            })
        completed = len(loaded)
        resolved_total = expected_total if expected_total is not None else completed
        return {
            "ok": True, "folder": clean_folder, "loaded": loaded,
            "completed_angles": completed, "total_angles": resolved_total,
            "complete": completed >= resolved_total, "waiting": completed < resolved_total,
            "status": (
                f"Loaded {completed}/{resolved_total} final angle(s) into Copycat"
                + (" (waiting for remaining shots)." if completed < resolved_total else ".")
            ),
        }



def build_ref_sheet_execution_plan(
    plan_data: Dict[str, Any],
    cmd_id: str,
    lane: int,
    auto_copycat: bool,
) -> Dict[str, Any]:
    """Builds the execution action bundle for an N-angle reference sheet run."""
    safe_char = str(plan_data.get("character_name") or "character")
    folder_name = str(plan_data.get("folder_name") or f"{safe_char}_{datetime.now().strftime('%m%d')}")
    folder_rel = str(plan_data.get("folder_rel") or f"ref_sheets/{folder_name}")
    angles_plan = list(plan_data.get("angles") or [])
    total_angles = max(1, len(angles_plan)) if angles_plan else int(plan_data.get("total_angles") or 6)
    gen_protected = bool(plan_data.get("gen_protected", False))
    force_prompt = bool(plan_data.get("force_overwrite", False))
    dialect_key = str(plan_data.get("dialect_key") or "sdxl_prose")
    family_key = str(plan_data.get("family_key") or "")

    effective_auto_copycat = bool(auto_copycat)
    auto_copycat_skipped = False
    auto_copycat_skip_reason = ""
    copycat_readiness: Optional[Dict[str, Any]] = None
    if effective_auto_copycat:
        copycat_readiness = check_copycat_readiness(family_key=family_key, lane=lane)
        if not copycat_readiness.get("ready"):
            effective_auto_copycat = False
            auto_copycat_skipped = True
            auto_copycat_skip_reason = str(copycat_readiness.get("reason") or "IP-Adapter weights missing")
            _lazy_emit_event(
                "COPYCAT",
                f"Auto-Copycat disabled for ref sheet '{folder_name}': {auto_copycat_skip_reason}.",
                lane=lane,
                write_log=True,
            )

    actions: List[Dict[str, Any]] = [
        {"type": "configure_assistant", "config": {"active": True, "armed": True, "stage_depth": "Pass 0 + Detailer"}},
        {"type": "set_module_bypass", "target": "SSGCatfishin", "bypass": False},
        {"type": "set_module_bypass", "target": "SSGPuppeteer", "bypass": True},
        {"type": "set_module_bypass", "target": "SSGSpitShine", "bypass": True},
        {
            "type": "queue_ref_sheet_batch",
            "character_name": safe_char, "folder_name": folder_name, "folder_rel": folder_rel,
            "output_dir": os.path.join(get_ref_sheets_root(create=False), folder_name),
            "dialect_key": dialect_key, "family_key": family_key,
            "auto_copycat": effective_auto_copycat,
            "auto_copycat_skipped": auto_copycat_skipped,
            "auto_copycat_skip_reason": auto_copycat_skip_reason,
            "dna_name": plan_data.get("dna_name"), "angles": angles_plan,
            "total_angles": total_angles,
            "prompt_blocked_by_generator": gen_protected, "force_overwrite": force_prompt,
        },
    ]

    angle_noun = "angle" if total_angles == 1 else "angles"
    banner_angles = f"{total_angles} {'ANGLE' if total_angles == 1 else 'ANGLES'}"
    if gen_protected:
        reply = (
            f"Prepared {total_angles}-angle ref set for '{safe_char}' -> output/{folder_rel}/ ({dialect_key}), "
            "but Lip Service Generator is ARMED (Hard Generator Protection blocked overwrite). Disarm Generator or say 'override generator'."
        )
        spoken = f"Ref set for {safe_char} is paused because Lip Service Generator is armed."
    else:
        if auto_copycat_skipped:
            cc_note = f"with Auto-Copycat skipped ({auto_copycat_skip_reason})"
            spoken_cc = "with Auto Copycat skipped because I P Adapter weights are missing"
        elif effective_auto_copycat:
            cc_note = "with live Copycat auto-populate"
            spoken_cc = cc_note
        else:
            cc_note = "without Copycat auto-populate"
            spoken_cc = cc_note
        reply = f"Starting {total_angles}-angle ref set for '{safe_char}' ({dialect_key}) {cc_note} -> output/{folder_rel}/."
        spoken = f"Starting {total_angles} {angle_noun} ref set for {safe_char} {spoken_cc}, saving to {folder_name}."
    return {
        "ok": True, "matched": True, "intent": "ref_sheet", "command_id": cmd_id, "lane": int(lane),
        "generator_protected": gen_protected, "awaiting_followup": False, "expect_voice_reply": False,
        "banner": f"REF SHEET: {safe_char.upper()} ({banner_angles}{' · AUTO CC' if effective_auto_copycat else (' · CC SKIPPED' if auto_copycat_skipped else '')})",
        "actions": actions,
        "ref_sheet": {
            "folder_name": folder_name, "folder_rel": folder_rel, "dialect_key": dialect_key,
            "family_key": family_key,
            "auto_copycat": effective_auto_copycat,
            "auto_copycat_skipped": auto_copycat_skipped,
            "auto_copycat_skip_reason": auto_copycat_skip_reason,
            "copycat_readiness": copycat_readiness,
            "total_angles": total_angles,
            "angles": angles_plan,
        },
        "reply": reply, "spoken_reply": _lazy_sanitize_spoken_reply(spoken),
    }



def plan_ref_sheet(
    cmd: str,
    low: str,
    cmd_id: str,
    lane: int,
    snap: Dict[str, Any],
    gctx: Dict[str, Any],
    gen_armed: bool,
    force_prompt: bool,
    auto_copycat_override: Optional[bool] = None,
) -> Dict[str, Any]:
    """Plans a 6-angle default or custom N-shot character reference sheet."""
    m = re.search(r"\b(?:for|of)\s+(.+)$", cmd, flags=re.IGNORECASE)
    raw_hint = m.group(1).strip(" .!?'\"") if m else ""
    char_hint = re.sub(
        r"\b(?:with(?:out)?|skip|no|auto[\s-]*populate|auto)\s+copycat.*$", "", raw_hint, flags=re.IGNORECASE
    )
    char_hint = re.sub(r"[:(\[].*$", "", char_hint).strip(" ,.!?'\"")
    if char_hint:
        stripped_angles = char_hint
        for _, pat in _ANGLE_KEYWORD_PATTERNS:
            stripped_angles = pat.sub("", stripped_angles)
        stripped_angles = re.sub(
            r"\b(?:and|or|with|only|just|views?|shots?|angles?|images?|pics?)\b",
            "",
            stripped_angles,
            flags=re.IGNORECASE,
        )
        stripped_angles = re.sub(r"[\s,;&/-]+", "", stripped_angles)
        if not stripped_angles:
            char_hint = ""

    roster = list(gctx.get("lora_roster") or snap.get("lora_stack") or []) + list(snap.get("regional_lora_stack") or [])
    chosen_lora = None
    for item in roster:
        if not isinstance(item, dict) or item.get("enabled") is False:
            continue
        lname = str(item.get("name") or item.get("file") or item.get("lora_name") or "").strip()
        if char_hint and lname and char_hint.lower() in lname.lower():
            chosen_lora = item
            break
        if chosen_lora is None and lname:
            chosen_lora = item

    wants_dna = bool("bae" in low or "dna" in low)
    dna_entry = RefSheetHelper.lookup_dna_character(char_hint) if wants_dna else None
    char_name = char_hint or "character"
    if chosen_lora and (not char_hint or "loaded lora" in char_hint.lower() or "my lora" in char_hint.lower()):
        char_name = os.path.splitext(os.path.basename(str(chosen_lora.get("name") or chosen_lora.get("file") or "character")))[0]
    dna_desc = RefSheetHelper.summarize_dna_prompt(dna_entry) if wants_dna else ""
    if dna_entry and wants_dna and not char_hint:
        char_name = dna_entry.get("name") or char_name

    safe_char = _safe_slug(char_name, "character")
    folder_name = _resolve_unique_ref_sheet_folder(safe_char)
    folder_rel = f"ref_sheets/{folder_name}"

    bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
    omnibus_models = gctx.get("omnibus_models") if isinstance(gctx.get("omnibus_models"), dict) else {}
    omnibus_lanes = gctx.get("omnibus_lanes") if isinstance(gctx.get("omnibus_lanes"), dict) else {}
    lane_key_str = str(int(lane))
    model_hint = str(
        gctx.get("model_name")
        or omnibus_models.get(lane_key_str)
        or snap.get("model_name")
        or ""
    )
    gctx_fam = str(gctx.get("active_family") or "").strip()
    snap_fam = str(snap.get("family_key") or "").strip()
    omni_fam = str(omnibus_lanes.get(lane_key_str) or "").strip()
    _generic_fams = {"", "auto", "none", "unknown", "unfiltered", "sdxl_base"}
    raw_fam_candidate = ""
    for cand_f in (gctx_fam, omni_fam, snap_fam):
        if cand_f and cand_f.lower() not in _generic_fams:
            raw_fam_candidate = cand_f
            break
    if not raw_fam_candidate:
        raw_fam_candidate = gctx_fam or omni_fam or snap_fam


    gctx_dial = str(gctx.get("active_dialect") or "").strip()
    snap_dial = str(snap.get("dialect") or "").strip()
    _generic_dials = {"", "auto", "standard", "prose"}
    dial_hint = ""
    for cand_d in (gctx_dial, snap_dial):
        if cand_d and cand_d.lower() not in _generic_dials:
            dial_hint = cand_d
            break
    if not dial_hint:
        dial_hint = snap_dial or gctx_dial

    family_key = _lazy_resolve_model_family_key(
        raw_family=raw_fam_candidate,
        model_hint=model_hint, dialect_hint=dial_hint, bus_lane=bus_lane,
    )
    dialect_key = resolve_ref_sheet_dialect_key(
        family_key=family_key, dialect_hint=dial_hint, model_hint=model_hint, bus_lane=bus_lane,
    )
    dialects_map = load_ref_sheet_angle_presets().get("dialects") or {}
    bucket = dialects_map.get(dialect_key) or dialects_map.get("sdxl_prose") or next(iter(dialects_map.values()), {})
    default_neg = str(bucket.get("default_negative") or "")

    req_count, req_angles = parse_ref_sheet_shot_request(cmd, low)
    selected_entries = select_ref_sheet_angles(
        list(bucket.get("angles") or []),
        requested_count=req_count,
        requested_angles=req_angles,
    )

    angles_plan: List[Dict[str, Any]] = []
    for entry in selected_entries:
        aid = str(entry.get("angle_id") or "").strip()
        aprompt = str(entry.get("prompt") or "").strip()
        if dna_desc:
            aprompt = f"{dna_desc}, {aprompt}"
        aneg = str(entry.get("negative") if "negative" in entry else default_neg)
        angles_plan.append({
            "angle_id": aid, "label": str(entry.get("label") or aid),
            "copycat_mode": str(entry.get("copycat_mode") or ("Face" if aid in ("05_waist_up_happy", "06_face_closeup_stern") else "Full Frame")),
            "prompt": aprompt, "negative": aneg,
            "subfolder": folder_rel, "filename_prefix": f"{folder_rel}/{aid}",
            "pass0_qc": True, "catfishin_qc": True,
        })

    total_angles = len(angles_plan)
    gen_protected = bool(gen_armed and not force_prompt)
    plan_data = {
        "character_name": safe_char, "folder_name": folder_name, "folder_rel": folder_rel,
        "dialect_key": dialect_key, "family_key": family_key,
        "dna_name": dna_entry.get("name") if dna_entry else None,
        "total_angles": total_angles,
        "angles": angles_plan, "gen_protected": gen_protected, "force_overwrite": force_prompt,
    }
    explicit_auto = auto_copycat_override
    if explicit_auto is None:
        if re.search(r"\b(?:no\s+copycat|without\s+copycat|skip\s+copycat)\b", low):
            explicit_auto = False
        elif re.search(r"\b(?:with\s+(?:auto[\s-]*)?copycat|auto[\s-]*populate\s+copycat|auto\s+copycat)\b", low):
            explicit_auto = True
    if explicit_auto is not None:
        return build_ref_sheet_execution_plan(plan_data, cmd_id, lane, auto_copycat=bool(explicit_auto))

    angle_word = "angle" if total_angles == 1 else "angles"
    reply = (
        f"Ref set ready -> output/{folder_rel}/ ({total_angles} {angle_word} · {dialect_key} · {family_key}). "
        "Want me to auto-populate Copycat as each shot finishes? (Yes / No)"
    )
    spoken = f"Ref set ready for {safe_char}, {total_angles} {angle_word}, folder {folder_name}, using {dialect_key}. Want me to auto populate Copycat as each shot finishes?"
    return {
        "ok": True, "matched": True, "intent": "ref_sheet", "sub_intent": "confirm_copycat",
        "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
        "awaiting_followup": True, "followup_kind": "ref_sheet_confirm", "expect_voice_reply": True,
        "banner": f"CONFIRM REF SHEET: {folder_name.upper()} ({total_angles} {'ANGLE' if total_angles == 1 else 'ANGLES'})",
        "actions": [],
        "ref_sheet": {
            "folder_name": folder_name, "folder_rel": folder_rel, "dialect_key": dialect_key,
            "family_key": family_key, "total_angles": total_angles, "angles": angles_plan,
        },
        "next_pending": {"kind": "ref_sheet_confirm", "lane": int(lane), "plan_data": plan_data},
        "reply": reply, "spoken_reply": _lazy_sanitize_spoken_reply(spoken),
    }

