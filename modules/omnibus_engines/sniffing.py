# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/omnibus_engines/sniffing.py
# Status: Safetensors Header/Sidecar Family Sniffing, Compatibility Checks,
#         and CLIP/VAE Matching Predicates extracted from model_omnibus.py.
# ==========================================================================

import json
import os
import re
import struct

import folder_paths
import nodes

from ssg_civitai_sidecar import (
    find_lora_manager_db_record,
    resolve_asset_path_with_lora_manager,
    strip_omnibus_synthetic_prefix,
)
from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec

# ==========================================================================
# 1. FILE LIST & CLIP / VAE MATCHING PREDICATES
# ==========================================================================

def get_clean_file_list(folder_name):
    try:
        files = folder_paths.get_filename_list(folder_name)
        if not files:
            return ["None"]
        normalized = [f.replace("\\", "/").lstrip("/") for f in files]
        return ["None"] + sorted(normalized)
    except Exception:
        return ["None"]


_SINGLE_CLIP_PREFIXES = ("flux2", "flux3", "krea", "wan")
_SINGLE_CLIP_SUBSTRS = (
    "klein", "chroma", "z_image", "qwen", "moss", "ernie", "anima", "ideogram",
    "sana", "lumina", "pixart", "auraflow", "kolors", "minimax", "cogvideo", "mochi", "cosmos"
)
_SINGLE_CLIP_EXACT = ("ltx_video_1", "ltx_video_2", "sd15", "sd2", "animatediff_sd15")


def _is_clip_match(family_key: str, slot_num: int, file_name: str) -> bool:
    """Mutually exclusive CLIP matching predicate mirrored from ssg_model_omnibus.js."""
    if not file_name or file_name == "None":
        return False
    name = file_name.lower().replace("\\", "/")
    base_name = name.split("/")[-1]
    if re.search(r"(?:^|[_\-\s.])(?:vae|taesd|taehv|taew)(?:$|[_\-\s.\d])", base_name):
        return False
    f_key = (family_key or "").lower().strip()

    if slot_num != 1 and (
        f_key.startswith(_SINGLE_CLIP_PREFIXES)
        or any(t in f_key for t in _SINGLE_CLIP_SUBSTRS)
        or f_key in _SINGLE_CLIP_EXACT
    ):
        return False

    has = lambda *toks: any(t in name for t in toks)
    is_std_t5 = has("t5", "t5xxl") and not has("umt5", "byt5", "mt5")
    is_clip_l = has("clip_l", "clip-l", "vi-l")
    is_clip_g = has("clip_g", "clip-g", "openclip", "bigg", "big_g")

    if f_key.startswith("wan"):
        return "umt5" in name
    if f_key == "hunyuan_video_15":
        return ("qwen" in name and has("2.5", "2_5")) if slot_num == 1 else ("byt5" in name)
    if f_key == "hunyuan_video":
        return is_clip_l if slot_num == 1 else has("llava", "llama")
    if f_key == "ltx_video_25":
        if slot_num == 1:
            return (
                "gemma" in name
                and (has("gemma4", "gemma-4", "gemma_4") or ("4" in name and "12b" in name))
                and not has("4b", "-2b", "_2b", "gemma-3", "gemma3", "gemma_3", "gemma-2", "gemma2", "gemma_2")
            )
        return ("proj" in name or ("ltx" in name and "gemma" not in name)) and not has("2.3", "2_3")
    if f_key == "ltx_video_23":
        if slot_num == 1:
            return (
                "gemma" in name
                and (has("gemma3", "gemma-3", "gemma_3") or ("3" in name and "12b" in name))
                and "12b" in name
                and not has("4b", "-2b", "_2b", "gemma4", "gemma-4", "gemma_4", "gemma2", "gemma-2", "gemma_2")
            )
        return ("proj" in name or ("ltx" in name and "gemma" not in name)) and not has("2.5", "2_5")
    if f_key.startswith("ltx") or any(x in f_key for x in ("cogvideo", "mochi", "cosmos")):
        return is_std_t5
    if "minimax" in f_key:
        return ("qwen" in name and "vl" in name) or has("minimax", "h3")
    if "kandinsky" in f_key:
        return ("qwen" in name and has("2.5", "2_5")) if slot_num == 1 else is_clip_l
    if "moss" in f_key:
        return "moss" in name or (
            (has("qwen3.5", "qwen_3.5", "qwen3_5") or ("qwen" in name and has("3.5", "3_5") and "9b" in name))
            and "flux3" not in name
        )
    if "newbie" in f_key:
        if slot_num == 1:
            return (
                "gemma" in name and has("3", "4b")
                and not has("gemma-2", "gemma2", "gemma_2", "gemma4", "gemma-4", "gemma_4", "12b", "2b")
            )
        return "jina" in name
    if "ernie" in f_key:
        return has("ministral", "ernie")
    if "anima" in f_key:
        return "qwen" in name and has("0.6b", "0_6b", "06b")
    if "ideogram" in f_key:
        return "qwen" in name and "vl" in name and "8b" in name
    if "hunyuan" in f_key:
        return (("mt5" in name and "umt5" not in name) or is_std_t5) if slot_num == 1 else is_clip_l
    if f_key.startswith("flux3"):
        return ("qwen" in name and "vl" in name and "4b" in name) or ("flux3" in name and not has("9b", "3.5", "3_5", "upsampler"))
    if f_key == "flux2_dev":
        return "mistral" in name and "ministral" not in name
    if f_key == "flux2_klein_4b":
        return (
            "qwen" in name and "4b" in name
            and not has("vl", "3.5", "3_5", "8b", "9b", "0.6b", "0_6b")
        )
    if f_key.startswith("flux2") or "klein" in f_key:
        return "qwen" in name and "8b" in name and not has("vl", "3.5", "3_5", "4b")
    if "z_image" in f_key:
        return "z_image" in name or (
            has("qwen3", "qwen_3", "qwen-3") and "4b" in name
            and not has("vl", "3.5", "3_5", "8b", "9b", "0.6b", "0_6b")
        )
    if f_key == "qwen_image_edit":
        if has("32b", "minimax", "h3", "4b", "0.6b", "0_6b", "flux3", "3.5", "3_5", "9b", "8b", "pe_t2i", "pe_i2i", "upsampler"):
            return False
        return "qwen" in name and has("2.5", "2_5", "7b")
    if "qwen_image" in f_key:
        if has("32b", "minimax", "h3", "4b", "0.6b", "0_6b", "flux3", "3.5", "3_5", "9b", "pe_t2i", "pe_i2i", "upsampler"):
            return False
        if has("qwen2.5-vl-7b", "qwen_2.5_vl_7b"):
            return True
        if has("2.5", "2_5"):
            return False
        return "qwen" in name and has("8b", "qwen_image", "qwen-image")
    if "chroma" in f_key:
        return is_std_t5
    if "sana" in f_key or "lumina" in f_key:
        return (
            "gemma" in name and has("2b", "gemma-2", "gemma2", "gemma_2")
            and not has("12b", "4b", "gemma3", "gemma-3", "gemma_3", "gemma4", "gemma-4", "gemma_4")
        )
    if f_key.startswith("flux"):
        return is_clip_l if slot_num == 1 else is_std_t5
    if f_key.startswith("sd3"):
        return (is_clip_l, is_clip_g, is_std_t5)[slot_num - 1] if slot_num in (1, 2, 3) else False
    if f_key.startswith("krea"):
        return "krea" in name or ("qwen" in name and "vl" in name and "4b" in name)
    if f_key == "sd2":
        return has("vit-h", "clip_h", "clip-h", "openclip")
    if f_key in ("sd15", "animatediff_sd15"):
        return is_clip_l or "openai" in name
    if f_key.startswith(("sdxl", "pony", "illustrious")) or f_key == "animatediff_sdxl":
        return (is_clip_l or "openai" in name) if slot_num == 1 else is_clip_g
    if f_key.startswith("kolors"):
        return has("chatglm", "glm", "kolors")
    if f_key.startswith(("pixart", "auraflow")):
        return is_std_t5
    return False

_VAE_HEADER_CACHE: dict[str, tuple[float, int, dict]] = {}


def _resolve_vae_file_path(file_name: str) -> str:
    """Resolves a VAE identifier from ComfyUI's vae folder (or verified misplaced VAE in clip/text_encoders)."""
    if not file_name or file_name == "None":
        return ""
    clean = str(file_name).replace("\\", "/").lstrip("/")
    base = os.path.basename(clean)
    for folder_key in ("vae", "clip"):
        for cand in (clean, base):
            try:
                p = folder_paths.get_full_path(folder_key, cand)
                if p and os.path.isfile(p):
                    if folder_key == "clip" and not re.search(
                        r"(?:^|[_\-\s.])(?:vae|taesd|taehv|taew)(?:$|[_\-\s.\d])",
                        os.path.basename(p).lower(),
                    ):
                        continue
                    return p
            except Exception:
                pass
    return file_name if os.path.isfile(file_name) else ""


