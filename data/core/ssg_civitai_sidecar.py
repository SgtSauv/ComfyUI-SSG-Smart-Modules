# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_civitai_sidecar.py
# Status: Just-In-Time On-Run SHA-256 Civitai Sidecar & Preview Fetcher
# ==========================================================================

import os
import glob
import json
import time
import hashlib
import sqlite3
import threading
import urllib.request
import urllib.error
from urllib.parse import urlparse

try:
    import folder_paths
except ImportError:
    folder_paths = None

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SSG-Smart-Modules/4.0"

_PREVIEW_EXTENSIONS = (
    ".preview.png", ".preview.jpg", ".preview.jpeg", ".preview.webp",
    ".preview.gif", ".preview.mp4", ".preview.webm",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm",
)
_VALID_MEDIA_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm")

_SHA256_CACHE: dict = {}
_CACHED_LM_SETTINGS = None
_CACHED_LM_SETTINGS_PATH = None
_CACHED_LM_SETTINGS_MTIME = None
_MISS_CACHE_LOCK = threading.Lock()


def _resolve_comfy_base_path() -> str:
    base_comfy = getattr(folder_paths, "base_path", None) if folder_paths is not None else None
    if not base_comfy:
        core_dir = os.path.dirname(os.path.abspath(__file__))
        base_comfy = os.path.abspath(os.path.join(core_dir, "..", "..", "..", ".."))
    return base_comfy


def _resolve_telemetry_dir() -> str:
    try:
        from ssg_prompt_core import get_user_ssg_dir
    except ImportError:
        from .ssg_prompt_core import get_user_ssg_dir
    return os.path.join(get_user_ssg_dir(), "telemetry")


def get_civitai_misses_path() -> str:
    return os.path.join(_resolve_telemetry_dir(), "civitai_hash_misses.json")


def get_lora_manager_root_dirs() -> list:
    """Returns existing ComfyUI-Lora-Manager install / user data directories."""
    base_comfy = _resolve_comfy_base_path()
    candidates = [
        os.path.join(base_comfy, "custom_nodes", "comfyui-lora-manager"),
        os.path.join(base_comfy, "custom_nodes", "ComfyUI-Lora-Manager"),
        os.path.join(base_comfy, "user", "default", "ComfyUI-Lora-Manager"),
        os.path.join(base_comfy, "user", "default", "comfyui-lora-manager"),
        os.path.join(base_comfy, "user", "ComfyUI-Lora-Manager"),
        os.path.join(base_comfy, "user", "comfyui-lora-manager"),
    ]
    roots = []
    seen = set()
    for c_dir in candidates:
        if os.path.isdir(c_dir):
            norm = os.path.normcase(os.path.normpath(os.path.abspath(c_dir)))
            if norm not in seen:
                seen.add(norm)
                roots.append(c_dir)
    return roots


