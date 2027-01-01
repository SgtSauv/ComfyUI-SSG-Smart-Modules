# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lora_audition.py
# Status: Companion Duplicate-Character LoRA Sniffer, Single Reference
#         Checkpoint Bake Engine (Slim 5-Module Pipeline on Lane 97),
#         VRAM/RAM Purge & LoRA+Sidecar Quarantine
# ==========================================================================

from __future__ import annotations

import asyncio
import json
import os
import random
import re
import threading
import traceback
import urllib.parse
from datetime import datetime
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    import server
except ImportError:
    server = None

try:
    from aiohttp import web
except ImportError:
    web = None

try:
    from ssg_prompt_core import get_user_ssg_dir
except ImportError:
    try:
        from data.core.ssg_prompt_core import get_user_ssg_dir
    except ImportError:
        def get_user_ssg_dir() -> str:
            try:
                import folder_paths as _fp
                get_user_fn = getattr(_fp, "get_user_directory", None)
                if callable(get_user_fn):
                    cand = get_user_fn()
                    if cand and str(cand).strip():
                        return os.path.join(os.path.abspath(str(cand).strip()), "ssg_suite")
                attr_user = getattr(_fp, "user_directory", None)
                if attr_user and str(attr_user).strip():
                    return os.path.join(os.path.abspath(str(attr_user).strip()), "ssg_suite")
                base_path = getattr(_fp, "base_path", None)
                if base_path and str(base_path).strip() and os.path.isdir(str(base_path).strip()):
                    return os.path.join(os.path.abspath(str(base_path).strip()), "user", "ssg_suite")
            except Exception:
                pass
            import tempfile
            return os.path.join(tempfile.gettempdir(), "ssg_suite_standalone")

try:
    from ssg_model_matrix import (
        SSG_MODEL_MATRIX,
        get_model_family_spec,
        get_target_lora_family,
    )
except ImportError:
    from data.core.ssg_model_matrix import (
        SSG_MODEL_MATRIX,
        get_model_family_spec,
        get_target_lora_family,
    )

from .model_audition import (
    AUDITION_MEDIA,
    AW_BLUE,
    AW_RESET,
    CURATED_SEED_BANK,
    DEFAULT_MEDIA_KEYS,
    DEFAULT_NSFW_PRESET_ID,
    DEFAULT_SFW_PRESET_ID,
    _SAFE_IMAGE_NAME_RE,
    _SAFE_SESSION_RE,
    _find_local_preview_path,
    _get_folder_roots,
    _is_quarantined_rel_path,
    _load_sidecar_dict_for_asset,
    _normalize_rel_path,
    _read_safetensors_header_safe,
    _resolve_lora_root_and_path,
    _sanitize_model_slug,
    discover_checkpoints,
    execute_five_module_audition_render,
    get_presets_for_mode,
    parse_lora_audition_profile,
    purge_vram_and_ram,
    quarantine_asset_files,
    resolve_preset_id,
    resolve_selected_media,
)

LORA_AUDITION_LANE = 97
LORA_AUDITION_OUTPUT_SUBFOLDER = "LoRA_Audition"
LORA_AUDITION_CONFIG_SUBFOLDER = "lora_audition"
LORA_AUDITION_IGNORE_WORDS_FILE = "ignore_words.json"

_IGNORE_WORDS_LOCK = threading.RLock()

_CHAR_NOISE_WORDS = frozenset({
    "il", "ilxl", "illu", "illus", "illuxl", "illustrious", "xl", "sdxl", "sd15", "sd1",
    "sd2", "sd21", "sd3", "sd35", "pony", "pdxl", "flux", "flux1", "flux2", "flux3",
    "klein", "noob", "noobai", "nai", "chroma", "qwen", "zimage", "krea", "krea2",
    "lumina", "lumina2", "anima", "ernie", "moss", "lora", "locon", "lycoris", "dora",
    "char", "character", "style", "concept", "outfit", "outfits", "costume", "costumes",
    "ver", "version", "final", "fixed", "fix", "upd", "update", "remake", "rework", "rev",
    "alpha", "beta", "rc", "test", "fp16", "bf16", "fp8", "int8", "gguf", "safetensors",
    "epoch", "step", "steps", "anime", "game", "manga", "cosplay", "nsfw", "sfw", "model",
    "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "by", "pack", "set",
    "full", "real", "realistic", "3d", "2d", "hd", "hq", "pro", "plus", "alt", "new", "old",
    "ff7", "ffvii", "ff7r", "ff8", "ff10", "ffx", "ff14", "ffxiv", "genshin", "hsr", "zzz",
    "fgo", "ba", "nikke", "azur", "lane", "hololive", "vtuber", "naruto", "bleach", "onepiece",
})

_CHAR_VERSION_RE = re.compile(
    r"^(?:v\d+(?:[._-]\d+)*|ver\d+(?:[._-]\d+)*|ep\d+|epoch\d+|step\d+|r\d+|k\d+|\d+outfits?|\d+costumes?|\d+(?:[._-]\d+)*)$",
    re.IGNORECASE,
)
_BY_AUTHOR_SUFFIX_RE = re.compile(r"(?:[\s_\-]+by[\s_\-]+[a-z0-9_.\-]+)$", re.IGNORECASE)
_PAREN_QUALIFIER_RE = re.compile(r"\s*\([^)]*\)")
_BRACKET_QUALIFIER_RE = re.compile(r"\s*\[[^\]]*\]")



# ==========================================================================
# 0. PERSISTENT DUPLICATE-CLUSTER IGNORE WORDS (STOPWORDS)
# ==========================================================================


def get_lora_audition_config_dir(create: bool = False) -> str:
    root = os.path.join(get_user_ssg_dir(), LORA_AUDITION_CONFIG_SUBFOLDER)
    if create:
        os.makedirs(root, exist_ok=True)
    return root


def get_lora_audition_ignore_words_path(create_dir: bool = False) -> str:
    return os.path.join(get_lora_audition_config_dir(create=create_dir), LORA_AUDITION_IGNORE_WORDS_FILE)


def normalize_ignore_word(raw: Any) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    s = re.sub(r"[^A-Za-z0-9]+", " ", s).strip().lower()
    return " ".join(s.split())


def _extract_ignore_word_candidates(raw_input: Any) -> List[str]:
    items: List[str] = []
    if isinstance(raw_input, str):
        parts = re.split(r"[,;\r\n]+", raw_input)
        for p in parts:
            norm = normalize_ignore_word(p)
            if norm:
                items.append(norm)
    elif isinstance(raw_input, (list, tuple, set)):
        for entry in raw_input:
            if isinstance(entry, str):
                for p in re.split(r"[,;\r\n]+", entry):
                    norm = normalize_ignore_word(p)
                    if norm:
                        items.append(norm)
            else:
                norm = normalize_ignore_word(entry)
                if norm:
                    items.append(norm)
    return items


