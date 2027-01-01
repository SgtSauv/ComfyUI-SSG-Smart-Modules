# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/pipeline_steps.py
# Status: Cohesive 7-Stage Pipeline Step Runners & Output/Resolution Helpers for The Big Red Button.
# ==========================================================================

import json
import logging
import os
import random
import sys
import traceback
from datetime import datetime


def _get_brb_module():
    from .. import big_red_button as _brb
    return _brb


def _select_landscape_resolution_for_crowd(spec, bus_aspect: str = "", rng: random.Random = None) -> tuple[int, int, str]:
    """
    Selects a landscape/ultrawide (width > height) resolution bucket from the active
    model's native_resolutions (preferring 16:9, 21:9, or 3:2) for 3+ character casts.
    Falls back to the largest native square bucket if the family defines only square buckets.
    """
    native_list = list(getattr(spec, "native_resolutions", ()) or ()) if spec is not None else []
    landscape_buckets = []
    fallback_buckets = []
    for entry in native_list:
        raw = str(entry or "").strip().lower()
        if "x" not in raw:
            continue
        try:
            w_s, h_s = raw.split("x", 1)
            bw, bh = int(w_s.strip()), int(h_s.strip())
            if bw >= 256 and bh >= 256:
                fallback_buckets.append((bw, bh, bw / float(bh)))
                if bw > bh:
                    landscape_buckets.append((bw, bh, bw / float(bh)))
        except Exception:
            continue

    if not landscape_buckets:
        if fallback_buckets:
            best = max(fallback_buckets, key=lambda b: b[0] * b[1])
            return best[0], best[1], "1:1" if best[0] == best[1] else "16:9"
        return 1344, 768, "16:9"

    # Prefer 16:9 (~1.778), 21:9 (~2.333), or 3:2 (~1.500) buckets (ar >= 1.40)
    preferred_targets = (16.0 / 9.0, 21.0 / 9.0, 3.0 / 2.0)
    wide_buckets = [b for b in landscape_buckets if b[2] >= 1.40]
    pool = wide_buckets if wide_buckets else landscape_buckets

    # If Lip Service already rolled a valid landscape aspect ratio, snap to its closest wide bucket
    target_ar = None
    clean_aspect = str(bus_aspect or "").strip().lower()
    if ":" in clean_aspect:
        try:
            a_w, a_h = clean_aspect.split(":", 1)
            rw, rh = float(a_w.strip()), float(a_h.strip())
            if rw > rh > 0:
                target_ar = rw / rh
        except Exception:
            target_ar = None
    elif "x" in clean_aspect:
        try:
            a_w, a_h = clean_aspect.split("x", 1)
            rw, rh = float(a_w.strip()), float(a_h.strip())
            if rw > rh > 0:
                target_ar = rw / rh
        except Exception:
            target_ar = None

    if target_ar is not None and target_ar >= 1.40:
        chosen = min(pool, key=lambda b: abs(b[2] - target_ar))
    else:
        # Rank candidates by proximity to 16:9, 21:9, or 3:2
        scored = sorted(
            pool,
            key=lambda b: min(abs(b[2] - t) for t in preferred_targets)
        )
        top_n = scored[:min(3, len(scored))]
        chosen = rng.choice(top_n) if rng is not None else top_n[0]

    bw, bh, ar = chosen
    if ar >= 2.1:
        ratio_label = "21:9"
    elif ar >= 1.65:
        ratio_label = "16:9"
    elif ar >= 1.40:
        ratio_label = "3:2"
    else:
        ratio_label = f"{bw}:{bh}"
    return bw, bh, ratio_label


def _resolve_brb_base_medium(brb_mod, base_medium: str = "") -> str:
    clean = str(base_medium or "").strip()
    if clean and clean.lower() not in ("none", "auto"):
        return clean
    try:
        prompting_bus = brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}).get("prompting", {})
        if isinstance(prompting_bus, dict):
            for key in ("rolled_medium", "base_medium", "medium"):
                val = str(prompting_bus.get(key) or "").strip()
                if val and val.lower() not in ("none", "auto"):
                    return val
    except Exception:
        pass
    return ""


def _pick_best_upscaler(medium: str = "") -> str:
    brb_mod = _get_brb_module()
    try:
        upscalers = list(brb_mod.folder_paths.get_filename_list("upscale_models") or [])
    except Exception:
        upscalers = []
    try:
        from ..spit_shine import resolve_best_upscaler
    except ImportError:
        from spit_shine import resolve_best_upscaler
    return resolve_best_upscaler(medium=medium, available_upscalers=upscalers)


def _pick_catfish_detectors(catfish_inst, telemetry_path=None):
    try:
        from ssg_weight_resolver import resolve_best_yolo
    except ImportError:
        from ...data.core.ssg_weight_resolver import resolve_best_yolo

    search_dirs = None
    try:
        if catfish_inst is not None and hasattr(catfish_inst, "_get_yolo_search_dirs"):
            search_dirs = catfish_inst._get_yolo_search_dirs()
    except Exception:
        search_dirs = None

    face_path = resolve_best_yolo(
        search_dirs=search_dirs,
        slot="face",
        module_key="catfishin",
        slot_key="face",
        telemetry_path=telemetry_path,
    )
    eye_path = resolve_best_yolo(
        search_dirs=search_dirs,
        slot="eyes",
        task="seg",
        module_key="catfishin",
        slot_key="eyes",
        telemetry_path=telemetry_path,
    )
    face_model = os.path.basename(face_path) if face_path else ""
    eye_model = os.path.basename(eye_path) if eye_path else ""
    return face_model, eye_model


