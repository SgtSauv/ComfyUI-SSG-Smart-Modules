# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_regional_engine.py
# Status: Native Regional Boxing, ComfyUI Native comfy.hooks LoRA Isolation
#         (Buckets 1-3), DiT Chest-Pin Single-Pass Joint Attention Masking &
#         Per-Token LoRA Delta Gating (Bucket 4 Krea 2), and Bucket Routing.
# ==========================================================================

import os
import re
import math
import threading
import numpy as np
import cv2
import torch
import torch.nn as nn
import torch.nn.functional as F

import folder_paths
import comfy.utils
import comfy.sd
import comfy.lora
import comfy.lora_convert
import comfy.hooks

try:
    import comfy.patcher_extension
except Exception:
    comfy.patcher_extension = None

try:
    from comfy.model_patcher import PatcherInjection
except Exception:
    PatcherInjection = None

try:
    from comfy.weight_adapter import WeightAdapterBase
    from comfy.weight_adapter.bypass import get_module_type_info
except Exception:
    WeightAdapterBase = None
    get_module_type_info = None

from ssg_model_matrix import (
    ModelFamilySpec,
    REGIONAL_STRATEGY_DIT_NICHE_SOFT,
    get_regional_bucket_info,
    is_distilled_family,
    is_niche_dit_family,
)
from ssg_prompt_core import (
    migrate_box_to_anchor_xy,
    derive_footprint_from_anchor_xy,
    encode_text_safe,
)
from ssg_lora_cap import (
    cap_regional_lora_weights,
    count_active_regional_loras,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

DIT_TOKEN_GATED_LORA_COMPENSATION = 1.30
DIT_TOKEN_GATED_LORA_MAX_WEIGHT = 1.60

DISTILLED_CROWD_WARNING = (
    "Distilled/Turbo model active: full base model recommended for 3+ character regional passes"
)

UNET_FAMILY_KEYS = {
    "sd15", "sd2", "sdxl_base", "sdxl_turbo", "sdxl_lightning",
    "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie",
    "kolors", "animatediff_sd15", "animatediff_sdxl",
}

SLOT_STYLE_MATCH_SCENE = "match_scene"
SLOT_STYLE_2D_ANIME = "2d_anime"
DEPTH_PRIORITY_RANK = {"FG": 2, "MG": 1, "BG": 0}


def normalize_slot_style(raw_style) -> str:
    """Normalizes per-slot style lock values into 'match_scene' or '2d_anime'."""
    s = str(raw_style or "").strip().lower()
    if s in ("2d_anime", "2d / anime slot", "2d/anime slot", "2d", "anime", "anime_slot", "2d_slot", "cel"):
        return SLOT_STYLE_2D_ANIME
    if "2d" in s or "anime" in s:
        return SLOT_STYLE_2D_ANIME
    return SLOT_STYLE_MATCH_SCENE


def resolve_box_depth_rank(box_data) -> int:
    """Returns canonical depth rank: FG=2 (frontmost), MG=1, BG=0 (rearmost)."""
    if not isinstance(box_data, dict):
        return 1
    plane = str(box_data.get("plane") or box_data.get("depth") or "").upper().strip()
    if plane in DEPTH_PRIORITY_RANK:
        return DEPTH_PRIORITY_RANK[plane]
    try:
        return int(box_data.get("z_index", 1))
    except (TypeError, ValueError):
        return 1


def sort_boxes_front_to_back(boxes) -> list:
    """Sorts regional boxes strictly depth-ordered front-to-back: FG -> MG -> BG."""
    def _key(item):
        b = item[0] if isinstance(item, tuple) else item
        if not isinstance(b, dict):
            return (0, 0.0, 0)
        z_rank = resolve_box_depth_rank(b)
        c = b.get("coords") or [0.0, 0.0, 1.0, 1.0]
        try:
            x1_val = float(c[0])
        except Exception:
            x1_val = 0.0
        return (-z_rank, x1_val, int(b.get("id", 0) or 0))
    return sorted(list(boxes or []), key=_key)


def _to_2d_float_tensor(mask):
    if mask is None:
        return None
    if isinstance(mask, np.ndarray):
        t = torch.from_numpy(mask.astype(np.float32))
    elif torch.is_tensor(mask):
        t = mask.detach().float().cpu()
    else:
        return None
    while t.dim() > 2:
        t = t[0]
    if t.dim() != 2:
        return None
    return t.clamp(0.0, 1.0)


def compute_mask_overlap_ratio(mask_a, mask_b, threshold: float = 0.25) -> float:
    """Directional overlap ratio `intersection / min(area_a, area_b)` for pair overlap clamping."""
    ta = _to_2d_float_tensor(mask_a)
    tb = _to_2d_float_tensor(mask_b)
    if ta is None or tb is None:
        return 0.0
    if ta.shape != tb.shape:
        tb = F.interpolate(
            tb.unsqueeze(0).unsqueeze(0), size=ta.shape, mode="bilinear", align_corners=False
        )[0, 0]
    ba = ta > float(threshold)
    bb = tb > float(threshold)
    min_area = min(float(ba.sum().item()), float(bb.sum().item()))
    if min_area <= 0.0:
        return 0.0
    return float((ba & bb).sum().item()) / min_area


def _dilate_binary_np(mask_2d: np.ndarray, dilation_px: int) -> np.ndarray:
    dil = max(0, int(dilation_px or 0))
    m_u8 = ((mask_2d > 0.25).astype(np.uint8)) * 255
    if dil <= 0:
        return (m_u8 > 127)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dil * 2 + 1, dil * 2 + 1))
    return (cv2.dilate(m_u8, kernel) > 127)


def compute_adaptive_dit_dilation(
    core_masks_by_box: dict,
    base_dilation: int = 40,
    clamped_dilation: int = 10,
    overlap_threshold: float = 0.15,
    slot_style_map: dict = None,
    cast_count: int = None,
) -> tuple:
    """
    Computes per-slot DiT mask dilation:
      - `2D / Anime Slot` (`2d_anime`) always gets a tight 8-10px mask (9px).
      - Overlapping pairs (>15% core or candidate-dilated overlap) clamp from ~40px down to 8-12px.
      - Crowded 3-/4-cast layouts tighten base dilation ceiling to prevent neighbor swallowing.
    """
    style_map = slot_style_map if isinstance(slot_style_map, dict) else {}
    safe_base = max(8, int(base_dilation or 40))
    safe_clamped = max(8, min(12, int(clamped_dilation or 10)))
    thresh = max(0.01, min(0.95, float(overlap_threshold if overlap_threshold is not None else 0.15)))

    box_ids = sorted(int(k) for k in (core_masks_by_box or {}).keys())
    eff_cast = int(cast_count) if cast_count is not None else len(box_ids)
    crowd_base = min(safe_base, 12) if eff_cast >= 4 else (min(safe_base, 16) if eff_cast == 3 else safe_base)

    per_box_dil, clamped_pairs, clamped_ids, anime_tight_ids = {}, [], set(), set()
    for bid in box_ids:
        raw_st = style_map.get(bid, style_map.get(str(bid), SLOT_STYLE_MATCH_SCENE))
        if normalize_slot_style(raw_st) == SLOT_STYLE_2D_ANIME:
            per_box_dil[bid] = 9
            anime_tight_ids.add(bid)
        else:
            per_box_dil[bid] = crowd_base

    core_np, cand_dil_np = {}, {}
    for bid in box_ids:
        t2d = _to_2d_float_tensor(core_masks_by_box.get(bid))
        if t2d is None:
            continue
        arr = t2d.numpy()
        core_np[bid] = arr
        cand_dil_np[bid] = _dilate_binary_np(arr, per_box_dil[bid])

    for i in range(len(box_ids)):
        for j in range(i + 1, len(box_ids)):
            a, b = box_ids[i], box_ids[j]
            if a not in core_np or b not in core_np:
                continue
            ov_core = compute_mask_overlap_ratio(core_np[a], core_np[b], threshold=0.25)
            ov_dil = compute_mask_overlap_ratio(
                cand_dil_np[a].astype(np.float32), cand_dil_np[b].astype(np.float32), threshold=0.25
            )
            max_ov = max(ov_core, ov_dil)
            if max_ov > thresh:
                clamped_pairs.append((a, b, round(max_ov, 4)))
                for bid in (a, b):
                    if bid not in anime_tight_ids:
                        per_box_dil[bid] = min(per_box_dil[bid], safe_clamped)
                        clamped_ids.add(bid)

    meta = {
        "base_dilation": safe_base,
        "crowd_base_dilation": crowd_base,
        "clamped_dilation": safe_clamped,
        "overlap_threshold": thresh,
        "clamped_box_ids": sorted(clamped_ids),
        "clamped_pairs": clamped_pairs,
        "anime_tight_box_ids": sorted(anime_tight_ids),
    }
    return per_box_dil, meta


def trim_mask_upper_bounds(
    mask_tensor: torch.Tensor,
    core_person_mask,
    top_margin_px: int = 10,
    feather_top_px: int = 4,
    latent_scale: float = 1.0,
) -> torch.Tensor:
    """
    Clips a subject `noise_mask` cleanly just above the segmented person's head crown
    (`person-seg` upper bound + small 8-12px margin) so high-denoise DiT inpaint passes
    cannot bleed into open upper sky and hallucinate logos, text, or blue smudges.
    """
    if mask_tensor is None or not torch.is_tensor(mask_tensor):
        return mask_tensor
    core_2d = _to_2d_float_tensor(core_person_mask)
    if core_2d is None:
        return mask_tensor

    mask_h, mask_w = int(mask_tensor.shape[-2]), int(mask_tensor.shape[-1])
    if core_2d.shape[0] != mask_h or core_2d.shape[1] != mask_w:
        core_2d = F.interpolate(
            core_2d.unsqueeze(0).unsqueeze(0), size=(mask_h, mask_w), mode="bilinear", align_corners=False
        )[0, 0]

    nz = torch.nonzero(core_2d > 0.35, as_tuple=False)
    if nz.numel() == 0:
        nz = torch.nonzero(core_2d > 0.05, as_tuple=False)
    if nz.numel() == 0:
        return mask_tensor

    head_crown_y = int(nz[:, 0].min().item())
    clamped_px = max(8, min(12, int(top_margin_px if top_margin_px is not None else 10)))
    scale = max(1e-4, float(latent_scale if latent_scale is not None else 1.0))
    margin_rows = max(1, int(round(clamped_px / scale)))
    clip_y = max(0, head_crown_y - margin_rows)
    if clip_y <= 0:
        return mask_tensor

    out = mask_tensor.clone()
    out[..., :clip_y, :] = 0.0

    f_rows = max(0, int(round(max(0, int(feather_top_px or 0)) / scale)))
    if f_rows > 0:
        ramp_end = min(head_crown_y, clip_y + f_rows)
        ramp_len = ramp_end - clip_y
        if ramp_len > 1:
            t = torch.linspace(0.0, 1.0, steps=ramp_len, dtype=torch.float32, device=out.device)
            ramp = (0.5 - 0.5 * torch.cos(math.pi * t)).to(dtype=out.dtype)
            view_shape = [1] * (out.ndim - 2) + [ramp_len, 1]
            out[..., clip_y:ramp_end, :] = out[..., clip_y:ramp_end, :] * ramp.view(*view_shape)
    return out.clamp(0.0, 1.0)


