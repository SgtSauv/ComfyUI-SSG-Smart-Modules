# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/mugshot_engine.py
# Status: Mugshot Edit, Combined Multi-Step Edit & Subject Removal Planner.
# ==========================================================================

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


_POSE_MATCH_RE = re.compile(
    r"\b(?:match\s+(?:this|the)\s+pose|pose\s+extract|copy\s+pose)\b",
    re.IGNORECASE,
)

_QUESTION_LEAD_RE = re.compile(
    r"^\s*(?:why|how|what|when|where|which|who|should|would|could|does|do|is|are|explain|tell\s+me)\b",
    re.IGNORECASE,
)

_REMOVE_SUBJECT_RE = re.compile(
    r"\b(?:"
    r"(?:remove|erase|delete|get\s+rid\s+of|edit\s+out|cut\s+out|take\s+out)\s+(?:the\s+)?(?:(?:left|right|other|extra|background|one)\s+)?(?:person|people|guy|man|woman|girl|boy|figure|subject|character|stranger|crowd|someone|photobomber|object|thing)\b"
    r"|take\s+(?:the\s+)?(?:person|guy|man|woman|girl|boy|figure|subject|character|stranger)\b[^.?!]*\bout\b"
    r")",
    re.IGNORECASE,
)

_DIRECTION_RE = re.compile(
    r"\b(?:on\s+the\s+(left|right)|in\s+the\s+(center|middle|background|foreground|back|front)|"
    r"(left|right)[\s-]*(?:hand\s+)?side|far\s+(left|right))\b",
    re.IGNORECASE,
)

_OUTFIT_EDIT_RE = re.compile(
    r"\b(?:(?:change|swap|replace|switch|update|edit)\s+(?:the\s+|their\s+|her\s+|his\s+)?(?:outfit|clothes|clothing|attire|wardrobe|dress|costume)"
    r"|new\s+(?:outfit|clothes|wardrobe))\b",
    re.IGNORECASE,
)

_BG_EDIT_RE = re.compile(
    r"\b(?:(?:change|swap|replace|switch|update|edit)\s+(?:the\s+)?(?:background|backdrop|scene|setting|environment|location)"
    r"|(?:put|place|move|drop)\s+(?:them|her|him|the\s+(?:character|subject|person))\s+(?:in|into)\s+(?:a\s+|an\s+|the\s+)?\w+"
    r"|new\s+(?:background|backdrop|scene|environment))\b",
    re.IGNORECASE,
)

_EXTRACT_SUBJECT_RE = re.compile(
    r"\b(?:take\s+(?:the\s+)?(?:character|person|subject|girl|boy|man|woman|them|her|him)\s+out\s+of\s+(?:this|the)\s+(?:photo|image|pic|picture|shot)"
    r"|(?:extract|cut\s+out)\s+(?:the\s+)?(?:character|person|subject)"
    r"|cut\s+(?:the\s+)?(?:character|person|subject)\s+out)\b",
    re.IGNORECASE,
)

_MUGSHOT_DIRECT_RE = re.compile(r"\b(?:mugshot|keep\s+(?:the\s+)?face)\b", re.IGNORECASE)


def matches_mugshot_intent(low: str) -> bool:
    """Lightweight intent helper for direct Mugshot routing (defers casual questions to LLM)."""
    text = str(low or "").strip()
    if not text or (text.endswith("?") and _QUESTION_LEAD_RE.match(text)):
        return False
    return bool(
        _MUGSHOT_DIRECT_RE.search(text)
        or _POSE_MATCH_RE.search(text)
        or _REMOVE_SUBJECT_RE.search(text)
        or _OUTFIT_EDIT_RE.search(text)
        or _BG_EDIT_RE.search(text)
    )


