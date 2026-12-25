# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/pipeline_planner.py
# Status: Deterministic natural-language Pipeline Command Engine & planner.
# ==========================================================================

from __future__ import annotations

import os
import re
import time
from typing import Any, Dict, List, Optional

try:
    from ssg_prompt_core import SSG_BACKEND_BUS
except ImportError:
    from data.core.ssg_prompt_core import SSG_BACKEND_BUS

try:
    from ..assistant_asset_index import get_asset_index
except ImportError:
    try:
        from modules.assistant_asset_index import get_asset_index
    except ImportError:
        get_asset_index = None

from .assistant_helpers import (
    _clamp_pin,
    collect_expected_lora_triggers,
    resolve_model_family_key,
    sanitize_spoken_reply,
)
from .generator_engine import matches_generator_intent, plan_generator_command
from .mugshot_engine import matches_mugshot_intent, plan_mugshot_edit
from .pilot_tools import PilotToolExecutor
from .prompt_translator import PromptTranslator
from .ref_sheet_engine import (
    build_ref_sheet_execution_plan,
    check_copycat_readiness,
    matches_ref_sheet_intent,
    plan_ref_sheet,
)


def _get_assistant_supervisor():
    try:
        from ..smart_assistant import get_assistant_supervisor
    except ImportError:
        from modules.smart_assistant import get_assistant_supervisor
    return get_assistant_supervisor()


_EXPLICIT_GEN_OVERRIDE_RE = re.compile(
    r"\b(?:override\s+generator|overwrite\s+generator|replace\s+generator|force\s+(?:prompt|overwrite))\b",
    re.IGNORECASE,
)


