# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/spatial_matching.py
# Status: Detector Selection/Fallback Routing, YOLO Inference, Face/Eye Mask Geometry, Regional Box Matching & BHWC RGB Normalization for SSG Catfishin'.
# ==========================================================================

import os
import cv2
import numpy as np
import torch

from ssg_prompt_core import sanitize_prompt_tokens

try:
    from ssg_weight_resolver import (
        get_weight_override,
        normalize_slot_key,
        resolve_best_yolo,
    )
except ImportError:
    from ...data.core.ssg_weight_resolver import (
        get_weight_override,
        normalize_slot_key,
        resolve_best_yolo,
    )

try:
    from ..spit_shine import (
        assign_face_crops_to_slots as _spit_assign_face_crops_to_slots,
        match_face_crop_to_slot as _spit_match_face_crop_to_slot,
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )
except ImportError:
    from spit_shine import (
        assign_face_crops_to_slots as _spit_assign_face_crops_to_slots,
        match_face_crop_to_slot as _spit_match_face_crop_to_slot,
        strip_foreign_slot_triggers as _spit_strip_foreign_slot_triggers,
    )

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    YOLO = None
    ULTRALYTICS_AVAILABLE = False

from .detectors import (
    DETECTOR_FALLBACK_CHAINS,
    find_yolo_model_path,
    get_yolo_search_dirs,
    is_anime_architecture,
)
from .prompt_tokens import (
    EYE_MOUTH_ZONE_RATIO,
    collect_eye_descriptors_from_dna,
    extract_dna_prompt,
    extract_domain_prompt_tokens,
    extract_eye_color_descriptors,
    extract_lora_identity_tokens,
    resolve_box_prompt,
)

def resolve_slot_best_on_disk(
    category: str,
    arch_key: str = "",
    model_name: str = "",
    telemetry_path: str = None,
    search_dirs_fn=None,
):
    norm_slot = normalize_slot_key(category)
    search_dirs = (search_dirs_fn or get_yolo_search_dirs)()
    task = "seg" if norm_slot in ("eyes", "hair", "clothing", "skin_anatomy") else None
    style_hint = None
    if norm_slot in ("face", "feet") and (arch_key or model_name):
        style_hint = "anime" if is_anime_architecture(arch_key, model_name) else "realism"
    best_path = resolve_best_yolo(
        search_dirs=search_dirs,
        slot=norm_slot,
        task=task,
        style_hint=style_hint,
        module_key="catfishin",
        slot_key=norm_slot,
        telemetry_path=telemetry_path,
    )
    override_name = get_weight_override("catfishin", norm_slot, telemetry_path=telemetry_path)
    used_override = bool(
        best_path and override_name and os.path.basename(best_path).lower() == os.path.basename(override_name).lower()
    )
    return (os.path.basename(best_path) if best_path else None), used_override

def get_fallback_chain(category: str, arch_key: str = "", model_name: str = "") -> list:
    cat = str(category or "").strip().lower()
    norm_slot = normalize_slot_key(cat)
    chain_key = "anatomy" if norm_slot == "skin_anatomy" else norm_slot
    if chain_key in ("face", "feet"):
        suffix = "anime" if is_anime_architecture(arch_key, model_name) else "realism"
        return list(DETECTOR_FALLBACK_CHAINS.get(f"{chain_key}_{suffix}", []))
    return list(DETECTOR_FALLBACK_CHAINS.get(chain_key, DETECTOR_FALLBACK_CHAINS.get(cat, [])))

