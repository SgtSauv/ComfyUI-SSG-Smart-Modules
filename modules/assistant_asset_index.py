# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_asset_index.py
# Status: Lightweight Metadata-Only Asset Index & Incremental Delta Scanner
#         (Checkpoints, LoRAs, Diffusion Models, GGUF, Embeddings)
# ==========================================================================

from __future__ import annotations

import json
import os
import re
import sqlite3
import struct
import threading
import time
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import folder_paths
except ImportError:
    folder_paths = None

try:
    from ssg_prompt_core import get_user_ssg_dir
except ImportError:
    try:
        from data.core.ssg_prompt_core import get_user_ssg_dir
    except ImportError:
        def get_user_ssg_dir() -> str:
            if folder_paths is not None:
                get_user_fn = getattr(folder_paths, "get_user_directory", None)
                if callable(get_user_fn):
                    cand = get_user_fn()
                    if cand and str(cand).strip():
                        return os.path.join(os.path.abspath(str(cand).strip()), "ssg_suite")
                attr_user = getattr(folder_paths, "user_directory", None)
                if attr_user and str(attr_user).strip():
                    return os.path.join(os.path.abspath(str(attr_user).strip()), "ssg_suite")
                base_path = getattr(folder_paths, "base_path", None)
                if base_path and str(base_path).strip() and os.path.isdir(str(base_path).strip()):
                    return os.path.join(os.path.abspath(str(base_path).strip()), "user", "ssg_suite")
            import tempfile
            return os.path.join(tempfile.gettempdir(), "ssg_suite_standalone")

try:
    from ssg_model_matrix import SSG_MODEL_MATRIX
except ImportError:
    try:
        from data.core.ssg_model_matrix import SSG_MODEL_MATRIX
    except ImportError:
        SSG_MODEL_MATRIX = {}

try:
    from ssg_civitai_sidecar import get_lora_manager_folder_roots
except ImportError:
    try:
        from data.core.ssg_civitai_sidecar import get_lora_manager_folder_roots
    except ImportError:
        def get_lora_manager_folder_roots(*_args, **_kwargs) -> list:
            return []

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

ASSET_EXTENSIONS = (".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf", ".sft")
MAX_SAFETENSORS_HEADER_BYTES = 16 * 1024 * 1024

FOLDER_TYPE_MAP: Tuple[Tuple[str, str], ...] = (
    ("checkpoints", "checkpoint"),
    ("loras", "lora"),
    ("diffusion_models", "diffusion_model"),
    ("unet", "diffusion_model"),
    ("unet_gguf", "diffusion_model"),
    ("embeddings", "embedding"),
)

_ILLUSTRIOUS_HINTS = (
    "illustrious", "ilxl", "illuxl", "noobai", "noob", "animagine",
    "wainsfw", "wai_nsfw", "hassaku", "rouwei", "chenkin", "janku",
    "plantmilk", "amanatsu", "konpa", "raemu", "obsession",
    "miaomiao", "ilustmix", "prefectillustrious", "prefect_illustrious",
    "novaanime", "nova_anime", "nova3dcg", "nova_3dcg", "kohaku",
    "derbypie", "sweetpie", "applepie", "cherrypie", "illustrious_pie",
)
_ILLUSTRIOUS_BOUNDARY_RE = re.compile(r"(?:^|[^a-z0-9])(?:wai|il)(?:[^a-z0-9]|$)", re.IGNORECASE)


def get_asset_index_db_path() -> str:
    """Resolves persistent SQLite index path inside user/ssg_suite/telemetry/."""
    return os.path.join(get_user_ssg_dir(), "telemetry", "assistant_asset_index.sqlite")


def read_safetensors_metadata_only(file_path: str) -> Dict[str, Any]:
    """
    Reads ONLY the JSON header's `__metadata__` dict from a `.safetensors` file.
    Strictly reads the 8-byte header size + JSON header; NEVER loads tensor weights.
    """
    if not file_path or not file_path.lower().endswith(".safetensors"):
        return {}
    try:
        with open(file_path, "rb") as fh:
            len_bytes = fh.read(8)
            if len(len_bytes) < 8:
                return {}
            header_len = struct.unpack("<Q", len_bytes)[0]
            if header_len <= 0 or header_len > MAX_SAFETENSORS_HEADER_BYTES:
                return {}
            raw_header = fh.read(header_len)
        header = json.loads(raw_header.decode("utf-8", errors="replace"))
        if isinstance(header, dict):
            meta = header.get("__metadata__")
            if isinstance(meta, dict):
                return meta
    except Exception:
        pass
    return {}