class PipelineCommandEngine:
    """
    Deterministic natural-language intent parser & graph action planner across
    Mugshot, Router, Model Omnibus (x2), LoRA Toolbox (x2), Copycat, Puppeteer,
    Lip Service, Hold My Beer, Smart Vault, Catfishin', Spit Shine, and Money Shot (1/2/3).
    """

    @staticmethod
    def _build_cast_layout(cast_count: int) -> List[Dict[str, Any]]:
        n = max(1, min(6, int(cast_count)))
        if n == 1:
            return [{"id": 1, "anchor_xy": [0.50, 0.44], "coords": [0.22, 0.10, 0.78, 0.94], "depth_plane": "FG", "z_index": 1}]
        if n == 2:
            return [
                {"id": 1, "anchor_xy": [0.30, 0.44], "coords": [0.06, 0.10, 0.48, 0.94], "depth_plane": "FG", "z_index": 1},
                {"id": 2, "anchor_xy": [0.70, 0.44], "coords": [0.52, 0.10, 0.94, 0.94], "depth_plane": "MG", "z_index": 2},
            ]
        if n == 3:
            return [
                {"id": 1, "anchor_xy": [0.22, 0.46], "coords": [0.04, 0.12, 0.36, 0.94], "depth_plane": "FG", "z_index": 1},
                {"id": 2, "anchor_xy": [0.50, 0.42], "coords": [0.34, 0.10, 0.66, 0.92], "depth_plane": "MG", "z_index": 2},
                {"id": 3, "anchor_xy": [0.78, 0.44], "coords": [0.64, 0.12, 0.96, 0.94], "depth_plane": "BG", "z_index": 3},
            ]
        boxes: List[Dict[str, Any]] = []
        step = 0.68 / max(1, n - 1)
        planes = ["FG", "MG", "MG", "BG", "BG", "BG"]
        for i in range(n):
            cx = round(_clamp_pin(0.16 + i * step), 4)
            cy = round(_clamp_pin(0.42 + (0.04 if i % 2 == 0 else 0.0)), 4)
            half_w = max(0.11, min(0.18, 0.48 / n))
            x1, x2 = round(max(0.02, cx - half_w), 4), round(min(0.98, cx + half_w), 4)
            plane = planes[min(i, len(planes) - 1)]
            z_idx = 1 if plane == "FG" else (2 if plane == "MG" else 3)
            boxes.append({"id": i + 1, "anchor_xy": [cx, cy], "coords": [x1, 0.10, x2, 0.94], "depth_plane": plane, "z_index": z_idx})
        return boxes

    @classmethod
    def parse_and_plan(
        cls,
        command_text: str,
        lane: int = 1,
        bus_snap: Optional[Dict[str, Any]] = None,
        graph_context: Optional[Dict[str, Any]] = None,
        allow_prompt_overwrite: bool = False,
    ) -> Dict[str, Any]:
        cmd = str(command_text or "").strip()
        if not cmd:
            return {"ok": False, "matched": False, "intent": "none", "actions": [], "reply": "Empty command."}
        low = cmd.lower()
        snap = bus_snap or {}
        gctx = graph_context or {}
        gen_armed = bool(snap.get("generator_armed") or gctx.get("generator_armed"))
        force_prompt = bool(allow_prompt_overwrite or _EXPLICIT_GEN_OVERRIDE_RE.search(cmd))
        cmd_id = f"cmd_{int(time.time() * 1000)}"

        if re.match(
            r"^(?:show\s+|list\s+|open\s+|get\s+)?(?:the\s+)?(?:commands?|command\s+list|help|what\s+can\s+you\s+do)\s*[?!.]*$",
            low,
        ):
            cmd_guide = (
                "SSG SMART ASSISTANT — COMMAND LIST\n"
                "Instant Pipeline Commands (0 LLM tokens):\n"
                "• Shoot a ref set for <character> — Multi-angle character reference sheet\n"
                "• Using Mugshot, keep the face and change <details> — Face-locked Mugshot edit\n"
                "• Lock / Unlock Smart Vault [and re-run <details>] — Seed/latent vault lock\n"
                "• Start an A/B lane battle — Compare Router Lane 1 vs Lane 2\n"
                "• Set up a regional cast for <scene> — Multi-box regional cast layout\n"
                "• Switch pipeline to Fast Draft Mode / Full Finish Mode — Toggle detailers & upscalers\n"
                "• Translate prompt [to loaded model / Illustrious / Pony / Flux / SDXL]\n"
                "• Find lora / model <query> — Search indexed local LoRAs & checkpoints\n"
                "• Enter design mode / Switch to run mode — Swap Design (VRAM) vs Run (CPU) model\n"
                "• Refresh asset index — Delta-rescan local models & LoRAs\n"
                "• Queue / Generate / Run workflow / Stop queue — Trigger or interrupt renders\n"
                "\nCo-Pilot Natural Language (LLM + Tools):\n"
                "• Ask to update prompts, adjust Lip Service / Catfishin' chips, load LoRAs, and generate (VRAM auto-unloads & reloads)."
            )
            return {
                "ok": True, "matched": True, "intent": "command_list",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "COMMAND LIST", "actions": [],
                "reply": cmd_guide,
                "spoken_reply": "Here is the Smart Assistant command list.",
            }

        if re.search(r"\b(?:enter|switch\s+to|enable|use|activate)\s+design\s+mode\b|\bvram\s+mode\b", low):
            return {
                "ok": True, "matched": True, "intent": "assistant_mode", "sub_intent": "design",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "DESIGN MODE (VRAM)", "actions": [{"type": "set_assistant_mode", "mode": "design"}],
                "reply": "Switching Smart Assistant to Design Mode (GPU VRAM).",
                "spoken_reply": "Switching to Design Mode.",
            }
        if re.search(r"\b(?:enter|switch\s+to|return\s+to|use)\s+run\s+mode\b|\bunload\s+(?:design|vram|llm)\s*model\b|\bcpu\s+mode\b", low):
            return {
                "ok": True, "matched": True, "intent": "assistant_mode", "sub_intent": "run",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "RUN MODE (CPU / SMALL)", "actions": [{"type": "set_assistant_mode", "mode": "run"}],
                "reply": "Unloading Design model and switching to Run Mode (CPU/Small).",
                "spoken_reply": "Switched to Run Mode.",
            }
        if re.search(r"\b(?:refresh|rescan|rebuild|update)\s+(?:the\s+)?(?:asset\s+|model\s+|lora\s+)?index\b|\brescan\s+(?:models|loras|assets)\b", low):
            return {
                "ok": True, "matched": True, "intent": "refresh_index",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "REFRESHING ASSET INDEX...", "actions": [{"type": "refresh_asset_index"}],
                "reply": "Running incremental delta refresh on local asset index...",
                "spoken_reply": "Refreshing asset index.",
            }
        m_search = re.search(r"\b(?:search|find|lookup|look\s+up)\s+(?:my\s+)?(?:(lora|loras|checkpoint|checkpoints|model|models|diffusion|embedding|assets?)\s+)?(?:for\s+)?(.+)$", cmd, flags=re.IGNORECASE)
        if m_search and re.search(r"\b(?:lora|loras|checkpoint|checkpoints|model|models|asset|assets|embedding)\b", low):
            atype_raw = (m_search.group(1) or "all").strip().lower()
            q_txt = (m_search.group(2) or "").strip(" .!?'\"")
            t_res = PilotToolExecutor.execute_tool("search_assets", {"query": q_txt, "asset_type": atype_raw, "limit": 8}, lane=lane, graph_context=gctx)
            matches = t_res.get("matches") or []
            lines = [f"- {m['rel_path']} [{m['family']}]" + (f" · triggers: {', '.join(m['triggers'][:3])}" if m.get("triggers") else "") for m in matches[:6]]
            reply = f"Found {len(matches)} match(es) for '{q_txt}':\n" + ("\n".join(lines) if lines else "(No matching assets indexed. Try 'refresh index'.)")
            return {
                "ok": True, "matched": True, "intent": "search_assets", "command_id": cmd_id, "lane": int(lane),
                "generator_protected": False, "banner": f"ASSET SEARCH ({len(matches)} HITS)",
                "actions": [], "matches": matches, "reply": reply, "spoken_reply": f"Found {len(matches)} matching assets for {q_txt}.",
            }
        m_trans = re.search(
            r"\b(?:translate|rewrite|convert)\s+(?:the\s+)?(?:prompt\s+)?"
            r"(?:(?:to|for)\s+(?:the\s+)?(loaded\s+model|active\s+model|current\s+model|"
            r"illustrious|noobai|pony|flux|krea|chroma|sdxl|z[\s-]*image|qwen|sd3)\b)?[:\s-]*(.*)$",
            cmd,
            flags=re.IGNORECASE,
        )
        if m_trans and (m_trans.group(1) or "prompt" in low):
            raw_target = (m_trans.group(1) or "").strip().lower()
            bus_lane_dict = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
            if not raw_target or "model" in raw_target:
                target_fam = resolve_model_family_key(
                    raw_family=str(gctx.get("active_family") or snap.get("family_key") or ""),
                    model_hint=str(gctx.get("model_name") or snap.get("model_name") or ""),
                    dialect_hint=str(gctx.get("active_dialect") or snap.get("dialect") or ""),
                    bus_lane=bus_lane_dict,
                )
            else:
                target_fam = raw_target
            src_txt = (m_trans.group(2) or "").strip(" .\"'") or str(gctx.get("positive_prompt") or snap.get("positive_prompt") or "").strip()
            if not src_txt:
                ask_msg = f"No active prompt found to translate for {target_fam}. Say or type the prompt you want translated."
                return {
                    "ok": True, "matched": True, "intent": "translate_prompt", "command_id": cmd_id, "lane": int(lane),
                    "generator_protected": False, "banner": f"TRANSLATE -> {target_fam.upper()}",
                    "actions": [], "reply": ask_msg, "spoken_reply": sanitize_spoken_reply(ask_msg),
                }
            g_trigs, _ = collect_expected_lora_triggers(snap)
            tr = PromptTranslator.translate_or_expand(
                text=src_txt, family_key=target_fam, dialect=str(gctx.get("active_dialect") or snap.get("dialect") or ""),
                mode="translate", preserve_triggers=g_trigs, supervisor=_get_assistant_supervisor(), use_llm=False,
            )
            if tr.get("ok"):
                return {
                    "ok": True, "matched": True, "intent": "translate_prompt", "command_id": cmd_id, "lane": int(lane),
                    "generator_protected": False, "banner": f"TRANSLATED -> {tr['family_key'].upper()}",
                    "actions": [], "proposal": {"positive": tr["positive"], "negative": tr.get("negative", "")},
                    "translation": tr,
                    "reply": f"Translated for loaded model {tr['family_key']} ({tr['style']}):\n{tr['positive']}",
                    "spoken_reply": sanitize_spoken_reply(f"Translated your prompt for {tr['family_key']}."),
                }
        if matches_ref_sheet_intent(low):
            return cls._plan_ref_sheet(cmd, low, cmd_id, lane, snap, gctx, gen_armed, force_prompt)
        if matches_mugshot_intent(low):
            return cls._plan_mugshot_edit(cmd, low, cmd_id, lane, snap, gctx, gen_armed, force_prompt)
        if re.search(r"\b(?:smart\s*vault|vault|push\s+to\s+4k|re-?cook|freeze\s+(?:the\s+)?latent)\b", low):
            return cls._plan_smart_vault(cmd, low, cmd_id, lane, snap, gctx)
        if re.search(r"\b(?:a/?b\s*(?:test|battle|lane\s*battle|comparison|compare)|lane\s*1\s*(?:and|vs|&)\s*lane\s*2|both\s+lanes|(?:switch|flip|change)\s+(?:to\s+)?(?:router\s+)?(?:lane|bank|flux|illustrious|pony|sdxl|z[\s-]*image|qwen|sd3|chroma))\b", low):
            return cls._plan_router_lane(cmd, low, cmd_id, lane, snap, gctx, gen_armed, force_prompt)
        if re.search(
            r"\b(?:\d+\s*-?\s*cast|(?:two|three|four|five|six)\s*-?\s*(?:cast|characters?|people|subjects?|actors?|girls?|boys?)|"
            r"duo\s+(?:scene|cast|setup)|trio\s+(?:scene|cast|setup)|quad\s+(?:scene|cast|setup)|"
            r"regional\s+(?:scene|staging|cast|setup)|cast\s+(?:setup|scene|of\s+\d+|for\s+\d+)|using\s+loras?\s+#?\d+)\b",
            low,
        ):
            return cls._plan_regional_cast(cmd, low, cmd_id, lane, snap, gctx)
        if re.search(r"\b(?:fast\s+draft|draft\s+mode|quick\s+draft|full\s+finish|full\s+pipeline\s+mode|production\s+mode|all\s+money\s+shots)\b", low):
            return cls._plan_pipeline_mode(cmd, low, cmd_id, lane, gctx=gctx)
        if matches_generator_intent(low):
            return cls._plan_generator_command(cmd, low, cmd_id, lane, snap, gctx)

        try:
            from ..assistant_design_tools import translate_casual_intent
        except ImportError:
            from modules.assistant_design_tools import translate_casual_intent
        casual_plan = translate_casual_intent(
            cmd,
            lane=lane,
            bus_snap=snap,
            graph_context=gctx,
            supervisor=_get_assistant_supervisor(),
        )
        if isinstance(casual_plan, dict) and casual_plan.get("matched"):
            casual_plan.setdefault("command_id", cmd_id)
            casual_plan.setdefault("generator_protected", False)
            if casual_plan.get("intent") == "fix_it_proposal" and isinstance(casual_plan.get("proposal"), dict):
                casual_plan["next_pending"] = {
                    "kind": "pending_fix_it_bundle",
                    "lane": int(lane),
                    "bundle": casual_plan["proposal"],
                }
            return casual_plan

        return {"ok": True, "matched": False, "intent": "chat_fallback", "command_id": cmd_id, "actions": [], "reply": ""}

    @staticmethod
    def _extract_cast_count(cmd: str, low: str) -> int:
        word_map = {"solo": 1, "one": 1, "duo": 2, "two": 2, "trio": 3, "three": 3, "quad": 4, "four": 4, "quintet": 5, "five": 5, "six": 6}
        m_num = re.search(r"\b([1-6])\s*-?\s*(?:cast|characters?|people|subjects?|actors?|girls?|boys?)\b", low)
        if m_num:
            return int(m_num.group(1))
        m_of = re.search(r"\bcast\s+(?:of|for)\s+([1-6])\b", low)
        if m_of:
            return int(m_of.group(1))
        for w, n in word_map.items():
            if re.search(rf"\b{w}\b", low):
                return n
        m_bare = re.search(r"^\s*([1-6])\b", low)
        return int(m_bare.group(1)) if m_bare else 0

    @classmethod
    def resolve_pending_interaction(
        cls, pending: Dict[str, Any], command_text: str, lane: int = 1,
        bus_snap: Optional[Dict[str, Any]] = None, graph_context: Optional[Dict[str, Any]] = None,
        allow_prompt_overwrite: bool = False,
    ) -> Dict[str, Any]:
        cmd = str(command_text or "").strip()
        low = cmd.lower()
        cmd_id, kind = f"cmd_{int(time.time() * 1000)}", str(pending.get("kind") or "")
        snap, gctx = bus_snap or {}, graph_context or {}

        if re.search(r"^\s*(?:cancel|abort|never\s*mind|stop|forget\s+it|quit)\b", low):
            return {
                "ok": True, "matched": True, "intent": "cancel_pending", "command_id": cmd_id,
                "lane": int(lane), "generator_protected": False, "awaiting_followup": False,
                "expect_voice_reply": False, "clear_pending": True, "banner": "CANCELLED",
                "actions": [], "reply": "Cancelled.", "spoken_reply": "Cancelled.",
            }

        if kind == "pending_fix_it_bundle":
            is_no = bool(re.search(r"\b(?:no|nope|nah|skip|don't|dont|cancel|n)\b", low))
            is_yes = bool(re.search(r"\b(?:yes|yeah|yep|yup|sure|ok|okay|confirm|apply|fix\s+it|do\s+it|go\s+ahead|please|y)\b", low))
            if is_yes and not is_no:
                bundle = pending.get("bundle") if isinstance(pending.get("bundle"), dict) else {}
                acts = list(bundle.get("actions") or [])
                return {
                    "ok": True, "matched": True, "intent": "fix_it_apply", "command_id": cmd_id,
                    "lane": int(pending.get("lane") or lane), "generator_protected": False,
                    "awaiting_followup": False, "clear_pending": True,
                    "banner": f"APPLYING FIX ({len(acts)})",
                    "actions": acts,
                    "reply": f"Applying confirmed Fix-It Bundle: {bundle.get('summary') or 'done'}.",
                    "spoken_reply": "Applying the confirmed fix bundle.",
                }
            if is_no:
                return {
                    "ok": True, "matched": True, "intent": "cancel_pending", "command_id": cmd_id,
                    "lane": int(lane), "generator_protected": False, "awaiting_followup": False,
                    "clear_pending": True, "banner": "FIX CANCELLED", "actions": [],
                    "reply": "Fix-It Bundle cancelled — nothing changed.",
                    "spoken_reply": "Fix cancelled.",
                }

        if kind == "pending_copycat_test":
            is_no = bool(re.search(r"\b(?:no|nope|nah|skip|don't|dont|pass|cancel|n)\b", low))
            is_yes = bool(re.search(r"\b(?:yes|yeah|yep|yup|sure|ok|okay|do\s+it|run\s+it|run\s+the\s+test|test\s+it|go\s+ahead|affirmative|please|y)\b", low))
            if is_yes and not is_no:
                res = cls._build_copycat_test_render_plan(
                    cmd_id=cmd_id,
                    bus_lane=int(pending.get("bus_lane") or pending.get("lane") or lane or 1),
                    family_key=str(pending.get("family_key") or snap.get("family_key") or ""),
                    character_lora_name=str(pending.get("character_lora_name") or ""),
                    character_name=str(pending.get("character_name") or ""),
                )
                res["clear_pending"] = True
                return res
            if is_no:
                return {
                    "ok": True, "matched": True, "intent": "copycat_test_render", "sub_intent": "skip",
                    "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                    "awaiting_followup": False, "expect_voice_reply": False, "clear_pending": True,
                    "banner": "COPYCAT TEST SKIPPED", "actions": [],
                    "reply": "Okay, skipping the Copycat test render.",
                    "spoken_reply": "Okay, skipping the Copycat test render.",
                }
            if cls.parse_and_plan(cmd, lane=lane, bus_snap=snap, graph_context=gctx, allow_prompt_overwrite=allow_prompt_overwrite).get("matched"):
                return {"matched": False}
            reask = "Do you want to run a test render utilizing the reference images? (Yes / No)"
            return {
                "ok": True, "matched": True, "intent": "copycat_test_render", "sub_intent": "confirm",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "awaiting_followup": True, "followup_kind": "pending_copycat_test", "expect_voice_reply": True,
                "clear_pending": False, "next_pending": pending, "banner": "COPYCAT TEST RENDER? (YES / NO)",
                "actions": [], "reply": reask, "spoken_reply": sanitize_spoken_reply(reask),
            }

        if kind == "ref_sheet_confirm":
            plan_data = pending.get("plan_data") or {}
            is_no = bool(re.search(r"\b(?:no|nope|nah|skip|don't|dont|without|manual|pass|n)\b", low))
            is_yes = bool(re.search(r"\b(?:yes|yeah|yep|yup|sure|ok|okay|do\s+it|go\s+ahead|auto|populate|affirmative|please|y)\b", low))
            if is_yes and not is_no:
                res = cls._build_ref_sheet_execution_plan(plan_data, cmd_id, lane, auto_copycat=True)
                res["clear_pending"] = True
                return res
            if is_no:
                res = cls._build_ref_sheet_execution_plan(plan_data, cmd_id, lane, auto_copycat=False)
                res["clear_pending"] = True
                return res
            if cls.parse_and_plan(cmd, lane=lane, bus_snap=snap, graph_context=gctx, allow_prompt_overwrite=allow_prompt_overwrite).get("matched"):
                return {"matched": False}
            reask = "Just say yes or no — should I auto-populate Copycat as each shot finishes?"
            return {
                "ok": True, "matched": True, "intent": "ref_sheet", "sub_intent": "confirm_copycat",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "awaiting_followup": True, "followup_kind": "ref_sheet_confirm", "expect_voice_reply": True,
                "clear_pending": False, "next_pending": pending, "banner": "CONFIRM COPYCAT (YES / NO)",
                "actions": [], "reply": reask, "spoken_reply": sanitize_spoken_reply(reask),
            }

        if kind == "ab_battle_lane_a":
            m_pair = re.search(r"(.+?)\s+(?:vs\.?|versus|and|against)\s+(.+)$", cmd, flags=re.IGNORECASE)
            if m_pair and not re.search(r"\b(?:pick\s+for\s+me|search)\b", low):
                la = cls._resolve_ab_model_choice(m_pair.group(1), 1, gctx)
                lb = cls._resolve_ab_model_choice(m_pair.group(2), 2, gctx, exclude_path=la.get("model_name", ""))
                res = cls._build_ab_battle_execution_plan(
                    la, lb, cmd_id, lane, int(pending.get("seed") or 42),
                    str(pending.get("prompt_override") or ""), bool(pending.get("gen_protected", False)),
                )
                res["clear_pending"] = True
                return res
            la = cls._resolve_ab_model_choice(cmd, 1, gctx)
            ask_b = f"Lane A locked to {la['display_name']}. Which model should go in Lane B? Give a name, hint, keep current, or say pick for me."
            return {
                "ok": True, "matched": True, "intent": "router_lane", "sub_intent": "ab_battle_pick_b",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "awaiting_followup": True, "followup_kind": "ab_battle_lane_b", "expect_voice_reply": True,
                "clear_pending": False, "next_pending": {**pending, "kind": "ab_battle_lane_b", "lane_a": la},
                "banner": f"A/B LANE A: {la['display_name'][:18].upper()} -> PICK B",
                "actions": [], "reply": ask_b, "spoken_reply": sanitize_spoken_reply(ask_b),
            }

        if kind == "ab_battle_lane_b":
            la = pending.get("lane_a") or {"keep_current": True, "model_name": "", "display_name": "Lane A"}
            lb = cls._resolve_ab_model_choice(cmd, 2, gctx, exclude_path=str(la.get("model_name") or ""))
            res = cls._build_ab_battle_execution_plan(
                la, lb, cmd_id, lane, int(pending.get("seed") or 42),
                str(pending.get("prompt_override") or ""), bool(pending.get("gen_protected", False)),
            )
            res["clear_pending"] = True
            return res

        if kind == "cast_count":
            count = cls._extract_cast_count(cmd, low)
            if count > 0:
                res = cls._plan_regional_cast(f"{count}-cast {cmd}", f"{count}-cast {low}", cmd_id, lane, snap, gctx)
                res["clear_pending"] = True
                return res
            reask = "How many characters should I set up in the cast? Say 2, 3, 4, 5, or 6."
            return {
                "ok": True, "matched": True, "intent": "regional_cast", "sub_intent": "ask_cast_count",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "awaiting_followup": True, "followup_kind": "cast_count", "expect_voice_reply": True,
                "clear_pending": False, "next_pending": pending, "banner": "CAST SETUP: HOW MANY?",
                "actions": [], "reply": reask, "spoken_reply": sanitize_spoken_reply(reask),
            }

        return {"matched": False}

    @classmethod
    def _build_ab_battle_execution_plan(
        cls,
        lane_a: Dict[str, Any],
        lane_b: Dict[str, Any],
        cmd_id: str,
        lane: int,
        seed_val: int,
        prompt_override: str = "",
        gen_protected: bool = False,
    ) -> Dict[str, Any]:
        actions: List[Dict[str, Any]] = []
        if not lane_a.get("keep_current") and lane_a.get("model_name"):
            actions.append({"type": "set_model", "model_name": lane_a["model_name"], "lane": 1})
        if not lane_b.get("keep_current") and lane_b.get("model_name"):
            actions.append({"type": "set_model", "model_name": lane_b["model_name"], "lane": 2})
        actions.append({
            "type": "run_ab_battle",
            "lanes": [1, 2], "mirror_prompt": True, "mirror_seed": True,
            "seed": int(seed_val), "prompt_override": prompt_override,
            "prompt_blocked_by_generator": gen_protected,
            "lane_a_model": lane_a.get("model_name", ""),
            "lane_b_model": lane_b.get("model_name", ""),
        })
        disp_a = str(lane_a.get("display_name") or "Lane A")
        disp_b = str(lane_b.get("display_name") or "Lane B")
        reply = f"Running A/B Lane Battle: Lane A = {disp_a} vs Lane B = {disp_b} (mirrored seed {seed_val})."
        if gen_protected:
            reply += " Lip Service Generator is ARMED so existing curated prompt will be mirrored without overwrite."
        spoken = f"Running A B battle with {disp_a} in Lane A and {disp_b} in Lane B."
        return {
            "ok": True, "matched": True, "intent": "router_lane", "sub_intent": "ab_battle",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
            "awaiting_followup": False, "expect_voice_reply": False,
            "banner": f"A/B BATTLE: {disp_a[:18].upper()} vs {disp_b[:18].upper()}",
            "actions": actions, "reply": reply, "spoken_reply": sanitize_spoken_reply(spoken),
        }

    @classmethod
    def _build_ref_sheet_execution_plan(
        cls, plan_data: Dict[str, Any], cmd_id: str, lane: int, auto_copycat: bool,
    ) -> Dict[str, Any]:
        return build_ref_sheet_execution_plan(plan_data, cmd_id, lane, auto_copycat=auto_copycat)

    @staticmethod
    def _resolve_ab_model_choice(
        raw_reply: str,
        target_lane: int,
        gctx: Dict[str, Any],
        exclude_path: str = "",
    ) -> Dict[str, Any]:
        """Resolves a user's Lane A / Lane B choice: exact name, hint, keep/current, or search/pick for me."""
        text = str(raw_reply or "").strip(" .!?'\"")
        low = text.lower()
        omnibus_models = gctx.get("omnibus_models") if isinstance(gctx.get("omnibus_models"), dict) else {}
        current_loaded = str(omnibus_models.get(str(target_lane)) or "").strip()

        if re.search(r"\b(?:keep|current|loaded|same|stay|default|leave\s+it)\b", low):
            label = os.path.splitext(os.path.basename(current_loaded))[0] if current_loaded else f"current Lane {target_lane} model"
            return {"keep_current": True, "model_name": current_loaded, "display_name": label, "lane": target_lane}

        wants_auto_pick = bool(re.search(r"\b(?:pick\s+for\s+me|choose\s+for\s+me|search|surprise\s+me|random|auto\s*pick|any\s+model|whatever)\b", low))
        idx = get_asset_index() if callable(get_asset_index) else None
        query = re.sub(
            r"\b(?:pick\s+for\s+me|choose\s+for\s+me|search(?:\s+for)?|surprise\s+me|random|auto\s*pick|for\s+lane\s*[ab12]|lane\s*[ab12]|model|use|put|load|set|please)\b",
            " ", text, flags=re.IGNORECASE,
        )
        query = re.sub(r"\s{2,}", " ", query).strip(" ,:.-")

        if idx is not None:
            hits = idx.search(query=query if not (wants_auto_pick and not query) else "", asset_type="model", limit=12)
            if not hits and query:
                hits = idx.search(query="", asset_type="model", limit=12)
            for h in (hits or []):
                rel = str(h.get("rel_path") or "").strip()
                if not rel:
                    continue
                if exclude_path and rel.lower() == exclude_path.lower() and len(hits) > 1:
                    continue
                disp = os.path.splitext(os.path.basename(rel))[0]
                return {"keep_current": False, "model_name": rel, "display_name": disp, "family": h.get("family", ""), "lane": target_lane}

        chosen = query or text
        disp = os.path.splitext(os.path.basename(chosen))[0] if chosen else f"Lane {target_lane} model"
        return {"keep_current": False, "model_name": chosen, "display_name": disp, "lane": target_lane}

    @classmethod
    def _plan_ref_sheet(
        cls, cmd: str, low: str, cmd_id: str, lane: int,
        snap: Dict[str, Any], gctx: Dict[str, Any], gen_armed: bool, force_prompt: bool,
        auto_copycat_override: Optional[bool] = None,
    ) -> Dict[str, Any]:
        return plan_ref_sheet(
            cmd, low, cmd_id, lane, snap, gctx, gen_armed, force_prompt,
            auto_copycat_override=auto_copycat_override,
        )


    @classmethod
    def _plan_mugshot_edit(
        cls, cmd: str, low: str, cmd_id: str, lane: int,
        snap: Dict[str, Any], gctx: Dict[str, Any], gen_armed: bool, force_prompt: bool,
    ) -> Dict[str, Any]:
        return plan_mugshot_edit(cmd, low, cmd_id, lane, snap, gctx, gen_armed, force_prompt)

    @classmethod
    def _plan_generator_command(
        cls, cmd: str, low: str, cmd_id: str, lane: int,
        snap: Dict[str, Any], gctx: Dict[str, Any],
    ) -> Dict[str, Any]:
        return plan_generator_command(cmd, low, cmd_id, lane, snap, gctx)

    @classmethod
    def _plan_smart_vault(
        cls, cmd: str, low: str, cmd_id: str, lane: int, snap: Dict[str, Any], gctx: Dict[str, Any]
    ) -> Dict[str, Any]:
        if re.search(r"\b(?:unlock|flush|clear|unfreeze|live\s+pass)\b", low):
            actions = [
                {"type": "set_smart_vault", "lock": False, "cache_switch": False, "flush_switch": True},
                {"type": "set_module_bypass", "target": "SSGHoldMyBeer", "bypass": False},
            ]
            reply = "Unlocked Smart Vault (Live Pass / Flush On) and re-enabled Hold My Beer."
            return {
                "ok": True, "matched": True, "intent": "smart_vault", "sub_intent": "unlock",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "SMART VAULT UNLOCKED", "actions": actions, "reply": reply, "spoken_reply": reply,
            }

        if re.search(r"\b(?:4k|push\s+to\s+4k|vault\s+is\s+good)\b", low):
            actions = [
                {"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False},
                {"type": "set_module_bypass", "target": "SSGHoldMyBeer", "bypass": True},
                {"type": "set_module_bypass", "target": "SSGSpitShine", "bypass": False},
                {"type": "configure_spit_shine", "target_scale": "4K", "bypass": False},
                {"type": "configure_money_shot", "checkpoint": 3, "enable": True, "save_mode": "disk"},
                {"type": "queue_prompt", "reason": "Smart Vault 4K finish pass"},
            ]
            reply = "Smart Vault locked, Hold My Beer re-sampling bypassed, Spit Shine set to 4K + SSG Money Shot 3 enabled — queuing 4K finish pass."
            return {
                "ok": True, "matched": True, "intent": "smart_vault", "sub_intent": "push_4k",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": "VAULT LOCKED -> 4K FINISH PASS", "actions": actions, "reply": reply, "spoken_reply": reply,
            }

        wants_catfish = bool(re.search(r"\b(?:catfish|detail|face|hand|feet)\b", low))
        wants_spit = bool(re.search(r"\b(?:spit\s*shine|spit|shine|upscale|finish|2k|4k)\b", low))
        if not wants_catfish and not wants_spit:
            wants_catfish, wants_spit = True, True
        actions = [
            {"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False},
            {"type": "configure_money_shot", "checkpoint": 1, "preserve": True},
            {"type": "set_module_bypass", "target": "SSGCatfishin", "bypass": not wants_catfish},
            {"type": "set_module_bypass", "target": "SSGSpitShine", "bypass": not wants_spit},
        ]
        if wants_spit and "4k" in low:
            actions.append({"type": "configure_spit_shine", "target_scale": "4K", "bypass": False})
        if re.search(r"\b(?:re-?run|rerun|re-?cook|run|queue)\b", low):
            actions.append({"type": "queue_prompt", "reason": "Smart Vault detail/finish re-cook"})
        enabled_txt = " + ".join(p for p, ok in (("Catfishin'", wants_catfish), ("Spit Shine", wants_spit)) if ok)
        reply = f"Locked Hold My Beer latent in Smart Vault (SSG Money Shot 1 preserved) and queued {enabled_txt}."
        return {
            "ok": True, "matched": True, "intent": "smart_vault", "sub_intent": "recook",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
            "banner": f"VAULT LOCKED -> RE-COOK ({enabled_txt.upper()})", "actions": actions, "reply": reply, "spoken_reply": reply,
        }

    @classmethod
    def _plan_router_lane(
        cls, cmd: str, low: str, cmd_id: str, lane: int,
        snap: Dict[str, Any], gctx: Dict[str, Any], gen_armed: bool, force_prompt: bool,
    ) -> Dict[str, Any]:
        gen_protected = False
        if re.search(r"\b(?:a/?b\s*(?:test|battle|lane\s*battle|comparison|compare)|lane\s*1\s*(?:and|vs|&)\s*lane\s*2|both\s+lanes)\b", low):
            m_with = re.search(r"\b(?:with\s+prompt|prompt)\s+(.+)$", cmd, flags=re.IGNORECASE)
            prompt_override = m_with.group(1).strip(" .!?'\"") if m_with else ""
            if prompt_override and gen_armed and not force_prompt:
                gen_protected = True
                prompt_override = ""
            seed_val = int(snap.get("last_seed") or gctx.get("seed") or (int(time.time()) % 2147483647))

            # Check if user explicitly supplied both models inline (e.g. "A/B battle between ModelA and ModelB" or "ModelA vs ModelB")
            m_models = re.search(
                r"\b(?:between|comparing|compare|with)\s+(.+?)\s+(?:vs\.?|versus|and|against)\s+(.+)$",
                cmd, flags=re.IGNORECASE,
            )
            if m_models and not re.search(r"\blane\s*1\b", m_models.group(1), flags=re.IGNORECASE):
                la = cls._resolve_ab_model_choice(m_models.group(1), 1, gctx)
                lb = cls._resolve_ab_model_choice(m_models.group(2), 2, gctx, exclude_path=la.get("model_name", ""))
                return cls._build_ab_battle_execution_plan(
                    la, lb, cmd_id, lane, seed_val, prompt_override, gen_protected,
                )

            ask_a = (
                "Setting up an A/B Lane Battle. Which model should go in Lane A? "
                "Give me an exact name, a hint, say 'keep current', or say 'pick for me'."
            )
            return {
                "ok": True, "matched": True, "intent": "router_lane", "sub_intent": "ab_battle_pick_a",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": gen_protected,
                "awaiting_followup": True, "followup_kind": "ab_battle_lane_a", "expect_voice_reply": True,
                "next_pending": {
                    "kind": "ab_battle_lane_a", "lane": int(lane), "seed": seed_val,
                    "prompt_override": prompt_override, "gen_protected": gen_protected,
                },
                "banner": "A/B BATTLE: PICK LANE A MODEL", "actions": [],
                "reply": ask_a, "spoken_reply": sanitize_spoken_reply(ask_a),
            }

        family_map = [
            ("flux", "flux", "prose"), ("illustrious", "illustrious", "booru"), ("pony", "pony", "booru"),
            ("sdxl", "sdxl", "sdxl"), ("z-image", "z_image", "prose"), ("z_image", "z_image", "prose"),
            ("qwen", "qwen", "prose"), ("sd3", "sd3", "prose"), ("chroma", "chroma", "prose"),
        ]
        target_family, target_dialect = "", ""
        for kw, fam, dial in family_map:
            if kw in low:
                target_family, target_dialect = fam, dial
                break
        target_lane = 2 if re.search(r"\b(?:lane\s*2|bank\s*b)\b", low) else (1 if re.search(r"\b(?:lane\s*1|bank\s*a)\b", low) else None)
        if target_lane is None and target_family:
            lanes_info = gctx.get("omnibus_lanes") or {}
            l2_fam = str(lanes_info.get("2") or "").lower()
            l1_fam = str(lanes_info.get("1") or "").lower()
            if target_family in l2_fam and target_family not in l1_fam:
                target_lane = 2
            elif target_family in l1_fam and target_family not in l2_fam:
                target_lane = 1
            else:
                target_lane = 2 if target_family in ("illustrious", "pony") else 1
        target_lane = target_lane or 1
        is_bank_b = (target_lane == 2)

        lora_warnings: List[str] = []
        if target_family:
            is_target_dit = target_family in ("flux", "z_image", "qwen", "sd3", "chroma")
            for item in (gctx.get("lora_roster") or snap.get("lora_stack") or []):
                if not isinstance(item, dict) or item.get("enabled") is False:
                    continue
                lname = str(item.get("name") or item.get("file") or "").lower()
                arch = str(item.get("arch") or item.get("base_model") or "").lower()
                if is_target_dit and any(k in (lname + " " + arch) for k in ("sdxl", "pony", "illustrious", "ilxl")):
                    lora_warnings.append(f"{item.get('name') or item.get('file')} looks SDXL/Illustrious (incompatible with {target_family})")
                elif not is_target_dit and "flux" in (lname + " " + arch):
                    lora_warnings.append(f"{item.get('name') or item.get('file')} looks Flux (incompatible with {target_family})")

        actions = [
            {"type": "switch_router_lane", "lane": target_lane, "router_switch": is_bank_b, "target_family": target_family},
            {"type": "verify_lora_compatibility", "target_family": target_family or f"lane_{target_lane}", "warnings": lora_warnings},
        ]
        if target_dialect:
            if gen_armed and not force_prompt:
                gen_protected = True
            else:
                actions.append({"type": "convert_lip_dialect", "dialect": target_dialect, "target_family": target_family})

        fam_lbl = (target_family or f"Lane {target_lane}").upper()
        reply = f"Switched Router to Lane {target_lane} ({'Bank B' if is_bank_b else 'Bank A'} · {fam_lbl})."
        if target_dialect and not gen_protected:
            reply += f" Converted Lip Service dialect to {target_dialect}."
        elif gen_protected:
            reply += " Generator is ARMED so prompt dialect rewrite was skipped."
        if lora_warnings:
            reply += f" LoRA warning: {'; '.join(lora_warnings[:2])}."
        return {
            "ok": True, "matched": True, "intent": "router_lane", "sub_intent": "switch_lane",
            "command_id": cmd_id, "lane": target_lane, "generator_protected": gen_protected,
            "lora_warnings": lora_warnings, "banner": f"ROUTER -> LANE {target_lane} ({fam_lbl})",
            "actions": actions, "reply": reply, "spoken_reply": reply,
        }

    @classmethod
    def _plan_regional_cast(
        cls, cmd: str, low: str, cmd_id: str, lane: int, snap: Dict[str, Any], gctx: Dict[str, Any]
    ) -> Dict[str, Any]:
        cast_n = cls._extract_cast_count(cmd, low)

        lora_indices: List[int] = []
        for tok in re.findall(r"#(\d+)", cmd):
            idx = int(tok)
            if idx >= 1 and idx not in lora_indices:
                lora_indices.append(idx)
        if not lora_indices:
            m_after = re.search(r"\bloras?\s+([0-9,\s&and]+)", low)
            if m_after:
                for tok in re.findall(r"\d+", m_after.group(1)):
                    idx = int(tok)
                    if idx >= 1 and idx not in lora_indices:
                        lora_indices.append(idx)

        lora_names: List[str] = []
        roster = list(gctx.get("lora_roster") or snap.get("lora_stack") or [])
        for item in roster:
            if not isinstance(item, dict):
                continue
            lname = str(item.get("name") or item.get("file") or "").strip()
            stem = os.path.splitext(os.path.basename(lname))[0].lower()
            if stem and len(stem) >= 3 and stem in low and lname not in lora_names:
                lora_names.append(lname)

        if cast_n <= 0:
            inferred = len(lora_indices) or len(lora_names)
            if inferred >= 1:
                cast_n = inferred
            else:
                ask_msg = "How many characters should I set up in the regional cast? Say 2, 3, 4, or more."
                return {
                    "ok": True, "matched": True, "intent": "regional_cast", "sub_intent": "ask_cast_count",
                    "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                    "awaiting_followup": True, "followup_kind": "cast_count", "expect_voice_reply": True,
                    "next_pending": {"kind": "cast_count", "lane": int(lane)},
                    "banner": "CAST SETUP: HOW MANY?", "actions": [],
                    "reply": ask_msg, "spoken_reply": sanitize_spoken_reply(ask_msg),
                }
        cast_n = max(1, min(6, cast_n))

        boxes = cls._build_cast_layout(cast_n)
        assignments: List[Dict[str, Any]] = []
        for slot_i in range(cast_n):
            box_id = slot_i + 1
            l_idx = lora_indices[slot_i] if slot_i < len(lora_indices) else None
            l_name = lora_names[slot_i] if slot_i < len(lora_names) else ""
            if l_idx is not None and not l_name and 1 <= l_idx <= len(roster):
                entry = roster[l_idx - 1]
                if isinstance(entry, dict):
                    l_name = str(entry.get("name") or entry.get("file") or "")
            assignments.append({
                "box_id": box_id, "lora_index": l_idx, "lora_name": l_name,
                "anchor_xy": boxes[slot_i]["anchor_xy"], "depth_plane": boxes[slot_i]["depth_plane"],
            })

        cast_label_map = {1: "SOLO", 2: "DUO", 3: "TRIO", 4: "QUAD", 5: "5", 6: "6"}
        actions = [
            {"type": "assign_regional_loras", "lora_indices": lora_indices, "lora_names": lora_names, "assignments": assignments},
            {"type": "configure_lip_regional_cast", "cast_size": cast_label_map.get(cast_n, str(cast_n)), "cast_count": cast_n, "boxes": boxes},
            {"type": "configure_assistant", "config": {"active": True, "armed": True, "stage_depth": "Pass 0 + Detailer"}, "expected_cast": cast_n},
        ]
        lora_desc = ", ".join(f"#{i}" for i in lora_indices) if lora_indices else (", ".join(lora_names) if lora_names else "active roster")
        planes_desc = "/".join(b["depth_plane"] for b in boxes)
        reply = (
            f"Configured {cast_n}-cast regional staging ({lora_desc}) with non-overlapping chest pins "
            f"({planes_desc}) and armed Pass 0 {cast_n}-cast verification."
        )
        spoken = f"Set up {cast_n} cast regional staging with chest pins and armed Pass 0 verification."
        return {
            "ok": True, "matched": True, "intent": "regional_cast", "command_id": cmd_id,
            "lane": int(lane), "generator_protected": False, "awaiting_followup": False,
            "banner": f"REGIONAL {cast_n}-CAST ARMED ({planes_desc})",
            "actions": actions, "reply": reply, "spoken_reply": sanitize_spoken_reply(spoken),
        }

    @classmethod
    def _action_mute_character_lora(cls, character_lora_name: str = "", lane: int = 1, slot: int = 0) -> Dict[str, Any]:
        return {
            "type": "manage_lora",
            "action": "mute",
            "name": str(character_lora_name or "").strip(),
            "lane": int(lane),
            "slot": int(slot),
        }

    @classmethod
    def _action_set_copycat_reference_mode(cls, family_key: str = "", slot_mode: str = "") -> Dict[str, Any]:
        readiness = check_copycat_readiness(family_key) if family_key else {}
        copycat_mode = str(readiness.get("copycat_mode") or "ipadapter")
        if copycat_mode == "bypass":
            copycat_mode = "ipadapter"
        act: Dict[str, Any] = {
            "type": "configure_copycat",
            "bypass": False,
            "copycat_mode": copycat_mode,
            "preserve_slots": True,
        }
        if slot_mode:
            act["slot_mode"] = str(slot_mode)
        return act

    @classmethod
    def _action_set_test_prompt(cls, prompt_text: str, negative_text: str = "") -> Dict[str, Any]:
        return {
            "type": "set_lip_prompt",
            "positive": str(prompt_text or "").strip(),
            "negative": str(negative_text or "").strip(),
            "force": True,
        }

    @classmethod
    def _action_queue_single_render(cls) -> Dict[str, Any]:
        return {"type": "queue_prompt", "count": 1}

    @classmethod
    def _build_copycat_test_render_plan(
        cls,
        cmd_id: str,
        bus_lane: int = 1,
        family_key: str = "",
        character_lora_name: str = "",
        character_name: str = "",
    ) -> Dict[str, Any]:
        test_prompt = (
            "portrait of a character standing in natural studio lighting, looking at camera, "
            "upper body, clear facial features, neutral background, high detail"
        )
        actions = [
            cls._action_mute_character_lora(character_lora_name, lane=bus_lane),
            cls._action_set_copycat_reference_mode(family_key=family_key),
            cls._action_set_test_prompt(test_prompt, negative_text=""),
            cls._action_queue_single_render(),
        ]
        lora_note = f"muted {character_lora_name}" if character_lora_name else "muted character LoRA"
        reply = (
            f"Running Copycat test render on Lane {int(bus_lane)} "
            f"({lora_note}, Copycat active with 6 reference slots, neutral portrait prompt)."
        )
        return {
            "ok": True,
            "matched": True,
            "intent": "copycat_test_render",
            "sub_intent": "execute",
            "command_id": cmd_id,
            "lane": int(bus_lane),
            "generator_protected": False,
            "awaiting_followup": False,
            "expect_voice_reply": False,
            "clear_pending": True,
            "banner": "COPYCAT TEST RENDER QUEUED",
            "actions": actions,
            "reply": reply,
            "spoken_reply": sanitize_spoken_reply(reply),
        }

    @classmethod
    def _plan_pipeline_mode(
        cls, cmd: str, low: str, cmd_id: str, lane: int, gctx: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        is_draft = bool(re.search(r"\b(?:fast\s+draft|draft\s+mode|quick\s+draft)\b", low))
        if is_draft:
            ms_info = (gctx or {}).get("money_shots") if isinstance(gctx, dict) else None
            target_cp = 3
            target_lbl = "C"
            if isinstance(ms_info, list) and ms_info:
                save_active = [
                    m for m in ms_info
                    if isinstance(m, dict) and not m.get("bypassed") and str(m.get("save_mode") or "disk").lower() == "disk"
                ]
                chosen_ms = save_active[-1] if save_active else ms_info[-1]
                target_cp = int(chosen_ms.get("index") or len(ms_info))
                target_lbl = str(chosen_ms.get("label") or chr(64 + target_cp))
            actions = [
                {"type": "set_module_bypass", "target": "SSGCopycat", "bypass": True},
                {"type": "set_module_bypass", "target": "SSGPuppeteer", "bypass": True},
                {"type": "set_module_bypass", "target": "SSGCatfishin", "bypass": True},
                {"type": "set_module_bypass", "target": "SSGSpitShine", "bypass": True},
                {"type": "set_module_bypass", "target": "SSGHoldMyBeer", "bypass": False},
                {
                    "type": "configure_money_shots",
                    "target_strategy": "last_active_save_or_c",
                    "target_checkpoint": target_cp,
                    "keep_previews_active": True,
                    "active_checkpoints": [target_cp],
                    "muted_checkpoints": [],
                },
                {"type": "configure_assistant", "config": {"stage_depth": "Pass 0 Only"}},
            ]
            reply = (
                f"Switched to Fast Draft Mode: bypassed Copycat, Puppeteer, Catfishin', and Spit Shine — "
                f"saving via SSG Money Shot {target_lbl} (keeping active previews A/B untouched)."
            )
            spoken = f"Switched to Fast Draft Mode targeting SSG Money Shot {target_lbl} while keeping previews active."
            return {
                "ok": True, "matched": True, "intent": "pipeline_mode", "sub_intent": "fast_draft",
                "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
                "banner": f"PIPELINE MODE: FAST DRAFT (MS {target_lbl})",
                "actions": actions, "reply": reply, "spoken_reply": sanitize_spoken_reply(spoken),
            }
        actions = [
            {"type": "set_module_bypass", "target": "SSGHoldMyBeer", "bypass": False},
            {"type": "set_module_bypass", "target": "SSGCatfishin", "bypass": False},
            {"type": "set_module_bypass", "target": "SSGSpitShine", "bypass": False},
            {"type": "configure_money_shots", "active_checkpoints": [1, 2, 3], "muted_checkpoints": []},
            {"type": "configure_assistant", "config": {"active": True, "armed": True, "stage_depth": "Full Pipeline"}},
        ]
        reply = "Switched to Full Finish Mode: enabled Catfishin', Spit Shine, and all three SSG Money Shot checkpoints (A/B/C)."
        spoken = "Switched to Full Finish Mode with Catfishin, Spit Shine, and all SSG Money Shots active."
        return {
            "ok": True, "matched": True, "intent": "pipeline_mode", "sub_intent": "full_finish",
            "command_id": cmd_id, "lane": int(lane), "generator_protected": False,
            "banner": "PIPELINE MODE: FULL FINISH (MS A/B/C)",
            "actions": actions, "reply": reply, "spoken_reply": sanitize_spoken_reply(spoken),
        }