def _pick_hand_detector(catfish_inst, telemetry_path=None):
    try:
        from ssg_weight_resolver import resolve_best_yolo
    except ImportError:
        from ...data.core.ssg_weight_resolver import resolve_best_yolo

    search_dirs = None
    try:
        if catfish_inst is not None and hasattr(catfish_inst, "_get_yolo_search_dirs"):
            search_dirs = catfish_inst._get_yolo_search_dirs()
    except Exception:
        search_dirs = None

    hand_path = resolve_best_yolo(
        search_dirs=search_dirs,
        slot="hand",
        module_key="catfishin",
        slot_key="hands",
        telemetry_path=telemetry_path,
    )
    return os.path.basename(hand_path) if hand_path else ""


def _next_brb_filename(output_dir: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    counter = 1
    while True:
        name = f"BRB_{stamp}_{counter:04d}.png"
        if not os.path.exists(os.path.join(output_dir, name)):
            return name
        counter += 1


def _log_and_format_brb_exception(stage: str, exc: BaseException) -> str:
    """Record full traceback to sys.stderr/ComfyUI log and return a stage-tagged error string."""
    tb_text = traceback.format_exc()
    frames = traceback.extract_tb(exc.__traceback__) if exc.__traceback__ is not None else []
    if frames:
        last = frames[-1]
        src_file = os.path.basename(last.filename) if last.filename else "unknown"
        loc = f"{src_file}:{last.lineno} in {last.name}"
    else:
        loc = "unknown"

    err_type = type(exc).__name__
    prefixed = f"[The Big Red Button] Failed during {stage} ({loc}) — {err_type}: {exc}"
    banner = f"{prefixed}\n{tb_text}"
    try:
        if sys.stderr is not None:
            sys.stderr.write(banner if banner.endswith("\n") else banner + "\n")
            sys.stderr.flush()
    except OSError:
        pass
    try:
        logging.getLogger(__name__).error("%s", banner.rstrip())
    except Exception:
        pass
    return prefixed


def _order_candidates_family_first(candidates: list, rng: random.Random) -> list:
    """
    Group compatible installed image models by family_key, roll the model family
    uniformly first, pick a random model within that chosen family, and preserve
    fallback iteration across remaining models in that family and remaining families.
    """
    if not candidates:
        return []
    grouped_by_family = {}
    for cand in candidates:
        fk = str(cand.get("family_key") or "").strip().lower()
        if not fk:
            continue
        grouped_by_family.setdefault(fk, []).append(cand)
    if not grouped_by_family:
        return []

    family_keys = sorted(grouped_by_family.keys())
    chosen_family = rng.choice(family_keys)
    chosen_pool = list(grouped_by_family[chosen_family])
    primary_cand = rng.choice(chosen_pool)

    ordered = [primary_cand]
    remaining_in_chosen = [c for c in chosen_pool if c is not primary_cand]
    rng.shuffle(remaining_in_chosen)
    ordered.extend(remaining_in_chosen)

    remaining_families = [fk for fk in family_keys if fk != chosen_family]
    rng.shuffle(remaining_families)
    for fk in remaining_families:
        fam_pool = list(grouped_by_family[fk])
        rng.shuffle(fam_pool)
        ordered.extend(fam_pool)
    return ordered


def run_step1_load_model(
    rng: random.Random,
    cast_count: int = 1,
    model_name_override: str = None,
    allowed_families=None,
    model_filters=None,
    preferred_lora_families=None,
    first_init_safe: bool = False,
):
    brb_mod = _get_brb_module()
    effective_cast_count = int(cast_count or 1)
    if first_init_safe:
        effective_cast_count = min(2, max(1, effective_cast_count))
    clean_override = str(model_name_override or "").replace("\\", "/").strip()
    if clean_override and clean_override != "None":
        compat_info = brb_mod._inspect_candidate_compatibility(clean_override)
        if compat_info.get("compatible") is False:
            badge = str(compat_info.get("badge") or "INCOMPATIBLE").strip()
            reason = str(compat_info.get("reason") or "Flagged incompatible by SSG Model Omnibus.").strip()
            raise RuntimeError(
                f"[The Big Red Button] Aborting direct model override '{clean_override}': [{badge}] {reason}"
            )
        all_compatible = brb_mod._collect_compatible_image_models(cast_count=1, allowed_families=None)
        matched = [c for c in all_compatible if c.get("model_name") == clean_override]
        if not matched:
            raise RuntimeError(
                f"[The Big Red Button] Direct model override '{clean_override}' is unavailable or missing required CLIP/VAE files."
            )
        candidates = matched
    else:
        candidates = brb_mod._collect_compatible_image_models(
            cast_count=effective_cast_count,
            allowed_families=allowed_families,
        )
        if model_filters:
            candidates = [c for c in candidates if brb_mod._match_path_or_folder_filters(c.get("model_name"), model_filters)]
        if not candidates and effective_cast_count >= 3:
            # Before downgrading cast count, verify whether any non-distilled models exist
            # in the eligible pool (preserving valid 3+ cast runs whenever possible).
            all_allowed_cands = brb_mod._collect_compatible_image_models(
                cast_count=1,
                allowed_families=allowed_families,
            )
            if model_filters:
                all_allowed_cands = [
                    c for c in all_allowed_cands
                    if brb_mod._match_path_or_folder_filters(c.get("model_name"), model_filters)
                ]
            non_distilled_cands = [
                c for c in all_allowed_cands
                if not brb_mod._is_distilled_model(c.get("family_key", ""), c.get("spec"))
            ]
            if non_distilled_cands:
                candidates = non_distilled_cands
            elif all_allowed_cands:
                print(
                    f"[The Big Red Button] No non-distilled models available for {effective_cast_count}-cast run "
                    f"-> capping cast count to 2 for distilled/Turbo pool."
                )
                effective_cast_count = 2
                candidates = all_allowed_cands
        if preferred_lora_families and candidates:
            lora_matched = [
                c for c in candidates
                if str(getattr(c.get("spec"), "target_lora_key", "") or "").strip().lower() in preferred_lora_families
            ]
            if lora_matched:
                candidates = lora_matched
        if not candidates:
            if model_filters:
                raise RuntimeError(
                    "[The Big Red Button] No compatible installed image models match the Casting Couch model selection."
                )
            if allowed_families is not None:
                normalized_allowed = {
                    str(fk or "").strip().lower() for fk in allowed_families if str(fk or "").strip()
                }
                if not normalized_allowed:
                    raise RuntimeError(
                        "[The Big Red Button] No model families are enabled in \"allowed_model_families\" "
                        "inside user/ssg_suite/telemetry/big_red_button_state.json. "
                        "Add at least one installed model family key to resume rolling."
                    )
                raise RuntimeError(
                    "[The Big Red Button] No compatible installed image models match \"allowed_model_families\" "
                    "in user/ssg_suite/telemetry/big_red_button_state.json. "
                    "Check your enabled family keys or ensure a matching model with required CLIP/VAE files is installed."
                )
            raise RuntimeError(
                "[The Big Red Button] No compatible image models with required CLIP/VAE files were found on disk."
            )
        if first_init_safe:
            candidates = brb_mod._select_first_init_candidates(candidates, rng)
        else:
            candidates = brb_mod._order_candidates_family_first(candidates, rng)

    omnibus = brb_mod.mod_omnibus.SSGModelOmnibus()
    last_err = None
    for cand in candidates:
        compat_info = brb_mod._inspect_candidate_compatibility(cand["model_name"])
        if compat_info.get("compatible") is False:
            badge = str(compat_info.get("badge") or "INCOMPATIBLE").strip()
            reason = str(compat_info.get("reason") or "Flagged incompatible by SSG Model Omnibus.").strip()
            print(f"[The Big Red Button] Pre-load gate blocked '{cand['model_name']}': [{badge}] {reason}")
            continue
        try:
            deck_cfg = json.dumps({"bus_lane": brb_mod.BRB_LANE, "target_model": cand["family_key"]})
            model, clip, vae, _ = omnibus.load_model_pipeline(
                target_socket=brb_mod.BRB_SOCKET,
                model_name=cand["model_name"],
                clip_name1=cand["clip_name1"],
                clip_name2=cand["clip_name2"],
                clip_name3=cand["clip_name3"],
                vae_name=cand["vae_name"],
                deck_config=deck_cfg,
            )
            if model is not None and clip is not None and vae is not None:
                return cand, model, clip, vae, effective_cast_count
        except Exception as err:
            last_err = err
            print(f"[The Big Red Button] Skipping '{cand['model_name']}' after load error: {err}")
            brb_mod._purge_vram_and_ram()
    raise RuntimeError(f"[The Big Red Button] Failed to load any compatible image model. Last error: {last_err}")


def run_step2_cast_loras(
    cand: dict,
    model,
    clip,
    cast_count: int,
    rng: random.Random,
    return_applied: bool = False,
    lora_filters=None,
    popularity_bias_config=None,
    return_selection_info: bool = False,
):
    brb_mod = _get_brb_module()
    target_lora_key = str(getattr(cand["spec"], "target_lora_key", "") or "").strip()
    family_key = str(cand.get("family_key") or "").strip()
    selection_info = {} if popularity_bias_config is not None else None
    picked = brb_mod._select_character_loras(
        target_lora_key,
        cast_count,
        rng,
        family_key=family_key,
        lora_filters=lora_filters,
        popularity_bias_config=popularity_bias_config,
        selection_info_out=selection_info,
    )

    global_stack = []
    regional_stack = []

    if cast_count == 1 and picked:
        solo = picked[0]
        try:
            lora_sd = brb_mod.comfy.utils.load_torch_file(solo["full_path"], safe_load=True)
            model, clip = brb_mod.comfy.sd.load_lora_for_models(
                model, clip, lora_sd, float(solo["model_weight"]), float(solo["clip_weight"])
            )
            entry = {k: v for k, v in solo.items() if k != "full_path"}
            global_stack.append(entry)
        except Exception as err:
            print(f"[The Big Red Button] Could not patch solo Character LoRA '{solo['name']}': {err}")
    elif cast_count >= 2 and picked:
        for item in picked:
            regional_stack.append({k: v for k, v in item.items() if k != "full_path"})
        if hasattr(brb_mod, "apply_regional_lora_weight_cap_to_stack"):
            brb_mod.apply_regional_lora_weight_cap_to_stack(
                regional_stack,
                model_family=family_key or target_lora_key,
                mutate=True,
            )

    active_items = global_stack if cast_count == 1 else regional_stack
    if isinstance(selection_info, dict):
        picked_details = []
        preferred_used = 0
        non_preferred_reasons = []
        for item in active_items:
            s_meta = item.get("selection_meta")
            if isinstance(s_meta, dict):
                detail = dict(s_meta)
                detail["name"] = str(item.get("name") or "").strip()
                picked_details.append(detail)
                if bool(detail.get("preferred_override")) or str(detail.get("reason") or "") == "preferred_override":
                    preferred_used += 1
                elif detail.get("reason"):
                    non_preferred_reasons.append(str(detail["reason"]))
        selection_info["picked_details"] = picked_details
        selection_info["preferred_count"] = preferred_used
        if preferred_used > 0:
            selection_info["preferred_override"] = True
            if preferred_used == len(active_items):
                selection_info["reason"] = "preferred_override"
                selection_info["fallback_reason"] = ""
            else:
                fb_picker = non_preferred_reasons[0] if non_preferred_reasons else (
                    str(selection_info.get("fallback_picker_reason") or "popularity_weighted")
                )
                selection_info["reason"] = f"preferred_override+{fb_picker}"
        elif selection_info.get("preferred_override"):
            selection_info["preferred_override"] = False
            fb_picker = non_preferred_reasons[0] if non_preferred_reasons else (
                str(selection_info.get("fallback_picker_reason") or "uniform_fallback")
            )
            selection_info["reason"] = fb_picker
            selection_info["fallback_reason"] = str(selection_info.get("fallback_picker_note") or "")

    bus_loras = {
        "active_slot": "BRB",
        "master_strength": 1.0,
        "target_lora_key": target_lora_key,
        "stack": global_stack,
        "regional_stack": regional_stack,
        "detailer_stack": [],
    }
    if isinstance(selection_info, dict):
        bus_loras["selection_info"] = dict(selection_info)
    brb_mod.SSG_BACKEND_BUS.setdefault(brb_mod.BRB_LANE, {})["loras"] = bus_loras
    if return_applied:
        applied_names = [str(item.get("name") or "").strip() for item in active_items if item.get("name")]
        if return_selection_info:
            return model, clip, applied_names, selection_info
        return model, clip, applied_names
    return model, clip


def run_step3_lip_service(
    cand: dict, model, clip, cast_count: int, run_seed: int,
    allow_nsfw: bool = False, aspect_target: str = None,
    base_mediums=None, theme_ids=None, walk_index=None,
    content_rating: str = None, cast_pairing: str = "Auto/Any",
    first_init_safe: bool = False,
):
    brb_mod = _get_brb_module()
    if content_rating is not None and str(content_rating).strip():
        rating_mode = brb_mod._normalize_casting_couch_rating(content_rating, default="SFW Only")
    else:
        rating_mode = "Both" if allow_nsfw else "SFW Only"
    norm_pairing = brb_mod._normalize_casting_couch_pairing(cast_pairing, default="Auto/Any")
    cand_model_name = str(cand.get("model_name") or "").strip()
    cand_model_stem = str(cand.get("stem") or "").strip()
    cand_sidecar_meta = {}
    try:
        cand_full_path = brb_mod.mod_omnibus._resolve_model_file_path(cand_model_name) if cand_model_name else ""
        if cand_full_path:
            raw_meta = brb_mod.mod_omnibus._read_model_sidecar_metadata(cand_full_path)
            if isinstance(raw_meta, dict):
                cand_sidecar_meta = {
                    "base_model": raw_meta.get("base_model", ""),
                    "model_name": raw_meta.get("model_name", ""),
                    "tags": list(raw_meta.get("tags") or []),
                }
    except Exception:
        cand_sidecar_meta = {}

    custom_mediums = [str(m).strip() for m in (base_mediums or []) if str(m).strip() and str(m).strip() != "None"]
    chip_state = {
        "generator_armed": True,
        "content_rating": rating_mode,
        "cast_pairing": norm_pairing,
        "cast_size": str(cast_count),
        "symbiosis_active": True,
        "armed_medium_pool": custom_mediums if custom_mediums else list(brb_mod.mod_lip.ALL_BASE_MEDIUMS),
        "weighted_medium_roll": (len(custom_mediums) != 1),
    }
    if custom_mediums:
        chip_state["customized_armed_pools"] = ["base_mediums"]
    if theme_ids:
        chip_state["theme_selection_mode"] = "CUSTOM"
        chip_state["active_themes"] = list(theme_ids)
    if walk_index is not None:
        try:
            chip_state["sequential_walk_index"] = int(walk_index)
        except (TypeError, ValueError):
            pass
    generator_state = {
        "is_armed": True,
        "cast_size": str(cast_count),
        "harmony_mode": True,
    }
    regional_state = {
        "boxes": [],
    }
    selections = []
    locked_sections = []
    clean_aspect = str(aspect_target or "").strip()
    if first_init_safe:
        if not clean_aspect and int(cast_count or 1) >= 2:
            clean_aspect = "16:9"
        generator_state["avoid_contact_poses"] = True
        selections.append(
            {"card_id": "shot_full_body", "target_box": 0, "locked": True, "manual": True}
        )
        if "shot_framing" not in locked_sections:
            locked_sections.append("shot_framing")
    if clean_aspect in ("9:16", "16:9"):
        frame_card_id = "aspect_9_16" if clean_aspect == "9:16" else "aspect_16_9"
        selections.append(
            {"card_id": frame_card_id, "target_box": 0, "locked": True, "manual": True}
        )
        locked_sections.append("framing_ratios")
        regional_state["aspect_ratio"] = clean_aspect

    if int(cast_count or 1) >= 2:
        wide_lens_card_id = random.Random(run_seed).choice(brb_mod._BRB_MULTI_CAST_WIDE_LENSES)
        selections.append(
            {"card_id": wide_lens_card_id, "target_box": 0, "locked": True, "manual": True}
        )
        if "lens_aperture" not in locked_sections:
            locked_sections.append("lens_aperture")

    if selections:
        chip_state["selections"] = selections
    if locked_sections:
        generator_state["locked_sections"] = locked_sections

    lip_cfg = {
        "bus_lane": brb_mod.BRB_LANE,
        "upstream_family": cand["family_key"],
        "model_name": cand_model_name,
        "model_stem": cand_model_stem,
        "model_metadata": cand_sidecar_meta,
        "current": {
            "chip_state": chip_state,
            "generator_state": generator_state,
            "regional_state": regional_state,
            "symbiosis_active": True,
            "content_rating": rating_mode,
            "cast_pairing": norm_pairing,
            "cast_size": str(cast_count),
            "active_dialect": "AUTO",
            "conditioning_mode": "AUTO",
            "model_name": cand_model_name,
            "model_stem": cand_model_stem,
            "model_metadata": cand_sidecar_meta,
        },
    }
    lip_node = brb_mod.mod_lip.SSGLipService()
    return lip_node.execute(
        model=model,
        clip=clip,
        target_socket=brb_mod.BRB_SOCKET,
        positive_prompt="",
        negative_prompt="",
        deck_config=json.dumps(lip_cfg),
        auto_quality=True,
        seed=run_seed,
    )


def run_step4_sample(
    cand: dict, model, positive, negative, clip, vae, exec_seed: int,
    cast_count: int = 1, rng: random.Random = None,
    forced_resolution: tuple = None, forced_aspect: str = None,
    sampling_overrides: dict = None,
    is_regional: bool = None,
):
    brb_mod = _get_brb_module()
    family_key = cand["family_key"]
    bus_model_info = brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}).get("model", {})
    prompting_bus = brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}).get("prompting", {})
    reg_boxes = prompting_bus.get("regional_boxes", []) if isinstance(prompting_bus, dict) else []
    effective_is_regional = (
        bool(is_regional)
        if is_regional is not None
        else bool(int(cast_count or 1) >= 2 or len(reg_boxes) >= 2)
    )
    if effective_is_regional:
        bus_sampling_defs = bus_model_info.get("regional_sampling_defaults") if isinstance(bus_model_info, dict) else None
    else:
        bus_sampling_defs = bus_model_info.get("sampling_defaults") if isinstance(bus_model_info, dict) else None
    matrix_defs = (
        dict(bus_sampling_defs)
        if isinstance(bus_sampling_defs, dict) and bus_sampling_defs
        else brb_mod.get_sampling_defaults(family_key, is_regional=effective_is_regional)
    )
    spec = cand["spec"]

    overrides = sampling_overrides if isinstance(sampling_overrides, dict) else {}
    is_surgical = bool(overrides.get("surgical_mode", False))

    steps = int(overrides["steps"]) if overrides.get("steps") is not None else int(matrix_defs.get("steps") or 25)
    cfg = float(overrides["cfg"]) if overrides.get("cfg") is not None else float(matrix_defs.get("cfg", 6.0))
    sampler_name = str(overrides.get("sampler_name") or matrix_defs.get("sampler") or "euler")
    scheduler = str(overrides.get("scheduler") or matrix_defs.get("scheduler") or "simple")
    denoise = float(overrides["denoise"]) if overrides.get("denoise") is not None else 1.0
    denoise = max(0.0, min(1.0, denoise))

    res_preset = "Auto (Injected)"
    target_w, target_h = 1024, 1024
    if forced_resolution is not None and len(forced_resolution) == 2:
        target_w, target_h = int(forced_resolution[0]), int(forced_resolution[1])
        res_preset = f"{target_w}x{target_h}"
        if isinstance(prompting_bus, dict) and forced_aspect:
            prompting_bus["aspect_ratio"] = str(forced_aspect)
    elif isinstance(prompting_bus, dict) and prompting_bus.get("unlock_all_ratios"):
        bus_aspect = str(prompting_bus.get("aspect_ratio") or "1:1").strip() or "1:1"
        target_w, target_h = brb_mod.mod_hmb.resolve_area_preserving_dimensions(spec, bus_aspect)
        res_preset = f"{target_w}x{target_h}"
    elif int(cast_count or 1) >= 3:
        bus_aspect = str(prompting_bus.get("aspect_ratio") or "") if isinstance(prompting_bus, dict) else ""
        target_w, target_h, ratio_label = brb_mod._select_landscape_resolution_for_crowd(spec, bus_aspect=bus_aspect, rng=rng)
        res_preset = f"{target_w}x{target_h}"
        if isinstance(prompting_bus, dict):
            prompting_bus["aspect_ratio"] = ratio_label

    is_unet_arch = brb_mod.mod_hmb._is_unet_architecture(family_key, spec)
    is_native_hires_dit = brb_mod.mod_hmb._is_native_hires_dit(family_key, spec)
    hires_scale = "1.5x" if (is_unet_arch and not is_native_hires_dit and forced_resolution is None) else "OFF"
    if forced_resolution is not None:
        brb_mod.record_sweep_guardrail(
            brb_mod.BRB_LANE,
            "step4_sample",
            "surgical_forced_resolution" if is_surgical else "sweep_forced_resolution",
            (
                f"Surgical override resolution={target_w}x{target_h} (aspect={forced_aspect or 'N/A'}); hires_scale=OFF."
                if is_surgical
                else f"Sweep forced resolution={target_w}x{target_h} (aspect={forced_aspect or 'N/A'}); hires_scale=OFF (disabled during Matrix Sweep)."
            ),
            kind="override",
        )

    try:
        from ssg_weight_resolver import resolve_best_yolo
    except ImportError:
        from ...data.core.ssg_weight_resolver import resolve_best_yolo
    _best_hmb_seg = resolve_best_yolo(
        search_dirs=brb_mod.mod_hmb.get_yolo_seg_search_dirs(),
        slot="person_seg",
        task="seg",
        require_task=True,
        module_key="hold_my_beer",
        slot_key="person_seg",
    )
    hmb_cfg = {
        "bus_lane": brb_mod.BRB_LANE,
        "target_model": family_key,
        "is_regional": effective_is_regional,
        "topology_state": "MANUAL" if (is_surgical and forced_resolution is not None) else "AUTO",
        "latent_mode": "AUTO",
        "tiled_vae": True,
        "use_tiled_vae": True,
        "tile_size": 512,
        "vae_tile_size": 512,
        "v8_routing_mode": "AUTO",
        "yolo_model": os.path.basename(_best_hmb_seg) if _best_hmb_seg else "AUTO",
        "segmentation_mode": "AUTO",
        "enable_seam_blend": True,
        "blend_denoise": 0.28,
        "hires_scale": hires_scale,
    }
    if effective_is_regional and matrix_defs.get("regional_denoise") is not None:
        hmb_cfg["regional_denoise"] = float(matrix_defs["regional_denoise"])
    if hires_scale != "OFF":
        hmb_cfg["hires_denoise"] = 0.35
        hmb_cfg["hires_steps"] = max(10, int(round(steps * 0.50)))
    if forced_aspect:
        hmb_cfg["aspect_intent"] = str(forced_aspect)
    spec_flow_shift = matrix_defs.get("flowmatch_shift", getattr(spec, "flowmatch_shift", None))
    spec_sampling_patcher = getattr(spec, "sampling_patcher", None)
    if "flowmatch_shift" in overrides and overrides["flowmatch_shift"] is not None:
        ov_shift = float(overrides["flowmatch_shift"])
        hmb_cfg["flowmatch_shift"] = ov_shift
        hmb_cfg["flowmatch_shift_enabled"] = bool(ov_shift > 0.0 and spec_sampling_patcher is not None)
    elif spec_flow_shift is not None:
        hmb_cfg["flowmatch_shift"] = float(spec_flow_shift)
        hmb_cfg["flowmatch_shift_enabled"] = bool(spec_sampling_patcher is not None)
    else:
        hmb_cfg["flowmatch_shift"] = 0.0
        hmb_cfg["flowmatch_shift_enabled"] = False
    spec_emb_guidance = matrix_defs.get("embedded_guidance", getattr(spec, "embedded_guidance", None))
    if spec_emb_guidance is not None:
        hmb_cfg["embedded_guidance"] = float(spec_emb_guidance)
        hmb_cfg["embedded_guidance_enabled"] = True

    hmb_node = brb_mod.mod_hmb.SSGHoldMyBeer()
    sampled_image, sampled_latent = hmb_node.execute_sampling(
        target_socket=brb_mod.BRB_SOCKET,
        hires_scale=hires_scale,
        latent_source=True,
        resolution_mode=not (is_surgical and forced_resolution is not None),
        resolution_preset=res_preset,
        width=target_w,
        height=target_h,
        batch_size=1,
        seed=exec_seed,
        steps=steps,
        cfg=cfg,
        sampler_name=sampler_name,
        scheduler=scheduler,
        denoise=denoise,
        deck_config=json.dumps(hmb_cfg),
        model=model,
        positive=positive,
        negative=negative,
        clip=clip,
        vae=vae,
    )
    return sampled_image, sampled_latent, steps, cfg, sampler_name, scheduler