def _inspect_vae_header_info(file_name: str) -> dict:
    """
    Mtime-cached .safetensors VAE header inspector (0 VRAM, ~0.5ms).
    Returns {'has_header': bool, 'is_vae': bool, 'channels': int|None, 'is_qwen21_vae': bool}.
    """
    default_info = {"has_header": False, "is_vae": False, "channels": None, "is_qwen21_vae": False}
    full_path = _resolve_vae_file_path(file_name)
    if not full_path or not full_path.lower().endswith(".safetensors") or not os.path.isfile(full_path):
        return default_info

    norm_path = os.path.normcase(os.path.abspath(full_path))
    try:
        st = os.stat(full_path)
        mtime, size = float(st.st_mtime), int(st.st_size)
    except OSError:
        return default_info

    cached = _VAE_HEADER_CACHE.get(norm_path)
    if cached is not None and cached[0] == mtime and cached[1] == size:
        return dict(cached[2])

    header = _read_safetensors_header_dict(full_path)
    if not header:
        _VAE_HEADER_CACHE[norm_path] = (mtime, size, default_info)
        return default_info

    keys_set = {k for k in header.keys() if k != "__metadata__"}
    channels = None
    is_qwen21_vae = False
    is_vae = False

    def _shape(key: str):
        v = header.get(key)
        return v.get("shape") if isinstance(v, dict) and isinstance(v.get("shape"), list) else None

    if "taesd_decoder.1.weight" in keys_set:
        s = _shape("taesd_decoder.1.weight")
        if s and len(s) >= 2:
            channels = int(s[1])
            is_vae = True
            if channels == 64:
                is_qwen21_vae = True
    elif "decoder.middle.0.residual.0.gamma" in keys_set:
        is_vae = True
        conv1_s = _shape("decoder.conv1.weight")
        head_s = _shape("decoder.head.2.weight")
        wan22_layout = "decoder.upsamples.0.upsamples.0.residual.2.weight" in keys_set
        if conv1_s and len(conv1_s) >= 2:
            channels = int(conv1_s[1])
        if (
            wan22_layout
            and head_s is not None
            and len(head_s) == 5
            and int(head_s[2]) == 1
            and (channels is None or channels == 64)
        ):
            channels = 64
            is_qwen21_vae = True
        elif channels == 64:
            is_qwen21_vae = True
    elif "decoder.conv_in.weight" in keys_set:
        is_vae = True
        s = _shape("decoder.conv_in.weight")
        if s and len(s) >= 2:
            channels = int(s[1])
    elif "decoder.conv_in.conv.weight" in keys_set:
        is_vae = True
        s = _shape("decoder.conv_in.conv.weight")
        if s and len(s) >= 2:
            channels = int(s[1])
    elif "student.dconv_encoder.proj_out.weight" in keys_set:
        is_vae = True
        channels = 128
    elif any(k.startswith(("decoder.", "first_stage_model.decoder.")) for k in keys_set):
        is_vae = True
        for cand_k in ("first_stage_model.decoder.conv_in.weight", "decoder.conv1.weight"):
            s = _shape(cand_k)
            if s and len(s) >= 2:
                channels = int(s[1])
                break

    info = {
        "has_header": True,
        "is_vae": is_vae,
        "channels": channels,
        "is_qwen21_vae": is_qwen21_vae,
    }
    _VAE_HEADER_CACHE[norm_path] = (mtime, size, info)
    return dict(info)


def _get_available_vae_list() -> list:
    """
    Returns ComfyUI's vae list plus any verified VAE .safetensors files placed
    inside models/text_encoders or models/clip (e.g. qwen_image_2.1_vae_bf16.safetensors).
    """
    vaes = list(get_clean_file_list("vae"))
    seen_lower = {v.lower() for v in vaes if v and v != "None"}
    try:
        for clip_f in folder_paths.get_filename_list("clip") or []:
            norm_f = clip_f.replace("\\", "/").lstrip("/")
            bn = norm_f.split("/")[-1].lower()
            if not re.search(r"(?:^|[_\-\s.])(?:vae|taesd|taehv|taew)(?:$|[_\-\s.\d])", bn):
                continue
            if norm_f.lower() in seen_lower:
                continue
            info = _inspect_vae_header_info(norm_f)
            if info.get("is_vae"):
                vaes.append(norm_f)
                seen_lower.add(norm_f.lower())
    except Exception:
        pass
    return vaes


def _is_vae_match(family_key: str, file_name: str) -> bool:
    """
    Mutually exclusive Spatial VAE matching predicate mirrored from
    web/js/ssg_model_omnibus.js (isVaeHighlighted).
    Strictly separates FLUX.2 VAEs from FLUX.1 ae.safetensors.
    """
    if not file_name or file_name == "None":
        return False
    base_name = file_name.lower().replace("\\", "/").split("/")[-1]
    f_key = (family_key or "").lower().strip()

    if any(x in base_name for x in ("audio", "vocoder", "mmaudio")):
        return False
    if "sana" in f_key:
        return any(x in base_name for x in ("sana", "dc-ae", "dcae"))
    if "anima" in f_key:
        info = _inspect_vae_header_info(file_name)
        if info["has_header"] and info["channels"] is not None and info["channels"] != 16:
            return False
        return ("anima" in base_name or "qwen_image_vae" in base_name) and "2.1" not in base_name and "2_1" not in base_name
    if f_key == "qwen_image_edit":
        if "4b" in base_name or "0.6b" in base_name or "8b" in base_name or "7b" in base_name:
            return False
        info = _inspect_vae_header_info(file_name)
        if info["has_header"] and info["channels"] is not None:
            return info["channels"] == 16 and not info["is_qwen21_vae"] and ("qwen" in base_name or "wan" in base_name)
        return ("qwen_image_vae" in base_name or ("qwen" in base_name and "vae" in base_name)) and "2.1" not in base_name and "2_1" not in base_name
    if "qwen_image" in f_key:
        if "4b" in base_name or "0.6b" in base_name or "8b" in base_name:
            return False
        info = _inspect_vae_header_info(file_name)
        if info["has_header"]:
            # Strictly require a 64-channel Qwen-Image 2.1 VAE (never match 16-ch qwen_image_vae.safetensors)
            return bool(info["is_qwen21_vae"] and info["channels"] == 64)
        return ("qwen" in base_name or "taeqi2" in base_name) and any(
            x in base_name for x in ("2.1", "2_1", "taeqi2")
        )
    if f_key.startswith(("flux2", "flux3")) or any(x in f_key for x in ("moss", "ernie", "ideogram")):
        return (
            any(x in base_name for x in ("flux2", "flux_2", "flux.2", "flux-2", "full_encoder_small_decoder"))
            and not any(x in base_name for x in ("ltx", "qwen", "wan"))
        )
    if f_key.startswith("flux") or any(x in f_key for x in ("chroma", "z_image", "newbie", "auraflow")):
        is_flux1_ae = (
            base_name in ("ae.safetensors", "ae.sft", "flux_vae.safetensors")
            or base_name.startswith("ae.")
            or any(x in base_name for x in ("flux1", "flux_1", "flux-1"))
        )
        return is_flux1_ae and not any(x in base_name for x in ("flux2", "flux_2", "flux.2", "flux-2", "ltx", "qwen", "wan"))
    if f_key.startswith("sd3"):
        return "sd3" in base_name
    if f_key.startswith("krea"):
        info = _inspect_vae_header_info(file_name)
        if info["has_header"] and info["channels"] is not None and info["channels"] != 16:
            return False
        return ("krea" in base_name or "qwen_image_vae" in base_name) and "2.1" not in base_name and "2_1" not in base_name
    if f_key.startswith("lumina"):
        return "lumina" in base_name
    if f_key == "wan_22_ti2v_5b":
        return any(x in base_name for x in ("wan2.2", "wan_2.2", "wan2_2"))
    if f_key.startswith("wan"):
        return "wan" in base_name and "2.2" not in base_name and "2_2" not in base_name
    if f_key == "hunyuan_video_15":
        return "hunyuan" in base_name and ("1.5" in base_name or "1_5" in base_name)
    if "hunyuan" in f_key or "kandinsky" in f_key:
        return "hunyuan" in base_name and "1.5" not in base_name and "1_5" not in base_name
    if f_key == "ltx_video_25":
        return "ltx" in base_name and ("2.5" in base_name or "2_5" in base_name)
    if f_key == "ltx_video_23":
        return "ltx" in base_name and ("2.3" in base_name or "2_3" in base_name)
    if f_key.startswith("ltx"):
        return "ltx" in base_name
    if "minimax" in f_key:
        return "h3" in base_name or "minimax" in base_name
    if "cogvideo" in f_key:
        return "cogvideo" in base_name
    if "mochi" in f_key:
        return "mochi" in base_name
    if "cosmos" in f_key:
        return "cosmos" in base_name
    if f_key.startswith(("sdxl", "sd15", "sd2", "pony", "illustrious", "kolors", "pixart", "animatediff")):
        info = _inspect_vae_header_info(file_name)
        if info["has_header"] and info["channels"] is not None:
            return info["channels"] == 4 and not any(x in base_name for x in ("flux", "wan", "ltx", "qwen"))
        return (
            any(x in base_name for x in ("sdxl", "mse", "vae-ft", "sd15"))
            and not any(x in base_name for x in ("flux", "wan", "ltx"))
        )
    return False


def _is_audio_vae_match(family_key: str, file_name: str) -> bool:
    """
    Mutually exclusive Audio VAE matching predicate mirrored from
    web/js/ssg_model_omnibus.js (isAudioVaeHighlighted).
    """
    if not file_name or file_name == "None":
        return False
    base_name = file_name.lower().replace("\\", "/").split("/")[-1]
    f_key = (family_key or "").lower().strip()
    if not any(x in base_name for x in ("audio", "vocoder", "mmaudio")):
        return False
    if f_key == "ltx_video_25":
        return "ltx" in base_name and ("2.5" in base_name or "2_5" in base_name)
    if f_key == "ltx_video_23":
        return "ltx" in base_name and ("2.3" in base_name or "2_3" in base_name)
    if "minimax" in f_key:
        return "h3" in base_name or "minimax" in base_name
    if "kandinsky_6" in f_key:
        return ("kandinsky" in base_name or "mmaudio" in base_name) and not any(x in base_name for x in ("ltx", "minimax", "h3"))
    return False


# ==========================================================================
# 2. MODEL COMPATIBILITY & SAFETENSORS HEADER / SIDECAR FAMILY SNIFFING
# ==========================================================================

_MODEL_COMPAT_CACHE: dict[str, tuple[float, int, bool, dict]] = {}
_COMPAT_OK: dict = {"compatible": True, "badge": "", "reason": ""}


