# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/lora_bias.py
# Status: Local-Only Popularity Scoring & Weighted Selection Engine for Matrix Sweep Character LoRAs
# ==========================================================================

import json
import math
import os
import random
import re
from datetime import datetime


MAX_PREFERRED_SWEEP_LORAS = 8

DEFAULT_SWEEP_LORA_BIAS_CONFIG = {
    "enabled": True,
    "mode": "popularity_weighted",
    "favorites_only": False,
    "favorite_boost": 2.0,
    "power": 1.25,
    "min_candidates": 6,
    "min_scored": 4,
    "min_coverage": 0.35,
    "allowed_folders": [],
    "families": [],
    "preferred_loras": [],
}

_LORA_POPULARITY_CACHE: dict = {}
_SWEEP_CHAR_CATEGORY_TAGS = frozenset({
    "character", "characters", "person", "celebrity", "irl", "vtuber", "waifu", "husbando",
})
_SWEEP_NON_CHAR_CATEGORY_TAGS = frozenset({
    "clothing", "costume", "outfit", "attire", "armor", "lingerie", "uniform", "cosplay",
    "concept", "poses", "pose", "action", "objects", "background", "lighting",
    "effect", "effects", "composition", "nsfw", "style", "styles", "artstyle",
    "art style", "aesthetic", "artist",
})
_SWEEP_EXCLUDED_FOLDER_RE = re.compile(
    r"(?:^|[\s_\-.()\[\]])("
    r"styles?|art[\s_-]*styles?|artists?|aesthetics?|"
    r"clothing|clothes|attire|outfits?|costumes?|cosplay|lingerie|armor|uniforms?|wardrobe|accessories|"
    r"concepts?|poses?|posing|actions?|expressions?|"
    r"tools?|utilit(?:y|ies)|sliders?|helpers?|detailers?|enhancers?|fix(?:es)?|quality|lighting|effects?|composition|"
    r"backgrounds?|scenery|environments?|objects?|props?|vehicles?|weapons?|"
    r"non[\s_-]*char(?:acter)?s?|multi[\s_-]*char(?:acter)?s?|character[\s_-]*packs?|packs?|"
    r"duo|trio|group|couple|twins|all[\s_-]*in[\s_-]*one"
    r")(?:$|[\s_\-.()\[\]])",
    re.IGNORECASE,
)
_SWEEP_VIDEO_OR_UNSUPPORTED_LORA_FAMILIES = frozenset({
    "wan", "hunyuan_video", "ltxv", "minimax_h3", "kandinsky5", "kandinsky6",
    "cogvideox", "mochi", "cosmos", "animatediff", "sana", "kolors",
})


def get_preferred_sweep_loras_file() -> str:
    try:
        import ssg_prompt_core
        base_dir = ssg_prompt_core.get_user_ssg_dir()
    except Exception:
        pack_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        base_dir = os.path.abspath(os.path.join(pack_root, "..", "..", "user", "ssg_suite"))
    return os.path.join(base_dir, "telemetry", "matrix_sweep_preferred_loras.json")


def is_sweep_character_lora_folder_allowed(rel_path: str) -> bool:
    """Return False if any parent directory segment indicates a non-character or multi-character folder."""
    norm = str(rel_path or "").replace("\\", "/").strip().strip("/")
    if not norm:
        return False
    parts = [p.strip() for p in norm.split("/") if p.strip()]
    for seg in parts[:-1]:
        if _SWEEP_EXCLUDED_FOLDER_RE.search(seg):
            return False
    return True


def _normalize_pref_family_key(raw_family: str) -> str:
    fam = str(raw_family or "").strip().lower()
    return fam if fam else "unknown"


def count_preferred_sweep_loras_by_family(items) -> dict[str, int]:
    counts: dict[str, int] = {}
    if not isinstance(items, (list, tuple)):
        return counts
    for item in items:
        if not isinstance(item, dict):
            continue
        fam_key = _normalize_pref_family_key(item.get("family") or item.get("target_lora_key") or "")
        counts[fam_key] = counts.get(fam_key, 0) + 1
    return counts


def _iter_raw_preferred_sweep_entries(raw_items):
    """Yield (raw_path, raw_family) from flat lists or per-family dict mappings."""
    if isinstance(raw_items, (list, tuple)):
        for item in raw_items:
            if isinstance(item, str):
                yield item, ""
            elif isinstance(item, dict):
                raw_path = item.get("path") or item.get("lora_file") or item.get("name") or ""
                raw_family = item.get("family") or item.get("target_lora_key") or ""
                yield raw_path, raw_family
    elif isinstance(raw_items, dict):
        for fam_key, fam_entries in raw_items.items():
            if not isinstance(fam_entries, (list, tuple)):
                continue
            fam_default = "" if str(fam_key or "").strip().lower() in ("", "unknown") else str(fam_key).strip().lower()
            for item in fam_entries:
                if isinstance(item, str):
                    yield item, fam_default
                elif isinstance(item, dict):
                    raw_path = item.get("path") or item.get("lora_file") or item.get("name") or ""
                    raw_family = item.get("family") or item.get("target_lora_key") or fam_default
                    yield raw_path, raw_family


