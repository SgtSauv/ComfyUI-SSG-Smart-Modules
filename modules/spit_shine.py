# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/spit_shine.py
# Status: Zero-Wire Control Deck, Tiled Super-Resolution, Full 16-Parameter Darkroom Suite (Exposure, Brightness, Contrast, Highlights, Shadows, Whites, Blacks, Saturation, Vibrance, Hue, Tint, Color Temperature, Sharpness, Clarity, Vignette, Grain), LAB Color Anchor, Trilinear .cube LUT Interpolator, Optical Halation, Selective Mask Gating, Uncompromised Fast-Path Hardware Bypass Guard, & Live Bus Broadcasting
# ==========================================================================

import os
import re
import math
import json
import gc
import numpy as np
import torch
import torch.nn.functional as F
import folder_paths
import comfy.utils
from comfy import model_management
try:
    from server import PromptServer
except Exception:
    PromptServer = None

try:
    from comfy_extras.nodes_upscale_model import load_upscale_model_state_dict
except ImportError:
    try:
        from spandrel import ModelLoader
        def load_upscale_model_state_dict(sd):
            return ModelLoader().load_from_state_dict(sd)
    except ImportError:
        load_upscale_model_state_dict = None

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    parse_bus_lane,
    update_bus_lane,
    unpack_image_batch,
    repack_image_batch,
    save_module_defaults,
)

# Register /models/luts if not already present in folder_paths
if "luts" not in folder_paths.folder_names_and_paths:
    base_lut_dir = os.path.join(folder_paths.models_dir, "luts")
    os.makedirs(base_lut_dir, exist_ok=True)
    folder_paths.folder_names_and_paths["luts"] = ([base_lut_dir], {".cube", ".CUBE"})

# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT (FOR THE SOCKET)
# ==========================================================================
SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_spit_shine",
    "display_name": "Spit Shine",
    "node_type": "SSGSpitShine",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": False,
    "inputs": [
        {"name": "image", "type": "IMAGE"},
        {"name": "mask", "type": "MASK", "optional": True}
    ],
    "outputs": [
        {"name": "image", "type": "IMAGE", "fallback": "image"}
    ]
}

# ------------------------------------------------------------------------------
# 2. COLOR SPACE CONVERSION UTILITIES (LAB / RGB)
# ------------------------------------------------------------------------------
def rgb_to_xyz(rgb: torch.Tensor) -> torch.Tensor:
    mask = rgb > 0.04045
    rgb_lin = torch.where(mask, torch.pow((rgb + 0.055) / 1.055, 2.4), rgb / 12.92)
    r = rgb_lin[..., 0]
    g = rgb_lin[..., 1]
    b = rgb_lin[..., 2]
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    return torch.stack([x, y, z], dim=-1)

def xyz_to_lab(xyz: torch.Tensor) -> torch.Tensor:
    xn, yn, zn = 0.95047, 1.00000, 1.08883
    x = xyz[..., 0] / xn
    y = xyz[..., 1] / yn
    z = xyz[..., 2] / zn
    delta = 6.0 / 29.0
    fx = torch.where(x > (delta ** 3), torch.pow(x.clamp(min=1e-8), 1.0 / 3.0), (x / (3 * delta ** 2)) + (4.0 / 29.0))
    fy = torch.where(y > (delta ** 3), torch.pow(y.clamp(min=1e-8), 1.0 / 3.0), (y / (3 * delta ** 2)) + (4.0 / 29.0))
    fz = torch.where(z > (delta ** 3), torch.pow(z.clamp(min=1e-8), 1.0 / 3.0), (z / (3 * delta ** 2)) + (4.0 / 29.0))
    l = (116.0 * fy) - 16.0
    a = 500.0 * (fx - fy)
    b = 200.0 * (fy - fz)
    return torch.stack([l, a, b], dim=-1)

def lab_to_xyz(lab: torch.Tensor) -> torch.Tensor:
    xn, yn, zn = 0.95047, 1.00000, 1.08883
    l = lab[..., 0]
    a = lab[..., 1]
    b = lab[..., 2]
    fy = (l + 16.0) / 116.0
    fx = fy + (a / 500.0)
    fz = fy - (b / 200.0)
    delta = 6.0 / 29.0
    x = torch.where(fx > delta, torch.pow(fx, 3.0), (fx - (16.0 / 116.0)) * 3 * (delta ** 2)) * xn
    y = torch.where(fy > delta, torch.pow(fy, 3.0), (fy - (16.0 / 116.0)) * 3 * (delta ** 2)) * yn
    z = torch.where(fz > delta, torch.pow(fz, 3.0), (fz - (16.0 / 116.0)) * 3 * (delta ** 2)) * zn
    return torch.stack([x, y, z], dim=-1)

def xyz_to_rgb(xyz: torch.Tensor) -> torch.Tensor:
    x = xyz[..., 0]
    y = xyz[..., 1]
    z = xyz[..., 2]
    r = x * 3.2404542 - y * 1.5371385 - z * 0.4985314
    g = -x * 0.9692660 + y * 1.8760108 + z * 0.0415560
    b = x * 0.0556434 - y * 0.2040259 + z * 1.0572252
    rgb_lin = torch.stack([r, g, b], dim=-1).clamp(min=0.0)
    mask = rgb_lin > 0.0031308
    rgb = torch.where(mask, 1.055 * torch.pow(rgb_lin.clamp(min=1e-8), 1.0 / 2.4) - 0.055, 12.92 * rgb_lin)
    return rgb.clamp(0.0, 1.0)

def rgb_to_lab(rgb: torch.Tensor) -> torch.Tensor:
    return xyz_to_lab(rgb_to_xyz(rgb))

def lab_to_rgb(lab: torch.Tensor) -> torch.Tensor:
    return xyz_to_rgb(lab_to_xyz(lab))

