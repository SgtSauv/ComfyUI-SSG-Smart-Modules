# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/filter_engines.py
# Status: Theme, Framing, Vantage, Content-Rating, Env-Fit, Medium, Scenario, Gender/Pairing & Cast-Count Filtering Helpers for SSG Lip Service.
# ==========================================================================

import math
import os
import random
import re

from ssg_prompt_core import (
    SSG_BACKEND_BUS,
    extract_theme_entry_text,
    migrate_box_to_anchor_xy,
)
from ssg_model_matrix import (
    is_dual_conditioning,
)
from .geometry_helpers import (
    DEFAULT_LAYOUT_PRESETS,
    DEPTH_TO_ZINDEX,
    _get_default_depth_planes_for_count,
    _parse_aspect_ratio_float,
    _resolve_perspective_depth_cue,
)
from .dialect_formatters import (
    _PHALLUS_VAR_RE,
)


LENS_FALLBACK_CARDS = [
    {
        "card_id": "lens_24mm_f8",
        "label": "24mm f/8",
        "tokens": {
            "prose": "24mm wide-angle focal length, f/8 deep depth of field, crisp foreground-to-background focus",
            "natural": "shot at a 24mm wide-angle focal length at f/8 with deep front-to-back focus",
            "danbooru": "wide-angle, 24mm focal length, deep depth of field, sharp focus",
        },
    },
    {
        "card_id": "lens_35mm_f4",
        "label": "35mm f/4",
        "tokens": {
            "prose": "35mm prime focal length, f/4 balanced depth of field, natural environmental perspective",
            "natural": "captured at a 35mm prime focal length at f/4 keeping both subject and surroundings clearly defined",
            "danbooru": "35mm focal length, medium depth of field, environmental focus",
        },
    },
    {
        "card_id": "lens_50mm_f2",
        "label": "50mm f/2",
        "tokens": {
            "prose": "50mm standard prime focal length, f/2 gentle background separation, natural human-eye perspective",
            "natural": "photographed at a 50mm standard prime focal length at f/2 with natural perspective and soft background separation",
            "danbooru": "50mm focal length, natural perspective, soft bokeh",
        },
    },
    {
        "card_id": "lens_85mm_f1_4",
        "label": "85mm f/1.4",
        "tokens": {
            "prose": "85mm portrait focal length, f/1.4 shallow depth of field, creamy background bokeh, subject isolation",
            "natural": "shot at an 85mm portrait focal length at f/1.4 with razor-thin focus and creamy blurred background bokeh",
            "danbooru": "85mm focal length, shallow depth of field, bokeh, blurred background",
        },
    },
    {
        "card_id": "lens_135mm_f2",
        "label": "135mm f/2",
        "tokens": {
            "prose": "135mm telephoto focal length, f/2 strong telephoto compression, velvety background blur",
            "natural": "captured at a 135mm telephoto focal length at f/2 with strong background compression and smooth bokeh",
            "danbooru": "135mm telephoto focal length, telephoto compression, shallow depth of field, heavy bokeh",
        },
    },
]


LENS_FALLBACK_BY_ID = {c["card_id"]: c for c in LENS_FALLBACK_CARDS}


LENS_FALLBACK_BY_LABEL = {c["label"].lower(): c for c in LENS_FALLBACK_CARDS}


_INTERACTIVE_DUO_CONTACT_RE = re.compile(
    r"\b(?:"
    r"hands[\s-]+and[\s-]+knees"
    r"|all[\s-]+fours"
    r"|kneeling"
    r"|straddling|straddle"
    r"|embracing|embrace|hugging"
    r"|kissing|make[\s-]+out|making\s+out"
    r"|cuddling|cuddle|snuggling|spooning"
    r"|(?<!victory\s)(?<!final\s)lap(?:\s+(?:dance|sit|sitting))?"
    r"|mounted|mounting|cowgirl|reverse[\s-]+cowgirl"
    r"|doggy(?:style)?|from\s+behind|missionary"
    r"|oral(?:\s+sex)?|fellatio|blowjob|deepthroat|cunnilingus"
    r"|paizuri|titjob|handjob|footjob|thighjob|tribbing|scissoring"
    r"|sex|intercourse|penetration|penetrating|thrusting"
    r"|grinding|humping|dry[\s-]+humping|fingering|fisting"
    r"|foreplay|groping|fondling|caressing|licking|sucking"
    r"|creampie|cumshot|spitroast|sixty[\s-]+nine"
    r"|pinned\s+(?:against|down|under|beneath)"
    r"|pressed\s+(?:against|together|close|chest[\s-]+to[\s-]+chest)"
    r"|entangled|intertwined|body[\s-]+to[\s-]+body|skin[\s-]+to[\s-]+skin"
    r")\b",
    re.IGNORECASE,
)


_NON_CONTACT_DUO_SEPARATION_RE = re.compile(
    r"\b(?:"
    r"standing\s+apart|far\s+apart|walking\s+side\s+by\s+side|back[\s-]+to[\s-]+back"
    r"|across[\s-]+(?:the[\s-]+)?table|opposite\s+sides"
    r")\b",
    re.IGNORECASE,
)


_EXPLICIT_INTIMATE_ACT_RE = re.compile(
    r"\b(?:"
    r"hands[\s-]+and[\s-]+knees|all[\s-]+fours|straddling|straddle|embracing|kissing|cuddling|spooning"
    r"|mounted|cowgirl|doggy(?:style)?|missionary|oral(?:\s+sex)?|fellatio|blowjob|cunnilingus"
    r"|sex|intercourse|penetration|penetrating|grinding|fingering|foreplay|tribbing|scissoring"
    r")\b",
    re.IGNORECASE,
)


_ULTRAWIDE_FRAMING_IDS = {"anamorphic_scope", "ultrawide", "cinemascope", "aspect_2_39_1", "aspect_21_9"}


def _is_ultrawide_aspect(ratio_str=None, card=None) -> bool:
    if isinstance(card, dict):
        cid = str(card.get("card_id") or card.get("id") or "").strip().lower()
        if cid in _ULTRAWIDE_FRAMING_IDS:
            return True
        c_blob = _card_search_blob(card)
        if any(tok in c_blob for tok in ("21:9", "2.39:1", "2.35:1", "anamorphic", "cinemascope", "ultrawide")):
            return True
        if not ratio_str:
            ratio_str = card.get("aspect_ratio")
            if not ratio_str and card.get("label"):
                m = re.search(r"\((.*?)\)", str(card["label"]))
                if m:
                    ratio_str = m.group(1)
    raw = str(ratio_str or "").strip().lower()
    if not raw:
        return False
    if raw in ("ultrawide", "21:9", "2.39:1", "2.35:1"):
        return True
    ar = _parse_aspect_ratio_float(raw)
    return bool(ar is not None and ar >= 2.0)


