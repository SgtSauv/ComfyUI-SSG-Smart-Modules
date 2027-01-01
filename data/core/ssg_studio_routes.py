# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_studio_routes.py
# Status: Zero-Canvas Desktop Studio Control Deck (/ssg/studio) Backend Routes, Full-Rig Bootstrap, Atomic State Persistence, Vault Playback Staging & Scoped Output Gallery/Report APIs
# ==========================================================================

import os
import json
import shutil
import urllib.parse
from aiohttp import web

try:
    import folder_paths
except Exception:
    folder_paths = None

try:
    import server
except Exception:
    server = None

from ssg_mobile_routes import (
    ALLOWED_IMAGE_EXTS,
    SPIT_SHINE_QUICK_CHIPS,
    _collect_lora_catalog,
    _collect_saved_stacks,
    _get_output_base_dir,
    _get_user_ssg_dir,
    _load_lip_service_canvas_options,
    _read_json_file,
    build_bootstrap_payload,
    is_within_root,
)

CURRENT_CORE_DIR = os.path.dirname(os.path.abspath(__file__))
PACK_ROOT_DIR = os.path.abspath(os.path.join(CURRENT_CORE_DIR, "..", ".."))
WEB_STUDIO_DIR = os.path.join(PACK_ROOT_DIR, "data", "web_apps", "studio")
DATA_DECKS_DIR = os.path.join(PACK_ROOT_DIR, "data", "decks")
DATA_LUTS_DIR = os.path.join(PACK_ROOT_DIR, "data", "luts")

ALLOWED_STATIC_EXTS = frozenset({".html", ".css", ".js", ".svg", ".png", ".ico", ".json"})

STUDIO_STACK_SLUGS = {
    "omnibus": "models",
    "lora": "lora",
    "lip_service": "lip_service",
    "mug_shot": "mug_shot",
    "copycat": "copycat",
    "puppeteer": "puppeteer",
    "hold_my_beer": "hold_my_beer",
    "catfishin": "catfishin",
    "spit_shine": "spit_shine",
    "money_shot": "money_shot",
}


def _get_studio_state_path() -> str:
    telemetry_dir = os.path.join(_get_user_ssg_dir(), "telemetry")
    os.makedirs(telemetry_dir, exist_ok=True)
    return os.path.join(telemetry_dir, "ssg_studio_state.json")


def _get_input_base_dir() -> str:
    if folder_paths is not None and hasattr(folder_paths, "get_input_directory"):
        return folder_paths.get_input_directory()
    return os.path.abspath(os.path.join(PACK_ROOT_DIR, "..", "..", "input"))


def _get_temp_base_dir() -> str:
    if folder_paths is not None and hasattr(folder_paths, "get_temp_directory"):
        return folder_paths.get_temp_directory()
    return os.path.abspath(os.path.join(PACK_ROOT_DIR, "..", "..", "temp"))


def _collect_studio_stacks() -> dict:
    base = _collect_saved_stacks()
    stacks_root = os.path.join(_get_user_ssg_dir(), "stacks")
    for slug in STUDIO_STACK_SLUGS.values():
        if slug in base:
            continue
        slug_dir = os.path.join(stacks_root, slug)
        files = []
        if os.path.isdir(slug_dir):
            try:
                files = sorted(
                    f for f in os.listdir(slug_dir)
                    if f.lower().endswith(".json") and os.path.isfile(os.path.join(slug_dir, f))
                )
            except Exception:
                files = []
        base[slug] = files
    return base


def _collect_sam2_and_seg_info() -> dict:
    sam2_models = []
    diagnostics = {
        "package_installed": False,
        "weights_installed": False,
        "checkpoint_path": None,
        "is_ready": False,
    }
    seg_models = {}

    try:
        from modules import mug_shot as mod_mug
        if hasattr(mod_mug, "check_sam2_diagnostics"):
            diagnostics = mod_mug.check_sam2_diagnostics() or diagnostics
        if hasattr(mod_mug, "get_segmentation_model_paths"):
            seg_models = mod_mug.get_segmentation_model_paths() or {}
    except Exception:
        pass

    search_dirs = []
    if folder_paths is not None:
        for key in ("sam2", "sams"):
            try:
                d = folder_paths.get_folder_paths(key)
                if d:
                    search_dirs.extend(d)
            except Exception:
                pass
        base_models = getattr(folder_paths, "models_dir", None)
        if base_models:
            for sub in ("sam2", "sams"):
                p = os.path.join(base_models, sub)
                if os.path.isdir(p) and p not in search_dirs:
                    search_dirs.append(p)

    seen = set()
    valid_exts = (".pt", ".pth", ".safetensors", ".bin")
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        try:
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(valid_exts) and f not in seen:
                    seen.add(f)
                    sam2_models.append(f)
        except Exception:
            continue

    return {
        "sam2_models": sam2_models,
        "sam2_diagnostics": diagnostics,
        "seg_models": {k: os.path.basename(v) for k, v in seg_models.items() if v},
    }