# ------------------------------------------------------------------------------
# 3. COMPREHENSIVE 16-PARAMETER DARKROOM ENGINE
# ------------------------------------------------------------------------------
def apply_darkroom_suite(img: torch.Tensor,
                         exposure: float = 0.0,
                         brightness: float = 0.0,
                         contrast: float = 1.0,
                         highlights: float = 0.0,
                         shadows: float = 0.0,
                         whites: float = 0.0,
                         blacks: float = 0.0,
                         saturation: float = 1.0,
                         vibrance: float = 0.0,
                         hue: float = 0.0,
                         color_temperature: float = 0.0,
                         color_tint: float = 0.0,
                         sharpness: float = 0.0,
                         micro_clarity: float = 0.0,
                         vignette: float = 0.0) -> torch.Tensor:
    res = img

    # 1. Exposure (Logarithmic Gain)
    if exposure != 0.0:
        res = res * (2.0 ** exposure)

    # 2. Brightness (Linear DC Offset)
    if brightness != 0.0:
        res = res + (brightness * 0.25)

    # 3. Black Floor Pedestal & White Clipping Adjustments
    if blacks != 0.0:
        lum = res[..., 0] * 0.2126 + res[..., 1] * 0.7152 + res[..., 2] * 0.0722
        black_weight = torch.clamp(1.0 - (lum / 0.35), min=0.0, max=1.0).unsqueeze(-1)
        res = res + (blacks * 0.15 * black_weight)

    if whites != 0.0:
        lum = res[..., 0] * 0.2126 + res[..., 1] * 0.7152 + res[..., 2] * 0.0722
        white_weight = torch.clamp((lum - 0.65) / 0.35, min=0.0, max=1.0).unsqueeze(-1)
        res = res + (whites * 0.15 * white_weight)

    # 4. Parametric Highlights and Shadows
    if highlights != 0.0 or shadows != 0.0:
        lum = (res[..., 0] * 0.2126 + res[..., 1] * 0.7152 + res[..., 2] * 0.0722).unsqueeze(-1)
        if highlights != 0.0:
            h_weight = torch.clamp((lum - 0.5) / 0.5, min=0.0, max=1.0) ** 1.5
            res = res + (highlights * 0.35 * h_weight)
        if shadows != 0.0:
            s_weight = torch.clamp((0.5 - lum) / 0.5, min=0.0, max=1.0) ** 1.5
            res = res + (shadows * 0.35 * s_weight)

    # 5. Pivot Contrast S-Curve
    if contrast != 1.0:
        res = (res - 0.5) * contrast + 0.5

    res = res.clamp(0.0, 1.0)

    # 6. Orthogonal Color Temperature (Kelvin Amber-Blue) & Tint (Magenta-Green)
    if color_temperature != 0.0 or color_tint != 0.0:
        temp_val = color_temperature / 100.0
        tint_val = color_tint / 100.0

        r_gain = 1.0 + (temp_val * 0.22) + (tint_val * 0.18)
        g_gain = 1.0 - (tint_val * 0.25)
        b_gain = 1.0 - (temp_val * 0.22) + (tint_val * 0.10)

        gain_vec = torch.tensor([r_gain, g_gain, b_gain], device=res.device, dtype=res.dtype).view(1, 1, 1, 3)
        res = (res * gain_vec).clamp(0.0, 1.0)

    # 7. Hue Rotation
    if hue != 0.0:
        angle = math.radians(hue)
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        mat = torch.tensor([
            [0.213 + cos_a * 0.787 - sin_a * 0.213, 0.715 - cos_a * 0.715 - sin_a * 0.715, 0.072 - cos_a * 0.072 + sin_a * 0.928],
            [0.213 - cos_a * 0.213 + sin_a * 0.143, 0.715 + cos_a * 0.285 + sin_a * 0.140, 0.072 - cos_a * 0.072 - sin_a * 0.283],
            [0.213 - cos_a * 0.213 - sin_a * 0.787, 0.715 - cos_a * 0.715 + sin_a * 0.715, 0.072 + cos_a * 0.928 + sin_a * 0.072]
        ], device=res.device, dtype=res.dtype)

        res = torch.matmul(res, mat.T).clamp(0.0, 1.0)

    # 8. Saturation and Smart Vibrance
    if saturation != 1.0 or vibrance != 0.0:
        lum = (res[..., 0] * 0.2126 + res[..., 1] * 0.7152 + res[..., 2] * 0.0722).unsqueeze(-1)
        if saturation != 1.0:
            res = lum + (res - lum) * saturation
        if vibrance != 0.0:
            max_c, _ = torch.max(res, dim=-1, keepdim=True)
            min_c, _ = torch.min(res, dim=-1, keepdim=True)
            current_sat = (max_c - min_c) / (max_c.clamp(min=1e-6))
            vib_factor = 1.0 + (vibrance * (1.0 - current_sat) * 1.5)
            res = lum + (res - lum) * vib_factor
        res = res.clamp(0.0, 1.0)

    # 9. Spatial Filters: Sharpness and Clarity
    if sharpness > 0.0 or micro_clarity != 0.0:
        perm = res.permute(0, 3, 1, 2)
        if sharpness > 0.0:
            blur_kernel = torch.ones((1, 1, 3, 3), device=res.device, dtype=res.dtype) / 9.0
            blur_kernel = blur_kernel.repeat(3, 1, 1, 1)
            sharp_blur = F.conv2d(perm, blur_kernel, padding=1, groups=3)
            high_freq = perm - sharp_blur
            perm = perm + (high_freq * sharpness * 1.5)

        if micro_clarity != 0.0:
            clarity_blur = F.avg_pool2d(perm, kernel_size=9, stride=1, padding=4)
            mid_freq = perm - clarity_blur
            perm = perm + (mid_freq * micro_clarity * 1.2)

        res = perm.permute(0, 2, 3, 1).clamp(0.0, 1.0)

    # 10. Vignette Falloff
    if vignette > 0.0:
        B, H, W, _ = res.shape
        y_grid = torch.linspace(-1.0, 1.0, H, device=res.device, dtype=res.dtype).view(1, H, 1, 1)
        x_grid = torch.linspace(-1.0, 1.0, W, device=res.device, dtype=res.dtype).view(1, 1, W, 1)
        dist = torch.sqrt(x_grid ** 2 + y_grid ** 2)
        vignette_mask = torch.clamp(1.0 - (dist * (vignette * 0.75)), min=0.0, max=1.0)
        res = (res * vignette_mask).clamp(0.0, 1.0)

    return res

# ------------------------------------------------------------------------------
# 4. .CUBE LUT DISCOVERY, PARSER & TRILINEAR INTERPOLATION ENGINE
# ------------------------------------------------------------------------------
_LUT_CACHE = {}

def get_lut_files():
    try:
        files = folder_paths.get_filename_list("luts")
        clean = [f.replace("\\", "/").lstrip("/") for f in files if f.lower().endswith(".cube")]
        return ["None"] + sorted(clean)
    except Exception:
        return ["None"]

def resolve_lut_path(lut_name: str) -> str:
    if not lut_name or lut_name in ("None", ""):
        return None
    clean_name = lut_name.replace("\\", "/").lstrip("/")
    path = folder_paths.get_full_path("luts", clean_name)
    if path and os.path.exists(path):
        return path
    base_path = os.path.join(folder_paths.models_dir, "luts", clean_name)
    if os.path.exists(base_path):
        return base_path
    return None

