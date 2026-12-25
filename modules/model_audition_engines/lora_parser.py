# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/lora_parser.py
# Status: Smart LoRA Strength Parser, Safetensors Header Reader & Conflict-Free Trigger Classifier.
# ==========================================================================

from __future__ import annotations

import html
import json
import os
import re
import struct
from typing import Any, Dict, List, Optional, Tuple

from .constants import _normalize_rel_path, folder_paths
from .discovery import _get_folder_roots, _load_sidecar_dict_for_asset


_LORA_SYNTAX_RE = re.compile(r"<lora:[^>]+>", re.IGNORECASE)
_LORA_STRENGTH_TAG_RE = re.compile(r"<lora:[^:>]+:([0-9]+(?:\.[0-9]+)?)>", re.IGNORECASE)
_LORA_STRENGTH_TEXT_RE = re.compile(
    r"(?i)\b(?:recommended\s+)?(?:lora\s+)?(?:strength|weight|scale)\s*[:=\-–—>]\s*"
    r"([0-2](?:\.\d+)?)(?:\s*(?:[-–—~]|to)\s*([0-2](?:\.\d+)?))?"
)

_OUTFIT_TOKEN_RE = re.compile(
    r"(?i)\b(?:"
    r"outfit|costume|attire|clothes|clothing|uniform|school\s+uniform|serafuku|sailor\s+uniform|"
    r"armor|armour|pauldrons|breastplate|gauntlets|greaves|helm|helmet|visor|"
    r"dress|sundress|ballgown|gown|kimono|yukata|qipao|cheongsam|hanbok|hakama|haori|obi|"
    r"skirt|miniskirt|mini\s+skirt|pleated\s+skirt|pencil\s+skirt|shorts|hotpants|pants|trousers|jeans|leggings|"
    r"shirt|t-shirt|tee|blouse|tank\s+top|crop\s+top|tube\s+top|camisole|halterneck|sweater|cardigan|hoodie|"
    r"jacket|coat|trench\s+coat|blazer|vest|waistcoat|suit|tuxedo|cloak|cape|scarf|shawl|poncho|apron|maid\s+apron|"
    r"bodysuit|catsuit|leotard|plugsuit|unitard|jumpsuit|romper|overalls|swimsuit|bikini|monokini|swimwear|"
    r"lingerie|underwear|bra|panties|thong|g-string|corset|bustier|garter\s+belt|garter\s+straps|"
    r"stockings|thighhighs|thigh\s+highs|pantyhose|fishnets|socks|knee\s+socks|legwarmers|"
    r"boots|shoes|heels|high\s+heels|sandals|sneakers|loafers|slippers|footwear|"
    r"gloves|fingerless\s+gloves|elbow\s+gloves|detached\s+sleeves|sleeves|arm\s+warmers|wristbands|cuffs|"
    r"choker|collar|necktie|bowtie|tie|ribbon|neck\s+ribbon|belt|suspenders|sash|harness|straps|"
    r"hat|cap|beret|beanie|fedora|hood|veil|tiara|crown|headband|hairband|hair\s+ribbon|hair\s+bow|"
    r"glasses|sunglasses|goggles|eyepatch|mask|earrings|necklace|pendant|bracelet|brooch"
    r")\b"
)

