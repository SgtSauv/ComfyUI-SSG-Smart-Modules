# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_omnibus.py
# Status: Zero-Wire Appliance Chassis, Single Source of Truth Ingestion Hub, Universal Image & Video Bus Contract, Persistent Model Pairing Memory & Auto-Suggestions, FP32 Precision Enforcement, Architecture Sniffing & Live Bus Broadcast
# ==========================================================================

import os
import asyncio
import html
import json
import math
import struct
import time
import re
from dataclasses import asdict
import torch
import folder_paths
import comfy.sd
import comfy.utils
import nodes
from server import PromptServer
from aiohttp import web

from ssg_prompt_core import get_user_ssg_dir, parse_bus_lane, update_bus_lane
from ssg_civitai_sidecar import (
    ensure_civitai_sidecar_on_run,
    get_lora_manager_settings,
    get_lora_manager_allowed_media_roots,
    is_path_within_roots,
    strip_omnibus_synthetic_prefix,
    find_lora_manager_db_record,
    resolve_asset_path_with_lora_manager,
    find_local_preview_media,
)
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_sampling_defaults,
    get_performance_defaults,
    get_ipadapter_spec,
    get_controlnet_spec,
    get_target_lora_family,
    is_aux_clip_required,
    is_dual_conditioning,
    allows_prompt_weighting
)

from .omnibus_engines import (
    get_clean_file_list,
    _SINGLE_CLIP_PREFIXES,
    _SINGLE_CLIP_SUBSTRS,
    _SINGLE_CLIP_EXACT,
    _is_clip_match,
    _VAE_HEADER_CACHE,
    _resolve_vae_file_path,
    _inspect_vae_header_info,
    _get_available_vae_list,
    _is_vae_match,
    _is_audio_vae_match,
    _MODEL_COMPAT_CACHE,
    _COMPAT_OK,
    _get_runtime_loader_capabilities,
    _inspect_model_compatibility,
    _is_valid_loaded_clip,
    _is_valid_loaded_vae,
    _inspect_checkpoint_components,
    _is_monolithic_checkpoint_header,
    _resolve_model_file_path,
    _get_header_tensor_shape,
    _max_indexed_block,
    _read_safetensors_header_dict,
    _read_model_sidecar_metadata,
    _PIE_TOKEN_RE,
    _FLAN_TOKEN_RE,
    _is_illustrious_pie_match,
    _sniff_family_from_sidecar,
    _extract_comfy_metadata_model_names,
    _sniff_family_from_safetensors_header,
    _SDXL_SUBVARIANT_FAMILIES,
    _TURBO_VARIANT_PAIRS,
    _refine_header_family_subvariant,
    _resolve_family_with_priority,
    _detect_runtime_overrides,
    _sniff_family_key,
    _VALID_PERF_MODES,
    _normalize_perf_mode,
    _clamp_ffn_chunks,
    _resolve_performance_settings,
    _clone_model_patcher,
    _make_sage_attention_override,
    _apply_sage_attention_override,
    _apply_torch_compile_wrapper,
    _create_chunked_ffn_forward,
    _apply_safe_ffn_chunking,
    _apply_model_performance_overrides,
)

# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_model_omnibus",
    "display_name": "SSG Model Omnibus",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [],
    "outputs": [
        {"name": "model", "type": "MODEL", "fallback": None},
        {"name": "clip", "type": "CLIP", "fallback": None},
        {"name": "vae", "type": "VAE", "fallback": None},
        {"name": "audio_vae", "type": "VAE", "fallback": None}
    ]
}

# ==========================================================================
# 2. PERSISTENT MODEL PAIRING MEMORY ENGINE & API ROUTES
# ==========================================================================

MEMORY_DIR = os.path.join(get_user_ssg_dir(), "telemetry")
MEMORY_FILEPATH = os.path.join(MEMORY_DIR, "model_pairings.json")

def _ensure_memory_dir():
    try:
        os.makedirs(MEMORY_DIR, exist_ok=True)
    except Exception as e:
        print(f"[SSG Model Omnibus] Failed to create memory directory: {e}")