def _is_interactive_duo_scene(
    boxes,
    resolved_cast_n=None,
    selected_scenario=None,
    pose_tokens_by_box=None,
    box_tokens=None,
    raw_user_prompt="",
    global_stage_prompt="",
) -> bool:
    """
    Returns True when a 2-character scene (len(boxes) == 2 or resolved_cast_n == 2)
    describes paired physical contact / interactive posture rather than independent
    side-by-side standing/walking poses.
    """
    n_boxes = len(boxes) if isinstance(boxes, (list, tuple)) else 0
    if n_boxes > 0:
        if n_boxes != 2:
            return False
    elif resolved_cast_n != 2:
        return False

    parts = []
    if selected_scenario:
        parts.append(_collect_scenario_text_blob(selected_scenario))
    if raw_user_prompt:
        parts.append(str(raw_user_prompt))
    if global_stage_prompt:
        parts.append(str(global_stage_prompt))

    for b in (boxes or []):
        if not isinstance(b, dict):
            continue
        bid = int(b.get("id", 0))
        for k in ("user_prompt", "prompt", "pose_text", "compiled_prompt"):
            v = b.get(k)
            if isinstance(v, str) and v.strip():
                parts.append(v.strip())
        if isinstance(pose_tokens_by_box, dict):
            parts.extend(str(x) for x in (pose_tokens_by_box.get(bid) or []) if x)
        if isinstance(box_tokens, dict):
            parts.extend(str(x) for x in (box_tokens.get(bid) or []) if x)

    blob = " ".join(p for p in parts if p)
    if not blob:
        return False
    if _NON_CONTACT_DUO_SEPARATION_RE.search(blob) and not _EXPLICIT_INTIMATE_ACT_RE.search(blob):
        return False
    return bool(_INTERACTIVE_DUO_CONTACT_RE.search(blob))


def _extract_scenario_role_entry(scenario, slot_num: int):
    if isinstance(scenario, dict):
        if str(slot_num) in scenario:
            return scenario.get(str(slot_num))
        if isinstance(scenario.get("roles"), list) and scenario["roles"]:
            r_list = scenario["roles"]
            return r_list[(slot_num - 1) % len(r_list)]
        n_keys = sorted([k for k in scenario.keys() if str(k).isdigit()], key=int)
        if n_keys:
            return scenario[n_keys[(slot_num - 1) % len(n_keys)]]
        return None
    return scenario


def _normalize_env_fit_key(env_id: str) -> str:
    return re.sub(r"[\s\-]+", "_", str(env_id or "").strip().lower())


def _get_env_fit_weight(candidate, env_id: str, default_weight: float = 0.5) -> float:
    """Resolve strict env_fit weight for a candidate against the rolled environment ID.
    - If candidate has no `env_fit` key or `env_fit` is not a non-empty dict, returns
      `default_weight` (0.5 — universal across all rooms in that theme).
    - If `env_fit` is a non-empty dict, checks exact key and normalized lowercase/underscore
      key; any unlisted environment ID strictly returns `0.0` (excluded from that room).
    """
    if not env_id or not isinstance(candidate, dict):
        return default_weight
    env_fit = candidate.get("env_fit")
    if not isinstance(env_fit, dict) or not env_fit:
        return default_weight
    if env_id in env_fit:
        raw_w = env_fit.get(env_id)
    else:
        norm_target = _normalize_env_fit_key(env_id)
        found = False
        raw_w = None
        for k, v in env_fit.items():
            if isinstance(k, str) and _normalize_env_fit_key(k) == norm_target:
                raw_w = v
                found = True
                break
        if not found:
            return 0.0
    if isinstance(raw_w, bool) or not isinstance(raw_w, (int, float)):
        return 0.0
    w = float(raw_w)
    if not math.isfinite(w):
        return 0.0
    return max(0.0, w)


def _pick_weighted_env_fit(candidates, env_id: str, rng, default_weight: float = 0.5):
    """Deterministic rng-based weighted draw against each candidate's env_fit map.
    Strictly excludes all weight <= 0.0 entries across lighting, scenarios, wardrobes,
    props, and legacy poses_actions, falling back to an unweighted rng.choice(candidates)
    only if every candidate in that pool evaluates to <= 0.0.
    """
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    weights = [_get_env_fit_weight(c, env_id, default_weight=default_weight) for c in candidates]
    positive_pairs = [(cand, w) for cand, w in zip(candidates, weights) if w > 0.0]
    if not positive_pairs:
        return rng.choice(candidates)
    total_w = sum(w for _, w in positive_pairs)
    threshold = rng.random() * total_w
    cumulative = 0.0
    for cand, w in positive_pairs:
        cumulative += w
        if threshold <= cumulative:
            return cand
    return positive_pairs[-1][0]


ALL_BASE_MEDIUMS = (
    "medium_photorealistic",
    "medium_semirealistic_3d",
    "medium_anime_illustrated",
    "medium_painterly_graphic",
)


ANIME_BOORU_MEDIUM_FAMILIES = frozenset({
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
    "pony_v6",
    "anima",
    "anima_turbo",
    "newbie_image",
})


_ANIME_MEDIUM_WEIGHTS = {
    "medium_anime_illustrated": 0.50,
    "medium_semirealistic_3d": 0.25,
    "medium_painterly_graphic": 0.15,
    "medium_photorealistic": 0.10,
}


_PHOTOREAL_MEDIUM_WEIGHTS = {
    "medium_photorealistic": 0.50,
    "medium_semirealistic_3d": 0.25,
    "medium_painterly_graphic": 0.15,
    "medium_anime_illustrated": 0.10,
}


_REALISM_CUE_RE = re.compile(
    r"(?:cyberrealistic|photoreal|realistic|realism|photo(?!nic)|(?<![a-z])real(?![a-z])|(?<![a-z])real(?:vis|dream|pony|xl|il|v\d))",
    re.IGNORECASE,
)


_ANIME_CUE_RE = re.compile(r"(?:anime|illust)", re.IGNORECASE)


def _load_active_model_sidecar_meta(model_name: str) -> dict:
    if not model_name or str(model_name).strip() in ("", "None"):
        return {}
    try:
        from .. import model_omnibus as _mod_omnibus
        full_path = _mod_omnibus._resolve_model_file_path(str(model_name).strip())
        if full_path:
            meta = _mod_omnibus._read_model_sidecar_metadata(full_path)
            if isinstance(meta, dict):
                return {
                    "base_model": meta.get("base_model", ""),
                    "model_name": meta.get("model_name", ""),
                    "tags": list(meta.get("tags") or []),
                }
    except Exception:
        pass
    return {}


