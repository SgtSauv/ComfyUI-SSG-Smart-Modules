# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/catfishin_engines/prompt_tokens.py
# Status: Domain Prompt Slicing, Eye-Color Descriptor Extraction, DNA Face-Crop Sanitization & LoRA Identity Token Helpers for SSG Catfishin'.
# ==========================================================================

import re

from ssg_prompt_core import sanitize_prompt_tokens

# ==========================================================================
# 1. REGEX & DOMAIN PATTERN CONSTANTS
# ==========================================================================

EYE_OCCLUSION_RE = re.compile(
    r"(?<![a-z])(?:eye[_\s-]?patch|medical[_\s-]?patch|eyewear|sunglasses|glasses|monocle|blindfold|visor|goggles|mask)(?![a-z])",
    re.IGNORECASE,
)
EYE_AREA_TEXT_RE = re.compile(
    r"(?<![a-z])(?:eye[_\s-]?patch|medical[_\s-]?patch|eyewear|sunglasses|glasses|monocle|blindfold|visor|goggles|mask|eyeliner|eyeshadow|eye[_\s-]?makeup|across[_\s-]+(?:both[_\s-]+)?eyes?|over[_\s-]+(?:the[_\s-]+)?(?:left[_\s-]+|right[_\s-]+)?eye)(?![a-z])",
    re.IGNORECASE,
)
RAW_LORA_SYNTAX_RE = re.compile(r"<lora:[^>]+>", re.IGNORECASE)
BODY_CLAUSE_RE = re.compile(
    r"(?<![a-z])(?:"
    r"(?:[a-z]+[\s_-])*breasts?|bust|cleavage(?:[\s_-]*cutout)?|underboob|sideboob|nipples?|areolae?|(?:large[\s_-])?pectorals?|"
    r"(?:[a-z]+[\s_-])*chest|"
    r"(?:curvy|flat|small|hyper[\s_-]?curvy)[\s_-]?rear|hips[\s_-]+and[\s_-]+rear|buttocks?|(?:flat|small|large|huge|hyper)[\s_-]?ass|"
    r"(?:[a-z]+[\s_-])*hips?|(?:[a-z]+[\s_-])*waist(?:ed)?|"
    r"(?:[a-z]+[\s_-])*midriff|(?:[a-z]+[\s_-])*navel(?:[\s_-]*piercing)?|"
    r"(?:[a-z]+[\s_-])*thighs?|legs?|"
    r"stature|"
    r"(?:toned[\s_-]+)?athletic[\s_-]+(?:build|v-taper[\s_-]+build)|"
    r"(?:muscular|shredded|obese|chubby|soft|curvy|inverted[\s_-]+triangle)[\s_-]+build|"
    r"(?:slight|petite|slender|emaciated|broad|bulky|hulking|massive)[\s_-]+(?:petite[\s_-]+)?frame|"
    r"petite_frame|massive_frame|broad_shoulders|soft_body|"
    r"(?:hourglass|pear-shaped|apple-shaped|straight[\s_-]+slender|straight-waisted)[\s_-]+figure|"
    r"hourglass_figure|pear_shape|apple_shape|inverted_triangle"
    r")(?![a-z])",
    re.IGNORECASE,
)
BODY_BOORU_EXACT = {
    "short", "tall", "very_tall", "extremely_short", "giant", "towering",
    "emaciated", "slender", "broad_shoulders", "bulky", "hulking",
    "obese", "chubby", "soft_body", "toned", "fit", "muscular",
    "shredded", "highly_muscular", "flat_chest", "chest", "breasts", "cleavage",
    "pectorals", "large_pectorals", "midriff", "bare_midriff", "navel",
    "hips", "wide_hips", "thighs", "thick_thighs", "buttocks", "waist",
    "narrow_waist", "thick_waist", "straight_waist",
    "flat_ass", "small_ass", "large_ass", "huge_ass", "hyper_ass",
    "hourglass_figure", "pear_shape", "apple_shape", "inverted_triangle",
}
EYE_COLOR_RE = re.compile(
    r"(?<![a-z])(?:"
    r"(?:(?:light|dark|deep|bright|pale|vivid|piercing|glowing|icy|ice|warm|cool|soft|muted|rich|blood|fiery|canary|sapphire|emerald|ruby|crimson|honey|amethyst|obsidian|quicksilver|electric|glacial|rose|chestnut|golden|silver|metallic)[\s_-]+)*"
    r"(?:red|crimson|scarlet|ruby|blue|sapphire|azure|cobalt|navy|cyan|aqua|teal|green|emerald|lime|hazel|brown|chestnut|amber|gold|golden|yellow|orange|violet|purple|amethyst|lavender|pink|rose|gray|grey|silver|black|obsidian|white|glowing|heterochromatic|heterochromia)"
    r"[\s_-]+eyes?"
    r"|heterochromia(?:[\s_-]+eyes?)?"
    r")(?![a-z])",
    re.IGNORECASE,
)
EYE_MOUTH_ZONE_RATIO = 0.62
DOMAIN_NOISE_RE = re.compile(
    r"^(?:masterpiece|best quality|high quality|good quality|normal quality|worst quality|low quality|"
    r"highres|absurdres|ultra detailed|extremely detailed|highly detailed|8k|4k|"
    r"score_\d+(?:_up)?|source_\w+|rating_\w+|"
    r"1girl|1boy|2girls|2boys|solo|duo|multiple girls|multiple boys|"
    r"full body|upper body|lower body|cowboy shot|portrait|close-up|medium shot|wide shot|"
    r"indoors|outdoors|simple background|white background|depth of field|bokeh|"
    r"cinematic lighting|soft lighting|natural lighting|studio lighting|dramatic lighting)$",
    re.IGNORECASE,
)
DOMAIN_PATTERNS = {
    "face": (
        re.compile(
            r"(?<![a-z])(?:smil(?:e|ing)|grin(?:ning)?|smirk(?:ing)?|frown(?:ing)?|pout(?:ing)?|scowl(?:ing)?|glar(?:e|ing)|"
            r"angry|annoyed|sad|cry(?:ing)?|tears?|teary|happy|cheerful|laugh(?:ing)?|giggl(?:e|ing)|blush(?:ing)?|flushed|"
            r"embarrassed|shy|surprised|shocked|seductive|sultry|smug|playful|teasing|mischievous|ahegao|orgasm|ecstasy|"
            r"aroused|bedroom[\s_-]+eyes|heavy[\s_-]+breathing|sweatdrop|expression(?:less)?|stoic|serious|confused|worried|"
            r"scared|fearful|nervous|yandere|tsundere|dazed|drunk|sleepy|tired|bored|wink(?:ing)?|one[\s_-]+eye[\s_-]+closed|"
            r"closed[\s_-]+eyes|squint(?:ing)?|raised[\s_-]+eyebrows?|furrowed[\s_-]+brows?|eyebrows?|"
            r"tongue(?:[\s_-]+out)?|licking(?:[\s_-]+lips)?|open[\s_-]+mouth|mouth[\s_-]+open|closed[\s_-]+mouth|"
            r"parted[\s_-]+lips|pursed[\s_-]+lips|biting[\s_-]+lips?|puckered[\s_-]+lips|lips?|lipstick|lip[\s_-]+gloss|"
            r"fangs?|sharp[\s_-]+teeth|teeth|saliva|drool(?:ing)?|kiss(?:ing)?|cat[\s_-]+mouth|wavy[\s_-]+mouth|"
            r"gasp(?:ing)?|pant(?:ing)?|looking[\s_-]+at[\s_-]+(?:viewer|camera|another)|eye[\s_-]+contact|direct[\s_-]+gaze|"
            r"looking[\s_-]+(?:away|aside|up|down|back|to[\s_-]+the[\s_-]+side)|sideways[\s_-]+glance|glanc(?:e|ing)|"
            r"staring|gaze|upturned[\s_-]+eyes|rolling[\s_-]+eyes|cross-eyed|freckles|mole|beauty[\s_-]+mark|dimples|"
            r"face[\s_-]+paint|facial[\s_-]+scar|beard|mustache|stubble|makeup|eyeliner|eyeshadow|mascara)(?![a-z])|(?::[3dpo]\b)",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?<![a-z])(?:dress|skirt|shirt|jacket|coat|pants|jeans|shorts|bikini|lingerie|armor|breasts?|bust|cleavage|"
            r"thighs?|gloves?|boots?|shoes?|heels?|socks?|thighhighs|stockings|barefoot|"
            r"long[\s_-]+\w*[\s_-]*hair|short[\s_-]+\w*[\s_-]*hair|ponytail|twintails)(?![a-z])",
            re.IGNORECASE,
        ),
    ),
    "eyes": (
        re.compile(
            r"(?<![a-z])(?:eyes?|iris(?:es)?|pupils?|sclera|heterochromi(?:a|c)|eyelash(?:es)?|lashes|eyelids?|"
            r"eyeliner|eyeshadow|eye[\s_-]+makeup|mascara|wink(?:ing)?|half[\s_-]?closed[\s_-]+eyes?|narrowed[\s_-]+eyes?|"
            r"wide[\s_-]+eyes?|wide-eyed|sparkling[\s_-]+eyes?|glowing[\s_-]+eyes?|empty[\s_-]+eyes?|"
            r"heart-shaped[\s_-]+pupils?|slit[\s_-]+pupils?|cat[\s_-]+eyes?|tareme|tsurime|sanpaku|jitome|"
            r"glasses|eyeglasses|sunglasses|goggles|monocle|eye[\s_-]?patch|blindfold|visor|teary[\s_-]+eyes?|watery[\s_-]+eyes?)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:looking[\s_-]+at[\s_-]+(?:viewer|camera)|eyebrows?)(?![a-z])", re.IGNORECASE),
    ),
    "hair": (
        re.compile(
            r"(?<![a-z])(?:hair(?:style|cut|band|pin|clip|tie|bow|ribbon|ornament)?|bangs|fringe|ahoge|ponytail|"
            r"twin[\s_-]?tails?|pigtails?|braids?|braided|hair[\s_-]+bun|double[\s_-]+bun|chignon|bob[\s_-]+cut|"
            r"pixie[\s_-]+cut|hime[\s_-]+cut|wolf[\s_-]+cut|undercut|mullet|mohawk|afro|dreadlocks|cornrows|"
            r"curls|curly[\s_-]+hair|wavy[\s_-]+hair|straight[\s_-]+hair|messy[\s_-]+hair|sidelocks|drill[\s_-]+hair|"
            r"ringlets|headband|scrunchie|tiara|crown|circlet|veil|hat|cap|beanie|beret|fedora|hood|helmet|"
            r"headset|headphones|horns?|antlers|halo|(?:cat|fox|wolf|bunny|rabbit|dog|elf|pointy|animal)[\s_-]+ears?|"
            r"kemonomimi|blonde|brunette|redhead|ginger|(?:silver|white|black|pink|blue|green|purple|red|gold|brown|grey|gray)-haired)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:pubic[\s_-]+hair|armpit[\s_-]+hair|body[\s_-]+hair|chest[\s_-]+hair|facial[\s_-]+hair)(?![a-z])", re.IGNORECASE),
    ),
    "clothing": (
        re.compile(
            r"(?<![a-z])(?:dress|gown|sundress|skirt|miniskirt|shirt|t-shirt|blouse|crop[\s_-]+top|tank[\s_-]+top|"
            r"camisole|tube[\s_-]+top|halter|sweater|cardigan|hoodie|jacket|coat|blazer|vest|waistcoat|suit|tuxedo|"
            r"uniform|serafuku|maid|kimono|yukata|cheongsam|qipao|hanfu|bodysuit|leotard|jumpsuit|romper|overalls|"
            r"catsuit|plugsuit|armor|armour|breastplate|pauldrons|cuirass|chainmail|cloak|cape|mantle|robe|tunic|"
            r"poncho|shawl|scarf|pants|trousers|jeans|shorts|hotpants|leggings|tights|pantyhose|stockings|thighhighs|"
            r"garter|bikini|swimsuit|lingerie|bra|bralette|corset|bustier|panties|underwear|apron|collar|choker|"
            r"necktie|bow[\s_-]?tie|ribbon|belt|sash|suspenders|sleeves|off-shoulder|strapless|backless|neckline|"
            r"turtleneck|frills?|frilled|lace|lacy|ruffles?|ruffled|silk|satin|velvet|denim|leather|latex|vinyl|"
            r"mesh|fishnet|sheer|see-through|plaid|tartan|striped|polka[\s_-]+dot|floral[\s_-]+print|embroider(?:ed|y)|"
            r"outfit|costume|attire|garment|clothing|clothes)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:hair[\s_-]+ribbon|hair[\s_-]+bow)(?![a-z])", re.IGNORECASE),
    ),
    "anatomy": (
        re.compile(
            r"(?<![a-z])(?:breasts?|bust(?:y)?|bosom|chest|flat[\s_-]+chest|cleavage|sideboob|underboob|nipples?|areolae?|"
            r"pectorals?|pecs|torso|midriff|belly|stomach|navel|abs|abdominal|ribcage|collarbone|clavicle|decollete|"
            r"bare[\s_-]+shoulders|waist|hips|curvy|hourglass|plump|voluptuous|slender|petite|athletic|muscular|toned|"
            r"(?:pale|fair|tan|tanned|dark|brown|ebony|olive|glossy|oiled|wet)[\s_-]+skin|tan[\s_-]?lines?|sweaty|sweat|"
            r"body[\s_-]+freckles|stretch[\s_-]+marks|tattoo)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:hair|shoes?|boots?|gloves?|hat)(?![a-z])", re.IGNORECASE),
    ),
    "hands": (
        re.compile(
            r"(?<![a-z])(?:hands?|fingers?|palm|wrists?|knuckles|gloves?|gauntlets?|mittens?|nails?|nail[\s_-]+polish|"
            r"manicure|claws|rings?|bracelets?|bangle|wristband|wristwatch|cuffs|handcuffs|shackles|"
            r"holding|grasping|gripping|clenching|pointing|peace[\s_-]+sign|v[\s_-]+sign|thumbs[\s_-]+up|waving|fist)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:toenails?|earrings?|nose[\s_-]+ring|lip[\s_-]+ring)(?![a-z])", re.IGNORECASE),
    ),
    "feet": (
        re.compile(
            r"(?<![a-z])(?:foot|feet|barefoot|bare[\s_-]+feet|toes?|soles?|high[\s_-]+heels?|stilettos?|ankles?|anklets?|"
            r"shoes?|boots?|sneakers?|trainers|sandals?|flip-flops|slippers?|loafers|mary[\s_-]+janes|pumps|wedges|"
            r"platform[\s_-]+shoes?|geta|zori|socks?|thighhighs|thigh[\s_-]+highs|stockings|leg[\s_-]+warmers|"
            r"toenails?|pedicure|footwear)(?![a-z])",
            re.IGNORECASE,
        ),
        re.compile(r"(?<![a-z])(?:head|hair|eyes?|mouth)(?![a-z])", re.IGNORECASE),
    ),
}