def get_lora_manager_settings(force_reload: bool = False) -> dict:
    global _CACHED_LM_SETTINGS, _CACHED_LM_SETTINGS_PATH, _CACHED_LM_SETTINGS_MTIME

    base_comfy = _resolve_comfy_base_path()
    candidate_paths = [
        os.path.join(base_comfy, "custom_nodes", "comfyui-lora-manager", "settings.json"),
        os.path.join(base_comfy, "custom_nodes", "ComfyUI-Lora-Manager", "settings.json"),
        os.path.join(base_comfy, "user", "default", "ComfyUI-Lora-Manager", "settings.json"),
        os.path.join(base_comfy, "user", "default", "comfyui-lora-manager", "settings.json"),
        os.path.join(base_comfy, "user", "ComfyUI-Lora-Manager", "settings.json"),
        os.path.join(base_comfy, "user", "comfyui-lora-manager", "settings.json"),
    ]

    found_path = None
    for c_path in candidate_paths:
        if os.path.isfile(c_path):
            found_path = c_path
            break

    if found_path is not None:
        try:
            cur_mtime = os.path.getmtime(found_path)
        except OSError:
            cur_mtime = None

        if (
            not force_reload
            and _CACHED_LM_SETTINGS is not None
            and _CACHED_LM_SETTINGS_PATH == found_path
            and _CACHED_LM_SETTINGS_MTIME == cur_mtime
        ):
            return _CACHED_LM_SETTINGS

        try:
            with open(found_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            if isinstance(data, dict):
                _CACHED_LM_SETTINGS = data
                _CACHED_LM_SETTINGS_PATH = found_path
                _CACHED_LM_SETTINGS_MTIME = cur_mtime
                return _CACHED_LM_SETTINGS
        except Exception as e:
            print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Warning parsing {found_path}: {e}")

    _CACHED_LM_SETTINGS = {}
    _CACHED_LM_SETTINGS_PATH = None
    _CACHED_LM_SETTINGS_MTIME = None
    return _CACHED_LM_SETTINGS


def _collect_lm_paths_for_keys(lm_settings: dict, folder_keys: tuple, default_keys: tuple = (), other_keys: tuple = ()) -> list:
    raw_paths = []
    if not isinstance(lm_settings, dict):
        return raw_paths

    def _add_entry(val):
        if isinstance(val, str) and val.strip():
            raw_paths.append(val.strip())
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    raw_paths.append(item.strip())

    fp_block = lm_settings.get("folder_paths")
    if isinstance(fp_block, dict):
        for fk in (folder_keys if folder_keys else tuple(fp_block.keys())):
            _add_entry(fp_block.get(fk))

    libs = lm_settings.get("libraries")
    if isinstance(libs, dict):
        for lib in libs.values():
            if not isinstance(lib, dict):
                continue
            l_fp = lib.get("folder_paths")
            if isinstance(l_fp, dict):
                for fk in (folder_keys if folder_keys else tuple(l_fp.keys())):
                    _add_entry(l_fp.get(fk))

    for dk in default_keys:
        _add_entry(lm_settings.get(dk))

    other_roots = lm_settings.get("default_other_roots")
    if isinstance(other_roots, dict):
        for ok in (other_keys if other_keys else tuple(other_roots.keys())):
            _add_entry(other_roots.get(ok))

    unique, seen = [], set()
    for p in raw_paths:
        if not os.path.isdir(p):
            continue
        norm = os.path.normcase(os.path.normpath(os.path.abspath(p)))
        if norm not in seen:
            seen.add(norm)
            unique.append(os.path.normpath(p))
    return unique


def get_lora_manager_folder_roots(kind: str = None, lm_settings: dict = None) -> list:
    """Returns existing folder roots configured in ComfyUI-Lora-Manager for the given asset kind."""
    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    if not isinstance(lm_settings, dict) or not lm_settings:
        return []

    k = str(kind or "").strip().lower()
    if not k or k == "all":
        return _collect_lm_paths_for_keys(
            lm_settings, (), ("default_lora_root", "default_checkpoint_root", "default_unet_root", "default_embedding_root"), ()
        )
    if k in ("lora", "loras"):
        return _collect_lm_paths_for_keys(lm_settings, ("loras",), ("default_lora_root",))
    if k in ("checkpoint", "checkpoints"):
        return _collect_lm_paths_for_keys(lm_settings, ("checkpoints",), ("default_checkpoint_root",))
    if k in ("unet", "diffusion", "diffusion_model", "diffusion_models", "gguf", "unet_gguf"):
        return _collect_lm_paths_for_keys(
            lm_settings, ("unet", "diffusion_models", "unet_gguf", "checkpoints"), ("default_unet_root", "default_checkpoint_root")
        )
    if k in ("model", "models"):
        return _collect_lm_paths_for_keys(
            lm_settings, ("checkpoints", "unet", "diffusion_models", "unet_gguf"), ("default_checkpoint_root", "default_unet_root")
        )
    if k in ("vae", "audio_vae", "vae_approx"):
        return _collect_lm_paths_for_keys(lm_settings, ("vae",), other_keys=("vae",))
    if k in ("clip", "clip1", "clip2", "clip3", "text_encoder", "text_encoders"):
        return _collect_lm_paths_for_keys(lm_settings, ("text_encoders", "clip"), other_keys=("text_encoder",))
    if k in ("controlnet", "control_net"):
        return _collect_lm_paths_for_keys(lm_settings, ("controlnet",), other_keys=("controlnet",))
    if k in ("upscale", "upscaler", "upscale_models"):
        return _collect_lm_paths_for_keys(lm_settings, ("upscale_models",), other_keys=("upscaler",))
    if k in ("embedding", "embeddings"):
        return _collect_lm_paths_for_keys(lm_settings, ("embeddings",), ("default_embedding_root",))
    return _collect_lm_paths_for_keys(lm_settings, (k,))


def get_lora_manager_examples_dirs(lm_settings: dict = None) -> list:
    """Returns existing ComfyUI-Lora-Manager example_images directories."""
    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    candidates = []

    env_override = os.environ.get("SSG_LM_EXAMPLES_DIR", "").strip()
    if env_override:
        for part in env_override.split(os.pathsep):
            clean_part = part.strip()
            if clean_part:
                candidates.append(clean_part)

    if isinstance(lm_settings, dict):
        for key in ("example_images_path", "examples_path", "example_images_dir"):
            configured = lm_settings.get(key)
            if isinstance(configured, str) and configured.strip():
                candidates.append(configured.strip())
        libs = lm_settings.get("libraries")
        if isinstance(libs, dict):
            for lib in libs.values():
                if not isinstance(lib, dict):
                    continue
                lib_ex = lib.get("example_images_path")
                if isinstance(lib_ex, str) and lib_ex.strip():
                    candidates.append(lib_ex.strip())

    base_comfy = _resolve_comfy_base_path()
    for lm_root in get_lora_manager_root_dirs():
        candidates.append(os.path.join(lm_root, "examples"))
    candidates.append(os.path.join(base_comfy, "output", "lora_manager_examples"))

    unique, seen = [], set()
    for d in candidates:
        if not d or not os.path.isdir(d):
            continue
        norm = os.path.normcase(os.path.normpath(os.path.abspath(d)))
        if norm not in seen:
            seen.add(norm)
            unique.append(os.path.normpath(d))
    return unique


def get_lora_manager_allowed_media_roots(lm_settings: dict = None) -> list:
    """Returns normalized existing roots owned by ComfyUI-Lora-Manager for safe media serving."""
    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    raw = get_lora_manager_folder_roots(None, lm_settings=lm_settings) + get_lora_manager_examples_dirs(lm_settings=lm_settings)
    roots, seen = [], set()
    for p in raw:
        for variant in (os.path.abspath(p), os.path.realpath(p)):
            norm = os.path.normcase(os.path.normpath(variant))
            if norm not in seen:
                seen.add(norm)
                roots.append(norm)
    return roots


def is_path_within_roots(target_path: str, allowed_roots: list) -> bool:
    """Safely checks whether the resolved realpath of target_path resides inside any allowed root."""
    if not target_path or not allowed_roots:
        return False
    real_target = os.path.normcase(os.path.realpath(target_path))

    for root in allowed_roots:
        if not root:
            continue
        real_root = os.path.normcase(os.path.realpath(root))
        try:
            if os.path.commonpath([real_root, real_target]) == real_root:
                return True
        except ValueError:
            continue
    return False


_ALLOWED_CIVITAI_DOMAINS = ("civitai.com", "civitai.red")


def _url_origin(url: str):
    """Returns (scheme, hostname, effective_port) for http(s) URLs, else None."""
    try:
        parsed = urlparse(str(url or "").strip())
    except Exception:
        return None
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if scheme not in ("http", "https") or not host:
        return None
    try:
        port = parsed.port
    except ValueError:
        return None
    if port is None:
        port = 443 if scheme == "https" else 80
    return (scheme, host, port)


def is_allowed_civitai_url(url: str) -> bool:
    """Allows only HTTPS URLs targeting civitai.com / civitai.red or their subdomains."""
    origin = _url_origin(url)
    if not origin:
        return False
    scheme, host, _ = origin
    if scheme != "https":
        return False
    return any(host == d or host.endswith(f".{d}") for d in _ALLOWED_CIVITAI_DOMAINS)


class _StripAuthOnCrossOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Removes Authorization headers whenever urllib follows a cross-origin redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is None:
            return None
        old_origin = _url_origin(req.full_url)
        new_origin = _url_origin(new_req.full_url)
        if new_origin is None:
            raise urllib.error.HTTPError(
                newurl, code, f"Blocked redirect to unsupported URL scheme: {newurl}", headers, fp
            )
        if old_origin != new_origin:
            for hdr_dict in (new_req.headers, new_req.unredirected_hdrs):
                for key in list(hdr_dict.keys()):
                    if key.lower() == "authorization":
                        hdr_dict.pop(key, None)
        return new_req


def build_civitai_opener():
    """Builds a urllib opener that strips Authorization headers on cross-origin redirects."""
    return urllib.request.build_opener(_StripAuthOnCrossOriginRedirectHandler())


def get_civitai_domain(provider: str = "civitai", lm_settings: dict = None) -> str:
    clean_provider = str(provider or "").strip().lower()
    if clean_provider in ("civitai_red", "civitai.red"):
        return "civitai.red"
    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    if isinstance(lm_settings, dict):
        host = str(lm_settings.get("civitai_host") or "").strip().lower()
        if host == "civitai.red":
            return "civitai.red"
    return "civitai.com"


def get_civitai_api_key(lm_settings: dict = None) -> str:
    """Single shared reader for the optional Civitai API key from LoRA Manager settings."""
    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    if isinstance(lm_settings, dict):
        return str(lm_settings.get("civitai_api_key") or "").strip()
    return ""


def _build_civitai_headers(lm_settings: dict = None, accept: str = "application/json") -> dict:
    headers = {"User-Agent": _USER_AGENT}
    if accept:
        headers["Accept"] = accept
    api_key = get_civitai_api_key(lm_settings=lm_settings)
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def compute_file_sha256(file_path: str):
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        st = os.stat(file_path)
        cache_key = (os.path.normcase(os.path.abspath(file_path)), float(st.st_mtime), int(st.st_size))
        cached = _SHA256_CACHE.get(cache_key)
        if cached:
            return cached
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(1048576), b""):
                sha256.update(chunk)
        digest = sha256.hexdigest().lower()
        _SHA256_CACHE[cache_key] = digest
        return digest
    except Exception as e:
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Hash error on {file_path}: {e}")
        return None


