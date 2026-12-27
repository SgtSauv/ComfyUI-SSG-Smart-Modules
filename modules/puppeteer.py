# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer.py
# Status: V4 Pin Standard (model, positive, negative, image_ref) -> (model, positive, negative) ? Thin Backward-Compatible Facade over modules/puppeteer_engines/.
# ==========================================================================

import gc
import json
import torch
from typing import Dict, Any, List, Optional, Tuple

try:
    from .puppeteer_engines import (
        BUILTIN_POSES_DIR,
        ControlNetSpec,
        KNOWN_POSE_MODALITIES,
        LEGACY_BUILTIN_POSES_DIR,
        ModelFamilySpec,
        PromptServer,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        STAGING_FOLDER_NAME,
        STAGING_README_FILENAME,
        USER_POSES_DIR,
        USER_POSE_MODALITIES,
        USER_POSE_TIERS,
        USER_PUPPETEER_STACKS_DIR,
        USER_STAGING_DIR,
        USER_STAGING_MODALITIES,
        _DEPTH_MULTI_SAFE_CACHE,
        _DEPTH_TO_ZINDEX,
        _MODALITY_DEFAULT_STRENGTHS,
        _MODALITY_DISPLAY_NAMES,
        _MODALITY_SORT_ORDER,
        _MODALITY_TO_UNION_TYPE_ID,
        _POSE_IMAGE_EXTS,
        _POSE_STEM_SUFFIX_RE,
        _PUPPETEER_ROUTES_REGISTERED,
        _SLOT_TYPE_TO_MODALITIES,
        _apply_controlnet_layer,
        _apply_mask_cutout_to_image_tensor,
        _apply_stage_modalities_for_slot,
        _apply_union_control_type,
        _asset_folder_segments_excluding_tier,
        _autocrop_and_resize_pose,
        _border_connected_dark_mask,
        _build_pose_categories,
        _build_pose_modalities,
        _build_pose_tiers,
        _center_crop_fit_image_tensor,
        _collect_enabled_box_modalities,
        _compose_modality_canvas,
        _compose_pose_canvas,
        _composite_rgba_with_transform,
        _compute_border_stats,
        _convert_single_pose_file_in_place,
        _cur_dir,
        _detect_family_from_model_object,
        _detect_modality_from_folder_rel,
        _download_file_atomic,
        _extract_active_bank_payload,
        _extract_canny_edges_mask,
        _extract_canny_rgba,
        _extract_pose_stem,
        _format_display_category,
        _get_controlnet_download_dir,
        _get_user_poses_dir,
        _get_user_puppeteer_stacks_dir,
        _handle_puppeteer_asset,
        _handle_puppeteer_batch_convert_user_folders,
        _handle_puppeteer_convert_staging_folder,
        _handle_puppeteer_download_controlnet,
        _handle_puppeteer_poses,
        _handle_puppeteer_save_controlnet_memory,
        _handle_puppeteer_scan_controlnets,
        _handle_puppeteer_thumb,
        _handle_puppeteer_upload_pose,
        _has_active_image_ref_slot,
        _infer_modality_from_rel_path,
        _is_depth_asset_multi_safe,
        _is_safe_controlnet_filename,
        _is_union_controlnet,
        _key_near_black_rgba,
        _key_out_dark_background_or_extract,
        _list_installed_controlnets,
        _list_pose_assets,
        _load_asset_as_tensor,
        _lookup_recommended_controlnet_download,
        _normalize_segment,
        _pad_fit_image_tensor,
        _parse_pose_rel_path,
        _preprocess_canny_tensor,
        _resize_only_pose,
        _resolve_box_transform,
        _resolve_box_z_index,
        _resolve_controlnet_path,
        _resolve_legacy_slot_hint,
        _resolve_pose_path,
        _safe_join_under,
        _save_converted_staging_png,
        _segment_matches_term,
        _select_closest_native_bucket,
        _strip_depth_background,
        _strip_lineart_background,
        _suite_root,
        batch_convert_pose_folder,
        comfy,
        convert_pose_image_for_modality,
        convert_staging_to_user_poses,
        cv2,
        ensure_staging_folder_structure,
        ensure_user_pose_folder_structure,
        folder_paths,
        get_controlnet_spec,
        get_model_family_spec,
        get_or_render_pose_thumbnail_bytes,
        get_permanent_staging_dir,
        get_puppeteer_thumb_cache_dir,
        get_user_ssg_dir,
        is_controlnet_compatible_with_family,
        match_union_controlnets_for_family,
        mm,
        nodes,
        parse_bus_lane,
        process_and_save_uploaded_pose,
        register_puppeteer_routes,
        render_pose_thumbnail_bytes,
        resolve_puppeteer_controlnet,
        safe_delete_staging_files,
        save_puppeteer_controlnet_memory,
        scan_controlnets_for_family,
        search_pose_assets,
        update_bus_lane,
        validate_permanent_staging_dir,
        web,
    )
