# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/surgical_sweep.py
# Status: Surgical Sweep Sidecar Parser, Sandboxed Discovery, Plan Armer & Lane 99 Override Runner for The Big Red Button.
# ==========================================================================

import json
import os
import random
import re
import time
from datetime import datetime

import folder_paths
from ssg_model_matrix import (
    SSG_MODEL_MATRIX,
    get_model_family_spec,
    get_sampling_defaults,
)
from ssg_sweep_telemetry import (
    init_sweep_diagnostics,
    record_sweep_guardrail,
    record_sweep_loras,
)
from ssg_lora_cap import apply_regional_lora_weight_cap_to_stack

from .matrix_sweep import (
    CANVAS_SWEEP_SUBFOLDER,
    MOBILE_APPS_SUBFOLDER,
    _clear_sweep_plan,
    _compute_matrix_sweep_counts,
    _format_sweep_lora_report,
    _next_session_filename,
    _notify_matrix_sweep_summary,
    _pick_representative_model,
    _save_sweep_plan,
    _strip_model_file_ext,
    _validate_session_subpath,
    cleanup_sweep_memory,
)


SURGICAL_SUBFOLDER_NAME = "surgical"
SURGICAL_SUMMARY_FILENAME = "SURGICAL_SWEEP_SUMMARY.txt"
MATRIX_SUMMARY_FILENAME = "MATRIX_SWEEP_SUMMARY.txt"
_EXCLUDED_SIDECAR_NAMES = frozenset({
    MATRIX_SUMMARY_FILENAME.lower(),
    SURGICAL_SUMMARY_FILENAME.lower(),
})

_DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SWEEP_DIAG_BANNER_RE = re.compile(
    r"^=+\s*\n\s*MATRIX SWEEP VERBOSE DIAGNOSTICS[^\n]*\n=+\s*$",
    re.MULTILINE | re.IGNORECASE,
)
_DIVIDER_LINE_RE = re.compile(r"^\s*[-=]{16,}\s*$")
_SWEEP_JOB_LINE_RE = re.compile(
    r"^Sweep Job:\s*(?:\[\d+/\d+\]\s*)?([^\s|]+)\s*\|\s*([^\s|]+)\s*\|\s*Aspect Target:\s*([^\r\n]+)$",
    re.IGNORECASE,
)
_TARGET_CAST_LINE_RE = re.compile(r"^Target Cast:\s*(\d+)", re.IGNORECASE)
_RESOLUTION_LINE_RE = re.compile(r"Resolution:\s*(\d+)\s*x\s*(\d+)", re.IGNORECASE)
_OUTPUT_SIZE_RE = re.compile(r"(\d+)\s*[xX]\s*(\d+)")
_LORA_STACK_LINE_RE = re.compile(
    r"^\s*\[\d+\]\s+\[(Global|Detailer|Region\s+[^\]]+)\]\s+(.+?)\s+\(Weight:\s*([0-9]+(?:\.[0-9]+)?)\)(?:\s+\[Anchor:\s*(.*?)\])?\s*$",
    re.IGNORECASE,
)
_REGIONAL_BOX_LINE_RE = re.compile(
    r"^\s*Box\s+(\d+)\s+\((#[0-9A-Fa-f]{3,8})\)\s+\[([^\]]+)\]:\s*(.*)$"
)
_FILENAME_CAST_RE = re.compile(r"_(\d+)c_\d{2}-\d{2}-\d{2}_\d+\.txt$", re.IGNORECASE)
_DIAG_SECTION_HEADER_RE = re.compile(r"^\s*\[(\d+)\]\s+(.+?):?\s*$")
_ERROR_ARTIFACT_RE = re.compile(
    r"^(?:Traceback\s*\(most recent call last\)|Error:|\[FAIL\]|\[ERROR\]|Dropped Slots\s*:|Fallbacks/Retries\s*:|Pass Breakdown\s*:)",
    re.IGNORECASE,
)


def _get_brb_module():
    from .. import big_red_button as _brb
    return _brb


def _get_output_base_dir(output_base: str = None) -> str:
    if output_base:
        return os.path.realpath(os.path.abspath(output_base))
    return os.path.realpath(folder_paths.get_output_directory())


def _get_allowed_sweep_roots(output_base: str = None) -> list[tuple[str, str, str]]:
    """
    Return canonical (source_kind, rel_prefix, abs_realpath) roots strictly
    scoped to ComfyUI's output Matrix_Sweep folders.
    """
    base_dir = _get_output_base_dir(output_base)
    mobile_root = os.path.realpath(os.path.join(base_dir, MOBILE_APPS_SUBFOLDER, CANVAS_SWEEP_SUBFOLDER))
    canvas_root = os.path.realpath(os.path.join(base_dir, CANVAS_SWEEP_SUBFOLDER))
    return [
        ("mobile", f"{MOBILE_APPS_SUBFOLDER}/{CANVAS_SWEEP_SUBFOLDER}", mobile_root),
        ("canvas", CANVAS_SWEEP_SUBFOLDER, canvas_root),
    ]


def _is_within_root(target_real: str, root_real: str) -> bool:
    try:
        return os.path.commonpath([root_real, target_real]) == root_real
    except ValueError:
        return False


def _rel_output_path(abs_real: str, output_base: str = None) -> str:
    base_dir = _get_output_base_dir(output_base)
    rel = os.path.relpath(abs_real, base_dir)
    return rel.replace("\\", "/")


def _extract_session_subpath_from_dir(abs_real: str, output_base: str = None) -> str:
    base_dir = _get_output_base_dir(output_base)
    mobile_root = os.path.realpath(os.path.join(base_dir, MOBILE_APPS_SUBFOLDER, CANVAS_SWEEP_SUBFOLDER))
    if not _is_within_root(abs_real, mobile_root) or abs_real == mobile_root:
        return ""
    rel = os.path.relpath(abs_real, mobile_root).replace("\\", "/")
    parts = [p for p in rel.split("/") if p]
    if len(parts) >= 2:
        candidate = f"{parts[0]}/{parts[1]}"
        try:
            return _validate_session_subpath(candidate)
        except ValueError:
            return ""
    return ""



def _resolve_and_validate_sweep_dir(
    sweep_dir: str = None,
    session_subpath: str = None,
    output_base: str = None,
    require_exists: bool = True,
    allow_surgical_child: bool = False,
) -> tuple[str, str, str]:
    """
    Strictly resolve and sandbox a Matrix_Sweep folder under ComfyUI output.
    Returns (abs_real_dir, rel_comfy_subfolder, resolved_session_subpath).
    Raises ValueError on any traversal or out-of-sandbox path.
    """
    base_dir = _get_output_base_dir(output_base)
    roots = _get_allowed_sweep_roots(base_dir)
    mobile_root = roots[0][2]
    canvas_root = roots[1][2]

    raw_session = str(session_subpath or "").strip()
    raw_dir = str(sweep_dir or "").strip()

    if raw_session:
        norm_sess = _validate_session_subpath(raw_session)
        date_part, sess_part = norm_sess.split("/", 1)
        target_real = os.path.realpath(os.path.join(mobile_root, date_part, sess_part))
        if not _is_within_root(target_real, mobile_root):
            raise ValueError(f"session_subpath escapes Matrix_Sweep root: {session_subpath!r}")
        if require_exists and not os.path.isdir(target_real):
            raise FileNotFoundError(f"Matrix_Sweep session folder not found: {norm_sess}")
        return target_real, f"{MOBILE_APPS_SUBFOLDER}/{CANVAS_SWEEP_SUBFOLDER}/{norm_sess}", norm_sess

    if not raw_dir:
        raise ValueError("Missing sweep_dir or session_subpath.")
    if "\x00" in raw_dir:
        raise ValueError("Invalid null byte in sweep_dir.")

    cleaned = raw_dir.replace("\\", "/").strip()
    if ".." in cleaned.split("/"):
        raise ValueError(f"Path traversal rejected in sweep_dir: {sweep_dir!r}")

    if os.path.isabs(raw_dir):
        candidate_real = os.path.realpath(raw_dir)
    else:
        stripped = cleaned.strip("/")
        try:
            norm_sess = _validate_session_subpath(stripped)
            date_part, sess_part = norm_sess.split("/", 1)
            candidate_real = os.path.realpath(os.path.join(mobile_root, date_part, sess_part))
        except ValueError:
            candidate_real = os.path.realpath(os.path.join(base_dir, stripped))

    matched_root = None
    for src_kind, _prefix, root_real in roots:
        if _is_within_root(candidate_real, root_real):
            matched_root = (src_kind, root_real)
            break

    if matched_root is None:
        raise ValueError(
            f"sweep_dir must stay inside ComfyUI output Matrix_Sweep folders: {sweep_dir!r}"
        )

    src_kind, root_real = matched_root
    if src_kind == "mobile":
        if candidate_real == mobile_root:
            raise ValueError("sweep_dir must point to a concrete Matrix_Sweep session folder, not the root.")
        rel_in_mobile = os.path.relpath(candidate_real, mobile_root).replace("\\", "/")
        parts = [p for p in rel_in_mobile.split("/") if p]
        if len(parts) < 2:
            raise ValueError(f"sweep_dir must include '<YYYY-MM-DD>/<session_num>': {sweep_dir!r}")
        norm_sess = _validate_session_subpath(f"{parts[0]}/{parts[1]}")
        if len(parts) > 2:
            if not (allow_surgical_child and len(parts) == 3 and parts[2].lower() == SURGICAL_SUBFOLDER_NAME):
                raise ValueError(f"Unsupported nested sweep_dir depth: {sweep_dir!r}")
    else:
        rel_in_canvas = os.path.relpath(candidate_real, canvas_root).replace("\\", "/")
        if rel_in_canvas != ".":
            parts = [p for p in rel_in_canvas.split("/") if p]
            if not (allow_surgical_child and len(parts) == 1 and parts[0].lower() == SURGICAL_SUBFOLDER_NAME):
                raise ValueError(f"Unsupported canvas Matrix_Sweep subfolder: {sweep_dir!r}")
        norm_sess = ""

    if require_exists and not os.path.isdir(candidate_real):
        raise FileNotFoundError(f"Matrix_Sweep folder not found: {sweep_dir}")

    return candidate_real, _rel_output_path(candidate_real, base_dir), norm_sess


