# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/smart_assistant.py
# Status: Wireless Staged Vision/Workflow Supervisor Orchestrator.
#         Core helpers, Ollama/Voice clients, PromptTranslator, PilotToolExecutor,
#         PipelineCommandEngine, Mobile Voice UI, and HTTP route handlers live
#         under modules/assistant_engines/ and are re-exported here for 100%
#         backward compatibility.
# ==========================================================================

from __future__ import annotations

import copy
import gc
import json
import os
import re
import socket
import subprocess
import threading
import time
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import torch
except ImportError:
    torch = None

try:
    import server
except ImportError:
    server = None

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from aiohttp import web
except ImportError:
    web = None

try:
    from ssg_prompt_core import SSG_BACKEND_BUS, get_user_ssg_dir, parse_bus_lane
except ImportError:
    from data.core.ssg_prompt_core import SSG_BACKEND_BUS, get_user_ssg_dir, parse_bus_lane

try:
    from ssg_vram_lock import get_overseer_vram_lock, invalidate_vram_lock_cache
except ImportError:
    try:
        from data.core.ssg_vram_lock import get_overseer_vram_lock, invalidate_vram_lock_cache
    except ImportError:
        def get_overseer_vram_lock(**_kwargs):
            return {"locked": False, "model": "", "vram_mb": 0, "reason": "Idle"}

        def invalidate_vram_lock_cache():
            return None

try:
    from .assistant_asset_index import AssistantAssetIndex, get_asset_index
except ImportError:
    try:
        from modules.assistant_asset_index import AssistantAssetIndex, get_asset_index
    except ImportError:
        AssistantAssetIndex = None
        get_asset_index = None

try:
    from .assistant_design_tools import (
        DESIGN_LOOKUP_TOOL_SCHEMAS,
        DESIGN_READONLY_TOOLS,
        build_design_mode_cheat_sheet,
        build_design_mode_system_prompt,
        build_fix_it_bundle,
        build_run_mode_system_prompt,
        clarify_ambiguous_asset_matches,
        diagnose_generation,
        lookup_model_matrix,
        lookup_node_info,
        lookup_rig_state,
        lookup_ssg_help,
        translate_casual_intent,
    )
except ImportError:
    from modules.assistant_design_tools import (
        DESIGN_LOOKUP_TOOL_SCHEMAS,
        DESIGN_READONLY_TOOLS,
        build_design_mode_cheat_sheet,
        build_design_mode_system_prompt,
        build_fix_it_bundle,
        build_run_mode_system_prompt,
        clarify_ambiguous_asset_matches,
        diagnose_generation,
        lookup_model_matrix,
        lookup_node_info,
        lookup_rig_state,
        lookup_ssg_help,
        translate_casual_intent,
    )

try:
    from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
    except ImportError:
        SSG_MODEL_MATRIX = {}

        def get_model_family_spec(_key):
            return None

try:
    from .assistant_engines import (
        ASSISTANT_MODE_OPTIONS,
        AW_BLUE,
        AW_RESET,
        BUCKET_ALWAYS_LARGE,
        BUCKET_ALWAYS_SMALL,
        BUCKET_PREFER_LARGE_FALLBACK_SMALL,
        BUCKET_PREFER_SMALL_UPGRADE_LARGE,
        COMPUTE_TARGET_OPTIONS,
        CPU_THREAD_MODE_OPTIONS,
        DEFAULT_ASSISTANT_CONFIG,
        MODEL_ROUTING_BUCKETS,
        PILOT_TOOL_SCHEMAS,
        PROMPT_ENHANCE_OPTIONS,
        RECOMMENDED_DESIGN_MODELS,
        RECOMMENDED_OLLAMA_MODEL,
        RECOMMENDED_RUN_MODELS,
        REF_SHEET_ANGLES,
        REF_SHEET_PRESET_PATH,
        STAGE_DEPTH_OPTIONS,
        STRICTNESS_OPTIONS,
        STRICTNESS_THRESHOLDS,
        TASK_HINT_BUCKET_MAP,
        VOICE_PROVIDER_OPTIONS,
        VRAM_HARD_CUTOFF_PCT,
        AssistantMarkdownLogger,
        CommandOverrideSnapshot,
        OllamaCpuClient,
        PilotToolExecutor,
        PipelineCommandEngine,
        PromptTranslator,
        RefSheetHelper,
        VoiceBridgeClient,
        _BOORU_QUALITY_NOISE_RE,
        _BOORU_TAG_FAMILIES,
        _BOORU_UNDERSCORE_RE,
        _CATFISHIN_DECK_FILES,
        _CATFISHIN_PARAM_TO_SECTION,
        _CHIP_CATALOG_CACHE,
        _DECKS_DIR,
        _DIT_PROSE_FAMILIES,
        _EXPLICIT_GEN_OVERRIDE_RE,
        _ILLUSTRIOUS_BOUNDARY_RE,
        _ILLUSTRIOUS_SUBSTRING_TOKENS,
        _LIP_CHIP_SECTIONS,
        _LOCAL_MODEL_FAMILY_CACHE,
        _MOBILE_VOICE_HEAD_HTML,
        _MOBILE_VOICE_SCRIPT_A,
        _MOBILE_VOICE_SCRIPT_B,
        _MODULE_ALIAS_MAP,
        _PIN_MAX_BOUND,
        _PIN_MIN_BOUND,
        _PIN_MIN_SEPARATION,
        _REF_SHEET_ANGLE_PREFIX_RE,
        _REF_SHEET_PRESET_CACHE,
        _SAFE_DATE_RE,
        _SAFE_HOUR_RE,
        _SAFE_MD_NAME_RE,
        _SAFE_SLUG_RE,
        _SOLO_BLEED_RE,
        _TRAILING_COUNTER_RE,
        _VLM_MODEL_HINTS,
        _VRAM_PCT_CACHE_LOCK,
        _VRAM_PCT_CACHE_TS,
        _VRAM_PCT_CACHE_VAL,
        _WEIGHT_PAREN_RE,
        _apply_pin_xy_to_box,
        _clamp_pin,
        _deck_files_signature,
        _depth_plane_from_rank,
        _depth_rank_from_box,
        _encode_rgb_np_to_b64_jpeg,
        _extract_json_object,
        _kw_matches_probe,
        _load_deck_json,
        _matches_illustrious_tokens,
        _resolve_box_pin_xy,
        _resolve_chip_in_section,
        _resolve_model_family_from_local_metadata,
        _resolve_unique_ref_sheet_folder,
        _safe_slug,
        _set_box_depth_rank,
        _sniff_matrix_family,
        _tensor_or_np_to_rgb_np,
        bind_assistant_routes,
        build_catfishin_chip_tool_schema,
        build_lip_service_chip_tool_schema,
        build_mobile_voice_relay_html,
        build_pack2_architecture_cheat_sheet,
        build_ref_sheet_execution_plan,
        check_copycat_readiness,
        classify_routing_bucket,
        collect_active_lora_triggers,
        collect_expected_lora_triggers,
        compile_prompt_bundle,
        extract_model_size_tag,
        format_active_mode_pill,
        get_active_pilot_tool_schemas,
        get_assistant_config_path,
        get_assistant_logs_root,
        get_comfy_queue_counts,
        get_legacy_assistant_config_path,
        get_live_vram_usage_pct,
        get_ref_sheets_root,
        invalidate_vram_pct_cache,
        is_comfy_queue_busy,
        load_catfishin_chip_catalog,
        load_layman_aliases,
        load_lip_service_chip_catalog,
        load_ref_sheet_angle_presets,
        matches_generator_intent,
        matches_mugshot_intent,
        matches_ref_sheet_intent,
        normalize_layman_text,
        plan_generator_command,
        plan_mugshot_edit,
        plan_ref_sheet,
        resolve_model_family_key,
        resolve_ref_sheet_dialect_key,
        resolve_remote_target,
        route_model_for_task,
        sanitize_spoken_reply,
        strip_duplicate_lora_triggers,
    )
except ImportError:
    from modules.assistant_engines import (
        ASSISTANT_MODE_OPTIONS,
        AW_BLUE,
        AW_RESET,
        BUCKET_ALWAYS_LARGE,
        BUCKET_ALWAYS_SMALL,
        BUCKET_PREFER_LARGE_FALLBACK_SMALL,
        BUCKET_PREFER_SMALL_UPGRADE_LARGE,
        COMPUTE_TARGET_OPTIONS,
        CPU_THREAD_MODE_OPTIONS,
        DEFAULT_ASSISTANT_CONFIG,
        MODEL_ROUTING_BUCKETS,
        PILOT_TOOL_SCHEMAS,
        PROMPT_ENHANCE_OPTIONS,
        RECOMMENDED_DESIGN_MODELS,
        RECOMMENDED_OLLAMA_MODEL,
        RECOMMENDED_RUN_MODELS,
        REF_SHEET_ANGLES,
        REF_SHEET_PRESET_PATH,
        STAGE_DEPTH_OPTIONS,
        STRICTNESS_OPTIONS,
        STRICTNESS_THRESHOLDS,
        TASK_HINT_BUCKET_MAP,
        VOICE_PROVIDER_OPTIONS,
        VRAM_HARD_CUTOFF_PCT,
        AssistantMarkdownLogger,
        CommandOverrideSnapshot,
        OllamaCpuClient,
        PilotToolExecutor,
        PipelineCommandEngine,
        PromptTranslator,
        RefSheetHelper,
        VoiceBridgeClient,
        _BOORU_QUALITY_NOISE_RE,
        _BOORU_TAG_FAMILIES,
        _BOORU_UNDERSCORE_RE,
        _CATFISHIN_DECK_FILES,
        _CATFISHIN_PARAM_TO_SECTION,
        _CHIP_CATALOG_CACHE,
        _DECKS_DIR,
        _DIT_PROSE_FAMILIES,
        _EXPLICIT_GEN_OVERRIDE_RE,
        _ILLUSTRIOUS_BOUNDARY_RE,
        _ILLUSTRIOUS_SUBSTRING_TOKENS,
        _LIP_CHIP_SECTIONS,
        _LOCAL_MODEL_FAMILY_CACHE,
        _MOBILE_VOICE_HEAD_HTML,
        _MOBILE_VOICE_SCRIPT_A,
        _MOBILE_VOICE_SCRIPT_B,
        _MODULE_ALIAS_MAP,
        _PIN_MAX_BOUND,
        _PIN_MIN_BOUND,
        _PIN_MIN_SEPARATION,
        _REF_SHEET_ANGLE_PREFIX_RE,
        _REF_SHEET_PRESET_CACHE,
        _SAFE_DATE_RE,
        _SAFE_HOUR_RE,
        _SAFE_MD_NAME_RE,
        _SAFE_SLUG_RE,
        _SOLO_BLEED_RE,
        _TRAILING_COUNTER_RE,
        _VLM_MODEL_HINTS,
        _VRAM_PCT_CACHE_LOCK,
        _VRAM_PCT_CACHE_TS,
        _VRAM_PCT_CACHE_VAL,
        _WEIGHT_PAREN_RE,
        _apply_pin_xy_to_box,
        _clamp_pin,
        _deck_files_signature,
        _depth_plane_from_rank,
        _depth_rank_from_box,
        _encode_rgb_np_to_b64_jpeg,
        _extract_json_object,
        _kw_matches_probe,
        _load_deck_json,
        _matches_illustrious_tokens,
        _resolve_box_pin_xy,
        _resolve_chip_in_section,
        _resolve_model_family_from_local_metadata,
        _resolve_unique_ref_sheet_folder,
        _safe_slug,
        _set_box_depth_rank,
        _sniff_matrix_family,
        _tensor_or_np_to_rgb_np,
        bind_assistant_routes,
        build_catfishin_chip_tool_schema,
        build_lip_service_chip_tool_schema,
        build_mobile_voice_relay_html,
        build_pack2_architecture_cheat_sheet,
        build_ref_sheet_execution_plan,
        check_copycat_readiness,
        classify_routing_bucket,
        collect_active_lora_triggers,
        collect_expected_lora_triggers,
        compile_prompt_bundle,
        extract_model_size_tag,
        format_active_mode_pill,
        get_active_pilot_tool_schemas,
        get_assistant_config_path,
        get_assistant_logs_root,
        get_comfy_queue_counts,
        get_legacy_assistant_config_path,
        get_live_vram_usage_pct,
        get_ref_sheets_root,
        invalidate_vram_pct_cache,
        is_comfy_queue_busy,
        load_catfishin_chip_catalog,
        load_layman_aliases,
        load_lip_service_chip_catalog,
        load_ref_sheet_angle_presets,
        matches_generator_intent,
        matches_mugshot_intent,
        matches_ref_sheet_intent,
        normalize_layman_text,
        plan_generator_command,
        plan_mugshot_edit,
        plan_ref_sheet,
        resolve_model_family_key,
        resolve_ref_sheet_dialect_key,
        resolve_remote_target,
        route_model_for_task,
        sanitize_spoken_reply,
        strip_duplicate_lora_triggers,
    )


