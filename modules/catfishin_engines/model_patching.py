# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/model_patching.py
# Status: LoRA Path Resolution, Isolated Detailer LoRA Stacking, DiT Context & FlowMatch/v-Pred Sampling Patchers for SSG Catfishin'.
# ==========================================================================

import os
import torch

import folder_paths
import comfy.sd
import comfy.utils

from ssg_prompt_core import SSG_BACKEND_BUS
from ssg_model_matrix import get_model_family_spec

try:
    from ..puppeteer_engines.controlnet_catalog import _detect_family_from_model_object
except ImportError:
    try:
        from puppeteer_engines.controlnet_catalog import _detect_family_from_model_object
    except ImportError:
        _detect_family_from_model_object = None


def _read_live_model_sampling_shift(model):
    """Reads existing model_sampling.shift from a live ComfyUI ModelPatcher if present."""
    if model is None:
        return None
    ms_obj = None
    if hasattr(model, "get_model_object"):
        try:
            ms_obj = model.get_model_object("model_sampling")
        except Exception:
            ms_obj = None
    if ms_obj is None:
        ms_obj = getattr(getattr(model, "model", None), "model_sampling", None)
    raw_shift = getattr(ms_obj, "shift", None)
    if raw_shift is None:
        return None
    try:
        return float(raw_shift)
    except (TypeError, ValueError):
        return None

def resolve_lora_path(lora_file):
    if not lora_file or lora_file == "None":
        return None

    full_p = folder_paths.get_full_path("loras", lora_file)
    if full_p and os.path.exists(full_p):
        return full_p

    lora_roots = folder_paths.get_folder_paths("loras")
    target_name = os.path.basename(lora_file)
    for r in lora_roots:
        if not os.path.exists(r):
            continue
        for root, _, files in os.walk(r):
            if target_name in files:
                cand = os.path.join(root, target_name)
                if os.path.exists(cand):
                    return cand
    return None

def apply_detailer_lora_stack(working_model, working_clip, detailer_loras, resolve_lora_path_fn=None):
    """
    Patches isolated Detailer LoRAs published by SSG LoRA Toolbox onto a cloned
    (working_model, working_clip) pair for Catfishin' crops.
    Returns immediately as a zero-overhead no-op when detailer_loras is empty.
    """
    if not detailer_loras or not isinstance(detailer_loras, list):
        return working_model, working_clip

    for d_entry in detailer_loras:
        if not isinstance(d_entry, dict):
            continue
        lora_file = d_entry.get("file") or d_entry.get("lora_name") or d_entry.get("name")
        if not lora_file or lora_file == "None":
            continue

        model_str = float(d_entry.get("model_weight", d_entry.get("strength_model", d_entry.get("str", 1.0))))
        clip_str = float(d_entry.get("clip_weight", d_entry.get("strength_clip", d_entry.get("clip", 1.0))))

        resolved_path = (resolve_lora_path_fn or resolve_lora_path)(lora_file)
        if resolved_path and os.path.exists(resolved_path):
            lora_weights = None
            try:
                lora_weights = comfy.utils.load_torch_file(resolved_path, safe_load=True)
                working_model, working_clip = comfy.sd.load_lora_for_models(
                    working_model,
                    working_clip,
                    lora_weights,
                    model_str,
                    clip_str
                )
            except Exception as e:
                print(f"[SSG Catfishin' Error] Detailer LoRA patch failure ({lora_file}): {e}")
            finally:
                del lora_weights
        else:
            print(f"[SSG Catfishin' Warning] Detailer LoRA '{lora_file}' not found on disk. Bypassing safely.")

    return working_model, working_clip

def apply_embedded_guidance(cond_payload, emb_guidance: float):
    if emb_guidance <= 0.0 or cond_payload is None:
        return cond_payload
    try:
        import node_helpers
        return node_helpers.conditioning_set_values(cond_payload, {"guidance": emb_guidance})
    except Exception:
        updated = []
        for entry in cond_payload:
            t = entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            d["guidance"] = emb_guidance
            updated.append([t, d])
        return updated

def prepare_dit_conditioning(pos_cond, neg_cond, spec, emb_guidance: float = 0.0, nag_enabled: bool = False, apply_guidance_fn=None):
    if emb_guidance > 0.0 and pos_cond is not None:
        pos_cond = (apply_guidance_fn or apply_embedded_guidance)(pos_cond, emb_guidance)

    cond_mode = str(getattr(spec, "conditioning_mode", "dual")).lower() if spec is not None else "dual"
    if cond_mode == "single" and not nag_enabled and neg_cond is not None:
        zeroed_neg = []
        for entry in neg_cond:
            t = torch.zeros_like(entry[0]) if torch.is_tensor(entry[0]) else entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            if "pooled_output" in d and torch.is_tensor(d["pooled_output"]):
                d["pooled_output"] = torch.zeros_like(d["pooled_output"])
            zeroed_neg.append([t, d])
        neg_cond = zeroed_neg

    return pos_cond, neg_cond

