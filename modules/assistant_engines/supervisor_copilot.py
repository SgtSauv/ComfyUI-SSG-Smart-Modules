# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/supervisor_copilot.py
# Status: SmartAssistantSupervisor mixin for Co-Pilot chat orchestration,
#         pending interactions, config override snapshots, edit undo stack,
#         and deterministic pipeline command execution.
# ==========================================================================

from __future__ import annotations

import copy
import json
import re
import time
from datetime import datetime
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

try:
    from ..assistant_design_tools import (
        DESIGN_READONLY_TOOLS,
        build_design_mode_system_prompt,
        build_run_mode_system_prompt,
    )
except ImportError:
    from modules.assistant_design_tools import (
        DESIGN_READONLY_TOOLS,
        build_design_mode_system_prompt,
        build_run_mode_system_prompt,
    )

from .assistant_helpers import (
    DEFAULT_ASSISTANT_CONFIG,
    CommandOverrideSnapshot,
    _extract_json_object,
    collect_active_lora_triggers,
    extract_model_size_tag,
    format_active_mode_pill,
    resolve_model_family_key,
    sanitize_spoken_reply,
    strip_duplicate_lora_triggers,
)
from .layman_aliases import normalize_layman_text
from .model_router import is_comfy_queue_busy
from .ollama_client import OllamaCpuClient
from .pilot_tools import PilotToolExecutor, get_active_pilot_tool_schemas
from .pipeline_planner import PipelineCommandEngine
from .prompt_translator import PromptTranslator


_CONFIRM_SMALL_RE = re.compile(
    r"^\s*(?:yes|y|yeah|yep|yup|sure|ok|okay|continue|go\s+ahead|proceed|do\s+it|"
    r"run\s+it|run\s+(?:on|with)\s+(?:the\s+)?small(?:\s+model)?|"
    r"use\s+(?:the\s+)?small(?:\s+model)?|continue\s+(?:on|with)\s+(?:the\s+)?small(?:\s+model)?)\s*[.!?]*\s*$",
    re.IGNORECASE,
)

_CANCEL_SMALL_RE = re.compile(
    r"^\s*(?:no|n|nope|nah|wait|cancel|stop|hold\s+off|never\s*mind|i(?:'ll|\s+will)\s+wait)\s*[.!?]*\s*$",
    re.IGNORECASE,
)


