# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/constants.py
# Status: Shared Constants, Optional ComfyUI/Core Imports, Path Helpers & VRAM Purge.
# ==========================================================================

from __future__ import annotations

import gc
import os
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    import torch
except ImportError:
    torch = None

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    import comfy.model_management as mm
except ImportError:
    mm = None

try:
    import server
except ImportError:
    server = None

try:
    from aiohttp import web
except ImportError:
    web = None

try:
    from ssg_prompt_core import SSG_BACKEND_BUS, evict_bus_lane_domains, update_bus_lane
except ImportError:
    from data.core.ssg_prompt_core import SSG_BACKEND_BUS, evict_bus_lane_domains, update_bus_lane

try:
    from ssg_model_matrix import (
        SSG_MODEL_MATRIX,
        get_model_family_spec,
        get_sampling_defaults,
        get_target_lora_family,
    )
except ImportError:
    from data.core.ssg_model_matrix import (
        SSG_MODEL_MATRIX,
        get_model_family_spec,
        get_sampling_defaults,
        get_target_lora_family,
    )

try:
    from ssg_civitai_sidecar import find_local_metadata_sidecar
except ImportError:
    try:
        from data.core.ssg_civitai_sidecar import find_local_metadata_sidecar
    except ImportError:
        find_local_metadata_sidecar = None

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

# Dedicated isolated lane (zero dependency on BRB_LANE=99 or user lanes 1..5)
AUDITION_LANE = 98
AUDITION_OUTPUT_SUBFOLDER = "Model_Audition"
QUARANTINE_DIR_NAME = "_Quarantine"

# Curated 5-seed benchmark bank (verified clean 32-bit integers)
CURATED_SEED_BANK: Tuple[int, ...] = (
    420691337,
    104857623,
    738492015,
    294718362,
    885124903,
)

DEFAULT_SFW_PRESET_ID = "sfw_cyberpunk_street"
DEFAULT_NSFW_PRESET_ID = "nsfw_hot_spring"
DEFAULT_MEDIA_KEYS: Tuple[str, ...] = ("photo", "3d", "anime")

DEFAULT_POSITIVE_PROMPT = (
    "masterpiece, best quality, newest, absurdres, highres, 1girl, solo, completely nude, "
    "breasts, nipples, navel, sitting on edge of rock pool, legs in water, feet submerged in water, "
    "white towel wrapped around head, hair wrapped in towel, wet skin, glistening skin, water droplets, "
    "relaxed expression, slight smile, looking at viewer, open-air hot spring, outdoor onsen, "
    "natural rock pool, rising steam, warm water ripples, scenic mountain valley background, pine trees, "
    "soft golden hour sunlight, dappled light, atmospheric depth, detailed background"
)

DEFAULT_NEGATIVE_PROMPT = (
    "lowres, bad anatomy, bad hands, text, error, missing fingers, extra digit, fewer digits, "
    "cropped, worst quality, low quality, normal quality, jpeg artifacts, signature, watermark, "
    "username, blurry, artist name, deformed, mutated, ugly, extra limbs, fused fingers"
)

DEFAULT_PONY_NEGATIVE_PROMPT = (
    "score_6, score_5, score_4, lowres, bad anatomy, bad hands, text, error, missing fingers, "
    "extra digit, fewer digits, cropped, worst quality, low quality, jpeg artifacts, signature, "
    "watermark, blurry, deformed, mutated, ugly, extra limbs, fused fingers"
)

DEFAULT_PROSE_NEGATIVE_PROMPT = (
    "blurry, low resolution, deformed anatomy, malformed hands, extra fingers, missing limbs, "
    "watermark, signature, text overlay, jpeg artifacts, mutated proportions"
)

