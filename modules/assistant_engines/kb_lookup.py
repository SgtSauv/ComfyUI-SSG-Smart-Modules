# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/kb_lookup.py
# Status: Offline, mtime-cached Assistant Knowledge Library (data/assistant_kb/*.json)
#         with heading-chunked fallback search over data/manuals/**/*.md.
# ==========================================================================

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Tuple

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSISTANT_KB_DIR = os.path.join(_REPO_ROOT, "data", "assistant_kb")
MANUALS_DIR = os.path.join(_REPO_ROOT, "data", "manuals")

_MAX_RESULTS = 3
_STRONG_KB_THRESHOLD = 4.0
_MIN_KB_HITS_BEFORE_FALLBACK = 2
_MAX_EXCERPT_CHARS = 900

_STOPWORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "at", "for", "with", "by", "from", "as", "into",
    "and", "or", "but", "not", "no", "if", "then", "than", "that", "this",
    "it", "its", "my", "your", "our", "their", "we", "you", "they", "i",
    "how", "what", "why", "when", "where", "which", "who", "can", "could",
    "should", "would", "do", "does", "did", "use", "using", "used", "get",
    "got", "make", "me", "please", "tell", "about", "there", "here", "any",
    "some", "have", "has", "had", "will", "just", "like", "out", "up", "off",
})

_MODULE_ALIASES: Dict[str, str] = {
    "puppeteer": "puppeteer", "ssgpuppeteer": "puppeteer", "controlnet": "puppeteer",
    "copycat": "copycat", "ssgcopycat": "copycat",
    "hold_my_beer": "hold_my_beer", "hold my beer": "hold_my_beer", "holdmybeer": "hold_my_beer",
    "ssgholdmybeer": "hold_my_beer", "hmb": "hold_my_beer",
    "catfishin": "catfishin", "catfishin'": "catfishin", "catfish": "catfishin",
    "ssgcatfishin": "catfishin", "detailer": "catfishin",
    "lip_service": "lip_service", "lip service": "lip_service", "lipservice": "lip_service",
    "ssglipservice": "lip_service",
    "spit_shine": "spit_shine", "spit shine": "spit_shine", "spitshine": "spit_shine",
    "ssgspitshine": "spit_shine",
    "model_omnibus": "model_omnibus", "model omnibus": "model_omnibus",
    "omnibus": "model_omnibus", "ssgmodelomnibus": "model_omnibus",
    "mug_shot": "mug_shot", "mug shot": "mug_shot", "mugshot": "mug_shot", "ssgmugshot": "mug_shot",
    "money_shot": "money_shot", "money shot": "money_shot", "moneyshot": "money_shot", "ssgmoneyshot": "money_shot",
    "general_suite": "general_suite", "general": "general_suite", "suite": "general_suite",
    "smart suite": "general_suite", "smart_suite": "general_suite",
    "smart_assistant": "smart_assistant", "smart assistant": "smart_assistant", "assistant": "smart_assistant",
    "lora_toolbox": "lora_toolbox", "lora toolbox": "lora_toolbox",
    "choreographer": "choreographer", "build_a_bae": "build_a_bae", "build a bae": "build_a_bae",
    "model_audition": "model_audition", "lora_audition": "lora_audition", "mobile": "mobile",
}

_KB_CACHE: Dict[str, Any] = {"sig": None, "cards": []}
_MANUAL_CACHE: Dict[str, Any] = {"sig": None, "chunks": []}


def _normalize_module_key(raw: str) -> str:
    txt = str(raw or "").strip().lower().replace("-", " ")
    if not txt:
        return ""
    if txt in _MODULE_ALIASES:
        return _MODULE_ALIASES[txt]
    txt_us = re.sub(r"\s+", "_", txt)
    if txt_us in _MODULE_ALIASES:
        return _MODULE_ALIASES[txt_us]
    return _MODULE_ALIASES.get(re.sub(r"[^a-z0-9]+", "", txt), txt_us)


def _tokenize(text: str) -> List[str]:
    low = str(text or "").lower().replace("_", " ").replace("-", " ")
    tokens: List[str] = []
    seen = set()
    for tok in re.findall(r"[a-z0-9]+", low):
        if len(tok) < 2 and tok not in ("a", "b", "c", "d", "e"):
            continue
        if tok in _STOPWORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            tokens.append(tok)
    return tokens


