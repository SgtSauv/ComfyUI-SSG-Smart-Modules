# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/hmb_engines/sampler_memory.py
# Status: Per-Model Learned Sampler Memory (model_pairings.json), Family/Spec Resolution, Native Hi-Res DiT Classifier, Area-Preserving Aspect Dimensions & Sampler Memory API Routes for Hold My Beer.
# ==========================================================================

import json
import os
import re

from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    ModelFamilySpec,
    get_sampling_defaults,
)
from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    parse_aspect_dimensions,
    get_user_ssg_dir,
)
from ssg_regional_engine import (
    classify_model_regional_bucket,
    is_unet_architecture as _is_unet_architecture,
)

HMB_MEMORY_DIR = os.path.join(get_user_ssg_dir(), "telemetry")
HMB_MEMORY_FILE = os.path.join(HMB_MEMORY_DIR, "model_pairings.json")

_SAMPLER_MEMORY_ROUTES_REGISTERED = False


def _load_all_pairings() -> dict:
    try:
        if os.path.isfile(HMB_MEMORY_FILE):
            with open(HMB_MEMORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Hold My Beer] Warning reading model_pairings.json: {e}")
    return {}


def _resolve_spec_for_sampler_memory(model_name: str, family_key: str = None):
    """Resolve the checkpoint's ModelFamilySpec from explicit family_key, active bus, or model filename."""
    if family_key:
        fk = str(family_key).strip().lower()
        if fk in SSG_MODEL_MATRIX:
            return SSG_MODEL_MATRIX[fk]

    clean_key = (model_name or "").replace("\\", "/").strip()
    base_name = os.path.basename(clean_key)

    # Check active backend bus lanes for a matching checkpoint name
    try:
        for lane_data in SSG_BACKEND_BUS.values():
            if not isinstance(lane_data, dict):
                continue
            model_info = lane_data.get("model")
            if not isinstance(model_info, dict):
                continue
            bus_model = str(model_info.get("model_name") or "").replace("\\", "/").strip()
            if bus_model and (bus_model == clean_key or os.path.basename(bus_model) == base_name):
                bus_fk = str(model_info.get("family_key") or "").strip().lower()
                if bus_fk in SSG_MODEL_MATRIX:
                    return SSG_MODEL_MATRIX[bus_fk]
    except Exception:
        pass

    # Infer native-schedule DiT / matrix family from checkpoint filename
    name_lower = clean_key.lower()
    inferred_key = None
    if "ideogram" in name_lower:
        inferred_key = "ideogram46" if re.search(r"ideogram[\s._-]*4[._-]?6(?:$|[^0-9])", name_lower) else "ideogram4"
    elif "ernie" in name_lower:
        inferred_key = "ernie_image_turbo" if ("turbo" in name_lower or "fast" in name_lower) else "ernie_image"
    elif "anima" in name_lower and "animatediff" not in name_lower and "animagine" not in name_lower:
        inferred_key = "anima_turbo" if ("turbo" in name_lower or "fast" in name_lower) else "anima"
    elif "flux.3" in name_lower or "flux3" in name_lower or "flux-3" in name_lower:
        inferred_key = "flux3_klein_distilled" if ("distill" in name_lower or "turbo" in name_lower) else "flux3_klein"
    elif "flux.2" in name_lower or "flux2" in name_lower or "klein" in name_lower:
        if "dev" in name_lower and "klein" not in name_lower:
            inferred_key = "flux2_dev"
        else:
            inferred_key = "flux2_klein_4b" if "4b" in name_lower else "flux2_klein_9b"
    elif "kontext" in name_lower:
        inferred_key = "flux_kontext"
    elif "krea" in name_lower:
        inferred_key = "krea2_turbo" if any(x in name_lower for x in ("turbo", "fast", "distill")) else "krea2_raw"
    elif "moss" in name_lower:
        inferred_key = "moss_image_turbo" if any(x in name_lower for x in ("turbo", "fast", "distill")) else "moss_image_base"
    elif any(x in name_lower for x in ("qwen_image_edit", "qwen-image-edit", "qwenimageedit", "2509", "2511")) or ("qwen" in name_lower and "edit" in name_lower):
        inferred_key = "qwen_image_edit"
    elif "noctq" in name_lower or ("qwen" in name_lower and any(x in name_lower for x in ("image", "2.1", "2_1", "dit", "vl"))):
        inferred_key = "qwen_image_21_turbo" if any(x in name_lower for x in ("turbo", "fast")) else "qwen_image_21"
    elif "ltx" in name_lower:
        if "2.5" in name_lower or "2_5" in name_lower:
            inferred_key = "ltx_video_25"
        elif "2.3" in name_lower or "2_3" in name_lower:
            inferred_key = "ltx_video_23"
        elif "2.0" in name_lower or "ltx-2" in name_lower or "ltx2" in name_lower:
            inferred_key = "ltx_video_2"
        else:
            inferred_key = "ltx_video_1"
    else:
        for f_key, f_spec in SSG_MODEL_MATRIX.items():
            if f_key == "sdxl_base" or not getattr(f_spec, "sniff_keywords", None):
                continue
            if any(kw in name_lower for kw in f_spec.sniff_keywords if kw):
                inferred_key = f_key
                break

    if inferred_key and inferred_key in SSG_MODEL_MATRIX:
        return SSG_MODEL_MATRIX[inferred_key]
    return None