def load_cube_lut(lut_path: str, device: torch.device):
    if not lut_path or not os.path.exists(lut_path):
        return None
    if lut_path in _LUT_CACHE:
        cached = _LUT_CACHE[lut_path]
        if isinstance(cached, tuple) and len(cached) == 3:
            lut_tensor, domain_min_t, domain_max_t = cached
            return (
                lut_tensor.to(device),
                domain_min_t.to(device),
                domain_max_t.to(device),
            )
        default_min = torch.tensor([0.0, 0.0, 0.0], dtype=torch.float32, device=device)
        default_max = torch.tensor([1.0, 1.0, 1.0], dtype=torch.float32, device=device)
        return (cached.to(device), default_min, default_max)

    size = 0
    domain_min = [0.0, 0.0, 0.0]
    domain_max = [1.0, 1.0, 1.0]
    data = []
    with open(lut_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            key = parts[0].upper()
            if key == "LUT_3D_SIZE" and len(parts) >= 2:
                try:
                    size = int(parts[1])
                except ValueError:
                    continue
            elif key == "DOMAIN_MIN" and len(parts) >= 4:
                try:
                    domain_min = [float(parts[1]), float(parts[2]), float(parts[3])]
                except ValueError:
                    continue
            elif key == "DOMAIN_MAX" and len(parts) >= 4:
                try:
                    domain_max = [float(parts[1]), float(parts[2]), float(parts[3])]
                except ValueError:
                    continue
            elif len(parts) == 3:
                try:
                    data.append([float(parts[0]), float(parts[1]), float(parts[2])])
                except ValueError:
                    continue

    if size == 0 or len(data) != (size ** 3):
        return None

    lut_tensor = torch.tensor(data, dtype=torch.float32)
    lut_tensor = lut_tensor.view(size, size, size, 3).permute(3, 0, 1, 2).unsqueeze(0)
    domain_min_t = torch.tensor(domain_min, dtype=torch.float32)
    domain_max_t = torch.tensor(domain_max, dtype=torch.float32)
    _LUT_CACHE[lut_path] = (lut_tensor, domain_min_t, domain_max_t)
    return (
        lut_tensor.to(device),
        domain_min_t.to(device),
        domain_max_t.to(device),
    )

def apply_lut(image: torch.Tensor, lut_path: str, intensity: float) -> torch.Tensor:
    if intensity <= 0.0 or not lut_path:
        return image

    device = image.device
    loaded = load_cube_lut(lut_path, device)
    if loaded is None:
        return image

    if isinstance(loaded, tuple) and len(loaded) == 3:
        lut_tensor, domain_min, domain_max = loaded
    else:
        lut_tensor = loaded
        domain_min = torch.tensor([0.0, 0.0, 0.0], dtype=torch.float32, device=device)
        domain_max = torch.tensor([1.0, 1.0, 1.0], dtype=torch.float32, device=device)

    B, H, W, C = image.shape
    d_min = domain_min.to(device=device, dtype=image.dtype).view(1, 1, 1, 3)
    d_max = domain_max.to(device=device, dtype=image.dtype).view(1, 1, 1, 3)
    span = (d_max - d_min).clamp(min=1e-6)
    normalized = (image - d_min) / span
    grid = (normalized.unsqueeze(1) * 2.0 - 1.0)

    graded = F.grid_sample(
        lut_tensor.expand(B, -1, -1, -1, -1),
        grid,
        mode="bilinear",
        padding_mode="border",
        align_corners=True
    )
    graded = graded.squeeze(2).permute(0, 2, 3, 1)

    if intensity >= 1.0:
        return graded.clamp(0.0, 1.0)
    return (image * (1.0 - intensity) + graded * intensity).clamp(0.0, 1.0)

# ------------------------------------------------------------------------------
# 5. TILED NEURAL SUPER-RESOLUTION RUNTIME
# ------------------------------------------------------------------------------
def upscale_tiled(model, image: torch.Tensor, tile_size: int = 512, tile_overlap: int = 64) -> torch.Tensor:
    inner_model = getattr(model, "model", model)

    device = model_management.get_torch_device()
    image = image.to(device)
    B, H, W, C = image.shape
    image_perm = image.permute(0, 3, 1, 2)

    scale_factor = getattr(model, "scale", getattr(inner_model, "scale", 4))
    out_H = H * scale_factor
    out_W = W * scale_factor

    output = torch.zeros((B, C, out_H, out_W), device=device)
    weight_map = torch.zeros((1, 1, out_H, out_W), device=device)

    stride = tile_size - tile_overlap
    y_steps = max(1, math.ceil((H - tile_overlap) / stride)) if H > tile_size else 1
    x_steps = max(1, math.ceil((W - tile_overlap) / stride)) if W > tile_size else 1

    try:
        model_dtype = next(inner_model.parameters()).dtype
    except (AttributeError, StopIteration):
        model_dtype = torch.float32

    for yi in range(y_steps):
        y1 = min(yi * stride, max(0, H - tile_size))
        y2 = min(y1 + tile_size, H)
        for xi in range(x_steps):
            x1 = min(xi * stride, max(0, W - tile_size))
            x2 = min(x1 + tile_size, W)

            tile_in = image_perm[:, :, y1:y2, x1:x2]
            with torch.no_grad():
                tile_in = tile_in.to(device=device, dtype=model_dtype)
                tile_out = model(tile_in)

            out_y1, out_y2 = y1 * scale_factor, y2 * scale_factor
            out_x1, out_x2 = x1 * scale_factor, x2 * scale_factor

            t_h = out_y2 - out_y1
            t_w = out_x2 - out_x1

            fy = torch.ones(t_h, device=device)
            fx = torch.ones(t_w, device=device)
            ov_scaled = tile_overlap * scale_factor

            if y1 > 0 and t_h > ov_scaled:
                fy[:ov_scaled] = torch.linspace(0, 1, ov_scaled, device=device)
            if y2 < H and t_h > ov_scaled:
                fy[-ov_scaled:] = torch.linspace(1, 0, ov_scaled, device=device)
            if x1 > 0 and t_w > ov_scaled:
                fx[:ov_scaled] = torch.linspace(0, 1, ov_scaled, device=device)
            if x2 < W and t_w > ov_scaled:
                fx[-ov_scaled:] = torch.linspace(1, 0, ov_scaled, device=device)

            tile_weight = (fy.unsqueeze(1) * fx.unsqueeze(0)).unsqueeze(0).unsqueeze(0)

            output[:, :, out_y1:out_y2, out_x1:out_x2] += tile_out * tile_weight
            weight_map[:, :, out_y1:out_y2, out_x1:out_x2] += tile_weight

    weight_map = weight_map.clamp(min=1e-6)
    output = (output / weight_map).permute(0, 2, 3, 1).clamp(0.0, 1.0)
    return output

# ------------------------------------------------------------------------------
# 5B. FACE-CROP SLOT BINDING & FOREIGN CHARACTER / EYE TRIGGER ISOLATION
# ------------------------------------------------------------------------------
_RAW_LORA_TAG_RE = re.compile(r"<lora:[^>]+>", re.IGNORECASE)
_GENERIC_SLOT_KEEP_TERMS = frozenset({
    "1girl", "1boy", "2girls", "2boys", "solo", "girl", "boy", "woman", "man",
    "female", "male", "person", "character", "detailed face", "detailed eyes",
    "expressive eyes", "clear expressive eyes", "natural skin texture",
    "sharp facial features", "smooth skin", "soft blush", "masterpiece", "best quality",
})
_DISTINCTIVE_EYE_AND_TRAIT_RE = re.compile(
    r"(?<![a-z])(?:"
    r"(?:(?:glowing|luminous|bright|neon|vivid|piercing|dark|deep|pale|crimson|scarlet|ruby|red|blue|azure|cobalt|cyan|emerald|green|amber|gold|golden|yellow|violet|purple|pink|magenta|silver|white|black|orange|teal|aqua)[\s_-]+)*"
    r"(?:spiral|ringed|swirl(?:ing)?|concentric|hypnotic|star(?:[\s_-]*shaped)?|heart(?:[\s_-]*shaped)?|cross(?:[\s_-]*shaped)?|slit|cat|dragon|reptilian|vertical|glowing|fiery|crazy|empty|blank|x-shaped)[\s_-]+(?:eyes?|pupils?|irises?)"
    r"|(?:glowing|red|crimson|scarlet|violet|purple|pink|magenta|yellow|golden|amber|silver|white|black|cyan|emerald|azure|blue|green|heterochromi[ac])[\s_-]+(?:eyes?|pupils?|sclera)"
    r"|heterochromia(?:[\s_-]+eyes?)?"
    r"|(?:black|dark|red|colored)[\s_-]+sclera"
    r"|(?:vampire|sharp|pointed|long)[\s_-]+(?:fangs?|teeth|ears?)"
    r"|(?:elf|pointy|pointed|cat|fox|wolf|bunny|rabbit|demon|animal)[\s_-]+ears?"
    r"|(?:demon|oni|devil|dragon|curved|glowing)[\s_-]+horns?"
    r"|(?:fangs?|third[\s_-]+eye|eye[\s_-]*patch|facial[\s_-]+tattoo|face[\s_-]+markings?)"
    r")(?![a-z])",
    re.IGNORECASE,
)


def _to_2d_mask_float(mask):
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


def extract_slot_active_loras(slot_box: dict, unified_slots: dict = None, regional_lora_map: dict = None) -> list:
    """Returns strictly the active LoRA stack assigned to `slot_box` (empty list for non-LoRA co-stars)."""
    if not isinstance(slot_box, dict):
        return []
    bid = int(slot_box.get("id", 0) or 0)
    raw_items = []
    for k in ("lora_stack", "loras"):
        v = slot_box.get(k)
        if isinstance(v, list):
            raw_items.extend(v)
        elif isinstance(v, dict):
            raw_items.append(v)
    for k in ("matched_lora", "lora"):
        v = slot_box.get(k)
        if isinstance(v, dict):
            raw_items.append(v)
    if isinstance(unified_slots, dict) and bid > 0:
        slot_ent = unified_slots.get(f"slot_{bid}")
        if isinstance(slot_ent, dict):
            if isinstance(slot_ent.get("lora_stack"), list):
                raw_items.extend(slot_ent["lora_stack"])
            if isinstance(slot_ent.get("lora"), dict):
                raw_items.append(slot_ent["lora"])
    if isinstance(regional_lora_map, dict) and bid > 0:
        for mk in (bid, str(bid)):
            v = regional_lora_map.get(mk)
            if isinstance(v, dict):
                raw_items.append(v)
            elif isinstance(v, list):
                raw_items.extend(v)

    deduped, seen = [], set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if item.get("bypass") is True or item.get("enabled") is False:
            continue
        fname = str(item.get("file") or item.get("lora_name") or item.get("name") or "").strip()
        if not fname or fname.lower() == "none":
            continue
        fk = os.path.normcase(os.path.basename(fname))
        if fk not in seen:
            seen.add(fk)
            deduped.append(item)
    return deduped


def _extract_slot_prompt_blob(slot_box: dict, unified_slots: dict = None) -> str:
    if not isinstance(slot_box, dict):
        return ""
    bid = int(slot_box.get("id", 0) or 0)
    parts = []
    for k in ("compiled_prompt", "prompt", "user_prompt"):
        v = slot_box.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v.strip())
    if isinstance(unified_slots, dict) and bid > 0:
        se = unified_slots.get(f"slot_{bid}")
        if isinstance(se, dict) and isinstance(se.get("prompt"), str) and se["prompt"].strip():
            parts.append(se["prompt"].strip())
    dna = slot_box.get("dna_payload")
    if isinstance(dna, dict):
        comp = dna.get("compiled_dialects")
        if isinstance(comp, dict) and isinstance(comp.get("positive"), dict):
            for dk in ("natural", "prose", "booru", "pony"):
                dv = comp["positive"].get(dk)
                if isinstance(dv, str) and dv.strip():
                    parts.append(dv.strip())
        for dk in ("_compiled_positive", "positive", "prompt"):
            dv = dna.get(dk)
            if isinstance(dv, str) and dv.strip():
                parts.append(dv.strip())
    return ", ".join(parts)