def _resolve_weighted_base_medium_map(
    family_key: str,
    model_name: str = "",
    model_stem: str = "",
    sidecar_meta: dict = None,
) -> dict:
    """
    Returns calibrated 4-medium weights (50 / 25 / 15 / 10) for the active model
    family, applying Realism-tagged overrides on anime/Booru/SDXL checkpoints and
    Anime-tagged overrides on Photorealistic/DiT/SDXL checkpoints.
    """
    fk = str(family_key or "").strip().lower()
    probe_parts = [str(model_name or ""), str(model_stem or "")]
    if isinstance(sidecar_meta, dict):
        probe_parts.append(str(sidecar_meta.get("model_name") or ""))
        probe_parts.append(str(sidecar_meta.get("base_model") or ""))
        raw_tags = sidecar_meta.get("tags")
        if isinstance(raw_tags, list):
            probe_parts.extend(str(t) for t in raw_tags if t)
        elif isinstance(raw_tags, str) and raw_tags.strip():
            probe_parts.append(raw_tags)

    raw_probe = " ".join(p for p in probe_parts if p)
    norm_probe = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", raw_probe).lower()

    has_realism_cue = bool(_REALISM_CUE_RE.search(norm_probe))
    has_anime_cue = bool(_ANIME_CUE_RE.search(norm_probe))

    if fk in ANIME_BOORU_MEDIUM_FAMILIES:
        return dict(_PHOTOREAL_MEDIUM_WEIGHTS) if has_realism_cue else dict(_ANIME_MEDIUM_WEIGHTS)

    if has_realism_cue:
        return dict(_PHOTOREAL_MEDIUM_WEIGHTS)
    if has_anime_cue:
        return dict(_ANIME_MEDIUM_WEIGHTS)
    return dict(_PHOTOREAL_MEDIUM_WEIGHTS)


def _roll_weighted_base_medium(
    rng,
    candidates=None,
    family_key: str = "",
    model_name: str = "",
    model_stem: str = "",
    sidecar_meta: dict = None,
) -> str:
    pool = [m for m in (candidates or ALL_BASE_MEDIUMS) if m and str(m).strip() != "None"]
    if not pool:
        pool = list(ALL_BASE_MEDIUMS)
    if len(pool) == 1:
        return pool[0]

    weight_map = _resolve_weighted_base_medium_map(
        family_key,
        model_name=model_name,
        model_stem=model_stem,
        sidecar_meta=sidecar_meta,
    )
    weights = [max(0.0, float(weight_map.get(m, 0.25))) for m in pool]
    total_w = sum(weights)
    if total_w <= 0.0:
        return rng.choice(pool)

    threshold = rng.random() * total_w
    cumulative = 0.0
    for mid, w in zip(pool, weights):
        if w <= 0.0:
            continue
        cumulative += w
        if threshold <= cumulative:
            return mid
    return pool[-1]


UNET_FAMILY_KEYS = {
    "sd15",
    "sd2",
    "sdxl_base",
    "sdxl_turbo",
    "sdxl_lightning",
    "pony_v6",
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
    "kolors",
    "animatediff_sd15",
    "animatediff_sdxl",
}


def _is_distilled_model(family_key, model_spec=None) -> bool:
    fk = str(family_key or "").strip().lower()
    if any(tok in fk for tok in ("turbo", "lightning", "schnell", "fast")):
        return True
    if model_spec is not None:
        base_steps = int(getattr(model_spec, "baseline_steps", 25) or 25)
        if base_steps <= 12:
            return True
    return False


def _derive_fallback_anchor_from_lora(lora_payload) -> str:
    if not isinstance(lora_payload, dict):
        return ""
    raw_name = str(lora_payload.get("name") or lora_payload.get("file") or "").strip()
    if not raw_name:
        return ""
    stem = os.path.splitext(os.path.basename(raw_name))[0]
    try:
        from .. import lora_toolbox as _mod_lora
        return _mod_lora.derive_fallback_anchor_from_stem(stem)
    except Exception:
        pass
    compact = re.sub(r"[\s._-]+", "", stem)
    if not compact or re.fullmatch(r"[0-9a-f]{12,}", compact, re.IGNORECASE):
        return ""
    if not re.search(r"[\s_-]", stem) and len(compact) >= 12 and re.fullmatch(r"[A-Z0-9]+", compact):
        return ""
    cleaned = re.sub(r"(?:^|[_-])(?:v\d+(?:[._-]\d+)*|il|ilxl|illu|illus|illuxl|xl|sdxl|pony|pdxl|flux\d?|lora)(?=$|[_-])", "", stem, flags=re.IGNORECASE)
    cleaned = re.sub(r"[._-]+", " ", cleaned).strip()
    return cleaned if len(re.sub(r"[^A-Za-z]", "", cleaned)) >= 2 else ""


def _is_dit_architecture(family_key, model_spec=None):
    """
    Returns True for DiT/transformer architectures (Flux, FLUX.2, FLUX.3, Krea 2,
    Qwen, Anima, ERNIE, Sana, Lumina 2, SD3.5, Chroma, Z-Image, MOSS, etc.) where
    single-pass UNet regional attention masks are ignored, and False for classic
    UNet architectures (SDXL, Illustrious, Pony, SD1.5, SD2, Kolors).
    """
    fk = str(family_key or "").strip().lower()
    if fk in UNET_FAMILY_KEYS:
        return False
    if any(fk.startswith(prefix) for prefix in ("sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors", "animatediff_sd")):
        return False
    if fk:
        return True
    if model_spec is not None:
        ch = int(getattr(model_spec, "latent_channels", 4) or 4)
        shift = getattr(model_spec, "flowmatch_shift", None)
        if ch != 4 or shift is not None:
            return True
    return False


def detect_model_architecture(model, clip, bus_lane=1):
    lane_data = SSG_BACKEND_BUS.get(bus_lane, {}).get("model", {})
    if lane_data and "conditioning_mode" in lane_data:
        return "SINGLE" if lane_data["conditioning_mode"] == "single" else "DUAL"

    if lane_data and "family_key" in lane_data:
        family_key = lane_data["family_key"]
        return "DUAL" if is_dual_conditioning(family_key) else "SINGLE"

    if model is not None:
        try:
            diff_model = model.get_model_object("diffusion_model")
            named_mods = [n for n, _ in diff_model.named_modules()]
            has_single_stream = any(
                "txtfusion" in n or 
                "single_blocks" in n or 
                "double_blocks" in n or
                type(diff_model).__name__ in ("SingleStreamDiT", "Flux", "Krea2", "Sana", "Chroma")
                for n in named_mods
            )
            if has_single_stream:
                return "SINGLE"
        except Exception:
            pass

    if clip is not None:
        try:
            cond_type = getattr(clip, "clip_k", None) or getattr(clip, "cond_stage_model", None)
            clip_repr = str(type(cond_type)).lower()
            if "sdxl" in clip_repr or "dual" in clip_repr or hasattr(cond_type, "clip_g"):
                return "DUAL"
            if "t5" in clip_repr or "flux" in clip_repr:
                return "SINGLE"
        except Exception:
            pass

    return "DUAL"


def _resolve_box_gender(box_data, default="female"):
    if not box_data or not isinstance(box_data, dict):
        return default
    gender_override = str(box_data.get("gender", "AUTO")).upper()
    if gender_override in ("MALE", "BOY", "MAN"):
        return "male"
    if gender_override in ("FEMALE", "GIRL", "WOMAN"):
        return "female"
    return default


