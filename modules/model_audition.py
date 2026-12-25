# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition.py
# Status: Thin Backward-Compatible Facade over modules/model_audition_engines/.
#         Standalone Multi-Family Canvas Checkpoint Bake-Off Engine (Zero BRB
#         Coupling), Matrix-Driven SFW/NSFW Dialect Presets, Published Sidecar
#         Settings -> Matrix Fallback, Selectable Base Mediums (Raw/Photo/3D/Anime),
#         Curated 5-Seed Bank, Smart LoRA Trigger/Strength Parser, VRAM/RAM Purge
#         & Sidecar-Aware Quarantine Sweep.
# ==========================================================================

from __future__ import annotations

try:
    from .model_audition_engines import (
        AUDITION_LANE,
        AUDITION_MEDIA,
        AUDITION_MEDIA_BY_KEY,
        AUDITION_NSFW_PRESETS,
        AUDITION_OUTPUT_SUBFOLDER,
        AUDITION_PRESETS,
        AUDITION_SFW_PRESETS,
        AW_BLUE,
        AW_RESET,
        AuditionBatchManager,
        CURATED_SEED_BANK,
        DEFAULT_MEDIA_KEYS,
        DEFAULT_NEGATIVE_PROMPT,
        DEFAULT_NSFW_PRESET_ID,
        DEFAULT_PONY_NEGATIVE_PROMPT,
        DEFAULT_POSITIVE_PROMPT,
        DEFAULT_PROSE_NEGATIVE_PROMPT,
        DEFAULT_SFW_PRESET_ID,
        PREVIEW_IMAGE_SUFFIXES,
        QUARANTINE_COMPANION_SUFFIXES,
        QUARANTINE_DIR_NAME,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        _AUDITION_MANAGER,
        _AUDITION_MANAGER_LOCK,
        _AUDITION_ROUTES_REGISTERED,
        _CHEST_CONFLICT_RE,
        _EYE_COLOR_CONFLICT_RE,
        _HAIR_COLOR_CONFLICT_RE,
        _HAIR_LENGTH_CONFLICT_RE,
        _HAIR_STYLE_CONFLICT_RE,
        _LORA_STRENGTH_TAG_RE,
        _LORA_STRENGTH_TEXT_RE,
        _LORA_SYNTAX_RE,
        _NOISE_TRIGGER_EXACT,
        _OUTFIT_TOKEN_RE,
        _PHYSICAL_OTHER_RE,
        _SAFE_FILENAME_RE,
        _SAFE_IMAGE_NAME_RE,
        _SAFE_SESSION_RE,
        _build_hmb_deck_json,
        _build_lip_deck_json,
        _build_lora_deck_json,
        _clean_single_trigger_token,
        _compose_medium_prompt,
        _detect_checkpoint_family,
        _extract_sidecar_creator_settings,
        _find_local_preview_path,
        _get_checkpoint_roots,
        _get_folder_roots,
        _handle_audition_image,
        _handle_audition_lora_meta,
        _handle_audition_models,
        _handle_audition_preview,
        _handle_audition_preview_prompt,
        _handle_audition_quarantine,
        _handle_audition_run,
        _handle_audition_sessions,
        _handle_audition_status,
        _handle_audition_stop,
        _is_quarantined_rel_path,
        _load_sidecar_dict_for_asset,
        _normalize_rel_path,
        _opt_float,
        _opt_int,
        _read_checkpoint_sidecar_summary,
        _read_json_file_safe,
        _read_safetensors_header_safe,
        _resolve_checkpoint_root_and_path,
        _resolve_lora_root_and_path,
        _resolve_modular_pairings,
        _resolve_non_colliding_dest,
        _sanitize_model_slug,
        _save_audition_png,
        classify_and_dedupe_lora_triggers,
        discover_checkpoints,
        evict_bus_lane_domains,
        execute_five_module_audition_render,
        extract_lora_recommended_strength,
        family_requires_empty_negative,
        find_asset_companion_files,
        find_checkpoint_companion_files,
        find_local_metadata_sidecar,
        folder_paths,
        get_audition_manager,
        get_audition_output_root,
        get_model_family_spec,
        get_presets_for_mode,
        get_sampling_defaults,
        get_target_lora_family,
        hydrate_lora_metadata,
        mm,
        parse_lora_audition_profile,
        purge_vram_and_ram,
        quarantine_asset_files,
        quarantine_checkpoints,
        register_audition_routes,
        resolve_checkpoint_sampling_settings,
        resolve_family_resolution,
        resolve_preset_id,
        resolve_selected_media,
        server,
        torch,
        translate_preset_for_family,
        update_bus_lane,
        web,
    )
