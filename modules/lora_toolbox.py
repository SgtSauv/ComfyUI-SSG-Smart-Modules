# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lora_toolbox.py
# Status: Zero-Wire Transceiver Contract, Dual-Stack Weight Isolation, SSG_LORA_STACK Hardware Serializer, Provenance & Centrifugal Separation, Tier-1 Directory Authority Classification Engine, Architecture Sync with SSOT Model Matrix & Live Bus Broadcasting
# ==========================================================================

import os
import re
import glob
import html
import json
import struct
import hashlib
import asyncio
import sqlite3
import statistics
import urllib.request
import urllib.error
from urllib.parse import urlparse
from aiohttp import web
import folder_paths
import comfy.sd
import comfy.utils
import server

from ssg_prompt_core import (
    parse_bus_lane,
    update_bus_lane,
    evict_node_from_backend_bus,
    SSG_BACKEND_BUS,
)
from ssg_civitai_sidecar import (
    build_civitai_opener,
    compute_file_sha256 as _shared_compute_file_sha256,
    ensure_civitai_sidecar_on_run,
    get_civitai_api_key,
    get_civitai_domain,
    get_lora_manager_settings as _shared_get_lora_manager_settings,
    get_lora_manager_folder_roots,
    get_lora_manager_examples_dirs,
    get_lora_manager_allowed_media_roots,
    is_allowed_civitai_url,
    is_path_within_roots,
    find_lora_manager_db_record,
    find_local_preview_media,
)
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_target_lora_family
)
from ssg_lora_cap import (
    apply_regional_lora_weight_cap_to_stack,
    delete_lora_weight_override,
    get_lora_weight_override,
    is_character_lora_entry,
    is_regional_lora_weight_locked,
    load_lora_weight_overrides,
    save_lora_weight_override,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"

# Re-exported sidecar/provenance metadata resolver & Klein variant checks
try:
    from .lora_engines import (
        reset_lora_metadata_cache,
        infer_family_from_path_hierarchy,
        _KLEIN_4B_TOKEN_RE,
        _KLEIN_9B_TOKEN_RE,
        _FLUX3_TOKEN_RE,
        _FLUX2_TOKEN_RE,
        _KLEIN_DISTILL_TOKEN_RE,
        _KLEIN_VARIANT_FAMILIES,
        _build_klein_probe,
        infer_lora_variant_from_path_and_meta,
        check_klein_variant_compatibility,
        check_lora_compatibility,
        get_lm_examples_directories,
        get_all_lora_search_roots,
        find_actual_lora_path,
        read_safetensors_header,
        compute_file_sha256,
        extract_high_frequency_dataset_tags,
        find_lora_manager_data,
        extract_generation_metadata_from_dict,
        LORA_RECOMMENDED_WEIGHT_MIN,
        LORA_RECOMMENDED_WEIGHT_MAX,
        _DESC_TAG_HEADING_RE,
        _DESC_PROSE_NOISE_RE,
        _DESC_TRAINING_SPEC_RE,
        _EXPLICIT_MAIN_TRIGGER_RE,
        _LORA_PROMPT_WEIGHT_RE,
        _DESC_WEIGHT_TEXT_RE,
        _strip_sidecar_html,
        _is_sparse_trained_words,
        _looks_like_tag_segment,
        _extract_explicit_main_trigger,
        _extract_description_bonus_tags,
        _clamp_lora_recommended_weight,
        _normalize_lora_ident,
        _collect_lora_image_weights,
        _extract_creator_recommended_weight,
        _LOCAL_LORA_META_CACHE,
        resolve_local_metadata,
    )
except ImportError:
    from lora_engines import (
        reset_lora_metadata_cache,
        infer_family_from_path_hierarchy,
        _KLEIN_4B_TOKEN_RE,
        _KLEIN_9B_TOKEN_RE,
        _FLUX3_TOKEN_RE,
        _FLUX2_TOKEN_RE,
        _KLEIN_DISTILL_TOKEN_RE,
        _KLEIN_VARIANT_FAMILIES,
        _build_klein_probe,
        infer_lora_variant_from_path_and_meta,
        check_klein_variant_compatibility,
        check_lora_compatibility,
        get_lm_examples_directories,
        get_all_lora_search_roots,
        find_actual_lora_path,
        read_safetensors_header,
        compute_file_sha256,
        extract_high_frequency_dataset_tags,
        find_lora_manager_data,
        extract_generation_metadata_from_dict,
        LORA_RECOMMENDED_WEIGHT_MIN,
        LORA_RECOMMENDED_WEIGHT_MAX,
        _DESC_TAG_HEADING_RE,
        _DESC_PROSE_NOISE_RE,
        _DESC_TRAINING_SPEC_RE,
        _EXPLICIT_MAIN_TRIGGER_RE,
        _LORA_PROMPT_WEIGHT_RE,
        _DESC_WEIGHT_TEXT_RE,
        _strip_sidecar_html,
        _is_sparse_trained_words,
        _looks_like_tag_segment,
        _extract_explicit_main_trigger,
        _extract_description_bonus_tags,
        _clamp_lora_recommended_weight,
        _normalize_lora_ident,
        _collect_lora_image_weights,
        _extract_creator_recommended_weight,
        _LOCAL_LORA_META_CACHE,
        resolve_local_metadata,
    )

# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_lora_toolbox",
    "display_name": "SSG LoRA Toolbox",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": True,
    "inputs": [
        {"name": "model", "type": "MODEL"},
        {"name": "clip", "type": "CLIP"}
    ],
    "outputs": [
        {"name": "model", "type": "MODEL"},
        {"name": "clip", "type": "CLIP"}
    ]
}

# ==========================================================================
# 2. PACK 2 CIVITAI SETTINGS READER (user/ssg_suite/ + ENV ONLY)
# ==========================================================================

ALLOWED_PREVIEW_MEDIA_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".mp4", ".webm", ".mov",
})


def get_lora_manager_settings():
    """
    Compatibility reader delegating to Pack 2's own ComfyUI/user/ssg_suite/ settings.
    Never probes sibling custom-node directories or settings.json files.
    """
    try:
        return _shared_get_lora_manager_settings()
    except Exception:
        return {}

# ==========================================================================
# 3. CENTRIFUGAL CLASSIFIERS & PROVENANCE EXTRACTION ENGINE
# ==========================================================================

_CACHED_FLUFF_SET = None
_CACHED_DANBOORU_MAP = None

RE_FEMALE = re.compile(r"\b(1girl|2girls|3girls|4girls|multiple\s+girls|girl|woman|female|lady|waifu|she|her)\b", re.IGNORECASE)
RE_MALE = re.compile(r"\b(1boy|2boys|3boys|4boys|multiple\s+boys|boy|man|male|guy|gentleman|husbando|he|him)\b", re.IGNORECASE)
RE_MULTI = re.compile(r"\b(2girls|3girls|4girls|5girls|multiple\s+girls|2boys|3boys|4boys|5boys|multiple\s+boys|duo|trio|group|crowd|couple)\b", re.IGNORECASE)
RE_MULTI_STEM = re.compile(
    r"(?:__and__|_and_|__and_|_and__|(?:^|[\s_\-./()\[\]])(?:duo|trio|group|couple|twins|character[\s_-]*pack|all[\s_-]*in[\s_-]*one|\d+[\s_-]*in[\s_-]*1)(?:$|[\s_\-./()\[\]]))",
    re.IGNORECASE,
)

SET_ATTIRE = {
    "skirt", "dress", "shirt", "jacket", "pants", "shorts", "gloves", "boots", "shoes",
    "sneakers", "heels", "sandals", "loafers", "footwear", "white footwear", "black footwear",
    "kneehighs", "knee highs", "tights", "leggings", "jewelry", "earrings", "necklace", "ring",
    "bracelet", "belt", "hairband", "hair tie", "hair ties", "hat", "cap", "sleeveless",
    "thighhighs", "socks", "barefoot", "hair ribbon", "bow", "ribbon", "collar", "choker",
    "cuffs", "wrist cuffs", "wristbands", "armbands", "gauntlets", "wrist gauntlets",
    "headband", "hairpins", "hair clips", "barrette", "tiara", "crown", "veil", "hood",
    "cloak", "cape", "scarf", "shawl", "wrap", "cardigan", "sweater", "hoodie", "coat",
    "trench coat", "blazer", "suit", "vest", "waistcoat", "corset", "bustier", "camisole",
    "tank top", "crop top", "tube top", "halterneck", "off-shoulder", "one-shoulder", "strapless",
    "backless", "plunging neckline", "v-neck", "crew neck", "turtleneck", "high collar",
    "mandarin collar", "sailor collar", "pleated skirt", "mini skirt", "pencil skirt",
    "a-line skirt", "maxi skirt", "long skirt", "denim skirt", "tiered skirt", "wrap skirt",
    "slitted skirt", "microskirt", "micro skirt", "miniskirt", "pencil dress", "bodycon dress", "slip dress", "sundress", "evening gown",
    "ballgown", "cocktail dress", "wedding dress", "cheongsam", "qipao", "kimono", "yukata",
    "hanbok", "maid", "maid apron", "school uniform", "serafuku", "blazer uniform",
    "sailor uniform", "gym uniform", "bloomers", "swimsuit", "one-piece swimsuit", "bikini",
    "monokini", "swimwear", "sarong", "cover-up", "leotard", "bodysuit", "catsuit",
    "unitard", "jumpsuit", "romper", "overalls", "apron", "lingerie", "bra", "panties",
    "underwear", "thong", "g-string", "garter belt", "garter straps", "stockings", "fishnets",
    "lace-up", "buckle", "zipper", "pocket", "strap", "straps", "chain"
}

SET_SCENE = {
    "flower", "blossom", "petals", "leaf", "tree", "plant", "nature", "sky", "cloud",
    "sun", "water", "sea", "ocean", "beach", "pool", "indoors", "outdoors", "room",
    "window", "door", "bed", "table", "chair", "sofa", "couch", "cushion", "pillow",
    "blanket", "curtain", "floor", "wall", "street", "road", "building", "city", "night",
    "day", "sunset", "sunrise", "dusk", "dawn", "morning", "afternoon", "evening",
    "twilight", "sunlight", "moonlight", "shadow", "light", "glow", "sparkle", "fire",
    "flame", "smoke", "fog", "mist", "rain", "snow", "wood", "stone", "marble", "rock",
    "brick", "concrete", "tile"
}

SET_OPTICS = {
    "profile view", "side view", "back view", "rear view", "front view", "three-quarter view",
    "from above", "from below", "wide shot", "medium shot", "long shot", "tight crop",
    "cinematic", "dramatic", "epic", "bokeh", "depth of field", "lens flare", "cowboy shot",
    "full body", "portrait", "close-up", "extreme close-up", "dutch angle", "low angle",
    "high angle", "upper body", "dynamic pose", "standing", "sitting", "lying", "kneeling",
    "leaning", "arms up", "arms behind back", "hands on hips", "hands in pockets", "crossed arms",
    "crossed legs", "spread legs", "bent over", "arched back"
}

def load_filter_dictionaries():
    global _CACHED_FLUFF_SET, _CACHED_DANBOORU_MAP
    if _CACHED_FLUFF_SET is not None and _CACHED_DANBOORU_MAP is not None:
        return _CACHED_FLUFF_SET, _CACHED_DANBOORU_MAP

    module_dir = os.path.dirname(os.path.abspath(__file__))
    filter_dir = os.path.abspath(os.path.join(module_dir, "..", "data", "filters"))

    fluff_path = os.path.join(filter_dir, "ssg_fluff_denylist.json")
    danbooru_path = os.path.join(filter_dir, "ssg_danbooru_general.json")

    fluff_set = set()
    if os.path.exists(fluff_path):
        try:
            with open(fluff_path, "r", encoding="utf-8") as f:
                items = json.load(f)
                fluff_set = {str(x).strip().lower() for x in items if str(x).strip()}
        except Exception as e:
            print(f"{AW_BLUE}[SSG Filter Warning]{AW_RESET} Could not load fluff denylist: {e}")

    danbooru_map = {}
    if os.path.exists(danbooru_path):
        try:
            with open(danbooru_path, "r", encoding="utf-8") as f:
                items = json.load(f)
                danbooru_map = {str(x).strip().lower(): idx for idx, x in enumerate(items) if str(x).strip()}
        except Exception as e:
            print(f"{AW_BLUE}[SSG Filter Warning]{AW_RESET} Could not load danbooru map: {e}")

    _CACHED_FLUFF_SET = fluff_set
    _CACHED_DANBOORU_MAP = danbooru_map
    return _CACHED_FLUFF_SET, _CACHED_DANBOORU_MAP

def extract_provenance_signals(all_raw_tags, filename_stem=""):
    combined_str = " ".join([t.lower() for t in all_raw_tags] + [filename_stem.lower()])

    has_multi = bool(RE_MULTI.search(combined_str)) or bool(filename_stem and RE_MULTI_STEM.search(filename_stem))
    has_female = bool(RE_FEMALE.search(combined_str))
    has_male = bool(RE_MALE.search(combined_str))

    detected_gender = "unknown"
    detected_cast = None

    if has_multi:
        if has_female and not has_male:
            detected_cast = "2girls, duo"
            detected_gender = "female"
        elif has_male and not has_female:
            detected_cast = "2boys, duo"
            detected_gender = "male"
        else:
            detected_cast = "1girl, 1boy, couple"
            detected_gender = "mixed"
    elif has_female and not has_male:
        detected_cast = "solo, 1girl"
        detected_gender = "female"
    elif has_male and not has_female:
        detected_cast = "solo, 1boy"
        detected_gender = "male"

    return {
        "gender": detected_gender,
        "cast": detected_cast,
        "is_multi": has_multi
    }

NON_IDENTITY_PAREN_QUALIFIERS = {
    "substance", "weapon", "object", "clothing", "costume", "outfit", "attire",
    "armor", "armour", "accessory", "jewelry", "item", "prop", "food", "drink",
    "plant", "animal", "creature", "monster", "vehicle", "building", "furniture",
    "instrument", "tool", "material", "liquid", "effect", "magic", "element",
    "pose", "gesture", "expression", "action", "anatomy", "body", "hair", "eyes",
    "cosplay", "style", "color", "pattern", "texture", "species", "race", "class",
    "occupation", "meme", "symbol", "emblem", "mark", "tattoo", "makeup",
    "lighting", "background", "scenery", "container", "bag", "footwear", "headwear",
    "eyewear", "handwear", "neckwear", "legwear", "underwear", "swimwear",
    "sleepwear", "sportswear", "uniform", "medium", "technique", "format",
    "framing", "angle", "view", "composition", "sport", "game", "fruit", "flower",
    "wings", "winged", "arms", "legs", "feathers", "feathered", "talons",
    "claws", "horns", "ears", "tail", "harpy", "hands", "feet",
    "place", "location", "setting", "country", "city", "region",
    "nationality", "ethnicity", "origin", "demographic",
}

