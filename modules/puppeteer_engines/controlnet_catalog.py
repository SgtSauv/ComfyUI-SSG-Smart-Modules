# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/puppeteer_engines/controlnet_catalog.py
# Status: Standalone Model Architecture Detection, Resolution Bucket Selection, ControlNet Catalog Scanning & Safe Atomic Downloads for SSG Puppeteer.
# ==========================================================================

import os
import math
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple

from .library import (
    ControlNetSpec,
    ModelFamilySpec,
    SSG_MODEL_MATRIX,
    _suite_root,
    folder_paths,
    get_controlnet_spec,
    get_model_family_spec,
    is_controlnet_compatible_with_family,
    match_union_controlnets_for_family,
    resolve_puppeteer_controlnet,
)

# ==============================================================================
# 1. ARCHITECTURE DETECTION & NATIVE RESOLUTION BUCKETING
# ==============================================================================

def _detect_family_from_model_object(model) -> str:
    """
    Inspects a live ComfyUI MODEL patcher in standalone graphs (when no SSG Bus
    lane is active) to infer the architecture family key (matching copycat.py).
    """
    if model is None:
        return ""
    try:
        diff_model = model.get_model_object("diffusion_model")
        cls_name = type(diff_model).__name__.lower()
        mod_path = str(getattr(type(diff_model), "__module__", "") or "").lower()
        mod_names = " ".join(n for n, _ in list(diff_model.named_modules())[:250]).lower()
        model_cfg_name = ""
        try:
            m_inner = getattr(model, "model", None)
            m_cfg = getattr(m_inner, "model_config", None) if m_inner is not None else None
            if m_cfg is not None:
                model_cfg_name = type(m_cfg).__name__.lower()
        except Exception:
            model_cfg_name = ""

        if "distilled_guidance_layer" in mod_names or "chroma" in cls_name:
            return "chroma"
        if "flux3" in cls_name or "flux3" in mod_path or "flux3" in model_cfg_name:
            return "flux3_klein"
        if "double_stream_modulation_img" in mod_names or "flux2" in cls_name or "flux2" in model_cfg_name:
            return "flux2_klein_9b"
        if "double_blocks.0" in mod_names and "guidance_in" in mod_names:
            return "flux_dev"
        if "ernie" in cls_name or "ernie" in mod_path or "ernie" in model_cfg_name:
            return "ernie_image"
        if "anima" in cls_name or "anima" in mod_path or "anima" in model_cfg_name:
            return "anima"
        if "ideogram" in cls_name or "ideogram" in mod_path or "ideogram" in model_cfg_name:
            if (
                "ref_latent_proj" in mod_names
                or "46" in cls_name
                or "46" in model_cfg_name
                or "4.6" in mod_path
                or "4_6" in mod_path
                or "46" in mod_path
            ):
                return "ideogram46"
            return "ideogram4"
        if (
            "newbie" in cls_name
            or "newbie" in mod_path
            or "newbie" in model_cfg_name
            or "clip_text_pooled_proj" in mod_names
        ):
            return "newbie_image"
        if (
            "z_image" in cls_name
            or "zimage" in cls_name
            or "z_image" in mod_path
            or "zimage" in mod_path
            or "z_image" in model_cfg_name
            or "zimage" in model_cfg_name
            or ("nextdit" in cls_name and getattr(diff_model, "dim", None) == 3840)
        ):
            return "z_image_base"
        if "joint_blocks.0.context_block" in mod_names or "sd3" in cls_name:
            return "sd35_large"
        if "krea" in cls_name or "krea" in mod_path or "krea" in model_cfg_name:
            return "krea2_turbo"
        if "qwen" in cls_name or "qwen" in mod_path or "qwen" in model_cfg_name:
            return "qwen_image_21"
        if "moss" in cls_name or "moss" in mod_path or "moss" in model_cfg_name:
            return "moss_image_base"
        if "sana" in cls_name:
            return "sana"
        if "lumina" in cls_name or "nextdit" in cls_name:
            return "lumina2"
        if "hunyuan" in cls_name:
            return "hunyuan_dit"
        if "input_blocks." in mod_names:
            return "sdxl_base" if "label_emb." in mod_names else "sd15"
    except Exception:
        pass
    return ""


