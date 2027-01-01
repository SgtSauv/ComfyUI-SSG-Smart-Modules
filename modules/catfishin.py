# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin.py
# Status: Production Industrial Grade. Native Model Isolation, Zero-Bleed Model Cloning, Deterministic 3-Tier Macro-to-Micro Expression Engine, Slot A-D Dialect Compiler, Screen-Space Centroid/IoBA Matching, Anti-Double-Dipping LoRA Scoping, and Native VRAM Safeguards.
# ==========================================================================

import os
import re
import gc
import json
import torch
import torch.nn.functional as F
import numpy as np
import cv2

import folder_paths
import comfy.samplers
import comfy.sample
import comfy.sd
import comfy.utils
import comfy.model_management as mm
import nodes
from server import PromptServer
from aiohttp import web

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    parse_bus_lane,
    update_bus_lane,
    encode_text_safe,
    sanitize_prompt_tokens,
    unpack_image_batch,
    repack_image_batch,
    get_expression_matrix,
    get_user_ssg_dir,
    save_module_defaults,
)
from ssg_model_matrix import (
    get_model_family_spec,
)
from ssg_dit_head_refiner import (
    should_run_dit_head_refiner,
    refine_dit_multi_cast_heads,
)
try:
    from ssg_weight_resolver import (
        clear_weight_override,
        get_weight_override,
        normalize_slot_key,
        rank_yolo_weights,
        resolve_best_yolo,
        save_weight_override,
    )
except ImportError:
    from ..data.core.ssg_weight_resolver import (
        clear_weight_override,
        get_weight_override,
        normalize_slot_key,
        rank_yolo_weights,
        resolve_best_yolo,
        save_weight_override,
    )
try:
    from .spit_shine import (
        assign_face_crops_to_slots as _spit_assign_face_crops_to_slots,
        match_face_crop_to_slot as _spit_match_face_crop_to_slot,
        bind_face_crop_conditioning as _spit_bind_face_crop_conditioning,
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )
except ImportError:
    from spit_shine import (
        assign_face_crops_to_slots as _spit_assign_face_crops_to_slots,
        match_face_crop_to_slot as _spit_match_face_crop_to_slot,
        bind_face_crop_conditioning as _spit_bind_face_crop_conditioning,
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )

try:
    from .hmb_engines.ideogram_scheduler import IDEOGRAM_46_SCHEDULER_NAME
except ImportError:
    from hmb_engines.ideogram_scheduler import IDEOGRAM_46_SCHEDULER_NAME

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False

# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_catfishin",
    "display_name": "Catfishin'",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "image", "type": "IMAGE"},
        {"name": "model", "type": "MODEL"},
        {"name": "clip", "type": "CLIP"},
        {"name": "vae", "type": "VAE"},
        {"name": "seed_in", "type": "INT", "optional": True}
    ],
    "outputs": [
        {"name": "image", "type": "IMAGE", "fallback": "image"}
    ]
}

# ==========================================================================
# 1B. DETECTOR REGISTRY, DOWNLOAD HELPERS & SAMPLER MEMORY (Re-exported)
# ==========================================================================
try:
    from .catfishin_engines import (
        ANIME_ARCH_TOKENS,
        BEST_PACK_WINNERS,
        BODY_BOORU_EXACT,
        BODY_CLAUSE_RE,
        CAT_MEMORY_DIR,
        CAT_MEMORY_FILE,
        DETECTOR_FALLBACK_CHAINS,
        DOMAIN_NOISE_RE,
        DOMAIN_PATTERNS,
        EYE_AREA_TEXT_RE,
        EYE_COLOR_RE,
        EYE_MOUTH_ZONE_RATIO,
        EYE_OCCLUSION_RE,
        MODEL_ENDPOINTS,
        RAW_LORA_SYNTAX_RE,
        REALISM_ARCH_TOKENS,
        _SEGM_NAME_RE,
        _collect_installed_yolo_files,
        _download_single_detector,
        _get_target_yolo_dir,
        _is_segm_model_name,
        _load_all_cat_pairings,
        _mirror_segm_models_from_bbox,
        _stream_download_file,
        _validate_pt_file,
        apply_detailer_lora_stack as _engine_apply_detailer_lora_stack,
        apply_embedded_guidance as _engine_apply_embedded_guidance,
        apply_flowmatch_shift_patcher as _engine_apply_flowmatch_shift_patcher,
        apply_model_sampling_patchers as _engine_apply_model_sampling_patchers,
        assign_faces_to_boxes as _engine_assign_faces_to_boxes,
        collect_active_regional_boxes as _engine_collect_active_regional_boxes,
        collect_detailer_triggers as _engine_collect_detailer_triggers,
        collect_eye_descriptors_from_dna as _engine_collect_eye_descriptors_from_dna,
        collect_inherited_eye_descriptors as _engine_collect_inherited_eye_descriptors,
        collect_salon_card_blobs as _engine_collect_salon_card_blobs,
        compile_face_prompt as _engine_compile_face_prompt,
        compile_salon_eye_tokens as _engine_compile_salon_eye_tokens,
        compile_salon_state_tokens as _engine_compile_salon_state_tokens,
        compile_salon_station_phrase as _engine_compile_salon_station_phrase,
        create_face_mask as _engine_create_face_mask,
        extract_dna_prompt as _engine_extract_dna_prompt,
        extract_domain_prompt_tokens as _engine_extract_domain_prompt_tokens,
        extract_eye_color_descriptors as _engine_extract_eye_color_descriptors,
        extract_eye_masks_on_crop as _engine_extract_eye_masks_on_crop,
        extract_lora_identity_tokens as _engine_extract_lora_identity_tokens,
        extract_manual_chip_tokens as _engine_extract_manual_chip_tokens,
        extract_salon_item_token as _engine_extract_salon_item_token,
        find_yolo_model_path,
        get_decks_dir as _engine_get_decks_dir,
        get_default_eyes_prompt as _engine_get_default_eyes_prompt,
        get_fallback_chain as _engine_get_fallback_chain,
        get_yolo_models as _engine_get_yolo_models,
        get_yolo_search_dirs,
        has_active_salon_cosmetics as _engine_has_active_salon_cosmetics,
        has_eye_area_cosmetics as _engine_has_eye_area_cosmetics,
        has_eye_occlusion_or_override as _engine_has_eye_occlusion_or_override,
        is_anime_architecture,
        is_eye_box_valid_in_faces as _engine_is_eye_box_valid_in_faces,
        is_global_character_lora as _engine_is_global_character_lora,
        is_salon_station_active as _engine_is_salon_station_active,
        load_catfishin_memory,
        load_json_deck as _engine_load_json_deck,
        load_selected_yolo as _engine_load_selected_yolo,
        locate_face_bboxes as _engine_locate_face_bboxes,
        lookup_card_token as _engine_lookup_card_token,
        lookup_salon_token as _engine_lookup_salon_token,
        match_face_to_box as _engine_match_face_to_box,
        normalize_bhwc_rgb as _engine_normalize_bhwc_rgb,
        prepare_dit_conditioning as _engine_prepare_dit_conditioning,
        publish_detailer_telemetry_and_defaults as _engine_publish_detailer_telemetry_and_defaults,
        register_detector_routes,
        register_sampler_memory_routes,
        reset_catfishin_memory,
        resolve_box_prompt as _engine_resolve_box_prompt,
        resolve_crop_domain_context as _engine_resolve_crop_domain_context,
        resolve_detector_model as _engine_resolve_detector_model,
        resolve_dit_context as _engine_resolve_dit_context,
        resolve_face_enabled as _engine_resolve_face_enabled,
        resolve_heterochromia_eye_prompts as _engine_resolve_heterochromia_eye_prompts,
        resolve_lora_path as _engine_resolve_lora_path,
        resolve_slot_best_on_disk as _engine_resolve_slot_best_on_disk,
        run_detailer_pass as _engine_run_detailer_pass,
        run_dit_head_refiner_if_needed as _engine_run_dit_head_refiner_if_needed,
        run_extremity_passes as _engine_run_extremity_passes,
        run_face_crop_loop as _engine_run_face_crop_loop,
        sanitize_dna_for_face_crop as _engine_sanitize_dna_for_face_crop,
        save_catfishin_memory,
    )