def apply_depth_ordered_silhouette_subtraction(
    slot_masks: dict,
    core_silhouettes: dict,
    box_metas: list,
    cast_count: int = None,
    same_plane_core_protect: bool = True,
) -> dict:
    """
    Depth-ordered (`FG` -> `MG` -> `BG`) silhouette subtraction:
      - Subtracts front-layer (`FG`, higher z_index) core person silhouettes from
        rear-layer (`MG`/`BG`) masks so rear passes cannot overwrite wrapping forearms,
        front limbs, or occluded heads.
      - Protects same-plane neighbor core silhouettes from dilated feather halo bleed,
        and applies a crisp 3px peer-core buffer on 3-/4-cast layouts so adjacent bodies
        never swallow one another.
    """
    if not isinstance(slot_masks, dict) or not slot_masks:
        return dict(slot_masks or {})

    ordered_metas = sort_boxes_front_to_back(box_metas or [])
    rank_by_id = {int(b.get("id", 0)): resolve_box_depth_rank(b) for b in ordered_metas if isinstance(b, dict)}
    ordered_ids = [int(b.get("id", 0)) for b in ordered_metas if isinstance(b, dict) and int(b.get("id", 0)) in slot_masks]
    for bid in sorted(slot_masks.keys()):
        if bid not in ordered_ids:
            ordered_ids.append(bid)
            rank_by_id.setdefault(bid, 1)

    eff_cast = int(cast_count) if cast_count is not None else max(len(ordered_ids), len(box_metas or []))
    peer_buffer_px = 3 if eff_cast >= 3 else 0

    def _resized_core(pid, target_h, target_w, buffer_px=0):
        src = (core_silhouettes or {}).get(pid)
        c2d = _to_2d_float_tensor(src)
        if c2d is None:
            return None
        if c2d.shape[0] != target_h or c2d.shape[1] != target_w:
            c2d = F.interpolate(
                c2d.unsqueeze(0).unsqueeze(0), size=(target_h, target_w), mode="bilinear", align_corners=False
            )[0, 0]
        if buffer_px > 0:
            dil = _dilate_binary_np(c2d.numpy(), buffer_px).astype(np.float32)
            c2d = torch.from_numpy(dil)
        return c2d.clamp(0.0, 1.0)

    refined = {}
    executed_same_plane_ids = set()

    for bid in ordered_ids:
        raw_m = slot_masks[bid]
        if raw_m is None or not torch.is_tensor(raw_m):
            refined[bid] = raw_m
            continue
        m_out = raw_m.clone().float()
        mh, mw = int(m_out.shape[-2]), int(m_out.shape[-1])
        my_rank = rank_by_id.get(bid, 1)
        my_core = _resized_core(bid, mh, mw, buffer_px=0)

        front_core_union = torch.zeros((mh, mw), dtype=torch.float32)
        has_front_blocker = False

        for pid in ordered_ids:
            if pid == bid:
                continue
            p_rank = rank_by_id.get(pid, 1)
            if p_rank > my_rank:
                p_core = _resized_core(pid, mh, mw, buffer_px=peer_buffer_px)
                if p_core is not None:
                    front_core_union = torch.maximum(front_core_union, p_core)
                    has_front_blocker = True
            elif p_rank == my_rank and same_plane_core_protect:
                p_core = _resized_core(pid, mh, mw, buffer_px=peer_buffer_px)
                if p_core is not None:
                    if my_core is not None and pid not in executed_same_plane_ids:
                        p_block = (p_core * (1.0 - my_core)).clamp(0.0, 1.0)
                    else:
                        p_block = p_core
                    front_core_union = torch.maximum(front_core_union, p_block)
                    has_front_blocker = True

        if has_front_blocker:
            blocker = front_core_union.to(device=m_out.device, dtype=m_out.dtype)
            while blocker.ndim < m_out.ndim:
                blocker = blocker.unsqueeze(0)
            subtracted = (m_out * (1.0 - blocker)).clamp(0.0, 1.0)
            if subtracted.sum().item() > 1e-4:
                m_out = subtracted

        refined[bid] = m_out.to(dtype=raw_m.dtype)
        executed_same_plane_ids.add(bid)

    return refined


def should_skip_dropped_multicast_slot(
    box_id: int,
    box_data: dict,
    silhouette_masks: dict,
    core_masks: dict,
    total_cast_count: int,
    seg_ran: bool = True,
    min_presence_overlap: float = 0.05,
    min_area_ratio: float = 0.008,
) -> tuple:
    """
    3-Cast & 4-Cast Dropped-Slot Whiteout Guard:
    Skips regional inpaint when Pass 0 failed to materialize a person silhouette
    overlapping the slot on a 3+ cast layout instead of blowing out empty boxes to white.
    """
    if int(total_cast_count or 0) < 3:
        return False, "not_multicast_3plus"
    if not seg_ran:
        return False, "segmentation_unavailable"

    sil_map = silhouette_masks if isinstance(silhouette_masks, dict) else {}
    core_map = core_masks if isinstance(core_masks, dict) else {}
    has_sil = (box_id in sil_map and sil_map[box_id] is not None)
    has_core = (box_id in core_map and core_map[box_id] is not None)
    if not has_sil and not has_core:
        return True, "no_pass0_person_detected"

    probe = _to_2d_float_tensor(core_map[box_id] if has_core else sil_map[box_id])
    if probe is None:
        return True, "invalid_person_mask"

    mh, mw = int(probe.shape[0]), int(probe.shape[1])
    canvas_area = float(max(1, mh * mw))
    active_bin = (probe > 0.25)
    area_ratio = float(active_bin.sum().item()) / canvas_area
    if area_ratio < float(min_area_ratio):
        return True, f"negligible_person_area({area_ratio:.4f})"

    if isinstance(box_data, dict):
        x1, y1, x2, y2 = resolve_full_body_footprint(box_data, for_dit_inpaint=False)
        px1 = max(0, min(mw - 1, int(round(x1 * mw))))
        py1 = max(0, min(mh - 1, int(round(y1 * mh))))
        px2 = max(px1 + 1, min(mw, int(round(x2 * mw))))
        py2 = max(py1 + 1, min(mh, int(round(y2 * mh))))
        fp_area = float(max(1, (px2 - px1) * (py2 - py1)))
        overlap_px = float(active_bin[py1:py2, px1:px2].sum().item())
        overlap_ratio = overlap_px / min(fp_area, max(1.0, float(active_bin.sum().item())))

        ax, ay = migrate_box_to_anchor_xy(box_data)
        acx = max(0, min(mw - 1, int(round(ax * mw))))
        acy = max(0, min(mh - 1, int(round(ay * mh))))
        anchor_hit = bool(active_bin[acy, acx].item())

        if (not anchor_hit) and overlap_ratio < float(min_presence_overlap):
            return True, f"empty_slot_overlap({overlap_ratio:.4f})"

    return False, "present"


# ==========================================================================
# 1. BUCKET CLASSIFICATION & SHARED LORA/CONDITIONING UTILITIES
# ==========================================================================

def is_unet_architecture(family_key, spec=None) -> bool:
    fk = str(family_key or "").strip().lower()
    if fk in UNET_FAMILY_KEYS:
        return True
    if any(fk.startswith(p) for p in ("sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors", "animatediff_sd")):
        return True
    if fk:
        return False
    if spec is not None:
        return int(getattr(spec, "latent_channels", 4) or 4) == 4 and getattr(spec, "flowmatch_shift", None) is None
    return True


def is_distilled_model(family_key, spec=None) -> bool:
    return is_distilled_family(family_key, spec)


def classify_model_regional_bucket(family_key, spec=None) -> dict:
    return get_regional_bucket_info(family_key, spec)


def get_niche_dit_regional_profile(cast_count: int = 2) -> dict:
    """
    Returns gentle, global-first regional parameters for Bucket 7 ('dit_niche_soft')
    oddball/niche DiT families (Anima, ERNIE Image, MOSS Image, PixArt-Sigma, NetaYume):
      - High global environment bleed floor (0.60 solo/duo, 0.68 on 3+ cast) for scene continuity.
      - Reduced regional conditioning strength (0.55 solo/duo, 0.42 on 3+ cast) and early cutoff
        (0.32 / 0.25) so global cohesion dominates after coarse placement.
      - Wide cosine mask feathering (`soft_feather_mode=True`) and disabled hard vertical
        multi-box splitting (`disable_hard_vertical_split=True`) to prevent vertical splices
        on 3-4 character wide scenes.
      - Gentler V8 inpaint denoise/dilation/feather ceilings when Character LoRAs require V8.
    """
    n_cast = max(1, int(cast_count or 1))
    is_wide_cast = n_cast >= 3
    return {
        "strategy": REGIONAL_STRATEGY_DIT_NICHE_SOFT,
        "global_env_bleed_floor": 0.68 if is_wide_cast else 0.60,
        "regional_end_percent": 0.25 if is_wide_cast else 0.32,
        "regional_mask_strength": 0.42 if is_wide_cast else 0.55,
        "early_cast_anchor_strength": 0.80 if is_wide_cast else 0.70,
        "soft_feather_mode": True,
        "disable_hard_vertical_split": True,
        "v8_regional_denoise_min": 0.48,
        "v8_regional_denoise_max": 0.62,
        "v8_regional_denoise_default": 0.58,
        "v8_seg_dilation_min": 12,
        "v8_seg_dilation_max": 20,
        "v8_seg_feather_min": 24,
        "v8_bbox_feather_frac": 0.28,
    }


