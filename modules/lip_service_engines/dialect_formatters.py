# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lip_service_engines/dialect_formatters.py
# Status: Ideogram 4.0 JSON, NewBie XML, Dialect Formatting, Prompt Sanitization, Sandpaper & Pass 0 Layout Helpers for SSG Lip Service.
# ==========================================================================

import json
import os
import random
import re

from ssg_prompt_core import (
    migrate_box_to_anchor_xy,
    derive_footprint_from_anchor_xy,
)
from .geometry_helpers import (
    _is_seated_pose_text,
    _is_horizontal_pose_text,
)


POSITION_TOKENS = {
    "Front": "facing forward",
    "3/4 L": "in three-quarter view, turned toward the left of frame",
    "3/4 R": "in three-quarter view, turned toward the right of frame",
    "Prof L": "in profile, facing toward the left of frame with defined jawline",
    "Prof R": "in profile, facing toward the right of frame with defined jawline",
    "Rear L": "captured from a three-quarter rear angle, glancing back over the left shoulder",
    "Rear R": "captured from a three-quarter rear angle, glancing back over the right shoulder",
    "Away": "turned completely away from the viewer, back to viewer, rear view"
}


_FRONT_OVERRIDE_SUPPRESS_RE = re.compile(
    r"\b(?:looking\s+(?:at\s+another|away|back|down|up|over\s+shoulder|to\s+the\s+side)|"
    r"facing\s+(?:each\s+other|away|left|right|partner|together)|profile|from\s+behind|rear\s+view|back\s+to\s+viewer|"
    r"embracing|hugging|kissing|cuddling|spooning|straddling|fighting|sparring|dueling|dancing|running|sprinting|"
    r"leaping|jumping|diving|lunging|swinging|climbing|reaching|pouring|serving|handing|whispering|chatting|"
    r"laughing\s+together|interacting|dynamic\s+pose|action\s+pose|mid[\s-]air|in\s+motion)\b",
    re.IGNORECASE,
)


_NSFW_WET_SKIN_EXCLUSION_RE = re.compile(
    r"\b(?:sweat(?:y|ing)?|wet|water|drenched|soaked|shower|rain|pool|bath|oil(?:ed|y)?|lotion|"
    r"glossy\s+skin|glistening\s+skin|saliva|drool|cum|semen|ejaculat(?:e|ion|ing)|creampie|facial|bukkake)\b",
    re.IGNORECASE,
)


def _flatten_theme_skin_corpus(obj, depth: int = 0) -> list:
    if depth > 3 or obj is None:
        return []
    if isinstance(obj, str):
        return [obj] if obj.strip() else []
    if isinstance(obj, (list, tuple)):
        out = []
        for item in obj:
            out.extend(_flatten_theme_skin_corpus(item, depth + 1))
        return out
    if isinstance(obj, dict):
        out = []
        meta_keys = (
            "theme_id", "label", "theme_name", "name", "title", "description",
            "summary", "category", "tags", "keywords", "environment", "thematic_note",
            "scenario", "selected_scenario", "roles", "role_1", "role_2", "role_3",
            "role_4", "natural", "booru", "prose", "tag", "prompt",
        )
        for k in meta_keys:
            if k in obj:
                out.extend(_flatten_theme_skin_corpus(obj.get(k), depth + 1))
        return out
    return []


def _should_inject_nsfw_matte_skin(
    is_nsfw: bool,
    combined_prompt_text: str,
    active_theme: dict | None = None,
) -> bool:
    """
    Default Matte / Dry Skin guardrail for NSFW prompts:
      - Returns False on SFW runs (SFW untouched).
      - When is_nsfw is True, inspects combined prompt text + active theme metadata
        against wet/sweat/oil/body-fluid terms; returns True only if none match.
    """
    if not bool(is_nsfw):
        return False
    corpus_parts = []
    if combined_prompt_text:
        corpus_parts.append(str(combined_prompt_text))
    if isinstance(active_theme, dict):
        corpus_parts.extend(_flatten_theme_skin_corpus(active_theme))
    full_corpus = " , ".join(p for p in corpus_parts if p)
    if _NSFW_WET_SKIN_EXCLUSION_RE.search(full_corpus):
        return False
    return True


def _resolve_box_position_token(pos_str: str, pose_text: str = "", is_multi_cast: bool = False, is_interactive_duo: bool = False) -> str:
    """
    Resolves optional box orientation tokens without forcing multi-cast action/interaction
    characters into rigid front-facing mugshots ('facing the viewer directly, front-on, looking at viewer').
    """
    if not pos_str or pos_str not in POSITION_TOKENS:
        return ""
    if pos_str == "Front":
        if is_interactive_duo:
            return ""
        if is_multi_cast:
            if pose_text and _FRONT_OVERRIDE_SUPPRESS_RE.search(str(pose_text)):
                return ""
            return "facing forward"
        return "facing forward, looking at viewer"
    return POSITION_TOKENS[pos_str]


STUNT_DOUBLES = {
    "stunt_male": {
        "booru_solo": "1boy, solo",
        "booru": "1boy",
        "prose": "a young man"
    },
    "stunt_female": {
        "booru_solo": "1girl, solo",
        "booru": "1girl",
        "prose": "a young woman"
    }
}


STUNT_VARIATION_POOLS = {
    "hair_colors": [
        "auburn", "platinum blonde", "jet black", "chestnut brown",
        "copper red", "ash brown", "silver-streaked"
    ],
    "hair_cuts_female": [
        "cropped bob", "long wavy hair", "high ponytail",
        "shoulder-length layered hair", "short textured crop", "swept bangs"
    ],
    "hair_cuts_male": [
        "short textured crop", "swept bangs", "shoulder-length layered hair",
        "cropped bob", "long wavy hair", "high ponytail"
    ],
    "eye_colors": [
        "emerald eyes", "amber eyes", "steel blue eyes",
        "warm hazel eyes", "dark brown eyes"
    ],
    "features": [
        "freckled cheeks", "sharp jawline", "athletic build",
        "slender frame", "tall stature", "soft features"
    ]
}


_DEPTH_CUE_EXISTING_RE = re.compile(r"\bin the (?:foreground|midground|background)\b", re.IGNORECASE)


def _is_valid_json_object_str(text: str) -> bool:
    raw = str(text or "").strip()
    if not raw.startswith("{"):
        return False
    try:
        parsed = json.loads(raw)
        return isinstance(parsed, dict)
    except Exception:
        return False


_IDEOGRAM_CAMERA_RE = re.compile(
    r"\b(?:\d+\s*mm|f/\d+(?:\.\d+)?|aperture|focal\s+length|lens|bokeh|depth\s+of\s+field|"
    r"dslr|mirrorless|35mm\s+film|medium\s+format|kodak|fujifilm|fuji|shutter|iso\s*\d+|"
    r"raw\s+photo(?:graph)?|candid\s+photo|wide[\s-]+angle|telephoto|prime\s+lens|macro\s+lens|"
    r"anamorphic|shot\s+on|photographed|exposure|eye[\s-]+level|low[\s-]+angle|high[\s-]+angle|"
    r"dutch\s+angle|top[\s-]+down|overhead\s+shot|camera\s+angle|shallow\s+dof|deep\s+dof)\b",
    re.IGNORECASE,
)


_IDEOGRAM_LIGHTING_RE = re.compile(
    r"\b(?:light|lighting|lit|sunlight|sunbeams|moonlight|neon|glow|glowing|golden\s+hour|"
    r"blue\s+hour|backlit|rim\s+light|chiaroscuro|ambient|shadows?|volumetric|god\s+rays|"
    r"candlelight|firelight|overcast|studio\s+light|softbox|fluorescent|lantern|lamp|"
    r"twilight|sunset|sunrise|dusk|dawn|spotlight|high[\s-]+key|low[\s-]+key|dramatic\s+contrast)\b",
    re.IGNORECASE,
)


_IDEOGRAM_ART_STYLE_RE = re.compile(
    r"\b(?:anime|illustrated|illustration|cel[\s-]+shad\w*|manga|lineart|2d\s+art|watercolor|"
    r"oil\s+paint\w*|gouache|impasto|painterly|brushstrokes?|acrylic|charcoal|sketch|ink\s+wash|"
    r"3d\s+render|cgi|unreal\s+engine|octane|blender|pixar|semi[\s-]+realistic|digital\s+paint\w*|"
    r"concept\s+art|comic\s+book|graphic\s+novel|matte\s+painting)\b",
    re.IGNORECASE,
)


_IDEOGRAM_QUALITY_BOILERPLATE_RE = re.compile(
    r"^(?:masterpiece|best\s+quality|ultra[\s-]+detailed|highres|8k(?:\s+uhd|\s+resolution)?|"
    r"4k|sharp\s+focus|highly\s+detailed|score_\d+(?:_up)?|source_\w+|rating_\w+)$",
    re.IGNORECASE,
)


_IDEOGRAM_SUBJECT_LEAD_RE = re.compile(
    r"\b(?:\d+(?:girl|boy)s?|solo|a\s+young\s+(?:woman|man)|two\s+(?:women|men|people)|"
    r"three\s+(?:women|men|people)|four\s+(?:women|men|people)|on\s+the\s+(?:left|right)|in\s+the\s+center)\b",
    re.IGNORECASE,
)


def _strip_ideogram_quotes(text: str) -> str:
    """Strip double quotes so Ideogram 4.0 never treats quoted phrases as literal text overlays."""
    s = str(text or "").replace('"', "").replace("\u201c", "").replace("\u201d", "")
    return re.sub(r"\s+", " ", s).strip(" ,;:")


