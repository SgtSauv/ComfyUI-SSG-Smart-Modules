# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/theme_roller_v2.py
# Status: Isolated Schema V2 Theme Roller (stdlib-only + existing repo helpers).
# ==========================================================================

import math
import re

from ssg_prompt_core import (
    derive_footprint_from_anchor_xy,
    extract_card_token,
    get_theme_catalog,
    migrate_box_to_anchor_xy,
    uses_compact_booru_fields,
)
from .dialect_formatters import (
    _strip_booru_1person,
    _strip_lower_body_segments,
    _strip_ratio_tags,
)
from .filter_engines import (
    _is_extreme_perspective_card,
    _is_incompatible_tight_vantage,
    _is_indoor_blocked_scenic_card,
    _is_tight_framing_card,
    _resolve_giving_active_box_id,
    _resolve_pairing_genders,
)
from .geometry_helpers import (
    DEPTH_TO_ZINDEX,
    PLANE_STAGE_SPECS,
    _is_landscape_aspect,
    _pick_landscape_aspect_from_spec,
    _resolve_perspective_depth_cue,
)
from .phase2b_filters import append_unique_prompt_token


_PLACEHOLDER_RE = re.compile(r"\{[a-zA-Z0-9_]+\}")
_EMPTY_PARENS_RE = re.compile(r"\s*\(\s*[,;\s]*\)")
_MULTI_COMMA_RE = re.compile(r"(?:\s*,\s*){2,}")
_MULTI_SPACE_RE = re.compile(r"\s{2,}")
_WEARING_BARE_RE = re.compile(r"\bwearing\s+(bare\s+skin)\b", re.IGNORECASE)
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:])")
_FOCAL_MM_RE = re.compile(r"(?<!\d)(\d{1,3})\s*mm(?![a-z])", re.IGNORECASE)

_DEPTH_PLANE_MAP = {
    "foreground": "FG", "fg": "FG", "front": "FG",
    "midground": "MG", "mg": "MG", "mid": "MG",
    "background": "BG", "bg": "BG", "back": "BG",
}

_CHEST_PIN_ANCHORS = {
    "center_fg": (0.50, 0.42, "FG"),
    "left_fg": (0.28, 0.42, "FG"),
    "right_fg": (0.72, 0.42, "FG"),
    "far_left_fg": (0.14, 0.42, "FG"),
    "mid_left_fg": (0.38, 0.42, "FG"),
    "mid_right_fg": (0.62, 0.42, "FG"),
    "far_right_fg": (0.86, 0.42, "FG"),
    "center_mg": (0.50, 0.46, "MG"),
    "left_mg": (0.30, 0.46, "MG"),
    "right_mg": (0.70, 0.46, "MG"),
    "mid_left_mg": (0.38, 0.46, "MG"),
    "mid_right_mg": (0.62, 0.46, "MG"),
    "center_bg": (0.50, 0.50, "BG"),
    "left_bg": (0.30, 0.50, "BG"),
    "right_bg": (0.70, 0.50, "BG"),
}

_FRAMING_HINT_TO_CARD_IDS = {
    "extreme_closeup": ("shot_extreme_closeup",),
    "closeup": ("shot_closeup_portrait", "shot_extreme_closeup"),
    "close_up": ("shot_closeup_portrait", "shot_extreme_closeup"),
    "portrait": ("shot_closeup_portrait",),
    "bust": ("shot_bust_chest_up",),
    "chest_up": ("shot_bust_chest_up",),
    "medium": ("shot_waist_up_medium",),
    "waist_up": ("shot_waist_up_medium",),
    "cowboy": ("shot_cowboy_thighs_up",),
    "thighs_up": ("shot_cowboy_thighs_up",),
    "full_body": ("shot_full_body",),
    "fullbody": ("shot_full_body",),
    "wide": ("shot_wide_establishing",),
    "establishing": ("shot_wide_establishing",),
    "epic": ("shot_epic_distant_vista",),
}

_ANGLE_HINT_TO_CARD_IDS = {
    "eye_level": ("vantage_eye_level",),
    "top_down": ("vantage_top_down",),
    "overhead": ("vantage_top_down",),
    "low_angle": ("vantage_low_angle",),
    "from_below": ("vantage_low_angle", "vantage_wide_below"),
    "high_angle": ("vantage_high_angle",),
    "from_above": ("vantage_high_angle", "vantage_wide_above"),
    "dutch_angle": ("vantage_dutch_angle",),
    "wide_head_on": ("vantage_wide_head_on",),
    "wide_above": ("vantage_wide_above",),
    "wide_below": ("vantage_wide_below",),
}

_SECONDARY_SLOTS = {"headwear", "accessories", "footwear"}
_BARE_TAGS = {"bare", "nude", "naked", "bare_minimal"}
_EXPOSED_STATE_IDS = {"pulled_aside", "open", "removed"}


def is_v2_theme(theme) -> bool:
    if not isinstance(theme, dict):
        return False
    raw = theme.get("schema_version")
    if isinstance(raw, bool):
        return False
    try:
        return int(raw) == 2
    except (TypeError, ValueError):
        return False



def _is_nsfw_v2_theme(theme) -> bool:
    if not isinstance(theme, dict):
        return False
    return bool(
        theme.get("_is_nsfw", False)
        or theme.get("is_nsfw", False)
        or theme.get("nsfw", False)
        or str(theme.get("rating", "")).upper().strip() in ("NSFW", "EXPLICIT", "18+")
    )


def _normalize_pairing_mode(cast_pairing) -> str:
    low = str(cast_pairing or "standard").strip().lower()
    if low in ("hetero", "m+f", "mf"):
        return "hetero"
    if low in ("bl", "yaoi", "m+m", "mm"):
        return "BL"
    if low in ("yuri", "gl", "f+f", "ff"):
        return "yuri"
    if low in ("futa", "futanari"):
        return "futa"
    return "standard"


def _to_engine_pairing_mode(norm_pairing: str) -> str:
    return {
        "hetero": "Hetero",
        "BL": "BL",
        "yuri": "Yuri",
        "futa": "Futa",
        "standard": "Auto/Any",
    }.get(norm_pairing, "Auto/Any")


def _extract_dialect_field(entry, is_booru: bool) -> str:
    if entry is None:
        return ""
    if isinstance(entry, str):
        return entry.strip()
    if not isinstance(entry, dict):
        return str(entry).strip()
    if is_booru and "booru" in entry:
        val = entry.get("booru")
        return val.strip() if isinstance(val, str) else ""
    if not is_booru and "prose" in entry:
        val = entry.get("prose")
        return val.strip() if isinstance(val, str) else ""
    order = ("booru", "danbooru", "tags", "prose", "natural") if is_booru else ("prose", "natural", "booru", "danbooru")
    for k in order:
        val = entry.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _clean_rendered_text(text: str, is_booru: bool) -> str:
    if not text:
        return ""
    out = _PLACEHOLDER_RE.sub("", str(text))
    out = _EMPTY_PARENS_RE.sub("", out)
    if not is_booru:
        out = _WEARING_BARE_RE.sub(r"\1", out)
    out = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", out)
    out = _MULTI_COMMA_RE.sub(", ", out)
    out = _MULTI_SPACE_RE.sub(" ", out)
    out = out.strip(" ,;")
    if is_booru:
        deduped, seen = [], set()
        for p in (seg.strip() for seg in out.split(",")):
            if p and p.lower() not in seen:
                seen.add(p.lower())
                deduped.append(p)
        out = ", ".join(deduped)
    else:
        out = re.sub(r",\s*\.", ".", out)
        out = re.sub(r"\.\s*\.", ".", out)
    return out.strip()