def _atomic_write_json(target_path: str, payload) -> bool:
    tmp_path = f"{target_path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        parent = os.path.dirname(os.path.abspath(target_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, target_path)
        return True
    except Exception as e:
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Could not atomically write {target_path}: {e}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False


def _atomic_write_bytes(target_path: str, raw_bytes: bytes) -> bool:
    tmp_path = f"{target_path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        parent = os.path.dirname(os.path.abspath(target_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(tmp_path, "wb") as f:
            f.write(raw_bytes)
        os.replace(tmp_path, target_path)
        return True
    except Exception as e:
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Could not atomically write {target_path}: {e}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False


def load_civitai_hash_misses(misses_path: str = None) -> dict:
    path = misses_path or get_civitai_misses_path()
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def record_civitai_hash_miss(file_hash: str, domain: str = "", status: int = 404, misses_path: str = None) -> None:
    clean_hash = str(file_hash or "").strip().lower()
    if not clean_hash:
        return
    path = misses_path or get_civitai_misses_path()
    with _MISS_CACHE_LOCK:
        misses = load_civitai_hash_misses(path)
        misses[clean_hash] = {
            "status": int(status),
            "domain": str(domain or ""),
            "timestamp": float(time.time()),
        }
        _atomic_write_json(path, misses)


def find_local_metadata_sidecar(file_path: str):
    if not file_path or not isinstance(file_path, str):
        return None
    base_stem, _ = os.path.splitext(file_path)
    for cand in (f"{base_stem}.metadata.json", f"{file_path}.metadata.json", f"{base_stem}.civitai.info"):
        if os.path.isfile(cand):
            return cand
    return None