# ==========================================================================
# 2. DNA, EYE DESCRIPTOR & DOMAIN TOKEN HELPERS
# ==========================================================================

def extract_dna_prompt(dna_payload, is_tag_dialect=False):
    if not isinstance(dna_payload, dict):
        return ""
    compiled = dna_payload.get("compiled_dialects")
    if isinstance(compiled, dict):
        bucket = compiled.get("positive")
        if isinstance(bucket, dict):
            order = ("booru", "pony", "prose", "natural") if is_tag_dialect else ("natural", "prose", "booru", "pony")
            for key in order:
                val = bucket.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
    fallback = dna_payload.get("_compiled_positive")
    if isinstance(fallback, str) and fallback.strip():
        return fallback.strip()
    return ""

def get_default_eyes_prompt(is_tag_dialect=False):
    if is_tag_dialect:
        return "detailed eyes, intricate iris, clear pupils, crisp eyelids, sharp eyelashes, glossy catchlights"
    return "detailed expressive eyes, sharp iris texture, clear pupils, crisp eyelids, crisp eyelashes, natural catchlights"

def extract_eye_color_descriptors(raw_prompt, is_tag_dialect=False):
    """
    Extracts eye-color, iris, pupil, and heterochromia descriptors from either
    Booru tag lists or natural-prose prompts so the eyes detailer pass reinforces
    the character's existing eye color instead of drifting.
    """
    if not raw_prompt or not isinstance(raw_prompt, str):
        return ""
    cleaned = RAW_LORA_SYNTAX_RE.sub(" ", raw_prompt).strip()
    if not cleaned:
        return ""

    parts = []
    seen = set()

    def _add_desc(text):
        val = str(text or "").strip(" ,;-")
        if not val:
            return
        if not is_tag_dialect:
            val = re.sub(
                r"^(?:(?:a|an|the)\s+)?(?:(?:young|tall|short|petite|slender|beautiful|handsome|cute|pretty|athletic)\s+)*"
                r"(?:woman|man|girl|boy|character|person|subject|figure)\s+(?:with|has|having)\s+",
                "",
                val,
                flags=re.IGNORECASE,
            ).strip(" ,;-")
        if not val:
            return
        key = val.lower()
        if key not in seen:
            seen.add(key)
            parts.append(val)

    for m in EYE_COLOR_RE.finditer(cleaned):
        _add_desc(m.group(0))

    domain_eyes = extract_domain_prompt_tokens(cleaned, "eyes", is_tag_dialect=is_tag_dialect)
    if domain_eyes:
        for tok in domain_eyes.split(","):
            _add_desc(tok)

    return sanitize_prompt_tokens(parts)