_DIT_FLOWMATCH_CFG1_TOKENS = (
    "flux", "flux2", "flux3", "chroma", "lumina", "moss",
    "sd3", "sd35", "auraflow", "krea", "qwen", "ideogram",
    "ernie", "pixart",
)
_UNET_FAMILY_TOKENS = (
    "sdxl", "pony", "illustrious", "sd15", "sd2", "kolors",
)


def _read_model_shift(model):
    """Best-effort read of the active FlowMatch/model_sampling shift from a ComfyUI ModelPatcher."""
    if model is None:
        return None
    try:
        ms_obj = model.get_model_object("model_sampling") if hasattr(model, "get_model_object") else None
        if ms_obj is None:
            ms_obj = getattr(getattr(model, "model", None), "model_sampling", None)
        if ms_obj is not None:
            raw_shift = getattr(ms_obj, "shift", None)
            if raw_shift is not None:
                return float(raw_shift)
    except Exception:
        pass
    return None


def resolve_brb_catfishin_solver(
    cand: dict,
    base_steps: int,
    base_cfg: float,
    *,
    is_distilled_turbo: bool = None,
    face_denoise_manual: bool = False,
    manual_denoise: float = None,
    brb_mod=None,
) -> dict:
    """
    Per-architecture Catfishin' solver for BRB / generator auto runs:
    - Steps: match distilled/turbo step count (>=4); for full-count models use 0.45x (min 8, cap 22).
    - CFG: force 1.0 for DiT / FlowMatch / single-cond / distilled models; cap UNets gently at 5.5.
    - Face Denoise: 0.24 default for DiT / high-end full-count runs (respect manual override when flagged).
    - Eye Denoise: preserve & refine (0.18 z_image_base, 0.26 DiT/high-end, 0.32 UNet/SDXL/Pony/Illustrious).
    - Hand Denoise: gentle cleanup without melting fingers (0.28 DiT/high-end, 0.32 UNet/SDXL/Pony/Illustrious).
    """
    family_key_low = str((cand or {}).get("family_key") or "").strip().lower()
    spec = (cand or {}).get("spec")
    cond_mode = str(getattr(spec, "conditioning_mode", "") or "").strip().lower()
    sampling_patcher = str(getattr(spec, "sampling_patcher", "") or "").strip().lower()

    if is_distilled_turbo is None:
        distilled_check = False
        if brb_mod is not None and hasattr(brb_mod, "_is_distilled_model"):
            try:
                distilled_check = bool(brb_mod._is_distilled_model((cand or {}).get("family_key", ""), spec))
            except Exception:
                distilled_check = False
        is_distilled_turbo = distilled_check or (cond_mode == "single" and int(base_steps) <= 16)
    else:
        is_distilled_turbo = bool(is_distilled_turbo)

    matches_dit_cfg1 = any(tok in family_key_low for tok in _DIT_FLOWMATCH_CFG1_TOKENS)
    is_unet_family = (not matches_dit_cfg1) and any(tok in family_key_low for tok in _UNET_FAMILY_TOKENS)
    is_dit_cfg1_arch = bool(
        is_distilled_turbo
        or cond_mode == "single"
        or matches_dit_cfg1
        or sampling_patcher in ("auraflow", "sd3", "flux")
    )
    is_dit_like = bool(is_dit_cfg1_arch or not is_unet_family)

    if is_distilled_turbo:
        c_steps = max(4, int(round(base_steps)))
    else:
        c_steps = max(8, min(22, int(round(base_steps * 0.45))))

    if is_dit_cfg1_arch:
        c_cfg = 1.0
    else:
        c_cfg = min(float(base_cfg), 5.5) if float(base_cfg) > 5.5 else float(base_cfg)

    spec_face_denoise = float(getattr(spec, "face_denoise", 0.28) or 0.28)
    if face_denoise_manual and manual_denoise is not None:
        c_denoise = float(manual_denoise)
    elif is_dit_like and spec_face_denoise > 0.24:
        c_denoise = 0.24
    else:
        c_denoise = spec_face_denoise

    if family_key_low == "z_image_base":
        eye_denoise = 0.18
    elif is_dit_like:
        eye_denoise = 0.26
    else:
        eye_denoise = 0.32

    if is_dit_like:
        hand_denoise = 0.28
    else:
        hand_denoise = 0.32

    return {
        "family_key": family_key_low,
        "steps": c_steps,
        "cfg": c_cfg,
        "denoise": c_denoise,
        "eye_denoise": eye_denoise,
        "hand_denoise": hand_denoise,
        "is_distilled_turbo": is_distilled_turbo,
        "is_dit_cfg1_arch": is_dit_cfg1_arch,
        "is_dit_like": is_dit_like,
    }


