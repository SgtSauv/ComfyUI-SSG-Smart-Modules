# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_dit_head_refiner.py
# Status: Standalone DiT Multi-Cast Head+Hair Identity Refiner Engine.
# ==========================================================================

import os
import re
import gc
import math
import torch
import torch.nn.functional as F
import numpy as np
import cv2

import folder_paths
import comfy.utils
import comfy.sd
import comfy.model_management as mm
import nodes

from ssg_model_matrix import (
    get_model_family_spec,
    is_distilled_family,
)
from ssg_prompt_core import (
    encode_text_safe,
    sanitize_prompt_tokens,
    migrate_box_to_anchor_xy,
)
from ssg_regional_engine import (
    DIT_TOKEN_GATED_LORA_COMPENSATION,
    DIT_TOKEN_GATED_LORA_MAX_WEIGHT,
    is_unet_architecture,
    is_distilled_model,
    find_actual_lora_path,
    attach_reference_latents,
    apply_embedded_guidance,
    safe_cleanup_patched_model,
    resolve_full_body_footprint,
)

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    YOLO = None
    ULTRALYTICS_AVAILABLE = False

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

DEFAULT_FACE_DETECTOR = "face_yolov8m.pt"
FALLBACK_FACE_DETECTORS = ("face_yolov8m.pt", "face_yolov8n_v2.pt", "face_yolov8n.pt")
DEFAULT_HEADHAIR_DETECTOR = "Anzhc HeadHair seg y8m.pt"

MIN_FACE_CONF = 0.35
MIN_FACE_CONF_NO_LORA = 0.45
MIN_FACE_ASPECT_RATIO = 0.40
MAX_FACE_ASPECT_RATIO = 2.20
MIN_HEAD_MASK_AREA_PX = 24 * 24
MAX_HEAD_MASK_AREA_RATIO = 0.25

_VIDEO_FAMILY_TOKENS = (
    "video", "wan_", "wan2", "ltx", "mochi", "cogvideo",
    "animatediff", "svd", "hunyuan_video", "cosmos", "seedance",
)

_MULTI_SUBJECT_HEADER_RE = re.compile(
    r"\b(?:"
    r"[2-9]\s*(?:girls?|boys?|women|men|people|characters?|females?|males?)"
    r"|multiple\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|two\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|three\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|four\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|five\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|six\s+(?:girls?|boys?|women|men|people|characters?)"
    r"|lesbian\s+(?:couple|group)|yuri|yaoi|couple|duo|trio|quartet|group\s+shot|crowd"
    r"|on\s+the\s+left|on\s+the\s+right|in\s+the\s+center|left\s+side|right\s+side"
    r")\b",
    re.IGNORECASE,
)

_RAW_LORA_SYNTAX_RE = re.compile(r"<lora:[^>]+>", re.IGNORECASE)

_NEUTRAL_QUALITY_LIGHTING_RE = re.compile(
    r"\b(?:"
    r"masterpiece|best\s+quality|high\s+quality|ultra[\s-]detailed|highly\s+detailed|sharp\s+focus"
    r"|photorealistic|photo[\s-]?realistic|hyperrealistic|cinematic|film\s+grain|35mm|8k|4k"
    r"|anime|cel[\s-]shaded|illustration|digital\s+painting|oil\s+painting|painterly|semi[\s-]realistic"
    r"|lighting|light|sunlight|daylight|moonlight|neon|rim\s+light|backlit|soft\s+shadows|warm\s+glow"
    r"|golden\s+hour|studio\s+light|natural\s+light|ambient|volumetric|chiaroscuro|dramatic\s+shadows"
    r"|dry\s+skin|matte\s+skin|natural\s+matte\s+skin\s+texture|natural\s+skin\s+texture"
    r")\b",
    re.IGNORECASE,
)

_IDENTITY_HAIR_FACE_RE = re.compile(
    r"\b(?:"
    r"hair|bangs|ponytail|twintails|pigtails|braid|braids|bun|bob|pixie|undercut|mohawk|ahoge|curls|wavy|straight"
    r"|blonde|brunette|redhead|ginger|auburn|silver|white|black|pink|blue|green|purple|violet|teal|platinum"
    r"|eyes|iris|irises|pupils|sclera|spiral|ringed|slit|heterochromia|glowing|eyebrows|eyelashes|freckles|mole|scar|dimples|lips|nose|jawline|cheekbones|face|portrait"
    r"|skin|complexion|pale|fair|tan|olive|ebony|dark\s+skin|porcelain"
    r"|elf|ears|horns|fangs|glasses|eyepatch|makeup|lipstick|blush|eyeliner|beard|mustache|stubble"
    r")\b",
    re.IGNORECASE,
)

_GENERIC_STUNT_ONLY_RE = re.compile(
    r"^(?:1girl|1boy|solo|woman|man|girl|boy|female|male|person|standing|sitting|kneeling|lying|posing|[\s,.;:-]+)+$",
    re.IGNORECASE,
)

_YOLO_CACHE = {}


def _is_video_family(family_key, spec=None) -> bool:
    if spec is not None and bool(getattr(spec, "is_video", False)):
        return True
    fk = str(family_key or "").strip().lower()
    return any(tok in fk for tok in _VIDEO_FAMILY_TOKENS)


def _extract_box_loras(box: dict, unified_slots: dict = None, regional_lora_map: dict = None) -> list:
    """Collects all valid Character LoRA dicts assigned strictly to this single box."""
    if not isinstance(box, dict):
        return []
    bid = int(box.get("id", 0) or 0)
    raw_items = []
    for key in ("loras", "lora_stack"):
        val = box.get(key)
        if isinstance(val, list):
            raw_items.extend(val)
        elif isinstance(val, dict):
            raw_items.append(val)
    for key in ("matched_lora", "lora"):
        val = box.get(key)
        if isinstance(val, dict):
            raw_items.append(val)
    if isinstance(unified_slots, dict) and bid > 0:
        slot = unified_slots.get(f"slot_{bid}")
        if isinstance(slot, dict) and isinstance(slot.get("lora"), dict):
            raw_items.append(slot["lora"])
    if isinstance(regional_lora_map, dict) and bid > 0:
        for k in (bid, str(bid)):
            val = regional_lora_map.get(k)
            if isinstance(val, dict):
                raw_items.append(val)
            elif isinstance(val, list):
                raw_items.extend(val)
    deduped, seen_files = [], set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        fname = str(item.get("file") or item.get("lora_name") or item.get("name") or "").strip()
        if not fname or fname.lower() == "none":
            continue
        norm_k = os.path.normcase(os.path.basename(fname))
        if norm_k not in seen_files:
            seen_files.add(norm_k)
            deduped.append(item)
    return deduped


