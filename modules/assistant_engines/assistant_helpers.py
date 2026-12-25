# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/assistant_helpers.py
# Status: Shared constants, VRAM telemetry, model family detection, chip
#         catalogs, LoRA trigger helpers, geometry helpers, Markdown logger,
#         and command override snapshot container for Smart Assistant.
# ==========================================================================

from __future__ import annotations

import base64
import copy
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

try:
    import torch
except ImportError:
    torch = None

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from ssg_prompt_core import get_user_ssg_dir
except ImportError:
    from data.core.ssg_prompt_core import get_user_ssg_dir

try:
    from ..assistant_asset_index import get_asset_index
except ImportError:
    try:
        from modules.assistant_asset_index import get_asset_index
    except ImportError:
        get_asset_index = None

try:
    from ssg_model_matrix import SSG_MODEL_MATRIX
except ImportError:
    try:
        from data.core.ssg_model_matrix import SSG_MODEL_MATRIX
    except ImportError:
        SSG_MODEL_MATRIX = {}

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

RECOMMENDED_OLLAMA_MODEL = ""
RECOMMENDED_RUN_MODELS = ("huihui_ai/qwen3.5-abliterated:4b",)
RECOMMENDED_DESIGN_MODELS = ("huihui_ai/qwen3.5-abliterated:9b",)
ASSISTANT_MODE_OPTIONS = ("run", "design")
VRAM_HARD_CUTOFF_PCT = 95.0
_VRAM_PCT_CACHE_LOCK = threading.Lock()
_VRAM_PCT_CACHE_TS: float = 0.0
_VRAM_PCT_CACHE_VAL: Optional[float] = None


def invalidate_vram_pct_cache() -> None:
    """Clears the short-TTL live GPU VRAM percentage cache."""
    global _VRAM_PCT_CACHE_TS, _VRAM_PCT_CACHE_VAL
    with _VRAM_PCT_CACHE_LOCK:
        _VRAM_PCT_CACHE_TS = 0.0
        _VRAM_PCT_CACHE_VAL = None


def get_live_vram_usage_pct(cache_ttl: float = 0.75) -> Optional[float]:
    """
    Lightweight live GPU VRAM usage percentage (0.0-100.0).
    Uses torch.cuda.mem_get_info() when available, with a safe nvidia-smi fallback
    and a short TTL cache so repeated checks never stall execution.
    Returns None when GPU telemetry is unavailable.
    """
    global _VRAM_PCT_CACHE_TS, _VRAM_PCT_CACHE_VAL
    now = time.monotonic()
    if cache_ttl > 0.0:
        with _VRAM_PCT_CACHE_LOCK:
            if _VRAM_PCT_CACHE_TS > 0.0 and (now - _VRAM_PCT_CACHE_TS) < cache_ttl:
                return _VRAM_PCT_CACHE_VAL

    pct: Optional[float] = None
    try:
        if torch is not None and torch.cuda.is_available():
            free_b, total_b = torch.cuda.mem_get_info()
            if total_b and total_b > 0:
                used_b = max(0.0, float(total_b) - float(free_b))
                pct = max(0.0, min(100.0, (used_b / float(total_b)) * 100.0))
    except Exception:
        pct = None

    if pct is None:
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            proc = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=1.0,
                creationflags=creationflags,
            )
            if proc.returncode == 0 and proc.stdout:
                first_line = proc.stdout.strip().splitlines()[0].strip()
                parts = [p.strip() for p in first_line.split(",")]
                if len(parts) >= 2:
                    used_mb = float(parts[0])
                    total_mb = float(parts[1])
                    if total_mb > 0:
                        pct = max(0.0, min(100.0, (used_mb / total_mb) * 100.0))
        except Exception:
            pct = None

    if pct is not None:
        pct = round(pct, 2)
    with _VRAM_PCT_CACHE_LOCK:
        _VRAM_PCT_CACHE_TS = now
        _VRAM_PCT_CACHE_VAL = pct
    return pct
STAGE_DEPTH_OPTIONS = ("Pass 0 Only", "Pass 0 + Detailer", "Full Pipeline")
PROMPT_ENHANCE_OPTIONS = ("Off", "Audit & Fix", "Enhance + Audit")
STRICTNESS_OPTIONS = ("Lenient", "Balanced", "Strict")
COMPUTE_TARGET_OPTIONS = (
    "CPU Only (Zero VRAM)",
)
CPU_THREAD_MODE_OPTIONS = ("physical", "balanced", "max")
VOICE_PROVIDER_OPTIONS = ("browser", "custom_openai", "companion_bridge")

STRICTNESS_THRESHOLDS = {
    "Lenient": {"min_score": 4.5, "max_severity": 7, "abort_stage2": 8},
    "Balanced": {"min_score": 6.5, "max_severity": 5, "abort_stage2": 7},
    "Strict": {"min_score": 8.0, "max_severity": 3, "abort_stage2": 5},
}

DEFAULT_ASSISTANT_CONFIG: Dict[str, Any] = {
    "active": False,
    "armed": True,
    "assistant_mode": "run",
    "stage_depth": "Pass 0 + Detailer",
    "prompt_enhance": "Audit & Fix",
    "strictness": "Balanced",
    "max_retries": 3,
    "compute_target": "CPU Only (Zero VRAM)",
    "cpu_thread_mode": "physical",
    "ram_sweep_enabled": True,
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_model": RECOMMENDED_OLLAMA_MODEL,
    "design_model": "",
    "remote_ollama_url": "",
    "remote_ollama_model": "",
    "remote_design_model": "",
    "auto_swap_on_queue": True,
    "design_keep_alive": "5m",
    "enable_vlm_secondary": True,
    "enable_pin_auto_adjust": True,
    "enable_zdepth_auto_swap": True,
    "enable_catfishin_auto_route": True,
    "enable_physics_sanity_check": True,
    "voice_provider": "browser",
    "voice_server_url": "",
    "voice_api_key": "",
    "voice_name": "alloy",
    "voice_auto_reply": False,
}

