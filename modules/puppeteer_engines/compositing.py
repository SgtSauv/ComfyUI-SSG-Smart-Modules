# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/compositing.py
# Status: Generation-Time #000000 Pose/Modality Compositing, Union ControlNet Typing & Slot Layer Application for SSG Puppeteer.
# ==========================================================================

import os
import math
import torch
import numpy as np
from PIL import Image
from typing import Dict, Any, List, Optional, Tuple

from .library import (
    KNOWN_POSE_MODALITIES,
    _DEPTH_TO_ZINDEX,
    _MODALITY_DEFAULT_STRENGTHS,
    _MODALITY_SORT_ORDER,
    _MODALITY_TO_UNION_TYPE_ID,
    _resolve_pose_path,
)
from .image_processing import (
    _apply_mask_cutout_to_image_tensor,
    _center_crop_fit_image_tensor,
    _composite_rgba_with_transform,
    _extract_canny_rgba,
    _pad_fit_image_tensor,
    _preprocess_canny_tensor,
)

# ==============================================================================
# 1. GENERATION-TIME #000000 POSE & ASSET COMPOSITING
# ==============================================================================

def _resolve_box_z_index(box: Dict[str, Any]) -> Tuple[int, int, int]:
    """
    Sort key ensuring Global (id == 0, z_index == 0) renders strictly first,
    followed by Regional Boxes 1..6 ordered by z_index (BG=10 < MG=20 < FG=30
    or explicit numeric z_index).
    """
    try:
        bid = int(box.get("id", 1))
    except Exception:
        bid = 1

    if bid == 0:
        return (0, 0, 0)

    raw_z = box.get("z_index")
    if raw_z is not None and raw_z != "":
        try:
            z_val = int(raw_z)
        except Exception:
            z_val = _DEPTH_TO_ZINDEX.get(str(box.get("depth", "FG")).upper(), 30)
    else:
        z_val = _DEPTH_TO_ZINDEX.get(str(box.get("depth", "FG")).upper(), 30)

    return (1, z_val, bid)


def _resolve_box_transform(box: Dict[str, Any]) -> Tuple[float, float, float]:
    """
    Returns clamped (scale, offset_x, offset_y) for a box matching JS canvas math:
    - scale in [0.25, 3.0] (default 1.0)
    - offset_x / offset_y normalized to box width/height (clamped [-2.0, 2.0])
    """
    if not isinstance(box, dict):
        return (1.0, 0.0, 0.0)
    try:
        sc = float(box.get("scale", 1.0))
        if not math.isfinite(sc):
            sc = 1.0
    except Exception:
        sc = 1.0
    try:
        ox = float(box.get("offset_x", 0.0))
        if not math.isfinite(ox):
            ox = 0.0
    except Exception:
        ox = 0.0
    try:
        oy = float(box.get("offset_y", 0.0))
        if not math.isfinite(oy):
            oy = 0.0
    except Exception:
        oy = 0.0
    return (max(0.25, min(3.0, sc)), max(-2.0, min(2.0, ox)), max(-2.0, min(2.0, oy)))


def _compose_pose_canvas(boxes: List[Dict[str, Any]], width: int, height: int) -> Optional[torch.Tensor]:
    """
    Flattens transparent RGBA pose/structure PNGs onto a solid #000000 RGB canvas:
    - Global (id == 0, z_index = 0) renders first (full-frame or [x1, y1, x2, y2]).
    - Regional Boxes 1..6 render next in Z-order (BG=10, MG=20, FG=30 or explicit z_index).
    Uses aspect-locked contain fitting inside each box's bounds.
    Returns [1, H, W, 3] float32 tensor in [0, 1], or None if no pose layers are drawn.
    """
    pose_boxes = [b for b in (boxes or []) if isinstance(b, dict) and b.get("pose_file")]
    if not pose_boxes:
        return None

    sorted_boxes = sorted(pose_boxes, key=_resolve_box_z_index)
    canvas_img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    any_drawn = False

    for b in sorted_boxes:
        pose_file = str(b.get("pose_file", "")).strip()
        pose_source = str(b.get("pose_source", "")).strip().lower() or None
        pose_path = _resolve_pose_path(pose_file, source=pose_source)
        if not pose_path:
            continue

        coords = b.get("coords")
        if not isinstance(coords, (list, tuple)) or len(coords) != 4:
            coords = [0.0, 0.0, 1.0, 1.0]

        x1, y1, x2, y2 = [float(v) for v in coords]
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1

        bx1 = max(0, min(width - 1, int(round(x1 * width))))
        by1 = max(0, min(height - 1, int(round(y1 * height))))
        bx2 = max(bx1 + 1, min(width, int(round(x2 * width))))
        by2 = max(by1 + 1, min(height, int(round(y2 * height))))
        bw, bh = bx2 - bx1, by2 - by1

        try:
            pose_pil = Image.open(pose_path).convert("RGBA")
            pw, ph = pose_pil.size
            if pw <= 0 or ph <= 0:
                continue

            user_scale, off_x, off_y = _resolve_box_transform(b)
            _composite_rgba_with_transform(
                canvas_img, pose_pil, bx1, by1, bw, bh,
                user_scale=user_scale, offset_x=off_x, offset_y=off_y,
            )
            any_drawn = True
        except Exception as e:
            print(f"[SSG Puppeteer Warning] Failed compositing pose '{pose_path}': {e}")

    if not any_drawn:
        return None

    rgb_np = np.array(canvas_img.convert("RGB")).astype(np.float32) / 255.0
    return torch.from_numpy(rgb_np).unsqueeze(0)


