# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/pipeline.py
# Status: Standalone 5-Module SSG Bake-Off Pipeline, Deck JSON Builders & PNG Metadata Writer.
# ==========================================================================

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from .constants import (
    AUDITION_LANE,
    SSG_BACKEND_BUS,
    _normalize_rel_path,
    evict_bus_lane_domains,
    get_model_family_spec,
    torch,
)
from .discovery import (
    _detect_checkpoint_family,
    _resolve_checkpoint_root_and_path,
    resolve_checkpoint_sampling_settings,
)
from .lora_parser import parse_lora_audition_profile
from .presets_and_prompts import resolve_family_resolution, translate_preset_for_family


def _save_audition_png(image_tensor: Any, dest_path: str, meta_payload: Dict[str, Any]) -> Tuple[int, int]:
    """Saves a ComfyUI IMAGE tensor or PIL image to dest_path with embedded PNG metadata."""
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    if isinstance(image_tensor, Image.Image):
        pil_img = image_tensor.convert("RGB")
    else:
        if torch is not None and torch.is_tensor(image_tensor):
            t = image_tensor.detach()
            while t.ndim > 3:
                t = t[0]
            arr = t.float().cpu().numpy()
        elif isinstance(image_tensor, np.ndarray):
            arr = image_tensor
            while arr.ndim > 3:
                arr = arr[0]
        else:
            raise ValueError("Unsupported image output from Hold My Beer sampler.")
        if arr.dtype != np.uint8:
            max_v = float(np.max(arr)) if arr.size else 1.0
            arr = np.clip((arr * 255.0) if max_v <= 1.5 else arr, 0.0, 255.0).astype(np.uint8)
        pil_img = Image.fromarray(arr)

    clean_meta = meta_payload
    try:
        from .. import money_shot as mod_money
        clean_meta = mod_money._trim_embedded_metadata_value(meta_payload)
    except Exception:
        pass

    pnginfo = PngInfo()
    pnginfo.add_text("ssg_model_audition", json.dumps(clean_meta, separators=(",", ":"), ensure_ascii=False))
    pil_img.save(dest_path, pnginfo=pnginfo, compress_level=4)
    return pil_img.size


def _build_lora_deck_json(
    clean_lora: str,
    lora_strength: float,
    eff_triggers: List[str],
    lane: int = AUDITION_LANE,
) -> str:
    return json.dumps({
        "bus_lane": int(lane), "active_slot": "A", "master_strength": 1.0,
        "allow_incompatible": False, "auto_fetch_civitai_meta": False,
        "auto_download_civitai_preview": False,
        "slots": {"A": {
            "global_loras": [{
                "id": "audition_char_lora", "name": clean_lora, "enabled": True,
                "model_weight": float(lora_strength), "clip_weight": float(lora_strength),
                "classification": "Subject/Character",
                "triggers": eff_triggers, "selected_triggers": eff_triggers,
            }],
            "regional_loras": [], "detailer_loras": [],
        }},
    })


def _build_lip_deck_json(
    family_key: str,
    compiled_pos: str,
    negative_prompt: str,
    card_id: str,
    nsfw_enabled: bool = False,
    lane: int = AUDITION_LANE,
) -> str:
    selections = [{"card_id": card_id, "target_box": 0, "locked": True}] if card_id else []
    return json.dumps({
        "bus_lane": int(lane), "upstream_family": family_key,
        "current": {
            "upstream_family": family_key, "positive_text": compiled_pos,
            "negative_text": str(negative_prompt or ""),
            "chip_state": {
                "generator_armed": False,
                "content_rating": "NSFW" if bool(nsfw_enabled) else "SFW",
                "selections": selections,
            },
            "generator_state": {"is_armed": False},
            "regional_state": {"enabled": False, "boxes": []},
        },
    })


def _build_hmb_deck_json(family_key: str, spec: Any, lane: int = AUDITION_LANE) -> str:
    raw_shift = getattr(spec, "flowmatch_shift", None)
    raw_emb = getattr(spec, "embedded_guidance", None)
    return json.dumps({
        "bus_lane": int(lane), "target_model": family_key,
        "topology_state": "MANUAL", "v8_routing_mode": "FAST_SINGLE",
        "flowmatch_shift": float(raw_shift) if raw_shift is not None else 0.0,
        "flowmatch_shift_enabled": bool(raw_shift is not None and getattr(spec, "sampling_patcher", None)),
        "embedded_guidance": float(raw_emb) if raw_emb is not None else 0.0,
        "embedded_guidance_enabled": bool(raw_emb is not None),
    })