except ImportError:
    from puppeteer_engines import (
        BUILTIN_POSES_DIR,
        ControlNetSpec,
        KNOWN_POSE_MODALITIES,
        LEGACY_BUILTIN_POSES_DIR,
        ModelFamilySpec,
        PromptServer,
        SSG_BACKEND_BUS,
        SSG_MODEL_MATRIX,
        STAGING_FOLDER_NAME,
        STAGING_README_FILENAME,
        USER_POSES_DIR,
        USER_POSE_MODALITIES,
        USER_POSE_TIERS,
        USER_PUPPETEER_STACKS_DIR,
        USER_STAGING_DIR,
        USER_STAGING_MODALITIES,
        _DEPTH_MULTI_SAFE_CACHE,
        _DEPTH_TO_ZINDEX,
        _MODALITY_DEFAULT_STRENGTHS,
        _MODALITY_DISPLAY_NAMES,
        _MODALITY_SORT_ORDER,
        _MODALITY_TO_UNION_TYPE_ID,
        _POSE_IMAGE_EXTS,
        _POSE_STEM_SUFFIX_RE,
        _PUPPETEER_ROUTES_REGISTERED,
        _SLOT_TYPE_TO_MODALITIES,
        _apply_controlnet_layer,
        _apply_mask_cutout_to_image_tensor,
        _apply_stage_modalities_for_slot,
        _apply_union_control_type,
        _asset_folder_segments_excluding_tier,
        _autocrop_and_resize_pose,
        _border_connected_dark_mask,
        _build_pose_categories,
        _build_pose_modalities,
        _build_pose_tiers,
        _center_crop_fit_image_tensor,
        _collect_enabled_box_modalities,
        _compose_modality_canvas,
        _compose_pose_canvas,
        _composite_rgba_with_transform,
        _compute_border_stats,
        _convert_single_pose_file_in_place,
        _cur_dir,
        _detect_family_from_model_object,
        _detect_modality_from_folder_rel,
        _download_file_atomic,
        _extract_active_bank_payload,
        _extract_canny_edges_mask,
        _extract_canny_rgba,
        _extract_pose_stem,
        _format_display_category,
        _get_controlnet_download_dir,
        _get_user_poses_dir,
        _get_user_puppeteer_stacks_dir,
        _handle_puppeteer_asset,
        _handle_puppeteer_batch_convert_user_folders,
        _handle_puppeteer_convert_staging_folder,
        _handle_puppeteer_download_controlnet,
        _handle_puppeteer_poses,
        _handle_puppeteer_save_controlnet_memory,
        _handle_puppeteer_scan_controlnets,
        _handle_puppeteer_thumb,
        _handle_puppeteer_upload_pose,
        _has_active_image_ref_slot,
        _infer_modality_from_rel_path,
        _is_depth_asset_multi_safe,
        _is_safe_controlnet_filename,
        _is_union_controlnet,
        _key_near_black_rgba,
        _key_out_dark_background_or_extract,
        _list_installed_controlnets,
        _list_pose_assets,
        _load_asset_as_tensor,
        _lookup_recommended_controlnet_download,
        _normalize_segment,
        _pad_fit_image_tensor,
        _parse_pose_rel_path,
        _preprocess_canny_tensor,
        _resize_only_pose,
        _resolve_box_transform,
        _resolve_box_z_index,
        _resolve_controlnet_path,
        _resolve_legacy_slot_hint,
        _resolve_pose_path,
        _safe_join_under,
        _save_converted_staging_png,
        _segment_matches_term,
        _select_closest_native_bucket,
        _strip_depth_background,
        _strip_lineart_background,
        _suite_root,
        batch_convert_pose_folder,
        comfy,
        convert_pose_image_for_modality,
        convert_staging_to_user_poses,
        cv2,
        ensure_staging_folder_structure,
        ensure_user_pose_folder_structure,
        folder_paths,
        get_controlnet_spec,
        get_model_family_spec,
        get_or_render_pose_thumbnail_bytes,
        get_permanent_staging_dir,
        get_puppeteer_thumb_cache_dir,
        get_user_ssg_dir,
        is_controlnet_compatible_with_family,
        match_union_controlnets_for_family,
        mm,
        nodes,
        parse_bus_lane,
        process_and_save_uploaded_pose,
        register_puppeteer_routes,
        render_pose_thumbnail_bytes,
        resolve_puppeteer_controlnet,
        safe_delete_staging_files,
        save_puppeteer_controlnet_memory,
        scan_controlnets_for_family,
        search_pose_assets,
        update_bus_lane,
        validate_permanent_staging_dir,
        web,
    )

