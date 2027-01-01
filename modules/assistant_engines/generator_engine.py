# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/generator_engine.py
# Status: Smart Model/LoRA Asset Search & Loading + Minimal Generator Controls
#         (Hands-Off Sampler & Model Matrix) + Random Fill-in-the-Blanks Planner.
# ==========================================================================

from __future__ import annotations

import json
import os
import random
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from ..assistant_asset_index import (
        ASSET_EXTENSIONS,
        detect_asset_family,
        discover_configured_asset_roots,
        get_asset_index,
        read_paired_sidecars,
        read_safetensors_metadata_only,
    )
except ImportError:
    try:
        from modules.assistant_asset_index import (
            ASSET_EXTENSIONS,
            detect_asset_family,
            discover_configured_asset_roots,
            get_asset_index,
            read_paired_sidecars,
            read_safetensors_metadata_only,
        )
    except ImportError:
        ASSET_EXTENSIONS = (".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf", ".sft")
        detect_asset_family = None
        discover_configured_asset_roots = None
        get_asset_index = None
        read_paired_sidecars = None
        read_safetensors_metadata_only = None


BASE_MEDIUM_CATALOG: Tuple[Dict[str, Any], ...] = (
    {
        "id": "medium_photorealistic",
        "label": "Photorealistic",
        "aliases": ("photorealistic", "photoreal", "photo realistic", "realistic", "photo", "photography", "film", "live action", "real"),
    },
    {
        "id": "medium_semirealistic_3d",
        "label": "Semi-Realistic / 3D",
        "aliases": ("semi-realistic", "semi realistic", "semirealistic", "semireal", "2.5d", "25d", "3d", "cg", "cgi", "render", "unreal", "blender"),
    },
    {
        "id": "medium_anime_illustrated",
        "label": "Anime / Illustrated",
        "aliases": ("anime", "illustrated", "illustration", "2d", "manga", "cel", "cel-shaded", "cel shaded", "cartoon"),
    },
    {
        "id": "medium_painterly_graphic",
        "label": "Painterly / Graphic",
        "aliases": ("painterly", "painting", "oil painting", "watercolor", "graphic", "comic", "fine art", "impasto", "gouache"),
    },
)

RATING_OPTIONS: Tuple[str, ...] = ("SFW Only", "ALL", "NSFW Only")

# Strictly forbidden keys: Model Matrix & Theme Deck own these, NOT generator_engine.
FORBIDDEN_GENERATOR_KEYS = frozenset({
    "steps", "cfg", "sampler", "sampler_name", "scheduler", "denoise",
    "vae", "vae_name", "text_encoder", "text_encoders", "clip", "clip_name",
    "aspect_ratio", "width", "height", "focal", "focal_length", "aperture",
    "lens", "lens_aperture", "framing", "framing_ratios", "vantage",
    "vantage_composition", "symbiosis",
})

_STYLE_SYNONYMS: Dict[str, Tuple[str, ...]] = {
    "semi-realistic": ("semi-realistic", "semi realistic", "semireal", "semirealistic", "2.5d", "25d", "3d", "semi_real", "semi-real"),
    "photorealistic": ("photorealistic", "photoreal", "realistic", "real", "photo", "photography", "cyberrealistic", "juggernaut", "realvis", "epicrealism"),
    "anime": ("anime", "2d", "illustrated", "illustration", "manga", "cel", "wai", "noob", "animagine", "hassaku", "kohaku", "novaanime"),
    "painterly": ("painterly", "painting", "oil", "watercolor", "graphic", "comic", "artistic"),
}

_FAMILY_ALIASES: Tuple[Tuple[str, str], ...] = (
    ("illustrious", "illustrious"),
    ("ilxl", "illustrious"),
    ("noobai", "illustrious"),
    ("noob", "illustrious"),
    ("pony", "pony"),
    ("pdxl", "pony"),
    ("flux", "flux"),
    ("krea", "krea"),
    ("chroma", "chroma"),
    ("z-image", "z_image"),
    ("z_image", "z_image"),
    ("zimage", "z_image"),
    ("qwen", "qwen"),
    ("sdxl", "sdxl_base"),
    ("sd3", "sd3"),
    ("sd15", "sd15"),
    ("sd1.5", "sd15"),
)

_NUMBER_WORDS: Dict[str, int] = {
    "one": 1, "a": 1, "an": 1, "single": 1, "solo": 1,
    "two": 2, "couple": 2, "pair": 2, "duo": 2,
    "three": 3, "trio": 3, "four": 4, "quad": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10,
}

_THEME_CACHE: Dict[str, Tuple[Tuple[float, int, float], List[Dict[str, Any]]]] = {}


def _default_themes_dir() -> str:
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "data",
        "themes",
    )