def _extract_removal_details(cmd: str, low: str) -> Tuple[str, str, str]:
    """Extracts (target_hint, direction_hint, clean_bg_prompt) for subject removal."""
    m_dir = _DIRECTION_RE.search(low)
    direction = ""
    if m_dir:
        for grp in m_dir.groups():
            if grp:
                direction = grp.strip().lower()
                break

    m_target = re.search(
        r"\b(?:remove|erase|delete|get\s+rid\s+of|edit\s+out|cut\s+out|take\s+out|take)\s+"
        r"(?:the\s+)?((?:person|people|guy|man|woman|girl|boy|figure|subject|character|stranger|photobomber|object|thing)"
        r"(?:\s+(?:on|in|at|from|near)\s+[^,.;!?]+?)?)"
        r"(?:\s+out\b|\s+from\s+(?:the\s+)?(?:photo|image|pic|picture|shot|frame)\b|[,.!?]|$)",
        cmd,
        flags=re.IGNORECASE,
    )
    target_hint = m_target.group(1).strip(" ,.!?'\"") if m_target else ""
    if not target_hint:
        target_hint = f"subject ({direction})" if direction else "target subject"

    m_fill = re.search(
        r"\b(?:replace\s+with|fill\s+with|leaving)\s+(.+)$",
        cmd,
        flags=re.IGNORECASE,
    )
    if m_fill:
        fill_prompt = m_fill.group(1).strip(" .!?'\"")
    else:
        fill_prompt = (
            "clean seamless natural background fill matching surrounding environment, "
            "consistent lighting and perspective, no residual person or artifacts"
        )
    return target_hint, direction, fill_prompt


def _extract_combined_edit_prompts(cmd: str) -> Tuple[str, str]:
    """Extracts (outfit_prompt, background_prompt) from a combined multi-step Mugshot command."""
    outfit_prompt = ""
    bg_prompt = ""

    m_outfit = re.search(
        r"\b(?:change|swap|replace|switch|update)\s+(?:the\s+|their\s+|her\s+|his\s+)?(?:outfit|clothes|clothing|attire|wardrobe|dress|costume)\s*"
        r"(?:to|into|with)?\s*([^,.;!?]+?)"
        r"(?=\s*(?:,|and\s+(?:put|place|move|change|swap|replace)|(?:put|place|move)\s+(?:them|her|him|character|subject)?\s*(?:in|into)|$))",
        cmd,
        flags=re.IGNORECASE,
    )
    if m_outfit:
        cand = m_outfit.group(1).strip(" ,.!?'\"")
        if cand and not re.match(r"^(?:and|put|place|in|into|background|scene)\b", cand, flags=re.IGNORECASE):
            outfit_prompt = cand

    m_bg = re.search(
        r"\b(?:(?:change|swap|replace|switch|update)\s+(?:the\s+)?(?:background|backdrop|scene|setting|environment)\s*(?:to|into|with)?|"
        r"(?:put|place|move|drop|set)\s+(?:them|her|him|the\s+(?:character|subject|person)|it)?\s*(?:in|into|onto|on))\s+"
        r"(.+)$",
        cmd,
        flags=re.IGNORECASE,
    )
    if m_bg:
        cand = m_bg.group(1).strip(" ,.!?'\"")
        cand = re.sub(r"^(?:a\s+|an\s+|the\s+)?(?:new\s+)?(?:background|backdrop|scene)\s*(?:of|with|in)?\s*", "", cand, flags=re.IGNORECASE).strip(" ,.!?'\"")
        if cand:
            bg_prompt = cand

    return outfit_prompt, bg_prompt



