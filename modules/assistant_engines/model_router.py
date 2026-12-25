# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/model_router.py
# Status: ComfyUI-queue-aware 4-bucket small vs. large model routing helper
#         for Smart Assistant Co-Pilot turns.
# ==========================================================================

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

try:
    import server
except ImportError:
    server = None

BUCKET_ALWAYS_SMALL = "always_small"
BUCKET_ALWAYS_LARGE = "always_large"
BUCKET_PREFER_LARGE_FALLBACK_SMALL = "prefer_large_fallback_small"
BUCKET_PREFER_SMALL_UPGRADE_LARGE = "prefer_small_upgrade_large"

MODEL_ROUTING_BUCKETS: Tuple[str, ...] = (
    BUCKET_ALWAYS_SMALL,
    BUCKET_ALWAYS_LARGE,
    BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    BUCKET_PREFER_SMALL_UPGRADE_LARGE,
)

TASK_HINT_BUCKET_MAP: Dict[str, str] = {
    # Bucket 1: always_small
    "ui_toggle": BUCKET_ALWAYS_SMALL,
    "toggle": BUCKET_ALWAYS_SMALL,
    "lock_vault": BUCKET_ALWAYS_SMALL,
    "unlock_vault": BUCKET_ALWAYS_SMALL,
    "undo": BUCKET_ALWAYS_SMALL,
    "clear": BUCKET_ALWAYS_SMALL,
    "command_list": BUCKET_ALWAYS_SMALL,
    "status_check": BUCKET_ALWAYS_SMALL,
    "preset_switch": BUCKET_ALWAYS_SMALL,
    "mode_switch": BUCKET_ALWAYS_SMALL,
    "refresh_index": BUCKET_ALWAYS_SMALL,
    # Bucket 2: always_large
    "diagnose_generation": BUCKET_ALWAYS_LARGE,
    "generation_diagnosis": BUCKET_ALWAYS_LARGE,
    "fix_it_bundle": BUCKET_ALWAYS_LARGE,
    "rag_deep_dive": BUCKET_ALWAYS_LARGE,
    "architecture_deep_dive": BUCKET_ALWAYS_LARGE,
    "manual_deep_dive": BUCKET_ALWAYS_LARGE,
    "workflow_diagnosis": BUCKET_ALWAYS_LARGE,
    # Bucket 3: prefer_large_fallback_small
    "prompt_creation": BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    "prompt_brainstorm": BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    "prompt_rewrite": BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    "regional_staging": BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    "dialect_translation": BUCKET_PREFER_LARGE_FALLBACK_SMALL,
    # Bucket 4: prefer_small_upgrade_large
    "casual_qa": BUCKET_PREFER_SMALL_UPGRADE_LARGE,
    "lora_recommend": BUCKET_PREFER_SMALL_UPGRADE_LARGE,
    "asset_recommend": BUCKET_PREFER_SMALL_UPGRADE_LARGE,
    "quick_tweak": BUCKET_PREFER_SMALL_UPGRADE_LARGE,
    "mugshot_edit": BUCKET_PREFER_SMALL_UPGRADE_LARGE,
}

_ALWAYS_SMALL_RE = re.compile(
    r"^\s*(?:"
    r"(?:show\s+)?command\s+list|help\s+commands?|commands?|"
    r"undo(?:\s+last(?:\s+edit)?)?|"
    r"clear(?:\s+chat|\s+prompt|\s+logs?)?|"
    r"(?:lock|unlock|freeze|unfreeze|flush)\s+(?:the\s+)?(?:smart\s+)?vault\b.*|"
    r"(?:switch|set|enter|go\s+to)\s+(?:pipeline\s+to\s+)?(?:fast\s+draft|full\s+finish|run\s+mode|design\s+mode)\b.*|"
    r"(?:toggle|enable|disable|arm|disarm|bypass|unbypass|mute|unmute)\s+\S+(?:\s+\S+){0,5}|"
    r"(?:check\s+)?(?:quick\s+)?status|ping|refresh\s+(?:asset\s+)?index"
    r")\s*[.!?]*\s*$",
    re.IGNORECASE,
)

