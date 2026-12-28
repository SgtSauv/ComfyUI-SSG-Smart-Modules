#!/usr/bin/env python3
# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: tools/split_build_log.py
# Status: SSG V4 Modular Build Log Splitter, File-First Pending Entry Ingestor & Master Index TOC Updater
# ==========================================================================

"""
SSG V4 Modular Build Log Splitter & Master Indexer
Zero-dependency Python stdlib script with three modes:
  - --migrate          : One-time migration from monolithic SSG_V4_COMPLETE_BUILD_LOG.md
                         into <logs-dir>/_archive_SSG_V4_COMPLETE_BUILD_LOG_backup.md,
                         15 domain logs under <logs-dir>/*.md, and a slim Master Index TOC.
  - --process-pending  : (Default) Ingest <logs-dir>/_pending_entry.md (File-First drop-box),
                         append each block to its routed <logs-dir>/<group>.md, add matching
                         Smart Suite / Smart Modules summary rows to SSG_V4_COMPLETE_BUILD_LOG.md,
                         and delete _pending_entry.md.
  - --rebuild-index    : Rebuild SSG_V4_COMPLETE_BUILD_LOG.md directly from <logs-dir>/*.md,
                         filtering the Master Index to Smart Suite + Smart Modules entries only.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import sys
import time
from typing import Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
DEFAULT_MASTER_LOG = os.path.join(REPO_ROOT, "SSG_V4_COMPLETE_BUILD_LOG.md")
DEFAULT_LOGS_DIR = os.environ.get("SSG_EXTERNAL_LOGS_DIR", "").strip()
BACKUP_FILENAME = "_archive_SSG_V4_COMPLETE_BUILD_LOG_backup.md"
PENDING_FILENAME = "_pending_entry.md"


def _format_logs_link_prefix(logs_dir: str) -> str:
    clean = str(logs_dir or DEFAULT_LOGS_DIR or "").strip().replace("\\", "/").rstrip("/")
    return clean if clean else "external_logs"

INDEX_TABLE_HEADER = "| Timestamp / Date | Module Group | Touched File(s) | 1-Line Summary |"
INDEX_TABLE_SEP = "|---|---|---|---|"

GROUP_ORDER: Tuple[str, ...] = (
    "core_shared",
    "lip_service",
    "lora_toolbox",
    "catfishin",
    "model_omnibus",
    "hold_my_beer",
    "mug_shot",
    "copycat",
    "puppeteer",
    "choreographer",
    "spit_shine",
    "money_shot",
    "big_red_button",
    "web_apps",
    "manuals_docs",
)

GROUP_META: Dict[str, Tuple[str, str]] = {
    "core_shared": (
        "Core Infrastructure, Model Matrix, Bus & Pack 1 Suite",
        "Shared Pack 2 core (`__init__.py`, `ssg_model_matrix.py`, `ssg_prompt_core.py`, `ssg_civitai_sidecar.py`, `ssg_safe_stdio.py`, `ssg_bus.js`, shared UI/engine helpers) and Pack 1 (`ComfyUI-SSG-Smart-Suite`).",
    ),
    "lip_service": (
        "SSG Lip Service (Prompt Studio, Generator, Build-a-Bae & Theme Decks)",
        "Prompt Studio, Regional Engine, Generator Engine, Build-a-Bae Lab, Chip/Deck engines, `audit_themes.py`, and all `data/themes/*` decks.",
    ),
    "lora_toolbox": (
        "SSG LoRA Toolbox",
        "Global/Regional/Detailer LoRA stack backend, classifier, inspector, and deck DOM engines.",
    ),
    "catfishin": (
        "SSG Catfishin'",
        "Face/eye/detailer studio, expression compiler, state/studio engines, and `catfish_*` decks.",
    ),
    "model_omnibus": (
        "SSG Model Omnibus",
        "6-slot universal model/CLIP/VAE/Audio VAE loader, header sniffer, and compatibility gate.",
    ),
    "hold_my_beer": (
        "SSG Hold My Beer",
        "Universal sampler, FlowMatch/5D/NAG, V8 multi-pass, and Hybrid Bulldog engine.",
    ),
    "mug_shot": (
        "SSG Mugshot",
        "Identity/IPAdapter/PuLID/InstantID and 5D video face-reference module.",
    ),
    "copycat": (
        "SSG Copycat",
        "Style/reference transfer, background masking, and copycat routes.",
    ),
    "puppeteer": (
        "SSG Puppeteer",
        "3-column pose/ControlNet studio and pose library.",
    ),
    "choreographer": (
        "SSG Choreographer",
        "Zero-pin video ControlNet preprocessor, smart chunker, and audio slicer.",
    ),
    "spit_shine": (
        "SSG Spit Shine",
        "Tiled upscaler, LUT darkroom, film grain, and color-grading finishing suite.",
    ),
    "money_shot": (
        "SSG Money Shot",
        "Image/video output vault, `.txt` sidecar reports, and metadata sanitization.",
    ),
    "big_red_button": (
        "The Big Red Button",
        "Stealth full-rig Easter-egg orchestrator, Reaper modal, and developer Matrix Sweep mode.",
    ),
    "web_apps": (
        "Web Apps & Companion Servers (`/ssg/mobile`, `/ssg/brb`, `/ssg/studio`, Phone Controls, Computer Browser)",
        "Zero-canvas mobile/desktop web apps, routes, and standalone `SSG_Phone_Controls` / `SSG_Computer_Browser` companions.",
    ),
    "manuals_docs": (
        "Manuals, README & Documentation",
        "`README.md`, master/module `data/manuals/*/manual.md` guides, and `nethub_matrix.md`.",
    ),
}

CORE_SHARED_BASENAMES = {
    "__init__.py",
    "ssg_model_matrix.py",
    "ssg_prompt_core.py",
    "ssg_civitai_sidecar.py",
    "ssg_safe_stdio.py",
    "ssg_bus.js",
    "ssg_modules_client.js",
    "ssg_module_ui.js",
    "ssg_chassis_factory.js",
    "ssg_module_telemetry.js",
    "ssg_tree_explorer.js",
    "ssg_cockpit_bank.js",
    "ssg_token_telemetry_engine.js",
    "split_build_log.py",
}

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def normalize_path(raw_path: str) -> str:
    p = raw_path.strip().strip("`").strip()
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def strip_repo_prefix(norm_path: str) -> str:
    lower = norm_path.lower()
    marker = "comfyui-ssg-smart-modules/"
    idx = lower.find(marker)
    if idx != -1:
        return norm_path[idx + len(marker):]
    return norm_path


EXTERNAL_COMPANION_MARKERS: Tuple[str, ...] = (
    "ssg_phone_controls",
    "ssg_computer_browser",
    "ssg_overseer",
    "ssg_tools",
    "ssg_logs",
    "phone_controls",
    "computer_browser",
    "desktop_session_helper",
    "install_desktop_shortcut",
    "install_cline_cli",
    "lora_culler",
    "ssg_workspace",
    "mission_control.ico",
    "ssg mission control.lnk",
    "overseer_server",
    "overseer.py",
    ".cline/",
    "cline/rules/",
    "cline_log_update_instructions",
)

EXTERNAL_COMPANION_TEXT_MARKERS: Tuple[str, ...] = (
    "ssg_phone_controls",
    "ssg_computer_browser",
    "ssg_overseer",
    "ssg_tools",
    "phone controls",
    "computer browser",
    "lora culler",
    "desktop_session_helper",
    "install_desktop_shortcut",
    "ssg mission control",
)


def is_ssg_pack_file(raw_path: str) -> bool:
    """Return True iff raw_path belongs to ComfyUI-SSG-Smart-Modules or ComfyUI-SSG-Smart-Suite."""
    norm = normalize_path(raw_path)
    lower = norm.lower()
    if not lower:
        return False

    # Explicit Pack 1 or Pack 2 repository paths always belong to the SSG Packs
    if (
        "comfyui-ssg-smart-modules/" in lower
        or lower == "comfyui-ssg-smart-modules"
        or "comfyui-ssg-smart-suite/" in lower
        or lower == "comfyui-ssg-smart-suite"
    ):
        return True

    # Explicit external standalone companion repos / tools / rules
    for marker in EXTERNAL_COMPANION_MARKERS:
        if marker in lower:
            return False

    # Any other absolute path (outside Pack 1 / Pack 2) is external
    if re.match(r"^[a-z]:/", lower) or lower.startswith("/") or lower.startswith("~/"):
        return False

    return True


def is_ssg_pack_entry(files: Sequence[str], title: str = "", body: str = "") -> bool:
    """Return True iff a build log milestone/entry belongs to Smart Suite or Smart Modules."""
    if files:
        return any(is_ssg_pack_file(fp) for fp in files)

    tlow = (title or "").lower()
    for marker in EXTERNAL_COMPANION_TEXT_MARKERS:
        if marker in tlow:
            return False

    blow = (body or "").lower()
    if any(m in blow for m in EXTERNAL_COMPANION_TEXT_MARKERS):
        pack_hints = (
            "comfyui-ssg-smart-modules",
            "comfyui-ssg-smart-suite",
            "/ssg/mobile",
            "/ssg/brb",
            "/ssg/studio",
        )
        if not any(h in blow for h in pack_hints):
            return False

    return True


def route_file_to_group(raw_path: str, section_hint: str = "") -> str:
    """Route a file path to one of the 15 canonical groups or a dynamic future module group."""
    norm = normalize_path(raw_path)
    lower = norm.lower()

    # Standalone companion apps (SSG_Phone_Controls / SSG_Computer_Browser / SSG_Overseer / shortcuts)
    if (
        "ssg_phone_controls" in lower
        or "ssg_computer_browser" in lower
        or "ssg_overseer" in lower
        or "phone_controls" in lower
        or "computer_browser" in lower
        or "overseer_server" in lower
        or "overseer.py" in lower
        or "desktop_session_helper" in lower
        or "install_desktop_shortcut" in lower
        or "install_cline_cli" in lower
        or "mission_control.ico" in lower
        or "ssg mission control.lnk" in lower
    ):
        return "web_apps"

    # Standalone utility tools (SSG_Tools / lora_culler / ssg_workspace)
    if (
        "ssg_tools" in lower
        or "lora_culler" in lower
        or "ssg_workspace" in lower
    ):
        return "core_shared"

    # Pack 1: ComfyUI-SSG-Smart-Suite -> core_shared
    if "comfyui-ssg-smart-suite/" in lower or lower.startswith("comfyui-ssg-smart-suite"):
        return "core_shared"

    # Cline Rules / build log automation
    if "cline/rules/" in lower or lower.endswith("cline_log_update_instructions.md"):
        return "core_shared"

    rel = strip_repo_prefix(norm)
    rlow = rel.lower().lstrip("/")
    base = os.path.basename(rlow)

    # 15. Manuals & Docs
    if (
        rlow == "readme.md"
        or rlow.startswith("data/manuals/")
        or rlow == "nethub_matrix.md"
        or base == "nethub_matrix.md"
    ):
        return "manuals_docs"

    # 14. Web Apps
    if (
        rlow in ("data/core/ssg_mobile_routes.py", "data/core/ssg_studio_routes.py")
        or rlow.startswith("data/web_apps/")
        or rlow.startswith("web/mobile/")
        or rlow == "web/mobile"
        or rlow.startswith("web/studio/")
        or rlow == "web/studio"
        or base.startswith("brb-icon-")
        or base.startswith("mobile-icon-")
    ):
        return "web_apps"

    # 2. Lip Service
    if (
        rlow == "modules/lip_service.py"
        or base == "ssg_lip_service.js"
        or base.startswith("ssg_lip_service_")
        or base in (
            "ssg_chip_engine.js",
            "ssg_regional_engine.js",
            "ssg_generator_engine.js",
            "ssg_build_a_bae.js",
            "audit_themes.py",
        )
        or base.startswith("ssg_deck_")
        or base.startswith("ssg_bae_")
        or rlow.startswith("data/themes/")
        or rlow.startswith("decks/lip_service")
        or (rlow.startswith("data/decks/") and not base.startswith("catfish_"))
    ):
        return "lip_service"

    # 3. LoRA Toolbox
    if (
        rlow == "modules/lora_toolbox.py"
        or base == "ssg_lora_toolbox.js"
        or base.startswith("ssg_lora_")
    ):
        return "lora_toolbox"

    # 4. Catfishin'
    if (
        rlow == "modules/catfishin.py"
        or base == "ssg_catfishin.js"
        or base.startswith("ssg_catfishin_")
        or rlow.startswith("data/decks/catfish_")
        or rlow.startswith("decks/catfishin")
    ):
        return "catfishin"

    # 5. Model Omnibus
    if rlow == "modules/model_omnibus.py" or base == "ssg_model_omnibus.js":
        return "model_omnibus"

    # 6. Hold My Beer
    if rlow == "modules/hold_my_beer.py" or base == "ssg_hold_my_beer.js":
        return "hold_my_beer"

    # 7. Mugshot
    if rlow == "modules/mug_shot.py" or base == "ssg_mug_shot.js":
        return "mug_shot"

    # 8. Copycat
    if (
        rlow == "modules/copycat.py"
        or base == "ssg_copycat.js"
        or rlow == "data/core/ssg_copycat_routes.py"
    ):
        return "copycat"

    # 9. Puppeteer
    if rlow == "modules/puppeteer.py" or base == "ssg_puppeteer.js":
        return "puppeteer"

    # 10. Choreographer
    if rlow == "modules/choreographer.py" or base == "ssg_choreographer.js":
        return "choreographer"

    # 11. Spit Shine
    if rlow == "modules/spit_shine.py" or base == "ssg_spit_shine.js":
        return "spit_shine"

    # 12. Money Shot
    if rlow == "modules/money_shot.py" or base == "ssg_money_shot.js":
        return "money_shot"

    # 13. Big Red Button
    if rlow == "modules/big_red_button.py" or base == "ssg_big_red_button.js":
        return "big_red_button"

    # 1. Core Shared
    if (
        rlow in ("__init__.py", "data/core/__init__.py", "tools/split_build_log.py")
        or base in CORE_SHARED_BASENAMES
    ):
        return "core_shared"

    # Future unrecognized module auto-routing: modules/<name>.py or web/js/ssg_<name>.js
    mod_py = re.match(r"^modules/([a-z0-9_]+)\.py$", rlow)
    if mod_py:
        return mod_py.group(1)

    mod_js = re.match(r"^web/js/ssg_([a-z0-9_]+)\.js$", rlow)
    if mod_js:
        return mod_js.group(1)

    # Theme JSON filenames referenced bare in historical entries (e.g. alpine.json)
    if rlow.endswith(".json") and section_hint == "lip_service":
        return "lip_service"

    if section_hint:
        return section_hint

    return "core_shared"


def group_title_and_desc(group_id: str) -> Tuple[str, str]:
    if group_id in GROUP_META:
        return GROUP_META[group_id]
    pretty = group_id.replace("_", " ").title()
    return (
        f"SSG {pretty}",
        f"Auto-routed module build log for `{group_id}`.",
    )


def format_group_header(group_id: str) -> str:
    title, desc = group_title_and_desc(group_id)
    master_link = normalize_path(DEFAULT_MASTER_LOG)
    return (
        f"# SSG V4 Build Log — {title}\n\n"
        f"> **Module Group:** `{group_id}`  \n"
        f"> **Scope:** {desc}  \n"
        f"> **Master Index:** [`SSG_V4_COMPLETE_BUILD_LOG.md`]({master_link})\n\n"
        f"---\n"
    )



def parse_date_sort_key(date_str: str, fallback_order: int = 0) -> Tuple[int, int, int, int, int, int]:
    """Return a sortable (year, month, day, hour, minute, fallback_order) tuple."""
    s = date_str.strip()
    iso = re.search(r"(\d{4})-(\d{2})-(\d{2})(?:\s+(\d{2}):(\d{2}))?", s)
    if iso:
        return (
            int(iso.group(1)),
            int(iso.group(2)),
            int(iso.group(3)),
            int(iso.group(4) or 0),
            int(iso.group(5) or 0),
            fallback_order,
        )
    m = re.search(
        r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
        r"(\d{1,2})(?:\s*[–\-]\s*(\d{1,2}))?(?:.*?\b(20\d{2}))?",
        s,
        flags=re.IGNORECASE,
    )
    if m:
        month = MONTH_MAP[m.group(1).lower()]
        day = int(m.group(3) or m.group(2))
        year = int(m.group(4) or 2026)
        return (year, month, day, 0, 0, fallback_order)
    return (2026, 1, 1, 0, 0, fallback_order)


def compact_date_label(date_str: str) -> str:
    """Shorten a verbose **Date:** line for the Master Index table."""
    clean = re.sub(r"\s*\*\(.*?\)\*\s*", "", date_str).strip()
    clean = re.sub(r"\s+", " ", clean)
    single = re.match(
        r"^(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
        r"(\d{1,2}),\s*(20\d{2})$",
        clean,
        flags=re.IGNORECASE,
    )
    if single:
        mm = MONTH_MAP[single.group(1).lower()]
        dd = int(single.group(2))
        yy = int(single.group(3))
        return f"{yy:04d}-{mm:02d}-{dd:02d}"
    return clean


def section_heading_to_hint(heading: str) -> str:
    low = heading.lower()
    if "part 1" in low or "smart-suite" in low or "model matrix" in low or "core prompt" in low:
        return "core_shared"
    if "model omnibus" in low:
        return "model_omnibus"
    if "lora toolbox" in low:
        return "lora_toolbox"
    if "lip service" in low:
        return "lip_service"
    if "copycat" in low:
        return "copycat"
    if "puppeteer" in low:
        return "puppeteer"
    if "hold my beer" in low:
        return "hold_my_beer"
    if "mugshot" in low or "mug shot" in low:
        return "mug_shot"
    if "catfishin" in low:
        return "catfishin"
    if "spit shine" in low:
        return "spit_shine"
    if "money shot" in low:
        return "money_shot"
    if "manuals" in low or "mini-docs" in low:
        return "manuals_docs"
    if "big red button" in low:
        return "big_red_button"
    if "mobile" in low or "studio" in low or "phone controls" in low:
        return "web_apps"
    if "choreographer" in low:
        return "choreographer"
    return "core_shared"


def extract_files_from_block(block_text: str) -> List[str]:
    """Extract file paths from a **Files Touched:** bullet section, ignoring italic commentary."""
    m = re.search(r"\*\*Files Touched:\*\*(.*)", block_text, flags=re.S)
    if not m:
        return []
    files: List[str] = []
    for raw_line in m.group(1).splitlines():
        line = raw_line.strip()
        if not line.startswith("- "):
            if line.startswith("---"):
                break
            continue
        cleaned = re.sub(r"\*\([^)]*\)\*", "", line)
        found = re.findall(r"`([^`]+)`", cleaned)
        for item in found:
            token = item.strip()
            if not token:
                continue
            if "/" in token or "\\" in token or "." in token:
                if token not in files:
                    files.append(token)
    return files


def extract_glossary(full_text: str) -> str:
    m = re.search(
        r"(## Plain-English Quick Glossary.*?)(?=\n---\s*\n+# Part 1|\n# Part 1|\Z)",
        full_text,
        flags=re.S,
    )
    if m:
        return m.group(1).strip()
    return ""


def parse_legacy_build_log(full_text: str) -> List[Dict[str, object]]:
    """Parse all ### milestone entries from the monolithic SSG_V4_COMPLETE_BUILD_LOG.md."""
    lines = full_text.splitlines()
    entries: List[Dict[str, object]] = []
    current_section = "Part 1"
    i = 0
    order = 0

    while i < len(lines):
        line = lines[i]
        if line.startswith("# Part 1") or line.startswith("# Part 2"):
            current_section = line.lstrip("# ").strip()
            i += 1
            continue
        if line.startswith("## "):
            current_section = line.lstrip("# ").strip()
            i += 1
            continue
        if line.startswith("### "):
            raw_title = line[4:].strip()
            clean_title = re.sub(r"^\d+(?:\.\d+)?\.?\s+", "", raw_title).strip()
            block_lines = [line]
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if (
                    nxt.startswith("### ")
                    or nxt.startswith("## ")
                    or nxt.startswith("# Part ")
                ):
                    break
                block_lines.append(nxt)
                i += 1

            while block_lines and block_lines[-1].strip() in ("", "---"):
                block_lines.pop()

            block_text = "\n".join(block_lines)
            date_m = re.search(r"\*\*Date:\*\*\s*(.+)", block_text)
            date_raw = date_m.group(1).strip() if date_m else "2026"
            files = extract_files_from_block(block_text)
            hint = section_heading_to_hint(current_section)

            groups: List[str] = []
            for fp in files:
                g = route_file_to_group(fp, section_hint=hint)
                if g not in groups:
                    groups.append(g)
            if not groups:
                groups = [hint]

            order += 1
            entries.append(
                {
                    "order": order,
                    "title": clean_title,
                    "raw_title": raw_title,
                    "section": current_section,
                    "section_hint": hint,
                    "date_raw": date_raw,
                    "date_label": compact_date_label(date_raw),
                    "sort_key": parse_date_sort_key(date_raw, order),
                    "files": files,
                    "groups": groups,
                    "body": "\n".join(block_lines[1:]).strip(),
                }
            )
            continue
        i += 1

    return entries