def load_pairing_memory() -> dict:
    _ensure_memory_dir()
    if not os.path.isfile(MEMORY_FILEPATH):
        return {}
    try:
        with open(MEMORY_FILEPATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception as e:
        print(f"[SSG Model Omnibus] Warning: Could not read pairing memory: {e}")
    return {}

def save_pairing_record(model_name: str, clip1: str, clip2: str, vae: str, clip3: str = "None", audio_vae: str = "None"):
    if not model_name or model_name in ("None", ""):
        return
    _ensure_memory_dir()
    clean_model_key = model_name.replace("\\", "/").strip()
    data = load_pairing_memory()

    existing = data.get(clean_model_key, {})
    if not isinstance(existing, dict):
        existing = {}

    existing.update({
        "clip_name1": clip1 or "None",
        "clip_name2": clip2 or "None",
        "clip_name3": clip3 or "None",
        "vae_name": vae or "None",
        "audio_vae_name": audio_vae or "None",
        "timestamp": float(time.time())
    })
    data[clean_model_key] = existing

    tmp_filepath = f"{MEMORY_FILEPATH}.tmp"
    try:
        with open(tmp_filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_filepath, MEMORY_FILEPATH)
    except Exception as e:
        print(f"[SSG Model Omnibus] Warning: Could not atomically write pairing memory: {e}")
        if os.path.exists(tmp_filepath):
            try:
                os.remove(tmp_filepath)
            except Exception:
                pass


def get_existing_sampler_memory(model_name: str, is_regional: bool = False) -> dict:
    """Returns existing saved global (`sampler_memory`) or regional (`regional_sampler_memory`) dict from model_pairings.json if present, else {}."""
    if not model_name or model_name in ("None", ""):
        return {}
    clean_key = model_name.replace("\\", "/").strip()
    base_key = os.path.basename(clean_key)
    slot_key = "regional_sampler_memory" if bool(is_regional) else "sampler_memory"
    data = load_pairing_memory()
    for candidate_key in (clean_key, base_key):
        rec = data.get(candidate_key)
        if isinstance(rec, dict) and isinstance(rec.get(slot_key), dict) and len(rec[slot_key]) > 0:
            return dict(rec[slot_key])
    return {}


def seed_sampler_memory_if_missing(model_name: str, sampler_fields: dict, is_regional: bool = False) -> tuple:
    """
    Atomically seeds a model's `sampler_memory` (or `regional_sampler_memory`) entry in model_pairings.json ONLY if no
    saved entry exists yet for that scope/model (or its basename).
    Never overwrites existing user-saved memory and never touches module_defaults.json.
    Returns (was_seeded: bool, active_sampler_memory: dict).
    """
    if not model_name or model_name in ("None", "") or not isinstance(sampler_fields, dict) or not sampler_fields:
        return (False, {})
    _ensure_memory_dir()
    clean_key = model_name.replace("\\", "/").strip()
    base_key = os.path.basename(clean_key)
    slot_key = "regional_sampler_memory" if bool(is_regional) else "sampler_memory"
    data = load_pairing_memory()

    for candidate_key in (clean_key, base_key):
        rec = data.get(candidate_key)
        if isinstance(rec, dict) and isinstance(rec.get(slot_key), dict) and len(rec[slot_key]) > 0:
            return (False, dict(rec[slot_key]))

    existing = data.get(clean_key, {})
    if not isinstance(existing, dict):
        existing = {}
    seeded = dict(sampler_fields)
    existing[slot_key] = seeded
    data[clean_key] = existing

    tmp_filepath = f"{MEMORY_FILEPATH}.tmp"
    try:
        with open(tmp_filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_filepath, MEMORY_FILEPATH)
        return (True, seeded)
    except Exception as e:
        print(f"[SSG Model Omnibus] Warning: Could not atomically seed sampler memory: {e}")
        if os.path.exists(tmp_filepath):
            try:
                os.remove(tmp_filepath)
            except Exception:
                pass
        return (False, seeded)


_CANONICAL_SAMPLERS_FALLBACK = frozenset({
    "euler", "euler_cfg_pp", "euler_ancestral", "euler_ancestral_cfg_pp",
    "heun", "heunpp2", "dpm_2", "dpm_2_ancestral", "lms", "dpm_fast", "dpm_adaptive",
    "dpmpp_2s_ancestral", "dpmpp_2s_ancestral_cfg_pp", "dpmpp_sde", "dpmpp_sde_gpu",
    "dpmpp_2m", "dpmpp_2m_cfg_pp", "dpmpp_2m_sde", "dpmpp_2m_sde_gpu",
    "dpmpp_2m_sde_heun", "dpmpp_2m_sde_heun_gpu", "dpmpp_3m_sde", "dpmpp_3m_sde_gpu",
    "ddpm", "lcm", "ipndm", "ipndm_v", "deis", "res_multistep", "res_multistep_cfg_pp",
    "res_multistep_ancestral", "res_multistep_ancestral_cfg_pp", "er_sde", "ddim",
    "uni_pc", "uni_pc_bh2", "sa_solver", "sa_solver_pece", "gradient_estimation",
})

_CANONICAL_SCHEDULERS_FALLBACK = frozenset({
    "normal", "karras", "exponential", "sgm_uniform", "simple",
    "ddim_uniform", "beta", "linear_quadratic", "kl_optimal",
    "SSG Ideogram 4.6",
})

_SCHEDULER_PATTERNS = (
    (r"\bsgm[\s_-]*uniform\b", "sgm_uniform"),
    (r"\bddim[\s_-]*uniform\b", "ddim_uniform"),
    (r"\blinear[\s_-]*quadratic\b", "linear_quadratic"),
    (r"\bkl[\s_-]*optimal\b", "kl_optimal"),
    (r"\bkarras\b", "karras"),
    (r"\bexponential\b", "exponential"),
    (r"\bsimple\b", "simple"),
    (r"\bbeta\b", "beta"),
    (r"\bnormal\b", "normal"),
)

_SAMPLER_PATTERNS = (
    (r"\bdpm\+\+\s*2m\s*sde\s*heun(?:\s*gpu)?\b", "dpmpp_2m_sde_heun"),
    (r"\bdpmpp[_\s-]*2m[_\s-]*sde[_\s-]*heun\b", "dpmpp_2m_sde_heun"),
    (r"\bdpm\+\+\s*3m\s*sde(?:\s*gpu)?\b", "dpmpp_3m_sde"),
    (r"\bdpmpp[_\s-]*3m[_\s-]*sde\b", "dpmpp_3m_sde"),
    (r"\bdpm\+\+\s*2m\s*sde(?:\s*gpu)?\b", "dpmpp_2m_sde"),
    (r"\bdpmpp[_\s-]*2m[_\s-]*sde\b", "dpmpp_2m_sde"),
    (r"\bdpm\+\+\s*2m\s*cfg\+\+\b", "dpmpp_2m_cfg_pp"),
    (r"\bdpmpp[_\s-]*2m[_\s-]*cfg[_\s-]*pp\b", "dpmpp_2m_cfg_pp"),
    (r"\bdpm\+\+\s*2m\b", "dpmpp_2m"),
    (r"\bdpmpp[_\s-]*2m\b", "dpmpp_2m"),
    (r"\bdpm\+\+\s*2s\s*(?:a|ancestral)\b", "dpmpp_2s_ancestral"),
    (r"\bdpmpp[_\s-]*2s[_\s-]*(?:a|ancestral)\b", "dpmpp_2s_ancestral"),
    (r"\bdpm\+\+\s*sde(?:\s*gpu)?\b", "dpmpp_sde"),
    (r"\bdpmpp[_\s-]*sde\b", "dpmpp_sde"),
    (r"\beuler[_\s-]*(?:a|ancestral)[_\s-]*cfg[_\s-]*(?:pp|\+\+)\b", "euler_ancestral_cfg_pp"),
    (r"\beuler\s*(?:a|ancestral)\b", "euler_ancestral"),
    (r"\beuler[_\s-]*(?:a|ancestral)\b", "euler_ancestral"),
    (r"\beuler[_\s-]*cfg[_\s-]*(?:pp|\+\+)\b", "euler_cfg_pp"),
    (r"\beuler\b", "euler"),
    (r"\bres[_\s-]*multistep[_\s-]*ancestral\b", "res_multistep_ancestral"),
    (r"\bres[_\s-]*multistep[_\s-]*cfg[_\s-]*(?:pp|\+\+)\b", "res_multistep_cfg_pp"),
    (r"\bres[_\s-]*multistep\b", "res_multistep"),
    (r"\ber[_\s-]*sde\b", "er_sde"),
    (r"\bheunpp2\b|\bheun\+\+2\b", "heunpp2"),
    (r"\bheun\b", "heun"),
    (r"\bdpm2\s*(?:a|ancestral)\b|\bdpm[_\s-]*2[_\s-]*(?:a|ancestral)\b", "dpm_2_ancestral"),
    (r"\bdpm2\b|\bdpm[_\s-]*2\b", "dpm_2"),
    (r"\buni[_\s-]*pc[_\s-]*bh2\b", "uni_pc_bh2"),
    (r"\buni[_\s-]*pc\b", "uni_pc"),
    (r"\bsa[_\s-]*solver[_\s-]*pece\b", "sa_solver_pece"),
    (r"\bsa[_\s-]*solver\b", "sa_solver"),
    (r"\bipndm[_\s-]*v\b", "ipndm_v"),
    (r"\bipndm\b", "ipndm"),
    (r"\bdeis\b", "deis"),
    (r"\blcm\b", "lcm"),
    (r"\bddim\b", "ddim"),
    (r"\bddpm\b", "ddpm"),
    (r"\blms\b", "lms"),
)
def _get_valid_comfy_samplers_schedulers() -> tuple:
    try:
        import comfy.samplers as _cs
        samplers = frozenset(getattr(_cs.KSampler, "SAMPLERS", ()) or _CANONICAL_SAMPLERS_FALLBACK)
        schedulers = frozenset(getattr(_cs.KSampler, "SCHEDULERS", ()) or _CANONICAL_SCHEDULERS_FALLBACK) | {"SSG Ideogram 4.6"}
        return (samplers or _CANONICAL_SAMPLERS_FALLBACK, schedulers or _CANONICAL_SCHEDULERS_FALLBACK)
    except Exception:
        return (_CANONICAL_SAMPLERS_FALLBACK, _CANONICAL_SCHEDULERS_FALLBACK)


def _strip_sidecar_html(raw_text: str) -> str:
    if not raw_text or not isinstance(raw_text, str):
        return ""
    s = html.unescape(raw_text)
    s = re.sub(r"(?i)<(?:br\s*/?|/p|/div|/li|/tr|/h[1-6])>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[ \t\r]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def _normalize_creator_scheduler(raw_val: str) -> str:
    if not raw_val or not isinstance(raw_val, str):
        return ""
    low = raw_val.strip().lower()
    if not low or low in ("auto", "automatic", "none", "default"):
        return ""
    _, valid_schedulers = _get_valid_comfy_samplers_schedulers()
    valid_sched_by_low = {str(s).lower(): str(s) for s in valid_schedulers}
    if low in valid_sched_by_low:
        return valid_sched_by_low[low]
    for pat, canon in _SCHEDULER_PATTERNS:
        if re.search(pat, low) and canon.lower() in valid_sched_by_low:
            return valid_sched_by_low[canon.lower()]
    return ""


def _normalize_creator_sampler_and_scheduler(raw_val: str) -> tuple:
    """Maps A1111/Civitai/ComfyUI sampler strings (e.g. 'DPM++ 2M Karras', 'Euler a', 'res_multistep') to canonical (sampler, scheduler)."""
    if not raw_val or not isinstance(raw_val, str):
        return ("", "")
    low = raw_val.strip().lower()
    if not low:
        return ("", "")
    valid_samplers, valid_schedulers = _get_valid_comfy_samplers_schedulers()
    valid_sched_by_low = {str(s).lower(): str(s) for s in valid_schedulers}
    found_scheduler = ""
    for pat, canon in _SCHEDULER_PATTERNS:
        if re.search(pat, low) and canon.lower() in valid_sched_by_low:
            found_scheduler = valid_sched_by_low[canon.lower()]
            break

    found_sampler = ""
    tokens = low.split()
    direct_tok = re.sub(r"[\s\-]+", "_", tokens[0]) if tokens else ""
    if low in valid_samplers:
        found_sampler = low
    elif direct_tok in valid_samplers and not re.search(r"\b(?:a|ancestral|sde|2m|3m|2s|heun|cfg)\b", low[len(tokens[0]):]):
        found_sampler = direct_tok
    else:
        for pat, canon in _SAMPLER_PATTERNS:
            if re.search(pat, low) and canon in valid_samplers:
                found_sampler = canon
                break
    return (found_sampler, found_scheduler)


def _midpoint_or_single(lo_str: str, hi_str: str = None) -> float:
    lo = float(lo_str)
    if hi_str is not None and str(hi_str).strip() != "":
        hi = float(hi_str)
        return (lo + hi) / 2.0
    return lo


_VARIANT_TAG_PATTERNS = (
    ("turbo", re.compile(r"\b(?:turbo)\b", re.IGNORECASE)),
    ("lightning", re.compile(r"\b(?:lightning)\b", re.IGNORECASE)),
    ("hyper_fast", re.compile(r"\b(?:hyper|fast|flash|schnell|lcm|dmd2?|pcm|[2468][\s-]*steps?)\b", re.IGNORECASE)),
    ("distilled", re.compile(r"\b(?:distill(?:ed|ation)?)\b", re.IGNORECASE)),
    ("raw", re.compile(r"\b(?:raw)\b", re.IGNORECASE)),
    ("base", re.compile(r"\b(?:base|dev|standard|normal|full|non[\s-]*distill(?:ed)?|non[\s-]*turbo|original)\b", re.IGNORECASE)),
)

_DISTILLED_VARIANT_CLASSES = frozenset({"turbo", "lightning", "hyper_fast", "distilled"})
_BASE_VARIANT_CLASSES = frozenset({"base", "raw"})


def _classify_model_variant(family_key: str = "", model_name: str = "") -> tuple:
    """Classifies a checkpoint into (primary_variant, compatible_variants)."""
    fk = str(family_key or "").strip().lower()
    mn = str(model_name or "").strip().lower()
    if not fk and not mn:
        return ("", frozenset())

    is_turbo = "turbo" in fk or bool(re.search(r"\bturbo\b", mn))
    is_lightning = "lightning" in fk or bool(re.search(r"\blightning\b", mn))
    is_hyper_fast = (
        any(tok in fk for tok in ("fast", "schnell"))
        or bool(re.search(r"\b(?:hyper|fast|flash|schnell|lcm|dmd2?|pcm|[2468][\s-]*steps?)\b", mn))
    )
    is_distilled_spec = False
    if fk:
        spec = SSG_MODEL_MATRIX.get(fk)
        if spec is not None and int(getattr(spec, "baseline_steps", 25) or 25) <= 12:
            is_distilled_spec = True
        if "distill" in fk:
            is_distilled_spec = True
    is_distilled_name = bool(re.search(r"\bdistill(?:ed)?\b", mn))

    if is_turbo or is_lightning or is_hyper_fast or is_distilled_spec or is_distilled_name:
        if is_turbo:
            return ("turbo", frozenset({"turbo", "distilled", "hyper_fast"}))
        if is_lightning:
            return ("lightning", frozenset({"lightning", "hyper_fast", "distilled"}))
        if is_hyper_fast:
            return ("hyper_fast", frozenset({"hyper_fast", "lightning", "turbo", "distilled"}))
        return ("distilled", frozenset({"distilled", "turbo", "lightning", "hyper_fast"}))

    if fk.endswith("_raw") or bool(re.search(r"\braw\b", mn)):
        return ("raw", frozenset({"raw", "base"}))
    return ("base", frozenset({"base", "raw"}))


def _detect_variant_tags_in_header(text_fragment: str) -> frozenset:
    if not text_fragment:
        return frozenset()
    found = {tag for tag, rx in _VARIANT_TAG_PATTERNS if rx.search(text_fragment)}
    if re.search(r"\bnon[\s-]*turbo\b", text_fragment, re.IGNORECASE):
        found.discard("turbo")
        found.add("base")
    if re.search(r"\bnon[\s-]*distill(?:ed)?\b", text_fragment, re.IGNORECASE):
        found.discard("distilled")
        found.add("base")
    return frozenset(found)


def _filter_text_by_variant(text: str, family_key: str = "", model_name: str = "") -> str:
    """Filters description lines to match the loaded checkpoint's variant class."""
    primary_variant, compat_variants = _classify_model_variant(family_key, model_name)
    if not primary_variant or not text:
        return text

    is_target_distilled = primary_variant in _DISTILLED_VARIANT_CLASSES
    is_target_base = primary_variant in _BASE_VARIANT_CLASSES
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return ""

    setting_rx = re.compile(
        r"(?i)"
        r"(?:\b(?:recommended\s+)?(?:sampling\s+)?steps?\s*[:=\-–—>]\s*\d)"
        r"|(?:\b\d{1,2}\s*(?:[-–—~]|to)\s*\d{1,2}\s+steps?\b)"
        r"|(?:\b(?:recommended\s+)?(?:cfg(?:\s*scale)?|guidance(?:\s*scale)?)\s*[:=\-–—>]\s*\d)"
        r"|(?:\b(?:recommended\s+)?(?:sampler(?:\s*name)?|sampling\s*method)\s*[:=\-–—>]\s*\S)"
        r"|(?:\b(?:recommended\s+)?(?:scheduler|schedule\s*type|noise\s*schedule)\s*[:=\-–—>]\s*\S)"
    )
    generic_hdr_rx = re.compile(
        r"^(?:[#*>\-\u2022]+\s*)?(?:recommended\s+)?(?:settings?|parameters?|usage|tips|notes)\s*[:\-–—]?$",
        re.IGNORECASE,
    )

    matched_labeled_lines = []
    unlabeled_lines = []
    active_section_tags = frozenset()

    for line in lines:
        m_setting = setting_rx.search(line)
        inline_tags = frozenset()
        if m_setting:
            prefix_part = line[:m_setting.start()].strip()
            if prefix_part and len(prefix_part) <= 72:
                inline_tags = _detect_variant_tags_in_header(prefix_part)
        elif len(line) <= 100:
            hdr_tags = _detect_variant_tags_in_header(line)
            if hdr_tags:
                active_section_tags = hdr_tags
                continue
            if generic_hdr_rx.match(line):
                active_section_tags = frozenset()
                continue

        effective_tags = inline_tags if inline_tags else active_section_tags
        if effective_tags:
            has_distilled = bool(effective_tags & _DISTILLED_VARIANT_CLASSES)
            has_base = bool(effective_tags & _BASE_VARIANT_CLASSES)
            if is_target_distilled and has_base and not has_distilled:
                continue
            if is_target_base and has_distilled and not has_base:
                continue
            if effective_tags & compat_variants:
                matched_labeled_lines.append(line)
            continue

        unlabeled_lines.append(line)

    if matched_labeled_lines:
        return "\n".join(matched_labeled_lines + unlabeled_lines)
    return "\n".join(unlabeled_lines)


def _parse_creator_sampler_settings_from_text(raw_text: str, family_key: str = "", model_name: str = "") -> dict:
    """Extracts creator-recommended steps, cfg, sampler, and scheduler from plain/HTML description text."""
    text = _strip_sidecar_html(raw_text)
    if not text:
        return {}
    if family_key or model_name:
        text = _filter_text_by_variant(text, family_key=family_key, model_name=model_name)
        if not text:
            return {}
    out = {}

    m_steps = re.search(
        r"(?i)\b(?:recommended\s+)?(?:sampling\s+)?steps?\s*[:=\-–—>]\s*(\d+(?:\.\d+)?)(?:\s*(?:[-–—~]|to)\s*(\d+(?:\.\d+)?))?",
        text,
    )
    if not m_steps:
        m_steps = re.search(
            r"(?i)\b(\d{1,2})\s*(?:[-–—~]|to)\s*(\d{1,2})\s+steps?\b",
            text,
        )
    if m_steps:
        try:
            mid = _midpoint_or_single(m_steps.group(1), m_steps.group(2))
            out["steps"] = max(1, min(60, int(math.floor(mid + 0.5))))
        except Exception:
            pass

    m_cfg = re.search(
        r"(?i)\b(?:recommended\s+)?(?:cfg(?:\s*scale)?|guidance(?:\s*scale)?)\s*[:=\-–—>]\s*(\d+(?:\.\d+)?)(?:\s*(?:[-–—~]|to)\s*(\d+(?:\.\d+)?))?",
        text,
    )
    if m_cfg:
        try:
            mid = _midpoint_or_single(m_cfg.group(1), m_cfg.group(2))
            out["cfg"] = round(max(1.0, min(12.0, mid)), 2)
        except Exception:
            pass

    m_samp = re.search(
        r"(?i)\b(?:recommended\s+)?(?:sampler(?:\s*name)?|sampling\s*method)\s*[:=\-–—>]\s*([^\n,|;()\[\]]{2,64})",
        text,
    )
    if m_samp:
        samp_raw = m_samp.group(1).strip()
        samp_raw = re.split(r"(?i)\b(?:steps?|cfg|scheduler|schedule|clip\s*skip|guidance|seed|denoise)\b", samp_raw)[0].strip(" :/-")
        canon_samp, embedded_sched = _normalize_creator_sampler_and_scheduler(samp_raw)
        if canon_samp:
            out["sampler"] = canon_samp
        if embedded_sched:
            out["scheduler"] = embedded_sched

    m_sched = re.search(
        r"(?i)\b(?:recommended\s+)?(?:scheduler|schedule\s*type|noise\s*schedule)\s*[:=\-–—>]\s*([^\n,|;()\[\]]{2,40})",
        text,
    )
    if m_sched:
        sched_raw = m_sched.group(1).strip()
        sched_raw = re.split(r"(?i)\b(?:steps?|cfg|sampler|clip\s*skip|guidance|seed|denoise)\b", sched_raw)[0].strip(" :/-")
        canon_sched = _normalize_creator_scheduler(sched_raw)
        if canon_sched:
            out["scheduler"] = canon_sched

    return out
def _extract_creator_sampler_recommendations(sidecar: dict, family_key: str = "", model_name: str = "") -> dict:
    """
    Inspects sibling .metadata.json / .civitai.info sidecar fields (usage_tips,
    Civitai version description, model.description, notes, trainedWords) and returns
    normalized creator-recommended keys among {'steps', 'cfg', 'sampler', 'scheduler'}.
    Variant-aware when family_key/model_name are supplied.
    """
    if not isinstance(sidecar, dict):
        return {}
    raw = sidecar.get("raw") if isinstance(sidecar.get("raw"), dict) else sidecar
    if not isinstance(raw, dict):
        return {}

    civitai = raw.get("civitai") if isinstance(raw.get("civitai"), dict) else {}
    model_blk = raw.get("model") if isinstance(raw.get("model"), dict) else {}
    civ_model = civitai.get("model") if isinstance(civitai.get("model"), dict) else {}

    extracted = {}

    def _merge_structured_dict(d: dict):
        if not isinstance(d, dict):
            return
        if "steps" not in extracted:
            raw_st = d.get("steps") if d.get("steps") is not None else d.get("sampling_steps")
            if isinstance(raw_st, (int, float)):
                extracted["steps"] = max(4, min(60, int(math.floor(float(raw_st) + 0.5))))
            elif isinstance(raw_st, str) and raw_st.strip():
                parsed_st = _parse_creator_sampler_settings_from_text(f"Steps: {raw_st}")
                if "steps" in parsed_st:
                    extracted["steps"] = parsed_st["steps"]
        if "cfg" not in extracted:
            raw_cfg = d.get("cfg") if d.get("cfg") is not None else (d.get("cfg_scale") if d.get("cfg_scale") is not None else d.get("cfgScale"))
            if isinstance(raw_cfg, (int, float)):
                extracted["cfg"] = round(max(1.0, min(12.0, float(raw_cfg))), 2)
            elif isinstance(raw_cfg, str) and raw_cfg.strip():
                parsed_cfg = _parse_creator_sampler_settings_from_text(f"CFG: {raw_cfg}")
                if "cfg" in parsed_cfg:
                    extracted["cfg"] = parsed_cfg["cfg"]
        raw_samp = d.get("sampler") or d.get("sampler_name") or d.get("sampling_method")
        if isinstance(raw_samp, str) and raw_samp.strip():
            csamp, csched = _normalize_creator_sampler_and_scheduler(raw_samp)
            if csamp and "sampler" not in extracted:
                extracted["sampler"] = csamp
            if csched and "scheduler" not in extracted:
                extracted["scheduler"] = csched
        raw_sched = d.get("scheduler") or d.get("schedule_type") or d.get("schedule")
        if isinstance(raw_sched, str) and raw_sched.strip() and "scheduler" not in extracted:
            csched = _normalize_creator_scheduler(raw_sched)
            if csched:
                extracted["scheduler"] = csched

    text_sources = []
    for tips_val in (raw.get("usage_tips"), civitai.get("usage_tips")):
        if isinstance(tips_val, dict):
            _merge_structured_dict(tips_val)
        elif isinstance(tips_val, str) and tips_val.strip():
            stripped = tips_val.strip()
            if stripped.startswith("{") and stripped.endswith("}"):
                try:
                    parsed_tips = json.loads(stripped)
                    if isinstance(parsed_tips, dict):
                        _merge_structured_dict(parsed_tips)
                except Exception:
                    text_sources.append(stripped)
            else:
                text_sources.append(stripped)

    for candidate in (
        raw.get("description"),
        civitai.get("description"),
        raw.get("modelDescription"),
        model_blk.get("description"),
        civ_model.get("description"),
        raw.get("notes"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            text_sources.append(candidate)

    for tw_src in (raw.get("trainedWords"), civitai.get("trainedWords")):
        if isinstance(tw_src, list):
            joined = "\n".join(str(x) for x in tw_src if isinstance(x, str) and x.strip())
            if joined:
                text_sources.append(joined)
        elif isinstance(tw_src, str) and tw_src.strip():
            text_sources.append(tw_src)

    for blob in text_sources:
        if len(extracted) >= 4:
            break
        parsed = _parse_creator_sampler_settings_from_text(
            blob, family_key=family_key, model_name=model_name
        )
        for k, v in parsed.items():
            if k not in extracted:
                extracted[k] = v

    return extracted


def _enforce_family_sampling_guardrails(
    family_key: str,
    spec,
    sampling_defaults: dict,
    model_name: str = "",
) -> dict:
    """
    Strict per-family sampling guardrail across all variant classes (Base/Raw,
    Turbo, Lightning, Hyper/Fast/Distilled). Clamps steps and cfg strictly against
    the active ModelFamilySpec's standard_steps and target_cfg bounds (and any
    tighter runtime-override ceiling), while preserving valid sampler/scheduler
    recommendations. Logs a concise warning whenever a value is clamped/rejected.
    """
    if not isinstance(sampling_defaults, dict):
        return {}
    if spec is None:
        spec = get_model_family_spec(family_key)

    fk = str(family_key or "unknown").strip().lower()
    label = str(model_name or fk).strip()

    spec_steps_lo = max(1, int(spec.standard_steps[0]))
    spec_steps_hi = max(spec_steps_lo, int(spec.standard_steps[1]))
    spec_cfg_lo = float(spec.target_cfg[0])
    spec_cfg_hi = max(spec_cfg_lo, float(spec.target_cfg[1]))

    eff_steps_lo = spec_steps_lo
    eff_steps_hi = spec_steps_hi
    is_distilled_ov = bool(sampling_defaults.get("distilled_merge") or sampling_defaults.get("distilled_video"))
    if sampling_defaults.get("steps_min") is not None:
        try:
            ov_s_lo = int(sampling_defaults["steps_min"])
            if 1 <= ov_s_lo <= spec_steps_hi:
                eff_steps_lo = min(eff_steps_lo, ov_s_lo) if is_distilled_ov else max(eff_steps_lo, ov_s_lo)
        except Exception:
            pass
    if sampling_defaults.get("steps_max") is not None:
        try:
            ov_s_hi = int(sampling_defaults["steps_max"])
            if ov_s_hi >= 1:
                eff_steps_hi = min(eff_steps_hi, ov_s_hi)
        except Exception:
            pass
    if eff_steps_lo > eff_steps_hi:
        eff_steps_lo = eff_steps_hi

    eff_cfg_lo = spec_cfg_lo
    eff_cfg_hi = spec_cfg_hi
    is_tight_cfg_ov = bool(is_distilled_ov or sampling_defaults.get("v_prediction"))
    if sampling_defaults.get("cfg_min") is not None:
        try:
            ov_c_lo = float(sampling_defaults["cfg_min"])
            if 1.0 <= ov_c_lo <= spec_cfg_hi:
                eff_cfg_lo = min(eff_cfg_lo, ov_c_lo) if is_tight_cfg_ov else max(eff_cfg_lo, ov_c_lo)
        except Exception:
            pass
    if sampling_defaults.get("cfg_max") is not None:
        try:
            ov_c_hi = float(sampling_defaults["cfg_max"])
            if ov_c_hi >= 1.0:
                eff_cfg_hi = min(eff_cfg_hi, ov_c_hi)
        except Exception:
            pass
    if eff_cfg_lo > eff_cfg_hi:
        eff_cfg_lo = eff_cfg_hi

    raw_steps = sampling_defaults.get("steps", spec.baseline_steps)
    try:
        steps_val = int(math.floor(float(raw_steps) + 0.5))
    except Exception:
        steps_val = int(spec.baseline_steps)
    clamped_steps = max(eff_steps_lo, min(eff_steps_hi, steps_val))
    if clamped_steps != steps_val:
        print(
            f"[SSG Model Omnibus] Guardrail clamped steps for '{label}' ({fk}): "
            f"{steps_val} -> {clamped_steps} (allowed {eff_steps_lo}-{eff_steps_hi})"
        )
    sampling_defaults["steps"] = clamped_steps
    sampling_defaults["steps_min"] = eff_steps_lo
    sampling_defaults["steps_max"] = eff_steps_hi

    raw_cfg = sampling_defaults.get("cfg", spec.baseline_cfg)
    try:
        cfg_val = round(float(raw_cfg), 2)
    except Exception:
        cfg_val = round(float(spec.baseline_cfg), 2)
    clamped_cfg = round(max(eff_cfg_lo, min(eff_cfg_hi, cfg_val)), 2)
    if abs(clamped_cfg - cfg_val) > 1e-6:
        print(
            f"[SSG Model Omnibus] Guardrail clamped cfg for '{label}' ({fk}): "
            f"{cfg_val} -> {clamped_cfg} (allowed {eff_cfg_lo}-{eff_cfg_hi})"
        )
    sampling_defaults["cfg"] = clamped_cfg
    sampling_defaults["cfg_min"] = round(eff_cfg_lo, 2)
    sampling_defaults["cfg_max"] = round(eff_cfg_hi, 2)

    valid_samplers, valid_schedulers = _get_valid_comfy_samplers_schedulers()
    raw_sampler = str(sampling_defaults.get("sampler") or "").strip().lower()
    if fk == "sdxl_lightning" and "sde" in raw_sampler:
        fallback_sampler = str(spec.baseline_sampler)
        fallback_scheduler = str(spec.baseline_scheduler)
        print(
            f"[SSG Model Omnibus] Guardrail overrode unstable SDE sampler for '{label}' ({fk}): "
            f"'{raw_sampler}' -> '{fallback_sampler}' + '{fallback_scheduler}' (prevents Solo black screen)"
        )
        sampling_defaults["sampler"] = fallback_sampler
        sampling_defaults["scheduler"] = fallback_scheduler
        raw_sampler = fallback_sampler.lower()
    elif not raw_sampler or raw_sampler not in valid_samplers:
        fallback_sampler = str(spec.baseline_sampler)
        if raw_sampler:
            print(
                f"[SSG Model Omnibus] Guardrail rejected invalid sampler for '{label}' ({fk}): "
                f"'{raw_sampler}' -> '{fallback_sampler}'"
            )
        sampling_defaults["sampler"] = fallback_sampler

    valid_sched_by_low = {str(s).lower(): str(s) for s in valid_schedulers}
    raw_scheduler = str(sampling_defaults.get("scheduler") or "").strip().lower()
    if not raw_scheduler or raw_scheduler not in valid_sched_by_low:
        fallback_scheduler = str(spec.baseline_scheduler)
        if raw_scheduler:
            print(
                f"[SSG Model Omnibus] Guardrail rejected invalid scheduler for '{label}' ({fk}): "
                f"'{raw_scheduler}' -> '{fallback_scheduler}'"
            )
        sampling_defaults["scheduler"] = fallback_scheduler
    else:
        sampling_defaults["scheduler"] = valid_sched_by_low[raw_scheduler]

    return sampling_defaults

def _suggest_pairings_from_matrix(family_key: str, available_clips=None, available_vaes=None) -> dict:
    """
    Intelligently suggests local CLIP and VAE filenames based on the
    model family specification when no user-saved memory record exists.
    Uses mutually exclusive predicates mirrored from ssg_model_omnibus.js.
    """
    spec = get_model_family_spec(family_key)
    if available_clips is None:
        available_clips = get_clean_file_list("clip")
    if available_vaes is None:
        available_vaes = _get_available_vae_list()

    f_key = (family_key or "").lower().strip()
    topo = str(getattr(spec, "encoder_topology", "single") or "single").lower()

    suggested_clip1 = "None"
    suggested_clip2 = "None"
    suggested_clip3 = "None"
    suggested_vae = "None"
    suggested_audio_vae = "None"

    clip_candidates = [c for c in available_clips if c and c != "None"]
    if f_key == "qwen_image_edit":
        for c in clip_candidates:
            cl = c.lower()
            if _is_clip_match(f_key, 1, c) and ("2.5" in cl or "2_5" in cl) and "7b" in cl:
                suggested_clip1 = c
                break
    elif "qwen_image" in f_key:
        for c in clip_candidates:
            cl = c.lower()
            if _is_clip_match(f_key, 1, c) and "vl" in cl and "8b" in cl:
                suggested_clip1 = c
                break
    elif "hunyuan" in f_key and "video" not in f_key:
        for c in clip_candidates:
            cl = c.lower()
            if _is_clip_match(f_key, 1, c) and "mt5" in cl and "umt5" not in cl:
                suggested_clip1 = c
                break
    elif f_key.startswith("krea"):
        for c in clip_candidates:
            if _is_clip_match(f_key, 1, c) and "krea" in c.lower():
                suggested_clip1 = c
                break

    if suggested_clip1 == "None":
        for c in clip_candidates:
            if _is_clip_match(f_key, 1, c):
                suggested_clip1 = c
                break

    if is_aux_clip_required(family_key) or topo in ("dual", "triple"):
        if f_key == "ltx_video_25":
            for c in clip_candidates:
                cl = c.lower()
                if c != suggested_clip1 and _is_clip_match(f_key, 2, c) and ("2.5" in cl or "2_5" in cl):
                    suggested_clip2 = c
                    break
        elif f_key == "ltx_video_23":
            for c in clip_candidates:
                cl = c.lower()
                if c != suggested_clip1 and _is_clip_match(f_key, 2, c) and ("2.3" in cl or "2_3" in cl):
                    suggested_clip2 = c
                    break
        if suggested_clip2 == "None":
            for c in clip_candidates:
                if c != suggested_clip1 and _is_clip_match(f_key, 2, c):
                    suggested_clip2 = c
                    break

    if topo == "triple":
        for c in clip_candidates:
            if c not in (suggested_clip1, suggested_clip2) and _is_clip_match(f_key, 3, c):
                suggested_clip3 = c
                break

    vae_candidates = [v for v in available_vaes if v and v != "None"]
    if f_key == "qwen_image_edit":
        for v in vae_candidates:
            bn = v.lower().replace("\\", "/").split("/")[-1]
            if _is_vae_match(f_key, v) and "qwen_image_vae" in bn and "2.1" not in bn and "2_1" not in bn:
                suggested_vae = v
                break
    elif "qwen_image" in f_key:
        for v in vae_candidates:
            bn = v.lower().replace("\\", "/").split("/")[-1]
            if _is_vae_match(f_key, v) and ("2.1" in bn or "2_1" in bn):
                suggested_vae = v
                break
    elif f_key.startswith("krea"):
        for v in vae_candidates:
            bn = v.lower().replace("\\", "/").split("/")[-1]
            if _is_vae_match(f_key, v) and "krea" in bn:
                suggested_vae = v
                break
    elif f_key in ("ltx_video_1", "ltx_video_2"):
        for v in vae_candidates:
            bn = v.lower().replace("\\", "/").split("/")[-1]
            if _is_vae_match(f_key, v) and not any(x in bn for x in ("2.5", "2_5", "2.3", "2_3")):
                suggested_vae = v
                break

    if suggested_vae == "None":
        for v in vae_candidates:
            if _is_vae_match(f_key, v):
                suggested_vae = v
                break

    vae_target = (spec.spatial_vae or "").lower()
    if "audio" in vae_target:
        for v in vae_candidates:
            if _is_audio_vae_match(f_key, v):
                suggested_audio_vae = v
                break

    return {
        "clip_name1": suggested_clip1,
        "clip_name2": suggested_clip2,
        "clip_name3": suggested_clip3,
        "vae_name": suggested_vae,
        "audio_vae_name": suggested_audio_vae,
        "is_matrix_suggestion": True
    }

# Register server endpoints for UI pairing persistence & matrix defaults
async def _handle_save_omnibus_memory(request):
    try:
        req_data = await request.json()
        model_name = req_data.get("model_name", "")
        if not model_name or model_name in ("None", ""):
            return web.json_response({"status": "error", "message": "Invalid model name"}, status=400)

        clip1 = req_data.get("clip_name1", "None")
        clip2 = req_data.get("clip_name2", "None")
        clip3 = req_data.get("clip_name3", "None")
        vae = req_data.get("vae_name", "None")
        audio_vae = req_data.get("audio_vae_name", "None")

        save_pairing_record(model_name, clip1, clip2, vae, clip3=clip3, audio_vae=audio_vae)
        return web.json_response({"status": "success", "success": True, "model": model_name})
    except Exception as e:
        print(f"[SSG Model Omnibus Error] Failed saving pairing memory: {e}")
        return web.json_response({"status": "error", "success": False, "message": "Failed to save pairing memory."}, status=500)

async def _handle_load_omnibus_memory(request):
    try:
        model_name = request.query.get("model", "")
        data = load_pairing_memory()

        if model_name and model_name not in ("None", ""):
            clean_key = model_name.replace("\\", "/").strip()
            base_key = os.path.basename(clean_key)
            probe_path = _resolve_model_file_path(clean_key)
            # Authoritative backend resolution: Header -> Sidecar -> Filename/Folder
            inferred_key = _resolve_family_with_priority(probe_path, clean_key)

            if probe_path and _is_monolithic_checkpoint_header(probe_path):
                return web.json_response({
                    "success": True,
                    "record": {
                        "clip_name1": "None",
                        "clip_name2": "None",
                        "clip_name3": "None",
                        "vae_name": "None",
                        "audio_vae_name": "None",
                        "is_monolithic": True
                    },
                    "inferred_family": inferred_key
                })

            if clean_key in data:
                return web.json_response({"success": True, "record": data[clean_key], "inferred_family": inferred_key})
            if base_key in data:
                return web.json_response({"success": True, "record": data[base_key], "inferred_family": inferred_key})
            
            # Fallback to intelligent matrix suggestions (Header -> Sidecar -> Filename/Folder)
            suggested = _suggest_pairings_from_matrix(inferred_key)
            return web.json_response({"success": True, "record": suggested, "inferred_family": inferred_key})

        return web.json_response({"status": "success", "pairings": data})
    except Exception as e:
        print(f"[SSG Model Omnibus Error] Failed loading pairing memory: {e}")
        return web.json_response({"status": "error", "message": "Failed to load pairing memory."}, status=500)

async def _handle_get_matrix_specs(request):
    try:
        from ssg_model_matrix import get_all_specs_dict
        specs = get_all_specs_dict()
        return web.json_response({"status": "success", "specs": specs})
    except Exception as e:
        print(f"[SSG Model Omnibus Error] Failed loading matrix specs: {e}")
        return web.json_response({"status": "error", "message": "Failed to load matrix specs."}, status=500)

def get_model_compatibility_warnings() -> dict:
    """
    Scans every model entry exposed by Model Omnibus and returns a normalized
    warnings map keyed by exact ComfyUI Model Omnibus entry path.
    """
    warnings_map = {}
    for entry in get_aggregated_model_list():
        if not entry or entry == "None":
            continue
        norm_entry = entry.replace("\\", "/").strip()
        full_path = _resolve_model_file_path(norm_entry)
        info = _inspect_model_compatibility(full_path or norm_entry, model_identifier=norm_entry)
        if isinstance(info, dict) and info.get("compatible") is False:
            warnings_map[norm_entry] = {
                "compatible": False,
                "badge": info.get("badge", "INCOMPATIBLE"),
                "reason": info.get("reason", ""),
                "requirement": info.get("requirement", ""),
                "ssg_workflow_supported": bool(info.get("ssg_workflow_supported", True)),
            }
    return warnings_map


def classify_models_for_mode(
    models: list = None,
    warnings_map: dict = None,
    standalone: bool = False,
) -> dict:
    """
    Partitions/tags Model Omnibus entries for either:
      - standalone=True: keeps every model in its normal selectable list (no
        'Incompatible (Flagged)/' quarantine), clearly tagging entries that need
        extra loaders/nodes.
      - standalone=False (SSG suite mode): separates flagged models into the
        'Incompatible (Flagged)/' bucket while keeping compatible entries clean.
    """
    prefix = "Incompatible (Flagged)/"
    raw_models = list(get_aggregated_model_list() if models is None else models)
    active_warnings = get_model_compatibility_warnings() if warnings_map is None else warnings_map
    selectable = []
    compatible = []
    incompatible = []
    tagged = {}

    for entry in raw_models:
        if not entry or entry == "None":
            continue
        norm = str(entry).replace("\\", "/").strip()
        bare = norm[len(prefix):] if norm.startswith(prefix) else norm
        warn = active_warnings.get(norm) or active_warnings.get(bare)
        if isinstance(warn, dict) and warn.get("compatible") is False:
            tagged[bare] = dict(warn)
            if standalone:
                selectable.append(bare)
            else:
                flagged_path = f"{prefix}{bare}"
                incompatible.append(flagged_path)
                selectable.append(flagged_path)
        else:
            compatible.append(bare)
            selectable.append(bare)

    return {
        "mode": "standalone" if standalone else "ssg_suite",
        "is_standalone": bool(standalone),
        "selectable": selectable,
        "compatible": compatible,
        "incompatible": incompatible,
        "tagged": tagged,
    }


async def _handle_get_model_compatibility(request):
    try:
        warnings_map = await asyncio.to_thread(get_model_compatibility_warnings)
        return web.json_response({"status": "success", "warnings": warnings_map})
    except Exception as e:
        print(f"[SSG Model Omnibus Error] Failed checking model compatibility: {e}")
        return web.json_response({"status": "error", "message": "Failed to check model compatibility."}, status=500)

def _resolve_omnibus_asset_path(asset_name: str, kind: str = "model") -> str:
    """Resolves a Model, CLIP, VAE, Audio VAE, or ControlNet identifier to an absolute disk path (LoRA-Manager-aware)."""
    if not asset_name or asset_name in ("None", ""):
        return ""
    clean = str(asset_name).strip().replace("\\", "/")
    kind_l = str(kind or "model").strip().lower()
    if kind_l in ("model", "models", "checkpoint", "checkpoints", "diffusion", "diffusion_model", "diffusion_models", "unet", "gguf"):
        p = _resolve_model_file_path(clean)
        if p and os.path.isfile(p):
            return p
        return resolve_asset_path_with_lora_manager(clean, kind_l)
    if kind_l in ("clip", "clip1", "clip2", "clip3", "text_encoder", "text_encoders"):
        rel = clean.lstrip("/")
        rel_os = rel.replace("/", os.sep)
        for cat in ("clip", "text_encoders"):
            if cat in folder_paths.folder_names_and_paths:
                for cand in (rel, rel_os, os.path.basename(rel)):
                    p = folder_paths.get_full_path(cat, cand)
                    if p and os.path.isfile(p):
                        return p
        lm_p = resolve_asset_path_with_lora_manager(clean, "clip")
        if lm_p and os.path.isfile(lm_p):
            return lm_p
        return rel if os.path.isfile(rel) else ""
    if kind_l in ("vae", "audio_vae"):
        p = _resolve_vae_file_path(clean)
        if p and os.path.isfile(p):
            return p
        return resolve_asset_path_with_lora_manager(clean, "vae")
    if kind_l in ("controlnet", "control_net"):
        rel = clean.lstrip("/")
        rel_os = rel.replace("/", os.sep)
        if "controlnet" in folder_paths.folder_names_and_paths:
            for cand in (rel, rel_os, os.path.basename(rel)):
                p = folder_paths.get_full_path("controlnet", cand)
                if p and os.path.isfile(p):
                    return p
        lm_p = resolve_asset_path_with_lora_manager(clean, "controlnet")
        if lm_p and os.path.isfile(lm_p):
            return lm_p
        return rel if os.path.isfile(rel) else ""
    if kind_l in ("upscale", "upscaler", "upscale_models"):
        rel = clean.lstrip("/")
        rel_os = rel.replace("/", os.sep)
        if "upscale_models" in folder_paths.folder_names_and_paths:
            for cand in (rel, rel_os, os.path.basename(rel)):
                p = folder_paths.get_full_path("upscale_models", cand)
                if p and os.path.isfile(p):
                    return p
        return resolve_asset_path_with_lora_manager(clean, "upscale_models")
    return _resolve_model_file_path(clean) or _resolve_vae_file_path(clean) or resolve_asset_path_with_lora_manager(clean, kind_l)


def _get_allowed_omnibus_preview_roots() -> list:
    roots = []
    seen = set()

    def _add_root(p: str):
        if not p:
            return
        for variant in (os.path.abspath(p), os.path.realpath(p)):
            norm = os.path.normcase(os.path.normpath(variant))
            if norm not in seen:
                seen.add(norm)
                roots.append(norm)

    for cat in (
        "checkpoints", "diffusion_models", "unet", "unet_gguf",
        "clip", "text_encoders", "vae", "vae_approx", "controlnet",
        "upscale_models", "loras", "embeddings", "clip_vision",
    ):
        try:
            if cat in folder_paths.folder_names_and_paths:
                for p in folder_paths.get_folder_paths(cat):
                    _add_root(p)
        except Exception:
            continue

    for lm_root in get_lora_manager_allowed_media_roots():
        _add_root(lm_root)
    return roots


def _detect_asset_quantization(file_path: str) -> str:
    """Returns a concise quantization / dtype label from file extension or safetensors header."""
    if not file_path:
        return "Unknown"
    lower = file_path.lower()
    if lower.endswith(".gguf"):
        m = re.search(r"(q\d_[a-z0-9_]+|bf16|fp16|f16|f32)", os.path.basename(lower))
        return f"GGUF ({m.group(1).upper()})" if m else "GGUF"
    if not lower.endswith(".safetensors") or not os.path.isfile(file_path):
        ext = os.path.splitext(file_path)[1].lstrip(".").upper()
        return ext or "Unknown"
    header = _read_safetensors_header_dict(file_path)
    if not header:
        return "Safetensors"
    meta = header.get("__metadata__", {})
    if isinstance(meta, dict) and meta.get("_quantization_metadata"):
        qraw = str(meta.get("_quantization_metadata")).lower()
        if "nvfp4" in qraw:
            return "NVFP4"
        if "fp8_e4m3fn" in qraw:
            return "FP8_E4M3FN"
        if "fp8" in qraw:
            return "FP8"
        if "int8" in qraw:
            return "INT8"
    dtype_counts = {}
    for k, v in header.items():
        if k == "__metadata__" or not isinstance(v, dict):
            continue
        dt = str(v.get("dtype") or "").upper()
        if dt:
            dtype_counts[dt] = dtype_counts.get(dt, 0) + 1
    if not dtype_counts:
        return "Safetensors"
    top_dt = max(dtype_counts.items(), key=lambda kv: kv[1])[0]
    dt_map = {
        "F8_E4M3": "FP8_E4M3FN",
        "F8_E5M2": "FP8_E5M2",
        "BF16": "BF16",
        "F16": "FP16",
        "F32": "FP32",
        "I8": "INT8",
        "U8": "UINT8",
    }
    return dt_map.get(top_dt, top_dt)


def _find_omnibus_preview_media(file_path: str, sidecar_raw: dict = None, lm_record: dict = None, file_hash: str = "") -> tuple:
    """Finds preview media in LoRA-Manager-first + sibling-folder order, plus remote sidecar URLs."""
    import urllib.parse
    hero_url = None
    carousel = []
    seen = set()

    local_media = find_local_preview_media(
        file_path=file_path,
        lm_record=lm_record,
        sidecar_raw=sidecar_raw,
        file_hash=file_hash,
    )
    for cand in local_media:
        url = f"/ssg/omnibus/preview?path={urllib.parse.quote(cand)}"
        if hero_url is None:
            hero_url = url
        if url not in seen:
            seen.add(url)
            carousel.append({"url": url, "source": "local"})

    if isinstance(lm_record, dict):
        lm_prev = str(lm_record.get("preview_url") or "").strip()
        if lm_prev.lower().startswith(("http://", "https://")) and lm_prev not in seen:
            seen.add(lm_prev)
            carousel.append({"url": lm_prev, "source": "lora_manager"})
            if hero_url is None:
                hero_url = lm_prev

    if isinstance(sidecar_raw, dict):
        civitai = sidecar_raw.get("civitai") if isinstance(sidecar_raw.get("civitai"), dict) else {}
        images = sidecar_raw.get("images") or civitai.get("images") or []
        if isinstance(images, list):
            for img in images[:8]:
                img_url = img.get("url") if isinstance(img, dict) else (img if isinstance(img, str) else None)
                if img_url and isinstance(img_url, str) and img_url not in seen:
                    seen.add(img_url)
                    carousel.append({"url": img_url, "source": "sidecar"})
                    if hero_url is None:
                        hero_url = img_url

    return hero_url, carousel


def _clean_meaningful_text(val) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if not s or s in ("{}", "[]", "null", "None"):
        return ""
    return s


def _build_omnibus_asset_metadata(asset_name: str, kind: str = "model") -> dict:
    """Builds metadata + preview payload for a Model, CLIP, VAE, Audio VAE, or ControlNet asset (LoRA-Manager-first)."""
    clean_name = str(asset_name or "").strip().replace("\\", "/")
    if clean_name.startswith("Incompatible (Flagged)/"):
        clean_name = clean_name[len("Incompatible (Flagged)/"):]
    kind_l = str(kind or "model").strip().lower()
    full_path = _resolve_omnibus_asset_path(clean_name, kind_l)

    lm_rec = find_lora_manager_db_record(clean_name, file_path=full_path, kind=kind_l)
    if (not full_path or not os.path.isfile(full_path)) and isinstance(lm_rec, dict):
        lm_fp = str(lm_rec.get("file_path") or "").strip()
        if lm_fp and os.path.isfile(lm_fp):
            full_path = os.path.normpath(lm_fp)

    sidecar = _read_model_sidecar_metadata(full_path, asset_name=clean_name, kind=kind_l, lm_record=lm_rec)
    raw_json = sidecar.get("raw") if isinstance(sidecar.get("raw"), dict) else {}
    civitai = raw_json.get("civitai") if isinstance(raw_json.get("civitai"), dict) else {}
    model_blk = (
        raw_json.get("model") if isinstance(raw_json.get("model"), dict)
        else (civitai.get("model") if isinstance(civitai.get("model"), dict) else {})
    )
    lm_dict = lm_rec if isinstance(lm_rec, dict) else {}

    civitai_id = (
        lm_dict.get("civitai_model_id") or lm_dict.get("civitai_id")
        or raw_json.get("modelId") or raw_json.get("civitai_id")
        or civitai.get("modelId") or civitai.get("model_id")
        or model_blk.get("id")
    )
    civitai_version_id = (
        lm_dict.get("civitai_id")
        or raw_json.get("id") or raw_json.get("modelVersionId")
        or civitai.get("id") or civitai.get("modelVersionId")
    )
    file_hash = (
        lm_dict.get("sha256") or lm_dict.get("hash")
        or raw_json.get("sha256") or raw_json.get("hash") or civitai.get("sha256")
    )
    if not file_hash:
        files_arr = raw_json.get("files") or civitai.get("files") or []
        if isinstance(files_arr, list) and files_arr and isinstance(files_arr[0], dict):
            hashes = files_arr[0].get("hashes")
            if isinstance(hashes, dict):
                file_hash = hashes.get("SHA256") or hashes.get("AutoV2")

    hero_url, carousel = _find_omnibus_preview_media(full_path, raw_json, lm_record=lm_rec, file_hash=str(file_hash or ""))
    is_model_like = kind_l in ("model", "models", "checkpoint", "checkpoints", "diffusion", "diffusion_model", "diffusion_models", "unet", "gguf")
    family_key = _resolve_family_with_priority(full_path, clean_name) if is_model_like else ""
    if not family_key:
        sniff_probe = " ".join(x for x in (str(lm_dict.get("base_model") or ""), str(sidecar.get("base_model") or ""), clean_name) if x)
        sniffed = _sniff_family_key(sniff_probe, default="__UNKNOWN__")
        if sniffed != "__UNKNOWN__":
            family_key = sniffed

    arch_label = ""
    if family_key:
        spec = get_model_family_spec(family_key)
        arch_label = str(getattr(spec, "display_name", "") or family_key).replace("[", "").replace("]", "").strip()

    header_base_model = ""
    if full_path and full_path.lower().endswith(".safetensors") and os.path.isfile(full_path):
        hdr = _read_safetensors_header_dict(full_path)
        hdr_meta = hdr.get("__metadata__") if isinstance(hdr.get("__metadata__"), dict) else {}
        header_base_model = str(hdr_meta.get("ss_base_model_version") or hdr_meta.get("modelspec.architecture") or "").strip()

    raw_base_model = (
        str(lm_dict.get("base_model") or "").strip()
        or str(sidecar.get("base_model") or "").strip()
        or header_base_model
        or arch_label
    )
    if not raw_base_model or raw_base_model.lower() == "unknown":
        raw_base_model = arch_label or "Unknown"

    quantization = _detect_asset_quantization(full_path)
    if (not quantization or quantization == "Unknown") and lm_dict.get("quantization"):
        quantization = str(lm_dict.get("quantization")).strip()

    file_size_bytes = 0
    if full_path and os.path.isfile(full_path):
        try:
            file_size_bytes = int(os.path.getsize(full_path))
        except OSError:
            file_size_bytes = 0
    if file_size_bytes <= 0 and lm_dict.get("size"):
        try:
            file_size_bytes = int(lm_dict.get("size"))
        except Exception:
            file_size_bytes = 0

    description = (
        _clean_meaningful_text(raw_json.get("usage_tips"))
        or _clean_meaningful_text(lm_dict.get("usage_tips"))
        or _clean_meaningful_text(lm_dict.get("notes"))
        or _clean_meaningful_text(civitai.get("description"))
        or _clean_meaningful_text(raw_json.get("description"))
        or _clean_meaningful_text(raw_json.get("modelDescription"))
        or _clean_meaningful_text(model_blk.get("description"))
    )
    description_plain = _strip_sidecar_html(description)[:600] if description else ""

    creator_rec = _extract_creator_sampler_recommendations(
        sidecar, family_key=family_key, model_name=clean_name
    ) if sidecar else {}
    display_title = (
        str(lm_dict.get("model_name") or "").strip()
        or sidecar.get("model_name")
        or os.path.splitext(os.path.basename(clean_name))[0]
    )

    merged_tags, seen_tags = [], set()
    for t in (list(lm_dict.get("tags") or []) + list(lm_dict.get("trained_words_list") or []) + list(sidecar.get("tags") or [])):
        ts = str(t).strip()
        if ts and ts.lower() not in seen_tags:
            seen_tags.add(ts.lower())
            merged_tags.append(ts)

    return {
        "status": "success",
        "name": clean_name,
        "kind": kind_l,
        "display_name": display_title,
        "full_path": full_path,
        "exists": bool(full_path and os.path.isfile(full_path)),
        "family_key": family_key,
        "arch_label": arch_label or raw_base_model,
        "base_model": raw_base_model,
        "quantization": quantization,
        "file_size_bytes": file_size_bytes,
        "civitai_id": civitai_id,
        "civitai_version_id": civitai_version_id,
        "hash": file_hash,
        "tags": merged_tags[:24],
        "description": description_plain,
        "creator_recommendations": creator_rec,
        "hero_preview_url": hero_url,
        "carousel_previews": carousel,
        "has_metadata": bool(sidecar or lm_dict),
        "has_preview": bool(hero_url),
        "has_civitai": bool(civitai_id or sidecar or lm_dict or hero_url),
        "raw_json": raw_json if raw_json else None,
    }


ALLOWED_PREVIEW_MEDIA_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".mp4", ".webm", ".mov",
})


async def _handle_get_omnibus_asset_metadata(request):
    try:
        asset_name = request.query.get("name", "")
        kind = request.query.get("kind", "model")
        if not asset_name or asset_name == "None":
            return web.json_response({"status": "error", "message": "Missing asset name"}, status=400)
        payload = await asyncio.to_thread(_build_omnibus_asset_metadata, asset_name, kind)
        return web.json_response(payload)
    except Exception as e:
        print(f"[SSG Model Omnibus Error] Failed loading asset metadata: {e}")
        return web.json_response({"status": "error", "message": "Failed to load asset metadata."}, status=500)


async def _handle_serve_omnibus_preview(request):
    import urllib.parse
    raw_path = request.query.get("path", "")
    if not raw_path or "\x00" in raw_path:
        return web.Response(status=404)
    unquoted = urllib.parse.unquote(raw_path)
    if "\x00" in unquoted:
        return web.Response(status=400)
    real_path = os.path.realpath(unquoted)
    allowed_roots = _get_allowed_omnibus_preview_roots()
    if not is_path_within_roots(real_path, allowed_roots):
        return web.Response(status=403)
    if os.path.splitext(real_path)[1].lower() not in ALLOWED_PREVIEW_MEDIA_EXTS:
        return web.Response(status=403)
    if not os.path.isfile(real_path):
        return web.Response(status=404)
    return web.FileResponse(real_path)


PromptServer.instance.routes.post("/api/ssg/omnibus/memory/save")(_handle_save_omnibus_memory)
PromptServer.instance.routes.post("/ssg/omnibus/memory/save")(_handle_save_omnibus_memory)
PromptServer.instance.routes.get("/api/ssg/omnibus/memory/load")(_handle_load_omnibus_memory)
PromptServer.instance.routes.get("/ssg/omnibus/memory/get")(_handle_load_omnibus_memory)
PromptServer.instance.routes.get("/api/ssg/omnibus/matrix/all")(_handle_get_matrix_specs)
PromptServer.instance.routes.get("/ssg/omnibus/matrix/all")(_handle_get_matrix_specs)
PromptServer.instance.routes.get("/api/ssg/omnibus/model_compatibility")(_handle_get_model_compatibility)
PromptServer.instance.routes.get("/ssg/omnibus/model_compatibility")(_handle_get_model_compatibility)
PromptServer.instance.routes.get("/api/ssg/omnibus/asset_metadata")(_handle_get_omnibus_asset_metadata)
PromptServer.instance.routes.get("/ssg/omnibus/asset_metadata")(_handle_get_omnibus_asset_metadata)
PromptServer.instance.routes.get("/api/ssg/omnibus/preview")(_handle_serve_omnibus_preview)
PromptServer.instance.routes.get("/ssg/omnibus/preview")(_handle_serve_omnibus_preview)

# ==========================================================================
# 3. HELPER UTILITIES: UNIFIED DISCOVERY ENGINE & LOADER UTILS
# ==========================================================================

def get_aggregated_model_list():
    models = []

    try:
        ckpts = folder_paths.get_filename_list("checkpoints")
        for c in ckpts:
            clean_c = c.replace("\\", "/").lstrip("/")
            models.append(f"Checkpoints/{clean_c}")
    except Exception:
        pass

    try:
        diffs = folder_paths.get_filename_list("diffusion_models")
        for d in diffs:
            clean_d = d.replace("\\", "/").lstrip("/")
            models.append(f"Diffusion_Models/{clean_d}")
    except Exception:
        pass

    try:
        unets = folder_paths.get_filename_list("unet")
        for u in unets:
            clean_u = u.replace("\\", "/").lstrip("/")
            prefix = "GGUF" if "gguf" in clean_u.lower() else "Diffusion_Models"
            entry = f"{prefix}/{clean_u}"
            if entry not in models:
                models.append(entry)
    except Exception:
        pass

    try:
        if "unet_gguf" in folder_paths.folder_names_and_paths:
            ggufs = folder_paths.get_filename_list("unet_gguf")
            for g in ggufs:
                clean_g = g.replace("\\", "/").lstrip("/")
                entry = f"GGUF/{clean_g}"
                if entry not in models:
                    models.append(entry)
    except Exception:
        pass

    if not models:
        return ["None"]
    return ["None"] + sorted(models)

def _safe_load_vae(vae_identifier: str, force_fp32: bool = False):
    """
    Loads VAE by delegating directly to native ComfyUI VAELoader for 100% parity
    across all image model families, with direct state-dict fallback.
    Enforces FP32 precision when specified (e.g., MOSS-Image / FLUX.2).
    """
    if not vae_identifier or vae_identifier in ("None", ""):
        return None

    clean_name = vae_identifier.replace("\\", "/").lstrip("/")
    vae_obj = None

    try:
        loader = nodes.VAELoader()
        vae_filename = os.path.basename(clean_name)
        if folder_paths.get_full_path("vae", clean_name):
            out = loader.load_vae(vae_name=clean_name)
            vae_obj = out[0]
        elif folder_paths.get_full_path("vae", vae_filename):
            out = loader.load_vae(vae_name=vae_filename)
            vae_obj = out[0]
    except Exception as e:
        print(f"[SSG Model Omnibus] Native VAELoader pass failed for {vae_identifier}: {e}. Trying fallback...")

    if vae_obj is None:
        full_path = _resolve_vae_file_path(clean_name) or _resolve_vae_file_path(vae_identifier)
        if not full_path or not os.path.exists(full_path):
            return None

        try:
            sd = comfy.utils.load_torch_file(full_path)
            try:
                vae_obj = comfy.sd.VAE(sd=sd, vae_path=full_path)
            except TypeError:
                vae_obj = comfy.sd.VAE(sd=sd)
        except Exception as e:
            print(f"[SSG Model Omnibus] Error loading VAE from {full_path}: {e}")
            return None

    # Enforce FP32 precision if mandated by the model architecture specification
    if force_fp32 and vae_obj is not None:
        try:
            if hasattr(vae_obj, "first_stage_model") and vae_obj.first_stage_model is not None:
                vae_obj.first_stage_model.to(torch.float32)
            if hasattr(vae_obj, "vae_dtype"):
                vae_obj.vae_dtype = torch.float32
        except Exception as e:
            print(f"[SSG Model Omnibus Warning] Could not enforce FP32 on VAE: {e}")

    return vae_obj

# ==========================================================================
# 4. STANDALONE MODULE EXECUTION CONTROLLER (IMAGE ONLY)
# ==========================================================================

class SSGModelOmnibus:
    """
    SSG Model Omnibus (Universal Image & Video Architecture Deck)
    Unified zero-wire 6-slot universal loader module (MODEL, CLIP 1, CLIP 2, CLIP 3,
    VAE, AUDIO) capable of ingesting monolithic Checkpoints, modular DiT/GGUF image
    and video/audio-visual architectures, single/dual/triple text encoders, spatial/3D
    VAEs, and Audio VAEs. Acts as the Single Source of Truth ingestion point broadcasting
    full sampling defaults, ControlNet union specs, and IP-Adapter profiles downstream
    over the SSG Bus.
    """
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "model_name": (get_aggregated_model_list(), {"default": "None"}),
                "clip_name1": (get_clean_file_list("clip"), {"default": "None"}),
                "clip_name2": (get_clean_file_list("clip"), {"default": "None"}),
                "vae_name": (get_clean_file_list("vae"), {"default": "None"}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "clip_name3": (get_clean_file_list("clip"), {"default": "None"}),
                "audio_vae_name": (get_clean_file_list("vae"), {"default": "None"}),
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ("MODEL", "CLIP", "VAE", "VAE")
    RETURN_NAMES = ("model", "clip", "vae", "audio_vae")
    FUNCTION = "load_model_pipeline"
    CATEGORY = "SSG Network Logic/Modules"

    def _infer_clip_type(self, model_identifier, family_key=None, manual_override="AUTO"):
        """
        Dynamically infers the native ComfyUI CLIPType enum based on the
        verified model family specification or manual override.
        """
        if manual_override and manual_override != "AUTO":
            clean_override = manual_override.lower()
            if "wan" in clean_override:
                return getattr(comfy.sd.CLIPType, "WAN", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "hunyuan_video_15" in clean_override or ("hunyuan_video" in clean_override and ("1.5" in clean_override or "1_5" in clean_override)):
                return getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO_15", getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO", comfy.sd.CLIPType.SD3))
            if "hunyuan_video" in clean_override:
                return getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO", comfy.sd.CLIPType.SD3)
            if "ltx" in clean_override:
                return getattr(comfy.sd.CLIPType, "LTXV", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "minimax" in clean_override:
                return getattr(comfy.sd.CLIPType, "MINIMAX", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "kandinsky_6" in clean_override or "kandinsky6" in clean_override:
                return getattr(comfy.sd.CLIPType, "KANDINSKY6", getattr(comfy.sd.CLIPType, "KANDINSKY5", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION))))
            if "kandinsky" in clean_override:
                return getattr(comfy.sd.CLIPType, "KANDINSKY5", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION)))
            if "cogvideo" in clean_override:
                return getattr(comfy.sd.CLIPType, "COGVIDEOX", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "mochi" in clean_override:
                return getattr(comfy.sd.CLIPType, "MOCHI", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "cosmos" in clean_override:
                return getattr(comfy.sd.CLIPType, "COSMOS", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "krea" in clean_override:
                return getattr(comfy.sd.CLIPType, "KREA2", getattr(comfy.sd.CLIPType, "KREA", comfy.sd.CLIPType.STABLE_DIFFUSION))
            if "z_image" in clean_override or "lumina" in clean_override:
                return getattr(comfy.sd.CLIPType, "LUMINA2", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "qwen" in clean_override:
                return getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
            if "ideogram" in clean_override:
                return getattr(comfy.sd.CLIPType, "IDEOGRAM4", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", comfy.sd.CLIPType.FLUX))
            if "newbie" in clean_override:
                return getattr(comfy.sd.CLIPType, "NEWBIE", getattr(comfy.sd.CLIPType, "LUMINA2", comfy.sd.CLIPType.STABLE_DIFFUSION))
            if "flux3" in clean_override:
                return getattr(comfy.sd.CLIPType, "FLUX3", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
            if clean_override in ("ernie_image", "ernie_image_turbo") or "ernie" in clean_override:
                ernie_ct = getattr(comfy.sd.CLIPType, "ERNIE_IMAGE", None)
                if ernie_ct is not None:
                    return ernie_ct
                return getattr(comfy.sd.CLIPType, "ERNIE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION))
            if "anima" in clean_override:
                return comfy.sd.CLIPType.STABLE_DIFFUSION
            if "moss" in clean_override:
                return getattr(comfy.sd.CLIPType, "MOSS_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
            if "flux2" in clean_override:
                return getattr(comfy.sd.CLIPType, "FLUX2", getattr(comfy.sd.CLIPType, "QWEN", comfy.sd.CLIPType.FLUX))
            if "chroma" in clean_override:
                return getattr(comfy.sd.CLIPType, "CHROMA", comfy.sd.CLIPType.FLUX)
            if "flux" in clean_override:
                return comfy.sd.CLIPType.FLUX
            if "sd3" in clean_override:
                return comfy.sd.CLIPType.SD3
            if "sdxl" in clean_override or "pony" in clean_override or "illustrious" in clean_override:
                return getattr(comfy.sd.CLIPType, "SDXL", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "sana" in clean_override:
                return getattr(comfy.sd.CLIPType, "SANA", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "hunyuan" in clean_override:
                return getattr(comfy.sd.CLIPType, "HUNYUAN_DIT", comfy.sd.CLIPType.SD3)
            if "pixart" in clean_override:
                return getattr(comfy.sd.CLIPType, "PIXART", comfy.sd.CLIPType.STABLE_DIFFUSION)
            if "auraflow" in clean_override:
                return getattr(comfy.sd.CLIPType, "AURAFLOW", getattr(comfy.sd.CLIPType, "PIXART", comfy.sd.CLIPType.STABLE_DIFFUSION))
            if "kolors" in clean_override or "chatglm" in clean_override:
                return getattr(comfy.sd.CLIPType, "KOLORS", getattr(comfy.sd.CLIPType, "CHATGLM3", comfy.sd.CLIPType.STABLE_DIFFUSION))

            return comfy.sd.CLIPType.STABLE_DIFFUSION

        resolved_key = family_key or _sniff_family_key(model_identifier)

        # Architecture-aware mapping from Single Source of Truth
        if "wan" in resolved_key:
            return getattr(comfy.sd.CLIPType, "WAN", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "hunyuan_video_15" in resolved_key:
            return getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO_15", getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO", comfy.sd.CLIPType.SD3))
        if "hunyuan_video" in resolved_key:
            return getattr(comfy.sd.CLIPType, "HUNYUAN_VIDEO", comfy.sd.CLIPType.SD3)
        if "ltx" in resolved_key:
            return getattr(comfy.sd.CLIPType, "LTXV", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "minimax" in resolved_key:
            return getattr(comfy.sd.CLIPType, "MINIMAX", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "kandinsky_6" in resolved_key or "kandinsky6" in resolved_key:
            return getattr(comfy.sd.CLIPType, "KANDINSKY6", getattr(comfy.sd.CLIPType, "KANDINSKY5", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION))))
        if "kandinsky" in resolved_key:
            return getattr(comfy.sd.CLIPType, "KANDINSKY5", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION)))
        if "cogvideo" in resolved_key:
            return getattr(comfy.sd.CLIPType, "COGVIDEOX", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "mochi" in resolved_key:
            return getattr(comfy.sd.CLIPType, "MOCHI", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "cosmos" in resolved_key:
            return getattr(comfy.sd.CLIPType, "COSMOS", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "z_image" in resolved_key:
            return getattr(comfy.sd.CLIPType, "LUMINA2", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "qwen" in resolved_key:
            return getattr(comfy.sd.CLIPType, "QWEN_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
        if "moss" in resolved_key:
            return getattr(comfy.sd.CLIPType, "MOSS_IMAGE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
        if "flux2" in resolved_key:
            return getattr(comfy.sd.CLIPType, "FLUX2", getattr(comfy.sd.CLIPType, "QWEN", comfy.sd.CLIPType.FLUX))
        if "ideogram" in resolved_key:
            return getattr(comfy.sd.CLIPType, "IDEOGRAM4", getattr(comfy.sd.CLIPType, "QWEN_IMAGE", comfy.sd.CLIPType.FLUX))
        if "newbie" in resolved_key:
            return getattr(comfy.sd.CLIPType, "NEWBIE", getattr(comfy.sd.CLIPType, "LUMINA2", comfy.sd.CLIPType.STABLE_DIFFUSION))
        if "flux3" in resolved_key:
            return getattr(comfy.sd.CLIPType, "FLUX3", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.FLUX))
        if resolved_key in ("ernie_image", "ernie_image_turbo") or "ernie" in resolved_key:
            ernie_ct = getattr(comfy.sd.CLIPType, "ERNIE_IMAGE", None)
            if ernie_ct is not None:
                return ernie_ct
            return getattr(comfy.sd.CLIPType, "ERNIE", getattr(comfy.sd.CLIPType, "FLUX2", comfy.sd.CLIPType.STABLE_DIFFUSION))
        if "anima" in resolved_key:
            return comfy.sd.CLIPType.STABLE_DIFFUSION
        if "krea" in resolved_key:
            return getattr(comfy.sd.CLIPType, "KREA2", getattr(comfy.sd.CLIPType, "KREA", comfy.sd.CLIPType.STABLE_DIFFUSION))
        if "chroma" in resolved_key:
            return getattr(comfy.sd.CLIPType, "CHROMA", comfy.sd.CLIPType.FLUX)
        if "flux" in resolved_key:
            return comfy.sd.CLIPType.FLUX
        if "sd3" in resolved_key:
            return comfy.sd.CLIPType.SD3
        if "sdxl" in resolved_key or "pony" in resolved_key or "illustrious" in resolved_key or "animatediff_sdxl" in resolved_key:
            return getattr(comfy.sd.CLIPType, "SDXL", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "sana" in resolved_key:
            return getattr(comfy.sd.CLIPType, "SANA", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "lumina" in resolved_key:
            return getattr(comfy.sd.CLIPType, "LUMINA2", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "hunyuan" in resolved_key:
            return getattr(comfy.sd.CLIPType, "HUNYUAN_DIT", comfy.sd.CLIPType.SD3)
        if "pixart" in resolved_key:
            return getattr(comfy.sd.CLIPType, "PIXART", comfy.sd.CLIPType.STABLE_DIFFUSION)
        if "auraflow" in resolved_key:
            return getattr(comfy.sd.CLIPType, "AURAFLOW", getattr(comfy.sd.CLIPType, "PIXART", comfy.sd.CLIPType.STABLE_DIFFUSION))
        if "kolors" in resolved_key:
            return getattr(comfy.sd.CLIPType, "KOLORS", getattr(comfy.sd.CLIPType, "CHATGLM3", comfy.sd.CLIPType.STABLE_DIFFUSION))

        return comfy.sd.CLIPType.STABLE_DIFFUSION

    def _build_telemetry_payload(
        self,
        clean_stem_name,
        clean_model_str,
        resolved_family_key,
        family_spec,
        sampling_defaults,
        runtime_overrides=None,
        sampler_memory=None,
        creator_sampler_seeded=False,
        performance=None,
        regional_sampling_defaults=None,
        regional_sampler_memory=None,
    ):
        rt_ov = dict(runtime_overrides) if isinstance(runtime_overrides, dict) else {}
        mem_dict = dict(sampler_memory) if isinstance(sampler_memory, dict) else {}
        reg_mem_dict = dict(regional_sampler_memory) if isinstance(regional_sampler_memory, dict) else {}
        reg_defs = (
            dict(regional_sampling_defaults)
            if isinstance(regional_sampling_defaults, dict)
            else dict(get_sampling_defaults(resolved_family_key, is_regional=True))
        )
        perf_dict = dict(performance) if isinstance(performance, dict) else {}
        return {
            "banner_text": clean_stem_name,
            "model_name": clean_model_str,
            "family_key": resolved_family_key,
            "display_name": family_spec.display_name,
            "conditioning_mode": family_spec.conditioning_mode,
            "encoder_topology": family_spec.encoder_topology,
            "prompt_dialect": family_spec.prompt_dialect,
            "prompt_weighting_supported": family_spec.prompt_weighting_supported,
            "target_lora_key": family_spec.target_lora_key,
            "latent_channels": family_spec.latent_channels,
            "latent_scale": family_spec.latent_scale,
            "latent_ndim": getattr(family_spec, "latent_ndim", 4),
            "spatial_compression": family_spec.spatial_compression,
            "sampling_patcher": getattr(family_spec, "sampling_patcher", None),
            "sampling_defaults": sampling_defaults,
            "regional_sampling_defaults": reg_defs,
            "regional_overrides": dict(getattr(family_spec, "regional_overrides", None) or {}),
            "sampler_memory": mem_dict,
            "regional_sampler_memory": reg_mem_dict,
            "creator_sampler_seeded": bool(creator_sampler_seeded),
            "seeded_sampler_memory": mem_dict if creator_sampler_seeded else None,
            "runtime_overrides": rt_ov,
            "v_prediction": bool(rt_ov.get("v_prediction", False)),
            "ztsnr": bool(rt_ov.get("ztsnr", False)),
            "ipadapter_spec": asdict(family_spec.ipadapter_spec),
            "controlnet_spec": asdict(family_spec.controlnet_spec),
            # Flat telemetry conveniences for immediate downstream node access
            "baseline_sampler": sampling_defaults.get("sampler", family_spec.baseline_sampler),
            "baseline_scheduler": sampling_defaults.get("scheduler", family_spec.baseline_scheduler),
            "baseline_cfg": sampling_defaults.get("cfg", family_spec.baseline_cfg),
            "baseline_steps": sampling_defaults.get("steps", family_spec.baseline_steps),
            "native_resolutions": list(family_spec.native_resolutions),
            "denoise_unmasked": family_spec.denoise_unmasked,
            "denoise_masked": family_spec.denoise_masked,
            "flowmatch_shift": family_spec.flowmatch_shift,
            "embedded_guidance": family_spec.embedded_guidance,
            "has_union_controlnet": family_spec.controlnet_spec.union_compatible,
            "union_controlnet_repo": family_spec.controlnet_spec.union_repo_url,
            "ipadapter_family": family_spec.ipadapter_spec.adapter_family,
            "ipadapter_supported": family_spec.ipadapter_spec.supported,
            "ipadapter_clip_vision": family_spec.ipadapter_spec.clip_vision_model,
            "performance": perf_dict,
            "sage_attention_enabled": bool(perf_dict.get("sage_attention_enabled", False)),
            "torch_compile_enabled": bool(perf_dict.get("torch_compile_enabled", False)),
            "ffn_chunking_enabled": bool(perf_dict.get("ffn_chunking_enabled", False)),
            "ffn_chunks": int(perf_dict.get("ffn_chunks", 8)),
        }

    def _load_external_clip_pipeline(
        self,
        clean_model_str: str,
        resolved_family_key: str,
        family_spec,
        clip_name1: str,
        clip_name2: str,
        clip_name3: str,
        clip_type_override: str,
        clip_device: str,
        sync_sidecar_fn=None,
    ):
        topo = str(getattr(family_spec, "encoder_topology", "single") or "single").lower()
        if topo == "triple":
            active_clip_inputs = [clip_name1, clip_name2, clip_name3]
        elif topo == "dual":
            active_clip_inputs = [clip_name1, clip_name2]
        else:
            active_clip_inputs = [clip_name1]

        clip_names = []
        clip_paths = []
        for raw_cname in active_clip_inputs:
            if raw_cname and raw_cname != "None":
                clean_c = raw_cname.replace("\\", "/").lstrip("/")
                p = folder_paths.get_full_path("clip", clean_c)
                if p and os.path.exists(p):
                    if callable(sync_sidecar_fn):
                        sync_sidecar_fn(p)
                    clip_names.append(clean_c)
                    clip_paths.append(p)

        if not clip_paths:
            return None
        if topo == "triple" and len(clip_paths) < 3:
            print(
                f"[SSG Model Omnibus] Warning: '{resolved_family_key}' requires 3 text encoders "
                f"(found {len(clip_paths)}: {clip_names}); aborting incomplete triple-CLIP load."
            )
            return None
        if topo == "dual" and len(clip_paths) < 2 and is_aux_clip_required(resolved_family_key):
            print(
                f"[SSG Model Omnibus] Warning: '{resolved_family_key}' requires 2 text encoders "
                f"(found {len(clip_paths)}: {clip_names}); aborting incomplete dual-CLIP load."
            )
            return None

        clip_type = self._infer_clip_type(clean_model_str, family_key=resolved_family_key, manual_override=clip_type_override)
        has_gguf_clip = any(n.lower().endswith(".gguf") for n in clip_names)

        if has_gguf_clip:
            clip_type_name = getattr(clip_type, "name", "stable_diffusion").lower()
            if len(clip_names) == 1 and "CLIPLoaderGGUF" in nodes.NODE_CLASS_MAPPINGS:
                return nodes.NODE_CLASS_MAPPINGS["CLIPLoaderGGUF"]().load_clip(
                    clip_name=clip_names[0], type=clip_type_name
                )[0]
            elif len(clip_names) == 2 and "DualCLIPLoaderGGUF" in nodes.NODE_CLASS_MAPPINGS:
                return nodes.NODE_CLASS_MAPPINGS["DualCLIPLoaderGGUF"]().load_clip(
                    clip_name1=clip_names[0], clip_name2=clip_names[1], type=clip_type_name
                )[0]
            elif len(clip_names) == 3 and "TripleCLIPLoaderGGUF" in nodes.NODE_CLASS_MAPPINGS:
                return nodes.NODE_CLASS_MAPPINGS["TripleCLIPLoaderGGUF"]().load_clip(
                    clip_name1=clip_names[0], clip_name2=clip_names[1], clip_name3=clip_names[2]
                )[0]
            raise RuntimeError(
                "[SSG Model Omnibus] GGUF text encoders require ComfyUI-GGUF (CLIPLoaderGGUF / DualCLIPLoaderGGUF / TripleCLIPLoaderGGUF)."
            )

        clip_options = {}
        if clip_device == "cpu":
            clip_options["device"] = "cpu"

        print(f"[SSG Model Omnibus] family={resolved_family_key} | clip_type={clip_type} | available={[e.name for e in comfy.sd.CLIPType if 'FLUX' in e.name]}")
        return comfy.sd.load_clip(
            ckpt_paths=clip_paths,
            embedding_directory=folder_paths.get_folder_paths("embeddings"),
            clip_type=clip_type,
            model_options=clip_options
        )

    def load_model_pipeline(self, target_socket="None", model_name="None", clip_name1="None",
                            clip_name2="None", vae_name="None", deck_config="{}", clip_name3="None",
                            audio_vae_name="None", **kwargs):
        cfg = {}
        try:
            cfg = json.loads(deck_config) if deck_config else {}
            if not isinstance(cfg, dict):
                cfg = {}
        except Exception:
            cfg = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)

        weight_dtype_override = cfg.get("weight_dtype", "default")
        clip_type_override = cfg.get("clip_type", "AUTO")
        clip_device = cfg.get("clip_device", "default")
        auto_fetch_civitai_meta = bool(cfg.get("auto_fetch_civitai_meta", True))
        auto_download_civitai_preview = bool(cfg.get("auto_download_civitai_preview", False))
        civitai_provider = str(cfg.get("civitai_provider") or "civitai").strip()

        synced_sidecar_paths = set()

        def _sync_asset_sidecar(asset_path):
            if not asset_path or not isinstance(asset_path, str):
                return
            norm_p = os.path.normcase(os.path.abspath(asset_path))
            if norm_p in synced_sidecar_paths or not os.path.isfile(asset_path):
                return
            synced_sidecar_paths.add(norm_p)
            ensure_civitai_sidecar_on_run(
                asset_path,
                auto_fetch_meta=auto_fetch_civitai_meta,
                auto_download_preview=auto_download_civitai_preview,
                provider=civitai_provider,
            )

        clean_model_str = model_name.strip()
        prefix, _, rel_path = clean_model_str.partition("/")
        if not rel_path:
            rel_path = prefix

        clean_stem_name = os.path.splitext(os.path.basename(rel_path))[0]

        # Strict resolution order when target_model is AUTO/empty:
        # 1. .safetensors binary JSON header -> 2. Sibling .metadata.json sidecar -> 3. Unified filename/folder sniff
        probe_path = _resolve_model_file_path(clean_model_str)
        _sync_asset_sidecar(probe_path)
        family_cfg = str(cfg.get("target_model") or "").strip()
        if family_cfg and family_cfg.lower() not in ("auto", "none", ""):
            resolved_family_key = family_cfg.lower()
        else:
            hint = str(cfg.get("sniffed_family_hint") or "").strip().lower()
            resolved_family_key = _resolve_family_with_priority(probe_path, clean_model_str, hint=hint)

        family_spec = get_model_family_spec(resolved_family_key)
        sampling_defaults = dict(get_sampling_defaults(resolved_family_key, is_regional=False))
        regional_sampling_defaults = dict(get_sampling_defaults(resolved_family_key, is_regional=True))
        perf_settings = _resolve_performance_settings(cfg, resolved_family_key, family_spec)
        runtime_overrides = _detect_runtime_overrides(probe_path, clean_model_str, resolved_family_key)
        if runtime_overrides:
            for target_defs in (sampling_defaults, regional_sampling_defaults):
                for ov_k in ("sampler", "scheduler", "steps", "steps_min", "steps_max", "cfg", "cfg_min", "cfg_max", "distilled_merge", "distilled_video"):
                    if ov_k in runtime_overrides:
                        target_defs[ov_k] = runtime_overrides[ov_k]
                if runtime_overrides.get("v_prediction"):
                    target_defs["v_prediction"] = True
                    target_defs["ztsnr"] = bool(runtime_overrides.get("ztsnr", True))

        # Auto-seed creator-recommended sampler settings from sibling sidecar on first load
        # (only when this model does NOT yet have a saved global sampler_memory entry in model_pairings.json)
        active_sampler_memory = get_existing_sampler_memory(clean_model_str, is_regional=False)
        active_regional_sampler_memory = get_existing_sampler_memory(clean_model_str, is_regional=True)
        creator_sampler_seeded = False
        creator_rec = {}
        if not active_sampler_memory and clean_model_str and clean_model_str != "None":
            sidecar_meta = _read_model_sidecar_metadata(probe_path) if probe_path else {}
            creator_rec = _extract_creator_sampler_recommendations(
                sidecar_meta, family_key=resolved_family_key, model_name=clean_model_str
            )
            if creator_rec:
                for ck in ("steps", "cfg", "sampler", "scheduler"):
                    if ck in creator_rec:
                        sampling_defaults[ck] = creator_rec[ck]

        # Enforce strict per-family sampling guardrails BEFORE seeding model_pairings.json or bus broadcast
        sampling_defaults = _enforce_family_sampling_guardrails(
            resolved_family_key, family_spec, sampling_defaults, model_name=clean_model_str
        )
        regional_sampling_defaults = _enforce_family_sampling_guardrails(
            resolved_family_key, family_spec, regional_sampling_defaults, model_name=clean_model_str
        )

        if lane != 99 and not active_sampler_memory and creator_rec and clean_model_str and clean_model_str != "None":
            spec_patcher = str(getattr(family_spec, "sampling_patcher", None) or "").strip().lower()
            raw_shift = getattr(family_spec, "flowmatch_shift", None)
            shift_val = float(raw_shift) if raw_shift is not None else 0.0
            is_flux_builtin = (spec_patcher == "flux" and (abs(shift_val - 1.0) <= 1e-4 or abs(shift_val - 1.15) <= 1e-4))
            should_enable_shift = bool(spec_patcher and shift_val > 0.0 and not is_flux_builtin)
            raw_emb = getattr(family_spec, "embedded_guidance", None)
            seeded_payload = {
                "steps": int(sampling_defaults.get("steps", family_spec.baseline_steps)),
                "cfg": float(sampling_defaults.get("cfg", family_spec.baseline_cfg)),
                "sampler_name": str(sampling_defaults.get("sampler", family_spec.baseline_sampler)),
                "scheduler": str(sampling_defaults.get("scheduler", family_spec.baseline_scheduler)),
                "flowmatch_shift": shift_val,
                "flowmatch_shift_enabled": should_enable_shift,
                "embedded_guidance": float(raw_emb) if raw_emb is not None else 0.0,
                "embedded_guidance_enabled": bool(raw_emb is not None),
                "seeded_from_sidecar": True,
                "seeded_fields": sorted(creator_rec.keys()),
            }
            was_seeded, persisted_mem = seed_sampler_memory_if_missing(clean_model_str, seeded_payload, is_regional=False)
            active_sampler_memory = persisted_mem
            creator_sampler_seeded = bool(was_seeded)
            if was_seeded:
                print(
                    f"[SSG Model Omnibus] Auto-seeded creator sampler settings for '{clean_model_str}' from sidecar: "
                    f"steps={seeded_payload['steps']}, cfg={seeded_payload['cfg']}, "
                    f"sampler={seeded_payload['sampler_name']}, scheduler={seeded_payload['scheduler']} "
                    f"(fields={seeded_payload['seeded_fields']})"
                )

        # Update persistent pairing memory latch upon execution pass
        if lane != 99 and prefix != "Checkpoints" and clean_model_str != "None":
            save_pairing_record(clean_model_str, clip_name1, clip_name2, vae_name, clip3=clip_name3, audio_vae=audio_vae_name)

        model_out = None
        clip_out = None
        vae_out = None
        audio_vae_out = None

        # Only force FP32 if explicitly required (FLUX.2 / MOSS runs cleanly in ComfyUI's native float16)
        force_vae_fp32 = False

        # ------------------------------------------------------------------
        # PATHWAY A: MONOLITHIC / PARTIAL CHECKPOINT INGESTION (Checkpoints/)
        # ------------------------------------------------------------------
        if prefix == "Checkpoints":
            ckpt_full_path = folder_paths.get_full_path("checkpoints", rel_path)
            if not ckpt_full_path or not os.path.exists(ckpt_full_path):
                raise FileNotFoundError(f"[SSG Model Omnibus] Checkpoint not found: {rel_path}")
            _sync_asset_sidecar(ckpt_full_path)

            try:
                out = comfy.sd.load_checkpoint_guess_config(
                    ckpt_full_path,
                    output_vae=True,
                    output_clip=True,
                    embedding_directory=folder_paths.get_folder_paths("embeddings")
                )
                model_out, clip_out, vae_out = out[:3]
            except Exception as ckpt_err:
                print(f"[SSG Model Omnibus] load_checkpoint_guess_config fallback to load_diffusion_model for '{rel_path}': {ckpt_err}")
                model_out = comfy.sd.load_diffusion_model(ckpt_full_path, model_options={})
                clip_out, vae_out = None, None

            # Treat empty ComfyUI CLIP/VAE wrapper objects (e.g. partial _noCLIP checkpoints where
            # cond_stage_model or first_stage_model is None) as missing so external auto-pairing fires.
            if not _is_valid_loaded_clip(clip_out):
                if clip_out is not None:
                    print(
                        f"[SSG Model Omnibus] Pathway A partial checkpoint '{rel_path}' returned empty CLIP wrapper "
                        "(cond_stage_model is None) -> treating embedded CLIP as missing."
                    )
                clip_out = None
            if not _is_valid_loaded_vae(vae_out):
                if vae_out is not None:
                    print(
                        f"[SSG Model Omnibus] Pathway A partial checkpoint '{rel_path}' returned empty VAE wrapper "
                        "(first_stage_model is None) -> treating embedded VAE as missing."
                    )
                vae_out = None

            # Auto-pair missing external CLIP(s) and/or VAE for partial checkpoints (_noCLIP, PixArt, etc.)
            if clip_out is None or vae_out is None:
                suggested_pairings = _suggest_pairings_from_matrix(resolved_family_key)
                if clip_out is None:
                    eff_c1 = clip_name1 if (clip_name1 and clip_name1 != "None") else suggested_pairings.get("clip_name1", "None")
                    eff_c2 = clip_name2 if (clip_name2 and clip_name2 != "None") else suggested_pairings.get("clip_name2", "None")
                    eff_c3 = clip_name3 if (clip_name3 and clip_name3 != "None") else suggested_pairings.get("clip_name3", "None")
                    if eff_c1 and eff_c1 != "None":
                        print(
                            f"[SSG Model Omnibus] Pathway A partial checkpoint '{rel_path}' missing embedded CLIP -> "
                            f"auto-loading external CLIP(s): [{eff_c1}, {eff_c2}, {eff_c3}] for '{resolved_family_key}'."
                        )
                        clip_out = self._load_external_clip_pipeline(
                            clean_model_str, resolved_family_key, family_spec,
                            eff_c1, eff_c2, eff_c3, clip_type_override, clip_device,
                            sync_sidecar_fn=_sync_asset_sidecar,
                        )
                if vae_out is None:
                    eff_vae = vae_name if (vae_name and vae_name != "None") else suggested_pairings.get("vae_name", "None")
                    if eff_vae and eff_vae != "None":
                        print(
                            f"[SSG Model Omnibus] Pathway A partial checkpoint '{rel_path}' missing embedded VAE -> "
                            f"auto-loading external VAE '{eff_vae}' for '{resolved_family_key}'."
                        )
                        vae_full_path = _resolve_vae_file_path(eff_vae)
                        _sync_asset_sidecar(vae_full_path)
                        vae_out = _safe_load_vae(eff_vae, force_fp32=force_vae_fp32)

            if force_vae_fp32 and vae_out is not None:
                try:
                    if hasattr(vae_out, "first_stage_model") and vae_out.first_stage_model is not None:
                        vae_out.first_stage_model.to(torch.float32)
                    if hasattr(vae_out, "vae_dtype"):
                        vae_out.vae_dtype = torch.float32
                except Exception as e:
                    print(f"[SSG Model Omnibus Warning] Could not enforce FP32 on checkpoint VAE: {e}")

            model_out = _apply_model_performance_overrides(model_out, perf_settings)

            # Broadcast comprehensive SSOT telemetry payload to downstream bus lane
            telemetry_payload = self._build_telemetry_payload(
                clean_stem_name, clean_model_str, resolved_family_key, family_spec, sampling_defaults,
                runtime_overrides=runtime_overrides,
                sampler_memory=active_sampler_memory,
                creator_sampler_seeded=creator_sampler_seeded,
                performance=perf_settings,
                regional_sampling_defaults=regional_sampling_defaults,
                regional_sampler_memory=active_regional_sampler_memory,
            )

            update_bus_lane(lane, "model", telemetry_payload)

            try:
                PromptServer.instance.send_sync("ssg_omnibus_model_loaded", telemetry_payload)
            except Exception:
                pass

            return (model_out, clip_out, vae_out, None)

        # ------------------------------------------------------------------
        # PATHWAY B: MODULAR INGESTION (Diffusion_Models/, GGUF/)
        # ------------------------------------------------------------------
        model_options = {}
        if weight_dtype_override and weight_dtype_override != "default":
            dtype_map = {
                "fp8_e4m3fn": torch.float8_e4m3fn,
                "fp8_e5m2": torch.float8_e5m2,
                "fp16": torch.float16,
                "bf16": torch.bfloat16,
            }
            if weight_dtype_override in dtype_map:
                model_options["dtype"] = dtype_map[weight_dtype_override]

        # 1. Resolve Diffusion / GGUF Model File (with All-in-One Monolithic Checkpoint Fallback)
        is_gguf_model = prefix == "GGUF" or rel_path.lower().endswith(".gguf")
        loaded_aio_clip = None
        loaded_aio_vae = None
        if is_gguf_model:
            gguf_cls = nodes.NODE_CLASS_MAPPINGS.get("UnetLoaderGGUF")
            if gguf_cls is None:
                raise RuntimeError(
                    f"[SSG Model Omnibus] GGUF model '{rel_path}' requires ComfyUI-GGUF (UnetLoaderGGUF) installed."
                )
            gguf_full = (
                (
                    folder_paths.get_full_path("unet_gguf", rel_path)
                    if "unet_gguf" in folder_paths.folder_names_and_paths
                    else None
                )
                or folder_paths.get_full_path("unet", rel_path)
                or folder_paths.get_full_path("diffusion_models", rel_path)
            )
            _sync_asset_sidecar(gguf_full)
            model_out = gguf_cls().load_unet(unet_name=rel_path)[0]
        else:
            diff_path = folder_paths.get_full_path("diffusion_models", rel_path)
            if not diff_path:
                diff_path = folder_paths.get_full_path("unet", rel_path)

            if diff_path and os.path.exists(diff_path):
                _sync_asset_sidecar(diff_path)
                diff_comps = _inspect_checkpoint_components(diff_path)
                has_aio_clip = bool(diff_comps and diff_comps[0])
                has_aio_vae = bool(diff_comps and diff_comps[1])
                if has_aio_clip and has_aio_vae:
                    print(f"[SSG Model Omnibus] Detected all-in-one monolithic checkpoint in modular folder: {rel_path}")
                    aio_out = comfy.sd.load_checkpoint_guess_config(
                        diff_path,
                        output_vae=True,
                        output_clip=True,
                        embedding_directory=folder_paths.get_folder_paths("embeddings")
                    )
                    model_out, loaded_aio_clip, loaded_aio_vae = aio_out[:3]
                    if not _is_valid_loaded_clip(loaded_aio_clip):
                        loaded_aio_clip = None
                    if not _is_valid_loaded_vae(loaded_aio_vae):
                        loaded_aio_vae = None
                elif has_aio_vae and (not vae_name or vae_name == "None"):
                    print(f"[SSG Model Omnibus] Detected embedded VAE inside modular diffusion checkpoint: {rel_path}")
                    try:
                        aio_out = comfy.sd.load_checkpoint_guess_config(
                            diff_path,
                            output_vae=True,
                            output_clip=False,
                            embedding_directory=folder_paths.get_folder_paths("embeddings")
                        )
                        model_out, _, loaded_aio_vae = aio_out[:3]
                        if not _is_valid_loaded_vae(loaded_aio_vae):
                            loaded_aio_vae = None
                    except Exception as aio_vae_err:
                        print(f"[SSG Model Omnibus] Embedded-VAE checkpoint load fallback for '{rel_path}': {aio_vae_err}")
                        model_out = comfy.sd.load_diffusion_model(diff_path, model_options=model_options)
                        loaded_aio_vae = None
                else:
                    try:
                        model_out = comfy.sd.load_diffusion_model(diff_path, model_options=model_options)
                    except RuntimeError as load_err:
                        if "could not detect model type" in str(load_err).lower():
                            compat_info = _inspect_model_compatibility(diff_path)
                            detail_reason = (
                                compat_info["reason"]
                                if compat_info and compat_info.get("reason")
                                else "Unrecognized checkpoint architecture or unsupported quantization/packaging layout."
                            )
                            raise RuntimeError(
                                f"[SSG Model Omnibus] '{rel_path}' could not be loaded by ComfyUI ({detail_reason})"
                            ) from load_err
                        raise
            else:
                if clean_model_str != "None":
                    print(f"[SSG Model Omnibus] Warning: Model file not resolved: {rel_path}")

        # 2. Resolve Text Encoders (Strictly gated by encoder_topology so dimmed slots never bleed)
        clip_out = self._load_external_clip_pipeline(
            clean_model_str, resolved_family_key, family_spec,
            clip_name1, clip_name2, clip_name3, clip_type_override, clip_device,
            sync_sidecar_fn=_sync_asset_sidecar,
        )
        if not _is_valid_loaded_clip(clip_out):
            clip_out = loaded_aio_clip if _is_valid_loaded_clip(loaded_aio_clip) else None

        # 3. Resolve Primary VAE (Enforcing FP32 when required, with AIO & Matrix fallback)
        if vae_name and vae_name != "None":
            clean_vae = vae_name.replace("\\", "/").lstrip("/")
            vae_full_path = _resolve_vae_file_path(clean_vae)
            _sync_asset_sidecar(vae_full_path)
            vae_out = _safe_load_vae(vae_name, force_fp32=force_vae_fp32)
        elif _is_valid_loaded_vae(loaded_aio_vae):
            vae_out = loaded_aio_vae

        if not _is_valid_loaded_vae(vae_out):
            sugg_vae = _suggest_pairings_from_matrix(resolved_family_key).get("vae_name", "None")
            if sugg_vae and sugg_vae != "None":
                print(
                    f"[SSG Model Omnibus] Pathway B '{rel_path}' missing valid VAE -> "
                    f"auto-loading external VAE '{sugg_vae}' for '{resolved_family_key}'."
                )
                vae_full_path = _resolve_vae_file_path(sugg_vae)
                _sync_asset_sidecar(vae_full_path)
                vae_out = _safe_load_vae(sugg_vae, force_fp32=force_vae_fp32)
            else:
                vae_out = None

        # 3b. Resolve Audio VAE (LTX-2.3 / LTX-2.5 / MiniMax H3 / Kandinsky 6.0)
        if audio_vae_name and audio_vae_name != "None":
            clean_avae_probe = audio_vae_name.replace("\\", "/").lstrip("/")
            avae_full_path = folder_paths.get_full_path("vae", clean_avae_probe) or folder_paths.get_full_path("vae", os.path.basename(clean_avae_probe))
            _sync_asset_sidecar(avae_full_path)
            if "ltx" in resolved_family_key and "LTXVAudioVAELoader" in nodes.NODE_CLASS_MAPPINGS:
                clean_avae = audio_vae_name.replace("\\", "/").lstrip("/")
                try:
                    avae_cls = nodes.NODE_CLASS_MAPPINGS["LTXVAudioVAELoader"]
                    avae_fn = getattr(avae_cls, getattr(avae_cls, "FUNCTION", "execute"))
                    res = avae_fn(ckpt_name=clean_avae)
                    audio_vae_out = res.result[0] if hasattr(res, "result") else res[0]
                except Exception as e:
                    print(f"[SSG Model Omnibus] LTXVAudioVAELoader fallback for {clean_avae}: {e}")
                    audio_vae_out = _safe_load_vae(audio_vae_name, force_fp32=False)
            else:
                audio_vae_out = _safe_load_vae(audio_vae_name, force_fp32=False)

        model_out = _apply_model_performance_overrides(model_out, perf_settings)

        # Broadcast comprehensive SSOT telemetry payload to downstream bus lane
        telemetry_payload = self._build_telemetry_payload(
            clean_stem_name, clean_model_str, resolved_family_key, family_spec, sampling_defaults,
            runtime_overrides=runtime_overrides,
            sampler_memory=active_sampler_memory,
            creator_sampler_seeded=creator_sampler_seeded,
            performance=perf_settings,
            regional_sampling_defaults=regional_sampling_defaults,
            regional_sampler_memory=active_regional_sampler_memory,
        )

        update_bus_lane(lane, "model", telemetry_payload)

        try:
            PromptServer.instance.send_sync("ssg_omnibus_model_loaded", telemetry_payload)
        except Exception:
            pass

        return (model_out, clip_out, vae_out, audio_vae_out)

# ==========================================================================
# 5. NODE REGISTRATION MAPPINGS
# ==========================================================================

NODE_CLASS_MAPPINGS = {
    "SSGModelOmnibus": SSGModelOmnibus
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGModelOmnibus": "SSG Model Omnibus"
}