def _resolve_ideogram4_medium(chosen_medium: str = "", style_blob: str = "") -> str:
    cm = str(chosen_medium or "").strip().lower()
    if cm == "medium_photorealistic":
        return "photograph"
    if cm == "medium_semirealistic_3d":
        return "3d_render"
    if cm == "medium_painterly_graphic":
        return "painting"
    if cm == "medium_anime_illustrated":
        return "illustration"
    low = str(style_blob or "").lower()
    if re.search(r"\b(?:anime|manga|cel[\s-]+shad|2d\s+illustration|illustration|lineart)\b", low):
        return "illustration"
    if re.search(r"\b(?:3d\s+render|cgi|unreal\s+engine|octane\s+render|blender|semi[\s-]+realistic|pixar)\b", low):
        return "3d_render"
    if re.search(r"\b(?:oil\s+paint|watercolor|gouache|impasto|painterly|brushstroke|acrylic\s+paint|painting)\b", low):
        return "painting"
    return "photograph"


def _ideogram_dedup_join(items, max_items=6) -> str:
    seen = set()
    out = []
    for it in items:
        c = _strip_ideogram_quotes(it)
        if not c:
            continue
        k = c.lower()
        if k not in seen:
            seen.add(k)
            out.append(c)
            if len(out) >= max_items:
                break
    return ", ".join(out)


def _build_ideogram4_elements(
    boxes,
    pass0_regional_prompts=None,
    compiled_regional_report=None,
    solo_subject_text="",
    clean_pos="",
):
    active_boxes = [b for b in (boxes or []) if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]
    p0_map = pass0_regional_prompts if isinstance(pass0_regional_prompts, dict) else {}
    reg_map = compiled_regional_report if isinstance(compiled_regional_report, dict) else {}
    elements = []

    if active_boxes:
        active_boxes.sort(key=lambda b: int(b.get("id", 0)))
        for b in active_boxes:
            bid = int(b.get("id", 0))
            desc = _strip_ideogram_quotes(
                p0_map.get(bid) or p0_map.get(str(bid))
                or reg_map.get(bid) or reg_map.get(str(bid))
                or b.get("compiled_prompt") or b.get("prompt") or f"character {bid}"
            )
            coords = b.get("coords")
            if not (isinstance(coords, (list, tuple)) and len(coords) >= 4):
                anchor_xy = migrate_box_to_anchor_xy(b)
                plane = str(b.get("plane") or b.get("depth") or "FG").upper().strip()
                scale = float(b.get("stature_scale", 1.0) or 1.0)
                coords = derive_footprint_from_anchor_xy(anchor_xy, plane=plane, stature_scale=scale)
            try:
                x1, y1, x2, y2 = [float(v) for v in coords[:4]]
            except Exception:
                x1, y1, x2, y2 = 0.22, 0.10, 0.78, 0.95
            x1, x2 = min(x1, x2), max(x1, x2)
            y1, y2 = min(y1, y2), max(y1, y2)
            y_min = max(0, min(999, int(round(y1 * 1000.0))))
            x_min = max(0, min(999, int(round(x1 * 1000.0))))
            y_max = max(y_min + 1, min(1000, int(round(y2 * 1000.0))))
            x_max = max(x_min + 1, min(1000, int(round(x2 * 1000.0))))
            elements.append({
                "type": "obj",
                "bbox": [y_min, x_min, y_max, x_max],
                "desc": desc or f"subject {bid}",
            })
        return elements, True

    solo_desc = _strip_ideogram_quotes(solo_subject_text or clean_pos) or "central subject in natural pose"
    return [{"type": "obj", "bbox": [100, 220, 950, 780], "desc": solo_desc}], False


def _format_ideogram4_json_prompt(
    compiled_global_positive: str,
    clean_global_style: str = "",
    regional_style_prompt: str = "",
    boxes=None,
    pass0_regional_prompts: dict = None,
    compiled_regional_report: dict = None,
    chosen_medium: str = "",
    env_text: str = "",
    lighting_text: str = "",
    lens_text: str = "",
    solo_subject_text: str = "",
) -> str:
    """
    Serializes a prompt into Ideogram 4.0's official trained JSON schema:
      1. high_level_description (concise 1-2 sentence summary, zero double quotes)
      2. style_description { aesthetics, lighting, medium, (photo XOR art_style) }
      3. compositional_deconstruction { background, elements: [{type, bbox[y1,x1,y2,x2 0..1000], desc}] }
    Always includes compositional_deconstruction on both solo and multi-character runs.
    """
    raw_pos = str(compiled_global_positive or "").strip()
    if _is_valid_json_object_str(raw_pos):
        return raw_pos

    clean_pos = _strip_ideogram_quotes(raw_pos)
    clean_style = _strip_ideogram_quotes(clean_global_style)
    clean_reg_style = _strip_ideogram_quotes(regional_style_prompt)
    combined_style_blob = ", ".join(p for p in (clean_reg_style, clean_style, clean_pos) if p)
    medium = _resolve_ideogram4_medium(chosen_medium=chosen_medium, style_blob=combined_style_blob)

    style_clauses = [
        _strip_ideogram_quotes(c)
        for c in re.split(r"[,;]+", ", ".join(p for p in (clean_reg_style, clean_style) if p))
        if _strip_ideogram_quotes(c)
    ]

    photo_clauses, lighting_clauses, art_style_clauses = [], [], []
    aesthetic_clauses, background_clauses = [], []

    if lens_text and str(lens_text).strip() and str(lens_text).strip().lower() != "none":
        photo_clauses.append(_strip_ideogram_quotes(lens_text))
    if lighting_text and str(lighting_text).strip():
        lighting_clauses.append(_strip_ideogram_quotes(lighting_text))
    if env_text and str(env_text).strip():
        background_clauses.append(_strip_ideogram_quotes(env_text))

    for clause in style_clauses:
        is_cam = bool(_IDEOGRAM_CAMERA_RE.search(clause))
        is_light = bool(_IDEOGRAM_LIGHTING_RE.search(clause))
        is_art = bool(_IDEOGRAM_ART_STYLE_RE.search(clause))
        is_qual = bool(_IDEOGRAM_QUALITY_BOILERPLATE_RE.match(clause))

        if is_light:
            lighting_clauses.append(clause)
        if is_cam:
            photo_clauses.append(clause)
            continue
        if is_art and medium != "photograph":
            art_style_clauses.append(clause)
            continue
        if is_qual:
            aesthetic_clauses.append(clause)
            continue
        aesthetic_clauses.append(clause)
        if not is_light and not _IDEOGRAM_SUBJECT_LEAD_RE.search(clause):
            background_clauses.append(clause)

    lighting_str = _ideogram_dedup_join(lighting_clauses, max_items=4) or "natural ambient lighting"
    aesthetics_str = _ideogram_dedup_join(
        [c for c in aesthetic_clauses if not _IDEOGRAM_CAMERA_RE.search(c)], max_items=6
    ) or "cinematic composition, rich detail, balanced color harmony"

    style_description = {
        "aesthetics": aesthetics_str,
        "lighting": lighting_str,
        "medium": medium,
    }
    if medium == "photograph":
        style_description["photo"] = _ideogram_dedup_join(photo_clauses, max_items=5) or (
            "50mm lens, natural depth of field, authentic photographic texture, balanced exposure"
        )
    else:
        default_art = {
            "3d_render": "detailed 3D render with physically based materials and refined subsurface scattering",
            "painting": "expressive painterly brushwork with rich pigment texture and layered tones",
            "illustration": "crisp detailed digital illustration with clean linework and cel-shaded depth",
        }.get(medium, "detailed artistic rendering with refined visual craft")
        style_description["art_style"] = _ideogram_dedup_join(art_style_clauses, max_items=5) or default_art

    elements, has_boxes = _build_ideogram4_elements(
        boxes,
        pass0_regional_prompts=pass0_regional_prompts,
        compiled_regional_report=compiled_regional_report,
        solo_subject_text=solo_subject_text,
        clean_pos=clean_pos,
    )

    background_str = _ideogram_dedup_join(background_clauses, max_items=6)
    if not background_str:
        bg_fallback = [
            _strip_ideogram_quotes(c)
            for c in re.split(r"[,;]+", clean_style or clean_pos)
            if _strip_ideogram_quotes(c)
            and not _IDEOGRAM_CAMERA_RE.search(c)
            and not _IDEOGRAM_QUALITY_BOILERPLATE_RE.match(c.strip())
            and not _IDEOGRAM_SUBJECT_LEAD_RE.search(c)
        ]
        background_str = _ideogram_dedup_join(bg_fallback, max_items=5) or "cohesive atmospheric setting matching the scene"

    if has_boxes:
        subj_summaries = [el["desc"] for el in elements[:4] if el.get("desc")]
        if len(elements) >= 2:
            num_words = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
            female_cnt = 0
            male_cnt = 0
            for el in elements:
                d_low = str(el.get("desc") or "").lower()
                is_f = bool(re.search(r"\b(?:1girl|woman|girl|female|lady|actress|heroine|she|her)\b", d_low))
                is_m = bool(re.search(r"\b(?:1boy|man|boy|male|gentleman|actor|hero|he|him|his)\b", d_low))
                if is_f and not is_m:
                    female_cnt += 1
                elif is_m and not is_f:
                    male_cnt += 1
            total_n = len(elements)
            n_label = num_words.get(total_n, str(total_n))
            if female_cnt + male_cnt == total_n:
                if female_cnt == total_n:
                    cast_phrase = f"{n_label} women"
                elif male_cnt == total_n:
                    cast_phrase = f"{n_label} men"
                else:
                    f_word = f"{num_words.get(female_cnt, str(female_cnt))} {'woman' if female_cnt == 1 else 'women'}"
                    m_word = f"{num_words.get(male_cnt, str(male_cnt))} {'man' if male_cnt == 1 else 'men'}"
                    cast_phrase = f"{n_label} subjects ({f_word} and {m_word})"
            else:
                cast_phrase = f"{n_label} subjects"

            medium_label = medium.replace("_", " ")
            prefix_str = f"A {medium_label} of {cast_phrase} posed together within "
            max_bg_len = max(24, 280 - len(prefix_str) - 1)
            bg_clean = _strip_ideogram_quotes(background_str) or "a cohesive scene"
            if len(bg_clean) > max_bg_len:
                cut = bg_clean[:max_bg_len]
                if "," in cut:
                    cut = cut.rsplit(",", 1)[0].strip(" ,;.")
                elif " " in cut:
                    cut = cut.rsplit(" ", 1)[0].strip(" ,;.")
                bg_clean = cut or bg_clean[:max_bg_len].strip(" ,;.")
            high_level = _strip_ideogram_quotes(f"{prefix_str}{bg_clean}.")
            if len(high_level) > 280:
                trimmed = high_level[:279]
                if " " in trimmed:
                    trimmed = trimmed.rsplit(" ", 1)[0]
                high_level = trimmed.rstrip(" ,;.") + "."
        elif len(subj_summaries) == 1:
            high_level = f"A {medium.replace('_', ' ')} featuring {subj_summaries[0]} set within {background_str}."
        else:
            high_level = f"A {medium.replace('_', ' ')} set within {background_str}."
    else:
        core_summary = clean_pos or elements[0]["desc"]
        if len(core_summary) > 360:
            core_summary = core_summary[:357].rsplit(",", 1)[0].strip(" ,;.") + "."
        elif core_summary and core_summary[-1] not in ".!?":
            core_summary = core_summary + "."
        high_level = core_summary

    payload = {
        "high_level_description": _strip_ideogram_quotes(high_level),
        "style_description": style_description,
        "compositional_deconstruction": {
            "background": _strip_ideogram_quotes(background_str),
            "elements": elements,
        },
    }
    return json.dumps(payload, ensure_ascii=False)