def _prepare_ignore_matchers(
    ignore_words: Optional[Iterable[str]],
) -> Tuple[frozenset, Tuple[Tuple[str, ...], ...]]:
    if not ignore_words:
        return (frozenset(), ())
    singles = set()
    phrases = set()
    for raw in ignore_words:
        norm = normalize_ignore_word(raw)
        if not norm:
            continue
        parts = tuple(norm.split())
        if len(parts) == 1:
            singles.add(parts[0])
        elif len(parts) > 1:
            phrases.add(parts)
    sorted_phrases = tuple(sorted(phrases, key=lambda p: (-len(p), p)))
    return (frozenset(singles), sorted_phrases)


def load_ignore_words(path_override: Optional[str] = None) -> List[str]:
    target = path_override or get_lora_audition_ignore_words_path(create_dir=False)
    with _IGNORE_WORDS_LOCK:
        if not target or not os.path.isfile(target):
            return []
        try:
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                raw = json.load(f)
        except Exception:
            return []
    entries: Any = []
    if isinstance(raw, list):
        entries = raw
    elif isinstance(raw, dict):
        if isinstance(raw.get("ignore_words"), list):
            entries = raw.get("ignore_words")
        elif isinstance(raw.get("words"), list):
            entries = raw.get("words")
    cleaned = sorted({w for w in _extract_ignore_word_candidates(entries) if w})
    return cleaned


def save_ignore_words(words: Iterable[str], path_override: Optional[str] = None) -> List[str]:
    cleaned = sorted({w for w in _extract_ignore_word_candidates(list(words or [])) if w})
    target = path_override or get_lora_audition_ignore_words_path(create_dir=True)
    parent = os.path.dirname(target)
    with _IGNORE_WORDS_LOCK:
        if parent:
            os.makedirs(parent, exist_ok=True)
        tmp = f"{target}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"ignore_words": cleaned}, f, indent=2, ensure_ascii=False)
        os.replace(tmp, target)
    return cleaned


def add_ignore_words(words: Any, path_override: Optional[str] = None) -> Dict[str, Any]:
    candidates = _extract_ignore_word_candidates(words)
    target = path_override or get_lora_audition_ignore_words_path(create_dir=False)
    with _IGNORE_WORDS_LOCK:
        current = load_ignore_words(path_override=target)
        cur_set = set(current)
        added = [w for w in dict.fromkeys(candidates) if w not in cur_set]
        if added:
            updated = save_ignore_words(current + added, path_override=target)
        else:
            updated = current
    return {"ok": True, "ignore_words": updated, "added": added, "removed": [], "path": target}


def remove_ignore_words(words: Any, path_override: Optional[str] = None) -> Dict[str, Any]:
    candidates = set(_extract_ignore_word_candidates(words))
    target = path_override or get_lora_audition_ignore_words_path(create_dir=False)
    with _IGNORE_WORDS_LOCK:
        current = load_ignore_words(path_override=target)
        removed = [w for w in current if w in candidates]
        if removed:
            remaining = [w for w in current if w not in candidates]
            updated = save_ignore_words(remaining, path_override=target)
        else:
            updated = current
    return {"ok": True, "ignore_words": updated, "added": [], "removed": removed, "path": target}


# ==========================================================================
# 1. LORA FAMILY DETECTION, CHARACTER NORMALIZATION & DUPLICATE CLUSTERING
# ==========================================================================


def _normalize_lora_family_label(raw_label: str) -> str:
    low = str(raw_label or "").strip().lower().replace("-", "_").replace(" ", "_")
    if not low or low in ("unknown", "none", "other"):
        return "unknown"
    if any(k in low for k in ("illustrious", "noobai", "noob", "ilxl", "illuxl")):
        return "illustrious"
    if "pony" in low or "pdxl" in low or "autism" in low:
        return "pony"
    if "flux3" in low or "flux.3" in low or "flux_3" in low:
        return "flux3_klein"
    if "flux2" in low or "flux.2" in low or "flux_2" in low:
        return "flux2_klein" if "klein" in low else "flux2"
    if "klein" in low:
        return "flux2_klein"
    if "chroma" in low:
        return "chroma"
    if "flux" in low:
        return "flux"
    if "krea" in low:
        return "krea2"
    if "z_image" in low or "zimage" in low:
        return "z_image"
    if "qwen" in low:
        return "qwen_image"
    if "lumina" in low:
        return "lumina2"
    if "sd3" in low or "sd_3" in low:
        return "sd3"
    if "sdxl" in low or low == "xl":
        return "sdxl"
    if "sd15" in low or "sd_1.5" in low or "sd1.5" in low or "v1_5" in low or "1.5" in low:
        return "sd15"
    if "sd2" in low or "sd_2" in low:
        return "sd2"
    if "anima" in low and not any(x in low for x in ("animagine", "animatediff", "animal")):
        return "anima"
    if "moss" in low:
        return "moss_image"
    if "ernie" in low:
        return "ernie_image"
    if "hunyuan_dit" in low or "hunyuandit" in low:
        return "hunyuan_dit"
    if "sana" in low:
        return "sana"
    if "kolors" in low:
        return "kolors"
    if "auraflow" in low:
        return "auraflow"
    if "pixart" in low:
        return "pixart"
    return "unknown"


def detect_lora_family(
    rel_path: str,
    abs_path: str = "",
    sidecar_data: Optional[Dict[str, Any]] = None,
    header_data: Optional[Dict[str, Any]] = None,
) -> str:
    """Detects canonical target_lora_key for a LoRA from path hierarchy, sidecar, or header."""
    try:
        from . import lora_toolbox as _lt
        inferred = _lt.infer_family_from_path_hierarchy(abs_path or rel_path)
        if inferred:
            norm = _normalize_lora_family_label(inferred)
            if norm != "unknown":
                return norm
    except Exception:
        pass

    norm_rel = _normalize_rel_path(rel_path)
    dir_part = os.path.dirname(norm_rel)
    if dir_part:
        for seg in reversed([s for s in dir_part.split("/") if s]):
            cand = _normalize_lora_family_label(seg)
            if cand != "unknown":
                return cand

    sc = sidecar_data if isinstance(sidecar_data, dict) else (_load_sidecar_dict_for_asset(abs_path)[0] if abs_path else {})
    if sc:
        civ = sc.get("civitai") if isinstance(sc.get("civitai"), dict) else {}
        model_blk = sc.get("model") if isinstance(sc.get("model"), dict) else (
            civ.get("model") if isinstance(civ.get("model"), dict) else {}
        )
        for val in (
            sc.get("base_model"), sc.get("baseModel"), sc.get("sd_version"),
            civ.get("baseModel"), civ.get("base_model"), model_blk.get("baseModel"),
        ):
            if val:
                cand = _normalize_lora_family_label(str(val))
                if cand != "unknown":
                    return cand

    hdr = header_data if isinstance(header_data, dict) else (_read_safetensors_header_safe(abs_path) if abs_path else {})
    if hdr:
        for k in ("ss_base_model_version", "modelspec.architecture", "ss_sd_model_name"):
            val = hdr.get(k)
            if val:
                cand = _normalize_lora_family_label(str(val))
                if cand != "unknown":
                    return cand

    stem = os.path.splitext(os.path.basename(norm_rel))[0]
    for tok in re.split(r"[\s_\-.]+", stem):
        cand = _normalize_lora_family_label(tok)
        if cand != "unknown":
            return cand
    return "unknown"