def collect_eye_descriptors_from_dna(dna_payload, is_tag_dialect=False):
    if not isinstance(dna_payload, dict):
        return ""
    parts = []
    dna_str = extract_dna_prompt(dna_payload, is_tag_dialect=is_tag_dialect)
    if dna_str:
        extracted = extract_eye_color_descriptors(dna_str, is_tag_dialect=is_tag_dialect)
        if extracted:
            parts.append(extracted)
    for field_key in ("eye_color", "eyes", "iris_color", "left_eye_color", "right_eye_color", "heterochromia"):
        val = dna_payload.get(field_key)
        if isinstance(val, str) and val.strip():
            raw_val = val.strip()
            if field_key == "left_eye_color":
                parts.append(f"left eye {raw_val}")
            elif field_key == "right_eye_color":
                parts.append(f"right eye {raw_val}")
            elif "eye" in raw_val.lower() or "iris" in raw_val.lower() or "heterochromia" in raw_val.lower():
                parts.append(raw_val)
            else:
                parts.append(f"{raw_val} eyes")
    return sanitize_prompt_tokens(parts)

def collect_inherited_eye_descriptors(
    effective_telemetry=None,
    regional_boxes=None,
    face_to_box=None,
    compiled_positive="",
    parsed_salon_cfg=None,
    is_tag_dialect=False,
):
    """
    Collects inherited eye-color / iris descriptors for the eyes pass prompt from
    the character's regional box prompt, DNA payload, or global prompt.
    In multi-character regional scenes (2+ distinct boxes), returns empty here so
    per-crop regional isolation in _resolve_crop_domain_context binds each character's
    own eye color without cross-character bleed.
    """
    parts = []
    boxes = [b for b in (regional_boxes or []) if isinstance(b, dict)]
    matched_boxes = []
    if isinstance(face_to_box, dict):
        seen_ids = set()
        for mb in face_to_box.values():
            if isinstance(mb, dict):
                bid = int(mb.get("id", 0) or 0)
                if bid not in seen_ids:
                    seen_ids.add(bid)
                    matched_boxes.append(mb)

    if len(boxes) > 1 or len(matched_boxes) > 1:
        return ""

    target_box = matched_boxes[0] if len(matched_boxes) == 1 else (boxes[0] if len(boxes) == 1 else None)
    if target_box is not None:
        box_prompt = resolve_box_prompt(target_box, effective_telemetry)
        if box_prompt:
            ext = extract_eye_color_descriptors(box_prompt, is_tag_dialect=is_tag_dialect)
            if ext:
                parts.append(ext)
        box_dna = target_box.get("dna_payload")
        if isinstance(box_dna, dict):
            dna_ext = collect_eye_descriptors_from_dna(box_dna, is_tag_dialect=is_tag_dialect)
            if dna_ext:
                parts.append(dna_ext)

    if not parts and isinstance(effective_telemetry, dict):
        reg_manifest = effective_telemetry.get("regional_manifest", {})
        g_dna = reg_manifest.get("global_dna_payload") if isinstance(reg_manifest, dict) else None
        if isinstance(g_dna, dict):
            dna_ext = collect_eye_descriptors_from_dna(g_dna, is_tag_dialect=is_tag_dialect)
            if dna_ext:
                parts.append(dna_ext)
        g_pos = effective_telemetry.get("positive_prompt")
        if isinstance(g_pos, str) and g_pos.strip():
            ext = extract_eye_color_descriptors(g_pos, is_tag_dialect=is_tag_dialect)
            if ext:
                parts.append(ext)

    if not parts:
        fallback_sources = []
        if isinstance(parsed_salon_cfg, dict):
            custom_pos = parsed_salon_cfg.get("custom_positive")
            if isinstance(custom_pos, str) and custom_pos.strip():
                fallback_sources.append(custom_pos.strip())
        if isinstance(compiled_positive, str) and compiled_positive.strip():
            fallback_sources.append(compiled_positive.strip())
        for src in fallback_sources:
            ext = extract_eye_color_descriptors(src, is_tag_dialect=is_tag_dialect)
            if ext:
                parts.append(ext)

    return sanitize_prompt_tokens(parts)