def _resolve_and_validate_sidecar_path(
    sidecar_path: str,
    sweep_dir: str = None,
    session_subpath: str = None,
    output_base: str = None,
) -> tuple[str, str, str, str]:
    """
    Strictly resolve and sandbox a sidecar .txt path inside an allowed Matrix_Sweep folder.
    Returns (abs_real_file, rel_file_path, parent_abs_dir, parent_rel_dir).
    """
    raw_path = str(sidecar_path or "").strip()
    if not raw_path or "\x00" in raw_path:
        raise ValueError("Missing or invalid sidecar_path.")

    cleaned = raw_path.replace("\\", "/").strip()
    if ".." in cleaned.split("/"):
        raise ValueError(f"Path traversal rejected in sidecar_path: {sidecar_path!r}")

    base_dir = _get_output_base_dir(output_base)
    roots = _get_allowed_sweep_roots(base_dir)
    scoped_dir = None
    if sweep_dir or session_subpath:
        scoped_dir, _, _ = _resolve_and_validate_sweep_dir(
            sweep_dir=sweep_dir,
            session_subpath=session_subpath,
            output_base=base_dir,
            require_exists=True,
            allow_surgical_child=True,
        )

    if os.path.isabs(raw_path):
        candidate_real = os.path.realpath(raw_path)
    elif scoped_dir is not None and "/" not in cleaned:
        candidate_real = os.path.realpath(os.path.join(scoped_dir, cleaned))
    else:
        candidate_real = os.path.realpath(os.path.join(base_dir, cleaned.lstrip("/")))
        if not os.path.isfile(candidate_real) and scoped_dir is not None:
            alt_real = os.path.realpath(os.path.join(scoped_dir, cleaned.lstrip("/")))
            if os.path.isfile(alt_real):
                candidate_real = alt_real

    if not any(_is_within_root(candidate_real, r_real) for _, _, r_real in roots):
        raise ValueError(
            f"Sidecar path must stay inside ComfyUI output Matrix_Sweep folders: {sidecar_path!r}"
        )
    if scoped_dir is not None and not _is_within_root(candidate_real, scoped_dir):
        raise ValueError(
            f"Sidecar path escapes requested Matrix_Sweep scope: {sidecar_path!r}"
        )

    fname = os.path.basename(candidate_real)
    if not fname.lower().endswith(".txt"):
        raise ValueError(f"Sidecar file must be a .txt report: {fname!r}")
    if fname.lower() in _EXCLUDED_SIDECAR_NAMES:
        raise ValueError(f"Summary file cannot be parsed as a single-run sidecar: {fname!r}")
    if not os.path.isfile(candidate_real):
        raise FileNotFoundError(f"Sidecar report not found: {sidecar_path}")

    parent_abs = os.path.realpath(os.path.dirname(candidate_real))
    return (
        candidate_real,
        _rel_output_path(candidate_real, base_dir),
        parent_abs,
        _rel_output_path(parent_abs, base_dir),
    )


def _count_sidecars_in_dir(dir_path: str) -> int:
    if not os.path.isdir(dir_path):
        return 0
    count = 0
    try:
        for entry in os.listdir(dir_path):
            low = entry.lower()
            if not low.endswith(".txt") or low in _EXCLUDED_SIDECAR_NAMES:
                continue
            if os.path.isfile(os.path.join(dir_path, entry)):
                count += 1
    except OSError:
        return 0
    return count


def list_surgical_sweep_folders(output_base: str = None) -> list[dict]:
    """
    List available Matrix_Sweep folders (mobile sessions + canvas root) sorted
    newest-first for the desktop Surgical Sweep dropdown.
    """
    base_dir = _get_output_base_dir(output_base)
    roots = _get_allowed_sweep_roots(base_dir)
    mobile_root = roots[0][2]
    canvas_root = roots[1][2]

    discovered = []

    def _collect_folder(abs_dir: str, source_kind: str, sess_subpath: str, date_key: str, sess_num: int):
        if not os.path.isdir(abs_dir):
            return
        sidecar_count = _count_sidecars_in_dir(abs_dir)
        summary_path = os.path.join(abs_dir, MATRIX_SUMMARY_FILENAME)
        has_summary = os.path.isfile(summary_path)
        if sidecar_count <= 0 and not has_summary:
            return

        surgical_dir = os.path.join(abs_dir, SURGICAL_SUBFOLDER_NAME)
        has_surgical = os.path.isdir(surgical_dir)
        surgical_count = _count_sidecars_in_dir(surgical_dir) if has_surgical else 0

        mtime = 0.0
        try:
            mtime = os.path.getmtime(abs_dir)
            if has_summary:
                mtime = max(mtime, os.path.getmtime(summary_path))
            for fn in os.listdir(abs_dir):
                low = fn.lower()
                if low.endswith(".txt") and low not in _EXCLUDED_SIDECAR_NAMES:
                    fp = os.path.join(abs_dir, fn)
                    if os.path.isfile(fp):
                        mtime = max(mtime, os.path.getmtime(fp))
        except OSError:
            pass

        rel_dir = _rel_output_path(abs_dir, base_dir)
        label = (
            f"{sess_subpath} ({sidecar_count} runs)"
            if sess_subpath
            else f"Canvas Matrix_Sweep ({sidecar_count} runs)"
        )
        discovered.append({
            "sweep_dir": rel_dir,
            "abs_path": abs_dir,
            "label": label,
            "source": source_kind,
            "session_subpath": sess_subpath,
            "sidecar_count": sidecar_count,
            "has_summary": has_summary,
            "has_surgical": has_surgical,
            "surgical_count": surgical_count,
            "mtime": round(mtime, 3),
            "modified_at": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S") if mtime > 0 else "",
            "_sort_key": (mtime, date_key, sess_num, rel_dir),
        })

    if os.path.isdir(mobile_root):
        try:
            for date_name in os.listdir(mobile_root):
                if not _DATE_DIR_RE.fullmatch(date_name):
                    continue
                date_abs = os.path.join(mobile_root, date_name)
                if not os.path.isdir(date_abs):
                    continue
                for sess_name in os.listdir(date_abs):
                    if not sess_name.isdigit() or int(sess_name) < 1:
                        continue
                    sess_abs = os.path.realpath(os.path.join(date_abs, sess_name))
                    if not _is_within_root(sess_abs, mobile_root) or not os.path.isdir(sess_abs):
                        continue
                    _collect_folder(
                        sess_abs,
                        "mobile",
                        f"{date_name}/{int(sess_name)}",
                        date_name,
                        int(sess_name),
                    )
        except OSError:
            pass

    if os.path.isdir(canvas_root):
        _collect_folder(canvas_root, "canvas", "", "", 0)

    discovered.sort(key=lambda item: item["_sort_key"], reverse=True)
    for item in discovered:
        item.pop("_sort_key", None)
    return discovered

def _parse_int_safe(val, default=None):
    try:
        s = str(val or "").strip()
        if not s or s.upper() == "N/A":
            return default
        return int(float(s)) if ("." in s and float(s).is_integer()) else int(s)
    except (TypeError, ValueError):
        return default


def _parse_float_safe(val, default=None):
    try:
        s = str(val or "").strip()
        if not s or s.upper() == "N/A":
            return default
        return float(s)
    except (TypeError, ValueError):
        return default


def _parse_coords_list(raw_coords: str) -> list[float]:
    parts = [p.strip() for p in str(raw_coords or "").split(",") if p.strip()]
    coords = []
    for p in parts[:4]:
        v = _parse_float_safe(p, None)
        if v is None:
            return [0.0, 0.0, 1.0, 1.0]
        coords.append(round(max(0.0, min(1.0, v)), 4))
    while len(coords) < 4:
        coords.append(1.0 if len(coords) >= 2 else 0.0)
    return coords


def _parse_lora_stack_lines(lines: list[str]) -> list[dict]:
    loras = []
    for line in lines:
        raw = line.strip()
        if not raw or raw.startswith("("):
            continue
        m = _LORA_STACK_LINE_RE.match(line)
        if not m:
            continue
        raw_scope = m.group(1).strip()
        name = m.group(2).strip()
        weight = _parse_float_safe(m.group(3), 1.0)
        anchor = str(m.group(4) or "").strip()
        scope_low = raw_scope.lower()
        target_box = None
        if scope_low == "global":
            scope = "global"
            region_label = "Global"
        elif scope_low == "detailer":
            scope = "detailer"
            region_label = "Detailer"
        else:
            scope = "regional"
            reg_suffix = raw_scope.split(None, 1)[1].strip() if " " in raw_scope else "Reg"
            region_label = reg_suffix
            if reg_suffix.isdigit():
                target_box = int(reg_suffix)
        loras.append({
            "name": name,
            "weight": weight,
            "model_weight": weight,
            "clip_weight": weight,
            "anchor": anchor,
            "scope": scope,
            "region": region_label,
            "target_box": target_box,
        })
    return loras


