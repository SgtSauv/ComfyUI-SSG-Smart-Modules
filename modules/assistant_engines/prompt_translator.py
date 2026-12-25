# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/prompt_translator.py
# Status: Family-aware prompt translator & idea expander for Smart Assistant.
# ==========================================================================

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Dict, List, Optional

try:
    from ssg_model_matrix import get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import get_model_family_spec
    except ImportError:
        def get_model_family_spec(_key):
            return None

from .assistant_helpers import (
    _BOORU_UNDERSCORE_RE,
    _WEIGHT_PAREN_RE,
    _extract_json_object,
    resolve_model_family_key,
)
from .ollama_client import OllamaCpuClient

if TYPE_CHECKING:
    from ..smart_assistant import SmartAssistantSupervisor

# ==========================================================================
# 3B-2. IDEA & FAMILY-AWARE PROMPT TRANSLATOR
# ==========================================================================

_BOORU_QUALITY_NOISE_RE = re.compile(
    r"\b(?:score_\d+(?:_up)?|source_[a-z0-9_]+|rating_[a-z0-9_]+|masterpiece|best\s+quality|"
    r"high\s+quality|newest|absurdres|highres|very\s+aesthetic|amazing\s+quality)\b",
    re.IGNORECASE,
)
_DIT_PROSE_FAMILIES = frozenset({"flux", "krea", "chroma", "z_image", "qwen", "sd3", "hunyuan", "lumina", "sana", "wan"})
_BOORU_TAG_FAMILIES = frozenset({"illustrious", "illustrious_finetune", "illustrious_pie", "noobai", "pony"})