def is_lora_compatible_with_family(lora_family: str, requested_family: str, include_unknown: bool = True) -> bool:
    req = str(requested_family or "").strip().lower()
    if not req or req == "all":
        return True
    target_key = get_target_lora_family(req) if req in SSG_MODEL_MATRIX else _normalize_lora_family_label(req)
    if not target_key or target_key == "unknown":
        return True
    lf = _normalize_lora_family_label(lora_family)
    if lf == "unknown":
        return bool(include_unknown)
    if lf == target_key:
        return True
    if {lf, target_key} == {"chroma", "flux"}:
        return True
    return False


def normalize_character_identity(
    primary_trigger: str = "",
    filename_stem: str = "",
    sidecar_title: str = "",
    ignore_words: Optional[Iterable[str]] = None,
) -> Tuple[str, str]:
    """
    Normalizes a character identity from primary_trigger, sidecar title, and filename
    stem into a canonical (character_key, character_display) pair so duplicate LoRAs
    for the same character cluster reliably even across naming conventions.
    Strips user-configured ignored tokens before computing identity tokens.
    """
    eff_ignore = load_ignore_words() if ignore_words is None else ignore_words
    ignore_singles, ignore_phrases = _prepare_ignore_matchers(eff_ignore)

    def _clean_tokens(raw_text: str) -> List[str]:
        s = str(raw_text or "").strip()
        if not s:
            return []
        s = _PAREN_QUALIFIER_RE.sub(" ", s)
        s = _BRACKET_QUALIFIER_RE.sub(" ", s)
        s = _BY_AUTHOR_SUFFIX_RE.sub("", s)
        s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
        s = re.sub(r"[^A-Za-z0-9]+", " ", s)
        raw_toks = [tok.lower().strip() for tok in s.split() if tok.strip()]
        if ignore_phrases and raw_toks:
            filtered_toks: List[str] = []
            idx = 0
            total = len(raw_toks)
            while idx < total:
                matched_len = 0
                for phrase in ignore_phrases:
                    plen = len(phrase)
                    if idx + plen <= total and tuple(raw_toks[idx:idx + plen]) == phrase:
                        matched_len = plen
                        break
                if matched_len:
                    idx += matched_len
                else:
                    filtered_toks.append(raw_toks[idx])
                    idx += 1
            raw_toks = filtered_toks
        out: List[str] = []
        for low in raw_toks:
            if not low or len(low) < 2:
                continue
            if low in ignore_singles:
                continue
            if low in _CHAR_NOISE_WORDS or _CHAR_VERSION_RE.match(low):
                continue
            if len(low) >= 8 and re.fullmatch(r"[0-9a-f]+", low) and any(c.isdigit() for c in low):
                continue
            if low not in out:
                out.append(low)
        return out

    for source in (primary_trigger, sidecar_title, filename_stem):
        toks = _clean_tokens(source)
        if toks:
            core = toks[:3]
            key = " ".join(core)
            display = " ".join(t.title() for t in core)
            return (key, display)

    fallback = re.sub(r"[^a-z0-9]+", " ", str(filename_stem or "unknown").lower()).strip() or "unknown"
    return (fallback, fallback.title())


def _merge_overlapping_character_keys(items: List[Dict[str, Any]]) -> None:
    """
    Merges near-overlapping character keys (e.g. 'tifa lockhart' and 'tifa lockhart remake',
    or reversed 'lockhart tifa' vs 'tifa lockhart') into the shortest canonical cluster key.
    """
    sorted_keys = sorted(
        {it["character_key"] for it in items if it.get("character_key")},
        key=lambda k: (len(k.split()), len(k), k),
    )
    canonical_map: Dict[str, str] = {}
    token_sets: List[Tuple[str, frozenset]] = []

    for key in sorted_keys:
        toks = frozenset(key.split())
        matched_canon = None
        for canon_key, canon_toks in token_sets:
            if toks == canon_toks:
                matched_canon = canon_key
                break
            if len(canon_toks) >= 2 and canon_toks.issubset(toks):
                matched_canon = canon_key
                break
        if matched_canon:
            canonical_map[key] = matched_canon
        else:
            canonical_map[key] = key
            token_sets.append((key, toks))

    for it in items:
        old_k = it.get("character_key", "")
        if old_k in canonical_map:
            new_k = canonical_map[old_k]
            it["character_key"] = new_k
            it["character_display"] = " ".join(t.title() for t in new_k.split())


def quarantine_loras(loras: List[str]) -> Dict[str, Any]:
    """Moves checked LoRA files + all companion sidecars/previews into <loras_root>/_Quarantine/<subfolder>/."""
    return quarantine_asset_files(
        rel_paths=loras,
        resolve_fn=_resolve_lora_root_and_path,
        item_label="LoRA",
        result_key="quarantined_loras",
    )


def get_lora_audition_output_root(create: bool = False) -> str:
    out_dir = None
    if folder_paths is not None and hasattr(folder_paths, "get_output_directory"):
        try:
            out_dir = folder_paths.get_output_directory()
        except Exception:
            out_dir = None
    if not out_dir:
        out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
    root = os.path.join(out_dir, LORA_AUDITION_OUTPUT_SUBFOLDER)
    if create:
        os.makedirs(root, exist_ok=True)
    return root


