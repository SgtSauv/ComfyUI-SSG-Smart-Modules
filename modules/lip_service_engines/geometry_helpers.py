# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/geometry_helpers.py
# Status: Stature, Positioning, Box Layout, Depth Plane & Aspect/Geometry Math Helpers for SSG Lip Service.
# ==========================================================================

import math
import random
import re

from ssg_prompt_core import (
    migrate_box_to_anchor_xy,
    derive_footprint_from_anchor_xy,
)


NARROW_PORTRAIT_RATIOS = {"9:16", "2:3"}


DEPTH_TO_ZINDEX = {"FG": 2, "MG": 1, "BG": 0}


LATENT_MIN_PX = 96  # 12 latent cells * 8px


SLOT_STYLE_MATCH_SCENE = "match_scene"


SLOT_STYLE_2D_ANIME = "2d_anime"


def _normalize_slot_style(raw_style) -> str:
    s = str(raw_style or "").strip().lower()
    if s in ("2d_anime", "2d / anime slot", "2d/anime slot", "2d", "anime", "anime_slot", "2d_slot", "cel"):
        return SLOT_STYLE_2D_ANIME
    if "2d" in s or "anime" in s:
        return SLOT_STYLE_2D_ANIME
    return SLOT_STYLE_MATCH_SCENE


PLANE_STAGE_SPECS = {
    "FG": {
        "plane": "FG",
        "baseHeight": 0.82,
        "floorY2": 0.96,
        "minFloorY2": 0.93,
        "maxFloorY2": 0.98,
        "depthCue": "in the foreground",
        "hdMinW": 256,
        "hdMinH": 384,
        "floorMinW": 144,
        "floorMinH": 224,
    },
    "MG": {
        "plane": "MG",
        "baseHeight": 0.78,
        "floorY2": 0.93,
        "minFloorY2": 0.90,
        "maxFloorY2": 0.96,
        "depthCue": "in the midground",
        "hdMinW": 208,
        "hdMinH": 304,
        "floorMinW": 120,
        "floorMinH": 176,
    },
    "BG": {
        "plane": "BG",
        "baseHeight": 0.75,
        "floorY2": 0.91,
        "minFloorY2": 0.88,
        "maxFloorY2": 0.94,
        "depthCue": "in the midground",
        "hdMinW": 176,
        "hdMinH": 256,
        "floorMinW": 104,
        "floorMinH": 144,
    },
}


_SEATED_POSE_RE = re.compile(
    r"\b(?:sitting|seated|kneeling|crouching|squatting|hands[\s-]+and[\s-]+knees|all[\s-]+fours|straddling)\b",
    re.IGNORECASE,
)


_HORIZONTAL_POSE_RE = re.compile(r"\b(?:lying|laying|reclining|prone)\b", re.IGNORECASE)


_INTERACTIVE_DUO_FALLBACK_RATIOS = ("16:9", "3:2", "4:5", "1:1")


_INTERACTIVE_DUO_CENTRAL_X_SPANS = ((0.08, 0.56), (0.44, 0.92))


def _is_seated_pose_text(text) -> bool:
    return bool(text and _SEATED_POSE_RE.search(str(text)))


def _is_horizontal_pose_text(text) -> bool:
    return bool(text and _HORIZONTAL_POSE_RE.search(str(text)))


def _box_aspect_ratio(coords) -> float:
    if not isinstance(coords, (list, tuple)) or len(coords) != 4:
        return 1.0
    try:
        w = max(1e-5, float(coords[2]) - float(coords[0]))
        h = max(1e-5, float(coords[3]) - float(coords[1]))
        return w / h
    except Exception:
        return 1.0


_NAMED_ASPECT_RATIOS = {
    "square": (1.0, 1.0),
    "portrait": (2.0, 3.0),
    "tall": (9.0, 16.0),
    "landscape": (3.0, 2.0),
    "wide": (16.0, 9.0),
    "ultrawide": (21.0, 9.0),
}


DEFAULT_LAYOUT_PRESETS = {
    1: [[0.25, 0.08, 0.75, 0.95]],
    2: [[0.04, 0.10, 0.49, 0.95], [0.51, 0.10, 0.96, 0.95]],
    3: [[0.05, 0.10, 0.33, 0.95], [0.36, 0.10, 0.64, 0.95], [0.67, 0.10, 0.95, 0.95]],
    4: [[0.02, 0.10, 0.25, 0.95], [0.27, 0.10, 0.50, 0.95], [0.52, 0.10, 0.75, 0.95], [0.77, 0.10, 0.98, 0.95]],
    5: [[0.01, 0.10, 0.19, 0.95], [0.21, 0.10, 0.39, 0.95], [0.41, 0.10, 0.59, 0.95], [0.61, 0.10, 0.79, 0.95], [0.81, 0.10, 0.99, 0.95]],
    6: [[0.01, 0.10, 0.16, 0.95], [0.17, 0.10, 0.32, 0.95], [0.33, 0.10, 0.49, 0.95], [0.51, 0.10, 0.66, 0.95], [0.67, 0.10, 0.83, 0.95], [0.84, 0.10, 0.99, 0.95]],
}


