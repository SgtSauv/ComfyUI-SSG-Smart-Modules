# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/money_shot.py
# Status: Self-Standing Utility Appliance (Non-Bus Transceiver) Direct SSG_BACKEND_BUS Highway Ingestion & Real-Time Telemetry
# ==========================================================================

import os
import re
import gc
import copy
import time
import json
import subprocess
from datetime import datetime
import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo
import torch
import folder_paths
from server import PromptServer
from aiohttp import web

from ssg_prompt_core import SSG_BACKEND_BUS, parse_bus_lane, unpack_image_batch
from ssg_sweep_telemetry import get_sweep_diagnostics, format_sweep_sidecar_section
try:
    from ssg_model_matrix import get_regional_bucket_info
except Exception:
    get_regional_bucket_info = None

_EMBEDDED_BULKY_KEYS = frozenset({
    "raw_json",
    "carousel_previews",
    "structured_triggers",
    "context_buckets",
    "virtual_lora_cards",
    "bus_telemetry",
})

_JSON_CONTAINER_KEYS = frozenset({
    "deck_config",
    "ssg_deck_config",
    "widgets_values",
    "properties",
})


def _trim_embedded_metadata_value(value, parse_json_strings=False):
    if isinstance(value, dict):
        active_slot_key = None
        if "active_slot" in value and isinstance(value.get("slots"), dict):
            cand_key = str(value["active_slot"])
            if cand_key in value["slots"]:
                active_slot_key = cand_key
            else:
                cand_upper = cand_key.strip().upper()
                for sk in value["slots"].keys():
                    if str(sk).strip().upper() == cand_upper:
                        active_slot_key = sk
                        break

        trimmed = {}
        for k, v in value.items():
            if k in _EMBEDDED_BULKY_KEYS:
                continue
            if k == "slots" and active_slot_key is not None and isinstance(v, dict):
                trimmed[k] = {
                    active_slot_key: _trim_embedded_metadata_value(
                        v[active_slot_key],
                        parse_json_strings=parse_json_strings,
                    )
                }
                continue
            child_parse = parse_json_strings or (k in _JSON_CONTAINER_KEYS)
            trimmed[k] = _trim_embedded_metadata_value(v, parse_json_strings=child_parse)
        return trimmed

    if isinstance(value, list):
        return [
            _trim_embedded_metadata_value(item, parse_json_strings=parse_json_strings)
            for item in value
        ]

    if isinstance(value, str) and parse_json_strings:
        stripped = value.strip()
        if len(stripped) >= 2 and stripped[0] == "{" and stripped[-1] == "}":
            try:
                parsed = json.loads(stripped)
            except Exception:
                return value
            if isinstance(parsed, dict):
                cleaned = _trim_embedded_metadata_value(parsed, parse_json_strings=True)
                return json.dumps(cleaned, separators=(",", ":"), ensure_ascii=False)
        return value

    return value


def _sanitize_embedded_workflow_metadata(prompt, extra_pnginfo):
    """
    Deep-copies prompt and extra_pnginfo and strips bulky cached sidecar/preview
    blobs and inactive bank slots from embedded copies without mutating live
    execution inputs.
    """
    clean_prompt = (
        _trim_embedded_metadata_value(copy.deepcopy(prompt))
        if prompt is not None
        else None
    )
    clean_extra = (
        _trim_embedded_metadata_value(copy.deepcopy(extra_pnginfo))
        if extra_pnginfo is not None
        else None
    )
    return clean_prompt, clean_extra

# ==========================================================================
# 1. STANDARDIZED SSG BUS SCHEMA CONTRACT
# ==========================================================================

SSG_BUS_SCHEMA = {
    "module_id": "ssg_module_money_shot",
    "display_name": "SSG Money Shot",
    "category": "SSG Network Logic/Modules",
    "is_bus_transceiver": False,
    "inputs": [
        {"name": "image", "type": "IMAGE"}
    ],
    "outputs": [
        {"name": "image", "type": "IMAGE", "fallback": "image"},
        {"name": "filename", "type": "STRING", "fallback": None}
    ]
}

# ==========================================================================
# 2. DIRECTORY EXPLORER ROUTE REGISTRATION
# ==========================================================================

@PromptServer.instance.routes.post("/ssg/open_output_folder")
async def open_output_folder_endpoint(request):
    try:
        body = await request.json()
        subfolder = body.get("subfolder", "").strip().strip('"').strip("'")
        output_dir = folder_paths.get_output_directory()
        target_dir = os.path.normpath(os.path.join(output_dir, subfolder))

        if not os.path.exists(target_dir):
            os.makedirs(target_dir, exist_ok=True)

        if os.name == "nt":
            os.startfile(target_dir)
        elif os.uname().sysname == "Darwin":
            subprocess.Popen(["open", target_dir])
        else:
            subprocess.Popen(["xdg-open", target_dir])

        return web.json_response({"status": "ok", "path": target_dir})
    except Exception as e:
        return web.json_response({"status": "error", "message": str(e)}, status=500)

# ==========================================================================
# 3. STANDALONE MODULE EXECUTION CONTROLLER
# ==========================================================================

