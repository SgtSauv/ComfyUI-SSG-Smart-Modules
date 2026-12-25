# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/ideogram_scheduler.py
# Status: Zero-Dependency Built-In Ideogram 4.6 Sigma Schedule (SSG Ideogram 4.6), Persistent Toggle Resolver & Safe KSampler Wrapper for Hold My Beer & Catfishin'.
# ==========================================================================

from contextlib import contextmanager
import math
import threading

import comfy.sample
import comfy.utils
import latent_preview
import nodes
import torch

from ssg_prompt_core import load_module_defaults
from ssg_sweep_telemetry import record_sweep_guardrail

IDEOGRAM_46_SCHEDULER_NAME = "SSG Ideogram 4.6"
_LEGACY_IDEOGRAM_46_SCHEDULER_NAMES = ("Ideogram 4.6_SSG",)
IDEOGRAM_46_MU = 1.25
IDEOGRAM_46_SIGMA = 2.25
IDEOGRAM_46_ALPHA = 0.25

_IDEOGRAM_LOGSNR_MIN = -15.0
_IDEOGRAM_LOGSNR_MAX = 18.0

_IDEOGRAM46_CTX = threading.local()

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"


def _logit_normal_schedule(u, mean: float, std: float) -> torch.Tensor:
    """Reference time (0=noise..1=clean) via probit/ndtri quantile clamped to trained logSNR bounds."""
    u_t = torch.as_tensor(u, dtype=torch.float64)
    t = 1.0 - torch.special.expit(float(mean) + float(std) * torch.special.ndtri(u_t))
    t_min = 1.0 / (1.0 + math.exp(0.5 * _IDEOGRAM_LOGSNR_MAX))
    t_max = 1.0 / (1.0 + math.exp(0.5 * _IDEOGRAM_LOGSNR_MIN))
    return t.clamp(t_min, t_max)


def compute_ideogram46_sigmas(
    steps: int = 12,
    width: int = 1024,
    height: int = 1024,
    mu: float = IDEOGRAM_46_MU,
    sigma: float = IDEOGRAM_46_SIGMA,
    alpha: float = IDEOGRAM_46_ALPHA,
    denoise: float = 1.0,
) -> torch.Tensor:
    """
    Generate descending Ideogram 4.6 sigmas (len steps+1, ending at 0.0).
    Zero external dependencies (pure `math` + `torch`).
    """
    n_steps = max(1, int(steps or 12))
    w = max(64, int(width or 1024))
    h = max(64, int(height or 1024))
    d = max(0.0, min(1.0, float(1.0 if denoise is None else denoise)))

    if d <= 0.0:
        return torch.zeros((n_steps + 1,), dtype=torch.float32)

    total_steps = n_steps if d >= 0.9999 else max(n_steps, int(n_steps / d))
    mean = float(mu) + float(alpha) * math.log((w * h) / (512.0 * 512.0))
    u = torch.linspace(0.0, 1.0, total_steps + 1, dtype=torch.float64)
    sigmas = (1.0 - _logit_normal_schedule(u, mean, float(sigma))).flip(0)
    sigmas[-1] = 0.0
    if total_steps != n_steps:
        sigmas = sigmas[-(n_steps + 1):]
    return sigmas.to(torch.float32)


@contextmanager
def ideogram46_resolution_context(width: int = 1024, height: int = 1024):
    """
    Optional thread-local (width, height) context for native ComfyUI SchedulerHandler
    calls to 'SSG Ideogram 4.6', which only receive `(model_sampling, steps)`.
    """
    prev = getattr(_IDEOGRAM46_CTX, "dims", None)
    _IDEOGRAM46_CTX.dims = (max(64, int(width or 1024)), max(64, int(height or 1024)))
    try:
        yield _IDEOGRAM46_CTX.dims
    finally:
        if prev is None:
            try:
                delattr(_IDEOGRAM46_CTX, "dims")
            except AttributeError:
                pass
        else:
            _IDEOGRAM46_CTX.dims = prev


