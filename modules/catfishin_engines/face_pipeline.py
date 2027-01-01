# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/face_pipeline.py
# Status: Standalone DiT Head Refiner Trigger, 7-Tier Face Crop Inpainting Loop, Extremity Pass Orchestration & Telemetry/Defaults Persistence for SSG Catfishin'.
# ==========================================================================

import os
import cv2
import numpy as np
import torch
import torch.nn.functional as F

import comfy.model_management as mm
import comfy.sd
import comfy.utils
import nodes
from server import PromptServer

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    encode_text_safe,
    sanitize_prompt_tokens,
    save_module_defaults,
    update_bus_lane,
)
from ssg_dit_head_refiner import (
    refine_dit_multi_cast_heads,
    should_run_dit_head_refiner,
)

try:
    from ..hmb_engines.ideogram_scheduler import run_hmb_ksampler
except ImportError:
    from hmb_engines.ideogram_scheduler import run_hmb_ksampler

try:
    from ssg_weight_resolver import (
        clear_weight_override,
        normalize_slot_key,
        save_weight_override,
    )
except ImportError:
    from ...data.core.ssg_weight_resolver import (
        clear_weight_override,
        normalize_slot_key,
        save_weight_override,
    )

try:
    from ..spit_shine import (
        bind_face_crop_conditioning as _spit_bind_face_crop_conditioning,
    )
except ImportError:
    from spit_shine import (
        bind_face_crop_conditioning as _spit_bind_face_crop_conditioning,
    )

from .detectors import save_catfishin_memory

FACE_WIDE_CAST_THRESHOLD = 3
FACE_WIDE_HEIGHT_RATIO_THRESHOLD = 0.12
FACE_WIDE_AREA_RATIO_THRESHOLD = 0.010


def _resolve_scene_cast_count(effective_telemetry=None, regional_boxes=None, detected_faces_count: int = 0) -> int:
    counts = [
        int(detected_faces_count or 0),
        len(regional_boxes) if isinstance(regional_boxes, (list, tuple)) else 0,
    ]
    if isinstance(effective_telemetry, dict):
        try:
            counts.append(int(effective_telemetry.get("box_count") or 0))
        except (TypeError, ValueError):
            pass
        raw_cs = str(effective_telemetry.get("cast_size") or "").strip()
        if raw_cs.isdigit():
            counts.append(int(raw_cs))
    return max(1, max(counts))


def resolve_effective_face_denoise(
    base_denoise: float,
    *,
    spec=None,
    cast_count: int = 1,
    face_bbox=None,
    img_w: int = 0,
    img_h: int = 0,
    parsed_salon_cfg=None,
):
    """
    Resolves effective face pass denoise:
    - Keeps `base_denoise` (`face_denoise` baseline) for 1-2 character close-up/medium shots.
    - Automatically steps up to `spec.face_denoise_wide` when `cast_count >= 3` OR the detected
      face bounding box height (<12% canvas height) or area (<1.0% canvas area) is small.
    - Never overrides an explicitly locked manual denoise.
    Returns `(effective_denoise, stepped_up, reason_str)`.
    """
    eff = float(base_denoise)
    wide_val = getattr(spec, "face_denoise_wide", None) if spec is not None else None
    if wide_val is None:
        return eff, False, ""
    try:
        wide_f = float(wide_val)
    except (TypeError, ValueError):
        return eff, False, ""
    if wide_f <= eff + 1e-4:
        return eff, False, ""

    cfg = parsed_salon_cfg if isinstance(parsed_salon_cfg, dict) else {}
    if bool(cfg.get("face_denoise_manual", False)) or bool(cfg.get("face_denoise_locked", False)):
        return eff, False, "manual_lock"
    if cfg.get("face_denoise_manual") is None:
        spec_base = float(getattr(spec, "face_denoise", 0.28) or 0.28) if spec is not None else 0.28
        near_matrix_base = abs(eff - spec_base) <= 0.025
        near_factory_base = abs(eff - 0.28) <= 0.005
        if not (near_matrix_base or near_factory_base):
            return eff, False, "implicit_manual_override"

    reasons = []
    try:
        cast_n = int(cast_count or 1)
    except (TypeError, ValueError):
        cast_n = 1
    if cast_n >= FACE_WIDE_CAST_THRESHOLD:
        reasons.append(f"cast_count={cast_n}")

    if face_bbox is not None and img_w > 0 and img_h > 0:
        try:
            bx1, by1, bx2, by2 = face_bbox[:4]
            bw = max(0.0, float(bx2) - float(bx1))
            bh = max(0.0, float(by2) - float(by1))
            h_ratio = bh / float(img_h)
            area_ratio = (bw * bh) / float(img_w * img_h)
            if h_ratio < FACE_WIDE_HEIGHT_RATIO_THRESHOLD or area_ratio < FACE_WIDE_AREA_RATIO_THRESHOLD:
                reasons.append(f"small_face(h={h_ratio * 100:.1f}%,area={area_ratio * 100:.2f}%)")
        except Exception:
            pass

    if not reasons:
        return eff, False, ""

    return max(eff, wide_f), True, "+".join(reasons)

