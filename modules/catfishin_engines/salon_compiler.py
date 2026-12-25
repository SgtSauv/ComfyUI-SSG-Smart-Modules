# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/salon_compiler.py
# Status: JSON Deck Loader, Salon & Optics Token Compiler, Micro-Expression Slot A-D Engine & Heterochromia Prompt Resolver for SSG Catfishin'.
# ==========================================================================

import json
import os

from ssg_prompt_core import (
    get_expression_matrix,
    sanitize_prompt_tokens,
)

from .prompt_tokens import (
    EYE_AREA_TEXT_RE,
    EYE_OCCLUSION_RE,
)

def get_decks_dir(decks_dir=None):
    if decks_dir is None:
        suite_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.join(suite_root, "data", "decks")
    return decks_dir

def load_json_deck(filename, cache=None, decks_dir=None):
    target_cache = cache if isinstance(cache, dict) else {}
    if filename in target_cache:
        return target_cache[filename]

    target_path = os.path.join(get_decks_dir(decks_dir), filename)
    if os.path.exists(target_path):
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                target_cache[filename] = data
                return data
        except Exception as e:
            print(f"[SSG Catfishin' Error] Failed to read deck {filename}: {e}")

    target_cache[filename] = {}
    return target_cache[filename]

def extract_manual_chip_tokens(parsed_salon_cfg, is_tag_dialect=False, include_micro=True, load_deck_fn=None):
    """
    Extracts manual chip selections from salon_config['chip_state'] (or active slot's chip_state),
    separating micro-expression chips (catfish_03_micro_exp) from optics chips (catfish_01_optics).
    Returns (micro_tokens_str, optics_tokens_str, has_manual_micro_bool).
    """
    if not isinstance(parsed_salon_cfg, dict):
        return "", "", False
    chip_state = parsed_salon_cfg.get("chip_state")
    if not isinstance(chip_state, dict):
        active_slot = str(parsed_salon_cfg.get("active_slot") or "A")
        slots = parsed_salon_cfg.get("slots")
        if isinstance(slots, dict) and isinstance(slots.get(active_slot), dict):
            chip_state = slots[active_slot].get("chip_state")
    if not isinstance(chip_state, dict):
        return "", "", False
    selections = chip_state.get("selections")
    if not isinstance(selections, list) or not selections:
        return "", "", False

    dialect_key = "tag" if is_tag_dialect else "natural"
    _load_deck = load_deck_fn or load_json_deck
    micro_deck = _load_deck("catfish_03_micro_exp.json")
    optics_deck = _load_deck("catfish_01_optics.json")
    eye_map = parsed_salon_cfg.get("optics_eye_map") if isinstance(parsed_salon_cfg.get("optics_eye_map"), dict) else {}

    def _find_card(deck, cid):
        for sec in deck.get("sections", []):
            sec_id = sec.get("section_id", "")
            for card in sec.get("cards", []):
                if card.get("card_id") == cid:
                    return sec_id, card
        return None, None

    micro_parts = []
    optics_parts = []
    for sel in selections:
        if not isinstance(sel, dict):
            continue
        cid = str(sel.get("card_id") or "").strip()
        if not cid:
            continue
        _m_sec, m_card = _find_card(micro_deck, cid)
        if m_card is not None:
            if include_micro:
                toks = m_card.get("tokens", {})
                t = str(toks.get(dialect_key) or toks.get("prose") or sel.get("token") or "").strip()
                if t:
                    micro_parts.append(t)
            continue
        o_sec, o_card = _find_card(optics_deck, cid)
        if o_card is not None:
            if o_sec == "iris_master_pigments" and cid in eye_map:
                continue
            toks = o_card.get("tokens", {})
            t = str(toks.get(dialect_key) or toks.get("prose") or sel.get("token") or "").strip()
            if t:
                optics_parts.append(t)

    return sanitize_prompt_tokens(micro_parts), sanitize_prompt_tokens(optics_parts), bool(micro_parts)

def lookup_card_token(deck, section_id, card_id, dialect_key):
    for sec in deck.get("sections", []):
        if sec.get("section_id") == section_id:
            for card in sec.get("cards", []):
                if card.get("card_id") == card_id:
                    tokens = card.get("tokens", {})
                    return tokens.get(dialect_key) or tokens.get("tag", "")
    return ""