def extract_domain_prompt_tokens(raw_prompt, domain, is_tag_dialect=False):
    """
    Extracts domain-targeted tokens/clauses for a Catfishin' detailer pass
    ('face', 'eyes', 'hair', 'clothing', 'anatomy', 'hands', 'feet') from either
    comma-separated Booru tags or natural-prose sentences while stripping
    unrelated scene/camera/body noise.
    """
    if not raw_prompt or not isinstance(raw_prompt, str):
        return ""
    rules = DOMAIN_PATTERNS.get(str(domain or "").strip().lower())
    if not rules:
        return ""
    include_re, exclude_re = rules

    cleaned = RAW_LORA_SYNTAX_RE.sub(" ", raw_prompt).strip()
    if not cleaned:
        return ""

    candidates = []
    has_prose = (not is_tag_dialect) and bool(re.search(r"[.!?]", cleaned))
    if has_prose:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|[;]+", cleaned) if s.strip()]
        for sent in sentences:
            core = re.sub(r"[.!?]+$", "", sent).strip()
            if not core:
                continue
            clauses = [c.strip() for c in re.split(r",\s*|\s+(?:and|while)\s+", core, flags=re.IGNORECASE) if c.strip()]
            candidates.extend(clauses)
    else:
        depth = 0
        buf = []
        for ch in cleaned:
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
            if ch in (",", "\n", ";") and depth == 0:
                tok = "".join(buf).strip()
                if tok:
                    candidates.append(tok)
                buf = []
            else:
                buf.append(ch)
        tail = "".join(buf).strip()
        if tail:
            candidates.append(tail)

    seen = set()
    matched = []
    face_override_re = re.compile(
        r"(?:tongue|smile|smirk|frown|pout|blush|mouth|lips|looking|gaze|wink|tears|crying|fangs)",
        re.IGNORECASE,
    )
    for raw_tok in candidates:
        tok = raw_tok.strip()
        if not tok:
            continue
        inner = re.sub(r"^\(+|\)+$", "", tok)
        inner = re.sub(r":[0-9.]+$", "", inner).strip()
        if not inner or DOMAIN_NOISE_RE.match(inner):
            continue
        if not include_re.search(inner):
            continue
        if exclude_re and exclude_re.search(inner):
            if domain != "face" or not face_override_re.search(inner):
                continue
        key = inner.lower()
        if key not in seen:
            seen.add(key)
            matched.append(tok)

    return ", ".join(matched)

