# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/theme_roller.py
# Status: Procedural Theme Rolling, Sequential-Walk Setup, Global Canvas Deck Rolling, Env/Lighting/Scenario/Wardrobe/Prop Rolling & Interactive Duo Aspect Guard for SSG Lip Service.
# ==========================================================================

import copy
import re

from ssg_prompt_core import (
    extract_card_token,
    get_benchmark_packs,
    migrate_box_to_anchor_xy,
)
from .dialect_formatters import (
    _strip_ratio_tags,
)
from .filter_engines import (
    LENS_FALLBACK_CARDS,
    _FULLBODY_MULTI_BLOCKED_FRAMING_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_RE,
    _card_search_blob,
    _is_extreme_perspective_card,
    _is_incompatible_tight_vantage,
    _is_indoor_blocked_scenic_card,
    _is_interactive_duo_scene,
    _is_tight_framing_card,
    _is_ultrawide_aspect,
    _resolve_pairing_genders,
)
from .geometry_helpers import (
    DEFAULT_LAYOUT_PRESETS,
    DEPTH_TO_ZINDEX,
    _INTERACTIVE_DUO_FALLBACK_RATIOS,
    _compute_max_safe_cast_count,
    _get_default_depth_planes_for_count,
    _has_fullbody_multi_cast_boxes,
    _is_landscape_aspect,
    _parse_aspect_ratio_float,
    _pick_landscape_aspect_from_spec,
    _resolve_perspective_depth_cue,
)
from .phase2b_filters import (
    filter_pool_by_env_gate,
    pick_weighted_camera_card,
)


_FOCAL_LENGTH_RE = re.compile(r"\b\d{1,3}\s*mm\b", re.IGNORECASE)

SCENARIO_KEYS = {1: "solo", 2: "duo", 3: "trio", 4: "quad", 5: "penta", 6: "hexa"}

