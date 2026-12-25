# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/matrix_data/__init__.py
# Status: Modular Model Matrix Data Subpackage Initializer.
# ==========================================================================

from .controlnet_catalog import (
    _CN_DL_SD15,
    _CN_DL_SD21,
    _CN_DL_SDXL_DISCRETE,
    _CN_DL_SDXL_UNION,
    _CN_DL_FLUX1,
    _CN_DL_SD35_LARGE,
    _CN_DL_QWEN_IMAGE_21,
    _CN_DL_Z_IMAGE,
    _CN_DL_Z_IMAGE_TURBO,
    _CN_DL_HUNYUAN_DIT,
    _CN_DL_ANIMA_LLLITE,
)
from .image_unet import build_unet_families
from .image_flux_sd3 import build_flux_sd3_families
from .image_dit import build_dit_families
from .video_dit import build_video_families

__all__ = [
    "_CN_DL_SD15",
    "_CN_DL_SD21",
    "_CN_DL_SDXL_DISCRETE",
    "_CN_DL_SDXL_UNION",
    "_CN_DL_FLUX1",
    "_CN_DL_SD35_LARGE",
    "_CN_DL_QWEN_IMAGE_21",
    "_CN_DL_Z_IMAGE",
    "_CN_DL_Z_IMAGE_TURBO",
    "_CN_DL_HUNYUAN_DIT",
    "_CN_DL_ANIMA_LLLITE",
    "build_unet_families",
    "build_flux_sd3_families",
    "build_dit_families",
    "build_video_families",
]
