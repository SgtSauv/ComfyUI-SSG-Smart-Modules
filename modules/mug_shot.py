# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/mug_shot.py
# Status: Active Bus Transceiver, Native DOM Mask Ingestion Engine, Zero-Dependency ONNX/Torch Segmentation Pipeline, Standard Comfy Paths, Strict DOM Mask Precedence, Clean Clearance Handling & Robust Hydra Discovery
# ==========================================================================

import os
import io
import gc
import sys
import json
import time
import base64
import importlib.util
import urllib.request
from contextlib import nullcontext
import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image, ImageOps, ImageSequence
import folder_paths
try:
    from server import PromptServer
except ImportError:
    PromptServer = None
from aiohttp import web

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    get_user_ssg_dir,
    parse_bus_lane,
    update_bus_lane,
    unpack_image_batch,
    repack_image_batch,
    save_module_defaults,
)
try:
    from ssg_weight_resolver import (
        classify_sam_checkpoint,
        get_weight_override,
        rank_sam_checkpoints,
        save_weight_override,
        clear_weight_override,
    )
except ImportError:
    from ..data.core.ssg_weight_resolver import (
        classify_sam_checkpoint,
        get_weight_override,
        rank_sam_checkpoints,
        save_weight_override,
        clear_weight_override,
    )

def _is_within_allowed_roots(target_path: str, allowed_roots: list) -> bool:
    """Returns True iff realpath(target_path) resides strictly inside one of allowed_roots."""
    if not target_path or not allowed_roots:
        return False
    try:
        real_target = os.path.normcase(os.path.realpath(target_path))
    except OSError:
        return False
    for root in allowed_roots:
        if not root:
            continue
        try:
            real_root = os.path.normcase(os.path.realpath(root))
            if os.path.commonpath([real_root, real_target]) == real_root:
                return True
        except (ValueError, OSError):
            continue
    return False


def _get_mugshot_allowed_folder_roots() -> list:
    roots = []
    try:
        inp = folder_paths.get_input_directory()
        if inp:
            roots.append(inp)
    except Exception:
        pass
    try:
        ssg_dir = get_user_ssg_dir()
        if ssg_dir:
            roots.append(ssg_dir)
    except Exception:
        pass
    return roots


def _resolve_jailed_folder_path(raw_folder: str):
    """Resolves raw_folder strictly within ComfyUI input/ or user/ssg_suite/."""
    clean = str(raw_folder or "").strip().strip('"').strip("'")
    if not clean:
        return None
    allowed_roots = _get_mugshot_allowed_folder_roots()
    if not allowed_roots:
        return None
    candidate = clean
    if not os.path.isabs(candidate):
        try:
            candidate = os.path.join(folder_paths.get_input_directory(), candidate)
        except Exception:
            candidate = os.path.join(allowed_roots[0], candidate)
    real_candidate = os.path.realpath(candidate)
    if not _is_within_allowed_roots(real_candidate, allowed_roots):
        print(f"[SSG Mugshot Security] Rejected folder_path outside allowed ComfyUI roots: {clean}")
        return None
    if not os.path.isdir(real_candidate):
        return None
    return real_candidate


def _get_mugshot_allowed_image_roots() -> list:
    roots = []
    for getter_name in ("get_input_directory", "get_temp_directory", "get_output_directory"):
        getter = getattr(folder_paths, getter_name, None)
        if callable(getter):
            try:
                p = getter()
                if p:
                    roots.append(p)
            except Exception:
                pass
    return roots


def _resolve_jailed_image_path(image_name: str):
    """Resolves a ComfyUI annotated image filepath and verifies it stays within [input, temp, output].
    Returns (resolved_path_or_none, rejected_outside_roots_bool).
    """
    if not image_name or not isinstance(image_name, str):
        return None, False
    try:
        resolved = folder_paths.get_annotated_filepath(image_name)
    except Exception:
        return None, False
    if not resolved:
        return None, False
    real_resolved = os.path.realpath(resolved)
    allowed_roots = _get_mugshot_allowed_image_roots()
    if not _is_within_allowed_roots(real_resolved, allowed_roots):
        print(f"[SSG Mugshot Security] Rejected image path outside allowed ComfyUI directories: {image_name}")
        return None, True
    if not os.path.isfile(real_resolved):
        return None, False
    return real_resolved, False


# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_mug_shot",
    "display_name": "Mugshot",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "image_in", "type": "IMAGE", "optional": True},
        {"name": "vae", "type": "VAE", "optional": True}
    ],
    "outputs": [
        {"name": "image", "type": "IMAGE", "fallback": None},
        {"name": "mask", "type": "MASK", "fallback": None},
        {"name": "latent", "type": "LATENT", "fallback": None}
    ]
}

# ==========================================================================
# 2. MODEL REGISTRY, AUTO-DOWNLOAD & ONNX DISCOVERY
# ==========================================================================

MODEL_ENDPOINTS = {
    "atr": {
        "filename": "schp-atr-18-int8-static.onnx",
        "url": "https://huggingface.co/pirocheto/schp-atr-18/resolve/main/onnx/schp-atr-18-int8-static.onnx"
    },
    "birefnet": {
        "filename": "birefnet-general.onnx",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx"
    },
    "sam2_weights": {
        "filename": "sam2.1_hiera_base_plus.pt",
        "url": "https://huggingface.co/facebook/sam2.1-hiera-base-plus/resolve/main/sam2.1_hiera_base_plus.pt"
    }
}

# Global predictor cache to eliminate re-initialization lag (SAM 3 preferred, SAM 2 fallback)
_SAM2_PREDICTOR_CACHE = {
    "predictor": None,
    "checkpoint_path": None,
    "current_image_key": None,
    "sam_version": None,
    "sam3_fallback_logged": None
}


def clear_cached_segmenters():
    """Releases cached SAM 3 / SAM 2 predictor weights from VRAM/RAM."""
    cleared = []
    predictor = _SAM2_PREDICTOR_CACHE.get("predictor")
    if predictor is not None:
        cached_ver = _SAM2_PREDICTOR_CACHE.get("sam_version") or "sam2"
        cleared.append(f"{cached_ver}_predictor")
        try:
            if hasattr(predictor, "reset_predictor"):
                predictor.reset_predictor()
        except Exception:
            pass
        try:
            inner = getattr(predictor, "model", None)
            if inner is not None and hasattr(inner, "to"):
                inner.to("cpu")
        except Exception:
            pass
    _SAM2_PREDICTOR_CACHE["predictor"] = None
    _SAM2_PREDICTOR_CACHE["checkpoint_path"] = None
    _SAM2_PREDICTOR_CACHE["current_image_key"] = None
    _SAM2_PREDICTOR_CACHE["sam_version"] = None
    _SAM2_PREDICTOR_CACHE["sam3_fallback_logged"] = None
    gc.collect()
    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    return cleared

def get_segmentation_model_paths():
    """
    Scans ComfyUI standard directories for segmentation models.
    Supports models/onnx, models/background_removal, and models/birefnet.
    """
    search_dirs = []
    
    for folder_key in ["onnx", "background_removal", "birefnet"]:
        try:
            d = folder_paths.get_folder_paths(folder_key)
            if d:
                search_dirs.extend(d)
        except Exception:
            pass

    base_models = folder_paths.models_dir
    for sub in ["onnx", "background_removal", "birefnet"]:
        p = os.path.join(base_models, sub)
        if os.path.exists(p) and p not in search_dirs:
            search_dirs.append(p)

    discovered = {}
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            f_lower = f.lower()
            full_path = os.path.join(d, f)
            if not os.path.isfile(full_path):
                continue
            if ("atr" in f_lower or "parse" in f_lower) and f_lower.endswith(".onnx"):
                discovered["atr"] = full_path
            elif ("birefnet" in f_lower or "rmbg" in f_lower) and f_lower.endswith(".onnx"):
                discovered["birefnet"] = full_path

    return discovered

def _stream_download_file(url: str, dest_path: str, chunk_size: int = 1048576) -> bool:
    """
    Streams a remote URL directly to disk in chunks with safe cleanup on failure.
    """
    try:
        if not isinstance(url, str) or not url.startswith(("https://huggingface.co/", "https://github.com/")):
            raise ValueError(f"Download URL is not on the allowed HuggingFace/GitHub host list: {url}")
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req) as resp, open(dest_path, "wb") as out_file:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
        return True
    except Exception as e:
        print(f"[SSG Mugshot Error] Download failed from {url}: {e}")
        if os.path.exists(dest_path):
            try:
                os.remove(dest_path)
            except Exception:
                pass
        return False

def ensure_model_available(model_key: str) -> str:
    """
    Checks for the requested ONNX model in ComfyUI directories.
    If missing, automatically streams the download directly into models/onnx.
    """
    target = MODEL_ENDPOINTS.get(model_key)
    if not target:
        return None

    paths = get_segmentation_model_paths()
    if model_key in paths and os.path.exists(paths[model_key]):
        return paths[model_key]

    base_models = folder_paths.models_dir
    onnx_dir = os.path.join(base_models, "onnx")
    os.makedirs(onnx_dir, exist_ok=True)

    dest_path = os.path.join(onnx_dir, target["filename"])
    print(f"[SSG Mugshot] Downloading required model '{target['filename']}' from {target['url']}...")

    if _stream_download_file(target["url"], dest_path, chunk_size=1024 * 1024):
        print(f"[SSG Mugshot] Successfully downloaded '{target['filename']}' to {dest_path}.")
        return dest_path
    return None

