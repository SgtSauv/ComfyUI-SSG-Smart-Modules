# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/omnibus_engines/perf_overrides.py
# Status: Matrix-Driven Per-Model Performance & Acceleration Overrides
#         extracted from model_omnibus.py.
# ==========================================================================

import torch

from ssg_model_matrix import get_performance_defaults

# ==========================================================================
# MATRIX-DRIVEN PER-MODEL PERFORMANCE & ACCELERATION HELPERS
# ==========================================================================

_VALID_PERF_MODES = ("auto", "on", "off")


def _normalize_perf_mode(raw_val, default: str = "auto") -> str:
    val = str(raw_val if raw_val is not None else default).strip().lower()
    if val in _VALID_PERF_MODES:
        return val
    if val in ("true", "1", "yes", "enabled"):
        return "on"
    if val in ("false", "0", "no", "disabled"):
        return "off"
    return default if default in _VALID_PERF_MODES else "auto"


def _clamp_ffn_chunks(raw_val, default: int = 8) -> int:
    try:
        num = int(raw_val)
    except (TypeError, ValueError):
        try:
            num = int(default)
        except (TypeError, ValueError):
            num = 8
    return max(2, min(32, num))


def _resolve_performance_settings(cfg: dict, family_key: str, family_spec=None) -> dict:
    defaults = get_performance_defaults(family_key)
    sage_default = bool(defaults.get("sage_attention_default", False))
    compile_default = bool(defaults.get("torch_compile_default", False))
    ffn_default = bool(defaults.get("ffn_chunking_default", False))
    ffn_chunks_default = _clamp_ffn_chunks(defaults.get("ffn_chunks_default", 8), 8)

    sage_mode = _normalize_perf_mode(cfg.get("sage_attention_mode"), default="auto")
    compile_mode = _normalize_perf_mode(cfg.get("torch_compile_mode"), default="off")
    ffn_mode = _normalize_perf_mode(cfg.get("ffn_chunking_mode"), default="auto")
    ffn_chunks = _clamp_ffn_chunks(cfg.get("ffn_chunks", ffn_chunks_default), ffn_chunks_default)

    sage_enabled = sage_default if sage_mode == "auto" else (sage_mode == "on")
    compile_enabled = compile_default if compile_mode == "auto" else (compile_mode == "on")
    ffn_enabled = ffn_default if ffn_mode == "auto" else (ffn_mode == "on")

    return {
        "sage_attention_mode": sage_mode,
        "torch_compile_mode": compile_mode,
        "ffn_chunking_mode": ffn_mode,
        "ffn_chunks": ffn_chunks,
        "sage_attention_default": sage_default,
        "torch_compile_default": compile_default,
        "ffn_chunking_default": ffn_default,
        "ffn_chunks_default": ffn_chunks_default,
        "sage_attention_enabled": sage_enabled,
        "torch_compile_enabled": compile_enabled,
        "ffn_chunking_enabled": ffn_enabled,
        "sage_attention_applied": False,
        "torch_compile_applied": False,
        "ffn_chunking_applied": False,
        "ffn_modules_wrapped": 0,
        "sage_attention_status": "off" if not sage_enabled else "pending",
        "torch_compile_status": "off" if not compile_enabled else "pending",
        "ffn_chunking_status": "off" if not ffn_enabled else "pending",
    }


def _clone_model_patcher(model_patcher):
    if model_patcher is None:
        return None
    if hasattr(model_patcher, "clone") and callable(model_patcher.clone):
        try:
            return model_patcher.clone()
        except Exception:
            return model_patcher
    return model_patcher