def _get_runtime_loader_capabilities() -> tuple[bool, bool]:
    """
    Synchronously inspects ComfyUI's live NODE_CLASS_MAPPINGS for optional
    GGUF and MXFP8 loader runtime availability.
    """
    node_mappings = getattr(nodes, "NODE_CLASS_MAPPINGS", None) or {}
    has_gguf_loader = (
        "UnetLoaderGGUF" in node_mappings
        or "CheckpointLoaderSimpleGGUF" in node_mappings
    )
    has_mxfp8_loader = any(
        any(tok in str(k).lower() for tok in ("mxfp8", "mx_fp8", "microscaling"))
        for k in node_mappings.keys()
    )
    return has_gguf_loader, has_mxfp8_loader


def _inspect_model_compatibility(file_path: str, model_identifier: str = "") -> dict:
    """
    Single authoritative compatibility gate for both Model Omnibus and
    The Big Red Button. Performs zero-VRAM deterministic runtime loader
    checks (.gguf / .mxfp8) and mtime-cached .safetensors header pre-scans
    (quantization, packaging, and header integrity).
    """
    raw_str = str(file_path or "").strip()
    id_str = str(model_identifier or "").strip()
    if (not raw_str or raw_str == "None") and (not id_str or id_str == "None"):
        return dict(_COMPAT_OK)

    resolved_path = raw_str
    if resolved_path and not os.path.isfile(resolved_path):
        candidate = _resolve_model_file_path(resolved_path)
        if candidate and os.path.isfile(candidate):
            resolved_path = candidate
    elif not resolved_path and id_str:
        candidate = _resolve_model_file_path(id_str)
        if candidate and os.path.isfile(candidate):
            resolved_path = candidate

    has_gguf_loader, has_mxfp8_loader = _get_runtime_loader_capabilities()

    raw_lower = raw_str.replace("\\", "/").lower()
    id_lower = id_str.replace("\\", "/").lower()
    path_lower = resolved_path.replace("\\", "/").lower()
    probe_strings = (raw_lower, id_lower, path_lower)

    def _check_native_family_support():
        family_key = _resolve_family_with_priority(resolved_path, id_str or raw_str)
        spec = get_model_family_spec(family_key)
        if getattr(spec, "native_comfy_supported", True) is False:
            return {
                "compatible": False,
                "badge": "REQUIRES WRAPPER NODE",
                "reason": (
                    f"{spec.display_name} is not supported by vanilla ComfyUI's native loader "
                    "and requires a dedicated third-party wrapper custom node."
                ),
                "requirement": "wrapper_node",
                "ssg_workflow_supported": False,
            }
        if getattr(spec, "ssg_workflow_supported", True) is False:
            badge = str(getattr(spec, "ssg_unsupported_badge", "") or "UNSUPPORTED IN SSG").strip()
            reason = str(
                getattr(spec, "ssg_unsupported_reason", "")
                or f"{spec.display_name} is not supported in the SSG workflow."
            ).strip()
            return {
                "compatible": False,
                "badge": badge,
                "reason": reason,
                "requirement": "dual_loader" if "DUAL" in badge.upper() else "extra_loader",
                "ssg_workflow_supported": False,
            }
        return None

    # 1. Missing GGUF loader runtime check
    is_gguf = any(
        s.startswith("gguf/") or s.endswith(".gguf")
        for s in probe_strings if s
    )
    if is_gguf:
        if not has_gguf_loader:
            return {
                "compatible": False,
                "badge": "MISSING GGUF LOADER",
                "reason": (
                    "GGUF weights require ComfyUI-GGUF (UnetLoaderGGUF / CheckpointLoaderSimpleGGUF) "
                    "to be installed in ComfyUI."
                ),
            }
        non_native = _check_native_family_support()
        if non_native is not None:
            return non_native
        return dict(_COMPAT_OK)

    # 2. Missing MXFP8 loader runtime check (filename / extension)
    is_mxfp8_name = any(
        ("mxfp8" in s or "mx_fp8" in s or "mx-fp8" in s or s.endswith(".mxfp8"))
        for s in probe_strings if s
    )
    if is_mxfp8_name and not has_mxfp8_loader:
        return {
            "compatible": False,
            "badge": "MISSING MXFP8 LOADER",
            "reason": (
                "MXFP8 / microscaling FP8 weights require a dedicated MXFP8 loader node "
                "and are not supported by ComfyUI's native loader."
            ),
        }

    # 3. Safetensors header integrity, quantization & packaging inspection
    if not resolved_path or not os.path.isfile(resolved_path) or not path_lower.endswith(".safetensors"):
        non_native = _check_native_family_support()
        if non_native is not None:
            return non_native
        return dict(_COMPAT_OK)

    norm_path = os.path.normcase(os.path.abspath(resolved_path))
    corrupt_info = {
        "compatible": False,
        "badge": "CORRUPT HEADER",
        "reason": (
            "Safetensors header is truncated, unreadable, or contains invalid JSON metadata "
            "and will fail ComfyUI's native loader."
        ),
    }

    try:
        st = os.stat(resolved_path)
        mtime = float(st.st_mtime)
        file_size = int(st.st_size)
    except OSError:
        return dict(corrupt_info)

    cached = _MODEL_COMPAT_CACHE.get(norm_path)
    if (
        cached is not None
        and cached[0] == mtime
        and cached[1] == file_size
        and cached[2] == has_mxfp8_loader
    ):
        return dict(cached[3])

    try:
        with open(resolved_path, "rb") as f:
            header_len_bytes = f.read(8)
            if len(header_len_bytes) < 8:
                _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
                return dict(corrupt_info)
            header_len = struct.unpack("<Q", header_len_bytes)[0]
            if header_len <= 0 or header_len > 100 * 1024 * 1024 or (8 + header_len) > file_size:
                _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
                return dict(corrupt_info)
            header_bytes = f.read(header_len)
            if len(header_bytes) < header_len:
                _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
                return dict(corrupt_info)
            header = json.loads(header_bytes.decode("utf-8"))
    except Exception:
        _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
        return dict(corrupt_info)

    if not isinstance(header, dict):
        _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
        return dict(corrupt_info)

    meta = header.get("__metadata__", {})
    quant_meta_raw = meta.get("_quantization_metadata") if isinstance(meta, dict) else None
    has_quant_meta = bool(quant_meta_raw)
    quant_meta_lower = (
        json.dumps(quant_meta_raw).lower()
        if isinstance(quant_meta_raw, (dict, list))
        else str(quant_meta_raw or "").lower()
    )
    tensor_items = [(k, v) for k, v in header.items() if k != "__metadata__"]
    if not tensor_items:
        _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, corrupt_info)
        return dict(corrupt_info)

    keys_lower = [k.lower() for k, _ in tensor_items]
    keys_blob = " ".join(keys_lower)

    warning_info = dict(_COMPAT_OK)

    # Non-native ComfyUI architecture check (e.g., Sana / Kolors requiring third-party wrappers)
    non_native_info = _check_native_family_support()
    if non_native_info is not None:
        warning_info = non_native_info
    # Signature 0: Header-declared MXFP8 when MXFP8 loader is absent
    elif not has_mxfp8_loader and ("mxfp8" in quant_meta_lower or "mx_fp8" in quant_meta_lower):
        warning_info = {
            "compatible": False,
            "badge": "MISSING MXFP8 LOADER",
            "reason": (
                "MXFP8 / microscaling FP8 weights require a dedicated MXFP8 loader node "
                "and are not supported by ComfyUI's native loader."
            ),
        }
    # Signature A: TorchAO / Unsloth Float8Tensor (._weight_qdata)
    elif "_weight_qdata" in keys_blob or any(kl.endswith("._weight_qdata") for kl in keys_lower):
        warning_info = {
            "compatible": False,
            "badge": "TORCHAO / UNSLOTH",
            "reason": (
                "TorchAO / Unsloth _weight_qdata quantization is not supported by ComfyUI's native loader. "
                "Use a ComfyUI BF16, FP8 scaled, int8_convrot, or .gguf build instead."
            ),
        }
    # Signature B: BitsAndBytes NF4 (*.absmax / *.quant_state)
    elif any(kl.endswith((".absmax", ".quant_state")) or ".quant_state." in kl for kl in keys_lower):
        warning_info = {
            "compatible": False,
            "badge": "NF4 / BNB",
            "reason": (
                "BitsAndBytes NF4 quantization requires a dedicated NF4 loader node and will fail "
                "in ComfyUI's native diffusion loader."
            ),
        }
    # Signature C: Non-ConvRot / Non-ComfyUI INT8 (I8 / U8 weights without .comfy_quant / _quantization_metadata / NVFP4)
    elif (
        not has_quant_meta
        and not any(kl.endswith((".comfy_quant", ".weight_scale_2")) for kl in keys_lower)
        and any(
            (
                isinstance(v, dict)
                and str(v.get("dtype", "")).upper() in ("I8", "U8")
                and (".weight" in kl or kl.endswith("weight") or len(v.get("shape") or []) >= 2)
            )
            or kl.endswith((".qweight", ".weight_packed"))
            for (_, v), kl in zip(tensor_items, keys_lower)
        )
    ):
        warning_info = {
            "compatible": False,
            "badge": "NON-COMFY INT8",
            "reason": (
                "This INT8 file is missing ComfyUI .comfy_quant / ConvRot metadata and will fail native loading "
                "('Could not detect model type'). Use a BF16, int8_convrot, or .gguf build instead."
            ),
        }
    # Signature D: Unconverted HuggingFace Diffusers Format
    elif (
        (
            ("mode_blocks.0." in keys_blob or "single_stream_modulations." in keys_blob)
            and not ("content_mode_blocks.image.0." in keys_blob and "single_stream_modulations.txt." in keys_blob)
        )
        or (
            "transformer_blocks.0.attn." in keys_blob
            and "img_in." not in keys_blob
            and "double_blocks.0." not in keys_blob
            and "joint_blocks.0." not in keys_blob
            and "transformer_blocks.0.img_mod." not in keys_blob
            and "txt_in.text_norm." not in keys_blob
        )
    ):
        warning_info = {
            "compatible": False,
            "badge": "DIFFUSERS FMT",
            "reason": (
                "Unconverted HuggingFace Diffusers checkpoint layout is not recognized by ComfyUI's native loader. "
                "Use a ComfyUI-repackaged build."
            ),
        }

    _MODEL_COMPAT_CACHE[norm_path] = (mtime, file_size, has_mxfp8_loader, warning_info)
    return dict(warning_info)