def _extract_dna_text(dna_payload, is_booru: bool = False) -> str:
    """Extracts facial/hair/skin identity text from a Build-a-Bae DNA payload."""
    if isinstance(dna_payload, str):
        return dna_payload.strip()
    if not isinstance(dna_payload, dict) or not dna_payload:
        return ""
    compiled = dna_payload.get("compiled_dialects")
    if isinstance(compiled, dict):
        pos_bucket = compiled.get("positive")
        if isinstance(pos_bucket, dict):
            order = ("booru", "pony", "prose", "natural") if is_booru else ("natural", "prose", "booru", "pony")
            for k in order:
                v = pos_bucket.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    for k in ("_compiled_positive", "positive", "prompt", "description"):
        v = dna_payload.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    parts = []
    for k in ("name", "hair", "hairstyle", "hair_color", "eyes", "eye_color", "skin", "skin_tone", "face", "features"):
        v = dna_payload.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v.strip())
        elif isinstance(v, list):
            parts.extend(str(x).strip() for x in v if str(x).strip())
    return ", ".join(parts)


def _box_has_identity_signal(box: dict, unified_slots: dict = None, regional_lora_map: dict = None) -> bool:
    if not isinstance(box, dict):
        return False
    if _extract_box_loras(box, unified_slots=unified_slots, regional_lora_map=regional_lora_map):
        return True
    dna_payload = box.get("dna_payload")
    if isinstance(dna_payload, dict) and len(dna_payload) > 0:
        return True
    if isinstance(dna_payload, str) and dna_payload.strip():
        return True
    actor = str(box.get("actor") or "").strip().lower()
    if actor.startswith("dna:"):
        return True
    if str(box.get("dna_name") or box.get("character_name") or box.get("identity_anchor") or "").strip():
        return True

    bid = int(box.get("id", 0) or 0)
    slot_prompt = ""
    if isinstance(unified_slots, dict) and bid > 0:
        slot = unified_slots.get(f"slot_{bid}")
        if isinstance(slot, dict):
            slot_prompt = str(slot.get("prompt") or "").strip()
    box_prompt = str(
        box.get("compiled_prompt")
        or box.get("prompt")
        or box.get("user_prompt")
        or slot_prompt
        or ""
    ).strip()
    if not box_prompt:
        return False
    if _IDENTITY_HAIR_FACE_RE.search(box_prompt):
        return True
    if not _GENERIC_STUNT_ONLY_RE.match(box_prompt):
        return True
    return False


def should_run_dit_head_refiner(
    sorted_boxes,
    family_key,
    spec=None,
    unified_slots=None,
    regional_lora_map=None,
) -> bool:
    """
    Activation gate for the standalone DiT Multi-Cast Head+Hair Identity Refiner:
      1. Bucket 4 / non-UNet image DiT (not UNet and not a video family),
      2. len(sorted_boxes) >= 2, and
      3. At least one active box has a Character LoRA OR Build-a-Bae DNA / regional identity.
    """
    if not isinstance(sorted_boxes, (list, tuple)) or len(sorted_boxes) < 2:
        return False
    resolved_spec = spec if spec is not None else (get_model_family_spec(family_key) if family_key else None)
    if is_unet_architecture(family_key, resolved_spec):
        return False
    if _is_video_family(family_key, resolved_spec):
        return False
    for box in sorted_boxes:
        if _box_has_identity_signal(box, unified_slots=unified_slots, regional_lora_map=regional_lora_map):
            return True
    return False

# ==========================================================================
# 2. YOLO DETECTOR LOOKUP & COMBINED FACE + SIGNATURE HAIR MASKING
# ==========================================================================

def _get_detector_search_dirs() -> list:
    dirs = []
    models_dir = getattr(folder_paths, "models_dir", None)
    if models_dir:
        dirs.extend([
            os.path.join(models_dir, "ultralytics", "bbox"),
            os.path.join(models_dir, "Ultralytics", "bbox"),
            os.path.join(models_dir, "ultralytics", "segm"),
            os.path.join(models_dir, "Ultralytics", "segm"),
            os.path.join(models_dir, "yolo"),
            os.path.join(models_dir, "yolov8"),
            os.path.join(models_dir, "facedetection"),
        ])
    for key in ("ultralytics_bbox", "ultralytics_segm", "ultralytics", "yolo", "yolov8"):
        try:
            for p in folder_paths.get_folder_paths(key) or []:
                if p:
                    dirs.extend([p, os.path.join(p, "bbox"), os.path.join(p, "segm")])
        except Exception:
            pass
    fmap = getattr(folder_paths, "folder_names_and_paths", None)
    if isinstance(fmap, dict):
        for fkey, entry in fmap.items():
            fk_low = str(fkey).lower()
            if not any(tok in fk_low for tok in ("ultralytics", "yolo", "bbox", "segm", "face")):
                continue
            plist = entry[0] if isinstance(entry, (tuple, list)) and len(entry) > 0 else []
            for p in plist:
                if p and isinstance(p, str):
                    dirs.extend([p, os.path.join(p, "bbox"), os.path.join(p, "segm")])
    unique_dirs, seen = [], set()
    for d in dirs:
        if not d:
            continue
        norm = os.path.normpath(d)
        k = os.path.normcase(norm)
        if k not in seen and os.path.isdir(norm):
            seen.add(k)
            unique_dirs.append(norm)
    return unique_dirs


