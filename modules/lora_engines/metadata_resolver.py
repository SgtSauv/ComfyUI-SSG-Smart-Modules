# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/lora_engines/metadata_resolver.py
# Status: Sidecar/Provenance Metadata Resolution, Directory Authority & Klein Variant Compatibility Engine
# ==========================================================================

import os
import re
import html
import json
import struct
import statistics
import urllib.request
import folder_paths

from ssg_civitai_sidecar import (
    compute_file_sha256 as _shared_compute_file_sha256,
    get_lora_manager_folder_roots,
    get_lora_manager_examples_dirs,
    find_lora_manager_db_record,
    find_local_preview_media,
)

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"


def _lt():
    try:
        from .. import lora_toolbox as _mod
    except ImportError:
        import lora_toolbox as _mod
    return _mod


def reset_lora_metadata_cache() -> int:
    """Clears the in-memory LoRA metadata cache so triggers rebuild cleanly."""
    count = len(_LOCAL_LORA_META_CACHE)
    _LOCAL_LORA_META_CACHE.clear()
    return count

# ==========================================================================
# 4. TIER-1 DIRECTORY AUTHORITY TOKENIZER & TAXONOMY ARBITRATION
# ==========================================================================

def infer_family_from_path_hierarchy(full_path):
    """
    Infers the target LoRA architecture family key directly from path segments,
    matching against the complete image and video registry in ssg_model_matrix.py.
    """
    if not full_path:
        return None

    norm_path = os.path.normpath(full_path).replace("\\", "/")
    dir_path = os.path.dirname(norm_path)
    dir_path_lower = dir_path.lower()
    segments = [seg.strip().lower() for seg in dir_path.split("/") if seg.strip()]

    has_flux3_in_path = any(tok in dir_path_lower for tok in ("flux3", "flux.3", "flux-3", "flux_3"))

    for seg in reversed(segments):
        # ── Video Models (SSOT registry keys) ──
        if "wan" in seg:
            return "wan"
        if "hunyuan_video" in seg or "hunyuanvideo" in seg or ("hunyuan" in seg and "video" in seg):
            return "hunyuan_video"
        if "ltx" in seg or "ltxv" in seg:
            return "ltxv"
        if "cogvideo" in seg:
            return "cogvideox"
        if "mochi" in seg:
            return "mochi"
        if "minimax" in seg or "hailuo" in seg:
            return "minimax_h3"
        if "kandinsky" in seg:
            if "6" in seg:
                return "kandinsky6"
            if "5" in seg:
                return "kandinsky5"
        if "cosmos" in seg:
            return "cosmos"
        if "animatediff" in seg:
            return "animatediff"

        # ── Next-Gen Open-Weight DiTs & Image Models (specific before generic) ──
        if "moss" in seg:
            return "moss_image"
        if "hunyuan_dit" in seg or "hunyuandit" in seg:
            return "hunyuan_dit"
        if "z_image" in seg or "z-image" in seg or "zimage" in seg:
            return "z_image"
        if "qwen_image" in seg or "qwen-image" in seg or "qwen2.1" in seg or "qwen_2.1" in seg:
            return "qwen_image"
        if "ernie" in seg:
            return "ernie_image"
        if "ideogram" in seg:
            return "ideogram4"
        if "newbie" in seg:
            return "newbie_image"
        if "anima" in seg and not any(ex in seg for ex in ("animatediff", "animagine", "animal", "animation")):
            return "anima"
        if "sana" in seg:
            return "sana"
        if "chroma" in seg:
            return "chroma"
        if "krea" in seg:
            return "krea2"
        if "flux3" in seg or "flux.3" in seg or "flux-3" in seg or "flux_3" in seg:
            return "flux3_klein"
        if "flux2" in seg or "flux.2" in seg or "flux-2" in seg or "flux_2" in seg:
            if "klein" in seg or "klein" in dir_path_lower:
                return "flux2_klein"
            return "flux2"
        if "klein" in seg:
            if has_flux3_in_path:
                return "flux3_klein"
            return "flux2_klein"
        if "flux" in seg:
            return "flux"
        if "sd3" in seg or "sd_3" in seg:
            return "sd3"
        if "illustrious" in seg or "noob" in seg:
            return "illustrious"
        if "pony" in seg or "pdxl" in seg or "autism" in seg:
            return "pony"
        if "sdxl" in seg:
            return "sdxl"
        if "lumina" in seg:
            return "lumina2"
        if "pixart" in seg:
            return "pixart"
        if "auraflow" in seg:
            return "auraflow"
        if "kolors" in seg:
            return "kolors"
        if "sd15" in seg or "sd1.5" in seg or "v1-5" in seg or seg == "1.5":
            return "sd15"
        if "sd2" in seg or "sd2.1" in seg:
            return "sd2"

    return None