def run_step5_catfishin(
    cand: dict, image, model, clip, vae,
    exec_seed: int, base_steps: int, base_cfg: float, base_sampler: str, base_scheduler: str,
    face_denoise_manual: bool = False, manual_denoise: float = None,
):
    brb_mod = _get_brb_module()
    prompting_bus = brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}).get("prompting", {})
    if isinstance(prompting_bus, dict) and prompting_bus.get("distant_cast_fast_path"):
        print("[The Big Red Button] Distant-cast scenic fast path active; skipping Catfishin' face/eye detailing.")
        return image

    cat_node = brb_mod.mod_catfish.SSGCatfishin()
    face_yolo, eye_yolo = brb_mod._pick_catfish_detectors(cat_node)
    if not face_yolo:
        print("[The Big Red Button] No face YOLO model found on disk; skipping Catfishin' face detailing.")
        return image
    hand_yolo = _pick_hand_detector(cat_node)

    solver = resolve_brb_catfishin_solver(
        cand,
        base_steps,
        base_cfg,
        face_denoise_manual=face_denoise_manual,
        manual_denoise=manual_denoise,
        brb_mod=brb_mod,
    )
    family_key_low = solver["family_key"]
    c_steps = solver["steps"]
    c_cfg = solver["cfg"]
    c_denoise = solver["denoise"]
    eye_denoise = solver["eye_denoise"]
    hand_denoise = solver["hand_denoise"]

    spec = cand.get("spec")
    model_shift = _read_model_shift(model)
    spec_shift = getattr(spec, "flowmatch_shift", None)
    print(
        f"[The Big Red Button] Step 5 Catfishin' solver ({family_key_low or 'unknown'}): "
        f"steps={c_steps} (base={base_steps}, distilled={solver['is_distilled_turbo']}), "
        f"cfg={c_cfg:.2f} (base={float(base_cfg):.2f}), "
        f"denoise={c_denoise:.2f}, eye_denoise={eye_denoise:.2f}, "
        f"hand_yolo={hand_yolo or 'none'}, hand_denoise={hand_denoise:.2f}, "
        f"model_shift={f'{model_shift:.3f}' if model_shift is not None else 'none'} "
        f"(spec_shift={spec_shift})"
    )

    extremity_repair = {
        "eyes": {
            "enabled": bool(eye_yolo),
            "eye_mode": "both" if eye_yolo else "off",
            "eye_target": "both" if eye_yolo else "off",
            "model": eye_yolo or "AUTO",
            "denoise": eye_denoise,
            "crop_factor": 1.9,
            "feather": 5,
            "min_drop_size": 12,
        },
        "hands": {
            "enabled": bool(hand_yolo),
            "model": hand_yolo or "AUTO",
            "denoise": hand_denoise,
            "crop_factor": 2.5,
            "feather": 20,
            "min_drop_size": 24,
        },
        "feet": {"enabled": False},
        "hair": {"enabled": False},
        "clothing": {"enabled": False},
        "anatomy": {"enabled": False},
    }
    salon_cfg = {
        "bus_lane": brb_mod.BRB_LANE,
        "face_denoise_manual": bool(face_denoise_manual),
        "extremity_repair": extremity_repair,
    }

    out_tuple = cat_node.detail_face(
        image=image, model=model, clip=clip, vae=vae, bypass=False,
        yolo_model=face_yolo,
        max_faces=4,
        face_order="largest_first",
        guide_size=1024,
        bbox_crop_factor=2.8,
        bbox_dilation=8,
        feather=8,
        steps=c_steps, cfg=c_cfg, denoise=c_denoise,
        sampler_name=base_sampler, scheduler=base_scheduler,
        seed=exec_seed, compiled_positive="", compiled_negative="",
        salon_config=json.dumps(salon_cfg), target_socket=brb_mod.BRB_SOCKET,
        min_face_size=48,
    )
    return out_tuple[0]