class PromptTranslator:
    """
    Family-aware prompt translator & idea expander reusing SSG model family taxonomy.
    - Rough idea -> 3 structured prompt variations tailored to active model family.
    - Existing prompt -> rewritten into native syntax while preserving character triggers.
    """

    @staticmethod
    def classify_family_style(family_key: str, dialect: str = "") -> Dict[str, Any]:
        fam = resolve_model_family_key(raw_family=family_key, dialect_hint=dialect)
        spec = get_model_family_spec(fam)
        spec_dial = str(getattr(spec, "prompt_dialect", "") or dialect or "").lower()
        is_pony = "pony" in fam
        is_booru = is_pony or fam in _BOORU_TAG_FAMILIES or any(k in spec_dial for k in ("booru", "danbooru"))
        is_dit = (
            (not is_booru)
            and (
                fam in _DIT_PROSE_FAMILIES
                or any(k in fam for k in ("flux", "krea", "chroma", "z_image", "qwen", "sd3", "hunyuan"))
                or (spec is not None and not getattr(spec, "prompt_weighting_supported", True))
            )
        )
        if is_pony:
            style, quality_prefix = "pony_booru", "score_9, score_8_up, score_7_up"
            neg_default = "score_6, score_5, score_4, worst quality, low quality, blurry, extra limbs, bad anatomy"
        elif is_booru:
            style, quality_prefix = "illustrious_booru", "masterpiece, best quality, absurdres"
            neg_default = "worst quality, low quality, blurry, jpeg artifacts, bad anatomy, extra digits, watermark"
        elif is_dit:
            style, quality_prefix = "dit_prose", ""
            neg_default = ""
        else:
            style, quality_prefix = "sdxl_hybrid", "high resolution, crisp natural detail"
            neg_default = "lowres, blurry, worst quality, deformed hands, extra limbs, watermark"
        return {
            "family_key": fam, "style": style, "is_booru": is_booru, "is_pony": is_pony,
            "is_dit": is_dit, "quality_prefix": quality_prefix, "negative_default": neg_default,
        }

    @staticmethod
    def _extract_preserved_triggers(text: str, extra_triggers: Optional[List[str]] = None) -> List[str]:
        triggers: List[str] = []
        seen = set()

        def _add(tok: str) -> None:
            clean = str(tok or "").strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                triggers.append(clean)

        for t in (extra_triggers or []):
            _add(t)
        for m in re.findall(r"<lora:[^>]+>", str(text or ""), flags=re.IGNORECASE):
            _add(m)
        return triggers

    @classmethod
    def _ensure_triggers_preserved(cls, prompt_text: str, triggers: List[str]) -> str:
        out = str(prompt_text or "").strip()
        if not triggers:
            return out
        missing = [t for t in triggers if t.lower() not in out.lower()]
        return (", ".join(missing) + (", " + out if out else "")).strip(" ,") if missing else out

    @classmethod
    def _rule_translate(cls, text: str, info: Dict[str, Any], triggers: List[str]) -> str:
        raw = str(text or "").strip()
        if not raw:
            return ""
        if info["is_dit"]:
            clean = _BOORU_QUALITY_NOISE_RE.sub("", _WEIGHT_PAREN_RE.sub(r"\1", raw))
            placeholders: Dict[str, str] = {}
            for idx, trig in enumerate(triggers):
                key = f"__SSGTRIG{idx}__"
                placeholders[key] = trig
                clean = re.sub(re.escape(trig), key, clean, flags=re.IGNORECASE)
            clean = _BOORU_UNDERSCORE_RE.sub(lambda m: f"{m.group(1)} {m.group(2).replace('_', ' ')}", clean)
            parts = [p.strip(" ,.") for p in clean.split(",") if p.strip(" ,.")]
            sentence = ", ".join(parts)
            if sentence and not sentence.endswith("."):
                sentence = sentence[0].upper() + sentence[1:] + "."
            for key, trig in placeholders.items():
                sentence = sentence.replace(key, trig)
            return cls._ensure_triggers_preserved(sentence, triggers)

        if info["is_booru"]:
            clean = re.sub(r"[.!?]+", ", ", raw)
            clean = re.sub(r"\b(?:a\s+photo\s+of|an\s+image\s+of|there\s+is|showing|captured\s+with)\b", "", clean, flags=re.IGNORECASE)
            tags = [t.strip(" ,") for t in clean.split(",") if t.strip(" ,")]
            prefix = info["quality_prefix"]
            merged = (
                prefix + (", " + ", ".join(tags) if tags else "")
                if prefix and prefix.split(",")[0].strip().lower() not in raw.lower()
                else ", ".join(tags)
            )
            return cls._ensure_triggers_preserved(merged, triggers)

        return cls._ensure_triggers_preserved(re.sub(r"\s*,\s*,+", ", ", raw).strip(" ,"), triggers)

    @classmethod
    def _rule_idea_variations(cls, idea: str, info: Dict[str, Any], triggers: List[str]) -> List[Dict[str, str]]:
        base = cls._rule_translate(idea, info, triggers)
        if info["is_dit"]:
            core = base.rstrip(".")
            return [
                {"label": "Cinematic", "positive": cls._ensure_triggers_preserved(f"Cinematic medium-wide photograph of {core}, golden hour directional key light with crisp rim highlights, 50mm lens shallow depth of field, grounded natural shadows, rich filmic texture.", triggers), "negative": ""},
                {"label": "Editorial", "positive": cls._ensure_triggers_preserved(f"Clean editorial portrait of {core}, balanced softbox lighting, crisp fabric and skin micro-detail, 85mm prime lens, uncluttered cohesive background.", triggers), "negative": ""},
                {"label": "Stylized", "positive": cls._ensure_triggers_preserved(f"Atmospheric high-contrast scene of {core}, dramatic volumetric light shafts, expressive camera angle, vivid color separation, painterly depth.", triggers), "negative": ""},
            ]
        if info["is_booru"]:
            q = info["quality_prefix"]
            body = re.sub(rf"^{re.escape(q)},?\s*", "", base, flags=re.IGNORECASE).strip(" ,")
            return [
                {"label": "Cinematic", "positive": cls._ensure_triggers_preserved(f"{q}, {body}, cinematic lighting, rim light, depth of field, detailed background, dynamic angle", triggers), "negative": info["negative_default"]},
                {"label": "Editorial", "positive": cls._ensure_triggers_preserved(f"{q}, {body}, studio lighting, sharp focus, upper body, clean composition, intricate details", triggers), "negative": info["negative_default"]},
                {"label": "Stylized", "positive": cls._ensure_triggers_preserved(f"{q}, {body}, dramatic shadows, vibrant colors, atmospheric lighting, expressive pose, highly detailed", triggers), "negative": info["negative_default"]},
            ]
        return [
            {"label": "Cinematic", "positive": cls._ensure_triggers_preserved(f"{base}, cinematic directional lighting, 50mm lens, shallow depth of field, rich detail", triggers), "negative": info["negative_default"]},
            {"label": "Editorial", "positive": cls._ensure_triggers_preserved(f"{base}, clean studio lighting, sharp focus, natural skin texture, balanced framing", triggers), "negative": info["negative_default"]},
            {"label": "Stylized", "positive": cls._ensure_triggers_preserved(f"{base}, dramatic chiaroscuro lighting, dynamic composition, atmospheric color grading", triggers), "negative": info["negative_default"]},
        ]

    @classmethod
    def translate_or_expand(
        cls,
        text: str,
        family_key: str = "",
        dialect: str = "",
        mode: str = "auto",
        preserve_triggers: Optional[List[str]] = None,
        supervisor: Optional["SmartAssistantSupervisor"] = None,
        use_llm: bool = True,
    ) -> Dict[str, Any]:
        raw = str(text or "").strip()
        info = cls.classify_family_style(family_key=family_key, dialect=dialect)
        triggers = cls._extract_preserved_triggers(raw, preserve_triggers)
        if not raw:
            return {"ok": False, "error": "Empty prompt or idea.", "family_key": info["family_key"], "style": info["style"]}

        resolved_mode = str(mode or "auto").strip().lower()
        if resolved_mode == "auto":
            resolved_mode = "idea" if (len(raw.split()) <= 14 and raw.count(",") <= 2 and "<lora:" not in raw.lower()) else "translate"

        if use_llm and supervisor is not None:
            cfg = supervisor.get_config()
            llm = supervisor.resolve_active_llm_params(allow_design_vram=True)
            is_remote = bool(llm.get("is_remote"))
            if not is_remote and llm.get("use_gpu"):
                cutoff, _ = supervisor._enforce_vram_hard_cutoff(context="prompt_translator")
                if cutoff:
                    llm = supervisor.resolve_active_llm_params(allow_design_vram=False, prefer_remote=False)
            trig_note = f"MUST preserve these trigger tokens verbatim: {', '.join(triggers)}." if triggers else ""
            if resolved_mode == "idea":
                sys_msg = (
                    f"You are SSG Prompt Translator for {info['family_key']} ({info['style']}). "
                    f"Expand the rough idea into 3 distinct structured prompt variations (Cinematic, Editorial, Stylized) "
                    f"in native {info['style']} syntax. {trig_note} Return JSON ONLY:\n"
                    '{"variations":[{"label":"Cinematic","positive":"...","negative":"..."}]}'
                )
            else:
                sys_msg = (
                    f"You are SSG Prompt Translator for {info['family_key']} ({info['style']}). "
                    f"Rewrite the prompt into native {info['style']} syntax (Danbooru tags/quality tokens for Illustrious/Pony; "
                    f"natural grounded prose without weights for Flux/Krea/Chroma). {trig_note} Return JSON ONLY:\n"
                    '{"positive":"...","negative":"...","notes":"..."}'
                )
            res = OllamaCpuClient.chat(
                ollama_url=llm.get("ollama_url") or cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=llm["model"],
                messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": raw}],
                ram_sweep=llm["ram_sweep"], timeout=35.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=2048, num_predict=512, response_format="json",
                use_gpu=llm["use_gpu"], keep_alive=llm["keep_alive"],
                is_remote=is_remote,
            )
            if not res.get("ok") and is_remote:
                local_llm = supervisor.resolve_active_llm_params(allow_design_vram=True, prefer_remote=False)
                if local_llm.get("use_gpu"):
                    cutoff, _ = supervisor._enforce_vram_hard_cutoff(context="prompt_translator")
                    if cutoff:
                        local_llm = supervisor.resolve_active_llm_params(allow_design_vram=False, prefer_remote=False)
                res = OllamaCpuClient.chat(
                    ollama_url=local_llm.get("ollama_url") or cfg.get("ollama_url", "http://127.0.0.1:11434"),
                    model_name=local_llm["model"],
                    messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": raw}],
                    ram_sweep=local_llm["ram_sweep"], timeout=35.0,
                    cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                    num_ctx=2048, num_predict=512, response_format="json",
                    use_gpu=local_llm["use_gpu"], keep_alive=local_llm["keep_alive"],
                    is_remote=False,
                )
            parsed = _extract_json_object(res.get("content") or "") if res.get("ok") else None
            if isinstance(parsed, dict):
                if resolved_mode == "idea" and isinstance(parsed.get("variations"), list) and parsed["variations"]:
                    clean_vars = [
                        {
                            "label": str(v.get("label") or f"Variation {idx + 1}"),
                            "positive": cls._ensure_triggers_preserved(str(v["positive"]), triggers),
                            "negative": str(v.get("negative") or info["negative_default"]),
                        }
                        for idx, v in enumerate(parsed["variations"][:3])
                        if isinstance(v, dict) and str(v.get("positive") or "").strip()
                    ]
                    if clean_vars:
                        return {
                            "ok": True, "mode": "idea", "source": "llm", "model": res.get("model"),
                            "family_key": info["family_key"], "style": info["style"],
                            "preserved_triggers": triggers, "variations": clean_vars,
                            "positive": clean_vars[0]["positive"], "negative": clean_vars[0]["negative"],
                        }
                elif resolved_mode == "translate" and str(parsed.get("positive") or "").strip():
                    pos = cls._ensure_triggers_preserved(str(parsed["positive"]), triggers)
                    neg = str(parsed.get("negative") if "negative" in parsed else info["negative_default"])
                    return {
                        "ok": True, "mode": "translate", "source": "llm", "model": res.get("model"),
                        "family_key": info["family_key"], "style": info["style"],
                        "preserved_triggers": triggers, "positive": pos, "negative": neg,
                        "notes": str(parsed.get("notes") or f"Translated for {info['family_key']}"),
                    }

        if resolved_mode == "idea":
            variations = cls._rule_idea_variations(raw, info, triggers)
            return {
                "ok": True, "mode": "idea", "source": "rules", "family_key": info["family_key"],
                "style": info["style"], "preserved_triggers": triggers, "variations": variations,
                "positive": variations[0]["positive"], "negative": variations[0]["negative"],
            }
        translated = cls._rule_translate(raw, info, triggers)
        return {
            "ok": True, "mode": "translate", "source": "rules", "family_key": info["family_key"],
            "style": info["style"], "preserved_triggers": triggers, "positive": translated,
            "negative": info["negative_default"], "notes": f"Rule-translated to {info['style']} ({info['family_key']}).",
        }