def _discover_sam_checkpoints(telemetry_path: str = None) -> dict:
    """Scans sam3/sam2/sams via folder_paths & models_dir using shared SAM ranker and honors manual overrides."""
    search_dirs, seen = [], set()

    def _add_dir(p):
        if not p:
            return
        norm = os.path.normcase(os.path.abspath(p))
        if norm not in seen and os.path.isdir(p):
            seen.add(norm)
            search_dirs.append(p)

    for key in ["sam3", "sam2", "sams"]:
        try:
            for p in (folder_paths.get_folder_paths(key) or []):
                _add_dir(p)
        except Exception:
            pass
        try:
            _add_dir(os.path.join(folder_paths.models_dir, key))
        except Exception:
            pass

    valid_exts = (".safetensors", ".pt", ".pth", ".bin")
    ranked_all = rank_sam_checkpoints(search_dirs=search_dirs, extensions=valid_exts)
    sam3_list = [p for p in ranked_all if classify_sam_checkpoint(p)["tier"] == "sam3"]
    sam2_1_list = [p for p in ranked_all if classify_sam_checkpoint(p)["tier"] == "sam2.1"]
    sam2_list = [p for p in ranked_all if classify_sam_checkpoint(p)["tier_group"] == "sam2"]

    def _match_override(name):
        if not name:
            return None
        target = os.path.basename(str(name)).lower()
        for p in ranked_all:
            if os.path.basename(p).lower() == target:
                return p
        return None

    sam3_ckpt = sam3_list[0] if sam3_list else None
    sam2_ckpt = sam2_list[0] if sam2_list else None
    override_used = False

    ov_sam3 = _match_override(get_weight_override("mug_shot", "sam3", telemetry_path=telemetry_path))
    if ov_sam3 and classify_sam_checkpoint(ov_sam3)["tier"] == "sam3":
        sam3_ckpt = ov_sam3
        override_used = True

    ov_sam2 = _match_override(get_weight_override("mug_shot", "sam2", telemetry_path=telemetry_path))
    if ov_sam2 and classify_sam_checkpoint(ov_sam2)["tier_group"] == "sam2":
        sam2_ckpt = ov_sam2
        override_used = True

    ov_sam = _match_override(get_weight_override("mug_shot", "sam", telemetry_path=telemetry_path))
    if ov_sam:
        ov_info = classify_sam_checkpoint(ov_sam)
        override_used = True
        if ov_info["tier"] == "sam3":
            sam3_ckpt = ov_sam
        elif ov_info["tier_group"] == "sam2":
            # Intentional manual downgrade to SAM 2 / 2.1 suppresses higher-tier SAM 3 auto-pick
            sam3_ckpt = None
            sam2_ckpt = ov_sam

    return {
        "sam3_checkpoint_path": sam3_ckpt,
        "sam2_checkpoint_path": sam2_ckpt,
        "sam2_1_checkpoint_path": sam2_1_list[0] if sam2_1_list else None,
        "best_sam_checkpoint_path": sam3_ckpt or sam2_ckpt,
        "sam_ranked": ranked_all,
        "override_used": override_used,
    }


def _find_comfyui_sam3_package_dir() -> str:
    """Locates a bundled ComfyUI SAM 3 loader (e.g. comfyui-rmbg/models/sam3)."""
    roots = []
    try:
        roots.extend(folder_paths.get_folder_paths("custom_nodes") or [])
    except Exception:
        pass
    sibling = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if os.path.isdir(sibling) and sibling not in roots:
        roots.append(sibling)

    for root in roots:
        if not os.path.isdir(root):
            continue
        for folder, sub in (("comfyui-rmbg", "models"), ("ComfyUI-RMBG", "models"), ("ComfyUI-SAM3", ""), ("comfyui-sam3", "")):
            parent = os.path.join(root, folder, sub) if sub else os.path.join(root, folder)
            pkg = os.path.join(parent, "sam3")
            if os.path.isfile(os.path.join(pkg, "model_builder.py")) and os.path.isfile(os.path.join(pkg, "model", "sam3_image_processor.py")):
                return parent
    return None


def _detect_sam3_runtime():
    """Returns (available, backend, extra_sys_path) for SAM 3."""
    if "sam3" in sys.modules or importlib.util.find_spec("sam3") is not None:
        return True, "sam3", None
    comfy_parent = _find_comfyui_sam3_package_dir()
    if comfy_parent and all(importlib.util.find_spec(d) is not None for d in ("einops", "iopath", "safetensors")):
        return True, "comfyui_sam3", comfy_parent
    if importlib.util.find_spec("transformers") is not None:
        try:
            import transformers
            if (
                (hasattr(transformers, "Sam3Model") and hasattr(transformers, "Sam3Processor"))
                or (hasattr(transformers, "Sam3TrackerModel") and hasattr(transformers, "Sam3TrackerProcessor"))
            ):
                return True, "transformers_sam3", None
        except Exception:
            pass
    return False, None, None


def check_sam2_diagnostics() -> dict:
    """Returns granular diagnostic status of the SAM 3 / SAM 2 engine."""
    sam3_pkg_ok, sam3_backend, _ = _detect_sam3_runtime()
    sam2_pkg_ok = ("sam2" in sys.modules) or (importlib.util.find_spec("sam2") is not None)
    found = _discover_sam_checkpoints()
    sam3_ckpt = found["sam3_checkpoint_path"]
    sam2_ckpt = found["sam2_checkpoint_path"]
    sam3_weights_ok = sam3_ckpt is not None
    sam2_weights_ok = sam2_ckpt is not None
    sam3_ready = bool(sam3_pkg_ok and sam3_weights_ok)
    sam2_ready = bool(sam2_pkg_ok and sam2_weights_ok)

    if sam3_ready:
        active_ver, active_ckpt, pkg_ok, w_ok = "sam3", sam3_ckpt, True, True
    elif sam2_ready:
        active_ver, active_ckpt, pkg_ok, w_ok = "sam2", sam2_ckpt, True, True
    else:
        active_ver = None
        active_ckpt = sam3_ckpt or sam2_ckpt
        pkg_ok = bool(sam3_pkg_ok or sam2_pkg_ok)
        w_ok = bool((sam3_pkg_ok and sam3_weights_ok) or (sam2_pkg_ok and sam2_weights_ok) or (not pkg_ok and (sam3_weights_ok or sam2_weights_ok)))

    return {
        "package_installed": pkg_ok,
        "weights_installed": w_ok,
        "checkpoint_path": active_ckpt,
        "is_ready": bool(sam3_ready or sam2_ready),
        "sam3_package_installed": sam3_pkg_ok,
        "sam3_backend": sam3_backend,
        "sam3_weights_installed": sam3_weights_ok,
        "sam3_checkpoint_path": sam3_ckpt,
        "sam2_package_installed": sam2_pkg_ok,
        "sam2_weights_installed": sam2_weights_ok,
        "sam2_checkpoint_path": sam2_ckpt,
        "active_sam_version": active_ver,
    }


check_sam_diagnostics = check_sam2_diagnostics

class _SAM3InteractivePredictorAdapter:
    """SAM2ImagePredictor-compatible adapter for SAM 3 interactive point/box inference."""
    def __init__(self, model, processor, device: str, autocast_dtype=None):
        self.model = model
        self.processor = processor
        self.device = device
        self.autocast_dtype = autocast_dtype or torch.bfloat16
        self._inference_state = None

    def _autocast_ctx(self):
        if str(self.device).startswith("cuda") and torch.cuda.is_available():
            return torch.autocast("cuda", dtype=self.autocast_dtype)
        return nullcontext()

    def reset_predictor(self):
        self._inference_state = None
        try:
            inst = getattr(self.model, "inst_interactive_predictor", None)
            if inst is not None and hasattr(inst, "reset_predictor"):
                inst.reset_predictor()
        except Exception:
            pass

    def set_image(self, image):
        if isinstance(image, np.ndarray):
            pil_img = Image.fromarray(image).convert("RGB")
        elif isinstance(image, Image.Image):
            pil_img = image.convert("RGB")
        else:
            raise ValueError("Unsupported image type for SAM 3 set_image")
        with torch.inference_mode(), self._autocast_ctx():
            self._inference_state = self.processor.set_image(pil_img)

    def predict(
        self,
        point_coords=None,
        point_labels=None,
        box=None,
        mask_input=None,
        multimask_output: bool = True,
        return_logits: bool = False,
        normalize_coords: bool = True,
    ):
        if self._inference_state is None:
            raise RuntimeError("An image must be set with .set_image(...) before prediction.")
        with torch.inference_mode(), self._autocast_ctx():
            masks, scores, low_res = self.model.predict_inst(
                self._inference_state,
                point_coords=point_coords,
                point_labels=point_labels,
                box=box,
                mask_input=mask_input,
                multimask_output=multimask_output,
                return_logits=return_logits,
                normalize_coords=normalize_coords,
            )
        masks_np = np.asarray(masks)
        if masks_np.ndim == 2:
            masks_np = masks_np[None, ...]
        scores_np = np.asarray(scores).reshape(-1)
        return masks_np, scores_np, low_res


def _load_sam3_checkpoint_into_model(model, checkpoint_path: str):
    """Loads .safetensors or .pt/.pth SAM 3 weights with detector/tracker key-mapping."""
    if checkpoint_path.lower().endswith(".safetensors"):
        from safetensors.torch import load_file as safetensors_load_file
        state_dict = safetensors_load_file(checkpoint_path, device="cpu")
    else:
        state_dict = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        if isinstance(state_dict, dict) and "model" in state_dict and isinstance(state_dict["model"], dict):
            state_dict = state_dict["model"]

    if any(k.startswith("detector.") for k in state_dict):
        mapped = {k.replace("detector.", "", 1): v for k, v in state_dict.items() if k.startswith("detector.")}
        if getattr(model, "inst_interactive_predictor", None) is not None:
            mapped.update({
                k.replace("tracker.", "inst_interactive_predictor.model.", 1): v
                for k, v in state_dict.items()
                if k.startswith("tracker.")
            })
    else:
        mapped = state_dict
    model.load_state_dict(mapped, strict=False)