def _raw_tokens_with_joined(query: str) -> Tuple[List[str], List[str]]:
    q_low = str(query or "").lower()
    content = _tokenize(q_low)
    phrases: List[str] = []
    for m in re.findall(r"[a-z0-9]+(?:[_-][a-z0-9]+)+", q_low):
        phrases.extend([m, m.replace("_", " ").replace("-", " "), m.replace("_", "").replace("-", "")])
    return content, list(dict.fromkeys(phrases))


def _scan_dir_signature(base_dir: str, suffix: str) -> Tuple[Tuple[str, int, int], ...]:
    if not os.path.isdir(base_dir):
        return ()
    items: List[Tuple[str, int, int]] = []
    for root, _, files in os.walk(base_dir):
        for fname in sorted(files):
            if not fname.lower().endswith(suffix):
                continue
            fp = os.path.join(root, fname)
            try:
                st = os.stat(fp)
                items.append((fp, int(st.st_mtime_ns), int(st.st_size)))
            except OSError:
                continue
    items.sort()
    return tuple(items)


def _format_card_content(card: Dict[str, Any]) -> str:
    parts: List[str] = []

    def _add_list(label: str, val: Any) -> None:
        if isinstance(val, list) and val:
            items = [str(x).strip() for x in val if str(x).strip()]
            if items:
                parts.append(f"{label}: " + " | ".join(items))
        elif isinstance(val, str) and val.strip():
            parts.append(f"{label}: {val.strip()}")

    _add_list("Symptoms", card.get("symptoms"))
    _add_list("Checks", card.get("checks"))
    rec = card.get("recommended_settings")
    if isinstance(rec, dict) and rec:
        rec_items = [f"{k}={v}" for k, v in rec.items() if str(v).strip()]
        if rec_items:
            parts.append("Recommended: " + "; ".join(rec_items))
    else:
        _add_list("Recommended", rec)
    _add_list("Gotchas", card.get("gotchas"))

    text = "\n".join(parts)
    if len(text) > _MAX_EXCERPT_CHARS:
        text = text[: _MAX_EXCERPT_CHARS - 3].rstrip() + "..."
    return text