def _find_detector_model_path(model_filename: str):
    if not model_filename or str(model_filename).lower() == "none":
        return None
    if os.path.isfile(model_filename):
        return model_filename
    target = os.path.basename(str(model_filename))
    target_low = target.lower()
    search_dirs = _get_detector_search_dirs()
    for d in search_dirs:
        p = os.path.join(d, target)
        if os.path.isfile(p):
            return p
    for d in search_dirs:
        try:
            for fn in os.listdir(d):
                if fn.lower() == target_low:
                    p = os.path.join(d, fn)
                    if os.path.isfile(p):
                        return p
        except Exception:
            pass
    return None


def _load_yolo_detector(model_filename: str):
    if not ULTRALYTICS_AVAILABLE or YOLO is None:
        return None
    model_path = _find_detector_model_path(model_filename)
    if not model_path:
        return None
    cache_key = os.path.normcase(os.path.abspath(model_path))
    if cache_key in _YOLO_CACHE:
        return _YOLO_CACHE[cache_key]
    try:
        det = YOLO(model_path)
        _YOLO_CACHE[cache_key] = det
        return det
    except Exception:
        return None


def _detect_faces_with_conf_rgb(
    img_rgb_u8: np.ndarray,
    min_face_size: int = 24,
    min_conf: float = MIN_FACE_CONF,
) -> list:
    det = None
    for cand in FALLBACK_FACE_DETECTORS:
        det = _load_yolo_detector(cand)
        if det is not None:
            break
    if det is None:
        return []
    if img_rgb_u8.ndim == 3 and img_rgb_u8.shape[-1] > 3:
        img_rgb_u8 = np.ascontiguousarray(img_rgb_u8[:, :, :3])
    h, w = img_rgb_u8.shape[:2]
    img_bgr = cv2.cvtColor(img_rgb_u8, cv2.COLOR_RGB2BGR)
    faces = []
    try:
        results = det.predict(img_bgr, conf=max(0.10, float(min_conf)), verbose=False)
        for res in results or []:
            boxes = getattr(res, "boxes", None)
            if boxes is None or len(boxes) == 0:
                continue
            xyxy_arr = boxes.xyxy.cpu().numpy() if hasattr(boxes.xyxy, "cpu") else np.asarray(boxes.xyxy)
            raw_conf = getattr(boxes, "conf", None)
            conf_arr = (
                raw_conf.cpu().numpy() if (raw_conf is not None and hasattr(raw_conf, "cpu"))
                else (np.asarray(raw_conf) if raw_conf is not None else None)
            )
            for idx, row in enumerate(xyxy_arr):
                conf_val = float(conf_arr[idx]) if (conf_arr is not None and idx < len(conf_arr)) else 1.0
                if conf_val < float(min_conf):
                    continue
                x1 = max(0, min(w - 1, int(round(float(row[0])))))
                y1 = max(0, min(h - 1, int(round(float(row[1])))))
                x2 = max(x1 + 1, min(w, int(round(float(row[2])))))
                y2 = max(y1 + 1, min(h, int(round(float(row[3])))))
                fw, fh = (x2 - x1), (y2 - y1)
                if fw < min_face_size or fh < min_face_size:
                    continue
                aspect = float(fw) / float(max(1, fh))
                if aspect < MIN_FACE_ASPECT_RATIO or aspect > MAX_FACE_ASPECT_RATIO:
                    continue
                faces.append({"bbox": (x1, y1, x2, y2), "conf": conf_val})
    except Exception:
        return []
    faces.sort(key=lambda item: ((item["bbox"][0] + item["bbox"][2]) * 0.5, item["bbox"][1]))
    return faces


def _detect_faces_rgb(img_rgb_u8: np.ndarray, min_face_size: int = 24) -> list:
    return [item["bbox"] for item in _detect_faces_with_conf_rgb(img_rgb_u8, min_face_size=min_face_size)]


def _validate_head_mask(head_info: dict, img_h: int, img_w: int, has_lora: bool = True) -> tuple[bool, str]:
    """Safety guard before inpainting a head region to prevent false-positive head erasure."""
    if not isinstance(head_info, dict):
        return False, "invalid_head_info"
    bbox = head_info.get("face_bbox")
    if not isinstance(bbox, (tuple, list)) or len(bbox) != 4:
        return False, "missing_face_bbox"
    fx1, fy1, fx2, fy2 = bbox
    fw, fh = int(fx2) - int(fx1), int(fy2) - int(fy1)
    if fw < 24 or fh < 24:
        return False, f"face_too_small({fw}x{fh})"
    aspect = float(fw) / float(max(1, fh))
    if aspect < MIN_FACE_ASPECT_RATIO or aspect > MAX_FACE_ASPECT_RATIO:
        return False, f"implausible_aspect({aspect:.2f})"
    min_req_conf = MIN_FACE_CONF if has_lora else MIN_FACE_CONF_NO_LORA
    conf_val = head_info.get("face_conf")
    if conf_val is not None and float(conf_val) < min_req_conf:
        return False, f"low_conf({float(conf_val):.2f}<{min_req_conf:.2f})"
    mask_px = head_info.get("mask_px")
    if mask_px is None or not isinstance(mask_px, np.ndarray) or mask_px.shape[:2] != (img_h, img_w):
        return False, "invalid_mask_shape"
    if not np.isfinite(mask_px).all():
        return False, "non_finite_mask"
    active_px = float((mask_px > 0.25).sum())
    canvas_area = float(max(1, img_h * img_w))
    if active_px < float(MIN_HEAD_MASK_AREA_PX):
        return False, f"mask_too_small({int(active_px)}px)"
    if (active_px / canvas_area) > MAX_HEAD_MASK_AREA_RATIO:
        return False, f"mask_too_large({active_px / canvas_area:.2%})"
    return True, "ok"


