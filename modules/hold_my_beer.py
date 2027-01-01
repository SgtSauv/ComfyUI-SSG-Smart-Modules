# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hold_my_beer.py
# Status: Production Industrial Grade Orchestrator. Highway Transceiver, Native Model Matrix Resolution Bucketing, Area-Preserving 64px Aspect Synthesis, Hybrid Bulldog Engine (UNet High-Torque Cropped Character Passes + Size-Gated YOLO + Perimeter-Feathered Stitching) & DiT/5D V8 Multi-Pass Engine, Dynamic CFG Rescaling & Dynamic Thresholding, Calibrated 0.22 Seam Polish, Safe Tiled VAE Decoding, and Realigned Socket Schema (Latent Output at Bottom). Heavy subsystems extracted to modules/hmb_engines/.
# ==========================================================================

import gc
import json
import os
import re

import comfy.model_management as mm
import comfy.sample
import comfy.samplers
import comfy.sd
import comfy.utils
import folder_paths
import nodes
import numpy as np
import torch
import torch.nn.functional as F

from ssg_model_matrix import (
    ModelFamilySpec,
    REGIONAL_STRATEGY_DIT_CHEST_PIN,
    REGIONAL_STRATEGY_DIT_NICHE_SOFT,
    REGIONAL_STRATEGY_SOLO_DUO_ONLY,
    REGIONAL_STRATEGY_UNET_NATIVE,
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_sampling_defaults,
)
from ssg_lora_cap import (
    cap_regional_lora_weights,
    count_active_regional_loras,
)
from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    create_feathered_mask,
    create_radial_anchor_mask,
    derive_footprint_from_anchor_xy,
    encode_text_safe,
    get_user_ssg_dir,
    migrate_box_to_anchor_xy,
    parse_aspect_dimensions,
    parse_bus_lane,
    save_module_defaults,
    update_bus_lane,
)
from ssg_regional_engine import (
    DISTILLED_CROWD_WARNING as _DISTILLED_CROWD_WARNING,
    SLOT_STYLE_2D_ANIME,
    SLOT_STYLE_MATCH_SCENE,
    UNET_FAMILY_KEYS,
    apply_depth_ordered_silhouette_subtraction,
    apply_embedded_guidance,
    attach_reference_latents,
    build_full_body_footprint_mask as _build_full_body_footprint_mask,
    build_soft_radial_fallback_mask as _build_soft_radial_fallback_mask,
    classify_model_regional_bucket,
    cleanup_dit_single_pass_regional,
    compose_dit_spatial_conditioning,
    compose_niche_dit_spatial_conditioning,
    compose_unet_spatial_conditioning,
    compute_adaptive_dit_dilation,
    compute_mask_overlap_ratio,
    get_niche_dit_regional_profile,
    create_full_body_footprint_mask,
    ensure_pass0_subject_posture_lead,
    extract_reference_latents,
    find_actual_lora_path,
    is_distilled_model as _is_distilled_model,
    is_unet_architecture as _is_unet_architecture,
    normalize_slot_style,
    prepare_dit_single_pass_regional,
    resolve_box_depth_rank,
    resolve_full_body_footprint,
    safe_cleanup_patched_model,
    should_skip_dropped_multicast_slot,
    sort_boxes_front_to_back,
    supports_dit_single_pass_regional,
    trim_mask_upper_bounds,
)
from ssg_dit_head_refiner import (
    refine_dit_multi_cast_heads,
    should_run_dit_head_refiner,
)
from ssg_sweep_telemetry import (
    get_sweep_diagnostics,
    record_sweep_assistant,
    record_sweep_cast_drop,
    record_sweep_fallback,
    record_sweep_guardrail,
    record_sweep_pass,
    record_sweep_patcher,
)

try:
    from ssg_weight_resolver import (
        classify_sam_checkpoint,
        clear_weight_override,
        get_weight_override,
        get_weight_search_dirs,
        rank_sam_checkpoints,
        rank_yolo_weights,
        resolve_best_segmenter,
        resolve_best_yolo,
        save_weight_override,
    )
except ImportError:
    from ..data.core.ssg_weight_resolver import (
        classify_sam_checkpoint,
        clear_weight_override,
        get_weight_override,
        get_weight_search_dirs,
        rank_sam_checkpoints,
        rank_yolo_weights,
        resolve_best_segmenter,
        resolve_best_yolo,
        save_weight_override,
    )

from .hmb_engines import (
    AW_BLUE,
    AW_RESET,
    HMB_MEMORY_DIR,
    HMB_MEMORY_FILE,
    ULTRALYTICS_AVAILABLE,
    ULTRALYTICS_SAM,
    YOLO,
    _LOW_FLOOR_POSE_RE,
    _build_seg_tier_payload,
    _check_pose_silhouette_compatibility,
    _detect_sam_runtimes_for_hmb,
    _finalize_segmented_masks_v8,
    _find_checkpoint_in_dirs,
    _get_mugshot_sam_module,
    _is_auto_weight_request,
    _is_native_hires_dit,
    _is_ultralytics_sam_ckpt,
    _load_all_pairings,
    _load_sam_checkpoint_for_hmb,
    _refine_silhouette_mask,
    _resolve_default_yolo_seg_name,
    _resolve_family_key_for_sampler_memory,
    _resolve_spec_for_sampler_memory,
    _segment_with_sam_pins,
    allocate_empty_latent,
    apply_advanced_model_patchers,
    apply_flowmatch_shift_patcher,
    apply_ingest_inpaint_support,
    build_elliptical_feather_mask,
    build_feathered_bbox_mask,
    build_neighbor_fallback_framing_cue,
    build_pass0_trigger_free_prompts,
    build_perimeter_feather_mask,
    clean_conditioning,
    clear_cached_segmenters,
    compose_spatial_conditioning,
    compute_bulldog_crop_geometry,
    decode_sampled_latent_safe,
    detect_available_segmenter_tier,
    effective_sampler_cfg,
    encode_regional_pass_conditioning,
    extract_soft_env_hint,
    get_cached_yolo_seg_name,
    get_yolo_seg_search_dirs,
    IDEOGRAM_46_SCHEDULER_NAME,
    is_ideogram46_scheduler_enabled,
    load_runtime_segmenter,
    load_sampler_memory,
    load_selected_yolo_seg,
    prepare_dit_conditioning,
    register_sampler_memory_routes,
    register_segmentation_routes,
    reset_sampler_memory,
    resolve_area_preserving_dimensions,
    resolve_same_plane_neighbor_context,
    run_bulldog_unet_crop_pass,
    run_dit_head_refiner_pass,
    run_hires_refiner_pass,
    run_hmb_ksampler,
    run_seam_polish_pass,
    run_v8_dit_or_5d_pass,
    save_sampler_memory,
    segment_character_silhouettes,
    set_segmenter_tier_override,
    spatial_scale_latent,
)

# Register ComfyUI HTTP API routes (idempotent, silent when PromptServer is absent)
register_segmentation_routes()
register_sampler_memory_routes()

# ==========================================================================
# 1. HARDWARE BAY BUS SCHEMA CONTRACT (Latent Output at Bottom)
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_hold_my_beer",
    "display_name": "Hold My Beer",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "model", "type": "MODEL"},
        {"name": "positive", "type": "CONDITIONING"},
        {"name": "negative", "type": "CONDITIONING", "optional": True},
        {"name": "clip", "type": "CLIP", "optional": True},
        {"name": "latent_image", "type": "LATENT", "optional": True},
        {"name": "vae", "type": "VAE", "optional": True},
        {"name": "seed_in", "type": "INT", "optional": True}
    ],
    "outputs": [
        {"name": "IMAGE", "type": "IMAGE", "fallback": None},
        {"name": "LATENT", "type": "LATENT", "fallback": None}
    ]
}


# ==========================================================================
# 2. SSG HOLD MY BEER CORE EXECUTION ENGINE
# ==========================================================================