def sanitize_table_cell(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("|", "\\|")).strip()


def format_files_cell(files: Sequence[str], max_show: int = 3) -> str:
    if not files:
        return "—"
    shown = [f"`{strip_repo_prefix(normalize_path(f))}`" for f in files[:max_show]]
    extra = len(files) - max_show
    if extra > 0:
        shown.append(f"+{extra} more")
    return sanitize_table_cell(", ".join(shown))


def atomic_write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp_path = f"{path}.tmp.{os.getpid()}"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    max_attempts = 6
    try:
        for attempt in range(max_attempts):
            try:
                os.replace(tmp_path, path)
                return
            except OSError as exc:
                winerror = getattr(exc, "winerror", None)
                is_transient = isinstance(exc, PermissionError) or winerror in (5, 32)
                if not is_transient or attempt == max_attempts - 1:
                    raise
                time.sleep(0.15 * (attempt + 1))
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def build_master_index_markdown(
    glossary: str,
    group_counts: Dict[str, int],
    index_rows: Sequence[str],
    all_groups: Sequence[str],
    now_str: str,
    logs_dir: str = "",
) -> str:
    link_prefix = _format_logs_link_prefix(logs_dir)
    logs_label = str(logs_dir or DEFAULT_LOGS_DIR or "SSG_EXTERNAL_LOGS_DIR").strip() or "SSG_EXTERNAL_LOGS_DIR"
    parts: List[str] = [
        "# SSG V4 Complete Build Log — Master Index",
        "",
        f"**Last Updated:** {now_str}  ",
        f"**Scope:** `ComfyUI-SSG-Smart-Suite` (Pack 1) & `ComfyUI-SSG-Smart-Modules` (Pack 2)  ",
        f"**Architecture:** External Modular Build Logs (`{logs_label}/*.md`) + Automated Drop-Box (`{logs_label}/{PENDING_FILENAME}` via `tools/split_build_log.py`)  ",
        f"**Legacy Monolithic Archive:** [`{link_prefix}/{BACKUP_FILENAME}`]({link_prefix}/{BACKUP_FILENAME})",
        "",
        f"> **How This Index Works:** Detailed engineering entries live in domain-specific files under external log store [`{logs_label}`]({link_prefix}/). New Cline briefs write a compact file-first drop-box entry to `{logs_label}/{PENDING_FILENAME}`, and `tools/split_build_log.py` automatically routes each block into its matching `{logs_label}/<group>.md` file. This Master Index tracks `ComfyUI-SSG-Smart-Suite` and `ComfyUI-SSG-Smart-Modules` milestones only (external standalone companion tools continue logging full history inside `{logs_label}/*.md`).",
        "",
        "---",
        "",
    ]

    if glossary:
        parts.extend([glossary, "", "---", ""])

    parts.extend(
        [
            f"## Modular Log Directory (`{logs_label}`)",
            "",
            "| Log File | Module Group | Entries | Scope |",
            "|---|---|---:|---|",
        ]
    )
    for gid in all_groups:
        title, desc = group_title_and_desc(gid)
        cnt = group_counts.get(gid, 0)
        log_link = f"{link_prefix}/{gid}.md"
        parts.append(
            f"| [`{log_link}`]({log_link}) | {sanitize_table_cell(title)} | {cnt} | {sanitize_table_cell(desc)} |"
        )

    parts.extend(
        [
            "",
            "---",
            "",
            "## Chronological Master Index",
            "",
            INDEX_TABLE_HEADER,
            INDEX_TABLE_SEP,
        ]
    )
    parts.extend(index_rows)
    parts.append("")
    return "\n".join(parts)


