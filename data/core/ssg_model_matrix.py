# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_model_matrix.py
# Status: Single Source of Truth for Model Architectures, Ingestion Rules, Conditioning Modes, Prompt Dialects, IP-Adapter, ControlNet, & LoRA Keys.
# ==========================================================================

import math
import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict, field


@dataclass(frozen=True)
class IPAdapterSpec:
    supported: bool
    adapter_family: Optional[str] = None
    adapter_repo_url: Optional[str] = None
    adapter_filenames: Tuple[str, ...] = field(default_factory=tuple)
    clip_vision_model: Optional[str] = None
    clip_vision_repo_url: Optional[str] = None
    clip_vision_filenames: Tuple[str, ...] = field(default_factory=tuple)
    crop_resolution: int = 224


@dataclass(frozen=True)
class ControlNetSpec:
    union_compatible: bool
    union_repo_url: Optional[str] = None
    fallback_pattern: Optional[str] = None
    discrete_repos: Dict[str, str] = field(default_factory=dict)
    supported: bool = True
    recommended_mode: str = "discrete"  # "union", "discrete", or "unsupported"
    union_filenames: Tuple[str, ...] = field(default_factory=tuple)
    discrete_filenames: Dict[str, Tuple[str, ...]] = field(default_factory=dict)
    guidance_hint: str = ""
    recommended_downloads: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)



@dataclass(frozen=True)
class ModelFamilySpec:
    display_name: str
    format_distribution: str
    encoder_topology: str
    conditioning_mode: str
    prompt_dialect: str
    prompt_weighting_supported: bool
    primary_clip: str
    auxiliary_clip: Optional[str]
    spatial_vae: str
    target_lora_key: str
    native_resolutions: Tuple[str, ...]
    latent_scale: str
    latent_channels: int
    baseline_sampler: str
    baseline_scheduler: str
    baseline_cfg: float
    target_cfg: Tuple[float, float]
    baseline_steps: int
    standard_steps: Tuple[int, int]
    denoise_unmasked: float
    denoise_masked: float
    ipadapter_spec: IPAdapterSpec
    controlnet_spec: ControlNetSpec
    face_denoise: float = 0.28
    face_denoise_wide: Optional[float] = None
    face_feather: int = 24
    face_cfg: Optional[float] = None
    default_negative: str = ""
    spatial_compression: int = 8
    flowmatch_shift: Optional[float] = None
    embedded_guidance: Optional[float] = None
    sampling_patcher: Optional[str] = None  # "auraflow", "sd3", "flux", or None
    latent_ndim: int = 4  # 4=[B,C,H,W], 5=[B,C,1,H,W] for Cosmos-based 5D image latents
    copycat_group: int = 4  # 1=UNet IP-Adapter, 2=Native Edit DiT Ref, 3=Experimental/Style-Ref DiT, 4=Auto-Bypass
    copycat_mode: str = "bypass"  # "ipadapter", "native_dit_ref", "experimental_dit_ref", or "bypass"
    copycat_notes: str = ""
    guidance_notes: str = ""
    is_video: bool = False
    native_comfy_supported: bool = True
    ssg_workflow_supported: bool = True
    ssg_unsupported_badge: str = ""
    ssg_unsupported_reason: str = ""
    native_fps: int = 24
    frame_modulo_step: int = 1
    frame_modulo_offset: int = 0
    spatial_grid_modulo: int = 16
    has_audio_vae: bool = False
    recommended_max_frames_16gb: int = 97
    sniff_keywords: Tuple[str, ...] = field(default_factory=tuple)
    sage_attention_default: Optional[bool] = None
    torch_compile_default: bool = False
    ffn_chunking_default: Optional[bool] = None
    ffn_chunks_default: int = 8
    regional_overrides: Dict[str, Any] = field(default_factory=dict)



try:
    from .ssg_model_matrix_data import (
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
        build_ssg_model_matrix,
    )
except ImportError:
    from ssg_model_matrix_data import (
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
        build_ssg_model_matrix,
    )


# ==============================================================================
# MASTER MODEL MATRIX RUNTIME DICTIONARY (ZERO-BLENDING ATOMIC SSOT)
# ==============================================================================
SSG_MODEL_MATRIX: Dict[str, ModelFamilySpec] = build_ssg_model_matrix(
    ModelFamilySpec, IPAdapterSpec, ControlNetSpec
)


# ==============================================================================
# RUNTIME QUERY & ARBITRATION UTILITIES
# ==============================================================================
def get_model_family_spec(family_key: str) -> ModelFamilySpec:
    clean_key = (family_key or "").strip().lower()
    return SSG_MODEL_MATRIX.get(clean_key, SSG_MODEL_MATRIX["sdxl_base"])


_SAGE_DEFAULT_PREFIXES: Tuple[str, ...] = ("flux", "krea", "qwen", "ltx", "minimax")
_FFN_CHUNKING_DEFAULT_PREFIXES: Tuple[str, ...] = ("ltx", "minimax")


def _resolve_sage_attention_default(family_key: str, spec: ModelFamilySpec) -> bool:
    explicit = getattr(spec, "sage_attention_default", None)
    if explicit is not None:
        return bool(explicit)
    fk = str(family_key or "").strip().lower()
    return any(fk.startswith(p) for p in _SAGE_DEFAULT_PREFIXES)


