# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_prompt_core.py
# Status: Painter's Algorithm Mask Subtraction, Intent Mutual Exclusivity, SSOT Model Matrix Dialect Arbitration, & Shared Token Serialization
# ==========================================================================

import os
import sys
import glob
import json
import re
import tempfile
import threading
import torch
try:
    from server import PromptServer
except ImportError:
    PromptServer = None
from aiohttp import web

# ==============================================================================
# 1. CENTRALIZED BACKEND TELEMETRY BUS & REGISTRY
# ==============================================================================

SSG_BACKEND_BUS = {i: {} for i in range(6)}
SSG_MODULE_REGISTRY = {}

_BACKEND_BUS_DOMAINS = (
    "loras",
    "ingestion",
    "controlnet",
    "detailers",
    "prompting",
    "sampling",
    "image_fx",
)
_TRANSIENT_PROMPT_SCRUB_DOMAINS = (
    "loras",
    "ingestion",
    "controlnet",
    "detailers",
)
_BACKEND_BUS_NODE_OWNERS = {}
_BACKEND_BUS_LOCK = threading.RLock()

def unpack_image_batch(tensor):
    """
    Standardizes 3D, 4D, or 5D (video/batch) image tensors into standard [B, H, W, C] format.
    Returns the flattened 4D tensor and the original shape tuple for reconstruction.
    """
    if not torch.is_tensor(tensor):
        return tensor, None

    orig_shape = tensor.shape
    if tensor.ndim == 3:
        return tensor.unsqueeze(0), orig_shape
    elif tensor.ndim == 5:
        b, f, h, w, c = orig_shape
        return tensor.reshape(b * f, h, w, c), orig_shape
    return tensor, orig_shape

def repack_image_batch(tensor, orig_shape):
    """
    Restores processed 4D image tensors [B, H, W, C] back to their original 3D or 5D shapes,
    dynamically adapting to any upscale modifications to H and W.
    """
    if not torch.is_tensor(tensor) or orig_shape is None:
        return tensor

    if len(orig_shape) == 3:
        return tensor.squeeze(0)
    elif len(orig_shape) == 5:
        b, f = orig_shape[0], orig_shape[1]
        cur_h, cur_w, cur_c = tensor.shape[-3], tensor.shape[-2], tensor.shape[-1]
        return tensor.reshape(b, f, cur_h, cur_w, cur_c)
    return tensor

def parse_bus_lane(target_socket="Lane 1", default=1, deck_config=None):
    try:
        if deck_config is not None:
            cfg = None
            if isinstance(deck_config, dict):
                cfg = deck_config
            elif isinstance(deck_config, str) and deck_config.strip():
                try:
                    parsed = json.loads(deck_config)
                    if isinstance(parsed, dict):
                        cfg = parsed
                except Exception:
                    cfg = None
            if cfg is not None and "bus_lane" in cfg and cfg["bus_lane"] is not None:
                raw_lane = cfg["bus_lane"]
                if isinstance(raw_lane, int) and not isinstance(raw_lane, bool):
                    if 0 <= raw_lane <= 5 or raw_lane in (98, 99):
                        return raw_lane
                elif isinstance(raw_lane, str) and raw_lane.strip().lstrip("+-").isdigit():
                    lane_val = int(raw_lane.strip())
                    if 0 <= lane_val <= 5 or lane_val in (98, 99):
                        return lane_val

        if isinstance(target_socket, int) and not isinstance(target_socket, bool):
            if target_socket in (98, 99):
                return target_socket
            return max(0, min(5, target_socket))
        if isinstance(target_socket, str):
            trailing = re.search(r"(?:^|[^0-9])([0-9]+)\s*$", target_socket)
            if trailing:
                val = int(trailing.group(1))
                if val in (98, 99):
                    return val
                return max(0, min(5, val))
            match = re.search(r"(?<!\d)([0-5])(?!\d)", target_socket)
            if match:
                return max(0, min(5, int(match.group(1))))
    except Exception:
        pass
    return default

def _extract_payload_node_id(payload, explicit_node_id=None):
    if explicit_node_id is not None and str(explicit_node_id).strip() != "":
        return str(explicit_node_id).strip()
    if isinstance(payload, dict):
        direct = payload.get("node_id")
        if direct is not None and str(direct).strip() != "":
            return str(direct).strip()
        for sub_val in payload.values():
            if isinstance(sub_val, dict):
                sub_id = sub_val.get("node_id")
                if sub_id is not None and str(sub_id).strip() != "":
                    return str(sub_id).strip()
    return None


def evict_bus_lane_domains(lane, domains=None, node_id=None):
    """
    Evicts specified telemetry domains from SSG_BACKEND_BUS[lane].
    When node_id is supplied, only removes entries owned by that node_id
    (including nested detailer sub-entries like detailers['catfishin'] / detailers['spit_shine']).
    """
    evicted = []
    target_domains = tuple(domains) if domains is not None else _BACKEND_BUS_DOMAINS
    owner_str = str(node_id).strip() if (node_id is not None and str(node_id).strip() != "") else None
    try:
        valid_lane = parse_bus_lane(lane, default=1)
        with _BACKEND_BUS_LOCK:
            lane_dict = SSG_BACKEND_BUS.get(valid_lane)
            if not isinstance(lane_dict, dict):
                return evicted
            for dom in target_domains:
                if dom not in lane_dict:
                    continue
                entry = lane_dict.get(dom)
                if owner_str is None:
                    lane_dict.pop(dom, None)
                    evicted.append((valid_lane, dom))
                    continue

                if isinstance(entry, dict):
                    top_owner = entry.get("node_id")
                    if top_owner is not None and str(top_owner).strip() == owner_str:
                        lane_dict.pop(dom, None)
                        evicted.append((valid_lane, dom))
                        continue
                    removed_sub = False
                    for sub_k, sub_v in list(entry.items()):
                        if isinstance(sub_v, dict):
                            sub_owner = sub_v.get("node_id")
                            if sub_owner is not None and str(sub_owner).strip() == owner_str:
                                entry.pop(sub_k, None)
                                removed_sub = True
                    if removed_sub:
                        evicted.append((valid_lane, dom))
                        if len(entry) == 0:
                            lane_dict.pop(dom, None)
    except Exception as e:
        print(f"[SSG Bus Error] Failed evicting lane {lane} domains {target_domains}: {e}")
    return evicted


def evict_node_from_backend_bus(node_id, domains=None, preserve_lane=None):
    """
    Evicts all prior backend bus entries written by node_id across lanes 0-5
    (excluding preserve_lane if provided).
    """
    owner_str = str(node_id).strip() if (node_id is not None and str(node_id).strip() != "") else None
    evicted = []
    if not owner_str:
        return evicted
    target_domains = tuple(domains) if domains is not None else _BACKEND_BUS_DOMAINS
    with _BACKEND_BUS_LOCK:
        tracked = set(_BACKEND_BUS_NODE_OWNERS.get(owner_str, set()))
        candidate_lanes = set(range(6))
        for t_lane, _t_dom in tracked:
            candidate_lanes.add(t_lane)
        for ch in candidate_lanes:
            if preserve_lane is not None and ch == preserve_lane:
                continue
            evicted.extend(evict_bus_lane_domains(ch, domains=target_domains, node_id=owner_str))
        if preserve_lane is None:
            _BACKEND_BUS_NODE_OWNERS.pop(owner_str, None)
        else:
            remaining = {
                pair for pair in tracked
                if pair[0] == preserve_lane or pair[1] not in target_domains
            }
            if remaining:
                _BACKEND_BUS_NODE_OWNERS[owner_str] = remaining
            else:
                _BACKEND_BUS_NODE_OWNERS.pop(owner_str, None)
    return evicted