_NOTE_EXPLICIT_MALE_RE = re.compile(r"\b(?:1boy|2boys|3boys|4boys|male|boy|man|guy|gentleman|husbando)\b", re.IGNORECASE)
_NOTE_EXPLICIT_FEMALE_RE = re.compile(r"\b(?:1girl|2girls|3girls|4girls|female|girl|woman|lady|waifu)\b", re.IGNORECASE)
_NOTE_STRONG_MALE_RE = re.compile(r"\b(?:1boy|2boys|3boys|4boys)\b", re.IGNORECASE)
_NOTE_STRONG_FEMALE_RE = re.compile(r"\b(?:1girl|2girls|3girls|4girls)\b", re.IGNORECASE)


def _extract_gender_from_notes(notes_text):
    """
    Returns 'male' or 'female' when user notes contain an explicit, unambiguous
    gender hint (e.g. 'male', '1boy', 'female', '1girl'), else None.
    """
    text = str(notes_text or "").strip()
    if not text:
        return None
    strong_m = bool(_NOTE_STRONG_MALE_RE.search(text))
    strong_f = bool(_NOTE_STRONG_FEMALE_RE.search(text))
    if strong_m and not strong_f:
        return "male"
    if strong_f and not strong_m:
        return "female"
    has_m = bool(_NOTE_EXPLICIT_MALE_RE.search(text))
    has_f = bool(_NOTE_EXPLICIT_FEMALE_RE.search(text))
    if has_m and not has_f:
        return "male"
    if has_f and not has_m:
        return "female"
    return None


def determine_actor_gender(actor_str, lora_payload=None, box_data=None, saved_dna_chars=None, dna_payload=None):
    """
    Deterministically extracts sex/gender from manual user selections:
    Dropdown actor choices, Build-a-Bae DNA profiles, Character LoRAs, or box properties.
    Returns 'female', 'male', or None (if completely undefined/unlocked).
    """
    actor = str(actor_str or "none").strip()
    if actor in ("female", "stunt_female"):
        return "female"
    if actor in ("male", "stunt_male"):
        return "male"

    # Ingest sex from inline parametric DNA payload (supports unsaved "Push to Box" characters too)
    inline_dna = dna_payload if isinstance(dna_payload, dict) else (
        box_data.get("dna_payload") if isinstance(box_data, dict) and isinstance(box_data.get("dna_payload"), dict) else None
    )
    if inline_dna:
        dna_dict = inline_dna.get("dna", {}) if isinstance(inline_dna.get("dna"), dict) else {}
        b_sex = str(dna_dict.get("biological_sex") or inline_dna.get("biological_sex") or inline_dna.get("gender") or "").strip().lower()
        if b_sex in ("female", "girl", "woman"):
            return "female"
        if b_sex in ("male", "boy", "man"):
            return "male"

    # Ingest sex from Build-a-Bae DNA profile on disk
    if actor.startswith("dna:") and saved_dna_chars:
        dna_name = actor.replace("dna:", "").strip().lower()
        matched = next(
            (d for d in saved_dna_chars if d.get("name", "").lower() == dna_name or d.get("id", "").lower() == dna_name),
            None
        )
        if matched:
            dna_dict = matched.get("dna", {})
            b_sex = str(dna_dict.get("biological_sex") or matched.get("biological_sex") or matched.get("gender") or "").strip().lower()
            if b_sex in ("female", "girl", "woman"):
                return "female"
            if b_sex in ("male", "boy", "man"):
                return "male"

    # Ingest sex from Character LoRA user notes (highest priority), provenance, or triggers
    if lora_payload and isinstance(lora_payload, dict):
        raw_j = lora_payload.get("raw_json") if isinstance(lora_payload.get("raw_json"), dict) else {}
        user_notes = lora_payload.get("notes") or raw_j.get("notes") or ""
        notes_g = _extract_gender_from_notes(user_notes)
        if notes_g in ("female", "male"):
            return notes_g
        prov_g = str(lora_payload.get("provenance", {}).get("gender", "")).strip().lower()
        if prov_g in ("female", "male"):
            return prov_g
        lora_name = str(lora_payload.get("name", "")).lower()
        trigs = " ".join(lora_payload.get("selected_triggers", []) or lora_payload.get("triggers", [])).lower()
        blob = f"{lora_name} {trigs}"
        if re.search(r"\b(1girl|girl|female|woman|waifu)\b", blob):
            return "female"
        if re.search(r"\b(1boy|boy|male|man|husbando)\b", blob):
            return "male"

    # Ingest explicit box metadata if present
    if box_data and isinstance(box_data, dict):
        bg = str(box_data.get("gender", "AUTO")).strip().upper()
        if bg in ("FEMALE", "GIRL", "WOMAN"):
            return "female"
        if bg in ("MALE", "BOY", "MAN"):
            return "male"

    return None


_SEQUENTIAL_SCENARIO_BUCKETS = (
    ("solo", 1),
    ("duo", 2),
    ("trio", 3),
    ("quad", 4),
    ("penta", 5),
    ("hexa", 6),
)


def _build_ordered_theme_scenarios(theme_dict, locked_cast_size=None) -> list:
    """Builds a deterministic ordered list of (scenario_card, cast_size) tuples from a theme's scenarios dict."""
    if not isinstance(theme_dict, dict):
        return []
    scenarios = theme_dict.get("scenarios")
    if not isinstance(scenarios, dict):
        return []
    locked_n = None
    if locked_cast_size is not None:
        raw_cs = str(locked_cast_size).strip().upper()
        if raw_cs.isdigit():
            parsed_n = int(raw_cs)
            if 1 <= parsed_n <= 6:
                locked_n = parsed_n
    ordered = []
    for bucket_key, cast_size_n in _SEQUENTIAL_SCENARIO_BUCKETS:
        if locked_n is not None and cast_size_n != locked_n:
            continue
        bucket_cards = scenarios.get(bucket_key)
        if isinstance(bucket_cards, list):
            for card in bucket_cards:
                if card is not None:
                    ordered.append((card, cast_size_n))
    if not ordered and locked_n is not None:
        fallback_buckets = sorted(
            (item for item in _SEQUENTIAL_SCENARIO_BUCKETS if item[1] != locked_n),
            key=lambda item: (abs(item[1] - locked_n), -item[1]),
        )
        for fallback_key, _ in fallback_buckets:
            bucket_cards = scenarios.get(fallback_key)
            if isinstance(bucket_cards, list):
                valid_cards = [card for card in bucket_cards if card is not None]
                if valid_cards:
                    for card in valid_cards:
                        ordered.append((card, locked_n))
                    break
    return ordered


