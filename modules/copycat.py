# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/copycat.py
# Status: V4 Pin Standard (model, positive, vae) -> (model, positive), Matrix-Driven 4-Category Routing (Category 1: UNet IP-Adapter, Category 2: Native Edit DiT, Category 3: Experimental/Style-Ref DiT, Category 4: Auto-Bypass), Fixed IPAdapterAdvanced().apply_ipadapter(...) Bridge, and Native Conditioning Reference Latent Attachment.
# ==========================================================================

import os
import re
import sys
import json
import copy
import importlib.util
import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image, ImageOps
from typing import Dict, Any, List, Optional

import folder_paths
import comfy.sd
import comfy.utils
import comfy.model_management as mm
from server import PromptServer

try:
    import node_helpers
except ImportError:
    node_helpers = None

from ssg_model_matrix import (
    get_model_family_spec,
    get_copycat_routing,
    ModelFamilySpec,
    IPAdapterSpec
)
from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    parse_bus_lane,
    update_bus_lane,
    create_feathered_mask,
    migrate_box_to_anchor_xy,
    derive_footprint_from_anchor_xy,
)
from ssg_regional_engine import (
    create_full_body_footprint_mask,
    resolve_full_body_footprint,
)

try:
    import ssg_copycat_routes
    from ssg_copycat_routes import get_copycat_raw_dir
except ImportError:
    ssg_copycat_routes = None

    def get_copycat_raw_dir(create: bool = False) -> str:
        path = os.path.join(folder_paths.get_input_directory(), "ssg_suite", "copycat", "raw")
        if create:
            os.makedirs(path, exist_ok=True)
        return path

# ------------------------------------------------------------------------------
# DIRECTORY SETUP
# ------------------------------------------------------------------------------
if "ipadapter" not in folder_paths.folder_names_and_paths:
    folder_paths.add_model_folder_path("ipadapter", os.path.join(folder_paths.models_dir, "ipadapter"))
if "clip_vision" not in folder_paths.folder_names_and_paths:
    folder_paths.add_model_folder_path("clip_vision", os.path.join(folder_paths.models_dir, "clip_vision"))

COPYCAT_INPUT_DIR = get_copycat_raw_dir(create=False)


def _resolve_copycat_reference_path(raw_filename: Any) -> Optional[str]:
    """
    Sanitizes a Copycat slot reference filename (rejecting null bytes, '..',
    path separators, and absolute paths) and verifies realpath + commonpath
    containment inside COPYCAT_INPUT_DIR / get_copycat_raw_dir() before read.
    """
    if not isinstance(raw_filename, str):
        return None
    clean = raw_filename.strip()
    if not clean or "\x00" in clean:
        return None
    if os.path.isabs(clean) or "/" in clean or "\\" in clean or ".." in clean:
        return None
    safe_name = os.path.basename(clean)
    if not safe_name or safe_name != clean or safe_name in (".", ".."):
        return None

    candidate_roots: List[str] = []
    for root in (COPYCAT_INPUT_DIR, get_copycat_raw_dir(create=False)):
        if root and root not in candidate_roots:
            candidate_roots.append(root)

    for root in candidate_roots:
        real_root = os.path.realpath(root)
        real_cand = os.path.realpath(os.path.join(real_root, safe_name))
        try:
            norm_root = os.path.normcase(real_root)
            norm_cand = os.path.normcase(real_cand)
            if os.path.commonpath([norm_root, norm_cand]) != norm_root or norm_cand == norm_root:
                continue
        except ValueError:
            continue
        if os.path.isfile(real_cand):
            return real_cand
    return None

# ------------------------------------------------------------------------------
# SSG BUS SCHEMA REGISTRATION (V4 CLEAN PIN STANDARD)
# ------------------------------------------------------------------------------
SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_copycat",
    "display_name": "Copycat",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "model", "type": "MODEL", "optional": True},
        {"name": "positive", "type": "CONDITIONING", "optional": True},
        {"name": "vae", "type": "VAE", "optional": True}
    ],
    "outputs": [
        {"name": "model", "type": "MODEL", "fallback": "model"},
        {"name": "positive", "type": "CONDITIONING", "fallback": "positive"}
    ]
}

# ------------------------------------------------------------------------------
# OPTIONAL FACE-DETECTION & BACKGROUND-ISOLATION HELPERS (ZERO HARD DEPS)
# ------------------------------------------------------------------------------
_HAAR_FACE_CASCADE = None
_HAAR_FACE_CASCADE_CHECKED = False


def _get_haar_face_cascade():
    """Lazily loads OpenCV's bundled Haar frontal-face cascade if available."""
    global _HAAR_FACE_CASCADE, _HAAR_FACE_CASCADE_CHECKED
    if _HAAR_FACE_CASCADE_CHECKED:
        return _HAAR_FACE_CASCADE
    _HAAR_FACE_CASCADE_CHECKED = True
    try:
        import cv2
        haar_dir = getattr(getattr(cv2, "data", None), "haarcascades", "")
        haar_path = os.path.join(haar_dir, "haarcascade_frontalface_default.xml") if haar_dir else ""
        if haar_path and os.path.isfile(haar_path):
            cascade = cv2.CascadeClassifier(haar_path)
            if not cascade.empty():
                _HAAR_FACE_CASCADE = cascade
    except Exception:
        _HAAR_FACE_CASCADE = None
    return _HAAR_FACE_CASCADE