_KLEIN_4B_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:4b|klein[\s_\-.]*4b|f2k4b|fk4)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_KLEIN_9B_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:9b|klein[\s_\-.]*9b|f2k9b|fk9)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_FLUX3_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:flux[\s_\-.]*3|f3k)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_FLUX2_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:flux[\s_\-.]*2|f2k(?:4b|9b)?|fk(?:4|9))(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_KLEIN_DISTILL_TOKEN_RE = re.compile(
    r"(?:^|[\s_\-./()\[\]])(?:distill(?:ed)?|turbo|fast)(?:$|[\s_\-./()\[\]])",
    re.IGNORECASE,
)
_KLEIN_VARIANT_FAMILIES = frozenset({
    "flux2_klein_4b",
    "flux2_klein_9b",
    "flux3_klein",
    "flux3_klein_distilled",
})


def _build_klein_probe(full_path="", lora_file="", base_model="", civitai_base_model="", stem="") -> str:
    dir_path = os.path.dirname(os.path.normpath(full_path).replace("\\", "/")) if full_path else ""
    rel_dir = os.path.dirname(str(lora_file or "").replace("\\", "/")) if lora_file else ""
    base_name = os.path.splitext(os.path.basename(full_path or lora_file))[0] if (full_path or lora_file) else ""
    clean_stem = str(stem or base_name)
    parts = [dir_path, rel_dir, clean_stem, str(base_model or ""), str(civitai_base_model or "")]
    return " | ".join(p for p in parts if p)


def infer_lora_variant_from_path_and_meta(
    full_path: str = "",
    lora_file: str = "",
    base_model: str = "",
    civitai_base_model: str = "",
    stem: str = "",
) -> str:
    """
    Infers the exact Klein variant key from folder path, filename stem, and
    base-model metadata so Flux.2 Klein 4B, Flux.2 Klein 9B, Flux.3 Klein, and
    Flux.3 Klein Distilled remain strictly separated.
    """
    probe = _build_klein_probe(full_path, lora_file, base_model, civitai_base_model, stem)
    if not probe:
        return ""
    has_flux3 = bool(_FLUX3_TOKEN_RE.search(probe))
    has_flux2 = bool(_FLUX2_TOKEN_RE.search(probe))
    has_klein = "klein" in probe.lower() or has_flux3 or bool(re.search(r"\b(?:f2k(?:4b|9b)?|fk(?:4|9)|f3k)\b", probe, re.IGNORECASE))
    if not has_klein:
        return ""
    has_4b = bool(_KLEIN_4B_TOKEN_RE.search(probe))
    has_9b = bool(_KLEIN_9B_TOKEN_RE.search(probe))
    if has_flux3 and not has_flux2:
        return "flux3_klein_distilled" if _KLEIN_DISTILL_TOKEN_RE.search(probe) else "flux3_klein"
    if has_4b and not has_9b:
        return "flux2_klein_4b"
    if has_9b and not has_4b:
        return "flux2_klein_9b"
    return "flux2_klein"


def check_klein_variant_compatibility(
    target_family_key: str,
    full_path: str = "",
    lora_file: str = "",
    base_model: str = "",
    civitai_base_model: str = "",
    stem: str = "",
    inferred_family: str = "",
):
    """
    Strictly isolates Klein LoRA pools across flux2_klein_4b, flux2_klein_9b,
    flux3_klein, and flux3_klein_distilled using folder path, base-model
    metadata, and filename tokens.
    """
    tfk = str(target_family_key or "").strip().lower()
    if tfk not in _KLEIN_VARIANT_FAMILIES:
        return True, "Not a Klein variant family"
    clean_inferred = str(inferred_family or "").strip().lower()
    probe = _build_klein_probe(full_path, lora_file, base_model, civitai_base_model, stem)
    has_flux3 = bool(_FLUX3_TOKEN_RE.search(probe)) or clean_inferred == "flux3_klein"
    has_flux2 = bool(_FLUX2_TOKEN_RE.search(probe)) or clean_inferred in ("flux2_klein", "flux2")
    has_4b = bool(_KLEIN_4B_TOKEN_RE.search(probe))
    has_9b = bool(_KLEIN_9B_TOKEN_RE.search(probe))

    if tfk == "flux2_klein_4b":
        if has_flux3:
            return False, "klein_variant_mismatch:flux3_in_flux2_4b"
        if has_9b:
            return False, "klein_variant_mismatch:9b_in_4b"
        if not has_4b:
            return False, "klein_variant_unverified:missing_4b_marker"
        return True, "Exact Klein 4B Match"
    if tfk == "flux2_klein_9b":
        if has_flux3:
            return False, "klein_variant_mismatch:flux3_in_flux2_9b"
        if has_4b:
            return False, "klein_variant_mismatch:4b_in_9b"
        if not has_9b:
            return False, "klein_variant_unverified:missing_9b_marker"
        return True, "Exact Klein 9B Match"
    if tfk in ("flux3_klein", "flux3_klein_distilled"):
        if has_flux2 or clean_inferred in ("flux2_klein", "flux2"):
            return False, "klein_variant_mismatch:flux2_in_flux3"
        if has_4b or has_9b:
            return False, "klein_variant_mismatch:flux2_size_in_flux3"
        if not has_flux3:
            return False, "klein_variant_unverified:missing_flux3_marker"
        return True, f"Exact {tfk} Match"
    return True, "Unchecked"


def check_lora_compatibility(lora_family: str, active_target_lora_key: str):
    """
    Verifies if a LoRA's classified base architecture is compatible with
    the actively loaded model family's target_lora_key.
    Returns (is_compatible: bool, message: str)
    """
    if not lora_family or not active_target_lora_key:
        return True, "Unchecked"

    clean_lora = lora_family.lower().strip()
    clean_target = active_target_lora_key.lower().strip()

    if clean_lora == "unknown" or not clean_target:
        return True, "Unchecked"

    # Strict Klein sub-variant isolation when explicit 4B/9B/FLUX.3 keys are passed
    if (clean_lora in _KLEIN_VARIANT_FAMILIES or clean_target in _KLEIN_VARIANT_FAMILIES) and clean_lora != clean_target:
        return False, f"Incompatible Klein variant: LoRA is [{clean_lora}], Active Model requires [{clean_target}]"

    # Exact key match (keeps flux2, flux2_klein, flux3_klein, and flux cleanly distinct)
    if clean_lora == clean_target:
        return True, "Exact Match"

    # Chroma <-> FLUX.1 compatibility (Chroma uses target_lora_key="flux" in ssg_model_matrix)
    if {clean_lora, clean_target} == {"chroma", "flux"}:
        return True, f"Chroma/FLUX Compatible ({clean_lora} on {clean_target})"

    # Cross-XL family grouping compatibility rules:
    if clean_target in ("illustrious", "pony", "sdxl") and clean_lora in ("illustrious", "pony", "sdxl"):
        return True, f"Cross-XL Compatible ({clean_lora} on {clean_target})"

    return False, f"Incompatible: LoRA is [{clean_lora}], Active Model requires [{clean_target}]"

# ==========================================================================
# 5. LOCAL METADATA & DATABASE EXTRACTION UTILITIES
# ==========================================================================

def get_lm_examples_directories():
    return get_lora_manager_examples_dirs(lm_settings=_lt().get_lora_manager_settings())

def get_all_lora_search_roots():
    lm_settings = _lt().get_lora_manager_settings()
    roots = list(get_lora_manager_folder_roots("lora", lm_settings=lm_settings))
    roots.extend(folder_paths.get_folder_paths("loras"))

    unique_roots = []
    seen = set()
    for r in roots:
        norm_r = os.path.normcase(os.path.normpath(r))
        if norm_r not in seen and os.path.exists(r):
            seen.add(norm_r)
            unique_roots.append(r)

    return unique_roots

def find_actual_lora_path(lora_name):
    if not lora_name or lora_name == "None":
        return None

    full_path = folder_paths.get_full_path("loras", lora_name)
    if full_path and os.path.exists(full_path):
        return full_path

    norm_name = lora_name.replace("/", os.sep).replace("\\", os.sep)
    full_path = folder_paths.get_full_path("loras", norm_name)
    if full_path and os.path.exists(full_path):
        return full_path

    base_name = os.path.basename(norm_name)
    full_path = folder_paths.get_full_path("loras", base_name)
    if full_path and os.path.exists(full_path):
        return full_path

    lora_roots = get_all_lora_search_roots()
    target_norm = os.path.normcase(os.path.normpath(norm_name))
    target_file = os.path.normcase(base_name)

    for root in lora_roots:
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                cand_path = os.path.join(dirpath, fn)
                cand_norm = os.path.normcase(os.path.normpath(cand_path))
                if cand_norm.endswith(target_norm) or os.path.normcase(fn) == target_file:
                    return cand_path

    return None

def read_safetensors_header(file_path):
    try:
        with open(file_path, "rb") as f:
            header_bytes = f.read(8)
            if len(header_bytes) < 8:
                return {}
            header_len = struct.unpack("<Q", header_bytes)[0]
            if header_len <= 0 or header_len > 100 * 1024 * 1024:
                return {}
            header_json = f.read(header_len).decode("utf-8", errors="ignore")
            metadata = json.loads(header_json).get("__metadata__", {})
            return metadata if isinstance(metadata, dict) else {}
    except Exception as e:
        print(f"{AW_BLUE}[SSG LoRA Metadata]{AW_RESET} Could not read safetensors header: {e}")
        return {}

def compute_file_sha256(file_path):
    return _shared_compute_file_sha256(file_path)

def extract_high_frequency_dataset_tags(header):
    freq_data = header.get("ss_tag_frequency")
    if not freq_data:
        return []

    parsed_buckets = {}
    if isinstance(freq_data, str):
        try:
            parsed_buckets = json.loads(freq_data)
        except Exception:
            return []
    elif isinstance(freq_data, dict):
        parsed_buckets = freq_data

    aggregated_counts = {}
    for _, tags in parsed_buckets.items():
        if isinstance(tags, dict):
            for tag_name, count in tags.items():
                clean_tag = _lt().strip_raw_lora_syntax(tag_name)
                if clean_tag:
                    try:
                        aggregated_counts[clean_tag] = aggregated_counts.get(clean_tag, 0) + int(count)
                    except Exception:
                        pass

    if not aggregated_counts:
        return []

    sorted_tags = sorted(aggregated_counts.items(), key=lambda x: x[1], reverse=True)
    max_count = sorted_tags[0][1]
    threshold = max_count * 0.20
    qualified = []

    for tag, count in sorted_tags:
        if count >= threshold:
            qualified.append({"tag": tag, "count": count, "is_author": False})

    if len(qualified) < 5:
        qualified = [{"tag": tag, "count": count, "is_author": False} for tag, count in sorted_tags[:16]]

    return qualified

def find_lora_manager_data(lora_filename, full_path=""):
    return find_lora_manager_db_record(lora_filename, file_path=full_path or "", kind="lora")

def extract_generation_metadata_from_dict(meta_dict):
    if not isinstance(meta_dict, dict):
        return None

    prompt = meta_dict.get("prompt") or meta_dict.get("positive") or meta_dict.get("parameters") or ""
    negative = meta_dict.get("negativePrompt") or meta_dict.get("negative") or ""
    seed = meta_dict.get("seed") or meta_dict.get("Seed") or ""
    steps = meta_dict.get("steps") or meta_dict.get("Steps") or ""
    sampler = meta_dict.get("sampler") or meta_dict.get("Sampler") or ""
    cfg = meta_dict.get("cfgScale") or meta_dict.get("cfg") or meta_dict.get("CFG scale") or ""
    model = meta_dict.get("Model") or meta_dict.get("model") or ""

    if not any([prompt, negative, seed, steps, sampler, cfg]):
        return None

    return {
        "prompt": str(prompt).strip(),
        "negative": str(negative).strip(),
        "seed": str(seed),
        "steps": str(steps),
        "sampler": str(sampler),
        "cfg": str(cfg),
        "model": str(model)
    }

LORA_RECOMMENDED_WEIGHT_MIN = 0.35
LORA_RECOMMENDED_WEIGHT_MAX = 1.25

_DESC_TAG_HEADING_RE = re.compile(
    r"(?i)^\s*(?:"
    r"tags?\s+for\b[^:\n]*:?"
    r"|(?:trigger|activation|prompt|recommended|helpful|character|main|default|outfit|costume|appearance)\s*(?:words?|tags?)?\s*:"
    r"|(?:outfit|costume|appearance|look)\s*\d*\s*:"
    r")\s*(.*)$"
)
_DESC_PROSE_NOISE_RE = re.compile(
    r"(?i)\b(?:commission|patreon|ko-?fi|buy\s+me\s+a\s+coffee|discord|twitter|pixiv|instagram|"
    r"follow\s+me|subscribe|leave\s+a\s+(?:like|review|comment)|thank\s+you|thanks\s+for|"
    r"if\s+you\s+like|trained\s+on|made\s+with|buzz|civitai|http://|https://|www\.|"
    r"supports?|switch\s+versions?|recommended\s+for|best\s+used|feel\s+free|check\s+out|"
    r"also\s+try|works?\s+well|for\s+more|click\s+here|my\s+other)\b"
)
_DESC_TRAINING_SPEC_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:rank|alpha|step|steps|epoch|epochs|iter|iters|batch|lr|learning\s+rate|scheduler|optimizer|"
    r"bf16|fp16|fp32|fp8|int8|int4|gguf|quantization|unquantized|quantized|"
    r"full[\s\-]*precision|text\s+encoder|recommended\s+(?:weight|strength)|"
    r"lora|lokr|locon|lycoris|dora|dit|vae|unet|cfg|sampler|clip\s+skip|"
    r"dual[\s\-]*skin|single[\s\-]*skin|outfit\s+decoupling|decoupling|native\s+\d+px|"
    r"moss[\s\-]*image|qwen\d*(?:\.\d+)?|flux\d*(?:\.\d+)?|sdxl|sd1\.?5|pony|illustrious)\b"
    r"|\b\d+(?:\.\d+)?\s*(?:px|gb|mb|kb|steps?)\b"
    r"|\bv\d+\.\d+\b"
    r")"
)
_EXPLICIT_MAIN_TRIGGER_RE = re.compile(
    r"(?i)(?:^|[\n\r.;•·\-–—|]|\s)"
    r"(?:main\s+trigger(?:\s+word)?(?:\s*[:=]\s*|\s+is\s+)"
    r"|primary\s+trigger(?:\s+word)?(?:\s*[:=]\s*|\s+is\s+)"
    r"|trigger\s+words?\s*[:=]\s*"
    r"|activation\s+words?\s*[:=]\s*)"
    r"[\"'\u201c\u201d`]*([A-Za-z0-9][A-Za-z0-9_\-\s]{1,48}?)[\"'\u201c\u201d`]*"
    r"(?=\s*(?:[,/\n\r.;!?|•·()]|\band\b|\bor\b|\bwith\b|\bfor\b|\bat\b|\bin\b|\bon\b|$))",
    re.MULTILINE,
)
_LORA_PROMPT_WEIGHT_RE = re.compile(
    r"<lora:([^:>]+):([+-]?\d+(?:\.\d+)?)(?::([+-]?\d+(?:\.\d+)?))?>",
    re.IGNORECASE,
)
_DESC_WEIGHT_TEXT_RE = re.compile(
    r"(?i)\b(?:recommended\s+)?(?:lora\s+)?(?:weight|strength)\s*[:=\-–—>]\s*(\d+(?:\.\d+)?)(?:\s*(?:[-–—~]|to)\s*(\d+(?:\.\d+)?))?"
)


