# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/image_processing.py
# Status: Modality-Safe Pose Image Conversion, Background Keying, Canny/Mask Preprocessing & Batch Conversion Helpers for SSG Puppeteer.
# ==========================================================================

import io
import os
import re
import torch
import numpy as np
from collections import deque
from PIL import Image, ImageFilter, ImageOps
from typing import Dict, Any, List, Optional, Tuple

from .library import (
    KNOWN_POSE_MODALITIES,
    USER_POSE_MODALITIES,
    USER_POSE_TIERS,
    _POSE_IMAGE_EXTS,
    _get_user_poses_dir,
    _parse_pose_rel_path,
    cv2,
    ensure_user_pose_folder_structure,
)

# ==============================================================================
# 1. EDGE EXTRACTION, LETTERBOXING, MASK CUTOUT & RGBA TRANSFORM
# ==============================================================================

def _extract_canny_edges_mask(pil_img: Image.Image) -> np.ndarray:
    gray_pil = pil_img.convert("L")
    gray_np = np.array(gray_pil, dtype=np.uint8)
    if cv2 is not None:
        blurred = cv2.GaussianBlur(gray_np, (3, 3), 0)
        return cv2.Canny(blurred, 80, 180)
    edges_np = np.array(gray_pil.filter(ImageFilter.FIND_EDGES), dtype=np.uint8)
    return np.where(edges_np > 28, 255, 0).astype(np.uint8)


def _extract_canny_rgba(pil_img: Image.Image) -> Image.Image:
    edges = _extract_canny_edges_mask(pil_img)
    h, w = edges.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    mask = edges > 0
    rgba[mask, 0] = 255
    rgba[mask, 1] = 255
    rgba[mask, 2] = 255
    rgba[mask, 3] = edges[mask]
    return Image.fromarray(rgba, mode="RGBA")


def _preprocess_canny_tensor(image_tensor: torch.Tensor) -> torch.Tensor:
    if image_tensor is None or not torch.is_tensor(image_tensor):
        return image_tensor
    batch = image_tensor.unsqueeze(0) if image_tensor.ndim == 3 else image_tensor
    out_frames = []
    for i in range(batch.shape[0]):
        arr = np.clip(batch[i].detach().cpu().numpy() * 255.0, 0, 255).astype(np.uint8)
        pil = Image.fromarray(arr, mode="RGBA").convert("RGB") if arr.shape[-1] == 4 else Image.fromarray(arr[:, :, :3], mode="RGB")
        edges = _extract_canny_edges_mask(pil)
        rgb = np.stack([edges, edges, edges], axis=-1).astype(np.float32) / 255.0
        out_frames.append(torch.from_numpy(rgb))
    return torch.stack(out_frames, dim=0)