def lookup_salon_token(deck, style_id, dialect_key):
    for st in deck.get("stations", []):
        for sty in st.get("styles", []):
            if sty.get("style_id") == style_id:
                tokens = sty.get("tokens", {})
                return tokens.get(dialect_key) or tokens.get("tag", "")
        for card in st.get("cards", []):
            if card.get("card_id") == style_id:
                tokens = card.get("tokens", {})
                return tokens.get(dialect_key) or tokens.get("tag", "")
    return ""

def is_salon_station_active(st_val):
    if isinstance(st_val, dict):
        return any(str(st_val.get(k) or "").strip() for k in ("style", "color", "finish"))
    if isinstance(st_val, str):
        return bool(st_val.strip())
    return False

def has_active_salon_cosmetics(parsed_salon_cfg, station_active_fn=None):
    if not isinstance(parsed_salon_cfg, dict):
        return False

    custom_pos = parsed_salon_cfg.get("custom_positive")
    if isinstance(custom_pos, str) and custom_pos.strip():
        return True

    eye_map = parsed_salon_cfg.get("optics_eye_map")
    if isinstance(eye_map, dict) and any(str(k or "").strip() for k in eye_map.keys()):
        return True

    salon_state = parsed_salon_cfg.get("salon_state")
    if isinstance(salon_state, dict):
        for st_key in ("eyeliner", "eyeshadow", "blush", "lipstick"):
            if (station_active_fn or is_salon_station_active)(salon_state.get(st_key)):
                return True
        comp = salon_state.get("complexion")
        if isinstance(comp, str) and comp.strip():
            return True
        for list_key in ("accents", "piercings", "visages"):
            val = salon_state.get(list_key)
            if isinstance(val, list) and any(str(x or "").strip() for x in val):
                return True
            if isinstance(val, str) and val.strip():
                return True

    active_styles = parsed_salon_cfg.get("active_styles")
    if isinstance(active_styles, list) and any(str(x or "").strip() for x in active_styles):
        return True

    return False

def collect_salon_card_blobs(salon_state, keys=("accents", "visages"), load_deck_fn=None):
    blobs = []
    if not isinstance(salon_state, dict):
        return blobs
    salon_deck = (load_deck_fn or load_json_deck)("catfish_02_salon.json")
    card_map = {}
    for st in salon_deck.get("stations", []):
        for card in st.get("cards", []):
            cid = card.get("card_id")
            if cid:
                card_map[cid] = card
    for key in keys:
        raw_items = salon_state.get(key)
        items = raw_items if isinstance(raw_items, list) else ([raw_items] if isinstance(raw_items, str) else [])
        for item_id in items:
            clean_id = str(item_id or "").strip()
            if not clean_id:
                continue
            blobs.append(clean_id)
            card = card_map.get(clean_id)
            if isinstance(card, dict):
                if card.get("label"):
                    blobs.append(str(card["label"]))
                toks = card.get("tokens", {})
                if isinstance(toks, dict):
                    for tval in toks.values():
                        if isinstance(tval, str) and tval.strip():
                            blobs.append(tval)
    return blobs

def has_eye_occlusion_or_override(parsed_salon_cfg, compiled_positive="", collect_blobs_fn=None):
    if isinstance(parsed_salon_cfg, dict):
        eye_map = parsed_salon_cfg.get("optics_eye_map")
        if isinstance(eye_map, dict) and any(str(k or "").strip() for k in eye_map.keys()):
            return True
        salon_state = parsed_salon_cfg.get("salon_state")
        for blob in (collect_blobs_fn or collect_salon_card_blobs)(salon_state, ("accents", "visages")):
            if EYE_OCCLUSION_RE.search(blob):
                return True
        custom_pos = parsed_salon_cfg.get("custom_positive")
        if isinstance(custom_pos, str) and custom_pos.strip() and EYE_OCCLUSION_RE.search(custom_pos):
            return True
    if isinstance(compiled_positive, str) and compiled_positive.strip():
        if EYE_OCCLUSION_RE.search(compiled_positive):
            return True
    return False

def has_eye_area_cosmetics(parsed_salon_cfg, compiled_positive="", station_active_fn=None, collect_blobs_fn=None):
    if isinstance(parsed_salon_cfg, dict):
        salon_state = parsed_salon_cfg.get("salon_state")
        if isinstance(salon_state, dict):
            if (station_active_fn or is_salon_station_active)(salon_state.get("eyeliner")):
                return True
            if (station_active_fn or is_salon_station_active)(salon_state.get("eyeshadow")):
                return True
            for blob in (collect_blobs_fn or collect_salon_card_blobs)(salon_state, ("accents", "visages")):
                if EYE_AREA_TEXT_RE.search(blob):
                    return True
        custom_pos = parsed_salon_cfg.get("custom_positive")
        if isinstance(custom_pos, str) and custom_pos.strip() and EYE_AREA_TEXT_RE.search(custom_pos):
            return True
    if isinstance(compiled_positive, str) and compiled_positive.strip():
        if EYE_AREA_TEXT_RE.search(compiled_positive):
            return True
    return False

