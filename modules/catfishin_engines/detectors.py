# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/detectors.py
# Status: On-Demand YOLO Detector Registry, Download Streamer, Path Resolution & Per-Model Learned Sampler Memory (model_pairings.json) for SSG Catfishin'.
# ==========================================================================

import json
import os
import re
import shutil
import urllib.request

import folder_paths
from server import PromptServer
from aiohttp import web

from ssg_prompt_core import get_user_ssg_dir

_DETECTOR_ROUTES_REGISTERED = False
_SAMPLER_MEMORY_ROUTES_REGISTERED = False

# ==========================================================================
# 1. ON-DEMAND YOLO DETECTOR REGISTRY & MUGSHOT-PATTERN STREAMER
# ==========================================================================

MODEL_ENDPOINTS = {
    # ── Face (Anime Seg & Realism BBox Winners + Fallbacks) ──
    "Anzhc Face seg 640 v3 y11n.pt": {
        "filename": "Anzhc Face seg 640 v3 y11n.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Face%20seg%20640%20v3%20y11n.pt",
        "category": "face",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "Anzhc Face Seg 640 v3 y11n (Anime Winner)"
    },
    "Anzhc Face seg 768MS v2 y8n.pt": {
        "filename": "Anzhc Face seg 768MS v2 y8n.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Face%20seg%20768MS%20v2%20y8n.pt",
        "category": "face",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "Anzhc Face Seg 768MS v2 y8n (Hybrid HD Seg)"
    },
    "face_yolov9c.pt": {
        "filename": "face_yolov9c.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/face_yolov9c.pt",
        "category": "face",
        "is_segm": False,
        "is_primary_winner": True,
        "label": "Face YOLOv9c (Realism / General Winner)"
    },
    "face_yolov8m.pt": {
        "filename": "face_yolov8m.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/face_yolov8m.pt",
        "category": "face",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Face YOLOv8m (Legacy Balanced)"
    },
    "face_yolov8n_v2.pt": {
        "filename": "face_yolov8n_v2.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/face_yolov8n_v2.pt",
        "category": "face",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Face YOLOv8n v2 (Fast / Lite)"
    },
    # ── Eyes (Segmentation & Preservation) ──
    "Anzhc Eyes -seg-hd.pt": {
        "filename": "Anzhc Eyes -seg-hd.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Eyes%20-seg-hd.pt",
        "category": "eyes",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "Anzhc Eyes HD Seg (Winner)"
    },
    "anzhc-eyes-seg.pt": {
        "filename": "anzhc-eyes-seg.pt",
        "url": "https://huggingface.co/vladmandic/yolo-detailers/resolve/main/anzhc-eyes-seg.pt",
        "category": "eyes",
        "is_segm": True,
        "is_primary_winner": False,
        "label": "Anzhc Eyes Seg (Mirror)"
    },
    # ── Hands ──
    "hand_yolov9c.pt": {
        "filename": "hand_yolov9c.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/hand_yolov9c.pt",
        "category": "hands",
        "is_segm": False,
        "is_primary_winner": True,
        "label": "Hand YOLOv9c (Winner / High Precision)"
    },
    "hand_yolov8s.pt": {
        "filename": "hand_yolov8s.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/hand_yolov8s.pt",
        "category": "hands",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Hand YOLOv8s (Balanced Fallback)"
    },
    "hand_yolov8n.pt": {
        "filename": "hand_yolov8n.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/hand_yolov8n.pt",
        "category": "hands",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Hand YOLOv8n (Fast / Lite)"
    },
    # ── Feet ──
    "foot_anime_yolo11m_v3.pt": {
        "filename": "foot_anime_yolo11m_v3.pt",
        "url": "https://huggingface.co/Claquasse/foot_anime_yolo/resolve/main/foot_anime_yolo11m_v3.pt",
        "category": "feet",
        "is_segm": False,
        "is_primary_winner": True,
        "label": "Foot Anime YOLO11m v3 (Anime Winner)"
    },
    "foot_yolov8x_v2.pt": {
        "filename": "foot_yolov8x_v2.pt",
        "url": "https://huggingface.co/MonetEinsley/ADetailer_CM/resolve/main/foot_yolov8x_v2.pt",
        "category": "feet",
        "is_segm": False,
        "is_primary_winner": True,
        "label": "Foot YOLOv8x v2 (Realism Winner)"
    },
    "foot_anime_yolo11m_v2.pt": {
        "filename": "foot_anime_yolo11m_v2.pt",
        "url": "https://huggingface.co/Claquasse/foot_anime_yolo/resolve/main/foot_anime_yolo11m_v2.pt",
        "category": "feet",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Foot Anime YOLO11m v2 (Anime Alt)"
    },
    "foot_yolov8x.pt": {
        "filename": "foot_yolov8x.pt",
        "url": "https://huggingface.co/MonetEinsley/ADetailer_CM/resolve/main/foot_yolov8x.pt",
        "category": "feet",
        "is_segm": False,
        "is_primary_winner": False,
        "label": "Foot YOLOv8x v1 (Classic)"
    },
    # ── Hair & Head ──
    "Anzhc HeadHair seg y8m.pt": {
        "filename": "Anzhc HeadHair seg y8m.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20HeadHair%20seg%20y8m.pt",
        "category": "hair",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "Anzhc Head & Hair Seg y8m (Winner)"
    },
    # ── Clothing / Outfit ──
    "deepfashion2_yolov8s-seg.pt": {
        "filename": "deepfashion2_yolov8s-seg.pt",
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/deepfashion2_yolov8s-seg.pt",
        "category": "clothing",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "DeepFashion2 YOLOv8s Seg (Winner)"
    },
    # ── Anatomy / Bust ──
    "Anzhc Breasts Seg v1 1024m.pt": {
        "filename": "Anzhc Breasts Seg v1 1024m.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Breasts%20Seg%20v1%201024m.pt",
        "category": "anatomy",
        "is_segm": True,
        "is_primary_winner": True,
        "label": "Anzhc Breasts Seg 1024m (Winner)"
    },
    "Anzhc Breasts Seg v1 1024s.pt": {
        "filename": "Anzhc Breasts Seg v1 1024s.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Breasts%20Seg%20v1%201024s.pt",
        "category": "anatomy",
        "is_segm": True,
        "is_primary_winner": False,
        "label": "Anzhc Breasts Seg 1024s (Small)"
    },
    "Anzhc Breasts Seg v1 1024n.pt": {
        "filename": "Anzhc Breasts Seg v1 1024n.pt",
        "url": "https://huggingface.co/Anzhc/Anzhcs_YOLOs/resolve/main/Anzhc%20Breasts%20Seg%20v1%201024n.pt",
        "category": "anatomy",
        "is_segm": True,
        "is_primary_winner": False,
        "label": "Anzhc Breasts Seg 1024n (Nano)"
    }
}

