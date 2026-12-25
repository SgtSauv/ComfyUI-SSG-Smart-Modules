# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/pilot_tools.py
# Status: Umbrella Pilot Tool schemas & executor (standalone / zero-Overseer).
# ==========================================================================

from __future__ import annotations

import json
import re
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

try:
    from ..assistant_asset_index import get_asset_index
except ImportError:
    try:
        from modules.assistant_asset_index import get_asset_index
    except ImportError:
        get_asset_index = None

from .assistant_helpers import (
    _CATFISHIN_PARAM_TO_SECTION,
    _LIP_CHIP_SECTIONS,
    _extract_json_object,
    _resolve_chip_in_section,
    load_catfishin_chip_catalog,
    load_lip_service_chip_catalog,
)
from .prompt_compiler_engine import compile_prompt_bundle

if TYPE_CHECKING:
    from ..smart_assistant import SmartAssistantSupervisor


def _design_tools():
    try:
        from .. import assistant_design_tools as _dt
    except ImportError:
        from modules import assistant_design_tools as _dt
    return _dt


def _get_assistant_supervisor():
    try:
        from ..smart_assistant import get_assistant_supervisor
    except ImportError:
        from modules.smart_assistant import get_assistant_supervisor
    return get_assistant_supervisor()


# ==========================================================================
# 3B-3. THE 5 UMBRELLA PILOT TOOLS (STANDALONE / ZERO-OVERSEER)
# ==========================================================================

PILOT_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_assets",
            "description": "Search the local metadata-only model/LoRA index by keywords, asset_type, and family.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "asset_type": {"type": "string", "enum": ["all", "checkpoint", "lora", "diffusion_model", "embedding"]},
                    "family": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_model",
            "description": "Swap the active checkpoint or diffusion model on SSG Model Omnibus or active loader.",
            "parameters": {
                "type": "object",
                "properties": {
                    "model_name": {"type": "string"},
                    "lane": {"type": "integer"},
                },
                "required": ["model_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_lora",
            "description": "Add, remove, toggle, list, or adjust weight of a LoRA in SSG LoRA Toolbox.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "remove", "set_weight", "toggle", "list"]},
                    "name": {"type": "string"},
                    "weight": {"type": "number"},
                    "slot": {"type": "integer"},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "toggle_module",
            "description": "Arm/enable or bypass a module (Copycat, Puppeteer, Hold My Beer, Spit Shine, Catfishin', ADetailer, Mugshot, SSG Money Shot).",
            "parameters": {
                "type": "object",
                "properties": {
                    "module_name": {"type": "string"},
                    "state": {"type": "string", "enum": ["enable", "arm", "on", "bypass", "disable", "off"]},
                },
                "required": ["module_name", "state"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_prompt",
            "description": "Push or translate a positive, negative, or regional prompt into the active prompt node.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "Target prompt field: 'positive', 'negative', or regional box number '1'-'6' (also accepts 'global'/'pos', 'neg', or 'box N'/'regional N').",
                    },
                    "text": {"type": "string"},
                },
                "required": ["target", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "queue_or_control",
            "description": (
                "Queue/stop generation, lock/unlock Smart Vault, toggle Draft vs Full Finish, refresh index, or swap Design/Run mode. "
                "NEVER call with action='queue' on conversational or test messages unless the user explicitly asks to render or generate."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "queue", "stop", "lock_vault", "unlock_vault",
                            "draft_mode", "full_finish", "refresh_index",
                            "design_mode", "run_mode",
                        ],
                    },
                    "lane": {"type": "integer"},
                },
                "required": ["action"],
            },
        },
    },
]


