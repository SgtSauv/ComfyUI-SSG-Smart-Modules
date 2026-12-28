# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/prompt_compiler_engine.py
# Status: Standalone, Dialect-Aware, Selector-First Prompt Compiler Engine
#         for both Run Mode and Design Mode.
# ==========================================================================

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    from ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import SSG_MODEL_MATRIX, get_model_family_spec
    except ImportError:
        SSG_MODEL_MATRIX = {}

        def get_model_family_spec(_key: str):
            return None

try:
    from ssg_prompt_core import SSG_BACKEND_BUS
except ImportError:
    try:
        from data.core.ssg_prompt_core import SSG_BACKEND_BUS
    except ImportError:
        SSG_BACKEND_BUS = {}

_DECKS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "decks")
)
_GLOBAL_CANVAS_FILE = "deck_global_canvas.json"
_CATFISHIN_FILES = ("catfish_01_optics.json", "catfish_03_micro_exp.json")

_LIP_SECTION_TO_WIDGET: Dict[str, str] = {
    "base_mediums": "base_medium",
    "framing_ratios": "aspect_ratio",
    "shot_framing": "shot_framing",
    "vantage_composition": "camera_angle",
    "lens_aperture": "lens_aperture",
}
_WIDGET_TO_LIP_SECTION: Dict[str, str] = {v: k for k, v in _LIP_SECTION_TO_WIDGET.items()}

_DIT_PROSE_TOKENS = (
    "flux", "qwen", "krea", "chroma", "sd3", "z_image", "zimage",
    "ideogram", "hunyuan", "lumina", "sana", "wan", "ltx", "mochi", "cogvideo",
)
_BOORU_TAG_TOKENS = (
    "illustrious", "ilxl", "noobai", "noob", "animagine", "pony",
    "wainsfw", "hassaku", "rouwei", "chenkin", "janku",
)

_WEIGHT_PAREN_RE = re.compile(r"\(\s*([^():]+?)\s*:\s*[0-9.]+\s*\)")
_EMPTY_PARENS_RE = re.compile(r"\(\s*\)")
_BOORU_QUALITY_NOISE_RE = re.compile(
    r"\b(?:score_\d+(?:_up)?|source_[a-z0-9_]+|rating_[a-z0-9_]+|"
    r"masterpiece|best\s+quality|high\s+quality|worst\s+quality|low\s+quality|"
    r"absurdres|highres|newest|very\s+aesthetic|amazing\s+quality)\b",
    re.IGNORECASE,
)
_RATIO_BRACKET_RE = re.compile(r"\[\s*\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?\s*\]")
_UNDERSCORE_TAG_RE = re.compile(r"\b([a-z0-9]+)_([a-z0-9_]+)\b")