def has_local_metadata_sidecar(file_path: str) -> bool:
    return find_local_metadata_sidecar(file_path) is not None


def has_local_preview_media(
    file_path: str,
    lm_record: dict = None,
    sidecar_raw: dict = None,
    file_hash: str = "",
    lm_settings: dict = None,
) -> bool:
    """Checks whether local preview media exists via LoRA Manager record, sidecar, sibling file, or LM examples dir."""
    if lm_record is None and file_path and isinstance(file_path, str):
        try:
            lm_record = find_lora_manager_db_record(
                os.path.basename(file_path), file_path=file_path
            )
        except Exception:
            lm_record = None
    return bool(
        find_local_preview_media(
            file_path=file_path,
            lm_record=lm_record,
            sidecar_raw=sidecar_raw,
            file_hash=file_hash,
            lm_settings=lm_settings,
        )
    )


def strip_omnibus_synthetic_prefix(asset_name: str) -> tuple:
    """
    Strips only known Model Omnibus synthetic category prefixes
    ('Checkpoints/', 'Diffusion_Models/', 'GGUF/', 'Incompatible (Flagged)/').
    Preserves real user subdirectories like 'Illustrious/Mergestein/foo.safetensors'.
    """
    clean = str(asset_name or "").strip().replace("\\", "/").lstrip("/")
    if clean.startswith("Incompatible (Flagged)/"):
        clean = clean[len("Incompatible (Flagged)/"):]
    first, sep, rest = clean.partition("/")
    if sep and first in ("Checkpoints", "Diffusion_Models", "GGUF"):
        return first, rest
    return "", clean


def _parse_lm_trained_words(raw_val) -> list:
    if not raw_val:
        return []
    if isinstance(raw_val, list):
        return [str(x).strip() for x in raw_val if str(x).strip()]
    if isinstance(raw_val, str):
        s = raw_val.strip()
        if not s or s in ("[]", "{}", "null", "None"):
            return []
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except Exception:
            pass
        return [p.strip() for p in s.split(",") if p.strip()]
    return []


def _lm_model_types_for_kind(kind: str = None) -> tuple:
    k = str(kind or "").strip().lower()
    if not k or k == "all":
        return ()
    if k in ("lora", "loras"):
        return ("lora",)
    if k in ("checkpoint", "checkpoints"):
        return ("checkpoint",)
    if k in ("unet", "diffusion", "diffusion_model", "diffusion_models", "gguf", "unet_gguf", "model", "models"):
        return ("checkpoint", "unet", "other")
    if k in ("embedding", "embeddings"):
        return ("embedding",)
    if k in ("vae", "audio_vae", "clip", "clip1", "clip2", "clip3", "text_encoder", "controlnet", "control_net", "upscale", "upscaler"):
        return ("other", k)
    return ()