def _parse_regional_boxes_lines(lines: list[str]) -> list[dict]:
    boxes = []
    current = None
    for line in lines:
        if not line.strip():
            continue
        m = _REGIONAL_BOX_LINE_RE.match(line)
        if m:
            if current is not None:
                boxes.append(current)
            box_id = int(m.group(1))
            color = m.group(2).upper()
            coords = _parse_coords_list(m.group(3))
            prompt_text = m.group(4).strip()
            current = {
                "id": box_id,
                "color": color,
                "coords": coords,
                "prompt": prompt_text,
            }
        elif current is not None and not _DIVIDER_LINE_RE.match(line):
            extra = line.strip()
            if extra and not _ERROR_ARTIFACT_RE.match(extra):
                current["prompt"] = f"{current['prompt']}\n{extra}".strip()
    if current is not None:
        boxes.append(current)
    return boxes


def _assign_regional_lora_boxes(loras: list[dict], regional_boxes: list[dict]) -> None:
    """Resolve `[Region Reg]` LoRAs to concrete box IDs via anchor match then sequential slot order."""
    if not loras or not regional_boxes:
        return
    valid_ids = [int(b["id"]) for b in regional_boxes if isinstance(b, dict) and b.get("id") is not None]
    used_ids = {
        int(it["target_box"])
        for it in loras
        if it.get("scope") == "regional" and isinstance(it.get("target_box"), int)
    }
    for item in loras:
        if item.get("scope") != "regional" or isinstance(item.get("target_box"), int):
            continue
        anchor = str(item.get("anchor") or "").strip().lower()
        matched_id = None
        if anchor:
            for b in regional_boxes:
                bid = int(b["id"])
                if bid in used_ids:
                    continue
                b_prompt = str(b.get("prompt") or "").lower()
                if anchor in b_prompt:
                    matched_id = bid
                    break
        if matched_id is None:
            for bid in valid_ids:
                if bid not in used_ids:
                    matched_id = bid
                    break
        if matched_id is not None:
            item["target_box"] = matched_id
            used_ids.add(matched_id)


def _quick_preview_sidecar(abs_path: str) -> dict:
    try:
        with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()
        parsed = parse_surgical_sidecar_text(raw_text, source_sidecar=os.path.basename(abs_path))
        locked = parsed["locked"]
        editable = parsed["editable"]
        return {
            "family_key": locked.get("family_key", ""),
            "display_name": locked.get("display_name", ""),
            "model_name": locked.get("model_name", ""),
            "cast_count": locked.get("cast_count", 1),
            "mode_slug": locked.get("mode_slug", ""),
            "aspect_target": locked.get("aspect_target", ""),
            "theme_card": locked.get("theme_card", ""),
            "width": editable.get("width", 0),
            "height": editable.get("height", 0),
            "seed": editable.get("seed"),
        }
    except Exception:
        return {}


def list_surgical_sidecars(
    sweep_dir: str = None,
    session_subpath: str = None,
    output_base: str = None,
) -> dict:
    """
    List all single-run .txt sidecars in a validated Matrix_Sweep folder
    (excluding MATRIX_SWEEP_SUMMARY.txt and SURGICAL_SWEEP_SUMMARY.txt).
    Defaults to the newest sweep folder when neither sweep_dir nor session_subpath is given.
    """
    base_dir = _get_output_base_dir(output_base)
    if not str(sweep_dir or "").strip() and not str(session_subpath or "").strip():
        folders = list_surgical_sweep_folders(output_base=base_dir)
        if not folders:
            return {
                "sweep_dir": "",
                "session_subpath": "",
                "count": 0,
                "sidecars": [],
            }
        sweep_dir = folders[0]["sweep_dir"]

    abs_dir, rel_dir, resolved_sess = _resolve_and_validate_sweep_dir(
        sweep_dir=sweep_dir,
        session_subpath=session_subpath,
        output_base=base_dir,
        require_exists=True,
        allow_surgical_child=True,
    )

    items = []
    for fname in sorted(os.listdir(abs_dir)):
        low = fname.lower()
        if not low.endswith(".txt") or low in _EXCLUDED_SIDECAR_NAMES:
            continue
        fpath = os.path.realpath(os.path.join(abs_dir, fname))
        if not _is_within_root(fpath, abs_dir) or not os.path.isfile(fpath):
            continue
        stem = os.path.splitext(fname)[0]
        png_name = f"{stem}.png"
        has_image = os.path.isfile(os.path.join(abs_dir, png_name))
        try:
            mtime = os.path.getmtime(fpath)
        except OSError:
            mtime = 0.0
        preview = _quick_preview_sidecar(fpath)
        items.append({
            "filename": fname,
            "sidecar_path": _rel_output_path(fpath, base_dir),
            "sweep_dir": rel_dir,
            "session_subpath": resolved_sess,
            "image_filename": png_name if has_image else "",
            "has_image": has_image,
            "family_key": preview.get("family_key", ""),
            "display_name": preview.get("display_name", ""),
            "model_name": preview.get("model_name", ""),
            "cast_count": preview.get("cast_count", 1),
            "mode_slug": preview.get("mode_slug", ""),
            "aspect_target": preview.get("aspect_target", ""),
            "theme_card": preview.get("theme_card", ""),
            "width": preview.get("width", 0),
            "height": preview.get("height", 0),
            "seed": preview.get("seed"),
            "mtime": round(mtime, 3),
        })

    return {
        "sweep_dir": rel_dir,
        "session_subpath": resolved_sess,
        "count": len(items),
        "sidecars": items,
    }


def _extract_sweep_header_and_stripped(diag_text: str) -> tuple[dict, list[str]]:
    """
    Extract ONLY clean sweep header metadata (Sweep Job, Target Cast, Resolution)
    from the MATRIX SWEEP VERBOSE DIAGNOSTICS block and strip all diagnostic/failure
    sections ([1] Pass Breakdown / Fallbacks/Retries, [2] Guardrails, [4] Cast-Count
    Drop Diagnostics / Dropped Slots, and error blocks).
    """
    meta = {
        "family_key": "",
        "mode_slug": "",
        "aspect_target": "",
        "cast_count": None,
        "width": None,
        "height": None,
    }
    stripped = []
    if not diag_text:
        return meta, stripped

    in_header = True
    for raw_line in diag_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        sec_m = _DIAG_SECTION_HEADER_RE.match(line)
        if sec_m:
            in_header = False
            sec_num = sec_m.group(1)
            sec_title = sec_m.group(2).strip()
            tag = f"[{sec_num}] {sec_title}"
            if tag not in stripped:
                stripped.append(tag)
            continue
        if in_header:
            job_m = _SWEEP_JOB_LINE_RE.match(line)
            if job_m:
                meta["family_key"] = job_m.group(1).strip().lower()
                meta["mode_slug"] = job_m.group(2).strip()
                meta["aspect_target"] = job_m.group(3).strip()
                continue
            cast_m = _TARGET_CAST_LINE_RE.match(line)
            if cast_m:
                meta["cast_count"] = _parse_int_safe(cast_m.group(1), None)
                res_m = _RESOLUTION_LINE_RE.search(line)
                if res_m:
                    meta["width"] = _parse_int_safe(res_m.group(1), None)
                    meta["height"] = _parse_int_safe(res_m.group(2), None)
                continue
        else:
            for marker in ("Pass Breakdown", "Fallbacks/Retries", "Dropped Slots"):
                if line.startswith(marker) and marker not in stripped:
                    stripped.append(marker)
            if _ERROR_ARTIFACT_RE.match(line) and "Error Block" not in stripped:
                if not any(line.startswith(m) for m in ("Pass Breakdown", "Fallbacks/Retries", "Dropped Slots")):
                    stripped.append("Error Block")

    return meta, stripped


def _scan_executive_report_sections(exec_text: str, stripped_sections: list[str]) -> tuple[dict, list[str], list[str], list[str], list[str]]:
    kv = {}
    pos_lines = []
    neg_lines = []
    lora_lines = []
    region_lines = []
    block_mode = None

    for raw_line in exec_text.splitlines():
        stripped_line = raw_line.strip()
        if _DIVIDER_LINE_RE.match(raw_line):
            block_mode = None
            continue
        if stripped_line == "Positive Conditioning Prompt:":
            block_mode = "positive"
            continue
        if stripped_line == "Negative Conditioning Constraints:":
            block_mode = "negative"
            continue
        if stripped_line == "Active LoRA Stack:":
            block_mode = "loras"
            continue
        if stripped_line == "Regional Conditioning Zones:":
            block_mode = "regions"
            continue
        if (
            stripped_line.startswith("V8 Multi-Pass Engine")
            or stripped_line.startswith("Reference & Identity")
            or stripped_line.startswith("ControlNet Guidance")
            or stripped_line.startswith("Facial Reconstruction")
            or stripped_line.startswith("SSG ")
        ):
            block_mode = "ignore"
            continue

        if block_mode == "positive":
            if _ERROR_ARTIFACT_RE.match(stripped_line):
                if "Error Block" not in stripped_sections:
                    stripped_sections.append("Error Block")
                continue
            pos_lines.append(raw_line)
            continue
        if block_mode == "negative":
            if _ERROR_ARTIFACT_RE.match(stripped_line):
                if "Error Block" not in stripped_sections:
                    stripped_sections.append("Error Block")
                continue
            neg_lines.append(raw_line)
            continue
        if block_mode == "loras":
            lora_lines.append(raw_line)
            continue
        if block_mode == "regions":
            region_lines.append(raw_line)
            continue
        if block_mode == "ignore":
            continue

        if ":" in raw_line and not raw_line.startswith(" "):
            key, _, val = raw_line.partition(":")
            k_norm = key.strip()
            if k_norm and k_norm not in kv:
                kv[k_norm] = val.strip()

    return kv, pos_lines, neg_lines, lora_lines, region_lines