def find_actual_lora_path(lora_name):
    if not lora_name or lora_name == "None":
        return None
    full_path = folder_paths.get_full_path("loras", lora_name)
    if full_path and os.path.exists(full_path):
        return full_path
    norm_name = str(lora_name).replace("/", os.sep).replace("\\", os.sep)
    full_path = folder_paths.get_full_path("loras", norm_name)
    if full_path and os.path.exists(full_path):
        return full_path
    base_name = os.path.basename(norm_name)
    full_path = folder_paths.get_full_path("loras", base_name)
    if full_path and os.path.exists(full_path):
        return full_path
    try:
        roots = list(folder_paths.get_folder_paths("loras"))
    except Exception:
        roots = []
    for root in roots:
        if not root or not os.path.exists(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                if os.path.normcase(fn) == os.path.normcase(base_name):
                    return os.path.join(dirpath, fn)
    return None


def extract_reference_latents(cond_payload) -> list:
    if not cond_payload:
        return []
    collected, seen_ids = [], set()
    for entry in cond_payload:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2 and isinstance(entry[1], dict):
            refs = entry[1].get("reference_latents")
            if isinstance(refs, (list, tuple)):
                for r in refs:
                    if id(r) not in seen_ids:
                        seen_ids.add(id(r))
                        collected.append(r)
            elif refs is not None and id(refs) not in seen_ids:
                seen_ids.add(id(refs))
                collected.append(refs)
    return collected


def extract_reference_latents_meta(cond_payload) -> list:
    """Extracts per-reference metadata dicts ('reference_latents_meta') aligned with extract_reference_latents."""
    if not cond_payload:
        return []
    collected_meta = []
    seen_ref_ids = set()
    for entry in cond_payload:
        if not (isinstance(entry, (list, tuple)) and len(entry) >= 2 and isinstance(entry[1], dict)):
            continue
        d = entry[1]
        refs = d.get("reference_latents")
        metas = d.get("reference_latents_meta")
        if not isinstance(refs, (list, tuple)):
            refs = [refs] if refs is not None else []
        meta_list = list(metas) if isinstance(metas, (list, tuple)) else []
        for idx, r in enumerate(refs):
            if id(r) in seen_ref_ids:
                continue
            seen_ref_ids.add(id(r))
            if idx < len(meta_list) and isinstance(meta_list[idx], dict):
                collected_meta.append(dict(meta_list[idx]))
            else:
                collected_meta.append({
                    "slot_index": 0,
                    "start_step": float(d.get("start_percent", 0.0) or 0.0),
                    "end_step": float(d.get("end_percent", 1.0) if d.get("end_percent") is not None else 1.0),
                })
    return collected_meta


def _attach_reference_latents_windowed(cond_payload, ref_latents: list, meta_list: list):
    updated = []
    for entry in cond_payload:
        if not (isinstance(entry, (list, tuple)) and len(entry) >= 1):
            updated.append(entry)
            continue
        t = entry[0]
        d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
        orig_s = max(0.0, min(1.0, float(d.get("start_percent", 0.0) or 0.0)))
        orig_e = max(orig_s, min(1.0, float(d.get("end_percent", 1.0) if d.get("end_percent") is not None else 1.0)))
        pts = {round(orig_s, 6), round(orig_e, 6)}
        for m in meta_list:
            if not isinstance(m, dict):
                continue
            ms = max(orig_s, min(orig_e, float(m.get("start_step", 0.0) or 0.0)))
            me = max(ms, min(orig_e, float(m.get("end_step", 1.0) if m.get("end_step") is not None else 1.0)))
            pts.add(round(ms, 6))
            pts.add(round(me, 6))
        sorted_pts = sorted(pts)
        for i in range(len(sorted_pts) - 1):
            seg_s, seg_e = sorted_pts[i], sorted_pts[i + 1]
            if (seg_e - seg_s) <= 1e-5:
                continue
            mid = 0.5 * (seg_s + seg_e)
            seg_refs, seg_meta = [], []
            for r, m in zip(ref_latents, meta_list):
                ms = float(m.get("start_step", 0.0) or 0.0) if isinstance(m, dict) else 0.0
                me = float(m.get("end_step", 1.0) if (isinstance(m, dict) and m.get("end_step") is not None) else 1.0)
                if ms - 1e-6 <= mid <= me + 1e-6:
                    seg_refs.append(r)
                    seg_meta.append(dict(m) if isinstance(m, dict) else {})
            nd = dict(d)
            nd["start_percent"] = seg_s
            nd["end_percent"] = seg_e
            if seg_refs:
                existing = list(nd.get("reference_latents", [])) if isinstance(nd.get("reference_latents"), (list, tuple)) else []
                existing_ids = {id(x) for x in existing}
                for r in seg_refs:
                    if id(r) not in existing_ids:
                        existing.append(r)
                        existing_ids.add(id(r))
                nd["reference_latents"] = existing
                nd["reference_latents_meta"] = seg_meta
                nd.pop("ssg_ref_window_empty", None)
            else:
                nd.pop("reference_latents", None)
                nd["reference_latents_meta"] = []
                nd["ssg_ref_window_empty"] = True
            updated.append([t, nd])
    return updated if updated else cond_payload


def attach_reference_latents(cond_payload, ref_latents: list, ref_meta: list = None):
    if not cond_payload or not ref_latents:
        return cond_payload

    meta_list = list(ref_meta) if isinstance(ref_meta, (list, tuple)) and len(ref_meta) == len(ref_latents) else None
    has_step_clamps = bool(
        meta_list and any(
            isinstance(m, dict) and (
                float(m.get("start_step", 0.0) or 0.0) > 1e-4
                or float(m.get("end_step", 1.0) if m.get("end_step") is not None else 1.0) < 0.9999
            )
            for m in meta_list
        )
    )
    already_windowed = any(
        isinstance(e, (list, tuple)) and len(e) >= 2 and isinstance(e[1], dict)
        and ("ssg_ref_window_empty" in e[1] or "reference_latents_meta" in e[1])
        for e in cond_payload
    )

    if has_step_clamps and not already_windowed:
        return _attach_reference_latents_windowed(cond_payload, ref_latents, meta_list)

    updated = []
    for entry in cond_payload:
        if isinstance(entry, (list, tuple)) and len(entry) >= 1:
            t = entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            if d.get("ssg_ref_window_empty"):
                updated.append([t, d])
                continue
            existing = list(d.get("reference_latents", [])) if isinstance(d.get("reference_latents"), (list, tuple)) else []
            existing_ids = {id(x) for x in existing}
            existing_meta = list(d.get("reference_latents_meta", [])) if isinstance(d.get("reference_latents_meta"), (list, tuple)) else []
            for idx, r in enumerate(ref_latents):
                if id(r) not in existing_ids:
                    existing.append(r)
                    existing_ids.add(id(r))
                    if meta_list is not None and idx < len(meta_list):
                        existing_meta.append(dict(meta_list[idx]))
            d["reference_latents"] = existing
            if existing_meta:
                d["reference_latents_meta"] = existing_meta
            updated.append([t, d])
        else:
            updated.append(entry)
    return updated


def apply_embedded_guidance(cond_payload, emb_guidance: float):
    if emb_guidance <= 0.0 or cond_payload is None:
        return cond_payload
    try:
        import node_helpers
        return node_helpers.conditioning_set_values(cond_payload, {"guidance": emb_guidance})
    except Exception:
        return [
            [e[0], {**(dict(e[1]) if len(e) > 1 and isinstance(e[1], dict) else {}), "guidance": emb_guidance}]
            for e in cond_payload
        ]


def safe_cleanup_patched_model(patched_model):
    """Safely unpatches/ejects a cloned ModelPatcher without leaking AIMDO/DynamicVRAM buffers."""
    if patched_model is None:
        return
    try:
        is_dyn = bool(hasattr(patched_model, "is_dynamic") and patched_model.is_dynamic())
    except Exception:
        is_dyn = False

    if hasattr(patched_model, "eject_model"):
        try:
            patched_model.eject_model()
        except Exception:
            pass
    if hasattr(patched_model, "restore_hook_patches"):
        try:
            patched_model.restore_hook_patches()
        except Exception:
            pass
    if hasattr(patched_model, "unpatch_model"):
        try:
            if is_dyn:
                patched_model.unpatch_model(unpatch_weights=False)
            else:
                patched_model.unpatch_model()
        except TypeError:
            try:
                patched_model.unpatch_model()
            except Exception:
                pass
        except Exception:
            pass


def encode_with_isolated_clip_lora(base_clip, text: str, lora_sd=None, clip_weight: float = 0.0):
    """Encodes text on an isolated CLIP clone patched strictly with lora_sd, then cleans up."""
    if base_clip is None:
        return None
    if lora_sd is None or abs(float(clip_weight or 0.0)) <= 1e-6:
        return list(encode_text_safe(base_clip, text))

    isolated_clip = None
    try:
        _, isolated_clip = comfy.sd.load_lora_for_models(None, base_clip, lora_sd, 0.0, float(clip_weight))
        return list(encode_text_safe(isolated_clip if isolated_clip is not None else base_clip, text))
    except Exception as e:
        print(f"{AW_BLUE}[SSG Regional Engine Warning]{AW_RESET} Isolated CLIP LoRA encode fallback: {e}")
        return list(encode_text_safe(base_clip, text))
    finally:
        if isolated_clip is not None:
            patcher = getattr(isolated_clip, "patcher", None)
            if patcher is not None:
                safe_cleanup_patched_model(patcher)
            del isolated_clip


# ==========================================================================
# 2. FULL-BODY FOOTPRINT MASK & SUBJECT POSTURE BUILDERS
# ==========================================================================

def resolve_full_body_footprint(box_data: dict, for_dit_inpaint: bool = False) -> tuple:
    """
    Derives a character's normalized full-body spatial footprint [x1, y1, x2, y2]
    from its chest pin `anchor_xy` + depth `plane` (FG/MG/BG) + `stature_scale`,
    falling back to valid explicit `coords` only when `anchor_xy` is absent.
    When `for_dit_inpaint=True`, applies a modest outward margin pad so DiT
    Character LoRA inpaint passes have limb, hand, and hair headroom inside `noise_mask`.
    """
    if not isinstance(box_data, dict):
        x1, y1, x2, y2 = (0.28, 0.12, 0.72, 0.94)
        if for_dit_inpaint:
            x1, y1, x2, y2 = max(0.0, x1 - 0.05), max(0.0, y1 - 0.04), min(1.0, x2 + 0.05), min(1.0, y2 + 0.04)
        return (round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4))

    plane = str(box_data.get("plane") or box_data.get("depth") or "FG").upper().strip()
    try:
        scale = float(box_data.get("stature_scale", 1.0) or 1.0)
    except Exception:
        scale = 1.0

    raw_anchor = box_data.get("anchor_xy")
    has_explicit_anchor = False
    if isinstance(raw_anchor, (list, tuple)) and len(raw_anchor) >= 2:
        try:
            ax, ay = float(raw_anchor[0]), float(raw_anchor[1])
            if math.isfinite(ax) and math.isfinite(ay):
                has_explicit_anchor = True
        except Exception:
            has_explicit_anchor = False

    if has_explicit_anchor:
        anchor_xy = migrate_box_to_anchor_xy(box_data)
        fp = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=scale)
        x1, y1, x2, y2 = float(fp[0]), float(fp[1]), float(fp[2]), float(fp[3])
    else:
        raw_coords = box_data.get("coords")
        valid_coords = None
        if isinstance(raw_coords, (list, tuple)) and len(raw_coords) >= 4:
            try:
                cx1, cy1, cx2, cy2 = [float(v) for v in raw_coords[:4]]
                if all(math.isfinite(v) for v in (cx1, cy1, cx2, cy2)):
                    cx1, cx2 = max(0.0, min(cx1, cx2)), min(1.0, max(cx1, cx2))
                    cy1, cy2 = max(0.0, min(cy1, cy2)), min(1.0, max(cy1, cy2))
                    if (cx2 - cx1) >= 0.05 and (cy2 - cy1) >= 0.05:
                        valid_coords = (cx1, cy1, cx2, cy2)
            except Exception:
                valid_coords = None
        if valid_coords is not None:
            x1, y1, x2, y2 = valid_coords
        else:
            anchor_xy = migrate_box_to_anchor_xy(box_data)
            fp = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=scale)
            x1, y1, x2, y2 = float(fp[0]), float(fp[1]), float(fp[2]), float(fp[3])

    x1, x2 = max(0.0, min(x1, x2)), min(1.0, max(x1, x2))
    y1, y2 = max(0.0, min(y1, y2)), min(1.0, max(y1, y2))
    if for_dit_inpaint:
        bw = max(0.05, x2 - x1)
        bh = max(0.05, y2 - y1)
        pad_x = max(0.03, min(0.08, bw * 0.12))
        # Tight upper-bounds sky trim (~8-12px on 1024px) so fallback DiT boxes never bleed into blank upper sky
        pad_y_top = max(0.008, min(0.012, bh * 0.015))
        pad_y_bot = max(0.02, min(0.06, bh * 0.05))
        x1 = max(0.0, x1 - pad_x)
        x2 = min(1.0, x2 + pad_x)
        y1 = max(0.0, y1 - pad_y_top)
        y2 = min(1.0, y2 + pad_y_bot)
    if (x2 - x1) < 0.05:
        x2 = min(1.0, x1 + 0.05)
        x1 = max(0.0, x2 - 0.05)
    if (y2 - y1) < 0.05:
        y2 = min(1.0, y1 + 0.05)
        y1 = max(0.0, y2 - 0.05)
    return (round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4))


def create_full_body_footprint_mask(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    height: int,
    width: int,
    feather_px: int = 24,
    final_w: int = 1024,
    final_h: int = 1024,
    inverted: bool = False,
    feather_frac: float = None,
) -> torch.Tensor:
    """
    Renders a smooth cosine-feathered full-body spatial mask [1, height, width]
    covering [x1, y1, x2, y2] with border-aware feathering (keeps heads, arms, and
    legs solid inside the footprint with zero hard rectangular seams).
    """
    h = max(4, int(height))
    w = max(4, int(width))
    x1, x2 = max(0.0, min(float(x1), float(x2))), min(1.0, max(float(x1), float(x2)))
    y1, y2 = max(0.0, min(float(y1), float(y2))), min(1.0, max(float(y1), float(y2)))
    bw = max(0.08, x2 - x1)
    bh = max(0.12, y2 - y1)

    if feather_frac is not None:
        frac = max(0.04, min(0.30, float(feather_frac)))
        x_fth = max(0.03, min(0.14, bw * frac))
        y_fth = max(0.03, min(0.12, bh * frac))
    else:
        f_px = max(12.0, float(feather_px if feather_px is not None else 24))
        x_fth = max(0.035, min(0.14, max(bw * 0.16, f_px / float(max(64, final_w)))))
        y_fth = max(0.035, min(0.12, max(bh * 0.12, f_px / float(max(64, final_h)))))

    ys = torch.linspace(0.0, 1.0, steps=h, dtype=torch.float32)
    xs = torch.linspace(0.0, 1.0, steps=w, dtype=torch.float32)

    if x1 <= 0.005:
        x_in = torch.ones_like(xs)
    else:
        x_in = torch.clamp((xs - max(0.0, x1 - x_fth * 0.35)) / max(1e-4, x_fth), 0.0, 1.0)
    if x2 >= 0.995:
        x_out = torch.ones_like(xs)
    else:
        x_out = torch.clamp((min(1.0, x2 + x_fth * 0.35) - xs) / max(1e-4, x_fth), 0.0, 1.0)

    if y1 <= 0.005:
        y_in = torch.ones_like(ys)
    else:
        y_in = torch.clamp((ys - max(0.0, y1 - y_fth * 0.35)) / max(1e-4, y_fth), 0.0, 1.0)
    if y2 >= 0.995:
        y_out = torch.ones_like(ys)
    else:
        y_out = torch.clamp((min(1.0, y2 + y_fth * 0.35) - ys) / max(1e-4, y_fth), 0.0, 1.0)

    x_prof = 0.5 - 0.5 * torch.cos(math.pi * torch.minimum(x_in, x_out))
    y_prof = 0.5 - 0.5 * torch.cos(math.pi * torch.minimum(y_in, y_out))
    mask = (y_prof[:, None] * x_prof[None, :]).unsqueeze(0).clamp(0.0, 1.0)
    if inverted:
        mask = (1.0 - mask).clamp(0.0, 1.0)
    return mask


def build_full_body_footprint_mask(box_data, all_boxes, width, height, feather=24):
    """Smooth cosine-feathered full-body spatial footprint mask [1, H, W] with Z-index priority."""
    x1, y1, x2, y2 = resolve_full_body_footprint(box_data)
    my_z = int(box_data.get("z_index", 1)) if isinstance(box_data, dict) else 1
    my_id = int(box_data.get("id", 0)) if isinstance(box_data, dict) else 0
    fth = max(18, int(feather or 24))
    inverted = bool(box_data.get("inverted", False)) if isinstance(box_data, dict) else False

    mask = create_full_body_footprint_mask(
        x1, y1, x2, y2,
        height=height, width=width,
        feather_px=fth, final_w=width, final_h=height,
        inverted=inverted,
    )
    if isinstance(all_boxes, (list, tuple)) and len(all_boxes) > 1:
        higher_union = torch.zeros_like(mask)
        has_higher = False
        for peer in all_boxes:
            if not isinstance(peer, dict) or int(peer.get("id", 0)) == my_id:
                continue
            if int(peer.get("z_index", 1)) > my_z:
                px1, py1, px2, py2 = resolve_full_body_footprint(peer)
                peer_mask = create_full_body_footprint_mask(
                    px1, py1, px2, py2,
                    height=height, width=width,
                    feather_px=fth, final_w=width, final_h=height,
                    inverted=bool(peer.get("inverted", False)),
                )
                higher_union = torch.clamp(higher_union + peer_mask, 0.0, 1.0)
                has_higher = True
        if has_higher:
            subtracted = (mask - higher_union).clamp(0.0, 1.0)
            if subtracted.sum() > max(64.0, mask.sum() * 0.08):
                mask = subtracted
    return mask


def build_soft_radial_fallback_mask(box_data, all_boxes, width, height, feather=24):
    """Backward-compatible alias emitting a smooth cosine-feathered full-body footprint mask [1, H, W]."""
    return build_full_body_footprint_mask(box_data, all_boxes, width=width, height=height, feather=feather)


_SINGLE_COUNT_TAG_RE = re.compile(
    r"^\(*\s*(?:1[\s_]*girl|1[\s_]*boy|solo)(?:\s*:\s*[0-9.]+)?\s*\)*$",
    re.IGNORECASE,
)