def _detect_headhair_masks_rgb(img_rgb_u8: np.ndarray) -> list:
    det = _load_yolo_detector(DEFAULT_HEADHAIR_DETECTOR)
    if det is None:
        return []
    h, w = img_rgb_u8.shape[:2]
    img_bgr = cv2.cvtColor(img_rgb_u8, cv2.COLOR_RGB2BGR)
    entries = []
    try:
        results = det.predict(img_bgr, conf=0.25, verbose=False)
        for res in results or []:
            raw_masks = None
            masks_obj = getattr(res, "masks", None)
            if masks_obj is not None and getattr(masks_obj, "data", None) is not None:
                m_data = masks_obj.data
                raw_masks = m_data.cpu().numpy() if hasattr(m_data, "cpu") else np.asarray(m_data)
            boxes = getattr(res, "boxes", None)
            xyxy_arr = None
            if boxes is not None and len(boxes) > 0:
                xyxy_arr = boxes.xyxy.cpu().numpy() if hasattr(boxes.xyxy, "cpu") else np.asarray(boxes.xyxy)
            if raw_masks is not None and len(raw_masks) > 0:
                for idx in range(len(raw_masks)):
                    m = raw_masks[idx].astype(np.float32)
                    if m.shape[0] != h or m.shape[1] != w:
                        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
                    m_bin = (m > 0.45).astype(np.float32)
                    if float(m_bin.sum()) < 64.0:
                        continue
                    ys, xs = np.where(m_bin > 0.5)
                    bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
                    entries.append({"mask": m_bin, "bbox": bbox})
            elif xyxy_arr is not None:
                for row in xyxy_arr:
                    x1 = max(0, min(w - 1, int(round(float(row[0])))))
                    y1 = max(0, min(h - 1, int(round(float(row[1])))))
                    x2 = max(x1 + 1, min(w, int(round(float(row[2])))))
                    y2 = max(y1 + 1, min(h, int(round(float(row[3])))))
                    m_bin = np.zeros((h, w), dtype=np.float32)
                    cv2.ellipse(
                        m_bin, center=((x1 + x2) // 2, (y1 + y2) // 2),
                        axes=(max(1, (x2 - x1) // 2), max(1, (y2 - y1) // 2)),
                        angle=0, startAngle=0, endAngle=360, color=1.0, thickness=-1,
                    )
                    entries.append({"mask": m_bin, "bbox": (x1, y1, x2, y2)})
    except Exception:
        return []
    return entries

def build_head_hair_union_masks(face_bboxes: list, hair_entries: list, img_h: int, img_w: int) -> list:
    """
    Unions each detected face's dilated mask with any overlapping Anzhc HeadHair
    segmentation mask (`np.maximum(face_mask, hair_mask)`), falling back to an
    expanded head-and-hair crown ellipse above/around the face when absent.
    Applies smooth Gaussian feathering in pixel space.
    """
    results = []
    for face_idx, face_item in enumerate(face_bboxes):
        if isinstance(face_item, dict):
            fx1, fy1, fx2, fy2 = face_item["bbox"]
            face_conf = face_item.get("conf")
        else:
            fx1, fy1, fx2, fy2 = face_item
            face_conf = None
        fw = max(1, fx2 - fx1)
        fh = max(1, fy2 - fy1)
        fcx = 0.5 * (fx1 + fx2)
        fcy = 0.5 * (fy1 + fy2)

        face_mask = np.zeros((img_h, img_w), dtype=np.float32)
        dil_x = max(4, int(round(fw * 0.16)))
        dil_y = max(4, int(round(fh * 0.16)))
        cv2.ellipse(
            face_mask,
            center=(int(round(fcx)), int(round(fcy))),
            axes=(max(1, int(round(fw * 0.5)) + dil_x), max(1, int(round(fh * 0.5)) + dil_y)),
            angle=0, startAngle=0, endAngle=360, color=1.0, thickness=-1,
        )

        face_area = max(1.0, float((face_mask > 0.5).sum()))
        union_mask = face_mask.copy()
        used_hair_seg = False
        for h_ent in hair_entries or []:
            h_mask = h_ent.get("mask")
            if h_mask is None:
                continue
            if h_mask.shape[0] != img_h or h_mask.shape[1] != img_w:
                h_mask = cv2.resize(h_mask.astype(np.float32), (img_w, img_h), interpolation=cv2.INTER_LINEAR)
            h_bin = (h_mask > 0.45).astype(np.float32)
            overlap = float(((face_mask > 0.5) & (h_bin > 0.5)).sum())
            cx_i = max(0, min(img_w - 1, int(round(fcx))))
            cy_i = max(0, min(img_h - 1, int(round(fcy))))
            top_y = max(0, min(img_h - 1, int(round(fy1 + fh * 0.15))))
            if (overlap / face_area) >= 0.12 or h_bin[cy_i, cx_i] > 0.5 or h_bin[top_y, cx_i] > 0.5:
                k_sz = max(3, int(round(min(fw, fh) * 0.08)) | 1)
                k_el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_sz, k_sz))
                h_dil = cv2.dilate(h_bin, k_el)
                union_mask = np.maximum(union_mask, h_dil)
                used_hair_seg = True

        if not used_hair_seg:
            fallback_hair = np.zeros((img_h, img_w), dtype=np.float32)
            cv2.ellipse(
                fallback_hair,
                center=(int(round(fcx)), int(round(fcy - fh * 0.18))),
                axes=(max(1, int(round(fw * 0.92))), max(1, int(round(fh * 1.05)))),
                angle=0, startAngle=0, endAngle=360, color=1.0, thickness=-1,
            )
            union_mask = np.maximum(union_mask, fallback_hair)

        feather_px = max(8, min(36, int(round(min(fw, fh) * 0.12))))
        ksize = feather_px * 2 + 1
        feathered = cv2.GaussianBlur(union_mask.astype(np.float32), (ksize, ksize), 0)
        max_val = float(feathered.max())
        if max_val > 1e-5:
            feathered = np.clip(feathered / max_val, 0.0, 1.0)

        ys, xs = np.where(union_mask > 0.5)
        union_bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else (fx1, fy1, fx2, fy2)
        results.append({
            "face_idx": face_idx,
            "face_bbox": (fx1, fy1, fx2, fy2),
            "face_conf": face_conf,
            "union_bbox": union_bbox,
            "face_center_norm": (fcx / float(max(1, img_w)), fcy / float(max(1, img_h))),
            "mask_px": feathered.astype(np.float32),
            "used_hair_seg": used_hair_seg,
        })
    return results


# ==========================================================================
# 3. STRICT 1-TO-1 SPATIAL BOX / CHEST-PIN ASSIGNMENT
# ==========================================================================

def assign_head_masks_to_boxes(head_entries: list, sorted_boxes: list, img_w: int, img_h: int) -> dict:
    """
    Strict 1-to-1 spatial matching between detected Head+Hair masks and active
    regional boxes using chest-pin (`anchor_xy`) / footprint (`coords`) IoU and
    upper-body head-zone proximity. Unmatched stray masks are skipped.
    """
    if not head_entries or not sorted_boxes:
        return {}

    safe_w, safe_h = float(max(1, img_w)), float(max(1, img_h))
    candidates, box_by_id = [], {}

    for box in sorted_boxes:
        if not isinstance(box, dict):
            continue
        bid = int(box.get("id", 0) or 0)
        if bid <= 0:
            continue
        box_by_id[bid] = box
        rx1, ry1, rx2, ry2 = resolve_full_body_footprint(box, for_dit_inpaint=False)
        box_w, box_h = max(1e-4, rx2 - rx1), max(1e-4, ry2 - ry1)
        ax, ay = migrate_box_to_anchor_xy(box)
        head_zone_x = 0.5 * (ax + 0.5 * (rx1 + rx2))
        head_zone_y = min(ay, ry1 + 0.22 * box_h)

        for h_idx, h_ent in enumerate(head_entries):
            fx1, fy1, fx2, fy2 = h_ent["face_bbox"]
            nfx1, nfy1, nfx2, nfy2 = fx1 / safe_w, fy1 / safe_h, fx2 / safe_w, fy2 / safe_h
            fcx, fcy = h_ent["face_center_norm"]
            face_area = max(1e-6, (nfx2 - nfx1) * (nfy2 - nfy1))

            eff_ry1 = max(0.0, ry1 - 0.08)
            ix1, iy1 = max(nfx1, rx1), max(nfy1, eff_ry1)
            ix2, iy2 = min(nfx2, rx2), min(nfy2, ry2)
            inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
            iofa = inter / face_area
            iou = inter / max(1e-6, face_area + (box_w * box_h) - inter)

            contained = (rx1 <= fcx <= rx2 and eff_ry1 <= fcy <= ry2)
            dx_head, dy_head = abs(fcx - head_zone_x), abs(fcy - head_zone_y)
            dx_pin = abs(fcx - ax)
            head_dist_sq = (dx_head ** 2) + 0.45 * (dy_head ** 2) + 0.25 * (dx_pin ** 2)

            max_allowed_dx = max(0.24, box_w * 0.72)
            if not contained and iofa < 0.15:
                if dx_head > max_allowed_dx or fcy > min(1.0, ry2 + 0.10) or fcy < max(0.0, ry1 - 0.18):
                    continue

            if contained:
                cost = head_dist_sq - 0.15 * iou
            elif iofa >= 0.15:
                cost = 0.50 + (1.0 - iofa) * 0.5 + head_dist_sq
            else:
                cost = 1.25 + head_dist_sq
            candidates.append((cost, h_idx, bid))

    candidates.sort(key=lambda t: (t[0], t[1], t[2]))
    assigned, used_heads, used_boxes = {}, set(), set()
    for _cost, h_idx, bid in candidates:
        if h_idx in used_heads or bid in used_boxes:
            continue
        used_heads.add(h_idx)
        used_boxes.add(bid)
        assigned[bid] = {"box": box_by_id[bid], "head": head_entries[h_idx]}
        if len(used_heads) == len(head_entries) or len(used_boxes) == len(box_by_id):
            break
    return assigned
# ==========================================================================
# 4. ZERO-BLEED PER-BOX PROMPT ISOLATION (LORAS + BUILD-A-BAE DNA)
# ==========================================================================

def _collect_lora_trigger_terms(lora_items: list) -> list:
    terms = []
    for item in lora_items or []:
        if not isinstance(item, dict):
            continue
        for k in ("primary_anchor", "anchor", "character_name", "trigger", "trigger_word"):
            v = item.get(k)
            if isinstance(v, str) and v.strip():
                terms.append(v.strip())
        for k in ("triggers", "trigger_words", "trained_words"):
            v = item.get(k)
            if isinstance(v, list):
                terms.extend(str(x).strip() for x in v if str(x).strip())
            elif isinstance(v, str) and v.strip():
                terms.extend(p.strip() for p in v.split(",") if p.strip())
    return list(dict.fromkeys(t for t in terms if t))


def _split_clean_phrases(text: str) -> list:
    cleaned = _RAW_LORA_SYNTAX_RE.sub("", str(text or ""))
    return [p.strip(" .") for p in re.split(r"[,;\n]+", cleaned) if p.strip(" .")]


def _strip_foreign_terms(text: str, foreign_terms: list) -> str:
    if not text:
        return ""
    result = _RAW_LORA_SYNTAX_RE.sub("", str(text))
    result = _MULTI_SUBJECT_HEADER_RE.sub("", result)
    sorted_terms = sorted(
        {str(t).strip() for t in foreign_terms if isinstance(t, str) and len(str(t).strip()) >= 3},
        key=len,
        reverse=True,
    )
    for term in sorted_terms:
        pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)
        result = pattern.sub("", result)
    phrases = [p.strip(" .") for p in re.split(r"[,;\n]+", result) if p.strip(" .")]
    return ", ".join(phrases)