def extract_slot_character_and_eye_triggers(
    slot_box: dict,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
) -> list:
    """
    Extracts character identity anchors, LoRA triggers, and distinctive eye/facial trait
    descriptors belonging to a single slot so they can be stripped from foreign slots' face crops.
    """
    if not isinstance(slot_box, dict):
        return []
    terms, seen = [], set()

    def _add_term(raw_val):
        if not isinstance(raw_val, str):
            return
        cleaned = _RAW_LORA_TAG_RE.sub("", raw_val)
        for seg in re.split(r"[,;\n]+", cleaned):
            s = seg.strip(" .")
            if len(s) < 3:
                continue
            low = re.sub(r"[\s_]+", " ", s.lower()).strip()
            if low in _GENERIC_SLOT_KEEP_TERMS:
                continue
            if low not in seen:
                seen.add(low)
                terms.append(s)

    for lora_item in extract_slot_active_loras(slot_box, unified_slots=unified_slots, regional_lora_map=regional_lora_map):
        for k in ("primary_anchor", "anchor", "character_name", "trigger", "trigger_word", "name"):
            _add_term(lora_item.get(k))
        for k in ("selected_triggers", "triggers", "trigger_words", "trained_words", "all_triggers", "author_triggers"):
            val = lora_item.get(k)
            if isinstance(val, list):
                for t in val:
                    if isinstance(t, str):
                        _add_term(t)
                    elif isinstance(t, dict) and isinstance(t.get("tag"), str):
                        _add_term(t["tag"])
            elif isinstance(val, str):
                _add_term(val)
        phys = lora_item.get("physical_descriptors")
        if isinstance(phys, dict):
            for pk in ("core", "secondary", "all"):
                for t in (phys.get(pk) or []):
                    if isinstance(t, str):
                        _add_term(t)

    for k in ("identity_anchor", "character_name", "dna_name"):
        _add_term(slot_box.get(k))
    actor_val = str(slot_box.get("actor") or "").strip()
    if actor_val.lower().startswith("dna:"):
        _add_term(actor_val[4:].strip())

    prompt_blob = _extract_slot_prompt_blob(slot_box, unified_slots=unified_slots)
    if prompt_blob:
        for seg in re.split(r"[,;\n]+", prompt_blob):
            s = seg.strip(" .")
            if s and _DISTINCTIVE_EYE_AND_TRAIT_RE.search(s):
                _add_term(s)
        for m in _DISTINCTIVE_EYE_AND_TRAIT_RE.finditer(prompt_blob):
            _add_term(m.group(0))

    return terms


def strip_foreign_slot_triggers(
    prompt_text: str,
    matched_slot_id: int,
    regional_boxes: list,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
) -> tuple:
    """
    Explicitly strips foreign slots' character anchors, LoRA triggers, and distinctive
    eye/facial trait descriptors (e.g. Slot 1's glowing spiral eyes) from the matched
    slot's face-detailing conditioning while preserving every trait owned by `matched_slot_id`.
    Returns `(cleaned_prompt, stripped_terms)`.
    """
    raw = str(prompt_text or "").strip()
    if not raw or not regional_boxes or matched_slot_id is None:
        return raw, []

    own_keep_lower = set()
    matched_box = next(
        (b for b in regional_boxes if isinstance(b, dict) and int(b.get("id", 0) or 0) == int(matched_slot_id)),
        None,
    )
    if matched_box is not None:
        for t in extract_slot_character_and_eye_triggers(
            matched_box, unified_slots=unified_slots, regional_lora_map=regional_lora_map
        ):
            own_keep_lower.add(re.sub(r"[\s_]+", " ", t.lower()).strip())

    foreign_candidates, seen_foreign = [], set()
    for other in regional_boxes:
        if not isinstance(other, dict):
            continue
        oid = int(other.get("id", 0) or 0)
        if oid <= 0 or oid == int(matched_slot_id):
            continue
        for term in extract_slot_character_and_eye_triggers(
            other, unified_slots=unified_slots, regional_lora_map=regional_lora_map
        ):
            norm_t = re.sub(r"[\s_]+", " ", term.lower()).strip()
            if not norm_t or norm_t in own_keep_lower or norm_t in _GENERIC_SLOT_KEEP_TERMS:
                continue
            for variant in (term.strip(), norm_t, norm_t.replace(" ", "_")):
                v_low = variant.lower()
                if len(variant) >= 3 and v_low not in seen_foreign:
                    seen_foreign.add(v_low)
                    foreign_candidates.append(variant)

    if not foreign_candidates:
        return raw, []

    foreign_candidates.sort(key=len, reverse=True)
    result = _RAW_LORA_TAG_RE.sub("", raw)
    stripped = []
    for term in foreign_candidates:
        pat = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)
        if pat.search(result):
            result = pat.sub("", result)
            stripped.append(term)

    result = re.sub(r"\(\s*(?::[0-9.]+)?\s*\)", "", result)
    phrases = [re.sub(r"\s{2,}", " ", p).strip(" ,.;:-") for p in re.split(r"[,;\n]+", result)]
    cleaned = ", ".join(p for p in phrases if p)
    return cleaned, stripped


