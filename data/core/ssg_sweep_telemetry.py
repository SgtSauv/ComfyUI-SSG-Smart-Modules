# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/ssg_sweep_telemetry.py
# Status: Sweep-Only Verbose Diagnostic Telemetry Collector & Sidecar Formatter
# ==========================================================================

from ssg_prompt_core import SSG_BACKEND_BUS

_MAX_EVENTS = 200


def init_sweep_diagnostics(
    *,
    run_index: int = 0,
    total_runs: int = 0,
    family_key: str = "",
    model_stem: str = "",
    mode_slug: str = "",
    aspect_target: str = "",
    target_cast_count: int = 1,
    target_resolution: tuple = None,
) -> dict:
    """Create a fresh Matrix Sweep diagnostic envelope attached to SSG_BACKEND_BUS[lane]."""
    tw, th = (0, 0)
    if target_resolution and len(target_resolution) == 2:
        tw, th = int(target_resolution[0]), int(target_resolution[1])
    return {
        "active": True,
        "run_index": int(run_index or 0),
        "total_runs": int(total_runs or 0),
        "family_key": str(family_key or ""),
        "model_stem": str(model_stem or ""),
        "mode_slug": str(mode_slug or ""),
        "aspect_target": str(aspect_target or ""),
        "target_cast_count": int(target_cast_count or 1),
        "target_resolution": [tw, th],
        "actual_resolution": None,
        "loras": {
            "requested_cast": int(target_cast_count or 1),
            "applied_count": 0,
            "applied_names": [],
            "fallback_dna_slots": int(target_cast_count or 1),
            "note": "",
            "selection_reason": "",
            "fallback_reason": "",
            "preferred_override": False,
            "preferred_count": 0,
            "pool_size": 0,
            "scored_pool_size": 0,
            "picked_details": [],
        },
        "sampling": {
            "requested": {},
            "effective": {},
            "regional_path": "none",
            "bucket": None,
            "bucket_label": "",
            "strategy": "",
            "v8_routing_mode": "",
            "has_2d_in_photo_mode": False,
            "proxy_pose_active": False,
            "distant_cast_fast_path": False,
            "passes": [],
            "fallbacks_retries": [],
            "patchers_applied": [],
            "segmentation": {
                "seg_ran": False,
                "tier": "not_run",
                "model_label": "",
                "target_box_count": 0,
                "detected_box_count": 0,
                "detected_box_ids": [],
                "missed_box_ids": [],
                "clamped_box_ids": [],
                "anime_tight_box_ids": [],
                "per_box_dilation": {},
            },
        },
        "guardrails": [],
        "smart_assistant": {
            "armed": False,
            "touched": False,
            "actions": [],
        },
        "cast_diagnostics": {
            "target_cast_count": int(target_cast_count or 1),
            "lora_count": 0,
            "lip_service_cast_size": None,
            "lip_service_final_boxes": None,
            "lip_service_max_safe_cast": None,
            "hmb_sorted_boxes": None,
            "hmb_lora_target_boxes": None,
            "pass0_detected_count": None,
            "pass0_detected_box_ids": [],
            "regional_passes_attempted": 0,
            "regional_passes_executed": 0,
            "dit_head_refiner_count": None,
            "dit_head_refiner_boxes": [],
            "dropped_slots": [],
            "mismatch_detected": False,
            "mismatch_summary": "",
        },
        "events": [],
    }


def get_sweep_diagnostics(lane=None, bus_payload=None):
    """Return active Matrix Sweep diagnostic dict for lane/bus, or None if not a sweep run."""
    if isinstance(bus_payload, dict):
        sw = bus_payload.get("matrix_sweep")
        if isinstance(sw, dict) and sw.get("active") is True:
            return sw
    if lane is not None:
        lane_dict = SSG_BACKEND_BUS.get(lane)
        if isinstance(lane_dict, dict):
            sw = lane_dict.get("matrix_sweep")
            if isinstance(sw, dict) and sw.get("active") is True:
                return sw
    return None


def is_matrix_sweep_lane(lane) -> bool:
    """Fast O(1) gate: True strictly while executing a Matrix Sweep job on `lane`."""
    return get_sweep_diagnostics(lane=lane) is not None


def _append_event(sw: dict, stage: str, message: str) -> None:
    events = sw.setdefault("events", [])
    if len(events) < _MAX_EVENTS:
        events.append({"stage": str(stage), "message": str(message)})