def _is_native_hires_dit(family_key: str, spec=None) -> bool:
    """Returns True for native high-res Bucket 4 & Bucket 7 DiT families (incl. krea2_raw / krea2_turbo)."""
    fk = str(family_key or "").strip().lower()
    if fk.startswith("krea2"):
        return True
    resolved_spec = spec if spec is not None else (SSG_MODEL_MATRIX.get(fk) if fk else None)
    if resolved_spec is not None and bool(getattr(resolved_spec, "is_video", False)):
        return False
    if _is_unet_architecture(fk, resolved_spec):
        return False
    binfo = classify_model_regional_bucket(fk, resolved_spec)
    if int(binfo.get("bucket", 0)) in (4, 7):
        return True
    if resolved_spec is not None and int(getattr(resolved_spec, "latent_channels", 4) or 4) >= 16:
        return True
    return False


def _resolve_family_key_for_sampler_memory(model_name: str, family_key: str = None):
    if family_key:
        fk = str(family_key).strip().lower()
        if fk in SSG_MODEL_MATRIX:
            return fk
    spec = _resolve_spec_for_sampler_memory(model_name, family_key=family_key)
    if spec is not None:
        for fk, s in SSG_MODEL_MATRIX.items():
            if s is spec:
                return fk
    return str(family_key or "").strip().lower() or None


def _sampler_memory_slot_key(is_regional: bool = False) -> str:
    return "regional_sampler_memory" if bool(is_regional) else "sampler_memory"


