# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/phase2b_filters.py
# Status: Phase 2B Optional Tag-Based Theme Filtering, Env-Tag Matching,
#         Linked Props & Camera-Bias Weighted Rolling Helpers.
#         100% backward-compatible with legacy themes lacking Phase 2B fields.
# ==========================================================================

import math
import re

from ssg_prompt_core import extract_theme_entry_text
from .filter_engines import (
    _ENV_INDOOR_RE,
    _card_search_blob,
    _classify_env_sublocation,
)


CAMERA_BIAS_WEIGHT = 4.0

ENV_TAG_SCHEMA = {
    "setting": ("indoor", "outdoor", "vehicle", "water", "void"),
    "weather": ("clear", "rain", "snow", "fog", "storm", "none"),
    "time": ("day", "golden_hour", "night", "artificial"),
    "temp": ("cold", "mild", "hot"),
    "vibe": ("modern", "fantasy", "scifi", "casual", "formal", "nsfw"),
    "space": ("tight", "open"),
}

_ENV_SCHEMA_SETS = {k: frozenset(v) for k, v in ENV_TAG_SCHEMA.items()}

ENV_TAG_ALIASES = {
    "indoors": "indoor",
    "outdoors": "outdoor",
    "goldenhour": "golden_hour",
    "golden_hr": "golden_hour",
    "sunset": "golden_hour",
    "sunrise": "golden_hour",
    "daytime": "day",
    "nighttime": "night",
    "sci_fi": "scifi",
    "science_fiction": "scifi",
    "explicit": "nsfw",
    "r18": "nsfw",
    "cramped": "tight",
    "confined": "tight",
    "enclosed": "tight",
    "expansive": "open",
    "vast": "open",
}

_CAMERA_BIAS_SECTION_ALIASES = {
    "framing_ratios": ("framing_ratios", "aspect_ratio", "ratio", "aspect"),
    "shot_framing": ("shot_framing", "framing", "shot"),
    "vantage_composition": ("vantage_composition", "vantage", "angle"),
    "lens_aperture": ("lens_aperture", "lens", "aperture"),
}