def _strip_forbidden_controls(action: Dict[str, Any]) -> Dict[str, Any]:
    """Guarantees no sampler, Model Matrix, optics, or symbiosis keys ever leak out."""
    return {k: v for k, v in action.items() if str(k).lower() not in FORBIDDEN_GENERATOR_KEYS}


def _themes_dir_cache_key(tdir: str) -> Tuple[float, int, float]:
    try:
        dir_mtime = os.path.getmtime(tdir)
    except OSError:
        dir_mtime = 0.0
    file_count, max_mtime = 0, 0.0
    try:
        for entry in os.scandir(tdir):
            if entry.is_file() and entry.name.lower().endswith(".json"):
                file_count += 1
                try:
                    max_mtime = max(max_mtime, entry.stat().st_mtime)
                except OSError:
                    pass
    except OSError:
        pass
    return (dir_mtime, file_count, max_mtime)


def _index_theme_entry(raw: Dict[str, Any], fallback_stem: str = "") -> Dict[str, Any]:
    tid = str(raw.get("theme_id") or fallback_stem).strip().lower()
    label = str(raw.get("label") or tid.replace("_", " ").title()).strip()
    category = str(raw.get("category") or "").strip()
    rating_raw = str(raw.get("rating") or "SFW").strip().upper()
    is_nsfw = bool(
        raw.get("_is_nsfw") or raw.get("nsfw") or raw.get("is_nsfw")
        or rating_raw in ("NSFW", "EXPLICIT", "18+")
    )
    kw_parts: List[str] = [tid, tid.replace("_", " "), label, category]
    for env in (raw.get("environments") or [])[:6]:
        if isinstance(env, dict):
            kw_parts.append(str(env.get("label") or ""))
            kw_parts.append(str(env.get("booru") or "")[:120])
            kw_parts.append(str(env.get("scene_booru") or "")[:120])
            kw_parts.append(str(env.get("scene_prose") or "")[:160])
    for prop in (raw.get("props_held_items") or [])[:6]:
        if isinstance(prop, str):
            kw_parts.append(prop)
        elif isinstance(prop, dict):
            kw_parts.append(str(prop.get("label") or prop.get("booru") or ""))
    v2_vars = raw.get("vars")
    if isinstance(v2_vars, dict):
        v2_props = v2_vars.get("props")
        if isinstance(v2_props, dict):
            for prop in (v2_props.get("items") or [])[:6]:
                if isinstance(prop, str):
                    kw_parts.append(prop)
                elif isinstance(prop, dict):
                    kw_parts.append(str(prop.get("label") or prop.get("booru") or prop.get("prose") or ""))
        for item in (v2_vars.get("wardrobe") or [])[:8]:
            if isinstance(item, str):
                kw_parts.append(item)
            elif isinstance(item, dict):
                kw_parts.append(str(item.get("label") or item.get("booru") or item.get("prose") or ""))
    return {
        "theme_id": tid,
        "label": label,
        "category": category,
        "rating": "NSFW" if is_nsfw else "SFW",
        "is_nsfw": is_nsfw,
        "search_blob": " ".join(p for p in kw_parts if p).lower(),
    }


def _load_theme_packs_from_dir(tdir: str) -> List[Dict[str, Any]]:
    raw_entries: List[Tuple[str, Dict[str, Any]]] = []
    for fname in sorted(os.listdir(tdir)):
        if not fname.lower().endswith(".json"):
            continue
        stem = os.path.splitext(fname)[0].lower()
        if stem.startswith("prototype_"):
            continue
        try:
            with open(os.path.join(tdir, fname), "r", encoding="utf-8", errors="ignore") as fh:
                raw = json.load(fh)
        except Exception:
            continue
        if not isinstance(raw, dict):
            continue
        raw["theme_id"] = raw.get("theme_id") or stem
        raw_sv = raw.get("schema_version")
        try:
            schema_ver = 0 if isinstance(raw_sv, bool) else int(raw_sv)
        except (TypeError, ValueError):
            schema_ver = 0
        if schema_ver != 2:
            continue
        raw["schema_version"] = 2
        raw_entries.append((stem, raw))
    raw_entries.sort(key=lambda pair: pair[0])
    seen, packs = set(), []
    for stem, data in raw_entries:
        tid_key = str(data.get("theme_id") or stem).strip().lower()
        if tid_key in seen:
            continue
        seen.add(tid_key)
        packs.append(data)
    return packs