_SELECTOR_SYNONYM_RULES: Dict[str, List[Tuple[str, str]]] = {
    "base_mediums": [
        (r"\b(?:photo\s*realistic|photorealism|analog\s+photo(?:graph)?|raw\s+photo(?:graph)?|real\s+photo|dslr\s+photo|film\s+still|35mm\s+photo|hyper\s*realistic\s+photo)\b", "medium_photorealistic"),
        (r"\b(?:semi[\s-]*realistic|3d\s+render|3d\s+cg|cgi\s+render|unreal\s+engine|blender\s+render|ray\s*traced|2\.5d)\b", "medium_semirealistic_3d"),
        (r"\b(?:anime\s+illustration|anime\s+style|anime|cel[\s-]*shaded|cel[\s-]*shading|manga\s+style|illustrated|illustration)\b", "medium_anime_illustrated"),
        (r"\b(?:painterly|oil\s+painting|watercolor|impasto|gouache|fine\s+art\s+painting|graphic\s+novel|comic\s+book\s+art)\b", "medium_painterly_graphic"),
    ],
    "framing_ratios": [
        (r"\b1\s*:\s*1\b", "aspect_1_1"),
        (r"\b4\s*:\s*5\b", "aspect_4_5"),
        (r"\b3\s*:\s*4\b", "aspect_3_4"),
        (r"\b2\s*:\s*3\b", "aspect_2_3"),
        (r"\b9\s*:\s*16\b", "aspect_9_16"),
        (r"\b4\s*:\s*3\b", "aspect_4_3"),
        (r"\b3\s*:\s*2\b", "aspect_3_2"),
        (r"\b16\s*:\s*9\b", "aspect_16_9"),
        (r"\b1\.85\s*:\s*1\b", "aspect_1_85_1"),
        (r"\b2\.39\s*:\s*1\b", "aspect_2_39_1"),
        (r"\b21\s*:\s*9\b", "aspect_21_9"),
    ],
    "shot_framing": [
        (r"\b(?:extreme\s+close[\s-]*up|macro\s+shot|macro\s+close[\s-]*up|ecu)\b", "shot_extreme_closeup"),
        (r"\b(?:close[\s-]*up\s+portrait|headshot|head\s+and\s+shoulders|close[\s-]*up)\b", "shot_closeup_portrait"),
        (r"\b(?:tight\s+portrait|bust\s+portrait|chest[\s-]*up|bust\s+shot)\b", "shot_bust_chest_up"),
        (r"\b(?:medium\s+shot|waist[\s-]*up|upper\s+body|standard\s+medium)\b", "shot_waist_up_medium"),
        (r"\b(?:cowboy\s+shot|thighs?[\s-]*up|mid[\s-]*thigh)\b", "shot_cowboy_thighs_up"),
        (r"\b(?:full[\s-]*body|head[\s-]*to[\s-]*toe|full[\s-]*length)\b", "shot_full_body"),
        (r"\b(?:epic\s+wide|scenic\s+vista|sweeping\s+landscape|vast\s+landscape|distant\s+vista)\b", "shot_epic_distant_vista"),
        (r"\b(?:wide\s+establishing|cinematic\s+wide|wide\s+shot|establishing\s+shot)\b", "shot_wide_establishing"),
    ],
    "vantage_composition": [
        (r"\b(?:wide[\s-]*angle\s+(?:from\s+)?above|aerial\s+wide)\b", "vantage_wide_above"),
        (r"\b(?:wide[\s-]*angle\s+(?:from\s+)?below|worm'?s[\s-]*eye\s+wide)\b", "vantage_wide_below"),
        (r"\b(?:wide[\s-]*angle\s+head[\s-]*on|wide[\s-]*angle\s+eye[\s-]*level)\b", "vantage_wide_head_on"),
        (r"\b(?:top[\s-]*down|overhead|bird'?s[\s-]*eye|directly\s+from\s+above)\b", "vantage_top_down"),
        (r"\b(?:low[\s-]*angle|from\s+below|looking\s+up(?:ward)?|worm'?s[\s-]*eye|ground[\s-]*level\s+upward)\b", "vantage_low_angle"),
        (r"\b(?:high[\s-]*angle|from\s+above|looking\s+down(?:ward)?|elevated\s+angle)\b", "vantage_high_angle"),
        (r"\b(?:dutch\s+angle|tilted\s+(?:angle|frame|camera)|canted\s+(?:angle|framing))\b", "vantage_dutch_angle"),
        (r"\b(?:eye[\s-]*level|straight[\s-]*on)\b", "vantage_eye_level"),
    ],
    "lens_aperture": [
        (r"\b(?:24\s*mm(?:\s*f/?\d+(?:\.\d+)?)?)\b", "lens_24mm_f8"),
        (r"\b(?:35\s*mm(?:\s*f/?\d+(?:\.\d+)?)?)\b", "lens_35mm_f4"),
        (r"\b(?:50\s*mm(?:\s*f/?\d+(?:\.\d+)?)?)\b", "lens_50mm_f2"),
        (r"\b(?:85\s*mm(?:\s*f/?\d+(?:\.\d+)?)?|portrait\s+lens)\b", "lens_85mm_f1_4"),
        (r"\b(?:135\s*mm(?:\s*f/?\d+(?:\.\d+)?)?|telephoto\s+lens|heavy\s+bokeh)\b", "lens_135mm_f2"),
    ],
}