def parse_surgical_sidecar_text(
    raw_text: str,
    *,
    source_sidecar: str = "",
    sweep_dir: str = "",
    session_subpath: str = "",
    source_image: str = "",
) -> dict:
    """
    Parse a Matrix Sweep sidecar .txt report into locked (read-only) and editable
    Surgical Sweep fields while stripping old error/guardrail/drop diagnostics.
    """
    text = str(raw_text or "").replace("\r\n", "\n").replace("\r", "\n")
    diag_match = _SWEEP_DIAG_BANNER_RE.search(text)
    if diag_match:
        exec_text = text[:diag_match.start()]
        diag_text = text[diag_match.end():]
    else:
        exec_text = text
        diag_text = ""

    sweep_meta, stripped_sections = _extract_sweep_header_and_stripped(diag_text)
    kv, pos_lines, neg_lines, lora_lines, region_lines = _scan_executive_report_sections(
        exec_text, stripped_sections
    )

    family_key = sweep_meta.get("family_key") or str(kv.get("Architecture") or "").strip().lower()
    spec = get_model_family_spec(family_key) if family_key else None
    display_name = (
        str(getattr(spec, "display_name", "") or "").strip()
        if (spec is not None and family_key in SSG_MODEL_MATRIX)
        else family_key
    )
    model_name = str(kv.get("Active Model") or "").strip()

    loras = _parse_lora_stack_lines(lora_lines)
    regional_boxes = _parse_regional_boxes_lines(region_lines)
    _assign_regional_lora_boxes(loras, regional_boxes)

    width, height = sweep_meta.get("width"), sweep_meta.get("height")
    out_size_m = _OUTPUT_SIZE_RE.search(str(kv.get("Output Size") or ""))
    if out_size_m:
        width = _parse_int_safe(out_size_m.group(1), width)
        height = _parse_int_safe(out_size_m.group(2), height)
    width = int(width or 1024)
    height = int(height or 1024)

    cast_count = sweep_meta.get("cast_count")
    if cast_count is None:
        if len(regional_boxes) >= 2:
            cast_count = len(regional_boxes)
        else:
            fn_m = _FILENAME_CAST_RE.search(os.path.basename(source_sidecar or ""))
            cast_count = _parse_int_safe(fn_m.group(1), 1) if fn_m else 1
    cast_count = max(1, int(cast_count or 1))

    aspect_target = str(sweep_meta.get("aspect_target") or "").strip()
    if not aspect_target:
        aspect_target = "9:16" if height > width else ("16:9" if width > height else "1:1")
    mode_slug = str(sweep_meta.get("mode_slug") or "").strip()
    if not mode_slug:
        mode_slug = "solo_9x16" if cast_count == 1 else ("duo_16x9" if cast_count == 2 else f"{cast_count}cast_16x9")

    raw_theme = str(kv.get("Active Theme Card") or "").strip()
    theme_card = "" if raw_theme.lower() in ("(none / manual mode)", "none", "n/a") else raw_theme
    conditioning_dialect = str(kv.get("Conditioning Dialect") or "").strip()

    global_prompt = "\n".join(pos_lines).strip()
    if global_prompt == "(Embedded in graph nodes)":
        global_prompt = ""
    negative_prompt = "\n".join(neg_lines).strip()
    if negative_prompt == "(None specified)":
        negative_prompt = ""

    seed_val = _parse_int_safe(kv.get("Seed"), None)
    steps_val = _parse_int_safe(kv.get("Steps"), None)
    cfg_val = _parse_float_safe(kv.get("CFG Scale"), None)
    denoise_val = _parse_float_safe(kv.get("Base Denoise"), 1.0)
    flow_shift_val = _parse_float_safe(kv.get("FlowMatch Shift"), None)
    sampler_val = str(kv.get("Sampler") or "").strip()
    scheduler_val = str(kv.get("Scheduler") or "").strip()

    if family_key and (steps_val is None or cfg_val is None or not sampler_val or not scheduler_val):
        defs = get_sampling_defaults(family_key, is_regional=bool(cast_count >= 2 or len(regional_boxes) >= 2))
        if steps_val is None:
            steps_val = int(defs.get("steps") or 25)
        if cfg_val is None:
            cfg_val = float(defs.get("cfg", 6.0))
        if not sampler_val:
            sampler_val = str(defs.get("sampler") or "euler")
        if not scheduler_val:
            scheduler_val = str(defs.get("scheduler") or "simple")

    locked = {
        "family_key": family_key,
        "display_name": display_name,
        "model_name": model_name,
        "cast_count": cast_count,
        "aspect_target": aspect_target,
        "mode_slug": mode_slug,
        "theme_card": theme_card,
        "conditioning_dialect": conditioning_dialect,
        "loras": loras,
        "source_sidecar": str(source_sidecar or "").replace("\\", "/"),
        "source_image": str(source_image or "").replace("\\", "/"),
        "sweep_dir": str(sweep_dir or "").replace("\\", "/"),
        "session_subpath": str(session_subpath or ""),
    }
    editable = {
        "seed": seed_val,
        "sampler_name": sampler_val,
        "scheduler": scheduler_val,
        "steps": int(steps_val) if steps_val is not None else 25,
        "cfg": float(cfg_val) if cfg_val is not None else 6.0,
        "denoise": float(denoise_val) if denoise_val is not None else 1.0,
        "flowmatch_shift": flow_shift_val,
        "width": width,
        "height": height,
        "global_prompt": global_prompt,
        "negative_prompt": negative_prompt,
        "regional_boxes": regional_boxes,
    }
    return {
        "locked": locked,
        "editable": editable,
        "stripped_sections": stripped_sections,
    }


def parse_surgical_sidecar(
    sidecar_path: str,
    sweep_dir: str = None,
    session_subpath: str = None,
    output_base: str = None,
) -> dict:
    """
    Validate, read, and parse a sandboxed Matrix Sweep sidecar .txt report.
    """
    base_dir = _get_output_base_dir(output_base)
    abs_file, rel_file, parent_abs, parent_rel = _resolve_and_validate_sidecar_path(
        sidecar_path=sidecar_path,
        sweep_dir=sweep_dir,
        session_subpath=session_subpath,
        output_base=base_dir,
    )
    with open(abs_file, "r", encoding="utf-8", errors="replace") as f:
        raw_text = f.read()

    resolved_sess = _extract_session_subpath_from_dir(parent_abs, base_dir)
    png_abs = os.path.splitext(abs_file)[0] + ".png"
    source_image = os.path.basename(png_abs) if os.path.isfile(png_abs) else ""

    return parse_surgical_sidecar_text(
        raw_text,
        source_sidecar=rel_file,
        sweep_dir=parent_rel,
        session_subpath=resolved_sess,
        source_image=source_image,
    )


def _resolve_locked_model_candidate(family_key: str, model_name: str, all_compatible: list = None) -> dict:
    """
    Match a sidecar's locked Active Model / family_key to a runnable Model Omnibus
    candidate dict (with auto-paired CLIPs and VAE).
    """
    brb_mod = _get_brb_module()
    if all_compatible is None:
        all_compatible = brb_mod._collect_compatible_image_models(cast_count=1, allowed_families=None)

    fk_low = str(family_key or "").strip().lower()
    want_raw = str(model_name or "").replace("\\", "/").strip()
    want_stem = _strip_model_file_ext(want_raw).lower()
    want_raw_low = want_raw.lower()

    def _to_serializable(cand: dict) -> dict:
        clean_stem = _strip_model_file_ext(cand.get("stem") or cand.get("model_name") or "")
        return {
            "model_name": cand["model_name"],
            "stem": clean_stem,
            "family_key": str(cand.get("family_key") or fk_low).strip().lower(),
            "clip_name1": cand.get("clip_name1", "None"),
            "clip_name2": cand.get("clip_name2", "None"),
            "clip_name3": cand.get("clip_name3", "None"),
            "vae_name": cand.get("vae_name", "None"),
        }

    same_family = []
    stem_matches = []
    for cand in (all_compatible or []):
        c_model = str(cand.get("model_name") or "").replace("\\", "/").strip()
        if not c_model or c_model == "None":
            continue
        c_fk = str(cand.get("family_key") or "").strip().lower()
        c_stem = _strip_model_file_ext(cand.get("stem") or c_model).lower()
        if c_fk == fk_low:
            same_family.append(cand)
        if want_raw_low and (c_model.lower() == want_raw_low or c_stem == want_stem):
            if not fk_low or c_fk == fk_low:
                return _to_serializable(cand)
            stem_matches.append(cand)

    if stem_matches:
        return _to_serializable(stem_matches[0])
    if same_family:
        spec = get_model_family_spec(fk_low)
        return _to_serializable(_pick_representative_model(fk_low, spec, same_family))

    raise ValueError(
        f"Locked model '{model_name or family_key}' (family='{family_key}') is not installed or missing compatible CLIP/VAE."
    )