_PIN_MIN_BOUND = 0.12
_PIN_MAX_BOUND = 0.88
_PIN_MIN_SEPARATION = 0.18
_SAFE_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SAFE_HOUR_RE = re.compile(r"^\d{2}$")
_SAFE_MD_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.md$")

_VLM_MODEL_HINTS = (
    "qwen3.5", "qwen3_5", "qwen3-vl", "qwen3vl", "qwen2.5-vl", "qwen2.5vl", "qwen2-vl",
    "llava", "minicpm-v", "llama3.2-vision", "gemma3", "moondream",
    "vision", "-vl", "vl:",
)

_SOLO_BLEED_RE = re.compile(
    r"\b(?:1girl|1boy|solo\s+focus|solo|single\s+person|single\s+character)\b",
    re.IGNORECASE,
)
_WEIGHT_PAREN_RE = re.compile(r"\(([^():]+):[0-9.]+\)")
_BOORU_UNDERSCORE_RE = re.compile(r"\b([a-z0-9]+)_([a-z0-9_]+)\b")

_ILLUSTRIOUS_SUBSTRING_TOKENS = (
    "illustrious", "ilxl", "illuxl", "noobai", "noob", "animagine",
    "wainsfw", "wai_nsfw", "hassaku", "rouwei", "chenkin", "janku",
    "plantmilk", "amanatsu", "konpa", "raemu", "obsession",
    "miaomiao", "ilustmix", "prefectillustrious", "prefect_illustrious",
    "novaanime", "nova_anime", "nova3dcg", "nova_3dcg", "kohaku",
    "derbypie", "sweetpie", "applepie", "cherrypie", "illustrious_pie",
    "illustrious_finetune", "cyberrealistic_il",
)
_ILLUSTRIOUS_BOUNDARY_RE = re.compile(r"(?:^|[^a-z0-9])(?:wai|il)(?:[^a-z0-9]|$)", re.IGNORECASE)


def _kw_matches_probe(kw_low: str, low_probe: str) -> bool:
    if not kw_low:
        return False
    if len(kw_low) <= 3:
        return bool(re.search(rf"(?:^|[^a-z0-9]){re.escape(kw_low)}(?:[^a-z0-9]|$)", low_probe))
    return kw_low in low_probe


def _matches_illustrious_tokens(probe_text: str) -> bool:
    low = str(probe_text or "").strip().lower().replace("\\", "/")
    if not low:
        return False
    if any(tok in low for tok in _ILLUSTRIOUS_SUBSTRING_TOKENS) or _ILLUSTRIOUS_BOUNDARY_RE.search(low):
        return True
    for fam_key in ("illustrious", "illustrious_finetune", "illustrious_pie"):
        spec = SSG_MODEL_MATRIX.get(fam_key)
        for kw in (getattr(spec, "sniff_keywords", None) or ()):
            if _kw_matches_probe(str(kw or "").strip().lower(), low):
                return True
    return False


def _sniff_matrix_family(probe_text: str) -> str:
    low = str(probe_text or "").strip().lower().replace("\\", "/")
    if not low:
        return ""
    if _matches_illustrious_tokens(low):
        return "illustrious"
    for f_key, f_spec in (SSG_MODEL_MATRIX or {}).items():
        fk_low = str(f_key or "").strip().lower()
        if not fk_low or fk_low == "sdxl_base":
            continue
        for kw in (getattr(f_spec, "sniff_keywords", None) or ()):
            if _kw_matches_probe(str(kw or "").strip().lower(), low):
                return "illustrious" if fk_low.startswith("illustrious") else fk_low
    return ""


_LOCAL_MODEL_FAMILY_CACHE: Dict[str, str] = {}


def _resolve_model_family_from_local_metadata(model_hint: str) -> str:
    """
    Lightweight local fallback when a bare model stem (e.g. 'randomMIX25D_v10')
    contains no static family tokens. Checks assistant_asset_index and local
    checkpoint/unet paths + sibling .metadata.json / .civitai.info sidecars.
    """
    hint = str(model_hint or "").strip()
    if not hint or hint.lower() in ("none", "auto", "unknown"):
        return ""
    cache_key = hint.replace("\\", "/").lower()
    if cache_key in _LOCAL_MODEL_FAMILY_CACHE:
        return _LOCAL_MODEL_FAMILY_CACHE[cache_key]

    resolved = ""
    try:
        idx = get_asset_index() if callable(get_asset_index) else None
        if idx is not None:
            stem_q = os.path.splitext(os.path.basename(hint.replace("\\", "/")))[0]
            if stem_q:
                hits = idx.search(query=stem_q, asset_type="model", limit=5) or []
                for h in hits:
                    rel = str(h.get("rel_path") or "").replace("\\", "/")
                    h_stem = os.path.splitext(os.path.basename(rel))[0]
                    if h_stem.lower() == stem_q.lower() or rel.lower().endswith(cache_key):
                        h_fam = str(h.get("family") or "").strip().lower()
                        h_base = str(h.get("base_model") or "").strip().lower()
                        probe = f"{h_fam} {h_base} {rel}".strip()
                        if _matches_illustrious_tokens(probe):
                            resolved = "illustrious_finetune" if h_fam == "illustrious_finetune" else "illustrious"
                            break
                        if h_fam and h_fam not in ("unknown", "sdxl_base"):
                            resolved = h_fam
                            break
                        sniffed = _sniff_matrix_family(probe)
                        if sniffed:
                            resolved = sniffed
                            break
    except Exception:
        pass

    if not resolved and folder_paths is not None:
        try:
            norm_hint = hint.replace("\\", "/")
            for prefix in ("Checkpoints/", "Diffusion_Models/", "GGUF/"):
                if norm_hint.startswith(prefix):
                    norm_hint = norm_hint[len(prefix):]
                    break
            target_stem = os.path.splitext(os.path.basename(norm_hint))[0].lower()
            matched_rel = ""
            matched_full = ""
            for cat in ("checkpoints", "diffusion_models", "unet"):
                try:
                    fp = folder_paths.get_full_path(cat, norm_hint)
                    if fp and os.path.isfile(fp):
                        matched_full = fp
                        matched_rel = norm_hint
                        break
                except Exception:
                    pass
                try:
                    flist = folder_paths.get_filename_list(cat) or []
                except Exception:
                    flist = []
                for rel in flist:
                    rel_slash = str(rel or "").replace("\\", "/")
                    if os.path.splitext(os.path.basename(rel_slash))[0].lower() == target_stem:
                        matched_rel = rel_slash
                        try:
                            matched_full = folder_paths.get_full_path(cat, rel) or ""
                        except Exception:
                            matched_full = ""
                        break
                if matched_rel or matched_full:
                    break

            probe_parts = [matched_rel, matched_full]
            if matched_full and os.path.isfile(matched_full):
                base_stem = os.path.splitext(matched_full)[0]
                for sc_path in (f"{base_stem}.metadata.json", f"{matched_full}.metadata.json", f"{base_stem}.civitai.info"):
                    if os.path.isfile(sc_path):
                        try:
                            with open(sc_path, "r", encoding="utf-8", errors="ignore") as fh:
                                sc = json.load(fh)
                            if isinstance(sc, dict):
                                civ = sc.get("civitai") if isinstance(sc.get("civitai"), dict) else {}
                                civ_model = civ.get("model") if isinstance(civ.get("model"), dict) else {}
                                probe_parts.extend([
                                    str(sc.get("base_model") or ""),
                                    str(sc.get("baseModel") or ""),
                                    str(civ.get("baseModel") or ""),
                                    str(civ.get("base_model") or ""),
                                    str(sc.get("model_name") or ""),
                                    str(civ_model.get("name") or ""),
                                    str(civ_model.get("description") or "")[:400],
                                ])
                        except Exception:
                            pass
                        break

            combined_local = " | ".join(p for p in probe_parts if p and str(p).strip())
            if combined_local:
                if _matches_illustrious_tokens(combined_local):
                    resolved = "illustrious"
                else:
                    sniffed = _sniff_matrix_family(combined_local)
                    if sniffed:
                        resolved = sniffed
        except Exception:
            pass

    if len(_LOCAL_MODEL_FAMILY_CACHE) > 256:
        _LOCAL_MODEL_FAMILY_CACHE.clear()
    _LOCAL_MODEL_FAMILY_CACHE[cache_key] = resolved
    return resolved