_DECK_CACHE: Dict[str, Tuple[Tuple[Tuple[str, float], ...], Dict[str, Any]]] = {}
def _load_json_safe(filename: str) -> Dict[str, Any]:
    path = os.path.join(_DECKS_DIR, filename)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _deck_sig(filenames: Tuple[str, ...]) -> Tuple[Tuple[str, float], ...]:
    out: List[Tuple[str, float]] = []
    for fn in filenames:
        p = os.path.join(_DECKS_DIR, fn)
        try:
            mt = float(os.path.getmtime(p)) if os.path.isfile(p) else -1.0
        except OSError:
            mt = -1.0
        out.append((fn, mt))
    return tuple(out)


def load_global_canvas_selectors() -> Dict[str, Any]:
    """Loads Global Canvas selector definitions & token sets from deck_global_canvas.json."""
    sig = _deck_sig((_GLOBAL_CANVAS_FILE,))
    cached = _DECK_CACHE.get("global_canvas")
    if cached and cached[0] == sig:
        return cached[1]
    raw = _load_json_safe(_GLOBAL_CANVAS_FILE)
    sections: Dict[str, Dict[str, Any]] = {}
    cards_by_id: Dict[str, Dict[str, Any]] = {}
    for sec in (raw.get("sections") or []):
        if not isinstance(sec, dict):
            continue
        sec_id = str(sec.get("section_id") or "").strip()
        if not sec_id:
            continue
        cards: List[Dict[str, Any]] = []
        for c in (sec.get("cards") or []):
            if not isinstance(c, dict):
                continue
            cid = str(c.get("card_id") or c.get("id") or "").strip()
            if not cid:
                continue
            tokens = c.get("tokens") if isinstance(c.get("tokens"), dict) else {}
            entry = {
                "card_id": cid,
                "label": str(c.get("label") or cid).strip(),
                "section_id": sec_id,
                "widget_name": _LIP_SECTION_TO_WIDGET.get(sec_id, sec_id),
                "aspect_ratio": str(c.get("aspect_ratio") or "").strip(),
                "tokens": {str(k): str(v) for k, v in tokens.items() if isinstance(v, str)},
            }
            cards.append(entry)
            cards_by_id[cid] = entry
        sections[sec_id] = {
            "section_id": sec_id,
            "widget_name": _LIP_SECTION_TO_WIDGET.get(sec_id, sec_id),
            "label": str(sec.get("section_label") or sec_id),
            "cards": cards,
        }
    catalog = {"sections": sections, "cards_by_id": cards_by_id}
    _DECK_CACHE["global_canvas"] = (sig, catalog)
    return catalog


def _load_catfishin_card_tokens() -> Dict[str, Dict[str, str]]:
    """Loads Catfishin' card token maps for chip-dedupe checks."""
    sig = _deck_sig(_CATFISHIN_FILES)
    cached = _DECK_CACHE.get("catfishin_tokens")
    if cached and cached[0] == sig:
        return cached[1]
    out: Dict[str, Dict[str, str]] = {}
    for fn in _CATFISHIN_FILES:
        raw = _load_json_safe(fn)
        for sec in (raw.get("sections") or []):
            if not isinstance(sec, dict):
                continue
            for c in (sec.get("cards") or []):
                if not isinstance(c, dict):
                    continue
                cid = str(c.get("card_id") or c.get("id") or "").strip()
                toks = c.get("tokens") if isinstance(c.get("tokens"), dict) else {}
                if cid and toks:
                    out[cid] = {str(k): str(v) for k, v in toks.items() if isinstance(v, str)}
    _DECK_CACHE["catfishin_tokens"] = (sig, out)
    return out