def _collect_controlnet_models() -> list:
    models = []
    if folder_paths is not None:
        try:
            models = list(folder_paths.get_filename_list("controlnet") or [])
        except Exception:
            models = []
    out = ["None"]
    for m in sorted(set(models)):
        if m and m != "None":
            out.append(m)
    return out


def _collect_luts() -> list:
    found = set()
    if folder_paths is not None:
        try:
            for f in folder_paths.get_filename_list("luts") or []:
                if f and f != "None":
                    found.add(f)
        except Exception:
            pass

    extra_dirs = [
        DATA_LUTS_DIR,
        os.path.join(_get_user_ssg_dir(), "luts"),
    ]
    for d in extra_dirs:
        if os.path.isdir(d):
            try:
                for f in os.listdir(d):
                    if f.lower().endswith(".cube") and os.path.isfile(os.path.join(d, f)):
                        found.add(f)
            except Exception:
                pass

    return ["None"] + sorted(found)


def _collect_input_images() -> dict:
    input_dir = _get_input_base_dir()
    root_images = []
    copycat_images = []
    valid_exts = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff")

    if folder_paths is not None:
        try:
            for f in folder_paths.get_filename_list("input") or []:
                if str(f).lower().endswith(valid_exts):
                    root_images.append(str(f).replace("\\", "/"))
        except Exception:
            pass

    if not root_images and os.path.isdir(input_dir):
        try:
            for f in sorted(os.listdir(input_dir)):
                fp = os.path.join(input_dir, f)
                if os.path.isfile(fp) and f.lower().endswith(valid_exts):
                    root_images.append(f)
        except Exception:
            pass

    copycat_raw_dir = os.path.join(input_dir, "ssg_suite", "copycat", "raw")
    if os.path.isdir(copycat_raw_dir):
        try:
            items = []
            for f in os.listdir(copycat_raw_dir):
                fp = os.path.join(copycat_raw_dir, f)
                if os.path.isfile(fp) and f.lower().endswith(valid_exts):
                    items.append((os.path.getmtime(fp), f))
            items.sort(key=lambda x: x[0], reverse=True)
            copycat_images = [f for _, f in items]
        except Exception:
            copycat_images = []

    return {
        "input": sorted(set(root_images)),
        "copycat_raw": copycat_images,
    }


def _collect_dna_chars() -> list:
    dna_dir = os.path.join(_get_user_ssg_dir(), "dna_chars")
    entries = []
    if not os.path.isdir(dna_dir):
        return entries

    for fname in sorted(os.listdir(dna_dir)):
        if not fname.lower().endswith(".json"):
            continue
        fp = os.path.join(dna_dir, fname)
        if not os.path.isfile(fp):
            continue
        data = _read_json_file(fp, {})
        stem = os.path.splitext(fname)[0]
        dna_obj = data.get("dna", {}) if isinstance(data, dict) else {}
        if not isinstance(dna_obj, dict):
            dna_obj = {}
        name = str((data.get("name") if isinstance(data, dict) else "") or stem).strip()
        sex = str(
            dna_obj.get("biological_sex")
            or (data.get("biological_sex") if isinstance(data, dict) else "")
            or (data.get("gender") if isinstance(data, dict) else "")
            or ""
        ).strip()
        entries.append({
            "id": stem,
            "file": fname,
            "name": name,
            "gender": sex,
            "sex": sex,
            "dna": dna_obj,
        })
    return entries


def _collect_catfish_decks() -> dict:
    return {
        "optics": _read_json_file(os.path.join(DATA_DECKS_DIR, "catfish_01_optics.json"), {}),
        "salon": _read_json_file(os.path.join(DATA_DECKS_DIR, "catfish_02_salon.json"), {}),
        "micro_exp": _read_json_file(os.path.join(DATA_DECKS_DIR, "catfish_03_micro_exp.json"), {}),
    }


def load_studio_state() -> dict:
    return _read_json_file(_get_studio_state_path(), {})