def resolve_box_prompt(matched_box, effective_telemetry):
    if not isinstance(matched_box, dict):
        return ""
    bid = int(matched_box.get("id", 0) or 0)
    parts = []
    for field_name in ("prompt", "pose_text", "pass0_prompt"):
        val = matched_box.get(field_name)
        if isinstance(val, str) and val.strip():
            parts.append(val.strip())
    if isinstance(effective_telemetry, dict) and bid > 0:
        for map_key in ("regional_prompts", "pass0_regional_prompts"):
            rmap = effective_telemetry.get(map_key)
            if isinstance(rmap, dict):
                val = rmap.get(bid) or rmap.get(str(bid))
                if isinstance(val, str) and val.strip():
                    parts.append(val.strip())
        uslots = effective_telemetry.get("unified_slots")
        if isinstance(uslots, dict):
            sentry = uslots.get(f"slot_{bid}")
            if isinstance(sentry, dict):
                val = sentry.get("prompt")
                if isinstance(val, str) and val.strip():
                    parts.append(val.strip())
    return sanitize_prompt_tokens(parts)

def sanitize_dna_for_face_crop(dna_text, strip_eye_color=False):
    if not dna_text or not isinstance(dna_text, str):
        return ""

    text = dna_text.strip()
    if not text:
        return ""

    def _join_natural_list(items):
        clean = [x.strip() for x in items if x and x.strip()]
        if not clean:
            return ""
        if len(clean) == 1:
            return clean[0]
        if len(clean) == 2:
            return f"{clean[0]} and {clean[1]}"
        return ", ".join(clean[:-1]) + f", and {clean[-1]}"

    if "." in text:
        raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        cleaned_sentences = []
        for sent in raw_sentences:
            has_period = sent.endswith(".")
            core = sent[:-1].strip() if has_period else sent

            m_has = re.match(r"^(She|He|They)\s+(has|have)\s+(.+)$", core, re.IGNORECASE)
            if m_has:
                subj, verb, pred = m_has.group(1), m_has.group(2), m_has.group(3)
                pred_norm = re.sub(r"\bwith a firm,\s*rounded artificial shape\b", "with a firm rounded artificial shape", pred, flags=re.IGNORECASE)
                pred_norm = re.sub(r"\bheavy,\s*natural pendulous breasts\b", "heavy natural pendulous breasts", pred_norm, flags=re.IGNORECASE)
                pred_norm = re.sub(r"\ba flat,\s*lean chest\b", "a flat lean chest", pred_norm, flags=re.IGNORECASE)
                pred_norm = re.sub(r"\ba broad,\s*heavily built chest\b", "a broad heavily built chest", pred_norm, flags=re.IGNORECASE)

                raw_clauses = [c.strip() for c in re.split(r",\s+and\s+|,\s+|\s+and\s+", pred_norm) if c.strip()]
                kept_clauses = []
                for clause in raw_clauses:
                    if BODY_CLAUSE_RE.search(clause):
                        continue
                    if strip_eye_color and EYE_COLOR_RE.search(clause):
                        continue
                    kept_clauses.append(clause)
                if kept_clauses:
                    rebuilt = f"{subj} {verb} {_join_natural_list(kept_clauses)}"
                    cleaned_sentences.append(rebuilt + ("." if has_period else ""))
                continue

            m_with = re.match(r"^(.+?)\s+with\s+(.+)$", core, re.IGNORECASE)
            if m_with:
                head_part, with_part = m_with.group(1).strip(), m_with.group(2).strip()
                with_clauses = [c.strip() for c in re.split(r",\s+and\s+|,\s+|\s+and\s+", with_part) if c.strip()]
                kept_with = []
                for clause in with_clauses:
                    if BODY_CLAUSE_RE.search(clause):
                        continue
                    if strip_eye_color and EYE_COLOR_RE.search(clause):
                        continue
                    kept_with.append(clause)
                rebuilt = f"{head_part} with {_join_natural_list(kept_with)}" if kept_with else head_part
            else:
                rebuilt = core

            if BODY_CLAUSE_RE.search(rebuilt):
                sub_parts = [p.strip() for p in rebuilt.split(",") if p.strip()]
                sub_parts = [p for p in sub_parts if not BODY_CLAUSE_RE.search(p)]
                rebuilt = ", ".join(sub_parts)
            if strip_eye_color and rebuilt:
                rebuilt = EYE_COLOR_RE.sub("", rebuilt)

            rebuilt = re.sub(r"\s{2,}", " ", rebuilt)
            rebuilt = re.sub(r"\s*,\s*,+", ", ", rebuilt)
            rebuilt = rebuilt.strip(" ,;")
            if rebuilt:
                cleaned_sentences.append(rebuilt + ("." if has_period else ""))

        return " ".join(cleaned_sentences).strip()

    chunks = [c.strip() for c in text.split(",") if c.strip()]
    kept = []
    for chunk in chunks:
        low = chunk.lower().strip()
        if low in BODY_BOORU_EXACT:
            continue
        if BODY_CLAUSE_RE.search(chunk):
            continue
        if strip_eye_color and EYE_COLOR_RE.search(chunk):
            stripped = EYE_COLOR_RE.sub("", chunk).strip(" ,;-")
            if not stripped:
                continue
            chunk = re.sub(r"\s{2,}", " ", stripped)
        kept.append(chunk)

    return ", ".join(kept)