def build_isolated_head_prompt(
    matched_box: dict,
    all_boxes: list,
    global_positive: str = "",
    is_booru: bool = False,
    unified_slots: dict = None,
    regional_lora_map: dict = None,
) -> str:
    """
    Self-contained per-box positive prompt containing ONLY that box's anchor/name/
    triggers, isolated DNA/regional face+hair descriptors, and minimal neutral
    quality/lighting framing—stripping foreign DNA, foreign triggers, and collision headers.
    """
    target_id = int(matched_box.get("id", 0) or 0)
    own_loras = _extract_box_loras(matched_box, unified_slots=unified_slots, regional_lora_map=regional_lora_map)
    own_triggers = _collect_lora_trigger_terms(own_loras)
    own_dna_text = _extract_dna_text(matched_box.get("dna_payload"), is_booru=is_booru)

    own_keep_lower = {p.lower() for p in _split_clean_phrases(", ".join(own_triggers + [own_dna_text]))}
    for own_k in ("character_name", "dna_name", "identity_anchor"):
        v = str(matched_box.get(own_k) or "").strip()
        if v:
            own_keep_lower.add(v.lower())

    foreign_terms = []
    for other in all_boxes or []:
        if not isinstance(other, dict) or int(other.get("id", 0) or 0) == target_id:
            continue
        other_loras = _extract_box_loras(other, unified_slots=unified_slots, regional_lora_map=regional_lora_map)
        for trig in _collect_lora_trigger_terms(other_loras):
            if trig.lower() not in own_keep_lower:
                foreign_terms.append(trig)
        other_dna = _extract_dna_text(other.get("dna_payload"), is_booru=is_booru)
        for ph in _split_clean_phrases(other_dna):
            if ph.lower() not in own_keep_lower and not _NEUTRAL_QUALITY_LIGHTING_RE.search(ph):
                foreign_terms.append(ph)
        for fk in ("character_name", "dna_name", "identity_anchor"):
            fv = str(other.get(fk) or "").strip()
            if fv and fv.lower() not in own_keep_lower:
                foreign_terms.append(fv)
        other_actor = str(other.get("actor") or "").strip()
        if other_actor.lower().startswith("dna:"):
            aname = other_actor[4:].strip()
            if aname and aname.lower() not in own_keep_lower:
                foreign_terms.append(aname)
        other_prompt = str(other.get("compiled_prompt") or other.get("prompt") or "").strip()
        for ph in _split_clean_phrases(other_prompt):
            if ph.lower() not in own_keep_lower and _IDENTITY_HAIR_FACE_RE.search(ph):
                foreign_terms.append(ph)

    parts, anchor_parts = [], []
    for k in ("identity_anchor", "character_name", "dna_name"):
        val = str(matched_box.get(k) or "").strip()
        if val:
            anchor_parts.append(val)
    actor_val = str(matched_box.get("actor") or "").strip()
    if actor_val.lower().startswith("dna:"):
        aname = actor_val[4:].strip()
        if aname and aname.lower() not in {x.lower() for x in anchor_parts}:
            anchor_parts.append(aname)
    anchor_parts.extend(own_triggers)
    if anchor_parts:
        parts.append(", ".join(dict.fromkeys(anchor_parts)))
    if own_dna_text:
        cleaned_dna = _strip_foreign_terms(own_dna_text, foreign_terms)
        if cleaned_dna:
            parts.append(cleaned_dna)

    slot_prompt = ""
    if isinstance(unified_slots, dict) and target_id > 0:
        slot = unified_slots.get(f"slot_{target_id}")
        if isinstance(slot, dict):
            slot_prompt = str(slot.get("prompt") or "").strip()
    raw_box_prompt = str(
        matched_box.get("compiled_prompt")
        or matched_box.get("prompt")
        or matched_box.get("user_prompt")
        or slot_prompt
        or ""
    ).strip()
    if raw_box_prompt:
        cleaned_box_prompt = _strip_foreign_terms(raw_box_prompt, foreign_terms)
        if cleaned_box_prompt:
            parts.append(cleaned_box_prompt)

    neutral_framing = []
    for ph in _split_clean_phrases(_strip_foreign_terms(global_positive, foreign_terms)):
        if _NEUTRAL_QUALITY_LIGHTING_RE.search(ph) and not _IDENTITY_HAIR_FACE_RE.search(ph):
            neutral_framing.append(ph)
        if len(neutral_framing) >= 6:
            break
    if neutral_framing:
        parts.append(", ".join(dict.fromkeys(neutral_framing)))

    parts.append(
        "detailed face, detailed hair, sharp facial features"
        if is_booru
        else "detailed face and signature hairstyle, crisp facial features"
    )
    compiled = sanitize_prompt_tokens(parts, remove_weights=True)
    compiled = _strip_foreign_terms(compiled, foreign_terms)
    return sanitize_prompt_tokens([compiled], remove_weights=True)
