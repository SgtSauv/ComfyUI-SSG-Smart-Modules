# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/supervisor_inspection.py
# Status: SmartAssistantSupervisor mixin for lane exclusion, prompt
#         audit/enhance, YOLO person count, pin/Z-depth self-healing,
#         and Stage 1/2/3 VLM inspection gates.
# ==========================================================================

from __future__ import annotations

import copy
import gc
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    from ssg_prompt_core import SSG_BACKEND_BUS, parse_bus_lane
except ImportError:
    from data.core.ssg_prompt_core import SSG_BACKEND_BUS, parse_bus_lane

try:
    from ssg_model_matrix import get_model_family_spec
except ImportError:
    try:
        from data.core.ssg_model_matrix import get_model_family_spec
    except ImportError:
        def get_model_family_spec(_key):
            return None

from .assistant_helpers import (
    RECOMMENDED_OLLAMA_MODEL,
    STRICTNESS_THRESHOLDS,
    _BOORU_UNDERSCORE_RE,
    _PIN_MIN_SEPARATION,
    _SOLO_BLEED_RE,
    _WEIGHT_PAREN_RE,
    _apply_pin_xy_to_box,
    _depth_plane_from_rank,
    _depth_rank_from_box,
    _encode_rgb_np_to_b64_jpeg,
    _extract_json_object,
    _resolve_box_pin_xy,
    _set_box_depth_rank,
    _tensor_or_np_to_rgb_np,
    resolve_model_family_key,
)
from .model_router import resolve_remote_target
from .ollama_client import OllamaCpuClient


def _is_assistant_excluded_lane(lane: Any = None, telemetry: Optional[Dict[str, Any]] = None) -> bool:
    """
    Returns True whenever the target lane/context is an isolated Matrix Sweep
    (Lane 99) or carries an active Matrix Sweep flag on SSG_BACKEND_BUS or telemetry.
    Smart Assistant must never intercept, audit, retry, or alter Lane 99 / sweep runs.
    """
    if lane is not None:
        try:
            lane_int = parse_bus_lane(lane, default=1)
        except Exception:
            try:
                lane_int = int(lane)
            except Exception:
                lane_int = None
        if lane_int == 99:
            return True
        if lane_int is not None and isinstance(SSG_BACKEND_BUS, dict):
            lane_bus = SSG_BACKEND_BUS.get(lane_int)
            if isinstance(lane_bus, dict):
                sw = lane_bus.get("matrix_sweep")
                if isinstance(sw, dict) and sw.get("active") is True:
                    return True
                if lane_bus.get("is_matrix_sweep") is True or lane_bus.get("sweep_active") is True:
                    return True
    if isinstance(telemetry, dict):
        if telemetry.get("is_matrix_sweep") is True or telemetry.get("sweep_active") is True:
            return True
        sw_t = telemetry.get("matrix_sweep")
        if isinstance(sw_t, dict) and sw_t.get("active") is True:
            return True
        t_lane = telemetry.get("bus_lane") if telemetry.get("bus_lane") is not None else telemetry.get("lane")
        if t_lane is not None:
            try:
                if parse_bus_lane(t_lane, default=1) == 99:
                    return True
            except Exception:
                pass
    return False