def strip_single_subject_count_tokens(text: str) -> str:
    """
    Removes standalone single-subject / solo Danbooru count tags ('1girl', '1boy', 'solo',
    including weighted/parenthesized variants) from a regional box prompt so multi-cast UNet
    regional boxes never double-count against a global '2girls'/'3girls' conditioning anchor.
    """
    raw = str(text or "").strip(" ,")
    if not raw:
        return ""
    kept = []
    for seg in raw.split(","):
        tok = seg.strip()
        if not tok:
            continue
        if _SINGLE_COUNT_TAG_RE.match(tok):
            continue
        cleaned_tok = re.sub(
            r"^(?:\(*\s*(?:1[\s_]*girl|1[\s_]*boy|solo)(?:\s*:\s*[0-9.]+)?\s*\)*\s+)+",
            "",
            tok,
            flags=re.IGNORECASE,
        ).strip()
        cleaned_tok = re.sub(
            r"(?<![\w-])(?:1_?girl|1_?boy)(?![\w-])",
            "",
            cleaned_tok,
            flags=re.IGNORECASE,
        )
        cleaned_tok = re.sub(r"\s{2,}", " ", cleaned_tok).strip(" ,")
        if cleaned_tok:
            kept.append(cleaned_tok)
    return ", ".join(kept)


def ensure_pass0_subject_posture_lead(
    box_prompt: str,
    box_data: dict = None,
    is_multi_cast: bool = False,
    strip_single_count: bool = False,
) -> str:
    """
    Prepares the subject lead for a regional box prompt:
      - When `is_multi_cast` or `strip_single_count` is True (UNet multi-cast regional
        conditioning), does NOT prepend `1girl`/`1boy` and strips standalone single-subject
        / solo count tokens (`1girl`, `1boy`, `solo`) so each regional box leads directly
        with that character's identity, hair, outfit, and action tags while the global
        conditioning layer carries the total cast count (`2girls`, `3girls`, etc.).
      - Otherwise (single-subject runs and DiT flows), ensures a minimal subject anchor
        (`1girl`/`1boy`) exists without prepending static posture tokens ('standing',
        'seated', 'kneeling', 'lying', 'full body') that override dynamic pose verbs.
    """
    raw = str(box_prompt or "").strip(" ,")
    if not raw:
        return raw
    if is_multi_cast or strip_single_count:
        return strip_single_subject_count_tokens(raw)
    low = raw.lower()
    has_subject_anchor = bool(re.search(
        r"\b(?:1girl|1boy|girl|boy|young\s+woman|young\s+man|woman|man|female|male|character|person|figure)\b",
        low,
    ))
    if has_subject_anchor:
        return raw
    gender = str((box_data or {}).get("gender") or "").strip().lower()
    subj_tok = "1boy" if gender == "male" else "1girl"
    return f"{subj_tok}, {raw}"


def _resolve_box_lora_payload(box_id: int, unified_slots: dict, regional_lora_map: dict):
    if isinstance(unified_slots, dict):
        slot_info = unified_slots.get(f"slot_{box_id}")
        if isinstance(slot_info, dict) and slot_info.get("lora"):
            return slot_info["lora"]
    if isinstance(regional_lora_map, dict):
        return regional_lora_map.get(box_id) or regional_lora_map.get(str(box_id))
    return None


def _build_normalized_box_masks(
    valid_boxes,
    regional_masks,
    target_h: int,
    target_w: int,
    final_w: int,
    final_h: int,
    add_floor_span: bool = False,
    soft_feather_mode: bool = False,
    disable_hard_vertical_split: bool = False,
):
    """
    Derives full-body spatial footprints [x1, y1, x2, y2] from each box's chest-pin
    `anchor_xy` + `plane` + `stature_scale` (falling back to valid explicit `coords`
    only when `anchor_xy` is absent), renders smooth cosine-feathered full-body masks,
    applies z_index foreground priority subtraction, and renormalizes overlaps.
    When `soft_feather_mode=True` and `disable_hard_vertical_split=True` (Bucket 7
    oddball/niche DiT soft mode), uses wide cosine feathering and skips harsh horizontal
    midpoint slicing so 3-4 character wide scenes blend smoothly without vertical splices.
    """
    is_crowded_cast = len(valid_boxes) >= 3
    resolved = []
    for b_idx, box_data in enumerate(valid_boxes):
        box_id = int(box_data.get("id", b_idx + 1))
        x1, y1, x2, y2 = resolve_full_body_footprint(box_data)
        raw_feather = int(box_data.get("feather", 24) or 24)
        if soft_feather_mode:
            # Wide cosine feathering for oddball/niche DiTs: avoids hard rectangular / vertical seams
            feather_px = max(44, raw_feather)
            eff_feather_frac = 0.26
        elif is_crowded_cast:
            # Tighten inter-slot mask separation on 3- and 4-cast layouts so adjacent bodies don't swallow each other
            feather_px = max(8, min(raw_feather, 14 if len(valid_boxes) == 3 else 10))
            eff_feather_frac = 0.08 if len(valid_boxes) == 3 else 0.06
        else:
            feather_px = max(18, raw_feather)
            eff_feather_frac = None
        inverted = bool(box_data.get("inverted", False))

        eff_y1 = min(y1, 0.08) if add_floor_span else y1
        eff_y2 = max(y2, 0.94) if add_floor_span else y2

        active_mask = create_full_body_footprint_mask(
            x1, eff_y1, x2, eff_y2,
            height=target_h,
            width=target_w,
            feather_px=feather_px,
            final_w=final_w,
            final_h=final_h,
            inverted=inverted,
            feather_frac=eff_feather_frac,
        )

        active_mask = active_mask.clamp(0.0, 1.0)
        if active_mask.sum() < 1e-4:
            continue
        resolved.append({
            "box_id": box_id,
            "box_data": box_data,
            "z_index": int(box_data.get("z_index", 1)),
            "coords": (x1, eff_y1, x2, eff_y2),
            "mask": active_mask,
        })

    if len(resolved) > 1:
        # 1. Foreground z_index priority subtraction (order-invariant via pre-subtraction snapshot)
        raw_masks = [s["mask"].clone() for s in resolved]
        for i, spec_i in enumerate(resolved):
            my_z = spec_i["z_index"]
            higher_union = None
            for j, spec_j in enumerate(resolved):
                if j != i and spec_j["z_index"] > my_z:
                    if higher_union is None:
                        higher_union = raw_masks[j].clone()
                    else:
                        higher_union = torch.clamp(higher_union + raw_masks[j], 0.0, 1.0)
            if higher_union is not None:
                subtracted = (spec_i["mask"] - higher_union).clamp(0.0, 1.0)
                if subtracted.sum() > max(1e-3, spec_i["mask"].sum() * 0.08):
                    spec_i["mask"] = subtracted

        # 1b. Multi-cast (2+ cast) competitive inter-slot separation: prevent horizontal overlap halos
        # from swallowing adjacent cast members or collapsing 2-cast layouts into a centered 1girl.
        # Skipped when `disable_hard_vertical_split=True` (Bucket 7 niche DiTs) to prevent vertical splices.
        if len(resolved) >= 2 and not disable_hard_vertical_split:
            xs_grid = torch.linspace(0.0, 1.0, steps=target_w, dtype=torch.float32).view(1, 1, target_w)
            centers = [0.5 * (s["coords"][0] + s["coords"][2]) for s in resolved]
            for i, spec_i in enumerate(resolved):
                ci = centers[i]
                sep_gate = torch.ones((1, 1, target_w), dtype=torch.float32)
                for j, spec_j in enumerate(resolved):
                    if j == i:
                        continue
                    cj = centers[j]
                    if abs(cj - ci) < 1e-3:
                        continue
                    mid_x = 0.5 * (ci + cj)
                    margin = max(0.012, min(0.03, abs(cj - ci) * 0.08))
                    if ci < cj:
                        gate = torch.clamp((mid_x + margin - xs_grid) / max(1e-4, 2.0 * margin), 0.0, 1.0)
                    else:
                        gate = torch.clamp((xs_grid - (mid_x - margin)) / max(1e-4, 2.0 * margin), 0.0, 1.0)
                    sep_gate = torch.minimum(sep_gate, gate)
                tightened = (spec_i["mask"] * sep_gate).clamp(0.0, 1.0)
                if tightened.sum() > max(1e-3, spec_i["mask"].sum() * 0.15):
                    spec_i["mask"] = tightened

        # 2. Overlap renormalization across remaining same-plane / partial overlaps
        stacked = torch.cat([s["mask"] for s in resolved], dim=0)
        total_w = stacked.sum(dim=0, keepdim=True).clamp(min=1e-5)
        over_mask = (total_w > 1.0).float()
        for spec_i in resolved:
            soft_norm = spec_i["mask"] * (1.0 - over_mask) + (spec_i["mask"] / total_w) * over_mask
            if soft_norm.sum() > 1e-4:
                spec_i["mask"] = soft_norm.clamp(0.0, 1.0)
    return resolved


# ==========================================================================
# 3. BUCKETS 1-3: NATIVE SINGLE-PASS UNET REGIONAL + COMFY.HOOKS LORA ISOLATION
# ==========================================================================

def _load_box_lora_hook(
    box_id: int,
    lora_payload,
    cond_area_mode: str = "default",
    regional_lora_count: int = 1,
    model_family: str = None,
):
    """Loads a box's Character LoRA and wraps it in a native comfy.hooks HookGroup."""
    if not isinstance(lora_payload, dict):
        return None, None, 0.0, 0.0, None
    lora_filename = lora_payload.get("file") or lora_payload.get("name")
    m_weight = float(lora_payload.get("model_weight", 1.0))
    c_weight = float(lora_payload.get("clip_weight", 1.0))
    m_weight, c_weight, _ = cap_regional_lora_weights(
        m_weight,
        c_weight,
        regional_lora_count,
        entry=lora_payload,
        name=str(lora_filename or ""),
        model_family=model_family,
    )
    if abs(m_weight) <= 1e-6 and abs(c_weight) <= 1e-6:
        return None, None, 0.0, 0.0, lora_filename
    lora_path = find_actual_lora_path(lora_filename)
    if not lora_path or not os.path.exists(lora_path):
        return None, None, 0.0, 0.0, lora_filename
    try:
        lora_sd = comfy.lora_convert.convert_lora(comfy.utils.load_torch_file(lora_path, safe_load=True))
        hook_group = comfy.hooks.create_hook_lora(
            lora=lora_sd, strength_model=m_weight, strength_clip=c_weight,
        )
        print(
            f"{AW_BLUE}[SSG Native Hooks]{AW_RESET} Box [{box_id}]: Attached native comfy.hooks LoRA "
            f"'{lora_filename}' (M:{m_weight:.2f}, C:{c_weight:.2f}, area={cond_area_mode})."
        )
        return hook_group, lora_sd, m_weight, c_weight, lora_filename
    except Exception as e:
        print(f"{AW_BLUE}[SSG Native Hooks Warning]{AW_RESET} Box [{box_id}] LoRA hook failed: {e}")
        return None, None, 0.0, 0.0, lora_filename


def _renormalize_box_masks(active_box_specs):
    if len(active_box_specs) <= 1:
        return
    stacked = torch.cat([s["mask"] for s in active_box_specs], dim=0)
    total_w = stacked.sum(dim=0, keepdim=True).clamp(min=1e-5)
    over_mask = (total_w > 1.0).float()
    for spec_i in active_box_specs:
        soft_norm = spec_i["mask"] * (1.0 - over_mask) + (spec_i["mask"] / total_w) * over_mask
        if soft_norm.sum() > 1e-4:
            spec_i["mask"] = soft_norm.clamp(0.0, 1.0)