# ==========================================================================
# 5. MAIN ENTRY POINT: FULL-CANVAS NOISE_MASK DIT HEAD+HAIR REFINER
# ==========================================================================

def _decode_latent_to_rgb_u8(samples_tensor: torch.Tensor, vae, tiled_vae: bool = True, tile_size: int = 512):
    if tiled_vae and hasattr(vae, "decode_tiled"):
        try:
            decoded = vae.decode_tiled(samples_tensor, tile_x=tile_size, tile_y=tile_size)
        except Exception:
            decoded = vae.decode(samples_tensor)
    else:
        decoded = vae.decode(samples_tensor)
    if decoded is None:
        return None
    while decoded.dim() > 4:
        decoded = decoded[:, 0]
    if decoded.dim() == 3:
        decoded = decoded.unsqueeze(0)
    if decoded.shape[1] in (1, 3, 4) and decoded.shape[-1] not in (1, 3, 4):
        decoded = decoded.permute(0, 2, 3, 1).contiguous()
    if decoded.shape[-1] == 1:
        decoded = decoded.repeat(1, 1, 1, 3)
    elif decoded.shape[-1] > 3:
        decoded = decoded[:, :, :, :3]
    img_np = np.clip(decoded[0].detach().float().cpu().numpy(), 0.0, 1.0)
    return (img_np * 255.0).round().astype(np.uint8)