def _is_union_controlnet(cnet, cn_name: str = "") -> bool:
    low = str(cn_name or "").lower()
    if "union" in low or "promax" in low:
        return True
    ctrl_model = getattr(cnet, "control_model", None)
    if ctrl_model is not None and getattr(ctrl_model, "num_control_type", None):
        return True
    return False


def _apply_union_control_type(cnet, modality: str, cn_name: str = ""):
    """
    Sets ComfyUI's Union ControlNet type hint (matching SetUnionControlNetType)
    on a shallow copy of the ControlNet so a single Union checkpoint can be
    stacked across openpose / depth / canny / lineart / tile cleanly.
    """
    if cnet is None or not _is_union_controlnet(cnet, cn_name):
        return cnet
    mod_low = str(modality or "").strip().lower()
    type_id = _MODALITY_TO_UNION_TYPE_ID.get(mod_low, -1)
    if type_id < 0 or not hasattr(cnet, "copy") or not hasattr(cnet, "set_extra_arg"):
        return cnet
    try:
        typed_cnet = cnet.copy()
        typed_cnet.set_extra_arg("control_type", [type_id])
        return typed_cnet
    except Exception as e:
        print(f"[SSG Puppeteer Warning] Failed setting Union ControlNet type '{mod_low}': {e}")
        return cnet


def _infer_modality_from_rel_path(rel_path: str) -> str:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    for seg in clean.split("/")[:-1]:
        low = seg.strip().lower()
        if low in KNOWN_POSE_MODALITIES:
            return low
    base = os.path.splitext(os.path.basename(clean))[0].lower()
    for m in ("dwpose", "openpose", "depth", "lineart", "canny", "softedge", "scribble", "normal", "segment", "tile"):
        if m in base:
            return m
    if "bone_structure" in base:
        return "dwpose"
    return "pose"


def _collect_enabled_box_modalities(boxes: List[Dict[str, Any]]) -> List[str]:
    """
    Returns ordered list of modality keys explicitly enabled across boxes.
    Returns [] for legacy single-pose workflows that do not carry a `modalities` dict.
    """
    found = set()
    for b in (boxes or []):
        if not isinstance(b, dict):
            continue
        mods = b.get("modalities")
        if not isinstance(mods, dict):
            continue
        for mod_key, mod_cfg in mods.items():
            if not isinstance(mod_cfg, dict):
                continue
            if mod_cfg.get("enabled", False) and str(mod_cfg.get("file") or "").strip():
                found.add(str(mod_key).strip().lower())
    return sorted(found, key=lambda m: (_MODALITY_SORT_ORDER.get(m, 99), m))


