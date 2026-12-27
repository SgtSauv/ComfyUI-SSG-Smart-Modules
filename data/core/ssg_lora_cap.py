# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_lora_cap.py
# Status: UNet/SDXL Regional Character LoRA Cap + Per-Hash Weight Override Store
# ==========================================================================

import json
import os
import threading
import time
from typing import Any, Dict, Optional, Tuple

REGIONAL_LORA_DEFAULT_WEIGHT = 0.90
REGIONAL_LORA_WEIGHT_CAPS = {
    2: 0.85,
    3: 0.75,
}
REGIONAL_LORA_WEIGHT_CAP_4PLUS = 0.65

# Exact UNet / SDXL family keys from data/core/matrix_data/image_unet.py
# plus canonical target_lora_key aliases ("sdxl", "pony").
# DiT / Flux / Krea / Moss / Lumina / SD3 / SD3.5 / AuraFlow / Qwen / Chroma / Z-Image
# are intentionally excluded and remain uncapped.
UNET_SDXL_CAP_FAMILIES = frozenset({
    "sd15",
    "sd2",
    "sdxl",
    "sdxl_base",
    "sdxl_turbo",
    "sdxl_lightning",
    "pony",
    "pony_v6",
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
})

_UNET_SDXL_CAP_PREFIXES = (
    "sd15_",
    "sd2_",
    "sd21",
    "sdxl_",
    "pony_",
    "illustrious_",
)

_LOCK_FLAG_KEYS = ("weight_locked", "user_locked", "lock_weight", "cap_override")
_OVERRIDES_FILENAME = "lora_weight_overrides.json"
_OVERRIDES_LOCK = threading.RLock()
_OVERRIDES_CACHE: Dict[str, Any] = {
    "path": None,
    "mtime": None,
    "size": None,
    "data": {},
}


def _normalize_family_token(value: Optional[str]) -> str:
    return str(value or "").strip().lower()


def is_unet_sdxl_cap_family(
    model_family: Optional[str] = None,
    architecture: Optional[str] = None,
) -> bool:
    """
    Return True ONLY for UNet/SDXL-based model families where multi-cast
    regional character LoRA stacking requires weight capping.

    DiT, Flux, Krea, Moss, Lumina, SD3/SD3.5, AuraFlow, Qwen, Chroma,
    Z-Image, and unknown/unfiltered families return False (uncapped).
    """
    for candidate in (model_family, architecture):
        raw = _normalize_family_token(candidate)
        if not raw or raw in ("unfiltered", "unknown", "auto", "none"):
            continue
        if raw in UNET_SDXL_CAP_FAMILIES:
            return True
        if any(raw.startswith(prefix) for prefix in _UNET_SDXL_CAP_PREFIXES):
            return True
        return False
    return False


def _extract_entry_family(entry: Optional[dict]) -> str:
    if not isinstance(entry, dict):
        return ""
    for key in ("model_family", "family_key", "architecture", "target_model", "inferred_family"):
        val = _normalize_family_token(entry.get(key))
        if val and val not in ("unfiltered", "unknown", "auto", "none"):
            return val
    return ""


def get_regional_lora_weight_cap(
    regional_lora_count: int,
    *,
    model_family: Optional[str] = None,
    architecture: Optional[str] = None,
) -> Optional[float]:
    """
    Return max allowed model/clip weight for regional character LoRAs based
    on active regional LoRA count (NOT raw cast_count), scoped strictly to
    UNet/SDXL-based model families.

    UNet/SDXL families:
      1 (or 0) LoRA -> None (untouched; 0.90 stays 0.90)
      2 LoRAs       -> 0.85
      3 LoRAs       -> 0.75
      4+ LoRAs      -> 0.65

    Non-UNet families (DiT, Flux, Krea, Moss, Lumina, SD3/SD3.5, AuraFlow,
    Qwen, Chroma, Z-Image, etc.) -> None (completely uncapped).
    """
    if not is_unet_sdxl_cap_family(model_family=model_family, architecture=architecture):
        return None
    try:
        count = int(regional_lora_count or 0)
    except (TypeError, ValueError):
        return None
    if count < 2:
        return None
    if count in REGIONAL_LORA_WEIGHT_CAPS:
        return float(REGIONAL_LORA_WEIGHT_CAPS[count])
    return float(REGIONAL_LORA_WEIGHT_CAP_4PLUS)