def resolve_dit_context(lane, parsed_salon_cfg=None, model=None):
    bus_lane_state = SSG_BACKEND_BUS.get(lane, {})
    bus_model_info = bus_lane_state.get("model", {}) if isinstance(bus_lane_state, dict) else {}
    bus_sampling_info = bus_lane_state.get("sampling", {}) if isinstance(bus_lane_state, dict) else {}

    arch_override = None
    if isinstance(parsed_salon_cfg, dict):
        raw_override = parsed_salon_cfg.get("arch_override")
        if raw_override and str(raw_override).strip().upper() != "AUTO":
            arch_override = str(raw_override).strip()

    family_key = (
        (bus_model_info.get("family_key") if isinstance(bus_model_info, dict) else None)
        or (bus_sampling_info.get("target_model") if isinstance(bus_sampling_info, dict) else None)
        or arch_override
    )
    if not family_key and model is not None and callable(_detect_family_from_model_object):
        sniffed_family = _detect_family_from_model_object(model)
        if sniffed_family:
            family_key = sniffed_family
    if not family_key:
        family_key = "sdxl_base"
    spec = get_model_family_spec(family_key)

    sampling_matches_family = (
        isinstance(bus_sampling_info, dict)
        and (not bus_sampling_info.get("target_model") or bus_sampling_info.get("target_model") == family_key)
    )
    if sampling_matches_family and bus_sampling_info.get("flowmatch_shift") is not None:
        flow_shift = float(bus_sampling_info.get("flowmatch_shift") or 0.0)
    else:
        live_shift = _read_live_model_sampling_shift(model)
        if live_shift is not None:
            flow_shift = live_shift
        else:
            flow_shift = float(getattr(spec, "flowmatch_shift", 0.0) or 0.0)

    if sampling_matches_family and bus_sampling_info.get("embedded_guidance") is not None:
        emb_guidance = float(bus_sampling_info.get("embedded_guidance") or 0.0)
    else:
        emb_guidance = float(getattr(spec, "embedded_guidance", 0.0) or 0.0)

    nag_enabled = bool(bus_sampling_info.get("nag_enabled", False)) if sampling_matches_family else False

    bus_rt_ov = bus_model_info.get("runtime_overrides") if isinstance(bus_model_info, dict) else None
    bus_samp_defs = bus_model_info.get("sampling_defaults") if isinstance(bus_model_info, dict) else None
    v_prediction = False
    ztsnr = False
    if isinstance(bus_rt_ov, dict) and bus_rt_ov.get("v_prediction"):
        v_prediction = True
        ztsnr = bool(bus_rt_ov.get("ztsnr", True))
    elif isinstance(bus_model_info, dict) and bus_model_info.get("v_prediction"):
        v_prediction = True
        ztsnr = bool(bus_model_info.get("ztsnr", True))
    elif sampling_matches_family and bus_sampling_info.get("v_prediction"):
        v_prediction = True
        ztsnr = bool(bus_sampling_info.get("ztsnr", True))
    elif isinstance(bus_samp_defs, dict) and bus_samp_defs.get("v_prediction"):
        v_prediction = True
        ztsnr = bool(bus_samp_defs.get("ztsnr", True))

    return {
        "family_key": family_key,
        "model_name": (bus_model_info.get("model_name", "") if isinstance(bus_model_info, dict) else ""),
        "spec": spec,
        "flow_shift": flow_shift,
        "emb_guidance": emb_guidance,
        "nag_enabled": nag_enabled,
        "v_prediction": v_prediction,
        "ztsnr": ztsnr,
    }

def apply_model_sampling_patchers(
    patched_model,
    spec,
    flow_shift: float = 0.0,
    width: int = 1024,
    height: int = 1024,
    v_prediction: bool = False,
    ztsnr: bool = True,
    apply_flowmatch_fn=None,
):
    if patched_model is None:
        return patched_model
    patched_model = (apply_flowmatch_fn or apply_flowmatch_shift_patcher)(
        patched_model,
        spec,
        flow_shift=flow_shift,
        width=width,
        height=height,
    )
    if bool(v_prediction):
        try:
            from comfy_extras import nodes_model_advanced
            ms_disc = getattr(nodes_model_advanced, "ModelSamplingDiscrete", None)
            if ms_disc is not None:
                zsnr_flag = bool(ztsnr)
                if hasattr(ms_disc, "execute"):
                    res = ms_disc.execute(patched_model, sampling="v_prediction", zsnr=zsnr_flag)
                    patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                elif hasattr(ms_disc, "patch"):
                    patched_model = ms_disc().patch(patched_model, "v_prediction", zsnr_flag)[0]
                print(f"[SSG Catfishin'] Applied ModelSamplingDiscrete (sampling=v_prediction, zsnr={zsnr_flag}).")
        except Exception as e:
            print(f"[SSG Catfishin' Warning] ModelSamplingDiscrete (v_prediction) patcher warning: {e}")
    return patched_model