def _ideogram46_scheduler_handler(model_sampling, steps: int) -> torch.Tensor:
    """Native ComfyUI SchedulerHandler entry point for 'SSG Ideogram 4.6'."""
    dims = getattr(_IDEOGRAM46_CTX, "dims", None)
    if dims and len(dims) == 2:
        w, h = dims
    else:
        w, h = 1024, 1024
    return compute_ideogram46_sigmas(
        steps=steps,
        width=w,
        height=h,
        mu=IDEOGRAM_46_MU,
        sigma=IDEOGRAM_46_SIGMA,
        alpha=IDEOGRAM_46_ALPHA,
        denoise=1.0,
    )


def register_ideogram46_scheduler() -> bool:
    """
    Idempotently register 'SSG Ideogram 4.6' as a native ComfyUI scheduler in
    `comfy.samplers.SCHEDULER_HANDLERS`, `comfy.samplers.SCHEDULER_NAMES`, and
    `comfy.samplers.KSampler.SCHEDULERS`.
    Safe to call multiple times; returns True when registered.
    """
    try:
        import comfy.samplers as _cs

        handler_cls = getattr(_cs, "SchedulerHandler", None)
        handlers = getattr(_cs, "SCHEDULER_HANDLERS", None)
        if handler_cls is None or not isinstance(handlers, dict):
            return False

        if IDEOGRAM_46_SCHEDULER_NAME not in handlers:
            handlers[IDEOGRAM_46_SCHEDULER_NAME] = handler_cls(
                _ideogram46_scheduler_handler,
                use_ms=True,
            )

        sched_names = getattr(_cs, "SCHEDULER_NAMES", None)
        if isinstance(sched_names, list) and IDEOGRAM_46_SCHEDULER_NAME not in sched_names:
            sched_names.append(IDEOGRAM_46_SCHEDULER_NAME)

        ksampler_cls = getattr(_cs, "KSampler", None)
        ksampler_scheds = getattr(ksampler_cls, "SCHEDULERS", None) if ksampler_cls is not None else None
        if isinstance(ksampler_scheds, list) and IDEOGRAM_46_SCHEDULER_NAME not in ksampler_scheds:
            ksampler_scheds.append(IDEOGRAM_46_SCHEDULER_NAME)

        return True
    except Exception as e:
        print(
            f"{AW_BLUE}[SSG Ideogram 4.6 Warning]{AW_RESET} "
            f"Could not register native scheduler '{IDEOGRAM_46_SCHEDULER_NAME}': {e}"
        )
        return False


def is_ideogram46_scheduler_enabled(deck_cfg: dict = None) -> bool:
    """Resolve persistent toggle for SSG Ideogram 4.6 scheduler (default True)."""
    if isinstance(deck_cfg, dict) and "ideogram46_scheduler_enabled" in deck_cfg:
        return bool(deck_cfg["ideogram46_scheduler_enabled"])
    try:
        defs = load_module_defaults("hold_my_beer")
        if isinstance(defs, dict) and "ideogram46_scheduler_enabled" in defs:
            return bool(defs["ideogram46_scheduler_enabled"])
    except Exception:
        pass
    return True


def _resolve_latent_pixel_dims(latent: dict, fallback_w: int = 1024, fallback_h: int = 1024, compression: int = 16) -> tuple[int, int]:
    try:
        samples = latent.get("samples") if isinstance(latent, dict) else None
        if samples is not None and torch.is_tensor(samples) and samples.ndim >= 4:
            comp = max(1, int(compression or 16))
            lh = int(samples.shape[-2])
            lw = int(samples.shape[-1])
            if lh > 0 and lw > 0:
                return (lw * comp, lh * comp)
    except Exception:
        pass
    return (max(64, int(fallback_w or 1024)), max(64, int(fallback_h or 1024)))