def run_step6_spit_shine(image, base_medium: str = ""):
    brb_mod = _get_brb_module()
    effective_medium = _resolve_brb_base_medium(brb_mod, base_medium=base_medium)
    upscaler = brb_mod._pick_best_upscaler(medium=effective_medium)
    print(f"[The Big Red Button] Step 6 Spit Shine upscaler: {upscaler} (medium={effective_medium or 'unknown'})")
    pre_h, pre_w = int(image.shape[1]), int(image.shape[2])

    spit_cfg = {
        "bus_lane": brb_mod.BRB_LANE,
        "auto_select_upscaler": False,
        "base_medium": effective_medium,
        "tile_size": 512,
        "tile_overlap": 64,
        "lut_name": "None",
        "active_preset": "commercial_clean",
        "active_chip": "commercial_clean",
        "exposure": 0.05,
        "brightness": 0.02,
        "contrast": 1.08,
        "highlights": 0.05,
        "shadows": 0.05,
        "whites": 0.05,
        "blacks": -0.05,
        "saturation": 1.05,
        "vibrance": 0.15,
        "color_temperature": 2.0,
        "color_tint": -2.0,
        "sharpness": 0.25,
        "micro_clarity": 0.15,
        "vignette": 0.05,
        "halation_amount": 0.05,
        "halation_threshold": 0.92,
        "grain_amount": 0.05,
        "grain_size": "35mm",
    }
    spit_node = brb_mod.mod_spit.SSGSpitShine()
    (finished_img,) = spit_node.execute_finishing(
        target_socket=brb_mod.BRB_SOCKET,
        image=image,
        upscale_model_name=upscaler if upscaler != "None" else None,
        target_scale="2K" if upscaler != "None" else "OFF",
        finishing_stage="FINISH",
        blend=1.0,
        deck_config=json.dumps(spit_cfg),
        lut_name="None",
    )

    # Enforce a clean 2.0x scale ceiling when a 4x upscaler was used
    if upscaler != "None" and brb_mod.torch.is_tensor(finished_img) and finished_img.ndim == 4:
        max_h, max_w = pre_h * 2, pre_w * 2
        cur_h, cur_w = int(finished_img.shape[1]), int(finished_img.shape[2])
        if cur_h > max_h or cur_w > max_w:
            perm = finished_img.permute(0, 3, 1, 2)
            perm = brb_mod.F.interpolate(perm, size=(max_h, max_w), mode="bicubic", align_corners=False)
            finished_img = perm.permute(0, 2, 3, 1).clamp(0.0, 1.0)

    return finished_img