class SSGMoneyShot:
    """
    SSG Money Shot
    Zero-wire image archival appliance supporting dynamic token injection (%model%, %counter%, %date%),
    multi-format encoding (PNG, WebP, JPEG), live hardware benchmark tracking, sidecar text reports,
    metadata scrubbing, and UI preview feedback.
    """
    def __init__(self):
        self.output_dir = folder_paths.get_output_directory()
        self.type = "output"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_socket": (["None"], {"default": "None"}),
                "deck_config": ("STRING", {"default": "{}"}),
            },
            "optional": {
                "image": ("IMAGE",),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
                "unique_id": "UNIQUE_ID"
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):
        return True

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "filename")
    FUNCTION = "save_image_pipeline"
    OUTPUT_NODE = True
    CATEGORY = "SSG Network Logic/Modules"

    def _find_money_shot_node_id(self, prompt, target_socket):
        if not prompt or not isinstance(prompt, dict):
            return None
        matched_fallback = None
        for n_id, n_data in prompt.items():
            if n_data.get("class_type") == "SSGMoneyShot":
                inputs = n_data.get("inputs", {})
                if target_socket and target_socket != "None":
                    if str(inputs.get("target_socket", "")).strip() == str(target_socket).strip():
                        return n_id
                if matched_fallback is None:
                    matched_fallback = n_id
        return matched_fallback

    def _trace_active_pipeline(self, prompt, money_node_id):
        """
        Traces backward through the physical execution graph to extract authoritative,
        non-cached hardware ground truth for active nodes, model checkpoints, and LoRAs.
        """
        analysis = {
            "active_model": None,
            "lora_stack": [],
            "regional_lora_stack": [],
            "catfish_node": None,
            "catfish_active": False,
            "spitshine_node": None,
            "sampler_node": None,
            "omnibus_node": None,
            "lora_node": None
        }

        if not prompt or not isinstance(prompt, dict) or not money_node_id:
            return analysis

        visited_image = set()
        visited_model = set()

        def trace_image_upstream(node_id):
            if not node_id or node_id in visited_image or node_id not in prompt:
                return
            visited_image.add(node_id)
            node_data = prompt[node_id]
            class_type = str(node_data.get("class_type", ""))
            inputs = node_data.get("inputs", {})

            if class_type == "SSGCatfishin" and not analysis["catfish_node"]:
                analysis["catfish_node"] = node_data
                raw_bypass = inputs.get("bypass", False)
                analysis["catfish_active"] = str(raw_bypass).strip().lower() not in ("true", "1")

            if ("SpitShine" in class_type or "spit_shine" in class_type.lower()) and not analysis["spitshine_node"]:
                analysis["spitshine_node"] = node_data

            if ("HoldMyBeer" in class_type or "KSampler" in class_type or "sampler" in class_type.lower()) and not analysis["sampler_node"]:
                analysis["sampler_node"] = node_data

            for param_name, link in inputs.items():
                if isinstance(link, list) and len(link) >= 1:
                    upstream_id = str(link[0])
                    trace_image_upstream(upstream_id)

        money_inputs = prompt.get(money_node_id, {}).get("inputs", {})
        if "image" in money_inputs and isinstance(money_inputs["image"], list):
            trace_image_upstream(str(money_inputs["image"][0]))

        model_start_id = None
        if analysis["sampler_node"]:
            s_inputs = analysis["sampler_node"].get("inputs", {})
            if "model" in s_inputs and isinstance(s_inputs["model"], list):
                model_start_id = str(s_inputs["model"][0])
        elif analysis["catfish_node"]:
            c_inputs = analysis["catfish_node"].get("inputs", {})
            if "model" in c_inputs and isinstance(c_inputs["model"], list):
                model_start_id = str(c_inputs["model"][0])

        def trace_model_upstream(node_id):
            if not node_id or node_id in visited_model or node_id not in prompt:
                return
            visited_model.add(node_id)
            node_data = prompt[node_id]
            class_type = str(node_data.get("class_type", ""))
            inputs = node_data.get("inputs", {})

            if "ModelOmnibus" in class_type and not analysis["omnibus_node"]:
                analysis["omnibus_node"] = node_data

            if "LoraToolbox" in class_type and not analysis["lora_node"]:
                analysis["lora_node"] = node_data
                cfg_raw = inputs.get("deck_config", "{}")
                try:
                    cfg_dict = json.loads(cfg_raw) if isinstance(cfg_raw, str) else cfg_raw
                    if not isinstance(cfg_dict, dict):
                        cfg_dict = {}
                    active_slot = str(cfg_dict.get("active_slot", "A"))
                    slots_block = cfg_dict.get("slots")

                    global_to_parse = []
                    regional_to_parse = []

                    if isinstance(slots_block, dict) and active_slot in slots_block:
                        active_bank = slots_block[active_slot]
                        if isinstance(active_bank, dict):
                            if "global_loras" in active_bank or "regional_loras" in active_bank:
                                global_to_parse = active_bank.get("global_loras") or []
                                regional_to_parse = active_bank.get("regional_loras") or []
                            else:
                                global_to_parse = active_bank.get("loras") or []
                    elif isinstance(slots_block, list):
                        global_to_parse = slots_block
                    elif "global_loras" in cfg_dict or "regional_loras" in cfg_dict:
                        global_to_parse = cfg_dict.get("global_loras") or []
                        regional_to_parse = cfg_dict.get("regional_loras") or []
                    else:
                        global_to_parse = cfg_dict.get("loras") or []

                    def _parse_lora_entries(entries):
                        parsed = []
                        if not isinstance(entries, list):
                            return parsed
                        for s in entries:
                            if not isinstance(s, dict) or not s.get("enabled", True):
                                continue
                            lora_raw_name = s.get("name") or s.get("lora_name")
                            if lora_raw_name and lora_raw_name != "None":
                                cleaned_name = os.path.splitext(os.path.basename(str(lora_raw_name)))[0]
                                item = {
                                    "name": cleaned_name,
                                    "model_weight": float(s.get("model_weight", s.get("str", 1.0))),
                                    "clip_weight": float(s.get("clip_weight", s.get("clip", 1.0))),
                                    "primary_anchor": s.get("primary_anchor")
                                }
                                if s.get("target_box") is not None:
                                    item["target_box"] = s.get("target_box")
                                parsed.append(item)
                        return parsed

                    parsed_globals = _parse_lora_entries(global_to_parse)
                    parsed_regionals = _parse_lora_entries(regional_to_parse)
                    # Append globals reversed so final analysis["lora_stack"].reverse() preserves stack order
                    analysis["lora_stack"].extend(reversed(parsed_globals))
                    analysis["regional_lora_stack"].extend(parsed_regionals)
                except Exception:
                    pass

            if "lora" in class_type.lower() and not analysis["lora_node"]:
                l_name = inputs.get("lora_name")
                if l_name:
                    cleaned_name = os.path.splitext(os.path.basename(str(l_name)))[0]
                    weight_m = float(inputs.get("strength_model", inputs.get("model_weight", 1.0)))
                    weight_c = float(inputs.get("strength_clip", inputs.get("clip_weight", 1.0)))
                    analysis["lora_stack"].append({
                        "name": cleaned_name,
                        "model_weight": weight_m,
                        "clip_weight": weight_c
                    })

            for key in ["ckpt_name", "unet_name", "model_name"]:
                if key in inputs and not analysis["active_model"]:
                    val = str(inputs[key])
                    if val.lower().endswith((".safetensors", ".ckpt", ".sft", ".pt", ".gguf")):
                        analysis["active_model"] = os.path.splitext(os.path.basename(val))[0]

            for param_name in ["model", "unet"]:
                if param_name in inputs and isinstance(inputs[param_name], list) and len(inputs[param_name]) >= 1:
                    trace_model_upstream(str(inputs[param_name][0]))

        if model_start_id:
            trace_model_upstream(model_start_id)

        analysis["lora_stack"].reverse()
        return analysis

    def _extract_model_name(self, prompt, extra_pnginfo):
        if prompt and isinstance(prompt, dict):
            for node_id, node_data in prompt.items():
                class_type = node_data.get("class_type", "")
                inputs = node_data.get("inputs", {})
                if "ckpt_name" in inputs:
                    return os.path.splitext(os.path.basename(str(inputs["ckpt_name"])))[0]
                if "unet_name" in inputs:
                    return os.path.splitext(os.path.basename(str(inputs["unet_name"])))[0]
                if "model_name" in inputs and "upscale" not in class_type.lower():
                    return os.path.splitext(os.path.basename(str(inputs["model_name"])))[0]

        if extra_pnginfo and isinstance(extra_pnginfo, dict):
            workflow = extra_pnginfo.get("workflow", {})
            nodes = workflow.get("nodes", [])
            for n in nodes:
                title = str(n.get("title", "")).lower()
                n_type = str(n.get("type", "")).lower()
                if "omnibus" in title or "model" in title or "loader" in n_type:
                    widgets = n.get("widgets_values", [])
                    for w in widgets:
                        if isinstance(w, str) and w.lower().endswith((".safetensors", ".ckpt", ".sft", ".gguf")):
                            return os.path.splitext(os.path.basename(w))[0]

        return "Standard"

    def _resolve_tokens(self, pattern: str, model_name: str, counter: int = None) -> str:
        now = datetime.now()
        token_map = {
            "%date:yyyy-MM-dd%": now.strftime("%Y-%m-%d"),
            "%date:yyyyMMdd%": now.strftime("%Y%m%d"),
            "%date:yyyy-MM%": now.strftime("%Y-%m"),
            "%date:dd%": now.strftime("%d"),
            "%date:yyyyMMdd_HHmmss%": now.strftime("%Y%m%d_%H%M%S"),
            "%date:HHmmss%": now.strftime("%H%M%S"),
            "%model%": model_name
        }

        formatted = pattern
        for token, val in token_map.items():
            formatted = formatted.replace(token, val)

        if counter is not None:
            def replace_counter(match):
                padding_str = match.group(1)
                padding = int(padding_str) if padding_str else 5
                return f"{counter:0{padding}d}"
            formatted = re.sub(r"%counter(?::(\d+))?%", replace_counter, formatted)

        return formatted

    def _build_sidecar_report(self, image_shape, fallback_model_name, render_seconds, file_name, bus_payload=None, prompt=None, extra_pnginfo=None, lane=1, target_socket="None", include_sweep_diagnostics=False):
        """Builds an executive generation report consuming full SSG highway telemetry and live execution graph truth."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if len(image_shape) == 3:
            h, w = image_shape[0], image_shape[1]
        elif len(image_shape) >= 4:
            h, w = image_shape[-3], image_shape[-2]
        else:
            h, w = 512, 512

        bus = bus_payload if isinstance(bus_payload, dict) else {}
        backend_lane = SSG_BACKEND_BUS.get(lane, {})

        money_node_id = self._find_money_shot_node_id(prompt, target_socket)
        live_trace = self._trace_active_pipeline(prompt, money_node_id)

        # ── 1. INVERTED PRECEDENCE: LIVE BACKEND HIGHWAY OVER STATIC FRONTEND SNAPSHOT ──
        model_telem = backend_lane.get("model", {}) or bus.get("model", {})
        sampling_telem = backend_lane.get("sampling", {}) or bus.get("sampling", {})
        prompting_telem = backend_lane.get("prompting", {}) or bus.get("prompting", {})
        loras_telem = backend_lane.get("loras", {}) or bus.get("loras", {})
        ip_adapter_telem = backend_lane.get("ip_adapter", {}) or bus.get("ip_adapter", {})
        cn_telem = backend_lane.get("controlnet", {}) or bus.get("controlnet", {})
        detailers_telem = backend_lane.get("detailers", {}) or bus.get("detailers", {})

        display_model = live_trace["active_model"] or model_telem.get("banner_text") or fallback_model_name
        arch_family = model_telem.get("family_key", "Standard")

        # ── 2. SEED & SAMPLING GROUND TRUTH RESOLUTION ──
        seed_val = sampling_telem.get("seed", prompting_telem.get("seed", "N/A"))
        steps_val = sampling_telem.get("steps", "N/A")
        cfg_val = sampling_telem.get("cfg_scale", "N/A")
        sampler_val = sampling_telem.get("sampler_name", "N/A")
        scheduler_val = sampling_telem.get("scheduler", "N/A")
        denoise_val = sampling_telem.get("denoise", 1.0)
        hires_scale = sampling_telem.get("hires_scale", "OFF")

        # Fallback to upstream sampler node inputs directly if bus lane wasn't populated
        if seed_val == "N/A" and live_trace["sampler_node"]:
            s_inp = live_trace["sampler_node"].get("inputs", {})
            if "seed" in s_inp:
                seed_val = s_inp["seed"]
            if "steps" in s_inp:
                steps_val = s_inp["steps"]
            if "cfg" in s_inp:
                cfg_val = s_inp["cfg"]
            if "sampler_name" in s_inp:
                sampler_val = s_inp["sampler_name"]
            if "scheduler" in s_inp:
                scheduler_val = s_inp["scheduler"]
            if "denoise" in s_inp:
                denoise_val = s_inp["denoise"]
            if "hires_scale" in s_inp:
                hires_scale = s_inp["hires_scale"]

        if seed_val == "N/A" and prompt and isinstance(prompt, dict):
            for _, nd in prompt.items():
                inp = nd.get("inputs", {})
                if "seed" in inp and seed_val == "N/A":
                    seed_val = inp["seed"]
                if "steps" in inp and steps_val == "N/A":
                    steps_val = inp["steps"]
                if "cfg" in inp and cfg_val == "N/A":
                    cfg_val = inp["cfg"]
                if "sampler_name" in inp and sampler_val == "N/A":
                    sampler_val = inp["sampler_name"]
                if "scheduler" in inp and scheduler_val == "N/A":
                    scheduler_val = inp["scheduler"]

        pos_prompt = (
            prompting_telem.get("positive_prompt") or
            prompting_telem.get("compiled_positive") or
            ""
        )
        neg_prompt = (
            prompting_telem.get("negative_prompt") or
            prompting_telem.get("compiled_negative") or
            ""
        )
        dialect_tag = (
            prompting_telem.get("active_dialect") or
            bus.get("prompting", {}).get("active_dialect") or
            "prose"
        )
        rolled_theme_label = (
            prompting_telem.get("rolled_theme_label") or
            prompting_telem.get("rolled_theme") or
            bus.get("prompting", {}).get("rolled_theme_label") or
            bus.get("prompting", {}).get("rolled_theme") or
            ""
        )

        if not pos_prompt and prompt and isinstance(prompt, dict):
            for _, nd in prompt.items():
                inp = nd.get("inputs", {})
                class_type = nd.get("class_type", "")

                if "SSGLipService" in class_type or "lip_service" in class_type.lower():
                    cfg_raw = inp.get("deck_config", "{}")
                    try:
                        cfg_dict = json.loads(cfg_raw) if isinstance(cfg_raw, str) else cfg_raw
                        curr = cfg_dict.get("current", {})
                        if curr.get("positive_text") and not pos_prompt:
                            pos_prompt = str(curr["positive_text"])
                        if curr.get("negative_text") and not neg_prompt:
                            neg_prompt = str(curr["negative_text"])
                        if not rolled_theme_label:
                            c_state = curr.get("chip_state", {})
                            rolled_theme_label = c_state.get("rolled_theme_label") or c_state.get("rolled_theme") or ""
                    except Exception:
                        pass

                if "positive_prompt" in inp and not pos_prompt:
                    candidate = str(inp["positive_prompt"]).strip()
                    if candidate:
                        pos_prompt = candidate
                if "negative_prompt" in inp and not neg_prompt:
                    candidate = str(inp["negative_prompt"]).strip()
                    if candidate:
                        neg_prompt = candidate

                if "text" in inp:
                    txt = str(inp["text"]).strip()
                    if txt:
                        if not pos_prompt:
                            pos_prompt = txt
                        elif not neg_prompt and txt != pos_prompt:
                            neg_prompt = txt

        report = [
            "=" * 64,
            "SSG SMART MODULES: EXECUTIVE GENERATION REPORT",
            "=" * 64,
            f"File Name: {file_name}",
            f"Timestamp: {now}",
            f"Stage Duration: {render_seconds:.2f}s (In-Memory Stage)",
            f"Active Model: {display_model}",
            f"Architecture: {arch_family.upper()}",
            f"Output Size: {w} x {h}",
            "-" * 64,
            f"Seed: {seed_val}",
            f"Steps: {steps_val}",
            f"CFG Scale: {cfg_val}",
            f"Sampler: {sampler_val}",
            f"Scheduler: {scheduler_val}",
            f"Base Denoise: {denoise_val}",
            f"Two-Pass Hi-Res: {hires_scale}",
        ]

        # Append DiT & Native Guidance Telemetry when active
        flow_shift_val = float(sampling_telem.get("flowmatch_shift", 0.0) or 0.0)
        emb_guid_val = float(sampling_telem.get("embedded_guidance", 0.0) or 0.0)
        pag_val = float(sampling_telem.get("pag_scale", 0.0) or 0.0)
        nag_on = bool(sampling_telem.get("nag_enabled", False))
        neg_zeroed = bool(sampling_telem.get("negative_zeroed", False))

        if flow_shift_val > 0.0:
            report.append(f"FlowMatch Shift: {flow_shift_val:.2f}")
        if emb_guid_val > 0.0:
            report.append(f"Embedded Guidance: {emb_guid_val:.2f}")
        if pag_val > 0.0:
            report.append(f"PAG Scale: {pag_val:.2f}")
        if nag_on:
            nag_sc = float(sampling_telem.get("nag_scale", 5.0) or 5.0)
            nag_al = float(sampling_telem.get("nag_alpha", 0.25) or 0.25)
            nag_ta = float(sampling_telem.get("nag_tau", 2.5) or 2.5)
            report.append(f"NAG Guidance: ACTIVE (Scale: {nag_sc:.1f} | Alpha: {nag_al:.2f} | Tau: {nag_ta:.1f})")
        if neg_zeroed:
            _arch_l = str(arch_family or "").strip().lower()
            _is_unet_single = False
            if callable(get_regional_bucket_info):
                try:
                    _binfo = get_regional_bucket_info(_arch_l)
                    _is_unet_single = bool(_binfo.get("is_unet", False))
                except Exception:
                    _is_unet_single = False
            if not _is_unet_single:
                _is_unet_single = _arch_l.startswith(("sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors"))
            _cond_arch_label = "Single-Cond Distilled UNet" if _is_unet_single else "Single-Cond DiT"
            report.append(f"Negative Conditioning: Auto-Zeroed ({_cond_arch_label})")

        report.extend([
            "-" * 64,
            f"Conditioning Dialect: {dialect_tag}",
            f"Active Theme Card: {rolled_theme_label if rolled_theme_label else '(None / Manual Mode)'}",
            "Positive Conditioning Prompt:",
            f"{pos_prompt if pos_prompt else '(Embedded in graph nodes)'}",
            "-" * 64,
            "Negative Conditioning Constraints:",
            f"{neg_prompt if neg_prompt else '(None specified)'}",
        ])

        # Collect Global LoRAs
        active_loras = list(live_trace.get("lora_stack") or [])
        if not active_loras and loras_telem.get("stack"):
            active_loras = list(loras_telem.get("stack", []))

        # Collect Regional Character LoRAs
        regional_loras = list(loras_telem.get("regional_stack") or [])
        if not regional_loras and prompting_telem.get("regional_lora_map"):
            regional_loras = list(prompting_telem.get("regional_lora_map", {}).values())
        if not regional_loras and live_trace.get("regional_lora_stack"):
            regional_loras = list(live_trace.get("regional_lora_stack") or [])

        # Collect Detailer LoRAs (Catfishin' Isolated Stack)
        detailer_loras = list(loras_telem.get("detailer_stack") or [])

        report.append("-" * 64)
        report.append("Active LoRA Stack:")
        if active_loras or regional_loras or detailer_loras:
            slot_counter = 1
            for item in active_loras:
                l_name = item.get("name", "Unknown")
                l_weight = float(item.get("model_weight", 1.0))
                l_anchor = item.get("primary_anchor")
                anchor_str = f" [Anchor: {l_anchor}]" if l_anchor else ""
                report.append(f" [{slot_counter}] [Global] {l_name} (Weight: {l_weight:.2f}){anchor_str}")
                slot_counter += 1

            for item in regional_loras:
                l_name = item.get("name", "Unknown")
                l_weight = float(item.get("model_weight", 1.0))
                l_anchor = item.get("primary_anchor")
                t_box = item.get("target_box", "Reg")
                anchor_str = f" [Anchor: {l_anchor}]" if l_anchor else ""
                report.append(f" [{slot_counter}] [Region {t_box}] {l_name} (Weight: {l_weight:.2f}){anchor_str}")
                slot_counter += 1

            for item in detailer_loras:
                l_name = item.get("name", "Unknown")
                l_weight = float(item.get("model_weight", 1.0))
                l_anchor = item.get("primary_anchor")
                anchor_str = f" [Anchor: {l_anchor}]" if l_anchor else ""
                report.append(f" [{slot_counter}] [Detailer] {l_name} (Weight: {l_weight:.2f}){anchor_str}")
                slot_counter += 1
        else:
            report.append(" (None active in graph)")

        regions = (
            prompting_telem.get("regional_boxes") or
            prompting_telem.get("regional_manifest", {}).get("boxes") or
            bus.get("prompting", {}).get("regional_manifest", {}).get("boxes") or
            []
        )
        regional_prompts_map = (
            prompting_telem.get("regional_prompts") or
            bus.get("prompting", {}).get("regional_prompts") or
            {}
        )

        if regions:
            report.append("-" * 64)
            report.append("Regional Conditioning Zones:")
            for r in regions:
                r_idx = r.get("id") or r.get("index", 1)
                r_color = str(r.get("color", "#FFFFFF")).upper()
                r_coords = r.get("coords", [0, 0, 1, 1])
                r_prompt = (
                    regional_prompts_map.get(r_idx) or
                    regional_prompts_map.get(str(r_idx)) or
                    r.get("compiled_prompt") or
                    r.get("prompt", "")
                )
                report.append(f" Box {r_idx} ({r_color}) {r_coords}: {r_prompt}")

        # ── SSG Copycat Reference & Identity Telemetry ──
        if isinstance(ip_adapter_telem, dict) and (
            ip_adapter_telem.get("is_active") or int(ip_adapter_telem.get("active_slot_count", 0) or 0) > 0
        ):
            report.append("-" * 64)
            cc_state = ip_adapter_telem.get("diagnostic_state", "ACTIVE")
            cc_group = ip_adapter_telem.get("copycat_group", "?")
            cc_mode = ip_adapter_telem.get("copycat_mode", "unknown")
            cc_exec = ip_adapter_telem.get("execution_mode", "Mode A (Regional)")
            cc_bank = ip_adapter_telem.get("active_bank", "A")
            cc_str = float(ip_adapter_telem.get("master_strength", 1.0) or 1.0)
            report.append(f"Reference & Identity (SSG Copycat - {cc_state}):")
            report.append(f" Routing: Group {cc_group} ({cc_mode}) | {cc_exec} | Bank [{cc_bank}] | Strength: {cc_str:.2f}")
            cc_slots = ip_adapter_telem.get("slots", {})
            if isinstance(cc_slots, dict):
                for s_idx in sorted(cc_slots.keys(), key=lambda x: int(x)):
                    s_info = cc_slots[s_idx]
                    if isinstance(s_info, dict):
                        s_label = "Slot 0 (Global)" if int(s_idx) == 0 else f"Slot {s_idx} (Box {s_idx})"
                        s_fn = s_info.get("filename", "Unknown")
                        s_tmode = s_info.get("mode", "Face")
                        s_wt = float(s_info.get("weight", 1.0) or 1.0)
                        s_st = float(s_info.get("start_step", 0.0) or 0.0)
                        s_en = float(s_info.get("end_step", 0.75) or 0.75)
                        report.append(f"   • {s_label}: {s_fn} [{s_tmode} | Wt: {s_wt:.2f} | Steps: {s_st:.2f}-{s_en:.2f}]")

        # ── SSG Puppeteer Multi-Slot ControlNet Telemetry ──
        cn_slots = cn_telem.get("slots", []) if isinstance(cn_telem, dict) else []
        cn_applied = int(cn_telem.get("applied_count", 0) or 0) if isinstance(cn_telem, dict) else 0
        if (
            isinstance(cn_telem, dict)
            and not cn_telem.get("bypass", False)
            and (cn_applied > 0 or (isinstance(cn_slots, list) and len(cn_slots) > 0))
        ):
            report.append("-" * 64)
            cn_mode_label = "Standalone" if cn_telem.get("standalone", False) else f"Bus (Lane {lane})"
            cn_master_str = float(cn_telem.get("master_strength", 1.0) or 1.0)
            cn_pose_boxes = int(cn_telem.get("pose_box_count", 0) or 0)
            cn_family = str(cn_telem.get("family_key", "") or "").upper()
            fam_suffix = f" | Arch: {cn_family}" if cn_family else ""
            report.append("ControlNet Guidance (SSG Puppeteer - ACTIVE):")
            report.append(f" Mode: {cn_mode_label}{fam_suffix} | Master Strength: {cn_master_str:.2f} | Pose Boxes Composited: {cn_pose_boxes}")
            if isinstance(cn_slots, list):
                for idx, sl in enumerate(cn_slots, start=1):
                    if not isinstance(sl, dict):
                        continue
                    s_type = str(sl.get("type", "pose")).upper()
                    s_model = str(sl.get("controlnet_name", "Unknown"))
                    s_src = str(sl.get("source", "stage_canvas"))
                    s_str = float(sl.get("strength", 1.0) or 1.0)
                    s_st = float(sl.get("start_step", 0.0) or 0.0)
                    s_en = float(sl.get("end_step", 0.60) or 0.60)
                    report.append(f"   • Slot {idx} [{s_type}]: {s_model} | Source: {s_src} | Strength: {s_str:.2f} | Steps: {s_st:.2f}-{s_en:.2f}")

        # ── V8 Multi-Pass Engine Telemetry (Hold My Beer) ──
        v8_telem = sampling_telem.get("v8_telemetry") or bus.get("sampling", {}).get("v8_telemetry") or {}
        if v8_telem and v8_telem.get("active"):
            report.append("-" * 64)
            report.append("V8 Multi-Pass Engine (SSG Hold My Beer - ACTIVE):")
            seg_model = v8_telem.get("yolo_model", "Unknown")
            seg_mode = v8_telem.get("segmentation_mode", "AUTO")
            dil = v8_telem.get("dilation", 10)
            fea = v8_telem.get("feather", 8)
            reg_d = v8_telem.get("regional_denoise", 0.85)
            blend_d = v8_telem.get("blend_denoise", 0.22)
            passes = v8_telem.get("character_passes", 0)
            report.append(f" Segmentation: {seg_model} ({seg_mode})")
            report.append(f" Mask Geometry: Dilation: {dil}px | Feather: {fea}px")
            report.append(f" Regional Passes: {passes} isolated pass(es) (Denoise: {reg_d:.2f})")
            if blend_d and blend_d > 0.0:
                report.append(f" Seam Polish: {blend_d:.2f} (Pristine Base Model)")
            else:
                report.append(" Seam Polish: OFF")

        catfish_node_inputs = live_trace["catfish_node"].get("inputs", {}) if live_trace["catfish_node"] else None
        catfish_telem = detailers_telem.get("catfishin", {})

        if catfish_telem:
            catfish_active = catfish_telem.get("enabled", True)
        elif live_trace["catfish_node"] is not None:
            catfish_active = live_trace["catfish_active"]
        else:
            catfish_active = False

        if live_trace["catfish_node"] or catfish_telem:
            report.append("-" * 64)
            status_text = "ACTIVE" if catfish_active else "BYPASSED"
            report.append(f"Facial Reconstruction (SSG Catfishin' - {status_text}):")

            detector_name = (
                catfish_telem.get("detector") or
                (catfish_node_inputs.get("yolo_model") if catfish_node_inputs else None) or
                "face_yolov8m.pt"
            )
            max_faces = (
                catfish_telem.get("max_faces") or
                (catfish_node_inputs.get("max_faces") if catfish_node_inputs else None) or
                2
            )
            face_order = (
                catfish_telem.get("face_order") or
                (catfish_node_inputs.get("face_order") if catfish_node_inputs else None) or
                "largest_first"
            )
            guide_sz = (
                catfish_telem.get("guide_size") or
                (catfish_node_inputs.get("guide_size") if catfish_node_inputs else None) or
                1024
            )
            crop_fact = (
                catfish_telem.get("bbox_crop_factor") or
                (catfish_node_inputs.get("bbox_crop_factor") if catfish_node_inputs else None) or
                2.8
            )
            dilation_px = (
                catfish_telem.get("bbox_dilation") or
                (catfish_node_inputs.get("bbox_dilation") if catfish_node_inputs else None) or
                8
            )
            feather_px = (
                catfish_telem.get("feather") or
                (catfish_node_inputs.get("feather") if catfish_node_inputs else None) or
                8
            )

            c_denoise = (
                catfish_telem.get("denoise") or
                (catfish_node_inputs.get("denoise") if catfish_node_inputs else None) or
                0.25
            )
            c_steps = (
                catfish_telem.get("steps") or
                (catfish_node_inputs.get("steps") if catfish_node_inputs else None) or
                6
            )
            c_cfg = (
                catfish_telem.get("cfg") or
                (catfish_node_inputs.get("cfg") if catfish_node_inputs else None) or
                3.0
            )
            c_sampler = (
                catfish_telem.get("sampler_name") or
                (catfish_node_inputs.get("sampler_name") if catfish_node_inputs else None) or
                "euler"
            )
            c_scheduler = (
                catfish_telem.get("scheduler") or
                (catfish_node_inputs.get("scheduler") if catfish_node_inputs else None) or
                "simple"
            )

            report.append(f" Detector: {detector_name}")
            report.append(f" Traversal: {max_faces} faces ({face_order})")
            report.append(f" Geometry: Guide: {guide_sz}px | Crop: {crop_fact}x | Dilation: {dilation_px}px | Feather: {feather_px}px")
            report.append(f" Solver: Denoise: {c_denoise} | Steps: {c_steps} | CFG: {c_cfg} | {c_sampler} ({c_scheduler})")

            pos_face = ""
            if catfish_node_inputs:
                pos_face = str(catfish_node_inputs.get("compiled_positive", "")).strip()
            if not pos_face and catfish_telem:
                pos_face = str(catfish_telem.get("compiled_positive", "")).strip()

            neg_face = ""
            if catfish_node_inputs:
                neg_face = str(catfish_node_inputs.get("compiled_negative", "")).strip()
            if not neg_face and catfish_telem:
                neg_face = str(catfish_telem.get("compiled_negative", "")).strip()

            raw_intent = prompting_telem.get("catfish_face_prompts", "")
            if raw_intent:
                report.append(f" Symbiosis Macro: {raw_intent}")

            if pos_face:
                report.append(f" Face Pos Prompt: {pos_face}")
            elif raw_intent:
                report.append(f" Face Pos Prompt: {raw_intent}")
            else:
                report.append(" Face Pos Prompt: (None / Neutral Pass)")

            if neg_face:
                report.append(f" Face Neg Prompt: {neg_face}")

            # 6-Pass Modular Detailers Breakdown
            eyes_info = catfish_telem.get("eyes", {}) if isinstance(catfish_telem, dict) else {}
            if isinstance(eyes_info, dict) and eyes_info:
                eye_mode = str(eyes_info.get("eye_mode", "preserve")).upper()
                eye_det = eyes_info.get("detector", "Anzhc Eyes -seg-hd.pt")
                eye_cnt = int(eyes_info.get("repaired_count", 0) or 0)
                if eyes_info.get("enabled", True) and eye_mode != "OFF":
                    cnt_note = f" | Refined: {eye_cnt}" if eye_cnt > 0 else ""
                    report.append(f" Detailer [Eyes]: {eye_mode} ({eye_det}{cnt_note})")

            for d_key, d_label in (
                ("hands", "Hands"),
                ("feet", "Feet"),
                ("hair", "Hair & Head"),
                ("clothing", "Clothing"),
                ("anatomy", "Anatomy")
            ):
                d_info = catfish_telem.get(d_key, {}) if isinstance(catfish_telem, dict) else {}
                if isinstance(d_info, dict) and d_info.get("enabled", False):
                    d_det = d_info.get("detector", "Unknown")
                    d_den = float(d_info.get("denoise", 0.30) or 0.30)
                    d_crop = float(d_info.get("crop_factor", 2.0) or 2.0)
                    d_fea = int(d_info.get("feather", 16) or 16)
                    d_cnt = int(d_info.get("repaired_count", 0) or 0)
                    exec_tag = f"Executed ({d_cnt} patch)" if d_cnt > 0 else "Enabled (0 detected)"
                    report.append(f" Detailer [{d_label}]: {exec_tag} | {d_det} | Denoise: {d_den:.2f} | Crop: {d_crop:.1f}x | Feather: {d_fea}px")

        spit = detailers_telem.get("spit_shine", {})
        spit_node = live_trace.get("spitshine_node")

        # Ground-truth fallback: parse deck_config directly from upstream Spit Shine node if bus is stale
        if spit_node:
            spit_cfg_raw = spit_node.get("inputs", {}).get("deck_config", "{}")
            try:
                spit_cfg = json.loads(spit_cfg_raw) if isinstance(spit_cfg_raw, str) else spit_cfg_raw
                if isinstance(spit_cfg, dict):
                    chip_id = spit_cfg.get("active_chip")
                    if chip_id:
                        spit_preset_map = {
                            "normal": "Normal / Neutral",
                            "commercial_clean": "True Color Clean",
                            "monochrome": "B&W Fine Art",
                            "low_key": "Noir Low-Key",
                            "high_key": "High Key Soft",
                            "portra_nostalgia": "Portra 400 Soft",
                            "golden_hour": "Golden Hour Boho",
                            "cool_editorial": "Cool Editorial",
                            "matte_film": "Matte Faded Film",
                            "bleach_bypass": "Bleach Bypass",
                            "teal_orange": "Cinematic Teal/Orange",
                            "moody_pacific": "Moody Earth / Forest",
                            "vintage_kodachrome": "Retro Kodachrome",
                            "fuji_pastel": "Fuji Astia Pastel",
                            "cross_process": "Cross-Processed",
                            "sun_drenched": "Sun-Drenched Riviera",
                            "cyber_neon": "Cyber Neon Night",
                            "sepia": "Archival Sepia",
                            "vibrant_pop": "Vibrant Pop",
                            "anamorphic_cinema": "Anamorphic Scope"
                        }
                        if not spit.get("preset_name") or spit.get("preset_name") == "Normal / Neutral":
                            spit["preset_name"] = spit_preset_map.get(chip_id, chip_id.replace("_", " ").title())
            except Exception:
                pass

        if spit and spit.get("enabled", False):
            preset_title = spit.get("preset_name") or spit.get("preset_id") or "Normal / Neutral"
            report.append("-" * 64)
            report.append("Polishing & Upscale (SSG Spit Shine):")
            report.append(f" Preset Chip: {preset_title}")
            report.append(f" Finishing Stage: {spit.get('finishing_stage', 'FINISH')}")
            report.append(f" Super-Res Scale: {spit.get('target_scale', '2K')} | Model: {spit.get('upscaler_model', 'None')}")
            if spit.get("lut_name") and spit.get("lut_name") != "None":
                report.append(f" 3D .cube LUT: {spit.get('lut_name')} (Intensity: {spit.get('lut_intensity', 0.0):.2f})")
            if spit.get("grain_amount", 0.0) > 0.0:
                report.append(f" Emulsion Grain: {spit.get('grain_amount', 0.0):.2f} ({spit.get('grain_size', '35mm')})")
            if spit.get("halation_amount", 0.0) > 0.0:
                report.append(f" Optical Bloom: {spit.get('halation_amount', 0.0):.2f}")

        # ── Conditional SSG Smart Assistant Audit Summary (only appended when sidecars are enabled) ──
        try:
            from . import smart_assistant as _sa_money
            _sa_lines = _sa_money.get_assistant_sidecar_summary(lane=lane)
            if _sa_lines:
                report.append("-" * 64)
                report.append("SSG Smart Assistant Audit Summary:")
                for _sa_ln in _sa_lines[-20:]:
                    report.append(f" • {_sa_ln}")
        except Exception:
            pass

        # ── Sweep-Only Verbose Matrix Sweep Diagnostics (strictly gated on active sweep bus flag) ──
        try:
            sweep_diag = get_sweep_diagnostics(lane=lane, bus_payload=bus)
            if include_sweep_diagnostics and sweep_diag is not None:
                report.extend(format_sweep_sidecar_section(sweep_diag))
        except Exception:
            pass

        report.append("=" * 64)
        return "\n".join(report)

    def save_image_pipeline(self, target_socket="None", deck_config="{}", image=None, prompt=None, extra_pnginfo=None, unique_id=None, **kwargs):
        start_time = time.perf_counter()

        if image is None:
            empty_tensor = torch.zeros((1, 512, 512, 3), dtype=torch.float32)
            return {"ui": {"images": []}, "result": (empty_tensor, "")}

        cfg = {}
        try:
            cfg = json.loads(deck_config) if deck_config else {}
        except Exception:
            cfg = {}

        lane = parse_bus_lane(target_socket, default=int(cfg.get("target_lane", 1)), deck_config=cfg)

        is_bypassed = bool(kwargs.get("bypass", cfg.get("bypassed", cfg.get("bypass", False))))
        if is_bypassed:
            return {"ui": {"images": []}, "result": (image, "")}

        save_mode = cfg.get("save_mode", "disk")
        subfolder_pattern = cfg.get("subfolder", "").strip().strip('"').strip("'")
        prefix_pattern = cfg.get("filename_prefix", "SSG_%model%_%date:yyyyMMdd%").strip().strip('"').strip("'")
        file_format = cfg.get("format", "PNG").upper()
        quality = int(cfg.get("quality", 90))
        lossless_webp = bool(cfg.get("lossless_webp", False))
        png_compression = int(cfg.get("png_compression", 4))
        embed_metadata = bool(cfg.get("embed_metadata", True))
        save_sidecar = bool(cfg.get("save_sidecar_txt", False))
        clean_ram_after_save = bool(cfg.get("clean_ram_after_save", False))
        clean_vram_after_save = bool(cfg.get("clean_vram_after_save", False))

        model_name = self._extract_model_name(prompt, extra_pnginfo)

        resolved_subfolder = self._resolve_tokens(subfolder_pattern, model_name)
        resolved_prefix = self._resolve_tokens(prefix_pattern, model_name)

        def _clean_rel_parts(raw_path: str):
            parts = []
            for seg in re.split(r"[\\/]+", str(raw_path or "").strip()):
                seg_clean = seg.strip()
                if not seg_clean or seg_clean in (".", ".."):
                    continue
                parts.append(seg_clean)
            return parts

        subfolder_parts = _clean_rel_parts(resolved_subfolder)
        prefix_raw_norm = str(resolved_prefix or "").replace("\\", "/").strip("/")
        if "/" in prefix_raw_norm:
            prefix_dir_part, prefix_base = prefix_raw_norm.rsplit("/", 1)
            prefix_dir_parts = _clean_rel_parts(prefix_dir_part)
        else:
            prefix_dir_parts = []
            prefix_base = prefix_raw_norm

        if not prefix_base:
            prefix_base = "SSG"

        combined_subfolder_parts = subfolder_parts + prefix_dir_parts
        effective_subfolder = "/".join(combined_subfolder_parts)

        active_output_dir = folder_paths.get_output_directory()
        self.output_dir = active_output_dir

        if save_mode == "preview":
            full_output_folder = folder_paths.get_temp_directory()
            subfolder_for_ui = ""
            storage_type = "temp"
        else:
            full_output_folder = (
                os.path.normpath(os.path.join(active_output_dir, *combined_subfolder_parts))
                if combined_subfolder_parts
                else active_output_dir
            )
            subfolder_for_ui = effective_subfolder
            storage_type = "output"

        os.makedirs(full_output_folder, exist_ok=True)

        counter = 1
        prefix_base_for_check = re.sub(r"%counter(?::\d+)?%", "", prefix_base).rstrip("_")
        try:
            existing_files = os.listdir(full_output_folder)
            for f in existing_files:
                if f.startswith(prefix_base_for_check):
                    parts = os.path.splitext(f)[0].split("_")
                    if parts and parts[-1].isdigit():
                        num = int(parts[-1])
                        if num >= counter:
                            counter = num + 1
        except Exception:
            counter = 1

        ui_results = []
        saved_filenames = []

        working_image, _ = unpack_image_batch(image)

        embed_prompt, embed_extra_pnginfo = (
            _sanitize_embedded_workflow_metadata(prompt, extra_pnginfo)
            if (embed_metadata and save_mode == "disk")
            else (None, None)
        )

        for b in range(working_image.shape[0]):
            single_img = working_image[b]
            img_np = 255.0 * single_img.cpu().numpy()
            img_np = np.clip(img_np, 0, 255).astype(np.uint8)
            pil_img = Image.fromarray(img_np)

            ext = file_format.lower()
            if ext == "jpeg":
                ext = "jpg"

            if "%counter" in prefix_base:
                filename = f"{self._resolve_tokens(prefix_base, model_name, counter)}.{ext}"
            else:
                filename = f"{prefix_base}_{counter:05d}.{ext}"

            file_path = os.path.join(full_output_folder, filename)
            parent_dir = os.path.dirname(file_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

            metadata = None
            if embed_metadata and save_mode == "disk":
                if file_format == "PNG":
                    metadata = PngInfo()
                    if embed_prompt is not None:
                        metadata.add_text("prompt", json.dumps(embed_prompt, separators=(",", ":")))
                    if embed_extra_pnginfo is not None:
                        for k, v in embed_extra_pnginfo.items():
                            metadata.add_text(k, json.dumps(v, separators=(",", ":")))

            if file_format == "PNG":
                pil_img.save(file_path, pnginfo=metadata, compress_level=png_compression)
            elif file_format == "WEBP":
                exif_data = pil_img.getexif()
                if embed_metadata and embed_prompt is not None and save_mode == "disk":
                    exif_data[0x010e] = json.dumps(
                        {"prompt": embed_prompt, "extra": embed_extra_pnginfo or {}},
                        separators=(",", ":")
                    )
                pil_img.save(file_path, quality=quality, lossless=lossless_webp, exif=exif_data)
            elif file_format in ["JPG", "JPEG"]:
                rgb_img = pil_img.convert("RGB")
                exif_data = rgb_img.getexif()
                if embed_metadata and embed_prompt is not None and save_mode == "disk":
                    exif_data[0x010e] = json.dumps(
                        {"prompt": embed_prompt, "extra": embed_extra_pnginfo or {}},
                        separators=(",", ":")
                    )
                rgb_img.save(file_path, quality=quality, optimize=True, exif=exif_data)

            elapsed_current = time.perf_counter() - start_time
            if save_sidecar and save_mode == "disk":
                txt_filename = os.path.splitext(filename)[0] + ".txt"
                txt_path = os.path.join(full_output_folder, txt_filename)
                bus_state = cfg.get("bus_telemetry", {})
                try:
                    txt_parent = os.path.dirname(txt_path)
                    if txt_parent:
                        os.makedirs(txt_parent, exist_ok=True)
                    report_content = self._build_sidecar_report(
                        single_img.shape, model_name, elapsed_current, filename,
                        bus_payload=bus_state, prompt=prompt, extra_pnginfo=extra_pnginfo,
                        lane=lane, target_socket=target_socket
                    )
                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write(report_content)
                except Exception as e:
                    print(f"[\033[38;2;0;225;255mSSG Money Shot\033[0m] Sidecar write error: {e}")

            saved_basename = os.path.basename(file_path)
            ui_results.append({
                "filename": saved_basename,
                "subfolder": subfolder_for_ui,
                "type": storage_type
            })
            saved_filenames.append(saved_basename)
            counter += 1

        primary_filename = saved_filenames[0] if saved_filenames else ""

        try:
            PromptServer.instance.send_sync("ssg_money_shot_status", {
                "node_id": str(unique_id) if unique_id is not None else None,
                "lane": int(lane),
                "save_mode": str(save_mode),
                "subfolder": str(effective_subfolder),
                "save_sidecar_txt": bool(save_sidecar),
                "embed_metadata": bool(embed_metadata),
                "format": str(file_format),
                "filename": str(primary_filename)
            })
        except Exception:
            pass

        if clean_ram_after_save:
            try:
                gc.collect()
            except Exception as e:
                print(f"[\033[38;2;0;225;255mSSG Money Shot\033[0m] RAM clean error: {e}")

        if clean_vram_after_save:
            try:
                import comfy.model_management as mm
                if hasattr(mm, "unload_all_models"):
                    mm.unload_all_models()
                if hasattr(mm, "soft_empty_cache"):
                    mm.soft_empty_cache()
            except Exception as e:
                print(f"[\033[38;2;0;225;255mSSG Money Shot\033[0m] VRAM model unload error: {e}")
            try:
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception as e:
                print(f"[\033[38;2;0;225;255mSSG Money Shot\033[0m] CUDA empty_cache error: {e}")

        return {
            "ui": {
                "images": ui_results
            },
            "result": (image, primary_filename)
        }

# ==========================================================================
# 4. NODE REGISTRATION MAPPINGS
# ==========================================================================

NODE_CLASS_MAPPINGS = {
    "SSGMoneyShot": SSGMoneyShot
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SSGMoneyShot": "SSG Money Shot"
}