def resolve_detector_model(
    category: str,
    requested_model: str,
    arch_key: str = "",
    model_name: str = "",
    auto_arch_route: bool = False,
    telemetry_path: str = None,
    fallback_chain_fn=None,
    slot_best_fn=None,
    find_path_fn=None,
):
    req = str(requested_model or "").strip()
    if req.lower() == "none":
        return None, "NONE"

    cat = str(category or "").strip().lower()
    is_auto_req = (
        not req
        or req.upper() == "AUTO"
        or (bool(auto_arch_route) and cat in ("face", "feet"))
    )

    chain = (fallback_chain_fn or get_fallback_chain)(cat, arch_key=arch_key, model_name=model_name)

    if is_auto_req:
        mode = "AUTO_ANIME" if is_anime_architecture(arch_key, model_name) else "AUTO_REALISM"
        best_name, used_override = (slot_best_fn or resolve_slot_best_on_disk)(
            cat, arch_key=arch_key, model_name=model_name, telemetry_path=telemetry_path
        )
        if best_name:
            return best_name, ("OVERRIDE" if used_override else mode)
        for cand in chain:
            if (find_path_fn or find_yolo_model_path)(cand):
                return cand, mode
        return (chain[0] if chain else None), mode

    if (find_path_fn or find_yolo_model_path)(req):
        return req, "EXPLICIT"

    best_name, used_override = (slot_best_fn or resolve_slot_best_on_disk)(
        cat, arch_key=arch_key, model_name=model_name, telemetry_path=telemetry_path
    )
    if best_name:
        return best_name, ("OVERRIDE" if used_override else "FALLBACK")

    for cand in chain:
        if (find_path_fn or find_yolo_model_path)(cand):
            return cand, "FALLBACK"

    return req, "MISSING"

def get_yolo_models(search_dirs_fn=None):
    found_models = []
    seen_lower = set()
    for d in (search_dirs_fn or get_yolo_search_dirs)():
        try:
            for f in os.listdir(d):
                if f.lower().endswith((".pt", ".engine", ".onnx")):
                    f_low = f.lower()
                    if f_low not in seen_lower:
                        seen_lower.add(f_low)
                        found_models.append(f)
        except Exception:
            pass
    for curated in DETECTOR_FALLBACK_CHAINS["face_anime"]:
        if curated.lower() not in seen_lower:
            seen_lower.add(curated.lower())
            found_models.append(curated)
    return ["AUTO", *sorted(found_models), "None"]

def load_selected_yolo(node, model_filename, ultralytics_available=None, yolo_cls=None):
    if node._cached_yolo_name == model_filename and node._cached_yolo_model is not None:
        return node._cached_yolo_model
    _ultra_ok = ULTRALYTICS_AVAILABLE if ultralytics_available is None else bool(ultralytics_available)
    _yolo_ctor = YOLO if yolo_cls is None else yolo_cls
    if not _ultra_ok or _yolo_ctor is None or not model_filename or model_filename == "None":
        return None

    target_path = node._find_yolo_model_path(model_filename)

    if target_path:
        try:
            node._cached_yolo_model = _yolo_ctor(target_path)
            node._cached_yolo_name = model_filename
        except Exception:
            node._cached_yolo_model = None

    return node._cached_yolo_model

MIN_FACE_ASPECT_RATIO = 0.40
MAX_FACE_ASPECT_RATIO = 2.20


def locate_face_bboxes(node, img_np_h_w_c, yolo_model_name, max_faces=4, face_order="largest_first", min_face_size=48, return_masks=False, conf=0.45):
    model = node._load_selected_yolo(yolo_model_name)
    if model is None:
        return ([], []) if return_masks else []

    img_bgr = (img_np_h_w_c * 255).astype(np.uint8)[:, :, ::-1]
    min_px = max(0, int(min_face_size or 0))
    detect_conf = max(0.05, min(0.95, float(conf if conf is not None else 0.45)))
    try:
        results = model.predict(img_bgr, conf=detect_conf, verbose=False)
        if results and len(results[0].boxes) > 0:
            raw_boxes = results[0].boxes.xyxy.cpu().numpy()
            raw_masks = results[0].masks.data.cpu().numpy() if getattr(results[0], "masks", None) is not None else None
            boxes = []
            for idx, box in enumerate(raw_boxes):
                bx1, by1, bx2, by2 = map(int, box[:4])
                if bx2 > bx1 and by2 > by1:
                    bw = bx2 - bx1
                    bh = by2 - by1
                    aspect = float(bw) / float(max(1, bh))
                    if aspect < MIN_FACE_ASPECT_RATIO or aspect > MAX_FACE_ASPECT_RATIO:
                        continue
                    area = bw * bh
                    cx = (bx1 + bx2) // 2
                    seg_m = raw_masks[idx] if (raw_masks is not None and idx < len(raw_masks)) else None
                    boxes.append({"bbox": (bx1, by1, bx2, by2), "area": area, "cx": cx, "bw": bw, "bh": bh, "seg_mask": seg_m})

            if not boxes:
                return ([], []) if return_masks else []

            if len(boxes) > 1 and min_px > 0:
                boxes = [b for b in boxes if max(b["bw"], b["bh"]) >= min_px]
                if not boxes:
                    return ([], []) if return_masks else []

            if face_order == "left_to_right":
                boxes.sort(key=lambda b: b["cx"])
            else:
                boxes.sort(key=lambda b: b["area"], reverse=True)

            kept = boxes[:max_faces]
            if return_masks:
                return [b["bbox"] for b in kept], [b["seg_mask"] for b in kept]
            return [b["bbox"] for b in kept]
    except Exception:
        pass

    return ([], []) if return_masks else []