def _make_sage_attention_override(sageattn_fn):
    def _sage_attn_override(func, q, k, v, heads, mask=None, attn_precision=None, skip_reshape=False, skip_output_reshape=False, **kwargs):
        try:
            if not getattr(q, "is_cuda", False) or mask is not None:
                return func(q, k, v, heads, mask=mask, attn_precision=attn_precision, skip_reshape=skip_reshape, skip_output_reshape=skip_output_reshape, **kwargs)
            if q.dtype not in (torch.float16, torch.bfloat16):
                return func(q, k, v, heads, mask=mask, attn_precision=attn_precision, skip_reshape=skip_reshape, skip_output_reshape=skip_output_reshape, **kwargs)
            if skip_reshape:
                q_h, k_h, v_h = q, k, v
            else:
                b, _, dim_head_total = q.shape
                dim_head = dim_head_total // heads
                q_h = q.view(b, -1, heads, dim_head).transpose(1, 2)
                k_h = k.view(b, -1, heads, dim_head).transpose(1, 2)
                v_h = v.view(b, -1, heads, dim_head).transpose(1, 2)
            out = sageattn_fn(q_h, k_h, v_h, tensor_layout="HND", is_causal=False)
            if skip_output_reshape:
                return out
            b, _, n, d = out.shape
            return out.transpose(1, 2).reshape(b, n, heads * d)
        except Exception:
            return func(q, k, v, heads, mask=mask, attn_precision=attn_precision, skip_reshape=skip_reshape, skip_output_reshape=skip_output_reshape, **kwargs)
    return _sage_attn_override


def _apply_sage_attention_override(model_patcher):
    """Model-scoped SageAttention override on the cloned MODEL only (never global)."""
    try:
        import sageattention
        sageattn_fn = getattr(sageattention, "sageattn", None)
        if not callable(sageattn_fn):
            print("[SSG Model Omnibus] SageAttention package found without callable sageattn(); falling back to PyTorch SDPA.")
            return (model_patcher, False, "missing_entrypoint")
    except Exception:
        print("[SSG Model Omnibus] SageAttention not installed; falling back to PyTorch SDPA.")
        return (model_patcher, False, "unavailable")

    try:
        if not hasattr(model_patcher, "model_options"):
            return (model_patcher, False, "unsupported_model_object")
        t_opts = model_patcher.model_options.setdefault("transformer_options", {})
        t_opts["optimized_attention_override"] = _make_sage_attention_override(sageattn_fn)
        t_opts["ssg_sage_attention"] = True
        print("[SSG Model Omnibus] Applied model-scoped SageAttention override.")
        return (model_patcher, True, "applied")
    except Exception as e:
        print(f"[SSG Model Omnibus] SageAttention override failed ({e}); falling back to PyTorch SDPA.")
        return (model_patcher, False, "error")


def _apply_torch_compile_wrapper(model_patcher):
    """Safely wraps the cloned model's diffusion_model with torch.compile inside try/except."""
    if not hasattr(torch, "compile") or not callable(torch.compile):
        print("[SSG Model Omnibus] torch.compile not available in this PyTorch build; continuing eager.")
        return (model_patcher, False, "unavailable")

    try:
        inner_model = getattr(model_patcher, "model", None)
        diff_model = getattr(inner_model, "diffusion_model", None) if inner_model is not None else None
        if diff_model is None:
            print("[SSG Model Omnibus] torch.compile skipped: no diffusion_model attribute found.")
            return (model_patcher, False, "no_diffusion_model")
        if getattr(diff_model, "_ssg_torch_compiled", False) or hasattr(diff_model, "_orig_mod"):
            return (model_patcher, True, "already_compiled")
        compiled = torch.compile(diff_model, dynamic=True)
        try:
            setattr(compiled, "_ssg_torch_compiled", True)
        except Exception:
            pass
        inner_model.diffusion_model = compiled
        print("[SSG Model Omnibus] Wrapped diffusion_model with torch.compile (dynamic=True).")
        return (model_patcher, True, "applied")
    except Exception as e:
        print(f"[SSG Model Omnibus] torch.compile failed ({e}); continuing without compilation.")
        return (model_patcher, False, "error")