def classify_prompt_dialect(family_key: str = "", dialect_hint: str = "") -> Dict[str, Any]:
    """Authoritatively determines prompt dialect from SSG_MODEL_MATRIX + family/dialect hints."""
    fam = str(family_key or "sdxl_base").strip().lower()
    d_hint = str(dialect_hint or "").strip().lower()
    spec = get_model_family_spec(fam)
    spec_dial = str(getattr(spec, "prompt_dialect", "") or "").lower()
    spec_weights = getattr(spec, "prompt_weighting_supported", None)
    combined_dial = f"{d_hint} {spec_dial}".strip()

    is_pony = "pony" in fam or "score" in combined_dial
    is_booru = is_pony or any(tok in fam for tok in _BOORU_TAG_TOKENS) or any(
        tok in combined_dial for tok in ("danbooru", "booru")
    )
    is_dit = (not is_booru) and (
        any(tok in fam for tok in _DIT_PROSE_TOKENS)
        or "natural" in combined_dial
        or (spec_weights is False)
    )

    if is_pony:
        return {
            "family_key": fam, "dialect_key": "PONY", "style": "pony_booru",
            "supports_weights": True, "is_booru": True, "is_pony": True, "is_dit": False,
            "quality_prefix": "score_9, score_8_up, score_7_up",
            "negative_default": "score_6, score_5, score_4, worst quality, low quality, blurry, bad anatomy",
        }
    if is_booru:
        return {
            "family_key": fam, "dialect_key": "BOORU", "style": "illustrious_booru",
            "supports_weights": True, "is_booru": True, "is_pony": False, "is_dit": False,
            "quality_prefix": "masterpiece, best quality, absurdres",
            "negative_default": "worst quality, low quality, blurry, jpeg artifacts, bad anatomy, watermark",
        }
    if is_dit:
        return {
            "family_key": fam, "dialect_key": "NATURAL", "style": "dit_prose",
            "supports_weights": False, "is_booru": False, "is_pony": False, "is_dit": True,
            "quality_prefix": "", "negative_default": "",
        }
    return {
        "family_key": fam, "dialect_key": "STANDARD", "style": "sdxl_hybrid",
        "supports_weights": True, "is_booru": False, "is_pony": False, "is_dit": False,
        "quality_prefix": "best quality, sharp focus",
        "negative_default": "low quality, blurry, bad anatomy, bad hands",
    }