def run_migrate(master_log_path: str, logs_dir: str) -> int:
    os.makedirs(logs_dir, exist_ok=True)
    backup_path = os.path.join(logs_dir, BACKUP_FILENAME)

    if not os.path.exists(backup_path):
        if not os.path.exists(master_log_path):
            print(f"[ERROR] Source build log not found: {master_log_path}", file=sys.stderr)
            return 1
        shutil.copy2(master_log_path, backup_path)
        print(f"[MIGRATE] Created untouched backup: {backup_path}")
    else:
        print(f"[MIGRATE] Preserving existing backup: {backup_path}")

    with open(backup_path, "r", encoding="utf-8") as fh:
        backup_text = fh.read()

    glossary = extract_glossary(backup_text)
    entries = parse_legacy_build_log(backup_text)
    entries.sort(key=lambda e: e["sort_key"])

    grouped: Dict[str, List[Dict[str, object]]] = {gid: [] for gid in GROUP_ORDER}
    for entry in entries:
        for gid in entry["groups"]:
            grouped.setdefault(gid, []).append(entry)

    all_groups: List[str] = list(GROUP_ORDER)
    for gid in sorted(grouped.keys()):
        if gid not in all_groups:
            all_groups.append(gid)

    group_counts: Dict[str, int] = {}
    for gid in all_groups:
        g_entries = grouped.get(gid, [])
        doc_parts: List[str] = [format_group_header(gid)]
        pack_cnt = 0
        for idx, entry in enumerate(g_entries, 1):
            doc_parts.append(f"\n### {idx}. {entry['title']}")
            doc_parts.append(str(entry["body"]))
            doc_parts.append("\n---")
            if is_ssg_pack_entry(list(entry["files"]), str(entry["title"]), str(entry["body"])):
                pack_cnt += 1
        group_counts[gid] = pack_cnt
        content = "\n".join(doc_parts).rstrip() + "\n"
        atomic_write_text(os.path.join(logs_dir, f"{gid}.md"), content)

    link_prefix = _format_logs_link_prefix(logs_dir)
    index_rows: List[str] = []
    for entry in entries:
        entry_files: List[str] = list(entry["files"])
        if not is_ssg_pack_entry(entry_files, str(entry["title"]), str(entry["body"])):
            continue
        pack_files = [f for f in entry_files if is_ssg_pack_file(f)] if entry_files else []
        date_cell = sanitize_table_cell(str(entry["date_label"]))
        groups_list: List[str] = list(entry["groups"])
        group_links = ", ".join(
            f"[`{g}`]({link_prefix}/{g}.md)" for g in groups_list
        )
        files_cell = format_files_cell(pack_files)
        summary_cell = sanitize_table_cell(str(entry["title"]))
        index_rows.append(f"| {date_cell} | {group_links} | {files_cell} | {summary_cell} |")

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    master_md = build_master_index_markdown(
        glossary=glossary,
        group_counts=group_counts,
        index_rows=index_rows,
        all_groups=all_groups,
        now_str=now_str,
        logs_dir=logs_dir,
    )
    atomic_write_text(master_log_path, master_md)

    print(
        f"[MIGRATE] Populated {len(all_groups)} module logs from {len(entries)} historical milestones "
        f"({len(index_rows)} Smart Suite/Modules index rows) and wrote slim Master Index to {master_log_path}"
    )
    return 0