def plan_mugshot_edit(
    cmd: str,
    low: str,
    cmd_id: str,
    lane: int,
    snap: Dict[str, Any],
    gctx: Dict[str, Any],
    gen_armed: bool,
    force_prompt: bool,
) -> Dict[str, Any]:
    """Plans Mugshot pose extraction, single-region inpaint, combined edits, subject removal, or Copycat face-lock."""
    actions: List[Dict[str, Any]] = []
    gen_protected = False

    # 1. Pose Match -> Puppeteer
    if _POSE_MATCH_RE.search(low):
        actions.extend([
            {"type": "set_module_bypass", "target": "SSGMugshot", "bypass": False},
            {"type": "configure_mugshot", "route_target": "puppeteer", "auto_segment_mode": "Person / Subject"},
            {"type": "set_module_bypass", "target": "SSGPuppeteer", "bypass": False},
            {"type": "configure_puppeteer", "source": "mugshot", "mode": "pose"},
            {"type": "set_module_bypass", "target": "SSGCopycat", "bypass": True},
        ])
        reply = "Routed Mugshot -> Puppeteer pose extraction and bypassed Copycat."
        return {
            "ok": True, "matched": True, "intent": "mugshot_edit", "sub_intent": "pose_match",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
            "banner": "MUGSHOT -> PUPPETEER POSE LOCK", "actions": actions, "reply": reply, "spoken_reply": reply,
        }

    # 2. Subject / Directional Removal (unless paired with subject-extraction + outfit/bg swap)
    wants_extract_and_edit = bool(_EXTRACT_SUBJECT_RE.search(low) and (_OUTFIT_EDIT_RE.search(low) or _BG_EDIT_RE.search(low)))
    if _REMOVE_SUBJECT_RE.search(low) and not wants_extract_and_edit:
        target_hint, direction_hint, fill_prompt = _extract_removal_details(cmd, low)
        actions.extend([
            {"type": "set_module_bypass", "target": "SSGMugshot", "bypass": False},
            {
                "type": "configure_mugshot",
                "route_target": "inpaint",
                "auto_segment_mode": "Person / Subject",
                "operation": "remove",
                "removal_target": target_hint,
                "direction": direction_hint,
            },
            {"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False},
            {"type": "configure_hold_my_beer", "mode": "ingest", "inpaint_edit": True},
        ])
        if gen_armed and not force_prompt:
            gen_protected = True
        else:
            actions.append({
                "type": "set_lip_prompt",
                "positive": fill_prompt,
                "mode": "replace",
                "force_overwrite": force_prompt,
            })
        dir_label = f" ({direction_hint})" if direction_hint else ""
        reply = (
            f"Armed Mugshot subject removal for '{target_hint}'{dir_label} "
            "(Person / Subject segment), locked Smart Vault, and handed off clean background-fill inpaint prompt."
        )
        if gen_protected:
            reply += " Lip Service Generator is ARMED so prompt rewrite was skipped (Hard Generator Protection)."
        banner_target = (direction_hint or target_hint or "SUBJECT")[:22].upper()
        return {
            "ok": True, "matched": True, "intent": "mugshot_edit", "sub_intent": "remove_subject",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
            "removal_target": target_hint, "direction": direction_hint,
            "banner": f"MUGSHOT REMOVE: {banner_target}", "actions": actions, "reply": reply, "spoken_reply": reply,
        }


    # 3. Combined Multi-Step Edit (Outfit + Background, optionally with Person/Subject extraction)
    has_outfit = bool(_OUTFIT_EDIT_RE.search(low))
    has_bg = bool(_BG_EDIT_RE.search(low))
    has_extract = bool(_EXTRACT_SUBJECT_RE.search(low))
    if (has_outfit and has_bg) or (has_extract and (has_outfit or has_bg)):
        outfit_prompt, bg_prompt = _extract_combined_edit_prompts(cmd)
        edit_steps: List[Dict[str, Any]] = []
        if has_extract:
            edit_steps.append({
                "step": len(edit_steps) + 1,
                "auto_segment_mode": "Person / Subject",
                "target": "subject_extraction",
                "prompt": "isolate primary subject cleanly from original photo",
            })
        if has_outfit:
            edit_steps.append({
                "step": len(edit_steps) + 1,
                "auto_segment_mode": "Outfit / Attire",
                "target": "outfit",
                "prompt": outfit_prompt or "new outfit / wardrobe change",
            })
        if has_bg:
            edit_steps.append({
                "step": len(edit_steps) + 1,
                "auto_segment_mode": "Background",
                "target": "background",
                "prompt": bg_prompt or "new background environment",
            })

        primary_seg = edit_steps[0]["auto_segment_mode"]
        secondary_seg = edit_steps[-1]["auto_segment_mode"] if len(edit_steps) > 1 else ""
        actions.extend([
            {"type": "set_module_bypass", "target": "SSGMugshot", "bypass": False},
            {
                "type": "configure_mugshot",
                "route_target": "inpaint",
                "auto_segment_mode": primary_seg,
                "secondary_segment_mode": secondary_seg,
                "operation": "combined_edit",
                "edit_steps": edit_steps,
            },
            {"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False},
            {"type": "configure_hold_my_beer", "mode": "ingest", "inpaint_edit": True},
        ])

        prompt_parts: List[str] = []
        if outfit_prompt:
            prompt_parts.append(f"wearing {outfit_prompt}")
        elif has_outfit:
            prompt_parts.append("new updated outfit")
        if bg_prompt:
            prompt_parts.append(f"in {bg_prompt}")
        elif has_bg:
            prompt_parts.append("new background scene")
        combined_prompt = ", ".join(prompt_parts).strip()

        if combined_prompt:
            if gen_armed and not force_prompt:
                gen_protected = True
            else:
                actions.append({
                    "type": "set_lip_prompt",
                    "positive": combined_prompt,
                    "mode": "append_or_replace",
                    "force_overwrite": force_prompt,
                })

        step_summary = " -> ".join(s["auto_segment_mode"] for s in edit_steps)
        reply = (
            f"Armed Mugshot combined edit ({step_summary}), locked Hold My Beer Smart Vault, "
            "and queued ordered segmentation + prompt handoff for both edits."
        )
        if combined_prompt and not gen_protected:
            reply += f" Prompt handoff: '{combined_prompt}'."
        elif gen_protected:
            reply += " Lip Service Generator is ARMED so prompt rewrite was skipped (Hard Generator Protection)."

        banner_parts = [
            "SUBJECT" if has_extract else "",
            "OUTFIT" if has_outfit else "",
            "BACKGROUND" if has_bg else "",
        ]
        banner_str = " + ".join(p for p in banner_parts if p)
        return {
            "ok": True, "matched": True, "intent": "mugshot_edit", "sub_intent": "combined_edit",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
            "edit_steps": edit_steps,
            "banner": f"MUGSHOT COMBINED EDIT: {banner_str}", "actions": actions, "reply": reply, "spoken_reply": reply,
        }


    # 4. Single-Region Inpaint Edit (Background-only or Outfit-only)
    is_bg_only = bool(re.search(r"\b(?:change\s+(?:the\s+)?background\s+only|background\s+only)\b", low) or (has_bg and not has_outfit))
    is_swap_outfit = bool(re.search(r"\b(?:swap\s+(?:the\s+)?outfit|change\s+outfit\s+only)\b", low) or (has_outfit and not has_bg))
    m_change = re.search(r"\b(?:change|swap|replace)\s+(?:the\s+|their\s+|her\s+|his\s+)?(?:outfit|clothes|clothing|pose|background|backdrop)?\s*(?:to|with|into)?\s*(.+)$", cmd, flags=re.IGNORECASE)
    edit_prompt = m_change.group(1).strip(" .!?'\"") if m_change else ""

    if is_bg_only or is_swap_outfit:
        seg_mode = "Background" if is_bg_only else "Outfit / Attire"
        actions.extend([
            {"type": "set_module_bypass", "target": "SSGMugshot", "bypass": False},
            {"type": "configure_mugshot", "route_target": "inpaint", "auto_segment_mode": seg_mode},
            {"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False},
            {"type": "configure_hold_my_beer", "mode": "ingest", "inpaint_edit": True},
        ])
        if edit_prompt:
            if gen_armed and not force_prompt:
                gen_protected = True
            else:
                actions.append({"type": "set_lip_prompt", "positive": edit_prompt, "mode": "append_or_replace", "force_overwrite": force_prompt})
        reply = f"Armed Mugshot ({seg_mode} segment), locked Hold My Beer Smart Vault, and configured edit/inpaint routing."
        if gen_protected:
            reply += " Lip Service Generator is ARMED so prompt rewrite was skipped (Hard Generator Protection)."
        return {
            "ok": True, "matched": True, "intent": "mugshot_edit", "sub_intent": "inpaint_edit",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
            "banner": f"MUGSHOT INPAINT: {seg_mode.upper()}", "actions": actions, "reply": reply, "spoken_reply": reply,
        }

    # 5. Default Face-Lock -> Copycat
    actions.extend([
        {"type": "set_module_bypass", "target": "SSGMugshot", "bypass": False},
        {"type": "configure_mugshot", "route_target": "copycat", "auto_segment_mode": "Face"},
        {"type": "set_module_bypass", "target": "SSGCopycat", "bypass": False},
        {"type": "configure_copycat", "face_lock": True, "slot_mode": "Face", "source": "mugshot"},
        {"type": "set_module_bypass", "target": "SSGPuppeteer", "bypass": True},
    ])
    if edit_prompt:
        if gen_armed and not force_prompt:
            gen_protected = True
        else:
            actions.append({"type": "set_lip_prompt", "positive": edit_prompt, "mode": "replace", "force_overwrite": force_prompt})
    reply = "Routed Mugshot -> Copycat face-lock and bypassed Puppeteer."
    if edit_prompt and not gen_protected:
        reply += f" Updated Lip Service prompt to: '{edit_prompt}'."
    elif gen_protected:
        reply += " Lip Service Generator is ARMED so prompt rewrite was blocked (Hard Generator Protection)."
    return {
        "ok": True, "matched": True, "intent": "mugshot_edit", "sub_intent": "face_lock",
        "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
        "banner": "MUGSHOT -> COPYCAT FACE LOCK", "actions": actions, "reply": reply, "spoken_reply": reply,
    }