def _normalize_editable_overrides(raw_editable: dict, defaults: dict) -> dict:
    """Validate and merge user-edited surgical parameters onto parsed sidecar defaults."""
    ed = raw_editable if isinstance(raw_editable, dict) else {}
    base = defaults if isinstance(defaults, dict) else {}

    def _pick(key):
        return ed[key] if key in ed and ed[key] is not None else base.get(key)

    seed_val = _parse_int_safe(_pick("seed"), None)
    if seed_val is None or seed_val < 0:
        seed_val = random.SystemRandom().randint(1, (1 << 63) - 1)
    steps_val = max(1, min(150, int(_parse_int_safe(_pick("steps"), 25) or 25)))
    cfg_val = max(0.0, min(30.0, float(_parse_float_safe(_pick("cfg"), 6.0))))
    denoise_val = max(0.0, min(1.0, float(_parse_float_safe(_pick("denoise"), 1.0))))
    sampler_val = str(_pick("sampler_name") or "euler").strip() or "euler"
    scheduler_val = str(_pick("scheduler") or "simple").strip() or "simple"

    raw_fs = ed.get("flowmatch_shift") if "flowmatch_shift" in ed else base.get("flowmatch_shift")
    if raw_fs in (None, ""):
        flow_shift_val = None
    else:
        flow_shift_val = max(0.0, min(20.0, float(_parse_float_safe(raw_fs, 0.0))))

    width_val = max(64, int(_parse_int_safe(_pick("width"), 1024) or 1024))
    height_val = max(64, int(_parse_int_safe(_pick("height"), 1024) or 1024))

    global_prompt = str(ed["global_prompt"]) if "global_prompt" in ed and ed["global_prompt"] is not None else str(base.get("global_prompt") or "")
    negative_prompt = str(ed["negative_prompt"]) if "negative_prompt" in ed and ed["negative_prompt"] is not None else str(base.get("negative_prompt") or "")

    raw_boxes = ed.get("regional_boxes") if "regional_boxes" in ed and isinstance(ed.get("regional_boxes"), list) else list(base.get("regional_boxes") or [])
    norm_boxes = []
    for idx, box in enumerate(raw_boxes, start=1):
        if not isinstance(box, dict):
            continue
        bid = _parse_int_safe(box.get("id"), idx)
        if bid is None or bid < 1 or bid > 6:
            continue
        raw_c = box.get("coords")
        if isinstance(raw_c, (list, tuple)) and len(raw_c) >= 4:
            coords = [round(max(0.0, min(1.0, float(_parse_float_safe(v, 0.0) or 0.0))), 4) for v in raw_c[:4]]
        else:
            coords = [0.0, 0.0, 1.0, 1.0]
        color = str(box.get("color") or "#FFFFFF").strip().upper() or "#FFFFFF"
        prompt_text = str(box.get("prompt") or "").strip()
        norm_boxes.append({
            "id": int(bid),
            "color": color,
            "coords": coords,
            "prompt": prompt_text,
        })

    return {
        "seed": int(seed_val),
        "sampler_name": sampler_val,
        "scheduler": scheduler_val,
        "steps": steps_val,
        "cfg": cfg_val,
        "denoise": denoise_val,
        "flowmatch_shift": flow_shift_val,
        "width": width_val,
        "height": height_val,
        "global_prompt": global_prompt,
        "negative_prompt": negative_prompt,
        "regional_boxes": norm_boxes,
    }


def write_surgical_sweep_summary(plan: dict) -> None:
    """
    Write SURGICAL_SWEEP_SUMMARY.txt inside <sweep_dir>/surgical/ without ever
    touching the parent sweep's MATRIX_SWEEP_SUMMARY.txt.
    """
    sweep_dir = str((plan or {}).get("sweep_dir") or "").strip()
    if not sweep_dir:
        return
    try:
        os.makedirs(sweep_dir, exist_ok=True)
    except Exception as e:
        print(f"[The Big Red Button] Warning creating surgical sweep directory: {e}")
        return

    jobs = list((plan or {}).get("jobs") or [])
    counts = _compute_matrix_sweep_counts(plan)
    status = str(plan.get("status") or "ARMED").upper()
    lines = [
        "========================================================================",
        "THE BIG RED BUTTON — SURGICAL SWEEP SUMMARY",
        "========================================================================",
        f"Status             : {status}",
        "Sweep Mode         : SURGICAL OVERRIDE (Lane 99)",
        f"Created            : {plan.get('created_at', '')}",
        f"Last Updated       : {plan.get('updated_at', '')}",
        f"Parent Sweep       : {plan.get('parent_sweep_subfolder', '')}",
        f"Surgical Output    : {plan.get('sweep_subfolder', '')}",
        f"Queued Jobs        : {counts['total']} job(s)",
        "Render Pipeline    : Exact Surgical Overrides -> Raw Hold My Beer (no Catfishin', no Spit Shine)",
        "========================================================================",
        "",
    ]

    for j in jobs:
        r_idx = int(j.get("run_index") or 0)
        fk = str(j.get("family_key") or "")
        disp = str(j.get("display_name") or fk)
        stem = _strip_model_file_ext((j.get("cand") or {}).get("stem") or j.get("model_name") or "")
        mode_slug = str(j.get("mode_slug") or "")
        src_sidecar = os.path.basename(str(j.get("source_sidecar") or ""))
        j_status = str(j.get("status") or "PENDING").upper()
        ov = j.get("surgical_overrides") or {}
        lines.append(f"[{r_idx:02d}] {fk} — {disp} | Model: {stem} | Slot: {mode_slug}")
        if src_sidecar:
            lines.append(f"     Source Sidecar : {src_sidecar}")
        fs_val = ov.get("flowmatch_shift")
        fs_txt = f" | Shift: {float(fs_val):.2f}" if fs_val is not None else ""
        lines.append(
            f"     Overrides      : Seed={ov.get('seed')} | {ov.get('width')}x{ov.get('height')} | "
            f"Steps={ov.get('steps')} | CFG={ov.get('cfg')} | Denoise={ov.get('denoise')} | "
            f"{ov.get('sampler_name')} / {ov.get('scheduler')}{fs_txt}"
        )
        if j_status == "PENDING":
            lines.append("     Status         : PENDING")
        else:
            res_str = str(j.get("resolution") or "N/A")
            elapsed_s = float(j.get("elapsed_seconds") or 0.0)
            done_at = str(j.get("completed_at") or "")
            lora_str = str(j.get("lora_report") or "None")
            out_file = str(j.get("output_filename") or "")
            entry = f"     Status         : {j_status} | {res_str} | Time: {elapsed_s:.2f}s"
            if done_at:
                entry += f" | Completed: {done_at}"
            if out_file:
                entry += f" | Output: {out_file}"
            entry += f" | LoRAs: {lora_str}"
            err_msg = str(j.get("error") or "").strip()
            if j_status == "FAIL" and err_msg:
                entry += f" | Error: {err_msg}"
            elif j_status == "SKIPPED" and err_msg:
                entry += f" | Reason: {err_msg}"
            lines.append(entry)
        lines.append("")

    lines.extend([
        "========================================================================",
        "RUNNING TOTALS",
        "========================================================================",
        f"Runs Completed     : {counts['completed']} / {counts['total']}",
        f"Runs Passed        : {counts['passed']}",
        f"Runs Failed        : {counts['failed']}",
        f"Runs Skipped       : {counts['skipped']}",
        f"Total Elapsed Time : {counts['elapsed']:.2f}s",
        "========================================================================",
        "",
    ])

    summary_path = os.path.join(sweep_dir, SURGICAL_SUMMARY_FILENAME)
    tmp_path = f"{summary_path}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        os.replace(tmp_path, summary_path)
    except Exception as e:
        print(f"[The Big Red Button] Warning writing {SURGICAL_SUMMARY_FILENAME}: {e}")