def _resolve_perspective_depth_cue(depth="FG", is_booru=False, is_tight_framed=False) -> str:
    if is_tight_framed:
        return ""
    plane = str(depth or "FG").upper().strip()
    if plane in ("MG", "BG"):
        return "in the midground"
    return "in the foreground"


def _parse_aspect_ratio_value(aspect_ratio="1:1") -> dict:
    raw = str(aspect_ratio or "1:1").strip().lower()
    clean = raw.split()[0] if raw else "1:1"
    if clean in _NAMED_ASPECT_RATIOS:
        rw, rh = _NAMED_ASPECT_RATIOS[clean]
        return {"rw": rw, "rh": rh, "ratio": rw / rh, "label": f"{int(rw)}:{int(rh)}"}
    sep = ":" if ":" in clean else ("x" if "x" in clean else None)
    if sep:
        parts = clean.split(sep)
        if len(parts) == 2:
            try:
                rw, rh = float(parts[0]), float(parts[1])
                if math.isfinite(rw) and math.isfinite(rh) and rw > 0 and rh > 0:
                    return {"rw": rw, "rh": rh, "ratio": rw / rh, "label": f"{parts[0]}:{parts[1]}"}
            except Exception:
                pass
    try:
        as_num = float(clean)
        if math.isfinite(as_num) and 0.1 < as_num < 10.0:
            return {"rw": as_num, "rh": 1.0, "ratio": as_num, "label": clean}
    except Exception:
        pass
    return {"rw": 1.0, "rh": 1.0, "ratio": 1.0, "label": "1:1"}


def _resolve_native_pixel_budget(model_spec_or_budget=None, family_key=None) -> int:
    if isinstance(model_spec_or_budget, (int, float)) and not isinstance(model_spec_or_budget, bool):
        if math.isfinite(model_spec_or_budget) and model_spec_or_budget >= 65536:
            return int(round(model_spec_or_budget))

    def _parse_res_str(res_str):
        m = re.search(r"(\d+)\s*[xX]\s*(\d+)", str(res_str or ""))
        if not m:
            return None
        px = int(m.group(1)) * int(m.group(2))
        return px if px >= 65536 else None

    def _from_spec(spec):
        if spec is None:
            return None
        if isinstance(spec, dict):
            native_px = spec.get("native_pixels")
            base_res = spec.get("base_resolution")
            native_res = spec.get("native_resolutions")
        else:
            native_px = getattr(spec, "native_pixels", None)
            base_res = getattr(spec, "base_resolution", None)
            native_res = getattr(spec, "native_resolutions", None)
        if isinstance(native_px, (int, float)) and not isinstance(native_px, bool) and native_px >= 65536:
            return int(round(native_px))
        if isinstance(base_res, (int, float)) and not isinstance(base_res, bool) and base_res >= 256:
            return int(round(base_res * base_res))
        if isinstance(native_res, (list, tuple)) and len(native_res) > 0:
            parsed = _parse_res_str(native_res[0])
            if parsed:
                return parsed
        return None

    def _from_family_key(fk):
        low = str(fk or "").lower().strip()
        if not low:
            return None
        if "sd15" in low or "sd1.5" in low or "animatediff_sd15" in low:
            return 512 * 512
        if low == "sd2" or "sd21" in low or "sd2.1" in low:
            return 768 * 768
        if any(k in low for k in ("sdxl", "pony", "illustrious", "noob", "flux")):
            return 1024 * 1024
        return None

    if isinstance(model_spec_or_budget, str):
        parsed_str = _parse_res_str(model_spec_or_budget)
        if parsed_str:
            return parsed_str
        return _from_family_key(model_spec_or_budget) or (1024 * 1024)

    direct = _from_spec(model_spec_or_budget)
    if direct:
        return direct
    fk_px = _from_family_key(family_key)
    if fk_px:
        return fk_px
    return 1024 * 1024


def _clamp_box_coords(coords):
    if not isinstance(coords, (list, tuple)) or len(coords) != 4:
        return None
    try:
        x1, y1, x2, y2 = [float(v) for v in coords]
    except Exception:
        return None
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    x1 = max(0.0, min(0.95, x1))
    y1 = max(0.0, min(0.95, y1))
    x2 = max(x1 + 0.05, min(1.0, x2))
    y2 = max(y1 + 0.05, min(1.0, y2))
    return [x1, y1, x2, y2]


def _ensure_box_anchor_and_footprint(box: dict) -> dict:
    """
    Guarantees every regional slot dict carries normalized chest-center anchor_xy
    ([cx, cy] in 0.05..0.95) plus a consistent soft internal [x1, y1, x2, y2] footprint.
    Automatically migrates legacy coords-only workflows to anchor_xy.
    """
    if not isinstance(box, dict):
        return box
    plane = str(box.get("plane") or box.get("depth") or "FG").upper().strip()
    if plane not in PLANE_STAGE_SPECS:
        plane = "FG"
    try:
        scale = float(box.get("stature_scale", 1.0) or 1.0)
    except Exception:
        scale = 1.0

    raw_anchor = box.get("anchor_xy")
    has_anchor = isinstance(raw_anchor, (list, tuple)) and len(raw_anchor) >= 2
    anchor_xy = migrate_box_to_anchor_xy(box)
    box["anchor_xy"] = anchor_xy

    clamped = _clamp_box_coords(box.get("coords"))
    if clamped is None or (has_anchor and not box.get("coords")):
        box["coords"] = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=scale)
    else:
        box["coords"] = clamped
    box["slot_style"] = _normalize_slot_style(box.get("slot_style"))
    return box