def _build_lora_scan_entry(
    rel_path: str,
    nsfw_enabled: bool,
    req_family: str,
    include_unknown: bool,
    family_counts: Dict[str, int],
    ignore_words: Optional[Iterable[str]] = None,
) -> Optional[Dict[str, Any]]:
    _root, abs_path = _resolve_lora_root_and_path(rel_path)
    size_bytes = 0
    if abs_path and os.path.isfile(abs_path):
        try:
            size_bytes = int(os.path.getsize(abs_path))
        except OSError:
            size_bytes = 0

    sidecar_data, _ = _load_sidecar_dict_for_asset(abs_path or "")
    header_data = _read_safetensors_header_safe(abs_path or "")
    lora_fam = detect_lora_family(rel_path, abs_path or "", sidecar_data, header_data)
    family_counts[lora_fam] = family_counts.get(lora_fam, 0) + 1

    if not is_lora_compatible_with_family(lora_fam, req_family, include_unknown=include_unknown):
        return None

    profile = parse_lora_audition_profile(rel_path, nsfw_enabled=bool(nsfw_enabled), abs_path_override=abs_path)
    stem = os.path.splitext(os.path.basename(rel_path))[0]
    civ = sidecar_data.get("civitai") if isinstance(sidecar_data.get("civitai"), dict) else {}
    model_blk = sidecar_data.get("model") if isinstance(sidecar_data.get("model"), dict) else (
        civ.get("model") if isinstance(civ.get("model"), dict) else {}
    )
    sidecar_title = str(sidecar_data.get("model_name") or model_blk.get("name") or sidecar_data.get("name") or "").strip()
    char_key, char_display = normalize_character_identity(
        primary_trigger=profile.get("primary_trigger", ""),
        filename_stem=stem,
        sidecar_title=sidecar_title,
        ignore_words=ignore_words,
    )
    prev_abs = _find_local_preview_path(abs_path or "")
    return {
        "rel_path": rel_path,
        "filename": os.path.basename(rel_path),
        "folder": os.path.dirname(rel_path) or "(Root)",
        "clean_name": stem,
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / float(1024 ** 2), 1),
        "lora_family": lora_fam,
        "character_key": char_key,
        "character_display": char_display,
        "recommended_strength": float(profile.get("recommended_strength", 1.0)),
        "strength_source": str(profile.get("strength_source", "default")),
        "primary_trigger": str(profile.get("primary_trigger", "")),
        "triggers": list(profile.get("triggers") or []),
        "sfw_triggers": list(profile.get("sfw_triggers") or []),
        "nsfw_triggers": list(profile.get("nsfw_triggers") or []),
        "outfit_triggers": list(profile.get("outfit_triggers") or []),
        "preview_url": f"/ssg/lora_audition/preview?path={urllib.parse.quote(prev_abs)}" if prev_abs else None,
    }