def extract_lora_identity_tokens(lora_item, include_gender_tag=False, fallback_gender=None):
    if not isinstance(lora_item, dict):
        return []
    tokens = []
    seen = set()

    def _push_unique(raw_tok):
        if not isinstance(raw_tok, str):
            return
        cleaned_tok = RAW_LORA_SYNTAX_RE.sub("", raw_tok)
        for part in cleaned_tok.split(","):
            clean = part.strip()
            if not clean:
                continue
            low = clean.lower()
            norm = re.sub(r"[\s_]+", " ", low).strip()
            if low in BODY_BOORU_EXACT or norm in BODY_BOORU_EXACT or BODY_CLAUSE_RE.search(clean):
                continue
            if low not in seen:
                seen.add(low)
                tokens.append(clean)

    anchor = lora_item.get("primary_anchor")
    anchor_clean = anchor.strip() if isinstance(anchor, str) and anchor.strip() else ""
    if anchor_clean:
        _push_unique(anchor_clean)

    selected = lora_item.get("selected_triggers")
    if isinstance(selected, list):
        for t in selected:
            _push_unique(t)

    if include_gender_tag:
        prov = lora_item.get("provenance") if isinstance(lora_item.get("provenance"), dict) else {}
        g = str(prov.get("gender") or "").strip().lower()
        cast_str = str(prov.get("cast") or "").strip().lower()
        fb_g = str(fallback_gender or "").strip().lower()
        has_gender_tok = ("1girl" in seen) or ("1boy" in seen) or bool(re.search(r"\b(1girl|1boy)\b", " ".join(tokens).lower()))
        if not has_gender_tok:
            if g == "male" or "1boy" in cast_str or (g not in ("female", "male") and fb_g == "male"):
                subj_tag = "1boy"
            else:
                subj_tag = "1girl"
            insert_idx = 1 if (anchor_clean and tokens and tokens[0].lower() == anchor_clean.lower()) else 0
            tokens.insert(insert_idx, subj_tag)
            seen.add(subj_tag)
    return tokens