def _resolve_modular_pairings(omnibus_model_name: str, family_key: str) -> Tuple[str, str, str, str]:
    clip1 = clip2 = clip3 = vae_name = "None"
    if not omnibus_model_name.startswith(("Diffusion_Models/", "GGUF/")):
        return (clip1, clip2, clip3, vae_name)
    try:
        from .. import model_omnibus as mod_omnibus
        pmem = mod_omnibus.load_pairing_memory()
        rec = pmem.get(omnibus_model_name) or pmem.get(os.path.basename(omnibus_model_name)) or {}
        if isinstance(rec, dict) and rec:
            clip1 = str(rec.get("clip_name1") or "None")
            clip2 = str(rec.get("clip_name2") or "None")
            clip3 = str(rec.get("clip_name3") or "None")
            vae_name = str(rec.get("vae_name") or "None")
        if clip1 == "None" or vae_name == "None":
            sug = mod_omnibus._suggest_pairings_from_matrix(family_key)
            if isinstance(sug, dict):
                if clip1 == "None":
                    clip1 = str(sug.get("clip_name1") or "None")
                if clip2 == "None":
                    clip2 = str(sug.get("clip_name2") or "None")
                if clip3 == "None":
                    clip3 = str(sug.get("clip_name3") or "None")
                if vae_name == "None":
                    vae_name = str(sug.get("vae_name") or "None")
    except Exception:
        pass
    return (clip1, clip2, clip3, vae_name)