def load_available_themes(themes_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    """Loads V2 theme metadata + vibe keywords via ssg_prompt_core (or V2 directory scan) with caching."""
    default_dir = _default_themes_dir()
    tdir = themes_dir or default_dir
    if not os.path.isdir(tdir):
        return []
    cache_key = _themes_dir_cache_key(tdir)
    cached = _THEME_CACHE.get(tdir)
    if cached and cached[0] == cache_key:
        return cached[1]
    packs: Optional[List[Dict[str, Any]]] = None
    if os.path.abspath(tdir) == os.path.abspath(default_dir):
        core_mod = None
        try:
            from data.core import ssg_prompt_core as core_mod
        except ImportError:
            try:
                import ssg_prompt_core as core_mod
            except ImportError:
                core_mod = None
        if core_mod is not None:
            packs = list(core_mod.get_theme_packs() or [])
    if packs is None:
        packs = _load_theme_packs_from_dir(tdir)
    themes = [
        _index_theme_entry(raw)
        for raw in packs
        if isinstance(raw, dict)
        and not str(raw.get("theme_id") or "").strip().lower().startswith("prototype_")
    ]
    _THEME_CACHE[tdir] = (cache_key, themes)
    return themes


def filter_themes_by_rating(themes: Sequence[Dict[str, Any]], rating: str = "SFW Only") -> List[Dict[str, Any]]:
    r = str(rating or "SFW Only").strip()
    if r == "NSFW Only":
        return [t for t in themes if t.get("is_nsfw")]
    if r == "ALL":
        return list(themes)
    return [t for t in themes if not t.get("is_nsfw")]


def match_rating(low: str) -> Optional[str]:
    if re.search(r"\b(?:sfw\s*(?:\+|and|&|/)\s*nsfw|both\s+ratings?|all\s+ratings?|mixed\s+rating)\b", low):
        return "ALL"
    if re.search(r"\b(?:nsfw(?:\s+only)?|explicit|lewd|adult|erotic|18\+|spicy)\b", low):
        return "NSFW Only"
    if re.search(r"\b(?:sfw(?:\s+only)?|safe\s+for\s+work|clean|family\s+friendly)\b", low):
        return "SFW Only"
    return None


def match_base_medium(low: str) -> Optional[Dict[str, Any]]:
    for entry in BASE_MEDIUM_CATALOG:
        for alias in entry["aliases"]:
            if re.search(rf"(?:^|[^a-z0-9]){re.escape(alias)}(?:[^a-z0-9]|$)", low):
                return entry
    return None


def match_themes(
    low: str,
    rating: str = "SFW Only",
    themes_dir: Optional[str] = None,
    max_themes: int = 3,
) -> List[Dict[str, Any]]:
    """Matches themes by exact theme_id/label or general idea/vibe against data/themes/*.json."""
    all_themes = load_available_themes(themes_dir=themes_dir)
    pool = filter_themes_by_rating(all_themes, rating=rating) or all_themes
    if not pool:
        return []

    stop_words = {
        "the", "and", "for", "with", "into", "from", "that", "this", "some", "make",
        "load", "grab", "pick", "run", "arm", "disarm", "generator", "theme", "themes",
        "deck", "decks", "random", "model", "models", "checkpoint", "lora", "loras",
        "character", "regional", "global", "batch", "image", "images", "queue",
        "sfw", "nsfw", "only", "all", "rating", "base", "medium", "style", "vibe",
        "anime", "photorealistic", "realistic", "semi", "painterly", "illustrious",
        "pony", "flux", "sdxl", "set", "use", "please", "give", "want", "something",
    }
    raw_tokens = [t for t in re.findall(r"[a-z0-9]+", low) if len(t) >= 3 and t not in stop_words]

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for th in pool:
        tid = th["theme_id"]
        tid_spaced = tid.replace("_", " ")
        label_low = th["label"].lower()
        cat_low = th["category"].lower()
        blob = th["search_blob"]
        score = 0

        if re.search(rf"(?:^|[^a-z0-9]){re.escape(tid)}(?:[^a-z0-9]|$)", low) or re.search(
            rf"(?:^|[^a-z0-9]){re.escape(tid_spaced)}(?:[^a-z0-9]|$)", low
        ):
            score += 120
        elif label_low and re.search(rf"(?:^|[^a-z0-9]){re.escape(label_low)}(?:[^a-z0-9]|$)", low):
            score += 110

        for tok in raw_tokens:
            if tok in tid.split("_"):
                score += 35
            elif tok in label_low:
                score += 25
            elif cat_low and tok in cat_low:
                score += 18
            elif tok in blob:
                score += 8

        if score >= 16:
            scored.append((score, th))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["theme_id"]))
    return [th for _, th in scored[:max_themes]]


def _extract_family_hint(low: str) -> str:
    for alias, fam in _FAMILY_ALIASES:
        if re.search(rf"(?:^|[^a-z0-9]){re.escape(alias)}(?:[^a-z0-9]|$)", low):
            return fam
    return ""


def _extract_style_hints(low: str) -> List[str]:
    hints: List[str] = []
    for style_key, synonyms in _STYLE_SYNONYMS.items():
        if any(re.search(rf"(?:^|[^a-z0-9]){re.escape(s)}(?:[^a-z0-9]|$)", low) for s in synonyms):
            hints.append(style_key)
    return hints