def _query_lm_modern_sqlite(db_path: str, fp_lower: str, rel_lower: str, clean_stem: str, base_name: str, allowed_types: tuple):
    conn = None
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
    except Exception:
        try:
            conn = sqlite3.connect(db_path, timeout=2.0)
        except Exception:
            return None
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r[0].lower(): r[0] for r in cur.fetchall()}
        if "models" not in tables:
            return None
        models_tbl = tables["models"]

        type_clause, type_params = "", []
        if allowed_types:
            placeholders = ",".join("?" for _ in allowed_types)
            type_clause = f" AND LOWER(model_type) IN ({placeholders})"
            type_params = [t.lower() for t in allowed_types]

        row = None
        if fp_lower:
            cur.execute(
                f"SELECT * FROM {models_tbl} WHERE LOWER(REPLACE(file_path, '\\', '/')) = ?{type_clause} LIMIT 1",
                [fp_lower] + type_params,
            )
            row = cur.fetchone()
        if row is None and rel_lower and "/" in rel_lower:
            cur.execute(
                f"SELECT * FROM {models_tbl} WHERE LOWER(REPLACE(file_path, '\\', '/')) LIKE ?{type_clause} LIMIT 1",
                [f"%/{rel_lower}"] + type_params,
            )
            row = cur.fetchone()
        if row is None and clean_stem:
            cur.execute(
                f"SELECT * FROM {models_tbl} WHERE LOWER(file_name) = ?{type_clause} LIMIT 1",
                [clean_stem] + type_params,
            )
            row = cur.fetchone()
        if row is None and base_name:
            cur.execute(
                f"SELECT * FROM {models_tbl} WHERE LOWER(REPLACE(file_path, '\\', '/')) LIKE ?{type_clause} LIMIT 1",
                [f"%/{base_name.lower()}"] + type_params,
            )
            row = cur.fetchone()
        if row is None:
            return None

        col_names = [d[0].lower() for d in cur.description]
        rec = dict(zip(col_names, row))
        tags = []
        if "model_tags" in tables and rec.get("file_path") and rec.get("model_type"):
            try:
                cur.execute(
                    f"SELECT tag FROM {tables['model_tags']} WHERE model_type = ? AND file_path = ?",
                    (rec["model_type"], rec["file_path"]),
                )
                tags = [str(r[0]).strip() for r in cur.fetchall() if r and str(r[0]).strip()]
            except Exception:
                tags = []
        rec["tags"] = tags
        rec["trained_words_list"] = _parse_lm_trained_words(rec.get("trained_words"))
        rec["_source"] = "lora_manager_sqlite"
        return rec
    except Exception:
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def fetch_civitai_version_by_hash(file_hash: str, provider: str = "civitai", timeout: float = 8.0):
    """
    Queries Civitai /api/v1/model-versions/by-hash/{sha256}.
    Returns (data_dict_or_none, status_code_or_none, domain, error_message_or_none).
    Never raises.
    """
    lm_settings = get_lora_manager_settings()
    domain = get_civitai_domain(provider=provider, lm_settings=lm_settings)
    clean_hash = str(file_hash or "").strip().lower()
    if not clean_hash:
        return None, None, domain, "Empty file hash"

    api_url = f"https://{domain}/api/v1/model-versions/by-hash/{clean_hash}"
    headers = _build_civitai_headers(lm_settings=lm_settings, accept="application/json")

    try:
        req = urllib.request.Request(api_url, headers=headers)
        with build_civitai_opener().open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if status == 200:
                raw_body = resp.read().decode("utf-8", errors="ignore")
                parsed = json.loads(raw_body)
                if isinstance(parsed, dict):
                    return parsed, 200, domain, None
            return None, status, domain, f"{domain} returned HTTP {status}"
    except urllib.error.HTTPError as e:
        return None, int(getattr(e, "code", 0) or 0), domain, f"{domain} HTTP {e.code}"
    except Exception as e:
        return None, None, domain, f"Query to {domain} failed: {e}"