def parse_pending_entry(text: str) -> Tuple[str, str, List[Dict[str, str]]]:
    """Parse File-First logs/_pending_entry.md into (timestamp, brief, file_blocks)."""
    now_fallback = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    ts_m = re.search(r"^\*\*Timestamp:\*\*\s*(.+)$", text, flags=re.M | re.I)
    brief_m = re.search(r"^\*\*Brief:\*\*\s*(.+)$", text, flags=re.M | re.I)
    timestamp = ts_m.group(1).strip() if ts_m else now_fallback
    brief = brief_m.group(1).strip() if brief_m else "Update"

    file_headers = list(re.finditer(r"^##\s+File:\s*(.+)$", text, flags=re.M | re.I))
    blocks: List[Dict[str, str]] = []
    for idx, match in enumerate(file_headers):
        raw_fp = match.group(1).strip().strip("`").strip()
        start = match.end()
        end = file_headers[idx + 1].start() if idx + 1 < len(file_headers) else len(text)
        body = text[start:end].strip()

        def _extract_field(pattern: str) -> str:
            fm = re.search(
                pattern + r"\s*(.*?)(?=\n-\s+\*\*|\Z)",
                body,
                flags=re.S | re.I,
            )
            if not fm:
                return ""
            return re.sub(r"\s+", " ", fm.group(1)).strip()

        summary = _extract_field(r"-\s+\*\*Summary:\*\*")
        problem = _extract_field(r"-\s+\*\*The Problem\s*/\s*Goal:\*\*")
        fix = _extract_field(r"-\s+\*\*The Fix\s*/\s*Change:\*\*")
        if not summary:
            summary = brief

        blocks.append(
            {
                "file_path": raw_fp,
                "summary": summary,
                "problem": problem,
                "fix": fix,
                "raw_body": body,
            }
        )

    return timestamp, brief, blocks