def _prepare_isolated_conditioning(
    clip_obj,
    pos_text: str,
    neg_text: str,
    spec,
    reference_latents=None,
    reference_latents_meta=None,
    embedded_guidance: float = 0.0,
    nag_enabled: bool = False,
):
    pos_cond = list(encode_text_safe(clip_obj, pos_text))
    neg_cond = list(encode_text_safe(clip_obj, neg_text))
    eff_emb = float(embedded_guidance or 0.0)
    if eff_emb <= 0.0 and spec is not None and getattr(spec, "embedded_guidance", None) is not None:
        eff_emb = float(spec.embedded_guidance)
    if eff_emb > 0.0:
        pos_cond = apply_embedded_guidance(pos_cond, eff_emb)
    if reference_latents:
        pos_cond = attach_reference_latents(pos_cond, reference_latents, ref_meta=reference_latents_meta)
    cond_mode = str(getattr(spec, "conditioning_mode", "dual") or "dual").strip().lower() if spec is not None else "dual"
    if cond_mode == "single" and not nag_enabled:
        zeroed_neg = []
        for entry in neg_cond:
            t = torch.zeros_like(entry[0]) if torch.is_tensor(entry[0]) else entry[0]
            d = dict(entry[1]) if len(entry) > 1 and isinstance(entry[1], dict) else {}
            for pk in ("pooled_output", "pooling_output"):
                if pk in d and torch.is_tensor(d[pk]):
                    d[pk] = torch.zeros_like(d[pk])
            zeroed_neg.append([t, d])
        neg_cond = zeroed_neg
    return pos_cond, neg_cond


def _refine_single_dit_head_box(
    current_samples,
    box_id: int,
    box_data: dict,
    head_info: dict,
    sorted_boxes: list,
    model,
    clip,
    resolved_spec,
    eff_steps: int,
    eff_cfg: float,
    eff_denoise: float,
    sampler_name: str,
    scheduler: str,
    seed: int,
    global_positive: str,
    clean_neg_text: str,
    is_booru: bool,
    log_prefix: str,
    unified_slots=None,
    regional_lora_map=None,
    reference_latents=None,
    reference_latents_meta=None,
    embedded_guidance: float = 0.0,
    nag_enabled: bool = False,
):
    lat_h, lat_w = int(current_samples.shape[-2]), int(current_samples.shape[-1])
    mask_px_t = torch.from_numpy(head_info["mask_px"]).unsqueeze(0).unsqueeze(0).float()
    latent_mask = F.interpolate(mask_px_t, size=(lat_h, lat_w), mode="bilinear", align_corners=False).clamp(0.0, 1.0)
    if current_samples.ndim == 5 and latent_mask.ndim == 4:
        latent_mask = latent_mask.unsqueeze(2)
    if current_samples.shape[0] > 1 and latent_mask.shape[0] == 1:
        latent_mask = latent_mask.expand(current_samples.shape[0], *latent_mask.shape[1:])

    box_model = model.clone()
    box_clip = clip.clone() if (clip is not None and hasattr(clip, "clone")) else clip
    box_loras = _extract_box_loras(box_data, unified_slots=unified_slots, regional_lora_map=regional_lora_map)
    loaded_lora_names = []
    refined_ok = False
    out_samples = current_samples

    try:
        for lora_item in box_loras:
            lora_file = lora_item.get("file") or lora_item.get("lora_name") or lora_item.get("name")
            lora_path = find_actual_lora_path(lora_file)
            if not lora_path or not os.path.exists(lora_path):
                continue
            raw_m = float(lora_item.get("model_weight", lora_item.get("strength_model", 1.0)) or 1.0)
            raw_c = float(lora_item.get("clip_weight", lora_item.get("strength_clip", 1.0)) or 1.0)
            eff_m = math.copysign(min(DIT_TOKEN_GATED_LORA_MAX_WEIGHT, abs(raw_m) * DIT_TOKEN_GATED_LORA_COMPENSATION), raw_m)
            eff_c = math.copysign(min(DIT_TOKEN_GATED_LORA_MAX_WEIGHT, abs(raw_c)), raw_c)
            lora_sd = comfy.utils.load_torch_file(lora_path, safe_load=True)
            box_model, box_clip = comfy.sd.load_lora_for_models(box_model, box_clip, lora_sd, eff_m, eff_c)
            loaded_lora_names.append(f"{os.path.basename(lora_path)}@{eff_m:.2f}")

        active_clip = box_clip if box_clip is not None else clip
        box_pos_text = build_isolated_head_prompt(
            matched_box=box_data, all_boxes=sorted_boxes, global_positive=global_positive,
            is_booru=is_booru, unified_slots=unified_slots, regional_lora_map=regional_lora_map,
        )
        box_pos_cond, box_neg_cond = _prepare_isolated_conditioning(
            clip_obj=active_clip, pos_text=box_pos_text, neg_text=clean_neg_text, spec=resolved_spec,
            reference_latents=reference_latents, reference_latents_meta=reference_latents_meta,
            embedded_guidance=embedded_guidance, nag_enabled=nag_enabled,
        )

        latent_in = {
            "samples": current_samples,
            "noise_mask": latent_mask.to(device=current_samples.device, dtype=current_samples.dtype),
        }
        box_seed = (int(seed) + 101 * int(box_id)) & 0xffffffffffffffff

        out_latent = nodes.common_ksampler(
            box_model, box_seed, eff_steps, eff_cfg, str(sampler_name), str(scheduler),
            box_pos_cond, box_neg_cond, latent_in, denoise=eff_denoise,
        )[0]
        if isinstance(out_latent, dict) and "samples" in out_latent:
            out_samples = out_latent["samples"]
            refined_ok = True
            mask_src = "HeadHairSeg+Face" if head_info.get("used_hair_seg") else "Face+CrownEllipse"
            lora_desc = ", ".join(loaded_lora_names) if loaded_lora_names else "DNA-only (0 LoRAs)"
            print(f"{AW_BLUE}{log_prefix}{AW_RESET} Box [{box_id}] refined ({mask_src}, {lora_desc}, denoise={eff_denoise:.2f}, steps={eff_steps}, seed={box_seed}).")
    except Exception as e:
        print(f"{AW_BLUE}{log_prefix} Error{AW_RESET} Box [{box_id}] head+hair refiner fault: {e}")
    finally:
        safe_cleanup_patched_model(box_model)
        if box_clip is not None and box_clip is not clip and hasattr(box_clip, "patcher"):
            safe_cleanup_patched_model(box_clip.patcher)
        del box_model, box_clip
        mm.soft_empty_cache()
        gc.collect()

    return out_samples, refined_ok