_HAIR_COLOR_CONFLICT_RE = re.compile(
    r"(?i)\b(?:(?:dark|light|pale|bright|deep|pastel|platinum|strawberry|jet|snow|ash|navy|mint|golden|honey|"
    r"chestnut|copper|auburn|silver|white|black|blonde|blond|brown|brunette|red|crimson|scarlet|ginger|"
    r"blue|aqua|cyan|teal|pink|purple|violet|lavender|green|emerald|orange|grey|gray|yellow|multicolored|"
    r"two[\s_-]*tone|gradient|split[\s_-]*color)[\s_-]+)+hair\b|\b(?:blonde|blond|brunette|redhead)\b"
)
_HAIR_LENGTH_CONFLICT_RE = re.compile(
    r"(?i)\b(?:absurdly\s+long|very\s+long|waist[\s-]+length|hip[\s-]+length|shoulder[\s-]+length|"
    r"long|medium|short|very\s+short)\s+hair\b"
)
_HAIR_STYLE_CONFLICT_RE = re.compile(
    r"(?i)\b(?:(?:high|low|side|short|long)\s+ponytail|ponytail|(?:low|short|long)\s+twintails?|twintails?|twin\s+tails?|"
    r"(?:twin|french|side|single|long|crown)\s+braids?|braided\s+hair|braids?|"
    r"(?:double|side|single)\s+(?:hair\s+)?bun|hair\s+bun|topknot|chignon|"
    r"(?:hime|bob|pixie|wolf|buzz)\s+cut|drill\s+hair|ringlets|half\s+updo|updo|dreadlocks|mohawk|mullet)\b"
)
_EYE_COLOR_CONFLICT_RE = re.compile(
    r"(?i)\b(?:(?:dark|light|pale|bright|deep|vivid|icy|warm|cool|golden|gold|silver|amber|hazel|brown|"
    r"chestnut|blue|sapphire|azure|cobalt|navy|aqua|cyan|teal|green|emerald|red|crimson|scarlet|ruby|"
    r"purple|violet|amethyst|lavender|pink|rose|yellow|orange|grey|gray|black|white|multicolored|glowing)[\s_-]+)+eyes?\b|"
    r"\bheterochromia\b"
)
_CHEST_CONFLICT_RE = re.compile(
    r"(?i)\b(?:flat\s+chest|(?:small|medium|large|huge|gigantic|enormous)\s+breasts?)\b"
)
_PHYSICAL_OTHER_RE = re.compile(
    r"(?i)\b(?:(?:cat|fox|wolf|dog|rabbit|bunny|elf|animal|pointy|pointed)\s+ears?|"
    r"(?:cat|fox|wolf|demon|dragon|animal)\s+tail|"
    r"(?:demon|angel|bat|feathered|bird)\s+wings?|horns?|halo|"
    r"(?:pale|dark|tan|tanned|olive|fair|ebony|blue|green|red|purple|grey|gray)\s+skin|"
    r"freckles|mole(?:\s+under\s+(?:eye|mouth))?|scar|tattoo|fangs?|bangs|blunt\s+bangs|swept\s+bangs|"
    r"sidelocks|ahoge|hair\s+between\s+eyes|wavy\s+hair|curly\s+hair|straight\s+hair|messy\s+hair|"
    r"thick\s+thighs|wide\s+hips|athletic|muscular|slender|curvy|petite)\b"
)
_NOISE_TRIGGER_EXACT = {
    "1girl", "1boy", "2girls", "2boys", "solo", "solo focus", "female", "male", "woman", "man",
    "girl", "boy", "masterpiece", "best quality", "high quality", "newest", "absurdres", "highres",
    "score_9", "score_8_up", "score_7_up", "looking at viewer", "simple background", "white background",
    "nsfw", "sfw", "nude", "completely nude", "naked", "uncensored", "explicit", "standing", "sitting",
    "portrait", "full body", "upper body", "cowboy shot", "smile", "blush", "open mouth",
    "forehead", "cheek", "cheeks", "chin", "neck", "shoulder", "shoulders", "waist", "hips",
    "bar (place)", "japanese (nationality)", "plain light neutral backdrop", "excluding her head",
}
_DESTRUCTIVE_TRIGGER_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:excluding|without|missing|no|lacking|cropped\s+out|cut\s+off)\s+(?:her|his|their|the|a)?\s*head\b"
    r"|\b(?:headless|decapitated|no\s+head|head\s+excluded|head\s+not\s+shown|head\s+out\s+of\s+frame)\b"
    r"|\b(?:plain\s+(?:light\s+|dark\s+|white\s+|grey\s+|gray\s+)?(?:neutral\s+)?backdrop|(?:light\s+|dark\s+|solid\s+|simple\s+|plain\s+)?neutral\s+backdrop|studio\s+backdrop|plain\s+backdrop|solid\s+backdrop|blank\s+backdrop)\b"
    r"|\b(?:soft\s+even\s+studio[\s-]*style\s+daylight|soft\s+overcast\s+daylight)\b"
    r")"
)
_NON_IDENTITY_PAREN_RE = re.compile(
    r"(?i)\((?:place|location|setting|country|city|region|nationality|ethnicity|origin|demographic)\)"
)


def _read_safetensors_header_safe(file_path: str) -> Dict[str, Any]:
    if not file_path or not os.path.isfile(file_path) or not file_path.lower().endswith(".safetensors"):
        return {}
    try:
        with open(file_path, "rb") as f:
            raw_len = f.read(8)
            if len(raw_len) < 8:
                return {}
            hlen = struct.unpack("<Q", raw_len)[0]
            if hlen <= 0 or hlen > 64 * 1024 * 1024:
                return {}
            parsed = json.loads(f.read(hlen).decode("utf-8", errors="ignore"))
            meta = parsed.get("__metadata__", {}) if isinstance(parsed, dict) else {}
            return meta if isinstance(meta, dict) else {}
    except Exception:
        return {}