def create_face_mask(crop_w, crop_h, bx_rel, by_rel, bw_rel, bh_rel, dilation, feather):
    mask = np.zeros((crop_h, crop_w), dtype=np.float32)

    x1 = max(0, bx_rel - dilation)
    y1 = max(0, by_rel - dilation)
    x2 = min(crop_w, bx_rel + bw_rel + dilation)
    y2 = min(crop_h, by_rel + bh_rel + dilation)

    center = ((x1 + x2) // 2, (y1 + y2) // 2)
    axes = ((x2 - x1) // 2, (y2 - y1) // 2)
    cv2.ellipse(mask, center, axes, 0, 0, 360, 1.0, -1)

    if feather > 0:
        ksize = feather * 2 + 1
        mask = cv2.GaussianBlur(mask, (ksize, ksize), 0)

    border_pad = max(2, feather // 2)
    mask[:border_pad, :] = 0.0
    mask[-border_pad:, :] = 0.0
    mask[:, :border_pad] = 0.0
    mask[:, -border_pad:] = 0.0

    return torch.from_numpy(mask).clamp(0.0, 1.0)

def collect_active_regional_boxes(effective_telemetry, lane_lora_info=None):
    """
    Deterministically collects all active regional boxes (1..6) from SSG_BACKEND_BUS
    without index off-by-one truncation, hydrating each box's associated Character LoRA
    from matched_lora / regional_lora_map / unified_slots / lane regional_stack.
    """
    if not isinstance(effective_telemetry, dict):
        return []

    raw_sources = []
    for candidate in (
        effective_telemetry.get("regional_boxes"),
        (effective_telemetry.get("regional_manifest") or {}).get("boxes")
        if isinstance(effective_telemetry.get("regional_manifest"), dict) else None,
        effective_telemetry.get("boxes"),
    ):
        if isinstance(candidate, dict):
            raw_sources.extend(candidate.values())
        elif isinstance(candidate, list):
            raw_sources.extend(candidate)

    boxes_by_id = {}
    for item in raw_sources:
        if not isinstance(item, dict):
            continue
        try:
            bid = int(item.get("id", 0))
        except (TypeError, ValueError):
            continue
        if 1 <= bid <= 6 and bid not in boxes_by_id:
            boxes_by_id[bid] = dict(item)

    unified_slots = effective_telemetry.get("unified_slots")
    if isinstance(unified_slots, dict):
        for bid in range(1, 7):
            slot_entry = unified_slots.get(f"slot_{bid}")
            if not isinstance(slot_entry, dict):
                continue
            if bid not in boxes_by_id:
                slot_coords = slot_entry.get("coords") or slot_entry.get("coordinates")
                if slot_coords and len(slot_coords) == 4 and (slot_entry.get("prompt") or slot_entry.get("lora")):
                    boxes_by_id[bid] = {
                        "id": bid,
                        "coords": list(slot_coords),
                        "gender": slot_entry.get("gender"),
                        "prompt": slot_entry.get("prompt", ""),
                        "lora": slot_entry.get("lora"),
                    }
            else:
                if not boxes_by_id[bid].get("gender") and slot_entry.get("gender"):
                    boxes_by_id[bid]["gender"] = slot_entry.get("gender")
                if not boxes_by_id[bid].get("lora") and slot_entry.get("lora"):
                    boxes_by_id[bid]["lora"] = slot_entry.get("lora")

    reg_lora_map = effective_telemetry.get("regional_lora_map")
    reg_stack = (lane_lora_info.get("regional_stack") if isinstance(lane_lora_info, dict) else None) or []
    sorted_ids = sorted(boxes_by_id.keys())
    used_stack_ids = set()

    for bid in sorted_ids:
        b = boxes_by_id[bid]
        resolved_lora = (
            b.get("matched_lora")
            or b.get("lora")
            or (reg_lora_map.get(bid) if isinstance(reg_lora_map, dict) else None)
            or (reg_lora_map.get(str(bid)) if isinstance(reg_lora_map, dict) else None)
        )
        if not isinstance(resolved_lora, dict) and isinstance(reg_stack, list) and reg_stack:
            for r_item in reg_stack:
                if isinstance(r_item, dict) and id(r_item) not in used_stack_ids:
                    if int(r_item.get("target_box", 0) or 0) == bid:
                        resolved_lora = r_item
                        break
            if not isinstance(resolved_lora, dict) and (1 <= bid <= len(reg_stack)):
                cand = reg_stack[bid - 1]
                if isinstance(cand, dict) and id(cand) not in used_stack_ids:
                    resolved_lora = cand
        if isinstance(resolved_lora, dict):
            used_stack_ids.add(id(resolved_lora))
            b["matched_lora"] = resolved_lora

    return [boxes_by_id[bid] for bid in sorted_ids]

def match_face_to_box(norm_cx, norm_cy, norm_bbox, regional_boxes):
    if not regional_boxes:
        return None

    # 1. Primary Test: Centroid Containment (prefer closest box center when boxes overlap)
    containing = []
    for b in regional_boxes:
        coords = b.get("coords") or b.get("coordinates")
        if coords and len(coords) == 4:
            rx1, ry1, rx2, ry2 = map(float, coords)
            if rx1 <= norm_cx <= rx2 and ry1 <= norm_cy <= ry2:
                bcx = (rx1 + rx2) / 2.0
                bcy = (ry1 + ry2) / 2.0
                dist = ((norm_cx - bcx) ** 2) + 0.5 * ((norm_cy - bcy) ** 2)
                containing.append((dist, int(b.get("id", 0)), b))
    if containing:
        containing.sort(key=lambda item: (item[0], item[1]))
        return containing[0][2]

    # 2. Secondary Test: Maximum Intersection over Box Area (IoBA)
    fx1, fy1, fx2, fy2 = norm_bbox
    face_area = max(1e-6, (fx2 - fx1) * (fy2 - fy1))
    best_box = None
    max_overlap_ratio = 0.0

    for b in regional_boxes:
        coords = b.get("coords") or b.get("coordinates")
        if coords and len(coords) == 4:
            rx1, ry1, rx2, ry2 = map(float, coords)
            ix1 = max(fx1, rx1)
            iy1 = max(fy1, ry1)
            ix2 = min(fx2, rx2)
            iy2 = min(fy2, ry2)

            if ix2 > ix1 and iy2 > iy1:
                overlap_area = (ix2 - ix1) * (iy2 - iy1)
                ratio = overlap_area / face_area
                if ratio > max_overlap_ratio:
                    max_overlap_ratio = ratio
                    best_box = b

    if best_box is not None and max_overlap_ratio > 0.15:
        return best_box

    # 3. Tertiary Test: Absolute Centroid Distance
    best_box = None
    min_dist = float("inf")
    for b in regional_boxes:
        coords = b.get("coords") or b.get("coordinates")
        if coords and len(coords) == 4:
            rx1, ry1, rx2, ry2 = map(float, coords)
            bcx = (rx1 + rx2) / 2.0
            bcy = (ry1 + ry2) / 2.0
            dist = (norm_cx - bcx) ** 2 + (norm_cy - bcy) ** 2
            if dist < min_dist:
                min_dist = dist
                best_box = b

    return best_box

def assign_faces_to_boxes(detected_faces, img_w, img_h, regional_boxes, segmented_slot_masks=None):
    """
    Performs deterministic 1-to-1 optimal spatial assignment between detected
    faces and active regional boxes (1..6) using segmented slot mask IoU/centroid
    matching first, falling back to bounding-box footprints.
    """
    if not detected_faces or not regional_boxes:
        return {}
    bound = _spit_assign_face_crops_to_slots(
        detected_faces,
        img_w=img_w,
        img_h=img_h,
        regional_boxes=regional_boxes,
        segmented_slot_masks=segmented_slot_masks,
    )
    return {f_idx: entry["box"] for f_idx, entry in bound.items() if isinstance(entry, dict) and isinstance(entry.get("box"), dict)}

def is_eye_box_valid_in_faces(eye_bbox, face_bboxes):
    """
    Validates that a candidate eye detection lies inside at least one detected
    face bounding box AND strictly above its lower mouth/chin zone
    (cy <= fy1 + 0.62 * (fy2 - fy1)) to prevent eye-on-tongue hallucinations.
    """
    if not face_bboxes:
        return True
    ex1, ey1, ex2, ey2 = eye_bbox
    ecx = (ex1 + ex2) / 2.0
    ecy = (ey1 + ey2) / 2.0
    for fx1, fy1, fx2, fy2 in face_bboxes:
        if fx1 <= ecx <= fx2 and fy1 <= ecy <= fy2:
            max_eye_y = fy1 + EYE_MOUTH_ZONE_RATIO * (fy2 - fy1)
            if ecy <= max_eye_y:
                return True
    return False

def resolve_crop_domain_context(
    pass_type,
    norm_cx,
    norm_cy,
    norm_bbox,
    regional_boxes,
    effective_telemetry,
    lane_lora_info,
    is_tag_dialect=False,
    segmented_slot_masks=None,
    raw_bbox_px=None,
    img_w=1024,
    img_h=1024,
    match_box_fn=None,
    resolve_box_prompt_fn=None,
    extract_dna_fn=None,
    extract_lora_id_fn=None,
    extract_eye_desc_fn=None,
    extract_domain_fn=None,
    collect_dna_eye_fn=None,
):
    """
    Resolves domain-sliced upstream prompt tokens and isolated character LoRAs
    for any detailer crop ('eyes', 'hair', 'clothing', 'anatomy', 'hands', 'feet').
    When regional_boxes are active, strictly matches via segmented slot masks first
    and strips foreign slots' character/eye triggers to prevent cross-character bleed.
    """
    domain_sources = []
    identity_parts = []
    crop_loras = []
    matched_slot_id = None

    if regional_boxes:
        matched_box = None
        if raw_bbox_px is not None:
            matched_box, _ = _spit_match_face_crop_to_slot(
                raw_bbox_px,
                img_w=img_w,
                img_h=img_h,
                regional_boxes=regional_boxes,
                segmented_slot_masks=segmented_slot_masks,
            )
        if matched_box is None:
            matched_box = (match_box_fn or match_face_to_box)(norm_cx, norm_cy, norm_bbox, regional_boxes)
        if isinstance(matched_box, dict):
            bid = int(matched_box.get("id", 0) or 0)
            matched_slot_id = bid
            box_prompt = (resolve_box_prompt_fn or resolve_box_prompt)(matched_box, effective_telemetry)
            if box_prompt:
                domain_sources.append(box_prompt)
            box_dna = matched_box.get("dna_payload")
            if isinstance(box_dna, dict):
                dna_str = (extract_dna_fn or extract_dna_prompt)(box_dna, is_tag_dialect=is_tag_dialect)
                if dna_str:
                    domain_sources.append(dna_str)

            reg_lora_map = effective_telemetry.get("regional_lora_map", {}) if isinstance(effective_telemetry, dict) else {}
            unified_slots = effective_telemetry.get("unified_slots", {}) if isinstance(effective_telemetry, dict) else {}
            slot_entry = unified_slots.get(f"slot_{bid}", {}) if isinstance(unified_slots, dict) else {}
            box_lora = (
                matched_box.get("matched_lora")
                or matched_box.get("lora")
                or (reg_lora_map.get(bid) if isinstance(reg_lora_map, dict) else None)
                or (reg_lora_map.get(str(bid)) if isinstance(reg_lora_map, dict) else None)
                or (slot_entry.get("lora") if isinstance(slot_entry, dict) else None)
            )
            matched_lora_stack = matched_box.get("lora_stack")
            if isinstance(matched_lora_stack, list) and matched_lora_stack:
                crop_loras.extend([x for x in matched_lora_stack if isinstance(x, dict)])
            elif isinstance(box_lora, dict):
                crop_loras.append(box_lora)

            box_gender = matched_box.get("gender") or (slot_entry.get("gender") if isinstance(slot_entry, dict) else None)
            if isinstance(box_lora, dict):
                identity_parts.extend(
                    (extract_lora_id_fn or extract_lora_identity_tokens)(box_lora, include_gender_tag=False, fallback_gender=box_gender)
                )
    else:
        if isinstance(effective_telemetry, dict):
            g_pos = effective_telemetry.get("positive_prompt")
            if isinstance(g_pos, str) and g_pos.strip():
                domain_sources.append(g_pos.strip())
            reg_manifest = effective_telemetry.get("regional_manifest", {})
            g_dna = reg_manifest.get("global_dna_payload") if isinstance(reg_manifest, dict) else None
            if isinstance(g_dna, dict):
                dna_str = (extract_dna_fn or extract_dna_prompt)(g_dna, is_tag_dialect=is_tag_dialect)
                if dna_str:
                    domain_sources.append(dna_str)

    sliced_parts = []
    for src in domain_sources:
        if pass_type == "eyes":
            sliced = (extract_eye_desc_fn or extract_eye_color_descriptors)(src, is_tag_dialect=is_tag_dialect)
        else:
            sliced = (extract_domain_fn or extract_domain_prompt_tokens)(src, pass_type, is_tag_dialect=is_tag_dialect)
        if sliced:
            sliced_parts.append(sliced)

    if pass_type == "eyes" and not sliced_parts and isinstance(effective_telemetry, dict):
        reg_manifest = effective_telemetry.get("regional_manifest", {})
        g_dna = reg_manifest.get("global_dna_payload") if isinstance(reg_manifest, dict) else None
        if isinstance(g_dna, dict):
            dna_eyes = (collect_dna_eye_fn or collect_eye_descriptors_from_dna)(g_dna, is_tag_dialect=is_tag_dialect)
            if dna_eyes:
                sliced_parts.append(dna_eyes)
        g_pos = effective_telemetry.get("positive_prompt")
        if isinstance(g_pos, str) and g_pos.strip():
            g_eyes = (extract_eye_desc_fn or extract_eye_color_descriptors)(g_pos, is_tag_dialect=is_tag_dialect)
            if g_eyes:
                sliced_parts.append(g_eyes)

    combined_domain = sanitize_prompt_tokens(identity_parts + sliced_parts)
    if matched_slot_id is not None and regional_boxes and combined_domain:
        combined_domain, _ = _spit_strip_foreign_slot_triggers(
            combined_domain,
            matched_slot_id=matched_slot_id,
            regional_boxes=regional_boxes,
            unified_slots=effective_telemetry.get("unified_slots") if isinstance(effective_telemetry, dict) else None,
            regional_lora_map=effective_telemetry.get("regional_lora_map") if isinstance(effective_telemetry, dict) else None,
        )
    return combined_domain, crop_loras, matched_slot_id

def extract_eye_masks_on_crop(
    node,
    crop_np_h_w_c,
    detector_name="AUTO",
    feather_px=4,
    face_box_in_crop=None
):
    """
    Segments eyes on a cropped face patch [H, W, 3] using an eye segmentation model.
    When face_box_in_crop=(fx1, fy1, fx2, fy2) is provided, rejects candidate detections
    outside the face box or inside the lower mouth/chin zone (cy > fy1 + 0.62 * (fy2 - fy1)).
    Returns (combined_eye_mask [H, W], sorted_eye_entries list of dicts with 'bbox' and 'mask').
    """
    h, w = crop_np_h_w_c.shape[0], crop_np_h_w_c.shape[1]
    resolved_eye_model, _ = node.resolve_detector_model("eyes", detector_name)
    detector = node._load_selected_yolo(resolved_eye_model) if resolved_eye_model else None
    if detector is None:
        return None, []

    img_bgr = (crop_np_h_w_c * 255).clip(0, 255).astype(np.uint8)[:, :, ::-1]
    eye_entries = []
    face_list = [face_box_in_crop] if face_box_in_crop is not None else None
    try:
        results = detector.predict(img_bgr, conf=0.35, verbose=False)
        if not results or len(results[0].boxes) == 0:
            return None, []

        raw_boxes = results[0].boxes.xyxy.cpu().numpy()
        raw_masks = results[0].masks.data.cpu().numpy() if results[0].masks is not None else None

        for idx, box in enumerate(raw_boxes):
            bx1, by1, bx2, by2 = map(int, box[:4])
            if bx2 <= bx1 or by2 <= by1:
                continue
            if face_list and not node._is_eye_box_valid_in_faces((bx1, by1, bx2, by2), face_list):
                continue
            if raw_masks is not None and idx < len(raw_masks):
                m = raw_masks[idx]
                if m.shape[0] != h or m.shape[1] != w:
                    m = cv2.resize(m.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
                m_np = (m > 0.5).astype(np.uint8) * 255
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                m_np = cv2.dilate(m_np, kernel)
                if feather_px > 0:
                    ksize = feather_px * 2 + 1
                    m_np = cv2.GaussianBlur(m_np.astype(np.float32), (ksize, ksize), 0)
                else:
                    m_np = m_np.astype(np.float32)
                eye_mask = torch.from_numpy(m_np / 255.0).clamp(0.0, 1.0)
            else:
                eye_mask = node._create_face_mask(w, h, bx1, by1, bx2 - bx1, by2 - by1, 2, feather_px)

            eye_entries.append({
                "cx": (bx1 + bx2) / 2.0,
                "bbox": (bx1, by1, bx2, by2),
                "mask": eye_mask
            })
    except Exception as e:
        print(f"[SSG Catfishin' Warning] Eye segmentation skipped: {e}")
        return None, []

    if not eye_entries:
        return None, []

    eye_entries.sort(key=lambda e: e["cx"])
    combined = torch.zeros((h, w), dtype=torch.float32)
    for ent in eye_entries:
        combined = torch.maximum(combined, ent["mask"])
    return combined.clamp(0.0, 1.0), eye_entries

def normalize_bhwc_rgb(tensor):
    if not torch.is_tensor(tensor):
        return tensor
    while tensor.dim() > 4:
        if tensor.shape[1] == 1:
            tensor = tensor.squeeze(1)
        elif tensor.shape[1] in (1, 3, 4) and tensor.shape[2] == 1:
            tensor = tensor.squeeze(2)
        elif tensor.shape[0] == 1:
            tensor = tensor.squeeze(0)
        else:
            singleton_dims = [i for i, s in enumerate(tensor.shape[:-3]) if s == 1]
            if singleton_dims:
                tensor = tensor.squeeze(singleton_dims[0])
            else:
                tensor = tensor.reshape(-1, *tensor.shape[-3:])
                break
    if tensor.dim() == 3:
        tensor = tensor.unsqueeze(0)
    if tensor.dim() == 4:
        if tensor.shape[1] in (1, 3, 4) and tensor.shape[-1] not in (1, 3, 4):
            tensor = tensor.permute(0, 2, 3, 1)
        if tensor.shape[-1] == 1:
            tensor = tensor.repeat(1, 1, 1, 3)
        elif tensor.shape[-1] > 3:
            tensor = tensor[:, :, :, :3]
    return tensor