def run_dit_head_refiner_if_needed(
    node,
    canvas,
    model,
    clip,
    vae,
    *,
    lane,
    b,
    batch_dit_head_refined,
    dit_ctx,
    regional_boxes,
    effective_telemetry,
    exec_seed,
    steps_int,
    cfg_scalar,
    sampler_name,
    scheduler,
    compiled_positive,
    neg_str,
    is_tag_dialect_global,
    eff_denoise=None,
    parsed_salon_cfg=None,
    face_denoise_stats=None,
    detected_faces=None,
    bus_backend=None,
):
    """Runs the standalone DiT Head+Hair Refiner pass once per image when eligible."""
    _bus = SSG_BACKEND_BUS if bus_backend is None else bus_backend
    dit_head_refiner_ran_here = False
    dit_head_refiner_count = 0
    h, w = canvas.shape[1], canvas.shape[2]
    if (
        not batch_dit_head_refined
        and isinstance(dit_ctx, dict)
        and should_run_dit_head_refiner(
            regional_boxes, dit_ctx.get("family_key"), spec=dit_ctx.get("spec"),
            unified_slots=effective_telemetry.get("unified_slots") if isinstance(effective_telemetry, dict) else None,
            regional_lora_map=effective_telemetry.get("regional_lora_map") if isinstance(effective_telemetry, dict) else None,
        )
    ):
        try:
            _spec = dit_ctx.get("spec")
            scene_cast_count = _resolve_scene_cast_count(
                effective_telemetry=effective_telemetry,
                regional_boxes=regional_boxes,
                detected_faces_count=len(detected_faces) if detected_faces else 0,
            )
            base_denoise = (
                float(eff_denoise)
                if eff_denoise is not None
                else float(getattr(_spec, "face_denoise", 0.28) or 0.28)
            )
            bbox_candidates = [fb for fb in (detected_faces or []) if fb is not None] or [None]
            dit_eff_denoise = base_denoise
            wide_stepped = False
            wide_reason = ""
            for fb in bbox_candidates:
                cand_eff, cand_stepped, cand_reason = resolve_effective_face_denoise(
                    base_denoise,
                    spec=_spec,
                    cast_count=scene_cast_count,
                    face_bbox=fb,
                    img_w=w,
                    img_h=h,
                    parsed_salon_cfg=parsed_salon_cfg,
                )
                if cand_stepped and (not wide_stepped or cand_eff > dit_eff_denoise):
                    dit_eff_denoise = cand_eff
                    wide_stepped = True
                    wide_reason = cand_reason
                elif not wide_stepped and cand_reason and not wide_reason:
                    wide_reason = cand_reason

            is_manual_lock = wide_reason in ("manual_lock", "implicit_manual_override")
            denoise_override = dit_eff_denoise if (wide_stepped or is_manual_lock) else None

            enc_samples = vae.encode(canvas[:, :, :, :3])
            href = refine_dit_multi_cast_heads(
                samples=enc_samples, model=model, clip=clip, vae=vae,
                sorted_boxes=regional_boxes, family_key=dit_ctx.get("family_key"), spec=_spec,
                seed=exec_seed + b, steps=steps_int, cfg=cfg_scalar,
                sampler_name=sampler_name, scheduler=scheduler,
                global_positive=str((effective_telemetry.get("positive_prompt") if isinstance(effective_telemetry, dict) else "") or compiled_positive or ""),
                global_negative=neg_str, is_booru=is_tag_dialect_global,
                denoise_override=denoise_override,
                unified_slots=effective_telemetry.get("unified_slots") if isinstance(effective_telemetry, dict) else None,
                regional_lora_map=effective_telemetry.get("regional_lora_map") if isinstance(effective_telemetry, dict) else None,
                embedded_guidance=float(dit_ctx.get("emb_guidance", 0.0) or 0.0),
                nag_enabled=bool(dit_ctx.get("nag_enabled", False)),
            )
            if isinstance(href, dict) and int(href.get("refined_count", 0)) > 0 and href.get("samples") is not None:
                dec_img = node._normalize_bhwc_rgb(vae.decode(href["samples"]))
                if dec_img.shape[1] != h or dec_img.shape[2] != w:
                    dec_img = F.interpolate(dec_img.permute(0, 3, 1, 2), size=(h, w), mode="bilinear", align_corners=False).permute(0, 2, 3, 1)
                canvas = dec_img.to(device=canvas.device, dtype=canvas.dtype)
                del dec_img
                batch_dit_head_refined = True
                dit_head_refiner_ran_here = True
                dit_head_refiner_count += int(href.get("refined_count", 0))
                if wide_stepped:
                    print(
                        f"[SSG Catfishin'] Auto face_denoise_wide step-up "
                        f"(DiT head refiner, {wide_reason}): "
                        f"{base_denoise:.2f} -> {dit_eff_denoise:.2f}"
                    )
                if isinstance(face_denoise_stats, dict):
                    face_denoise_stats.setdefault("effective_denoises", []).append(round(float(dit_eff_denoise), 4))
                    face_denoise_stats["cast_count"] = scene_cast_count
                    face_denoise_stats["wide_step_up_applied"] = bool(wide_stepped)
                    face_denoise_stats["wide_step_up_reason"] = wide_reason
                    if wide_stepped:
                        face_denoise_stats["stepped_up"] = True
                        if wide_reason and wide_reason not in face_denoise_stats.setdefault("reasons", []):
                            face_denoise_stats["reasons"].append(wide_reason)
                _bus.setdefault(lane, {}).setdefault("sampling", {})["dit_head_refiner_completed"] = True
            del enc_samples, href
            mm.soft_empty_cache()
        except Exception as dit_ref_err:
            print(f"[SSG Catfishin' Warning] Standalone DiT Head+Hair Refiner skipped: {dit_ref_err}")
    return canvas, batch_dit_head_refined, dit_head_refiner_ran_here, dit_head_refiner_count