BEST_PACK_WINNERS = [
    "Anzhc Face seg 640 v3 y11n.pt",
    "Anzhc Face seg 768MS v2 y8n.pt",
    "face_yolov9c.pt",
    "Anzhc Eyes -seg-hd.pt",
    "hand_yolov9c.pt",
    "foot_anime_yolo11m_v3.pt",
    "foot_yolov8x_v2.pt",
    "Anzhc HeadHair seg y8m.pt",
    "deepfashion2_yolov8s-seg.pt",
    "Anzhc Breasts Seg v1 1024m.pt",
]

DETECTOR_FALLBACK_CHAINS = {
    "face_anime": [
        "Anzhc Face seg 640 v3 y11n.pt",
        "Anzhc Face seg 768MS v2 y8n.pt",
        "face_yolov9c.pt",
        "face_yolov8m.pt",
        "face_yolov8n_v2.pt",
    ],
    "face_realism": [
        "face_yolov9c.pt",
        "Anzhc Face seg 768MS v2 y8n.pt",
        "face_yolov8m.pt",
        "Anzhc Face seg 640 v3 y11n.pt",
        "face_yolov8n_v2.pt",
    ],
    "eyes": [
        "Anzhc Eyes -seg-hd.pt",
        "anzhc-eyes-seg.pt",
        "eye_yolov8s.pt",
        "Eyes.pt",
    ],
    "hands": [
        "hand_yolov9c.pt",
        "hand_yolov8s.pt",
        "hand_yolov8n.pt",
    ],
    "feet_anime": [
        "foot_anime_yolo11m_v3.pt",
        "foot_anime_yolo11m_v2.pt",
        "foot_yolov8x_v2.pt",
        "foot_yolov8x.pt",
    ],
    "feet_realism": [
        "foot_yolov8x_v2.pt",
        "foot_yolov8x.pt",
        "foot_anime_yolo11m_v3.pt",
        "foot_anime_yolo11m_v2.pt",
    ],
    "hair": [
        "Anzhc HeadHair seg y8m.pt",
    ],
    "clothing": [
        "deepfashion2_yolov8s-seg.pt",
    ],
    "anatomy": [
        "Anzhc Breasts Seg v1 1024m.pt",
        "Anzhc Breasts Seg v1 1024s.pt",
        "Anzhc Breasts Seg v1 1024n.pt",
        "skin_yolov8m-seg_400.pt",
    ],
}