def download_civitai_preview_media(
    file_path: str,
    images,
    provider: str = "civitai",
    timeout: float = 10.0,
    force: bool = False,
    lm_record: dict = None,
    sidecar_raw: dict = None,
    file_hash: str = "",
    lm_settings: dict = None,
):
    """
    Downloads the primary preview image/video from a Civitai images list next to
    file_path as <stem>.preview.<ext> using an atomic write. Never raises.
    """
    if not file_path or not isinstance(images, list) or not images:
        return None
    if not force and has_local_preview_media(
        file_path,
        lm_record=lm_record,
        sidecar_raw=sidecar_raw,
        file_hash=file_hash,
        lm_settings=lm_settings,
    ):
        return ""

    primary_url = None
    for item in images:
        if isinstance(item, dict) and item.get("url"):
            primary_url = str(item.get("url")).strip()
            break
    if not primary_url:
        return None

    if lm_settings is None:
        lm_settings = get_lora_manager_settings()
    domain = get_civitai_domain(provider=provider, lm_settings=lm_settings)
    if domain == "civitai.red" and "://image.civitai.com/" in primary_url:
        primary_url = primary_url.replace("://image.civitai.com/", "://image.civitai.red/", 1)

    parsed_url = urlparse(primary_url)
    ext = os.path.splitext(parsed_url.path)[1].lower()
    if ext not in _VALID_MEDIA_EXTS:
        ext = ".png"

    base_stem, _ = os.path.splitext(file_path)
    preview_target = f"{base_stem}.preview{ext}"
    if not force and os.path.isfile(preview_target):
        return preview_target

    if not is_allowed_civitai_url(primary_url):
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Preview download blocked for non-Civitai URL: {primary_url}")
        return None

    headers = _build_civitai_headers(lm_settings=lm_settings, accept="*/*")
    try:
        req = urllib.request.Request(primary_url, headers=headers)
        with build_civitai_opener().open(req, timeout=timeout) as resp:
            raw_bytes = resp.read()
        if raw_bytes and _atomic_write_bytes(preview_target, raw_bytes):
            return preview_target
    except Exception as e:
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Preview download skipped for {os.path.basename(file_path)}: {e}")
    return None


def ensure_civitai_sidecar_on_run(
    file_path: str,
    auto_fetch_meta: bool = True,
    auto_download_preview: bool = False,
    provider: str = "civitai",
    timeout: float = 8.0,
    misses_path: str = None,
) -> dict:
    """
    Just-in-time on-run Civitai sidecar & preview sync for a single executed asset file.
    Skips network lookup if <stem>.metadata.json or <stem>.civitai.info already exists
    or if SHA-256 is in civitai_hash_misses.json. Completely guarded by try/except.
    """
    result = {
        "status": "skipped",
        "fetched_meta": False,
        "downloaded_preview": False,
        "sidecar_path": None,
        "preview_path": None,
    }
    try:
        if not auto_fetch_meta and not auto_download_preview:
            return result
        if not file_path or not isinstance(file_path, str) or not os.path.isfile(file_path):
            return result

        lm_record = find_lora_manager_db_record(
            os.path.basename(file_path), file_path=file_path
        )
        lm_file_hash = ""
        lm_has_meta = False
        if isinstance(lm_record, dict):
            lm_file_hash = str(lm_record.get("sha256") or lm_record.get("hash") or "").strip().lower()
            lm_has_meta = any(
                bool(lm_record.get(k))
                for k in (
                    "sha256",
                    "hash",
                    "model_id",
                    "civitai_id",
                    "version_id",
                    "trained_words_list",
                    "description",
                    "base_model",
                    "preview_url",
                )
            )

        existing_sidecar = find_local_metadata_sidecar(file_path)
        if existing_sidecar:
            result["sidecar_path"] = existing_sidecar
            result["status"] = "existing_sidecar"
            if auto_download_preview:
                sidecar_data = None
                try:
                    with open(existing_sidecar, "r", encoding="utf-8", errors="ignore") as f:
                        parsed = json.load(f)
                    if isinstance(parsed, dict):
                        sidecar_data = parsed
                except Exception:
                    sidecar_data = None
                sidecar_hash = lm_file_hash
                if not sidecar_hash and isinstance(sidecar_data, dict):
                    sidecar_hash = str(sidecar_data.get("sha256") or sidecar_data.get("hash") or "").strip().lower()
                if not has_local_preview_media(
                    file_path,
                    lm_record=lm_record,
                    sidecar_raw=sidecar_data,
                    file_hash=sidecar_hash,
                ):
                    try:
                        if isinstance(sidecar_data, dict):
                            civ_blk = sidecar_data.get("civitai") if isinstance(sidecar_data.get("civitai"), dict) else {}
                            imgs = sidecar_data.get("images") or civ_blk.get("images") or []
                            saved_prev = download_civitai_preview_media(
                                file_path,
                                imgs,
                                provider=provider,
                                timeout=timeout,
                                force=False,
                                lm_record=lm_record,
                                sidecar_raw=sidecar_data,
                                file_hash=sidecar_hash,
                            )
                            if saved_prev:
                                result["downloaded_preview"] = True
                                result["preview_path"] = saved_prev
                    except Exception:
                        pass
            return result

        if lm_has_meta:
            lm_has_preview = has_local_preview_media(
                file_path, lm_record=lm_record, file_hash=lm_file_hash
            )
            if not auto_download_preview or lm_has_preview:
                result["status"] = "existing_lora_manager_record"
                return result

        file_hash = lm_file_hash or compute_file_sha256(file_path)
        if not file_hash:
            result["status"] = "hash_failed"
            return result

        misses = load_civitai_hash_misses(misses_path=misses_path)
        if file_hash in misses:
            result["status"] = "negative_cache_hit"
            return result

        civ_data, http_status, domain, err_msg = fetch_civitai_version_by_hash(
            file_hash, provider=provider, timeout=timeout
        )
        if http_status == 404:
            record_civitai_hash_miss(file_hash, domain=domain, status=404, misses_path=misses_path)
            result["status"] = "not_found_cached"
            return result

        if not isinstance(civ_data, dict):
            result["status"] = "network_error"
            if err_msg:
                print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Lookup skipped for {os.path.basename(file_path)}: {err_msg}")
            return result

        base_stem, _ = os.path.splitext(file_path)
        if auto_fetch_meta and not lm_has_meta:
            meta_target = f"{base_stem}.metadata.json"
            if _atomic_write_json(meta_target, civ_data):
                result["fetched_meta"] = True
                result["sidecar_path"] = meta_target
                print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Wrote {os.path.basename(meta_target)} from {domain}.")

        if auto_download_preview and not has_local_preview_media(
            file_path,
            lm_record=lm_record,
            sidecar_raw=civ_data,
            file_hash=file_hash,
        ):
            images = civ_data.get("images") or []
            saved_prev = download_civitai_preview_media(
                file_path,
                images,
                provider=provider,
                timeout=timeout,
                force=False,
                lm_record=lm_record,
                sidecar_raw=civ_data,
                file_hash=file_hash,
            )
            if saved_prev:
                result["downloaded_preview"] = True
                result["preview_path"] = saved_prev

        result["status"] = "fetched"
        return result
    except Exception as e:
        print(f"{AW_BLUE}[SSG Civitai Sidecar]{AW_RESET} Safe guard caught error: {e}")
        result["status"] = "error_suppressed"
        return result