_NEWBIE_XML_DETECT_RE = re.compile(
    r"<general_tags>.*?</general_tags>\s*<character_1>.*?</character_1>",
    re.IGNORECASE | re.DOTALL,
)


_NEWBIE_EXISTING_PLACEMENT_RE = re.compile(
    r"\b(?:on\s+the\s+(?:far\s+)?(?:left|right)|in\s+the\s+center(?:-(?:left|right))?)\b",
    re.IGNORECASE,
)


def _is_newbie_xml_formatted(text: str) -> bool:
    return bool(_NEWBIE_XML_DETECT_RE.search(str(text or "").strip()))


def _strip_xml_brackets(text: str) -> str:
    s = re.sub(r"[<>]+", "", str(text or ""))
    return re.sub(r"\s+", " ", s).strip(" ,;:")


def _newbie_horizontal_placement_cues(count: int) -> tuple:
    if count <= 1:
        return ("",)
    if count == 2:
        return ("on the left", "on the right")
    if count == 3:
        return ("on the left", "in the center", "on the right")
    if count == 4:
        return ("on the far left", "in the center-left", "in the center-right", "on the far right")
    if count == 5:
        return ("on the far left", "on the left", "in the center", "on the right", "on the far right")
    return ("on the far left", "on the left", "in the center-left", "in the center-right", "on the right", "on the far right")


def _format_newbie_xml_prompt(
    compiled_global_positive: str,
    clean_global_style: str = "",
    regional_style_prompt: str = "",
    boxes=None,
    pass0_regional_prompts: dict = None,
    compiled_regional_report: dict = None,
    env_text: str = "",
    lighting_text: str = "",
    vantage_text: str = "",
    lens_text: str = "",
    solo_subject_text: str = "",
) -> str:
    """
    Formats prompts into NewBie-Image-Exp0.1's structured XML schema:
      <general_tags>...</general_tags>
      <character_1>...</character_1>
      ...
      <character_N>...</character_N>
    Characters are ordered strictly left-to-right by normalized anchor x-coordinate.
    """
    raw_pos = str(compiled_global_positive or "").strip()
    if _is_newbie_xml_formatted(raw_pos):
        return raw_pos

    # Build deduplicated <general_tags> (style, medium, lighting, vantage, lens, environment)
    general_clauses = []
    seen_general = set()

    def _add_general(raw_val: str):
        cleaned = _strip_xml_brackets(raw_val)
        if not cleaned or cleaned.lower() == "none":
            return
        for part in re.split(r"[,;]+", cleaned):
            tok = _strip_xml_brackets(part)
            if not tok:
                continue
            low = tok.lower()
            if low not in seen_general:
                seen_general.add(low)
                general_clauses.append(tok)

    _add_general(clean_global_style)
    _add_general(regional_style_prompt)
    _add_general(vantage_text)
    if lens_text and str(lens_text).strip().lower() != "none":
        _add_general(lens_text)
    _add_general(lighting_text)
    _add_general(env_text)

    general_str = ", ".join(general_clauses) if general_clauses else "masterpiece, best quality, detailed scene"

    active_boxes = [b for b in (boxes or []) if isinstance(b, dict) and int(b.get("id", 0)) in range(1, 7)]
    p0_map = pass0_regional_prompts if isinstance(pass0_regional_prompts, dict) else {}
    reg_map = compiled_regional_report if isinstance(compiled_regional_report, dict) else {}

    char_blocks = []
    if active_boxes:
        active_boxes.sort(key=lambda b: (migrate_box_to_anchor_xy(b)[0], int(b.get("id", 0))))
        cues = _newbie_horizontal_placement_cues(len(active_boxes))
        for idx, b in enumerate(active_boxes, start=1):
            bid = int(b.get("id", 0))
            desc = _strip_xml_brackets(
                reg_map.get(bid) or reg_map.get(str(bid))
                or p0_map.get(bid) or p0_map.get(str(bid))
                or b.get("compiled_prompt") or b.get("prompt") or f"character {idx}"
            )
            cue = cues[idx - 1] if (idx - 1) < len(cues) else ""
            if len(active_boxes) >= 2 and cue and not _NEWBIE_EXISTING_PLACEMENT_RE.search(desc):
                desc = f"{desc}, {cue}" if desc else cue
            char_blocks.append(f"<character_{idx}>{desc}</character_{idx}>")
    else:
        solo_desc = _strip_xml_brackets(solo_subject_text or raw_pos) or "1girl, solo"
        char_blocks.append(f"<character_1>{solo_desc}</character_1>")

    return "\n".join([f"<general_tags>{general_str}</general_tags>"] + char_blocks)


def build_stunt_double_token(stunt_key, occurrence_index=1, is_booru=False, is_multi_cast=False, rng=None, pool_state=None):
    stunt = STUNT_DOUBLES.get(stunt_key)
    if not stunt:
        return ""

    if rng is None:
        rng = random.Random()
    if pool_state is None:
        pool_state = {}

    is_male = (stunt_key == "stunt_male")

    def _draw(pool_name, source):
        bucket = pool_state.get(pool_name)
        if not bucket:
            bucket = list(source)
            rng.shuffle(bucket)
            pool_state[pool_name] = bucket
        return bucket.pop()

    hair_color = _draw("hair_colors", STUNT_VARIATION_POOLS["hair_colors"])
    hair_cut = _draw(
        "hair_cuts_male" if is_male else "hair_cuts_female",
        STUNT_VARIATION_POOLS["hair_cuts_male" if is_male else "hair_cuts_female"]
    )
    eye_color = _draw("eye_colors", STUNT_VARIATION_POOLS["eye_colors"])
    feature = _draw("features", STUNT_VARIATION_POOLS["features"])

    subj_booru = stunt.get("booru" if is_multi_cast else "booru_solo", "1boy" if is_male else "1girl")
    subj_prose = "young man" if is_male else "young woman"
    hair_phrase = f"{hair_color} {hair_cut}"
    slot_variant = (max(1, int(occurrence_index)) - 1) % 3

    if is_booru:
        if slot_variant == 0:
            return f"{subj_booru}, {hair_color} hair, {hair_cut}, {eye_color}, {feature}, distinct face"
        if slot_variant == 1:
            return f"{subj_booru}, {feature}, {eye_color}, {hair_cut}, {hair_color} hair, expressive face"
        return f"{subj_booru}, {eye_color}, {hair_color} hair, {feature}, {hair_cut}, confident expression"

    if slot_variant == 0:
        return f"a {subj_prose} with {hair_phrase}, {eye_color}, and {feature}"
    if slot_variant == 1:
        return f"a {subj_prose} featuring {eye_color}, {hair_phrase}, and {feature}"
    return f"another distinct {subj_prose} distinguished by {eye_color}, {feature}, and {hair_phrase}"


_TALL_STATURE_RE = re.compile(r"\b(?:tall(?:\s+stature)?|very[\s_]+tall|towering|giant(?:ess)?)\b", re.IGNORECASE)