def _is_valid_loaded_clip(clip_obj) -> bool:
    """Returns True only when ComfyUI returned a CLIP wrapper with a populated cond_stage_model."""
    return clip_obj is not None and getattr(clip_obj, "cond_stage_model", None) is not None


def _is_valid_loaded_vae(vae_obj) -> bool:
    """Returns True only when ComfyUI returned a VAE wrapper with a populated first_stage_model."""
    return vae_obj is not None and getattr(vae_obj, "first_stage_model", None) is not None


def _inspect_checkpoint_components(file_path: str):
    """
    Checks a .safetensors JSON header (0 VRAM, ~1ms) and returns
    (has_clip, has_vae) booleans, or None if the file is not a readable .safetensors file.
    For SD3 / SD3.5 checkpoints using `text_encoders.*`, requires all 3 encoders
    (`clip_l`, `clip_g`, `t5xxl`) before reporting embedded CLIP as complete.
    """
    if not file_path or not os.path.isfile(file_path) or not file_path.lower().endswith(".safetensors"):
        return None
    header = _read_safetensors_header_dict(file_path)
    if not header:
        return None

    keys = [k.lower() for k in header.keys() if k != "__metadata__"]
    has_clip = any(
        k.startswith(("conditioner.", "cond_stage_model.", "text_encoders.", "clip_l.", "clip_g.", "t5xxl.", "t5.", "encoder.block."))
        for k in keys
    )
    if has_clip and any(k.startswith("text_encoders.") for k in keys):
        has_te_l = any(k.startswith("text_encoders.clip_l.") for k in keys)
        has_te_g = any(k.startswith("text_encoders.clip_g.") for k in keys)
        has_te_t5 = any(k.startswith(("text_encoders.t5xxl.", "text_encoders.t5.")) for k in keys)
        if (has_te_l or has_te_g) and not (has_te_l and has_te_g and has_te_t5):
            # SD3.5 partial checkpoint missing one or more of (clip_l, clip_g, t5xxl)
            is_sd3_like = any("joint_blocks." in k for k in keys) or "sd3" in os.path.basename(file_path).lower()
            if is_sd3_like:
                has_clip = False
    has_vae = any(
        k.startswith(("first_stage_model.", "vae."))
        for k in keys
    )
    return (bool(has_clip), bool(has_vae))


def _is_monolithic_checkpoint_header(file_path: str) -> bool:
    """
    Checks a .safetensors JSON header (0 VRAM, ~1ms) to detect if a file
    is an all-in-one monolithic checkpoint containing both embedded CLIP
    text encoder and VAE weights.
    """
    comps = _inspect_checkpoint_components(file_path)
    if comps is None:
        return False
    return bool(comps[0] and comps[1])


def _resolve_model_file_path(model_identifier: str) -> str:
    """
    Resolves a Model Omnibus or native ComfyUI model identifier to an absolute path.
    Preserves real nested subfolders (e.g. 'Illustrious/Mergestein/foo.safetensors')
    while stripping only synthetic Omnibus prefixes ('Checkpoints/', 'Diffusion_Models/', 'GGUF/').
    Checks ComfyUI folder_paths and ComfyUI-Lora-Manager configured roots.
    """
    if not model_identifier or model_identifier in ("None", ""):
        return ""
    prefix, rel_path = strip_omnibus_synthetic_prefix(model_identifier)
    if not rel_path:
        return ""
    rel_os = rel_path.replace("/", os.sep)
    rel_variants = [rel_path]
    if rel_os != rel_path:
        rel_variants.append(rel_os)

    if prefix == "Checkpoints":
        folder_order = ("checkpoints",)
    elif prefix == "GGUF":
        folder_order = ("unet_gguf", "unet", "diffusion_models", "checkpoints")
    elif prefix == "Diffusion_Models":
        folder_order = ("diffusion_models", "unet", "unet_gguf", "checkpoints")
    else:
        folder_order = ("checkpoints", "diffusion_models", "unet", "unet_gguf")

    for cat in folder_order:
        if cat not in folder_paths.folder_names_and_paths:
            continue
        for cand_rel in rel_variants:
            try:
                p = folder_paths.get_full_path(cat, cand_rel)
                if p and os.path.isfile(p):
                    return p
            except Exception:
                continue

    lm_kind = "checkpoint" if prefix == "Checkpoints" else ("unet" if prefix in ("Diffusion_Models", "GGUF") else "model")
    lm_path = resolve_asset_path_with_lora_manager(model_identifier, kind=lm_kind)
    if lm_path and os.path.isfile(lm_path):
        return lm_path

    if os.path.isfile(rel_path):
        return rel_path
    if os.path.isfile(rel_os):
        return rel_os
    return ""


def _get_header_tensor_shape(header: dict, *candidate_keys: str):
    """Returns shape list for the first matching key (with or without model.diffusion_model. prefix)."""
    for key in candidate_keys:
        for variant in (key, f"model.diffusion_model.{key}"):
            info = header.get(variant)
            if isinstance(info, dict) and isinstance(info.get("shape"), list) and info["shape"]:
                return info["shape"]
    return None


def _max_indexed_block(keys_lower, prefix_token: str):
    """Returns the highest integer block index matching `<prefix_token>.<int>.` or None."""
    pattern = re.compile(rf"(?:^|\.){re.escape(prefix_token)}\.(\d+)\.")
    max_idx = None
    for k in keys_lower:
        m = pattern.search(k)
        if m:
            idx = int(m.group(1))
            if max_idx is None or idx > max_idx:
                max_idx = idx
    return max_idx


def _read_safetensors_header_dict(file_path: str) -> dict:
    """Reads only the .safetensors JSON header (0 VRAM, ~1ms)."""
    if not file_path or not os.path.isfile(file_path) or not file_path.lower().endswith(".safetensors"):
        return {}
    try:
        with open(file_path, "rb") as f:
            header_len_bytes = f.read(8)
            if len(header_len_bytes) < 8:
                return {}
            header_len = struct.unpack("<Q", header_len_bytes)[0]
            if header_len <= 0 or header_len > 100 * 1024 * 1024:
                return {}
            header = json.loads(f.read(header_len).decode("utf-8", errors="ignore"))
            return header if isinstance(header, dict) else {}
    except Exception:
        return {}