def save_stealth_png_and_sidecar(
    final_img, output_dir: str, fallback_model: str, elapsed: float,
    explicit_filename: str = None, is_matrix_sweep: bool = False,
) -> str:
    brb_mod = _get_brb_module()
    png_filename = explicit_filename if explicit_filename else brb_mod._next_brb_filename(output_dir)
    png_path = os.path.join(output_dir, png_filename)
    txt_path = os.path.splitext(png_path)[0] + ".txt"

    img_tensor = final_img.detach().cpu().float()
    while img_tensor.ndim > 3:
        img_tensor = img_tensor[0]
    if img_tensor.ndim == 2:
        img_tensor = img_tensor.unsqueeze(-1).repeat(1, 1, 3)
    elif img_tensor.ndim == 3:
        if img_tensor.shape[0] in (1, 3, 4) and img_tensor.shape[-1] not in (1, 3, 4):
            img_tensor = img_tensor.permute(1, 2, 0)
        if img_tensor.shape[-1] == 1:
            img_tensor = img_tensor.repeat(1, 1, 3)
        elif img_tensor.shape[-1] > 3:
            img_tensor = img_tensor[:, :, :3]
    img_np = brb_mod.np.clip(img_tensor.numpy() * 255.0, 0, 255).astype(brb_mod.np.uint8)
    pil_img = brb_mod.Image.fromarray(img_np)
    pil_img.save(png_path, format="PNG", pnginfo=None, compress_level=4)

    try:
        money_node = brb_mod.mod_money.SSGMoneyShot()
        report_text = money_node._build_sidecar_report(
            image_shape=final_img.shape,
            fallback_model_name=fallback_model,
            render_seconds=elapsed,
            file_name=png_filename,
            bus_payload=brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}),
            prompt=None,
            extra_pnginfo=None,
            lane=brb_mod.BRB_LANE,
            target_socket=brb_mod.BRB_SOCKET,
            include_sweep_diagnostics=bool(is_matrix_sweep),
        )
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(report_text)
    except Exception as err:
        print(f"[The Big Red Button] Warning: failed writing executive sidecar report: {err}")

    return png_filename