except ImportError:
    from catfishin_engines import (
        ANIME_ARCH_TOKENS,
        BEST_PACK_WINNERS,
        BODY_BOORU_EXACT,
        BODY_CLAUSE_RE,
        CAT_MEMORY_DIR,
        CAT_MEMORY_FILE,
        DETECTOR_FALLBACK_CHAINS,
        DOMAIN_NOISE_RE,
        DOMAIN_PATTERNS,
        EYE_AREA_TEXT_RE,
        EYE_COLOR_RE,
        EYE_MOUTH_ZONE_RATIO,
        EYE_OCCLUSION_RE,
        MODEL_ENDPOINTS,
        RAW_LORA_SYNTAX_RE,
        REALISM_ARCH_TOKENS,
        _SEGM_NAME_RE,
        _collect_installed_yolo_files,
        _download_single_detector,
        _get_target_yolo_dir,
        _is_segm_model_name,
        _load_all_cat_pairings,
        _mirror_segm_models_from_bbox,
        _stream_download_file,
        _validate_pt_file,
        apply_detailer_lora_stack as _engine_apply_detailer_lora_stack,
        apply_embedded_guidance as _engine_apply_embedded_guidance,
        apply_flowmatch_shift_patcher as _engine_apply_flowmatch_shift_patcher,
        apply_model_sampling_patchers as _engine_apply_model_sampling_patchers,
        assign_faces_to_boxes as _engine_assign_faces_to_boxes,
        collect_active_regional_boxes as _engine_collect_active_regional_boxes,
        collect_detailer_triggers as _engine_collect_detailer_triggers,
        collect_eye_descriptors_from_dna as _engine_collect_eye_descriptors_from_dna,
        collect_inherited_eye_descriptors as _engine_collect_inherited_eye_descriptors,
        collect_salon_card_blobs as _engine_collect_salon_card_blobs,
        compile_face_prompt as _engine_compile_face_prompt,
        compile_salon_eye_tokens as _engine_compile_salon_eye_tokens,
        compile_salon_state_tokens as _engine_compile_salon_state_tokens,
        compile_salon_station_phrase as _engine_compile_salon_station_phrase,
        create_face_mask as _engine_create_face_mask,
        extract_dna_prompt as _engine_extract_dna_prompt,
        extract_domain_prompt_tokens as _engine_extract_domain_prompt_tokens,
        extract_eye_color_descriptors as _engine_extract_eye_color_descriptors,
        extract_eye_masks_on_crop as _engine_extract_eye_masks_on_crop,
        extract_lora_identity_tokens as _engine_extract_lora_identity_tokens,
        extract_manual_chip_tokens as _engine_extract_manual_chip_tokens,
        extract_salon_item_token as _engine_extract_salon_item_token,
        find_yolo_model_path,
        get_decks_dir as _engine_get_decks_dir,
        get_default_eyes_prompt as _engine_get_default_eyes_prompt,
        get_fallback_chain as _engine_get_fallback_chain,
        get_yolo_models as _engine_get_yolo_models,
        get_yolo_search_dirs,
        has_active_salon_cosmetics as _engine_has_active_salon_cosmetics,
        has_eye_area_cosmetics as _engine_has_eye_area_cosmetics,
        has_eye_occlusion_or_override as _engine_has_eye_occlusion_or_override,
        is_anime_architecture,
        is_eye_box_valid_in_faces as _engine_is_eye_box_valid_in_faces,
        is_global_character_lora as _engine_is_global_character_lora,
        is_salon_station_active as _engine_is_salon_station_active,
        load_catfishin_memory,
        load_json_deck as _engine_load_json_deck,
        load_selected_yolo as _engine_load_selected_yolo,
        locate_face_bboxes as _engine_locate_face_bboxes,
        lookup_card_token as _engine_lookup_card_token,
        lookup_salon_token as _engine_lookup_salon_token,
        match_face_to_box as _engine_match_face_to_box,
        normalize_bhwc_rgb as _engine_normalize_bhwc_rgb,
        prepare_dit_conditioning as _engine_prepare_dit_conditioning,
        publish_detailer_telemetry_and_defaults as _engine_publish_detailer_telemetry_and_defaults,
        register_detector_routes,
        register_sampler_memory_routes,
        reset_catfishin_memory,
        resolve_box_prompt as _engine_resolve_box_prompt,
        resolve_crop_domain_context as _engine_resolve_crop_domain_context,
        resolve_detector_model as _engine_resolve_detector_model,
        resolve_dit_context as _engine_resolve_dit_context,
        resolve_face_enabled as _engine_resolve_face_enabled,
        resolve_heterochromia_eye_prompts as _engine_resolve_heterochromia_eye_prompts,
        resolve_lora_path as _engine_resolve_lora_path,
        resolve_slot_best_on_disk as _engine_resolve_slot_best_on_disk,
        run_detailer_pass as _engine_run_detailer_pass,
        run_dit_head_refiner_if_needed as _engine_run_dit_head_refiner_if_needed,
        run_extremity_passes as _engine_run_extremity_passes,
        run_face_crop_loop as _engine_run_face_crop_loop,
        sanitize_dna_for_face_crop as _engine_sanitize_dna_for_face_crop,
        save_catfishin_memory,
    )