def record_sweep_guardrail(lane, stage: str, name: str, detail: str, kind: str = "guardrail") -> None:
    """Record a triggered guardrail, clamp, skip, or override (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    sw.setdefault("guardrails", []).append({
        "stage": str(stage),
        "kind": str(kind),
        "name": str(name),
        "detail": str(detail),
    })
    _append_event(sw, stage, f"[{kind}] {name}: {detail}")


def record_sweep_pass(lane, stage: str, status: str, detail: str = "", **extra) -> None:
    """Record a sampling/refinement pass taken or skipped (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    entry = {"stage": str(stage), "status": str(status), "detail": str(detail)}
    for k, v in extra.items():
        if v is not None:
            entry[str(k)] = v
    sw.setdefault("sampling", {}).setdefault("passes", []).append(entry)
    _append_event(sw, stage, f"[pass:{status}] {detail}" if detail else f"[pass:{status}]")


def record_sweep_fallback(lane, stage: str, kind: str, detail: str) -> None:
    """Record a fallback or retry executed during sampling/decode (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    sw.setdefault("sampling", {}).setdefault("fallbacks_retries", []).append({
        "stage": str(stage),
        "kind": str(kind),
        "detail": str(detail),
    })
    _append_event(sw, stage, f"[{kind}] {detail}")


def record_sweep_patcher(lane, label: str) -> None:
    """Record a model patcher applied in Hold My Beer (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    patchers = sw.setdefault("sampling", {}).setdefault("patchers_applied", [])
    text = str(label).strip()
    if text and text not in patchers:
        patchers.append(text)


def record_sweep_assistant(lane, *, armed: bool = None, stage: str = None, changed: bool = False, detail: str = "") -> None:
    """Record SSG Smart Assistant involvement (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    sa = sw.setdefault("smart_assistant", {"armed": False, "touched": False, "actions": []})
    if armed is not None:
        sa["armed"] = bool(armed)
    if stage:
        if changed:
            sa["touched"] = True
        sa.setdefault("actions", []).append({
            "stage": str(stage),
            "changed": bool(changed),
            "detail": str(detail),
        })
        _append_event(sw, f"smart_assistant.{stage}", f"changed={bool(changed)} {detail}".strip())


def record_sweep_cast_drop(lane, stage: str, reason: str, box_id=None) -> None:
    """Record a dropped character/slot with exact step and reason (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    cd = sw.setdefault("cast_diagnostics", {})
    cd.setdefault("dropped_slots", []).append({
        "stage": str(stage),
        "box_id": int(box_id) if box_id is not None else None,
        "reason": str(reason),
    })
    b_tag = f"Box {box_id}" if box_id is not None else "slot"
    _append_event(sw, stage, f"[cast_drop] {b_tag}: {reason}")

def record_sweep_loras(lane, applied_names: list, requested_cast: int, selection_info: dict = None) -> None:
    """Record LoRA casting outcome for the sweep run (sweep-only no-op otherwise)."""
    sw = get_sweep_diagnostics(lane=lane)
    if sw is None:
        return
    clean = [str(n).strip() for n in (applied_names or []) if str(n).strip()]
    req = max(1, int(requested_cast or 1))
    fb = max(0, req - len(clean))
    sel = selection_info if isinstance(selection_info, dict) else {}
    sel_reason = str(sel.get("reason") or "").strip()
    fb_reason = str(sel.get("fallback_reason") or "").strip()
    pool_size = int(sel.get("pool_size") or 0)
    scored_pool_size = int(sel.get("scored_pool_size") or 0)
    picked_details = list(sel.get("picked_details") or [])
    pref_count = int(sel.get("preferred_count") or 0)
    pref_override = bool(sel.get("preferred_override", False)) or (
        pref_count > 0
        or "preferred_override" in sel_reason
        or any(
            isinstance(pd, dict)
            and (bool(pd.get("preferred_override")) or str(pd.get("reason") or "") == "preferred_override")
            for pd in picked_details
        )
    )
    if pref_override and pref_count <= 0:
        pref_count = sum(
            1 for pd in picked_details
            if isinstance(pd, dict)
            and (bool(pd.get("preferred_override")) or str(pd.get("reason") or "") == "preferred_override")
        ) or len(clean)
    sw["loras"] = {
        "requested_cast": req,
        "applied_count": len(clean),
        "applied_names": clean,
        "fallback_dna_slots": fb,
        "note": (
            "all_dna_fallback"
            if not clean
            else (f"partial_dna_fallback({fb}_slots)" if fb > 0 else "full_lora_cast")
        ),
        "selection_reason": sel_reason,
        "fallback_reason": fb_reason,
        "preferred_override": pref_override,
        "preferred_count": pref_count,
        "pool_size": pool_size,
        "scored_pool_size": scored_pool_size,
        "picked_details": picked_details,
    }
    sw.setdefault("cast_diagnostics", {})["lora_count"] = len(clean)
    if sel_reason:
        ev_msg = f"reason={sel_reason} pool={scored_pool_size}/{pool_size}"
        if pref_override:
            ev_msg += f" preferred_override=True({pref_count}/{len(clean)})"
        if fb_reason:
            ev_msg += f" fallback={fb_reason}"
        _append_event(sw, "step2_cast_loras.selection", ev_msg)
    if pref_override:
        record_sweep_guardrail(
            lane,
            "step2_cast_loras",
            "preferred_override",
            f"Cast {pref_count}/{len(clean)} Character LoRA(s) from Matrix Sweep Character Preference override.",
            kind="override",
        )
    if fb > 0:
        record_sweep_guardrail(
            lane,
            "step2_cast_loras",
            "lora_dna_fallback",
            f"Only {len(clean)}/{req} Character LoRA(s) installed; {fb} slot(s) fell back to Build-a-Bae DNA / Stunt Double.",
            kind="fallback",
        )


def finalize_cast_diagnostics(sw: dict) -> dict:
    """Compute final mismatch flag and summary on `sw['cast_diagnostics']`."""
    cd = sw.setdefault("cast_diagnostics", {})
    target = int(cd.get("target_cast_count") or sw.get("target_cast_count") or 1)
    lip_boxes = cd.get("lip_service_final_boxes")
    hmb_boxes = cd.get("hmb_sorted_boxes")
    pass0_det = cd.get("pass0_detected_count")
    seg_info = (sw.get("sampling") or {}).get("segmentation") or {}
    seg_ran = bool(seg_info.get("seg_ran", False))
    dropped = list(cd.get("dropped_slots") or [])

    issues = []
    # For solo (target == 1), Lip Service legitimately places the subject on global Box 0 (0 regional boxes).
    if target >= 2:
        if lip_boxes is not None and int(lip_boxes) != target:
            issues.append(f"Lip Service built {lip_boxes}/{target} regional box(es)")
        if hmb_boxes is not None and int(hmb_boxes) != target:
            issues.append(f"HMB received {hmb_boxes}/{target} regional box(es)")
        if seg_ran and pass0_det is not None and int(pass0_det) < target:
            missed = seg_info.get("missed_box_ids") or []
            missed_str = f" (missed box IDs: {missed})" if missed else ""
            issues.append(f"Pass 0 segmentation detected {pass0_det}/{target} subject(s){missed_str}")
    if dropped:
        issues.append(f"{len(dropped)} slot drop event(s) recorded")

    cd["mismatch_detected"] = bool(issues)
    cd["mismatch_summary"] = "; ".join(issues) if issues else "OK (no cast-count mismatch or dropped slots detected)"
    return cd


def _fmt_params(d: dict) -> str:
    if not isinstance(d, dict) or not d:
        return "N/A"
    parts = []
    for k in ("steps", "cfg", "sampler", "scheduler", "denoise", "hires_scale", "width", "height"):
        if k in d and d[k] is not None:
            parts.append(f"{k}={d[k]}")
    return ", ".join(parts) if parts else "N/A"


def _format_sweep_sampler_and_guardrails(sw: dict) -> list:
    samp = sw.get("sampling") or {}
    seg = samp.get("segmentation") or {}
    guardrails = list(sw.get("guardrails") or [])
    passes = list(samp.get("passes") or [])
    retries = list(samp.get("fallbacks_retries") or [])
    patchers = list(samp.get("patchers_applied") or [])

    lines = [
        "-" * 64,
        "[1] Sampler / Hold My Beer Diagnostics:",
        f" Requested Params : {_fmt_params(samp.get('requested'))}",
        f" Effective Params : {_fmt_params(samp.get('effective'))}",
        f" Regional Routing : path={samp.get('regional_path', 'none')} | "
        f"bucket={samp.get('bucket', 'N/A')} ({samp.get('bucket_label', '')}) | "
        f"strategy={samp.get('strategy', '')} | v8_routing_mode={samp.get('v8_routing_mode', '')}",
        f" Special Flags    : 2d_in_photo={bool(samp.get('has_2d_in_photo_mode'))} | "
        f"proxy_pose={bool(samp.get('proxy_pose_active'))} | "
        f"distant_fast_path={bool(samp.get('distant_cast_fast_path'))}",
        f" Model Patchers   : {', '.join(patchers) if patchers else 'none'}",
        f" Pass Breakdown   : ({len(passes)} recorded)",
    ]
    if passes:
        for p in passes:
            p_stage = p.get("stage", "pass")
            p_stat = p.get("status", "UNKNOWN")
            p_det = p.get("detail", "")
            extra_kv = [
                f"{k}={v}" for k, v in p.items()
                if k not in ("stage", "status", "detail") and v not in (None, "", [], {})
            ]
            suffix = f" ({', '.join(extra_kv)})" if extra_kv else ""
            lines.append(f"   • [{p_stat}] {p_stage}: {p_det}{suffix}" if p_det else f"   • [{p_stat}] {p_stage}{suffix}")
    else:
        lines.append("   • none recorded")

    if seg.get("seg_ran"):
        lines.append(
            f" Segmentation     : tier={seg.get('tier', 'unknown')} ({seg.get('model_label', '')}) | "
            f"detected={seg.get('detected_box_count', 0)}/{seg.get('target_box_count', 0)} "
            f"ids={seg.get('detected_box_ids', [])} | missed={seg.get('missed_box_ids', [])} | "
            f"clamped={seg.get('clamped_box_ids', [])} | 2d_tight={seg.get('anime_tight_box_ids', [])}"
        )
        if seg.get("per_box_dilation"):
            lines.append(f" Per-Box Dilation : {seg.get('per_box_dilation')}")
    else:
        lines.append(f" Segmentation     : not run (tier={seg.get('tier', 'not_run')})")

    lines.append(f" Fallbacks/Retries: ({len(retries)} recorded)")
    if retries:
        for r in retries:
            lines.append(f"   • [{r.get('kind', 'fallback')}] {r.get('stage', '')}: {r.get('detail', '')}")
    else:
        lines.append("   • none")

    lines.extend(["-" * 64, f"[2] Guardrails, Clamps, Skips & Overrides ({len(guardrails)} recorded):"])
    if guardrails:
        for g in guardrails:
            lines.append(
                f"   • [{g.get('kind', 'guardrail').upper()}] {g.get('stage', '')} :: "
                f"{g.get('name', '')} -> {g.get('detail', '')}"
            )
    else:
        lines.append("   • none")
    return lines

def format_sweep_sidecar_section(sweep_data: dict) -> list:
    """Format the verbose Matrix Sweep diagnostic block appended ONLY to sweep sidecars."""
    if not isinstance(sweep_data, dict) or sweep_data.get("active") is not True:
        return []

    sw = sweep_data
    sa = sw.get("smart_assistant") or {}
    loras = sw.get("loras") or {}
    cd = finalize_cast_diagnostics(sw)

    t_res = sw.get("target_resolution") or [0, 0]
    a_res = sw.get("actual_resolution")
    res_line = f"{t_res[0]}x{t_res[1]}"
    if a_res and len(a_res) == 2:
        res_line += f" -> actual {a_res[0]}x{a_res[1]}"

    lines = [
        "=" * 64,
        "MATRIX SWEEP VERBOSE DIAGNOSTICS (SWEEP-ONLY)",
        "=" * 64,
        f"Sweep Job: [{int(sw.get('run_index') or 0):02d}/{int(sw.get('total_runs') or 0)}] "
        f"{sw.get('family_key', '')} | {sw.get('mode_slug', '')} | Aspect Target: {sw.get('aspect_target', '')}",
        f"Target Cast: {sw.get('target_cast_count', 1)} | Resolution: {res_line}",
        f"LoRA Casting: {loras.get('applied_count', 0)}/{loras.get('requested_cast', sw.get('target_cast_count', 1))} "
        f"({loras.get('note', 'unknown')}) | Fallback DNA Slots: {loras.get('fallback_dna_slots', 0)}",
    ]
    sel_reason = str(loras.get("selection_reason") or "").strip()
    if sel_reason:
        pool_sz = int(loras.get("pool_size") or 0)
        scored_sz = int(loras.get("scored_pool_size") or 0)
        cov_pct = (100.0 * scored_sz / pool_sz) if pool_sz > 0 else 0.0
        fb_reason = str(loras.get("fallback_reason") or "").strip()
        fb_suffix = f" ({fb_reason})" if fb_reason else ""
        pref_suffix = (
            f" | preferred_override=True ({int(loras.get('preferred_count') or 0)}/{int(loras.get('applied_count') or 0)})"
            if loras.get("preferred_override")
            else ""
        )
        lines.append(
            f"LoRA Selection: {sel_reason}{fb_suffix}{pref_suffix} | Pool: {scored_sz}/{pool_sz} scored ({cov_pct:.1f}%)"
        )
        for pd in list(loras.get("picked_details") or []):
            if not isinstance(pd, dict):
                continue
            p_name = str(pd.get("name") or "unknown")
            p_reason = str(pd.get("reason") or sel_reason)
            p_weight = float(pd.get("weight") or 0.0)
            p_share = float(pd.get("weight_share") or 0.0) * 100.0
            p_dl = int(pd.get("download_count") or 0)
            p_tu = int(pd.get("thumbs_up_count") or 0)
            p_fav = bool(pd.get("is_favorite", False))
            p_rat = float(pd.get("rating") or 0.0)
            rat_part = f" | rating={p_rat:.2f}" if p_rat > 0 else ""
            lines.append(
                f"   • {p_name}: reason={p_reason} | weight={p_weight:.2f} (share={p_share:.3f}%)"
                f" | dl={p_dl} | tu={p_tu}{rat_part} | fav={p_fav}"
            )
    lines.extend(_format_sweep_sampler_and_guardrails(sw))

    lines.extend(["-" * 64, "[3] Smart Assistant Involvement:"])
    sa_armed = bool(sa.get("armed", False))
    sa_touched = bool(sa.get("touched", False))
    sa_actions = list(sa.get("actions") or [])
    if not sa_armed and not sa_actions and not sa_touched:
        lines.append("   none (Smart Assistant disarmed)")
    elif not sa_touched and not sa_actions:
        lines.append("   none (Smart Assistant armed, no hooks invoked)")
    else:
        lines.append(f"   armed={sa_armed} | touched={sa_touched} | actions={len(sa_actions)}")
        if not sa_touched:
            lines.append("   summary: none (no prompt, parameter, or conditioning changes made)")
        for act in sa_actions:
            lines.append(f"   • [{act.get('stage', '')}] changed={bool(act.get('changed'))}: {act.get('detail', '')}")

    lines.extend([
        "-" * 64,
        "[4] Cast-Count Drop Diagnostics:",
        f" Status           : {'MISMATCH / DROP DETECTED' if cd.get('mismatch_detected') else 'MATCHED'}",
        f" Summary          : {cd.get('mismatch_summary', 'N/A')}",
        f" Counts           : target={cd.get('target_cast_count')} | loras={cd.get('lora_count')} | "
        f"lip_cast_size={cd.get('lip_service_cast_size')} | lip_boxes={cd.get('lip_service_final_boxes')} | "
        f"lip_max_safe={cd.get('lip_service_max_safe_cast')} | hmb_boxes={cd.get('hmb_sorted_boxes')} | "
        f"hmb_lora_targets={cd.get('hmb_lora_target_boxes')} | pass0_det={cd.get('pass0_detected_count')} | "
        f"reg_passes={cd.get('regional_passes_executed')}/{cd.get('regional_passes_attempted')} | "
        f"head_refiner={cd.get('dit_head_refiner_count')}",
    ])
    dropped = list(cd.get("dropped_slots") or [])
    if dropped:
        lines.append(f" Dropped Slots    : ({len(dropped)})")
        for d in dropped:
            b_str = f"Box {d['box_id']}" if d.get("box_id") is not None else "slot"
            lines.append(f"   • [{d.get('stage', '')}] {b_str}: {d.get('reason', '')}")
    else:
        lines.append(" Dropped Slots    : none")

    return lines