_ENV_VOID_RE = re.compile(
    r"\b(?:void|zero[\s-]?gravity|outer\s+space|starfield|limbo|abstract\s+backdrop|endless\s+(?:white|black)|orbital\s+void)\b",
    re.IGNORECASE,
)
_ENV_WATER_RE = re.compile(
    r"\b(?:underwater|submerged|swimming\s+pool|infinity\s+pool|hot\s+spring|onsen|bathhouse|jacuzzi|hot\s+tub|coral\s+reef|in\s+the\s+water|open\s+ocean|deep\s+sea)\b",
    re.IGNORECASE,
)
_ENV_WEATHER_STORM_RE = re.compile(
    r"\b(?:storm|thunder|lightning|blizzard|tempest|hurricane|typhoon|gale|downpour|torrential)\b",
    re.IGNORECASE,
)
_ENV_WEATHER_SNOW_RE = re.compile(
    r"\b(?:snow|snowfall|snowy|snowbound|snowdrift|frost|frosted|icicle|powder\s+snow|glacier|ice|icy)\b",
    re.IGNORECASE,
)
_ENV_WEATHER_RAIN_RE = re.compile(
    r"\b(?:rain|rainy|rainfall|rain[\s-]slicked|rain[\s-]soaked|wet\s+pavement|drizzle|puddle|monsoon)\b",
    re.IGNORECASE,
)
_ENV_WEATHER_FOG_RE = re.compile(
    r"\b(?:fog|foggy|mist|misty|haze|hazy|smog|cloud[\s-]shrouded)\b",
    re.IGNORECASE,
)
_ENV_TIME_GOLDEN_RE = re.compile(
    r"\b(?:sunset|sunrise|golden\s+hour|alpenglow|dusk|dawn|twilight|late[\s-]afternoon)\b",
    re.IGNORECASE,
)
_ENV_TIME_NIGHT_RE = re.compile(
    r"\b(?:night|midnight|moonlight|moonlit|starlight|starry|nocturnal|after\s+dark|dark\s+sky|late\s+night)\b",
    re.IGNORECASE,
)
_ENV_TIME_DAY_RE = re.compile(
    r"\b(?:daylight|midday|morning|afternoon|sunlit|sunshine|sunny|noon|bright\s+blue\s+sky|bright\s+sky|overcast\s+day)\b",
    re.IGNORECASE,
)
_ENV_TIME_ARTIFICIAL_RE = re.compile(
    r"\b(?:neon|fluorescent|spotlight|stage\s+light|studio\s+light|lamp|lantern|candle|candlelight|fireplace|hearth|chandelier|fairy\s+lights|club\s+light|hologram|terminal)\b",
    re.IGNORECASE,
)
_ENV_TEMP_HOT_RE = re.compile(
    r"\b(?:sauna|boiler\s+room|forge|foundry|volcanic|lava|inferno|desert|dune|sun[\s-]baked|sweltering|scorching|arid|tropical|jungle|savanna|beach|lagoon|summer\s+heat|humid)\b",
    re.IGNORECASE,
)
_ENV_TEMP_COLD_RE = re.compile(
    r"\b(?:snow|winter|frost|frosted|ice|icy|freezing|chilly|glacial|alpine|arctic|tundra|fjord|blizzard|cold\s+air|icicle|polar)\b",
    re.IGNORECASE,
)
_ENV_WARM_INTERIOR_RE = re.compile(
    r"\b(?:warm|cozy|fireplace|hearth|heated|stove|candle|firelight)\b",
    re.IGNORECASE,
)
_ENV_SPACE_TIGHT_RE = re.compile(
    r"\b(?:tight|cramped|narrow|small|closet|elevator|cockpit|booth|nook|alcove|corridor|hallway|alley|alleyway|cell|cage|tunnel|shaft|crawlspace|car\s+interior|sedan|limousine|loft|attic|van\s+interior|truck\s+cab|stairwell|changing\s+room|dressing\s+room|phone\s+booth|shower|hot\s+tub|bunk|pod|capsule|tiny|intimate|confined|enclosed|woodshed|pantry|kitchenette|train\s+compartment)\b",
    re.IGNORECASE,
)
_ENV_SPACE_OPEN_RE = re.compile(
    r"\b(?:open|vast|expansive|sweeping|wide|panorama|panoramic|horizon|vista|clearing|plaza|square|beach|ocean|sea|mountain|valley|canyon|desert|field|meadow|fjord|rooftop|balcony|overlook|terrace|courtyard|stadium|arena|cathedral|grand\s+hall|ballroom|hangar|warehouse|atrium|skyline|boardwalk|lagoon|cove|cliffside|savanna|tundra|wasteland|landscape)\b",
    re.IGNORECASE,
)
_ENV_VIBE_PATTERNS = (
    ("nsfw", re.compile(r"\b(?:nsfw|boudoir|brothel|bdsm|fetish|lingerie|erotic|sensual|strip\s+club|love\s+hotel|harem|succubus)\b", re.IGNORECASE)),
    ("scifi", re.compile(r"\b(?:cyberpunk|sci[\s-]?fi|futuristic|neon|hologram|holographic|spaceship|starship|orbital|zero[\s-]?gravity|mech|android|cybernetic|synthwave|space\s+station|laser|plasma|megacity|cryo|airlock)\b", re.IGNORECASE)),
    ("fantasy", re.compile(r"\b(?:fantasy|medieval|castle|tavern|wizard|witch|apothecary|dragon|elven|elf|fae|fairy|magic|magical|arcane|rune|sorcery|vampire|sanctum|dungeon|kingdom|knight|viking|mythic|enchanted|alchemy)\b", re.IGNORECASE)),
    ("formal", re.compile(r"\b(?:ballroom|gala|masquerade|opera|palace|mansion|penthouse|chandelier|banquet|red\s+carpet|cocktail\s+lounge|luxury|velvet|vip|embassy|formal|royal|aristocrat|black[\s-]tie|cathedral)\b", re.IGNORECASE)),
    ("casual", re.compile(r"\b(?:cozy|cabin|cafe|coffee|beach|resort|park|living\s+room|kitchen|bedroom|porch|backyard|diner|laundromat|apartment|dorm|picnic|camp|pub|casual|lounge|boardwalk|poolside)\b", re.IGNORECASE)),
    ("modern", re.compile(r"\b(?:modern|urban|city|street|alley|office|subway|penthouse|apartment|gym|studio|cafe|diner|club|nightclub|hotel|resort|rooftop|highway|mall|classroom|clinic|lab|laboratory|contemporary)\b", re.IGNORECASE)),
)


def _normalize_tag_token(raw) -> str:
    """Normalize a single Phase 2B tag token (lowercased, underscore-separated, aliased)."""
    if raw is None or isinstance(raw, bool):
        return ""
    s = str(raw).strip().lower()
    if not s:
        return ""
    if ":" in s:
        prefix_raw, val_raw = s.split(":", 1)
        prefix = re.sub(r"[\s\-]+", "_", prefix_raw.strip())
        val_clean = re.sub(r"[\s\-]+", "_", val_raw.strip())
        val_norm = ENV_TAG_ALIASES.get(val_clean, val_clean)
        return f"{prefix}:{val_norm}" if (prefix and val_norm) else ""
    clean = re.sub(r"[\s\-]+", "_", s)
    return ENV_TAG_ALIASES.get(clean, clean)


def _normalize_env_tags_list(raw) -> list:
    """Normalize an optional env_tags value (list, tuple, set, str, or dict) into unique lowercase tags."""
    if not raw:
        return []
    out = []
    seen = set()

    def _add(tok):
        norm = _normalize_tag_token(tok)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)

    if isinstance(raw, str):
        _add(raw)
    elif isinstance(raw, (list, tuple, set, frozenset)):
        for item in raw:
            if isinstance(item, str):
                _add(item)
    elif isinstance(raw, dict):
        for field in ("setting", "weather", "time", "temp", "space"):
            val = raw.get(field)
            if isinstance(val, str) and val.strip():
                _add(val)
        raw_vibes = raw.get("vibe")
        if isinstance(raw_vibes, str):
            _add(raw_vibes)
        elif isinstance(raw_vibes, (list, tuple, set)):
            for v in raw_vibes:
                if isinstance(v, str):
                    _add(v)
        raw_extra = raw.get("tags")
        if isinstance(raw_extra, (list, tuple, set)):
            for t in raw_extra:
                if isinstance(t, str):
                    _add(t)
        for k, v in raw.items():
            if k in ("setting", "weather", "time", "temp", "vibe", "space", "tags"):
                continue
            if isinstance(v, bool) and v:
                _add(k)
            elif isinstance(v, str) and v.strip():
                _add(f"{k}:{v}")
            elif isinstance(v, (list, tuple, set)):
                for item in v:
                    if isinstance(item, str) and item.strip():
                        _add(f"{k}:{item}")
    return out