def _load_kb_cards(kb_dir: str = ASSISTANT_KB_DIR) -> List[Dict[str, Any]]:
    sig = _scan_dir_signature(kb_dir, ".json")
    if kb_dir == ASSISTANT_KB_DIR and _KB_CACHE["sig"] == sig:
        return _KB_CACHE["cards"]

    cards: List[Dict[str, Any]] = []
    for fp, _, _ in sig:
        try:
            with open(fp, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except Exception:
            continue
        entries = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
        default_mod = os.path.splitext(os.path.basename(fp))[0].lower()
        rel_path = os.path.relpath(fp, _REPO_ROOT).replace("\\", "/") if fp.startswith(_REPO_ROOT) else fp.replace("\\", "/")
        for idx, card in enumerate(entries):
            if not isinstance(card, dict):
                continue
            mod = _normalize_module_key(str(card.get("module") or default_mod))
            title = str(card.get("title") or card.get("id") or f"{mod}_{idx}").strip()
            keywords = [str(k).strip().lower() for k in (card.get("keywords") or []) if str(k).strip()]
            content = _format_card_content(card)
            hay_text = " ".join([str(card.get("id") or ""), mod, title, " ".join(keywords), content]).lower()
            cards.append({
                "source": "assistant_kb",
                "id": str(card.get("id") or f"{mod}_{idx}"),
                "path": rel_path,
                "module": mod,
                "title": title,
                "keywords": keywords,
                "content": content,
                "_hay": hay_text,
                "_hay_compact": re.sub(r"[^a-z0-9]+", "", hay_text),
                "_title_tokens": set(_tokenize(title)),
                "_kw_tokens": set(_tokenize(" ".join(keywords))),
                "_body_tokens": set(_tokenize(content)),
            })

    if kb_dir == ASSISTANT_KB_DIR:
        _KB_CACHE["sig"] = sig
        _KB_CACHE["cards"] = cards
    return cards


def _infer_module_from_manual_path(rel_path: str) -> str:
    norm = rel_path.replace("\\", "/").lower()
    parts = [p for p in norm.split("/") if p]
    if len(parts) >= 2 and parts[-2] != "manuals":
        return _normalize_module_key(parts[-2])
    stem = os.path.splitext(parts[-1])[0] if parts else "general_suite"
    return "general_suite" if stem == "manual" else _normalize_module_key(stem)


def _chunk_markdown(text: str, rel_path: str, module: str) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    heading_stack: List[Tuple[int, str]] = []
    buf: List[str] = []

    def _flush() -> None:
        body = "\n".join(buf).strip()
        buf.clear()
        if not body or len(body) < 25:
            return
        title = " > ".join(h for _, h in heading_stack) if heading_stack else os.path.basename(rel_path)
        compact = re.sub(r"\n{3,}", "\n\n", body)
        if len(compact) > _MAX_EXCERPT_CHARS:
            compact = compact[: _MAX_EXCERPT_CHARS - 3].rstrip() + "..."
        hay_text = f"{module} {title} {compact}".lower()
        chunks.append({
            "source": "manual",
            "id": f"{rel_path}::{title}",
            "path": rel_path,
            "module": module,
            "title": title,
            "content": compact,
            "_hay": hay_text,
            "_hay_compact": re.sub(r"[^a-z0-9]+", "", hay_text),
            "_title_tokens": set(_tokenize(title)),
            "_body_tokens": set(_tokenize(compact)),
        })

    for line in text.splitlines():
        m_h = re.match(r"^(#{1,4})\s+(.+?)\s*$", line)
        if m_h:
            _flush()
            level = len(m_h.group(1))
            htext = m_h.group(2).strip()
            heading_stack = [(lvl, t) for lvl, t in heading_stack if lvl < level]
            heading_stack.append((level, htext))
        else:
            buf.append(line)
    _flush()
    return chunks


def _load_manual_chunks(manuals_dir: str = MANUALS_DIR) -> List[Dict[str, Any]]:
    sig = _scan_dir_signature(manuals_dir, ".md")
    if manuals_dir == MANUALS_DIR and _MANUAL_CACHE["sig"] == sig:
        return _MANUAL_CACHE["chunks"]

    chunks: List[Dict[str, Any]] = []
    for fp, _, _ in sig:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as fh:
                raw = fh.read()
        except Exception:
            continue
        rel_path = os.path.relpath(fp, _REPO_ROOT).replace("\\", "/") if fp.startswith(_REPO_ROOT) else fp.replace("\\", "/")
        chunks.extend(_chunk_markdown(raw, rel_path, _infer_module_from_manual_path(rel_path)))

    if manuals_dir == MANUALS_DIR:
        _MANUAL_CACHE["sig"] = sig
        _MANUAL_CACHE["chunks"] = chunks
    return chunks


def _score_kb_card(
    card: Dict[str, Any],
    q_low: str,
    q_tokens: List[str],
    q_phrases: List[str],
    mod_filter: str,
) -> float:
    score = 0.0
    hay = card["_hay"]
    hay_compact = card["_hay_compact"]
    title_toks = card["_title_tokens"]
    kw_toks = card["_kw_tokens"]
    body_toks = card["_body_tokens"]

    q_compact = re.sub(r"[^a-z0-9]+", "", q_low)
    for kw in card["keywords"]:
        if len(kw) >= 3:
            if " " in kw or "_" in kw or "-" in kw or "+" in kw:
                if kw in q_low:
                    score += 4.5
                else:
                    kw_compact = re.sub(r"[^a-z0-9]+", "", kw)
                    if len(kw_compact) >= 5 and kw_compact in q_compact:
                        score += 3.5
            elif re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", q_low):
                score += 3.0

    for ph in q_phrases:
        if ph in hay or (len(ph) >= 5 and ph in hay_compact):
            score += 2.5

    for tok in q_tokens:
        if tok in title_toks:
            score += 2.0
        if tok in kw_toks:
            score += 1.8
        elif tok in body_toks:
            score += 0.9

    if mod_filter:
        if card["module"] == mod_filter:
            score += 3.5 if (score > 0 or not q_tokens) else 1.5
        elif mod_filter in hay:
            score += 0.5
    return score


def _score_manual_chunk(
    chunk: Dict[str, Any],
    q_low: str,
    q_tokens: List[str],
    q_phrases: List[str],
    mod_filter: str,
) -> float:
    score = 0.0
    hay = chunk["_hay"]
    hay_compact = chunk["_hay_compact"]
    title_toks = chunk["_title_tokens"]
    body_toks = chunk["_body_tokens"]

    for ph in q_phrases:
        if ph in hay or (len(ph) >= 5 and ph in hay_compact):
            score += 3.0

    for tok in q_tokens:
        if tok in title_toks:
            score += 2.4
        elif tok in body_toks:
            score += 1.0

    if q_low and len(q_low) >= 6 and q_low in hay:
        score += 3.5

    if mod_filter and chunk["module"] == mod_filter and score > 0:
        score += 2.0
    return score


def _public_hit(entry: Dict[str, Any], score: float) -> Dict[str, Any]:
    return {
        "source": entry["source"],
        "module": entry["module"],
        "title": entry["title"],
        "content": entry["content"],
        "ref": entry["path"],
        "score": round(float(score), 2),
    }


def lookup_ssg_help(query: str = "", module: str = "") -> Dict[str, Any]:
    """
    Offline help lookup for SSG Smart Assistant.
    Searches mtime-cached `data/assistant_kb/*.json` cards first; if fewer than 2 strong
    matches are found, falls back to heading-chunked keyword search over `data/manuals/**/*.md`.
    Returns top 2-3 compact excerpts sized for 8B/9B local models.
    """
    q_str = str(query or "").strip()
    mod_filter = _normalize_module_key(module)
    if not q_str and not mod_filter:
        return {
            "ok": False,
            "tool": "lookup_ssg_help",
            "query": "",
            "module": "",
            "count": 0,
            "results": [],
            "error": "Provide a troubleshooting query or module name.",
            "actions": [],
        }

    q_low = q_str.lower()
    q_tokens, q_phrases = _raw_tokens_with_joined(q_str)

    if not mod_filter and q_low:
        for alias, canon in _MODULE_ALIASES.items():
            if len(alias) >= 4 and re.search(rf"\b{re.escape(alias)}\b", q_low):
                mod_filter = canon
                break

    kb_cards = _load_kb_cards()
    scored_kb: List[Tuple[float, Dict[str, Any]]] = []
    for card in kb_cards:
        sc = _score_kb_card(card, q_low, q_tokens, q_phrases, mod_filter)
        if sc > 0:
            scored_kb.append((sc, card))
    scored_kb.sort(key=lambda pair: (-pair[0], pair[1]["id"]))

    strong_kb = [(sc, c) for sc, c in scored_kb if sc >= _STRONG_KB_THRESHOLD]
    results: List[Dict[str, Any]] = []
    seen_titles = set()

    for sc, card in strong_kb[:_MAX_RESULTS]:
        results.append(_public_hit(card, sc))
        seen_titles.add((card["source"], card["module"], card["title"]))

    if len(results) < _MIN_KB_HITS_BEFORE_FALLBACK:
        manual_chunks = _load_manual_chunks()
        scored_man: List[Tuple[float, Dict[str, Any]]] = []
        for ch in manual_chunks:
            sc = _score_manual_chunk(ch, q_low, q_tokens, q_phrases, mod_filter)
            if sc >= 2.0:
                scored_man.append((sc, ch))
        scored_man.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
        for sc, ch in scored_man:
            key = (ch["source"], ch["module"], ch["title"])
            if key in seen_titles:
                continue
            results.append(_public_hit(ch, sc))
            seen_titles.add(key)
            if len(results) >= _MAX_RESULTS:
                break

    if not results and scored_kb:
        sc, card = scored_kb[0]
        if sc >= 1.5:
            results.append(_public_hit(card, sc))

    if not results:
        return {
            "ok": False,
            "tool": "lookup_ssg_help",
            "query": q_str,
            "module": mod_filter,
            "count": 0,
            "results": [],
            "summary": f"No SSG KB card or manual section matched '{q_str or mod_filter}'. Admit this gap rather than inventing slider values.",
            "actions": [],
        }

    src_summary = ", ".join(f"{r['source']}:{r['module']}" for r in results)
    return {
        "ok": True,
        "tool": "lookup_ssg_help",
        "query": q_str,
        "module": mod_filter,
        "count": len(results),
        "results": results,
        "summary": f"Found {len(results)} help excerpt(s) ({src_summary}).",
        "actions": [],
    }