def _resolve_torch_compile_default(spec: ModelFamilySpec) -> bool:
    return bool(getattr(spec, "torch_compile_default", False))


def _resolve_ffn_chunking_default(family_key: str, spec: ModelFamilySpec) -> bool:
    explicit = getattr(spec, "ffn_chunking_default", None)
    if explicit is not None:
        return bool(explicit)
    fk = str(family_key or "").strip().lower()
    return any(fk.startswith(p) for p in _FFN_CHUNKING_DEFAULT_PREFIXES)


def _resolve_ffn_chunks_default(spec: ModelFamilySpec) -> int:
    try:
        raw = int(getattr(spec, "ffn_chunks_default", 8) or 8)
    except (TypeError, ValueError):
        raw = 8
    return max(2, min(32, raw))


def get_performance_defaults(family_key: str) -> Dict[str, Any]:
    clean_key = (family_key or "").strip().lower()
    spec = get_model_family_spec(clean_key)
    resolved_key = clean_key if clean_key in SSG_MODEL_MATRIX else "sdxl_base"
    return {
        "sage_attention_default": _resolve_sage_attention_default(resolved_key, spec),
        "torch_compile_default": _resolve_torch_compile_default(spec),
        "ffn_chunking_default": _resolve_ffn_chunking_default(resolved_key, spec),
        "ffn_chunks_default": _resolve_ffn_chunks_default(spec),
    }


def _resolve_face_cfg(spec: ModelFamilySpec) -> float:
    if spec.face_cfg is not None:
        return float(spec.face_cfg)
    if str(spec.conditioning_mode or "").strip().lower() == "single":
        return 1.0
    return round(min(float(spec.baseline_cfg), 3.8), 2)


def get_all_specs_dict() -> Dict[str, Dict[str, Any]]:
    result = {}
    for key, spec in SSG_MODEL_MATRIX.items():
        spec_dict = asdict(spec)
        spec_dict["has_union_controlnet"] = spec.controlnet_spec.union_compatible
        spec_dict["union_controlnet_repo"] = spec.controlnet_spec.union_repo_url
        spec_dict["ipadapter_family"] = spec.ipadapter_spec.adapter_family
        spec_dict["ipadapter_supported"] = spec.ipadapter_spec.supported
        spec_dict["ipadapter_clip_vision"] = spec.ipadapter_spec.clip_vision_model
        spec_dict["controlnet_supported"] = spec.controlnet_spec.supported
        spec_dict["controlnet_recommended_mode"] = spec.controlnet_spec.recommended_mode
        spec_dict["controlnet_guidance_hint"] = spec.controlnet_spec.guidance_hint
        spec_dict["face_denoise"] = float(spec.face_denoise)
        spec_dict["face_denoise_wide"] = None if spec.face_denoise_wide is None else float(spec.face_denoise_wide)
        spec_dict["face_feather"] = int(spec.face_feather)
        spec_dict["face_cfg"] = _resolve_face_cfg(spec)
        spec_dict["default_negative"] = str(getattr(spec, "default_negative", "") or "")
        spec_dict["flowmatch_shift"] = spec.flowmatch_shift
        spec_dict["embedded_guidance"] = spec.embedded_guidance
        spec_dict["sampling_patcher"] = spec.sampling_patcher
        spec_dict["latent_ndim"] = spec.latent_ndim
        spec_dict["copycat_group"] = spec.copycat_group
        spec_dict["copycat_mode"] = spec.copycat_mode
        spec_dict["copycat_notes"] = spec.copycat_notes
        spec_dict["sniff_keywords"] = list(spec.sniff_keywords)
        spec_dict["native_comfy_supported"] = bool(getattr(spec, "native_comfy_supported", True))
        spec_dict["ssg_workflow_supported"] = bool(getattr(spec, "ssg_workflow_supported", True))
        spec_dict["ssg_unsupported_badge"] = str(getattr(spec, "ssg_unsupported_badge", "") or "")
        spec_dict["ssg_unsupported_reason"] = str(getattr(spec, "ssg_unsupported_reason", "") or "")
        spec_dict["sage_attention_default"] = _resolve_sage_attention_default(key, spec)
        spec_dict["torch_compile_default"] = _resolve_torch_compile_default(spec)
        spec_dict["ffn_chunking_default"] = _resolve_ffn_chunking_default(key, spec)
        spec_dict["ffn_chunks_default"] = _resolve_ffn_chunks_default(spec)
        reg_ov = dict(getattr(spec, "regional_overrides", None) or {})
        spec_dict["regional_overrides"] = reg_ov
        reg_resolved = get_sampling_defaults(key, is_regional=True)
        spec_dict["regional_defaults"] = {
            "steps": reg_resolved["steps"],
            "cfg": reg_resolved["cfg"],
            "sampler": reg_resolved["sampler"],
            "scheduler": reg_resolved["scheduler"],
            "flowmatch_shift": reg_resolved.get("flowmatch_shift"),
            "embedded_guidance": reg_resolved.get("embedded_guidance"),
            "denoise_unmasked": reg_resolved.get("denoise_unmasked"),
            "denoise_masked": reg_resolved.get("denoise_masked"),
            "regional_denoise": reg_resolved.get("regional_denoise"),
            "max_pixel_budget": reg_resolved.get("max_pixel_budget"),
            "has_overrides": bool(reg_ov),
        }
        spec_dict["family_key"] = key
        ratio_buckets = get_ratio_cast_buckets(key, spec)
        spec_dict["ratio_cast_buckets"] = ratio_buckets
        spec_dict["max_cast"] = max((b["max_cast"] for b in ratio_buckets.values()), default=1)
        result[key] = spec_dict
    return result