def find_sam2_config_file(target_filename: str) -> str:
    """
    Locates the target SAM 2 YAML configuration across ComfyUI custom nodes
    and python package directories.
    """
    search_dirs = []

    # 1. Check custom_nodes directories
    custom_nodes_dir = folder_paths.get_folder_paths("custom_nodes")
    if custom_nodes_dir:
        for cnd in custom_nodes_dir:
            search_dirs.append(os.path.join(cnd, "comfyui-segment-anything-2", "sam2_configs"))
            search_dirs.append(os.path.join(cnd, "comfyui-segment-anything-2", "configs"))

    # 2. Check site-packages sam2 installation path
    try:
        import sam2
        pkg_root = os.path.dirname(sam2.__file__)
        search_dirs.append(os.path.join(pkg_root, "configs", "sam2.1"))
        search_dirs.append(os.path.join(pkg_root, "configs", "sam2"))
        search_dirs.append(os.path.join(pkg_root, "sam2_configs"))
        search_dirs.append(pkg_root)
    except Exception:
        pass

    # 3. Direct inspection
    for s_dir in search_dirs:
        if not os.path.isdir(s_dir):
            continue
        direct_path = os.path.join(s_dir, target_filename)
        if os.path.isfile(direct_path):
            return direct_path

    # 4. Fallback search across directory trees
    for s_dir in search_dirs:
        parent_dir = os.path.dirname(s_dir)
        if os.path.isdir(parent_dir):
            for root, _, files in os.walk(parent_dir):
                if target_filename in files:
                    return os.path.join(root, target_filename)

    return None

def _init_sam3_predictor(ckpt_path: str, sam3_backend: str, extra_sys_path: str = None):
    """Initializes a SAM 3 interactive predictor from sam3.safetensors or checkpoint."""
    device = "cuda" if torch.cuda.is_available() else "cpu"

    if sam3_backend in ("sam3", "comfyui_sam3"):
        if extra_sys_path and extra_sys_path not in sys.path:
            sys.path.insert(0, extra_sys_path)
        import sam3
        from sam3.model_builder import build_sam3_image_model
        from sam3.model.sam3_image_processor import Sam3Processor

        bpe_path = os.path.join(os.path.dirname(os.path.abspath(sam3.__file__)), "assets", "bpe_simple_vocab_16e6.txt.gz")
        if not os.path.isfile(bpe_path):
            bpe_path = None

        prev_autocast_enabled = torch.is_autocast_enabled("cuda")
        prev_autocast_dtype = (
            torch.get_autocast_dtype("cuda")
            if hasattr(torch, "get_autocast_dtype")
            else torch.get_autocast_gpu_dtype()
        )
        model = None
        try:
            model = build_sam3_image_model(
                bpe_path=bpe_path,
                device="cpu",
                eval_mode=True,
                checkpoint_path=None,
                load_from_HF=False,
                enable_segmentation=True,
                enable_inst_interactivity=True,
            )
        finally:
            # comfyui-rmbg's Sam3TrackerPredictor.__init__ calls bf16_context.__enter__()
            # without exiting it, which leaks CUDA bfloat16 autocast onto the worker thread.
            if model is not None:
                for _owner in (
                    getattr(model, "tracker", None),
                    getattr(getattr(model, "inst_interactive_predictor", None), "model", None),
                ):
                    _bf16_ctx = getattr(_owner, "bf16_context", None) if _owner is not None else None
                    if _bf16_ctx is not None:
                        try:
                            _bf16_ctx.__exit__(None, None, None)
                        except Exception:
                            pass
                        _owner.bf16_context = None
            try:
                torch.set_autocast_enabled("cuda", prev_autocast_enabled)
                if hasattr(torch, "set_autocast_dtype"):
                    torch.set_autocast_dtype("cuda", prev_autocast_dtype)
                elif hasattr(torch, "set_autocast_gpu_dtype"):
                    torch.set_autocast_gpu_dtype(prev_autocast_dtype)
            except Exception:
                pass
        _load_sam3_checkpoint_into_model(model, ckpt_path)
        if device != "cpu":
            model = model.to(device)
        model.eval()
        processor = Sam3Processor(model, device=device)
        autocast_dtype = torch.float16 if "fp16" in os.path.basename(ckpt_path).lower() else torch.bfloat16
        return _SAM3InteractivePredictorAdapter(model, processor, device=device, autocast_dtype=autocast_dtype)

    if sam3_backend == "transformers_sam3":
        ckpt_dir = os.path.dirname(ckpt_path)
        if not os.path.isfile(os.path.join(ckpt_dir, "config.json")):
            raise RuntimeError("transformers Sam3 requires a HuggingFace config.json alongside sam3.safetensors")
        from transformers import Sam3TrackerModel, Sam3TrackerProcessor
        model = Sam3TrackerModel.from_pretrained(ckpt_dir).to(device).eval()
        processor = Sam3TrackerProcessor.from_pretrained(ckpt_dir)

        class _TransformersSam3Adapter:
            def __init__(self, m, proc, dev):
                self.model, self.processor, self.device, self._image = m, proc, dev, None

            def reset_predictor(self):
                self._image = None

            def set_image(self, image):
                self._image = Image.fromarray(image).convert("RGB") if isinstance(image, np.ndarray) else image.convert("RGB")

            def predict(self, point_coords=None, point_labels=None, box=None, multimask_output=True, **kwargs):
                if self._image is None:
                    raise RuntimeError("Image not set.")
                proc_kwargs = {"images": self._image, "return_tensors": "pt"}
                if point_coords is not None:
                    proc_kwargs["input_points"] = [[np.asarray(point_coords).tolist()]]
                if point_labels is not None:
                    proc_kwargs["input_labels"] = [[np.asarray(point_labels).tolist()]]
                if box is not None:
                    proc_kwargs["input_boxes"] = [np.asarray(box).reshape(-1, 4).tolist()]
                inputs = self.processor(**proc_kwargs).to(self.device)
                with torch.inference_mode():
                    outputs = self.model(**inputs, multimask_output=multimask_output)
                masks = self.processor.post_process_masks(outputs.pred_masks.cpu(), inputs["original_sizes"])[0]
                return masks.squeeze(0).numpy().astype(np.float32), outputs.iou_scores.cpu().numpy().reshape(-1), None

        return _TransformersSam3Adapter(model, processor, device)

    raise RuntimeError(f"Unsupported SAM 3 backend: {sam3_backend}")


def detect_sam_runtimes() -> dict:
    """Returns shared SAM 3 and Meta SAM 2 runtime availability for Mugshot & Hold My Beer."""
    sam3_pkg_ok, sam3_backend, sam3_extra_sys_path = _detect_sam3_runtime()
    sam2_pkg_ok = ("sam2" in sys.modules) or (importlib.util.find_spec("sam2") is not None)
    return {
        "sam3_runtime_ok": bool(sam3_pkg_ok),
        "sam3_backend": sam3_backend,
        "sam3_extra_sys_path": sam3_extra_sys_path,
        "sam2_runtime_ok": bool(sam2_pkg_ok),
    }


def init_sam_interactive_predictor(ckpt_path: str, tier: str = None):
    """
    Shared interactive predictor loader for SAM 3 (.safetensors/.pt) and Meta SAM 2.1/2 (.pt).
    Returns a predictor exposing .set_image(rgb_np_or_pil) and .predict(point_coords=..., point_labels=...).
    """
    if not ckpt_path or not os.path.isfile(ckpt_path):
        raise FileNotFoundError(f"SAM checkpoint not found: {ckpt_path}")

    resolved_tier = str(tier or "").strip().lower()
    if not resolved_tier:
        resolved_tier = str(classify_sam_checkpoint(ckpt_path).get("tier_group") or "")

    if resolved_tier == "sam3":
        sam3_pkg_ok, sam3_backend, extra_sys_path = _detect_sam3_runtime()
        if not sam3_pkg_ok:
            raise RuntimeError("SAM 3 runtime is unavailable.")
        return _init_sam3_predictor(ckpt_path, sam3_backend, extra_sys_path)

    if resolved_tier in ("sam2", "sam2.1"):
        from sam2.build_sam import build_sam2
        from sam2.sam2_image_predictor import SAM2ImagePredictor

        cfg_name = "sam2.1_hiera_b+.yaml"
        ckpt_lower = os.path.basename(ckpt_path).lower()
        if "tiny" in ckpt_lower:
            cfg_name = "sam2.1_hiera_t.yaml"
        elif "small" in ckpt_lower:
            cfg_name = "sam2.1_hiera_s.yaml"
        elif "large" in ckpt_lower:
            cfg_name = "sam2.1_hiera_l.yaml"

        device = "cuda" if torch.cuda.is_available() else "cpu"
        config_path = find_sam2_config_file(cfg_name)
        if not config_path:
            legacy_name = cfg_name.replace("sam2.1_", "sam2_")
            config_path = find_sam2_config_file(legacy_name)

        config_arg = config_path if (config_path and os.path.isfile(config_path)) else f"configs/sam2.1/{cfg_name}"
        model = build_sam2(config_arg, ckpt_path, device=device)
        return SAM2ImagePredictor(model)

    raise RuntimeError(f"Unsupported SAM tier for interactive predictor: {resolved_tier}")