register_detector_routes()
register_sampler_memory_routes()

# ==========================================================================
# 2. STANDALONE MODULE EXECUTION CONTROLLER (THIN FACADE)
# ==========================================================================

class SSGCatfishin:
    """
    SSG Catfishin'
    Zero-wire surgical face inpainting engine. Features YOLO candidate detection,
    screen-space centroid/IoBA bounding-box association, dynamic isolated model
    cloning with zero cross-contamination, hierarchical Slot A-D expression
    compilation with token budget enforcement, and native VRAM safeguards.
    Heavy subsystems live under modules/catfishin_engines/.
    """
    _cached_decks = {}
    _decks_dir = None

    _EYE_OCCLUSION_RE = EYE_OCCLUSION_RE
    _EYE_AREA_TEXT_RE = EYE_AREA_TEXT_RE
    _RAW_LORA_SYNTAX_RE = RAW_LORA_SYNTAX_RE
    _BODY_CLAUSE_RE = BODY_CLAUSE_RE
    _BODY_BOORU_EXACT = BODY_BOORU_EXACT
    _EYE_COLOR_RE = EYE_COLOR_RE
    _EYE_MOUTH_ZONE_RATIO = EYE_MOUTH_ZONE_RATIO
    _DOMAIN_NOISE_RE = DOMAIN_NOISE_RE
    _DOMAIN_PATTERNS = DOMAIN_PATTERNS

    @classmethod
    def _get_decks_dir(cls):
        if cls._decks_dir is None:
            cls._decks_dir = _engine_get_decks_dir()
        return cls._decks_dir

    @classmethod
    def _load_json_deck(cls, filename):
        return _engine_load_json_deck(filename, cache=cls._cached_decks, decks_dir=cls._get_decks_dir())

    @classmethod
    def _get_yolo_search_dirs(cls):
        return get_yolo_search_dirs()

    @classmethod
    def _find_yolo_model_path(cls, model_filename):
        return find_yolo_model_path(model_filename)

    @classmethod
    def _resolve_slot_best_on_disk(
        cls,
        category: str,
        arch_key: str = "",
        model_name: str = "",
        telemetry_path: str = None,
    ):
        return _engine_resolve_slot_best_on_disk(
            category,
            arch_key=arch_key,
            model_name=model_name,
            telemetry_path=telemetry_path,
            search_dirs_fn=cls._get_yolo_search_dirs,
        )

    @classmethod
    def _get_fallback_chain(cls, category: str, arch_key: str = "", model_name: str = "") -> list:
        return _engine_get_fallback_chain(category, arch_key=arch_key, model_name=model_name)

    @classmethod
    def resolve_detector_model(
        cls,
        category: str,
        requested_model: str,
        arch_key: str = "",
        model_name: str = "",
        auto_arch_route: bool = False,
        telemetry_path: str = None,
    ):
        return _engine_resolve_detector_model(
            category,
            requested_model,
            arch_key=arch_key,
            model_name=model_name,
            auto_arch_route=auto_arch_route,
            telemetry_path=telemetry_path,
            fallback_chain_fn=cls._get_fallback_chain,
            slot_best_fn=cls._resolve_slot_best_on_disk,
            find_path_fn=cls._find_yolo_model_path,
        )

    def __init__(self):
        self._cached_yolo_name = None
        self._cached_yolo_model = None

    @classmethod
    def get_yolo_models(cls):
        return _engine_get_yolo_models(search_dirs_fn=cls._get_yolo_search_dirs)

    @classmethod
    def INPUT_TYPES(cls):
        yolo_list = cls.get_yolo_models()
        default_yolo = "AUTO"
        available_schedulers = list(comfy.samplers.KSampler.SCHEDULERS)
        if IDEOGRAM_46_SCHEDULER_NAME not in available_schedulers:
            available_schedulers.append(IDEOGRAM_46_SCHEDULER_NAME)

        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "bypass": ("BOOLEAN", {"default": False}),

                "yolo_model": (yolo_list, {"default": default_yolo}),
                "max_faces": ("INT", {"default": 4, "min": 1, "max": 10, "step": 1}),
                "face_order": (["largest_first", "left_to_right"], {"default": "largest_first"}),
                "guide_size": ("INT", {"default": 1024, "min": 256, "max": 2048, "step": 64}),
                "bbox_crop_factor": ("FLOAT", {"default": 2.8, "min": 1.0, "max": 6.0, "step": 0.1}),
                "bbox_dilation": ("INT", {"default": 8, "min": 0, "max": 64, "step": 1}),
                "feather": ("INT", {"default": 24, "min": 0, "max": 64, "step": 1}),

                "steps": ("INT", {"default": 6, "min": 1, "max": 50, "step": 1}),
                "cfg": ("FLOAT", {"default": 3.0, "min": 1.0, "max": 20.0, "step": 0.1}),
                "denoise": ("FLOAT", {"default": 0.28, "min": 0.05, "max": 1.0, "step": 0.01}),
                "sampler_name": (comfy.samplers.KSampler.SAMPLERS, {"default": "euler"}),
                "scheduler": (available_schedulers, {"default": "simple"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "control_after_generate": True}),

                "compiled_positive": ("STRING", {"default": ""}),
                "compiled_negative": ("STRING", {"default": ""}),
                "salon_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "image": ("IMAGE",),
                "model": ("MODEL",),
                "clip": ("CLIP",),
                "vae": ("VAE",),
                "seed_in": ("INT", {"forceInput": True})
            },
            "hidden": {
                "unique_id": "UNIQUE_ID"
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "detail_face"
    CATEGORY = "SSG Network Logic/Modules"


    def _load_selected_yolo(self, model_filename):
        return _engine_load_selected_yolo(
            self,
            model_filename,
            ultralytics_available=ULTRALYTICS_AVAILABLE,
            yolo_cls=globals().get("YOLO"),
        )

    def _locate_face_bboxes(self, img_np_h_w_c, yolo_model_name, max_faces=4, face_order="largest_first", min_face_size=48, return_masks=False):
        return _engine_locate_face_bboxes(
            self, img_np_h_w_c, yolo_model_name,
            max_faces=max_faces, face_order=face_order,
            min_face_size=min_face_size, return_masks=return_masks,
        )

    def _create_face_mask(self, crop_w, crop_h, bx_rel, by_rel, bw_rel, bh_rel, dilation, feather):
        return _engine_create_face_mask(crop_w, crop_h, bx_rel, by_rel, bw_rel, bh_rel, dilation, feather)

    def _collect_active_regional_boxes(self, effective_telemetry, lane_lora_info=None):
        return _engine_collect_active_regional_boxes(effective_telemetry, lane_lora_info=lane_lora_info)

    def _match_face_to_box(self, norm_cx, norm_cy, norm_bbox, regional_boxes):
        return _engine_match_face_to_box(norm_cx, norm_cy, norm_bbox, regional_boxes)

    def _assign_faces_to_boxes(self, detected_faces, img_w, img_h, regional_boxes, segmented_slot_masks=None):
        return _engine_assign_faces_to_boxes(detected_faces, img_w, img_h, regional_boxes, segmented_slot_masks=segmented_slot_masks)

    def _resolve_lora_path(self, lora_file):
        return _engine_resolve_lora_path(lora_file)

    def _apply_detailer_lora_stack(self, working_model, working_clip, detailer_loras):
        return _engine_apply_detailer_lora_stack(
            working_model, working_clip, detailer_loras,
            resolve_lora_path_fn=self._resolve_lora_path,
        )

    def _extract_dna_prompt(self, dna_payload, is_tag_dialect=False):
        return _engine_extract_dna_prompt(dna_payload, is_tag_dialect=is_tag_dialect)

    @classmethod
    def _is_eye_box_valid_in_faces(cls, eye_bbox, face_bboxes):
        return _engine_is_eye_box_valid_in_faces(eye_bbox, face_bboxes)

    @staticmethod
    def _get_default_eyes_prompt(is_tag_dialect=False):
        return _engine_get_default_eyes_prompt(is_tag_dialect=is_tag_dialect)

    @classmethod
    def _extract_eye_color_descriptors(cls, raw_prompt, is_tag_dialect=False):
        return _engine_extract_eye_color_descriptors(raw_prompt, is_tag_dialect=is_tag_dialect)

    def _collect_eye_descriptors_from_dna(self, dna_payload, is_tag_dialect=False):
        return _engine_collect_eye_descriptors_from_dna(dna_payload, is_tag_dialect=is_tag_dialect)

    def _collect_inherited_eye_descriptors(
        self,
        effective_telemetry=None,
        regional_boxes=None,
        face_to_box=None,
        compiled_positive="",
        parsed_salon_cfg=None,
        is_tag_dialect=False,
    ):
        return _engine_collect_inherited_eye_descriptors(
            effective_telemetry=effective_telemetry,
            regional_boxes=regional_boxes,
            face_to_box=face_to_box,
            compiled_positive=compiled_positive,
            parsed_salon_cfg=parsed_salon_cfg,
            is_tag_dialect=is_tag_dialect,
        )

    @classmethod
    def _extract_domain_prompt_tokens(cls, raw_prompt, domain, is_tag_dialect=False):
        return _engine_extract_domain_prompt_tokens(raw_prompt, domain, is_tag_dialect=is_tag_dialect)

    @staticmethod
    def _resolve_box_prompt(matched_box, effective_telemetry):
        return _engine_resolve_box_prompt(matched_box, effective_telemetry)

    def _extract_manual_chip_tokens(self, parsed_salon_cfg, is_tag_dialect=False, include_micro=True):
        return _engine_extract_manual_chip_tokens(
            parsed_salon_cfg, is_tag_dialect=is_tag_dialect,
            include_micro=include_micro, load_deck_fn=self._load_json_deck,
        )

    def _resolve_crop_domain_context(
        self,
        pass_type,
        norm_cx,
        norm_cy,
        norm_bbox,
        regional_boxes,
        effective_telemetry,
        lane_lora_info,
        is_tag_dialect=False,
        segmented_slot_masks=None,
        raw_bbox_px=None,
        img_w=1024,
        img_h=1024,
    ):
        return _engine_resolve_crop_domain_context(
            pass_type,
            norm_cx,
            norm_cy,
            norm_bbox,
            regional_boxes,
            effective_telemetry,
            lane_lora_info,
            is_tag_dialect=is_tag_dialect,
            segmented_slot_masks=segmented_slot_masks,
            raw_bbox_px=raw_bbox_px,
            img_w=img_w,
            img_h=img_h,
            match_box_fn=self._match_face_to_box,
            resolve_box_prompt_fn=self._resolve_box_prompt,
            extract_dna_fn=self._extract_dna_prompt,
            extract_lora_id_fn=self._extract_lora_identity_tokens,
            extract_eye_desc_fn=self._extract_eye_color_descriptors,
            extract_domain_fn=self._extract_domain_prompt_tokens,
            collect_dna_eye_fn=self._collect_eye_descriptors_from_dna,
        )

    def _sanitize_dna_for_face_crop(self, dna_text, strip_eye_color=False):
        return _engine_sanitize_dna_for_face_crop(dna_text, strip_eye_color=strip_eye_color)

    def _extract_lora_identity_tokens(self, lora_item, include_gender_tag=False, fallback_gender=None):
        return _engine_extract_lora_identity_tokens(
            lora_item, include_gender_tag=include_gender_tag, fallback_gender=fallback_gender,
        )

    def _is_global_character_lora(self, lora_item):
        return _engine_is_global_character_lora(lora_item)

    def _collect_detailer_triggers(self, detailer_loras):
        return _engine_collect_detailer_triggers(detailer_loras)

    def _lookup_card_token(self, deck, section_id, card_id, dialect_key):
        return _engine_lookup_card_token(deck, section_id, card_id, dialect_key)

    def _lookup_salon_token(self, deck, style_id, dialect_key):
        return _engine_lookup_salon_token(deck, style_id, dialect_key)

    @staticmethod
    def _is_salon_station_active(st_val):
        return _engine_is_salon_station_active(st_val)

    def _has_active_salon_cosmetics(self, parsed_salon_cfg):
        return _engine_has_active_salon_cosmetics(parsed_salon_cfg, station_active_fn=self._is_salon_station_active)

    def _collect_salon_card_blobs(self, salon_state, keys=("accents", "visages")):
        return _engine_collect_salon_card_blobs(salon_state, keys=keys, load_deck_fn=self._load_json_deck)

    def _has_eye_occlusion_or_override(self, parsed_salon_cfg, compiled_positive=""):
        return _engine_has_eye_occlusion_or_override(
            parsed_salon_cfg, compiled_positive=compiled_positive,
            collect_blobs_fn=self._collect_salon_card_blobs,
        )

    def _has_eye_area_cosmetics(self, parsed_salon_cfg, compiled_positive=""):
        return _engine_has_eye_area_cosmetics(
            parsed_salon_cfg, compiled_positive=compiled_positive,
            station_active_fn=self._is_salon_station_active,
            collect_blobs_fn=self._collect_salon_card_blobs,
        )

    def _compile_face_prompt(self, macro_expression, active_dialect="standard_prose", salon_config=None):
        return _engine_compile_face_prompt(
            macro_expression, active_dialect=active_dialect, salon_config=salon_config,
            load_deck_fn=self._load_json_deck,
            lookup_card_fn=self._lookup_card_token,
            compile_salon_state_fn=self._compile_salon_state_tokens,
        )

    @staticmethod
    def _extract_salon_item_token(item_obj, is_tag_dialect=False):
        return _engine_extract_salon_item_token(item_obj, is_tag_dialect=is_tag_dialect)

    def _compile_salon_station_phrase(self, salon_deck, st_key, st_state, is_tag_dialect=False):
        return _engine_compile_salon_station_phrase(
            salon_deck, st_key, st_state, is_tag_dialect=is_tag_dialect,
            extract_item_fn=self._extract_salon_item_token,
        )

    def _extract_eye_masks_on_crop(
        self,
        crop_np_h_w_c,
        detector_name="AUTO",
        feather_px=4,
        face_box_in_crop=None,
    ):
        return _engine_extract_eye_masks_on_crop(
            self, crop_np_h_w_c, detector_name=detector_name,
            feather_px=feather_px, face_box_in_crop=face_box_in_crop,
        )

    def _compile_salon_state_tokens(self, salon_config, is_tag_dialect=False):
        return _engine_compile_salon_state_tokens(
            salon_config, is_tag_dialect=is_tag_dialect,
            load_deck_fn=self._load_json_deck,
            lookup_card_fn=self._lookup_card_token,
            extract_item_fn=self._extract_salon_item_token,
            compile_station_fn=self._compile_salon_station_phrase,
        )

    def _compile_salon_eye_tokens(self, salon_config, is_tag_dialect=False, include_optics=True):
        return _engine_compile_salon_eye_tokens(
            salon_config, is_tag_dialect=is_tag_dialect, include_optics=include_optics,
            load_deck_fn=self._load_json_deck,
            lookup_card_fn=self._lookup_card_token,
            compile_station_fn=self._compile_salon_station_phrase,
        )

    def _resolve_heterochromia_eye_prompts(self, salon_config, active_dialect="standard_prose"):
        return _engine_resolve_heterochromia_eye_prompts(
            salon_config, active_dialect=active_dialect,
            load_deck_fn=self._load_json_deck,
            lookup_card_fn=self._lookup_card_token,
        )

    def _apply_embedded_guidance(self, cond_payload, emb_guidance: float):
        return _engine_apply_embedded_guidance(cond_payload, emb_guidance)

    def _prepare_dit_conditioning(self, pos_cond, neg_cond, spec, emb_guidance: float = 0.0, nag_enabled: bool = False):
        return _engine_prepare_dit_conditioning(
            pos_cond, neg_cond, spec,
            emb_guidance=emb_guidance, nag_enabled=nag_enabled,
            apply_guidance_fn=self._apply_embedded_guidance,
        )

    def _resolve_dit_context(self, lane, parsed_salon_cfg=None, model=None):
        return _engine_resolve_dit_context(lane, parsed_salon_cfg=parsed_salon_cfg, model=model)

    def _apply_model_sampling_patchers(
        self,
        patched_model,
        spec,
        flow_shift: float = 0.0,
        width: int = 1024,
        height: int = 1024,
        v_prediction: bool = False,
        ztsnr: bool = True,
    ):
        return _engine_apply_model_sampling_patchers(
            patched_model, spec,
            flow_shift=flow_shift, width=width, height=height,
            v_prediction=v_prediction, ztsnr=ztsnr,
            apply_flowmatch_fn=self._apply_flowmatch_shift_patcher,
        )

    @staticmethod
    def _resolve_face_enabled(parsed_salon_cfg, extremity_cfg=None) -> bool:
        return _engine_resolve_face_enabled(parsed_salon_cfg, extremity_cfg=extremity_cfg)

    def _apply_flowmatch_shift_patcher(self, patched_model, spec, flow_shift: float = 0.0, width: int = 1024, height: int = 1024):
        return _engine_apply_flowmatch_shift_patcher(
            patched_model, spec, flow_shift=flow_shift, width=width, height=height,
        )

    @staticmethod
    def _normalize_bhwc_rgb(tensor):
        return _engine_normalize_bhwc_rgb(tensor)

    def _run_detailer_pass(
        self,
        canvas,
        model,
        clip,
        vae,
        pass_type,
        cfg_dict,
        guide_size,
        steps_int,
        cfg_scalar,
        sampler_name,
        scheduler,
        base_seed,
        neg_str,
        custom_prompts_by_idx=None,
        dit_ctx=None,
        detailer_loras=None,
        max_faces=4,
        detected_faces=None,
        regional_boxes=None,
        effective_telemetry=None,
        lane_lora_info=None,
        is_tag_dialect=False,
        segmented_slot_masks=None,
    ):
        return _engine_run_detailer_pass(
            self,
            canvas,
            model,
            clip,
            vae,
            pass_type,
            cfg_dict,
            guide_size,
            steps_int,
            cfg_scalar,
            sampler_name,
            scheduler,
            base_seed,
            neg_str,
            custom_prompts_by_idx=custom_prompts_by_idx,
            dit_ctx=dit_ctx,
            detailer_loras=detailer_loras,
            max_faces=max_faces,
            detected_faces=detected_faces,
            regional_boxes=regional_boxes,
            effective_telemetry=effective_telemetry,
            lane_lora_info=lane_lora_info,
            is_tag_dialect=is_tag_dialect,
            segmented_slot_masks=segmented_slot_masks,
        )

    def detail_face(
        self, image=None, model=None, clip=None, vae=None, bypass=False,
        yolo_model="AUTO", max_faces=4, face_order="largest_first",
        guide_size=1024, bbox_crop_factor=2.8, bbox_dilation=8, feather=24,
        steps=6, cfg=3.0, denoise=0.28, sampler_name="euler", scheduler="simple", seed=0,
        compiled_positive="", compiled_negative="", salon_config="{}", target_socket="None",
        seed_in=None, unique_id=None, min_face_size=48, **kwargs
    ):
        parsed_salon_cfg = {}
        if salon_config:
            try:
                parsed_salon_cfg = json.loads(salon_config) if isinstance(salon_config, str) else salon_config
            except Exception:
                parsed_salon_cfg = {}
        if not isinstance(parsed_salon_cfg, dict):
            parsed_salon_cfg = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=parsed_salon_cfg)
        exec_seed = int(seed_in) if seed_in is not None else int(seed)
        is_bypassed = str(bypass).strip().lower() in ("true", "1")

        if image is None:
            empty_tensor = torch.zeros((1, 512, 512, 3), dtype=torch.float32)
            return (empty_tensor,)

        if is_bypassed or model is None or vae is None or clip is None:
            bypass_payload = {
                "node_id": str(unique_id) if unique_id is not None else None,
                "lane": int(lane),
                "bypassed": bool(is_bypassed),
                "enabled": False,
                "detector": str(yolo_model),
                "max_faces": int(max_faces),
                "face_order": str(face_order),
                "compiled_positive": str(compiled_positive),
                "compiled_negative": str(compiled_negative),
                "active_passes": [],
                "detailer_lora_count": 0
            }
            update_bus_lane(lane, "detailers", {"catfishin": bypass_payload})
            try:
                PromptServer.instance.send_sync("ssg_catfishin_status", bypass_payload)
            except Exception:
                pass
            return (image,)

        # ── 1. INGEST TELEMETRY & CONTRACT RESOLUTION ──
        effective_telemetry = SSG_BACKEND_BUS.get(lane, {}).get("prompting", {})
        dit_ctx = self._resolve_dit_context(lane, parsed_salon_cfg, model=model)

        is_standalone = str(target_socket or "").strip() in ("", "None", "No Sockets Available", "Unbound")
        lane_lora_info = {}
        detailer_loras = []
        if not is_standalone and lane > 0:
            bus_loras_info = SSG_BACKEND_BUS.get(lane, {}).get("loras", {})
            if isinstance(bus_loras_info, dict):
                lane_lora_info = bus_loras_info
                raw_detailer_stack = bus_loras_info.get("detailer_stack", [])
                if isinstance(raw_detailer_stack, list):
                    detailer_loras = raw_detailer_stack
        detailer_trigger_tokens = self._collect_detailer_triggers(detailer_loras)

        global_cfg = effective_telemetry.get("global", {})
        active_dialect = (
            global_cfg.get("prompt_dialect")
            or effective_telemetry.get("active_dialect")
            or (getattr(dit_ctx.get("spec"), "prompt_dialect", None) if isinstance(dit_ctx, dict) else None)
            or "standard_prose"
        )

        # Collect all active regional boxes (1..6) deterministically without off-by-one truncation
        regional_boxes = self._collect_active_regional_boxes(effective_telemetry, lane_lora_info=lane_lora_info)

        neg_str = sanitize_prompt_tokens([compiled_negative])
        working_image, orig_shape = unpack_image_batch(image)
        working_image = self._normalize_bhwc_rgb(working_image)

        output_images = []
        cfg_scalar = float(cfg)
        denoise_scalar = float(denoise)
        steps_int = int(steps)

        # Cosmetic-aware guidance & denoise floor for CFG 1.0 distilled DiTs (e.g. Krea 2 Turbo / Flux)
        has_active_salon = self._has_active_salon_cosmetics(parsed_salon_cfg)
        eff_cfg = cfg_scalar
        eff_denoise = denoise_scalar
        if cfg_scalar <= 1.2 and has_active_salon:
            eff_cfg = max(cfg_scalar, 2.2)
            eff_denoise = max(denoise_scalar, 0.38)
            print(
                f"[SSG Catfishin'] Active Salon cosmetics on low-CFG DiT: "
                f"boosting face pass cfg {cfg_scalar:.2f} -> {eff_cfg:.2f}, "
                f"denoise {denoise_scalar:.2f} -> {eff_denoise:.2f}"
            )

        dialect_low = str(active_dialect or "").strip().lower()
        is_tag_dialect_global = (
            dialect_low in ("tag_booru", "score_graph", "danbooru", "pony", "danbooru_tags", "score_syntax", "booru")
            or "booru" in dialect_low
            or "score" in dialect_low
            or "pony" in dialect_low
        )
        has_eye_area_cosmetics = self._has_eye_area_cosmetics(parsed_salon_cfg, compiled_positive)
        strip_eye_color = self._has_eye_occlusion_or_override(parsed_salon_cfg, compiled_positive)

        executed_face_prompts = []
        face_denoise_stats = {"effective_denoises": [], "stepped_up": False, "reasons": [], "cast_count": 1}
        extremity_cfg = parsed_salon_cfg.get("extremity_repair", {}) if isinstance(parsed_salon_cfg, dict) else {}
        face_enabled = self._resolve_face_enabled(parsed_salon_cfg, extremity_cfg)
        detailer_counts = {"eyes": 0, "hands": 0, "feet": 0, "hair": 0, "clothing": 0, "anatomy": 0}

        # ── SSG SMART ASSISTANT STAGE 2 HOOK (PRE-CATFISHIN' ANATOMY & PASS ROUTER) ──
        try:
            from . import smart_assistant as _sa_catfish
            if lane != 99 and _sa_catfish.is_assistant_armed(lane=lane, telemetry=effective_telemetry if isinstance(effective_telemetry, dict) else None):
                _cur_passes = {
                    "face": bool(face_enabled),
                    "hands": bool((extremity_cfg.get("hands") or {}).get("enabled", False)) if isinstance(extremity_cfg, dict) else False,
                    "feet": bool((extremity_cfg.get("feet") or {}).get("enabled", False)) if isinstance(extremity_cfg, dict) else False,
                }
                _stage2_res = _sa_catfish.on_pre_catfishin_inspect(
                    working_image, lane=lane, telemetry=effective_telemetry, current_passes=_cur_passes
                )
                if isinstance(_stage2_res, dict):
                    if _stage2_res.get("abort"):
                        raise RuntimeError(f"[SSG Smart Assistant] Stage 2 Pre-Catfishin' abort: {_stage2_res.get('reason', 'Anatomy/clipping failure')}")
                    _overrides = _stage2_res.get("pass_overrides") or {}
                    if isinstance(_overrides, dict) and _overrides:
                        if "face" in _overrides:
                            face_enabled = bool(_overrides["face"])
                        if isinstance(extremity_cfg, dict):
                            for _pk in ("hands", "feet"):
                                if _pk in _overrides:
                                    extremity_cfg.setdefault(_pk, {})
                                    if isinstance(extremity_cfg[_pk], dict):
                                        extremity_cfg[_pk]["enabled"] = bool(_overrides[_pk])
        except RuntimeError:
            raise
        except Exception as _sa_cf_err:
            print(f"[SSG Smart Assistant Warning] Pre-Catfishin' hook bypassed: {_sa_cf_err}")

        bus_sampling = SSG_BACKEND_BUS.get(lane, {}).get("sampling", {})
        if not isinstance(bus_sampling, dict):
            bus_sampling = {}
        segmented_slot_masks = bus_sampling.get("segmented_slot_masks")
        if not isinstance(segmented_slot_masks, dict):
            segmented_slot_masks = None
        dit_head_already_refined = bool(bus_sampling.get("dit_head_refiner_completed", False))
        dit_head_refiner_ran_here = False
        dit_head_refiner_count = 0
        dit_head_refiner_skipped_double_cook = dit_head_already_refined

        _has_ui_cfg = isinstance(parsed_salon_cfg, dict) and any(
            k in parsed_salon_cfg for k in ("salon_state", "active_slot", "custom_positive", "slots", "extremity_repair")
        )
        _raw_micro_mode = ""
        if isinstance(parsed_salon_cfg, dict):
            _raw_micro_mode = str(parsed_salon_cfg.get("micro_exp_mode") or "").strip().lower()
            if not _raw_micro_mode:
                _act_slot = str(parsed_salon_cfg.get("active_slot") or "A")
                _slots_map = parsed_salon_cfg.get("slots")
                if isinstance(_slots_map, dict) and isinstance(_slots_map.get(_act_slot), dict):
                    _raw_micro_mode = str(_slots_map[_act_slot].get("micro_exp_mode") or "").strip().lower()
        _symbiosis_global = bool(effective_telemetry.get("symbiosis_active", False))
        _use_manual_micro_global = (_raw_micro_mode == "manual") if _raw_micro_mode in ("auto", "manual") else (not _symbiosis_global)
        _m_micro, _, _has_m_micro = self._extract_manual_chip_tokens(
            parsed_salon_cfg, is_tag_dialect=is_tag_dialect_global, include_micro=_use_manual_micro_global
        )
        _has_explicit_face_override = bool(
            has_active_salon or (_use_manual_micro_global and (_has_m_micro or _m_micro))
            or ((not _use_manual_micro_global) and _symbiosis_global and (effective_telemetry.get("catfish_manifest") or effective_telemetry.get("catfish_face_prompts")))
            or str(parsed_salon_cfg.get("custom_positive") or "").strip()
            or (not _has_ui_cfg and str(compiled_positive or "").strip())
        )

        # ── 2. BATCH & MULTI-FACE DETECTION LOOP ──
        for b in range(working_image.shape[0]):
            canvas = working_image[b:b+1].clone()
            h, w = canvas.shape[1], canvas.shape[2]
            batch_dit_head_refined = dit_head_already_refined

            canvas, batch_dit_head_refined, _ran_dit_head, _dit_head_cnt = _engine_run_dit_head_refiner_if_needed(
                self,
                canvas,
                model,
                clip,
                vae,
                lane=lane,
                b=b,
                batch_dit_head_refined=batch_dit_head_refined,
                dit_ctx=dit_ctx,
                regional_boxes=regional_boxes,
                effective_telemetry=effective_telemetry,
                exec_seed=exec_seed,
                steps_int=steps_int,
                cfg_scalar=cfg_scalar,
                sampler_name=sampler_name,
                scheduler=scheduler,
                compiled_positive=compiled_positive,
                neg_str=neg_str,
                is_tag_dialect_global=is_tag_dialect_global,
                eff_denoise=eff_denoise,
                parsed_salon_cfg=parsed_salon_cfg,
                face_denoise_stats=face_denoise_stats,
                bus_backend=SSG_BACKEND_BUS,
            )
            if _ran_dit_head:
                dit_head_refiner_ran_here = True
            dit_head_refiner_count += _dit_head_cnt

            img_np = canvas[0].cpu().numpy()

            detected_faces = []
            detected_face_masks = []
            face_to_box = {}
            resolved_face_yolo = None
            face_route_mode = "NONE"
            if face_enabled:
                face_auto_flag = bool(parsed_salon_cfg.get("face_auto_arch_route", False)) or (str(yolo_model or "").strip().upper() == "AUTO")
                resolved_face_yolo, face_route_mode = self.resolve_detector_model(
                    "face",
                    yolo_model,
                    arch_key=dit_ctx.get("family_key", ""),
                    model_name=dit_ctx.get("model_name", ""),
                    auto_arch_route=face_auto_flag,
                )
                if face_route_mode in ("AUTO_ANIME", "AUTO_REALISM", "FALLBACK") and resolved_face_yolo:
                    print(f"[SSG Catfishin'] Face detector routed ({face_route_mode}): {yolo_model} -> {resolved_face_yolo}")
                if resolved_face_yolo:
                    detected_faces, detected_face_masks = self._locate_face_bboxes(
                        img_np, resolved_face_yolo, max_faces=max_faces, face_order=face_order, min_face_size=min_face_size, return_masks=True
                    )
                face_to_box = self._assign_faces_to_boxes(
                    detected_faces, w, h, regional_boxes, segmented_slot_masks=segmented_slot_masks
                )
            del img_np

            faces_for_crop_loop = [] if (batch_dit_head_refined and not _has_explicit_face_override) else detected_faces
            if batch_dit_head_refined and not _has_explicit_face_override and detected_faces:
                print("[SSG Catfishin'] Skipping redundant full face/hair identity rebuild (dit_head_refiner_completed=True).")

            canvas = _engine_run_face_crop_loop(
                self,
                canvas,
                model,
                clip,
                vae,
                faces_for_crop_loop=faces_for_crop_loop,
                detected_face_masks=detected_face_masks,
                face_to_box=face_to_box,
                w=w,
                h=h,
                effective_telemetry=effective_telemetry,
                lane_lora_info=lane_lora_info,
                detailer_loras=detailer_loras,
                detailer_trigger_tokens=detailer_trigger_tokens,
                regional_boxes=regional_boxes,
                segmented_slot_masks=segmented_slot_masks,
                active_dialect=active_dialect,
                parsed_salon_cfg=parsed_salon_cfg,
                compiled_positive=compiled_positive,
                neg_str=neg_str,
                strip_eye_color=strip_eye_color,
                has_eye_area_cosmetics=has_eye_area_cosmetics,
                _raw_micro_mode=_raw_micro_mode,
                dit_ctx=dit_ctx,
                guide_size=guide_size,
                bbox_crop_factor=bbox_crop_factor,
                bbox_dilation=bbox_dilation,
                feather=feather,
                steps_int=steps_int,
                eff_cfg=eff_cfg,
                eff_denoise=eff_denoise,
                sampler_name=sampler_name,
                scheduler=scheduler,
                exec_seed=exec_seed,
                executed_face_prompts=executed_face_prompts,
                face_denoise_stats=face_denoise_stats,
            )

            canvas = _engine_run_extremity_passes(
                self,
                canvas,
                model,
                clip,
                vae,
                extremity_cfg=extremity_cfg,
                parsed_salon_cfg=parsed_salon_cfg,
                active_dialect=active_dialect,
                is_tag_dialect_global=is_tag_dialect_global,
                effective_telemetry=effective_telemetry,
                regional_boxes=regional_boxes,
                face_to_box=face_to_box,
                compiled_positive=compiled_positive,
                guide_size=guide_size,
                steps_int=steps_int,
                cfg_scalar=cfg_scalar,
                sampler_name=sampler_name,
                scheduler=scheduler,
                exec_seed=exec_seed,
                neg_str=neg_str,
                dit_ctx=dit_ctx,
                detailer_loras=detailer_loras,
                max_faces=max_faces,
                detected_faces=detected_faces,
                lane_lora_info=lane_lora_info,
                segmented_slot_masks=segmented_slot_masks,
                batch_dit_head_refined=batch_dit_head_refined,
                detailer_counts=detailer_counts,
            )

            output_images.append(canvas)
            del detected_faces, face_to_box, faces_for_crop_loop
            if working_image.shape[0] > 1:
                mm.soft_empty_cache()

        combined_output = torch.cat(output_images, dim=0)
        del output_images
        final_image = repack_image_batch(combined_output, orig_shape)

        reported_effective_denoise = (
            max(face_denoise_stats["effective_denoises"])
            if face_denoise_stats.get("effective_denoises")
            else eff_denoise
        )
        wide_step_up_applied = bool(face_denoise_stats.get("stepped_up", False))
        wide_step_up_reason = ", ".join(face_denoise_stats.get("reasons") or [])

        _engine_publish_detailer_telemetry_and_defaults(
            self,
            lane=lane,
            unique_id=unique_id,
            effective_telemetry=effective_telemetry,
            executed_face_prompts=executed_face_prompts,
            compiled_positive=compiled_positive,
            neg_str=neg_str,
            face_enabled=face_enabled,
            yolo_model=yolo_model,
            parsed_salon_cfg=parsed_salon_cfg,
            dit_ctx=dit_ctx,
            max_faces=max_faces,
            face_order=face_order,
            guide_size=guide_size,
            bbox_crop_factor=bbox_crop_factor,
            bbox_dilation=bbox_dilation,
            feather=feather,
            denoise_scalar=denoise_scalar,
            steps_int=steps_int,
            cfg_scalar=cfg_scalar,
            sampler_name=sampler_name,
            scheduler=scheduler,
            dit_head_refiner_skipped_double_cook=dit_head_refiner_skipped_double_cook,
            dit_head_refiner_ran_here=dit_head_refiner_ran_here,
            dit_head_refiner_count=dit_head_refiner_count,
            extremity_cfg=extremity_cfg,
            detailer_counts=detailer_counts,
            detailer_loras=detailer_loras,
            effective_denoise=reported_effective_denoise,
            wide_step_up_applied=wide_step_up_applied,
            wide_step_up_reason=wide_step_up_reason,
            bus_backend=SSG_BACKEND_BUS,
            update_bus_lane_fn=update_bus_lane,
            prompt_server=PromptServer,
            save_defaults_fn=save_module_defaults,
            clear_override_fn=clear_weight_override,
            save_override_fn=save_weight_override,
            save_memory_fn=save_catfishin_memory,
        )

        mm.soft_empty_cache()
        gc.collect()

        return (final_image,)

# ==========================================================================
# 3. NODE REGISTRATION DICTIONARIES
# ==========================================================================

NODE_CLASS_MAPPINGS = {
    "SSGCatfishin": SSGCatfishin
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGCatfishin": "SSG Catfishin'"
}