def has_explicit_env_tags(entry) -> bool:
    """Return True when an entry/theme dict carries a non-empty env_tags or env field."""
    if not isinstance(entry, dict):
        return False
    for key in ("env_tags", "env"):
        val = entry.get(key)
        if isinstance(val, (list, tuple, set)) and any(str(x or "").strip() for x in val):
            return True
        if isinstance(val, dict) and bool(val):
            return True
        if isinstance(val, str) and val.strip():
            return True
    return False


def _build_env_tag_set(anchor=None) -> set:
    """Expand an env anchor dict, set, list, or str into a flat normalized tag set."""
    tag_set = set()
    if not anchor:
        return tag_set
    if isinstance(anchor, (set, frozenset, list, tuple)):
        for t in anchor:
            norm = _normalize_tag_token(t)
            if norm:
                tag_set.add(norm)
        return tag_set
    if isinstance(anchor, str):
        norm = _normalize_tag_token(anchor)
        if norm:
            tag_set.add(norm)
        return tag_set
    if not isinstance(anchor, dict):
        return tag_set

    raw_tags = anchor.get("tags")
    if isinstance(raw_tags, (set, frozenset, list, tuple)):
        for t in raw_tags:
            norm = _normalize_tag_token(t)
            if norm:
                tag_set.add(norm)

    for field in ("setting", "weather", "time", "temp", "vibe", "space"):
        val = anchor.get(field)
        if not val:
            continue
        vals = val if isinstance(val, (list, tuple, set)) else (val,)
        for v in vals:
            norm = _normalize_tag_token(v)
            if not norm:
                continue
            tag_set.add(norm)
            if ":" not in norm:
                tag_set.add(f"{field}:{norm}")
    return tag_set


def env_tags_overlap(tags_a, tags_b) -> bool:
    """Return True when two env tag containers share at least one normalized tag."""
    set_a = _build_env_tag_set(tags_a)
    set_b = _build_env_tag_set(tags_b)
    if not set_a or not set_b:
        return False
    return bool(set_a.intersection(set_b))


def _env_text_blobs(env_card=None, theme=None) -> tuple:
    env_parts = []
    if isinstance(env_card, str):
        env_parts.append(env_card)
    elif isinstance(env_card, dict):
        for k in ("id", "card_id", "label", "booru", "prose", "prompt", "natural", "danbooru"):
            v = env_card.get(k)
            if isinstance(v, str) and v.strip():
                env_parts.append(v)
        toks = env_card.get("tokens")
        if isinstance(toks, str) and toks.strip():
            env_parts.append(toks)
        elif isinstance(toks, dict):
            for v in toks.values():
                if isinstance(v, str) and v.strip():
                    env_parts.append(v)
    env_text = " ".join(env_parts).lower().replace("_", " ")

    theme_parts = []
    if isinstance(theme, dict):
        for k in ("theme_id", "id", "label", "theme_name", "category", "rating"):
            v = theme.get(k)
            if isinstance(v, str) and v.strip():
                theme_parts.append(v)
    theme_text = " ".join(theme_parts).lower().replace("_", " ")
    return env_text, theme_text, f"{env_text} {theme_text}".strip()


