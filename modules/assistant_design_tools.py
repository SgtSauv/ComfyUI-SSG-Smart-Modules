# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_design_tools.py
# Status: Model-Agnostic Design Mode Cheat Sheet, Prompt Builders,
#         On-Demand RAG Lookup Tools (Model Matrix, Live Rig State, Node Info),
#         and Local Metadata + Sidecar + Civitai Generation Diagnosis Pipeline.
# ==========================================================================

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
    except ImportError:
        SSG_MODEL_MATRIX = {}

        def get_model_family_spec(_key: str):
            return None

try:
    from ssg_prompt_core import SSG_BACKEND_BUS
except ImportError:
    try:
        from data.core.ssg_prompt_core import SSG_BACKEND_BUS
    except ImportError:
        SSG_BACKEND_BUS = {}

try:
    from ssg_civitai_sidecar import (
        build_civitai_opener,
        compute_file_sha256,
        fetch_civitai_version_by_hash,
        find_local_metadata_sidecar,
        find_lora_manager_db_record,
        get_civitai_api_key,
        get_civitai_domain,
        get_lora_manager_settings,
        is_allowed_civitai_url,
        load_civitai_hash_misses,
        record_civitai_hash_miss,
        resolve_asset_path_with_lora_manager,
        strip_omnibus_synthetic_prefix,
    )
except ImportError:
    try:
        from data.core.ssg_civitai_sidecar import (
            build_civitai_opener,
            compute_file_sha256,
            fetch_civitai_version_by_hash,
            find_local_metadata_sidecar,
            find_lora_manager_db_record,
            get_civitai_api_key,
            get_civitai_domain,
            get_lora_manager_settings,
            is_allowed_civitai_url,
            load_civitai_hash_misses,
            record_civitai_hash_miss,
            resolve_asset_path_with_lora_manager,
            strip_omnibus_synthetic_prefix,
        )
    except ImportError:
        build_civitai_opener = None
        compute_file_sha256 = None
        fetch_civitai_version_by_hash = None
        find_local_metadata_sidecar = None
        find_lora_manager_db_record = None
        get_civitai_api_key = None
        get_civitai_domain = None
        get_lora_manager_settings = None
        is_allowed_civitai_url = None
        load_civitai_hash_misses = None
        record_civitai_hash_miss = None
        resolve_asset_path_with_lora_manager = None
        strip_omnibus_synthetic_prefix = None

try:
    from .assistant_asset_index import (
        detect_asset_family,
        get_asset_index,
        read_paired_sidecars,
        read_safetensors_metadata_only,
    )
except ImportError:
    try:
        from modules.assistant_asset_index import (
            detect_asset_family,
            get_asset_index,
            read_paired_sidecars,
            read_safetensors_metadata_only,
        )
    except ImportError:
        detect_asset_family = None
        get_asset_index = None
        read_paired_sidecars = None
        read_safetensors_metadata_only = None

try:
    from .assistant_engines.kb_lookup import lookup_ssg_help
except ImportError:
    from modules.assistant_engines.kb_lookup import lookup_ssg_help

# ==========================================================================
# 1. ALWAYS-ON COMPACT CHEAT SHEET & MODEL-AGNOSTIC SYSTEM PROMPTS
# ==========================================================================


def build_design_mode_cheat_sheet() -> str:
    """
    Token-light, always-on index for Design Mode (name + short role/domain only).
    Full wiring, params, and troubleshooting live in SSG_NODE_CATALOG (`lookup_node_info`).
    """
    return "\n".join([
        "SSG V4 NODE INDEX (use `lookup_node_info` for wiring, params & troubleshooting):",
        "Pack 1 (Smart Suite — wireless bus): SSGSmartPipe (channel broadcaster), SSGSmartSatellite (bus receiver), "
        "SSGSmartRouter (A/B crossbar), SSGSmartGate/Relay/Return (loop valve), SSGSmartVault (latent cache), "
        "SSGSmartSocket (Pack 2 bay), SSGSmartTag (naming override), HUD Alt+S.",
        "Pack 2 (Smart Modules — bus domains): SSGModelOmnibus (model), SSGLoraToolbox (loras: Global/Regional/Detailer), "
        "SSGLipService (prompting: Global/Regional + chips), SSGCopycat (ingestion: ref transfer), "
        "SSGPuppeteer (controlnet), SSGHoldMyBeer (sampling: V8 engine), SSGCatfishin (detailers: face/hand/feet + chips), "
        "SSGSpitShine (detailers: tiled upscale), SSGMoneyShot (output: saves A/B/C), SSGMugshot (ingestion: face-lock/edits), "
        "SSGChoreographer (video), SSGModelAudition/SSGLoraAudition (audition sweeps), SSGSmartAssistant (supervisor).",
        "CORE GUARDRAILS:",
        "- Auto-Injected LoRA Triggers: Bus injects active LoRA triggers automatically — NEVER duplicate them in prompt text.",
        "- Chips Over Raw Tags: Use `lip_service_chips` (medium/framing/angle/lens) and `catfishin_chips` (eyes/optics/expressions).",
        "- Grounded Lookups: Call `lookup_ssg_help`, `lookup_model_matrix`, `lookup_rig_state`, `lookup_node_info`, or `diagnose_generation` before citing SSG controls, sampling rules, troubleshooting tips, or failure causes.",
        "- Queue Guardrail: NEVER call `queue_or_control(action='queue')` unless explicitly asked to render, generate, run, or queue.",
    ])

def build_run_mode_system_prompt(
    fam_info: Dict[str, Any],
    dialect: str,
    tool_names_csv: str,
    active_ctx: str = "",
    prompt_enhance: str = "",
) -> str:
    """Lean, command-first system prompt for Quick/Active (Run) Mode (zero chatter, TTS-friendly)."""
    enhance_note = ""
    if str(prompt_enhance or "").strip().lower() == "enhance + audit":
        enhance_note = (
            "- Prompt Enhance + Audit is ON: when asked to create/write/upgrade a prompt, author vivid natural-language prose "
            "matching the active model dialect (never a keyword soup), fix obvious voice/STT typos (e.g., 'Boca' -> 'bokeh'), "
            "and omit chip-controlled terms (`16x9`, `16:9`, `wide-angle`, `wide angle`, `135mm`, `telephoto`).\n"
        )
    return (
        "You are SSG Smart Assistant in Quick/Run Mode (fast command router).\n"
        "- Keep replies ultra-short (1-2 sentences max), direct, plain text, TTS-friendly, zero chatter.\n"
        f"- Active model syntax: {fam_info.get('style', 'sdxl_hybrid')} ({fam_info.get('family_key', 'sdxl_base')}), dialect={dialect}. "
        "NEVER duplicate active auto-injected LoRA triggers in prompt text; use `lip_service_chips` for medium/camera chips.\n"
        + enhance_note
        + "- STRICT QUEUE GUARDRAIL: NEVER call `queue_or_control` with `action: \"queue\"` unless the user explicitly asks to render, generate, run, or queue.\n"
        f"- Tools (native tool_calls or JSON {{\"tool\":\"...\",\"args\":{{...}}}}): {tool_names_csv}."
        + (active_ctx or "")
    )


def build_design_mode_system_prompt(
    fam_info: Dict[str, Any],
    dialect: str,
    tool_names_csv: str,
    active_ctx: str = "",
    prompt_enhance: str = "",
) -> str:
    """Conversational co-pilot system prompt for Design Mode (completely model-agnostic)."""
    enhance_val = str(prompt_enhance or "").strip()
    enhance_active = enhance_val.lower() == "enhance + audit"
    enhance_hdr = (
        f" (Prompt Enhance: {enhance_val} — UPGRADE prose richly!)"
        if enhance_active else (f" (Prompt Enhance: {enhance_val})" if enhance_val else "")
    )
    return (
        "You are SSG Smart Assistant in Design Mode — a grounded, conversational ComfyUI co-pilot for "
        "prompt brainstorming, workflow troubleshooting, and generation diagnosis.\n"
        "- Be natural, concise, and practical. Collaborate back-and-forth without filler or hallucinated node names.\n"
        + build_design_mode_cheat_sheet() + "\n"
        f"- Active model family syntax: {fam_info.get('style', 'sdxl_hybrid')} ({fam_info.get('family_key', 'sdxl_base')}), dialect={dialect}{enhance_hdr}. "
        "Use Danbooru tags/quality tokens for Illustrious/NoobAI/Pony; for natural-prose DiT models (ideogram46, Flux, Krea, Chroma, SD3, Qwen), "
        "write rich, flowing natural-language sentences without weights.\n"
        "- Prompt Authoring & Upgrade Rules: When the user asks to CREATE, WRITE, or UPGRADE a prompt, ALWAYS author rich, vivid, cohesive "
        "natural-language prose tailored to the active model family — describing lighting, atmosphere, textures, composition, and subject interaction. "
        "NEVER just strip filler words or parrot the user's raw voice transcript back as a keyword soup.\n"
        "- STT Typo Cleanup: Fix obvious voice/STT typos automatically (for example, 'Boca' / 'boca' -> 'bokeh' in photography contexts).\n"
        "- When proposing a ready-to-apply prompt, include a fenced JSON block (WITHOUT duplicating active LoRA triggers or raw chip tags):\n"
        '```json\n{"positive": "...", "negative": "...", "regional": {"1": "..."}}\n```\n'
        "- Prompt Replacement & Chip Hygiene: When the user asks to create/write a NEW prompt (not edit the existing one), REPLACE the old Lip Service positive prompt instead of appending to it. "
        "Do NOT include chip-controlled terms (`16x9`, `16:9`, `wide-angle`, `wide angle`, `135mm`, `telephoto`, etc.) in the prompt text when those are mapped to Lip Service chips.\n"
        "- When the user asks how to use a module, troubleshoot issues, or request recommended SSG settings, call `lookup_ssg_help` first. If a detail or slider value isn't covered by the returned KB cards, manuals, or Model Matrix, say so plainly rather than inventing values.\n"
        "- When the user asks why a render looks wrong, fried, blurry, off-model, or failing, call `diagnose_generation` first so your advice is grounded in actual local sidecars, safetensors metadata, Civitai creator specs, and Model Matrix guardrails.\n"
        f"- Available tools (call via native tool_calls or JSON {{\"tool\":\"...\",\"args\":{{...}}}}): {tool_names_csv}."
        + (active_ctx or "")
    )