def _select_closest_native_bucket(spec: Optional[ModelFamilySpec], ref_w: int, ref_h: int) -> Tuple[int, int]:
    """
    Selects the closest native Model Matrix resolution bucket matching (ref_w, ref_h).
    """
    rw = max(1, int(ref_w))
    rh = max(1, int(ref_h))
    ref_ar = rw / float(rh)
    buckets = list(getattr(spec, "native_resolutions", ()) or ()) if spec is not None else []
    best_pair: Optional[Tuple[int, int]] = None
    best_dist = float("inf")
    for b_str in buckets:
        try:
            parts = str(b_str).strip().lower().split("x")
            if len(parts) != 2:
                continue
            bw, bh = int(parts[0]), int(parts[1])
            if bw <= 0 or bh <= 0:
                continue
            dist = abs(math.log((bw / float(bh)) / ref_ar))
            if dist < best_dist:
                best_dist = dist
                best_pair = (bw, bh)
        except Exception:
            continue
    if best_pair is not None:
        return best_pair
    pixel_budget = 1048576
    fw = max(64, int(round(math.sqrt(pixel_budget * ref_ar) / 64.0)) * 64)
    fh = max(64, int(round(math.sqrt(pixel_budget / ref_ar) / 64.0)) * 64)
    return (fw, fh)


# ==============================================================================
# 2. CONTROLNET DISCOVERY, COMPATIBILITY SCANNING & SAFE DOWNLOADS
# ==============================================================================

def _list_installed_controlnets() -> List[str]:
    if folder_paths is not None and "controlnet" in getattr(folder_paths, "folder_names_and_paths", {}):
        try:
            return sorted(folder_paths.get_filename_list("controlnet"))
        except Exception:
            pass
    # Standalone fallback (e.g. CLI self-tests outside ComfyUI runtime)
    fallback_dir = os.path.join(os.path.dirname(os.path.dirname(_suite_root)), "models", "controlnet")
    if os.path.isdir(fallback_dir):
        exts = (".safetensors", ".ckpt", ".pt", ".pth", ".bin")
        found = []
        for dirpath, _, filenames in os.walk(fallback_dir):
            for fn in filenames:
                if fn.lower().endswith(exts):
                    rel = os.path.relpath(os.path.join(dirpath, fn), fallback_dir).replace("\\", "/")
                    found.append(rel)
        return sorted(found)
    return []


def _get_controlnet_download_dir(create: bool = True) -> str:
    target_dir = ""
    if folder_paths is not None:
        try:
            paths = folder_paths.get_folder_paths("controlnet")
            if paths:
                target_dir = str(paths[0])
        except Exception:
            target_dir = ""
        if not target_dir:
            models_dir = getattr(folder_paths, "models_dir", "")
            if models_dir:
                target_dir = os.path.join(str(models_dir), "controlnet")
    if not target_dir:
        target_dir = os.path.join(os.path.dirname(os.path.dirname(_suite_root)), "models", "controlnet")
    if create:
        os.makedirs(target_dir, exist_ok=True)
    return target_dir


def _is_safe_controlnet_filename(filename: str) -> bool:
    name = str(filename or "")
    if not name or name != name.strip() or "\x00" in name:
        return False
    if "/" in name or "\\" in name or ":" in name or ".." in name or name.startswith("."):
        return False
    if os.path.basename(name) != name:
        return False
    return name.lower().endswith(".safetensors")


def _lookup_recommended_controlnet_download(
    download_id: str,
    family_key: str = "",
) -> Optional[Tuple[str, Dict[str, Any]]]:
    dl_id = str(download_id or "").strip()
    if not dl_id:
        return None
    fam = str(family_key or "").strip().lower()
    if fam and fam not in ("unfiltered", "all", "auto", "none"):
        if fam not in SSG_MODEL_MATRIX:
            return None
        candidates = [(fam, SSG_MODEL_MATRIX[fam].controlnet_spec)]
    else:
        candidates = [(k, spec.controlnet_spec) for k, spec in SSG_MODEL_MATRIX.items()]
    for fk, cn_spec in candidates:
        for entry in getattr(cn_spec, "recommended_downloads", ()) or ():
            if not isinstance(entry, dict):
                continue
            if str(entry.get("id") or "").strip() != dl_id:
                continue
            fn = str(entry.get("filename") or "").strip()
            url = str(entry.get("url") or "").strip()
            if not _is_safe_controlnet_filename(fn) or not url.startswith("https://huggingface.co/"):
                return None
            return (fk, dict(entry))
    return None