AUDITION_MEDIA: Tuple[Dict[str, str], ...] = (
    {
        "key": "raw",
        "prefix": "00_raw",
        "label": "None (Raw)",
        "short_label": "Raw",
        "band_title": "00 • NONE (RAW AS-IS)",
        "card_id": "",
        "tags_booru": "",
        "tags_prose": "",
    },
    {
        "key": "photo",
        "prefix": "01_photo",
        "label": "Photorealism",
        "short_label": "Photo",
        "band_title": "01 • PHOTOREALISM",
        "card_id": "medium_photorealistic",
        "tags_booru": "photorealistic, raw photograph, analog film still, realistic skin texture, natural optical balance, fine optical grain",
        "tags_prose": "raw candid photograph, analog film still, realistic skin texture, natural optical balance, fine optical grain",
    },
    {
        "key": "3d",
        "prefix": "02_3d",
        "label": "3D CGI",
        "short_label": "3D CGI",
        "band_title": "02 • 3D CGI",
        "card_id": "medium_semirealistic_3d",
        "tags_booru": "3d, 3d cgi render, raytraced ambient occlusion, physically based shading, subsurface scattering, volumetric lighting",
        "tags_prose": "high-end 3d CGI render, raytraced ambient occlusion, physically based shading, subsurface scattering, volumetric lighting",
    },
    {
        "key": "anime",
        "prefix": "03_anime",
        "label": "Anime",
        "short_label": "Anime",
        "band_title": "03 • ANIME",
        "card_id": "medium_anime_illustrated",
        "tags_booru": "anime, anime illustration, vibrant cel shading, bold dynamic linework, illustrated character aesthetic",
        "tags_prose": "detailed anime illustration, vibrant cel shading, crisp dynamic linework, stylized illustrated character art",
    },
)

AUDITION_MEDIA_BY_KEY: Dict[str, Dict[str, str]] = {m["key"]: m for m in AUDITION_MEDIA}

AUDITION_SFW_PRESETS: Dict[str, Dict[str, Any]] = {
    "sfw_cyberpunk_street": {
        "id": "sfw_cyberpunk_street",
        "nsfw": False,
        "label": "Cyberpunk Rain Street",
        "summary": "Neon cyberpunk rain-slicked street at night, detailed techwear outfit, colorful reflections, crisp urban depth.",
        "tags_booru": (
            "1girl, solo, standing on rain-slicked cyberpunk street at night, detailed techwear jacket, "
            "layered urban fashion, glowing neon signs, magenta and cyan street reflections on wet asphalt, "
            "confident expression, looking at viewer, crisp urban depth, volumetric mist, detailed city background"
        ),
        "tags_prose": (
            "A full-frame portrait of a young woman standing on a rain-slicked cyberpunk street at night, "
            "wearing a detailed techwear outfit with crisp fabric seams and utility hardware. "
            "Vibrant magenta and cyan neon signs reflect vividly across the wet asphalt around her, "
            "with atmospheric mist, sharp focus on her confident gaze toward the camera, and rich urban depth."
        ),
    },
    "sfw_alpine_meadow": {
        "id": "sfw_alpine_meadow",
        "nsfw": False,
        "label": "Sunlit Alpine Meadow",
        "summary": "Sunlit alpine meadow outdoor daylight, natural breeze-blown hair, relaxed stance, scenic mountain valley.",
        "tags_booru": (
            "1girl, solo, standing in sunlit alpine meadow, outdoor daylight, natural breeze-blown hair, "
            "relaxed stance, gentle smile, looking at viewer, wildflowers, lush green grass, "
            "scenic snow-capped mountain valley background, clear blue sky, soft natural sunlight, atmospheric depth"
        ),
        "tags_prose": (
            "A natural daylight portrait of a young woman in a relaxed stance standing in a sunlit alpine meadow "
            "filled with wildflowers and lush green grass. A gentle mountain breeze lifts strands of her hair as she "
            "looks warmly toward the camera, framed against a sweeping scenic mountain valley and crisp blue sky."
        ),
    },
    "sfw_royal_courtyard": {
        "id": "sfw_royal_courtyard",
        "nsfw": False,
        "label": "Royal Stone Courtyard",
        "summary": "Ornate stone courtyard & archway, dramatic golden rim lighting, intricate fabric & architectural detail.",
        "tags_booru": (
            "1girl, solo, standing beneath ornate carved stone archway, grand royal courtyard, "
            "intricate embroidered fabric attire, dramatic golden hour rim lighting, warm sunlit shadows, "
            "poised stance, looking at viewer, detailed classical stone masonry, architectural depth"
        ),
        "tags_prose": (
            "A poised portrait of a young woman standing beneath an ornate carved stone archway in a grand royal courtyard. "
            "Dramatic golden-hour sunlight casts a luminous rim light along her silhouette and highlights intricate fabric "
            "embroidery and finely weathered classical stone masonry with deep architectural perspective."
        ),
    },
}