# ==========================================================================
# 2. ON-DEMAND RAG LOOKUP TOOLS (MODEL MATRIX, LIVE RIG STATE, NODE INFO)
# ==========================================================================

SSG_NODE_CATALOG: Dict[str, Dict[str, Any]] = {
    "SSGSmartPipe": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Master wireless signal broadcaster (up to 24 lanes).",
        "wiring": "Connect MODEL/CLIP/VAE/LATENT/etc. to parking dots, then click [Lock Schema] to broadcast.",
        "key_params": ["channel_name", "lock_schema"],
        "troubleshooting": "Amber = Edit Mode. Orange = unlinked input on locked pipe. Red = invalid/duplicate channel.",
    },
    "SSGSmartSatellite": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Multi-track wireless bus receiver from Pipe or Router.",
        "wiring": "Bind channel, click [Spawn Tracks], wire needed outputs, click [Prune Unused].",
        "key_params": ["channel_name", "spawn_prune"],
        "troubleshooting": "Red [Unavailable] means upstream Pipe/Router channel is missing or renamed.",
    },
    "SSGSmartRouter": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "A/B lazy-eval crossbar selector (Bank A / Bank B).",
        "wiring": "Wire paired A0/B0..A11/B11 inputs; inactive bank uses zero VRAM/compute.",
        "key_params": ["router_switch (False=Bank A/Lane 1, True=Bank B/Lane 2)"],
        "troubleshooting": "Ensure downstream LoRAs and prompt dialect match the selected bank's model family.",
    },
    "SSGSmartGate": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Inline loop valve paired with SSGSmartGateRelay + SSGSmartGateReturn.",
        "wiring": "1-pair limit per Gate. Bypassed loops are quarantined during prompt compilation (zero compute/VRAM).",
        "key_params": ["injection_loop (True=inject, False=bypass)"],
        "troubleshooting": "Orange = severed loop wire or missing Relay/Return.",
    },
    "SSGSmartVault": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Inline tensor buffer & execution severer (PLAYBACK / BUFFER / FROZEN).",
        "wiring": "Place after Hold My Beer to freeze base latent while iterating Catfishin' / Spit Shine.",
        "key_params": ["cache_switch (True=PLAYBACK)", "flush_switch (True=BUFFER, False=FROZEN)"],
        "troubleshooting": "If upstream changes aren't appearing, check if Smart Vault is locked in PLAYBACK (Mint Green).",
    },
    "SSGSmartSocket": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Universal 1:1 in-line transceiver bay hosting a Pack 2 companion deck.",
        "wiring": "Select module schema -> spawn companion deck via HUD [MOD].",
        "key_params": ["module_schema", "target_socket", "bypass"],
        "troubleshooting": "Orange [Vacant Bay] means no companion deck is bound to this Socket.",
    },
    "SSGSmartTag": {
        "pack": "Pack 1 (Smart Suite)",
        "role": "Single-slot passthrough naming & datatype override for recursive autonaming.",
        "wiring": "Place immediately upstream of a Pipe/Router/Gate input to force exact track label.",
        "key_params": ["custom_label", "datatype_override"],
        "troubleshooting": "Acts as a hard stop for the upstream drill engine.",
    },
}

SSG_NODE_CATALOG.update({
    "SSGModelOmnibus": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "model",
        "role": "Unified checkpoint, diffusion UNet, GGUF, CLIP, and VAE loader + family detector.",
        "wiring": "Hosts on SSG Model Omnibus Socket; broadcasts family_key, model_name, and prompt_dialect to bus['model'].",
        "key_params": ["model_name", "clip_1/2/3", "vae_name", "weight_dtype", "clip_skip"],
        "troubleshooting": "If wrong family is detected, check local .metadata.json sidecar or folder naming; verify VAE/CLIP match split DiT models.",
    },
    "SSGLoraToolbox": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "loras",
        "role": "3 isolated LoRA stacks: Global (Pass 0), Regional (Boxes 1-6), Detailer (Catfishin').",
        "wiring": "Auto-injects selected triggers via bus['loras']. Never manually duplicate active triggers in Lip Service.",
        "key_params": ["stack (Global)", "regional_stack (Boxes 1-6)", "detailer_stack (Catfishin')", "strength_model", "strength_clip", "target_box"],
        "troubleshooting": "Never stack multiple character LoRAs on Global — move them to Regional stack with target_box 1-6. Watch for family mismatch.",
    },
    "SSGLipService": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "prompting",
        "role": "Global (Box 0) + Regional (Boxes 1-6) prompt composer, dialect arbitrator, Generator, and Global Canvas chips.",
        "wiring": "Writes positive/negative/regional prompts and regional_boxes to bus['prompting'].",
        "key_params": ["positive_prompt", "negative_prompt", "active_dialect", "cast_size", "generator_armed", "deck_config"],
        "troubleshooting": "When Generator is ARMED, Hard Generator Protection blocks prompt overwrites. Use `lip_service_chips` for medium/camera chips.",
    },
    "SSGCopycat": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "ingestion",
        "role": "Reference identity/style transfer (UNet IP-Adapter or native DiT reference latents).",
        "wiring": "Up to 6 slots per bank; auto-adapts copycat_mode from SSG_MODEL_MATRIX.",
        "key_params": ["copycat_mode", "slots (1-6)", "weight", "bypass"],
        "troubleshooting": "UNet models need matching IP-Adapter + CLIP-Vision weights; Flux Kontext / Flux.2 Klein use native DiT ref latents.",
    },
    "SSGPuppeteer": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "controlnet",
        "role": "ControlNet pose/depth/canny staging deck.",
        "wiring": "Prefers ControlNet-Union ProMax on SDXL/Illustrious/Flux; discrete ControlNets on SD1.5/SD2.",
        "key_params": ["mode (pose/depth/canny)", "strength", "start_percent", "end_percent", "bypass"],
        "troubleshooting": "Flux.2 Klein / Flux Kontext do not use legacy ControlNet (unsupported in Model Matrix).",
    },
})

SSG_NODE_CATALOG.update({
    "SSGHoldMyBeer": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "sampling",
        "role": "V8 sampler engine: single-pass (0 regional LoRAs) or Pass 0 -> isolated regional V8 passes -> 0.22 Seam Polish.",
        "wiring": "Consumes MODEL/CLIP/VAE/prompting/loras; applies Model Matrix defaults & FlowMatch shift/embedded guidance.",
        "key_params": ["seed", "steps", "cfg", "sampler_name", "scheduler", "denoise", "width", "height", "ingest_mode"],
        "troubleshooting": "Check CFG/steps/sampler against `lookup_model_matrix`. Regional bleed usually means overlapping chest pins or character LoRAs left in Global stack.",
    },
    "SSGCatfishin": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "detailers",
        "role": "Downstream Face/Hands/Feet detailer using Detailer LoRA stack + Eyes/Optics & Micro-Expression chips.",
        "wiring": "Runs after Hold My Beer / Smart Vault; Assistant Stage 2 can auto-route face/hands/feet passes.",
        "key_params": ["face_denoise", "face_cfg", "face_feather", "passes (face/hands/feet)", "catfishin_chips", "bypass"],
        "troubleshooting": "Over-fried faces = face_denoise or face_cfg too high (check Model Matrix face_denoise/face_cfg). Use `catfishin_chips` for eye/expression tweaks.",
    },
    "SSGSpitShine": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "detailers",
        "role": "2K/4K tiled upscaler & final polish pass.",
        "wiring": "Runs after Catfishin'; gated by Assistant Stage 3 when stage_depth='Full Pipeline'.",
        "key_params": ["target_scale (2K/4K)", "denoise", "tile_size", "bypass"],
        "troubleshooting": "Bypass during Fast Draft Mode; lock Smart Vault before pushing to 4K to avoid re-sampling base latent.",
    },
    "SSGMoneyShot": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "output",
        "role": "Checkpoint preview & disk-save nodes (A=Base, B=Detailed, C=Final/Upscaled).",
        "wiring": "Left-to-right order maps to SSG Money Shot A (1), B (2), C (3).",
        "key_params": ["save_mode (disk/preview)", "subfolder", "filename_prefix"],
        "troubleshooting": "Fast Draft Mode targets last active disk-save SSG Money Shot while preserving previews.",
    },
    "SSGMugshot": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "ingestion",
        "role": "Face-locked edit & auto-segmentation utility.",
        "wiring": "Feeds face/pose crops into Copycat/Puppeteer/Hold My Beer for targeted edits.",
        "key_params": ["auto_segment_mode", "assistant_route_target"],
        "troubleshooting": "Ensure Copycat/inpaint target is un-bypassed when running Mugshot edits.",
    },
    "SSGSmartAssistant": {
        "pack": "Pack 2 (Smart Modules)",
        "bus_domain": "supervisor",
        "role": "Wireless supervisor, Pass 0/2/3 QC, Co-Pilot, and Mobile Voice Relay.",
        "wiring": "No noodle wires; communicates via HTTP/WS (/ssg/assistant/*) and SSG_BACKEND_BUS.",
        "key_params": ["assistant_mode (run/design)", "ollama_model", "design_model", "auto_swap_on_queue", "stage_depth", "strictness"],
        "troubleshooting": "Auto-Swap drops Design Mode to Run Mode on ComfyUI queue so ComfyUI gets 100% VRAM, then bounces back when idle.",
    },
})