def is_dual_conditioning(family_key: str) -> bool:
    spec = get_model_family_spec(family_key)
    return spec.conditioning_mode == "dual"


def is_aux_clip_required(family_key: str) -> bool:
    spec = get_model_family_spec(family_key)
    return spec.encoder_topology in ("dual", "triple")


def allows_prompt_weighting(family_key: str) -> bool:
    spec = get_model_family_spec(family_key)
    return spec.prompt_weighting_supported


def get_target_lora_family(family_key: str) -> str:
    spec = get_model_family_spec(family_key)
    return spec.target_lora_key


def get_ipadapter_spec(family_key: str) -> IPAdapterSpec:
    spec = get_model_family_spec(family_key)
    return spec.ipadapter_spec


def get_controlnet_spec(family_key: str) -> ControlNetSpec:
    spec = get_model_family_spec(family_key)
    return spec.controlnet_spec


def get_copycat_routing(family_key: str) -> Dict[str, Any]:
    spec = get_model_family_spec(family_key)
    return {
        "copycat_group": spec.copycat_group,
        "copycat_mode": spec.copycat_mode,
        "copycat_notes": spec.copycat_notes,
        "ipadapter_spec": asdict(spec.ipadapter_spec),
    }


def get_sampling_defaults(family_key: str, is_regional: bool = False) -> Dict[str, Any]:
    spec = get_model_family_spec(family_key)
    reg_ov = dict(getattr(spec, "regional_overrides", None) or {})
    defaults: Dict[str, Any] = {
        "encoder_topology": spec.encoder_topology,
        "conditioning_mode": spec.conditioning_mode,
        "prompt_dialect": spec.prompt_dialect,
        "sampler": spec.baseline_sampler,
        "scheduler": spec.baseline_scheduler,
        "cfg": spec.baseline_cfg,
        "cfg_min": spec.target_cfg[0],
        "cfg_max": spec.target_cfg[1],
        "steps": spec.baseline_steps,
        "steps_min": spec.standard_steps[0],
        "steps_max": spec.standard_steps[1],
        "denoise_unmasked": spec.denoise_unmasked,
        "denoise_masked": spec.denoise_masked,
        "face_denoise": float(spec.face_denoise),
        "face_denoise_wide": None if spec.face_denoise_wide is None else float(spec.face_denoise_wide),
        "face_feather": int(spec.face_feather),
        "face_cfg": _resolve_face_cfg(spec),
        "default_negative": str(getattr(spec, "default_negative", "") or ""),
        "flowmatch_shift": spec.flowmatch_shift,
        "embedded_guidance": spec.embedded_guidance,
        "sampling_patcher": spec.sampling_patcher,
        "latent_ndim": spec.latent_ndim,
        "resolutions": list(spec.native_resolutions),
        "has_union_controlnet": spec.controlnet_spec.union_compatible,
        "union_controlnet_repo": spec.controlnet_spec.union_repo_url,
        "ipadapter_family": spec.ipadapter_spec.adapter_family,
        "ipadapter_supported": spec.ipadapter_spec.supported,
        "ipadapter_clip_vision": spec.ipadapter_spec.clip_vision_model,
        "controlnet_supported": spec.controlnet_spec.supported,
        "controlnet_recommended_mode": spec.controlnet_spec.recommended_mode,
        "copycat_group": spec.copycat_group,
        "copycat_mode": spec.copycat_mode,
        "native_comfy_supported": bool(getattr(spec, "native_comfy_supported", True)),
        "ssg_workflow_supported": bool(getattr(spec, "ssg_workflow_supported", True)),
        "ssg_unsupported_badge": str(getattr(spec, "ssg_unsupported_badge", "") or ""),
        "ssg_unsupported_reason": str(getattr(spec, "ssg_unsupported_reason", "") or ""),
        "sage_attention_default": _resolve_sage_attention_default(family_key, spec),
        "torch_compile_default": _resolve_torch_compile_default(spec),
        "ffn_chunking_default": _resolve_ffn_chunking_default(family_key, spec),
        "ffn_chunks_default": _resolve_ffn_chunks_default(spec),
        "is_regional": bool(is_regional),
        "regional_overrides": reg_ov,
    }
    if is_regional and reg_ov:
        if reg_ov.get("steps") is not None:
            r_steps = int(reg_ov["steps"])
            defaults["steps"] = r_steps
            defaults["steps_min"] = min(int(defaults["steps_min"]), r_steps)
            defaults["steps_max"] = max(int(defaults["steps_max"]), r_steps)
        if reg_ov.get("steps_min") is not None:
            defaults["steps_min"] = int(reg_ov["steps_min"])
        if reg_ov.get("steps_max") is not None:
            defaults["steps_max"] = int(reg_ov["steps_max"])
        if reg_ov.get("cfg") is not None:
            r_cfg = float(reg_ov["cfg"])
            defaults["cfg"] = r_cfg
            defaults["cfg_min"] = min(float(defaults["cfg_min"]), r_cfg)
            defaults["cfg_max"] = max(float(defaults["cfg_max"]), r_cfg)
        if reg_ov.get("cfg_min") is not None:
            defaults["cfg_min"] = float(reg_ov["cfg_min"])
        if reg_ov.get("cfg_max") is not None:
            defaults["cfg_max"] = float(reg_ov["cfg_max"])
        if reg_ov.get("sampler"):
            defaults["sampler"] = str(reg_ov["sampler"])
        elif reg_ov.get("sampler_name"):
            defaults["sampler"] = str(reg_ov["sampler_name"])
        if reg_ov.get("scheduler"):
            defaults["scheduler"] = str(reg_ov["scheduler"])
        if "flowmatch_shift" in reg_ov:
            defaults["flowmatch_shift"] = None if reg_ov["flowmatch_shift"] is None else float(reg_ov["flowmatch_shift"])
        elif "shift" in reg_ov:
            defaults["flowmatch_shift"] = None if reg_ov["shift"] is None else float(reg_ov["shift"])
        if "embedded_guidance" in reg_ov:
            defaults["embedded_guidance"] = None if reg_ov["embedded_guidance"] is None else float(reg_ov["embedded_guidance"])
        for num_key in ("denoise", "denoise_unmasked", "denoise_masked", "regional_denoise", "face_denoise", "face_denoise_wide"):
            if reg_ov.get(num_key) is not None:
                defaults[num_key] = float(reg_ov[num_key])
        for int_key in ("width", "height", "max_pixel_budget"):
            if reg_ov.get(int_key) is not None:
                defaults[int_key] = int(reg_ov[int_key])
        if reg_ov.get("notes"):
            defaults["regional_notes"] = str(reg_ov["notes"])
    return defaults