def normalize_preferred_sweep_loras(
    raw_items,
    *,
    max_items: int = MAX_PREFERRED_SWEEP_LORAS,
    enforce_cap: bool = True,
) -> list[dict]:
    if not isinstance(raw_items, (list, tuple, dict)):
        return []
    out, seen = [], set()
    counts_by_family: dict[str, int] = {}
    for raw_path, raw_family in _iter_raw_preferred_sweep_entries(raw_items):
        clean_path = str(raw_path or "").replace("\\", "/").strip().strip("/")
        if not clean_path or clean_path.lower() == "none":
            continue
        path_key = clean_path.lower()
        if path_key in seen:
            continue
        clean_family = str(raw_family or "").strip().lower()
        fam_key = _normalize_pref_family_key(clean_family)
        if enforce_cap and max_items > 0 and counts_by_family.get(fam_key, 0) >= max_items:
            continue
        seen.add(path_key)
        counts_by_family[fam_key] = counts_by_family.get(fam_key, 0) + 1
        out.append({"path": clean_path, "family": clean_family})
    return out


def load_preferred_sweep_loras(file_path: str = None) -> list[dict]:
    target = file_path or get_preferred_sweep_loras_file()
    if not target or not os.path.isfile(target):
        return []
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[The Big Red Button] Warning reading preferred sweep LoRAs '{target}': {e}")
        return []
    if isinstance(data, dict):
        if isinstance(data.get("items"), list):
            raw_items = data["items"]
        elif isinstance(data.get("by_family"), dict):
            raw_items = data["by_family"]
        else:
            raw_items = {k: v for k, v in data.items() if isinstance(v, list)}
    elif isinstance(data, list):
        raw_items = data
    else:
        raw_items = []
    return normalize_preferred_sweep_loras(raw_items, max_items=MAX_PREFERRED_SWEEP_LORAS, enforce_cap=True)


def save_preferred_sweep_loras(
    items,
    file_path: str = None,
    *,
    strict_cap: bool = False,
) -> list[dict]:
    unbounded = normalize_preferred_sweep_loras(items, max_items=0, enforce_cap=False)
    if strict_cap:
        unbounded_counts = count_preferred_sweep_loras_by_family(unbounded)
        for fam_key, fam_count in unbounded_counts.items():
            if fam_count > MAX_PREFERRED_SWEEP_LORAS:
                fam_label = resolve_sweep_family_display_label(fam_key) if fam_key != "unknown" else "Unknown"
                raise ValueError(
                    f"Max {MAX_PREFERRED_SWEEP_LORAS} preferred Character LoRAs allowed for {fam_label} "
                    f"(received {fam_count})."
                )
    capped = normalize_preferred_sweep_loras(unbounded, max_items=MAX_PREFERRED_SWEEP_LORAS, enforce_cap=True)
    counts_by_family = count_preferred_sweep_loras_by_family(capped)
    by_family: dict[str, list[dict]] = {}
    for entry in capped:
        fam_key = _normalize_pref_family_key(entry.get("family", ""))
        by_family.setdefault(fam_key, []).append(entry)
    target = file_path or get_preferred_sweep_loras_file()
    os.makedirs(os.path.dirname(target), exist_ok=True)
    payload = {
        "max_items": MAX_PREFERRED_SWEEP_LORAS,
        "max_per_family": MAX_PREFERRED_SWEEP_LORAS,
        "counts_by_family": counts_by_family,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": capped,
        "by_family": by_family,
    }
    tmp_path = f"{target}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp_path, target)
    return capped


def toggle_preferred_sweep_lora(
    path: str,
    family: str = "",
    file_path: str = None,
) -> dict:
    clean_path = str(path or "").replace("\\", "/").strip().strip("/")
    if not clean_path or clean_path.lower() == "none":
        raise ValueError("Missing LoRA path.")
    clean_family = str(family or "").strip().lower()
    fam_key = _normalize_pref_family_key(clean_family)
    current = load_preferred_sweep_loras(file_path=file_path)
    target_low = clean_path.lower()
    kept = [it for it in current if it["path"].lower() != target_low]
    if len(kept) < len(current):
        saved = save_preferred_sweep_loras(kept, file_path=file_path, strict_cap=False)
        counts_by_family = count_preferred_sweep_loras_by_family(saved)
        return {
            "selected": False,
            "items": saved,
            "count": len(saved),
            "counts_by_family": counts_by_family,
            "family": clean_family,
            "family_count": counts_by_family.get(fam_key, 0),
            "max_items": MAX_PREFERRED_SWEEP_LORAS,
            "max_per_family": MAX_PREFERRED_SWEEP_LORAS,
        }
    counts_before = count_preferred_sweep_loras_by_family(current)
    if counts_before.get(fam_key, 0) >= MAX_PREFERRED_SWEEP_LORAS:
        fam_label = resolve_sweep_family_display_label(fam_key) if fam_key != "unknown" else "Unknown"
        raise ValueError(
            f"Max {MAX_PREFERRED_SWEEP_LORAS} preferred Character LoRAs reached for {fam_label}. "
            "Uncheck one to add another."
        )
    updated = current + [{"path": clean_path, "family": clean_family}]
    saved = save_preferred_sweep_loras(updated, file_path=file_path, strict_cap=True)
    counts_by_family = count_preferred_sweep_loras_by_family(saved)
    return {
        "selected": True,
        "items": saved,
        "count": len(saved),
        "counts_by_family": counts_by_family,
        "family": clean_family,
        "family_count": counts_by_family.get(fam_key, 0),
        "max_items": MAX_PREFERRED_SWEEP_LORAS,
        "max_per_family": MAX_PREFERRED_SWEEP_LORAS,
    }


