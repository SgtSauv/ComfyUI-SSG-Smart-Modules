# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_mobile_routes.py
# Status: Zero-Canvas Mobile Companion (/ssg/mobile) & Standalone Big Red Button (/ssg/brb) Backend Routes, Model-Aware Bootstrap, Scoped Gallery & Report Endpoints
# ==========================================================================

import os
import re
import json
import time
import uuid
import asyncio
import threading
import urllib.parse
from datetime import datetime
import aiohttp
from aiohttp import web

try:
    import folder_paths
except Exception:
    folder_paths = None

try:
    import server
except Exception:
    server = None

try:
    import comfy.samplers
except Exception:
    comfy = None

from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_all_specs_dict,
    get_model_family_spec,
    get_sampling_defaults,
    is_aux_clip_required,
)
try:
    from ssg_prompt_core import get_user_ssg_dir as _core_get_user_ssg_dir
except ImportError:
    from .ssg_prompt_core import get_user_ssg_dir as _core_get_user_ssg_dir
try:
    from ssg_vram_lock import format_vram_lock_error, get_overseer_vram_lock
except ImportError:
    from .ssg_vram_lock import format_vram_lock_error, get_overseer_vram_lock

CURRENT_CORE_DIR = os.path.dirname(os.path.abspath(__file__))
PACK_ROOT_DIR = os.path.abspath(os.path.join(CURRENT_CORE_DIR, "..", ".."))
WEB_MOBILE_DIR = os.path.join(PACK_ROOT_DIR, "data", "web_apps", "mobile")
WEB_MOBILE_ICONS_DIR = os.path.join(WEB_MOBILE_DIR, "icons")
DATA_DECKS_DIR = os.path.join(PACK_ROOT_DIR, "data", "decks")

ALLOWED_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp"})

MOBILE_STACK_SLUGS = {
    "omnibus": "models",
    "lora": "lora",
    "lip_service": "lip_service",
    "hold_my_beer": "hold_my_beer",
    "catfishin": "catfishin",
    "spit_shine": "spit_shine",
    "money_shot": "money_shot",
}


def _mk_chip(cid, name, icon, **patch):
    base = {
        "exposure": 0.0, "brightness": 0.0, "contrast": 1.0, "highlights": 0.0,
        "shadows": 0.0, "whites": 0.0, "blacks": 0.0, "saturation": 1.0,
        "vibrance": 0.0, "hue": 0.0, "color_temperature": 0.0, "color_tint": 0.0,
        "sharpness": 0.0, "micro_clarity": 0.0, "vignette": 0.0,
        "halation_amount": 0.20, "halation_threshold": 0.85,
        "grain_amount": 0.15, "grain_size": "35mm", "letterbox_aspect": "None",
    }
    base.update(patch)
    return {"id": cid, "name": name, "icon": icon, "patch": base}


# Exact 20 Quick Chips matching web/js/ssg_spit_shine.js (MASTER_PHOTO_PRESETS)
SPIT_SHINE_QUICK_CHIPS = [
    _mk_chip("normal", "Normal / Neutral", "⚖"),
    _mk_chip("commercial_clean", "True Color Clean", "💎", exposure=0.05, brightness=0.02, contrast=1.08, highlights=0.05, shadows=0.05, whites=0.05, blacks=-0.05, saturation=1.05, vibrance=0.15, color_temperature=2.0, color_tint=-2.0, sharpness=0.25, micro_clarity=0.15, vignette=0.05, halation_amount=0.05, halation_threshold=0.92, grain_amount=0.05),
    _mk_chip("monochrome", "B&W Fine Art", "🏁", contrast=1.25, highlights=0.10, shadows=-0.15, whites=0.05, blacks=-0.10, saturation=0.0, vibrance=-1.0, color_anchor_strength=0.0, sharpness=0.30, micro_clarity=0.25, vignette=0.15, halation_amount=0.0, halation_threshold=0.90, grain_amount=0.20),
    _mk_chip("low_key", "Noir Low-Key", "🌑", exposure=-0.60, brightness=-0.10, contrast=1.40, highlights=-0.10, shadows=-0.30, blacks=-0.25, saturation=0.65, vibrance=-0.20, color_temperature=-18.0, color_tint=12.0, sharpness=0.35, micro_clarity=0.30, vignette=0.45, halation_amount=0.10, halation_threshold=0.88, grain_amount=0.25, grain_size="16mm"),
    _mk_chip("high_key", "High Key Soft", "🕊", exposure=0.55, brightness=0.12, contrast=0.88, highlights=0.20, shadows=0.25, whites=0.20, blacks=0.10, saturation=1.10, vibrance=0.20, color_temperature=6.0, color_tint=-4.0, sharpness=0.05, micro_clarity=-0.15, halation_amount=0.35, halation_threshold=0.75, grain_amount=0.08),
    _mk_chip("portra_nostalgia", "Portra 400 Soft", "🎞", exposure=0.08, brightness=0.04, contrast=0.95, highlights=-0.10, shadows=0.14, whites=-0.06, blacks=0.08, saturation=0.92, vibrance=0.12, color_temperature=16.0, color_tint=6.0, sharpness=0.15, micro_clarity=0.05, vignette=0.12, halation_amount=0.25, halation_threshold=0.80, grain_amount=0.18),
    _mk_chip("golden_hour", "Golden Hour Boho", "🌅", exposure=0.12, brightness=0.02, contrast=1.10, highlights=0.15, shadows=0.08, whites=0.05, blacks=-0.04, saturation=1.15, vibrance=0.25, color_temperature=38.0, color_tint=10.0, sharpness=0.20, micro_clarity=0.10, vignette=0.18, halation_amount=0.30, halation_threshold=0.78, grain_amount=0.12),
    _mk_chip("cool_editorial", "Cool Editorial", "❄", exposure=0.10, contrast=1.20, highlights=0.12, shadows=-0.08, whites=0.08, blacks=-0.05, saturation=1.05, vibrance=0.18, color_temperature=-26.0, color_tint=-6.0, sharpness=0.30, micro_clarity=0.25, vignette=0.10, halation_amount=0.10, halation_threshold=0.90, grain_amount=0.10),
    _mk_chip("matte_film", "Matte Faded Film", "📼", exposure=-0.05, brightness=0.03, contrast=0.90, highlights=-0.18, shadows=0.22, whites=-0.15, blacks=0.24, saturation=0.82, vibrance=-0.12, color_temperature=14.0, color_tint=4.0, sharpness=0.10, vignette=0.20, halation_amount=0.22, halation_threshold=0.82, grain_amount=0.22),
    _mk_chip("bleach_bypass", "Bleach Bypass", "⚡", exposure=0.15, contrast=1.45, highlights=0.25, shadows=-0.20, whites=0.15, blacks=-0.15, saturation=0.40, vibrance=-0.60, color_temperature=-15.0, color_tint=5.0, sharpness=0.40, micro_clarity=0.35, vignette=0.30, halation_amount=0.05, halation_threshold=0.92, grain_amount=0.24),
    _mk_chip("teal_orange", "Cinematic Teal/Orange", "🎬", exposure=0.05, contrast=1.28, highlights=0.12, shadows=-0.16, whites=0.08, blacks=-0.12, saturation=1.20, vibrance=0.30, hue=4.0, color_temperature=-18.0, color_tint=14.0, sharpness=0.28, micro_clarity=0.22, vignette=0.24, halation_amount=0.20, halation_threshold=0.84, grain_amount=0.14),
    _mk_chip("moody_pacific", "Moody Earth / Forest", "🌲", exposure=-0.15, brightness=-0.04, contrast=1.15, highlights=-0.20, shadows=0.08, whites=-0.12, blacks=-0.06, saturation=0.88, vibrance=0.10, hue=-6.0, color_temperature=-10.0, color_tint=-12.0, sharpness=0.22, micro_clarity=0.18, vignette=0.28, halation_amount=0.12, halation_threshold=0.86, grain_amount=0.16),
    _mk_chip("vintage_kodachrome", "Retro Kodachrome", "📸", exposure=0.10, contrast=1.30, highlights=0.14, shadows=-0.12, whites=0.10, blacks=-0.08, saturation=1.25, vibrance=0.35, hue=2.0, color_temperature=24.0, color_tint=12.0, sharpness=0.25, micro_clarity=0.15, vignette=0.22, halation_amount=0.35, halation_threshold=0.78, grain_amount=0.22),
    _mk_chip("fuji_pastel", "Fuji Astia Pastel", "🌸", exposure=0.18, brightness=0.05, contrast=0.92, highlights=0.08, shadows=0.12, whites=0.04, blacks=0.06, saturation=0.95, vibrance=0.18, hue=-2.0, color_temperature=8.0, color_tint=-6.0, sharpness=0.12, micro_clarity=-0.08, vignette=0.06, halation_amount=0.26, halation_threshold=0.80, grain_amount=0.10),
    _mk_chip("cross_process", "Cross-Processed", "🧪", exposure=0.10, contrast=1.35, highlights=0.22, shadows=-0.18, whites=0.15, blacks=-0.14, saturation=1.30, vibrance=0.40, hue=15.0, color_temperature=-20.0, color_tint=30.0, sharpness=0.30, micro_clarity=0.28, vignette=0.32, halation_amount=0.15, halation_threshold=0.85, grain_amount=0.20),
    _mk_chip("sun_drenched", "Sun-Drenched Riviera", "☀️", exposure=0.25, brightness=0.06, contrast=1.05, highlights=0.22, shadows=0.08, whites=0.16, saturation=1.18, vibrance=0.28, hue=-1.0, color_temperature=32.0, color_tint=6.0, sharpness=0.18, micro_clarity=0.08, vignette=0.14, halation_amount=0.40, halation_threshold=0.74, grain_amount=0.10),
    _mk_chip("cyber_neon", "Cyber Neon Night", "🏙", exposure=-0.20, brightness=-0.05, contrast=1.38, highlights=0.20, shadows=-0.25, whites=0.10, blacks=-0.20, saturation=1.35, vibrance=0.50, hue=-12.0, color_temperature=-40.0, color_tint=35.0, sharpness=0.35, micro_clarity=0.30, vignette=0.38, halation_amount=0.35, halation_threshold=0.76, grain_amount=0.15),
    _mk_chip("sepia", "Archival Sepia", "📜", exposure=-0.10, contrast=1.10, highlights=-0.05, shadows=0.10, blacks=0.05, saturation=0.35, vibrance=-0.50, color_temperature=45.0, color_tint=10.0, color_anchor_strength=0.0, sharpness=0.10, micro_clarity=0.10, vignette=0.25, halation_amount=0.12, halation_threshold=0.86, grain_amount=0.20),
    _mk_chip("vibrant_pop", "Vibrant Pop", "💥", exposure=0.06, contrast=1.24, highlights=0.08, shadows=-0.06, whites=0.06, blacks=-0.08, saturation=1.38, vibrance=0.48, color_temperature=6.0, sharpness=0.25, micro_clarity=0.20, vignette=0.15, halation_amount=0.15, halation_threshold=0.88, grain_amount=0.08),
    _mk_chip("anamorphic_cinema", "Anamorphic Scope", "📽", contrast=1.22, highlights=0.12, shadows=-0.14, whites=0.08, blacks=-0.10, saturation=1.12, vibrance=0.20, color_temperature=-14.0, color_tint=8.0, sharpness=0.24, micro_clarity=0.18, vignette=0.28, halation_amount=0.30, halation_threshold=0.80, grain_amount=0.16, letterbox_aspect="2.39:1"),
]
def _get_user_ssg_dir() -> str:
    return _core_get_user_ssg_dir()


def _get_output_base_dir(output_dir: str = None) -> str:
    if output_dir:
        return os.path.abspath(output_dir)
    if folder_paths is not None and hasattr(folder_paths, "get_output_directory"):
        return folder_paths.get_output_directory()
    return os.path.abspath(os.path.join(PACK_ROOT_DIR, "..", "..", "output"))