def _scan_local_assets_fallback(
    asset_kind: str,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
    max_files: int = 400,
) -> List[Dict[str, Any]]:
    """Direct local fallback across folder structure, Civitai sidecars, and .safetensors headers."""
    if not callable(discover_configured_asset_roots):
        return []
    wanted = {"checkpoint", "diffusion_model"} if asset_kind == "model" else {"lora"}
    roots = discover_configured_asset_roots(custom_roots=custom_roots)
    records: List[Dict[str, Any]] = []
    seen = set()

    for a_type, root_dir in roots:
        if a_type not in wanted or not os.path.isdir(root_dir):
            continue
        for dirpath, _dirnames, filenames in os.walk(root_dir):
            for fname in filenames:
                if not fname.lower().endswith(ASSET_EXTENSIONS):
                    continue
                full_path = os.path.join(dirpath, fname)
                norm_key = os.path.normcase(os.path.abspath(full_path))
                if norm_key in seen:
                    continue
                seen.add(norm_key)
                rel_path = os.path.relpath(full_path, root_dir).replace("\\", "/")
                name = os.path.splitext(fname)[0]
                sidecar = read_paired_sidecars(full_path) if callable(read_paired_sidecars) else {}
                header_meta = (
                    read_safetensors_metadata_only(full_path)
                    if callable(read_safetensors_metadata_only) and fname.lower().endswith(".safetensors")
                    else {}
                )
                base_model = str(
                    sidecar.get("base_model")
                    or header_meta.get("modelspec.architecture")
                    or header_meta.get("ss_base_model_version")
                    or ""
                ).strip()
                family = (
                    detect_asset_family(rel_path, base_model=base_model, header_meta=header_meta)
                    if callable(detect_asset_family)
                    else "unknown"
                )
                desc_parts = [str(sidecar.get("description") or "")]
                for hk in ("modelspec.title", "modelspec.description", "ss_output_name", "ss_sd_model_name"):
                    if header_meta.get(hk):
                        desc_parts.append(str(header_meta.get(hk))[:200])
                records.append({
                    "asset_type": a_type,
                    "name": name,
                    "rel_path": rel_path,
                    "family": family,
                    "base_model": base_model,
                    "triggers": list(sidecar.get("triggers") or []),
                    "tags": list(sidecar.get("tags") or []),
                    "description": " ".join(p for p in desc_parts if p).strip(),
                })
                if len(records) >= max_files:
                    return records
    return records


def _collect_asset_candidates(
    asset_kind: str,
    family: str = "",
    asset_index: Any = None,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
) -> List[Dict[str, Any]]:
    candidates: List[Dict[str, Any]] = []
    if custom_roots is None:
        idx = asset_index if asset_index is not None else (get_asset_index() if callable(get_asset_index) else None)
        if idx is not None:
            try:
                candidates = idx.search(query="", asset_type=asset_kind, family=family, limit=50) or []
                if not candidates and family:
                    candidates = idx.search(query="", asset_type=asset_kind, family="", limit=50) or []
            except Exception:
                candidates = []
    if not candidates:
        candidates = _scan_local_assets_fallback(asset_kind, custom_roots=custom_roots)
    return candidates


def _candidate_blob(rec: Dict[str, Any]) -> str:
    parts = [
        str(rec.get("name") or ""),
        str(rec.get("rel_path") or ""),
        str(rec.get("family") or ""),
        str(rec.get("base_model") or ""),
        " ".join(str(t) for t in (rec.get("tags") or [])),
        " ".join(str(t) for t in (rec.get("triggers") or [])),
        str(rec.get("description") or ""),
    ]
    return " ".join(p for p in parts if p).lower().replace("\\", "/")


def search_models_smart(
    query: str = "",
    family: str = "",
    style_hints: Optional[Sequence[str]] = None,
    limit: int = 8,
    asset_index: Any = None,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
) -> List[Dict[str, Any]]:
    """Searches models across folder structure, Civitai sidecars, .safetensors headers, and display names."""
    q_low = str(query or "").strip().lower()
    fam = family or _extract_family_hint(q_low)
    styles = list(style_hints) if style_hints is not None else _extract_style_hints(q_low)
    candidates = _collect_asset_candidates("model", family=fam, asset_index=asset_index, custom_roots=custom_roots)
    if not candidates:
        return []

    stop = {"load", "switch", "use", "pick", "grab", "find", "model", "checkpoint", "unet", "a", "an", "the", "my", "please", "into", "omnibus"}
    q_tokens = [t for t in re.findall(r"[a-z0-9._-]+", q_low) if len(t) >= 2 and t not in stop]

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for rec in candidates:
        blob = _candidate_blob(rec)
        rel_low = str(rec.get("rel_path") or "").lower().replace("\\", "/")
        name_low = str(rec.get("name") or "").lower()
        rec_fam = str(rec.get("family") or "").lower()
        score = 0

        if fam:
            if rec_fam == fam or rec_fam.startswith(fam) or fam in blob:
                score += 60
            else:
                score -= 25

        for st in styles:
            syns = _STYLE_SYNONYMS.get(st, (st,))
            if any(s in rel_low for s in syns):
                score += 45
            elif any(s in blob for s in syns):
                score += 30
            else:
                score -= 10

        for tok in q_tokens:
            if tok in name_low:
                score += 22
            elif tok in rel_low:
                score += 16
            elif tok in blob:
                score += 10

        if not fam and not styles and not q_tokens:
            score += 5
        if score > 0:
            item = dict(rec)
            item["score"] = score
            scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("name") or "").lower()))
    return [item for _, item in scored[:limit]]