def _is_bare_item(item) -> bool:
    if not isinstance(item, dict):
        return False
    slot = str(item.get("slot") or "").strip().lower()
    if slot == "bare_minimal":
        return True
    tags = {str(t).strip().lower() for t in (item.get("tags") or []) if isinstance(t, str)}
    return bool(tags & _BARE_TAGS)


def _item_is_outerwear(item) -> bool:
    if not isinstance(item, dict):
        return False
    slot = str(item.get("slot") or "").strip().lower()
    if slot == "outerwear":
        return True
    tags = {str(t).strip().lower() for t in (item.get("tags") or []) if isinstance(t, str)}
    return "outerwear" in tags


def _item_matches_gender(item, actor_gender: str) -> bool:
    if not isinstance(item, dict):
        return True
    g_norm = str(actor_gender or "female").strip().lower()
    if g_norm in ("futa", "futanari", "woman", "girl", "f"):
        g_norm = "female"
    elif g_norm in ("man", "boy", "m"):
        g_norm = "male"

    allowed = set()
    raw_g = item.get("gender")
    if isinstance(raw_g, str) and raw_g.strip():
        allowed.add(raw_g.strip().lower())
    elif isinstance(raw_g, (list, tuple)):
        for val in raw_g:
            if isinstance(val, str) and val.strip():
                allowed.add(val.strip().lower())

    tags = {str(t).strip().lower() for t in (item.get("tags") or []) if isinstance(t, str)}
    for tg in ("female", "male", "unisex", "futa"):
        if tg in tags:
            allowed.add(tg)

    if not allowed or "unisex" in allowed:
        return True
    if g_norm == "female":
        return "female" in allowed or "futa" in allowed
    if g_norm == "male":
        return "male" in allowed
    return True


def _weighted_choice(items: list, weights: list, rng):
    if not items:
        return None
    total = sum(max(0.0, float(w)) for w in weights)
    if total <= 0.0:
        return rng.choice(items)
    pick = rng.random() * total
    acc = 0.0
    for item, w in zip(items, weights):
        acc += max(0.0, float(w))
        if pick <= acc:
            return item
    return items[-1]


def _weather_item_weight(item, env_weather: list, ignore_weather: bool) -> float:
    if ignore_weather or not env_weather:
        return 1.0
    tags = {str(t).strip().lower() for t in (item.get("tags") or []) if isinstance(t, str)}
    env_w = {str(t).strip().lower() for t in env_weather if isinstance(t, str)}
    weight = 1.0
    weather_keys = ("rain", "snow", "storm", "cold", "cool", "warm", "hot", "wind")
    matched = [wk for wk in weather_keys if wk in env_w and wk in tags]
    if matched:
        weight *= (2.2 ** len(matched))
    if "indoor" in env_w and "indoor_ok" in tags:
        weight *= 1.25
    if "warm" in env_w and ("cold" in tags or "rain" in tags or "snow" in tags) and "warm" not in tags:
        weight *= 0.4
    if "cold" in env_w and "warm" in tags and "cold" not in tags and "rain" not in tags:
        weight *= 0.55
    return max(0.05, weight)


def _resolve_outerwear_policy(env_card: dict, scenario: dict) -> tuple:
    env_mode = str((env_card or {}).get("outerwear") or "optional").strip().lower()
    raw_env_chance = (env_card or {}).get("outerwear_chance")
    if isinstance(raw_env_chance, (int, float)) and not isinstance(raw_env_chance, bool):
        env_chance = max(0.0, min(1.0, float(raw_env_chance)))
    else:
        env_chance = {"off": 0.0, "required": 0.9}.get(env_mode, 0.3)

    sc_override = str((scenario or {}).get("outerwear") or "inherit").strip().lower()
    if sc_override == "off":
        return "off", 0.0, False
    if sc_override == "allow":
        return "optional", max(env_chance, 0.35), False
    if sc_override == "ignore_weather":
        return "optional", min(env_chance, 0.15), True
    return env_mode, env_chance, False


def _resolve_ambient_cast(env_card: dict, scenario: dict, is_booru: bool) -> tuple:
    env_amb = (env_card or {}).get("ambient_cast")
    env_mode = "off"
    env_text = ""
    if isinstance(env_amb, dict):
        env_mode = str(env_amb.get("mode") or "off").strip().lower()
        env_text = _extract_dialect_field(env_amb, is_booru)
    elif isinstance(env_amb, str):
        env_mode = env_amb.strip().lower()

    sc_amb = (scenario or {}).get("ambient_cast")
    sc_mode = "inherit"
    sc_text = ""
    if isinstance(sc_amb, dict):
        sc_mode = str(sc_amb.get("mode") or "inherit").strip().lower()
        sc_text = _extract_dialect_field(sc_amb, is_booru)
    elif isinstance(sc_amb, str) and sc_amb.strip():
        sc_mode = sc_amb.strip().lower()

    eff_mode = env_mode if sc_mode in ("", "inherit") else sc_mode
    if eff_mode not in ("sparse", "crowded"):
        return False, "off", ""

    eff_text = sc_text or env_text
    if not eff_text:
        if eff_mode == "crowded":
            eff_text = "crowd, background people" if is_booru else "a lively crowd of blurred background patrons filling the space"
        else:
            eff_text = "background people" if is_booru else "a few distant background figures softly out of focus"
    return True, eff_mode, eff_text


def _detect_framing_tier(rolled_shot_framing_label: str, scenario: dict, rolled_framing_is_tight: bool) -> str:
    sc_fr = str((scenario or {}).get("framing") or "").strip().lower()
    lbl = str(rolled_shot_framing_label or "").strip().lower()
    blob = f"{sc_fr} {lbl}"
    if any(k in blob for k in ("extreme close", "extreme_closeup", "closeup", "close-up", "portrait", "bust", "chest-up")):
        return "tight"
    if rolled_framing_is_tight:
        return "tight"
    if any(k in blob for k in ("medium", "waist-up", "waist_up")):
        return "medium"
    if any(k in blob for k in ("cowboy", "thighs-up", "thighs_up")):
        return "cowboy"
    return "full"


def _render_garment_with_fresh_adj(item: dict, adj_pool: list, is_booru: bool, rng, used_adjs: set) -> str:
    txt = _extract_dialect_field(item, is_booru)
    if not txt or "{adj}" not in txt:
        return _clean_rendered_text(txt, is_booru)
    if not adj_pool:
        return _clean_rendered_text(txt.replace("{adj}", ""), is_booru)
    candidates = [a for a in adj_pool if a not in used_adjs] or list(adj_pool)
    chosen_adj = str(rng.choice(candidates)).strip()
    used_adjs.add(chosen_adj)
    return _clean_rendered_text(txt.replace("{adj}", chosen_adj), is_booru)