def compile_face_prompt(macro_expression, active_dialect="standard_prose", salon_config=None, load_deck_fn=None, lookup_card_fn=None, compile_salon_state_fn=None):
    dialect_low = str(active_dialect or "").strip().lower()
    is_tag_dialect = (
        dialect_low in ("tag_booru", "score_graph", "danbooru", "pony", "danbooru_tags", "score_syntax", "booru")
        or "booru" in dialect_low
        or "score" in dialect_low
        or "pony" in dialect_low
    )
    dialect_key = "tag" if is_tag_dialect else "natural"

    exp_matrix = get_expression_matrix()
    if not isinstance(exp_matrix, dict) or not exp_matrix.get("mappings"):
        exp_matrix = (load_deck_fn or load_json_deck)("expression_matrix.json")
    micro_deck = (load_deck_fn or load_json_deck)("catfish_03_micro_exp.json")

    mapping = exp_matrix.get("mappings", {}).get(macro_expression, {})

    brow_id = mapping.get("eyebrows", "brow_neutral_arched")
    eyelid_id = mapping.get("eyelids", "eyelid_relaxed_neutral")
    gaze_id = mapping.get("gaze", "gaze_direct_lock")
    mouth_id = mapping.get("mouth", "mouth_neutral_closed")
    tongue_id = mapping.get("tongue", "tongue_concealed")
    raw_accents = mapping.get("physiological_accents") or mapping.get("cosmetic_accents") or []
    phys_accents = raw_accents if isinstance(raw_accents, list) else [raw_accents]

    # Slot A: Eyebrow Kinematics
    slot_a_token = ""
    if brow_id != "brow_neutral_arched":
        slot_a_token = (lookup_card_fn or lookup_card_token)(micro_deck, "eyebrow_kinematics", brow_id, dialect_key)

    # Slot B: Eyelid Posture & Gaze Vector
    slot_b_parts = []
    if eyelid_id != "eyelid_relaxed_neutral":
        e_tok = (lookup_card_fn or lookup_card_token)(micro_deck, "eyelid_state", eyelid_id, dialect_key)
        if e_tok:
            slot_b_parts.append(e_tok)

    if gaze_id != "gaze_direct_lock":
        g_tok = (lookup_card_fn or lookup_card_token)(micro_deck, "gaze_direction", gaze_id, dialect_key)
        if g_tok:
            slot_b_parts.append(g_tok)

    slot_b_token = ", ".join(slot_b_parts) if dialect_key == "tag" else " ".join(slot_b_parts)

    # Slot C: Mouth & Tongue Articulation
    slot_c_parts = []
    if mouth_id != "mouth_neutral_closed":
        m_tok = (lookup_card_fn or lookup_card_token)(micro_deck, "mouth_articulation", mouth_id, dialect_key)
        if m_tok:
            slot_c_parts.append(m_tok)

    if tongue_id != "tongue_concealed":
        t_tok = (lookup_card_fn or lookup_card_token)(micro_deck, "tongue_kinematics", tongue_id, dialect_key)
        if t_tok:
            slot_c_parts.append(t_tok)

    slot_c_token = ", ".join(slot_c_parts) if dialect_key == "tag" else " ".join(slot_c_parts)

    # Slot D: Physiological Accents
    slot_d_parts = []
    for p_id in phys_accents:
        p_tok = (lookup_card_fn or lookup_card_token)(micro_deck, "physiological_accents", p_id, dialect_key)
        if p_tok:
            slot_d_parts.append(p_tok)

    slot_d_token = ", ".join(slot_d_parts) if dialect_key == "tag" else " ".join(slot_d_parts)

    # Cap Slot A-D micro-expression token budget without truncating user Salon cosmetics
    expr_assembled = [c.strip() for c in (slot_a_token, slot_b_token, slot_c_token, slot_d_token) if c and c.strip()]
    expr_prompt = ", ".join(expr_assembled)
    if expr_prompt:
        if dialect_key == "tag":
            chunks = [t.strip() for t in expr_prompt.split(",") if t.strip()]
            if len(chunks) > 8:
                chunks = chunks[:8]
            expr_prompt = ", ".join(chunks)
        else:
            words = expr_prompt.split()
            if len(words) > 50:
                expr_prompt = " ".join(words[:50])

    # Backend SSOT Salon & Optics Pass (replaces unused active_styles lookup)
    salon_token = ""
    if salon_config and isinstance(salon_config, dict):
        salon_token = (compile_salon_state_fn or compile_salon_state_tokens)(salon_config, is_tag_dialect=is_tag_dialect)

    return sanitize_prompt_tokens([expr_prompt, salon_token])