def build_lip_service_chip_tool_schema() -> Dict[str, Any]:
    """Dynamically builds the lightweight Lip Service chip lookup & selection tool schema from deck_global_canvas.json."""
    cat = load_lip_service_chip_catalog()
    props: Dict[str, Any] = {
        "action": {
            "type": "string",
            "enum": ["list", "select", "clear"],
            "description": "Use 'list' to inspect available chip IDs/labels or 'select' to apply chips on Lip Service.",
        }
    }
    for sec_id, param_key, label in _LIP_CHIP_SECTIONS:
        cards = (cat.get("sections", {}).get(sec_id) or {}).get("cards") or []
        ids = [c["card_id"] for c in cards]
        prop: Dict[str, Any] = {
            "type": "string",
            "description": f"{label} chip (card_id or label).",
        }
        if ids:
            prop["enum"] = ids
        props[param_key] = prop
    return {
        "type": "function",
        "function": {
            "name": "lip_service_chips",
            "description": (
                "Look up or select Lip Service Global Canvas chips for Base Medium, Camera Framing, "
                "Camera Angle / Perspective, and Lens & Aperture instead of typing raw camera/medium tags."
            ),
            "parameters": {
                "type": "object",
                "properties": props,
                "required": ["action"],
            },
        },
    }


def build_catfishin_chip_tool_schema() -> Dict[str, Any]:
    """Dynamically builds the lightweight Catfishin' chip tool schema (Eyes & Optics + Micro-Expressions) for Design Mode."""
    cat = load_catfishin_chip_catalog()
    props: Dict[str, Any] = {
        "action": {
            "type": "string",
            "enum": ["list", "select", "clear"],
            "description": "Use 'list' to inspect available Catfishin' eye/optics & micro-expression chips or 'select' to apply them.",
        },
        "section": {
            "type": "string",
            "description": "Optional section filter when action='list' (e.g. iris_master_pigments, pupil_geometry, gaze_direction, mouth_articulation).",
        },
        "eye_side": {
            "type": "string",
            "enum": ["BOTH", "LEFT", "RIGHT"],
            "description": "Optional eye side for iris_pigment heterochromia (default BOTH).",
        },
    }
    for param_key, sec_id in _CATFISHIN_PARAM_TO_SECTION.items():
        sec = cat.get("sections", {}).get(sec_id) or {}
        cards = sec.get("cards") or []
        ids = [c["card_id"] for c in cards]
        if param_key == "accents":
            props[param_key] = {
                "type": "array",
                "items": {"type": "string", "enum": ids} if ids else {"type": "string"},
                "description": f"{sec.get('label', sec_id)} chips (multi-select).",
            }
        else:
            p: Dict[str, Any] = {"type": "string", "description": f"{sec.get('label', sec_id)} chip (card_id or label)."}
            if ids:
                p["enum"] = ids
            props[param_key] = p
    return {
        "type": "function",
        "function": {
            "name": "catfishin_chips",
            "description": (
                "Design Mode only: look up or select Catfishin' Eyes & Optics (iris, sclera, limbal ring, pupil, radiance) "
                "and Micro-Expression (eyebrow, eyelid, gaze, mouth, tongue, accents) chips."
            ),
            "parameters": {
                "type": "object",
                "properties": props,
                "required": ["action"],
            },
        },
    }


def get_active_pilot_tool_schemas(is_design_mode: bool = False) -> List[Dict[str, Any]]:
    """Returns active pilot tool schemas; Design Mode unlocks Catfishin' chips + on-demand RAG lookup & diagnosis tools."""
    tools = list(PILOT_TOOL_SCHEMAS)
    tools.append(build_lip_service_chip_tool_schema())
    if is_design_mode:
        tools.append(build_catfishin_chip_tool_schema())
        tools.extend(_design_tools().DESIGN_LOOKUP_TOOL_SCHEMAS)
    return tools