def get_sam2_predictor():
    """
    Initializes or retrieves the cached SAM 3 (preferred) or SAM 2 (fallback) predictor.
    When sam3.safetensors is present, attempts SAM 3 initialization first and seamlessly
    falls back to sam2.1_hiera_base_plus.pt (SAM 2) on runtime/load errors.
    """
    diag = check_sam2_diagnostics()
    if not diag["is_ready"]:
        return None

    # ── 1. Prioritize SAM 3 when weights exist on disk ──
    sam3_ckpt = diag.get("sam3_checkpoint_path")
    if sam3_ckpt:
        if (
            _SAM2_PREDICTOR_CACHE["predictor"] is not None
            and _SAM2_PREDICTOR_CACHE["checkpoint_path"] == sam3_ckpt
            and _SAM2_PREDICTOR_CACHE.get("sam_version") == "sam3"
        ):
            return _SAM2_PREDICTOR_CACHE["predictor"]

        sam3_pkg_ok, sam3_backend, extra_sys_path = _detect_sam3_runtime()
        if sam3_pkg_ok:
            try:
                predictor = _init_sam3_predictor(sam3_ckpt, sam3_backend, extra_sys_path)
                _SAM2_PREDICTOR_CACHE["predictor"] = predictor
                _SAM2_PREDICTOR_CACHE["checkpoint_path"] = sam3_ckpt
                _SAM2_PREDICTOR_CACHE["current_image_key"] = None
                _SAM2_PREDICTOR_CACHE["sam_version"] = "sam3"
                _SAM2_PREDICTOR_CACHE["sam3_fallback_logged"] = None
                print(f"[SSG Mugshot] Initialized SAM 3 engine ({sam3_backend}) using checkpoint: {os.path.basename(sam3_ckpt)}")
                return predictor
            except Exception as e:
                if _SAM2_PREDICTOR_CACHE.get("sam3_fallback_logged") != sam3_ckpt:
                    print(f"[SSG Mugshot] SAM 3 load failed ({e}); falling back to SAM 2.")
                    _SAM2_PREDICTOR_CACHE["sam3_fallback_logged"] = sam3_ckpt
        else:
            if _SAM2_PREDICTOR_CACHE.get("sam3_fallback_logged") != sam3_ckpt:
                print(f"[SSG Mugshot] SAM 3 checkpoint found ({os.path.basename(sam3_ckpt)}), but SAM 3 runtime is unavailable; falling back to SAM 2.")
                _SAM2_PREDICTOR_CACHE["sam3_fallback_logged"] = sam3_ckpt

    # ── 2. Fallback to SAM 2 ──
    sam2_ckpt = diag.get("sam2_checkpoint_path")
    if not (diag.get("sam2_package_installed") and sam2_ckpt):
        return None

    if (
        _SAM2_PREDICTOR_CACHE["predictor"] is not None
        and _SAM2_PREDICTOR_CACHE["checkpoint_path"] == sam2_ckpt
        and _SAM2_PREDICTOR_CACHE.get("sam_version") == "sam2"
    ):
        return _SAM2_PREDICTOR_CACHE["predictor"]

    try:
        predictor = init_sam_interactive_predictor(sam2_ckpt, tier="sam2")

        _SAM2_PREDICTOR_CACHE["predictor"] = predictor
        _SAM2_PREDICTOR_CACHE["checkpoint_path"] = sam2_ckpt
        _SAM2_PREDICTOR_CACHE["current_image_key"] = None
        _SAM2_PREDICTOR_CACHE["sam_version"] = "sam2"
        print(f"[SSG Mugshot] Initialized SAM 2 engine using checkpoint: {os.path.basename(sam2_ckpt)}")
        return predictor
    except Exception as e:
        print(f"[SSG Mugshot Error] Failed to initialize SAM 2 predictor: {e}")
        return None