_WEIGHTED_PAREN_RE = re.compile(r"\([^()]*:\s*\d+(?:\.\d+)?\s*\)")
_WHOLE_WRAPPED_PAREN_RE = re.compile(r"^\s*\([^()]+\)\s*$")
_WEIGHT_COLON_RE = re.compile(r":\s*\d+(?:\.\d+)?\s*$")

_ALNUM_CAST_COUNT_TOKEN_RE = re.compile(
    r"^\d+\+?(?:girls?|boys?|others?|persons?|people|females?|males?|wom[ae]n|m[ae]n|solo|duo|trio|couples?|groups?|characters?|subjects?|figures?)$",
    re.IGNORECASE,
)

_ALNUM_CAST_COUNT_PHRASE_RE = re.compile(
    r"^(?:\d+\+?\s*(?:girls?|boys?|others?|persons?|people|females?|males?|wom[ae]n|m[ae]n|solo|duo|trio|couples?|groups?|characters?|subjects?|figures?)(?:\s*,\s*|\s+)*)+$",
    re.IGNORECASE,
)

_ALNUM_NOISE_TOKEN_RE = re.compile(
    r"^(?:"
    r"v\d+(?:[._-]\d+)*|ver\d+(?:[._-]\d+)*|version\d+(?:[._-]\d+)*"
    r"|ep\d+|epoch\d+|step\d+|steps\d+|iter\d+|iters\d+|rev\d+|r\d+|k\d+"
    r"|fp(?:8|16|32)|bf16|int(?:4|8)|gguf\d*"
    r"|sd(?:15|1\.5|2|21|3|35|xl)?\d*|flux\d*(?:[._-]\d+)*|qwen\d*(?:[._-]\d+)*|wan\d*(?:[._-]\d+)*|ltxv?\d*(?:[._-]\d+)*"
    r"|cfg\d+(?:\.\d+)?|seed\d+|batch\d+|dim\d+|rank\d+|alpha\d+"
    r"|score_?\d+(?:_?up)?"
    r"|2d|3d|2\.5d|4koma|1st|2nd|3rd|\d+th"
    r"|\d+x\d+|\d+p|\d+k|\d+fps|\d+hz|\d+dpi|\d+ppi|\d+px|\d+mm|\d+cm|\d+kg|\d+lbs?|\d+gb|\d+mb|\d+kb|\d+bits?"
    r"|f\d+(?:\.\d+)?|iso\d+"
    r"|(?:19\d{2}|20\d{2})s?|[5-9]0s"
    r"|\d+\+?(?:outfits?|costumes?|attires?|clothes|dresses?|uniforms?|styles?|poses?|views?|angles?|shots?|panels?|pages?|parts?|forms?|stages?|levels?|phases?|versions?|variants?|sets?|packs?|colors?|colours?|tones?|tails?|wings?|horns?|ears?|eyes?|arms?|legs?|hands?|fingers?|toes?|heads?|breasts?|hairs?|braids?|buns?|ponytails?|twintails?|layers?|stripes?|buttons?|pockets?|belts?|straps?|rings?)"
    r")$",
    re.IGNORECASE,
)

_ALNUM_NOISE_PHRASE_RE = re.compile(
    r"(?:"
    r"\b\d+\s*[x×]\s*\d+\b"
    r"|\b\d+\s*:\s*\d+\b"
    r"|\b\d+\s*%"
    r"|\bscore[\s_]*\d+(?:[\s_]*up)?\b"
    r"|\b(?:epoch|ep|step|steps|iter|iters|version|ver|cfg|seed|batch|res|resolution|aspect|ratio|fps|year|era|decade|outfit|costume|attire|style|pose|view|angle|shot|panel|page|part|form|stage|level|phase|variant|set|pack|type|option|mode|preset|slot|layer|tier|rank|rating|lora|model|checkpoint)[\s_#.:-]*\d+(?:[._-]\d+)*\b"
    r"|\b\d+\+?\s*(?:girls?|boys?|others?|persons?|people|females?|males?|wom[ae]n|m[ae]n|outfits?|costumes?|attires?|uniforms?|styles?|poses?|views?|angles?|shots?|panels?|pages?|parts?|forms?|stages?|levels?|phases?|versions?|variants?|sets?|packs?|tails?|wings?|horns?|ears?|eyes?|arms?|legs?|hands?|fingers?|toes?|heads?|breasts?|braids?|buns?|layers?)\b"
    r")",
    re.IGNORECASE,
)


def _is_alphanumeric_mixed_trigger(tag_str: str) -> bool:
    """
    Detects genuine alphanumeric mixed triggers (containing both ASCII letters and digits,
    such as leetspeak character names like `m1ku`, `t1fa`, `1sabella`, `s0ph1a`, `a3r1th`,
    or mixed character codes like `2b`, `a2`, `9s`, `c18`, `ch4r_01`), while excluding
    weighted expressions, standard cast/count tags (`1girl`, `2girls`, `1other`, etc.),
    and obvious non-identity noise (resolutions, aspect ratios, epochs/steps/versions,
    quality scores, and pure outfit/count patterns like `2outfits`).
    """
    raw = str(tag_str or "").strip()
    if not raw:
        return False
    if _WEIGHTED_PAREN_RE.search(raw) or _WHOLE_WRAPPED_PAREN_RE.match(raw) or _WEIGHT_COLON_RE.search(raw):
        return False

    low = raw.lower()
    if _has_non_identity_paren_qualifier(low):
        return False

    # Inspect base outside any valid series/franchise parenthetical qualifier
    base = re.sub(r"\s*\([^)]*\)", "", low).strip()
    if not base:
        return False

    has_alpha = any("a" <= ch <= "z" for ch in base)
    has_digit = any("0" <= ch <= "9" for ch in base)
    if not (has_alpha and has_digit):
        return False

    norm = re.sub(r"[\s_]+", " ", base).strip()
    if _ALNUM_CAST_COUNT_PHRASE_RE.match(norm):
        return False

    # Split into alphanumeric tokens and look for at least one genuine mixed letter+digit token
    tokens = [tok for tok in re.split(r"[\s_\-./,:;!?~|+]+", base) if tok]
    if not tokens:
        return False

    # Reject pure noise phrases if there is no genuine mixed token overriding them
    has_valid_mixed_token = False
    for tok in tokens:
        tok_alpha = any("a" <= ch <= "z" for ch in tok)
        tok_digit = any("0" <= ch <= "9" for ch in tok)
        if not (tok_alpha and tok_digit):
            continue
        if _ALNUM_CAST_COUNT_TOKEN_RE.match(tok):
            continue
        if _ALNUM_NOISE_TOKEN_RE.match(tok):
            continue
        # Reject long opaque hex hashes (e.g. a1b2c3d4e5f6...)
        if len(tok) >= 10 and re.fullmatch(r"[0-9a-f]+", tok):
            continue
        has_valid_mixed_token = True
        break

    if has_valid_mixed_token:
        return True

    # If letters and digits are in separate tokens (e.g. "outfit 1", "1024 x 1024", "score 9",
    # "year 2024", "2 girls"), reject any noise/count phrase.
    if _ALNUM_NOISE_PHRASE_RE.search(norm):
        return False

    # Recognize tight code identifiers joined by '-' or '_' (e.g. "eva-01", "rx-78", "c-18", "t-800")
    tight_code = re.fullmatch(r"([a-z]{1,8})[-_](\d{1,4})", base)
    if tight_code:
        prefix = tight_code.group(1)
        if (
            prefix not in _STEM_NOISE_TOKENS
            and prefix not in SET_ATTIRE
            and prefix not in SET_SCENE
            and prefix not in SET_OPTICS
            and prefix not in _CHAR_NON_IDENTITY_EXACT
            and prefix not in {
                "v", "r", "k", "ep", "cfg", "score", "rating", "no", "num", "id",
                "bg", "slot", "part", "page", "panel", "stage", "level", "phase",
                "form", "type", "mode", "option", "preset", "variant", "layer",
                "tier", "rank", "year", "era", "age", "grade", "class", "size",
                "res", "fps", "iso", "seed", "batch", "iter", "iters", "girl",
                "girls", "boy", "boys", "other", "others", "person", "people",
                "pose", "view", "angle", "shot", "look", "wear", "scene",
            }
        ):
            return True

    return False

_CHAR_NON_IDENTITY_EXACT = {
    "1girl", "1boy", "2girls", "2boys", "3girls", "3boys", "4girls", "4boys",
    "multiple girls", "multiple boys", "solo", "solo focus", "duo", "trio",
    "couple", "group", "female focus", "male focus", "looking at viewer",
    "looking away", "looking back", "looking to the side", "upper body",
    "full body", "lower body", "portrait", "cowboy shot", "close-up",
    "simple background", "white background", "transparent background",
    "slime", "club", "sword", "katana", "dagger", "knife", "spear", "lance",
    "halberd", "axe", "hammer", "mace", "flail", "whip", "bow", "crossbow",
    "arrow", "gun", "pistol", "rifle", "shotgun", "revolver", "weapon",
    "shield", "staff", "wand", "scepter", "scythe", "trident", "blade",
    "rapier", "greatsword", "kunai", "shuriken", "baseball bat", "polearm",
    "slit pupils", "symbol-shaped pupils", "constricted pupils", "ringed eyes",
    "colored sclera", "black sclera", "heterochromia", "glowing eyes",
    "empty eyes", "half-closed eyes", "tareme", "tsurime", "sanpaku",
    "long eyelashes", "thick eyebrows", "eyebags", "wide-eyed",
    "hair between eyes", "hair over one eye", "hair over eyes", "hair intakes",
    "hair ornament", "hair clip", "hairpin", "hair ribbon", "hair bow",
    "hair flower", "hair bun", "double bun", "side bun", "single hair bun",
    "topknot", "chignon", "hair rings", "hair tubes", "hair bells",
    "ahoge", "bangs", "blunt bangs", "swept bangs", "parted bangs",
    "crossed bangs", "sidelocks", "ponytail", "high ponytail", "low ponytail",
    "side ponytail", "twintails", "twin tails", "low twintails",
    "braid", "braids", "braided hair", "twin braids", "single braid",
    "french braid", "side braid", "bob cut", "hime cut", "pixie cut",
    "wolf cut", "undercut", "buzz cut", "drill hair", "ringlets",
    "curly hair", "wavy hair", "straight hair", "spiky hair", "messy hair",
    "fluffy hair", "flowing hair", "tied hair", "parted hair", "floating hair",
    "slicked back hair", "long hair", "short hair", "medium hair",
    "very long hair", "absurdly long hair", "half updo", "updo",
    "one side up", "two side up", "dreadlocks", "cornrows", "afro",
    "mohawk", "mullet", "bald",
    "pointy ears", "animal ears", "cat ears", "fox ears", "wolf ears",
    "dog ears", "rabbit ears", "bunny ears", "elf ears", "demon horns",
    "horns", "tail", "cat tail", "fox tail", "wolf tail", "demon tail",
    "dragon tail", "wings", "angel wings", "demon wings", "bat wings", "halo",
    "fang", "fangs", "skin fang", "mole", "mole under eye", "freckles",
    "blush", "scar", "tattoo", "piercing", "nails", "claws", "cleavage",
    "midriff", "navel", "thighs", "thick thighs", "wide hips", "large breasts",
    "medium breasts", "small breasts", "flat chest", "huge breasts",
    "pale skin", "dark skin", "tan", "tanned", "colored skin",
    "outfits", "outfit", "costume", "costumes", "alternate costume",
    "default outfit", "casual", "uniform", "armor", "armour", "eyepatch",
    "glasses", "sunglasses", "goggles", "mask", "detached sleeves",
    "bare shoulders", "off shoulder", "strapless", "cleavage cutout",
    "smile", "open mouth", "closed mouth", "grin", "frown", "blushing",
    "blushed cheeks", "torso", "nude", "naked", "completely nude", "nipples",
    "areola", "areolae", "pussy", "penis", "genitals", "topless", "bottomless",
    "undressed", "no bra", "no panties", "nsfw", "explicit", "uncensored",
    "instapic", "detailed skin", "halftone grain", "film grain", "grain",
    "footwear", "white footwear", "black footwear", "kneehighs", "knee highs",
    "tights", "loafers", "gauntlets", "wrist gauntlets", "wrist cuffs", "cuffs",
    "hair tie", "hair ties", "tube top", "crop top", "tank top", "white tube top",
    "gray tanktop", "grey tanktop", "tanktop", "straps",
    "miniskirt", "mini skirt", "microskirt", "micro skirt", "black crown", "crown", "tiara", "veil", "hood", "beret", "beanie",
    "forehead", "cheek", "cheeks", "chin", "neck", "shoulder", "shoulders", "back",
    "waist", "hips", "arm", "arms", "elbow", "wrist", "hand", "hands", "finger",
    "fingers", "palm", "leg", "legs", "knee", "knees", "ankle", "ankles", "foot",
    "feet", "toe", "toes", "thigh", "lip", "lips", "nose", "ear", "ears", "eye",
    "eyes", "mouth", "face", "head", "eyebrow", "eyebrows", "eyelash", "eyelashes",
    "jaw", "jawline", "stomach", "belly", "chest", "collarbone", "nape",
    "bar", "cafe", "restaurant", "office", "classroom", "bedroom", "kitchen",
    "bathroom", "hallway", "alley", "park", "library", "shop", "store", "school",
    "japanese", "chinese", "korean", "american", "british", "french", "german",
    "russian", "italian", "spanish", "indian", "brazilian", "asian", "european",
}

