# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/presets_and_prompts.py
# Status: Family Resolution, Media Selection, SFW/NSFW Preset Gating & Prompt Dialect Translator.
# ==========================================================================

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .constants import (
    AUDITION_MEDIA,
    AUDITION_MEDIA_BY_KEY,
    AUDITION_PRESETS,
    DEFAULT_MEDIA_KEYS,
    DEFAULT_NEGATIVE_PROMPT,
    DEFAULT_NSFW_PRESET_ID,
    DEFAULT_PONY_NEGATIVE_PROMPT,
    DEFAULT_PROSE_NEGATIVE_PROMPT,
    DEFAULT_SFW_PRESET_ID,
    get_model_family_spec,
)


def resolve_family_resolution(
    family_key: str,
    width_override: Optional[int] = None,
    height_override: Optional[int] = None,
) -> Tuple[int, int]:
    """
    Resolves native (width, height) from ssg_model_matrix.py for the target model
    family (defaulting to 1024x1024 or the family's first native matrix bucket,
    zero upscaling), snapped cleanly to spatial_compression.
    """
    spec = get_model_family_spec(family_key)
    compression = int(getattr(spec, "spatial_compression", 8) or 8)
    snap_step = max(8, compression)

    if width_override and height_override:
        try:
            ow = max(256, min(4096, (int(width_override) // snap_step) * snap_step))
            oh = max(256, min(4096, (int(height_override) // snap_step) * snap_step))
            return (ow, oh)
        except Exception:
            pass

    native_res = tuple(getattr(spec, "native_resolutions", ()) or ()) if spec is not None else ()
    for bucket in native_res:
        raw = str(bucket or "").lower().strip()
        if "x" not in raw:
            continue
        try:
            ws, hs = raw.split("x", 1)
            bw, bh = int(ws.strip()), int(hs.strip())
            if bw >= 256 and bh >= 256:
                bw = (bw // snap_step) * snap_step
                bh = (bh // snap_step) * snap_step
                return (bw, bh)
        except Exception:
            continue

    return (1024, 1024)


def resolve_selected_media(media_keys: Optional[List[str]] = None) -> List[Dict[str, str]]:
    """Resolves a subset of medium keys ('raw', 'photo', '3d', 'anime') in canonical order."""
    if not media_keys:
        return [AUDITION_MEDIA_BY_KEY[k] for k in DEFAULT_MEDIA_KEYS]
    req = {str(k or "").strip().lower() for k in media_keys if str(k or "").strip()}
    resolved = [m for m in AUDITION_MEDIA if m["key"] in req]
    return resolved or [AUDITION_MEDIA_BY_KEY[k] for k in DEFAULT_MEDIA_KEYS]


def get_presets_for_mode(nsfw_enabled: bool = False) -> List[Dict[str, Any]]:
    """Returns the 3 SFW presets when nsfw_enabled=False or the 3 NSFW presets when True."""
    want_nsfw = bool(nsfw_enabled)
    return [
        {"id": p["id"], "nsfw": bool(p["nsfw"]), "label": p["label"], "summary": p["summary"]}
        for p in AUDITION_PRESETS.values()
        if bool(p["nsfw"]) == want_nsfw
    ]


def resolve_preset_id(preset_id: Optional[str], nsfw_enabled: bool = False) -> str:
    """Strictly gates NSFW presets behind nsfw_enabled=True."""
    pid = str(preset_id or "").strip().lower()
    preset = AUDITION_PRESETS.get(pid)
    if preset is not None:
        if preset["nsfw"] and not bool(nsfw_enabled):
            return DEFAULT_SFW_PRESET_ID
        return pid
    return DEFAULT_NSFW_PRESET_ID if bool(nsfw_enabled) else DEFAULT_SFW_PRESET_ID


def family_requires_empty_negative(family_key: str) -> bool:
    spec = get_model_family_spec(family_key)
    cond_mode = str(getattr(spec, "conditioning_mode", "dual") or "dual").lower()
    fk = str(family_key or "").strip().lower()
    if cond_mode == "single":
        return True
    if fk.startswith(("flux_dev", "flux_schnell", "flux_fast", "flux_kontext", "flux2")):
        return True
    return False


def translate_preset_for_family(
    preset_id: Optional[str],
    family_key: str,
    nsfw_enabled: bool = False,
    medium_key: str = "raw",
    lora_triggers: Optional[List[str]] = None,
    custom_positive: str = "",
    custom_negative: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Translates a curated SFW/NSFW preset (or custom prompt) into the exact
    prompt dialect and negative-prompt policy from ssg_model_matrix.py.
    Supports Raw ('raw') with zero medium tags as well as Photo, 3D CGI, and Anime.
    """
    spec = get_model_family_spec(family_key)
    dialect = str(getattr(spec, "prompt_dialect", "danbooru_tags") or "danbooru_tags").lower()
    cond_mode = str(getattr(spec, "conditioning_mode", "dual") or "dual").lower()
    empty_neg = family_requires_empty_negative(family_key)

    eff_pid = resolve_preset_id(preset_id, nsfw_enabled=nsfw_enabled)
    preset = AUDITION_PRESETS[eff_pid]
    med_spec = AUDITION_MEDIA_BY_KEY.get(str(medium_key or "raw").strip().lower(), AUDITION_MEDIA_BY_KEY["raw"])
    use_prose = dialect == "natural_prose"

    clean_triggers = [str(t).strip() for t in (lora_triggers or []) if str(t).strip()]

    if custom_positive and str(custom_positive).strip():
        body = str(custom_positive).strip()
        quality_prefix = ""
    elif use_prose:
        body = preset["tags_prose"]
        quality_prefix = ""
    else:
        body = preset["tags_booru"]
        if dialect == "score_syntax":
            rating_tag = "rating_explicit" if preset["nsfw"] else "rating_safe"
            quality_prefix = f"score_9, score_8_up, score_7_up, {rating_tag}"
        elif dialect == "danbooru_tags":
            quality_prefix = "masterpiece, best quality, newest, absurdres, highres"
        elif dialect in ("hybrid_prose_tags", "hybrid_tag_prose"):
            quality_prefix = "masterpiece, best quality, highly detailed"
        else:
            quality_prefix = "masterpiece, best quality, high resolution, sharp focus"

    medium_text = ""
    if med_spec["key"] != "raw":
        medium_text = med_spec["tags_prose"] if use_prose else med_spec["tags_booru"]

    if use_prose:
        chunks: List[str] = []
        if medium_text:
            chunks.append(f"Style: {medium_text}.")
        if clean_triggers:
            body_low = body.lower()
            missing = [t for t in clean_triggers if t.lower() not in body_low]
            if missing:
                chunks.append(f"Featuring {', '.join(missing)}.")
        chunks.append(body)
        positive = " ".join(c.strip() for c in chunks if c and c.strip())
    else:
        tag_parts: List[str] = []
        if quality_prefix:
            tag_parts.append(quality_prefix)
        if clean_triggers:
            body_low = body.lower()
            missing = [t for t in clean_triggers if t.lower() not in body_low]
            if missing:
                tag_parts.append(", ".join(missing))
        if medium_text:
            tag_parts.append(medium_text)
        if body:
            tag_parts.append(body)
        positive = ", ".join(p.strip(" ,") for p in tag_parts if p and p.strip(" ,"))

    if empty_neg:
        negative = ""
    elif custom_negative is not None and str(custom_negative).strip():
        negative = str(custom_negative).strip()
    elif dialect == "score_syntax":
        negative = DEFAULT_PONY_NEGATIVE_PROMPT
    elif use_prose:
        negative = DEFAULT_PROSE_NEGATIVE_PROMPT
    else:
        negative = DEFAULT_NEGATIVE_PROMPT

    return {
        "preset_id": eff_pid,
        "preset_label": preset["label"],
        "nsfw_enabled": bool(nsfw_enabled),
        "family_key": str(family_key or "sdxl_base"),
        "dialect": dialect,
        "conditioning_mode": cond_mode,
        "medium_key": med_spec["key"],
        "medium_label": med_spec["label"],
        "positive_prompt": positive,
        "negative_prompt": negative,
    }


def _compose_medium_prompt(
    base_positive: str,
    medium_spec: Dict[str, str],
    family_key: str,
    lora_triggers: Optional[List[str]] = None,
) -> str:
    spec = get_model_family_spec(family_key)
    dialect = str(getattr(spec, "prompt_dialect", "danbooru_tags") or "danbooru_tags").lower()
    is_booru = any(tok in dialect for tok in ("booru", "score", "comma"))
    medium_tags = medium_spec["tags_booru"] if is_booru else medium_spec["tags_prose"]

    parts: List[str] = []
    if lora_triggers:
        base_low = str(base_positive or "").lower()
        missing = [t for t in lora_triggers if t and t.lower() not in base_low]
        if missing:
            parts.append(", ".join(missing))
    if medium_tags:
        parts.append(medium_tags)
    if base_positive and str(base_positive).strip():
        parts.append(str(base_positive).strip())
    return ", ".join(p.strip(" ,") for p in parts if p and p.strip(" ,"))