def snap_video_frame_count(raw_frames: int, step: int = 4, offset: int = 1) -> int:
    raw_i = max(1, int(raw_frames))
    step_i = max(1, int(step))
    off_i = max(0, int(offset))
    if step_i <= 1:
        return raw_i
    return max(off_i + step_i, ((raw_i - off_i) // step_i) * step_i + off_i)


def get_video_grid_spec(family_key: str) -> Dict[str, Any]:
    clean_key = (family_key or "").strip().lower()
    spec = get_model_family_spec(clean_key)
    resolved_key = clean_key if clean_key in SSG_MODEL_MATRIX else "sdxl_base"
    return {
        "family_key": resolved_key,
        "display_name": spec.display_name,
        "is_video": spec.is_video,
        "native_fps": spec.native_fps,
        "frame_modulo_step": spec.frame_modulo_step,
        "frame_modulo_offset": spec.frame_modulo_offset,
        "spatial_grid_modulo": spec.spatial_grid_modulo,
        "has_audio_vae": spec.has_audio_vae,
        "recommended_max_frames_16gb": spec.recommended_max_frames_16gb,
        "native_resolutions": list(spec.native_resolutions),
        "controlnet_spec": asdict(spec.controlnet_spec),
    }


# ==============================================================================
# REGIONAL STRATEGY & BUCKET ROUTING MATRIX
# ==============================================================================
REGIONAL_STRATEGY_UNET_NATIVE = "unet_native_regional"
REGIONAL_STRATEGY_DIT_CHEST_PIN = "dit_chest_pin"
REGIONAL_STRATEGY_SOLO_DUO_ONLY = "solo_duo_only"
REGIONAL_STRATEGY_DIT_NICHE_SOFT = "dit_niche_soft"

REGIONAL_BUCKET_LABELS: Dict[int, str] = {
    1: "Bucket 1 (SD 1.5/2.x UNet)",
    2: "Bucket 2 (SDXL/Kolors UNet)",
    3: "Bucket 3 (Pony/Illustrious UNet)",
    4: "Bucket 4 (DiT Chest-Pin)",
    5: "Bucket 5 (Distilled/Turbo)",
    6: "Bucket 6 (Niche/Legacy)",
    7: "Bucket 7 (Niche/Oddball DiT Soft)",
}

_UNET_NATIVE_KEYS = frozenset({
    "sd15", "sd2", "sdxl_base", "pony_v6",
    "illustrious", "illustrious_finetune", "illustrious_pie", "kolors",
})

_DIT_CHEST_PIN_EXACT_KEYS = frozenset({
    "ideogram4", "ideogram46", "lumina2", "sana", "chroma",
})

_DIT_CHEST_PIN_PREFIXES = (
    "krea2_", "flux_", "flux2_", "flux3_", "qwen_image_",
    "z_image_", "sd35_", "chroma",
)

_DIT_NICHE_SOFT_EXACT_KEYS = frozenset({
    "anima",
    "ernie", "ernie_image",
    "moss", "moss_image", "moss_image_base",
    "pixart", "pixart_sigma",
    "netayume",
})

_DIT_NICHE_SOFT_PREFIXES = (
    "anima",
    "ernie_image", "ernie",
    "moss_image", "moss",
    "pixart_sigma", "pixart",
    "netayume", "neta_yume", "neta-yume",
)

_DIT_NICHE_SOFT_TOKEN_RE = re.compile(
    r"(?:^|[^a-z0-9])("
    r"ernie(?:[_-]?image)?|"
    r"moss(?:[_-]?image)?|"
    r"pixart(?:[_-]?sigma)?|"
    r"neta[_-]?yume|"
    r"anima(?![a-z])"
    r")",
    re.IGNORECASE,
)

_DISTILLED_TOKENS = ("turbo", "lightning", "schnell", "fast")


def is_distilled_family(family_key: str, spec: Optional[ModelFamilySpec] = None) -> bool:
    """Returns True for step-distilled / Turbo / Lightning / Schnell / Fast models (or baseline_steps <= 12)."""
    fk = str(family_key or "").strip().lower()
    if any(tok in fk for tok in _DISTILLED_TOKENS):
        return True
    resolved_spec = spec if spec is not None else (SSG_MODEL_MATRIX.get(fk) if fk else None)
    if resolved_spec is not None:
        if int(getattr(resolved_spec, "baseline_steps", 25) or 25) <= 12:
            return True
    return False


def is_niche_dit_family(family_key: str) -> bool:
    """
    Returns True for oddball / niche DiT families requiring global-first cohesion and
    gentler regional handling (Bucket 7 / 'dit_niche_soft'):
      - Anima (`anima`, excluding `animatediff` / `animagine`)
      - ERNIE Image (`ernie_image`, `ernie`)
      - MOSS / Moody-Moss Image (`moss_image`, `moss`)
      - PixArt-Sigma (`pixart_sigma`, `pixart`)
      - NetaYume (`netayume`)
    Matches case-insensitively against both family keys and checkpoint filenames.
    """
    fk = str(family_key or "").strip().lower()
    if not fk:
        return False
    if "animatediff" in fk or "animagine" in fk:
        return False
    if fk in _DIT_NICHE_SOFT_EXACT_KEYS:
        return True
    for p in _DIT_NICHE_SOFT_PREFIXES:
        if fk.startswith(p):
            if p == "anima" and len(fk) > 5 and fk[5].isalpha():
                continue
            return True
    return bool(_DIT_NICHE_SOFT_TOKEN_RE.search(fk))


def get_regional_bucket_label(bucket: int) -> str:
    """Returns the canonical human-readable label for a regional routing bucket (1-7)."""
    try:
        b = int(bucket)
    except (TypeError, ValueError):
        b = 6
    return REGIONAL_BUCKET_LABELS.get(b, REGIONAL_BUCKET_LABELS[6])


def get_regional_bucket_info(family_key: str, spec: Optional[ModelFamilySpec] = None) -> Dict[str, Any]:
    """
    Deterministic Bucket 1-7 regional routing classifier for Hold My Beer:
      - Buckets 1-3 ('unet_native_regional'): non-distilled UNets (SD1.5/2, SDXL, Pony, Illustrious, Kolors).
      - Bucket 4 ('dit_chest_pin'): mainline non-distilled DiTs (Krea 2, FLUX.1/2/3, Qwen, Z-Image, Ideogram 4 / 4.6, SD3.5, Chroma, Lumina 2, Sana).
      - Bucket 5 ('solo_duo_only'): Distilled/Turbo/Lightning/Schnell/Fast models (checked before Bucket 7 so turbo niche DiTs retain distilled step caps).
      - Bucket 6 ('solo_duo_only'): Video models and unknown/legacy fallbacks.
      - Bucket 7 ('dit_niche_soft'): Oddball/niche non-distilled DiTs (Anima, ERNIE Image, MOSS Image, PixArt-Sigma, NetaYume) routed with global-first cohesion and gentle regional handling.
    """
    fk = str(family_key or "").strip().lower()
    resolved_spec = spec if spec is not None else (SSG_MODEL_MATRIX.get(fk) if fk else None)
    unet_prefix = ("sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors")

    if fk.startswith("krea2"):
        return {
            "bucket": 4, "bucket_label": "Bucket 4 (DiT Chest-Pin)",
            "strategy": REGIONAL_STRATEGY_DIT_CHEST_PIN,
            "is_unet": False, "is_dit": True,
            "is_distilled": is_distilled_family(fk, resolved_spec),
            "supports_native_regional": True,
        }

    if is_distilled_family(fk, resolved_spec):
        is_u = fk in ("sdxl_turbo", "sdxl_lightning") or any(fk.startswith(p) for p in unet_prefix)
        return {
            "bucket": 5, "bucket_label": "Bucket 5 (Distilled/Turbo)",
            "strategy": REGIONAL_STRATEGY_SOLO_DUO_ONLY,
            "is_unet": is_u, "is_dit": not is_u,
            "is_distilled": True, "supports_native_regional": False,
        }

    if resolved_spec is not None and bool(getattr(resolved_spec, "is_video", False)):
        is_u = fk.startswith("animatediff_sd")
        return {
            "bucket": 6, "bucket_label": "Bucket 6 (Video/Legacy)",
            "strategy": REGIONAL_STRATEGY_SOLO_DUO_ONLY,
            "is_unet": is_u, "is_dit": not is_u,
            "is_distilled": False, "supports_native_regional": False,
        }

    if fk in _UNET_NATIVE_KEYS or any(fk.startswith(p) for p in unet_prefix):
        if fk.startswith(("sd15", "sd2")):
            b_num, b_label = 1, "Bucket 1 (SD 1.5/2.x UNet)"
        elif fk.startswith(("pony", "illustrious", "noob")):
            b_num, b_label = 3, "Bucket 3 (Pony/Illustrious UNet)"
        else:
            b_num, b_label = 2, "Bucket 2 (SDXL/Kolors UNet)"
        return {
            "bucket": b_num, "bucket_label": b_label,
            "strategy": REGIONAL_STRATEGY_UNET_NATIVE,
            "is_unet": True, "is_dit": False,
            "is_distilled": False, "supports_native_regional": True,
        }

    if is_niche_dit_family(fk):
        return {
            "bucket": 7, "bucket_label": REGIONAL_BUCKET_LABELS[7],
            "strategy": REGIONAL_STRATEGY_DIT_NICHE_SOFT,
            "is_unet": False, "is_dit": True,
            "is_distilled": False, "supports_native_regional": False,
        }

    if fk in _DIT_CHEST_PIN_EXACT_KEYS or any(fk.startswith(p) for p in _DIT_CHEST_PIN_PREFIXES):
        return {
            "bucket": 4, "bucket_label": "Bucket 4 (DiT Chest-Pin)",
            "strategy": REGIONAL_STRATEGY_DIT_CHEST_PIN,
            "is_unet": False, "is_dit": True,
            "is_distilled": False, "supports_native_regional": fk.startswith("krea2"),
        }

    if not fk and resolved_spec is not None:
        if int(getattr(resolved_spec, "latent_channels", 4) or 4) == 4 and getattr(resolved_spec, "flowmatch_shift", None) is None:
            return {
                "bucket": 2, "bucket_label": "Bucket 2 (UNet Fallback)",
                "strategy": REGIONAL_STRATEGY_UNET_NATIVE,
                "is_unet": True, "is_dit": False,
                "is_distilled": False, "supports_native_regional": True,
            }

    return {
        "bucket": 6, "bucket_label": "Bucket 6 (Niche/Legacy)",
        "strategy": REGIONAL_STRATEGY_SOLO_DUO_ONLY,
        "is_unet": False, "is_dit": True,
        "is_distilled": False, "supports_native_regional": False,
    }


# ==============================================================================
# NATIVE RESOLUTION -> RATIO-CAST BUCKET BUDGET HELPERS (DERIVED FROM SSOT)
# ==============================================================================
_CANONICAL_ASPECT_RATIOS: Tuple[Tuple[str, float], ...] = (
    ("9:16", 9.0 / 16.0),
    ("2:3", 2.0 / 3.0),
    ("3:4", 3.0 / 4.0),
    ("4:5", 4.0 / 5.0),
    ("1:1", 1.0),
    ("4:3", 4.0 / 3.0),
    ("3:2", 3.0 / 2.0),
    ("16:9", 16.0 / 9.0),
    ("21:9", 21.0 / 9.0),
)
_CANONICAL_RATIO_LOG_TOLERANCE = 0.12
_RATIO_MATCH_LOG_TOLERANCE = 0.10
_RES_STR_RE = re.compile(r"(\d+)\s*[xX]\s*(\d+)")


def parse_native_resolution(res_str: str) -> Optional[Tuple[int, int]]:
    """Parses a 'WxH' native resolution string into (width, height), or None."""
    m = _RES_STR_RE.search(str(res_str or ""))
    if not m:
        return None
    w, h = int(m.group(1)), int(m.group(2))
    if w < 64 or h < 64:
        return None
    return (w, h)


def parse_aspect_ratio_float(aspect_ratio: str) -> Optional[float]:
    """Parses an aspect ratio label like '16:9', '1.85:1', or '1024x768' into w/h."""
    clean = str(aspect_ratio or "").strip().lower().split()[0] if str(aspect_ratio or "").strip() else ""
    if not clean:
        return None
    named = {
        "square": 1.0,
        "portrait": 2.0 / 3.0,
        "tall": 9.0 / 16.0,
        "landscape": 3.0 / 2.0,
        "wide": 16.0 / 9.0,
        "ultrawide": 21.0 / 9.0,
    }
    if clean in named:
        return named[clean]
    sep = ":" if ":" in clean else ("x" if "x" in clean else None)
    if sep:
        parts = clean.split(sep, 1)
        try:
            rw, rh = float(parts[0].strip()), float(parts[1].strip())
            if rw > 0.0 and rh > 0.0:
                return rw / rh
        except ValueError:
            return None
    try:
        val = float(clean)
        if math.isfinite(val) and 0.1 < val < 10.0:
            return val
    except ValueError:
        pass
    return None


def canonical_aspect_ratio_label(width: int, height: int) -> str:
    """Maps a native (width, height) pair to its closest canonical aspect ratio label."""
    if width <= 0 or height <= 0:
        return "1:1"
    ar = width / float(height)
    best_lbl, best_val = min(
        _CANONICAL_ASPECT_RATIOS,
        key=lambda item: abs(math.log(ar / item[1])),
    )
    if abs(math.log(ar / best_val)) <= _CANONICAL_RATIO_LOG_TOLERANCE:
        return best_lbl
    g = math.gcd(int(width), int(height))
    return f"{int(width) // g}:{int(height) // g}"


def compute_bucket_max_cast(
    width: int,
    height: int,
    is_distilled: bool = False,
    is_video: bool = False,
) -> int:
    """
    Computes recommended maximum safe cast count directly from a native resolution
    bucket's pixel area, horizontal span, and aspect ratio geometry.
    """
    if width <= 0 or height <= 0:
        return 1
    pixels = int(width) * int(height)
    ar = width / float(height)

    if pixels < 360_000:
        area_cap = 1
    elif pixels < 720_000:
        area_cap = 2
    else:
        area_cap = max(2, min(6, int(pixels // 235_000)))

    width_cap = max(1, min(6, int(width // 288)))

    if ar < 0.50:
        ratio_cap = 1
    elif ar < 0.72:
        ratio_cap = 2
    elif ar < 0.88:
        ratio_cap = 3
    else:
        ratio_cap = 6

    cap = min(6, area_cap, width_cap, ratio_cap)
    if is_distilled or is_video:
        cap = min(cap, 2)
    return max(1, cap)


def _extract_native_resolutions(spec_or_dict: Any) -> Tuple[str, ...]:
    if spec_or_dict is None:
        return ()
    if isinstance(spec_or_dict, dict):
        raw = spec_or_dict.get("native_resolutions") or ()
    else:
        raw = getattr(spec_or_dict, "native_resolutions", ()) or ()
    return tuple(str(r) for r in raw if r)


def compute_area_preserving_dimensions(
    aspect_ratio: str,
    base_pixel_budget: int = 1048576,
    stride: int = 64,
) -> Tuple[int, int]:
    """
    Computes area-preserving (width, height) for `aspect_ratio` matching `base_pixel_budget`,
    snapped down to the nearest multiple of `stride` (minimum 64).
    """
    ratio = parse_aspect_ratio_float(aspect_ratio)
    if ratio is None or ratio <= 0.0:
        ratio = 1.0
    budget = max(64 * 64, int(base_pixel_budget or 1048576))
    step = max(8, int(stride or 64))
    w = int(round((budget * ratio) ** 0.5))
    h = int(round((budget / ratio) ** 0.5))
    w = max(64, (w // step) * step)
    h = max(64, (h // step) * step)
    return (w, h)


def get_ratio_cast_buckets(
    family_key: str,
    spec: Optional[Any] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Derives per-aspect-ratio pixel budget and max_cast buckets from the model family's
    declared `native_resolutions` tuple. Any canonical aspect ratio missing from
    `native_resolutions` is synthesized via area-preserving scaling from
    `native_resolutions[0]`, snapped to the model's stride (matching Hold My Beer's
    `resolve_area_preserving_dimensions()`).
    """
    clean_key = str(family_key or "").strip().lower()
    resolved_spec = spec if spec is not None else get_model_family_spec(clean_key)
    native_res = _extract_native_resolutions(resolved_spec)

    if isinstance(resolved_spec, dict):
        is_video = bool(resolved_spec.get("is_video", False))
        base_steps = int(resolved_spec.get("baseline_steps", 25) or 25)
        is_distilled = any(tok in clean_key for tok in _DISTILLED_TOKENS) or (base_steps <= 12)
        raw_modulo = int(resolved_spec.get("spatial_grid_modulo", 16) or 16)
        latent_channels = int(resolved_spec.get("latent_channels", 4) or 4)
    else:
        is_video = bool(getattr(resolved_spec, "is_video", False))
        is_distilled = is_distilled_family(clean_key, resolved_spec)
        raw_modulo = int(getattr(resolved_spec, "spatial_grid_modulo", 16) or 16)
        latent_channels = int(getattr(resolved_spec, "latent_channels", 4) or 4)

    stride = max(64, raw_modulo)
    base_pixel_budget = 1048576 if latent_channels >= 16 else 262144
    if native_res:
        first_parsed = parse_native_resolution(native_res[0])
        if first_parsed is not None:
            base_pixel_budget = first_parsed[0] * first_parsed[1]

    buckets: Dict[str, Dict[str, Any]] = {}
    for res_str in native_res:
        parsed = parse_native_resolution(res_str)
        if parsed is None:
            continue
        w, h = parsed
        pixels = w * h
        lbl = canonical_aspect_ratio_label(w, h)
        max_cast = compute_bucket_max_cast(w, h, is_distilled=is_distilled, is_video=is_video)
        entry = {
            "aspect_ratio": lbl,
            "resolution": f"{w}x{h}",
            "width": w,
            "height": h,
            "pixels": pixels,
            "ratio_value": round(w / float(h), 4),
            "max_cast": max_cast,
        }
        prev = buckets.get(lbl)
        if prev is None or max_cast > prev["max_cast"] or (max_cast == prev["max_cast"] and pixels > prev["pixels"]):
            buckets[lbl] = entry

    if not buckets:
        buckets["1:1"] = {
            "aspect_ratio": "1:1",
            "resolution": "1024x1024",
            "width": 1024,
            "height": 1024,
            "pixels": 1048576,
            "ratio_value": 1.0,
            "max_cast": 2 if (is_distilled or is_video) else 3,
        }

    # Fill any missing canonical aspect ratios with area-preserving dimensions
    # derived from spec.native_resolutions[0] instead of clamping to square/3:4.
    for lbl, _ratio_val in _CANONICAL_ASPECT_RATIOS:
        if lbl in buckets:
            continue
        aw, ah = compute_area_preserving_dimensions(
            lbl, base_pixel_budget=base_pixel_budget, stride=stride
        )
        apixels = aw * ah
        amax_cast = compute_bucket_max_cast(aw, ah, is_distilled=is_distilled, is_video=is_video)
        buckets[lbl] = {
            "aspect_ratio": lbl,
            "resolution": f"{aw}x{ah}",
            "width": aw,
            "height": ah,
            "pixels": apixels,
            "ratio_value": round(aw / float(ah), 4),
            "max_cast": amax_cast,
            "derived": True,
        }
    return buckets


def get_available_ratios_for_family(
    family_key: str,
    spec: Optional[Any] = None,
) -> List[str]:
    """Returns the ordered list of canonical aspect ratios derived from the family's native_resolutions."""
    return list(get_ratio_cast_buckets(family_key, spec).keys())


def get_ratio_cast_budget(
    family_key: str,
    aspect_ratio: str,
    spec: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    """
    Maps (model_family, aspect_ratio) -> pixel count, dimensions, and recommended max_cast
    using exact canonical key match first, then nearest native bucket within tolerance.
    """
    buckets = get_ratio_cast_buckets(family_key, spec)
    clean_ratio = str(aspect_ratio or "").strip()
    if clean_ratio in buckets:
        return dict(buckets[clean_ratio])

    target_ar = parse_aspect_ratio_float(clean_ratio)
    if target_ar is None or target_ar <= 0.0:
        return None

    best_entry = None
    best_dist = float("inf")
    for entry in buckets.values():
        b_ar = float(entry.get("ratio_value") or 0.0)
        if b_ar <= 0.0:
            continue
        dist = abs(math.log(target_ar / b_ar))
        if dist <= _RATIO_MATCH_LOG_TOLERANCE and (
            dist < best_dist - 1e-9
            or (abs(dist - best_dist) <= 1e-9 and entry["max_cast"] > (best_entry["max_cast"] if best_entry else 0))
        ):
            best_dist = dist
            best_entry = entry

    return dict(best_entry) if best_entry is not None else None


def max_cast_for_family(
    family_key: str,
    spec: Optional[Any] = None,
) -> int:
    """Returns the maximum recommended cast count supported by any native bucket of the model family."""
    buckets = get_ratio_cast_buckets(family_key, spec)
    return max((int(b["max_cast"]) for b in buckets.values()), default=1)


def allowed_ratios_for_cast(
    family_key: str,
    cast_count: int,
    spec: Optional[Any] = None,
) -> List[str]:
    """Returns all canonical aspect ratios of the model family whose bucket supports `cast_count`."""
    try:
        needed = max(1, int(cast_count))
    except (TypeError, ValueError):
        needed = 1
    buckets = get_ratio_cast_buckets(family_key, spec)
    return [ratio for ratio, b in buckets.items() if int(b["max_cast"]) >= needed]


__all__ = [
    "ModelFamilySpec",
    "IPAdapterSpec",
    "ControlNetSpec",
    "SSG_MODEL_MATRIX",
    "REGIONAL_STRATEGY_UNET_NATIVE",
    "REGIONAL_STRATEGY_DIT_CHEST_PIN",
    "REGIONAL_STRATEGY_SOLO_DUO_ONLY",
    "REGIONAL_STRATEGY_DIT_NICHE_SOFT",
    "REGIONAL_BUCKET_LABELS",
    "get_model_family_spec",
    "get_all_specs_dict",
    "is_dual_conditioning",
    "is_aux_clip_required",
    "allows_prompt_weighting",
    "get_target_lora_family",
    "get_ipadapter_spec",
    "get_controlnet_spec",
    "get_copycat_routing",
    "get_sampling_defaults",
    "get_performance_defaults",
    "get_video_grid_spec",
    "snap_video_frame_count",
    "is_distilled_family",
    "is_niche_dit_family",
    "get_regional_bucket_label",
    "get_regional_bucket_info",
    "parse_native_resolution",
    "parse_aspect_ratio_float",
    "canonical_aspect_ratio_label",
    "compute_bucket_max_cast",
    "compute_area_preserving_dimensions",
    "get_ratio_cast_buckets",
    "get_available_ratios_for_family",
    "get_ratio_cast_budget",
    "max_cast_for_family",
    "allowed_ratios_for_cast",
]