_CHAR_NON_IDENTITY_RE = re.compile(
    r"(?:"
    r"\b(?:slime|weapon|sword|katana|dagger|knife|spear|lance|axe|hammer|mace|rifle|pistol|shotgun|gun|shield|scythe|staff|wand|polearm|club|bat)\b"
    r"|\b(?:slit\s+pupils|hair\s+between\s+eyes|hair\s+over\s+(?:one\s+)?eyes?|colored\s+sclera|symbol[\s-]shaped\s+pupils|long\s+eyelashes|thick\s+eyebrows)\b"
    r"|\b(?:long|short|medium|very\s+long|absurdly\s+long|shoulder[\s-]+length|waist[\s-]+length|hip[\s-]+length|wavy|curly|straight|spiky|messy|fluffy|flowing|floating|slicked[\s-]+back|braided|tied|parted|drill|blonde|black|white|silver|grey|gray|red|blue|pink|purple|green|brown|orange|aqua|multicolored|two[\s-]tone|gradient|streaked|split[\s-]color)\s+hair\b"
    r"|\b(?:(?:twin|french|side|single|long|short|crown)\s+braids?|braids?|(?:high|low|side|short|long)\s+ponytail|ponytail|(?:low|short|long)\s+twin\s*tails?|twin\s*tails?|twintails?|ahoge|(?:double|side|single)\s+(?:hair\s+)?bun|hair\s+bun|topknot|chignon|ringlets|(?:hime|bob|pixie|wolf|buzz)\s+cut|undercut|sidelocks|(?:blunt|swept|parted|crossed|long|short|thick|asymmetrical)\s+bangs|bangs|half\s+updo|updo|one\s+side\s+up|two\s+side\s+up|dreadlocks|cornrows|mohawk|mullet)\b"
    r"|\b(?:blue|red|green|yellow|purple|pink|brown|orange|amber|grey|gray|black|white|golden|silver|aqua|glowing|multicolored|heterochromia)\s+eyes\b"
    r"|\b(?:cat|fox|wolf|dog|rabbit|bunny|elf|animal|pointy)\s+ears\b"
    r"|\b(?:cat|fox|wolf|demon|dragon|animal)\s+tail\b"
    r"|\b(?:winged\s+arms|feathered\s+arms|bird\s+wings|feathered\s+wings|harpy\s+wings|angel\s+wings|demon\s+wings|bat\s+wings|bird\s+legs|talons)\b"
    r"|\b(?:large|medium|small|huge|gigantic)\s+breasts\b"
    r"|\b(?:\d+\s*outfits?|outfits?|costumes?|uniform|armor|armour|swimsuit|bikini|lingerie|leotard|bodysuit|kimono|yukata|dress|(?:micro|mini|maxi|midi|pleated|pencil|denim|wrap)?\s*skirt|jacket|shirt|blouse|hoodie|sweater|pants|shorts|stockings|thighhighs|kneehighs|knee\s*highs|tights|leggings|socks|boots|shoes|heels|loafers|sneakers|sandals|footwear|gloves|gauntlets|cuffs|wristbands?|armbands?|sleeves|choker|collar|ribbon|hairband|hair\s*ties?|hat|cap|helmet|cape|cloak|scarf|apron|crop\s*top|tube\s*top|tank\s*top|tanktop|straps?)\b"
    r"|\b(?:nude|naked|nipples?|areolae?|navel|pussy|penis|genitals?|topless|bottomless|undressed|nsfw|uncensored|instapic|detailed\s+skin|halftone\s+grain|film\s+grain)\b"
    r"|\b(?:miniskirt|mini\s*skirt|microskirt|micro\s*skirt|crown|tiara|veil|hood|beret|beanie|necktie|bowtie|waistcoat|pantyhose|swimwear)\b"
    r"|\b(?:forehead|cheeks?|chin|neck|shoulders?|waist|hips|elbows?|wrists?|hands?|fingers?|palms?|knees?|ankles?|feet|toes?|thighs?|lips?|nose|eyebrows?|eyelashes?|jawline|stomach|belly|collarbone|nape)\b"
    r"|\b(?:holding\s+\w+|wearing\s+\w+|looking\s+at\s+viewer|simple\s+background|white\s+background|solo\s+focus|\d+\s*(?:girls?|boys?|persons?|people))\b"
    r")",
    re.IGNORECASE,
)

_STEM_NOISE_TOKENS = {
    "il", "ilxl", "illu", "illus", "illuxl", "illustrious", "xl", "sdxl",
    "sd15", "sd2", "sd3", "sd35", "pony", "pdxl", "flux", "flux1", "flux2",
    "flux3", "noob", "noobai", "nai", "chroma", "qwen", "zimage", "anima",
    "ernie", "moss", "krea", "wan", "lora", "locon", "lycoris", "dora",
    "char", "character", "style", "concept", "outfit", "outfits", "costume",
    "costumes", "ver", "version", "final", "fixed", "fix", "upd", "update",
    "remake", "rework", "rev", "alpha", "beta", "rc", "test", "fp16", "bf16",
    "fp8", "int8", "gguf", "safetensors", "epoch", "step", "steps", "zzz",
    "the", "and", "for", "with", "from", "set", "pack", "mix", "merge",
    "anime", "game", "manga", "cosplay", "nsfw", "sfw", "model",
}

_VERSION_TOKEN_RE = re.compile(
    r"^(?:v\d+(?:[._-]\d+)*|ep\d+|epoch\d+|step\d+|r\d+|k\d+|\d+outfits?|\d+costumes?|\d+(?:[._-]\d+)*)$",
    re.IGNORECASE,
)

_UTILITY_CONCEPT_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:unlocked|uncensor(?:ed)?|concept|slider|enhancer|helper|detailer|quality|fix|lightning|turbo|lcm|dmd)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)

_STRONG_UTILITY_UNLOCKER_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:unlocked|uncensor(?:ed)?|slider|enhancer|helper|detailer|lcm|dmd)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)


def _is_opaque_hash_stem(filename_stem: str) -> bool:
    raw = str(filename_stem or "").strip()
    if not raw:
        return True
    compact = re.sub(r"[\s._-]+", "", raw)
    if not compact:
        return True
    if re.fullmatch(r"[0-9a-f]{12,}", compact, re.IGNORECASE):
        return True
    if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", raw, re.IGNORECASE):
        return True
    has_separators = bool(re.search(r"[\s_-]", raw))
    if not has_separators:
        if len(compact) >= 12 and re.fullmatch(r"[A-Z0-9]+", compact):
            return True
        if len(compact) >= 16 and re.fullmatch(r"[A-Za-z0-9]+", compact):
            digit_count = sum(1 for c in compact if c.isdigit())
            camel_breaks = len(re.findall(r"[a-z][A-Z]", compact))
            if digit_count >= 3 and camel_breaks == 0:
                return True
    return False


def _extract_clean_stem_tokens(filename_stem: str) -> list:
    if not filename_stem or _is_opaque_hash_stem(filename_stem):
        return []
    spaced = re.sub(r"[._-]+", " ", str(filename_stem))
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", spaced)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced)
    tokens = []
    for raw_tok in spaced.split():
        clean_tok = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$", "", raw_tok)
        low = clean_tok.lower()
        if not low or len(low) < 2:
            continue
        if _CJK_CHAR_RE.search(clean_tok):
            continue
        if low in _STEM_NOISE_TOKENS or _VERSION_TOKEN_RE.match(low) or _ALNUM_NOISE_TOKEN_RE.match(low):
            continue
        if len(low) >= 8 and re.fullmatch(r"[0-9a-f]+", low) and any(c.isdigit() for c in low):
            continue
        if len(low) >= 12 and sum(1 for c in low if c.isdigit()) >= 3:
            continue
        if any(c.isalpha() for c in low):
            tokens.append(clean_tok)
    return tokens


def derive_fallback_anchor_from_stem(filename_stem: str) -> str:
    if _is_opaque_hash_stem(filename_stem):
        return ""
    tokens = _extract_clean_stem_tokens(filename_stem)
    if not tokens:
        return ""
    cleaned = " ".join(tokens).strip()
    if len(re.sub(r"[^A-Za-z]", "", cleaned)) < 2:
        return ""
    return cleaned


def _unwrap_weighted_expression(lower_tag: str) -> str:
    """Strips outer ComfyUI/A1111 emphasis weight wrapper `(foo bar:1.3)` -> `foo bar`."""
    s = str(lower_tag or "").strip()
    m = re.fullmatch(r"\(\s*([^():]+?)\s*(?::\s*\d+(?:\.\d+)?\s*)?\)", s)
    if m:
        return re.sub(r"[\s_]+", " ", m.group(1)).strip()
    return ""


def _has_non_identity_paren_qualifier(lower_tag: str) -> bool:
    if _WEIGHTED_PAREN_RE.search(lower_tag) or _WHOLE_WRAPPED_PAREN_RE.match(lower_tag):
        return True
    for m in re.finditer(r"\(([^)]+)\)", lower_tag):
        inner = m.group(1).strip().lower()
        if not inner:
            continue
        if ":" in inner and re.search(r":\s*\d+(?:\.\d+)?\s*$", inner):
            return True
        if inner in NON_IDENTITY_PAREN_QUALIFIERS:
            return True
        inner_words = re.split(r"[\s_/-]+", inner)
        if any(w in NON_IDENTITY_PAREN_QUALIFIERS for w in inner_words if w):
            return True
    return False


def _is_non_identity_character_tag(tag_str: str, lower_tag: str, is_attire: bool, is_scene: bool, is_optics: bool) -> bool:
    if _is_junk_sentence_or_filler_tag(tag_str):
        return True
    if _is_nsfw_or_anatomy_tag(lower_tag):
        return True
    if _is_attire_or_accessory_tag(lower_tag):
        return True
    if _is_alphanumeric_mixed_trigger(tag_str):
        return False
    norm = re.sub(r"[\s_]+", " ", lower_tag).strip()
    base_no_paren = re.sub(r"\s*\([^)]*\)", "", norm).strip()
    unwrapped = _unwrap_weighted_expression(norm)
    if (
        norm in _CHAR_NON_IDENTITY_EXACT
        or base_no_paren in _CHAR_NON_IDENTITY_EXACT
        or (unwrapped and unwrapped in _CHAR_NON_IDENTITY_EXACT)
    ):
        return True
    if _has_non_identity_paren_qualifier(lower_tag):
        return True
    if is_attire or is_scene or is_optics:
        return True
    if _CHAR_NON_IDENTITY_RE.search(norm) or (unwrapped and _CHAR_NON_IDENTITY_RE.search(unwrapped)):
        return True
    return False

_MAX_PHYSICAL_DESCRIPTORS = 6

_PHYS_EXCLUDED_EXACT = {
    "1girl", "1boy", "2girls", "2boys", "3girls", "3boys", "4girls", "4boys",
    "multiple girls", "multiple boys", "solo", "solo focus", "duo", "trio",
    "couple", "group", "female focus", "male focus",
    "smile", "smiling", "grin", "grinning", "frown", "frowning", "pout", "pouting",
    "blush", "blushing", "open mouth", "closed mouth", "parted lips", "crying",
    "tears", "angry", "sad", "happy", "surprised", "shocked", "smirk", "smirking",
    "wink", "winking", "one eye closed", "closed eyes", "expressionless",
    "serious", "nervous", "embarrassed", "scared", "evil smile", "light smile",
    "seductive smile", "laughing", "yawning", "screaming", "shouting", "glaring",
    "looking at viewer", "looking away", "looking back", "looking to the side",
    "looking up", "looking down", "standing", "sitting", "lying", "kneeling",
    "crouching", "squatting", "leaning", "walking", "running", "jumping", "flying",
    "arms up", "arms behind back", "hands on hips", "hands in pockets", "crossed arms",
    "crossed legs", "spread legs", "bent over", "arched back", "v", "peace sign",
    "waving", "pointing", "hugging", "salute", "stretching",
    "glasses", "sunglasses", "goggles", "eyepatch", "mask", "earrings", "necklace",
    "choker", "collar", "bracelet", "ring", "jewelry", "hairband", "headband",
    "hair ribbon", "hair bow", "hairpin", "hair clip", "hair ornament", "hair flower",
    "ribbon", "bow", "hat", "cap", "helmet", "tiara", "crown", "veil", "hood",
    "scarf", "cape", "cloak", "gloves", "boots", "shoes", "heels", "sneakers",
    "sandals", "socks", "stockings", "thighhighs", "kneehighs", "knee highs", "tights",
    "leggings", "pantyhose", "fishnets", "loafers", "footwear", "white footwear",
    "black footwear", "gauntlets", "wrist gauntlets", "wrist cuffs", "cuffs",
    "hair tie", "hair ties", "tube top", "crop top", "tank top", "tanktop",
    "nude", "naked", "completely nude", "nipples", "areola", "areolae", "navel",
    "pussy", "penis", "genitals", "topless", "bottomless", "undressed", "no bra",
    "no panties", "nsfw", "explicit", "uncensored", "blushed cheeks", "torso",
    "instapic", "detailed skin", "halftone grain", "film grain", "grain",
    "belt", "bag", "backpack", "purse", "umbrella", "phone", "book", "cup",
    "weapon", "sword", "katana", "gun", "pistol", "rifle", "staff", "wand", "shield",
}

_PHYS_EXCLUDED_RE = re.compile(
    r"(?:"
    r"\b(?:outfit|outfits|costume|costumes|attire|clothing|clothes|uniform|armor|armour|dress|(?:micro|mini|maxi|midi|pleated|pencil|denim|wrap)?\s*skirt|shirt|blouse|jacket|coat|hoodie|sweater|cardigan|vest|suit|blazer|pants|trousers|jeans|shorts|leggings|tights|bikini|swimsuit|lingerie|underwear|panties|bra|leotard|bodysuit|catsuit|kimono|yukata|qipao|cheongsam|apron|cloak|cape|scarf|gloves|gauntlets?|cuffs?|wristbands?|armbands?|sleeves|boots|shoes|heels|sneakers|sandals|loafers?|footwear|socks|stockings|thighhighs|kneehighs?|knee\s*highs?|pantyhose|belt|straps?|buckles?|zippers?|pockets?|buttons?|collar|choker|necktie|bowtie|tie|crop\s*top|tube\s*top|tank\s*top|tanktop|halterneck)\b"
    r"|\b(?:glasses|sunglasses|goggles|eyepatch|mask|earrings?|necklace|pendant|bracelet|ring|jewelry|jewellery|tiara|crown|halo|veil|hat|cap|beret|beanie|helmet|headband|hairband|hair\s*(?:ornament|clip|pin|ribbon|bow|flower|ties?|bell|ring|tube)|ribbon|bow|barrette|brooch|badge|watch|piercing|makeup|lipstick|eyeshadow|mascara)\b"
    r"|\b(?:nude|naked|nipples?|areolae?|navel|pussy|penis|genitals?|topless|bottomless|undressed|no\s+bra|no\s+panties|nsfw|uncensored|blushed\s+cheeks|torso)\b"
    r"|\b(?:instapic|detailed\s+skin|halftone\s+grain|film\s+grain|skin\s+texture|photorealistic|hyperrealistic|high[\s\-]*res(?:olution)?|cgi\s+render(?:ing)?)\b"
    r"|\b(?:holding|wearing|carrying|wielding|using|eating|drinking|reading|playing|sitting|standing|lying|laying|kneeling|crouching|leaning|walking|running|jumping|pointing|waving|hugging|looking\s+at|looking\s+away|looking\s+back|from\s+above|from\s+below|from\s+behind|from\s+side)\b"
    r"|\b(?:sword|katana|dagger|knife|spear|lance|axe|hammer|mace|rifle|pistol|shotgun|gun|weapon|shield|staff|wand|scythe|polearm|bow|arrow|umbrella|bag|backpack|purse|phone|book|cup|mug|glass|bottle|microphone|guitar|cigarette|flower|bouquet|prop|props)\b"
    r"|\b(?:smile|smiling|grin|grinning|frown|frowning|pout|pouting|blush|blushing|crying|tears|angry|sad|happy|surprised|smirk|wink|winking|laughing|yawning|screaming|glaring|open\s+mouth|closed\s+mouth|closed\s+eyes|one\s+eye\s+closed|expression|expressionless|tongue\s+out|drooling)\b"
    r"|\b(?:background|indoors|outdoors|room|street|forest|beach|sky|clouds?|night|day|sunset|sunlight|moonlight|shadow|lighting|bokeh|depth\s+of\s+field|portrait|full\s+body|upper\s+body|cowboy\s+shot|close[\s-]*up|wide\s+shot|dutch\s+angle|low\s+angle|high\s+angle|solo|1girl|1boy|\d+\s*(?:girls?|boys?))\b"
    r")",
    re.IGNORECASE,
)