def refine_dit_multi_cast_heads(
    samples,
    model,
    clip,
    vae,
    sorted_boxes,
    family_key,
    spec,
    seed,
    steps,
    cfg,
    sampler_name,
    scheduler,
    global_positive="",
    global_negative="",
    is_booru=False,
    denoise_override=None,
    log_prefix="[SSG-DIT-HEAD]",
    unified_slots=None,
    regional_lora_map=None,
    reference_latents=None,
    reference_latents_meta=None,
    embedded_guidance=0.0,
    nag_enabled=False,
    tiled_vae=True,
    tile_size=512,
) -> dict:
    """
    Standalone Multi-Cast DiT Head+Hair Identity Refiner Engine.
    Rebuilds each matched character's face + signature hairstyle in full-canvas
    RoPE-safe `noise_mask` inpainting passes with strict 1-to-1 box ownership
    and zero-bleed model/LoRA/DNA prompt isolation.
    """
    current_samples = samples["samples"] if isinstance(samples, dict) and "samples" in samples else samples
    base_result = {
        "samples": current_samples,
        "refined_count": 0,
        "matched_boxes": [],
        "engine": "dit_head_hair_refiner",
    }

    if current_samples is None or model is None or clip is None or vae is None:
        return base_result

    resolved_spec = spec if spec is not None else (get_model_family_spec(family_key) if family_key else None)
    if not should_run_dit_head_refiner(
        sorted_boxes, family_key, spec=resolved_spec,
        unified_slots=unified_slots, regional_lora_map=regional_lora_map,
    ):
        return base_result

    try:
        img_rgb_u8 = _decode_latent_to_rgb_u8(current_samples, vae, tiled_vae=tiled_vae, tile_size=tile_size)
    except Exception as e:
        print(f"{AW_BLUE}{log_prefix} Warning{AW_RESET} Latent decode failed: {e}")
        return base_result
    if img_rgb_u8 is None:
        return base_result

    img_h, img_w = img_rgb_u8.shape[:2]
    face_detections = _detect_faces_with_conf_rgb(img_rgb_u8, min_conf=MIN_FACE_CONF)
    if not face_detections:
        print(f"{AW_BLUE}{log_prefix}{AW_RESET} No faces detected above conf>={MIN_FACE_CONF:.2f} on {family_key} multi-cast canvas; skipping Head+Hair refine.")
        return base_result

    hair_entries = _detect_headhair_masks_rgb(img_rgb_u8)
    head_entries = build_head_hair_union_masks(face_detections, hair_entries, img_h, img_w)

    matched_map = assign_head_masks_to_boxes(head_entries, sorted_boxes, img_w, img_h)
    if not matched_map:
        print(f"{AW_BLUE}{log_prefix}{AW_RESET} No 1-to-1 box matches for {len(head_entries)} detected head(s); skipping.")
        return base_result

    is_distilled = is_distilled_model(family_key, resolved_spec) or is_distilled_family(family_key, resolved_spec)
    eff_denoise = max(0.05, min(0.85, float(denoise_override))) if denoise_override is not None else (0.38 if is_distilled else 0.44)
    eff_steps = max(6, int(steps)) if is_distilled else max(8, int(steps))
    eff_cfg = float(cfg)

    clean_neg_text = sanitize_prompt_tokens([global_negative], remove_weights=True)
    refined_boxes = []
    ordered_box_ids = [int(b.get("id", 0)) for b in sorted_boxes if int(b.get("id", 0)) in matched_map]

    for box_id in ordered_box_ids:
        entry = matched_map[box_id]
        has_box_lora = bool(_extract_box_loras(entry["box"], unified_slots=unified_slots, regional_lora_map=regional_lora_map))
        mask_ok, mask_reason = _validate_head_mask(entry["head"], img_h, img_w, has_lora=has_box_lora)
        if not mask_ok:
            print(f"{AW_BLUE}{log_prefix}{AW_RESET} Box [{box_id}] skipped by head mask guard ({mask_reason}).")
            continue
        current_samples, refined_ok = _refine_single_dit_head_box(
            current_samples=current_samples,
            box_id=box_id,
            box_data=entry["box"],
            head_info=entry["head"],
            sorted_boxes=sorted_boxes,
            model=model,
            clip=clip,
            resolved_spec=resolved_spec,
            eff_steps=eff_steps,
            eff_cfg=eff_cfg,
            eff_denoise=eff_denoise,
            sampler_name=sampler_name,
            scheduler=scheduler,
            seed=seed,
            global_positive=global_positive,
            clean_neg_text=clean_neg_text,
            is_booru=is_booru,
            log_prefix=log_prefix,
            unified_slots=unified_slots,
            regional_lora_map=regional_lora_map,
            reference_latents=reference_latents,
            reference_latents_meta=reference_latents_meta,
            embedded_guidance=embedded_guidance,
            nag_enabled=nag_enabled,
        )
        if refined_ok:
            refined_boxes.append(box_id)

    return {
        "samples": current_samples,
        "refined_count": len(refined_boxes),
        "matched_boxes": refined_boxes,
        "engine": "dit_head_hair_refiner",
    }


__all__ = [
    "should_run_dit_head_refiner",
    "build_head_hair_union_masks",
    "assign_head_masks_to_boxes",
    "build_isolated_head_prompt",
    "refine_dit_multi_cast_heads",
]