_ALWAYS_LARGE_RE = re.compile(
    r"(?:"
    r"\bdiagnos(?:e|is|ing)\b|"
    r"\bfix[-\s]?it\s+bundle\b|"
    r"\bwhy\s+(?:is|does|did)\s+(?:my|the|this)\s+(?:image|render|gen(?:eration)?|output|face|hands?|workflow|model|lora)\b|"
    r"\b(?:fried|washed\s+out|overcooked|burnt|blurry\s+output|artifacts?|corrupt(?:ed)?|broken\s+workflow|failing\s+render)\b|"
    r"\b(?:deep\s+dive|architecture\s+(?:review|overview|deep\s+dive|explanation)|manual\s+deep\s+dive|rag\s+lookup)\b|"
    r"\bexplain\s+(?:the\s+)?(?:ssg\s+)?(?:bus|pipeline|v4|wireless|model\s+matrix)\s+architecture\b|"
    r"\bmulti[-\s]?step\s+(?:diagnosis|troubleshoot(?:ing)?|audit)\b|"
    r"\btroubleshoot(?:ing)?\s+(?:my|the|this)\s+(?:render|generation|workflow|settings|pipeline)\b"
    r")",
    re.IGNORECASE,
)

_PREFER_LARGE_FALLBACK_SMALL_RE = re.compile(
    r"(?:"
    r"\b(?:create|write|make|build|craft|draft|compose|generate|design|give\s+me)\s+"
    r"(?:a|an|me\s+a|me\s+an|some|new|detailed|full|custom)?\s*"
    r"(?:positive\s+|negative\s+|nsfw\s+|sfw\s+|flux\s+|sdxl\s+|illustrious\s+|pony\s+|booru\s+|regional\s+)?prompts?\b|"
    r"\bprompt\s+(?:for|about|of|idea|ideas|brainstorm|rewrite|rework|variation|variations|expansion)\b|"
    r"\b(?:brainstorm|rewrite|rework|expand|polish|enhance)\s+(?:a\s+|an\s+|this\s+|the\s+|my\s+)?(?:prompt|scene|concept|idea)\b|"
    r"\b(?:translate|convert|adapt)\s+(?:this\s+|the\s+|my\s+)?prompt\b|"
    r"\b(?:convert|rewrite|translate)\s+(?:to|into|for)\s+(?:danbooru|booru|illustrious|pony|flux|krea|chroma|sdxl|prose|dit)\b|"
    r"\b(?:regional\s+(?:staging|cast|plan|boxes?|prompts?)|multi[-\s]?character\s+(?:scene|staging|plan|prompt)|"
    r"(?:2|3|4|two|three|four)[-\s]?(?:cast|character|person)\s+(?:scene|staging|prompt|setup))\b"
    r")",
    re.IGNORECASE,
)

_PREFER_SMALL_UPGRADE_LARGE_RE = re.compile(
    r"(?:"
    r"\b(?:find|recommend|suggest|pick)\s+(?:a\s+|an\s+|some\s+)?(?:lora|loras|checkpoint|model|asset|style)\b|"
    r"\bmugshot\b|\bkeep\s+the\s+face\b|\bswap\s+(?:the\s+)?(?:outfit|background|hair|clothes)\b|"
    r"\b(?:tweak|nudge|adjust|make\s+it\s+(?:brighter|darker|warmer|cooler|sharper|softer))\b"
    r")",
    re.IGNORECASE,
)