def _infer_env_tags(env_card=None, theme=None) -> dict:
    """Infer structured Phase 2B env tags from env_card/theme text as fallback for legacy themes."""
    env_text, theme_text, full_text = _env_text_blobs(env_card, theme)
    primary = env_text or full_text

    if _ENV_VOID_RE.search(primary):
        setting = "void"
    elif _ENV_WATER_RE.search(primary) and not _ENV_INDOOR_RE.search(primary):
        setting = "water"
    else:
        setting = _classify_env_sublocation(env_card) if env_card else "outdoor"

    weather = "none" if setting in ("indoor", "vehicle", "void") else "clear"
    if setting in ("outdoor", "water"):
        if _ENV_WEATHER_STORM_RE.search(primary):
            weather = "storm"
        elif _ENV_WEATHER_SNOW_RE.search(primary):
            weather = "snow"
        elif _ENV_WEATHER_RAIN_RE.search(primary):
            weather = "rain"
        elif _ENV_WEATHER_FOG_RE.search(primary):
            weather = "fog"

    if _ENV_TIME_GOLDEN_RE.search(primary):
        time_val = "golden_hour"
    elif _ENV_TIME_NIGHT_RE.search(primary):
        time_val = "night"
    elif _ENV_TIME_DAY_RE.search(primary):
        time_val = "day"
    elif setting in ("indoor", "vehicle") or _ENV_TIME_ARTIFICIAL_RE.search(primary):
        time_val = "artificial"
    else:
        time_val = "day"

    temp = "mild"
    warm_interior = setting == "indoor" and bool(_ENV_WARM_INTERIOR_RE.search(primary))
    if _ENV_TEMP_HOT_RE.search(primary):
        temp = "hot"
    elif not warm_interior and _ENV_TEMP_COLD_RE.search(primary):
        temp = "cold"
    elif setting != "indoor" and re.search(r"\b(?:tropical|desert|volcanic|summer\s+beach)\b", theme_text):
        temp = "hot"
    elif setting != "indoor" and not warm_interior and re.search(r"\b(?:winter|arctic|tundra|alpine|fjord|snowbound)\b", theme_text):
        temp = "cold"

    vibe_list = []
    is_nsfw_theme = bool(
        isinstance(theme, dict)
        and (
            theme.get("_is_nsfw")
            or str(theme.get("rating") or "").strip().upper() in ("NSFW", "EXPLICIT", "18+", "R18", "ADULT")
        )
    )
    for vibe_key, pattern in _ENV_VIBE_PATTERNS:
        if (vibe_key == "nsfw" and is_nsfw_theme) or pattern.search(full_text):
            vibe_list.append(vibe_key)
    if not vibe_list:
        vibe_list.append("modern")

    space = "tight" if setting == "vehicle" else "open"
    is_tight = bool(_ENV_SPACE_TIGHT_RE.search(primary))
    is_open = bool(_ENV_SPACE_OPEN_RE.search(primary))
    if is_tight and not is_open:
        space = "tight"
    elif is_open and not is_tight:
        space = "open"
    elif is_tight and is_open:
        space = "tight" if re.search(r"\b(?:closet|elevator|cockpit|booth|nook|alcove|cell|cage|tunnel|shaft|car\s+interior|train\s+compartment|capsule|pod|loft|woodshed|alley|alleyway|corridor|hallway)\b", primary, re.IGNORECASE) else "open"

    return {
        "setting": setting,
        "weather": weather,
        "time": time_val,
        "temp": temp,
        "vibe": vibe_list,
        "space": space,
    }


def _extract_explicit_env_fields(raw_explicit) -> tuple:
    explicit_fields = {}
    extra_tags = []
    if isinstance(raw_explicit, str):
        raw_explicit = [raw_explicit]
    if isinstance(raw_explicit, (list, tuple, set)):
        vibe_arr = []
        for raw in raw_explicit:
            norm = _normalize_tag_token(raw)
            if not norm:
                continue
            if ":" in norm:
                f_key, f_val = norm.split(":", 1)
                if f_key == "vibe" and f_val in _ENV_SCHEMA_SETS["vibe"]:
                    if f_val not in vibe_arr:
                        vibe_arr.append(f_val)
                elif f_key in _ENV_SCHEMA_SETS and f_val in _ENV_SCHEMA_SETS[f_key]:
                    explicit_fields[f_key] = f_val
                else:
                    extra_tags.append(norm)
            elif norm in _ENV_SCHEMA_SETS["setting"]:
                explicit_fields["setting"] = norm
            elif norm in _ENV_SCHEMA_SETS["weather"]:
                explicit_fields["weather"] = norm
            elif norm in _ENV_SCHEMA_SETS["time"]:
                explicit_fields["time"] = norm
            elif norm in _ENV_SCHEMA_SETS["temp"]:
                explicit_fields["temp"] = norm
            elif norm in _ENV_SCHEMA_SETS["vibe"]:
                if norm not in vibe_arr:
                    vibe_arr.append(norm)
            elif norm in _ENV_SCHEMA_SETS["space"]:
                explicit_fields["space"] = norm
            else:
                extra_tags.append(norm)
        if vibe_arr:
            explicit_fields["vibe"] = vibe_arr
    elif isinstance(raw_explicit, dict):
        for field in ("setting", "weather", "time", "temp", "space"):
            if raw_explicit.get(field) is not None:
                norm = _normalize_tag_token(raw_explicit.get(field))
                if norm in _ENV_SCHEMA_SETS[field]:
                    explicit_fields[field] = norm
                elif norm:
                    extra_tags.append(f"{field}:{norm}")
        if raw_explicit.get("vibe") is not None:
            raw_v = raw_explicit.get("vibe")
            raw_vibes = raw_v if isinstance(raw_v, (list, tuple, set)) else (raw_v,)
            cleaned = []
            for v in raw_vibes:
                norm = _normalize_tag_token(v)
                if not norm:
                    continue
                if norm in _ENV_SCHEMA_SETS["vibe"]:
                    if norm not in cleaned:
                        cleaned.append(norm)
                else:
                    extra_tags.append(norm)
            if cleaned:
                explicit_fields["vibe"] = cleaned
        raw_tags = raw_explicit.get("tags")
        if isinstance(raw_tags, (list, tuple, set)):
            for t in raw_tags:
                norm = _normalize_tag_token(t)
                if norm:
                    extra_tags.append(norm)
        for k, v in raw_explicit.items():
            if k in ("setting", "weather", "time", "temp", "vibe", "space", "tags"):
                continue
            if isinstance(v, bool) and v:
                norm = _normalize_tag_token(k)
                if norm:
                    extra_tags.append(norm)
            elif isinstance(v, str) and v.strip():
                norm = _normalize_tag_token(f"{k}:{v}")
                if norm:
                    extra_tags.append(norm)
            elif isinstance(v, (list, tuple, set)):
                for item in v:
                    if isinstance(item, str) and item.strip():
                        norm = _normalize_tag_token(f"{k}:{item}")
                        if norm:
                            extra_tags.append(norm)
    return explicit_fields, extra_tags


