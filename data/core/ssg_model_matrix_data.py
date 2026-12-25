# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_model_matrix_data.py
# Status: Backward-Compatible Aggregator Facade for Modular Model Matrix Data.
# ==========================================================================

from typing import Dict, Any

try:
    from .matrix_data import (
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
        build_unet_families,
        build_flux_sd3_families,
        build_dit_families,
        build_video_families,
    )
except ImportError:
    from matrix_data import (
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
        build_unet_families,
        build_flux_sd3_families,
        build_dit_families,
        build_video_families,
    )


# ==============================================================================
# MASTER MODEL MATRIX STATIC TABLE BUILDER (ZERO-BLENDING ATOMIC SSOT)
# ==============================================================================
def build_ssg_model_matrix(ModelFamilySpec, IPAdapterSpec, ControlNetSpec) -> Dict[str, Any]:
    matrix: Dict[str, Any] = {}
    matrix.update(build_unet_families(ModelFamilySpec, IPAdapterSpec, ControlNetSpec))
    matrix.update(build_flux_sd3_families(ModelFamilySpec, IPAdapterSpec, ControlNetSpec))
    matrix.update(build_dit_families(ModelFamilySpec, IPAdapterSpec, ControlNetSpec))
    matrix.update(build_video_families(ModelFamilySpec, IPAdapterSpec, ControlNetSpec))
    return matrix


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
    "build_ssg_model_matrix",
]