def assign_face_crops_to_slots(
    face_bboxes: list,
    img_w: int,
    img_h: int,
    regional_boxes: list,
    segmented_slot_masks: dict = None,
) -> dict:
    """
    Deterministic 1-to-1 spatial binding of detected face crops to slots via
    segmented slot mask IoU / face-overlap / centroid containment first, falling
    back to bounding-box footprint IoU / centroid matching when masks are absent.
    """
    if not face_bboxes or not regional_boxes:
        return {}

    safe_w = float(max(1, img_w))
    safe_h = float(max(1, img_h))
    seg_map = {}
    if isinstance(segmented_slot_masks, dict):
        for k, v in segmented_slot_masks.items():
            try:
                kid = int(k)
            except (TypeError, ValueError):
                continue
            m2d = _to_2d_mask_float(v)
            if m2d is not None:
                seg_map[kid] = m2d

    box_by_id = {}
    for b in regional_boxes:
        if isinstance(b, dict):
            bid = int(b.get("id", 0) or 0)
            if 1 <= bid <= 6:
                box_by_id[bid] = b

    candidates = []
    for face_idx, (bx1, by1, bx2, by2) in enumerate(face_bboxes):
        fcx, fcy = 0.5 * (bx1 + bx2), 0.5 * (by1 + by2)
        norm_cx, norm_cy = fcx / safe_w, fcy / safe_h
        nfx1, nfy1, nfx2, nfy2 = bx1 / safe_w, by1 / safe_h, bx2 / safe_w, by2 / safe_h
        norm_face_area = max(1e-6, (nfx2 - nfx1) * (nfy2 - nfy1))

        for bid, b in box_by_id.items():
            if bid in seg_map:
                m2d = seg_map[bid]
                mh, mw = int(m2d.shape[0]), int(m2d.shape[1])
                m_bin = (m2d > 0.25)
                mx1 = max(0, min(mw - 1, int(round(nfx1 * mw))))
                my1 = max(0, min(mh - 1, int(round(nfy1 * mh))))
                mx2 = max(mx1 + 1, min(mw, int(round(nfx2 * mw))))
                my2 = max(my1 + 1, min(mh, int(round(nfy2 * mh))))
                mcx = max(0, min(mw - 1, int(round(norm_cx * mw))))
                mcy = max(0, min(mh - 1, int(round(norm_cy * mh))))

                face_m_area = float(max(1, (mx2 - mx1) * (my2 - my1)))
                mask_area = float(m_bin.sum().item())
                inter_m = float(m_bin[my1:my2, mx1:mx2].sum().item())
                iofa = inter_m / face_m_area
                iou = inter_m / max(1.0, face_m_area + mask_area - inter_m)
                centroid_hit = bool(m_bin[mcy, mcx].item())

                if centroid_hit or iofa >= 0.15:
                    nz = torch.nonzero(m_bin, as_tuple=False)
                    if nz.numel() > 0:
                        m_cen_x = float(nz[:, 1].float().mean().item()) / float(max(1, mw))
                        m_top_y = float(nz[:, 0].min().item()) / float(max(1, mh))
                        m_bot_y = float(nz[:, 0].max().item()) / float(max(1, mh))
                        head_y = m_top_y + 0.18 * max(0.05, m_bot_y - m_top_y)
                        dist_sq = (norm_cx - m_cen_x) ** 2 + 0.5 * ((norm_cy - head_y) ** 2)
                    else:
                        dist_sq = 0.0
                    cost = (0.0 if centroid_hit else 0.35) + (1.0 - iofa) * 0.65 - 0.15 * iou + 0.25 * dist_sq
                    candidates.append((0, cost, face_idx, bid, "segmented_mask", iou, iofa, centroid_hit))
                    continue

            coords = b.get("coords") or b.get("coordinates")
            if not (isinstance(coords, (list, tuple)) and len(coords) >= 4):
                continue
            rx1, ry1, rx2, ry2 = [float(v) for v in coords[:4]]
            bcx, bcy = 0.5 * (rx1 + rx2), 0.5 * (ry1 + ry2)
            dist_sq = ((norm_cx - bcx) ** 2) + 0.5 * ((norm_cy - bcy) ** 2)
            contained = (rx1 <= norm_cx <= rx2 and ry1 <= norm_cy <= ry2)
            ix1, iy1 = max(nfx1, rx1), max(nfy1, ry1)
            ix2, iy2 = min(nfx2, rx2), min(nfy2, ry2)
            inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
            iofa = inter / norm_face_area
            box_area = max(1e-6, (rx2 - rx1) * (ry2 - ry1))
            iou = inter / max(1e-6, norm_face_area + box_area - inter)
            cost = (dist_sq - 0.10 * iou) if contained else ((1.0 + (1.0 - iofa) + dist_sq) if iofa > 0.15 else (2.0 + dist_sq))
            candidates.append((1, cost, face_idx, bid, "bbox_fallback", iou, iofa, contained))

    candidates.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    assigned, claimed_slots = {}, set()
    for _tier, _cost, f_idx, bid, method, iou, iofa, c_hit in candidates:
        if f_idx in assigned or bid in claimed_slots:
            continue
        assigned[f_idx] = {
            "box": box_by_id[bid], "slot_id": bid, "method": method,
            "iou": round(float(iou), 4), "iofa": round(float(iofa), 4), "centroid_hit": bool(c_hit),
        }
        claimed_slots.add(bid)
        if len(assigned) == len(face_bboxes) or len(claimed_slots) == len(box_by_id):
            break
    return assigned


def match_face_crop_to_slot(
    face_bbox,
    img_w: int,
    img_h: int,
    regional_boxes: list,
    segmented_slot_masks: dict = None,
) -> tuple:
    """Matches a single detected face/eye crop bbox to its spatially corresponding slot."""
    assigned = assign_face_crops_to_slots(
        [face_bbox], img_w=img_w, img_h=img_h,
        regional_boxes=regional_boxes, segmented_slot_masks=segmented_slot_masks,
    )
    entry = assigned.get(0)
    if not entry:
        return None, {"method": "unmatched", "iou": 0.0, "iofa": 0.0, "centroid_hit": False}
    return entry["box"], {
        "method": entry["method"], "iou": entry["iou"],
        "iofa": entry["iofa"], "centroid_hit": entry["centroid_hit"],
    }


def bind_face_crop_conditioning(
    face_bbox,
    img_w: int,
    img_h: int,
    regional_boxes: list,
    segmented_slot_masks: dict = None,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
    base_face_prompt: str = "",
    matched_box_override: dict = None,
) -> dict:
    """
    Binds a detected face crop strictly to its spatially matched slot's prompt and
    active LoRA stack via segmented-mask IoU/centroid matching, explicitly stripping
    all foreign slots' character/eye triggers from the crop's conditioning.
    """
    if isinstance(matched_box_override, dict):
        matched_box = matched_box_override
        match_info = {"method": "override", "iou": 1.0, "iofa": 1.0, "centroid_hit": True}
    else:
        matched_box, match_info = match_face_crop_to_slot(
            face_bbox, img_w=img_w, img_h=img_h,
            regional_boxes=regional_boxes, segmented_slot_masks=segmented_slot_masks,
        )
    if not isinstance(matched_box, dict):
        return {
            "matched_slot_id": None, "matched_box": None, "match_info": match_info,
            "isolated_prompt": str(base_face_prompt or "").strip(),
            "active_loras": [], "stripped_foreign_terms": [],
        }

    slot_id = int(matched_box.get("id", 0) or 0)
    active_loras = extract_slot_active_loras(
        matched_box, unified_slots=unified_slots, regional_lora_map=regional_lora_map
    )
    isolated_prompt, stripped_terms = strip_foreign_slot_triggers(
        base_face_prompt, matched_slot_id=slot_id, regional_boxes=regional_boxes,
        unified_slots=unified_slots, regional_lora_map=regional_lora_map,
    )
    return {
        "matched_slot_id": slot_id, "matched_box": matched_box, "match_info": match_info,
        "isolated_prompt": isolated_prompt, "active_loras": active_loras,
        "stripped_foreign_terms": stripped_terms,
    }


# ------------------------------------------------------------------------------
# 5C. MEDIUM-AWARE UPSCALER AUTO-SELECTION (SHARED WITH BIG RED BUTTON)
# ------------------------------------------------------------------------------
_UPSCALER_PRIORITY_ANIME = (
    ("2x-animesharpv4", "animesharpv4"),
    ("4x-animesharp", "animesharp"),
    ("2x_nomosuni", "nomosuni"),
    ("realesrgan_x2", "realesrgan"),
    ("4x-ultrasharp", "ultrasharp"),
)

_UPSCALER_PRIORITY_PHOTOREAL = (
    ("4xnomos8ksc", "nomos8k"),
    ("nmkd-siax", "siax_200k"),
    ("4x-ultrasharp", "ultrasharp"),
    ("2x_nomosuni", "nomosuni"),
    ("realesrgan_x2", "realesrgan"),
)

_UPSCALER_PRIORITY_DEFAULT = (
    ("2x_nomosuni", "nomosuni"),
    ("4x-ultrasharp", "ultrasharp"),
    ("realesrgan_x2", "realesrgan"),
)