def is_regional_lora_weight_locked(entry: Optional[dict]) -> bool:
    """Return True when an explicit user-lock override flag is set."""
    if not isinstance(entry, dict):
        return False
    return any(bool(entry.get(key)) for key in _LOCK_FLAG_KEYS)


def is_character_lora_entry(entry: Optional[dict]) -> bool:
    """
    Return True when a regional LoRA entry represents a character/subject LoRA.
    Entries missing classification default to character. Non-character LoRAs
    (style, aesthetic, detail, pose, clothing, lighting, concept) stay untouched.
    """
    if not isinstance(entry, dict):
        return True
    cls_val = str(entry.get("classification") or "").strip().lower()
    if not cls_val:
        return True
    if cls_val in ("subject/character", "character", "subject"):
        return True
    return any(tok in cls_val for tok in ("character", "subject"))


def count_active_regional_loras(entries) -> int:
    """Count enabled, non-empty regional LoRA entries in a stack or map."""
    if isinstance(entries, dict):
        items = list(entries.values())
    elif isinstance(entries, (list, tuple)):
        items = list(entries)
    else:
        return 0
    count = 0
    for item in items:
        if not isinstance(item, dict) or not item.get("enabled", True):
            continue
        name = str(item.get("file") or item.get("name") or "").strip()
        if name and name != "None":
            count += 1
    return count


# ==========================================================================
# PER-LORA-HASH WEIGHT OVERRIDE PERSISTENCE (ComfyUI/user/ssg_suite/)
# ==========================================================================

def _normalize_hash_key(raw_hash: Optional[str]) -> str:
    clean = str(raw_hash or "").strip().lower()
    if not clean or len(clean) < 8:
        return ""
    return clean


def _resolve_user_ssg_dir() -> str:
    try:
        from ssg_prompt_core import get_user_ssg_dir
        return get_user_ssg_dir()
    except Exception:
        pass
    try:
        from .ssg_prompt_core import get_user_ssg_dir
        return get_user_ssg_dir()
    except Exception:
        pass
    try:
        import folder_paths as _fp
        get_user_fn = getattr(_fp, "get_user_directory", None)
        if callable(get_user_fn):
            ud = get_user_fn()
            if ud and str(ud).strip():
                return os.path.join(str(ud).strip(), "ssg_suite")
    except Exception:
        pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "_ssg_user_fallback")


def get_lora_weight_overrides_path(overrides_path: Optional[str] = None) -> str:
    if overrides_path and str(overrides_path).strip():
        return os.path.abspath(str(overrides_path).strip())
    return os.path.join(_resolve_user_ssg_dir(), _OVERRIDES_FILENAME)


def _compute_file_sha256_shared(file_path: str) -> Optional[str]:
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        from ssg_civitai_sidecar import compute_file_sha256
        return compute_file_sha256(file_path)
    except Exception:
        pass
    try:
        from .ssg_civitai_sidecar import compute_file_sha256
        return compute_file_sha256(file_path)
    except Exception:
        pass
    import hashlib
    try:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1048576), b""):
                sha256.update(chunk)
        return sha256.hexdigest().lower()
    except Exception:
        return None


def _resolve_lora_disk_path(
    lora_path: Optional[str] = None,
    lora_name: str = "",
    entry: Optional[dict] = None,
) -> Optional[str]:
    candidates = []
    if lora_path:
        candidates.append(str(lora_path).strip())
    if isinstance(entry, dict):
        for k in ("full_path", "path", "file_path"):
            v = entry.get(k)
            if v:
                candidates.append(str(v).strip())
    for cand in candidates:
        if cand and os.path.isfile(cand):
            return cand

    rel_name = str(lora_name or "").strip()
    if not rel_name and isinstance(entry, dict):
        rel_name = str(entry.get("file") or entry.get("name") or "").strip()
    if not rel_name or rel_name == "None":
        return None
    if os.path.isfile(rel_name):
        return rel_name

    try:
        import folder_paths as _fp
        fp = _fp.get_full_path("loras", rel_name)
        if fp and os.path.isfile(fp):
            return fp
        norm_rel = rel_name.replace("/", os.sep).replace("\\", os.sep)
        fp = _fp.get_full_path("loras", norm_rel)
        if fp and os.path.isfile(fp):
            return fp
    except Exception:
        pass
    return None