def _select_v2_actor_outfit(
    wardrobe_pool: list,
    adj_pool: list,
    *,
    actor_gender: str,
    env_weather: list,
    outerwear_mode: str,
    outerwear_chance: float,
    ignore_weather: bool,
    framing_tier: str,
    is_booru: bool,
    cast_n: int,
    rng,
) -> tuple:
    """Return (outfit_text, selected_items, is_bare_outfit)."""
    gender_ok = [w for w in wardrobe_pool if isinstance(w, dict) and _item_matches_gender(w, actor_gender)]
    if outerwear_mode == "off":
        gender_ok = [w for w in gender_ok if not _item_is_outerwear(w)]
    if not gender_ok:
        return "", [], False

    by_slot = {}
    for item in gender_ok:
        slot = str(item.get("slot") or "misc").strip().lower()
        by_slot.setdefault(slot, []).append(item)

    def _pick_slot(slot_name: str):
        cands = by_slot.get(slot_name) or []
        if not cands:
            return None
        weights = [_weather_item_weight(c, env_weather, ignore_weather) for c in cands]
        return _weighted_choice(cands, weights, rng)

    selected = []
    core_options = [s for s in ("bare_minimal", "one_piece", "lingerie", "swimwear") if by_slot.get(s)]
    if by_slot.get("top") or by_slot.get("bottom"):
        core_options.append("top_bottom")

    is_bare_outfit = False
    if core_options:
        core_weights = [
            1.5 if opt == "top_bottom" else max(_weather_item_weight(c, env_weather, ignore_weather) for c in by_slot[opt])
            for opt in core_options
        ]
        chosen_core = _weighted_choice(core_options, core_weights, rng)
        if chosen_core == "top_bottom":
            top_item = _pick_slot("top")
            if top_item:
                selected.append(top_item)
            if framing_tier in ("cowboy", "full") or (framing_tier == "medium" and not is_booru):
                bot_item = _pick_slot("bottom")
                if bot_item:
                    selected.append(bot_item)
        else:
            primary_item = _pick_slot(chosen_core)
            if primary_item:
                selected.append(primary_item)
                is_bare_outfit = _is_bare_item(primary_item)

    if outerwear_mode != "off" and by_slot.get("outerwear"):
        if (outerwear_mode == "required") or (rng.random() < outerwear_chance):
            ow_item = _pick_slot("outerwear")
            if ow_item:
                selected.append(ow_item)

    drop_prob = {1: 0.0, 2: 0.50, 3: 0.75}.get(cast_n, 0.90) if is_booru else 0.0
    for sec_slot in ("footwear", "headwear", "accessories"):
        if not by_slot.get(sec_slot):
            continue
        if sec_slot == "footwear" and framing_tier != "full":
            continue
        if is_bare_outfit and sec_slot in ("footwear", "headwear"):
            continue
        if drop_prob > 0.0 and rng.random() < drop_prob:
            continue
        if sec_slot != "accessories" and rng.random() > 0.65:
            continue
        sec_item = _pick_slot(sec_slot)
        if sec_item:
            selected.append(sec_item)

    if any(_is_bare_item(it) for it in selected):
        is_bare_outfit = True

    used_adjs = set()
    rendered_parts = []
    for it in selected:
        piece_txt = _render_garment_with_fresh_adj(it, adj_pool, is_booru, rng, used_adjs)
        if framing_tier == "tight" and piece_txt:
            piece_txt = _strip_lower_body_segments(piece_txt)
        if piece_txt:
            rendered_parts.append(piece_txt)

    if is_booru:
        outfit_text = ", ".join(rendered_parts)
    elif len(rendered_parts) >= 2:
        outfit_text = ", ".join(rendered_parts[:-1]) + ", and " + rendered_parts[-1]
    else:
        outfit_text = rendered_parts[0] if rendered_parts else ""
    return outfit_text, selected, is_bare_outfit


def _resolve_v2_anatomy_token(
    actor_gender: str,
    is_nsfw: bool,
    is_exposed: bool,
    is_booru: bool,
    is_futa_actor: bool = False,
) -> str:
    if not is_nsfw:
        return ""
    g = str(actor_gender or "female").strip().lower()
    if is_futa_actor:
        if is_booru:
            return "futanari, penis, breasts" if is_exposed else "futanari"
        return "feminine curves with erect futanari anatomy" if is_exposed else "feminine curves and a taut athletic build"
    if g == "male":
        if is_booru:
            return "penis, masculine" if is_exposed else "masculine"
        return "broad shoulders and an aroused masculine body" if is_exposed else "broad shoulders and a masculine frame"
    if is_booru:
        return "breasts, pussy" if is_exposed else "soft skin"
    return "flushed bare curves and exposed breasts" if is_exposed else "warm flushed skin and soft curves"


def reconcile_v2_anatomy_for_pairing(
    *,
    pose_tokens_by_box: dict,
    box_tokens: dict,
    boxes: list,
    giving_box_id: int,
    phallus_mode: str,
    is_booru: bool,
) -> None:
    """Reconcile already-resolved V2 {anatomy_N} tokens with Step 5A pairing/giving actor."""
    mode = str(phallus_mode or "").strip().lower()
    all_ids = [0] if not boxes else [int(b.get("id", 0)) for b in boxes if isinstance(b, dict)]

    def _rewrite_tokens(tok_list: list, replacements: tuple):
        if not isinstance(tok_list, list):
            return
        for idx, tok in enumerate(tok_list):
            if not isinstance(tok, str) or not tok:
                continue
            updated = tok
            for old_pat, new_val in replacements:
                updated = old_pat.sub(new_val, updated)
            if updated != tok:
                tok_list[idx] = _clean_rendered_text(updated, is_booru)

    if is_booru:
        futa_to_female = (
            (re.compile(r"\bfutanari\s*,\s*penis\s*,\s*breasts\b", re.IGNORECASE), "breasts, pussy"),
            (re.compile(r"\bfutanari\b", re.IGNORECASE), "soft skin"),
        )
        female_to_futa = (
            (re.compile(r"\bbreasts\s*,\s*pussy\b", re.IGNORECASE), "futanari, penis, breasts"),
        )
        female_to_strapon = (
            (re.compile(r"\bbreasts\s*,\s*pussy\b", re.IGNORECASE), "breasts"),
        )
    else:
        futa_to_female = (
            (re.compile(r"\bfeminine curves with erect futanari anatomy\b", re.IGNORECASE), "flushed bare curves and exposed breasts"),
            (re.compile(r"\bfeminine curves and a taut athletic build\b", re.IGNORECASE), "warm flushed skin and soft curves"),
        )
        female_to_futa = (
            (re.compile(r"\bflushed bare curves and exposed breasts\b", re.IGNORECASE), "feminine curves with erect futanari anatomy"),
        )
        female_to_strapon = ()

    for bid in all_ids:
        target_lists = [box_tokens.get(bid)] if bid == 0 else [pose_tokens_by_box.get(bid), box_tokens.get(bid)]
        if mode == "futa":
            reps = female_to_futa if bid == giving_box_id else futa_to_female
        elif mode == "strapon":
            reps = (futa_to_female + female_to_strapon) if bid == giving_box_id else futa_to_female
        else:
            reps = futa_to_female
        if not reps:
            continue
        for tl in target_lists:
            _rewrite_tokens(tl, reps)