def _detect_primary_face_bbox(img_hwc: torch.Tensor) -> Optional[tuple]:
    """
    Lightweight CPU face detection via OpenCV Haar cascade returning the largest
    bbox as (x, y, w, h) in pixel coords, or None on unavailable/no-face.
    """
    cascade = _get_haar_face_cascade()
    if cascade is None or img_hwc is None or img_hwc.ndim != 3:
        return None
    try:
        import cv2
        h, w = int(img_hwc.shape[0]), int(img_hwc.shape[1])
        if h < 32 or w < 32:
            return None
        rgb_np = (
            img_hwc[:, :, :3].detach().cpu().clamp(0.0, 1.0).numpy() * 255.0
        ).astype(np.uint8)
        scale = 1.0
        max_dim = max(h, w)
        if max_dim > 1280:
            scale = 1280.0 / float(max_dim)
            rgb_np = cv2.resize(
                rgb_np,
                (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                interpolation=cv2.INTER_AREA,
            )
        gray = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY)
        min_sz = max(24, min(gray.shape[0], gray.shape[1]) // 20)
        faces = cascade.detectMultiScale(
            gray, scaleFactor=1.12, minNeighbors=4, minSize=(min_sz, min_sz)
        )
        if faces is None or len(faces) == 0:
            return None
        fx, fy, fw, fh = max(faces, key=lambda b: int(b[2]) * int(b[3]))
        if scale != 1.0:
            inv = 1.0 / scale
            return (
                int(round(fx * inv)),
                int(round(fy * inv)),
                max(1, int(round(fw * inv))),
                max(1, int(round(fh * inv))),
            )
        return (int(fx), int(fy), int(fw), int(fh))
    except Exception:
        return None


def _crop_face_or_subject_square(img: torch.Tensor) -> torch.Tensor:
    """
    Crops [H, W, C] into a square around the primary detected face with headroom
    padding (clamped to bounds), falling back to the upper-center square crop.
    """
    h, w, _ = img.shape
    max_side = min(h, w)
    bbox = _detect_primary_face_bbox(img)
    if bbox is not None:
        fx, fy, fw, fh = bbox
        cx = fx + fw * 0.5
        cy = fy + fh * 0.42
        crop_side = int(round(max(fw, fh) * 2.2))
        crop_side = max(max(fw, fh), min(max_side, crop_side))
        crop_side = max(min(64, max_side), crop_side)
        offset_x = max(0, min(w - crop_side, int(round(cx - crop_side * 0.5))))
        offset_y = max(0, min(h - crop_side, int(round(cy - crop_side * 0.5))))
        return img[offset_y:offset_y + crop_side, offset_x:offset_x + crop_side, :]

    side = max_side
    offset_x = (w - side) // 2
    offset_y = max(0, int((h - side) * 0.35))
    return img[offset_y:offset_y + side, offset_x:offset_x + side, :]


def _find_loaded_mugshot_helper():
    """Returns already-loaded Pack 2 mug_shot module without side-effect imports."""
    for mod_name in ("modules.mug_shot", "mug_shot"):
        mod = sys.modules.get(mod_name)
        if mod is not None and hasattr(mod, "get_segmentation_model_paths") and hasattr(mod, "run_zero_dep_segmentation"):
            return mod
    for mod_name, mod in list(sys.modules.items()):
        if mod is not None and mod_name.endswith("mug_shot") and hasattr(mod, "get_segmentation_model_paths") and hasattr(mod, "run_zero_dep_segmentation"):
            return mod
    return None


def _isolate_subject_background(
    image: torch.Tensor,
    slot_index: Optional[int] = None,
    bg_color: float = 0.5,
) -> torch.Tensor:
    """
    Strips the background from a [B, H, W, 3] tensor using an already-installed
    optional remover (rembg or Pack 2's already-loaded Mugshot local BiRefNet
    ONNX helper) and composites onto neutral gray. Never downloads weights and
    falls back cleanly with a one-line warning when unavailable.
    """
    if image is None or image.numel() == 0:
        return image

    slot_tag = f" (slot {slot_index})" if slot_index is not None else ""
    img_hwc = image[0][:, :, :3].detach().cpu().clamp(0.0, 1.0)
    pil_rgb = Image.fromarray((img_hwc.numpy() * 255.0).astype(np.uint8), mode="RGB")
    bg_byte = int(round(max(0.0, min(1.0, float(bg_color))) * 255.0))

    if importlib.util.find_spec("rembg") is not None:
        try:
            from rembg import remove as rembg_remove
            removed = rembg_remove(pil_rgb)
            if isinstance(removed, bytes):
                import io
                removed = Image.open(io.BytesIO(removed))
            rgba = removed.convert("RGBA")
            if rgba.size != pil_rgb.size:
                rgba = rgba.resize(pil_rgb.size, Image.Resampling.BILINEAR)
            canvas = Image.new("RGBA", rgba.size, (bg_byte, bg_byte, bg_byte, 255))
            composited = Image.alpha_composite(canvas, rgba).convert("RGB")
            arr = np.array(composited).astype(np.float32) / 255.0
            return torch.from_numpy(arr).to(device=image.device, dtype=image.dtype).unsqueeze(0).clamp(0.0, 1.0)
        except Exception as e:
            print(f"[SSG Copycat] isolate_bg rembg failed{slot_tag}: {e}; trying fallback.")

    if importlib.util.find_spec("onnxruntime") is not None:
        mug_mod = _find_loaded_mugshot_helper()
        if mug_mod is not None:
            try:
                paths = mug_mod.get_segmentation_model_paths()
                birefnet_path = paths.get("birefnet") if isinstance(paths, dict) else None
                if birefnet_path and os.path.isfile(birefnet_path):
                    mask_t = mug_mod.run_zero_dep_segmentation(pil_rgb, "Person / Subject")
                    if mask_t is not None and torch.is_tensor(mask_t) and mask_t.numel() > 0:
                        m = mask_t.detach().to(device=image.device, dtype=torch.float32).clamp(0.0, 1.0)
                        while m.ndim > 2:
                            m = m.squeeze(0)
                        th, tw = int(image.shape[1]), int(image.shape[2])
                        if tuple(m.shape) != (th, tw):
                            m = F.interpolate(
                                m.unsqueeze(0).unsqueeze(0), size=(th, tw),
                                mode="bilinear", align_corners=False,
                            ).squeeze(0).squeeze(0)
                        m = m.unsqueeze(-1).unsqueeze(0)
                        base = image[0:1, :, :, :3].float()
                        bg_fill = torch.full_like(base, float(bg_color))
                        return (base * m + bg_fill * (1.0 - m)).to(dtype=image.dtype).clamp(0.0, 1.0)
            except Exception as e:
                print(f"[SSG Copycat] isolate_bg BiRefNet helper failed{slot_tag}: {e}; using original image.")
                return image

    print(
        f"[SSG Copycat] isolate_bg enabled{slot_tag}, but no background-removal backend is installed "
        f"(rembg / local BiRefNet ONNX); using original image."
    )
    return image


def _resolve_embeds_scaling(slot_mode: str) -> str:
    """
    Matches Mode B's IP-Adapter embeds_scaling rule:
    'K+V' for 'Face' slots, 'V only' for 'Style' / 'Full Frame' slots.
    """
    return "K+V" if str(slot_mode or "").strip().lower() == "face" else "V only"


# ------------------------------------------------------------------------------
# UTILITY FUNCTIONS
# ------------------------------------------------------------------------------
def preprocess_reference_tensor(image: torch.Tensor, target_resolution: int = 224, mode: str = "Face") -> torch.Tensor:
    if image is None or image.numel() == 0:
        return torch.zeros((1, target_resolution, target_resolution, 3), dtype=torch.float32)

    img = image[0]
    h, w, _ = img.shape

    if str(mode or "").lower() in ("face", "subject"):
        img = _crop_face_or_subject_square(img)
    elif str(mode or "").lower() == "full frame":
        max_dim = max(h, w)
        pad_top = (max_dim - h) // 2
        pad_bottom = max_dim - h - pad_top
        pad_left = (max_dim - w) // 2
        pad_right = max_dim - w - pad_left
        img = img.permute(2, 0, 1).unsqueeze(0)
        img = F.pad(img, (pad_left, pad_right, pad_top, pad_bottom), mode="reflect")
        img = img.squeeze(0).permute(1, 2, 0)

    tensor_chw = img.permute(2, 0, 1).unsqueeze(0)
    resized = F.interpolate(tensor_chw, size=(target_resolution, target_resolution), mode="bilinear", align_corners=False)
    return resized.squeeze(0).permute(1, 2, 0).unsqueeze(0).clamp(0.0, 1.0)


def _attach_reference_latents(
    conditioning,
    ref_latents: List[torch.Tensor],
    ref_meta: Optional[List[Dict[str, Any]]] = None,
    extra_cond_values: Optional[Dict[str, Any]] = None,
):
    """
    Attaches VAE-encoded reference latents directly onto CONDITIONING (positive)
    for Category 2 Native Edit DiT (FLUX.2, FLUX.3 Klein, FLUX.1 Kontext,
    Qwen-Image 2.1, Qwen-Image-Edit, MOSS-Image) and Category 3 Experimental /
    Style-Ref DiT (Krea 2) architectures, preserving per-slot metadata
    (`reference_latents_meta`), optional conditioning metadata (such as
    `reference_latents_method="index_timestep_zero"` when unset), and splitting
    conditioning into native `start_percent` / `end_percent` timestep intervals
    whenever any slot uses a restricted `start_step` / `end_step` clamp window.
    """
    if conditioning is None or not ref_latents:
        return conditioning

    meta_list: List[Dict[str, Any]] = (
        [dict(m) for m in ref_meta]
        if isinstance(ref_meta, (list, tuple)) and len(ref_meta) == len(ref_latents)
        else [{"slot_index": i, "start_step": 0.0, "end_step": 1.0} for i in range(len(ref_latents))]
    )

    has_step_clamps = any(
        float(m.get("start_step", 0.0) or 0.0) > 1e-4
        or float(m.get("end_step", 1.0) if m.get("end_step") is not None else 1.0) < 0.9999
        for m in meta_list
    )

    if has_step_clamps:
        out = []
        for entry in conditioning:
            if not (isinstance(entry, (list, tuple)) and len(entry) >= 1):
                out.append(entry)
                continue
            t = entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            orig_s = max(0.0, min(1.0, float(d.get("start_percent", 0.0) or 0.0)))
            orig_e = max(orig_s, min(1.0, float(d.get("end_percent", 1.0) if d.get("end_percent") is not None else 1.0)))

            pts = {round(orig_s, 6), round(orig_e, 6)}
            for m in meta_list:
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
                seg_refs = []
                seg_meta = []
                for r, m in zip(ref_latents, meta_list):
                    ms = float(m.get("start_step", 0.0) or 0.0)
                    me = float(m.get("end_step", 1.0) if m.get("end_step") is not None else 1.0)
                    if ms - 1e-6 <= mid <= me + 1e-6:
                        seg_refs.append(r)
                        seg_meta.append(dict(m))
                nd = dict(d)
                nd["start_percent"] = seg_s
                nd["end_percent"] = seg_e
                if seg_refs:
                    existing = list(nd.get("reference_latents", [])) if isinstance(nd.get("reference_latents"), (list, tuple)) else []
                    existing_meta = list(nd.get("reference_latents_meta", [])) if isinstance(nd.get("reference_latents_meta"), (list, tuple)) else []
                    existing.extend(seg_refs)
                    existing_meta.extend(seg_meta)
                    nd["reference_latents"] = existing
                    nd["reference_latents_meta"] = existing_meta
                    nd.pop("ssg_ref_window_empty", None)
                    if extra_cond_values:
                        for ek, ev in extra_cond_values.items():
                            if ek not in nd or nd.get(ek) in (None, ""):
                                nd[ek] = ev
                else:
                    nd.pop("reference_latents", None)
                    nd["reference_latents_meta"] = []
                    nd["ssg_ref_window_empty"] = True
                out.append([t, nd])
        return out if out else conditioning

    if node_helpers is not None and hasattr(node_helpers, "conditioning_set_values"):
        try:
            res = node_helpers.conditioning_set_values(
                conditioning,
                {"reference_latents": ref_latents, "reference_latents_meta": meta_list},
                append=True,
            )
            if extra_cond_values:
                all_unset = all(
                    isinstance(entry, (list, tuple))
                    and len(entry) > 1
                    and isinstance(entry[1], dict)
                    and all(ek not in entry[1] or entry[1].get(ek) in (None, "") for ek in extra_cond_values)
                    for entry in res
                )
                if all_unset:
                    res = node_helpers.conditioning_set_values(res, dict(extra_cond_values))
                else:
                    patched = []
                    for entry in res:
                        if isinstance(entry, (list, tuple)) and len(entry) >= 1:
                            t = entry[0]
                            nd = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
                            for ek, ev in extra_cond_values.items():
                                if ek not in nd or nd.get(ek) in (None, ""):
                                    nd[ek] = ev
                            patched.append([t, nd])
                        else:
                            patched.append(entry)
                    res = patched
            return res
        except Exception as e:
            print(f"[SSG Copycat] node_helpers.conditioning_set_values fallback: {e}")

    out = []
    for t, d in conditioning:
        nd = dict(d) if isinstance(d, dict) else {}
        existing = list(nd.get("reference_latents", []))
        existing.extend(ref_latents)
        nd["reference_latents"] = existing
        existing_meta = list(nd.get("reference_latents_meta", []))
        existing_meta.extend(meta_list)
        nd["reference_latents_meta"] = existing_meta
        if extra_cond_values:
            for ek, ev in extra_cond_values.items():
                if ek not in nd or nd.get(ek) in (None, ""):
                    nd[ek] = ev
        out.append([t, nd])
    return out


def _prepare_native_dit_reference(image: torch.Tensor, mode: str = "Full Frame") -> torch.Tensor:
    """
    Prepares a reference image tensor [1, H, W, 3] for Group 2 Native DiT VAE encoding:
    - 'Face' / 'Subject': crops around the primary detected face (headroom padded,
      falling back to upper-center square) at native resolution.
    - 'Full Frame' / 'Style': preserves the full composition.
    Snaps height and width to multiples of 16 so 8x and 16x VAEs encode cleanly.
    """
    if image is None or image.numel() == 0:
        return torch.zeros((1, 512, 512, 3), dtype=torch.float32)

    img = image[0]
    h, w, c = img.shape

    if str(mode or "").lower() in ("face", "subject"):
        img = _crop_face_or_subject_square(img)
        h, w, _ = img.shape

    target_h = max(64, (h // 16) * 16)
    target_w = max(64, (w // 16) * 16)
    if target_h != h or target_w != w:
        chw = img.permute(2, 0, 1).unsqueeze(0)
        chw = F.interpolate(chw, size=(target_h, target_w), mode="bilinear", align_corners=False)
        img = chw.squeeze(0).permute(1, 2, 0)

    return img.unsqueeze(0).clamp(0.0, 1.0)


def _detect_family_from_model_object(model) -> str:
    """
    Inspects a live ComfyUI MODEL patcher in standalone graphs (when no SSG Bus
    lane is active) to infer the architecture family key.
    """
    if model is None:
        return ""
    try:
        diff_model = model.get_model_object("diffusion_model")
        cls_name = type(diff_model).__name__.lower()
        mod_path = str(getattr(type(diff_model), "__module__", "") or "").lower()
        mod_names = " ".join(n for n, _ in list(diff_model.named_modules())[:250]).lower()
        model_cfg_name = ""
        try:
            m_inner = getattr(model, "model", None)
            m_cfg = getattr(m_inner, "model_config", None) if m_inner is not None else None
            if m_cfg is not None:
                model_cfg_name = type(m_cfg).__name__.lower()
        except Exception:
            model_cfg_name = ""

        if "distilled_guidance_layer" in mod_names or "chroma" in cls_name:
            return "chroma"
        if "flux3" in cls_name or "flux3" in mod_path or "flux3" in model_cfg_name:
            return "flux3_klein"
        if "double_stream_modulation_img" in mod_names or "flux2" in cls_name or "flux2" in model_cfg_name:
            return "flux2_klein_9b"
        if "kontext" in cls_name or "kontext" in mod_path or "kontext" in model_cfg_name:
            return "flux_kontext"
        if "double_blocks.0" in mod_names and "guidance_in" in mod_names:
            return "flux_dev"
        if "ernie" in cls_name or "ernie" in mod_path or "ernie" in model_cfg_name:
            return "ernie_image"
        if "anima" in cls_name or "anima" in mod_path or "anima" in model_cfg_name:
            return "anima"
        if "ideogram" in cls_name or "ideogram" in mod_path or "ideogram" in model_cfg_name:
            if (
                "ref_latent_proj" in mod_names
                or "46" in cls_name
                or "46" in model_cfg_name
                or "4.6" in mod_path
                or "4_6" in mod_path
                or "46" in mod_path
            ):
                return "ideogram46"
            return "ideogram4"
        if (
            "newbie" in cls_name
            or "newbie" in mod_path
            or "newbie" in model_cfg_name
            or "clip_text_pooled_proj" in mod_names
        ):
            return "newbie_image"
        if (
            "z_image" in cls_name
            or "zimage" in cls_name
            or "z_image" in mod_path
            or "zimage" in mod_path
            or "z_image" in model_cfg_name
            or "zimage" in model_cfg_name
            or ("nextdit" in cls_name and getattr(diff_model, "dim", None) == 3840)
        ):
            return "z_image_base"
        if "joint_blocks.0.context_block" in mod_names or "sd3" in cls_name:
            return "sd35_large"
        if "krea" in cls_name or "krea" in mod_path or "krea" in model_cfg_name:
            return "krea2_turbo"
        if "qwen" in cls_name or "qwen" in mod_path or "qwen" in model_cfg_name:
            qwen_probe = f"{cls_name} {mod_path} {model_cfg_name}"
            latent_ch = None
            try:
                m_inner = getattr(model, "model", None)
                m_cfg = getattr(m_inner, "model_config", None) if m_inner is not None else None
                lf = getattr(m_cfg, "latent_format", None) if m_cfg is not None else None
                latent_ch = getattr(lf, "latent_channels", None)
            except Exception:
                latent_ch = None
            if any(tok in qwen_probe for tok in ("edit", "2509", "2511")) or latent_ch == 16:
                return "qwen_image_edit"
            return "qwen_image_21"
        if "moss" in cls_name or "moss" in mod_path or "moss" in model_cfg_name:
            return "moss_image_base"
        if "sana" in cls_name:
            return "sana"
        if "lumina" in cls_name or "nextdit" in cls_name:
            return "lumina2"
        if "hunyuan" in cls_name:
            return "hunyuan_dit"
        if "input_blocks." in mod_names:
            return "sdxl_base" if "label_emb." in mod_names else "sd15"
    except Exception:
        pass
    return ""


def _resolve_ipadapter_plus_module():
    """
    Locates ComfyUI_IPAdapter_plus dynamically across loaded custom_nodes modules.
    """
    for mod_name, mod in list(sys.modules.items()):
        if mod is not None and hasattr(mod, "IPAdapterAdvanced"):
            if "ipadapter" in mod_name.lower():
                return mod
    for candidate in ("ComfyUI_IPAdapter_plus.IPAdapterPlus", "IPAdapterPlus"):
        if importlib.util.find_spec(candidate) is not None:
            try:
                return importlib.import_module(candidate)
            except Exception:
                pass
    return None


def _map_slot_mode_to_weight_type(slot_mode: str) -> str:
    """
    Maps Copycat's UI Target dropdown ('Full Frame', 'Style', 'Face') to
    ComfyUI_IPAdapter_plus IPAdapterAdvanced weight_type values.
    """
    norm = str(slot_mode or "").strip().lower()
    if norm == "full frame":
        return "composition"
    if norm == "style":
        return "style transfer"
    if norm == "face":
        return "linear"
    return "linear"


def _feather_mask_tensor(mask: torch.Tensor, radius: int = 6) -> torch.Tensor:
    """
    Applies a lightweight separable Gaussian feather falloff to a [1, H, W] or
    [B, H, W] float mask tensor using pure PyTorch (zero external dependencies).
    """
    if not torch.is_tensor(mask) or radius <= 0:
        return mask
    try:
        orig_dim = mask.dim()
        m4 = mask.float()
        if m4.dim() == 2:
            m4 = m4.unsqueeze(0).unsqueeze(0)
        elif m4.dim() == 3:
            m4 = m4.unsqueeze(1)
        h, w = int(m4.shape[-2]), int(m4.shape[-1])
        eff_radius = max(1, min(int(radius), min(h, w) // 8))
        if eff_radius <= 0 or h < 8 or w < 8:
            return mask.clamp(0.0, 1.0)
        sigma = max(1.0, float(eff_radius) / 2.0)
        coords = torch.arange(-eff_radius, eff_radius + 1, dtype=m4.dtype, device=m4.device)
        k1d = torch.exp(-0.5 * (coords / sigma) ** 2)
        k1d = k1d / k1d.sum().clamp(min=1e-8)
        kh = k1d.view(1, 1, 1, -1)
        kv = k1d.view(1, 1, -1, 1)
        m4 = F.pad(m4, (eff_radius, eff_radius, 0, 0), mode="replicate")
        m4 = F.conv2d(m4, kh)
        m4 = F.pad(m4, (0, 0, eff_radius, eff_radius), mode="replicate")
        m4 = F.conv2d(m4, kv)
        out = m4.clamp(0.0, 1.0)
        if orig_dim == 2:
            return out[0, 0]
        if orig_dim == 3:
            return out.squeeze(1)
        return out
    except Exception:
        return mask.clamp(0.0, 1.0)


def _collect_mode_a_regional_boxes(lane_bus: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Collects active regional box dicts (id 1..6) from lane_bus['prompting']."""
    prompting_info = lane_bus.get("prompting", {}) if isinstance(lane_bus.get("prompting"), dict) else {}
    raw_reg_boxes = (
        prompting_info.get("regional_boxes")
        or (prompting_info.get("regional_manifest") or {}).get("boxes")
        or []
    )
    boxes_by_id: Dict[int, Dict[str, Any]] = {}
    raw_iter = raw_reg_boxes.values() if isinstance(raw_reg_boxes, dict) else (raw_reg_boxes if isinstance(raw_reg_boxes, list) else [])
    for b in raw_iter:
        if not isinstance(b, dict):
            continue
        try:
            bid = int(b.get("id", 0))
        except (TypeError, ValueError):
            continue
        if 1 <= bid <= 6 and bid not in boxes_by_id:
            boxes_by_id[bid] = dict(b)

    unified_slots = prompting_info.get("unified_slots")
    if isinstance(unified_slots, dict):
        for bid in range(1, 7):
            if bid in boxes_by_id:
                continue
            slot_entry = unified_slots.get(f"slot_{bid}")
            if isinstance(slot_entry, dict) and (slot_entry.get("anchor_xy") or slot_entry.get("coords")):
                entry = dict(slot_entry)
                entry["id"] = bid
                boxes_by_id[bid] = entry
    return [boxes_by_id[bid] for bid in sorted(boxes_by_id.keys())]


def _resolve_copycat_box_footprint(b_meta: Dict[str, Any]) -> tuple:
    """Derives normalized full-body footprint (x1, y1, x2, y2) from anchor_xy + plane via derive_footprint_from_anchor_xy()."""
    plane = str(b_meta.get("plane") or b_meta.get("depth") or "FG").upper().strip()
    try:
        stature_scale = float(b_meta.get("stature_scale", 1.0) or 1.0)
    except (TypeError, ValueError):
        stature_scale = 1.0

    raw_anchor = b_meta.get("anchor_xy")
    if isinstance(raw_anchor, (list, tuple)) and len(raw_anchor) >= 2:
        fp = derive_footprint_from_anchor_xy(raw_anchor, plane=plane, stature_scale=stature_scale)
        return (float(fp[0]), float(fp[1]), float(fp[2]), float(fp[3]))

    if b_meta.get("coords"):
        migrated_anchor = migrate_box_to_anchor_xy(b_meta)
        fp = derive_footprint_from_anchor_xy(migrated_anchor, plane=plane, stature_scale=stature_scale)
        return (float(fp[0]), float(fp[1]), float(fp[2]), float(fp[3]))

    return resolve_full_body_footprint(b_meta)


def _build_mode_a_slot_masks(lane_bus: Dict[str, Any], active_regional_slots: Optional[set] = None) -> tuple:
    """
    Derives full-body spatial footprints from anchor_xy + plane (FG/MG/BG) via
    derive_footprint_from_anchor_xy(), rasterizes smooth cosine-feathered masks,
    normalizes overlapping character masks (total_w > 1.0), and computes
    bg_mask = 1.0 - character_union_mask for Slot 0 (GLOBAL) using only
    character boxes that have an active regional reference slot (Slots 1-6).
    """
    prompting_info = lane_bus.get("prompting", {}) if isinstance(lane_bus.get("prompting"), dict) else {}
    sampling_info = lane_bus.get("sampling", {}) if isinstance(lane_bus.get("sampling"), dict) else {}
    reg_masks_tensor = prompting_info.get("regional_masks_tensor")
    reg_boxes = _collect_mode_a_regional_boxes(lane_bus)

    target_mask_h = int(sampling_info.get("height") or 0)
    target_mask_w = int(sampling_info.get("width") or 0)
    if (target_mask_h <= 0 or target_mask_w <= 0) and torch.is_tensor(reg_masks_tensor) and reg_masks_tensor.dim() >= 2:
        target_mask_h = int(reg_masks_tensor.shape[-2])
        target_mask_w = int(reg_masks_tensor.shape[-1])
    target_mask_h = target_mask_h if target_mask_h > 0 else 1024
    target_mask_w = target_mask_w if target_mask_w > 0 else 1024

    resolved_entries: List[Dict[str, Any]] = []
    for b_meta in reg_boxes:
        bid = int(b_meta.get("id", 0))
        if bid not in range(1, 7):
            continue
        x1, y1, x2, y2 = _resolve_copycat_box_footprint(b_meta)
        feather_px = max(18, int(b_meta.get("feather", 24) or 24))
        inverted = bool(b_meta.get("inverted", False))
        mask = create_full_body_footprint_mask(
            x1, y1, x2, y2,
            height=target_mask_h, width=target_mask_w,
            feather_px=feather_px, final_w=target_mask_w, final_h=target_mask_h,
            inverted=inverted,
        ).clamp(0.0, 1.0)
        if float(mask.sum().item()) <= 1e-4:
            continue
        resolved_entries.append({"box_id": bid, "z_index": int(b_meta.get("z_index", 1) or 1), "mask": mask})

    if len(resolved_entries) > 1:
        raw_masks = [e["mask"].clone() for e in resolved_entries]
        for i, entry_i in enumerate(resolved_entries):
            my_z = entry_i["z_index"]
            higher_union = None
            for j, entry_j in enumerate(resolved_entries):
                if j != i and entry_j["z_index"] > my_z:
                    higher_union = raw_masks[j].clone() if higher_union is None else torch.clamp(higher_union + raw_masks[j], 0.0, 1.0)
            if higher_union is not None:
                subtracted = (entry_i["mask"] - higher_union).clamp(0.0, 1.0)
                if float(subtracted.sum().item()) > max(1e-3, float(entry_i["mask"].sum().item()) * 0.08):
                    entry_i["mask"] = subtracted

        stacked = torch.cat([e["mask"] for e in resolved_entries], dim=0)
        total_w = stacked.sum(dim=0, keepdim=True)
        over_mask = (total_w > 1.0).float()
        safe_total = total_w.clamp(min=1e-5)
        for entry_i in resolved_entries:
            norm_m = entry_i["mask"] * (1.0 - over_mask) + (entry_i["mask"] / safe_total) * over_mask
            entry_i["mask"] = norm_m.clamp(0.0, 1.0)

    box_mask_lookup: Dict[int, torch.Tensor] = {e["box_id"]: e["mask"] for e in resolved_entries}
    if active_regional_slots is not None:
        active_slot_set = {int(s) for s in active_regional_slots if int(s) in range(1, 7)}
        subtract_entries = [e for e in resolved_entries if e["box_id"] in active_slot_set]
    else:
        subtract_entries = resolved_entries

    bg_mask = None
    if subtract_entries:
        character_union_mask = torch.zeros(
            (1, target_mask_h, target_mask_w), dtype=torch.float32, device=subtract_entries[0]["mask"].device
        )
        for entry_i in subtract_entries:
            character_union_mask = character_union_mask + entry_i["mask"].to(character_union_mask.device).float()
        bg_mask = (1.0 - character_union_mask.clamp(0.0, 1.0)).clamp(0.0, 1.0)

    return box_mask_lookup, bg_mask


# ------------------------------------------------------------------------------
# MAIN COPYCAT NODE
# ------------------------------------------------------------------------------
class SSGCopycat:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "master_strength": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 2.0, "step": 0.05}),
                "execution_mode": (["Mode A (Regional)", "Mode B (Turnaround)"], {"default": "Mode B (Turnaround)"}),
                "deck_config": ("STRING", {"default": "{}", "multiline": True}),
            },
            "optional": {
                "model": ("MODEL",),
                "positive": ("CONDITIONING",),
                "vae": ("VAE",),
            },
            "hidden": {"unique_id": "UNIQUE_ID"}
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ("MODEL", "CONDITIONING")
    RETURN_NAMES = ("model", "positive")
    FUNCTION = "execute"
    CATEGORY = "SSG Network Logic/Modules"

    def execute(self, target_socket="None", master_strength=1.0, execution_mode="Mode B (Turnaround)",
                deck_config="{}", model=None, positive=None, vae=None, unique_id=None, **kwargs):

        cfg = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)

        lane_model_info = SSG_BACKEND_BUS.get(lane, {}).get("model", {})
        arch_override = str(cfg.get("arch_override", "AUTO")).strip()
        if arch_override and arch_override.upper() not in ("AUTO", "NONE", ""):
            family_key = arch_override.lower()
            routing_source = "manual_override"
        elif lane_model_info.get("family_key"):
            family_key = lane_model_info["family_key"]
            routing_source = "bus_lane"
        else:
            sniffed_model_key = _detect_family_from_model_object(model)
            if sniffed_model_key:
                family_key = sniffed_model_key
                routing_source = "model_wire_sniff"
            elif cfg.get("upstream_family"):
                family_key = str(cfg["upstream_family"]).strip().lower()
                routing_source = "frontend_sniff"
            else:
                family_key = "sdxl_base"
                routing_source = "default_fallback"

        model_spec: ModelFamilySpec = get_model_family_spec(family_key)
        ipadapter_spec: IPAdapterSpec = model_spec.ipadapter_spec
        copycat_routing = get_copycat_routing(family_key)

        copycat_group = int(copycat_routing.get("copycat_group", 4))
        copycat_mode = str(copycat_routing.get("copycat_mode", "bypass"))
        is_bypassed = bool(cfg.get("bypassed", False))

        active_bank = cfg.get("active_slot", "A")
        banks_dict = cfg.get("slots", {})
        active_bank_cfg = banks_dict.get(active_bank, {}) if isinstance(banks_dict, dict) and active_bank in banks_dict else {}
        if not isinstance(active_bank_cfg, dict):
            active_bank_cfg = {}
        slots_cfg = active_bank_cfg.get("slots", {}) if active_bank in banks_dict else (banks_dict if isinstance(banks_dict, dict) else {})
        fusion_strategy = active_bank_cfg.get("fusion_strategy", "Weighted Concatenation")
        effective_mode = (
            active_bank_cfg.get("active_mode")
            or cfg.get("execution_mode")
            or execution_mode
            or "Mode B (Turnaround)"
        )

        # ----------------------------------------------------------------------
        # 1. COLLECT ACTIVE REFERENCE IMAGES FROM SLOTS 0-6
        # ----------------------------------------------------------------------
        slot_entries: List[Dict[str, Any]] = []
        compiled_slots_payload: Dict[int, Dict[str, Any]] = {}

        for slot_idx in range(7):
            s_key = str(slot_idx)
            s_data = slots_cfg.get(s_key, {})
            if not s_data.get("enabled", True if slot_idx == 0 else False):
                continue

            slot_weight = float(s_data.get("weight", 1.0)) * float(master_strength)
            start_step = max(0.0, min(1.0, float(s_data.get("start_step", 0.0))))
            end_step = max(0.0, min(1.0, float(s_data.get("end_step", 0.75))))
            slot_mode = str(s_data.get("mode", "Full Frame" if slot_idx == 0 else "Face"))
            filename = s_data.get("filename", "")
            if not filename and s_data.get("image_path", ""):
                raw_image_path = str(s_data.get("image_path", "")).strip()
                if "\x00" not in raw_image_path and not any(
                    p == ".." for p in re.split(r"[\\/]+", raw_image_path)
                ):
                    filename = os.path.basename(raw_image_path)

            raw_image = None
            img_path = _resolve_copycat_reference_path(filename)
            if img_path:
                try:
                    img_pil = Image.open(img_path)
                    img_pil = ImageOps.exif_transpose(img_pil).convert("RGB")
                    image_np = np.array(img_pil).astype(np.float32) / 255.0
                    raw_image = torch.from_numpy(image_np)[None,]
                except Exception as e:
                    print(f"[SSG Copycat] Failed to load reference '{filename}': {e}")

            if raw_image is None:
                continue

            isolate_bg = bool(s_data.get("isolate_bg", False))
            working_image = (
                _isolate_subject_background(raw_image, slot_index=slot_idx)
                if isolate_bg
                else raw_image
            )

            target_res = ipadapter_spec.crop_resolution if copycat_group == 1 else 1024
            processed_ref = preprocess_reference_tensor(
                working_image,
                target_resolution=target_res,
                mode=slot_mode
            )

            entry = {
                "slot_index": slot_idx,
                "mode": slot_mode,
                "weight": slot_weight,
                "start_step": start_step,
                "end_step": end_step,
                "isolate_bg": isolate_bg,
                "filename": filename,
                "raw_image": working_image,
                "processed_ref": processed_ref,
            }
            slot_entries.append(entry)
            compiled_slots_payload[slot_idx] = {
                "slot_index": slot_idx,
                "mode": slot_mode,
                "weight": slot_weight,
                "start_step": start_step,
                "end_step": end_step,
                "isolate_bg": isolate_bg,
                "filename": filename,
                "is_latent": (copycat_group in (2, 3)),
            }

        # ----------------------------------------------------------------------
        # 2. MATRIX-DRIVEN 4-CATEGORY EXECUTION ROUTING
        # ----------------------------------------------------------------------
        patched_model = model
        patched_positive = positive
        is_active = False
        diagnostic_state = "AUTO-BYPASS (UNSUPPORTED)"
        pack_installed = None
        weights_ready = None
        vae_linked = (vae is not None)
        ref_meta: List[Dict[str, Any]] = []
        resolved_cv_name = ""
        resolved_ad_name = ""
        apply_error = ""
        verbose_summary = ""

        if is_bypassed:
            diagnostic_state = "BYPASSED"
            is_active = False

        elif len(slot_entries) == 0:
            diagnostic_state = "IDLE (NO ACTIVE SLOTS)"

        elif copycat_group == 1:
            # ── GROUP 1: CROSS-ATTENTION IP-ADAPTER ──
            ipa_mod = _resolve_ipadapter_plus_module()
            pack_installed = (ipa_mod is not None)
            resolved_cv = None
            for cv_name in ipadapter_spec.clip_vision_filenames:
                try:
                    p = folder_paths.get_full_path("clip_vision", cv_name)
                    if p and os.path.exists(p):
                        resolved_cv = p
                        break
                except Exception:
                    pass
            if not resolved_cv and ipadapter_spec.clip_vision_filenames:
                try:
                    cv_paths = (
                        folder_paths.get_filename_list("clip_vision")
                        if "clip_vision" in getattr(folder_paths, "folder_names_and_paths", {})
                        else []
                    )
                    for cv_name in ipadapter_spec.clip_vision_filenames:
                        for actual in cv_paths:
                            if cv_name.lower() in actual.lower() or actual.lower() in cv_name.lower():
                                p = folder_paths.get_full_path("clip_vision", actual)
                                if p and os.path.exists(p):
                                    resolved_cv = p
                                    break
                        if resolved_cv:
                            break
                except Exception:
                    pass

            resolved_ad = None
            for ad_name in ipadapter_spec.adapter_filenames:
                try:
                    p = folder_paths.get_full_path("ipadapter", ad_name)
                    if p and os.path.exists(p):
                        resolved_ad = p
                        break
                except Exception:
                    pass
            if not resolved_ad and ipadapter_spec.adapter_filenames:
                try:
                    ad_paths = (
                        folder_paths.get_filename_list("ipadapter")
                        if "ipadapter" in getattr(folder_paths, "folder_names_and_paths", {})
                        else []
                    )
                    for ad_name in ipadapter_spec.adapter_filenames:
                        for actual in ad_paths:
                            if ad_name.lower() in actual.lower() or actual.lower() in ad_name.lower():
                                p = folder_paths.get_full_path("ipadapter", actual)
                                if p and os.path.exists(p):
                                    resolved_ad = p
                                    break
                        if resolved_ad:
                            break
                except Exception:
                    pass
            weights_ready = bool(resolved_cv and resolved_ad)
            resolved_cv_name = os.path.basename(resolved_cv) if resolved_cv else ""
            resolved_ad_name = os.path.basename(resolved_ad) if resolved_ad else ""

            if model is None:
                diagnostic_state = "IP-ADAPTER: MODEL MISSING"
            elif ipa_mod is None:
                diagnostic_state = "IP-ADAPTER: PACK MISSING"
                print("[SSG Copycat] ComfyUI_IPAdapter_plus not found; passing model through untouched.")
            elif not resolved_cv or not resolved_ad:
                diagnostic_state = "IP-ADAPTER: WEIGHTS MISSING"
                print(f"[SSG Copycat] Missing CLIP-Vision or IP-Adapter weights for {family_key}.")
            else:
                clip_vision = None
                try:
                    ipadapter_weights = (
                        ipa_mod.ipadapter_model_loader(resolved_ad)
                        if hasattr(ipa_mod, "ipadapter_model_loader")
                        else comfy.utils.load_torch_file(resolved_ad, safe_load=True)
                    )
                    import comfy.clip_vision
                    clip_vision = comfy.clip_vision.load(resolved_cv)
                    ipadapter_bundle = {
                        "ipadapter": {"model": ipadapter_weights},
                        "clipvision": {"model": clip_vision},
                    }

                    combine_mode = "average" if fusion_strategy == "Normalized Average" else "concat"
                    ipa_runner = ipa_mod.IPAdapterAdvanced()

                    use_mode_b = str(effective_mode).startswith("Mode B") or str(effective_mode).strip().upper() == "B"
                    mode_a_box_mask_lookup = {}
                    mode_a_bg_mask = None
                    if not use_mode_b:
                        lane_bus = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
                        prompting_info = lane_bus.get("prompting", {}) if isinstance(lane_bus.get("prompting"), dict) else {}
                        has_regional_tensor = prompting_info.get("regional_masks_tensor") is not None
                        active_regional_slots = {int(e["slot_index"]) for e in slot_entries if int(e["slot_index"]) >= 1}
                        mode_a_box_mask_lookup, mode_a_bg_mask = _build_mode_a_slot_masks(
                            lane_bus, active_regional_slots=active_regional_slots
                        )
                        has_mode_a_masks = bool(mode_a_box_mask_lookup) or mode_a_bg_mask is not None or has_regional_tensor
                        if not lane_bus or not has_mode_a_masks:
                            print(
                                f"[SSG Copycat] Mode A locked out on lane {lane}: "
                                "no SSG workflow / Lip Service regional masks present. "
                                "Falling back to Mode B (Turnaround)."
                            )
                            effective_mode = "Mode B (Turnaround)"
                            use_mode_b = True

                    if use_mode_b:
                        batch_imgs = torch.cat([e["processed_ref"] for e in slot_entries], dim=0)
                        active_weight = sum(e["weight"] for e in slot_entries) / len(slot_entries)
                        s_at = min(e["start_step"] for e in slot_entries)
                        e_at = max(e["end_step"] for e in slot_entries)
                        slot_modes = [str(e.get("mode", "Face") or "Face").strip().lower() for e in slot_entries]
                        if any(m == "face" for m in slot_modes):
                            mode_b_weight_type = "linear"
                        elif slot_modes and all(m == "style" for m in slot_modes):
                            mode_b_weight_type = "style transfer"
                        elif slot_modes and all(m == "full frame" for m in slot_modes):
                            mode_b_weight_type = "composition"
                        else:
                            mode_b_weight_type = "linear"
                        mode_b_embeds_scaling = "K+V" if mode_b_weight_type == "linear" else "V only"
                        res = ipa_runner.apply_ipadapter(
                            model=patched_model,
                            ipadapter=ipadapter_bundle,
                            image=batch_imgs,
                            weight=active_weight,
                            weight_type=mode_b_weight_type,
                            combine_embeds=combine_mode,
                            start_at=s_at,
                            end_at=e_at,
                            embeds_scaling=mode_b_embeds_scaling,
                        )
                        patched_model = res[0] if isinstance(res, (tuple, list)) else res
                    else:
                        # Mode A (Regional Multi-Character): subtract only active regional character boxes
                        # from Slot 0 (GLOBAL) and apply Slots 1-6 with their respective regional masks.
                        for entry in slot_entries:
                            s_idx = int(entry["slot_index"])
                            slot_mask = mode_a_bg_mask if s_idx == 0 else mode_a_box_mask_lookup.get(s_idx)
                            if slot_mask is None:
                                print(
                                    f"[SSG Copycat] Mode A skipping Slot {s_idx}: "
                                    "no matching Lip Service regional mask on this lane."
                                )
                                continue
                            slot_mode_str = entry.get("mode", "Face")
                            slot_weight_type = _map_slot_mode_to_weight_type(slot_mode_str)
                            slot_embeds_scaling = _resolve_embeds_scaling(slot_mode_str)
                            apply_kwargs = {
                                "model": patched_model,
                                "ipadapter": ipadapter_bundle,
                                "image": entry["processed_ref"],
                                "weight": entry["weight"],
                                "weight_type": slot_weight_type,
                                "combine_embeds": combine_mode,
                                "start_at": entry["start_step"],
                                "end_at": entry["end_step"],
                                "embeds_scaling": slot_embeds_scaling,
                            }
                            try:
                                res = ipa_runner.apply_ipadapter(attn_mask=slot_mask, **apply_kwargs)
                            except TypeError:
                                res = ipa_runner.apply_ipadapter(**apply_kwargs)
                            patched_model = res[0] if isinstance(res, (tuple, list)) else res

                    is_active = True
                    diagnostic_state = "IP-ADAPTER ACTIVE"
                    if str(effective_mode).startswith("Mode B") or str(effective_mode).strip().upper() == "B":
                        verbose_summary = (
                            f"Copycat Mode B active: {len(slot_entries)} slot(s) | "
                            f"{mode_b_weight_type} ({mode_b_embeds_scaling}, {combine_mode}) | "
                            f"avg w={active_weight:.2f} | steps {s_at:.2f}-{e_at:.2f} | "
                            f"{resolved_cv_name} + {resolved_ad_name}"
                        )
                    else:
                        avg_w = sum(e["weight"] for e in slot_entries) / len(slot_entries)
                        s_at = min(e["start_step"] for e in slot_entries)
                        e_at = max(e["end_step"] for e in slot_entries)
                        verbose_summary = (
                            f"Copycat Mode A active: {len(slot_entries)} slot(s) | "
                            f"{combine_mode} | avg w={avg_w:.2f} | steps {s_at:.2f}-{e_at:.2f} | "
                            f"{resolved_cv_name} + {resolved_ad_name}"
                        )
                except Exception as e:
                    diagnostic_state = "IP-ADAPTER: APPLY FAILED"
                    apply_error = f"{type(e).__name__}: {e}"
                    print(f"[SSG Copycat] IPAdapterAdvanced().apply_ipadapter failed: {apply_error}")
                finally:
                    if clip_vision is not None:
                        del clip_vision
                    mm.soft_empty_cache()

        elif copycat_group in (2, 3):
            # ── CATEGORY 2 (NATIVE EDIT DiT) & CATEGORY 3 (EXPERIMENTAL / STYLE-REF DiT) ──
            is_experimental = (copycat_group == 3)
            if vae is None:
                diagnostic_state = "STYLE-REF: VAE MISSING" if is_experimental else "NATIVE EDIT REF: VAE MISSING"
                print(f"[SSG Copycat] Category {copycat_group} ({family_key}) requires VAE input to encode reference latents.")
            elif positive is None:
                diagnostic_state = "STYLE-REF: POSITIVE MISSING" if is_experimental else "NATIVE EDIT REF: POSITIVE MISSING"
            else:
                is_mode_a = not (str(effective_mode).startswith("Mode B") or str(effective_mode).strip().upper() == "B")
                is_krea2 = str(family_key or "").strip().lower().startswith("krea2")
                lane_bus = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
                mode_a_boxes = _collect_mode_a_regional_boxes(lane_bus) if is_mode_a else []
                box_footprints: Dict[int, list] = {}
                for b_meta in mode_a_boxes:
                    bid = int(b_meta.get("id", 0))
                    if 1 <= bid <= 6:
                        box_footprints[bid] = list(_resolve_copycat_box_footprint(b_meta))

                ref_latents = []
                ref_meta: List[Dict[str, Any]] = []
                for entry in slot_entries:
                    try:
                        prepared_native = _prepare_native_dit_reference(
                            entry["raw_image"], mode=entry.get("mode", "Full Frame")
                        )
                        enc = vae.encode(prepared_native[:, :, :, :3])
                        ref_latents.append(enc)
                        s_idx = int(entry["slot_index"])
                        has_matching_box = is_mode_a and (1 <= s_idx <= 6) and (s_idx in box_footprints)
                        slot_meta = {
                            "slot_index": s_idx,
                            "box_id": s_idx if has_matching_box else (0 if s_idx == 0 else None),
                            "regional_scoped": bool(has_matching_box and is_krea2),
                            "footprint": box_footprints.get(s_idx) if has_matching_box else None,
                            "start_step": float(entry["start_step"]),
                            "end_step": float(entry["end_step"]),
                            "mode": entry.get("mode", "Full Frame"),
                            "execution_mode": effective_mode,
                            "family_key": family_key,
                        }
                        if is_experimental:
                            slot_meta["experimental"] = True
                        ref_meta.append(slot_meta)
                    except Exception as e:
                        print(f"[SSG Copycat] Native VAE encode failed for slot {entry['slot_index']}: {e}")

                if ref_latents:
                    extra_cond_values = None
                    if copycat_group == 2 and (family_key == "qwen_image_edit" or len(ref_latents) > 1):
                        extra_cond_values = {"reference_latents_method": "index_timestep_zero"}
                    patched_positive = _attach_reference_latents(
                        positive,
                        ref_latents,
                        ref_meta=ref_meta,
                        extra_cond_values=extra_cond_values,
                    )
                    is_active = True
                    diagnostic_state = "STYLE-REF ACTIVE (EXPERIMENTAL)" if is_experimental else "NATIVE EDIT REF ACTIVE"
                    verbose_summary = (
                        f"Copycat {effective_mode} active ({diagnostic_state}): "
                        f"{len(slot_entries)} slot(s) | family={family_key} | ref_latents={len(ref_latents)}"
                    )
                else:
                    diagnostic_state = "STYLE-REF: ENCODE FAILED" if is_experimental else "NATIVE EDIT REF: ENCODE FAILED"

        else:
            # ── CATEGORY 4: AUTO-BYPASS (TEXT-ONLY / INCOMPATIBLE ARCHITECTURES) ──
            diagnostic_state = "AUTO-BYPASS (UNSUPPORTED)"
            is_active = False

        # ----------------------------------------------------------------------
        # 3. BUS TELEMETRY & LIVE BANNER SYNC
        # ----------------------------------------------------------------------
        if not verbose_summary:
            if diagnostic_state == "IP-ADAPTER: APPLY FAILED" and apply_error:
                verbose_summary = f"{diagnostic_state}: {apply_error}"
            elif diagnostic_state == "IP-ADAPTER: WEIGHTS MISSING":
                verbose_summary = f"{diagnostic_state} (family={family_key})"
            elif family_key:
                verbose_summary = f"{diagnostic_state} (family={family_key})"
            else:
                verbose_summary = diagnostic_state

        telemetry_envelope = {
            "node_id": str(unique_id or ""),
            "lane": lane,
            "family_key": family_key,
            "routing_source": routing_source,
            "arch_override": arch_override,
            "architecture_display": model_spec.display_name,
            "copycat_group": copycat_group,
            "copycat_mode": copycat_mode,
            "diagnostic_state": diagnostic_state,
            "verbose_summary": verbose_summary,
            "resolved_clip_vision": resolved_cv_name,
            "resolved_ipadapter": resolved_ad_name,
            "bypassed": is_bypassed,
            "pack_installed": pack_installed,
            "weights_ready": weights_ready,
            "vae_linked": vae_linked,
            "is_supported": (copycat_group in (1, 2, 3)),
            "is_active": is_active,
            "active_bank": active_bank,
            "execution_mode": effective_mode,
            "master_strength": master_strength,
            "active_slot_count": len(compiled_slots_payload),
            "slots": compiled_slots_payload,
            "reference_latents_meta": ref_meta,
        }

        update_bus_lane(lane, "ip_adapter", telemetry_envelope)
        try:
            PromptServer.instance.send_sync("ssg_copycat_status", telemetry_envelope)
        except Exception:
            pass

        return (patched_model, patched_positive)


NODE_CLASS_MAPPINGS = {"SSGCopycat": SSGCopycat}
NODE_DISPLAY_NAME_MAPPINGS = {"SSGCopycat": "SSG Copycat"}