def resolve_lora_content_hash(
    entry: Optional[dict] = None,
    *,
    lora_hash: Optional[str] = None,
    lora_path: Optional[str] = None,
    lora_name: str = "",
    compute_if_missing: bool = True,
) -> Optional[str]:
    """
    Resolve a LoRA's content hash (lowercase SHA-256) reusing existing sidecar
    hash fields and ssg_civitai_sidecar.compute_file_sha256.
    """
    direct = _normalize_hash_key(lora_hash)
    if direct:
        return direct

    if isinstance(entry, dict):
        for k in ("hash", "sha256", "file_hash", "content_hash"):
            h = _normalize_hash_key(entry.get(k))
            if h:
                return h

    if not compute_if_missing:
        return None

    disk_path = _resolve_lora_disk_path(lora_path=lora_path, lora_name=lora_name, entry=entry)
    if not disk_path:
        return None

    digest = _compute_file_sha256_shared(disk_path)
    return _normalize_hash_key(digest) or None


def _normalize_override_record(raw_hash: str, raw_val: Any) -> Optional[dict]:
    clean_hash = _normalize_hash_key(raw_hash)
    if not clean_hash:
        return None
    if isinstance(raw_val, (int, float)) and not isinstance(raw_val, bool):
        w = float(raw_val)
        return {"hash": clean_hash, "model_weight": w, "clip_weight": w}
    if isinstance(raw_val, dict):
        raw_m = raw_val.get("model_weight", raw_val.get("weight"))
        if raw_m is None:
            return None
        try:
            m_w = float(raw_m)
        except (TypeError, ValueError):
            return None
        raw_c = raw_val.get("clip_weight", m_w)
        try:
            c_w = float(raw_c) if raw_c is not None else m_w
        except (TypeError, ValueError):
            c_w = m_w
        rec = {"hash": clean_hash, "model_weight": m_w, "clip_weight": c_w}
        if raw_val.get("name_hint"):
            rec["name_hint"] = str(raw_val["name_hint"])
        if raw_val.get("updated_at") is not None:
            rec["updated_at"] = raw_val["updated_at"]
        return rec
    return None


def _read_overrides_map_unlocked(target_path: str) -> Dict[str, dict]:
    norm_path = os.path.normcase(os.path.abspath(target_path))
    if not os.path.isfile(target_path):
        if _OVERRIDES_CACHE["path"] == norm_path:
            _OVERRIDES_CACHE["mtime"] = None
            _OVERRIDES_CACHE["size"] = None
            _OVERRIDES_CACHE["data"] = {}
        return {}

    try:
        st = os.stat(target_path)
        mtime = float(st.st_mtime)
        size = int(st.st_size)
    except OSError:
        return {}

    if (
        _OVERRIDES_CACHE["path"] == norm_path
        and _OVERRIDES_CACHE["mtime"] == mtime
        and _OVERRIDES_CACHE["size"] == size
    ):
        return _OVERRIDES_CACHE["data"]

    try:
        with open(target_path, "r", encoding="utf-8") as fh:
            raw_doc = json.load(fh)
    except Exception:
        return {}

    raw_map = {}
    if isinstance(raw_doc, dict):
        if isinstance(raw_doc.get("overrides"), dict):
            raw_map = raw_doc["overrides"]
        else:
            raw_map = {k: v for k, v in raw_doc.items() if k != "version"}

    cleaned: Dict[str, dict] = {}
    for k, v in raw_map.items():
        rec = _normalize_override_record(k, v)
        if rec is not None:
            cleaned[rec["hash"]] = rec

    _OVERRIDES_CACHE["path"] = norm_path
    _OVERRIDES_CACHE["mtime"] = mtime
    _OVERRIDES_CACHE["size"] = size
    _OVERRIDES_CACHE["data"] = cleaned
    return cleaned