def _collect_chaos_vars(base_theme: dict, theme_catalog, content_rating: str, outerwear_mode: str) -> tuple:
    base_vars = base_theme.get("vars") if isinstance(base_theme.get("vars"), dict) else {}
    rating_norm = str(content_rating or base_theme.get("rating") or "SFW Only").strip().lower()
    allow_nsfw = rating_norm not in ("sfw only", "sfw") and _is_nsfw_v2_theme(base_theme)

    merged_adj = {
        "prose": list((base_vars.get("garment_adj") or {}).get("prose") or []),
        "booru": list((base_vars.get("garment_adj") or {}).get("booru") or []),
    }
    merged_wardrobe = list(base_vars.get("wardrobe") or [])
    merged_states = list(base_vars.get("garment_state") or [])
    merged_expr = list(base_vars.get("facial_expressions") or [])
    merged_gaze = list(base_vars.get("gaze_orientation") or [])
    merged_light = list(base_vars.get("lighting") or [])
    merged_mood = list(base_vars.get("mood") or [])
    merged_fx = list(base_vars.get("fx") or [])
    base_props = base_vars.get("props") if isinstance(base_vars.get("props"), dict) else {}
    merged_prop_chance = float(base_props.get("chance", 0.25) or 0.25)
    merged_props = list(base_props.get("items") or [])

    catalog = theme_catalog if isinstance(theme_catalog, dict) else get_theme_catalog()
    base_id = str(base_theme.get("theme_id") or "").strip().lower()
    donors = []
    for tid, pack in (catalog or {}).items():
        if not is_v2_theme(pack):
            continue
        tid_low = str(tid).strip().lower()
        pack_tid_low = str(pack.get("theme_id") or "").strip().lower()
        if tid_low.startswith("prototype_") or pack_tid_low.startswith("prototype_"):
            continue
        if tid_low == base_id or pack_tid_low == base_id:
            continue
        if not allow_nsfw and _is_nsfw_v2_theme(pack):
            continue
        pvars = pack.get("vars") if isinstance(pack.get("vars"), dict) else {}
        if not pvars:
            continue
        donors.append(str(pack.get("theme_id") or tid))
        padj = pvars.get("garment_adj") if isinstance(pvars.get("garment_adj"), dict) else {}
        merged_adj["prose"].extend(x for x in (padj.get("prose") or []) if x not in merged_adj["prose"])
        merged_adj["booru"].extend(x for x in (padj.get("booru") or []) if x not in merged_adj["booru"])
        merged_wardrobe.extend(pvars.get("wardrobe") or [])
        if allow_nsfw:
            merged_states.extend(pvars.get("garment_state") or [])
        merged_expr.extend(pvars.get("facial_expressions") or [])
        merged_gaze.extend(pvars.get("gaze_orientation") or [])
        merged_light.extend(pvars.get("lighting") or [])
        merged_mood.extend(pvars.get("mood") or [])
        merged_fx.extend(pvars.get("fx") or [])
        pprops = pvars.get("props") if isinstance(pvars.get("props"), dict) else {}
        merged_props.extend(pprops.get("items") or [])

    if outerwear_mode == "off":
        merged_wardrobe = [w for w in merged_wardrobe if not _item_is_outerwear(w)]

    return {
        "garment_adj": merged_adj,
        "wardrobe": merged_wardrobe,
        "garment_state": merged_states,
        "facial_expressions": merged_expr,
        "gaze_orientation": merged_gaze,
        "lighting": merged_light,
        "mood": merged_mood,
        "fx": merged_fx,
        "props": {"chance": merged_prop_chance, "items": merged_props},
    }, donors


def _pick_v2_env(theme: dict, cast_n: int, rng) -> dict:
    envs = [e for e in (theme.get("environments") or []) if isinstance(e, dict)]
    if not envs:
        return {}
    key = str(cast_n if cast_n <= 4 else 4)
    exact = [e for e in envs if isinstance(e.get("scenarios"), dict) and e["scenarios"].get(key)]
    return rng.choice(exact if exact else envs)


def _pick_v2_scenario(env_card: dict, cast_n: int, rng) -> dict:
    sc_map = (env_card or {}).get("scenarios") if isinstance((env_card or {}).get("scenarios"), dict) else {}
    if not sc_map:
        return {}
    for k in (str(cast_n), "4", "3", "2", "1"):
        if int(k) <= max(cast_n, 1) or k == str(cast_n):
            cands = [s for s in (sc_map.get(k) or []) if isinstance(s, dict)]
            if cands:
                return rng.choice(cands)
    for cands in sc_map.values():
        valid = [s for s in (cands or []) if isinstance(s, dict)]
        if valid:
            return rng.choice(valid)
    return {}


def _apply_v2_role_geometry(box_obj: dict, role: dict, *, is_booru_mode: bool, rolled_framing_is_tight: bool) -> None:
    if not isinstance(box_obj, dict) or not isinstance(role, dict):
        return
    pin = str(role.get("chest_pin") or "").strip().lower()
    raw_plane = str(role.get("depth_plane") or role.get("plane") or "").strip().lower()
    ax, ay, pin_plane = _CHEST_PIN_ANCHORS.get(pin, (0.50, 0.42, "FG"))
    plane = _DEPTH_PLANE_MAP.get(raw_plane, pin_plane)
    if plane not in PLANE_STAGE_SPECS:
        plane = "FG"
    clamped_anchor = migrate_box_to_anchor_xy({"anchor_xy": [ax, ay]})
    box_obj["anchor_xy"] = clamped_anchor
    box_obj["plane"] = plane
    box_obj["depth"] = plane
    box_obj["z_index"] = DEPTH_TO_ZINDEX.get(plane, 1)
    box_obj["depth_cue"] = _resolve_perspective_depth_cue(
        plane, is_booru=is_booru_mode, is_tight_framed=rolled_framing_is_tight
    )
    stature = float(box_obj.get("stature_scale", 1.0) or 1.0)
    box_obj["coords"] = derive_footprint_from_anchor_xy(clamped_anchor, plane=plane, stature_scale=stature)
    box_obj["_v2_role_plane"] = plane
    box_obj["is_theme_pinned"] = False


def _pick_canvas_card_by_hint(pool: list, hints, hint_map: dict, rng, is_lens: bool = False):
    if not pool:
        return None
    if isinstance(hints, str):
        hint_list = [hints]
    elif isinstance(hints, (list, tuple)):
        hint_list = [str(h) for h in hints if h]
    else:
        hint_list = []

    matches = []
    # Pass 1: exact card_id / lens_<hint> / hint_map / label match
    for h in hint_list:
        h_low = h.strip().lower()
        if not h_low:
            continue
        h_lens = h_low if h_low.startswith("lens_") else f"lens_{h_low}"
        h_lens_us = h_lens.replace(".", "_")
        target_ids = hint_map.get(h_low, ()) if hint_map else ()
        for c in pool:
            cid = str(c.get("card_id") or "").strip().lower()
            lbl = str(c.get("label") or "").strip().lower()
            if (
                cid in target_ids
                or cid == h_low
                or lbl == h_low
                or (is_lens and (cid == h_lens or cid == h_lens_us or cid.replace(".", "_") == h_lens_us))
            ):
                if c not in matches:
                    matches.append(c)

    # Pass 2: exact focal mm match (e.g. "35mm_f2.8" -> "lens_35mm_f4")
    if is_lens and not matches:
        for h in hint_list:
            mm_m = _FOCAL_MM_RE.search(h.strip().lower())
            if not mm_m:
                continue
            target_mm = int(mm_m.group(1))
            for c in pool:
                cid = str(c.get("card_id") or "").strip().lower()
                if cid == "lens_none":
                    continue
                lbl = str(c.get("label") or "").strip().lower()
                c_mm_m = _FOCAL_MM_RE.search(cid) or _FOCAL_MM_RE.search(lbl)
                if c_mm_m and int(c_mm_m.group(1)) == target_mm:
                    if c not in matches:
                        matches.append(c)

    # Pass 3: nearest focal length fallback (e.g. "28mm_f2.8" -> "lens_24mm_f8" instead of random 85/135mm)
    if is_lens and not matches:
        lens_with_mm = []
        for c in pool:
            cid = str(c.get("card_id") or "").strip().lower()
            if cid == "lens_none":
                continue
            lbl = str(c.get("label") or "").strip().lower()
            c_mm_m = _FOCAL_MM_RE.search(cid) or _FOCAL_MM_RE.search(lbl)
            if c_mm_m:
                lens_with_mm.append((c, int(c_mm_m.group(1))))
        if lens_with_mm:
            best_dist = None
            for h in hint_list:
                mm_m = _FOCAL_MM_RE.search(h.strip().lower())
                if not mm_m:
                    continue
                target_mm = int(mm_m.group(1))
                for c, c_mm in lens_with_mm:
                    dist = abs(c_mm - target_mm)
                    if best_dist is None or dist < best_dist:
                        best_dist = dist
                        matches = [c]
                    elif dist == best_dist and c not in matches:
                        matches.append(c)

    if matches:
        return rng.choice(matches)
    fallback_pool = [c for c in pool if str(c.get("card_id") or "").strip().lower() != "lens_none"] if is_lens else pool
    return rng.choice(fallback_pool or pool)