class SSGHoldMyBeer:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        available_samplers = comfy.samplers.KSampler.SAMPLERS
        available_schedulers = list(comfy.samplers.KSampler.SCHEDULERS)
        if IDEOGRAM_46_SCHEDULER_NAME not in available_schedulers:
            available_schedulers.append(IDEOGRAM_46_SCHEDULER_NAME)

        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "hires_scale": (["OFF", "1.5x", "2.0x"], {"default": "OFF"}),
                "latent_source": ("BOOLEAN", {"default": True, "label_on": "Empty", "label_off": "Image"}),
                "resolution_mode": ("BOOLEAN", {"default": True, "label_on": "Injection", "label_off": "Manual"}),
                "resolution_preset": (["1024x1024 (1:1)", "Manual"], {"default": "1024x1024 (1:1)"}),
                "width": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8}),
                "height": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8}),
                "batch_size": ("INT", {"default": 1, "min": 1, "max": 4096}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, "control_after_generate": True}),
                "steps": ("INT", {"default": 25, "min": 1, "max": 10000}),
                "cfg": ("FLOAT", {"default": 6.0, "min": 0.0, "max": 100.0, "step": 0.1, "round": 0.01}),
                "sampler_name": (available_samplers,),
                "scheduler": (available_schedulers,),
                "denoise": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "model": ("MODEL",),
                "positive": ("CONDITIONING",),
                "negative": ("CONDITIONING",),
                "clip": ("CLIP",),
                "latent_image": ("LATENT",),
                "vae": ("VAE",),
                "seed_in": ("INT", {"forceInput": True})
            },
            "hidden": {
                "unique_id": "UNIQUE_ID"
            }
        }

    RETURN_TYPES = ("IMAGE", "LATENT")
    RETURN_NAMES = ("IMAGE", "LATENT")
    FUNCTION = "execute_sampling"
    CATEGORY = "SSG Network Logic/Modules"

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    def _clean_conditioning(self, cond_payload):
        return clean_conditioning(cond_payload)

    def _extract_reference_latents(self, cond_payload) -> list:
        return extract_reference_latents(cond_payload)

    def _attach_reference_latents(self, cond_payload, ref_latents: list):
        return attach_reference_latents(cond_payload, ref_latents)

    def _allocate_empty_latent(self, spec: ModelFamilySpec, width: int, height: int, batch_size: int) -> dict:
        return allocate_empty_latent(spec, width, height, batch_size)

    def _apply_embedded_guidance(self, cond_payload, emb_guidance: float):
        return apply_embedded_guidance(cond_payload, emb_guidance)

    def _prepare_dit_conditioning(self, clean_pos, clean_neg, deck_cfg: dict, spec: ModelFamilySpec):
        return prepare_dit_conditioning(clean_pos, clean_neg, deck_cfg, spec)

    def _effective_sampler_cfg(self, patched_model, exec_cfg: float, lane=None) -> float:
        return effective_sampler_cfg(patched_model, exec_cfg, lane=lane)

    def _apply_flowmatch_shift_patcher(self, patched_model, deck_cfg: dict, spec: ModelFamilySpec, width: int = 1024, height: int = 1024, lane=None):
        return apply_flowmatch_shift_patcher(patched_model, deck_cfg, spec, width=width, height=height, lane=lane)

    def _apply_advanced_model_patchers(self, model, deck_cfg: dict, spec: ModelFamilySpec, width: int = 1024, height: int = 1024, lane=None):
        return apply_advanced_model_patchers(model, deck_cfg, spec, width=width, height=height, lane=lane)

    def _apply_ingest_inpaint_support(self, model, pos, neg, active_latent, vae):
        return apply_ingest_inpaint_support(model, pos, neg, active_latent, vae)

    def _spatial_scale_latent(self, latent_dict: dict, multiplier: float) -> dict:
        return spatial_scale_latent(latent_dict, multiplier)

    def _extract_soft_env_hint(self, clean_global_style: str, existing_text: str = "", max_tags: int = 8, max_chars: int = 180) -> str:
        return extract_soft_env_hint(clean_global_style, existing_text=existing_text, max_tags=max_tags, max_chars=max_chars)

    def _build_perimeter_feather_mask(
        self,
        crop_lh: int,
        crop_lw: int,
        lx1: int,
        ly1: int,
        lx2: int,
        ly2: int,
        canvas_lw: int,
        canvas_lh: int,
        device,
        dtype=torch.float32,
    ):
        return build_perimeter_feather_mask(
            crop_lh, crop_lw, lx1, ly1, lx2, ly2, canvas_lw, canvas_lh, device, dtype=dtype
        )

    def _build_elliptical_feather_mask(
        self,
        crop_lh: int,
        crop_lw: int,
        device,
        dtype=torch.float32,
        rx: float = 0.88,
        ry: float = 0.92,
        inner_radius: float = 0.45,
    ):
        return build_elliptical_feather_mask(
            crop_lh, crop_lw, device, dtype=dtype, rx=rx, ry=ry, inner_radius=inner_radius
        )

    def _resolve_same_plane_neighbor_context(self, box_data: dict, all_boxes=None) -> dict:
        return resolve_same_plane_neighbor_context(box_data, all_boxes=all_boxes)

    def _build_neighbor_fallback_framing_cue(self, box_data: dict, neighbor_ctx: dict, existing_text: str = "") -> str:
        return build_neighbor_fallback_framing_cue(box_data, neighbor_ctx, existing_text=existing_text)

    def _compute_bulldog_crop_geometry(
        self,
        box_data,
        cur_latent_w: int,
        cur_latent_h: int,
        compression: int,
        native_px_budget: int,
        has_pass0_silhouette: bool = False,
        box_mask_latent=None,
        neighbor_ctx=None,
    ):
        return compute_bulldog_crop_geometry(
            box_data=box_data,
            cur_latent_w=cur_latent_w,
            cur_latent_h=cur_latent_h,
            compression=compression,
            native_px_budget=native_px_budget,
            has_pass0_silhouette=has_pass0_silhouette,
            box_mask_latent=box_mask_latent,
            neighbor_ctx=neighbor_ctx,
        )

    def _encode_regional_pass_conditioning(
        self,
        active_reg_clip,
        box_prompt: str,
        clean_regional_style: str,
        clean_global_style: str,
        clean_pos,
        exec_emb_guidance: float,
        incoming_ref_latents: list,
        append_env_hint: bool = False,
        fallback_scale_cue: str = "",
    ):
        return encode_regional_pass_conditioning(
            active_reg_clip=active_reg_clip,
            box_prompt=box_prompt,
            clean_regional_style=clean_regional_style,
            clean_global_style=clean_global_style,
            clean_pos=clean_pos,
            exec_emb_guidance=exec_emb_guidance,
            incoming_ref_latents=incoming_ref_latents,
            append_env_hint=append_env_hint,
            fallback_scale_cue=fallback_scale_cue,
        )

    def _run_bulldog_unet_crop_pass(self, ctx: dict):
        return run_bulldog_unet_crop_pass(ctx)

    def _build_feathered_bbox_mask(
        self,
        box_data: dict,
        target_h: int,
        target_w: int,
        feather_frac: float = 0.14,
        for_dit_inpaint: bool = False,
    ):
        return build_feathered_bbox_mask(
            box_data, target_h, target_w, feather_frac=feather_frac, for_dit_inpaint=for_dit_inpaint
        )

    def _run_v8_dit_or_5d_pass(self, ctx: dict):
        return run_v8_dit_or_5d_pass(ctx)

    def _ensure_pass0_subject_posture_lead(self, box_prompt: str, box_data: dict = None) -> str:
        return ensure_pass0_subject_posture_lead(box_prompt, box_data=box_data)

    def _build_pass0_trigger_free_prompts(
        self,
        sorted_boxes,
        pass0_regional_prompts: dict,
        effective_telemetry: dict,
        unified_slots: dict,
        regional_lora_map: dict,
    ) -> dict:
        return build_pass0_trigger_free_prompts(
            sorted_boxes=sorted_boxes,
            pass0_regional_prompts=pass0_regional_prompts,
            effective_telemetry=effective_telemetry,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
        )

    def _compose_spatial_conditioning(
        self,
        base_pos,
        regional_masks,
        telemetry,
        clip_model,
        final_w,
        final_h,
        spatial_compression=8,
        clean_global_style="",
        prompts_override=None,
        attach_lora_hooks=False,
        unified_slots=None,
        regional_lora_map=None,
        set_area_to_bounds=False,
        global_env_bleed_floor=0.40,
        regional_end_percent=0.65,
        return_meta=False,
        model_family=None,
    ):
        return compose_spatial_conditioning(
            base_pos=base_pos,
            regional_masks=regional_masks,
            telemetry=telemetry,
            clip_model=clip_model,
            final_w=final_w,
            final_h=final_h,
            spatial_compression=spatial_compression,
            clean_global_style=clean_global_style,
            prompts_override=prompts_override,
            attach_lora_hooks=attach_lora_hooks,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
            set_area_to_bounds=set_area_to_bounds,
            global_env_bleed_floor=global_env_bleed_floor,
            regional_end_percent=regional_end_percent,
            return_meta=return_meta,
            model_family=model_family,
        )



    def execute_sampling(
        self,
        target_socket="None",
        hires_scale="OFF",
        latent_source=True,
        resolution_mode=True,
        resolution_preset="1024x1024 (1:1)",
        width=1024,
        height=1024,
        batch_size=1,
        seed=0,
        steps=25,
        cfg=6.0,
        sampler_name="euler",
        scheduler="normal",
        denoise=1.0,
        deck_config="{}",
        model=None,
        positive=None,
        negative=None,
        clip=None,
        latent_image=None,
        vae=None,
        seed_in=None,
        unique_id=None,
        **kwargs
    ):
        deck_cfg = json.loads(deck_config) if deck_config and isinstance(deck_config, str) else (deck_config or {})
        lane = parse_bus_lane(target_socket, default=1, deck_config=deck_cfg)
        try:
            return self._execute_sampling_impl(
                target_socket=target_socket,
                hires_scale=hires_scale,
                latent_source=latent_source,
                resolution_mode=resolution_mode,
                resolution_preset=resolution_preset,
                width=width,
                height=height,
                batch_size=batch_size,
                seed=seed,
                steps=steps,
                cfg=cfg,
                sampler_name=sampler_name,
                scheduler=scheduler,
                denoise=denoise,
                deck_config=deck_cfg,
                lane=lane,
                model=model,
                positive=positive,
                negative=negative,
                clip=clip,
                latent_image=latent_image,
                vae=vae,
                seed_in=seed_in,
                unique_id=unique_id,
                **kwargs,
            )
        finally:
            try:
                prompting_entry = SSG_BACKEND_BUS.get(lane, {}).get("prompting")
                if isinstance(prompting_entry, dict) and "regional_masks_tensor" in prompting_entry:
                    prompting_entry.pop("regional_masks_tensor", None)
            except Exception:
                pass

    def _execute_sampling_impl(
        self,
        target_socket="None",
        hires_scale="OFF",
        latent_source=True,
        resolution_mode=True,
        resolution_preset="1024x1024 (1:1)",
        width=1024,
        height=1024,
        batch_size=1,
        seed=0,
        steps=25,
        cfg=6.0,
        sampler_name="euler",
        scheduler="normal",
        denoise=1.0,
        deck_config=None,
        lane=1,
        model=None,
        positive=None,
        negative=None,
        clip=None,
        latent_image=None,
        vae=None,
        seed_in=None,
        unique_id=None,
        **kwargs
    ):
        deck_cfg = deck_config if isinstance(deck_config, dict) else (json.loads(deck_config) if deck_config and isinstance(deck_config, str) else {})

        # Reset DiT Head+Hair Refiner completion flag & segmented slot masks at the start of every new HMB execution
        sampling_bus_init = SSG_BACKEND_BUS.setdefault(lane, {}).setdefault("sampling", {})
        sampling_bus_init["dit_head_refiner_completed"] = False
        sampling_bus_init["segmented_slot_masks"] = {}

        effective_telemetry = SSG_BACKEND_BUS.get(lane, {}).get("prompting", {})
        regional_masks = effective_telemetry.get("regional_masks_tensor") if isinstance(effective_telemetry, dict) else None
        bus_model_info = SSG_BACKEND_BUS.get(lane, {}).get("model", {})
        bus_lora_info = SSG_BACKEND_BUS.get(lane, {}).get("loras", {})

        family_key = bus_model_info.get("family_key") or deck_cfg.get("target_model", "sdxl_base")
        spec = get_model_family_spec(family_key)
        compression = getattr(spec, "spatial_compression", 8)
        if not isinstance(compression, int) or compression <= 0:
            compression = 8

        # Propagate detected runtime overrides (e.g. v_prediction + ztsnr) from Model Omnibus telemetry
        bus_rt_ov = bus_model_info.get("runtime_overrides") if isinstance(bus_model_info, dict) else None
        if isinstance(bus_rt_ov, dict) and bus_rt_ov.get("v_prediction"):
            deck_cfg = dict(deck_cfg)
            deck_cfg.setdefault("v_prediction", True)
            deck_cfg.setdefault("ztsnr", bool(bus_rt_ov.get("ztsnr", True)))
            record_sweep_guardrail(lane, "hold_my_beer.init", "v_prediction_runtime_override", f"ztsnr={deck_cfg['ztsnr']} from Model Omnibus runtime_overrides", kind="override")
        elif isinstance(bus_model_info, dict) and bus_model_info.get("v_prediction"):
            deck_cfg = dict(deck_cfg)
            deck_cfg.setdefault("v_prediction", True)
            deck_cfg.setdefault("ztsnr", bool(bus_model_info.get("ztsnr", True)))
            record_sweep_guardrail(lane, "hold_my_beer.init", "v_prediction_model_flag", f"ztsnr={deck_cfg['ztsnr']} from Model Omnibus telemetry", kind="override")

        _init_reg_boxes = [
            b for b in (effective_telemetry.get("regional_boxes", []) if isinstance(effective_telemetry, dict) else [])
            if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)
        ]
        _init_reg_lora_map = effective_telemetry.get("regional_lora_map", {}) if isinstance(effective_telemetry, dict) else {}
        _init_reg_stack = bus_lora_info.get("regional_stack", []) if isinstance(bus_lora_info, dict) else []
        _init_v8_mode = str(deck_cfg.get("v8_routing_mode", "AUTO")).upper()
        is_regional_run = bool(
            deck_cfg.get("is_regional")
            or len(_init_reg_boxes) >= 2
            or _init_v8_mode == "FORCE_V8"
            or (len(_init_reg_boxes) >= 1 and (bool(_init_reg_lora_map) or len(_init_reg_stack) > 0))
        )
        if is_regional_run:
            matrix_defaults = bus_model_info.get("regional_sampling_defaults") or get_sampling_defaults(family_key, is_regional=True)
        else:
            matrix_defaults = bus_model_info.get("sampling_defaults") or get_sampling_defaults(family_key, is_regional=False)

        exec_seed = int(seed_in) if seed_in is not None else int(seed)
        exec_steps = max(1, int(steps))
        exec_cfg = float(cfg)
        exec_sampler = str(sampler_name)
        exec_scheduler = str(scheduler)
        exec_denoise = max(0.0, min(1.0, float(denoise)))
        ideogram46_sched_enabled = is_ideogram46_scheduler_enabled(deck_cfg)
        _sw_hmb = get_sweep_diagnostics(lane=lane)
        if _sw_hmb is not None:
            _sw_hmb.setdefault("sampling", {})["requested"] = {
                "steps": int(steps),
                "cfg": float(cfg),
                "sampler": str(sampler_name),
                "scheduler": str(scheduler),
                "denoise": float(denoise),
                "hires_scale": str(hires_scale),
                "width": int(width),
                "height": int(height),
            }

        # First-load creator sidecar auto-seeding: adopt freshly seeded creator recommendations
        # immediately on Run 1 so sampling & post-run sampler_memory persistence match the sidecar.
        if isinstance(bus_model_info, dict) and bus_model_info.get("creator_sampler_seeded"):
            seeded_mem = bus_model_info.get("seeded_sampler_memory")
            if isinstance(seeded_mem, dict):
                seeded_fields = set(seeded_mem.get("seeded_fields") or [])
                if "steps" in seeded_fields and seeded_mem.get("steps") is not None:
                    exec_steps = max(4, min(60, int(seeded_mem["steps"])))
                if "cfg" in seeded_fields and seeded_mem.get("cfg") is not None:
                    exec_cfg = max(1.0, min(12.0, float(seeded_mem["cfg"])))
                if "sampler" in seeded_fields and seeded_mem.get("sampler_name"):
                    exec_sampler = str(seeded_mem["sampler_name"])
                if "scheduler" in seeded_fields and seeded_mem.get("scheduler"):
                    exec_scheduler = str(seeded_mem["scheduler"])
                record_sweep_guardrail(
                    lane,
                    "hold_my_beer.init",
                    "creator_sampler_seeded",
                    f"fields={sorted(seeded_fields)} -> steps={exec_steps}, cfg={exec_cfg}, sampler={exec_sampler}, scheduler={exec_scheduler}",
                    kind="override",
                )
                print(
                    f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} Applied first-load sidecar creator defaults for "
                    f"'{bus_model_info.get('model_name', family_key)}': "
                    f"steps={exec_steps}, cfg={exec_cfg}, sampler={exec_sampler}, scheduler={exec_scheduler}"
                )

        # Guardrail for sdxl_lightning (e.g. Juggernaut_X_RunDiffusion_Hyper):
        # dpmpp_sde + CFG > 1.0 on single-cond distilled SDXL causes Solo black screens;
        # enforce euler + sgm_uniform + CFG 1.0 (matching Duo) when NAG is not active.
        if family_key == "sdxl_lightning" and not bool(deck_cfg.get("nag_enabled", False)):
            if "sde" in exec_sampler.lower():
                record_sweep_guardrail(
                    lane,
                    "hold_my_beer.init",
                    "sdxl_lightning_solo_sampler_guardrail",
                    f"Overrode '{exec_sampler}' + '{exec_scheduler}' -> 'euler' + 'sgm_uniform'.",
                    kind="override",
                )
                print(
                    f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} SDXL Lightning Solo guardrail: "
                    f"overriding '{exec_sampler}' + '{exec_scheduler}' -> 'euler' + 'sgm_uniform'"
                )
                exec_sampler = "euler"
                exec_scheduler = "sgm_uniform"
            if exec_cfg > 1.0:
                record_sweep_guardrail(
                    lane,
                    "hold_my_beer.init",
                    "sdxl_lightning_solo_cfg_clamp",
                    f"Clamped CFG {exec_cfg} -> 1.0.",
                    kind="clamp",
                )
                print(
                    f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} SDXL Lightning Solo guardrail: "
                    f"clamping CFG {exec_cfg} -> 1.0"
                )
                exec_cfg = 1.0

        clean_pos = self._clean_conditioning(positive) or [[torch.zeros((1, 1, 768), dtype=torch.float32), {}]]
        clean_neg = self._clean_conditioning(negative) or [[torch.zeros_like(clean_pos[0][0]), {}]]
        incoming_ref_latents = self._extract_reference_latents(clean_pos)
        clean_pos, clean_neg, exec_emb_guidance, negative_zeroed = self._prepare_dit_conditioning(
            clean_pos, clean_neg, deck_cfg, spec
        )
        if negative_zeroed:
            record_sweep_guardrail(lane, "hold_my_beer.conditioning", "negative_auto_zeroed", f"Single-cond model '{family_key}' with NAG off -> negative conditioning zeroed.", kind="override")
        if incoming_ref_latents:
            clean_pos = self._attach_reference_latents(clean_pos, incoming_ref_latents)

        # Latent allocation & aspect sizing
        active_latent = None
        aspect_intent = deck_cfg.get("aspect_intent", "square")
        final_w, final_h = width, height

        top_state = deck_cfg.get("topology_state") or ("INGEST" if not latent_source else ("AUTO" if resolution_mode else "MANUAL"))

        if top_state == "INGEST":
            if latent_image is not None and "samples" in latent_image:
                active_latent = latent_image
                final_h = active_latent["samples"].shape[-2] * compression
                final_w = active_latent["samples"].shape[-1] * compression
            else:
                active_latent = self._allocate_empty_latent(spec, width, height, batch_size)
        elif top_state == "AUTO":
            if resolution_preset and resolution_preset not in ("Auto (Injected)", "Manual") and "x" in resolution_preset:
                try:
                    rw, rh = resolution_preset.split(" ")[0].split("x")
                    final_w, final_h = int(rw), int(rh)
                except Exception:
                    dynamic_aspect = clean_pos[0][1].get("ssg_aspect_intent") if len(clean_pos[0]) > 1 else None
                    aspect_intent = dynamic_aspect or effective_telemetry.get("aspect_ratio") or aspect_intent
                    final_w, final_h = resolve_area_preserving_dimensions(spec, aspect_intent)
            else:
                dynamic_aspect = clean_pos[0][1].get("ssg_aspect_intent") if len(clean_pos[0]) > 1 else None
                aspect_intent = dynamic_aspect or effective_telemetry.get("aspect_ratio") or aspect_intent
                final_w, final_h = resolve_area_preserving_dimensions(spec, aspect_intent)
            active_latent = self._allocate_empty_latent(spec, final_w, final_h, batch_size)
        else:
            if resolution_preset and resolution_preset != "Manual" and "x" in resolution_preset:
                try:
                    rw, rh = resolution_preset.split(" ")[0].split("x")
                    final_w, final_h = int(rw), int(rh)
                except Exception:
                    final_w, final_h = width, height
            active_latent = self._allocate_empty_latent(spec, final_w, final_h, batch_size)

        try:
            import server
            if getattr(server, "PromptServer", None) is not None and getattr(server.PromptServer, "instance", None) is not None:
                server.PromptServer.instance.send_sync("ssg_hmb_resolution", {
                    "lane": int(lane),
                    "width": int(final_w),
                    "height": int(final_h),
                    "aspect": str(aspect_intent)
                })
        except Exception:
            pass

        pristine_base_model = model
        if top_state == "INGEST" and model is not None:
            model, clean_pos, clean_neg, active_latent = self._apply_ingest_inpaint_support(
                model, clean_pos, clean_neg, active_latent, vae
            )

        # ── MODEL BUCKET ROUTING & REGIONAL ENGINE ARBITRATION ──
        unified_slots = effective_telemetry.get("unified_slots", {}) if effective_telemetry else {}
        regional_lora_map = effective_telemetry.get("regional_lora_map", {}) if effective_telemetry else {}
        regional_boxes = effective_telemetry.get("regional_boxes", []) if effective_telemetry else []
        pass0_regional_prompts = effective_telemetry.get("pass0_regional_prompts", {}) if effective_telemetry else {}

        bucket_info = classify_model_regional_bucket(family_key, spec)
        bucket_strategy = bucket_info["strategy"]
        is_unet_arch = _is_unet_architecture(family_key, spec)
        is_niche_dit = (bucket_strategy == REGIONAL_STRATEGY_DIT_NICHE_SOFT)

        def _bulldog_sort_key(box_dict):
            c = box_dict.get("coords") or [0.0, 0.0, 1.0, 1.0]
            try:
                x1_val = float(c[0])
            except Exception:
                x1_val = 0.0
            return (int(box_dict.get("z_index", 1)), -x1_val, int(box_dict.get("id", 0)))

        sorted_boxes = sorted(
            [b for b in regional_boxes if int(b.get("id", 0)) in range(1, 7)],
            key=_bulldog_sort_key
        )

        # Non-blocking distilled/Turbo guardrail warning when 3+ regional character boxes are active
        distilled_status_warning = None
        if len(sorted_boxes) >= 3 and _is_distilled_model(family_key, spec):
            distilled_status_warning = _DISTILLED_CROWD_WARNING
            record_sweep_guardrail(lane, "hold_my_beer.routing", "distilled_crowd_warning", distilled_status_warning, kind="guardrail")
            print(f"{AW_BLUE}[SSG Hold My Beer Warning]{AW_RESET} {distilled_status_warning}")

        # Resolve per-slot style locks (`match_scene` vs `2d_anime` for 2D-in-Photo Mode)
        raw_slot_style_map = effective_telemetry.get("slot_style_map", {}) if isinstance(effective_telemetry, dict) else {}
        slot_style_map = {}
        for b in sorted_boxes:
            bid = int(b.get("id", 0))
            slot_info = unified_slots.get(f"slot_{bid}", {}) if isinstance(unified_slots, dict) else {}
            raw_st = (
                b.get("slot_style")
                or slot_info.get("slot_style")
                or (raw_slot_style_map.get(bid) if isinstance(raw_slot_style_map, dict) else None)
                or (raw_slot_style_map.get(str(bid)) if isinstance(raw_slot_style_map, dict) else None)
                or SLOT_STYLE_MATCH_SCENE
            )
            slot_style_map[bid] = normalize_slot_style(raw_st)
        has_2d_in_photo_mode = bool(
            (isinstance(effective_telemetry, dict) and effective_telemetry.get("has_2d_in_photo_mode", False))
            or any(v == SLOT_STYLE_2D_ANIME for v in slot_style_map.values())
        )

        # Gather boxes that have a Character LoRA OR are locked to `2D / Anime Slot`
        # Ordered strictly front-to-back (FG -> MG -> BG) for depth-ordered silhouette subtraction.
        lora_target_boxes = []
        for b in sorted_boxes:
            bid = int(b.get("id", 0))
            slot_info = unified_slots.get(f"slot_{bid}", {})
            payload = (
                slot_info.get("lora")
                or regional_lora_map.get(bid)
                or regional_lora_map.get(str(bid))
            )
            if payload or slot_style_map.get(bid) == SLOT_STYLE_2D_ANIME:
                lora_target_boxes.append((b, payload))

        lora_target_boxes = sort_boxes_front_to_back(lora_target_boxes)
        character_lora_count = sum(1 for _, p in lora_target_boxes if p)

        seg_mode = str(deck_cfg.get("segmentation_mode", "AUTO")).upper()
        _raw_yolo_cfg = deck_cfg.get("yolo_model")
        seg_model_name = (
            str(_raw_yolo_cfg).strip()
            if (_raw_yolo_cfg is not None and not _is_auto_weight_request(_raw_yolo_cfg))
            else (_resolve_default_yolo_seg_name() or "AUTO")
        )
        niche_dit_profile = get_niche_dit_regional_profile(cast_count=len(sorted_boxes) or 1) if is_niche_dit else None
        seg_dilation = int(deck_cfg.get("seg_dilation", 22))
        if is_unet_arch:
            effective_seg_dilation = seg_dilation
        elif is_niche_dit:
            effective_seg_dilation = max(
                int(niche_dit_profile["v8_seg_dilation_min"]),
                min(int(niche_dit_profile["v8_seg_dilation_max"]), seg_dilation),
            )
        else:
            effective_seg_dilation = max(36, seg_dilation + 18)
        _dit_seg_dilation_clamped = (not is_unet_arch and not is_niche_dit and effective_seg_dilation != seg_dilation)
        seg_feather = int(deck_cfg.get("seg_feather", 12))
        if is_niche_dit:
            seg_feather = max(int(niche_dit_profile["v8_seg_feather_min"]), seg_feather)
        _matrix_reg_denoise = matrix_defaults.get("regional_denoise") if isinstance(matrix_defaults, dict) else None
        default_reg_denoise = (
            float(niche_dit_profile["v8_regional_denoise_default"])
            if is_niche_dit
            else (float(_matrix_reg_denoise) if _matrix_reg_denoise is not None else (0.85 if is_unet_arch else 0.72))
        )
        _raw_reg_d = float(deck_cfg.get("regional_denoise", default_reg_denoise))
        regional_denoise = max(0.20, min(1.00, _raw_reg_d))
        if is_niche_dit:
            _niche_reg_d = max(
                float(niche_dit_profile["v8_regional_denoise_min"]),
                min(float(niche_dit_profile["v8_regional_denoise_max"]), regional_denoise),
            )
            if _niche_reg_d != regional_denoise:
                record_sweep_guardrail(lane, "hold_my_beer.clamps", "niche_dit_regional_denoise_clamp", f"Clamped Bucket 7 niche DiT regional_denoise {regional_denoise:.2f} -> {_niche_reg_d:.2f}.", kind="clamp")
            regional_denoise = _niche_reg_d
        elif not is_unet_arch:
            _dit_reg_d = max(0.68, min(0.75, regional_denoise))
            if _dit_reg_d != regional_denoise:
                record_sweep_guardrail(lane, "hold_my_beer.clamps", "dit_regional_denoise_clamp", f"Clamped regional_denoise {regional_denoise:.2f} -> {_dit_reg_d:.2f}.", kind="clamp")
            regional_denoise = _dit_reg_d
        bulldog_fallback_denoise = max(0.70, min(0.80, float(deck_cfg.get("bulldog_fallback_denoise", 0.75))))
        enable_seam_blend = bool(deck_cfg.get("enable_seam_blend", True))
        blend_denoise = max(0.00, min(0.50, float(deck_cfg.get("blend_denoise", 0.28))))
        _raw_blend_denoise_for_log = blend_denoise
        _dit_blend_denoise_clamped = (not is_unet_arch and blend_denoise > 0.14)
        if _dit_blend_denoise_clamped:
            blend_denoise = 0.14

        v8_routing_mode = str(deck_cfg.get("v8_routing_mode", "AUTO")).upper()
        proxy_pose_active = bool(
            deck_cfg.get("proxy_pose_active", False)
            or (isinstance(effective_telemetry, dict) and effective_telemetry.get("proxy_pose_active", False))
            or deck_cfg.get("dit_force_v8_fallback", False)
            or seg_mode == "FORCE_SAM3"
        )

        distant_cast_fast_path = bool(
            isinstance(effective_telemetry, dict) and effective_telemetry.get("distant_cast_fast_path", False)
        )

        fk_lower = str(family_key or "").strip().lower()
        is_krea2_family = fk_lower.startswith("krea2")
        is_ideogram4_family = fk_lower in ("ideogram4", "ideogram46")
        use_dit_single_pass_regional = False
        use_dit_masked_single_pass = False
        use_unet_native_hooks = False
        engage_v8_multipass = False

        if distant_cast_fast_path:
            engage_v8_multipass = False
            use_unet_native_hooks = False
            use_dit_single_pass_regional = False
            use_dit_masked_single_pass = False
            record_sweep_guardrail(lane, "hold_my_beer.routing", "distant_cast_fast_path", "Forced single-pass Pass 0; bypassed V8 crops, LoRA hooks, and Seam Polish.", kind="override")
        elif v8_routing_mode == "FORCE_V8":
            engage_v8_multipass = True
            if is_unet_arch:
                if regional_denoise > 0.72:
                    record_sweep_guardrail(lane, "hold_my_beer.clamps", "force_v8_unet_regional_denoise_cap", f"Clamped {regional_denoise:.2f} -> 0.72.", kind="clamp")
                    regional_denoise = 0.72
                if blend_denoise > 0.16:
                    record_sweep_guardrail(lane, "hold_my_beer.clamps", "force_v8_unet_blend_denoise_cap", f"Clamped {blend_denoise:.2f} -> 0.16.", kind="clamp")
                    blend_denoise = 0.16
            record_sweep_guardrail(lane, "hold_my_beer.routing", "v8_routing_force_v8", "v8_routing_mode=FORCE_V8 engaged multi-pass engine.", kind="override")
        elif v8_routing_mode == "FAST_SINGLE":
            engage_v8_multipass = False
            use_unet_native_hooks = bool(bucket_strategy == REGIONAL_STRATEGY_UNET_NATIVE and sorted_boxes and character_lora_count > 0)
            if bucket_strategy == REGIONAL_STRATEGY_DIT_CHEST_PIN:
                if (
                    is_krea2_family
                    and (len(sorted_boxes) >= 2 or (len(sorted_boxes) >= 1 and character_lora_count > 0))
                    and supports_dit_single_pass_regional(model, family_key, spec)
                ):
                    use_dit_single_pass_regional = True
                # Bucket 4 Path B non-Krea2 DiTs stay unmasked (clean_pos, single_pass)
                # to avoid rectangular ConditioningSetMask clipping & attention fragmentation.
        elif bucket_strategy == REGIONAL_STRATEGY_UNET_NATIVE:
            # Buckets 1-3: Native single-pass regional + comfy.hooks LoRA isolation (zero burn)
            engage_v8_multipass = False
            use_unet_native_hooks = bool(sorted_boxes and character_lora_count > 0)
        elif bucket_strategy == REGIONAL_STRATEGY_DIT_CHEST_PIN:
            if is_krea2_family:
                # Bucket 4 Path A (Krea 2):
                # Keep single-pass joint-attention + per-token LoRA gating active EVEN when
                # character_lora_count > 0; reserve V8 multi-pass only for FORCE_V8 or proxy_pose_active.
                if proxy_pose_active:
                    engage_v8_multipass = True
                    use_dit_single_pass_regional = False
                elif (
                    (len(sorted_boxes) >= 2 or (len(sorted_boxes) >= 1 and character_lora_count > 0))
                    and supports_dit_single_pass_regional(model, family_key, spec)
                ):
                    use_dit_single_pass_regional = True
                    engage_v8_multipass = False
                elif character_lora_count > 0:
                    engage_v8_multipass = True
                    use_dit_single_pass_regional = False
            else:
                # Bucket 4 Path B (non-Krea2 DiT families):
                # - Character LoRA runs -> V8 DiT multi-pass (Pass 0 + 0.68-0.75 inpaint with widened 40px headroom)
                # - Non-LoRA multi-cast runs -> clean unified multi-character global prompt (single_pass, unmasked)
                if character_lora_count > 0:
                    engage_v8_multipass = True
        elif bucket_strategy == REGIONAL_STRATEGY_DIT_NICHE_SOFT:
            # Bucket 7 (Oddball/Niche DiT Soft: Anima, ERNIE, MOSS, PixArt-Sigma, NetaYume):
            # - Global-first single-pass cohesion when no Character LoRAs are active (zero hard vertical splices).
            # - Character LoRA runs -> gentle V8 multi-pass (soft global-first Pass 0 + reduced inpaint denoise/dilation).
            if character_lora_count > 0:
                engage_v8_multipass = True
            else:
                engage_v8_multipass = False
        else:
            # Buckets 5-6 (solo_duo_only): standard solo/duo single-pass run (no multi-cast regional passes)
            engage_v8_multipass = False

        if is_ideogram4_family:
            use_dit_masked_single_pass = False
            record_sweep_guardrail(lane, "hold_my_beer.routing", "ideogram4_no_cond_mask", "Ideogram 4.0 / 4.6 bypasses ConditioningSetMask to preserve native JSON schema.", kind="override")

        # Intentional 2D-in-Photo Mode: force V8 multi-pass so Global Pass 0 stays pure Photorealism
        # and each `2D / Anime Slot` executes isolated inside a tight 8-10px silhouette mask.
        if has_2d_in_photo_mode and not distant_cast_fast_path and lora_target_boxes:
            engage_v8_multipass = True
            use_dit_single_pass_regional = False
            use_dit_masked_single_pass = False
            use_unet_native_hooks = False
            record_sweep_guardrail(lane, "hold_my_beer.routing", "2d_in_photo_force_v8", "Forced V8 multi-pass for isolated 2D/Anime slot rendering.", kind="override")

        if _dit_seg_dilation_clamped and engage_v8_multipass and len(sorted_boxes) >= 2 and not is_ideogram4_family:
            record_sweep_guardrail(lane, "hold_my_beer.clamps", "dit_seg_dilation_floor", f"DiT pre-segmentation seg_dilation ceiling adjusted {seg_dilation}px -> {effective_seg_dilation}px (3-/4-cast adaptive cap: 16px/12px; >15% overlap: 10px).", kind="clamp")
        if _dit_blend_denoise_clamped and engage_v8_multipass and enable_seam_blend:
            record_sweep_guardrail(lane, "hold_my_beer.clamps", "dit_blend_denoise_cap", f"Clamped blend_denoise {_raw_blend_denoise_for_log:.2f} -> 0.14.", kind="clamp")

        clean_global_style = effective_telemetry.get("global_style_prompt") or effective_telemetry.get("positive_prompt", "")
        clean_regional_style = (
            str(effective_telemetry.get("regional_style_prompt") or "").strip()
            if (isinstance(effective_telemetry, dict) and "regional_style_prompt" in effective_telemetry)
            else str(clean_global_style or "").strip()
        )

        sampled_latent = active_latent
        multipass_engine_mode = "distant_scenic_fast_path" if distant_cast_fast_path else "single_pass"
        executed_extra_passes = 0
        executed_blend_denoise = 0.0
        skipped_dropped_slots = []
        v8_seg_meta = {}
        published_segmented_slot_masks = {}
        native_hook_meta = {"hooked_box_ids": [], "hooked_loras": [], "active_box_count": 0}
        dit_regional_meta = {"active": False, "region_count": 0, "gated_lora_boxes": [], "gated_layer_count": 0}

        # ── SSG SMART ASSISTANT STAGE 1 HOOK (ZERO-OVERHEAD WHEN DISARMED) ──
        _sa_mod = None
        try:
            from . import smart_assistant as _sa_candidate
            if lane != 99 and _sa_candidate.is_assistant_armed(lane=lane, telemetry=effective_telemetry if isinstance(effective_telemetry, dict) else None):
                _sa_mod = _sa_candidate
                record_sweep_assistant(lane, armed=True)
                _sa_audit = _sa_mod.audit_prompt_if_active(
                    lane=lane,
                    positive_prompt=str(clean_global_style or ""),
                    regional_prompts=effective_telemetry.get("regional_prompts") if isinstance(effective_telemetry, dict) else None,
                    telemetry=effective_telemetry if isinstance(effective_telemetry, dict) else None,
                )
                _sa_changed = bool(isinstance(_sa_audit, dict) and _sa_audit.get("changed"))
                _sa_notes = "; ".join(str(x) for x in (_sa_audit.get("notes") or [])) if isinstance(_sa_audit, dict) else ""
                if _sa_changed and _sa_audit.get("positive_prompt"):
                    clean_global_style = _sa_audit["positive_prompt"]
                    if isinstance(effective_telemetry, dict):
                        effective_telemetry["positive_prompt"] = clean_global_style
                        if isinstance(_sa_audit.get("regional_prompts"), dict):
                            effective_telemetry["regional_prompts"] = _sa_audit["regional_prompts"]
                record_sweep_assistant(
                    lane,
                    stage="prompt_audit",
                    changed=_sa_changed,
                    detail=_sa_notes or ("forced_off" if (isinstance(_sa_audit, dict) and _sa_audit.get("forced_off")) else "no changes"),
                )
            else:
                record_sweep_assistant(lane, armed=False)
        except Exception as _sa_init_err:
            record_sweep_assistant(lane, armed=False, stage="init_error", changed=False, detail=str(_sa_init_err))
            _sa_mod = None

        if engage_v8_multipass:
            eng_tag = "[SSG Bulldog Engine]" if is_unet_arch else "[SSG V8 Engine]"
            # ──────────────────────────────────────────────────────────────────────
            # PATHWAY A: HYBRID BULLDOG ENGINE (UNet 4D) / V8 MULTI-PASS (DiT / 5D)
            # Extra Pass Count == character_lora_count
            # ──────────────────────────────────────────────────────────────────────
            # PASS 0: Full-Canvas Cast Blueprint
            if is_unet_arch and sorted_boxes and pass0_regional_prompts:
                pass0_pos = self._compose_spatial_conditioning(
                    base_pos=clean_pos,
                    regional_masks=regional_masks,
                    telemetry=effective_telemetry,
                    clip_model=clip,
                    final_w=final_w,
                    final_h=final_h,
                    spatial_compression=compression,
                    clean_global_style=clean_global_style,
                    prompts_override=pass0_regional_prompts,
                )
                pass0_pos = self._apply_embedded_guidance(pass0_pos, exec_emb_guidance)
                if incoming_ref_latents:
                    pass0_pos = self._attach_reference_latents(pass0_pos, incoming_ref_latents)
                pass_order_desc = " -> ".join(f"Box {int(b.get('id', 0))}(z={int(b.get('z_index', 1))})" for b, _ in lora_target_boxes)
                print(
                    f"{AW_BLUE}{eng_tag}{AW_RESET} Pass 0 Cast Blueprint: spatialized UNet full-body footprints for {len(sorted_boxes)} box(es) "
                    f"(end_percent=0.65, 0.40 global floor, zero LoRA triggers). Scheduled LoRA order: [{pass_order_desc}]"
                )
            elif (not is_unet_arch) and (not is_ideogram4_family) and sorted_boxes:
                pass0_prompts_map = self._build_pass0_trigger_free_prompts(
                    sorted_boxes=sorted_boxes,
                    pass0_regional_prompts=pass0_regional_prompts,
                    effective_telemetry=effective_telemetry,
                    unified_slots=unified_slots,
                    regional_lora_map=regional_lora_map,
                )
                pass0_pos, pass0_dit_meta = compose_dit_spatial_conditioning(
                    base_pos=clean_pos,
                    regional_masks=regional_masks,
                    telemetry=effective_telemetry,
                    clip_model=clip,
                    final_w=final_w,
                    final_h=final_h,
                    spatial_compression=compression,
                    clean_global_style=clean_global_style,
                    prompts_override=pass0_prompts_map if pass0_prompts_map else None,
                    unified_slots=unified_slots,
                    set_area_to_bounds=bool(deck_cfg.get("set_area_to_bounds", False)),
                    global_env_bleed_floor=0.40,
                    regional_end_percent=0.50,
                    exec_emb_guidance=exec_emb_guidance,
                    incoming_ref_latents=incoming_ref_latents,
                    model_family=family_key,
                    bucket_strategy=bucket_strategy,
                )
                pass_order_desc = " -> ".join(f"Box {int(b.get('id', 0))}(z={int(b.get('z_index', 1))})" for b, _ in lora_target_boxes)
                print(
                    f"{AW_BLUE}{eng_tag}{AW_RESET} Pass 0 Cast Blueprint ({'Niche DiT Soft' if is_niche_dit else 'DiT'}): "
                    f"spatialized full-body footprints for {pass0_dit_meta.get('active_box_count', len(sorted_boxes))} box(es) "
                    f"(end_percent={pass0_dit_meta.get('regional_end_percent', 0.50):.2f}, "
                    f"global_floor={pass0_dit_meta.get('global_env_bleed_floor', 0.40):.2f}, "
                    f"reg_strength={pass0_dit_meta.get('regional_mask_strength', 1.0):.2f}, zero LoRA triggers). "
                    f"Scheduled LoRA order: [{pass_order_desc}]"
                )
            else:
                pass0_pos = clean_pos
                if incoming_ref_latents:
                    pass0_pos = self._attach_reference_latents(pass0_pos, incoming_ref_latents)
                if is_ideogram4_family and sorted_boxes:
                    print(
                        f"{AW_BLUE}{eng_tag}{AW_RESET} Pass 0 Cast Blueprint (Ideogram 4.0 / 4.6): bypassing ConditioningSetMask "
                        f"to preserve intact JSON schema with native 0-1000 bounding boxes."
                    )

            patched_global_model = self._apply_advanced_model_patchers(
                model, deck_cfg, spec, width=final_w, height=final_h, lane=lane
            )
            _sa_max_attempts = max(1, int(_sa_mod.get_assistant_supervisor().get_config().get("max_retries", 3))) if _sa_mod else 1
            master_samples = None
            for _sa_attempt in range(_sa_max_attempts):
                try:
                    pass0_latent = run_hmb_ksampler(
                        patched_global_model,
                        exec_seed,
                        exec_steps,
                        self._effective_sampler_cfg(patched_global_model, exec_cfg, lane=lane),
                        exec_sampler,
                        exec_scheduler,
                        pass0_pos,
                        clean_neg,
                        active_latent,
                        denoise=exec_denoise,
                        deck_cfg=deck_cfg,
                        width=final_w,
                        height=final_h,
                        compression=compression,
                        ideogram46_enabled=ideogram46_sched_enabled,
                        lane=lane,
                    )[0]
                    master_samples = pass0_latent["samples"].clone()
                    record_sweep_pass(lane, "pass0_cast_blueprint", "EXECUTED", f"attempt={_sa_attempt + 1}/{_sa_max_attempts}, boxes={len(sorted_boxes)}", res=f"{final_w}x{final_h}", denoise=round(exec_denoise, 2))
                except Exception as e:
                    if _sa_mod is not None:
                        _sa_mod.report_assistant_exception(str(unique_id or "?"), "SSGHoldMyBeer", e, lane=lane)
                        record_sweep_assistant(lane, stage="exception_report", changed=False, detail=f"Pass 0 exception: {e}")
                    print(f"{AW_BLUE}{eng_tag} Error{AW_RESET} Base pass failed: {e}")
                    raise RuntimeError(f"[SSG Hold My Beer] Pass 0 failed: {e}") from e

                if _sa_mod is None or vae is None:
                    break
                try:
                    _sa_dec = vae.decode_tiled(master_samples, tile_x=512, tile_y=512) if (hasattr(vae, "decode_tiled") and deck_cfg.get("tiled_vae", True)) else vae.decode(master_samples)
                    _sa_res = _sa_mod.on_pass0_inspect(
                        image=_sa_dec,
                        expected_cast=len(sorted_boxes) if sorted_boxes else int(effective_telemetry.get("box_count", 0) or 0),
                        regional_boxes=sorted_boxes,
                        prompt_text=str(clean_global_style or ""),
                        seed=exec_seed,
                        attempt=_sa_attempt,
                        lane=lane,
                    )
                    del _sa_dec
                    _sa_healed = bool(isinstance(_sa_res.get("healed_boxes"), list) and _sa_res.get("heal_actions"))
                    if isinstance(_sa_res.get("healed_boxes"), list) and _sa_res["healed_boxes"]:
                        sorted_boxes = list(_sa_res["healed_boxes"])
                        if isinstance(effective_telemetry, dict):
                            effective_telemetry["regional_boxes"] = sorted_boxes
                    _sa_retry = bool(_sa_res.get("should_retry") and (_sa_attempt + 1) < _sa_max_attempts)
                    record_sweep_assistant(
                        lane,
                        stage=f"pass0_inspect_attempt_{_sa_attempt + 1}",
                        changed=bool(_sa_healed or _sa_retry),
                        detail=f"passed={_sa_res.get('passed')}, retry={_sa_retry}, healed={_sa_healed}, reason={_sa_res.get('reason', 'ok')}",
                    )
                    if _sa_retry:
                        record_sweep_fallback(lane, "pass0_cast_blueprint", "smart_assistant_retry", f"attempt {_sa_attempt + 1} rejected -> next_seed={_sa_res.get('next_seed', exec_seed + 1)}: {_sa_res.get('reason', '')}")
                        exec_seed = int(_sa_res.get("next_seed", exec_seed + 1))
                        mm.soft_empty_cache()
                        gc.collect()
                        continue
                except Exception as _sa_err:
                    record_sweep_assistant(lane, stage="pass0_inspect_error", changed=False, detail=str(_sa_err))
                    print(f"{AW_BLUE}[SSG Smart Assistant Warning]{AW_RESET} Pass 0 audit bypassed: {_sa_err}")
                break

            del patched_global_model, pass0_pos
            mm.soft_empty_cache()
            gc.collect()

            # Squeeze-safe negative indexing supports 4D image latents and 5D video/Krea latents identically
            cur_latent_h, cur_latent_w = master_samples.shape[-2], master_samples.shape[-1]
            is_bulldog_unet = bool(is_unet_arch and master_samples.ndim == 4)
            multipass_engine_mode = "hybrid_bulldog" if is_bulldog_unet else "v8_full_canvas"

            # ── INTERMEDIATE CHARACTER SILHOUETTE SEGMENTATION (V8 PRECISION) ──
            # Segment ALL active cast slots (not just LoRA slots) so front-layer (FG) core
            # silhouettes can be subtracted from rear-layer (MG/BG) passes and published
            # to downstream face detailing for strict slot-to-face crop binding.
            silhouette_masks = {}
            core_silhouette_masks = {}
            seg_ran = False

            if seg_mode != "BOX_ONLY" and vae is not None:
                try:
                    print(f"{AW_BLUE}{eng_tag}{AW_RESET} Decoding Pass 0 canvas for V8 silhouette extraction using {seg_model_name}...")
                    if hasattr(vae, "decode_tiled") and deck_cfg.get("tiled_vae", True):
                        decoded_pass0 = vae.decode_tiled(master_samples, tile_x=512, tile_y=512)
                    else:
                        decoded_pass0 = vae.decode(master_samples)

                    if decoded_pass0 is not None:
                        while decoded_pass0.dim() > 4:
                            decoded_pass0 = decoded_pass0.squeeze(1)
                        img_np = decoded_pass0[0].cpu().numpy()
                        seg_target_boxes = sorted_boxes if sorted_boxes else [b_tuple[0] for b_tuple in lora_target_boxes]
                        silhouette_masks, core_silhouette_masks, v8_seg_meta = segment_character_silhouettes(
                            img_np,
                            seg_target_boxes,
                            dilation=effective_seg_dilation,
                            feather=seg_feather,
                            yolo_model_name=seg_model_name,
                            slot_style_map=slot_style_map,
                            cast_count=len(seg_target_boxes),
                            return_details=True,
                        )
                        seg_ran = bool(v8_seg_meta.get("seg_ran", False))
                        _sw_seg = get_sweep_diagnostics(lane=lane)
                        if _sw_seg is not None:
                            _t_ids = sorted(int(b.get("id", 0)) for b in seg_target_boxes if int(b.get("id", 0)) > 0)
                            _d_ids = sorted(int(k) for k in silhouette_masks.keys())
                            _m_ids = [bid for bid in _t_ids if bid not in _d_ids]
                            _sw_seg["sampling"]["segmentation"] = {
                                "seg_ran": seg_ran,
                                "tier": str(v8_seg_meta.get("tier", "unknown")),
                                "model_label": str(v8_seg_meta.get("model_label", seg_model_name)),
                                "target_box_count": len(_t_ids),
                                "detected_box_count": len(_d_ids),
                                "detected_box_ids": _d_ids,
                                "missed_box_ids": _m_ids,
                                "clamped_box_ids": list(v8_seg_meta.get("clamped_box_ids", [])),
                                "anime_tight_box_ids": list(v8_seg_meta.get("anime_tight_box_ids", [])),
                                "pre_seg_dilation_ceiling": int(effective_seg_dilation),
                                "per_box_dilation": {str(k): int(v) for k, v in (v8_seg_meta.get("per_box_dilation") or {}).items()},
                            }
                            _sw_seg["cast_diagnostics"]["pass0_detected_count"] = len(_d_ids)
                            _sw_seg["cast_diagnostics"]["pass0_detected_box_ids"] = _d_ids
                            if seg_ran and _m_ids:
                                for _mid in _m_ids:
                                    record_sweep_cast_drop(lane, "hold_my_beer.pass0_segmentation", "no_person_silhouette_detected", box_id=_mid)
                        if core_silhouette_masks:
                            published_segmented_slot_masks = {
                                int(k): (v.detach().float().cpu() if torch.is_tensor(v) else torch.from_numpy(np.asarray(v, dtype=np.float32)))
                                for k, v in core_silhouette_masks.items()
                            }
                        if silhouette_masks:
                            print(
                                f"{AW_BLUE}{eng_tag}{AW_RESET} Validated {len(silhouette_masks)}/{len(seg_target_boxes)} "
                                f"V8 silhouette(s) from Pass 0 (clamped={v8_seg_meta.get('clamped_box_ids', [])}, "
                                f"2d_tight={v8_seg_meta.get('anime_tight_box_ids', [])})."
                            )
                        del decoded_pass0, img_np
                        mm.soft_empty_cache()
                except Exception as e:
                    record_sweep_fallback(lane, "hold_my_beer.segmentation", "segmentation_bypassed", str(e))
                    print(f"{AW_BLUE}{eng_tag} Warning{AW_RESET} Pass 0 silhouette extraction bypassed: {e}")

            mask_tensor_full = None
            if regional_masks is not None and torch.is_tensor(regional_masks):
                mask_tensor_full = regional_masks.unsqueeze(0) if regional_masks.dim() == 2 else regional_masks

            # Native pixel budget for UNet Bulldog working resolution (~0.5–1.0 MP clamped)
            native_px_budget = 1048576
            if spec and getattr(spec, "native_resolutions", None):
                try:
                    _nbw, _nbh = str(spec.native_resolutions[0]).split("x")
                    native_px_budget = int(_nbw) * int(_nbh)
                except Exception:
                    native_px_budget = 1048576

            # Iterate depth-ordered front-to-back (FG -> MG -> BG) over LoRA / 2D-Anime slots
            anime_protected_masks_latent = []
            for box_data, lora_payload in lora_target_boxes:
                box_id = int(box_data.get("id", 0))
                slot_info = unified_slots.get(f"slot_{box_id}", {})
                box_prompt = slot_info.get("prompt") or box_data.get("prompt") or box_data.get("compiled_prompt") or ""
                slot_style = slot_style_map.get(box_id, SLOT_STYLE_MATCH_SCENE)

                # 1. Resolve Mask & 3-/4-Cast Dropped-Slot Whiteout Guard
                # Check dropped-slot whiteout guard against raw Pass 0 detections BEFORE
                # popping pose-incompatible silhouettes for soft regional fallback.
                skip_dropped, drop_reason = should_skip_dropped_multicast_slot(
                    box_id=box_id,
                    box_data=box_data,
                    silhouette_masks=silhouette_masks,
                    core_masks=core_silhouette_masks,
                    total_cast_count=len(sorted_boxes),
                    seg_ran=seg_ran,
                )
                if skip_dropped:
                    skipped_dropped_slots.append({"box_id": box_id, "reason": drop_reason})
                    record_sweep_guardrail(
                        lane,
                        "hold_my_beer.multipass",
                        "dropped_slot_whiteout_guard",
                        f"Box {box_id}: skipped on {len(sorted_boxes)}-cast layout ({drop_reason}).",
                        kind="skip",
                    )
                    record_sweep_cast_drop(lane, "hold_my_beer.whiteout_guard", drop_reason, box_id=box_id)
                    record_sweep_pass(lane, f"regional_box_{box_id}", "SKIPPED", f"whiteout guard ({drop_reason})")
                    print(
                        f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Dropped-slot whiteout guard skipped "
                        f"unmaterialized {len(sorted_boxes)}-cast slot ({drop_reason}) -> preserving clean Pass 0 background."
                    )
                    continue

                has_pass0_silhouette = (box_id in silhouette_masks)
                if has_pass0_silhouette:
                    sil_compat, sil_metrics = _check_pose_silhouette_compatibility(
                        box_prompt,
                        silhouette_masks[box_id],
                        pose_hint=str(box_data.get("pose_text") or ""),
                    )
                    if not sil_compat:
                        has_pass0_silhouette = False
                        silhouette_masks.pop(box_id, None)
                        core_silhouette_masks.pop(box_id, None)
                        record_sweep_guardrail(
                            lane,
                            "hold_my_beer.pose_compat",
                            "upright_silhouette_released",
                            f"Box {box_id}: h/w={sil_metrics['hw_ratio']:.2f}, v_span={sil_metrics['v_span']:.2f} for pose '{sil_metrics['matched_pose']}'.",
                            kind="fallback",
                        )
                        print(
                            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Released upright Pass 0 YOLO silhouette "
                            f"(h/w={sil_metrics['hw_ratio']:.2f}, v_span={sil_metrics['v_span']:.2f}) for floor/kneeling pose "
                            f"('{sil_metrics['matched_pose']}') -> falling back to soft regional mask."
                        )
                if has_pass0_silhouette:
                    sil_tensor = silhouette_masks[box_id]
                    # Ensure 4D tensor before interpolation [1, 1, H, W]
                    while sil_tensor.dim() < 4:
                        sil_tensor = sil_tensor.unsqueeze(0)
                    box_mask_latent = F.interpolate(
                        sil_tensor.float(),
                        size=(cur_latent_h, cur_latent_w),
                        mode="bilinear",
                        align_corners=False
                    )
                else:
                    if not is_unet_arch:
                        box_mask_latent = self._build_feathered_bbox_mask(
                            box_data,
                            cur_latent_h,
                            cur_latent_w,
                            feather_frac=(float(niche_dit_profile["v8_bbox_feather_frac"]) if is_niche_dit else 0.18),
                            for_dit_inpaint=(not is_niche_dit),
                        )
                    elif is_bulldog_unet and len(sorted_boxes) >= 3:
                        record_sweep_guardrail(
                            lane,
                            "hold_my_beer.bulldog",
                            "empty_lane_skip_3plus",
                            f"Box {box_id}: no Pass 0 person silhouette on {len(sorted_boxes)}-cast UNet scene -> skipped.",
                            kind="skip",
                        )
                        record_sweep_cast_drop(
                            lane,
                            "hold_my_beer.bulldog_no_pass0_silhouette",
                            f"no_pass0_silhouette_on_{len(sorted_boxes)}cast_unet",
                            box_id=box_id,
                        )
                        record_sweep_pass(lane, f"bulldog_box_{box_id}", "SKIPPED", "no Pass 0 silhouette on 3+ cast UNet")
                        print(
                            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: No Pass 0 person silhouette matched on {len(sorted_boxes)}-cast UNet scene "
                            "-> skipping empty-lane Bulldog crop pass to preserve coherent Pass 0 scene."
                        )
                        continue
                    else:
                        orig_box_idx = next((i for i, b in enumerate(regional_boxes) if int(b.get("id", 0)) == box_id), None)
                        if mask_tensor_full is not None and orig_box_idx is not None and orig_box_idx < mask_tensor_full.shape[0]:
                            box_mask_raw = mask_tensor_full[orig_box_idx:orig_box_idx+1].clone()
                        else:
                            box_mask_raw = _build_soft_radial_fallback_mask(
                                box_data,
                                sorted_boxes,
                                width=cur_latent_w * compression,
                                height=cur_latent_h * compression,
                                feather=max(20, seg_feather + 10),
                            )

                        box_mask_latent = F.interpolate(
                            box_mask_raw.unsqueeze(1).float() if box_mask_raw.dim() == 3 else box_mask_raw.float(),
                            size=(cur_latent_h, cur_latent_w),
                            mode="bilinear",
                            align_corners=False
                        )
                        del box_mask_raw

                # Match 5D latent shape [B, C, T, H, W] if needed
                if master_samples.ndim == 5 and box_mask_latent.dim() == 4:
                    box_mask_latent = box_mask_latent.unsqueeze(2)

                # 2. Isolated Model + CLIP Cloning with Dedicated Character LoRA
                isolated_model = model.clone()
                isolated_clip = clip.clone() if clip is not None else None
                if isinstance(lora_payload, dict):
                    lora_filename = lora_payload.get("file") or lora_payload.get("name")
                    m_weight = float(lora_payload.get("model_weight", 1.0))
                    c_weight = float(lora_payload.get("clip_weight", 1.0))
                    _reg_lora_cnt = count_active_regional_loras(regional_lora_map) or count_active_regional_loras(_init_reg_stack)
                    m_weight, c_weight, _ = cap_regional_lora_weights(
                        m_weight,
                        c_weight,
                        _reg_lora_cnt,
                        entry=lora_payload,
                        name=str(lora_filename or ""),
                        model_family=family_key,
                    )
                    lora_path = find_actual_lora_path(lora_filename)
                    if lora_path and os.path.exists(lora_path):
                        lora_sd = None
                        try:
                            lora_sd = comfy.utils.load_torch_file(lora_path, safe_load=True)
                            isolated_model, isolated_clip = comfy.sd.load_lora_for_models(
                                isolated_model, isolated_clip, lora_sd, m_weight, c_weight
                            )
                            print(f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Model+CLIP cloned with isolated LoRA '{lora_filename}' (M:{m_weight}, C:{c_weight}, style={slot_style})")
                        except Exception as e:
                            record_sweep_fallback(lane, f"hold_my_beer.regional_box_{box_id}", "lora_load_fault", f"LoRA '{lora_filename}': {e}")
                            print(f"{AW_BLUE}{eng_tag} Error{AW_RESET} Box [{box_id}] LoRA load fault: {e}")
                        finally:
                            del lora_sd

                patched_isolated_model = None
                local_latent = None
                local_pos = None
                pass_ctx = None
                active_reg_clip = isolated_clip if isolated_clip is not None else clip

                # 3. Character Pass Execution (Hybrid Bulldog UNet 4D OR Preserved DiT/5D V8)
                try:
                    pass_ctx = {
                        "master_samples": master_samples,
                        "box_data": box_data,
                        "all_boxes": sorted_boxes,
                        "box_id": box_id,
                        "box_prompt": box_prompt,
                        "slot_style": slot_style,
                        "is_unet_arch": is_unet_arch,
                        "has_pass0_silhouette": has_pass0_silhouette,
                        "seg_ran": seg_ran,
                        "box_mask_latent": box_mask_latent,
                        "all_silhouette_masks": silhouette_masks,
                        "core_silhouette_masks": core_silhouette_masks,
                        "isolated_model": isolated_model,
                        "active_reg_clip": active_reg_clip,
                        "clean_pos": clean_pos,
                        "clean_neg": clean_neg,
                        "clean_regional_style": "" if slot_style == SLOT_STYLE_2D_ANIME else clean_regional_style,
                        "clean_global_style": clean_global_style,
                        "deck_cfg": deck_cfg,
                        "spec": spec,
                        "compression": compression,
                        "native_px_budget": native_px_budget,
                        "final_w": final_w,
                        "final_h": final_h,
                        "exec_seed": exec_seed,
                        "exec_steps": exec_steps,
                        "exec_cfg": exec_cfg,
                        "exec_sampler": exec_sampler,
                        "exec_scheduler": exec_scheduler,
                        "exec_emb_guidance": exec_emb_guidance,
                        "regional_denoise": regional_denoise,
                        "bulldog_fallback_denoise": bulldog_fallback_denoise,
                        "incoming_ref_latents": incoming_ref_latents,
                        "eng_tag": eng_tag,
                        "vae": vae,
                        "seg_model_name": seg_model_name,
                        "seg_mode": seg_mode,
                        "skipped_dropped_slots": skipped_dropped_slots,
                        "lane": lane,
                    }
                    if is_bulldog_unet:
                        self._run_bulldog_unet_crop_pass(pass_ctx)
                        executed_extra_passes += 1
                    else:
                        master_samples = self._run_v8_dit_or_5d_pass(pass_ctx)
                        executed_extra_passes += 1
                    if slot_style == SLOT_STYLE_2D_ANIME and box_mask_latent is not None:
                        anime_protected_masks_latent.append(box_mask_latent.detach().float().cpu().clamp(0.0, 1.0))
                except Exception as e:
                    record_sweep_fallback(lane, f"hold_my_beer.regional_box_{box_id}", "regional_pass_fault", str(e))
                    record_sweep_cast_drop(lane, "hold_my_beer.regional_pass_fault", str(e), box_id=box_id)
                    print(f"{AW_BLUE}{eng_tag} Error{AW_RESET} Box [{box_id}] regional pass fault: {e}")

                # 6. Explicit VRAM Model Unpatch & Memory Purge
                for m_obj in (patched_isolated_model, isolated_model):
                    if m_obj is not None:
                        safe_cleanup_patched_model(m_obj)
                if isolated_clip is not None and hasattr(isolated_clip, "patcher"):
                    safe_cleanup_patched_model(isolated_clip.patcher)
                del patched_isolated_model, isolated_model, isolated_clip, active_reg_clip, pass_ctx, local_pos, local_latent, box_mask_latent
                mm.soft_empty_cache()
                gc.collect()

            del silhouette_masks, core_silhouette_masks, mask_tensor_full
            mm.soft_empty_cache()

            master_latent = {"samples": master_samples}

            # PASS FINAL: Whole-Canvas Seam Polish Pass (capped <= 0.14 on DiTs, skipped when clean / 0 passes)
            if enable_seam_blend and blend_denoise > 0.0 and executed_extra_passes > 0:
                master_latent, executed_blend_denoise = run_seam_polish_pass(
                    master_latent=master_latent,
                    model=model,
                    clip=clip,
                    deck_cfg=deck_cfg,
                    spec=spec,
                    final_w=final_w,
                    final_h=final_h,
                    clean_global_style=clean_global_style,
                    clean_pos=clean_pos,
                    clean_neg=clean_neg,
                    exec_seed=exec_seed,
                    exec_steps=exec_steps,
                    exec_cfg=exec_cfg,
                    exec_sampler=exec_sampler,
                    exec_scheduler=exec_scheduler,
                    exec_emb_guidance=exec_emb_guidance,
                    incoming_ref_latents=incoming_ref_latents,
                    blend_denoise=blend_denoise,
                    anime_protected_masks_latent=anime_protected_masks_latent,
                    eng_tag=eng_tag,
                    lane=lane,
                )
            else:
                anime_protected_masks_latent.clear()

            sampled_latent = master_latent

        # ──────────────────────────────────────────────────────────────────────
        # PATHWAY B: SINGLE-PASS SAMPLING
        #   - Buckets 1-3: Native Regional + Native comfy.hooks LoRA Isolation (Zero Burn)
        #   - Bucket 4 Path A: Krea 2 Joint Attention Masking + Per-Token LoRA Gating
        #   - Buckets 5-6 / Solo: Standard Single-Pass
        # ──────────────────────────────────────────────────────────────────────
        elif model is not None:
            patched_model = self._apply_advanced_model_patchers(
                model, deck_cfg, spec, width=final_w, height=final_h, lane=lane
            )
            dit_cleanup_handle = None

            try:
                if distant_cast_fast_path:
                    active_pos_conditioning = clean_pos
                    if incoming_ref_latents:
                        active_pos_conditioning = self._attach_reference_latents(active_pos_conditioning, incoming_ref_latents)
                    multipass_engine_mode = "distant_scenic_fast_path"
                    print(
                        f"{AW_BLUE}[SSG Distant Scenic Fast Path]{AW_RESET} Bypassing V8 crops, LoRA hooks, and Seam Polish — "
                        f"executing single Pass 0 render at seed={exec_seed}."
                    )
                elif use_dit_single_pass_regional:
                    patched_model, active_pos_conditioning, dit_cleanup_handle, dit_regional_meta = prepare_dit_single_pass_regional(
                        patched_model=patched_model,
                        base_pos=clean_pos,
                        regional_masks=regional_masks,
                        telemetry=effective_telemetry,
                        clip_model=clip,
                        final_w=final_w,
                        final_h=final_h,
                        spatial_compression=compression,
                        clean_global_style=clean_global_style,
                        exec_emb_guidance=exec_emb_guidance,
                        incoming_ref_latents=incoming_ref_latents,
                        unified_slots=unified_slots,
                        regional_lora_map=regional_lora_map,
                    )
                    multipass_engine_mode = "dit_single_pass_regional" if dit_regional_meta.get("active") else "single_pass"
                elif use_dit_masked_single_pass and (not is_ideogram4_family) and sorted_boxes:
                    active_pos_conditioning, dit_masked_meta = compose_dit_spatial_conditioning(
                        base_pos=clean_pos,
                        regional_masks=regional_masks,
                        telemetry=effective_telemetry,
                        clip_model=clip,
                        final_w=final_w,
                        final_h=final_h,
                        spatial_compression=compression,
                        clean_global_style=clean_global_style,
                        unified_slots=unified_slots,
                        set_area_to_bounds=bool(deck_cfg.get("set_area_to_bounds", False)),
                        global_env_bleed_floor=0.40,
                        regional_end_percent=0.50,
                        exec_emb_guidance=exec_emb_guidance,
                        incoming_ref_latents=incoming_ref_latents,
                        model_family=family_key,
                        bucket_strategy=bucket_strategy,
                    )
                    multipass_engine_mode = (
                        ("dit_niche_soft_single_pass" if is_niche_dit else "dit_masked_single_pass")
                        if dit_masked_meta.get("active_box_count", 0) > 0
                        else "single_pass"
                    )
                    print(
                        f"{AW_BLUE}[SSG DiT Regional]{AW_RESET} {bucket_info.get('bucket_label', 'Bucket 4')} single-pass masked conditioning ({family_key}): "
                        f"{dit_masked_meta.get('active_box_count', 0)} full-body region(s), "
                        f"end_percent={dit_masked_meta.get('regional_end_percent', 0.50):.2f}, "
                        f"global_floor={dit_masked_meta.get('global_env_bleed_floor', 0.40):.2f}, "
                        f"reg_strength={dit_masked_meta.get('regional_mask_strength', 1.0):.2f}."
                    )
                elif bucket_strategy == REGIONAL_STRATEGY_UNET_NATIVE and sorted_boxes:
                    active_pos_conditioning, native_hook_meta = self._compose_spatial_conditioning(
                        base_pos=clean_pos,
                        regional_masks=regional_masks,
                        telemetry=effective_telemetry,
                        clip_model=clip,
                        final_w=final_w,
                        final_h=final_h,
                        spatial_compression=compression,
                        clean_global_style=clean_global_style,
                        attach_lora_hooks=use_unet_native_hooks,
                        unified_slots=unified_slots,
                        regional_lora_map=regional_lora_map,
                        set_area_to_bounds=bool(deck_cfg.get("set_area_to_bounds", False)),
                        return_meta=True,
                        model_family=family_key,
                    )
                    active_pos_conditioning = self._apply_embedded_guidance(active_pos_conditioning, exec_emb_guidance)
                    if incoming_ref_latents:
                        active_pos_conditioning = self._attach_reference_latents(active_pos_conditioning, incoming_ref_latents)
                    if use_unet_native_hooks and native_hook_meta.get("hooked_box_ids"):
                        multipass_engine_mode = "unet_native_hooks"
                        print(
                            f"{AW_BLUE}[SSG Native Hooks]{AW_RESET} Executing single-pass UNet sampling at seed={exec_seed} "
                            f"with {len(native_hook_meta['hooked_box_ids'])} hooked box(es) (0 extra passes, 0.00 seam polish)."
                        )
                    else:
                        multipass_engine_mode = "single_pass"
                else:
                    active_pos_conditioning = clean_pos
                    if incoming_ref_latents:
                        active_pos_conditioning = self._attach_reference_latents(active_pos_conditioning, incoming_ref_latents)
                    multipass_engine_mode = "single_pass"

                _sa_sp_attempts = max(1, int(_sa_mod.get_assistant_supervisor().get_config().get("max_retries", 3))) if _sa_mod else 1
                for _sa_sp_idx in range(_sa_sp_attempts):
                    sampled_latent = run_hmb_ksampler(
                        patched_model,
                        exec_seed,
                        exec_steps,
                        self._effective_sampler_cfg(patched_model, exec_cfg, lane=lane),
                        exec_sampler,
                        exec_scheduler,
                        active_pos_conditioning,
                        clean_neg,
                        active_latent,
                        denoise=exec_denoise,
                        deck_cfg=deck_cfg,
                        width=final_w,
                        height=final_h,
                        compression=compression,
                        ideogram46_enabled=ideogram46_sched_enabled,
                        lane=lane,
                    )[0]
                    record_sweep_pass(lane, multipass_engine_mode, "EXECUTED", f"attempt={_sa_sp_idx + 1}/{_sa_sp_attempts}, boxes={len(sorted_boxes)}", res=f"{final_w}x{final_h}", denoise=round(exec_denoise, 2))
                    if _sa_mod is None or vae is None:
                        break
                    try:
                        _sa_sp_dec = vae.decode_tiled(sampled_latent["samples"], tile_x=512, tile_y=512) if (hasattr(vae, "decode_tiled") and deck_cfg.get("tiled_vae", True)) else vae.decode(sampled_latent["samples"])
                        _sa_sp_res = _sa_mod.on_pass0_inspect(
                            image=_sa_sp_dec,
                            expected_cast=len(sorted_boxes) if sorted_boxes else int(effective_telemetry.get("box_count", 0) or 0),
                            regional_boxes=sorted_boxes,
                            prompt_text=str(clean_global_style or ""),
                            seed=exec_seed,
                            attempt=_sa_sp_idx,
                            lane=lane,
                        )
                        del _sa_sp_dec
                        _sa_sp_healed = bool(isinstance(_sa_sp_res.get("healed_boxes"), list) and _sa_sp_res.get("heal_actions"))
                        if isinstance(_sa_sp_res.get("healed_boxes"), list) and _sa_sp_res["healed_boxes"]:
                            sorted_boxes = list(_sa_sp_res["healed_boxes"])
                            if isinstance(effective_telemetry, dict):
                                effective_telemetry["regional_boxes"] = sorted_boxes
                        _sa_sp_retry = bool(_sa_sp_res.get("should_retry") and (_sa_sp_idx + 1) < _sa_sp_attempts)
                        record_sweep_assistant(
                            lane,
                            stage=f"single_pass_inspect_attempt_{_sa_sp_idx + 1}",
                            changed=bool(_sa_sp_healed or _sa_sp_retry),
                            detail=f"passed={_sa_sp_res.get('passed')}, retry={_sa_sp_retry}, healed={_sa_sp_healed}, reason={_sa_sp_res.get('reason', 'ok')}",
                        )
                        if _sa_sp_retry:
                            record_sweep_fallback(lane, multipass_engine_mode, "smart_assistant_retry", f"attempt {_sa_sp_idx + 1} rejected -> next_seed={_sa_sp_res.get('next_seed', exec_seed + 1)}: {_sa_sp_res.get('reason', '')}")
                            exec_seed = int(_sa_sp_res.get("next_seed", exec_seed + 1))
                            mm.soft_empty_cache()
                            gc.collect()
                            continue
                    except Exception as _sa_sp_err:
                        record_sweep_assistant(lane, stage="single_pass_inspect_error", changed=False, detail=str(_sa_sp_err))
                        print(f"{AW_BLUE}[SSG Smart Assistant Warning]{AW_RESET} Single-pass audit bypassed: {_sa_sp_err}")
                    break
            except Exception as e:
                if _sa_mod is not None:
                    _sa_mod.report_assistant_exception(str(unique_id or "?"), "SSGHoldMyBeer", e, lane=lane)
                print(f"{AW_BLUE}[SSG Hold My Beer Error]{AW_RESET} Single-pass sampling fault: {e}")
                raise RuntimeError(f"[SSG Hold My Beer] Single-pass sampling fault: {e}") from e
            finally:
                if dit_cleanup_handle is not None:
                    cleanup_dit_single_pass_regional(dit_cleanup_handle)
                else:
                    safe_cleanup_patched_model(patched_model)
                del patched_model
                mm.soft_empty_cache()
                gc.collect()

        # Standalone DiT Multi-Cast Head+Hair Identity Refiner (after Pass 0 / single-pass)
        _dropped_box_ids = {
            int(entry["box_id"])
            for entry in skipped_dropped_slots
            if isinstance(entry, dict) and entry.get("box_id") is not None
        }
        (
            sampled_latent,
            dit_head_refiner_completed,
            dit_head_refiner_count,
            dit_head_refiner_boxes,
        ) = run_dit_head_refiner_pass(
            sampled_latent=sampled_latent,
            pristine_base_model=pristine_base_model,
            clip=clip,
            vae=vae,
            sorted_boxes=sorted_boxes,
            family_key=family_key,
            spec=spec,
            exec_seed=exec_seed,
            exec_steps=exec_steps,
            exec_cfg=exec_cfg,
            exec_sampler=exec_sampler,
            exec_scheduler=exec_scheduler,
            effective_telemetry=effective_telemetry,
            clean_global_style=clean_global_style,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
            incoming_ref_latents=incoming_ref_latents,
            exec_emb_guidance=exec_emb_guidance,
            deck_cfg=deck_cfg,
            distant_cast_fast_path=distant_cast_fast_path,
            skipped_box_ids=_dropped_box_ids,
            lane=lane,
        )

        # Hi-Res Latent Refiner Pass (Guarded on native high-res Bucket 4 DiTs incl. krea2_*)
        is_native_hires_dit = _is_native_hires_dit(family_key, spec)
        widget_hires_str = str(hires_scale or "OFF").strip()
        if is_native_hires_dit:
            raw_hires = widget_hires_str if widget_hires_str.upper() != "OFF" else "OFF"
        else:
            raw_hires = widget_hires_str if widget_hires_str.upper() != "OFF" else str(deck_cfg.get("hires_scale", "OFF") or "OFF").strip()
        clean_hires = str(raw_hires).strip().lower()

        if clean_hires in ["1.5x", "2.0x", "1.5", "2.0"] and sampled_latent is not None and "samples" in sampled_latent:
            sampled_latent = run_hires_refiner_pass(
                sampled_latent=sampled_latent,
                raw_hires=raw_hires,
                clean_hires=clean_hires,
                model=model,
                clip=clip,
                vae=vae,
                deck_cfg=deck_cfg,
                spec=spec,
                family_key=family_key,
                compression=compression,
                exec_seed=exec_seed,
                exec_steps=exec_steps,
                exec_cfg=exec_cfg,
                exec_sampler=exec_sampler,
                exec_scheduler=exec_scheduler,
                exec_emb_guidance=exec_emb_guidance,
                clean_pos=clean_pos,
                clean_neg=clean_neg,
                clean_global_style=clean_global_style,
                incoming_ref_latents=incoming_ref_latents,
                use_dit_single_pass_regional=use_dit_single_pass_regional,
                is_unet_arch=is_unet_arch,
                sorted_boxes=sorted_boxes,
                regional_masks=regional_masks,
                effective_telemetry=effective_telemetry,
                unified_slots=unified_slots,
                regional_lora_map=regional_lora_map,
                lane=lane,
            )

        # Bus Telemetry Broadcast (Consolidating global + regional LoRA stacks)
        active_loras_report = []
        if bus_lora_info:
            active_loras_report.extend(bus_lora_info.get("stack", []))
            active_loras_report.extend(bus_lora_info.get("regional_stack", []))
        elif regional_lora_map:
            active_loras_report.extend(list(regional_lora_map.values()))

        v8_report = {
            "active": bool(engage_v8_multipass),
            "engine": str(multipass_engine_mode),
            "bucket": int(bucket_info["bucket"]),
            "bucket_label": str(bucket_info["bucket_label"]),
            "strategy": str(bucket_strategy),
            "yolo_model": str(get_cached_yolo_seg_name() or seg_model_name),
            "segmentation_mode": str(seg_mode),
            "dilation": int(effective_seg_dilation),
            "feather": int(seg_feather),
            "regional_denoise": float(regional_denoise) if engage_v8_multipass else 0.0,
            "fallback_denoise": float(bulldog_fallback_denoise) if engage_v8_multipass else 0.0,
            "blend_denoise": float(executed_blend_denoise),
            "character_passes": int(executed_extra_passes),
            "hooked_boxes": list(native_hook_meta.get("hooked_box_ids", [])),
            "dit_gated_layers": int(dit_regional_meta.get("gated_layer_count", 0)),
            "dit_head_refiner_completed": bool(dit_head_refiner_completed),
            "dit_head_refiner_count": int(dit_head_refiner_count),
            "dit_head_refiner_boxes": list(dit_head_refiner_boxes),
            "skipped_dropped_slots": list(skipped_dropped_slots),
            "clamped_overlap_boxes": list(v8_seg_meta.get("clamped_box_ids", [])),
            "per_box_dilation": dict(v8_seg_meta.get("per_box_dilation", {})),
            "has_2d_in_photo_mode": bool(has_2d_in_photo_mode),
            "slot_style_map": dict(slot_style_map),
        }

        spec_patcher = getattr(spec, "sampling_patcher", None)
        spec_native_shift = getattr(spec, "flowmatch_shift", None)
        raw_flow_shift = float(deck_cfg.get("flowmatch_shift", 0.0) or 0.0)
        if spec_patcher is None:
            flow_shift_enabled = False
            exec_flow_shift = float(spec_native_shift) if spec_native_shift is not None else 0.0
        else:
            flow_shift_enabled = bool(deck_cfg["flowmatch_shift_enabled"]) if "flowmatch_shift_enabled" in deck_cfg else (raw_flow_shift > 0.0)
            exec_flow_shift = raw_flow_shift if flow_shift_enabled else 0.0

        raw_emb_guidance = float(deck_cfg.get("embedded_guidance", 0.0) or 0.0)
        emb_guidance_enabled = bool(deck_cfg["embedded_guidance_enabled"]) if "embedded_guidance_enabled" in deck_cfg else (raw_emb_guidance > 0.0)

        raw_pag_scale = float(deck_cfg.get("pag_scale", 0.0) or 0.0)
        pag_enabled = bool(deck_cfg["pag_enabled"]) if "pag_enabled" in deck_cfg else (raw_pag_scale > 0.0)
        exec_pag_scale = raw_pag_scale if pag_enabled else 0.0

        raw_rescale_cfg = float(deck_cfg.get("rescale_cfg", 0.0) or 0.0)
        rescale_cfg_enabled = bool(deck_cfg["rescale_cfg_enabled"]) if "rescale_cfg_enabled" in deck_cfg else (raw_rescale_cfg > 0.0)

        exec_nag_enabled = bool(deck_cfg.get("nag_enabled", False))
        exec_nag_scale = float(deck_cfg.get("nag_scale", 5.0))
        exec_nag_alpha = float(deck_cfg.get("nag_alpha", 0.25))
        exec_nag_tau = float(deck_cfg.get("nag_tau", 2.5))

        sampling_telemetry = {
            "seed": int(exec_seed),
            "steps": int(exec_steps),
            "cfg_scale": float(exec_cfg),
            "sampler_name": str(exec_sampler),
            "scheduler": str(exec_scheduler),
            "denoise": float(exec_denoise),
            "hires_scale": str(raw_hires),
            "width": int(final_w),
            "height": int(final_h),
            "topology_state": str(top_state),
            "target_model": str(family_key),
            "flowmatch_shift": exec_flow_shift,
            "flowmatch_shift_enabled": flow_shift_enabled,
            "embedded_guidance": float(exec_emb_guidance),
            "embedded_guidance_enabled": emb_guidance_enabled,
            "pag_scale": exec_pag_scale,
            "pag_enabled": pag_enabled,
            "rescale_cfg": raw_rescale_cfg if rescale_cfg_enabled else 0.0,
            "rescale_cfg_enabled": rescale_cfg_enabled,
            "ideogram46_scheduler_enabled": bool(ideogram46_sched_enabled),
            "nag_enabled": exec_nag_enabled,
            "nag_scale": exec_nag_scale,
            "nag_alpha": exec_nag_alpha,
            "nag_tau": exec_nag_tau,
            "negative_zeroed": bool(negative_zeroed),
            "v8_engine_active": bool(engage_v8_multipass),
            "regional_engine": str(multipass_engine_mode),
            "regional_bucket": int(bucket_info["bucket"]),
            "regional_strategy": str(bucket_strategy),
            "character_lora_count": int(character_lora_count),
            "extra_pass_count": int(executed_extra_passes),
            "dit_head_refiner_completed": bool(dit_head_refiner_completed),
            "dit_head_refiner_count": int(dit_head_refiner_count),
            "dit_head_refiner_boxes": list(dit_head_refiner_boxes),
            "active_loras": active_loras_report,
            "v8_telemetry": v8_report,
            "segmented_slot_masks": published_segmented_slot_masks,
            "slot_style_map": dict(slot_style_map),
            "has_2d_in_photo_mode": bool(has_2d_in_photo_mode),
            "status_warning": distilled_status_warning,
            "node_id": str(unique_id) if unique_id is not None else None,
        }
        update_bus_lane(lane, "sampling", sampling_telemetry, node_id=unique_id)

        _sw_final = get_sweep_diagnostics(lane=lane)
        if _sw_final is not None:
            _sw_samp = _sw_final.setdefault("sampling", {})
            _sw_samp["effective"] = {
                "steps": int(exec_steps),
                "cfg": float(exec_cfg),
                "sampler": str(exec_sampler),
                "scheduler": str(exec_scheduler),
                "denoise": float(exec_denoise),
                "hires_scale": str(raw_hires),
                "width": int(final_w),
                "height": int(final_h),
            }
            _sw_samp["regional_path"] = str(multipass_engine_mode)
            _sw_samp["bucket"] = int(bucket_info["bucket"])
            _sw_samp["bucket_label"] = str(bucket_info["bucket_label"])
            _sw_samp["strategy"] = str(bucket_strategy)
            _sw_samp["v8_routing_mode"] = str(v8_routing_mode)
            _sw_samp["has_2d_in_photo_mode"] = bool(has_2d_in_photo_mode)
            _sw_samp["proxy_pose_active"] = bool(proxy_pose_active)
            _sw_samp["distant_cast_fast_path"] = bool(distant_cast_fast_path)
            _sw_cd = _sw_final.setdefault("cast_diagnostics", {})
            _sw_cd["hmb_sorted_boxes"] = len(sorted_boxes)
            _sw_cd["hmb_lora_target_boxes"] = len(lora_target_boxes)
            _sw_cd["regional_passes_attempted"] = len(lora_target_boxes) if engage_v8_multipass else 0
            _sw_cd["regional_passes_executed"] = int(executed_extra_passes)
            _sw_cd["dit_head_refiner_count"] = int(dit_head_refiner_count)
            _sw_cd["dit_head_refiner_boxes"] = list(dit_head_refiner_boxes)
            if is_native_hires_dit and str(deck_cfg.get("hires_scale", "OFF")).upper() != "OFF" and clean_hires == "off":
                record_sweep_guardrail(lane, "hold_my_beer.hires", "native_hires_dit_guard", f"Suppressed config hires_scale on native high-res DiT '{family_key}'.", kind="guardrail")
            if lane == 99:
                record_sweep_guardrail(lane, "hold_my_beer.persistence", "lane99_skip_defaults_save", "Skipped saving module_defaults.json and model_pairings.json on isolated Lane 99.", kind="skip")

        try:
            import server
            if getattr(server, "PromptServer", None) is not None and getattr(server.PromptServer, "instance", None) is not None:
                server.PromptServer.instance.send_sync("ssg_hmb_status", {
                    "node_id": str(unique_id) if unique_id is not None else None,
                    "lane": int(lane),
                    "v8_engine_active": bool(engage_v8_multipass),
                    "engine": str(multipass_engine_mode),
                    "bucket_strategy": str(bucket_strategy),
                    "extra_pass_count": int(executed_extra_passes),
                    "v8_routing_mode": str(v8_routing_mode),
                    "enable_seam_blend": bool(enable_seam_blend and executed_blend_denoise > 0.0),
                    "blend_denoise": float(executed_blend_denoise),
                    "tiled_vae": bool(deck_cfg.get("tiled_vae", True)),
                    "character_lora_count": int(character_lora_count),
                    "status_warning": distilled_status_warning,
                })
        except Exception:
            pass

        # VAE Image Decode Pass
        output_image = decode_sampled_latent_safe(
            vae=vae,
            sampled_latent=sampled_latent,
            family_key=family_key,
            deck_cfg=deck_cfg,
            lane=lane,
        )

        mm.soft_empty_cache()
        gc.collect()

        if lane != 99:
            final_is_regional = bool(
                is_regional_run
                or engage_v8_multipass
                or use_unet_native_hooks
                or use_dit_single_pass_regional
                or use_dit_masked_single_pass
            )
            # Silently save non-model-dependent V8 defaults into module_defaults.json
            # while separating global vs. regional tuning fields so neither overwrites the other.
            mod_def_patch = {
                "yolo_model": str(seg_model_name),
                "segmentation_mode": str(seg_mode),
                "ideogram46_scheduler_enabled": bool(ideogram46_sched_enabled),
            }
            if final_is_regional:
                mod_def_patch["enable_seam_blend"] = bool(enable_seam_blend)
                mod_def_patch["blend_denoise"] = float(blend_denoise)
                mod_def_patch["regional"] = {
                    "regional_denoise": float(regional_denoise),
                    "enable_seam_blend": bool(enable_seam_blend),
                    "blend_denoise": float(blend_denoise),
                    "v8_routing_mode": str(v8_routing_mode),
                }
            else:
                mod_def_patch["global"] = {
                    "enable_seam_blend": bool(enable_seam_blend),
                    "blend_denoise": float(blend_denoise),
                }
            save_module_defaults("hold_my_beer", mod_def_patch)
            if deck_cfg.get("yolo_model_explicit"):
                _exp_yolo = str(deck_cfg.get("yolo_model") or "").strip()
                if _is_auto_weight_request(_exp_yolo):
                    clear_weight_override("hold_my_beer", "person_seg")
                elif _exp_yolo.lower() != "none":
                    save_weight_override("hold_my_beer", "person_seg", _exp_yolo)

            # Silently save learned per-model sampler settings into model_pairings.json
            # (regional runs -> regional_sampler_memory; global runs -> sampler_memory)
            active_model_name = bus_model_info.get("model_name", "")
            if active_model_name and active_model_name != "None":
                has_ingest_mask = bool(isinstance(active_latent, dict) and active_latent.get("noise_mask") is not None)
                mem_payload = {
                    "steps": int(exec_steps),
                    "cfg": float(exec_cfg),
                    "sampler_name": str(exec_sampler),
                    "scheduler": str(exec_scheduler),
                    "rescale_cfg": raw_rescale_cfg,
                    "rescale_cfg_enabled": rescale_cfg_enabled,
                    "flowmatch_shift": exec_flow_shift if spec_patcher is None else raw_flow_shift,
                    "flowmatch_shift_enabled": False if spec_patcher is None else flow_shift_enabled,
                    "embedded_guidance": raw_emb_guidance,
                    "embedded_guidance_enabled": emb_guidance_enabled,
                    "pag_scale": raw_pag_scale,
                    "pag_enabled": pag_enabled,
                    "nag_enabled": exec_nag_enabled,
                    "nag_scale": exec_nag_scale,
                    "nag_alpha": exec_nag_alpha,
                    "nag_tau": exec_nag_tau,
                    "hires_scale": "OFF" if is_native_hires_dit else str(raw_hires),
                    "hires_denoise": float(deck_cfg.get("hires_denoise", 0.35)),
                    "hires_steps": int(deck_cfg.get("hires_steps", 0)),
                }
                if final_is_regional:
                    mem_payload["regional_denoise"] = float(regional_denoise)
                if top_state == "INGEST":
                    mem_payload["denoise_masked" if has_ingest_mask else "denoise_unmasked"] = float(exec_denoise)
                save_sampler_memory(active_model_name, mem_payload, family_key=family_key, is_regional=final_is_regional)

        # V4 Clean Pin Standard: (IMAGE, LATENT)
        return (output_image, sampled_latent)

NODE_CLASS_MAPPINGS = {
    "SSGHoldMyBeer": SSGHoldMyBeer
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGHoldMyBeer": "SSG Hold My Beer"
}