def _build_single_surgical_job(
    idx: int,
    raw_item: dict,
    *,
    plan_parent_abs: str,
    plan_parent_rel: str,
    plan_session: str,
    default_sweep_dir: str,
    default_session: str,
    base_dir: str,
    all_compatible: list,
    families_seen: dict,
) -> tuple[dict, str, str, str]:
    if not isinstance(raw_item, dict):
        raise ValueError(f"Job #{idx} must be a JSON object.")

    locked_in = raw_item.get("locked") if isinstance(raw_item.get("locked"), dict) else {}
    editable_in = raw_item.get("editable") if isinstance(raw_item.get("editable"), dict) else raw_item
    src_sidecar = (
        raw_item.get("source_sidecar")
        or raw_item.get("sidecar_path")
        or locked_in.get("source_sidecar")
        or ""
    )
    item_sweep_dir = raw_item.get("sweep_dir") or locked_in.get("sweep_dir") or default_sweep_dir
    item_session = raw_item.get("session_subpath") or locked_in.get("session_subpath") or default_session

    if not str(src_sidecar or "").strip():
        raise ValueError(f"Job #{idx} is missing 'source_sidecar'.")

    parsed = parse_surgical_sidecar(
        sidecar_path=src_sidecar,
        sweep_dir=plan_parent_rel or item_sweep_dir,
        session_subpath=plan_session or item_session,
        output_base=base_dir,
    )
    locked = parsed["locked"]
    defaults = parsed["editable"]

    item_parent_abs, item_parent_rel, item_sess = _resolve_and_validate_sweep_dir(
        sweep_dir=locked["sweep_dir"],
        output_base=base_dir,
        require_exists=True,
        allow_surgical_child=True,
    )
    if os.path.basename(item_parent_abs).lower() == SURGICAL_SUBFOLDER_NAME:
        item_parent_abs = os.path.realpath(os.path.dirname(item_parent_abs))
        item_parent_rel = _rel_output_path(item_parent_abs, base_dir)
        item_sess = _extract_session_subpath_from_dir(item_parent_abs, base_dir)

    if plan_parent_abs is None:
        plan_parent_abs, plan_parent_rel, plan_session = item_parent_abs, item_parent_rel, item_sess
    elif item_parent_abs != plan_parent_abs:
        raise ValueError(
            f"Job #{idx} sidecar belongs to '{item_parent_rel}', outside target sweep folder '{plan_parent_rel}'."
        )

    overrides = _normalize_editable_overrides(editable_in, defaults)
    cand = _resolve_locked_model_candidate(
        locked["family_key"], locked["model_name"], all_compatible=all_compatible
    )
    fk = cand["family_key"]
    spec = get_model_family_spec(fk)
    disp = locked.get("display_name") or str(getattr(spec, "display_name", fk) or fk)

    if fk not in families_seen:
        families_seen[fk] = {
            "index": len(families_seen) + 1,
            "family_key": fk,
            "display_name": disp,
            "status": "INSTALLED",
            "model_stem": cand["stem"],
        }

    job_entry = {
        "run_index": idx,
        "family_index": families_seen[fk]["index"],
        "family_key": fk,
        "display_name": disp,
        "model_name": locked["model_name"],
        "cand": cand,
        "cast_count": int(locked["cast_count"]),
        "aspect_target": str(locked["aspect_target"]),
        "mode_slug": str(locked["mode_slug"]),
        "mode_label": f"Surgical ({locked['mode_slug']})",
        "theme_card": str(locked.get("theme_card") or ""),
        "conditioning_dialect": str(locked.get("conditioning_dialect") or ""),
        "locked_loras": list(locked.get("loras") or []),
        "source_sidecar": locked["source_sidecar"],
        "surgical_mode": True,
        "surgical_overrides": overrides,
        "status": "PENDING",
        "resolution": "",
        "elapsed_seconds": 0.0,
        "completed_at": "",
        "lora_report": "",
        "output_filename": "",
        "error": "",
    }
    return job_entry, plan_parent_abs, plan_parent_rel, plan_session


def build_surgical_sweep_plan(
    raw_jobs: list,
    *,
    sweep_dir: str = None,
    session_subpath: str = None,
    source: str = "canvas",
    output_base: str = None,
    save_plan: bool = True,
) -> dict:
    """
    Validate an ordered list of edited surgical job payloads, lock model/theme/cast/LoRAs
    authoritatively from each sandboxed source sidecar, and arm Lane 99 to execute ONLY
    those jobs into `<sweep_dir>/surgical/`.
    """
    if not isinstance(raw_jobs, list) or not raw_jobs:
        raise ValueError("Surgical sweep requires a non-empty 'jobs' list.")

    base_dir = _get_output_base_dir(output_base)
    brb_mod = _get_brb_module()
    all_compatible = brb_mod._collect_compatible_image_models(cast_count=1, allowed_families=None)

    plan_parent_abs = None
    plan_parent_rel = ""
    plan_session = ""
    if str(sweep_dir or "").strip() or str(session_subpath or "").strip():
        plan_parent_abs, plan_parent_rel, plan_session = _resolve_and_validate_sweep_dir(
            sweep_dir=sweep_dir,
            session_subpath=session_subpath,
            output_base=base_dir,
            require_exists=True,
            allow_surgical_child=False,
        )

    built_jobs = []
    families_seen = {}
    for idx, raw_item in enumerate(raw_jobs, start=1):
        job_entry, plan_parent_abs, plan_parent_rel, plan_session = _build_single_surgical_job(
            idx,
            raw_item,
            plan_parent_abs=plan_parent_abs,
            plan_parent_rel=plan_parent_rel,
            plan_session=plan_session,
            default_sweep_dir=sweep_dir,
            default_session=session_subpath,
            base_dir=base_dir,
            all_compatible=all_compatible,
            families_seen=families_seen,
        )
        built_jobs.append(job_entry)

    if not plan_parent_abs:
        raise ValueError("Unable to resolve target Matrix_Sweep folder for surgical jobs.")

    surgical_abs = os.path.realpath(os.path.join(plan_parent_abs, SURGICAL_SUBFOLDER_NAME))
    if not _is_within_root(surgical_abs, plan_parent_abs):
        raise ValueError("Resolved surgical output directory escapes parent sweep folder.")
    os.makedirs(surgical_abs, exist_ok=True)
    surgical_rel = _rel_output_path(surgical_abs, base_dir)

    clean_source = str(source or "canvas").strip().lower()
    is_mobile = clean_source in ("mobile", "mobile_brb", "matrix_sweep") or bool(plan_session)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    plan = {
        "created_at": now_str,
        "updated_at": now_str,
        "status": "ARMED",
        "surgical_mode": True,
        "source": "mobile" if is_mobile else "canvas",
        "session_subpath": plan_session,
        "parent_sweep_dir": plan_parent_abs,
        "parent_sweep_subfolder": plan_parent_rel,
        "sweep_dir": surgical_abs,
        "sweep_subfolder": surgical_rel,
        "next_index": 0,
        "total_runs": len(built_jobs),
        "installed_families": len(families_seen),
        "skipped_families_count": 0,
        "skipped_families": [],
        "families": list(families_seen.values()),
        "jobs": built_jobs,
    }

    if save_plan:
        _save_sweep_plan(plan)
    write_surgical_sweep_summary(plan)
    return plan


def _resolve_locked_lora_file(lora_name: str, target_lora_key: str = "") -> tuple[str, str]:
    """
    Resolve a sidecar LoRA stem or filename to (comfy_rel_lora_file, full_disk_path),
    preferring a file matching `target_lora_key` if duplicate stems exist across families.
    """
    brb_mod = _get_brb_module()
    raw = str(lora_name or "").replace("\\", "/").strip()
    if not raw or raw == "None":
        return "", ""

    direct = brb_mod.mod_lora.find_actual_lora_path(raw)
    if direct and os.path.isfile(direct):
        return raw, direct

    want_stem = _strip_model_file_ext(raw).lower()
    clean_target = str(target_lora_key or "").strip().lower()
    try:
        all_loras = list(folder_paths.get_filename_list("loras") or [])
    except Exception:
        all_loras = []

    fallback_match = None
    for lf in all_loras:
        if not lf or lf == "None":
            continue
        lf_norm = str(lf).replace("\\", "/").strip()
        lf_stem = _strip_model_file_ext(lf_norm).lower()
        if lf_norm.lower() != raw.lower() and lf_stem != want_stem:
            continue
        full_path = brb_mod.mod_lora.find_actual_lora_path(lf)
        if not full_path or not os.path.isfile(full_path):
            continue
        inferred = str(brb_mod.mod_lora.infer_family_from_path_hierarchy(full_path) or "").strip().lower()
        if clean_target and inferred == clean_target:
            return lf, full_path
        if fallback_match is None:
            fallback_match = (lf, full_path)

    return fallback_match if fallback_match is not None else ("", "")