def scrub_stale_backend_bus_on_prompt_start(prompt_data=None):
    """
    Clears stale transient backend bus domains ('loras', 'ingestion', 'controlnet',
    'detailers') on active lanes 1-5 whose owning node_id is not scheduled in the
    incoming ComfyUI prompt graph so muted/bypassed/parked modules never bleed across runs.
    """
    evicted = []
    graph = None
    if isinstance(prompt_data, dict):
        if isinstance(prompt_data.get("prompt"), dict):
            graph = prompt_data["prompt"]
        else:
            graph = prompt_data
    scheduled_ids = {str(nid).strip() for nid in graph.keys()} if isinstance(graph, dict) else None

    with _BACKEND_BUS_LOCK:
        for ch in range(1, 6):
            lane_dict = SSG_BACKEND_BUS.get(ch)
            if not isinstance(lane_dict, dict):
                continue
            for dom in _TRANSIENT_PROMPT_SCRUB_DOMAINS:
                if dom not in lane_dict:
                    continue
                entry = lane_dict.get(dom)
                if scheduled_ids is None:
                    lane_dict.pop(dom, None)
                    evicted.append((ch, dom))
                    continue
                if isinstance(entry, dict):
                    if dom == "detailers" and "node_id" not in entry:
                        removed_any = False
                        for sub_k, sub_v in list(entry.items()):
                            if isinstance(sub_v, dict):
                                sub_owner = sub_v.get("node_id")
                                owner_str = str(sub_owner).strip() if sub_owner is not None else ""
                                if not owner_str or owner_str not in scheduled_ids:
                                    entry.pop(sub_k, None)
                                    removed_any = True
                            else:
                                entry.pop(sub_k, None)
                                removed_any = True
                        if removed_any:
                            evicted.append((ch, dom))
                        if len(entry) == 0:
                            lane_dict.pop(dom, None)
                    else:
                        owner = entry.get("node_id")
                        owner_str = str(owner).strip() if owner is not None else ""
                        if not owner_str or owner_str not in scheduled_ids:
                            lane_dict.pop(dom, None)
                            evicted.append((ch, dom))
                else:
                    lane_dict.pop(dom, None)
                    evicted.append((ch, dom))

        for owner_str in list(_BACKEND_BUS_NODE_OWNERS.keys()):
            if scheduled_ids is None or owner_str not in scheduled_ids:
                remaining = {
                    pair for pair in _BACKEND_BUS_NODE_OWNERS.get(owner_str, set())
                    if pair[1] not in _TRANSIENT_PROMPT_SCRUB_DOMAINS
                }
                if remaining:
                    _BACKEND_BUS_NODE_OWNERS[owner_str] = remaining
                else:
                    _BACKEND_BUS_NODE_OWNERS.pop(owner_str, None)
    return evicted


def update_bus_lane(lane, key, payload, node_id=None):
    try:
        valid_lane = parse_bus_lane(lane, default=1)
        owner_id = _extract_payload_node_id(payload, explicit_node_id=node_id)

        with _BACKEND_BUS_LOCK:
            if valid_lane == 0:
                if owner_id:
                    evict_node_from_backend_bus(owner_id, domains=_BACKEND_BUS_DOMAINS)
                elif isinstance(SSG_BACKEND_BUS.get(0), dict):
                    SSG_BACKEND_BUS[0].pop(key, None)
                return

            if owner_id:
                evict_node_from_backend_bus(owner_id, domains=(key,), preserve_lane=valid_lane)
                _BACKEND_BUS_NODE_OWNERS.setdefault(owner_id, set()).add((valid_lane, key))

            if valid_lane not in SSG_BACKEND_BUS:
                SSG_BACKEND_BUS[valid_lane] = {}
            if isinstance(payload, dict) and isinstance(SSG_BACKEND_BUS[valid_lane].get(key), dict):
                SSG_BACKEND_BUS[valid_lane][key].update(payload)
            else:
                SSG_BACKEND_BUS[valid_lane][key] = payload
    except Exception as e:
        print(f"[SSG Bus Error] Failed updating lane {lane} [{key}]: {e}")

# ==============================================================================
# 2. ASPECT RATIOS & GEOMETRY
# ==============================================================================

CANONICAL_RATIOS = {
    "1:1": 1.0,
    "4:5": 0.80,
    "5:4": 1.25,
    "3:4": 0.75,
    "4:3": 1.3333333333333333,
    "2:3": 0.6666666666666666,
    "3:2": 1.50,
    "9:16": 0.5625,
    "16:9": 1.7777777777777777,
    "9:21": 0.42857142857142855,
    "21:9": 2.3333333333333335,
    "1:2": 0.50,
    "2:1": 2.00,
    "1.85:1": 1.85,
    "2.39:1": 2.39
}

NAMED_RATIO_ALIASES = {
    "square": "1:1",
    "instagram": "4:5",
    "portrait": "2:3",
    "tall": "9:16",
    "ultrawide": "21:9",
    "landscape": "16:9",
    "theatrical": "1.85:1",
    "cinema": "2.39:1",
    "photo": "3:2"
}

