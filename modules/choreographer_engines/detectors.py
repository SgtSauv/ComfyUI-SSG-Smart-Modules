# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/detectors.py
# Status: Detector Weight Discovery Registry & On-Demand Auto-Fetch Helpers.
# ==========================================================================

import os
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .state_and_grid import (
    YOLO,
    _SUITE_ROOT,
    av,
    cv2,
    folder_paths,
    ort,
    rank_yolo_weights,
    resolve_best_yolo,
)


# ==============================================================================
# 1. DETECTOR WEIGHT DISCOVERY & ON-DEMAND AUTO-FETCH REGISTRY
# ==============================================================================

DETECTOR_ENDPOINTS: Dict[str, Dict[str, Any]] = {
    "dwpose_det": {
        "filename": "yolox_l.onnx",
        "subdir": os.path.join("onnx", "dwpose"),
        "url": "https://huggingface.co/yzd-v/DWPose/resolve/main/yolox_l.onnx",
        "pass": "pose",
        "label": "DWPose Person Detector (YOLOX-L ONNX)",
    },
    "dwpose_pose": {
        "filename": "dw-ll_ucoco_384.onnx",
        "subdir": os.path.join("onnx", "dwpose"),
        "url": "https://huggingface.co/yzd-v/DWPose/resolve/main/dw-ll_ucoco_384.onnx",
        "pass": "pose",
        "label": "DWPose WholeBody Pose (133-pt ONNX)",
    },
    "depth_anything_v2": {
        "filename": "depth_anything_v2_vits.onnx",
        "subdir": os.path.join("onnx", "depth-anything"),
        "url": "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx",
        "pass": "depth",
        "label": "Depth Anything V2 Small (ONNX)",
    },
    "face_yolo": {
        "filename": "face_yolov8m.pt",
        "subdir": os.path.join("ultralytics", "bbox"),
        "url": "https://huggingface.co/Bingsu/adetailer/resolve/main/face_yolov8m.pt",
        "pass": "face_mask",
        "label": "Face YOLOv8m Detector",
    },
}


def _get_models_root() -> str:
    if folder_paths is not None and getattr(folder_paths, "models_dir", None):
        return folder_paths.models_dir
    return os.path.abspath(os.path.join(_SUITE_ROOT, "..", "..", "models"))


def _get_custom_nodes_root() -> str:
    return os.path.abspath(os.path.join(_SUITE_ROOT, ".."))


