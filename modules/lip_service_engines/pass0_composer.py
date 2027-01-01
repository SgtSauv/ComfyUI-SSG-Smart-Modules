# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/pass0_composer.py
# Status: Pass 0 Global Prompt Composition, NSFW Matte Skin Rule,
#         Structural Negative Conditioning, Sandpaper Normalization,
#         and Ideogram 4 / NewBie XML Dialect Formatting Helpers.
# ==========================================================================

import re

from ssg_prompt_core import (
    format_pony_tags,
    sanitize_prompt_tokens,
)
from .dialect_formatters import (
    _build_compact_cast_count_tag,
    _build_concise_pass0_positional_layout,
    _flatten_theme_skin_corpus,
    _format_ideogram4_json_prompt,
    _format_newbie_xml_prompt,
    _is_newbie_xml_formatted,
    _is_valid_json_object_str,
    _merge_default_negative_parts,
    _quarantine_multi_cast_dna_negatives,
    _resolve_phallus_placeholder,
    _sandpaper_global_prompts,
    _should_inject_nsfw_matte_skin,
    _strip_lora_and_boilerplate,
    _strip_ratio_tags,
    _strip_tall_box_crop_framing,
    _strip_zone_specific_prop_lighting_phrases,
)


def compose_pass0_and_global_prompts(
    *,
    boxes,
    is_distant_cast_scenic,
    all_regional_loras,
    all_regional_lora_terms,
    auto_quality,
    is_booru_mode,
    is_pony_mode,
    supports_weights,
    pos_pills_raw,
    lora_tokens_by_box,
    raw_user_positive,
    global_stage_prompt,
    box_tokens,
    regional_style_parts,
    is_dit_arch,
    box_gender_assignments,
    pass0_regional_prompts,
    manifest,
    is_interactive_duo,
    bridge_tag_by_box,
    phallus_tok,
    cast_pairing,
    global_strapon_active,
    _strapon_tok,
    global_futa_with_female,
    content_rating,
    rolled_theme,
    rolled_env_text,
    rolled_light_text,
    selected_scenario,
    compiled_regional_report,
):
    """Compose Pass 0 global positive prompt, clean global style, and regional style."""
    global_base_parts = []
    if auto_quality and is_booru_mode and pos_pills_raw:
        global_base_parts.append(", ".join(pos_pills_raw))

    has_tall_fullbody_box = False
    if len(boxes) >= 2:
        for _bx in boxes:
            _coords = _bx.get("coords")
            if isinstance(_coords, (list, tuple)) and len(_coords) >= 4:
                try:
                    if (float(_coords[3]) - float(_coords[1])) >= 0.70:
                        has_tall_fullbody_box = True
                        break
                except (TypeError, ValueError):
                    pass

    def _sanitize_global_part(raw_text):
        if not raw_text or not str(raw_text).strip():
            return ""
        cleaned_ratio = _strip_ratio_tags(str(raw_text).strip())
        if not cleaned_ratio:
            return ""
        if boxes or is_distant_cast_scenic:
            cleaned_ratio = _strip_lora_and_boilerplate(
                cleaned_ratio,
                lora_payload=all_regional_loras,
                extra_strip_terms=all_regional_lora_terms
            )
        if (len(boxes) >= 2 or has_tall_fullbody_box) and cleaned_ratio:
            cleaned_ratio = _strip_tall_box_crop_framing(cleaned_ratio)
        return cleaned_ratio

    if lora_tokens_by_box[0]:
        _g_lora_txt = _sanitize_global_part(", ".join(lora_tokens_by_box[0]))
        if _g_lora_txt:
            global_base_parts.append(_g_lora_txt)

    if raw_user_positive.strip():
        _g_user_txt = _sanitize_global_part(raw_user_positive.strip())
        if _g_user_txt:
            global_base_parts.append(_g_user_txt)

    if global_stage_prompt and not global_stage_prompt.startswith("vcard_"):
        _g_stage_txt = _sanitize_global_part(global_stage_prompt)
        if _g_stage_txt:
            global_base_parts.append(_g_stage_txt)

    if box_tokens[0]:
        _g_box0_txt = _sanitize_global_part(", ".join(box_tokens[0]))
        if _g_box0_txt:
            global_base_parts.append(_g_box0_txt)

    # Clean global environment/style for Pass 0 Global Box 0 and Seam Polish (ZERO regional character text)
    clean_global_style = sanitize_prompt_tokens(
        global_base_parts,
        remove_weights=(not supports_weights),
        deduplicate_optics=True,
    )
    if is_pony_mode:
        clean_global_style = format_pony_tags(clean_global_style, prepend_baseline=(pos_pills_raw if auto_quality else None))

    # Character-safe regional style (medium + lighting + quality only; ZERO room environments or wide-angle camera tags)
    reg_style_seed = []
    if auto_quality and is_booru_mode and pos_pills_raw:
        reg_style_seed.append(", ".join(pos_pills_raw))
    reg_style_seed.extend(regional_style_parts)
    regional_style_prompt = sanitize_prompt_tokens(
        reg_style_seed,
        remove_weights=(not supports_weights),
        deduplicate_optics=True,
    )
    if is_pony_mode:
        regional_style_prompt = format_pony_tags(regional_style_prompt, prepend_baseline=(pos_pills_raw if auto_quality else None))

    # Architecture-aware Pass 0 Global Prompt Composition:
    # - Multi-cast DiTs (len(boxes) >= 2, is_dit_arch): keep a concise left-to-right positional
    #   stunt-double layout summary + isolated_global_style so single-pass DiT models receive
    #   clear left-to-right subject placement.
    # - Multi-cast classic UNets (len(boxes) >= 2, not is_dit_arch): hold_my_beer.py's
    #   _compose_spatial_conditioning() already injects each box's pass0_regional_prompts[box_id]
    #   inside its spatial attention mask (GLOBAL_ENV_BLEED_FLOOR = 0.10), so Global Box 0 carries
    #   only _build_compact_cast_count_tag() (e.g., 2girls, 3girls) + isolated_global_style.
    # - Solo (len(boxes) == 1): keep clean_global_style without duplicating 1girl/1boy when
    #   pass0_regional_prompts already carries the solo subject placeholder.
    if len(boxes) >= 2:
        isolated_global_style = _strip_zone_specific_prop_lighting_phrases(clean_global_style) or clean_global_style
        if is_dit_arch:
            concise_layout = _build_concise_pass0_positional_layout(
                boxes,
                box_gender_assignments,
                pass0_regional_prompts=pass0_regional_prompts,
                raw_user_prompt=raw_user_positive,
                global_stage_prompt=str(manifest.get("global_prompt", "")),
                is_booru=is_booru_mode,
                interactive_duo=(is_interactive_duo and len(boxes) == 2),
                bridge_tag_by_box=bridge_tag_by_box,
                phallus_replacement=phallus_tok,
                cast_pairing=cast_pairing,
                strapon_active=global_strapon_active,
            )
            if concise_layout:
                pass0_global_parts = [concise_layout, isolated_global_style] if isolated_global_style else [concise_layout]
                compiled_global_positive = sanitize_prompt_tokens(pass0_global_parts, remove_weights=(not supports_weights))
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
            else:
                compiled_global_positive = isolated_global_style
        else:
            compact_cast_tag = _build_compact_cast_count_tag(
                boxes,
                box_gender_assignments,
                raw_user_prompt=raw_user_positive,
                global_stage_prompt=str(manifest.get("global_prompt", "")),
                is_booru=is_booru_mode,
                cast_pairing=cast_pairing,
                strapon_active=global_strapon_active,
            )
            if compact_cast_tag:
                unet_pos_parts = [compact_cast_tag, isolated_global_style] if isolated_global_style else [compact_cast_tag]
                compiled_global_positive = sanitize_prompt_tokens(unet_pos_parts, remove_weights=(not supports_weights))
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
            else:
                compiled_global_positive = isolated_global_style
    elif len(boxes) == 1:
        has_solo_regional = any(str(v or "").strip() for v in (pass0_regional_prompts or {}).values())
        if has_solo_regional:
            compiled_global_positive = clean_global_style
        else:
            compact_cast_tag = _build_compact_cast_count_tag(
                boxes,
                box_gender_assignments,
                raw_user_prompt=raw_user_positive,
                global_stage_prompt=str(manifest.get("global_prompt", "")),
                is_booru=is_booru_mode,
            )
            if compact_cast_tag:
                solo_pos_parts = [compact_cast_tag, clean_global_style] if clean_global_style else [compact_cast_tag]
                compiled_global_positive = sanitize_prompt_tokens(solo_pos_parts, remove_weights=(not supports_weights))
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(compiled_global_positive, prepend_baseline=(pos_pills_raw if auto_quality else None))
            else:
                compiled_global_positive = clean_global_style
    else:
        compiled_global_positive = clean_global_style

    solo_bridge_tok = bridge_tag_by_box.get(0, "")
    if len(boxes) == 0 and solo_bridge_tok:
        if solo_bridge_tok.lower() not in (compiled_global_positive or "").lower():
            compiled_global_positive = sanitize_prompt_tokens(
                [compiled_global_positive, solo_bridge_tok],
                remove_weights=(not supports_weights),
            )
            if is_pony_mode:
                compiled_global_positive = format_pony_tags(
                    compiled_global_positive,
                    prepend_baseline=(pos_pills_raw if auto_quality else None),
                )
    if str(cast_pairing or "").strip() == "Yuri" and len(boxes) >= 2:
        _yuri_head_needed = []
        _cur_global_low = (compiled_global_positive or "").lower()
        if is_booru_mode:
            _girls_tok = f"{len(boxes)}girls"
            if _girls_tok not in _cur_global_low:
                _yuri_head_needed.append(_girls_tok)
            if not re.search(r"\byuri\b", _cur_global_low):
                _yuri_head_needed.append("yuri")
        else:
            _num_w = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(len(boxes), str(len(boxes)))
            _women_tok = f"{_num_w} women"
            if _women_tok not in _cur_global_low:
                _yuri_head_needed.append(_women_tok)
            if not re.search(r"\b(?:lesbian|yuri)\b", _cur_global_low):
                _yuri_head_needed.append("lesbian couple" if len(boxes) == 2 else "lesbian group")
        if _yuri_head_needed:
            compiled_global_positive = sanitize_prompt_tokens(
                _yuri_head_needed + [compiled_global_positive],
                remove_weights=(not supports_weights),
            )
            if is_pony_mode:
                compiled_global_positive = format_pony_tags(
                    compiled_global_positive,
                    prepend_baseline=(pos_pills_raw if auto_quality else None),
                )
    if global_strapon_active:
        if _strapon_tok.lower() not in (compiled_global_positive or "").lower():
            compiled_global_positive = sanitize_prompt_tokens(
                [compiled_global_positive, _strapon_tok],
                remove_weights=(not supports_weights),
            )
            if is_pony_mode:
                compiled_global_positive = format_pony_tags(
                    compiled_global_positive,
                    prepend_baseline=(pos_pills_raw if auto_quality else None),
                )
    if global_futa_with_female and is_booru_mode:
        if "futa with female" not in (compiled_global_positive or "").lower():
            compiled_global_positive = sanitize_prompt_tokens(
                ["futa with female", compiled_global_positive],
                remove_weights=(not supports_weights),
            )
            if is_pony_mode:
                compiled_global_positive = format_pony_tags(
                    compiled_global_positive,
                    prepend_baseline=(pos_pills_raw if auto_quality else None),
                )
    compiled_global_positive = _resolve_phallus_placeholder(compiled_global_positive, phallus_tok)
    clean_global_style = _resolve_phallus_placeholder(clean_global_style, phallus_tok)

    # Default Matte / Dry Skin Rule on NSFW Prompts (skipped on SFW or wet/sweat/oil/fluid scenes)
    _rating_norm_skin = str(content_rating or "SFW Only").strip().lower()
    _is_nsfw_skin_run = bool(
        _rating_norm_skin in ("nsfw", "nsfw only")
        or (
            isinstance(rolled_theme, dict)
            and bool(
                rolled_theme.get("_is_nsfw", False)
                or str(rolled_theme.get("rating", "")).upper() in ("NSFW", "EXPLICIT", "18+")
            )
        )
    )
    if _is_nsfw_skin_run:
        _skin_corpus_parts = [
            compiled_global_positive,
            clean_global_style,
            raw_user_positive,
            global_stage_prompt,
            rolled_env_text,
            rolled_light_text,
        ]
        if selected_scenario is not None:
            _skin_corpus_parts.extend(_flatten_theme_skin_corpus(selected_scenario))
        for _bx_txt in compiled_regional_report.values():
            if _bx_txt:
                _skin_corpus_parts.append(str(_bx_txt))
        for _bt_list in box_tokens.values():
            if _bt_list:
                _skin_corpus_parts.extend(str(x) for x in _bt_list if x)
        _combined_skin_corpus = ", ".join(p for p in _skin_corpus_parts if p)
        if _should_inject_nsfw_matte_skin(True, _combined_skin_corpus, active_theme=rolled_theme):
            _matte_skin_tok = "dry skin, matte skin" if is_booru_mode else "dry skin, natural matte skin texture"
            if not re.search(r"\b(?:dry\s+skin|matte\s+skin)\b", compiled_global_positive or "", re.IGNORECASE):
                compiled_global_positive = sanitize_prompt_tokens(
                    [compiled_global_positive, _matte_skin_tok],
                    remove_weights=(not supports_weights),
                    deduplicate_optics=True,
                )
                if is_pony_mode:
                    compiled_global_positive = format_pony_tags(
                        compiled_global_positive,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )
            if not re.search(r"\b(?:dry\s+skin|matte\s+skin)\b", clean_global_style or "", re.IGNORECASE):
                clean_global_style = sanitize_prompt_tokens(
                    [clean_global_style, _matte_skin_tok],
                    remove_weights=(not supports_weights),
                    deduplicate_optics=True,
                )
                if is_pony_mode:
                    clean_global_style = format_pony_tags(
                        clean_global_style,
                        prepend_baseline=(pos_pills_raw if auto_quality else None),
                    )


    return compiled_global_positive, clean_global_style, regional_style_prompt