def _sanitize_dna_stature_contradictions(text: str, dna_entry=None) -> str:
    """
    Prevents contradictory Build-a-Bae stature tokens such as "tall petite frame"
    or "tall stature, slight petite frame" whenever tall height pairs with slight/petite size.
    """
    if not text or not isinstance(text, str):
        return ""
    is_tall = False
    if isinstance(dna_entry, dict) and isinstance(dna_entry.get("dna"), dict):
        try:
            bh = int(dna_entry["dna"].get("body_height") or 0)
            if bh >= 1:
                is_tall = True
        except (TypeError, ValueError):
            pass
    if not is_tall and _TALL_STATURE_RE.search(text):
        is_tall = True
    if not is_tall:
        return text

    cleaned = re.sub(r"\bslight\s+petite\s+frame\b", "slight frame", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\btall\s+petite\s+frame\b", "tall slight frame", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bpetite_frame\b", "slim_frame", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bpetite\s+(?:stature|frame)\b", "slight frame", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?:,\s*)?\bpetite\b(?:\s*,)?", lambda m: ", " if ("," in m.group(0)) else "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned)
    return cleaned.strip(" ,")


def _extract_dna_dialect_token(dna_entry, effective_dialect="natural_prose", is_negative=False):
    if not dna_entry or not isinstance(dna_entry, dict):
        return ""
    compiled = dna_entry.get("compiled_dialects")
    if not isinstance(compiled, dict):
        return ""
    bucket = compiled.get("negative" if is_negative else "positive")
    if not isinstance(bucket, dict):
        return ""

    d = str(effective_dialect or "natural_prose").lower().strip()
    if d == "score_syntax":
        order = ("pony", "booru", "prose", "natural")
    elif d == "danbooru_tags":
        order = ("booru", "pony", "prose", "natural")
    elif d == "comma_tags":
        order = ("prose", "natural", "booru", "pony")
    else:
        order = ("natural", "prose", "booru", "pony")

    for key in order:
        val = bucket.get(key)
        if isinstance(val, str) and val.strip():
            out_val = val.strip()
            if not is_negative:
                out_val = _sanitize_dna_stature_contradictions(out_val, dna_entry=dna_entry)
            return out_val
    return ""


_PHALLUS_VAR_RE = re.compile(r"\{phallus\}", re.IGNORECASE)


_PROTECTED_ANATOMICAL_BRIDGE_TERMS = frozenset({
    "strap-on",
    "strap on",
    "strap-on dildo",
    "wearing a strap-on",
    "futanari",
    "futanari woman",
    "futanari cock",
    "futa with female",
})


def _resolve_phallus_placeholder(text, replacement: str) -> str:
    if not isinstance(text, str) or not text or "{" not in text:
        return text
    if not _PHALLUS_VAR_RE.search(text):
        return text
    out = _PHALLUS_VAR_RE.sub(str(replacement or ""), text)
    out = re.sub(r"\s{2,}", " ", out)
    out = re.sub(r"\s+([,;:.!?])", r"\1", out)
    return out.strip()


def _resolve_phallus_tokens_for_mode(phallus_mode: str, is_booru: bool) -> str:
    mode = str(phallus_mode or "male").strip().lower()
    if mode == "strapon":
        return "strap-on" if is_booru else "strap-on dildo"
    if mode == "futa":
        return "futanari, penis" if is_booru else "futanari cock"
    return "penis" if is_booru else "hard cock"


def _strip_lora_and_boilerplate(text, lora_payload=None, extra_strip_terms=None):
    if not text or not isinstance(text, str):
        return ""
    cleaned = text
    # 1. Collect LoRA triggers, anchors, filenames, and extra character identity terms
    raw_targets = []
    payloads = []
    if isinstance(lora_payload, dict):
        payloads = [lora_payload]
    elif isinstance(lora_payload, (list, tuple)):
        payloads = [p for p in lora_payload if isinstance(p, dict)]

    for lp in payloads:
        anchor = lp.get("primary_anchor")
        if anchor:
            raw_targets.append(str(anchor))
        for t in (lp.get("selected_triggers") or []) + (lp.get("triggers") or []):
            if t:
                raw_targets.append(str(t))
        name = lp.get("name")
        if name:
            raw_targets.append(str(name))
        file_p = lp.get("file")
        if file_p:
            raw_targets.append(os.path.splitext(os.path.basename(str(file_p)))[0])

    if extra_strip_terms:
        for term in extra_strip_terms:
            if term and isinstance(term, str):
                raw_targets.append(term)

    expanded_targets = []
    seen_targets = set()
    for raw_t in raw_targets:
        segments = [raw_t] + [seg.strip() for seg in str(raw_t).split(",") if seg.strip()]
        for seg in segments:
            s = seg.strip()
            if len(s) <= 1:
                continue
            variants = {s, s.replace("_", " "), s.replace(" ", "_")}
            for v in variants:
                v_clean = v.strip()
                v_low = v_clean.lower()
                if v_low in _PROTECTED_ANATOMICAL_BRIDGE_TERMS:
                    continue
                if len(v_clean) > 1 and v_low not in seen_targets:
                    seen_targets.add(v_low)
                    expanded_targets.append(v_clean)

    # Strip longest targets first so multi-word triggers/names match before shorter substrings
    expanded_targets.sort(key=len, reverse=True)
    for target in expanded_targets:
        escaped = re.escape(target)
        prefix = r"(?<![\w-])" if re.match(r"^[\w-]", target) else ""
        suffix = r"(?![\w-])" if re.search(r"[\w-]$", target) else ""
        pattern = re.compile(rf"{prefix}{escaped}{suffix}(?:\s*,)?\s*", re.IGNORECASE)
        def _strip_match(m, _src=cleaned):
            start, end = m.start(), m.end()
            if (
                start > 0
                and end < len(_src)
                and not _src[start - 1].isspace()
                and _src[start - 1] not in ",([{"
                and not _src[end].isspace()
                and _src[end] not in ",)]}"
            ):
                return " "
            return ""
        cleaned = pattern.sub(_strip_match, cleaned)

    # 2. Strip boilerplate stunt/generic actor filler
    boilerplate = [
        r"\ba gorgeous attractive woman with smooth skin, soft facial features, and expressive eyes\b,?\s*",
        r"\ba handsome attractive young man with clean smooth skin, neat hair, and a friendly expression\b,?\s*",
        r"\ban attractive young woman with smooth skin, soft facial features, expressive eyes, and a gentle smile\b,?\s*",
        r"\ba handsome young man with clean smooth skin, neat hair, and a warm friendly expression\b,?\s*",
        r"\ba young woman with smooth skin, soft facial features, and expressive eyes\b,?\s*",
        r"\ba young man with clean smooth skin, neat hair, and a friendly expression\b,?\s*",
        r"\b1girl, solo, beautiful face, soft features, smooth skin, expressive eyes, gentle smile\b,?\s*",
        r"\b1girl, beautiful face, soft features, smooth skin, expressive eyes, gentle smile\b,?\s*",
        r"\b1girl, solo, beautiful face, soft features, smooth skin, expressive eyes\b,?\s*",
        r"\b1girl, beautiful face, soft features, smooth skin, expressive eyes\b,?\s*",
        r"\b1boy, solo, handsome male, clean smooth face, youthful handsome face, short styled hair\b,?\s*",
        r"\b1boy, solo, handsome male, clean smooth face, short styled hair, friendly expression\b,?\s*",
        r"\b1boy, handsome male, clean smooth face, short styled hair, friendly expression\b,?\s*",
        r"\b1boy, solo, handsome male, clean smooth face, short styled hair\b,?\s*",
        r"\b1boy, handsome male, clean smooth face, short styled hair\b,?\s*",
    ]
    for bp in boilerplate:
        cleaned = re.sub(bp, "", cleaned, flags=re.IGNORECASE)

    # Strip empty attention weight wrappers left after trigger removal & card tags
    cleaned = re.sub(r"\(\s*(?::[0-9.]+)?\s*\)\s*,?\s*", "", cleaned)
    cleaned = re.sub(r"\b(card_lora_\S+|vcard_\S+|gndb_\S+|stunt_\S+)\b,?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    return cleaned.strip(" ,")


_EXISTING_CAST_COUNT_RE = re.compile(
    r"\b((\d+|two|three|four|five|six)\s*(girls?|boys?|women|men|people|persons?|characters?|subjects?)|couple|duo|trio|group|squad|cast|a man and a woman)\b",
    re.IGNORECASE,
)


_SPECIES_GENDER_EXCLUSION_NEG_TAGS = {
    "human",
    "humans",
    "mortal",
    "girl",
    "girls",
    "1girl",
    "boy",
    "boys",
    "1boy",
    "woman",
    "women",
    "man",
    "men",
    "female",
    "male",
}


def _build_compact_cast_count_tag(
    boxes,
    box_genders,
    raw_user_prompt="",
    global_stage_prompt="",
    is_booru=False,
    cast_pairing="Auto/Any",
    strapon_active=False,
):
    """
    Computes a compact cast-count subject anchor (zero spatial placement prose)
    for classic UNet Global Box 0 conditioning so wide frames anchor character
    presence alongside environment/architecture.
    """
    if not boxes:
        return ""

    is_yuri_multi = (str(cast_pairing or "").strip() == "Yuri" and len(boxes) >= 2)
    combined_global_text = f"{raw_user_prompt or ''} {global_stage_prompt or ''}".strip()
    if not is_yuri_multi and _EXISTING_CAST_COUNT_RE.search(combined_global_text):
        return ""

    if is_yuri_multi:
        n_girls = len(boxes)
        if is_booru:
            yuri_parts = [f"{n_girls}girls", "yuri"]
            if strapon_active:
                yuri_parts.append("strap-on")
            return ", ".join(yuri_parts)
        num_words = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
        yuri_lbl = "lesbian couple" if n_girls == 2 else "lesbian group"
        yuri_parts = [f"{num_words.get(n_girls, str(n_girls))} women", yuri_lbl]
        if strapon_active:
            yuri_parts.append("wearing a strap-on")
        return ", ".join(yuri_parts)

    known_genders = [box_genders.get(int(b.get("id", 0))) for b in boxes if box_genders.get(int(b.get("id", 0))) in ("female", "male")]
    if len(known_genders) < len(boxes):
        return "" if is_booru else f"{len(boxes)} people"

    female_count = sum(1 for g in known_genders if g == "female")
    male_count = len(known_genders) - female_count

    if is_booru:
        if female_count == 2 and male_count == 0:
            return "2girls"
        if female_count == 1 and male_count == 1:
            return "1girl, 1boy, couple"
        if female_count == 1 and male_count == 0:
            return "1girl"
        if female_count == 0 and male_count == 2:
            return "2boys"
        if female_count == 0 and male_count == 1:
            return "1boy"
        if female_count > 0 and male_count > 0:
            f_tag = "1girl" if female_count == 1 else f"{female_count}girls"
            m_tag = "1boy" if male_count == 1 else f"{male_count}boys"
            return f"{f_tag}, {m_tag}"
        if female_count > 0:
            return f"{female_count}girls"
        if male_count > 0:
            return f"{male_count}boys"
        return ""

    if female_count == 2 and male_count == 0:
        return "two women"
    if female_count == 1 and male_count == 1:
        return "a man and a woman"
    if female_count == 1 and male_count == 0:
        return "one woman"
    if female_count == 0 and male_count == 2:
        return "two men"
    if female_count == 0 and male_count == 1:
        return "one man"
    if female_count > 0 and male_count == 0:
        return f"{female_count} women"
    if male_count > 0 and female_count == 0:
        return f"{male_count} men"
    return f"{len(boxes)} people"


def _quarantine_multi_cast_dna_negatives(dna_neg_tokens):
    """
    Strips species/gender exclusion tags from Build-a-Bae DNA negative strings
    on multi-character casts so a single non-human or single-sex DNA profile
    cannot suppress human anatomy or other cast members across the canvas.
    """
    filtered_entries = []
    for entry in dna_neg_tokens or []:
        if not entry or not isinstance(entry, str):
            continue
        kept_tags = []
        for raw_tag in entry.split(","):
            tok = raw_tag.strip()
            if not tok:
                continue
            unwrapped = re.sub(r"^\(+", "", tok)
            unwrapped = re.sub(r"\)+$", "", unwrapped)
            unwrapped = re.sub(r":[0-9.]+$", "", unwrapped).strip()
            norm_tok = re.sub(r"[\s_]+", " ", unwrapped).lower().strip()
            if norm_tok in _SPECIES_GENDER_EXCLUSION_NEG_TAGS:
                continue
            kept_tags.append(tok)
        if kept_tags:
            filtered_entries.append(", ".join(kept_tags))
    return filtered_entries


_SANDPAPER_POS_CLUSTERS = {
    "masterpiece": "pos_quality", "best quality": "pos_quality", "high quality": "pos_quality",
    "top quality": "pos_quality", "amazing quality": "pos_quality", "very aesthetic": "pos_quality", "aesthetic": "pos_quality",
    "ultra detailed": "pos_detail", "highly detailed": "pos_detail", "extremely detailed": "pos_detail",
    "intricate details": "pos_detail", "hyper detailed": "pos_detail", "super detailed": "pos_detail",
    "finely detailed": "pos_detail", "richly detailed": "pos_detail",
    "highres": "pos_res", "absurdres": "pos_res", "8k": "pos_res", "8k uhd": "pos_res",
    "8k resolution": "pos_res", "4k": "pos_res", "4k uhd": "pos_res",
    "high resolution": "pos_res", "ultra high res": "pos_res", "uhd": "pos_res",
    "sharp focus": "pos_sharp", "razor sharp": "pos_sharp", "crisp focus": "pos_sharp",
    "tack sharp": "pos_sharp", "in focus": "pos_sharp",
}


_SANDPAPER_NEG_CLUSTERS = {
    "worst quality": "neg_quality", "low quality": "neg_quality", "normal quality": "neg_quality",
    "bad quality": "neg_quality", "poor quality": "neg_quality", "terrible quality": "neg_quality",
    "lowres": "neg_quality", "low resolution": "neg_quality",
    "blur": "neg_blur", "blurry": "neg_blur", "out of focus": "neg_blur", "soft focus": "neg_blur", "fuzzy": "neg_blur",
    "bad hands": "neg_hands", "malformed hands": "neg_hands", "mutated hands": "neg_hands",
    "deformed hands": "neg_hands", "poorly drawn hands": "neg_hands",
    "bad anatomy": "neg_anatomy", "wrong anatomy": "neg_anatomy", "poorly drawn anatomy": "neg_anatomy",
    "mutated anatomy": "neg_anatomy", "deformed anatomy": "neg_anatomy",
    "missing fingers": "neg_fingers", "extra fingers": "neg_fingers", "too many fingers": "neg_fingers",
    "fused fingers": "neg_fingers", "bad fingers": "neg_fingers",
    "extra limbs": "neg_limbs", "missing limbs": "neg_limbs", "malformed limbs": "neg_limbs",
    "mutated limbs": "neg_limbs", "floating limbs": "neg_limbs", "disconnected limbs": "neg_limbs",
    "extra people": "neg_crowd", "extra characters": "neg_crowd", "extra bodies": "neg_crowd",
    "crowd": "neg_crowd", "duplicate person": "neg_crowd", "extra person": "neg_crowd",
    "multiple people": "neg_crowd", "background people": "neg_crowd",
    "extra figures": "neg_crowd", "duplicate character": "neg_crowd",
}


_MULTICAST_CROWD_SUPPRESSION_TOKENS = frozenset({
    "extra people", "extra characters", "extra bodies", "crowd", "duplicate person",
    "extra person", "multiple people", "background people", "extra figures", "duplicate character",
})


_CONFLICT_GENDER_EQUIV = (
    frozenset({"man", "male", "1boy", "boy", "men", "boys"}),
    frozenset({"woman", "female", "1girl", "girl", "women", "girls"}),
)


def _normalize_sandpaper_token(raw: str) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"^\(+", "", s)
    s = re.sub(r"\)+$", "", s)
    s = re.sub(r":[0-9.]+$", "", s).strip()
    return re.sub(r"[_\-\s]+", " ", s).lower().strip()


def _is_legacy_crowd_sensitive_encoder(family_key: str) -> bool:
    fam = str(family_key or "").strip().lower()
    if not fam:
        return False
    return bool(
        re.match(r"^sd1\.?5\b", fam)
        or re.match(r"^sd_?15\b", fam)
        or re.match(r"^sd2(?:[._]?[01])?\b", fam)
        or re.match(r"^sd_?2[01]?\b", fam)
        or fam in ("sdxl", "sdxl_base", "sdxl_1.0", "sdxl_refiner", "sdxl_turbo", "sdxl_lightning", "animatediff_sd15", "animatediff_sdxl")
    )


def _sandpaper_global_prompts(
    global_positive: str,
    global_negative: str,
    regional_positives=None,
    cast_count: int = 1,
    family_key: str = "",
):
    def _dedupe(raw_text, cluster_map):
        if not raw_text or not isinstance(raw_text, str):
            return []
        seen_exact = set()
        seen_clusters = set()
        out = []
        for seg in raw_text.split(","):
            clean = seg.strip()
            if not clean or clean.startswith("vcard_"):
                continue
            norm = _normalize_sandpaper_token(clean)
            if not norm or norm in seen_exact:
                continue
            cluster = cluster_map.get(norm) if cluster_map else None
            if cluster and cluster in seen_clusters:
                continue
            seen_exact.add(norm)
            if cluster:
                seen_clusters.add(cluster)
            out.append(clean)
        return out

    clean_pos = _clean_global_prompt_punctuation(", ".join(_dedupe(global_positive or "", _SANDPAPER_POS_CLUSTERS)))
    if not global_negative or not isinstance(global_negative, str) or not global_negative.strip():
        return clean_pos, ""

    neg_tokens = _dedupe(global_negative, _SANDPAPER_NEG_CLUSTERS)
    all_pos = [clean_pos] + [str(t) for t in (regional_positives or []) if isinstance(t, str) and t.strip()]
    pos_token_set = set()
    corpus_parts = []
    for txt in all_pos:
        norm_c = re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", txt.lower())).strip()
        if norm_c:
            corpus_parts.append(norm_c)
        for seg in txt.split(","):
            nt = _normalize_sandpaper_token(seg)
            if nt:
                pos_token_set.add(nt)
    corpus = " , ".join(corpus_parts)

    active_gender_groups = [
        grp for grp in _CONFLICT_GENDER_EQUIV
        if any(w in pos_token_set or re.search(rf"\b{re.escape(w)}\b", corpus) for w in grp)
    ]
    drop_crowd = int(cast_count or 0) >= 2 and _is_legacy_crowd_sensitive_encoder(family_key)

    filtered_neg = []
    for tok in neg_tokens:
        norm = _normalize_sandpaper_token(tok)
        if not norm:
            continue
        if drop_crowd and norm in _MULTICAST_CROWD_SUPPRESSION_TOKENS:
            continue
        if norm in pos_token_set:
            continue
        if any(norm in grp for grp in active_gender_groups):
            continue
        if corpus and re.search(rf"\b{re.escape(norm)}\b", corpus):
            continue
        filtered_neg.append(tok)
    return clean_pos, ", ".join(filtered_neg)


def _merge_default_negative_parts(
    neg_parts,
    default_negative: str = "",
    *,
    effective_cond_mode: str = "DUAL",
    suppress_default_negative: bool = False,
):
    """
    Prepends non-duplicate baseline quality/anatomy tokens from Model Matrix `default_negative`
    into `neg_parts` when `effective_cond_mode == "DUAL"` and baseline negatives are not suppressed.
    Returns a new list of parts suitable for `sanitize_prompt_tokens(...)`.
    """
    parts = [str(p).strip() for p in (neg_parts or []) if p and str(p).strip()]
    if str(effective_cond_mode or "").strip().upper() != "DUAL" or suppress_default_negative:
        return parts
    base_neg = str(default_negative or "").strip()
    if not base_neg:
        return parts

    existing_norms = set()
    for entry in parts:
        for seg in entry.split(","):
            norm = _normalize_sandpaper_token(seg)
            if norm:
                existing_norms.add(norm)

    missing_tokens = []
    for seg in base_neg.split(","):
        clean = seg.strip()
        norm = _normalize_sandpaper_token(clean)
        if clean and norm and norm not in existing_norms:
            existing_norms.add(norm)
            missing_tokens.append(clean)

    if not missing_tokens:
        return parts
    return [", ".join(missing_tokens)] + parts


_ZONE_SPECIFIC_PROP_LIGHTING_RE = re.compile(
    r"(?:"
    r"\bholding\s+(?:a|an|the)?\s*[^,.;]+"
    r"|\b[^,.;]*\b(?:kerosene\s+lanterns?|oil\s+lanterns?|iron\s+lanterns?|crystal\s+lanterns?|hand\s+lanterns?|lanterns?)\b[^,.;]*"
    r"|\b[^,.;]*\b(?:campfires?|bonfires?|braziers?|burning\s+torches?|pitch[\s-]+wrapped\s+torches?|flaming\s+torches?)\b[^,.;]*"
    r"|\b[^,.;]*\b(?:waterfall\s+spray|misty\s+waterfall\s+spray|cascading\s+spray)\b[^,.;]*"
    r")",
    re.IGNORECASE,
)


_TRAILING_DANGLING_WORDS = frozenset({
    "a", "an", "the",
    "to", "toward", "towards", "in", "into", "on", "onto", "at", "of", "for",
    "with", "without", "by", "from", "over", "under", "above", "below",
    "between", "through", "across", "around", "against", "near", "beside",
    "behind", "beneath", "along", "amid", "among", "past", "within", "upon",
    "about", "as", "like",
    "and", "or", "but", "nor", "while", "than", "that", "which", "who",
    "whose", "where", "when",
    "his", "her", "their", "its", "my", "your", "our", "this", "these",
    "those", "some", "any", "both", "each", "every",
    "is", "are", "was", "were", "be", "being", "been", "has", "have", "had",
})


def _clean_global_prompt_punctuation(text: str) -> str:
    """
    Lightweight punctuation sanitizer for compiled global prompts.
    Collapses ', ., ', stray dots before commas, duplicate commas, colon-comma gaps,
    and double spaces without altering decimal weights (e.g. '1.2', 'f/1.4', 'v4.0').
    """
    if not text or not isinstance(text, str):
        return ""
    s = text.strip()
    if not s:
        return ""
    s = re.sub(r",\s*\.+\s*,", ", ", s)
    s = re.sub(r"(?<!\d)\.\s*,", ", ", s)
    s = re.sub(r",\s*\.(?!\d)", ", ", s)
    s = re.sub(r":\s*,+", ":", s)
    s = re.sub(r",\s*,+", ", ", s)
    s = re.sub(r"\s+\.+\s+", " ", s)
    s = re.sub(r"\s+,", ",", s)
    s = re.sub(r",(?!\s|\d|$)", ", ", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"^\s*[,.;:\s]+", "", s)
    s = re.sub(r"[,;\s]+$", "", s)
    s = re.sub(r"(?:\s+|,)\.$", "", s)
    return s.strip()


def _trim_clean_clause_boundary(text: str, max_chars: int = 120) -> str:
    """
    Trims a prose clause strictly at clean clause or word boundaries so it never
    ends on a dangling article, preposition, conjunction, or possessive/determiner.
    """
    s = _clean_global_prompt_punctuation(text).strip(" ,;.")
    if not s or len(s) <= max_chars:
        return s

    prefix = s[:max_chars]
    last_break = max(prefix.rfind("; "), prefix.rfind(", "), prefix.rfind(" - "), prefix.rfind(" — "))
    if last_break >= 24:
        candidate = prefix[:last_break].strip(" ,;.")
    else:
        words = s.split()
        trimmed = []
        for w in words:
            if trimmed and len(" ".join(trimmed + [w])) > max_chars:
                break
            trimmed.append(w)
        candidate = " ".join(trimmed).strip(" ,;.")

    words = candidate.split()
    while len(words) > 2 and words[-1].strip(" ,;.:-").lower() in _TRAILING_DANGLING_WORDS:
        words.pop()
    return " ".join(words).strip(" ,;.")


_NON_SPATIAL_SIDE_NOUNS = (
    r"hand|hands|arm|arms|leg|legs|foot|feet|cheek|cheeks|eye|eyes|ear|ears|"
    r"shoulder|shoulders|hip|hips|knee|knees|ankle|ankles|wrist|wrists|"
    r"elbow|elbows|palm|palms|thumb|thumbs|finger|fingers|thigh|thighs|"
    r"breast|breasts|nipple|nipples|buttock|buttocks|boot|boots|shoe|shoes|"
    r"heel|heels|sleeve|sleeves|strap|straps|glove|gloves|wing|wings|"
    r"horn|horns|temple|collar|pocket|lip|lips|brow|eyebrow|nostril|jaw|"
    r"flank|ribs|rib|waist|back|neck|chest|face|profile"
)

_POSITION_LABEL_VARIANT_PATTERNS = (
    ("far left", re.compile(r"\b(?:on\s+the\s+)?far[\s-]+left\b", re.IGNORECASE)),
    ("far right", re.compile(r"\b(?:on\s+the\s+)?far[\s-]+right\b", re.IGNORECASE)),
    ("left-center", re.compile(r"\b(?:in\s+the\s+)?(?:left[\s-]+center|center[\s-]+left|mid[\s-]+left|left\s+of\s+center)\b", re.IGNORECASE)),
    ("right-center", re.compile(r"\b(?:in\s+the\s+)?(?:right[\s-]+center|center[\s-]+right|mid[\s-]+right|right\s+of\s+center)\b", re.IGNORECASE)),
    ("mid-left", re.compile(r"\b(?:in\s+the\s+)?(?:mid[\s-]+left|left[\s-]+center|center[\s-]+left|left\s+of\s+center)\b", re.IGNORECASE)),
    ("mid-right", re.compile(r"\b(?:in\s+the\s+)?(?:mid[\s-]+right|right[\s-]+center|center[\s-]+right|right\s+of\s+center)\b", re.IGNORECASE)),
    ("on the left", re.compile(r"\b(?:on|to)\s+the\s+left\b|\bleft\s+side(?:\s+of\s+(?:the\s+)?frame)?\b|\bleft\s+of\s+center\b|\b(?:far|left|mid)[\s-]+left\b|\bleft[\s-]+center\b|\bcenter[\s-]+left\b", re.IGNORECASE)),
    ("on the right", re.compile(r"\b(?:on|to)\s+the\s+right\b|\bright\s+side(?:\s+of\s+(?:the\s+)?frame)?\b|\bright\s+of\s+center\b|\b(?:far|right|mid)[\s-]+right\b|\bright[\s-]+center\b|\bcenter[\s-]+right\b", re.IGNORECASE)),
    ("left", re.compile(rf"\b(?:on|to)\s+the\s+left\b|\bleft\s+side(?:\s+of\s+(?:the\s+)?frame)?\b|\bleft\s+of\s+center\b|\bleft[\s-]+center\b|\bcenter[\s-]+left\b|\bmid[\s-]+left\b|\bfar[\s-]+left\b|\bleft\b(?!\s+(?:{_NON_SPATIAL_SIDE_NOUNS})\b)", re.IGNORECASE)),
    ("right", re.compile(rf"\b(?:on|to)\s+the\s+right\b|\bright\s+side(?:\s+of\s+(?:the\s+)?frame)?\b|\bright\s+of\s+center\b|\bright[\s-]+center\b|\bcenter[\s-]+right\b|\bmid[\s-]+right\b|\bfar[\s-]+right\b|\bright\b(?!\s+(?:{_NON_SPATIAL_SIDE_NOUNS})\b)", re.IGNORECASE)),
    ("center", re.compile(r"\b(?:in\s+the\s+)?(?:center|centre|middle)(?!\s*[- ]\s*(?:left|right))\b", re.IGNORECASE)),
)

_REPEATED_POSITION_LABEL_RE = re.compile(
    r"\b("
    r"on\s+the\s+far[\s-]+left|on\s+the\s+far[\s-]+right|"
    r"on\s+the\s+left|on\s+the\s+right|"
    r"in\s+the\s+center(?:[\s-]+(?:left|right))?|"
    r"far[\s-]+left|far[\s-]+right|"
    r"left[\s-]+center|center[\s-]+left|left\s+of\s+center|"
    r"right[\s-]+center|center[\s-]+right|right\s+of\s+center|"
    r"mid[\s-]+left|mid[\s-]+right|"
    r"second\s+from\s+left|second\s+from\s+right"
    r")(?:\s*[,;]?\s+\1)+\b",
    re.IGNORECASE,
)


def _clause_has_position_label(text: str, pos_lbl: str) -> bool:
    if not text or not pos_lbl:
        return False
    norm_lbl = re.sub(r"\s+", " ", pos_lbl.strip().lower())
    for key, pat in _POSITION_LABEL_VARIANT_PATTERNS:
        if norm_lbl == key:
            return bool(pat.search(text))
    return bool(re.search(rf"\b{re.escape(norm_lbl)}\b", text, re.IGNORECASE))


def _dedupe_position_labels(text: str, pos_lbl: str = "") -> str:
    if not text or not isinstance(text, str):
        return ""
    s = _REPEATED_POSITION_LABEL_RE.sub(r"\1", text)
    if pos_lbl:
        norm_lbl = re.sub(r"\s+", " ", pos_lbl.strip().lower())
        pat = next((p for k, p in _POSITION_LABEL_VARIANT_PATTERNS if k == norm_lbl), None)
        if pat is None:
            pat = re.compile(rf"\b{re.escape(norm_lbl)}\b", re.IGNORECASE)
        matches = list(pat.finditer(s))
        if len(matches) > 1:
            parts = []
            last_end = 0
            for idx, m in enumerate(matches):
                if idx == 0:
                    continue
                parts.append(s[last_end:m.start()])
                last_end = m.end()
            parts.append(s[last_end:])
            s = "".join(parts)
    return _clean_global_prompt_punctuation(s)


def _strip_zone_specific_prop_lighting_phrases(text: str) -> str:
    """
    Removes zone-specific lighting/prop phrases (kerosene lanterns, campfires,
    waterfall spray, held props) from regional fragments before anything touches
    the shared global Pass 0 prompt so props do not multiply across the scene.
    """
    if not text or not isinstance(text, str):
        return ""
    cleaned = _ZONE_SPECIFIC_PROP_LIGHTING_RE.sub("", text)
    return _clean_global_prompt_punctuation(cleaned)


_DYNAMIC_ACTION_VERB_RE = re.compile(
    r"\b(?:running|sprinting|dashing|charging|jogging|leaping|jumping|vaulting|diving|lunging|dodging|rolling|"
    r"swinging|striking|slashing|blocking|parrying|fighting|sparring|dueling|aiming|shooting|firing|casting|"
    r"dancing|spinning|twirling|swaying|reaching|grabbing|holding|carrying|lifting|pushing|pulling|throwing|"
    r"catching|pouring|serving|handing|passing|climbing|crawling|swimming|flying|floating|gliding|soaring|"
    r"riding|driving|skating|surfing|bending|stretching|leaning|twisting|turning|glancing|peeking|laughing|"
    r"cheering|pointing|waving|hugging|embracing|kissing|cuddling|spooning|whispering|chatting|arguing|"
    r"playing|strumming|singing|painting|cooking|typing|reading|writing|sketching|lounging|sprawling|"
    r"reclining|crouching|kneeling|squatting|straddling|perched|balancing|walking|striding|stepping|marching|"
    r"sitting|seated|lying|laying|dynamic\s+pose|action\s+pose|mid[\s-]air|mid[\s-]stride|in\s+motion|"
    r"arms\s+up|outstretched\s+arm|looking\s+back|looking\s+at\s+another)\b",
    re.IGNORECASE,
)


_CONCISE_SUBJECT_PREFIX_RE = re.compile(
    r"^(?:(?:1girl|1boy|a|an|one)\s+(?:young\s+)?(?:woman|man|girl|boy)|1girl|1boy|solo)\b[\s,:-]*",
    re.IGNORECASE,
)


_NON_ACTION_PARTICIPLE_RE = re.compile(
    r"\b(?:wearing|dressed|matching|glowing|shimmering|sparkling|flowing|fluttering|gleaming|shining|stunning|charming|alluring|"
    r"lacing|stitching|embroidering|piping|trimming|beading|quilting|edging|fringing|ruching|pleating|flaring|scalloping|paneling|billowing|corseting|boning|draping|trailing)\b",
    re.IGNORECASE,
)


_WEARING_TAIL_BOUNDARY_RE = re.compile(
    r"[,;]\s*(?:wearing|dressed\s+in|clad\s+in|attired\s+in|garbed\s+in)\b(?!\s+(?:a\s+|an\s+|the\s+)?strap[\s-]+on\b)",
    re.IGNORECASE,
)


_OUTFIT_CLAUSE_START_RE = re.compile(
    r"^(?:wearing|dressed\s+in|clad\s+in|attired\s+in|garbed\s+in)\b(?!\s+(?:a\s+|an\s+|the\s+)?strap[\s-]+on\b)",
    re.IGNORECASE,
)


def _strip_wearing_outfit_tail(text: str) -> str:
    """
    Splits a prose pose/action hint cleanly at the first comma/semicolon boundary
    introducing an outfit block (', wearing ...', ', dressed in ...', etc.) so
    global cast summaries keep the full action clause and never bleed or truncate
    mid-outfit. Returns '' if nothing meaningful precedes the outfit marker.
    """
    if not text or not isinstance(text, str):
        return ""
    m = _WEARING_TAIL_BOUNDARY_RE.search(text)
    if not m:
        return text
    lead = text[:m.start()].strip(" ,;.")
    return lead if len(lead) >= 4 else ""


def _extract_dynamic_action_snippet(raw_text: str, max_chars: int = 84, max_single_clause: int = 140) -> str:
    """Extracts a concise dynamic action/pose clause preserving active verbs for DiT Pass 0 layouts."""
    if not raw_text or not isinstance(raw_text, str):
        return ""
    clauses = [c.strip(" .;") for c in re.split(r"[,;]+", raw_text) if c.strip(" .;")]
    picked = []
    in_outfit_block = False
    for cl in clauses:
        cl_clean = _CONCISE_SUBJECT_PREFIX_RE.sub("", cl).strip(" ,;.")
        if not cl_clean or len(cl_clean) < 3:
            continue
        cl_low = cl_clean.lower()
        if cl_low in ("in the foreground", "in the midground", "in the background", "facing forward", "facing the viewer directly", "front-on", "looking at viewer"):
            continue
        has_dynamic = bool(_DYNAMIC_ACTION_VERB_RE.search(cl_clean))
        if _OUTFIT_CLAUSE_START_RE.search(cl_clean):
            if not has_dynamic:
                in_outfit_block = True
                continue
        if in_outfit_block:
            if has_dynamic:
                in_outfit_block = False
            else:
                continue
        if not has_dynamic:
            # Accept general present-participle action phrases unless they only describe clothing/lighting
            if re.search(r"\b[a-z]{3,}ing\b", cl_low) and not _NON_ACTION_PARTICIPLE_RE.search(cl_low):
                has_dynamic = True
        if has_dynamic:
            picked.append(cl_clean)
            if len(", ".join(picked)) >= max_chars or len(picked) >= 2:
                break
    if not picked:
        return ""
    # Drop trailing complete clauses before ever trimming inside a clause.
    while len(picked) > 1 and len(", ".join(picked)) > max_chars:
        picked.pop()
    snippet = ", ".join(picked).strip(" ,;.")
    if len(snippet) > max_single_clause:
        snippet = _trim_clean_clause_boundary(snippet, max_chars=max_single_clause)
    return snippet


def _infer_concise_box_posture(box_data, box_prompt_text: str = "") -> str:
    # 1. Prefer isolated scenario pose_text first so DiT concise_layout preserves real dynamic verbs
    pose_hint = str((box_data.get("pose_text") if isinstance(box_data, dict) else "") or "").strip()
    if pose_hint:
        clean_hint = _CONCISE_SUBJECT_PREFIX_RE.sub("", pose_hint).strip(" ,;.")
        action_lead = _strip_wearing_outfit_tail(clean_hint)
        if action_lead:
            # Keep concise natural-prose pose hints intact instead of slicing at internal
            # descriptive commas (e.g. "with sharp, courteous poise" -> must not clip at "with sharp").
            if len(action_lead) <= 120:
                return _clean_global_prompt_punctuation(action_lead)
            dyn_lead = _extract_dynamic_action_snippet(action_lead)
            if dyn_lead:
                return dyn_lead
            return _trim_clean_clause_boundary(action_lead, max_chars=140)
        if clean_hint and len(clean_hint) <= 120:
            return _clean_global_prompt_punctuation(clean_hint)
        dyn_pose = _extract_dynamic_action_snippet(pose_hint)
        if dyn_pose:
            return dyn_pose
        if clean_hint:
            return _trim_clean_clause_boundary(clean_hint, max_chars=140)

    # 2. Extract dynamic action clauses from box_prompt_text before falling back to static labels
    dyn_from_prompt = _extract_dynamic_action_snippet(str(box_prompt_text or ""))
    if dyn_from_prompt:
        return dyn_from_prompt

    text_l = str(box_prompt_text or "").lower()
    if re.search(r"\b(?:hands[\s-]+and[\s-]+knees|all[\s-]+fours)\b", text_l):
        return "on hands and knees"
    if _is_horizontal_pose_text(text_l):
        return "lying"
    if re.search(r"\b(?:straddling|straddle|cowgirl|mounted)\b", text_l):
        return "straddling"
    if re.search(r"\b(?:kneeling|crouching|squatting)\b", text_l):
        return "kneeling"
    if _is_seated_pose_text(text_l):
        return "seated"
    if re.search(r"\b(?:embracing|embrace|kissing|cuddling|spooning)\b", text_l):
        return "embracing closely"
    if re.search(r"\b(?:walking|stepping|striding)\b", text_l):
        return "walking"
    if re.search(r"\b(?:leaning)\b", text_l):
        return "leaning"
    if re.search(r"\b(?:standing)\b", text_l):
        return "standing"
    c = (box_data.get("coords") if isinstance(box_data, dict) else None) or [0.0, 0.0, 1.0, 1.0]
    try:
        x1, y1, x2, y2 = [float(v) for v in c[:4]]
        bw = max(0.01, x2 - x1)
        bh = max(0.01, y2 - y1)
        ar = bw / bh
        if ar >= 1.35:
            return "lying"
        if 0.75 <= ar < 1.35 and y1 >= 0.30:
            return "seated"
        if bh <= 0.60 and y2 >= 0.80:
            return "kneeling"
    except Exception:
        pass
    return "in a natural pose"


def _build_concise_pass0_positional_layout(
    boxes,
    box_genders,
    pass0_regional_prompts=None,
    raw_user_prompt="",
    global_stage_prompt="",
    is_booru=False,
    interactive_duo=False,
    bridge_tag_by_box=None,
    phallus_replacement="",
    cast_pairing="Auto/Any",
    strapon_active=False,
) -> str:
    """
    Builds a concise left-to-right positional stunt-double layout summary for
    multi-character Pass 0 prompts across ALL architectures (UNets and DiTs),
    with ZERO Character LoRA triggers and ZERO zone-specific props/lighting.
    For interactive physical-contact duos (interactive_duo=True, n==2), synthesizes
    a cohesive central paired description instead of left/right splitting.
    """
    if not boxes or len(boxes) < 2:
        return ""
    if pass0_regional_prompts is None:
        pass0_regional_prompts = {}
    if bridge_tag_by_box is None:
        bridge_tag_by_box = {}

    sorted_boxes = sorted(
        boxes,
        key=lambda b: ((b.get("coords") or [0, 0, 1, 1])[0] + (b.get("coords") or [0, 0, 1, 1])[2]) / 2.0,
    )
    n = len(sorted_boxes)
    is_yuri_multi = (str(cast_pairing or "").strip() == "Yuri" and n >= 2)
    effective_strapon = bool(
        strapon_active
        or any("strap-on" in str(v or "").lower() or "strap on" in str(v or "").lower() for v in bridge_tag_by_box.values())
    )
    female_count = n if is_yuri_multi else sum(1 for b in sorted_boxes if box_genders.get(int(b.get("id", 0)), "female") == "female")
    male_count = n - female_count
    is_mixed = (female_count > 0 and male_count > 0)

    def _apply_box_bridge_and_phallus(bid: int, clause: str) -> str:
        out_clause = _resolve_phallus_placeholder(clause, phallus_replacement) if phallus_replacement else clause
        b_tag = str(bridge_tag_by_box.get(bid) or "").strip()
        if b_tag and b_tag.lower() not in out_clause.lower():
            out_clause = f"{out_clause}, {b_tag}" if out_clause else b_tag
        return out_clause

    if interactive_duo and n == 2:
        if is_booru:
            if is_yuri_multi:
                header = (
                    "2girls, yuri, strap-on, interacting closely together in the center:"
                    if effective_strapon
                    else "2girls, yuri, interacting closely together in the center:"
                )
            elif female_count == 2 and male_count == 0:
                header = "2girls interacting closely together in the center:"
            elif female_count == 1 and male_count == 1:
                header = "1girl, 1boy, couple interacting closely together in the center:"
            else:
                header = "2boys interacting closely together in the center:"
        else:
            if is_yuri_multi:
                header = (
                    "two women, lesbian couple, wearing a strap-on, together in the center:"
                    if effective_strapon
                    else "two women, lesbian couple together in the center:"
                )
            elif female_count == 2 and male_count == 0:
                header = "two women together in the center:"
            elif female_count == 1 and male_count == 1:
                header = "a man and a woman together in the center:"
            else:
                header = "two men together in the center:"

        paired_clauses = []
        for b in sorted_boxes:
            bid = int(b.get("id", 0))
            raw_p = b.get("pose_text") or pass0_regional_prompts.get(bid) or b.get("pass0_prompt") or ""
            if phallus_replacement:
                raw_p = _resolve_phallus_placeholder(raw_p, phallus_replacement)
            posture = _infer_concise_box_posture(b, raw_p)
            posture = _apply_box_bridge_and_phallus(bid, posture)
            if is_mixed:
                g = box_genders.get(bid, "female")
                g_lbl = ("boy" if g == "male" else "girl") if is_booru else ("man" if g == "male" else "woman")
                paired_clauses.append(f"{g_lbl} {posture}")
            else:
                paired_clauses.append(posture)
        return _resolve_phallus_placeholder(f"{header} {', '.join(paired_clauses)}", phallus_replacement) if phallus_replacement else f"{header} {', '.join(paired_clauses)}"

    if n == 2:
        pos_labels = ["on the left", "on the right"]
    elif n == 3:
        pos_labels = ["left", "center", "right"]
    elif n == 4:
        pos_labels = ["far left", "left-center", "right-center", "far right"]
    elif n == 5:
        pos_labels = ["far left", "mid-left", "center", "mid-right", "far right"]
    else:
        pos_labels = ["far left", "second from left", "left-center", "right-center", "second from right", "far right"]

    if is_booru:
        if is_yuri_multi:
            yuri_hdr = f"{female_count}girls, yuri"
            if effective_strapon:
                yuri_hdr = f"{yuri_hdr}, strap-on"
            header = f"{yuri_hdr}:"
        elif female_count > 0 and male_count > 0:
            f_tag = "1girl" if female_count == 1 else f"{female_count}girls"
            m_tag = "1boy" if male_count == 1 else f"{male_count}boys"
            header = f"{f_tag}, {m_tag}:"
        elif female_count > 0:
            header = f"{female_count}girls:"
        else:
            header = f"{male_count}boys:"
    else:
        num_words = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
        if is_yuri_multi:
            yuri_lbl = "lesbian couple" if female_count == 2 else "lesbian group"
            yuri_hdr = f"{num_words.get(female_count, str(female_count))} women, {yuri_lbl}"
            if effective_strapon:
                yuri_hdr = f"{yuri_hdr}, wearing a strap-on"
            header = f"{yuri_hdr}:"
        elif female_count > 0 and male_count > 0:
            f_w = "one woman" if female_count == 1 else f"{num_words.get(female_count, str(female_count))} women"
            m_w = "one man" if male_count == 1 else f"{num_words.get(male_count, str(male_count))} men"
            header = f"{f_w} and {m_w}:"
        elif female_count > 0:
            header = f"{num_words.get(female_count, str(female_count))} women:"
        else:
            header = f"{num_words.get(male_count, str(male_count))} men:"

    slot_clauses = []
    for idx, b in enumerate(sorted_boxes):
        bid = int(b.get("id", 0))
        raw_p = b.get("pose_text") or pass0_regional_prompts.get(bid) or b.get("pass0_prompt") or ""
        if phallus_replacement:
            raw_p = _resolve_phallus_placeholder(raw_p, phallus_replacement)
        pos_lbl = pos_labels[idx] if idx < len(pos_labels) else f"position {idx + 1}"
        posture = _infer_concise_box_posture(b, raw_p)
        posture = _apply_box_bridge_and_phallus(bid, posture)
        posture = _dedupe_position_labels(posture, pos_lbl)
        has_pos = _clause_has_position_label(posture, pos_lbl)
        if is_mixed:
            g = box_genders.get(bid, "female")
            g_lbl = ("boy" if g == "male" else "girl") if is_booru else ("man" if g == "male" else "woman")
            clause_txt = f"{g_lbl} {posture}" if has_pos else f"{g_lbl} {posture} {pos_lbl}"
        else:
            clause_txt = posture if has_pos else f"{posture} {pos_lbl}"
        slot_clauses.append(_dedupe_position_labels(clause_txt, pos_lbl))

    result_layout = _clean_global_prompt_punctuation(f"{header} {', '.join(slot_clauses)}")
    return _resolve_phallus_placeholder(result_layout, phallus_replacement) if phallus_replacement else result_layout


def _strip_booru_1person(text):
    if not text or not isinstance(text, str):
        return text
    cleaned = re.sub(r"(?<!\w)1\s*person(?!\w)\s*,?\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    return cleaned.strip(" ,")


_BOORU_SINGLE_COUNT_SEG_RE = re.compile(
    r"^\(*\s*(?:1[\s_]*girl|1[\s_]*boy|solo)(?:\s*:\s*[0-9.]+)?\s*\)*$",
    re.IGNORECASE,
)


_BOORU_SOLO_SEG_RE = re.compile(
    r"^\(*\s*solo(?:\s*:\s*[0-9.]+)?\s*\)*$",
    re.IGNORECASE,
)


def _strip_booru_single_count_tags(text, strip_solo_only: bool = False):
    """
    Strips standalone single-subject/solo Danbooru tags ('1girl', '1boy', 'solo') from
    regional box prompts on multi-cast UNet runs so regional boxes never double-count
    against the global '2girls'/'3girls' prompt. When strip_solo_only=True, removes only
    standalone 'solo' tags.
    """
    if not text or not isinstance(text, str):
        return text or ""
    seg_re = _BOORU_SOLO_SEG_RE if strip_solo_only else _BOORU_SINGLE_COUNT_SEG_RE
    kept = []
    for seg in text.split(","):
        tok = seg.strip()
        if not tok:
            continue
        if seg_re.match(tok):
            continue
        if strip_solo_only:
            cleaned_tok = re.sub(
                r"^(?:\(*\s*solo(?:\s*:\s*[0-9.]+)?\s*\)*\s+)+",
                "",
                tok,
                flags=re.IGNORECASE,
            ).strip()
        else:
            cleaned_tok = re.sub(
                r"^(?:\(*\s*(?:1[\s_]*girl|1[\s_]*boy|solo)(?:\s*:\s*[0-9.]+)?\s*\)*\s+)+",
                "",
                tok,
                flags=re.IGNORECASE,
            ).strip()
            cleaned_tok = re.sub(
                r"(?<![\w-])(?:1_?girl|1_?boy)(?![\w-])",
                "",
                cleaned_tok,
                flags=re.IGNORECASE,
            )
        cleaned_tok = re.sub(r"\s{2,}", " ", cleaned_tok).strip(" ,")
        if cleaned_tok:
            kept.append(cleaned_tok)
    return ", ".join(kept)


_RATIO_BRACKET_RE = re.compile(r"\[\s*\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?\s*\]")


_LOWER_BODY_SEGMENT_RE = re.compile(
    r"\b(?:[\w-]*boots?|[\w-]*shoes?|[\w-]*heels?|[\w-]*sneakers?|[\w-]*sandals?|[\w-]*stockings?|thigh[\s_-]?highs?|ankle[\w-]*)\b",
    re.IGNORECASE,
)


_LOWER_BODY_CLAUSE_RE = re.compile(
    r"(?:\s*\b(?:and|with|in|wearing)\b\s+(?:[\w-]+\s+){0,2})?\b(?:[\w-]*boots?|[\w-]*shoes?|[\w-]*heels?|[\w-]*sneakers?|[\w-]*sandals?|[\w-]*stockings?|thigh[\s_-]?highs?|ankle(?:\s+[\w-]+)?)\b",
    re.IGNORECASE,
)


def _strip_ratio_tags(text):
    if not text or not isinstance(text, str):
        return text or ""
    cleaned = _RATIO_BRACKET_RE.sub("", text)
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip(" ,")


_TALL_BOX_CROP_FRAMING_RE = re.compile(
    r"(?:"
    r"(?:with\s+)?(?<![\w-])(?:waist|thighs)[\s_-]+up(?:\s+(?:character\s+framing|fashion\s+portrait|framing))?(?![\w-])"
    r"|(?<![\w-])framing\s+the\s+subject\s+from\s+the\s+(?:mid[\s_-]+)?thighs\s+upward(?![\w-])"
    r"|(?:with\s+)?(?<![\w-])cowboy\s+shot(?:\s+framing)?(?![\w-])"
    r"|(?:with\s+)?(?<![\w-])upper[\s_-]+body(?:\s+(?:shot|framing|portrait))?(?![\w-])"
    r"|(?:with\s+)?(?<![\w-])close[\s_-]*up(?:\s+(?:shot|framing|portrait))?(?![\w-])"
    r"|(?:with\s+)?(?<![\w-])portrait(?:\s+(?:shot|framing))?(?![\w-])"
    r")",
    re.IGNORECASE,
)


def _strip_tall_box_crop_framing(text):
    if not text or not isinstance(text, str):
        return text or ""
    cleaned = _TALL_BOX_CROP_FRAMING_RE.sub("", text)
    cleaned = re.sub(r"\b(?:with|in|of)\s*(?=,|$)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip(" ,")


def _strip_lower_body_segments(text):
    if not text or not isinstance(text, str):
        return ""
    out = []
    for raw_seg in text.split(","):
        seg = raw_seg.strip()
        if not seg:
            continue
        if not _LOWER_BODY_SEGMENT_RE.search(seg):
            out.append(seg)
            continue
        words = seg.split()
        if len(words) > 4 or re.search(r"\b(and|with)\b", seg, re.IGNORECASE):
            cleaned = _LOWER_BODY_CLAUSE_RE.sub("", seg)
            cleaned = re.sub(r"\s+\b(and|with)\b\s*$", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.")
            if cleaned and not _LOWER_BODY_SEGMENT_RE.search(cleaned):
                out.append(cleaned)
    return re.sub(r",\s*,+", ", ", ", ".join(out)).strip(" ,")