def search_loras_smart(
    query: str = "",
    folder_hint: str = "",
    family: str = "",
    is_character: bool = False,
    limit: int = 12,
    asset_index: Any = None,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
) -> List[Dict[str, Any]]:
    """Searches LoRAs across folder structure, Civitai sidecars, .safetensors headers, and display names."""
    q_low = str(query or "").strip().lower()
    folder_low = str(folder_hint or "").strip().lower().replace("\\", "/").strip("/")
    fam = family or _extract_family_hint(q_low)
    candidates = _collect_asset_candidates("lora", family=fam, asset_index=asset_index, custom_roots=custom_roots)
    if not candidates:
        return []

    stop = {
        "load", "grab", "add", "pick", "get", "use", "lora", "loras", "character",
        "characters", "subject", "from", "folder", "into", "regional", "global",
        "boxes", "box", "slots", "slot", "random", "a", "an", "the", "my",
    }
    q_tokens = [t for t in re.findall(r"[a-z0-9._-]+", q_low) if len(t) >= 2 and t not in stop and not t.isdigit()]

    char_pos_tokens = ("character", "char", "subject", "person", "girl", "boy", "woman", "man", "celeb", "oc", "waifu")
    char_neg_tokens = ("style", "concept", "clothing", "outfit", "background", "scene", "slider", "detailer", "pose", "action", "lighting")

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for rec in candidates:
        blob = _candidate_blob(rec)
        rel_low = str(rec.get("rel_path") or "").lower().replace("\\", "/")
        dir_low = os.path.dirname(rel_low)
        name_low = str(rec.get("name") or "").lower()
        rec_fam = str(rec.get("family") or "").lower()
        score = 5

        if folder_low:
            if folder_low in dir_low or f"/{folder_low}/" in f"/{dir_low}/":
                score += 80
            elif folder_low in rel_low:
                score += 45
            else:
                continue

        if fam:
            if rec_fam == fam or rec_fam.startswith(fam) or fam in blob:
                score += 25

        if is_character:
            if any(tok in dir_low or tok in " ".join(rec.get("tags") or []).lower() for tok in char_pos_tokens):
                score += 35
            if any(tok in dir_low for tok in char_neg_tokens):
                score -= 30

        for tok in q_tokens:
            if tok in name_low:
                score += 35
            elif tok in rel_low:
                score += 20
            elif tok in blob:
                score += 12

        if q_tokens and score <= 5:
            continue
        item = dict(rec)
        item["score"] = score
        scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("name") or "").lower()))
    return [item for _, item in scored[:limit]]


_QUESTION_LEAD_RE = re.compile(
    r"^\s*(?:why|how|what|when|where|which|who|should|would|could|does|do|is|are|explain|tell\s+me)\b",
    re.IGNORECASE,
)

_GENERATOR_CONTROL_RE = re.compile(
    r"\b(?:"
    r"(?:arm|disarm|unarm|enable|disable|turn\s+(?:on|off))\s+(?:the\s+)?(?:lip\s+service\s+)?generator"
    r"|generator\s+(?:arm|disarm|on|off|run|batch|rating|themes?|medium)"
    r"|(?:random|surprise)\s+(?:generator\s+)?(?:run|batch|roll|images?|pics?)"
    r"|(?:set|change|pick)\s+(?:the\s+)?(?:base\s+medium|rating|themes?)"
    r"|(?:roll|queue|generate)\s+(?:\d+|one|two|three|four|five|six|some)?\s*(?:random\s+|sfw\s+|nsfw\s+)?(?:images?|pics?|batch|rolls?)"
    r")\b",
    re.IGNORECASE,
)

_LOAD_MODEL_RE = re.compile(
    r"\b(?:load|switch\s+to|swap\s+to|grab|pick|use|select)\s+(?:a\s+|an\s+|the\s+|my\s+)?[^,.!?]{0,60}?\b(?:model|checkpoint|ckpt|unet)\b",
    re.IGNORECASE,
)

_LOAD_LORA_RE = re.compile(
    r"\b(?:load|grab|add|pick|use|assign)\s+(?:a\s+|an\s+|the\s+|my\s+|\d+\s+|(?:one|two|three|four|five|six)\s+)?[^,.!?]{0,60}?\bloras?\b",
    re.IGNORECASE,
)