def _resolve_lora_root_and_path(rel_path: str) -> Tuple[Optional[str], Optional[str]]:
    norm_rel = _normalize_rel_path(rel_path)
    if not norm_rel or norm_rel == "None" or ".." in norm_rel.split("/"):
        return (None, None)
    roots = _get_folder_roots("loras")
    rel_os = norm_rel.replace("/", os.sep)
    for root in roots:
        cand = os.path.realpath(os.path.join(root, rel_os))
        real_root = os.path.realpath(root)
        try:
            if os.path.commonpath([real_root, cand]) == real_root and os.path.isfile(cand):
                return (real_root, cand)
        except ValueError:
            continue
    if folder_paths is not None:
        for query in (norm_rel, rel_os):
            try:
                p = folder_paths.get_full_path("loras", query)
            except Exception:
                p = None
            if p and os.path.isfile(p):
                real_p = os.path.realpath(p)
                for root in roots:
                    real_root = os.path.realpath(root)
                    try:
                        if os.path.commonpath([real_root, real_p]) == real_root:
                            return (real_root, real_p)
                    except ValueError:
                        continue
                return (os.path.dirname(real_p), real_p)
    return (None, None)


def extract_lora_recommended_strength(
    abs_path: str = "",
    sidecar_data: Optional[Dict[str, Any]] = None,
    safetensors_header: Optional[Dict[str, Any]] = None,
) -> Tuple[float, str]:
    """Resolves LoRA strength from sidecar first, then safetensors header, else 1.0."""
    sc = sidecar_data if isinstance(sidecar_data, dict) else (_load_sidecar_dict_for_asset(abs_path)[0] if abs_path else {})

    def _clamp_w(v: float) -> float:
        return round(max(0.1, min(2.0, float(v))), 2)

    if sc:
        civitai = sc.get("civitai") if isinstance(sc.get("civitai"), dict) else {}
        blocks = [sc, civitai]
        for key in ("usage_tips", "recommended_settings", "defaults"):
            for src in (sc, civitai):
                val = src.get(key)
                if isinstance(val, dict):
                    blocks.append(val)
                elif isinstance(val, str) and val.strip().startswith("{"):
                    try:
                        parsed = json.loads(val)
                        if isinstance(parsed, dict):
                            blocks.append(parsed)
                    except Exception:
                        pass

        for blk in blocks:
            for k in (
                "strength", "recommended_strength", "recommendedWeight",
                "recommended_weight", "lora_strength", "model_weight", "weight", "default_weight",
            ):
                raw_v = blk.get(k)
                if isinstance(raw_v, (int, float)) and 0.05 <= float(raw_v) <= 2.5:
                    return (_clamp_w(float(raw_v)), "sidecar")
                if isinstance(raw_v, str) and raw_v.strip():
                    m_num = re.search(r"([0-2](?:\.\d+)?)(?:\s*(?:[-–—~]|to)\s*([0-2](?:\.\d+)?))?", raw_v)
                    if m_num:
                        lo = float(m_num.group(1))
                        hi = float(m_num.group(2)) if m_num.group(2) else lo
                        if 0.05 <= lo <= 2.5 and 0.05 <= hi <= 2.5:
                            return (_clamp_w((lo + hi) / 2.0), "sidecar")

        model_blk = sc.get("model") if isinstance(sc.get("model"), dict) else {}
        civ_model = civitai.get("model") if isinstance(civitai.get("model"), dict) else {}
        for txt in (
            sc.get("usage_tips"), civitai.get("usage_tips"),
            sc.get("description"), civitai.get("description"),
            model_blk.get("description"), civ_model.get("description"), sc.get("notes"),
        ):
            if not isinstance(txt, str) or not txt.strip():
                continue
            plain = re.sub(r"<[^>]+>", " ", html.unescape(txt))
            m_txt = _LORA_STRENGTH_TEXT_RE.search(plain)
            if m_txt:
                lo = float(m_txt.group(1))
                hi = float(m_txt.group(2)) if m_txt.group(2) else lo
                if 0.05 <= lo <= 2.5 and 0.05 <= hi <= 2.5:
                    return (_clamp_w((lo + hi) / 2.0), "sidecar")
            m_tag = _LORA_STRENGTH_TAG_RE.search(txt)
            if m_tag and 0.05 <= float(m_tag.group(1)) <= 2.5:
                return (_clamp_w(float(m_tag.group(1))), "sidecar")

    hdr = safetensors_header if isinstance(safetensors_header, dict) else (_read_safetensors_header_safe(abs_path) if abs_path else {})
    for k in ("modelspec.recommended_weight", "ss_recommended_weight", "recommended_weight", "strength"):
        raw_v = hdr.get(k)
        if raw_v is not None:
            try:
                fv = float(raw_v)
                if 0.05 <= fv <= 2.5:
                    return (_clamp_w(fv), "safetensors")
            except Exception:
                pass
    return (1.0, "default")