def find_lora_manager_db_record(asset_name: str, file_path: str = "", kind: str = None):
    """Queries ComfyUI-Lora-Manager SQLite cache first, then legacy DB/JSON caches."""
    lm_roots = get_lora_manager_root_dirs()
    if not lm_roots:
        return None

    _, rel_path = strip_omnibus_synthetic_prefix(asset_name or "")
    rel_slash = rel_path.replace("\\", "/").lstrip("/")
    rel_lower = rel_slash.lower()
    fp_slash = str(file_path or "").replace("\\", "/").strip()
    fp_lower = fp_slash.lower()
    base_name = os.path.basename(rel_slash or fp_slash)
    clean_stem = os.path.splitext(base_name)[0].lower()
    if not clean_stem and not fp_lower:
        return None

    allowed_types = _lm_model_types_for_kind(kind)

    for pdir in lm_roots:
        model_cache_dir = os.path.join(pdir, "cache", "model")
        if os.path.isdir(model_cache_dir):
            db_candidates = []
            default_db = os.path.join(model_cache_dir, "default.sqlite")
            if os.path.isfile(default_db):
                db_candidates.append(default_db)
            for other_db in sorted(glob.glob(os.path.join(model_cache_dir, "*.sqlite"))):
                if os.path.normcase(os.path.abspath(other_db)) != os.path.normcase(os.path.abspath(default_db)):
                    db_candidates.append(other_db)
            for db_path in db_candidates:
                hit = _query_lm_modern_sqlite(db_path, fp_lower, rel_lower, clean_stem, base_name, allowed_types)
                if hit is not None:
                    return hit

    for pdir in lm_roots:
        for db_file in ("loras.db", "metadata.db", "civitai.db"):
            db_path = os.path.join(pdir, db_file)
            if not os.path.isfile(db_path):
                continue
            conn = None
            try:
                conn = sqlite3.connect(db_path, timeout=2.0)
                cur = conn.cursor()
                cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [r[0] for r in cur.fetchall()]
                target_table = next((t for t in tables if "lora" in t.lower() or "model" in t.lower()), None)
                if target_table and clean_stem:
                    cur.execute(
                        f"SELECT * FROM {target_table} WHERE LOWER(file_name) LIKE ? OR LOWER(name) LIKE ? LIMIT 1",
                        (f"%{clean_stem}%", f"%{clean_stem}%"),
                    )
                    row = cur.fetchone()
                    if row:
                        col_names = [d[0].lower() for d in cur.description]
                        rec = dict(zip(col_names, row))
                        rec["_source"] = "lora_manager_legacy_db"
                        return rec
            except Exception:
                pass
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        for json_file in ("loras.json", "metadata.json", "cache.json"):
            json_path = os.path.join(pdir, json_file)
            if not os.path.isfile(json_path):
                continue
            try:
                with open(json_path, "r", encoding="utf-8", errors="ignore") as f:
                    db = json.load(f)
                if isinstance(db, dict):
                    for k, v in db.items():
                        if clean_stem and clean_stem in str(k).lower() and isinstance(v, dict):
                            rec = dict(v)
                            rec["_source"] = "lora_manager_json"
                            return rec
                elif isinstance(db, list):
                    for entry in db:
                        if isinstance(entry, dict) and clean_stem and clean_stem in str(entry.get("file_name", "")).lower():
                            rec = dict(entry)
                            rec["_source"] = "lora_manager_json"
                            return rec
            except Exception:
                pass
    return None


