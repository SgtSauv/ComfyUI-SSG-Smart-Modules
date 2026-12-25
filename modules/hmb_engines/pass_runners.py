# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/pass_runners.py
# Status: Bulldog UNet Crop Pass, V8 DiT/5D Multi-Pass, Seam Polish, DiT Head+Hair Refiner, Hi-Res Latent Refiner, Crop/Mask Geometry & Safe Tiled VAE Decode/Retry Helpers for Hold My Beer.
# ==========================================================================

import gc
import math
import re

import comfy.model_management as mm
import comfy.utils
import nodes
import numpy as np
import torch
import torch.nn.functional as F

from ssg_dit_head_refiner import (
    refine_dit_multi_cast_heads,
    should_run_dit_head_refiner,
)
from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    derive_footprint_from_anchor_xy,
    encode_text_safe,
    migrate_box_to_anchor_xy,
)
from ssg_regional_engine import (
    SLOT_STYLE_2D_ANIME,
    apply_embedded_guidance,
    attach_reference_latents,
    create_full_body_footprint_mask,
    normalize_slot_style,
    resolve_box_depth_rank,
    resolve_full_body_footprint,
    safe_cleanup_patched_model,
    should_skip_dropped_multicast_slot,
    trim_mask_upper_bounds,
)
from ssg_sweep_telemetry import (
    record_sweep_cast_drop,
    record_sweep_fallback,
    record_sweep_guardrail,
    record_sweep_pass,
)