def _safe_nonneg_float(value) -> float:
    if isinstance(value, bool) or value is None:
        return 0.0
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(num) or num < 0.0:
        return 0.0
    return num


def _normalize_sweep_str_list(raw_val) -> list[str]:
    if raw_val is None:
        return []
    if isinstance(raw_val, str):
        items = [raw_val]
    elif isinstance(raw_val, (list, tuple, set)):
        items = list(raw_val)
    else:
        return []
    out, seen = [], set()
    for item in items:
        s = str(item or "").replace("\\", "/").strip()
        if not s:
            continue
        low = s.lower()
        if low not in seen:
            seen.add(low)
            out.append(s)
    return out


def normalize_sweep_lora_bias_config(raw_cfg=None) -> dict:
    cfg = dict(DEFAULT_SWEEP_LORA_BIAS_CONFIG)
    cfg["allowed_folders"] = []
    cfg["families"] = []
    cfg["preferred_loras"] = []
    if not isinstance(raw_cfg, dict):
        return cfg
    if "enabled" in raw_cfg:
        cfg["enabled"] = bool(raw_cfg["enabled"])
    if "mode" in raw_cfg and raw_cfg["mode"] is not None:
        mode = str(raw_cfg["mode"]).strip().lower()
        if mode in ("uniform", "uniform_fallback", "random", "off", "disabled"):
            cfg["mode"] = "uniform"
            cfg["enabled"] = False
        elif mode in ("popularity", "popularity_weighted", "weighted"):
            cfg["mode"] = "popularity_weighted"
    if "favorites_only" in raw_cfg:
        cfg["favorites_only"] = bool(raw_cfg["favorites_only"])
    if "favorite_boost" in raw_cfg:
        val = _safe_nonneg_float(raw_cfg["favorite_boost"])
        if val >= 1.0:
            cfg["favorite_boost"] = min(val, 20.0)
    if "power" in raw_cfg:
        val = _safe_nonneg_float(raw_cfg["power"])
        if val > 0.0:
            cfg["power"] = min(val, 4.0)
    if "min_candidates" in raw_cfg and not isinstance(raw_cfg["min_candidates"], bool):
        try:
            cfg["min_candidates"] = max(2, int(raw_cfg["min_candidates"]))
        except (TypeError, ValueError):
            pass
    if "min_scored" in raw_cfg and not isinstance(raw_cfg["min_scored"], bool):
        try:
            cfg["min_scored"] = max(2, int(raw_cfg["min_scored"]))
        except (TypeError, ValueError):
            pass
    if "min_coverage" in raw_cfg:
        val = _safe_nonneg_float(raw_cfg["min_coverage"])
        if 0.0 < val <= 1.0:
            cfg["min_coverage"] = val
    if "allowed_folders" in raw_cfg:
        cfg["allowed_folders"] = _normalize_sweep_str_list(raw_cfg["allowed_folders"])
    if "families" in raw_cfg:
        cfg["families"] = [f.lower() for f in _normalize_sweep_str_list(raw_cfg["families"])]
    if "preferred_loras" in raw_cfg:
        cfg["preferred_loras"] = normalize_preferred_sweep_loras(
            raw_cfg["preferred_loras"], max_items=MAX_PREFERRED_SWEEP_LORAS, enforce_cap=True
        )
    return cfg


def resolve_sweep_lora_bias_config(plan: dict = None, brb_state: dict = None, preferred_loras=None) -> dict:
    merged = {}
    if isinstance(brb_state, dict) and isinstance(brb_state.get("matrix_sweep_lora_bias"), dict):
        merged.update(brb_state["matrix_sweep_lora_bias"])
    if isinstance(plan, dict) and isinstance(plan.get("lora_bias"), dict):
        merged.update(plan["lora_bias"])
    if preferred_loras is not None:
        merged["preferred_loras"] = preferred_loras
    return normalize_sweep_lora_bias_config(merged)