def extract_salon_item_token(item_obj, is_tag_dialect=False):
    if not isinstance(item_obj, dict):
        return ""
    toks = item_obj.get("tokens", {})
    if not isinstance(toks, dict):
        return ""
    if is_tag_dialect:
        return str(toks.get("tag") or toks.get("prose") or toks.get("natural") or "").strip()
    return str(toks.get("natural") or toks.get("prose") or toks.get("tag") or "").strip()

def compile_salon_station_phrase(salon_deck, st_key, st_state, is_tag_dialect=False, extract_item_fn=None):
    if not st_state:
        return ""
    stations = salon_deck.get("stations", []) if isinstance(salon_deck, dict) else []
    target_station_id = f"station_{st_key}"
    station_obj = None
    for st in stations:
        if st.get("station_id") == target_station_id:
            station_obj = st
            break

    def _find_in_station(list_name, id_field, target_id):
        if not target_id:
            return None
        if isinstance(station_obj, dict):
            for entry in station_obj.get(list_name, []):
                if entry.get(id_field) == target_id:
                    return entry
        for st in stations:
            for entry in st.get(list_name, []):
                if entry.get(id_field) == target_id:
                    return entry
        return None

    if isinstance(st_state, str):
        s_obj = _find_in_station("styles", "style_id", st_state.strip())
        return (extract_item_fn or extract_salon_item_token)(s_obj, is_tag_dialect=is_tag_dialect)

    if not isinstance(st_state, dict):
        return ""

    s_obj = _find_in_station("styles", "style_id", st_state.get("style"))
    c_obj = _find_in_station("palette", "id", st_state.get("color"))
    f_obj = _find_in_station("finishes", "id", st_state.get("finish"))
    if not s_obj and not c_obj and not f_obj:
        return ""

    if not is_tag_dialect:
        color_str = (extract_item_fn or extract_salon_item_token)(c_obj, is_tag_dialect=False)
        style_str = (extract_item_fn or extract_salon_item_token)(s_obj, is_tag_dialect=False) or ("lipstick" if st_key == "lipstick" else st_key)
        finish_str = (extract_item_fn or extract_salon_item_token)(f_obj, is_tag_dialect=False)
        phrase = f"{color_str} {style_str}" if (color_str and style_str) else (style_str or color_str)
        if finish_str:
            phrase = f"{phrase} {finish_str}"
        return phrase.strip()

    tag_parts = [
        tok for tok in (
            (extract_item_fn or extract_salon_item_token)(c_obj, is_tag_dialect=True),
            (extract_item_fn or extract_salon_item_token)(s_obj, is_tag_dialect=True),
            (extract_item_fn or extract_salon_item_token)(f_obj, is_tag_dialect=True),
        ) if tok
    ]
    return ", ".join(tag_parts)

