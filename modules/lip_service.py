# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service.py
# Status: Zero-Bleed Regional Conditioning Director, Clean Base Pass-Through, True Scenario Routing & Legacy Pose Fallback, Pristine CLIP Passthrough Wire, Saved Build-a-Bae DNA Character Auto-Discovery & Priority Ingestion, Hardware Slot-to-Box Hardwiring (Slot 1->Box 1, Slot 2->Box 2), Pass 0 Gender & Archetype Synthesis, Stunt Double Suppression, Unified 7-Slot Spatial Routing, and Studio Telemetry Highway.
# ==========================================================================

import os
import glob
import json
import math
import random
import copy
import re
import hashlib
import torch
import torch.nn.functional as F
import comfy.sd
import comfy.utils
from server import PromptServer

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    parse_bus_lane,
    update_bus_lane,
    get_wildcard_decks,
    get_card_index,
    get_theme_catalog,
    get_benchmark_packs,
    get_user_ssg_dir,
    extract_card_token,
    extract_theme_entry_text,
    is_booru_dialect,
    is_pony_dialect,
    format_pony_tags,
    enforce_clip_regional_token_budget,
    is_micro_chip,
    encode_text_safe,
    migrate_box_to_anchor_xy,
    derive_footprint_from_anchor_xy,
    rasterize_manifest_batch,
    sanitize_prompt_tokens,
    GLOBAL_CANVAS_PILLAR_SECTIONS,
    register_wildcard_api_routes,
)
from ssg_model_matrix import (
    get_model_family_spec,
    is_dual_conditioning,
    allows_prompt_weighting,
)
from . import lora_toolbox as mod_lora

register_wildcard_api_routes()


from .lip_service_engines.geometry_helpers import (
    NARROW_PORTRAIT_RATIOS,
    DEPTH_TO_ZINDEX,
    LATENT_MIN_PX,
    SLOT_STYLE_MATCH_SCENE,
    SLOT_STYLE_2D_ANIME,
    _normalize_slot_style,
    PLANE_STAGE_SPECS,
    _SEATED_POSE_RE,
    _HORIZONTAL_POSE_RE,
    _INTERACTIVE_DUO_FALLBACK_RATIOS,
    _INTERACTIVE_DUO_CENTRAL_X_SPANS,
    _is_seated_pose_text,
    _is_horizontal_pose_text,
    _box_aspect_ratio,
    _NAMED_ASPECT_RATIOS,
    DEFAULT_LAYOUT_PRESETS,
    _resolve_perspective_depth_cue,
    _parse_aspect_ratio_value,
    _resolve_native_pixel_budget,
    _clamp_box_coords,
    _ensure_box_anchor_and_footprint,
    _compute_real_output_dimensions,
    _get_plane_pixel_floors,
    _get_default_depth_planes_for_count,
    _compute_max_safe_cast_count,
    _roll_weighted_auto_cast,
    _resolve_character_stature,
    _compute_staggered_foot_offset,
    _annotate_same_plane_neighbors,
    _snap_headless_box_to_plane,
    _apply_headless_stage_geometry,
    _parse_aspect_ratio_float,
    _is_landscape_aspect,
    _pick_landscape_aspect_from_spec,
    _DISTANT_CAST_SCENIC_RE,
    _WIDE_ANGLE_FRAMING_RE,
    _DISTANT_SILHOUETTE_HEIGHTS,
    _DISTANT_HORIZON_Y2,
    _apply_epic_wide_silhouette_geometry,
    _compute_spatial_cues,
    _has_fullbody_multi_cast_boxes,
)

from .lip_service_engines.dialect_formatters import (
    POSITION_TOKENS,
    _FRONT_OVERRIDE_SUPPRESS_RE,
    _NSFW_WET_SKIN_EXCLUSION_RE,
    _flatten_theme_skin_corpus,
    _should_inject_nsfw_matte_skin,
    _resolve_box_position_token,
    STUNT_DOUBLES,
    STUNT_VARIATION_POOLS,
    _DEPTH_CUE_EXISTING_RE,
    _is_valid_json_object_str,
    _IDEOGRAM_CAMERA_RE,
    _IDEOGRAM_LIGHTING_RE,
    _IDEOGRAM_ART_STYLE_RE,
    _IDEOGRAM_QUALITY_BOILERPLATE_RE,
    _IDEOGRAM_SUBJECT_LEAD_RE,
    _strip_ideogram_quotes,
    _resolve_ideogram4_medium,
    _ideogram_dedup_join,
    _build_ideogram4_elements,
    _format_ideogram4_json_prompt,
    _NEWBIE_XML_DETECT_RE,
    _NEWBIE_EXISTING_PLACEMENT_RE,
    _is_newbie_xml_formatted,
    _strip_xml_brackets,
    _newbie_horizontal_placement_cues,
    _format_newbie_xml_prompt,
    build_stunt_double_token,
    _TALL_STATURE_RE,
    _sanitize_dna_stature_contradictions,
    _extract_dna_dialect_token,
    _PHALLUS_VAR_RE,
    _PROTECTED_ANATOMICAL_BRIDGE_TERMS,
    _resolve_phallus_placeholder,
    _resolve_phallus_tokens_for_mode,
    _strip_lora_and_boilerplate,
    _EXISTING_CAST_COUNT_RE,
    _SPECIES_GENDER_EXCLUSION_NEG_TAGS,
    _build_compact_cast_count_tag,
    _quarantine_multi_cast_dna_negatives,
    _SANDPAPER_POS_CLUSTERS,
    _SANDPAPER_NEG_CLUSTERS,
    _MULTICAST_CROWD_SUPPRESSION_TOKENS,
    _CONFLICT_GENDER_EQUIV,
    _normalize_sandpaper_token,
    _is_legacy_crowd_sensitive_encoder,
    _sandpaper_global_prompts,
    _merge_default_negative_parts,
    _ZONE_SPECIFIC_PROP_LIGHTING_RE,
    _strip_zone_specific_prop_lighting_phrases,
    _DYNAMIC_ACTION_VERB_RE,
    _CONCISE_SUBJECT_PREFIX_RE,
    _NON_ACTION_PARTICIPLE_RE,
    _extract_dynamic_action_snippet,
    _infer_concise_box_posture,
    _build_concise_pass0_positional_layout,
    _strip_booru_1person,
    _BOORU_SINGLE_COUNT_SEG_RE,
    _BOORU_SOLO_SEG_RE,
    _strip_booru_single_count_tags,
    _RATIO_BRACKET_RE,
    _LOWER_BODY_SEGMENT_RE,
    _LOWER_BODY_CLAUSE_RE,
    _strip_ratio_tags,
    _TALL_BOX_CROP_FRAMING_RE,
    _strip_tall_box_crop_framing,
    _strip_lower_body_segments,
)

from .lip_service_engines.filter_engines import (
    LENS_FALLBACK_CARDS,
    LENS_FALLBACK_BY_ID,
    LENS_FALLBACK_BY_LABEL,
    _INTERACTIVE_DUO_CONTACT_RE,
    _NON_CONTACT_DUO_SEPARATION_RE,
    _EXPLICIT_INTIMATE_ACT_RE,
    _ULTRAWIDE_FRAMING_IDS,
    _is_ultrawide_aspect,
    _is_interactive_duo_scene,
    _extract_scenario_role_entry,
    _normalize_env_fit_key,
    _get_env_fit_weight,
    _pick_weighted_env_fit,
    ALL_BASE_MEDIUMS,
    ANIME_BOORU_MEDIUM_FAMILIES,
    _ANIME_MEDIUM_WEIGHTS,
    _PHOTOREAL_MEDIUM_WEIGHTS,
    _REALISM_CUE_RE,
    _ANIME_CUE_RE,
    _load_active_model_sidecar_meta,
    _resolve_weighted_base_medium_map,
    _roll_weighted_base_medium,
    UNET_FAMILY_KEYS,
    _is_distilled_model,
    _derive_fallback_anchor_from_lora,
    _is_dit_architecture,
    detect_model_architecture,
    _resolve_box_gender,
    determine_actor_gender,
    _SEQUENTIAL_SCENARIO_BUCKETS,
    _build_ordered_theme_scenarios,
    _align_boxes_for_sequential_walk,
    _cap_hetero_same_sex_loras,
    _resolve_pairing_genders,
    _PENETRATIVE_ACT_RE,
    _GIVING_PRIMARY_CUE_RE,
    _RECEIVER_POSTURE_CUE_RE,
    _collect_scenario_text_blob,
    _detect_penetrative_scenario,
    _resolve_giving_active_box_id,
    _TIGHT_FRAMING_IDS,
    _TIGHT_FRAMING_RE,
    _INCOMPATIBLE_TIGHT_VANTAGE_IDS,
    _INCOMPATIBLE_TIGHT_VANTAGE_RE,
    _card_search_blob,
    _is_tight_framing_card,
    _is_incompatible_tight_vantage,
    _EXTREME_PERSPECTIVE_CARD_IDS,
    _EXTREME_PERSPECTIVE_RE,
    _INDOOR_BLOCKED_SCENIC_IDS,
    _INDOOR_BLOCKED_SCENIC_RE,
    _is_indoor_blocked_scenic_card,
    _is_extreme_perspective_card,
    _FULLBODY_MULTI_BLOCKED_FRAMING_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_IDS,
    _FULLBODY_MULTI_BLOCKED_VANTAGE_RE,
    _ENV_VEHICLE_RE,
    _ENV_OUTDOOR_RE,
    _ENV_INDOOR_RE,
    _ENV_OUTDOOR_OVERRIDE_RE,
    _classify_env_sublocation,
    _is_character_lora_item,
)

from .lip_service_engines.theme_roller import (
    _FOCAL_LENGTH_RE,
    SCENARIO_KEYS,
    FALLBACK_FRAMING_CARDS,
    FALLBACK_SHOT_FRAMING_CARDS,
    FALLBACK_VANTAGE_CARDS,
    _is_nsfw_theme,
    _select_eligible_themes,
    _resolve_armed_pool_cards,
    _card_ratio_val,
    _extract_global_canvas_deck_cards,
    _resolve_sequential_walk_setup,
    _pre_roll_theme_environment,
    _filter_and_roll_framing,
    _filter_and_roll_shot_framing,
    _filter_and_roll_vantage_and_lens,
    _clamp_auto_cast_after_ratio,
    roll_procedural_theme_and_canvas,
    _apply_theme_role_geometry,
    roll_theme_scene_and_wardrobe,
    apply_interactive_duo_aspect_guard,
)


SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_lip_service",
    "display_name": "Lip Service",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "model", "type": "MODEL", "optional": True},
        {"name": "clip", "type": "CLIP", "optional": True}
    ],
    "outputs": [
        {"name": "model", "type": "MODEL", "fallback": "model"},
        {"name": "positive", "type": "CONDITIONING", "fallback": None},
        {"name": "negative", "type": "CONDITIONING", "fallback": None},
        {"name": "clip", "type": "CLIP", "fallback": "clip"},
        {"name": "seed", "type": "INT", "fallback": 0}
    ]
}


def get_user_dna_chars_dir():
    return os.path.join(get_user_ssg_dir(), "dna_chars")


def load_saved_dna_characters():
    chars_dir = get_user_dna_chars_dir()
    if not chars_dir or not os.path.exists(chars_dir):
        return []

    dna_list = []
    for filepath in sorted(glob.glob(os.path.join(chars_dir, "*.json"))):
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
                name = os.path.splitext(os.path.basename(filepath))[0]
                dna_list.append({
                    "id": name,
                    "name": data.get("name") or name,
                    "file": filepath,
                    "dna": data.get("dna", {}),
                    "compiled_dialects": data.get("compiled_dialects", {})
                })
        except Exception:
            pass
    return dna_list