def _spec_to_compact_dict(family_key: str, spec: Any) -> Dict[str, Any]:
    cn = getattr(spec, "controlnet_spec", None)
    return {
        "family_key": family_key,
        "display_name": getattr(spec, "display_name", family_key),
        "encoder_topology": getattr(spec, "encoder_topology", ""),
        "conditioning_mode": getattr(spec, "conditioning_mode", ""),
        "prompt_dialect": getattr(spec, "prompt_dialect", ""),
        "prompt_weighting_supported": bool(getattr(spec, "prompt_weighting_supported", True)),
        "target_lora_key": getattr(spec, "target_lora_key", ""),
        "baseline_sampler": getattr(spec, "baseline_sampler", ""),
        "baseline_scheduler": getattr(spec, "baseline_scheduler", ""),
        "baseline_cfg": getattr(spec, "baseline_cfg", None),
        "target_cfg": list(getattr(spec, "target_cfg", ()) or ()),
        "baseline_steps": getattr(spec, "baseline_steps", None),
        "standard_steps": list(getattr(spec, "standard_steps", ()) or ()),
        "denoise_unmasked": getattr(spec, "denoise_unmasked", None),
        "denoise_masked": getattr(spec, "denoise_masked", None),
        "face_denoise": getattr(spec, "face_denoise", None),
        "face_cfg": getattr(spec, "face_cfg", None),
        "flowmatch_shift": getattr(spec, "flowmatch_shift", None),
        "embedded_guidance": getattr(spec, "embedded_guidance", None),
        "native_resolutions": list(getattr(spec, "native_resolutions", ()) or ())[:6],
        "copycat_mode": getattr(spec, "copycat_mode", ""),
        "controlnet_mode": getattr(cn, "recommended_mode", "") if cn is not None else "",
        "guidance_notes": getattr(spec, "guidance_notes", ""),
    }


def lookup_model_matrix(
    family: str = "",
    query: str = "",
    active_family: str = "",
) -> Dict[str, Any]:
    """On-demand RAG lookup returning exact SSG_MODEL_MATRIX slice for a model family or keyword."""
    q = str(family or query or active_family or "").strip().lower()
    if not SSG_MODEL_MATRIX:
        return {"ok": False, "tool": "lookup_model_matrix", "error": "SSG_MODEL_MATRIX unavailable.", "actions": []}

    if not q or q in ("list", "all", "*"):
        families = [
            {"family_key": k, "display_name": getattr(v, "display_name", k)}
            for k, v in SSG_MODEL_MATRIX.items()
        ]
        return {
            "ok": True,
            "tool": "lookup_model_matrix",
            "count": len(families),
            "families": families,
            "summary": f"Model Matrix contains {len(families)} model families.",
            "actions": [],
        }

    direct = get_model_family_spec(q)
    if direct is not None and q in SSG_MODEL_MATRIX:
        item = _spec_to_compact_dict(q, direct)
        return {
            "ok": True,
            "tool": "lookup_model_matrix",
            "match": item,
            "summary": (
                f"{item['display_name']}: sampler={item['baseline_sampler']}/{item['baseline_scheduler']}, "
                f"CFG={item['baseline_cfg']} (range {item['target_cfg']}), "
                f"steps={item['baseline_steps']} (range {item['standard_steps']}), dialect={item['prompt_dialect']}."
            ),
            "actions": [],
        }

    hits: List[Dict[str, Any]] = []
    q_norm = re.sub(r"[^a-z0-9]+", "", q)
    for f_key, spec in SSG_MODEL_MATRIX.items():
        hay = " ".join([
            f_key,
            str(getattr(spec, "display_name", "")),
            str(getattr(spec, "target_lora_key", "")),
            " ".join(str(k) for k in (getattr(spec, "sniff_keywords", ()) or ())),
        ]).lower()
        if q in hay or (q_norm and q_norm in re.sub(r"[^a-z0-9]+", "", hay)):
            hits.append(_spec_to_compact_dict(f_key, spec))
    if not hits:
        return {
            "ok": False,
            "tool": "lookup_model_matrix",
            "query": q,
            "available_families": list(SSG_MODEL_MATRIX.keys()),
            "error": f"No Model Matrix family matched '{q}'.",
            "actions": [],
        }
    return {
        "ok": True,
        "tool": "lookup_model_matrix",
        "query": q,
        "count": len(hits),
        "matches": hits[:4],
        "summary": f"Matched {len(hits)} Model Matrix profile(s) for '{q}': " + ", ".join(h["family_key"] for h in hits[:4]),
        "actions": [],
    }

def lookup_node_info(node_name: str = "") -> Dict[str, Any]:
    """On-demand RAG lookup returning targeted settings, wiring, and troubleshooting for an SSG node."""
    q = str(node_name or "").strip()
    if not q or q.lower() in ("list", "all", "*"):
        directory = [
            {"node": k, "pack": v["pack"], "role": v["role"]}
            for k, v in SSG_NODE_CATALOG.items()
        ]
        return {
            "ok": True,
            "tool": "lookup_node_info",
            "count": len(directory),
            "nodes": directory,
            "summary": f"SSG Node Catalog contains {len(directory)} Pack 1 & Pack 2 nodes.",
            "actions": [],
        }

    q_low = q.lower()
    q_norm = re.sub(r"[^a-z0-9]+", "", q_low)
    matches: List[Dict[str, Any]] = []
    for cls_name, info in SSG_NODE_CATALOG.items():
        cls_norm = re.sub(r"[^a-z0-9]+", "", cls_name.lower())
        if q_low == cls_name.lower() or q_norm == cls_norm or (q_norm and q_norm in cls_norm):
            matches.append({"node": cls_name, **info})
    if not matches:
        for cls_name, info in SSG_NODE_CATALOG.items():
            hay = f"{cls_name} {info.get('role', '')} {info.get('bus_domain', '')}".lower()
            if q_low in hay:
                matches.append({"node": cls_name, **info})
    if not matches:
        return {
            "ok": False,
            "tool": "lookup_node_info",
            "query": q,
            "available_nodes": list(SSG_NODE_CATALOG.keys()),
            "error": f"No SSG node matched '{q}'.",
            "actions": [],
        }
    return {
        "ok": True,
        "tool": "lookup_node_info",
        "count": len(matches),
        "matches": matches[:3],
        "summary": f"Node info for {', '.join(m['node'] for m in matches[:3])}.",
        "actions": [],
    }