def run_hmb_ksampler(
    model,
    seed,
    steps,
    cfg,
    sampler_name,
    scheduler,
    positive,
    negative,
    latent,
    denoise=1.0,
    disable_noise=False,
    start_step=None,
    last_step=None,
    force_full_denoise=False,
    deck_cfg=None,
    width: int = 1024,
    height: int = 1024,
    compression: int = 16,
    ideogram46_enabled=None,
    lane=None,
):
    """
    Drop-in wrapper around `nodes.common_ksampler` handling built-in `SSG Ideogram 4.6`:
      - Toggle ON: computes Ideogram 4.6 sigmas (mu=1.25, sigma=2.25, alpha=0.25) and
        passes them directly to `comfy.sample.sample(..., sigmas=custom_sigmas)`.
      - Toggle OFF: bypasses built-in math and falls back cleanly to stock `"simple"`.
      - Any other scheduler: delegates directly to `nodes.common_ksampler`.
    """
    sched_str = str(scheduler or "normal")
    if sched_str in _LEGACY_IDEOGRAM_46_SCHEDULER_NAMES:
        sched_str = IDEOGRAM_46_SCHEDULER_NAME
    if sched_str != IDEOGRAM_46_SCHEDULER_NAME:
        return nodes.common_ksampler(
            model, seed, steps, cfg, sampler_name, sched_str, positive, negative, latent,
            denoise=denoise, disable_noise=disable_noise, start_step=start_step,
            last_step=last_step, force_full_denoise=force_full_denoise,
        )

    enabled = is_ideogram46_scheduler_enabled(deck_cfg) if ideogram46_enabled is None else bool(ideogram46_enabled)
    if not enabled:
        if lane is not None:
            record_sweep_guardrail(
                lane, "hold_my_beer.scheduler", "ideogram46_ssg_bypassed",
                "SSG Ideogram 4.6 toggle is OFF -> falling back to stock 'simple' scheduler.",
                kind="fallback",
            )
        print(
            f"{AW_BLUE}[SSG Hold My Beer]{AW_RESET} '{IDEOGRAM_46_SCHEDULER_NAME}' toggle is OFF "
            f"— bypassing built-in math and falling back to stock 'simple' scheduler."
        )
        return nodes.common_ksampler(
            model, seed, steps, cfg, sampler_name, "simple", positive, negative, latent,
            denoise=denoise, disable_noise=disable_noise, start_step=start_step,
            last_step=last_step, force_full_denoise=force_full_denoise,
        )

    latent_image = latent["samples"]
    latent_image = comfy.sample.fix_empty_latent_channels(
        model, latent_image,
        latent.get("downscale_ratio_spacial", None),
        latent.get("downscale_ratio_temporal", None),
    )

    if disable_noise:
        noise = comfy.sample.prepare_empty_noise(latent_image)
    else:
        batch_inds = latent["batch_index"] if "batch_index" in latent else None
        noise = comfy.sample.prepare_noise(latent_image, seed, batch_inds)

    noise_mask = latent.get("noise_mask", None)
    eff_w, eff_h = _resolve_latent_pixel_dims(latent, fallback_w=width, fallback_h=height, compression=compression)
    eff_steps = max(1, int(steps or 12))
    custom_sigmas = compute_ideogram46_sigmas(
        steps=eff_steps, width=eff_w, height=eff_h,
        mu=IDEOGRAM_46_MU, sigma=IDEOGRAM_46_SIGMA, alpha=IDEOGRAM_46_ALPHA, denoise=denoise,
    )

    callback = latent_preview.prepare_callback(model, eff_steps)
    disable_pbar = not comfy.utils.PROGRESS_BAR_ENABLED
    with ideogram46_resolution_context(eff_w, eff_h):
        samples = comfy.sample.sample(
            model, noise, eff_steps, cfg, sampler_name, "simple", positive, negative, latent_image,
            denoise=denoise, disable_noise=disable_noise, start_step=start_step, last_step=last_step,
            force_full_denoise=force_full_denoise, noise_mask=noise_mask, sigmas=custom_sigmas,
            callback=callback, disable_pbar=disable_pbar, seed=seed,
        )
    out = latent.copy()
    out.pop("downscale_ratio_spacial", None)
    out.pop("downscale_ratio_temporal", None)
    out["samples"] = samples
    return (out,)