def resolve_env_anchor_tags(env_card=None, theme=None) -> dict:
    """Resolve Phase 2B env anchor dict combining explicit env_tags with legacy inference fallback."""
    env_raw = None
    if isinstance(env_card, dict):
        env_raw = env_card.get("env_tags") if env_card.get("env_tags") else env_card.get("env")
    theme_raw = theme.get("env_tags") if isinstance(theme, dict) and theme.get("env_tags") else None

    explicit_fields, extra_tags = _extract_explicit_env_fields(env_raw)
    theme_fields, theme_extra = _extract_explicit_env_fields(theme_raw)
    for fk, fv in theme_fields.items():
        if fk not in explicit_fields:
            explicit_fields[fk] = fv
    extra_tags.extend(theme_extra)

    has_env_explicit = bool(env_raw)
    has_theme_explicit = bool(theme_raw)
    explicit_count = len(explicit_fields)
    inferred = None if explicit_count == 6 else _infer_env_tags(env_card, theme)

    setting = explicit_fields.get("setting") or inferred["setting"]
    weather = explicit_fields.get("weather") or inferred["weather"]
    time_val = explicit_fields.get("time") or inferred["time"]
    temp = explicit_fields.get("temp") or inferred["temp"]
    vibe = explicit_fields.get("vibe") or inferred["vibe"]
    space = explicit_fields.get("space") or inferred["space"]

    if explicit_count == 6:
        source = "explicit"
    elif explicit_count > 0 or has_env_explicit or has_theme_explicit:
        source = "hybrid"
    else:
        source = "inferred"

    anchor = {
        "setting": setting,
        "weather": weather,
        "time": time_val,
        "temp": temp,
        "vibe": list(vibe) if isinstance(vibe, (list, tuple, set)) else [vibe],
        "space": space,
        "env_id": str(env_card.get("id") or env_card.get("card_id") or "") if isinstance(env_card, dict) else "",
        "source": source,
        "has_explicit": bool(has_env_explicit or has_theme_explicit),
        "tags": set(),
    }
    anchor["tags"] = _build_env_tag_set(anchor)
    for extra in extra_tags:
        anchor["tags"].add(extra)
    return anchor


def resolve_env_sublocation_with_tags(env_entry, theme=None) -> str:
    """Resolve indoor/outdoor/vehicle sublocation honoring explicit env_tags setting when present."""
    if isinstance(env_entry, dict):
        env_raw = env_entry.get("env_tags") if env_entry.get("env_tags") else env_entry.get("env")
        if env_raw:
            exp_fields, _ = _extract_explicit_env_fields(env_raw)
            exp_setting = exp_fields.get("setting")
            if exp_setting in ("indoor", "outdoor", "vehicle"):
                return exp_setting
    return _classify_env_sublocation(env_entry)


def _extract_constraint_tags(raw) -> tuple:
    """Flatten a requires/excludes field (list, set, str, or dict) into (positive_tags, negated_tags)."""
    positive = []
    negated = []
    if not raw:
        return positive, negated
    if isinstance(raw, str):
        norm = _normalize_tag_token(raw)
        if norm:
            positive.append(norm)
    elif isinstance(raw, (list, tuple, set, frozenset)):
        for item in raw:
            if isinstance(item, str):
                norm = _normalize_tag_token(item)
                if norm:
                    positive.append(norm)
    elif isinstance(raw, dict):
        for k, v in raw.items():
            k_norm = _normalize_tag_token(k)
            if not k_norm:
                continue
            if k_norm == "tags":
                p_sub, n_sub = _extract_constraint_tags(v)
                positive.extend(p_sub)
                negated.extend(n_sub)
                continue
            if isinstance(v, bool):
                if v:
                    positive.append(k_norm)
                else:
                    negated.append(k_norm)
            elif isinstance(v, str) and v.strip():
                val_norm = _normalize_tag_token(f"{k_norm}:{v}")
                if val_norm:
                    positive.append(val_norm)
            elif isinstance(v, (list, tuple, set, frozenset)):
                for item in v:
                    if isinstance(item, str) and item.strip():
                        val_norm = _normalize_tag_token(f"{k_norm}:{item}")
                        if val_norm:
                            positive.append(val_norm)
    return positive, negated


def is_universal_env_card(card) -> bool:
    """Return True when a card defines neither requires nor excludes constraints."""
    if not isinstance(card, dict):
        return True
    req_pos, req_neg = _extract_constraint_tags(card.get("requires"))
    exc_pos, _ = _extract_constraint_tags(card.get("excludes"))
    return not req_pos and not req_neg and not exc_pos