_PHYS_CORE_EYE_RE = re.compile(
    r"\b(?:(?:blue|red|green|yellow|purple|violet|pink|brown|hazel|orange|amber|golden|gold|grey|gray|black|white|silver|aqua|cyan|teal|crimson|emerald|turquoise|indigo|magenta|ruby|sapphire|dark\s+\w+|light\s+\w+|pale\s+\w+|bright\s+\w+|deep\s+\w+|multicolored|mismatched)\s+eyes|heterochromia)\b",
    re.IGNORECASE,
)

_PHYS_CORE_HAIR_COLOR_RE = re.compile(
    r"\b(?:(?:blonde|blond|platinum\s+blonde|strawberry\s+blonde|black|jet\s+black|white|snow\s+white|silver|grey|gray|ash\s+grey|red|crimson|scarlet|ginger|copper|auburn|blue|dark\s+blue|light\s+blue|navy\s+blue|aqua|cyan|teal|pink|pastel\s+pink|purple|violet|lavender|green|dark\s+green|light\s+green|mint\s+green|emerald|brown|chestnut|brunette|dark\s+brown|light\s+brown|orange|multicolored|two[\s-]tone|gradient|streaked|split[\s-]color|ombre)\s+hair|blonde|brunette|redhead|ginger)\b",
    re.IGNORECASE,
)

_RAW_LORA_TAG_RE = re.compile(r"<lora:[^>]+>", re.IGNORECASE)

_DEDUP_HAIR_COLOR_RE = re.compile(
    r"\b(?:(?:(?:dark|light|pale|bright|deep|pastel|platinum|strawberry|jet|snow|ash|navy|mint|golden|honey|chestnut|copper|auburn|silver|white|black|blonde|blond|brown|brunette|red|crimson|scarlet|ginger|blue|aqua|cyan|teal|pink|purple|violet|lavender|green|emerald|orange|grey|gray|yellow|multicolored|two[\s_-]*tone|split[\s_-]*color)[\s_-]+)+hair|blonde|blond|brunette|redhead)\b",
    re.IGNORECASE,
)

_DEDUP_EYE_COLOR_RE = re.compile(
    r"\b(?:(?:dark|light|pale|bright|deep|vivid|icy|warm|cool|golden|gold|silver|amber|hazel|brown|chestnut|blue|sapphire|azure|cobalt|navy|aqua|cyan|teal|green|emerald|red|crimson|scarlet|ruby|purple|violet|amethyst|lavender|pink|rose|yellow|orange|grey|gray|black|white|multicolored)[\s_-]+)+eyes?\b",
    re.IGNORECASE,
)


_NSFW_ANATOMY_EXACT = {
    "nude", "naked", "completely nude", "nipples", "areola", "areolae", "navel",
    "pussy", "penis", "genitals", "topless", "bottomless", "undressed", "no bra",
    "no panties", "nsfw", "explicit", "uncensored", "blushed cheeks", "torso",
    "crotch", "anus", "vulva", "breasts", "cleavage", "underboob", "sideboob",
    "cameltoe", "pubic hair", "erection", "cum", "semen", "saliva",
}

_NSFW_ANATOMY_RE = re.compile(
    r"\b(?:nude|naked|nipples?|areolae?|navel|pussy|penis|genitals?|topless|bottomless|undressed|no\s+bra|no\s+panties|nsfw|uncensored|blushed\s+cheeks|torso|pubic\s+hair|underboob|sideboob|cameltoe)\b",
    re.IGNORECASE,
)

_QUALITY_FILLER_EXACT = {
    "instapic", "detailed skin", "halftone grain", "film grain", "grain",
    "skin texture", "masterpiece", "best quality", "worst quality", "low quality",
    "normal quality", "amazing quality", "very aesthetic", "absurdres", "highres",
    "photorealistic", "hyperrealistic", "ultra detailed", "highly detailed",
    "high resolution", "high-resolution", "cgi", "3d render", "cgi rendering",
}

_QUALITY_FILLER_RE = re.compile(
    r"\b(?:instapic|detailed\s+skin|halftone\s+grain|film\s+grain|skin\s+texture|photorealistic|hyperrealistic|high[\s\-]*res(?:olution)?|cgi\s+render(?:ing)?|highly\s+detailed|ultra[\s\-]*detailed|masterpiece|best\s+quality|worst\s+quality|low\s+quality|absurdres)\b",
    re.IGNORECASE,
)

_PROSE_TRIGGER_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:this\s+image\s+is|this\s+is\s+a|a\s+highly\s+detailed|a\s+high[\s\-]*resolution|cgi\s+rendering\s+of|"
    r"highlighting\s+(?:his|her|their|the)|suggesting\s+(?:a|an|the)|adorned\s+with|featuring\s+(?:a|an|the)|"
    r"depicting\s+(?:a|an|the)|wearing\s+a\s+\w+\s+\w+|captured\s+in|rendered\s+in|set\s+against|stands?\s+in|"
    r"female\s+character\s+in|male\s+character\s+in|in\s+a\s+futuristic|with\s+a\s+\w+\s+and|and\s+(?:brown|black|white|dark|light)\s+\w+)\b"
    r")",
)

_CJK_CHAR_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af]")
_CJK_PUNCT_RE = re.compile(r"[。，；：！？、】【《》「」『』]")

_ATTIRE_KEYWORD_RE = re.compile(
    r"\b(?:dress|jacket|(?:micro|mini|maxi|midi|pleated|pencil|denim|wrap)?\s*skirt|suit|boots|shoes|heels|sandals|loafers?|footwear|socks|stockings|thighhighs|kneehighs?|knee\s*highs?|tights|leggings|pantyhose|fishnets|corset|bikini|swimsuit|swimwear|lingerie|underwear|panties|bra|leotard|bodysuit|catsuit|kimono|yukata|qipao|cheongsam|uniform|armor|armour|coat|hoodie|sweater|cardigan|waistcoat|shirt|blouse|pants|trousers|jeans|shorts|gloves|gauntlets?|cuffs?|wristbands?|armbands?|sleeves|scarf|cape|cloak|apron|belt|straps?|hat|cap|beret|beanie|helmet|crown|tiara|veil|hood|headband|hairband|hair\s*ties?|ribbon|bow|collar|choker|necktie|bowtie|earrings?|necklace|bracelet|ring|jewelry|glasses|sunglasses|goggles|mask|crop\s*top|tube\s*top|tank\s*top|tanktop|halterneck|vest)\b",
    re.IGNORECASE,
)

_DESTRUCTIVE_OR_LEAKING_TAG_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:excluding|without|missing|no|lacking|cropped\s+out|cut\s+off)\s+(?:her|his|their|the|a)?\s*head\b"
    r"|\b(?:headless|decapitated|no\s+head|head\s+excluded|head\s+not\s+shown|head\s+out\s+of\s+frame)\b"
    r"|\b(?:plain\s+(?:light\s+|dark\s+|white\s+|grey\s+|gray\s+)?(?:neutral\s+)?backdrop|(?:light\s+|dark\s+|solid\s+|simple\s+|plain\s+)?neutral\s+backdrop|studio\s+backdrop|plain\s+backdrop|solid\s+backdrop|blank\s+backdrop)\b"
    r"|\b(?:soft\s+even\s+studio[\s-]*style\s+daylight|soft\s+overcast\s+daylight)\b"
    r")"
)


def _is_destructive_or_leaking_tag(tag_str: str) -> bool:
    low = re.sub(r"[\s_]+", " ", str(tag_str or "").strip()).lower()
    if not low:
        return False
    return bool(_DESTRUCTIVE_OR_LEAKING_TAG_RE.search(low))


def _is_cjk_prose_or_sentence(text: str) -> bool:
    if not text:
        return False
    cjk_count = len(_CJK_CHAR_RE.findall(text))
    if cjk_count == 0:
        return False
    if _CJK_PUNCT_RE.search(text):
        return True
    return cjk_count >= 6


def _is_attire_or_accessory_tag(tag_str: str) -> bool:
    low = re.sub(r"[\s_]+", " ", str(tag_str or "").strip()).lower()
    if not low:
        return False
    if low in SET_ATTIRE:
        return True
    return bool(_ATTIRE_KEYWORD_RE.search(low))


def _is_nsfw_or_anatomy_tag(tag_str: str) -> bool:
    low = re.sub(r"[\s_]+", " ", str(tag_str or "").strip()).lower()
    if not low:
        return False
    if low in _NSFW_ANATOMY_EXACT:
        return True
    return bool(_NSFW_ANATOMY_RE.search(low))


def _is_quality_filler_tag(tag_str: str) -> bool:
    low = re.sub(r"[\s_]+", " ", str(tag_str or "").strip()).lower()
    if not low:
        return False
    if low in _QUALITY_FILLER_EXACT:
        return True
    return bool(_QUALITY_FILLER_RE.search(low))


def _is_junk_sentence_or_filler_tag(tag_str: str) -> bool:
    """Returns True for prose captions, >5-word sentences, CJK paragraphs, or pure filler."""
    s = str(tag_str or "").strip()
    if not s:
        return True
    if len(s) > 48:
        return True
    if _is_cjk_prose_or_sentence(s):
        return True
    if "\n" in s or "\r" in s or ";" in s or "!" in s or "?" in s or ". " in s:
        return True
    if s.endswith(".") and len(s.split()) >= 2:
        return True
    if "," in s:
        return True
    low = re.sub(r"[\s_]+", " ", s).lower().strip()
    if not low:
        return True
    if _PROSE_TRIGGER_RE.search(low):
        return True
    if _DESC_PROSE_NOISE_RE.search(low) or _DESC_TRAINING_SPEC_RE.search(low):
        return True
    words = [w for w in low.split() if w]
    if len(words) > 5:
        return True
    if _is_quality_filler_tag(low) or _is_destructive_or_leaking_tag(low):
        return True
    return False


def strip_raw_lora_syntax(raw_tag) -> str:
    """
    Strips embedded <lora:...> syntax and normalizes escaped/broken parens
    (e.g. `eve \\(stellar blade\\)` or `eve \\stellar blade\\` -> `eve (stellar blade)`).
    """
    if not isinstance(raw_tag, str):
        raw_tag = str(raw_tag or "")
    if not raw_tag:
        return ""
    cleaned = _RAW_LORA_TAG_RE.sub("", raw_tag)
    cleaned = cleaned.replace(r"\(", "(").replace(r"\)", ")")
    cleaned = cleaned.replace(r"\[", "[").replace(r"\]", "]")
    cleaned = cleaned.replace(r"\_", "_")
    cleaned = re.sub(r"\\([^\\()]+)\\", r"(\1)", cleaned)
    cleaned = cleaned.replace("\\", " ")
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;:")
    if len(cleaned.split()) >= 2 and cleaned.endswith("."):
        cleaned = cleaned.rstrip(".").strip()
    return cleaned


def deduplicate_hair_eye_traits(items):
    """
    Sanitizes raw <lora:...> tags and deduplicates contradictory multi-outfit
    hair-color and eye-color tags, keeping only the highest-priority (first)
    hair-color tag and first eye-color tag while preserving all other traits.
    Accepts either a list of strings or a list of trigger dicts (with 'tag').
    """
    if not items or not isinstance(items, list):
        return items if isinstance(items, list) else []

    out = []
    seen_hair_color = False
    seen_eye_color = False
    seen_norm = set()

    for entry in items:
        is_dict = isinstance(entry, dict)
        raw_str = entry.get("tag", "") if is_dict else entry
        clean_tag = strip_raw_lora_syntax(raw_str)
        if not clean_tag:
            continue

        norm = re.sub(r"[\s_]+", " ", clean_tag).strip().lower()
        if not norm or norm in seen_norm:
            continue

        # Never suppress the primary character anchor or guaranteed alphanumeric mixed triggers
        is_anchor = bool(is_dict and entry.get("is_primary_anchor"))
        is_alnum = _is_alphanumeric_mixed_trigger(clean_tag)
        if not is_anchor and not is_alnum:
            is_hair_col = bool(_DEDUP_HAIR_COLOR_RE.search(norm))
            is_eye_col = bool(_DEDUP_EYE_COLOR_RE.search(norm)) and "heterochromia" not in norm
            if is_hair_col:
                if seen_hair_color:
                    continue
                seen_hair_color = True
            if is_eye_col:
                if seen_eye_color:
                    continue
                seen_eye_color = True

        seen_norm.add(norm)
        if is_dict:
            updated = dict(entry)
            updated["tag"] = clean_tag
            out.append(updated)
        else:
            out.append(clean_tag)

    return out

_PHYS_CORE_STATURE_BUILD_RE = re.compile(
    r"\b(?:petite(?:\s+(?:stature|frame|build))?|short(?:\s+stature)?|miniature(?:\s+stature)?|small\s+(?:stature|frame|build)|diminutive|compact\s+frame|tall(?:\s+(?:stature|frame|build))?|very\s+tall|towering|giant(?:ess)?|statuesque|amazonesque|lanky|muscular(?:\s+female|\s+male|\s+build)?|athletic(?:\s+(?:build|frame|body))?|toned(?:\s+(?:body|build))?|slender(?:\s+(?:frame|build|body))?|slim(?:\s+(?:frame|build|body))?|lean(?:\s+build)?|lithe|curvy|voluptuous|plump|chubby|broad[\s-]+shoulders?|bulky|burly|stocky|skinny|thick\s+thighs|wide\s+hips|narrow\s+waist|abs|flat\s+chest|(?:small|medium|large|huge)\s+breasts)\b",
    re.IGNORECASE,
)