def apply_surgical_locked_loras(cand: dict, model, clip, cast_count: int, locked_loras: list):
    """
    Restore the locked Character LoRA stack from the source sidecar without re-rolling
    random LoRAs. Patches [Global] (or solo) LoRAs onto model/clip and populates
    SSG_BACKEND_BUS[BRB_LANE]["loras"] for Hold My Beer regional isolation.
    """
    brb_mod = _get_brb_module()
    target_lora_key = str(getattr(cand["spec"], "target_lora_key", "") or "").strip()
    family_key = str(cand.get("family_key") or "").strip()

    global_stack = []
    regional_stack = []
    detailer_stack = []
    applied_names = []

    for idx, item in enumerate(locked_loras or [], start=1):
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name") or "").strip()
        if not raw_name:
            continue
        scope = str(item.get("scope") or "").strip().lower()
        if not scope:
            scope = "global" if int(cast_count or 1) == 1 else "regional"
        m_weight = float(_parse_float_safe(item.get("model_weight", item.get("weight")), 0.90))
        c_weight = float(_parse_float_safe(item.get("clip_weight", item.get("weight")), m_weight))
        anchor = str(item.get("anchor") or "").strip()
        target_box = item.get("target_box")
        if isinstance(target_box, str) and target_box.isdigit():
            target_box = int(target_box)

        lora_file, full_path = _resolve_locked_lora_file(raw_name, target_lora_key=target_lora_key)
        if not full_path:
            print(f"[The Big Red Button] Surgical Sweep warning: locked LoRA '{raw_name}' not found on disk; skipping.")
            continue

        clean_stem = _strip_model_file_ext(lora_file or raw_name)
        entry = {
            "id": f"surgical_lora_{idx}",
            "name": clean_stem,
            "file": lora_file,
            "model_weight": m_weight,
            "clip_weight": c_weight,
            "classification": "Subject/Character",
            "primary_anchor": anchor or None,
            "target_box": target_box if isinstance(target_box, int) else "Reg",
            "inferred_family": target_lora_key,
        }

        if scope == "detailer":
            detailer_stack.append(entry)
            continue

        if scope == "global" or int(cast_count or 1) == 1:
            try:
                lora_sd = brb_mod.comfy.utils.load_torch_file(full_path, safe_load=True)
                model, clip = brb_mod.comfy.sd.load_lora_for_models(
                    model, clip, lora_sd, m_weight, c_weight
                )
                global_stack.append(entry)
                applied_names.append(clean_stem)
            except Exception as err:
                print(f"[The Big Red Button] Surgical Sweep warning: could not patch global LoRA '{clean_stem}': {err}")
        else:
            regional_stack.append(entry)
            applied_names.append(clean_stem)

    apply_regional_lora_weight_cap_to_stack(
        regional_stack,
        model_family=family_key or target_lora_key,
        mutate=True,
    )

    bus_loras = {
        "active_slot": "BRB_SURGICAL",
        "master_strength": 1.0,
        "target_lora_key": target_lora_key,
        "stack": global_stack,
        "regional_stack": regional_stack,
        "detailer_stack": detailer_stack,
        "selection_info": {"reason": "surgical_locked", "preferred_override": True},
    }
    brb_mod.SSG_BACKEND_BUS.setdefault(brb_mod.BRB_LANE, {})["loras"] = bus_loras
    return model, clip, applied_names, global_stack, regional_stack


def _infer_box_depth_and_z(prompt_text: str) -> tuple[str, int]:
    low = str(prompt_text or "").lower()
    if "in the background" in low:
        return "background", 3
    if "in the midground" in low:
        return "midground", 2
    return "foreground", 1


def _build_surgical_regional_structures(raw_boxes: list, regional_stack: list, global_pos: str):
    regional_lora_map = {}
    used_lora_indices = set()

    def _claim_lora_for_box(bid: int, box_prompt: str):
        for i, l_entry in enumerate(regional_stack or []):
            if i in used_lora_indices:
                continue
            if l_entry.get("target_box") == bid:
                used_lora_indices.add(i)
                return l_entry
        bp_low = str(box_prompt or "").lower()
        for i, l_entry in enumerate(regional_stack or []):
            if i in used_lora_indices:
                continue
            anc = str(l_entry.get("primary_anchor") or "").strip().lower()
            if anc and anc in bp_low:
                used_lora_indices.add(i)
                l_entry["target_box"] = bid
                return l_entry
        return None

    manifest_boxes = []
    regional_prompts = {}
    pass0_regional_prompts = {}
    unified_slots = {}

    for b in raw_boxes or []:
        bid = int(b["id"])
        coords = list(b.get("coords") or [0.0, 0.0, 1.0, 1.0])
        color = str(b.get("color") or "#FFFFFF").upper()
        b_prompt = str(b.get("prompt") or "").strip()
        depth_name, z_idx = _infer_box_depth_and_z(b_prompt)
        x1, y1, x2, y2 = (float(coords[0]), float(coords[1]), float(coords[2]), float(coords[3]))
        anchor_xy = [round((x1 + x2) * 0.5, 4), round(y1 + (y2 - y1) * 0.28, 4)]

        box_obj = {
            "id": bid,
            "index": bid,
            "color": color,
            "coords": coords,
            "anchor_xy": anchor_xy,
            "plane": depth_name,
            "depth": depth_name,
            "z_index": z_idx,
            "prompt": b_prompt,
            "compiled_prompt": b_prompt,
            "slot_style": "match_scene",
        }
        manifest_boxes.append(box_obj)
        regional_prompts[bid] = b_prompt
        pass0_regional_prompts[bid] = b_prompt

        matched_lora = _claim_lora_for_box(bid, b_prompt)
        if matched_lora is not None:
            regional_lora_map[bid] = matched_lora

        unified_slots[f"slot_{bid}"] = {
            "box_id": bid,
            "target_type": "regional_box",
            "anchor_xy": anchor_xy,
            "coords": coords,
            "depth": depth_name,
            "plane": depth_name,
            "z_index": z_idx,
            "slot_style": "match_scene",
            "is_2d_anime_slot": False,
            "prompt": b_prompt,
            "pass0_prompt": b_prompt,
            "lora": matched_lora,
            "has_character_lora": bool(matched_lora),
        }

    for i, l_entry in enumerate(regional_stack or []):
        if i in used_lora_indices:
            continue
        for b_obj in manifest_boxes:
            bid = int(b_obj["id"])
            if bid not in regional_lora_map:
                l_entry["target_box"] = bid
                regional_lora_map[bid] = l_entry
                unified_slots[f"slot_{bid}"]["lora"] = l_entry
                unified_slots[f"slot_{bid}"]["has_character_lora"] = True
                used_lora_indices.add(i)
                break

    unified_slots["slot_0"] = {
        "box_id": 0,
        "target_type": "global_canvas",
        "coords": [0.0, 0.0, 1.0, 1.0],
        "z_index": 0,
        "prompt": global_pos,
        "lora": None,
    }
    return manifest_boxes, regional_prompts, pass0_regional_prompts, regional_lora_map, unified_slots


def apply_surgical_prompt_overrides(
    cand: dict,
    clip,
    *,
    cast_count: int,
    aspect_target: str,
    theme_card: str,
    conditioning_dialect: str,
    overrides: dict,
    regional_stack: list,
):
    """
    Encode exact edited global_prompt / negative_prompt and populate Lane 99
    prompting telemetry (including edited regional_boxes, unified_slots,
    regional_lora_map, and rasterized regional_masks_tensor) for Hold My Beer.
    """
    brb_mod = _get_brb_module()
    core = brb_mod.ssg_prompt_core
    spec = cand["spec"]

    global_pos = str(overrides.get("global_prompt") or "")
    global_neg = str(overrides.get("negative_prompt") or "")
    exec_seed = int(overrides.get("seed") or 0)
    raw_boxes = list(overrides.get("regional_boxes") or [])

    (
        manifest_boxes,
        regional_prompts,
        pass0_regional_prompts,
        regional_lora_map,
        unified_slots,
    ) = _build_surgical_regional_structures(raw_boxes, regional_stack, global_pos)

    manifest = {
        "aspect_ratio": aspect_target,
        "count": len(manifest_boxes),
        "boxes": manifest_boxes,
    }
    regional_masks = core.rasterize_manifest_batch(
        manifest,
        width=1024,
        height=1024,
        aspect_ratio=aspect_target,
        apply_painter_subtraction=True,
    )

    positive = list(core.encode_text_safe(clip, global_pos))
    negative = list(core.encode_text_safe(clip, global_neg))

    cond_mode = str(getattr(spec, "conditioning_mode", "dual") or "dual").strip().upper()
    dialect = conditioning_dialect or str(getattr(spec, "prompt_dialect", "natural_prose") or "natural_prose")
    telemetry_envelope = {
        "node_id": "BRB_SURGICAL",
        "lane": brb_mod.BRB_LANE,
        "target_socket": brb_mod.BRB_SOCKET,
        "active_dialect": dialect,
        "positive_prompt": global_pos,
        "compiled_positive": global_pos,
        "negative_prompt": global_neg,
        "compiled_negative": global_neg,
        "cond_mode": cond_mode,
        "nag_override": False,
        "aspect_ratio": aspect_target,
        "rolled_theme": theme_card,
        "rolled_theme_label": theme_card,
        "regional_manifest": manifest,
        "regional_boxes": manifest_boxes,
        "regional_prompts": regional_prompts,
        "pass0_regional_prompts": pass0_regional_prompts,
        "regional_lora_stack": regional_stack,
        "regional_lora_map": regional_lora_map,
        "unified_slots": unified_slots,
        "slot_style_map": {int(b["id"]): "match_scene" for b in manifest_boxes},
        "has_2d_in_photo_mode": False,
        "character_lora_count": len(regional_lora_map),
        "distant_cast_fast_path": False,
        "skip_catfishin": True,
        "box_count": len(manifest_boxes),
        "is_armed": True,
        "cast_size": str(cast_count),
        "seed": exec_seed,
        "surgical_mode": True,
        "regional_masks_tensor": regional_masks,
    }
    core.update_bus_lane(brb_mod.BRB_LANE, "prompting", telemetry_envelope)
    return positive, negative, exec_seed, len(manifest_boxes)