def _extract_sidecar_tag_set(data: dict) -> set[str]:
    tags: set[str] = set()
    if not isinstance(data, dict):
        return tags

    def _ingest(val):
        if not val:
            return
        if isinstance(val, str):
            raw_s = val.strip()
            if not raw_s:
                return
            if raw_s.startswith("["):
                try:
                    _ingest(json.loads(raw_s))
                    return
                except Exception:
                    pass
            for part in raw_s.split(","):
                clean = part.strip().lower()
                if clean:
                    tags.add(clean)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    _ingest(item)
                elif isinstance(item, dict):
                    _ingest(item.get("name") or item.get("tag"))

    civ = data.get("civitai") if isinstance(data.get("civitai"), dict) else {}
    mod = data.get("model") if isinstance(data.get("model"), dict) else {}
    if not mod and isinstance(civ.get("model"), dict):
        mod = civ["model"]
    for src in (
        data.get("tags"), data.get("category"), data.get("sub_type"),
        civ.get("tags"), civ.get("category"), civ.get("sub_type"),
        mod.get("tags"), mod.get("category"), mod.get("type"),
    ):
        _ingest(src)
    return tags


def read_lora_popularity_signals(lora_full_path: str) -> dict:
    """
    Read local-only popularity/score fields from a LoRA's sidecar JSON
    (.metadata.json, .civitai.info, or .info). Never hits the network,
    never hashes files, and never reads .safetensors headers.
    """
    empty = {
        "download_count": 0.0,
        "thumbs_up_count": 0.0,
        "favorite_count": 0.0,
        "rating": 0.0,
        "rating_count": 0.0,
        "is_favorite": False,
        "is_excluded": False,
        "has_popularity_data": False,
        "base_model": "",
        "category_tags": (),
        "is_non_character_hint": False,
        "sidecar_path": "",
    }
    if not lora_full_path or not isinstance(lora_full_path, str):
        return dict(empty)

    base_stem, _ = os.path.splitext(lora_full_path)
    sidecar_path = ""
    for cand in (
        f"{base_stem}.metadata.json",
        f"{lora_full_path}.metadata.json",
        f"{base_stem}.civitai.info",
        f"{base_stem}.info",
    ):
        if os.path.isfile(cand):
            sidecar_path = cand
            break
    if not sidecar_path:
        return dict(empty)

    try:
        st = os.stat(sidecar_path)
        cache_key = (
            os.path.normcase(os.path.normpath(os.path.abspath(sidecar_path))),
            float(st.st_mtime),
            int(st.st_size),
        )
    except OSError:
        return dict(empty)

    cached = _LORA_POPULARITY_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    try:
        with open(sidecar_path, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)
    except Exception:
        return dict(empty)
    if not isinstance(data, dict):
        return dict(empty)

    civ = data.get("civitai") if isinstance(data.get("civitai"), dict) else {}
    mod = data.get("model") if isinstance(data.get("model"), dict) else {}
    civ_mod = civ.get("model") if isinstance(civ.get("model"), dict) else {}
    stat_sources = [
        civ.get("stats") if isinstance(civ.get("stats"), dict) else {},
        data.get("stats") if isinstance(data.get("stats"), dict) else {},
        civ_mod.get("stats") if isinstance(civ_mod.get("stats"), dict) else {},
        mod.get("stats") if isinstance(mod.get("stats"), dict) else {},
    ]

    def _first_pos(keys, extra_dicts=()):
        for src in list(stat_sources) + list(extra_dicts):
            if not isinstance(src, dict):
                continue
            for k in keys:
                val = _safe_nonneg_float(src.get(k))
                if val > 0.0:
                    return val
        return 0.0

    download_count = _first_pos(("downloadCount", "downloads", "download_count"), (civ, data))
    thumbs_up_count = _first_pos(("thumbsUpCount", "thumbs_up_count"), (civ, data))
    favorite_count = _first_pos(("favoriteCount", "favorite_count"), (civ, data))
    rating = _first_pos(("rating",), (civ, data))
    rating_count = _first_pos(("ratingCount", "rating_count"), (civ, data))

    base_model = str(
        data.get("base_model")
        or data.get("baseModel")
        or civ.get("baseModel")
        or civ.get("base_model")
        or mod.get("baseModel")
        or ""
    ).strip()
    tag_set = _extract_sidecar_tag_set(data)
    has_char_tag = bool(tag_set.intersection(_SWEEP_CHAR_CATEGORY_TAGS))
    has_non_char_tag = bool(tag_set.intersection(_SWEEP_NON_CHAR_CATEGORY_TAGS))

    result = {
        "download_count": download_count,
        "thumbs_up_count": thumbs_up_count,
        "favorite_count": favorite_count,
        "rating": rating,
        "rating_count": rating_count,
        "is_favorite": bool(data.get("favorite", False)),
        "is_excluded": bool(data.get("exclude", False)),
        "has_popularity_data": bool(
            download_count > 0.0 or thumbs_up_count > 0.0 or favorite_count > 0.0 or rating > 0.0
        ),
        "base_model": base_model,
        "category_tags": tuple(sorted(tag_set)),
        "is_non_character_hint": has_non_char_tag and not has_char_tag,
        "sidecar_path": sidecar_path,
    }
    _LORA_POPULARITY_CACHE[cache_key] = result
    return dict(result)