def _align_boxes_for_sequential_walk(
    target_n,
    boxes,
    manifest,
    regional_state,
    regional_items_raw,
    regional_items,
    global_char_loras,
    cast_pairing,
    saved_dna_chars,
    rng,
    is_booru_mode,
    cast_size="AUTO",
):
    """Aligns auto-spawned boxes, LoRA map, and genders to a sequential_walk scenario's cast size."""
    locked_cast_n = None
    if cast_size is not None:
        raw_cs = str(cast_size).strip().upper()
        if raw_cs.isdigit():
            parsed_cs = int(raw_cs)
            if 1 <= parsed_cs <= 6:
                locked_cast_n = parsed_cs
    effective_target_n = locked_cast_n if locked_cast_n is not None else max(1, min(6, int(target_n or 1)))

    seq_pool = regional_items if (cast_pairing == "Hetero") else regional_items_raw
    if len(seq_pool) > effective_target_n:
        new_regional_items = rng.sample(seq_pool, effective_target_n)
    else:
        new_regional_items = list(seq_pool)

    regional_lora_map = {}
    global_lora_payload = None
    global_dna_payload = None

    if effective_target_n == 1:
        boxes = []
        manifest["boxes"] = []
        manifest["count"] = 0
        global_lora_payload = new_regional_items[0] if new_regional_items else (global_char_loras[0] if global_char_loras else None)
        if not (new_regional_items or global_char_loras):
            solo_g = "female" if cast_pairing in ("Yuri", "Futa") else ("male" if cast_pairing == "BL" else ("female" if rng.choice([True, False]) else "male"))
            manifest["global_actor"] = "stunt_male" if solo_g == "male" else "stunt_female"
        else:
            manifest["global_actor"] = "none"
    else:
        manifest["global_actor"] = "none"
        if len(boxes) != effective_target_n:
            boxes = []
            preset_coords = DEFAULT_LAYOUT_PRESETS.get(effective_target_n, DEFAULT_LAYOUT_PRESETS[2])
            default_planes = _get_default_depth_planes_for_count(effective_target_n)
            for idx_s in range(effective_target_n):
                bid_s = idx_s + 1
                plane_s = default_planes[idx_s] if idx_s < len(default_planes) else "FG"
                boxes.append({
                    "id": bid_s,
                    "label": chr(64 + bid_s),
                    "anchor_xy": migrate_box_to_anchor_xy(preset_coords[idx_s]),
                    "coords": list(preset_coords[idx_s]),
                    "feather": 24,
                    "inverted": False,
                    "depth": plane_s,
                    "plane": plane_s,
                    "z_index": DEPTH_TO_ZINDEX.get(plane_s, 1),
                    "depth_cue": _resolve_perspective_depth_cue(plane_s, is_booru=is_booru_mode),
                    "position": "AUTO",
                    "actor": "auto",
                    "dna_payload": None,
                    "prompt": "",
                    "user_prompt": "",
                    "is_manual_geometry": False,
                    "is_auto_actor": True,
                    "is_auto_cast": True,
                })
        manifest["boxes"] = boxes
        manifest["count"] = len(boxes)
        used_lids = set()
        for bx_s in boxes:
            bid_s = int(bx_s.get("id", 0))
            if 1 <= bid_s <= len(new_regional_items):
                cand_l = new_regional_items[bid_s - 1]
                if id(cand_l) not in used_lids:
                    regional_lora_map[bid_s] = cand_l
                    used_lids.add(id(cand_l))

    global_actor_intent = "none" if (len(boxes) > 0 or bool(global_char_loras)) else str(manifest.get("global_actor") or regional_state.get("global_actor") or "none").strip()
    box_gender_assignments = _resolve_pairing_genders(
        boxes,
        pairing_mode=cast_pairing,
        regional_lora_map=regional_lora_map,
        global_lora_payload=global_lora_payload,
        global_actor=global_actor_intent,
        saved_dna_chars=saved_dna_chars,
        rng=rng,
        global_dna_payload=global_dna_payload,
    )
    if boxes:
        used_dna = set()
        for bx_s in boxes:
            bid_s = int(bx_s.get("id", 0))
            if bid_s in regional_lora_map:
                continue
            if str(bx_s.get("actor", "none")).strip() in ("auto", "none", ""):
                tg_s = box_gender_assignments.get(bid_s, "female")
                elig_s = [
                    d for d in saved_dna_chars
                    if str(d.get("id", "")).lower() not in used_dna
                    and str(d.get("name", "")).lower() not in used_dna
                    and (
                        (tg_s == "female" and str((d.get("dna") or {}).get("biological_sex") or "").strip().lower() in ("female", "girl", "woman"))
                        or (tg_s == "male" and str((d.get("dna") or {}).get("biological_sex") or "").strip().lower() in ("male", "boy", "man"))
                    )
                ]
                if elig_s:
                    ch_d = rng.choice(elig_s)
                    used_dna.add(str(ch_d.get("id", "")).lower())
                    used_dna.add(str(ch_d.get("name", "")).lower())
                    bx_s["actor"] = f"dna:{ch_d.get('id') or ch_d.get('name')}"
                else:
                    bx_s["actor"] = "stunt_male" if tg_s == "male" else "stunt_female"

    return boxes, new_regional_items, regional_lora_map, global_lora_payload, global_dna_payload, global_actor_intent, box_gender_assignments


def _cap_hetero_same_sex_loras(lora_items, max_same_sex=3):
    """Caps same-sex Character LoRAs at max_same_sex (default 3) for Hetero mode."""
    if not isinstance(lora_items, list) or not lora_items:
        return list(lora_items or []), 0
    kept = []
    sex_counts = {"female": 0, "male": 0}
    for item in lora_items:
        g = determine_actor_gender("none", lora_payload=item)
        if g in ("female", "male"):
            if sex_counts[g] >= max_same_sex:
                continue
            sex_counts[g] += 1
        kept.append(item)
    single_sex_count = 0
    if sex_counts["female"] > 0 and sex_counts["male"] == 0:
        single_sex_count = sex_counts["female"]
    elif sex_counts["male"] > 0 and sex_counts["female"] == 0:
        single_sex_count = sex_counts["male"]
    return kept, single_sex_count