def resolve_model_family_key(
    raw_family: str = "",
    model_hint: str = "",
    dialect_hint: str = "",
    bus_lane: Optional[Dict[str, Any]] = None,
    telemetry: Optional[Dict[str, Any]] = None,
) -> str:
    """Authoritative architecture resolver: reads bus['model'] + matrix + checkpoint tokens."""
    lane_dict = bus_lane if isinstance(bus_lane, dict) else {}
    telem = telemetry if isinstance(telemetry, dict) else {}
    model_bus = lane_dict.get("model") if isinstance(lane_dict.get("model"), dict) else {}
    ingestion_bus = lane_dict.get("ingestion") if isinstance(lane_dict.get("ingestion"), dict) else {}
    prompting_bus = lane_dict.get("prompting") if isinstance(lane_dict.get("prompting"), dict) else {}
    sampling_bus = lane_dict.get("sampling") if isinstance(lane_dict.get("sampling"), dict) else {}
    loras_bus = lane_dict.get("loras") if isinstance(lane_dict.get("loras"), dict) else {}

    explicit_candidates = (
        raw_family, telem.get("family_key"), telem.get("upstream_family"), telem.get("target_model"),
        model_bus.get("family_key"), model_bus.get("target_lora_key"),
        ingestion_bus.get("family_key"), prompting_bus.get("family_key"),
        prompting_bus.get("upstream_family"), sampling_bus.get("family_key"), sampling_bus.get("target_model"),
    )
    probe_strings = (
        model_hint, telem.get("model_name"), telem.get("checkpoint_name"), telem.get("ckpt_name"),
        telem.get("base_model"), model_bus.get("model_name"), model_bus.get("clean_name"),
        model_bus.get("checkpoint_name"), model_bus.get("ckpt_name"), model_bus.get("model_path"),
        model_bus.get("display_name"), model_bus.get("architecture"),
        ingestion_bus.get("model_name"), ingestion_bus.get("checkpoint_name"),
        prompting_bus.get("model_name"), sampling_bus.get("model_name"),
    )

    chosen_explicit = ""
    for cand in explicit_candidates:
        c = str(cand or "").strip().lower()
        if not c or c in ("auto", "none", "unknown", "unfiltered"):
            continue
        if c.startswith("illustrious") or _matches_illustrious_tokens(c):
            return c if c in ("illustrious", "illustrious_finetune", "illustrious_pie") else "illustrious"
        if not chosen_explicit or chosen_explicit == "sdxl_base":
            chosen_explicit = c

    combined_probe = " | ".join(str(p).strip() for p in probe_strings if p and str(p).strip())
    if combined_probe:
        if _matches_illustrious_tokens(combined_probe):
            return "illustrious"
        if not chosen_explicit or chosen_explicit == "sdxl_base":
            sniffed = _sniff_matrix_family(combined_probe)
            if sniffed:
                return sniffed

    if not chosen_explicit or chosen_explicit == "sdxl_base":
        dialect_candidates = (
            dialect_hint,
            telem.get("active_dialect"),
            model_bus.get("prompt_dialect"),
            prompting_bus.get("active_dialect"),
        )
        dialect_blob = " ".join(str(d or "").strip().lower() for d in dialect_candidates if d and str(d).strip())
        lora_target = str(loras_bus.get("target_model") or loras_bus.get("family_key") or loras_bus.get("target_lora_key") or "").strip().lower()
        if lora_target.startswith("illustrious") or _matches_illustrious_tokens(lora_target):
            return "illustrious"
        if any(tok in dialect_blob for tok in ("danbooru", "booru")) and "pony" not in (chosen_explicit + " " + combined_probe.lower()):
            return "illustrious"
        if any(tok in dialect_blob for tok in ("score_syntax", "pony")):
            return "pony_v6"
        for m_cand in (model_hint, model_bus.get("model_name"), model_bus.get("checkpoint_name"), telem.get("model_name")):
            if m_cand and str(m_cand).strip():
                local_fam = _resolve_model_family_from_local_metadata(str(m_cand))
                if local_fam:
                    return local_fam

    return chosen_explicit or "sdxl_base"