def _compose_modality_canvas(
    boxes: List[Dict[str, Any]],
    modality: str,
    width: int,
    height: int
) -> Tuple[Optional[torch.Tensor], float, int]:
    """
    Composites all boxes that have `modality` enabled onto a #000000 RGB canvas.
    Cleanly skips boxes whose sibling file is missing or not enabled and logs a
    clear warning without crashing.
    Returns (tensor_or_None, effective_modality_strength, drawn_box_count).
    """
    mod_low = str(modality or "").strip().lower()
    sorted_boxes = sorted(
        [b for b in (boxes or []) if isinstance(b, dict)],
        key=_resolve_box_z_index,
    )
    canvas_img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    drawn = 0
    strengths: List[float] = []

    for b in sorted_boxes:
        mods = b.get("modalities")
        if not isinstance(mods, dict):
            continue
        entry = None
        for k, v in mods.items():
            if str(k).strip().lower() == mod_low and isinstance(v, dict):
                entry = v
                break
        if not entry or not entry.get("enabled", False):
            continue

        rel_file = str(entry.get("file") or "").strip()
        pose_source = str(entry.get("source") or b.get("pose_source") or "").strip().lower() or None
        if not rel_file:
            print(f"[SSG Puppeteer Warning] Modality '{mod_low}' has no file for box {b.get('id', '?')}; skipping.")
            continue

        pose_path = _resolve_pose_path(rel_file, source=pose_source)
        if not pose_path:
            print(f"[SSG Puppeteer Warning] Missing sibling file '{rel_file}' for modality '{mod_low}' (box {b.get('id', '?')}); skipping cleanly.")
            continue

        coords = b.get("coords")
        if not isinstance(coords, (list, tuple)) or len(coords) != 4:
            coords = [0.0, 0.0, 1.0, 1.0]
        x1, y1, x2, y2 = [float(v) for v in coords]
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1

        bx1 = max(0, min(width - 1, int(round(x1 * width))))
        by1 = max(0, min(height - 1, int(round(y1 * height))))
        bx2 = max(bx1 + 1, min(width, int(round(x2 * width))))
        by2 = max(by1 + 1, min(height, int(round(y2 * height))))
        bw, bh = bx2 - bx1, by2 - by1

        try:
            pose_pil = Image.open(pose_path).convert("RGBA")
            pw, ph = pose_pil.size
            if pw <= 0 or ph <= 0:
                continue
            user_scale, off_x, off_y = _resolve_box_transform(b)
            _composite_rgba_with_transform(
                canvas_img, pose_pil, bx1, by1, bw, bh,
                user_scale=user_scale, offset_x=off_x, offset_y=off_y,
            )
            drawn += 1
            raw_str = entry.get("strength", _MODALITY_DEFAULT_STRENGTHS.get(mod_low, 0.80))
            strengths.append(max(0.0, min(2.0, float(raw_str))))
        except Exception as e:
            print(f"[SSG Puppeteer Warning] Failed compositing modality '{mod_low}' file '{pose_path}': {e}")

    if drawn == 0:
        return (None, 1.0, 0)

    avg_strength = sum(strengths) / float(len(strengths)) if strengths else 1.0
    rgb_np = np.array(canvas_img.convert("RGB")).astype(np.float32) / 255.0
    return (torch.from_numpy(rgb_np).unsqueeze(0), avg_strength, drawn)