_PHYS_SECONDARY_HAIRSTYLE_RE = re.compile(
    r"\b(?:(?:very\s+long|absurdly\s+long|long|short|medium|shoulder[\s-]+length|waist[\s-]+length|hip[\s-]+length|wavy|curly|straight|spiky|messy|fluffy|flowing|slicked[\s-]+back|parted|braided|tied)\s+hair|(?:long\s+)?twin\s*tails?|twintails?|low\s+twintails?|high\s+ponytail|side\s+ponytail|low\s+ponytail|ponytail|twin\s+braids?|french\s+braid|side\s+braid|single\s+braid|braid|braids|bob\s+cut|hime\s+cut|pixie\s+cut|wolf\s+cut|undercut|drill\s+hair|ringlets|hair\s+bun|double\s+bun|single\s+hair\s+bun|side\s+bun|topknot|ahoge|blunt\s+bangs|swept\s+bangs|parted\s+bangs|crossed\s+bangs|bangs|sidelocks|hair\s+over\s+(?:one\s+)?eye|hair\s+between\s+eyes|hair\s+intakes|dreadlocks|cornrows|afro|mohawk|mullet|buzz\s+cut|bald|chignon)\b",
    re.IGNORECASE,
)

_PHYS_SECONDARY_TRAIT_RE = re.compile(
    r"\b(?:freckles|mole(?:\s+under\s+(?:eye|mouth))?|beauty\s+mark|(?:pointy|pointed|elf|elven|cat|fox|wolf|dog|rabbit|bunny|animal|horse|mouse|bear|sheep|goat|cow|bat|dragon|demon|long)\s+ears|(?:cat|fox|wolf|dog|rabbit|bunny|demon|dragon|horse|lizard|reptile|animal)\s+tail|horns|(?:demon|dragon|oni|ram|goat|curved|small)\s+horns|(?:angel|demon|bat|dragon|fairy|feathered|black|white)\s+wings|wings|fangs?|skin\s+fang|sharp\s+teeth|slit\s+pupils|symbol[\s-]+shaped\s+pupils|ringed\s+eyes|glowing\s+eyes|colored\s+sclera|black\s+sclera|tareme|tsurime|sanpaku|long\s+eyelashes|thick\s+eyebrows|(?:pale|fair|light|dark|tan|tanned|olive|brown|ebony|blue|green|red|purple|grey|gray|colored)\s+skin|tanlines|scar(?:\s+across\s+\w+|\s+on\s+\w+)?|facial\s+scar|tattoo|facial\s+tattoo|beard|mustache|stubble|goatee|sideburns|claws|sharp\s+fingernails|scales|feathers|antennae)\b",
    re.IGNORECASE,
)

_STATURE_PETITE_RE = re.compile(r"\b(?:petite|short(?:\s+stature)?|miniature|small\s+stature|diminutive|extremely[\s_]+short)\b", re.IGNORECASE)
_STATURE_TALL_RE = re.compile(r"\b(?:tall(?:\s+stature)?|very[\s_]+tall|towering|giant(?:ess)?|statuesque|amazonesque|lanky)\b", re.IGNORECASE)


def _is_excluded_physical_descriptor(tag_str: str, lower_tag: str = None, is_attire: bool = False, is_scene: bool = False, is_optics: bool = False) -> bool:
    if is_attire or is_scene or is_optics:
        return True
    low = (lower_tag if lower_tag is not None else str(tag_str or "").strip().lower())
    norm = re.sub(r"[\s_]+", " ", low).strip()
    if not norm:
        return True
    if _is_junk_sentence_or_filler_tag(tag_str):
        return True
    if _is_nsfw_or_anatomy_tag(norm):
        return True
    if _is_attire_or_accessory_tag(norm):
        return True
    if norm in _PHYS_EXCLUDED_EXACT or norm in SET_ATTIRE or norm in SET_SCENE or norm in SET_OPTICS:
        return True
    if _has_non_identity_paren_qualifier(low):
        return True
    if _PHYS_EXCLUDED_RE.search(norm):
        return True
    return False


def classify_physical_descriptor(tag_str: str, lower_tag: str = None, is_attire: bool = False, is_scene: bool = False, is_optics: bool = False):
    low = (lower_tag if lower_tag is not None else str(tag_str or "").strip().lower())
    norm = re.sub(r"[\s_]+", " ", low).strip()
    if not norm:
        return None
    if _is_excluded_physical_descriptor(tag_str, norm, is_attire=is_attire, is_scene=is_scene, is_optics=is_optics):
        return None
    if _PHYS_CORE_EYE_RE.search(norm) or _PHYS_CORE_HAIR_COLOR_RE.search(norm) or _PHYS_CORE_STATURE_BUILD_RE.search(norm):
        return "core"
    if _PHYS_SECONDARY_HAIRSTYLE_RE.search(norm) or _PHYS_SECONDARY_TRAIT_RE.search(norm):
        return "secondary"
    return None


def infer_stature_tier_from_tags(tags) -> str:
    if not tags:
        return "standard"
    joined = " ".join(str(t or "") for t in tags)
    if _STATURE_TALL_RE.search(joined):
        return "tall"
    if _STATURE_PETITE_RE.search(joined):
        return "petite"
    return "standard"


def extract_character_physical_descriptors(structured_triggers, primary_anchor=None, persisted_override=None, max_count=_MAX_PHYSICAL_DESCRIPTORS):
    anchor_low = str(primary_anchor or "").strip().lower()
    core_tags = []
    secondary_tags = []
    selected_lower = {}

    if isinstance(persisted_override, dict):
        ordered_override = (
            [(str(t).strip(), "core") for t in (persisted_override.get("core") or [])]
            + [(str(t).strip(), "secondary") for t in (persisted_override.get("secondary") or [])]
            + [(str(t).strip(), None) for t in (persisted_override.get("all") or [])]
        )
        for tag_str, hinted_tier in ordered_override:
            if not tag_str:
                continue
            low = tag_str.lower()
            if low == anchor_low or low in selected_lower:
                continue
            if _is_excluded_physical_descriptor(tag_str, low):
                continue
            auto_tier = classify_physical_descriptor(tag_str, low)
            tier = auto_tier or (hinted_tier if hinted_tier in ("core", "secondary") else None)
            if not tier:
                continue
            if len(selected_lower) >= max_count:
                break
            selected_lower[low] = tier
            if tier == "core":
                core_tags.append(tag_str)
            else:
                secondary_tags.append(tag_str)
    else:
        core_candidates = []
        sec_candidates = []
        seen_cand = set()
        for item in (structured_triggers or []):
            tag_str = str(item.get("tag") if isinstance(item, dict) else item or "").strip()
            if not tag_str:
                continue
            low = tag_str.lower()
            if low == anchor_low or low in seen_cand:
                continue
            seen_cand.add(low)
            tier = classify_physical_descriptor(tag_str, low)
            if tier == "core":
                core_candidates.append(tag_str)
            elif tier == "secondary":
                sec_candidates.append(tag_str)

        for tag_str in core_candidates:
            if len(selected_lower) >= max_count:
                break
            selected_lower[tag_str.lower()] = "core"
            core_tags.append(tag_str)
        for tag_str in sec_candidates:
            if len(selected_lower) >= max_count:
                break
            selected_lower[tag_str.lower()] = "secondary"
            secondary_tags.append(tag_str)

    for item in (structured_triggers or []):
        if not isinstance(item, dict):
            continue
        low = str(item.get("tag") or "").strip().lower()
        tier = selected_lower.get(low)
        item["is_physical_descriptor"] = bool(tier)
        item["physical_tier"] = tier

    return {"core": core_tags, "secondary": secondary_tags, "all": core_tags + secondary_tags}


def execute_centrifugal_separation(raw_candidates, filename_stem="", classification=None):
    fluff_set, danbooru_map = load_filter_dictionaries()
    clean_stem = filename_stem.lower().strip().replace("_", " ").replace("-", " ")
    stem_tokens_lower = {t.lower() for t in _extract_clean_stem_tokens(filename_stem)}
    is_character_lora = (str(classification or "").strip() == "Subject/Character")

    raw_tag_strings = [item["tag"].strip() for item in raw_candidates]
    provenance = extract_provenance_signals(raw_tag_strings, filename_stem)

    context_buckets = {
        "attire": [],
        "scene": [],
        "optics": []
    }

    surviving_core = []

    for item in raw_candidates:
        tag_str = strip_raw_lora_syntax(item["tag"])
        if not tag_str:
            continue
        if _is_junk_sentence_or_filler_tag(tag_str):
            continue
        item = dict(item)
        item["tag"] = tag_str
        lower_tag = tag_str.lower()
        is_alnum_trigger = _is_alphanumeric_mixed_trigger(tag_str)

        is_attire = False if is_alnum_trigger else (
            lower_tag in SET_ATTIRE or _is_attire_or_accessory_tag(lower_tag)
        )
        is_scene = False if is_alnum_trigger else (
            lower_tag in SET_SCENE or any(w in lower_tag for w in ["street", "room", "ruins", "forest", "sky", "beach"])
        )
        is_optics = False if is_alnum_trigger else (
            lower_tag in SET_OPTICS or any(w in lower_tag for w in ["view", "shot", "angle", "depth of field", "pose"])
        )

        if is_attire and tag_str not in context_buckets["attire"]:
            context_buckets["attire"].append(tag_str)
        elif is_scene and tag_str not in context_buckets["scene"]:
            context_buckets["scene"].append(tag_str)
        elif is_optics and tag_str not in context_buckets["optics"]:
            context_buckets["optics"].append(tag_str)

        if lower_tag in fluff_set and lower_tag not in ("1girl", "1boy") and not is_alnum_trigger:
            if not item.get("is_bonus_tag") or lower_tag in (
                "masterpiece", "best quality", "worst quality", "low quality",
                "normal quality", "absurdres", "highres", "amazing quality", "very aesthetic"
            ):
                continue

        item["_is_attire"] = is_attire
        item["_is_scene"] = is_scene
        item["_is_optics"] = is_optics
        item["_is_alnum_trigger"] = is_alnum_trigger
        surviving_core.append(item)

    if not surviving_core:
        surviving_core = [
            dict(c, tag=strip_raw_lora_syntax(c.get("tag", "")))
            for c in raw_candidates[:12]
            if not _is_junk_sentence_or_filler_tag(strip_raw_lora_syntax(c.get("tag", "")))
        ]

    detected_gender = provenance.get("gender")
    subject_tag = "1girl" if detected_gender == "female" else ("1boy" if detected_gender == "male" else None)
    if subject_tag and not any(it["tag"].strip().lower() in ("1girl", "1boy") for it in surviving_core):
        surviving_core.append({"tag": subject_tag, "count": None, "is_author": False})

    best_candidate = None
    highest_score = -999999

    for item in surviving_core:
        tag_str = item["tag"].strip()
        lower_tag = tag_str.lower()
        if lower_tag in ("1girl", "1boy"):
            item["anchor_score"] = -9000
            continue

        is_alnum_trigger = bool(item.get("_is_alnum_trigger", False)) or _is_alphanumeric_mixed_trigger(tag_str)
        is_attire = bool(item.get("_is_attire", False))
        is_scene = bool(item.get("_is_scene", False))
        is_optics = bool(item.get("_is_optics", False))
        is_weighted_paren = bool(_WEIGHTED_PAREN_RE.search(tag_str))
        is_whole_wrapped_paren = bool(_WHOLE_WRAPPED_PAREN_RE.match(tag_str))
        has_bad_paren = _has_non_identity_paren_qualifier(lower_tag)
        is_non_identity = False if is_alnum_trigger else (
            _is_non_identity_character_tag(tag_str, lower_tag, is_attire, is_scene, is_optics) if is_character_lora else (
                is_weighted_paren or is_whole_wrapped_paren or bool(_CHAR_NON_IDENTITY_RE.search(_unwrap_weighted_expression(lower_tag) or lower_tag))
            )
        )

        clean_tag_base = re.sub(r"\s*\([^)]*\)", "", lower_tag).replace("_", " ").replace("-", " ").strip()
        clean_tag_words = [w for w in clean_tag_base.split() if w]

        score = 0
        if item.get("is_author", False):
            score += 400
        if item.get("is_bonus_tag", False):
            # Description bonus tags must never displace explicit trainedWords as primary anchor
            score -= 1200
        if is_alnum_trigger:
            # Guaranteed primary-anchor boost for alphanumeric mixed triggers (e.g. leetspeak/character codes)
            score += 2500
            if item.get("is_author", False):
                score += 1500
            if 1 <= len(clean_tag_words) <= 3 and not is_weighted_paren and not is_whole_wrapped_paren and not has_bad_paren:
                score += 500
        if "(" in tag_str and ")" in tag_str:
            if is_weighted_paren or is_whole_wrapped_paren:
                score -= 1800
            elif has_bad_paren:
                score -= 1600 if is_character_lora else 600
            elif clean_tag_base and not is_non_identity:
                score += 1000
        if is_non_identity:
            score -= 2200 if is_character_lora else 900

        if not is_non_identity and not is_weighted_paren and not is_whole_wrapped_paren:
            matched_stem_words = [w for w in clean_tag_words if w in stem_tokens_lower and len(w) >= 3]
            if matched_stem_words:
                score += 900 + min(400, (len(matched_stem_words) - 1) * 200)
            elif any(w in clean_stem for w in clean_tag_words if len(w) > 3 and w not in _STEM_NOISE_TOKENS):
                score += 600

        if is_alnum_trigger or lower_tag not in danbooru_map:
            score += 300
        else:
            rank = danbooru_map[lower_tag]
            score -= (5000 - rank) // 10

        item["anchor_score"] = score
        if score > highest_score:
            highest_score = score
            best_candidate = tag_str

    if is_character_lora and (best_candidate is None or highest_score < -1000):
        fallback_anchor = derive_fallback_anchor_from_stem(filename_stem)
        if fallback_anchor:
            best_candidate = fallback_anchor
            if not any(it["tag"].strip().lower() == fallback_anchor.lower() for it in surviving_core):
                surviving_core.insert(0, {"tag": fallback_anchor, "count": None, "is_author": False, "anchor_score": 500})
        elif best_candidate is None:
            best_candidate = None

    if best_candidate is None and surviving_core:
        non_gender = [
            it["tag"].strip() for it in surviving_core
            if it["tag"].strip().lower() not in ("1girl", "1boy")
            and not _is_nsfw_or_anatomy_tag(it["tag"].strip())
            and not _is_attire_or_accessory_tag(it["tag"].strip())
            and not _is_junk_sentence_or_filler_tag(it["tag"].strip())
        ]
        if non_gender:
            best_candidate = non_gender[0]

    for item in surviving_core:
        item.pop("_is_attire", None)
        item.pop("_is_scene", None)
        item.pop("_is_optics", None)
        item.pop("_is_alnum_trigger", None)
        item["is_primary_anchor"] = (best_candidate is not None and item["tag"].strip() == best_candidate)
        item["is_physical_descriptor"] = False
        item["physical_tier"] = None

    if is_character_lora:
        extract_character_physical_descriptors(surviving_core, primary_anchor=best_candidate)

    anchor_items = [it for it in surviving_core if it.get("is_primary_anchor")]
    subject_items = [it for it in surviving_core if not it.get("is_primary_anchor") and it["tag"].strip().lower() in ("1girl", "1boy")]
    phys_core_items = [it for it in surviving_core if not it.get("is_primary_anchor") and it.get("physical_tier") == "core"]
    phys_sec_items = [it for it in surviving_core if not it.get("is_primary_anchor") and it.get("physical_tier") == "secondary"]
    other_items = [
        it for it in surviving_core
        if not it.get("is_primary_anchor")
        and it["tag"].strip().lower() not in ("1girl", "1boy")
        and not it.get("is_physical_descriptor")
    ]
    surviving_core = anchor_items + subject_items + phys_core_items + phys_sec_items + other_items

    return surviving_core, best_candidate, provenance, context_buckets