# ==========================================================================
# 1. STAGED VISION & WORKFLOW SUPERVISOR SINGLETON
# ==========================================================================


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

_RELAY_URL_CACHE_LOCK = threading.Lock()
_RELAY_URL_CACHE: Dict[int, Tuple[float, str, str]] = {}
_RELAY_URL_CACHE_TTL_SEC = 60.0
_TS_SERVE_HEADER_RE = re.compile(r"^\s*(https://[a-zA-Z0-9.-]+\.ts\.net(?::\d+)?)\b", re.IGNORECASE)
_TS_SERVE_PROXY_RE = re.compile(r"^\s*\|--\s*(\S+)\s+proxy\s+https?://([^/\s:]+)(?::(\d+))?", re.IGNORECASE)


def _resolve_comfy_port(request: Any = None) -> int:
    try:
        if request is not None:
            url_obj = getattr(request, "url", None)
            req_port = getattr(url_obj, "port", None)
            if req_port:
                return int(req_port)
    except Exception:
        pass
    try:
        if server is not None and getattr(server, "PromptServer", None) is not None:
            inst = getattr(server.PromptServer, "instance", None)
            srv_port = getattr(inst, "port", None) if inst is not None else None
            if srv_port:
                return int(srv_port)
    except Exception:
        pass
    return 8188


def _detect_tailscale_https_base(port: int, timeout: float = 1.5) -> Optional[str]:
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        proc = subprocess.run(
            ["tailscale", "serve", "status"],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=creationflags,
        )
        if proc.returncode == 0 and proc.stdout:
            current_base: Optional[str] = None
            root_fallback_base: Optional[str] = None
            for line in proc.stdout.splitlines():
                hdr = _TS_SERVE_HEADER_RE.match(line)
                if hdr:
                    current_base = hdr.group(1).rstrip("/")
                    continue
                if current_base:
                    prx = _TS_SERVE_PROXY_RE.match(line)
                    if prx:
                        mount_path = prx.group(1).strip()
                        target_host = prx.group(2).strip().lower()
                        target_port = int(prx.group(3)) if prx.group(3) else 80
                        if mount_path == "/" and target_port == int(port) and target_host in ("127.0.0.1", "localhost", "::1", "0.0.0.0"):
                            return current_base
                        if mount_path == "/" and target_port == int(port) and root_fallback_base is None:
                            root_fallback_base = current_base
            if root_fallback_base:
                return root_fallback_base
    except Exception:
        pass

    try:
        proc = subprocess.run(
            ["tailscale", "status", "--json"],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=creationflags,
        )
        if proc.returncode == 0 and proc.stdout:
            data = json.loads(proc.stdout)
            if str(data.get("BackendState") or "") == "Running":
                dns_name = str(((data.get("Self") or {}).get("DNSName")) or "").strip().rstrip(".")
                if dns_name.lower().endswith(".ts.net"):
                    # Only return a .ts.net URL from status --json when Tailscale itself reports active Serve config
                    # matching this port; otherwise fall back to LAN so the URL is immediately reachable.
                    return None
    except Exception:
        pass
    return None