def _atomic_write_overrides_unlocked(target_path: str, overrides_map: Dict[str, dict]) -> bool:
    parent = os.path.dirname(os.path.abspath(target_path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    serializable = {}
    for h_key, rec in overrides_map.items():
        entry_out = {
            "model_weight": round(float(rec["model_weight"]), 4),
            "clip_weight": round(float(rec["clip_weight"]), 4),
        }
        if rec.get("name_hint"):
            entry_out["name_hint"] = str(rec["name_hint"])
        if rec.get("updated_at") is not None:
            entry_out["updated_at"] = rec["updated_at"]
        serializable[h_key] = entry_out

    payload = {"version": 1, "overrides": serializable}
    tmp_path = f"{target_path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
        os.replace(tmp_path, target_path)
        st = os.stat(target_path)
        _OVERRIDES_CACHE["path"] = os.path.normcase(os.path.abspath(target_path))
        _OVERRIDES_CACHE["mtime"] = float(st.st_mtime)
        _OVERRIDES_CACHE["size"] = int(st.st_size)
        _OVERRIDES_CACHE["data"] = dict(overrides_map)
        return True
    except Exception as exc:
        print(f"[SSG LoRA Cap] Failed writing weight overrides to {target_path}: {exc}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return False


def load_lora_weight_overrides(overrides_path: Optional[str] = None) -> Dict[str, dict]:
    """Return a copy of all saved per-hash LoRA weight overrides."""
    target_path = get_lora_weight_overrides_path(overrides_path)
    with _OVERRIDES_LOCK:
        data = _read_overrides_map_unlocked(target_path)
        return {k: dict(v) for k, v in data.items()}


def get_lora_weight_override(
    lora_hash: Optional[str] = None,
    *,
    entry: Optional[dict] = None,
    lora_path: Optional[str] = None,
    lora_name: str = "",
    compute_hash: bool = True,
    overrides_path: Optional[str] = None,
) -> Optional[dict]:
    """Look up a saved per-hash weight override from the user directory."""
    target_path = get_lora_weight_overrides_path(overrides_path)
    with _OVERRIDES_LOCK:
        if not _read_overrides_map_unlocked(target_path):
            return None

    resolved_hash = resolve_lora_content_hash(
        entry=entry,
        lora_hash=lora_hash,
        lora_path=lora_path,
        lora_name=lora_name,
        compute_if_missing=compute_hash,
    )
    if not resolved_hash:
        return None

    with _OVERRIDES_LOCK:
        rec = _read_overrides_map_unlocked(target_path).get(resolved_hash)
        return dict(rec) if rec is not None else None


def save_lora_weight_override(
    model_weight: float,
    clip_weight: Optional[float] = None,
    *,
    lora_hash: Optional[str] = None,
    entry: Optional[dict] = None,
    lora_path: Optional[str] = None,
    lora_name: str = "",
    name_hint: str = "",
    overrides_path: Optional[str] = None,
) -> Optional[dict]:
    """Persist a user-adjusted character LoRA weight keyed by content hash."""
    resolved_hash = resolve_lora_content_hash(
        entry=entry,
        lora_hash=lora_hash,
        lora_path=lora_path,
        lora_name=lora_name,
        compute_if_missing=True,
    )
    if not resolved_hash:
        return None

    try:
        m_val = round(float(model_weight), 4)
    except (TypeError, ValueError):
        return None
    try:
        c_val = round(float(clip_weight if clip_weight is not None else m_val), 4)
    except (TypeError, ValueError):
        c_val = m_val

    hint = str(name_hint or "").strip()
    if not hint and lora_name:
        hint = os.path.splitext(os.path.basename(str(lora_name)))[0]
    elif not hint and isinstance(entry, dict):
        hint = str(entry.get("name") or entry.get("file") or "").strip()

    record = {
        "hash": resolved_hash,
        "model_weight": m_val,
        "clip_weight": c_val,
        "updated_at": round(time.time(), 3),
    }
    if hint:
        record["name_hint"] = hint

    target_path = get_lora_weight_overrides_path(overrides_path)
    with _OVERRIDES_LOCK:
        overrides_map = dict(_read_overrides_map_unlocked(target_path))
        overrides_map[resolved_hash] = record
        if not _atomic_write_overrides_unlocked(target_path, overrides_map):
            return None
    return dict(record)


def delete_lora_weight_override(
    lora_hash: Optional[str] = None,
    *,
    entry: Optional[dict] = None,
    lora_path: Optional[str] = None,
    lora_name: str = "",
    overrides_path: Optional[str] = None,
) -> bool:
    """Remove a saved per-hash weight override so automatic defaults resume."""
    resolved_hash = resolve_lora_content_hash(
        entry=entry,
        lora_hash=lora_hash,
        lora_path=lora_path,
        lora_name=lora_name,
        compute_if_missing=True,
    )
    if not resolved_hash:
        return False

    target_path = get_lora_weight_overrides_path(overrides_path)
    with _OVERRIDES_LOCK:
        overrides_map = dict(_read_overrides_map_unlocked(target_path))
        if resolved_hash not in overrides_map:
            return False
        overrides_map.pop(resolved_hash, None)
        return _atomic_write_overrides_unlocked(target_path, overrides_map)


def cap_regional_lora_weights(
    model_weight: Optional[float],
    clip_weight: Optional[float],
    regional_lora_count: int,
    *,
    entry: Optional[dict] = None,
    name: str = "",
    model_family: Optional[str] = None,
    architecture: Optional[str] = None,
    lora_hash: Optional[str] = None,
    lora_path: Optional[str] = None,
    overrides_path: Optional[str] = None,
    check_hash_override: bool = True,
    log_prefix: str = "[SSG LoRA Cap]",
) -> Tuple[float, float, bool]:
    """
    Resolve effective (model_weight, clip_weight) for a regional character LoRA:
      1. Explicit manual lock on current node/slot (`weight_locked` / `user_locked` / `lock_weight` / `cap_override`).
      2. Saved per-hash override from ComfyUI/user/ssg_suite/ (used as-is without re-capping).
      3. Automatic UNet/SDXL multi-cast default cap (2 -> 0.85, 3 -> 0.75, 4+ -> 0.65).
         Non-UNet families (DiT/Flux/Krea/Moss/SD3/Z-Image/etc.) stay uncapped.

    Returns (effective_model_weight, effective_clip_weight, was_clamped).
    """
    m_in = float(REGIONAL_LORA_DEFAULT_WEIGHT if model_weight is None else model_weight)
    c_in = float(m_in if clip_weight is None else clip_weight)

    if entry is not None:
        if is_regional_lora_weight_locked(entry):
            return m_in, c_in, False
        if not is_character_lora_entry(entry):
            return m_in, c_in, False

    if check_hash_override:
        saved_override = get_lora_weight_override(
            lora_hash=lora_hash,
            entry=entry,
            lora_path=lora_path,
            lora_name=name,
            compute_hash=True,
            overrides_path=overrides_path,
        )
        if saved_override is not None:
            return float(saved_override["model_weight"]), float(saved_override["clip_weight"]), False

    eff_family = model_family or architecture or _extract_entry_family(entry)
    cap = get_regional_lora_weight_cap(
        regional_lora_count,
        model_family=eff_family,
        architecture=architecture,
    )
    if cap is None:
        return m_in, c_in, False

    m_out = min(m_in, cap)
    c_out = min(c_in, cap)
    m_clamped = m_out < (m_in - 1e-9)
    c_clamped = c_out < (c_in - 1e-9)

    if not m_clamped and not c_clamped:
        return m_in, c_in, False

    label = str(name or "").strip()
    if not label and isinstance(entry, dict):
        label = str(entry.get("name") or entry.get("file") or "").strip()
    name_suffix = f" ({label})" if label else ""
    fam_suffix = f" [{eff_family}]" if eff_family else ""
    count_int = int(regional_lora_count)

    if m_clamped and c_clamped and abs(m_in - c_in) <= 1e-9 and abs(m_out - c_out) <= 1e-9:
        print(
            f"{log_prefix}{fam_suffix} {count_int} regional LoRAs -> clamping model/clip weight "
            f"{m_in:.2f} -> {m_out:.2f}{name_suffix}"
        )
    else:
        parts = []
        if m_clamped:
            parts.append(f"model {m_in:.2f} -> {m_out:.2f}")
        if c_clamped:
            parts.append(f"clip {c_in:.2f} -> {c_out:.2f}")
        print(
            f"{log_prefix}{fam_suffix} {count_int} regional LoRAs -> clamping {', '.join(parts)}{name_suffix}"
        )

    return m_out, c_out, True


def apply_regional_lora_weight_cap_to_stack(
    entries,
    *,
    regional_lora_count: Optional[int] = None,
    model_family: Optional[str] = None,
    architecture: Optional[str] = None,
    overrides_path: Optional[str] = None,
    check_hash_override: bool = True,
    log_prefix: str = "[SSG LoRA Cap]",
    mutate: bool = False,
):
    """
    Apply per-hash weight overrides and UNet/SDXL multi-cast regional character
    LoRA weight caps to every eligible entry in a regional LoRA list (idempotent).
    """
    if not isinstance(entries, list) or not entries:
        return entries

    count = (
        count_active_regional_loras(entries)
        if regional_lora_count is None
        else int(regional_lora_count or 0)
    )

    out = entries if mutate else []
    for item in entries:
        target = item if mutate else (dict(item) if isinstance(item, dict) else item)
        if isinstance(target, dict) and target.get("enabled", True):
            name = str(target.get("file") or target.get("name") or "").strip()
            if name and name != "None":
                raw_m = target.get("model_weight", target.get("weight", REGIONAL_LORA_DEFAULT_WEIGHT))
                raw_c = target.get("clip_weight", target.get("weight", raw_m))
                try:
                    m_val = float(REGIONAL_LORA_DEFAULT_WEIGHT if raw_m is None else raw_m)
                except (TypeError, ValueError):
                    m_val = REGIONAL_LORA_DEFAULT_WEIGHT
                try:
                    c_val = float(m_val if raw_c is None else raw_c)
                except (TypeError, ValueError):
                    c_val = m_val

                entry_locked = is_regional_lora_weight_locked(target)
                entry_is_char = is_character_lora_entry(target)
                saved_ov = None
                if check_hash_override and not entry_locked and entry_is_char:
                    saved_ov = get_lora_weight_override(
                        entry=target,
                        lora_name=name,
                        compute_hash=True,
                        overrides_path=overrides_path,
                    )

                if saved_ov is not None:
                    target["model_weight"] = float(saved_ov["model_weight"])
                    target["clip_weight"] = float(saved_ov["clip_weight"])
                    if "str" in target:
                        target["str"] = float(saved_ov["model_weight"])
                    if "clip" in target:
                        target["clip"] = float(saved_ov["clip_weight"])
                    target["hash"] = saved_ov["hash"]
                    target["weight_override_source"] = "user_hash_override"
                    target.pop("weight_cap_applied", None)
                else:
                    eff_family = model_family or architecture or _extract_entry_family(target)
                    eff_m, eff_c, clamped = cap_regional_lora_weights(
                        m_val,
                        c_val,
                        count,
                        entry=target,
                        name=str(target.get("name") or target.get("file") or "").strip(),
                        model_family=eff_family,
                        architecture=architecture,
                        overrides_path=overrides_path,
                        check_hash_override=False,
                        log_prefix=log_prefix,
                    )
                    if clamped:
                        target.setdefault("raw_model_weight", m_val)
                        target.setdefault("raw_clip_weight", c_val)
                        target["model_weight"] = eff_m
                        target["clip_weight"] = eff_c
                        if "str" in target:
                            target["str"] = eff_m
                        if "clip" in target:
                            target["clip"] = eff_c
                        target["weight_cap_applied"] = get_regional_lora_weight_cap(
                            count,
                            model_family=eff_family,
                            architecture=architecture,
                        )
                        if eff_family:
                            target["weight_cap_family"] = eff_family
        if not mutate:
            out.append(target)
    return out