def save_studio_state(state_payload: dict) -> dict:
    if not isinstance(state_payload, dict):
        raise ValueError("Studio state payload must be a JSON object")
    state_path = _get_studio_state_path()
    tmp_path = f"{state_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(state_payload, f, indent=2)
    os.replace(tmp_path, state_path)
    return state_payload


def build_studio_bootstrap_payload() -> dict:
    base = build_bootstrap_payload()
    sam_seg = _collect_sam2_and_seg_info()
    img_catalog = _collect_input_images()
    luts = _collect_luts()

    spit_section = dict(base.get("spit_shine") or {})
    spit_section["target_scales"] = ["OFF", "2K", "4K", "8K"]
    spit_section["finishing_stages"] = ["RAW", "COLOR", "FINISH"]
    spit_section["luts"] = luts
    spit_section["quick_chips"] = SPIT_SHINE_QUICK_CHIPS

    lip_section = dict(base.get("lip_service") or {})
    if not lip_section:
        lip_section = _load_lip_service_canvas_options()

    return {
        **base,
        "status": "success",
        "bus_lane": 1,
        "target_socket": "Lane 1",
        "stack_slugs": STUDIO_STACK_SLUGS,
        "stacks": _collect_studio_stacks(),
        "loras": base.get("loras") if base.get("loras") is not None else _collect_lora_catalog(),
        "lip_service": lip_section,
        "yolo_models": base.get("catfishin_face_models") or ["None"],
        "sam2_models": sam_seg["sam2_models"],
        "sam2_diagnostics": sam_seg["sam2_diagnostics"],
        "seg_models": sam_seg["seg_models"],
        "controlnet_models": _collect_controlnet_models(),
        "luts": luts,
        "input_images": img_catalog["input"],
        "copycat_images": img_catalog["copycat_raw"],
        "dna_chars": _collect_dna_chars(),
        "catfish_decks": _collect_catfish_decks(),
        "spit_shine": spit_section,
        "studio_state": load_studio_state(),
    }


def _sanitize_output_rel_subpath(raw_sub: str) -> tuple:
    cleaned = str(raw_sub or "").replace("\\", "/").strip().strip("/")
    if "\x00" in cleaned or ":" in cleaned or os.path.isabs(cleaned):
        return False, "", []
    parts = [p for p in cleaned.split("/") if p]
    if any(p in (".", "..") for p in parts):
        return False, "", []
    return True, "/".join(parts), parts


def list_studio_gallery(roots_param: str = None, output_dir: str = None) -> dict:
    base_out = os.path.realpath(_get_output_base_dir(output_dir))
    requested = []
    if roots_param:
        for chunk in str(roots_param).split(","):
            ok, clean_sub, _ = _sanitize_output_rel_subpath(chunk)
            if ok and clean_sub:
                requested.append(clean_sub)
    if not requested:
        requested = ["studio", "test"]

    dedup_roots = []
    for r in requested:
        if r not in dedup_roots:
            dedup_roots.append(r)

    items = []
    folder_set = set()
    seen_paths = set()

    for root_rel in dedup_roots:
        root_abs = os.path.join(base_out, *root_rel.split("/"))
        if not is_within_root(root_abs, base_out) or not os.path.isdir(root_abs):
            continue

        for dirpath, dirnames, filenames in os.walk(root_abs, followlinks=False):
            if not is_within_root(dirpath, base_out):
                dirnames[:] = []
                continue

            rel_from_output = os.path.relpath(dirpath, base_out).replace("\\", "/")
            if rel_from_output == ".":
                rel_from_output = ""

            for fname in filenames:
                ext = os.path.splitext(fname)[1].lower()
                if ext not in ALLOWED_IMAGE_EXTS:
                    continue
                full_path = os.path.join(dirpath, fname)
                if not os.path.isfile(full_path) or not is_within_root(full_path, base_out):
                    continue
                real_full = os.path.realpath(full_path)
                if real_full in seen_paths:
                    continue
                seen_paths.add(real_full)

                txt_path = os.path.splitext(full_path)[0] + ".txt"
                has_report = os.path.isfile(txt_path) and is_within_root(txt_path, base_out)

                try:
                    st = os.stat(full_path)
                    mtime = float(st.st_mtime)
                    size = int(st.st_size)
                except OSError:
                    mtime = 0.0
                    size = 0

                if rel_from_output:
                    folder_set.add(rel_from_output)

                q = urllib.parse.urlencode({
                    "subfolder": rel_from_output,
                    "filename": fname,
                })
                items.append({
                    "filename": fname,
                    "subfolder": rel_from_output,
                    "root": root_rel,
                    "date_folder": rel_from_output or root_rel,
                    "mtime": mtime,
                    "size": size,
                    "has_report": has_report,
                    "image_url": f"/ssg/studio/image?{q}",
                    "report_url": f"/ssg/studio/report?{q}" if has_report else None,
                })

    items.sort(key=lambda x: (x["mtime"], x["filename"]), reverse=True)
    return {
        "roots": dedup_roots,
        "folders": sorted(folder_set, reverse=True),
        "images": items,
    }