def compute_lora_popularity_score(signals: dict) -> float:
    """Compute a monotonic composite popularity score from local sidecar stats."""
    if not isinstance(signals, dict):
        return 0.0
    dl = _safe_nonneg_float(signals.get("download_count"))
    tu = _safe_nonneg_float(signals.get("thumbs_up_count"))
    fc = _safe_nonneg_float(signals.get("favorite_count"))
    rating = _safe_nonneg_float(signals.get("rating"))
    rating_count = _safe_nonneg_float(signals.get("rating_count"))
    rating_bonus = 0.0
    if rating > 0.0:
        capped_rating = min(rating, 5.0)
        if rating_count > 0.0:
            conf = min(1.0, math.log1p(rating_count) / math.log1p(25.0))
            rating_bonus = capped_rating * 50.0 * conf
        else:
            rating_bonus = capped_rating * 25.0
    return dl + (8.0 * tu) + (12.0 * fc) + rating_bonus


def _match_sweep_folder_filters(candidate_path: str, filters: list) -> bool:
    if not filters:
        return True
    cand_norm = str(candidate_path or "").replace("\\", "/").strip().strip("/").lower()
    if not cand_norm:
        return False
    _, _, cand_after_bucket = cand_norm.partition("/")
    for raw_sel in filters:
        sel = str(raw_sel or "").replace("\\", "/").strip().strip("/").lower()
        if not sel:
            continue
        if cand_norm == sel or cand_norm.startswith(sel + "/"):
            return True
        if cand_after_bucket and (cand_after_bucket == sel or cand_after_bucket.startswith(sel + "/")):
            return True
    return False


def _build_selection_meta(
    sig: dict,
    *,
    reason: str,
    fallback_reason: str,
    weight: float,
    weight_share: float,
    score: float,
    pool_size: int,
    scored_pool_size: int,
) -> dict:
    return {
        "reason": reason,
        "fallback_reason": fallback_reason,
        "weight": round(weight, 4),
        "weight_share": round(weight_share, 6),
        "score": round(score, 2),
        "download_count": int(sig.get("download_count") or 0),
        "thumbs_up_count": int(sig.get("thumbs_up_count") or 0),
        "favorite_count": int(sig.get("favorite_count") or 0),
        "rating": round(float(sig.get("rating") or 0.0), 2),
        "is_favorite": bool(sig.get("is_favorite", False)),
        "pool_size": pool_size,
        "scored_pool_size": scored_pool_size,
    }


def _preferred_entry_matches_family(pref_family: str, family_key: str, target_lora_key: str) -> bool:
    pf = str(pref_family or "").strip().lower()
    if not pf or pf == "unknown":
        return True
    fk = str(family_key or "").strip().lower()
    tk = str(target_lora_key or "").strip().lower()
    if pf in (fk, tk):
        return True
    if pf and fk and fk.startswith(pf + "_"):
        return True
    return False