_UPSCALER_DEFAULT_TOKENS = (
    "semireal", "semi-real", "semi_real",
    "3d", "cgi", "render", "unreal", "blender",
    "painterly", "graphic", "oil paint", "watercolor", "acrylic",
    "mixed", "unknown",
)

_UPSCALER_ANIME_TOKENS = (
    "anime", "2d", "cel", "illustrat", "manga", "cartoon", "lineart", "line_art",
    "chibi", "manhwa", "comic",
)

_UPSCALER_PHOTOREAL_TOKENS = (
    "photoreal", "raw_photo", "raw photo", "analog_film", "analog film",
    "analog", "photo", "realistic", "film", "dslr", "candid", "hyperreal",
)


def classify_upscaler_medium(medium: str = "") -> str:
    """
    Normalizes a generation's base medium string into one of:
    'anime', 'photoreal', or 'default' (3D / CGI / Painterly / Mixed / Unknown).
    Intentionally driven strictly by base medium — never by model family name.
    """
    low = str(medium or "").strip().lower()
    if not low:
        return "default"
    # Check 3D / semi-realistic / painterly before 'realistic' so
    # 'medium_semirealistic_3d' does not accidentally route to photoreal.
    if any(tok in low for tok in _UPSCALER_DEFAULT_TOKENS):
        return "default"
    if any(tok in low for tok in _UPSCALER_ANIME_TOKENS):
        return "anime"
    if any(tok in low for tok in _UPSCALER_PHOTOREAL_TOKENS):
        return "photoreal"
    return "default"


def resolve_best_upscaler(medium: str = "", available_upscalers=None) -> str:
    """
    Selects the best installed upscaler checkpoint from `available_upscalers`
    (or ComfyUI's `upscale_models` list) strictly by the generation's base medium.
    """
    if available_upscalers is None:
        try:
            upscalers = list(folder_paths.get_filename_list("upscale_models") or [])
        except Exception:
            upscalers = []
    else:
        upscalers = [str(u) for u in available_upscalers if str(u or "").strip()]

    if not upscalers:
        return "None"

    bucket = classify_upscaler_medium(medium)
    if bucket == "anime":
        priority_tiers = _UPSCALER_PRIORITY_ANIME
        prefer_non_anime = False
    elif bucket == "photoreal":
        priority_tiers = _UPSCALER_PRIORITY_PHOTOREAL
        prefer_non_anime = True
    else:
        priority_tiers = _UPSCALER_PRIORITY_DEFAULT
        prefer_non_anime = True

    lowered = [(u, os.path.basename(u).lower()) for u in upscalers]

    for tier in priority_tiers:
        for orig, fname_low in lowered:
            if any(tok in fname_low for tok in tier):
                return orig

    if prefer_non_anime:
        for orig, fname_low in lowered:
            if "anime" not in fname_low:
                return orig

    return upscalers[0]


def _resolve_bus_base_medium(lane: int, cfg: dict = None, explicit_medium: str = "") -> str:
    """
    Resolves the generation's active base medium from:
    1) explicit argument
    2) deck_config ('base_medium' / 'rolled_medium' / 'medium')
    3) backend bus prompting telemetry for `lane`
    """
    for val in (explicit_medium, (cfg or {}).get("base_medium"), (cfg or {}).get("rolled_medium"), (cfg or {}).get("medium")):
        clean = str(val or "").strip()
        if clean and clean.lower() not in ("none", "auto"):
            return clean
    try:
        lane_data = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        prompting = lane_data.get("prompting", {}) if isinstance(lane_data, dict) else {}
        if isinstance(prompting, dict):
            for key in ("rolled_medium", "base_medium", "medium"):
                clean = str(prompting.get(key) or "").strip()
                if clean and clean.lower() not in ("none", "auto"):
                    return clean
    except Exception:
        pass
    return ""