def scan_lora_duplicates(
    family_key: str = "ALL",
    nsfw_enabled: bool = False,
    include_unknown: bool = True,
    ignore_words: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """Scans loras/ (excluding _Quarantine), filters by family, and clusters duplicate character LoRAs."""
    raw_loras: List[str] = []
    if folder_paths is not None:
        try:
            raw_loras = list(folder_paths.get_filename_list("loras") or [])
        except Exception:
            raw_loras = []

    req_family = str(family_key or "ALL").strip()
    active_ignore_words = (
        load_ignore_words()
        if ignore_words is None
        else sorted({w for w in _extract_ignore_word_candidates(list(ignore_words)) if w})
    )
    scanned_items: List[Dict[str, Any]] = []
    family_counts: Dict[str, int] = {}

    for raw_item in sorted(raw_loras, key=lambda x: str(x).lower()):
        rel_path = _normalize_rel_path(raw_item)
        if not rel_path or rel_path == "None" or _is_quarantined_rel_path(rel_path):
            continue
        entry = _build_lora_scan_entry(
            rel_path,
            bool(nsfw_enabled),
            req_family,
            include_unknown,
            family_counts,
            ignore_words=active_ignore_words,
        )
        if entry is not None:
            scanned_items.append(entry)

    _merge_overlapping_character_keys(scanned_items)

    cluster_map: Dict[str, List[Dict[str, Any]]] = {}
    for item in scanned_items:
        cluster_map.setdefault(item["character_key"], []).append(item)

    clusters: List[Dict[str, Any]] = []
    for ck, members in cluster_map.items():
        members_sorted = sorted(members, key=lambda x: (-x["size_bytes"], x["rel_path"].lower()))
        total_bytes = sum(int(m.get("size_bytes", 0)) for m in members_sorted)
        cid = _sanitize_model_slug(ck, max_len=48) or "char"
        display = members_sorted[0]["character_display"]
        matched_tokens = [tok for tok in str(ck or "").split() if tok]
        primary_match_token = matched_tokens[0] if matched_tokens else ""
        match_reason = ", ".join(matched_tokens)
        for m in members_sorted:
            m["cluster_id"] = cid
        clusters.append({
            "cluster_id": cid, "character_key": ck, "character_display": display,
            "matched_tokens": matched_tokens,
            "primary_match_token": primary_match_token,
            "match_reason": match_reason,
            "count": len(members_sorted), "is_duplicate": len(members_sorted) >= 2,
            "total_bytes": total_bytes, "total_mb": round(total_bytes / float(1024 ** 2), 1),
            "loras": members_sorted,
        })

    clusters.sort(key=lambda c: (not c["is_duplicate"], -c["count"], c["character_display"].lower()))
    duplicate_clusters = [c for c in clusters if c["is_duplicate"]]
    single_loras = [c["loras"][0] for c in clusters if not c["is_duplicate"]]

    ckpt_catalog = discover_checkpoints()
    all_ckpts = list(ckpt_catalog.get("models") or [])
    if req_family and req_family.lower() != "all":
        tkey = get_target_lora_family(req_family) if req_family in SSG_MODEL_MATRIX else _normalize_lora_family_label(req_family)
        ref_checkpoints = [
            m for m in all_ckpts
            if m.get("family_key") == req_family or get_target_lora_family(m.get("family_key", "")) == tkey
        ]
    else:
        ref_checkpoints = all_ckpts

    return {
        "ok": True, "family": req_family or "ALL", "nsfw_enabled": bool(nsfw_enabled),
        "total_loras": len(scanned_items),
        "duplicate_cluster_count": len(duplicate_clusters),
        "duplicate_lora_count": sum(c["count"] for c in duplicate_clusters),
        "ignore_words": active_ignore_words,
        "clusters": clusters, "duplicate_clusters": duplicate_clusters, "single_loras": single_loras,
        "checkpoints": ref_checkpoints,
        "all_checkpoint_families": ckpt_catalog.get("families", []),
        "matrix_families": ckpt_catalog.get("matrix_families", []),
        "lora_family_counts": family_counts,
        "defaults": {
            "media": list(AUDITION_MEDIA), "default_media": list(DEFAULT_MEDIA_KEYS),
            "curated_seeds": list(CURATED_SEED_BANK),
            "presets": {"sfw": get_presets_for_mode(False), "nsfw": get_presets_for_mode(True)},
            "default_sfw_preset": DEFAULT_SFW_PRESET_ID, "default_nsfw_preset": DEFAULT_NSFW_PRESET_ID,
        },
    }



# ==========================================================================
# 2. LORA AUDITION BATCH RUNNER (SINGLE REF CHECKPOINT + VRAM/RAM PURGE)
# ==========================================================================


class LoraAuditionBatchManager:
    """
    Executes candidate character LoRAs against a single reference checkpoint and
    selected Base Mediums using the slim 5-module pipeline on LORA_AUDITION_LANE = 97,
    with explicit VRAM/RAM purge after the run.
    """

    def __init__(
        self,
        render_fn: Optional[Callable[..., Dict[str, Any]]] = None,
        purge_fn: Optional[Callable[[], Dict[str, bool]]] = None,
    ):
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._render_fn = render_fn or execute_five_module_audition_render
        self._purge_fn = purge_fn or purge_vram_and_ram
        self._state: Dict[str, Any] = {
            "running": False, "stopping": False, "status": "idle",
            "session_id": "", "session_dir": "", "family": "ALL",
            "completed": 0, "total": 0,
            "current_checkpoint": "", "current_medium": "", "current_medium_label": "", "current_lora": "",
            "seed": CURATED_SEED_BANK[0], "seed_locked": True,
            "nsfw_enabled": False, "preset_id": DEFAULT_SFW_PRESET_ID,
            "media": list(DEFAULT_MEDIA_KEYS),
            "checkpoints": [], "loras": [], "results": [], "errors": [],
            "started_at": None, "finished_at": None,
        }

    def _broadcast_progress(self, event_type: str = "progress", extra: Optional[Dict[str, Any]] = None) -> None:
        if server is None or getattr(server, "PromptServer", None) is None:
            return
        inst = getattr(server.PromptServer, "instance", None)
        if inst is None or not hasattr(inst, "send_sync"):
            return
        payload = self.get_status(include_sessions=False)
        payload["event"] = event_type
        if isinstance(extra, dict):
            payload.update(extra)
        try:
            inst.send_sync("ssg_lora_audition_progress", payload)
        except Exception:
            pass

    def _persist_session_manifest(self) -> None:
        with self._lock:
            session_dir = str(self._state.get("session_dir") or "")
            if not session_dir:
                return
            manifest = {
                "session_id": self._state.get("session_id"), "status": self._state.get("status"),
                "family": self._state.get("family"), "seed": self._state.get("seed"),
                "seed_locked": bool(self._state.get("seed_locked", True)),
                "nsfw_enabled": bool(self._state.get("nsfw_enabled", False)),
                "preset_id": self._state.get("preset_id", DEFAULT_SFW_PRESET_ID),
                "media": list(self._state.get("media") or DEFAULT_MEDIA_KEYS),
                "checkpoints": list(self._state.get("checkpoints") or []),
                "loras": list(self._state.get("loras") or []),
                "completed": int(self._state.get("completed", 0)),
                "total": int(self._state.get("total", 0)),
                "results": list(self._state.get("results") or []),
                "errors": list(self._state.get("errors") or []),
                "started_at": self._state.get("started_at"), "finished_at": self._state.get("finished_at"),
            }
        try:
            os.makedirs(session_dir, exist_ok=True)
            mpath = os.path.join(session_dir, "session_manifest.json")
            tmp = f"{mpath}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2, ensure_ascii=False)
            os.replace(tmp, mpath)
        except Exception as exc:
            print(f"{AW_BLUE}[SSG LoRA Audition]{AW_RESET} Could not save session manifest: {exc}")

    def list_sessions(self) -> List[Dict[str, Any]]:
        root = get_lora_audition_output_root(create=False)
        if not os.path.isdir(root):
            return []
        sessions: List[Dict[str, Any]] = []
        for entry in sorted(os.listdir(root), reverse=True):
            s_dir = os.path.join(root, entry)
            if not os.path.isdir(s_dir) or not _SAFE_SESSION_RE.match(entry):
                continue
            m_path = os.path.join(s_dir, "session_manifest.json")
            if os.path.isfile(m_path):
                try:
                    with open(m_path, "r", encoding="utf-8", errors="ignore") as f:
                        mdata = json.load(f)
                    if isinstance(mdata, dict):
                        sessions.append({
                            "session_id": entry, "status": mdata.get("status", "completed"),
                            "family": mdata.get("family", "ALL"), "seed": mdata.get("seed", 0),
                            "checkpoint_count": len(mdata.get("checkpoints") or []),
                            "lora_count": len(mdata.get("loras") or []),
                            "result_count": len(mdata.get("results") or []),
                            "started_at": mdata.get("started_at"),
                        })
                except Exception:
                    pass
        return sessions[:30]

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        clean_sid = str(session_id or "").strip()
        if not clean_sid or not _SAFE_SESSION_RE.match(clean_sid):
            return None
        m_path = os.path.join(get_lora_audition_output_root(create=False), clean_sid, "session_manifest.json")
        if not os.path.isfile(m_path):
            return None
        try:
            with open(m_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def get_status(self, include_sessions: bool = True) -> Dict[str, Any]:
        with self._lock:
            snap = dict(self._state)
            snap["checkpoints"] = list(self._state.get("checkpoints") or [])
            snap["loras"] = list(self._state.get("loras") or [])
            snap["results"] = list(self._state.get("results") or [])
            snap["errors"] = list(self._state.get("errors") or [])
        if include_sessions:
            snap["sessions"] = self.list_sessions()
        return snap

    def mark_quarantined(self, rel_paths: List[str]) -> None:
        qset = {_normalize_rel_path(p).lower() for p in (rel_paths or []) if p}
        if not qset:
            return
        with self._lock:
            self._state["results"] = [
                r for r in (self._state.get("results") or [])
                if _normalize_rel_path(r.get("lora_rel", "")).lower() not in qset
            ]
            self._state["loras"] = [
                l for l in (self._state.get("loras") or [])
                if _normalize_rel_path(l).lower() not in qset
            ]
        self._persist_session_manifest()
        self._broadcast_progress("quarantined", {"quarantined_loras": list(rel_paths)})

    def stop_run(self) -> Dict[str, Any]:
        with self._lock:
            if not self._state.get("running"):
                return {"ok": True, "status": "idle", "message": "No LoRA audition batch currently running."}
            self._stop_event.set()
            self._state["stopping"] = True
            self._state["status"] = "stopping"
        self._broadcast_progress("stopping")
        return {"ok": True, "status": "stopping"}

    def start_run(
        self,
        checkpoints: Optional[Any] = None,
        loras: Optional[List[str]] = None,
        family: str = "ALL",
        media: Optional[List[str]] = None,
        nsfw_enabled: bool = False,
        preset_id: Optional[str] = None,
        seed: Optional[int] = None,
        seed_locked: bool = True,
        lora_strength_overrides: Optional[Dict[str, float]] = None,
        positive_prompt: str = "",
        negative_prompt: str = "",
        blocking: bool = False,
        checkpoint: Optional[str] = None,
    ) -> Dict[str, Any]:
        raw_ckpts: List[Any] = []
        if checkpoint is not None:
            raw_ckpts.append(checkpoint)
        if isinstance(checkpoints, str):
            raw_ckpts.append(checkpoints)
        elif isinstance(checkpoints, (list, tuple)):
            raw_ckpts.extend(checkpoints)

        selected_ckpt = ""
        for c in raw_ckpts:
            rel = _normalize_rel_path(c)
            if rel and rel != "None" and not _is_quarantined_rel_path(rel):
                selected_ckpt = rel
                break

        if not selected_ckpt:
            return {"ok": False, "error": "Select a reference checkpoint first."}
        clean_ckpts = [selected_ckpt]

        clean_loras: List[str] = []
        seen_l = set()
        for l in (loras or []):
            rel = _normalize_rel_path(l)
            if rel and rel != "None" and not _is_quarantined_rel_path(rel) and rel.lower() not in seen_l:
                seen_l.add(rel.lower())
                clean_loras.append(rel)

        if not clean_loras:
            return {"ok": False, "error": "Select at least one character LoRA to audition."}

        selected_media = resolve_selected_media(media)
        eff_preset_id = resolve_preset_id(preset_id, nsfw_enabled=bool(nsfw_enabled))
        if bool(seed_locked) and seed is not None:
            eff_seed = max(0, int(seed))
        elif not bool(seed_locked):
            eff_seed = random.randint(1, 2147483647)
        else:
            eff_seed = CURATED_SEED_BANK[0]

        with self._lock:
            if self._state.get("running"):
                return {"ok": False, "error": "A LoRA audition batch is already running."}

            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            session_dir = os.path.join(get_lora_audition_output_root(create=True), session_id)
            os.makedirs(session_dir, exist_ok=True)

            self._stop_event.clear()
            self._state.update({
                "running": True, "stopping": False, "status": "running",
                "session_id": session_id, "session_dir": session_dir, "family": str(family or "ALL"),
                "completed": 0, "total": len(clean_ckpts) * len(selected_media) * len(clean_loras),
                "current_checkpoint": clean_ckpts[0],
                "current_medium": selected_media[0]["key"],
                "current_medium_label": selected_media[0]["label"],
                "current_lora": clean_loras[0],
                "seed": eff_seed, "seed_locked": bool(seed_locked),
                "nsfw_enabled": bool(nsfw_enabled), "preset_id": eff_preset_id,
                "media": [m["key"] for m in selected_media],
                "checkpoints": list(clean_ckpts), "loras": list(clean_loras),
                "results": [], "errors": [],
                "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "finished_at": None,
            })

        self._persist_session_manifest()
        self._broadcast_progress("started")

        run_kwargs = {
            "checkpoint": selected_ckpt, "loras": clean_loras, "selected_media": selected_media,
            "session_id": session_id, "session_dir": session_dir, "seed": eff_seed,
            "nsfw_enabled": bool(nsfw_enabled), "preset_id": eff_preset_id,
            "strength_overrides": dict(lora_strength_overrides or {}),
            "positive_prompt": str(positive_prompt or ""), "negative_prompt": str(negative_prompt or ""),
        }
        if blocking:
            self._run_worker(**run_kwargs)
            return {"ok": True, "session_id": session_id, "status": self.get_status(include_sessions=False)}

        worker = threading.Thread(target=self._run_worker, kwargs=run_kwargs, name="SSGLoraAuditionWorker", daemon=True)
        self._worker = worker
        worker.start()
        return {"ok": True, "session_id": session_id, "status": self.get_status(include_sessions=False)}

    def _resolve_run_lora_profiles(
        self, loras: List[str], nsfw_enabled: bool, strength_overrides: Dict[str, float]
    ) -> Dict[str, Dict[str, Any]]:
        profiles: Dict[str, Dict[str, Any]] = {}
        active_ignore_words = load_ignore_words()
        for lrel in loras:
            _, labs = _resolve_lora_root_and_path(lrel)
            size_b = int(os.path.getsize(labs)) if labs and os.path.isfile(labs) else 0
            prof = parse_lora_audition_profile(lrel, nsfw_enabled=bool(nsfw_enabled), abs_path_override=labs)
            sc, _ = _load_sidecar_dict_for_asset(labs or "")
            stem = os.path.splitext(os.path.basename(lrel))[0]
            civ = sc.get("civitai") if isinstance(sc.get("civitai"), dict) else {}
            mblk = sc.get("model") if isinstance(sc.get("model"), dict) else (
                civ.get("model") if isinstance(civ.get("model"), dict) else {}
            )
            stitle = str(sc.get("model_name") or mblk.get("name") or sc.get("name") or "").strip()
            ckey, cdisp = normalize_character_identity(
                prof.get("primary_trigger", ""),
                stem,
                stitle,
                ignore_words=active_ignore_words,
            )
            profiles[lrel] = {
                "size_bytes": size_b, "clean_name": stem, "folder": os.path.dirname(lrel) or "(Root)",
                "character_key": ckey, "character_display": cdisp,
                "triggers": list(prof.get("triggers") or []),
                "recommended_strength": float(strength_overrides.get(lrel, prof.get("recommended_strength", 1.0))),
                "strength_source": "override" if lrel in strength_overrides else str(prof.get("strength_source", "default")),
            }
        _merge_overlapping_character_keys(list(profiles.values()))
        return profiles


    def _run_worker(
        self, checkpoint: str, loras: List[str], selected_media: List[Dict[str, str]],
        session_id: str, session_dir: str, seed: int, nsfw_enabled: bool, preset_id: str,
        strength_overrides: Dict[str, float], positive_prompt: str, negative_prompt: str,
    ) -> None:
        stopped_early = False
        lora_profiles = self._resolve_run_lora_profiles(loras, bool(nsfw_enabled), strength_overrides)
        ckpt_rel = _normalize_rel_path(checkpoint)
        ckpt_slug = _sanitize_model_slug(ckpt_rel, max_len=36)
        ckpt_name = os.path.splitext(os.path.basename(ckpt_rel))[0]
        try:
            for medium_spec in selected_media:
                if self._stop_event.is_set():
                    stopped_early = True
                    break
                for l_idx, lora_rel in enumerate(loras, start=1):
                    if self._stop_event.is_set():
                        stopped_early = True
                        break
                    lp = lora_profiles[lora_rel]
                    lora_slug = _sanitize_model_slug(lora_rel, max_len=40)
                    filename = f"c01_{medium_spec['prefix']}_l{l_idx:02d}__{ckpt_slug}__{lora_slug}.png"
                    dest_path = os.path.join(session_dir, filename)

                    with self._lock:
                        self._state["current_checkpoint"] = ckpt_rel
                        self._state["current_medium"] = medium_spec["key"]
                        self._state["current_medium_label"] = medium_spec["label"]
                        self._state["current_lora"] = lora_rel
                    self._broadcast_progress("rendering")

                    try:
                        rinfo = self._render_fn(
                            model_rel_path=ckpt_rel, medium_spec=medium_spec, seed=int(seed),
                            positive_prompt=positive_prompt, negative_prompt=negative_prompt,
                            dest_path=dest_path, lora_name=lora_rel,
                            lora_strength=lp["recommended_strength"], lora_triggers=lp["triggers"],
                            preset_id=preset_id, nsfw_enabled=bool(nsfw_enabled), lane=LORA_AUDITION_LANE,
                        )
                        card = {
                            "session_id": session_id, "checkpoint_index": 1,
                            "checkpoint_rel": ckpt_rel, "checkpoint_name": ckpt_name,
                            "lora_index": l_idx, "lora_rel": lora_rel, "lora_name": lp["clean_name"],
                            "lora_folder": lp["folder"], "lora_strength": lp["recommended_strength"],
                            "strength_source": lp["strength_source"], "lora_triggers": lp["triggers"],
                            "character_key": lp["character_key"], "character_display": lp["character_display"],
                            "cluster_id": _sanitize_model_slug(lp["character_key"], max_len=48) or "char",
                            "size_bytes": lp["size_bytes"], "size_mb": round(lp["size_bytes"] / float(1024 ** 2), 1),
                            "medium": medium_spec["key"], "medium_label": medium_spec["label"],
                            "seed": int(seed), "preset_id": preset_id, "nsfw_enabled": bool(nsfw_enabled),
                            "filename": filename,
                            "image_url": f"/ssg/lora_audition/image?session={urllib.parse.quote(session_id)}&file={urllib.parse.quote(filename)}",
                            "family_key": rinfo.get("family_key", ""),
                            "settings_source": rinfo.get("settings_source", "matrix"),
                            "width": rinfo.get("width", 0), "height": rinfo.get("height", 0),
                            "render_seconds": rinfo.get("render_seconds", 0.0),
                        }
                        with self._lock:
                            self._state["results"].append(card)
                            self._state["completed"] = int(self._state.get("completed", 0)) + 1
                    except Exception as exc:
                        err_msg = f"[{ckpt_name} | {lp['clean_name']} | {medium_spec['label']}] {exc}"
                        print(f"{AW_BLUE}[SSG LoRA Audition Error]{AW_RESET} {err_msg}\n{traceback.format_exc()}")
                        with self._lock:
                            self._state["errors"].append(err_msg)
                            self._state["completed"] = int(self._state.get("completed", 0)) + 1

                    self._persist_session_manifest()
                    self._broadcast_progress("rendered")
        finally:
            self._purge_fn()
            with self._lock:
                self._state["running"] = False
                self._state["stopping"] = False
                self._state["status"] = "stopped" if stopped_early else "completed"
                self._state["finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._persist_session_manifest()
            self._broadcast_progress("finished")


# ==========================================================================
# 3. SINGLETON ACCESSOR & WIRELESS CANVAS NODE (`SSGLoraAudition`)
# ==========================================================================

_LORA_AUDITION_MANAGER: Optional[LoraAuditionBatchManager] = None
_LORA_AUDITION_MANAGER_LOCK = threading.Lock()


def get_lora_audition_manager() -> LoraAuditionBatchManager:
    global _LORA_AUDITION_MANAGER
    if _LORA_AUDITION_MANAGER is None:
        with _LORA_AUDITION_MANAGER_LOCK:
            if _LORA_AUDITION_MANAGER is None:
                _LORA_AUDITION_MANAGER = LoraAuditionBatchManager()
    return _LORA_AUDITION_MANAGER


class SSGLoraAudition:
    """
    Standalone canvas-only duplicate character LoRA discovery, single reference
    checkpoint bake-off, and visual quarantine culling node.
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
    FUNCTION = "sync_lora_audition_deck"
    OUTPUT_NODE = True
    CATEGORY = "SSG Network Logic/Audition"

    def sync_lora_audition_deck(self, deck_config: str = "{}", unique_id=None, **kwargs):
        mgr = get_lora_audition_manager()
        return {"ui": {"lora_audition_status": [mgr.get_status(include_sessions=False)]}, "result": ()}


NODE_CLASS_MAPPINGS = {
    "SSGLoraAudition": SSGLoraAudition,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGLoraAudition": "SSG LoRA Audition",
}


# ==========================================================================
# 4. AIOHTTP API ROUTES (/ssg/lora_audition/*)
# ==========================================================================

_LORA_AUDITION_ROUTES_REGISTERED = False


async def _handle_lora_audition_scan(request):
    family = str(request.query.get("family") or "ALL").strip()
    nsfw_raw = str(request.query.get("nsfw") or "0").strip().lower()
    nsfw_enabled = nsfw_raw in ("1", "true", "yes", "on")
    inc_unk = str(request.query.get("include_unknown") or "1").strip().lower() not in ("0", "false", "no")
    data = await asyncio.to_thread(scan_lora_duplicates, family, nsfw_enabled, inc_unk)
    return web.json_response(data)


async def _handle_lora_audition_run(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"ok": False, "error": "Expected JSON object"}, status=400)

    raw_seed = body.get("seed")
    seed_val = int(raw_seed) if raw_seed not in (None, "") else CURATED_SEED_BANK[0]
    overrides = body.get("lora_strength_overrides")
    clean_overrides: Dict[str, float] = {}
    if isinstance(overrides, dict):
        for k, v in overrides.items():
            try:
                clean_overrides[_normalize_rel_path(k)] = float(v)
            except Exception:
                pass

    raw_ckpt = body.get("checkpoint")
    raw_ckpts = body.get("checkpoints")
    res = get_lora_audition_manager().start_run(
        checkpoint=raw_ckpt if isinstance(raw_ckpt, str) else None,
        checkpoints=raw_ckpts if isinstance(raw_ckpts, list) else None,
        loras=body.get("loras") if isinstance(body.get("loras"), list) else [],
        family=str(body.get("family") or "ALL"),
        media=body.get("media") if isinstance(body.get("media"), list) else None,
        nsfw_enabled=bool(body.get("nsfw_enabled", False)),
        preset_id=str(body.get("preset_id") or "").strip() or None,
        seed=seed_val,
        seed_locked=bool(body.get("seed_locked", True)),
        lora_strength_overrides=clean_overrides,
        positive_prompt=str(body.get("positive_prompt") or ""),
        negative_prompt=str(body.get("negative_prompt") or ""),
    )
    return web.json_response(res, status=200 if res.get("ok") else 400)


async def _handle_lora_audition_stop(request):
    return web.json_response(get_lora_audition_manager().stop_run())


async def _handle_lora_audition_status(request):
    return web.json_response(get_lora_audition_manager().get_status(include_sessions=True))


async def _handle_lora_audition_sessions(request):
    sid = str(request.query.get("session") or "").strip()
    mgr = get_lora_audition_manager()
    if sid:
        manifest = await asyncio.to_thread(mgr.load_session, sid)
        if manifest is None:
            return web.json_response({"ok": False, "error": "Session not found"}, status=404)
        return web.json_response({"ok": True, "session": manifest})
    return web.json_response({"ok": True, "sessions": await asyncio.to_thread(mgr.list_sessions)})


async def _handle_lora_audition_image(request):
    sid = str(request.query.get("session") or "").strip()
    fname = str(request.query.get("file") or "").strip()
    if not _SAFE_SESSION_RE.match(sid) or not _SAFE_IMAGE_NAME_RE.match(fname):
        return web.Response(status=400, text="Invalid session or image filename")
    root = os.path.realpath(get_lora_audition_output_root(create=False))
    target = os.path.realpath(os.path.join(root, sid, fname))
    try:
        in_root = os.path.commonpath([root, target]) == root
    except ValueError:
        in_root = False
    if not in_root or not os.path.isfile(target):
        return web.Response(status=404, text="LoRA audition image not found")
    return web.FileResponse(target, headers={"Cache-Control": "no-store"})


ALLOWED_LORA_AUDITION_PREVIEW_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".mp4", ".webm", ".mov",
})


async def _handle_lora_audition_preview(request):
    raw_path = str(request.query.get("path") or "").strip()
    if not raw_path or "\x00" in raw_path:
        return web.Response(status=400)
    target = os.path.realpath(raw_path)
    norm_target = os.path.normcase(target)
    allowed = False
    for root in _get_folder_roots("loras"):
        norm_root = os.path.normcase(os.path.realpath(root))
        try:
            if os.path.commonpath([norm_root, norm_target]) == norm_root:
                allowed = True
                break
        except ValueError:
            continue
    if not allowed:
        return web.Response(status=403)
    if os.path.splitext(target)[1].lower() not in ALLOWED_LORA_AUDITION_PREVIEW_EXTS:
        return web.Response(status=403)
    if not os.path.isfile(target):
        return web.Response(status=404)
    return web.FileResponse(target)


async def _handle_lora_audition_ignore_words_get(request):
    words = await asyncio.to_thread(load_ignore_words)
    path = get_lora_audition_ignore_words_path(create_dir=False)
    return web.json_response({"ok": True, "ignore_words": words, "path": path})


async def _handle_lora_audition_ignore_words_post(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"ok": False, "error": "Expected JSON object"}, status=400)

    action = str(body.get("action") or "").strip().lower()
    if action == "clear":
        updated = await asyncio.to_thread(save_ignore_words, [])
        return web.json_response({
            "ok": True,
            "ignore_words": updated,
            "added": [],
            "removed": [],
            "path": get_lora_audition_ignore_words_path(create_dir=False),
        })

    if action == "remove" or ("remove" in body and not action):
        raw = body.get("words") if "words" in body else (body.get("word") if "word" in body else body.get("remove"))
        if not _extract_ignore_word_candidates(raw):
            return web.json_response({"ok": False, "error": "No valid ignore word provided"}, status=400)
        res = await asyncio.to_thread(remove_ignore_words, raw)
        return web.json_response(res)

    if action == "set" or (not action and isinstance(body.get("ignore_words"), list)):
        raw_list = body.get("ignore_words") if isinstance(body.get("ignore_words"), list) else body.get("words")
        if not isinstance(raw_list, list):
            return web.json_response({"ok": False, "error": "Expected list of words"}, status=400)
        updated = await asyncio.to_thread(save_ignore_words, raw_list)
        return web.json_response({
            "ok": True,
            "ignore_words": updated,
            "added": [],
            "removed": [],
            "path": get_lora_audition_ignore_words_path(create_dir=False),
        })

    # Default / explicit add
    raw = body.get("words") if "words" in body else (body.get("word") if "word" in body else body.get("add"))
    if not _extract_ignore_word_candidates(raw):
        return web.json_response({"ok": False, "error": "No valid ignore word provided"}, status=400)
    res = await asyncio.to_thread(add_ignore_words, raw)
    return web.json_response(res)


async def _handle_lora_audition_ignore_words_delete(request):
    raw: Any = request.query.get("word") or request.query.get("words")
    if not raw:
        try:
            body = await request.json()
            if isinstance(body, dict):
                raw = body.get("words") if "words" in body else body.get("word")
        except Exception:
            raw = None
    if not _extract_ignore_word_candidates(raw):
        return web.json_response({"ok": False, "error": "No valid ignore word provided"}, status=400)
    res = await asyncio.to_thread(remove_ignore_words, raw)
    return web.json_response(res)


async def _handle_lora_audition_quarantine(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    loras = body.get("loras") if isinstance(body, dict) and isinstance(body.get("loras"), list) else []
    res = await asyncio.to_thread(quarantine_loras, loras)
    if res.get("quarantined_loras"):
        get_lora_audition_manager().mark_quarantined(res["quarantined_loras"])
    return web.json_response(res, status=200 if res.get("ok") else 400)


def register_lora_audition_routes(router=None, force: bool = False) -> bool:
    global _LORA_AUDITION_ROUTES_REGISTERED
    if _LORA_AUDITION_ROUTES_REGISTERED and not force and router is None:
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
    if getattr(router, "_ssg_lora_audition_routes_bound", False) and not force:
        return True

    router.add_get("/ssg/lora_audition/scan", _handle_lora_audition_scan)
    router.add_get("/ssg/lora_audition/ignore_words", _handle_lora_audition_ignore_words_get)
    router.add_post("/ssg/lora_audition/ignore_words", _handle_lora_audition_ignore_words_post)
    router.add_delete("/ssg/lora_audition/ignore_words", _handle_lora_audition_ignore_words_delete)
    router.add_post("/ssg/lora_audition/run", _handle_lora_audition_run)
    router.add_post("/ssg/lora_audition/stop", _handle_lora_audition_stop)
    router.add_get("/ssg/lora_audition/status", _handle_lora_audition_status)
    router.add_get("/ssg/lora_audition/sessions", _handle_lora_audition_sessions)
    router.add_get("/ssg/lora_audition/image", _handle_lora_audition_image)
    router.add_get("/ssg/lora_audition/preview", _handle_lora_audition_preview)
    router.add_post("/ssg/lora_audition/quarantine", _handle_lora_audition_quarantine)
    try:
        setattr(router, "_ssg_lora_audition_routes_bound", True)
    except Exception:
        pass
    _LORA_AUDITION_ROUTES_REGISTERED = True
    return True


try:
    register_lora_audition_routes()
except Exception as _laud_init_err:
    print(f"{AW_BLUE}[SSG LoRA Audition Warning]{AW_RESET} Deferred route registration: {_laud_init_err}")