def _bridge_multi_cast_char_union(char_union: torch.Tensor, latent_w: int, latent_h: int) -> torch.Tensor:
    """
    Smoothly bridges narrow vertical gaps between adjacent character chest-pin masks using
    1D horizontal morphological closing followed by separable smoothing. Prevents global_mask
    from spiking to 1.0 in a narrow vertical divider channel between cast members while
    allowing outer/top/bottom background areas to smoothly reach 1.0.
    """
    raw_u = char_union.clamp(0.0, 1.0)
    if latent_w < 8 or latent_h < 8:
        return raw_u
    u4 = raw_u.unsqueeze(0)  # [1, 1, H, W]
    rx = max(2, min(latent_w // 3, int(round(latent_w * 0.16))))
    kx = 2 * rx + 1
    dilated = F.max_pool2d(
        F.pad(u4, (rx, rx, 0, 0), mode="constant", value=0.0),
        kernel_size=(1, kx),
        stride=1,
    )
    closed = -F.max_pool2d(
        F.pad(-dilated, (rx, rx, 0, 0), mode="constant", value=0.0),
        kernel_size=(1, kx),
        stride=1,
    )
    bridged = torch.maximum(u4, closed * 0.78)
    sx = max(1, min(latent_w // 4, int(round(latent_w * 0.06))))
    sy = max(1, min(latent_h // 4, int(round(latent_h * 0.04))))
    smooth = bridged
    for _ in range(2):
        smooth = F.avg_pool2d(
            F.pad(smooth, (sx, sx, 0, 0), mode="replicate"),
            kernel_size=(1, 2 * sx + 1),
            stride=1,
        )
        smooth = F.avg_pool2d(
            F.pad(smooth, (0, 0, sy, sy), mode="replicate"),
            kernel_size=(2 * sy + 1, 1),
            stride=1,
        )
    return torch.maximum(raw_u, smooth.squeeze(0)).clamp(0.0, 1.0)


def compose_unet_spatial_conditioning(
    base_pos,
    regional_masks,
    telemetry,
    clip_model,
    final_w: int,
    final_h: int,
    spatial_compression: int = 8,
    clean_global_style: str = "",
    prompts_override=None,
    attach_lora_hooks: bool = False,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
    set_area_to_bounds: bool = False,
    global_env_bleed_floor: float = 0.40,
    add_floor_span: bool = False,
    regional_end_percent: float = 0.65,
    include_early_cast_anchor: bool = True,
    strip_single_count_on_multicast: bool = True,
    model_family: str = None,
    regional_mask_strength: float = 1.0,
    soft_feather_mode: bool = False,
    disable_hard_vertical_split: bool = False,
    preserve_global_floor: bool = False,
    early_cast_anchor_strength_override: float = None,
):
    """Single-pass ComfyUI regional CONDITIONING + native comfy.hooks LoRA isolation (Buckets 1-3)."""
    eff_end_pct = max(0.05, min(1.0, float(regional_end_percent if regional_end_percent is not None else 0.65)))
    eff_reg_strength = max(0.10, min(1.0, float(regional_mask_strength if regional_mask_strength is not None else 1.0)))
    hook_meta = {
        "hooked_box_ids": [], "hooked_loras": [],
        "active_box_count": 0, "set_area_to_bounds": bool(set_area_to_bounds),
        "add_floor_span": bool(add_floor_span),
        "global_env_bleed_floor": float(global_env_bleed_floor),
        "regional_end_percent": eff_end_pct,
        "regional_mask_strength": eff_reg_strength,
        "soft_feather_mode": bool(soft_feather_mode),
        "disable_hard_vertical_split": bool(disable_hard_vertical_split),
        "center_gutter_bridged": False,
        "early_cast_anchor_active": False,
    }
    if not telemetry or not isinstance(telemetry, dict):
        return [entry for entry in base_pos], hook_meta

    regional_prompts = telemetry.get("regional_prompts", {})
    regional_boxes = telemetry.get("regional_boxes", [])
    valid_boxes = [b for b in regional_boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]
    if not valid_boxes:
        return [entry for entry in base_pos], hook_meta

    if unified_slots is None:
        unified_slots = telemetry.get("unified_slots", {})
    if regional_lora_map is None:
        regional_lora_map = telemetry.get("regional_lora_map", {})

    incoming_ref_latents = extract_reference_latents(base_pos)
    incoming_ref_meta = extract_reference_latents_meta(base_pos)
    latent_h = max(8, int(final_h) // max(1, int(spatial_compression)))
    latent_w = max(8, int(final_w) // max(1, int(spatial_compression)))

    mask_specs = _build_normalized_box_masks(
        valid_boxes,
        regional_masks,
        latent_h,
        latent_w,
        final_w,
        final_h,
        add_floor_span=bool(add_floor_span),
        soft_feather_mode=bool(soft_feather_mode),
        disable_hard_vertical_split=bool(disable_hard_vertical_split),
    )
    active_box_specs = []
    for spec_i in mask_specs:
        box_id, box_data = spec_i["box_id"], spec_i["box_data"]
        slot_info = unified_slots.get(f"slot_{box_id}", {}) if isinstance(unified_slots, dict) else {}
        if isinstance(prompts_override, dict):
            box_prompt = prompts_override.get(box_id) or prompts_override.get(str(box_id))
        else:
            box_prompt = (
                slot_info.get("prompt") or regional_prompts.get(box_id) or regional_prompts.get(str(box_id))
                or box_data.get("prompt") or box_data.get("compiled_prompt")
            )
        if not box_prompt or not str(box_prompt).strip():
            continue
        lora_payload = _resolve_box_lora_payload(box_id, unified_slots, regional_lora_map) if attach_lora_hooks else None
        spec_i["prompt"] = str(box_prompt).strip()
        spec_i["lora_payload"] = lora_payload
        active_box_specs.append(spec_i)

    if not active_box_specs:
        out_pos = [entry for entry in base_pos]
        return (attach_reference_latents(out_pos, incoming_ref_latents, ref_meta=incoming_ref_meta or None) if incoming_ref_latents else out_pos), hook_meta

    is_multi_cast = len(active_box_specs) >= 2
    for spec_i in active_box_specs:
        box_prompt = spec_i["prompt"]
        box_data = spec_i["box_data"]
        lora_payload = spec_i["lora_payload"]
        if is_multi_cast and strip_single_count_on_multicast:
            box_prompt = ensure_pass0_subject_posture_lead(
                box_prompt,
                box_data=box_data,
                is_multi_cast=True,
                strip_single_count=True,
            )
        elif isinstance(prompts_override, dict) or (len(valid_boxes) >= 2 and lora_payload is None):
            box_prompt = ensure_pass0_subject_posture_lead(
                box_prompt,
                box_data=box_data,
                is_multi_cast=False,
                strip_single_count=False,
            )
        spec_i["prompt"] = str(box_prompt).strip()

    hook_meta["active_box_count"] = len(active_box_specs)
    _renormalize_box_masks(active_box_specs)
    max_bleed_cap = 0.85 if preserve_global_floor else 0.65
    bleed_floor = max(0.0, min(max_bleed_cap, float(global_env_bleed_floor)))
    if not preserve_global_floor:
        if len(active_box_specs) >= 3:
            # 3-/4-cast layouts have narrow regional zones; keep global floor moderate
            # so global conditioning does not drown out individual character slots.
            bleed_floor = min(bleed_floor, 0.30)
        elif is_multi_cast:
            # Keep shared room perspective, lighting, and cast staging anchored inside character zones (~0.40 floor).
            bleed_floor = max(bleed_floor, 0.40)
        elif eff_end_pct < 1.0:
            # Ensure global conditioning stays non-zero everywhere after regional step cutoff releases.
            bleed_floor = max(bleed_floor, 0.25)
    hook_meta["global_env_bleed_floor"] = bleed_floor

    char_union = torch.zeros((1, latent_h, latent_w), dtype=torch.float32)
    for spec_i in active_box_specs:
        char_union = char_union + spec_i["mask"].to(device=char_union.device, dtype=torch.float32)
    if is_multi_cast:
        effective_union = _bridge_multi_cast_char_union(char_union, latent_w, latent_h)
        hook_meta["center_gutter_bridged"] = True
    else:
        effective_union = torch.clamp(char_union, 0.0, 1.0)
    global_mask = (1.0 - effective_union).clamp(bleed_floor, 1.0)

    style_prefix = str(clean_global_style or "").strip()
    reg_style_suffix = str(telemetry.get("regional_style_prompt") or "").strip() if "regional_style_prompt" in telemetry else style_prefix
    global_anchor = str(telemetry.get("positive_prompt") or style_prefix).strip()
    raw_global = [e for e in base_pos] if base_pos else (list(encode_text_safe(clip_model, global_anchor)) if clip_model and global_anchor else [])

    cond_area_mode = "mask bounds" if set_area_to_bounds else "default"
    composite_pos = []
    if raw_global:
        global_masked = comfy.hooks.set_mask_for_conditioning(
            raw_global, mask=global_mask, set_cond_area="default", strength=1.0
        )
        for entry in global_masked:
            if isinstance(entry, (list, tuple)) and len(entry) >= 1:
                e_dict = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
                e_dict.setdefault("start_percent", 0.0)
                e_dict.setdefault("end_percent", 1.0)
                composite_pos.append([entry[0], e_dict])
            else:
                composite_pos.append(entry)

    if include_early_cast_anchor and is_multi_cast and raw_global:
        # Early-composition full-canvas cast-count anchor (0%..40% of sampling): reinforces
        # global multi-subject count/staging (2girls/3girls/etc.) during initial layout
        # formation while staying inactive during fine detail / 0.35 Hi-Res passes.
        # Scale down for 3+/4+ cast so global anchor + bleed_floor never overwhelm narrow regional boxes.
        n_cast = len(active_box_specs)
        if early_cast_anchor_strength_override is not None:
            early_anchor_strength = max(0.10, min(1.0, float(early_cast_anchor_strength_override)))
        else:
            early_anchor_strength = 0.85 if n_cast == 2 else (0.50 if n_cast == 3 else 0.35)
        full_canvas_mask = torch.ones((1, latent_h, latent_w), dtype=torch.float32)
        early_anchor_cond = comfy.hooks.set_mask_for_conditioning(
            raw_global, mask=full_canvas_mask, set_cond_area="default", strength=early_anchor_strength
        )
        staged_early = []
        for entry in early_anchor_cond:
            if isinstance(entry, (list, tuple)) and len(entry) >= 1:
                e_dict = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
                e_dict["start_percent"] = 0.0
                e_dict["end_percent"] = 0.40
                staged_early.append([entry[0], e_dict])
            else:
                staged_early.append(entry)
        composite_pos.extend(staged_early)
        hook_meta["early_cast_anchor_active"] = True
        hook_meta["early_cast_anchor_strength"] = early_anchor_strength

    _active_reg_lora_count = count_active_regional_loras(
        [s.get("lora_payload") for s in active_box_specs if isinstance(s.get("lora_payload"), dict)]
    )

    _eff_hook_family = model_family or (
        telemetry.get("family_key")
        or telemetry.get("model_family")
        or telemetry.get("target_model")
        if isinstance(telemetry, dict)
        else None
    )

    for spec_i in active_box_specs:
        box_id, clean_box_text = spec_i["box_id"], spec_i["prompt"]
        if clean_box_text and reg_style_suffix and reg_style_suffix.lower() not in clean_box_text.lower():
            regional_text = f"{clean_box_text}, {reg_style_suffix}"
        else:
            regional_text = clean_box_text or reg_style_suffix
        box_hook_group, lora_sd, m_weight, c_weight, lora_fn = (
            _load_box_lora_hook(
                box_id,
                spec_i.get("lora_payload"),
                cond_area_mode,
                regional_lora_count=_active_reg_lora_count,
                model_family=_eff_hook_family,
            )
            if attach_lora_hooks else (None, None, 0.0, 0.0, None)
        )
        if box_hook_group is not None:
            hook_meta["hooked_box_ids"].append(box_id)
            hook_meta["hooked_loras"].append({
                "box_id": box_id, "file": lora_fn, "model_weight": m_weight, "clip_weight": c_weight,
            })

        if clip_model is not None:
            reg_encoded = encode_with_isolated_clip_lora(clip_model, regional_text, lora_sd=lora_sd, clip_weight=c_weight)
        elif base_pos:
            fallback_dict = {
                k: v for k, v in (dict(base_pos[0][1]) if len(base_pos[0]) > 1 and isinstance(base_pos[0][1], dict) else {}).items()
                if k not in ("mask", "mask_strength", "set_area_to_bounds", "hooks", "start_percent", "end_percent")
            }
            reg_encoded = [[base_pos[0][0], fallback_dict]]
        else:
            reg_encoded = []
        if box_hook_group is not None:
            reg_encoded = comfy.hooks.set_hooks_for_conditioning(reg_encoded, hooks=box_hook_group, append_hooks=True)
        reg_encoded = comfy.hooks.set_mask_for_conditioning(
            reg_encoded, mask=spec_i["mask"], set_cond_area=cond_area_mode, strength=eff_reg_strength,
        )
        for entry in reg_encoded:
            if isinstance(entry, (list, tuple)) and len(entry) >= 1:
                e_dict = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
                e_dict["start_percent"] = 0.0
                e_dict["end_percent"] = eff_end_pct
                composite_pos.append([entry[0], e_dict])
            else:
                composite_pos.append(entry)

    if incoming_ref_latents:
        composite_pos = attach_reference_latents(composite_pos, incoming_ref_latents, ref_meta=incoming_ref_meta or None)
    return composite_pos, hook_meta


def compose_niche_dit_spatial_conditioning(
    base_pos,
    regional_masks,
    telemetry,
    clip_model,
    final_w: int,
    final_h: int,
    spatial_compression: int = 8,
    clean_global_style: str = "",
    prompts_override=None,
    unified_slots: dict = None,
    set_area_to_bounds: bool = False,
    global_env_bleed_floor: float = None,
    regional_end_percent: float = None,
    regional_mask_strength: float = None,
    exec_emb_guidance: float = 0.0,
    incoming_ref_latents: list = None,
    model_family: str = None,
):
    """
    Bucket 7 ('dit_niche_soft') global-first regional conditioning for oddball/niche
    Image DiTs (Anima, ERNIE Image, MOSS Image, PixArt-Sigma, NetaYume):
      - High global environment bleed floor (0.60 solo/duo, 0.68 on 3+ cast) + early
        full-canvas cast anchor so room geometry, couches, railings, and street perspective
        stay cohesive across the frame.
      - Wide cosine mask feathering (`soft_feather_mode=True`) and disabled hard vertical
        multi-box splitting (`disable_hard_vertical_split=True`) to prevent vertical splices
        on 3-4 character wide scenes.
      - Reduced regional conditioning strength (0.55 solo/duo, 0.42 on 3+ cast) and early
        regional cutoff (0.32 / 0.25) so global denoising finishes anatomy and lighting cleanly.
    """
    raw_boxes = telemetry.get("regional_boxes", []) if isinstance(telemetry, dict) else []
    cast_count = sum(1 for b in raw_boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7))
    profile = get_niche_dit_regional_profile(cast_count=cast_count or 1)

    eff_floor = float(profile["global_env_bleed_floor"]) if global_env_bleed_floor is None else float(global_env_bleed_floor)
    eff_end = float(profile["regional_end_percent"]) if regional_end_percent is None else float(regional_end_percent)
    eff_strength = float(profile["regional_mask_strength"]) if regional_mask_strength is None else float(regional_mask_strength)

    ref_latents = list(incoming_ref_latents) if incoming_ref_latents else extract_reference_latents(base_pos)
    ref_meta = extract_reference_latents_meta(base_pos)
    composite_pos, meta = compose_unet_spatial_conditioning(
        base_pos=base_pos,
        regional_masks=regional_masks,
        telemetry=telemetry,
        clip_model=clip_model,
        final_w=final_w,
        final_h=final_h,
        spatial_compression=spatial_compression,
        clean_global_style=clean_global_style,
        prompts_override=prompts_override,
        attach_lora_hooks=False,
        unified_slots=unified_slots,
        regional_lora_map=None,
        set_area_to_bounds=bool(set_area_to_bounds),
        global_env_bleed_floor=eff_floor,
        add_floor_span=False,
        regional_end_percent=eff_end,
        include_early_cast_anchor=True,
        strip_single_count_on_multicast=False,
        model_family=model_family,
        regional_mask_strength=eff_strength,
        soft_feather_mode=True,
        disable_hard_vertical_split=True,
        preserve_global_floor=True,
        early_cast_anchor_strength_override=float(profile["early_cast_anchor_strength"]),
    )
    if exec_emb_guidance and float(exec_emb_guidance) > 0.0:
        composite_pos = apply_embedded_guidance(composite_pos, float(exec_emb_guidance))
    if ref_latents:
        composite_pos = attach_reference_latents(composite_pos, ref_latents, ref_meta=ref_meta or None)
    meta["bucket_strategy"] = REGIONAL_STRATEGY_DIT_NICHE_SOFT
    meta["niche_dit_soft_mode"] = True
    return composite_pos, meta


def compose_dit_spatial_conditioning(
    base_pos,
    regional_masks,
    telemetry,
    clip_model,
    final_w: int,
    final_h: int,
    spatial_compression: int = 8,
    clean_global_style: str = "",
    prompts_override=None,
    unified_slots: dict = None,
    set_area_to_bounds: bool = False,
    global_env_bleed_floor: float = 0.40,
    regional_end_percent: float = 0.50,
    exec_emb_guidance: float = 0.0,
    incoming_ref_latents: list = None,
    model_family: str = None,
    bucket_strategy: str = None,
):
    """
    Bucket 4 Path B (mainline non-Krea2 Image DiTs: FLUX.1/2/3, Qwen-Image 2.1, Z-Image,
    Ideogram 4, SD 3.5, Chroma, Lumina 2, Sana) single-pass full-body masked regional
    conditioning with 50% step cutoff + full-range global scene anchor, preserving
    embedded_guidance and reference_latents.

    Automatically delegates to `compose_niche_dit_spatial_conditioning` when
    `bucket_strategy == REGIONAL_STRATEGY_DIT_NICHE_SOFT` or when `model_family`
    (or telemetry's family key) classifies as a Bucket 7 oddball/niche DiT.
    """
    eff_family = model_family
    if not eff_family and isinstance(telemetry, dict):
        eff_family = telemetry.get("family_key") or telemetry.get("model_family") or telemetry.get("target_model")
    use_niche_soft = (bucket_strategy == REGIONAL_STRATEGY_DIT_NICHE_SOFT) or (
        bucket_strategy is None and bool(eff_family) and is_niche_dit_family(str(eff_family))
    )
    if use_niche_soft:
        return compose_niche_dit_spatial_conditioning(
            base_pos=base_pos,
            regional_masks=regional_masks,
            telemetry=telemetry,
            clip_model=clip_model,
            final_w=final_w,
            final_h=final_h,
            spatial_compression=spatial_compression,
            clean_global_style=clean_global_style,
            prompts_override=prompts_override,
            unified_slots=unified_slots,
            set_area_to_bounds=set_area_to_bounds,
            exec_emb_guidance=exec_emb_guidance,
            incoming_ref_latents=incoming_ref_latents,
            model_family=eff_family,
        )

    ref_latents = list(incoming_ref_latents) if incoming_ref_latents else extract_reference_latents(base_pos)
    ref_meta = extract_reference_latents_meta(base_pos)
    composite_pos, meta = compose_unet_spatial_conditioning(
        base_pos=base_pos,
        regional_masks=regional_masks,
        telemetry=telemetry,
        clip_model=clip_model,
        final_w=final_w,
        final_h=final_h,
        spatial_compression=spatial_compression,
        clean_global_style=clean_global_style,
        prompts_override=prompts_override,
        attach_lora_hooks=False,
        unified_slots=unified_slots,
        regional_lora_map=None,
        set_area_to_bounds=set_area_to_bounds,
        global_env_bleed_floor=global_env_bleed_floor,
        add_floor_span=False,
        regional_end_percent=regional_end_percent,
        include_early_cast_anchor=False,
        strip_single_count_on_multicast=False,
        model_family=eff_family,
    )
    if exec_emb_guidance and float(exec_emb_guidance) > 0.0:
        composite_pos = apply_embedded_guidance(composite_pos, float(exec_emb_guidance))
    if ref_latents:
        composite_pos = attach_reference_latents(composite_pos, ref_latents, ref_meta=ref_meta or None)
    return composite_pos, meta


# ==========================================================================
# 4. BUCKET 4 PATH A: KREA 2 / SINGLE-STREAM MMDIT SINGLE-PASS REGIONAL
#    (Joint Attention Masking + Per-Token LoRA Delta Gating, AIMDO-Safe)
# ==========================================================================

def supports_dit_single_pass_regional(model, family_key: str, spec: ModelFamilySpec = None) -> bool:
    """True for supported single-stream MMDiTs with native attn1_patch + block linears (Krea 2)."""
    fk = str(family_key or "").strip().lower()
    if not fk.startswith("krea2") or model is None:
        return False
    base_model = getattr(model, "model", None)
    diff_model = getattr(base_model, "diffusion_model", None)
    if diff_model is None or not hasattr(diff_model, "blocks") or not hasattr(diff_model, "patch"):
        return False
    cls_name = type(diff_model).__name__
    mod_name = getattr(type(diff_model), "__module__", "")
    return ("SingleStreamDiT" in cls_name) or ("krea2" in mod_name.lower())


class _DiTRegionalGateState:
    def __init__(self):
        self._local = threading.local()

    @property
    def ctx(self):
        return getattr(self._local, "ctx", None)

    @ctx.setter
    def ctx(self, value):
        self._local.ctx = value


def _resolve_submodule(root_module: nn.Module, dotted_key: str):
    key = dotted_key[:-7] if dotted_key.endswith(".weight") else dotted_key
    mod = root_module
    for part in key.split("."):
        if part.isdigit():
            idx = int(part)
            if idx < 0 or idx >= len(mod):
                return None
            mod = mod[idx]
        else:
            if not hasattr(mod, part):
                return None
            mod = getattr(mod, part)
    return mod


def _build_krea2_joint_attention_mask(
    total_len: int,
    txtlen: int,
    base_txt_len: int,
    img_tokens: int,
    region_spans: list,
    region_img_owners: torch.Tensor,
    cond_flags: list,
    device,
    ref_num_list: list = None,
    ref_owner_regions: list = None,
) -> torch.Tensor:
    """
    Boolean joint attention mask [B, 1, L, L] (True=attend, False=block):
      - uncond batch items (cond_flag != 0): all True
      - cond batch items (cond_flag == 0):
          * Image <-> Image + Base Text: True
          * Region r Image <-> Region r Text: True (other boxes' text blocked)
          * Region r Text <-> Region r Text + Base Text + Region r Image: True
          * Group 2 Reference tokens:
              - Scoped regional ref (Slot 1..6 in Mode A, owner_r >= 0):
                attends strictly to itself, Base Text, Region owner_r Text, and Region owner_r Image tokens.
              - Unscoped / Global ref (Slot 0 or Mode B, owner_r < 0):
                attends to Base Text, full Image, and itself.
    """
    b = max(1, len(cond_flags))
    mask = torch.ones((b, 1, total_len, total_len), dtype=torch.bool, device=device)
    cond_mask_2d = torch.zeros((total_len, total_len), dtype=torch.bool, device=device)

    img_start = txtlen
    img_end = min(total_len, txtlen + img_tokens)
    has_ref = total_len > img_end

    if base_txt_len > 0:
        cond_mask_2d[:base_txt_len, :base_txt_len] = True
        cond_mask_2d[:base_txt_len, img_start:img_end] = True
        cond_mask_2d[img_start:img_end, :base_txt_len] = True

    cond_mask_2d[img_start:img_end, img_start:img_end] = True

    owners_dev = region_img_owners.to(device=device)
    region_img_indices_map = {}
    for r_idx, (s_tok, e_tok) in enumerate(region_spans):
        if e_tok <= s_tok or s_tok >= txtlen:
            continue
        e_tok = min(e_tok, txtlen)
        cond_mask_2d[s_tok:e_tok, s_tok:e_tok] = True
        if base_txt_len > 0:
            cond_mask_2d[s_tok:e_tok, :base_txt_len] = True
        r_img_indices = torch.nonzero(owners_dev == r_idx, as_tuple=False).squeeze(-1) + img_start
        region_img_indices_map[r_idx] = (s_tok, e_tok, r_img_indices)
        if r_img_indices.numel() > 0:
            cond_mask_2d[r_img_indices, s_tok:e_tok] = True
            cond_mask_2d[s_tok:e_tok, r_img_indices] = True

    if has_ref:
        ref_total = total_len - img_end
        use_per_ref_scoping = (
            isinstance(ref_num_list, (list, tuple))
            and isinstance(ref_owner_regions, (list, tuple))
            and len(ref_num_list) > 0
            and len(ref_num_list) == len(ref_owner_regions)
            and sum(int(n) for n in ref_num_list) == ref_total
            and any(int(r) >= 0 for r in ref_owner_regions)
        )
        if use_per_ref_scoping:
            ref_cursor = img_end
            for n_toks, raw_owner in zip(ref_num_list, ref_owner_regions):
                n_toks = int(n_toks)
                if n_toks <= 0:
                    continue
                ref_s = ref_cursor
                ref_e = min(total_len, ref_cursor + n_toks)
                ref_cursor = ref_e
                owner_r = int(raw_owner)

                cond_mask_2d[ref_s:ref_e, ref_s:ref_e] = True
                if base_txt_len > 0:
                    cond_mask_2d[ref_s:ref_e, :base_txt_len] = True
                    cond_mask_2d[:base_txt_len, ref_s:ref_e] = True

                if owner_r >= 0 and owner_r in region_img_indices_map:
                    s_tok, e_tok, r_img_indices = region_img_indices_map[owner_r]
                    cond_mask_2d[ref_s:ref_e, s_tok:e_tok] = True
                    cond_mask_2d[s_tok:e_tok, ref_s:ref_e] = True
                    if r_img_indices.numel() > 0:
                        cond_mask_2d[ref_s:ref_e, r_img_indices] = True
                        cond_mask_2d[r_img_indices, ref_s:ref_e] = True
                else:
                    cond_mask_2d[ref_s:ref_e, img_start:img_end] = True
                    cond_mask_2d[img_start:img_end, ref_s:ref_e] = True
        else:
            cond_mask_2d[img_end:total_len, :base_txt_len] = True
            cond_mask_2d[img_end:total_len, img_start:total_len] = True
            cond_mask_2d[img_start:img_end, img_end:total_len] = True
            if base_txt_len > 0:
                cond_mask_2d[:base_txt_len, img_end:total_len] = True

    for b_idx, flag in enumerate(cond_flags):
        if flag == 0:
            mask[b_idx, 0] = cond_mask_2d
    return mask


class _TokenGatedLoRAInjection:
    """
    Non-mutating forward wrapper for DiT Linear modules adding per-region LoRA
    deltas gated strictly by each region's token mask [B, L, 1] (0.0 outside box).
    Base weights (FP8/GGUF/AIMDO) are never mutated.
    """
    def __init__(self, module: nn.Module, region_entries: list, state: _DiTRegionalGateState):
        self.module = module
        self.region_entries = region_entries
        self.state = state
        self.orig_forward = None
        self.orig_force_forward = False
        self._device_weights_ready = False

    def _prepare_adapters_on_device(self, device, dtype):
        for _r_idx, adapter, strength in self.region_entries:
            if WeightAdapterBase is not None and isinstance(adapter, WeightAdapterBase):
                adapter.multiplier = float(strength)
                if get_module_type_info is not None:
                    info = get_module_type_info(self.module)
                    adapter.is_conv = info["is_conv"]
                    adapter.conv_dim = info["conv_dim"]
                    adapter.kernel_size = info["kernel_size"]
                    adapter.in_channels = info["in_channels"]
                    adapter.out_channels = info["out_channels"]
                    adapter.kw_dict = {}
                else:
                    adapter.is_conv = False
                    adapter.conv_dim = 0
                    adapter.kw_dict = {}
                if hasattr(adapter, "weights") and isinstance(adapter.weights, (list, tuple)):
                    moved = []
                    for w in adapter.weights:
                        if torch.is_tensor(w):
                            target_dt = dtype if (dtype in (torch.float32, torch.float16, torch.bfloat16) and w.is_floating_point()) else w.dtype
                            moved.append(w.to(device=device, dtype=target_dt))
                        else:
                            moved.append(w)
                    adapter.weights = tuple(moved) if isinstance(adapter.weights, tuple) else moved
        self._device_weights_ready = True

    def _compute_delta(self, adapter, strength: float, x: torch.Tensor, base_out: torch.Tensor):
        if WeightAdapterBase is not None and isinstance(adapter, WeightAdapterBase):
            adapter.multiplier = float(strength)
            return adapter.h(x, base_out)
        if isinstance(adapter, tuple) and len(adapter) >= 2:
            kind, payload = adapter[0], adapter[1]
            if kind == "lora" and isinstance(payload, (list, tuple)) and len(payload) >= 2:
                up = payload[0].to(device=x.device, dtype=x.dtype)
                down = payload[1].to(device=x.device, dtype=x.dtype)
                alpha = payload[2] if len(payload) > 2 else None
                rank = max(1, int(down.shape[0]))
                scale = (float(alpha) / float(rank) if alpha is not None else 1.0) * float(strength)
                if down.ndim == 2 and up.ndim == 2:
                    return F.linear(F.linear(x, down), up) * scale
            elif kind == "diff" and isinstance(payload, (list, tuple)) and len(payload) >= 1 and torch.is_tensor(payload[0]):
                dw = payload[0].to(device=x.device, dtype=x.dtype)
                if dw.ndim == 2:
                    return F.linear(x, dw) * float(strength)
        return None

    def _gated_forward(self, x: torch.Tensor, *args, **kwargs):
        base_out = self.orig_forward(x, *args, **kwargs)
        ctx = self.state.ctx
        if ctx is None or not torch.is_tensor(x) or x.ndim != 3 or x.shape[1] != ctx["seq_len"]:
            return base_out
        if not self._device_weights_ready:
            self._prepare_adapters_on_device(x.device, x.dtype)

        token_gates = ctx["token_gates"]
        out = base_out
        for region_idx, adapter, strength in self.region_entries:
            gate = token_gates.get(region_idx)
            if gate is None:
                continue
            delta = self._compute_delta(adapter, strength, x, base_out)
            if delta is None or delta.shape != base_out.shape:
                continue
            g = gate.to(device=out.device, dtype=out.dtype)
            if g.shape[0] != out.shape[0]:
                if g.shape[0] == 1:
                    g = g.expand(out.shape[0], -1, -1)
                else:
                    continue
            out = out + delta * g
        return out

    def inject(self, _model_patcher=None):
        if self.orig_forward is not None:
            return
        self.orig_forward = self.module.forward
        self.orig_force_forward = getattr(self.module, "comfy_force_forward", False)
        self.module.comfy_force_forward = True
        self.module.forward = self._gated_forward
        self._device_weights_ready = False

    def eject(self, _model_patcher=None):
        if self.orig_forward is None:
            return
        self.module.forward = self.orig_forward
        self.module.comfy_force_forward = self.orig_force_forward
        self.orig_forward = None
        self._device_weights_ready = False
        for _r_idx, adapter, _strength in self.region_entries:
            if WeightAdapterBase is not None and isinstance(adapter, WeightAdapterBase):
                if hasattr(adapter, "weights") and isinstance(adapter.weights, (list, tuple)):
                    cpu_w = [w.to(device="cpu") if torch.is_tensor(w) else w for w in adapter.weights]
                    adapter.weights = tuple(cpu_w) if isinstance(adapter.weights, tuple) else cpu_w


def _normalize_cond_flags(cond_or_uncond, batch_size: int) -> tuple:
    if isinstance(cond_or_uncond, (list, tuple)) and len(cond_or_uncond) == batch_size:
        return tuple(int(c) for c in cond_or_uncond)
    if isinstance(cond_or_uncond, (list, tuple)) and len(cond_or_uncond) > 0 and batch_size % len(cond_or_uncond) == 0:
        rep = batch_size // len(cond_or_uncond)
        return tuple(int(c) for c in cond_or_uncond for _ in range(rep))
    return tuple(0 for _ in range(batch_size))


def _make_grid_mask_resolver(region_specs, grid_h: int, grid_w: int, region_cache: dict):
    base_masks_stack = torch.stack([r["mask_2d"] for r in region_specs], dim=0)

    def _get_grid_masks(h_patches: int, w_patches: int):
        key = (int(h_patches), int(w_patches))
        cached = region_cache.get(key)
        if cached is not None:
            return cached
        if h_patches == grid_h and w_patches == grid_w:
            m_stack = base_masks_stack
        else:
            m_stack = F.interpolate(
                base_masks_stack.unsqueeze(1), size=(h_patches, w_patches),
                mode="bilinear", align_corners=False,
            ).squeeze(1).clamp(0.0, 1.0)
        # Hard-zero sub-5% tails so per-token LoRA delta is strictly 0.0 outside region
        m_clean = torch.where(m_stack >= 0.05, m_stack, torch.zeros_like(m_stack))
        sum_w = m_clean.sum(dim=0, keepdim=True).clamp(min=1e-5)
        over = (sum_w > 1.0).float()
        m_norm = (m_clean * (1.0 - over) + (m_clean / sum_w) * over).clamp(0.0, 1.0)

        flat_masks = m_norm.reshape(len(region_specs), -1)
        max_vals, argmax_idx = flat_masks.max(dim=0)
        owners = torch.where(max_vals > 0.12, argmax_idx, torch.full_like(argmax_idx, -1))
        cached = (flat_masks, owners)
        region_cache[key] = cached
        return cached

    return _get_grid_masks


def _make_krea2_attn1_patch(
    total_txtlen,
    base_txt_len,
    grid_h,
    grid_w,
    region_spans,
    get_grid_masks,
    attn_mask_cache,
    box_id_to_region_idx: dict = None,
    ref_meta: list = None,
):
    box_map = dict(box_id_to_region_idx) if isinstance(box_id_to_region_idx, dict) else {}
    static_ref_meta = list(ref_meta) if isinstance(ref_meta, (list, tuple)) else []

    def _resolve_ref_owners(ref_num_list, opts):
        if not ref_num_list:
            return ()
        active_meta = opts.get("reference_latents_meta")
        if not isinstance(active_meta, (list, tuple)) or len(active_meta) != len(ref_num_list):
            active_meta = static_ref_meta
        owners = []
        for idx in range(len(ref_num_list)):
            m = active_meta[idx] if idx < len(active_meta) and isinstance(active_meta[idx], dict) else None
            owner_r = -1
            if m is not None:
                exec_mode = str(m.get("execution_mode", "") or "")
                is_mode_a = bool(m.get("regional_scoped")) or (exec_mode.startswith("Mode A"))
                if is_mode_a:
                    try:
                        bid = int(m.get("box_id") if m.get("box_id") is not None else m.get("slot_index", 0))
                    except (TypeError, ValueError):
                        bid = 0
                    if 1 <= bid <= 6 and bid in box_map:
                        owner_r = int(box_map[bid])
            owners.append(owner_r)
        return tuple(owners)

    def _attn1_patch(q, k, v, pe=None, attn_mask=None, extra_options=None):
        opts = extra_options if isinstance(extra_options, dict) else {}
        img_slice = opts.get("img_slice")
        if not img_slice or len(img_slice) < 2:
            return {"q": q, "k": k, "v": v, "pe": pe, "attn_mask": attn_mask}

        cur_txtlen = int(img_slice[0])
        cur_total_len = int(q.shape[2])
        if cur_txtlen != total_txtlen:
            return {"q": q, "k": k, "v": v, "pe": pe, "attn_mask": attn_mask}

        ref_num_list = [int(n) for n in (opts.get("reference_image_num_tokens") or [])]
        ref_total = int(sum(ref_num_list)) if ref_num_list else 0
        cur_img_tokens = max(0, cur_total_len - cur_txtlen - ref_total)
        if cur_img_tokens <= 0:
            return {"q": q, "k": k, "v": v, "pe": pe, "attn_mask": attn_mask}

        cond_flags = _normalize_cond_flags(opts.get("cond_or_uncond"), int(q.shape[0]))
        if all(f != 0 for f in cond_flags):
            return {"q": q, "k": k, "v": v, "pe": pe, "attn_mask": attn_mask}

        if cur_img_tokens == grid_h * grid_w:
            ch_p, cw_p = grid_h, grid_w
        else:
            ratio = float(grid_w) / float(max(1, grid_h))
            ch_p = max(1, int(round((cur_img_tokens / max(1e-4, ratio)) ** 0.5)))
            cw_p = max(1, cur_img_tokens // ch_p)
            if ch_p * cw_p != cur_img_tokens:
                ch_p, cw_p = 1, cur_img_tokens

        ref_owners = _resolve_ref_owners(ref_num_list, opts)
        cache_key = (q.device, cur_total_len, cur_txtlen, cur_img_tokens, cond_flags, tuple(ref_num_list), ref_owners)
        reg_mask = attn_mask_cache.get(cache_key)
        if reg_mask is None:
            _, owners = get_grid_masks(ch_p, cw_p)
            reg_mask = _build_krea2_joint_attention_mask(
                total_len=cur_total_len, txtlen=cur_txtlen, base_txt_len=base_txt_len,
                img_tokens=cur_img_tokens, region_spans=region_spans,
                region_img_owners=owners, cond_flags=list(cond_flags), device=q.device,
                ref_num_list=ref_num_list, ref_owner_regions=list(ref_owners),
            )
            attn_mask_cache[cache_key] = reg_mask

        if attn_mask is not None and torch.is_tensor(attn_mask):
            if attn_mask.dtype == torch.bool:
                merged = attn_mask & reg_mask
            else:
                merged = attn_mask.masked_fill(~reg_mask, torch.finfo(attn_mask.dtype).min)
        else:
            merged = reg_mask
        return {"q": q, "k": k, "v": v, "pe": pe, "attn_mask": merged}

    return _attn1_patch


def _compensate_dit_regional_lora_weight(
    weight: float,
    multiplier: float = DIT_TOKEN_GATED_LORA_COMPENSATION,
    max_abs: float = DIT_TOKEN_GATED_LORA_MAX_WEIGHT,
) -> float:
    """Applies a modest safely-clamped compensation multiplier (~1.30x) for single-pass token-gated DiT LoRAs."""
    w = float(weight or 0.0)
    if abs(w) <= 1e-6:
        return 0.0
    scaled = w * float(multiplier)
    return round(max(-float(max_abs), min(float(max_abs), scaled)), 4)


def _install_krea2_token_lora_gates(
    patched_model, base_model, region_specs, region_spans, total_txtlen, patch_size, get_grid_masks, gate_state, meta
):
    layer_adapter_map = {}
    key_map = comfy.lora.model_lora_keys_unet(base_model, {})

    for r_spec in region_specs:
        lora_sd = r_spec["lora_sd"]
        m_weight = r_spec["model_weight"]
        if lora_sd is None or abs(m_weight) <= 1e-6:
            continue
        loaded = comfy.lora.load_lora(lora_sd, key_map, log_missing=False)
        matched_any = False
        for k, patch_obj in loaded.items():
            key_str = k[0] if isinstance(k, tuple) else str(k)
            if not key_str.startswith("diffusion_model.blocks."):
                continue
            mod_key = key_str[:-7] if key_str.endswith(".weight") else key_str
            layer_adapter_map.setdefault(mod_key, []).append((r_spec["region_idx"], patch_obj, m_weight))
            matched_any = True
        if matched_any:
            meta["gated_lora_boxes"].append({
                "box_id": r_spec["box_id"], "file": r_spec["lora_filename"],
                "model_weight": m_weight, "clip_weight": r_spec["clip_weight"],
                "raw_model_weight": r_spec.get("raw_model_weight", m_weight),
                "raw_clip_weight": r_spec.get("raw_clip_weight", r_spec["clip_weight"]),
                "compensation_multiplier": DIT_TOKEN_GATED_LORA_COMPENSATION,
            })

    active_injections = []
    wrapper_installed = False
    if not layer_adapter_map:
        return active_injections, wrapper_installed

    for mod_key, entries in layer_adapter_map.items():
        sub_mod = _resolve_submodule(base_model, mod_key)
        if sub_mod is not None and isinstance(sub_mod, nn.Module):
            active_injections.append(_TokenGatedLoRAInjection(sub_mod, entries, gate_state))

    if not active_injections:
        return active_injections, wrapper_installed

    if PatcherInjection is not None and hasattr(patched_model, "set_injections"):
        patched_model.set_injections(
            "ssg_dit_token_lora",
            [PatcherInjection(inject=h.inject, eject=h.eject) for h in active_injections],
        )
    else:
        for h in active_injections:
            h.inject()

    def _dit_gate_wrapper(executor, x, timesteps, context, attention_mask=None, ref_latents=None, transformer_options={}, **kwargs):
        cur_txtlen = int(context.shape[1]) if torch.is_tensor(context) and context.ndim >= 2 else 0
        if cur_txtlen != total_txtlen:
            gate_state.ctx = None
            return executor(x, timesteps, context, attention_mask, ref_latents, transformer_options, **kwargs)

        bs = int(x.shape[0] * x.shape[2]) if x.ndim == 5 else int(x.shape[0])
        h_p = int(math.ceil(int(x.shape[-2]) / float(patch_size)))
        w_p = int(math.ceil(int(x.shape[-1]) / float(patch_size)))
        img_toks = h_p * w_p
        ref_toks = sum(
            int(math.ceil(int(ref.shape[-2]) / float(patch_size))) * int(math.ceil(int(ref.shape[-1]) / float(patch_size)))
            for ref in (ref_latents or [])
        )
        seq_len = cur_txtlen + img_toks + ref_toks
        flat_masks, _ = get_grid_masks(h_p, w_p)
        cond_flags = _normalize_cond_flags(
            transformer_options.get("cond_or_uncond") if isinstance(transformer_options, dict) else None, bs
        )

        token_gates = {}
        for r_spec in region_specs:
            r_idx = r_spec["region_idx"]
            if r_spec["lora_sd"] is None or abs(r_spec["model_weight"]) <= 1e-6:
                continue
            s_tok, e_tok = region_spans[r_idx]
            gate_1d = torch.zeros((seq_len,), dtype=torch.float32)
            gate_1d[s_tok:e_tok] = 1.0
            gate_1d[cur_txtlen:cur_txtlen + img_toks] = flat_masks[r_idx]
            gate_b = torch.zeros((bs, seq_len, 1), dtype=torch.float32)
            for b_i, flag in enumerate(cond_flags):
                if flag == 0:
                    gate_b[b_i, :, 0] = gate_1d
            token_gates[r_idx] = gate_b

        prev_ctx = gate_state.ctx
        gate_state.ctx = {"seq_len": seq_len, "txtlen": cur_txtlen, "img_tokens": img_toks, "token_gates": token_gates}
        try:
            return executor(x, timesteps, context, attention_mask, ref_latents, transformer_options, **kwargs)
        finally:
            gate_state.ctx = prev_ctx

    if comfy.patcher_extension is not None and hasattr(patched_model, "add_wrapper_with_key"):
        patched_model.add_wrapper_with_key(
            comfy.patcher_extension.WrappersMP.DIFFUSION_MODEL,
            "ssg_dit_regional_gate",
            _dit_gate_wrapper,
        )
        wrapper_installed = True
    return active_injections, wrapper_installed


def _collect_krea2_region_encodings(
    mask_specs, base_ctx, telemetry, unified_slots, regional_lora_map, clip_model
):
    regional_prompts = telemetry.get("regional_prompts", {})
    reg_style_suffix = str(telemetry.get("regional_style_prompt") or "").strip() if "regional_style_prompt" in telemetry else ""
    ctx_parts = [base_ctx]
    cursor = int(base_ctx.shape[1])
    region_spans, region_specs = [], []

    for spec_i in mask_specs:
        box_id, box_data = spec_i["box_id"], spec_i["box_data"]
        slot_info = unified_slots.get(f"slot_{box_id}", {}) if isinstance(unified_slots, dict) else {}
        box_prompt = str(
            slot_info.get("prompt") or regional_prompts.get(box_id) or regional_prompts.get(str(box_id))
            or box_data.get("prompt") or box_data.get("compiled_prompt") or ""
        ).strip()
        if not box_prompt:
            continue

        lora_payload = _resolve_box_lora_payload(box_id, unified_slots, regional_lora_map)
        lora_sd, raw_m_weight, raw_c_weight, m_weight, c_weight, lora_filename = None, 0.0, 0.0, 0.0, 0.0, None
        if isinstance(lora_payload, dict):
            lora_filename = lora_payload.get("file") or lora_payload.get("name")
            raw_m_weight = float(lora_payload.get("model_weight", 1.0))
            raw_c_weight = float(lora_payload.get("clip_weight", 1.0))
            m_weight = _compensate_dit_regional_lora_weight(raw_m_weight)
            c_weight = _compensate_dit_regional_lora_weight(raw_c_weight)
            if isinstance(lora_payload.get("lora_sd"), dict):
                lora_sd = lora_payload["lora_sd"]
            else:
                lora_path = find_actual_lora_path(lora_filename)
                if lora_path and os.path.exists(lora_path):
                    try:
                        lora_sd = comfy.lora_convert.convert_lora(comfy.utils.load_torch_file(lora_path, safe_load=True))
                    except Exception as e:
                        print(f"{AW_BLUE}[SSG DiT Regional Warning]{AW_RESET} Box [{box_id}] LoRA read failed: {e}")

        reg_text = (
            f"{box_prompt}, {reg_style_suffix}"
            if (reg_style_suffix and reg_style_suffix.lower() not in box_prompt.lower())
            else box_prompt
        )
        if clip_model is not None:
            reg_enc = encode_with_isolated_clip_lora(clip_model, reg_text, lora_sd=lora_sd, clip_weight=c_weight)
            reg_ctx = reg_enc[0][0] if reg_enc and torch.is_tensor(reg_enc[0][0]) else None
        else:
            reg_ctx = base_ctx.clone()

        if reg_ctx is None or reg_ctx.ndim != 3 or reg_ctx.shape[-1] != base_ctx.shape[-1]:
            continue

        reg_ctx = reg_ctx.to(device=base_ctx.device, dtype=base_ctx.dtype)
        seg_len = int(reg_ctx.shape[1])
        ctx_parts.append(reg_ctx)
        region_spans.append((cursor, cursor + seg_len))
        cursor += seg_len
        region_specs.append({
            "region_idx": len(region_specs), "box_id": box_id,
            "coords": spec_i["coords"],
            "mask_2d": spec_i["mask"][0].detach().float().cpu(),
            "lora_sd": lora_sd, "lora_filename": lora_filename,
            "model_weight": m_weight, "clip_weight": c_weight,
            "raw_model_weight": raw_m_weight, "raw_clip_weight": raw_c_weight,
        })

    return ctx_parts, cursor, region_spans, region_specs


def prepare_dit_single_pass_regional(
    patched_model,
    base_pos,
    regional_masks,
    telemetry: dict,
    clip_model,
    final_w: int,
    final_h: int,
    spatial_compression: int = 8,
    clean_global_style: str = "",
    exec_emb_guidance: float = 0.0,
    incoming_ref_latents: list = None,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
):
    """
    Bucket 4 Path A (Krea 2 / Single-Stream MMDiT) native single-pass regional engine:
      1. Concatenates [base_prompt, box_1_prompt, ..., box_N_prompt] into one text sequence.
      2. Applies chest-pin-derived joint attention masking via native `attn1_patch`.
      3. Gates regional Character LoRA weight deltas per token (0.0 outside each box,
         non-mutating and AIMDO/DynamicVRAM safe).
    """
    meta = {
        "active": False, "region_count": 0,
        "gated_lora_boxes": [], "gated_layer_count": 0, "total_txtlen": 0,
    }
    if patched_model is None or not telemetry or not isinstance(telemetry, dict):
        return patched_model, base_pos, None, meta

    regional_boxes = telemetry.get("regional_boxes", [])
    valid_boxes = [b for b in regional_boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]
    if not valid_boxes:
        return patched_model, base_pos, None, meta

    if unified_slots is None:
        unified_slots = telemetry.get("unified_slots", {})
    if regional_lora_map is None:
        regional_lora_map = telemetry.get("regional_lora_map", {})

    base_model = getattr(patched_model, "model", None)
    diff_model = getattr(base_model, "diffusion_model", None)
    if diff_model is None or not hasattr(diff_model, "blocks"):
        return patched_model, base_pos, None, meta

    patch_size = max(1, int(getattr(diff_model, "patch", 2) or 2))
    latent_h = max(8, int(final_h) // max(1, int(spatial_compression)))
    latent_w = max(8, int(final_w) // max(1, int(spatial_compression)))
    grid_h = max(1, int(math.ceil(latent_h / float(patch_size))))
    grid_w = max(1, int(math.ceil(latent_w / float(patch_size))))

    mask_specs = _build_normalized_box_masks(
        valid_boxes, regional_masks, grid_h, grid_w, final_w, final_h, add_floor_span=False,
    )
    if not mask_specs:
        return patched_model, base_pos, None, meta

    base_entry = base_pos[0] if base_pos else None
    if clip_model is not None and clean_global_style and str(clean_global_style).strip():
        base_encoded = list(encode_text_safe(clip_model, str(clean_global_style).strip()))
        base_ctx = base_encoded[0][0]
        base_dict = dict(base_encoded[0][1]) if len(base_encoded[0]) > 1 and isinstance(base_encoded[0][1], dict) else {}
    elif base_entry is not None:
        base_ctx = base_entry[0]
        base_dict = dict(base_entry[1]) if len(base_entry) > 1 and isinstance(base_entry[1], dict) else {}
    else:
        return patched_model, base_pos, None, meta

    if not torch.is_tensor(base_ctx) or base_ctx.ndim != 3:
        return patched_model, base_pos, None, meta

    base_txt_len = int(base_ctx.shape[1])
    ctx_parts, total_txtlen, region_spans, region_specs = _collect_krea2_region_encodings(
        mask_specs, base_ctx, telemetry, unified_slots, regional_lora_map, clip_model
    )
    if not region_specs:
        return patched_model, base_pos, None, meta

    extracted_ref_meta = extract_reference_latents_meta(base_pos)
    eff_ref_latents = list(incoming_ref_latents) if incoming_ref_latents else extract_reference_latents(base_pos)
    combined_pos = [[torch.cat(ctx_parts, dim=1), {
        k: v for k, v in base_dict.items()
        if k not in ("reference_latents", "reference_latents_meta", "ssg_ref_window_empty", "start_percent", "end_percent")
    }]]
    combined_pos = apply_embedded_guidance(combined_pos, exec_emb_guidance)
    if eff_ref_latents:
        combined_pos = attach_reference_latents(combined_pos, eff_ref_latents, ref_meta=extracted_ref_meta or None)

    box_id_to_region_idx = {r["box_id"]: r["region_idx"] for r in region_specs}
    region_cache, attn_mask_cache = {}, {}
    get_grid_masks = _make_grid_mask_resolver(region_specs, grid_h, grid_w, region_cache)
    patched_model.set_model_attn1_patch(
        _make_krea2_attn1_patch(
            total_txtlen, base_txt_len, grid_h, grid_w, region_spans, get_grid_masks, attn_mask_cache,
            box_id_to_region_idx=box_id_to_region_idx, ref_meta=extracted_ref_meta,
        )
    )

    gate_state = _DiTRegionalGateState()
    active_injections, wrapper_installed = _install_krea2_token_lora_gates(
        patched_model, base_model, region_specs, region_spans, total_txtlen, patch_size, get_grid_masks, gate_state, meta
    )

    scoped_ref_slots = [
        int(m.get("slot_index", 0))
        for m in extracted_ref_meta
        if isinstance(m, dict)
        and (bool(m.get("regional_scoped")) or str(m.get("execution_mode", "")).startswith("Mode A"))
        and int(m.get("box_id") or m.get("slot_index") or 0) in box_id_to_region_idx
    ]
    meta["active"] = True
    meta["region_count"] = len(region_specs)
    meta["gated_layer_count"] = len(active_injections)
    meta["total_txtlen"] = total_txtlen
    meta["lora_compensation_multiplier"] = DIT_TOKEN_GATED_LORA_COMPENSATION
    meta["region_footprints"] = {r["box_id"]: r["coords"] for r in region_specs}
    meta["scoped_ref_slots"] = scoped_ref_slots

    cleanup_handle = {
        "patched_model": patched_model, "active_injections": active_injections,
        "gate_state": gate_state, "attn_mask_cache": attn_mask_cache,
        "region_cache": region_cache, "wrapper_installed": wrapper_installed,
    }
    print(
        f"{AW_BLUE}[SSG DiT Regional]{AW_RESET} Native single-pass Krea 2 regional engine: "
        f"{len(region_specs)} full-body footprint region(s), txtlen={total_txtlen}, "
        f"{len(meta['gated_lora_boxes'])} per-token gated LoRA(s) ({DIT_TOKEN_GATED_LORA_COMPENSATION:.2f}x comp) "
        f"across {len(active_injections)} layer(s)."
    )
    return patched_model, combined_pos, cleanup_handle, meta


def cleanup_dit_single_pass_regional(cleanup_handle):
    """Ejects token-gated LoRA hooks, clears caches, and safely releases cloned patcher."""
    if not isinstance(cleanup_handle, dict):
        return
    gate_state = cleanup_handle.get("gate_state")
    if gate_state is not None:
        gate_state.ctx = None
    for inj in cleanup_handle.get("active_injections") or []:
        try:
            inj.eject()
        except Exception:
            pass
    for key in ("attn_mask_cache", "region_cache"):
        c = cleanup_handle.get(key)
        if isinstance(c, dict):
            c.clear()
    patched_model = cleanup_handle.get("patched_model")
    if patched_model is not None:
        if hasattr(patched_model, "remove_injections"):
            try:
                patched_model.remove_injections("ssg_dit_token_lora")
            except Exception:
                pass
        if comfy.patcher_extension is not None and hasattr(patched_model, "remove_wrappers_with_key"):
            try:
                patched_model.remove_wrappers_with_key(
                    comfy.patcher_extension.WrappersMP.DIFFUSION_MODEL,
                    "ssg_dit_regional_gate",
                )
            except Exception:
                pass
        safe_cleanup_patched_model(patched_model)