# Fallback cards if JSON fails to read (pure aspect ratios only — zero framing tokens)
FALLBACK_FRAMING_CARDS = [
    {"card_id": "aspect_1_1", "label": "1:1 (Square)", "aspect_ratio": "1:1", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_4_5", "label": "4:5 (Portrait)", "aspect_ratio": "4:5", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_3_4", "label": "3:4 (Editorial)", "aspect_ratio": "3:4", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_2_3", "label": "2:3 (Classic Vertical)", "aspect_ratio": "2:3", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_9_16", "label": "9:16 (Tall Vertical)", "aspect_ratio": "9:16", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_4_3", "label": "4:3 (Academy)", "aspect_ratio": "4:3", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_3_2", "label": "3:2 (Classic Horizontal)", "aspect_ratio": "3:2", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_16_9", "label": "16:9 (Widescreen)", "aspect_ratio": "16:9", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_1_85_1", "label": "1.85:1 (Theatrical Flat)", "aspect_ratio": "1.85:1", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_2_39_1", "label": "2.39:1 (Anamorphic Scope)", "aspect_ratio": "2.39:1", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
    {"card_id": "aspect_21_9", "label": "21:9 (Panoramic)", "aspect_ratio": "21:9", "tokens": {"prose": "", "natural": "", "danbooru": ""}},
]

FALLBACK_SHOT_FRAMING_CARDS = [
    {"card_id": "shot_closeup_portrait", "label": "Close-Up / Portrait", "tokens": {"prose": "close-up portrait, head and shoulders framing", "natural": "a close-up portrait framing the head and shoulders", "danbooru": "close-up, portrait"}},
    {"card_id": "shot_bust_chest_up", "label": "Bust / Chest-Up", "tokens": {"prose": "bust portrait, chest-up framing", "natural": "a bust shot framing the subject from the chest up", "danbooru": "bust, chest-up"}},
    {"card_id": "shot_waist_up_medium", "label": "Waist-Up / Medium", "tokens": {"prose": "medium shot, waist-up framing", "natural": "a medium shot framing the subject from the waist up", "danbooru": "upper body, medium shot"}},
    {"card_id": "shot_cowboy_thighs_up", "label": "Cowboy / Thighs-Up", "tokens": {"prose": "cowboy shot, thighs-up framing", "natural": "a cowboy shot framing the subject from the mid-thighs up", "danbooru": "cowboy shot"}},
    {"card_id": "shot_full_body", "label": "Full Body", "tokens": {"prose": "full body shot, head-to-toe framing", "natural": "a full body shot capturing the subject from head to toe", "danbooru": "full body"}},
    {"card_id": "shot_wide_establishing", "label": "Wide / Establishing", "tokens": {"prose": "wide establishing shot, broad environmental framing", "natural": "a wide establishing shot capturing the subject within the surrounding environment", "danbooru": "wide shot, establishing shot"}},
    {"card_id": "shot_epic_distant_vista", "label": "Epic / Distant Vista", "tokens": {"prose": "epic wide-angle scenic vista, sweeping expansive landscape, distant small figures in vast environment", "natural": "an epic wide-angle scenic vista with a sweeping expansive environment and small distant figures in the landscape", "danbooru": "epic wide shot, expansive scenery, vast landscape, distant figures, small people in background"}},
]

FALLBACK_VANTAGE_CARDS = [
    {"card_id": "vantage_eye_level", "label": "Eye-Level", "tokens": {"prose": "straight-on eye-level view, direct level perspective", "natural": "captured at neutral eye-level from a direct perspective", "danbooru": "eye-level, straight-on"}},
    {"card_id": "vantage_top_down", "label": "Top-Down / Overhead", "tokens": {"prose": "top-down overhead view, overhead top-down perspective, high down-angle", "natural": "shot directly from above in an overhead top-down perspective", "danbooru": "from above, overhead shot, high angle"}},
    {"card_id": "vantage_low_angle", "label": "Low-Angle / Upward", "tokens": {"prose": "low-angle upward shot, ground-level upward view, dramatic looking up perspective", "natural": "shot from a low ground-level upward angle looking up", "danbooru": "from below, low angle, looking up"}},
    {"card_id": "vantage_high_angle", "label": "High-Angle", "tokens": {"prose": "high-angle perspective, elevated vantage point looking down", "natural": "captured from an elevated high angle looking downward", "danbooru": "high angle, looking down"}},
    {"card_id": "vantage_dutch_angle", "label": "Dutch Angle / Tilted", "tokens": {"prose": "dutch angle tilt, canted framing, dynamic slanted frame", "natural": "shot from a dynamic tilted Dutch angle emphasizing visual tension", "danbooru": "dutch angle, tilted frame"}},
    {"card_id": "vantage_wide_head_on", "label": "Wide-Angle / Head-On", "tokens": {"prose": "wide-angle perspective, expansive framing, straight-on eye-level view, deep environmental context", "natural": "captured with a wide-angle perspective from a straight-on eye-level view with expansive environmental depth", "danbooru": "wide-angle, eye-level, expansive background"}},
    {"card_id": "vantage_wide_above", "label": "Wide-Angle / From Above", "tokens": {"prose": "wide-angle high-angle perspective, looking down from above, expansive downward view", "natural": "shot from above with a wide-angle perspective looking downward across an expansive scene", "danbooru": "wide-angle, from above, high angle"}},
    {"card_id": "vantage_wide_below", "label": "Wide-Angle / From Below", "tokens": {"prose": "wide-angle low-angle perspective, ground-level upward view, dramatic vertical perspective", "natural": "shot from a low ground-level upward angle with a wide-angle perspective looking upward", "danbooru": "wide-angle, from below, low angle"}},
]


def _is_nsfw_theme(theme) -> bool:
    return bool(
        theme.get("_is_nsfw", False)
        or str(theme.get("rating", "")).upper() in ("NSFW", "EXPLICIT", "18+")
    )


def _select_eligible_themes(theme_catalog, content_rating, chip_state) -> list:
    active_theme_ids = set(t.lower().strip() for t in chip_state.get("active_themes", []))
    rating_norm = str(content_rating or "SFW Only").strip().lower()
    if rating_norm == "sfw only":
        eligible_themes = [t for t in theme_catalog.values() if not _is_nsfw_theme(t)]
    elif rating_norm in ("nsfw", "nsfw only"):
        nsfw_themes = [t for t in theme_catalog.values() if _is_nsfw_theme(t)]
        eligible_themes = nsfw_themes or list(theme_catalog.values())
    else:
        eligible_themes = list(theme_catalog.values())
    if chip_state.get("theme_selection_mode") == "CUSTOM" and active_theme_ids:
        scoped = [t for t in eligible_themes if t.get("theme_id", "").lower() in active_theme_ids]
        if not scoped:
            benchmark_packs = get_benchmark_packs()
            scoped = [
                b for b in benchmark_packs
                if str(b.get("theme_id") or "").strip().lower() in active_theme_ids
            ]
        eligible_themes = scoped or eligible_themes
    ctx_env_tags = (
        chip_state.get("env_tags")
        or chip_state.get("active_env_tags")
        or chip_state.get("context_tags")
    )
    if ctx_env_tags and eligible_themes:
        eligible_themes = filter_pool_by_env_gate(
            eligible_themes,
            ctx_env_tags,
            is_harmony_mode=True,
            fallback_to_unfiltered=True,
        )
    return eligible_themes


def _resolve_armed_pool_cards(
    sec_id,
    full_cards,
    default_cards,
    locked_sections,
    armed_candidate_pools,
    customized_armed_pools,
) -> list:
    if sec_id in locked_sections:
        return []
    raw_pool = armed_candidate_pools.get(sec_id)
    if isinstance(raw_pool, list):
        pool_ids = set(str(x) for x in raw_pool if x)
        if not pool_ids and sec_id in customized_armed_pools:
            return []
        if pool_ids:
            return [c for c in full_cards if c.get("card_id") in pool_ids]
    if sec_id in customized_armed_pools:
        return []
    return list(default_cards)


def _card_ratio_val(card) -> str:
    r_val = str(card.get("aspect_ratio") or "").strip()
    if not r_val and card.get("label"):
        m = re.search(r"\((.*?)\)", str(card["label"]))
        if m:
            r_val = m.group(1).strip()
    return r_val


def _extract_global_canvas_deck_cards(decks) -> dict:
    # Target the singular deck_global_canvas deck directly
    canvas_deck = next((d for d in decks if (d.get("deck_id") or "").lower() == "deck_global_canvas"), None)

    all_framing_cards = []
    framing_cards = []
    all_shot_framing_cards = []
    shot_framing_cards = []
    vantage_cards = []
    all_lens_cards = []
    lens_cards = []

    if canvas_deck:
        for sec in canvas_deck.get("sections", []):
            s_id = (sec.get("section_id") or "").lower()
            cards = sec.get("cards", [])
            if s_id == "framing_ratios":
                all_framing_cards = list(cards)
                framing_cards = list(cards)
            elif s_id == "shot_framing":
                all_shot_framing_cards = list(cards)
                shot_framing_cards = [c for c in cards if c.get("card_id") != "shot_auto"]
            elif s_id == "vantage_composition":
                vantage_cards = list(cards)
            elif s_id == "lens_aperture":
                all_lens_cards = list(cards)
                lens_cards = [c for c in cards if c.get("card_id") != "lens_none"]

    if not framing_cards:
        framing_cards = copy.deepcopy(FALLBACK_FRAMING_CARDS)
    if not shot_framing_cards:
        shot_framing_cards = copy.deepcopy(FALLBACK_SHOT_FRAMING_CARDS)
    if not all_shot_framing_cards:
        all_shot_framing_cards = list(shot_framing_cards)
    if not vantage_cards:
        vantage_cards = copy.deepcopy(FALLBACK_VANTAGE_CARDS)
    if not all_framing_cards:
        all_framing_cards = list(framing_cards)
    if not lens_cards:
        lens_cards = copy.deepcopy(LENS_FALLBACK_CARDS)
    if not all_lens_cards:
        all_lens_cards = list(lens_cards)

    return {
        "all_framing_cards": all_framing_cards,
        "framing_cards": framing_cards,
        "all_shot_framing_cards": all_shot_framing_cards,
        "shot_framing_cards": shot_framing_cards,
        "vantage_cards": vantage_cards,
        "all_lens_cards": all_lens_cards,
        "lens_cards": lens_cards,
    }


def _filter_and_roll_framing(
    canvas_cards,
    *,
    locked_sections,
    active_global_pillars,
    explicit_locked_sections,
    armed_candidate_pools,
    customized_armed_pools,
    unlock_all_ratios,
    rolled_env_sublocation,
    pre_char_lora_count,
    copycat_bus_active,
    resolved_cast_n,
    boxes,
    box_tokens,
    raw_user_positive,
    global_stage_prompt,
    locked_framing_card,
    rolled_framing_label,
    aspect_intent,
    chip_state,
    card_index,
    rng,
    active_env_tags=None,
    rolled_theme=None,
    pre_rolled_env=None,
    is_harmony_mode=True,
) -> dict:
    # Dynamic per-seed roll across batch executions respecting active candidate pools:
    framing_section_locked = (
        "framing_ratios" in locked_sections
        or "framing_ratios" in active_global_pillars
        or "framing_ratios" in explicit_locked_sections[0]
    )
    framing_pool = [] if framing_section_locked else _resolve_armed_pool_cards(
        "framing_ratios",
        canvas_cards["all_framing_cards"],
        canvas_cards["all_framing_cards"] if unlock_all_ratios else canvas_cards["framing_cards"],
        locked_sections,
        armed_candidate_pools,
        customized_armed_pools,
    )
    if framing_pool and active_env_tags is not None:
        framing_pool = filter_pool_by_env_gate(
            framing_pool,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_to_unfiltered=True,
        )
    # Indoor Scenic Vista Block: exclude outdoor landscape/vista cards on indoor rooms
    if not unlock_all_ratios and rolled_env_sublocation == "indoor" and framing_pool:
        indoor_safe_framing = [c for c in framing_pool if not _is_indoor_blocked_scenic_card(c)]
        if indoor_safe_framing:
            framing_pool = indoor_safe_framing
    # Multi-LoRA Perspective Guard: suppress epic_wide_scenic when 2+ character LoRAs active & Copycat inactive
    if not unlock_all_ratios and pre_char_lora_count >= 2 and not copycat_bus_active and framing_pool:
        lora_safe_framing = [c for c in framing_pool if not _is_extreme_perspective_card(c)]
        if lora_safe_framing:
            framing_pool = lora_safe_framing
    # Multi-Character Framing Collision Filter: prevent macro/tight-crop cards from colliding with multi-box full-body scenes
    if not unlock_all_ratios and resolved_cast_n >= 2 and framing_pool:
        tight_crop_ids = {"extreme_closeup", "tight_portrait", "glamour_editorial"}
        tight_keywords = ("macro", "extreme close-up", "bust")
        if resolved_cast_n >= 3:
            tight_keywords = tight_keywords + ("waist-up",)
        multi_safe_framing = [
            c for c in framing_pool
            if str(c.get("card_id") or "").strip().lower() not in tight_crop_ids
            and not any(kw in _card_search_blob(c) for kw in tight_keywords)
        ]
        if multi_safe_framing:
            framing_pool = multi_safe_framing
    # 2+ Cast Full-Body Framing Guard: filter waist-up/medium framing cards (medium_academy, cinematic_wide)
    # when len(boxes) >= 2 with full-body footprints (height >= 0.70) to preserve head-to-toe scale.
    if not unlock_all_ratios and _has_fullbody_multi_cast_boxes(boxes) and framing_pool:
        fullbody_safe_framing = [
            c for c in framing_pool
            if str(c.get("card_id") or "").strip().lower() not in _FULLBODY_MULTI_BLOCKED_FRAMING_IDS
            and "waist-up" not in _card_search_blob(c)
            and "waist_up" not in _card_search_blob(c)
        ]
        if fullbody_safe_framing:
            framing_pool = fullbody_safe_framing
    # Pre-roll interactive duo ultrawide exclusion (covers known user/box prompts before theme roll)
    if not unlock_all_ratios and (len(boxes) == 2 or resolved_cast_n == 2) and framing_pool and _is_interactive_duo_scene(
        boxes,
        resolved_cast_n=resolved_cast_n,
        box_tokens=box_tokens,
        raw_user_prompt=raw_user_positive,
        global_stage_prompt=global_stage_prompt,
    ):
        non_uw_framing = [c for c in framing_pool if not _is_ultrawide_aspect(card=c)]
        if non_uw_framing:
            framing_pool = non_uw_framing
    # Backend Aspect-Ratio Guardrail: whenever cast_count >= 3, strictly enforce landscape/ultrawide (width > height)
    if not unlock_all_ratios and resolved_cast_n >= 3 and framing_pool:
        landscape_cards = [c for c in framing_pool if _is_landscape_aspect(_card_ratio_val(c))]
        wide_preferred = [
            c for c in landscape_cards
            if (_parse_aspect_ratio_float(_card_ratio_val(c)) or 0.0) >= 1.45
        ]
        if wide_preferred:
            framing_pool = wide_preferred
        elif landscape_cards:
            framing_pool = landscape_cards

    rolled_framing_card = locked_framing_card
    if framing_pool and "framing_ratios" not in active_global_pillars:
        cf = pick_weighted_camera_card(
            framing_pool,
            rng,
            env_card=pre_rolled_env,
            theme_card=rolled_theme,
            section_id="framing_ratios",
            is_harmony_mode=is_harmony_mode,
        )
        rolled_framing_card = cf
        active_global_pillars["framing_ratios"] = str(cf.get("card_id") or "")
        rolled_framing_label = str(cf.get("label") or "")
        ratio_val = cf.get("aspect_ratio")
        if not ratio_val and cf.get("label"):
            match = re.search(r"\((.*?)\)", str(cf["label"]))
            if match:
                ratio_val = match.group(1)
        if ratio_val:
            aspect_intent = ratio_val
    elif rolled_framing_card is None:
        for s_item in chip_state.get("selections", []):
            if not isinstance(s_item, dict) or int(s_item.get("target_box", 0)) != 0:
                continue
            s_cid = str(s_item.get("card_id", ""))
            c_entry = card_index.get(s_cid)
            if c_entry and str(c_entry.get("section_id", "") or c_entry.get("_parent_section", "")).lower() == "framing_ratios":
                rolled_framing_card = c_entry
                break

    return {
        "framing_pool": framing_pool,
        "rolled_framing_card": rolled_framing_card,
        "rolled_framing_label": rolled_framing_label,
        "aspect_intent": aspect_intent,
    }


def _filter_and_roll_shot_framing(
    canvas_cards,
    *,
    locked_sections,
    active_global_pillars,
    explicit_locked_sections,
    armed_candidate_pools,
    customized_armed_pools,
    unlock_all_ratios,
    rolled_env_sublocation,
    pre_char_lora_count,
    copycat_bus_active,
    resolved_cast_n,
    boxes,
    box_tokens,
    effective_dialect,
    locked_shot_framing_card,
    rolled_shot_framing_label,
    rng,
    active_env_tags=None,
    rolled_theme=None,
    pre_rolled_env=None,
    is_harmony_mode=True,
) -> dict:
    # Independent Shot Framing / Crop rolling (no locked aspect ratio)
    shot_framing_locked = (
        "shot_framing" in locked_sections
        or "shot_framing" in active_global_pillars
        or "shot_framing" in explicit_locked_sections[0]
    )
    shot_framing_pool = [] if shot_framing_locked else _resolve_armed_pool_cards(
        "shot_framing",
        canvas_cards["all_shot_framing_cards"],
        canvas_cards["shot_framing_cards"],
        locked_sections,
        armed_candidate_pools,
        customized_armed_pools,
    )
    shot_framing_pool = [c for c in shot_framing_pool if str(c.get("card_id") or "") != "shot_auto"]
    if shot_framing_pool and active_env_tags is not None:
        shot_framing_pool = filter_pool_by_env_gate(
            shot_framing_pool,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_to_unfiltered=True,
        )
    if (
        not unlock_all_ratios
        and is_harmony_mode
        and isinstance(active_env_tags, dict)
        and active_env_tags.get("has_explicit")
        and active_env_tags.get("space") == "tight"
        and shot_framing_pool
    ):
        tight_space_safe = [c for c in shot_framing_pool if not _is_indoor_blocked_scenic_card(c)]
        if tight_space_safe:
            shot_framing_pool = tight_space_safe
    if not unlock_all_ratios and rolled_env_sublocation == "indoor" and shot_framing_pool:
        indoor_safe_shots = [c for c in shot_framing_pool if not _is_indoor_blocked_scenic_card(c)]
        if indoor_safe_shots:
            shot_framing_pool = indoor_safe_shots
    if not unlock_all_ratios and pre_char_lora_count >= 2 and not copycat_bus_active and shot_framing_pool:
        lora_safe_shots = [c for c in shot_framing_pool if not _is_extreme_perspective_card(c)]
        if lora_safe_shots:
            shot_framing_pool = lora_safe_shots
    if not unlock_all_ratios and resolved_cast_n >= 2 and shot_framing_pool:
        tight_crop_ids = {"shot_extreme_closeup", "shot_closeup_portrait", "shot_bust_chest_up"}
        tight_keywords = ("macro", "extreme close-up", "bust")
        if resolved_cast_n >= 3:
            tight_keywords = tight_keywords + ("waist-up",)
        multi_safe_shots = [
            c for c in shot_framing_pool
            if str(c.get("card_id") or "").strip().lower() not in tight_crop_ids
            and not any(kw in _card_search_blob(c) for kw in tight_keywords)
        ]
        if multi_safe_shots:
            shot_framing_pool = multi_safe_shots
    if not unlock_all_ratios and _has_fullbody_multi_cast_boxes(boxes) and shot_framing_pool:
        fullbody_safe_shots = [
            c for c in shot_framing_pool
            if str(c.get("card_id") or "").strip().lower() not in _FULLBODY_MULTI_BLOCKED_FRAMING_IDS
            and "waist-up" not in _card_search_blob(c)
            and "waist_up" not in _card_search_blob(c)
        ]
        if fullbody_safe_shots:
            shot_framing_pool = fullbody_safe_shots

    rolled_shot_framing_card = locked_shot_framing_card
    rolled_framing_token = ""
    if shot_framing_pool and "shot_framing" not in active_global_pillars:
        csf = pick_weighted_camera_card(
            shot_framing_pool,
            rng,
            env_card=pre_rolled_env,
            theme_card=rolled_theme,
            section_id="shot_framing",
            is_harmony_mode=is_harmony_mode,
        )
        rolled_shot_framing_card = csf
        active_global_pillars["shot_framing"] = str(csf.get("card_id") or "")
        rolled_shot_framing_label = str(csf.get("label") or "")
        ft = _strip_ratio_tags(extract_card_token(csf, dialect=effective_dialect))
        if ft:
            rolled_framing_token = ft
            box_tokens[0].insert(0, ft)

    return {
        "shot_framing_pool": shot_framing_pool,
        "rolled_shot_framing_card": rolled_shot_framing_card,
        "rolled_shot_framing_label": rolled_shot_framing_label,
        "rolled_framing_token": rolled_framing_token,
    }


def _filter_and_roll_vantage_and_lens(
    canvas_cards,
    *,
    locked_sections,
    active_global_pillars,
    explicit_locked_sections,
    armed_candidate_pools,
    customized_armed_pools,
    unlock_all_ratios,
    rolled_env_sublocation,
    regional_lora_map,
    copycat_bus_active,
    boxes,
    box_tokens,
    is_harmony_mode,
    rolled_framing_is_tight,
    active_vantage_has_focal_length,
    raw_user_positive,
    effective_dialect,
    lane,
    resolved_cast_n,
    locked_lens_label,
    rolled_vantage_label,
    rolled_lens_label,
    rng,
    active_env_tags=None,
    rolled_theme=None,
    pre_rolled_env=None,
) -> dict:
    vantage_has_focal_length = bool(
        active_vantage_has_focal_length
        or _FOCAL_LENGTH_RE.search(" ".join(str(x) for x in box_tokens[0] if x))
        or _FOCAL_LENGTH_RE.search(str(raw_user_positive or ""))
    )
    vantage_section_locked = (
        "vantage_composition" in locked_sections
        or "vantage_composition" in active_global_pillars
        or "vantage_composition" in explicit_locked_sections[0]
    )
    vantage_pool = [] if vantage_section_locked else _resolve_armed_pool_cards(
        "vantage_composition",
        canvas_cards["vantage_cards"],
        canvas_cards["vantage_cards"],
        locked_sections,
        armed_candidate_pools,
        customized_armed_pools,
    )
    if vantage_pool and active_env_tags is not None:
        vantage_pool = filter_pool_by_env_gate(
            vantage_pool,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_to_unfiltered=True,
        )
    if not unlock_all_ratios and rolled_env_sublocation == "indoor" and vantage_pool:
        indoor_safe_vantages = [c for c in vantage_pool if not _is_indoor_blocked_scenic_card(c)]
        if indoor_safe_vantages:
            vantage_pool = indoor_safe_vantages
    # Perspective / Vantage Guard: suppress extreme perspective cards ONLY when 2+ character
    # LoRAs are active AND SSG Copycat is NOT active on the bus lane. Solo runs and active
    # Copycat runs retain full perspective/vantage freedom.
    active_char_lora_count = len(regional_lora_map)
    suppress_extreme_perspective = bool(active_char_lora_count >= 2 and not copycat_bus_active)
    if suppress_extreme_perspective and vantage_pool:
        multi_safe_vantages = [
            c for c in vantage_pool
            if not _is_extreme_perspective_card(c)
        ]
        if multi_safe_vantages:
            vantage_pool = multi_safe_vantages
    # 2+ Cast Full-Body Angle Guard: filter steep downward angles (vantage_high_angle, etc.)
    # when len(boxes) >= 2 with full-body footprints (height >= 0.70) so characters keep head-to-toe scale.
    if not unlock_all_ratios and _has_fullbody_multi_cast_boxes(boxes) and vantage_pool:
        downward_safe_vantages = [
            c for c in vantage_pool
            if str(c.get("card_id") or "").strip().lower() not in _FULLBODY_MULTI_BLOCKED_VANTAGE_IDS
            and not _FULLBODY_MULTI_BLOCKED_VANTAGE_RE.search(_card_search_blob(c))
        ]
        if downward_safe_vantages:
            vantage_pool = downward_safe_vantages
    if is_harmony_mode and rolled_framing_is_tight and vantage_pool:
        compat_vantages = [c for c in vantage_pool if not _is_incompatible_tight_vantage(c)]
        if compat_vantages:
            vantage_pool = compat_vantages
    if vantage_pool and "vantage_composition" not in active_global_pillars:
        chosen_v = pick_weighted_camera_card(
            vantage_pool,
            rng,
            env_card=pre_rolled_env,
            theme_card=rolled_theme,
            section_id="vantage_composition",
            is_harmony_mode=is_harmony_mode,
        )
        active_global_pillars["vantage_composition"] = str(chosen_v.get("card_id") or "")
        rolled_vantage_label = str(chosen_v.get("label") or "")
        v_blob = _card_search_blob(chosen_v)
        vt = _strip_ratio_tags(extract_card_token(chosen_v, dialect=effective_dialect))
        if (
            _FOCAL_LENGTH_RE.search(v_blob)
            or (vt and _FOCAL_LENGTH_RE.search(vt))
        ):
            vantage_has_focal_length = True
        if vt:
            box_tokens[0].insert(1 if box_tokens[0] else 0, vt)

    lens_section_locked = (
        "lens_aperture" in locked_sections
        or "lenses" in locked_sections
        or "focal_length" in locked_sections
        or "lens_aperture" in active_global_pillars
        or "lens_aperture" in explicit_locked_sections[0]
    )
    lens_pool = [] if lens_section_locked else _resolve_armed_pool_cards(
        "lens_aperture",
        canvas_cards["all_lens_cards"],
        canvas_cards["lens_cards"],
        locked_sections,
        armed_candidate_pools,
        customized_armed_pools,
    )
    if lens_pool and active_env_tags is not None:
        lens_pool = filter_pool_by_env_gate(
            lens_pool,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_to_unfiltered=True,
        )
    if lane == 99 and (resolved_cast_n >= 2 or len(boxes) >= 2) and lens_pool:
        wide_only_lenses = [
            c for c in lens_pool
            if str(c.get("card_id") or "").strip().lower() in ("lens_24mm_f8", "lens_35mm_f4")
        ]
        if wide_only_lenses:
            lens_pool = wide_only_lenses
            try:
                from ssg_sweep_telemetry import record_sweep_guardrail
                record_sweep_guardrail(
                    lane,
                    "lip_service.lens_filter",
                    "lane99_wide_lens_only",
                    f"Multi-cast lane 99 restricted lens pool to wide lenses {[c.get('card_id') for c in wide_only_lenses]}.",
                    kind="guardrail",
                )
            except Exception:
                pass
    if lens_section_locked and locked_lens_label and not rolled_lens_label:
        rolled_lens_label = locked_lens_label
    elif lens_pool and not vantage_has_focal_length and "lens_aperture" not in active_global_pillars:
        chosen_l = pick_weighted_camera_card(
            lens_pool,
            rng,
            env_card=pre_rolled_env,
            theme_card=rolled_theme,
            section_id="lens_aperture",
            is_harmony_mode=is_harmony_mode,
        )
        active_global_pillars["lens_aperture"] = str(chosen_l.get("card_id") or "")
        if chosen_l.get("card_id") != "lens_none":
            rolled_lens_label = str(chosen_l.get("label") or "")
            lt = _strip_ratio_tags(extract_card_token(chosen_l, dialect=effective_dialect))
            if lt:
                box_tokens[0].insert(min(2, len(box_tokens[0])), lt)
        else:
            rolled_lens_label = "None"

    return {
        "rolled_vantage_label": rolled_vantage_label,
        "rolled_lens_label": rolled_lens_label,
    }


def _clamp_auto_cast_after_ratio(
    *,
    aspect_intent,
    model_spec,
    family_key,
    unlock_all_ratios,
    auto_cast_eligible,
    cast_size,
    has_global_char_lora_only,
    has_manual_global_dna,
    is_sequential_walk,
    sequential_cast_n,
    boxes,
    manifest,
    regional_state,
    regional_items,
    regional_items_raw,
    regional_lora_map,
    global_char_loras,
    global_lora_payload,
    global_dna_payload,
    global_actor_intent,
    box_gender_assignments,
    cast_pairing,
    saved_dna_chars,
    is_booru_mode,
    resolved_cast_n,
    rng,
) -> dict:
    # Evaluate max safe cast ceiling AFTER Section 4 rolls the final aspect ratio
    # (16:9, 21:9, etc.) so landscape framing isn't prematurely capped by the 1:1 default.
    safe_cast_info = _compute_max_safe_cast_count(
        aspect_intent,
        model_spec,
        max_allowed=max(4, len(boxes)),
        family_key=family_key,
    )
    auto_safe_ceiling = max(1, int(safe_cast_info.get("max_safe_cast", 1)))
    if (
        not unlock_all_ratios
        and auto_cast_eligible
        and cast_size == "AUTO"
        and not has_global_char_lora_only
        and not has_manual_global_dna
        and not (is_sequential_walk and sequential_cast_n)
        and len(boxes) > auto_safe_ceiling
    ):
        clamped_n = auto_safe_ceiling
        clamp_pool = regional_items if (cast_pairing == "Hetero") else regional_items_raw
        if len(clamp_pool) > clamped_n:
            regional_items = rng.sample(clamp_pool, clamped_n)
        else:
            regional_items = list(clamp_pool)
        if clamped_n == 1:
            boxes = []
            manifest["boxes"] = []
            manifest["count"] = 0
            regional_lora_map = {}
            global_lora_payload = regional_items[0] if regional_items else (global_char_loras[0] if global_char_loras else None)
            if not (regional_items or global_char_loras):
                solo_g = "female" if cast_pairing in ("Yuri", "Futa") else ("male" if cast_pairing == "BL" else ("female" if rng.choice([True, False]) else "male"))
                manifest["global_actor"] = "stunt_male" if solo_g == "male" else "stunt_female"
                manifest["is_auto_global_actor"] = True
            else:
                manifest["global_actor"] = "none"
                manifest["is_auto_global_actor"] = False
        else:
            boxes = boxes[:clamped_n]
            preset_coords = DEFAULT_LAYOUT_PRESETS.get(clamped_n, DEFAULT_LAYOUT_PRESETS[2])
            default_planes = _get_default_depth_planes_for_count(clamped_n)
            kept_ids = set()
            for idx_c, bx_c in enumerate(boxes):
                bid_c = idx_c + 1
                kept_ids.add(bid_c)
                plane_c = default_planes[idx_c] if idx_c < len(default_planes) else "FG"
                bx_c["id"] = bid_c
                bx_c["label"] = chr(64 + bid_c)
                bx_c["coords"] = list(preset_coords[idx_c])
                bx_c["anchor_xy"] = migrate_box_to_anchor_xy(preset_coords[idx_c])
                bx_c["depth"] = plane_c
                bx_c["plane"] = plane_c
                bx_c["z_index"] = DEPTH_TO_ZINDEX.get(plane_c, 1)
                bx_c["depth_cue"] = _resolve_perspective_depth_cue(plane_c, is_booru=is_booru_mode)
            regional_lora_map = {k: v for k, v in regional_lora_map.items() if int(k) in kept_ids}
            manifest["boxes"] = boxes
            manifest["count"] = len(boxes)
        resolved_cast_n = len(boxes)
        global_actor_intent = "none" if (len(boxes) > 0 or bool(global_char_loras)) else str(manifest.get("global_actor") or regional_state.get("global_actor") or "none").strip()
        box_gender_assignments = _resolve_pairing_genders(
            boxes,
            pairing_mode=cast_pairing,
            regional_lora_map=regional_lora_map,
            global_lora_payload=global_lora_payload,
            global_actor=global_actor_intent,
            saved_dna_chars=saved_dna_chars,
            rng=rng,
            global_dna_payload=global_dna_payload,
        )

    return {
        "safe_cast_info": safe_cast_info,
        "boxes": boxes,
        "regional_items": regional_items,
        "regional_lora_map": regional_lora_map,
        "global_lora_payload": global_lora_payload,
        "global_actor_intent": global_actor_intent,
        "box_gender_assignments": box_gender_assignments,
        "resolved_cast_n": resolved_cast_n,
    }


def roll_procedural_theme_and_canvas(
    *,
    theme_catalog,
    content_rating,
    chip_state,
    current_payload,
    decks,
    card_index,
    seed,
    rng,
    lane,
    family_key,
    model_spec,
    effective_dialect,
    is_booru_mode,
    is_harmony_mode,
    copycat_bus_active,
    cast_size,
    cast_pairing,
    auto_cast_eligible,
    has_global_char_lora_only,
    has_manual_global_dna,
    boxes,
    manifest,
    regional_state,
    regional_items_raw,
    regional_items,
    regional_lora_map,
    global_char_loras,
    global_lora_payload,
    global_dna_payload,
    global_actor_intent,
    box_gender_assignments,
    saved_dna_chars,
    locked_sections,
    active_global_pillars,
    explicit_locked_sections,
    armed_candidate_pools,
    customized_armed_pools,
    locked_framing_card,
    locked_shot_framing_card,
    locked_vantage_label,
    locked_lens_label,
    active_vantage_has_focal_length,
    box_tokens,
    raw_user_positive,
    global_stage_prompt,
    aspect_intent,
    resolved_cast_n,
) -> dict:
    # Pre-resolve active theme so calibration hooks (unlock_all_ratios, sequential_walk)
    # govern framing ratios, cast alignment, and scenario selection.
    eligible_themes = _select_eligible_themes(theme_catalog, content_rating, chip_state)
    rolled_theme = rng.choice(eligible_themes) if len(eligible_themes) > 0 else None

    if isinstance(rolled_theme, dict):
        _raw_sv = rolled_theme.get("schema_version", 1)
        _is_v2 = False
        if not isinstance(_raw_sv, bool):
            try:
                _is_v2 = int(_raw_sv) == 2
            except (TypeError, ValueError):
                _is_v2 = False
        if _is_v2:
            try:
                from .theme_roller_v2 import roll_procedural_theme_and_canvas_v2
                return roll_procedural_theme_and_canvas_v2(
                    rolled_theme=rolled_theme,
                    theme_catalog=theme_catalog,
                    content_rating=content_rating,
                    chip_state=chip_state,
                    current_payload=current_payload,
                    decks=decks,
                    card_index=card_index,
                    seed=seed,
                    rng=rng,
                    lane=lane,
                    family_key=family_key,
                    model_spec=model_spec,
                    effective_dialect=effective_dialect,
                    is_booru_mode=is_booru_mode,
                    is_harmony_mode=is_harmony_mode,
                    copycat_bus_active=copycat_bus_active,
                    cast_size=cast_size,
                    cast_pairing=cast_pairing,
                    auto_cast_eligible=auto_cast_eligible,
                    has_global_char_lora_only=has_global_char_lora_only,
                    has_manual_global_dna=has_manual_global_dna,
                    boxes=boxes,
                    manifest=manifest,
                    regional_state=regional_state,
                    regional_items_raw=regional_items_raw,
                    regional_items=regional_items,
                    regional_lora_map=regional_lora_map,
                    global_char_loras=global_char_loras,
                    global_lora_payload=global_lora_payload,
                    global_dna_payload=global_dna_payload,
                    global_actor_intent=global_actor_intent,
                    box_gender_assignments=box_gender_assignments,
                    saved_dna_chars=saved_dna_chars,
                    locked_sections=locked_sections,
                    active_global_pillars=active_global_pillars,
                    explicit_locked_sections=explicit_locked_sections,
                    armed_candidate_pools=armed_candidate_pools,
                    customized_armed_pools=customized_armed_pools,
                    locked_framing_card=locked_framing_card,
                    locked_shot_framing_card=locked_shot_framing_card,
                    locked_vantage_label=locked_vantage_label,
                    locked_lens_label=locked_lens_label,
                    active_vantage_has_focal_length=active_vantage_has_focal_length,
                    box_tokens=box_tokens,
                    raw_user_positive=raw_user_positive,
                    global_stage_prompt=global_stage_prompt,
                    aspect_intent=aspect_intent,
                    resolved_cast_n=resolved_cast_n,
                )
            except Exception as _v2_err:
                print(f"[SSG Lip Service Warning] V2 theme canvas roller failed; skipping theme roll: {_v2_err}")
                rolled_theme = None
        else:
            rolled_theme = None

    unlock_all_ratios = False
    is_sequential_walk = False
    sequential_walk_index = None
    sequential_selected_scenario = None
    sequential_cast_n = None
    pre_rolled_env = None
    rolled_env_id = ""
    rolled_env_text = ""
    rolled_env_sublocation = ""
    active_env_tags = None

    canvas_cards = _extract_global_canvas_deck_cards(decks)

    resolved_cast_n = len(boxes) if (is_sequential_walk and sequential_cast_n) else len(boxes)
    if cast_size.isdigit() and not (is_sequential_walk and sequential_cast_n and auto_cast_eligible):
        resolved_cast_n = max(resolved_cast_n, int(cast_size))
    pre_char_lora_count = len(regional_lora_map)

    rolled_framing_label = str(locked_framing_card.get("label") or "") if isinstance(locked_framing_card, dict) else ""
    rolled_shot_framing_label = str(locked_shot_framing_card.get("label") or "") if isinstance(locked_shot_framing_card, dict) else ""
    rolled_vantage_label = locked_vantage_label
    rolled_lens_label = locked_lens_label

    framing_state = _filter_and_roll_framing(
        canvas_cards,
        locked_sections=locked_sections,
        active_global_pillars=active_global_pillars,
        explicit_locked_sections=explicit_locked_sections,
        armed_candidate_pools=armed_candidate_pools,
        customized_armed_pools=customized_armed_pools,
        unlock_all_ratios=unlock_all_ratios,
        rolled_env_sublocation=rolled_env_sublocation,
        pre_char_lora_count=pre_char_lora_count,
        copycat_bus_active=copycat_bus_active,
        resolved_cast_n=resolved_cast_n,
        boxes=boxes,
        box_tokens=box_tokens,
        raw_user_positive=raw_user_positive,
        global_stage_prompt=global_stage_prompt,
        locked_framing_card=locked_framing_card,
        rolled_framing_label=rolled_framing_label,
        aspect_intent=aspect_intent,
        chip_state=chip_state,
        card_index=card_index,
        rng=rng,
        active_env_tags=active_env_tags,
        rolled_theme=rolled_theme,
        pre_rolled_env=pre_rolled_env,
        is_harmony_mode=is_harmony_mode,
    )
    framing_pool = framing_state["framing_pool"]
    rolled_framing_card = framing_state["rolled_framing_card"]
    rolled_framing_label = framing_state["rolled_framing_label"]
    aspect_intent = framing_state["aspect_intent"]

    shot_state = _filter_and_roll_shot_framing(
        canvas_cards,
        locked_sections=locked_sections,
        active_global_pillars=active_global_pillars,
        explicit_locked_sections=explicit_locked_sections,
        armed_candidate_pools=armed_candidate_pools,
        customized_armed_pools=customized_armed_pools,
        unlock_all_ratios=unlock_all_ratios,
        rolled_env_sublocation=rolled_env_sublocation,
        pre_char_lora_count=pre_char_lora_count,
        copycat_bus_active=copycat_bus_active,
        resolved_cast_n=resolved_cast_n,
        boxes=boxes,
        box_tokens=box_tokens,
        effective_dialect=effective_dialect,
        locked_shot_framing_card=locked_shot_framing_card,
        rolled_shot_framing_label=rolled_shot_framing_label,
        rng=rng,
        active_env_tags=active_env_tags,
        rolled_theme=rolled_theme,
        pre_rolled_env=pre_rolled_env,
        is_harmony_mode=is_harmony_mode,
    )
    shot_framing_pool = shot_state["shot_framing_pool"]
    rolled_shot_framing_card = shot_state["rolled_shot_framing_card"]
    rolled_shot_framing_label = shot_state["rolled_shot_framing_label"]
    rolled_framing_token = shot_state["rolled_framing_token"]

    # Final backend landscape enforcement for 3+ casts (covers locked/empty framing pools or portrait presets)
    if not unlock_all_ratios and resolved_cast_n >= 3 and not _is_landscape_aspect(aspect_intent):
        aspect_intent = _pick_landscape_aspect_from_spec(model_spec, rng=rng)

    clamp_state = _clamp_auto_cast_after_ratio(
        aspect_intent=aspect_intent,
        model_spec=model_spec,
        family_key=family_key,
        unlock_all_ratios=unlock_all_ratios,
        auto_cast_eligible=auto_cast_eligible,
        cast_size=cast_size,
        has_global_char_lora_only=has_global_char_lora_only,
        has_manual_global_dna=has_manual_global_dna,
        is_sequential_walk=is_sequential_walk,
        sequential_cast_n=sequential_cast_n,
        boxes=boxes,
        manifest=manifest,
        regional_state=regional_state,
        regional_items=regional_items,
        regional_items_raw=regional_items_raw,
        regional_lora_map=regional_lora_map,
        global_char_loras=global_char_loras,
        global_lora_payload=global_lora_payload,
        global_dna_payload=global_dna_payload,
        global_actor_intent=global_actor_intent,
        box_gender_assignments=box_gender_assignments,
        cast_pairing=cast_pairing,
        saved_dna_chars=saved_dna_chars,
        is_booru_mode=is_booru_mode,
        resolved_cast_n=resolved_cast_n,
        rng=rng,
    )
    safe_cast_info = clamp_state["safe_cast_info"]
    boxes = clamp_state["boxes"]
    regional_items = clamp_state["regional_items"]
    regional_lora_map = clamp_state["regional_lora_map"]
    global_lora_payload = clamp_state["global_lora_payload"]
    global_actor_intent = clamp_state["global_actor_intent"]
    box_gender_assignments = clamp_state["box_gender_assignments"]
    resolved_cast_n = clamp_state["resolved_cast_n"]

    rolled_framing_is_tight = _is_tight_framing_card(rolled_shot_framing_card)

    vl_state = _filter_and_roll_vantage_and_lens(
        canvas_cards,
        locked_sections=locked_sections,
        active_global_pillars=active_global_pillars,
        explicit_locked_sections=explicit_locked_sections,
        armed_candidate_pools=armed_candidate_pools,
        customized_armed_pools=customized_armed_pools,
        unlock_all_ratios=unlock_all_ratios,
        rolled_env_sublocation=rolled_env_sublocation,
        regional_lora_map=regional_lora_map,
        copycat_bus_active=copycat_bus_active,
        boxes=boxes,
        box_tokens=box_tokens,
        is_harmony_mode=is_harmony_mode,
        rolled_framing_is_tight=rolled_framing_is_tight,
        active_vantage_has_focal_length=active_vantage_has_focal_length,
        raw_user_positive=raw_user_positive,
        effective_dialect=effective_dialect,
        lane=lane,
        resolved_cast_n=resolved_cast_n,
        locked_lens_label=locked_lens_label,
        rolled_vantage_label=rolled_vantage_label,
        rolled_lens_label=rolled_lens_label,
        rng=rng,
        active_env_tags=active_env_tags,
        rolled_theme=rolled_theme,
        pre_rolled_env=pre_rolled_env,
    )

    return {
        "rolled_theme": rolled_theme,
        "unlock_all_ratios": unlock_all_ratios,
        "is_sequential_walk": is_sequential_walk,
        "sequential_walk_index": sequential_walk_index,
        "sequential_selected_scenario": sequential_selected_scenario,
        "sequential_cast_n": sequential_cast_n,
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
        "rolled_vantage_label": vl_state["rolled_vantage_label"],
        "rolled_lens_label": vl_state["rolled_lens_label"],
        "aspect_intent": aspect_intent,
        "boxes": boxes,
        "regional_items": regional_items,
        "regional_lora_map": regional_lora_map,
        "global_lora_payload": global_lora_payload,
        "global_dna_payload": global_dna_payload,
        "global_actor_intent": global_actor_intent,
        "box_gender_assignments": box_gender_assignments,
        "resolved_cast_n": resolved_cast_n,
        "safe_cast_info": safe_cast_info,
    }


def roll_theme_scene_and_wardrobe(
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
    if isinstance(rolled_theme, dict):
        _raw_sv = rolled_theme.get("schema_version", 1)
        _is_v2 = False
        if not isinstance(_raw_sv, bool):
            try:
                _is_v2 = int(_raw_sv) == 2
            except (TypeError, ValueError):
                _is_v2 = False
        if _is_v2:
            try:
                from .theme_roller_v2 import roll_theme_scene_and_wardrobe_v2
                return roll_theme_scene_and_wardrobe_v2(
                    rolled_theme,
                    pre_rolled_env=pre_rolled_env,
                    rolled_env_id=rolled_env_id,
                    rolled_env_text=rolled_env_text,
                    rolled_env_sublocation=rolled_env_sublocation,
                    is_sequential_walk=is_sequential_walk,
                    sequential_selected_scenario=sequential_selected_scenario,
                    boxes=boxes,
                    target_boxes=target_boxes,
                    active_regions=active_regions,
                    explicit_locked_sections=explicit_locked_sections,
                    box_gender_assignments=box_gender_assignments,
                    box_tokens=box_tokens,
                    pose_tokens_by_box=pose_tokens_by_box,
                    wardrobe_tokens_by_box=wardrobe_tokens_by_box,
                    prop_tokens_by_box=prop_tokens_by_box,
                    effective_dialect=effective_dialect,
                    is_booru_mode=is_booru_mode,
                    is_harmony_mode=is_harmony_mode,
                    rolled_framing_is_tight=rolled_framing_is_tight,
                    rng=rng,
                    active_env_tags=active_env_tags,
                    avoid_contact_poses=avoid_contact_poses,
                    theme_catalog=theme_catalog,
                    content_rating=content_rating,
                    cast_pairing=cast_pairing,
                    chip_state=chip_state,
                    chaos=chaos,
                    rolled_shot_framing_label=rolled_shot_framing_label,
                )
            except Exception as _v2_err:
                print(f"[SSG Lip Service Warning] V2 theme scene roller failed; skipping theme scene roll: {_v2_err}")
                return {
                    "rolled_theme_id": str(rolled_theme.get("theme_id") or ""),
                    "rolled_theme_label": str(rolled_theme.get("label") or rolled_theme.get("theme_name") or ""),
                    "rolled_env_id": rolled_env_id,
                    "rolled_env_text": rolled_env_text,
                    "rolled_env_sublocation": rolled_env_sublocation,
                    "rolled_light_text": "",
                    "rolled_fx_text": "",
                    "selected_scenario": None,
                    "active_env_tags": active_env_tags,
                    "rolled_linked_props": {},
                }

    return {
        "rolled_theme_id": str(rolled_theme.get("theme_id") or "") if isinstance(rolled_theme, dict) else "",
        "rolled_theme_label": str(rolled_theme.get("label") or rolled_theme.get("theme_name") or "") if isinstance(rolled_theme, dict) else "",
        "rolled_env_id": rolled_env_id,
        "rolled_env_text": rolled_env_text,
        "rolled_env_sublocation": rolled_env_sublocation,
        "rolled_light_text": "",
        "rolled_fx_text": "",
        "selected_scenario": None,
        "active_env_tags": active_env_tags,
        "rolled_linked_props": {},
    }

def apply_interactive_duo_aspect_guard(
    boxes,
    *,
    resolved_cast_n,
    selected_scenario,
    pose_tokens_by_box,
    box_tokens,
    raw_user_positive,
    global_stage_prompt,
    unlock_all_ratios,
    aspect_intent,
    framing_pool,
    rolled_framing_card,
    rolled_framing_label,
    rng,
) -> dict:
    # ── 4C2. Interactive Duo Detection & Ultrawide Aspect Cap ──
    is_interactive_duo = _is_interactive_duo_scene(
        boxes,
        resolved_cast_n=resolved_cast_n,
        selected_scenario=selected_scenario,
        pose_tokens_by_box=pose_tokens_by_box,
        box_tokens=box_tokens,
        raw_user_prompt=raw_user_positive,
        global_stage_prompt=global_stage_prompt,
    )
    if not unlock_all_ratios and is_interactive_duo and _is_ultrawide_aspect(aspect_intent, rolled_framing_card):
        non_uw_pool = [c for c in framing_pool if not _is_ultrawide_aspect(card=c)]
        preferred_duo_pool = [
            c for c in non_uw_pool
            if str(c.get("aspect_ratio") or "").strip() in _INTERACTIVE_DUO_FALLBACK_RATIOS
        ]
        reroll_pool = preferred_duo_pool or non_uw_pool
        if reroll_pool:
            cf = rng.choice(reroll_pool)
            rolled_framing_card = cf
            rolled_framing_label = str(cf.get("label") or "")
            r_val = cf.get("aspect_ratio")
            if not r_val and cf.get("label"):
                m_r = re.search(r"\((.*?)\)", str(cf["label"]))
                if m_r:
                    r_val = m_r.group(1)
            aspect_intent = r_val or rng.choice(_INTERACTIVE_DUO_FALLBACK_RATIOS)
        else:
            rolled_framing_card = None
            rolled_framing_label = ""
            aspect_intent = rng.choice(_INTERACTIVE_DUO_FALLBACK_RATIOS)

    return {
        "is_interactive_duo": is_interactive_duo,
        "aspect_intent": aspect_intent,
        "rolled_framing_card": rolled_framing_card,
        "rolled_framing_label": rolled_framing_label,
    }