def passes_env_tag_gate(card, env_tags, is_harmony_mode: bool = True) -> bool:
    """Return True if a candidate card's requires/excludes match active env_tags."""
    if not is_harmony_mode:
        return True
    if not isinstance(card, dict):
        return True
    req_pos, req_neg = _extract_constraint_tags(card.get("requires"))
    exc_pos, _ = _extract_constraint_tags(card.get("excludes"))
    if not req_pos and not req_neg and not exc_pos:
        return True
    tag_set = _build_env_tag_set(env_tags)
    for req in req_pos:
        if req not in tag_set:
            return False
    for exc in req_neg:
        if exc in tag_set:
            return False
    for exc in exc_pos:
        if exc in tag_set:
            return False
    return True


def filter_pool_by_env_gate(
    pool,
    env_tags,
    *,
    is_harmony_mode: bool = True,
    optional: bool = False,
    fallback_to_unfiltered: bool = True,
) -> list:
    """Filter a candidate pool using Phase 2B requires/excludes tags with graceful fallback."""
    items = [c for c in (pool or []) if c is not None]
    if not items:
        return []
    if not is_harmony_mode:
        return items
    if all(is_universal_env_card(c) for c in items):
        return items
    gated = [c for c in items if passes_env_tag_gate(c, env_tags, is_harmony_mode=True)]
    if gated:
        return gated
    universal = [c for c in items if is_universal_env_card(c)]
    if universal:
        return universal
    if optional and not fallback_to_unfiltered:
        return []
    return items if fallback_to_unfiltered else []


def is_pose_compatible_with_tight_framing(pose_entry, scenario=None) -> bool:
    """Return False only when explicit Phase 2B tight_safe/requires/excludes mark a pose incompatible."""
    for item in (pose_entry, scenario):
        if not isinstance(item, dict):
            continue
        if item.get("tight_safe") is False:
            return False
        if item.get("tight_safe") is True:
            return True
        exc_pos, _ = _extract_constraint_tags(item.get("excludes"))
        if any(t in ("tight_framing", "closeup", "bust") for t in exc_pos):
            return False
        req_pos, _ = _extract_constraint_tags(item.get("requires"))
        if any(t in ("full_body", "wide_shot") for t in req_pos):
            return False
    return True


def extract_linked_props(*sources) -> list:
    """Collect deduplicated raw linked_prop entries (str, dict, or list) from selected cards."""
    out = []
    seen_str = set()
    seen_ids = set()

    def _add(entry):
        if isinstance(entry, str):
            cleaned = entry.strip()
            if not cleaned:
                return
            key = cleaned.lower()
            if key not in seen_str:
                seen_str.add(key)
                out.append(cleaned)
        elif isinstance(entry, dict) and entry:
            eid = str(entry.get("id") or entry.get("card_id") or "").strip().lower()
            if eid:
                if eid in seen_ids:
                    return
                seen_ids.add(eid)
            out.append(entry)

    for src in sources:
        if not isinstance(src, dict):
            continue
        lp = src.get("linked_prop")
        if not lp:
            continue
        if isinstance(lp, (list, tuple)):
            for item in lp:
                _add(item)
        else:
            _add(lp)
    return out


def resolve_linked_prop_text(raw_prop, raw_prop_pool=None, dialect: str = "STANDARD") -> str:
    """Resolve a linked_prop ID, literal string, or dict card to prompt text."""
    if not raw_prop:
        return ""
    if isinstance(raw_prop, str):
        key = raw_prop.strip()
        if not key:
            return ""
        key_low = key.lower()
        for cand in (raw_prop_pool or ()):
            if not isinstance(cand, dict):
                continue
            cid = str(cand.get("id") or cand.get("card_id") or "").strip().lower()
            if cid and cid == key_low:
                return extract_theme_entry_text(cand, dialect=dialect)
        return key
    if isinstance(raw_prop, dict):
        return extract_theme_entry_text(raw_prop, dialect=dialect)
    return str(raw_prop).strip()