def execute_five_module_audition_render(
    model_rel_path: str,
    medium_spec: Dict[str, str],
    seed: int,
    positive_prompt: str = "",
    negative_prompt: str = "",
    dest_path: str = "",
    lora_name: str = "None",
    lora_strength: Optional[float] = None,
    lora_triggers: Optional[List[str]] = None,
    width_override: Optional[int] = None,
    height_override: Optional[int] = None,
    preset_id: Optional[str] = None,
    nsfw_enabled: bool = False,
    lane: int = AUDITION_LANE,
) -> Dict[str, Any]:
    """
    Executes the slim 5-module SSG pipeline on an isolated bus lane:
      Model Omnibus -> Single LoRA Toolbox -> Lip Service -> Hold My Beer -> Money Shot.
    Resolves published creator settings -> matrix fallback and native resolution automatically.
    """
    from .. import model_omnibus as mod_omnibus
    from .. import lora_toolbox as mod_lora
    from .. import lip_service as mod_lip
    from .. import hold_my_beer as mod_hmb

    t0 = time.perf_counter()
    eff_lane = int(lane)
    lane_socket = f"Lane {eff_lane}"
    evict_bus_lane_domains(eff_lane)

    model = clip = vae = pos_cond = neg_cond = image_out = latent_out = None
    try:
        norm_rel = _normalize_rel_path(model_rel_path)
        _, abs_ckpt = _resolve_checkpoint_root_and_path(norm_rel)
        prelim_family = _detect_checkpoint_family(abs_ckpt or "", norm_rel)
        omnibus_name = norm_rel if norm_rel.startswith(("Checkpoints/", "Diffusion_Models/", "GGUF/")) else f"Checkpoints/{norm_rel}"
        clip1, clip2, clip3, vae_name = _resolve_modular_pairings(omnibus_name, prelim_family)
        omnibus_cfg = json.dumps({"bus_lane": eff_lane, "auto_fetch_civitai_meta": False, "auto_download_civitai_preview": False})
        model, clip, vae, _ = mod_omnibus.SSGModelOmnibus().load_model_pipeline(
            target_socket=lane_socket, model_name=omnibus_name,
            clip_name1=clip1, clip_name2=clip2, vae_name=vae_name,
            clip_name3=clip3, deck_config=omnibus_cfg,
        )

        bus_model = SSG_BACKEND_BUS.get(eff_lane, {}).get("model", {})
        family_key = str(bus_model.get("family_key") or prelim_family or "sdxl_base")
        spec = get_model_family_spec(family_key)
        rcfg = resolve_checkpoint_sampling_settings(norm_rel, abs_ckpt or "", family_key)
        eff_w, eff_h = resolve_family_resolution(family_key, width_override or rcfg.get("width"), height_override or rcfg.get("height"))
        eff_steps, eff_cfg = int(rcfg["steps"]), float(rcfg["cfg"])
        eff_sampler, eff_scheduler = str(rcfg["sampler"]), str(rcfg["scheduler"])

        clean_lora = _normalize_rel_path(lora_name)
        eff_triggers = list(lora_triggers or [])
        eff_lora_str = 1.0 if lora_strength is None else float(lora_strength)
        if clean_lora and clean_lora != "None":
            if not eff_triggers or lora_strength is None:
                prof = parse_lora_audition_profile(clean_lora, nsfw_enabled=bool(nsfw_enabled))
                if not eff_triggers:
                    eff_triggers = list(prof.get("triggers") or [])
                if lora_strength is None:
                    eff_lora_str = float(prof.get("recommended_strength", 1.0))
            lora_deck = _build_lora_deck_json(clean_lora, eff_lora_str, eff_triggers, lane=eff_lane)
            model, clip = mod_lora.SSGLoraToolbox().apply_lora_stack(
                target_socket=lane_socket, deck_config=lora_deck,
                model=model, clip=clip, unique_id=f"ssg_audition_lora_{eff_lane}",
            )

        tr = translate_preset_for_family(
            preset_id=preset_id, family_key=family_key, nsfw_enabled=bool(nsfw_enabled),
            medium_key=medium_spec.get("key", "raw"), lora_triggers=eff_triggers,
            custom_positive=str(positive_prompt or ""),
            custom_negative=negative_prompt if negative_prompt else None,
        )
        compiled_pos, compiled_neg = tr["positive_prompt"], tr["negative_prompt"]
        lip_deck = _build_lip_deck_json(
            family_key, compiled_pos, compiled_neg, medium_spec.get("card_id", ""),
            nsfw_enabled=bool(nsfw_enabled), lane=eff_lane,
        )
        model, pos_cond, neg_cond, clip, _ = mod_lip.SSGLipService().execute(
            model=model, clip=clip, target_socket=lane_socket,
            positive_prompt=compiled_pos, negative_prompt=compiled_neg,
            deck_config=lip_deck, auto_quality=False, seed=int(seed),
            unique_id=f"ssg_audition_lip_{eff_lane}",
        )

        hmb_deck = _build_hmb_deck_json(family_key, spec, lane=eff_lane)
        image_out, latent_out = mod_hmb.SSGHoldMyBeer().execute_sampling(
            target_socket=lane_socket, hires_scale="OFF", latent_source=True,
            resolution_mode=False, resolution_preset="Manual",
            width=eff_w, height=eff_h, batch_size=1, seed=int(seed),
            steps=eff_steps, cfg=eff_cfg, sampler_name=eff_sampler,
            scheduler=eff_scheduler, denoise=1.0, deck_config=hmb_deck,
            model=model, positive=pos_cond, negative=neg_cond, clip=clip, vae=vae,
            unique_id=f"ssg_audition_hmb_{eff_lane}",
        )

        elapsed = round(time.perf_counter() - t0, 2)
        meta_payload = {
            "model": norm_rel, "family_key": family_key, "settings_source": rcfg.get("source", "matrix"),
            "preset_id": tr["preset_id"], "nsfw_enabled": bool(nsfw_enabled),
            "medium": medium_spec["key"], "medium_label": medium_spec["label"],
            "seed": int(seed), "lora_name": clean_lora or "None", "lora_strength": eff_lora_str,
            "lora_triggers": eff_triggers, "width": eff_w, "height": eff_h,
            "steps": eff_steps, "cfg": eff_cfg, "sampler": eff_sampler, "scheduler": eff_scheduler,
            "positive_prompt": compiled_pos, "negative_prompt": compiled_neg, "render_seconds": elapsed,
        }
        out_w, out_h = _save_audition_png(image_out, dest_path, meta_payload)
        return {
            "ok": True, "width": out_w, "height": out_h, "family_key": family_key,
            "settings_source": rcfg.get("source", "matrix"), "preset_id": tr["preset_id"],
            "steps": eff_steps, "cfg": eff_cfg, "sampler": eff_sampler,
            "scheduler": eff_scheduler, "lora_strength": eff_lora_str, "render_seconds": elapsed,
        }
    finally:
        model = clip = vae = pos_cond = neg_cond = image_out = latent_out = None
        evict_bus_lane_domains(eff_lane)
        SSG_BACKEND_BUS.pop(eff_lane, None)