def rank_lora_candidates_by_popularity(
    candidates: list,
    rng: random.Random,
    config: dict = None,
    family_key: str = "",
    target_lora_key: str = "",
    path_matcher=None,
) -> tuple[list, dict]:
    """
    Order candidate LoRA entries prioritizing user-selected preferred LoRAs for
    the job's model family first (`preferred_override`), then falling back to
    Efraimidis-Spirakis weighted random sampling without replacement based on
    local popularity metadata (and uniform shuffling when metadata coverage is low).
    """
    cfg = normalize_sweep_lora_bias_config(config)
    matcher = path_matcher if callable(path_matcher) else _match_sweep_folder_filters
    pool = [dict(c) for c in (candidates or []) if isinstance(c, dict)]
    allowlist_tags = []
    allowlist_notes = []

    preferred_entries = list(cfg.get("preferred_loras") or [])
    if preferred_entries and pool:
        pref_paths = {
            p["path"].lower()
            for p in preferred_entries
            if _preferred_entry_matches_family(p.get("family", ""), family_key, target_lora_key)
        }
        if pref_paths:
            preferred_hits = []
            rest_pool = []
            for entry in pool:
                cand_norm = str(entry.get("lora_file") or "").replace("\\", "/").strip().strip("/").lower()
                if cand_norm in pref_paths:
                    preferred_hits.append(entry)
                else:
                    rest_pool.append(entry)
            if preferred_hits:
                rng.shuffle(preferred_hits)
                total_pool_size = len(pool)
                scored_total = sum(
                    1
                    for c in pool
                    if isinstance(c.get("signals"), dict)
                    and c["signals"].get("has_popularity_data")
                    and compute_lora_popularity_score(c["signals"]) > 0.0
                )
                pref_share = 1.0 / float(len(preferred_hits))
                for entry in preferred_hits:
                    sig = entry.get("signals") if isinstance(entry.get("signals"), dict) else {}
                    sc = compute_lora_popularity_score(sig) if sig.get("has_popularity_data") else 0.0
                    meta = _build_selection_meta(
                        sig,
                        reason="preferred_override",
                        fallback_reason="",
                        weight=1.0,
                        weight_share=pref_share,
                        score=sc,
                        pool_size=total_pool_size,
                        scored_pool_size=scored_total,
                    )
                    meta["preferred_override"] = True
                    entry["selection_meta"] = meta

                rest_ordered, rest_info = (
                    rank_lora_candidates_by_popularity(
                        rest_pool,
                        rng,
                        config={**cfg, "preferred_loras": []},
                        family_key=family_key,
                        target_lora_key=target_lora_key,
                        path_matcher=matcher,
                    )
                    if rest_pool
                    else ([], {"reason": "uniform_fallback", "fallback_reason": ""})
                )
                return preferred_hits + rest_ordered, {
                    "reason": "preferred_override",
                    "preferred_override": True,
                    "preferred_pool_size": len(preferred_hits),
                    "fallback_picker_reason": str(rest_info.get("reason") or ""),
                    "fallback_picker_note": str(rest_info.get("fallback_reason") or ""),
                    "fallback_reason": "",
                    "pool_size": total_pool_size,
                    "scored_pool_size": scored_total,
                    "coverage": round((scored_total / float(total_pool_size)) if total_pool_size > 0 else 0.0, 4),
                    "allowlists": ["preferred_override"],
                }

    allowed_folders = list(cfg.get("allowed_folders") or [])
    if allowed_folders and pool:
        folder_hits = [c for c in pool if matcher(c.get("lora_file", ""), allowed_folders)]
        if folder_hits:
            pool = folder_hits
            allowlist_tags.append("folder_allowlist")
        else:
            allowlist_notes.append("folder_allowlist_empty")

    if cfg.get("favorites_only") and pool:
        fav_hits = [c for c in pool if bool((c.get("signals") or {}).get("is_favorite"))]
        if fav_hits:
            pool = fav_hits
            allowlist_tags.append("favorites_allowlist")
        else:
            allowlist_notes.append("favorites_allowlist_empty")

    pool_size = len(pool)
    scored_vals = []
    for entry in pool:
        sig = entry.get("signals") if isinstance(entry.get("signals"), dict) else {}
        sc = compute_lora_popularity_score(sig) if sig.get("has_popularity_data") else 0.0
        entry["_pop_score"] = sc
        if sc > 0.0:
            scored_vals.append(sc)
    scored_pool_size = len(scored_vals)
    coverage = (scored_pool_size / float(pool_size)) if pool_size > 0 else 0.0

    def _uniform_return(fb_reason: str) -> tuple[list, dict]:
        rng.shuffle(pool)
        reason_label = f"{'+'.join(allowlist_tags)}+uniform_fallback" if allowlist_tags else "uniform_fallback"
        full_fb = (
            (f"{','.join(allowlist_notes)};{fb_reason}" if fb_reason else ",".join(allowlist_notes))
            if allowlist_notes else fb_reason
        )
        share = (1.0 / float(pool_size)) if pool_size > 0 else 0.0
        for entry in pool:
            sig = entry.get("signals") if isinstance(entry.get("signals"), dict) else {}
            sc = float(entry.pop("_pop_score", 0.0) or 0.0)
            entry["selection_meta"] = _build_selection_meta(
                sig, reason=reason_label, fallback_reason=full_fb,
                weight=1.0, weight_share=share, score=sc,
                pool_size=pool_size, scored_pool_size=scored_pool_size,
            )
        return pool, {
            "reason": reason_label,
            "fallback_reason": full_fb,
            "pool_size": pool_size,
            "scored_pool_size": scored_pool_size,
            "coverage": round(coverage, 4),
            "allowlists": list(allowlist_tags),
        }

    if not cfg["enabled"] or cfg["mode"] == "uniform":
        return _uniform_return("disabled_by_config")

    target_families = set(cfg.get("families") or [])
    if target_families:
        fk_low = str(family_key or "").strip().lower()
        tk_low = str(target_lora_key or "").strip().lower()
        if fk_low not in target_families and tk_low not in target_families:
            return _uniform_return("family_not_targeted")

    if pool_size < cfg["min_candidates"]:
        return _uniform_return(f"too_few_candidates({pool_size}<{cfg['min_candidates']})")

    if scored_pool_size < cfg["min_scored"] or coverage < cfg["min_coverage"]:
        return _uniform_return(f"insufficient_metadata_coverage({scored_pool_size}/{pool_size})")

    scored_sorted = sorted(scored_vals)
    if (scored_sorted[-1] - scored_sorted[0]) <= 1e-6:
        return _uniform_return("flat_scores")

    p10_idx = min(len(scored_sorted) - 1, int(0.10 * (len(scored_sorted) - 1)))
    unscored_floor = max(1.0, scored_sorted[p10_idx] * 0.25)
    power = float(cfg["power"])
    fav_boost = float(cfg["favorite_boost"])

    weighted_rows = []
    total_weight = 0.0
    for entry in pool:
        sig = entry.get("signals") if isinstance(entry.get("signals"), dict) else {}
        sc = float(entry.pop("_pop_score", 0.0) or 0.0)
        weight = max(1.0, sc if sc > 0.0 else unscored_floor) ** power
        if sig.get("is_favorite") and fav_boost > 1.0:
            weight *= fav_boost
        total_weight += weight
        u = rng.random()
        es_key = math.log(u if u > 0.0 else 1e-12) / weight
        weighted_rows.append((es_key, weight, sc, entry, sig))

    weighted_rows.sort(key=lambda row: row[0], reverse=True)
    reason_label = f"{'+'.join(allowlist_tags)}+popularity_weighted" if allowlist_tags else "popularity_weighted"
    note_str = ",".join(allowlist_notes) if allowlist_notes else ""

    ordered = []
    for _, weight, sc, entry, sig in weighted_rows:
        share = (weight / total_weight) if total_weight > 0.0 else 0.0
        entry["selection_meta"] = _build_selection_meta(
            sig, reason=reason_label, fallback_reason=note_str,
            weight=weight, weight_share=share, score=sc,
            pool_size=pool_size, scored_pool_size=scored_pool_size,
        )
        ordered.append(entry)

    return ordered, {
        "reason": reason_label,
        "fallback_reason": note_str,
        "pool_size": pool_size,
        "scored_pool_size": scored_pool_size,
        "coverage": round(coverage, 4),
        "power": power,
        "favorite_boost": fav_boost,
        "allowlists": list(allowlist_tags),
    }