# ==============================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT (V4 PIN STANDARD)
# ==============================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_puppeteer",
    "display_name": "Puppeteer",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "model", "type": "MODEL", "optional": True},
        {"name": "positive", "type": "CONDITIONING", "optional": True},
        {"name": "negative", "type": "CONDITIONING", "optional": True},
        {"name": "image_ref", "type": "IMAGE", "optional": True},
        {"name": "mask_ref", "type": "MASK", "optional": True},
        {"name": "vae", "type": "VAE", "optional": True}
    ],
    "outputs": [
        {"name": "model", "type": "MODEL", "fallback": "model"},
        {"name": "positive", "type": "CONDITIONING", "fallback": "positive"},
        {"name": "negative", "type": "CONDITIONING", "fallback": "negative"}
    ]
}

# ==============================================================================
# 2. MAIN PUPPETEER NODE
# ==============================================================================

class SSGPuppeteer:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "bypass": ("BOOLEAN", {"default": False}),
                "master_strength": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 2.0, "step": 0.05}),
                "ending_step": ("FLOAT", {"default": 0.60, "min": 0.0, "max": 1.0, "step": 0.05}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "model": ("MODEL",),
                "positive": ("CONDITIONING",),
                "negative": ("CONDITIONING",),
                "image_ref": ("IMAGE", {"lazy": True}),
                "mask_ref": ("MASK", {"lazy": True}),
                "vae": ("VAE",),
            },
            "hidden": {"unique_id": "UNIQUE_ID"}
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    def check_lazy_status(
        self,
        target_socket="None",
        bypass=False,
        deck_config="{}",
        image_ref=None,
        mask_ref=None,
        **kwargs
    ):
        is_bypassed = str(bypass).strip().lower() in ("true", "1")
        if is_bypassed:
            return []

        cfg = {}
        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
            if not isinstance(cfg, dict):
                cfg = {}
        except Exception:
            cfg = {}

        slots, _ = _extract_active_bank_payload(cfg)
        if not _has_active_image_ref_slot(slots):
            return []

        raw_ref_mode = str(cfg.get("image_ref_mode") or cfg.get("ref_mode") or "ratio_lock").strip().lower()
        ref_mode = "character_mask" if raw_ref_mode in ("character_mask", "cutout", "mask") else "ratio_lock"

        needed = []
        if image_ref is None:
            needed.append("image_ref")
        if ref_mode == "character_mask" and mask_ref is None:
            needed.append("mask_ref")
        return needed

    RETURN_TYPES = ("MODEL", "CONDITIONING", "CONDITIONING")
    RETURN_NAMES = ("model", "positive", "negative")
    FUNCTION = "apply_controlnets"
    CATEGORY = "SSG Network Logic/Modules"

    def apply_controlnets(
        self,
        target_socket="None",
        bypass=False,
        master_strength=1.0,
        ending_step=0.60,
        deck_config="{}",
        model=None,
        positive=None,
        negative=None,
        image_ref=None,
        mask_ref=None,
        vae=None,
        unique_id=None,
        **kwargs
    ):
        cfg = {}
        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
            if not isinstance(cfg, dict):
                cfg = {}
        except Exception:
            cfg = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)
        is_bypassed = str(bypass).strip().lower() in ("true", "1")
        is_standalone = (not target_socket) or str(target_socket).strip() in ("", "None", "Unbound", "No Sockets Available")

        bus_lane_dict = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
        bus_model_family = str((bus_lane_dict.get("model") or {}).get("family_key") or "").strip().lower()
        standalone_cfg_family = str(cfg.get("standalone_family") or "").strip().lower()
        model_wire_family = _detect_family_from_model_object(model) if model is not None else ""

        if is_standalone:
            if model_wire_family:
                family_key = model_wire_family
            elif standalone_cfg_family and standalone_cfg_family not in ("auto", "unfiltered", "all", "none"):
                family_key = standalone_cfg_family
            elif bus_model_family:
                family_key = bus_model_family
            else:
                family_key = "sdxl_base"
        else:
            if bus_model_family:
                family_key = bus_model_family
            elif model_wire_family:
                family_key = model_wire_family
            elif standalone_cfg_family and standalone_cfg_family not in ("auto", "unfiltered", "all", "none"):
                family_key = standalone_cfg_family
            else:
                family_key = "sdxl_base"

        slots, cfg_boxes = _extract_active_bank_payload(cfg)
        active_slots = [
            s for s in (slots if isinstance(slots, list) else [])
            if isinstance(s, dict) and s.get("enabled", True) and not s.get("muted", False)
        ]
        has_active_img_ref_slot = _has_active_image_ref_slot(active_slots)

        raw_ref_mode = str(cfg.get("image_ref_mode") or cfg.get("ref_mode") or "ratio_lock").strip().lower()
        ref_mode = "character_mask" if raw_ref_mode in ("character_mask", "cutout", "mask") else "ratio_lock"
        bus_sampling_pre = bus_lane_dict.get("sampling", {}) or {}
        hmb_ingest_active = str(bus_sampling_pre.get("topology_state") or "").upper() == "INGEST"
        conflict_guard = "HMB_INGEST_PRIORITY" if (
            hmb_ingest_active and ref_mode == "character_mask" and has_active_img_ref_slot and image_ref is not None
        ) else ""
        requires_person_mask = bool(
            (not is_bypassed)
            and has_active_img_ref_slot
            and (image_ref is not None)
            and (ref_mode == "character_mask")
            and (not hmb_ingest_active)
        )

        def _publish_telem(active_flag, pose_count, app_count, slots_list, eff_w=None, eff_h=None):
            update_bus_lane(lane, "controlnet", {
                "node_id": str(unique_id or ""),
                "active": bool(active_flag),
                "bypass": is_bypassed,
                "standalone": is_standalone,
                "family_key": family_key,
                "vae_linked": bool(vae is not None),
                "master_strength": float(master_strength),
                "ending_step": float(ending_step),
                "pose_box_count": int(pose_count),
                "applied_count": int(app_count),
                "slots": list(slots_list),
                "image_ref_connected": bool(image_ref is not None),
                "image_ref_slot_active": bool(has_active_img_ref_slot),
                "image_ref_mode": ref_mode,
                "requires_person_mask": requires_person_mask,
                "conflict_guard": conflict_guard,
                "target_width": int(eff_w) if eff_w else None,
                "target_height": int(eff_h) if eff_h else None,
            })

        if is_bypassed or positive is None or negative is None:
            _publish_telem(False, 0, 0, [])
            return (model, positive, negative)

        if not active_slots:
            _publish_telem(False, 0, 0, [])
            return (model, positive, negative)

        bus_prompting = bus_lane_dict.get("prompting", {}) or {}
        bus_sampling = bus_lane_dict.get("sampling", {}) or {}

        target_w = int(cfg.get("width") or bus_sampling.get("width") or 1024)
        target_h = int(cfg.get("height") or bus_sampling.get("height") or 1024)
        if (
            has_active_img_ref_slot
            and image_ref is not None
            and ref_mode == "ratio_lock"
            and torch.is_tensor(image_ref)
            and image_ref.ndim >= 3
        ):
            ref_h = int(image_ref.shape[-3]) if image_ref.ndim == 4 else int(image_ref.shape[0])
            ref_w = int(image_ref.shape[-2]) if image_ref.ndim == 4 else int(image_ref.shape[1])
            spec_for_bucket = get_model_family_spec(family_key)
            target_w, target_h = _select_closest_native_bucket(spec_for_bucket, ref_w, ref_h)
            print(f"[SSG Puppeteer] Mode 1 Ratio-Lock: ref {ref_w}x{ref_h} -> native bucket {target_w}x{target_h} ({family_key})")
        elif conflict_guard:
            print("[SSG Puppeteer Conflict Guard] Hold My Beer INGEST is active; HMB owns Mugshot mask/latent pipeline.")
        shared_boxes = cfg_boxes if cfg_boxes else (
            bus_prompting.get("regional_boxes")
            or (bus_prompting.get("regional_manifest") or {}).get("boxes")
            or []
        )

        pose_box_count = sum(
            1 for b in (shared_boxes or [])
            if isinstance(b, dict) and b.get("pose_file") and _resolve_pose_path(
                str(b.get("pose_file", "")),
                source=(str(b.get("pose_source", "")).strip().lower() or None)
            )
        )
        enabled_modalities = _collect_enabled_box_modalities(shared_boxes)
        pose_canvas_tensor = _compose_pose_canvas(shared_boxes, target_w, target_h)
        modality_canvas_cache: Dict[str, Tuple[Optional[torch.Tensor], float, int]] = {}
        canny_ref_cache = None
        loaded_cnet_cache: Dict[str, Any] = {}
        out_pos, out_neg = positive, negative
        applied_count = 0
        applied_slots_summary: List[Dict[str, Any]] = []

        cn_apply_node = nodes.ControlNetApplyAdvanced() if (nodes is not None and hasattr(nodes, "ControlNetApplyAdvanced")) else None
        discrete_stage_slot_types = {
            str(s.get("type", "pose")).strip().lower()
            for s in active_slots
            if str(s.get("source", "")).strip().lower() == "stage_canvas"
            and not _is_union_controlnet(None, str(s.get("controlnet_name", "")))
        }

        def _get_mod_canvas(mk: str):
            k = str(mk or "").strip().lower()
            if k not in modality_canvas_cache:
                modality_canvas_cache[k] = _compose_modality_canvas(shared_boxes, k, target_w, target_h)
            return modality_canvas_cache[k]

        try:
            for slot in active_slots:
                cn_name = str(slot.get("controlnet_name", "")).strip()
                cn_path = _resolve_controlnet_path(cn_name)
                if not cn_path:
                    continue

                slot_type = str(slot.get("type", "pose")).strip().lower()
                if slot_type not in ("pose", "canny", "depth", "lineart", "softedge", "tile"):
                    slot_type = "pose"

                raw_source = str(slot.get("source", "")).strip().lower()
                slot_source = raw_source if raw_source in ("stage_canvas", "image_ref", "asset") else (
                    "stage_canvas" if slot_type == "pose" else "image_ref"
                )
                auto_preprocess = bool(slot.get("auto_preprocess", True))
                slot_strength = float(slot.get("strength", 1.0))
                start_pct = max(0.0, min(1.0, float(slot.get("start_step", 0.0))))
                raw_end = slot.get("end_step", ending_step)
                slot_end = max(0.0, min(1.0, float(ending_step if raw_end is None else raw_end)))
                use_global_end = bool(slot.get("use_global_end_step", False))
                end_pct = max(start_pct, max(0.0, min(1.0, min(slot_end, float(ending_step)) if use_global_end else slot_end)))

                try:
                    if cn_path not in loaded_cnet_cache:
                        loaded_cnet_cache[cn_path] = comfy.controlnet.load_controlnet(cn_path)
                    base_cnet = loaded_cnet_cache[cn_path]
                    if base_cnet is None:
                        continue

                    if slot_source == "stage_canvas" and enabled_modalities:
                        out_pos, out_neg, mod_summs, handled = _apply_stage_modalities_for_slot(
                            cn_apply_node, out_pos, out_neg, base_cnet, cn_name, slot_type,
                            enabled_modalities, discrete_stage_slot_types, _get_mod_canvas,
                            slot_strength, float(master_strength), start_pct, end_pct, vae=vae
                        )
                        if mod_summs:
                            applied_count += len(mod_summs)
                            applied_slots_summary.extend(mod_summs)
                        if handled:
                            continue

                    hint_image, modality_hint, canny_ref_cache = _resolve_legacy_slot_hint(
                        slot, slot_type, slot_source, auto_preprocess, shared_boxes,
                        pose_canvas_tensor, image_ref, canny_ref_cache, target_w, target_h,
                        ref_mode=ref_mode, mask_ref=mask_ref
                    )
                    if hint_image is None:
                        continue
                    strength = max(0.0, min(2.0, slot_strength * float(master_strength)))
                    out_pos, out_neg, summ = _apply_controlnet_layer(
                        cn_apply_node, out_pos, out_neg, base_cnet, cn_name, hint_image,
                        modality_hint, strength, slot_strength, start_pct, end_pct, slot_source, vae=vae
                    )
                    if summ:
                        applied_count += 1
                        applied_slots_summary.append(summ)
                except Exception as e:
                    print(f"[SSG Puppeteer Warning] Failed applying ControlNet '{cn_name}': {e}")
        finally:
            loaded_cnet_cache.clear()

        _publish_telem(applied_count > 0, pose_box_count, applied_count, applied_slots_summary, eff_w=target_w, eff_h=target_h)
        if mm is not None:
            mm.soft_empty_cache()
        gc.collect()
        return (model, out_pos, out_neg)


NODE_CLASS_MAPPINGS = {
    "SSGPuppeteer": SSGPuppeteer
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGPuppeteer": "SSG Puppeteer"
}


try:
    register_puppeteer_routes()
except Exception as _route_err:
    print(f"[SSG Puppeteer Warning] Could not register HTTP routes: {_route_err}")