ANIME_ARCH_TOKENS = (
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
    "noob",
    "animagine",
    "pony",
    "nai",
    "anime",
)

REALISM_ARCH_TOKENS = (
    "krea2",
    "flux",
    "sdxl_base",
    "sd35",
    "qwen",
    "z_image",
    "hunyuan",
    "wan",
    "chroma",
)

_SEGM_NAME_RE = re.compile(r"(?:^|[\s_-])seg(?:m|ment)?(?:[\s_.-]|$)", re.IGNORECASE)


def _is_segm_model_name(filename: str) -> bool:
    if not filename:
        return False
    info = MODEL_ENDPOINTS.get(filename)
    if isinstance(info, dict) and "is_segm" in info:
        return bool(info["is_segm"])
    return bool(_SEGM_NAME_RE.search(str(filename)))


def is_anime_architecture(arch_key: str = "", model_name: str = "") -> bool:
    ak = str(arch_key or "").strip().lower()
    mn = str(model_name or "").strip().lower()
    if any(tok in ak for tok in ANIME_ARCH_TOKENS):
        return True
    if any(tok in ak for tok in REALISM_ARCH_TOKENS):
        if ak == "sdxl_base" and mn and any(tok in mn for tok in ("illustrious", "noob", "animagine", "pony", "anime", "rouwei", "hassaku")):
            return True
        return False
    if mn and any(tok in mn for tok in ("illustrious", "noob", "animagine", "pony", "anime", "nai", "rouwei", "hassaku")):
        return True
    return False


def _validate_pt_file(path: str, min_bytes: int = 102400) -> bool:
    try:
        if not path or not os.path.isfile(path):
            return False
        if os.path.getsize(path) <= min_bytes:
            return False
        if path.lower().endswith(".pt"):
            with open(path, "rb") as f:
                header = f.read(4)
            if len(header) < 2 or header[:2] != b"PK":
                return False
        return True
    except Exception:
        return False


def _get_target_yolo_dir(filename: str) -> str:
    sub = "segm" if _is_segm_model_name(filename) else "bbox"
    return os.path.join(folder_paths.models_dir, "ultralytics", sub)


def _mirror_segm_models_from_bbox() -> list:
    mirrored = []
    bbox_dir = os.path.join(folder_paths.models_dir, "ultralytics", "bbox")
    segm_dir = os.path.join(folder_paths.models_dir, "ultralytics", "segm")
    if not os.path.isdir(bbox_dir):
        return mirrored
    try:
        for fname in os.listdir(bbox_dir):
            if not fname.lower().endswith((".pt", ".engine", ".onnx")) or not _is_segm_model_name(fname):
                continue
            src = os.path.join(bbox_dir, fname)
            dst = os.path.join(segm_dir, fname)
            if os.path.isfile(dst) or not _validate_pt_file(src):
                continue
            os.makedirs(segm_dir, exist_ok=True)
            tmp_dst = dst + ".part"
            try:
                shutil.copy2(src, tmp_dst)
                if _validate_pt_file(tmp_dst):
                    os.replace(tmp_dst, dst)
                    mirrored.append(fname)
                else:
                    os.remove(tmp_dst)
            except Exception as copy_err:
                print(f"[SSG Catfishin' Warning] Could not mirror segm model '{fname}': {copy_err}")
                if os.path.exists(tmp_dst):
                    try:
                        os.remove(tmp_dst)
                    except Exception:
                        pass
    except Exception as e:
        print(f"[SSG Catfishin' Warning] Failed scanning bbox dir for segm mirroring: {e}")
    return mirrored