def _read_json_file(path: str, default):
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, type(default)):
                return data
    except Exception as e:
        print(f"[SSG Mobile Routes Warning] Failed reading {path}: {e}")
    return default


def is_within_root(target_path: str, allowed_root: str) -> bool:
    """Strictly verifies realpath containment inside allowed_root."""
    try:
        real_root = os.path.realpath(allowed_root)
        real_target = os.path.realpath(target_path)
        return os.path.commonpath([real_root, real_target]) == real_root
    except (ValueError, OSError):
        return False


MOBILE_APP_SESSION_DIRS = {
    "brb": "BRB",
    "matrix_sweep": "Matrix_Sweep",
    "casting_couch": "Casting_Couch",
}
_SESSION_ALLOC_LOCK = threading.Lock()
_SESSION_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SESSION_SUBPATH_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})/([1-9]\d*)$")


def normalize_session_subpath(subfolder: str) -> str:
    """
    Validates and normalizes a mobile app session subfolder strictly matching
    '<YYYY-MM-DD>/<positive_int>' (e.g. '2026-12-09/1').
    Raises ValueError on any traversal, malformed date, or non-positive session number.
    """
    raw = str(subfolder or "").replace("\\", "/").strip().strip("/")
    if not raw or "\x00" in raw or ":" in raw or ".." in raw:
        raise ValueError(f"Invalid session subfolder: {subfolder!r}")
    m = _SESSION_SUBPATH_RE.fullmatch(raw)
    if not m:
        raise ValueError(
            f"Session subfolder must match '<YYYY-MM-DD>/<session_num>', got: {subfolder!r}"
        )
    date_part, sess_part = m.group(1), m.group(2)
    try:
        datetime.strptime(date_part, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid calendar date in session subfolder: {subfolder!r}") from exc
    sess_num = int(sess_part)
    if sess_num < 1:
        raise ValueError(f"Session number must be positive: {subfolder!r}")
    return f"{date_part}/{sess_num}"


def _parse_current_session_for_date(current_session, expected_date: str):
    """
    Accepts either a positive integer/numeric string (e.g. 2 or '2') or a
    '<YYYY-MM-DD>/<session_num>' string matching expected_date.
    Returns int session number or None.
    """
    if current_session is None:
        return None
    raw = str(current_session).replace("\\", "/").strip().strip("/")
    if not raw:
        return None
    if raw.isdigit():
        num = int(raw)
        return num if num >= 1 else None
    m = _SESSION_SUBPATH_RE.fullmatch(raw)
    if m and m.group(1) == expected_date:
        num = int(m.group(2))
        return num if num >= 1 else None
    return None


def resolve_mobile_session(
    app: str,
    current_session=None,
    create_new: bool = False,
    output_dir: str = None,
    date_str: str = None,
    create_dir: bool = False,
) -> dict:
    """
    Resolves (and optionally creates on disk when create_dir=True) a dated
    sequential integer session folder under:
      ComfyUI/output/mobile_apps/<AppDir>/<YYYY-MM-DD>/<session_num>/
    where app is one of ('brb', 'matrix_sweep', 'casting_couch').
    """
    clean_app = str(app or "").strip().lower()
    if clean_app not in MOBILE_APP_SESSION_DIRS:
        raise ValueError(
            f"Unsupported mobile session app: {app!r}. Expected one of {sorted(MOBILE_APP_SESSION_DIRS)}"
        )

    today_str = str(date_str or "").strip() or datetime.now().strftime("%Y-%m-%d")
    if not _SESSION_DATE_RE.fullmatch(today_str):
        raise ValueError(f"Invalid session date format: {today_str!r}")
    datetime.strptime(today_str, "%Y-%m-%d")

    app_dir_name = MOBILE_APP_SESSION_DIRS[clean_app]
    base_out = _get_output_base_dir(output_dir)
    app_root = os.path.realpath(os.path.join(base_out, "mobile_apps", app_dir_name))
    day_dir = os.path.join(app_root, today_str)
    if not is_within_root(day_dir, app_root):
        raise ValueError("Resolved session date directory escapes app root")

    with _SESSION_ALLOC_LOCK:
        if create_dir:
            os.makedirs(day_dir, exist_ok=True)
        parsed_current = _parse_current_session_for_date(current_session, today_str)
        chosen_num = None
        if not create_new and parsed_current is not None:
            chosen_num = parsed_current

        if chosen_num is None:
            existing_nums = []
            if os.path.isdir(day_dir):
                try:
                    for entry in os.listdir(day_dir):
                        if entry.isdigit() and int(entry) >= 1:
                            full_entry = os.path.join(day_dir, entry)
                            if os.path.isdir(full_entry):
                                existing_nums.append(int(entry))
                except OSError:
                    existing_nums = []
            max_disk = max(existing_nums) if existing_nums else 0
            if create_new and parsed_current is not None:
                chosen_num = max(max_disk, parsed_current) + 1
            else:
                chosen_num = max_disk + 1

        session_dir = os.path.join(day_dir, str(chosen_num))
        if not is_within_root(session_dir, app_root):
            raise ValueError("Resolved session directory escapes app root")
        if create_dir:
            os.makedirs(session_dir, exist_ok=True)

    rel_path = f"{today_str}/{chosen_num}"
    return {
        "status": "success",
        "app": clean_app,
        "date": today_str,
        "session": chosen_num,
        "rel_path": rel_path,
        "subfolder": f"mobile_apps/{app_dir_name}/{rel_path}",
    }


def resolve_scoped_root(scope: str, output_dir: str = None) -> tuple:
    clean_scope = str(scope or "").strip().lower()
    base_out = _get_output_base_dir(output_dir)
    if clean_scope == "mobile":
        return "mobile", os.path.realpath(os.path.join(base_out, "mobile")), "mobile"
    if clean_scope in MOBILE_APP_SESSION_DIRS:
        app_dir = MOBILE_APP_SESSION_DIRS[clean_scope]
        return (
            clean_scope,
            os.path.realpath(os.path.join(base_out, "mobile_apps", app_dir)),
            f"mobile_apps/{app_dir}",
        )
    raise ValueError(f"Unsupported gallery scope: {scope!r}")


def derive_catfishin_matrix_defaults(family_key: str) -> dict:
    """
    Derives Catfishin' solver defaults strictly from ssg_model_matrix.py when a
    model has no saved catfishin_memory record in model_pairings.json.
    """
    spec = get_model_family_spec(family_key)
    base_steps = int(getattr(spec, "baseline_steps", 25) or 25)
    base_cfg = float(getattr(spec, "baseline_cfg", 6.0) or 6.0)
    base_sampler = str(getattr(spec, "baseline_sampler", "euler") or "euler")
    base_scheduler = str(getattr(spec, "baseline_scheduler", "simple") or "simple")
    c_steps = max(8, min(14, base_steps // 2))
    c_denoise = 0.25 if base_cfg <= 1.2 else 0.30
    return {
        "steps": c_steps,
        "cfg": base_cfg,
        "denoise": c_denoise,
        "sampler_name": base_sampler,
        "scheduler": base_scheduler,
    }


def _load_lip_service_canvas_options() -> dict:
    canvas_path = os.path.join(DATA_DECKS_DIR, "deck_global_canvas.json")
    deck = _read_json_file(canvas_path, {})
    base_mediums, framing_ratios, shot_framing, vantage_composition, lens_aperture = [], [], [], [], []
    for sec in deck.get("sections", []):
        if not isinstance(sec, dict):
            continue
        sec_id = str(sec.get("section_id") or "").strip().lower()
        cards = sec.get("cards", []) or []
        if sec_id == "base_mediums":
            base_mediums = [
                {"card_id": c.get("card_id"), "label": c.get("label")}
                for c in cards if isinstance(c, dict) and c.get("card_id")
            ]
        elif sec_id == "framing_ratios":
            framing_ratios = [
                {"card_id": c.get("card_id"), "label": c.get("label"), "aspect_ratio": c.get("aspect_ratio", "1:1")}
                for c in cards if isinstance(c, dict) and c.get("card_id")
            ]
        elif sec_id == "shot_framing":
            shot_framing = [
                {"card_id": c.get("card_id"), "label": c.get("label")}
                for c in cards if isinstance(c, dict) and c.get("card_id")
            ]
        elif sec_id == "vantage_composition":
            vantage_composition = [
                {"card_id": c.get("card_id"), "label": c.get("label")}
                for c in cards if isinstance(c, dict) and c.get("card_id")
            ]
        elif sec_id == "lens_aperture":
            lens_aperture = [
                {"card_id": c.get("card_id"), "label": c.get("label")}
                for c in cards if isinstance(c, dict) and c.get("card_id")
            ]
    return {
        "base_mediums": base_mediums,
        "framing_ratios": framing_ratios,
        "shot_framing": shot_framing,
        "vantage_composition": vantage_composition,
        "lens_aperture": lens_aperture,
        "content_ratings": ["SFW Only", "NSFW", "Both"],
        "cast_pairings": ["Auto/Any", "Hetero", "Yuri", "BL", "Futa"],
        "harmony_modes": ["harmony", "chaos"],
    }


def _collect_saved_stacks() -> dict:
    stacks_root = os.path.join(_get_user_ssg_dir(), "stacks")
    out = {}
    for slug in MOBILE_STACK_SLUGS.values():
        slug_dir = os.path.join(stacks_root, slug)
        files = []
        if os.path.isdir(slug_dir):
            try:
                files = sorted(
                    f for f in os.listdir(slug_dir)
                    if f.lower().endswith(".json") and os.path.isfile(os.path.join(slug_dir, f))
                )
            except Exception:
                files = []
        out[slug] = files
    return out
MOBILE_CATALOG_CACHE_VERSION = 4
_CATALOG_CACHE_LOCK = threading.RLock()
_DISK_CATALOG_CACHE = None
_DISK_CATALOG_CACHE_PATH = None
_DISK_CATALOG_CACHE_MTIME = 0.0
_CATALOG_WARMUP_STARTED = False

VALID_VARIANT_BADGES = frozenset({"RAW", "TURBO", "LIGHTNING", "DISTILLED", "FAST", "BASE"})

_FAMILY_VARIANT_MAP = {
    "krea2_raw": "RAW",
    "krea2_turbo": "TURBO",
    "sdxl_lightning": "LIGHTNING",
    "sdxl_turbo": "TURBO",
    "flux3_klein_distilled": "DISTILLED",
    "flux_schnell": "DISTILLED",
    "flux_fast": "FAST",
    "z_image_turbo": "TURBO",
    "qwen_image_21_turbo": "TURBO",
    "chroma_turbo": "TURBO",
    "sd35_large_turbo": "TURBO",
    "moss_image_turbo": "TURBO",
    "ernie_image_turbo": "TURBO",
    "anima_turbo": "TURBO",
}

_RE_VAR_LIGHTNING = re.compile(r"(?:^|[_\-\s./()\[\]])lightning(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)
_RE_VAR_TURBO = re.compile(r"(?:^|[_\-\s./()\[\]])turbo(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)
_RE_VAR_DISTILLED = re.compile(r"(?:^|[_\-\s./()\[\]])(?:distill(?:ed)?|schnell)(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)
_RE_VAR_RAW = re.compile(r"(?:^|[_\-\s./()\[\]])raw(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)
_RE_VAR_FAST = re.compile(r"(?:^|[_\-\s./()\[\]])(?:hyper|fast|flash|dmd2|lcm)(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)
_RE_VAR_BASE = re.compile(r"(?:^|[_\-\s./()\[\]])base(?:$|[_\-\s./()\[\]\d])", re.IGNORECASE)


def resolve_model_variant_badge(family_key: str = "", file_name_or_meta="") -> str:
    """
    Resolves a standardized uppercase architecture variant tag:
    "RAW", "TURBO", "LIGHTNING", "DISTILLED", "FAST", "BASE", or None if indeterminate.
    """
    clean_family = str(family_key or "").strip().lower()
    explicit_badge = None
    probe_parts = []

    if isinstance(file_name_or_meta, dict):
        pre = str(file_name_or_meta.get("variant_badge") or "").strip().upper()
        if pre in VALID_VARIANT_BADGES:
            explicit_badge = pre
        raw_json = file_name_or_meta.get("raw_json") if isinstance(file_name_or_meta.get("raw_json"), dict) else {}
        model_obj = raw_json.get("model") if isinstance(raw_json.get("model"), dict) else {}
        for sf in (
            file_name_or_meta.get("name"),
            file_name_or_meta.get("path"),
            file_name_or_meta.get("file"),
            file_name_or_meta.get("stem"),
            file_name_or_meta.get("folder"),
            file_name_or_meta.get("base_model"),
            file_name_or_meta.get("baseModel"),
            raw_json.get("baseModel"),
            raw_json.get("base_model"),
            raw_json.get("name"),
            model_obj.get("name"),
        ):
            if isinstance(sf, str) and sf.strip() and sf.strip().lower() not in ("unknown", "none"):
                probe_parts.append(sf.strip())
        for af in (
            file_name_or_meta.get("tags"),
            file_name_or_meta.get("category_tags"),
            file_name_or_meta.get("triggers"),
            raw_json.get("tags"),
            raw_json.get("trainedWords"),
            model_obj.get("tags"),
        ):
            if isinstance(af, (list, tuple, set)):
                for item in af:
                    tok = item if isinstance(item, str) else (item.get("tag") if isinstance(item, dict) else "")
                    if isinstance(tok, str) and tok.strip():
                        probe_parts.append(tok.strip())
    elif isinstance(file_name_or_meta, str):
        trimmed = file_name_or_meta.strip()
        if trimmed and trimmed.lower() not in ("none", "unknown"):
            probe_parts.append(trimmed)

    probe = " ".join(probe_parts).lower().replace("\\", "/")
    if probe:
        if _RE_VAR_LIGHTNING.search(probe):
            return "LIGHTNING"
        if _RE_VAR_TURBO.search(probe):
            return "TURBO"
        if _RE_VAR_DISTILLED.search(probe):
            return "DISTILLED"
        if _RE_VAR_RAW.search(probe) or "krea2_raw" in probe or "krea-2-raw" in probe:
            return "RAW"
        if _RE_VAR_FAST.search(probe):
            return "FAST"
        if _RE_VAR_BASE.search(probe):
            return "BASE"

    if explicit_badge:
        return explicit_badge

    if clean_family and clean_family not in ("auto", "unknown", "unfiltered"):
        if clean_family in _FAMILY_VARIANT_MAP:
            return _FAMILY_VARIANT_MAP[clean_family]
        if "lightning" in clean_family:
            return "LIGHTNING"
        if "turbo" in clean_family:
            return "TURBO"
        if "distill" in clean_family or "schnell" in clean_family:
            return "DISTILLED"
        if "raw" in clean_family:
            return "RAW"
        if "fast" in clean_family or "hyper" in clean_family:
            return "FAST"
        return "BASE"

    return "BASE" if probe else None


def _get_mobile_catalog_cache_path() -> str:
    return os.path.join(_get_user_ssg_dir(), "telemetry", "mobile_catalog_cache.json")


def _safe_file_mtime(path: str) -> float:
    try:
        if path and os.path.isfile(path):
            return float(os.path.getmtime(path))
    except OSError:
        pass
    return 0.0


def _collect_lora_meta_mtimes() -> dict:
    """Tracks mtimes of ssg_lora_metadata.json and central LoRA Manager metadata files."""
    mtimes = {}
    ssg_meta_path = os.path.join(_get_user_ssg_dir(), "telemetry", "ssg_lora_metadata.json")
    mtimes["ssg_lora_metadata.json"] = _safe_file_mtime(ssg_meta_path)

    base_comfy = getattr(folder_paths, "base_path", None) if folder_paths is not None else None
    if base_comfy:
        lm_roots = (
            os.path.join(base_comfy, "custom_nodes", "ComfyUI-Lora-Manager"),
            os.path.join(base_comfy, "custom_nodes", "comfyui-lora-manager"),
            os.path.join(base_comfy, "user", "default", "ComfyUI-Lora-Manager"),
        )
        for pdir in lm_roots:
            if not os.path.isdir(pdir):
                continue
            for fname in ("loras.db", "metadata.db", "civitai.db", "loras.json", "metadata.json", "cache.json"):
                cand = os.path.join(pdir, fname)
                mt = _safe_file_mtime(cand)
                if mt > 0.0:
                    mtimes[os.path.normcase(os.path.abspath(cand))] = mt
    return mtimes


def _empty_mobile_catalog_cache() -> dict:
    return {
        "version": MOBILE_CATALOG_CACHE_VERSION,
        "updated_at": 0.0,
        "meta_mtimes": {},
        "lora_entries": {},
        "casting_couch_catalog": None,
        "bootstrap_payload": None,
    }


def _load_mobile_catalog_cache() -> dict:
    global _DISK_CATALOG_CACHE, _DISK_CATALOG_CACHE_PATH, _DISK_CATALOG_CACHE_MTIME
    cache_path = _get_mobile_catalog_cache_path()
    disk_mtime = _safe_file_mtime(cache_path)

    with _CATALOG_CACHE_LOCK:
        if (
            _DISK_CATALOG_CACHE is not None
            and _DISK_CATALOG_CACHE_PATH == cache_path
            and _DISK_CATALOG_CACHE_MTIME == disk_mtime
        ):
            return _DISK_CATALOG_CACHE

        loaded = _empty_mobile_catalog_cache()
        if disk_mtime > 0.0:
            raw = _read_json_file(cache_path, {})
            if (
                isinstance(raw, dict)
                and raw.get("version") == MOBILE_CATALOG_CACHE_VERSION
                and isinstance(raw.get("lora_entries"), dict)
            ):
                loaded["updated_at"] = float(raw.get("updated_at") or 0.0)
                if isinstance(raw.get("meta_mtimes"), dict):
                    loaded["meta_mtimes"] = dict(raw["meta_mtimes"])
                loaded["lora_entries"] = dict(raw["lora_entries"])
                if isinstance(raw.get("casting_couch_catalog"), dict):
                    loaded["casting_couch_catalog"] = raw["casting_couch_catalog"]
                if isinstance(raw.get("bootstrap_payload"), dict):
                    loaded["bootstrap_payload"] = raw["bootstrap_payload"]

        _DISK_CATALOG_CACHE = loaded
        _DISK_CATALOG_CACHE_PATH = cache_path
        _DISK_CATALOG_CACHE_MTIME = disk_mtime
        return loaded


def _save_mobile_catalog_cache(cache_data: dict) -> bool:
    global _DISK_CATALOG_CACHE, _DISK_CATALOG_CACHE_PATH, _DISK_CATALOG_CACHE_MTIME
    cache_path = _get_mobile_catalog_cache_path()
    with _CATALOG_CACHE_LOCK:
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            tmp_path = f"{cache_path}.{threading.get_ident()}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, separators=(",", ":"))
            os.replace(tmp_path, cache_path)
            _DISK_CATALOG_CACHE = cache_data
            _DISK_CATALOG_CACHE_PATH = cache_path
            _DISK_CATALOG_CACHE_MTIME = _safe_file_mtime(cache_path)
            return True
        except Exception as e:
            print(f"[SSG Mobile Routes Warning] Failed writing {cache_path}: {e}")
            return False


def _update_mobile_catalog_cache_snapshot(snapshot_key: str, payload: dict) -> None:
    if snapshot_key not in ("casting_couch_catalog", "bootstrap_payload") or not isinstance(payload, dict):
        return
    with _CATALOG_CACHE_LOCK:
        cache = _load_mobile_catalog_cache()
        cache[snapshot_key] = payload
        cache["updated_at"] = time.time()
        _save_mobile_catalog_cache(cache)


def _resolve_lora_stat_path(raw_lora_rel: str, clean_rel: str, cached_full_path: str = None):
    if folder_paths is not None and hasattr(folder_paths, "get_full_path"):
        for cand_name in (raw_lora_rel, clean_rel, clean_rel.replace("/", os.sep)):
            if not cand_name:
                continue
            try:
                fp = folder_paths.get_full_path("loras", cand_name)
                if fp and os.path.isfile(fp):
                    return fp
            except Exception:
                pass
    if cached_full_path and os.path.isfile(cached_full_path):
        return cached_full_path
    return None


def _stat_lora_and_sidecar(full_path: str) -> tuple:
    if not full_path:
        return 0.0, 0, 0.0
    try:
        st = os.stat(full_path)
        file_mtime = float(st.st_mtime)
        file_size = int(st.st_size)
    except OSError:
        return 0.0, 0, 0.0

    base_stem, _ = os.path.splitext(full_path)
    sidecar_mtime = 0.0
    for ext in (".metadata.json", ".civitai.info", ".info", ".json"):
        mt = _safe_file_mtime(f"{base_stem}{ext}")
        if mt > 0.0:
            sidecar_mtime = mt
            break
    return file_mtime, file_size, sidecar_mtime


def _compile_single_lora_entry(clean_rel: str, mod_lora, mod_omnibus, mod_brb) -> tuple:
    stem = os.path.splitext(os.path.basename(clean_rel))[0]
    folder = os.path.dirname(clean_rel).replace("\\", "/").strip("/")
    folder_parts = [p for p in folder.split("/") if p] if folder else []

    full_p = None
    inferred_family = ""
    classification = "Style/Aesthetic"
    primary_anchor = None
    physical_triggers = []
    triggers = []
    provenance = {"gender": "unknown", "cast": None, "is_multi": False}
    context_buckets = {"attire": [], "scene": [], "optics": []}
    meta = None

    if mod_lora is not None:
        try:
            full_p = mod_lora.find_actual_lora_path(clean_rel)
            inferred_family = (mod_lora.infer_family_from_path_hierarchy(full_p or clean_rel) or "").strip()
        except Exception:
            inferred_family = ""
        try:
            meta = mod_lora.resolve_local_metadata(clean_rel, compute_hash=False)
        except Exception:
            meta = None

    if isinstance(meta, dict):
        classification = str(meta.get("classification") or classification)
        primary_anchor = meta.get("primary_anchor")
        triggers = list(meta.get("triggers") or [])
        if isinstance(meta.get("provenance"), dict):
            provenance = dict(meta["provenance"])
        if isinstance(meta.get("context_buckets"), dict):
            context_buckets = dict(meta["context_buckets"])
        if not inferred_family and mod_omnibus is not None:
            base_m = str(meta.get("base_model") or "").strip()
            if base_m and base_m.lower() != "unknown":
                try:
                    sniffed_fam = mod_omnibus._sniff_family_key(base_m, default="__UNKNOWN__")
                    if sniffed_fam != "__UNKNOWN__":
                        inferred_family = str(getattr(get_model_family_spec(sniffed_fam), "target_lora_key", "") or "").strip()
                except Exception:
                    pass

    norm_family = str(inferred_family or "unknown").strip() or "unknown"
    is_char = classification == "Subject/Character"
    if is_char and mod_brb is not None and isinstance(meta, dict):
        try:
            assembled = mod_brb.assemble_character_lora_triggers(meta, clean_stem=stem)
            if assembled.get("primary_anchor"):
                primary_anchor = assembled["primary_anchor"]
            physical_triggers = list(assembled.get("physical_triggers") or [])
            triggers = list(assembled.get("selected_triggers") or triggers)
            if isinstance(assembled.get("context_buckets"), dict):
                context_buckets = dict(assembled["context_buckets"])
        except Exception:
            phys = meta.get("physical_descriptors") if isinstance(meta.get("physical_descriptors"), dict) else {}
            physical_triggers = list(phys.get("core") or []) + list(phys.get("secondary") or [])
    elif isinstance(meta, dict):
        phys = meta.get("physical_descriptors") if isinstance(meta.get("physical_descriptors"), dict) else {}
        physical_triggers = list(phys.get("core") or []) + list(phys.get("secondary") or [])

    variant_badge = resolve_model_variant_badge(
        norm_family,
        {
            "name": clean_rel,
            "path": clean_rel,
            "stem": stem,
            "folder": folder,
            "base_model": (meta or {}).get("base_model") if isinstance(meta, dict) else None,
            "category_tags": (meta or {}).get("category_tags") if isinstance(meta, dict) else None,
            "triggers": triggers,
            "raw_json": (meta or {}).get("raw_json") if isinstance(meta, dict) else None,
            "variant_badge": (meta or {}).get("variant_badge") if isinstance(meta, dict) else None,
        },
    )

    base_model_val = str((meta or {}).get("base_model") or "").strip() if isinstance(meta, dict) else ""
    if not base_model_val:
        base_model_val = "Unknown"

    entry = {
        "path": clean_rel,
        "name": clean_rel,
        "stem": stem,
        "folder": folder,
        "folder_parts": folder_parts,
        "family": norm_family,
        "target_lora_key": norm_family,
        "base_model": base_model_val,
        "variant_badge": variant_badge,
        "classification": classification,
        "is_character": is_char,
        "bucket": "character" if is_char else "incompatible_non_character",
        "primary_anchor": primary_anchor,
        "physical_triggers": physical_triggers,
        "clothing_triggers": list((meta or {}).get("clothing_triggers") or []) if isinstance(meta, dict) else [],
        "other_triggers": list((meta or {}).get("other_triggers") or []) if isinstance(meta, dict) else [],
        "triggers": triggers[:24],
        "provenance": provenance,
        "context_buckets": context_buckets,
    }
    return full_p, entry


def _sync_lora_catalog_cache(
    mod_brb=None,
    mod_lora=None,
    mod_omnibus=None,
    force_refresh: bool = False,
) -> list:
    """
    Incremental delta sync against user/ssg_suite/telemetry/mobile_catalog_cache.json.
    Reuses cached entries for unchanged files and compiles only new/modified LoRAs.
    """
    if folder_paths is None:
        return []

    if mod_lora is None:
        try:
            from modules import lora_toolbox as mod_lora
        except Exception:
            mod_lora = None
    if mod_omnibus is None:
        try:
            from modules import model_omnibus as mod_omnibus
        except Exception:
            mod_omnibus = None
    if mod_brb is None:
        try:
            from modules import big_red_button as mod_brb
        except Exception:
            mod_brb = None

    try:
        all_loras = list(folder_paths.get_filename_list("loras") or [])
    except Exception:
        all_loras = []

    with _CATALOG_CACHE_LOCK:
        cache = _load_mobile_catalog_cache()
        cached_entries = cache.get("lora_entries") if isinstance(cache.get("lora_entries"), dict) else {}
        current_meta_mtimes = _collect_lora_meta_mtimes()
        meta_changed = bool(force_refresh) or (cache.get("meta_mtimes") != current_meta_mtimes)

        new_entries = {}
        ordered_compiled = []
        seen_keys = set()
        dirty = meta_changed

        for lora_rel in all_loras:
            clean_rel = str(lora_rel or "").replace("\\", "/").strip()
            if not clean_rel or clean_rel == "None" or clean_rel in seen_keys:
                continue
            seen_keys.add(clean_rel)

            prev_rec = cached_entries.get(clean_rel) if not meta_changed else None
            cached_fp = prev_rec.get("full_path") if isinstance(prev_rec, dict) else None
            stat_path = _resolve_lora_stat_path(lora_rel, clean_rel, cached_full_path=cached_fp)

            reused = False
            if (
                isinstance(prev_rec, dict)
                and isinstance(prev_rec.get("entry"), dict)
                and stat_path is not None
            ):
                mtime, size, sidecar_mtime = _stat_lora_and_sidecar(stat_path)
                if (
                    prev_rec.get("mtime") == mtime
                    and prev_rec.get("size") == size
                    and prev_rec.get("sidecar_mtime", 0.0) == sidecar_mtime
                ):
                    new_entries[clean_rel] = prev_rec
                    ordered_compiled.append(prev_rec["entry"])
                    reused = True

            if not reused:
                compiled_fp, entry = _compile_single_lora_entry(clean_rel, mod_lora, mod_omnibus, mod_brb)
                resolved_fp = compiled_fp or stat_path or ""
                mtime, size, sidecar_mtime = _stat_lora_and_sidecar(resolved_fp)
                new_entries[clean_rel] = {
                    "mtime": mtime,
                    "size": size,
                    "sidecar_mtime": sidecar_mtime,
                    "full_path": resolved_fp,
                    "entry": entry,
                }
                ordered_compiled.append(entry)
                dirty = True

        if len(new_entries) != len(cached_entries):
            dirty = True

        cache_path = _get_mobile_catalog_cache_path()
        if dirty or not os.path.isfile(cache_path):
            cache["version"] = MOBILE_CATALOG_CACHE_VERSION
            cache["updated_at"] = time.time()
            cache["meta_mtimes"] = current_meta_mtimes
            cache["lora_entries"] = new_entries
            _save_mobile_catalog_cache(cache)

        return ordered_compiled


def _collect_lora_catalog(force_refresh: bool = False) -> list:
    synced = _sync_lora_catalog_cache(force_refresh=force_refresh)
    return [
        {
            "name": item["name"],
            "stem": item["stem"],
            "family": item["family"],
            "target_lora_key": item.get("target_lora_key") or item["family"],
            "base_model": item.get("base_model") or "Unknown",
            "variant_badge": item.get("variant_badge") or resolve_model_variant_badge(item.get("family", ""), item),
            "classification": item["classification"],
            "is_character": bool(item["is_character"]),
            "primary_anchor": item.get("primary_anchor"),
            "triggers": list(item.get("triggers") or [])[:24],
            "provenance": dict(item.get("provenance") or {"gender": "unknown", "cast": None, "is_multi": False}),
            "context_buckets": dict(item.get("context_buckets") or {"attire": [], "scene": [], "optics": []}),
        }
        for item in synced
    ]
def compute_model_defaults(model_name: str, pairings_data: dict = None) -> dict:
    """
    Computes model-aware Omnibus pairings, Hold My Beer sampler defaults, and
    Catfishin' detailer solver defaults (with ssg_model_matrix.py fallbacks).
    """
    try:
        from modules import model_omnibus as mod_omnibus
    except Exception:
        mod_omnibus = None

    clean_key = str(model_name or "").replace("\\", "/").strip()
    base_key = os.path.basename(clean_key)
    prefix, _, rel_path = clean_key.partition("/")
    if not rel_path:
        rel_path = prefix
    stem = os.path.splitext(os.path.basename(rel_path))[0]

    if pairings_data is None:
        telemetry_dir = os.path.join(_get_user_ssg_dir(), "telemetry")
        pairings_data = _read_json_file(os.path.join(telemetry_dir, "model_pairings.json"), {})

    saved_rec = pairings_data.get(clean_key) or pairings_data.get(base_key) or {}
    if not isinstance(saved_rec, dict) or not saved_rec:
        norm_targets = {clean_key.lower(), rel_path.lower(), base_key.lower()}
        for pk, pv in pairings_data.items():
            if not isinstance(pv, dict):
                continue
            pk_norm = str(pk or "").replace("\\", "/").strip().lower()
            if pk_norm in norm_targets or os.path.basename(pk_norm) == base_key.lower():
                saved_rec = pv
                break
    if not isinstance(saved_rec, dict):
        saved_rec = {}

    is_monolithic = prefix.lower() == "checkpoints"
    family_key = "sdxl_base"
    if mod_omnibus is not None and clean_key and clean_key != "None":
        try:
            probe_path = mod_omnibus._resolve_model_file_path(clean_key)
            if probe_path and os.path.isfile(probe_path):
                if mod_omnibus._is_monolithic_checkpoint_header(probe_path):
                    is_monolithic = True
            if hasattr(mod_omnibus, "_resolve_family_with_priority"):
                resolved_fk = mod_omnibus._resolve_family_with_priority(probe_path, clean_key)
                if resolved_fk and resolved_fk != "__UNKNOWN__":
                    family_key = resolved_fk
            elif probe_path and os.path.isfile(probe_path):
                header_key = mod_omnibus._sniff_family_from_safetensors_header(probe_path)
                if header_key:
                    family_key = header_key
                else:
                    fk = mod_omnibus._sniff_family_key(stem, default="__UNKNOWN__")
                    family_key = mod_omnibus._sniff_family_key(clean_key, default="sdxl_base") if fk == "__UNKNOWN__" else fk
            else:
                fk = mod_omnibus._sniff_family_key(stem, default="__UNKNOWN__")
                family_key = mod_omnibus._sniff_family_key(clean_key, default="sdxl_base") if fk == "__UNKNOWN__" else fk
        except Exception:
            family_key = "sdxl_base"

    spec = get_model_family_spec(family_key)
    encoder_topology = str(getattr(spec, "encoder_topology", "single") or "single").lower()
    if encoder_topology == "single" and is_aux_clip_required(family_key):
        encoder_topology = "dual"

    if is_monolithic:
        omnibus_pair = {
            "clip_name1": "None", "clip_name2": "None", "clip_name3": "None",
            "vae_name": "None", "audio_vae_name": "None",
            "is_monolithic": True, "encoder_topology": encoder_topology,
        }
    elif any(saved_rec.get(k) not in (None, "", "None") for k in ("clip_name1", "clip_name2", "clip_name3", "vae_name")):
        omnibus_pair = {
            "clip_name1": str(saved_rec.get("clip_name1") or "None"),
            "clip_name2": str(saved_rec.get("clip_name2") or "None"),
            "clip_name3": str(saved_rec.get("clip_name3") or "None"),
            "vae_name": str(saved_rec.get("vae_name") or "None"),
            "audio_vae_name": str(saved_rec.get("audio_vae_name") or "None"),
            "is_monolithic": False, "encoder_topology": encoder_topology,
        }
    elif mod_omnibus is not None:
        sugg = mod_omnibus._suggest_pairings_from_matrix(family_key)
        omnibus_pair = {
            "clip_name1": str(sugg.get("clip_name1") or "None"),
            "clip_name2": str(sugg.get("clip_name2") or "None"),
            "clip_name3": str(sugg.get("clip_name3") or "None"),
            "vae_name": str(sugg.get("vae_name") or "None"),
            "audio_vae_name": str(sugg.get("audio_vae_name") or "None"),
            "is_monolithic": False, "encoder_topology": encoder_topology,
            "is_matrix_suggestion": True,
        }
    else:
        omnibus_pair = {
            "clip_name1": "None", "clip_name2": "None", "clip_name3": "None",
            "vae_name": "None", "audio_vae_name": "None",
            "is_monolithic": False, "encoder_topology": encoder_topology,
        }

    hmb_mem = saved_rec.get("sampler_memory") if isinstance(saved_rec.get("sampler_memory"), dict) else None
    hmb_defaults = {
        "steps": int((hmb_mem or {}).get("steps", spec.baseline_steps)),
        "cfg": float((hmb_mem or {}).get("cfg", spec.baseline_cfg)),
        "sampler_name": str((hmb_mem or {}).get("sampler_name") or spec.baseline_sampler),
        "scheduler": str((hmb_mem or {}).get("scheduler") or spec.baseline_scheduler),
        "denoise": 1.0,
        "flowmatch_shift": (hmb_mem or {}).get("flowmatch_shift", spec.flowmatch_shift),
        "flowmatch_shift_enabled": bool((hmb_mem or {}).get("flowmatch_shift_enabled", spec.flowmatch_shift is not None)),
        "embedded_guidance": (hmb_mem or {}).get("embedded_guidance", spec.embedded_guidance),
        "embedded_guidance_enabled": bool((hmb_mem or {}).get("embedded_guidance_enabled", spec.embedded_guidance is not None)),
        "source": "model_pairings" if hmb_mem else "model_matrix",
    }

    hmb_reg_mem = saved_rec.get("regional_sampler_memory") if isinstance(saved_rec.get("regional_sampler_memory"), dict) else None
    reg_matrix = get_sampling_defaults(family_key, is_regional=True)
    hmb_regional_defaults = {
        "steps": int((hmb_reg_mem or {}).get("steps", reg_matrix.get("steps", spec.baseline_steps))),
        "cfg": float((hmb_reg_mem or {}).get("cfg", reg_matrix.get("cfg", spec.baseline_cfg))),
        "sampler_name": str((hmb_reg_mem or {}).get("sampler_name") or reg_matrix.get("sampler") or spec.baseline_sampler),
        "scheduler": str((hmb_reg_mem or {}).get("scheduler") or reg_matrix.get("scheduler") or spec.baseline_scheduler),
        "denoise": 1.0,
        "regional_denoise": (hmb_reg_mem or {}).get("regional_denoise", reg_matrix.get("regional_denoise")),
        "flowmatch_shift": (hmb_reg_mem or {}).get("flowmatch_shift", reg_matrix.get("flowmatch_shift", spec.flowmatch_shift)),
        "flowmatch_shift_enabled": bool((hmb_reg_mem or {}).get("flowmatch_shift_enabled", reg_matrix.get("flowmatch_shift") is not None)),
        "embedded_guidance": (hmb_reg_mem or {}).get("embedded_guidance", reg_matrix.get("embedded_guidance", spec.embedded_guidance)),
        "embedded_guidance_enabled": bool((hmb_reg_mem or {}).get("embedded_guidance_enabled", reg_matrix.get("embedded_guidance") is not None)),
        "source": "model_pairings_regional" if hmb_reg_mem else "model_matrix_regional",
    }

    cat_mem = saved_rec.get("catfishin_memory") if isinstance(saved_rec.get("catfishin_memory"), dict) else None
    cat_matrix = derive_catfishin_matrix_defaults(family_key)
    if cat_mem:
        cat_sampler = str(cat_mem.get("sampler_name") or cat_matrix["sampler_name"])
        if cat_sampler.lower().endswith("_cfg_pp"):
            cat_sampler = cat_matrix["sampler_name"]
        catfish_defaults = {
            "steps": int(cat_mem.get("steps", cat_matrix["steps"])),
            "cfg": float(cat_mem.get("cfg", cat_matrix["cfg"])),
            "denoise": float(cat_mem.get("denoise", cat_matrix["denoise"])),
            "sampler_name": cat_sampler,
            "scheduler": str(cat_mem.get("scheduler") or cat_matrix["scheduler"]),
            "source": "model_pairings",
        }
    else:
        catfish_defaults = {**cat_matrix, "source": "model_matrix"}

    return {
        "model_name": clean_key,
        "family_key": family_key,
        "display_name": spec.display_name,
        "target_lora_key": spec.target_lora_key,
        "conditioning_mode": spec.conditioning_mode,
        "prompt_dialect": spec.prompt_dialect,
        "omnibus": omnibus_pair,
        "hold_my_beer": hmb_defaults,
        "hold_my_beer_regional": hmb_regional_defaults,
        "catfishin": catfish_defaults,
    }
def _strip_scoped_prefix(raw_sub: str, base_subfolder: str) -> str:
    clean = str(raw_sub or "").replace("\\", "/").strip()
    prefix_with_slash = base_subfolder + "/"
    if clean == base_subfolder:
        return ""
    if clean.startswith(prefix_with_slash):
        return clean[len(prefix_with_slash):]
    return clean


def list_scoped_gallery(scope: str, output_dir: str = None, subfolder: str = "") -> dict:
    """
    Lists image files strictly inside ComfyUI/output/mobile (including dated
    subfolders) or a single dated integer session folder under
    ComfyUI/output/mobile_apps/{BRB,Matrix_Sweep,Casting_Couch}/<YYYY-MM-DD>/<session_num>/.
    Never lists .txt files and enforces os.path.realpath() containment against
    traversal or symlinks.
    """
    clean_scope, scoped_root, base_subfolder = resolve_scoped_root(scope, output_dir)
    clean_sub = _strip_scoped_prefix(subfolder, base_subfolder).strip("/")
    scan_root = scoped_root

    if clean_scope in MOBILE_APP_SESSION_DIRS:
        if not clean_sub:
            raise ValueError(
                f"Scope {clean_scope!r} requires a valid session subfolder ('<YYYY-MM-DD>/<session_num>')"
            )
        norm_session = normalize_session_subpath(clean_sub)
        date_part, sess_part = norm_session.split("/", 1)
        candidate_dir = os.path.join(scoped_root, date_part, sess_part)
        if not is_within_root(candidate_dir, scoped_root):
            raise ValueError("Subfolder outside scoped directory")
        scan_root = os.path.realpath(candidate_dir)
        clean_sub = norm_session

    if not os.path.isdir(scan_root):
        return {
            "scope": clean_scope,
            "session": clean_sub if clean_scope in MOBILE_APP_SESSION_DIRS else "",
            "folders": [],
            "images": [],
        }

    items = []
    folder_set = set()

    for dirpath, dirnames, filenames in os.walk(scan_root, followlinks=False):
        if not is_within_root(dirpath, scan_root) or not is_within_root(dirpath, scoped_root):
            dirnames[:] = []
            continue

        rel_dir = os.path.relpath(dirpath, scoped_root)
        if rel_dir == ".":
            rel_dir = ""
        rel_dir_posix = rel_dir.replace("\\", "/")

        if clean_scope in MOBILE_APP_SESSION_DIRS:
            dirnames[:] = []

        for fname in filenames:
            ext = os.path.splitext(fname)[1].lower()
            if ext not in ALLOWED_IMAGE_EXTS:
                continue
            full_path = os.path.join(dirpath, fname)
            if not os.path.isfile(full_path):
                continue
            if not is_within_root(full_path, scan_root) or not is_within_root(full_path, scoped_root):
                continue

            txt_path = os.path.splitext(full_path)[0] + ".txt"
            has_report = (
                os.path.isfile(txt_path)
                and is_within_root(txt_path, scan_root)
                and is_within_root(txt_path, scoped_root)
            )

            try:
                st = os.stat(full_path)
                mtime = float(st.st_mtime)
                size = int(st.st_size)
            except OSError:
                mtime = 0.0
                size = 0

            comfy_subfolder = f"{base_subfolder}/{rel_dir_posix}" if rel_dir_posix else base_subfolder
            date_label = rel_dir_posix if rel_dir_posix else ("Root" if clean_scope == "mobile" else base_subfolder)
            if rel_dir_posix:
                folder_set.add(rel_dir_posix)

            q = urllib.parse.urlencode({
                "scope": clean_scope,
                "subfolder": rel_dir_posix,
                "filename": fname,
            })
            items.append({
                "filename": fname,
                "subfolder": comfy_subfolder,
                "scope_subfolder": rel_dir_posix,
                "date_folder": date_label,
                "mtime": mtime,
                "size": size,
                "has_report": has_report,
                "image_url": f"/ssg/mobile/image?{q}",
                "report_url": f"/ssg/mobile/report?{q}" if has_report else None,
            })

    items.sort(key=lambda x: (x["mtime"], x["filename"]), reverse=True)
    return {
        "scope": clean_scope,
        "session": clean_sub if clean_scope in MOBILE_APP_SESSION_DIRS else "",
        "folders": sorted(folder_set, reverse=True),
        "images": items,
    }


def _resolve_scoped_file_path(scope: str, subfolder: str, filename: str, output_dir: str = None) -> tuple:
    """
    Validates and resolves a file strictly within the allowed scope root.
    Returns (ok: bool, status_code: int, resolved_path_or_err: str, clean_sub: str).
    """
    try:
        clean_scope, scoped_root, base_subfolder = resolve_scoped_root(scope, output_dir)
    except ValueError as e:
        return False, 400, str(e), ""

    raw_fname = str(filename or "").strip()
    if not raw_fname or "\x00" in raw_fname or "/" in raw_fname or "\\" in raw_fname or raw_fname in (".", ".."):
        return False, 403, "Access denied: invalid filename", ""

    raw_sub = str(subfolder or "").replace("\\", "/").strip()
    if "\x00" in raw_sub:
        return False, 403, "Access denied: invalid subfolder", ""

    raw_sub = _strip_scoped_prefix(raw_sub, base_subfolder)

    if raw_sub.startswith("/") or os.path.isabs(raw_sub) or ":" in raw_sub:
        return False, 403, "Access denied: path outside scoped directory", ""
    sub_parts = [p for p in raw_sub.split("/") if p]
    if any(p in (".", "..") for p in sub_parts):
        return False, 403, "Access denied: path traversal blocked", ""

    if clean_scope in MOBILE_APP_SESSION_DIRS:
        if len(sub_parts) != 2:
            return False, 403, "Access denied: valid session subfolder (<YYYY-MM-DD>/<session_num>) required", ""
        try:
            norm_session = normalize_session_subpath("/".join(sub_parts))
        except ValueError:
            return False, 403, "Access denied: invalid session subfolder format", ""
        sub_parts = norm_session.split("/")
        session_root = os.path.join(scoped_root, *sub_parts)
        if not is_within_root(session_root, scoped_root):
            return False, 403, "Access denied: path outside scoped directory", ""
        clean_sub = norm_session
        candidate = os.path.join(session_root, raw_fname)
        if not is_within_root(candidate, session_root) or not is_within_root(candidate, scoped_root):
            return False, 403, "Access denied: path outside session directory", ""
        return True, 200, os.path.realpath(candidate), clean_sub

    clean_sub = "/".join(sub_parts)
    candidate = os.path.join(scoped_root, *sub_parts, raw_fname) if sub_parts else os.path.join(scoped_root, raw_fname)

    if not is_within_root(candidate, scoped_root):
        return False, 403, "Access denied: path outside scoped directory", ""

    return True, 200, os.path.realpath(candidate), clean_sub


def read_scoped_report(scope: str, subfolder: str, filename: str, output_dir: str = None) -> tuple:
    """
    Reads the matching .txt sidecar report for an image strictly within the
    allowed scope root (output/mobile or output/mobile_apps/<App>/<YYYY-MM-DD>/<session_num>).
    Returns (http_status: int, payload: dict).
    """
    raw_fname = str(filename or "").strip()
    if not raw_fname or "\x00" in raw_fname or "/" in raw_fname or "\\" in raw_fname or raw_fname in (".", ".."):
        return 403, {"error": "Access denied: invalid filename"}

    stem = os.path.splitext(raw_fname)[0]
    if not stem or stem in (".", ".."):
        return 403, {"error": "Access denied: invalid filename"}
    txt_filename = f"{stem}.txt"

    ok, status, resolved_or_err, clean_sub = _resolve_scoped_file_path(
        scope=scope, subfolder=subfolder, filename=txt_filename, output_dir=output_dir
    )
    if not ok:
        return status, {"error": resolved_or_err}

    if not os.path.isfile(resolved_or_err):
        return 404, {"error": "Executive report sidecar (.txt) not found"}

    try:
        with open(resolved_or_err, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return 200, {
            "scope": str(scope).strip().lower(),
            "subfolder": clean_sub,
            "filename": txt_filename,
            "report": content,
        }
    except Exception as e:
        return 500, {"error": f"Failed reading report: {e}"}
def build_bootstrap_payload(force_refresh: bool = False) -> dict:
    try:
        from modules import model_omnibus as mod_omnibus
    except Exception:
        mod_omnibus = None
    try:
        from modules import catfishin as mod_catfish
    except Exception:
        mod_catfish = None

    telemetry_dir = os.path.join(_get_user_ssg_dir(), "telemetry")
    model_pairings = _read_json_file(os.path.join(telemetry_dir, "model_pairings.json"), {})
    module_defaults = _read_json_file(os.path.join(telemetry_dir, "module_defaults.json"), {})

    models = mod_omnibus.get_aggregated_model_list() if mod_omnibus is not None else ["None"]
    clips = mod_omnibus.get_clean_file_list("clip") if mod_omnibus is not None else ["None"]
    vaes = mod_omnibus.get_clean_file_list("vae") if mod_omnibus is not None else ["None"]
    if mod_omnibus is not None and hasattr(mod_omnibus, "get_model_compatibility_warnings"):
        try:
            raw_warnings = mod_omnibus.get_model_compatibility_warnings()
            model_warnings = raw_warnings if isinstance(raw_warnings, dict) else {}
        except Exception:
            model_warnings = {}
    else:
        model_warnings = {}

    try:
        upscale_models = ["None"] + list(folder_paths.get_filename_list("upscale_models") or []) if folder_paths else ["None"]
    except Exception:
        upscale_models = ["None"]

    if mod_catfish is not None:
        try:
            face_yolos = list(mod_catfish.SSGCatfishin.get_yolo_models() or [])
        except Exception:
            face_yolos = ["None"]
    else:
        face_yolos = ["None"]

    if comfy is not None and hasattr(comfy, "samplers"):
        samplers = list(comfy.samplers.KSampler.SAMPLERS)
        schedulers = list(comfy.samplers.KSampler.SCHEDULERS)
    else:
        samplers = ["euler", "euler_ancestral", "dpmpp_2m", "dpmpp_2m_sde", "dpmpp_sde", "res_multistep"]
        schedulers = ["simple", "normal", "karras", "exponential", "sgm_uniform", "beta"]

    catfish_fallbacks = {
        fam_key: derive_catfishin_matrix_defaults(fam_key)
        for fam_key in SSG_MODEL_MATRIX.keys()
    }

    payload = {
        "status": "success",
        "bus_lane": 98,
        "target_socket": "Lane 98",
        "stack_slugs": MOBILE_STACK_SLUGS,
        "stacks": _collect_saved_stacks(),
        "models": models,
        "model_warnings": model_warnings,
        "clips": clips,
        "vaes": vaes,
        "loras": _collect_lora_catalog(force_refresh=force_refresh),
        "lip_service": _load_lip_service_canvas_options(),
        "samplers": samplers,
        "schedulers": schedulers,
        "catfishin_face_models": face_yolos,
        "spit_shine": {
            "upscale_models": upscale_models,
            "target_scales": ["OFF", "2K", "4K"],
            "quick_chips": SPIT_SHINE_QUICK_CHIPS,
        },
        "matrix_specs": get_all_specs_dict(),
        "catfishin_matrix_fallbacks": catfish_fallbacks,
        "model_pairings": model_pairings,
        "module_defaults": module_defaults,
        "overseer_vram_lock": get_overseer_vram_lock(),
    }
    _update_mobile_catalog_cache_snapshot("bootstrap_payload", payload)
    return payload
def _build_folder_hierarchy_tree(entries: list, path_key: str = "path") -> dict:
    """Builds a nested folder tree structure for UI tree pickers."""
    root = {"name": "", "path": "", "folders": {}, "items": []}
    for entry in entries:
        rel_path = str(entry.get(path_key) or "").replace("\\", "/").strip("/")
        if not rel_path:
            continue
        parts = [p for p in rel_path.split("/") if p]
        node = root
        prefix_parts = []
        for folder_name in parts[:-1]:
            prefix_parts.append(folder_name)
            folder_path = "/".join(prefix_parts)
            child = node["folders"].get(folder_name)
            if child is None:
                child = {"name": folder_name, "path": folder_path, "folders": {}, "items": []}
                node["folders"][folder_name] = child
            node = child
        node["items"].append(entry)

    def _finalize(node_dict):
        folders_list = [
            _finalize(node_dict["folders"][k])
            for k in sorted(node_dict["folders"].keys(), key=lambda s: s.lower())
        ]
        items_list = sorted(
            node_dict["items"],
            key=lambda x: str(x.get("stem") or x.get(path_key) or "").lower(),
        )
        return {
            "name": node_dict["name"],
            "path": node_dict["path"],
            "folders": folders_list,
            "items": items_list,
        }

    return _finalize(root)


def _normalize_theme_parent_category(raw_category) -> str:
    raw = str(raw_category or "").replace("\\", "/").strip().strip("/")
    if not raw:
        return "Uncategorized"
    top = raw.split("/", 1)[0].strip()
    return top or "Uncategorized"


def _collect_theme_catalog_grouped() -> dict:
    try:
        import ssg_prompt_core
        packs = list(ssg_prompt_core.get_theme_packs() or [])
        packs.extend(ssg_prompt_core.get_benchmark_packs() or [])
    except Exception:
        packs = []

    themes = []
    grouped = {}
    sfw_themes = []
    nsfw_themes = []

    for pack in (packs or []):
        if not isinstance(pack, dict):
            continue
        theme_id = str(pack.get("theme_id") or "").strip()
        if not theme_id:
            continue
        category = _normalize_theme_parent_category(pack.get("category"))
        label = str(pack.get("label") or pack.get("theme_name") or theme_id.replace("_", " ").title()).strip()
        is_nsfw = bool(
            pack.get("_is_nsfw", False)
            or pack.get("is_nsfw", False)
            or pack.get("nsfw", False)
            or str(pack.get("rating") or "").strip().upper() in ("NSFW", "EXPLICIT", "18+")
        )
        if pack.get("schema_version") == 2:
            scenario_count = sum(
                len(v)
                for env in (pack.get("environments") or [])
                if isinstance(env, dict) and isinstance(env.get("scenarios"), dict)
                for v in env["scenarios"].values()
                if isinstance(v, list)
            )
        else:
            scenarios_dict = pack.get("scenarios") if isinstance(pack.get("scenarios"), dict) else {}
            scenario_count = sum(len(v) for v in scenarios_dict.values() if isinstance(v, list))
        item = {
            "theme_id": theme_id,
            "label": label,
            "category": category,
            "rating": "NSFW" if is_nsfw else "SFW",
            "is_nsfw": is_nsfw,
            "is_benchmark": bool(pack.get("is_benchmark", False)),
            "sequential_walk": bool(pack.get("sequential_walk", False)),
            "scenario_count": int(scenario_count),
        }
        themes.append(item)
        (nsfw_themes if is_nsfw else sfw_themes).append(item)

        cat_entry = grouped.setdefault(category, {"category": category, "sfw": [], "nsfw": [], "themes": []})
        cat_entry["themes"].append(item)
        (cat_entry["nsfw"] if is_nsfw else cat_entry["sfw"]).append(item)

    themes.sort(key=lambda t: (t["category"].lower(), t["label"].lower()))
    sfw_themes.sort(key=lambda t: (t["category"].lower(), t["label"].lower()))
    nsfw_themes.sort(key=lambda t: (t["category"].lower(), t["label"].lower()))

    categories = []
    for cat_name in sorted(grouped.keys(), key=lambda s: s.lower()):
        entry = grouped[cat_name]
        entry["themes"].sort(key=lambda t: t["label"].lower())
        entry["sfw"].sort(key=lambda t: t["label"].lower())
        entry["nsfw"].sort(key=lambda t: t["label"].lower())
        categories.append(entry)

    return {
        "themes": themes,
        "sfw_themes": sfw_themes,
        "nsfw_themes": nsfw_themes,
        "theme_categories": categories,
    }


def _collect_casting_couch_models(mod_brb) -> tuple:
    models_out = []
    installed_lora_families = set()
    if mod_brb is None:
        return models_out, installed_lora_families
    try:
        compat_models = mod_brb._collect_compatible_image_models(cast_count=1, allowed_families=None)
    except Exception:
        compat_models = []
    for cand in compat_models:
        rel_path = str(cand.get("model_name") or "").replace("\\", "/").strip()
        if not rel_path or rel_path == "None":
            continue
        spec = cand.get("spec")
        family_key = str(cand.get("family_key") or "sdxl_base").strip()
        target_lora_key = str(getattr(spec, "target_lora_key", "") or "").strip()
        if target_lora_key:
            installed_lora_families.add(target_lora_key.lower())
        folder = os.path.dirname(rel_path).replace("\\", "/").strip("/")
        folder_parts = [p for p in folder.split("/") if p] if folder else []
        models_out.append({
            "path": rel_path,
            "name": rel_path,
            "stem": str(cand.get("stem") or os.path.splitext(os.path.basename(rel_path))[0]),
            "folder": folder,
            "folder_parts": folder_parts,
            "family_key": family_key,
            "display_name": str(getattr(spec, "display_name", family_key) or family_key),
            "target_lora_key": target_lora_key,
            "prompt_dialect": str(getattr(spec, "prompt_dialect", "natural_prose") or "natural_prose"),
            "is_distilled": bool(mod_brb._is_distilled_model(family_key, spec)),
        })
    models_out.sort(key=lambda m: m["path"].lower())
    return models_out, installed_lora_families


def _collect_casting_couch_loras(
    mod_brb,
    mod_lora,
    mod_omnibus,
    installed_lora_families: set,
    force_refresh: bool = False,
) -> tuple:
    synced = _sync_lora_catalog_cache(
        mod_brb=mod_brb,
        mod_lora=mod_lora,
        mod_omnibus=mod_omnibus,
        force_refresh=force_refresh,
    )
    loras_out, character_loras, non_character_loras = [], [], []
    for item in synced:
        norm_family = str(item.get("family") or "unknown").strip() or "unknown"
        is_char = bool(item.get("is_character", False))
        entry = {
            "path": item["path"],
            "name": item["name"],
            "stem": item["stem"],
            "folder": item["folder"],
            "folder_parts": list(item.get("folder_parts") or []),
            "family": norm_family,
            "target_lora_key": norm_family,
            "classification": item["classification"],
            "is_character": is_char,
            "bucket": "character" if is_char else "incompatible_non_character",
            "compatible_with_installed_models": bool(installed_lora_families) and norm_family.lower() in installed_lora_families,
            "primary_anchor": item.get("primary_anchor"),
            "physical_triggers": list(item.get("physical_triggers") or []),
            "clothing_triggers": list(item.get("clothing_triggers") or []),
            "other_triggers": list(item.get("other_triggers") or []),
            "triggers": list(item.get("triggers") or [])[:24],
            "provenance": dict(item.get("provenance") or {"gender": "unknown", "cast": None, "is_multi": False}),
        }
        loras_out.append(entry)
        (character_loras if is_char else non_character_loras).append(entry)

    loras_out.sort(key=lambda x: x["path"].lower())
    character_loras.sort(key=lambda x: x["path"].lower())
    non_character_loras.sort(key=lambda x: x["path"].lower())
    return loras_out, character_loras, non_character_loras


def build_casting_couch_catalog(force_refresh: bool = False) -> dict:
    """Returns tree-ready models, LoRAs, base_mediums, and grouped themes for Casting Couch."""
    try:
        from modules import big_red_button as mod_brb
    except Exception:
        mod_brb = None
    try:
        from modules import lora_toolbox as mod_lora
    except Exception:
        mod_lora = None
    try:
        from modules import model_omnibus as mod_omnibus
    except Exception:
        mod_omnibus = None

    models_out, installed_lora_families = _collect_casting_couch_models(mod_brb)
    loras_out, character_loras, non_character_loras = _collect_casting_couch_loras(
        mod_brb, mod_lora, mod_omnibus, installed_lora_families, force_refresh=force_refresh
    )
    if mod_omnibus is not None and hasattr(mod_omnibus, "get_model_compatibility_warnings"):
        try:
            raw_warnings = mod_omnibus.get_model_compatibility_warnings()
            model_warnings = raw_warnings if isinstance(raw_warnings, dict) else {}
        except Exception:
            model_warnings = {}
    else:
        model_warnings = {}
    payload = {
        "status": "success",
        "models": models_out,
        "model_warnings": model_warnings,
        "model_tree": _build_folder_hierarchy_tree(models_out, path_key="path"),
        "installed_lora_families": sorted(installed_lora_families),
        "loras": loras_out,
        "character_loras": character_loras,
        "non_character_loras": non_character_loras,
        "lora_tree": _build_folder_hierarchy_tree(loras_out, path_key="path"),
        "base_mediums": _load_lip_service_canvas_options().get("base_mediums", []),
        "cast_counts": [1, 2, 3, 4],
        "content_ratings": ["SFW Only", "Both", "NSFW"],
        "cast_pairings": ["Auto/Any", "Hetero", "Yuri", "BL", "Futa"],
        **_collect_theme_catalog_grouped(),
    }
    _update_mobile_catalog_cache_snapshot("casting_couch_catalog", payload)
    return payload


def _prompt_matches_scope(scope: str, prompt_dict, extra_data=None) -> bool:
    """
    Determines whether a queued ComfyUI prompt belongs to 'brb', 'matrix_sweep',
    'casting_couch' (Lane 99) or 'mobile' (Lane 98).
    """
    clean_scope = str(scope or "").strip().lower()
    src = ""
    app_tag = ""
    has_cc = False
    if isinstance(extra_data, dict):
        src = str(extra_data.get("ssg_source") or "").strip().lower()
        app_tag = str(extra_data.get("ssg_app") or "").strip().lower()
        png_info = extra_data.get("extra_pnginfo") if isinstance(extra_data.get("extra_pnginfo"), dict) else {}
        if not src:
            src = str(png_info.get("ssg_source") or "").strip().lower()
        if not app_tag:
            app_tag = str(png_info.get("ssg_app") or "").strip().lower()
        has_cc = isinstance(extra_data.get("ssg_casting_couch"), dict) or isinstance(png_info.get("ssg_casting_couch"), dict)

        if clean_scope == "casting_couch":
            return has_cc or src == "casting_couch" or app_tag == "casting_couch"
        if clean_scope == "matrix_sweep":
            return src == "matrix_sweep" or app_tag == "matrix_sweep"
        if clean_scope == "brb":
            if has_cc or src == "casting_couch" or app_tag == "casting_couch":
                return False
            if extra_data.get("ssg_lane") == 99 or src in ("brb", "mobile_brb", "matrix_sweep") or app_tag in ("brb", "matrix_sweep"):
                return True
        elif clean_scope == "mobile":
            if extra_data.get("ssg_lane") == 98 or src == "mobile":
                return True

    if clean_scope in ("casting_couch", "matrix_sweep"):
        return False

    if not isinstance(prompt_dict, dict):
        return False

    for node_data in prompt_dict.values():
        if not isinstance(node_data, dict):
            continue
        cls = str(node_data.get("class_type") or "")
        inputs = node_data.get("inputs") if isinstance(node_data.get("inputs"), dict) else {}
        target_socket = str(inputs.get("target_socket") or "").strip()

        if clean_scope == "brb":
            if cls in ("TheBigRedButton", "SSGBigRedButton"):
                return True
            if target_socket in ("SSG_BRB_LANE_99", "Lane 99"):
                return True
            for cfg_key in ("deck_config", "salon_config"):
                raw_cfg = inputs.get(cfg_key)
                if isinstance(raw_cfg, str) and ("\"bus_lane\":99" in raw_cfg.replace(" ", "") or "SSG_BRB_LANE_99" in raw_cfg):
                    return True
        elif clean_scope == "mobile":
            if target_socket in ("Lane 98", "SSG_MOBILE_LANE_98"):
                return True
            for cfg_key in ("deck_config", "salon_config"):
                raw_cfg = inputs.get(cfg_key)
                if isinstance(raw_cfg, str) and ("\"bus_lane\":98" in raw_cfg.replace(" ", "") or "SSG_MOBILE_LANE_98" in raw_cfg):
                    return True
    return False


def inspect_scoped_queue(scope: str, queue_running=None, queue_pending=None) -> dict:
    """
    Filters ComfyUI running/pending queue tuples for 'brb', 'matrix_sweep',
    'casting_couch' (Lane 99) or 'mobile' (Lane 98) and returns lightweight
    prompt IDs and counts.
    """
    clean_scope = str(scope or "").strip().lower()
    if clean_scope not in ("brb", "mobile", "matrix_sweep", "casting_couch"):
        raise ValueError(f"Unsupported queue scope: {scope!r}")

    running_ids = []
    pending_ids = []

    def _extract(entries, dest_list):
        for entry in (entries or []):
            if not isinstance(entry, (list, tuple)) or len(entry) < 3:
                continue
            prompt_id = str(entry[1] or "")
            prompt_dict = entry[2]
            extra_data = entry[3] if len(entry) > 3 else None
            if prompt_id and _prompt_matches_scope(clean_scope, prompt_dict, extra_data):
                dest_list.append(prompt_id)

    _extract(queue_running, running_ids)
    _extract(queue_pending, pending_ids)

    return {
        "status": "success",
        "scope": clean_scope,
        "running_ids": running_ids,
        "pending_ids": pending_ids,
        "running_count": len(running_ids),
        "pending_count": len(pending_ids),
        "total_remaining": len(running_ids) + len(pending_ids),
    }


BOOTSTRAP_CACHE_TTL_SEC = 30.0
_BOOTSTRAP_CACHE_STATE = {
    "payload": None,
    "ts": 0.0,
}
_BOOTSTRAP_LOCK_BY_LOOP = {}

CASTING_COUCH_CACHE_TTL_SEC = 300.0
_CASTING_COUCH_CACHE_STATE = {
    "payload": None,
    "ts": 0.0,
}
_CASTING_COUCH_LOCK_BY_LOOP = {}


def _get_bootstrap_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    lock = _BOOTSTRAP_LOCK_BY_LOOP.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        _BOOTSTRAP_LOCK_BY_LOOP.clear()
        _BOOTSTRAP_LOCK_BY_LOOP[loop] = lock
    return lock


def _get_casting_couch_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    lock = _CASTING_COUCH_LOCK_BY_LOOP.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        _CASTING_COUCH_LOCK_BY_LOOP.clear()
        _CASTING_COUCH_LOCK_BY_LOOP[loop] = lock
    return lock


def _run_background_catalog_warmup(delay_sec: float = 2.5) -> None:
    try:
        if delay_sec and delay_sec > 0:
            time.sleep(delay_sec)
        _load_mobile_catalog_cache()
        cc_payload = build_casting_couch_catalog(force_refresh=False)
        _CASTING_COUCH_CACHE_STATE["payload"] = cc_payload
        _CASTING_COUCH_CACHE_STATE["ts"] = time.monotonic()

        boot_payload = build_bootstrap_payload(force_refresh=False)
        _BOOTSTRAP_CACHE_STATE["payload"] = boot_payload
        _BOOTSTRAP_CACHE_STATE["ts"] = time.monotonic()
    except Exception as e:
        print(f"[SSG Mobile Routes Warning] Background catalog warmup failed: {e}")


def _start_catalog_warmup_thread(delay_sec: float = 2.5) -> None:
    global _CATALOG_WARMUP_STARTED
    with _CATALOG_CACHE_LOCK:
        if _CATALOG_WARMUP_STARTED:
            return
        _CATALOG_WARMUP_STARTED = True
    t = threading.Thread(
        target=_run_background_catalog_warmup,
        args=(delay_sec,),
        name="ssg-mobile-catalog-warmup",
        daemon=True,
    )
    t.start()


def register_mobile_api_routes():
    if server is None or getattr(server, "PromptServer", None) is None:
        return
    prompt_server = getattr(server.PromptServer, "instance", None)
    if prompt_server is None or not hasattr(prompt_server, "app"):
        return

    routes = prompt_server.app.router
    for r in routes.resources():
        if hasattr(r, "canonical") and r.canonical == "/ssg/mobile":
            return

    def _serve_mobile_file(filename: str):
        clean_name = os.path.basename(str(filename or "").strip())
        if not clean_name or clean_name in (".", ".."):
            return web.Response(status=404, text="Not found")
        target = os.path.join(WEB_MOBILE_DIR, clean_name)
        if not is_within_root(target, WEB_MOBILE_DIR) or not os.path.isfile(target):
            return web.Response(status=404, text="Not found")
        return web.FileResponse(target, headers={"Cache-Control": "no-store"})

    def _serve_manifest_file(filename: str):
        clean_name = os.path.basename(str(filename or "").strip())
        target = os.path.join(WEB_MOBILE_DIR, clean_name)
        if not is_within_root(target, WEB_MOBILE_DIR) or not os.path.isfile(target):
            return web.Response(status=404, text="Not found")
        try:
            with open(target, "rb") as f:
                raw = f.read()
            return web.Response(
                body=raw,
                content_type="application/manifest+json",
                charset="utf-8",
                headers={"Cache-Control": "no-cache"},
            )
        except Exception as e:
            return web.Response(status=500, text=f"Manifest error: {e}")

    async def handle_mobile_index(request):
        return _serve_mobile_file("index.html")

    async def handle_brb_index(request):
        return _serve_mobile_file("brb.html")

    async def handle_casting_couch_index(request):
        return _serve_mobile_file("casting_couch.html")

    async def handle_manifest_brb(request):
        return _serve_manifest_file("manifest_brb.json")

    async def handle_manifest_mobile(request):
        return _serve_manifest_file("manifest_mobile.json")

    async def handle_manifest_casting_couch(request):
        return _serve_manifest_file("manifest_casting_couch.json")

    async def handle_mobile_icon(request):
        filename = str(request.match_info.get("filename", "") or "").strip()
        if not filename or "/" in filename or "\\" in filename or ".." in filename:
            return web.Response(status=403, text="Forbidden")
        if os.path.splitext(filename)[1].lower() != ".png":
            return web.Response(status=403, text="Forbidden")
        target = os.path.join(WEB_MOBILE_ICONS_DIR, filename)
        if not is_within_root(target, WEB_MOBILE_ICONS_DIR) or not os.path.isfile(target):
            return web.Response(status=404, text="Icon not found")
        return web.FileResponse(target, headers={"Cache-Control": "public, max-age=86400"})

    async def handle_mobile_asset(request):
        filename = request.match_info.get("filename", "")
        if "/" in filename or "\\" in filename or ".." in filename:
            return web.Response(status=403, text="Forbidden")
        return _serve_mobile_file(filename)

    async def handle_mobile_queue_status(request):
        scope = request.query.get("scope", "mobile")
        try:
            pq = getattr(prompt_server, "prompt_queue", None)
            if pq is None:
                return web.json_response(inspect_scoped_queue(scope, [], []))
            if hasattr(pq, "get_current_queue_volatile"):
                running, pending = pq.get_current_queue_volatile()
            else:
                running, pending = pq.get_current_queue()
            return web.json_response(inspect_scoped_queue(scope, running, pending))
        except ValueError as e:
            return web.json_response({"status": "error", "error": str(e)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_mobile_bootstrap(request):
        try:
            force_refresh = str(request.query.get("refresh", "") or "").strip().lower() in ("1", "true", "yes")
            now = time.monotonic()
            cached_payload = _BOOTSTRAP_CACHE_STATE["payload"]
            if (
                not force_refresh
                and cached_payload is not None
                and (now - _BOOTSTRAP_CACHE_STATE["ts"]) < BOOTSTRAP_CACHE_TTL_SEC
            ):
                return web.json_response({**cached_payload, "overseer_vram_lock": get_overseer_vram_lock()})

            lock = _get_bootstrap_lock()
            async with lock:
                now = time.monotonic()
                cached_payload = _BOOTSTRAP_CACHE_STATE["payload"]
                if (
                    not force_refresh
                    and cached_payload is not None
                    and (now - _BOOTSTRAP_CACHE_STATE["ts"]) < BOOTSTRAP_CACHE_TTL_SEC
                ):
                    return web.json_response({**cached_payload, "overseer_vram_lock": get_overseer_vram_lock()})

                payload = await asyncio.to_thread(build_bootstrap_payload, force_refresh)
                _BOOTSTRAP_CACHE_STATE["payload"] = payload
                _BOOTSTRAP_CACHE_STATE["ts"] = time.monotonic()
                return web.json_response(payload)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_mobile_model_defaults(request):
        try:
            model_name = request.query.get("model", "")
            if not model_name or model_name == "None":
                return web.json_response({"status": "error", "error": "Missing model parameter"}, status=400)
            result = compute_model_defaults(model_name)
            return web.json_response({"status": "success", **result})
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_mobile_gallery(request):
        scope = request.query.get("scope", "mobile")
        subfolder = request.query.get("subfolder", "")
        try:
            return web.json_response(list_scoped_gallery(scope, subfolder=subfolder))
        except ValueError as e:
            return web.json_response({"error": str(e)}, status=400)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_mobile_image(request):
        scope = request.query.get("scope", "mobile")
        subfolder = request.query.get("subfolder", "")
        filename = request.query.get("filename", "")
        if os.path.splitext(filename)[1].lower() not in ALLOWED_IMAGE_EXTS:
            return web.Response(status=403, text="Forbidden")
        ok, status, resolved_or_err, _ = _resolve_scoped_file_path(scope, subfolder, filename)
        if not ok:
            return web.Response(status=status, text=resolved_or_err)
        if not os.path.isfile(resolved_or_err):
            return web.Response(status=404, text="Image not found")
        return web.FileResponse(resolved_or_err, headers={"Cache-Control": "no-cache"})

    async def handle_mobile_report(request):
        scope = request.query.get("scope", "mobile")
        subfolder = request.query.get("subfolder", "")
        filename = request.query.get("filename", "")
        status, payload = read_scoped_report(scope, subfolder, filename)
        return web.json_response(payload, status=status)

    async def handle_mobile_session_get(request):
        app_name = request.query.get("app", "")
        current_session = request.query.get("current_session")
        try:
            payload = resolve_mobile_session(
                app=app_name,
                current_session=current_session,
                create_new=False,
                create_dir=False,
            )
            return web.json_response(payload)
        except ValueError as e:
            return web.json_response({"status": "error", "error": str(e)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_mobile_session_new(request):
        app_name = request.query.get("app", "")
        current_session = request.query.get("current_session")
        try:
            body = await request.json()
            if isinstance(body, dict):
                if not app_name:
                    app_name = body.get("app", "")
                if not current_session:
                    current_session = body.get("current_session")
        except Exception:
            pass
        try:
            payload = resolve_mobile_session(
                app=app_name,
                current_session=current_session,
                create_new=True,
                create_dir=False,
            )
            return web.json_response(payload)
        except ValueError as e:
            return web.json_response({"status": "error", "error": str(e)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_casting_couch_catalog(request):
        try:
            force_refresh = str(request.query.get("refresh", "") or "").strip().lower() in ("1", "true", "yes")
            now = time.monotonic()
            cached_payload = _CASTING_COUCH_CACHE_STATE["payload"]
            if (
                not force_refresh
                and cached_payload is not None
                and (now - _CASTING_COUCH_CACHE_STATE["ts"]) < CASTING_COUCH_CACHE_TTL_SEC
            ):
                fresh_themes = await asyncio.to_thread(_collect_theme_catalog_grouped)
                refreshed_payload = {**cached_payload, **fresh_themes}
                _CASTING_COUCH_CACHE_STATE["payload"] = refreshed_payload
                return web.json_response(refreshed_payload)

            lock = _get_casting_couch_lock()
            async with lock:
                now = time.monotonic()
                cached_payload = _CASTING_COUCH_CACHE_STATE["payload"]
                if (
                    not force_refresh
                    and cached_payload is not None
                    and (now - _CASTING_COUCH_CACHE_STATE["ts"]) < CASTING_COUCH_CACHE_TTL_SEC
                ):
                    fresh_themes = await asyncio.to_thread(_collect_theme_catalog_grouped)
                    refreshed_payload = {**cached_payload, **fresh_themes}
                    _CASTING_COUCH_CACHE_STATE["payload"] = refreshed_payload
                    return web.json_response(refreshed_payload)

                payload = await asyncio.to_thread(build_casting_couch_catalog, force_refresh)
                _CASTING_COUCH_CACHE_STATE["payload"] = payload
                _CASTING_COUCH_CACHE_STATE["ts"] = time.monotonic()
                return web.json_response(payload)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_mobile_vram_lock(request):
        try:
            force_refresh = str(request.query.get("refresh", "") or "").strip().lower() in ("1", "true", "yes")
            lock_info = await asyncio.to_thread(get_overseer_vram_lock, force_refresh)
            return web.json_response(lock_info)
        except Exception as e:
            return web.json_response({"locked": False, "model": "", "vram_mb": 0, "reason": str(e)}, status=500)

    async def handle_casting_couch_queue(request):
        lock_info = await asyncio.to_thread(get_overseer_vram_lock)
        if lock_info.get("locked"):
            err_msg = format_vram_lock_error(lock_info)
            return web.json_response(
                {
                    "status": "error",
                    "error": err_msg,
                    "overseer_vram_lock": lock_info,
                },
                status=423,
            )

        try:
            body = await request.json()
            if not isinstance(body, dict):
                return web.json_response({"status": "error", "error": "Invalid JSON payload"}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": f"Invalid JSON body: {e}"}, status=400)

        try:
            from modules import big_red_button as mod_brb
        except Exception as e:
            return web.json_response({"status": "error", "error": f"BRB module unavailable: {e}"}, status=500)

        try:
            raw_session = body.get("session_subpath")
            if raw_session:
                session_subpath = normalize_session_subpath(raw_session)
                date_part, sess_part = session_subpath.split("/", 1)
                resolve_mobile_session(
                    "casting_couch",
                    current_session=sess_part,
                    date_str=date_part,
                    create_dir=True,
                )
            else:
                session_subpath = resolve_mobile_session(
                    "casting_couch",
                    create_new=True,
                    create_dir=True,
                )["rel_path"]

            cc_cfg = mod_brb.normalize_casting_couch_config({**body, "session_subpath": session_subpath})
            try:
                batch_count = max(1, min(50, int(body.get("batch_count", 1) or 1)))
            except (TypeError, ValueError):
                batch_count = 1
            client_id = str(body.get("client_id") or f"ssg_cc_{uuid.uuid4().hex[:10]}").strip()

            prompt_ids = []
            port = getattr(prompt_server, "port", None) or request.url.port or 8188
            scheme = request.scheme if request.scheme in ("http", "https") else "http"
            local_prompt_url = f"{scheme}://127.0.0.1:{port}/prompt"

            async with aiohttp.ClientSession() as http_sess:
                for idx in range(batch_count):
                    job_cc_cfg = {**cc_cfg, "walk_index": idx}
                    extra_payload = {
                        "ssg_lane": 99,
                        "ssg_source": "casting_couch",
                        "ssg_app": "casting_couch",
                        "ssg_session_subpath": session_subpath,
                        "ssg_casting_couch": job_cc_cfg,
                    }
                    prompt_req = {
                        "prompt": {"1": {"class_type": "TheBigRedButton", "inputs": {}}},
                        "client_id": client_id,
                        "extra_data": {**extra_payload, "extra_pnginfo": dict(extra_payload)},
                    }
                    async with http_sess.post(local_prompt_url, json=prompt_req) as resp:
                        resp_data = await resp.json(content_type=None)
                        if resp.status >= 400 or (isinstance(resp_data, dict) and resp_data.get("error")):
                            err_msg = resp_data.get("error") if isinstance(resp_data, dict) else f"HTTP {resp.status}"
                            return web.json_response(
                                {"status": "error", "error": err_msg, "prompt_ids": prompt_ids},
                                status=resp.status if resp.status >= 400 else 500,
                            )
                        pid = resp_data.get("prompt_id") if isinstance(resp_data, dict) else None
                        if pid:
                            prompt_ids.append(str(pid))

            return web.json_response({
                "status": "success",
                "queued": len(prompt_ids),
                "prompt_ids": prompt_ids,
                "session_subpath": session_subpath,
                "casting_couch": cc_cfg,
            })
        except ValueError as e:
            return web.json_response({"status": "error", "error": str(e)}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "error": str(e)}, status=500)

    async def handle_lora_variant_map(request):
        try:
            force_refresh = str(request.query.get("refresh") or "").strip().lower() in ("1", "true", "yes")
            synced = await asyncio.to_thread(_sync_lora_catalog_cache, None, None, None, force_refresh)
            variant_map = {}
            for item in synced:
                rel_path = str(item.get("path") or item.get("name") or "").replace("\\", "/").strip()
                if not rel_path or rel_path == "None":
                    continue
                v_badge = item.get("variant_badge") or resolve_model_variant_badge(item.get("family", ""), item)
                variant_map[rel_path] = {
                    "variant_badge": v_badge,
                    "base_model": str(item.get("base_model") or "Unknown").strip() or "Unknown",
                    "classification": str(item.get("classification") or "Style/Aesthetic").strip() or "Style/Aesthetic",
                }
            return web.json_response(variant_map)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    routes.add_get("/ssg/lora/variant_map", handle_lora_variant_map)
    routes.add_get("/api/ssg/lora/variant_map", handle_lora_variant_map)
    routes.add_get("/ssg/mobile", handle_mobile_index)
    routes.add_get("/ssg/mobile/", handle_mobile_index)
    routes.add_get("/ssg/brb", handle_brb_index)
    routes.add_get("/ssg/brb/", handle_brb_index)
    routes.add_get("/ssg/casting_couch", handle_casting_couch_index)
    routes.add_get("/ssg/casting_couch/", handle_casting_couch_index)
    routes.add_get("/ssg/mobile/manifest_brb.json", handle_manifest_brb)
    routes.add_get("/ssg/mobile/manifest_mobile.json", handle_manifest_mobile)
    routes.add_get("/ssg/mobile/manifest_casting_couch.json", handle_manifest_casting_couch)
    routes.add_get("/ssg/mobile/icons/{filename}", handle_mobile_icon)
    routes.add_get("/ssg/mobile/assets/{filename}", handle_mobile_asset)
    routes.add_get("/ssg/mobile/queue_status", handle_mobile_queue_status)
    routes.add_get("/ssg/mobile/vram_lock", handle_mobile_vram_lock)
    routes.add_get("/ssg/mobile/bootstrap", handle_mobile_bootstrap)
    routes.add_get("/ssg/mobile/model_defaults", handle_mobile_model_defaults)
    routes.add_get("/ssg/mobile/gallery", handle_mobile_gallery)
    routes.add_get("/ssg/mobile/image", handle_mobile_image)
    routes.add_get("/ssg/mobile/report", handle_mobile_report)
    routes.add_get("/ssg/mobile/session", handle_mobile_session_get)
    routes.add_post("/ssg/mobile/session/new", handle_mobile_session_new)
    routes.add_get("/ssg/casting_couch/catalog", handle_casting_couch_catalog)
    routes.add_post("/ssg/casting_couch/queue", handle_casting_couch_queue)
    _start_catalog_warmup_thread(delay_sec=2.5)


register_mobile_api_routes()
