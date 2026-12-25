# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/vae_decode.py
# Status: Hi-Res Latent Refiner Pass (incl. 128-ch Patchified Pixel-Space Bicubic Upscale + Re-Encode) and Safe Tiled VAE Decode/Retry + Output Image Tensor Normalization for Hold My Beer.
# ==========================================================================

import gc

import comfy.model_management as mm
import nodes
import torch
import torch.nn.functional as F

from ssg_regional_engine import (
    cleanup_dit_single_pass_regional,
    prepare_dit_single_pass_regional,
    safe_cleanup_patched_model,
)
from ssg_sweep_telemetry import (
    record_sweep_fallback,
    record_sweep_pass,
)

from .ideogram_scheduler import run_hmb_ksampler
from .model_patchers import (
    apply_advanced_model_patchers,
    effective_sampler_cfg,
    spatial_scale_latent,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"


def decode_sampled_latent_safe(vae, sampled_latent, family_key: str, deck_cfg: dict, lane=None):
    """
    Safe Tiled/Untiled VAE decode with automatic alternate-mode retry and
    output image tensor normalization to [B, H, W, 3].
    """
    output_image = None
    tiled_vae = deck_cfg.get("tiled_vae", True)
    tile_size = int(deck_cfg.get("tile_size", 512))

    if vae is not None and sampled_latent is not None and "samples" in sampled_latent:
        mm.soft_empty_cache()
        gc.collect()
        samples_to_decode = sampled_latent["samples"]
        try:
            if tiled_vae and hasattr(vae, "decode_tiled"):
                output_image = vae.decode_tiled(samples_to_decode, tile_x=tile_size, tile_y=tile_size)
            else:
                output_image = vae.decode(samples_to_decode)
        except Exception as first_decode_err:
            record_sweep_fallback(lane, "hold_my_beer.vae_decode", "vae_decode_retry", f"Primary VAE decode failed ({first_decode_err}); retrying alternate tiled/untiled mode.")
            print(
                f"{AW_BLUE}[SSG Hold My Beer Warning]{AW_RESET} Primary VAE decode failed for '{family_key}' "
                f"(latent_shape={tuple(samples_to_decode.shape)}, vae_channels={getattr(vae, 'latent_channels', 'unknown')}): {first_decode_err}"
            )
            try:
                if tiled_vae and hasattr(vae, "decode_tiled") and tile_size == 512:
                    output_image = vae.decode(samples_to_decode)
                elif hasattr(vae, "decode_tiled"):
                    output_image = vae.decode_tiled(samples_to_decode, tile_x=512, tile_y=512)
                else:
                    output_image = vae.decode(samples_to_decode)
            except Exception as fallback_decode_err:
                err_msg = (
                    f"[SSG Hold My Beer] VAE decode failed for family '{family_key}' "
                    f"(latent_shape={tuple(samples_to_decode.shape)}, "
                    f"vae_channels={getattr(vae, 'latent_channels', 'unknown')}): {fallback_decode_err}"
                )
                print(f"{AW_BLUE}[SSG Hold My Beer Error]{AW_RESET} {err_msg}")
                raise RuntimeError(err_msg) from fallback_decode_err
    else:
        output_image = torch.zeros((1, 64, 64, 3), dtype=torch.float32)

    if torch.is_tensor(output_image):
        while output_image.dim() > 4:
            output_image = output_image[:, 0]
        if output_image.dim() == 3:
            output_image = output_image.unsqueeze(0)
        if output_image.dim() == 4:
            if output_image.shape[1] in (1, 3, 4) and output_image.shape[-1] not in (1, 3, 4):
                output_image = output_image.permute(0, 2, 3, 1).contiguous()
            if output_image.shape[-1] == 1:
                output_image = output_image.repeat(1, 1, 1, 3)
            elif output_image.shape[-1] > 3:
                output_image = output_image[:, :, :, :3]

    return output_image


def run_hires_refiner_pass(
    sampled_latent,
    raw_hires: str,
    clean_hires: str,
    model,
    clip,
    vae,
    deck_cfg: dict,
    spec,
    family_key: str,
    compression: int,
    exec_seed: int,
    exec_steps: int,
    exec_cfg: float,
    exec_sampler: str,
    exec_scheduler: str,
    exec_emb_guidance: float,
    clean_pos,
    clean_neg,
    clean_global_style: str,
    incoming_ref_latents: list,
    use_dit_single_pass_regional: bool,
    is_unet_arch: bool,
    sorted_boxes: list,
    regional_masks,
    effective_telemetry: dict,
    unified_slots: dict,
    regional_lora_map: dict,
    lane=None,
):
    """
    Executes the Hi-Res Latent Refiner Pass (1.5x / 2.0x), including 128-ch patchified
    pixel-space bicubic upscale + VAE re-encode and regionalized DiT / clean global UNet refinement.
    """
    if clean_hires not in ["1.5x", "2.0x", "1.5", "2.0"] or sampled_latent is None or "samples" not in sampled_latent:
        return sampled_latent

    multiplier = 1.5 if "1.5" in clean_hires else 2.0
    hires_denoise = max(0.01, min(1.0, float(deck_cfg.get("hires_denoise", 0.35))))
    pass2_steps = int(deck_cfg.get("hires_steps", 0)) or exec_steps
    hires_tiled_vae = bool(deck_cfg.get("tiled_vae", True))
    hires_tile_size = int(deck_cfg.get("tile_size", 512))

    try:
        if int(getattr(spec, "latent_channels", 4) or 4) == 128 and vae is not None:
            # 128-ch 2x2-patchified latents (FLUX.2, FLUX.3, MOSS, ERNIE, Ideogram 4.0):
            # decode -> bicubic pixel upscale -> VAE re-encode to avoid blending across patch boundaries.
            if hires_tiled_vae and hasattr(vae, "decode_tiled"):
                decoded_px = vae.decode_tiled(sampled_latent["samples"], tile_x=hires_tile_size, tile_y=hires_tile_size)
            else:
                decoded_px = vae.decode(sampled_latent["samples"])
            while decoded_px.dim() > 4:
                decoded_px = decoded_px[:, 0]
            px_h, px_w = int(decoded_px.shape[1]), int(decoded_px.shape[2])
            snap_step = max(16, compression)
            target_px_h = max(64, int(round((px_h * multiplier) / float(snap_step))) * snap_step)
            target_px_w = max(64, int(round((px_w * multiplier) / float(snap_step))) * snap_step)
            upscaled_px = F.interpolate(
                decoded_px.permute(0, 3, 1, 2).float(),
                size=(target_px_h, target_px_w),
                mode="bicubic",
                align_corners=False
            ).clamp(0.0, 1.0).permute(0, 2, 3, 1).contiguous()
            if hires_tiled_vae and hasattr(vae, "encode_tiled"):
                reencoded_samples = vae.encode_tiled(upscaled_px[:, :, :, :3], tile_x=hires_tile_size, tile_y=hires_tile_size)
            else:
                reencoded_samples = vae.encode(upscaled_px[:, :, :, :3])
            scaled_latent = {k: v for k, v in sampled_latent.items() if k != "noise_mask"}
            scaled_latent["samples"] = reencoded_samples
            del decoded_px, upscaled_px
            print(f"{AW_BLUE}[SSG Hi-Res Engine]{AW_RESET} 128-ch patchified model ({family_key}): pixel-space bicubic upscale to {target_px_w}x{target_px_h} + VAE re-encode.")
        else:
            scaled_latent = spatial_scale_latent(sampled_latent, multiplier)

        if model is not None:
            hires_samples = scaled_latent["samples"]
            hires_h = int(hires_samples.shape[-2]) * compression
            hires_w = int(hires_samples.shape[-1]) * compression
            hires_model = apply_advanced_model_patchers(
                model, deck_cfg, spec, width=hires_w, height=hires_h, lane=lane
            )
            hires_dit_cleanup_handle = None
            try:
                hires_pos = clean_pos
                if use_dit_single_pass_regional and sorted_boxes:
                    hires_model, hires_pos, hires_dit_cleanup_handle, hires_dit_meta = prepare_dit_single_pass_regional(
                        patched_model=hires_model,
                        base_pos=clean_pos,
                        regional_masks=regional_masks,
                        telemetry=effective_telemetry,
                        clip_model=clip,
                        final_w=hires_w,
                        final_h=hires_h,
                        spatial_compression=compression,
                        clean_global_style=clean_global_style,
                        exec_emb_guidance=exec_emb_guidance,
                        incoming_ref_latents=incoming_ref_latents,
                        unified_slots=unified_slots,
                        regional_lora_map=regional_lora_map,
                    )
                    if hires_dit_meta.get("active"):
                        print(
                            f"{AW_BLUE}[SSG Hi-Res Engine]{AW_RESET} Regionalized DiT Hi-Res pass "
                            f"({hires_w}x{hires_h}, denoise={hires_denoise:.2f}, regions={hires_dit_meta.get('region_count', 0)})."
                        )
                elif is_unet_arch and sorted_boxes:
                    # Run clean global scene conditioning during UNet Hi-Res refinement
                    # instead of re-attaching comfy.hooks Character LoRAs at end_percent=1.0,
                    # eliminating double-cooked regional burn and floor-cutoff seams.
                    hires_pos = clean_pos
                    print(
                        f"{AW_BLUE}[SSG Hi-Res Engine]{AW_RESET} Clean global UNet Hi-Res pass "
                        f"({hires_w}x{hires_h}, denoise={hires_denoise:.2f}, regional_boxes={len(sorted_boxes)}, "
                        f"attach_lora_hooks=False, hooked_loras=0)."
                    )

                sampled_latent = run_hmb_ksampler(
                    hires_model,
                    exec_seed + 1,
                    pass2_steps,
                    effective_sampler_cfg(hires_model, exec_cfg, lane=lane),
                    exec_sampler,
                    exec_scheduler,
                    hires_pos,
                    clean_neg,
                    scaled_latent,
                    denoise=hires_denoise,
                    deck_cfg=deck_cfg,
                    width=hires_w,
                    height=hires_h,
                    compression=compression,
                    lane=lane,
                )[0]
                record_sweep_pass(lane, "hires_refiner", "EXECUTED", f"scale={raw_hires}, steps={pass2_steps}", res=f"{hires_w}x{hires_h}", denoise=round(hires_denoise, 2))
            finally:
                if hires_dit_cleanup_handle is not None:
                    cleanup_dit_single_pass_regional(hires_dit_cleanup_handle)
                else:
                    safe_cleanup_patched_model(hires_model)
                del hires_model
                mm.soft_empty_cache()
                gc.collect()
        else:
            sampled_latent = scaled_latent
    except Exception as e:
        record_sweep_fallback(lane, "hires_refiner", "pass_fault", str(e))
        print(f"{AW_BLUE}[SSG Hi-Res Error]{AW_RESET} Hi-Res refinement fault: {e}")

    return sampled_latent