def matches_generator_intent(low: str) -> bool:
    """Lightweight intent helper for direct Generator / asset-load routing (defers casual questions to LLM)."""
    text = str(low or "").strip()
    if not text or (text.endswith("?") and _QUESTION_LEAD_RE.match(text)):
        return False
    return bool(
        _GENERATOR_CONTROL_RE.search(text)
        or _LOAD_MODEL_RE.search(text)
        or _LOAD_LORA_RE.search(text)
    )


def _parse_small_int(raw: str, default: int = 1, cap: int = 20) -> int:
    s = str(raw or "").strip().lower()
    if s.isdigit():
        return max(1, min(cap, int(s)))
    if s in _NUMBER_WORDS:
        return max(1, min(cap, _NUMBER_WORDS[s]))
    return default


def _extract_batch_count(low: str) -> Tuple[bool, int]:
    """Returns (wants_queue, batch_count)."""
    m_cnt = re.search(
        r"\b(?:run|queue|generate|roll|make|render|batch\s+of)\s+(\d+|one|two|three|four|five|six|seven|eight|ten)\b",
        low,
    )
    if m_cnt:
        return True, _parse_small_int(m_cnt.group(1), default=1, cap=20)
    m_img = re.search(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|ten)\s+(?:random\s+|sfw\s+|nsfw\s+)?(?:images?|pics?|pictures?|generations?|rolls?|renders?|outputs?)\b",
        low,
    )
    if m_img:
        return True, _parse_small_int(m_img.group(1), default=1, cap=20)
    if re.search(r"\b(?:queue(?:\s+it|\s+prompt|\s+now)?|run\s+(?:it|now|generator|a\s+batch)|roll\s+and\s+queue|fire\s+it|generate\s+now)\b", low):
        return True, 1
    return False, 0


def _extract_model_request(cmd: str, low: str) -> Optional[Dict[str, Any]]:
    m = _LOAD_MODEL_RE.search(cmd)
    if not m:
        return None
    phrase = m.group(0).strip()
    phrase_low = phrase.lower()
    fam = _extract_family_hint(phrase_low) or _extract_family_hint(low)
    styles = _extract_style_hints(phrase_low)
    return {"raw": phrase, "family": fam, "styles": styles}


def _extract_lora_request(cmd: str, low: str) -> Optional[Dict[str, Any]]:
    m = _LOAD_LORA_RE.search(cmd)
    if not m:
        return None
    phrase = m.group(0).strip()
    phrase_low = phrase.lower()

    m_cnt = re.search(r"\b(\d+|one|two|three|four|five|six)\b", phrase_low)
    count = _parse_small_int(m_cnt.group(1), default=1, cap=6) if m_cnt else 1

    is_char = bool(re.search(r"\b(?:char|character|characters|subject|subjects|girl|girls|boy|boys|person|people|cast)\b", low))
    folder_hint = ""
    m_folder = re.search(
        r"\b(?:from|in)\s+(?:the\s+)?(?:folder\s+)?['\"]?([a-z0-9_./\\ -]{2,48}?)['\"]?(?=\s+(?:folder|dir|directory|into|in\s+regional|in\s+global|and|then|,|\.|!|\?)|$)",
        cmd[m.start():],
        flags=re.IGNORECASE,
    )
    if m_folder:
        cand = m_folder.group(1).strip(" '\".,")
        if cand.lower() not in ("regional", "global", "regional boxes", "global stack", "toolbox", "lora toolbox"):
            folder_hint = cand

    target_stack = "global"
    if re.search(r"\b(?:regional(?:\s+box(?:es)?|\s+slots?|\s+stack)?|into\s+regions?|per\s+box)\b", low):
        target_stack = "regional"
    elif re.search(r"\b(?:global(?:\s+stack|\s+slot)?|box\s*0)\b", low):
        target_stack = "global"
    elif is_char and count >= 2:
        target_stack = "regional"

    return {
        "raw": phrase,
        "count": count,
        "is_character": is_char,
        "folder_hint": folder_hint,
        "target_stack": target_stack,
        "wants_random": bool(re.search(r"\b(?:random|any|surprise|pick\s+some)\b", low)),
    }