def _clean_single_trigger_token(raw_tok: str) -> str:
    s = _LORA_SYNTAX_RE.sub("", str(raw_tok or ""))
    s = re.sub(r"[\r\n\t]+", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ,;:|")


def classify_and_dedupe_lora_triggers(
    raw_triggers: List[str],
    filename_stem: str = "",
    primary_hint: str = "",
) -> Dict[str, Any]:
    """
    Splits raw LoRA trigger phrases into main character trigger, conflict-free
    physical/hair/eye triggers (first/highest-ranked wins per trait slot), and
    outfit/clothing triggers (kept in SFW mode, stripped in NSFW mode).
    """
    flat_tokens: List[str] = []
    seen_norm = set()

    def _push_raw(val: str) -> None:
        cleaned = _clean_single_trigger_token(val)
        if not cleaned:
            return
        for part in cleaned.split(","):
            tok = _clean_single_trigger_token(part)
            if not tok:
                continue
            norm = re.sub(r"[\s_]+", " ", tok.lower()).strip()
            if not norm or norm in _NOISE_TRIGGER_EXACT or norm in seen_norm:
                continue
            if _DESTRUCTIVE_TRIGGER_RE.search(norm) or _NON_IDENTITY_PAREN_RE.search(tok):
                continue
            seen_norm.add(norm)
            flat_tokens.append(tok)

    if primary_hint:
        _push_raw(primary_hint)
    for item in (raw_triggers or []):
        _push_raw(str(item))

    primary_trigger = ""
    physical_triggers: List[str] = []
    outfit_triggers: List[str] = []
    other_triggers: List[str] = []
    claimed_slots = set()

    def _physical_slot(norm_tok: str) -> Optional[str]:
        if _HAIR_COLOR_CONFLICT_RE.search(norm_tok):
            return "hair_color"
        if _HAIR_LENGTH_CONFLICT_RE.search(norm_tok):
            return "hair_length"
        if _HAIR_STYLE_CONFLICT_RE.search(norm_tok):
            return "hair_style"
        if _EYE_COLOR_CONFLICT_RE.search(norm_tok):
            return "eye_color"
        if _CHEST_CONFLICT_RE.search(norm_tok):
            return "chest"
        if _PHYSICAL_OTHER_RE.search(norm_tok):
            return "physical_other"
        return None

    for tok in flat_tokens:
        norm = re.sub(r"[\s_]+", " ", tok.lower()).strip()
        if _OUTFIT_TOKEN_RE.search(norm):
            outfit_triggers.append(tok)
            continue
        pslot = _physical_slot(norm)
        if pslot is not None:
            if pslot == "physical_other":
                if len(physical_triggers) < 8:
                    physical_triggers.append(tok)
            elif pslot not in claimed_slots:
                claimed_slots.add(pslot)
                physical_triggers.append(tok)
            continue
        if not primary_trigger:
            primary_trigger = tok
        else:
            other_triggers.append(tok)

    if not primary_trigger and filename_stem:
        try:
            from .. import lora_toolbox as _lt
            primary_trigger = str(_lt.derive_fallback_anchor_from_stem(filename_stem) or "").strip()
        except Exception:
            primary_trigger = re.sub(r"[_\-]+", " ", filename_stem).strip()

    base_core: List[str] = []
    if primary_trigger:
        base_core.append(primary_trigger)
    for t in physical_triggers[:6]:
        if t.lower() not in {x.lower() for x in base_core}:
            base_core.append(t)

    deduped_outfits: List[str] = []
    full_outfit_claimed = False
    full_re = re.compile(
        r"(?i)\b(?:uniform|dress|gown|kimono|yukata|qipao|cheongsam|bodysuit|catsuit|leotard|swimsuit|bikini|armor|armour|suit)\b"
    )
    for ot in outfit_triggers:
        if full_re.search(ot):
            if full_outfit_claimed:
                continue
            full_outfit_claimed = True
        deduped_outfits.append(ot)
        if len(deduped_outfits) >= 4:
            break

    nsfw_triggers = list(base_core)
    sfw_triggers = list(base_core)
    for ot in deduped_outfits:
        if ot.lower() not in {x.lower() for x in sfw_triggers}:
            sfw_triggers.append(ot)

    return {
        "primary_trigger": primary_trigger,
        "physical_triggers": physical_triggers[:6],
        "outfit_triggers": deduped_outfits,
        "other_triggers": other_triggers[:4],
        "sfw_triggers": sfw_triggers,
        "nsfw_triggers": nsfw_triggers,
    }


def parse_lora_audition_profile(
    lora_name: str,
    nsfw_enabled: bool = False,
    abs_path_override: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sidecar-first LoRA profile resolver:
      - Reads recommended strength from sidecar -> safetensors header -> 1.0 default
      - Extracts main trigger + conflict-free hair/eye/physical triggers
      - Includes outfit triggers for SFW presets, strips them for NSFW presets
    """
    clean_lora = _normalize_rel_path(lora_name)
    if (not clean_lora or clean_lora == "None") and not abs_path_override:
        return {
            "lora_name": "None", "primary_anchor": "", "primary_trigger": "",
            "triggers": [], "sfw_triggers": [], "nsfw_triggers": [],
            "physical_triggers": [], "outfit_triggers": [],
            "trigger_text": "", "recommended_strength": 1.0, "strength_source": "default",
        }

    abs_path = abs_path_override
    if not abs_path:
        _, abs_path = _resolve_lora_root_and_path(clean_lora)
    filename_stem = os.path.splitext(os.path.basename(abs_path or clean_lora))[0]

    sidecar_data, _ = _load_sidecar_dict_for_asset(abs_path or "")
    header_data = _read_safetensors_header_safe(abs_path or "")
    rec_strength, str_source = extract_lora_recommended_strength(abs_path or "", sidecar_data, header_data)

    raw_triggers: List[str] = []
    primary_hint = ""

    if sidecar_data:
        civ = sidecar_data.get("civitai") if isinstance(sidecar_data.get("civitai"), dict) else {}
        for src in (sidecar_data, civ):
            words = src.get("trainedWords") or src.get("trained_words") or []
            if isinstance(words, str):
                raw_triggers.append(words)
            elif isinstance(words, list):
                for w in words:
                    if isinstance(w, str) and w.strip():
                        raw_triggers.append(w)

    if header_data:
        for k in ("modelspec.trigger_phrase", "trained_words"):
            val = header_data.get(k)
            if isinstance(val, str) and val.strip():
                raw_triggers.append(val)
            elif isinstance(val, list):
                raw_triggers.extend(str(x) for x in val if str(x).strip())
        freq_raw = header_data.get("ss_tag_frequency")
        if freq_raw:
            try:
                parsed_f = json.loads(freq_raw) if isinstance(freq_raw, str) else freq_raw
                if isinstance(parsed_f, dict):
                    counts: Dict[str, int] = {}
                    for bucket in parsed_f.values():
                        if isinstance(bucket, dict):
                            for tk, cnt in bucket.items():
                                counts[str(tk)] = counts.get(str(tk), 0) + int(cnt or 0)
                    for tk, _ in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:16]:
                        raw_triggers.append(tk)
            except Exception:
                pass

    try:
        from .. import lora_toolbox as _lt
        meta = _lt.resolve_local_metadata(clean_lora, compute_hash=False) if clean_lora and clean_lora != "None" else None
        if isinstance(meta, dict):
            primary_hint = str(meta.get("primary_anchor") or "").strip()
            for t in (meta.get("triggers") or meta.get("raw_triggers") or []):
                if str(t or "").strip():
                    raw_triggers.append(str(t))
            for at in ((meta.get("context_buckets") or {}).get("attire") or []):
                if str(at or "").strip():
                    raw_triggers.append(str(at))
    except Exception:
        pass

    classified = classify_and_dedupe_lora_triggers(
        raw_triggers, filename_stem=filename_stem, primary_hint=primary_hint
    )
    active = list(classified["nsfw_triggers"] if bool(nsfw_enabled) else classified["sfw_triggers"])

    return {
        "lora_name": clean_lora or os.path.basename(abs_path or ""),
        "primary_anchor": classified["primary_trigger"],
        "primary_trigger": classified["primary_trigger"],
        "triggers": active,
        "sfw_triggers": classified["sfw_triggers"],
        "nsfw_triggers": classified["nsfw_triggers"],
        "physical_triggers": classified["physical_triggers"],
        "outfit_triggers": classified["outfit_triggers"],
        "trigger_text": ", ".join(active),
        "recommended_strength": rec_strength,
        "strength_source": str_source,
    }


def hydrate_lora_metadata(lora_name: str, nsfw_enabled: bool = False) -> Dict[str, Any]:
    return parse_lora_audition_profile(lora_name, nsfw_enabled=nsfw_enabled)