_MODULE_ALIAS_MAP: Dict[str, str] = {
    "copycat": "SSGCopycat", "puppeteer": "SSGPuppeteer",
    "hold my beer": "SSGHoldMyBeer", "hold_my_beer": "SSGHoldMyBeer", "hmb": "SSGHoldMyBeer",
    "spit shine": "SSGSpitShine", "spit_shine": "SSGSpitShine",
    "catfishin": "SSGCatfishin", "catfishin'": "SSGCatfishin", "catfish": "SSGCatfishin",
    "adetailer": "SSGCatfishin", "detailer": "SSGCatfishin",
    "mugshot": "SSGMugshot", "mug_shot": "SSGMugshot",
    "money shot": "SSGMoneyShot", "money_shot": "SSGMoneyShot",
    "lip service": "SSGLipService", "lip_service": "SSGLipService",
    "lora toolbox": "SSGLoraToolbox", "lora_toolbox": "SSGLoraToolbox",
    "model omnibus": "SSGModelOmnibus", "model_omnibus": "SSGModelOmnibus",
    "choreographer": "SSGChoreographer",
    "smart vault": "SSGSmartVault", "smart_vault": "SSGSmartVault", "vault": "SSGSmartVault",
}


class PilotToolExecutor:
    """
    Executes the 5-6 tight umbrella pilot tools cleanly without requiring SSG Overseer (:8097).
    Parses both native Ollama `tool_calls` and JSON `{"tool": "...", "args": {...}}` blocks.
    """

    VALID_TOOLS = frozenset({
        "search_assets", "set_model", "manage_lora",
        "toggle_module", "update_prompt", "queue_or_control",
        "lip_service_chips", "catfishin_chips",
        "lookup_model_matrix", "lookup_rig_state", "lookup_node_info", "lookup_ssg_help", "diagnose_generation",
    })

    @classmethod
    def resolve_module_class(cls, module_name: str) -> str:
        raw = str(module_name or "").strip()
        if not raw:
            return ""
        low = raw.lower().replace("-", " ").strip()
        if low in _MODULE_ALIAS_MAP:
            return _MODULE_ALIAS_MAP[low]
        for alias, cls_name in _MODULE_ALIAS_MAP.items():
            if alias in low or cls_name.lower() == low:
                return cls_name
        return raw if raw.startswith("SSG") else ""

    @classmethod
    def parse_tool_calls(cls, content: str = "", native_tool_calls: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        parsed_calls: List[Dict[str, Any]] = []
        for tc in (native_tool_calls or []):
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            name = str(fn.get("name") or fn.get("tool") or "").strip()
            raw_args = fn.get("arguments") if "arguments" in fn else fn.get("args", {})
            if isinstance(raw_args, str):
                try:
                    raw_args = json.loads(raw_args)
                except Exception:
                    raw_args = {}
            if name in cls.VALID_TOOLS:
                parsed_calls.append({"name": name, "args": raw_args if isinstance(raw_args, dict) else {}})
        if parsed_calls:
            return parsed_calls

        obj = _extract_json_object(content)
        if isinstance(obj, dict):
            if isinstance(obj.get("tool_calls"), list):
                return cls.parse_tool_calls("", obj["tool_calls"])
            tname = str(obj.get("tool") or obj.get("name") or "").strip()
            targs = obj.get("args") if isinstance(obj.get("args"), dict) else (
                obj.get("arguments") if isinstance(obj.get("arguments"), dict) else {}
            )
            if tname in cls.VALID_TOOLS:
                parsed_calls.append({"name": tname, "args": targs})
        return parsed_calls

    @classmethod
    def execute_tool(
        cls,
        name: str,
        args: Optional[Dict[str, Any]] = None,
        supervisor: Optional["SmartAssistantSupervisor"] = None,
        lane: int = 1,
        graph_context: Optional[Dict[str, Any]] = None,
        asset_index: Optional[Any] = None,
    ) -> Dict[str, Any]:
        tname = str(name or "").strip()
        a = args if isinstance(args, dict) else {}
        if tname not in cls.VALID_TOOLS:
            return {"ok": False, "tool": tname, "error": f"Unknown pilot tool '{tname}'.", "actions": []}

        idx = asset_index or (get_asset_index() if callable(get_asset_index) else None)
        sup = supervisor or _get_assistant_supervisor()
        bus_snap = sup.get_bus_snapshot(lane=lane) if sup else {}
        gctx = graph_context if isinstance(graph_context, dict) else {}

        if tname == "search_assets":
            query = str(a.get("query") or "").strip()
            asset_type = str(a.get("asset_type") or "all").strip().lower()
            family = str(a.get("family") or "").strip()
            limit = max(1, min(20, int(a.get("limit") or 8)))
            matches = idx.search(query=query, asset_type=asset_type, family=family, limit=limit) if idx is not None else []
            return {
                "ok": True, "tool": "search_assets", "query": query, "asset_type": asset_type,
                "family": family, "count": len(matches), "matches": matches,
                "summary": f"Found {len(matches)} asset(s) for '{query or '*'}'.", "actions": [],
            }

        if tname == "set_model":
            raw_model = str(a.get("model_name") or a.get("model") or "").strip()
            target_lane = int(a.get("lane") or lane or 1)
            if not raw_model:
                return {"ok": False, "tool": "set_model", "error": "Missing model_name.", "actions": []}
            resolved_path, resolved_family, resolved_type = raw_model, "", "checkpoint"
            if idx is not None:
                hits = idx.search(query=raw_model, asset_type="model", limit=5)
                clarify_q = _design_tools().clarify_ambiguous_asset_matches(raw_model, hits, asset_label="model")
                if clarify_q:
                    return {
                        "ok": True, "tool": "set_model", "needs_clarification": True,
                        "clarifying_question": clarify_q, "candidates": hits[:3],
                        "summary": clarify_q, "actions": [],
                    }
                if hits:
                    resolved_path = hits[0]["rel_path"]
                    resolved_family = hits[0]["family"]
                    resolved_type = hits[0]["asset_type"]
            action = {
                "type": "set_model", "model_name": resolved_path, "raw_query": raw_model,
                "asset_type": resolved_type, "family": resolved_family, "lane": target_lane,
            }
            return {
                "ok": True, "tool": "set_model", "model_name": resolved_path,
                "family": resolved_family, "lane": target_lane,
                "summary": f"Swapping Lane {target_lane} model -> {resolved_path}" + (f" ({resolved_family})" if resolved_family else ""),
                "actions": [action],
            }

        return cls._execute_tool_part2(tname, a, sup, bus_snap, gctx, idx, lane)

    @classmethod
    def _execute_tool_part2(
        cls, tname: str, a: Dict[str, Any], sup: Optional["SmartAssistantSupervisor"],
        bus_snap: Dict[str, Any], gctx: Dict[str, Any], idx: Optional[Any], lane: int,
    ) -> Dict[str, Any]:
        if tname == "manage_lora":
            act = str(a.get("action") or "add").strip().lower()
            if act not in ("add", "remove", "set_weight", "toggle", "list"):
                return {"ok": False, "tool": "manage_lora", "error": f"Invalid manage_lora action '{act}'.", "actions": []}
            if act == "list":
                roster = list(gctx.get("lora_roster") or bus_snap.get("lora_stack") or [])
                return {
                    "ok": True, "tool": "manage_lora", "action": "list",
                    "loras": roster, "count": len(roster),
                    "summary": f"{len(roster)} LoRA(s) in active stack.", "actions": [],
                }
            lora_name = str(a.get("name") or "").strip()
            try:
                weight = round(float(a.get("weight", 1.0)), 3)
            except Exception:
                weight = 1.0
            slot = a.get("slot")
            slot_int = int(slot) if slot is not None and str(slot).strip() != "" else None
            resolved_rel, triggers, fam = lora_name, [], ""
            if lora_name and idx is not None:
                hits = idx.search(query=lora_name, asset_type="lora", limit=5)
                clarify_q = _design_tools().clarify_ambiguous_asset_matches(lora_name, hits, asset_label="LoRA")
                if clarify_q and act in ("add", "set_weight", "toggle"):
                    return {
                        "ok": True, "tool": "manage_lora", "needs_clarification": True,
                        "clarifying_question": clarify_q, "candidates": hits[:3],
                        "summary": clarify_q, "actions": [],
                    }
                if hits:
                    resolved_rel = hits[0]["rel_path"]
                    triggers = list(hits[0].get("triggers") or [])
                    fam = str(hits[0].get("family") or "")
            action = {
                "type": "manage_lora", "action": act, "name": resolved_rel or lora_name,
                "raw_name": lora_name, "weight": weight, "slot": slot_int,
                "triggers": triggers, "family": fam,
            }
            return {
                "ok": True, "tool": "manage_lora", "action": act,
                "name": resolved_rel or lora_name, "weight": weight, "slot": slot_int,
                "triggers": triggers, "family": fam,
                "summary": f"LoRA {act}: '{resolved_rel or lora_name}' (weight={weight}" + (f", slot={slot_int}" if slot_int else "") + ").",
                "actions": [action],
            }

        if tname == "toggle_module":
            mod_raw = str(a.get("module_name") or a.get("module") or "").strip()
            state_raw = str(a.get("state") or "enable").strip().lower()
            target_cls = cls.resolve_module_class(mod_raw)
            if not target_cls:
                return {"ok": False, "tool": "toggle_module", "error": f"Unknown module '{mod_raw}'.", "actions": []}
            should_bypass = state_raw in ("bypass", "disable", "off", "false", "0")
            return {
                "ok": True, "tool": "toggle_module", "module_name": mod_raw,
                "target": target_cls, "bypass": should_bypass,
                "state": "bypass" if should_bypass else "armed",
                "summary": f"{target_cls} -> {'BYPASSED' if should_bypass else 'ARMED'}.",
                "actions": [{"type": "set_module_bypass", "target": target_cls, "bypass": should_bypass}],
            }

        return cls._execute_tool_part3(tname, a, sup, bus_snap, gctx, idx, lane)

    @classmethod
    def _execute_tool_part3(
        cls, tname: str, a: Dict[str, Any], sup: Optional["SmartAssistantSupervisor"],
        bus_snap: Dict[str, Any], gctx: Dict[str, Any], idx: Optional[Any], lane: int,
    ) -> Dict[str, Any]:
        if tname == "update_prompt":
            raw_target = str(a.get("target") if a.get("target") is not None else "").strip().lower()
            if raw_target in ("positive", "global", "pos"):
                target = "positive"
            elif raw_target in ("negative", "neg"):
                target = "negative"
            else:
                m_box = re.fullmatch(r"(?:(?:box|regional)\s*#?\s*)?([1-6])", raw_target)
                if m_box:
                    target = m_box.group(1)
                else:
                    return {
                        "ok": False,
                        "tool": "update_prompt",
                        "error": (
                            f"Invalid target '{a.get('target')}'. "
                            "Valid values are 'positive', 'negative', or regional box '1'-'6'."
                        ),
                        "actions": [],
                    }
            text = str(a.get("text") or "").strip()
            force_ov = bool(a.get("force_overwrite", False))
            if not text:
                return {"ok": False, "tool": "update_prompt", "error": "Missing prompt text.", "actions": []}
            compiled = compile_prompt_bundle(
                positive_text="" if target == "negative" else ("" if target.isdigit() else text),
                negative_text=text if target == "negative" else None,
                regional_prompts={target: text} if target.isdigit() else None,
                family_key=str(gctx.get("active_family") or bus_snap.get("family_key") or ""),
                dialect_hint=str(gctx.get("active_dialect") or bus_snap.get("dialect") or ""),
                lane=lane,
                bus_snap=bus_snap,
                graph_context=gctx,
                force_overwrite=force_ov,
                apply_to_bus=False,
            )
            if compiled.get("generator_protected"):
                return {
                    "ok": False, "tool": "update_prompt", "generator_protected": True,
                    "error": "Lip Service Generator is ARMED (Hard Generator Protection blocked overwrite).",
                    "summary": "Blocked by Hard Generator Protection (disarm Generator or pass force_overwrite=true).",
                    "actions": [],
                }
            if target == "negative":
                final_text = compiled.get("negative") if compiled.get("negative") is not None else text
            elif target.isdigit():
                final_text = (compiled.get("regional") or {}).get(target, "")
            else:
                final_text = compiled.get("positive") or ""
            stripped_triggers = list(compiled.get("stripped_triggers") or [])
            stripped_chips = list(compiled.get("stripped_chips") or [])
            selector_updates = dict(compiled.get("selector_updates") or {})
            if target != "negative" and not final_text.strip() and not selector_updates:
                return {
                    "ok": False,
                    "tool": "update_prompt",
                    "error": "Prompt text became empty after routing selectors and stripping duplicate triggers/chips.",
                    "actions": [],
                }
            if sup is not None and hasattr(sup, "push_edit_undo_snapshot"):
                sup.push_edit_undo_snapshot(lane=lane, reason=f"update_prompt:{target}", graph_context=gctx)
            dedupe_parts = []
            if selector_updates:
                dedupe_parts.append(f"routed {len(selector_updates)} selector(s)")
            if stripped_triggers:
                dedupe_parts.append(f"deduped {len(stripped_triggers)} LoRA trigger(s)")
            if stripped_chips:
                dedupe_parts.append(f"deduped {len(stripped_chips)} chip tag(s)")
            dedupe_note = f" ({', '.join(dedupe_parts)})" if dedupe_parts else ""
            return {
                "ok": True, "tool": "update_prompt", "target": target,
                "text": final_text, "selector_updates": selector_updates,
                "effective_selectors": compiled.get("effective_selectors") or {},
                "stripped_triggers": stripped_triggers,
                "stripped_chips": stripped_chips,
                "dialect_info": compiled.get("dialect_info"),
                "deck_config_patch": compiled.get("deck_config_patch"),
                "summary": f"Updated {target} prompt ({len(final_text)} chars){dedupe_note}.",
                "actions": list(compiled.get("actions") or []),
            }

        if tname == "queue_or_control":
            act = str(a.get("action") or "").strip().lower()
            target_lane = int(a.get("lane") or lane or 1)
            if act == "queue":
                return {"ok": True, "tool": "queue_or_control", "action": "queue", "summary": "Queuing ComfyUI generation.", "actions": [{"type": "queue_prompt", "reason": "pilot_tool"}]}
            if act in ("stop", "interrupt", "cancel"):
                return {"ok": True, "tool": "queue_or_control", "action": "stop", "summary": "Interrupting active ComfyUI run.", "actions": [{"type": "interrupt_queue"}]}
            if act == "lock_vault":
                return {"ok": True, "tool": "queue_or_control", "action": "lock_vault", "summary": "Locked Smart Vault.", "actions": [{"type": "set_smart_vault", "lock": True, "cache_switch": True, "flush_switch": False}]}
            if act == "unlock_vault":
                return {"ok": True, "tool": "queue_or_control", "action": "unlock_vault", "summary": "Unlocked Smart Vault.", "actions": [{"type": "set_smart_vault", "lock": False, "cache_switch": False, "flush_switch": True}]}
            if act == "draft_mode":
                from .pipeline_planner import PipelineCommandEngine
                plan = PipelineCommandEngine._plan_pipeline_mode("draft mode", "draft mode", f"tool_{int(time.time()*1000)}", target_lane, gctx=gctx)
                return {"ok": True, "tool": "queue_or_control", "action": "draft_mode", "summary": plan["reply"], "actions": plan["actions"]}
            if act == "full_finish":
                from .pipeline_planner import PipelineCommandEngine
                plan = PipelineCommandEngine._plan_pipeline_mode("full finish", "full finish", f"tool_{int(time.time()*1000)}", target_lane, gctx=gctx)
                return {"ok": True, "tool": "queue_or_control", "action": "full_finish", "summary": plan["reply"], "actions": plan["actions"]}
            if act == "refresh_index":
                stats = idx.delta_scan() if idx is not None else {"ok": False, "total": 0}
                return {"ok": bool(stats.get("ok", True)), "tool": "queue_or_control", "action": "refresh_index", "stats": stats, "summary": f"Asset index refreshed ({stats.get('total', 0)} assets, +{stats.get('added', 0)} added, {stats.get('skipped', 0)} unchanged).", "actions": []}
            if act in ("design_mode", "run_mode"):
                mode_val = "design" if act == "design_mode" else "run"
                res = sup.set_assistant_mode(mode_val, reason="pilot_tool") if sup else {"ok": False, "message": "No supervisor"}
                return {"ok": bool(res.get("ok")), "tool": "queue_or_control", "action": act, "mode": res.get("mode"), "summary": res.get("message", ""), "actions": []}
            return {"ok": False, "tool": "queue_or_control", "error": f"Unknown control action '{act}'.", "actions": []}

        if tname == "lip_service_chips":
            return cls._execute_lip_service_chips(a)
        if tname == "catfishin_chips":
            return cls._execute_catfishin_chips(a, sup)
        if tname == "lookup_model_matrix":
            return _design_tools().lookup_model_matrix(
                family=str(a.get("family") or ""),
                query=str(a.get("query") or ""),
                active_family=str(gctx.get("active_family") or bus_snap.get("family_key") or ""),
            )
        if tname == "lookup_rig_state":
            target_lane = int(a.get("lane") or lane or 1)
            return _design_tools().lookup_rig_state(
                supervisor=sup,
                lane=target_lane,
                graph_context=gctx,
                include_logs=bool(a.get("include_logs", True)),
            )
        if tname == "lookup_node_info":
            return _design_tools().lookup_node_info(node_name=str(a.get("node_name") or a.get("node") or ""))
        if tname == "lookup_ssg_help":
            return _design_tools().lookup_ssg_help(
                query=str(a.get("query") or ""),
                module=str(a.get("module") or ""),
            )
        if tname == "diagnose_generation":
            target_lane = int(a.get("lane") or lane or 1)
            return _design_tools().diagnose_generation(
                supervisor=sup,
                lane=target_lane,
                graph_context=gctx,
                allow_online=bool(a.get("allow_online", True)),
                focus=str(a.get("focus") or ""),
            )
        return {"ok": False, "tool": tname, "error": f"Unhandled pilot tool '{tname}'.", "actions": []}

    @classmethod
    def _execute_lip_service_chips(cls, a: Dict[str, Any]) -> Dict[str, Any]:
        act = str(a.get("action") or "list").strip().lower()
        cat = load_lip_service_chip_catalog()
        sections = cat.get("sections") or {}
        if act == "list":
            compact = {
                sec["param_key"]: [{"card_id": c["card_id"], "label": c["label"]} for c in sec.get("cards") or []]
                for sec in sections.values()
            }
            return {"ok": True, "tool": "lip_service_chips", "action": "list", "chips": compact, "summary": "Returned Lip Service Global Canvas chips.", "actions": []}
        if act == "clear":
            has_specific = any(a.get(pk) for _, pk, _ in _LIP_CHIP_SECTIONS)
            target_keys = [sec_id for sec_id, pk, _ in _LIP_CHIP_SECTIONS if (not has_specific or bool(a.get(pk)))]
            return {
                "ok": True, "tool": "lip_service_chips", "action": "clear", "cleared_sections": target_keys,
                "summary": f"Cleared Lip Service chip sections: {', '.join(target_keys)}.",
                "actions": [{"type": "set_lip_service_chips", "clear_sections": target_keys, "selections": {}}],
            }
        selections: Dict[str, str] = {}
        labels, unresolved = [], []
        for sec_id, param_key, _ in _LIP_CHIP_SECTIONS:
            raw_val = a.get(param_key) or a.get(sec_id)
            if not raw_val:
                continue
            hit = _resolve_chip_in_section(str(raw_val), (sections.get(sec_id) or {}).get("cards") or [])
            if hit:
                selections[sec_id] = hit["card_id"]
                labels.append(hit["label"])
            else:
                unresolved.append(f"{param_key}={raw_val}")
        if not selections:
            return {"ok": False, "tool": "lip_service_chips", "action": "select", "error": f"No valid Lip Service chips matched ({', '.join(unresolved) or 'empty selection'}).", "actions": []}
        return {
            "ok": True, "tool": "lip_service_chips", "action": "select",
            "selections": selections, "labels": labels, "unresolved": unresolved,
            "summary": f"Selected Lip Service chips: {', '.join(labels)}.",
            "actions": [{"type": "set_lip_service_chips", "selections": selections, "labels": labels}],
        }

    @classmethod
    def _execute_catfishin_chips(cls, a: Dict[str, Any], sup: Optional["SmartAssistantSupervisor"]) -> Dict[str, Any]:
        is_design = bool(sup is not None and sup.is_design_mode_active(sup.get_config()))
        if not is_design:
            return {
                "ok": False, "tool": "catfishin_chips", "design_mode_only": True,
                "error": "Catfishin' chip tool is gated to Design Mode only and disabled in Run Mode.",
                "actions": [],
            }
        act = str(a.get("action") or "list").strip().lower()
        cat = load_catfishin_chip_catalog()
        sections = cat.get("sections") or {}
        if act == "list":
            sf = str(a.get("section") or "").strip().lower()
            compact = {
                sec["param_key"]: [{"card_id": c["card_id"], "label": c["label"]} for c in sec.get("cards") or []]
                for sec_id, sec in sections.items()
                if not sf or sf in sec_id.lower() or sf in str(sec.get("param_key", "")).lower() or sf in str(sec.get("group", "")).lower()
            }
            return {"ok": True, "tool": "catfishin_chips", "action": "list", "chips": compact, "summary": f"Returned {len(compact)} Catfishin' chip section(s).", "actions": []}
        if act == "clear":
            return {"ok": True, "tool": "catfishin_chips", "action": "clear", "summary": "Cleared Catfishin' chip selections.", "actions": [{"type": "set_catfishin_chips", "clear": True, "card_ids": [], "labels": []}]}
        eye_side = str(a.get("eye_side") or "BOTH").strip().upper()
        if eye_side not in ("BOTH", "LEFT", "RIGHT"):
            eye_side = "BOTH"
        chosen_ids, labels, unresolved = [], [], []
        optics_eye_map: Dict[str, str] = {}
        for pk, sec_id in _CATFISHIN_PARAM_TO_SECTION.items():
            raw_val = a.get(pk) or a.get(sec_id)
            if not raw_val:
                continue
            cards = (sections.get(sec_id) or {}).get("cards") or []
            for v in (raw_val if isinstance(raw_val, list) else [raw_val]):
                hit = _resolve_chip_in_section(str(v), cards)
                if hit:
                    if hit["card_id"] not in chosen_ids:
                        chosen_ids.append(hit["card_id"])
                        labels.append(hit["label"])
                    if sec_id == "iris_master_pigments":
                        optics_eye_map[hit["card_id"]] = eye_side
                else:
                    unresolved.append(f"{pk}={v}")
        for raw_chip in (a.get("chips") if isinstance(a.get("chips"), list) else []):
            hit = _resolve_chip_in_section(str(raw_chip), list((cat.get("cards_by_id") or {}).values()))
            if hit and hit["card_id"] not in chosen_ids:
                chosen_ids.append(hit["card_id"])
                labels.append(hit["label"])
                if hit.get("section_id") == "iris_master_pigments":
                    optics_eye_map[hit["card_id"]] = eye_side
        if not chosen_ids:
            return {"ok": False, "tool": "catfishin_chips", "action": "select", "error": f"No valid Catfishin' chips matched ({', '.join(unresolved) or 'empty selection'}).", "actions": []}
        return {
            "ok": True, "tool": "catfishin_chips", "action": "select",
            "card_ids": chosen_ids, "labels": labels, "optics_eye_map": optics_eye_map, "unresolved": unresolved,
            "summary": f"Selected Catfishin' chips: {', '.join(labels)}.",
            "actions": [{"type": "set_catfishin_chips", "card_ids": chosen_ids, "labels": labels, "optics_eye_map": optics_eye_map}],
        }