from .ideogram_scheduler import (
    IDEOGRAM_46_SCHEDULER_NAME,
    run_hmb_ksampler,
)
from .model_patchers import (
    apply_advanced_model_patchers,
    effective_sampler_cfg,
    encode_regional_pass_conditioning,
)
from .segmentation import (
    _resolve_default_yolo_seg_name,
    segment_character_silhouettes,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"


def build_perimeter_feather_mask(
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
    """
    Builds a full-padded-crop outer-perimeter raised-cosine feather mask [1, 1, crop_lh, crop_lw].
    Keeps the entire padded interior at 1.0 (never slicing off top/bottom head margins),
    feathers only along crop borders that sit inside the canvas, and preserves 1.0 right up
    to any edge touching the outer canvas boundary.
    """
    mask_x = torch.ones((crop_lw,), dtype=torch.float32, device=device)
    mask_y = torch.ones((crop_lh,), dtype=torch.float32, device=device)

    fx = max(3, min(14, int(round(crop_lw * 0.25))))
    fy = max(3, min(14, int(round(crop_lh * 0.25))))

    def _cosine_ramp(length: int):
        if length <= 1:
            return torch.ones((max(1, length),), dtype=torch.float32, device=device)
        t = torch.linspace(0.0, 1.0, steps=length, dtype=torch.float32, device=device)
        return 0.5 - 0.5 * torch.cos(math.pi * t)

    if lx1 > 0 and crop_lw > 2:
        r = min(fx, crop_lw // 2)
        mask_x[:r] = torch.minimum(mask_x[:r], _cosine_ramp(r))
    if lx2 < canvas_lw and crop_lw > 2:
        r = min(fx, crop_lw // 2)
        mask_x[crop_lw - r:] = torch.minimum(mask_x[crop_lw - r:], torch.flip(_cosine_ramp(r), dims=[0]))

    if ly1 > 0 and crop_lh > 2:
        r = min(fy, crop_lh // 2)
        mask_y[:r] = torch.minimum(mask_y[:r], _cosine_ramp(r))
    if ly2 < canvas_lh and crop_lh > 2:
        r = min(fy, crop_lh // 2)
        mask_y[crop_lh - r:] = torch.minimum(mask_y[crop_lh - r:], torch.flip(_cosine_ramp(r), dims=[0]))

    mask_2d = (mask_y.unsqueeze(1) * mask_x.unsqueeze(0)).clamp(0.0, 1.0)
    return mask_2d.unsqueeze(0).unsqueeze(0).to(dtype=dtype)


def build_elliptical_feather_mask(
    crop_lh: int,
    crop_lw: int,
    device,
    dtype=torch.float32,
    rx: float = 0.88,
    ry: float = 0.92,
    inner_radius: float = 0.45,
):
    """
    Builds a soft center-weighted elliptical radial falloff mask [1, 1, crop_lh, crop_lw]
    that reaches 0.0 smoothly before all 4 rectangle borders/corners to prevent box seams
    when YOLO detects 0 person silhouettes after crop materialization.
    """
    ys = torch.linspace(-1.0, 1.0, steps=max(1, crop_lh), dtype=torch.float32, device=device)
    xs = torch.linspace(-1.0, 1.0, steps=max(1, crop_lw), dtype=torch.float32, device=device)
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    rad = torch.sqrt((xx / max(0.1, float(rx))) ** 2 + (yy / max(0.1, float(ry))) ** 2)
    t = ((rad - inner_radius) / max(1e-4, 1.0 - inner_radius)).clamp(0.0, 1.0)
    mask_2d = (0.5 + 0.5 * torch.cos(math.pi * t)).clamp(0.0, 1.0)
    return mask_2d.unsqueeze(0).unsqueeze(0).to(dtype=dtype)


def resolve_same_plane_neighbor_context(box_data: dict, all_boxes=None) -> dict:
    box_id = int(box_data.get("id", 0))
    coords = box_data.get("coords") or [0.0, 0.0, 1.0, 1.0]
    bx1, by1, bx2, by2 = [float(v) for v in coords[:4]]
    my_h = max(0.01, by2 - by1)
    my_cx = (bx1 + bx2) / 2.0
    plane = str(box_data.get("plane") or box_data.get("depth") or "FG").upper().strip()
    stature = str(box_data.get("stature") or "standard").lower().strip()
    try:
        stature_scale = float(box_data.get("stature_scale", 1.0))
    except Exception:
        stature_scale = 1.0

    pre_neighbors = box_data.get("same_plane_neighbors")
    pre_framing = box_data.get("neighbor_framing")
    if isinstance(pre_neighbors, list) and isinstance(pre_framing, dict):
        return {
            "plane": plane,
            "stature": stature,
            "stature_scale": stature_scale,
            "neighbors": pre_neighbors,
            "same_plane_count": int(pre_framing.get("same_plane_count", len(pre_neighbors))),
            "mean_neighbor_height": float(pre_framing.get("mean_neighbor_height", my_h)),
            "mean_neighbor_y1": float(pre_framing.get("mean_neighbor_y1", by1)),
            "mean_neighbor_y2": float(pre_framing.get("mean_neighbor_y2", by2)),
            "relative_height_ratio": float(pre_framing.get("relative_height_ratio", 1.0)),
            "left_neighbor_x2": pre_framing.get("left_neighbor_x2"),
            "right_neighbor_x1": pre_framing.get("right_neighbor_x1"),
        }

    neighbors = []
    left_x2 = None
    right_x1 = None
    for other in (all_boxes or []):
        if not isinstance(other, dict):
            continue
        oid = int(other.get("id", 0))
        if oid == box_id or oid not in range(1, 7):
            continue
        oplane = str(other.get("plane") or other.get("depth") or "FG").upper().strip()
        if oplane != plane:
            continue
        oc = other.get("coords") or [0.0, 0.0, 1.0, 1.0]
        ox1, oy1, ox2, oy2 = [float(v) for v in oc[:4]]
        oh = max(0.01, oy2 - oy1)
        if (ox1 + ox2) / 2.0 < my_cx:
            if left_x2 is None or ox2 > left_x2:
                left_x2 = ox2
        else:
            if right_x1 is None or ox1 < right_x1:
                right_x1 = ox1
        neighbors.append({
            "id": oid, "x1": ox1, "y1": oy1, "x2": ox2, "y2": oy2,
            "plane": oplane,
            "stature": str(other.get("stature") or "standard"),
            "stature_scale": float(other.get("stature_scale", 1.0) or 1.0),
            "relative_height_ratio": round(my_h / oh, 3),
        })

    if neighbors:
        mean_h = sum(max(0.01, n["y2"] - n["y1"]) for n in neighbors) / len(neighbors)
        mean_y1 = sum(n["y1"] for n in neighbors) / len(neighbors)
        mean_y2 = sum(n["y2"] for n in neighbors) / len(neighbors)
        rel_ratio = my_h / max(0.01, mean_h)
    else:
        mean_h, mean_y1, mean_y2, rel_ratio = my_h, by1, by2, 1.0

    return {
        "plane": plane, "stature": stature, "stature_scale": stature_scale,
        "neighbors": neighbors, "same_plane_count": len(neighbors),
        "mean_neighbor_height": round(mean_h, 4),
        "mean_neighbor_y1": round(mean_y1, 4),
        "mean_neighbor_y2": round(mean_y2, 4),
        "relative_height_ratio": round(rel_ratio, 3),
        "left_neighbor_x2": left_x2, "right_neighbor_x1": right_x1,
    }


def build_neighbor_fallback_framing_cue(box_data: dict, neighbor_ctx: dict, existing_text: str = "") -> str:
    """
    Builds concise head-to-body framing and scale alignment cues for isolated empty-box
    Bulldog fallback passes so regenerated characters match neighboring same-plane scale.
    """
    if not neighbor_ctx or int(neighbor_ctx.get("same_plane_count", 0)) <= 0:
        return ""
    coords = box_data.get("coords") or [0.0, 0.0, 1.0, 1.0]
    box_h = max(0.01, float(coords[3]) - float(coords[1]))
    rel_ratio = float(neighbor_ctx.get("relative_height_ratio", 1.0))
    stature = str(neighbor_ctx.get("stature") or "standard").lower()
    plane = str(neighbor_ctx.get("plane") or "FG").upper()
    low_existing = str(existing_text or "").lower()

    cues = []
    if box_h >= 0.70 and "full body" not in low_existing:
        cues.append("full body framing")
    elif 0.50 <= box_h < 0.70 and "cowboy shot" not in low_existing and "three-quarter" not in low_existing:
        cues.append("three-quarter body framing")

    if rel_ratio < 0.93 or stature == "petite":
        cues.append("slightly shorter petite proportion matching adjacent character scale")
    elif rel_ratio > 1.07 or stature == "tall":
        cues.append("slightly taller proportion matching adjacent character scale")
    else:
        cues.append("consistent head-to-body scale matching adjacent character")

    depth_phrase = "in the foreground" if plane == "FG" else ("in the midground" if plane == "MG" else "in the background")
    if not re.search(r"\bin the (?:foreground|midground|background)\b", low_existing):
        cues.append(depth_phrase)

    return ", ".join(cues)

def compute_bulldog_crop_geometry(
    box_data,
    cur_latent_w: int,
    cur_latent_h: int,
    compression: int,
    native_px_budget: int,
    has_pass0_silhouette: bool = False,
    box_mask_latent=None,
    neighbor_ctx=None,
):
    """
    Computes a ~15% padded latent slice around a regional box (unioned with the YOLO
    silhouette when present, or constrained by same-plane neighbor geometry during
    empty-box Bulldog fallback passes) plus an aspect-matched working resolution.
    """
    coords = box_data.get("coords")
    if not (isinstance(coords, (list, tuple)) and len(coords) >= 4):
        anchor_xy = migrate_box_to_anchor_xy(box_data)
        plane = str(box_data.get("plane") or box_data.get("depth") or "FG").upper().strip()
        scale = float(box_data.get("stature_scale", 1.0) or 1.0)
        coords = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=scale)
    bx1 = max(0.0, min(0.95, float(coords[0])))
    by1 = max(0.0, min(0.95, float(coords[1])))
    bx2 = max(bx1 + 0.05, min(1.0, float(coords[2])))
    by2 = max(by1 + 0.05, min(1.0, float(coords[3])))

    pad_x = (bx2 - bx1) * 0.15
    pad_y = (by2 - by1) * 0.15
    cx1 = max(0.0, bx1 - pad_x)
    cy1 = max(0.0, by1 - pad_y)
    cx2 = min(1.0, bx2 + pad_x)
    cy2 = min(1.0, by2 + pad_y)

    # Neighbor-Aware Bulldog Fallback Constraints (empty-box isolated crop passes)
    if not has_pass0_silhouette and isinstance(neighbor_ctx, dict) and int(neighbor_ctx.get("same_plane_count", 0)) > 0:
        left_nx2 = neighbor_ctx.get("left_neighbor_x2")
        right_nx1 = neighbor_ctx.get("right_neighbor_x1")
        if left_nx2 is not None:
            cx1 = max(cx1, min(bx1, float(left_nx2) + 0.01))
        if right_nx1 is not None:
            cx2 = min(cx2, max(bx2, float(right_nx1) - 0.01))

        mean_ny1 = float(neighbor_ctx.get("mean_neighbor_y1", by1))
        mean_ny2 = float(neighbor_ctx.get("mean_neighbor_y2", by2))
        mean_nh = max(0.05, float(neighbor_ctx.get("mean_neighbor_height", by2 - by1)))
        rel_ratio = max(0.80, min(1.22, float(neighbor_ctx.get("relative_height_ratio", 1.0))))
        aligned_pad_y = min(pad_y, mean_nh * 0.09)
        cy1 = max(0.0, min(by1 - aligned_pad_y, max(0.0, mean_ny1 - aligned_pad_y)))
        cy2 = min(1.0, max(by2 + aligned_pad_y, min(1.0, mean_ny2 + aligned_pad_y)))
        target_span_y = max(by2 - by1 + aligned_pad_y * 1.5, mean_nh * rel_ratio + aligned_pad_y * 1.5)
        if (cy2 - cy1) > target_span_y * 1.20:
            mid_y = (by1 + by2) / 2.0
            half_span = (target_span_y * 1.15) / 2.0
            cy1 = max(0.0, min(by1 - aligned_pad_y * 0.5, mid_y - half_span))
            cy2 = min(1.0, max(by2 + aligned_pad_y * 0.5, mid_y + half_span))

    if not has_pass0_silhouette:
        # Ground empty-lane Bulldog fallback crops to full standing/seated floor contact
        # and enforce a minimum horizontal width (>= 0.34 canvas width) so materialized
        # characters never crop into narrow floating heads or mid-air busts.
        min_fallback_w = 0.34
        if (cx2 - cx1) < min_fallback_w:
            center_x = max(0.0, min(1.0, (bx1 + bx2) / 2.0))
            half_w = min_fallback_w / 2.0
            cx1 = center_x - half_w
            cx2 = center_x + half_w
            if cx1 < 0.0:
                cx2 = min(1.0, cx2 - cx1)
                cx1 = 0.0
            elif cx2 > 1.0:
                cx1 = max(0.0, cx1 - (cx2 - 1.0))
                cx2 = 1.0
        cy1 = min(cy1, 0.08)
        cy2 = max(cy2, 0.94)

    lx1 = max(0, min(cur_latent_w - 8, int(round(cx1 * cur_latent_w))))
    ly1 = max(0, min(cur_latent_h - 8, int(round(cy1 * cur_latent_h))))
    lx2 = max(lx1 + 8, min(cur_latent_w, int(round(cx2 * cur_latent_w))))
    ly2 = max(ly1 + 8, min(cur_latent_h, int(round(cy2 * cur_latent_h))))

    if box_mask_latent is not None:
        nz = torch.nonzero(box_mask_latent[0, 0] > 0.05, as_tuple=False)
        if nz.numel() > 0:
            sy1 = max(0, int(nz[:, 0].min().item()) - 3)
            sy2 = min(cur_latent_h, int(nz[:, 0].max().item()) + 4)
            sx1 = max(0, int(nz[:, 1].min().item()) - 3)
            sx2 = min(cur_latent_w, int(nz[:, 1].max().item()) + 4)
            if has_pass0_silhouette:
                # Pure dilated silhouette bounding crop — zero rectangular lane clipping
                lx1, ly1, lx2, ly2 = sx1, sy1, max(sx1 + 8, sx2), max(sy1 + 8, sy2)
            else:
                lx1 = min(lx1, sx1)
                ly1 = min(ly1, sy1)
                lx2 = max(lx2, sx2)
                ly2 = max(ly2, sy2)

    if not has_pass0_silhouette:
        min_lw = min(cur_latent_w, max(8, int(math.ceil(0.34 * cur_latent_w))))
        if (lx2 - lx1) < min_lw:
            mid_lx = (lx1 + lx2) // 2
            lx1 = max(0, mid_lx - (min_lw // 2))
            lx2 = lx1 + min_lw
            if lx2 > cur_latent_w:
                lx2 = cur_latent_w
                lx1 = max(0, cur_latent_w - min_lw)
        target_ly1 = max(0, int(round(0.08 * cur_latent_h)))
        target_ly2 = min(cur_latent_h, max(target_ly1 + 8, int(round(0.94 * cur_latent_h))))
        ly1 = min(ly1, target_ly1)
        ly2 = max(ly2, target_ly2)

    crop_lw = max(8, lx2 - lx1)
    crop_lh = max(8, ly2 - ly1)
    crop_ar = max(0.25, min(4.0, float(crop_lw) / float(crop_lh)))

    crop_px_area = (crop_lw * compression) * (crop_lh * compression)
    min_work_px = 524288   # 0.50 MP
    max_work_px = 1048576  # 1.00 MP
    base_work_px = max(min_work_px, min(max_work_px, int(round(native_px_budget * 0.85))))
    target_px_area = max(min_work_px, min(max_work_px, max(base_work_px, crop_px_area)))
    target_latent_area = float(target_px_area) / float(compression * compression)

    work_lw = max(32, int(round(((target_latent_area * crop_ar) ** 0.5) / 4.0)) * 4)
    work_lh = max(32, int(round(((target_latent_area / crop_ar) ** 0.5) / 4.0)) * 4)
    return lx1, ly1, lx2, ly2, crop_lw, crop_lh, work_lw, work_lh


def build_feathered_bbox_mask(
    box_data: dict,
    target_h: int,
    target_w: int,
    feather_frac: float = 0.14,
    for_dit_inpaint: bool = False,
):
    """Builds a smooth cosine-feathered full-body footprint mask [1, 1, H, W] for targeted DiT fallback inpainting."""
    eff_feather = 0.18 if (for_dit_inpaint and abs(float(feather_frac) - 0.14) < 1e-6) else float(feather_frac)
    x1, y1, x2, y2 = resolve_full_body_footprint(box_data, for_dit_inpaint=for_dit_inpaint)
    mask_3d = create_full_body_footprint_mask(
        x1, y1, x2, y2,
        height=max(4, int(target_h)),
        width=max(4, int(target_w)),
        feather_frac=eff_feather,
        inverted=bool(box_data.get("inverted", False)) if isinstance(box_data, dict) else False,
    )
    return mask_3d.unsqueeze(0).clamp(0.0, 1.0)


def run_bulldog_unet_crop_pass(ctx: dict):
    """
    Hybrid Bulldog Engine high-torque cropped character pass for 4D UNet latents.
    Handles both YOLO-matched silhouette transforms (masked at regional_denoise)
    and empty-background fallbacks (neighbor-aware crop padding & framing cues),
    stitching the full padded crop via outer-perimeter cosine feathering.
    """
    master_samples = ctx["master_samples"]
    box_id = ctx["box_id"]
    has_sil = ctx["has_pass0_silhouette"]
    box_mask_latent = ctx["box_mask_latent"]
    compression = ctx["compression"]
    eng_tag = ctx["eng_tag"]
    all_boxes_ctx = ctx.get("all_boxes") or []
    lane = ctx.get("lane")

    if not has_sil and len(all_boxes_ctx) >= 3:
        record_sweep_guardrail(
            lane,
            "hold_my_beer.bulldog",
            "empty_lane_skip_3plus",
            f"Box {box_id}: Un-anchored empty-lane Bulldog crop pass skipped on {len(all_boxes_ctx)}-cast UNet scene.",
            kind="skip",
        )
        record_sweep_cast_drop(
            lane,
            "hold_my_beer.bulldog_empty_lane_skip",
            f"unanchored_empty_lane_on_{len(all_boxes_ctx)}cast_unet",
            box_id=box_id,
        )
        record_sweep_pass(lane, f"bulldog_box_{box_id}", "SKIPPED", "unanchored empty lane on 3+ cast UNet")
        print(
            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Un-anchored empty-lane Bulldog crop pass skipped on "
            f"{len(all_boxes_ctx)}-cast UNet scene -> leaving clean Pass 0 background intact."
        )
        return

    neighbor_ctx = resolve_same_plane_neighbor_context(ctx["box_data"], ctx.get("all_boxes"))
    fallback_scale_cue = "" if has_sil else build_neighbor_fallback_framing_cue(
        ctx["box_data"], neighbor_ctx, existing_text=ctx.get("box_prompt", "")
    )

    cur_lh, cur_lw = master_samples.shape[-2], master_samples.shape[-1]
    lx1, ly1, lx2, ly2, crop_lw, crop_lh, work_lw, work_lh = compute_bulldog_crop_geometry(
        box_data=ctx["box_data"],
        cur_latent_w=cur_lw,
        cur_latent_h=cur_lh,
        compression=compression,
        native_px_budget=ctx["native_px_budget"],
        has_pass0_silhouette=has_sil,
        box_mask_latent=box_mask_latent,
        neighbor_ctx=neighbor_ctx,
    )
    work_px_w, work_px_h = work_lw * compression, work_lh * compression

    patched_model = apply_advanced_model_patchers(
        ctx["isolated_model"], ctx["deck_cfg"], ctx["spec"], width=work_px_w, height=work_px_h, lane=lane
    )
    local_pos = None
    crop_slice = None
    upscaled_crop = None
    crop_sil = None
    up_sil = None
    crop_latent = None
    crop_sampled = None
    stitched = None
    perim = None
    sil_crop = None
    blend_mask = None
    crop_sil_mask = None
    decoded_crop = None
    crop_img_np = None
    crop_masks = None
    det_sil = None
    try:
        local_pos = encode_regional_pass_conditioning(
            active_reg_clip=ctx["active_reg_clip"],
            box_prompt=ctx["box_prompt"],
            clean_regional_style=ctx["clean_regional_style"],
            clean_global_style=ctx["clean_global_style"],
            clean_pos=ctx["clean_pos"],
            exec_emb_guidance=ctx["exec_emb_guidance"],
            incoming_ref_latents=ctx["incoming_ref_latents"],
            append_env_hint=(not has_sil),
            fallback_scale_cue=fallback_scale_cue,
        )
        crop_slice = master_samples[:, :, ly1:ly2, lx1:lx2].clone()
        upscaled_crop = comfy.utils.bislerp(crop_slice, work_lw, work_lh)
        del crop_slice
        crop_slice = None

        if has_sil:
            crop_sil = box_mask_latent[:, :, ly1:ly2, lx1:lx2].clone()
            up_sil = F.interpolate(crop_sil.float(), size=(work_lh, work_lw), mode="bilinear", align_corners=False).clamp(0.0, 1.0)
            crop_latent = {"samples": upscaled_crop, "noise_mask": up_sil.to(device=upscaled_crop.device, dtype=upscaled_crop.dtype)}
            del crop_sil, up_sil
            crop_sil = None
            up_sil = None
            pass_denoise = ctx["regional_denoise"]
            print(f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Matched YOLO silhouette -> masked cropped pass ({work_px_w}x{work_px_h}px, denoise={pass_denoise:.2f}).")
        else:
            crop_latent = {"samples": upscaled_crop}
            pass_denoise = ctx["bulldog_fallback_denoise"]
            n_cnt = int(neighbor_ctx.get("same_plane_count", 0))
            n_note = f", neighbor-aware({n_cnt} {neighbor_ctx.get('plane')} peers, rel_h={neighbor_ctx.get('relative_height_ratio', 1.0):.2f})" if n_cnt > 0 else ""
            print(f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Empty Pass 0 background -> unmasked cropped fallback ({work_px_w}x{work_px_h}px, denoise={pass_denoise:.2f}{n_note}).")

        crop_sampled = run_hmb_ksampler(
            patched_model,
            ctx["exec_seed"] + box_id,
            ctx["exec_steps"],
            effective_sampler_cfg(patched_model, ctx["exec_cfg"], lane=lane),
            ctx["exec_sampler"],
            ctx["exec_scheduler"],
            local_pos,
            ctx["clean_neg"],
            crop_latent,
            denoise=pass_denoise,
            deck_cfg=ctx["deck_cfg"],
            width=work_px_w,
            height=work_px_h,
            compression=compression,
            lane=lane,
        )[0]["samples"]
        del crop_latent, upscaled_crop, local_pos
        crop_latent = None
        upscaled_crop = None
        local_pos = None

        stitched = comfy.utils.bislerp(crop_sampled, crop_lw, crop_lh).to(device=master_samples.device, dtype=master_samples.dtype)
        perim = build_perimeter_feather_mask(crop_lh, crop_lw, lx1, ly1, lx2, ly2, cur_lw, cur_lh, device=master_samples.device, dtype=torch.float32)
        if has_sil:
            sil_crop = box_mask_latent[:, :, ly1:ly2, lx1:lx2].to(device=master_samples.device, dtype=torch.float32).clamp(0.0, 1.0)
            blend_mask = (perim * sil_crop).clamp(0.0, 1.0).to(dtype=master_samples.dtype)
        else:
            crop_sil_mask = None
            vae = ctx.get("vae")
            seg_mode = str(ctx.get("seg_mode", "AUTO")).upper()
            seg_model_name = str(ctx.get("seg_model_name") or ctx["deck_cfg"].get("yolo_model") or _resolve_default_yolo_seg_name() or "AUTO")
            if vae is not None and seg_mode != "BOX_ONLY":
                try:
                    if hasattr(vae, "decode_tiled") and ctx["deck_cfg"].get("tiled_vae", True):
                        decoded_crop = vae.decode_tiled(crop_sampled, tile_x=512, tile_y=512)
                    else:
                        decoded_crop = vae.decode(crop_sampled)
                    if decoded_crop is not None:
                        while decoded_crop.dim() > 4:
                            decoded_crop = decoded_crop.squeeze(1)
                        crop_img_np = decoded_crop[0].detach().cpu().numpy()
                        ax, ay = migrate_box_to_anchor_xy(ctx["box_data"])
                        local_cx = max(0.08, min(0.92, (ax * cur_lw - lx1) / max(1.0, float(crop_lw))))
                        local_cy = max(0.08, min(0.92, (ay * cur_lh - ly1) / max(1.0, float(crop_lh))))
                        crop_masks = segment_character_silhouettes(
                            crop_img_np,
                            [{"id": box_id, "anchor_xy": [local_cx, local_cy], "coords": [0.0, 0.0, 1.0, 1.0]}],
                            dilation=22,
                            feather=14,
                            yolo_model_name=seg_model_name,
                            min_canvas_area_ratio=0.12,
                        )
                        if box_id in crop_masks:
                            det_sil = crop_masks[box_id]
                            while det_sil.dim() < 4:
                                det_sil = det_sil.unsqueeze(0)
                            crop_sil_mask = F.interpolate(
                                det_sil.float(),
                                size=(crop_lh, crop_lw),
                                mode="bilinear",
                                align_corners=False,
                            ).to(device=master_samples.device, dtype=torch.float32).clamp(0.0, 1.0)
                        del decoded_crop
                except Exception as e:
                    print(f"{AW_BLUE}{eng_tag} Warning{AW_RESET} Box [{box_id}] post-crop silhouette isolation bypassed: {e}")

            if crop_sil_mask is not None and len(all_boxes_ctx) == 2:
                sil_2d = crop_sil_mask[0, 0]
                nz = torch.nonzero(sil_2d > 0.35, as_tuple=False)
                if nz.numel() == 0:
                    nz = torch.nonzero(sil_2d > 0.05, as_tuple=False)
                if nz.numel() == 0:
                    crop_sil_mask = None
                else:
                    min_y = int(nz[:, 0].min().item())
                    max_y = int(nz[:, 0].max().item())
                    v_span = float(max_y - min_y + 1) / max(1.0, float(crop_lh))
                    if v_span < 0.45:
                        record_sweep_guardrail(
                            lane,
                            "hold_my_beer.bulldog",
                            "post_crop_vspan_reject",
                            f"Box {box_id}: Post-crop YOLO mask vertical span {v_span:.2f} < 0.45 on 2-cast empty lane.",
                            kind="skip",
                        )
                        print(
                            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Post-crop YOLO mask vertical span too short "
                            f"({v_span:.2f} < 0.45) on 2-cast empty lane -> rejecting zoomed-in head/bust paste."
                        )
                        crop_sil_mask = None

            if crop_sil_mask is not None:
                blend_mask = (perim * crop_sil_mask).clamp(0.0, 1.0).to(dtype=master_samples.dtype)
                record_sweep_pass(lane, f"bulldog_box_{box_id}", "EXECUTED", "post-crop silhouette fallback", res=f"{work_px_w}x{work_px_h}", denoise=round(pass_denoise, 2))
                print(f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Post-crop silhouette locked materialized character (zero rectangular overwrite).")
            else:
                record_sweep_cast_drop(
                    lane,
                    "hold_my_beer.bulldog_post_crop_no_silhouette",
                    "post_crop_yolo_no_grounded_body",
                    box_id=box_id,
                )
                record_sweep_pass(lane, f"bulldog_box_{box_id}", "DISCARDED", "post-crop YOLO failed to detect grounded body")
                print(
                    f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Post-crop YOLO failed to detect a grounded body silhouette "
                    f"on empty lane -> leaving clean Pass 0 background intact (radial blob fallback banned)."
                )
                return

        if has_sil:
            record_sweep_pass(lane, f"bulldog_box_{box_id}", "EXECUTED", "masked YOLO silhouette crop", res=f"{work_px_w}x{work_px_h}", denoise=round(pass_denoise, 2))
        master_samples[:, :, ly1:ly2, lx1:lx2] = master_samples[:, :, ly1:ly2, lx1:lx2] * (1.0 - blend_mask) + stitched * blend_mask
    finally:
        if patched_model is not None and hasattr(patched_model, "unpatch_model"):
            try:
                patched_model.unpatch_model()
            except Exception:
                pass
        del patched_model, local_pos, crop_slice, upscaled_crop, crop_sil, up_sil, crop_latent
        del crop_sampled, stitched, perim, sil_crop, blend_mask, crop_sil_mask, decoded_crop, crop_img_np, crop_masks, det_sil


def run_v8_dit_or_5d_pass(ctx: dict):
    """
    Full-canvas masked inpainting for DiT / FlowMatch architectures (Flux, Krea 2, SD3.5,
    Qwen, Anima, etc.) and 5D video latents. Never sub-crop slices DiT latents so RoPE
    positional embeddings and FlowMatch sigma schedules stay intact at (final_w, final_h).
    """
    master_samples = ctx["master_samples"]
    box_id = ctx["box_id"]
    has_sil = ctx["has_pass0_silhouette"]
    box_mask_latent = ctx["box_mask_latent"]
    compression = ctx["compression"]
    eng_tag = ctx["eng_tag"]
    is_unet_arch = bool(ctx.get("is_unet_arch", False))
    lane = ctx.get("lane")

    cur_lh, cur_lw = master_samples.shape[-2], master_samples.shape[-1]
    all_boxes = ctx.get("all_boxes") or []
    all_sil_masks = ctx.get("all_silhouette_masks") or {}
    all_core_masks = ctx.get("core_silhouette_masks") or {}
    seg_ran = bool(ctx.get("seg_ran", False))
    slot_style = normalize_slot_style(ctx.get("slot_style"))
    is_2d_anime_slot = (slot_style == SLOT_STYLE_2D_ANIME)

    # 3-Cast & 4-Cast Dropped-Slot Whiteout Guard: skip empty unmaterialized slots
    skip_slot, skip_reason = should_skip_dropped_multicast_slot(
        box_id=box_id,
        box_data=ctx["box_data"],
        silhouette_masks=all_sil_masks,
        core_masks=all_core_masks,
        total_cast_count=len(all_boxes),
        seg_ran=seg_ran,
    )
    if skip_slot:
        _skipped_list = ctx.get("skipped_dropped_slots")
        if isinstance(_skipped_list, list):
            if not any(isinstance(s, dict) and int(s.get("box_id", -1)) == int(box_id) for s in _skipped_list):
                _skipped_list.append({"box_id": int(box_id), "reason": skip_reason})
        record_sweep_guardrail(
            lane,
            "hold_my_beer.v8_dit",
            "dropped_slot_whiteout_guard",
            f"Box {box_id}: skipped on {len(all_boxes)}-cast layout ({skip_reason}).",
            kind="skip",
        )
        record_sweep_cast_drop(lane, "hold_my_beer.v8_dit_whiteout_guard", skip_reason, box_id=box_id)
        record_sweep_pass(lane, f"v8_dit_box_{box_id}", "SKIPPED", f"whiteout guard ({skip_reason})")
        print(
            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Dropped-slot whiteout guard triggered on "
            f"{len(all_boxes)}-cast layout ({skip_reason}) -> skipping regional inpaint pass."
        )
        return master_samples

    is_dit_missing_sil_fallback = (not is_unet_arch and not has_sil)
    if is_dit_missing_sil_fallback:
        box_mask_latent = build_feathered_bbox_mask(
            ctx["box_data"], cur_lh, cur_lw, feather_frac=0.14 if is_2d_anime_slot else 0.18, for_dit_inpaint=True
        )
        if master_samples.ndim == 5 and box_mask_latent.dim() == 4:
            box_mask_latent = box_mask_latent.unsqueeze(2)
        record_sweep_fallback(
            lane,
            "hold_my_beer.v8_dit",
            "missing_silhouette_footprint_fallback",
            f"Box {box_id}: no Pass 0 person silhouette; using feathered full-body footprint fallback.",
        )
        print(
            f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: No Pass 0 person silhouette matched on DiT model "
            "-> engaging full-body footprint fallback inpaint pass to restore cast."
        )

    patched_model = apply_advanced_model_patchers(
        ctx["isolated_model"], ctx["deck_cfg"], ctx["spec"], width=ctx["final_w"], height=ctx["final_h"], lane=lane
    )
    local_pos = None
    isolated_mask = None
    peer_exclusion = None
    subtracted = None
    mask_on_dev = None
    local_latent = None
    local_sampled = None
    sampled_out = None
    try:
        neighbor_ctx = resolve_same_plane_neighbor_context(ctx["box_data"], ctx.get("all_boxes"))
        fallback_scale_cue = "" if has_sil else build_neighbor_fallback_framing_cue(
            ctx["box_data"], neighbor_ctx, existing_text=ctx.get("box_prompt", "")
        )
        eff_reg_style = "" if is_2d_anime_slot else ctx["clean_regional_style"]
        local_pos = encode_regional_pass_conditioning(
            active_reg_clip=ctx["active_reg_clip"],
            box_prompt=ctx["box_prompt"],
            clean_regional_style=eff_reg_style,
            clean_global_style=ctx["clean_global_style"],
            clean_pos=ctx["clean_pos"],
            exec_emb_guidance=ctx["exec_emb_guidance"],
            incoming_ref_latents=ctx["incoming_ref_latents"],
            append_env_hint=(not is_2d_anime_slot),
            fallback_scale_cue=fallback_scale_cue,
        )

        if not has_sil and box_mask_latent is None:
            box_mask_latent = build_feathered_bbox_mask(
                ctx["box_data"], cur_lh, cur_lw, feather_frac=0.18, for_dit_inpaint=not is_unet_arch
            )
            if master_samples.ndim == 5 and box_mask_latent.dim() == 4:
                box_mask_latent = box_mask_latent.unsqueeze(2)

        # Enforce upper-bounds sky trim (head crown + 8-12px) and depth-ordered core silhouette subtraction
        isolated_mask = box_mask_latent.float().clamp(0.0, 1.0)
        my_core = all_core_masks.get(box_id)
        if my_core is not None:
            isolated_mask = trim_mask_upper_bounds(
                isolated_mask, my_core, top_margin_px=10, feather_top_px=4, latent_scale=float(compression)
            )

        if len(all_boxes) > 1:
            my_rank = resolve_box_depth_rank(ctx["box_data"])
            peer_exclusion = torch.zeros_like(isolated_mask)
            for peer in all_boxes:
                if not isinstance(peer, dict):
                    continue
                pid = int(peer.get("id", 0))
                if pid == box_id or pid not in range(1, 7):
                    continue
                p_rank = resolve_box_depth_rank(peer)
                p_core_src = all_core_masks.get(pid)
                p_sil_src = all_sil_masks.get(pid)
                if p_core_src is not None and (p_rank > my_rank or len(all_boxes) >= 3 or is_2d_anime_slot):
                    p_src = p_core_src.detach().float() if torch.is_tensor(p_core_src) else torch.from_numpy(np.asarray(p_core_src, dtype=np.float32))
                    while p_src.dim() < 4:
                        p_src = p_src.unsqueeze(0)
                    p_lat = F.interpolate(p_src, size=(cur_lh, cur_lw), mode="bilinear", align_corners=False).clamp(0.0, 1.0)
                    if isolated_mask.ndim == 5 and p_lat.dim() == 4:
                        p_lat = p_lat.unsqueeze(2)
                    peer_exclusion = torch.maximum(peer_exclusion, p_lat.to(peer_exclusion.device))
                elif p_sil_src is not None and torch.is_tensor(p_sil_src):
                    p_sil = p_sil_src.detach().float()
                    while p_sil.dim() < 4:
                        p_sil = p_sil.unsqueeze(0)
                    p_lat = F.interpolate(p_sil, size=(cur_lh, cur_lw), mode="bilinear", align_corners=False).clamp(0.0, 1.0)
                    if isolated_mask.ndim == 5 and p_lat.dim() == 4:
                        p_lat = p_lat.unsqueeze(2)
                    peer_exclusion = torch.maximum(peer_exclusion, p_lat.to(peer_exclusion.device))
                elif not has_sil:
                    p_lat = build_feathered_bbox_mask(peer, cur_lh, cur_lw, feather_frac=0.10 if len(all_boxes) >= 3 else 0.14).clamp(0.0, 1.0)
                    if isolated_mask.ndim == 5 and p_lat.dim() == 4:
                        p_lat = p_lat.unsqueeze(2)
                    peer_exclusion = torch.maximum(peer_exclusion, p_lat.to(peer_exclusion.device))

            subtracted = (isolated_mask * (1.0 - peer_exclusion)).clamp(0.0, 1.0)
            if subtracted.sum() > 8.0:
                isolated_mask = subtracted

        mask_on_dev = isolated_mask.to(device=master_samples.device, dtype=master_samples.dtype)
        local_latent = {"samples": master_samples.clone(), "noise_mask": mask_on_dev}
        raw_reg_denoise = float(ctx.get("regional_denoise", 0.72) or 0.72)
        # Calibrated V8 DiT inpaint denoise (0.68-0.75): preserves Pass 0 lighting,
        # room perspective, and contact shadows while locking Character LoRA identity.
        if is_dit_missing_sil_fallback:
            pass_denoise = max(0.70, min(0.75, raw_reg_denoise))
        elif not has_sil:
            pass_denoise = max(0.68, min(0.75, raw_reg_denoise))
        else:
            pass_denoise = max(0.68, min(0.74, raw_reg_denoise))
        mask_kind = "silhouette" if has_sil else "full-body footprint fallback"
        print(f"{AW_BLUE}{eng_tag}{AW_RESET} Box [{box_id}]: Isolated {mask_kind} noise_mask for DiT pass ({ctx['final_w']}x{ctx['final_h']}px, denoise={pass_denoise:.2f}).")
        local_sampled = run_hmb_ksampler(
            patched_model,
            ctx["exec_seed"] + box_id,
            ctx["exec_steps"],
            effective_sampler_cfg(patched_model, ctx["exec_cfg"], lane=lane),
            ctx["exec_sampler"],
            ctx["exec_scheduler"],
            local_pos,
            ctx["clean_neg"],
            local_latent,
            denoise=pass_denoise,
            deck_cfg=ctx["deck_cfg"],
            width=ctx["final_w"],
            height=ctx["final_h"],
            compression=compression,
            lane=lane,
        )[0]
        record_sweep_pass(lane, f"v8_dit_box_{box_id}", "EXECUTED", f"{mask_kind} inpaint", res=f"{ctx['final_w']}x{ctx['final_h']}", denoise=round(pass_denoise, 2))
        sampled_out = local_sampled["samples"].to(device=master_samples.device, dtype=master_samples.dtype)
        composited = (master_samples * (1.0 - mask_on_dev) + sampled_out * mask_on_dev).clone()
        return composited
    finally:
        if patched_model is not None and hasattr(patched_model, "unpatch_model"):
            try:
                patched_model.unpatch_model()
            except Exception:
                pass
        del patched_model, local_pos, isolated_mask, peer_exclusion, subtracted
        del mask_on_dev, local_latent, local_sampled, sampled_out


def run_seam_polish_pass(
    master_latent: dict,
    model,
    clip,
    deck_cfg: dict,
    spec,
    final_w: int,
    final_h: int,
    clean_global_style: str,
    clean_pos,
    clean_neg,
    exec_seed: int,
    exec_steps: int,
    exec_cfg: float,
    exec_sampler: str,
    exec_scheduler: str,
    exec_emb_guidance: float,
    incoming_ref_latents: list,
    blend_denoise: float,
    anime_protected_masks_latent: list,
    eng_tag: str,
    lane=None,
) -> tuple[dict, float]:
    """
    Executes the Whole-Canvas Seam Polish Pass on the patched base model using
    environment-only global style while protecting any 2D cel-shaded anime slots.
    Returns `(updated_master_latent, executed_blend_denoise)`.
    """
    executed_blend_denoise = 0.0
    print(f"{AW_BLUE}{eng_tag}{AW_RESET} Executing {blend_denoise:.2f} Seam Polish Pass on patched base model (environment-only global style)...")
    seam_model = apply_advanced_model_patchers(
        model, deck_cfg, spec, width=final_w, height=final_h, lane=lane
    )
    if clip is not None and clean_global_style and str(clean_global_style).strip():
        seam_pos = list(encode_text_safe(clip, str(clean_global_style).strip()))
    else:
        seam_pos = clean_pos
    seam_pos = apply_embedded_guidance(seam_pos, exec_emb_guidance)
    if incoming_ref_latents:
        seam_pos = attach_reference_latents(seam_pos, incoming_ref_latents)
    pre_seam_samples = None
    seam_samples = None
    protect_union = None
    protect_dev = None
    try:
        pre_seam_samples = master_latent["samples"].clone() if anime_protected_masks_latent else None
        master_latent = run_hmb_ksampler(
            seam_model,
            exec_seed + 99,
            exec_steps,
            effective_sampler_cfg(seam_model, exec_cfg, lane=lane),
            exec_sampler,
            exec_scheduler,
            seam_pos,
            clean_neg,
            master_latent,
            denoise=blend_denoise,
            deck_cfg=deck_cfg,
            width=final_w,
            height=final_h,
            compression=getattr(spec, "spatial_compression", 16) or 16,
            lane=lane,
        )[0]
        if pre_seam_samples is not None and anime_protected_masks_latent:
            # Preserve crisp 2D cel-shaded slots untouched by photorealistic Seam Polish
            seam_samples = master_latent["samples"]
            protect_union = torch.zeros_like(anime_protected_masks_latent[0])
            for pm in anime_protected_masks_latent:
                protect_union = torch.maximum(protect_union, pm)
            protect_dev = protect_union.to(device=seam_samples.device, dtype=seam_samples.dtype).clamp(0.0, 1.0)
            master_latent = {
                **master_latent,
                "samples": seam_samples * (1.0 - protect_dev) + pre_seam_samples.to(device=seam_samples.device, dtype=seam_samples.dtype) * protect_dev,
            }
        executed_blend_denoise = float(blend_denoise)
        record_sweep_pass(lane, "seam_polish", "EXECUTED", f"2d_protected={bool(anime_protected_masks_latent)}", denoise=round(blend_denoise, 2))
    except Exception as e:
        record_sweep_fallback(lane, "seam_polish", "pass_fault", str(e))
        print(f"{AW_BLUE}{eng_tag} Error{AW_RESET} Seam polish pass fault: {e}")
    finally:
        safe_cleanup_patched_model(seam_model)
        del seam_model, seam_pos, pre_seam_samples, seam_samples, protect_union, protect_dev
        anime_protected_masks_latent.clear()
        mm.soft_empty_cache()
        gc.collect()
    return master_latent, executed_blend_denoise


def run_dit_head_refiner_pass(
    sampled_latent,
    pristine_base_model,
    clip,
    vae,
    sorted_boxes: list,
    family_key: str,
    spec,
    exec_seed: int,
    exec_steps: int,
    exec_cfg: float,
    exec_sampler: str,
    exec_scheduler: str,
    effective_telemetry: dict,
    clean_global_style: str,
    unified_slots: dict,
    regional_lora_map: dict,
    incoming_ref_latents: list,
    exec_emb_guidance: float,
    deck_cfg: dict,
    distant_cast_fast_path: bool = False,
    skipped_box_ids=None,
    lane=None,
) -> tuple[dict, bool, int, list]:
    """
    Standalone DiT Multi-Cast Head+Hair Identity Refiner (after Pass 0 / single-pass).
    Skips boxes explicitly dropped by the whiteout guard (`skipped_box_ids`).
    Returns `(sampled_latent, completed, refined_count, matched_boxes)`.
    """
    dit_head_refiner_completed = False
    dit_head_refiner_count = 0
    dit_head_refiner_boxes = []
    _skip_ids = {int(bid) for bid in (skipped_box_ids or ()) if bid is not None}
    eligible_boxes = [
        b for b in (sorted_boxes or [])
        if int(b.get("id", 0) or 0) not in _skip_ids
    ] if _skip_ids else list(sorted_boxes or [])
    if _skip_ids and len(eligible_boxes) < len(sorted_boxes or []):
        print(
            f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} DiT Head+Hair Identity Refiner skipping "
            f"dropped whiteout-guard box(es): {sorted(_skip_ids)} "
            f"(eligible={len(eligible_boxes)}/{len(sorted_boxes or [])})."
        )
    if (
        not distant_cast_fast_path
        and sampled_latent is not None
        and isinstance(sampled_latent, dict)
        and "samples" in sampled_latent
        and pristine_base_model is not None
        and clip is not None
        and vae is not None
        and eligible_boxes
        and should_run_dit_head_refiner(
            eligible_boxes,
            family_key,
            spec=spec,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
        )
    ):
        _active_dialect_hmb = str(
            (effective_telemetry.get("active_dialect") if isinstance(effective_telemetry, dict) else "")
            or getattr(spec, "prompt_dialect", "")
            or ""
        ).strip().lower()
        _is_booru_hmb = any(tok in _active_dialect_hmb for tok in ("booru", "pony", "score"))
        _global_pos_hmb = str(
            (effective_telemetry.get("positive_prompt") if isinstance(effective_telemetry, dict) else "")
            or clean_global_style
            or ""
        )
        _global_neg_hmb = str(
            (effective_telemetry.get("negative_prompt") if isinstance(effective_telemetry, dict) else "")
            or ""
        )
        head_ref_res = refine_dit_multi_cast_heads(
            samples=sampled_latent["samples"],
            model=pristine_base_model,
            clip=clip,
            vae=vae,
            sorted_boxes=eligible_boxes,
            family_key=family_key,
            spec=spec,
            seed=exec_seed,
            steps=exec_steps,
            cfg=exec_cfg,
            sampler_name=exec_sampler,
            scheduler="simple" if str(exec_scheduler) == IDEOGRAM_46_SCHEDULER_NAME else exec_scheduler,
            global_positive=_global_pos_hmb,
            global_negative=_global_neg_hmb,
            is_booru=_is_booru_hmb,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
            reference_latents=incoming_ref_latents,
            embedded_guidance=exec_emb_guidance,
            nag_enabled=bool(deck_cfg.get("nag_enabled", False)),
            tiled_vae=bool(deck_cfg.get("tiled_vae", True)),
            tile_size=int(deck_cfg.get("tile_size", 512)),
        )
        if isinstance(head_ref_res, dict) and head_ref_res.get("samples") is not None:
            sampled_latent = {k: v for k, v in sampled_latent.items() if k != "noise_mask"}
            sampled_latent["samples"] = head_ref_res["samples"]
            dit_head_refiner_count = int(head_ref_res.get("refined_count", 0))
            dit_head_refiner_boxes = list(head_ref_res.get("matched_boxes", []))
            dit_head_refiner_completed = bool(dit_head_refiner_count > 0)
            SSG_BACKEND_BUS.setdefault(lane, {}).setdefault("sampling", {})["dit_head_refiner_completed"] = dit_head_refiner_completed
            record_sweep_pass(
                lane,
                "dit_head_refiner",
                "EXECUTED" if dit_head_refiner_completed else "SKIPPED",
                f"refined_boxes={dit_head_refiner_boxes} (count={dit_head_refiner_count}/{len(sorted_boxes)})",
            )
            print(
                f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} DiT Head+Hair Identity Refiner completed: "
                f"refined_boxes={dit_head_refiner_boxes} (count={dit_head_refiner_count})."
            )
    return sampled_latent, dit_head_refiner_completed, dit_head_refiner_count, dit_head_refiner_boxes