class SupervisorCopilotMixin:
    """Co-Pilot chat, pending interaction, config override snapshot, undo stack, and pipeline command methods."""

    def copilot_chat(
        self,
        history: List[Dict[str, str]],
        user_message: str,
        include_bus: bool = True,
        lane: int = 1,
        source: str = "copilot",
        graph_context: Optional[Dict[str, Any]] = None,
        force_small: bool = False,
    ) -> Dict[str, Any]:
        cfg = self.get_config()
        clean_user = str(user_message or "").strip()
        confirmed_bucket: Optional[str] = None
        pending = self.get_pending_interaction()
        if isinstance(pending, dict) and pending.get("kind") == "pending_small_model_confirm":
            if force_small or _CONFIRM_SMALL_RE.match(clean_user):
                self.clear_pending_interaction()
                orig_msg = str(pending.get("original_message") or "").strip()
                if orig_msg:
                    clean_user = orig_msg
                force_small = True
                confirmed_bucket = str(pending.get("bucket") or "") or None
            elif _CANCEL_SMALL_RE.match(clean_user):
                self.clear_pending_interaction()
                wait_msg = (
                    "Got it — I'll wait until ComfyUI finishes running so I can handle that on the larger Design model."
                )
                return {
                    "ok": True,
                    "deferred": True,
                    "needs_confirm": False,
                    "reply": wait_msg,
                    "spoken_reply": sanitize_spoken_reply(wait_msg),
                    "model": "WAITING (GPU BUSY)",
                    "mode": "run",
                    "use_gpu": False,
                    "routing": None,
                    "error": None,
                    "proposal": None,
                    "tool_results": [],
                    "client_actions": [],
                    "triggers_generation": False,
                    "vram_handoff": None,
                }
            else:
                self.clear_pending_interaction()

        layman_info = normalize_layman_text(clean_user)
        normalized_user = layman_info["text"]
        llm_user_msg = (
            f"{normalized_user}\n{layman_info['hint_suffix']}"
            if layman_info.get("hint_suffix")
            else normalized_user
        )

        llm, route = self.resolve_routed_llm_params(
            user_message=normalized_user,
            bucket=confirmed_bucket,
            force_small=bool(force_small),
        )
        src_low = str(source or "copilot").strip().lower()
        is_remote = src_low in ("mobile_voice", "remote", "voice_relay")
        if is_remote and clean_user:
            self.emit_event("PHONE", f"\"{clean_user}\"", lane=lane, write_log=False)

        if route.get("deferred"):
            notice = str(
                route.get("user_notice")
                or "This function isn't available on the small model. Please wait until ComfyUI finishes running."
            )
            self.emit_event(
                "COPILOT",
                f"Deferred ({route.get('bucket')}): {route.get('reason')}",
                level="warn",
                lane=lane,
                write_log=False,
            )
            return {
                "ok": True,
                "deferred": True,
                "needs_confirm": False,
                "reply": notice,
                "spoken_reply": sanitize_spoken_reply(notice),
                "model": "UNAVAILABLE (SMALL ONLY)" if route.get("blocked_reason") == "no_design_model" else "DEFERRED (GPU BUSY)",
                "mode": "run",
                "use_gpu": False,
                "routing": route,
                "error": None,
                "proposal": None,
                "tool_results": [],
                "client_actions": [],
                "triggers_generation": False,
                "vram_handoff": None,
            }

        if route.get("needs_confirm"):
            notice = str(
                route.get("user_notice")
                or "ComfyUI is currently busy. Would you like to continue now with the small model or wait for the larger model?"
            )
            confirm_payload = {
                "kind": "pending_small_model_confirm",
                "original_message": clean_user,
                "bucket": route.get("bucket"),
                "lane": int(lane),
            }
            self.set_pending_interaction(confirm_payload)
            self.emit_event(
                "COPILOT",
                f"Awaiting small-model confirmation ({route.get('bucket')}): {route.get('reason')}",
                level="warn",
                lane=lane,
                write_log=False,
            )
            return {
                "ok": True,
                "deferred": False,
                "needs_confirm": True,
                "confirm_small_payload": {
                    "original_message": clean_user,
                    "bucket": route.get("bucket"),
                    "lane": int(lane),
                },
                "reply": notice,
                "spoken_reply": sanitize_spoken_reply(notice),
                "model": "CONFIRM (GPU BUSY)",
                "mode": "run",
                "use_gpu": False,
                "routing": route,
                "error": None,
                "proposal": None,
                "tool_results": [],
                "client_actions": [],
                "triggers_generation": False,
                "vram_handoff": None,
            }

        bus_snap = self.get_bus_snapshot(lane=lane) if include_bus else {}
        gctx = graph_context if isinstance(graph_context, dict) else {}
        omnibus_models = gctx.get("omnibus_models") if isinstance(gctx.get("omnibus_models"), dict) else {}
        omnibus_lanes = gctx.get("omnibus_lanes") if isinstance(gctx.get("omnibus_lanes"), dict) else {}
        lane_key = str(int(lane))
        gctx_model_hint = str(
            gctx.get("model_name")
            or omnibus_models.get(lane_key)
            or (omnibus_models.get("1") if len(omnibus_models) == 1 else "")
            or bus_snap.get("model_name")
            or ""
        ).strip()
        raw_fam_hint = str(
            gctx.get("active_family")
            or omnibus_lanes.get(lane_key)
            or (omnibus_lanes.get("1") if len(omnibus_lanes) == 1 else "")
            or bus_snap.get("family_key")
            or ""
        ).strip()
        dialect = str(gctx.get("active_dialect") or bus_snap.get("dialect") or "prose")
        bus_lane_dict = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        fam_key = resolve_model_family_key(
            raw_family=raw_fam_hint,
            model_hint=gctx_model_hint,
            dialect_hint=dialect,
            bus_lane=bus_lane_dict if isinstance(bus_lane_dict, dict) else {},
        )
        fam_info = PromptTranslator.classify_family_style(fam_key, dialect)
        active_triggers = collect_active_lora_triggers(bus_snap, gctx)
        is_design_mode = (llm["mode"] == "design")
        active_tools = get_active_pilot_tool_schemas(is_design_mode=is_design_mode)
        tool_names_csv = ", ".join(t["function"]["name"] for t in active_tools)
        ctx = ""
        if include_bus and (bus_snap or active_triggers or gctx_model_hint):
            trig_txt = (
                f", Active Auto-Injected LoRA Triggers (DO NOT duplicate in prompt text): {', '.join(active_triggers)}"
                if active_triggers else ""
            )
            pos_preview = str(gctx.get("positive_prompt") or bus_snap.get("positive_prompt") or "(empty)")
            model_txt = f", Model: {gctx_model_hint}" if gctx_model_hint else ""
            ctx = (
                f"\nActive Canvas Context -> Family: {fam_info['family_key']} ({fam_info['style']}){model_txt}, "
                f"Dialect: {dialect}, Boxes: {len(bus_snap.get('regional_boxes') or [])}, "
                f"Positive: {pos_preview}{trig_txt}"
            )
        prompt_enhance_mode = str(cfg.get("prompt_enhance") or "")
        if is_design_mode:
            sys_prompt = build_design_mode_system_prompt(
                fam_info, dialect, tool_names_csv, active_ctx=ctx, prompt_enhance=prompt_enhance_mode
            )
        else:
            sys_prompt = build_run_mode_system_prompt(
                fam_info, dialect, tool_names_csv, active_ctx=ctx, prompt_enhance=prompt_enhance_mode
            )
        msgs: List[Dict[str, Any]] = [{"role": "system", "content": sys_prompt}]
        prior_msgs: List[Dict[str, Any]] = []
        for item in (history or [])[-12:]:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role") or "").strip().lower()
            content = str(item.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                prior_msgs.append({"role": role, "content": content})
        if prior_msgs and prior_msgs[-1]["role"] == "user" and prior_msgs[-1]["content"] == clean_user:
            prior_msgs.pop()
        msgs.extend(prior_msgs)
        msgs.append({"role": "user", "content": llm_user_msg})

        chat_num_ctx = 8192 if (is_design_mode or llm["use_gpu"]) else 4096
        chat_num_predict = 2048 if is_design_mode else 1024
        chat_think = None if is_design_mode else False
        fell_back = False
        res = OllamaCpuClient.chat(
            ollama_url=llm.get("ollama_url") or cfg.get("ollama_url", "http://127.0.0.1:11434"),
            model_name=llm["model"],
            messages=msgs,
            ram_sweep=llm["ram_sweep"], timeout=180.0,
            cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
            num_ctx=chat_num_ctx,
            num_predict=chat_num_predict,
            use_gpu=llm["use_gpu"], keep_alive=llm["keep_alive"], tools=active_tools,
            think=chat_think,
            is_remote=bool(llm.get("is_remote")),
        )
        if res.get("ok") and llm.get("is_remote"):
            if self._remote_fallback_active:
                self.clear_remote_fallback()
        elif not res.get("ok") and llm.get("is_remote"):
            remote_err = str(res.get("error") or "remote endpoint unreachable")
            with self._lock:
                self._remote_fallback_active = True
                self._banner_state, self._banner_level = self._compute_idle_banner()
            self.emit_event(
                "OLLAMA",
                f"Remote Ollama ({llm.get('ollama_url')} · {llm.get('model')}) unavailable ({remote_err}) — falling back to Local.",
                banner=self._banner_state,
                level="warn",
                lane=lane,
                write_log=False,
            )
            local_busy, local_q = is_comfy_queue_busy(supervisor=self)
            local_design_model = str(cfg.get("design_model") or "").strip()
            local_design_ok = (
                bool(local_design_model)
                and not local_busy
                and (bool(cfg.get("auto_swap_on_queue", True)) or self.is_design_mode_active(cfg))
            )
            if local_design_ok:
                cutoff, _ = self._enforce_vram_hard_cutoff(context="copilot_local_fallback", lane=lane)
                if cutoff:
                    local_design_ok = False
            local_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip() or "http://127.0.0.1:11434"
            if local_design_ok:
                llm = {
                    "host": "local",
                    "is_remote": False,
                    "ollama_url": local_url,
                    "mode": "design",
                    "model": local_design_model,
                    "use_gpu": True,
                    "keep_alive": str(cfg.get("design_keep_alive") or "5m").strip() or "5m",
                    "ram_sweep": False,
                }
            else:
                llm = self.resolve_active_llm_params(allow_design_vram=False, prefer_remote=False)
            route = {
                **(route or {}),
                "host": "local",
                "is_remote": False,
                "fallback_from_remote": True,
                "remote_error": remote_err,
                "queue": local_q,
                "model_tier": "large" if llm["mode"] == "design" else "small",
                "use_gpu": llm["use_gpu"],
            }
            is_design_mode = (llm["mode"] == "design")
            active_tools = get_active_pilot_tool_schemas(is_design_mode=is_design_mode)
            chat_num_ctx = 8192 if (is_design_mode or llm["use_gpu"]) else 4096
            chat_num_predict = 2048 if is_design_mode else 1024
            chat_think = None if is_design_mode else False
            fell_back = True
            res = OllamaCpuClient.chat(
                ollama_url=llm["ollama_url"],
                model_name=llm["model"],
                messages=msgs,
                ram_sweep=llm["ram_sweep"], timeout=180.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=chat_num_ctx,
                num_predict=chat_num_predict,
                use_gpu=llm["use_gpu"], keep_alive=llm["keep_alive"], tools=active_tools,
                think=chat_think,
                is_remote=False,
            )
            self._broadcast_state()
        if not res.get("ok"):
            err_msg = str(res.get("error") or "Ollama request failed")
            if is_remote:
                self.emit_event("COPILOT", f"Reply error: {err_msg}", level="warn", lane=lane, write_log=False)
            return {
                "ok": False, "reply": "", "model": res.get("model"), "mode": llm["mode"],
                "host": llm.get("host", "local"), "fallback_used": fell_back,
                "use_gpu": llm["use_gpu"], "truncated": bool(res.get("truncated")),
                "done_reason": res.get("done_reason"), "routing": route,
                "error": err_msg, "proposal": None, "tool_results": [], "client_actions": [],
            }
        reply = res.get("content") or ""
        tool_results: List[Dict[str, Any]] = []
        client_actions: List[Dict[str, Any]] = []

        # Execute tool calls; in Design Mode, feed read-only lookup/diagnosis results back for synthesis (max 2 rounds).
        max_rounds = 2 if is_design_mode else 1
        for round_idx in range(max_rounds):
            parsed_calls = PilotToolExecutor.parse_tool_calls(reply, res.get("tool_calls"))
            if not parsed_calls:
                break
            round_results: List[Dict[str, Any]] = []
            for tc in parsed_calls[:4]:
                t_res = PilotToolExecutor.execute_tool(
                    name=tc["name"], args=tc["args"], supervisor=self, lane=lane, graph_context=gctx,
                )
                tool_results.append(t_res)
                round_results.append(t_res)
                client_actions.extend(t_res.get("actions") or [])
            has_lookup = any(tc["name"] in DESIGN_READONLY_TOOLS for tc in parsed_calls[:4])
            if not (is_design_mode and has_lookup and round_idx + 1 < max_rounds):
                break
            if reply.strip():
                msgs.append({"role": "assistant", "content": reply})
            for tr in round_results:
                compact_payload = json.dumps(tr, ensure_ascii=False)[:3600]
                msgs.append({"role": "tool", "name": str(tr.get("tool") or "tool"), "content": compact_payload})
            followup = OllamaCpuClient.chat(
                ollama_url=llm.get("ollama_url") or cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=llm["model"],
                messages=msgs,
                ram_sweep=llm["ram_sweep"], timeout=180.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=chat_num_ctx,
                num_predict=chat_num_predict,
                use_gpu=llm["use_gpu"], keep_alive=llm["keep_alive"], tools=active_tools,
                think=chat_think,
                is_remote=bool(llm.get("is_remote")),
            )
            if not followup.get("ok"):
                break
            res = followup
            reply = res.get("content") or ""
        if tool_results and not reply.strip():
            reply = "\n".join(str(tr.get("summary") or tr.get("error") or tr.get("tool")) for tr in tool_results)
        proposal = _extract_json_object(reply)
        if proposal and not any(k in proposal for k in ("positive", "negative", "regional")):
            proposal = None
        if proposal is None:
            for tr in tool_results:
                if isinstance(tr, dict) and tr.get("tool") == "diagnose_generation" and isinstance(tr.get("fix_it_bundle"), dict):
                    proposal = tr["fix_it_bundle"]
                    break
        if proposal and active_triggers and proposal.get("proposal_type") != "fix_it_bundle":
            if isinstance(proposal.get("positive"), str):
                proposal["positive"], _ = strip_duplicate_lora_triggers(proposal["positive"], active_triggers)
            if isinstance(proposal.get("regional"), dict):
                for rk, rv in list(proposal["regional"].items()):
                    if isinstance(rv, str):
                        proposal["regional"][rk], _ = strip_duplicate_lora_triggers(rv, active_triggers)
        spoken = sanitize_spoken_reply(reply)
        triggers_gen = any(
            isinstance(a, dict) and str(a.get("type") or "") in (
                "queue_prompt", "run_ref_sheet", "run_ab_lane_battle", "run_mugshot_batch", "ref_sheet_batch"
            )
            for a in client_actions
        )
        vram_handoff = None
        if triggers_gen:
            vram_handoff = self.handle_queue_auto_swap()
        routed_model_name = str(res.get("model") or llm.get("model") or "").strip()
        routed_host = str(llm.get("host") or "local").strip().lower()
        routed_mode = str(llm.get("mode") or "run").strip().lower()
        routed_size_tag = extract_model_size_tag(
            routed_model_name,
            fallback=("VRAM" if routed_mode == "design" else "CPU"),
        )
        routed_mode_pill = format_active_mode_pill(routed_mode, routed_model_name)
        if is_remote:
            preview = reply.replace("\n", " ").strip()
            if len(preview) > 220:
                preview = preview[:217] + "..."
            self.emit_event("COPILOT", preview or "(Empty reply)", lane=lane, write_log=False)
            self._broadcast_ws("ssg_assistant_remote_chat", {
                "source": source, "lane": int(lane), "message": clean_user, "reply": reply,
                "spoken_reply": spoken,
                "model": routed_model_name, "mode": routed_mode, "host": routed_host,
                "use_gpu": llm["use_gpu"],
                "active_host": routed_host,
                "active_mode": routed_mode,
                "active_model": routed_model_name,
                "active_model_size": routed_size_tag,
                "active_mode_pill": routed_mode_pill,
                "proposal": proposal,
                "tool_results": tool_results, "client_actions": client_actions,
                "triggers_generation": triggers_gen,
                "ts": datetime.now().strftime("%H:%M:%S"),
            })
        else:
            host_lbl = "CLOUD" if routed_host == "cloud" else "LOCAL"
            mode_lbl = "VRAM" if llm["use_gpu"] else "CPU"
            self.emit_event(
                "COPILOT",
                f"Co-Pilot reply from {routed_model_name} [{host_lbl} · {mode_lbl} · {route.get('bucket')}] ({len(reply)} chars).",
                lane=lane,
                write_log=False,
            )
        return {
            "ok": True, "deferred": False, "needs_confirm": False,
            "reply": reply, "spoken_reply": spoken, "model": routed_model_name, "mode": routed_mode,
            "host": routed_host, "fallback_used": fell_back,
            "active_host": routed_host, "active_mode": routed_mode,
            "active_model": routed_model_name, "active_model_size": routed_size_tag,
            "active_mode_pill": routed_mode_pill,
            "use_gpu": llm["use_gpu"], "routing": route, "truncated": bool(res.get("truncated")),
            "done_reason": res.get("done_reason"), "error": None, "proposal": proposal,
            "tool_results": tool_results, "client_actions": client_actions,
            "triggers_generation": triggers_gen, "vram_handoff": vram_handoff,
        }

    def get_pending_interaction(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            pending = self._pending_interaction
            if isinstance(pending, dict):
                if (time.time() - float(pending.get("created_at", 0.0) or 0.0)) > 600.0:
                    self._pending_interaction = None
                    return None
                return copy.deepcopy(pending)
            return None

    def set_pending_interaction(self, pending: Optional[Dict[str, Any]]) -> None:
        with self._lock:
            if isinstance(pending, dict):
                entry = copy.deepcopy(pending)
                entry.setdefault("created_at", time.time())
                self._pending_interaction = entry
            else:
                self._pending_interaction = None

    def clear_pending_interaction(self) -> None:
        with self._lock:
            self._pending_interaction = None

    def capture_assistant_config_override(
        self,
        desired_updates: Dict[str, Any],
        intent: str = "",
        command_id: str = "",
    ) -> Dict[str, Any]:
        """
        Diff-only snapshot & apply for command-driven assistant config overrides.
        Keys already matching `desired_updates` are neither snapshotted nor re-applied.
        Returns the diff map `{key: prior_value}` for keys that actually changed.
        """
        if not isinstance(desired_updates, dict) or not desired_updates:
            return {}
        with self._lock:
            if self._active_command_snapshot is None or self._active_command_snapshot.restored:
                self._active_command_snapshot = CommandOverrideSnapshot(
                    snapshot_id=command_id or f"snap_{int(time.time() * 1000)}",
                    intent=intent or "command",
                )
            changed_prev, to_apply = self._active_command_snapshot.record_diff(
                self._config,
                desired_updates,
                allowed_keys=DEFAULT_ASSISTANT_CONFIG,
            )
            if not self._active_command_snapshot.entries:
                self._active_command_snapshot = None
        if to_apply:
            self.update_config(to_apply, persist=False)
        return changed_prev

    def restore_command_config_snapshot(
        self,
        snapshot_id: Optional[str] = None,
        clear_only: bool = False,
    ) -> Dict[str, Any]:
        """
        Restores only snapshotted assistant config keys back to their pre-command values
        and clears the snapshot so it never leaks into later manual runs.
        """
        with self._lock:
            snap = self._active_command_snapshot
            if snap is None:
                return {"ok": True, "restored": {}, "cleared": False}
            if snapshot_id and snap.snapshot_id and str(snapshot_id) != str(snap.snapshot_id):
                return {"ok": True, "restored": {}, "cleared": False, "skipped": "snapshot_id_mismatch"}
            restore_map = snap.pop_restore_map()
            self._active_command_snapshot = None
        if restore_map and not clear_only:
            self.update_config(restore_map, persist=False)
        return {"ok": True, "restored": restore_map if not clear_only else {}, "cleared": True}

    def push_edit_undo_snapshot(
        self,
        lane: int = 1,
        reason: str = "",
        graph_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Stashes current prompt, selector chips, regional boxes, and LoRA stack state for quick undo."""
        target_lane = int(lane or 1)
        snap = self.get_bus_snapshot(lane=target_lane)
        gctx = graph_context if isinstance(graph_context, dict) else {}
        bus_lane = SSG_BACKEND_BUS.get(target_lane, {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        p_bus = bus_lane.get("prompting") if isinstance(bus_lane, dict) and isinstance(bus_lane.get("prompting"), dict) else {}
        l_bus = bus_lane.get("loras") if isinstance(bus_lane, dict) and isinstance(bus_lane.get("loras"), dict) else {}
        entry = {
            "id": f"undo_{int(time.time() * 1000)}_{len(self._edit_undo_stack)}",
            "lane": target_lane,
            "reason": str(reason or "assistant_edit"),
            "ts": time.time(),
            "positive_prompt": str(gctx.get("positive_prompt") if "positive_prompt" in gctx else snap.get("positive_prompt", "")),
            "negative_prompt": str(gctx.get("negative_prompt") if "negative_prompt" in gctx else snap.get("negative_prompt", "")),
            "regional_boxes": copy.deepcopy(gctx.get("regional_boxes") if "regional_boxes" in gctx else (snap.get("regional_boxes") or [])),
            "lip_service_selectors": copy.deepcopy(gctx.get("lip_service_selectors") or p_bus.get("lip_service_selectors") or {}),
            "lora_stack": copy.deepcopy(l_bus.get("stack") if isinstance(l_bus.get("stack"), list) else []),
            "regional_lora_stack": copy.deepcopy(l_bus.get("regional_stack") if isinstance(l_bus.get("regional_stack"), list) else []),
            "detailer_lora_stack": copy.deepcopy(l_bus.get("detailer_stack") if isinstance(l_bus.get("detailer_stack"), list) else []),
        }
        with self._lock:
            self._edit_undo_stack.append(entry)
            if len(self._edit_undo_stack) > 20:
                self._edit_undo_stack = self._edit_undo_stack[-20:]
        return entry

    def pop_edit_undo_snapshot(self, lane: Optional[int] = None, apply_to_bus: bool = True) -> Dict[str, Any]:
        """Restores the most recent stashed prompt/chip/LoRA snapshot back into bus + emits UI restore actions."""
        with self._lock:
            if not self._edit_undo_stack:
                return {"ok": False, "restored": False, "message": "Nothing to undo yet.", "actions": []}
            idx = len(self._edit_undo_stack) - 1
            if lane is not None:
                for i in range(len(self._edit_undo_stack) - 1, -1, -1):
                    if int(self._edit_undo_stack[i].get("lane", 1)) == int(lane):
                        idx = i
                        break
            entry = self._edit_undo_stack.pop(idx)

        target_lane = int(entry.get("lane", 1))
        if apply_to_bus and isinstance(SSG_BACKEND_BUS, dict):
            lane_dict = SSG_BACKEND_BUS.setdefault(target_lane, {})
            if isinstance(lane_dict, dict):
                p_bus = lane_dict.setdefault("prompting", {})
                if isinstance(p_bus, dict):
                    p_bus["positive_prompt"] = entry["positive_prompt"]
                    p_bus["negative_prompt"] = entry["negative_prompt"]
                    p_bus["regional_boxes"] = copy.deepcopy(entry["regional_boxes"])
                    p_bus["lip_service_selectors"] = copy.deepcopy(entry["lip_service_selectors"])
                l_bus = lane_dict.setdefault("loras", {})
                if isinstance(l_bus, dict):
                    l_bus["stack"] = copy.deepcopy(entry["lora_stack"])
                    l_bus["regional_stack"] = copy.deepcopy(entry["regional_lora_stack"])
                    l_bus["detailer_stack"] = copy.deepcopy(entry["detailer_lora_stack"])

        actions: List[Dict[str, Any]] = [
            {
                "type": "set_lip_prompt",
                "positive": entry["positive_prompt"],
                "negative": entry["negative_prompt"],
                "clear": True,
                "force_overwrite": True,
            }
        ]
        if entry.get("lip_service_selectors"):
            actions.append({
                "type": "set_lip_service_chips",
                "selections": copy.deepcopy(entry["lip_service_selectors"]),
                "clear_sections": ["base_mediums", "framing_ratios", "shot_framing", "vantage_composition", "lens_aperture"],
                "sync_deck_config": True,
            })
        return {
            "ok": True,
            "restored": True,
            "snapshot_id": entry["id"],
            "lane": target_lane,
            "reason": entry["reason"],
            "snapshot": entry,
            "message": f"Restored previous snapshot ({entry['reason']}) on Lane {target_lane}.",
            "actions": actions,
        }

    def execute_pipeline_command(
        self,
        command_text: str,
        lane: int = 1,
        source: str = "copilot",
        graph_context: Optional[Dict[str, Any]] = None,
        allow_prompt_overwrite: bool = False,
        broadcast: Optional[bool] = None,
    ) -> Dict[str, Any]:
        cmd = str(command_text or "").strip()
        bus_snap = self.get_bus_snapshot(lane=lane)
        gctx = graph_context if isinstance(graph_context, dict) else {}
        pending = self.get_pending_interaction()

        plan = None
        if pending is not None:
            followup_plan = PipelineCommandEngine.resolve_pending_interaction(
                pending=pending,
                command_text=cmd,
                lane=lane,
                bus_snap=bus_snap,
                graph_context=gctx,
                allow_prompt_overwrite=allow_prompt_overwrite,
            )
            if isinstance(followup_plan, dict) and followup_plan.get("matched"):
                plan = followup_plan
                if followup_plan.get("clear_pending", True) and not followup_plan.get("next_pending"):
                    self.clear_pending_interaction()
                elif isinstance(followup_plan.get("next_pending"), dict):
                    self.set_pending_interaction(followup_plan["next_pending"])

        if plan is None:
            plan = PipelineCommandEngine.parse_and_plan(
                command_text=cmd,
                lane=lane,
                bus_snap=bus_snap,
                graph_context=gctx,
                allow_prompt_overwrite=allow_prompt_overwrite,
            )
            if plan.get("matched"):
                if isinstance(plan.get("next_pending"), dict):
                    self.set_pending_interaction(plan["next_pending"])
                elif pending is not None and not plan.get("keep_pending", False):
                    self.clear_pending_interaction()
        if not plan.get("matched"):
            return plan

        if plan.get("intent") == "undo_last_edit":
            u_res = self.pop_edit_undo_snapshot(lane=lane, apply_to_bus=True)
            plan["ok"] = bool(u_res.get("ok"))
            plan["actions"] = list(u_res.get("actions") or [])
            plan["reply"] = str(u_res.get("message") or "Nothing to undo yet.")
            plan["spoken_reply"] = sanitize_spoken_reply(plan["reply"])
            plan["banner"] = "UNDONE" if u_res.get("restored") else "NOTHING TO UNDO"
            plan["undo_result"] = u_res
        elif plan.get("intent") == "fix_it_apply" and plan.get("actions"):
            self.push_edit_undo_snapshot(lane=lane, reason="fix_it_bundle", graph_context=gctx)

        plan.pop("next_pending", None)
        plan.pop("clear_pending", None)
        plan.pop("keep_pending", None)

        assistant_config_diff: Dict[str, Any] = {}
        for act in plan.get("actions") or []:
            if act.get("type") == "configure_assistant" and isinstance(act.get("config"), dict):
                changed_prev = self.capture_assistant_config_override(
                    act["config"],
                    intent=str(plan.get("intent") or ""),
                    command_id=str(plan.get("command_id") or ""),
                )
                for ck, cv in changed_prev.items():
                    if ck not in assistant_config_diff:
                        assistant_config_diff[ck] = cv
            elif act.get("type") == "set_assistant_mode":
                mode_res = self.set_assistant_mode(str(act.get("mode") or "run"), reason=f"command:{source}")
                plan["reply"] = mode_res.get("message") or plan.get("reply", "")
                plan["spoken_reply"] = sanitize_spoken_reply(plan["reply"])
                plan["ok"] = bool(mode_res.get("ok"))
                if not mode_res.get("ok"):
                    plan["banner"] = "DESIGN MODE NOT CONFIGURED"
            elif act.get("type") == "refresh_asset_index":
                if callable(get_asset_index):
                    stats = get_asset_index().delta_scan()
                    plan["index_stats"] = stats
                    plan["reply"] = (
                        f"Asset index refreshed: {stats.get('total', 0)} assets "
                        f"(+{stats.get('added', 0)} added, ~{stats.get('updated', 0)} updated, "
                        f"{stats.get('skipped', 0)} unchanged) in {stats.get('elapsed_ms', 0)}ms."
                    )
                    plan["spoken_reply"] = sanitize_spoken_reply(f"Asset index refreshed with {stats.get('total', 0)} assets.")
                    self._broadcast_state()

        if assistant_config_diff:
            plan["assistant_config_diff"] = assistant_config_diff
            plan["snapshot_id"] = str(plan.get("command_id") or "")

        plan["spoken_reply"] = sanitize_spoken_reply(plan.get("spoken_reply") or plan.get("reply") or "")
        src_low = str(source or "copilot").strip().lower()
        is_remote = src_low in ("mobile_voice", "remote", "voice_relay")
        if is_remote and cmd:
            self.emit_event("PHONE", f"\"{cmd}\"", lane=lane, write_log=False)

        tag = "VOICE CMD" if "voice" in src_low else "COMMAND"
        summary = f"[{plan.get('intent', 'cmd').upper()}] ({source}) \"{cmd}\" -> {plan.get('reply', '')}"
        with self._lock:
            self._logger.append_event(
                tag,
                summary,
                details=json.dumps({"intent": plan.get("intent"), "actions": plan.get("actions")}, indent=2),
                lane=lane,
            )
        self.emit_event(
            tag,
            plan.get("reply") or f"Executed {plan.get('intent')}",
            banner=plan.get("banner") or self._compute_idle_banner()[0],
            level="warn" if plan.get("generator_protected") else "armed",
            lane=lane,
            write_log=False,
        )

        triggers_gen = any(
            isinstance(a, dict) and str(a.get("type") or "") in (
                "queue_prompt", "run_ref_sheet", "run_ab_lane_battle", "run_mugshot_batch", "ref_sheet_batch"
            )
            for a in (plan.get("actions") or [])
        )
        plan["triggers_generation"] = triggers_gen
        if triggers_gen:
            plan["vram_handoff"] = self.handle_queue_auto_swap()

        should_broadcast = bool(broadcast) if broadcast is not None else is_remote
        if should_broadcast:
            self._broadcast_ws("ssg_assistant_remote_command", {
                "command_id": plan.get("command_id"),
                "source": source,
                "command": cmd,
                "lane": int(lane),
                "plan": plan,
                "triggers_generation": triggers_gen,
                "ts": datetime.now().strftime("%H:%M:%S"),
            })
        return plan