def parse_domain_log_entries(log_path: str, group_id: str) -> List[Dict[str, object]]:
    """Parse all ### entries in a domain log file under <logs_dir>/<group>.md."""
    if not os.path.isfile(log_path):
        return []

    with open(log_path, "r", encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    entries: List[Dict[str, object]] = []
    i = 0
    order = 0
    while i < len(lines):
        line = lines[i]
        if not line.startswith("### "):
            i += 1
            continue

        raw_title = line[4:].strip()
        clean_title = re.sub(r"^\d+(?:\.\d+)?\.?\s+", "", raw_title).strip()
        block_lines = [line]
        i += 1
        while i < len(lines) and not lines[i].startswith("### "):
            block_lines.append(lines[i])
            i += 1

        while block_lines and block_lines[-1].strip() in ("", "---"):
            block_lines.pop()

        block_text = "\n".join(block_lines)
        body = "\n".join(block_lines[1:]).strip()

        date_m = re.search(r"\*\*Date:\*\*\s*(.+)", block_text)
        date_raw = date_m.group(1).strip() if date_m else "2026"

        summary_m = re.search(r"^-\s+\*\*Summary:\*\*\s*(.+)$", block_text, flags=re.M)
        summary = summary_m.group(1).strip() if summary_m else clean_title

        files = extract_files_from_block(block_text)
        hdr_fp = re.search(r"—\s*`([^`]+)`\s*$", raw_title)
        if hdr_fp:
            fp_tok = hdr_fp.group(1).strip()
            if fp_tok and fp_tok not in files:
                files.insert(0, fp_tok)

        pack_files = [f for f in files if is_ssg_pack_file(f)]
        is_pack = is_ssg_pack_entry(files, clean_title, body)

        order += 1
        entries.append(
            {
                "order": order,
                "group": group_id,
                "title": clean_title,
                "summary": summary,
                "date_raw": date_raw,
                "date_label": compact_date_label(date_raw),
                "sort_key": parse_date_sort_key(date_raw, order),
                "files": files,
                "pack_files": pack_files,
                "is_pack": is_pack,
                "body": body,
            }
        )

    return entries


def count_entries_in_log(log_path: str, pack_only: bool = True) -> int:
    if not os.path.isfile(log_path):
        return 0
    if not pack_only:
        with open(log_path, "r", encoding="utf-8") as fh:
            return sum(1 for line in fh if line.startswith("### "))
    gid = os.path.splitext(os.path.basename(log_path))[0]
    entries = parse_domain_log_entries(log_path, gid)
    return sum(1 for e in entries if e["is_pack"])


def run_rebuild_index(master_log_path: str, logs_dir: str) -> int:
    """Rebuild SSG_V4_COMPLETE_BUILD_LOG.md directly from <logs_dir>/*.md (Pack 1 + Pack 2 only)."""
    if not os.path.isdir(logs_dir):
        print(f"[ERROR] Logs directory not found: {logs_dir}", file=sys.stderr)
        return 1

    glossary = ""
    backup_path = os.path.join(logs_dir, BACKUP_FILENAME)
    if os.path.isfile(backup_path):
        with open(backup_path, "r", encoding="utf-8") as fh:
            glossary = extract_glossary(fh.read())
    if not glossary and os.path.isfile(master_log_path):
        with open(master_log_path, "r", encoding="utf-8") as fh:
            m = re.search(
                r"(## Plain-English Quick Glossary.*?)(?=\n---\s*\n+## Modular Log Directory|\Z)",
                fh.read(),
                flags=re.S,
            )
            if m:
                glossary = m.group(1).strip()

    discovered: List[str] = []
    for fname in sorted(os.listdir(logs_dir)):
        if not fname.lower().endswith(".md") or fname.startswith("_"):
            continue
        discovered.append(os.path.splitext(fname)[0])

    all_groups: List[str] = [
        g for g in GROUP_ORDER
        if g in discovered or os.path.isfile(os.path.join(logs_dir, f"{g}.md"))
    ]
    for g in discovered:
        if g not in all_groups:
            all_groups.append(g)

    group_counts: Dict[str, int] = {}
    merged_entries: Dict[Tuple[str, str, Tuple[str, ...]], Dict[str, object]] = {}
    seq = 0

    for gid in all_groups:
        log_path = os.path.join(logs_dir, f"{gid}.md")
        entries = parse_domain_log_entries(log_path, gid)
        pack_entries = [e for e in entries if e["is_pack"]]
        group_counts[gid] = len(pack_entries)

        for e in pack_entries:
            pack_files: List[str] = list(e["pack_files"])
            dedup_key = (
                str(e["title"]).strip().lower(),
                str(e["date_raw"]).strip().lower(),
                tuple(sorted(strip_repo_prefix(normalize_path(f)).lower() for f in pack_files)),
            )
            if dedup_key in merged_entries:
                existing = merged_entries[dedup_key]
                g_list: List[str] = existing["groups"]  # type: ignore[assignment]
                if gid not in g_list:
                    g_list.append(gid)
            else:
                seq += 1
                merged_entries[dedup_key] = {
                    "date_label": e["date_label"],
                    "sort_key": parse_date_sort_key(str(e["date_raw"]), seq),
                    "groups": [gid],
                    "pack_files": pack_files,
                    "summary": e["summary"],
                }

    link_prefix = _format_logs_link_prefix(logs_dir)
    ordered_entries = sorted(merged_entries.values(), key=lambda x: x["sort_key"])
    index_rows: List[str] = []
    for item in ordered_entries:
        date_cell = sanitize_table_cell(str(item["date_label"]))
        groups_list: List[str] = list(item["groups"])
        group_links = ", ".join(
            f"[`{g}`]({link_prefix}/{g}.md)" for g in groups_list
        )
        files_cell = format_files_cell(list(item["pack_files"]))
        summary_cell = sanitize_table_cell(str(item["summary"]))
        index_rows.append(f"| {date_cell} | {group_links} | {files_cell} | {summary_cell} |")

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    master_md = build_master_index_markdown(
        glossary=glossary,
        group_counts=group_counts,
        index_rows=index_rows,
        all_groups=all_groups,
        now_str=now_str,
        logs_dir=logs_dir,
    )
    atomic_write_text(master_log_path, master_md)

    print(
        f"[REBUILD-INDEX] Synced {len(all_groups)} module logs from {logs_dir} -> "
        f"{len(index_rows)} Smart Suite/Modules index rows written to {master_log_path}"
    )
    return 0


def update_master_index_with_rows(
    master_log_path: str,
    logs_dir: str,
    new_rows: Sequence[str],
    touched_groups: Sequence[str],
    now_str: str,
) -> None:
    link_prefix = _format_logs_link_prefix(logs_dir)
    if not os.path.isfile(master_log_path):
        all_groups = list(GROUP_ORDER)
        for g in touched_groups:
            if g not in all_groups:
                all_groups.append(g)
        counts = {
            g: count_entries_in_log(os.path.join(logs_dir, f"{g}.md"), pack_only=True)
            for g in all_groups
        }
        md = build_master_index_markdown("", counts, list(new_rows), all_groups, now_str, logs_dir=logs_dir)
        atomic_write_text(master_log_path, md)
        return

    with open(master_log_path, "r", encoding="utf-8") as fh:
        content = fh.read()

    if "**Last Updated:**" in content:
        content = re.sub(
            r"^\*\*Last Updated:\*\*.*$",
            f"**Last Updated:** {now_str}  ",
            content,
            count=1,
            flags=re.M,
        )

    for gid in touched_groups:
        cnt = count_entries_in_log(os.path.join(logs_dir, f"{gid}.md"), pack_only=True)
        title, desc = group_title_and_desc(gid)
        log_link = f"{link_prefix}/{gid}.md"
        new_dir_row = (
            f"| [`{log_link}`]({log_link}) | {sanitize_table_cell(title)} | {cnt} | "
            f"{sanitize_table_cell(desc)} |"
        )
        matched = False
        for candidate_prefix in (
            f"| [`{log_link}`]({log_link}) |",
            f"| [`logs/{gid}.md`](logs/{gid}.md) |",
        ):
            pattern = re.compile(r"^" + re.escape(candidate_prefix) + r".*$", flags=re.M)
            if pattern.search(content):
                content = pattern.sub(lambda _m, r=new_dir_row: r, content, count=1)
                matched = True
                break
        if not matched:
            marker = "\n---\n\n## Chronological Master Index"
            if marker in content:
                content = content.replace(marker, f"\n{new_dir_row}{marker}", 1)

    if new_rows:
        if INDEX_TABLE_SEP in content:
            content = content.rstrip() + "\n" + "\n".join(new_rows) + "\n"
        else:
            content = (
                content.rstrip()
                + "\n\n## Chronological Master Index\n\n"
                + INDEX_TABLE_HEADER
                + "\n"
                + INDEX_TABLE_SEP
                + "\n"
                + "\n".join(new_rows)
                + "\n"
            )

    atomic_write_text(master_log_path, content)


def run_process_pending(master_log_path: str, logs_dir: str) -> int:
    pending_path = os.path.join(logs_dir, PENDING_FILENAME)
    if not os.path.isfile(pending_path):
        return 0

    with open(pending_path, "r", encoding="utf-8") as fh:
        raw = fh.read().strip()

    if not raw:
        try:
            os.remove(pending_path)
        except OSError:
            pass
        return 0

    os.makedirs(logs_dir, exist_ok=True)
    timestamp, brief, blocks = parse_pending_entry(raw)
    if not blocks:
        print(
            f"[WARN] {pending_path} contained no '## File: <path>' sections; leaving untouched.",
            file=sys.stderr,
        )
        return 1

    touched_groups: List[str] = []
    pack_touched_groups: List[str] = []
    new_index_rows: List[str] = []

    for blk in blocks:
        fp = blk["file_path"]
        gid = route_file_to_group(fp)
        if gid not in touched_groups:
            touched_groups.append(gid)

        target_log = os.path.join(logs_dir, f"{gid}.md")
        if not os.path.isfile(target_log):
            existing = format_group_header(gid)
        else:
            with open(target_log, "r", encoding="utf-8") as fh:
                existing = fh.read()

        entry_lines = [
            f"### {brief} — `{fp}`",
            f"**Date:** {timestamp}",
            "",
        ]
        if blk["summary"]:
            entry_lines.append(f"- **Summary:** {blk['summary']}")
        if blk["problem"]:
            entry_lines.append(f"- **The Problem / Goal:** {blk['problem']}")
        if blk["fix"]:
            entry_lines.append(f"- **The Fix / Change:** {blk['fix']}")
        if not blk["problem"] and not blk["fix"] and blk["raw_body"]:
            entry_lines.append(blk["raw_body"])
        entry_lines.extend(
            [
                "- **Files Touched:**",
                f"  - `{fp}`",
                "",
                "---",
            ]
        )

        updated_log = existing.rstrip() + "\n\n" + "\n".join(entry_lines) + "\n"
        atomic_write_text(target_log, updated_log)

        if is_ssg_pack_file(fp):
            if gid not in pack_touched_groups:
                pack_touched_groups.append(gid)
            date_cell = sanitize_table_cell(timestamp)
            group_cell = f"[`{gid}`]({_format_logs_link_prefix(logs_dir)}/{gid}.md)"
            file_cell = f"`{sanitize_table_cell(strip_repo_prefix(normalize_path(fp)))}`"
            summary_cell = sanitize_table_cell(blk["summary"] or brief)
            new_index_rows.append(f"| {date_cell} | {group_cell} | {file_cell} | {summary_cell} |")

    if new_index_rows:
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        update_master_index_with_rows(
            master_log_path=master_log_path,
            logs_dir=logs_dir,
            new_rows=new_index_rows,
            touched_groups=pack_touched_groups,
            now_str=now_str,
        )

    os.remove(pending_path)
    idx_note = (
        f"updated Master Index (+{len(new_index_rows)} Pack row(s))."
        if new_index_rows
        else "Master Index unchanged (external companion entries only)."
    )
    print(
        f"[SPLIT-LOG] Processed {len(blocks)} file entry(s) from {PENDING_FILENAME} -> "
        f"{', '.join(f'{g}.md' for g in touched_groups)} ({logs_dir}); {idx_note}"
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="SSG V4 Modular Build Log Splitter & Master Indexer"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--migrate",
        action="store_true",
        help="Backup SSG_V4_COMPLETE_BUILD_LOG.md, split into <logs-dir>/*.md, and write slim Master Index.",
    )
    mode.add_argument(
        "--process-pending",
        action="store_true",
        help="Ingest <logs-dir>/_pending_entry.md into <logs-dir>/*.md and Master Index (default).",
    )
    mode.add_argument(
        "--rebuild-index",
        action="store_true",
        help="Rebuild SSG_V4_COMPLETE_BUILD_LOG.md directly from <logs-dir>/*.md (Smart Suite + Smart Modules only).",
    )
    parser.add_argument(
        "--master-log",
        default=DEFAULT_MASTER_LOG,
        help="Path to SSG_V4_COMPLETE_BUILD_LOG.md",
    )
    parser.add_argument(
        "--logs-dir",
        default=DEFAULT_LOGS_DIR,
        help="Path to external build logs directory (default: SSG_EXTERNAL_LOGS_DIR env var)",
    )
    args = parser.parse_args(argv)

    if not str(args.logs_dir or "").strip():
        print(
            "[SPLIT-LOG] No external logs directory configured. Pass --logs-dir <path> or set SSG_EXTERNAL_LOGS_DIR.",
            file=sys.stderr,
        )
        return 1

    if args.migrate:
        return run_migrate(args.master_log, args.logs_dir)
    if args.rebuild_index:
        return run_rebuild_index(args.master_log, args.logs_dir)
    return run_process_pending(args.master_log, args.logs_dir)


if __name__ == "__main__":
    raise SystemExit(main())