def _resolve_pairing_genders(boxes, pairing_mode="Auto/Any", regional_lora_map=None, global_lora_payload=None, global_actor="none", saved_dna_chars=None, rng=None, global_dna_payload=None):
    if rng is None:
        rng = random.Random()
    if regional_lora_map is None:
        regional_lora_map = {}

    resolved_genders = {}
    clean_pairing = str(pairing_mode or "Auto/Any").strip()

    # ── CASE 1: Solo Scene / Zero Regional Boxes (Global Box 0) ──
    if not boxes:
        g_gender = determine_actor_gender(
            global_actor,
            lora_payload=global_lora_payload,
            saved_dna_chars=saved_dna_chars,
            dna_payload=global_dna_payload
        )
        if g_gender:
            resolved_genders[0] = g_gender  # 100% Locked; NO random rolling
        elif clean_pairing in ("Yuri", "Futa"):
            resolved_genders[0] = "female"
        elif clean_pairing == "BL":
            resolved_genders[0] = "male"
        elif global_lora_payload:
            # Leave solo Character LoRA with unknown gender unassigned instead of coin-flipping 1girl/1boy
            pass
        else:
            resolved_genders[0] = "female" if rng.choice([True, False]) else "male"
        return resolved_genders

    # ── CASE 2: Multi-Box Regional Scene ──
    # Pass 1: Identify and lock any manually defined character sexes
    for b in boxes:
        bid = int(b.get("id", 0))
        actor_val = b.get("actor", "none")
        lora_val = regional_lora_map.get(bid)
        explicit_g = determine_actor_gender(
            actor_val,
            lora_payload=lora_val,
            box_data=b,
            saved_dna_chars=saved_dna_chars,
            dna_payload=b.get("dna_payload")
        )
        if explicit_g:
            resolved_genders[bid] = explicit_g  # Locked; will NOT be randomized

    # Pass 2: Fill in unassigned boxes using pairing rules without disturbing locked sexes
    if clean_pairing in ("Yuri", "Futa"):
        for b in boxes:
            bid = int(b.get("id", 0))
            if bid not in resolved_genders:
                resolved_genders[bid] = "female"
        return resolved_genders

    if clean_pairing == "BL":
        for b in boxes:
            bid = int(b.get("id", 0))
            if bid not in resolved_genders:
                resolved_genders[bid] = "male"
        return resolved_genders

    if clean_pairing == "Hetero":
        # Count already-locked female vs male boxes first so unassigned slots
        # always balance toward a mixed M+F pairing whenever any open slot exists.
        f_count = sum(1 for g in resolved_genders.values() if g == "female")
        m_count = sum(1 for g in resolved_genders.values() if g == "male")

        for b in boxes:
            bid = int(b.get("id", 0))
            if bid not in resolved_genders:
                if f_count < m_count:
                    resolved_genders[bid] = "female"
                    f_count += 1
                elif m_count < f_count:
                    resolved_genders[bid] = "male"
                    m_count += 1
                else:
                    chosen_g = "female" if rng.choice([True, False]) else "male"
                    resolved_genders[bid] = chosen_g
                    if chosen_g == "female":
                        f_count += 1
                    else:
                        m_count += 1
        return resolved_genders

    # Auto / Any (randomize ONLY boxes that lack a LoRA, DNA char, or stunt double)
    for b in boxes:
        bid = int(b.get("id", 0))
        if bid not in resolved_genders:
            if bid in regional_lora_map:
                continue
            resolved_genders[bid] = "female" if rng.choice([True, False]) else "male"

    return resolved_genders


_PENETRATIVE_ACT_RE = re.compile(
    r"\b(?:"
    r"vaginal|anal|penetration|penetrating|penetrated|thrusting|missionary|doggystyle|doggy\s+style|doggy"
    r"|reverse\s+cowgirl|cowgirl|from\s+behind|mounted|mounting|creampie|spitroast"
    r"|sixty[\s-]+nine|fellatio|blowjob|deepthroat|titjob|paizuri|handjob|footjob|thighjob"
    r"|fucked|fucking|pegging|prone\s+bone|mating\s+press|piledriver|intercourse|strap[\s-]+on"
    r")\b",
    re.IGNORECASE,
)


_GIVING_PRIMARY_CUE_RE = re.compile(
    r"\b(?:thrusting|from\s+behind|penetrating|mounting|receiving\s+oral)\b",
    re.IGNORECASE,
)


_RECEIVER_POSTURE_CUE_RE = re.compile(
    r"\b(?:sitting|seated|lying|laying|reclining|on\s+(?:her|his|their)\s+back|supine)\b",
    re.IGNORECASE,
)


def _collect_scenario_text_blob(selected_scenario, dialect="STANDARD") -> str:
    if not selected_scenario:
        return ""
    if isinstance(selected_scenario, str):
        return selected_scenario
    if not isinstance(selected_scenario, dict):
        return ""
    parts = []
    for key in ("title", "label", "name", "description", "prompt", "tags", "scene"):
        val = selected_scenario.get(key)
        if isinstance(val, str) and val.strip():
            parts.append(val.strip())
    for slot_n in range(1, 7):
        ent = _extract_scenario_role_entry(selected_scenario, slot_n)
        if ent:
            txt = extract_theme_entry_text(ent, dialect=dialect)
            if txt:
                parts.append(txt)
    return " ".join(parts)


def _detect_penetrative_scenario(
    selected_scenario,
    pose_tokens_by_box,
    box_tokens,
    boxes,
    raw_user_prompt="",
    global_stage_prompt="",
    dialect="STANDARD",
) -> bool:
    parts = [
        _collect_scenario_text_blob(selected_scenario, dialect=dialect),
        str(raw_user_prompt or ""),
        str(global_stage_prompt or ""),
    ]
    for b in (boxes or []):
        if not isinstance(b, dict):
            continue
        bid = int(b.get("id", 0))
        parts.extend(str(t) for t in (pose_tokens_by_box.get(bid, []) or []) if t)
        parts.extend(str(t) for t in (box_tokens.get(bid, []) or []) if t)
        for k in ("user_prompt", "prompt", "pose_text"):
            v = b.get(k)
            if isinstance(v, str) and v.strip():
                parts.append(v.strip())
    parts.extend(str(t) for t in (box_tokens.get(0, []) or []) if t)
    joined_pen = " ".join(p for p in parts if p)
    joined_pen_norm = joined_pen.replace("_", " ")
    return bool(_PENETRATIVE_ACT_RE.search(joined_pen_norm) or _PHALLUS_VAR_RE.search(joined_pen))


def _resolve_giving_active_box_id(
    boxes,
    pose_tokens_by_box,
    box_tokens,
    selected_scenario=None,
    dialect="STANDARD",
) -> int:
    ordered = sorted(
        [b for b in (boxes or []) if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)],
        key=lambda item: int(item.get("id", 0)),
    )
    if not ordered:
        return 0
    ordered_ids = [int(b.get("id", 0)) for b in ordered]
    text_by_box = {}
    for idx, b in enumerate(ordered):
        bid = int(b.get("id", 0))
        bits = []
        bits.extend(str(t) for t in (pose_tokens_by_box.get(bid, []) or []) if t)
        bits.extend(str(t) for t in (box_tokens.get(bid, []) or []) if t)
        for k in ("user_prompt", "prompt", "pose_text"):
            v = b.get(k)
            if isinstance(v, str) and v.strip():
                bits.append(v.strip())
        if selected_scenario is not None:
            r_ent = _extract_scenario_role_entry(selected_scenario, idx + 1)
            if r_ent:
                r_txt = extract_theme_entry_text(r_ent, dialect=dialect)
                if r_txt:
                    bits.append(r_txt)
        text_by_box[bid] = " ".join(bits)

    for bid in ordered_ids:
        if _GIVING_PRIMARY_CUE_RE.search(text_by_box.get(bid, "")):
            return bid

    for bid in ordered_ids:
        txt = text_by_box.get(bid, "")
        if re.search(r"\bon\s+top\b", txt, re.IGNORECASE):
            return bid
        if re.search(r"\bstraddling\b", txt, re.IGNORECASE):
            if any(_RECEIVER_POSTURE_CUE_RE.search(text_by_box.get(obid, "")) for obid in ordered_ids if obid != bid):
                return bid

    return ordered_ids[-1]