def _read_model_sidecar_metadata(file_path: str, asset_name: str = "", kind: str = "model", lm_record: dict = None) -> dict:
    """
    Reads ComfyUI-Lora-Manager cached/sibling metadata first, then falls back to
    sibling .metadata.json / <file>.metadata.json / .civitai.info next to file_path.
    """
    if lm_record is None and (file_path or asset_name):
        lm_record = find_lora_manager_db_record(asset_name or os.path.basename(file_path or ""), file_path=file_path or "", kind=kind)

    probe_paths = []
    if isinstance(lm_record, dict):
        lm_fp = str(lm_record.get("file_path") or "").strip()
        if lm_fp:
            probe_paths.append(lm_fp)
    if file_path and isinstance(file_path, str):
        probe_paths.append(file_path)

    seen_cands = set()
    for src_fp in probe_paths:
        base_stem = os.path.splitext(src_fp)[0]
        for cand in (f"{base_stem}.metadata.json", f"{src_fp}.metadata.json", f"{base_stem}.civitai.info"):
            norm_c = os.path.normcase(os.path.normpath(os.path.abspath(cand)))
            if norm_c in seen_cands or not os.path.isfile(cand):
                continue
            seen_cands.add(norm_c)
            try:
                with open(cand, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    continue
                civitai = data.get("civitai") if isinstance(data.get("civitai"), dict) else {}
                model_blk = (
                    data.get("model") if isinstance(data.get("model"), dict)
                    else (civitai.get("model") if isinstance(civitai.get("model"), dict) else {})
                )
                base_model = str(
                    data.get("base_model") or data.get("baseModel")
                    or civitai.get("baseModel") or civitai.get("base_model")
                    or model_blk.get("baseModel")
                    or (lm_record.get("base_model") if isinstance(lm_record, dict) else "")
                    or ""
                ).strip()
                model_name = str(
                    data.get("model_name") or data.get("name") or data.get("title")
                    or model_blk.get("name") or civitai.get("name")
                    or (lm_record.get("model_name") if isinstance(lm_record, dict) else "")
                    or ""
                ).strip()
                raw_tags = []
                for src in (data.get("tags"), civitai.get("tags"), model_blk.get("tags")):
                    if isinstance(src, list):
                        raw_tags.extend(str(t).strip() for t in src if str(t).strip())
                    elif isinstance(src, str) and src.strip():
                        raw_tags.extend(p.strip() for p in src.split(",") if p.strip())
                return {"path": cand, "base_model": base_model, "model_name": model_name, "tags": raw_tags, "raw": data}
            except Exception:
                continue

    if isinstance(lm_record, dict):
        return {
            "path": str(lm_record.get("file_path") or ""),
            "base_model": str(lm_record.get("base_model") or "").strip(),
            "model_name": str(lm_record.get("model_name") or lm_record.get("civitai_name") or "").strip(),
            "tags": list(lm_record.get("tags") or []),
            "raw": dict(lm_record),
        }
    return {}


_PIE_TOKEN_RE = re.compile(r"(?:^|[_\-\s./])pie(?:$|[_\-\s./\d]|xl|il|v\d)", re.IGNORECASE)
_FLAN_TOKEN_RE = re.compile(r"(?:^|[_\-\s./])flan(?:$|[_\-\s./\d]|xl|il|v\d)", re.IGNORECASE)


def _is_illustrious_pie_match(probe_lower: str) -> bool:
    if not probe_lower:
        return False
    pie_spec = SSG_MODEL_MATRIX.get("illustrious_pie")
    if pie_spec and any(kw in probe_lower for kw in pie_spec.sniff_keywords if kw):
        return True
    return bool(_PIE_TOKEN_RE.search(probe_lower) or _FLAN_TOKEN_RE.search(probe_lower))


def _sniff_family_from_sidecar(file_path: str, model_identifier: str = "") -> str:
    """Priority 1: Sibling .metadata.json sidecar sniffing (base_model, model name, tags)."""
    sidecar = _read_model_sidecar_metadata(file_path)
    if not sidecar:
        return ""
    base_model = sidecar.get("base_model", "")
    model_name = sidecar.get("model_name", "")
    tags_blob = " ".join(sidecar.get("tags") or [])
    stem = os.path.splitext(os.path.basename(file_path or model_identifier or ""))[0]
    combined_lower = " ".join(x for x in (base_model, model_name, tags_blob, stem) if x).lower()
    base_lower = base_model.lower()

    if base_lower:
        if any(tok in base_lower for tok in ("illustrious", "noob", "ilxl", "illuxl")):
            if _is_illustrious_pie_match(combined_lower):
                return "illustrious_pie"
            ft_spec = SSG_MODEL_MATRIX.get("illustrious_finetune")
            ft_kws = ft_spec.sniff_keywords if ft_spec else ()
            if any(kw in combined_lower for kw in ft_kws if kw) or any(
                k in combined_lower for k in ("anime", "finetune", "v1.1", "v1.2", "chibi")
            ):
                return "illustrious_finetune"
            return "illustrious"
        if "pony" in base_lower or "pdxl" in base_lower:
            return "pony_v6"
        sniffed_base = _sniff_family_key(base_lower, default="__UNKNOWN__")
        if sniffed_base not in ("__UNKNOWN__", "sdxl_base"):
            refined = _sniff_family_key(combined_lower, default="__UNKNOWN__")
            return refined if refined not in ("__UNKNOWN__", "sdxl_base") else sniffed_base
        if sniffed_base == "sdxl_base":
            sub = _sniff_family_key(" ".join(x for x in (model_name, tags_blob, stem) if x), default="__UNKNOWN__")
            if sub in (
                "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie",
                "sdxl_turbo", "sdxl_lightning", "animatediff_sdxl", "kolors"
            ):
                return sub
            return "sdxl_base"

    name_tags = " ".join(x for x in (model_name, tags_blob) if x).strip()
    if name_tags:
        sniffed_nt = _sniff_family_key(name_tags, default="__UNKNOWN__")
        if sniffed_nt != "__UNKNOWN__":
            return sniffed_nt
    return ""


def _extract_comfy_metadata_model_names(meta_dict: dict) -> list:
    """
    Safely extracts candidate model/filename strings from ComfyUI-resaved
    safetensors `__metadata__["prompt"]` and `__metadata__["workflow"]` entries.
    """
    if not isinstance(meta_dict, dict):
        return []

    candidates = []
    seen = set()

    def _add(val):
        if not isinstance(val, str):
            return
        s = val.strip()
        if not s or len(s) > 512:
            return
        key = s.lower()
        if key not in seen:
            seen.add(key)
            candidates.append(s)

    target_input_keys = ("unet_name", "ckpt_name", "model_name", "filename_prefix")
    loader_node_types = (
        "unetloader",
        "checkpointloadersimple",
        "checkpointloader",
        "diffusionmodelloader",
        "modelsave",
        "unetloadergguf",
        "checkpointloadersimplegguf",
    )
    model_ext_re = re.compile(r"\.(?:safetensors|gguf|ckpt|pt|pth|bin)$", re.IGNORECASE)
    fallback_kv_re = re.compile(
        r'"(?:unet_name|ckpt_name|model_name|filename_prefix)"\s*:\s*"([^"\\]+)"',
        re.IGNORECASE,
    )

    prompt_raw = meta_dict.get("prompt")
    if prompt_raw:
        prompt_obj = prompt_raw if isinstance(prompt_raw, dict) else None
        if prompt_obj is None and isinstance(prompt_raw, str):
            try:
                parsed = json.loads(prompt_raw)
                if isinstance(parsed, dict):
                    prompt_obj = parsed
            except Exception:
                for m in fallback_kv_re.finditer(prompt_raw):
                    _add(m.group(1))
        if isinstance(prompt_obj, dict):
            for node_data in prompt_obj.values():
                if not isinstance(node_data, dict):
                    continue
                inputs = node_data.get("inputs")
                if not isinstance(inputs, dict):
                    continue
                for k in target_input_keys:
                    _add(inputs.get(k))

    workflow_raw = meta_dict.get("workflow")
    if workflow_raw:
        workflow_obj = workflow_raw if isinstance(workflow_raw, dict) else None
        if workflow_obj is None and isinstance(workflow_raw, str):
            try:
                parsed = json.loads(workflow_raw)
                if isinstance(parsed, dict):
                    workflow_obj = parsed
            except Exception:
                for m in fallback_kv_re.finditer(workflow_raw):
                    _add(m.group(1))
        if isinstance(workflow_obj, dict):
            nodes_list = workflow_obj.get("nodes")
            if isinstance(nodes_list, list):
                for node in nodes_list:
                    if not isinstance(node, dict):
                        continue
                    node_type = str(node.get("type") or "").strip().lower()
                    widgets = node.get("widgets_values")
                    if not isinstance(widgets, list):
                        continue
                    is_loader = any(lt in node_type for lt in loader_node_types)
                    for w in widgets:
                        if isinstance(w, str) and (is_loader or model_ext_re.search(w.strip())):
                            _add(w)

    return candidates


def _sniff_family_from_safetensors_header(file_path: str) -> str:
    """Priority 2: Safetensors JSON header __metadata__ and tensor key sniffing."""
    header = _read_safetensors_header_dict(file_path)
    if not header:
        return ""
    meta = header.get("__metadata__", {})
    meta_dict = meta if isinstance(meta, dict) else {}
    meta_str = json.dumps(meta_dict).lower() if meta_dict else ""
    keys_lower = [
        k.lower()[len("model.diffusion_model."):] if k.lower().startswith("model.diffusion_model.") else k.lower()
        for k in header.keys()
        if k != "__metadata__"
    ]
    keys_blob = " ".join(keys_lower)
    fp_lower = file_path.lower().replace("\\", "/")

    # 1. LTX-Video / LTX-2.3 / LTX-2.5
    if "audio_adaln_single." in keys_blob or "av_ca_" in keys_blob or "audio_to_video" in keys_blob:
        return "ltx_video_25" if any(x in meta_str or x in fp_lower for x in ("2.5", "2_5")) else "ltx_video_23"
    if "adaln_single." in keys_blob and "patchify_proj." in keys_blob:
        return "ltx_video_2" if any(x in meta_str or x in fp_lower for x in ("2.0", "ltx2", "ltx-2")) else "ltx_video_1"

    # 2. Wan 2.1 / 2.2
    if "text_embedding.0.weight" in keys_blob and "time_embedding." in keys_blob:
        patch_shape = _get_header_tensor_shape(header, "patch_embedding.weight")
        if patch_shape and len(patch_shape) >= 2 and patch_shape[1] == 48:
            return "wan_22_ti2v_5b"
        if any(x in meta_str or x in fp_lower for x in ("2.2", "2_2", "wan22")):
            return "wan_22"
        return "wan_21_i2v" if "img_emb." in keys_blob else "wan_21_t2v"

    # 3. HunyuanVideo 1.0 / 1.5
    if "double_blocks.0.img_attn_qkv" in keys_blob and "txt_in.individual_token_refiner" in keys_blob:
        return "hunyuan_video_15" if ("byt5" in keys_blob or "cond_type_embedding" in keys_blob) else "hunyuan_video"

    # 3b. MOSS-Image (Base / Turbo)
    is_moss_meta = "moss_image" in meta_str or "moss-image" in meta_str
    is_moss_struct = (
        (
            "shared_block_modulation." in keys_blob
            and "layers.0.proj.ffn_up_gate." in keys_blob
        )
        or (
            "shared_block_modulation." in keys_blob
            and "video_head_modulation." in keys_blob
            and "video_embedder." in keys_blob
        )
    )
    if not is_moss_meta and not is_moss_struct and ("img_in." in keys_blob and "txt_in." in keys_blob and "double_blocks.0." in keys_blob):
        if "moss" in fp_lower or "moss" in meta_str:
            is_moss_struct = True
        elif "double_stream_modulation_img." not in keys_blob:
            txt_shape = _get_header_tensor_shape(
                header, "txt_in.weight", "cap_embedder.1.weight", "cap_embedder.0.weight"
            )
            img_shape = _get_header_tensor_shape(header, "img_in.weight")
            if (
                txt_shape and len(txt_shape) >= 2 and int(txt_shape[1]) == 4096
                and img_shape and len(img_shape) >= 2 and int(img_shape[1]) == 128
            ):
                is_moss_struct = True
    if is_moss_meta or is_moss_struct:
        return (
            "moss_image_turbo"
            if any(x in fp_lower or x in meta_str for x in ("turbo", "fast", "distill", "dmd"))
            else "moss_image_base"
        )

    # 3c. Krea 2 / Ideogram 4 / ERNIE-Image (official ComfyUI model_detection.py signatures)
    if "txtfusion.projector." in keys_blob:
        return (
            "krea2_turbo"
            if any(x in fp_lower or x in meta_str for x in ("turbo", "fast", "distill"))
            else "krea2_raw"
        )
    if "embed_image_indicator." in keys_blob:
        if (
            "ref_latent_proj." in keys_blob
            or re.search(r"ideogram[\s._-]*4[._-]?6(?:$|[^0-9])", fp_lower)
            or re.search(r"ideogram[\s._-]*4[._-]?6(?:$|[^0-9])", meta_str)
        ):
            return "ideogram46"
        return "ideogram4"
    if "layers.0.mlp.linear_fc2." in keys_blob:
        return (
            "ernie_image_turbo"
            if any(x in fp_lower or x in meta_str for x in ("turbo", "fast", "distill"))
            else "ernie_image"
        )

    # 4. Flux / Chroma / Flux.2 / Flux.3 (Strictly tensor-key & shape driven first)
    meta_model_id = str(meta_dict.get("model") or "").strip().lower()
    is_flux3_native = (
        ("content_mode_blocks.image.0." in keys_blob and "single_stream_modulations.txt." in keys_blob)
        or "txt_mode_blocks.0." in keys_blob
        or ("early_stream_modulations.txt." in keys_blob and "emb_in.image." in keys_blob)
        or meta_model_id.startswith("f3-")
    )
    if is_flux3_native:
        is_flux3_distilled = (
            "ref_time_in.in_layer." in keys_blob
            or any(x in fp_lower or x in meta_str for x in ("distill", "turbo"))
        )
        return "flux3_klein_distilled" if is_flux3_distilled else "flux3_klein"
    if "distilled_guidance_layer." in keys_blob:
        if any(x in fp_lower or x in meta_str for x in ("gonzalomo", "gonzalo", "turbo", "flash", "fast", "distill", "hyper")):
            return "chroma_turbo"
        return "chroma"
    if "double_stream_modulation_img." in keys_blob:
        txt_shape = _get_header_tensor_shape(header, "txt_in.weight")
        txt_in_dim = int(txt_shape[1]) if (txt_shape and len(txt_shape) >= 2) else None

        hidden_dim = None
        mod_shape = _get_header_tensor_shape(header, "double_stream_modulation_img.lin.weight")
        if mod_shape and len(mod_shape) >= 2:
            hidden_dim = int(mod_shape[1])
        else:
            img_shape = _get_header_tensor_shape(header, "img_in.weight", "txt_in.weight")
            if img_shape and len(img_shape) >= 1:
                hidden_dim = int(img_shape[0])

        max_double = _max_indexed_block(keys_lower, "double_blocks")
        max_single = _max_indexed_block(keys_lower, "single_blocks")

        # FLUX.3 Klein fine-tune tensor signature:
        # Qwen3-VL-4B projection (2560 single-layer or 20480 8-layer tap) vs FLUX.2 Klein 4B (7680, 20 single blocks),
        # FLUX.2 Klein 9B (12288, 24 single blocks), FLUX.2 Dev (15360, 48 single blocks);
        # or 3072 hidden dim with 28 single blocks (max_single >= 24) vs FLUX.2 Klein 4B's 20 (max_single == 19).
        is_flux3_finetune = (
            (txt_in_dim in (2560, 20480))
            or (hidden_dim is not None and hidden_dim <= 3200 and max_single is not None and max_single >= 24)
            or any(x in fp_lower for x in ("flux3", "flux.3", "flux-3", "flux_3"))
            or "flux3" in meta_str
        )
        if is_flux3_finetune:
            is_flux3_distilled = (
                "ref_time_in.in_layer." in keys_blob
                or any(x in fp_lower or x in meta_str for x in ("distill", "turbo"))
            )
            return "flux3_klein_distilled" if is_flux3_distilled else "flux3_klein"

        if (txt_in_dim == 15360) or (hidden_dim is not None and hidden_dim >= 5120) or (max_single is not None and max_single >= 36):
            return "flux2_dev"
        if (txt_in_dim == 7680) or (hidden_dim is not None and hidden_dim <= 3200) or (
            max_double is not None and max_double <= 5 and max_single is not None and max_single <= 20
        ):
            return "flux2_klein_4b"
        if (txt_in_dim == 12288) or (hidden_dim is not None and hidden_dim == 4096) or (
            max_double is not None and max_double >= 6 and max_single is not None and 21 <= max_single <= 30
        ):
            return "flux2_klein_9b"

        if "dev" in fp_lower and "klein" not in fp_lower:
            return "flux2_dev"
        if "4b" in fp_lower:
            return "flux2_klein_4b"
        return "flux2_klein_9b"

    if "double_blocks.0." in keys_blob and "single_blocks.0." in keys_blob:
        if "guidance_in." in keys_blob:
            if "kontext" in fp_lower or "kontext" in meta_str:
                return "flux_kontext"
            return "flux_fast" if any(x in fp_lower for x in ("hyper", "fast", "lightning")) else "flux_dev"
        img_shape = _get_header_tensor_shape(header, "img_in.weight")
        if "time_in." in keys_blob and img_shape and len(img_shape) >= 2 and img_shape[1] == 64:
            return "flux_schnell"

    # 5. Anima (Cosmos-based MiniTrainDIT with LLM adapter)
    if "llm_adapter." in keys_blob:
        return "anima_turbo" if ("turbo" in fp_lower or "fast" in fp_lower or "turbo" in meta_str) else "anima"

    # 6. NextDiT Families (NewBie-Image / Lumina 2 / Z-Image)
    if "cap_embedder." in keys_blob and ("noise_refiner." in keys_blob or "context_refiner." in keys_blob):
        if "clip_text_pooled_proj." in keys_blob:
            return "newbie_image"
        cap_shape = _get_header_tensor_shape(header, "cap_embedder.1.weight", "cap_embedder.0.weight")
        if cap_shape and len(cap_shape) >= 2:
            out_dim, in_dim = int(cap_shape[0]), int(cap_shape[1])
            if out_dim == 3840 or in_dim == 2560:
                return "z_image_turbo" if any(x in fp_lower or x in meta_str for x in ("turbo", "fast", "distill")) else "z_image_base"
            if out_dim == 2304 or in_dim == 2304:
                return "lumina2"

    # 7. Qwen-Image-Edit & Qwen-Image 2.1 (Strictly exclude Mage-Flow whose txt_norm=2560 & proj_out=128)
    txt_norm_shape = _get_header_tensor_shape(header, "txt_norm.weight")
    proj_out_shape = _get_header_tensor_shape(header, "proj_out.weight")
    is_mage_flow_struct = bool(
        txt_norm_shape and int(txt_norm_shape[0]) == 2560
        and proj_out_shape and int(proj_out_shape[0]) == 128
    )
    is_qwen_edit_hint = (
        any(x in fp_lower or x in meta_str for x in ("qwen_image_edit", "qwen-image-edit", "qwenimageedit", "2509", "2511"))
        or ("qwen" in fp_lower and "edit" in fp_lower)
    )
    is_qwen_mmdit_struct = (
        "transformer_blocks.0.attn.norm_q." in keys_blob
        and ("txt_in.text_norm." in keys_blob or "txt_norm.weight" in keys_blob)
    )
    if is_qwen_edit_hint and is_qwen_mmdit_struct and not is_mage_flow_struct:
        if "krea" not in fp_lower and "krea" not in meta_str:
            return "qwen_image_edit"
    is_qwen21_struct = (
        "txt_in.text_norm." in keys_blob
        and "modulation.1." in keys_blob
        and "transformer_blocks.0.attn.norm_q." in keys_blob
    )
    if is_qwen21_struct and not is_mage_flow_struct:
        if "krea" not in fp_lower and "krea" not in meta_str:
            return "qwen_image_21_turbo" if any(x in fp_lower or x in meta_str for x in ("turbo", "fast")) else "qwen_image_21"
    if is_mage_flow_struct:
        return ""

    # 8. AuraFlow / PixArt / HunyuanDiT
    if "double_layers.0." in keys_blob and "single_layers.0." in keys_blob and "cond_seq_linear." in keys_blob:
        return "auraflow"
    if "y_embedder.y_embedding" in keys_blob and "t_embedder.mlp." in keys_blob and "blocks.0.cross_attn." in keys_blob:
        return "pixart"
    if "pooler.q_proj." in keys_blob and "extra_embedder." in keys_blob and "blocks.0.attn1." in keys_blob:
        return "hunyuan_dit_turbo" if ("turbo" in fp_lower or "distill" in fp_lower) else "hunyuan_dit"

    # 9. SD 3.5
    if "joint_blocks.0.context_block" in keys_blob:
        if "turbo" in fp_lower or "fast" in fp_lower:
            return "sd35_large_turbo"
        if "medium" in fp_lower or "2.5b" in fp_lower:
            return "sd35_medium"
        max_joint = _max_indexed_block(keys_lower, "joint_blocks")
        if max_joint is not None and max_joint <= 24:
            return "sd35_medium"
        return "sd35_large"

    # 10. SDXL / Pony / Illustrious / Kolors / SD 1.5 / SD 2
    if "input_blocks." in keys_blob:
        if "label_emb." in keys_blob:
            if "encoder_hid_proj." in keys_blob:
                return "kolors"
            meta_probes = (
                str(meta_dict.get("modelspec.title") or ""),
                str(meta_dict.get("ss_sd_model_name") or ""),
                os.path.basename(fp_lower),
                str(meta_dict.get("ss_base_model_version") or ""),
                str(meta_dict.get("modelspec.architecture") or ""),
                fp_lower,
                meta_str,
            )
            combined_sdxl_probe = " ".join(p for p in meta_probes if p).lower()
            ft_spec = SSG_MODEL_MATRIX.get("illustrious_finetune")
            ft_kws = ft_spec.sniff_keywords if ft_spec else ()
            for probe in meta_probes:
                if not probe:
                    continue
                subtype = _sniff_family_key(probe, default="__UNKNOWN__")
                if subtype in (
                    "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie",
                    "sdxl_turbo", "sdxl_lightning", "animatediff_sdxl", "kolors"
                ):
                    if subtype in ("illustrious", "illustrious_finetune") and _is_illustrious_pie_match(combined_sdxl_probe):
                        return "illustrious_pie"
                    if subtype == "illustrious" and any(kw in combined_sdxl_probe for kw in ft_kws if kw):
                        return "illustrious_finetune"
                    return subtype
            return "sdxl_base"
        attn_k_shape = _get_header_tensor_shape(
            header,
            "input_blocks.1.1.transformer_blocks.0.attn2.to_k.weight",
            "input_blocks.4.1.transformer_blocks.0.attn2.to_k.weight",
        )
        if attn_k_shape and len(attn_k_shape) >= 2 and int(attn_k_shape[1]) == 1024:
            return "sd2"
        return "sd15"

    for m_key in ("ss_base_model_version", "modelspec.architecture", "modelspec.title", "ss_sd_model_name"):
        m_val = str(meta_dict.get(m_key) or "").strip()
        if m_val:
            meta_fam = _sniff_family_key(m_val, default="__UNKNOWN__")
            if meta_fam != "__UNKNOWN__":
                return meta_fam

    for m_val in _extract_comfy_metadata_model_names(meta_dict):
        meta_fam = _sniff_family_key(m_val, default="__UNKNOWN__")
        if meta_fam != "__UNKNOWN__":
            return meta_fam

    return ""


_SDXL_SUBVARIANT_FAMILIES = frozenset({
    "sdxl_base", "sdxl_turbo", "sdxl_lightning",
    "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie",
    "animatediff_sdxl",
})

_TURBO_VARIANT_PAIRS = {
    "flux_dev": ("flux_fast", ("hyper", "fast", "lightning")),
    "flux3_klein": ("flux3_klein_distilled", ("distill", "turbo")),
    "chroma": ("chroma_turbo", ("gonzalomo", "gonzalo", "turbo", "flash", "fast", "distill", "hyper")),
    "moss_image_base": ("moss_image_turbo", ("turbo", "fast", "distill", "dmd")),
    "krea2_raw": ("krea2_turbo", ("turbo", "fast", "distill")),
    "ernie_image": ("ernie_image_turbo", ("turbo", "fast", "distill")),
    "anima": ("anima_turbo", ("turbo", "fast", "distill")),
    "z_image_base": ("z_image_turbo", ("turbo", "fast", "distill")),
    "qwen_image_21": ("qwen_image_21_turbo", ("turbo", "fast")),
    "hunyuan_dit": ("hunyuan_dit_turbo", ("turbo", "distill")),
    "sd35_large": ("sd35_large_turbo", ("turbo", "fast")),
}


def _refine_header_family_subvariant(header_key: str, file_path: str, model_identifier: str = "") -> str:
    """
    Refines a tensor-verified header family ONLY among sub-variants that share
    an identical tensor graph (e.g., SDXL -> Pony/Illustrious/Turbo/Lightning,
    or Base -> Turbo/Distilled within the exact same architecture).
    Never overrides an unambiguous tensor architecture into a different family.
    """
    if not header_key:
        return ""
    sidecar = _read_model_sidecar_metadata(file_path) if file_path else {}

    # 1. Shared SDXL UNet graph refinement (SDXL / Pony / Illustrious / Fine-Tune / Pie / Turbo / Lightning)
    if header_key in _SDXL_SUBVARIANT_FAMILIES:
        sidecar_key = _sniff_family_from_sidecar(file_path, model_identifier=model_identifier) if file_path else ""
        if sidecar_key in _SDXL_SUBVARIANT_FAMILIES:
            # Preserve more specific header detection (e.g. illustrious_pie over generic illustrious)
            if header_key == "illustrious_pie" and sidecar_key in ("illustrious", "illustrious_finetune", "sdxl_base"):
                return header_key
            if header_key == "illustrious_finetune" and sidecar_key in ("illustrious", "sdxl_base"):
                return header_key
            if sidecar_key != "sdxl_base":
                return sidecar_key
        if header_key == "sdxl_base" and model_identifier:
            path_sub = _sniff_family_key(str(model_identifier), default="__UNKNOWN__")
            if path_sub in _SDXL_SUBVARIANT_FAMILIES and path_sub != "sdxl_base":
                return path_sub
        return header_key

    # 2. Same-architecture Base -> Turbo/Distilled refinement from sidecar/identifier
    if header_key in _TURBO_VARIANT_PAIRS:
        turbo_key, turbo_tokens = _TURBO_VARIANT_PAIRS[header_key]
        probe_parts = [
            str(model_identifier or ""),
            os.path.basename(file_path) if file_path else "",
            str(sidecar.get("base_model") or ""),
            str(sidecar.get("model_name") or ""),
            " ".join(sidecar.get("tags") or []),
        ]
        probe_lower = " ".join(p for p in probe_parts if p).lower()
        if any(tok in probe_lower for tok in turbo_tokens):
            return turbo_key

    return header_key


def _resolve_family_with_priority(file_path: str, model_identifier: str = "", hint: str = "") -> str:
    """
    Strict 3-tier architecture detection priority:
      1. .safetensors binary JSON header (tensor keys, tensor shapes, __metadata__)
         with same-graph sub-variant refinement only (SDXL sub-variants, base vs turbo)
      2. Sibling .metadata.json / .civitai.info sidecar metadata
      3. Unified filename / folder-path matching fallback
    """
    if file_path:
        header_key = _sniff_family_from_safetensors_header(file_path)
        if header_key:
            return _refine_header_family_subvariant(header_key, file_path, model_identifier=model_identifier)
        sidecar_key = _sniff_family_from_sidecar(file_path, model_identifier=model_identifier)
        if sidecar_key:
            return sidecar_key

    clean_id = str(model_identifier or "").replace("\\", "/").strip()
    base_stem = os.path.splitext(os.path.basename(clean_id))[0] if clean_id else ""
    if base_stem:
        stem_key = _sniff_family_key(base_stem, default="__UNKNOWN__")
        if stem_key != "__UNKNOWN__":
            return stem_key
    if clean_id:
        path_key = _sniff_family_key(clean_id, default="__UNKNOWN__")
        if path_key != "__UNKNOWN__":
            return path_key
    hint_clean = str(hint or "").strip().lower()
    if hint_clean and hint_clean not in ("auto", "none", "") and hint_clean in SSG_MODEL_MATRIX:
        return hint_clean
    return "sdxl_base"


def _detect_runtime_overrides(file_path: str, model_identifier: str, family_key: str) -> dict:
    """
    Detects outlier runtime overrides cleanly without bloating SSG_MODEL_MATRIX:
      - v_pred / ztsnr checkpoints (NoobAI / RouWei v-pred): ModelSamplingDiscrete (v_prediction + ztsnr), CFG 3.5-4.5
      - 4-8 step distilled community merges (DMD2, PCM, Hyper, Lightning): lcm/euler + sgm_uniform, 4-8 steps, CFG 1.0-1.5
      - Wan 2.1/2.2 distilled (CausVid, Lightx2v, Self-Forcing): 4-8 steps, CFG 1.0
      - LTX Distilled builds: 8 steps, CFG 1.0 (Dev stays 20-30 steps, CFG 3.0)
    """
    overrides = {}
    sidecar = _read_model_sidecar_metadata(file_path) if file_path else {}
    header = _read_safetensors_header_dict(file_path) if file_path else {}
    meta_dict = header.get("__metadata__", {}) if isinstance(header.get("__metadata__"), dict) else {}
    keys_lower = {k.lower() for k in header.keys() if k != "__metadata__"} if header else set()

    probe_parts = [
        str(model_identifier or ""),
        os.path.basename(file_path) if file_path else "",
        str(sidecar.get("base_model") or ""),
        str(sidecar.get("model_name") or ""),
        " ".join(sidecar.get("tags") or []),
        str(meta_dict.get("ss_base_model_version") or ""),
        str(meta_dict.get("modelspec.architecture") or ""),
        str(meta_dict.get("modelspec.title") or ""),
        str(meta_dict.get("ss_sd_model_name") or ""),
    ]
    probe_lower = " ".join(p for p in probe_parts if p).lower()
    f_key = (family_key or "").lower().strip()

    ss_v_param = str(meta_dict.get("ss_v_parameterization") or "").strip().lower()
    has_vpred_tensor = ("v_pred" in keys_lower) or ("ztsnr" in keys_lower)
    has_vpred_meta = (
        ss_v_param in ("true", "1", "yes")
        or any(tok in probe_lower for tok in ("v_pred", "v-pred", "vpred", "v_prediction", "ztsnr", "zero_terminal_snr"))
    )
    if (has_vpred_tensor or has_vpred_meta) and f_key.startswith(("sdxl", "illustrious", "pony", "sd2", "sd15")):
        overrides["v_prediction"] = True
        overrides["ztsnr"] = True
        overrides["cfg"] = 4.0
        overrides["cfg_min"] = 3.5
        overrides["cfg_max"] = 4.5
        overrides["reason"] = "v_pred_ztsnr"

    if f_key.startswith(("sdxl", "illustrious", "pony", "sd15")) and f_key not in ("sdxl_turbo", "sdxl_lightning"):
        is_dmd_pcm = bool(re.search(r"(?:^|[_\-\s./])(?:dmd2|dmd|pcm)(?:$|[_\-\s./\d])", probe_lower))
        is_hyper_light = bool(re.search(r"(?:^|[_\-\s./])(?:hyper|lightning)(?:$|[_\-\s./\d])", probe_lower))
        if is_dmd_pcm or is_hyper_light:
            overrides["distilled_merge"] = True
            overrides["sampler"] = "lcm" if is_dmd_pcm else "euler"
            overrides["scheduler"] = "sgm_uniform"
            overrides["steps"] = 6 if is_dmd_pcm else 8
            overrides["steps_min"] = 4
            overrides["steps_max"] = 8
            overrides["cfg"] = 1.0
            overrides["cfg_min"] = 1.0
            overrides["cfg_max"] = 1.0
            overrides["reason"] = "distilled_4_8_step_merge"

    if f_key.startswith("wan"):
        if any(tok in probe_lower for tok in ("causvid", "lightx2v", "self-forcing", "self_forcing", "selfforcing")):
            overrides["distilled_video"] = True
            overrides["steps"] = 6
            overrides["steps_min"] = 4
            overrides["steps_max"] = 8
            overrides["cfg"] = 1.0
            overrides["cfg_min"] = 1.0
            overrides["cfg_max"] = 1.0
            overrides["reason"] = "wan_distilled"

    if f_key.startswith("ltx"):
        if any(tok in probe_lower for tok in ("distilled", "distill")):
            overrides["distilled_video"] = True
            overrides["steps"] = 8
            overrides["steps_min"] = 6
            overrides["steps_max"] = 8
            overrides["cfg"] = 1.0
            overrides["cfg_min"] = 1.0
            overrides["cfg_max"] = 1.0
            overrides["reason"] = "ltx_distilled"

    return overrides


def _sniff_family_key(model_identifier: str, default: str = "sdxl_base") -> str:
    """
    Intelligently sniffs the target model family from the model filename or path
    when no explicit target_model override is provided in deck_config.
    Aligned with web/js/ssg_bus.js (sniffModelArchitecture).
    """
    if not model_identifier or model_identifier in ("None", ""):
        return default

    name_lower = model_identifier.lower().replace("\\", "/")

    # Specialist New Open DiTs
    if "ideogram" in name_lower:
        if re.search(r"ideogram[\s._-]*4[._-]?6(?:$|[^0-9])", name_lower):
            return "ideogram46"
        return "ideogram4"
    if "newbie" in name_lower:
        return "newbie_image"
    if "ernie" in name_lower:
        return "ernie_image_turbo" if ("turbo" in name_lower or "fast" in name_lower) else "ernie_image"
    if "anima" in name_lower and "animatediff" not in name_lower and "animagine" not in name_lower:
        return "anima_turbo" if ("turbo" in name_lower or "fast" in name_lower) else "anima"

    # Flux Ecosystem (specific before generic)
    if "flux.3" in name_lower or "flux3" in name_lower or "flux-3" in name_lower:
        return "flux3_klein_distilled" if ("distill" in name_lower or "turbo" in name_lower) else "flux3_klein"
    if "flux.2" in name_lower or "flux2" in name_lower or "klein" in name_lower:
        if "dev" in name_lower and "klein" not in name_lower:
            return "flux2_dev"
        return "flux2_klein_4b" if "4b" in name_lower else "flux2_klein_9b"
    if "gonzalomo" in name_lower or "gonzalo" in name_lower:
        return "chroma_turbo"
    if "chroma" in name_lower or "photonic" in name_lower:
        if any(x in name_lower for x in ("turbo", "flash", "fast", "distill", "hyper")):
            return "chroma_turbo"
        return "chroma"
    if "kontext" in name_lower:
        return "flux_kontext"
    if "flux" in name_lower:
        if "schnell" in name_lower:
            return "flux_schnell"
        if "hyper" in name_lower or "lightning" in name_lower or "fast" in name_lower:
            return "flux_fast"
        return "flux_dev"

    # Modern Next-Gen DiTs
    if "moss" in name_lower:
        return "moss_image_turbo" if any(x in name_lower for x in ("turbo", "fast", "distill")) else "moss_image_base"
    if "z_image" in name_lower or "z-image" in name_lower or "zimage" in name_lower:
        return "z_image_turbo" if any(x in name_lower for x in ("turbo", "fast", "distill")) else "z_image_base"
    if (
        any(x in name_lower for x in ("qwen_image_edit", "qwen-image-edit", "qwenimageedit", "2509", "2511"))
        or ("qwen" in name_lower and "edit" in name_lower)
    ):
        return "qwen_image_edit"
    if "noctq" in name_lower or ("qwen" in name_lower and any(x in name_lower for x in ("image", "2.1", "2_1", "dit", "vl"))):
        return "qwen_image_21_turbo" if any(x in name_lower for x in ("turbo", "fast")) else "qwen_image_21"
    # Video & Audio-Visual Families
    if "wan" in name_lower:
        if "2.2" in name_lower or "2_2" in name_lower or "wan22" in name_lower:
            return "wan_22_ti2v_5b" if ("5b" in name_lower or "ti2v" in name_lower) else "wan_22"
        return "wan_21_i2v" if "i2v" in name_lower else "wan_21_t2v"
    if "skyreels" in name_lower:
        return "hunyuan_video" if "v1" in name_lower else "wan_22"
    if "hunyuan" in name_lower:
        if any(x in name_lower for x in ("video", "i2v", "t2v", "1.5", "1_5")):
            return "hunyuan_video_15" if ("1.5" in name_lower or "1_5" in name_lower) else "hunyuan_video"
        if "turbo" in name_lower or "distill" in name_lower:
            return "hunyuan_dit_turbo"
        return "hunyuan_dit"
    if "ltx" in name_lower:
        if "2.5" in name_lower or "2_5" in name_lower:
            return "ltx_video_25"
        if "2.3" in name_lower or "2_3" in name_lower:
            return "ltx_video_23"
        if "2.0" in name_lower or "ltx-2" in name_lower or "ltx2" in name_lower:
            return "ltx_video_2"
        return "ltx_video_1"
    if "minimax" in name_lower or "hailuo" in name_lower:
        return "minimax_h3"
    if "kandinsky" in name_lower:
        if "6" in name_lower:
            return "kandinsky_6"
        if "5" in name_lower:
            return "kandinsky_5"
    if "cogvideo" in name_lower:
        return "cogvideox"
    if "mochi" in name_lower:
        return "mochi"
    if "cosmos" in name_lower:
        return "cosmos_14b" if "14b" in name_lower else "cosmos_7b"
    if "animatediff" in name_lower:
        return "animatediff_sdxl" if "xl" in name_lower else "animatediff_sd15"

    # Krea Ecosystem
    if "krea" in name_lower:
        return "krea2_turbo" if any(x in name_lower for x in ("turbo", "fast", "distill")) else "krea2_raw"

    # Stability MMDiT
    if any(x in name_lower for x in ("sd3.5", "sd35", "sd3_5", "sd_3_5", "sd3")):
        if "turbo" in name_lower or "fast" in name_lower:
            return "sd35_large_turbo"
        if "medium" in name_lower or "2.5b" in name_lower:
            return "sd35_medium"
        return "sd35_large"

    # Specialist Open DiTs
    if "sana" in name_lower:
        return "sana"
    if "lumina" in name_lower:
        return "lumina2"
    if "pixart" in name_lower:
        return "pixart"
    if "auraflow" in name_lower:
        return "auraflow"
    if "kolors" in name_lower:
        return "kolors"

    # Specialized Anime & Scoring (SSOT sniff_keywords aligned with web/js/ssg_bus.js)
    if any(x in name_lower for x in ("pony", "pdxl", "autism")):
        return "pony_v6"

    pie_spec = SSG_MODEL_MATRIX.get("illustrious_pie")
    pie_kws = pie_spec.sniff_keywords if pie_spec else (
        "derbypie", "sweetpie", "applepie", "cherrypie", "illustrious_pie",
        "dessert", "lamington", "kingcake", "king_cake", "king cake",
        "jellyroll", "jelly_roll", "jelly roll", "bananasplit", "banana_split", "banana split",
        "affogato", "chocolatecake", "chocolate_cake", "chocolate cake",
        "donuts", "eclair", "gelato", "honeybun", "honey_bun", "honey bun",
        "icecream", "ice_cream", "ice cream", "macaron", "parfait",
    )
    if any(kw in name_lower for kw in pie_kws if kw) or _FLAN_TOKEN_RE.search(name_lower):
        return "illustrious_pie"

    il_ft_spec = SSG_MODEL_MATRIX.get("illustrious_finetune")
    il_ft_kws = il_ft_spec.sniff_keywords if il_ft_spec else (
        "fluffy", "perfectdeliberate", "janku", "chenkin", "rouwei",
        "wai", "wainsfw", "wai_nsfw", "hassaku", "cyberrealistic_il",
        "plantmilk", "amanatsu", "konpa", "raemu", "obsession",
        "miaomiao", "ilustmix", "prefectillustrious", "prefect_illustrious",
        "novaanime", "nova_anime", "nova3dcg", "nova_3dcg", "kohaku_xl",
    )
    is_il_parent = any(x in name_lower for x in ("illustrious", "noob", "animagine", "ilxl", "illuxl"))
    is_il_finetune_kw = any(k in name_lower for k in il_ft_kws if k)

    if (is_il_parent or is_il_finetune_kw) and _is_illustrious_pie_match(name_lower):
        return "illustrious_pie"
    if is_il_finetune_kw:
        return "illustrious_finetune"
    if is_il_parent:
        is_finetune = any(
            k in name_lower
            for k in ("fluffy", "anime", "finetune", "v1.1", "v1.2", "chibi")
        )
        return "illustrious_finetune" if is_finetune else "illustrious"

    # Unified Matrix SSOT sniff_keywords Fallback
    for f_key, f_spec in SSG_MODEL_MATRIX.items():
        if f_key == "sdxl_base" or not getattr(f_spec, "sniff_keywords", None):
            continue
        if any(kw in name_lower for kw in f_spec.sniff_keywords if kw):
            return f_key

    # SDXL Ecosystem
    if "sdxl" in name_lower:
        if "turbo" in name_lower:
            return "sdxl_turbo"
        if "lightning" in name_lower or "hyper" in name_lower or "fast" in name_lower:
            return "sdxl_lightning"
        return "sdxl_base"

    # Legacy Standard Diffusion
    if any(x in name_lower for x in ("sd2", "sd-2", "sd_2", "768-v", "v2-1", "v2.1")):
        return "sd2"
    if any(x in name_lower for x in ("sd15", "sd-1.5", "sd_1.5", "v1-5", "v1.5")):
        return "sd15"

    return default