def _parse_bool_flag(val, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("1", "true", "yes", "on", "regional"):
        return True
    if s in ("0", "false", "no", "off", "global"):
        return False
    return default


def load_sampler_memory(model_name: str, family_key: str = None, is_regional: bool = False) -> dict:
    if not model_name or model_name in ("None", ""):
        return {}
    data = _load_all_pairings()
    clean_key = model_name.replace("\\", "/").strip()
    base_key = os.path.basename(clean_key)
    matched_key = clean_key if isinstance(data.get(clean_key), dict) else (base_key if isinstance(data.get(base_key), dict) else None)
    rec = data.get(matched_key) if matched_key else None
    slot_key = _sampler_memory_slot_key(is_regional=is_regional)
    if isinstance(rec, dict) and isinstance(rec.get(slot_key), dict):
        sampler_mem = rec[slot_key]
        spec = _resolve_spec_for_sampler_memory(clean_key, family_key=family_key)
        resolved_fk = _resolve_family_key_for_sampler_memory(clean_key, family_key=family_key)
        scrubbed = False
        if spec is not None and getattr(spec, "sampling_patcher", None) is None:
            if sampler_mem.get("flowmatch_shift_enabled") is True:
                sampler_mem["flowmatch_shift_enabled"] = False
                scrubbed = True
        if _is_native_hires_dit(resolved_fk, spec):
            if str(sampler_mem.get("hires_scale", "OFF") or "OFF").strip().upper() != "OFF":
                sampler_mem["hires_scale"] = "OFF"
                scrubbed = True
        if scrubbed:
            try:
                os.makedirs(HMB_MEMORY_DIR, exist_ok=True)
                tmp_path = f"{HMB_MEMORY_FILE}.tmp"
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                os.replace(tmp_path, HMB_MEMORY_FILE)
            except Exception as e:
                print(f"[SSG Hold My Beer] Warning persisting scrubbed {slot_key}: {e}")
        return dict(sampler_mem)
    return {}


def resolve_effective_sampling_defaults(
    model_name: str,
    family_key: str = None,
    is_regional: bool = False,
) -> dict:
    """
    Resolve effective Hold My Beer sampling defaults for global vs. regional runs:
      1. Saved checkpoint override (`regional_sampler_memory` if is_regional else `sampler_memory`)
      2. Central Model Matrix fallback (`get_sampling_defaults(family_key, is_regional=is_regional)`)
    """
    resolved_fk = _resolve_family_key_for_sampler_memory(model_name, family_key=family_key) or "sdxl_base"
    base_defaults = dict(get_sampling_defaults(resolved_fk, is_regional=bool(is_regional)))
    saved_mem = load_sampler_memory(model_name, family_key=resolved_fk, is_regional=bool(is_regional))
    if saved_mem:
        if saved_mem.get("steps") is not None:
            base_defaults["steps"] = int(saved_mem["steps"])
        if saved_mem.get("cfg") is not None:
            base_defaults["cfg"] = float(saved_mem["cfg"])
        if saved_mem.get("sampler_name"):
            base_defaults["sampler"] = str(saved_mem["sampler_name"])
        elif saved_mem.get("sampler"):
            base_defaults["sampler"] = str(saved_mem["sampler"])
        if saved_mem.get("scheduler"):
            base_defaults["scheduler"] = str(saved_mem["scheduler"])
        if "flowmatch_shift" in saved_mem and saved_mem.get("flowmatch_shift") is not None:
            base_defaults["flowmatch_shift"] = float(saved_mem["flowmatch_shift"])
        if "embedded_guidance" in saved_mem and saved_mem.get("embedded_guidance") is not None:
            base_defaults["embedded_guidance"] = float(saved_mem["embedded_guidance"])
        if saved_mem.get("regional_denoise") is not None:
            base_defaults["regional_denoise"] = float(saved_mem["regional_denoise"])
        if saved_mem.get("denoise_masked") is not None:
            base_defaults["denoise_masked"] = float(saved_mem["denoise_masked"])
        if saved_mem.get("denoise_unmasked") is not None:
            base_defaults["denoise_unmasked"] = float(saved_mem["denoise_unmasked"])
        base_defaults["source"] = _sampler_memory_slot_key(is_regional=is_regional)
        base_defaults["saved_sampler_memory"] = saved_mem
    else:
        base_defaults["source"] = "model_matrix_regional" if is_regional else "model_matrix_global"
        base_defaults["saved_sampler_memory"] = {}
    return base_defaults

def save_sampler_memory(model_name: str, sampler_fields: dict, family_key: str = None, is_regional: bool = False):
    if not model_name or model_name in ("None", "") or not isinstance(sampler_fields, dict):
        return
    try:
        os.makedirs(HMB_MEMORY_DIR, exist_ok=True)
        clean_key = model_name.replace("\\", "/").strip()
        spec = _resolve_spec_for_sampler_memory(clean_key, family_key=family_key)
        resolved_fk = _resolve_family_key_for_sampler_memory(clean_key, family_key=family_key)
        sanitized_fields = dict(sampler_fields)
        if spec is not None and getattr(spec, "sampling_patcher", None) is None:
            sanitized_fields["flowmatch_shift_enabled"] = False
        if _is_native_hires_dit(resolved_fk, spec):
            sanitized_fields["hires_scale"] = "OFF"
        slot_key = _sampler_memory_slot_key(is_regional=is_regional)
        data = _load_all_pairings()
        existing = data.get(clean_key, {})
        if not isinstance(existing, dict):
            existing = {}
        existing_sampler = existing.get(slot_key, {})
        if not isinstance(existing_sampler, dict):
            existing_sampler = {}
        existing_sampler.update(sanitized_fields)
        existing[slot_key] = existing_sampler
        data[clean_key] = existing

        tmp_path = f"{HMB_MEMORY_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, HMB_MEMORY_FILE)
    except Exception as e:
        print(f"[SSG Hold My Beer] Warning saving sampler memory: {e}")


def reset_sampler_memory(model_name: str, is_regional=None) -> bool:
    if not model_name or model_name in ("None", ""):
        return False
    try:
        data = _load_all_pairings()
        clean_key = model_name.replace("\\", "/").strip()
        base_key = os.path.basename(clean_key)
        target_slots = (
            ("sampler_memory", "regional_sampler_memory")
            if is_regional is None
            else (_sampler_memory_slot_key(is_regional=bool(is_regional)),)
        )
        changed = False
        for k in (clean_key, base_key):
            if isinstance(data.get(k), dict):
                for slot_key in target_slots:
                    if slot_key in data[k]:
                        del data[k][slot_key]
                        changed = True
                if len(data[k]) == 0:
                    del data[k]
        if changed:
            os.makedirs(HMB_MEMORY_DIR, exist_ok=True)
            tmp_path = f"{HMB_MEMORY_FILE}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_path, HMB_MEMORY_FILE)
        return True
    except Exception as e:
        print(f"[SSG Hold My Beer] Warning resetting sampler memory: {e}")
        return False


def resolve_area_preserving_dimensions(spec: ModelFamilySpec, intent_tag: str) -> tuple[int, int]:
    raw_tag = str(intent_tag or "square").strip()
    clean_tag = raw_tag.split(" ")[0].strip()

    primary_bucket = spec.native_resolutions[0] if (spec and spec.native_resolutions) else "1024x1024"
    try:
        bw, bh = primary_bucket.split("x")
        pixel_budget = int(bw) * int(bh)
    except Exception:
        pixel_budget = 1048576 if getattr(spec, "latent_channels", 4) == 16 else 262144

    return parse_aspect_dimensions(clean_tag, base_pixel_budget=pixel_budget)


def register_sampler_memory_routes() -> bool:
    global _SAMPLER_MEMORY_ROUTES_REGISTERED
    if _SAMPLER_MEMORY_ROUTES_REGISTERED:
        return True
    try:
        import server
        from aiohttp import web
        _hmb_routes = server.PromptServer.instance.app.router

        async def _handle_hmb_sampler_load(request):
            model_name = request.query.get("model", "")
            family_key = request.query.get("family", "") or None
            is_reg = _parse_bool_flag(request.query.get("regional"), default=False)
            resolved_fk = _resolve_family_key_for_sampler_memory(model_name, family_key=family_key) or "sdxl_base"
            mem = load_sampler_memory(model_name, family_key=resolved_fk, is_regional=is_reg)
            matrix_defs = get_sampling_defaults(resolved_fk, is_regional=is_reg)
            return web.json_response({
                "success": bool(mem),
                "sampler_memory": mem,
                "is_regional": is_reg,
                "family_key": resolved_fk,
                "matrix_defaults": matrix_defs,
            })

        async def _handle_hmb_sampler_save(request):
            try:
                body = await request.json()
                model_name = body.get("model_name", "")
                fields = body.get("sampler_memory", {})
                family_key = body.get("family_key") or None
                is_reg = _parse_bool_flag(body.get("is_regional"), default=False)
                if not model_name or model_name in ("None", ""):
                    return web.json_response({"success": False, "error": "Invalid model_name"}, status=400)
                save_sampler_memory(model_name, fields, family_key=family_key, is_regional=is_reg)
                return web.json_response({"success": True, "is_regional": is_reg})
            except Exception as e:
                print(f"[SSG HMB Error] Failed saving sampler memory: {e}")
                return web.json_response({"success": False, "error": "Failed to save sampler memory."}, status=500)

        async def _handle_hmb_sampler_reset(request):
            try:
                body = await request.json()
                model_name = body.get("model_name", "")
                raw_is_reg = body.get("is_regional", None)
                is_reg = None if raw_is_reg is None else _parse_bool_flag(raw_is_reg, default=False)
                if not model_name or model_name in ("None", ""):
                    return web.json_response({"success": False, "error": "Invalid model_name"}, status=400)
                ok = reset_sampler_memory(model_name, is_regional=is_reg)
                return web.json_response({"success": ok, "is_regional": is_reg})
            except Exception as e:
                print(f"[SSG HMB Error] Failed resetting sampler memory: {e}")
                return web.json_response({"success": False, "error": "Failed to reset sampler memory."}, status=500)

        _hmb_routes.add_get("/ssg/hmb/sampler_memory/load", _handle_hmb_sampler_load)
        _hmb_routes.add_post("/ssg/hmb/sampler_memory/save", _handle_hmb_sampler_save)
        _hmb_routes.add_post("/ssg/hmb/sampler_memory/reset", _handle_hmb_sampler_reset)
        _SAMPLER_MEMORY_ROUTES_REGISTERED = True
        return True
    except Exception:
        return False