def run_face_crop_loop(
    node,
    canvas,
    model,
    clip,
    vae,
    *,
    faces_for_crop_loop,
    detected_face_masks,
    face_to_box,
    w,
    h,
    effective_telemetry,
    lane_lora_info,
    detailer_loras,
    detailer_trigger_tokens,
    regional_boxes,
    segmented_slot_masks,
    active_dialect,
    parsed_salon_cfg,
    compiled_positive,
    neg_str,
    strip_eye_color,
    has_eye_area_cosmetics,
    _raw_micro_mode,
    dit_ctx,
    guide_size,
    bbox_crop_factor,
    bbox_dilation,
    feather,
    steps_int,
    eff_cfg,
    eff_denoise,
    sampler_name,
    scheduler,
    exec_seed,
    executed_face_prompts,
    face_denoise_stats=None,
):
    """Executes the 7-tier hierarchical prompt compilation and isolated crop inpainting loop for detected faces."""
    scene_cast_count = _resolve_scene_cast_count(
        effective_telemetry=effective_telemetry,
        regional_boxes=regional_boxes,
        detected_faces_count=len(faces_for_crop_loop),
    )
    _active_spec = dit_ctx.get("spec") if isinstance(dit_ctx, dict) else None
    for face_idx, (bx1, by1, bx2, by2) in enumerate(faces_for_crop_loop):
        bw = bx2 - bx1
        bh = by2 - by1
        face_eff_denoise, wide_stepped, wide_reason = resolve_effective_face_denoise(
            eff_denoise,
            spec=_active_spec,
            cast_count=scene_cast_count,
            face_bbox=(bx1, by1, bx2, by2),
            img_w=w,
            img_h=h,
            parsed_salon_cfg=parsed_salon_cfg,
        )
        if wide_stepped:
            print(
                f"[SSG Catfishin'] Auto face_denoise_wide step-up "
                f"(face {face_idx + 1}/{len(faces_for_crop_loop)}, {wide_reason}): "
                f"{eff_denoise:.2f} -> {face_eff_denoise:.2f}"
            )
        if isinstance(face_denoise_stats, dict):
            face_denoise_stats.setdefault("effective_denoises", []).append(round(float(face_eff_denoise), 4))
            face_denoise_stats["cast_count"] = scene_cast_count
            if wide_stepped:
                face_denoise_stats["stepped_up"] = True
                if wide_reason and wide_reason not in face_denoise_stats.setdefault("reasons", []):
                    face_denoise_stats["reasons"].append(wide_reason)
        cx, cy = (bx1 + bx2) // 2, (by1 + by2) // 2
        norm_cx = cx / max(1, w)
        norm_cy = cy / max(1, h)
        norm_bbox = (bx1 / max(1, w), by1 / max(1, h), bx2 / max(1, w), by2 / max(1, h))

        dialect_low = str(active_dialect or "").strip().lower()
        is_tag_dialect = (
            dialect_low in ("tag_booru", "score_graph", "danbooru", "pony", "danbooru_tags", "score_syntax", "booru")
            or "booru" in dialect_low
            or "score" in dialect_low
            or "pony" in dialect_low
        )

        # ── 3. SPATIAL CENTROID & IOBA RESOLUTION (1-TO-1 UNIQUE BOX ASSIGNMENT) ──
        matched_box = face_to_box.get(face_idx)
        matched_macro = ""
        matched_loras = []
        catfish_manifest = effective_telemetry.get("catfish_manifest", {}) if isinstance(effective_telemetry, dict) else {}
        symbiosis_on = bool(effective_telemetry.get("symbiosis_active", False)) if isinstance(effective_telemetry, dict) else False
        use_manual_micro = (_raw_micro_mode == "manual") if _raw_micro_mode in ("auto", "manual") else (not symbiosis_on)

        if matched_box:
            box_id = int(matched_box.get("id", 0))
            manifest_entry = catfish_manifest.get(f"box_{box_id}", {}) if isinstance(catfish_manifest, dict) else {}
            if symbiosis_on and not use_manual_micro:
                matched_macro = (
                    matched_box.get("macro_expression")
                    or manifest_entry.get("prompt")
                    or (", ".join(manifest_entry.get("intents", [])) if manifest_entry.get("intents") else "")
                )
            matched_loras = matched_box.get("lora_stack", [])
        elif symbiosis_on and not use_manual_micro:
            box0_entry = catfish_manifest.get("box_0", {}) if isinstance(catfish_manifest, dict) else {}
            matched_macro = (
                box0_entry.get("prompt")
                or (effective_telemetry.get("catfish_face_prompts", "") if isinstance(effective_telemetry, dict) else "")
            )

        # Hard Guardrail: when Symbiosis is active in auto mode and matched_macro is still empty,
        # extract the matched regional box's prompt/expression slice (or upstream positive) so
        # face_pos_str never collapses to "(None / Neutral Pass)" when expression text exists.
        if symbiosis_on and not use_manual_micro and not str(matched_macro or "").strip():
            _guardrail_src = ""
            if matched_box:
                _guardrail_src = node._resolve_box_prompt(matched_box, effective_telemetry)
                if not _guardrail_src and isinstance(effective_telemetry, dict):
                    _reg_zones = effective_telemetry.get("regional_zones")
                    _mb_id = int(matched_box.get("id", 0) or 0)
                    if isinstance(_reg_zones, dict):
                        _zval = _reg_zones.get(_mb_id) or _reg_zones.get(str(_mb_id)) or _reg_zones.get(f"box_{_mb_id}")
                        if isinstance(_zval, dict):
                            _guardrail_src = str(_zval.get("prompt") or _zval.get("expression") or "").strip()
                        elif isinstance(_zval, str):
                            _guardrail_src = _zval.strip()
                    elif isinstance(_reg_zones, list):
                        for _zitem in _reg_zones:
                            if isinstance(_zitem, dict) and int(_zitem.get("id", _zitem.get("box_id", -1)) or -1) == _mb_id:
                                _guardrail_src = str(_zitem.get("prompt") or _zitem.get("expression") or "").strip()
                                break
            if not _guardrail_src and isinstance(effective_telemetry, dict):
                _guardrail_src = str(
                    effective_telemetry.get("catfish_face_prompts")
                    or effective_telemetry.get("positive_prompt")
                    or compiled_positive
                    or ""
                ).strip()
            if _guardrail_src:
                _sliced_guard = node._extract_domain_prompt_tokens(
                    _guardrail_src, "face", is_tag_dialect=is_tag_dialect
                )
                matched_macro = _sliced_guard or _guardrail_src
                _box_label = f"box_{int(matched_box.get('id', 0))}" if matched_box else "global"
                print(
                    f"[Catfishin' Symbiosis Guardrail] Empty catfish_manifest/macro_expression for "
                    f"face {face_idx + 1} ({_box_label}); recovered expression tokens from regional/upstream prompt."
                )

        # ── 4. COMPILE HIERARCHICAL MICRO PROMPT (7-TIER DETERMINISTIC ORDER) ──

        # Tier 1: Quality baseline (unconditional on tag/Booru dialects)
        tier_quality = ["masterpiece, best quality"] if is_tag_dialect else []

        # Tier 2: Inherited character identity (regional box LoRA/DNA or global character LoRA/DNA)
        char_identity_parts = []
        if matched_box:
            box_id = int(matched_box.get("id", 0))
            reg_lora_map = effective_telemetry.get("regional_lora_map", {}) if isinstance(effective_telemetry, dict) else {}
            unified_slots = effective_telemetry.get("unified_slots", {}) if isinstance(effective_telemetry, dict) else {}
            slot_entry = unified_slots.get(f"slot_{box_id}", {}) if isinstance(unified_slots, dict) else {}
            box_lora = (
                matched_box.get("matched_lora")
                or matched_box.get("lora")
                or (reg_lora_map.get(box_id) if isinstance(reg_lora_map, dict) else None)
                or (reg_lora_map.get(str(box_id)) if isinstance(reg_lora_map, dict) else None)
                or (slot_entry.get("lora") if isinstance(slot_entry, dict) else None)
            )
            box_gender = matched_box.get("gender") or (slot_entry.get("gender") if isinstance(slot_entry, dict) else None)
            if isinstance(box_lora, dict):
                char_identity_parts.extend(
                    node._extract_lora_identity_tokens(box_lora, include_gender_tag=True, fallback_gender=box_gender)
                )
            elif matched_loras and isinstance(matched_loras, list):
                for ml in matched_loras:
                    char_identity_parts.extend(
                        node._extract_lora_identity_tokens(ml, include_gender_tag=True, fallback_gender=box_gender)
                    )

            box_dna = matched_box.get("dna_payload")
            if isinstance(box_dna, dict):
                dna_tok = node._extract_dna_prompt(box_dna, is_tag_dialect=is_tag_dialect)
                dna_tok = node._sanitize_dna_for_face_crop(dna_tok, strip_eye_color=strip_eye_color)
                if dna_tok:
                    char_identity_parts.append(dna_tok)
        else:
            global_stack = lane_lora_info.get("stack", []) if isinstance(lane_lora_info, dict) else []
            if isinstance(global_stack, list):
                for g_lora in global_stack:
                    if node._is_global_character_lora(g_lora):
                        char_identity_parts.extend(node._extract_lora_identity_tokens(g_lora, include_gender_tag=True))
            if not char_identity_parts and isinstance(effective_telemetry, dict):
                reg_manifest = effective_telemetry.get("regional_manifest", {})
                g_dna = reg_manifest.get("global_dna_payload") if isinstance(reg_manifest, dict) else None
                if isinstance(g_dna, dict):
                    dna_tok = node._extract_dna_prompt(g_dna, is_tag_dialect=is_tag_dialect)
                    dna_tok = node._sanitize_dna_for_face_crop(dna_tok, strip_eye_color=strip_eye_color)
                    if dna_tok:
                        char_identity_parts.append(dna_tok)

        tier_identity = []
        for _cid_part in char_identity_parts:
            _cleaned_cid = node._RAW_LORA_SYNTAX_RE.sub("", str(_cid_part or "")).strip()
            _cleaned_cid = node._sanitize_dna_for_face_crop(_cleaned_cid, strip_eye_color=False)
            if _cleaned_cid:
                tier_identity.append(_cleaned_cid)

        # Tier 3: Active expression / micro-expression (Symbiosis or manual chips OR upstream prompt face slice)
        tier_expression = []
        has_explicit_expr = False
        macro_expr_tokens = node._compile_face_prompt(
            macro_expression=matched_macro,
            active_dialect=active_dialect,
            salon_config=None
        )
        if macro_expr_tokens:
            tier_expression.append(macro_expr_tokens)
            has_explicit_expr = True
        elif matched_macro and str(matched_macro).strip():
            # Direct expression/tag pass-through (e.g. V2 theme expressions or Symbiosis guardrail slice)
            # that are not symbolic keys in expression_matrix.json
            _direct_macro = node._RAW_LORA_SYNTAX_RE.sub("", str(matched_macro).strip()).strip()
            if _direct_macro:
                tier_expression.append(_direct_macro)
                has_explicit_expr = True

        manual_micro_str, manual_optics_str, _has_manual_micro = node._extract_manual_chip_tokens(
            parsed_salon_cfg,
            is_tag_dialect=is_tag_dialect,
            include_micro=use_manual_micro
        )
        if manual_micro_str:
            tier_expression.append(manual_micro_str)
            has_explicit_expr = True

        if not has_explicit_expr:
            if matched_box:
                upstream_face_src = node._resolve_box_prompt(matched_box, effective_telemetry)
            else:
                upstream_face_src = str(effective_telemetry.get("positive_prompt") or "") if isinstance(effective_telemetry, dict) else ""
            sliced_face_expr = node._extract_domain_prompt_tokens(
                upstream_face_src, "face", is_tag_dialect=is_tag_dialect
            )
            if sliced_face_expr:
                tier_expression.append(sliced_face_expr)

        # Tier 4: Salon cosmetics & optics selections
        tier_salon_optics = []
        if manual_optics_str:
            tier_salon_optics.append(manual_optics_str)
        salon_only_tokens = node._compile_salon_state_tokens(parsed_salon_cfg, is_tag_dialect=is_tag_dialect)
        if salon_only_tokens:
            tier_salon_optics.append(salon_only_tokens)

        # Tier 5: User Positive Append (structured salon_config.custom_positive; raw API fallback to compiled_positive)
        tier_user_append = []
        has_structured_ui_state = isinstance(parsed_salon_cfg, dict) and any(
            k in parsed_salon_cfg for k in ("salon_state", "active_slot", "custom_positive", "slots", "extremity_repair")
        )
        if has_structured_ui_state:
            raw_user_pos = str(parsed_salon_cfg.get("custom_positive") or "").strip()
            if raw_user_pos:
                tier_user_append.append(node._RAW_LORA_SYNTAX_RE.sub("", raw_user_pos).strip())
        elif compiled_positive and compiled_positive.strip():
            tier_user_append.append(node._RAW_LORA_SYNTAX_RE.sub("", compiled_positive.strip()).strip())

        # Tier 6: Active Detailer LoRA triggers
        tier_detailer = []
        if detailer_trigger_tokens:
            for _dt_part in detailer_trigger_tokens:
                _cleaned_dt = node._RAW_LORA_SYNTAX_RE.sub("", str(_dt_part or "")).strip()
                _cleaned_dt = node._sanitize_dna_for_face_crop(_cleaned_dt, strip_eye_color=False)
                if _cleaned_dt:
                    tier_detailer.append(_cleaned_dt)

        # Tier 7: Baseline facial detail polish (unconditional unless explicitly suppressed)
        tier_baseline_polish = []
        if not bool(parsed_salon_cfg.get("suppress_baseline_polish", False)):
            if is_tag_dialect:
                tier_baseline_polish.append("detailed face, clear expressive eyes, smooth cel shading, soft blush")
            else:
                tier_baseline_polish.append("detailed face with sharp facial features, clear expressive eyes, and natural skin texture")

        face_pos_parts = (
            tier_quality
            + tier_identity
            + tier_expression
            + tier_salon_optics
            + tier_user_append
            + tier_detailer
            + tier_baseline_polish
        )
        face_pos_str = sanitize_prompt_tokens(face_pos_parts)
        if matched_box and regional_boxes:
            slot_bind = _spit_bind_face_crop_conditioning(
                face_bbox=(bx1, by1, bx2, by2),
                img_w=w,
                img_h=h,
                regional_boxes=regional_boxes,
                segmented_slot_masks=segmented_slot_masks,
                unified_slots=effective_telemetry.get("unified_slots") if isinstance(effective_telemetry, dict) else None,
                regional_lora_map=effective_telemetry.get("regional_lora_map") if isinstance(effective_telemetry, dict) else None,
                base_face_prompt=face_pos_str,
                matched_box_override=matched_box,
            )
            face_pos_str = slot_bind.get("isolated_prompt") or face_pos_str
            matched_loras = list(slot_bind.get("active_loras") or [])
        executed_face_prompts.append(face_pos_str)

        # ── 5. NATIVE ISOLATED MODEL CLONING & ANTI-DOUBLE-DIPPING ──
        working_model = model.clone()
        working_clip = clip.clone()

        if matched_loras and isinstance(matched_loras, list):
            for l_entry in matched_loras:
                if not isinstance(l_entry, dict):
                    continue
                lora_file = l_entry.get("lora_name") or l_entry.get("file")
                model_str = float(l_entry.get("strength_model", l_entry.get("model_weight", 1.0)))
                clip_str = float(l_entry.get("strength_clip", l_entry.get("clip_weight", 1.0)))

                resolved_path = node._resolve_lora_path(lora_file)
                if resolved_path and os.path.exists(resolved_path):
                    lora_weights = None
                    try:
                        lora_weights = comfy.utils.load_torch_file(resolved_path, safe_load=True)
                        working_model, working_clip = comfy.sd.load_lora_for_models(
                            working_model,
                            working_clip,
                            lora_weights,
                            model_str,
                            clip_str
                        )
                    except Exception as e:
                        print(f"[SSG Catfishin' Error] Crop LoRA patch failure: {e}")
                    finally:
                        del lora_weights

        working_model, working_clip = node._apply_detailer_lora_stack(
            working_model, working_clip, detailer_loras
        )

        positive_cond = encode_text_safe(working_clip, face_pos_str)
        negative_cond = encode_text_safe(working_clip, neg_str)

        if isinstance(dit_ctx, dict) and (dit_ctx.get("spec") is not None or dit_ctx.get("v_prediction")):
            working_model = node._apply_model_sampling_patchers(
                working_model,
                dit_ctx.get("spec"),
                flow_shift=float(dit_ctx.get("flow_shift", 0.0)),
                width=guide_size,
                height=guide_size,
                v_prediction=bool(dit_ctx.get("v_prediction", False)),
                ztsnr=bool(dit_ctx.get("ztsnr", True)),
            )
            if dit_ctx.get("spec") is not None:
                positive_cond, negative_cond = node._prepare_dit_conditioning(
                    positive_cond,
                    negative_cond,
                    dit_ctx["spec"],
                    emb_guidance=float(dit_ctx.get("emb_guidance", 0.0)),
                    nag_enabled=bool(dit_ctx.get("nag_enabled", False)),
                )

        # ── 6. GEOMETRIC BOUNDING & FEATHERED INPAINTING ──
        desired_box = int(max(bw, bh) * bbox_crop_factor)
        box_size = min(desired_box, min(w, h))

        crop_x1 = max(0, min(cx - box_size // 2, w - box_size))
        crop_y1 = max(0, min(cy - box_size // 2, h - box_size))
        crop_x2 = crop_x1 + box_size
        crop_y2 = crop_y1 + box_size

        crop_w = crop_x2 - crop_x1
        crop_h = crop_y2 - crop_y1

        if crop_w < 32 or crop_h < 32:
            del working_model, working_clip, positive_cond, negative_cond
            continue

        face_patch = canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :]
        rel_bx = bx1 - crop_x1
        rel_by = by1 - crop_y1

        eff_feather = (
            max(int(feather), int(round(int(feather) * (float(guide_size) / 512.0))))
            if int(feather) > 0 else 0
        )
        if eff_feather > 0:
            eff_feather = min(eff_feather, max(2, min(crop_w, crop_h) // 4))
        face_seg_m = detected_face_masks[face_idx] if face_idx < len(detected_face_masks) else None
        if face_seg_m is not None:
            full_fm = face_seg_m
            if full_fm.shape[0] != h or full_fm.shape[1] != w:
                full_fm = cv2.resize(full_fm.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
            crop_fm = (full_fm[crop_y1:crop_y2, crop_x1:crop_x2] > 0.5).astype(np.uint8) * 255
            if int(bbox_dilation) > 0:
                dk = max(3, int(bbox_dilation) * 2 + 1)
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dk, dk))
                crop_fm = cv2.dilate(crop_fm, kernel)
            if eff_feather > 0:
                ksize = eff_feather * 2 + 1
                crop_fm = cv2.GaussianBlur(crop_fm.astype(np.float32), (ksize, ksize), 0)
            else:
                crop_fm = crop_fm.astype(np.float32)
            border_pad = max(2, eff_feather // 2)
            crop_fm[:border_pad, :] = 0.0
            crop_fm[-border_pad:, :] = 0.0
            crop_fm[:, :border_pad] = 0.0
            crop_fm[:, -border_pad:] = 0.0
            mask_2d = torch.from_numpy(crop_fm / 255.0).clamp(0.0, 1.0)
        else:
            mask_2d = node._create_face_mask(crop_w, crop_h, rel_bx, rel_by, bw, bh, bbox_dilation, eff_feather)

        # Automatic Eye-Mask Exclusion (Preserves Pass 0 eye colors & heterochromia untouched)
        ext_cfg_all = parsed_salon_cfg.get("extremity_repair", {}) if isinstance(parsed_salon_cfg, dict) else {}
        eyes_cfg = ext_cfg_all.get("eyes", {}) if isinstance(ext_cfg_all, dict) else {}
        eyes_mode = str(eyes_cfg.get("eye_mode", "both")).lower()
        has_manual_iris = bool(isinstance(parsed_salon_cfg, dict) and parsed_salon_cfg.get("optics_eye_map"))
        should_preserve_eyes = (
            bool(eyes_cfg.get("enabled", True))
            and eyes_mode in ("preserve", "both")
            and (not has_manual_iris or eyes_mode == "both")
        )
        if has_eye_area_cosmetics:
            should_preserve_eyes = False
        if should_preserve_eyes:
            eye_detector_name = str(eyes_cfg.get("model") or "AUTO")
            eye_mask_2d, _ = node._extract_eye_masks_on_crop(
                face_patch[0].cpu().numpy(),
                detector_name=eye_detector_name,
                feather_px=max(2, int(eyes_cfg.get("feather", 5)) // 2),
                face_box_in_crop=(rel_bx, rel_by, rel_bx + bw, rel_by + bh)
            )
            if eye_mask_2d is not None:
                mask_2d = (mask_2d * (1.0 - eye_mask_2d)).clamp(0.0, 1.0)
            del eye_mask_2d

        patch_perm = face_patch.permute(0, 3, 1, 2)
        resized_patch = F.interpolate(patch_perm, size=(guide_size, guide_size), mode="bilinear", align_corners=False)
        resized_patch_img = resized_patch.permute(0, 2, 3, 1)

        latent_in = vae.encode(resized_patch_img[:, :, :, :3])
        lat_h, lat_w = latent_in.shape[-2], latent_in.shape[-1]
        resized_mask = F.interpolate(
            mask_2d.unsqueeze(0).unsqueeze(0),
            size=(lat_h, lat_w),
            mode="bilinear",
            align_corners=False
        )
        latent_mask = resized_mask.squeeze(0)
        if latent_in.ndim == 5 and latent_mask.ndim == 3:
            latent_mask = latent_mask.unsqueeze(1)

        latent_dict = {
            "samples": latent_in,
            "noise_mask": latent_mask.to(latent_in.device)
        }

        face_seed = (exec_seed + face_idx) & 0xffffffffffffffff

        _spec_comp = getattr((dit_ctx or {}).get("spec"), "spatial_compression", 16)
        sampled_latent = run_hmb_ksampler(
            model=working_model,
            seed=face_seed,
            steps=steps_int,
            cfg=eff_cfg,
            sampler_name=sampler_name,
            scheduler=scheduler,
            positive=positive_cond,
            negative=negative_cond,
            latent=latent_dict,
            denoise=face_eff_denoise,
            width=guide_size,
            height=guide_size,
            compression=int(_spec_comp or 16),
        )[0]

        decoded_patch = vae.decode(sampled_latent["samples"])
        decoded_patch = node._normalize_bhwc_rgb(decoded_patch)

        decoded_perm = decoded_patch.permute(0, 3, 1, 2)
        restored_patch = F.interpolate(decoded_perm, size=(crop_h, crop_w), mode="bilinear", align_corners=False)
        restored_patch = restored_patch.permute(0, 2, 3, 1)

        restored_patch = restored_patch.to(device=canvas.device, dtype=canvas.dtype)
        final_mask = mask_2d.unsqueeze(0).unsqueeze(-1).to(device=canvas.device, dtype=canvas.dtype)

        orig_context = canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :]
        blended_context = orig_context * (1.0 - final_mask) + restored_patch * final_mask

        canvas[:, crop_y1:crop_y2, crop_x1:crop_x2, :] = blended_context

        # ── 7. PER-CROP MEMORY SANITIZATION & SAFEGUARD ──
        del working_model, working_clip, positive_cond, negative_cond
        del face_patch, mask_2d, patch_perm, resized_patch, resized_patch_img
        del latent_in, resized_mask, latent_mask, latent_dict, sampled_latent
        del decoded_patch, decoded_perm, restored_patch, final_mask, orig_context, blended_context

    if faces_for_crop_loop:
        mm.soft_empty_cache()
    return canvas


def run_extremity_passes(
    node,
    canvas,
    model,
    clip,
    vae,
    *,
    extremity_cfg,
    parsed_salon_cfg,
    active_dialect,
    is_tag_dialect_global,
    effective_telemetry,
    regional_boxes,
    face_to_box,
    compiled_positive,
    guide_size,
    steps_int,
    cfg_scalar,
    sampler_name,
    scheduler,
    exec_seed,
    neg_str,
    dit_ctx,
    detailer_loras,
    max_faces,
    detected_faces,
    lane_lora_info,
    segmented_slot_masks,
    batch_dit_head_refined,
    detailer_counts,
):
    """Executes Eyes (with optional heterochromia/salon cosmetics) and Hands/Feet/Hair/Clothing/Anatomy detailer passes."""
    if isinstance(extremity_cfg, dict):
        # Optional Eyes High-Res Micro-Refine Pass (supports Left/Right Heterochromia & Salon Eye Makeup)
        eyes_pass_cfg = extremity_cfg.get("eyes", {})
        if isinstance(eyes_pass_cfg, dict) and bool(eyes_pass_cfg.get("enabled", True)):
            if str(eyes_pass_cfg.get("eye_mode", "both")).lower() in ("refine", "both"):
                eyes_pass_cfg_eff = dict(eyes_pass_cfg)
                eyes_pass_cfg_eff.setdefault("enabled", True)
                hetero_prompts = node._resolve_heterochromia_eye_prompts(parsed_salon_cfg, active_dialect)
                has_split_hetero = bool(
                    hetero_prompts
                    and hetero_prompts.get("left") != hetero_prompts.get("right")
                )
                eye_salon_tokens = node._compile_salon_eye_tokens(
                    parsed_salon_cfg,
                    is_tag_dialect=is_tag_dialect_global,
                    include_optics=(not has_split_hetero)
                )
                has_salon_iris_override = bool(
                    has_split_hetero
                    or (isinstance(parsed_salon_cfg, dict) and parsed_salon_cfg.get("optics_eye_map"))
                )
                default_eye_prompt = str(
                    eyes_pass_cfg_eff.get("prompt")
                    or node._get_default_eyes_prompt(is_tag_dialect=is_tag_dialect_global)
                )
                inherited_eye_descriptors = ""
                if not has_salon_iris_override:
                    inherited_eye_descriptors = node._collect_inherited_eye_descriptors(
                        effective_telemetry=effective_telemetry,
                        regional_boxes=regional_boxes,
                        face_to_box=face_to_box,
                        compiled_positive=compiled_positive,
                        parsed_salon_cfg=parsed_salon_cfg,
                        is_tag_dialect=is_tag_dialect_global,
                    )
                eye_prompt_parts = []
                if eye_salon_tokens:
                    eye_prompt_parts.append(eye_salon_tokens)
                if inherited_eye_descriptors:
                    eye_prompt_parts.append(inherited_eye_descriptors)
                eye_prompt_parts.append(default_eye_prompt)
                eyes_pass_cfg_eff["prompt"] = sanitize_prompt_tokens(eye_prompt_parts)

                eye_idx_map = {}
                if hetero_prompts and has_split_hetero:
                    # Viewer-left is index 0 (character's right eye), viewer-right is index 1 (character's left eye)
                    eye_idx_map[0] = hetero_prompts.get("right") or hetero_prompts.get("left", "")
                    eye_idx_map[1] = hetero_prompts.get("left") or hetero_prompts.get("right", "")
                elif hetero_prompts and not eye_salon_tokens:
                    eye_idx_map[0] = hetero_prompts.get("right") or hetero_prompts.get("left", "")
                    eye_idx_map[1] = hetero_prompts.get("left") or hetero_prompts.get("right", "")
                canvas, e_cnt = node._run_detailer_pass(
                    canvas, model, clip, vae, "eyes", eyes_pass_cfg_eff,
                    guide_size, steps_int, cfg_scalar, sampler_name, scheduler, exec_seed, neg_str,
                    custom_prompts_by_idx=eye_idx_map,
                    dit_ctx=dit_ctx,
                    detailer_loras=detailer_loras,
                    max_faces=int(max_faces),
                    detected_faces=detected_faces,
                    regional_boxes=regional_boxes,
                    effective_telemetry=effective_telemetry,
                    lane_lora_info=lane_lora_info,
                    is_tag_dialect=is_tag_dialect_global,
                    segmented_slot_masks=segmented_slot_masks,
                )
                detailer_counts["eyes"] += e_cnt

        for pass_key in ("hands", "feet", "hair", "clothing", "anatomy"):
            if pass_key == "hair" and batch_dit_head_refined:
                continue
            canvas, p_cnt = node._run_detailer_pass(
                canvas, model, clip, vae, pass_key, extremity_cfg.get(pass_key, {}),
                guide_size, steps_int, cfg_scalar, sampler_name, scheduler, exec_seed, neg_str,
                dit_ctx=dit_ctx,
                detailer_loras=detailer_loras,
                max_faces=int(max_faces),
                detected_faces=detected_faces,
                regional_boxes=regional_boxes,
                effective_telemetry=effective_telemetry,
                lane_lora_info=lane_lora_info,
                is_tag_dialect=is_tag_dialect_global,
                segmented_slot_masks=segmented_slot_masks,
            )
            detailer_counts[pass_key] += p_cnt
    return canvas


def publish_detailer_telemetry_and_defaults(
    node,
    *,
    lane,
    unique_id,
    effective_telemetry,
    executed_face_prompts,
    compiled_positive,
    neg_str,
    face_enabled,
    yolo_model,
    parsed_salon_cfg,
    dit_ctx,
    max_faces,
    face_order,
    guide_size,
    bbox_crop_factor,
    bbox_dilation,
    feather,
    denoise_scalar,
    steps_int,
    cfg_scalar,
    sampler_name,
    scheduler,
    dit_head_refiner_skipped_double_cook,
    dit_head_refiner_ran_here,
    dit_head_refiner_count,
    extremity_cfg,
    detailer_counts,
    detailer_loras,
    effective_denoise=None,
    wide_step_up_applied=False,
    wide_step_up_reason="",
    bus_backend=None,
    update_bus_lane_fn=None,
    prompt_server=None,
    save_defaults_fn=None,
    clear_override_fn=None,
    save_override_fn=None,
    save_memory_fn=None,
):
    """Publishes Catfishin' telemetry to SSG_BACKEND_BUS, syncs status to PromptServer, and persists defaults/overrides/memory."""
    _bus = SSG_BACKEND_BUS if bus_backend is None else bus_backend
    _update_bus_lane = update_bus_lane if update_bus_lane_fn is None else update_bus_lane_fn
    _prompt_server = PromptServer if prompt_server is None else prompt_server
    _save_defaults = save_module_defaults if save_defaults_fn is None else save_defaults_fn
    _clear_override = clear_weight_override if clear_override_fn is None else clear_override_fn
    _save_override = save_weight_override if save_override_fn is None else save_override_fn
    _save_memory = save_catfishin_memory if save_memory_fn is None else save_memory_fn
    # ── 8. PUBLISH LIVE TELEMETRY TO HIGHWAY ──
    outbound_telemetry = effective_telemetry.copy() if isinstance(effective_telemetry, dict) else {}
    compiled_face_summary = compiled_positive
    if executed_face_prompts:
        if len(executed_face_prompts) == 1:
            compiled_face_summary = executed_face_prompts[0]
        else:
            compiled_face_summary = " | ".join(
                f"[Face {idx + 1}] {fp}" for idx, fp in enumerate(executed_face_prompts)
            )

    resolved_face_summary, _ = node.resolve_detector_model(
        "face",
        yolo_model,
        arch_key=dit_ctx.get("family_key", ""),
        model_name=dit_ctx.get("model_name", ""),
        auto_arch_route=bool(parsed_salon_cfg.get("face_auto_arch_route", False)) or (str(yolo_model or "").strip().upper() == "AUTO"),
    )
    reported_denoise = float(effective_denoise) if effective_denoise is not None else float(denoise_scalar)
    detailer_summary = {
        "enabled": True,
        "face_enabled": bool(face_enabled),
        "detector": str(yolo_model),
        "resolved_detector": str(resolved_face_summary or yolo_model),
        "max_faces": int(max_faces),
        "face_order": str(face_order),
        "guide_size": int(guide_size),
        "bbox_crop_factor": float(bbox_crop_factor),
        "bbox_dilation": int(bbox_dilation),
        "feather": int(feather),
        "denoise": reported_denoise,
        "base_denoise": float(denoise_scalar),
        "effective_denoise": reported_denoise,
        "face_denoise_wide_applied": bool(wide_step_up_applied),
        "face_denoise_wide_reason": str(wide_step_up_reason or ""),
        "steps": int(steps_int),
        "cfg": float(cfg_scalar),
        "sampler_name": str(sampler_name),
        "scheduler": str(scheduler),
        "compiled_positive": compiled_face_summary,
        "compiled_negative": str(neg_str),
        "dit_head_refiner_skipped_double_cook": bool(dit_head_refiner_skipped_double_cook),
        "dit_head_refiner_ran_in_catfishin": bool(dit_head_refiner_ran_here),
        "dit_head_refiner_count": int(dit_head_refiner_count),
    }
    default_models = {
        "eyes": "AUTO",
        "hands": "AUTO",
        "feet": "AUTO",
        "hair": "AUTO",
        "clothing": "AUTO",
        "anatomy": "AUTO",
    }
    for pass_key in ("eyes", "hands", "feet", "hair", "clothing", "anatomy"):
        p_cfg = extremity_cfg.get(pass_key, {}) if isinstance(extremity_cfg, dict) else {}
        req_det = str(p_cfg.get("model", default_models[pass_key]))
        res_det, _ = node.resolve_detector_model(
            pass_key,
            req_det,
            arch_key=dit_ctx.get("family_key", ""),
            model_name=dit_ctx.get("model_name", ""),
            auto_arch_route=bool(p_cfg.get("auto_arch_route", False)) or (req_det.strip().upper() == "AUTO"),
        )
        detailer_summary[pass_key] = {
            "enabled": bool(p_cfg.get("enabled", True if pass_key == "eyes" else False)),
            "executed": detailer_counts[pass_key] > 0,
            "repaired_count": int(detailer_counts[pass_key]),
            "detector": req_det,
            "resolved_detector": str(res_det or req_det),
            "denoise": float(p_cfg.get("denoise", 0.42 if pass_key == "eyes" else 0.30)),
            "crop_factor": float(p_cfg.get("crop_factor", 1.9 if pass_key == "eyes" else 2.0)),
            "feather": int(p_cfg.get("feather", 5 if pass_key == "eyes" else 16))
        }
        if pass_key == "eyes":
            detailer_summary[pass_key]["eye_mode"] = str(p_cfg.get("eye_mode", "both"))

    outbound_telemetry["detailer_catfishin"] = detailer_summary

    _update_bus_lane(lane, "detailers", {
        "catfishin": outbound_telemetry["detailer_catfishin"]
    })

    active_passes = []
    if face_enabled and str(yolo_model or "").strip() not in ("", "None"):
        active_passes.append("FACE")
    for p_key, p_lbl in (
        ("eyes", "EYES"),
        ("hands", "HANDS"),
        ("feet", "FEET"),
        ("hair", "HAIR"),
        ("clothing", "CLOTHING"),
        ("anatomy", "ANATOMY"),
    ):
        p_info = detailer_summary.get(p_key, {})
        if isinstance(p_info, dict) and p_info.get("enabled", False):
            if p_key == "eyes" and str(p_info.get("eye_mode", "both")).lower() == "off":
                continue
            active_passes.append(p_lbl)

    try:
        _prompt_server.instance.send_sync("ssg_catfishin_status", {
            "node_id": str(unique_id) if unique_id is not None else None,
            "lane": int(lane),
            "bypassed": False,
            "enabled": True,
            "active_passes": active_passes,
            "detailer_lora_count": len(detailer_loras)
        })
    except Exception:
        pass

    # Silently save non-model-dependent Catfishin' detector & geometry defaults into module_defaults.json
    default_pass_knobs = {
        "eyes": {"model": "AUTO", "denoise": 0.42, "crop_factor": 1.9, "feather": 5, "min_drop_size": 12, "eye_mode": "both"},
        "hands": {"model": "AUTO", "denoise": 0.35, "crop_factor": 2.5, "feather": 20, "min_drop_size": 24},
        "feet": {"model": "AUTO", "denoise": 0.32, "crop_factor": 2.5, "feather": 20, "min_drop_size": 24},
        "hair": {"model": "AUTO", "denoise": 0.28, "crop_factor": 1.8, "feather": 16, "min_drop_size": 32},
        "clothing": {"model": "AUTO", "denoise": 0.28, "crop_factor": 1.5, "feather": 16, "min_drop_size": 32},
        "anatomy": {"model": "AUTO", "denoise": 0.30, "crop_factor": 2.0, "feather": 16, "min_drop_size": 24},
    }
    catfishin_detailer_defaults = {}
    for pass_key, p_def in default_pass_knobs.items():
        p_cfg = extremity_cfg.get(pass_key, {}) if isinstance(extremity_cfg, dict) else {}
        entry = {
            "model": str(p_cfg.get("model", p_def["model"])),
            "model_explicit": bool(p_cfg.get("model_explicit", False)),
            "auto_arch_route": bool(p_cfg.get("auto_arch_route", False)) or (str(p_cfg.get("model", p_def["model"])).strip().upper() == "AUTO"),
            "denoise": float(p_cfg.get("denoise", p_def["denoise"])),
            "crop_factor": float(p_cfg.get("crop_factor", p_def["crop_factor"])),
            "feather": int(p_cfg.get("feather", p_def["feather"])),
            "min_drop_size": int(p_cfg.get("min_drop_size", p_def["min_drop_size"])),
        }
        if pass_key == "eyes":
            entry["eye_mode"] = str(p_cfg.get("eye_mode", p_def["eye_mode"]))
        catfishin_detailer_defaults[pass_key] = entry
    if lane != 99:
        _save_defaults("catfishin", {
            "yolo_model": str(yolo_model),
            "face_model_explicit": bool(parsed_salon_cfg.get("face_model_explicit", False)),
            "face_auto_arch_route": bool(parsed_salon_cfg.get("face_auto_arch_route", False)) or (str(yolo_model).strip().upper() == "AUTO"),
            "max_faces": int(max_faces),
            "face_order": str(face_order),
            "guide_size": int(guide_size),
            "bbox_crop_factor": float(bbox_crop_factor),
            "bbox_dilation": int(bbox_dilation),
            "feather": int(feather),
            "detailers": catfishin_detailer_defaults,
        })
        # Persist explicit manual overrides/downgrades per slot cleanly
        if bool(parsed_salon_cfg.get("face_model_explicit", False)):
            _face_req = str(yolo_model or "").strip()
            if not _face_req or _face_req.upper() == "AUTO":
                _clear_override("catfishin", "face")
            elif _face_req.lower() != "none":
                _save_override("catfishin", "face", _face_req)
        for pass_key, entry in catfishin_detailer_defaults.items():
            if entry.get("model_explicit"):
                _ov_slot = normalize_slot_key(pass_key)
                _ov_req = str(entry.get("model") or "").strip()
                if not _ov_req or _ov_req.upper() == "AUTO":
                    _clear_override("catfishin", _ov_slot)
                elif _ov_req.lower() != "none":
                    _save_override("catfishin", _ov_slot, _ov_req)

        # Silently save learned per-model Catfishin' solver settings into model_pairings.json
        bus_model_info = _bus.get(lane, {}).get("model", {})
        active_model_name = bus_model_info.get("model_name", "") if isinstance(bus_model_info, dict) else ""
        if active_model_name and active_model_name != "None":
            _save_memory(active_model_name, {
                "steps": int(steps_int),
                "cfg": float(cfg_scalar),
                "denoise": float(denoise_scalar),
                "sampler_name": str(sampler_name),
                "scheduler": str(scheduler)
            })
    return detailer_summary