_TIGHT_FRAMING_IDS = {"tight_portrait", "extreme_closeup", "shot_extreme_closeup", "shot_closeup_portrait", "shot_bust_chest_up"}


_TIGHT_FRAMING_RE = re.compile(r"tight\s*bust|chest[\s-]*up|close[\s-]*up|bust\s*portrait", re.IGNORECASE)


_INCOMPATIBLE_TIGHT_VANTAGE_IDS = {
    "vantage_wide_head_on",
    "vantage_wide_above",
    "vantage_wide_below",
    "vantage_low_angle",
    "vantage_top_down",
}


_INCOMPATIBLE_TIGHT_VANTAGE_RE = re.compile(
    r"24mm|wide[\s_-]?angle|from[\s_-]?below|low[\s_-]?angle|overhead|bird'?s[\s_-]?eye|top[\s_-]?down",
    re.IGNORECASE,
)


def _card_search_blob(card):
    if not isinstance(card, dict):
        return ""
    parts = [str(card.get("card_id") or ""), str(card.get("label") or "")]
    toks = card.get("tokens")
    if isinstance(toks, dict):
        parts.extend(str(v or "") for v in toks.values())
    elif isinstance(toks, str):
        parts.append(toks)
    return " ".join(parts).lower()


def _is_tight_framing_card(card):
    if not isinstance(card, dict):
        return False
    cid = str(card.get("card_id") or card.get("id") or "").strip().lower()
    if cid in _TIGHT_FRAMING_IDS:
        return True
    return bool(_TIGHT_FRAMING_RE.search(_card_search_blob(card)))


def _is_incompatible_tight_vantage(card):
    if not isinstance(card, dict):
        return False
    cid = str(card.get("card_id") or card.get("id") or "").strip().lower()
    if cid in _INCOMPATIBLE_TIGHT_VANTAGE_IDS:
        return True
    return bool(_INCOMPATIBLE_TIGHT_VANTAGE_RE.search(_card_search_blob(card)))


_EXTREME_PERSPECTIVE_CARD_IDS = frozenset({
    "vantage_top_down",
    "vantage_wide_above",
    "vantage_low_angle",
    "vantage_wide_below",
    "vantage_dutch_angle",
    "epic_wide_scenic",
    "shot_epic_distant_vista",
})


_EXTREME_PERSPECTIVE_RE = re.compile(
    r"from[\s_-]?above|bird'?s[\s_-]?eye|birds[\s_-]?eye|overhead|top[\s_-]?down|high[\s_-]?down[\s_-]?angle|"
    r"from[\s_-]?below|low[\s_-]?angle|worm'?s[\s_-]?eye|worms[\s_-]?eye|ground[\s_-]?level[\s_-]+upward|"
    r"dutch[\s_-]?angle|canted[\s_-]?framing|tilted[\s_-]?frame|slanted[\s_-]?frame|epic[\s_-]?wide",
    re.IGNORECASE,
)


_INDOOR_BLOCKED_SCENIC_IDS = frozenset({
    "epic_wide_scenic",
    "panoramic_vista",
    "shot_epic_distant_vista",
})


_INDOOR_BLOCKED_SCENIC_RE = re.compile(
    r"\b(?:epic\s+wide|scenic\s+vista|expansive\s+landscape|vast\s+landscape|vast\s+environment|"
    r"distant\s+(?:small\s+)?figures|small\s+people\s+in\s+background|expansive\s+horizon|"
    r"broad\s+horizon|panoramic\s+ultrawide\s+establishing)\b",
    re.IGNORECASE,
)


def _is_indoor_blocked_scenic_card(card) -> bool:
    if not isinstance(card, dict):
        return False
    cid = str(card.get("card_id") or card.get("id") or "").strip().lower()
    if cid in _INDOOR_BLOCKED_SCENIC_IDS:
        return True
    return bool(_INDOOR_BLOCKED_SCENIC_RE.search(_card_search_blob(card)))


def _is_extreme_perspective_card(card) -> bool:
    if not isinstance(card, dict):
        return False
    cid = str(card.get("card_id") or card.get("id") or "").strip().lower()
    if cid in _EXTREME_PERSPECTIVE_CARD_IDS:
        return True
    return bool(_EXTREME_PERSPECTIVE_RE.search(_card_search_blob(card)))


_FULLBODY_MULTI_BLOCKED_FRAMING_IDS = frozenset({"medium_academy", "cinematic_wide", "shot_waist_up_medium"})


_FULLBODY_MULTI_BLOCKED_VANTAGE_IDS = frozenset({"vantage_high_angle", "vantage_top_down", "vantage_wide_above"})


_FULLBODY_MULTI_BLOCKED_VANTAGE_RE = re.compile(
    r"high[\s_-]?angle|looking[\s_-]+down|top[\s_-]?down|overhead|from[\s_-]?above",
    re.IGNORECASE,
)


_ENV_VEHICLE_RE = re.compile(
    r"\b(?:convertible|backseat|car[\s_]+hood|car[\s_]+interior|car[\s_]+seat|dashboard|"
    r"tour[\s_]+bus|bus[\s_]+lounge|private[\s_]+jet|jet[\s_]+cabin|airplane|cockpit|"
    r"train[\s_]+car|dining[\s_]+car|observation[\s_]+car|sleeper[\s_]+train|subway[\s_]+car|"
    r"limousine|limo|sedan|coupe|roadster|pickup[\s_]+truck|truck[\s_]+bed|truck[\s_]+cab|"
    r"van[\s_]+interior|vehicle|cable[\s_]+car|covered[\s_]+wagon)\b",
    re.IGNORECASE,
)


_ENV_OUTDOOR_RE = re.compile(
    r"\b(?:outdoor|outside|open[\s_-]+air|open[\s_-]+sky|starlit|starlight|walkway|alley|street|sidewalk|"
    r"rooftop|balcony|terrace|veranda|patio|courtyard|garden|park\b|forest|woods|jungle|rainforest|"
    r"beach|shore|shoreline|cove|cliff|mountain|alpine|glacier|summit|ridge|snowfield|fjord|"
    r"pier|dock|wharf|quay|boardwalk|deck|poolside|infinity[\s_]+pool|night[\s_]+pool|outdoor[\s_]+pool|"
    r"festival|carnival|camp|campfire|encampment|tarmac|runway|airfield|flightline|skatepark|"
    r"half[\s_-]*pipe|parking|drive[\s_-]*in|meadow|field|prairie|steppe|canyon|"
    r"desert|dune|highway|road|overpass|wasteland|bridge|footbridge|plaza|market[\s_]+square|"
    r"shrine[\s_]+path|torii|waterfall|lagoon|river|lake|lakeside|pond|orchard|ocean|sea\b|island|"
    r"volcano|crater|trail|pass\b|ruins|amphitheater|arena|porch|gazebo|overlook|cliffside|"
    r"tundra|aurora|loggia|ramparts|battlements|shipyard|rigging|crows[\s_]+nest|quarterdeck|"
    r"foredeck|stern[\s_]+deck|canopy[\s_]+deck|tide[\s_]+flats|geyser|spire|archipelago|palisade|"
    r"watchtower|corral|yard|clearing|eaves|paddock|pit[\s_]+lane|pit[\s_]+wall|trackside|colonnade|"
    r"canal|folly|mesa|oasis|salt[\s_]+flats|scrapyard|parapet)\b",
    re.IGNORECASE,
)