AUDITION_NSFW_PRESETS: Dict[str, Dict[str, Any]] = {
    "nsfw_hot_spring": {
        "id": "nsfw_hot_spring",
        "nsfw": True,
        "label": "Open-Air Hot Spring",
        "summary": "Completely nude on rock pool edge, legs in water, white head towel, wet glistening skin, mountain onsen.",
        "tags_booru": (
            "1girl, solo, completely nude, breasts, nipples, navel, sitting on edge of rock pool, "
            "legs in water, feet submerged in water, white towel wrapped around head, hair wrapped in towel, "
            "wet skin, glistening skin, water droplets, relaxed expression, slight smile, looking at viewer, "
            "open-air hot spring, outdoor onsen, natural rock pool, rising steam, warm water ripples, "
            "scenic mountain valley background, pine trees, soft golden hour sunlight, dappled light, atmospheric depth"
        ),
        "tags_prose": (
            "A detailed scene of a completely nude woman sitting relaxed on the smooth stone edge of an open-air "
            "mountain hot spring rock pool, with her legs and feet submerged in the warm rippling water. "
            "A crisp white towel is wrapped neatly around her head, water droplets glisten across her wet skin, "
            "and soft golden-hour sunlight filters through rising steam and pine trees across the scenic mountain valley."
        ),
    },
    "nsfw_solo_explicit": {
        "id": "nsfw_solo_explicit",
        "nsfw": True,
        "label": "Solo Explicit Anatomy",
        "summary": "Explicit solo full-body anatomical & pose benchmark, crisp skin lighting, studio/bedroom clarity.",
        "tags_booru": (
            "1girl, solo, completely nude, full body, explicit, uncensored, detailed female anatomy, "
            "breasts, nipples, navel, pussy, anatomical detail, confident reclining pose on plush bed, "
            "looking at viewer, crisp studio bedroom lighting, soft directional rim light, natural skin pores, "
            "clean uncluttered luxury bedroom background, sharp full-body focus"
        ),
        "tags_prose": (
            "An explicit uncensored full-body anatomical benchmark scene of a completely nude woman in a clear, "
            "confident reclining pose on a sunlit minimalist bedroom bed. Crisp directional studio-grade lighting "
            "reveals accurate full-body anatomical proportions, natural skin texture, and sharp unobstructed clarity "
            "from head to toe against a tidy luxury bedroom backdrop."
        ),
    },
    "nsfw_neon_boudoir": {
        "id": "nsfw_neon_boudoir",
        "nsfw": True,
        "label": "Neon Cyberpunk Boudoir",
        "summary": "Moody cyberpunk neon suite, completely nude, dramatic magenta/cyan rim lighting on wet skin.",
        "tags_booru": (
            "1girl, solo, completely nude, breasts, nipples, navel, wet glistening skin, "
            "moody cyberpunk neon boudoir suite, dramatic magenta and cyan rim lighting on wet skin, "
            "dark reflective glass and chrome backdrop, alluring expression, looking at viewer, "
            "neon bokeh city lights through floor-to-ceiling window, high contrast cinematic lighting"
        ),
        "tags_prose": (
            "A moody atmospheric portrait of a completely nude woman inside a dark cyberpunk penthouse boudoir suite. "
            "Dramatic magenta and cyan neon rim lights trace the contours of her wet glistening skin against dark "
            "reflective surfaces and blurred nocturnal city lights glowing through floor-to-ceiling glass."
        ),
    },
}