class SupervisorInspectionMixin:
    """Prompt auditing/enhancement and Stage 1/2/3 YOLO/VLM inspection methods."""

    @staticmethod
    def _collect_expected_lora_triggers(bus_snap: Dict[str, Any]) -> Tuple[List[str], Dict[int, List[str]]]:
        g_trigs, r_trigs = [], {}
        for item in (bus_snap.get("lora_stack") or []):
            if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
                continue
            trigs = item.get("selected_triggers") or ([item["primary_anchor"]] if item.get("primary_anchor") else [])
            for t in (trigs if isinstance(trigs, list) else [trigs]):
                ts = str(t or "").strip()
                if ts and ts.lower() not in [x.lower() for x in g_trigs]:
                    g_trigs.append(ts)
        for item in (bus_snap.get("regional_lora_stack") or []):
            if not isinstance(item, dict) or item.get("enabled") is False or item.get("bypass") is True:
                continue
            try:
                bid = int(item.get("target_box", 0) or 0)
            except Exception:
                bid = 0
            if bid <= 0:
                continue
            trigs = item.get("selected_triggers") or ([item["primary_anchor"]] if item.get("primary_anchor") else [])
            bucket = r_trigs.setdefault(bid, [])
            for t in (trigs if isinstance(trigs, list) else [trigs]):
                ts = str(t or "").strip()
                if ts and ts.lower() not in [x.lower() for x in bucket]:
                    bucket.append(ts)
        return g_trigs, r_trigs

    def audit_or_enhance_prompt(
        self, lane: int = 1, positive_prompt: Optional[str] = None,
        regional_prompts: Optional[Dict[Any, str]] = None,
        telemetry: Optional[Dict[str, Any]] = None, force_mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not force_mode and _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
            return {"changed": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        cfg = self.get_config()
        if not force_mode and not self.is_active_and_armed:
            return {"changed": False, "bypassed": True, "reason": "inactive"}
        bus_snap = self.get_bus_snapshot(lane=lane)
        telem = telemetry if isinstance(telemetry, dict) else (SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {})
        gen_armed = bool(telem.get("is_armed", False) or telem.get("generator_armed", False) or bus_snap.get("generator_armed", False))
        mode = force_mode or cfg.get("prompt_enhance", "Audit & Fix")
        cur_pos = str(positive_prompt if positive_prompt is not None else (telem.get("positive_prompt") or bus_snap["positive_prompt"]) or "").strip()
        cur_reg = copy.deepcopy(regional_prompts if regional_prompts is not None else (telem.get("regional_prompts") or {}))

        if gen_armed:
            self.emit_event("PROMPT", "Lip Service Generator ARMED -> Prompt Enhance forced OFF (visual QC active).", lane=lane)
            return {"changed": False, "forced_off": True, "generator_armed": True, "mode": "Off", "positive_prompt": cur_pos, "regional_prompts": cur_reg, "notes": ["Generator Armed: Prompt Enhance forced OFF."]}
        if mode == "Off":
            return {"changed": False, "forced_off": False, "generator_armed": False, "mode": "Off", "positive_prompt": cur_pos, "regional_prompts": cur_reg, "notes": []}

        pos, reg_map, notes, orig_pos = cur_pos, cur_reg, [], cur_pos
        boxes = list(telem.get("regional_boxes") or bus_snap.get("regional_boxes") or [])
        bus_lane = SSG_BACKEND_BUS.get(int(lane), {}) if isinstance(SSG_BACKEND_BUS, dict) else {}
        family_key = resolve_model_family_key(
            raw_family=str(telem.get("family_key") or ""),
            model_hint=str(telem.get("model_name") or bus_snap.get("model_name") or ""),
            dialect_hint=str(telem.get("active_dialect") or bus_snap.get("dialect") or ""),
            bus_lane=bus_lane,
            telemetry=telem,
        )
        spec = get_model_family_spec(family_key)
        dialect = str(telem.get("active_dialect") or getattr(spec, "prompt_dialect", "") or bus_snap.get("dialect") or "prose").lower()
        is_dit = bool((spec is not None and not getattr(spec, "prompt_weighting_supported", True)) or any(k in family_key for k in ("flux", "sd3", "qwen", "krea", "z_image", "chroma", "hunyuan", "lumina", "sana", "moss", "ideogram")))

        if len(boxes) >= 2 and pos:
            cleaned = re.sub(r"\s*,\s*,+", ", ", _SOLO_BLEED_RE.sub("", pos).strip(" ,"))
            if cleaned != pos:
                pos = cleaned
                notes.append("Stripped global solo/1girl/1boy bleed.")
        if is_dit and pos:
            no_wt = _WEIGHT_PAREN_RE.sub(r"\1", pos)
            if no_wt != pos:
                pos = no_wt
                notes.append(f"Removed UNet weights for DiT '{family_key}'.")
            if "booru" not in dialect and "score" not in dialect:
                de_under = _BOORU_UNDERSCORE_RE.sub(lambda m: f"{m.group(1)} {m.group(2).replace('_', ' ')}", pos)
                if de_under != pos:
                    pos = de_under
                    notes.append("Normalized booru underscores for DiT prose.")

        g_trigs, r_trigs = self._collect_expected_lora_triggers(bus_snap)
        miss_g = [t for t in g_trigs if t.lower() not in pos.lower()]
        if miss_g:
            pos = (", ".join(miss_g) + (", " + pos if pos else "")).strip(" ,")
            notes.append(f"Restored global triggers: {', '.join(miss_g)}.")
        for bid, trigs in r_trigs.items():
            key = bid if bid in reg_map else str(bid)
            if key in reg_map:
                cur_r = str(reg_map[key] or "")
                miss_r = [t for t in trigs if t.lower() not in cur_r.lower()]
                if miss_r:
                    reg_map[key] = (", ".join(miss_r) + (", " + cur_r if cur_r else "")).strip(" ,")
                    notes.append(f"Restored Box {bid} triggers: {', '.join(miss_r)}.")
        if mode == "Enhance + Audit" and pos:
            enh = self._enhance_prompt_with_ollama_or_rules(pos, family_key, is_dit, cfg, dialect=dialect)
            if enh and enh != pos:
                pos = enh
                notes.append(f"Enhanced polish for {family_key}.")

        changed = (pos != orig_pos) or bool(notes)
        if changed:
            self.emit_event("PROMPT", f"[{mode}] " + " ".join(notes), lane=lane)
        return {"changed": changed, "forced_off": False, "generator_armed": False, "mode": mode, "family_key": family_key, "positive_prompt": pos, "regional_prompts": reg_map, "notes": notes}

    def _enhance_prompt_with_ollama_or_rules(
        self, prompt_text: str, family_key: str, is_dit: bool, cfg: Dict[str, Any], dialect: str = ""
    ) -> str:
        is_booru = (family_key == "illustrious") or any(tok in str(dialect or "").lower() for tok in ("danbooru", "booru"))
        style_hint = (
            "natural-prose DiT" if is_dit
            else ("Illustrious/Danbooru concise comma-separated tag" if is_booru else "UNet/SDXL tag+phrase")
        )
        sys_msg = (
            "You are an expert ComfyUI prompt director. Enhance the prompt with rich, cohesive "
            f"lighting, atmosphere, textures, spatial depth, and subject interaction suited for {style_hint} models ({family_key}). "
            + (
                "Write flowing natural-language prose sentences rather than stripping filler into a keyword soup. "
                if is_dit else ""
            )
            + "Fix obvious voice/STT typos (e.g., 'Boca' / 'boca' -> 'bokeh' in photography contexts). "
            "Do NOT include chip-controlled terms (`16x9`, `16:9`, `wide-angle`, `wide angle`, `135mm`, `telephoto`, etc.). "
            "Preserve all existing subjects, outfits, and LoRA triggers verbatim. Return ONLY the enhanced prompt."
        )
        msgs = [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt_text}]
        res: Optional[Dict[str, Any]] = None
        remote = resolve_remote_target(cfg)
        if remote is not None:
            res = OllamaCpuClient.chat(
                ollama_url=remote["ollama_url"],
                model_name=remote["model"],
                messages=msgs,
                ram_sweep=False,
                timeout=30.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                use_gpu=True,
                keep_alive=remote["keep_alive"],
                think=False,
                is_remote=True,
            )
        if not (res and res.get("ok") and res.get("content")):
            res = OllamaCpuClient.chat(
                ollama_url=cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=cfg.get("ollama_model", RECOMMENDED_OLLAMA_MODEL),
                messages=msgs,
                ram_sweep=bool(cfg.get("ram_sweep_enabled", True)),
                timeout=20.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                use_gpu=False,
                think=False,
                is_remote=False,
            )
        if res and res.get("ok") and res.get("content"):
            out = res["content"].strip().strip('"')
            if len(out) >= max(8, len(prompt_text) // 2):
                return out
        low = prompt_text.lower()
        adds = []
        if not any(k in low for k in ("lighting", "sunlight", "backlit", "rim light", "chiaroscuro", "neon")):
            adds.append("cinematic directional lighting with grounded contact shadows" if is_dit else "cinematic lighting, grounded shadows")
        if not any(k in low for k in ("lens", "mm", "depth of field", "bokeh", "camera", "angle")):
            adds.append("natural depth of field, cohesive ground plane perspective" if is_dit else "depth of field, natural perspective")
        return f"{prompt_text}, {', '.join(adds)}" if adds else prompt_text

    @staticmethod
    def _run_yolo_person_count(rgb_np: np.ndarray) -> Tuple[int, List[Dict[str, float]], float]:
        """Fast YOLO person detection using the best installed person segmenter."""
        t0 = time.perf_counter()
        if rgb_np is None:
            return 0, [], 0.0
        h, w = int(rgb_np.shape[0]), int(rgb_np.shape[1])
        try:
            from .. import hold_my_beer as hmb
            try:
                from ssg_weight_resolver import resolve_best_yolo
            except ImportError:
                from ...data.core.ssg_weight_resolver import resolve_best_yolo
            best_path = resolve_best_yolo(
                search_dirs=hmb.get_yolo_seg_search_dirs(),
                slot="person_seg",
                task="seg",
                require_task=True,
                module_key="smart_assistant",
                slot_key="person_seg",
            )
            best_name = os.path.basename(best_path) if best_path else None
            yolo_model = hmb.load_selected_yolo_seg(best_name) or hmb.load_selected_yolo_seg(None)
            if yolo_model is None:
                return -1, [], round((time.perf_counter() - t0) * 1000.0, 1)
            res = yolo_model.predict(rgb_np[:, :, ::-1], classes=[0], conf=0.35, verbose=False, device="cpu")
            bboxes: List[Dict[str, float]] = []
            if res and len(res) > 0 and getattr(res[0], "boxes", None) is not None:
                xyxy = res[0].boxes.xyxy.cpu().numpy()
                confs = res[0].boxes.conf.cpu().numpy() if getattr(res[0].boxes, "conf", None) is not None else None
                for idx, box in enumerate(xyxy):
                    x1, y1, x2, y2 = [float(v) for v in box[:4]]
                    nx1, ny1 = max(0.0, x1 / max(1, w)), max(0.0, y1 / max(1, h))
                    nx2, ny2 = min(1.0, x2 / max(1, w)), min(1.0, y2 / max(1, h))
                    if max(0.0, (nx2 - nx1) * (ny2 - ny1)) < 0.015:
                        continue
                    bboxes.append({
                        "x1": nx1, "y1": ny1, "x2": nx2, "y2": ny2,
                        "cx": 0.5 * (nx1 + nx2), "cy": 0.5 * (ny1 + ny2),
                        "h": ny2 - ny1, "w": nx2 - nx1,
                        "conf": float(confs[idx]) if confs is not None else 0.5,
                    })
            return len(bboxes), bboxes, round((time.perf_counter() - t0) * 1000.0, 1)
        except Exception:
            return -1, [], round((time.perf_counter() - t0) * 1000.0, 1)

    def self_heal_pins_and_zdepth(
        self, regional_boxes: List[Dict[str, Any]], detected_bboxes: List[Dict[str, float]], lane: int = 1
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        cfg = self.get_config()
        healed = copy.deepcopy(regional_boxes or [])
        actions: List[str] = []
        if len(healed) < 2:
            return healed, actions

        if cfg.get("enable_pin_auto_adjust", True):
            for i in range(len(healed)):
                for j in range(i + 1, len(healed)):
                    ax, ay = _resolve_box_pin_xy(healed[i])
                    bx, by = _resolve_box_pin_xy(healed[j])
                    dx, dy = bx - ax, by - ay
                    dist = (dx * dx + dy * dy) ** 0.5
                    if dist < _PIN_MIN_SEPARATION:
                        push = 0.5 * (_PIN_MIN_SEPARATION - dist + 0.04)
                        ux, uy = (1.0, 0.0) if (abs(dx) < 1e-4 and abs(dy) < 1e-4) else (dx / max(1e-4, dist), dy / max(1e-4, dist))
                        _apply_pin_xy_to_box(healed[i], ax - ux * push, ay - uy * push * 0.5)
                        _apply_pin_xy_to_box(healed[j], bx + ux * push, by + uy * push * 0.5)
                        actions.append(f"Nudged pins Box {healed[i].get('id', i + 1)}->{healed[i]['anchor_xy']} & Box {healed[j].get('id', j + 1)}->{healed[j]['anchor_xy']}")

        if cfg.get("enable_zdepth_auto_swap", True) and len(detected_bboxes) >= 2:
            matched, used_det = [], set()
            for idx, box in enumerate(healed):
                px, py = _resolve_box_pin_xy(box)
                best_k, best_d = None, 999.0
                for dk, det in enumerate(detected_bboxes):
                    if dk in used_det:
                        continue
                    d = abs(det["cx"] - px) + 0.35 * abs(det["cy"] - py)
                    if d < best_d:
                        best_d, best_k = d, dk
                if best_k is not None:
                    used_det.add(best_k)
                    matched.append((idx, box, detected_bboxes[best_k]))
            for a_i in range(len(matched)):
                for b_i in range(a_i + 1, len(matched)):
                    _, box_a, det_a = matched[a_i]
                    _, box_b, det_b = matched[b_i]
                    ra, rb = _depth_rank_from_box(box_a), _depth_rank_from_box(box_b)
                    if ra == rb:
                        continue
                    fg_b, fg_d, bg_b, bg_d = (box_a, det_a, box_b, det_b) if ra < rb else (box_b, det_b, box_a, det_a)
                    fg_r, bg_r = min(ra, rb), max(ra, rb)
                    if bg_d["h"] > fg_d["h"] * 1.22 and bg_d["y2"] > fg_d["y2"] + 0.05:
                        _set_box_depth_rank(fg_b, bg_r)
                        _set_box_depth_rank(bg_b, fg_r)
                        actions.append(
                            f"Swapped Z-depth Box {fg_b.get('id')} ({_depth_plane_from_rank(fg_r)}->{_depth_plane_from_rank(bg_r)}) "
                            f"with Box {bg_b.get('id')} ({_depth_plane_from_rank(bg_r)}->{_depth_plane_from_rank(fg_r)})"
                        )

        if actions:
            lane_p = SSG_BACKEND_BUS.setdefault(int(lane), {}).setdefault("prompting", {})
            if isinstance(lane_p, dict):
                lane_p["regional_boxes"] = healed
            self.emit_event("SELF-HEAL", " | ".join(actions), banner="SELF-HEALING PIN / Z-DEPTH...", level="warn", lane=lane)
        return healed, actions

    @staticmethod
    def _has_clean_pass0_geometry(
        det_count: int,
        target_cast: int,
        regional_boxes: List[Dict[str, Any]],
        detected_bboxes: List[Dict[str, float]],
        heal_actions: List[str],
    ) -> Tuple[bool, str]:
        """Returns (is_clean, reason) when YOLO confirms exact headcount and pin/Z-depth geometry has zero conflict."""
        if det_count < 0:
            return False, "yolo_unavailable"
        if heal_actions:
            return False, "geometry_healed"
        if target_cast > 0:
            if det_count != target_cast:
                return False, f"count_mismatch({det_count}!={target_cast})"
        elif det_count != 1:
            return False, f"auto_count({det_count})"

        boxes = regional_boxes or []
        if len(boxes) >= 2:
            for i in range(len(boxes)):
                ax, ay = _resolve_box_pin_xy(boxes[i])
                for j in range(i + 1, len(boxes)):
                    bx, by = _resolve_box_pin_xy(boxes[j])
                    if ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 < _PIN_MIN_SEPARATION:
                        return False, "pin_overlap"
            if len(detected_bboxes) >= 2:
                matched, used_det = [], set()
                for box in boxes:
                    px, py = _resolve_box_pin_xy(box)
                    best_k, best_d = None, 999.0
                    for dk, det in enumerate(detected_bboxes):
                        if dk in used_det:
                            continue
                        d = abs(det["cx"] - px) + 0.35 * abs(det["cy"] - py)
                        if d < best_d:
                            best_d, best_k = d, dk
                    if best_k is not None:
                        used_det.add(best_k)
                        matched.append((box, detected_bboxes[best_k]))
                for a_i in range(len(matched)):
                    for b_i in range(a_i + 1, len(matched)):
                        box_a, det_a = matched[a_i]
                        box_b, det_b = matched[b_i]
                        ra, rb = _depth_rank_from_box(box_a), _depth_rank_from_box(box_b)
                        if ra == rb:
                            continue
                        fg_d, bg_d = (det_a, det_b) if ra < rb else (det_b, det_a)
                        if bg_d["h"] > fg_d["h"] * 1.22 and bg_d["y2"] > fg_d["y2"] + 0.05:
                            return False, "zdepth_conflict"
        return True, "clean"

    def _run_vlm_audit(
        self, rgb_np: np.ndarray, stage_name: str, expected_cast: int, prompt_context: str, lane: int = 1
    ) -> Optional[Dict[str, Any]]:
        cfg = self.get_config()
        if not cfg.get("enable_vlm_secondary", True):
            return None
        b64_img = _encode_rgb_np_to_b64_jpeg(rgb_np, max_edge=512, quality=80)
        phys = (
            "CRITICAL PHYSICS/SANITY CHECK: Detect characters clipped waist-deep into ground/floor (stuck in a hole), "
            "impossible horizon/ground-plane clipping, floating disconnected limbs, merged torsos, extra/missing limbs, "
            "or wrong outfit/identity. Flag severe spatial absurdities even if textures look sharp."
            if cfg.get("enable_physics_sanity_check", True)
            else "Check headcount, anatomy, and prompt adherence."
        )
        rubric = (
            f"Inspect ComfyUI render at {stage_name}. Expected subjects: {expected_cast or 'auto'}. "
            f"Prompt: {prompt_context[:320] or '(none)'}.\n{phys}\nReturn JSON ONLY:\n"
            '{"passed":true,"score":8.0,"headcount":1,"severity":1,"ground_clipping":false,'
            '"floating_limbs":false,"merged_torsos":false,"outfit_mismatch":false,"physics_issues":[],'
            '"needs_face":true,"needs_hands":false,"needs_feet":false,"summary":"note"}'
        )
        msgs = [{"role": "user", "content": rubric, "images": [b64_img]}]
        res: Optional[Dict[str, Any]] = None
        remote = resolve_remote_target(cfg)
        if remote is not None:
            res = OllamaCpuClient.chat(
                ollama_url=remote["ollama_url"],
                model_name=remote["model"],
                messages=msgs,
                ram_sweep=False,
                timeout=45.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                response_format="json",
                use_gpu=True,
                keep_alive=remote["keep_alive"],
                think=False,
                is_remote=True,
            )
        if not (res and res.get("ok")):
            res = OllamaCpuClient.chat(
                ollama_url=cfg.get("ollama_url", "http://127.0.0.1:11434"),
                model_name=cfg.get("ollama_model", RECOMMENDED_OLLAMA_MODEL),
                messages=msgs,
                ram_sweep=bool(cfg.get("ram_sweep_enabled", True)),
                timeout=45.0,
                cpu_thread_mode=cfg.get("cpu_thread_mode", "physical"),
                num_ctx=4096,
                num_predict=512,
                response_format="json",
                use_gpu=False,
                think=False,
                is_remote=False,
            )
        if not res.get("ok"):
            self.emit_event("VLM", f"{stage_name} VLM skipped ({res.get('error')}).", lane=lane)
            return None
        parsed = _extract_json_object(res.get("content") or "")
        return parsed if isinstance(parsed, dict) else None

    def inspect_pass0(
        self, image: Any, expected_cast: int = 0, regional_boxes: Optional[List[Dict[str, Any]]] = None,
        prompt_text: str = "", seed: int = 0, attempt: int = 0, lane: int = 1,
    ) -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane):
            return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"passed": True, "should_retry": False, "healed_boxes": regional_boxes, "next_seed": seed}
        cfg = self.get_config()
        if attempt == 0:
            self.start_run_log(lane=lane)
        max_retries = max(1, min(5, int(cfg.get("max_retries", 3))))
        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        boxes = copy.deepcopy(regional_boxes or [])
        target_cast = int(expected_cast or len(boxes) or 0)
        effective_yolo_target = target_cast if target_cast > 0 else 1

        self.emit_event("PASS 0", f"Stage 1 audit (attempt {attempt + 1}/{max_retries}, expected={target_cast or 'auto(1)'}).", banner="STAGE 1: INSPECTING PASS 0...", level="inspect", lane=lane)
        det_count, det_bboxes, yolo_ms = self._run_yolo_person_count(rgb_np) if rgb_np is not None else (-1, [], 0.0)
        healed_boxes, heal_actions = self.self_heal_pins_and_zdepth(boxes, det_bboxes, lane=lane)

        if det_count >= 0 and (
            det_count < effective_yolo_target
            or (effective_yolo_target == 1 and det_count > 1)
        ):
            can_retry = (attempt + 1) < max_retries
            next_seed = (int(seed) + 7919 * (attempt + 1)) & 0x7FFFFFFFFFFFFFFF
            msg = f"YOLO detected {det_count}/{effective_yolo_target} person(s) in {yolo_ms:.0f}ms — skipping VLM."
            self.emit_event("PASS 0", msg + (" Re-rolling seed." if can_retry else " Max retries reached."), banner="SELF-HEALING PIN / Z-DEPTH..." if heal_actions else "STAGE 1: RE-ROLLING PASS 0...", level="warn", lane=lane)
            if cfg.get("ram_sweep_enabled", True):
                gc.collect()
            return {"passed": False, "should_retry": can_retry, "healed_boxes": healed_boxes, "next_seed": next_seed, "reason": msg, "yolo_count": det_count}

        is_clean_roll, clean_reason = self._has_clean_pass0_geometry(det_count, target_cast, healed_boxes, det_bboxes, heal_actions)
        if is_clean_roll:
            with self._lock:
                self._run_vlm_state[int(lane)] = {
                    "pass0_vlm_deferred": True,
                    "stage2_combined_done": False,
                    "stage2_clean": False,
                    "needs_detail": False,
                }
            exp_lbl = str(target_cast) if target_cast > 0 else "1"
            self.emit_event(
                "PASS 0",
                f"Clean roll (YOLO {det_count}/{exp_lbl}, pins/Z-depth clear, {yolo_ms:.0f}ms) — skipping Pass 0 VLM; deferring visual/physics/Catfishin' audit to combined post-render check.",
                banner=self._compute_idle_banner()[0],
                level="armed",
                lane=lane,
            )
            return {
                "passed": True,
                "should_retry": False,
                "healed_boxes": healed_boxes,
                "next_seed": seed,
                "heal_actions": heal_actions,
                "vlm_skipped": True,
                "vlm_deferred": True,
                "yolo_count": det_count,
            }

        vlm = self._run_vlm_audit(rgb_np, "Stage 1 (Pass 0)", target_cast, prompt_text, lane=lane) if rgb_np is not None else None
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("floating_limbs") or vlm.get("merged_torsos")))
            passed = bool(vlm.get("passed", True)) and (score >= thresh["min_score"]) and (sev <= thresh["max_severity"]) and (not hard_phys)
            summary = str(vlm.get("summary") or "VLM audit complete")
            if not passed:
                can_retry = (attempt + 1) < max_retries
                next_seed = (int(seed) + 104729 * (attempt + 1)) & 0x7FFFFFFFFFFFFFFF
                flags = [k for k in ("ground_clipping", "floating_limbs", "merged_torsos", "outfit_mismatch") if vlm.get(k)]
                reason = f"VLM rejected Pass 0 (score={score:.1f}, sev={sev}, flags={flags}): {summary}"
                self.emit_event("PASS 0", reason, banner="STAGE 1: PHYSICS/SANITY RETRY...", level="warn", lane=lane)
                return {"passed": False, "should_retry": can_retry, "healed_boxes": healed_boxes, "next_seed": next_seed, "reason": reason, "vlm": vlm}
            self.emit_event("PASS 0", f"Passed VLM gate (score={score:.1f}): {summary}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        else:
            self.emit_event("PASS 0", f"YOLO gate passed ({det_count if det_count >= 0 else 'N/A'} subject(s), {yolo_ms:.0f}ms).", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        return {"passed": True, "should_retry": False, "healed_boxes": healed_boxes, "next_seed": seed, "heal_actions": heal_actions}

    def inspect_pre_catfishin(
        self, image: Any, lane: int = 1, telemetry: Optional[Dict[str, Any]] = None,
        current_passes: Optional[Dict[str, bool]] = None,
    ) -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane, telemetry=telemetry):
            return {"abort": False, "pass_overrides": {}, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"abort": False, "pass_overrides": {}}
        cfg = self.get_config()
        depth = str(cfg.get("stage_depth", "Pass 0 + Detailer"))
        if depth == "Pass 0 Only":
            return {"abort": False, "pass_overrides": {}}

        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        if rgb_np is None:
            return {"abort": False, "pass_overrides": {}}

        telem = telemetry if isinstance(telemetry, dict) else (SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {})
        prompt_text = str(telem.get("positive_prompt") or "")
        expected_cast = len(telem.get("regional_boxes") or [])
        with self._lock:
            deferred = bool((self._run_vlm_state.get(int(lane)) or {}).get("pass0_vlm_deferred"))
        stage2_label = "Combined Post-Render (Sanity + Physics + Catfishin')" if deferred else "Stage 2 (Pre-Catfishin')"
        self.emit_event(
            "STAGE 2",
            "Combined post-render visual sanity + physics + Catfishin' routing audit..." if deferred else "Pre-Catfishin' anatomy & detailer routing audit...",
            banner="STAGE 2: COMBINED POST-RENDER AUDIT..." if deferred else "STAGE 2: PRE-CATFISHIN' AUDIT...",
            level="inspect",
            lane=lane,
        )

        vlm = self._run_vlm_audit(rgb_np, stage2_label, expected_cast, prompt_text, lane=lane)
        pass_overrides: Dict[str, bool] = {}
        stage2_clean = False
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("merged_torsos") or vlm.get("floating_limbs")))
            summary = str(vlm.get("summary") or "Stage 2 complete")
            if sev >= thresh["abort_stage2"] or (hard_phys and sev >= thresh["max_severity"]) or (deferred and (score < thresh["min_score"] or hard_phys)):
                reason = f"Severe Stage 2 anatomy/clipping failure (score={score:.1f}, sev={sev}): {summary}"
                self.emit_event("STAGE 2", reason + " -> Aborting before Catfishin'.", banner="STAGE 2: ABORT & RE-QUEUE", level="error", lane=lane)
                return {"abort": True, "reason": reason, "pass_overrides": {}, "vlm": vlm}
            stage2_clean = bool(vlm.get("passed", True)) and (score >= thresh["min_score"]) and (sev <= thresh["max_severity"]) and (not hard_phys)
            if cfg.get("enable_catfishin_auto_route", True):
                for pk, vk in (("face", "needs_face"), ("hands", "needs_hands"), ("feet", "needs_feet")):
                    if vk in vlm and isinstance(vlm[vk], bool):
                        pass_overrides[pk] = bool(vlm[vk])
                if pass_overrides:
                    SSG_BACKEND_BUS.setdefault(int(lane), {}).setdefault("detailers", {})["assistant_pass_overrides"] = dict(pass_overrides)
                    self.emit_event("STAGE 2", f"Auto-routed Catfishin' passes -> {pass_overrides}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
            with self._lock:
                run_st = self._run_vlm_state.setdefault(int(lane), {})
                run_st["stage2_combined_done"] = True
                run_st["stage2_clean"] = stage2_clean
                run_st["needs_detail"] = any(pass_overrides.values())
        else:
            self.emit_event("STAGE 2", "Pre-Catfishin' gate clear (keeping active detailer passes).", banner=self._compute_idle_banner()[0], level="armed", lane=lane)

        return {"abort": False, "pass_overrides": pass_overrides, "vlm": vlm}

    def inspect_pre_spit_shine(self, image: Any, lane: int = 1, target_scale: str = "2K") -> Dict[str, Any]:
        if _is_assistant_excluded_lane(lane=lane):
            return {"abort": False, "bypassed": True, "reason": "matrix_sweep_lane_excluded"}
        if not self.is_active_and_armed:
            return {"abort": False}
        cfg = self.get_config()
        if str(cfg.get("stage_depth", "")) != "Full Pipeline":
            return {"abort": False}

        with self._lock:
            run_st = dict(self._run_vlm_state.get(int(lane)) or {})
        if run_st.get("stage2_combined_done") and run_st.get("stage2_clean") and not run_st.get("needs_detail"):
            self.emit_event(
                "STAGE 3",
                f"Consolidated fast-path: combined post-render VLM already approved clean render -> cleared for {target_scale} upscale (0 extra VLM calls).",
                banner=self._compute_idle_banner()[0],
                level="armed",
                lane=lane,
            )
            return {"abort": False, "vlm_skipped": True}

        thresh = STRICTNESS_THRESHOLDS.get(cfg.get("strictness", "Balanced"), STRICTNESS_THRESHOLDS["Balanced"])
        rgb_np = _tensor_or_np_to_rgb_np(image)
        if rgb_np is None:
            return {"abort": False}

        telem = SSG_BACKEND_BUS.get(int(lane), {}).get("prompting", {}) or {}
        prompt_text = str(telem.get("positive_prompt") or "")
        expected_cast = len(telem.get("regional_boxes") or [])
        self.emit_event("STAGE 3", f"Pre-Spit Shine final QC before {target_scale} upscale...", banner="STAGE 3: PRE-SPIT SHINE QC...", level="inspect", lane=lane)

        vlm = self._run_vlm_audit(rgb_np, f"Stage 3 (Pre-Spit Shine {target_scale})", expected_cast, prompt_text, lane=lane)
        if vlm is not None:
            score = float(vlm.get("score", 8.0) or 8.0)
            sev = int(vlm.get("severity", 1) or 1)
            hard_phys = bool(cfg.get("enable_physics_sanity_check", True) and (vlm.get("ground_clipping") or vlm.get("floating_limbs") or vlm.get("merged_torsos")))
            summary = str(vlm.get("summary") or "Final QC complete")
            if score < thresh["min_score"] or sev >= thresh["abort_stage2"] or hard_phys:
                reason = f"Stage 3 Final QC rejected before {target_scale} upscale (score={score:.1f}, sev={sev}): {summary}"
                self.emit_event("STAGE 3", reason, banner="STAGE 3: FINAL QC ABORT", level="error", lane=lane)
                return {"abort": True, "reason": reason, "vlm": vlm}
            self.emit_event("STAGE 3", f"Final QC approved for {target_scale} upscale (score={score:.1f}): {summary}", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        else:
            self.emit_event("STAGE 3", f"Pre-Spit Shine gate clear for {target_scale} upscale.", banner=self._compute_idle_banner()[0], level="armed", lane=lane)
        return {"abort": False, "vlm": vlm}
