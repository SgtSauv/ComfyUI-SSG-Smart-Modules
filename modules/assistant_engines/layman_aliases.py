# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/layman_aliases.py
# Status: Zero-token mtime-cached layman's-terms alias & STT typo normalizer
#         for Smart Assistant Co-Pilot preprocessing.
# ==========================================================================

from __future__ import annotations

import json
import os
import re
import threading
from typing import Any, Dict, List, Pattern, Tuple

LAYMAN_ALIASES_PATH = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        "data",
        "presets",
        "assistant_layman_aliases.json",
    )
)

_CACHE_LOCK = threading.Lock()
_CACHE_MTIME: float = -1.0
_CACHE_DATA: Dict[str, Any] = {}
_CACHE_COMPILED: Dict[str, Any] = {}


def _compile_alias_rules(data: Dict[str, Any]) -> Dict[str, Any]:
    typo_rules: List[Tuple[Pattern[str], str, str]] = []
    stt_typos = data.get("stt_typos")
    if isinstance(stt_typos, dict):
        # Longer aliases first so multi-word phrases win over substrings.
        pairs: List[Tuple[str, str]] = []
        for canonical, variants in stt_typos.items():
            canon_s = str(canonical or "").strip()
            if not canon_s or not isinstance(variants, list):
                continue
            for v in variants:
                v_s = str(v or "").strip()
                if v_s:
                    pairs.append((v_s, canon_s))
        pairs.sort(key=lambda item: len(item[0]), reverse=True)
        for variant, canonical in pairs:
            pat = re.compile(r"\b" + re.escape(variant) + r"\b", re.IGNORECASE)
            typo_rules.append((pat, canonical, f"{variant}->{canonical}"))

    ctx_rules: List[Tuple[Pattern[str], str, str]] = []
    stt_ctx = data.get("stt_context_typos")
    if isinstance(stt_ctx, list):
        for entry in stt_ctx:
            if not isinstance(entry, dict):
                continue
            raw_pat = str(entry.get("pattern") or "").strip()
            repl = str(entry.get("replacement") or "")
            label = str(entry.get("label") or "").strip() or repl
            if not raw_pat:
                continue
            try:
                ctx_rules.append((re.compile(raw_pat, re.IGNORECASE), repl, label))
            except re.error:
                continue

    hint_rules: List[Tuple[Pattern[str], str]] = []
    raw_hints = data.get("intent_hints")
    if isinstance(raw_hints, dict):
        for hint_label, phrases in raw_hints.items():
            h_s = str(hint_label or "").strip()
            if not h_s or not isinstance(phrases, list):
                continue
            cleaned_phrases = sorted(
                {str(p or "").strip() for p in phrases if str(p or "").strip()},
                key=len,
                reverse=True,
            )
            if not cleaned_phrases:
                continue
            joined = "|".join(re.escape(p) for p in cleaned_phrases)
            hint_rules.append((re.compile(r"(?<!\w)(?:" + joined + r")(?!\w)", re.IGNORECASE), h_s))

    return {
        "typo_rules": typo_rules,
        "ctx_rules": ctx_rules,
        "hint_rules": hint_rules,
    }


def load_layman_aliases(force_reload: bool = False) -> Dict[str, Any]:
    """Load data/presets/assistant_layman_aliases.json with mtime caching."""
    global _CACHE_MTIME, _CACHE_DATA, _CACHE_COMPILED
    path = LAYMAN_ALIASES_PATH
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        with _CACHE_LOCK:
            _CACHE_MTIME = -1.0
            _CACHE_DATA = {}
            _CACHE_COMPILED = {"typo_rules": [], "ctx_rules": [], "hint_rules": []}
        return {}

    with _CACHE_LOCK:
        if not force_reload and _CACHE_MTIME == mtime and _CACHE_DATA:
            return _CACHE_DATA
        try:
            with open(path, "r", encoding="utf-8") as fh:
                parsed = json.load(fh)
            if not isinstance(parsed, dict):
                parsed = {}
        except Exception:
            parsed = {}
        _CACHE_MTIME = mtime
        _CACHE_DATA = parsed
        _CACHE_COMPILED = _compile_alias_rules(parsed)
        return _CACHE_DATA


def normalize_layman_text(text: str) -> Dict[str, Any]:
    """
    Apply lightweight STT typo cleanup and extract compact intent hints
    with zero LLM calls.
    """
    original = str(text or "")
    if not original.strip():
        return {
            "text": original,
            "changed": False,
            "fixes": [],
            "hints": [],
            "hint_suffix": "",
        }

    load_layman_aliases()
    with _CACHE_LOCK:
        compiled = _CACHE_COMPILED

    cleaned = original
    fixes: List[str] = []

    for pat, canonical, label in compiled.get("typo_rules", ()):
        cleaned, count = pat.subn(canonical, cleaned)
        if count > 0:
            fixes.append(label)

    for pat, repl, label in compiled.get("ctx_rules", ()):
        cleaned, count = pat.subn(repl, cleaned)
        if count > 0:
            fixes.append(label)

    hints: List[str] = []
    seen_hints = set()
    for pat, hint_label in compiled.get("hint_rules", ()):
        if hint_label in seen_hints:
            continue
        if pat.search(cleaned):
            seen_hints.add(hint_label)
            hints.append(hint_label)

    hint_suffix = f"[Intent hints: {', '.join(hints)}]" if hints else ""
    return {
        "text": cleaned,
        "changed": cleaned != original,
        "fixes": fixes,
        "hints": hints,
        "hint_suffix": hint_suffix,
    }
