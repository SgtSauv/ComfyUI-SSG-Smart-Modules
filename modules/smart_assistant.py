# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/smart_assistant.py
# Status: Wireless Staged Vision/Workflow Supervisor Orchestrator.
#         Core helpers, Ollama/Voice clients, PromptTranslator, PilotToolExecutor,
#         PipelineCommandEngine, Mobile Voice UI, Supervisor mixins (inspection &
#         co-pilot), and HTTP route handlers live under modules/assistant_engines/
#         and are re-exported here for 100% backward compatibility.
# ==========================================================================

from __future__ import annotations

import copy
import gc
import json
import os
import re
import socket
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
        SupervisorCopilotMixin,
        SupervisorInspectionMixin,
        _CANCEL_SMALL_RE,
        _CONFIRM_SMALL_RE,
        _is_assistant_excluded_lane,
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
        SupervisorCopilotMixin,
        SupervisorInspectionMixin,
        _CANCEL_SMALL_RE,
        _CONFIRM_SMALL_RE,
        _is_assistant_excluded_lane,
    )


# ==========================================================================
# 1. STAGED VISION & WORKFLOW SUPERVISOR SINGLETON
# ==========================================================================



_RELAY_URL_CACHE_LOCK = threading.Lock()
_RELAY_URL_CACHE: Dict[int, Tuple[float, str, str]] = {}
_RELAY_URL_CACHE_TTL_SEC = 60.0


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


_VALID_HOST_HDR_RE = re.compile(r"^[a-zA-Z0-9.-]+(?::\d{1,5})?$")


def _detect_tailscale_https_base(port: int, timeout: float = 1.5, request: Any = None) -> Optional[str]:
    """Derives an external HTTPS base URL from incoming request headers without spawning subprocesses."""
    del port, timeout
    if request is None:
        return None
    try:
        headers = getattr(request, "headers", None) or {}
        forwarded_proto = str(headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip().lower()
        req_scheme = str(getattr(request, "scheme", "") or "").strip().lower()
        scheme = forwarded_proto or req_scheme
        if scheme != "https":
            return None
        raw_host = str(
            headers.get("X-Forwarded-Host")
            or headers.get("Host")
            or getattr(request, "host", "")
            or ""
        ).split(",", 1)[0].strip()
        if not raw_host or not _VALID_HOST_HDR_RE.match(raw_host):
            return None
        host_only = raw_host.split(":", 1)[0].lower()
        if host_only in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            return None
        return f"https://{raw_host}"
    except Exception:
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
    ts_base = _detect_tailscale_https_base(port=port, request=request)
    if ts_base:
        url = f"{ts_base}/ssg/assistant/voice"
        source = "tailscale" if ".ts.net" in ts_base.lower() else "https"
        return url, source

    now = time.monotonic()
    if not force_refresh:
        with _RELAY_URL_CACHE_LOCK:
            cached = _RELAY_URL_CACHE.get(port)
            if cached and (now - cached[0]) < _RELAY_URL_CACHE_TTL_SEC:
                return cached[1], cached[2]

    host = _detect_lan_ipv4_or_hostname()
    url = f"http://{host}:{port}/ssg/assistant/voice"
    source = "lan"

    with _RELAY_URL_CACHE_LOCK:
        _RELAY_URL_CACHE[port] = (now, url, source)
    return url, source


class SmartAssistantSupervisor(SupervisorInspectionMixin, SupervisorCopilotMixin):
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
        - Immediately unloads all resident Ollama models (keep_alive: 0).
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

        OllamaCpuClient.unload_design_model_for_queue(
            ollama_url=ollama_url,
            model_name=design_model,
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
            unload_res = OllamaCpuClient.unload_design_model_for_queue(
                ollama_url=str(cfg.get("ollama_url") or "http://127.0.0.1:11434"),
                model_name=design_model,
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

        # Even if not in Design Mode (e.g. a manual VRAM model is loaded), verify & unload Ollama VRAM
        resident = OllamaCpuClient._query_ps_vram_models(ollama_url, timeout=1.0)
        if not resident:
            return {"swapped": False, "mode": "run", "reason": "vram_already_clear"}
        unload_res = OllamaCpuClient.unload_design_model_for_queue(
            ollama_url=ollama_url,
            model_name=resident[0],
        )
        if unload_res.get("ollama_unloaded"):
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
            self._banner_state, self._banner_level = self._compute_idle_banner()
            if persist:
                self._save_persisted_config()

        if unload_design_target:
            OllamaCpuClient.unload_design_model_for_queue(
                ollama_url=ollama_url_snapshot,
                model_name=unload_design_target,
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


# ==========================================================================
# 4. SINGLETON ACCESSOR, STAGE HOOK WRAPPERS & WIRELESS COMFYUI NODE
# ==========================================================================

_SUPERVISOR_INSTANCE: Optional[SmartAssistantSupervisor] = None
_SUPERVISOR_LOCK = threading.Lock()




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