except ImportError:
    from model_audition_engines import (
        AUDITION_LANE,
        AUDITION_MEDIA,
        AUDITION_MEDIA_BY_KEY,
        AUDITION_NSFW_PRESETS,
        AUDITION_OUTPUT_SUBFOLDER,
        AUDITION_PRESETS,
        AUDITION_SFW_PRESETS,
        AW_BLUE,
        AW_RESET,
        AuditionBatchManager,
        CURATED_SEED_BANK,
        DEFAULT_MEDIA_KEYS,
        DEFAULT_NEGATIVE_PROMPT,
        DEFAULT_NSFW_PRESET_ID,
        DEFAULT_PONY_NEGATIVE_PROMPT,
        DEFAULT_POSITIVE_PROMPT,
        DEFAULT_PROSE_NEGATIVE_PROMPT,
        DEFAULT_SFW_PRESET_ID,
        PREVIEW_IMAGE_SUFFIXES,
        QUARANTINE_COMPANION_SUFFIXES,
        QUARANTINE_DIR_NAME,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        _AUDITION_MANAGER,
        _AUDITION_MANAGER_LOCK,
        _AUDITION_ROUTES_REGISTERED,
        _CHEST_CONFLICT_RE,
        _EYE_COLOR_CONFLICT_RE,
        _HAIR_COLOR_CONFLICT_RE,
        _HAIR_LENGTH_CONFLICT_RE,
        _HAIR_STYLE_CONFLICT_RE,
        _LORA_STRENGTH_TAG_RE,
        _LORA_STRENGTH_TEXT_RE,
        _LORA_SYNTAX_RE,
        _NOISE_TRIGGER_EXACT,
        _OUTFIT_TOKEN_RE,
        _PHYSICAL_OTHER_RE,
        _SAFE_FILENAME_RE,
        _SAFE_IMAGE_NAME_RE,
        _SAFE_SESSION_RE,
        _build_hmb_deck_json,
        _build_lip_deck_json,
        _build_lora_deck_json,
        _clean_single_trigger_token,
        _compose_medium_prompt,
        _detect_checkpoint_family,
        _extract_sidecar_creator_settings,
        _find_local_preview_path,
        _get_checkpoint_roots,
        _get_folder_roots,
        _handle_audition_image,
        _handle_audition_lora_meta,
        _handle_audition_models,
        _handle_audition_preview,
        _handle_audition_preview_prompt,
        _handle_audition_quarantine,
        _handle_audition_run,
        _handle_audition_sessions,
        _handle_audition_status,
        _handle_audition_stop,
        _is_quarantined_rel_path,
        _load_sidecar_dict_for_asset,
        _normalize_rel_path,
        _opt_float,
        _opt_int,
        _read_checkpoint_sidecar_summary,
        _read_json_file_safe,
        _read_safetensors_header_safe,
        _resolve_checkpoint_root_and_path,
        _resolve_lora_root_and_path,
        _resolve_modular_pairings,
        _resolve_non_colliding_dest,
        _sanitize_model_slug,
        _save_audition_png,
        classify_and_dedupe_lora_triggers,
        discover_checkpoints,
        evict_bus_lane_domains,
        execute_five_module_audition_render,
        extract_lora_recommended_strength,
        family_requires_empty_negative,
        find_asset_companion_files,
        find_checkpoint_companion_files,
        find_local_metadata_sidecar,
        folder_paths,
        get_audition_manager,
        get_audition_output_root,
        get_model_family_spec,
        get_presets_for_mode,
        get_sampling_defaults,
        get_target_lora_family,
        hydrate_lora_metadata,
        mm,
        parse_lora_audition_profile,
        purge_vram_and_ram,
        quarantine_asset_files,
        quarantine_checkpoints,
        register_audition_routes,
        resolve_checkpoint_sampling_settings,
        resolve_family_resolution,
        resolve_preset_id,
        resolve_selected_media,
        server,
        torch,
        translate_preset_for_family,
        update_bus_lane,
        web,
    )


# ==========================================================================
# WIRELESS CANVAS NODE (`SSGModelAudition`)
# ==========================================================================


class SSGModelAudition:
    """
    Standalone canvas-only checkpoint bake-off & visual culling node.
    Zero dependency on The Big Red Button or Reaper strike state.
    Executes Model Omnibus -> Single LoRA Toolbox -> Lip Service -> Hold My Beer -> Money Shot
    grouped by Base Medium (Photorealism -> 3D CGI -> Anime) on isolated AUDITION_LANE = 98.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ()
    RETURN_NAMES = ()
    FUNCTION = "sync_audition_deck"
    OUTPUT_NODE = True
    CATEGORY = "SSG Network Logic/Audition"

    def sync_audition_deck(self, deck_config: str = "{}", unique_id=None, **kwargs):
        mgr = get_audition_manager()
        return {"ui": {"audition_status": [mgr.get_status(include_sessions=False)]}, "result": ()}


NODE_CLASS_MAPPINGS = {
    "SSGModelAudition": SSGModelAudition,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGModelAudition": "SSG Model Audition",
}

try:
    register_audition_routes()
except Exception as _aud_init_err:
    print(f"{AW_BLUE}[SSG Model Audition Warning]{AW_RESET} Deferred route registration: {_aud_init_err}")