def _resolve_studio_output_file(subfolder: str, filename: str, output_dir: str = None) -> tuple:
    base_out = os.path.realpath(_get_output_base_dir(output_dir))
    raw_fname = str(filename or "").strip()
    if not raw_fname or "\x00" in raw_fname or "/" in raw_fname or "\\" in raw_fname or raw_fname in (".", ".."):
        return False, 403, "Access denied: invalid filename", ""

    ok, clean_sub, parts = _sanitize_output_rel_subpath(subfolder)
    if not ok:
        return False, 403, "Access denied: invalid subfolder", ""

    candidate = os.path.join(base_out, *parts, raw_fname) if parts else os.path.join(base_out, raw_fname)
    if not is_within_root(candidate, base_out):
        return False, 403, "Access denied: path outside output directory", ""

    return True, 200, os.path.realpath(candidate), clean_sub


def read_studio_report(subfolder: str, filename: str, output_dir: str = None) -> tuple:
    raw_fname = str(filename or "").strip()
    if not raw_fname or "\x00" in raw_fname or "/" in raw_fname or "\\" in raw_fname or raw_fname in (".", ".."):
        return 403, {"error": "Access denied: invalid filename"}

    stem = os.path.splitext(raw_fname)[0]
    if not stem or stem in (".", ".."):
        return 403, {"error": "Access denied: invalid filename"}

    txt_filename = f"{stem}.txt"
    ok, status, resolved_or_err, clean_sub = _resolve_studio_output_file(
        subfolder=subfolder, filename=txt_filename, output_dir=output_dir
    )
    if not ok:
        return status, {"error": resolved_or_err}
    if not os.path.isfile(resolved_or_err):
        return 404, {"error": "Executive report sidecar (.txt) not found"}

    try:
        with open(resolved_or_err, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return 200, {
            "subfolder": clean_sub,
            "filename": txt_filename,
            "report": content,
        }
    except Exception as e:
        return 500, {"error": f"Failed reading report: {e}"}


def stage_vault_image_to_input(filename: str, subfolder: str = "", storage_type: str = "temp") -> tuple:
    raw_fname = str(filename or "").strip()
    if not raw_fname or "\x00" in raw_fname or "/" in raw_fname or "\\" in raw_fname or raw_fname in (".", ".."):
        return False, 403, "Invalid filename"
    ext = os.path.splitext(raw_fname)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        return False, 403, "Unsupported image extension"

    st_type = str(storage_type or "temp").strip().lower()
    if st_type == "output":
        root_dir = os.path.realpath(_get_output_base_dir())
    elif st_type == "temp":
        root_dir = os.path.realpath(_get_temp_base_dir())
    else:
        return False, 400, f"Unsupported storage type: {st_type!r}"

    ok, _, parts = _sanitize_output_rel_subpath(subfolder)
    if not ok:
        return False, 403, "Invalid subfolder"

    src = os.path.join(root_dir, *parts, raw_fname) if parts else os.path.join(root_dir, raw_fname)
    if not is_within_root(src, root_dir) or not os.path.isfile(src):
        return False, 404, "Cached vault source image not found"

    input_dir = os.path.realpath(_get_input_base_dir())
    os.makedirs(input_dir, exist_ok=True)
    dest_name = f"_ssg_studio_vault_raw{ext}"
    dest_path = os.path.join(input_dir, dest_name)
    if not is_within_root(dest_path, input_dir):
        return False, 403, "Invalid staging path"

    shutil.copy2(src, dest_path)
    return True, 200, dest_name



def register_studio_api_routes():
    if server is None or getattr(server, "PromptServer", None) is None:
        return
    prompt_server = getattr(server.PromptServer, "instance", None)
    if prompt_server is None or not hasattr(prompt_server, "app"):
        return

    routes = prompt_server.app.router
    for r in routes.resources():
        if hasattr(r, "canonical") and r.canonical == "/ssg/studio":
            return

    def _serve_studio_file(filename: str):
        clean_name = os.path.basename(str(filename or "").strip())
        if not clean_name or clean_name in (".", ".."):
            return web.Response(status=404, text="Not found")
        ext = os.path.splitext(clean_name)[1].lower()
        if ext not in ALLOWED_STATIC_EXTS:
            return web.Response(status=403, text="Forbidden")
        target = os.path.join(WEB_STUDIO_DIR, clean_name)
        if not is_within_root(target, WEB_STUDIO_DIR) or not os.path.isfile(target):
            return web.Response(status=404, text="Not found")
        return web.FileResponse(target, headers={"Cache-Control": "no-store"})

    async def handle_studio_index(request):
        return _serve_studio_file("index.html")

    async def handle_studio_asset(request):
        filename = request.match_info.get("filename", "")
        if "/" in filename or "\\" in filename or ".." in filename:
            return web.Response(status=403, text="Forbidden")
        return _serve_studio_file(filename)

    async def handle_studio_bootstrap(request):
        try:
            return web.json_response(build_studio_bootstrap_payload())
        except Exception as e:
            print(f"[SSG Studio Error] Bootstrap failed: {e}")
            return web.json_response({"status": "error", "error": "Failed to load Studio bootstrap."}, status=500)

    async def handle_studio_save_state(request):
        try:
            payload = await request.json()
            saved = save_studio_state(payload)
            return web.json_response({"status": "success", "keys": list(saved.keys())})
        except ValueError as e:
            return web.json_response({"status": "error", "error": str(e)}, status=400)
        except Exception as e:
            print(f"[SSG Studio Error] Failed to save studio state: {e}")
            return web.json_response({"status": "error", "error": "Failed to save Studio state."}, status=500)

    async def handle_studio_gallery(request):
        roots = request.query.get("roots") or request.query.get("root") or ""
        try:
            return web.json_response(list_studio_gallery(roots_param=roots))
        except Exception as e:
            print(f"[SSG Studio Error] Gallery listing failed: {e}")
            return web.json_response({"error": "Failed to load Studio gallery."}, status=500)

    async def handle_studio_image(request):
        subfolder = request.query.get("subfolder", "")
        filename = request.query.get("filename", "")
        if os.path.splitext(filename)[1].lower() not in ALLOWED_IMAGE_EXTS:
            return web.Response(status=403, text="Forbidden")
        ok, status, resolved_or_err, _ = _resolve_studio_output_file(subfolder, filename)
        if not ok:
            return web.Response(status=status, text=resolved_or_err)
        if not os.path.isfile(resolved_or_err):
            return web.Response(status=404, text="Image not found")
        return web.FileResponse(resolved_or_err, headers={"Cache-Control": "no-cache"})

    async def handle_studio_report(request):
        subfolder = request.query.get("subfolder", "")
        filename = request.query.get("filename", "")
        status, payload = read_studio_report(subfolder, filename)
        return web.json_response(payload, status=status)

    async def handle_studio_stage_vault(request):
        try:
            data = await request.json()
            if not isinstance(data, dict):
                return web.json_response({"error": "Invalid JSON object"}, status=400)
            ok, status, result = stage_vault_image_to_input(
                filename=data.get("filename", ""),
                subfolder=data.get("subfolder", ""),
                storage_type=data.get("type", "temp"),
            )
            if not ok:
                return web.json_response({"error": result}, status=status)
            return web.json_response({"status": "success", "staged_filename": result})
        except Exception as e:
            print(f"[SSG Studio Error] Stage vault failed: {e}")
            return web.json_response({"error": "Failed to stage vault image."}, status=500)

    routes.add_get("/ssg/studio", handle_studio_index)
    routes.add_get("/ssg/studio/", handle_studio_index)
    routes.add_get("/ssg/studio/assets/{filename}", handle_studio_asset)
    routes.add_get("/ssg/studio/bootstrap", handle_studio_bootstrap)
    routes.add_post("/ssg/studio/state", handle_studio_save_state)
    routes.add_get("/ssg/studio/gallery", handle_studio_gallery)
    routes.add_get("/ssg/studio/image", handle_studio_image)
    routes.add_get("/ssg/studio/report", handle_studio_report)
    routes.add_post("/ssg/studio/stage_vault", handle_studio_stage_vault)


register_studio_api_routes()