def _build_regional_boxes(count: int) -> List[Dict[str, Any]]:
    n = max(1, min(6, int(count)))
    if n == 1:
        return [{"id": 1, "anchor_xy": [0.50, 0.44], "coords": [0.22, 0.10, 0.78, 0.94], "depth_plane": "FG", "z_index": 1}]
    if n == 2:
        return [
            {"id": 1, "anchor_xy": [0.30, 0.44], "coords": [0.06, 0.10, 0.48, 0.94], "depth_plane": "FG", "z_index": 1},
            {"id": 2, "anchor_xy": [0.70, 0.44], "coords": [0.52, 0.10, 0.94, 0.94], "depth_plane": "MG", "z_index": 2},
        ]
    boxes: List[Dict[str, Any]] = []
    step = 0.68 / max(1, n - 1)
    planes = ["FG", "MG", "MG", "BG", "BG", "BG"]
    for i in range(n):
        cx = round(max(0.12, min(0.88, 0.16 + i * step)), 4)
        cy = round(0.42 + (0.04 if i % 2 == 0 else 0.0), 4)
        half_w = max(0.11, min(0.18, 0.48 / n))
        plane = planes[min(i, len(planes) - 1)]
        boxes.append({
            "id": i + 1,
            "anchor_xy": [cx, cy],
            "coords": [round(max(0.02, cx - half_w), 4), 0.10, round(min(0.98, cx + half_w), 4), 0.94],
            "depth_plane": plane,
            "z_index": 1 if plane == "FG" else (2 if plane == "MG" else 3),
        })
    return boxes