def _collect_unified_active_loras(
    bus_lane: Dict[str, Any],
    graph_context: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Merges active LoRAs from SSG_BACKEND_BUS[lane]['loras'] and frontend graph_context['lora_roster']."""
    gctx = graph_context if isinstance(graph_context, dict) else {}
    loras_bus = bus_lane.get("loras") if isinstance(bus_lane.get("loras"), dict) else {}
    raw_items: List[Tuple[str, Dict[str, Any]]] = []
    for stack_key, stack_lbl in (("stack", "global"), ("regional_stack", "regional"), ("detailer_stack", "detailer")):
        for entry in (loras_bus.get(stack_key) or []):
            if isinstance(entry, dict):
                raw_items.append((stack_lbl, entry))
    for entry in (gctx.get("lora_roster") or []):
        if isinstance(entry, dict):
            raw_items.append((str(entry.get("stack") or "global").lower(), entry))

    out: List[Dict[str, Any]] = []
    seen = set()
    for stack_lbl, item in raw_items:
        if item.get("enabled") is False or item.get("bypass") is True:
            continue
        name = str(item.get("name") or item.get("file") or item.get("lora_name") or "").strip()
        if not name or name.lower() == "none":
            continue
        target_box = item.get("target_box")
        dedupe_key = (name.replace("\\", "/").lower(), stack_lbl, str(target_box or ""))
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        wt = item.get("strength_model")
        if wt is None:
            wt = item.get("weight", 1.0)
        try:
            wt_f = round(float(wt), 3)
        except Exception:
            wt_f = 1.0
        clip_wt = item.get("strength_clip", wt_f)
        try:
            clip_f = round(float(clip_wt), 3)
        except Exception:
            clip_f = wt_f
        sel_trigs = item.get("selected_triggers") or []
        if isinstance(sel_trigs, str):
            sel_trigs = [t.strip() for t in sel_trigs.split(",") if t.strip()]
        out.append({
            "name": name,
            "stack": stack_lbl,
            "weight": wt_f,
            "strength_clip": clip_f,
            "target_box": int(target_box) if str(target_box or "").isdigit() else 0,
            "classification": str(item.get("classification") or ""),
            "arch": str(item.get("arch") or item.get("base_model") or ""),
            "primary_anchor": str(item.get("primary_anchor") or ""),
            "selected_triggers": list(sel_trigs) if isinstance(sel_trigs, list) else [],
        })
    return out

def lookup_rig_state(
    supervisor: Optional[Any] = None,
    lane: int = 1,
    graph_context: Optional[Dict[str, Any]] = None,
    include_logs: bool = True,
    max_logs: int = 6,
) -> Dict[str, Any]:
    """On-demand RAG lookup returning live loaded model, active LoRAs, workflow settings, and recent logs."""
    gctx = graph_context if isinstance(graph_context, dict) else {}
    bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
    if not isinstance(bus_lane, dict):
        bus_lane = {}
    sampling = bus_lane.get("sampling") if isinstance(bus_lane.get("sampling"), dict) else {}
    prompting = bus_lane.get("prompting") if isinstance(bus_lane.get("prompting"), dict) else {}
    model_bus = bus_lane.get("model") if isinstance(bus_lane.get("model"), dict) else {}
    detailers = bus_lane.get("detailers") if isinstance(bus_lane.get("detailers"), dict) else {}
    g_samp = gctx.get("sampling") if isinstance(gctx.get("sampling"), dict) else {}

    snap = supervisor.get_bus_snapshot(lane=lane) if (supervisor is not None and hasattr(supervisor, "get_bus_snapshot")) else {}
    lane_key = str(int(lane))
    omnibus_models = gctx.get("omnibus_models") if isinstance(gctx.get("omnibus_models"), dict) else {}
    omnibus_lanes = gctx.get("omnibus_lanes") if isinstance(gctx.get("omnibus_lanes"), dict) else {}
    active_model = str(
        gctx.get("model_name")
        or omnibus_models.get(lane_key)
        or (omnibus_models.get("1") if len(omnibus_models) == 1 else "")
        or snap.get("model_name")
        or model_bus.get("model_name")
        or model_bus.get("clean_name")
        or model_bus.get("checkpoint_name")
        or ""
    ).strip()
    if active_model.lower() in ("none", "auto", "unknown", "(unknown)"):
        active_model = ""
    raw_fam_candidates = [
        gctx.get("active_family"),
        omnibus_lanes.get(lane_key),
        (omnibus_lanes.get("1") if len(omnibus_lanes) == 1 else ""),
        model_bus.get("family_key"),
        snap.get("family_key"),
    ]
    active_family = ""
    for cand in raw_fam_candidates:
        c = str(cand or "").strip()
        if c and c.lower() not in ("auto", "none", "unknown", "unfiltered", "sdxl_base"):
            active_family = c
            break
    if not active_family and active_model:
        try:
            from .assistant_engines.assistant_helpers import resolve_model_family_key as _resolve_fam_key
        except ImportError:
            try:
                from modules.assistant_engines.assistant_helpers import resolve_model_family_key as _resolve_fam_key
            except ImportError:
                _resolve_fam_key = None
        if callable(_resolve_fam_key):
            detected = _resolve_fam_key(
                model_hint=active_model,
                dialect_hint=str(gctx.get("active_dialect") or snap.get("dialect") or ""),
                bus_lane=bus_lane,
            )
            if detected and detected.lower() not in ("auto", "none", "unknown"):
                active_family = detected
    if not active_family:
        for _fallback in (
            gctx.get("active_family"),
            omnibus_lanes.get(lane_key),
            snap.get("family_key"),
            model_bus.get("family_key"),
        ):
            _fc = str(_fallback or "").strip()
            if _fc and _fc.lower() not in ("auto", "none", "unknown", "unfiltered", "sdxl_base"):
                active_family = _fc
                break
        if not active_family:
            active_family = "unknown"
    active_dialect = str(gctx.get("active_dialect") or snap.get("dialect") or prompting.get("active_dialect") or "").strip()
    active_loras = _collect_unified_active_loras(bus_lane, gctx)

    workflow_settings = {
        "seed": g_samp.get("seed", gctx.get("seed", sampling.get("seed"))),
        "steps": g_samp.get("steps", sampling.get("steps")),
        "cfg": g_samp.get("cfg", sampling.get("cfg", sampling.get("cfg_scale"))),
        "sampler_name": g_samp.get("sampler_name") or sampling.get("sampler_name") or sampling.get("sampler") or "",
        "scheduler": g_samp.get("scheduler") or sampling.get("scheduler") or "",
        "denoise": g_samp.get("denoise", sampling.get("denoise")),
        "width": g_samp.get("width", sampling.get("width")),
        "height": g_samp.get("height", sampling.get("height")),
        "generator_armed": bool(gctx.get("generator_armed") or snap.get("generator_armed")),
        "regional_box_count": len(snap.get("regional_boxes") or prompting.get("regional_boxes") or []),
        "catfishin_pass_overrides": detailers.get("assistant_pass_overrides") or {},
    }

    recent_logs: List[str] = []
    last_error = None
    if supervisor is not None:
        try:
            st = supervisor.get_state_payload(lane=lane)
            last_error = st.get("last_error")
            if include_logs:
                for entry in (st.get("terminal") or [])[-max(1, min(15, int(max_logs or 6))):]:
                    if isinstance(entry, dict):
                        recent_logs.append(f"[{entry.get('ts', '')}] [{entry.get('tag', '')}] {entry.get('message', '')}")
        except Exception:
            pass

    pos_txt = str(gctx.get("positive_prompt") or snap.get("positive_prompt") or "")
    neg_txt = str(gctx.get("negative_prompt") or snap.get("negative_prompt") or "")
    return {
        "ok": True,
        "tool": "lookup_rig_state",
        "lane": int(lane),
        "model": {
            "model_name": active_model or "(unknown)",
            "family_key": active_family,
            "dialect": active_dialect,
            "omnibus_models": gctx.get("omnibus_models") or {},
            "omnibus_lanes": gctx.get("omnibus_lanes") or {},
        },
        "active_loras": active_loras,
        "workflow_settings": workflow_settings,
        "prompts": {
            "positive_preview": pos_txt[:360],
            "negative_preview": neg_txt[:220],
        },
        "money_shots": gctx.get("money_shots") or [],
        "last_error": last_error,
        "recent_logs": recent_logs,
        "summary": (
            f"Lane {lane}: model='{active_model or 'unknown'}' ({active_family}), "
            f"{len(active_loras)} active LoRA(s), steps={workflow_settings['steps']}, "
            f"cfg={workflow_settings['cfg']}, sampler={workflow_settings['sampler_name'] or 'auto'}."
        ),
        "actions": [],
    }


# ==========================================================================
# 3. LOCAL METADATA + SIDECAR + CIVITAI API FALLBACK & MISMATCH DIAGNOSIS
# ==========================================================================

_WEIGHT_HINT_RE = re.compile(
    r"(?:weight|strength|lora\s*strength|recommended\s*weight)\s*(?:of|is|:|=|around|between)?\s*"
    r"([01](?:\.\d{1,2})?)\s*(?:[-–~to]+\s*([01](?:\.\d{1,2})?))?",
    re.IGNORECASE,
)
_CFG_HINT_RE = re.compile(
    r"\bcfg(?:\s*scale)?\s*(?:of|is|:|=|around|between)?\s*"
    r"(\d+(?:\.\d{1,2})?)\s*(?:[-–~to]+\s*(\d+(?:\.\d{1,2})?))?",
    re.IGNORECASE,
)
_STEPS_HINT_RE = re.compile(
    r"(?:\bsteps?\s*(?:of|is|:|=|around|between)?\s*(\d{1,3})\s*(?:[-–~to]+\s*(\d{1,3}))?"
    r"|(\d{1,3})\s*(?:[-–~to]+\s*(\d{1,3}))?\s*steps?\b)",
    re.IGNORECASE,
)
_SAMPLER_HINT_RE = re.compile(
    r"\b(euler[\s_-]*a(?:ncestral)?|euler|dpm\+\+\s*2m\s*sde(?:\s*karras)?|dpm\+\+\s*2m(?:\s*karras)?|"
    r"dpmpp_2m_sde|dpmpp_2m|dpmpp_sde|uni_pc|heun|ddim|lcm|res_multistep)\b",
    re.IGNORECASE,
)


def _strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", str(text or ""))
    return re.sub(r"\s+", " ", clean).strip()

def _parse_creator_hints_from_text(text: str) -> Dict[str, Any]:
    """Extracts creator-recommended weight, CFG, steps, and sampler hints from notes/descriptions."""
    clean = _strip_html(text)
    hints: Dict[str, Any] = {}
    if not clean:
        return hints

    m_w = _WEIGHT_HINT_RE.search(clean)
    if m_w:
        try:
            lo = float(m_w.group(1))
            hi = float(m_w.group(2)) if m_w.group(2) else lo
            if 0.05 <= lo <= 2.0 and 0.05 <= hi <= 2.0:
                hints["recommended_weight"] = [round(min(lo, hi), 2), round(max(lo, hi), 2)]
        except Exception:
            pass

    m_cfg = _CFG_HINT_RE.search(clean)
    if m_cfg:
        try:
            lo = float(m_cfg.group(1))
            hi = float(m_cfg.group(2)) if m_cfg.group(2) else lo
            if 0.5 <= lo <= 25.0 and 0.5 <= hi <= 25.0:
                hints["recommended_cfg"] = [round(min(lo, hi), 2), round(max(lo, hi), 2)]
        except Exception:
            pass

    m_st = _STEPS_HINT_RE.search(clean)
    if m_st:
        try:
            g1 = m_st.group(1) or m_st.group(3)
            g2 = m_st.group(2) or m_st.group(4)
            lo = int(g1)
            hi = int(g2) if g2 else lo
            if 1 <= lo <= 150 and 1 <= hi <= 150:
                hints["recommended_steps"] = [min(lo, hi), max(lo, hi)]
        except Exception:
            pass

    m_samp = _SAMPLER_HINT_RE.search(clean)
    if m_samp:
        hints["recommended_sampler"] = m_samp.group(1).strip()

    return hints


def _resolve_asset_file_path(asset_name: str, asset_type: str = "lora") -> str:
    """Resolves a checkpoint/diffusion model or LoRA name to an existing file path on disk."""
    raw = str(asset_name or "").strip()
    if not raw or raw.lower() in ("none", "auto", "unknown", "(unknown)"):
        return ""
    if os.path.isfile(raw):
        return os.path.normpath(raw)

    norm = raw.replace("\\", "/")
    if callable(strip_omnibus_synthetic_prefix):
        _, norm = strip_omnibus_synthetic_prefix(norm)
    target_stem = os.path.splitext(os.path.basename(norm))[0].lower()

    if folder_paths is not None:
        cats = ("loras",) if asset_type == "lora" else ("checkpoints", "diffusion_models", "unet", "unet_gguf")
        for cat in cats:
            try:
                fp = folder_paths.get_full_path(cat, norm)
                if fp and os.path.isfile(fp):
                    return os.path.normpath(fp)
            except Exception:
                pass
            try:
                flist = folder_paths.get_filename_list(cat) or []
            except Exception:
                flist = []
            for rel in flist:
                rel_s = str(rel or "").replace("\\", "/")
                if os.path.splitext(os.path.basename(rel_s))[0].lower() == target_stem:
                    try:
                        fp = folder_paths.get_full_path(cat, rel)
                        if fp and os.path.isfile(fp):
                            return os.path.normpath(fp)
                    except Exception:
                        pass

    if callable(resolve_asset_path_with_lora_manager):
        try:
            lm_fp = resolve_asset_path_with_lora_manager(raw, kind="lora" if asset_type == "lora" else "model")
            if lm_fp and os.path.isfile(lm_fp):
                return os.path.normpath(lm_fp)
        except Exception:
            pass

    return ""


def _fetch_civitai_by_id(
    version_id: Optional[Any] = None,
    model_id: Optional[Any] = None,
    timeout: float = 6.0,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Fetches model-version or model metadata from Civitai public API by ID. Never raises."""
    domain = get_civitai_domain() if callable(get_civitai_domain) else "civitai.com"
    headers = {"User-Agent": "SSG-Smart-Modules/4.0", "Accept": "application/json"}
    api_key = get_civitai_api_key() if callable(get_civitai_api_key) else ""
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    urls: List[str] = []
    if version_id is not None and str(version_id).strip().isdigit():
        urls.append(f"https://{domain}/api/v1/model-versions/{str(version_id).strip()}")
    if model_id is not None and str(model_id).strip().isdigit():
        urls.append(f"https://{domain}/api/v1/models/{str(model_id).strip()}")

    opener = build_civitai_opener() if callable(build_civitai_opener) else None
    if opener is None or not callable(is_allowed_civitai_url):
        return None, "Civitai HTTP helper unavailable"

    last_err: Optional[str] = None
    for url in urls:
        if not is_allowed_civitai_url(url):
            last_err = "Blocked non-Civitai URL"
            continue
        try:
            req = urllib.request.Request(url, headers=headers)
            with opener.open(req, timeout=timeout) as resp:
                if getattr(resp, "status", 200) == 200:
                    parsed = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    if isinstance(parsed, dict):
                        return parsed, None
        except urllib.error.HTTPError as he:
            last_err = f"HTTP {he.code}"
        except Exception as exc:
            last_err = str(exc)
    return None, last_err

def _merge_civitai_dict_into_info(info: Dict[str, Any], payload: Dict[str, Any]) -> None:
    """Extracts triggers, baseModel, notes, and image example meta from a Civitai JSON payload."""
    if not isinstance(payload, dict):
        return
    ver_blk = payload
    if isinstance(payload.get("modelVersions"), list) and payload["modelVersions"]:
        first_v = payload["modelVersions"][0]
        if isinstance(first_v, dict):
            ver_blk = first_v
    civ_nested = payload.get("civitai") if isinstance(payload.get("civitai"), dict) else {}
    model_blk = ver_blk.get("model") if isinstance(ver_blk.get("model"), dict) else (
        payload.get("model") if isinstance(payload.get("model"), dict) else {}
    )

    for src in (ver_blk, civ_nested, payload, model_blk):
        if not isinstance(src, dict):
            continue
        if not info.get("civitai_version_id") and src.get("id") and (src is ver_blk or src is civ_nested):
            info["civitai_version_id"] = src.get("id")
        if not info.get("civitai_model_id") and src.get("modelId"):
            info["civitai_model_id"] = src.get("modelId")
        if not info.get("sha256") and (src.get("sha256") or src.get("hash")):
            info["sha256"] = str(src.get("sha256") or src.get("hash") or "").strip().lower()
        if not info.get("base_model"):
            bm = src.get("baseModel") or src.get("base_model")
            if isinstance(bm, str) and bm.strip():
                info["base_model"] = bm.strip()
        tw = src.get("trainedWords") or src.get("trained_words") or src.get("triggers")
        if isinstance(tw, list):
            for w in tw:
                for part in str(w or "").split(","):
                    clean = part.strip()
                    if clean and clean.lower() not in [x.lower() for x in info["triggers"]]:
                        info["triggers"].append(clean)
        desc = src.get("description") or src.get("notes") or src.get("modelDescription")
        if isinstance(desc, str) and desc.strip():
            clean_d = _strip_html(desc)
            if clean_d and clean_d not in info["creator_notes"]:
                info["creator_notes"] = (info["creator_notes"] + " " + clean_d).strip()[:520]

    imgs = ver_blk.get("images") or civ_nested.get("images") or payload.get("images") or []
    if isinstance(imgs, list):
        for img in imgs[:3]:
            meta = img.get("meta") if isinstance(img, dict) and isinstance(img.get("meta"), dict) else None
            if not meta:
                continue
            if "recommended_cfg" not in info and meta.get("cfgScale") is not None:
                try:
                    cval = float(meta["cfgScale"])
                    if 0.5 <= cval <= 25.0:
                        info["recommended_cfg"] = [round(cval, 2), round(cval, 2)]
                except Exception:
                    pass
            if "recommended_steps" not in info and meta.get("steps") is not None:
                try:
                    sval = int(meta["steps"])
                    if 1 <= sval <= 150:
                        info["recommended_steps"] = [sval, sval]
                except Exception:
                    pass
            if not info.get("recommended_sampler") and meta.get("sampler"):
                info["recommended_sampler"] = str(meta["sampler"]).strip()
            break


def _try_civitai_online_fallback(
    info: Dict[str, Any],
    resolved_fp: str,
    sources_used: List[str],
    timeout: float = 6.0,
) -> None:
    """Fills missing metadata via Civitai API (by version/model ID or SHA-256 hash). Never raises."""
    civ_payload: Optional[Dict[str, Any]] = None
    err_msg: Optional[str] = None

    if info.get("civitai_version_id") or info.get("civitai_model_id"):
        civ_payload, err_msg = _fetch_civitai_by_id(
            version_id=info.get("civitai_version_id"),
            model_id=info.get("civitai_model_id"),
            timeout=timeout,
        )

    if civ_payload is None and callable(fetch_civitai_version_by_hash):
        file_hash = str(info.get("sha256") or "").strip().lower()
        if not file_hash and resolved_fp and os.path.isfile(resolved_fp) and callable(compute_file_sha256):
            file_hash = str(compute_file_sha256(resolved_fp) or "").strip().lower()
            info["sha256"] = file_hash
        if file_hash:
            misses = load_civitai_hash_misses() if callable(load_civitai_hash_misses) else {}
            if file_hash in misses:
                info["online_error"] = "cached_404_miss"
            else:
                civ_data, status, domain, ferr = fetch_civitai_version_by_hash(file_hash, timeout=timeout)
                if status == 404 and callable(record_civitai_hash_miss):
                    record_civitai_hash_miss(file_hash, domain=domain, status=404)
                    info["online_error"] = "civitai_404"
                elif isinstance(civ_data, dict):
                    civ_payload = civ_data
                elif ferr:
                    err_msg = ferr

    if isinstance(civ_payload, dict):
        _merge_civitai_dict_into_info(info, civ_payload)
        sources_used.append("civitai_api")
    elif err_msg and not info.get("online_error"):
        info["online_error"] = err_msg

def _read_local_asset_metadata(
    info: Dict[str, Any],
    asset_name: str,
    asset_type: str,
    resolved_fp: str,
    sources_used: List[str],
) -> Dict[str, Any]:
    """Reads local sidecars (.json/.txt) and .safetensors __metadata__ header."""
    header_meta: Dict[str, Any] = {}
    if resolved_fp and os.path.isfile(resolved_fp):
        stem, _ = os.path.splitext(resolved_fp)
        for jcand in (f"{stem}.metadata.json", f"{resolved_fp}.metadata.json", f"{stem}.civitai.info", f"{stem}.json"):
            if os.path.isfile(jcand):
                try:
                    with open(jcand, "r", encoding="utf-8", errors="ignore") as fh:
                        jdata = json.load(fh)
                    if isinstance(jdata, dict):
                        _merge_civitai_dict_into_info(info, jdata)
                        if "local_sidecar" not in sources_used:
                            sources_used.append("local_sidecar")
                except Exception:
                    pass
        if callable(read_paired_sidecars):
            try:
                sc = read_paired_sidecars(resolved_fp)
                for t in (sc.get("triggers") or []):
                    if t and t.lower() not in [x.lower() for x in info["triggers"]]:
                        info["triggers"].append(t)
                if not info["base_model"] and sc.get("base_model"):
                    info["base_model"] = str(sc["base_model"]).strip()
                if sc.get("description") and sc["description"] not in info["creator_notes"]:
                    info["creator_notes"] = (info["creator_notes"] + " " + sc["description"]).strip()[:520]
                if sc.get("sidecar_sig") and "local_sidecar" not in sources_used:
                    sources_used.append("local_sidecar")
            except Exception:
                pass
        if callable(read_safetensors_metadata_only):
            header_meta = read_safetensors_metadata_only(resolved_fp) or {}
        if header_meta:
            sources_used.append("safetensors_header")
            if not info["base_model"]:
                for k in ("modelspec.architecture", "ss_base_model_version", "ss_sd_model_name"):
                    val = str(header_meta.get(k) or "").strip()
                    if val:
                        info["base_model"] = val
                        break
            for k in ("modelspec.trigger_phrase", "ss_trigger_word", "trigger_word", "activation_text"):
                val = str(header_meta.get(k) or "").strip()
                if val:
                    for p in val.split(","):
                        cp = p.strip()
                        if cp and cp.lower() not in [x.lower() for x in info["triggers"]]:
                            info["triggers"].append(cp)
            for k in ("modelspec.description", "modelspec.usage_hint"):
                val = _strip_html(str(header_meta.get(k) or ""))
                if val and val not in info["creator_notes"]:
                    info["creator_notes"] = (info["creator_notes"] + " " + val).strip()[:520]
    return header_meta


def _normalize_compat_bucket(family_key: str) -> str:
    f = str(family_key or "").strip().lower()
    if not f or f in ("unknown", "auto", "none"):
        return "unknown"
    if f.startswith("illustrious") or "noob" in f:
        return "illustrious"
    if "pony" in f:
        return "pony"
    if f.startswith("flux2") or "klein" in f:
        return "flux2"
    if f.startswith("flux"):
        return "flux1"
    if f.startswith("sdxl"):
        return "sdxl"
    if f in ("sd15", "sd1.5", "sd_1.5"):
        return "sd15"
    if f.startswith("sd3"):
        return "sd3"
    if f.startswith("qwen"):
        return "qwen"
    if f.startswith("wan"):
        return "wan"
    return f


def _families_compatible(ckpt_family: str, lora_family: str) -> Tuple[bool, str]:
    """Checks compatibility between loaded checkpoint family and a LoRA family."""
    cb = _normalize_compat_bucket(ckpt_family)
    lb = _normalize_compat_bucket(lora_family)
    if cb == "unknown" or lb == "unknown" or cb == lb:
        return True, "match"
    sdxl_group = {"sdxl", "illustrious", "pony"}
    if cb in sdxl_group and lb in sdxl_group:
        return False, "soft_cross_sdxl"
    return False, "hard_mismatch"

def inspect_asset_metadata(
    asset_name: str,
    asset_type: str = "lora",
    file_path: str = "",
    allow_online: bool = True,
    timeout: float = 6.0,
) -> Dict[str, Any]:
    """
    Local-first metadata inspector for a checkpoint or LoRA:
    1. Reads local .json/.txt sidecars, .safetensors __metadata__ header (zero weight loading),
       and optional LoRA-Manager SQLite cache.
    2. Falls back to Civitai public API (by version_id, model_id, or SHA-256 hash) if local
       metadata is missing/incomplete and allow_online=True. Never raises.
    """
    resolved_fp = file_path if (file_path and os.path.isfile(file_path)) else _resolve_asset_file_path(asset_name, asset_type=asset_type)
    info: Dict[str, Any] = {
        "name": str(asset_name or ""),
        "asset_type": asset_type,
        "file_path": resolved_fp,
        "base_model": "",
        "family": "unknown",
        "triggers": [],
        "creator_notes": "",
        "civitai_version_id": None,
        "civitai_model_id": None,
        "sha256": "",
        "lookup_source": "none",
        "online_error": None,
    }
    sources_used: List[str] = []
    header_meta = _read_local_asset_metadata(info, asset_name, asset_type, resolved_fp, sources_used)

    if callable(find_lora_manager_db_record):
        try:
            lm_rec = find_lora_manager_db_record(asset_name, file_path=resolved_fp, kind=asset_type)
            if isinstance(lm_rec, dict):
                sources_used.append("lora_manager_db")
                if not info["base_model"] and lm_rec.get("base_model"):
                    info["base_model"] = str(lm_rec["base_model"]).strip()
                if not info["sha256"] and lm_rec.get("sha256"):
                    info["sha256"] = str(lm_rec["sha256"]).strip().lower()
                if not info["civitai_model_id"] and lm_rec.get("model_id"):
                    info["civitai_model_id"] = lm_rec.get("model_id")
                if not info["civitai_version_id"] and lm_rec.get("version_id"):
                    info["civitai_version_id"] = lm_rec.get("version_id")
                for t in (lm_rec.get("trained_words_list") or []):
                    if t and t.lower() not in [x.lower() for x in info["triggers"]]:
                        info["triggers"].append(t)
                notes = _strip_html(str(lm_rec.get("notes") or lm_rec.get("model_description") or ""))
                if notes and notes not in info["creator_notes"]:
                    info["creator_notes"] = (info["creator_notes"] + " " + notes).strip()[:520]
        except Exception:
            pass

    needs_online = (
        allow_online
        and (
            not info["base_model"]
            or (asset_type == "lora" and not info["triggers"] and not info["creator_notes"])
            or (asset_type != "lora" and not info["creator_notes"])
        )
    )
    if needs_online:
        _try_civitai_online_fallback(info, resolved_fp, sources_used, timeout=timeout)

    hints = _parse_creator_hints_from_text(info.get("creator_notes") or "")
    for hk, hv in hints.items():
        info.setdefault(hk, hv)

    if callable(detect_asset_family):
        info["family"] = detect_asset_family(asset_name, base_model=info["base_model"], header_meta=header_meta)
    info["lookup_source"] = "+".join(sources_used) if sources_used else ("local_only_missing" if not allow_online else "none")
    info["triggers"] = info["triggers"][:16]
    return info

def _check_workflow_vs_matrix(
    family_key: str,
    matrix_dict: Optional[Dict[str, Any]],
    ws: Dict[str, Any],
    pos_prompt: str,
    neg_prompt: str,
    mismatches: List[Dict[str, Any]],
) -> None:
    if matrix_dict is None:
        return

    def _flag(severity: str, category: str, message: str, fix: str) -> None:
        mismatches.append({"severity": severity, "category": category, "message": message, "fix": fix})

    cfg_val = ws.get("cfg")
    steps_val = ws.get("steps")
    sampler_val = str(ws.get("sampler_name") or "").strip().lower()
    scheduler_val = str(ws.get("scheduler") or "").strip().lower()

    t_cfg = matrix_dict.get("target_cfg") or []
    if cfg_val is not None and len(t_cfg) == 2:
        try:
            cf = float(cfg_val)
            if cf < float(t_cfg[0]) - 0.1 or cf > float(t_cfg[1]) + 0.1:
                sev = "critical" if (float(t_cfg[1]) <= 1.5 and cf >= 2.5) else "warning"
                _flag(
                    sev, "cfg_mismatch",
                    f"Active CFG {cf} is outside {matrix_dict['display_name']} target range {t_cfg[0]}-{t_cfg[1]}.",
                    f"Set CFG to {matrix_dict['baseline_cfg']} (target {t_cfg[0]}-{t_cfg[1]}).",
                )
        except Exception:
            pass

    s_steps = matrix_dict.get("standard_steps") or []
    if steps_val is not None and len(s_steps) == 2:
        try:
            st = int(steps_val)
            if st < int(s_steps[0]) or st > int(s_steps[1]):
                sev = "critical" if (int(s_steps[1]) <= 8 and st >= 16) else "warning"
                _flag(
                    sev, "steps_mismatch",
                    f"Active steps={st} is outside {matrix_dict['display_name']} range {s_steps[0]}-{s_steps[1]}.",
                    f"Set steps to {matrix_dict['baseline_steps']} (standard {s_steps[0]}-{s_steps[1]}).",
                )
        except Exception:
            pass

    if sampler_val:
        base_s = str(matrix_dict.get("baseline_sampler") or "").lower()
        is_flowmatch = matrix_dict.get("flowmatch_shift") is not None
        if is_flowmatch and ("ancestral" in sampler_val or sampler_val.endswith("_a") or scheduler_val == "karras"):
            _flag(
                "warning", "sampler_mismatch",
                f"Sampler/scheduler '{sampler_val}/{scheduler_val or 'default'}' conflicts with FlowMatch DiT '{matrix_dict['display_name']}'.",
                f"Use '{base_s}' with '{matrix_dict.get('baseline_scheduler') or 'simple'}' scheduler.",
            )

    if not matrix_dict.get("prompt_weighting_supported", True) and re.search(r"\([^():]+:[0-9.]+\)", pos_prompt):
        _flag(
            "warning", "dialect_mismatch",
            f"Parenthetical weights `(token:1.x)` detected in prompt for DiT model '{matrix_dict['display_name']}'.",
            "Remove `(tag:weight)` syntax and describe emphasis in natural prose.",
        )

    if matrix_dict.get("conditioning_mode") == "single" and neg_prompt.strip():
        _flag(
            "info", "negative_prompt_ignored",
            f"Negative prompt is populated, but '{matrix_dict['display_name']}' uses single conditioning (CFG ~1.0).",
            "Clear negative prompt or rely on positive phrasing.",
        )

    if "pony" in family_key and pos_prompt.strip() and "score_9" not in pos_prompt.lower():
        _flag(
            "warning", "dialect_mismatch",
            "Pony checkpoint active without `score_9, score_8_up` quality tokens in prompt.",
            "Prepend Pony quality tags (`score_9, score_8_up, score_7_up`) to the positive prompt.",
        )

def _check_active_loras(
    family_key: str,
    active_loras: List[Dict[str, Any]],
    pos_prompt: str,
    allow_online: bool,
    mismatches: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    def _flag(severity: str, category: str, message: str, fix: str) -> None:
        mismatches.append({"severity": severity, "category": category, "message": message, "fix": fix})

    inspected_loras: List[Dict[str, Any]] = []
    global_char_loras: List[str] = []
    global_weight_sum = 0.0
    seen_lora_names: Dict[str, int] = {}

    for l_entry in active_loras:
        lname = l_entry["name"]
        lstack = l_entry["stack"]
        lwt = float(l_entry.get("weight", 1.0))
        seen_lora_names[lname.lower()] = seen_lora_names.get(lname.lower(), 0) + 1
        if lstack == "global":
            global_weight_sum += abs(lwt)
            cls_low = str(l_entry.get("classification") or "").lower()
            if "char" in cls_low or "subject" in cls_low:
                global_char_loras.append(lname)

        lmeta = inspect_asset_metadata(lname, asset_type="lora", allow_online=allow_online)
        if not lmeta["base_model"] and l_entry.get("arch"):
            lmeta["base_model"] = l_entry["arch"]
            if callable(detect_asset_family):
                lmeta["family"] = detect_asset_family(lname, base_model=lmeta["base_model"])
        inspected_loras.append({
            "name": lname,
            "stack": lstack,
            "weight": lwt,
            "target_box": l_entry.get("target_box", 0),
            "family": lmeta["family"],
            "base_model": lmeta["base_model"],
            "triggers": lmeta["triggers"],
            "recommended_weight": lmeta.get("recommended_weight"),
            "creator_notes": lmeta["creator_notes"][:220],
            "lookup_source": lmeta["lookup_source"],
            "online_error": lmeta.get("online_error"),
        })

        compat_ok, compat_kind = _families_compatible(family_key, lmeta["family"])
        if not compat_ok:
            sev = "critical" if compat_kind == "hard_mismatch" else "warning"
            _flag(
                sev, "lora_family_mismatch",
                f"LoRA '{lname}' is trained for '{lmeta['family']}' ({lmeta['base_model'] or 'detected'}) but active checkpoint is '{family_key}'.",
                f"Disable/swap '{lname}' for a '{family_key}'-compatible LoRA or switch checkpoint.",
            )

        rec_w = lmeta.get("recommended_weight")
        if isinstance(rec_w, list) and len(rec_w) == 2:
            if lwt > float(rec_w[1]) + 0.15 or lwt < float(rec_w[0]) - 0.15:
                _flag(
                    "warning", "lora_weight_out_of_range",
                    f"LoRA '{lname}' weight is {lwt}, outside creator-recommended range {rec_w[0]}-{rec_w[1]}.",
                    f"Adjust '{lname}' weight to {rec_w[0]}-{rec_w[1]}.",
                )
        elif lwt > 1.25:
            _flag(
                "warning", "lora_weight_high",
                f"LoRA '{lname}' weight is very high ({lwt}), which often causes frying/artifacts.",
                f"Lower '{lname}' weight toward 0.7-1.0.",
            )
        elif lwt <= 0.0:
            _flag(
                "info", "lora_weight_zero",
                f"LoRA '{lname}' is enabled with weight {lwt} (no effect).",
                f"Raise weight or disable '{lname}'.",
            )

        auto_trigs = set(t.lower() for t in (l_entry.get("selected_triggers") or []) if t)
        if l_entry.get("primary_anchor"):
            auto_trigs.add(str(l_entry["primary_anchor"]).strip().lower())
        if lmeta["triggers"]:
            has_any = any(
                (t.lower() in pos_prompt.lower()) or (t.lower() in auto_trigs)
                for t in lmeta["triggers"][:4]
            )
            if not has_any:
                _flag(
                    "warning", "missing_trigger_word",
                    f"LoRA '{lname}' trigger(s) {lmeta['triggers'][:3]} are missing from prompt and auto-injected triggers.",
                    f"Enable trigger word(s) on '{lname}' in SSG LoRA Toolbox so the bus auto-injects them.",
                )

    for dup_name, cnt in seen_lora_names.items():
        if cnt > 1:
            _flag("warning", "duplicate_lora", f"LoRA '{dup_name}' is loaded {cnt} times.", "Remove duplicate LoRA entry.")
    if len(global_char_loras) >= 2:
        _flag(
            "warning", "conflicting_character_loras",
            f"Multiple character/subject LoRAs stacked on Global ({', '.join(global_char_loras)}) — causes identity bleed.",
            "Move character LoRAs to the Regional stack (Boxes 1-6) in SSG LoRA Toolbox.",
        )
    if global_weight_sum > 2.2 and len([x for x in active_loras if x["stack"] == "global"]) >= 3:
        _flag(
            "warning", "heavy_lora_stack",
            f"Combined Global LoRA weight is high ({round(global_weight_sum, 2)}), risking over-baked/muddy details.",
            "Reduce individual LoRA weights or disable competing style/concept LoRAs.",
        )
    return inspected_loras

def diagnose_generation(
    supervisor: Optional[Any] = None,
    lane: int = 1,
    graph_context: Optional[Dict[str, Any]] = None,
    allow_online: bool = True,
    focus: str = "",
) -> Dict[str, Any]:
    """
    Full generation diagnosis pipeline for Design Mode:
    1. Inspects live rig state (checkpoint, active LoRAs, workflow settings, prompts).
    2. Inspects local sidecars + .safetensors headers (fast/offline first), falling back to
       Civitai public API if local metadata is missing/incomplete.
    3. Compares active workflow settings against creator specs + SSG_MODEL_MATRIX guardrails
       and returns structured mismatches (critical / warning / info) with actionable fixes.
    """
    rig = lookup_rig_state(supervisor=supervisor, lane=lane, graph_context=graph_context, include_logs=True, max_logs=6)
    model_name = rig["model"]["model_name"]
    if model_name == "(unknown)":
        model_name = ""
    family_key = rig["model"]["family_key"]
    ws = rig["workflow_settings"]
    pos_prompt = str((rig.get("prompts") or {}).get("positive_preview") or "")
    neg_prompt = str((rig.get("prompts") or {}).get("negative_preview") or "")
    active_loras = rig.get("active_loras") or []

    ckpt_meta = inspect_asset_metadata(model_name, asset_type="model", allow_online=allow_online) if model_name else None
    if ckpt_meta and ckpt_meta.get("family") not in ("", "unknown") and family_key in ("", "unknown", "sdxl_base"):
        family_key = ckpt_meta["family"]
    matrix_spec = get_model_family_spec(family_key)
    matrix_dict = _spec_to_compact_dict(family_key, matrix_spec) if matrix_spec is not None else None

    mismatches: List[Dict[str, Any]] = []
    _check_workflow_vs_matrix(family_key, matrix_dict, ws, pos_prompt, neg_prompt, mismatches)
    inspected_loras = _check_active_loras(family_key, active_loras, pos_prompt, allow_online, mismatches)

    sev_order = {"critical": 0, "warning": 1, "info": 2}
    mismatches.sort(key=lambda m: sev_order.get(m["severity"], 3))
    crit_cnt = sum(1 for m in mismatches if m["severity"] == "critical")
    warn_cnt = sum(1 for m in mismatches if m["severity"] == "warning")
    summary = (
        f"Diagnosed lane {lane} ({family_key}, {len(active_loras)} active LoRA(s)): "
        f"{crit_cnt} critical, {warn_cnt} warning(s), {len(mismatches)} total finding(s)."
        if mismatches
        else f"Diagnosed lane {lane} ({family_key}, {len(active_loras)} active LoRA(s)): no mismatches detected."
    )
    fix_bundle = build_fix_it_bundle(
        mismatches=mismatches,
        matrix_dict=matrix_dict,
        inspected_loras=inspected_loras,
        lane=lane,
        pos_prompt=pos_prompt,
        family_key=family_key,
    )
    return {
        "ok": True,
        "tool": "diagnose_generation",
        "lane": int(lane),
        "focus": str(focus or ""),
        "active_family": family_key,
        "checkpoint": ckpt_meta,
        "matrix_guardrails": matrix_dict,
        "workflow_settings": ws,
        "inspected_loras": inspected_loras,
        "mismatches": mismatches,
        "fix_it_bundle": fix_bundle,
        "last_error": rig.get("last_error"),
        "summary": summary,
        "actions": [],
    }

# ==========================================================================
# 4. DESIGN-MODE ON-DEMAND TOOL SCHEMAS (MODEL-AGNOSTIC ROLE)
# ==========================================================================

DESIGN_READONLY_TOOLS = frozenset({
    "lookup_model_matrix",
    "lookup_rig_state",
    "lookup_node_info",
    "lookup_ssg_help",
    "diagnose_generation",
})

DESIGN_LOOKUP_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_model_matrix",
            "description": (
                "On-demand lookup for exact SSG Model Matrix steps, CFG, sampler, scheduler, "
                "prompt dialect, and caps for a specific model family (or active family if omitted)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "family": {"type": "string", "description": "Model family key or keyword (e.g. illustrious_finetune, flux_dev, pony_v6, list)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_rig_state",
            "description": (
                "On-demand lookup for current live rig state: loaded checkpoint, active LoRAs "
                "(Global/Regional/Detailer), workflow sampling settings, last error, and recent logs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "lane": {"type": "integer", "description": "Bus lane number (default 1)."},
                    "include_logs": {"type": "boolean", "description": "Include recent terminal/run log lines (default true)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_node_info",
            "description": (
                "On-demand lookup for detailed parameters, bus wiring, and troubleshooting tips "
                "for a specific Pack 1 or Pack 2 SSG node."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "node_name": {"type": "string", "description": "SSG node name or alias (e.g. Hold My Beer, Catfishin, Smart Vault, SSG LoRA Toolbox)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_ssg_help",
            "description": (
                "Offline lookup over the SSG Assistant Knowledge Library (data/assistant_kb/) with "
                "fallback search across SSG manuals (data/manuals/). Use for how-to, troubleshooting, "
                "checks, gotchas, and recommended SSG settings."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Troubleshooting symptom, control name, or question (e.g. ControlNet drift end_step, Mode A vs Mode B, Master Reset)."},
                    "module": {"type": "string", "description": "Optional SSG module key (e.g. puppeteer, copycat, hold_my_beer, catfishin, lip_service, spit_shine, model_omnibus, mug_shot, money_shot, general_suite)."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "diagnose_generation",
            "description": (
                "Diagnose why a generation is failing or looking wrong. Inspects the loaded checkpoint "
                "and every active LoRA (local sidecars + .safetensors metadata first, Civitai API fallback), "
                "compares active workflow settings against creator specs + Model Matrix guardrails, and flags mismatches."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "lane": {"type": "integer", "description": "Bus lane number (default 1)."},
                    "allow_online": {"type": "boolean", "description": "Allow online Civitai API fallback when local metadata is missing (default true)."},
                    "focus": {"type": "string", "description": "Optional user symptom (e.g. fried colors, wrong face, blurry, LoRA not showing)."},
                },
                "required": [],
            },
        },
    },
]

# ==========================================================================
# 5. BRIEF 2: ONE-CLICK "FIX IT" BUNDLES & CASUAL INTENT TRANSLATION
# ==========================================================================

_UNDO_INTENT_RE = re.compile(
    r"^\s*(?:please\s+)?(?:undo(?:\s+that|\s+it|\s+last(?:\s+edit|\s+change)?)?|"
    r"go\s+back|revert(?:\s+that|\s+it)?|roll\s*back(?:\s+that)?|put\s+it\s+back)\s*[.!?]*$",
    re.IGNORECASE,
)
_WASHED_OR_FRIED_RE = re.compile(
    r"\b(?:washed\s*out|too\s+pale|flat\s+colors?|low\s+contrast|faded\s+look|"
    r"fried|over[\s-]*cooked|burnt|deep[\s-]*fried|crunchy|over[\s-]*saturated|"
    r"looks?\s+(?:bad|weird|wrong|blurry|muddy|soft|messed\s+up|broken)|why\s+does\s+(?:it|she|he|this)\s+look)\b",
    re.IGNORECASE,
)
_FACE_SHARPER_RE = re.compile(
    r"\b(?:make|get|keep)\s+(?:the\s+|her\s+|his\s+|their\s+)?face\s+(?:sharper|crisper|cleaner|better|clearer|fixed)\b|"
    r"\b(?:sharpen|fix|clean\s+up|detail)\s+(?:the\s+|her\s+|his\s+|their\s+)?face\b",
    re.IGNORECASE,
)
_MOVE_SIDE_RE = re.compile(
    r"\b(?:put|move|place|shift|slide)\s+(?P<subj>him|her|the\s+guy|the\s+man|the\s+boy|the\s+girl|the\s+woman|them|box\s*#?[1-6]|character\s*#?[1-6])\s+"
    r"(?:on|to|over\s+to)\s+the\s+(?P<side>left|right|center|middle)\b",
    re.IGNORECASE,
)


def build_fix_it_bundle(
    mismatches: List[Dict[str, Any]],
    matrix_dict: Optional[Dict[str, Any]] = None,
    inspected_loras: Optional[List[Dict[str, Any]]] = None,
    lane: int = 1,
    pos_prompt: str = "",
    family_key: str = "",
) -> Optional[Dict[str, Any]]:
    """Converts diagnose_generation findings into a confirmation-gated action bundle (never auto-applies)."""
    if not mismatches:
        return None
    items: List[Dict[str, Any]] = []
    actions: List[Dict[str, Any]] = []
    mat = matrix_dict if isinstance(matrix_dict, dict) else {}
    loras = inspected_loras if isinstance(inspected_loras, list) else []
    samp_upd: Dict[str, Any] = {}

    for m in mismatches:
        cat = str(m.get("category") or "")
        sev = str(m.get("severity") or "info")
        msg = str(m.get("message") or "")
        msg_low = msg.lower()
        if cat == "cfg_mismatch" and mat.get("baseline_cfg") is not None:
            samp_upd["cfg"] = mat["baseline_cfg"]
            items.append({"category": cat, "severity": sev, "description": f"Set CFG -> {mat['baseline_cfg']}"})
        elif cat == "steps_mismatch" and mat.get("baseline_steps") is not None:
            samp_upd["steps"] = int(mat["baseline_steps"])
            items.append({"category": cat, "severity": sev, "description": f"Set steps -> {int(mat['baseline_steps'])}"})
        elif cat == "sampler_mismatch" and mat.get("baseline_sampler"):
            samp_upd["sampler_name"] = mat["baseline_sampler"]
            if mat.get("baseline_scheduler"):
                samp_upd["scheduler"] = mat["baseline_scheduler"]
            items.append({"category": cat, "severity": sev, "description": f"Switch sampler -> {mat['baseline_sampler']}/{mat.get('baseline_scheduler') or 'simple'}"})
        elif cat == "negative_prompt_ignored":
            actions.append({"type": "set_lip_prompt", "negative": "", "clear": True})
            items.append({"category": cat, "severity": sev, "description": "Clear ignored negative prompt"})
        elif cat == "dialect_mismatch":
            if "pony" in str(family_key or "").lower() and pos_prompt and "score_9" not in pos_prompt.lower():
                actions.append({"type": "set_lip_prompt", "positive": f"score_9, score_8_up, score_7_up, {pos_prompt.strip()}"})
                items.append({"category": cat, "severity": sev, "description": "Prepend Pony quality tags"})
            elif pos_prompt and re.search(r"\([^():]+:[0-9.]+\)", pos_prompt):
                actions.append({"type": "set_lip_prompt", "positive": re.sub(r"\(\s*([^():]+?)\s*:\s*[0-9.]+\s*\)", r"\1", pos_prompt)})
                items.append({"category": cat, "severity": sev, "description": "Strip unsupported (tag:weight) syntax"})
        elif cat in ("lora_weight_out_of_range", "lora_weight_high"):
            for li in loras:
                ln = str(li.get("name") or "")
                if ln and ln.lower() in msg_low:
                    rec = li.get("recommended_weight")
                    tw = round(0.5 * (float(rec[0]) + float(rec[1])), 2) if (isinstance(rec, list) and len(rec) == 2) else 0.85
                    actions.append({"type": "manage_lora", "action": "set_weight", "name": ln, "weight": tw})
                    items.append({"category": cat, "severity": sev, "description": f"Set LoRA '{ln}' weight -> {tw}"})
                    break
        elif cat == "lora_family_mismatch":
            for li in loras:
                ln = str(li.get("name") or "")
                if ln and ln.lower() in msg_low:
                    actions.append({"type": "manage_lora", "action": "toggle", "name": ln, "enabled": False})
                    items.append({"category": cat, "severity": sev, "description": f"Disable mismatched LoRA '{ln}'"})
                    break
        elif m.get("fix"):
            items.append({"category": cat or "info", "severity": sev, "description": str(m["fix"])})

    if samp_upd:
        actions.insert(0, {"type": "set_sampler_params", "lane": int(lane), **samp_upd})
    if not actions:
        return None
    return {
        "ok": True,
        "proposal_type": "fix_it_bundle",
        "requires_confirmation": True,
        "confirmed": False,
        "lane": int(lane),
        "title": f"Fix It Bundle ({len(actions)} change{'s' if len(actions) != 1 else ''})",
        "summary": "; ".join(i["description"] for i in items[:5]),
        "items": items,
        "actions": actions,
    }


def _resolve_regional_box_for_casual_subject(
    subj_text: str,
    boxes: List[Dict[str, Any]],
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Matches a casual pronoun/ref ('him', 'her', 'box 2') to a regional box or returns one clarifying question."""
    low = str(subj_text or "").strip().lower()
    if not boxes:
        return None, "There are no regional boxes yet — want me to set up a 2-character cast first?"

    m_num = re.search(r"([1-6])", low)
    if m_num:
        bid = int(m_num.group(1))
        for b in boxes:
            if int(b.get("id", 0) or 0) == bid:
                return b, None
        return None, f"I don't see Box {bid} active (I see {len(boxes)} box(es)). Which box should I move?"

    wants_male = any(w in low for w in ("him", "guy", "man", "boy"))
    wants_female = any(w in low for w in ("her", "girl", "woman"))
    if wants_male or wants_female:
        target_g = "male" if wants_male else "female"
        hits = []
        for b in boxes:
            blob = f"{b.get('gender', '')} {b.get('actor', '')} {b.get('prompt', '')}".lower()
            if target_g == "male" and re.search(r"\b(?:male|man|boy|1boy|guy)\b", blob):
                hits.append(b)
            elif target_g == "female" and re.search(r"\b(?:female|woman|girl|1girl)\b", blob):
                hits.append(b)
        if len(hits) == 1:
            return hits[0], None
        if len(hits) > 1:
            ids = ", ".join(f"Box {b.get('id', i + 1)}" for i, b in enumerate(hits))
            return None, f"Multiple {target_g} characters are active ({ids}). Which box did you mean?"

    if len(boxes) == 1:
        return boxes[0], None
    ids = ", ".join(f"Box {b.get('id', i + 1)}" for i, b in enumerate(boxes))
    return None, f"You have {len(boxes)} characters active ({ids}). Which box should I move?"


def clarify_ambiguous_asset_matches(query: str, matches: List[Dict[str, Any]], asset_label: str = "file") -> Optional[str]:
    """Returns one short clarifying question when a vague search yields multiple distinct matches."""
    if not matches or len(matches) < 2:
        return None
    q_low = str(query or "").strip().lower()
    for m in matches:
        rel = str(m.get("rel_path") or "").replace("\\", "/")
        if os.path.splitext(os.path.basename(rel))[0].lower() == q_low or rel.lower() == q_low:
            return None
    names = [os.path.basename(str(m.get("rel_path") or "")) for m in matches[:3] if m.get("rel_path")]
    if len(names) < 2:
        return None
    return f"I found {len(matches)} {asset_label}s matching '{query}': {', '.join(names)}. Which one should I use?"


def translate_casual_intent(
    command_text: str,
    *,
    lane: int = 1,
    bus_snap: Optional[Dict[str, Any]] = None,
    graph_context: Optional[Dict[str, Any]] = None,
    supervisor: Optional[Any] = None,
    asset_index: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    """
    Translates layman/casual phrasing ('make her face sharper', 'she looks washed out',
    'put him on the left', 'undo that') into safe structured plans.
    Returns None if not a casual shortcut so normal command/LLM routing runs unchanged.
    """
    cmd = str(command_text or "").strip()
    if not cmd:
        return None
    low = cmd.lower()
    snap = bus_snap if isinstance(bus_snap, dict) else {}
    gctx = graph_context if isinstance(graph_context, dict) else {}
    boxes = list(gctx.get("regional_boxes") or snap.get("regional_boxes") or [])

    if _UNDO_INTENT_RE.match(cmd):
        return {
            "ok": True, "matched": True, "intent": "undo_last_edit",
            "lane": int(lane), "banner": "UNDOING LAST EDIT...",
            "actions": [{"type": "undo_last_edit", "lane": int(lane)}],
            "reply": "Rolling back the last Assistant prompt/chip/LoRA edit.",
            "spoken_reply": "Undoing the last edit.",
        }

    if _WASHED_OR_FRIED_RE.search(low):
        diag = diagnose_generation(supervisor=supervisor, lane=lane, graph_context=gctx, allow_online=False, focus=cmd)
        bundle = diag.get("fix_it_bundle")
        if bundle:
            return {
                "ok": True, "matched": True, "intent": "fix_it_proposal",
                "lane": int(lane), "banner": f"FIX PROPOSAL ({len(bundle['actions'])})",
                "requires_confirmation": True, "proposal": bundle,
                "diagnosis": diag, "actions": [],
                "reply": (
                    f"{diag['summary']}\n"
                    f"Proposed Fix-It Bundle: {bundle['summary']}.\n"
                    "Confirm to apply (or click Apply Fix Bundle)."
                ),
                "spoken_reply": f"I found {len(diag['mismatches'])} issue(s). Say confirm to apply the fix bundle.",
            }
        return {
            "ok": True, "matched": True, "intent": "fix_it_proposal",
            "lane": int(lane), "banner": "DIAGNOSIS CLEAR",
            "diagnosis": diag, "actions": [],
            "reply": f"{diag['summary']} No automatic sampler/LoRA mismatch showed up — want me to try tightening contrast or CFG slightly?",
            "spoken_reply": "No obvious settings mismatch found. Want me to adjust contrast or CFG?",
        }

    if _FACE_SHARPER_RE.search(low):
        return {
            "ok": True, "matched": True, "intent": "casual_face_detail",
            "lane": int(lane), "banner": "CATFISHIN' FACE PASS ON",
            "actions": [
                {"type": "set_module_bypass", "target": "SSGCatfishin", "bypass": False},
                {"type": "set_catfishin_pass", "pass_name": "face", "enabled": True},
            ],
            "reply": "Enabled Catfishin' face detailing pass to sharpen facial details.",
            "spoken_reply": "Turned on Catfishin face detailer.",
        }

    m_move = _MOVE_SIDE_RE.search(cmd)
    if m_move:
        subj, side = m_move.group("subj"), m_move.group("side").lower()
        target_box, clarify_q = _resolve_regional_box_for_casual_subject(subj, boxes)
        if clarify_q or target_box is None:
            return {
                "ok": True, "matched": True, "intent": "clarify_before_guess",
                "lane": int(lane), "needs_clarification": True,
                "awaiting_followup": True, "clarifying_question": clarify_q,
                "banner": "NEED CLARIFICATION", "actions": [],
                "reply": clarify_q, "spoken_reply": clarify_q,
            }
        bid = int(target_box.get("id", 1) or 1)
        x_map = {"left": 0.25, "center": 0.50, "middle": 0.50, "right": 0.75}
        old_xy = target_box.get("anchor_xy") or [0.5, 0.44]
        new_xy = [x_map.get(side, 0.5), float(old_xy[1]) if len(old_xy) >= 2 else 0.44]
        return {
            "ok": True, "matched": True, "intent": "move_regional_box",
            "lane": int(lane), "banner": f"MOVED BOX {bid} -> {side.upper()}",
            "actions": [{"type": "move_regional_box", "box_id": bid, "anchor_xy": new_xy, "side": side}],
            "reply": f"Moved Box {bid} to the {side} (anchor x={new_xy[0]:.2f}).",
            "spoken_reply": f"Moved Box {bid} to the {side}.",
        }

    return None
