# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/model_patchers.py
# Status: Model Patchers (FlowMatch Shift, v_prediction/ztsnr, PAG, NAG, RescaleCFG, Dynamic Thresholding), Effective Sampler CFG Resolution, Conditioning & Latent Helpers for Hold My Beer.
# ==========================================================================

import re

import comfy.utils
import nodes
import torch
import torch.nn.functional as F

from ssg_model_matrix import ModelFamilySpec
from ssg_prompt_core import encode_text_safe
from ssg_regional_engine import (
    apply_embedded_guidance,
    attach_reference_latents,
    compose_unet_spatial_conditioning,
    extract_reference_latents,
)
from ssg_sweep_telemetry import (
    record_sweep_fallback,
    record_sweep_guardrail,
    record_sweep_patcher,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"


def clean_conditioning(cond_payload):
    if cond_payload is None:
        return None
    cleaned = []
    for entry in cond_payload:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            cleaned.append([entry[0], dict(entry[1]) if isinstance(entry[1], dict) else {}])
        elif isinstance(entry, (list, tuple)) and len(entry) == 1:
            cleaned.append([entry[0], {}])
        elif torch.is_tensor(entry):
            cleaned.append([entry, {}])
    return cleaned if len(cleaned) > 0 else cond_payload


def allocate_empty_latent(spec: ModelFamilySpec, width: int, height: int, batch_size: int) -> dict:
    channels = getattr(spec, "latent_channels", 4)
    compression = getattr(spec, "spatial_compression", 8)
    if not isinstance(compression, int) or compression <= 0:
        compression = 8

    snapped_w = max(64, (width // compression) * compression)
    snapped_h = max(64, (height // compression) * compression)

    latent_w = snapped_w // compression
    latent_h = snapped_h // compression

    latent_ndim = int(getattr(spec, "latent_ndim", 4) or 4)
    if latent_ndim == 5:
        empty_tensor = torch.zeros([batch_size, channels, 1, latent_h, latent_w], dtype=torch.float32, device="cpu")
    else:
        empty_tensor = torch.zeros([batch_size, channels, latent_h, latent_w], dtype=torch.float32, device="cpu")
    return {"samples": empty_tensor}


def prepare_dit_conditioning(clean_pos, clean_neg, deck_cfg: dict, spec: ModelFamilySpec):
    raw_emb = float(deck_cfg.get("embedded_guidance", 0.0) or 0.0)
    emb_enabled = bool(deck_cfg["embedded_guidance_enabled"]) if "embedded_guidance_enabled" in deck_cfg else (raw_emb > 0.0)
    emb_guidance = raw_emb if emb_enabled else 0.0
    if emb_guidance > 0.0 and clean_pos is not None:
        clean_pos = apply_embedded_guidance(clean_pos, emb_guidance)

    nag_enabled = bool(deck_cfg.get("nag_enabled", False))
    cond_mode = str(getattr(spec, "conditioning_mode", "dual")).lower()
    negative_zeroed = False

    if cond_mode == "single" and not nag_enabled and clean_neg is not None:
        zeroed_neg = []
        for entry in clean_neg:
            t = torch.zeros_like(entry[0]) if torch.is_tensor(entry[0]) else entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            if "pooled_output" in d and torch.is_tensor(d["pooled_output"]):
                d["pooled_output"] = torch.zeros_like(d["pooled_output"])
            zeroed_neg.append([t, d])
        clean_neg = zeroed_neg
        negative_zeroed = True

    return clean_pos, clean_neg, emb_guidance, negative_zeroed


def effective_sampler_cfg(patched_model, exec_cfg: float, lane=None) -> float:
    if getattr(patched_model, "_ssg_nag_cfg_fallback", False) and exec_cfg <= 1.0:
        if lane is not None:
            record_sweep_guardrail(
                lane,
                "hold_my_beer.cfg",
                "nag_cfg1_bump",
                f"NAG post-CFG fallback forced CFG {exec_cfg} -> 1.0001 to keep uncond branch active.",
                kind="override",
            )
        return 1.0001
    return exec_cfg



def apply_flowmatch_shift_patcher(patched_model, deck_cfg: dict, spec: ModelFamilySpec, width: int = 1024, height: int = 1024, lane=None):
    raw_flow_shift = float(deck_cfg.get("flowmatch_shift", 0.0) or 0.0)
    flow_enabled = bool(deck_cfg["flowmatch_shift_enabled"]) if "flowmatch_shift_enabled" in deck_cfg else (raw_flow_shift > 0.0)
    flow_shift = raw_flow_shift if flow_enabled else 0.0
    raw_patcher = getattr(spec, "sampling_patcher", None)
    patcher_type = str(raw_patcher).strip().lower() if raw_patcher else None

    # Wan 2.1 / 2.2 dynamic bucket shift: 5.0 for 480p buckets (<= 832x480), 8.0 for 720p buckets (>= 1280x720)
    target_lora_key = str(getattr(spec, "target_lora_key", "") or "").lower().strip()
    if target_lora_key == "wan" and patcher_type == "sd3":
        px_area = int(width or 0) * int(height or 0)
        spec_default_shift = float(getattr(spec, "flowmatch_shift", 8.0) or 8.0)
        user_custom_shift = flow_enabled and flow_shift > 0.0 and abs(flow_shift - spec_default_shift) > 1e-4 and abs(flow_shift - 5.0) > 1e-4 and abs(flow_shift - 8.0) > 1e-4
        if not user_custom_shift and px_area > 0:
            if px_area <= (832 * 480):
                flow_shift = 5.0
            elif px_area >= (1280 * 720):
                flow_shift = 8.0
            elif flow_shift <= 0.0:
                flow_shift = spec_default_shift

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
                    if shift_applied:
                        record_sweep_patcher(lane, f"ModelSamplingAuraFlow(shift={flow_shift:.2f})")
                        print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Applied ModelSamplingAuraFlow (shift={flow_shift:.2f}, multiplier=1.0x).")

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
                    if shift_applied:
                        record_sweep_patcher(lane, f"ModelSamplingSD3(shift={flow_shift:.2f})")
                        print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Applied ModelSamplingSD3 (shift={flow_shift:.2f}, multiplier=1000x).")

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
                    if shift_applied:
                        record_sweep_patcher(lane, f"ModelSamplingFlux(max_shift={flow_shift:.2f},{flux_w}x{flux_h})")
                        print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Applied ModelSamplingFlux (max_shift={flow_shift:.2f}, {flux_w}x{flux_h}).")
    except Exception as e:
        print(f"{AW_BLUE}[SSG HMB Warning]{AW_RESET} ModelSampling ({patcher_type}) shift patcher warning: {e}")

    if should_apply_shift and not shift_applied and hasattr(getattr(patched_model, "model", None), "set_shift"):
        try:
            patched_model.model.set_shift(flow_shift)
        except Exception:
            pass

    return patched_model


def apply_advanced_model_patchers(model, deck_cfg: dict, spec: ModelFamilySpec, width: int = 1024, height: int = 1024, lane=None):
    if model is None:
        return None
    patched_model = model.clone()

    # 1. FlowMatch Shift — Strictly respect spec.sampling_patcher
    patched_model = apply_flowmatch_shift_patcher(patched_model, deck_cfg, spec, width=width, height=height, lane=lane)

    # 1b. Discrete v_prediction + ztsnr override (NoobAI / RouWei v-pred checkpoints)
    if bool(deck_cfg.get("v_prediction", False)):
        try:
            from comfy_extras import nodes_model_advanced
            ms_disc = getattr(nodes_model_advanced, "ModelSamplingDiscrete", None)
            if ms_disc is not None:
                zsnr_flag = bool(deck_cfg.get("ztsnr", True))
                if hasattr(ms_disc, "execute"):
                    res = ms_disc.execute(patched_model, sampling="v_prediction", zsnr=zsnr_flag)
                    patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                elif hasattr(ms_disc, "patch"):
                    patched_model = ms_disc().patch(patched_model, "v_prediction", zsnr_flag)[0]
                record_sweep_patcher(lane, f"ModelSamplingDiscrete(v_prediction,zsnr={zsnr_flag})")
                print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Applied ModelSamplingDiscrete (sampling=v_prediction, zsnr={zsnr_flag}).")
        except Exception as e:
            record_sweep_fallback(lane, "hold_my_beer.patcher", "patcher_warning", f"ModelSamplingDiscrete failed: {e}")
            print(f"{AW_BLUE}[SSG HMB Warning]{AW_RESET} ModelSamplingDiscrete (v_prediction) patcher warning: {e}")

    # 2. PAG (PerturbedAttentionGuidance - Native comfy_extras)
    raw_pag_scale = float(deck_cfg.get("pag_scale", 0.0) or 0.0)
    pag_enabled = bool(deck_cfg["pag_enabled"]) if "pag_enabled" in deck_cfg else (raw_pag_scale > 0.0)
    pag_scale = raw_pag_scale if pag_enabled else 0.0
    if pag_scale > 0.0:
        try:
            from comfy_extras import nodes_pag
            pag_cls = getattr(nodes_pag, "PerturbedAttentionGuidance", None)
            if pag_cls is not None:
                if hasattr(pag_cls, "execute"):
                    res = pag_cls.execute(patched_model, pag_scale=pag_scale)
                    patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                elif hasattr(pag_cls, "patch"):
                    patched_model = pag_cls().patch(patched_model, pag_scale)[0]
                record_sweep_patcher(lane, f"PAG(scale={pag_scale:.2f})")
                print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Applied PerturbedAttentionGuidance (scale={pag_scale:.2f}).")
        except Exception as e:
            record_sweep_fallback(lane, "hold_my_beer.patcher", "patcher_skipped", f"PAG skipped: {e}")
            print(f"{AW_BLUE}[SSG HMB Warning]{AW_RESET} PAG patch skipped: {e}")

    # 3. NAG (Normalized Attention Guidance for CFG=1.0 Distilled DiTs)
    nag_enabled = bool(deck_cfg.get("nag_enabled", False))
    nag_scale = float(deck_cfg.get("nag_scale", 5.0))
    nag_alpha = float(deck_cfg.get("nag_alpha", 0.25))
    nag_tau = float(deck_cfg.get("nag_tau", 2.5))
    nag_native_applied = False
    if nag_enabled and nag_scale > 0.0:
        nag_cls = None
        nag_source = None
        try:
            from comfy_extras import nodes_nag
            nag_cls = getattr(nodes_nag, "NAG", None) or getattr(nodes_nag, "NormalizedAttentionGuidance", None)
            if nag_cls is not None:
                nag_source = "comfy_extras.nodes_nag"
        except Exception:
            nag_cls = None

        if nag_cls is None:
            try:
                mappings = getattr(nodes, "NODE_CLASS_MAPPINGS", {}) or {}
                for cand_key in ("NAG", "NormalizedAttentionGuidance", "ApplyNAG"):
                    cand_cls = mappings.get(cand_key)
                    if cand_cls is not None and getattr(cand_cls, "RETURN_TYPES", None) == ("MODEL",):
                        nag_cls = cand_cls
                        nag_source = f"external:{cand_key}"
                        break
            except Exception:
                nag_cls = None

        if nag_cls is not None:
            try:
                if hasattr(nag_cls, "execute"):
                    res = nag_cls.execute(patched_model, nag_scale=nag_scale, nag_alpha=nag_alpha, nag_tau=nag_tau)
                    patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                    nag_native_applied = True
                elif hasattr(nag_cls, "patch"):
                    patched_model = nag_cls().patch(patched_model, nag_scale, nag_alpha, nag_tau)[0]
                    nag_native_applied = True
                else:
                    fn_name = getattr(nag_cls, "FUNCTION", None)
                    if fn_name and hasattr(nag_cls, fn_name):
                        res = getattr(nag_cls(), fn_name)(patched_model, nag_scale, nag_alpha, nag_tau)
                        patched_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (patched_model,))[0]
                        nag_native_applied = True
            except Exception as e:
                print(f"{AW_BLUE}[SSG HMB Warning]{AW_RESET} Native/external NAG ({nag_source}) failed, using post-CFG fallback: {e}")
                nag_native_applied = False

        if nag_native_applied:
            record_sweep_patcher(lane, f"NAG_native({nag_source},scale={nag_scale:.2f})")
            print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Engaged native NAG via {nag_source} (scale={nag_scale:.2f}, alpha={nag_alpha:.2f}, tau={nag_tau:.2f}).")

    # 4. Rescale CFG, Dynamic Thresholding, & Native Post-CFG NAG Fallback
    is_classic_unet = (int(getattr(spec, "latent_channels", 4) or 4) == 4 and getattr(spec, "flowmatch_shift", None) is None)
    raw_rescale = float(deck_cfg.get("rescale_cfg", 0.0) or 0.0)
    rescale_enabled = bool(deck_cfg["rescale_cfg_enabled"]) if "rescale_cfg_enabled" in deck_cfg else (raw_rescale > 0.0)
    rescale_factor = raw_rescale if (is_classic_unet and rescale_enabled) else 0.0
    dyn_threshold = bool(deck_cfg.get("dyn_threshold_enabled", False)) and is_classic_unet
    mimic_scale = float(deck_cfg.get("mimic_scale", 7.0))
    threshold_percentile = float(deck_cfg.get("threshold_percentile", 0.995))
    use_nag_cfg_fallback = (nag_enabled and nag_scale > 0.0 and not nag_native_applied)
    patched_model._ssg_nag_cfg_fallback = bool(use_nag_cfg_fallback)
    if rescale_factor > 0.0:
        record_sweep_patcher(lane, f"RescaleCFG({rescale_factor:.2f})")
    if dyn_threshold:
        record_sweep_patcher(lane, f"DynamicThresholding(mimic={mimic_scale:.1f})")
    if use_nag_cfg_fallback:
        record_sweep_patcher(lane, f"NAG_post_CFG_fallback(scale={nag_scale:.2f})")
        record_sweep_fallback(lane, "hold_my_beer.patcher", "nag_fallback", f"Using post-CFG NAG fallback (scale={nag_scale:.2f}, alpha={nag_alpha:.2f}, tau={nag_tau:.2f}).")

    if rescale_factor > 0.0 or dyn_threshold or use_nag_cfg_fallback:
        def sampler_cfg_callback(args):
            cond = args["cond"]
            uncond = args["uncond"]
            cond_scale = args["cond_scale"]

            if use_nag_cfg_fallback:
                base_pred = uncond + cond_scale * (cond - uncond) if cond_scale > 1.001 else cond
                diff = cond - uncond
                norm_base = torch.linalg.norm(base_pred.flatten(1), dim=1, keepdim=True).clamp(min=1e-6)
                norm_diff = torch.linalg.norm(diff.flatten(1), dim=1, keepdim=True).clamp(min=1e-6)
                while norm_base.ndim < base_pred.ndim:
                    norm_base = norm_base.unsqueeze(-1)
                    norm_diff = norm_diff.unsqueeze(-1)
                scaled_ratio = ((norm_diff * nag_scale) / norm_base).clamp(min=1e-6)
                clamp_factor = torch.clamp(nag_tau / scaled_ratio, max=1.0)
                normalized_diff = diff * (nag_scale * clamp_factor)
                nag_pred = base_pred + normalized_diff
                cfg_step = nag_alpha * nag_pred + (1.0 - nag_alpha) * base_pred
            elif dyn_threshold and cond_scale > 1.0:
                diff = cond - uncond
                target_diff = diff * (mimic_scale / cond_scale)
                cfg_step = uncond + target_diff

                flat_abs = torch.abs(cfg_step).flatten(1).float()
                s = torch.quantile(flat_abs, threshold_percentile, dim=1, keepdim=True)
                while s.ndim < cfg_step.ndim:
                    s = s.unsqueeze(-1)
                s = torch.clamp(s.to(cfg_step.dtype), min=1.0)
                cfg_step = torch.clamp(cfg_step, -s, s) / s
            else:
                cfg_step = uncond + cond_scale * (cond - uncond)

            if rescale_factor > 0.0:
                sigma_pos = torch.std(cond, dim=tuple(range(1, cond.ndim)), keepdim=True)
                sigma_cfg = torch.std(cfg_step, dim=tuple(range(1, cfg_step.ndim)), keepdim=True)
                factor = sigma_pos / (sigma_cfg + 1e-8)
                rescaled = cfg_step * factor
                cfg_step = rescaled * rescale_factor + cfg_step * (1.0 - rescale_factor)

            return cfg_step

        try:
            try:
                patched_model.set_model_sampler_cfg_function(
                    sampler_cfg_callback,
                    disable_cfg1_optimization=use_nag_cfg_fallback,
                )
            except TypeError:
                patched_model.set_model_sampler_cfg_function(sampler_cfg_callback)
                if use_nag_cfg_fallback:
                    if hasattr(patched_model, "disable_model_cfg1_optimization"):
                        patched_model.disable_model_cfg1_optimization()
                    elif hasattr(patched_model, "model_options") and isinstance(patched_model.model_options, dict):
                        patched_model.model_options["disable_cfg1_optimization"] = True
            if use_nag_cfg_fallback:
                print(f"{AW_BLUE}[SSG HMB Engine]{AW_RESET} Engaged post-CFG NAG fallback (scale={nag_scale:.2f}, alpha={nag_alpha:.2f}, tau={nag_tau:.2f}, uncond forced at CFG<=1.0).")
        except Exception as e:
            print(f"{AW_BLUE}[SSG HMB Warning]{AW_RESET} Failed to attach sampler_cfg_callback: {e}")

    return patched_model


def apply_ingest_inpaint_support(model, pos, neg, active_latent, vae):
    if model is None or not isinstance(active_latent, dict):
        return model, pos, neg, active_latent
    noise_mask = active_latent.get("noise_mask")
    if noise_mask is None:
        return model, pos, neg, active_latent

    out_model = model
    try:
        from comfy_extras import nodes_differential_diffusion
        dd_cls = nodes_differential_diffusion.DifferentialDiffusion
        if hasattr(dd_cls, "execute"):
            res = dd_cls.execute(out_model)
            out_model = res[0] if isinstance(res, (tuple, list)) else getattr(res, "result", (out_model,))[0]
        elif hasattr(dd_cls, "apply"):
            out_model = dd_cls().apply(out_model)[0]
        print(f"{AW_BLUE}[SSG Inpaint Engine]{AW_RESET} Auto-applied DifferentialDiffusion for masked INGEST latent.")
    except Exception as e:
        print(f"{AW_BLUE}[SSG Inpaint Warning]{AW_RESET} DifferentialDiffusion skipped: {e}")

    try:
        concat_keys = getattr(getattr(out_model, "model", None), "concat_keys", None)
        if concat_keys and vae is not None and "samples" in active_latent:
            incoming_ref_latents = extract_reference_latents(pos)
            decoded = vae.decode(active_latent["samples"])
            if decoded.dim() == 5:
                decoded = decoded[:, 0]
            mask_px = F.interpolate(
                noise_mask.unsqueeze(1).float() if noise_mask.dim() == 3 else noise_mask.float(),
                size=(decoded.shape[1], decoded.shape[2]),
                mode="bilinear",
                align_corners=False
            ).squeeze(1)
            pos, neg, active_latent = nodes.InpaintModelConditioning().encode(
                pos, neg, decoded, vae, mask_px, noise_mask=True
            )
            if incoming_ref_latents:
                pos = attach_reference_latents(pos, incoming_ref_latents)
            print(f"{AW_BLUE}[SSG Inpaint Engine]{AW_RESET} Packed InpaintModelConditioning for dedicated inpaint model.")
    except Exception as e:
        print(f"{AW_BLUE}[SSG Inpaint Warning]{AW_RESET} InpaintModelConditioning skipped: {e}")

    return out_model, pos, neg, active_latent


def spatial_scale_latent(latent_dict: dict, multiplier: float) -> dict:
    samples = latent_dict["samples"]
    orig_shape = samples.shape
    ndim = samples.ndim

    if ndim == 5:
        b, c, t, orig_h, orig_w = orig_shape
        working_tensor = samples.permute(0, 2, 1, 3, 4).reshape(b * t, c, orig_h, orig_w)
    elif ndim == 4:
        b, c, orig_h, orig_w = orig_shape
        working_tensor = samples
    else:
        raise ValueError(f"Unsupported latent tensor rank: {ndim}")

    target_h = max(8, int(round((orig_h * multiplier) / 8.0)) * 8)
    target_w = max(8, int(round((orig_w * multiplier) / 8.0)) * 8)

    upscaled_2d = comfy.utils.bislerp(working_tensor, target_w, target_h)

    if ndim == 5:
        upscaled_samples = upscaled_2d.reshape(b, t, c, target_h, target_w).permute(0, 2, 1, 3, 4)
    else:
        upscaled_samples = upscaled_2d

    out_latent = latent_dict.copy()
    out_latent["samples"] = upscaled_samples
    return out_latent


def extract_soft_env_hint(clean_global_style: str, existing_text: str = "", max_tags: int = 8, max_chars: int = 180) -> str:
    """
    Extracts a concise ambient environment/lighting/palette hint from global_style_prompt
    for unmasked Bulldog fallback crops so newly materialized characters match the scene
    without pulling in conflicting cast-count, wide-angle camera, or quality boilerplate tags.
    """
    raw = str(clean_global_style or "").strip()
    if not raw:
        return ""
    existing_low = str(existing_text or "").lower()
    skip_re = re.compile(
        r"\b("
        r"score_\w+|source_\w+|rating_\w+|masterpiece|best\s+quality|amazing\s+quality|absurdres|highres|newest|recent"
        r"|wide[\s-]?angle|wide\s+shot|long\s+shot|establishing\s+shot|full\s+body|cowboy\s+shot|portrait|close[\s-]?up"
        r"|24mm|35mm|50mm|85mm|135mm|f/[0-9.]+|focal\s+length|depth\s+of\s+field|bokeh"
        r"|\d+\s*(?:girls?|boys?|women|men|people|persons?|characters?|subjects?)|couple|duo|trio|group|lineup|crowd"
        r")\b",
        re.IGNORECASE,
    )
    kept = []
    seen = set()
    total_len = 0
    for seg in raw.split(","):
        tok = seg.strip()
        if not tok:
            continue
        low = tok.lower()
        if low in seen or low in existing_low:
            continue
        if skip_re.search(tok):
            continue
        if total_len + len(tok) + (2 if kept else 0) > max_chars and kept:
            break
        seen.add(low)
        kept.append(tok)
        total_len += len(tok) + (2 if len(kept) > 1 else 0)
        if len(kept) >= max_tags:
            break
    return ", ".join(kept)


def encode_regional_pass_conditioning(
    active_reg_clip,
    box_prompt: str,
    clean_regional_style: str,
    clean_global_style: str,
    clean_pos,
    exec_emb_guidance: float,
    incoming_ref_latents: list,
    append_env_hint: bool = False,
    fallback_scale_cue: str = "",
):
    if active_reg_clip is not None and box_prompt:
        full_text = f"{box_prompt}, {clean_regional_style}" if clean_regional_style else str(box_prompt)
        if fallback_scale_cue and fallback_scale_cue.strip():
            full_text = f"{full_text}, {fallback_scale_cue.strip()}"
        if append_env_hint:
            env_hint = extract_soft_env_hint(clean_global_style, existing_text=full_text)
            if env_hint:
                full_text = f"{full_text}, {env_hint}"
        local_pos = list(encode_text_safe(active_reg_clip, full_text))
        local_pos = apply_embedded_guidance(local_pos, exec_emb_guidance)
    else:
        local_pos = clean_pos
    if incoming_ref_latents:
        local_pos = attach_reference_latents(local_pos, incoming_ref_latents)
    return local_pos


def build_pass0_trigger_free_prompts(
    sorted_boxes,
    pass0_regional_prompts: dict,
    effective_telemetry: dict,
    unified_slots: dict,
    regional_lora_map: dict,
) -> dict:
    """
    Builds a per-box trigger-free prompt dict for Pass 0 cast staging.
    Prefers Lip Service's `pass0_regional_prompts`; falls back to box/slot prompts
    with any configured LoRA trigger tokens stripped so Pass 0 stunt doubles spawn
    cleanly on chest pins without LoRA trigger artifacts.
    """
    p0_src = pass0_regional_prompts if isinstance(pass0_regional_prompts, dict) else {}
    reg_prompts = effective_telemetry.get("regional_prompts", {}) if isinstance(effective_telemetry, dict) else {}
    result = {}
    for box_data in (sorted_boxes or []):
        if not isinstance(box_data, dict):
            continue
        bid = int(box_data.get("id", 0))
        if bid not in range(1, 7):
            continue
        pre_clean = p0_src.get(bid) or p0_src.get(str(bid))
        if pre_clean and str(pre_clean).strip():
            result[bid] = str(pre_clean).strip()
            continue
        slot_info = unified_slots.get(f"slot_{bid}", {}) if isinstance(unified_slots, dict) else {}
        raw_text = (
            slot_info.get("prompt")
            or reg_prompts.get(bid)
            or reg_prompts.get(str(bid))
            or box_data.get("prompt")
            or box_data.get("compiled_prompt")
            or ""
        )
        cleaned = str(raw_text).strip()
        if not cleaned:
            continue
        lora_payload = (
            slot_info.get("lora")
            or (regional_lora_map.get(bid) if isinstance(regional_lora_map, dict) else None)
            or (regional_lora_map.get(str(bid)) if isinstance(regional_lora_map, dict) else None)
        )
        if isinstance(lora_payload, dict):
            triggers = []
            for tk in ("trigger", "trigger_word", "trigger_words", "triggers", "lora_trigger"):
                tv = lora_payload.get(tk)
                if isinstance(tv, str) and tv.strip():
                    triggers.extend([p.strip() for p in tv.split(",") if p.strip()])
                elif isinstance(tv, (list, tuple)):
                    for item in tv:
                        if isinstance(item, str) and item.strip():
                            triggers.extend([p.strip() for p in item.split(",") if p.strip()])
            for trig in triggers:
                cleaned = re.sub(r"(?i)\b" + re.escape(trig) + r"\b", "", cleaned)
            cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned).strip(" ,")
        if cleaned:
            result[bid] = cleaned
    return result


def compose_spatial_conditioning(
    base_pos,
    regional_masks,
    telemetry,
    clip_model,
    final_w,
    final_h,
    spatial_compression=8,
    clean_global_style="",
    prompts_override=None,
    attach_lora_hooks=False,
    unified_slots=None,
    regional_lora_map=None,
    set_area_to_bounds=False,
    global_env_bleed_floor=0.40,
    regional_end_percent=0.65,
    return_meta=False,
    model_family=None,
):
    composite_pos, hook_meta = compose_unet_spatial_conditioning(
        base_pos=base_pos,
        regional_masks=regional_masks,
        telemetry=telemetry,
        clip_model=clip_model,
        final_w=final_w,
        final_h=final_h,
        spatial_compression=spatial_compression,
        clean_global_style=clean_global_style,
        prompts_override=prompts_override,
        attach_lora_hooks=attach_lora_hooks,
        unified_slots=unified_slots,
        regional_lora_map=regional_lora_map,
        set_area_to_bounds=set_area_to_bounds,
        global_env_bleed_floor=global_env_bleed_floor,
        regional_end_percent=regional_end_percent,
        model_family=model_family,
    )
    if return_meta:
        return composite_pos, hook_meta
    return composite_pos