def _plan_asset_load_actions(
    cmd: str,
    low: str,
    lane: int,
    rand: random.Random,
    asset_index: Any = None,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
) -> Tuple[List[Dict[str, Any]], List[str], Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    actions: List[Dict[str, Any]] = []
    notes: List[str] = []
    matched_model: Optional[Dict[str, Any]] = None
    matched_loras: List[Dict[str, Any]] = []

    model_req = _extract_model_request(cmd, low)
    if model_req:
        m_hits = search_models_smart(
            query=model_req["raw"],
            family=model_req["family"],
            style_hints=model_req["styles"],
            limit=6,
            asset_index=asset_index,
            custom_roots=custom_roots,
        )
        if m_hits:
            matched_model = m_hits[0]
            actions.append(_strip_forbidden_controls({
                "type": "set_model",
                "model_name": matched_model["rel_path"],
                "lane": int(lane),
                "family": matched_model.get("family", ""),
            }))
            notes.append(f"Loaded model '{matched_model['rel_path']}' into SSG Model Omnibus")
        else:
            notes.append(f"No indexed checkpoint matched '{model_req['raw']}'")

    lora_req = _extract_lora_request(cmd, low)
    if lora_req:
        target_fam = (matched_model or {}).get("family") or _extract_family_hint(low)
        l_hits = search_loras_smart(
            query=lora_req["raw"],
            folder_hint=lora_req["folder_hint"],
            family=target_fam,
            is_character=lora_req["is_character"],
            limit=max(12, lora_req["count"] * 3),
            asset_index=asset_index,
            custom_roots=custom_roots,
        )
        if l_hits:
            pool = list(l_hits)
            if lora_req["wants_random"] and len(pool) > lora_req["count"]:
                chosen = rand.sample(pool[: max(lora_req["count"] * 2, 8)], lora_req["count"])
            else:
                chosen = pool[: lora_req["count"]]
            matched_loras = chosen
            is_regional = lora_req["target_stack"] == "regional"
            assignments: List[Dict[str, Any]] = []
            for idx_i, l_item in enumerate(chosen, start=1):
                t_box = idx_i if is_regional else 0
                cls_label = "Subject/Character" if lora_req["is_character"] else "Style/Aesthetic"
                actions.append(_strip_forbidden_controls({
                    "type": "manage_lora",
                    "action": "add",
                    "name": l_item["rel_path"],
                    "stack": "regional" if is_regional else "global",
                    "target_box": t_box,
                    "classification": cls_label,
                    "triggers": list(l_item.get("triggers") or []),
                }))
                if is_regional:
                    assignments.append({"lora_name": l_item["rel_path"], "box_id": t_box})
            if is_regional and assignments:
                actions.append(_strip_forbidden_controls({
                    "type": "configure_lip_regional_cast",
                    "cast_count": len(assignments),
                    "cast_size": str(len(assignments)),
                    "boxes": _build_regional_boxes(len(assignments)),
                }))
                actions.append(_strip_forbidden_controls({
                    "type": "assign_regional_loras",
                    "assignments": assignments,
                }))
            stack_txt = "Regional" if is_regional else "Global"
            names_txt = ", ".join(x["name"] for x in chosen)
            notes.append(f"Loaded {len(chosen)} LoRA(s) into {stack_txt} ({names_txt})")
        else:
            notes.append(f"No LoRAs matched '{lora_req['raw']}'")

    return actions, notes, matched_model, matched_loras


def plan_generator_command(
    cmd: str,
    low: str,
    cmd_id: str,
    lane: int,
    snap: Optional[Dict[str, Any]] = None,
    gctx: Optional[Dict[str, Any]] = None,
    *,
    asset_index: Any = None,
    custom_roots: Optional[Dict[str, Sequence[str]]] = None,
    themes_dir: Optional[str] = None,
    rng: Optional[random.Random] = None,
) -> Dict[str, Any]:
    """Plans smart model/LoRA loading, minimal Generator controls, random fill-in-the-blanks, and queue."""
    rand = rng if isinstance(rng, random.Random) else random.Random()
    actions, notes, matched_model, matched_loras = _plan_asset_load_actions(
        cmd, low, lane, rand, asset_index=asset_index, custom_roots=custom_roots
    )

    wants_disarm = bool(re.search(
        r"\b(?:disarm|unarm|disable|deactivate|turn\s+off)\s+(?:the\s+)?(?:lip\s+service\s+)?generator\b|\bgenerator\s+(?:off|disarm)\b",
        low,
    ))
    wants_arm = bool(re.search(
        r"\b(?:arm|enable|activate|turn\s+on)\s+(?:the\s+)?(?:lip\s+service\s+)?generator\b|\bgenerator\s+(?:on|arm)\b",
        low,
    ))
    wants_random_run = bool(re.search(
        r"\b(?:random|surprise)\s+(?:generator\s+)?(?:run|batch|roll|generation|images?|pics?)\b",
        low,
    ))
    wants_gen_control = bool(_GENERATOR_CONTROL_RE.search(low))
    wants_queue, batch_count = _extract_batch_count(low)

    explicit_rating = match_rating(low)
    explicit_medium = match_base_medium(low)
    resolved_rating = explicit_rating or "SFW Only"
    matched_theme_objs = match_themes(low, rating=resolved_rating, themes_dir=themes_dir, max_themes=3)
    has_model_req = bool(_extract_model_request(cmd, low))

    if wants_disarm:
        actions.append(_strip_forbidden_controls({"type": "configure_generator", "armed": False}))
        notes.append("Disarmed Lip Service Generator")
    elif wants_arm or wants_random_run or wants_gen_control or explicit_rating or matched_theme_objs or (explicit_medium and not has_model_req):
        should_arm = wants_arm or wants_random_run or wants_queue or bool(matched_theme_objs and wants_gen_control)
        gen_payload: Dict[str, Any] = {"type": "configure_generator"}
        filled_random: List[str] = []

        if explicit_rating:
            gen_payload["rating"] = explicit_rating
        elif should_arm or wants_random_run:
            gen_payload["rating"] = "SFW Only"
            if wants_random_run:
                filled_random.append("rating=SFW Only")

        eff_rating = gen_payload.get("rating", resolved_rating)

        if matched_theme_objs:
            gen_payload["themes"] = [t["theme_id"] for t in matched_theme_objs]
        elif should_arm or wants_random_run:
            avail = filter_themes_by_rating(load_available_themes(themes_dir=themes_dir), rating=eff_rating)
            if avail:
                pick_n = min(len(avail), rand.choice([1, 2]))
                picked = rand.sample(avail, pick_n)
                gen_payload["themes"] = [t["theme_id"] for t in picked]
                filled_random.append(f"themes={','.join(gen_payload['themes'])}")

        if explicit_medium:
            gen_payload["base_medium"] = explicit_medium["id"]
        elif should_arm or wants_random_run:
            chosen_med = rand.choice(BASE_MEDIUM_CATALOG)
            gen_payload["base_medium"] = chosen_med["id"]
            filled_random.append(f"base_medium={chosen_med['label']}")

        if should_arm:
            gen_payload["armed"] = True

        actions.append(_strip_forbidden_controls(gen_payload))
        parts = []
        if gen_payload.get("armed"):
            parts.append("Armed Generator")
        if gen_payload.get("base_medium"):
            parts.append(f"medium={gen_payload['base_medium']}")
        if gen_payload.get("rating"):
            parts.append(f"rating={gen_payload['rating']}")
        if gen_payload.get("themes"):
            parts.append(f"themes={', '.join(gen_payload['themes'])}")
        if filled_random:
            parts.append(f"(auto-filled: {'; '.join(filled_random)})")
        notes.append(" · ".join(parts) if parts else "Updated Generator settings")

    if wants_queue and not wants_disarm:
        cnt = max(1, min(20, int(batch_count or 1)))
        actions.append(_strip_forbidden_controls({
            "type": "queue_prompt",
            "batch_count": cnt,
            "reason": f"Generator command ({cnt}x)",
        }))
        notes.append(f"Queued batch x{cnt}")

    reply = ". ".join(notes) + "." if notes else "Processed Generator command."
    banner = "GENERATOR DISARMED" if wants_disarm else (
        f"GENERATOR RUN (x{batch_count})" if wants_queue and batch_count > 1 else "GENERATOR / ASSETS READY"
    )
    return {
        "ok": True,
        "matched": bool(actions or notes),
        "intent": "generator_control",
        "command_id": cmd_id,
        "lane": int(lane),
        "generator_protected": False,
        "matched_model": matched_model,
        "matched_loras": matched_loras,
        "banner": banner,
        "actions": actions,
        "reply": reply,
        "spoken_reply": reply,
    }