def _resolve_ratio_pref(raw_ratio, rng) -> str:
    if isinstance(raw_ratio, str):
        return raw_ratio.strip()
    if isinstance(raw_ratio, (list, tuple)):
        choices = [s.strip() for s in raw_ratio if isinstance(s, str) and s.strip()]
        return rng.choice(choices) if choices else ""
    if isinstance(raw_ratio, dict):
        keys, weights = [], []
        for k, v in raw_ratio.items():
            if k is None or isinstance(v, bool):
                continue
            key = str(k).strip()
            if not key:
                continue
            try:
                w = float(v)
            except (TypeError, ValueError):
                continue
            if math.isfinite(w) and w > 0.0:
                keys.append(key)
                weights.append(w)
        return rng.choices(keys, weights=weights, k=1)[0] if keys else ""
    return ""


def _parse_ratio_value(ratio_str: str):
    if not ratio_str:
        return None
    text = str(ratio_str).strip().lower()
    if not text or text == "auto" or ":" not in text:
        return None
    parts = text.split(":")
    if len(parts) != 2:
        return None
    try:
        w = float(parts[0].strip())
        h = float(parts[1].strip())
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(w) and math.isfinite(h) and w > 0.0 and h > 0.0):
        return None
    return w / h


def _match_ratio_card(pool: list, ratio_str: str):
    if not pool or not ratio_str:
        return None
    target = str(ratio_str).strip().lower()
    for c in pool:
        r_val = str(c.get("aspect_ratio") or "").strip().lower()
        lbl = str(c.get("label") or "").strip().lower()
        if r_val == target or f"({target})" in lbl:
            return c
    target_val = _parse_ratio_value(target)
    if target_val is None:
        return None
    best_card = None
    best_dist = None
    for c in pool:
        card_val = _parse_ratio_value(c.get("aspect_ratio"))
        if card_val is None:
            continue
        dist = abs(math.log(target_val / card_val))
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_card = c
    return best_card