def classify_trigger_buckets(raw_candidates, primary_anchor=None, filename_stem="", classification=None) -> dict:
    """
    Classifies trigger candidates (including valid short description/bonus tags)
    into 3 clean, strictly separated buckets:
      - primary_anchor: Character/subject trigger token only (never nude, clothing,
        footwear, accessories, filler, CJK paragraphs, or prose).
      - physical_triggers: Strict physical identity traits (hair, eyes, ears, skin
        tone, horns/wings/tail/markings, build/stature, permanent facial traits).
      - clothing_triggers: Clean short outfit, accessory, and footwear tags.
      - other_triggers: Clean short non-physical tags (includes clothing_triggers
        plus other valid non-identity tags), kept strictly separate from
        physical_triggers.
    """
    is_char = (str(classification or "").strip() == "Subject/Character")
    seen_norm = set()
    clean_items = []

    for entry in (raw_candidates or []):
        is_dict = isinstance(entry, dict)
        raw_str = entry.get("tag", "") if is_dict else entry
        tag_str = strip_raw_lora_syntax(raw_str)
        if not tag_str or _is_junk_sentence_or_filler_tag(tag_str):
            continue
        norm = re.sub(r"[\s_]+", " ", tag_str).strip().lower()
        if not norm or norm in seen_norm:
            continue
        seen_norm.add(norm)
        clean_items.append({
            "tag": tag_str,
            "norm": norm,
            "is_author": bool(entry.get("is_author", False)) if is_dict else False,
            "is_bonus_tag": bool(entry.get("is_bonus_tag", False)) if is_dict else False,
        })

    resolved_anchor = strip_raw_lora_syntax(primary_anchor or "") if primary_anchor else ""
    if resolved_anchor:
        ra_low = re.sub(r"[\s_]+", " ", resolved_anchor).strip().lower()
        if (
            _is_junk_sentence_or_filler_tag(resolved_anchor)
            or _is_nsfw_or_anatomy_tag(ra_low)
            or _is_attire_or_accessory_tag(ra_low)
            or (is_char and _is_non_identity_character_tag(
                resolved_anchor, ra_low, ra_low in SET_ATTIRE, ra_low in SET_SCENE, ra_low in SET_OPTICS
            ))
        ):
            resolved_anchor = ""

    if not resolved_anchor:
        for it in clean_items:
            if it["is_bonus_tag"] or it["norm"] in ("1girl", "1boy", "solo"):
                continue
            if _is_nsfw_or_anatomy_tag(it["norm"]) or _is_attire_or_accessory_tag(it["norm"]):
                continue
            if is_char and _is_non_identity_character_tag(
                it["tag"], it["norm"], it["norm"] in SET_ATTIRE, it["norm"] in SET_SCENE, it["norm"] in SET_OPTICS
            ):
                continue
            resolved_anchor = it["tag"]
            break

    if not resolved_anchor and is_char and filename_stem:
        resolved_anchor = derive_fallback_anchor_from_stem(filename_stem) or ""

    anchor_norm = re.sub(r"[\s_]+", " ", resolved_anchor).strip().lower() if resolved_anchor else ""

    phys_core = []
    phys_secondary = []
    clothing_triggers = []
    other_triggers = []
    seen_clothing = set()
    seen_other = set()

    for it in clean_items:
        tag_str = it["tag"]
        norm = it["norm"]
        if anchor_norm and norm == anchor_norm:
            continue
        if norm in ("1girl", "1boy", "solo", "solo focus"):
            continue
        if _is_nsfw_or_anatomy_tag(norm):
            continue
        if _is_attire_or_accessory_tag(norm):
            if norm not in seen_clothing:
                seen_clothing.add(norm)
                clothing_triggers.append(tag_str)
            if norm not in seen_other:
                seen_other.add(norm)
                other_triggers.append(tag_str)
            continue
        if norm in SET_SCENE or norm in SET_OPTICS:
            if norm not in seen_other:
                seen_other.add(norm)
                other_triggers.append(tag_str)
            continue
        tier = classify_physical_descriptor(tag_str, norm)
        if tier == "core":
            phys_core.append(tag_str)
        elif tier == "secondary":
            phys_secondary.append(tag_str)
        else:
            if norm not in seen_other:
                seen_other.add(norm)
                other_triggers.append(tag_str)

    physical_triggers = deduplicate_hair_eye_traits(phys_core + phys_secondary)
    if anchor_norm:
        physical_triggers = [
            t for t in physical_triggers
            if re.sub(r"[\s_]+", " ", t).strip().lower() != anchor_norm
        ]
    phys_core_clean = [t for t in phys_core if t in physical_triggers]
    phys_sec_clean = [t for t in phys_secondary if t in physical_triggers]

    return {
        "primary_anchor": resolved_anchor or None,
        "physical_triggers": physical_triggers,
        "physical_descriptors": {
            "core": phys_core_clean,
            "secondary": phys_sec_clean,
            "all": list(physical_triggers),
        },
        "clothing_triggers": clothing_triggers,
        "other_triggers": other_triggers,
    }


# Sections 4?5 (directory authority, Klein variant checks, sidecar/metadata
# resolution, and resolve_local_metadata) extracted to:
# modules/lora_engines/metadata_resolver.py (all symbols re-exported above).

# ==========================================================================
# 6. SERVER ROUTE REGISTRATION (PromptServer API)
# ==========================================================================

try:
    routes = server.PromptServer.instance.app.router

    async def handle_lora_metadata(request):
        lora_name = request.query.get("name")
        if not lora_name:
            return web.json_response({"error": "Missing lora name"}, status=400)

        meta = resolve_local_metadata(lora_name)
        if not meta:
            return web.json_response({"error": "LoRA not found on disk"}, status=404)

        resp_meta = dict(meta)
        try:
            saved_ov = get_lora_weight_override(
                lora_hash=resp_meta.get("hash"),
                lora_name=lora_name,
                compute_hash=False,
            )
            if saved_ov is not None:
                resp_meta["user_weight_override"] = saved_ov
        except Exception:
            pass

        return web.json_response(resp_meta)

    async def handle_lora_civitai_fetch(request):
        try:
            body = await request.json()
            lora_name = body.get("name")
            provider = body.get("provider", "civitai")
        except Exception:
            return web.json_response({"error": "Invalid request payload"}, status=400)

        full_path = find_actual_lora_path(lora_name)
        if not full_path or not os.path.exists(full_path):
            return web.json_response({"error": "File not found on disk"}, status=404)

        loop = asyncio.get_event_loop()
        model_hash = await loop.run_in_executor(None, compute_file_sha256, full_path)
        if not model_hash:
            return web.json_response({"error": "Failed to compute file SHA256"}, status=500)

        lm_settings = get_lora_manager_settings()
        domain = get_civitai_domain(provider=provider, lm_settings=lm_settings)
        api_url = f"https://{domain}/api/v1/model-versions/by-hash/{model_hash}"

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SSG-Smart-Modules/4.0",
            "Accept": "application/json"
        }

        api_key = get_civitai_api_key(lm_settings)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        civitai_opener = build_civitai_opener()

        try:
            def fetch_remote():
                req = urllib.request.Request(api_url, headers=headers)
                with civitai_opener.open(req, timeout=12) as resp:
                    if resp.status == 200:
                        return json.loads(resp.read().decode("utf-8"))
                    return None

            civ_data = await loop.run_in_executor(None, fetch_remote)

            if civ_data:
                base_stem, _ = os.path.splitext(full_path)
                meta_sidecar_path = f"{base_stem}.metadata.json"
                try:
                    with open(meta_sidecar_path, "w", encoding="utf-8") as f:
                        json.dump(civ_data, f, indent=2)
                except Exception as e:
                    print(f"{AW_BLUE}[SSG LoRA Fetch]{AW_RESET} Could not write {meta_sidecar_path}: {e}")

                images = civ_data.get("images", [])
                primary_image_url = images[0].get("url") if images else None
                if primary_image_url and isinstance(primary_image_url, str):
                    primary_image_url = primary_image_url.strip()
                    if domain == "civitai.red" and "://image.civitai.com/" in primary_image_url:
                        primary_image_url = primary_image_url.replace("://image.civitai.com/", "://image.civitai.red/", 1)
                    parsed_url = urlparse(primary_image_url)
                    ext = os.path.splitext(parsed_url.path)[1].lower()
                    if not ext or ext not in [".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm"]:
                        ext = ".png"

                    preview_target = f"{base_stem}.preview{ext}"

                    def download_img():
                        try:
                            if not is_allowed_civitai_url(primary_image_url):
                                print(f"{AW_BLUE}[SSG LoRA Fetch]{AW_RESET} Blocked non-Civitai preview URL: {primary_image_url}")
                                return
                            if not os.path.exists(preview_target):
                                img_req = urllib.request.Request(primary_image_url, headers=headers)
                                with civitai_opener.open(img_req, timeout=12) as img_resp:
                                    with open(preview_target, "wb") as f_img:
                                        f_img.write(img_resp.read())
                        except Exception as e:
                            print(f"{AW_BLUE}[SSG LoRA Fetch]{AW_RESET} Image download error: {e}")
                    await loop.run_in_executor(None, download_img)

                refreshed_meta = resolve_local_metadata(lora_name)
                if refreshed_meta:
                    refreshed_meta["tier"] = f"Downloaded from {domain}"
                    return web.json_response(refreshed_meta)

                return web.json_response({"error": "Failed refreshing parsed metadata after remote fetch"}, status=500)
            else:
                return web.json_response({"error": f"Model not found on {domain} by hash"}, status=404)

        except urllib.error.HTTPError as e:
            return web.json_response({"error": f"{domain} HTTP {e.code}: Model not found by hash"}, status=e.code)
        except Exception as e:
            print(f"{AW_BLUE}[SSG LoRA Fetch Error]{AW_RESET} Query to {domain} failed: {e}")
            return web.json_response({"error": f"Query to {domain} failed."}, status=500)

    async def handle_lora_preview_serve(request):
        raw_path = request.query.get("path")
        if not raw_path or "\x00" in raw_path:
            return web.Response(status=404)

        unquoted = urllib.request.unquote(raw_path)
        if "\x00" in unquoted:
            return web.Response(status=400)
        real_path = os.path.realpath(unquoted)

        allowed_roots = list(get_all_lora_search_roots())
        allowed_roots.extend(get_lm_examples_directories())
        allowed_roots.extend(get_lora_manager_allowed_media_roots())

        if not is_path_within_roots(real_path, allowed_roots):
            return web.Response(status=403)

        if os.path.splitext(real_path)[1].lower() not in ALLOWED_PREVIEW_MEDIA_EXTS:
            return web.Response(status=403)

        if not os.path.isfile(real_path):
            return web.Response(status=404)

        return web.FileResponse(real_path)

    async def handle_lora_list_filtered(request):
        """
        Serves local LoRA catalog with architecture classification and
        compatibility flags derived from the active bus lane or query family.
        """
        try:
            lane_param = request.query.get("lane", "1")
            lane = parse_bus_lane(lane_param, default=1)
            lane_model_info = SSG_BACKEND_BUS.get(lane, {}).get("model", {})
            active_target_key = lane_model_info.get("target_lora_key")

            family_override = request.query.get("family")
            if family_override:
                clean_family_override = str(family_override).strip()
                if clean_family_override.lower() == "unfiltered":
                    active_target_key = None
                elif clean_family_override.upper() != "AUTO":
                    active_target_key = get_target_lora_family(clean_family_override)

            all_loras = folder_paths.get_filename_list("loras")
            results = []
            for lora_rel in all_loras:
                clean_rel = lora_rel.replace("\\", "/").strip()
                inferred = infer_family_from_path_hierarchy(clean_rel)
                is_compat = True
                compat_msg = "Unchecked"
                if active_target_key and inferred:
                    is_compat, compat_msg = check_lora_compatibility(inferred, active_target_key)
                
                results.append({
                    "name": clean_rel,
                    "stem": os.path.splitext(os.path.basename(clean_rel))[0],
                    "family": inferred or "unknown",
                    "compatible": is_compat,
                    "status_note": compat_msg
                })

            return web.json_response({
                "status": "success",
                "active_target_lora_key": active_target_key,
                "count": len(results),
                "loras": results
            })
        except Exception as e:
            print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed listing filtered LoRAs: {e}")
            return web.json_response({"status": "error", "message": "Failed to list LoRAs."}, status=500)

    async def handle_lora_physical_tags_save(request):
        """
        Persists Character LoRA ◆ physical descriptors into the LoRA's local
        .metadata.json sidecar, enforcing the Character-only gate, strict
        exclusion filter, and 6-descriptor cap.
        """
        try:
            body = await request.json()
            lora_name = body.get("name")
            classification = str(body.get("classification") or "").strip()
            raw_phys = body.get("physical_descriptors") or {}
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)

        if not lora_name or lora_name == "None":
            return web.json_response({"error": "Missing lora name"}, status=400)

        full_path = find_actual_lora_path(lora_name)
        if not full_path or not os.path.exists(full_path):
            return web.json_response({"error": "LoRA not found on disk"}, status=404)

        if classification and classification != "Subject/Character":
            return web.json_response(
                {"error": "Secondary ◆ physical descriptors are only permitted on Character LoRAs"},
                status=400,
            )

        base_stem, _ = os.path.splitext(full_path)
        meta_path = f"{base_stem}.metadata.json"
        existing_data = {}
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8", errors="ignore") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        existing_data = loaded
            except Exception:
                existing_data = {}

        primary_anchor = body.get("primary_anchor")
        sanitized = extract_character_physical_descriptors(
            [],
            primary_anchor=primary_anchor,
            persisted_override=raw_phys if isinstance(raw_phys, dict) else {"all": list(raw_phys or [])},
        )
        existing_data["ssg_physical_descriptors"] = sanitized
        try:
            tmp_path = f"{meta_path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, indent=2)
            os.replace(tmp_path, meta_path)
        except Exception as e:
            print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed writing physical tags sidecar: {e}")
            return web.json_response({"error": "Failed writing metadata sidecar."}, status=500)

        return web.json_response({
            "status": "success",
            "physical_descriptors": sanitized,
            "stature_tier": infer_stature_tier_from_tags(sanitized.get("all", [])),
        })

    async def handle_lora_weight_overrides_list(request):
        """Return all saved per-LoRA-hash weight overrides from user/ssg_suite/."""
        try:
            overrides = load_lora_weight_overrides()
            return web.json_response({
                "status": "success",
                "count": len(overrides),
                "overrides": overrides,
            })
        except Exception as e:
            print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed listing weight overrides: {e}")
            return web.json_response({"status": "error", "message": "Failed to load weight overrides."}, status=500)

    async def handle_lora_weight_override_save(request):
        """Persist or clear a per-LoRA-hash weight override in user/ssg_suite/."""
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)

        lora_name = str(body.get("name") or "").strip()
        raw_hash = str(body.get("hash") or "").strip().lower() or None
        clear_flag = bool(body.get("clear", False))

        full_path = find_actual_lora_path(lora_name) if (lora_name and lora_name != "None") else None
        if not raw_hash and full_path and os.path.isfile(full_path):
            loop = asyncio.get_event_loop()
            raw_hash = await loop.run_in_executor(None, compute_file_sha256, full_path)

        if not raw_hash:
            return web.json_response({"error": "Could not resolve LoRA content hash"}, status=400)

        if clear_flag:
            deleted = delete_lora_weight_override(lora_hash=raw_hash)
            return web.json_response({
                "status": "success",
                "cleared": bool(deleted),
                "hash": raw_hash,
            })

        try:
            m_w = float(body.get("model_weight", body.get("weight")))
        except (TypeError, ValueError):
            return web.json_response({"error": "Invalid model_weight"}, status=400)

        raw_c = body.get("clip_weight", m_w)
        try:
            c_w = float(raw_c) if raw_c is not None else m_w
        except (TypeError, ValueError):
            c_w = m_w

        saved = save_lora_weight_override(
            m_w,
            c_w,
            lora_hash=raw_hash,
            lora_path=full_path,
            lora_name=lora_name,
        )
        if not saved:
            return web.json_response({"error": "Failed saving per-hash weight override"}, status=500)

        return web.json_response({
            "status": "success",
            "hash": saved["hash"],
            "override": saved,
        })

    async def handle_lora_notes_save(request):
        """
        Persists user notes (e.g. gender overrides like 'male' / '1boy') into
        the LoRA's sibling <stem>.metadata.json sidecar, preserving all existing
        Civitai metadata fields intact.
        """
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)

        lora_name = str(body.get("lora_name") or body.get("name") or "").strip()
        raw_file_path = str(body.get("file_path") or "").strip()
        raw_notes = body.get("notes", "")
        if raw_notes is None:
            raw_notes = ""
        if not isinstance(raw_notes, str):
            raw_notes = str(raw_notes)
        clean_notes = raw_notes.strip()[:2000]

        if not lora_name and not raw_file_path:
            return web.json_response({"error": "Missing lora_name or file_path"}, status=400)
        if lora_name == "None":
            return web.json_response({"error": "Invalid lora_name"}, status=400)

        if lora_name:
            candidate_path = find_actual_lora_path(lora_name)
        else:
            candidate_path = raw_file_path

        if not candidate_path:
            return web.json_response({"error": "LoRA not found on disk"}, status=404)

        real_lora_path = os.path.realpath(candidate_path)
        allowed_roots = [os.path.realpath(r) for r in get_all_lora_search_roots() if r]
        if not allowed_roots:
            return web.json_response({"error": "No configured LoRA roots"}, status=500)

        def _is_within_allowed_roots(target_path):
            norm_target = os.path.normcase(os.path.realpath(target_path))
            for root in allowed_roots:
                norm_root = os.path.normcase(root)
                try:
                    if os.path.commonpath([norm_target, norm_root]) == norm_root:
                        return True
                except ValueError:
                    continue
            return False

        if not _is_within_allowed_roots(real_lora_path):
            return web.json_response({"error": "Access denied: path outside configured LoRA roots"}, status=403)

        if not os.path.exists(real_lora_path) or not os.path.isfile(real_lora_path):
            return web.json_response({"error": "LoRA not found on disk"}, status=404)

        base_stem, _ = os.path.splitext(real_lora_path)
        meta_path = os.path.realpath(f"{base_stem}.metadata.json")
        if not _is_within_allowed_roots(meta_path):
            return web.json_response({"error": "Access denied: sidecar path outside configured LoRA roots"}, status=403)

        existing_data = {}
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8", errors="ignore") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        existing_data = loaded
            except Exception:
                existing_data = {}

        existing_data["notes"] = clean_notes
        try:
            tmp_path = f"{meta_path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, indent=2)
            os.replace(tmp_path, meta_path)
        except Exception as e:
            print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed writing user notes sidecar: {e}")
            return web.json_response({"error": "Failed writing metadata sidecar."}, status=500)

        try:
            reset_lora_metadata_cache()
        except Exception:
            pass

        updated_provenance = None
        lookup_id = lora_name or os.path.basename(real_lora_path)
        try:
            refreshed = resolve_local_metadata(lookup_id)
            if isinstance(refreshed, dict):
                updated_provenance = refreshed.get("provenance")
        except Exception:
            pass

        resp = {
            "status": "success",
            "notes": clean_notes,
        }
        if updated_provenance is not None:
            resp["provenance"] = updated_provenance
        return web.json_response(resp)

    routes.add_get("/ssg/lora/metadata", handle_lora_metadata)
    routes.add_post("/ssg/lora/civitai", handle_lora_civitai_fetch)
    routes.add_post("/ssg/lora/physical_tags", handle_lora_physical_tags_save)
    routes.add_post("/api/ssg/lora/notes", handle_lora_notes_save)
    routes.add_get("/ssg/lora/weight_overrides", handle_lora_weight_overrides_list)
    routes.add_post("/ssg/lora/weight_override", handle_lora_weight_override_save)
    routes.add_get("/ssg/lora/preview", handle_lora_preview_serve)
    routes.add_get("/ssg/lora/list", handle_lora_list_filtered)
    routes.add_get("/api/ssg/lora/list", handle_lora_list_filtered)