# ------------------------------------------------------------------------------
# 6. CORE EXECUTION NODE CLASS
# ------------------------------------------------------------------------------
class SSGSpitShine:
    @staticmethod
    def bind_face_crop_to_slot(
        face_bbox,
        img_w: int,
        img_h: int,
        regional_boxes: list,
        segmented_slot_masks: dict = None,
        unified_slots: dict = None,
        regional_lora_map: dict = None,
        base_face_prompt: str = "",
        matched_box_override: dict = None,
    ) -> dict:
        return bind_face_crop_conditioning(
            face_bbox=face_bbox, img_w=img_w, img_h=img_h,
            regional_boxes=regional_boxes, segmented_slot_masks=segmented_slot_masks,
            unified_slots=unified_slots, regional_lora_map=regional_lora_map,
            base_face_prompt=base_face_prompt, matched_box_override=matched_box_override,
        )
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "image": ("IMAGE",),
                "upscale_model_name": (folder_paths.get_filename_list("upscale_models"),),
                "target_scale": (["OFF", "2K", "4K", "8K"], {"default": "2K"}),
                "finishing_stage": (["RAW", "COLOR", "FINISH"], {"default": "FINISH"}),
                "blend": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "mask": ("MASK",),
                "lut_name": (get_lut_files(), {"default": "None"}),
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
    FUNCTION = "execute_finishing"
    CATEGORY = "SSG Network Logic/Modules"

    def execute_finishing(self, target_socket="None", image=None,
                          upscale_model_name=None, target_scale="2K",
                          finishing_stage="FINISH", blend=1.0,
                          deck_config="{}", mask=None, lut_name="None",
                          unique_id=None, auto_select_upscaler=None,
                          base_medium=None, **kwargs):

        if image is None:
            empty = torch.zeros((1, 512, 512, 3), dtype=torch.float32)
            return (empty,)

        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) else (deck_config or {})
        except Exception:
            cfg = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)

        is_bypassed = bool(cfg.get("bypass", False))
        active_bank = cfg.get("active_bank", None)
        if active_bank and isinstance(cfg.get("loaded_banks"), dict) and cfg["loaded_banks"].get(active_bank):
            bank_data = cfg["loaded_banks"][active_bank]
            if isinstance(bank_data, dict):
                cfg = {**cfg, **bank_data}
                cfg["bypass"] = is_bypassed

        auto_select_flag = (
            bool(auto_select_upscaler)
            if auto_select_upscaler is not None
            else bool(cfg.get("auto_select_upscaler", False))
        )
        effective_medium = _resolve_bus_base_medium(
            lane=lane,
            cfg=cfg,
            explicit_medium=str(base_medium or ""),
        )
        resolved_upscaler = upscale_model_name
        if auto_select_flag:
            auto_pick = resolve_best_upscaler(medium=effective_medium)
            if auto_pick and auto_pick != "None":
                resolved_upscaler = auto_pick
                print(
                    f"[SSG Spit Shine] Auto-selected upscaler '{resolved_upscaler}' "
                    f"(medium={effective_medium or 'unknown'}, bucket={classify_upscaler_medium(effective_medium)})"
                )

        preset_id = cfg.get("active_chip", "normal")
        preset_map = {
            "normal": "Normal / Neutral",
            "commercial_clean": "True Color Clean",
            "monochrome": "B&W Fine Art",
            "low_key": "Noir Low-Key",
            "high_key": "High Key Soft",
            "portra_nostalgia": "Portra 400 Soft",
            "golden_hour": "Golden Hour Boho",
            "cool_editorial": "Cool Editorial",
            "matte_film": "Matte Faded Film",
            "bleach_bypass": "Bleach Bypass",
            "teal_orange": "Cinematic Teal/Orange",
            "moody_pacific": "Moody Earth / Forest",
            "vintage_kodachrome": "Retro Kodachrome",
            "fuji_pastel": "Fuji Astia Pastel",
            "cross_process": "Cross-Processed",
            "sun_drenched": "Sun-Drenched Riviera",
            "cyber_neon": "Cyber Neon Night",
            "sepia": "Archival Sepia",
            "vibrant_pop": "Vibrant Pop",
            "anamorphic_cinema": "Anamorphic Scope"
        }
        preset_name = preset_map.get(preset_id, preset_id.replace("_", " ").title())

        if is_bypassed:
            bypass_payload = {
                "node_id": str(unique_id) if unique_id is not None else None,
                "lane": int(lane),
                "bypassed": True,
                "enabled": False,
                "preset_id": preset_id,
                "preset_name": preset_name,
                "finishing_stage": str(finishing_stage),
                "target_scale": str(target_scale),
                "upscaler_model": str(resolved_upscaler),
                "auto_select_upscaler": auto_select_flag,
                "upscaler_medium": str(effective_medium or ""),
                "lut_name": str(cfg.get("lut_name", lut_name)),
                "lut_intensity": float(cfg.get("lut_intensity", 0.0)),
                "grain_amount": float(cfg.get("grain_amount", 0.0)),
                "grain_size": str(cfg.get("grain_size", "35mm")),
                "halation_amount": float(cfg.get("halation_amount", 0.0))
            }
            update_bus_lane(lane, "detailers", {"spit_shine": bypass_payload})
            if PromptServer is not None and getattr(PromptServer, "instance", None) is not None:
                try:
                    PromptServer.instance.send_sync("ssg_spit_shine_status", bypass_payload)
                except Exception:
                    pass
            return (image,)

        if target_scale == "OFF" and finishing_stage == "RAW":
            idle_payload = {
                "node_id": str(unique_id) if unique_id is not None else None,
                "lane": int(lane),
                "bypassed": False,
                "enabled": False,
                "preset_id": preset_id,
                "preset_name": preset_name,
                "finishing_stage": "RAW",
                "target_scale": "OFF",
                "upscaler_model": str(resolved_upscaler),
                "auto_select_upscaler": auto_select_flag,
                "upscaler_medium": str(effective_medium or ""),
            }
            update_bus_lane(lane, "detailers", {"spit_shine": idle_payload})
            if PromptServer is not None and getattr(PromptServer, "instance", None) is not None:
                try:
                    PromptServer.instance.send_sync("ssg_spit_shine_status", idle_payload)
                except Exception:
                    pass
            return (image,)

        working_image, orig_shape = unpack_image_batch(image)

        # ── SSG SMART ASSISTANT STAGE 3 HOOK (PRE-SPIT SHINE FINAL QC) ──
        try:
            from . import smart_assistant as _sa_spit
            if lane != 99 and _sa_spit.is_assistant_armed(lane=lane):
                _stage3_res = _sa_spit.on_pre_spit_shine_inspect(
                    working_image, lane=lane, target_scale=str(target_scale)
                )
                if isinstance(_stage3_res, dict) and _stage3_res.get("abort"):
                    raise RuntimeError(
                        f"[SSG Smart Assistant] Stage 3 Pre-Spit Shine QC abort: {_stage3_res.get('reason', 'Final QC rejected')}"
                    )
        except RuntimeError:
            raise
        except Exception as _sa_sp_err:
            print(f"[SSG Smart Assistant Warning] Pre-Spit Shine hook bypassed: {_sa_sp_err}")

        processed = working_image.clone()
        original_pre_upscale = working_image.clone()

        # ======================================================================
        # STAGE 1: ADAPTIVE SUPER-RESOLUTION & CLAMPING
        # ======================================================================
        if target_scale != "OFF" and resolved_upscaler and resolved_upscaler not in ("None", ""):
            model_path = folder_paths.get_full_path("upscale_models", resolved_upscaler)
            if model_path and os.path.exists(model_path):
                if load_upscale_model_state_dict is None:
                    raise RuntimeError("[SSG Spit Shine] Neither comfy_extras nor spandrel could be loaded to handle the upscale model.")

            # --- Pre-Upscale VRAM Flush ---
            model_management.soft_empty_cache()
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

            sd = comfy.utils.load_torch_file(model_path, safe_load=True)
            upscale_model = load_upscale_model_state_dict(sd)

            device = model_management.get_torch_device()
            if hasattr(upscale_model, "to"):
                upscale_model = upscale_model.to(device)
            if hasattr(upscale_model, "eval"):
                upscale_model.eval()

            tile_size = int(cfg.get("tile_size", 512))
            tile_overlap = int(cfg.get("tile_overlap", 64))

            processed = upscale_tiled(upscale_model, processed, tile_size, tile_overlap)

            # --- Post-Upscale VRAM Cleanup ---
            del upscale_model
            del sd
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()


                cur_H, cur_W = processed.shape[1], processed.shape[2]
                max_edge = max(cur_H, cur_W)

                target_long = 0
                if target_scale == "2K":
                    target_long = 2560
                elif target_scale == "4K":
                    target_long = 3840
                elif target_scale in ("8K", "MAX"):
                    target_long = 7680

                if target_long > 0 and max_edge > target_long:
                    ratio = target_long / float(max_edge)
                    target_H = int(round(cur_H * ratio))
                    target_W = int(round(cur_W * ratio))

                    perm = processed.permute(0, 3, 1, 2)
                    perm = F.interpolate(perm, size=(target_H, target_W), mode="bicubic", align_corners=False)
                    processed = perm.permute(0, 2, 3, 1).clamp(0.0, 1.0)

        pre_grading_baseline = processed.clone()

        # ======================================================================
        # STAGE 2: PRIMARY COLOR TIMING, CHROMATIC ANCHORING & .CUBE LUT
        # ======================================================================
        lut_file = cfg.get("lut_name", lut_name)
        lut_intensity = float(cfg.get("lut_intensity", 0.0))

        if finishing_stage in ("COLOR", "FINISH"):
            processed = apply_darkroom_suite(
                processed,
                exposure=float(cfg.get("exposure", 0.0)),
                brightness=float(cfg.get("brightness", 0.0)),
                contrast=float(cfg.get("contrast", 1.0)),
                highlights=float(cfg.get("highlights", 0.0)),
                shadows=float(cfg.get("shadows", 0.0)),
                whites=float(cfg.get("whites", 0.0)),
                blacks=float(cfg.get("blacks", 0.0)),
                saturation=float(cfg.get("saturation", 1.0)),
                vibrance=float(cfg.get("vibrance", 0.0)),
                hue=float(cfg.get("hue", 0.0)),
                color_temperature=float(cfg.get("color_temperature", 0.0)),
                color_tint=float(cfg.get("color_tint", 0.0)),
                sharpness=float(cfg.get("sharpness", 0.0)),
                micro_clarity=float(cfg.get("micro_clarity", 0.0)),
                vignette=float(cfg.get("vignette", 0.0))
            )

            raw_anchor = cfg.get("color_anchor_strength", None)
            anchor_user_override = bool(cfg.get("color_anchor_override", False))
            if preset_id in ("monochrome", "sepia"):
                if raw_anchor is None or (not anchor_user_override and abs(float(raw_anchor) - 0.75) < 1e-6):
                    anchor_strength = 0.0
                else:
                    anchor_strength = float(raw_anchor)
            else:
                anchor_strength = float(raw_anchor) if raw_anchor is not None else 0.75
            if anchor_strength > 0.0:
                H_post, W_post = processed.shape[1], processed.shape[2]
                orig_perm = original_pre_upscale.to(processed.device).permute(0, 3, 1, 2)
                orig_resized = F.interpolate(orig_perm, size=(H_post, W_post), mode="bilinear", align_corners=False)
                orig_resized = orig_resized.permute(0, 2, 3, 1)

                orig_lab = rgb_to_lab(orig_resized.clamp(0.0, 1.0))
                proc_lab = rgb_to_lab(processed.clamp(0.0, 1.0))

                anchored_a = proc_lab[..., 1] * (1.0 - anchor_strength) + orig_lab[..., 1] * anchor_strength
                anchored_b = proc_lab[..., 2] * (1.0 - anchor_strength) + orig_lab[..., 2] * anchor_strength

                composed_lab = torch.stack([proc_lab[..., 0], anchored_a, anchored_b], dim=-1)
                processed = lab_to_rgb(composed_lab).clamp(0.0, 1.0)

            if lut_file and lut_file != "None" and lut_intensity > 0.0:
                lut_path = resolve_lut_path(lut_file)
                if lut_path and os.path.exists(lut_path):
                    processed = apply_lut(processed, lut_path, lut_intensity)

        # ======================================================================
        # STAGE 3: PROCEDURAL FINISHING (HALATION, GRAIN, & MATTE)
        # ======================================================================
        default_halation = 0.0 if preset_id == "monochrome" else 0.20
        raw_halation = float(cfg.get("halation_amount", default_halation))
        raw_grain = float(cfg.get("grain_amount", 0.15))
        grain_size_str = str(cfg.get("grain_size", "35mm"))

        if finishing_stage == "FINISH":
            device = processed.device
            H_out, W_out = processed.shape[1], processed.shape[2]

            if raw_halation > 0.0:
                curved_halation = (raw_halation ** 2.0) * 1.5
                threshold = float(cfg.get("halation_threshold", 0.85))

                lum = (processed[..., 0] * 0.299 + processed[..., 1] * 0.587 + processed[..., 2] * 0.114).unsqueeze(-1)
                highlight_mask = (lum - threshold).clamp(min=0.0) / (1.0 - threshold + 1e-6)

                tint = torch.tensor([1.0, 0.35, 0.08], device=device).view(1, 1, 1, 3)
                scatter_src = processed * highlight_mask * tint

                scatter_perm = scatter_src.permute(0, 3, 1, 2)
                for _ in range(3):
                    scatter_perm = F.avg_pool2d(scatter_perm, kernel_size=11, stride=1, padding=5)
                scatter_blurred = scatter_perm.permute(0, 2, 3, 1)

                processed = (processed + scatter_blurred * curved_halation).clamp(0.0, 1.0)

            if raw_grain > 0.0:
                curved_grain = (raw_grain ** 1.8) * 0.4
                grain_scale = 1 if grain_size_str == "35mm" else 2

                noise_H = max(1, H_out // grain_scale)
                noise_W = max(1, W_out // grain_scale)
                noise = torch.randn((processed.shape[0], noise_H, noise_W, 1), device=device)

                if grain_scale > 1:
                    noise = noise.permute(0, 3, 1, 2)
                    noise = F.interpolate(noise, size=(H_out, W_out), mode="bilinear", align_corners=False)
                    noise = noise.permute(0, 2, 3, 1)

                lum = (processed[..., 0] * 0.299 + processed[..., 1] * 0.587 + processed[..., 2] * 0.114).unsqueeze(-1)
                mid_mask = 1.0 - torch.abs(lum - 0.5) * 2.0
                mid_mask = mid_mask.clamp(0.0, 1.0) ** 1.5

                processed = (processed + noise * mid_mask * curved_grain).clamp(0.0, 1.0)

            matte_aspect = cfg.get("letterbox_aspect", "None")
            if matte_aspect != "None" and ":" in matte_aspect:
                try:
                    aspect_parts = matte_aspect.split(":")
                    target_ratio = float(aspect_parts[0]) / float(aspect_parts[1])
                    current_ratio = float(W_out) / float(H_out)

                    if target_ratio > current_ratio:
                        visible_H = int(round(W_out / target_ratio))
                        bar_height = max(0, (H_out - visible_H) // 2)
                        if bar_height > 0:
                            processed[:, :bar_height, :, :] = 0.0
                            processed[:, -bar_height:, :, :] = 0.0
                except Exception:
                    pass

        # ── Selective Inpaint Mask Composite Pass ──
        if mask is not None and isinstance(mask, torch.Tensor):
            mask_target = mask.to(processed.device)
            if mask_target.dim() == 2:
                mask_target = mask_target.unsqueeze(0)
            if mask_target.shape[-2:] != (processed.shape[1], processed.shape[2]):
                mask_perm = mask_target.unsqueeze(1)
                mask_perm = F.interpolate(mask_perm, size=(processed.shape[1], processed.shape[2]), mode="bilinear", align_corners=False)
                mask_target = mask_perm.squeeze(1)

            mask_weights = mask_target.unsqueeze(-1).clamp(0.0, 1.0)
            processed = pre_grading_baseline * (1.0 - mask_weights) + processed * mask_weights

        # ── Final Global Blend ──
        if blend < 1.0:
            orig_match = original_pre_upscale.to(processed.device)
            if orig_match.shape == processed.shape:
                processed = (orig_match * (1.0 - blend) + processed * blend).clamp(0.0, 1.0)
            else:
                orig_perm = orig_match.permute(0, 3, 1, 2)
                orig_resized = F.interpolate(orig_perm, size=(processed.shape[1], processed.shape[2]),
                                             mode="bilinear", align_corners=False).permute(0, 2, 3, 1)
                processed = (orig_resized * (1.0 - blend) + processed * blend).clamp(0.0, 1.0)

        processed = repack_image_batch(processed, orig_shape)

        preset_id = cfg.get("active_chip", "normal")
        preset_map = {
            "normal": "Normal / Neutral",
            "commercial_clean": "True Color Clean",
            "monochrome": "B&W Fine Art",
            "low_key": "Noir Low-Key",
            "high_key": "High Key Soft",
            "portra_nostalgia": "Portra 400 Soft",
            "golden_hour": "Golden Hour Boho",
            "cool_editorial": "Cool Editorial",
            "matte_film": "Matte Faded Film",
            "bleach_bypass": "Bleach Bypass",
            "teal_orange": "Cinematic Teal/Orange",
            "moody_pacific": "Moody Earth / Forest",
            "vintage_kodachrome": "Retro Kodachrome",
            "fuji_pastel": "Fuji Astia Pastel",
            "cross_process": "Cross-Processed",
            "sun_drenched": "Sun-Drenched Riviera",
            "cyber_neon": "Cyber Neon Night",
            "sepia": "Archival Sepia",
            "vibrant_pop": "Vibrant Pop",
            "anamorphic_cinema": "Anamorphic Scope"
        }
        preset_name = preset_map.get(preset_id, preset_id.replace("_", " ").title())

        # ── Publish Live Telemetry to Backend Bus ──
        active_payload = {
            "node_id": str(unique_id) if unique_id is not None else None,
            "lane": int(lane),
            "bypassed": False,
            "enabled": True,
            "preset_id": preset_id,
            "preset_name": preset_name,
            "finishing_stage": str(finishing_stage),
            "target_scale": str(target_scale),
            "upscaler_model": str(resolved_upscaler),
            "auto_select_upscaler": auto_select_flag,
            "upscaler_medium": str(effective_medium or ""),
            "lut_name": str(lut_file),
            "lut_intensity": float(lut_intensity),
            "grain_amount": float(raw_grain),
            "grain_size": str(grain_size_str),
            "halation_amount": float(raw_halation)
        }
        update_bus_lane(lane, "detailers", {"spit_shine": active_payload})
        if PromptServer is not None and getattr(PromptServer, "instance", None) is not None:
            try:
                PromptServer.instance.send_sync("ssg_spit_shine_status", active_payload)
            except Exception:
                pass

        # Silently save user-tuned Spit Shine defaults into module_defaults.json
        if lane != 99:
            save_module_defaults("spit_shine", {
                "upscale_model_name": str(upscale_model_name) if upscale_model_name else "",
                "auto_select_upscaler": auto_select_flag,
                "lut_name": str(lut_file) if lut_file else "None",
                "target_scale": str(target_scale),
                "finishing_stage": str(finishing_stage),
                "tile_size": int(cfg.get("tile_size", 512)),
                "tile_overlap": int(cfg.get("tile_overlap", 64)),
            })

        return (processed.cpu(),)

NODE_CLASS_MAPPINGS = {
    "SSGSpitShine": SSGSpitShine
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGSpitShine": "SSG Spit Shine"
}