def collect_active_lora_triggers_from_context(
    bus_snap: Optional[Dict[str, Any]] = None,
    graph_context: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Collects active LoRA trigger phrases across bus stacks and canvas roster."""
    snap = bus_snap if isinstance(bus_snap, dict) else {}
    gctx = graph_context if isinstance(graph_context, dict) else {}
    entries: List[Any] = []
    for k in ("lora_stack", "regional_lora_stack", "detailer_lora_stack"):
        entries.extend(snap.get(k) or [])
    entries.extend(gctx.get("lora_roster") or [])
    triggers: List[str] = []
    seen = set()

    def _add(val: Any) -> None:
        if isinstance(val, (list, tuple, set)):
            for item in val:
                _add(item)
            return
        for part in str(val or "").split(","):
            clean = part.strip(" ,;")
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                triggers.append(clean)

    for item in entries:
        if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
            continue
        if item.get("selected_triggers"):
            _add(item.get("selected_triggers"))
        if item.get("primary_anchor"):
            _add(item.get("primary_anchor"))
        if not item.get("selected_triggers"):
            _add(item.get("triggers") or item.get("author_triggers"))
    return triggers


def collect_chip_emitted_phrases(
    lip_selections: Optional[Dict[str, str]] = None,
    catfishin_card_ids: Optional[List[str]] = None,
) -> List[str]:
    """Collects all tag/phrase fragments already emitted by active Lip Service / Catfishin' chips."""
    phrases: List[str] = []
    seen = set()

    def _push_blob(blob: str) -> None:
        clean_blob = _RATIO_BRACKET_RE.sub("", str(blob or ""))
        for part in clean_blob.split(","):
            seg = re.sub(r"\s{2,}", " ", part).strip(" ,;.")
            norm = seg.lower()
            if len(seg) >= 3 and norm not in seen:
                seen.add(norm)
                phrases.append(seg)

    cards_by_id = load_global_canvas_selectors().get("cards_by_id") or {}
    for cid in (lip_selections or {}).values():
        if not cid or cid == "lens_none":
            continue
        card = cards_by_id.get(str(cid))
        if card:
            for tok_val in (card.get("tokens") or {}).values():
                _push_blob(tok_val)

    if catfishin_card_ids:
        cf_tokens = _load_catfishin_card_tokens()
        for cid in catfishin_card_ids:
            tok_map = cf_tokens.get(str(cid))
            if tok_map:
                for tok_val in tok_map.values():
                    _push_blob(tok_val)
    return phrases


def _strip_phrases_from_text(text: str, phrases: List[str]) -> Tuple[str, List[str]]:
    """Removes weighted or plain occurrences of target phrases cleanly without wrecking punctuation."""
    cleaned = str(text or "").strip()
    if not cleaned or not phrases:
        return cleaned, []
    unique: List[str] = []
    seen = set()
    for p in phrases:
        c = str(p or "").strip(" ,;.")
        if c and c.lower() not in seen:
            seen.add(c.lower())
            unique.append(c)
    unique.sort(key=len, reverse=True)
    removed: List[str] = []
    for phrase in unique:
        esc = re.escape(phrase)
        pat_w = re.compile(rf"(?:^|(?<=[\s,;(]))\(\s*{esc}\s*:\s*[0-9.]+\s*\)(?=$|[\s,;.)!?])", re.IGNORECASE)
        pat_p = re.compile(rf"(?:^|(?<=[\s,;(])){esc}(?=$|[\s,;.)!?])", re.IGNORECASE)
        next_txt, n1 = pat_w.subn("", cleaned)
        next_txt, n2 = pat_p.subn("", next_txt)
        if (n1 + n2) > 0:
            cleaned = next_txt
            removed.append(phrase)
    if removed:
        cleaned = _EMPTY_PARENS_RE.sub("", cleaned)
        cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+([,.;!?])", r"\1", cleaned).strip(" ,;")
    return cleaned, removed
def extract_selector_intents(
    raw_text: str,
    existing_selectors: Optional[Dict[str, str]] = None,
    replace_selectors: bool = False,
) -> Tuple[Dict[str, str], Dict[str, str], str, List[str]]:
    """Routes matching camera/medium/framing/lens intent in `raw_text` to Global Canvas selector IDs."""
    text = str(raw_text or "").strip()
    catalog = load_global_canvas_selectors()
    cards_by_id = catalog.get("cards_by_id") or {}

    effective: Dict[str, str] = {}
    for k, v in (existing_selectors or {}).items():
        if not v or str(v).lower() in ("none", "lens_none"):
            continue
        sec_id = _WIDGET_TO_LIP_SECTION.get(k, k)
        if sec_id not in _LIP_SECTION_TO_WIDGET:
            continue
        if v in cards_by_id:
            effective[sec_id] = v
        else:
            for c in ((catalog["sections"].get(sec_id) or {}).get("cards") or []):
                if c["label"].lower() == str(v).strip().lower():
                    effective[sec_id] = c["card_id"]
                    break

    to_apply: Dict[str, str] = {}
    routed_notes: List[str] = []
    cleaned = text

    for sec_id, rules in _SELECTOR_SYNONYM_RULES.items():
        already_set = effective.get(sec_id)
        for pattern, card_id in rules:
            if card_id not in cards_by_id:
                continue
            if not re.search(pattern, cleaned, flags=re.IGNORECASE):
                continue
            if already_set and not replace_selectors and already_set != card_id:
                routed_notes.append(f"kept existing {sec_id}='{cards_by_id[already_set]['label']}' (user selection respected)")
                break
            to_apply[sec_id] = card_id
            effective[sec_id] = card_id
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
            routed_notes.append(f"{sec_id} -> {cards_by_id[card_id]['label']}")
            break

    if cleaned != text:
        cleaned = _EMPTY_PARENS_RE.sub("", cleaned)
        cleaned = re.sub(r"\b(?:shot\s+with\s+a?|captured\s+(?:with|on|at)\s+a?|in\s+a?|using\s+a?)\s*(?=[,.;!?]|$)", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+([,.;!?])", r"\1", cleaned).strip(" ,;")

    return to_apply, effective, cleaned, routed_notes


def format_prompt_for_dialect(
    text: str,
    dialect_info: Dict[str, Any],
    *,
    is_negative: bool = False,
    auto_quality: bool = False,
    preserve_tokens: Optional[List[str]] = None,
) -> str:
    """Formats prompt text strictly for the active model family dialect."""
    raw = str(text or "").strip()
    if is_negative and dialect_info.get("is_dit"):
        return ""
    if not raw:
        return ""

    if dialect_info.get("is_dit"):
        clean = _WEIGHT_PAREN_RE.sub(r"\1", raw)
        clean = _BOORU_QUALITY_NOISE_RE.sub("", clean)
        placeholders: Dict[str, str] = {}
        for idx, tok in enumerate(preserve_tokens or []):
            if tok and tok.lower() in clean.lower():
                ph = f"__SSGKEEP{idx}__"
                placeholders[ph] = tok
                clean = re.sub(re.escape(tok), ph, clean, flags=re.IGNORECASE)
        clean = _UNDERSCORE_TAG_RE.sub(lambda m: f"{m.group(1)} {m.group(2).replace('_', ' ')}", clean)
        clean = re.sub(r"\s*,\s*,+", ", ", clean)
        parts = [p.strip(" ,.") for p in clean.split(",") if p.strip(" ,.")]
        sentence = ", ".join(parts)
        if sentence:
            sentence = sentence[0].upper() + sentence[1:]
            if not sentence.endswith((".", "!", "?")):
                sentence += "."
        for ph, tok in placeholders.items():
            sentence = sentence.replace(ph, tok)
        return sentence

    if dialect_info.get("is_booru"):
        clean = re.sub(r"[.!?]+", ", ", raw)
        clean = re.sub(
            r"\b(?:a\s+photo\s+of|an\s+image\s+of|there\s+is|showing|captured\s+with)\b",
            "",
            clean,
            flags=re.IGNORECASE,
        )
        tags: List[str] = []
        seen = set()
        for seg in clean.split(","):
            t = re.sub(r"\s{2,}", " ", seg).strip(" ,")
            if not t:
                continue
            low = t.lower()
            if dialect_info.get("is_pony") and not is_negative and not low.startswith(("score_", "source_", "rating_")):
                wm = re.match(r"^(\(+)([^:()]+)(:[0-9.]+)?(\)+)$", t)
                if wm:
                    t = f"{wm.group(1)}{wm.group(2).strip().replace(' ', '_')}{wm.group(3) or ''}{wm.group(4)}"
                else:
                    t = t.replace(" ", "_")
            key = t.lower()
            if key not in seen:
                seen.add(key)
                tags.append(t)
        if auto_quality and not is_negative and dialect_info.get("quality_prefix"):
            q_parts = [q.strip() for q in dialect_info["quality_prefix"].split(",") if q.strip()]
            existing_low = {t.lower() for t in tags}
            tags = [q for q in q_parts if q.lower() not in existing_low] + tags
        return ", ".join(tags)

    cleaned = re.sub(r"\s*,\s*,+", ", ", raw)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;")
    if auto_quality and not is_negative and dialect_info.get("quality_prefix"):
        q_parts = [q.strip() for q in dialect_info["quality_prefix"].split(",") if q.strip()]
        existing_low = {seg.strip().lower() for seg in cleaned.split(",") if seg.strip()}
        prefix = [q for q in q_parts if q.lower() not in existing_low]
        if prefix:
            cleaned = ", ".join(prefix) + (f", {cleaned}" if cleaned else "")
    return cleaned
def _build_widget_labels_for_selectors(selectors: Dict[str, str]) -> Dict[str, str]:
    cards_by_id = load_global_canvas_selectors().get("cards_by_id") or {}
    return {
        widget_name: cards_by_id[selectors[sec_id]]["label"]
        for sec_id, widget_name in _LIP_SECTION_TO_WIDGET.items()
        if selectors.get(sec_id) in cards_by_id
    }


def _build_sync_payload(
    *,
    lane: int,
    dialect_info: Dict[str, Any],
    final_pos: str,
    final_neg: Optional[str],
    final_regional: Dict[str, str],
    selector_updates: Dict[str, str],
    effective_selectors: Dict[str, str],
    widget_labels: Dict[str, str],
    force_overwrite: bool,
    apply_to_bus: bool,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]:
    cards_by_id = load_global_canvas_selectors().get("cards_by_id") or {}
    selector_labels = [cards_by_id[cid]["label"] for cid in selector_updates.values() if cid in cards_by_id]
    actions: List[Dict[str, Any]] = []
    if selector_updates:
        actions.append({
            "type": "set_lip_service_chips",
            "selections": dict(selector_updates),
            "labels": selector_labels,
            "sync_deck_config": True,
        })
    prompt_act: Dict[str, Any] = {
        "type": "set_lip_prompt",
        "force_overwrite": bool(force_overwrite),
        "sync_deck_config": True,
    }
    if final_pos:
        prompt_act["positive"] = final_pos
    if final_neg is not None:
        prompt_act["negative"] = final_neg
    if final_regional:
        prompt_act["regional"] = dict(final_regional)
    if any(k in prompt_act for k in ("positive", "negative", "regional")):
        actions.append(prompt_act)

    bus_patch: Dict[str, Any] = {
        "active_dialect": dialect_info["dialect_key"],
        "family_key": dialect_info["family_key"],
        "lip_service_selectors": dict(effective_selectors),
        "selector_widgets": dict(widget_labels),
    }
    if final_pos:
        bus_patch["positive_prompt"] = final_pos
    if final_neg is not None:
        bus_patch["negative_prompt"] = final_neg
    if apply_to_bus and isinstance(SSG_BACKEND_BUS, dict):
        lane_dict = SSG_BACKEND_BUS.setdefault(int(lane), {})
        if isinstance(lane_dict, dict):
            p_bus = lane_dict.setdefault("prompting", {})
            if isinstance(p_bus, dict):
                p_bus.update(bus_patch)

    deck_config_patch = {
        "active_dialect": dialect_info["dialect_key"],
        "upstream_family": dialect_info["family_key"],
        "compiled_positive": final_pos,
        "compiled_negative": final_neg if final_neg is not None else "",
        "selectors": dict(effective_selectors),
        "widget_labels": dict(widget_labels),
    }
    return actions, bus_patch, deck_config_patch
def compile_prompt_bundle(
    positive_text: str = "",
    *,
    negative_text: Optional[str] = None,
    regional_prompts: Optional[Dict[str, str]] = None,
    family_key: str = "",
    dialect_hint: str = "",
    lane: int = 1,
    bus_snap: Optional[Dict[str, Any]] = None,
    graph_context: Optional[Dict[str, Any]] = None,
    existing_selectors: Optional[Dict[str, str]] = None,
    catfishin_card_ids: Optional[List[str]] = None,
    replace_selectors: bool = False,
    force_overwrite: bool = False,
    auto_quality: bool = False,
    apply_to_bus: bool = False,
) -> Dict[str, Any]:
    """
    Selector-first, dialect-aware prompt compiler usable by both Run Mode and Design Mode.
    Drives Global Canvas selectors directly, deduplicates LoRA triggers & active chips,
    enforces model dialect, respects existing choices & Generator Lock, and returns
    two-way UI sync actions for `deck_config` / `SSG_BACKEND_BUS`.
    """
    snap = bus_snap if isinstance(bus_snap, dict) else {}
    gctx = graph_context if isinstance(graph_context, dict) else {}
    bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
    prompting_bus = bus_lane.get("prompting") if isinstance(bus_lane, dict) and isinstance(bus_lane.get("prompting"), dict) else {}

    gen_armed = bool(
        snap.get("generator_armed") or gctx.get("generator_armed")
        or prompting_bus.get("generator_armed") or prompting_bus.get("is_armed")
    )
    if gen_armed and not force_overwrite:
        return {
            "ok": False, "generator_protected": True, "lane": int(lane),
            "error": "Lip Service Generator is ARMED (Hard Generator Protection blocked prompt compile overwrite).",
            "actions": [], "selector_updates": {}, "effective_selectors": dict(existing_selectors or {}),
            "positive": "", "negative": None, "regional": {},
        }

    eff_family = str(
        family_key or gctx.get("active_family") or snap.get("family_key")
        or prompting_bus.get("family_key") or "sdxl_base"
    ).strip()
    eff_dialect_hint = str(
        dialect_hint or gctx.get("active_dialect") or snap.get("dialect")
        or prompting_bus.get("active_dialect") or ""
    ).strip()
    dialect_info = classify_prompt_dialect(eff_family, eff_dialect_hint)

    merged_existing: Dict[str, str] = {}
    for src in (prompting_bus.get("lip_service_selectors"), gctx.get("lip_service_selectors"), existing_selectors):
        if isinstance(src, dict):
            for k, v in src.items():
                if v and str(v).lower() not in ("none", "lens_none"):
                    merged_existing[str(k)] = str(v)

    selector_updates, effective_selectors, routed_pos, routed_notes = extract_selector_intents(
        positive_text, existing_selectors=merged_existing, replace_selectors=replace_selectors,
    )
    active_triggers = collect_active_lora_triggers_from_context(snap, gctx)
    active_cf_cards = list(catfishin_card_ids or gctx.get("catfishin_card_ids") or [])
    chip_phrases = collect_chip_emitted_phrases(effective_selectors, active_cf_cards)

    deduped_pos, stripped_triggers = _strip_phrases_from_text(routed_pos, active_triggers)
    deduped_pos, stripped_chips = _strip_phrases_from_text(deduped_pos, chip_phrases)
    final_pos = format_prompt_for_dialect(deduped_pos, dialect_info, is_negative=False, auto_quality=auto_quality)

    final_neg: Optional[str] = None
    if negative_text is not None:
        final_neg = format_prompt_for_dialect(str(negative_text), dialect_info, is_negative=True, auto_quality=False)

    final_regional: Dict[str, str] = {}
    stripped_regional: Dict[str, List[str]] = {}
    if isinstance(regional_prompts, dict):
        for rk, rv in regional_prompts.items():
            if not isinstance(rv, str) or not rv.strip():
                continue
            rc, r_st = _strip_phrases_from_text(rv, active_triggers)
            rc, r_sc = _strip_phrases_from_text(rc, chip_phrases)
            if r_st or r_sc:
                stripped_regional[str(rk)] = r_st + r_sc
            fr = format_prompt_for_dialect(rc, dialect_info, is_negative=False, auto_quality=False)
            if fr:
                final_regional[str(rk)] = fr

    widget_labels = _build_widget_labels_for_selectors(effective_selectors)
    actions, bus_patch, deck_config_patch = _build_sync_payload(
        lane=lane, dialect_info=dialect_info, final_pos=final_pos, final_neg=final_neg,
        final_regional=final_regional, selector_updates=selector_updates,
        effective_selectors=effective_selectors, widget_labels=widget_labels,
        force_overwrite=force_overwrite, apply_to_bus=apply_to_bus,
    )
    cards_by_id = load_global_canvas_selectors().get("cards_by_id") or {}
    sel_labels = [cards_by_id[cid]["label"] for cid in selector_updates.values() if cid in cards_by_id]
    return {
        "ok": True, "generator_protected": False, "lane": int(lane),
        "dialect_info": dialect_info, "positive": final_pos, "negative": final_neg,
        "regional": final_regional, "selector_updates": selector_updates,
        "effective_selectors": effective_selectors, "widget_labels": widget_labels,
        "stripped_triggers": stripped_triggers, "stripped_chips": stripped_chips,
        "stripped_regional": stripped_regional, "routed_notes": routed_notes,
        "bus_patch": bus_patch, "deck_config_patch": deck_config_patch, "actions": actions,
        "summary": (
            f"Compiled for {dialect_info['family_key']} ({dialect_info['dialect_key']})"
            + (f" · selectors: {', '.join(sel_labels)}" if sel_labels else "")
            + (f" · deduped {len(stripped_triggers)} trigger(s)" if stripped_triggers else "")
            + (f" · deduped {len(stripped_chips)} chip tag(s)" if stripped_chips else "")
            + "."
        ),
    }