def _stream_download_file(url: str, dest_path: str, chunk_size: int = 1048576) -> bool:
    tmp_path = f"{dest_path}.part"
    try:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        if not isinstance(url, str) or not url.startswith(("https://huggingface.co/", "https://github.com/")):
            raise ValueError(f"Download URL is not on the allowed HuggingFace/GitHub host list: {url}")
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_path, "wb") as out_file:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
        if not _validate_pt_file(tmp_path):
            print(f"[SSG Catfishin' Error] Downloaded file failed .pt magic/size validation ({url}).")
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return False
        os.replace(tmp_path, dest_path)
        return True
    except Exception as e:
        print(f"[SSG Catfishin' Error] Download failed from {url}: {e}")
        for p in (tmp_path, dest_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass
        return False


def _download_single_detector(model_key: str) -> dict:
    target = MODEL_ENDPOINTS.get(model_key)
    if not target:
        return {"success": False, "model": model_key, "error": f"Unknown detector: {model_key}"}
    fname = target["filename"]
    is_segm = _is_segm_model_name(fname)
    target_dir = _get_target_yolo_dir(fname)
    dest_path = os.path.join(target_dir, fname)

    if _validate_pt_file(dest_path):
        return {"success": True, "model": fname, "path": dest_path, "already_exists": True, "is_segm": is_segm}

    existing_path = find_yolo_model_path(fname)
    if existing_path and _validate_pt_file(existing_path):
        if is_segm and os.path.normcase(os.path.dirname(existing_path)) != os.path.normcase(target_dir):
            try:
                os.makedirs(target_dir, exist_ok=True)
                tmp_dst = dest_path + ".part"
                shutil.copy2(existing_path, tmp_dst)
                if _validate_pt_file(tmp_dst):
                    os.replace(tmp_dst, dest_path)
                    return {
                        "success": True,
                        "model": fname,
                        "path": dest_path,
                        "already_exists": True,
                        "mirrored_to_segm": True,
                        "is_segm": True,
                    }
            except Exception:
                pass
        return {"success": True, "model": fname, "path": existing_path, "already_exists": True, "is_segm": is_segm}

    print(f"[SSG Catfishin'] Downloading detector '{fname}' -> {dest_path} from {target['url']}...")
    if _stream_download_file(target["url"], dest_path):
        print(f"[SSG Catfishin'] Downloaded & verified '{fname}' to {dest_path}.")
        return {"success": True, "model": fname, "path": dest_path, "already_exists": False, "is_segm": is_segm}
    return {"success": False, "model": fname, "error": "Streaming download or .pt header validation failed."}

def _collect_installed_yolo_files():
    search_dirs = get_yolo_search_dirs()
    installed = set()
    installed_lower = set()
    for d in search_dirs:
        if os.path.isdir(d):
            try:
                for f in os.listdir(d):
                    if f.lower().endswith((".pt", ".engine", ".onnx")):
                        installed.add(f)
                        installed_lower.add(f.lower())
            except Exception:
                pass
    return search_dirs, installed, installed_lower



def get_yolo_search_dirs():
    dirs = []
    # 1. ComfyUI registered folder_paths keys (segm prioritized before bbox)
    for key in (
        "ultralytics_segm",
        "segm",
        "segmentation",
        "ultralytics",
        "ultralytics_bbox",
        "bbox",
        "yolo",
        "facedetection",
    ):
        try:
            paths = folder_paths.get_folder_paths(key)
            if paths:
                for p in paths:
                    dirs.extend([
                        os.path.join(p, "segm"),
                        p,
                        os.path.join(p, "bbox"),
                    ])
        except Exception:
            pass

    # 2. ComfyUI local models_dir subdirectories (segm prioritized before bbox)
    base_m = getattr(folder_paths, "models_dir", None)
    if base_m:
        dirs.extend([
            os.path.join(base_m, "ultralytics", "segm"),
            os.path.join(base_m, "Ultralytics", "segm"),
            os.path.join(base_m, "ultralytics", "bbox"),
            os.path.join(base_m, "Ultralytics", "bbox"),
            os.path.join(base_m, "ultralytics"),
            os.path.join(base_m, "Ultralytics"),
            os.path.join(base_m, "yolo"),
            os.path.join(base_m, "yolov8"),
            os.path.join(base_m, "facedetection"),
        ])

    # 3. External & shared roots from folder_names_and_paths (Stability Matrix / extra_model_paths.yaml)
    if hasattr(folder_paths, "folder_names_and_paths"):
        candidate_roots = []
        seen_roots = set()

        def _add_root(root_path):
            if not root_path or not isinstance(root_path, str):
                return
            norm_r = os.path.normpath(root_path)
            key_r = os.path.normcase(norm_r)
            if key_r not in seen_roots:
                seen_roots.add(key_r)
                candidate_roots.append(norm_r)

        for folder_key, entry in folder_paths.folder_names_and_paths.items():
            path_list = entry[0] if isinstance(entry, (tuple, list)) and len(entry) > 0 else []
            fk_lower = str(folder_key).lower()
            is_yolo_key = any(tok in fk_lower for tok in ("ultralytics", "yolo", "bbox", "segm", "face"))
            for p in path_list:
                if not p or not isinstance(p, str):
                    continue
                if is_yolo_key:
                    dirs.extend([
                        os.path.join(p, "segm"),
                        p,
                        os.path.join(p, "bbox"),
                    ])
                _add_root(p)
                parent_p = os.path.dirname(os.path.normpath(p))
                if parent_p and parent_p != os.path.normpath(p):
                    _add_root(parent_p)

        for root_p in candidate_roots:
            dirs.extend([
                os.path.join(root_p, "ultralytics", "segm"),
                os.path.join(root_p, "Ultralytics", "segm"),
                os.path.join(root_p, "ultralytics", "bbox"),
                os.path.join(root_p, "Ultralytics", "bbox"),
                os.path.join(root_p, "yolo"),
                os.path.join(root_p, "yolov8"),
                os.path.join(root_p, "facedetection"),
            ])

    unique_dirs = []
    seen = set()
    for d in dirs:
        if not d:
            continue
        norm = os.path.normpath(d)
        norm_key = os.path.normcase(norm)
        if norm_key not in seen and os.path.isdir(norm):
            seen.add(norm_key)
            unique_dirs.append(norm)
    return unique_dirs

def find_yolo_model_path(model_filename):
    if not model_filename or model_filename in ("None", "AUTO"):
        return None
    target_name = os.path.basename(str(model_filename))
    target_lower = target_name.lower()
    search_dirs = get_yolo_search_dirs()

    for d in search_dirs:
        full_p = os.path.join(d, target_name)
        if os.path.isfile(full_p):
            return full_p

    for d in search_dirs:
        try:
            for f in os.listdir(d):
                if f.lower() == target_lower:
                    full_p = os.path.join(d, f)
                    if os.path.isfile(full_p):
                        return full_p
        except Exception:
            pass
    return None


def register_detector_routes() -> None:
    global _DETECTOR_ROUTES_REGISTERED
    if _DETECTOR_ROUTES_REGISTERED:
        return
    try:
        _routes = PromptServer.instance.app.router

        async def _handle_catfishin_yolo_status(request):
            bbox_dir = os.path.join(folder_paths.models_dir, "ultralytics", "bbox")
            segm_dir = os.path.join(folder_paths.models_dir, "ultralytics", "segm")
            search_dirs, installed, installed_lower = _collect_installed_yolo_files()

            status_map = {}
            for key, info in MODEL_ENDPOINTS.items():
                fname = info["filename"]
                status_map[key] = {
                    "filename": fname,
                    "category": info["category"],
                    "label": info.get("label", fname),
                    "is_segm": bool(info.get("is_segm", _is_segm_model_name(fname))),
                    "is_primary_winner": bool(info.get("is_primary_winner", False)),
                    "installed": (fname in installed) or (fname.lower() in installed_lower),
                    "url": info["url"]
                }
            return web.json_response({
                "status": "success",
                "bbox_dir": bbox_dir,
                "segm_dir": segm_dir,
                "search_dirs": search_dirs,
                "installed_files": sorted(list(installed)),
                "best_pack_winners": list(BEST_PACK_WINNERS),
                "fallback_chains": DETECTOR_FALLBACK_CHAINS,
                "detectors": status_map
            })

        async def _handle_catfishin_download_yolo(request):
            try:
                data = await request.json()
                model_key = str(data.get("model", "")).strip()
                res = _download_single_detector(model_key)
                status = 200 if res.get("success") else (400 if "Unknown detector" in str(res.get("error", "")) else 500)
                return web.json_response(res, status=status)
            except Exception as e:
                print(f"[SSG Catfishin' Error] Detector download failed: {e}")
                return web.json_response({"success": False, "error": "Detector download failed."}, status=500)

        async def _handle_catfishin_download_best_pack(request):
            try:
                mirrored_segm = _mirror_segm_models_from_bbox()
                downloaded = []
                already_installed = []
                failed = []
                for model_key in BEST_PACK_WINNERS:
                    res = _download_single_detector(model_key)
                    if res.get("success"):
                        if res.get("already_exists"):
                            already_installed.append(model_key)
                            if res.get("mirrored_to_segm") and model_key not in mirrored_segm:
                                mirrored_segm.append(model_key)
                        else:
                            downloaded.append(model_key)
                    else:
                        failed.append({"model": model_key, "error": res.get("error", "Download failed")})

                _, installed, _ = _collect_installed_yolo_files()
                return web.json_response({
                    "success": len(failed) == 0,
                    "downloaded": downloaded,
                    "already_installed": already_installed,
                    "mirrored_segm": mirrored_segm,
                    "failed": failed,
                    "installed_files": sorted(list(installed)),
                })
            except Exception as e:
                print(f"[SSG Catfishin' Error] Best pack download failed: {e}")
                return web.json_response({"success": False, "error": "Best pack download failed."}, status=500)

        _routes.add_get("/ssg/catfishin/yolo_status", _handle_catfishin_yolo_status)
        _routes.add_post("/ssg/catfishin/download_yolo", _handle_catfishin_download_yolo)
        _routes.add_post("/ssg/catfishin/download_best_pack", _handle_catfishin_download_best_pack)
        _DETECTOR_ROUTES_REGISTERED = True
    except Exception:
        pass


# ==========================================================================
# 1C. PER-MODEL LEARNED SAMPLER MEMORY (user/ssg_suite/telemetry/model_pairings.json)
# ==========================================================================

CAT_MEMORY_DIR = os.path.join(get_user_ssg_dir(), "telemetry")
CAT_MEMORY_FILE = os.path.join(CAT_MEMORY_DIR, "model_pairings.json")

def _load_all_cat_pairings() -> dict:
    try:
        if os.path.isfile(CAT_MEMORY_FILE):
            with open(CAT_MEMORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Catfishin'] Warning reading model_pairings.json: {e}")
    return {}

def load_catfishin_memory(model_name: str) -> dict:
    if not model_name or model_name in ("None", ""):
        return {}
    data = _load_all_cat_pairings()
    clean_key = model_name.replace("\\", "/").strip()
    rec = data.get(clean_key) or data.get(os.path.basename(clean_key))
    if isinstance(rec, dict) and isinstance(rec.get("catfishin_memory"), dict):
        mem = dict(rec["catfishin_memory"])
        sampler = str(mem.get("sampler_name") or "").strip()
        if sampler.lower().endswith("_cfg_pp"):
            mem["sampler_name"] = "euler_ancestral"
            if str(mem.get("scheduler") or "").strip().lower() == "beta57":
                mem["scheduler"] = "simple"
        return mem
    return {}

def save_catfishin_memory(model_name: str, fields: dict):
    if not model_name or model_name in ("None", "") or not isinstance(fields, dict):
        return
    try:
        os.makedirs(CAT_MEMORY_DIR, exist_ok=True)
        clean_key = model_name.replace("\\", "/").strip()
        data = _load_all_cat_pairings()
        existing = data.get(clean_key, {})
        if not isinstance(existing, dict):
            existing = {}
        existing_mem = existing.get("catfishin_memory", {})
        if not isinstance(existing_mem, dict):
            existing_mem = {}
        existing_mem.update(fields)
        existing["catfishin_memory"] = existing_mem
        data[clean_key] = existing

        tmp_path = f"{CAT_MEMORY_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, CAT_MEMORY_FILE)
    except Exception as e:
        print(f"[SSG Catfishin'] Warning saving sampler memory: {e}")

def reset_catfishin_memory(model_name: str) -> bool:
    if not model_name or model_name in ("None", ""):
        return False
    try:
        data = _load_all_cat_pairings()
        clean_key = model_name.replace("\\", "/").strip()
        base_key = os.path.basename(clean_key)
        changed = False
        for k in (clean_key, base_key):
            if isinstance(data.get(k), dict) and "catfishin_memory" in data[k]:
                del data[k]["catfishin_memory"]
                changed = True
                if len(data[k]) == 0:
                    del data[k]
        if changed:
            os.makedirs(CAT_MEMORY_DIR, exist_ok=True)
            tmp_path = f"{CAT_MEMORY_FILE}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_path, CAT_MEMORY_FILE)
        return True
    except Exception as e:
        print(f"[SSG Catfishin'] Warning resetting sampler memory: {e}")
        return False



def register_sampler_memory_routes() -> None:
    global _SAMPLER_MEMORY_ROUTES_REGISTERED
    if _SAMPLER_MEMORY_ROUTES_REGISTERED:
        return
    try:
        _cat_routes = PromptServer.instance.app.router

        async def _handle_catfishin_mem_load(request):
            model_name = request.query.get("model", "")
            mem = load_catfishin_memory(model_name)
            return web.json_response({"success": bool(mem), "catfishin_memory": mem})

        async def _handle_catfishin_mem_save(request):
            try:
                body = await request.json()
                model_name = body.get("model_name", "")
                fields = body.get("catfishin_memory", {})
                if not model_name or model_name in ("None", ""):
                    return web.json_response({"success": False, "error": "Invalid model_name"}, status=400)
                save_catfishin_memory(model_name, fields)
                return web.json_response({"success": True})
            except Exception as e:
                print(f"[SSG Catfishin' Error] Failed saving sampler memory: {e}")
                return web.json_response({"success": False, "error": "Failed to save sampler memory."}, status=500)

        async def _handle_catfishin_mem_reset(request):
            try:
                body = await request.json()
                model_name = body.get("model_name", "")
                if not model_name or model_name in ("None", ""):
                    return web.json_response({"success": False, "error": "Invalid model_name"}, status=400)
                ok = reset_catfishin_memory(model_name)
                return web.json_response({"success": ok})
            except Exception as e:
                print(f"[SSG Catfishin' Error] Failed resetting sampler memory: {e}")
                return web.json_response({"success": False, "error": "Failed to reset sampler memory."}, status=500)

        _cat_routes.add_get("/ssg/catfishin/sampler_memory/load", _handle_catfishin_mem_load)
        _cat_routes.add_post("/ssg/catfishin/sampler_memory/save", _handle_catfishin_mem_save)
        _cat_routes.add_post("/ssg/catfishin/sampler_memory/reset", _handle_catfishin_mem_reset)
        _SAMPLER_MEMORY_ROUTES_REGISTERED = True
    except Exception:
        pass