def get_comfy_queue_counts(
    supervisor: Any = None,
    prompt_queue: Any = None,
) -> Dict[str, Any]:
    """
    Inspects ComfyUI's live PromptServer queue (queue_running / queue_pending)
    safely without throwing in headless or unit-test environments.
    """
    pq = prompt_queue
    if pq is None:
        try:
            if server is not None and getattr(server, "PromptServer", None) is not None:
                inst = getattr(server.PromptServer, "instance", None)
                pq = getattr(inst, "prompt_queue", None) if inst is not None else None
        except Exception:
            pq = None

    if pq is not None:
        try:
            get_cur = getattr(pq, "get_current_queue", None)
            if callable(get_cur):
                cur = get_cur()
                if isinstance(cur, (tuple, list)) and len(cur) >= 2:
                    running = len(cur[0] or [])
                    pending = len(cur[1] or [])
                    return {
                        "queue_running": max(0, int(running)),
                        "queue_pending": max(0, int(pending)),
                        "busy": bool(running > 0 or pending > 0),
                        "source": "prompt_queue.get_current_queue",
                    }
        except Exception:
            pass

        try:
            get_rem = getattr(pq, "get_queue_remaining", None)
            if callable(get_rem):
                rem = max(0, int(get_rem()))
                return {
                    "queue_running": 1 if rem > 0 else 0,
                    "queue_pending": max(0, rem - 1),
                    "busy": bool(rem > 0),
                    "source": "prompt_queue.get_queue_remaining",
                }
        except Exception:
            pass

    sup_running = bool(getattr(supervisor, "_comfy_running", False)) if supervisor is not None else False
    return {
        "queue_running": 1 if sup_running else 0,
        "queue_pending": 0,
        "busy": sup_running,
        "source": "supervisor_flag",
    }


def is_comfy_queue_busy(
    supervisor: Any = None,
    prompt_queue: Any = None,
) -> Tuple[bool, Dict[str, Any]]:
    """Returns `(comfy_busy, queue_info)` from live ComfyUI queue state."""
    info = get_comfy_queue_counts(supervisor=supervisor, prompt_queue=prompt_queue)
    return bool(info.get("busy", False)), info


def classify_routing_bucket(
    user_message: str = "",
    task_hint: Optional[str] = None,
    bucket: Optional[str] = None,
) -> Tuple[str, str]:
    """Maps a request to one of the 4 canonical buckets and returns `(bucket, reason)`."""
    if bucket:
        clean_b = str(bucket).strip().lower()
        if clean_b in MODEL_ROUTING_BUCKETS:
            return clean_b, f"explicit bucket '{clean_b}'"

    if task_hint:
        clean_h = str(task_hint).strip().lower()
        if clean_h in MODEL_ROUTING_BUCKETS:
            return clean_h, f"explicit bucket hint '{clean_h}'"
        if clean_h in TASK_HINT_BUCKET_MAP:
            mapped = TASK_HINT_BUCKET_MAP[clean_h]
            return mapped, f"task_hint '{clean_h}' -> {mapped}"

    text = str(user_message or "").strip()
    if not text:
        return BUCKET_PREFER_SMALL_UPGRADE_LARGE, "empty message defaulted to everyday bucket"
    if _ALWAYS_SMALL_RE.search(text):
        return BUCKET_ALWAYS_SMALL, "simple deterministic command/toggle/status"
    if _ALWAYS_LARGE_RE.search(text):
        return BUCKET_ALWAYS_LARGE, "deep diagnosis, Fix-It synthesis, or architecture/manual deep-dive"
    if _PREFER_LARGE_FALLBACK_SMALL_RE.search(text):
        return BUCKET_PREFER_LARGE_FALLBACK_SMALL, "prompt creation/brainstorming, regional staging, or dialect translation"
    if _PREFER_SMALL_UPGRADE_LARGE_RE.search(text):
        return BUCKET_PREFER_SMALL_UPGRADE_LARGE, "everyday asset lookup, quick tweak, or mugshot edit"
    return BUCKET_PREFER_SMALL_UPGRADE_LARGE, "general conversational Q&A"