def _stream_download_file(url: str, dest_path: str, chunk_size: int = 1048576) -> bool:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    tmp_path = f"{dest_path}.part"
    try:
        if not isinstance(url, str) or not url.startswith(("https://huggingface.co/", "https://github.com/")):
            raise ValueError(f"Download URL is not on the allowed HuggingFace/GitHub host list: {url}")
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, "wb") as out_f:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out_f.write(chunk)
        os.replace(tmp_path, dest_path)
        return True
    except Exception as e:
        print(f"[SSG Choreographer Warning] Download failed from {url}: {e}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False


def _scan_files_in_dirs(dirs: List[str], exts: Tuple[str, ...]) -> List[str]:
    found: List[str] = []
    seen = set()
    for d in dirs:
        if not d or not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for fn in sorted(files):
                if fn.lower().endswith(exts):
                    full = os.path.join(root, fn)
                    key = os.path.normcase(os.path.normpath(full))
                    if key not in seen:
                        seen.add(key)
                        found.append(full)
    return found


def discover_detector_weights() -> Dict[str, Any]:
    models_root = _get_models_root()
    cn_aux_ckpts = os.path.join(_get_custom_nodes_root(), "comfyui_controlnet_aux", "ckpts")

    pose_dirs = [
        os.path.join(models_root, "onnx", "dwpose"),
        os.path.join(models_root, "onnx"),
        os.path.join(models_root, "dwpose"),
        os.path.join(models_root, "detection"),
        os.path.join(models_root, "ultralytics", "segm"),
        os.path.join(models_root, "Ultralytics", "segm"),
        cn_aux_ckpts,
    ]
    depth_dirs = [
        os.path.join(models_root, "onnx", "depth-anything"),
        os.path.join(models_root, "onnx"),
        os.path.join(models_root, "depthanything"),
        os.path.join(models_root, "depth"),
        cn_aux_ckpts,
    ]
    face_dirs = [
        os.path.join(models_root, "ultralytics", "bbox"),
        os.path.join(models_root, "Ultralytics", "bbox"),
        os.path.join(models_root, "ultralytics", "segm"),
        os.path.join(models_root, "facedetection"),
        os.path.join(models_root, "yolo"),
    ]

    pose_files = _scan_files_in_dirs(pose_dirs, (".onnx", ".pt"))
    depth_files = _scan_files_in_dirs(depth_dirs, (".onnx", ".safetensors", ".pth", ".pt"))
    face_files = _scan_files_in_dirs(face_dirs, (".pt", ".onnx"))

    dwpose_det = dwpose_pose_onnx = dwpose_pose_ts = None
    yolo_pose_candidates = []
    for p in pose_files:
        fl = os.path.basename(p).lower()
        if dwpose_det is None and fl.endswith(".onnx") and "yolox" in fl:
            dwpose_det = p
        if dwpose_pose_onnx is None and fl.endswith(".onnx") and ("dw-ll_ucoco" in fl or "dwpose" in fl):
            dwpose_pose_onnx = p
        if dwpose_pose_ts is None and fl.endswith(".pt") and ("dw-ll_ucoco" in fl and "torchscript" in fl):
            dwpose_pose_ts = p
        if fl.endswith(".pt") and ("pose" in fl and "yolo" in fl):
            yolo_pose_candidates.append(p)
    yolo_pose_ranked = rank_yolo_weights(
        candidates=yolo_pose_candidates, slot="pose", task="pose", require_task=True, extensions=(".pt",)
    )
    yolo_pose_pt = resolve_best_yolo(
        candidates=yolo_pose_ranked,
        slot="pose",
        task="pose",
        require_task=True,
        module_key="choreographer",
        slot_key="pose",
        extensions=(".pt",),
    )

    depth_onnx = depth_safetensors = None
    for p in depth_files:
        fl = os.path.basename(p).lower()
        pl = p.lower().replace("\\", "/")
        if depth_onnx is None and fl.endswith(".onnx") and ("depth" in fl or "depth-anything" in pl):
            depth_onnx = p
        if fl.endswith(".safetensors") and "depth_anything_v2" in fl:
            if "vits" in fl or depth_safetensors is None:
                depth_safetensors = p

    face_yolo_ranked = rank_yolo_weights(
        candidates=[p for p in face_files if p.lower().endswith(".pt")],
        slot="face",
        extensions=(".pt",),
    )
    face_yolo_path = resolve_best_yolo(
        candidates=face_yolo_ranked,
        slot="face",
        module_key="choreographer",
        slot_key="face",
        extensions=(".pt",),
    )
    if face_yolo_path is None:
        for p in face_files:
            fl = os.path.basename(p).lower()
            if fl.endswith(".pt") and ("face" in fl or "head" in fl):
                face_yolo_path = p
                break

    lineart_onnx = None
    for p in _scan_files_in_dirs([os.path.join(models_root, "onnx"), cn_aux_ckpts], (".onnx",)):
        fl = os.path.basename(p).lower()
        if "lineart" in fl or "sk_model" in fl:
            lineart_onnx = p
            break

    # Person segmentation YOLO weights (prefer dedicated person*-seg.pt, then general COCO *-seg.pt)
    seg_dirs = [
        os.path.join(models_root, "ultralytics", "segm"),
        os.path.join(models_root, "Ultralytics", "segm"),
        os.path.join(models_root, "yolo"),
    ]
    seg_files = _scan_files_in_dirs(seg_dirs, (".pt",))
    person_seg_candidates = []
    general_seg_candidates = []
    for p in seg_files:
        fl = os.path.basename(p).lower()
        if "seg" not in fl or "yolo" not in fl:
            continue
        if "deepfashion" in fl or "skin" in fl or "face" in fl or "hand" in fl or "foot" in fl:
            continue
        if "person" in fl:
            person_seg_candidates.append(p)
        else:
            general_seg_candidates.append(p)
    person_seg_pt = None
    if person_seg_candidates:
        person_seg_pt = person_seg_candidates[0]
    elif general_seg_candidates:
        # Prefer larger/newer general COCO seg weights
        general_seg_candidates.sort(key=lambda x: os.path.basename(x).lower(), reverse=True)
        person_seg_pt = general_seg_candidates[0]

    pose_ready = bool((dwpose_det and (dwpose_pose_onnx or dwpose_pose_ts)) or (yolo_pose_pt and YOLO is not None))
    depth_ready = bool(depth_onnx is not None or depth_safetensors is not None)
    face_ready = bool((face_yolo_path and YOLO is not None) or (cv2 is not None))
    person_seg_ready = bool(person_seg_pt and YOLO is not None)

    return {
        "onnxruntime_available": ort is not None,
        "ultralytics_available": YOLO is not None,
        "av_available": av is not None,
        "cv2_available": cv2 is not None,
        "dwpose_det": dwpose_det,
        "dwpose_pose_onnx": dwpose_pose_onnx,
        "dwpose_pose_ts": dwpose_pose_ts,
        "yolo_pose_pt": yolo_pose_pt,
        "depth_onnx": depth_onnx,
        "depth_safetensors": depth_safetensors,
        "lineart_onnx": lineart_onnx,
        "face_yolo": face_yolo_path,
        "person_seg_pt": person_seg_pt,
        "passes": {
            "source_video": {
                "installed": True,
                "backend": "aligned_rgb",
            },
            "pose": {
                "installed": pose_ready,
                "backend": (
                    "dwpose_onnx" if (dwpose_det and dwpose_pose_onnx and ort is not None)
                    else ("dwpose_torchscript" if (dwpose_det and dwpose_pose_ts)
                    else ("yolo_pose" if (yolo_pose_pt and YOLO is not None) else "opencv_fallback"))
                ),
            },
            "depth": {
                "installed": depth_ready,
                "backend": (
                    "depth_anything_v2_onnx" if (depth_onnx and ort is not None)
                    else ("depth_anything_v2_pt" if depth_safetensors else "opencv_fallback")
                ),
            },
            "canny": {"installed": cv2 is not None, "backend": "opencv_canny"},
            "lineart": {
                "installed": True,
                "backend": "lineart_onnx" if (lineart_onnx and ort is not None) else "xdog_opencv",
            },
            "face_mask": {
                "installed": face_ready,
                "backend": (
                    "face_yolo" if (face_yolo_path and YOLO is not None)
                    else ("dwpose_or_haar" if cv2 is not None else "unavailable")
                ),
            },
            "face_video": {
                "installed": face_ready,
                "backend": (
                    "face_yolo_512" if (face_yolo_path and YOLO is not None)
                    else ("dwpose_or_haar_512" if cv2 is not None else "unavailable")
                ),
            },
            "person_mask": {
                "installed": person_seg_ready,
                "backend": (
                    os.path.basename(person_seg_pt) if person_seg_ready
                    else ("bbox_fallback" if (ort is not None and dwpose_det) else "unavailable")
                ),
            },
        },
    }


def ensure_detector_weight(detector_key: str) -> Optional[str]:
    info = DETECTOR_ENDPOINTS.get(detector_key)
    if not info:
        return None
    dest = os.path.join(_get_models_root(), info["subdir"], info["filename"])
    if os.path.isfile(dest) and os.path.getsize(dest) > 1024:
        return dest
    print(f"[SSG Choreographer] Auto-fetching '{info['filename']}' -> {dest} ...")
    if _stream_download_file(info["url"], dest):
        return dest
    return None