def _compute_real_output_dimensions(aspect_ratio="1:1", model_spec_or_budget=None, snap=64, family_key=None) -> dict:
    native_pixels = _resolve_native_pixel_budget(model_spec_or_budget, family_key=family_key)
    ar_info = _parse_aspect_ratio_value(aspect_ratio)
    ratio = ar_info["ratio"]
    step = snap if snap in (8, 16, 32, 64) else 64
    width = max(64, (int(round(math.sqrt(native_pixels * ratio))) // step) * step)
    height = max(64, (int(round(math.sqrt(native_pixels / ratio))) // step) * step)
    return {
        "width": width,
        "height": height,
        "native_pixels": native_pixels,
        "ratio": ratio,
        "aspect_ratio": ar_info["label"],
    }


def _get_plane_pixel_floors(model_spec_or_budget=None, family_key=None) -> dict:
    native_pixels = _resolve_native_pixel_budget(model_spec_or_budget, family_key=family_key)
    res_scale = math.sqrt(max(262144, native_pixels) / 1048576.0)

    def _snap8(v):
        return max(LATENT_MIN_PX, int(round(v / 8.0)) * 8)

    def _build_floor(spec):
        return {
            "plane": spec["plane"],
            "minW": max(LATENT_MIN_PX, spec["floorMinW"], _snap8(spec["hdMinW"] * res_scale)),
            "minH": max(LATENT_MIN_PX, spec["floorMinH"], _snap8(spec["hdMinH"] * res_scale)),
        }

    bg = _build_floor(PLANE_STAGE_SPECS["BG"])
    mg = _build_floor(PLANE_STAGE_SPECS["MG"])
    fg = _build_floor(PLANE_STAGE_SPECS["FG"])
    if mg["minW"] <= bg["minW"]:
        mg["minW"] = bg["minW"] + 16
    if fg["minW"] <= mg["minW"]:
        fg["minW"] = mg["minW"] + 16
    if mg["minH"] <= bg["minH"]:
        mg["minH"] = bg["minH"] + 24
    if fg["minH"] <= mg["minH"]:
        fg["minH"] = mg["minH"] + 24
    return {"FG": fg, "MG": mg, "BG": bg}


def _get_default_depth_planes_for_count(count: int) -> list:
    n = max(1, min(6, int(count or 1)))
    plane_map = {
        1: ["FG"],
        2: ["FG", "FG"],
        3: ["FG", "MG", "BG"],
        4: ["FG", "FG", "MG", "BG"],
        5: ["FG", "FG", "MG", "MG", "BG"],
        6: ["FG", "FG", "MG", "MG", "BG", "BG"],
    }
    return list(plane_map.get(n, ["FG"]))


def _compute_max_safe_cast_count(aspect_ratio="1:1", model_spec=None, max_allowed=6, family_key=None) -> dict:
    dimensions = _compute_real_output_dimensions(aspect_ratio, model_spec, snap=64, family_key=family_key)
    floors = _get_plane_pixel_floors(dimensions["native_pixels"])
    cap = max(1, min(6, int(max_allowed or 6)))
    usable_w = dimensions["width"] * 0.94
    gap_px = max(8, int(round(dimensions["width"] * 0.015)))
    max_safe_cast = 1
    for n in range(cap, 0, -1):
        planes = _get_default_depth_planes_for_count(n)
        req_w = sum(floors.get(p, {}).get("minW", LATENT_MIN_PX) for p in planes) + max(0, n - 1) * gap_px
        max_req_h = max(floors.get(p, {}).get("minH", LATENT_MIN_PX) for p in planes)
        if req_w <= usable_w and max_req_h <= dimensions["height"] * 0.96:
            max_safe_cast = n
            break
    return {"max_safe_cast": max_safe_cast, "dimensions": dimensions, "floors": floors}


def _roll_weighted_auto_cast(rng):
    r = rng.random()
    if r < 0.35:
        return 1
    if r < 0.75:
        return 2
    if r < 0.90:
        return 3
    return 4


def _resolve_character_stature(lora=None, dna_payload=None, dna_vault_entry=None, box_text="") -> dict:
    if isinstance(lora, dict):
        lora_tags = []
        phys = lora.get("physical_descriptors")
        if isinstance(phys, dict):
            lora_tags.extend(str(t) for t in (phys.get("core") or []) if t)
            lora_tags.extend(str(t) for t in (phys.get("all") or []) if t)
        for key in ("core_physical_triggers", "selected_triggers", "triggers", "author_triggers"):
            vals = lora.get(key)
            if isinstance(vals, list):
                lora_tags.extend(str(t) for t in vals if isinstance(t, str) and t)
        struct_trigs = lora.get("structured_triggers")
        if isinstance(struct_trigs, list):
            for t in struct_trigs:
                if isinstance(t, dict) and t.get("is_physical_descriptor") and t.get("tag"):
                    lora_tags.append(str(t["tag"]))
        if lora.get("name"):
            lora_tags.append(str(lora["name"]))
        blob = " ".join(lora_tags)
        if re.search(r"\b(?:towering|giant(?:ess)?|very[\s_]+tall|amazon(?:esque)?)\b", blob, re.IGNORECASE):
            return {"tier": "tall", "scale": 1.12, "source": "lora"}
        if re.search(r"\b(?:tall(?:\s+stature)?|statuesque|lanky)\b", blob, re.IGNORECASE) or lora.get("stature_tier") == "tall":
            return {"tier": "tall", "scale": 1.10, "source": "lora"}
        if re.search(r"\b(?:miniature|extremely[\s_]+short|diminutive|chibi|loli)\b", blob, re.IGNORECASE):
            return {"tier": "petite", "scale": 0.86, "source": "lora"}
        if re.search(r"\b(?:petite|short(?:\s+stature)?|small(?:\s+stature)?|child)\b", blob, re.IGNORECASE) or lora.get("stature_tier") == "petite":
            return {"tier": "petite", "scale": 0.88, "source": "lora"}

    dna_obj = None
    if isinstance(dna_payload, dict) and isinstance(dna_payload.get("dna"), dict):
        dna_obj = dna_payload["dna"]
    elif isinstance(dna_vault_entry, dict) and isinstance(dna_vault_entry.get("dna"), dict):
        dna_obj = dna_vault_entry["dna"]

    if isinstance(dna_obj, dict):
        raw_bh = dna_obj.get("body_height")
        if raw_bh is not None and raw_bh != "":
            try:
                bh = float(raw_bh)
                if math.isfinite(bh):
                    if bh <= -3:
                        return {"tier": "petite", "scale": 0.86, "source": "dna"}
                    if bh <= -2:
                        return {"tier": "petite", "scale": 0.88, "source": "dna"}
                    if bh <= -1:
                        return {"tier": "petite", "scale": 0.92, "source": "dna"}
                    if bh >= 3:
                        return {"tier": "tall", "scale": 1.14, "source": "dna"}
                    if bh >= 2:
                        return {"tier": "tall", "scale": 1.10, "source": "dna"}
                    if bh >= 1:
                        return {"tier": "tall", "scale": 1.08, "source": "dna"}
                    return {"tier": "standard", "scale": 1.00, "source": "dna"}
            except Exception:
                pass
        dna_attr_blob = " ".join(
            str(dna_obj.get(k) or "") for k in ("body_height", "height", "body_build", "build", "stature")
        )
        if re.search(r"\b(?:towering|giant(?:ess)?|very[\s_]+tall|amazon(?:esque)?)\b", dna_attr_blob, re.IGNORECASE):
            return {"tier": "tall", "scale": 1.12, "source": "dna"}
        if re.search(r"\b(?:tall|statuesque)\b", dna_attr_blob, re.IGNORECASE):
            return {"tier": "tall", "scale": 1.10, "source": "dna"}
        if re.search(r"\b(?:petite|short|small|child|chibi|loli|diminutive)\b", dna_attr_blob, re.IGNORECASE):
            return {"tier": "petite", "scale": 0.88, "source": "dna"}

    text_bits = [str(box_text or "")]
    for src in (dna_payload, dna_vault_entry):
        if isinstance(src, dict):
            if src.get("_compiled_positive"):
                text_bits.append(str(src["_compiled_positive"]))
            pos_d = (src.get("compiled_dialects") or {}).get("positive")
            if isinstance(pos_d, dict):
                for dk in ("prose", "natural", "booru", "pony"):
                    if pos_d.get(dk):
                        text_bits.append(str(pos_d[dk]))
    text_blob = " ".join(b for b in text_bits if b)
    if re.search(r"\b(?:towering|giant(?:ess)?|very[\s_]+tall|amazon(?:esque)?)\b", text_blob, re.IGNORECASE):
        return {"tier": "tall", "scale": 1.12, "source": "text"}
    if re.search(r"\b(?:tall\s+stature|\btall\b|statuesque)\b", text_blob, re.IGNORECASE):
        return {"tier": "tall", "scale": 1.09, "source": "text"}
    if re.search(r"\b(?:miniature|extremely[\s_]+short|chibi|loli)\b", text_blob, re.IGNORECASE):
        return {"tier": "petite", "scale": 0.86, "source": "text"}
    if re.search(r"\b(?:petite(?:\s+stature)?|short\s+stature|small\s+stature|\bchild\b)\b", text_blob, re.IGNORECASE):
        return {"tier": "petite", "scale": 0.88, "source": "text"}
    return {"tier": "standard", "scale": 1.00, "source": "default"}


def _compute_staggered_foot_offset(rng, index_in_plane=0, plane_count=1, polarity=1.0) -> float:
    if rng is None:
        rng = random.Random(1)
    if plane_count <= 1:
        return round(rng.uniform(-0.008, 0.008), 4)
    magnitude = rng.uniform(0.03, 0.05)
    base_sign = float(polarity) if (index_in_plane % 2 == 0) else -float(polarity)
    spread = ((index_in_plane % 3) - 1) * 0.005 if plane_count >= 3 else 0.0
    return round(base_sign * magnitude + spread, 4)


def _annotate_same_plane_neighbors(boxes_list):
    if not isinstance(boxes_list, list):
        return []
    by_plane = {}
    for b in boxes_list:
        if not isinstance(b, dict) or not isinstance(b.get("coords"), (list, tuple)) or len(b["coords"]) != 4:
            continue
        plane = str(b.get("plane") or b.get("depth") or "FG").upper().strip()
        if plane not in PLANE_STAGE_SPECS:
            plane = "FG"
        b["plane"] = plane
        by_plane.setdefault(plane, []).append(b)

    for b in boxes_list:
        if not isinstance(b, dict) or not isinstance(b.get("coords"), (list, tuple)) or len(b["coords"]) != 4:
            continue
        plane = b.get("plane") or b.get("depth") or "FG"
        x1, y1, x2, y2 = [float(v) for v in b["coords"]]
        my_h = max(0.01, y2 - y1)
        my_cx = (x1 + x2) / 2.0
        bid = int(b.get("id", 0))
        peers = [other for other in by_plane.get(plane, []) if int(other.get("id", 0)) != bid]
        left_neighbor_x2 = None
        right_neighbor_x1 = None
        neighbors = []
        for other in peers:
            ox1, oy1, ox2, oy2 = [float(v) for v in other["coords"]]
            other_h = max(0.01, oy2 - oy1)
            other_cx = (ox1 + ox2) / 2.0
            if other_cx < my_cx:
                if left_neighbor_x2 is None or ox2 > left_neighbor_x2:
                    left_neighbor_x2 = round(ox2, 4)
            else:
                if right_neighbor_x1 is None or ox1 < right_neighbor_x1:
                    right_neighbor_x1 = round(ox1, 4)
            neighbors.append({
                "id": int(other.get("id", 0)),
                "x1": round(ox1, 4),
                "y1": round(oy1, 4),
                "x2": round(ox2, 4),
                "y2": round(oy2, 4),
                "plane": plane,
                "stature": str(other.get("stature") or "standard"),
                "stature_scale": float(other.get("stature_scale", 1.0) or 1.0),
                "relative_height_ratio": round(my_h / other_h, 3),
            })
        if neighbors:
            mean_h = sum(max(0.01, n["y2"] - n["y1"]) for n in neighbors) / len(neighbors)
            mean_y1 = sum(n["y1"] for n in neighbors) / len(neighbors)
            mean_y2 = sum(n["y2"] for n in neighbors) / len(neighbors)
        else:
            mean_h, mean_y1, mean_y2 = my_h, y1, y2
        b["same_plane_neighbors"] = neighbors
        b["neighbor_framing"] = {
            "plane": plane,
            "same_plane_count": len(neighbors),
            "mean_neighbor_height": round(mean_h, 4),
            "mean_neighbor_y1": round(mean_y1, 4),
            "mean_neighbor_y2": round(mean_y2, 4),
            "relative_height_ratio": round(my_h / max(0.01, mean_h), 3),
            "left_neighbor_x2": left_neighbor_x2,
            "right_neighbor_x1": right_neighbor_x1,
        }
    return boxes_list


def _snap_headless_box_to_plane(
    box,
    dimensions,
    floors,
    rng,
    index_in_plane=0,
    plane_count=1,
    polarity=1.0,
    pose_text="",
):
    if not isinstance(box, dict) or not isinstance(box.get("coords"), (list, tuple)) or len(box["coords"]) != 4:
        return
    plane = str(box.get("plane") or box.get("depth") or "FG").upper().strip()
    if plane not in PLANE_STAGE_SPECS:
        plane = "FG"
    spec = PLANE_STAGE_SPECS[plane]
    floor = floors.get(plane) or floors["FG"]
    dim_w = max(64, int(dimensions.get("width", 1024)))
    dim_h = max(64, int(dimensions.get("height", 1024)))
    scale = float(box.get("stature_scale", 1.0) or 1.0)

    pose_blob = " ".join(
        str(v)
        for v in (pose_text, box.get("pose_text"), box.get("user_prompt"), box.get("prompt"))
        if isinstance(v, str) and v.strip()
    )
    seated_scale = 0.82 if _is_seated_pose_text(pose_blob) else 1.0

    min_h_norm = min(0.92, max(0.10, floor["minH"] / float(dim_h)))
    min_w_norm = min(0.92, max(0.10, floor["minW"] / float(dim_w)))
    stagger = _compute_staggered_foot_offset(rng, index_in_plane, plane_count, polarity=polarity)
    y2 = max(spec["minFloorY2"], min(spec["maxFloorY2"], spec["floorY2"] + stagger))
    y2 = max(0.02 + min_h_norm, min(0.98, y2))

    target_h = max(min_h_norm, spec["baseHeight"] * scale * seated_scale)
    y1 = y2 - target_h
    if y1 < 0.02:
        y1 = 0.02
        y2 = min(0.98, max(y2, y1 + min_h_norm))

    x1, _, x2, _ = [float(v) for v in box["coords"]]
    if (x2 - x1) < min_w_norm:
        cx = (x1 + x2) / 2.0
        x1 = max(0.01, min(0.99 - min_w_norm, cx - min_w_norm / 2.0))
        x2 = min(0.99, x1 + min_w_norm)
    box["plane"] = plane
    box["depth"] = plane
    box["z_index"] = DEPTH_TO_ZINDEX.get(plane, 1)
    box["depth_cue"] = spec["depthCue"]
    box["coords"] = [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)]
    box["anchor_xy"] = migrate_box_to_anchor_xy(box["coords"])


def _apply_headless_stage_geometry(
    boxes,
    aspect_ratio="1:1",
    model_spec=None,
    family_key=None,
    rng=None,
    regional_lora_map=None,
    saved_dna_chars=None,
    respect_manual_geometry=True,
    assign_default_planes=True,
    pose_tokens_by_box=None,
    box_tokens_by_box=None,
    interactive_duo=False,
):
    if not boxes:
        return None
    if rng is None:
        rng = random.Random(1)

    dimensions = _compute_real_output_dimensions(aspect_ratio, model_spec, snap=64, family_key=family_key)
    floors = _get_plane_pixel_floors(dimensions["native_pixels"])
    ordered = sorted(
        [b for b in boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)],
        key=lambda b: int(b.get("id", 0)),
    )
    if not ordered:
        return {"dimensions": dimensions, "floors": floors}

    default_planes = _get_default_depth_planes_for_count(len(ordered))
    auto_boxes = []

    # Check whether V2 roles provide an explicit staggered plane layout that fits
    # non-overlapping horizontal slots cleanly; if all V2 roles flatten onto one
    # plane (e.g. all FG on 3c/4c) or would overflow usable_span, fall back to
    # V1's staggered default_planes (FG/MG/BG).
    use_v2_planes = False
    auto_candidates = [
        b for b in ordered
        if not ((respect_manual_geometry and bool(b.get("is_manual_geometry", False))) or bool(b.get("is_theme_pinned", False)))
    ]
    if assign_default_planes and auto_candidates and all(str(b.get("_v2_role_plane") or "").upper().strip() in PLANE_STAGE_SPECS for b in auto_candidates):
        v2_planes = [str(b.get("_v2_role_plane") or "").upper().strip() for b in auto_candidates]
        if len(set(v2_planes)) >= 2 or (len(auto_candidates) == 1 and v2_planes[0] != "FG"):
            cand_dim_w = max(64, dimensions["width"])
            cand_margin = 0.02
            cand_gap = max(0.015, min(0.03, 12.0 / cand_dim_w)) if len(auto_candidates) > 1 else 0.0
            cand_usable = max(0.20, 1.0 - (cand_margin * 2.0) - (cand_gap * max(0, len(auto_candidates) - 1)))
            cand_req = sum(min(0.92, max(0.10, floors[p]["minW"] / float(cand_dim_w))) for p in v2_planes)
            if cand_req <= cand_usable:
                use_v2_planes = True

    for idx, b in enumerate(ordered):
        bid = int(b.get("id", 0))
        is_manual = bool(b.get("is_manual_geometry", False))
        is_theme_pinned = bool(b.get("is_theme_pinned", False))
        v2_role_plane = str(b.pop("_v2_role_plane", "") or "").upper().strip()
        if assign_default_planes and not is_manual and not is_theme_pinned:
            if use_v2_planes and v2_role_plane in PLANE_STAGE_SPECS:
                plane = v2_role_plane
            else:
                plane = default_planes[idx]
        else:
            raw_p = str(b.get("depth") or b.get("plane") or default_planes[idx]).upper().strip()
            plane = raw_p if raw_p in PLANE_STAGE_SPECS else "FG"

        b["depth"] = plane
        b["plane"] = plane
        if is_theme_pinned and isinstance(b.get("z_index"), (int, float)) and not isinstance(b.get("z_index"), bool):
            b["z_index"] = int(b["z_index"])
        else:
            b["z_index"] = DEPTH_TO_ZINDEX.get(plane, 1)
        b["depth_cue"] = PLANE_STAGE_SPECS[plane]["depthCue"]

        lora = None
        if isinstance(regional_lora_map, dict):
            lora = regional_lora_map.get(bid) or regional_lora_map.get(str(bid))
        dna_vault_entry = None
        actor_str = str(b.get("actor") or "").strip()
        if not b.get("dna_payload") and actor_str.startswith("dna:") and saved_dna_chars:
            dna_key = actor_str[4:].strip().lower()
            dna_vault_entry = next(
                (
                    d for d in saved_dna_chars
                    if str(d.get("id") or "").lower() == dna_key or str(d.get("name") or "").lower() == dna_key
                ),
                None,
            )
        box_text = " ".join(
            str(v) for v in (b.get("user_prompt"), b.get("prompt")) if isinstance(v, str) and v.strip()
        )
        stature = _resolve_character_stature(
            lora=lora,
            dna_payload=b.get("dna_payload"),
            dna_vault_entry=dna_vault_entry,
            box_text=box_text,
        )
        b["stature"] = stature["tier"]
        if not (is_theme_pinned and bool(b.get("_has_theme_stature_scale", False))):
            b["stature_scale"] = stature["scale"]

        if not ((respect_manual_geometry and is_manual) or is_theme_pinned):
            auto_boxes.append(b)

    if auto_boxes:
        dim_w = max(64, dimensions["width"])
        margin = 0.02
        gap = max(0.015, min(0.03, 12.0 / dim_w)) if len(auto_boxes) > 1 else 0.0
        usable_span = max(0.20, 1.0 - (margin * 2.0) - (gap * max(0, len(auto_boxes) - 1)))
        req_widths = [
            min(0.92, max(0.10, floors[b["plane"]]["minW"] / float(dim_w)))
            for b in auto_boxes
        ]
        sum_req = sum(req_widths)

        if len(auto_boxes) == 1:
            b = auto_boxes[0]
            c = b.get("coords") or [0.25, 0.08, 0.75, 0.95]
            w = max(req_widths[0], min(0.62, 0.50))
            x1 = round((1.0 - w) / 2.0, 4)
            b["coords"] = [x1, float(c[1]), round(x1 + w, 4), float(c[3])]
        elif interactive_duo and len(auto_boxes) == 2:
            for idx_b, (b, req_w) in enumerate(zip(auto_boxes, req_widths)):
                c = b.get("coords") or [0.18, 0.10, 0.72, 0.95]
                base_x1, base_x2 = _INTERACTIVE_DUO_CENTRAL_X_SPANS[idx_b]
                span_w = max(req_w, base_x2 - base_x1)
                cx = (base_x1 + base_x2) / 2.0
                x1 = max(0.06, min(0.94 - span_w, cx - span_w / 2.0))
                x2 = min(0.94, x1 + span_w)
                b["coords"] = [round(x1, 4), float(c[1]), round(x2, 4), float(c[3])]
        elif len(auto_boxes) == 2 and not interactive_duo:
            # Soft natural duo spacing: allow character chest-pin masks to feather smoothly
            # across shared center space without carving a hard vertical channel down the middle.
            center_gap = 0.02
            duo_usable = max(0.30, 1.0 - (margin * 2.0) - center_gap)
            if sum_req <= duo_usable:
                extra_per_box = (duo_usable - sum_req) / 2.0
                w0 = min(0.46, max(0.34, req_widths[0] + extra_per_box))
                w1 = min(0.46, max(0.34, req_widths[1] + extra_per_box))
            else:
                fit_scale = duo_usable / max(0.01, sum_req)
                w0 = min(0.46, max(0.10, req_widths[0] * fit_scale))
                w1 = min(0.46, max(0.10, req_widths[1] * fit_scale))
            c0 = auto_boxes[0].get("coords") or [0.04, 0.10, 0.49, 0.95]
            c1 = auto_boxes[1].get("coords") or [0.51, 0.10, 0.96, 0.95]
            total_span = w0 + center_gap + w1
            start_x = max(margin, (1.0 - total_span) / 2.0)
            x1_0 = max(0.02, start_x)
            x2_0 = min(0.54, x1_0 + w0)
            x1_1 = max(x2_0 + center_gap, 1.0 - margin - w1)
            x2_1 = min(0.98, x1_1 + w1)
            auto_boxes[0]["coords"] = [round(x1_0, 4), float(c0[1]), round(x2_0, 4), float(c0[3])]
            auto_boxes[1]["coords"] = [round(x1_1, 4), float(c1[1]), round(x2_1, 4), float(c1[3])]
        elif sum_req <= usable_span:
            extra_per_box = (usable_span - sum_req) / float(len(auto_boxes))
            cursor_x = margin
            for b, req_w in zip(auto_boxes, req_widths):
                c = b.get("coords") or [0.05, 0.10, 0.95, 0.95]
                w = min(0.55, req_w + extra_per_box)
                x1 = max(0.01, min(0.99 - w, cursor_x))
                x2 = min(0.99, x1 + w)
                b["coords"] = [round(x1, 4), float(c[1]), round(x2, 4), float(c[3])]
                cursor_x = x2 + gap
        else:
            max_span = 0.96
            step = (max_span - req_widths[-1]) / float(len(auto_boxes) - 1) if len(auto_boxes) > 1 else 0.0
            for i, (b, req_w) in enumerate(zip(auto_boxes, req_widths)):
                c = b.get("coords") or [0.05, 0.10, 0.95, 0.95]
                x1 = max(0.02, min(0.98 - req_w, 0.02 + i * step))
                x2 = min(0.98, x1 + req_w)
                b["coords"] = [round(x1, 4), float(c[1]), round(x2, 4), float(c[3])]

        plane_groups = {"FG": [], "MG": [], "BG": []}
        for b in auto_boxes:
            p_key = b["plane"] if b["plane"] in plane_groups else "FG"
            plane_groups[p_key].append(b)

        for p_key in ("FG", "MG", "BG"):
            grp = plane_groups[p_key]
            if not grp:
                continue
            grp.sort(key=lambda item: float((item.get("coords") or [0.0])[0]))
            polarity = 1.0 if rng.random() < 0.5 else -1.0
            for idx_in_plane, b in enumerate(grp):
                bid = int(b.get("id", 0))
                pose_bits = []
                if isinstance(pose_tokens_by_box, dict):
                    pose_bits.extend(pose_tokens_by_box.get(bid, []) or [])
                if isinstance(box_tokens_by_box, dict):
                    pose_bits.extend(box_tokens_by_box.get(bid, []) or [])
                _snap_headless_box_to_plane(
                    b, dimensions, floors, rng,
                    index_in_plane=idx_in_plane,
                    plane_count=len(grp),
                    polarity=polarity,
                    pose_text=" ".join(str(x) for x in pose_bits if x),
                )
                pose_blob_joined = " ".join(str(x) for x in pose_bits if x)
                if len(auto_boxes) >= 2 and _is_horizontal_pose_text(pose_blob_joined):
                    # Permit wider/overlapping interaction footprint for horizontal/dynamic poses
                    bx1, by1, bx2, by2 = [float(v) for v in b["coords"]]
                    cur_bw = bx2 - bx1
                    target_bw = max(cur_bw, min(0.58, 0.48))
                    if target_bw > cur_bw + 0.01:
                        cx = (bx1 + bx2) / 2.0
                        nx1 = max(0.02, min(0.98 - target_bw, cx - target_bw / 2.0))
                        nx2 = min(0.98, nx1 + target_bw)
                        b["coords"] = [round(nx1, 4), round(by1, 4), round(nx2, 4), round(by2, 4)]
                        b["anchor_xy"] = migrate_box_to_anchor_xy(b["coords"])

    _annotate_same_plane_neighbors(ordered)
    return {"dimensions": dimensions, "floors": floors}


def _parse_aspect_ratio_float(ratio_str):
    raw = str(ratio_str or "").strip().lower()
    if not raw:
        return None
    sep = ":" if ":" in raw else ("x" if "x" in raw else None)
    if not sep:
        return None
    try:
        a, b = raw.split(sep, 1)
        rw, rh = float(a.strip()), float(b.strip())
        if rw > 0 and rh > 0:
            return rw / rh
    except Exception:
        return None
    return None


def _is_landscape_aspect(ratio_str) -> bool:
    ar = _parse_aspect_ratio_float(ratio_str)
    return bool(ar is not None and ar > 1.05)


def _pick_landscape_aspect_from_spec(model_spec, rng=None) -> str:
    native_res = list(getattr(model_spec, "native_resolutions", ()) or ()) if model_spec is not None else []
    buckets = []
    for entry in native_res:
        raw = str(entry or "").strip().lower()
        if "x" not in raw:
            continue
        try:
            ws, hs = raw.split("x", 1)
            bw, bh = int(ws.strip()), int(hs.strip())
            if bw > bh and bw >= 256 and bh >= 256:
                buckets.append((bw, bh, bw / float(bh)))
        except Exception:
            continue
    if not buckets:
        return "16:9"
    preferred_targets = (16.0 / 9.0, 21.0 / 9.0, 3.0 / 2.0)
    wide_pool = [b for b in buckets if b[2] >= 1.40] or buckets
    scored = sorted(wide_pool, key=lambda b: min(abs(b[2] - t) for t in preferred_targets))
    top_n = scored[:min(3, len(scored))]
    chosen = rng.choice(top_n) if rng is not None else top_n[0]
    ar = chosen[2]
    if ar >= 2.1:
        return "21:9"
    if ar >= 1.65:
        return "16:9"
    if ar >= 1.40:
        return "3:2"
    return f"{chosen[0]}:{chosen[1]}"


_DISTANT_CAST_SCENIC_RE = re.compile(
    r"\b(?:epic\s+wide|distant\s+figures|small\s+people\s+in\s+background)\b",
    re.IGNORECASE,
)


_WIDE_ANGLE_FRAMING_RE = re.compile(
    r"\b(?:24\s*mm|wide[\s_-]*angle|vantage_wide|panoramic|epic\s+wide)\b",
    re.IGNORECASE,
)


_DISTANT_SILHOUETTE_HEIGHTS = {"FG": 0.28, "MG": 0.22, "BG": 0.17}


_DISTANT_HORIZON_Y2 = {"FG": 0.86, "MG": 0.80, "BG": 0.74}


def _apply_epic_wide_silhouette_geometry(boxes):
    """Scales auto-spawned character boxes down to distant horizon silhouette proportions."""
    if not boxes:
        return
    for b in boxes:
        if not isinstance(b, dict) or bool(b.get("is_manual_geometry", False)) or bool(b.get("is_theme_pinned", False)):
            continue
        coords = b.get("coords")
        if not isinstance(coords, (list, tuple)) or len(coords) != 4:
            continue
        x1, _, x2, _ = [float(v) for v in coords]
        plane = str(b.get("plane") or b.get("depth") or "FG").upper().strip()
        if plane not in _DISTANT_SILHOUETTE_HEIGHTS:
            plane = "FG"
        target_h = _DISTANT_SILHOUETTE_HEIGHTS[plane]
        y2 = _DISTANT_HORIZON_Y2[plane]
        y1 = max(0.05, y2 - target_h)
        b["coords"] = [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)]
        b["anchor_xy"] = migrate_box_to_anchor_xy(b["coords"])


def _compute_spatial_cues(boxes):
    """
    Disabled: Spatial positioning is handled natively by box coordinates
    and Pass 0 horizontal placement, preventing artificial gaze fighting.
    """
    return {int(b.get("id", 0)): [] for b in boxes}


def _has_fullbody_multi_cast_boxes(boxes) -> bool:
    if not isinstance(boxes, (list, tuple)) or len(boxes) < 2:
        return False
    for bx in boxes:
        if not isinstance(bx, dict):
            continue
        coords = bx.get("coords")
        if isinstance(coords, (list, tuple)) and len(coords) >= 4:
            try:
                if (float(coords[3]) - float(coords[1])) >= 0.70:
                    return True
            except (TypeError, ValueError):
                pass
    return False