_SWEEP_NON_CHAR_STEM_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:unlocked|uncensor(?:ed)?|concept|slider|helper|detail(?:er)?|enhancer|styles?|poses?|attire|outfits?|costumes?)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_SWEEP_MULTI_CHAR_STEM_RE = re.compile(
    r"(?:__and__|_and_|__and_|_and__|(?:^|[\s_\-./()\[\]])(?:duo|trio|group|couple|twins|character[\s_-]*pack|all[\s_-]*in[\s_-]*one|\d+[\s_-]*in[\s_-]*1)(?:$|[\s_\-./()\[\]]))",
    re.IGNORECASE,
)
_SWEEP_GENERIC_CHAR_FOLDER_RE = re.compile(
    r"^(?:char|chars|character|characters|people|persons?|subjects?|waifus?|husbandos?)$",
    re.IGNORECASE,
)

_CANONICAL_FAMILY_LABELS = {
    "sd15": "SD 1.5",
    "sd2": "SD 2.0 / 2.1",
    "sdxl": "SDXL",
    "pony": "Pony Diffusion XL",
    "illustrious": "Illustrious XL",
    "sd3": "SD 3 / 3.5",
    "flux": "Flux.1",
    "flux2": "Flux.2",
    "flux2_klein": "Flux.2 Klein",
    "flux3_klein": "Flux.3 Klein",
    "chroma": "Chroma",
    "krea2": "Krea 2",
    "z_image": "Z-Image",
    "qwen_image": "Qwen-Image",
    "ernie_image": "ERNIE-Image",
    "moss_image": "MOSS-Image",
    "hunyuan_dit": "Hunyuan-DiT",
    "lumina2": "Lumina 2",
    "pixart": "PixArt",
    "auraflow": "AuraFlow",
    "anima": "Anima",
    "newbie_image": "NewBie-Image",
    "ideogram4": "Ideogram 4",
    "ideogram46": "Ideogram 4.6",
}


def resolve_sweep_family_display_label(lora_family_key: str) -> str:
    fk = str(lora_family_key or "").strip().lower()
    if not fk:
        return "Unknown"
    if fk in _CANONICAL_FAMILY_LABELS:
        return _CANONICAL_FAMILY_LABELS[fk]
    try:
        from ssg_model_matrix import SSG_MODEL_MATRIX
        for spec_key, spec in SSG_MODEL_MATRIX.items():
            tk = str(getattr(spec, "target_lora_key", "") or "").strip().lower()
            if tk == fk or str(spec_key).strip().lower() == fk:
                disp = str(getattr(spec, "display_name", "") or "").strip()
                if disp:
                    return disp
    except Exception:
        pass
    return fk.replace("_", " ").title()