# ==========================================================================
# 0B. PACK 2 ARCHITECTURE CHEAT SHEET, TRIGGER DEDUPE & DYNAMIC CHIP CATALOGS
# ==========================================================================

_DECKS_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "decks"))

_LIP_CHIP_SECTIONS: Tuple[Tuple[str, str, str], ...] = (
    ("base_mediums", "base_medium", "Base Medium"),
    ("framing_ratios", "camera_framing", "Aspect Ratio"),
    ("shot_framing", "shot_framing", "Shot Framing / Crop"),
    ("vantage_composition", "camera_angle", "Camera Angle / Perspective"),
    ("lens_aperture", "lens_aperture", "Lens & Aperture"),
)

_CATFISHIN_DECK_FILES: Tuple[Tuple[str, str], ...] = (
    ("catfish_01_optics.json", "Eyes & Optics"),
    ("catfish_03_micro_exp.json", "Micro-Expressions"),
)

_CATFISHIN_PARAM_TO_SECTION: Dict[str, str] = {
    "iris_pigment": "iris_master_pigments",
    "sclera": "sclera_morphology",
    "limbal_ring": "limbal_ring_dynamics",
    "pupil": "pupil_geometry",
    "radiance": "radiance_luminous_fx",
    "eyebrow": "eyebrow_kinematics",
    "eyelid": "eyelid_state",
    "gaze": "gaze_direction",
    "mouth": "mouth_articulation",
    "tongue": "tongue_kinematics",
    "accents": "physiological_accents",
}

_CHIP_CATALOG_CACHE: Dict[str, Tuple[Tuple[Tuple[str, float], ...], Dict[str, Any]]] = {}


def _load_deck_json(filename: str) -> Dict[str, Any]:
    path = os.path.join(_DECKS_DIR, filename)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _deck_files_signature(filenames: Tuple[str, ...]) -> Tuple[Tuple[str, float], ...]:
    sig: List[Tuple[str, float]] = []
    for fn in filenames:
        p = os.path.join(_DECKS_DIR, fn)
        try:
            mt = float(os.path.getmtime(p)) if os.path.isfile(p) else -1.0
        except OSError:
            mt = -1.0
        sig.append((fn, mt))
    return tuple(sig)


def load_lip_service_chip_catalog() -> Dict[str, Any]:
    """Dynamically loads Lip Service's 4 Global Canvas chip sections from deck_global_canvas.json."""
    sig = _deck_files_signature(("deck_global_canvas.json",))
    cached = _CHIP_CATALOG_CACHE.get("lip_service")
    if cached and cached[0] == sig:
        return cached[1]
    raw = _load_deck_json("deck_global_canvas.json")
    sec_by_id = {
        str(s.get("section_id") or "").strip(): s
        for s in (raw.get("sections") or [])
        if isinstance(s, dict) and s.get("section_id")
    }
    sections_out: Dict[str, Dict[str, Any]] = {}
    all_cards: Dict[str, Dict[str, Any]] = {}
    for sec_id, param_key, fallback_label in _LIP_CHIP_SECTIONS:
        sec_obj = sec_by_id.get(sec_id) or {}
        cards_out: List[Dict[str, Any]] = []
        for card in (sec_obj.get("cards") or []):
            if not isinstance(card, dict):
                continue
            cid = str(card.get("card_id") or card.get("id") or "").strip()
            if not cid:
                continue
            entry = {"card_id": cid, "label": str(card.get("label") or cid).strip(), "section_id": sec_id, "param_key": param_key}
            if card.get("aspect_ratio"):
                entry["aspect_ratio"] = str(card["aspect_ratio"])
            cards_out.append(entry)
            all_cards[cid] = entry
        sections_out[sec_id] = {
            "section_id": sec_id, "param_key": param_key,
            "label": str(sec_obj.get("section_label") or fallback_label), "cards": cards_out,
        }
    catalog = {"source": "data/decks/deck_global_canvas.json", "sections": sections_out, "cards_by_id": all_cards}
    _CHIP_CATALOG_CACHE["lip_service"] = (sig, catalog)
    return catalog


def load_catfishin_chip_catalog() -> Dict[str, Any]:
    """Dynamically loads Catfishin' Eyes/Optics and Micro-Expression chips from actual deck JSONs."""
    fnames = tuple(fn for fn, _ in _CATFISHIN_DECK_FILES)
    sig = _deck_files_signature(fnames)
    cached = _CHIP_CATALOG_CACHE.get("catfishin")
    if cached and cached[0] == sig:
        return cached[1]
    sections_out: Dict[str, Dict[str, Any]] = {}
    all_cards: Dict[str, Dict[str, Any]] = {}
    param_by_sec = {v: k for k, v in _CATFISHIN_PARAM_TO_SECTION.items()}
    for fname, deck_group in _CATFISHIN_DECK_FILES:
        raw = _load_deck_json(fname)
        deck_id = str(raw.get("deck_id") or os.path.splitext(fname)[0]).strip()
        for sec in (raw.get("sections") or []):
            if not isinstance(sec, dict) or not str(sec.get("section_id") or "").strip():
                continue
            sec_id = str(sec.get("section_id")).strip()
            cards_out: List[Dict[str, Any]] = []
            for card in (sec.get("cards") or []):
                if not isinstance(card, dict):
                    continue
                cid = str(card.get("card_id") or card.get("id") or "").strip()
                if not cid:
                    continue
                entry = {
                    "card_id": cid, "label": str(card.get("label") or cid).strip(),
                    "section_id": sec_id, "deck_id": deck_id, "group": deck_group,
                    "param_key": param_by_sec.get(sec_id, sec_id),
                }
                cards_out.append(entry)
                all_cards[cid] = entry
            sections_out[sec_id] = {
                "section_id": sec_id, "deck_id": deck_id, "group": deck_group,
                "param_key": param_by_sec.get(sec_id, sec_id),
                "label": str(sec.get("section_label") or sec_id),
                "mutually_exclusive": bool(sec.get("mutually_exclusive", True)),
                "cards": cards_out,
            }
    catalog = {"sources": [f"data/decks/{fn}" for fn in fnames], "sections": sections_out, "cards_by_id": all_cards}
    _CHIP_CATALOG_CACHE["catfishin"] = (sig, catalog)
    return catalog