except Exception as e:
    print(f"{AW_BLUE}[SSG LoRA Warning]{AW_RESET} Could not initialize LoRA HTTP routes: {e}")

# ==========================================================================
# 7. STANDALONE MODULE EXECUTION CONTROLLER (DUAL IMAGE STACK V4)
# ==========================================================================

class SSGLoraToolbox:
    """
    SSG LoRA Toolbox & Master Inspector (V4 Dual-Stack Architecture)
    Top Stack (Global): Direct MODEL and CLIP tensor patching with master gain.
    Bottom Stack (Regional): Hardware weight isolation into dedicated SSG_LORA_STACK
    packets routed directly to Lip Service.
    Actively sniffs bus lane for model architecture compatibility.
    """

    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "model": ("MODEL", {"lazy": True}),
                "clip": ("CLIP", {"lazy": True}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    def check_lazy_status(self, target_socket="None", deck_config="{}", model=None, clip=None, **kwargs):
        parsed_config = {}
        if deck_config:
            try:
                parsed_config = json.loads(deck_config) if isinstance(deck_config, str) else deck_config
                if not isinstance(parsed_config, dict):
                    parsed_config = {}
            except Exception:
                parsed_config = {}

        lane = parse_bus_lane(target_socket, default=1, deck_config=parsed_config)
        if lane == 0:
            return []
        return [k for k, v in (("model", model), ("clip", clip)) if v is None]

    RETURN_TYPES = ("MODEL", "CLIP")
    RETURN_NAMES = ("model", "clip")
    FUNCTION = "apply_lora_stack"
    CATEGORY = "SSG Network Logic/Modules"

    def apply_lora_stack(
        self,
        target_socket="None",
        deck_config="{}",
        model=None,
        clip=None,
        unique_id=None,
        **kwargs
    ):
        parsed_config = {}
        if deck_config:
            try:
                parsed_config = json.loads(deck_config) if isinstance(deck_config, str) else deck_config
                if not isinstance(parsed_config, dict):
                    parsed_config = {}
            except Exception as e:
                print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Invalid deck_config serialization: {e}")
                parsed_config = {}

        node_id_str = str(unique_id) if unique_id is not None else None
        lane = parse_bus_lane(target_socket, default=1, deck_config=parsed_config)
        if lane == 0:
            if node_id_str:
                evict_node_from_backend_bus(node_id_str, domains=("loras",))
            return (model, clip)
        lane_model_info = SSG_BACKEND_BUS.get(lane, {}).get("model", {}) if lane > 0 else {}
        active_target_lora_key = lane_model_info.get("target_lora_key")
        active_family_key = str(lane_model_info.get("family_key") or "").strip()

        arch_override = str(parsed_config.get("arch_override") or "AUTO").strip()
        if arch_override.lower() == "unfiltered":
            active_target_lora_key = None
            active_family_key = ""
        elif arch_override and arch_override.upper() != "AUTO":
            active_target_lora_key = get_target_lora_family(arch_override)
            active_family_key = arch_override
        elif not active_family_key:
            cfg_target_model = str(parsed_config.get("target_model") or "").strip()
            if cfg_target_model and cfg_target_model.lower() not in ("unfiltered", "unknown", "auto"):
                active_family_key = cfg_target_model

        active_slot = parsed_config.get("active_slot", "A")
        slots_block = parsed_config.get("slots", {})

        current_bank = slots_block.get(active_slot, {})
        global_loras = current_bank.get("global_loras", [])
        regional_loras = current_bank.get("regional_loras", [])
        detailer_loras = current_bank.get("detailer_loras", [])

        master_strength = float(parsed_config.get("master_strength", 1.0))
        force_single_strength = bool(parsed_config.get("force_single_strength", False))
        allow_incompatible = bool(parsed_config.get("allow_incompatible", False))
        civitai_provider = str(parsed_config.get("civitai_provider") or "civitai").strip()
        auto_fetch_civitai_meta = (
            bool(parsed_config["auto_fetch_civitai_meta"])
            if "auto_fetch_civitai_meta" in parsed_config
            else True
        )
        auto_download_civitai_preview = (
            bool(parsed_config["auto_download_civitai_preview"])
            if "auto_download_civitai_preview" in parsed_config
            else bool(parsed_config.get("auto_fetch_civitai", False))
        )

        curr_model = model
        curr_clip = clip

        missing_count = 0
        incompatible_count = 0
        active_global_count = 0
        active_regional_count = 0
        active_detailer_count = 0
        total_global_count = len(global_loras)
        total_regional_count = len(regional_loras)
        total_detailer_count = len(detailer_loras)
        applied_names = []

        if model is None:
            if lane > 0:
                update_bus_lane(lane, "loras", {
                    "node_id": node_id_str,
                    "active_slot": str(active_slot),
                    "master_strength": float(master_strength),
                    "target_lora_key": active_target_lora_key,
                    "stack": [],
                    "regional_stack": [],
                    "detailer_stack": []
                }, node_id=node_id_str)
            return (None, clip)

        def _resolve_slot_weights(slot_dict, lora_file_name):
            has_model_w = ("model_weight" in slot_dict and slot_dict.get("model_weight") is not None) or ("str" in slot_dict and slot_dict.get("str") is not None)
            has_clip_w = ("clip_weight" in slot_dict and slot_dict.get("clip_weight") is not None) or ("clip" in slot_dict and slot_dict.get("clip") is not None)
            if has_model_w and has_clip_w:
                return (
                    float(slot_dict.get("model_weight", slot_dict.get("str", 1.0))),
                    float(slot_dict.get("clip_weight", slot_dict.get("clip", 1.0))),
                )
            rec_default = 1.0
            try:
                sniffed_meta = resolve_local_metadata(lora_file_name, compute_hash=False)
                if isinstance(sniffed_meta, dict) and sniffed_meta.get("recommended_weight") is not None:
                    rec_default = float(sniffed_meta["recommended_weight"])
            except Exception:
                pass
            mw = float(slot_dict.get("model_weight", slot_dict.get("str", rec_default))) if has_model_w else rec_default
            cw = float(slot_dict.get("clip_weight", slot_dict.get("clip", rec_default))) if has_clip_w else rec_default
            return (mw, cw)

        # ── 1. Execution: Bottom Regional Stack (Hardware Serializer - Model Remains Pristine) ──
        applied_regional_telemetry = []
        for r_slot in regional_loras:
            if not r_slot.get("enabled", True):
                continue

            r_name = r_slot.get("name")
            if not r_name or r_name == "None":
                continue

            # Regional slots carry raw weights unaffected by master gain
            model_weight, clip_weight = _resolve_slot_weights(r_slot, r_name)
            clean_stem = os.path.splitext(os.path.basename(r_name))[0]

            full_lora_path = find_actual_lora_path(r_name)

            if not full_lora_path or not os.path.exists(full_lora_path):
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Regional slot '{r_name}' not found on disk. Bypassing safely.")
                continue

            # Check architecture compatibility against Omnibus bus
            inferred_family = infer_family_from_path_hierarchy(full_lora_path)
            if active_target_lora_key and inferred_family:
                is_compat, compat_msg = check_lora_compatibility(inferred_family, active_target_lora_key)
                if not is_compat:
                    incompatible_count += 1
                    if not allow_incompatible:
                        print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Skipping incompatible regional LoRA '{clean_stem}': {compat_msg}")
                        continue
                    print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Regional LoRA '{clean_stem}' architecture mismatch (allow_incompatible override): {compat_msg}")

            try:
                sync_res = ensure_civitai_sidecar_on_run(
                    full_lora_path,
                    auto_fetch_meta=auto_fetch_civitai_meta,
                    auto_download_preview=auto_download_civitai_preview,
                    provider=civitai_provider,
                )
                active_regional_count += 1
                applied_names.append(f"{clean_stem} [Reg]")

                primary_anchor = r_slot.get("primary_anchor")
                triggers = r_slot.get("triggers", [])
                provenance = r_slot.get("provenance", {"gender": "unknown", "cast": None, "is_multi": False})
                context_buckets = r_slot.get("context_buckets", {"attire": [], "scene": [], "optics": []})
                physical_descriptors = r_slot.get("physical_descriptors")
                stature_tier = r_slot.get("stature_tier")

                if sync_res.get("fetched_meta") or not primary_anchor or not triggers or provenance.get("gender") == "unknown" or not isinstance(physical_descriptors, dict):
                    meta = resolve_local_metadata(r_name)
                    if meta:
                        primary_anchor = primary_anchor or meta.get("primary_anchor")
                        triggers = triggers or meta.get("triggers", [])
                        if provenance.get("gender") == "unknown":
                            provenance = meta.get("provenance", provenance)
                        if not context_buckets.get("attire") and not context_buckets.get("scene"):
                            context_buckets = meta.get("context_buckets", context_buckets)
                        if not isinstance(physical_descriptors, dict):
                            physical_descriptors = meta.get("physical_descriptors", {"core": [], "secondary": [], "all": []})
                        if not stature_tier:
                            stature_tier = meta.get("stature_tier", "standard")

                slot_cls = r_slot.get("classification", "Subject/Character")
                if slot_cls == "Subject/Character":
                    if not isinstance(physical_descriptors, dict):
                        physical_descriptors = {"core": [], "secondary": [], "all": []}
                    if not stature_tier:
                        stature_tier = infer_stature_tier_from_tags(physical_descriptors.get("all", []))
                else:
                    physical_descriptors = {"core": [], "secondary": [], "all": []}
                    stature_tier = "standard"

                if slot_cls == "Subject/Character" and not (isinstance(primary_anchor, str) and primary_anchor.strip()):
                    fallback_anchor = derive_fallback_anchor_from_stem(clean_stem)
                    primary_anchor = fallback_anchor if fallback_anchor else None

                clean_primary_anchor = strip_raw_lora_syntax(primary_anchor) if isinstance(primary_anchor, str) and primary_anchor.strip() else primary_anchor
                clean_triggers = deduplicate_hair_eye_traits(list(triggers or []))
                raw_selected = r_slot.get("selected_triggers", [])
                clean_selected = deduplicate_hair_eye_traits(list(raw_selected)) if isinstance(raw_selected, list) else raw_selected

                slot_hash = str(r_slot.get("hash") or "").strip().lower() or None
                if not slot_hash:
                    try:
                        slot_hash = compute_file_sha256(full_lora_path)
                    except Exception:
                        slot_hash = None

                is_manual_adjusted = bool(
                    r_slot.get("manual_weight")
                    or r_slot.get("_manualWeight")
                    or is_regional_lora_weight_locked(r_slot)
                )
                if is_manual_adjusted and slot_hash and is_character_lora_entry({"classification": slot_cls}):
                    try:
                        save_lora_weight_override(
                            model_weight,
                            clip_weight,
                            lora_hash=slot_hash,
                            lora_path=full_lora_path,
                            lora_name=r_name,
                            name_hint=clean_stem,
                        )
                    except Exception:
                        pass

                reg_entry = {
                    "id": r_slot.get("id"),
                    "name": clean_stem,
                    "file": r_name,
                    "hash": slot_hash,
                    "model_weight": model_weight,
                    "clip_weight": clip_weight,
                    "classification": slot_cls,
                    "primary_anchor": clean_primary_anchor or None,
                    "physical_descriptors": physical_descriptors,
                    "stature_tier": stature_tier,
                    "triggers": clean_triggers,
                    "selected_triggers": clean_selected,
                    "provenance": provenance,
                    "context_buckets": context_buckets,
                    "inferred_family": inferred_family
                }
                for lock_k in ("weight_locked", "user_locked", "lock_weight", "cap_override"):
                    if r_slot.get(lock_k):
                        reg_entry[lock_k] = True
                if is_manual_adjusted:
                    reg_entry["manual_weight"] = True
                applied_regional_telemetry.append(reg_entry)
            except Exception as e:
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed to serialize regional LoRA '{r_name}': {e}")

        apply_regional_lora_weight_cap_to_stack(
            applied_regional_telemetry,
            model_family=active_family_key or active_target_lora_key,
            mutate=True,
        )

        regional_stack_payload = {
            "version": "4.0",
            "count": len(applied_regional_telemetry),
            "loras": applied_regional_telemetry
        }

        # ── 1B. Execution: Detailer Stack (Hardware Serializer - Isolated for SSG Catfishin', Main Model Untouched) ──
        applied_detailer_telemetry = []
        for d_slot in detailer_loras:
            if not isinstance(d_slot, dict) or not d_slot.get("enabled", True):
                continue

            d_name = d_slot.get("name")
            if not d_name or d_name == "None":
                continue

            # Detailer slots carry raw weights unaffected by master gain
            model_weight, clip_weight = _resolve_slot_weights(d_slot, d_name)
            clean_stem = os.path.splitext(os.path.basename(d_name))[0]

            full_lora_path = find_actual_lora_path(d_name)

            if not full_lora_path or not os.path.exists(full_lora_path):
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Detailer slot '{d_name}' not found on disk. Bypassing safely.")
                continue

            # Check architecture compatibility against Omnibus bus
            inferred_family = infer_family_from_path_hierarchy(full_lora_path)
            if active_target_lora_key and inferred_family:
                is_compat, compat_msg = check_lora_compatibility(inferred_family, active_target_lora_key)
                if not is_compat:
                    incompatible_count += 1
                    if not allow_incompatible:
                        print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Skipping incompatible detailer LoRA '{clean_stem}': {compat_msg}")
                        continue
                    print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Detailer LoRA '{clean_stem}' architecture mismatch (allow_incompatible override): {compat_msg}")

            try:
                sync_res = ensure_civitai_sidecar_on_run(
                    full_lora_path,
                    auto_fetch_meta=auto_fetch_civitai_meta,
                    auto_download_preview=auto_download_civitai_preview,
                    provider=civitai_provider,
                )
                active_detailer_count += 1
                applied_names.append(f"{clean_stem} [Det]")

                primary_anchor = d_slot.get("primary_anchor")
                triggers = d_slot.get("triggers", [])

                if sync_res.get("fetched_meta") or not primary_anchor or not triggers:
                    meta = resolve_local_metadata(d_name)
                    if meta:
                        primary_anchor = primary_anchor or meta.get("primary_anchor")
                        triggers = triggers or meta.get("triggers", [])

                clean_det_anchor = strip_raw_lora_syntax(primary_anchor) if isinstance(primary_anchor, str) and primary_anchor.strip() else primary_anchor
                clean_det_triggers = deduplicate_hair_eye_traits(list(triggers or []))
                raw_det_selected = d_slot.get("selected_triggers", None)
                clean_det_selected = deduplicate_hair_eye_traits(list(raw_det_selected)) if isinstance(raw_det_selected, list) else raw_det_selected

                applied_detailer_telemetry.append({
                    "id": d_slot.get("id"),
                    "name": clean_stem,
                    "file": d_name,
                    "model_weight": model_weight,
                    "clip_weight": clip_weight,
                    "classification": d_slot.get("classification", "Detail/Concept"),
                    "primary_anchor": clean_det_anchor or None,
                    "triggers": clean_det_triggers,
                    "selected_triggers": clean_det_selected,
                    "inferred_family": inferred_family
                })
            except Exception as e:
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed to serialize detailer LoRA '{d_name}': {e}")

        # ── 2. Execution: Top Global Stack (Direct Model/CLIP Patching with Master Gain) ──
        applied_global_telemetry = []

        for g_slot in global_loras:
            if not g_slot.get("enabled", True):
                continue

            lora_name = g_slot.get("name")
            if not lora_name or lora_name == "None":
                continue

            base_model_weight, base_clip_weight = _resolve_slot_weights(g_slot, lora_name)

            effective_model_str = base_model_weight * master_strength
            effective_clip_str = base_clip_weight * master_strength

            full_lora_path = find_actual_lora_path(lora_name)

            if not full_lora_path or not os.path.exists(full_lora_path):
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Global slot '{lora_name}' not found on disk. Bypassing safely.")
                continue

            clean_stem = os.path.splitext(os.path.basename(lora_name))[0]
            inferred_family = infer_family_from_path_hierarchy(full_lora_path)

            # Check architecture compatibility against Omnibus bus
            if active_target_lora_key and inferred_family:
                is_compat, compat_msg = check_lora_compatibility(inferred_family, active_target_lora_key)
                if not is_compat:
                    incompatible_count += 1
                    if not allow_incompatible:
                        print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Skipping incompatible global LoRA '{clean_stem}': {compat_msg}")
                        continue
                    print(f"{AW_BLUE}[SSG LoRA Toolbox Warning]{AW_RESET} Global LoRA '{clean_stem}' architecture mismatch (allow_incompatible override): {compat_msg}")

            try:
                sync_res = ensure_civitai_sidecar_on_run(
                    full_lora_path,
                    auto_fetch_meta=auto_fetch_civitai_meta,
                    auto_download_preview=auto_download_civitai_preview,
                    provider=civitai_provider,
                )
                lora_weights = comfy.utils.load_torch_file(full_lora_path, safe_load=True)

                if active_target_lora_key == "ltxv" and not force_single_strength:
                    buckets = {"str": {}, "v2a": {}, "aud": {}, "a2v": {}, "oth": {}}
                    for k, v in lora_weights.items():
                        kl = k.lower()
                        if "v2a" in kl or "video_to_audio" in kl:
                            buckets["v2a"][k] = v
                        elif "a2v" in kl or "audio_to_video" in kl:
                            buckets["a2v"][k] = v
                        elif "audio" in kl or "vocoder" in kl:
                            buckets["aud"][k] = v
                        elif "transformer_blocks" in kl or "adaln_single" in kl or "patchify_proj" in kl or "video" in kl:
                            buckets["str"][k] = v
                        else:
                            buckets["oth"][k] = v

                    bucket_weights = {
                        "str": effective_model_str,
                        "v2a": float(g_slot.get("v2a", base_model_weight)) * master_strength,
                        "aud": float(g_slot.get("aud", base_model_weight)) * master_strength,
                        "a2v": float(g_slot.get("a2v", base_model_weight)) * master_strength,
                        "oth": float(g_slot.get("oth", base_model_weight)) * master_strength,
                    }
                    for b_key, sub_sd in buckets.items():
                        if not sub_sd:
                            continue
                        b_str = bucket_weights[b_key]
                        b_clip = effective_clip_str if b_key == "str" else 0.0
                        if b_str == 0.0 and b_clip == 0.0:
                            continue
                        curr_model, curr_clip = comfy.sd.load_lora_for_models(
                            curr_model, curr_clip, sub_sd, b_str, b_clip
                        )
                else:
                    curr_model, curr_clip = comfy.sd.load_lora_for_models(
                        curr_model,
                        curr_clip,
                        lora_weights,
                        effective_model_str,
                        effective_clip_str
                    )

                active_global_count += 1
                applied_names.append(f"{clean_stem} [Glob]")

                primary_anchor = g_slot.get("primary_anchor")
                triggers = g_slot.get("triggers", [])
                provenance = g_slot.get("provenance", {"gender": "unknown", "cast": None, "is_multi": False})
                context_buckets = g_slot.get("context_buckets", {"attire": [], "scene": [], "optics": []})
                physical_descriptors = g_slot.get("physical_descriptors")
                stature_tier = g_slot.get("stature_tier")

                if sync_res.get("fetched_meta") or not primary_anchor or not triggers or not isinstance(physical_descriptors, dict):
                    meta = resolve_local_metadata(lora_name)
                    if meta:
                        primary_anchor = primary_anchor or meta.get("primary_anchor")
                        triggers = triggers or meta.get("triggers", [])
                        if provenance.get("gender") == "unknown":
                            provenance = meta.get("provenance", provenance)
                        if not context_buckets.get("attire") and not context_buckets.get("scene"):
                            context_buckets = meta.get("context_buckets", context_buckets)
                        if not isinstance(physical_descriptors, dict):
                            physical_descriptors = meta.get("physical_descriptors", {"core": [], "secondary": [], "all": []})
                        if not stature_tier:
                            stature_tier = meta.get("stature_tier", "standard")

                g_cls = g_slot.get("classification", "Style/Aesthetic")
                if g_cls == "Subject/Character":
                    if not isinstance(physical_descriptors, dict):
                        physical_descriptors = {"core": [], "secondary": [], "all": []}
                    if not stature_tier:
                        stature_tier = infer_stature_tier_from_tags(physical_descriptors.get("all", []))
                else:
                    physical_descriptors = {"core": [], "secondary": [], "all": []}
                    stature_tier = "standard"

                clean_g_anchor = strip_raw_lora_syntax(primary_anchor) if isinstance(primary_anchor, str) and primary_anchor.strip() else primary_anchor
                clean_g_triggers = deduplicate_hair_eye_traits(list(triggers or []))
                raw_g_selected = g_slot.get("selected_triggers", [])
                clean_g_selected = deduplicate_hair_eye_traits(list(raw_g_selected)) if isinstance(raw_g_selected, list) else raw_g_selected

                applied_global_telemetry.append({
                    "id": g_slot.get("id"),
                    "name": clean_stem,
                    "file": lora_name,
                    "model_weight": float(effective_model_str),
                    "clip_weight": float(effective_clip_str),
                    "primary_anchor": clean_g_anchor or None,
                    "physical_descriptors": physical_descriptors,
                    "stature_tier": stature_tier,
                    "triggers": clean_g_triggers,
                    "selected_triggers": clean_g_selected,
                    "classification": g_cls,
                    "provenance": provenance,
                    "context_buckets": context_buckets,
                    "inferred_family": inferred_family
                })

            except Exception as e:
                missing_count += 1
                print(f"{AW_BLUE}[SSG LoRA Toolbox Error]{AW_RESET} Failed to patch global LoRA '{lora_name}': {e}")

        # ── 3. Publish Live Telemetry to Backend Bus ──
        if lane > 0:
            update_bus_lane(lane, "loras", {
                "node_id": node_id_str,
                "active_slot": str(active_slot),
                "master_strength": float(master_strength),
                "target_lora_key": active_target_lora_key,
                "stack": applied_global_telemetry,
                "regional_stack": applied_regional_telemetry,
                "detailer_stack": applied_detailer_telemetry
            }, node_id=node_id_str)

        summary_status = f"Slot [{active_slot}] | G: {active_global_count}/{total_global_count} | R: {active_regional_count}/{total_regional_count} | D: {active_detailer_count}/{total_detailer_count}"
        if active_target_lora_key:
            summary_status += f" [{active_target_lora_key.upper()}]"
        if missing_count > 0:
            summary_status += f" [{missing_count} MISSING]"
        if incompatible_count > 0:
            summary_status += f" [{incompatible_count} MISMATCH]"
        if applied_names:
            summary_status += f" ➔ {', '.join(applied_names)}"

        return (curr_model, curr_clip)

NODE_CLASS_MAPPINGS = {
    "SSGLoraToolbox": SSGLoraToolbox
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGLoraToolbox": "SSG LoRA Toolbox"
}