def _detect_lan_ipv4_or_hostname() -> str:
    for probe_host in ("192.168.1.1", "10.0.0.1", "8.8.8.8"):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.25)
            sock.connect((probe_host, 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                return ip
        except Exception:
            pass
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass
    try:
        hostname = socket.gethostname()
        _, _, addrs = socket.gethostbyname_ex(hostname)
        for ip in addrs:
            if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                return ip
        if hostname:
            return hostname
    except Exception:
        pass
    return "localhost"


def _detect_mobile_voice_relay_url(request: Any = None, force_refresh: bool = False) -> Tuple[str, str]:
    """Detects the best reachable Mobile Voice Relay URL.
    Returns (url, source) where source is 'tailscale' or 'lan'.
    """
    port = _resolve_comfy_port(request)
    now = time.monotonic()
    if not force_refresh:
        with _RELAY_URL_CACHE_LOCK:
            cached = _RELAY_URL_CACHE.get(port)
            if cached and (now - cached[0]) < _RELAY_URL_CACHE_TTL_SEC:
                return cached[1], cached[2]

    ts_base = _detect_tailscale_https_base(port=port)
    if ts_base:
        url = f"{ts_base}/ssg/assistant/voice"
        source = "tailscale"
    else:
        host = _detect_lan_ipv4_or_hostname()
        url = f"http://{host}:{port}/ssg/assistant/voice"
        source = "lan"

    with _RELAY_URL_CACHE_LOCK:
        _RELAY_URL_CACHE[port] = (now, url, source)
    return url, source


class SmartAssistantSupervisor:
    """
    Zero-overhead wireless supervisor. When `active` is False (HUD `A` OFF),
    all hooks short-circuit immediately with zero memory allocations or model loads.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._config: Dict[str, Any] = dict(DEFAULT_ASSISTANT_CONFIG)
        self._terminal_lines: List[Dict[str, Any]] = []
        self._max_terminal_lines = 160
        self._banner_state: str = "STANDBY — DISARMED"
        self._banner_level: str = "idle"
        self._last_error: Optional[Dict[str, Any]] = None
        self._run_vlm_state: Dict[int, Dict[str, Any]] = {}
        self._comfy_running: bool = False
        self._handoff_reload_model: str = ""
        self._vram_cutoff_active: bool = False
        self._remote_fallback_active: bool = False
        self._manual_run_lock: bool = False
        self._pending_interaction: Optional[Dict[str, Any]] = None
        self._active_command_snapshot: Optional[CommandOverrideSnapshot] = None
        self._edit_undo_stack: List[Dict[str, Any]] = []
        self._logger = AssistantMarkdownLogger()
        self._load_persisted_config()
        self._reconcile_idle_mode_locked()
        self._config["active"] = False

    def _reconcile_idle_mode_locked(self) -> None:
        """
        Boot & crash-recovery invariant:
        Never auto-load or auto-switch into Design Mode (8B VRAM).
        Smart Assistant always stays in Run Mode (unloaded by default) until
        the user explicitly switches to Design Mode while ComfyUI is idle.
        """
        self._config["assistant_mode"] = "run"
        self._handoff_reload_model = ""

    def _enforce_vram_hard_cutoff(self, context: str = "ollama", lane: int = 1) -> Tuple[bool, Optional[float]]:
        """
        Enforces the 95% VRAM hard cutoff.
        When live VRAM >= VRAM_HARD_CUTOFF_PCT:
        - Immediately unloads all resident Ollama models (keep_alive: 0) & clears Overseer lock.
        - Forces assistant_mode back to 'run' (never reloads 8B/design_model).
        - Logs at most ONE concise note per state transition into cutoff.
        Returns (cutoff_active, vram_pct).
        """
        vram_pct = get_live_vram_usage_pct()
        if vram_pct is None or vram_pct < VRAM_HARD_CUTOFF_PCT:
            with self._lock:
                self._vram_cutoff_active = False
            return False, vram_pct

        with self._lock:
            was_cutoff = self._vram_cutoff_active
            self._vram_cutoff_active = True
            self._handoff_reload_model = ""
            cfg = dict(self._config)
            if str(self._config.get("assistant_mode") or "run").strip().lower() == "design":
                self._config["assistant_mode"] = "run"
                self._save_persisted_config()
            ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434")
            design_model = str(cfg.get("design_model") or "").strip()
            overseer_url = str(cfg.get("voice_server_url") or "")

        OllamaCpuClient.unload_design_model_for_queue(
            ollama_url=ollama_url,
            model_name=design_model,
            use_overseer_bridge=True,
            overseer_url=overseer_url,
        )
        if not was_cutoff:
            self.emit_event(
                "VRAM",
                f"VRAM {vram_pct:.1f}% >= {VRAM_HARD_CUTOFF_PCT:.0f}% cutoff ({context}) — unloaded Ollama; running Python-only safety passes.",
                banner=f"VRAM GUARD {vram_pct:.0f}% • PYTHON ONLY",
                level="warn",
                lane=lane,
                write_log=False,
            )
        return True, vram_pct

    def _load_persisted_config(self) -> None:
        path = get_assistant_config_path()
        if not os.path.isfile(path):
            legacy = get_legacy_assistant_config_path()
            if os.path.isfile(legacy):
                path = legacy
            else:
                return
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                saved = json.load(fh)
            if isinstance(saved, dict):
                for k in DEFAULT_ASSISTANT_CONFIG:
                    if k != "active" and k in saved:
                        self._config[k] = saved[k]
                if not str(self._config.get("ollama_model") or "").strip():
                    self._config["ollama_model"] = RECOMMENDED_OLLAMA_MODEL
                self._config["compute_target"] = "CPU Only (Zero VRAM)"
                if str(self._config.get("cpu_thread_mode") or "").strip().lower() not in CPU_THREAD_MODE_OPTIONS:
                    self._config["cpu_thread_mode"] = "physical"
                if str(self._config.get("assistant_mode") or "").strip().lower() not in ASSISTANT_MODE_OPTIONS:
                    self._config["assistant_mode"] = "run"
                if not str(self._config.get("design_model") or "").strip():
                    self._config["design_model"] = ""
                    self._config["assistant_mode"] = "run"
                for rk in ("remote_ollama_url", "remote_ollama_model", "remote_design_model"):
                    self._config[rk] = str(self._config.get(rk) or "").strip()
        except Exception:
            pass

    def _save_persisted_config(self) -> None:
        path = get_assistant_config_path()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            to_save = {k: v for k, v in self._config.items() if k != "active"}
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(to_save, fh, indent=2)
        except Exception:
            pass

    @property
    def is_active_and_armed(self) -> bool:
        with self._lock:
            return bool(self._config.get("active", False) and self._config.get("armed", True))

    def get_config(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._config)

    def _compute_idle_banner(self) -> Tuple[str, str]:
        cfg = self._config
        if not cfg.get("active", False):
            return "STANDBY — UNMOUNTED", "idle"
        if not cfg.get("armed", True):
            return "BYPASSED — SUPERVISOR PAUSED", "bypass"
        active_llm = self.resolve_active_llm_params(allow_design_vram=True, prefer_remote=True, respect_fallback=True)
        host_lbl = "CLOUD" if active_llm.get("host") == "cloud" else "LOCAL"
        mode_lbl = "DESIGN" if active_llm.get("mode") == "design" else "RUN"
        size_tag = extract_model_size_tag(
            active_llm.get("model", ""),
            fallback=("VRAM" if active_llm.get("mode") == "design" else "CPU"),
        )
        level = "inspect" if active_llm.get("mode") == "design" else "armed"
        return f"{host_lbl} • {mode_lbl} • {size_tag}", level

    def clear_remote_fallback(self) -> None:
        with self._lock:
            self._remote_fallback_active = False
            self._banner_state, self._banner_level = self._compute_idle_banner()
        self._broadcast_state()

    @staticmethod
    def is_design_mode_active(cfg: Dict[str, Any]) -> bool:
        return (
            str(cfg.get("assistant_mode") or "run").strip().lower() == "design"
            and bool(str(cfg.get("design_model") or "").strip())
        )

    def resolve_active_llm_params(
        self,
        allow_design_vram: bool = True,
        prefer_remote: bool = True,
        respect_fallback: bool = False,
    ) -> Dict[str, Any]:
        """Resolves active Ollama host, URL, model, GPU/CPU execution mode, and keep_alive policy."""
        cfg = self.get_config()
        if prefer_remote:
            remote = resolve_remote_target(cfg)
            if remote is not None and not (respect_fallback and self._remote_fallback_active):
                return remote
        local_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip() or "http://127.0.0.1:11434"
        design_model = str(cfg.get("design_model") or "").strip()
        local_design_ready = (
            allow_design_vram
            and bool(design_model)
            and not self._comfy_running
            and not self._vram_cutoff_active
            and (
                self.is_design_mode_active(cfg)
                or (bool(cfg.get("auto_swap_on_queue", True)) and not self._manual_run_lock)
            )
        )
        if local_design_ready:
            return {
                "host": "local",
                "is_remote": False,
                "ollama_url": local_url,
                "mode": "design",
                "model": design_model,
                "use_gpu": True,
                "keep_alive": str(cfg.get("design_keep_alive") or "5m").strip() or "5m",
                "ram_sweep": False,
            }
        return {
            "host": "local",
            "is_remote": False,
            "ollama_url": local_url,
            "mode": "run",
            "model": str(cfg.get("ollama_model") or RECOMMENDED_OLLAMA_MODEL).strip() or RECOMMENDED_OLLAMA_MODEL,
            "use_gpu": False,
            "keep_alive": 0 if bool(cfg.get("ram_sweep_enabled", True)) else "2m",
            "ram_sweep": bool(cfg.get("ram_sweep_enabled", True)),
        }

    def resolve_routed_llm_params(
        self,
        user_message: str = "",
        *,
        task_hint: Optional[str] = None,
        bucket: Optional[str] = None,
        comfy_busy: Optional[bool] = None,
        force_small: bool = False,
        prefer_remote: bool = True,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Remote-first + Local-fallback model router.
        - When `remote_ollama_url` is configured (with `remote_design_model` or `remote_ollama_model`),
          routes directly to the remote host with ZERO ComfyUI busy/VRAM gating or 4-bucket deferrals.
        - Otherwise applies ComfyUI-queue-aware 4-bucket routing to the Local endpoint, strictly
          guaranteeing the Local Design model is never loaded into GPU VRAM while ComfyUI is busy
          or the VRAM hard cutoff is active.
        """
        cfg = self.get_config()
        design_model = str(cfg.get("design_model") or "").strip()
        allow_auto_upgrade = bool(cfg.get("auto_swap_on_queue", True)) or self.is_design_mode_active(cfg)

        if prefer_remote:
            remote = resolve_remote_target(cfg)
            if remote is not None:
                if remote["mode"] == "design":
                    route = route_model_for_task(
                        user_message=user_message,
                        task_hint=task_hint,
                        bucket=bucket,
                        comfy_busy=bool(comfy_busy) if comfy_busy is not None else False,
                        has_design_model=bool(design_model),
                        allow_auto_upgrade=allow_auto_upgrade,
                        vram_locked=False,
                        force_small=bool(force_small),
                        remote_available=True,
                        remote_has_design=True,
                    )
                    route["queue"] = {"queue_running": 0, "queue_pending": 0, "busy": False, "source": "remote_bypass"}
                    return remote, route

                # Remote has only a small model (remote_design_model is blank).
                # If a local Design model is configured and auto-upgrade is allowed,
                # check ComfyUI queue + VRAM cutoff and swap to local Design for large tasks.
                if design_model and allow_auto_upgrade:
                    if comfy_busy is None:
                        busy_now, queue_info = is_comfy_queue_busy(supervisor=self)
                    else:
                        busy_now = bool(comfy_busy)
                        queue_info = {
                            "queue_running": 1 if busy_now else 0,
                            "queue_pending": 0,
                            "busy": busy_now,
                            "source": "override",
                        }
                    vram_locked = bool(self._vram_cutoff_active)
                    if not busy_now:
                        cutoff, _ = self._enforce_vram_hard_cutoff(context="resolve_routed_llm_params")
                        vram_locked = bool(cutoff or self._vram_cutoff_active)
                    local_route = route_model_for_task(
                        user_message=user_message,
                        task_hint=task_hint,
                        bucket=bucket,
                        comfy_busy=busy_now,
                        has_design_model=bool(design_model),
                        allow_auto_upgrade=allow_auto_upgrade,
                        vram_locked=vram_locked,
                        force_small=bool(force_small),
                        remote_available=False,
                    )
                    local_route["queue"] = queue_info
                    if local_route.get("model_tier") == "large" and not busy_now and not vram_locked:
                        local_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip() or "http://127.0.0.1:11434"
                        local_route["reason"] = f"remote_small_to_local_design: {local_route.get('reason', '')}"
                        llm = {
                            "host": "local",
                            "is_remote": False,
                            "ollama_url": local_url,
                            "mode": "design",
                            "model": design_model,
                            "use_gpu": True,
                            "keep_alive": str(cfg.get("design_keep_alive") or "5m").strip() or "5m",
                            "ram_sweep": False,
                        }
                        return llm, local_route
                    route = route_model_for_task(
                        user_message=user_message,
                        task_hint=task_hint,
                        bucket=bucket,
                        comfy_busy=busy_now,
                        has_design_model=bool(design_model),
                        allow_auto_upgrade=allow_auto_upgrade,
                        vram_locked=vram_locked,
                        force_small=bool(force_small),
                        remote_available=True,
                        remote_has_design=False,
                    )
                    route["queue"] = queue_info
                    return remote, route

                route = route_model_for_task(
                    user_message=user_message,
                    task_hint=task_hint,
                    bucket=bucket,
                    comfy_busy=bool(comfy_busy) if comfy_busy is not None else False,
                    has_design_model=bool(design_model),
                    allow_auto_upgrade=allow_auto_upgrade,
                    vram_locked=False,
                    force_small=bool(force_small),
                    remote_available=True,
                    remote_has_design=False,
                )
                route["queue"] = {"queue_running": 0, "queue_pending": 0, "busy": False, "source": "remote_bypass"}
                return remote, route

        if comfy_busy is None:
            busy_now, queue_info = is_comfy_queue_busy(supervisor=self)
        else:
            busy_now = bool(comfy_busy)
            queue_info = {
                "queue_running": 1 if busy_now else 0,
                "queue_pending": 0,
                "busy": busy_now,
                "source": "override",
            }
        vram_locked = bool(self._vram_cutoff_active)
        if not busy_now and design_model and allow_auto_upgrade:
            cutoff, _ = self._enforce_vram_hard_cutoff(context="resolve_routed_llm_params")
            vram_locked = bool(cutoff or self._vram_cutoff_active)
        route = route_model_for_task(
            user_message=user_message,
            task_hint=task_hint,
            bucket=bucket,
            comfy_busy=busy_now,
            has_design_model=bool(design_model),
            allow_auto_upgrade=allow_auto_upgrade,
            vram_locked=vram_locked,
            force_small=bool(force_small),
            remote_available=False,
        )
        route["queue"] = queue_info

        local_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").strip() or "http://127.0.0.1:11434"
        if route.get("model_tier") == "large" and design_model and not busy_now and not vram_locked:
            llm = {
                "host": "local",
                "is_remote": False,
                "ollama_url": local_url,
                "mode": "design",
                "model": design_model,
                "use_gpu": True,
                "keep_alive": str(cfg.get("design_keep_alive") or "5m").strip() or "5m",
                "ram_sweep": False,
            }
        else:
            llm = self.resolve_active_llm_params(allow_design_vram=False, prefer_remote=False)
        return llm, route

    def set_assistant_mode(self, mode: str, reason: str = "manual", unload_on_run: bool = True) -> Dict[str, Any]:
        target_mode = str(mode or "run").strip().lower()
        if target_mode not in ASSISTANT_MODE_OPTIONS:
            return {"ok": False, "mode": self.get_config().get("assistant_mode", "run"), "message": f"Invalid mode '{mode}'."}
        cfg = self.get_config()
        design_model = str(cfg.get("design_model") or "").strip()
        if target_mode == "design" and not design_model:
            return {
                "ok": False,
                "mode": "run",
                "message": "Design Mode requires a Design Model in Settings (leave off to stay on single small model).",
            }
        if target_mode == "design":
            with self._lock:
                comfy_busy = bool(self._comfy_running)
            if comfy_busy:
                return {
                    "ok": False,
                    "mode": "run",
                    "message": "Cannot enter Design Mode while ComfyUI is generating. Wait until idle.",
                }
            cutoff, vram_pct = self._enforce_vram_hard_cutoff(context="set_assistant_mode:design")
            if cutoff:
                return {
                    "ok": False,
                    "mode": "run",
                    "vram_cutoff": True,
                    "vram_pct": vram_pct,
                    "message": f"Design Mode blocked: VRAM {vram_pct:.1f}% >= {VRAM_HARD_CUTOFF_PCT:.0f}% hard cutoff.",
                }
        prev_mode = str(cfg.get("assistant_mode") or "run").strip().lower()
        unload_res = None
        if target_mode == "run" and unload_on_run and design_model and prev_mode == "design":
            use_ov = str(cfg.get("voice_provider") or "").strip() == "companion_bridge"
            unload_res = OllamaCpuClient.unload_design_model_for_queue(
                ollama_url=str(cfg.get("ollama_url") or "http://127.0.0.1:11434"),
                model_name=design_model,
                use_overseer_bridge=use_ov,
                overseer_url=str(cfg.get("voice_server_url") or ""),
            )
        with self._lock:
            if target_mode == "design":
                self._manual_run_lock = False
            elif reason in ("manual", "api"):
                self._manual_run_lock = True
        self.update_config({"assistant_mode": target_mode}, persist=True, _skip_design_unload=True)
        if target_mode == "design":
            msg = (
                f"Entered Design Mode (VRAM: {design_model}). ComfyUI queue will auto-unload to Run Mode."
                if cfg.get("auto_swap_on_queue", True)
                else f"Entered Design Mode (VRAM: {design_model})."
            )
            self.emit_event("MODE", msg, banner=self._compute_idle_banner()[0], level="inspect", write_log=False)
        else:
            msg = f"Switched to Run Mode ({cfg.get('ollama_model', RECOMMENDED_OLLAMA_MODEL)} · CPU/Zero VRAM)."
            if unload_res:
                msg = f"Unloaded Design model '{design_model}' (keep_alive=0) -> Run Mode ({cfg.get('ollama_model', RECOMMENDED_OLLAMA_MODEL)} · CPU)."
            self.emit_event("MODE", msg, banner=self._compute_idle_banner()[0], level="armed", write_log=False)
        return {"ok": True, "mode": target_mode, "message": msg, "unload": unload_res, "reason": reason}

    def handle_queue_auto_swap(self) -> Dict[str, Any]:
        """Unloads ANY resident Ollama VRAM model (keep_alive: 0) & drops Design Mode -> Run Mode before ComfyUI renders.
        Never stores a reload target; Smart Assistant stays unloaded in Run Mode afterward."""
        with self._lock:
            self._comfy_running = True
            self._handoff_reload_model = ""
            cfg = dict(self._config)
            self._banner_state, self._banner_level = self._compute_idle_banner()
        self._broadcast_state()
        ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434")
        overseer_url = str(cfg.get("voice_server_url") or "")
        design_model = str(cfg.get("design_model") or "").strip()
        is_design = str(cfg.get("assistant_mode") or "run").strip().lower() == "design" and bool(design_model)

        cutoff, vram_pct = self._enforce_vram_hard_cutoff(context="queue_auto_swap")
        if cutoff:
            return {
                "swapped": True,
                "unloaded_model": design_model,
                "mode": "run",
                "vram_cutoff": True,
                "vram_pct": vram_pct,
                "message": f"VRAM {vram_pct:.1f}% >= {VRAM_HARD_CUTOFF_PCT:.0f}% — unloaded Ollama; staying in Run Mode (Python-only).",
            }

        if is_design and bool(cfg.get("auto_swap_on_queue", True)):
            res = self.set_assistant_mode("run", reason="comfyui_queue_auto_swap", unload_on_run=True)
            return {
                "swapped": bool(res.get("ok")),
                "unloaded_model": design_model,
                "unload": res.get("unload"),
                "mode": "run",
                "message": res.get("message", ""),
            }

        # Even if not in Design Mode (e.g. Overseer or manual VRAM model is loaded), verify & unload Ollama VRAM
        resident = OllamaCpuClient._query_ps_vram_models(ollama_url, timeout=1.0)
        if not resident:
            return {"swapped": False, "mode": "run", "reason": "vram_already_clear"}
        unload_res = OllamaCpuClient.unload_design_model_for_queue(
            ollama_url=ollama_url,
            model_name=resident[0],
            use_overseer_bridge=True,
            overseer_url=overseer_url,
        )
        if unload_res.get("ollama_unloaded") or unload_res.get("overseer_notified"):
            self.emit_event(
                "VRAM",
                f"Unloaded Ollama VRAM ({', '.join(unload_res.get('unloaded_models') or resident)}) for ComfyUI generation.",
                banner=self._compute_idle_banner()[0],
                level="armed",
                write_log=False,
            )
        return {
            "swapped": True,
            "unloaded_model": resident[0],
            "unloaded_models": unload_res.get("unloaded_models") or resident,
            "unload": unload_res,
            "mode": str(cfg.get("assistant_mode") or "run"),
            "message": f"Unloaded {resident[0]} from VRAM for ComfyUI generation.",
        }

    def _get_comfy_queue_remaining(self) -> Optional[int]:
        """Reads live ComfyUI PromptServer queue_remaining count when available."""
        try:
            if server is not None and getattr(server, "PromptServer", None) is not None:
                inst = getattr(server.PromptServer, "instance", None)
                pq = getattr(inst, "prompt_queue", None) if inst is not None else None
                get_rem = getattr(pq, "get_queue_remaining", None) if pq is not None else None
                if callable(get_rem):
                    val = int(get_rem())
                    return max(0, val)
        except Exception:
            pass
        return None

    def reconcile_queue_idle_bounce_back(self, reason: str = "queue_idle_guard") -> Dict[str, Any]:
        """
        Records ComfyUI as idle when `queue_remaining == 0` without auto-reloading
        any 8B/design_model or switching back into Design Mode.
        """
        rem = self._get_comfy_queue_remaining()
        if rem is not None and rem > 0:
            return {"ok": True, "recovered": False, "queue_remaining": rem, "reason": "queue_busy"}
        return self.handle_comfy_idle(reason=reason)

    def handle_comfy_idle(self, reason: str = "comfyui_idle") -> Dict[str, Any]:
        """
        Called when ComfyUI finishes a run, recovers from an error/crash, or boots idle.
        NEVER auto-reloads any LLM/design_model into VRAM and NEVER auto-switches to Design Mode.
        Smart Assistant remains unloaded in Run Mode until explicitly invoked by the user.
        """
        with self._lock:
            self._comfy_running = False
            self._handoff_reload_model = ""
            cur_mode = str(self._config.get("assistant_mode") or "run").strip().lower()
            self._banner_state, self._banner_level = self._compute_idle_banner()
        if cur_mode != "run":
            self.set_assistant_mode("run", reason=reason, unload_on_run=True)
        else:
            self._broadcast_state()
        return {
            "ok": True,
            "recovered": False,
            "reloaded_model": "",
            "mode": "run",
            "reason": "auto_reload_disabled",
            "state": self.get_state_payload(),
        }

    def update_config(self, updates: Dict[str, Any], persist: bool = True, _skip_design_unload: bool = False) -> Dict[str, Any]:
        if not isinstance(updates, dict):
            return self.get_state_payload()
        unload_design_target = ""
        ollama_url_snapshot = "http://127.0.0.1:11434"
        use_ov_bridge = False
        ov_url = ""
        with self._lock:
            was_active = bool(self._config.get("active", False))
            was_design = self.is_design_mode_active(self._config)
            prev_design_model = str(self._config.get("design_model") or "").strip()
            for k, v in updates.items():
                if k not in DEFAULT_ASSISTANT_CONFIG:
                    continue
                if k == "max_retries":
                    try:
                        self._config[k] = max(1, min(5, int(v)))
                    except Exception:
                        pass
                elif k == "assistant_mode" and str(v).strip().lower() in ASSISTANT_MODE_OPTIONS:
                    self._config[k] = str(v).strip().lower()
                elif k in ("design_model", "design_keep_alive", "ollama_url", "ollama_model", "remote_ollama_url", "remote_ollama_model", "remote_design_model"):
                    self._config[k] = str(v or "").strip()
                    if k in ("remote_ollama_url", "remote_ollama_model", "remote_design_model"):
                        self._remote_fallback_active = False
                    if k == "design_model":
                        self._manual_run_lock = False
                elif k == "stage_depth" and v in STAGE_DEPTH_OPTIONS:
                    self._config[k] = v
                elif k == "prompt_enhance" and v in PROMPT_ENHANCE_OPTIONS:
                    self._config[k] = v
                elif k == "strictness" and v in STRICTNESS_OPTIONS:
                    self._config[k] = v
                elif k == "compute_target":
                    self._config[k] = "CPU Only (Zero VRAM)"
                elif k == "cpu_thread_mode" and str(v).strip().lower() in CPU_THREAD_MODE_OPTIONS:
                    self._config[k] = str(v).strip().lower()
                elif k == "voice_provider" and str(v).strip() in VOICE_PROVIDER_OPTIONS:
                    self._config[k] = str(v).strip()
                elif k == "voice_api_key":
                    raw_key = str(v or "").strip()
                    if raw_key and not all(ch in ("•", "*", "●") for ch in raw_key):
                        self._config[k] = raw_key
                elif k in ("voice_server_url", "voice_name"):
                    self._config[k] = str(v or "").strip()
                elif isinstance(DEFAULT_ASSISTANT_CONFIG[k], bool):
                    self._config[k] = bool(v)
                    if k == "auto_swap_on_queue" and bool(v):
                        self._manual_run_lock = False
                else:
                    self._config[k] = v
            if not str(self._config.get("design_model") or "").strip():
                self._config["assistant_mode"] = "run"
            elif "auto_swap_on_queue" in updates and not bool(self._config.get("auto_swap_on_queue", True)):
                self._config["assistant_mode"] = "run"
            elif not bool(self._config.get("auto_swap_on_queue", True)) and "assistant_mode" not in updates:
                self._config["assistant_mode"] = "run"
            now_active = bool(self._config.get("active", False))
            now_design = self.is_design_mode_active(self._config)
            if (not _skip_design_unload) and was_design and (not now_design or not now_active):
                unload_design_target = prev_design_model
                ollama_url_snapshot = str(self._config.get("ollama_url") or "http://127.0.0.1:11434")
                use_ov_bridge = str(self._config.get("voice_provider") or "").strip() == "companion_bridge"
                ov_url = str(self._config.get("voice_server_url") or "")
            self._banner_state, self._banner_level = self._compute_idle_banner()
            if persist:
                self._save_persisted_config()

        if unload_design_target:
            OllamaCpuClient.unload_design_model_for_queue(
                ollama_url=ollama_url_snapshot,
                model_name=unload_design_target,
                use_overseer_bridge=use_ov_bridge,
                overseer_url=ov_url,
            )

        if was_active and not now_active:
            OllamaCpuClient.unload_and_sweep(
                self._config.get("ollama_url", "http://127.0.0.1:11434"),
                self._config.get("ollama_model", ""),
                ram_sweep=True,
            )
            self.emit_event("IDLE", "Assistant disarmed & unloaded (0 VRAM / 0 RAM).", banner="STANDBY — UNMOUNTED", level="idle", write_log=False)
        elif not was_active and now_active:
            banner, lvl = self._compute_idle_banner()
            self.emit_event("ARMED", f"Supervisor armed ({self._config['stage_depth']} | {banner}).", banner=banner, level=lvl, write_log=False)
        else:
            self._broadcast_state()
        return self.get_state_payload()

    def _broadcast_ws(self, event_name: str, payload: Dict[str, Any]) -> None:
        try:
            if server is not None and getattr(server, "PromptServer", None) is not None:
                inst = getattr(server.PromptServer, "instance", None)
                if inst is not None:
                    inst.send_sync(event_name, payload)
        except Exception:
            pass

    def _broadcast_state(self) -> None:
        self._broadcast_ws("ssg_assistant_state", self.get_state_payload())

    def emit_event(
        self,
        tag: str,
        message: str,
        banner: Optional[str] = None,
        level: Optional[str] = None,
        details: Optional[str] = None,
        lane: int = 1,
        write_log: bool = True,
    ) -> Dict[str, Any]:
        ts = datetime.now().strftime("%H:%M:%S")
        entry = {
            "ts": ts,
            "tag": str(tag or "INFO").upper(),
            "message": str(message or ""),
            "level": level or ("error" if str(tag).upper() == "ERROR" else "info"),
        }
        with self._lock:
            self._terminal_lines.append(entry)
            if len(self._terminal_lines) > self._max_terminal_lines:
                self._terminal_lines = self._terminal_lines[-self._max_terminal_lines:]
            if banner is not None:
                self._banner_state = banner
            if level is not None:
                self._banner_level = level
            if write_log and self._config.get("active", False):
                self._logger.append_event(entry["tag"], entry["message"], details=details, lane=lane)
        self._broadcast_ws("ssg_assistant_event", {
            "entry": entry,
            "banner": self._banner_state,
            "level": self._banner_level,
        })
        return entry

    def start_run_log(self, lane: int = 1) -> str:
        with self._lock:
            self._run_vlm_state[int(lane)] = {}
            return self._logger.start_run(lane=lane, config=self._config)

    def get_sidecar_summary(self, lane: int = 1) -> List[str]:
        if _is_assistant_excluded_lane(lane=lane):
            return []
        with self._lock:
            if not self._config.get("active", False):
                return []
            return self._logger.get_sidecar_summary(lane=lane)

    def capture_workflow_error(
        self,
        node_id: str = "",
        node_title: str = "",
        message: str = "",
        tb_text: str = "",
        source: str = "comfyui",
        lane: int = 1,
    ) -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane):
            return {"captured": False, "mode_recovered": False, "bypassed": True}
        with self._lock:
            self._comfy_running = False
            self._handoff_reload_model = ""
            if not self._config.get("active", False):
                return {"captured": False, "mode_recovered": False}
            err_record = {
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "node_id": str(node_id or "?"),
                "node_title": str(node_title or "Unknown Node"),
                "message": str(message or "Unhandled workflow error"),
                "traceback": str(tb_text or "").strip(),
                "source": str(source or "comfyui"),
            }
            self._last_error = err_record
        summary = f"Node #{err_record['node_id']} ({err_record['node_title']}): {err_record['message']}"
        self.emit_event(
            "ERROR", summary, banner="WORKFLOW ERROR CAPTURED", level="error",
            details=err_record["traceback"] or summary, lane=lane, write_log=True,
        )
        return {"captured": True, "error": err_record, "mode_recovered": False}

    @staticmethod
    def get_bus_snapshot(lane: int = 1) -> Dict[str, Any]:
        bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        if not isinstance(bus_lane, dict):
            bus_lane = {}
        prompting = bus_lane.get("prompting") if isinstance(bus_lane.get("prompting"), dict) else {}
        loras = bus_lane.get("loras") if isinstance(bus_lane.get("loras"), dict) else {}
        model_info = bus_lane.get("model") if isinstance(bus_lane.get("model"), dict) else {}
        ingestion = bus_lane.get("ingestion") if isinstance(bus_lane.get("ingestion"), dict) else {}
        sampling = bus_lane.get("sampling") if isinstance(bus_lane.get("sampling"), dict) else {}
        family_key = resolve_model_family_key(bus_lane=bus_lane)
        spec = get_model_family_spec(family_key)
        default_dialect = getattr(spec, "prompt_dialect", "") if spec is not None else ""
        dialect = str(prompting.get("active_dialect") or model_info.get("prompt_dialect") or default_dialect or "prose")
        model_name = str(
            model_info.get("model_name") or model_info.get("clean_name") or model_info.get("checkpoint_name")
            or ingestion.get("model_name") or ""
        )
        return {
            "lane": int(lane),
            "generator_armed": bool(prompting.get("is_armed", False) or prompting.get("generator_armed", False)),
            "family_key": family_key,
            "model_name": model_name,
            "dialect": dialect,
            "positive_prompt": str(prompting.get("positive_prompt") or ""),
            "negative_prompt": str(prompting.get("negative_prompt") or ""),
            "regional_boxes": list(prompting.get("regional_boxes") or []),
            "cast_size": prompting.get("cast_size"),
            "lora_stack": list(loras.get("stack") or []),
            "regional_lora_stack": list(loras.get("regional_stack") or []),
            "detailer_lora_stack": list(loras.get("detailer_stack") or []),
            "last_seed": sampling.get("seed"),
        }

    def get_state_payload(self, lane: int = 1, request: Any = None) -> Dict[str, Any]:
        snap = self.get_bus_snapshot(lane=lane)
        idx_stats = get_asset_index().get_stats() if callable(get_asset_index) else {"total": 0, "scanning": False, "by_type": {}}
        relay_url, relay_source = _detect_mobile_voice_relay_url(request=request)
        with self._lock:
            cfg = dict(self._config)
            voice_api_key_set = bool(str(cfg.get("voice_api_key") or "").strip())
            cfg_public = dict(cfg)
            cfg_public.pop("voice_api_key", None)
            cfg_public["voice_api_key_set"] = voice_api_key_set
            active_llm = self.resolve_active_llm_params(allow_design_vram=True, prefer_remote=True, respect_fallback=True)
            is_design = active_llm["mode"] == "design"
            active_size = extract_model_size_tag(
                active_llm["model"],
                fallback=("VRAM" if is_design else "CPU"),
            )
            return {
                "config": cfg_public,
                "voice_api_key_set": voice_api_key_set,
                "active": bool(cfg.get("active", False)),
                "armed": bool(cfg.get("armed", True)),
                "assistant_mode": active_llm["mode"],
                "active_host": active_llm["host"],
                "active_mode": active_llm["mode"],
                "active_model": active_llm["model"],
                "active_model_size": active_size,
                "active_use_gpu": active_llm["use_gpu"],
                "active_mode_pill": format_active_mode_pill(active_llm["mode"], active_llm["model"]),
                "remote_fallback_active": bool(self._remote_fallback_active),
                "comfy_running": bool(self._comfy_running),
                "catfishin_tool_enabled": is_design,
                "banner": self._banner_state,
                "level": self._banner_level,
                "generator_armed": snap["generator_armed"],
                "effective_prompt_enhance": "Off" if snap["generator_armed"] else cfg.get("prompt_enhance", "Audit & Fix"),
                "terminal": list(self._terminal_lines[-80:]),
                "last_error": self._last_error,
                "asset_index_stats": idx_stats,
                "mobile_voice_relay_url": relay_url,
                "mobile_voice_relay_source": relay_source,
                "bus_snapshot": {
                    "lane": snap["lane"],
                    "family_key": snap["family_key"],
                    "model_name": snap["model_name"],
                    "dialect": snap["dialect"],
                    "box_count": len(snap["regional_boxes"]),
                    "lora_count": len(snap["lora_stack"]) + len(snap["regional_lora_stack"]) + len(snap["detailer_lora_stack"]),
                },
            }
    @staticmethod
    def _collect_expected_lora_triggers(bus_snap: Dict[str, Any]) -> Tuple[List[str], Dict[int, List[str]]]:
        g_trigs, r_trigs = [], {}
        for item in (bus_snap.get("lora_stack") or []):
            if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
                continue
            trigs = item.get("selected_triggers") or ([item["primary_anchor"]] if item.get("primary_anchor") else [])
            for t in (trigs if isinstance(trigs, list) else [trigs]):
                ts = str(t or "").strip()
                if ts and ts.lower() not in [x.lower() for x in g_trigs]:
                    g_trigs.append(ts)
        for item in (bus_snap.get("regional_lora_stack") or []):
            if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
                continue
            try:
                bid = int(item.get("target_box", 0) or 0)
            except Exception:
                bid = 0
            if bid <= 0:
                continue
            trigs = item.get("selected_triggers") or ([item["primary_anchor"]] if item.get("primary_anchor") else [])
            bucket = r_trigs.setdefault(bid, [])
            for t in (trigs if isinstance(trigs, list) else [trigs]):
                ts = str(t or "").strip()
                if ts and ts.lower() not in [x.lower() for x in bucket]:
                    bucket.append(ts)
        return g_trigs, r_trigs

    def audit_or_enhance_prompt(
        self, lane: int = 1, positive_prompt: Optional[str] = None,
        regional_prompts: Optional[Dict[Any, str]] = None,
        telemetry: Optional[Dict[str, Any]] = None, force_mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not force_mode and _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
            return {"changed": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        cfg = self.get_config()
        if not force_mode and not self.is_active_and_armed:
            return {"changed": False, "bypassed": True, "reason": "inactive"}
        bus_snap = self.get_bus_snapshot(lane=lane)
        telem = telemetry if isinstance(telemetry, dict) else (SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {})
        gen_armed = bool(telem.get("is_armed", False) or telem.get("generator_armed", False) or bus_snap.get("generator_armed", False))
        mode = force_mode or cfg.get("prompt_enhance", "Audit & Fix")
        cur_pos = str(positive_prompt if positive_prompt is not None else (telem.get("positive_prompt") or bus_snap["positive_prompt"]) or "").strip()
        cur_reg = copy.deepcopy(regional_prompts if regional_prompts is not None else (telem.get("regional_prompts") or {}))

        if gen_armed:
            self.emit_event("PROMPT", "Lip Service Generator ARMED -> Prompt Enhance forced OFF (visual QC active).", lane=lane)
            return {"changed": False, "forced_off": True, "generator_armed": True, "mode": "Off", "positive_prompt": cur_pos, "regional_prompts": cur_reg, "notes": ["Generator Armed: Prompt Enhance forced OFF."]}
        if mode == "Off":
            return {"changed": False, "forced_off": False, "generator_armed": False, "mode": "Off", "positive_prompt": cur_pos, "regional_prompts": cur_reg, "notes": []}

        pos, reg_map, notes, orig_pos = cur_pos, cur_reg, [], cur_pos
        boxes = list(telem.get("regional_boxes") or bus_snap.get("regional_boxes") or [])
        bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        family_key = resolve_model_family_key(
            raw_family=str(telem.get("family_key") or ""),
            model_hint=str(telem.get("model_name") or bus_snap.get("model_name") or ""),
            dialect_hint=str(telem.get("active_dialect") or bus_snap.get("dialect") or ""),
            bus_lane=bus_lane,
            telemetry=telem,
        )
        spec = get_model_family_spec(family_key)
        dialect = str(telem.get("active_dialect") or getattr(spec, "prompt_dialect", "") or bus_snap.get("dialect") or "prose").lower()
        is_dit = bool((spec is not None and not getattr(spec, "prompt_weighting_supported", True)) or any(k in family_key for k in ("flux", "sd3", "qwen", "krea", "z_image", "chroma", "hunyuan", "lumina", "sana", "moss", "ideogram")))

        if len(boxes) >= 2 and pos:
            cleaned = re.sub(r"\s*,\s*,+", ", ", _SOLO_BLEED_RE.sub("", pos).strip(" ,"))
            if cleaned != pos:
                pos = cleaned
                notes.append("Stripped global solo/1girl/1boy bleed.")
        if is_dit and pos:
            no_wt = _WEIGHT_PAREN_RE.sub(r"\1", pos)
            if no_wt != pos:
                pos = no_wt
                notes.append(f"Removed UNet weights for DiT '{family_key}'.")
            if "booru" not in dialect and "score" not in dialect:
                de_under = _BOORU_UNDERSCORE_RE.sub(lambda m: f"{m.group(1)} {m.group(2).replace('_', ' ')}", pos)
                if de_under != pos:
                    pos = de_under
                    notes.append("Normalized booru underscores for DiT prose.")

        g_trigs, r_trigs = self._collect_expected_lora_triggers(bus_snap)
        miss_g = [t for t in g_trigs if t.lower() not in pos.lower()]
        if miss_g:
            pos = (", ".join(miss_g) + (", " + pos if pos else "")).strip(" ,")
            notes.append(f"Restored global triggers: {', '.join(miss_g)}.")
        for bid, trigs in r_trigs.items():
            key = bid if bid in reg_map else str(bid)
            if key in reg_map:
                cur_r = str(reg_map[key] or "")
                miss_r = [t for t in trigs if t.lower() not in cur_r.lower()]
                if miss_r:
                    reg_map[key] = (", ".join(miss_r) + (", " + cur_r if cur_r else "")).strip(" ,")
                    notes.append(f"Restored Box {bid} triggers: {', '.join(miss_r)}.")
        if mode == "Enhance + Audit" and pos:
            enh = self._enhance_prompt_with_ollama_or_rules(pos, family_key, is_dit, cfg, dialect=dialect)
            if enh and enh != pos:
                pos = enh
                notes.append(f"Enhanced polish for {family_key}.")

        changed = (pos != orig_pos) or bool(notes)
        if changed:
            self.emit_event("PROMPT", f"[{mode}] " + " ".join(notes), lane=lane)
        return {"changed": changed, "forced_off": False, "generator_armed": False, "mode": mode, "family_key": family_key, "positive_prompt": pos, "regional_prompts": reg_map, "notes": notes}

    def _enhance_prompt_with_ollama_or_rules(
        self, prompt_text: str, family_key: str, is_dit: bool, cfg: Dict[str, Any], dialect: str = ""
    ) -> str:
        is_booru = (family_key == "illustrious") or any(tok in str(dialect or "").lower() for tok in ("danbooru", "booru"))
        style_hint = (
            "natural-prose DiT" if is_dit
            else ("Illustrious/Danbooru concise comma-separated tag" if is_booru else "UNet/SDXL tag+phrase")
        )
        sys_msg = (
            "You are an expert ComfyUI prompt director. Enhance the prompt with rich, cohesive "
            f"lighting, atmosphere, textures, spatial depth, and subject interaction suited for {style_hint} models ({family_key}). "
            + (
                "Write flowing natural-language prose sentences rather than stripping filler into a keyword soup. "
                if is_dit else ""
            )
            + "Fix obvious voice/STT typos (e.g., 'Boca' / 'boca' -> 'bokeh' in photography contexts). "
            "Do NOT include chip-controlled terms (`16x9`, `16:9`, `wide-angle`, `wide angle`, `135mm`, `telephoto`, etc.). "
            "Preserve all existing subjects, outfits, and LoRA triggers verbatim. Return ONLY the enhanced prompt."
        )
        msgs = [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt_text}]
        res: Optional[Dict[str, Any]] = None
        remote = resolve_remote_target(cfg)
        if remote is not None:
            res = OllamaCpuClient.chat(
                ollama_url=remote["ollama_url"],
                model_name=remote["model"],
                messages=msgs,
                ram_sweep=False,
                timeout=30.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                use_gpu=True,
                keep_alive=remote["keep_alive"],
                think=False,
                is_remote=True,
            )
        if not (res and res.get("ok") and res.get("content")):
            res = OllamaCpuClient.chat(
                ollama_url=cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=cfg.get("ollama_model", RECOMMENDED_OLLAMA_MODEL),
                messages=msgs,
                ram_sweep=bool(cfg.get("ram_sweep_enabled", True)),
                timeout=20.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                use_gpu=False,
                think=False,
                is_remote=False,
            )
        if res and res.get("ok") and res.get("content"):
            out = res["content"].strip().strip('"')
            if len(out) >= max(8, len(prompt_text) // 2):
                return out
        low = prompt_text.lower()
        adds = []
        if not any(k in low for k in ("lighting", "sunlight", "backlit", "rim light", "chiaroscuro", "neon")):
            adds.append("cinematic directional lighting with grounded contact shadows" if is_dit else "cinematic lighting, grounded shadows")
        if not any(k in low for k in ("lens", "mm", "depth of field", "bokeh", "camera", "angle")):
            adds.append("natural depth of field, cohesive ground plane perspective" if is_dit else "depth of field, natural perspective")
        return f"{prompt_text}, {', '.join(adds)}" if adds else prompt_text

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
        is_remote = src_low in ("overseer_bridge", "mobile_voice", "remote", "voice_relay")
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
    @staticmethod
    def _run_yolo_person_count(rgb_np: np.ndarray) -> Tuple[int, List[Dict[str, float]], float]:
        """Fast YOLO person detection using the best installed person segmenter."""
        t0 = time.perf_counter()
        if rgb_np is None:
            return 0, [], 0.0
        h, w = int(rgb_np.shape[0]), int(rgb_np.shape[1])
        try:
            from . import hold_my_beer as hmb
            try:
                from ssg_weight_resolver import resolve_best_yolo
            except ImportError:
                from ..data.core.ssg_weight_resolver import resolve_best_yolo
            best_path = resolve_best_yolo(
                search_dirs=hmb.get_yolo_seg_search_dirs(),
                slot="person_seg",
                task="seg",
                require_task=True,
                module_key="smart_assistant",
                slot_key="person_seg",
            )
            best_name = os.path.basename(best_path) if best_path else None
            yolo_model = hmb.load_selected_yolo_seg(best_name) or hmb.load_selected_yolo_seg(None)
            if yolo_model is None:
                return -1, [], round((time.perf_counter() - t0) * 1000.0, 1)
            res = yolo_model.predict(rgb_np[:, :, ::-1], classes=[0], conf=0.35, verbose=False, device="cpu")
            bboxes: List[Dict[str, float]] = []
            if res and len(res) > 0 and getattr(res[0], "boxes", None) is not None:
                xyxy = res[0].boxes.xyxy.cpu().numpy()
                confs = res[0].boxes.conf.cpu().numpy() if getattr(res[0].boxes, "conf", None) is not None else None
                for idx, box in enumerate(xyxy):
                    x1, y1, x2, y2 = [float(v) for v in box[:4]]
                    nx1, ny1 = max(0.0, x1 / max(1, w)), max(0.0, y1 / max(1, h))
                    nx2, ny2 = min(1.0, x2 / max(1, w)), min(1.0, y2 / max(1, h))
                    if max(0.0, (nx2 - nx1) * (ny2 - ny1)) < 0.015:
                        continue
                    bboxes.append({
                        "x1": nx1, "y1": ny1, "x2": nx2, "y2": ny2,
                        "cx": 0.5 * (nx1 + nx2), "cy": 0.5 * (ny1 + ny2),
                        "h": ny2 - ny1, "w": nx2 - nx1,
                        "conf": float(confs[idx]) if confs is not None else 0.5,
                    })
            return len(bboxes), bboxes, round((time.perf_counter() - t0) * 1000.0, 1)
        except Exception:
            return -1, [], round((time.perf_counter() - t0) * 1000.0, 1)

    def self_heal_pins_and_zdepth(
        self, regional_boxes: List[Dict[str, Any]], detected_bboxes: List[Dict[str, float]], lane: int = 1
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        cfg = self.get_config()
        healed = copy.deepcopy(regional_boxes or [])
        actions: List[str] = []
        if len(healed) < 2:
            return healed, actions

        if cfg.get("enable_pin_auto_adjust", True):
            for i in range(len(healed)):
                for j in range(i + 1, len(healed)):
                    ax, ay = _resolve_box_pin_xy(healed[i])
                    bx, by = _resolve_box_pin_xy(healed[j])
                    dx, dy = bx - ax, by - ay
                    dist = (dx * dx + dy * dy) ** 0.5
                    if dist < _PIN_MIN_SEPARATION:
                        push = 0.5 * (_PIN_MIN_SEPARATION - dist + 0.04)
                        ux, uy = (1.0, 0.0) if (abs(dx) < 1e-4 and abs(dy) < 1e-4) else (dx / max(1e-4, dist), dy / max(1e-4, dist))
                        _apply_pin_xy_to_box(healed[i], ax - ux * push, ay - uy * push * 0.5)
                        _apply_pin_xy_to_box(healed[j], bx + ux * push, by + uy * push * 0.5)
                        actions.append(f"Nudged pins Box {healed[i].get('id', i + 1)}->{healed[i]['anchor_xy']} & Box {healed[j].get('id', j + 1)}->{healed[j]['anchor_xy']}")

        if cfg.get("enable_zdepth_auto_swap", True) and len(detected_bboxes) >= 2:
            matched, used_det = [], set()
            for idx, box in enumerate(healed):
                px, py = _resolve_box_pin_xy(box)
                best_k, best_d = None, 999.0
                for dk, det in enumerate(detected_bboxes):
                    if dk in used_det:
                        continue
                    d = abs(det["cx"] - px) + 0.35 * abs(det["cy"] - py)
                    if d < best_d:
                        best_d, best_k = d, dk
                if best_k is not None:
                    used_det.add(best_k)
                    matched.append((idx, box, detected_bboxes[best_k]))
            for a_i in range(len(matched)):
                for b_i in range(a_i + 1, len(matched)):
                    _, box_a, det_a = matched[a_i]
                    _, box_b, det_b = matched[b_i]
                    ra, rb = _depth_rank_from_box(box_a), _depth_rank_from_box(box_b)
                    if ra == rb:
                        continue
                    fg_b, fg_d, bg_b, bg_d = (box_a, det_a, box_b, det_b) if ra < rb else (box_b, det_b, box_a, det_a)
                    fg_r, bg_r = min(ra, rb), max(ra, rb)
                    if bg_d["h"] > fg_d["h"] * 1.22 and bg_d["y2"] > fg_d["y2"] + 0.05:
                        _set_box_depth_rank(fg_b, bg_r)
                        _set_box_depth_rank(bg_b, fg_r)
                        actions.append(
                            f"Swapped Z-depth Box {fg_b.get('id')} ({_depth_plane_from_rank(fg_r)}->{_depth_plane_from_rank(bg_r)}) "
                            f"with Box {bg_b.get('id')} ({_depth_plane_from_rank(bg_r)}->{_depth_plane_from_rank(fg_r)})"
                        )

        if actions:
            lane_p = SSG_BACKEND_BUS.setdefault(int(lane), {}).setdefault("prompting", {})
            if isinstance(lane_p, dict):
                lane_p["regional_boxes"] = healed
            self.emit_event("SELF-HEAL", " | ".join(actions), banner="SELF-HEALING PIN / Z-DEPTH...", level="warn", lane=lane)
        return healed, actions

    @staticmethod
    def _has_clean_pass0_geometry(
        det_count: int,
        target_cast: int,
        regional_boxes: List[Dict[str, Any]],
        detected_bboxes: List[Dict[str, float]],
        heal_actions: List[str],
    ) -> Tuple[bool, str]:
        """Returns (is_clean, reason) when YOLO confirms exact headcount and pin/Z-depth geometry has zero conflict."""
        if det_count < 0:
            return False, "yolo_unavailable"
        if heal_actions:
            return False, "geometry_healed"
        if target_cast > 0:
            if det_count != target_cast:
                return False, f"count_mismatch({det_count}!={target_cast})"
        elif det_count != 1:
            return False, f"auto_count({det_count})"

        boxes = regional_boxes or []
        if len(boxes) >= 2:
            for i in range(len(boxes)):
                ax, ay = _resolve_box_pin_xy(boxes[i])
                for j in range(i + 1, len(boxes)):
                    bx, by = _resolve_box_pin_xy(boxes[j])
                    if ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 < _PIN_MIN_SEPARATION:
                        return False, "pin_overlap"
            if len(detected_bboxes) >= 2:
                matched, used_det = [], set()
                for box in boxes:
                    px, py = _resolve_box_pin_xy(box)
                    best_k, best_d = None, 999.0
                    for dk, det in enumerate(detected_bboxes):
                        if dk in used_det:
                            continue
                        d = abs(det["cx"] - px) + 0.35 * abs(det["cy"] - py)
                        if d < best_d:
                            best_d, best_k = d, dk
                    if best_k is not None:
                        used_det.add(best_k)
                        matched.append((box, detected_bboxes[best_k]))
                for a_i in range(len(matched)):
                    for b_i in range(a_i + 1, len(matched)):
                        box_a, det_a = matched[a_i]
                        box_b, det_b = matched[b_i]
                        ra, rb = _depth_rank_from_box(box_a), _depth_rank_from_box(box_b)
                        if ra == rb:
                            continue
                        fg_d, bg_d = (det_a, det_b) if ra < rb else (det_b, det_a)
                        if bg_d["h"] > fg_d["h"] * 1.22 and bg_d["y2"] > fg_d["y2"] + 0.05:
                            return False, "zdepth_conflict"
        return True, "clean"

    def _run_vlm_audit(
        self, rgb_np: np.ndarray, stage_name: str, expected_cast: int, prompt_context: str, lane: int = 1
    ) -> Optional[Dict[str, Any]]:
        cfg = self.get_config()
        if not cfg.get("enable_vlm_secondary", True):
            return None
        b64_img = _encode_rgb_np_to_b64_jpeg(rgb_np, max_edge=512, quality=80)
        phys = (
            "CRITICAL PHYSICS/SANITY CHECK: Detect characters clipped waist-deep into ground/floor (stuck in a hole), "
            "impossible horizon/ground-plane clipping, floating disconnected limbs, merged torsos, extra/missing limbs, "
            "or wrong outfit/identity. Flag severe spatial absurdities even if textures look sharp."
            if cfg.get("enable_physics_sanity_check", True)
            else "Check headcount, anatomy, and prompt adherence."
        )
        rubric = (
            f"Inspect ComfyUI render at {stage_name}. Expected subjects: {expected_cast or 'auto'}. "
            f"Prompt: {prompt_context[:320] or '(none)'}.\n{phys}\nReturn JSON ONLY:\n"
            '{"passed":true,"score":8.0,"headcount":1,"severity":1,"ground_clipping":false,'
            '"floating_limbs":false,"merged_torsos":false,"outfit_mismatch":false,"physics_issues":[],'
            '"needs_face":true,"needs_hands":false,"needs_feet":false,"summary":"note"}'
        )
        msgs = [{"role": "user", "content": rubric, "images": [b64_img]}]
        res: Optional[Dict[str, Any]] = None
        remote = resolve_remote_target(cfg)
        if remote is not None:
            res = OllamaCpuClient.chat(
                ollama_url=remote["ollama_url"],
                model_name=remote["model"],
                messages=msgs,
                ram_sweep=False,
                timeout=45.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                response_format="json",
                use_gpu=True,
                keep_alive=remote["keep_alive"],
                think=False,
                is_remote=True,
            )
        if not (res and res.get("ok")):
            res = OllamaCpuClient.chat(
                ollama_url=cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=cfg.get("ollama_model", RECOMMENDED_OLLAMA_MODEL),
                messages=msgs,
                ram_sweep=bool(cfg.get("ram_sweep_enabled", True)),
                timeout=45.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                response_format="json",
                use_gpu=False,
                think=False,
                is_remote=False,
            )
        if not res.get("ok"):
            self.emit_event("VLM", f"{stage_name} VLM skipped ({res.get('error')}).", lane=lane)
            return None
        parsed = _extract_json_object(res.get("content") or "")
        return parsed if isinstance(parsed, dict) else None

    def inspect_pass0(
        self, image: Any, expected_cast: int = 0, regional_boxes: Optional[List[Dict[str, Any]]] = None,
        prompt_text: str = "", seed: int = 0, attempt: int = 0, lane: int = 1,
    ) -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane):
            return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed}
        cfg = self.get_config()
        if attempt == 0:
            self.start_run_log(lane=lane)
        max_retries = max(1, min(5, int(cfg.get("max_retries", 3))))
        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        boxes = copy.deepcopy(regional_boxes or [])
        target_cast = int(expected_cast or len(boxes) or 0)
        effective_yolo_target = target_cast if target_cast > 0 else 1

        self.emit_event("PASS 0", f"Stage 1 audit (attempt {attempt + 1}/{max_retries}, expected={target_cast or 'auto(1)'}).", banner="STAGE 1: INSPECTING PASS 0...", level="inspect", lane=lane)
        det_count, det_bboxes, yolo_ms = self._run_yolo_person_count(rgb_np) if rgb_np is not None else (-1, [], 0.0)
        healed_boxes, heal_actions = self.self_heal_pins_and_zdepth(boxes, det_bboxes, lane=lane)

        if det_count >= 0 and (
            det_count < effective_yolo_target
            or (effective_yolo_target == 1 and det_count > 1)
        ):
            can_retry = (attempt + 1) < max_retries
            next_seed = (int(seed) + 7919 * (attempt + 1)) & 0x7FFFFFFFFFFFFFFF
            msg = f"YOLO detected {det_count}/{effective_yolo_target} person(s) in {yolo_ms:.0f}ms — skipping VLM."
            self.emit_event("PASS 0", msg + (" Re-rolling seed." if can_retry else " Max retries reached."), banner="SELF-HEALING PIN / Z-DEPTH..." if heal_actions else "STAGE 1: RE-ROLLING PASS 0...", level="warn", lane=lane)
            if cfg.get("ram_sweep_enabled", True):
                gc.collect()
            return {"passed": False, "should_retry": can_retry, "healed_boxes": healed_boxes, "next_seed": next_seed, "reason": msg, "yolo_count": det_count}

        is_clean_roll, clean_reason = self._has_clean_pass0_geometry(det_count, target_cast, healed_boxes, det_bboxes, heal_actions)
        if is_clean_roll:
            with self._lock:
                self._run_vlm_state[int(lane)] = {
                    "pass0_vlm_deferred": True,
                    "stage2_combined_done": False,
                    "stage2_clean": False,
                    "needs_detail": False,
                }
            exp_lbl = str(target_cast) if target_cast > 0 else "1"
            self.emit_event(
                "PASS 0",
                f"Clean roll (YOLO {det_count}/{exp_lbl}, pins/Z-depth clear, {yolo_ms:.0f}ms) — skipping Pass 0 VLM; deferring visual/physics/Catfishin' audit to combined post-render check.",
                banner=self._compute_idle_banner()[0],
                level="armed",
                lane=lane,
            )
            return {
                "passed": True,
                "should_retry": False,
                "healed_boxes": healed_boxes,
                "next_seed": seed,
                "heal_actions": heal_actions,
                "vlm_skipped": True,
                "vlm_deferred": True,
                "yolo_count": det_count,
            }

        vlm = self._run_vlm_audit(rgb_np, "Stage 1 (Pass 0)", target_cast, prompt_text, lane=lane) if rgb_np is not None else None
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("floating_limbs") or vlm.get("merged_torsos")))
            passed = bool(vlm.get("passed", True)) and (score >= thresh["min_score"]) and (sev <= thresh["max_severity"]) and (not hard_phys)
            summary = str(vlm.get("summary") or "VLM audit complete")
            if not passed:
                can_retry = (attempt + 1) < max_retries
                next_seed = (int(seed) + 104729 * (attempt + 1)) & 0x7FFFFFFFFFFFFFFF
                flags = [k for k in ("ground_clipping", "floating_limbs", "merged_torsos", "outfit_mismatch") if vlm.get(k)]
                reason = f"VLM rejected Pass 0 (score={score:.1f}, sev={sev}, flags={flags}): {summary}"
                self.emit_event("PASS 0", reason, banner="STAGE 1: PHYSICS/SANITY RETRY...", level="warn", lane=lane)
                return {"passed": False, "should_retry": can_retry, "healed_boxes": healed_boxes, "next_seed": next_seed, "reason": reason, "vlm": vlm}
            self.emit_event("PASS 0", f"Passed VLM gate (score={score:.1f}): {summary}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        else:
            self.emit_event("PASS 0", f"YOLO gate passed ({det_count if det_count >= 0 else 'N/A'} subject(s), {yolo_ms:.0f}ms).", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        return {"passed": True, "should_retry": False, "healed_boxes": healed_boxes, "next_seed": seed, "heal_actions": heal_actions}

    def inspect_pre_catfishin(
        self, image: Any, lane: int = 1, telemetry: Optional[Dict[str, Any]] = None,
        current_passes: Optional[Dict[str, bool]] = None,
    ) -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
            return {"abort": False, "pass_overrides": {}, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"abort": False, "pass_overrides": {}}
        cfg = self.get_config()
        depth = str(cfg.get("stage_depth", "Pass 0 + Detailer"))
        if depth == "Pass 0 Only":
            return {"abort": False, "pass_overrides": {}}

        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        if rgb_np is None:
            return {"abort": False, "pass_overrides": {}}

        telem = telemetry if isinstance(telemetry, dict) else (SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {})
        prompt_text = str(telem.get("positive_prompt") or "")
        expected_cast = len(telem.get("regional_boxes") or [])
        with self._lock:
            deferred = bool((self._run_vlm_state.get(int(lane)) or {}).get("pass0_vlm_deferred"))
        stage2_label = "Combined Post-Render (Sanity + Physics + Catfishin')" if deferred else "Stage 2 (Pre-Catfishin')"
        self.emit_event(
            "STAGE 2",
            "Combined post-render visual sanity + physics + Catfishin' routing audit..." if deferred else "Pre-Catfishin' anatomy & detailer routing audit...",
            banner="STAGE 2: COMBINED POST-RENDER AUDIT..." if deferred else "STAGE 2: PRE-CATFISHIN' AUDIT...",
            level="inspect",
            lane=lane,
        )

        vlm = self._run_vlm_audit(rgb_np, stage2_label, expected_cast, prompt_text, lane=lane)
        pass_overrides: Dict[str, bool] = {}
        stage2_clean = False
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("merged_torsos") or vlm.get("floating_limbs")))
            summary = str(vlm.get("summary") or "Stage 2 complete")
            if sev >= thresh["abort_stage2"] or (hard_phys and sev >= thresh["max_severity"]) or (deferred and (score < thresh["min_score"] or hard_phys)):
                reason = f"Severe Stage 2 anatomy/clipping failure (score={score:.1f}, sev={sev}): {summary}"
                self.emit_event("STAGE 2", reason + " -> Aborting before Catfishin'.", banner="STAGE 2: ABORT & RE-QUEUE", level="error", lane=lane)
                return {"abort": True, "reason": reason, "pass_overrides": {}, "vlm": vlm}
            stage2_clean = bool(vlm.get("passed", True)) and (score >= thresh["min_score"]) and (sev <= thresh["max_severity"]) and (not hard_phys)
            if cfg.get("enable_catfishin_auto_route", True):
                for pk, vk in (("face", "needs_face"), ("hands", "needs_hands"), ("feet", "needs_feet")):
                    if vk in vlm and isinstance(vlm[vk], bool):
                        pass_overrides[pk] = bool(vlm[vk])
                if pass_overrides:
                    SSG_BACKEND_BUS.setdefault(int(lane), {}).setdefault("detailers", {})["assistant_pass_overrides"] = dict(pass_overrides)
                    self.emit_event("STAGE 2", f"Auto-routed Catfishin' passes -> {pass_overrides}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
            with self._lock:
                run_st = self._run_vlm_state.setdefault(int(lane), {})
                run_st["stage2_combined_done"] = True
                run_st["stage2_clean"] = stage2_clean
                run_st["needs_detail"] = any(pass_overrides.values())
        else:
            self.emit_event("STAGE 2", "Pre-Catfishin' gate clear (keeping active detailer passes).", banner=self._compute_idle_banner()[0], level="armed", lane=lane)

        return {"abort": False, "pass_overrides": pass_overrides, "vlm": vlm}

    def inspect_pre_spit_shine(self, image: Any, lane: int = 1, target_scale: str = "2K") -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane):
            return {"abort": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"abort": False}
        cfg = self.get_config()
        if str(cfg.get("stage_depth", "")) != "Full Pipeline":
            return {"abort": False}

        with self._lock:
            run_st = dict(self._run_vlm_state.get(int(lane)) or {})
        if run_st.get("stage2_combined_done") and run_st.get("stage2_clean") and not run_st.get("needs_detail"):
            self.emit_event(
                "STAGE 3",
                f"Consolidated fast-path: combined post-render VLM already approved clean render -> cleared for {target_scale} upscale (0 extra VLM calls).",
                banner=self._compute_idle_banner()[0],
                level="armed",
                lane=lane,
            )
            return {"abort": False, "vlm_skipped": True}

        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        if rgb_np is None:
            return {"abort": False}

        telem = SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {}
        prompt_text = str(telem.get("positive_prompt") or "")
        expected_cast = len(telem.get("regional_boxes") or [])
        self.emit_event("STAGE 3", f"Pre-Spit Shine final QC before {target_scale} upscale...", banner="STAGE 3: PRE-SPIT SHINE QC...", level="inspect", lane=lane)

        vlm = self._run_vlm_audit(rgb_np, f"Stage 3 (Pre-Spit Shine {target_scale})", expected_cast, prompt_text, lane=lane)
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("floating_limbs") or vlm.get("merged_torsos")))
            summary = str(vlm.get("summary") or "Final QC complete")
            if score < thresh["min_score"] or sev >= thresh["abort_stage2"] or hard_phys:
                reason = f"Stage 3 Final QC rejected before {target_scale} upscale (score={score:.1f}, sev={sev}): {summary}"
                self.emit_event("STAGE 3", reason, banner="STAGE 3: FINAL QC ABORT", level="error", lane=lane)
                return {"abort": True, "reason": reason, "vlm": vlm}
            self.emit_event("STAGE 3", f"Final QC approved for {target_scale} upscale (score={score:.1f}): {summary}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        else:
            self.emit_event("STAGE 3", f"Pre-Spit Shine gate clear for {target_scale} upscale.", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        return {"abort": False, "vlm": vlm}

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
        is_remote = src_low in ("overseer_bridge", "mobile_voice", "remote", "voice_relay")
        if is_remote and cmd:
            self.emit_event("PHONE", f"\"{cmd}\"", lane=lane, write_log=False)

        tag = "VOICE CMD" if ("voice" in src_low or "overseer" in src_low) else "COMMAND"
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


# ==========================================================================
# 4. SINGLETON ACCESSOR, STAGE HOOK WRAPPERS & WIRELESS COMFYUI NODE
# ==========================================================================

_SUPERVISOR_INSTANCE: Optional[SmartAssistantSupervisor] = None
_SUPERVISOR_LOCK = threading.Lock()


def _is_assistant_excluded_lane(lane: Any = None, telemetry: Optional[Dict[str, Any]] = None) -> bool:
    """
    Returns True whenever the target lane/context is an isolated Matrix Sweep
    (Lane 99) or carries an active Matrix Sweep flag on SSG_BACKEND_BUS or telemetry.
    Smart Assistant must never intercept, audit, retry, or alter Lane 99 / sweep runs.
    """
    if lane is not None:
        try:
            lane_int = parse_bus_lane(lane, default=1)
        except Exception:
            try:
                lane_int = int(lane)
            except Exception:
                lane_int = None
        if lane_int == 99:
            return True
        if lane_int is not None and isinstance(SSG_BACKEND_BUS, dict):
            lane_bus = SSG_BACKEND_BUS.get(lane_int)
            if isinstance(lane_bus, dict):
                sw = lane_bus.get("matrix_sweep")
                if isinstance(sw, dict) and sw.get("active") is True:
                    return True
                if lane_bus.get("is_matrix_sweep") is True or lane_bus.get("sweep_active") is True:
                    return True
    if isinstance(telemetry, dict):
        if telemetry.get("is_matrix_sweep") is True or telemetry.get("sweep_active") is True:
            return True
        sw_t = telemetry.get("matrix_sweep")
        if isinstance(sw_t, dict) and sw_t.get("active") is True:
            return True
        t_lane = telemetry.get("bus_lane") if telemetry.get("bus_lane") is not None else telemetry.get("lane")
        if t_lane is not None:
            try:
                if parse_bus_lane(t_lane, default=1) == 99:
                    return True
            except Exception:
                pass
    return False


def get_assistant_supervisor() -> SmartAssistantSupervisor:
    global _SUPERVISOR_INSTANCE
    if _SUPERVISOR_INSTANCE is None:
        with _SUPERVISOR_LOCK:
            if _SUPERVISOR_INSTANCE is None:
                _SUPERVISOR_INSTANCE = SmartAssistantSupervisor()
    return _SUPERVISOR_INSTANCE


def is_assistant_armed(lane: Any = None, telemetry: Optional[Dict[str, Any]] = None) -> bool:
    if _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
        return False
    if _SUPERVISOR_INSTANCE is None:
        return False
    return _SUPERVISOR_INSTANCE.is_active_and_armed


def audit_prompt_if_active(lane: int = 1, positive_prompt: Optional[str] = None, regional_prompts: Optional[Dict[Any, str]] = None, telemetry: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
        return {"changed": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
    if not is_assistant_armed(lane=lane, telemetry=telemetry):
        return {"changed": False, "bypassed": True}
    return get_assistant_supervisor().audit_or_enhance_prompt(
        lane=lane, positive_prompt=positive_prompt, regional_prompts=regional_prompts, telemetry=telemetry
    )


def on_pass0_inspect(image: Any, expected_cast: int = 0, regional_boxes: Optional[List[Dict[str, Any]]] = None, prompt_text: str = "", seed: int = 0, attempt: int = 0, lane: int = 1) -> Dict[str, Any]:
    if _is_assistant_excluded_lane(lane=lane):
        return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
    if not is_assistant_armed(lane=lane):
        return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed}
    return get_assistant_supervisor().inspect_pass0(
        image=image, expected_cast=expected_cast, regional_boxes=regional_boxes,
        prompt_text=prompt_text, seed=seed, attempt=attempt, lane=lane,
    )


def on_pre_catfishin_inspect(image: Any, lane: int = 1, telemetry: Optional[Dict[str, Any]] = None, current_passes: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    if _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
        return {"abort": False, "pass_overrides": {}, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
    if not is_assistant_armed(lane=lane, telemetry=telemetry):
        return {"abort": False, "pass_overrides": {}}
    return get_assistant_supervisor().inspect_pre_catfishin(
        image=image, lane=lane, telemetry=telemetry, current_passes=current_passes
    )


def on_pre_spit_shine_inspect(image: Any, lane: int = 1, target_scale: str = "2K") -> Dict[str, Any]:
    if _is_assistant_excluded_lane(lane=lane):
        return {"abort": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
    if not is_assistant_armed(lane=lane):
        return {"abort": False}
    return get_assistant_supervisor().inspect_pre_spit_shine(image=image, lane=lane, target_scale=target_scale)


def get_assistant_sidecar_summary(lane: int = 1) -> List[str]:
    if _is_assistant_excluded_lane(lane=lane):
        return []
    if _SUPERVISOR_INSTANCE is None:
        return []
    return _SUPERVISOR_INSTANCE.get_sidecar_summary(lane=lane)


def report_assistant_exception(node_id: str, node_title: str, exc: Exception, lane: int = 1) -> None:
    if _is_assistant_excluded_lane(lane=lane):
        return
    if _SUPERVISOR_INSTANCE is None or not _SUPERVISOR_INSTANCE.get_config().get("active", False):
        return
    _SUPERVISOR_INSTANCE.capture_workflow_error(
        node_id=node_id, node_title=node_title, message=str(exc),
        tb_text=traceback.format_exc(), source="ssg_node", lane=lane,
    )


def on_comfy_prompt_queued() -> Dict[str, Any]:
    """
    Hook invoked when ComfyUI receives a /prompt queue submission.
    Instantly no-ops when Design Mode / Auto-Swap is off; otherwise unloads the Design model
    (`keep_alive: 0`) and swaps to Run Mode so ComfyUI receives 100% GPU VRAM.
    """
    if _SUPERVISOR_INSTANCE is None:
        return {"swapped": False, "reason": "uninitialized"}
    try:
        return _SUPERVISOR_INSTANCE.handle_queue_auto_swap()
    except Exception as exc:
        return {"swapped": False, "reason": f"error: {exc}"}


def on_comfy_idle(reason: str = "comfyui_idle") -> Dict[str, Any]:
    """
    Hook invoked when ComfyUI finishes execution, boots idle, or recovers from a workflow error.
    Bounces back to Design Mode (8B VRAM) whenever Run + Design Auto-Swap is enabled.
    """
    if _SUPERVISOR_INSTANCE is None:
        return {"ok": True, "recovered": False, "reason": "uninitialized"}
    try:
        return _SUPERVISOR_INSTANCE.handle_comfy_idle(reason=reason)
    except Exception as exc:
        return {"ok": False, "recovered": False, "reason": f"error: {exc}"}


class SSGSmartAssistant:
    """
    Wireless floating canvas supervisor (no target_socket, no noodle wires).
    Syncs live with the backend SmartAssistantSupervisor singleton over HTTP/WS.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ()
    RETURN_NAMES = ()
    FUNCTION = "sync_supervisor"
    OUTPUT_NODE = True
    CATEGORY = "SSG Network Logic/Assistant"

    def sync_supervisor(self, deck_config: str = "{}", unique_id=None, **kwargs):
        sup = get_assistant_supervisor()
        try:
            cfg = json.loads(deck_config) if isinstance(deck_config, str) and deck_config.strip() else {}
            if isinstance(cfg, dict) and cfg:
                sup.update_config(cfg, persist=False)
        except Exception:
            pass
        return {"ui": {"assistant_state": [sup.get_state_payload()]}, "result": ()}


NODE_CLASS_MAPPINGS = {
    "SSGSmartAssistant": SSGSmartAssistant,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGSmartAssistant": "SSG Smart Assistant",
}

# ==========================================================================
# 5. AIOHTTP API ROUTES (/ssg/assistant/*)
# ==========================================================================

_ASSISTANT_ROUTES_REGISTERED = False


def register_assistant_routes(router=None, force: bool = False) -> bool:
    global _ASSISTANT_ROUTES_REGISTERED
    if _ASSISTANT_ROUTES_REGISTERED and not force and router is None:
        return True
    if web is None:
        return False
    if router is None:
        if server is None or getattr(server, "PromptServer", None) is None:
            return False
        inst = getattr(server.PromptServer, "instance", None)
        if inst is None or getattr(inst, "app", None) is None:
            return False
        router = inst.app.router
    if getattr(router, "_ssg_assistant_routes_bound", False) and not force:
        return True


    bind_assistant_routes(router, web_mod=web, get_supervisor=get_assistant_supervisor)
    try:
        setattr(router, "_ssg_assistant_routes_bound", True)
    except Exception:
        pass
    _ASSISTANT_ROUTES_REGISTERED = True
    if callable(get_asset_index) and server is not None and getattr(getattr(server, "PromptServer", None), "instance", None) is not None:
        try:
            get_asset_index().start_background_delta_scan()
        except Exception:
            pass
    return True


try:
    register_assistant_routes()
except Exception as _route_err:
    print(f"{AW_BLUE}[SSG Smart Assistant Warning]{AW_RESET} Deferred route registration: {_route_err}")