def _resolve_chip_in_section(query: str, cards: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    raw = str(query or "").strip()
    if not raw or not cards:
        return None
    low = raw.lower()
    norm = re.sub(r"[^a-z0-9]+", "", low)
    for c in cards:
        if c["card_id"].lower() == low or c["label"].lower() == low:
            return c
    for c in cards:
        if norm and norm in (re.sub(r"[^a-z0-9]+", "", c["card_id"].lower()), re.sub(r"[^a-z0-9]+", "", c["label"].lower())):
            return c
    for c in cards:
        if low in c["card_id"].lower() or low in c["label"].lower():
            return c
    return None


def collect_active_lora_triggers(
    bus_snap: Optional[Dict[str, Any]] = None,
    graph_context: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Collects all active LoRA trigger phrases across Global, Regional, Detailer stacks and canvas roster."""
    snap = bus_snap if isinstance(bus_snap, dict) else {}
    gctx = graph_context if isinstance(graph_context, dict) else {}
    entries: List[Any] = []
    for key in ("lora_stack", "regional_lora_stack", "detailer_lora_stack"):
        entries.extend(snap.get(key) or [])
    entries.extend(gctx.get("lora_roster") or [])
    triggers: List[str] = []
    seen = set()

    def _add_raw(val: Any) -> None:
        if isinstance(val, (list, tuple, set)):
            for item in val:
                _add_raw(item)
            return
        for part in str(val or "").split(","):
            clean = part.strip(" ,;")
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                triggers.append(clean)

    for item in entries:
        if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
            continue
        if item.get("selected_triggers"):
            _add_raw(item.get("selected_triggers"))
        if item.get("primary_anchor"):
            _add_raw(item.get("primary_anchor"))
        if not item.get("selected_triggers"):
            _add_raw(item.get("triggers") or item.get("author_triggers"))
    return triggers


def strip_duplicate_lora_triggers(
    prompt_text: str,
    active_triggers: Optional[List[str]] = None,
) -> Tuple[str, List[str]]:
    """Safety net: strips active LoRA trigger phrases duplicating already-loaded LoRA triggers."""
    text = str(prompt_text or "").strip()
    if not text or not active_triggers:
        return text, []
    unique_trigs, seen_low = [], set()
    for t in active_triggers:
        clean = str(t or "").strip(" ,;")
        if clean and clean.lower() not in seen_low:
            seen_low.add(clean.lower())
            unique_trigs.append(clean)
    unique_trigs.sort(key=len, reverse=True)
    cleaned, stripped = text, []
    for trig in unique_trigs:
        esc = re.escape(trig)
        pat_w = re.compile(rf"(?:^|(?<=[\s,;(]))\(\s*{esc}\s*:[0-9.]+\s*\)(?=$|[\s,;.)!?])", re.IGNORECASE)
        pat_p = re.compile(rf"(?:^|(?<=[\s,;(])){esc}(?=$|[\s,;.)!?])", re.IGNORECASE)
        new_text, n1 = pat_w.subn("", cleaned)
        new_text, n2 = pat_p.subn("", new_text)
        if (n1 + n2) > 0:
            cleaned = new_text
            stripped.append(trig)
    if stripped:
        cleaned = re.sub(r"\(\s*\)", "", cleaned)
        cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+([,.;!?])", r"\1", cleaned).strip(" ,;")
    return cleaned, stripped


def extract_model_size_tag(model_name: str = "", fallback: str = "") -> str:
    """Extracts a compact dynamic parameter-size tag like '9B', '4B', or '3.8B' from an Ollama model tag."""
    raw = str(model_name or "").strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", raw, flags=re.IGNORECASE)
    if m:
        return f"{m.group(1).upper()}B"
    return str(fallback or "").strip()


def format_active_mode_pill(mode: str, model_name: str = "") -> str:
    """Formats a compact read-only mode status pill like 'Active: Design (9B)' or 'Active: Run (4B)'."""
    is_design = str(mode or "run").strip().lower() == "design"
    size_tag = extract_model_size_tag(model_name, fallback=("VRAM" if is_design else "CPU"))
    return f"Active: {'Design' if is_design else 'Run'} ({size_tag})"


def build_pack2_architecture_cheat_sheet(include_catfishin_tool: bool = False) -> str:
    """Compat wrapper: returns compact Design Mode index or minimal guardrails (no hardcoded sampling rules)."""
    if include_catfishin_tool:
        try:
            from ..assistant_design_tools import build_design_mode_cheat_sheet
        except ImportError:
            from modules.assistant_design_tools import build_design_mode_cheat_sheet
        return build_design_mode_cheat_sheet()
    return "\n".join([
        "SSG PACK 2 GUARDRAILS:",
        "- Auto-Injected LoRA Triggers: Bus injects active triggers automatically — NEVER duplicate them in prompt text.",
        "- Chips Over Raw Tags: Use `lip_service_chips` for Base Medium, Camera Framing, Camera Angle, and Lens & Aperture.",
        "- Details On Demand: Use `lookup_node_info` and `lookup_model_matrix` for wiring, params, and sampling specs.",
    ])


def get_assistant_logs_root(create: bool = False) -> str:
    """Resolves ComfyUI/user/SSG_suite/telemetry/assistant_logs."""
    base = os.path.join(get_user_ssg_dir(), "telemetry", "assistant_logs")
    if create:
        os.makedirs(base, exist_ok=True)
    return base


def migrate_assistant_config_if_needed(suite_root: Optional[str] = None) -> bool:
    """
    One-time safe migration from user/ssg_suite/assistant_config.json to
    user/ssg_suite/telemetry/assistant_config.json.
    Never overwrites an existing target file. Returns True if migrated.
    """
    root = suite_root or get_user_ssg_dir()
    old_path = os.path.join(root, "assistant_config.json")
    new_path = os.path.join(root, "telemetry", "assistant_config.json")
    if os.path.isfile(new_path) or not os.path.isfile(old_path):
        return False
    try:
        os.makedirs(os.path.dirname(new_path), exist_ok=True)
        shutil.move(old_path, new_path)
        return True
    except OSError:
        return False


def get_assistant_config_path() -> str:
    """Resolves ComfyUI/user/ssg_suite/telemetry/assistant_config.json (survives git pull)."""
    root = get_user_ssg_dir()
    migrate_assistant_config_if_needed(suite_root=root)
    return os.path.join(root, "telemetry", "assistant_config.json")


def get_legacy_assistant_config_path() -> str:
    return os.path.join(get_user_ssg_dir(), "telemetry", "smart_assistant_config.json")


def _clamp_pin(val: float) -> float:
    return round(max(_PIN_MIN_BOUND, min(_PIN_MAX_BOUND, float(val))), 4)


def _tensor_or_np_to_rgb_np(image: Any) -> Optional[np.ndarray]:
    """Converts a ComfyUI [B,H,W,C] / [H,W,C] torch tensor or numpy array to uint8 RGB."""
    if image is None:
        return None
    arr = None
    if torch is not None and torch.is_tensor(image):
        t = image.detach()
        while t.ndim > 3:
            t = t[0]
        arr = t.float().cpu().numpy()
    elif isinstance(image, np.ndarray):
        arr = image
        while arr.ndim > 3:
            arr = arr[0]
    else:
        return None
    if arr is None or arr.ndim != 3:
        return None
    if arr.shape[-1] > 3:
        arr = arr[:, :, :3]
    elif arr.shape[-1] == 1:
        arr = np.repeat(arr, 3, axis=-1)
    if arr.dtype != np.uint8:
        max_v = float(np.max(arr)) if arr.size else 1.0
        arr = np.clip((arr * 255.0) if max_v <= 1.5 else arr, 0.0, 255.0).astype(np.uint8)
    return np.ascontiguousarray(arr)


def _encode_rgb_np_to_b64_jpeg(rgb_np: np.ndarray, max_edge: int = 512, quality: int = 82) -> str:
    pil = Image.fromarray(rgb_np, mode="RGB")
    w, h = pil.size
    longest = max(w, h)
    if longest > max_edge and max_edge > 0:
        scale = max_edge / float(longest)
        pil = pil.resize(
            (max(64, int(round(w * scale))), max(64, int(round(h * scale)))),
            Image.LANCZOS,
        )
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    if not raw_text:
        return None
    txt = str(raw_text).strip()
    txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*```$", "", txt)
    try:
        parsed = json.loads(txt)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    start, end = txt.find("{"), txt.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(txt[start:end + 1])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return None


def _resolve_box_pin_xy(box: Dict[str, Any]) -> Tuple[float, float]:
    """Reads normalized (cx, cy) chest pin from a regional box."""
    for key in ("anchor_xy", "pin_xy"):
        val = box.get(key)
        if isinstance(val, (list, tuple)) and len(val) >= 2:
            try:
                return _clamp_pin(float(val[0])), _clamp_pin(float(val[1]))
            except Exception:
                pass
    coords = box.get("coords") or box.get("coordinates")
    if isinstance(coords, (list, tuple)) and len(coords) >= 4:
        try:
            x1, y1, x2, y2 = [float(v) for v in coords[:4]]
            return _clamp_pin(0.5 * (x1 + x2)), _clamp_pin(y1 + 0.38 * max(0.05, y2 - y1))
        except Exception:
            pass
    return 0.5, 0.45


def _apply_pin_xy_to_box(box: Dict[str, Any], cx: float, cy: float) -> Dict[str, Any]:
    """Updates anchor_xy/pin_xy and smoothly shifts coords around the nudged pin."""
    clamped_x, clamped_y = _clamp_pin(cx), _clamp_pin(cy)
    old_x, old_y = _resolve_box_pin_xy(box)
    dx, dy = clamped_x - old_x, clamped_y - old_y
    box["anchor_xy"] = [clamped_x, clamped_y]
    if "pin_xy" in box:
        box["pin_xy"] = [clamped_x, clamped_y]
    coords = box.get("coords") or box.get("coordinates")
    if isinstance(coords, (list, tuple)) and len(coords) >= 4:
        try:
            x1, y1, x2, y2 = [float(v) for v in coords[:4]]
            bw, bh = max(0.08, x2 - x1), max(0.12, y2 - y1)
            nx1 = max(0.0, min(1.0 - bw, x1 + dx))
            ny1 = max(0.0, min(1.0 - bh, y1 + dy))
            new_coords = [round(nx1, 4), round(ny1, 4), round(min(1.0, nx1 + bw), 4), round(min(1.0, ny1 + bh), 4)]
            box["coords"] = new_coords
            if "coordinates" in box:
                box["coordinates"] = list(new_coords)
        except Exception:
            pass
    return box


def _depth_plane_from_rank(rank: int) -> str:
    if rank <= 0:
        return "FG"
    if rank == 1:
        return "MG"
    return "BG"


def _depth_rank_from_box(box: Dict[str, Any]) -> int:
    plane = str(box.get("depth_plane") or box.get("plane") or "").strip().upper()
    if plane == "FG":
        return 0
    if plane == "MG":
        return 1
    if plane == "BG":
        return 2
    try:
        z_idx = int(box.get("z_index", 1))
        if z_idx <= 1:
            return 0
        if z_idx == 2:
            return 1
        return 2
    except Exception:
        return 1


def _set_box_depth_rank(box: Dict[str, Any], rank: int) -> None:
    r = max(0, min(2, int(rank)))
    box["depth_plane"] = _depth_plane_from_rank(r)
    box["z_index"] = r + 1


# ==========================================================================
# 1. HIERARCHICAL DATE/HOUR MARKDOWN TELEMETRY LOGGER
# ==========================================================================


class AssistantMarkdownLogger:
    """
    Writes per-run Markdown audit logs under:
      ComfyUI/user/SSG_suite/telemetry/assistant_logs/YYYY-MM-DD/HH/<timestamp>_run.md
    Creates directories lazily only on write so idle/test runs stay clean.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._current_run_id: Optional[str] = None
        self._current_log_path: Optional[str] = None
        self._current_lines: List[str] = []
        self._last_sidecar_summary: Dict[int, List[str]] = {}

    def start_run(self, lane: int = 1, config: Optional[Dict[str, Any]] = None) -> str:
        with self._lock:
            now = datetime.now()
            date_dir = now.strftime("%Y-%m-%d")
            hour_dir = now.strftime("%H")
            stamp = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]
            root = get_assistant_logs_root(create=True)
            target_dir = os.path.join(root, date_dir, hour_dir)
            os.makedirs(target_dir, exist_ok=True)
            log_path = os.path.join(target_dir, f"{stamp}_run.md")
            self._current_run_id = stamp
            self._current_log_path = log_path
            cfg = config or {}
            header = [
                f"# SSG Smart Assistant Run Report — `{stamp}`",
                "",
                f"- **Timestamp:** {now.strftime('%Y-%m-%d %H:%M:%S')}",
                f"- **Lane:** B{int(lane)}",
                f"- **Stage Depth:** {cfg.get('stage_depth', 'Pass 0 + Detailer')}",
                f"- **Prompt Enhance:** {cfg.get('prompt_enhance', 'Audit & Fix')}",
                f"- **Strictness:** {cfg.get('strictness', 'Balanced')}",
                f"- **Compute Target:** {cfg.get('compute_target', 'CPU Only (Zero VRAM)')}",
                f"- **Ollama Model:** {cfg.get('ollama_model') or '(Auto)'}",
                "",
                "## Event Timeline",
                "",
            ]
            self._current_lines = list(header)
            self._last_sidecar_summary[int(lane)] = []
            self._flush_locked()
            return log_path

    def append_event(self, tag: str, message: str, details: Optional[str] = None, lane: int = 1) -> str:
        with self._lock:
            if not self._current_log_path:
                self.start_run(lane=lane)
            ts = datetime.now().strftime("%H:%M:%S")
            self._current_lines.append(f"- `[{ts}] [{tag}]` {message}")
            if details:
                self._current_lines.extend(["```", str(details).rstrip(), "```"])
            self._last_sidecar_summary.setdefault(int(lane), []).append(f"[{tag}] {message}")
            self._flush_locked()
            return self._current_log_path or ""

    def get_sidecar_summary(self, lane: int = 1) -> List[str]:
        with self._lock:
            return list(self._last_sidecar_summary.get(int(lane), []))

    def _flush_locked(self) -> None:
        if not self._current_log_path:
            return
        try:
            os.makedirs(os.path.dirname(self._current_log_path), exist_ok=True)
            with open(self._current_log_path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(self._current_lines) + "\n")
        except Exception as exc:
            print(f"{AW_BLUE}[SSG Smart Assistant Log Warning]{AW_RESET} Write failed: {exc}")

    @staticmethod
    def list_logs() -> Dict[str, Any]:
        root = get_assistant_logs_root(create=False)
        tree: List[Dict[str, Any]] = []
        total_files = 0
        if not os.path.isdir(root):
            return {"root": root, "dates": [], "total_files": 0}
        for date_name in sorted(os.listdir(root), reverse=True):
            if not _SAFE_DATE_RE.match(date_name):
                continue
            date_path = os.path.join(root, date_name)
            if not os.path.isdir(date_path):
                continue
            hours_list: List[Dict[str, Any]] = []
            for hour_name in sorted(os.listdir(date_path), reverse=True):
                if not _SAFE_HOUR_RE.match(hour_name):
                    continue
                hour_path = os.path.join(date_path, hour_name)
                if not os.path.isdir(hour_path):
                    continue
                files_list: List[Dict[str, Any]] = []
                for fname in sorted(os.listdir(hour_path), reverse=True):
                    if not _SAFE_MD_NAME_RE.match(fname):
                        continue
                    fpath = os.path.join(hour_path, fname)
                    if not os.path.isfile(fpath):
                        continue
                    try:
                        st = os.stat(fpath)
                        size_bytes, mtime = int(st.st_size), float(st.st_mtime)
                    except OSError:
                        size_bytes, mtime = 0, 0.0
                    files_list.append({
                        "name": fname,
                        "rel_path": f"{date_name}/{hour_name}/{fname}",
                        "size": size_bytes,
                        "mtime": mtime,
                    })
                    total_files += 1
                if files_list:
                    hours_list.append({"hour": hour_name, "files": files_list})
            if hours_list:
                tree.append({"date": date_name, "hours": hours_list})
        return {"root": root, "dates": tree, "total_files": total_files}

    @staticmethod
    def _resolve_safe_log_path(rel_path: str) -> Optional[str]:
        parts = [p for p in str(rel_path or "").replace("\\", "/").split("/") if p]
        if len(parts) != 3:
            return None
        d_part, h_part, f_part = parts
        if not (_SAFE_DATE_RE.match(d_part) and _SAFE_HOUR_RE.match(h_part) and _SAFE_MD_NAME_RE.match(f_part)):
            return None
        root = os.path.realpath(get_assistant_logs_root(create=False))
        target = os.path.realpath(os.path.join(root, d_part, h_part, f_part))
        try:
            if os.path.commonpath([root, target]) != root:
                return None
        except ValueError:
            return None
        return target

    @classmethod
    def read_log(cls, rel_path: str) -> Optional[str]:
        target = cls._resolve_safe_log_path(rel_path)
        if not target or not os.path.isfile(target):
            return None
        try:
            with open(target, "r", encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return None

    @classmethod
    def clear_logs(cls, rel_path: Optional[str] = None) -> int:
        root = get_assistant_logs_root(create=False)
        if not os.path.isdir(root):
            return 0
        removed = 0
        if rel_path:
            target = cls._resolve_safe_log_path(rel_path)
            if target and os.path.isfile(target):
                try:
                    os.remove(target)
                    removed = 1
                except OSError:
                    pass
            return removed
        for date_name in os.listdir(root):
            if not _SAFE_DATE_RE.match(date_name):
                continue
            dpath = os.path.join(root, date_name)
            if os.path.isdir(dpath):
                for _r, _dirs, files in os.walk(dpath):
                    removed += sum(1 for f in files if f.lower().endswith(".md"))
                try:
                    shutil.rmtree(dpath, ignore_errors=True)
                except OSError:
                    pass
        return removed


class CommandOverrideSnapshot:
    """
    Reusable diff-only snapshot & restore container for temporary command overrides.
    Only records keys whose current value differs from the desired target value;
    keys that already match are never snapshotted or restored.
    """

    def __init__(self, snapshot_id: str = "", intent: str = "") -> None:
        self.snapshot_id: str = snapshot_id or f"snap_{int(time.time() * 1000)}"
        self.intent: str = str(intent or "command")
        self.entries: Dict[str, Any] = {}
        self.restored: bool = False

    @staticmethod
    def compute_diff(current_map: Dict[str, Any], desired_map: Dict[str, Any], allowed_keys: Optional[Any] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Compares current values against desired target values.
        Returns (changed_prev, to_apply) containing ONLY keys that actually differ.
        """
        changed_prev: Dict[str, Any] = {}
        to_apply: Dict[str, Any] = {}
        if not isinstance(current_map, dict) or not isinstance(desired_map, dict):
            return changed_prev, to_apply
        for k, desired_val in desired_map.items():
            if allowed_keys is not None and k not in allowed_keys:
                continue
            cur_val = current_map.get(k)
            if isinstance(cur_val, bool) or isinstance(desired_val, bool):
                same = bool(cur_val) == bool(desired_val)
            else:
                same = cur_val == desired_val
            if same:
                continue
            changed_prev[k] = copy.deepcopy(cur_val)
            to_apply[k] = copy.deepcopy(desired_val)
        return changed_prev, to_apply

    def record_diff(self, current_map: Dict[str, Any], desired_map: Dict[str, Any], allowed_keys: Optional[Any] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Records only changed keys into this snapshot, preserving each key's earliest
        pre-command baseline value (and pruning keys reverted back to baseline).
        """
        changed_prev, to_apply = self.compute_diff(current_map, desired_map, allowed_keys=allowed_keys)
        for k, prev_val in changed_prev.items():
            desired_val = to_apply[k]
            if k in self.entries:
                orig_val = self.entries[k]
                if (isinstance(orig_val, bool) or isinstance(desired_val, bool)) and bool(orig_val) == bool(desired_val):
                    self.entries.pop(k, None)
                elif orig_val == desired_val:
                    self.entries.pop(k, None)
            else:
                self.entries[k] = copy.deepcopy(prev_val)
        return changed_prev, to_apply

    def pop_restore_map(self) -> Dict[str, Any]:
        """Returns snapshotted baseline values and clears immediately so nothing leaks."""
        if self.restored:
            return {}
        self.restored = True
        out = copy.deepcopy(self.entries)
        self.entries.clear()
        return out


def sanitize_spoken_reply(text: str, max_chars: int = 240) -> str:
    """Normalizes assistant text into clean, short, TTS-friendly speech."""
    raw = str(text or "").strip()
    if not raw:
        return ""
    clean = re.sub(r"```[\s\S]*?```", " ", raw)
    clean = clean.replace("`", "")
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    clean = re.sub(r"(?:\*\*|__|~~|\*)", "", clean)
    clean = re.sub(r"(?m)^\s*#{1,6}\s*", "", clean)
    clean = re.sub(r"(?m)^\s*[-*•·]\s*", "", clean)
    clean = re.sub(r"\[[A-Z0-9_ :/+.-]{2,32}\]", " ", clean)
    clean = re.sub(r"\([^)]*(?:num_gpu|num_thread|keep_alive|elapsed|ms\b|seed\s*=|\+\d+\s+added)[^)]*\)", " ", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\b\d+(?:\.\d+)?\s*ms\b", " ", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\.(?:safetensors|ckpt|pt|pth|bin|gguf|png|jpg|jpeg|webp|json)\b", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\boutput[/\\]ref_sheets[/\\]", "folder ", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\bref_sheets[/\\]", "folder ", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\s*(?:->|=>|→)\s*", ", ", clean)
    clean = re.sub(r"\bA\s*/\s*B\b", "A B", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\bYes\s*/\s*No\b", "yes or no", clean, flags=re.IGNORECASE)
    clean = re.sub(r"[/\\]+", " ", clean)
    clean = clean.replace("_", " ").replace("·", ", ").replace("•", ", ")
    clean = re.sub(r"\b\d{6,}\b", "", clean)
    clean = re.sub(r"\s*[\r\n]+\s*", ". ", clean)
    clean = re.sub(r"\s{2,}", " ", clean)
    clean = re.sub(r"\s+([,.;!?])", r"\1", clean)
    clean = re.sub(r"([,.;!?])\s*[,;]+", r"\1", clean)
    clean = re.sub(r"\.{2,}", ".", clean).strip(" ,;-")
    if len(clean) > max_chars:
        cut = clean[:max_chars]
        last_end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        if last_end >= max_chars // 2:
            clean = cut[:last_end + 1].strip()
        else:
            clean = cut.rsplit(" ", 1)[0].rstrip(" ,;:") + "."
    return clean


def collect_expected_lora_triggers(bus_snap: Dict[str, Any]) -> Tuple[List[str], Dict[int, List[str]]]:
    """Collects expected global and regional LoRA trigger tokens from a bus snapshot."""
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