class SSGLipService:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "positive_prompt": ("STRING", {"default": "", "multiline": True}),
                "negative_prompt": ("STRING", {"default": "", "multiline": True}),
                "deck_config": ("STRING", {"default": "{}"}),
                "auto_quality": ("BOOLEAN", {"default": True}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "control_after_generate": True}),
            },
            "optional": {
                "model": ("MODEL",),
                "clip": ("CLIP",)
            },
            "hidden": {
                "prompt": "PROMPT",
                "unique_id": "UNIQUE_ID"
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ("MODEL", "CONDITIONING", "CONDITIONING", "CLIP", "INT")
    RETURN_NAMES = ("model", "positive", "negative", "clip", "seed")
    FUNCTION = "execute"
    CATEGORY = "SSG Network Logic/Modules"

    @classmethod
    def IS_CHANGED(cls, seed=0, deck_config="{}", positive_prompt="", negative_prompt="", target_socket="None", auto_quality=True, **kwargs):
        is_armed = False
        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) else deck_config
            curr = cfg.get("current", {}) if isinstance(cfg, dict) else {}
            gen = curr.get("generator_state", {}) if isinstance(curr, dict) else {}
            chip = curr.get("chip_state", {}) if isinstance(curr, dict) else {}
            is_armed = bool(gen.get("is_armed", False) and chip.get("generator_armed", False))
        except Exception:
            is_armed = False

        if is_armed:
            return float("nan")

        key_str = f"{seed}_{is_armed}_{target_socket}_{auto_quality}_{deck_config}_{positive_prompt}_{negative_prompt}"
        return hashlib.sha256(key_str.encode("utf-8")).hexdigest()

    def execute(self, model=None, clip=None, regional_lora=None, target_socket="None", positive_prompt="", negative_prompt="",
                deck_config="{}", auto_quality=True, seed=0, prompt=None, unique_id=None, **kwargs):

        if clip is None:
            raise ValueError("[SSG Lip Service Error] Execution halted: CLIP input cannot be unwired.")

        parsed_config = json.loads(deck_config) if deck_config and isinstance(deck_config, str) else (deck_config or {})
        if not isinstance(parsed_config, dict):
            parsed_config = {}
        current_payload = parsed_config.get("current", {})
        if not isinstance(current_payload, dict):
            current_payload = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=parsed_config)
        card_index = get_card_index()
        theme_catalog = get_theme_catalog()

        lane_model_info = SSG_BACKEND_BUS.get(lane, {}).get("model", {})
        lane_lora_info = SSG_BACKEND_BUS.get(lane, {}).get("loras", {})
        evicted_anchors = set(lane_lora_info.get("evicted_anchors", []))

        detected_cond_mode = detect_model_architecture(model, clip, bus_lane=lane)

        chip_state = current_payload.get("chip_state", {})
        regional_state = current_payload.get("regional_state", {})
        generator_state = current_payload.get("generator_state", {})
        quality_pills = current_payload.get("quality_pills", {})
        virtual_lora_cards = current_payload.get("virtual_lora_cards", {})

        symbiosis_active = True
        is_armed = bool(generator_state.get("is_armed", False) and chip_state.get("generator_armed", False))
        content_rating = chip_state.get("content_rating") or current_payload.get("content_rating") or "SFW Only"
        cast_pairing = chip_state.get("cast_pairing") or current_payload.get("cast_pairing") or "Auto/Any"
        lead_gender = chip_state.get("lead_gender") or current_payload.get("lead_gender") or chip_state.get("actor_gender") or "AUTO"
        raw_cast_size = str(
            generator_state.get("cast_size")
            or chip_state.get("cast_size")
            or current_payload.get("cast_size")
            or "AUTO"
        ).strip().upper()
        cast_size = raw_cast_size if raw_cast_size in ("AUTO", "1", "2", "3", "4", "5", "6") else "AUTO"
        if is_armed:
            lora_mute_overrides = (
                generator_state.get("active_lora_mute_map")
                or current_payload.get("lora_mute_overrides")
                or {}
            )
            if not isinstance(lora_mute_overrides, dict):
                lora_mute_overrides = {}
        else:
            # Guardrail: When Generator is IDLE (disarmed), AUTO cast mute maps must never
            # silence or override manually configured regional Character LoRAs.
            lora_mute_overrides = {}

        family_key = lane_model_info.get("family_key") or current_payload.get("upstream_family") or parsed_config.get("upstream_family") or "sdxl_base"
        model_spec = get_model_family_spec(family_key)
        supports_weights = allows_prompt_weighting(family_key)

        ui_dialect = str(current_payload.get("active_dialect") or "AUTO").strip()
        if ui_dialect and ui_dialect.upper() != "AUTO":
            ui_d_low = ui_dialect.lower()
            if "pony" in ui_d_low or "score" in ui_d_low:
                effective_dialect = "score_syntax"
            elif "booru" in ui_d_low:
                effective_dialect = "danbooru_tags"
            elif "natural" in ui_d_low:
                effective_dialect = "natural_prose"
            else:
                effective_dialect = "comma_tags"
        else:
            effective_dialect = str(lane_model_info.get("prompt_dialect") or model_spec.prompt_dialect or "natural_prose").lower()
        is_booru_mode = is_booru_dialect(effective_dialect)
        is_pony_mode = is_pony_dialect(effective_dialect)

        pos_pills_raw = [p for p in quality_pills.get("pos", []) if not p.startswith("vcard_")]
        if effective_dialect in ("natural_prose", "comma_tags"):
            pos_pills_raw = [p for p in pos_pills_raw if not p.lower().startswith("score_") and p.lower() not in ("masterpiece", "best quality")]
        elif effective_dialect == "score_syntax":
            if not any("score_9" in p.lower() for p in pos_pills_raw):
                pos_pills_raw = ["score_9", "score_8_up", "score_7_up"]
        elif effective_dialect == "danbooru_tags":
            pos_pills_raw = [p for p in pos_pills_raw if not p.lower().startswith("score_")]

        raw_user_positive = current_payload.get("positive_text") or positive_prompt or ""
        raw_user_negative = current_payload.get("negative_text") or negative_prompt or ""

        if evicted_anchors:
            for dead_tag in evicted_anchors:
                pattern = re.compile(rf"\b{re.escape(dead_tag)}\b,?\s*", re.IGNORECASE)
                raw_user_positive = pattern.sub("", raw_user_positive)
                raw_user_negative = pattern.sub("", raw_user_negative)

        regional_enabled = bool(regional_state.get("enabled", True))
        raw_manifest = regional_state.get("manifest", {})
        if not isinstance(raw_manifest, dict) or "boxes" not in raw_manifest:
            raw_manifest = {"count": len(regional_state.get("boxes", [])), "boxes": regional_state.get("boxes", [])}
        manifest = copy.deepcopy(raw_manifest)

        # Ingest active regional boxes from manifest without backend wipes
        all_boxes = manifest.get("boxes", []) if regional_enabled else []
        boxes = [_ensure_box_anchor_and_footprint(b) for b in all_boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]
        global_stage_prompt = str(manifest.get("global_prompt") or regional_state.get("global_prompt") or "").strip()
        global_dna_payload = None if len(boxes) > 0 else (manifest.get("global_dna_payload") or regional_state.get("global_dna_payload"))
        aspect_intent = regional_state.get("aspect_ratio", "1:1")

        lora_tokens_by_box = {i: [] for i in range(7)}
        box_tokens = {i: [] for i in range(7)}
        regional_style_parts = []
        macro_intent_by_box = {i: [] for i in range(7)}
        explicit_locked_sections = {i: set() for i in range(7)}
        box_has_dna = {i: False for i in range(7)}

        # Load saved Build-a-Bae profiles upfront so gender resolution can inspect them
        saved_dna_chars = load_saved_dna_characters()
        rng = random.Random(seed)

        # ── 1. HARDWARE SLOT-TO-BOX HARDWIRING FOR REGIONAL LORAS ──
        # Check both physical node input (regional_lora) AND wireless bus (lane_lora_info)
        regional_items_raw = []
        if regional_lora and isinstance(regional_lora, dict):
            regional_items_raw = list(regional_lora.get("loras", []))
        if not regional_items_raw and lane_lora_info:
            regional_items_raw = list(lane_lora_info.get("regional_stack", []))
        regional_items_raw = [
            dict(item, _from_regional_stack=True)
            for item in regional_items_raw
            if isinstance(item, dict) and _is_character_lora_item(item, from_regional=True)
        ]

        global_stack_raw = list(lane_lora_info.get("stack", []) or []) if isinstance(lane_lora_info, dict) else []
        global_char_loras = [item for item in global_stack_raw if _is_character_lora_item(item, from_regional=False)]
        has_global_char_lora_only = (len(regional_items_raw) == 0 and len(global_char_loras) > 0)

        # Respect generator mute overrides (when loaded Character LoRAs exceed rolled N)
        regional_items = [
            item for item in regional_items_raw
            if not (
                (item.get("id") and lora_mute_overrides.get(item.get("id"), False))
                or lora_mute_overrides.get(item.get("name"), False)
            )
        ]

        # Hetero Mode 3-LoRA Same-Sex Cap: cap same-sex Character LoRAs at 3 max when ARMED
        hetero_kept_same_sex = 0
        if is_armed and cast_pairing == "Hetero" and regional_items:
            regional_items, hetero_kept_same_sex = _cap_hetero_same_sex_loras(regional_items, max_same_sex=3)

        # Detect whether incoming boxes are purely generator auto-spawned (no manual geometry, user text, or manual actor)
        boxes_are_auto_spawned = bool(boxes) and all(
            bool(b.get("is_auto_actor") or b.get("is_auto_cast"))
            and not bool(b.get("is_manual_geometry"))
            and not str(b.get("user_prompt") or "").strip()
            for b in boxes
        )

        # Headless / Per-Seed Batch Parity: when ARMED with empty or purely auto-spawned boxes,
        # re-roll cast count fresh on every seed (Solo -> Global Box 0; N >= 2 -> Regional Boxes 1..N).
        # Global Stack Character LoRA Guard: if a Character LoRA sits in Global Stack with 0 Regional
        # Character LoRAs, lock to Solo (1G / Global Box 0) so multi-box regions are never spawned over it.
        # Manual Global Build-a-Bae DNA Lock: mirror the same Solo (1G / Global Box 0) lock when the user
        # explicitly selected a DNA character on Box 0.
        is_auto_global_actor = bool(
            manifest.get("is_auto_global_actor", False)
            or regional_state.get("is_auto_global_actor", False)
        )
        raw_global_actor = str(
            manifest.get("global_actor") or regional_state.get("global_actor") or "none"
        ).strip()
        has_manual_global_dna = bool(
            not has_global_char_lora_only
            and not is_auto_global_actor
            and (isinstance(global_dna_payload, dict) or raw_global_actor.startswith("dna:"))
        )

        is_distilled_active = _is_distilled_model(family_key, model_spec)
        auto_rolled_global_actor = None
        auto_cast_eligible = bool(is_armed and (has_global_char_lora_only or has_manual_global_dna or len(boxes) == 0 or boxes_are_auto_spawned))
        safe_cast_info = None
        if auto_cast_eligible:
            # Defer _compute_max_safe_cast_count until AFTER Section 4 rolls the final aspect ratio
            # (16:9, 21:9, etc.) so landscape framing is never prematurely capped by the 1:1 default.
            active_regional_pool = regional_items if (cast_pairing == "Hetero") else regional_items_raw
            if has_global_char_lora_only or has_manual_global_dna:
                auto_n = 1
            elif cast_size == "AUTO" and is_distilled_active:
                rolled_auto_n = 1 if rng.random() < 0.45 else 2
                auto_n = min(2, max(rolled_auto_n, min(2, len(active_regional_pool))))
                if cast_pairing == "Hetero" and hetero_kept_same_sex > 0:
                    auto_n = max(auto_n, min(2, hetero_kept_same_sex + 1))
            elif boxes_are_auto_spawned and len(boxes) >= 2:
                auto_n = len(boxes)
            elif cast_size == "AUTO":
                rolled_auto_n = _roll_weighted_auto_cast(rng)
                auto_n = max(rolled_auto_n, min(6, len(active_regional_pool)))
                if cast_pairing == "Hetero" and hetero_kept_same_sex > 0:
                    auto_n = max(auto_n, min(6, hetero_kept_same_sex + 1))
            else:
                auto_n = max(1, min(6, int(cast_size)))
            if len(active_regional_pool) > auto_n:
                regional_items = rng.sample(active_regional_pool, auto_n)
            else:
                regional_items = list(active_regional_pool)

            if auto_n == 1:
                boxes = []
                manifest["boxes"] = []
                manifest["count"] = 0
                global_dna_payload = None if has_global_char_lora_only else (manifest.get("global_dna_payload") or regional_state.get("global_dna_payload"))
                if regional_items or has_global_char_lora_only:
                    auto_rolled_global_actor = "none"
                    manifest["is_auto_global_actor"] = False
                    if has_global_char_lora_only:
                        manifest["global_dna_payload"] = None
                elif has_manual_global_dna:
                    auto_rolled_global_actor = raw_global_actor if raw_global_actor.startswith("dna:") else "dna:custom"
                    manifest["is_auto_global_actor"] = False
                else:
                    if cast_pairing in ("Yuri", "Futa"):
                        solo_g = "female"
                    elif cast_pairing == "BL":
                        solo_g = "male"
                    else:
                        solo_g = "female" if rng.choice([True, False]) else "male"
                    eligible_dna = []
                    for d in saved_dna_chars:
                        d_sex = str((d.get("dna") or {}).get("biological_sex") or "").strip().lower()
                        if not d_sex:
                            if cast_pairing == "Auto/Any":
                                eligible_dna.append(d)
                        elif (solo_g == "female" and d_sex in ("female", "girl", "woman")) or (solo_g == "male" and d_sex in ("male", "boy", "man")):
                            eligible_dna.append(d)
                    if eligible_dna:
                        chosen_d = rng.choice(eligible_dna)
                        auto_rolled_global_actor = f"dna:{chosen_d.get('id') or chosen_d.get('name')}"
                    else:
                        auto_rolled_global_actor = "stunt_male" if solo_g == "male" else "stunt_female"
                    global_dna_payload = None
                    manifest["global_dna_payload"] = None
                    manifest["is_auto_global_actor"] = True
                manifest["global_actor"] = auto_rolled_global_actor
            else:
                global_dna_payload = None
                manifest["global_actor"] = "none"
                manifest["is_auto_global_actor"] = False
                if not (boxes_are_auto_spawned and len(boxes) == auto_n):
                    boxes = []
                    preset_coords = DEFAULT_LAYOUT_PRESETS.get(auto_n, DEFAULT_LAYOUT_PRESETS[2])
                    default_planes = _get_default_depth_planes_for_count(auto_n)
                    for idx in range(auto_n):
                        bid = idx + 1
                        plane = default_planes[idx] if idx < len(default_planes) else "FG"
                        boxes.append({
                            "id": bid,
                            "label": chr(64 + bid),
                            "anchor_xy": migrate_box_to_anchor_xy(preset_coords[idx]),
                            "coords": list(preset_coords[idx]),
                            "feather": 24,
                            "inverted": False,
                            "depth": plane,
                            "plane": plane,
                            "z_index": DEPTH_TO_ZINDEX.get(plane, 1),
                            "depth_cue": _resolve_perspective_depth_cue(plane, is_booru=is_booru_mode),
                            "position": "AUTO",
                            "actor": "auto",
                            "dna_payload": None,
                            "prompt": "",
                            "user_prompt": "",
                            "is_manual_geometry": False,
                            "is_auto_actor": True,
                            "is_auto_cast": True
                        })
                manifest["boxes"] = boxes
                manifest["count"] = len(boxes)

        regional_lora_map = {}
        used_regional_lora_ids = set()
        for b in boxes:
            box_id = int(b.get("id", 0))
            matched_lora = None

            # 1. Check physical wire / bus stack
            for r_item in regional_items:
                if id(r_item) not in used_regional_lora_ids and int(r_item.get("target_box", 0)) == box_id:
                    matched_lora = r_item
                    break

            if matched_lora is None and (1 <= box_id <= len(regional_items)):
                cand_item = regional_items[box_id - 1]
                if id(cand_item) not in used_regional_lora_ids:
                    matched_lora = cand_item
                else:
                    matched_lora = next((r_item for r_item in regional_items if id(r_item) not in used_regional_lora_ids), None)

            # 2. Defensive Fallback: Ingest directly from UI virtual LoRA cards if bus lagged
            if matched_lora is None and virtual_lora_cards:
                selections = chip_state.get("selections", [])
                for s_item in selections:
                    if not isinstance(s_item, dict):
                        continue
                    cid = str(s_item.get("card_id", ""))
                    target_b = int(s_item.get("target_box", 0))
                    if target_b == box_id and cid.startswith("card_lora_") and cid.endswith("_anchor"):
                        v_card = virtual_lora_cards.get(cid, {})
                        lora_file = v_card.get("_lora_file") or v_card.get("label", "").replace("★ ", "")
                        lora_stem = os.path.splitext(os.path.basename(lora_file))[0] if lora_file else ""
                        if lora_file and not lora_mute_overrides.get(lora_stem, False):
                            matched_lora = {
                                "name": lora_stem,
                                "file": lora_file,
                                "model_weight": 1.0,
                                "clip_weight": 1.0,
                                "primary_anchor": v_card.get("tokens", {}).get("natural", ""),
                                "triggers": [v_card.get("tokens", {}).get("natural", "")]
                            }
                            break

            if matched_lora:
                regional_lora_map[box_id] = matched_lora
                used_regional_lora_ids.add(id(matched_lora))

        # Identify Global Slot 0 LoRA
        global_lora_payload = None
        if regional_items:
            claimed_ids = set(id(item) for item in regional_lora_map.values())
            global_lora_payload = next((item for item in regional_items if id(item) not in claimed_ids), None)
        if global_lora_payload is None and global_char_loras:
            global_lora_payload = global_char_loras[0]

        if len(boxes) == 0 and global_char_loras:
            global_dna_payload = None
            manifest["global_dna_payload"] = None
            manifest["global_actor"] = "none"

        global_actor_intent = "none" if (len(boxes) > 0 or bool(global_char_loras)) else str(manifest.get("global_actor") or regional_state.get("global_actor") or "none").strip()

        # Resolve genders with full awareness of LoRA provenance, DNA character sex, and stunt doubles
        box_gender_assignments = _resolve_pairing_genders(
            boxes,
            pairing_mode=cast_pairing,
            regional_lora_map=regional_lora_map,
            global_lora_payload=global_lora_payload,
            global_actor=global_actor_intent,
            saved_dna_chars=saved_dna_chars,
            rng=rng,
            global_dna_payload=global_dna_payload
        )

        # Actor Priority Waterfall (Priority 2 DNA -> Priority 3 Stunt) for unfilled ARMED auto-actor boxes
        if is_armed and boxes:
            used_dna_ids = set()
            for bx in boxes:
                a_val = str(bx.get("actor", "")).strip()
                if a_val.startswith("dna:"):
                    used_dna_ids.add(a_val.replace("dna:", "").strip().lower())
            for bx in boxes:
                bid = int(bx.get("id", 0))
                if bid in regional_lora_map:
                    continue
                a_val = str(bx.get("actor", "none")).strip()
                explicit_p = str(bx.get("user_prompt") if "user_prompt" in bx else bx.get("prompt", "")).strip()
                if a_val not in ("auto", "none", "") or explicit_p or bx.get("dna_payload"):
                    continue
                target_g = box_gender_assignments.get(bid, "female")
                eligible_dna = []
                for d in saved_dna_chars:
                    d_id = str(d.get("id", "")).lower()
                    d_name = str(d.get("name", "")).lower()
                    if d_id in used_dna_ids or d_name in used_dna_ids:
                        continue
                    d_sex = str((d.get("dna") or {}).get("biological_sex") or "").strip().lower()
                    if not d_sex:
                        if cast_pairing == "Auto/Any":
                            eligible_dna.append(d)
                    elif (target_g == "female" and d_sex in ("female", "girl", "woman")) or (target_g == "male" and d_sex in ("male", "boy", "man")):
                        eligible_dna.append(d)
                if eligible_dna:
                    chosen_d = rng.choice(eligible_dna)
                    used_dna_ids.add(str(chosen_d.get("id", "")).lower())
                    used_dna_ids.add(str(chosen_d.get("name", "")).lower())
                    bx["actor"] = f"dna:{chosen_d.get('id') or chosen_d.get('name')}"
                else:
                    bx["actor"] = "stunt_male" if target_g == "male" else "stunt_female"

        # ── 2. Ingest Explicit Chip Selections ──
        selections = chip_state.get("selections", [])
        locked_lens_label = ""
        locked_framing_card = None
        locked_shot_framing_card = None
        locked_vantage_label = ""
        active_global_pillars = {}
        active_vantage_has_focal_length = False
        for item in selections:
            if not isinstance(item, dict):
                continue
            cid = str(item.get("card_id", ""))
            if cid.startswith("vcard_") or cid in ("lens_none", "shot_auto"):
                continue

            target_box = int(item.get("target_box", 0))
            if target_box not in range(7):
                target_box = 0

            is_user_locked = bool(item.get("locked", False) or item.get("manual", False) or not is_armed)
            tok, card_dict = None, None
            entry = card_index.get(cid)
            is_lora_card = cid.startswith("card_lora_")
            sec_id_lower = ""

            if entry:
                sec_id_lower = str(entry.get("section_id", "") or entry.get("_parent_section", "")).lower()
                if target_box == 0 and sec_id_lower in GLOBAL_CANVAS_PILLAR_SECTIONS:
                    if not is_user_locked or sec_id_lower in active_global_pillars:
                        continue
                if is_user_locked and sec_id_lower:
                    explicit_locked_sections[target_box].add(sec_id_lower)
                    if target_box == 0 and sec_id_lower == "lens_aperture" and not locked_lens_label:
                        locked_lens_label = str(entry.get("label") or "")
                    if target_box == 0 and sec_id_lower == "framing_ratios":
                        if locked_framing_card is None:
                            locked_framing_card = entry
                        ar_val = str(entry.get("aspect_ratio") or "").strip()
                        if ar_val:
                            aspect_intent = ar_val
                        active_global_pillars["framing_ratios"] = cid
                        continue  # Aspect Ratio is pure canvas geometry — zero prompt tokens emitted
                    if target_box == 0 and sec_id_lower == "shot_framing" and locked_shot_framing_card is None:
                        locked_shot_framing_card = entry
                    if target_box == 0 and sec_id_lower == "vantage_composition":
                        if not locked_vantage_label:
                            locked_vantage_label = str(entry.get("label") or "")
                        v_active_blob = _card_search_blob(entry)
                        if _FOCAL_LENGTH_RE.search(v_active_blob):
                            active_vantage_has_focal_length = True
                if not is_micro_chip(cid):
                    card_dict = entry
                    tok = extract_card_token(card_dict, dialect=effective_dialect)
            elif cid in LENS_FALLBACK_BY_ID:
                sec_id_lower = "lens_aperture"
                if target_box == 0 and (not is_user_locked or sec_id_lower in active_global_pillars):
                    continue
                if is_user_locked:
                    explicit_locked_sections[target_box].add("lens_aperture")
                    if target_box == 0 and not locked_lens_label:
                        locked_lens_label = str(LENS_FALLBACK_BY_ID[cid].get("label") or "")
                card_dict = LENS_FALLBACK_BY_ID[cid]
                tok = extract_card_token(card_dict, dialect=effective_dialect)
            elif is_lora_card:
                card_dict = virtual_lora_cards.get(cid)
                if card_dict:
                    tok = extract_card_token(card_dict, dialect=effective_dialect)

            if not tok:
                raw_item_tok = item.get("token")
                if raw_item_tok and isinstance(raw_item_tok, str) and raw_item_tok.strip():
                    clean_tok = _strip_ratio_tags(raw_item_tok)
                    tok = clean_tok if (clean_tok and not clean_tok.startswith("vcard_")) else None
            else:
                tok = _strip_ratio_tags(tok)

            if not tok:
                continue

            if is_lora_card:
                if target_box in lora_tokens_by_box:
                    lora_tokens_by_box[target_box].append(tok)
                continue
            elif is_user_locked:
                if target_box == 0 and sec_id_lower in GLOBAL_CANVAS_PILLAR_SECTIONS:
                    active_global_pillars[sec_id_lower] = cid
                    if sec_id_lower == "base_mediums":
                        regional_style_parts.append(tok)
                box_tokens[target_box].append(tok)

            if card_dict and card_dict.get("catfish_intent"):
                macro_intent_by_box[target_box].append(card_dict["catfish_intent"])

        # ── 2B. Standalone / Direct Widget Fallback for Lens & Aperture ──
        raw_lens_widget = str(current_payload.get("lens_aperture") or kwargs.get("lens_aperture") or "").strip()
        if (
            not is_armed
            and raw_lens_widget
            and raw_lens_widget.lower() not in ("none", "lens_none")
            and "lens_aperture" not in active_global_pillars
            and not any("lens" in s for s in explicit_locked_sections[0])
        ):
            lens_card = card_index.get(raw_lens_widget) or LENS_FALLBACK_BY_ID.get(raw_lens_widget) or LENS_FALLBACK_BY_LABEL.get(raw_lens_widget.lower())
            if lens_card is None:
                for c_entry in card_index.values():
                    if str(c_entry.get("label", "")).strip().lower() == raw_lens_widget.lower():
                        lens_card = c_entry
                        break
            if lens_card:
                lens_tok = _strip_ratio_tags(extract_card_token(lens_card, dialect=effective_dialect))
                if lens_tok:
                    box_tokens[0].append(lens_tok)
                    explicit_locked_sections[0].add("lens_aperture")
                    active_global_pillars["lens_aperture"] = str(lens_card.get("card_id") or raw_lens_widget)

        # ── 2C. Standalone / Direct Widget Fallback for Shot Framing / Crop ──
        raw_shot_widget = str(current_payload.get("shot_framing") or kwargs.get("shot_framing") or "").strip()
        if (
            not is_armed
            and raw_shot_widget
            and raw_shot_widget.lower() not in ("none", "auto", "shot_auto", "auto / none", "auto / none (let puppeteer decide)")
            and "shot_framing" not in active_global_pillars
            and "shot_framing" not in explicit_locked_sections[0]
        ):
            shot_card = card_index.get(raw_shot_widget)
            if shot_card is None:
                for c_entry in card_index.values():
                    if str(c_entry.get("section_id", "") or c_entry.get("_parent_section", "")).lower() != "shot_framing":
                        continue
                    if str(c_entry.get("label", "")).strip().lower() == raw_shot_widget.lower():
                        shot_card = c_entry
                        break
            if shot_card:
                shot_tok = _strip_ratio_tags(extract_card_token(shot_card, dialect=effective_dialect))
                if shot_tok:
                    box_tokens[0].append(shot_tok)
                    explicit_locked_sections[0].add("shot_framing")
                    active_global_pillars["shot_framing"] = str(shot_card.get("card_id") or raw_shot_widget)
                    locked_shot_framing_card = shot_card

        # ── 3. Ingest Base Medium ──
        locked_sections = set(generator_state.get("locked_sections", []) or [])
        excluded_cards = set(str(x) for x in (generator_state.get("excluded_cards", []) or []) if x)
        armed_candidate_pools = chip_state.get("armed_candidate_pools", {})
        if not isinstance(armed_candidate_pools, dict):
            armed_candidate_pools = {}
        customized_armed_pools = set(chip_state.get("customized_armed_pools", []) or [])

        # Resolve per-slot style locks (`Match Scene` vs `2D / Anime Slot`)
        raw_slot_style_map = (
            current_payload.get("slot_style_map")
            or regional_state.get("slot_style_map")
            or manifest.get("slot_style_map")
            or {}
        )
        slot_style_map = {}
        for bx in boxes:
            bid = int(bx.get("id", 0))
            raw_st = (
                bx.get("slot_style")
                or (raw_slot_style_map.get(bid) if isinstance(raw_slot_style_map, dict) else None)
                or (raw_slot_style_map.get(str(bid)) if isinstance(raw_slot_style_map, dict) else None)
                or SLOT_STYLE_MATCH_SCENE
            )
            norm_st = _normalize_slot_style(raw_st)
            bx["slot_style"] = norm_st
            slot_style_map[bid] = norm_st
        has_2d_in_photo_mode = any(v == SLOT_STYLE_2D_ANIME for v in slot_style_map.values())

        chosen_mid = active_global_pillars.get("base_mediums")
        if has_2d_in_photo_mode:
            # Intentional 2D-in-Photo Mode: force Global Pass 1 to Photorealism so the room
            # and photoreal co-stars stay realistic while 2D slots render cel-shaded inside tight masks.
            prev_mid = active_global_pillars.get("base_mediums")
            if prev_mid and prev_mid != "medium_photorealistic":
                prev_card = card_index.get(prev_mid)
                if prev_card:
                    prev_tok = _strip_ratio_tags(extract_card_token(prev_card, dialect=effective_dialect))
                    if prev_tok:
                        box_tokens[0] = [t for t in box_tokens[0] if t != prev_tok]
                        regional_style_parts = [t for t in regional_style_parts if t != prev_tok]
            active_global_pillars.pop("base_mediums", None)
            chosen_mid = "medium_photorealistic"
        elif not chosen_mid and is_armed and "base_mediums" not in locked_sections:
            armed_mediums = [m for m in chip_state.get("armed_medium_pool", []) if m and str(m).strip() != "None"]
            is_default_all_mediums = (
                "base_mediums" not in customized_armed_pools
                and (not armed_mediums or set(ALL_BASE_MEDIUMS).issubset(set(armed_mediums)))
            )
            use_weighted_roll = bool(
                chip_state.get("weighted_medium_roll")
                or lane == 99
                or is_default_all_mediums
            )
            if "base_mediums" in customized_armed_pools and not armed_mediums:
                chosen_mid = None  # Explicitly cleared to empty
            elif use_weighted_roll and ("base_mediums" not in customized_armed_pools or chip_state.get("weighted_medium_roll")):
                active_model_name = str(
                    lane_model_info.get("model_name")
                    or current_payload.get("model_name")
                    or parsed_config.get("model_name")
                    or ""
                ).strip()
                active_model_stem = str(
                    lane_model_info.get("banner_text")
                    or current_payload.get("model_stem")
                    or parsed_config.get("model_stem")
                    or ""
                ).strip()
                active_sidecar_meta = (
                    lane_model_info.get("sidecar_metadata")
                    or current_payload.get("model_metadata")
                    or parsed_config.get("model_metadata")
                )
                if not isinstance(active_sidecar_meta, dict) and active_model_name and active_model_name != "None":
                    active_sidecar_meta = _load_active_model_sidecar_meta(active_model_name)
                pool_for_roll = armed_mediums if armed_mediums else list(ALL_BASE_MEDIUMS)
                chosen_mid = _roll_weighted_base_medium(
                    rng,
                    candidates=pool_for_roll,
                    family_key=family_key,
                    model_name=active_model_name,
                    model_stem=active_model_stem,
                    sidecar_meta=active_sidecar_meta,
                )
            elif armed_mediums:
                chosen_mid = rng.choice(armed_mediums)
            else:
                chosen_mid = "medium_anime_illustrated" if is_booru_mode else "medium_photorealistic"
        elif not chosen_mid and not is_armed:
            raw_idle_mid = chip_state.get("idle_selected_medium")
            chosen_mid = raw_idle_mid if raw_idle_mid and str(raw_idle_mid).strip() != "None" else None

        if chosen_mid and chosen_mid != "None":
            m_card = card_index.get(chosen_mid)
            if "base_mediums" not in active_global_pillars:
                active_global_pillars["base_mediums"] = chosen_mid
                if m_card:
                    m_tok = _strip_ratio_tags(extract_card_token(m_card, dialect=effective_dialect))
                    if m_tok:
                        box_tokens[0].append(m_tok)
                        regional_style_parts.append(m_tok)
                elif has_2d_in_photo_mode and chosen_mid == "medium_photorealistic":
                    fallback_photo_tok = (
                        "photorealistic, realistic, raw photo, natural lighting"
                        if is_booru_mode
                        else "photorealistic raw photograph, authentic natural lighting, realistic textures"
                    )
                    box_tokens[0].append(fallback_photo_tok)
                    regional_style_parts.append(fallback_photo_tok)

        rolled_theme_id = ""
        rolled_theme_label = ""
        rolled_env_id = ""
        rolled_env_text = ""
        rolled_env_sublocation = ""
        active_env_tags = None
        rolled_linked_props = {}
        pre_rolled_env = None
        rolled_light_text = ""
        rolled_framing_label = str(locked_framing_card.get("label") or "") if isinstance(locked_framing_card, dict) else ""
        rolled_shot_framing_label = str(locked_shot_framing_card.get("label") or "") if isinstance(locked_shot_framing_card, dict) else ""
        rolled_vantage_label = locked_vantage_label
        rolled_lens_label = locked_lens_label
        lane_ip_adapter_info = SSG_BACKEND_BUS.get(lane, {}).get("ip_adapter", {})
        copycat_bus_active = bool(isinstance(lane_ip_adapter_info, dict) and lane_ip_adapter_info.get("is_active"))
        is_harmony_mode = str(generator_state.get("mode") or "harmony").strip().lower() == "harmony"
        rolled_framing_is_tight = False
        rolled_framing_card = None
        rolled_shot_framing_card = locked_shot_framing_card
        rolled_framing_token = ""
        framing_pool = []
        shot_framing_pool = []
        selected_scenario = None
        rolled_theme = None
        unlock_all_ratios = False
        is_sequential_walk = False
        sequential_walk_index = None
        sequential_selected_scenario = None
        sequential_cast_n = None
        resolved_cast_n = len(boxes)
        if cast_size.isdigit():
            resolved_cast_n = max(resolved_cast_n, int(cast_size))
        is_interactive_duo = False
        ambient_cast_active = False
        decks = get_wildcard_decks() if is_armed else []

        # ── 4. Procedural Theme Rolling & DNA Prioritization (When ARMED) ──
        if is_armed:
            _theme_canvas_state = roll_procedural_theme_and_canvas(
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
            rolled_theme = _theme_canvas_state["rolled_theme"]
            unlock_all_ratios = _theme_canvas_state["unlock_all_ratios"]
            is_sequential_walk = _theme_canvas_state["is_sequential_walk"]
            sequential_walk_index = _theme_canvas_state["sequential_walk_index"]
            sequential_selected_scenario = _theme_canvas_state["sequential_selected_scenario"]
            sequential_cast_n = _theme_canvas_state["sequential_cast_n"]
            pre_rolled_env = _theme_canvas_state["pre_rolled_env"]
            rolled_env_id = _theme_canvas_state["rolled_env_id"]
            rolled_env_text = _theme_canvas_state["rolled_env_text"]
            rolled_env_sublocation = _theme_canvas_state["rolled_env_sublocation"]
            active_env_tags = _theme_canvas_state.get("active_env_tags")
            framing_pool = _theme_canvas_state["framing_pool"]
            shot_framing_pool = _theme_canvas_state["shot_framing_pool"]
            rolled_framing_card = _theme_canvas_state["rolled_framing_card"]
            rolled_framing_label = _theme_canvas_state["rolled_framing_label"]
            rolled_shot_framing_card = _theme_canvas_state["rolled_shot_framing_card"]
            rolled_shot_framing_label = _theme_canvas_state["rolled_shot_framing_label"]
            rolled_framing_token = _theme_canvas_state["rolled_framing_token"]
            rolled_framing_is_tight = _theme_canvas_state["rolled_framing_is_tight"]
            rolled_vantage_label = _theme_canvas_state["rolled_vantage_label"]
            rolled_lens_label = _theme_canvas_state["rolled_lens_label"]
            aspect_intent = _theme_canvas_state["aspect_intent"]
            boxes = _theme_canvas_state["boxes"]
            regional_items = _theme_canvas_state["regional_items"]
            regional_lora_map = _theme_canvas_state["regional_lora_map"]
            global_lora_payload = _theme_canvas_state["global_lora_payload"]
            global_dna_payload = _theme_canvas_state["global_dna_payload"]
            global_actor_intent = _theme_canvas_state["global_actor_intent"]
            box_gender_assignments = _theme_canvas_state["box_gender_assignments"]
            resolved_cast_n = _theme_canvas_state["resolved_cast_n"]
            safe_cast_info = _theme_canvas_state["safe_cast_info"]

        target_boxes = [int(b.get("id", 0)) for b in boxes if int(b.get("id", 0)) in range(1, 7)] or [0]
        active_regions = [b for b in target_boxes if b != 0]
        if len(boxes) == 0 and global_char_loras:
            global_dna_payload = None
            global_actor_intent = "none"
        else:
            global_actor_intent = "none" if len(boxes) > 0 else str(manifest.get("global_actor") or regional_state.get("global_actor") or "none").strip()

        # If ANY character LoRA is active on the bus, Global Box 0 has a character!
        has_any_lora = bool(regional_items or global_char_loras or lora_tokens_by_box[0])
        has_global_lora = has_any_lora if len(boxes) == 0 else bool(lora_tokens_by_box[0] or any(int(r.get("target_box", 0)) == 0 for r in regional_items))

        if len(boxes) == 0 and global_lora_payload:
            g_anchor = str(global_lora_payload.get("primary_anchor") or "").strip()
            if not g_anchor:
                g_anchor = _derive_fallback_anchor_from_lora(global_lora_payload)
            existing_g = " ".join(lora_tokens_by_box[0] + [raw_user_positive, global_stage_prompt]).lower()
            if g_anchor and g_anchor.lower() not in existing_g:
                lora_tokens_by_box[0].insert(0, g_anchor)
            existing_g = " ".join(lora_tokens_by_box[0] + [raw_user_positive, global_stage_prompt]).lower()
            if not re.search(r"\b(1girl|1boy)\b", existing_g):
                g_prov = global_lora_payload.get("provenance") if isinstance(global_lora_payload.get("provenance"), dict) else {}
                g_prov_gender = str(g_prov.get("gender") or "unknown").strip().lower()
                g_assigned = box_gender_assignments.get(0)
                if g_prov_gender in ("female", "male"):
                    eff_g0 = g_prov_gender
                elif g_assigned in ("female", "male"):
                    eff_g0 = g_assigned
                elif str(cast_pairing or "").strip() == "BL":
                    eff_g0 = "male"
                elif str(cast_pairing or "").strip() in ("Yuri", "Futa"):
                    eff_g0 = "female"
                else:
                    eff_g0 = "unknown"
                if eff_g0 == "male":
                    g_subj_tag = "1boy"
                elif eff_g0 == "female":
                    g_subj_tag = "1girl"
                else:
                    g_subj_tag = ""
                if g_subj_tag:
                    ins_g = 1 if (lora_tokens_by_box[0] and g_anchor and lora_tokens_by_box[0][0] == g_anchor) else 0
                    lora_tokens_by_box[0].insert(ins_g, g_subj_tag)
            g_sel_trigs = global_lora_payload.get("selected_triggers")
            if isinstance(g_sel_trigs, list):
                existing_g_toks = {t.strip().lower() for t in lora_tokens_by_box[0] if isinstance(t, str) and t.strip()}
                existing_g_blob = " ".join(lora_tokens_by_box[0] + [raw_user_positive, global_stage_prompt]).lower()
                for st in g_sel_trigs:
                    st_clean = str(st or "").strip()
                    if not st_clean:
                        continue
                    st_low = st_clean.lower()
                    if st_low != g_anchor.lower() and mod_lora._is_attire_or_accessory_tag(st_clean):
                        continue
                    if st_low in existing_g_toks or re.search(rf"(?<![\w-]){re.escape(st_low)}(?![\w-])", existing_g_blob):
                        continue
                    lora_tokens_by_box[0].append(st_clean)
                    existing_g_toks.add(st_low)
                    existing_g_blob = f"{existing_g_blob} {st_low}"

        # ── 4A. Resolve Manual Actors Across Boxes (Always Active, Even When IDLE) ──
        dna_neg_tokens = []
        for b_idx in target_boxes:
            if b_idx == 0 and len(boxes) > 0:
                continue

            box_obj = next((bx for bx in boxes if int(bx.get("id", 0)) == b_idx), None)
            has_box_lora = (b_idx in regional_lora_map or str(b_idx) in regional_lora_map) if b_idx != 0 else has_global_lora
            chosen_actor = global_actor_intent if b_idx == 0 else str(box_obj.get("actor", "none") if box_obj else "none").strip()
            box_dna_payload = global_dna_payload if b_idx == 0 else (box_obj.get("dna_payload") if box_obj else None)
            has_inline_dna = isinstance(box_dna_payload, dict) and isinstance(box_dna_payload.get("compiled_dialects"), dict)

            # Check if the box already has a defined character identity
            explicit_p = str(box_obj.get("user_prompt") if box_obj and "user_prompt" in box_obj else (box_obj.get("prompt", "") if box_obj else "")).strip()
            has_user_text = bool(explicit_p and not explicit_p.startswith("vcard_"))
            has_dna = bool(box_has_dna.get(b_idx, False) or has_inline_dna or chosen_actor.startswith("dna:"))
            has_character_identity = has_box_lora or has_dna or has_user_text

            if chosen_actor == "female":
                box_gender_assignments[b_idx] = "female"
                if not has_character_identity:
                    f_tok = ("1girl, beautiful face, soft features, smooth skin, expressive eyes" if len(boxes) > 1 else "1girl, solo, beautiful face, soft features, smooth skin, expressive eyes") if is_booru_mode else "a young woman with smooth skin, soft facial features, and expressive eyes"
                    box_tokens[b_idx].insert(0, f_tok)
            elif chosen_actor == "male":
                box_gender_assignments[b_idx] = "male"
                if not has_character_identity:
                    m_tok = ("1boy, handsome male, clean smooth face, short styled hair" if len(boxes) > 1 else "1boy, solo, handsome male, clean smooth face, short styled hair") if is_booru_mode else "a young man with clean smooth skin, neat hair, and a friendly expression"
                    box_tokens[b_idx].insert(0, m_tok)
            elif chosen_actor in ("stunt_female", "stunt_male"):
                assigned_g = "female" if chosen_actor == "stunt_female" else "male"
                box_gender_assignments[b_idx] = assigned_g
                if b_idx == 0 and len(boxes) == 0 and not has_character_identity:
                    stunt_tok = STUNT_DOUBLES[chosen_actor]["booru_solo" if is_booru_mode else "prose"]
                    if stunt_tok:
                        box_tokens[0].append(stunt_tok)
            elif chosen_actor == "auto" and b_idx == 0 and len(boxes) == 0:
                if not has_character_identity:
                    auto_stunt_key = "stunt_male" if box_gender_assignments.get(0, "female") == "male" else "stunt_female"
                    stunt_tok = STUNT_DOUBLES[auto_stunt_key]["booru_solo" if is_booru_mode else "prose"]
                    if stunt_tok:
                        box_tokens[0].append(stunt_tok)
            elif has_inline_dna or chosen_actor.startswith("dna:"):
                dna_tok = ""
                dna_neg = ""
                if has_inline_dna:
                    dna_tok = _extract_dna_dialect_token(box_dna_payload, effective_dialect=effective_dialect, is_negative=False)
                    dna_neg = _extract_dna_dialect_token(box_dna_payload, effective_dialect=effective_dialect, is_negative=True)
                if not dna_tok and chosen_actor.startswith("dna:"):
                    target_dna_name = chosen_actor.replace("dna:", "").strip().lower()
                    matched_dna = next(
                        (d for d in saved_dna_chars if d.get("name", "").lower() == target_dna_name or d.get("id", "").lower() == target_dna_name),
                        None
                    )
                    if matched_dna:
                        dna_tok = _extract_dna_dialect_token(matched_dna, effective_dialect=effective_dialect, is_negative=False)
                        dna_neg = _extract_dna_dialect_token(matched_dna, effective_dialect=effective_dialect, is_negative=True)
                if dna_tok:
                    # Avoid duplicating if manual user_prompt already contains exact same text
                    manual_compare = (raw_user_positive if b_idx == 0 else explicit_p).strip().lower()
                    if dna_tok.lower() not in manual_compare:
                        box_tokens[b_idx].insert(0, dna_tok)
                    box_has_dna[b_idx] = True
                if dna_neg:
                    dna_neg_tokens.append(dna_neg)

        pose_tokens_by_box = {i: [] for i in range(7)}
        wardrobe_tokens_by_box = {i: [] for i in range(7)}
        prop_tokens_by_box = {i: [] for i in range(7)}

        # ── 4B. Procedural Themes, Scenarios, Poses & Wardrobe (STRICTLY WHEN ARMED) ──
        if is_armed:
            if rolled_theme:
                _scene_state = roll_theme_scene_and_wardrobe(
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
                    avoid_contact_poses=bool(generator_state.get("avoid_contact_poses", False)),
                    theme_catalog=theme_catalog,
                    content_rating=content_rating,
                    cast_pairing=cast_pairing,
                    chip_state=chip_state,
                    chaos=bool(generator_state.get("chaos") or chip_state.get("chaos") or chip_state.get("theme_chaos")),
                    rolled_shot_framing_label=rolled_shot_framing_label,
                )
                rolled_theme_id = _scene_state["rolled_theme_id"]
                rolled_theme_label = _scene_state["rolled_theme_label"]
                rolled_env_id = _scene_state["rolled_env_id"]
                rolled_env_text = _scene_state["rolled_env_text"]
                rolled_env_sublocation = _scene_state["rolled_env_sublocation"]
                rolled_light_text = _scene_state["rolled_light_text"]
                selected_scenario = _scene_state["selected_scenario"]
                active_env_tags = _scene_state.get("active_env_tags", active_env_tags)
                rolled_linked_props = _scene_state.get("rolled_linked_props", {})
                ambient_cast_active = bool(_scene_state.get("ambient_cast_active", False))

            _duo_state = apply_interactive_duo_aspect_guard(
                boxes,
                resolved_cast_n=resolved_cast_n,
                selected_scenario=selected_scenario,
                pose_tokens_by_box=pose_tokens_by_box,
                box_tokens=box_tokens,
                raw_user_positive=raw_user_positive,
                global_stage_prompt=global_stage_prompt,
                unlock_all_ratios=unlock_all_ratios,
                aspect_intent=aspect_intent,
                framing_pool=framing_pool,
                rolled_framing_card=rolled_framing_card,
                rolled_framing_label=rolled_framing_label,
                rng=rng,
            )
            is_interactive_duo = _duo_state["is_interactive_duo"]
            aspect_intent = _duo_state["aspect_intent"]
            rolled_framing_card = _duo_state["rolled_framing_card"]
            rolled_framing_label = _duo_state["rolled_framing_label"]

            # ── 4D. Headless Stage Geometry: Depth-Plane Locking, Stature Scaling & Staggered Feet ──
            if boxes:
                _apply_headless_stage_geometry(
                    boxes,
                    aspect_ratio=aspect_intent,
                    model_spec=model_spec,
                    family_key=family_key,
                    rng=rng,
                    regional_lora_map=regional_lora_map,
                    saved_dna_chars=saved_dna_chars,
                    respect_manual_geometry=True,
                    assign_default_planes=True,
                    pose_tokens_by_box=pose_tokens_by_box,
                    box_tokens_by_box=box_tokens,
                    interactive_duo=is_interactive_duo,
                )
                manifest["interactive_duo"] = bool(is_interactive_duo)
                manifest["boxes"] = boxes
                manifest["count"] = len(boxes)
        elif boxes:
            is_interactive_duo = _is_interactive_duo_scene(
                boxes,
                resolved_cast_n=len(boxes),
                pose_tokens_by_box=pose_tokens_by_box,
                box_tokens=box_tokens,
                raw_user_prompt=raw_user_positive,
                global_stage_prompt=global_stage_prompt,
            )
            if is_interactive_duo and _is_ultrawide_aspect(aspect_intent):
                aspect_intent = "16:9"
            auto_idle_boxes = [
                b for b in boxes
                if isinstance(b, dict)
                and not bool(b.get("is_manual_geometry", False))
                and not bool(b.get("is_theme_pinned", False))
                and isinstance(b.get("coords"), (list, tuple))
                and len(b["coords"]) == 4
            ]
            for b in auto_idle_boxes:
                coords = b["coords"]
                bid = int(b.get("id", 0))
                manual_pose_blob = " ".join(
                    str(v)
                    for v in (
                        list(box_tokens.get(bid, []) or [])
                        + [b.get("pose_text"), b.get("user_prompt"), b.get("prompt")]
                    )
                    if isinstance(v, str) and v.strip()
                )
                if _is_seated_pose_text(manual_pose_blob):
                    x1, y1, x2, y2 = [float(v) for v in coords]
                    scaled_h = max(0.15, (y2 - y1) * 0.82)
                    new_y1 = max(0.02, y2 - scaled_h)
                    b["coords"] = [round(x1, 4), round(new_y1, 4), round(x2, 4), round(y2, 4)]
            if is_interactive_duo and len(auto_idle_boxes) == 2:
                auto_idle_boxes.sort(key=lambda item: int(item.get("id", 0)))
                for idx_b, b in enumerate(auto_idle_boxes):
                    _, y1, _, y2 = [float(v) for v in b["coords"]]
                    cx1, cx2 = _INTERACTIVE_DUO_CENTRAL_X_SPANS[idx_b]
                    b["coords"] = [round(cx1, 4), round(y1, 4), round(cx2, 4), round(y2, 4)]
                _annotate_same_plane_neighbors(boxes)
            manifest["interactive_duo"] = bool(is_interactive_duo)
            manifest["boxes"] = boxes

        # ── 4E. Distant-Cast / Epic Wide Scenic Fast Path & Silhouette Scaling ──
        active_framing_card_id = str(
            (rolled_shot_framing_card.get("card_id") if isinstance(rolled_shot_framing_card, dict) else "")
            or (rolled_framing_card.get("card_id") if isinstance(rolled_framing_card, dict) else "")
            or ""
        ).strip().lower()
        if not active_framing_card_id:
            for _s_item in chip_state.get("selections", []):
                if not isinstance(_s_item, dict) or int(_s_item.get("target_box", 0)) != 0:
                    continue
                _cid = str(_s_item.get("card_id", "")).strip().lower()
                if _cid in ("shot_epic_distant_vista", "epic_wide_scenic"):
                    active_framing_card_id = _cid
                    break

        if active_framing_card_id in ("shot_epic_distant_vista", "epic_wide_scenic") and boxes:
            _apply_epic_wide_silhouette_geometry(boxes)
            manifest["boxes"] = boxes

        global_framing_blob = " ".join(
            str(x) for x in (
                [rolled_shot_framing_label, rolled_framing_label, rolled_framing_token, rolled_vantage_label, rolled_lens_label, raw_user_positive, global_stage_prompt]
                + list(box_tokens.get(0, []) or [])
            ) if x
        )
        scenario_framing_blob = " ".join(
            str(x) for x in (
                [_collect_scenario_text_blob(selected_scenario, dialect=effective_dialect)]
                + [tok for p_list in pose_tokens_by_box.values() for tok in (p_list or [])]
            ) if x
        )
        is_distant_cast_scenic = bool(
            active_framing_card_id in ("shot_epic_distant_vista", "epic_wide_scenic")
            or _DISTANT_CAST_SCENIC_RE.search(global_framing_blob)
            or _DISTANT_CAST_SCENIC_RE.search(scenario_framing_blob)
        )
        if not is_distant_cast_scenic and len(boxes) >= 3 and _WIDE_ANGLE_FRAMING_RE.search(global_framing_blob):
            proj_dims = _compute_real_output_dimensions(aspect_intent, model_spec, snap=64, family_key=family_key)
            proj_h = float(proj_dims.get("height", 1024) or 1024)
            box_heights = []
            for _bx in boxes:
                _c = _bx.get("coords")
                if isinstance(_c, (list, tuple)) and len(_c) == 4:
                    try:
                        box_heights.append(max(0.0, float(_c[3]) - float(_c[1])))
                    except (TypeError, ValueError):
                        pass
            if box_heights:
                avg_h = sum(box_heights) / float(len(box_heights))
                if avg_h < 0.32 or (avg_h * proj_h) < 220.0:
                    is_distant_cast_scenic = True

        # ── 5. Regional Box Token Compilation & LoRA Trigger Injection ──
        catfish_manifest = {}
        compiled_regional_report = {}
        pass0_regional_prompts = {}
        spatial_cues = _compute_spatial_cues(boxes)
        unified_slots = {}
        stunt_usage_counts = {"stunt_male": 0, "stunt_female": 0}
        stunt_pool_state = {}
        is_multi_cast = len(boxes) > 1
        is_dit_arch = _is_dit_architecture(family_key, model_spec)

        # Collect ONLY active Character LoRA payloads & LoRA triggers/anchors/filenames upfront
        # so Pass 0 prompts and Global Box 0 strip Character LoRAs while preserving Build-a-Bae DNA
        # characters (which have no V8 LoRA pass and must render directly in Pass 0).
        all_regional_loras = []
        _seen_lora_ids = set()
        _lora_sources_for_strip = list(regional_items) + list(regional_lora_map.values())
        if is_distant_cast_scenic:
            _lora_sources_for_strip.extend(global_char_loras)
            if isinstance(global_lora_payload, dict):
                _lora_sources_for_strip.append(global_lora_payload)
        for _lp in _lora_sources_for_strip:
            if isinstance(_lp, dict) and id(_lp) not in _seen_lora_ids:
                _seen_lora_ids.add(id(_lp))
                all_regional_loras.append(_lp)

        all_regional_lora_terms = []
        for _bid_key in range(0 if is_distant_cast_scenic else 1, 7):
            for _ltok in lora_tokens_by_box.get(_bid_key, []):
                if _ltok and isinstance(_ltok, str):
                    all_regional_lora_terms.append(_ltok)
        for _lp in all_regional_loras:
            _anchor = _lp.get("primary_anchor")
            if _anchor:
                all_regional_lora_terms.append(str(_anchor))
            for _t in (_lp.get("selected_triggers") or []) + (_lp.get("triggers") or []):
                if _t:
                    all_regional_lora_terms.append(str(_t))
            _lname = _lp.get("name")
            if _lname:
                all_regional_lora_terms.append(str(_lname))
            _lfile = _lp.get("file")
            if _lfile:
                all_regional_lora_terms.append(os.path.splitext(os.path.basename(str(_lfile)))[0])

        if is_distant_cast_scenic:
            had_solo_global_lora = bool(len(boxes) == 0 and (global_lora_payload or global_char_loras or lora_tokens_by_box.get(0)))
            regional_lora_map = {}
            regional_items = []
            global_lora_payload = None
            lora_tokens_by_box = {i: [] for i in range(7)}
            for _bx in boxes:
                _bid = int(_bx.get("id", 0))
                _act = str(_bx.get("actor", "none")).strip()
                _has_dna_b = bool(box_has_dna.get(_bid, False) or _act.startswith("dna:") or isinstance(_bx.get("dna_payload"), dict))
                if not _has_dna_b and _act in ("none", "auto", ""):
                    _g = box_gender_assignments.get(_bid, _resolve_box_gender(_bx, default="female"))
                    _bx["actor"] = "stunt_male" if _g == "male" else "stunt_female"
            if had_solo_global_lora and not box_has_dna.get(0, False):
                _solo_g = box_gender_assignments.get(0, "female")
                _stunt_key = "stunt_male" if _solo_g == "male" else "stunt_female"
                _stunt_tok = build_stunt_double_token(
                    _stunt_key,
                    occurrence_index=1,
                    is_booru=is_booru_mode,
                    is_multi_cast=False,
                    rng=rng,
                    pool_state=stunt_pool_state,
                )
                if _stunt_tok:
                    box_tokens[0].append(_stunt_tok)

        # ── 5A. Same-Sex (2girls / Yuri / Futa) Penetrative Role Adaptation & {phallus} Resolution ──
        is_penetrative_scene = _detect_penetrative_scenario(
            selected_scenario,
            pose_tokens_by_box,
            box_tokens,
            boxes,
            raw_user_prompt=raw_user_positive,
            global_stage_prompt=global_stage_prompt,
            dialect=effective_dialect,
        )
        giving_box_id = _resolve_giving_active_box_id(
            boxes,
            pose_tokens_by_box,
            box_tokens,
            selected_scenario=selected_scenario,
            dialect=effective_dialect,
        )
        bridge_tag_by_box = {}
        global_futa_with_female = False
        global_strapon_active = False
        _futa_tok = "futanari" if is_booru_mode else "futanari woman"
        _strapon_tok = "strap-on" if is_booru_mode else "wearing a strap-on"
        phallus_mode = "male"

        if cast_pairing == "Futa":
            phallus_mode = "futa"
            if len(boxes) == 0:
                bridge_tag_by_box[0] = _futa_tok
            else:
                bridge_tag_by_box[giving_box_id] = _futa_tok
                if len(boxes) >= 2 and is_booru_mode:
                    if any(
                        box_gender_assignments.get(int(_b.get("id", 0)), _resolve_box_gender(_b, default="female")) == "female"
                        for _b in boxes
                        if int(_b.get("id", 0)) != giving_box_id
                    ):
                        global_futa_with_female = True
        elif cast_pairing == "Yuri":
            phallus_mode = "strapon"
            if is_penetrative_scene:
                if len(boxes) >= 2:
                    bridge_tag_by_box[giving_box_id] = _strapon_tok
                    global_strapon_active = True
                elif len(boxes) == 0:
                    bridge_tag_by_box[0] = _strapon_tok
        elif cast_pairing == "Auto/Any":
            all_female_cast = (
                all(
                    box_gender_assignments.get(int(_b.get("id", 0)), _resolve_box_gender(_b, default="female")) == "female"
                    for _b in boxes
                )
                if boxes
                else (box_gender_assignments.get(0, "female") == "female")
            )
            if is_penetrative_scene and all_female_cast:
                if rng.random() < 0.75:
                    phallus_mode = "strapon"
                    if len(boxes) >= 2:
                        bridge_tag_by_box[giving_box_id] = _strapon_tok
                        global_strapon_active = True
                    elif len(boxes) == 0:
                        bridge_tag_by_box[0] = _strapon_tok
                else:
                    phallus_mode = "futa"
                    if len(boxes) >= 2:
                        bridge_tag_by_box[giving_box_id] = _futa_tok
                        if is_booru_mode:
                            global_futa_with_female = True
                    elif len(boxes) == 0:
                        bridge_tag_by_box[0] = _futa_tok

        phallus_tok = _resolve_phallus_tokens_for_mode(phallus_mode, is_booru=is_booru_mode)
        for _pk in list(pose_tokens_by_box.keys()):
            pose_tokens_by_box[_pk] = [
                _resolve_phallus_placeholder(t, phallus_tok) if isinstance(t, str) else t
                for t in (pose_tokens_by_box.get(_pk) or [])
            ]
        for _bk in list(box_tokens.keys()):
            box_tokens[_bk] = [
                _resolve_phallus_placeholder(t, phallus_tok) if isinstance(t, str) else t
                for t in (box_tokens.get(_bk) or [])
            ]
        raw_user_positive = _resolve_phallus_placeholder(raw_user_positive, phallus_tok)
        global_stage_prompt = _resolve_phallus_placeholder(global_stage_prompt, phallus_tok)
        for _b in boxes:
            if not isinstance(_b, dict):
                continue
            for _bf in ("user_prompt", "prompt", "pose_text"):
                if isinstance(_b.get(_bf), str) and _b[_bf]:
                    _b[_bf] = _resolve_phallus_placeholder(_b[_bf], phallus_tok)

        for b in boxes:
            box_id = int(b.get("id", 0))
            coords = b.get("coords") or [0.0, 0.0, 1.0, 1.0]
            explicit_box_prompt = str(b.get("user_prompt") if "user_prompt" in b else b.get("prompt", "")).strip()
            if is_distant_cast_scenic and explicit_box_prompt and not explicit_box_prompt.startswith("vcard_"):
                explicit_box_prompt = _strip_lora_and_boilerplate(
                    explicit_box_prompt,
                    lora_payload=all_regional_loras,
                    extra_strip_terms=all_regional_lora_terms,
                )

            identity_parts = []
            extra_parts = []
            pos_str = b.get("position", "AUTO")
            box_pose_preview = " ".join(
                str(x) for x in (list(pose_tokens_by_box.get(box_id, [])) + [explicit_box_prompt, b.get("pose_text")]) if x
            )
            resolved_pos_tok = _resolve_box_position_token(
                pos_str,
                pose_text=box_pose_preview,
                is_multi_cast=is_multi_cast,
                is_interactive_duo=bool(is_interactive_duo and len(boxes) == 2),
            )
            if resolved_pos_tok:
                extra_parts.append(resolved_pos_tok)

            target_lora_payload = regional_lora_map.get(box_id)
            has_lora = (target_lora_payload is not None)
            resolved_gender = box_gender_assignments.get(box_id, _resolve_box_gender(b, default="unknown" if has_lora else "female"))
            actor_str = str(b.get("actor", "none")).strip()
            has_inline_dna = isinstance(b.get("dna_payload"), dict) and isinstance(b.get("dna_payload", {}).get("compiled_dialects"), dict)
            has_dna = bool(box_has_dna.get(box_id, False) or has_inline_dna or actor_str.startswith("dna:"))
            has_user_char = bool(explicit_box_prompt and not explicit_box_prompt.startswith("vcard_"))
            has_character_identity = has_lora or has_dna or has_user_char

            # Auto-inject primary anchor and explicit 1girl/1boy subject anchor for active Character LoRA slots
            if has_lora:
                anchor = str(target_lora_payload.get("primary_anchor") or "").strip()
                if not anchor:
                    anchor = _derive_fallback_anchor_from_lora(target_lora_payload)
                explicit_sel_trigs_pre = target_lora_payload.get("selected_triggers")
                has_explicit_box_lora_tokens = bool(lora_tokens_by_box.get(box_id))
                has_explicit_slot_triggers = isinstance(explicit_sel_trigs_pre, list) and len(explicit_sel_trigs_pre) > 0
                explicit_sel_lower = {
                    str(t or "").strip().lower()
                    for t in (explicit_sel_trigs_pre or [])
                    if str(t or "").strip()
                }
                box_lora_lower = {
                    str(t or "").strip().lower()
                    for t in lora_tokens_by_box.get(box_id, [])
                    if str(t or "").strip()
                }
                should_inject_primary_anchor = (
                    (not has_explicit_box_lora_tokens and not has_explicit_slot_triggers)
                    or (anchor and anchor.lower() in explicit_sel_lower)
                )
                if (
                    anchor
                    and should_inject_primary_anchor
                    and anchor.lower() not in explicit_box_prompt.lower()
                    and anchor.lower() not in box_lora_lower
                ):
                    identity_parts.insert(0, anchor)

                sel_trigs = target_lora_payload.get("selected_triggers") or target_lora_payload.get("triggers") or []
                subject_gender_tag = None
                for st in sel_trigs:
                    st_clean = str(st or "").strip().lower()
                    if st_clean in ("1girl", "1boy"):
                        subject_gender_tag = st_clean
                        break

                if not subject_gender_tag:
                    prov = target_lora_payload.get("provenance") if isinstance(target_lora_payload.get("provenance"), dict) else {}
                    prov_gender = str(prov.get("gender") or "unknown").strip().lower()
                    assigned_g = box_gender_assignments.get(box_id)
                    if prov_gender in ("female", "male"):
                        eff_g = prov_gender
                    elif assigned_g in ("female", "male"):
                        eff_g = assigned_g
                    elif str(cast_pairing or "").strip() == "BL":
                        eff_g = "male"
                    elif str(cast_pairing or "").strip() in ("Yuri", "Futa"):
                        eff_g = "female"
                    else:
                        eff_g = "unknown"
                    if eff_g == "male":
                        subject_gender_tag = "1boy"
                    elif eff_g == "female":
                        subject_gender_tag = "1girl"
                    else:
                        subject_gender_tag = ""

                existing_id_blob = f"{explicit_box_prompt} {' '.join(identity_parts)} {' '.join(lora_tokens_by_box.get(box_id, []))}".lower()
                if subject_gender_tag and not re.search(r"\b(1girl|1boy)\b", existing_id_blob):
                    insert_pos = 1 if (identity_parts and anchor and identity_parts[0] == anchor) else 0
                    identity_parts.insert(insert_pos, subject_gender_tag)

                explicit_sel_trigs = target_lora_payload.get("selected_triggers")
                existing_box_id_toks = {
                    t.strip().lower()
                    for t in (identity_parts + list(lora_tokens_by_box.get(box_id, [])))
                    if isinstance(t, str) and t.strip()
                }
                existing_box_id_blob = f"{explicit_box_prompt} {' '.join(identity_parts)} {' '.join(lora_tokens_by_box.get(box_id, []))}".lower()

                def _append_lora_identity_tag(raw_tag):
                    nonlocal existing_box_id_blob
                    st_clean = str(raw_tag or "").strip()
                    if not st_clean:
                        return
                    st_low = st_clean.lower()
                    if st_low != (anchor or "").lower() and mod_lora._is_attire_or_accessory_tag(st_clean):
                        return
                    if st_low in existing_box_id_toks or re.search(rf"(?<![\w-]){re.escape(st_low)}(?![\w-])", existing_box_id_blob):
                        return
                    identity_parts.append(st_clean)
                    existing_box_id_toks.add(st_low)
                    existing_box_id_blob = f"{existing_box_id_blob} {st_low}"

                if isinstance(explicit_sel_trigs, list) and explicit_sel_trigs:
                    for st in explicit_sel_trigs:
                        _append_lora_identity_tag(st)
                else:
                    phys_desc = target_lora_payload.get("physical_descriptors")
                    if isinstance(phys_desc, dict):
                        for p_tag in list(phys_desc.get("core") or []) + list(phys_desc.get("secondary") or []):
                            _append_lora_identity_tag(p_tag)

            # Stunt double injection with anti-clone variation across duplicate slots
            if actor_str in STUNT_DOUBLES:
                if not has_character_identity:
                    stunt_usage_counts[actor_str] = stunt_usage_counts.get(actor_str, 0) + 1
                    stunt_tok = build_stunt_double_token(
                        actor_str,
                        occurrence_index=stunt_usage_counts[actor_str],
                        is_booru=is_booru_mode,
                        is_multi_cast=is_multi_cast,
                        rng=rng,
                        pool_state=stunt_pool_state
                    )
                    if stunt_tok:
                        identity_parts.append(stunt_tok)
            elif actor_str == "auto":
                if not has_character_identity:
                    stunt_key = "stunt_male" if resolved_gender == "male" else "stunt_female"
                    stunt_usage_counts[stunt_key] = stunt_usage_counts.get(stunt_key, 0) + 1
                    stunt_tok = build_stunt_double_token(
                        stunt_key,
                        occurrence_index=stunt_usage_counts[stunt_key],
                        is_booru=is_booru_mode,
                        is_multi_cast=is_multi_cast,
                        rng=rng,
                        pool_state=stunt_pool_state
                    )
                    if stunt_tok:
                        identity_parts.append(stunt_tok)

            if box_id in lora_tokens_by_box and lora_tokens_by_box[box_id]:
                identity_parts.extend(lora_tokens_by_box[box_id])
            if explicit_box_prompt and not explicit_box_prompt.startswith("vcard_"):
                identity_parts.append(explicit_box_prompt)
            if box_id in box_tokens and box_tokens[box_id]:
                if box_has_dna.get(box_id, False):
                    identity_parts.append(box_tokens[box_id][0])
                    extra_parts.extend(box_tokens[box_id][1:])
                else:
                    extra_parts.extend(box_tokens[box_id])
            if box_id in spatial_cues and spatial_cues[box_id]:
                extra_parts.extend(spatial_cues[box_id])

            box_bridge_tok = bridge_tag_by_box.get(box_id, "")
            if box_bridge_tok:
                _existing_bridge_blob = " ".join(
                    str(x) for x in (identity_parts + extra_parts + [explicit_box_prompt]) if x
                ).lower()
                if box_bridge_tok.lower() not in _existing_bridge_blob:
                    identity_parts.append(box_bridge_tok)

            w_parts = wardrobe_tokens_by_box.get(box_id, [])
            p_parts = pose_tokens_by_box.get(box_id, [])
            pr_parts = prop_tokens_by_box.get(box_id, [])

            raw_depth = str(b.get("depth") or b.get("plane") or "FG").upper().strip()
            box_depth = raw_depth if raw_depth in PLANE_STAGE_SPECS else "FG"
            if bool(b.get("is_theme_pinned", False)) and isinstance(b.get("z_index"), (int, float)) and not isinstance(b.get("z_index"), bool):
                box_z_index = int(b["z_index"])
            else:
                box_z_index = DEPTH_TO_ZINDEX.get(box_depth, int(b.get("z_index", 1)))
            box_depth_cue = _resolve_perspective_depth_cue(
                box_depth,
                is_booru=is_booru_mode,
                is_tight_framed=rolled_framing_is_tight,
            )
            b["depth"] = box_depth
            b["plane"] = box_depth
            b["z_index"] = box_z_index
            b["depth_cue"] = box_depth_cue

            if len(boxes) >= 2 and box_depth_cue:
                existing_box_blob = " ".join(
                    identity_parts + w_parts + p_parts + pr_parts + extra_parts + [explicit_box_prompt]
                )
                if not _DEPTH_CUE_EXISTING_RE.search(existing_box_blob):
                    extra_parts.insert(0, box_depth_cue)

            box_slot_style = _normalize_slot_style(b.get("slot_style") or slot_style_map.get(box_id))
            b["slot_style"] = box_slot_style
            slot_style_map[box_id] = box_slot_style
            if box_slot_style == SLOT_STYLE_2D_ANIME:
                _existing_2d_blob = " ".join(
                    identity_parts + w_parts + p_parts + pr_parts + extra_parts + [explicit_box_prompt]
                ).lower()
                if not re.search(r"\b(?:cel[\s-]*shad|2d\s+anime|anime\s+illustration)\b", _existing_2d_blob):
                    cel_tok = (
                        "2d, anime style, cel shading, clean lineart"
                        if is_booru_mode
                        else "2D anime character illustration, crisp cel shading, clean dark lineart"
                    )
                    extra_parts.append(cel_tok)

            if is_booru_mode:
                p_parts = [_strip_booru_1person(t) for t in p_parts if _strip_booru_1person(t)]
                compiled_box_prompt = enforce_clip_regional_token_budget(
                    identity_parts=identity_parts,
                    pose_parts=p_parts,
                    wardrobe_parts=w_parts,
                    prop_parts=pr_parts,
                    extra_parts=extra_parts,
                    max_tokens=72,
                    remove_weights=(not supports_weights),
                    is_pony=is_pony_mode,
                )
                compiled_box_prompt = _strip_booru_1person(compiled_box_prompt)
                if is_multi_cast:
                    if (not is_dit_arch) and (not has_lora) and (box_slot_style != SLOT_STYLE_2D_ANIME):
                        _clean_reg = _strip_booru_single_count_tags(compiled_box_prompt, strip_solo_only=False)
                        if _clean_reg:
                            compiled_box_prompt = _clean_reg
                        elif compiled_box_prompt:
                            compiled_box_prompt = "boy" if resolved_gender == "male" else "girl"
                    else:
                        _clean_solo = _strip_booru_single_count_tags(compiled_box_prompt, strip_solo_only=True)
                        if _clean_solo:
                            compiled_box_prompt = _clean_solo
            else:
                combined_reg_parts = identity_parts + p_parts + w_parts + pr_parts + extra_parts
                compiled_box_prompt = sanitize_prompt_tokens(combined_reg_parts, remove_weights=(not supports_weights))

            # Construct Pass 0 prompt for this box:
            # Preserve Build-a-Bae DNA character prompts directly in Pass 0 (no V8 LoRA pass),
            # while keeping non-DNA / Character LoRA boxes as clean generic placeholders with
            # Character LoRA terms stripped. On multi-cast UNet Booru runs, omit '1girl'/'1boy'/'solo'
            # so regional boxes never double-count against the global '2girls'/'3girls' prompt.
            is_unet_multicast_booru = bool(is_multi_cast and is_booru_mode and not is_dit_arch)
            if is_booru_mode:
                if resolved_gender == "male":
                    generic_sex_tok = "1boy"
                elif resolved_gender == "female":
                    generic_sex_tok = "1girl"
                else:
                    generic_sex_tok = ""
            else:
                if resolved_gender == "male":
                    generic_sex_tok = "one young man"
                elif resolved_gender == "female":
                    generic_sex_tok = "one young woman"
                else:
                    generic_sex_tok = ""

            if box_has_dna.get(box_id, False) and box_tokens.get(box_id):
                pass0_parts = [box_tokens[box_id][0]]
            elif is_unet_multicast_booru or not generic_sex_tok:
                pass0_parts = []
            else:
                pass0_parts = [generic_sex_tok]
            if resolved_pos_tok:
                pass0_parts.append(resolved_pos_tok)
            for _tok_group in (p_parts, w_parts, pr_parts):
                for _tok_val in _tok_group:
                    _stripped = _strip_lora_and_boilerplate(
                        _tok_val,
                        lora_payload=all_regional_loras,
                        extra_strip_terms=all_regional_lora_terms
                    )
                    if _stripped:
                        pass0_parts.append(_stripped)

            # Retain non-identity manual pose/wardrobe/prop chips and stripped user box text
            _non_dna_box_tokens = box_tokens[box_id][1:] if box_has_dna.get(box_id, False) else list(box_tokens.get(box_id, []))
            for _manual_tok in _non_dna_box_tokens:
                _stripped = _strip_lora_and_boilerplate(
                    _manual_tok,
                    lora_payload=all_regional_loras,
                    extra_strip_terms=all_regional_lora_terms
                )
                if _stripped:
                    pass0_parts.append(_stripped)

            if explicit_box_prompt and not explicit_box_prompt.startswith("vcard_"):
                _stripped_user = _strip_lora_and_boilerplate(
                    explicit_box_prompt,
                    lora_payload=all_regional_loras,
                    extra_strip_terms=all_regional_lora_terms
                )
                if is_multi_cast and _stripped_user:
                    _stripped_user = re.sub(r"\bsolo\b\s*,?\s*", "", _stripped_user, flags=re.IGNORECASE).strip(" ,")
                if _stripped_user:
                    pass0_parts.append(_stripped_user)

            if len(boxes) >= 2 and box_depth_cue and not _DEPTH_CUE_EXISTING_RE.search(" ".join(pass0_parts)):
                pass0_parts.append(box_depth_cue)

            if box_bridge_tok and box_bridge_tok.lower() not in " ".join(str(x) for x in pass0_parts if x).lower():
                pass0_parts.append(box_bridge_tok)

            pass0_box_prompt = sanitize_prompt_tokens(pass0_parts, remove_weights=(not supports_weights))
            if is_booru_mode:
                pass0_box_prompt = _strip_booru_1person(pass0_box_prompt)
                if is_unet_multicast_booru:
                    _clean_p0 = _strip_booru_single_count_tags(pass0_box_prompt, strip_solo_only=False)
                    pass0_box_prompt = _clean_p0 if _clean_p0 else ("boy" if resolved_gender == "male" else "girl")
                elif is_multi_cast:
                    _clean_p0_solo = _strip_booru_single_count_tags(pass0_box_prompt, strip_solo_only=True)
                    if _clean_p0_solo:
                        pass0_box_prompt = _clean_p0_solo
            if is_pony_mode:
                pass0_box_prompt = format_pony_tags(pass0_box_prompt)
            pass0_regional_prompts[box_id] = pass0_box_prompt

            compiled_regional_report[box_id] = compiled_box_prompt
            b["user_prompt"] = explicit_box_prompt
            b["prompt"] = compiled_box_prompt
            b["compiled_prompt"] = compiled_box_prompt
            b["pass0_prompt"] = pass0_box_prompt
            clean_pose_parts = [
                _strip_lora_and_boilerplate(
                    _pt,
                    lora_payload=all_regional_loras,
                    extra_strip_terms=all_regional_lora_terms,
                )
                for _pt in p_parts
            ]
            clean_pose_str = ", ".join(p for p in clean_pose_parts if p).strip(" ,")
            if clean_pose_str:
                b["pose_text"] = clean_pose_str
            b["gender"] = resolved_gender

            box_anchor_xy = migrate_box_to_anchor_xy(b)
            b["anchor_xy"] = box_anchor_xy

            unified_slots[f"slot_{box_id}"] = {
                "box_id": box_id,
                "target_type": "regional_box",
                "anchor_xy": box_anchor_xy,
                "coords": coords,
                "depth": box_depth,
                "plane": box_depth,
                "z_index": box_z_index,
                "depth_cue": box_depth_cue,
                "gender": resolved_gender,
                "position": pos_str,
                "slot_style": box_slot_style,
                "is_2d_anime_slot": bool(box_slot_style == SLOT_STYLE_2D_ANIME),
                "prompt": compiled_box_prompt,
                "pass0_prompt": pass0_box_prompt,
                "lora": target_lora_payload,
                "has_character_lora": has_lora
            }

        # Purge any box whose compiled_box_prompt is empty so empty boxes never punch holes in Hold My Beer or appear in sidecar reports
        non_empty_boxes = []
        dropped_box_ids = set()
        for b in boxes:
            bid = int(b.get("id", 0))
            if str(b.get("compiled_prompt") or b.get("prompt") or "").strip():
                non_empty_boxes.append(b)
            else:
                dropped_box_ids.add(bid)
        if dropped_box_ids:
            try:
                from ssg_sweep_telemetry import record_sweep_cast_drop
                for dbid in sorted(dropped_box_ids):
                    record_sweep_cast_drop(
                        lane,
                        "lip_service.empty_prompt_purge",
                        "compiled_prompt_empty",
                        box_id=dbid,
                    )
            except Exception:
                pass
            boxes = non_empty_boxes
            manifest["boxes"] = boxes
            manifest["count"] = len(boxes)
            for dbid in dropped_box_ids:
                compiled_regional_report.pop(dbid, None)
                pass0_regional_prompts.pop(dbid, None)
                unified_slots.pop(f"slot_{dbid}", None)
                regional_lora_map.pop(dbid, None)

        # Catfishin' facial intent manifest (covers both Regional Boxes 1-6 and Solo Box 0)
        for b in boxes:
            box_id = int(b.get("id", 0))
            if box_id in macro_intent_by_box and macro_intent_by_box[box_id]:
                deduped = list(dict.fromkeys(macro_intent_by_box[box_id]))
                joined = ", ".join(deduped)
                b["macro_expression"] = joined
                catfish_manifest[f"box_{box_id}"] = {
                    "box_id": box_id,
                    "coords": b.get("coords") or [0.0, 0.0, 1.0, 1.0],
                    "intents": deduped,
                    "prompt": joined
                }

        if not boxes and macro_intent_by_box.get(0):
            deduped0 = list(dict.fromkeys(macro_intent_by_box[0]))
            catfish_manifest["box_0"] = {
                "box_id": 0,
                "coords": [0.0, 0.0, 1.0, 1.0],
                "intents": deduped0,
                "prompt": ", ".join(deduped0)
            }

        resolved_face_prompts = ", ".join([v["prompt"] for v in catfish_manifest.values()])

        # ── 6. COMPOSITION OF PASS 0 POSITIVE PROMPT ──
        # Global Box 0 carries environment, lighting, camera framing, vantage, lens, and base medium only.
        # Whenever regional boxes (1..6) are active, strip all Character LoRA triggers, primary anchors,
        # character names, and regional character descriptions from Global Box 0 / Pass 0 global prompt.
        global_base_parts = []
        if auto_quality and is_booru_mode and pos_pills_raw:
            global_base_parts.append(", ".join(pos_pills_raw))

        has_tall_fullbody_box = False
        if len(boxes) >= 2:
            for _bx in boxes:
                _coords = _bx.get("coords")
                if isinstance(_coords, (list, tuple)) and len(_coords) >= 4:
                    try:
                        if (float(_coords[3]) - float(_coords[1])) >= 0.70:
                            has_tall_fullbody_box = True
                            break
                    except (TypeError, ValueError):
                        pass

        def _sanitize_global_part(raw_text):
            if not raw_text or not str(raw_text).strip():
                return ""
            cleaned_ratio = _strip_ratio_tags(str(raw_text).strip())
            if not cleaned_ratio:
                return ""
            if boxes or is_distant_cast_scenic:
                cleaned_ratio = _strip_lora_and_boilerplate(
                    cleaned_ratio,
                    lora_payload=all_regional_loras,
                    extra_strip_terms=all_regional_lora_terms
                )
            if (len(boxes) >= 2 or has_tall_fullbody_box) and cleaned_ratio:
                cleaned_ratio = _strip_tall_box_crop_framing(cleaned_ratio)
            return cleaned_ratio

        if lora_tokens_by_box[0]:
            _g_lora_txt = _sanitize_global_part(", ".join(lora_tokens_by_box[0]))
            if _g_lora_txt:
                global_base_parts.append(_g_lora_txt)

        if raw_user_positive.strip():
            _g_user_txt = _sanitize_global_part(raw_user_positive.strip())
            if _g_user_txt:
                global_base_parts.append(_g_user_txt)

        if global_stage_prompt and not global_stage_prompt.startswith("vcard_"):
            _g_stage_txt = _sanitize_global_part(global_stage_prompt)
            if _g_stage_txt:
                global_base_parts.append(_g_stage_txt)

        if box_tokens[0]:
            _g_box0_txt = _sanitize_global_part(", ".join(box_tokens[0]))
            if _g_box0_txt:
                global_base_parts.append(_g_box0_txt)

        # Clean global environment/style for Pass 0 Global Box 0 and Seam Polish (ZERO regional character text)
        clean_global_style = sanitize_prompt_tokens(
            global_base_parts,
            remove_weights=(not supports_weights),
            deduplicate_optics=True,
        )
        if is_pony_mode:
            clean_global_style = format_pony_tags(clean_global_style, prepend_baseline=(pos_pills_raw if auto_quality else None))

        # Character-safe regional style (medium + lighting + quality only; ZERO room environments or wide-angle camera tags)
        reg_style_seed = []
        if auto_quality and is_booru_mode and pos_pills_raw:
            reg_style_seed.append(", ".join(pos_pills_raw))
        reg_style_seed.extend(regional_style_parts)
        regional_style_prompt = sanitize_prompt_tokens(
            reg_style_seed,
            remove_weights=(not supports_weights),
            deduplicate_optics=True,
        )
        if is_pony_mode:
            regional_style_prompt = format_pony_tags(regional_style_prompt, prepend_baseline=(pos_pills_raw if auto_quality else None))

        # Architecture-aware Pass 0 Global Prompt Composition:
        # - Multi-cast DiTs (len(boxes) >= 2, is_dit_arch): keep a concise left-to-right positional
        #   stunt-double layout summary + isolated_global_style so single-pass DiT models receive
        #   clear left-to-right subject placement.
        # - Multi-cast classic UNets (len(boxes) >= 2, not is_dit_arch): hold_my_beer.py's
        #   _compose_spatial_conditioning() already injects each box's pass0_regional_prompts[box_id]
        #   inside its spatial attention mask (GLOBAL_ENV_BLEED_FLOOR = 0.10), so Global Box 0 carries
        #   only _build_compact_cast_count_tag() (e.g., 2girls, 3girls) + isolated_global_style.
        # - Solo (len(boxes) == 1): keep clean_global_style without duplicating 1girl/1boy when
        #   pass0_regional_prompts already carries the solo subject placeholder.
        if len(boxes) >= 2:
            isolated_global_style = _strip_zone_specific_prop_lighting_phrases(clean_global_style) or clean_global_style
            if is_dit_arch:
                concise_layout = _build_concise_pass0_positional_layout(
                    boxes,
                    box_gender_assignments,
                    pass0_regional_prompts=pass0_regional_prompts,
                    raw_user_prompt=raw_user_positive,
                    global_stage_prompt=str(manifest.get("global_prompt", "")),
                    is_booru=is_booru_mode,
                    interactive_duo=(is_interactive_duo and len(boxes) == 2),
                    bridge_tag_by_box=bridge_tag_by_box,
                    phallus_replacement=phallus_tok,
                    cast_pairing=cast_pairing,
                    strapon_active=global_strapon_active,
                )
                if concise_layout:
                    pass0_global_parts = [concise_layout, isolated_global_style] if isolated_global_style else [concise_layout]
                    compiled_global_positive = sanitize_prompt_tokens(pass0_global_parts, remove_weights=(not supports_weights))
                    if is_pony_mode:
                        compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
                else:
                    compiled_global_positive = isolated_global_style
            else:
                compact_cast_tag = _build_compact_cast_count_tag(
                    boxes,
                    box_gender_assignments,
                    raw_user_prompt=raw_user_positive,
                    global_stage_prompt=str(manifest.get("global_prompt", "")),
                    is_booru=is_booru_mode,
                    cast_pairing=cast_pairing,
                    strapon_active=global_strapon_active,
                )
                if compact_cast_tag:
                    unet_pos_parts = [compact_cast_tag, isolated_global_style] if isolated_global_style else [compact_cast_tag]
                    compiled_global_positive = sanitize_prompt_tokens(unet_pos_parts, remove_weights=(not supports_weights))
                    if is_pony_mode:
                        compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
                else:
                    compiled_global_positive = isolated_global_style
        elif len(boxes) == 1:
            has_solo_regional = any(str(v or "").strip() for v in (pass0_regional_prompts or {}).values())
            if has_solo_regional:
                compiled_global_positive = clean_global_style
            else:
                compact_cast_tag = _build_compact_cast_count_tag(
                    boxes,
                    box_gender_assignments,
                    raw_user_prompt=raw_user_positive,
                    global_stage_prompt=str(manifest.get("global_prompt", "")),
                    is_booru=is_booru_mode,
                )
                if compact_cast_tag:
                    solo_pos_parts = [compact_cast_tag, clean_global_style] if clean_global_style else [compact_cast_tag]
                    compiled_global_positive = sanitize_prompt_tokens(solo_pos_parts, remove_weights=(not supports_weights))
                    if is_pony_mode:
                        compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
                else:
                    compiled_global_positive = clean_global_style
        else:
            compiled_global_positive = clean_global_style

        solo_bridge_tok = bridge_tag_by_box.get(0, "")
        if len(boxes) == 0 and solo_bridge_tok:
            if solo_bridge_tok.lower() not in (compiled_global_positive or "").lower():
                compiled_global_positive = sanitize_prompt_tokens(
                    [compiled_global_positive, solo_bridge_tok],
                    remove_weights=(not supports_weights),
                )
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(
                        compiled_global_positive,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )
        if str(cast_pairing or "").strip() == "Yuri" and len(boxes) >= 2:
            _yuri_head_needed = []
            _cur_global_low = (compiled_global_positive or "").lower()
            if is_booru_mode:
                _girls_tok = f"{len(boxes)}girls"
                if _girls_tok not in _cur_global_low:
                    _yuri_head_needed.append(_girls_tok)
                if not re.search(r"\byuri\b", _cur_global_low):
                    _yuri_head_needed.append("yuri")
            else:
                _num_w = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(len(boxes), str(len(boxes)))
                _women_tok = f"{_num_w} women"
                if _women_tok not in _cur_global_low:
                    _yuri_head_needed.append(_women_tok)
                if not re.search(r"\b(?:lesbian|yuri)\b", _cur_global_low):
                    _yuri_head_needed.append("lesbian couple" if len(boxes) == 2 else "lesbian group")
            if _yuri_head_needed:
                compiled_global_positive = sanitize_prompt_tokens(
                    _yuri_head_needed + [compiled_global_positive],
                    remove_weights=(not supports_weights),
                )
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(
                        compiled_global_positive,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )
        if global_strapon_active:
            if _strapon_tok.lower() not in (compiled_global_positive or "").lower():
                compiled_global_positive = sanitize_prompt_tokens(
                    [compiled_global_positive, _strapon_tok],
                    remove_weights=(not supports_weights),
                )
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(
                        compiled_global_positive,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )
        if global_futa_with_female and is_booru_mode:
            if "futa with female" not in (compiled_global_positive or "").lower():
                compiled_global_positive = sanitize_prompt_tokens(
                    ["futa with female", compiled_global_positive],
                    remove_weights=(not supports_weights),
                )
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(
                        compiled_global_positive,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )
        compiled_global_positive = _resolve_phallus_placeholder(compiled_global_positive, phallus_tok)
        clean_global_style = _resolve_phallus_placeholder(clean_global_style, phallus_tok)

        # Default Matte / Dry Skin Rule on NSFW Prompts (skipped on SFW or wet/sweat/oil/fluid scenes)
        _rating_norm_skin = str(content_rating or "SFW Only").strip().lower()
        _is_nsfw_skin_run = bool(
            _rating_norm_skin in ("nsfw", "nsfw only")
            or (
                isinstance(rolled_theme, dict)
                and bool(
                    rolled_theme.get("_is_nsfw", False)
                    or str(rolled_theme.get("rating", "")).upper() in ("NSFW", "EXPLICIT", "18+")
                )
            )
        )
        if _is_nsfw_skin_run:
            _skin_corpus_parts = [
                compiled_global_positive,
                clean_global_style,
                raw_user_positive,
                global_stage_prompt,
                rolled_env_text,
                rolled_light_text,
            ]
            if selected_scenario is not None:
                _skin_corpus_parts.extend(_flatten_theme_skin_corpus(selected_scenario))
            for _bx_txt in compiled_regional_report.values():
                if _bx_txt:
                    _skin_corpus_parts.append(str(_bx_txt))
            for _bt_list in box_tokens.values():
                if _bt_list:
                    _skin_corpus_parts.extend(str(x) for x in _bt_list if x)
            _combined_skin_corpus = ", ".join(p for p in _skin_corpus_parts if p)
            if _should_inject_nsfw_matte_skin(True, _combined_skin_corpus, active_theme=rolled_theme):
                _matte_skin_tok = "dry skin, matte skin" if is_booru_mode else "dry skin, natural matte skin texture"
                if not re.search(r"\b(?:dry\s+skin|matte\s+skin)\b", compiled_global_positive or "", re.IGNORECASE):
                    compiled_global_positive = sanitize_prompt_tokens(
                        [compiled_global_positive, _matte_skin_tok],
                        remove_weights=(not supports_weights),
                        deduplicate_optics=True,
                    )
                    if is_pony_mode:
                        compiled_global_positive = format_pony_tags(
                            compiled_global_positive,
                            prepend_baseline=(pos_pills_raw if auto_quality else None),
                        )
                if not re.search(r"\b(?:dry\s+skin|matte\s+skin)\b", clean_global_style or "", re.IGNORECASE):
                    clean_global_style = sanitize_prompt_tokens(
                        [clean_global_style, _matte_skin_tok],
                        remove_weights=(not supports_weights),
                        deduplicate_optics=True,
                    )
                    if is_pony_mode:
                        clean_global_style = format_pony_tags(
                            clean_global_style,
                            prepend_baseline=(pos_pills_raw if auto_quality else None),
                        )

        # Global Slot 0
        global_lora_payload = None
        if regional_items:
            claimed_ids = set(id(item) for item in regional_lora_map.values())
            global_lora_payload = next((item for item in regional_items if id(item) not in claimed_ids), None)

        unified_slots["slot_0"] = {
            "box_id": 0,
            "target_type": "global_canvas",
            "coords": [0.0, 0.0, 1.0, 1.0],
            "z_index": 0,
            "prompt": compiled_global_positive,
            "lora": global_lora_payload
        }

        # ── 7. Structural Negative & Positive Conditioning ──
        lane_sampling_info = SSG_BACKEND_BUS.get(lane, {}).get("sampling", {})
        bus_nag = bool(lane_sampling_info.get("nag_enabled", False)) if isinstance(lane_sampling_info, dict) else False
        if "nag_enabled" in current_payload and current_payload["nag_enabled"] is not None:
            nag_active_on_lane = bool(current_payload["nag_enabled"])
        elif "nag_enabled" in parsed_config and parsed_config["nag_enabled"] is not None:
            nag_active_on_lane = bool(parsed_config["nag_enabled"])
        else:
            nag_active_on_lane = bus_nag
        effective_cond_mode = "DUAL" if (detected_cond_mode == "DUAL" or nag_active_on_lane) else "SINGLE"

        neg_parts = [raw_user_negative.strip()] if raw_user_negative.strip() else []
        _suppress_default_neg = bool(
            (not auto_quality)
            or current_payload.get("disable_default_negative")
            or current_payload.get("suppress_default_negative")
            or parsed_config.get("disable_default_negative")
            or parsed_config.get("suppress_default_negative")
            or (current_payload.get("use_default_negative") is False)
            or (parsed_config.get("use_default_negative") is False)
        )
        if effective_cond_mode == "DUAL" and not _suppress_default_neg:
            neg_pills_raw = [
                str(p).strip()
                for p in (quality_pills.get("neg", []) if isinstance(quality_pills, dict) else [])
                if p and not str(p).startswith("vcard_")
            ]
            if neg_pills_raw:
                neg_parts = _merge_default_negative_parts(
                    neg_parts,
                    ", ".join(neg_pills_raw),
                    effective_cond_mode=effective_cond_mode,
                    suppress_default_negative=False,
                )
            matrix_default_neg = str(getattr(model_spec, "default_negative", "") or "").strip()
            if matrix_default_neg:
                neg_parts = _merge_default_negative_parts(
                    neg_parts,
                    matrix_default_neg,
                    effective_cond_mode=effective_cond_mode,
                    suppress_default_negative=False,
                )
        if dna_neg_tokens:
            if len(boxes) > 1:
                neg_parts.extend(_quarantine_multi_cast_dna_negatives(dna_neg_tokens))
            else:
                neg_parts.extend(dna_neg_tokens)
        if len(boxes) >= 3:
            neg_parts.append("extra people, extra characters, extra bodies, crowd, duplicate person, extra limbs, extra arms, extra legs")
        if effective_cond_mode == "DUAL" and not re.search(
            r"\b(camera|camcorder|photographer|recording)",
            compiled_global_positive or "",
            re.IGNORECASE,
        ):
            neg_parts.append("camera, camcorder, viewfinder, REC, recording overlay, timestamp")
        compiled_global_negative = sanitize_prompt_tokens(neg_parts, remove_weights=(not supports_weights)) if effective_cond_mode == "DUAL" else ""

        # Final global "sandpaper" normalization pass (leaves individual Regional Boxes intact)
        _regional_pos_list = [
            str(v) for v in (compiled_regional_report or {}).values()
            if isinstance(v, str) and v.strip()
        ]
        compiled_global_positive, compiled_global_negative = _sandpaper_global_prompts(
            global_positive=compiled_global_positive,
            global_negative=compiled_global_negative,
            regional_positives=_regional_pos_list,
            cast_count=max(len(boxes), 1),
            family_key=family_key,
        )
        if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
            unified_slots["slot_0"]["prompt"] = compiled_global_positive

        if str(family_key or "").strip().lower() in ("ideogram4", "ideogram46") and not _is_valid_json_object_str(compiled_global_positive):
            compiled_global_positive = _format_ideogram4_json_prompt(
                compiled_global_positive=compiled_global_positive,
                clean_global_style=clean_global_style,
                regional_style_prompt=regional_style_prompt,
                boxes=boxes,
                pass0_regional_prompts=pass0_regional_prompts,
                compiled_regional_report=compiled_regional_report,
                chosen_medium=chosen_mid or "",
                env_text=rolled_env_text,
                lighting_text=rolled_light_text,
                lens_text=rolled_lens_label,
            )
            if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
                unified_slots["slot_0"]["prompt"] = compiled_global_positive
        elif str(family_key or "").strip().lower() == "newbie_image" and not _is_newbie_xml_formatted(compiled_global_positive):
            compiled_global_positive = _format_newbie_xml_prompt(
                compiled_global_positive=compiled_global_positive,
                clean_global_style=clean_global_style,
                regional_style_prompt=regional_style_prompt,
                boxes=boxes,
                pass0_regional_prompts=pass0_regional_prompts,
                compiled_regional_report=compiled_regional_report,
                env_text=rolled_env_text,
                lighting_text=rolled_light_text,
                vantage_text=rolled_vantage_label,
                lens_text=rolled_lens_label,
            )
            if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
                unified_slots["slot_0"]["prompt"] = compiled_global_positive

        base_neg_cond = list(encode_text_safe(clip, compiled_global_negative))
        final_pos_cond = list(encode_text_safe(clip, compiled_global_positive))

        telemetry_envelope = {
            "node_id": str(unique_id or ""),
            "lane": lane,
            "target_socket": target_socket,
            "active_dialect": effective_dialect,
            "positive_prompt": compiled_global_positive,
            "global_style_prompt": clean_global_style,
            "regional_style_prompt": regional_style_prompt,
            "negative_prompt": compiled_global_negative,
            "cond_mode": effective_cond_mode,
            "nag_override": nag_active_on_lane,
            "aspect_ratio": aspect_intent,
            "rolled_framing_label": rolled_framing_label,
            "rolled_shot_framing_label": rolled_shot_framing_label,
            "rolled_vantage_label": rolled_vantage_label,
            "rolled_lens_label": rolled_lens_label,
            "rolled_medium": chosen_mid or "",
            "rolled_theme": rolled_theme_id,
            "rolled_theme_label": rolled_theme_label,
            "rolled_env_id": rolled_env_id,
            "rolled_env_sublocation": rolled_env_sublocation,
            "rolled_env_tags": sorted(active_env_tags.get("tags", [])) if isinstance(active_env_tags, dict) else [],
            "rolled_linked_props": {str(k): list(v) for k, v in rolled_linked_props.items()} if isinstance(rolled_linked_props, dict) else {},
            "copycat_active": copycat_bus_active,
            "regional_manifest": manifest,
            "regional_boxes": manifest.get("boxes", []),
            "regional_prompts": compiled_regional_report,
            "pass0_regional_prompts": pass0_regional_prompts,
            "regional_lora_stack": regional_lora,
            "regional_lora_map": regional_lora_map,
            "unified_slots": unified_slots,
            "slot_style_map": dict(slot_style_map),
            "has_2d_in_photo_mode": bool(any(v == SLOT_STYLE_2D_ANIME for v in slot_style_map.values())),
            "character_lora_count": 0 if is_distant_cast_scenic else len(regional_lora_map),
            "distant_cast_fast_path": bool(is_distant_cast_scenic),
            "skip_catfishin": bool(is_distant_cast_scenic),
            "unlock_all_ratios": bool(unlock_all_ratios),
            "sequential_walk_index": sequential_walk_index,
            "catfish_manifest": catfish_manifest,
            "catfish_face_prompts": resolved_face_prompts,
            "box_count": len(boxes),
            "interactive_duo": bool(is_interactive_duo and len(boxes) == 2),
            "ambient_cast_active": bool(ambient_cast_active),
            "max_safe_cast": int((safe_cast_info or {}).get("max_safe_cast", 0)) if isinstance(safe_cast_info, dict) else 0,
            "safe_cast_aspect": str(((safe_cast_info or {}).get("dimensions") or {}).get("aspect_ratio") or aspect_intent),
            "is_armed": is_armed,
            "cast_size": cast_size,
            "content_rating": content_rating,
            "cast_pairing": cast_pairing,
            "symbiosis_active": symbiosis_active,
            "seed": seed,
            "edit_epoch": current_payload.get("edit_epoch")
        }

        regional_masks = rasterize_manifest_batch(
            manifest,
            width=1024,
            height=1024,
            aspect_ratio=aspect_intent,
            apply_painter_subtraction=True
        )
        telemetry_envelope["regional_masks_tensor"] = regional_masks

        update_bus_lane(lane, "prompting", telemetry_envelope)

        try:
            from ssg_sweep_telemetry import get_sweep_diagnostics, record_sweep_guardrail
            _sw_lip = get_sweep_diagnostics(lane=lane)
            if _sw_lip is not None:
                _cd_lip = _sw_lip.setdefault("cast_diagnostics", {})
                _cd_lip["lip_service_cast_size"] = cast_size
                _cd_lip["lip_service_final_boxes"] = len(boxes)
                _cd_lip["lip_service_max_safe_cast"] = int((safe_cast_info or {}).get("max_safe_cast", 0)) if isinstance(safe_cast_info, dict) else 0
                if is_distant_cast_scenic:
                    record_sweep_guardrail(
                        lane,
                        "lip_service",
                        "distant_cast_fast_path",
                        "Distant-cast scenic framing active; downstream V8 crops, LoRA hooks, and Catfishin' bypassed.",
                        kind="override",
                    )
                if not ambient_cast_active and str(cast_size).isdigit() and int(cast_size) >= 2 and len(boxes) != int(cast_size):
                    record_sweep_guardrail(
                        lane,
                        "lip_service",
                        "cast_box_count_mismatch",
                        f"Requested cast_size={cast_size} but Lip Service emitted {len(boxes)} regional box(es).",
                        kind="guardrail",
                    )
        except Exception:
            pass

        if final_pos_cond:
            cond_dict = final_pos_cond[0][1]
            cond_dict["ssg_aspect_intent"] = str(aspect_intent).strip().lower()
            if resolved_face_prompts:
                cond_dict["catfish_face_prompts"] = resolved_face_prompts

        try:
            PromptServer.instance.send_sync("ssg_lip_service_executed", {
                k: v for k, v in telemetry_envelope.items() if k != "regional_masks_tensor"
            })
        except Exception as e:
            print(f"[SSG Lip Service Warning] WebSocket sync broadcast fault: {e}")

        return (model, final_pos_cond, base_neg_cond, clip, int(seed))

NODE_CLASS_MAPPINGS = {
    "SSGLipService": SSGLipService
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGLipService": "SSG Lip Service"
}
