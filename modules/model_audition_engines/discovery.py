# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/discovery.py
# Status: Checkpoint Root Resolution, Sidecar Settings Extractor, Family Detection & Catalog Discovery.
# ==========================================================================

from __future__ import annotations

import json
import os
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

from .constants import (
    AUDITION_MEDIA,
    CURATED_SEED_BANK,
    DEFAULT_MEDIA_KEYS,
    DEFAULT_NEGATIVE_PROMPT,
    DEFAULT_NSFW_PRESET_ID,
    DEFAULT_POSITIVE_PROMPT,
    DEFAULT_SFW_PRESET_ID,
    PREVIEW_IMAGE_SUFFIXES,
    SSG_MODEL_MATRIX,
    _is_quarantined_rel_path,
    _normalize_rel_path,
    find_local_metadata_sidecar,
    folder_paths,
    get_model_family_spec,
    get_sampling_defaults,
    get_target_lora_family,
)
from .presets_and_prompts import get_presets_for_mode, resolve_family_resolution


def _get_folder_roots(folder_type: str) -> List[str]:
    if folder_paths is None:
        return []
    try:
        roots = folder_paths.get_folder_paths(folder_type) or []
    except Exception:
        roots = []
    out: List[str] = []
    seen = set()
    for r in roots:
        if not r:
            continue
        norm = os.path.normpath(os.path.abspath(r))
        key = os.path.normcase(norm)
        if key not in seen and os.path.isdir(norm):
            seen.add(key)
            out.append(norm)
    return out


def _get_checkpoint_roots() -> List[str]:
    roots = _get_folder_roots("checkpoints")
    for extra in ("diffusion_models", "unet"):
        for r in _get_folder_roots(extra):
            if os.path.normcase(r) not in {os.path.normcase(x) for x in roots}:
                roots.append(r)
    return roots


def _resolve_checkpoint_root_and_path(rel_path: str) -> Tuple[Optional[str], Optional[str]]:
    norm_rel = _normalize_rel_path(rel_path)
    if not norm_rel or norm_rel == "None" or ".." in norm_rel.split("/"):
        return (None, None)

    folder_order = ("checkpoints", "diffusion_models", "unet")
    lookup_rel = norm_rel
    if norm_rel.startswith("Diffusion_Models/"):
        lookup_rel = norm_rel[len("Diffusion_Models/"):]
        folder_order = ("diffusion_models", "unet", "checkpoints")
    elif norm_rel.startswith("Checkpoints/"):
        lookup_rel = norm_rel[len("Checkpoints/"):]
        folder_order = ("checkpoints", "diffusion_models", "unet")

    rel_os = lookup_rel.replace("/", os.sep)

    for ftype in folder_order:
        roots = _get_folder_roots(ftype)
        for root in roots:
            cand = os.path.realpath(os.path.join(root, rel_os))
            real_root = os.path.realpath(root)
            try:
                if os.path.commonpath([os.path.normcase(real_root), os.path.normcase(cand)]) != os.path.normcase(real_root):
                    continue
            except ValueError:
                continue
            if os.path.isfile(cand):
                return (real_root, cand)

        if folder_paths is not None:
            for query in (lookup_rel, rel_os):
                try:
                    p = folder_paths.get_full_path(ftype, query)
                except Exception:
                    p = None
                if p and os.path.isfile(p):
                    real_p = os.path.realpath(p)
                    for root in roots:
                        real_root = os.path.realpath(root)
                        try:
                            if os.path.commonpath([os.path.normcase(real_root), os.path.normcase(real_p)]) == os.path.normcase(real_root):
                                return (real_root, real_p)
                        except ValueError:
                            continue
                    return (None, None)

    return (None, None)


def _find_local_preview_path(ckpt_abs_path: str) -> Optional[str]:
    if not ckpt_abs_path or not os.path.isfile(ckpt_abs_path):
        return None
    stem = os.path.splitext(ckpt_abs_path)[0]
    for suf in PREVIEW_IMAGE_SUFFIXES:
        cand = f"{stem}{suf}"
        if os.path.isfile(cand):
            return cand
    return None


