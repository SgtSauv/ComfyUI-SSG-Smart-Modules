# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/theme_roller.py
# Status: Procedural Theme Rolling, Sequential-Walk Setup, Global Canvas Deck Rolling, Env/Lighting/Scenario/Wardrobe/Prop Rolling & Interactive Duo Aspect Guard for SSG Lip Service.
# ==========================================================================

import copy
import math
import re

from ssg_prompt_core import (
    derive_footprint_from_anchor_xy,
    extract_card_token,
    extract_theme_entry_text,
    get_benchmark_packs,
    migrate_box_to_anchor_xy,
)
from .dialect_formatters import (
    _strip_booru_1person,
    _strip_lower_body_segments,
    _strip_ratio_tags,
)
from .filter_engines import (
    LENS_FALLBACK_CARDS,
    _FULLBODY_MULTI_BLOCKED_FRAMING_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_RE,
    _align_boxes_for_sequential_walk,
    _build_ordered_theme_scenarios,
    _card_search_blob,
    _classify_env_sublocation,
    _extract_scenario_role_entry,
    _get_env_fit_weight,
    _is_extreme_perspective_card,
    _is_incompatible_tight_vantage,
    _is_indoor_blocked_scenic_card,
    _is_interactive_duo_scene,
    _is_tight_framing_card,
    _is_ultrawide_aspect,
    _pick_weighted_env_fit,
    _resolve_pairing_genders,
)
from .geometry_helpers import (
    DEFAULT_LAYOUT_PRESETS,
    DEPTH_TO_ZINDEX,
    PLANE_STAGE_SPECS,
    _INTERACTIVE_DUO_FALLBACK_RATIOS,
    _box_aspect_ratio,
    _clamp_box_coords,
    _compute_max_safe_cast_count,
    _get_default_depth_planes_for_count,
    _has_fullbody_multi_cast_boxes,
    _is_horizontal_pose_text,
    _is_landscape_aspect,
    _parse_aspect_ratio_float,
    _pick_landscape_aspect_from_spec,
    _resolve_perspective_depth_cue,
)
from .phase2b_filters import (
    append_unique_prompt_token,
    extract_linked_props,
    filter_lighting_by_time_of_day,
    filter_pool_by_env_gate,
    is_pose_compatible_with_tight_framing,
    is_universal_env_card,
    passes_env_tag_gate,
    pick_weighted_camera_card,
    resolve_env_anchor_tags,
    resolve_env_sublocation_with_tags,
    resolve_linked_prop_text,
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


def _resolve_sequential_walk_setup(
    rolled_theme,
    *,
    cast_size,
    chip_state,
    current_payload,
    seed,
    auto_cast_eligible,
    has_global_char_lora_only,
    has_manual_global_dna,
    boxes,
    manifest,
    regional_state,
    regional_items_raw,
    regional_items,
    regional_lora_map,
    global_lora_payload,
    global_dna_payload,
    global_actor_intent,
    global_char_loras,
    box_gender_assignments,
    cast_pairing,
    saved_dna_chars,
    rng,
    is_booru_mode,
    resolved_cast_n,
) -> dict:
    sequential_walk_index = None
    sequential_selected_scenario = None
    sequential_cast_n = None

    locked_seq_cast = cast_size if str(cast_size or "").strip().isdigit() else None
    ordered_scenarios = _build_ordered_theme_scenarios(
        rolled_theme,
        locked_cast_size=locked_seq_cast,
    )
    if ordered_scenarios:
        raw_walk_idx = chip_state.get("sequential_walk_index")
        if raw_walk_idx is None:
            raw_walk_idx = current_payload.get("sequential_walk_index")
        if raw_walk_idx is not None:
            try:
                sequential_walk_index = int(raw_walk_idx)
            except (TypeError, ValueError):
                sequential_walk_index = int(seed)
        else:
            sequential_walk_index = int(seed)
        sequential_selected_scenario, sequential_cast_n = ordered_scenarios[
            sequential_walk_index % len(ordered_scenarios)
        ]
        if locked_seq_cast is not None:
            sequential_cast_n = max(1, min(6, int(locked_seq_cast)))
        if auto_cast_eligible and not has_global_char_lora_only and not has_manual_global_dna and sequential_cast_n:
            (
                boxes,
                regional_items,
                regional_lora_map,
                global_lora_payload,
                global_dna_payload,
                global_actor_intent,
                box_gender_assignments,
            ) = _align_boxes_for_sequential_walk(
                sequential_cast_n,
                boxes,
                manifest,
                regional_state,
                regional_items_raw,
                regional_items,
                global_char_loras,
                cast_pairing,
                saved_dna_chars,
                rng,
                is_booru_mode,
                cast_size=cast_size,
            )
            resolved_cast_n = sequential_cast_n

    return {
        "sequential_walk_index": sequential_walk_index,
        "sequential_selected_scenario": sequential_selected_scenario,
        "sequential_cast_n": sequential_cast_n,
        "boxes": boxes,
        "regional_items": regional_items,
        "regional_lora_map": regional_lora_map,
        "global_lora_payload": global_lora_payload,
        "global_dna_payload": global_dna_payload,
        "global_actor_intent": global_actor_intent,
        "box_gender_assignments": box_gender_assignments,
        "resolved_cast_n": resolved_cast_n,
    }


def _pre_roll_theme_environment(
    rolled_theme,
    *,
    is_sequential_walk,
    sequential_selected_scenario,
    effective_dialect,
    rng,
    is_harmony_mode=True,
) -> dict:
    pre_rolled_env = None
    rolled_env_id = ""
    rolled_env_text = ""
    rolled_env_sublocation = ""
    active_env_tags = None
    pre_envs = [e for e in (rolled_theme.get("environments") or []) if e]
    if (
        is_sequential_walk
        and isinstance(sequential_selected_scenario, dict)
        and isinstance(sequential_selected_scenario.get("env_fit"), dict)
        and sequential_selected_scenario.get("env_fit")
        and pre_envs
    ):
        pre_compat_envs = [
            e for e in pre_envs
            if isinstance(e, dict)
            and _get_env_fit_weight(
                sequential_selected_scenario,
                str(e.get("id") or "").strip(),
                default_weight=0.5,
            ) > 0.0
        ]
        if pre_compat_envs:
            pre_envs = pre_compat_envs
    if (
        is_harmony_mode
        and is_sequential_walk
        and isinstance(sequential_selected_scenario, dict)
        and not is_universal_env_card(sequential_selected_scenario)
        and pre_envs
    ):
        tag_compat_envs = [
            e for e in pre_envs
            if passes_env_tag_gate(
                sequential_selected_scenario,
                resolve_env_anchor_tags(e, rolled_theme),
                is_harmony_mode=True,
            )
        ]
        if tag_compat_envs:
            pre_envs = tag_compat_envs
    if pre_envs:
        pre_rolled_env = rng.choice(pre_envs)
        rolled_env_id = str(pre_rolled_env.get("id") or "").strip() if isinstance(pre_rolled_env, dict) else ""
        rolled_env_text = extract_theme_entry_text(pre_rolled_env, dialect=effective_dialect)
        rolled_env_sublocation = resolve_env_sublocation_with_tags(pre_rolled_env, rolled_theme)
        active_env_tags = resolve_env_anchor_tags(pre_rolled_env, rolled_theme)
    return {
        "pre_rolled_env": pre_rolled_env,
        "rolled_env_id": rolled_env_id,
        "rolled_env_text": rolled_env_text,
        "rolled_env_sublocation": rolled_env_sublocation,
        "active_env_tags": active_env_tags,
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

    if isinstance(rolled_theme, dict):
        unlock_all_ratios = bool(rolled_theme.get("unlock_all_ratios", False))
        is_sequential_walk = bool(rolled_theme.get("sequential_walk", False))
        if is_sequential_walk:
            seq_state = _resolve_sequential_walk_setup(
                rolled_theme,
                cast_size=cast_size,
                chip_state=chip_state,
                current_payload=current_payload,
                seed=seed,
                auto_cast_eligible=auto_cast_eligible,
                has_global_char_lora_only=has_global_char_lora_only,
                has_manual_global_dna=has_manual_global_dna,
                boxes=boxes,
                manifest=manifest,
                regional_state=regional_state,
                regional_items_raw=regional_items_raw,
                regional_items=regional_items,
                regional_lora_map=regional_lora_map,
                global_lora_payload=global_lora_payload,
                global_dna_payload=global_dna_payload,
                global_actor_intent=global_actor_intent,
                global_char_loras=global_char_loras,
                box_gender_assignments=box_gender_assignments,
                cast_pairing=cast_pairing,
                saved_dna_chars=saved_dna_chars,
                rng=rng,
                is_booru_mode=is_booru_mode,
                resolved_cast_n=resolved_cast_n,
            )
            sequential_walk_index = seq_state["sequential_walk_index"]
            sequential_selected_scenario = seq_state["sequential_selected_scenario"]
            sequential_cast_n = seq_state["sequential_cast_n"]
            boxes = seq_state["boxes"]
            regional_items = seq_state["regional_items"]
            regional_lora_map = seq_state["regional_lora_map"]
            global_lora_payload = seq_state["global_lora_payload"]
            global_dna_payload = seq_state["global_dna_payload"]
            global_actor_intent = seq_state["global_actor_intent"]
            box_gender_assignments = seq_state["box_gender_assignments"]
            resolved_cast_n = seq_state["resolved_cast_n"]

        # Pre-roll single coherent environment & sub-location ('indoor', 'outdoor', 'vehicle')
        # BEFORE Global Canvas framing & vantage so indoor rooms block outdoor scenic vistas.
        env_state = _pre_roll_theme_environment(
            rolled_theme,
            is_sequential_walk=is_sequential_walk,
            sequential_selected_scenario=sequential_selected_scenario,
            effective_dialect=effective_dialect,
            rng=rng,
            is_harmony_mode=is_harmony_mode,
        )
        pre_rolled_env = env_state["pre_rolled_env"]
        rolled_env_id = env_state["rolled_env_id"]
        rolled_env_text = env_state["rolled_env_text"]
        rolled_env_sublocation = env_state["rolled_env_sublocation"]
        active_env_tags = env_state.get("active_env_tags")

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


def _apply_theme_role_geometry(
    box_obj,
    role_entry,
    selected_scenario,
    *,
    b_idx,
    active_regions,
    is_booru_mode,
    rolled_framing_is_tight,
) -> None:
    raw_anchor = role_entry.get("anchor_xy") if isinstance(role_entry, dict) else None
    has_valid_role_anchor = (
        isinstance(raw_anchor, (list, tuple))
        and len(raw_anchor) == 2
        and all(
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and math.isfinite(float(v))
            for v in raw_anchor
        )
    )
    if has_valid_role_anchor:
        clamped_anchor = migrate_box_to_anchor_xy({"anchor_xy": raw_anchor})
        box_obj["anchor_xy"] = clamped_anchor

        raw_role_plane = role_entry.get("plane") or role_entry.get("depth")
        if isinstance(raw_role_plane, str) and raw_role_plane.strip().upper() in PLANE_STAGE_SPECS:
            resolved_role_plane = raw_role_plane.strip().upper()
        else:
            cur_plane = str(box_obj.get("plane") or box_obj.get("depth") or "FG").strip().upper()
            resolved_role_plane = cur_plane if cur_plane in PLANE_STAGE_SPECS else "FG"
        box_obj["plane"] = resolved_role_plane
        box_obj["depth"] = resolved_role_plane
        box_obj["depth_cue"] = _resolve_perspective_depth_cue(
            resolved_role_plane,
            is_booru=is_booru_mode,
            is_tight_framed=rolled_framing_is_tight,
        )

        raw_role_z = role_entry.get("z_index")
        if isinstance(raw_role_z, (int, float)) and not isinstance(raw_role_z, bool) and math.isfinite(float(raw_role_z)):
            box_obj["z_index"] = int(raw_role_z)
        else:
            box_obj["z_index"] = DEPTH_TO_ZINDEX.get(resolved_role_plane, 1)

        raw_role_scale = role_entry.get("stature_scale")
        if isinstance(raw_role_scale, (int, float)) and not isinstance(raw_role_scale, bool) and math.isfinite(float(raw_role_scale)):
            resolved_role_scale = max(0.75, min(1.35, float(raw_role_scale)))
            box_obj["stature_scale"] = resolved_role_scale
            box_obj["_has_theme_stature_scale"] = True
        else:
            try:
                resolved_role_scale = float(box_obj.get("stature_scale", 1.0) or 1.0)
            except Exception:
                resolved_role_scale = 1.0

        raw_explicit_bounds = role_entry.get("boxes")
        clamped_explicit_bounds = (
            _clamp_box_coords(raw_explicit_bounds)
            if isinstance(raw_explicit_bounds, (list, tuple)) and len(raw_explicit_bounds) == 4
            else None
        )
        if clamped_explicit_bounds is not None:
            box_obj["coords"] = clamped_explicit_bounds
        else:
            box_obj["coords"] = derive_footprint_from_anchor_xy(
                clamped_anchor,
                plane=resolved_role_plane,
                stature_scale=resolved_role_scale,
            )
        box_obj["is_theme_pinned"] = True
    else:
        raw_bounds = None
        if isinstance(role_entry, dict) and isinstance(role_entry.get("boxes"), (list, tuple)) and len(role_entry["boxes"]) == 4:
            raw_bounds = role_entry["boxes"]
        elif isinstance(selected_scenario, dict) and isinstance(selected_scenario.get("boxes"), list):
            s_idx = active_regions.index(b_idx) if b_idx in active_regions else 0
            if s_idx < len(selected_scenario["boxes"]):
                raw_bounds = selected_scenario["boxes"][s_idx]
        clamped_bounds = _clamp_box_coords(raw_bounds)
        if clamped_bounds is not None:
            box_obj["coords"] = clamped_bounds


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
) -> dict:
    rolled_theme_id = rolled_theme.get("theme_id", "")
    rolled_theme_label = rolled_theme.get("label") or rolled_theme.get("theme_name") or rolled_theme_id.replace("_", " ").title()

    chosen_env = None
    env_txt = rolled_env_text
    if pre_rolled_env is not None:
        chosen_env = pre_rolled_env
        if not rolled_env_id and isinstance(chosen_env, dict):
            rolled_env_id = str(chosen_env.get("id") or "").strip()
        if not env_txt:
            env_txt = extract_theme_entry_text(chosen_env, dialect=effective_dialect)
            rolled_env_text = env_txt
        if not rolled_env_sublocation:
            rolled_env_sublocation = resolve_env_sublocation_with_tags(chosen_env, rolled_theme)
    else:
        envs = [e for e in rolled_theme.get("environments", []) if e]
        if (
            is_sequential_walk
            and isinstance(sequential_selected_scenario, dict)
            and isinstance(sequential_selected_scenario.get("env_fit"), dict)
            and sequential_selected_scenario.get("env_fit")
            and envs
        ):
            compat_envs = [
                e for e in envs
                if isinstance(e, dict)
                and _get_env_fit_weight(
                    sequential_selected_scenario,
                    str(e.get("id") or "").strip(),
                    default_weight=0.5,
                ) > 0.0
            ]
            if compat_envs:
                envs = compat_envs
        if (
            is_harmony_mode
            and is_sequential_walk
            and isinstance(sequential_selected_scenario, dict)
            and not is_universal_env_card(sequential_selected_scenario)
            and envs
        ):
            tag_compat_envs = [
                e for e in envs
                if passes_env_tag_gate(
                    sequential_selected_scenario,
                    resolve_env_anchor_tags(e, rolled_theme),
                    is_harmony_mode=True,
                )
            ]
            if tag_compat_envs:
                envs = tag_compat_envs
        if envs:
            chosen_env = rng.choice(envs)
            rolled_env_id = str(chosen_env.get("id") or "").strip() if isinstance(chosen_env, dict) else ""
            env_txt = extract_theme_entry_text(chosen_env, dialect=effective_dialect)
            rolled_env_text = env_txt
            rolled_env_sublocation = resolve_env_sublocation_with_tags(chosen_env, rolled_theme)

    if active_env_tags is None:
        active_env_tags = resolve_env_anchor_tags(chosen_env, rolled_theme)

    light_txt = ""
    rolled_light_text = ""
    raw_lighting = [l for l in rolled_theme.get("thematic_lighting", []) if l]
    if raw_lighting:
        lighting = filter_pool_by_env_gate(
            raw_lighting,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_to_unfiltered=True,
        )
        lighting = filter_lighting_by_time_of_day(
            lighting,
            env_card=chosen_env,
            env_tags=active_env_tags,
            is_harmony_mode=is_harmony_mode,
            fallback_pool=raw_lighting,
        )
        chosen_light = _pick_weighted_env_fit(lighting, rolled_env_id, rng)
        light_txt = extract_theme_entry_text(chosen_light, dialect=effective_dialect)
        rolled_light_text = light_txt

    rolled_fx_text = ""
    raw_fx_pool = rolled_theme.get("atmospheric_fx") or rolled_theme.get("fx") or []
    fx_pool = [f for f in raw_fx_pool if f]
    if fx_pool:
        fx_pool = filter_pool_by_env_gate(
            fx_pool,
            active_env_tags,
            is_harmony_mode=is_harmony_mode,
            optional=True,
            fallback_to_unfiltered=False,
        )
        if fx_pool:
            chosen_fx = _pick_weighted_env_fit(fx_pool, rolled_env_id, rng)
            rolled_fx_text = extract_theme_entry_text(chosen_fx, dialect=effective_dialect)

    scenarios = rolled_theme.get("scenarios", {}) or {}
    selected_scenario = None
    cast_n = len(active_regions) if active_regions else 1
    sc_list = scenarios.get(SCENARIO_KEYS.get(cast_n, "solo"), [])
    if not sc_list and cast_n >= 5:
        sc_list = scenarios.get("quad", [])
    if not sc_list:
        sc_list = scenarios.get("solo", [])

    _narrow_vertical_boxes = set()
    if len(boxes) >= 2:
        # Only restrict horizontal/dynamic poses on manually locked ultra-narrow strips
        # (aspect ratio < 0.42). Auto-spawned 2-4 cast scenes must retain access to
        # dynamic/horizontal action scenarios (stage geometry widens their footprints).
        for _bx in boxes:
            if not isinstance(_bx, dict):
                continue
            _bid = int(_bx.get("id", 0))
            if _bid not in range(1, 7):
                continue
            if bool(_bx.get("is_manual_geometry", False)):
                if _box_aspect_ratio(_bx.get("coords")) < 0.42:
                    _narrow_vertical_boxes.add(_bid)

    if is_sequential_walk and sequential_selected_scenario is not None:
        selected_scenario = sequential_selected_scenario
    elif sc_list:
        if is_harmony_mode and sc_list:
            def _scenario_passes_phase2b(sc_cand):
                if not passes_env_tag_gate(sc_cand, active_env_tags, is_harmony_mode=True):
                    return False
                for _i in range(cast_n):
                    _re = _extract_scenario_role_entry(sc_cand, _i + 1)
                    if _re is not None and _re is not sc_cand and not passes_env_tag_gate(_re, active_env_tags, is_harmony_mode=True):
                        return False
                return True

            def _scenario_is_universal(sc_cand):
                if not is_universal_env_card(sc_cand):
                    return False
                for _i in range(cast_n):
                    _re = _extract_scenario_role_entry(sc_cand, _i + 1)
                    if _re is not None and _re is not sc_cand and not is_universal_env_card(_re):
                        return False
                return True

            if not all(_scenario_is_universal(sc) for sc in sc_list):
                _tag_ok_sc = [sc for sc in sc_list if _scenario_passes_phase2b(sc)]
                if _tag_ok_sc:
                    sc_list = _tag_ok_sc
                else:
                    _univ_sc = [sc for sc in sc_list if _scenario_is_universal(sc)]
                    if _univ_sc:
                        sc_list = _univ_sc
            if rolled_framing_is_tight and sc_list:
                _tight_ok_sc = [
                    sc for sc in sc_list
                    if all(
                        is_pose_compatible_with_tight_framing(
                            _extract_scenario_role_entry(sc, _i + 1),
                            sc,
                        )
                        for _i in range(cast_n)
                    )
                ]
                if _tight_ok_sc:
                    sc_list = _tight_ok_sc

        if avoid_contact_poses and cast_n >= 2 and sc_list:
            _non_contact_sc = [
                sc for sc in sc_list
                if not _is_interactive_duo_scene(
                    [{} for _ in range(cast_n)],
                    resolved_cast_n=2,
                    selected_scenario=sc,
                )
            ]
            if _non_contact_sc:
                sc_list = _non_contact_sc

        if len(boxes) >= 2 and _narrow_vertical_boxes:
            def _scenario_has_horizontal_in_narrow(sc_cand):
                for _b_i in active_regions:
                    if _b_i not in _narrow_vertical_boxes:
                        continue
                    _slot_n = active_regions.index(_b_i) + 1
                    _r_ent = _extract_scenario_role_entry(sc_cand, _slot_n)
                    _r_txt = extract_theme_entry_text(_r_ent, dialect=effective_dialect) if _r_ent else ""
                    if _is_horizontal_pose_text(_r_txt):
                        return True
                return False

            _vertical_compat_sc = [sc for sc in sc_list if not _scenario_has_horizontal_in_narrow(sc)]
            _sc_pool = (
                _vertical_compat_sc
                if (_vertical_compat_sc and any(_get_env_fit_weight(sc, rolled_env_id) > 0.0 for sc in _vertical_compat_sc))
                else sc_list
            )
            selected_scenario = _pick_weighted_env_fit(
                _sc_pool,
                rolled_env_id,
                rng,
            )
        else:
            selected_scenario = _pick_weighted_env_fit(sc_list, rolled_env_id, rng)

    unisex_w = filter_pool_by_env_gate(
        [w for w in rolled_theme.get("wardrobe_unisex", []) if w],
        active_env_tags,
        is_harmony_mode=is_harmony_mode,
        fallback_to_unfiltered=True,
    )
    female_w = filter_pool_by_env_gate(
        [w for w in rolled_theme.get("wardrobe_female", []) if w],
        active_env_tags,
        is_harmony_mode=is_harmony_mode,
        fallback_to_unfiltered=True,
    )
    male_w = filter_pool_by_env_gate(
        [w for w in rolled_theme.get("wardrobe_male", []) if w],
        active_env_tags,
        is_harmony_mode=is_harmony_mode,
        fallback_to_unfiltered=True,
    )
    raw_props_pool = [p for p in (rolled_theme.get("props_held_items") or rolled_theme.get("props") or []) if p]
    props_pool = filter_pool_by_env_gate(
        raw_props_pool,
        active_env_tags,
        is_harmony_mode=is_harmony_mode,
        optional=True,
        fallback_to_unfiltered=True,
    )
    rolled_linked_props = {}
    used_wardrobe_keys = set()
    used_wardrobe_texts = set()
    used_accessory_tokens = set()
    used_prop_keys = set()
    used_prop_texts = set()

    def _entry_unique_key(entry) -> str:
        if isinstance(entry, dict):
            eid = str(entry.get("id") or entry.get("label") or "").strip().lower()
            if eid:
                return eid
        return ""

    def _norm_slot_text(txt: str) -> str:
        return " ".join(str(txt or "").strip().lower().split())

    def _split_wardrobe_segments(txt: str) -> list:
        return [seg.strip() for seg in str(txt or "").split(",") if seg.strip()]

    def _extract_trailing_accessories(txt: str) -> list:
        segs = _split_wardrobe_segments(txt)
        if len(segs) < 3:
            return []
        return segs[2:]

    def _strip_used_trailing_accessories(txt: str, used_acc: set) -> str:
        if not txt or not used_acc:
            return txt
        segs = _split_wardrobe_segments(txt)
        if len(segs) < 3:
            return txt
        kept = list(segs[:2])
        for seg in segs[2:]:
            if _norm_slot_text(seg) in used_acc:
                continue
            kept.append(seg)
        return ", ".join(kept)

    def _pick_unique_wardrobe(pool: list, fallback_pool: list = None):
        combined = []
        if pool:
            combined.append(pool)
        if fallback_pool and fallback_pool is not pool:
            combined.append(fallback_pool)
        for cand_pool in combined:
            unused = [
                w for w in cand_pool
                if (
                    (not _entry_unique_key(w) or _entry_unique_key(w) not in used_wardrobe_keys)
                    and (
                        not _norm_slot_text(extract_theme_entry_text(w, dialect=effective_dialect))
                        or _norm_slot_text(extract_theme_entry_text(w, dialect=effective_dialect)) not in used_wardrobe_texts
                    )
                )
            ]
            if unused:
                # Prefer cards whose trailing accessories don't collide with already-used slots
                if used_accessory_tokens:
                    acc_clean = [
                        w for w in unused
                        if not any(
                            _norm_slot_text(acc) in used_accessory_tokens
                            for acc in _extract_trailing_accessories(
                                extract_theme_entry_text(w, dialect=effective_dialect)
                            )
                        )
                    ]
                    if acc_clean:
                        return _pick_weighted_env_fit(acc_clean, rolled_env_id, rng)
                return _pick_weighted_env_fit(unused, rolled_env_id, rng)
        return _pick_weighted_env_fit(pool, rolled_env_id, rng) if pool else (
            _pick_weighted_env_fit(fallback_pool, rolled_env_id, rng) if fallback_pool else None
        )

    for b_idx in target_boxes:
        if b_idx == 0 and len(boxes) > 0:
            continue
        box_obj = next((bx for bx in boxes if int(bx.get("id", 0)) == b_idx), None)

        slot_num = 1 if b_idx == 0 else (active_regions.index(b_idx) + 1)
        role_entry = _extract_scenario_role_entry(selected_scenario, slot_num)

        if box_obj is not None and not bool(box_obj.get("is_manual_geometry", False)):
            _apply_theme_role_geometry(
                box_obj,
                role_entry,
                selected_scenario,
                b_idx=b_idx,
                active_regions=active_regions,
                is_booru_mode=is_booru_mode,
                rolled_framing_is_tight=rolled_framing_is_tight,
            )

        allow_prop = not (isinstance(role_entry, dict) and role_entry.get("allow_prop") is False)
        pose_src = role_entry
        chosen_w = None

        if not any("pose" in s for s in explicit_locked_sections[b_idx]):
            is_narrow_box = (
                len(boxes) >= 2
                and box_obj is not None
                and (b_idx in _narrow_vertical_boxes)
            )
            if not pose_src:
                leg_p = filter_pool_by_env_gate(
                    [p for p in rolled_theme.get("poses_actions", []) if p],
                    active_env_tags,
                    is_harmony_mode=is_harmony_mode,
                    fallback_to_unfiltered=True,
                )
                if is_narrow_box and leg_p:
                    leg_p = [
                        p for p in leg_p
                        if not _is_horizontal_pose_text(extract_theme_entry_text(p, dialect=effective_dialect))
                    ]
                if leg_p:
                    pose_src = _pick_weighted_env_fit(leg_p, rolled_env_id, rng)
            p_txt = extract_theme_entry_text(pose_src, dialect=effective_dialect) if pose_src else ""
            if is_narrow_box and _is_horizontal_pose_text(p_txt):
                alt_sc_pairs = []
                for _alt_sc in sc_list:
                    _alt_r = _extract_scenario_role_entry(_alt_sc, slot_num)
                    _alt_t = extract_theme_entry_text(_alt_r, dialect=effective_dialect) if _alt_r else ""
                    if _alt_t and not _is_horizontal_pose_text(_alt_t):
                        alt_sc_pairs.append((_alt_sc, _alt_t))
                if alt_sc_pairs:
                    _picked_alt_sc = _pick_weighted_env_fit([pair[0] for pair in alt_sc_pairs], rolled_env_id, rng)
                    p_txt = next((txt for sc_obj, txt in alt_sc_pairs if sc_obj is _picked_alt_sc), alt_sc_pairs[0][1])
                else:
                    alt_leg = []
                    for _lp in rolled_theme.get("poses_actions", []) or []:
                        _lt = extract_theme_entry_text(_lp, dialect=effective_dialect) if _lp else ""
                        if _lt and not _is_horizontal_pose_text(_lt):
                            alt_leg.append((_lp, _lt))
                    if alt_leg:
                        _picked_lp = _pick_weighted_env_fit([pair[0] for pair in alt_leg], rolled_env_id, rng)
                        p_txt = next((txt for lp_obj, txt in alt_leg if lp_obj is _picked_lp), alt_leg[0][1])
                    else:
                        p_txt = ""
            if is_booru_mode and p_txt:
                p_txt = _strip_booru_1person(p_txt)
            if p_txt:
                (box_tokens[0] if b_idx == 0 else pose_tokens_by_box[b_idx]).append(p_txt)

        if not any("wardrobe" in s for s in explicit_locked_sections[b_idx]):
            w_gender = box_gender_assignments.get(b_idx, "female")
            g_pool = female_w if w_gender == "female" else male_w
            if g_pool:
                w_pool = unisex_w if (unisex_w and rng.random() < 0.22) else g_pool
                if w_pool is unisex_w and not any(_get_env_fit_weight(w, rolled_env_id) > 0.0 for w in unisex_w):
                    if any(_get_env_fit_weight(w, rolled_env_id) > 0.0 for w in g_pool):
                        w_pool = g_pool
                elif w_pool is g_pool and unisex_w and not any(_get_env_fit_weight(w, rolled_env_id) > 0.0 for w in g_pool):
                    if any(_get_env_fit_weight(w, rolled_env_id) > 0.0 for w in unisex_w):
                        w_pool = unisex_w
                alt_pool = g_pool if w_pool is unisex_w else unisex_w
                chosen_w = _pick_unique_wardrobe(w_pool, fallback_pool=alt_pool)
            else:
                chosen_w = _pick_unique_wardrobe(unisex_w) if unisex_w else None
            w_txt = extract_theme_entry_text(chosen_w, dialect=effective_dialect)
            if is_harmony_mode and rolled_framing_is_tight and w_txt:
                w_txt = _strip_lower_body_segments(w_txt)
            if w_txt and len(target_boxes) >= 2:
                w_txt = _strip_used_trailing_accessories(w_txt, used_accessory_tokens)
            if chosen_w is not None:
                wk = _entry_unique_key(chosen_w)
                if wk:
                    used_wardrobe_keys.add(wk)
            if w_txt:
                used_wardrobe_texts.add(_norm_slot_text(w_txt))
                for _acc in _extract_trailing_accessories(w_txt):
                    used_accessory_tokens.add(_norm_slot_text(_acc))
                (box_tokens[0] if b_idx == 0 else wardrobe_tokens_by_box[b_idx]).append(w_txt)

        raw_linked_props = extract_linked_props(
            chosen_w,
            pose_src,
            role_entry if role_entry is not pose_src else None,
            selected_scenario if (b_idx == 0 or slot_num == 1) else None,
        )
        if raw_linked_props:
            target_prop_list = box_tokens[0] if b_idx == 0 else prop_tokens_by_box[b_idx]
            existing_ref = None if b_idx != 0 else target_prop_list
            injected_list = []
            for raw_lp in raw_linked_props:
                lp_key = _entry_unique_key(raw_lp) if isinstance(raw_lp, dict) else (
                    str(raw_lp).strip().lower() if isinstance(raw_lp, str) else ""
                )
                if lp_key and lp_key in used_prop_keys:
                    continue
                lp_txt = resolve_linked_prop_text(raw_lp, raw_props_pool, dialect=effective_dialect)
                if is_harmony_mode and rolled_framing_is_tight and lp_txt:
                    lp_txt = _strip_lower_body_segments(lp_txt)
                lp_norm = _norm_slot_text(lp_txt)
                if lp_norm and lp_norm in used_prop_texts:
                    continue
                if lp_txt and append_unique_prompt_token(target_prop_list, lp_txt, existing_tokens=existing_ref):
                    injected_list.append(lp_txt)
                    if lp_key:
                        used_prop_keys.add(lp_key)
                    if lp_norm:
                        used_prop_texts.add(lp_norm)
            if injected_list:
                rolled_linked_props[b_idx] = injected_list
        elif allow_prop and props_pool and rng.random() < 0.25:
            unused_props = [
                p for p in props_pool
                if (
                    (not _entry_unique_key(p) or _entry_unique_key(p) not in used_prop_keys)
                    and (
                        not _norm_slot_text(extract_theme_entry_text(p, dialect=effective_dialect))
                        or _norm_slot_text(extract_theme_entry_text(p, dialect=effective_dialect)) not in used_prop_texts
                    )
                )
            ]
            if unused_props:
                chosen_prop = _pick_weighted_env_fit(unused_props, rolled_env_id, rng)
                pr_txt = extract_theme_entry_text(chosen_prop, dialect=effective_dialect)
                if is_harmony_mode and rolled_framing_is_tight and pr_txt:
                    pr_txt = _strip_lower_body_segments(pr_txt)
                pr_key = _entry_unique_key(chosen_prop)
                pr_norm = _norm_slot_text(pr_txt)
                if pr_txt and (not pr_norm or pr_norm not in used_prop_texts):
                    target_prop_list = box_tokens[0] if b_idx == 0 else prop_tokens_by_box[b_idx]
                    if append_unique_prompt_token(target_prop_list, pr_txt):
                        if pr_key:
                            used_prop_keys.add(pr_key)
                        if pr_norm:
                            used_prop_texts.add(pr_norm)

    if env_txt:
        box_tokens[0].append(env_txt)
    if light_txt:
        box_tokens[0].append(light_txt)
    if rolled_fx_text:
        append_unique_prompt_token(box_tokens[0], rolled_fx_text)

    return {
        "rolled_theme_id": rolled_theme_id,
        "rolled_theme_label": rolled_theme_label,
        "rolled_env_id": rolled_env_id,
        "rolled_env_text": rolled_env_text,
        "rolled_env_sublocation": rolled_env_sublocation,
        "rolled_light_text": rolled_light_text,
        "rolled_fx_text": rolled_fx_text,
        "selected_scenario": selected_scenario,
        "active_env_tags": active_env_tags,
        "rolled_linked_props": rolled_linked_props,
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