def _dedupe_clean_strings(items: Iterable[Any], limit: int = 24) -> List[str]:
    out: List[str] = []
    seen = set()
    for item in items:
        s = str(item or "").strip()
        if not s:
            continue
        low = s.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(s)
        if len(out) >= limit:
            break
    return out


def _split_csv_or_list(raw: Any) -> List[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        vals: List[str] = []
        for entry in raw:
            if isinstance(entry, str):
                vals.extend(p.strip() for p in entry.split(",") if p.strip())
            elif entry is not None:
                vals.append(str(entry).strip())
        return vals
    if isinstance(raw, str):
        s = raw.strip()
        if not s or s in ("[]", "{}", "null", "None"):
            return []
        if s.startswith("["):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return _split_csv_or_list(parsed)
            except Exception:
                pass
        return [p.strip() for p in re.split(r"[,;\n]+", s) if p.strip()]
    return []


def _extract_top_tags_from_frequency(raw_freq: Any, top_n: int = 12) -> List[str]:
    if not raw_freq:
        return []
    data = raw_freq
    if isinstance(raw_freq, str):
        try:
            data = json.loads(raw_freq)
        except Exception:
            return []
    if not isinstance(data, dict):
        return []
    counts: Dict[str, int] = {}
    for k, sub in data.items():
        if isinstance(sub, dict):
            for tag, cnt in sub.items():
                t = str(tag or "").strip()
                if not t:
                    continue
                try:
                    counts[t] = counts.get(t, 0) + int(cnt)
                except Exception:
                    counts[t] = counts.get(t, 0) + 1
        else:
            t = str(k or "").strip()
            if t:
                try:
                    counts[t] = counts.get(t, 0) + int(sub)
                except Exception:
                    counts[t] = counts.get(t, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [k for k, _ in ranked[:top_n]]


def read_paired_sidecars(file_path: str) -> Dict[str, Any]:
    """
    Reads paired `.txt` / `.json` / `.metadata.json` / `.civitai.info` sidecars next to a model file.
    """
    stem, _ = os.path.splitext(file_path)
    triggers: List[str] = []
    tags: List[str] = []
    description_parts: List[str] = []
    base_model = ""
    sidecar_sig_parts: List[str] = []

    json_candidates = (
        f"{stem}.metadata.json",
        f"{file_path}.metadata.json",
        f"{stem}.civitai.info",
        f"{stem}.json",
    )
    for jpath in json_candidates:
        if not os.path.isfile(jpath):
            continue
        try:
            st = os.stat(jpath)
            sidecar_sig_parts.append(f"{os.path.basename(jpath)}:{int(st.st_mtime)}:{int(st.st_size)}")
            if st.st_size > 2 * 1024 * 1024:
                continue
            with open(jpath, "r", encoding="utf-8", errors="ignore") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                continue
            civ = data.get("civitai") if isinstance(data.get("civitai"), dict) else {}
            model_blk = data.get("model") if isinstance(data.get("model"), dict) else {}
            civ_model = civ.get("model") if isinstance(civ.get("model"), dict) else {}

            for src in (data, civ):
                for key in ("trainedWords", "trained_words", "triggers", "trigger_words", "activation text", "activation_text"):
                    triggers.extend(_split_csv_or_list(src.get(key)))
                for key in ("tags", "model_tags"):
                    tags.extend(_split_csv_or_list(src.get(key)))
                if not base_model:
                    bm = src.get("baseModel") or src.get("base_model") or src.get("sd version") or src.get("arch")
                    if isinstance(bm, str) and bm.strip():
                        base_model = bm.strip()
                desc = src.get("description") or src.get("notes") or src.get("modelDescription")
                if isinstance(desc, str) and desc.strip():
                    clean_desc = re.sub(r"<[^>]+>", " ", desc)
                    clean_desc = re.sub(r"\s+", " ", clean_desc).strip()
                    if clean_desc:
                        description_parts.append(clean_desc[:320])
            for mblk in (model_blk, civ_model):
                tags.extend(_split_csv_or_list(mblk.get("tags")))
                if not base_model:
                    bm = mblk.get("baseModel") or mblk.get("base_model")
                    if isinstance(bm, str) and bm.strip():
                        base_model = bm.strip()
        except Exception:
            continue

    for tpath in (f"{stem}.txt", f"{stem}.triggers.txt"):
        if not os.path.isfile(tpath):
            continue
        try:
            st = os.stat(tpath)
            sidecar_sig_parts.append(f"{os.path.basename(tpath)}:{int(st.st_mtime)}:{int(st.st_size)}")
            if st.st_size > 256 * 1024:
                continue
            with open(tpath, "r", encoding="utf-8", errors="ignore") as fh:
                raw_txt = fh.read().strip()
            if not raw_txt:
                continue
            lines = [ln.strip() for ln in raw_txt.splitlines() if ln.strip()]
            if len(lines) == 1 and len(lines[0]) <= 240:
                triggers.extend(_split_csv_or_list(lines[0]))
            else:
                for ln in lines[:8]:
                    low_ln = ln.lower()
                    if low_ln.startswith(("trigger:", "triggers:", "activation:", "tags:")):
                        triggers.extend(_split_csv_or_list(ln.split(":", 1)[1]))
                    elif low_ln.startswith(("base:", "base_model:", "family:")):
                        if not base_model:
                            base_model = ln.split(":", 1)[1].strip()
                    else:
                        description_parts.append(ln[:240])
        except Exception:
            continue

    return {
        "triggers": _dedupe_clean_strings(triggers, limit=20),
        "tags": _dedupe_clean_strings(tags, limit=24),
        "description": " ".join(description_parts)[:400].strip(),
        "base_model": base_model,
        "sidecar_sig": "|".join(sidecar_sig_parts),
    }


def detect_asset_family(rel_path: str, base_model: str = "", header_meta: Optional[Dict[str, Any]] = None) -> str:
    """Infers normalized SSG model family from base_model, safetensors __metadata__, and relative path."""
    meta = header_meta if isinstance(header_meta, dict) else {}
    probe_parts = [
        base_model,
        meta.get("modelspec.architecture"),
        meta.get("ss_base_model_version"),
        meta.get("ss_sd_model_name"),
        meta.get("ss_network_module"),
        rel_path,
    ]
    probe = " | ".join(str(p).strip() for p in probe_parts if p and str(p).strip()).lower().replace("\\", "/")
    if not probe:
        return "unknown"

    if any(tok in probe for tok in _ILLUSTRIOUS_HINTS) or _ILLUSTRIOUS_BOUNDARY_RE.search(probe):
        return "illustrious"
    if any(tok in probe for tok in ("pony", "pdxl", "autismmix")):
        return "pony"
    if "krea" in probe:
        return "krea"
    if "chroma" in probe:
        return "chroma"
    if "flux" in probe:
        return "flux"
    if "z_image" in probe or "z-image" in probe or "zimage" in probe:
        return "z_image"
    if "qwen" in probe:
        return "qwen"
    if "wan2" in probe or "wan_2" in probe or "wan-2" in probe:
        return "wan"
    if "hunyuan" in probe:
        return "hunyuan"
    if "sd3" in probe or "sd_3" in probe or "stable-diffusion-3" in probe:
        return "sd3"
    if any(tok in probe for tok in ("sdxl", "xl_", "_xl", "xl/", "/xl", "juggernautxl", "realvisxl")):
        return "sdxl_base"
    if any(tok in probe for tok in ("sd15", "sd_1.5", "sd 1.5", "v1-5", "sd1.5", "stable-diffusion-v1")):
        return "sd15"

    for fam_key, spec in (SSG_MODEL_MATRIX or {}).items():
        fk = str(fam_key or "").strip().lower()
        if not fk or fk == "sdxl_base":
            continue
        for kw in (getattr(spec, "sniff_keywords", None) or ()):
            k = str(kw or "").strip().lower()
            if not k:
                continue
            if len(k) <= 3:
                if re.search(rf"(?:^|[^a-z0-9]){re.escape(k)}(?:[^a-z0-9]|$)", probe):
                    return "illustrious" if fk.startswith("illustrious") else fk
            elif k in probe:
                return "illustrious" if fk.startswith("illustrious") else fk
    return "unknown"


def discover_configured_asset_roots(custom_roots: Optional[Dict[str, Sequence[str]]] = None) -> List[Tuple[str, str]]:
    """
    Returns deduplicated (asset_type, existing_root_dir) tuples from ComfyUI folder_paths
    (and optional ComfyUI-Lora-Manager roots). If `custom_roots` is provided, scans ONLY those roots.
    """
    pairs: List[Tuple[str, str]] = []
    seen = set()

    def _add(asset_type: str, folder: str) -> None:
        if not folder or not os.path.isdir(folder):
            return
        norm = (asset_type, os.path.normcase(os.path.normpath(os.path.abspath(folder))))
        if norm not in seen:
            seen.add(norm)
            pairs.append((asset_type, os.path.normpath(os.path.abspath(folder))))

    if custom_roots is not None:
        for atype, dirs in custom_roots.items():
            for d in (dirs or ()):
                _add(str(atype), str(d))
        return pairs

    if folder_paths is not None and hasattr(folder_paths, "get_folder_paths"):
        for folder_key, atype in FOLDER_TYPE_MAP:
            try:
                for d in (folder_paths.get_folder_paths(folder_key) or ()):
                    _add(atype, d)
            except Exception:
                continue

    for lm_kind, atype in (("checkpoints", "checkpoint"), ("loras", "lora"), ("unet", "diffusion_model"), ("embeddings", "embedding")):
        try:
            for d in (get_lora_manager_folder_roots(lm_kind) or ()):
                _add(atype, d)
        except Exception:
            continue

    return pairs


def _compute_sidecar_signature(file_path: str) -> str:
    """Fast stat-only signature of paired sidecars so delta scan catches sidecar edits."""
    stem, _ = os.path.splitext(file_path)
    parts: List[str] = []
    for cand in (
        f"{stem}.metadata.json",
        f"{file_path}.metadata.json",
        f"{stem}.civitai.info",
        f"{stem}.json",
        f"{stem}.txt",
        f"{stem}.triggers.txt",
    ):
        try:
            st = os.stat(cand)
            parts.append(f"{os.path.basename(cand)}:{int(st.st_mtime)}:{int(st.st_size)}")
        except OSError:
            continue
    return "|".join(parts)


class AssistantAssetIndex:
    """
    Compact SQLite metadata index for ComfyUI checkpoints, LoRAs, diffusion models, and embeddings.
    Designed for ~7,000+ files with fast incremental delta checks (skips unchanged files by
    mtime + size_bytes + sidecar stat signature) and zero weight loading.
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path or get_asset_index_db_path()
        self._lock = threading.RLock()
        self._scanning = False
        self._last_scan_stats: Dict[str, Any] = {
            "total": 0,
            "added": 0,
            "updated": 0,
            "skipped": 0,
            "removed": 0,
            "elapsed_ms": 0.0,
            "last_scan_ts": 0.0,
            "scanning": False,
        }

    @property
    def db_path(self) -> str:
        return self._db_path

    def _connect(self, create_dir: bool = True) -> sqlite3.Connection:
        if create_dir:
            parent = os.path.dirname(os.path.abspath(self._db_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
        conn = sqlite3.connect(self._db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS assets (
                file_path TEXT PRIMARY KEY,
                asset_type TEXT NOT NULL,
                name TEXT NOT NULL,
                rel_path TEXT NOT NULL,
                family TEXT NOT NULL,
                base_model TEXT NOT NULL,
                triggers_json TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                description TEXT NOT NULL,
                search_text TEXT NOT NULL,
                mtime REAL NOT NULL,
                size_bytes INTEGER NOT NULL,
                sidecar_sig TEXT NOT NULL DEFAULT ''
            );
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_family ON assets(family);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_rel ON assets(rel_path);")
        return conn

    def _extract_file_record(
        self, file_path: str, rel_path: str, asset_type: str, mtime: float, size_bytes: int
    ) -> Dict[str, Any]:
        header_meta = read_safetensors_metadata_only(file_path)
        sidecar = read_paired_sidecars(file_path)

        triggers: List[str] = list(sidecar.get("triggers") or [])
        tags: List[str] = list(sidecar.get("tags") or [])
        desc_parts: List[str] = [sidecar["description"]] if sidecar.get("description") else []
        base_model = str(sidecar.get("base_model") or "").strip()

        if header_meta:
            for key in ("modelspec.trigger_phrase", "ss_trigger_word", "trigger_word", "activation_text"):
                triggers.extend(_split_csv_or_list(header_meta.get(key)))
            freq_tags = _extract_top_tags_from_frequency(header_meta.get("ss_tag_frequency"), top_n=10)
            tags.extend(freq_tags)
            if not triggers and freq_tags:
                triggers.extend(freq_tags[:4])
            if not base_model:
                for key in ("modelspec.architecture", "ss_base_model_version", "ss_sd_model_name"):
                    val = str(header_meta.get(key) or "").strip()
                    if val:
                        base_model = val
                        break
            for key in ("modelspec.title", "modelspec.description", "ss_output_name"):
                val = str(header_meta.get(key) or "").strip()
                if val:
                    desc_parts.append(val[:240])

        clean_triggers = _dedupe_clean_strings(triggers, limit=20)
        clean_tags = _dedupe_clean_strings(tags, limit=24)
        description = " ".join(p for p in desc_parts if p)[:420].strip()
        family = detect_asset_family(rel_path, base_model=base_model, header_meta=header_meta)
        name = os.path.splitext(os.path.basename(file_path))[0]
        rel_norm = rel_path.replace("\\", "/")
        search_text = " ".join(
            p for p in (name, rel_norm, asset_type, family, base_model, " ".join(clean_triggers), " ".join(clean_tags), description)
            if p
        ).lower()

        return {
            "file_path": os.path.normcase(os.path.abspath(file_path)),
            "asset_type": asset_type,
            "name": name,
            "rel_path": rel_norm,
            "family": family,
            "base_model": base_model,
            "triggers_json": json.dumps(clean_triggers, ensure_ascii=False),
            "tags_json": json.dumps(clean_tags, ensure_ascii=False),
            "description": description,
            "search_text": search_text,
            "mtime": float(mtime),
            "size_bytes": int(size_bytes),
            "sidecar_sig": str(sidecar.get("sidecar_sig") or ""),
        }

    _UPSERT_SQL = (
        "INSERT OR REPLACE INTO assets ("
        "file_path, asset_type, name, rel_path, family, base_model, "
        "triggers_json, tags_json, description, search_text, mtime, size_bytes, sidecar_sig"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )

    def delta_scan(
        self,
        custom_roots: Optional[Dict[str, Sequence[str]]] = None,
        force_full: bool = False,
    ) -> Dict[str, Any]:
        """Incrementally scans model/LoRA directories, skipping unchanged files by mtime + size_bytes."""
        with self._lock:
            if self._scanning:
                return dict(self._last_scan_stats, scanning=True)
            self._scanning = True

        t0 = time.perf_counter()
        added = updated = skipped = removed = total = 0
        try:
            roots = discover_configured_asset_roots(custom_roots=custom_roots)
            conn = self._connect(create_dir=True)
            try:
                existing: Dict[str, Tuple[float, int, str, str]] = {}
                for row in conn.execute("SELECT file_path, mtime, size_bytes, sidecar_sig, asset_type FROM assets"):
                    existing[row["file_path"]] = (
                        float(row["mtime"]), int(row["size_bytes"]),
                        str(row["sidecar_sig"] or ""), str(row["asset_type"] or ""),
                    )

                seen_paths = set()
                batch_upsert: List[Tuple[Any, ...]] = []
                for asset_type, root_dir in roots:
                    if not os.path.isdir(root_dir):
                        continue
                    for dirpath, _dirnames, filenames in os.walk(root_dir):
                        for fname in filenames:
                            if not fname.lower().endswith(ASSET_EXTENSIONS):
                                continue
                            full_path = os.path.join(dirpath, fname)
                            norm_key = os.path.normcase(os.path.abspath(full_path))
                            if norm_key in seen_paths:
                                continue
                            try:
                                st = os.stat(full_path)
                            except OSError:
                                continue
                            seen_paths.add(norm_key)
                            mtime, size_bytes = float(st.st_mtime), int(st.st_size)
                            sc_sig = _compute_sidecar_signature(full_path)
                            prev = existing.get(norm_key)
                            if (
                                not force_full
                                and prev is not None
                                and abs(prev[0] - mtime) < 1e-3
                                and prev[1] == size_bytes
                                and prev[2] == sc_sig
                                and prev[3] == asset_type
                            ):
                                skipped += 1
                                continue

                            rel_path = os.path.relpath(full_path, root_dir).replace("\\", "/")
                            rec = self._extract_file_record(full_path, rel_path, asset_type, mtime, size_bytes)
                            batch_upsert.append((
                                rec["file_path"], rec["asset_type"], rec["name"], rec["rel_path"],
                                rec["family"], rec["base_model"], rec["triggers_json"], rec["tags_json"],
                                rec["description"], rec["search_text"], rec["mtime"], rec["size_bytes"],
                                rec["sidecar_sig"],
                            ))
                            if prev is None:
                                added += 1
                            else:
                                updated += 1
                            if len(batch_upsert) >= 250:
                                conn.executemany(self._UPSERT_SQL, batch_upsert)
                                conn.commit()
                                batch_upsert.clear()

                if batch_upsert:
                    conn.executemany(self._UPSERT_SQL, batch_upsert)

                stale_keys = [k for k in existing.keys() if k not in seen_paths]
                if stale_keys:
                    for i in range(0, len(stale_keys), 400):
                        chunk = stale_keys[i:i + 400]
                        conn.execute(f"DELETE FROM assets WHERE file_path IN ({','.join('?' for _ in chunk)})", chunk)
                    removed = len(stale_keys)

                conn.commit()
                row_cnt = conn.execute("SELECT COUNT(*) AS c FROM assets").fetchone()
                total = int(row_cnt["c"]) if row_cnt else 0
            finally:
                conn.close()
        finally:
            stats = {
                "ok": True, "total": total, "added": added, "updated": updated,
                "skipped": skipped, "removed": removed,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "last_scan_ts": time.time(), "scanning": False, "db_path": self._db_path,
            }
            with self._lock:
                self._scanning = False
                self._last_scan_stats = stats
        return dict(stats)

    def start_background_delta_scan(self, custom_roots: Optional[Dict[str, Sequence[str]]] = None) -> bool:
        with self._lock:
            if self._scanning:
                return False

        def _worker() -> None:
            try:
                stats = self.delta_scan(custom_roots=custom_roots)
                print(
                    f"{AW_BLUE}[SSG Asset Index]{AW_RESET} Delta scan complete: "
                    f"{stats['total']} assets (+{stats['added']} added, ~{stats['updated']} updated, "
                    f"{stats['skipped']} unchanged, -{stats['removed']} pruned) in {stats['elapsed_ms']}ms."
                )
            except Exception as exc:
                print(f"{AW_BLUE}[SSG Asset Index Warning]{AW_RESET} Background scan failed: {exc}")

        th = threading.Thread(target=_worker, name="SSG-Asset-Delta-Scan", daemon=True)
        th.start()
        return True

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            stats = dict(self._last_scan_stats)
            stats["scanning"] = self._scanning
            stats["db_path"] = self._db_path
        counts_by_type: Dict[str, int] = {}
        total = stats.get("total", 0)
        if os.path.isfile(self._db_path):
            try:
                conn = self._connect(create_dir=False)
                try:
                    for row in conn.execute("SELECT asset_type, COUNT(*) AS c FROM assets GROUP BY asset_type"):
                        counts_by_type[str(row["asset_type"])] = int(row["c"])
                    total = sum(counts_by_type.values())
                finally:
                    conn.close()
            except Exception:
                pass
        stats["total"] = total
        stats["by_type"] = counts_by_type
        return stats

    def search(
        self,
        query: str = "",
        asset_type: str = "all",
        family: str = "",
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Searches indexed assets by tokens, asset_type, and model family."""
        if not os.path.isfile(self._db_path):
            return []
        clean_type = str(asset_type or "all").strip().lower()
        type_aliases = {
            "checkpoints": "checkpoint",
            "model": "model_any",
            "models": "model_any",
            "loras": "lora",
            "unet": "diffusion_model",
            "diffusion_models": "diffusion_model",
            "diffusion": "diffusion_model",
            "gguf": "diffusion_model",
            "embeddings": "embedding",
        }
        clean_type = type_aliases.get(clean_type, clean_type)

        clean_fam = str(family or "").strip().lower()
        if clean_fam.startswith("illustrious"):
            clean_fam = "illustrious"
        elif clean_fam in ("sdxl", "sdxl_1.0"):
            clean_fam = "sdxl_base"
        elif clean_fam in ("all", "any", "auto", "none", "unknown"):
            clean_fam = ""

        tokens = [t.strip().lower() for t in re.split(r"[\s,/]+", str(query or "").strip()) if t.strip()]
        cap = max(1, min(50, int(limit or 10)))

        clauses: List[str] = []
        params: List[Any] = []
        if clean_type and clean_type != "all":
            if clean_type == "model_any":
                clauses.append("asset_type IN ('checkpoint', 'diffusion_model')")
            else:
                clauses.append("asset_type = ?")
                params.append(clean_type)
        if clean_fam:
            clauses.append("(family = ? OR family LIKE ?)")
            params.extend([clean_fam, f"{clean_fam}%"])
        for tok in tokens[:8]:
            clauses.append("search_text LIKE ?")
            params.append(f"%{tok}%")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT asset_type, name, rel_path, family, base_model, triggers_json, tags_json, description, size_bytes "
            f"FROM assets {where_sql} LIMIT ?"
        )
        params.append(cap * 4)

        try:
            conn = self._connect(create_dir=False)
            try:
                rows = conn.execute(sql, params).fetchall()
            finally:
                conn.close()
        except Exception:
            return []

        q_low = str(query or "").strip().lower()
        results: List[Tuple[int, Dict[str, Any]]] = []
        for row in rows:
            name, rel = str(row["name"] or ""), str(row["rel_path"] or "")
            try:
                triggers = json.loads(row["triggers_json"] or "[]")
            except Exception:
                triggers = []
            try:
                tags = json.loads(row["tags_json"] or "[]")
            except Exception:
                tags = []

            score = 0
            n_low, r_low = name.lower(), rel.lower()
            if q_low:
                if n_low == q_low or r_low == q_low:
                    score += 100
                elif n_low.startswith(q_low):
                    score += 60
                elif q_low in n_low:
                    score += 40
                elif q_low in r_low:
                    score += 25
            for tok in tokens:
                if tok in n_low:
                    score += 15
                if any(tok in str(t).lower() for t in triggers):
                    score += 18
                if any(tok in str(t).lower() for t in tags):
                    score += 8
            if clean_fam and row["family"] == clean_fam:
                score += 12

            results.append((
                score,
                {
                    "asset_type": row["asset_type"],
                    "name": name,
                    "rel_path": rel,
                    "family": row["family"],
                    "base_model": row["base_model"],
                    "triggers": triggers[:8],
                    "tags": tags[:10],
                    "description": str(row["description"] or "")[:180],
                    "size_mb": round(float(row["size_bytes"] or 0) / (1024 * 1024), 1),
                },
            ))

        results.sort(key=lambda pair: (-pair[0], pair[1]["name"].lower()))
        return [item for _, item in results[:cap]]


_ASSET_INDEX_INSTANCE: Optional[AssistantAssetIndex] = None
_ASSET_INDEX_LOCK = threading.Lock()


def get_asset_index() -> AssistantAssetIndex:
    global _ASSET_INDEX_INSTANCE
    if _ASSET_INDEX_INSTANCE is None:
        with _ASSET_INDEX_LOCK:
            if _ASSET_INDEX_INSTANCE is None:
                _ASSET_INDEX_INSTANCE = AssistantAssetIndex()
    return _ASSET_INDEX_INSTANCE