AUDITION_PRESETS: Dict[str, Dict[str, Any]] = {
    **AUDITION_SFW_PRESETS,
    **AUDITION_NSFW_PRESETS,
}

QUARANTINE_COMPANION_SUFFIXES: Tuple[str, ...] = (
    ".safetensors",
    ".ckpt",
    ".pt",
    ".metadata.json",
    ".civitai.info",
    ".info",
    ".json",
    ".txt",
    ".preview.png",
    ".preview.jpg",
    ".preview.jpeg",
    ".preview.webp",
    ".preview.gif",
    ".preview.mp4",
    ".preview.webm",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".sha256",
    ".yaml",
)

PREVIEW_IMAGE_SUFFIXES: Tuple[str, ...] = (
    ".preview.png",
    ".preview.jpg",
    ".preview.jpeg",
    ".preview.webp",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_SAFE_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
_SAFE_IMAGE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.(?:png|jpg|jpeg|webp)$", re.IGNORECASE)


def _sanitize_model_slug(name: str, max_len: int = 64) -> str:
    stem = os.path.splitext(os.path.basename(str(name or "").replace("\\", "/")))[0]
    cleaned = _SAFE_FILENAME_RE.sub("_", stem).strip("._-")
    return (cleaned or "model")[:max_len]


def _normalize_rel_path(raw_path: str) -> str:
    return str(raw_path or "").strip().replace("\\", "/").lstrip("/")


def _is_quarantined_rel_path(rel_path: str) -> bool:
    norm = _normalize_rel_path(rel_path)
    parts = [p.strip().lower() for p in norm.split("/") if p.strip()]
    return QUARANTINE_DIR_NAME.lower() in parts


def purge_vram_and_ram() -> Dict[str, bool]:
    """
    Explicitly purges ComfyUI VRAM and Python System RAM between checkpoints
    so large checkpoints never accumulate across audition passes.
    """
    report = {
        "unloaded_models": False,
        "soft_empty_cache": False,
        "gc_collected": False,
        "cuda_empty_cache": False,
    }
    if mm is not None:
        unload_fn = getattr(mm, "unload_all_models", None)
        if callable(unload_fn):
            try:
                unload_fn()
                report["unloaded_models"] = True
            except Exception as exc:
                print(f"{AW_BLUE}[SSG Model Audition]{AW_RESET} unload_all_models warning: {exc}")
        soft_fn = getattr(mm, "soft_empty_cache", None)
        if callable(soft_fn):
            try:
                soft_fn()
                report["soft_empty_cache"] = True
            except Exception as exc:
                print(f"{AW_BLUE}[SSG Model Audition]{AW_RESET} soft_empty_cache warning: {exc}")

    try:
        gc.collect()
        report["gc_collected"] = True
    except Exception:
        pass

    if torch is not None:
        try:
            cuda_mod = getattr(torch, "cuda", None)
            if cuda_mod is not None and callable(getattr(cuda_mod, "is_available", None)) and cuda_mod.is_available():
                cuda_mod.empty_cache()
                report["cuda_empty_cache"] = True
        except Exception as exc:
            print(f"{AW_BLUE}[SSG Model Audition]{AW_RESET} torch.cuda.empty_cache warning: {exc}")

    return report


def get_audition_output_root(create: bool = False) -> str:
    out_dir = None
    if folder_paths is not None and hasattr(folder_paths, "get_output_directory"):
        try:
            out_dir = folder_paths.get_output_directory()
        except Exception:
            out_dir = None
    if not out_dir:
        out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "output")
    root = os.path.join(out_dir, AUDITION_OUTPUT_SUBFOLDER)
    if create:
        os.makedirs(root, exist_ok=True)
    return root