def compose_global_negative_and_dialect_prompts(
    *,
    compiled_global_positive,
    clean_global_style,
    regional_style_prompt,
    raw_user_negative,
    auto_quality,
    current_payload,
    parsed_config,
    effective_cond_mode,
    quality_pills,
    model_spec,
    dna_neg_tokens,
    boxes,
    supports_weights,
    compiled_regional_report,
    family_key,
    unified_slots,
    pass0_regional_prompts,
    chosen_mid,
    rolled_env_text,
    rolled_light_text,
    rolled_vantage_label,
    rolled_lens_label,
):
    """Build structural negative prompt, apply sandpaper pass, and format Ideogram 4 / NewBie XML."""
    neg_parts = [raw_user_negative.strip()] if raw_user_negative.strip() else []
    _suppress_default_neg = bool(
        (not auto_quality)
        or current_payload.get("disable_default_negative")
        or current_payload.get("suppress_default_negative")
        or parsed_config.get("disable_default_negative")
        or parsed_config.get("suppress_default_negative")
        or (current_payload.get("use_default_negative") is False)
        or (parsed_config.get("use_default_negative") is False)
    )
    if effective_cond_mode == "DUAL" and not _suppress_default_neg:
        neg_pills_raw = [
            str(p).strip()
            for p in (quality_pills.get("neg", []) if isinstance(quality_pills, dict) else [])
            if p and not str(p).startswith("vcard_")
        ]
        if neg_pills_raw:
            neg_parts = _merge_default_negative_parts(
                neg_parts,
                ", ".join(neg_pills_raw),
                effective_cond_mode=effective_cond_mode,
                suppress_default_negative=False,
            )
        matrix_default_neg = str(getattr(model_spec, "default_negative", "") or "").strip()
        if matrix_default_neg:
            neg_parts = _merge_default_negative_parts(
                neg_parts,
                matrix_default_neg,
                effective_cond_mode=effective_cond_mode,
                suppress_default_negative=False,
            )
    if dna_neg_tokens:
        if len(boxes) > 1:
            neg_parts.extend(_quarantine_multi_cast_dna_negatives(dna_neg_tokens))
        else:
            neg_parts.extend(dna_neg_tokens)
    if len(boxes) >= 3:
        neg_parts.append("extra people, extra characters, extra bodies, crowd, duplicate person, extra limbs, extra arms, extra legs")
    if effective_cond_mode == "DUAL" and not re.search(
        r"\b(camera|camcorder|photographer|recording)",
        compiled_global_positive or "",
        re.IGNORECASE,
    ):
        neg_parts.append("camera, camcorder, viewfinder, REC, recording overlay, timestamp")
    compiled_global_negative = sanitize_prompt_tokens(neg_parts, remove_weights=(not supports_weights)) if effective_cond_mode == "DUAL" else ""

    # Final global "sandpaper" normalization pass (leaves individual Regional Boxes intact)
    _regional_pos_list = [
        str(v) for v in (compiled_regional_report or {}).values()
        if isinstance(v, str) and v.strip()
    ]
    compiled_global_positive, compiled_global_negative = _sandpaper_global_prompts(
        global_positive=compiled_global_positive,
        global_negative=compiled_global_negative,
        regional_positives=_regional_pos_list,
        cast_count=max(len(boxes), 1),
        family_key=family_key,
    )
    if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
        unified_slots["slot_0"]["prompt"] = compiled_global_positive

    if str(family_key or "").strip().lower() in ("ideogram4", "ideogram46") and not _is_valid_json_object_str(compiled_global_positive):
        compiled_global_positive = _format_ideogram4_json_prompt(
            compiled_global_positive=compiled_global_positive,
            clean_global_style=clean_global_style,
            regional_style_prompt=regional_style_prompt,
            boxes=boxes,
            pass0_regional_prompts=pass0_regional_prompts,
            compiled_regional_report=compiled_regional_report,
            chosen_medium=chosen_mid or "",
            env_text=rolled_env_text,
            lighting_text=rolled_light_text,
            lens_text=rolled_lens_label,
        )
        if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
            unified_slots["slot_0"]["prompt"] = compiled_global_positive
    elif str(family_key or "").strip().lower() == "newbie_image" and not _is_newbie_xml_formatted(compiled_global_positive):
        compiled_global_positive = _format_newbie_xml_prompt(
            compiled_global_positive=compiled_global_positive,
            clean_global_style=clean_global_style,
            regional_style_prompt=regional_style_prompt,
            boxes=boxes,
            pass0_regional_prompts=pass0_regional_prompts,
            compiled_regional_report=compiled_regional_report,
            env_text=rolled_env_text,
            lighting_text=rolled_light_text,
            vantage_text=rolled_vantage_label,
            lens_text=rolled_lens_label,
        )
        if "slot_0" in unified_slots and isinstance(unified_slots["slot_0"], dict):
            unified_slots["slot_0"]["prompt"] = compiled_global_positive


    return compiled_global_positive, compiled_global_negative