def append_unique_prompt_token(target_list: list, text: str, existing_tokens=None) -> bool:
    """Append text to target_list only if an equivalent normalized string is not already present."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return False
    norm = re.sub(r"\s+", " ", cleaned.lower())
    compare_pool = list(target_list)
    if existing_tokens:
        compare_pool.extend(existing_tokens)
    for item in compare_pool:
        if isinstance(item, str) and re.sub(r"\s+", " ", item.strip().lower()) == norm:
            return False
    target_list.append(cleaned)
    return True


def extract_camera_bias_spec(env_card=None, theme_card=None, section_id: str = "") -> tuple:
    """Extract (hints_list, weighted_hints_dict) from optional camera_bias / camera_hints fields."""
    sec_key = str(section_id or "").strip().lower()
    allowed_keys = _CAMERA_BIAS_SECTION_ALIASES.get(sec_key, (sec_key,) if sec_key else ())
    hints = []
    seen_hints = set()
    weighted = {}

    def _add_hint(val):
        h = str(val or "").strip().lower()
        if h and h not in seen_hints:
            seen_hints.add(h)
            hints.append(h)

    def _add_weighted(key, raw_w):
        h = str(key or "").strip().lower()
        if not h or isinstance(raw_w, bool) or not isinstance(raw_w, (int, float)):
            return
        w = float(raw_w)
        if not math.isfinite(w) or w <= 0.0:
            return
        weighted[h] = max(weighted.get(h, 0.0), w)
        _add_hint(h)

    def _collect(raw):
        if not raw:
            return
        if isinstance(raw, str):
            _add_hint(raw)
        elif isinstance(raw, (list, tuple, set)):
            for item in raw:
                if isinstance(item, str):
                    _add_hint(item)
        elif isinstance(raw, dict):
            matched_section = False
            for k in allowed_keys:
                if k not in raw:
                    continue
                matched_section = True
                val = raw.get(k)
                if isinstance(val, str):
                    _add_hint(val)
                elif isinstance(val, (list, tuple, set)):
                    for item in val:
                        if isinstance(item, str):
                            _add_hint(item)
                elif isinstance(val, dict):
                    for hk, hw in val.items():
                        _add_weighted(hk, hw)
            if not matched_section:
                known_sections = set()
                for alias_tuple in _CAMERA_BIAS_SECTION_ALIASES.values():
                    known_sections.update(alias_tuple)
                if not any(k in known_sections for k in raw.keys()):
                    for hk, hw in raw.items():
                        _add_weighted(hk, hw)

    for src in (env_card, theme_card):
        if not isinstance(src, dict):
            continue
        _collect(src.get("camera_bias"))
        _collect(src.get("camera_hints"))

    return hints, weighted


def extract_camera_bias_hints(env_card=None, theme_card=None, section_id: str = "") -> list:
    """Return deduplicated Phase 2B camera_bias hint strings for a Global Canvas section."""
    hints, _ = extract_camera_bias_spec(env_card=env_card, theme_card=theme_card, section_id=section_id)
    return hints


def matches_camera_bias_hint(card, hints) -> bool:
    """Return True when a Global Canvas card ID, label, tokens, or tags match any camera_bias hint."""
    if not isinstance(card, dict) or not hints:
        return False
    c_id = str(card.get("card_id") or card.get("id") or "").strip().lower()
    c_id_spaced = re.sub(r"[\s_\-]+", " ", c_id)
    blob_parts = [_card_search_blob(card)]
    for t_key in ("tags", "env_tags"):
        t_val = card.get(t_key)
        if isinstance(t_val, (list, tuple, set)):
            blob_parts.extend(str(x or "") for x in t_val)
        elif isinstance(t_val, str):
            blob_parts.append(t_val)
    blob = re.sub(r"[\s_\-]+", " ", " ".join(blob_parts).lower())
    for raw_hint in hints:
        h = str(raw_hint or "").strip().lower()
        if not h:
            continue
        h_under = re.sub(r"[\s\-]+", "_", h)
        h_space = re.sub(r"[\s_\-]+", " ", h)
        if c_id == h or c_id == h_under:
            return True
        if h_under and h_under in c_id:
            return True
        if h_space and (h_space in c_id_spaced or h_space in blob):
            return True
    return False


def pick_weighted_camera_card(
    pool,
    rng,
    *,
    env_card=None,
    theme_card=None,
    section_id: str = "",
    is_harmony_mode: bool = True,
    bias_weight: float = CAMERA_BIAS_WEIGHT,
):
    """Pick a camera card uniformly unless Phase 2B camera_bias matches items in pool."""
    if not pool:
        return None
    if len(pool) == 1 or not is_harmony_mode:
        return rng.choice(pool)
    hints, weighted = extract_camera_bias_spec(
        env_card=env_card,
        theme_card=theme_card,
        section_id=section_id,
    )
    if not hints:
        return rng.choice(pool)

    weights = []
    for card in pool:
        card_w = 1.0
        matched_explicit = False
        if weighted:
            for hk, hw in weighted.items():
                if matches_camera_bias_hint(card, (hk,)):
                    card_w = max(card_w if matched_explicit else 0.0, hw)
                    matched_explicit = True
        if not matched_explicit and matches_camera_bias_hint(card, hints):
            card_w = float(bias_weight)
        weights.append(max(0.0, card_w))

    if len(set(weights)) <= 1:
        return rng.choice(pool)

    total_w = sum(weights)
    if total_w <= 0.0:
        return rng.choice(pool)
    threshold = rng.random() * total_w
    cumulative = 0.0
    for card, w in zip(pool, weights):
        cumulative += w
        if threshold <= cumulative:
            return card
    return pool[-1]

_LIGHT_TIME_DAY_RE = re.compile(
    r"\b(?:daylight|daytime|midday|morning|afternoon|sunlit|sunshine|sunny|high[\s-]?noon|noon|direct\s+sunlight|slanted\s+sunlight|clear[\s-]sky\s+(?:afternoon|day)|bright\s+sun(?:light)?|overcast\s+day(?:light)?)\b",
    re.IGNORECASE,
)
_LIGHT_TIME_GOLDEN_RE = re.compile(
    r"\b(?:golden[\s-]?hour|sunset|sunrise|dawn|dusk|twilight|alpenglow|late[\s-]?afternoon)\b",
    re.IGNORECASE,
)
_LIGHT_TIME_NIGHT_RE = re.compile(
    r"\b(?:night|nighttime|after[\s-]?dark|midnight|moonlight|moonlit|starlight|starry|starlit|nocturnal|late[\s-]?night|dark\s+(?:urban\s+)?sky|night\s+sky|floodlight(?:s|ed)?\s+night|stadium\s+floodlights)\b",
    re.IGNORECASE,
)


def _card_text_blob_for_time(card) -> str:
    if isinstance(card, str):
        return card.lower().replace("_", " ")
    if not isinstance(card, dict):
        return ""
    parts = []
    for k in ("id", "card_id", "label", "booru", "prose", "prompt", "natural", "danbooru"):
        v = card.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    toks = card.get("tokens")
    if isinstance(toks, str) and toks.strip():
        parts.append(toks)
    elif isinstance(toks, dict):
        for v in toks.values():
            if isinstance(v, str) and v.strip():
                parts.append(v)
    return " ".join(parts).lower().replace("_", " ")


def _resolve_env_time_of_day(env_card=None, env_tags=None) -> str:
    """Resolve effective time-of-day ('day', 'golden_hour', 'night', 'artificial', or '')."""
    t_val = ""
    if isinstance(env_tags, dict):
        t_val = _normalize_tag_token(env_tags.get("time"))
    elif env_tags is not None:
        tag_set = _build_env_tag_set(env_tags)
        for cand in ("night", "golden_hour", "day", "artificial"):
            if cand in tag_set or f"time:{cand}" in tag_set:
                t_val = cand
                break
    blob = _card_text_blob_for_time(env_card)
    if blob:
        if _LIGHT_TIME_NIGHT_RE.search(blob) and t_val != "night":
            if re.search(r"\b(?:after[\s-]?dark|midnight|moonlight|moonlit|nocturnal|nighttime|late[\s-]?night|dark\s+sky)\b", blob):
                return "night"
        if not t_val:
            if _LIGHT_TIME_GOLDEN_RE.search(blob):
                return "golden_hour"
            if _LIGHT_TIME_NIGHT_RE.search(blob):
                return "night"
            if _LIGHT_TIME_DAY_RE.search(blob):
                return "day"
    return t_val







def _classify_lighting_time(card) -> str:
    """Classify a lighting card as 'day', 'golden_hour', 'night', or 'neutral'."""
    if not isinstance(card, dict):
        return "neutral"
    req_pos, _ = _extract_constraint_tags(card.get("requires"))
    exc_pos, _ = _extract_constraint_tags(card.get("excludes"))
    if "night" in req_pos or "time:night" in req_pos:
        return "night"
    if "day" in req_pos or "time:day" in req_pos:
        return "day"
    if "golden_hour" in req_pos or "time:golden_hour" in req_pos:
        return "golden_hour"

    blob = _card_text_blob_for_time(card)
    has_day = bool(_LIGHT_TIME_DAY_RE.search(blob))
    has_golden = bool(_LIGHT_TIME_GOLDEN_RE.search(blob))
    has_night = bool(_LIGHT_TIME_NIGHT_RE.search(blob))

    if has_night and not has_day and not has_golden:
        return "night"
    if has_day and not has_night:
        return "day"
    if has_golden and not has_night and not has_day:
        return "golden_hour"
    if has_night and (has_day or has_golden):
        if "night" in exc_pos or "time:night" in exc_pos:
            return "day" if has_day else "golden_hour"
        return "night"
    return "neutral"


def filter_lighting_by_time_of_day(
    pool,
    env_card=None,
    env_tags=None,
    *,
    is_harmony_mode: bool = True,
    fallback_pool=None,
) -> list:
    """Filter thematic_lighting candidates to prevent day/night contradictions with the rolled environment.

    In Harmony mode, night environments never roll daytime/sunlight cards and day environments
    never roll night/moonlight/starlit cards when compatible or neutral alternatives exist.
    In Chaos mode, returns pool unchanged.
    """
    items = [c for c in (pool or []) if c is not None]
    if not items or not is_harmony_mode:
        return items

    env_time = _resolve_env_time_of_day(env_card=env_card, env_tags=env_tags)
    if env_time not in ("night", "day", "golden_hour"):
        return items

    def _partition(cands):
        exact = []
        neutral = []
        soft_alt = []
        for c in cands:
            lt = _classify_lighting_time(c)
            if env_time == "night":
                if lt == "night":
                    exact.append(c)
                elif lt == "neutral":
                    neutral.append(c)
                elif lt == "golden_hour":
                    soft_alt.append(c)
            elif env_time == "day":
                if lt == "day":
                    exact.append(c)
                elif lt == "neutral":
                    neutral.append(c)
                elif lt == "golden_hour":
                    soft_alt.append(c)
            elif env_time == "golden_hour":
                if lt == "golden_hour":
                    exact.append(c)
                elif lt == "neutral":
                    neutral.append(c)
                elif lt == "day":
                    soft_alt.append(c)
        return exact, neutral, soft_alt

    exact, neutral, soft_alt = _partition(items)
    if env_time == "night":
        compat = exact + neutral
        if compat:
            return compat
    else:
        compat = exact + neutral + soft_alt
        if compat:
            return compat

    if fallback_pool:
        all_items = [c for c in fallback_pool if c is not None]
        fb_exact, fb_neutral, fb_soft = _partition(all_items)
        if env_time == "night":
            fb_compat = fb_exact + fb_neutral
            if fb_compat:
                return fb_compat
            if fb_soft:
                return fb_soft
        else:
            fb_compat = fb_exact + fb_neutral + fb_soft
            if fb_compat:
                return fb_compat

    if soft_alt:
        return soft_alt
    return items