def _create_chunked_ffn_forward(original_forward, num_chunks: int):
    """Forward-method wrapper matching TensorParallelV3 (preserves module hierarchy for LoRA)."""
    def chunked_forward(x, *args, **kwargs):
        if args or kwargs or not hasattr(x, "dim") or x.dim() != 3:
            return original_forward(x, *args, **kwargs)
        _batch_size, seq_len, _hidden = x.shape
        if seq_len < num_chunks * 100:
            return original_forward(x)
        chunk_size = max(1, (seq_len + num_chunks - 1) // num_chunks)
        outputs = []
        for i in range(0, seq_len, chunk_size):
            end_idx = min(i + chunk_size, seq_len)
            outputs.append(original_forward(x[:, i:end_idx, :]))
        return torch.cat(outputs, dim=1)
    chunked_forward._ssg_ffn_chunked = True
    chunked_forward._ssg_ffn_chunks = num_chunks
    return chunked_forward


def _apply_safe_ffn_chunking(model_patcher, num_chunks: int):
    """Applies safe FFN forward-method wrapping on qualifying .ff modules."""
    chunks = _clamp_ffn_chunks(num_chunks, 8)
    try:
        target = model_patcher
        if hasattr(target, "model") and target.model is not None:
            target = target.model
            if hasattr(target, "diffusion_model") and target.diffusion_model is not None:
                target = target.diffusion_model
        if not hasattr(target, "named_modules"):
            return (model_patcher, False, 0, "unsupported_model_object")

        wrapped_count = 0
        found_count = 0
        for name, module in target.named_modules():
            if hasattr(module, "net") and isinstance(module.net, torch.nn.Sequential):
                last_part = name.split(".")[-1]
                if name.endswith(".ff") or "ff" in last_part:
                    found_count += 1
                    try:
                        orig_fwd = getattr(module, "_ssg_orig_ffn_forward", None)
                        if orig_fwd is None:
                            orig_fwd = module.forward
                            module._ssg_orig_ffn_forward = orig_fwd
                        elif getattr(module.forward, "_ssg_ffn_chunked", False) and getattr(module.forward, "_ssg_ffn_chunks", None) == chunks:
                            wrapped_count += 1
                            continue
                        module.forward = _create_chunked_ffn_forward(orig_fwd, chunks)
                        wrapped_count += 1
                    except Exception as mod_err:
                        print(f"[SSG Model Omnibus] FFN chunking skipped for '{name}': {mod_err}")

        if wrapped_count > 0:
            print(f"[SSG Model Omnibus] Applied Safe FFN Chunking ({chunks} chunks) to {wrapped_count}/{found_count} FFN modules.")
            return (model_patcher, True, wrapped_count, "applied")
        return (model_patcher, False, 0, "no_matching_ffn")
    except Exception as e:
        print(f"[SSG Model Omnibus] Safe FFN Chunking failed ({e}); continuing unchunked.")
        return (model_patcher, False, 0, "error")


def _apply_model_performance_overrides(model_patcher, perf_settings: dict):
    """Applies enabled per-model performance overrides to a cloned MODEL object."""
    if model_patcher is None or not isinstance(perf_settings, dict):
        return model_patcher

    want_any = bool(
        perf_settings.get("sage_attention_enabled")
        or perf_settings.get("torch_compile_enabled")
        or perf_settings.get("ffn_chunking_enabled")
    )
    if not want_any:
        return model_patcher

    cloned = _clone_model_patcher(model_patcher)

    if perf_settings.get("sage_attention_enabled"):
        cloned, ok, status = _apply_sage_attention_override(cloned)
        perf_settings["sage_attention_applied"] = bool(ok)
        perf_settings["sage_attention_status"] = status

    if perf_settings.get("ffn_chunking_enabled"):
        cloned, ok, count, status = _apply_safe_ffn_chunking(cloned, perf_settings.get("ffn_chunks", 8))
        perf_settings["ffn_chunking_applied"] = bool(ok)
        perf_settings["ffn_modules_wrapped"] = int(count)
        perf_settings["ffn_chunking_status"] = status

    if perf_settings.get("torch_compile_enabled"):
        cloned, ok, status = _apply_torch_compile_wrapper(cloned)
        perf_settings["torch_compile_applied"] = bool(ok)
        perf_settings["torch_compile_status"] = status

    return cloned