def refine_with_sam2_hybrid(pil_image: Image.Image, rough_mask_tensor: torch.Tensor) -> torch.Tensor:
    """
    Auto-Hybrid Engine: Derives bounding boxes and spatial centroids from the rough
    semantic mask (ATR) and feeds them into SAM 2 to snap cleanly to true boundaries.
    """
    predictor = get_sam2_predictor()
    if predictor is None or rough_mask_tensor is None:
        return rough_mask_tensor

    mask_np = rough_mask_tensor.cpu().numpy().astype(np.uint8)
    if not np.any(mask_np > 0):
        return rough_mask_tensor

    try:
        img_np = np.array(pil_image.convert("RGB"))
        predictor.set_image(img_np)

        # 1. Calculate Bounding Box Guidance [x_min, y_min, x_max, y_max]
        y_indices, x_indices = np.where(mask_np > 0)
        x_min, x_max = int(np.min(x_indices)), int(np.max(x_indices))
        y_min, y_max = int(np.min(y_indices)), int(np.max(y_indices))
        box = np.array([x_min, y_min, x_max, y_max])

        # 2. Extract Positive Centroid & Sample Coordinate Points
        pts = []
        labels = []
        center_x = int(np.median(x_indices))
        center_y = int(np.median(y_indices))
        pts.append([center_x, center_y])
        labels.append(1)

        # Add up to 3 distributed positive prompt points inside the coarse mask
        step = max(1, len(x_indices) // 4)
        for i in range(1, 4):
            idx = min(i * step, len(x_indices) - 1)
            pts.append([int(x_indices[idx]), int(y_indices[idx])])
            labels.append(1)

        point_coords = np.array(pts)
        point_labels = np.array(labels)

        # 3. Predict Sub-Millimeter Edge Snap with SAM 2
        with torch.inference_mode():
            masks, scores, _ = predictor.predict(
                point_coords=point_coords,
                point_labels=point_labels,
                box=box[None, :],
                multimask_output=True
            )

        best_idx = int(np.argmax(scores))
        refined_np = masks[best_idx].astype(np.float32)
        return torch.from_numpy(refined_np)
    except Exception as e:
        print(f"[SSG Mugshot Warning] SAM 2 Hybrid snap failed, falling back to baseline: {e}")
        return rough_mask_tensor

def run_zero_dep_segmentation(pil_image: Image.Image, target_mode: str) -> torch.Tensor:
    """
    Runs segmentation via ONNX Runtime without external build dependencies.
    Auto-detects and uses either onnxruntime-gpu (CUDA) or standard onnxruntime (CPU).
    """
    if target_mode in ("None / Manual Only", "Bypass / Manual Brush"):
        return None

    try:
        import onnxruntime as ort
    except ImportError:
        print("[SSG Mugshot] onnxruntime not found. Auto-segmentation bypassed.")
        return None

    providers = ort.get_available_providers()
    selected_providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if "CUDAExecutionProvider" in providers else ["CPUExecutionProvider"]
    w, h = pil_image.size

    # --- Mode Group A: Garment / Cloth Parsing (ATR Human Parser) ---
    if target_mode in ("Upper Body (Tops)", "Lower Body (Bottoms)", "Full Outfit", "Face & Skin"):
        model_path = ensure_model_available("atr")
        if not model_path or not os.path.exists(model_path):
            print(f"[SSG Mugshot] ATR parser model missing and download failed. Mode: {target_mode}")
            return None

        session = ort.InferenceSession(model_path, providers=selected_providers)
        input_name = session.get_inputs()[0].name
        
        # ATR standard input: 512x512 normalized [-1, 1]
        resized = pil_image.resize((512, 512), Image.Resampling.BILINEAR)
        img_np = np.array(resized).astype(np.float32) / 127.5 - 1.0
        img_np = np.transpose(img_np, (2, 0, 1))
        img_np = np.expand_dims(img_np, axis=0)

        outputs = session.run(None, {input_name: img_np})
        pred_map = np.argmax(outputs[0][0], axis=0)  # Shape: (512, 512)

        target_classes = []
        if target_mode == "Upper Body (Tops)":
            target_classes = [4, 7]  # Upper-clothes, Dress
        elif target_mode == "Lower Body (Bottoms)":
            target_classes = [5, 6]  # Skirt, Pants
        elif target_mode == "Full Outfit":
            target_classes = [4, 5, 6, 7, 8, 17]  # Upper, Skirt, Pants, Dress, Belt, Scarf
        elif target_mode == "Face & Skin":
            target_classes = [11, 12, 13, 14, 15]  # Face, Legs, Arms

        binary_mask = np.isin(pred_map, target_classes).astype(np.float32)
        mask_tensor = torch.from_numpy(binary_mask).unsqueeze(0).unsqueeze(0)
        mask_tensor = F.interpolate(mask_tensor, size=(h, w), mode="nearest").squeeze(0).squeeze(0)

        # Execute Auto-Hybrid Pass if SAM 2 is ready on this machine
        sam2_diag = check_sam2_diagnostics()
        if sam2_diag["is_ready"]:
            mask_tensor = refine_with_sam2_hybrid(pil_image, mask_tensor)

        return mask_tensor

    # --- Mode Group B: High-Precision Subject / Person Isolation (BiRefNet) ---
    elif target_mode in ("Person / Subject", "Background (Invert)"):
        model_path = ensure_model_available("birefnet")
        if not model_path or not os.path.exists(model_path):
            print(f"[SSG Mugshot] BiRefNet model missing and download failed. Mode: {target_mode}")
            return None

        session = ort.InferenceSession(model_path, providers=selected_providers)
        input_cfg = session.get_inputs()[0]
        input_name = input_cfg.name
        
        in_shape = input_cfg.shape
        target_size = (1024, 1024)
        if len(in_shape) == 4 and isinstance(in_shape[2], int) and in_shape[2] > 0:
            target_size = (in_shape[3], in_shape[2])

        resized = pil_image.resize(target_size, Image.Resampling.BILINEAR)
        img_np = np.array(resized).astype(np.float32) / 255.0
        
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        img_np = (img_np - mean) / std
        
        img_np = np.transpose(img_np, (2, 0, 1))
        img_np = np.expand_dims(img_np, axis=0).astype(np.float32)

        outputs = session.run(None, {input_name: img_np})
        pred = outputs[0]
        
        pred_tensor = torch.from_numpy(pred)
        if pred_tensor.ndim == 4:
            pred_tensor = pred_tensor.squeeze(0).squeeze(0)
        elif pred_tensor.ndim == 3:
            pred_tensor = pred_tensor.squeeze(0)

        if pred_tensor.min() < 0.0 or pred_tensor.max() > 1.0:
            pred_tensor = torch.sigmoid(pred_tensor)

        mask_tensor = pred_tensor.unsqueeze(0).unsqueeze(0)
        mask_tensor = F.interpolate(mask_tensor, size=(h, w), mode="bilinear", align_corners=False).squeeze(0).squeeze(0)
        mask_tensor = (mask_tensor > 0.5).float()

        if target_mode == "Background (Invert)":
            mask_tensor = 1.0 - mask_tensor

        return mask_tensor

    return None

# ==========================================================================
# 3. MORPHOLOGICAL MASK PROCESSING ENGINE
# ==========================================================================

def process_inpaint_mask(mask_tensor: torch.Tensor,
                         grow_pixels: int = 0,
                         feather_radius: int = 0,
                         invert: bool = False) -> torch.Tensor:
    if mask_tensor is None:
        return None

    # If the mask is entirely zero (cleared or unmasked), preserve exact zero state
    if torch.max(mask_tensor).item() <= 0.0001:
        return mask_tensor.clone()

    res = mask_tensor.clone()

    if invert:
        res = 1.0 - res

    # 1. Morphological Expansion via 2D MaxPool
    if grow_pixels > 0:
        kernel_size = (grow_pixels * 2) + 1
        padding = grow_pixels
        res_4d = res.unsqueeze(1)
        res_4d = F.max_pool2d(res_4d, kernel_size=kernel_size, stride=1, padding=padding)
        res = res_4d.squeeze(1)

    # 2. Gaussian Edge Feathering
    if feather_radius > 0:
        k_size = (feather_radius * 2) + 1
        sigma = max(0.1, feather_radius / 2.0)
        coords = torch.arange(k_size, dtype=torch.float32) - (k_size - 1) / 2.0
        g_1d = torch.exp(- (coords ** 2) / (2 * (sigma ** 2)))
        g_1d = g_1d / g_1d.sum()

        kernel_2d = g_1d.unsqueeze(1) * g_1d.unsqueeze(0)
        kernel_4d = kernel_2d.view(1, 1, k_size, k_size).to(res.device)

        res_4d = res.unsqueeze(1)
        pad = feather_radius
        res_4d = F.pad(res_4d, (pad, pad, pad, pad), mode="reflect")
        res_4d = F.conv2d(res_4d, kernel_4d)
        res = res_4d.squeeze(1)

    return res.clamp(0.0, 1.0)

# ==========================================================================
# 4. STANDALONE MODULE EXECUTION CONTROLLER
# ==========================================================================

class SSGMugshot:
    """
    SSG Mugshot
    Dual-mode image ingestion engine supporting upstream wire passthrough,
    native disk uploads, directory batch sweeps, aspect-ratio reframing,
    native BiRefNet/ATR zero-dependency auto-segmentation, and a native DOM mask studio.
    """
    def __init__(self):
        self.node_cursors = {}

    @classmethod
    def INPUT_TYPES(cls):
        input_dir = folder_paths.get_input_directory()
        files = []
        if os.path.exists(input_dir):
            files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        image_files = [f for f in files if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff'))]
        if not image_files:
            image_files = ["None"]

        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "image": (sorted(image_files), {
                    "default": image_files[0] if image_files else "None",
                    "image_upload": True
                }),
                "deck_config": ("STRING", {"default": "{}"}),
                "custom_mask_data": ("STRING", {"default": "", "multiline": False}),
            },
            "optional": {
                "image_in": ("IMAGE",),
                "vae": ("VAE",)
            },
            "hidden": {"unique_id": "UNIQUE_ID"}
        }

    @classmethod
    def VALIDATE_INPUTS(cls, image="None", **kwargs):
        return True

    @classmethod
    def IS_CHANGED(cls, target_socket="None", image="None", deck_config="{}", custom_mask_data="", **kwargs):
        cfg = {}
        try:
            cfg = json.loads(deck_config) if deck_config else {}
        except Exception:
            cfg = {}

        if bool(kwargs.get("bypass", cfg.get("bypassed", cfg.get("bypass", False)))):
            return f"bypassed_{deck_config}"

        if cfg.get("ingest_mode", "single") == "folder":
            return float(time.time())

        image_path = None
        if image and image != "None":
            jailed_path, _ = _resolve_jailed_image_path(image)
            image_path = jailed_path
        mtime = os.path.getmtime(image_path) if image_path and os.path.exists(image_path) else 0.0
        mask_len = len(custom_mask_data) if custom_mask_data else 0
        mask_hash = hash(custom_mask_data[:128] + custom_mask_data[-128:]) if mask_len > 256 else hash(custom_mask_data)
        seg_mode = cfg.get("auto_segment_mode", "None / Manual Only")
        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)
        bus_lane = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
        cn_bus = bus_lane.get("controlnet") or {}
        hmb_ingest = str((bus_lane.get("sampling") or {}).get("topology_state") or "").upper() == "INGEST"
        pup_mask_req = bool(cn_bus.get("requires_person_mask") and not cn_bus.get("bypass") and not hmb_ingest)
        return f"{image}_{mtime}_{deck_config}_{mask_hash}_{mask_len}_{seg_mode}_{int(hmb_ingest)}_{int(pup_mask_req)}"

    RETURN_TYPES = ("IMAGE", "MASK", "LATENT")
    RETURN_NAMES = ("image", "mask", "latent")
    FUNCTION = "load_image_pipeline"
    CATEGORY = "SSG Network Logic/Modules"

    def _normalize_and_crop(self, pil_image, target_ratio="Original", crop_mode="Center Crop", max_res=2048):
        pil_image = ImageOps.exif_transpose(pil_image)
        w, h = pil_image.size

        ratio_factors = {
            "1:1 (Square)": (1.0, 1.0),
            "16:9 (Widescreen)": (16.0, 9.0),
            "9:16 (Portrait)": (9.0, 16.0),
            "4:3 (Landscape)": (4.0, 3.0),
            "3:4 (Portrait)": (3.0, 4.0),
            "21:9 (Cinematic)": (21.0, 9.0),
        }

        if target_ratio in ratio_factors:
            rw, rh = ratio_factors[target_ratio]
            target_aspect = rw / rh
            current_aspect = w / h

            if crop_mode == "Center Crop":
                if current_aspect > target_aspect:
                    new_w = int(h * target_aspect)
                    offset_x = (w - new_w) // 2
                    pil_image = pil_image.crop((offset_x, 0, offset_x + new_w, h))
                else:
                    new_h = int(w / target_aspect)
                    offset_y = (h - new_h) // 2
                    pil_image = pil_image.crop((0, offset_y, w, offset_y + new_h))
            elif crop_mode == "Pad / Letterbox":
                if current_aspect > target_aspect:
                    new_h = int(w / target_aspect)
                    padded = Image.new("RGBA" if "A" in pil_image.getbands() else "RGB", (w, new_h), (0, 0, 0, 0) if "A" in pil_image.getbands() else (0, 0, 0))
                    offset_y = (new_h - h) // 2
                    padded.paste(pil_image, (0, offset_y))
                    pil_image = padded
                else:
                    new_w = int(h * target_aspect)
                    padded = Image.new("RGBA" if "A" in pil_image.getbands() else "RGB", (new_w, h), (0, 0, 0, 0) if "A" in pil_image.getbands() else (0, 0, 0))
                    offset_x = (new_w - w) // 2
                    padded.paste(pil_image, (offset_x, 0))
                    pil_image = padded

        w, h = pil_image.size
        if max(w, h) > max_res:
            scale = max_res / max(w, h)
            target_w = max(64, int(w * scale))
            target_h = max(64, int(h * scale))
            pil_image = pil_image.resize((target_w, target_h), Image.Resampling.LANCZOS)

        return pil_image

    def _decode_custom_mask(self, base64_str, target_w, target_h,
                            target_ratio="Original", crop_mode="Center Crop", max_res=2048):
        if not base64_str or not isinstance(base64_str, str) or len(base64_str.strip()) < 32:
            return None

        try:
            clean_b64 = base64_str.strip()
            if "," in clean_b64:
                clean_b64 = clean_b64.split(",", 1)[1]

            img_bytes = base64.b64decode(clean_b64)
            mask_img = Image.open(io.BytesIO(img_bytes)).convert("L")
            mask_img = self._normalize_and_crop(mask_img, target_ratio, crop_mode, max_res)

            if mask_img.size != (target_w, target_h):
                mask_img = mask_img.resize((target_w, target_h), Image.Resampling.BILINEAR)

            mask_np = np.array(mask_img).astype(np.float32) / 255.0
            return torch.from_numpy(mask_np)
        except Exception as e:
            print(f"[SSG Mugshot Error] Failed decoding custom DOM mask: {e}")
            return None

    def load_image_pipeline(self, target_socket="None", image="None", deck_config="{}",
                            custom_mask_data="", image_in=None, vae=None, unique_id=None, **kwargs):
        cfg = {}
        try:
            cfg = json.loads(deck_config) if deck_config else {}
        except Exception:
            cfg = {}

        ingest_mode = cfg.get("ingest_mode", "single")
        folder_path = cfg.get("folder_path", "").strip().strip('"').strip("'")
        target_ratio = cfg.get("target_ratio", "Original")
        crop_mode = cfg.get("crop_mode", "Center Crop")
        max_res = int(cfg.get("max_res", 2048))
        sort_order = cfg.get("sort_order", "Alphabetical")

        mask_grow = int(cfg.get("mask_grow_pixels", 6))
        mask_feather = int(cfg.get("mask_feather_radius", 8))
        invert_mask = bool(cfg.get("invert_mask", False))
        encode_mask_to_latent = bool(cfg.get("encode_mask_to_latent", True))
        auto_segment_mode = cfg.get("auto_segment_mode", "None / Manual Only")

        chunk_size = max(1, int(cfg.get("chunk_size", 2)))
        total_limit = max(1, int(cfg.get("total_limit", 100)))
        reset_requested = cfg.get("reset_cursor", False)
        is_bypassed = bool(kwargs.get("bypass", cfg.get("bypassed", cfg.get("bypass", False))))
        lane = parse_bus_lane(target_socket, default=1, deck_config=cfg)

        # Priority / Conflict Guard between Hold My Beer (INGEST) and Puppeteer Mode 2 (Character Mask)
        bus_lane = SSG_BACKEND_BUS.get(lane, {}) if isinstance(SSG_BACKEND_BUS.get(lane), dict) else {}
        hmb_ingest_active = str((bus_lane.get("sampling") or {}).get("topology_state") or "").upper() == "INGEST"
        cn_bus = bus_lane.get("controlnet") or {}
        puppeteer_wants_person_mask = bool(
            (not hmb_ingest_active)
            and cn_bus.get("requires_person_mask")
            and not cn_bus.get("bypass")
        )
        mask_owner = "HMB_INGEST" if hmb_ingest_active else ("PUPPETEER_CUTOUT" if puppeteer_wants_person_mask else "MANUAL")
        auto_cutout_applied = False

        # ------------------------------------------------------------------
        # TIER 2 SOFT-BYPASS: PASSTHROUGH & COMPLETE PREVIEW SUPPRESSION
        # ------------------------------------------------------------------
        if is_bypassed:
            has_upstream = (image_in is not None and isinstance(image_in, torch.Tensor) and image_in.numel() > 0)
            is_5d = bool(has_upstream and image_in.ndim == 5)
            if has_upstream:
                if is_5d:
                    b_sz, f_cnt, h_dim, w_dim = int(image_in.shape[0]), int(image_in.shape[1]), int(image_in.shape[2]), int(image_in.shape[3])
                    tot_frames = b_sz * f_cnt
                    passthrough_mask = torch.zeros((tot_frames, h_dim, w_dim), dtype=torch.float32)
                else:
                    b_sz = int(image_in.shape[0])
                    f_cnt = 1
                    tot_frames = b_sz
                    h_dim, w_dim = int(image_in.shape[1]), int(image_in.shape[2])
                    passthrough_mask = torch.zeros((b_sz, h_dim, w_dim), dtype=torch.float32)
                result_tuple = (image_in, passthrough_mask, None)
            else:
                b_sz, f_cnt, tot_frames, w_dim, h_dim = 0, 0, 0, 0, 0
                result_tuple = (None, None, None)

            telemetry_envelope = {
                "node_id": str(unique_id) if unique_id is not None else None,
                "bypassed": True,
                "diagnostic_state": "BYPASSED",
                "image_name": str(image) if (image and image != "None") else "",
                "ingest_mode": str(ingest_mode),
                "target_ratio": str(target_ratio),
                "crop_mode": str(crop_mode),
                "has_crop": bool(target_ratio and target_ratio != "Original"),
                "auto_segment_mode": str(auto_segment_mode),
                "has_mask": False,
                "is_video_5d": is_5d,
                "batch_size": b_sz,
                "frame_count": f_cnt,
                "total_frames": tot_frames,
                "width": w_dim,
                "height": h_dim
            }
            update_bus_lane(lane, "ingestion", telemetry_envelope)
            try:
                PromptServer.instance.send_sync("ssg_mug_shot_status", telemetry_envelope)
            except Exception:
                pass
            return {"ui": {"images": []}, "result": result_tuple}

        processed_images = []
        raw_masks = []
        preview_meta = []
        orig_shape = None

        # ------------------------------------------------------------------
        # MODE 1: LIVE WIRE PASSTHROUGH INGEST
        # ------------------------------------------------------------------
        if image_in is not None and isinstance(image_in, torch.Tensor) and image_in.numel() > 0:
            working_in, orig_shape = unpack_image_batch(image_in)
            if target_ratio != "Original" or max(working_in.shape[1], working_in.shape[2]) > max_res:
                norm_frames = []
                for idx in range(working_in.shape[0]):
                    frame_np = (working_in[idx].cpu().numpy().clip(0.0, 1.0) * 255.0).astype(np.uint8)
                    pil_frame = self._normalize_and_crop(Image.fromarray(frame_np), target_ratio, crop_mode, max_res)
                    norm_frames.append(torch.from_numpy(np.array(pil_frame.convert("RGB")).astype(np.float32) / 255.0))
                final_images = torch.stack(norm_frames, dim=0)
            else:
                final_images = working_in.clone()
            b, h, w, _ = final_images.shape

            decoded_mask = self._decode_custom_mask(custom_mask_data, w, h, target_ratio, crop_mode, max_res)
            
            # STRICT DOM MASK PRECEDENCE:
            # Only run headless auto-segmentation if ingest mode is batch/folder (or Puppeteer Mode 2 requests a cutout) and no DOM mask is provided.
            if decoded_mask is not None:
                mask_batch = decoded_mask.unsqueeze(0).repeat(b, 1, 1)
            elif ingest_mode == "folder" and auto_segment_mode != "None / Manual Only":
                first_frame_np = (final_images[0].cpu().numpy() * 255.0).astype(np.uint8)
                pil_frame = Image.fromarray(first_frame_np)
                auto_mask = run_zero_dep_segmentation(pil_frame, auto_segment_mode)
                mask_batch = auto_mask.unsqueeze(0).repeat(b, 1, 1) if auto_mask is not None else torch.zeros((b, h, w), dtype=torch.float32)
            elif puppeteer_wants_person_mask:
                auto_frames = []
                for idx in range(b):
                    f_np = (final_images[idx].cpu().numpy().clip(0.0, 1.0) * 255.0).astype(np.uint8)
                    a_mask = run_zero_dep_segmentation(Image.fromarray(f_np), "Person / Subject")
                    auto_frames.append(a_mask if a_mask is not None else torch.zeros((h, w), dtype=torch.float32))
                mask_batch = torch.stack(auto_frames, dim=0)
                auto_cutout_applied = True
            else:
                mask_batch = torch.zeros((b, h, w), dtype=torch.float32)

            raw_masks = mask_batch

        # ------------------------------------------------------------------
        # MODE 2: DISK FILE OR DIRECTORY BATCH INGEST
        # ------------------------------------------------------------------
        else:
            pil_images = []
            comfy_input_dir = os.path.abspath(folder_paths.get_input_directory())

            jailed_folder = _resolve_jailed_folder_path(folder_path) if (ingest_mode == "folder" and folder_path) else None
            if ingest_mode == "folder" and jailed_folder:
                norm_folder_key = os.path.abspath(jailed_folder)

                if reset_requested or norm_folder_key not in self.node_cursors:
                    self.node_cursors[norm_folder_key] = max(0, int(cfg.get("current_cursor", 0)))

                valid_exts = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff')
                discovered = []
                for root, _, files in os.walk(jailed_folder):
                    for f in files:
                        if f.lower().endswith(valid_exts):
                            cand_file = os.path.join(root, f)
                            if _is_within_allowed_roots(cand_file, [jailed_folder]):
                                discovered.append(cand_file)
                    if not cfg.get("recursive", False):
                        break

                if sort_order == "Alphabetical":
                    discovered.sort()
                elif sort_order == "Date Modified":
                    discovered.sort(key=lambda p: os.path.getmtime(p))
                elif sort_order == "Reverse":
                    discovered.sort(reverse=True)

                total_discovered = len(discovered)
                effective_total = min(total_discovered, total_limit)

                current_cursor = self.node_cursors.get(norm_folder_key, 0)
                if current_cursor >= effective_total:
                    current_cursor = 0

                end_slice = min(current_cursor + chunk_size, effective_total)
                selected_files = discovered[current_cursor:end_slice]

                for file_path in selected_files:
                    try:
                        img = Image.open(file_path)
                        for frame in ImageSequence.Iterator(img):
                            pil_images.append(frame.copy())
                            if len(pil_images) >= chunk_size:
                                break

                        abs_file = os.path.abspath(file_path)
                        if _is_within_allowed_roots(abs_file, [comfy_input_dir]):
                            rel_sub = os.path.relpath(os.path.dirname(abs_file), comfy_input_dir)
                            subfolder_val = "" if rel_sub == "." else rel_sub
                        else:
                            subfolder_val = os.path.relpath(os.path.dirname(file_path), jailed_folder)
                            if subfolder_val == ".":
                                subfolder_val = ""

                        preview_meta.append({
                            "filename": os.path.basename(file_path),
                            "subfolder": subfolder_val,
                            "type": "input"
                        })

                        if len(pil_images) >= chunk_size:
                            break
                    except Exception as e:
                        print(f"[SSG Mugshot] Skipped image {file_path}: {e}")

                next_cursor = current_cursor + len(selected_files)
                if next_cursor >= effective_total:
                    next_cursor = 0
                self.node_cursors[norm_folder_key] = next_cursor

            else:
                resolved_path, _rejected = _resolve_jailed_image_path(image)
                if resolved_path and os.path.isfile(resolved_path):
                    img = Image.open(resolved_path)
                    for frame in ImageSequence.Iterator(img):
                        pil_images.append(frame.copy())
                    preview_meta.append({"filename": image, "subfolder": "", "type": "input"})

            if not pil_images:
                idle_envelope = {
                    "node_id": str(unique_id) if unique_id is not None else None,
                    "bypassed": False,
                    "diagnostic_state": "IDLE",
                    "image_name": "",
                    "ingest_mode": str(ingest_mode),
                    "target_ratio": str(target_ratio),
                    "crop_mode": str(crop_mode),
                    "has_crop": bool(target_ratio and target_ratio != "Original"),
                    "auto_segment_mode": str(auto_segment_mode),
                    "has_mask": False,
                    "is_video_5d": False,
                    "batch_size": 0,
                    "frame_count": 0,
                    "total_frames": 0,
                    "width": 0,
                    "height": 0
                }
                update_bus_lane(lane, "ingestion", idle_envelope)
                try:
                    PromptServer.instance.send_sync("ssg_mug_shot_status", idle_envelope)
                except Exception:
                    pass
                zero_tensor = torch.zeros((1, 512, 512, 3), dtype=torch.float32)
                zero_mask = torch.zeros((1, 512, 512), dtype=torch.float32)
                zero_latent = {"samples": torch.zeros((1, 4, 64, 64), dtype=torch.float32)}
                return {"ui": {"images": []}, "result": (zero_tensor, zero_mask, zero_latent)}

            base_size = None
            batch_auto_masks = []
            for pil_img in pil_images:
                processed_pil = self._normalize_and_crop(pil_img, target_ratio, crop_mode, max_res)

                if base_size is None:
                    base_size = processed_pil.size
                else:
                    if processed_pil.size != base_size:
                        processed_pil = processed_pil.resize(base_size, Image.Resampling.LANCZOS)

                rgb_img = processed_pil.convert("RGB")
                img_np = np.array(rgb_img).astype(np.float32) / 255.0
                processed_images.append(torch.from_numpy(img_np))

                # Batch auto-segmentation is ONLY executed when sweeping a directory
                if ingest_mode == "folder" and auto_segment_mode != "None / Manual Only":
                    a_mask = run_zero_dep_segmentation(rgb_img, auto_segment_mode)
                    batch_auto_masks.append(a_mask if a_mask is not None else torch.zeros((base_size[1], base_size[0]), dtype=torch.float32))

            final_images = torch.stack(processed_images, dim=0)
            target_w, target_h = base_size

            decoded_dom_mask = self._decode_custom_mask(custom_mask_data, target_w, target_h, target_ratio, crop_mode, max_res)

            # In single image mode, the Mask Studio is the exclusive authority unless Puppeteer Mode 2 requests a person cutout (and HMB is not in INGEST)
            if decoded_dom_mask is not None:
                raw_masks = decoded_dom_mask.unsqueeze(0).repeat(final_images.shape[0], 1, 1)
            elif batch_auto_masks and ingest_mode == "folder":
                raw_masks = torch.stack(batch_auto_masks, dim=0)
            elif puppeteer_wants_person_mask:
                cutout_masks = []
                for idx in range(final_images.shape[0]):
                    f_np = (final_images[idx].cpu().numpy().clip(0.0, 1.0) * 255.0).astype(np.uint8)
                    a_mask = run_zero_dep_segmentation(Image.fromarray(f_np), "Person / Subject")
                    cutout_masks.append(a_mask if a_mask is not None else torch.zeros((target_h, target_w), dtype=torch.float32))
                raw_masks = torch.stack(cutout_masks, dim=0)
                auto_cutout_applied = True
            else:
                raw_masks = torch.zeros((final_images.shape[0], target_h, target_w), dtype=torch.float32)

        # ------------------------------------------------------------------
        # MORPHOLOGICAL EXPANSION & GAUSSIAN FEATHERING
        # ------------------------------------------------------------------
        final_masks = process_inpaint_mask(
            raw_masks,
            grow_pixels=mask_grow,
            feather_radius=mask_feather,
            invert=invert_mask
        )

        is_5d_input = (orig_shape is not None and len(orig_shape) == 5)
        total_frames = int(final_images.shape[0])
        video_batch_size = int(orig_shape[0]) if is_5d_input else total_frames
        video_frame_count = int(orig_shape[1]) if is_5d_input else 1

        if final_masks is not None:
            if final_masks.ndim == 2:
                final_masks = final_masks.unsqueeze(0)
            if final_masks.shape[0] != total_frames:
                final_masks = (
                    final_masks.repeat(total_frames, 1, 1)
                    if final_masks.shape[0] == 1
                    else final_masks[:total_frames]
                )

        def _make_fallback_zero_latent():
            lat_h = max(1, int(final_images.shape[1]) // 8)
            lat_w = max(1, int(final_images.shape[2]) // 8)
            if is_5d_input:
                return {"samples": torch.zeros((video_batch_size, 4, video_frame_count, lat_h, lat_w), dtype=torch.float32)}
            return {"samples": torch.zeros((total_frames, 4, lat_h, lat_w), dtype=torch.float32)}

        # ------------------------------------------------------------------
        # DYNAMIC VAE LATENT ENCODING PASS
        # ------------------------------------------------------------------
        if vae is not None:
            try:
                tiled_encode = cfg.get("tiled_encode", False)
                tile_size = int(cfg.get("encode_tile_size", 512))

                pixels = final_images
                if is_5d_input and video_batch_size > 1:
                    encoded_clips = []
                    for clip_idx in range(video_batch_size):
                        c_start = clip_idx * video_frame_count
                        clip_pix = pixels[c_start:c_start + video_frame_count, :, :, :3]
                        clip_enc = (
                            vae.encode_tiled(clip_pix, tile_x=tile_size, tile_y=tile_size)
                            if (tiled_encode and hasattr(vae, "encode_tiled"))
                            else vae.encode(clip_pix)
                        )
                        encoded_clips.append(clip_enc)
                    encoded_samples = torch.cat(encoded_clips, dim=0)
                elif tiled_encode and hasattr(vae, "encode_tiled"):
                    encoded_samples = vae.encode_tiled(pixels[:, :, :, :3], tile_x=tile_size, tile_y=tile_size)
                else:
                    encoded_samples = vae.encode(pixels[:, :, :, :3])

                final_latent = {"samples": encoded_samples}

                has_active_mask = (final_masks is not None) and (torch.max(final_masks).item() > 0.001)
                if encode_mask_to_latent and has_active_mask and not auto_cutout_applied:
                    if encoded_samples.ndim == 5:
                        lat_b, _, lat_t, lat_h, lat_w = encoded_samples.shape
                        if is_5d_input and final_masks.shape[0] == video_batch_size * video_frame_count:
                            mask_5d = final_masks.reshape(
                                video_batch_size, 1, video_frame_count, final_masks.shape[1], final_masks.shape[2]
                            )
                        else:
                            mask_5d = final_masks.unsqueeze(0).unsqueeze(0)
                        if mask_5d.shape[2:] != (lat_t, lat_h, lat_w):
                            mask_5d = F.interpolate(mask_5d, size=(lat_t, lat_h, lat_w), mode="trilinear", align_corners=False)
                        if mask_5d.shape[0] != lat_b:
                            mask_5d = mask_5d.repeat(lat_b, 1, 1, 1, 1) if mask_5d.shape[0] == 1 else mask_5d[:lat_b]
                        final_latent["noise_mask"] = mask_5d
                    else:
                        mask_for_latent = final_masks.unsqueeze(1)
                        if mask_for_latent.shape[-2:] != encoded_samples.shape[-2:]:
                            mask_for_latent = F.interpolate(
                                mask_for_latent,
                                size=encoded_samples.shape[-2:],
                                mode="bilinear",
                                align_corners=False
                            )
                        final_latent["noise_mask"] = mask_for_latent.squeeze(1)
            except Exception as e:
                print(f"[SSG Mugshot Error] VAE Encoding fault: {e}")
                final_latent = _make_fallback_zero_latent()
        else:
            final_latent = _make_fallback_zero_latent()

        resolved_img_name = ""
        if preview_meta and isinstance(preview_meta[0], dict) and preview_meta[0].get("filename"):
            resolved_img_name = str(preview_meta[0]["filename"])
        elif image_in is not None and isinstance(image_in, torch.Tensor) and image_in.numel() > 0:
            resolved_img_name = "WIRE INPUT"
        elif image and image != "None":
            resolved_img_name = str(image)

        telemetry_envelope = {
            "node_id": str(unique_id) if unique_id is not None else None,
            "bypassed": False,
            "diagnostic_state": "ACTIVE",
            "image_name": resolved_img_name,
            "ingest_mode": str(ingest_mode),
            "target_ratio": str(target_ratio),
            "crop_mode": str(crop_mode),
            "has_crop": bool(target_ratio and target_ratio != "Original"),
            "auto_segment_mode": str(auto_segment_mode),
            "has_mask": bool(final_masks is not None and torch.max(final_masks).item() > 0.001),
            "mask_owner": mask_owner,
            "is_video_5d": bool(is_5d_input),
            "batch_size": int(video_batch_size),
            "frame_count": int(video_frame_count),
            "total_frames": int(total_frames),
            "width": int(final_images.shape[2]),
            "height": int(final_images.shape[1])
        }
        update_bus_lane(lane, "ingestion", telemetry_envelope)
        try:
            PromptServer.instance.send_sync("ssg_mug_shot_status", telemetry_envelope)
        except Exception:
            pass

        # Silently save user-tuned Mugshot segmentation & masking defaults into module_defaults.json
        save_module_defaults("mug_shot", {
            "auto_segment_mode": str(auto_segment_mode),
            "sam2_choice": str(cfg.get("sam2_choice", "prompt")),
            "mask_grow_pixels": int(mask_grow),
            "mask_feather_radius": int(mask_feather),
            "invert_mask": bool(invert_mask),
            "encode_mask_to_latent": bool(encode_mask_to_latent),
            "tiled_encode": bool(cfg.get("tiled_encode", False)),
            "encode_tile_size": int(cfg.get("encode_tile_size", 512)),
            "brush_radius": int(cfg.get("brush_radius", 35)),
            "target_ratio": str(target_ratio),
            "crop_mode": str(crop_mode),
            "max_res": int(max_res),
        })
        if cfg.get("sam_model_explicit"):
            _sam_ov = str(cfg.get("sam_model_override") or "").strip()
            if not _sam_ov or _sam_ov.upper() == "AUTO":
                clear_weight_override("mug_shot", "sam")
            else:
                save_weight_override("mug_shot", "sam", _sam_ov)

        output_images = repack_image_batch(final_images, orig_shape) if orig_shape is not None else final_images
        return {"ui": {"images": preview_meta}, "result": (output_images, final_masks, final_latent)}

# ==========================================================================
# 5. SERVER API ROUTES: AUTO-HYBRID, POINT-SNAP & DIRECT SAM 2 WEIGHT FETCHER
# ==========================================================================

def _mugshot_route(method: str, path: str):
    inst = getattr(PromptServer, "instance", None) if PromptServer is not None else None
    if inst is not None and hasattr(inst, "routes"):
        return getattr(inst.routes, method)(path)
    return lambda fn: fn


@_mugshot_route("get", "/ssg/mugshot/sam_diagnostics")
async def ssg_mugshot_sam_diagnostics(request):
    """Returns granular SAM 3 / SAM 2 readiness and checkpoint discovery status."""
    try:
        diag = check_sam2_diagnostics()
        return web.json_response({"success": True, **diag})
    except Exception as e:
        print(f"[SSG Mugshot Error] SAM diagnostics check failed: {e}")
        return web.json_response({"success": False, "error": "Failed to read SAM diagnostics."}, status=500)


@_mugshot_route("post", "/ssg/mugshot/auto_segment")
async def ssg_mugshot_auto_segment(request):
    try:
        data = await request.json()
        image_name = data.get("image", "")
        target_mode = data.get("target_mode", "Person / Subject")
        acknowledged_sam2 = data.get("acknowledged_sam2", False)

        # Multi-State Diagnostic Check for Garment Parsing
        is_garment_mode = target_mode in ("Upper Body (Tops)", "Lower Body (Bottoms)", "Full Outfit", "Face & Skin")
        sam_status = check_sam2_diagnostics()

        if is_garment_mode and not sam_status["is_ready"] and not acknowledged_sam2:
            return web.json_response({
                "success": False,
                "needs_engine_decision": True,
                "package_installed": sam_status["package_installed"],
                "weights_installed": sam_status["weights_installed"],
                "sam3_weights_installed": sam_status["sam3_weights_installed"],
                "sam3_checkpoint_path": sam_status["sam3_checkpoint_path"],
                "sam2_weights_installed": sam_status["sam2_weights_installed"],
                "sam2_checkpoint_path": sam_status["sam2_checkpoint_path"],
                "active_sam_version": sam_status["active_sam_version"],
                "message": "SAM 3 / SAM 2 is not fully ready (missing package or weights). Choose your engine."
            }, status=200)

        resolved_path, rejected = _resolve_jailed_image_path(image_name)
        if rejected:
            return web.json_response({"success": False, "error": "Image path is outside allowed ComfyUI directories."}, status=403)
        if not resolved_path:
            return web.json_response({"success": False, "error": "Image not found."}, status=404)

        pil_img = Image.open(resolved_path).convert("RGB")
        mask_tensor = run_zero_dep_segmentation(pil_img, target_mode)

        if mask_tensor is None:
            return web.json_response({"success": False, "error": "Segmentation returned no mask or model missing."}, status=200)

        mask_np = (mask_tensor.cpu().numpy() * 255.0).astype(np.uint8)
        mask_pil = Image.fromarray(mask_np, mode="L")
        
        buffered = io.BytesIO()
        mask_pil.save(buffered, format="PNG")
        b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode("utf-8")

        return web.json_response({
            "success": True,
            "mask_data": b64_str,
            "active_sam_version": _SAM2_PREDICTOR_CACHE.get("sam_version") or sam_status.get("active_sam_version"),
        })
    except Exception as e:
        print(f"[SSG Mugshot Error] Auto-segment failed: {e}")
        return web.json_response({"success": False, "error": "Auto-segmentation failed."}, status=500)

@_mugshot_route("post", "/ssg/mugshot/sam2_point")
async def ssg_mugshot_sam2_point(request):
    """
    Interactive Point-Snap Route: Given canvas (x, y) click points and labels,
    executes sub-millimeter object boundary snaps with SAM 3 (preferred) or SAM 2 (fallback).
    """
    try:
        data = await request.json()
        image_name = data.get("image", "")
        points = data.get("points", [])
        labels = data.get("labels", [])

        if not points or not labels:
            return web.json_response({"success": False, "error": "No coordinates provided."}, status=400)

        sam_status = check_sam2_diagnostics()
        if not sam_status["is_ready"]:
            return web.json_response({
                "success": False,
                "needs_engine_decision": True,
                "package_installed": sam_status["package_installed"],
                "weights_installed": sam_status["weights_installed"],
                "sam3_weights_installed": sam_status["sam3_weights_installed"],
                "sam3_checkpoint_path": sam_status["sam3_checkpoint_path"],
                "sam2_weights_installed": sam_status["sam2_weights_installed"],
                "sam2_checkpoint_path": sam_status["sam2_checkpoint_path"],
                "active_sam_version": sam_status["active_sam_version"],
                "message": "SAM 3 / SAM 2 is not fully ready (missing package or weights)."
            }, status=200)

        predictor = get_sam2_predictor()
        if predictor is None:
            return web.json_response({"success": False, "error": "SAM 3 / SAM 2 engine failed to initialize."}, status=503)

        resolved_path, rejected = _resolve_jailed_image_path(image_name)
        if rejected:
            return web.json_response({"success": False, "error": "Image path is outside allowed ComfyUI directories."}, status=403)
        if not resolved_path:
            return web.json_response({"success": False, "error": "Image not found."}, status=404)

        pil_img = Image.open(resolved_path).convert("RGB")
        img_np = np.array(pil_img)

        # Cache image embeddings across consecutive clicks on the same image
        if _SAM2_PREDICTOR_CACHE.get("current_image_key") != image_name:
            predictor.set_image(img_np)
            _SAM2_PREDICTOR_CACHE["current_image_key"] = image_name

        pts_array = np.array(points, dtype=np.float32)
        lbl_array = np.array(labels, dtype=np.int32)

        with torch.inference_mode():
            masks, scores, _ = predictor.predict(
                point_coords=pts_array,
                point_labels=lbl_array,
                multimask_output=True
            )

        best_idx = int(np.argmax(scores))
        mask_np = (masks[best_idx] * 255.0).astype(np.uint8)
        mask_pil = Image.fromarray(mask_np, mode="L")

        buffered = io.BytesIO()
        mask_pil.save(buffered, format="PNG")
        b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode("utf-8")

        return web.json_response({
            "success": True,
            "mask_data": b64_str,
            "active_sam_version": _SAM2_PREDICTOR_CACHE.get("sam_version") or sam_status.get("active_sam_version"),
        })
    except Exception as e:
        print(f"[SSG Mugshot Error] Point-Snap failure: {e}")
        return web.json_response({"success": False, "error": "Point-Snap segmentation failed."}, status=500)

@_mugshot_route("post", "/ssg/mugshot/download_sam2_weights")
async def ssg_mugshot_download_sam2_weights(request):
    """
    Direct streaming downloader for SAM 2.1 Hiera Base Plus weights into models/sam2/.
    """
    try:
        target = MODEL_ENDPOINTS.get("sam2_weights")
        if not target:
            return web.json_response({"success": False, "error": "Target endpoint missing."}, status=500)

        base_models = folder_paths.models_dir
        sam2_dir = os.path.join(base_models, "sam2")
        os.makedirs(sam2_dir, exist_ok=True)

        dest_path = os.path.join(sam2_dir, target["filename"])
        print(f"[SSG Mugshot] Downloading SAM 2 weights '{target['filename']}' from {target['url']}...")

        if _stream_download_file(target["url"], dest_path, chunk_size=2 * 1024 * 1024):
            print(f"[SSG Mugshot] Successfully downloaded SAM 2 weights to {dest_path}.")
            return web.json_response({"success": True, "path": dest_path})
        return web.json_response({"success": False, "error": "Streaming download failed."}, status=500)
    except Exception as e:
        print(f"[SSG Mugshot Error] Auto-download failed for SAM 2 weights: {e}")
        return web.json_response({"success": False, "error": "Failed to download SAM 2 weights."}, status=500)

NODE_CLASS_MAPPINGS = {
    "SSGMugshot": SSGMugshot
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGMugshot": "SSG Mugshot"
}