def _pad_fit_image_tensor(
    image_tensor: Optional[torch.Tensor],
    target_w: int,
    target_h: int,
) -> Optional[torch.Tensor]:
    """
    Letterboxes/pads an IMAGE tensor onto a #000000 (target_h, target_w) canvas
    preserving aspect ratio so pinned reference images cannot override target
    output dimensions or distort the skeletal pose layout.
    """
    if image_tensor is None or not torch.is_tensor(image_tensor):
        return None
    tw = max(1, int(target_w))
    th = max(1, int(target_h))
    batch = image_tensor.unsqueeze(0) if image_tensor.ndim == 3 else image_tensor
    if batch.ndim != 4 or batch.shape[0] == 0:
        return None
    if batch.shape[1] == th and batch.shape[2] == tw and batch.shape[3] == 3:
        return batch

    out_frames: List[torch.Tensor] = []
    for i in range(batch.shape[0]):
        arr = np.clip(batch[i].detach().cpu().numpy() * 255.0, 0, 255).astype(np.uint8)
        if arr.shape[-1] == 4:
            pil = Image.fromarray(arr, mode="RGBA")
        else:
            pil = Image.fromarray(arr[:, :, :3], mode="RGB").convert("RGBA")
        pw, ph = pil.size
        if pw <= 0 or ph <= 0:
            continue
        canvas = Image.new("RGBA", (tw, th), (0, 0, 0, 255))
        if pw == tw and ph == th:
            canvas.alpha_composite(pil, dest=(0, 0))
        else:
            scale = min(tw / float(pw), th / float(ph))
            nw = max(1, min(tw, int(round(pw * scale))))
            nh = max(1, min(th, int(round(ph * scale))))
            resized = pil.resize((nw, nh), Image.Resampling.LANCZOS)
            canvas.alpha_composite(resized, dest=((tw - nw) // 2, (th - nh) // 2))
        rgb_np = np.array(canvas.convert("RGB"), dtype=np.float32) / 255.0
        out_frames.append(torch.from_numpy(rgb_np))

    if not out_frames:
        return None
    return torch.stack(out_frames, dim=0)


def _composite_rgba_with_transform(
    canvas_img: Image.Image,
    pose_pil: Image.Image,
    bx1: int,
    by1: int,
    bw: int,
    bh: int,
    user_scale: float = 1.0,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> None:
    """
    Composites RGBA `pose_pil` into box `[bx1, by1, bx1+bw, by1+bh]` on `canvas_img`
    using contain fitting * user_scale + normalized offset relative to box center,
    with hard boundary clipping to the box rect (parity with CSS overflow:hidden).
    """
    pw, ph = pose_pil.size
    if pw <= 0 or ph <= 0 or bw <= 0 or bh <= 0:
        return
    base_scale = min(bw / float(pw), bh / float(ph))
    eff_scale = base_scale * max(0.25, min(3.0, float(user_scale)))
    new_w = max(1, int(round(pw * eff_scale)))
    new_h = max(1, int(round(ph * eff_scale)))
    resized = pose_pil.resize((new_w, new_h), Image.Resampling.LANCZOS)

    cx = (bw / 2.0) + (float(offset_x) * bw)
    cy = (bh / 2.0) + (float(offset_y) * bh)
    local_x = int(round(cx - (new_w / 2.0)))
    local_y = int(round(cy - (new_h / 2.0)))

    # Hard clip against box bounds [0, 0, bw, bh]
    vis_x1 = max(0, local_x)
    vis_y1 = max(0, local_y)
    vis_x2 = min(bw, local_x + new_w)
    vis_y2 = min(bh, local_y + new_h)
    if vis_x2 <= vis_x1 or vis_y2 <= vis_y1:
        return

    src_x1 = vis_x1 - local_x
    src_y1 = vis_y1 - local_y
    src_x2 = src_x1 + (vis_x2 - vis_x1)
    src_y2 = src_y1 + (vis_y2 - vis_y1)
    cropped = resized.crop((src_x1, src_y1, src_x2, src_y2))

    canvas_img.alpha_composite(cropped, dest=(bx1 + vis_x1, by1 + vis_y1))


def _center_crop_fit_image_tensor(
    image_tensor: Optional[torch.Tensor],
    target_w: int,
    target_h: int,
) -> Optional[torch.Tensor]:
    """Mode 1 (Ratio-Lock / Full Frame): Scales & center-crops to fill (target_h, target_w)."""
    if image_tensor is None or not torch.is_tensor(image_tensor):
        return None
    tw = max(1, int(target_w))
    th = max(1, int(target_h))
    batch = image_tensor.unsqueeze(0) if image_tensor.ndim == 3 else image_tensor
    if batch.ndim != 4 or batch.shape[0] == 0:
        return None
    target_ar = tw / float(th)
    out_frames: List[torch.Tensor] = []
    for i in range(batch.shape[0]):
        arr = np.clip(batch[i].detach().cpu().numpy() * 255.0, 0, 255).astype(np.uint8)
        pil = Image.fromarray(arr[:, :, :3], mode="RGB")
        pw, ph = pil.size
        if pw <= 0 or ph <= 0:
            continue
        cur_ar = pw / float(ph)
        if abs(cur_ar - target_ar) > 1e-4:
            if cur_ar > target_ar:
                crop_w = max(1, int(round(ph * target_ar)))
                left = max(0, (pw - crop_w) // 2)
                pil = pil.crop((left, 0, left + crop_w, ph))
            else:
                crop_h = max(1, int(round(pw / target_ar)))
                top = max(0, (ph - crop_h) // 2)
                pil = pil.crop((0, top, pw, top + crop_h))
        if pil.size != (tw, th):
            pil = pil.resize((tw, th), Image.Resampling.LANCZOS)
        rgb_np = np.array(pil, dtype=np.float32) / 255.0
        out_frames.append(torch.from_numpy(rgb_np))
    return torch.stack(out_frames, dim=0) if out_frames else None


def _apply_mask_cutout_to_image_tensor(
    image_tensor: Optional[torch.Tensor],
    mask_tensor: Optional[torch.Tensor],
    target_w: int,
    target_h: int,
    scale: float = 1.0,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> Optional[torch.Tensor]:
    """Mode 2 (Character Mask / Cutout): Isolates subject onto #000000 with zoom/pan."""
    if image_tensor is None or not torch.is_tensor(image_tensor):
        return None
    tw = max(1, int(target_w))
    th = max(1, int(target_h))
    batch = image_tensor.unsqueeze(0) if image_tensor.ndim == 3 else image_tensor
    if batch.ndim != 4 or batch.shape[0] == 0:
        return None
    mask_batch = None
    if mask_tensor is not None and torch.is_tensor(mask_tensor) and mask_tensor.numel() > 0:
        m = mask_tensor.detach().cpu().float()
        if m.ndim == 2:
            m = m.unsqueeze(0)
        elif m.ndim == 4 and m.shape[1] == 1:
            m = m.squeeze(1)
        elif m.ndim == 4 and m.shape[-1] == 1:
            m = m.squeeze(-1)
        if m.ndim == 3 and float(m.max().item()) > 0.001:
            mask_batch = m

    out_frames: List[torch.Tensor] = []
    for i in range(batch.shape[0]):
        arr = np.clip(batch[i].detach().cpu().numpy()[:, :, :3] * 255.0, 0, 255).astype(np.uint8)
        fh, fw = arr.shape[:2]
        if fw <= 0 or fh <= 0:
            continue
        if mask_batch is not None:
            mi = mask_batch[i if i < mask_batch.shape[0] else 0]
            m_pil = Image.fromarray(np.clip(mi.numpy() * 255.0, 0, 255).astype(np.uint8), mode="L")
            if m_pil.size != (fw, fh):
                m_pil = m_pil.resize((fw, fh), Image.Resampling.BILINEAR)
            alpha_np = np.array(m_pil, dtype=np.uint8)
        else:
            alpha_np = np.full((fh, fw), 255, dtype=np.uint8)

        subj_pil = Image.fromarray(np.dstack([arr, alpha_np]), mode="RGBA")
        canvas_img = Image.new("RGBA", (tw, th), (0, 0, 0, 255))
        _composite_rgba_with_transform(
            canvas_img, subj_pil, 0, 0, tw, th,
            user_scale=scale, offset_x=offset_x, offset_y=offset_y,
        )
        rgb_np = np.array(canvas_img.convert("RGB"), dtype=np.float32) / 255.0
        out_frames.append(torch.from_numpy(rgb_np))
    return torch.stack(out_frames, dim=0) if out_frames else None


def _compute_border_stats(arr: np.ndarray) -> Dict[str, float]:
    h, w = arr.shape[:2]
    if h == 0 or w == 0:
        return {
            "near_black_ratio": 0.0,
            "near_white_ratio": 0.0,
            "opaque_ratio": 0.0,
            "transparent_ratio": 0.0,
            "border_luma_mean": 0.0,
            "image_transparent_ratio": 0.0,
        }
    border = np.concatenate([arr[0, :, :], arr[h - 1, :, :], arr[:, 0, :], arr[:, w - 1, :]], axis=0)
    total = float(len(border)) if len(border) > 0 else 1.0
    border_opaque = border[:, 3] > 20
    near_black_border = (border[:, 0] < 18) & (border[:, 1] < 18) & (border[:, 2] < 18) & border_opaque
    near_white_border = (border[:, 0] > 235) & (border[:, 1] > 235) & (border[:, 2] > 235) & border_opaque
    opaque_pixels = border[border_opaque]
    border_luma_mean = float(np.mean(opaque_pixels[:, :3])) if len(opaque_pixels) > 0 else 0.0
    return {
        "near_black_ratio": float(np.sum(near_black_border)) / total,
        "near_white_ratio": float(np.sum(near_white_border)) / total,
        "opaque_ratio": float(np.sum(border_opaque)) / total,
        "transparent_ratio": float(np.sum(~border_opaque)) / total,
        "border_luma_mean": border_luma_mean,
        "image_transparent_ratio": float(np.mean(arr[:, :, 3] < 20)),
    }


def _key_near_black_rgba(
    rgba_img: Image.Image,
    black_thresh: int = 18,
    feather_max: int = 32,
) -> Image.Image:
    """
    Keys out near-black pixels (R,G,B < black_thresh) to alpha=0 with an
    idempotent soft alpha feather up to RGB < feather_max.
    Used for DWPose / OpenPose / Pose / Canny / white-on-black LineArt.
    """
    arr = np.array(rgba_img.convert("RGBA"), dtype=np.uint8)
    h, w = arr.shape[:2]
    if h == 0 or w == 0:
        return rgba_img.convert("RGBA")

    out = arr.copy()
    rgb_max = np.max(out[:, :, :3], axis=-1)
    is_black = (out[:, :, 0] < black_thresh) & (out[:, :, 1] < black_thresh) & (out[:, :, 2] < black_thresh)
    out[is_black, 3] = 0

    span = float(max(1, feather_max - black_thresh))
    fringe = (~is_black) & (rgb_max < feather_max) & (out[:, :, 3] > 0)
    if np.any(fringe):
        scale = np.clip((rgb_max[fringe].astype(np.float32) - float(black_thresh)) / span, 0.0, 1.0)
        target_alpha = np.round(255.0 * scale).astype(np.uint8)
        out[fringe, 3] = np.minimum(out[fringe, 3], target_alpha)
    return Image.fromarray(out, mode="RGBA")


def _strip_lineart_background(rgba_img: Image.Image) -> Tuple[Image.Image, str]:
    """
    Modality-safe background removal for LineArt:
    - Black-on-white LineArt: detects bright borders, inverts RGB so dark ink
      becomes bright white for the #000000 Puppeteer canvas, and keys the
      background cleanly to alpha=0 (NEVER triggers Canny double-outline fallback).
    - White-on-black LineArt (or already transparent): keys near-black pixels
      (R,G,B < 18) with soft feather up to RGB 32.
    """
    rgba = rgba_img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w = arr.shape[:2]
    if h == 0 or w == 0:
        return rgba, "empty"

    stats = _compute_border_stats(arr)
    is_bright_border = (
        stats["near_white_ratio"] > 0.45
        or (stats["opaque_ratio"] > 0.50 and stats["border_luma_mean"] > 220.0)
    )
    if is_bright_border:
        inv = arr.copy()
        inv[:, :, :3] = 255 - inv[:, :, :3]
        return _key_near_black_rgba(Image.fromarray(inv, mode="RGBA")), "inverted_white_bg"

    if stats["near_black_ratio"] > 0.45 or stats["image_transparent_ratio"] > 0.12:
        return _key_near_black_rgba(rgba), "keyed_dark_bg"

    return rgba, "untouched"


def _key_out_dark_background_or_extract(rgba_img: Image.Image) -> Image.Image:
    """
    Legacy 'pose' upload conversion:
    - If >45% of border pixels are near-black (R,G,B < 18), keys out near-black
      pixels to alpha=0 with soft feather up to RGB 32.
    - Otherwise, if already transparent, preserves RGBA cleanly.
    - Otherwise (standard opaque photo), runs Canny/edge extraction fallback.
    """
    rgba = rgba_img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    if arr.shape[0] == 0 or arr.shape[1] == 0:
        return rgba

    stats = _compute_border_stats(arr)
    if stats["near_black_ratio"] > 0.45 or stats["image_transparent_ratio"] > 0.12:
        return _key_near_black_rgba(rgba)

    return _extract_canny_rgba(rgba)


def _border_connected_dark_mask(arr: np.ndarray, black_thresh: int = 18) -> np.ndarray:
    """
    Finds near-black pixels (R,G,B < black_thresh) that are 4-connected to the
    outer image border. Disconnected dark pockets inside the subject remain False.
    """
    h, w = arr.shape[:2]
    dark_bin = (
        (arr[:, :, 0] < black_thresh)
        & (arr[:, :, 1] < black_thresh)
        & (arr[:, :, 2] < black_thresh)
        & (arr[:, :, 3] > 0)
    )
    if not np.any(dark_bin):
        return np.zeros((h, w), dtype=bool)

    if cv2 is not None:
        _, labels = cv2.connectedComponents(dark_bin.astype(np.uint8), connectivity=4)
        border_labels = (
            set(np.unique(labels[0, :]))
            | set(np.unique(labels[h - 1, :]))
            | set(np.unique(labels[:, 0]))
            | set(np.unique(labels[:, w - 1]))
        )
        border_labels.discard(0)
        if not border_labels:
            return np.zeros((h, w), dtype=bool)
        return np.isin(labels, list(border_labels))

    visited = np.zeros((h, w), dtype=bool)
    q: deque = deque()
    for x in range(w):
        if dark_bin[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if dark_bin[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(1, h - 1):
        if dark_bin[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if dark_bin[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and dark_bin[cy - 1, cx] and not visited[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and dark_bin[cy + 1, cx] and not visited[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and dark_bin[cy, cx - 1] and not visited[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and dark_bin[cy, cx + 1] and not visited[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))
    return visited


def _strip_depth_background(
    rgba_img: Image.Image,
    black_thresh: int = 18,
    feather_max: int = 32,
) -> Tuple[Image.Image, str]:
    """
    Modality-safe Depth cleanup:
    - Never runs global black-keying (which would punch holes inside dark subject regions).
    - If outer borders are dark/uniform (near_black_ratio >= 0.45), runs a
      border-connected flood-fill from outer image edges so ONLY connected
      near-black background pixels become transparent, plus a 1px outer fringe feather.
    - If borders are already transparent, returns idempotently.
    - If borders are not dark/uniform, leaves the Depth image solid (un-keyed).
    """
    rgba = rgba_img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w = arr.shape[:2]
    if h == 0 or w == 0:
        return rgba, "empty"

    stats = _compute_border_stats(arr)
    if stats["transparent_ratio"] > 0.45:
        return rgba, "already_transparent"

    if stats["near_black_ratio"] < 0.45:
        return rgba, "solid_unkeyed"

    bg_mask = _border_connected_dark_mask(arr, black_thresh=black_thresh)
    if not np.any(bg_mask):
        return rgba, "solid_unkeyed"

    out = arr.copy()
    out[bg_mask, 3] = 0

    dilated = np.zeros_like(bg_mask)
    dilated[:-1, :] |= bg_mask[1:, :]
    dilated[1:, :] |= bg_mask[:-1, :]
    dilated[:, :-1] |= bg_mask[:, 1:]
    dilated[:, 1:] |= bg_mask[:, :-1]
    rgb_max = np.max(out[:, :, :3], axis=-1)
    fringe = dilated & (~bg_mask) & (rgb_max < feather_max) & (out[:, :, 3] > 0)
    if np.any(fringe):
        span = float(max(1, feather_max - black_thresh))
        scale = np.clip((rgb_max[fringe].astype(np.float32) - float(black_thresh)) / span, 0.0, 1.0)
        target_alpha = np.round(255.0 * scale).astype(np.uint8)
        out[fringe, 3] = np.minimum(out[fringe, 3], target_alpha)

    return Image.fromarray(out, mode="RGBA"), "flood_filled"


def _resize_only_pose(rgba_img: Image.Image, max_dim: int = 1024) -> Image.Image:
    rgba = rgba_img.convert("RGBA")
    cw, ch = rgba.size
    if cw > 0 and ch > 0 and max(cw, ch) > max_dim:
        scale = float(max_dim) / float(max(cw, ch))
        rgba = rgba.resize(
            (max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))),
            Image.Resampling.LANCZOS,
        )
    return rgba


def _autocrop_and_resize_pose(rgba_img: Image.Image, margin_ratio: float = 0.04, max_dim: int = 1024) -> Image.Image:
    arr = np.array(rgba_img, dtype=np.uint8)
    h, w = arr.shape[:2]
    ys, xs = np.where(arr[:, :, 3] > 8)

    if len(xs) > 0 and len(ys) > 0:
        x1, x2 = int(xs.min()), int(xs.max()) + 1
        y1, y2 = int(ys.min()), int(ys.max()) + 1
        cw, ch = x2 - x1, y2 - y1
        pad_x = max(2, int(round(cw * margin_ratio)))
        pad_y = max(2, int(round(ch * margin_ratio)))
        cropped = rgba_img.crop((max(0, x1 - pad_x), max(0, y1 - pad_y), min(w, x2 + pad_x), min(h, y2 + pad_y)))
    else:
        cropped = rgba_img

    return _resize_only_pose(cropped, max_dim=max_dim)


def convert_pose_image_for_modality(
    pil_img: Image.Image,
    modality: str = "dwpose",
    autocrop: bool = False,
    max_dim: int = 1024,
    margin_ratio: float = 0.04,
    allow_canny_fallback: bool = False,
) -> Tuple[Image.Image, str]:
    """
    Modality-safe RGBA conversion dispatcher:
    - dwpose / openpose / pose: keys out near-black (R,G,B < 18) with soft feather
      up to RGB 32. Only runs Canny fallback on opaque photos when allow_canny_fallback=True.
    - canny: keys out near-black for existing white-on-black Canny maps (never
      double-outlining); handles black-on-white maps cleanly; only extracts Canny
      edges from an opaque photo when allow_canny_fallback=True.
    - lineart: detects bright borders (black-on-white LineArt) and inverts/keys
      white background cleanly to alpha=0, or keys near-black on white-on-black
      LineArt — never triggers Canny double-outline fallback.
    - depth: border-connected flood-fill from outer edges (or leaves solid if
      borders are not dark/uniform) — never punches holes inside subjects.
    - raw: preserves RGBA untouched.
    """
    rgba = pil_img.convert("RGBA")
    mod = str(modality or "dwpose").strip().lower()
    arr = np.array(rgba, dtype=np.uint8)
    stats = _compute_border_stats(arr)

    if mod == "raw":
        cleaned, action = rgba, "raw"
    elif mod == "depth":
        resized_depth = _resize_only_pose(rgba, max_dim=max_dim)
        return _strip_depth_background(resized_depth)
    elif mod == "lineart":
        cleaned, action = _strip_lineart_background(rgba)
    elif mod == "canny":
        if stats["near_black_ratio"] > 0.45 or stats["image_transparent_ratio"] > 0.12:
            cleaned, action = _key_near_black_rgba(rgba), "keyed_dark_bg"
        elif allow_canny_fallback:
            cleaned, action = _extract_canny_rgba(rgba), "extracted_canny"
        else:
            cleaned, action = _strip_lineart_background(rgba)
    elif mod in ("dwpose", "openpose", "pose", "softedge", "scribble"):
        if stats["near_black_ratio"] > 0.45 or stats["image_transparent_ratio"] > 0.12:
            cleaned, action = _key_near_black_rgba(rgba), "keyed_dark_bg"
        elif allow_canny_fallback and mod == "pose":
            cleaned, action = _extract_canny_rgba(rgba), "extracted_canny"
        else:
            cleaned, action = rgba, "untouched"
    else:
        cleaned, action = _key_near_black_rgba(rgba), "keyed_dark_bg"

    if autocrop and mod not in ("depth", "raw"):
        final_img = _autocrop_and_resize_pose(cleaned, margin_ratio=margin_ratio, max_dim=max_dim)
    else:
        final_img = _resize_only_pose(cleaned, max_dim=max_dim)
    return final_img, action


def process_and_save_uploaded_pose(
    image_bytes: bytes,
    filename: str = "uploaded_pose.png",
    convert_mode: str = "dwpose",
    target_dir: Optional[str] = None,
    tier: Optional[str] = None,
) -> Dict[str, Any]:
    mode = str(convert_mode or "dwpose").strip().lower()
    valid_modes = ("dwpose", "openpose", "pose", "depth", "canny", "lineart", "raw")
    if mode not in valid_modes:
        mode = "dwpose"

    safe_tier = "NSFW" if str(tier or "").strip().upper() == "NSFW" else "SFW"
    rel_prefix = ""
    if target_dir:
        dest_dir = target_dir
        os.makedirs(dest_dir, exist_ok=True)
    elif mode in USER_POSE_MODALITIES:
        user_root = ensure_user_pose_folder_structure()
        dest_dir = os.path.join(user_root, safe_tier, mode)
        os.makedirs(dest_dir, exist_ok=True)
        rel_prefix = f"{safe_tier}/{mode}/"
    else:
        dest_dir = _get_user_poses_dir(create=True)
        os.makedirs(dest_dir, exist_ok=True)

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGBA")
    allow_canny = mode in ("pose", "canny")
    autocrop = mode not in ("depth", "raw")
    processed, action = convert_pose_image_for_modality(
        img,
        modality=mode,
        autocrop=autocrop,
        max_dim=1024,
        margin_ratio=0.04,
        allow_canny_fallback=allow_canny,
    )

    raw_stem = os.path.splitext(os.path.basename(str(filename or "uploaded_pose")))[0]
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_stem).strip("_") or "custom_pose"
    candidate = f"{safe_stem}.png"
    out_path = os.path.join(dest_dir, candidate)
    suffix = 1
    while os.path.exists(out_path):
        candidate = f"{safe_stem}_{suffix}.png"
        out_path = os.path.join(dest_dir, candidate)
        suffix += 1

    processed.save(out_path, format="PNG")
    parsed = _parse_pose_rel_path(f"{rel_prefix}{candidate}", "user")
    parsed["width"] = processed.size[0]
    parsed["height"] = processed.size[1]
    return {
        "status": "success",
        "asset": parsed,
        "path": out_path,
        "action": action,
        "modality": mode,
    }


def _detect_modality_from_folder_rel(rel_path: str) -> str:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    for seg in clean.split("/")[:-1]:
        low = seg.strip().lower()
        if low in KNOWN_POSE_MODALITIES:
            return low
    return ""


def _convert_single_pose_file_in_place(
    src_path: str,
    modality: str,
    max_dim: int = 1024,
    autocrop: bool = False,
) -> Tuple[str, str, Optional[str]]:
    """
    Converts one pose asset file in place to a verified RGBA PNG using the
    matching modality-safe converter. Returns (outcome, action, warning_or_None)
    where outcome is 'processed' or 'skipped'.
    """
    dirpath = os.path.dirname(src_path)
    fn = os.path.basename(src_path)
    ext_low = os.path.splitext(fn)[1].lower()

    with Image.open(src_path) as raw_im:
        orig_mode = raw_im.mode
        orig_rgba = ImageOps.exif_transpose(raw_im).convert("RGBA")
        orig_arr = np.array(orig_rgba, dtype=np.uint8)

    converted_img, action = convert_pose_image_for_modality(
        orig_rgba,
        modality=modality,
        autocrop=autocrop,
        max_dim=max_dim,
        allow_canny_fallback=False,
    )
    conv_arr = np.array(converted_img, dtype=np.uint8)

    is_identical_png = (
        ext_low == ".png"
        and orig_mode == "RGBA"
        and orig_arr.shape == conv_arr.shape
        and np.array_equal(orig_arr, conv_arr)
    )
    if is_identical_png:
        return "skipped", f"unchanged:{action}", None

    if ext_low == ".png":
        dest_path = src_path
    else:
        stem = os.path.splitext(fn)[0]
        dest_path = os.path.join(dirpath, f"{stem}.png")
        if os.path.exists(dest_path) and os.path.normcase(dest_path) != os.path.normcase(src_path):
            idx = 1
            while os.path.exists(os.path.join(dirpath, f"{stem}_{idx}.png")):
                idx += 1
            dest_path = os.path.join(dirpath, f"{stem}_{idx}.png")

    tmp_path = f"{dest_path}.ssg_tmp.png"
    try:
        converted_img.save(tmp_path, format="PNG")
        with Image.open(tmp_path) as verify_im:
            if verify_im.mode != "RGBA" or verify_im.size != converted_img.size:
                raise ValueError(f"RGBA verification mismatch ({verify_im.mode}, {verify_im.size})")
        os.replace(tmp_path, dest_path)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise

    warning = None
    if os.path.normcase(dest_path) != os.path.normcase(src_path) and os.path.exists(src_path):
        try:
            os.remove(src_path)
        except OSError as rm_err:
            warning = f"Converted to PNG but could not remove old source '{fn}': {rm_err}"

    return "processed", action, warning


def batch_convert_pose_folder(
    root_dir: str,
    restrict_to_user_subfolders: bool = False,
    max_dim: int = 1024,
    autocrop: bool = False,
) -> Dict[str, Any]:
    """
    Runs modality-safe RGBA PNG conversion in place over all images under `root_dir`.
    When `restrict_to_user_subfolders=True`, scans only the pre-built
    SFW/{dwpose,depth,canny,lineart} and NSFW/{dwpose,depth,canny,lineart} trees.
    Sibling alignment is preserved by default (`autocrop=False`, resize safety `max_dim=1024`).
    """
    if not root_dir or not os.path.isdir(root_dir):
        return {
            "status": "error",
            "error": f"Pose folder does not exist: {root_dir}",
            "processed": 0,
            "skipped": 0,
            "errors": 0,
            "by_folder": {},
            "by_modality": {},
            "anomalies": [],
        }

    scan_targets: List[Tuple[str, str, str]] = []
    if restrict_to_user_subfolders:
        for tier in USER_POSE_TIERS:
            for mod in USER_POSE_MODALITIES:
                sub = os.path.join(root_dir, tier, mod)
                if os.path.isdir(sub):
                    scan_targets.append((f"{tier}/{mod}", mod, sub))
    else:
        scan_targets.append(("", "", root_dir))

    processed = 0
    skipped = 0
    errors = 0
    by_folder: Dict[str, Dict[str, Any]] = {}
    by_modality: Dict[str, Dict[str, Any]] = {}
    anomalies: List[str] = []

    def _bucket(mapping: Dict[str, Dict[str, Any]], key: str) -> Dict[str, Any]:
        if key not in mapping:
            mapping[key] = {"processed": 0, "skipped": 0, "errors": 0, "actions": {}}
        return mapping[key]

    for fixed_folder_label, fixed_mod, target_root in scan_targets:
        for dirpath, dirnames, filenames in os.walk(target_root):
            dirnames.sort()
            for fn in sorted(filenames):
                if not fn.lower().endswith(_POSE_IMAGE_EXTS):
                    continue
                src_path = os.path.join(dirpath, fn)
                rel_from_root = os.path.relpath(src_path, root_dir).replace("\\", "/")
                folder_key = fixed_folder_label or os.path.dirname(rel_from_root).replace("\\", "/") or "."
                modality = fixed_mod or _detect_modality_from_folder_rel(rel_from_root)
                if not modality:
                    skipped += 1
                    _bucket(by_folder, folder_key)["skipped"] += 1
                    anomalies.append(f"Skipped (unknown modality folder): {rel_from_root}")
                    continue

                b_f = _bucket(by_folder, folder_key)
                b_m = _bucket(by_modality, modality)
                try:
                    outcome, action, warn = _convert_single_pose_file_in_place(
                        src_path,
                        modality=modality,
                        max_dim=max_dim,
                        autocrop=autocrop,
                    )
                    if warn:
                        anomalies.append(f"{rel_from_root}: {warn}")
                    if outcome == "skipped":
                        skipped += 1
                        b_f["skipped"] += 1
                        b_m["skipped"] += 1
                    else:
                        processed += 1
                        b_f["processed"] += 1
                        b_m["processed"] += 1
                    b_f["actions"][action] = b_f["actions"].get(action, 0) + 1
                    b_m["actions"][action] = b_m["actions"].get(action, 0) + 1
                except Exception as e:
                    errors += 1
                    b_f["errors"] += 1
                    b_m["errors"] += 1
                    anomalies.append(f"Error processing '{rel_from_root}': {e}")

    return {
        "status": "success",
        "root_dir": root_dir,
        "processed": processed,
        "skipped": skipped,
        "errors": errors,
        "by_folder": by_folder,
        "by_modality": by_modality,
        "anomalies": anomalies,
    }