def resolve_remote_target(cfg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Resolves the configured Network / Remote Ollama target when `remote_ollama_url` is set.
    Prefers `remote_design_model` when configured (for both Design and Run tasks — no ComfyUI
    VRAM conflict on a remote host), else falls back to `remote_ollama_model`.
    Returns None when no remote endpoint or remote model is configured.
    """
    if not isinstance(cfg, dict):
        return None
    remote_url = str(cfg.get("remote_ollama_url") or "").strip()
    if not remote_url:
        return None
    remote_design = str(cfg.get("remote_design_model") or "").strip()
    remote_run = str(cfg.get("remote_ollama_model") or "").strip()
    if remote_design:
        return {
            "host": "cloud",
            "is_remote": True,
            "ollama_url": remote_url,
            "mode": "design",
            "model": remote_design,
            "use_gpu": True,
            "keep_alive": str(cfg.get("design_keep_alive") or "5m").strip() or "5m",
            "ram_sweep": False,
        }
    if remote_run:
        return {
            "host": "cloud",
            "is_remote": True,
            "ollama_url": remote_url,
            "mode": "run",
            "model": remote_run,
            "use_gpu": True,
            "keep_alive": "5m",
            "ram_sweep": False,
        }
    return None


def route_model_for_task(
    user_message: str = "",
    *,
    task_hint: Optional[str] = None,
    bucket: Optional[str] = None,
    comfy_busy: bool = False,
    has_design_model: bool = True,
    allow_auto_upgrade: bool = True,
    vram_locked: bool = False,
    force_small: bool = False,
    remote_available: bool = False,
    remote_has_design: bool = False,
) -> Dict[str, Any]:
    """
    Resolves `(model_tier, reason)` for a request based on remote-first priority
    and, for local execution, the 4-bucket ComfyUI-queue-aware classification.
    Remote endpoints bypass ComfyUI busy/VRAM gating and 4-bucket deferrals completely.
    Local execution never routes to `large` while `comfy_busy` or `vram_locked` is True.
    """
    resolved_bucket, match_reason = classify_routing_bucket(
        user_message=user_message, task_hint=task_hint, bucket=bucket,
    )
    if remote_available:
        tier = "large" if remote_has_design else "small"
        mode_lbl = "design" if remote_has_design else "run"
        return {
            "bucket": resolved_bucket, "model_tier": tier, "use_gpu": True,
            "host": "cloud", "is_remote": True,
            "deferred": False, "needs_confirm": False, "blocked_reason": "",
            "has_design_model": bool(remote_has_design or has_design_model),
            "comfy_busy": bool(comfy_busy),
            "reason": f"remote_first ({resolved_bucket}): routing {match_reason} to remote {mode_lbl} model (no ComfyUI VRAM gating)",
            "user_notice": "",
        }
    gpu_blocked = bool(comfy_busy or vram_locked)
    can_use_large = bool(has_design_model and allow_auto_upgrade and not gpu_blocked)

    if resolved_bucket == BUCKET_ALWAYS_SMALL:
        return {
            "bucket": resolved_bucket, "model_tier": "small", "use_gpu": False,
            "host": "local", "is_remote": False,
            "deferred": False, "needs_confirm": False, "blocked_reason": "",
            "has_design_model": bool(has_design_model), "comfy_busy": bool(comfy_busy),
            "reason": f"always_small: {match_reason} (runs on small CPU model)",
            "user_notice": "",
        }

    if resolved_bucket == BUCKET_ALWAYS_LARGE:
        if not has_design_model:
            return {
                "bucket": resolved_bucket, "model_tier": "deferred", "use_gpu": False,
                "host": "local", "is_remote": False,
                "deferred": True, "needs_confirm": False, "blocked_reason": "no_design_model",
                "has_design_model": False, "comfy_busy": bool(comfy_busy),
                "reason": "always_large: blocked because no design_model is configured (small-model-only mode)",
                "user_notice": (
                    f"This function ({match_reason}) requires a configured Design Mode (large) model "
                    "and is unavailable in small-model-only mode. To unlock full functionality, configure "
                    "a large Design Model in Settings alongside your small Run Model."
                ),
            }
        if gpu_blocked:
            why = "ComfyUI is still running" if comfy_busy else "GPU VRAM is locked"
            return {
                "bucket": resolved_bucket, "model_tier": "deferred", "use_gpu": False,
                "host": "local", "is_remote": False,
                "deferred": True, "needs_confirm": False,
                "blocked_reason": "comfy_busy" if comfy_busy else "vram_locked",
                "has_design_model": True, "comfy_busy": bool(comfy_busy),
                "reason": f"always_large: blocked because {why} (requires larger model)",
                "user_notice": (
                    f"This function isn't available on the small model. Please wait until {why} "
                    "finishes so I can access the larger Design model."
                ),
            }
        return {
            "bucket": resolved_bucket, "model_tier": "large", "use_gpu": True,
            "host": "local", "is_remote": False,
            "deferred": False, "needs_confirm": False, "blocked_reason": "",
            "has_design_model": True, "comfy_busy": bool(comfy_busy),
            "reason": f"always_large: ComfyUI idle, routing {match_reason} to large model",
            "user_notice": "",
        }

    why_small = (
        "ComfyUI is busy" if comfy_busy
        else ("VRAM is locked" if vram_locked else ("no design_model configured" if not has_design_model else "auto-swap disabled"))
    )
    if resolved_bucket == BUCKET_PREFER_LARGE_FALLBACK_SMALL:
        if can_use_large:
            return {
                "bucket": resolved_bucket, "model_tier": "large", "use_gpu": True,
                "host": "local", "is_remote": False,
                "deferred": False, "needs_confirm": False, "blocked_reason": "",
                "has_design_model": True, "comfy_busy": bool(comfy_busy),
                "reason": f"prefer_large_fallback_small: ComfyUI idle, routing {match_reason} to large model",
                "user_notice": "",
            }
        if has_design_model and gpu_blocked and not force_small:
            why = "ComfyUI finishes running" if comfy_busy else "GPU VRAM frees up"
            return {
                "bucket": resolved_bucket, "model_tier": "confirm_small", "use_gpu": False,
                "host": "local", "is_remote": False,
                "deferred": False, "needs_confirm": True, "blocked_reason": "confirm_small_fallback",
                "has_design_model": True, "comfy_busy": bool(comfy_busy),
                "reason": f"prefer_large_fallback_small: {why_small}, awaiting confirmation to run on small model",
                "user_notice": (
                    f"This task ({match_reason}) works best on the larger Design model, which is currently "
                    f"unavailable while {why_small}. Would you like to continue now with the small model, "
                    f"or wait until {why} for a better result? (Reply 'yes' / 'continue' or click the button below.)"
                ),
            }
        return {
            "bucket": resolved_bucket, "model_tier": "small", "use_gpu": False,
            "host": "local", "is_remote": False,
            "deferred": False, "needs_confirm": False, "blocked_reason": "",
            "has_design_model": bool(has_design_model), "comfy_busy": bool(comfy_busy),
            "reason": (
                f"prefer_large_fallback_small: user confirmed small model while {why_small}"
                if (has_design_model and gpu_blocked and force_small)
                else f"prefer_large_fallback_small: {why_small}, running on small model"
            ),
            "user_notice": "",
        }

    if can_use_large:
        return {
            "bucket": resolved_bucket, "model_tier": "large", "use_gpu": True,
            "host": "local", "is_remote": False,
            "deferred": False, "needs_confirm": False, "blocked_reason": "",
            "has_design_model": True, "comfy_busy": bool(comfy_busy),
            "reason": f"prefer_small_upgrade_large: ComfyUI idle, upgrading {match_reason} to large model",
            "user_notice": "",
        }
    return {
        "bucket": resolved_bucket, "model_tier": "small", "use_gpu": False,
        "host": "local", "is_remote": False,
        "deferred": False, "needs_confirm": False, "blocked_reason": "",
        "has_design_model": bool(has_design_model), "comfy_busy": bool(comfy_busy),
        "reason": f"prefer_small_upgrade_large: {why_small}, staying on fast small model",
        "user_notice": "",
    }