def is_global_character_lora(lora_item):
    if not isinstance(lora_item, dict):
        return False
    if lora_item.get("bypass") is True or lora_item.get("enabled") is False:
        return False
    cls_low = str(lora_item.get("classification") or "").strip().lower()
    if cls_low in ("subject/character", "character", "subject"):
        return True
    if cls_low in ("attire/clothing", "detail/concept"):
        return False
    prov = lora_item.get("provenance") if isinstance(lora_item.get("provenance"), dict) else {}
    g = str(prov.get("gender") or "").strip().lower()
    cast_str = str(prov.get("cast") or "").strip().lower()
    if g in ("female", "male") or "1girl" in cast_str or "1boy" in cast_str:
        return True
    anchor = str(lora_item.get("primary_anchor") or "").lower()
    triggers = lora_item.get("selected_triggers") or lora_item.get("triggers") or []
    trig_blob = " ".join(str(t).lower() for t in triggers if isinstance(t, str))
    combined = f"{anchor} {trig_blob}"
    return any(tag in combined for tag in ("1girl", "1boy"))

def collect_detailer_triggers(detailer_loras):
    """
    Collects active trigger words from detailer_loras.
    Respects explicit selected_triggers lists verbatim (including empty []);
    only falls back to primary_anchor when selected_triggers is None or omitted.
    """
    if not detailer_loras or not isinstance(detailer_loras, list):
        return []

    tokens = []
    seen = set()
    for d_entry in detailer_loras:
        if not isinstance(d_entry, dict):
            continue
        raw_selected = d_entry.get("selected_triggers", None)
        if isinstance(raw_selected, list):
            candidates = [str(t).strip() for t in raw_selected if isinstance(t, str) and str(t).strip()]
        elif raw_selected is None:
            anchor = d_entry.get("primary_anchor")
            candidates = [str(anchor).strip()] if isinstance(anchor, str) and anchor.strip() else []
        else:
            candidates = []

        for tok in candidates:
            tok_key = tok.lower()
            if tok_key not in seen:
                seen.add(tok_key)
                tokens.append(tok)

    return tokens