def _run_surgical_pipeline_on_lane(
    node,
    cand: dict,
    job: dict,
    *,
    cast_count: int,
    aspect_target: str,
    target_w: int,
    target_h: int,
    exec_seed: int,
    overrides: dict,
    sweep_dir: str,
    sweep_diag: dict,
    t_start: float,
):
    brb_mod = _get_brb_module()
    family_key = cand["family_key"]
    clean_stem = cand["stem"]
    rng = random.Random(exec_seed)

    model = clip = vae = positive = negative = None
    sampled_image = _sampled_latent = None
    try:
        omnibus = brb_mod.mod_omnibus.SSGModelOmnibus()
        deck_cfg = json.dumps({"bus_lane": brb_mod.BRB_LANE, "target_model": family_key})
        model, clip, vae, _ = omnibus.load_model_pipeline(
            target_socket=brb_mod.BRB_SOCKET,
            model_name=cand["model_name"],
            clip_name1=cand["clip_name1"],
            clip_name2=cand["clip_name2"],
            clip_name3=cand["clip_name3"],
            vae_name=cand["vae_name"],
            deck_config=deck_cfg,
        )
        if model is None or clip is None or vae is None:
            raise RuntimeError(f"SSG Model Omnibus returned incomplete pipeline for '{clean_stem}'.")

        bus_model_info = brb_mod.SSG_BACKEND_BUS.get(brb_mod.BRB_LANE, {}).get("model")
        if isinstance(bus_model_info, dict):
            bus_model_info["creator_sampler_seeded"] = False

        model, clip, applied_loras, _global_stack, regional_stack = apply_surgical_locked_loras(
            cand, model, clip, cast_count, job.get("locked_loras") or []
        )
        lora_sel_info = {"reason": "surgical_locked", "preferred_override": True}
        lora_report = _format_sweep_lora_report(applied_loras, cast_count, selection_info=lora_sel_info)
        record_sweep_loras(brb_mod.BRB_LANE, applied_loras, cast_count, selection_info=lora_sel_info)

        positive, negative, exec_seed, box_count = apply_surgical_prompt_overrides(
            cand,
            clip,
            cast_count=cast_count,
            aspect_target=aspect_target,
            theme_card=str(job.get("theme_card") or ""),
            conditioning_dialect=str(job.get("conditioning_dialect") or ""),
            overrides=overrides,
            regional_stack=regional_stack,
        )
        cd_diag = sweep_diag.setdefault("cast_diagnostics", {})
        cd_diag["lip_service_cast_size"] = str(cast_count)
        cd_diag["lip_service_final_boxes"] = int(box_count)

        sampling_overrides = {
            "steps": overrides.get("steps"),
            "cfg": overrides.get("cfg"),
            "sampler_name": overrides.get("sampler_name"),
            "scheduler": overrides.get("scheduler"),
            "denoise": overrides.get("denoise", 1.0),
            "flowmatch_shift": overrides.get("flowmatch_shift"),
            "surgical_mode": True,
        }
        record_sweep_guardrail(
            brb_mod.BRB_LANE,
            "surgical_sweep",
            "surgical_override_active",
            f"Source={os.path.basename(str(job.get('source_sidecar') or ''))}; exact seed/sampler/prompt overrides applied.",
            kind="override",
        )

        sampled_image, _sampled_latent, _steps, _cfg, _sampler, _scheduler = node._run_step4_sample(
            cand, model, positive, negative, clip, vae, exec_seed,
            cast_count=cast_count, rng=rng,
            forced_resolution=(target_w, target_h), forced_aspect=aspect_target,
            sampling_overrides=sampling_overrides,
        )

        actual_w, actual_h = target_w, target_h
        if brb_mod.torch.is_tensor(sampled_image) and sampled_image.ndim == 4:
            actual_h, actual_w = int(sampled_image.shape[1]), int(sampled_image.shape[2])
        sweep_diag["actual_resolution"] = [actual_w, actual_h]

        elapsed = time.perf_counter() - t_start
        explicit_png = _next_session_filename(sweep_dir, clean_stem, cast_count)
        png_filename = node._save_stealth_png_and_sidecar(
            sampled_image, sweep_dir, clean_stem, elapsed,
            explicit_filename=explicit_png, is_matrix_sweep=True,
        )
        return png_filename, actual_w, actual_h, elapsed, lora_report
    finally:
        model = clip = vae = positive = negative = None
        sampled_image = _sampled_latent = None


def execute_surgical_sweep_job(node, plan: dict, jobs: list, job_idx: int):
    """
    Execute one queued Surgical Sweep job on Lane 99 honoring exact overrides while
    keeping locked model, theme card, cast count, and Character LoRAs intact.
    """
    brb_mod = _get_brb_module()
    t_start = time.perf_counter()
    job = jobs[job_idx]
    cand = node._build_sweep_runtime_candidate(job)
    family_key = cand["family_key"]
    clean_stem = cand["stem"]
    cast_count = max(1, int(job.get("cast_count") or 1))
    aspect_target = str(job.get("aspect_target") or ("9:16" if cast_count == 1 else "16:9")).strip()
    mode_slug = str(job.get("mode_slug") or ("solo_9x16" if cast_count == 1 else "4cast_16x9")).strip()
    run_index = int(job.get("run_index") or (job_idx + 1))
    overrides = dict(job.get("surgical_overrides") or {})

    target_w = max(64, int(overrides.get("width") or 1024))
    target_h = max(64, int(overrides.get("height") or 1024))
    raw_seed = overrides.get("seed")
    exec_seed = int(raw_seed if raw_seed is not None else random.SystemRandom().randint(1, (1 << 63) - 1))

    sweep_dir = str(plan.get("sweep_dir") or "").strip()
    sweep_subfolder = str(plan.get("sweep_subfolder") or "").strip()
    if not sweep_dir:
        raise RuntimeError("Surgical sweep plan is missing target 'sweep_dir'.")
    os.makedirs(sweep_dir, exist_ok=True)

    lora_report = "N/A (failed prior to LoRA casting)"
    png_filename = None

    compat_info = brb_mod._inspect_candidate_compatibility(cand["model_name"])
    if compat_info.get("compatible") is False:
        badge = str(compat_info.get("badge") or "INCOMPATIBLE").strip()
        reason = str(compat_info.get("reason") or "Flagged incompatible by SSG Model Omnibus.").strip()
        elapsed = time.perf_counter() - t_start
        job.update({
            "status": "SKIPPED",
            "resolution": f"{target_w}x{target_h}",
            "elapsed_seconds": round(elapsed, 2),
            "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "lora_report": "N/A (skipped incompatible model)",
            "error": f"[{badge}] {reason}"[:300],
        })
        node._finalize_matrix_sweep_job(plan, jobs, job_idx)
        return {"ui": {"images": [], "is_first_init": [False], "is_sweep": [True], "is_surgical": [True]}}

    cleanup_sweep_memory(brb_mod, label="surgical pre-job")
    try:
        with brb_mod._isolated_bus_lane_99():
            sweep_aborted = False
            sweep_diag = init_sweep_diagnostics(
                run_index=run_index,
                total_runs=len(jobs),
                family_key=family_key,
                model_stem=clean_stem,
                mode_slug=mode_slug,
                aspect_target=aspect_target,
                target_cast_count=cast_count,
                target_resolution=(target_w, target_h),
            )
            sweep_diag["surgical_mode"] = True
            sweep_diag["source_sidecar"] = str(job.get("source_sidecar") or "")
            brb_lane_bus = brb_mod.SSG_BACKEND_BUS.setdefault(brb_mod.BRB_LANE, {})
            brb_lane_bus["matrix_sweep"] = sweep_diag
            brb_lane_bus["is_matrix_sweep"] = True
            brb_lane_bus["is_surgical_sweep"] = True

            try:
                png_filename, actual_w, actual_h, elapsed, lora_report = _run_surgical_pipeline_on_lane(
                    node, cand, job,
                    cast_count=cast_count, aspect_target=aspect_target,
                    target_w=target_w, target_h=target_h, exec_seed=exec_seed,
                    overrides=overrides, sweep_dir=sweep_dir,
                    sweep_diag=sweep_diag, t_start=t_start,
                )
                job.update({
                    "status": "PASS",
                    "resolution": f"{actual_w}x{actual_h}",
                    "elapsed_seconds": round(elapsed, 2),
                    "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "lora_report": lora_report,
                    "output_filename": png_filename,
                    "error": "",
                })
            except Exception as err:
                interrupt_exc = getattr(brb_mod.mm, "InterruptProcessingException", None)
                if interrupt_exc is not None and isinstance(err, interrupt_exc):
                    sweep_aborted = True
                    plan["jobs"] = jobs
                    counts = _compute_matrix_sweep_counts(plan)
                    plan["completed_count"] = counts["completed"]
                    plan["passed_count"] = counts["passed"]
                    plan["failed_count"] = counts["failed"]
                    plan["skipped_count"] = counts["skipped"]
                    plan["status"] = "ABORTED"
                    plan["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    write_surgical_sweep_summary(plan)
                    _clear_sweep_plan()
                    _notify_matrix_sweep_summary(plan, cancelled=True)
                    raise
                elapsed = time.perf_counter() - t_start
                err_text = " ".join(str(err).split())[:300]
                print(
                    f"[The Big Red Button] Surgical Sweep FAIL [{run_index:02d}/{len(jobs)}] "
                    f"{family_key} ({mode_slug}) Model={clean_stem}: {err_text}"
                )
                job.update({
                    "status": "FAIL",
                    "resolution": f"{target_w}x{target_h}",
                    "elapsed_seconds": round(elapsed, 2),
                    "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "lora_report": lora_report,
                    "error": err_text,
                })
            finally:
                if not sweep_aborted:
                    node._finalize_matrix_sweep_job(plan, jobs, job_idx)
    finally:
        cleanup_sweep_memory(brb_mod, label="surgical post-job")

    ui_images = [{"filename": png_filename, "subfolder": sweep_subfolder, "type": "output"}] if png_filename else []
    return {"ui": {"images": ui_images, "is_first_init": [False], "is_sweep": [True], "is_surgical": [True]}}