def _read_json_file_safe(path: str) -> Dict[str, Any]:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _load_sidecar_dict_for_asset(abs_path: str) -> Tuple[Dict[str, Any], Optional[str]]:
    """Reads highest-priority sibling sidecar (.metadata.json, .civitai.info, .info, .json)."""
    if not abs_path:
        return ({}, None)
    if callable(find_local_metadata_sidecar):
        try:
            found = find_local_metadata_sidecar(abs_path)
            if found and os.path.isfile(found):
                data = _read_json_file_safe(found)
                if data:
                    return (data, found)
        except Exception:
            pass
    stem = os.path.splitext(abs_path)[0]
    for cand in (
        f"{stem}.metadata.json",
        f"{abs_path}.metadata.json",
        f"{stem}.civitai.info",
        f"{stem}.info",
        f"{stem}.json",
    ):
        if os.path.isfile(cand):
            data = _read_json_file_safe(cand)
            if data:
                return (data, cand)
    return ({}, None)


def _extract_sidecar_creator_settings(sidecar_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extracts published creator steps/cfg/sampler/scheduler/resolution from sidecar dict."""
    if not isinstance(sidecar_data, dict) or not sidecar_data:
        return {}
    extracted: Dict[str, Any] = {}
    try:
        from .. import model_omnibus as _mo
        rec = _mo._extract_creator_sampler_recommendations(sidecar_data)
        if isinstance(rec, dict):
            extracted.update(rec)
    except Exception:
        pass

    civitai = sidecar_data.get("civitai") if isinstance(sidecar_data.get("civitai"), dict) else {}
    blocks = [sidecar_data, civitai]
    for key in ("usage_tips", "recommended_settings", "generation_settings", "defaults"):
        for src in (sidecar_data, civitai):
            blk = src.get(key)
            if isinstance(blk, dict):
                blocks.append(blk)
            elif isinstance(blk, str) and blk.strip().startswith("{"):
                try:
                    parsed = json.loads(blk)
                    if isinstance(parsed, dict):
                        blocks.append(parsed)
                except Exception:
                    pass

    for blk in blocks:
        if "steps" not in extracted:
            raw_steps = blk.get("steps") if blk.get("steps") is not None else blk.get("sampling_steps")
            if isinstance(raw_steps, (int, float)) and raw_steps > 0:
                extracted["steps"] = max(1, min(80, int(round(float(raw_steps)))))
        if "cfg" not in extracted:
            raw_cfg = blk.get("cfg")
            if raw_cfg is None:
                raw_cfg = blk.get("cfgScale") if blk.get("cfgScale") is not None else blk.get("cfg_scale")
            if isinstance(raw_cfg, (int, float)) and raw_cfg > 0:
                extracted["cfg"] = round(max(1.0, min(15.0, float(raw_cfg))), 2)
        if "sampler" not in extracted:
            raw_samp = blk.get("sampler") or blk.get("sampler_name") or blk.get("sampling_method")
            if isinstance(raw_samp, str) and raw_samp.strip():
                try:
                    from .. import model_omnibus as _mo
                    csamp, csched = _mo._normalize_creator_sampler_and_scheduler(raw_samp)
                    if csamp:
                        extracted["sampler"] = csamp
                    if csched and "scheduler" not in extracted:
                        extracted["scheduler"] = csched
                except Exception:
                    extracted["sampler"] = raw_samp.strip().lower().replace(" ", "_")
        if "scheduler" not in extracted:
            raw_sched = blk.get("scheduler") or blk.get("schedule_type") or blk.get("schedule")
            if isinstance(raw_sched, str) and raw_sched.strip():
                try:
                    from .. import model_omnibus as _mo
                    csched = _mo._normalize_creator_scheduler(raw_sched)
                    if csched:
                        extracted["scheduler"] = csched
                except Exception:
                    extracted["scheduler"] = raw_sched.strip().lower().replace(" ", "_")
        if "width" not in extracted and "height" not in extracted:
            rw, rh = blk.get("width"), blk.get("height")
            if isinstance(rw, (int, float)) and isinstance(rh, (int, float)) and rw >= 256 and rh >= 256:
                extracted["width"] = int(rw)
                extracted["height"] = int(rh)
    return extracted


def _read_checkpoint_sidecar_summary(ckpt_abs_path: str) -> Dict[str, Any]:
    if not ckpt_abs_path:
        return {}
    data, found_path = _load_sidecar_dict_for_asset(ckpt_abs_path)
    if not data:
        return {}
    civitai = data.get("civitai") if isinstance(data.get("civitai"), dict) else {}
    model_blk = data.get("model") if isinstance(data.get("model"), dict) else (
        civitai.get("model") if isinstance(civitai.get("model"), dict) else {}
    )
    base_model = str(
        data.get("base_model") or data.get("baseModel")
        or civitai.get("baseModel") or model_blk.get("baseModel") or ""
    ).strip()
    title = str(data.get("model_name") or data.get("name") or model_blk.get("name") or "").strip()
    trained = data.get("trainedWords") or civitai.get("trainedWords") or []
    if isinstance(trained, str):
        trained = [t.strip() for t in trained.split(",") if t.strip()]
    elif not isinstance(trained, list):
        trained = []
    return {
        "sidecar_file": os.path.basename(found_path) if found_path else "",
        "base_model": base_model,
        "title": title,
        "trained_words": [str(t).strip() for t in trained if str(t).strip()][:8],
    }


def _detect_checkpoint_family(abs_path: str, rel_path: str) -> str:
    try:
        from .. import model_omnibus as _mo
        m_lbl = rel_path if rel_path.startswith(("Checkpoints/", "Diffusion_Models/", "GGUF/")) else f"Checkpoints/{rel_path}"
        return str(_mo._resolve_family_with_priority(abs_path or "", m_lbl) or "sdxl_base")
    except Exception:
        pass
    low = f"{rel_path} {abs_path}".lower().replace("\\", "/")
    if any(k in low for k in ("illustrious", "ilxl", "noob", "pie", "dessert", "wai", "hassaku", "rouwei", "janku")):
        return "illustrious"
    if "pony" in low or "pdxl" in low:
        return "pony_v6"
    if "flux3" in low or "flux.3" in low or "flux-3" in low:
        return "flux3_klein"
    if "flux2" in low or "flux.2" in low or "flux-2" in low:
        return "flux2_klein_4b" if "klein" in low else "flux2_dev"
    if "flux" in low:
        return "flux_schnell" if "schnell" in low else "flux_dev"
    if "krea" in low:
        return "krea2_turbo" if "turbo" in low else "krea2_raw"
    if "qwen" in low:
        return "qwen_image_21_turbo" if "turbo" in low else "qwen_image_21"
    if "z_image" in low or "z-image" in low or "zimage" in low:
        return "z_image_turbo" if "turbo" in low else "z_image_base"
    if "lumina" in low:
        return "lumina2"
    if "sd3" in low:
        return "sd35_large"
    if "sd15" in low or "v1-5" in low:
        return "sd15"
    return "sdxl_base"


def resolve_checkpoint_sampling_settings(
    model_rel_path: str,
    abs_path: str = "",
    family_key: str = "",
) -> Dict[str, Any]:
    """
    Published-settings-first resolver:
      1. model_pairings.json (`sampler_memory`)
      2. Sibling sidecar metadata (.metadata.json / .civitai.info / .json)
      3. ssg_model_matrix.py (`get_sampling_defaults` + `get_model_family_spec`)
    """
    norm_rel = _normalize_rel_path(model_rel_path)
    if not abs_path and norm_rel:
        _, abs_path = _resolve_checkpoint_root_and_path(norm_rel)
    if not family_key:
        family_key = _detect_checkpoint_family(abs_path or "", norm_rel)

    spec = get_model_family_spec(family_key)
    matrix_defaults = dict(get_sampling_defaults(family_key))
    nat_w, nat_h = resolve_family_resolution(family_key)

    resolved: Dict[str, Any] = {
        "family_key": family_key,
        "steps": int(matrix_defaults.get("steps", getattr(spec, "baseline_steps", 25))),
        "cfg": float(matrix_defaults.get("cfg", getattr(spec, "baseline_cfg", 6.5))),
        "sampler": str(matrix_defaults.get("sampler", getattr(spec, "baseline_sampler", "euler_ancestral"))),
        "scheduler": str(matrix_defaults.get("scheduler", getattr(spec, "baseline_scheduler", "karras"))),
        "width": nat_w,
        "height": nat_h,
        "source": "matrix",
        "published_fields": [],
    }

    sidecar_data, _ = _load_sidecar_dict_for_asset(abs_path or "")
    sidecar_rec = _extract_sidecar_creator_settings(sidecar_data)
    if sidecar_rec:
        for k in ("steps", "cfg", "sampler", "scheduler"):
            if k in sidecar_rec and sidecar_rec[k] not in (None, ""):
                resolved[k] = sidecar_rec[k]
                if k not in resolved["published_fields"]:
                    resolved["published_fields"].append(k)
        if "width" in sidecar_rec and "height" in sidecar_rec:
            resolved["width"], resolved["height"] = resolve_family_resolution(
                family_key, sidecar_rec["width"], sidecar_rec["height"]
            )
        if resolved["published_fields"]:
            resolved["source"] = "sidecar"

    pairings_mem: Dict[str, Any] = {}
    try:
        from .. import model_omnibus as _mo
        candidates = [norm_rel, f"Checkpoints/{norm_rel}", f"Diffusion_Models/{norm_rel}", os.path.basename(norm_rel)]
        for cand in candidates:
            mem = _mo.get_existing_sampler_memory(cand)
            if isinstance(mem, dict) and mem:
                pairings_mem = mem
                break
    except Exception:
        pairings_mem = {}

    if pairings_mem:
        applied = False
        if pairings_mem.get("steps") is not None:
            try:
                resolved["steps"] = max(1, min(80, int(round(float(pairings_mem["steps"])))))
                applied = True
            except Exception:
                pass
        if pairings_mem.get("cfg") is not None:
            try:
                resolved["cfg"] = round(max(1.0, min(15.0, float(pairings_mem["cfg"]))), 2)
                applied = True
            except Exception:
                pass
        p_samp = pairings_mem.get("sampler_name") or pairings_mem.get("sampler")
        if isinstance(p_samp, str) and p_samp.strip():
            resolved["sampler"] = p_samp.strip()
            applied = True
        p_sched = pairings_mem.get("scheduler")
        if isinstance(p_sched, str) and p_sched.strip():
            resolved["scheduler"] = p_sched.strip()
            applied = True
        if applied:
            resolved["source"] = "model_pairings"

    if family_key == "sdxl_lightning":
        if "sde" in str(resolved.get("sampler") or "").strip().lower():
            resolved["sampler"] = str(getattr(spec, "baseline_sampler", "euler"))
            resolved["scheduler"] = str(getattr(spec, "baseline_scheduler", "sgm_uniform"))
        if float(resolved.get("cfg", 1.0)) > 1.0:
            resolved["cfg"] = 1.0

    return resolved


def discover_checkpoints() -> Dict[str, Any]:
    """
    Enumerates all checkpoints via folder_paths.get_filename_list('checkpoints'),
    excluding anything already inside _Quarantine, and returns a grouped folder
    tree + flat list with family_key, size_bytes, and sidecar/preview metadata.
    """
    raw_list: List[str] = []
    if folder_paths is not None:
        try:
            raw_list.extend(list(folder_paths.get_filename_list("checkpoints") or []))
        except Exception:
            pass
        try:
            for item in (folder_paths.get_filename_list("diffusion_models") or []):
                rel_d = _normalize_rel_path(item)
                if rel_d and rel_d != "None":
                    raw_list.append(f"Diffusion_Models/{rel_d}")
        except Exception:
            pass

    models: List[Dict[str, Any]] = []
    folders_map: Dict[str, Dict[str, Any]] = {}
    families_map: Dict[str, Dict[str, Any]] = {}
    seen_rel = set()

    for raw_item in sorted(raw_list, key=lambda x: str(x).lower()):
        rel_path = _normalize_rel_path(raw_item)
        if not rel_path or rel_path == "None" or _is_quarantined_rel_path(rel_path):
            continue
        if rel_path.lower() in seen_rel:
            continue
        seen_rel.add(rel_path.lower())

        _root, abs_path = _resolve_checkpoint_root_and_path(rel_path)
        size_bytes = 0
        if abs_path and os.path.isfile(abs_path):
            try:
                size_bytes = int(os.path.getsize(abs_path))
            except OSError:
                size_bytes = 0

        folder = os.path.dirname(rel_path) or "(Root)"
        clean_name = os.path.splitext(os.path.basename(rel_path))[0]
        family_key = _detect_checkpoint_family(abs_path or "", rel_path)
        spec = get_model_family_spec(family_key)
        if spec is not None and bool(getattr(spec, "is_video", False)):
            continue
        family_display = getattr(spec, "display_name", family_key.upper()) if spec else family_key.upper()
        resolved_cfg = resolve_checkpoint_sampling_settings(rel_path, abs_path or "", family_key)
        def_w, def_h = int(resolved_cfg["width"]), int(resolved_cfg["height"])

        preview_abs = _find_local_preview_path(abs_path or "")
        preview_url = (
            f"/ssg/audition/preview?path={urllib.parse.quote(preview_abs)}"
            if preview_abs
            else None
        )
        sidecar = _read_checkpoint_sidecar_summary(abs_path or "")

        entry = {
            "rel_path": rel_path,
            "folder": folder,
            "clean_name": clean_name,
            "filename": os.path.basename(rel_path),
            "size_bytes": size_bytes,
            "size_gb": round(size_bytes / float(1024 ** 3), 2),
            "family_key": family_key,
            "family_display": family_display,
            "target_lora_key": get_target_lora_family(family_key),
            "prompt_dialect": str(getattr(spec, "prompt_dialect", "danbooru_tags") or "danbooru_tags"),
            "default_width": def_w,
            "default_height": def_h,
            "sampling_defaults": {
                "steps": int(resolved_cfg["steps"]),
                "cfg": float(resolved_cfg["cfg"]),
                "sampler": str(resolved_cfg["sampler"]),
                "scheduler": str(resolved_cfg["scheduler"]),
                "source": str(resolved_cfg["source"]),
            },
            "preview_url": preview_url,
            "sidecar": sidecar,
        }
        models.append(entry)

        f_node = folders_map.setdefault(
            folder,
            {"folder": folder, "count": 0, "total_bytes": 0, "total_gb": 0.0, "families": [], "models": []},
        )
        f_node["count"] += 1
        f_node["total_bytes"] += size_bytes
        if family_key not in f_node["families"]:
            f_node["families"].append(family_key)
        f_node["models"].append(entry)

        fam_node = families_map.setdefault(
            family_key,
            {
                "family_key": family_key,
                "display_name": family_display,
                "count": 0,
                "default_width": def_w,
                "default_height": def_h,
            },
        )
        fam_node["count"] += 1

    folders_list = []
    for fk in sorted(folders_map.keys(), key=lambda x: ("" if x == "(Root)" else x.lower())):
        item = folders_map[fk]
        item["total_gb"] = round(item["total_bytes"] / float(1024 ** 3), 2)
        folders_list.append(item)

    loras = ["None"]
    if folder_paths is not None:
        try:
            loras.extend(
                sorted(
                    _normalize_rel_path(x)
                    for x in (folder_paths.get_filename_list("loras") or [])
                    if x and not _is_quarantined_rel_path(x)
                )
            )
        except Exception:
            pass

    matrix_families = [
        {
            "family_key": fk,
            "display_name": spec.display_name,
            "target_lora_key": spec.target_lora_key,
            "prompt_dialect": spec.prompt_dialect,
            "conditioning_mode": spec.conditioning_mode,
            "native_resolution": f"{resolve_family_resolution(fk)[0]}x{resolve_family_resolution(fk)[1]}",
        }
        for fk, spec in SSG_MODEL_MATRIX.items()
        if not bool(getattr(spec, "is_video", False))
    ]

    return {
        "ok": True,
        "count": len(models),
        "models": models,
        "folders": folders_list,
        "families": sorted(families_map.values(), key=lambda x: (-x["count"], x["family_key"])),
        "matrix_families": matrix_families,
        "loras": loras,
        "defaults": {
            "positive_prompt": DEFAULT_POSITIVE_PROMPT,
            "negative_prompt": DEFAULT_NEGATIVE_PROMPT,
            "media": list(AUDITION_MEDIA),
            "default_media": list(DEFAULT_MEDIA_KEYS),
            "curated_seeds": list(CURATED_SEED_BANK),
            "presets": {
                "sfw": get_presets_for_mode(False),
                "nsfw": get_presets_for_mode(True),
            },
            "default_sfw_preset": DEFAULT_SFW_PRESET_ID,
            "default_nsfw_preset": DEFAULT_NSFW_PRESET_ID,
        },
    }