_ENV_INDOOR_RE = re.compile(
    r"\b(?:bedroom|bathroom|bath\b|bathhouse|kitchen|kitchenette|living[\s_]+room|dining[\s_]+room|"
    r"loft|studio|salon|saloon|interior|clinic|chamber|cabin|room|suite|boudoir|parlor|"
    r"hall|hallway|corridor|dungeon|cell\b|vault|office|boardroom|cubicle|library|classroom|"
    r"dorm|locker|gym|bar\b|taproom|tavern|inn\b|cafe|diner|club|lounge|booth|banquette|"
    r"stage|backstage|dressing|green[\s_]+room|sauna|steam[\s_]+room|shower|lab\b|laboratory|"
    r"bunker|hangar|sanctuary|cathedral|crypt|manor|castle|barn|hayloft|stall|attic|basement|cellar|"
    r"arcade|rink|ring|garage|atelier|ryokan|tatami|shoji|nook|foyer|lobby|elevator|stairwell|"
    r"closet|wardrobe|hotel|penthouse|warehouse|factory|forge|smithy|apothecary|observatory|"
    r"throne|ballroom|speakeasy|brothel|strip[\s_]+club|vip|jacuzzi|tub|bed\b|mattress|alcove|"
    r"chaise|vanity|mirror|screen|settee|sofa|couch|desk|counter|table|hearth|fireplace|shelter|"
    r"metro|station|conservatory|greenhouse|dome|terrarium|cavern|cave|lair|vat|pod|cradle|"
    r"bay|armory|study|triclinium|hypostyle|sanctum|chapel|confessional|opera[\s_]+box|shopfront|"
    r"distillery|showroom|press[\s_]+room|tracking[\s_]+room|control[\s_]+room|galley|aisle|bunk|"
    r"berth|compartment|rack|window[\s_]+wall|window[\s_]+seat|window[\s_]+nook|bedside|floor[\s_]+nest|"
    r"cushion|pillar[\s_]+candle|tack[\s_]+room)\b",
    re.IGNORECASE,
)


_ENV_OUTDOOR_OVERRIDE_RE = re.compile(
    r"\b(?:balcony|terrace|veranda|patio|porch|rooftop|walkway|courtyard|garden|beach|pier|dock|"
    r"deck|poolside|overlook|trail|alley|street|parking|cove|waterfall|pond|lake|shore|outdoor|"
    r"open[\s_-]+air|starlit|orchard|drive[\s_-]*in|camp|meadow|ridge|summit|glacier|cliff|canyon|"
    r"desert|highway|road|plaza|yard|clearing|ramparts|palisade|arena|ruins|bridge|canal|fjord|"
    r"island|tarmac|runway|airfield|skatepark|festival|paddock|pit[\s_]+lane|trackside|quarterdeck|"
    r"rigging|corral|mesa|oasis|steppe|tide[\s_]+flats|archipelago|geyser|spire|watchtower|eaves|"
    r"folly|parapet)\b",
    re.IGNORECASE,
)


def _classify_env_sublocation(env_entry) -> str:
    """
    Classifies a rolled environment entry into {'indoor', 'outdoor', 'vehicle'}
    from its ID, label, and text, prioritizing ID/label over prose so indoor rooms
    mentioning an exterior view ('desert night outside') stay 'indoor'.
    """
    if not env_entry:
        return "indoor"
    if isinstance(env_entry, str):
        id_lbl = env_entry.replace("_", " ")
        full = id_lbl
    elif isinstance(env_entry, dict):
        id_lbl = f"{str(env_entry.get('id') or '').replace('_', ' ')} {str(env_entry.get('label') or '')}".strip()
        full = f"{id_lbl} {str(env_entry.get('booru') or '')} {str(env_entry.get('prose') or '')}".strip()
    else:
        return "indoor"

    if _ENV_VEHICLE_RE.search(id_lbl):
        return "vehicle"

    in_id = bool(_ENV_INDOOR_RE.search(id_lbl))
    out_id = bool(_ENV_OUTDOOR_RE.search(id_lbl))
    if out_id and not in_id:
        return "outdoor"
    if in_id and not out_id:
        return "indoor"
    if out_id and in_id:
        return "outdoor" if _ENV_OUTDOOR_OVERRIDE_RE.search(id_lbl) else "indoor"

    if _ENV_VEHICLE_RE.search(full):
        return "vehicle"

    in_full = bool(_ENV_INDOOR_RE.search(full))
    out_full = bool(_ENV_OUTDOOR_RE.search(full))
    if out_full and not in_full:
        return "outdoor"
    if in_full and not out_full:
        return "indoor"
    if out_full and in_full:
        if re.search(r"\b(?:open\s+sky|outdoor|under\s+(?:the\s+)?stars|horizon|sunlit\s+landscape|desert\s+sky)\b", full, re.IGNORECASE):
            return "outdoor"
        return "indoor"
    return "indoor"


def _is_character_lora_item(item, from_regional=False):
    if not isinstance(item, dict):
        return False
    if item.get("bypass") is True or item.get("enabled") is False:
        return False
    raw_class = str(item.get("classification") or "").strip()
    cls_low = raw_class.lower()
    if cls_low in ("subject/character", "character", "subject"):
        return True
    if cls_low in ("detail/concept", "attire/clothing"):
        return False
    if from_regional or bool(item.get("_from_regional_stack")):
        return True
    prov = item.get("provenance") if isinstance(item.get("provenance"), dict) else {}
    prov_gender = str(prov.get("gender") or "").strip().lower()
    if prov_gender in ("female", "male"):
        return True
    trig_parts = []
    anchor = item.get("primary_anchor")
    if isinstance(anchor, str) and anchor.strip():
        trig_parts.append(anchor)
    for key in ("triggers", "author_triggers", "selected_triggers", "all_triggers"):
        vals = item.get(key)
        if isinstance(vals, list):
            for t in vals:
                if isinstance(t, str):
                    trig_parts.append(t)
                elif isinstance(t, dict) and isinstance(t.get("tag"), str):
                    trig_parts.append(t["tag"])
    trig_blob = " ".join(trig_parts).lower()
    if re.search(r"\b(1girl|1boy|solo)\b", trig_blob):
        return True
    if cls_low in ("style/aesthetic", "style"):
        return False
    name = str(item.get("name") or item.get("file") or "").lower()
    ltype = str(item.get("type") or "").lower()
    if ltype == "style" or re.search(r"style|aesthetic|art|concept|detail|lighting|realism|photo", name):
        return False
    if ltype == "character" or re.search(r"char|character|waifu|girl|boy|person|cosplay", name):
        return True
    return False
