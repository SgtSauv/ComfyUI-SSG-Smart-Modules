# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/detailer_runner.py
# Status: Multi-Pass Extremity & Micro-Feature Detailer Engine (Eyes, Hands, Feet, Hair, Clothing, Anatomy) for SSG Catfishin'.
# ==========================================================================

import os
import cv2
import numpy as np
import torch
import torch.nn.functional as F

import comfy.model_management as mm
import comfy.sd
import comfy.utils
import nodes

from ssg_prompt_core import (
    encode_text_safe,
    sanitize_prompt_tokens,
)

try:
    from ..hmb_engines.ideogram_scheduler import run_hmb_ksampler
except ImportError:
    from hmb_engines.ideogram_scheduler import run_hmb_ksampler

try:
    from ..spit_shine import (
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )
except ImportError:
    from spit_shine import (
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )

def run_detailer_pass(
    node,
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
    DETAILER_DEFAULTS = {
        "eyes": {
            "model": "AUTO",
            "denoise": 0.42,
            "crop_factor": 1.9,
            "feather": 5,
            "min_drop_size": 12,
            "prompt": node._get_default_eyes_prompt(is_tag_dialect=is_tag_dialect),
            "seed_offset": 50
        },
        "hands": {
            "model": "AUTO",
            "denoise": 0.35,
            "crop_factor": 2.5,
            "feather": 20,
            "min_drop_size": 24,
            "prompt": "detailed hands, natural fingers, anatomically correct",
            "seed_offset": 100
        },
        "feet": {
            "model": "AUTO",
            "denoise": 0.32,
            "crop_factor": 2.5,
            "feather": 20,
            "min_drop_size": 24,
            "prompt": "detailed feet, natural toes, anatomically correct",
            "seed_offset": 200
        },
        "hair": {
            "model": "AUTO",
            "denoise": 0.28,
            "crop_factor": 1.8,
            "feather": 16,
            "min_drop_size": 32,
            "prompt": "detailed hair strands, crisp hair texture, natural flow and highlights",
            "seed_offset": 300
        },
        "clothing": {
            "model": "AUTO",
            "denoise": 0.28,
            "crop_factor": 1.5,
            "feather": 16,
            "min_drop_size": 32,
            "prompt": "detailed clothing fabric texture, crisp stitching, natural folds and tailoring",
            "seed_offset": 400
        },
        "anatomy": {
            "model": "AUTO",
            "denoise": 0.30,
            "crop_factor": 2.0,
            "feather": 16,
            "min_drop_size": 24,
            "prompt": "detailed natural anatomy, smooth skin texture, soft natural shading",
            "seed_offset": 500
        }
    }

    meta = DETAILER_DEFAULTS.get(pass_type, DETAILER_DEFAULTS["hands"])
    if not cfg_dict or not bool(cfg_dict.get("enabled", False)):
        return canvas, 0

    requested_model = str(cfg_dict.get("model") or meta["model"])
    arch_key = (dit_ctx.get("family_key") if isinstance(dit_ctx, dict) else "") or ""
    model_name = (dit_ctx.get("model_name") if isinstance(dit_ctx, dict) else "") or ""
    auto_route = bool(cfg_dict.get("auto_arch_route", False)) or (requested_model.strip().upper() == "AUTO")
    detector_name, route_mode = node.resolve_detector_model(
        pass_type,
        requested_model,
        arch_key=arch_key,
        model_name=model_name,
        auto_arch_route=auto_route,
    )
    if route_mode in ("AUTO_ANIME", "AUTO_REALISM", "FALLBACK") and detector_name:
        print(f"[SSG Catfishin'] Detailer '{pass_type}' routed ({route_mode}): {requested_model} -> {detector_name}")
    detector = node._load_selected_yolo(detector_name) if detector_name else None
    if detector is None:
        return canvas, 0

    default_denoise = meta["denoise"]
    if pass_type == "eyes" and "denoise" not in cfg_dict:
        active_fam = str((dit_ctx or {}).get("family_key") or "").strip().lower()
        if active_fam == "z_image_base":
            default_denoise = 0.18
    denoise_val = max(0.05, min(1.0, float(cfg_dict.get("denoise", default_denoise))))
    crop_factor = max(1.0, min(6.0, float(cfg_dict.get("crop_factor", meta["crop_factor"]))))
    feather_px = max(0, min(64, int(cfg_dict.get("feather", meta["feather"]))))
    min_drop_size = max(4, int(cfg_dict.get("min_drop_size", meta["min_drop_size"])))
    base_prompt_text = str(cfg_dict.get("prompt") or meta["prompt"])
    seed_offset = int(meta["seed_offset"])

    h, w = canvas.shape[1], canvas.shape[2]
    img_np = canvas[0].cpu().numpy()
    img_bgr = (img_np * 255).astype(np.uint8)[:, :, ::-1]
    detect_conf = 0.35 if pass_type == "eyes" else 0.30

    detections = []
    results = None
    raw_boxes = None
    raw_masks = None
    try:
        results = detector.predict(img_bgr, conf=detect_conf, verbose=False)
        if results and len(results[0].boxes) > 0:
            raw_boxes = results[0].boxes.xyxy.cpu().numpy()
            raw_masks = results[0].masks.data.cpu().numpy() if results[0].masks is not None else None
            for i, box in enumerate(raw_boxes):
                bx1, by1, bx2, by2 = map(int, box[:4])
                bw, bh = bx2 - bx1, by2 - by1
                if max(bw, bh) >= min_drop_size and bx2 > bx1 and by2 > by1:
                    if pass_type == "eyes" and detected_faces:
                        if not node._is_eye_box_valid_in_faces((bx1, by1, bx2, by2), detected_faces):
                            continue
                    seg_m = raw_masks[i].copy() if (raw_masks is not None and i < len(raw_masks)) else None
                    detections.append({
                        "bbox": (bx1, by1, bx2, by2),
                        "cx": (bx1 + bx2) / 2.0,
                        "area": bw * bh,
                        "seg_mask": seg_m
                    })
    except Exception as e:
        print(f"[SSG Catfishin' Warning] {pass_type} detection skipped: {e}")
        return canvas, 0
    finally:
        del results, raw_boxes, raw_masks, img_np, img_bgr

    if not detections:
        mm.soft_empty_cache()
        return canvas, 0

    # Prioritize prominent foreground characters by largest area first, then cap via max_faces
    detections.sort(key=lambda d: d["area"], reverse=True)
    safe_max_faces = max(1, int(max_faces or 4))
    cap_limit = (safe_max_faces * 2) if pass_type in ("eyes", "hands", "feet") else safe_max_faces
    detections = detections[:cap_limit]

    # Re-sort kept eyes detections left-to-right so directional heterochromia stays mapped accurately
    if pass_type == "eyes":
        detections.sort(key=lambda d: d["cx"])

    repaired_count = 0
    for idx, det in enumerate(detections):
        bx1, by1, bx2, by2 = det["bbox"]
        bw, bh = bx2 - bx1, by2 - by1
        cx, cy = (bx1 + bx2) // 2, (by1 + by2) // 2
        desired_box = int(max(bw, bh) * crop_factor)
        box_size = min(desired_box, min(w, h))

        crop_x1 = max(0, min(cx - box_size // 2, w - box_size))
        crop_y1 = max(0, min(cy - box_size // 2, h - box_size))
        crop_x2 = crop_x1 + box_size
        crop_y2 = crop_y1 + box_size
        crop_w = crop_x2 - crop_x1
        crop_h = crop_y2 - crop_y1
        if crop_w < 32 or crop_h < 32:
            continue

        patch = canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :]

        eff_feather_px = (
            max(feather_px, int(round(feather_px * (float(guide_size) / 512.0))))
            if feather_px > 0 else 0
        )
        if eff_feather_px > 0:
            eff_feather_px = min(eff_feather_px, max(2, min(crop_w, crop_h) // 4))

        if det["seg_mask"] is not None:
            full_m = det["seg_mask"]
            if full_m.shape[0] != h or full_m.shape[1] != w:
                full_m = cv2.resize(full_m.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
            crop_m = (full_m[crop_y1:crop_y2, crop_x1:crop_x2] > 0.5).astype(np.uint8) * 255
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
            crop_m = cv2.dilate(crop_m, kernel)
            if eff_feather_px > 0:
                ksize = eff_feather_px * 2 + 1
                crop_m = cv2.GaussianBlur(crop_m.astype(np.float32), (ksize, ksize), 0)
            else:
                crop_m = crop_m.astype(np.float32)
            border_pad = max(2, eff_feather_px // 2)
            crop_m[:border_pad, :] = 0.0
            crop_m[-border_pad:, :] = 0.0
            crop_m[:, :border_pad] = 0.0
            crop_m[:, -border_pad:] = 0.0
            mask_2d = torch.from_numpy(crop_m / 255.0).clamp(0.0, 1.0)
        else:
            mask_2d = node._create_face_mask(
                crop_w, crop_h, bx1 - crop_x1, by1 - crop_y1, bw, bh, 8, eff_feather_px
            )

        norm_cx = cx / float(max(1, w))
        norm_cy = cy / float(max(1, h))
        norm_bbox = (bx1 / float(max(1, w)), by1 / float(max(1, h)), bx2 / float(max(1, w)), by2 / float(max(1, h)))
        domain_tokens, crop_box_loras, matched_crop_slot_id = node._resolve_crop_domain_context(
            pass_type,
            norm_cx,
            norm_cy,
            norm_bbox,
            regional_boxes,
            effective_telemetry,
            lane_lora_info,
            is_tag_dialect=is_tag_dialect,
            segmented_slot_masks=segmented_slot_masks,
            raw_bbox_px=(bx1, by1, bx2, by2),
            img_w=w,
            img_h=h,
        )

        prompt_parts = []
        if is_tag_dialect:
            prompt_parts.append("masterpiece, best quality")
        if custom_prompts_by_idx and idx in custom_prompts_by_idx and custom_prompts_by_idx[idx]:
            prompt_parts.append(custom_prompts_by_idx[idx])
        if domain_tokens:
            prompt_parts.append(domain_tokens)
        if base_prompt_text:
            prompt_parts.append(base_prompt_text)

        detailer_trigger_tokens = node._collect_detailer_triggers(detailer_loras)
        if detailer_trigger_tokens:
            prompt_parts.extend(detailer_trigger_tokens)
        prompt_text = sanitize_prompt_tokens(prompt_parts)
        if matched_crop_slot_id is not None and regional_boxes:
            prompt_text, _ = _spit_strip_foreign_slot_triggers(
                prompt_text,
                matched_slot_id=matched_crop_slot_id,
                regional_boxes=regional_boxes,
                unified_slots=effective_telemetry.get("unified_slots") if isinstance(effective_telemetry, dict) else None,
                regional_lora_map=effective_telemetry.get("regional_lora_map") if isinstance(effective_telemetry, dict) else None,
            )

        patch_perm = patch.permute(0, 3, 1, 2)
        resized_patch = F.interpolate(patch_perm, size=(guide_size, guide_size), mode="bilinear", align_corners=False)
        resized_patch_img = resized_patch.permute(0, 2, 3, 1)

        working_model = model.clone()
        working_clip = clip.clone()
        if crop_box_loras:
            for l_entry in crop_box_loras:
                if not isinstance(l_entry, dict):
                    continue
                lora_file = l_entry.get("lora_name") or l_entry.get("file")
                model_str = float(l_entry.get("strength_model", l_entry.get("model_weight", 1.0)))
                clip_str = float(l_entry.get("strength_clip", l_entry.get("clip_weight", 1.0)))
                resolved_path = node._resolve_lora_path(lora_file)
                if resolved_path and os.path.exists(resolved_path):
                    lora_weights = None
                    try:
                        lora_weights = comfy.utils.load_torch_file(resolved_path, safe_load=True)
                        working_model, working_clip = comfy.sd.load_lora_for_models(
                            working_model, working_clip, lora_weights, model_str, clip_str
                        )
                    except Exception as e:
                        print(f"[SSG Catfishin' Error] {pass_type} regional LoRA patch failure: {e}")
                    finally:
                        del lora_weights
        working_model, working_clip = node._apply_detailer_lora_stack(
            working_model, working_clip, detailer_loras
        )
        pos_cond = encode_text_safe(working_clip, prompt_text)
        neg_cond = encode_text_safe(working_clip, neg_str)

        if isinstance(dit_ctx, dict) and (dit_ctx.get("spec") is not None or dit_ctx.get("v_prediction")):
            working_model = node._apply_model_sampling_patchers(
                working_model,
                dit_ctx.get("spec"),
                flow_shift=float(dit_ctx.get("flow_shift", 0.0)),
                width=guide_size,
                height=guide_size,
                v_prediction=bool(dit_ctx.get("v_prediction", False)),
                ztsnr=bool(dit_ctx.get("ztsnr", True)),
            )
            if dit_ctx.get("spec") is not None:
                pos_cond, neg_cond = node._prepare_dit_conditioning(
                    pos_cond,
                    neg_cond,
                    dit_ctx["spec"],
                    emb_guidance=float(dit_ctx.get("emb_guidance", 0.0)),
                    nag_enabled=bool(dit_ctx.get("nag_enabled", False)),
                )

        latent_in = vae.encode(resized_patch_img[:, :, :, :3])
        lat_h, lat_w = latent_in.shape[-2], latent_in.shape[-1]
        resized_mask = F.interpolate(
            mask_2d.unsqueeze(0).unsqueeze(0),
            size=(lat_h, lat_w),
            mode="bilinear",
            align_corners=False
        )
        latent_mask = resized_mask.squeeze(0)
        if latent_in.ndim == 5 and latent_mask.ndim == 3:
            latent_mask = latent_mask.unsqueeze(1)
        latent_dict = {"samples": latent_in, "noise_mask": latent_mask.to(latent_in.device)}
        pass_seed = (int(base_seed) + seed_offset + idx) & 0xffffffffffffffff

        _spec_comp = getattr((dit_ctx or {}).get("spec"), "spatial_compression", 16)
        sampled_latent = run_hmb_ksampler(
            model=working_model,
            seed=pass_seed,
            steps=steps_int,
            cfg=cfg_scalar,
            sampler_name=sampler_name,
            scheduler=scheduler,
            positive=pos_cond,
            negative=neg_cond,
            latent=latent_dict,
            denoise=denoise_val,
            width=guide_size,
            height=guide_size,
            compression=int(_spec_comp or 16),
        )[0]

        decoded_patch = vae.decode(sampled_latent["samples"])
        decoded_patch = node._normalize_bhwc_rgb(decoded_patch)

        restored_patch = F.interpolate(
            decoded_patch.permute(0, 3, 1, 2), size=(crop_h, crop_w), mode="bilinear", align_corners=False
        ).permute(0, 2, 3, 1).to(device=canvas.device, dtype=canvas.dtype)

        final_mask = mask_2d.unsqueeze(0).unsqueeze(-1).to(device=canvas.device, dtype=canvas.dtype)
        orig_ctx = canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :]
        canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :] = orig_ctx * (1.0 - final_mask) + restored_patch * final_mask

        repaired_count += 1
        det["seg_mask"] = None
        del working_model, working_clip, pos_cond, neg_cond, latent_in, resized_mask, latent_mask, latent_dict
        del sampled_latent, decoded_patch, restored_patch, patch, patch_perm, resized_patch, resized_patch_img
        del mask_2d, final_mask, orig_ctx

    detections.clear()
    mm.soft_empty_cache()
    return canvas, repaired_count