def _download_file_atomic(url: str, dest_path: str, chunk_size: int = 4 * 1024 * 1024) -> int:
    clean_url = str(url or "").strip()
    if not clean_url.startswith("https://huggingface.co/"):
        raise ValueError("Download URL must start with https://huggingface.co/.")
    part_path = f"{dest_path}.part"
    req = urllib.request.Request(clean_url, headers={"User-Agent": "SSG-Puppeteer/4.0"})
    total = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            if status != 200:
                raise RuntimeError(f"Unexpected HTTP status {status}")
            cl_hdr = resp.headers.get("Content-Length")
            expected = int(cl_hdr) if (cl_hdr and str(cl_hdr).isdigit()) else None
            with open(part_path, "wb") as out_f:
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    total += len(chunk)
            if total <= 0:
                raise RuntimeError("Downloaded file was empty")
            if expected is not None and total != expected:
                raise RuntimeError(f"Incomplete download: received {total} of {expected} bytes")
        os.replace(part_path, dest_path)
        return total
    except Exception:
        if os.path.exists(part_path):
            try:
                os.remove(part_path)
            except OSError:
                pass
        raise


def scan_controlnets_for_family(raw_family: str = "sdxl_base", model_name: str = "") -> Dict[str, Any]:
    fam = str(raw_family or "sdxl_base").strip().lower()
    installed_cn = _list_installed_controlnets()
    if fam in ("unfiltered", "all", ""):
        return {
            "status": "success",
            "family_key": "unfiltered",
            "display_name": "Unfiltered (All ControlNets)",
            "supported": True,
            "union_compatible": False,
            "recommended_mode": "discrete",
            "union_repo_url": None,
            "union_filenames": [],
            "matched_union_controlnets": [],
            "compatible_controlnets": list(installed_cn),
            "recommended_controlnet": "",
            "recommended_source": "none",
            "model_pairing": "",
            "family_default": "",
            "union_auto": "",
            "discrete_repos": {},
            "discrete_filenames": {},
            "guidance_hint": "Showing all installed ControlNet checkpoints without architecture filtering.",
            "recommended_downloads": [],
            "installed_controlnets": installed_cn,
        }
    spec: ModelFamilySpec = get_model_family_spec(fam)
    cn_spec: ControlNetSpec = get_controlnet_spec(fam)
    matched_union = match_union_controlnets_for_family(fam, cn_spec, installed_cn)
    compatible_cn = [
        fn for fn in installed_cn
        if is_controlnet_compatible_with_family(fam, cn_spec, fn, matched_union)
    ]
    resolved = resolve_puppeteer_controlnet(fam, model_name, cn_spec, installed_cn, matched_union=matched_union)
    return {
        "status": "success",
        "family_key": fam,
        "display_name": spec.display_name,
        "supported": bool(getattr(cn_spec, "supported", True)),
        "union_compatible": bool(cn_spec.union_compatible),
        "recommended_mode": str(getattr(cn_spec, "recommended_mode", "union" if cn_spec.union_compatible else "discrete")),
        "union_repo_url": cn_spec.union_repo_url,
        "union_filenames": list(getattr(cn_spec, "union_filenames", ())),
        "matched_union_controlnets": matched_union,
        "compatible_controlnets": compatible_cn,
        "recommended_controlnet": resolved["controlnet_name"],
        "recommended_source": resolved["source"],
        "model_pairing": resolved["model_pairing"],
        "family_default": resolved["family_default"],
        "union_auto": resolved["union_auto"],
        "discrete_repos": dict(cn_spec.discrete_repos or {}),
        "discrete_filenames": {k: list(v) for k, v in (getattr(cn_spec, "discrete_filenames", {}) or {}).items()},
        "guidance_hint": str(getattr(cn_spec, "guidance_hint", "")),
        "recommended_downloads": [dict(d) for d in (getattr(cn_spec, "recommended_downloads", ()) or ())],
        "installed_controlnets": installed_cn,
    }