def roll_procedural_theme_and_canvas_v2(
    *,
    rolled_theme, theme_catalog, content_rating, chip_state, current_payload,
    decks, card_index, seed, rng, lane, family_key, model_spec,
    effective_dialect, is_booru_mode, is_harmony_mode, copycat_bus_active,
    cast_size, cast_pairing, auto_cast_eligible, has_global_char_lora_only,
    has_manual_global_dna, boxes, manifest, regional_state, regional_items_raw,
    regional_items, regional_lora_map, global_char_loras, global_lora_payload,
    global_dna_payload, global_actor_intent, box_gender_assignments,
    saved_dna_chars, locked_sections, active_global_pillars,
    explicit_locked_sections, armed_candidate_pools, customized_armed_pools,
    locked_framing_card, locked_shot_framing_card, locked_vantage_label,
    locked_lens_label, active_vantage_has_focal_length, box_tokens,
    raw_user_positive, global_stage_prompt, aspect_intent, resolved_cast_n,
) -> dict:
    from .theme_roller import _clamp_auto_cast_after_ratio, _extract_global_canvas_deck_cards, _resolve_armed_pool_cards

    is_booru = bool(is_booru_mode or uses_compact_booru_fields(effective_dialect))
    eff_cast_n = len(boxes) if boxes else 1
    if str(cast_size).isdigit():
        eff_cast_n = max(eff_cast_n, int(cast_size))

    pre_rolled_env = _pick_v2_env(rolled_theme, eff_cast_n, rng)
    pre_selected_sc = _pick_v2_scenario(pre_rolled_env, eff_cast_n, rng)
    rolled_env_id = str(pre_rolled_env.get("id") or "").strip()
    env_weather = [str(w).strip().lower() for w in (pre_rolled_env.get("weather") or []) if isinstance(w, str)]
    rolled_env_sublocation = (
        "indoor" if "indoor" in env_weather
        else ("outdoor" if any(w in env_weather for w in ("outdoor", "rain", "snow")) else "")
    )
    active_env_tags = {"tags": list(env_weather), "has_explicit": bool(env_weather)}
    rolled_env_text = _clean_rendered_text(
        str(pre_rolled_env.get("scene_booru" if is_booru else "scene_prose") or ""), is_booru
    )

    eng_defaults = pre_rolled_env.get("engine_defaults") if isinstance(pre_rolled_env.get("engine_defaults"), dict) else {}
    canvas_cards = _extract_global_canvas_deck_cards(decks or [])
    _locked_secs = set(locked_sections or ())
    _exp_locked_0 = set((explicit_locked_sections or {}).get(0) or ())
    _eff_locked = _locked_secs | _exp_locked_0
    if "lenses" in _locked_secs or "focal_length" in _locked_secs:
        _eff_locked.add("lens_aperture")
    _armed_pools = armed_candidate_pools if isinstance(armed_candidate_pools, dict) else {}
    _custom_pools = set(customized_armed_pools or ())

    raw_fr = [c for c in canvas_cards.get("framing_cards", []) if isinstance(c, dict)]
    all_framing_cards = [c for c in (canvas_cards.get("all_framing_cards") or raw_fr) if isinstance(c, dict)]
    framing_pool = _resolve_armed_pool_cards("framing_ratios", all_framing_cards, raw_fr, _eff_locked, _armed_pools, _custom_pools)

    raw_sh = [c for c in canvas_cards.get("shot_framing_cards", []) if isinstance(c, dict) and str(c.get("card_id") or "") != "shot_auto"]
    all_sh = [c for c in (canvas_cards.get("all_shot_framing_cards") or raw_sh) if isinstance(c, dict)]
    shot_framing_pool = [
        c for c in _resolve_armed_pool_cards("shot_framing", all_sh, raw_sh, _eff_locked, _armed_pools, _custom_pools)
        if isinstance(c, dict) and str(c.get("card_id") or "") != "shot_auto"
    ]

    raw_va = [c for c in canvas_cards.get("vantage_cards", []) if isinstance(c, dict)]
    vantage_pool = _resolve_armed_pool_cards("vantage_composition", raw_va, raw_va, _eff_locked, _armed_pools, _custom_pools)

    raw_ln = [c for c in canvas_cards.get("lens_cards", []) if isinstance(c, dict)]
    all_ln = [c for c in (canvas_cards.get("all_lens_cards") or raw_ln) if isinstance(c, dict)]
    lens_pool = _resolve_armed_pool_cards("lens_aperture", all_ln, raw_ln, _eff_locked, _armed_pools, _custom_pools)
    unlock_all_ratios = bool(rolled_theme.get("unlock_all_ratios", False))

    framing_locked = ("framing_ratios" in active_global_pillars or "framing_ratios" in _eff_locked)
    shot_framing_locked = ("shot_framing" in active_global_pillars or "shot_framing" in _eff_locked)
    vantage_locked = ("vantage_composition" in active_global_pillars or "vantage_composition" in _eff_locked)
    lens_locked = ("lens_aperture" in active_global_pillars or "lens_aperture" in _eff_locked)
    base_aspect_intent = aspect_intent
    inserted_global_tokens = []

    def _apply_canvas_from_scenario(sc_obj: dict, cur_cast_n: int):
        nonlocal aspect_intent
        for tok in inserted_global_tokens:
            if tok in box_tokens[0]:
                box_tokens[0].remove(tok)
        inserted_global_tokens.clear()

        r_card = locked_framing_card
        r_label = str(locked_framing_card.get("label") or "") if isinstance(locked_framing_card, dict) else ""
        cur_aspect = base_aspect_intent
        pref_ratio = _resolve_ratio_pref((sc_obj or {}).get("ratio") or eng_defaults.get("ratio"), rng)
        if framing_pool and not framing_locked:
            cf = _match_ratio_card(framing_pool, pref_ratio) or rng.choice(framing_pool)
            r_card = cf
            active_global_pillars["framing_ratios"] = str(cf.get("card_id") or "")
            r_label = str(cf.get("label") or "")
            cur_aspect = pref_ratio or str(cf.get("aspect_ratio") or cur_aspect)
        elif pref_ratio and not framing_locked and "framing_ratios" not in _custom_pools:
            cur_aspect = pref_ratio

        if not unlock_all_ratios and cur_cast_n >= 3 and not _is_landscape_aspect(cur_aspect):
            cur_aspect = _pick_landscape_aspect_from_spec(model_spec, rng=rng)
            if not framing_locked:
                land_card = _match_ratio_card(framing_pool, cur_aspect) or _match_ratio_card(all_framing_cards, cur_aspect)
                if land_card:
                    r_card = land_card
                    active_global_pillars["framing_ratios"] = str(land_card.get("card_id") or "")
                    r_label = str(land_card.get("label") or "")
        aspect_intent = cur_aspect

        rs_card = locked_shot_framing_card
        rs_label = str(locked_shot_framing_card.get("label") or "") if isinstance(locked_shot_framing_card, dict) else ""
        rs_tok = ""
        pref_framing = (sc_obj or {}).get("framing") or eng_defaults.get("framing")
        if shot_framing_pool and not shot_framing_locked:
            csf = _pick_canvas_card_by_hint(shot_framing_pool, pref_framing, _FRAMING_HINT_TO_CARD_IDS, rng)
            if csf:
                rs_card = csf
                active_global_pillars["shot_framing"] = str(csf.get("card_id") or "")
                rs_label = str(csf.get("label") or "")
                ft = _strip_ratio_tags(extract_card_token(csf, dialect=effective_dialect))
                if ft:
                    rs_tok = ft
                    box_tokens[0].insert(0, ft)
                    inserted_global_tokens.append(ft)
        is_tight = _is_tight_framing_card(rs_card)

        rv_label = locked_vantage_label
        pref_angle = (sc_obj or {}).get("camera_angle") or eng_defaults.get("camera_angle")
        if vantage_pool and not vantage_locked:
            vp = vantage_pool
            if rolled_env_sublocation == "indoor" and not unlock_all_ratios:
                vp = [c for c in vp if not _is_indoor_blocked_scenic_card(c)] or vp
            if is_harmony_mode and is_tight:
                vp = [c for c in vp if not _is_incompatible_tight_vantage(c)] or vp
            if len(regional_lora_map) >= 2 and not copycat_bus_active:
                vp = [c for c in vp if not _is_extreme_perspective_card(c)] or vp
            chosen_v = _pick_canvas_card_by_hint(vp, pref_angle, _ANGLE_HINT_TO_CARD_IDS, rng)
            if chosen_v:
                active_global_pillars["vantage_composition"] = str(chosen_v.get("card_id") or "")
                rv_label = str(chosen_v.get("label") or "")
                vt = _strip_ratio_tags(extract_card_token(chosen_v, dialect=effective_dialect))
                if vt:
                    box_tokens[0].insert(1 if box_tokens[0] else 0, vt)
                    inserted_global_tokens.append(vt)

        rl_label = locked_lens_label
        pref_lens = (sc_obj or {}).get("lens") or eng_defaults.get("lens")
        if lens_pool and not active_vantage_has_focal_length and not lens_locked:
            chosen_l = _pick_canvas_card_by_hint(lens_pool, pref_lens, {}, rng, is_lens=True)
            if chosen_l:
                active_global_pillars["lens_aperture"] = str(chosen_l.get("card_id") or "")
                if chosen_l.get("card_id") != "lens_none":
                    rl_label = str(chosen_l.get("label") or "")
                    lt = _strip_ratio_tags(extract_card_token(chosen_l, dialect=effective_dialect))
                    if lt:
                        box_tokens[0].insert(min(2, len(box_tokens[0])), lt)
                        inserted_global_tokens.append(lt)
                else:
                    rl_label = "None"
        return r_card, r_label, rs_card, rs_label, rs_tok, is_tight, rv_label, rl_label

    (
        rolled_framing_card, rolled_framing_label, rolled_shot_framing_card,
        rolled_shot_framing_label, rolled_framing_token, rolled_framing_is_tight,
        rolled_vantage_label, rolled_lens_label,
    ) = _apply_canvas_from_scenario(pre_selected_sc, eff_cast_n)

    clamp_state = _clamp_auto_cast_after_ratio(
        aspect_intent=aspect_intent, model_spec=model_spec, family_key=family_key,
        unlock_all_ratios=unlock_all_ratios, auto_cast_eligible=auto_cast_eligible,
        cast_size=cast_size, has_global_char_lora_only=has_global_char_lora_only,
        has_manual_global_dna=has_manual_global_dna, is_sequential_walk=False,
        sequential_cast_n=None, boxes=boxes, manifest=manifest,
        regional_state=regional_state, regional_items=regional_items,
        regional_items_raw=regional_items_raw, regional_lora_map=regional_lora_map,
        global_char_loras=global_char_loras, global_lora_payload=global_lora_payload,
        global_dna_payload=global_dna_payload, global_actor_intent=global_actor_intent,
        box_gender_assignments=box_gender_assignments,
        cast_pairing=_to_engine_pairing_mode(_normalize_pairing_mode(cast_pairing)),
        saved_dna_chars=saved_dna_chars, is_booru_mode=is_booru,
        resolved_cast_n=resolved_cast_n, rng=rng,
    )

    clamped_cast_n = len(clamp_state["boxes"]) if clamp_state["boxes"] else int(clamp_state["resolved_cast_n"] or 1)
    if clamped_cast_n != eff_cast_n and len((pre_selected_sc or {}).get("roles") or []) != clamped_cast_n:
        pre_selected_sc = _pick_v2_scenario(pre_rolled_env, clamped_cast_n, rng)
        (
            rolled_framing_card, rolled_framing_label, rolled_shot_framing_card,
            rolled_shot_framing_label, rolled_framing_token, rolled_framing_is_tight,
            rolled_vantage_label, rolled_lens_label,
        ) = _apply_canvas_from_scenario(pre_selected_sc, clamped_cast_n)

    return {
        "rolled_theme": rolled_theme,
        "unlock_all_ratios": unlock_all_ratios,
        "is_sequential_walk": False,
        "sequential_walk_index": None,
        "sequential_selected_scenario": pre_selected_sc or None,
        "sequential_cast_n": None,
        "pre_rolled_env": pre_rolled_env,
        "rolled_env_id": rolled_env_id,
        "rolled_env_text": rolled_env_text,
        "rolled_env_sublocation": rolled_env_sublocation,
        "active_env_tags": active_env_tags,
        "framing_pool": framing_pool,
        "shot_framing_pool": shot_framing_pool,
        "rolled_framing_card": rolled_framing_card,
        "rolled_framing_label": rolled_framing_label,
        "rolled_shot_framing_card": rolled_shot_framing_card,
        "rolled_shot_framing_label": rolled_shot_framing_label,
        "rolled_framing_token": rolled_framing_token,
        "rolled_framing_is_tight": rolled_framing_is_tight,
        "rolled_vantage_label": rolled_vantage_label,
        "rolled_lens_label": rolled_lens_label,
        "aspect_intent": aspect_intent,
        "boxes": clamp_state["boxes"],
        "regional_items": clamp_state["regional_items"],
        "regional_lora_map": clamp_state["regional_lora_map"],
        "global_lora_payload": clamp_state["global_lora_payload"],
        "global_dna_payload": global_dna_payload,
        "global_actor_intent": clamp_state["global_actor_intent"],
        "box_gender_assignments": clamp_state["box_gender_assignments"],
        "resolved_cast_n": clamp_state["resolved_cast_n"],
        "safe_cast_info": clamp_state["safe_cast_info"],
    }