def _build_family_grouped_tree_path(rel_path: str, family_key: str, family_label: str, mod_lora=None) -> str:
    norm = str(rel_path or "").replace("\\", "/").strip().strip("/")
    parts = [p for p in norm.split("/") if p]
    if not parts:
        return ""
    file_name = parts[-1]
    dir_parts = list(parts[:-1])
    fk = str(family_key or "").strip().lower()

    while dir_parts:
        head = dir_parts[0]
        head_low = head.strip().lower()
        is_fam_seg = head_low == fk or head_low.replace("-", "_").replace(" ", "_") == fk
        if not is_fam_seg and mod_lora is not None and hasattr(mod_lora, "infer_family_from_path_hierarchy"):
            try:
                inferred_head = str(
                    mod_lora.infer_family_from_path_hierarchy(f"{head}/dummy.safetensors") or ""
                ).strip().lower()
                if inferred_head == fk:
                    is_fam_seg = True
            except Exception:
                pass
        if is_fam_seg or _SWEEP_GENERIC_CHAR_FOLDER_RE.fullmatch(head.strip()):
            dir_parts.pop(0)
        else:
            break

    safe_label = family_label.replace("/", "-")
    if dir_parts:
        return f"{safe_label}/{'/'.join(dir_parts)}/{file_name}"
    return f"{safe_label}/{file_name}"


def build_matrix_sweep_character_lora_catalog(
    force_refresh: bool = False,
    pref_file_path: str = None,
) -> dict:
    """
    Build the strictly filtered Character-LoRA-only catalog grouped by model family
    for the Matrix Sweep Character Preference explorer (Canvas + Mobile).
    """
    try:
        import ssg_mobile_routes
    except ImportError:
        from ...data.core import ssg_mobile_routes
    try:
        from .. import lora_toolbox as mod_lora
    except Exception:
        mod_lora = None

    synced = ssg_mobile_routes._sync_lora_catalog_cache(force_refresh=force_refresh)
    preferred = load_preferred_sweep_loras(file_path=pref_file_path)
    pref_paths_low = {p["path"].lower() for p in preferred}

    items = []
    family_counts = {}
    for raw in (synced or []):
        if not isinstance(raw, dict):
            continue
        rel_path = str(raw.get("path") or raw.get("name") or "").replace("\\", "/").strip().strip("/")
        if not rel_path or rel_path.lower() == "none":
            continue
        if not raw.get("is_character") or str(raw.get("classification") or "") != "Subject/Character":
            continue
        if not is_sweep_character_lora_folder_allowed(rel_path):
            continue
        stem = str(raw.get("stem") or os.path.splitext(os.path.basename(rel_path))[0]).strip()
        if not stem:
            continue
        if _SWEEP_NON_CHAR_STEM_RE.search(stem) or _SWEEP_MULTI_CHAR_STEM_RE.search(stem):
            continue
        prov = raw.get("provenance") if isinstance(raw.get("provenance"), dict) else {}
        if bool(prov.get("is_multi")):
            continue
        fam = str(raw.get("family") or raw.get("target_lora_key") or "").strip().lower()
        if not fam or fam == "unknown" or fam in _SWEEP_VIDEO_OR_UNSUPPORTED_LORA_FAMILIES:
            continue

        if mod_lora is not None:
            try:
                fp = mod_lora.find_actual_lora_path(rel_path)
                if fp and os.path.isfile(fp):
                    sig = read_lora_popularity_signals(fp)
                    if sig.get("is_excluded") or sig.get("is_non_character_hint"):
                        continue
            except Exception:
                pass

        fam_label = resolve_sweep_family_display_label(fam)
        tree_path = _build_family_grouped_tree_path(rel_path, fam, fam_label, mod_lora=mod_lora)
        family_counts.setdefault(fam, {"key": fam, "label": fam_label, "count": 0})
        family_counts[fam]["count"] += 1

        items.append({
            "path": rel_path,
            "stem": stem,
            "family": fam,
            "family_label": fam_label,
            "tree_path": tree_path,
            "base_model": str(raw.get("base_model") or fam_label),
            "variant_badge": raw.get("variant_badge"),
            "primary_anchor": raw.get("primary_anchor"),
            "preferred": rel_path.lower() in pref_paths_low,
        })

    items.sort(key=lambda x: (x["family_label"].lower(), x["tree_path"].lower()))
    families = sorted(family_counts.values(), key=lambda f: f["label"].lower())
    enriched_pref = [
        {
            "path": p["path"],
            "family": p["family"],
            "family_label": resolve_sweep_family_display_label(p["family"]) if p["family"] else "",
            "stem": os.path.splitext(os.path.basename(p["path"]))[0],
        }
        for p in preferred
    ]
    return {
        "status": "success",
        "max_items": MAX_PREFERRED_SWEEP_LORAS,
        "max_per_family": MAX_PREFERRED_SWEEP_LORAS,
        "count": len(enriched_pref),
        "counts_by_family": count_preferred_sweep_loras_by_family(preferred),
        "preferred": enriched_pref,
        "families": families,
        "items": items,
    }