def _strip_sidecar_html(raw_text: str) -> str:
    if not raw_text or not isinstance(raw_text, str):
        return ""
    s = html.unescape(raw_text)
    s = re.sub(r"(?i)<(?:br\s*/?|/p|/div|/li|/tr|/h[1-6])>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[ \t\r]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def _is_sparse_trained_words(trained_words) -> bool:
    if not trained_words:
        return True
    clean = [str(w or "").strip() for w in trained_words if str(w or "").strip()]
    if len(clean) <= 2:
        return True
    total_tokens = sum(len(w.split()) for w in clean)
    return total_tokens <= 3


def _looks_like_tag_segment(seg: str) -> bool:
    if not seg or len(seg) > 48:
        return False
    if _lt()._is_cjk_prose_or_sentence(seg):
        return False
    low = seg.lower()
    if "http://" in low or "https://" in low or "www." in low or "://" in low:
        return False
    if _lt()._PROSE_TRIGGER_RE.search(seg) or _DESC_PROSE_NOISE_RE.search(seg) or _DESC_TRAINING_SPEC_RE.search(seg):
        return False
    if _lt()._is_quality_filler_tag(low):
        return False
    if any(ch in seg for ch in (". ", "!", "?", ";", "\n", "\r")):
        return False
    if seg.count("(") != seg.count(")") or seg.count("[") != seg.count("]"):
        return False
    if seg.startswith((".", "-", "–", "—", "/")) or seg.endswith((".", "/", ":")):
        return False
    words = [w for w in seg.split() if w]
    if not words or len(words) > 5:
        return False
    if len(seg) >= 34 and len(words) >= 4 and re.search(r"\b(?:is|are|was|were|that|this|with|from|into|your|their|have|will|can|should|suggesting|highlighting)\b", low):
        return False
    return any(ch.isalnum() for ch in seg)


def _extract_explicit_main_trigger(description_html: str) -> str:
    """
    High-confidence (>=98%) narrow matcher for unmistakable inline author trigger
    declarations such as 'Main trigger: foo_bar', 'main trigger is foo_bar',
    'trigger word(s): foo_bar', or 'activation word(s): foo_bar'.
    Returns a clean single tag string or '' if no unmistakable match is found.
    """
    plain = _strip_sidecar_html(description_html)
    if not plain:
        return ""
    for m in _EXPLICIT_MAIN_TRIGGER_RE.finditer(plain):
        cand = _lt().strip_raw_lora_syntax(m.group(1)).strip(" \t\r\n•·*-–—:;\"'`.,")
        if not cand or len(cand) < 2 or len(cand) > 48:
            continue
        if not _looks_like_tag_segment(cand):
            continue
        words = [w for w in cand.split() if w]
        if len(words) > 4:
            continue
        low = cand.lower()
        if low in ("1girl", "1boy", "solo", "none", "n/a", "na", "null", "optional"):
            continue
        if _lt()._is_non_identity_character_tag(cand, low, low in _lt().SET_ATTIRE, low in _lt().SET_SCENE, low in _lt().SET_OPTICS):
            continue
        return cand
    return ""


def _extract_description_bonus_tags(description_html: str, primary_triggers=None) -> list:
    """
    Strips HTML from Civitai model/version descriptions and extracts clean,
    deduplicated comma-separated tag lists (such as lines following 'Tags for ...'
    headings), excluding tags already present in primary_triggers.
    """
    plain = _strip_sidecar_html(description_html)
    if not plain:
        return []

    primary_low = {
        re.sub(r"[\s_]+", " ", str(t or "").strip()).lower()
        for t in (primary_triggers or [])
        if str(t or "").strip()
    }
    extracted = []
    seen_low = set(primary_low)

    def _parse_comma_line(line_text: str, anchored: bool = False) -> bool:
        parts = [_lt().strip_raw_lora_syntax(p).strip(" \t\r\n•·*-–—:;\"'") for p in line_text.split(",")]
        parts = [p for p in parts if p]
        min_parts = 2 if anchored else 3
        if len(parts) < min_parts:
            return False
        valid_parts = [p for p in parts if _looks_like_tag_segment(p)]
        if len(valid_parts) < min_parts or (len(valid_parts) / float(len(parts))) < 0.65:
            return False
        added_any = False
        for tag in valid_parts:
            norm = re.sub(r"[\s_]+", " ", tag).strip().lower()
            if not norm or norm in seen_low:
                continue
            seen_low.add(norm)
            extracted.append(tag)
            added_any = True
        return added_any

    lines = [ln.strip() for ln in plain.splitlines() if ln.strip()]
    expect_tag_line = False
    for line in lines:
        m_head = _DESC_TAG_HEADING_RE.match(line)
        if m_head:
            trailing = (m_head.group(1) or "").strip()
            if trailing and "," in trailing:
                _parse_comma_line(trailing, anchored=True)
                expect_tag_line = False
            else:
                expect_tag_line = True
            continue
        if "," in line and _parse_comma_line(line, anchored=expect_tag_line):
            expect_tag_line = False
            continue
        if expect_tag_line and len(line) > 80:
            expect_tag_line = False

    return extracted


def _clamp_lora_recommended_weight(raw_val: float):
    raw_rounded = round(float(raw_val), 2)
    clamped = round(max(LORA_RECOMMENDED_WEIGHT_MIN, min(LORA_RECOMMENDED_WEIGHT_MAX, raw_rounded)), 2)
    was_clamped = abs(clamped - raw_rounded) > 1e-6
    return clamped, was_clamped


def _normalize_lora_ident(name_str: str) -> str:
    s = str(name_str or "").strip().replace("\\", "/")
    s = os.path.basename(s)
    s = re.sub(r"\.(?:safetensors|ckpt|pt|pth|bin)$", "", s, flags=re.IGNORECASE)
    return re.sub(r"[\s._-]+", "", s).lower()


def _collect_lora_image_weights(images: list, target_idents: set, target_hashes: set, stem_norm: str):
    def _matches(cand_name: str = "", cand_hash: str = "") -> bool:
        ch = str(cand_hash or "").strip().lower()
        if ch and any(th.startswith(ch) or ch.startswith(th) for th in target_hashes if len(th) >= 6):
            return True
        cn = _normalize_lora_ident(cand_name)
        if not cn:
            return False
        if cn in target_idents:
            return True
        return bool(stem_norm and len(stem_norm) >= 4 and (cn in stem_norm or stem_norm in cn))

    res_weights, prompt_weights = [], []
    for img in images:
        if not isinstance(img, dict) or not isinstance(img.get("meta"), dict):
            continue
        meta = img["meta"]
        resources = meta.get("resources")
        if isinstance(resources, list):
            lora_entries = [
                r for r in resources
                if isinstance(r, dict) and str(r.get("type") or "").strip().lower() in ("lora", "lycoris", "locon")
            ]
            matched_r = False
            for r in lora_entries:
                if _matches(r.get("name"), r.get("hash")):
                    try:
                        fw = float(r.get("weight"))
                        if 0.05 <= fw <= 5.0:
                            res_weights.append(fw)
                            matched_r = True
                    except (TypeError, ValueError):
                        pass
            if not matched_r and len(lora_entries) == 1:
                try:
                    fw = float(lora_entries[0].get("weight"))
                    if 0.05 <= fw <= 5.0:
                        res_weights.append(fw)
                except (TypeError, ValueError):
                    pass

        p_txt = str(meta.get("prompt") or "")
        if p_txt and "<lora:" in p_txt.lower():
            matches = list(_LORA_PROMPT_WEIGHT_RE.finditer(p_txt))
            matched_p = False
            for m in matches:
                if _matches(m.group(1)):
                    try:
                        fw = float(m.group(2))
                        if 0.05 <= fw <= 5.0:
                            prompt_weights.append(fw)
                            matched_p = True
                    except (TypeError, ValueError):
                        pass
            if not matched_p and len(matches) == 1:
                try:
                    fw = float(matches[0].group(2))
                    if 0.05 <= fw <= 5.0:
                        prompt_weights.append(fw)
                except (TypeError, ValueError):
                    pass
    return res_weights, prompt_weights


def _extract_creator_recommended_weight(
    info_data: dict,
    filename_stem: str = "",
    model_name: str = "",
    safetensors_header: dict = None,
) -> dict:
    """
    Extracts creator-recommended LoRA weight from sidecar metadata
    (usage_tips -> civitai.images[].meta.resources -> <lora:name:weight> in
    civitai.images[].meta.prompt -> description -> safetensors header)
    and clamps it safely to [LORA_RECOMMENDED_WEIGHT_MIN, LORA_RECOMMENDED_WEIGHT_MAX].
    """
    empty = {"raw": None, "clamped": None, "was_clamped": False, "source": None}
    raw_data = info_data if isinstance(info_data, dict) else {}
    civitai_blk = raw_data.get("civitai") if isinstance(raw_data.get("civitai"), dict) else {}
    model_blk = raw_data.get("model") if isinstance(raw_data.get("model"), dict) else {}
    if not model_blk and isinstance(civitai_blk.get("model"), dict):
        model_blk = civitai_blk.get("model")

    def _finish(raw_w: float, source_name: str) -> dict:
        clamped, was_clamped = _clamp_lora_recommended_weight(raw_w)
        return {"raw": round(float(raw_w), 2), "clamped": clamped, "was_clamped": was_clamped, "source": source_name}

    for src in (raw_data, civitai_blk):
        for tip_key in ("usage_tips", "recommended_settings", "defaults"):
            tip_val = src.get(tip_key)
            tip_dict = tip_val if isinstance(tip_val, dict) else None
            if tip_dict is None and isinstance(tip_val, str) and tip_val.strip().startswith("{"):
                try:
                    parsed = json.loads(tip_val)
                    if isinstance(parsed, dict):
                        tip_dict = parsed
                except Exception:
                    tip_dict = None
            if isinstance(tip_dict, dict):
                for wk in ("strength", "recommended_weight", "recommended_strength", "lora_strength", "model_weight", "weight", "default_weight"):
                    try:
                        fv = float(tip_dict.get(wk))
                        if 0.05 <= fv <= 5.0:
                            return _finish(fv, "usage_tips")
                    except (TypeError, ValueError):
                        pass

    target_idents = {
        nid for nid in (
            _normalize_lora_ident(x)
            for x in (filename_stem, raw_data.get("file_name"), model_name, raw_data.get("model_name"), model_blk.get("name"), civitai_blk.get("name"))
        ) if nid and len(nid) >= 2
    }
    target_hashes = {
        str(h or "").strip().lower()
        for h in (raw_data.get("sha256"), raw_data.get("hash"), raw_data.get("autov3"), civitai_blk.get("sha256"))
        if str(h or "").strip()
    }
    for f_entry in (raw_data.get("files") or civitai_blk.get("files") or []):
        if not isinstance(f_entry, dict):
            continue
        fid = _normalize_lora_ident(f_entry.get("name"))
        if fid and len(fid) >= 2:
            target_idents.add(fid)
        if isinstance(f_entry.get("hashes"), dict):
            for hv in f_entry["hashes"].values():
                if str(hv or "").strip():
                    target_hashes.add(str(hv).strip().lower())

    images = civitai_blk.get("images") or raw_data.get("images") or []
    if isinstance(images, list) and images:
        res_weights, prompt_weights = _collect_lora_image_weights(
            images, target_idents, target_hashes, _normalize_lora_ident(filename_stem)
        )
        if res_weights:
            return _finish(float(statistics.median(res_weights)), "civitai_images_resources")
        if prompt_weights:
            return _finish(float(statistics.median(prompt_weights)), "civitai_images_prompt")

    for desc_blob in (civitai_blk.get("description"), raw_data.get("description"), model_blk.get("description"), raw_data.get("modelDescription"), raw_data.get("notes")):
        if not isinstance(desc_blob, str) or not desc_blob.strip():
            continue
        m_wt = _DESC_WEIGHT_TEXT_RE.search(_strip_sidecar_html(desc_blob))
        if m_wt:
            try:
                lo = float(m_wt.group(1))
                hi = float(m_wt.group(2)) if m_wt.group(2) else lo
                mid = (lo + hi) / 2.0
                if 0.05 <= mid <= 5.0:
                    return _finish(mid, "civitai_description")
            except (TypeError, ValueError):
                pass

    if isinstance(safetensors_header, dict):
        for hk in ("modelspec.recommended_weight", "ss_recommended_weight", "recommended_weight", "strength"):
            if safetensors_header.get(hk) is not None:
                try:
                    fw = float(safetensors_header.get(hk))
                    if 0.05 <= fw <= 5.0:
                        return _finish(fw, "safetensors_header")
                except (TypeError, ValueError):
                    pass

    return empty


_LOCAL_LORA_META_CACHE = {}


def resolve_local_metadata(lora_name, compute_hash: bool = True):
    full_path = find_actual_lora_path(lora_name)
    lm_data = find_lora_manager_data(lora_name, full_path=full_path or "")
    if (not full_path or not os.path.exists(full_path)) and isinstance(lm_data, dict):
        lm_fp = str(lm_data.get("file_path") or "").strip()
        if lm_fp and os.path.isfile(lm_fp):
            full_path = os.path.normpath(lm_fp)
    if not full_path or not os.path.exists(full_path):
        return None

    base_stem, _ = os.path.splitext(full_path)
    filename_stem = os.path.basename(base_stem)

    info_candidates = []
    seen_info = set()
    stem_sources = []
    if isinstance(lm_data, dict):
        lm_fp = str(lm_data.get("file_path") or "").strip()
        if lm_fp:
            stem_sources.append(lm_fp)
    stem_sources.append(full_path)
    for src_fp in stem_sources:
        s_stem = os.path.splitext(src_fp)[0]
        for cand in (
            f"{s_stem}.metadata.json",
            f"{src_fp}.metadata.json",
            f"{s_stem}.civitai.info",
            f"{s_stem}.info",
            f"{s_stem}.json",
        ):
            nc = os.path.normcase(os.path.normpath(os.path.abspath(cand)))
            if nc not in seen_info:
                seen_info.add(nc)
                info_candidates.append(cand)

    norm_path = os.path.normcase(os.path.normpath(os.path.abspath(full_path)))
    try:
        st = os.stat(full_path)
        file_mtime = st.st_mtime
        file_size = st.st_size
    except OSError:
        file_mtime = 0.0
        file_size = 0

    sidecar_mtime = 0.0
    for _cand in info_candidates:
        try:
            if os.path.exists(_cand):
                sidecar_mtime = os.path.getmtime(_cand)
                break
        except OSError:
            pass

    cache_key = (norm_path, file_mtime, file_size, sidecar_mtime, bool(compute_hash))
    cached = _LOCAL_LORA_META_CACHE.get(cache_key)
    if cached is not None:
        out = dict(cached)
        out["name"] = lora_name
        return out

    author_triggers = []
    description_bonus_tags = []
    dataset_tags = []
    carousel_previews = []
    seen_preview_urls = set()
    raw_json_data = {}
    sidecar_found = False
    sidecar_description_blobs = []

    inferred_family = infer_family_from_path_hierarchy(full_path)
    locked_base_model = inferred_family if inferred_family else "Unknown"

    metadata_result = {
        "name": lora_name,
        "display_name": filename_stem,
        "model_name": filename_stem,
        "path": full_path,
        "file_size_bytes": int(file_size or 0),
        "primary_anchor": None,
        "physical_descriptors": {"core": [], "secondary": [], "all": []},
        "stature_tier": "standard",
        "structured_triggers": [],
        "raw_triggers": [],
        "triggers": [],
        "description_tags": [],
        "bonus_triggers": [],
        "recommended_weight": None,
        "creator_weight_raw": None,
        "recommended_weight_clamped": False,
        "recommended_weight_source": None,
        "context_buckets": {"attire": [], "scene": [], "optics": []},
        "provenance": {"gender": "unknown", "cast": None, "is_multi": False},
        "classification": None,
        "base_model": locked_base_model,
        "arch_label": inferred_family or "",
        "description": "",
        "notes": "",
        "hero_preview_url": None,
        "carousel_previews": [],
        "civitai_id": None,
        "civitai_version_id": None,
        "hash": None,
        "tier": "Local Sidecar / Disk",
        "raw_json": None
    }

    category_tokens = set()

    def _ingest_category_signals(val):
        if not val:
            return
        if isinstance(val, str):
            raw_s = val.strip()
            if not raw_s:
                return
            if raw_s.startswith("["):
                try:
                    _ingest_category_signals(json.loads(raw_s))
                    return
                except Exception:
                    pass
            for part in raw_s.split(","):
                clean_p = part.strip().lower()
                if clean_p:
                    category_tokens.add(clean_p)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    for part in item.split(","):
                        clean_p = part.strip().lower()
                        if clean_p:
                            category_tokens.add(clean_p)
                elif isinstance(item, dict):
                    name_v = item.get("name") or item.get("tag")
                    if isinstance(name_v, str) and name_v.strip():
                        category_tokens.add(name_v.strip().lower())

    if lm_data and isinstance(lm_data, dict):
        metadata_result["tier"] = "LoRA Manager + Sidecar"
        lm_model_name = str(lm_data.get("model_name") or "").strip()
        if lm_model_name:
            metadata_result["model_name"] = lm_model_name
            metadata_result["display_name"] = lm_model_name
        _ingest_category_signals(lm_data.get("tags"))
        _ingest_category_signals(lm_data.get("category"))
        _ingest_category_signals(lm_data.get("sub_type"))
        words = lm_data.get("trained_words_list") or lm_data.get("trainedWords") or lm_data.get("trained_words") or []
        if isinstance(words, str):
            try:
                words = json.loads(words)
            except Exception:
                words = [t.strip() for t in words.split(",") if t.strip()]
        if isinstance(words, list):
            for w in words:
                if isinstance(w, str):
                    for part in w.split(","):
                        clean_p = _lt().strip_raw_lora_syntax(part)
                        if clean_p and clean_p not in author_triggers:
                            author_triggers.append(clean_p)
        if not metadata_result["civitai_version_id"]:
            metadata_result["civitai_version_id"] = lm_data.get("civitai_id") or lm_data.get("id") or lm_data.get("version_id")
        if not metadata_result["civitai_id"]:
            metadata_result["civitai_id"] = lm_data.get("civitai_model_id") or lm_data.get("civitai_id") or lm_data.get("modelid")

        lm_base = str(lm_data.get("base_model") or lm_data.get("basemodel") or "").strip()
        if lm_base and metadata_result["base_model"] == "Unknown":
            metadata_result["base_model"] = lm_base
        if lm_base and not metadata_result.get("arch_label"):
            metadata_result["arch_label"] = lm_base

        if not metadata_result["hash"]:
            metadata_result["hash"] = lm_data.get("sha256") or lm_data.get("hash")

        if not metadata_result["description"]:
            lm_notes = str(lm_data.get("notes") or "").strip()
            lm_tips = str(lm_data.get("usage_tips") or "").strip()
            if lm_tips in ("{}", "[]", "null", "None"):
                lm_tips = ""
            metadata_result["description"] = lm_notes or lm_tips
        if not metadata_result.get("notes"):
            lm_user_notes = lm_data.get("notes")
            if isinstance(lm_user_notes, str) and lm_user_notes.strip():
                metadata_result["notes"] = lm_user_notes.strip()[:2000]

        lm_prev_url = str(lm_data.get("preview_url") or "").strip()
        if lm_prev_url.lower().startswith(("http://", "https://")) and lm_prev_url not in seen_preview_urls:
            seen_preview_urls.add(lm_prev_url)
            carousel_previews.append({"url": lm_prev_url, "meta": None})

    for candidate in info_candidates:
        if os.path.exists(candidate):
            try:
                with open(candidate, "r", encoding="utf-8", errors="ignore") as f:
                    info_data = json.load(f)
                    if isinstance(info_data, dict):
                        raw_json_data = info_data
                        sidecar_found = True

                        civitai_block = info_data.get("civitai") if isinstance(info_data.get("civitai"), dict) else {}
                        model_block = info_data.get("model") if isinstance(info_data.get("model"), dict) else {}
                        if not model_block and isinstance(civitai_block.get("model"), dict):
                            model_block = civitai_block.get("model")

                        _ingest_category_signals(info_data.get("tags"))
                        _ingest_category_signals(info_data.get("category"))
                        _ingest_category_signals(info_data.get("sub_type"))
                        _ingest_category_signals(civitai_block.get("tags"))
                        _ingest_category_signals(civitai_block.get("category"))
                        _ingest_category_signals(civitai_block.get("sub_type"))
                        _ingest_category_signals(model_block.get("tags"))
                        _ingest_category_signals(model_block.get("category"))
                        _ingest_category_signals(model_block.get("type"))

                        # Civitai-first: always prioritize civitai.trainedWords as primary/locked default triggers
                        sidecar_words = (
                            civitai_block.get("trainedWords")
                            or civitai_block.get("trained_words")
                            or info_data.get("trainedWords")
                            or info_data.get("trained_words")
                            or []
                        )
                        if isinstance(sidecar_words, str):
                            sidecar_words = [sidecar_words]
                        sidecar_triggers = []
                        for w in sidecar_words:
                            if isinstance(w, str):
                                for part in w.split(","):
                                    clean_p = _lt().strip_raw_lora_syntax(part)
                                    if clean_p and clean_p not in sidecar_triggers:
                                        sidecar_triggers.append(clean_p)
                        if sidecar_triggers:
                            merged_auth = list(sidecar_triggers)
                            seen_a = {t.lower() for t in merged_auth}
                            for existing_t in author_triggers:
                                if existing_t.lower() not in seen_a:
                                    seen_a.add(existing_t.lower())
                                    merged_auth.append(existing_t)
                            author_triggers = merged_auth

                        if metadata_result["base_model"] == "Unknown":
                            b_model = (
                                info_data.get("base_model")
                                or info_data.get("baseModel")
                                or info_data.get("sd_version")
                                or civitai_block.get("baseModel")
                                or civitai_block.get("base_model")
                                or model_block.get("baseModel")
                            )
                            if b_model:
                                metadata_result["base_model"] = b_model

                        c_version = (
                            info_data.get("id")
                            or info_data.get("modelVersionId")
                            or info_data.get("versionId")
                            or civitai_block.get("id")
                            or civitai_block.get("modelVersionId")
                        )

                        c_model = (
                            info_data.get("modelId")
                            or info_data.get("model_id")
                            or info_data.get("civitai_id")
                            or civitai_block.get("modelId")
                            or civitai_block.get("model_id")
                            or model_block.get("id")
                        )

                        file_hash = (
                            info_data.get("sha256")
                            or info_data.get("hash")
                            or info_data.get("modelHash")
                            or civitai_block.get("sha256")
                        )
                        if not file_hash:
                            files = info_data.get("files") or civitai_block.get("files") or []
                            if isinstance(files, list):
                                for f_data in files:
                                    if isinstance(f_data, dict) and isinstance(f_data.get("hashes"), dict):
                                        file_hash = f_data["hashes"].get("SHA256") or f_data["hashes"].get("AutoV2")
                                        if file_hash:
                                            break

                        for d_cand in (
                            model_block.get("description"),
                            info_data.get("modelDescription"),
                            civitai_block.get("description"),
                            info_data.get("description"),
                        ):
                            if isinstance(d_cand, str) and d_cand.strip() and d_cand not in sidecar_description_blobs:
                                sidecar_description_blobs.append(d_cand)

                        desc = sidecar_description_blobs[0] if sidecar_description_blobs else ""
                        sc_notes = info_data.get("notes")
                        if isinstance(sc_notes, str):
                            metadata_result["notes"] = sc_notes.strip()[:2000]

                        if c_version:
                            metadata_result["civitai_version_id"] = c_version
                        if c_model:
                            metadata_result["civitai_id"] = c_model
                        if file_hash:
                            metadata_result["hash"] = file_hash
                        if desc:
                            metadata_result["description"] = desc

                        sidecar_images = civitai_block.get("images") or info_data.get("images") or []
                        if isinstance(sidecar_images, list):
                            for img_item in sidecar_images:
                                if isinstance(img_item, dict):
                                    img_url = img_item.get("url")
                                    if img_url and img_url not in seen_preview_urls:
                                        seen_preview_urls.add(img_url)
                                        gen_meta = extract_generation_metadata_from_dict(img_item.get("meta"))
                                        carousel_previews.append({"url": img_url, "meta": gen_meta})
                        break
            except Exception as e:
                print(f"{AW_BLUE}[SSG LoRA Sidecar Warning]{AW_RESET} Error parsing {candidate}: {e}")

    # Strictly quarantined Civitai description bonus tag extraction:
    # Extracted solely for manual click-to-include in the big LoRA Inspector modal
    # ("Possible Bonus Tags"). Never injected into author_triggers, structured_triggers,
    # or automatic prompt conditioning.
    # Keep metadata_result["description"] untouched for Inspector UI display and
    # numeric recommended-weight extraction.
    if sidecar_description_blobs:
        seen_bonus_low = {t.strip().lower() for t in author_triggers if t and t.strip()}
        for d_blob in sidecar_description_blobs:
            for b_tag in _extract_description_bonus_tags(d_blob, primary_triggers=author_triggers):
                b_clean = str(b_tag or "").strip()
                b_low = re.sub(r"[\s_]+", " ", b_clean).lower()
                if b_clean and b_low not in seen_bonus_low:
                    seen_bonus_low.add(b_low)
                    description_bonus_tags.append(b_clean)

    # Always read .safetensors header (still guarded by _LOCAL_LORA_META_CACHE on mtime/size)
    # so the modal's unfiltered trigger view always includes ss_tag_frequency,
    # modelspec.trigger_phrase, and trained_words even when a Civitai sidecar exists.
    header_trigger_tags = []
    header = read_safetensors_header(full_path)
    if header:
        dataset_tags = extract_high_frequency_dataset_tags(header)

        raw_header_triggers = header.get("modelspec.trigger_phrase") or header.get("trained_words")
        if raw_header_triggers:
            seen_ht = set()
            items_ht = (
                raw_header_triggers.split(",")
                if isinstance(raw_header_triggers, str)
                else (raw_header_triggers if isinstance(raw_header_triggers, list) else [])
            )
            for part in items_ht:
                clean_p = _lt().strip_raw_lora_syntax(str(part))
                if clean_p and clean_p.lower() not in seen_ht:
                    seen_ht.add(clean_p.lower())
                    header_trigger_tags.append(clean_p)
            if not author_triggers:
                for clean_p in header_trigger_tags:
                    if clean_p not in author_triggers:
                        author_triggers.append(clean_p)

        if metadata_result["base_model"] == "Unknown":
            metadata_result["base_model"] = header.get("ss_base_model_version") or header.get("modelspec.architecture") or "Unknown"

        if not metadata_result["hash"] and header.get("ss_hs256"):
            metadata_result["hash"] = header.get("ss_hs256")

    weight_info = _extract_creator_recommended_weight(
        raw_json_data,
        filename_stem=filename_stem,
        model_name=metadata_result.get("model_name", ""),
        safetensors_header=header,
    )
    metadata_result["recommended_weight"] = weight_info["clamped"]
    metadata_result["creator_weight_raw"] = weight_info["raw"]
    metadata_result["recommended_weight_clamped"] = weight_info["was_clamped"]
    metadata_result["recommended_weight_source"] = weight_info["source"]
    metadata_result["description_tags"] = list(description_bonus_tags)
    metadata_result["bonus_triggers"] = list(description_bonus_tags)

    if not metadata_result.get("arch_label") and metadata_result.get("base_model") and metadata_result["base_model"] != "Unknown":
        metadata_result["arch_label"] = metadata_result["base_model"]

    if raw_json_data and metadata_result["model_name"] == filename_stem:
        sc_name = str(raw_json_data.get("model_name") or raw_json_data.get("name") or "").strip()
        if sc_name:
            metadata_result["model_name"] = sc_name
            metadata_result["display_name"] = sc_name

    if compute_hash and not metadata_result["hash"]:
        metadata_result["hash"] = compute_file_sha256(full_path)

    active_hash = str(metadata_result.get("hash") or "").strip()
    local_media_files = find_local_preview_media(
        file_path=full_path,
        lm_record=lm_data if isinstance(lm_data, dict) else None,
        sidecar_raw=raw_json_data if isinstance(raw_json_data, dict) else None,
        file_hash=active_hash,
        lm_settings=_lt().get_lora_manager_settings(),
    )
    local_preview_entries = []
    for fpath in local_media_files:
        media_url = f"/ssg/lora/preview?path={urllib.request.quote(fpath)}"
        if media_url not in seen_preview_urls:
            seen_preview_urls.add(media_url)
            local_preview_entries.append({"url": media_url, "meta": None})
    if local_preview_entries:
        metadata_result["hero_preview_url"] = local_preview_entries[0]["url"]
        carousel_previews = local_preview_entries + carousel_previews

    if not metadata_result["hero_preview_url"] and len(carousel_previews) > 0:
        metadata_result["hero_preview_url"] = carousel_previews[0]["url"]

    metadata_result["carousel_previews"] = carousel_previews

    seen = set()
    raw_candidates = []

    for auth_tag in author_triggers:
        clean = str(auth_tag).strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            raw_candidates.append({"tag": clean, "count": None, "is_author": True, "is_bonus_tag": False, "source": "civitai_trained_words"})

    for ht_tag in header_trigger_tags:
        clean = str(ht_tag).strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            raw_candidates.append({"tag": clean, "count": None, "is_author": False, "is_bonus_tag": False, "source": "safetensors_header"})

    for d_item in dataset_tags:
        clean = str(d_item["tag"]).strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            raw_candidates.append(d_item)

    for bonus_tag in description_bonus_tags:
        clean = str(bonus_tag).strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            raw_candidates.append({"tag": clean, "count": None, "is_author": False, "is_bonus_tag": True, "source": "civitai_description"})

    detected_classification = None
    has_char_category_signal = bool(
        category_tokens.intersection({"character", "characters", "person", "celebrity", "irl", "vtuber", "waifu", "husbando"})
    )
    if has_char_category_signal:
        detected_classification = "Subject/Character"
    elif category_tokens.intersection({"clothing", "costume", "outfit", "attire", "armor", "lingerie", "uniform", "cosplay"}):
        detected_classification = "Attire/Clothing"
    elif category_tokens.intersection({"concept", "poses", "pose", "action", "objects", "background", "lighting", "effect", "effects", "composition", "nsfw"}):
        detected_classification = "Detail/Concept"
    elif category_tokens.intersection({"style", "styles", "artstyle", "art style", "aesthetic", "artist"}):
        detected_classification = "Style/Aesthetic"

    matches_utility_pattern = bool(
        _lt()._UTILITY_CONCEPT_TOKEN_RE.search(filename_stem)
        or any(_lt()._UTILITY_CONCEPT_TOKEN_RE.search(tok) for tok in category_tokens)
    )
    matches_strong_utility = bool(
        _lt()._STRONG_UTILITY_UNLOCKER_RE.search(filename_stem)
        or any(_lt()._STRONG_UTILITY_UNLOCKER_RE.search(tok) for tok in category_tokens)
    )

    raw_tag_list = [str(c.get("tag") or "").strip() for c in raw_candidates if isinstance(c, dict) and str(c.get("tag") or "").strip()]
    raw_only_prov = _lt().extract_provenance_signals(raw_tag_list, "")
    has_author_gender_tag = any(
        re.search(r"\b(?:1girl|1boy)\b", str(t or ""), re.IGNORECASE)
        for t in author_triggers
    )
    has_non_generic_author_trigger = any(
        str(t or "").strip().lower() not in ("1girl", "1boy", "solo", "girl", "boy", "woman", "man", "nsfw", "nude")
        for t in author_triggers
        if str(t or "").strip()
    )
    has_verified_char_provenance = bool(
        has_char_category_signal
        and not matches_strong_utility
        and has_non_generic_author_trigger
        and (raw_only_prov.get("gender") in ("female", "male") or has_author_gender_tag)
    )

    if matches_utility_pattern and (detected_classification != "Subject/Character" or not has_verified_char_provenance):
        detected_classification = "Detail/Concept"

    # Clean description bonus tags (drop prose sentences, CJK paragraphs, and quality filler)
    # and allow valid short tags into bucket classification while keeping bonus tags
    # penalized below explicit trainedWords for primary_anchor selection.
    cleaned_bonus_tags = []
    seen_clean_bonus = set()
    for b_tag in description_bonus_tags:
        b_clean = _lt().strip_raw_lora_syntax(b_tag)
        if not b_clean or _lt()._is_junk_sentence_or_filler_tag(b_clean):
            continue
        b_low = re.sub(r"[\s_]+", " ", b_clean).lower().strip()
        if b_low and b_low not in seen_clean_bonus:
            seen_clean_bonus.add(b_low)
            cleaned_bonus_tags.append(b_clean)
    description_bonus_tags = cleaned_bonus_tags
    metadata_result["description_tags"] = list(description_bonus_tags)
    metadata_result["bonus_triggers"] = list(description_bonus_tags)

    separation_candidates = [
        dict(c) for c in raw_candidates
        if not c.get("is_bonus_tag") and not _lt()._is_junk_sentence_or_filler_tag(_lt().strip_raw_lora_syntax(c.get("tag", "")))
    ]
    filtered_structured, primary_anchor, provenance, context_buckets = _lt().execute_centrifugal_separation(
        separation_candidates, filename_stem=filename_stem, classification=detected_classification
    )

    # >=98% confidence explicit main-trigger clause promotion:
    # Promote an unmistakable inline author declaration ONLY when primary_anchor is
    # missing/empty, is a generic non-identity physical trait, OR fell back from
    # non-identity trainedWords (so a valid trainedWords character anchor is never overwritten).
    if sidecar_description_blobs:
        pa_clean = str(primary_anchor or "").strip()
        pa_low = pa_clean.lower()
        pa_is_non_identity = (not pa_clean) or _lt()._is_non_identity_character_tag(
            pa_clean, pa_low, pa_low in _lt().SET_ATTIRE, pa_low in _lt().SET_SCENE, pa_low in _lt().SET_OPTICS
        )
        author_has_valid_identity = any(
            (t_clean := str(t or "").strip())
            and t_clean.lower() not in ("1girl", "1boy", "solo")
            and not _lt()._is_non_identity_character_tag(
                t_clean, t_clean.lower(), t_clean.lower() in _lt().SET_ATTIRE, t_clean.lower() in _lt().SET_SCENE, t_clean.lower() in _lt().SET_OPTICS
            )
            for t in author_triggers
        )
        pa_is_weak = pa_is_non_identity or (not author_has_valid_identity)
        if pa_is_weak:
            explicit_anchor = ""
            for d_blob in sidecar_description_blobs:
                explicit_anchor = _extract_explicit_main_trigger(d_blob)
                if explicit_anchor:
                    break
            if explicit_anchor:
                primary_anchor = explicit_anchor
                exp_low = explicit_anchor.lower()
                found_in_struct = False
                for it in filtered_structured:
                    if isinstance(it, dict):
                        is_match = str(it.get("tag") or "").strip().lower() == exp_low
                        it["is_primary_anchor"] = is_match
                        if is_match:
                            found_in_struct = True
                if not found_in_struct:
                    filtered_structured.insert(0, {
                        "tag": explicit_anchor,
                        "count": None,
                        "is_author": False,
                        "is_bonus_tag": False,
                        "source": "civitai_description_explicit_anchor",
                        "is_primary_anchor": True,
                        "is_physical_descriptor": False,
                        "physical_tier": None,
                    })
                if exp_low not in seen:
                    seen.add(exp_low)
                    raw_candidates.insert(0, {
                        "tag": explicit_anchor,
                        "count": None,
                        "is_author": False,
                        "is_bonus_tag": False,
                        "source": "civitai_description_explicit_anchor",
                    })

    if (
        detected_classification == "Subject/Character"
        and not matches_utility_pattern
        and provenance.get("gender") == "unknown"
        and (category_tokens or metadata_result.get("description"))
    ):
        sidecar_signals = list(category_tokens)
        desc_txt = str(metadata_result.get("description") or "")
        if desc_txt:
            clean_desc = re.sub(r"<[^>]+>", " ", desc_txt)[:400]
            sidecar_signals.append(clean_desc)
        sidecar_prov = _lt().extract_provenance_signals(sidecar_signals, filename_stem)
        if sidecar_prov.get("gender") in ("female", "male"):
            provenance["gender"] = sidecar_prov["gender"]
            if not provenance.get("cast"):
                provenance["cast"] = sidecar_prov.get("cast")
            subj_tag = "1girl" if sidecar_prov["gender"] == "female" else "1boy"
            if not any(it["tag"].strip().lower() in ("1girl", "1boy") for it in filtered_structured):
                insert_idx = 1 if (filtered_structured and filtered_structured[0].get("is_primary_anchor")) else 0
                filtered_structured.insert(insert_idx, {"tag": subj_tag, "count": None, "is_author": False, "is_primary_anchor": False})

    # User notes priority override: explicit gender terms in sidecar "notes"
    # (e.g. "male", "1boy", "female", "1girl") take priority over missing or
    # ambiguous Civitai model.tags.
    _user_notes_txt = str(metadata_result.get("notes") or "").strip()
    if _user_notes_txt:
        _notes_strong_m = bool(re.search(r"\b(?:1boy|2boys|3boys|4boys)\b", _user_notes_txt, re.IGNORECASE))
        _notes_strong_f = bool(re.search(r"\b(?:1girl|2girls|3girls|4girls)\b", _user_notes_txt, re.IGNORECASE))
        _notes_gender = None
        if _notes_strong_m and not _notes_strong_f:
            _notes_gender = "male"
        elif _notes_strong_f and not _notes_strong_m:
            _notes_gender = "female"
        else:
            _notes_has_m = bool(re.search(r"\b(?:1boy|2boys|3boys|4boys|boy|man|male|guy|gentleman|husbando)\b", _user_notes_txt, re.IGNORECASE))
            _notes_has_f = bool(re.search(r"\b(?:1girl|2girls|3girls|4girls|girl|woman|female|lady|waifu)\b", _user_notes_txt, re.IGNORECASE))
            if _notes_has_m and not _notes_has_f:
                _notes_gender = "male"
            elif _notes_has_f and not _notes_has_m:
                _notes_gender = "female"
        if _notes_gender in ("male", "female"):
            provenance["gender"] = _notes_gender
            provenance["gender_source"] = "user_notes"
            if not provenance.get("is_multi"):
                provenance["cast"] = "solo, 1boy" if _notes_gender == "male" else "solo, 1girl"
            _want_subj = "1boy" if _notes_gender == "male" else "1girl"
            _opp_subj = "1girl" if _notes_gender == "male" else "1boy"
            filtered_structured = [
                it for it in filtered_structured
                if not (
                    isinstance(it, dict)
                    and str(it.get("tag") or "").strip().lower() == _opp_subj
                    and not it.get("is_author")
                )
            ]
            if not any(
                isinstance(it, dict) and str(it.get("tag") or "").strip().lower() == _want_subj
                for it in filtered_structured
            ):
                _ins_idx = 1 if (filtered_structured and filtered_structured[0].get("is_primary_anchor")) else 0
                filtered_structured.insert(_ins_idx, {
                    "tag": _want_subj,
                    "count": None,
                    "is_author": False,
                    "is_primary_anchor": False,
                    "source": "user_notes_override",
                })

    if detected_classification == "Subject/Character" and not matches_utility_pattern and not (isinstance(primary_anchor, str) and primary_anchor.strip()):
        fallback_anchor = _lt().derive_fallback_anchor_from_stem(filename_stem)
        if fallback_anchor:
            primary_anchor = fallback_anchor
            if not any(it["tag"].strip().lower() == fallback_anchor.lower() for it in filtered_structured):
                filtered_structured.insert(0, {"tag": fallback_anchor, "count": None, "is_author": False, "is_primary_anchor": True})
        else:
            primary_anchor = None

    filtered_structured = _lt().deduplicate_hair_eye_traits(filtered_structured)
    if primary_anchor:
        primary_anchor = _lt().strip_raw_lora_syntax(primary_anchor) or None

    # Promote valid short tags from description_bonus_tags alongside core candidates
    # into 3 clean, strictly separated buckets: primary_anchor, physical_triggers,
    # and clothing_triggers / other_triggers (never leaking prose, CJK, filler, or NSFW).
    bucket_result = _lt().classify_trigger_buckets(
        raw_candidates,
        primary_anchor=primary_anchor,
        filename_stem=filename_stem,
        classification=detected_classification,
    )
    if detected_classification == "Subject/Character" and not primary_anchor and bucket_result.get("primary_anchor"):
        primary_anchor = bucket_result["primary_anchor"]
    elif primary_anchor:
        # Never keep a junk/NSFW/attire primary anchor
        if (
            _lt()._is_junk_sentence_or_filler_tag(primary_anchor)
            or _lt()._is_nsfw_or_anatomy_tag(primary_anchor)
            or _lt()._is_attire_or_accessory_tag(primary_anchor)
        ):
            primary_anchor = bucket_result.get("primary_anchor")

    if detected_classification == "Subject/Character":
        persisted_phys = raw_json_data.get("ssg_physical_descriptors") if isinstance(raw_json_data, dict) else None
        if isinstance(persisted_phys, dict):
            physical_descriptors = _lt().extract_character_physical_descriptors(
                filtered_structured,
                primary_anchor=primary_anchor,
                persisted_override=persisted_phys,
            )
            physical_triggers = list(physical_descriptors.get("all") or [])
        else:
            physical_descriptors = bucket_result["physical_descriptors"]
            physical_triggers = list(bucket_result["physical_triggers"])
            # Sync is_physical_descriptor / physical_tier flags on filtered_structured
            _p_core = {t.lower() for t in (physical_descriptors.get("core") or [])}
            _p_sec = {t.lower() for t in (physical_descriptors.get("secondary") or [])}
            for item in filtered_structured:
                if not isinstance(item, dict):
                    continue
                low_i = str(item.get("tag") or "").strip().lower()
                if low_i in _p_core:
                    item["is_physical_descriptor"] = True
                    item["physical_tier"] = "core"
                elif low_i in _p_sec:
                    item["is_physical_descriptor"] = True
                    item["physical_tier"] = "secondary"
                else:
                    item["is_physical_descriptor"] = False
                    item["physical_tier"] = None
        stature_tier = _lt().infer_stature_tier_from_tags(physical_descriptors.get("all", []))
    else:
        for item in filtered_structured:
            if isinstance(item, dict):
                item["is_physical_descriptor"] = False
                item["physical_tier"] = None
        physical_descriptors = {"core": [], "secondary": [], "all": []}
        physical_triggers = list(bucket_result["physical_triggers"])
        stature_tier = "standard"

    clothing_triggers = list(bucket_result["clothing_triggers"])
    other_triggers = list(bucket_result["other_triggers"])
    if isinstance(context_buckets, dict):
        attire_seen = {str(x).strip().lower() for x in (context_buckets.get("attire") or [])}
        for c_tag in clothing_triggers:
            if c_tag.lower() not in attire_seen:
                attire_seen.add(c_tag.lower())
                context_buckets.setdefault("attire", []).append(c_tag)

    raw_triggers_unfiltered = []
    seen_raw_low = set()
    phys_core_set = {str(t).strip().lower() for t in (physical_descriptors.get("core") or [])}
    phys_sec_set = {str(t).strip().lower() for t in (physical_descriptors.get("secondary") or [])}
    primary_anchor_low = str(primary_anchor or "").strip().lower()

    for c in raw_candidates:
        clean_tag = _lt().strip_raw_lora_syntax(c.get("tag", "")) if isinstance(c, dict) else _lt().strip_raw_lora_syntax(c)
        if not clean_tag or _lt()._is_junk_sentence_or_filler_tag(clean_tag):
            continue
        low_tag = clean_tag.lower()
        if low_tag in seen_raw_low:
            continue
        seen_raw_low.add(low_tag)
        is_pa = bool(primary_anchor_low and low_tag == primary_anchor_low)
        phys_tier = (
            "core" if (not is_pa and low_tag in phys_core_set)
            else ("secondary" if (not is_pa and low_tag in phys_sec_set) else None)
        )
        raw_triggers_unfiltered.append({
            "tag": clean_tag,
            "count": c.get("count") if isinstance(c, dict) else None,
            "is_author": bool(c.get("is_author", False)) if isinstance(c, dict) else False,
            "is_bonus_tag": bool(c.get("is_bonus_tag", False)) if isinstance(c, dict) else False,
            "source": (c.get("source") if isinstance(c, dict) else None),
            "is_primary_anchor": is_pa,
            "is_physical_descriptor": bool(phys_tier),
            "physical_tier": phys_tier,
        })

    metadata_result["structured_triggers"] = filtered_structured
    metadata_result["raw_triggers"] = raw_triggers_unfiltered
    metadata_result["primary_anchor"] = primary_anchor
    metadata_result["physical_descriptors"] = physical_descriptors
    metadata_result["physical_triggers"] = physical_triggers
    metadata_result["clothing_triggers"] = clothing_triggers
    metadata_result["other_triggers"] = other_triggers
    metadata_result["stature_tier"] = stature_tier
    metadata_result["triggers"] = _lt().deduplicate_hair_eye_traits([t["tag"] for t in filtered_structured])
    metadata_result["author_triggers"] = [
        t for t in (_lt().strip_raw_lora_syntax(x) for x in author_triggers)
        if t and not _lt()._is_junk_sentence_or_filler_tag(t)
    ]
    metadata_result["category_tags"] = sorted(category_tokens)
    metadata_result["provenance"] = provenance
    metadata_result["context_buckets"] = context_buckets
    metadata_result["classification"] = detected_classification
    metadata_result["raw_json"] = raw_json_data

    try:
        from ssg_mobile_routes import resolve_model_variant_badge as _resolve_variant_badge
    except Exception:
        try:
            from data.core.ssg_mobile_routes import resolve_model_variant_badge as _resolve_variant_badge
        except Exception:
            _resolve_variant_badge = None
    if callable(_resolve_variant_badge):
        metadata_result["variant_badge"] = _resolve_variant_badge(
            infer_family_from_path_hierarchy(full_path or lora_name) or "",
            {
                "name": lora_name,
                "path": full_path or lora_name,
                "base_model": metadata_result.get("base_model"),
                "category_tags": metadata_result.get("category_tags"),
                "triggers": metadata_result.get("triggers"),
                "raw_json": raw_json_data,
            },
        )
    else:
        metadata_result["variant_badge"] = "BASE"

    _LOCAL_LORA_META_CACHE[cache_key] = metadata_result
    return dict(metadata_result)