def resolve_asset_path_with_lora_manager(asset_name: str, kind: str = "model", lm_settings: dict = None) -> str:
    """Resolves an asset identifier using ComfyUI-Lora-Manager configured roots and SQLite cache."""
    if not asset_name or asset_name in ("None", ""):
        return ""
    prefix, rel_path = strip_omnibus_synthetic_prefix(asset_name)
    effective_kind = "checkpoint" if prefix == "Checkpoints" else ("unet" if prefix in ("Diffusion_Models", "GGUF") else kind)

    roots = get_lora_manager_folder_roots(effective_kind, lm_settings=lm_settings)
    if not roots and effective_kind != kind:
        roots = get_lora_manager_folder_roots(kind, lm_settings=lm_settings)

    rel_os = rel_path.replace("/", os.sep)
    base_name = os.path.basename(rel_os)
    for root in roots:
        cand = os.path.join(root, rel_os)
        if os.path.isfile(cand):
            return cand
        if base_name and base_name != rel_os:
            cand_base = os.path.join(root, base_name)
            if os.path.isfile(cand_base):
                return cand_base

    rec = find_lora_manager_db_record(asset_name, file_path="", kind=effective_kind)
    if isinstance(rec, dict):
        rec_fp = str(rec.get("file_path") or "").strip()
        if rec_fp and os.path.isfile(rec_fp):
            return os.path.normpath(rec_fp)
    return ""


def find_local_preview_media(
    file_path: str = "",
    lm_record: dict = None,
    sidecar_raw: dict = None,
    file_hash: str = "",
    lm_settings: dict = None,
) -> list:
    """Locates local preview media on disk in LoRA-Manager-first order."""
    found, seen = [], set()

    def _try_add_local(cand_path: str):
        if not cand_path or not isinstance(cand_path, str):
            return
        s = cand_path.strip()
        if not s or s.lower().startswith(("http://", "https://", "data:", "/")):
            return
        if not os.path.isfile(s):
            return
        if os.path.splitext(s)[1].lower() not in _VALID_MEDIA_EXTS:
            return
        norm = os.path.normcase(os.path.normpath(os.path.abspath(s)))
        if norm not in seen:
            seen.add(norm)
            found.append(os.path.normpath(s))

    lm_fp = ""
    if isinstance(lm_record, dict):
        _try_add_local(lm_record.get("preview_url"))
        lm_fp = str(lm_record.get("file_path") or "").strip()
        if not file_hash:
            file_hash = str(lm_record.get("sha256") or lm_record.get("hash") or "").strip()

    if isinstance(sidecar_raw, dict):
        _try_add_local(sidecar_raw.get("preview_url"))
        if not file_hash:
            file_hash = str(sidecar_raw.get("sha256") or sidecar_raw.get("hash") or "").strip()

    stem_sources, seen_stems = [], set()
    for src in (lm_fp, file_path):
        if src and isinstance(src, str):
            parent = os.path.dirname(src)
            if parent and os.path.isdir(parent):
                stem = os.path.splitext(src)[0]
                ns = os.path.normcase(os.path.normpath(os.path.abspath(stem)))
                if ns not in seen_stems:
                    seen_stems.add(ns)
                    stem_sources.append(stem)

    for base_stem in stem_sources:
        for ext in _PREVIEW_EXTENSIONS:
            cand = f"{base_stem}{ext}"
            if os.path.isfile(cand):
                _try_add_local(cand)
                break

    clean_hash = str(file_hash or "").strip().lower()
    if clean_hash:
        for ex_root in get_lora_manager_examples_dirs(lm_settings=lm_settings):
            hash_folder = os.path.join(ex_root, clean_hash)
            if os.path.isdir(hash_folder):
                for fpath in sorted(glob.glob(os.path.join(hash_folder, "*.*"))):
                    _try_add_local(fpath)
    return found