def _load_asset_as_tensor(
    asset_name: str,
    width: int,
    height: int,
    source: Optional[str] = None,
    auto_canny: bool = False
) -> Optional[torch.Tensor]:
    asset_path = _resolve_pose_path(asset_name, source=source)
    if not asset_path:
        return None
    try:
        pil = Image.open(asset_path).convert("RGBA")
        if auto_canny:
            pil = _extract_canny_rgba(pil)
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 255))
        pw, ph = pil.size
        if pw <= 0 or ph <= 0:
            return None
        scale = min(width / float(pw), height / float(ph))
        nw = max(1, int(round(pw * scale)))
        nh = max(1, int(round(ph * scale)))
        resized = pil.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.alpha_composite(resized, dest=((width - nw) // 2, (height - nh) // 2))
        rgb_np = np.array(canvas.convert("RGB")).astype(np.float32) / 255.0
        return torch.from_numpy(rgb_np).unsqueeze(0)
    except Exception as e:
        print(f"[SSG Puppeteer Warning] Failed loading asset '{asset_name}': {e}")
        return None


def _extract_active_bank_payload(cfg: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    active_bank_key = str(cfg.get("active_slot", "A")).strip().upper()
    banks = cfg.get("banks")
    raw_slots = cfg.get("slots")
    raw_boxes = cfg.get("boxes")

    slots_list: List[Dict[str, Any]] = []
    boxes_list: List[Dict[str, Any]] = []

    if isinstance(raw_slots, list):
        slots_list = raw_slots
    elif isinstance(raw_slots, dict) and active_bank_key in raw_slots:
        bank_obj = raw_slots.get(active_bank_key) or {}
        if isinstance(bank_obj, dict):
            slots_list = bank_obj.get("controlnet_slots") or bank_obj.get("slots") or []
            if not raw_boxes:
                raw_boxes = bank_obj.get("boxes")
    elif isinstance(banks, dict) and active_bank_key in banks:
        bank_obj = banks.get(active_bank_key) or {}
        if isinstance(bank_obj, dict):
            slots_list = bank_obj.get("controlnet_slots") or bank_obj.get("slots") or []
            if not raw_boxes:
                raw_boxes = bank_obj.get("boxes")

    if isinstance(raw_boxes, list):
        boxes_list = raw_boxes

    return slots_list, boxes_list


def _has_active_image_ref_slot(slots: Any) -> bool:
    if not isinstance(slots, list):
        return False
    return any(
        isinstance(s, dict)
        and s.get("enabled", True)
        and not s.get("muted", False)
        and str(s.get("source") or "").strip().lower() == "image_ref"
        for s in slots
    )


_SLOT_TYPE_TO_MODALITIES = {
    "pose": ("dwpose", "openpose", "pose"),
    "depth": ("depth",),
    "canny": ("canny",),
    "lineart": ("lineart", "canny"),
    "softedge": ("softedge", "scribble"),
    "tile": ("tile",),
}


def _apply_controlnet_layer(
    cn_apply_node,
    out_pos,
    out_neg,
    base_cnet,
    cn_name: str,
    hint_img,
    modality_hint: str,
    eff_strength: float,
    slot_strength: float,
    start_pct: float,
    end_pct: float,
    slot_source: str,
    vae=None,
) -> Tuple[Any, Any, Optional[Dict[str, Any]]]:
    if base_cnet is None or hint_img is None or cn_apply_node is None:
        return (out_pos, out_neg, None)
    typed_cnet = _apply_union_control_type(base_cnet, modality_hint, cn_name=cn_name)
    apply_kwargs = {
        "positive": out_pos,
        "negative": out_neg,
        "control_net": typed_cnet,
        "image": hint_img,
        "strength": eff_strength,
        "start_percent": start_pct,
        "end_percent": end_pct,
    }
    if vae is not None:
        apply_kwargs["vae"] = vae
    try:
        new_pos, new_neg = cn_apply_node.apply_controlnet(**apply_kwargs)
    except TypeError:
        apply_kwargs.pop("vae", None)
        new_pos, new_neg = cn_apply_node.apply_controlnet(**apply_kwargs)
    summary = {
        "type": modality_hint,
        "controlnet_name": cn_name,
        "source": slot_source,
        "strength": round(eff_strength, 3),
        "slot_strength": round(slot_strength, 3),
        "start_step": round(start_pct, 3),
        "end_step": round(end_pct, 3),
    }
    return (new_pos, new_neg, summary)


def _apply_stage_modalities_for_slot(
    cn_apply_node,
    out_pos,
    out_neg,
    base_cnet,
    cn_name: str,
    slot_type: str,
    enabled_modalities: List[str],
    discrete_stage_slot_types: set,
    get_mod_canvas,
    slot_strength: float,
    master_strength: float,
    start_pct: float,
    end_pct: float,
    vae=None,
) -> Tuple[Any, Any, List[Dict[str, Any]], bool]:
    """
    Handles multi-modality ControlNet stacking for stage_canvas slots.
    Returns (out_pos, out_neg, summaries, handled_flag).
    """
    summaries: List[Dict[str, Any]] = []
    is_union = _is_union_controlnet(base_cnet, cn_name)
    if is_union and slot_type == "pose":
        for mod_key in enabled_modalities:
            if mod_key in discrete_stage_slot_types:
                continue
            mod_tensor, mod_str, drawn_cnt = get_mod_canvas(mod_key)
            if mod_tensor is None or drawn_cnt == 0:
                print(f"[SSG Puppeteer Warning] Modality '{mod_key}' has no valid layers; skipping cleanly.")
                continue
            eff_str = max(0.0, min(2.0, slot_strength * mod_str * float(master_strength)))
            out_pos, out_neg, summ = _apply_controlnet_layer(
                cn_apply_node, out_pos, out_neg, base_cnet, cn_name, mod_tensor,
                mod_key, eff_str, slot_strength, start_pct, end_pct, f"stage_canvas:{mod_key}", vae=vae
            )
            if summ:
                summaries.append(summ)
        return (out_pos, out_neg, summaries, True)

    cand_mods = _SLOT_TYPE_TO_MODALITIES.get(slot_type, (slot_type,))
    matched_mod = next((m for m in cand_mods if m in enabled_modalities), None)
    if matched_mod:
        mod_tensor, mod_str, drawn_cnt = get_mod_canvas(matched_mod)
        if mod_tensor is not None and drawn_cnt > 0:
            eff_str = max(0.0, min(2.0, slot_strength * mod_str * float(master_strength)))
            out_pos, out_neg, summ = _apply_controlnet_layer(
                cn_apply_node, out_pos, out_neg, base_cnet, cn_name, mod_tensor,
                matched_mod, eff_str, slot_strength, start_pct, end_pct, f"stage_canvas:{matched_mod}", vae=vae
            )
            if summ:
                summaries.append(summ)
        else:
            print(f"[SSG Puppeteer Warning] Modality '{matched_mod}' missing for slot '{cn_name}'; skipping cleanly.")
        return (out_pos, out_neg, summaries, True)

    if slot_type != "pose":
        print(f"[SSG Puppeteer Warning] Modality '{slot_type}' not enabled on active pose; skipping slot '{cn_name}'.")
        return (out_pos, out_neg, summaries, True)
    return (out_pos, out_neg, summaries, False)


def _resolve_legacy_slot_hint(
    slot: Dict[str, Any],
    slot_type: str,
    slot_source: str,
    auto_preprocess: bool,
    shared_boxes: List[Dict[str, Any]],
    pose_canvas_tensor,
    image_ref,
    canny_ref_cache,
    target_w: int,
    target_h: int,
    ref_mode: str = "ratio_lock",
    mask_ref=None,
):
    hint_image, modality_hint = None, slot_type
    if slot_source == "stage_canvas":
        hint_image = pose_canvas_tensor
        first_pose = next((str(b.get("pose_file", "")) for b in (shared_boxes or []) if isinstance(b, dict) and b.get("pose_file")), "")
        if first_pose and slot_type == "pose":
            modality_hint = _infer_modality_from_rel_path(first_pose)
        if hint_image is not None and slot_type == "canny" and auto_preprocess and modality_hint not in ("canny", "lineart"):
            hint_image = _preprocess_canny_tensor(hint_image)
    elif slot_source == "image_ref" and image_ref is not None:
        if ref_mode == "character_mask":
            global_box = next((b for b in (shared_boxes or []) if isinstance(b, dict) and int(b.get("id", -1)) == 0), None)
            g_scale, g_ox, g_oy = _resolve_box_transform(global_box)
            has_usable_mask = mask_ref is not None and torch.is_tensor(mask_ref) and mask_ref.numel() > 0 and float(mask_ref.detach().float().max().item()) > 0.001
            if has_usable_mask:
                base_ref = _apply_mask_cutout_to_image_tensor(
                    image_ref, mask_ref, target_w, target_h,
                    scale=g_scale, offset_x=g_ox, offset_y=g_oy,
                )
            else:
                print("[SSG Puppeteer Warning] Character Mask mode active, but mask_ref is empty; falling back to pad/fit.")
                base_ref = _pad_fit_image_tensor(image_ref, target_w, target_h)
        else:
            base_ref = _center_crop_fit_image_tensor(image_ref, target_w, target_h)
        if slot_type == "canny" and auto_preprocess and base_ref is not None:
            if canny_ref_cache is None:
                canny_ref_cache = _preprocess_canny_tensor(base_ref)
            hint_image = canny_ref_cache
        else:
            hint_image = base_ref
    elif slot_source == "asset":
        asset_name = str(slot.get("asset_name") or slot.get("pose_file") or "").strip()
        asset_source = str(slot.get("asset_source") or "").strip().lower() or None
        if asset_name:
            inferred = _infer_modality_from_rel_path(asset_name)
            modality_hint = inferred if (slot_type == "pose" and inferred) else slot_type
            hint_image = _load_asset_as_tensor(
                asset_name, target_w, target_h, source=asset_source,
                auto_canny=(slot_type == "canny" and auto_preprocess and inferred not in ("canny", "lineart")),
            )
    return (hint_image, modality_hint, canny_ref_cache)