def roll_theme_scene_and_wardrobe_v2(
    rolled_theme,
    *,
    pre_rolled_env,
    rolled_env_id,
    rolled_env_text,
    rolled_env_sublocation,
    is_sequential_walk,
    sequential_selected_scenario,
    boxes,
    target_boxes,
    active_regions,
    explicit_locked_sections,
    box_gender_assignments,
    box_tokens,
    pose_tokens_by_box,
    wardrobe_tokens_by_box,
    prop_tokens_by_box,
    effective_dialect,
    is_booru_mode,
    is_harmony_mode,
    rolled_framing_is_tight,
    rng,
    active_env_tags=None,
    avoid_contact_poses: bool = False,
    theme_catalog=None,
    content_rating=None,
    cast_pairing=None,
    chip_state=None,
    chaos=None,
    rolled_shot_framing_label: str = "",
) -> dict:
    is_booru = bool(is_booru_mode or uses_compact_booru_fields(effective_dialect))
    rolled_theme_id = str(rolled_theme.get("theme_id") or "").strip()
    rolled_theme_label = str(
        rolled_theme.get("label") or rolled_theme_id.replace("_", " ").title()
    )
    is_nsfw_theme = _is_nsfw_v2_theme(rolled_theme)
    rating_norm = str(content_rating or rolled_theme.get("rating") or "SFW Only").strip().lower()
    is_nsfw_active = bool(is_nsfw_theme and rating_norm not in ("sfw only", "sfw"))
    norm_pairing = _normalize_pairing_mode(cast_pairing or (chip_state or {}).get("cast_pairing"))
    chaos_active = bool(
        chaos
        if chaos is not None
        else ((chip_state or {}).get("chaos") or (chip_state or {}).get("theme_chaos") or (chip_state or {}).get("chaos_mode"))
    )

    cast_n = len(active_regions) if active_regions else max(len(boxes), 1)
    chosen_env = pre_rolled_env if isinstance(pre_rolled_env, dict) and pre_rolled_env else _pick_v2_env(rolled_theme, cast_n, rng)
    if not rolled_env_id:
        rolled_env_id = str(chosen_env.get("id") or "").strip()
    env_weather = [str(w).strip().lower() for w in (chosen_env.get("weather") or []) if isinstance(w, str)]
    if not rolled_env_sublocation:
        rolled_env_sublocation = (
            "indoor" if "indoor" in env_weather
            else ("outdoor" if any(w in env_weather for w in ("outdoor", "rain", "snow")) else "")
        )
    active_env_tags = active_env_tags if isinstance(active_env_tags, dict) else {"tags": list(env_weather), "has_explicit": bool(env_weather)}

    selected_scenario = sequential_selected_scenario if (isinstance(sequential_selected_scenario, dict) and sequential_selected_scenario.get("roles")) else _pick_v2_scenario(chosen_env, cast_n, rng)
    outerwear_mode, outerwear_chance, ignore_weather = _resolve_outerwear_policy(chosen_env, selected_scenario)
    ambient_active, ambient_mode, ambient_text = _resolve_ambient_cast(chosen_env, selected_scenario, is_booru)

    if chaos_active:
        vars_pool, chaos_donors = _collect_chaos_vars(rolled_theme, theme_catalog, content_rating, outerwear_mode)
    else:
        raw_v = rolled_theme.get("vars") if isinstance(rolled_theme.get("vars"), dict) else {}
        vars_pool = dict(raw_v)
        chaos_donors = []

    raw_adj = vars_pool.get("garment_adj") if isinstance(vars_pool.get("garment_adj"), dict) else {}
    adj_pool = list(raw_adj.get("booru" if is_booru else "prose") or raw_adj.get("prose") or raw_adj.get("booru") or [])
    wardrobe_pool = [w for w in (vars_pool.get("wardrobe") or []) if isinstance(w, dict)]
    if outerwear_mode == "off":
        wardrobe_pool = [w for w in wardrobe_pool if not _item_is_outerwear(w)]
    state_pool = [s for s in (vars_pool.get("garment_state") or []) if isinstance(s, dict)]
    expr_pool = [e for e in (vars_pool.get("facial_expressions") or []) if isinstance(e, dict)]
    gaze_pool = [g for g in (vars_pool.get("gaze_orientation") or []) if isinstance(g, dict)]
    props_cfg = vars_pool.get("props") if isinstance(vars_pool.get("props"), dict) else {}
    prop_chance = float(props_cfg.get("chance", 0.25) or 0.25)
    prop_items = [p for p in (props_cfg.get("items") or []) if isinstance(p, dict)]

    light_pool = [l for l in (vars_pool.get("lighting") or []) if isinstance(l, dict)]
    mood_pool = [m for m in (vars_pool.get("mood") or []) if isinstance(m, dict)]
    fx_pool = [f for f in (vars_pool.get("fx") or []) if isinstance(f, dict)]
    chosen_light = rng.choice(light_pool) if light_pool else None
    chosen_mood = rng.choice(mood_pool) if mood_pool else None
    chosen_fx = rng.choice(fx_pool) if fx_pool else None
    light_txt = _extract_dialect_field(chosen_light, is_booru)
    mood_txt = _extract_dialect_field(chosen_mood, is_booru)
    fx_txt = _extract_dialect_field(chosen_fx, is_booru)

    scene_tmpl = str(chosen_env.get("scene_booru" if is_booru else "scene_prose") or "")
    has_mood_slot = ("{mood}" in scene_tmpl) or ("{mood_booru}" in scene_tmpl)
    has_fx_slot = ("{fx}" in scene_tmpl) or ("{fx_booru}" in scene_tmpl)
    scene_rendered = (
        scene_tmpl
        .replace("{lighting}", light_txt)
        .replace("{lighting_booru}", light_txt)
        .replace("{mood}", mood_txt)
        .replace("{mood_booru}", mood_txt)
        .replace("{fx}", fx_txt)
        .replace("{fx_booru}", fx_txt)
    )
    env_txt = _clean_rendered_text(scene_rendered, is_booru)
    rolled_env_text = env_txt

    if len((selected_scenario or {}).get("roles") or []) != cast_n:
        selected_scenario = _pick_v2_scenario(chosen_env, cast_n, rng)
        outerwear_mode, outerwear_chance, ignore_weather = _resolve_outerwear_policy(chosen_env, selected_scenario)
        ambient_active, ambient_mode, ambient_text = _resolve_ambient_cast(chosen_env, selected_scenario, is_booru)
        if outerwear_mode == "off":
            wardrobe_pool = [w for w in wardrobe_pool if not _item_is_outerwear(w)]

    roles = [r for r in ((selected_scenario or {}).get("roles") or []) if isinstance(r, dict)]
    framing_tier = _detect_framing_tier(rolled_shot_framing_label, selected_scenario, rolled_framing_is_tight)
    used_prop_ids = set()
    selected_items_by_box = {}
    garment_state_by_box = {}
    macro_intent_by_box = {}

    eff_giving_box_id = 0
    if norm_pairing == "futa":
        eff_giving_box_id = _resolve_giving_active_box_id(
            boxes,
            pose_tokens_by_box,
            box_tokens,
            selected_scenario=selected_scenario,
            dialect=effective_dialect,
        )

    for b_idx in target_boxes:
        if b_idx == 0 and len(boxes) > 0:
            continue
        box_obj = next((bx for bx in boxes if int(bx.get("id", 0)) == b_idx), None)
        slot_num = 1 if b_idx == 0 else (active_regions.index(b_idx) + 1)
        role_idx = slot_num - 1
        role = roles[role_idx] if role_idx < len(roles) else (roles[-1] if roles else {})

        if box_obj is not None and not bool(box_obj.get("is_manual_geometry", False)):
            _apply_v2_role_geometry(
                box_obj, role, is_booru_mode=is_booru, rolled_framing_is_tight=rolled_framing_is_tight
            )

        actor_gender = box_gender_assignments.get(b_idx)
        if not actor_gender:
            if norm_pairing == "BL":
                actor_gender = "male"
            elif norm_pairing in ("yuri", "futa"):
                actor_gender = "female"
            elif norm_pairing == "hetero":
                actor_gender = "female" if (slot_num % 2 == 1) else "male"
            else:
                actor_gender = "female"
            box_gender_assignments[b_idx] = actor_gender

        is_futa_actor = (norm_pairing == "futa" and b_idx == eff_giving_box_id)
        wardrobe_locked = any("wardrobe" in s for s in explicit_locked_sections.get(b_idx, ()))
        if wardrobe_locked:
            outfit_txt, chosen_items, is_bare = "", [], False
        else:
            outfit_txt, chosen_items, is_bare = _select_v2_actor_outfit(
                wardrobe_pool, adj_pool,
                actor_gender=actor_gender, env_weather=env_weather,
                outerwear_mode=outerwear_mode, outerwear_chance=outerwear_chance,
                ignore_weather=ignore_weather, framing_tier=framing_tier,
                is_booru=is_booru, cast_n=cast_n, rng=rng,
            )
        selected_items_by_box[b_idx] = chosen_items

        # Fix 2: strictly gate garment_state off bare_minimal / bare / nude items
        state_entry = None
        state_txt = ""
        if not is_bare and state_pool and not wardrobe_locked and chosen_items:
            state_entry = rng.choice(state_pool)
            state_txt = _extract_dialect_field(state_entry, is_booru)
        garment_state_by_box[b_idx] = state_entry.get("id") if isinstance(state_entry, dict) else None

        is_exposed = bool(
            is_bare or (isinstance(state_entry, dict) and str(state_entry.get("id") or "").lower() in _EXPOSED_STATE_IDS)
        )
        expr_txt = _extract_dialect_field(rng.choice(expr_pool), is_booru) if expr_pool else ""
        drop_gaze = is_booru and cast_n >= 3
        gaze_txt = "" if drop_gaze else (_extract_dialect_field(rng.choice(gaze_pool), is_booru) if gaze_pool else "")

        eff_prop_chance = prop_chance * (0.5 if (is_booru and cast_n == 3) else (0.0 if (is_booru and cast_n >= 4) else 1.0))
        prop_txt = ""
        if prop_items and rng.random() < eff_prop_chance:
            avail_props = [p for p in prop_items if str(p.get("id") or "") not in used_prop_ids] or prop_items
            chosen_prop = rng.choice(avail_props)
            if chosen_prop.get("id"):
                used_prop_ids.add(str(chosen_prop["id"]))
            prop_txt = _extract_dialect_field(chosen_prop, is_booru)

        anatomy_txt = _resolve_v2_anatomy_token(
            actor_gender=actor_gender,
            is_nsfw=is_nsfw_active,
            is_exposed=is_exposed,
            is_booru=is_booru,
            is_futa_actor=is_futa_actor,
        )

        pose_locked = any("pose" in s for s in explicit_locked_sections.get(b_idx, ()))
        if not pose_locked:
            if expr_txt:
                macro_intent_by_box.setdefault(b_idx, []).append(expr_txt)
            if gaze_txt:
                macro_intent_by_box.setdefault(b_idx, []).append(gaze_txt)
            role_tmpl = str(role.get("booru" if is_booru else "prose") or "")
            has_outfit_slot = (f"{{outfit_{slot_num}}}" in role_tmpl) or (f"{{outfit_{slot_num}_booru}}" in role_tmpl)
            has_prop_slot = (f"{{prop_{slot_num}}}" in role_tmpl) or (f"{{prop_{slot_num}_booru}}" in role_tmpl)
            rendered_role = (
                role_tmpl
                .replace(f"{{outfit_{slot_num}}}", outfit_txt)
                .replace(f"{{outfit_{slot_num}_booru}}", outfit_txt)
                .replace(f"{{state_{slot_num}}}", state_txt)
                .replace(f"{{state_{slot_num}_booru}}", state_txt)
                .replace(f"{{expression_{slot_num}}}", expr_txt)
                .replace(f"{{expression_{slot_num}_booru}}", expr_txt)
                .replace(f"{{gaze_{slot_num}}}", gaze_txt)
                .replace(f"{{gaze_{slot_num}_booru}}", gaze_txt)
                .replace(f"{{prop_{slot_num}}}", prop_txt)
                .replace(f"{{prop_{slot_num}_booru}}", prop_txt)
                .replace(f"{{anatomy_{slot_num}}}", anatomy_txt)
                .replace(f"{{anatomy_{slot_num}_booru}}", anatomy_txt)
            )
            rendered_role = _clean_rendered_text(rendered_role, is_booru)
            if is_booru and rendered_role:
                rendered_role = _strip_booru_1person(rendered_role)
            if rendered_role:
                (box_tokens[0] if b_idx == 0 else pose_tokens_by_box[b_idx]).append(rendered_role)
            if outfit_txt and not has_outfit_slot:
                (box_tokens[0] if b_idx == 0 else wardrobe_tokens_by_box[b_idx]).append(outfit_txt)
            if prop_txt and not has_prop_slot:
                (box_tokens[0] if b_idx == 0 else prop_tokens_by_box[b_idx]).append(prop_txt)

    if env_txt:
        box_tokens[0].append(env_txt)
    if light_txt and light_txt.lower() not in env_txt.lower():
        box_tokens[0].append(light_txt)
    if fx_txt and (not has_fx_slot) and fx_txt.lower() not in env_txt.lower():
        append_unique_prompt_token(box_tokens[0], fx_txt)
    if mood_txt and (not has_mood_slot) and mood_txt.lower() not in env_txt.lower():
        append_unique_prompt_token(box_tokens[0], mood_txt)
    if ambient_active and ambient_text:
        append_unique_prompt_token(box_tokens[0], ambient_text)

    return {
        "rolled_theme_id": rolled_theme_id,
        "rolled_theme_label": rolled_theme_label,
        "rolled_env_id": rolled_env_id,
        "rolled_env_text": rolled_env_text,
        "rolled_env_sublocation": rolled_env_sublocation,
        "rolled_light_text": light_txt,
        "rolled_fx_text": fx_txt,
        "rolled_mood_text": mood_txt,
        "giving_box_id": eff_giving_box_id,
        "selected_scenario": selected_scenario,
        "active_env_tags": active_env_tags,
        "rolled_linked_props": {},
        "ambient_cast_active": bool(ambient_active),
        "ambient_cast_mode": ambient_mode,
        "ambient_cast_text": ambient_text,
        "outerwear_mode": outerwear_mode,
        "chaos_active": bool(chaos_active),
        "chaos_donor_themes": chaos_donors,
        "selected_items_by_box": selected_items_by_box,
        "garment_state_by_box": garment_state_by_box,
        "macro_intent_by_box": macro_intent_by_box,
    }