def resolve_face_enabled(parsed_salon_cfg, extremity_cfg=None) -> bool:
    if isinstance(parsed_salon_cfg, dict) and "face_enabled" in parsed_salon_cfg:
        return bool(parsed_salon_cfg.get("face_enabled"))
    ext = extremity_cfg if isinstance(extremity_cfg, dict) else (
        parsed_salon_cfg.get("extremity_repair") if isinstance(parsed_salon_cfg, dict) else None
    )
    if isinstance(ext, dict):
        if "face_enabled" in ext:
            return bool(ext.get("face_enabled"))
        face_sub = ext.get("face")
        if isinstance(face_sub, dict) and "enabled" in face_sub:
            return bool(face_sub.get("enabled"))
    return True

def apply_flowmatch_shift_patcher(patched_model, spec, flow_shift: float = 0.0, width: int = 1024, height: int = 1024):
    if patched_model is None or spec is None:
        return patched_model
    raw_patcher = getattr(spec, "sampling_patcher", None)
    patcher_type = str(raw_patcher).strip().lower() if raw_patcher else None
    if patcher_type is None or flow_shift <= 0.0:
        return patched_model

    model_sampling_obj = None
    if hasattr(patched_model, "get_model_object"):
        try:
            model_sampling_obj = patched_model.get_model_object("model_sampling")
        except Exception:
            model_sampling_obj = None
    if model_sampling_obj is None:
        model_sampling_obj = getattr(getattr(patched_model, "model", None), "model_sampling", None)
    existing_shift = getattr(model_sampling_obj, "shift", None)
    existing_shift_differs = (
        existing_shift is not None and abs(float(existing_shift) - flow_shift) > 1e-4
    )

    shift_applied = False
    should_apply_shift = False
    try:
        from comfy_extras import nodes_model_advanced

        if patcher_type == "auraflow":
            if abs(flow_shift - 1.0) > 1e-4 or existing_shift_differs:
                should_apply_shift = True
                ms_cls = getattr(nodes_model_advanced, "ModelSamplingAuraFlow", None)
                if ms_cls is not None:
                    if hasattr(ms_cls, "execute"):
                        res = ms_cls.execute(patched_model, shift=flow_shift)
                        patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                        shift_applied = True
                    elif hasattr(ms_cls, "patch_aura"):
                        patched_model = ms_cls().patch_aura(patched_model, flow_shift)[0]
                        shift_applied = True
                    elif hasattr(ms_cls, "patch"):
                        patched_model = ms_cls().patch(patched_model, flow_shift, multiplier=1.0)[0]
                        shift_applied = True

        elif patcher_type == "sd3":
            if abs(flow_shift - 1.0) > 1e-4 or existing_shift_differs:
                should_apply_shift = True
                ms_cls = getattr(nodes_model_advanced, "ModelSamplingSD3", None)
                if ms_cls is not None:
                    if hasattr(ms_cls, "execute"):
                        res = ms_cls.execute(patched_model, shift=flow_shift)
                        patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                        shift_applied = True
                    elif hasattr(ms_cls, "patch"):
                        patched_model = ms_cls().patch(patched_model, flow_shift)[0]
                        shift_applied = True

        elif patcher_type == "flux":
            is_default_flux_shift = (
                abs(flow_shift - 1.0) <= 1e-4
                or abs(flow_shift - 1.15) <= 1e-4
            )
            if not is_default_flux_shift:
                should_apply_shift = True
                ms_cls = getattr(nodes_model_advanced, "ModelSamplingFlux", None)
                if ms_cls is not None:
                    flux_w = max(64, int(width or 1024))
                    flux_h = max(64, int(height or 1024))
                    if hasattr(ms_cls, "execute"):
                        res = ms_cls.execute(
                            patched_model,
                            max_shift=flow_shift,
                            base_shift=0.5,
                            width=flux_w,
                            height=flux_h,
                        )
                        patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                        shift_applied = True
                    elif hasattr(ms_cls, "patch"):
                        patched_model = ms_cls().patch(
                            patched_model,
                            max_shift=flow_shift,
                            base_shift=0.5,
                            width=flux_w,
                            height=flux_h,
                        )[0]
                        shift_applied = True
    except Exception as e:
        print(f"[SSG Catfishin' Warning] ModelSampling ({patcher_type}) shift patcher warning: {e}")

    if should_apply_shift and not shift_applied and hasattr(getattr(patched_model, "model", None), "set_shift"):
        try:
            patched_model.model.set_shift(flow_shift)
        except Exception:
            pass

    return patched_model