def compile_salon_state_tokens(salon_config, is_tag_dialect=False, load_deck_fn=None, lookup_card_fn=None, extract_item_fn=None, compile_station_fn=None):
    if not isinstance(salon_config, dict):
        return ""

    salon_deck = (load_deck_fn or load_json_deck)("catfish_02_salon.json")
    optics_deck = (load_deck_fn or load_json_deck)("catfish_01_optics.json")
    dialect_key = "tag" if is_tag_dialect else "natural"
    tokens = []

    eye_map = salon_config.get("optics_eye_map")
    if isinstance(eye_map, dict) and eye_map:
        for card_id, side in eye_map.items():
            cid = str(card_id or "").strip()
            if not cid:
                continue
            tok = (lookup_card_fn or lookup_card_token)(optics_deck, "iris_master_pigments", cid, dialect_key)
            if not tok:
                for sec in optics_deck.get("sections", []):
                    tok = (lookup_card_fn or lookup_card_token)(optics_deck, sec.get("section_id"), cid, dialect_key)
                    if tok:
                        break
            if tok:
                s_up = str(side or "BOTH").upper()
                if s_up == "LEFT":
                    tokens.append(f"heterochromia, left eye {tok}" if is_tag_dialect else f"heterochromia with left eye {tok}")
                elif s_up == "RIGHT":
                    tokens.append(f"heterochromia, right eye {tok}" if is_tag_dialect else f"heterochromia with right eye {tok}")
                else:
                    tokens.append(tok)

    salon_state = salon_config.get("salon_state")
    if isinstance(salon_state, dict):
        card_lookup = {}
        for st in salon_deck.get("stations", []):
            for card in st.get("cards", []):
                cid = card.get("card_id")
                if cid:
                    card_lookup[cid] = card

        comp_id = salon_state.get("complexion")
        if isinstance(comp_id, str) and comp_id.strip():
            comp_tok = (extract_item_fn or extract_salon_item_token)(card_lookup.get(comp_id.strip()), is_tag_dialect=is_tag_dialect)
            if comp_tok:
                tokens.append(comp_tok)

        for st_key in ("eyeliner", "eyeshadow", "blush", "lipstick"):
            phrase = (compile_station_fn or compile_salon_station_phrase)(salon_deck, st_key, salon_state.get(st_key), is_tag_dialect=is_tag_dialect)
            if phrase:
                tokens.append(phrase)

        for list_key in ("accents", "piercings", "visages"):
            raw_list = salon_state.get(list_key)
            items = raw_list if isinstance(raw_list, list) else ([raw_list] if isinstance(raw_list, str) else [])
            for item_id in items:
                clean_id = str(item_id or "").strip()
                if not clean_id:
                    continue
                c_tok = (extract_item_fn or extract_salon_item_token)(card_lookup.get(clean_id), is_tag_dialect=is_tag_dialect)
                if c_tok:
                    tokens.append(c_tok)

    return sanitize_prompt_tokens(tokens)

def compile_salon_eye_tokens(salon_config, is_tag_dialect=False, include_optics=True, load_deck_fn=None, lookup_card_fn=None, compile_station_fn=None):
    if not isinstance(salon_config, dict):
        return ""
    salon_deck = (load_deck_fn or load_json_deck)("catfish_02_salon.json")
    tokens = []

    salon_state = salon_config.get("salon_state")
    if isinstance(salon_state, dict):
        for st_key in ("eyeliner", "eyeshadow"):
            phrase = (compile_station_fn or compile_salon_station_phrase)(salon_deck, st_key, salon_state.get(st_key), is_tag_dialect=is_tag_dialect)
            if phrase:
                tokens.append(phrase)

    if include_optics:
        eye_map = salon_config.get("optics_eye_map")
        if isinstance(eye_map, dict) and eye_map:
            optics_deck = (load_deck_fn or load_json_deck)("catfish_01_optics.json")
            dialect_key = "tag" if is_tag_dialect else "natural"
            for card_id in eye_map.keys():
                cid = str(card_id or "").strip()
                if not cid:
                    continue
                tok = (lookup_card_fn or lookup_card_token)(optics_deck, "iris_master_pigments", cid, dialect_key)
                if tok:
                    tokens.append(tok)

    return sanitize_prompt_tokens(tokens)

def resolve_heterochromia_eye_prompts(salon_config, active_dialect="standard_prose", load_deck_fn=None, lookup_card_fn=None):
    """
    Extracts separate Left/Right iris prompts if the user configured Left/Right
    heterochromia in Catfishin's Eyes & Optics tab.
    Returns dict {'left': str, 'right': str} or {}.
    """
    if not isinstance(salon_config, dict):
        return {}
    eye_map = salon_config.get("optics_eye_map", {})
    if not isinstance(eye_map, dict) or not eye_map:
        return {}

    dialect_key = "tag" if active_dialect in ["tag_booru", "score_graph", "DANBOORU", "PONY"] else "natural"
    optics_deck = (load_deck_fn or load_json_deck)("catfish_01_optics.json")
    side_prompts = {"left": [], "right": []}

    for card_id, side in eye_map.items():
        tok = (lookup_card_fn or lookup_card_token)(optics_deck, "iris_master_pigments", card_id, dialect_key)
        if not tok:
            continue
        s_up = str(side or "BOTH").upper()
        if s_up == "LEFT":
            side_prompts["left"].append(tok)
        elif s_up == "RIGHT":
            side_prompts["right"].append(tok)
        else:
            side_prompts["left"].append(tok)
            side_prompts["right"].append(tok)

    if not side_prompts["left"] and not side_prompts["right"]:
        return {}
    return {
        "left": ", ".join(side_prompts["left"]),
        "right": ", ".join(side_prompts["right"])
    }