def parse_aspect_dimensions(aspect_ratio="1:1", base_pixel_budget=1048576):
    rw, rh = 1.0, 1.0
    clean_ratio = str(aspect_ratio).strip().lower() if aspect_ratio else "1:1"
    clean_ratio = NAMED_RATIO_ALIASES.get(clean_ratio, clean_ratio)

    if clean_ratio in CANONICAL_RATIOS:
        ratio = CANONICAL_RATIOS[clean_ratio]
    elif ":" in clean_ratio:
        try:
            parts = [float(p.strip()) for p in clean_ratio.split(":") if p.strip()]
            if len(parts) == 2 and parts[0] > 0 and parts[1] > 0:
                rw, rh = parts[0], parts[1]
                ratio = rw / rh
            else:
                ratio = 1.0
        except Exception:
            ratio = 1.0
    else:
        try:
            ratio = float(clean_ratio)
        except Exception:
            ratio = 1.0

    w = int(round((base_pixel_budget * ratio) ** 0.5))
    h = int(round((base_pixel_budget / ratio) ** 0.5))

    w = max(64, (w // 64) * 64)
    h = max(64, (h // 64) * 64)
    return w, h

# ==============================================================================
# 3. DECK & THEME CATALOG ENGINE
# ==============================================================================

_GLOBAL_CARD_INDEX = None
_CATFISH_CARD_INDEX = None

def _is_catfishin_deck(filepath, deck_data):
    filename = os.path.basename(filepath).lower()
    if filename.startswith("catfish_"):
        return True
    deck_id = str(deck_data.get("deck_id") or deck_data.get("id") or "").strip().lower()
    if deck_id.startswith("catfish_"):
        return True
    scopes = deck_data.get("target_scopes")
    if isinstance(scopes, list):
        norm_scopes = {str(s).strip().lower() for s in scopes if s}
        if "catfish" in norm_scopes and "lip_service" not in norm_scopes:
            return True
    return False

def get_wildcard_decks():
    decks = []
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    stock_dir = os.path.join(base_dir, "data", "decks")

    if not os.path.exists(stock_dir):
        return decks

    seen_ids = set()
    for filepath in sorted(glob.glob(os.path.join(stock_dir, "*.json"))):
        filename = os.path.basename(filepath).lower()
        if filename == "expression_matrix.json" or filename.startswith("catfish_"):
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                deck_data = json.load(f)
                if not isinstance(deck_data, dict):
                    continue
                if "matrix_id" in deck_data and not deck_data.get("deck_id"):
                    continue
                if _is_catfishin_deck(filepath, deck_data):
                    continue
                deck_id = deck_data.get("deck_id") or deck_data.get("id") or deck_data.get("name")
                if deck_id and deck_id not in seen_ids:
                    deck_data["deck_id"] = deck_id
                    decks.append(deck_data)
                    seen_ids.add(deck_id)
        except Exception as e:
            print(f"[SSG Prompt Core Error] Failed reading macro deck {filepath}: {e}")

    return decks

def get_catfishin_decks():
    decks = []
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    catfish_dir = os.path.join(base_dir, "data", "decks")

    if not os.path.exists(catfish_dir):
        return decks

    seen_ids = set()
    for filepath in sorted(glob.glob(os.path.join(catfish_dir, "*.json"))):
        filename = os.path.basename(filepath).lower()
        if filename == "expression_matrix.json":
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                deck_data = json.load(f)
                if not isinstance(deck_data, dict):
                    continue
                if "matrix_id" in deck_data and not deck_data.get("deck_id"):
                    continue
                if not _is_catfishin_deck(filepath, deck_data):
                    continue
                deck_id = deck_data.get("deck_id") or deck_data.get("id") or deck_data.get("name")
                if deck_id and deck_id not in seen_ids:
                    deck_data["deck_id"] = deck_id
                    decks.append(deck_data)
                    seen_ids.add(deck_id)
        except Exception as e:
            print(f"[SSG Prompt Core Error] Failed reading Catfishin' deck {filepath}: {e}")

    return decks

def get_card_index(force_reload=False):
    global _GLOBAL_CARD_INDEX
    if _GLOBAL_CARD_INDEX is not None and not force_reload:
        return _GLOBAL_CARD_INDEX

    index = {}
    for deck in get_wildcard_decks():
        deck_id = deck.get("deck_id", "")
        for sec in deck.get("sections", []):
            sec_id = sec.get("section_id", "")
            for card in sec.get("cards", []):
                cid = card.get("card_id")
                if cid:
                    card_copy = dict(card)
                    card_copy["_parent_deck"] = deck_id
                    card_copy["_parent_section"] = sec_id
                    index[cid] = card_copy

    _GLOBAL_CARD_INDEX = index
    return _GLOBAL_CARD_INDEX

def get_catfish_card_index(force_reload=False):
    global _CATFISH_CARD_INDEX
    if _CATFISH_CARD_INDEX is not None and not force_reload:
        return _CATFISH_CARD_INDEX

    index = {}
    for deck in get_catfishin_decks():
        deck_id = deck.get("deck_id", "")
        for sec in deck.get("sections", []):
            sec_id = sec.get("section_id", "")
            for card in sec.get("cards", []):
                cid = card.get("card_id")
                if cid:
                    card_copy = dict(card)
                    card_copy["_parent_deck"] = deck_id
                    card_copy["_parent_section"] = sec_id
                    index[cid] = card_copy
        for station in deck.get("stations", []):
            st_id = station.get("station_id", "")
            for card in station.get("cards", []):
                cid = card.get("card_id")
                if cid:
                    card_copy = dict(card)
                    card_copy["_parent_deck"] = deck_id
                    card_copy["_parent_section"] = st_id
                    index[cid] = card_copy
            for style in station.get("styles", []):
                sid = style.get("style_id")
                if sid:
                    style_copy = dict(style)
                    style_copy["_parent_deck"] = deck_id
                    style_copy["_parent_section"] = st_id
                    index[sid] = style_copy

    _CATFISH_CARD_INDEX = index
    return _CATFISH_CARD_INDEX

def get_expression_matrix():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    matrix_path = os.path.join(base_dir, "data", "decks", "expression_matrix.json")

    if not os.path.exists(matrix_path):
        return {"matrix_id": "expression_matrix_fallback", "mappings": {}}

    try:
        with open(matrix_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[SSG Prompt Core Error] Failed reading expression matrix {matrix_path}: {e}")
        return {"matrix_id": "expression_matrix_error", "mappings": {}}

def resolve_target_dialect(dialect_or_family="STANDARD") -> str:
    """
    Standardizes any incoming dialect name, family key, or raw string into
    the canonical SSOT dialect key:
      - 'natural_prose'
      - 'danbooru_tags'
      - 'score_syntax'
      - 'comma_tags'
      - 'hybrid_prose_tags'
    Queries ssg_model_matrix dynamically to eliminate hardcoded model lists.
    """
    if not dialect_or_family:
        return "natural_prose"

    clean_str = str(dialect_or_family).lower().strip()

    # Direct canonical dialect matches
    if clean_str in ("natural_prose", "danbooru_tags", "score_syntax", "comma_tags", "hybrid_prose_tags"):
        return clean_str

    # Query SSOT model matrix dynamically if a family key or alias was passed
    try:
        from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
        if clean_str in SSG_MODEL_MATRIX:
            return str(get_model_family_spec(clean_str).prompt_dialect or "natural_prose").lower()
        
        # Check against display names
        for f_key, spec in SSG_MODEL_MATRIX.items():
            if clean_str in (f_key.lower(), spec.display_name.lower()):
                return str(spec.prompt_dialect or "natural_prose").lower()
    except Exception:
        pass

    # Generic alias fallbacks
    if any(k in clean_str for k in ("booru", "danbooru", "illustrious", "noob")):
        return "danbooru_tags"
    if any(k in clean_str for k in ("score", "pony")):
        return "score_syntax"
    if any(k in clean_str for k in ("tag", "comma", "sd15", "sd2")):
        return "comma_tags"
    if "hybrid" in clean_str:
        return "hybrid_prose_tags"

    return "natural_prose"

def is_booru_dialect(dialect="STANDARD") -> bool:
    canonical = resolve_target_dialect(dialect)
    return canonical in ("danbooru_tags", "score_syntax")


def is_pony_dialect(dialect="STANDARD") -> bool:
    canonical = resolve_target_dialect(dialect)
    return canonical == "score_syntax"


def uses_compact_booru_fields(dialect="STANDARD") -> bool:
    """
    Returns True for dialects that should pull compact 'booru' / 'scene_booru'
    fields from V2 theme decks (danbooru_tags, score_syntax, hybrid_prose_tags)
    to respect CLIP 77-token chunk budgets without forcing Pony score syntax
    or anime-only defaults on SDXL/hybrid families.
    """
    canonical = resolve_target_dialect(dialect)
    return canonical in ("danbooru_tags", "score_syntax", "hybrid_prose_tags")


def extract_theme_entry_text(entry, dialect="STANDARD") -> str:
    """
    Extracts dual-dialect text from theme JSON items or role entries.
    Routes CLIP-tag and hybrid SDXL families (BOORU/ILLUSTRIOUS/NOOBAI/PONY/ANIME/
    hybrid_prose_tags) to 'booru' (falling back to 'danbooru'/'tags'), and
    DiT/natural families to 'prose' (falling back to 'natural').
    """
    if entry is None:
        return ""
    if isinstance(entry, str):
        return entry.strip()
    if not isinstance(entry, dict):
        return str(entry).strip()

    if uses_compact_booru_fields(dialect):
        order = ("booru", "danbooru", "tags", "prompt", "prose", "natural")
    else:
        order = ("prose", "natural", "prompt", "booru", "danbooru", "tags")

    for k in order:
        val = entry.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()

    if isinstance(entry.get("tokens"), dict):
        return extract_card_token(entry, dialect=dialect)

    return ""


def format_pony_tags(text, prepend_baseline=None) -> str:
    """
    Converts a booru tag string to Pony underscore formatting:
    - Replaces internal spaces inside multi-word descriptive tags with underscores
    - Preserves standard score_*, source_*, rating_* headers
    - Optionally prepends Pony quality/score baseline tags without duplication
    """
    raw_parts = []
    if prepend_baseline:
        if isinstance(prepend_baseline, str):
            raw_parts.extend([p.strip() for p in prepend_baseline.split(",") if p.strip()])
        elif isinstance(prepend_baseline, (list, tuple)):
            for item in prepend_baseline:
                if isinstance(item, str) and item.strip():
                    raw_parts.extend([p.strip() for p in item.split(",") if p.strip()])

    if isinstance(text, str) and text.strip():
        raw_parts.extend([p.strip() for p in text.split(",") if p.strip()])

    seen = set()
    formatted = []
    for tag in raw_parts:
        clean = re.sub(r"\s+", " ", tag).strip()
        if not clean:
            continue
        low = clean.lower()
        if low.startswith(("score_", "source_", "rating_")):
            out_tag = clean
        else:
            m = re.match(r"^(\(+)([^:()]+)(:[0-9.]+)?(\)+)$", clean)
            if m:
                inner = re.sub(r"\s+", "_", m.group(2).strip())
                out_tag = f"{m.group(1)}{inner}{m.group(3) or ''}{m.group(4)}"
            else:
                out_tag = re.sub(r"\s+", "_", clean)
        norm_key = out_tag.lower()
        if norm_key not in seen:
            seen.add(norm_key)
            formatted.append(out_tag)

    return ", ".join(formatted)


def estimate_clip_tokens(text: str) -> int:
    """
    Estimates CLIP BPE token count for comma-separated booru/Pony prompts.
    Matches the frontend SSGTokenHealthMeter tag estimation model.
    """
    if not text or not isinstance(text, str):
        return 0
    clean = text.strip()
    if not clean:
        return 0
    raw_tags = [t.strip() for t in clean.split(",") if t.strip()]
    total = 0
    for tag in raw_tags:
        words = [w for w in re.split(r"[\s_]+", tag) if w]
        total += max(1, int((len(words) * 1.25) + 0.999)) + 1
    return total


def enforce_clip_regional_token_budget(
    identity_parts=None,
    pose_parts=None,
    wardrobe_parts=None,
    prop_parts=None,
    extra_parts=None,
    max_tokens=72,
    remove_weights=False,
    is_pony=False,
) -> str:
    """
    Assembles a regional box prompt in priority order (Identity + Pose protected;
    Prop dropped first, then trailing extra/wardrobe tags trimmed) so CLIP never
    truncates the subject anchor or pose beyond the 70-75 token chunk boundary.
    """
    def _split_clean(items):
        out = []
        for it in (items or []):
            if not it or not isinstance(it, str):
                continue
            for seg in it.split(","):
                s = seg.strip()
                if not s or s.lower().startswith("vcard_"):
                    continue
                if remove_weights:
                    s = strip_attention_weights(s)
                if s:
                    out.append(s)
        return out

    id_tags = _split_clean(identity_parts)
    pose_tags = _split_clean(pose_parts)
    wardrobe_tags = _split_clean(wardrobe_parts)
    prop_tags = _split_clean(prop_parts)
    extra_tags = _split_clean(extra_parts)

    def _assemble(i_t, p_t, w_t, pr_t, ex_t):
        combined = sanitize_prompt_tokens(
            [", ".join(i_t + p_t + w_t + pr_t + ex_t)],
            remove_weights=remove_weights,
        )
        return format_pony_tags(combined) if is_pony else combined

    candidate = _assemble(id_tags, pose_tags, wardrobe_tags, prop_tags, extra_tags)
    if estimate_clip_tokens(candidate) <= max_tokens:
        return candidate

    prop_tags = []
    candidate = _assemble(id_tags, pose_tags, wardrobe_tags, prop_tags, extra_tags)
    if estimate_clip_tokens(candidate) <= max_tokens:
        return candidate

    while extra_tags and estimate_clip_tokens(candidate) > max_tokens:
        extra_tags.pop()
        candidate = _assemble(id_tags, pose_tags, wardrobe_tags, prop_tags, extra_tags)
    if estimate_clip_tokens(candidate) <= max_tokens:
        return candidate

    while wardrobe_tags and estimate_clip_tokens(candidate) > max_tokens:
        wardrobe_tags.pop()
        candidate = _assemble(id_tags, pose_tags, wardrobe_tags, prop_tags, extra_tags)

    return candidate


def extract_card_token(card_dict, dialect="STANDARD"):
    """
    Extracts the optimal token string from a card definition based on the
    target architecture dialect, dynamically resolved via the model matrix.
    Supports dual-dialect keys ('booru', 'prose') plus legacy deck fallbacks.
    """
    if not card_dict or not isinstance(card_dict, dict):
        return ""
    tok_obj = card_dict.get("tokens", {})
    if isinstance(tok_obj, str):
        return tok_obj.strip()
    if isinstance(tok_obj, dict):
        canonical_dialect = resolve_target_dialect(dialect)

        if canonical_dialect == "danbooru_tags":
            for k in ("booru", "danbooru", "tags", "comma_tags", "prose", "natural"):
                if k in tok_obj and tok_obj[k]:
                    return str(tok_obj[k]).strip()

        elif canonical_dialect == "score_syntax":
            for k in ("booru", "score", "score_syntax", "danbooru", "tags", "prose", "natural"):
                if k in tok_obj and tok_obj[k]:
                    return str(tok_obj[k]).strip()

        elif canonical_dialect == "comma_tags":
            for k in ("prose", "comma_tags", "natural", "booru", "tags", "danbooru"):
                if k in tok_obj and tok_obj[k]:
                    return str(tok_obj[k]).strip()

        else:
            for k in ("prose", "natural", "natural_prose", "booru", "tags"):
                if k in tok_obj and tok_obj[k]:
                    return str(tok_obj[k]).strip()

        for v in tok_obj.values():
            if v and isinstance(v, str) and v.strip():
                return v.strip()

    return ""

def is_micro_chip(card_id):
    if not card_id:
        return False
    c_index = get_catfish_card_index()
    return card_id in c_index

def _is_comfyui_root(path: str) -> bool:
    if not path:
        return False
    try:
        return (
            os.path.isfile(os.path.join(path, "main.py"))
            and os.path.isdir(os.path.join(path, "comfy"))
        )
    except OSError:
        return False


def _find_comfyui_root_upward(start_path: str, max_levels=None, check_comfy_subdir: bool = False):
    if not start_path:
        return None
    try:
        cur = os.path.abspath(start_path)
        if os.path.isfile(cur):
            cur = os.path.dirname(cur)
    except OSError:
        return None

    levels = 0
    while cur:
        if _is_comfyui_root(cur):
            return cur
        if check_comfy_subdir:
            nested = os.path.join(cur, "ComfyUI")
            if _is_comfyui_root(nested):
                return nested
        if max_levels is not None and levels >= max_levels:
            break
        parent = os.path.dirname(cur)
        if not parent or parent == cur:
            break
        cur = parent
        levels += 1
    return None


def get_user_ssg_dir() -> str:
    """
    Single-source-of-truth portable resolver for ComfyUI's live `<ComfyUI>/user/ssg_suite`
    directory. Works across standard ComfyUI, ComfyUI Portable (`python_embeded`),
    Stability Matrix, Linux/macOS, `--user-directory` overrides, symlinked/junctioned
    `custom_nodes`, and standalone CLI/test runs without creating directories on disk.
    """
    user_dir = None

    # Tier 1: ComfyUI folder_paths API (authoritative inside ComfyUI)
    try:
        import folder_paths as _fp

        get_user_fn = getattr(_fp, "get_user_directory", None)
        if callable(get_user_fn):
            cand = get_user_fn()
            if cand and str(cand).strip():
                user_dir = str(cand).strip()

        if not user_dir:
            attr_user = getattr(_fp, "user_directory", None)
            if attr_user and str(attr_user).strip():
                user_dir = str(attr_user).strip()

        if not user_dir:
            base_path = getattr(_fp, "base_path", None)
            if base_path and str(base_path).strip() and os.path.isdir(str(base_path).strip()):
                user_dir = os.path.join(str(base_path).strip(), "user")
    except Exception:
        user_dir = None

    # Tier 2: Active Python environment walk (sys.executable & sys.prefix)
    if not user_dir:
        env_starts = []
        for raw_p in (
            getattr(sys, "executable", None),
            getattr(sys, "prefix", None),
        ):
            if not raw_p:
                continue
            for resolved in (os.path.realpath(raw_p), os.path.abspath(raw_p)):
                if resolved and resolved not in env_starts:
                    env_starts.append(resolved)
        for start in env_starts:
            root = _find_comfyui_root_upward(start, max_levels=5, check_comfy_subdir=True)
            if root:
                user_dir = os.path.join(root, "user")
                break

    # Tier 3: Module path walk (__file__)
    if not user_dir:
        file_starts = []
        for resolved in (os.path.abspath(__file__), os.path.realpath(__file__)):
            if resolved and resolved not in file_starts:
                file_starts.append(resolved)
        for start in file_starts:
            root = _find_comfyui_root_upward(start, max_levels=None, check_comfy_subdir=False)
            if root:
                user_dir = os.path.join(root, "user")
                break

    # Tier 4: Current working directory walk (os.getcwd())
    if not user_dir:
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = None
        if cwd:
            root = _find_comfyui_root_upward(cwd, max_levels=None, check_comfy_subdir=False)
            if root:
                user_dir = os.path.join(root, "user")

    # Tier 5: Non-polluting temp fallback for isolated tests outside any ComfyUI tree
    if not user_dir:
        return os.path.join(tempfile.gettempdir(), "ssg_suite_standalone")

    return os.path.join(os.path.abspath(user_dir), "ssg_suite")


def get_theme_packs():
    themes = {}
    raw_entries = []
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    stock_theme_dir = os.path.join(base_dir, "data", "themes")

    if os.path.exists(stock_theme_dir):
        for filepath in sorted(glob.glob(os.path.join(stock_theme_dir, "*.json"))):
            try:
                theme_key = os.path.splitext(os.path.basename(filepath))[0].lower()
                if theme_key.startswith("prototype_"):
                    continue
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    data["theme_id"] = data.get("theme_id") or theme_key

                    raw_sv = data.get("schema_version")
                    if isinstance(raw_sv, bool):
                        schema_ver = 0
                    else:
                        try:
                            schema_ver = int(raw_sv)
                        except (TypeError, ValueError):
                            schema_ver = 0
                    if schema_ver != 2:
                        continue
                    data["schema_version"] = 2

                    rating = str(data.get("rating", "")).upper()
                    is_nsfw_bool = bool(
                        data.get("is_nsfw", False) or
                        data.get("nsfw", False) or
                        rating in ("NSFW", "EXPLICIT", "18+")
                    )
                    data["_is_nsfw"] = is_nsfw_bool
                    raw_entries.append((theme_key, data))
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed reading theme {filepath}: {e}")

    raw_entries.sort(key=lambda pair: pair[0])
    seen_theme_ids = set()
    for theme_key, data in raw_entries:
        tid = str(data.get("theme_id") or theme_key).strip()
        tid_key = tid.lower()
        if tid_key in seen_theme_ids:
            continue
        seen_theme_ids.add(tid_key)
        themes[tid_key] = data

    return list(themes.values())


def get_benchmark_packs():
    benchmarks = {}
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    bench_dir = os.path.join(base_dir, "data", "benchmarks")

    if os.path.exists(bench_dir):
        for filepath in sorted(glob.glob(os.path.join(bench_dir, "*.json"))):
            try:
                bench_key = os.path.splitext(os.path.basename(filepath))[0].lower()
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    data["theme_id"] = data.get("theme_id") or bench_key
                    data["is_benchmark"] = True

                    rating = str(data.get("rating", "")).upper()
                    is_nsfw_bool = bool(
                        data.get("is_nsfw", False) or
                        data.get("nsfw", False) or
                        rating in ("NSFW", "EXPLICIT", "18+")
                    )
                    data["_is_nsfw"] = is_nsfw_bool
                    benchmarks[bench_key] = data
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed reading benchmark {filepath}: {e}")

    return list(benchmarks.values())

def get_theme_catalog():
    packs = get_theme_packs()
    return {p["theme_id"]: p for p in packs if "theme_id" in p}

# ==============================================================================
# 4. SAFE CLIP TEXT ENCODING
# ==============================================================================

def encode_text_safe(clip, text=""):
    clean_text = str(text).strip() if text else ""

    def _encode_tokens(tokens):
        if hasattr(clip, "encode_from_tokens_scheduled"):
            return clip.encode_from_tokens_scheduled(tokens)
        try:
            output = clip.encode_from_tokens(tokens, return_pooled=True, return_dict=True)
            if isinstance(output, dict):
                output_dict = dict(output)
                cond = output_dict.pop("cond")
                return [[cond, output_dict]]
            cond, pooled = output
            return [[cond, {"pooled_output": pooled}]]
        except TypeError:
            cond, pooled = clip.encode_from_tokens(tokens, return_pooled=True)
            return [[cond, {"pooled_output": pooled}]]

    try:
        tokens = clip.tokenize(clean_text)
        return _encode_tokens(tokens)
    except Exception as e:
        print(f"[SSG Prompt Core Warning] CLIP encode failed on text '{clean_text[:40]}...': {e}")
        try:
            tokens = clip.tokenize("")
            return _encode_tokens(tokens)
        except Exception as e2:
            print(
                f"[SSG Prompt Core Error] CLIP empty-string fallback also failed ({e2}); "
                "returning zero fallback conditioning tensor."
            )
            return [[torch.zeros((1, 1, 768), dtype=torch.float32), {}]]

# ==============================================================================
# 4B. GLOBAL PERSISTENT MODULE DEFAULTS (user/ssg_suite/telemetry/module_defaults.json)
# ==============================================================================

_MODULE_DEFAULTS_LOCK = threading.RLock()
_module_defaults_routes_registered = False

def _get_module_defaults_paths():
    user_ssg_dir = get_user_ssg_dir()
    telemetry_dir = os.path.join(user_ssg_dir, "telemetry")
    return telemetry_dir, os.path.join(telemetry_dir, "module_defaults.json")

def _deep_merge_defaults(target: dict, patch: dict) -> dict:
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(target.get(k), dict):
            _deep_merge_defaults(target[k], v)
        else:
            target[k] = v
    return target

def _read_all_module_defaults() -> dict:
    _, defaults_file = _get_module_defaults_paths()
    try:
        if os.path.isfile(defaults_file):
            with open(defaults_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Prompt Core Warning] Failed reading module_defaults.json: {e}")
    return {}

def _write_all_module_defaults(data: dict) -> bool:
    telemetry_dir, defaults_file = _get_module_defaults_paths()
    try:
        os.makedirs(telemetry_dir, exist_ok=True)
        tmp_path = f"{defaults_file}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, defaults_file)
        return True
    except Exception as e:
        print(f"[SSG Prompt Core Warning] Failed writing module_defaults.json: {e}")
        return False

def load_module_defaults(module_key=None) -> dict:
    with _MODULE_DEFAULTS_LOCK:
        data = _read_all_module_defaults()
        if module_key is None or str(module_key).strip() == "":
            return data
        clean_key = str(module_key).strip()
        entry = data.get(clean_key, {})
        return dict(entry) if isinstance(entry, dict) else {}

def save_module_defaults(module_key: str, fields: dict) -> dict:
    clean_key = str(module_key or "").strip()
    if not clean_key or not isinstance(fields, dict):
        return {}
    with _MODULE_DEFAULTS_LOCK:
        data = _read_all_module_defaults()
        existing = data.get(clean_key, {})
        if not isinstance(existing, dict):
            existing = {}
        _deep_merge_defaults(existing, fields)
        data[clean_key] = existing
        _write_all_module_defaults(data)
        return dict(existing)

def clear_module_defaults(module_key=None) -> bool:
    _, defaults_file = _get_module_defaults_paths()
    with _MODULE_DEFAULTS_LOCK:
        data = _read_all_module_defaults()
        if module_key is None or str(module_key).strip() == "":
            if not data and not os.path.isfile(defaults_file):
                return True
            return _write_all_module_defaults({})
        clean_key = str(module_key).strip()
        if clean_key in data:
            del data[clean_key]
            return _write_all_module_defaults(data)
        return True

_MODEL_PAIRINGS_LOCK = threading.RLock()

_OMNIBUS_PAIRING_KEYS = (
    "clip_name1",
    "clip_name2",
    "clip_name3",
    "vae_name",
    "audio_vae_name",
)

def _get_model_pairings_path() -> str:
    return os.path.join(get_user_ssg_dir(), "telemetry", "model_pairings.json")

def _read_model_pairings_raw() -> dict:
    pairings_path = _get_model_pairings_path()
    try:
        if os.path.isfile(pairings_path):
            with open(pairings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"[SSG Prompt Core Warning] Failed reading model_pairings.json: {e}")
    return {}

def _clear_model_pairings_file() -> bool:
    pairings_path = _get_model_pairings_path()
    with _MODEL_PAIRINGS_LOCK:
        try:
            if not os.path.isfile(pairings_path):
                return True
            telemetry_dir = os.path.dirname(pairings_path)
            os.makedirs(telemetry_dir, exist_ok=True)
            tmp_path = f"{pairings_path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2)
            os.replace(tmp_path, pairings_path)
            return True
        except Exception as e:
            print(f"[SSG Prompt Core Warning] Failed clearing model_pairings.json: {e}")
            return False

def get_saved_overrides_payload() -> dict:
    """
    Returns a strictly filtered, read-only view of user default overrides from:
      - ComfyUI/user/ssg_suite/telemetry/model_pairings.json
      - ComfyUI/user/ssg_suite/telemetry/module_defaults.json
    Never reads or exposes LoRA caches, DNA slots, saved stacks, telemetry logs,
    or internal state flags (including BRB unlock state).
    """
    with _MODEL_PAIRINGS_LOCK:
        raw_pairings = _read_model_pairings_raw()

    model_pairings = {}
    sampler_memory = {}
    regional_sampler_memory = {}
    catfishin_memory = {}

    for model_key in sorted(raw_pairings.keys(), key=lambda s: str(s).lower()):
        rec = raw_pairings.get(model_key)
        if not isinstance(rec, dict):
            continue

        omnibus_fields = {}
        for k in _OMNIBUS_PAIRING_KEYS:
            val = rec.get(k)
            if val is not None and str(val).strip() not in ("", "None"):
                omnibus_fields[k] = val
        if omnibus_fields:
            model_pairings[str(model_key)] = omnibus_fields

        sm = rec.get("sampler_memory")
        if isinstance(sm, dict) and sm:
            clean_sm = {
                str(k): v for k, v in sm.items()
                if str(k) != "timestamp" and v is not None
            }
            if clean_sm:
                sampler_memory[str(model_key)] = clean_sm

        rsm = rec.get("regional_sampler_memory")
        if isinstance(rsm, dict) and rsm:
            clean_rsm = {
                str(k): v for k, v in rsm.items()
                if str(k) != "timestamp" and v is not None
            }
            if clean_rsm:
                regional_sampler_memory[str(model_key)] = clean_rsm

        cm = rec.get("catfishin_memory")
        if isinstance(cm, dict) and cm:
            clean_cm = {
                str(k): v for k, v in cm.items()
                if str(k) != "timestamp" and v is not None
            }
            if clean_cm:
                catfishin_memory[str(model_key)] = clean_cm

    raw_module_defaults = load_module_defaults(None)
    module_defaults = {}
    if isinstance(raw_module_defaults, dict):
        for mod_key in sorted(raw_module_defaults.keys(), key=lambda s: str(s).lower()):
            entry = raw_module_defaults.get(mod_key)
            if isinstance(entry, dict) and entry:
                clean_entry = {
                    str(k): v for k, v in entry.items()
                    if not str(k).startswith("_") and str(k) != "timestamp"
                }
                if clean_entry:
                    module_defaults[str(mod_key)] = clean_entry

    total_entries = (
        len(model_pairings)
        + len(sampler_memory)
        + len(regional_sampler_memory)
        + len(catfishin_memory)
        + len(module_defaults)
    )
    return {
        "status": "success",
        "total_entries": total_entries,
        "model_pairings": model_pairings,
        "sampler_memory": sampler_memory,
        "regional_sampler_memory": regional_sampler_memory,
        "catfishin_memory": catfishin_memory,
        "module_defaults": module_defaults,
    }

def reset_all_saved_overrides() -> dict:
    """
    Wipes ONLY user default overrides (`model_pairings.json` and
    `module_defaults.json`) to restore factory Model/NetHub Matrix defaults.
    Never touches LoRA caches, character DNA, saved preset banks, telemetry
    benchmarks, or BRB state flags.
    """
    ok_pairings = _clear_model_pairings_file()
    ok_defaults = clear_module_defaults(None)
    try:
        for mod_name, mod_obj in list(sys.modules.items()):
            if mod_obj is None:
                continue
            if mod_name.endswith("ssg_mobile_routes") and hasattr(mod_obj, "_BOOTSTRAP_CACHE_STATE"):
                cache = getattr(mod_obj, "_BOOTSTRAP_CACHE_STATE", None)
                if isinstance(cache, dict):
                    cache["payload"] = None
                    cache["ts"] = 0.0
    except Exception:
        pass
    return {
        "success": bool(ok_pairings and ok_defaults),
        "cleared": ["model_pairings.json", "module_defaults.json"],
    }

def register_module_defaults_api_routes():
    global _module_defaults_routes_registered
    if _module_defaults_routes_registered:
        return
    try:
        server_inst = getattr(PromptServer, "instance", None)
        app_obj = getattr(server_inst, "app", None)
        router = getattr(app_obj, "router", None)
        if router is None:
            return

        async def _handle_get_module_defaults(request):
            try:
                module_key = request.query.get("module", "").strip()
                payload = load_module_defaults(module_key if module_key else None)
                return web.json_response(payload)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed reading module defaults: {e}")
                return web.json_response({}, status=500)

        async def _handle_save_module_defaults(request):
            try:
                body = await request.json()
                module_key = str(body.get("module", "")).strip()
                fields = body.get("defaults")
                if not isinstance(fields, dict):
                    fields = body.get("fields")
                if not module_key or not isinstance(fields, dict):
                    return web.json_response({"success": False, "error": "Invalid module or defaults payload"}, status=400)
                merged = save_module_defaults(module_key, fields)
                return web.json_response({"success": True, "module": module_key, "defaults": merged})
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed saving module defaults: {e}")
                return web.json_response({"success": False, "error": str(e)}, status=500)

        async def _handle_clear_module_defaults(request):
            try:
                body = {}
                try:
                    body = await request.json()
                except Exception:
                    body = {}
                module_key = str((body or {}).get("module", "")).strip() or None
                clear_module_defaults(module_key)
                return web.json_response({"success": True})
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed clearing module defaults: {e}")
                return web.json_response({"success": False, "error": str(e)}, status=500)

        async def _handle_get_saved_overrides(request):
            try:
                return web.json_response(get_saved_overrides_payload())
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed reading saved overrides: {e}")
                return web.json_response({"status": "error", "error": str(e)}, status=500)

        async def _handle_reset_saved_overrides(request):
            try:
                result = reset_all_saved_overrides()
                return web.json_response(result)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed resetting saved overrides: {e}")
                return web.json_response({"success": False, "error": str(e)}, status=500)

        router.add_get("/ssg/telemetry/module_defaults", _handle_get_module_defaults)
        router.add_post("/ssg/telemetry/module_defaults/save", _handle_save_module_defaults)
        router.add_post("/ssg/telemetry/module_defaults/clear", _handle_clear_module_defaults)
        router.add_get("/ssg/telemetry/saved_overrides", _handle_get_saved_overrides)
        router.add_post("/ssg/telemetry/saved_overrides/reset", _handle_reset_saved_overrides)
        router.add_post("/ssg/telemetry/master_reset", _handle_reset_saved_overrides)
        _module_defaults_routes_registered = True
    except Exception as e:
        print(f"[SSG Prompt Core Warning] Could not bind module defaults API routes: {e}")

_prompt_scrub_handler_registered = False

def register_backend_bus_prompt_scrub_handler():
    global _prompt_scrub_handler_registered
    if _prompt_scrub_handler_registered:
        return
    try:
        server_inst = getattr(PromptServer, "instance", None)
        add_handler = getattr(server_inst, "add_on_prompt_handler", None)
        if callable(add_handler):
            def _on_prompt_scrub(json_data):
                try:
                    scrub_stale_backend_bus_on_prompt_start(json_data)
                except Exception as e:
                    print(f"[SSG Bus Warning] Prompt-start bus scrub fault: {e}")
                return json_data
            add_handler(_on_prompt_scrub)
            _prompt_scrub_handler_registered = True
    except Exception as e:
        print(f"[SSG Bus Warning] Could not register prompt-start bus scrub handler: {e}")

register_module_defaults_api_routes()
register_backend_bus_prompt_scrub_handler()

# ==============================================================================
# 5. ROUTE REGISTRATION & REGIONAL GEOMETRY (PAINTER'S ALGORITHM)
# ==============================================================================

_api_routes_registered = False

def register_wildcard_api_routes():
    global _api_routes_registered
    register_module_defaults_api_routes()
    register_backend_bus_prompt_scrub_handler()
    if _api_routes_registered:
        return

    try:
        routes = PromptServer.instance.routes

        @routes.get("/ssg/wildcards/list")
        async def ssg_wildcards_list(request):
            try:
                decks = get_wildcard_decks()
                return web.json_response(decks)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed to serve macro decks: {e}")
                return web.json_response([], status=500)

        @routes.get("/ssg/catfishin/list")
        async def ssg_catfishin_list(request):
            try:
                decks = get_catfishin_decks()
                return web.json_response(decks)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed to serve Catfishin' decks: {e}")
                return web.json_response([], status=500)

        @routes.get("/ssg/matrices/expression")
        async def ssg_matrices_expression(request):
            try:
                matrix = get_expression_matrix()
                return web.json_response(matrix)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed to serve expression matrix: {e}")
                return web.json_response({}, status=500)

        @routes.get("/ssg/themes/list")
        async def ssg_themes_list(request):
            try:
                themes = get_theme_packs()
                return web.json_response(themes)
            except Exception as e:
                print(f"[SSG Prompt Core Error] Failed to serve themes: {e}")
                return web.json_response([], status=500)

        _api_routes_registered = True
    except Exception as e:
        print(f"[SSG Prompt Core Warning] Could not bind prompt core API routes: {e}")

_PLANE_FOOTPRINT_SPECS = {
    "FG": {"half_w": 0.22, "height": 0.82, "rx": 0.22, "ry": 0.40},
    "MG": {"half_w": 0.18, "height": 0.74, "rx": 0.18, "ry": 0.35},
    "BG": {"half_w": 0.15, "height": 0.66, "rx": 0.15, "ry": 0.30},
}


def migrate_box_to_anchor_xy(box_or_coords):
    """Resolve normalized [cx, cy] chest-center pin (0.05..0.95) from box dict or legacy [x1, y1, x2, y2]."""
    if isinstance(box_or_coords, dict):
        raw_anchor = box_or_coords.get("anchor_xy")
        if isinstance(raw_anchor, (list, tuple)) and len(raw_anchor) >= 2:
            try:
                cx, cy = float(raw_anchor[0]), float(raw_anchor[1])
                if cx == cx and cy == cy:
                    return [round(max(0.05, min(0.95, cx)), 4), round(max(0.05, min(0.95, cy)), 4)]
            except Exception:
                pass
        coords = box_or_coords.get("coords")
    else:
        coords = box_or_coords

    if isinstance(coords, (list, tuple)) and len(coords) >= 4:
        try:
            x1, y1, x2, y2 = [float(v) for v in coords[:4]]
            x1, x2 = min(x1, x2), max(x1, x2)
            y1, y2 = min(y1, y2), max(y1, y2)
            cx = round(max(0.05, min(0.95, (x1 + x2) / 2.0)), 4)
            cy = round(max(0.05, min(0.95, y1 + (y2 - y1) * 0.32)), 4)
            return [cx, cy]
        except Exception:
            pass
    return [0.5, 0.38]


def derive_footprint_from_anchor_xy(anchor_xy, plane="FG", stature_scale=1.0):
    """Derive soft internal [x1, y1, x2, y2] spatial footprint around chest-center pin (cx, cy)."""
    cx, cy = migrate_box_to_anchor_xy({"anchor_xy": anchor_xy} if isinstance(anchor_xy, (list, tuple)) else anchor_xy)
    p_key = str(plane or "FG").upper().strip()
    spec = _PLANE_FOOTPRINT_SPECS.get(p_key, _PLANE_FOOTPRINT_SPECS["FG"])
    try:
        scale = max(0.75, min(1.35, float(stature_scale or 1.0)))
    except Exception:
        scale = 1.0
    half_w = spec["half_w"] * scale
    full_h = spec["height"] * scale
    x1 = max(0.0, min(0.95, cx - half_w))
    x2 = max(x1 + 0.05, min(1.0, cx + half_w))
    y1 = max(0.0, min(0.95, cy - full_h * 0.32))
    y2 = max(y1 + 0.05, min(1.0, cy + full_h * 0.68))
    return [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)]


def create_radial_anchor_mask(
    cx,
    cy,
    width=1024,
    height=1024,
    plane="FG",
    stature_scale=1.0,
    coords=None,
    feather=24,
    inverted=False,
):
    """Pure-PyTorch smooth elliptical/radial feathered mask [1, H, W] centered on chest pin (cx, cy)."""
    h = max(8, int(height))
    w = max(8, int(width))
    cx = max(0.05, min(0.95, float(cx)))
    cy = max(0.05, min(0.95, float(cy)))
    p_key = str(plane or "FG").upper().strip()
    spec = _PLANE_FOOTPRINT_SPECS.get(p_key, _PLANE_FOOTPRINT_SPECS["FG"])
    try:
        scale = max(0.75, min(1.35, float(stature_scale or 1.0)))
    except Exception:
        scale = 1.0

    rx = spec["rx"] * scale
    ry = spec["ry"] * scale
    if isinstance(coords, (list, tuple)) and len(coords) >= 4:
        try:
            bx1, by1, bx2, by2 = [float(v) for v in coords[:4]]
            bw, bh = abs(bx2 - bx1), abs(by2 - by1)
            if bw > 0.05 and bh > 0.05:
                rx = max(rx * 0.72, min(0.48, (rx * 0.55) + ((bw * 0.52) * 0.45)))
                ry = max(ry * 0.72, min(0.52, (ry * 0.55) + ((bh * 0.52) * 0.45)))
        except Exception:
            pass

    rx = max(0.08, min(0.48, rx))
    ry = max(0.12, min(0.52, ry))
    ex = cx
    ey = max(0.06, min(0.94, cy + ry * 0.14))

    ys = torch.linspace(0.0, 1.0, steps=h, dtype=torch.float32).view(h, 1)
    xs = torch.linspace(0.0, 1.0, steps=w, dtype=torch.float32).view(1, w)
    dist = torch.sqrt(((xs - ex) / rx) ** 2 + ((ys - ey) / ry) ** 2 + 1e-8)

    feather_px = max(8.0, float(feather if feather is not None else 24))
    feather_norm = max(0.18, min(0.55, feather_px / max(64.0, float(min(w, h)) * min(rx, ry))))
    r_core = max(0.30, 0.72 - feather_norm * 0.45)
    r_outer = max(r_core + 0.22, 1.0 + feather_norm * 0.35)

    t = ((dist - r_core) / max(1e-4, r_outer - r_core)).clamp(0.0, 1.0)
    mask = (0.5 * (1.0 + torch.cos(t * 3.141592653589793))).unsqueeze(0).clamp(0.0, 1.0)
    if inverted:
        mask = 1.0 - mask
    return mask


def create_feathered_mask(x1, y1, x2, y2, width=1024, height=1024, feather=24, inverted=False):
    """Backward-compatible helper emitting a smooth radial/elliptical mask with zero rectangular seams."""
    cx, cy = migrate_box_to_anchor_xy([x1, y1, x2, y2])
    return create_radial_anchor_mask(
        cx, cy, width=width, height=height, plane="FG", stature_scale=1.0,
        coords=[x1, y1, x2, y2], feather=max(16, int(feather or 24)), inverted=inverted,
    )

def rasterize_manifest_batch(manifest, width=1024, height=1024, aspect_ratio="1:1", apply_painter_subtraction=True):
    """
    Renders multi-region mask manifests from (x, y) chest-anchor pins into smooth
    elliptical/radial feathered masks (zero hard rectangular edges) with Painter's
    Algorithm Z-Index Subtraction: Mask_bg = clamp(Mask_bg - Mask_fg, 0.0, 1.0).
    """
    if isinstance(manifest, dict) and "aspect_ratio" in manifest and not aspect_ratio:
        aspect_ratio = manifest.get("aspect_ratio", "1:1")

    if aspect_ratio and aspect_ratio != "1:1":
        dw, dh = parse_aspect_dimensions(aspect_ratio)
        width, height = dw, dh

    boxes = manifest.get("boxes", []) if isinstance(manifest, dict) else []
    valid_boxes = [b for b in boxes if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]

    if not valid_boxes:
        return torch.zeros((1, height, width), dtype=torch.float32)

    sorted_boxes = sorted(
        enumerate(valid_boxes),
        key=lambda item: (int(item[1].get("z_index", 1)), item[0]),
        reverse=False
    )

    generated_masks = []
    box_order_meta = []

    for _, b in sorted_boxes:
        anchor_xy = migrate_box_to_anchor_xy(b)
        b["anchor_xy"] = anchor_xy
        plane = str(b.get("plane") or b.get("depth") or "FG").upper().strip()
        try:
            stature_scale = float(b.get("stature_scale", 1.0) or 1.0)
        except Exception:
            stature_scale = 1.0
        coords = b.get("coords")
        if not (isinstance(coords, (list, tuple)) and len(coords) == 4):
            coords = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=stature_scale)
            b["coords"] = coords

        feather = max(16, int(b.get("feather", 24) or 24))
        inverted = bool(b.get("inverted", False))

        m = create_radial_anchor_mask(
            anchor_xy[0],
            anchor_xy[1],
            width=width,
            height=height,
            plane=plane,
            stature_scale=stature_scale,
            coords=coords,
            feather=feather,
            inverted=inverted,
        )
        generated_masks.append(m)
        box_order_meta.append(b)

    if not generated_masks:
        return torch.zeros((1, height, width), dtype=torch.float32)

    if apply_painter_subtraction and len(generated_masks) > 1:
        for bg_idx in range(len(generated_masks) - 1):
            bg_z = int(box_order_meta[bg_idx].get("z_index", 1))
            for fg_idx in range(bg_idx + 1, len(generated_masks)):
                fg_z = int(box_order_meta[fg_idx].get("z_index", 1))
                if fg_z > bg_z:
                    subtracted = (generated_masks[bg_idx] - generated_masks[fg_idx]).clamp(0.0, 1.0)
                    if subtracted.sum() > 64.0:
                        generated_masks[bg_idx] = subtracted

    final_ordered_masks = [None] * len(valid_boxes)
    for sorted_idx, (orig_idx, _) in enumerate(sorted_boxes):
        final_ordered_masks[orig_idx] = generated_masks[sorted_idx]

    return torch.cat(final_ordered_masks, dim=0)

GLOBAL_CANVAS_PILLAR_SECTIONS = frozenset({
    "base_mediums",
    "framing_ratios",
    "shot_framing",
    "vantage_composition",
    "lens_aperture",
})

_GLOBAL_OPTICS_FOCAL_MM_RE = re.compile(r"\b(\d{1,3})\s*mm\b", re.IGNORECASE)
_GLOBAL_OPTICS_FSTOP_RE = re.compile(r"\bf/(\d+(?:\.\d+)?)\b", re.IGNORECASE)
_GLOBAL_OPTICS_FRAMING_RE = re.compile(
    r"\b(?:"
    r"(?:macro\s+)?extreme\s+(?:macro\s+)?close[\s-]*up|"
    r"close[\s-]*up\s+portrait|bust\s+(?:portrait|shot)|"
    r"tight\s+bust\s+portrait|glamour\s+editorial\s+(?:framing|shot)|"
    r"cowboy\s+shot|full\s+body\s+(?:vertical\s+)?(?:shot|perspective)|"
    r"medium\s+(?:still\s+)?shot|cinematic\s+wide\s+shot|"
    r"wide\s+establishing\s+shot|theatrical\s+flat\s+(?:wide\s+)?shot|"
    r"anamorphic\s+cinemascope\s+(?:framing|frame)|"
    r"panoramic\s+ultrawide\s+establishing\s+shot|epic\s+wide[\s-]*angle\s+scenic\s+vista|"
    r"epic\s+wide\s+shot"
    r")\b",
    re.IGNORECASE,
)


def deduplicate_global_optics_tokens(token_list):
    """
    Deduplicates residual focal-length (e.g. 24mm + 35mm), conflicting f-stop
    aperture, and duplicate framing-ratio clauses so each Global Canvas optics
    pillar appears at most once per compiled prompt.
    """
    if not token_list:
        return []

    raw_clauses = []
    if isinstance(token_list, str):
        raw_clauses = [p.strip() for p in token_list.split(",") if p.strip()]
    else:
        for item in token_list:
            if not item or not isinstance(item, str):
                continue
            raw_clauses.extend([p.strip() for p in item.split(",") if p.strip()])

    seen_focal = None
    seen_fstop = None
    seen_framing = False
    out = []

    for clause in raw_clauses:
        mm_match = _GLOBAL_OPTICS_FOCAL_MM_RE.search(clause)
        if mm_match:
            mm_val = mm_match.group(1)
            if seen_focal is None:
                seen_focal = mm_val
            elif seen_focal != mm_val:
                continue
            else:
                # Same focal length repeated in a second lens descriptor clause
                if any(_GLOBAL_OPTICS_FOCAL_MM_RE.search(prev) for prev in out):
                    continue

        fstop_match = _GLOBAL_OPTICS_FSTOP_RE.search(clause)
        if fstop_match:
            fstop_val = fstop_match.group(1)
            if seen_fstop is None:
                seen_fstop = fstop_val
            elif seen_fstop != fstop_val:
                continue

        if _GLOBAL_OPTICS_FRAMING_RE.search(clause):
            if seen_framing:
                continue
            seen_framing = True

        out.append(clause)

    return out


def strip_attention_weights(prompt_text):
    if not prompt_text or not isinstance(prompt_text, str):
        return ""

    cleaned = re.sub(r"\(([^:)]+)(?::[0-9.]+)?\)", r"\1", prompt_text)
    return re.sub(r"\s+", " ", cleaned).strip()

def sanitize_prompt_tokens(token_list, remove_weights=False, deduplicate_optics=False):
    if not token_list:
        return ""

    raw_tokens = []
    for item in token_list:
        if not item:
            continue
        if isinstance(item, str):
            parts = [p.strip() for p in item.split(",") if p.strip()]
            raw_tokens.extend(parts)

    if deduplicate_optics:
        raw_tokens = deduplicate_global_optics_tokens(raw_tokens)

    seen = set()
    deduped = []

    for tok in raw_tokens:
        candidate = tok
        if remove_weights:
            candidate = strip_attention_weights(candidate)

        norm_key = candidate.lower()
        if norm_key not in seen and candidate and not norm_key.startswith("vcard_"):
            seen.add(norm_key)
            deduped.append(candidate)

    return ", ".join(deduped)
