// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_hold_my_beer.js
// Status: Dual Canvas Engine Parity (Classic Canvas 2D & Nodes 2.0 Vue), Strict In-Chassis DOM Widget Layout, Dual-Pill HUD Cluster, Decoupled Standard Chassis Engine, Segmented Mode Cockpit, Active Highway Bus Bidirectional Handshake (inbound_required), Dynamic Ingest Bus Telemetry Listener (ssg:bus_lane_updated), Dynamic Model Matrix Denoise Modulation (Masked vs Unmasked Img2Img), 3-Phase Latent Hi-Res Engine ([OFF] | [1.5x] | [2.0x]), & Recursive Loop Squelch Filter
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    AW_BLUE,
    createStandardChassis,
    configureStandardChassis,
    suppressDomManifest,
    attachInlineNumericEditor,
    isNodeHardBypassed,
    applyHardBypassVisualState,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
import { SSGBusEngine, getTaxonomySpec, getSocketNodeForChannel, ensureModelMatrixLoaded, isSeedInputLinked, applySeedWidgetVisibility, resetSeedWidgets, clearOwnedBusEntries, isEventForNodeCanvas, isNodeOnActiveCanvas, isCanvasHydrating, isRedundantFlushNetworkEvent } from "./ssg_bus.js";
import {
    ensureHmbModalStyles,
    renderHmbActiveTabContent,
    renderHmbOverviewTab,
    renderHmbTuningTab,
    renderHmbHiresTab,
    renderHmbGuidanceTab,
    renderHmbArchitectureTab,
    renderHmbBoostersTab,
    renderHmbVaeSafetyTab,
    renderHmbGuideTab
} from "./engines/ssg_hold_my_beer_modal.js";
(function () {
    "use strict";
    const AW_EMERALD = "#00FF66";
    const AW_TEXT_MUTED = "#94A3B8";
    const SSG_COLOR_ICE_BLUE = "#38bdf8";
    const CHASSIS_WIDTH = CHASSIS_WIDTH_STANDARD;
    let _stylesInjected = false;
    function ensureSamplerStyles() {
        if (_stylesInjected) return;
        ensureHmbModalStyles();
        _stylesInjected = true;
        const style = document.createElement("style");
        style.id = "ssg-hold-my-beer-deck-styles";
        style.textContent = `
            /* In-Chassis Native DOM Cockpit Layout */
            .ssg-dom-face-container {
                display: flex;
                flex-direction: column;
                gap: 5px;
                background: #0f1318;
                border: 1px solid #1e2633;
                border-radius: 5px;
                padding: 6px;
                box-sizing: border-box;
                width: 100%;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace;
                user-select: none;
            }
            .ssg-dom-btn-group {
                display: flex;
                gap: 4px;
                width: 100%;
            }
            .ssg-dom-mode-btn {
                flex: 1;
                padding: 4px 0;
                font-family: monospace;
                font-size: 10px;
                font-weight: 700;
                border-radius: 3px;
                border: 1px solid #242c37;
                background: #0D1117;
                color: #9ca3af;
                cursor: pointer;
                transition: all 0.15s ease;
                text-align: center;
            }
            .ssg-dom-mode-btn:hover {
                color: #ffffff;
                background: #1f2937;
            }
            .ssg-dom-mode-btn.active-manual {
                background: rgba(0, 229, 255, 0.15);
                color: ${AW_BLUE};
                border-color: ${AW_BLUE};
            }
            .ssg-dom-mode-btn.active-auto {
                background: rgba(0, 255, 102, 0.15);
                color: ${AW_EMERALD};
                border-color: ${AW_EMERALD};
            }
            .ssg-dom-mode-btn.active-ingest {
                background: rgba(56, 189, 248, 0.15);
                color: ${SSG_COLOR_ICE_BLUE};
                border-color: ${SSG_COLOR_ICE_BLUE};
            }
            .ssg-dom-viewport-card {
                background: #0b0d10;
                border: 1px solid #1a222d;
                border-radius: 4px;
                padding: 4px 6px;
                min-height: 32px;
                height: auto;
                display: flex;
                align-items: center;
                box-sizing: border-box;
            }
            .ssg-dom-man-grid {
                display: flex;
                align-items: center;
                gap: 6px;
                width: 100%;
            }
            .ssg-dom-input-num {
                flex: 1;
                background: #0D1117;
                border: 1px solid #242c37;
                border-radius: 3px;
                color: #ffffff;
                font-family: monospace;
                font-size: 11px;
                font-weight: 600;
                padding: 3px 4px;
                outline: none;
                width: 100%;
                box-sizing: border-box;
                text-align: center;
            }
            .ssg-dom-input-num:focus {
                border-color: ${AW_BLUE};
            }
            .ssg-dom-mult-sign {
                color: #64748b;
                font-family: monospace;
                font-size: 11px;
                font-weight: 700;
            }
            .ssg-dom-select-preset {
                width: 100%;
                background: #0D1117;
                border: 1px solid #242c37;
                border-radius: 3px;
                color: ${AW_EMERALD};
                font-family: monospace;
                font-size: 10px;
                font-weight: 600;
                padding: 4px 6px;
                outline: none;
                cursor: pointer;
                box-sizing: border-box;
            }
            .ssg-dom-select-preset:focus {
                border-color: ${AW_EMERALD};
            }
            .ssg-dom-ingest-status {
                display: flex;
                flex-direction: column;
                gap: 2px;
                width: 100%;
            }
            .ssg-dom-ingest-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                font-family: monospace;
                font-size: 9px;
            }
            .ssg-dom-ingest-label {
                color: #64748b;
            }
            .ssg-dom-ingest-val {
                color: ${SSG_COLOR_ICE_BLUE};
                font-weight: 700;
            }
        `;
        document.head.appendChild(style);
    }
    function calculateAspectLabel(w, h) {
        const ratio = w / h;
        if (Math.abs(ratio - 1.0) < 0.05) return "1:1";
        if (Math.abs(ratio - 0.75) < 0.05) return "3:4";
        if (Math.abs(ratio - 0.67) < 0.05) return "2:3";
        if (Math.abs(ratio - 0.56) < 0.05) return "9:16";
        if (Math.abs(ratio - 1.33) < 0.05) return "4:3";
        if (Math.abs(ratio - 1.50) < 0.05) return "3:2";
        if (Math.abs(ratio - 1.77) < 0.05) return "16:9";
        if (Math.abs(ratio - 2.39) < 0.08) return "21:9";
        return ratio < 1.0 ? "Portrait" : "Landscape";
    }
    function isLipServiceConnected(node) {
        const targetSocket = node.properties?.target_socket ||
            node.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        const lane = socketNode?.properties?.bus_lane || 1;
        const busLane = window.SSG_BUS?.channels?.[lane];
        if (busLane?.prompting?.aspect_ratio || busLane?.optics?.aspect_ratio) {
            return true;
        }
        const graphNodes = app.graph?._nodes || [];
        return graphNodes.some(n => {
            const t = n?.type || n?.comfyClass || "";
            if (!t.includes("LipService")) return false;
            const nSock = n.properties?.target_socket || n.widgets?.find(w => w.name === "target_socket")?.value;
            return targetSocket && nSock === targetSocket;
        });
    }
    function computeAutoResolutionPreview(node, presetVal) {
        if (presetVal && presetVal !== "Auto (Injected)" && presetVal.includes("x")) {
            const dims = presetVal.split(" ")[0].split("x");
            if (dims.length === 2) return `${dims[0]} × ${dims[1]}`;
        }
        if (node._liveResolvedSize && node._liveResolvedSize.width && node._liveResolvedSize.height) {
            return `${node._liveResolvedSize.width} × ${node._liveResolvedSize.height} (${node._liveResolvedSize.aspect || "Auto"})`;
        }
        const highway = SSGBusEngine.getHighwaySignal(node);
        const familyKey = highway.family_key || node.samplerCore?.state?.target_model || "sdxl_base";
        const spec = highway.spec || getTaxonomySpec(familyKey);
        const primary = spec?.native_resolutions?.[0] || "1024x1024";
        let budget = 1048576;
        if (primary.includes("x")) {
            const [bw, bh] = primary.split("x").map(Number);
            if (bw > 0 && bh > 0) budget = bw * bh;
        }
        const targetSocket = node.properties?.target_socket ||
            node.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        const lane = socketNode?.properties?.bus_lane || 1;
        const busLane = window.SSG_BUS?.channels?.[lane];
        const rawAspect = String(
            busLane?.optics?.aspect_ratio ||
            busLane?.prompting?.aspect_ratio ||
            node.samplerCore?.state?.aspect_intent ||
            "1:1"
        ).split(" ")[0].toLowerCase();
        const aspectMap = {
            "square": [1, 1], "1:1": [1, 1],
            "instagram": [4, 5], "4:5": [4, 5],
            "5:4": [5, 4],
            "portrait": [3, 4], "3:4": [3, 4],
            "2:3": [2, 3], "tall": [9, 16], "9:16": [9, 16],
            "9:21": [9, 21],
            "landscape": [4, 3], "4:3": [4, 3],
            "photo": [3, 2], "3:2": [3, 2], "16:9": [16, 9],
            "theatrical": [1.85, 1], "1.85:1": [1.85, 1],
            "cinema": [2.39, 1], "2.39:1": [2.39, 1],
            "ultrawide": [21, 9], "21:9": [21, 9]
        };
        let [rw, rh] = aspectMap[rawAspect] || [1, 1];
        if (!aspectMap[rawAspect] && rawAspect.includes(":")) {
            const parts = rawAspect.split(":").map(Number);
            if (parts.length === 2 && parts[0] > 0 && parts[1] > 0) [rw, rh] = parts;
        }
        const w = Math.max(64, Math.round(Math.sqrt(budget * (rw / rh)) / 64) * 64);
        const h = Math.max(64, Math.round(Math.sqrt(budget * (rh / rw)) / 64) * 64);
        return `${w} × ${h} (${rw}:${rh})`;
    }
    const IDEOGRAM_46_SCHEDULER_NAME = "SSG Ideogram 4.6";
    const HMB_PERSISTENT_DEFAULTS = {
        yolo_model: "yolov8m-seg.pt",
        segmentation_mode: "AUTO",
        enable_seam_blend: true,
        blend_denoise: 0.22,
        ideogram46_scheduler_enabled: true
    };
    function resolveFlowMatchShiftDefaults(spec) {
        const patcher = spec?.sampling_patcher ? String(spec.sampling_patcher).trim().toLowerCase() : "";
        const shiftVal = (spec?.flowmatch_shift !== null && spec?.flowmatch_shift !== undefined)
            ? Number(spec.flowmatch_shift)
            : 0.0;
        const isFluxBuiltinDefault = (patcher === "flux" && (Math.abs(shiftVal - 1.0) <= 1e-4 || Math.abs(shiftVal - 1.15) <= 1e-4));
        const shouldEnableShift = Boolean(patcher && shiftVal > 0.0 && !isFluxBuiltinDefault);
        return { patcher, shiftVal, shouldEnableShift };
    }
    function isNativeHiResDiTFamily(familyKey, spec) {
        const fk = String(familyKey || "").trim().toLowerCase();
        if (fk.startsWith("krea2")) return true;
        if (spec && spec.is_video) return false;
        const unetPrefixes = ["sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors", "animatediff_sd"];
        if (unetPrefixes.some(p => fk.startsWith(p))) return false;
        const ditPrefixes = [
            "krea2", "flux", "sd35", "chroma", "qwen_image", "lumina", "moss",
            "z_image", "ernie", "anima", "sana", "ideogram", "hidream", "omnigen", "newbie"
        ];
        if (ditPrefixes.some(p => fk.startsWith(p))) return true;
        if (spec && Number(spec.latent_channels || 4) >= 16) return true;
        return false;
    }
    class SSGSamplerCore {
        constructor(node, appInstance) {
            this.node = node;
            this.app = appInstance;
            this.modalElement = null;
            this.activeTab = "overview";
            this.busUnsubscribe = null;
            this.state = this.loadState();
            this.persistentDefaults = HMB_PERSISTENT_DEFAULTS;
            this.initBusSubscription();
        }
        loadState() {
            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            let parsed = {};
            if (cfgWidget && cfgWidget.value) {
                try {
                    parsed = typeof cfgWidget.value === "string" ? JSON.parse(cfgWidget.value) : cfgWidget.value;
                } catch (e) {
                    console.warn("[SSG Hold My Beer] Failed to parse deck_config, resetting defaults.", e);
                }
            }
            return {
                target_model: parsed.target_model || "sdxl_base",
                aspect_intent: parsed.aspect_intent || "square",
                topology_state: parsed.topology_state || "AUTO",
                hires_scale: parsed.hires_scale || "OFF",
                hires_denoise: parsed.hires_denoise !== undefined ? parsed.hires_denoise : 0.35,
                hires_steps: parsed.hires_steps !== undefined ? parsed.hires_steps : 0,
                // Guidance & Dynamics
                rescale_cfg: parsed.rescale_cfg !== undefined ? parsed.rescale_cfg : 0.0,
                rescale_cfg_enabled: parsed.rescale_cfg_enabled !== undefined ? Boolean(parsed.rescale_cfg_enabled) : Number(parsed.rescale_cfg || 0) > 0,
                dyn_threshold_enabled: parsed.dyn_threshold_enabled !== undefined ? parsed.dyn_threshold_enabled : false,
                mimic_scale: parsed.mimic_scale !== undefined ? parsed.mimic_scale : 7.0,
                threshold_percentile: parsed.threshold_percentile !== undefined ? parsed.threshold_percentile : 0.995,
                // Architecture Tuning (DiT FlowMatch & Embedded Guidance)
                flowmatch_shift: parsed.flowmatch_shift !== undefined ? parsed.flowmatch_shift : 0.0,
                flowmatch_shift_enabled: parsed.flowmatch_shift_enabled !== undefined ? Boolean(parsed.flowmatch_shift_enabled) : Number(parsed.flowmatch_shift || 0) > 0,
                embedded_guidance: parsed.embedded_guidance !== undefined ? parsed.embedded_guidance : 0.0,
                embedded_guidance_enabled: parsed.embedded_guidance_enabled !== undefined ? Boolean(parsed.embedded_guidance_enabled) : Number(parsed.embedded_guidance || 0) > 0,
                // Native ComfyUI Guidance Boosters (PAG & NAG)
                pag_scale: parsed.pag_scale !== undefined ? parsed.pag_scale : 0.0,
                pag_enabled: parsed.pag_enabled !== undefined ? Boolean(parsed.pag_enabled) : Number(parsed.pag_scale || 0) > 0,
                nag_enabled: parsed.nag_enabled !== undefined ? parsed.nag_enabled : false,
                nag_scale: parsed.nag_scale !== undefined ? parsed.nag_scale : 5.0,
                nag_alpha: parsed.nag_alpha !== undefined ? parsed.nag_alpha : 0.25,
                nag_tau: parsed.nag_tau !== undefined ? parsed.nag_tau : 2.5,
                // VAE Safety
                tiled_vae: parsed.tiled_vae !== undefined ? parsed.tiled_vae : true,
                tile_size: parsed.tile_size !== undefined ? parsed.tile_size : 512,
                // Segmentation & V8 Multi-Pass
                v8_routing_mode: parsed.v8_routing_mode || "AUTO",
                segmentation_mode: parsed.segmentation_mode || "AUTO",
                yolo_model: parsed.yolo_model || "yolov8m-seg.pt",
                seg_dilation: parsed.seg_dilation !== undefined ? parsed.seg_dilation : 10,
                seg_feather: parsed.seg_feather !== undefined ? parsed.seg_feather : 8,
                regional_denoise: parsed.regional_denoise !== undefined ? parsed.regional_denoise : 0.85,
                enable_seam_blend: parsed.enable_seam_blend !== undefined ? parsed.enable_seam_blend : true,
                blend_denoise: parsed.blend_denoise !== undefined ? parsed.blend_denoise : 0.22,
                ideogram46_scheduler_enabled: parsed.ideogram46_scheduler_enabled !== undefined ? Boolean(parsed.ideogram46_scheduler_enabled) : true
            };
        }
        getBusLane() {
            const targetSocket = this.node.properties?.target_socket ||
                this.node.widgets?.find(w => w.name === "target_socket")?.value;
            if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
                return 0;
            }
            const socketNode = getSocketNodeForChannel(targetSocket);
            if (!socketNode) return 0;
            if (socketNode._isDormant || socketNode.properties?.bus_lane === 0 || socketNode.properties?.bus_role === "PARKED") {
                return 0;
            }
            return (socketNode.properties?.bus_lane !== undefined) ? socketNode.properties.bus_lane : 1;
        }
        broadcastTopologyHandshake() {
            const lane = this.getBusLane();
            if (lane === 0) {
                clearOwnedBusEntries(this.node, null);
                return;
            }
            clearOwnedBusEntries(this.node, lane);
            const isInboundRequired = (this.state.topology_state === "INGEST");
            const getWVal = (name, fallback) => {
                const w = this.node.widgets?.find(x => x.name === name);
                return w?.value !== undefined ? w.value : fallback;
            };
            const w = parseInt(getWVal("width", 1024), 10);
            const h = parseInt(getWVal("height", 1024), 10);
            const resStr = `${w}x${h}`;
            window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
            window.SSG_BUS.channels[lane] = window.SSG_BUS.channels[lane] || {};
            window.SSG_BUS.channels[lane].sampling = {
                node_id: this.node.id,
                topology_state: this.state.topology_state,
                inbound_required: isInboundRequired,
                seed: getWVal("seed", 0),
                steps: getWVal("steps", 25),
                cfg_scale: getWVal("cfg", 6.0),
                sampler_name: getWVal("sampler_name", "euler"),
                scheduler: getWVal("scheduler", "normal"),
                denoise: getWVal("denoise", 1.0),
                hires_scale: this.state.hires_scale || "OFF",
                hires_denoise: this.state.hires_denoise || 0.35,
                hires_steps: this.state.hires_steps || 0,
                rescale_cfg: this.state.rescale_cfg_enabled ? Number(this.state.rescale_cfg || 0.0) : 0.0,
                rescale_cfg_enabled: Boolean(this.state.rescale_cfg_enabled),
                flowmatch_shift: this.state.flowmatch_shift_enabled ? Number(this.state.flowmatch_shift || 0.0) : 0.0,
                flowmatch_shift_enabled: Boolean(this.state.flowmatch_shift_enabled),
                embedded_guidance: this.state.embedded_guidance_enabled ? Number(this.state.embedded_guidance || 0.0) : 0.0,
                embedded_guidance_enabled: Boolean(this.state.embedded_guidance_enabled),
                pag_scale: this.state.pag_enabled ? Number(this.state.pag_scale || 0.0) : 0.0,
                pag_enabled: Boolean(this.state.pag_enabled),
                nag_enabled: Boolean(this.state.nag_enabled),
                nag_scale: Number(this.state.nag_scale || 5.0),
                nag_alpha: Number(this.state.nag_alpha || 0.25),
                nag_tau: Number(this.state.nag_tau || 2.5),
                ideogram46_scheduler_enabled: this.state.ideogram46_scheduler_enabled !== false,
                width: w,
                height: h,
                resolution: resStr,
                aspect_ratio: calculateAspectLabel(w, h),
                batch_size: parseInt(getWVal("batch_size", 1), 10),
                timestamp: Date.now()
            };
            window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                detail: {
                    lane: lane,
                    source: "sampling",
                    topology_state: this.state.topology_state,
                    inbound_required: isInboundRequired,
                    nag_enabled: Boolean(this.state.nag_enabled)
                }
            }));
        }
        commitState(skipBroadcast = false) {
            const highway = SSGBusEngine.getHighwaySignal(this.node);
            if (highway && highway.is_bound) {
                this.state.target_model = highway.family_key;
            }
            this.state.bus_lane = this.getBusLane();
            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                cfgWidget.value = JSON.stringify(this.state);
            }
            if (!skipBroadcast) {
                this.broadcastTopologyHandshake();
            }
            if (typeof this.node.updateStatusBanner === "function") {
                this.node.updateStatusBanner();
            }
            if (typeof this.node.updateChassisFace === "function") {
                this.node.updateChassisFace();
            }
            if (this.node.setDirtyCanvas) {
                this.node.setDirtyCanvas(true, true);
            }
            if (typeof window.SSG_updateHUDState === "function") {
                window.SSG_updateHUDState(this.app);
            }
        }
        isRegionalCanvasActive() {
            const st = this.state || {};
            if (String(st.v8_routing_mode || "AUTO").toUpperCase() === "FORCE_V8") return true;
            const lane = this.getBusLane();
            const busLane = window.SSG_BUS?.channels?.[lane];
            if (!busLane) return false;
            const regBoxes = busLane.prompting?.regional_boxes;
            if (Array.isArray(regBoxes) && regBoxes.length >= 2) return true;
            const manifestBoxes = busLane.prompting?.regional_manifest?.boxes || busLane.prompting?.manifest?.boxes;
            if (Array.isArray(manifestBoxes) && manifestBoxes.length >= 2) return true;
            const manifestCount = Number(busLane.prompting?.regional_manifest?.count || busLane.prompting?.manifest?.count || 0);
            if (manifestCount >= 2) return true;
            const regStack = busLane.loras?.regional_stack;
            const regMap = busLane.prompting?.regional_lora_map;
            const hasRegLoras = (Array.isArray(regStack) && regStack.length > 0) ||
                (regMap && typeof regMap === "object" && Object.keys(regMap).length > 0);
            if (hasRegLoras && ((Array.isArray(regBoxes) && regBoxes.length >= 1) || (Array.isArray(manifestBoxes) && manifestBoxes.length >= 1) || manifestCount >= 1)) {
                return true;
            }
            if (Array.isArray(regStack) && regStack.length >= 2) return true;
            return false;
        }
        saveModuleDefaults(immediate = false) {
            if (!this.node || this.node._ssgHydratingDefaults) return;
            clearTimeout(this._saveDefTimer);
            const runSave = () => {
                const isRegional = this.isRegionalCanvasActive();
                const payload = {
                    yolo_model: String(this.state.yolo_model || HMB_PERSISTENT_DEFAULTS.yolo_model),
                    segmentation_mode: String(this.state.segmentation_mode || HMB_PERSISTENT_DEFAULTS.segmentation_mode),
                    ideogram46_scheduler_enabled: this.state.ideogram46_scheduler_enabled !== false
                };
                if (isRegional) {
                    payload.enable_seam_blend = Boolean(this.state.enable_seam_blend);
                    payload.blend_denoise = Number(this.state.blend_denoise ?? HMB_PERSISTENT_DEFAULTS.blend_denoise);
                    payload.regional = {
                        regional_denoise: Number(this.state.regional_denoise ?? 0.85),
                        enable_seam_blend: Boolean(this.state.enable_seam_blend),
                        blend_denoise: Number(this.state.blend_denoise ?? HMB_PERSISTENT_DEFAULTS.blend_denoise),
                        v8_routing_mode: String(this.state.v8_routing_mode || "AUTO")
                    };
                } else {
                    payload.global = {
                        enable_seam_blend: Boolean(this.state.enable_seam_blend),
                        blend_denoise: Number(this.state.blend_denoise ?? HMB_PERSISTENT_DEFAULTS.blend_denoise)
                    };
                }
                fetch("/ssg/telemetry/module_defaults/save", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ module: "hold_my_beer", defaults: payload })
                }).catch(() => {});
            };
            if (immediate) {
                runSave();
            } else {
                this._saveDefTimer = setTimeout(runSave, 150);
            }
        }
        async hydrateModuleDefaults() {
            if (!this.node || this.node._ssgLoadedFromGraph || this.node._ssgUserEditedDefaults) return;
            try {
                const res = await fetch("/ssg/telemetry/module_defaults?module=hold_my_beer");
                if (!res.ok) return;
                const data = await res.json();
                const defs = (data && typeof data === "object" && !Array.isArray(data))
                    ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                    : {};
                if (!defs || Object.keys(defs).length === 0) return;
                if (this.node._ssgLoadedFromGraph || this.node._ssgUserEditedDefaults) return;

                this.node._ssgHydratingDefaults = true;
                try {
                    let changed = false;
                    if (defs.yolo_model) {
                        this.state.yolo_model = String(defs.yolo_model);
                        changed = true;
                    }
                    if (defs.segmentation_mode) {
                        this.state.segmentation_mode = String(defs.segmentation_mode);
                        changed = true;
                    }
                    if (defs.enable_seam_blend !== undefined) {
                        this.state.enable_seam_blend = Boolean(defs.enable_seam_blend);
                        changed = true;
                    }
                    if (defs.blend_denoise !== undefined) {
                        this.state.blend_denoise = Number(defs.blend_denoise);
                        changed = true;
                    }
                    if (defs.regional && typeof defs.regional === "object") {
                        if (defs.regional.regional_denoise !== undefined) {
                            this.state.regional_denoise = Number(defs.regional.regional_denoise);
                            changed = true;
                        }
                        if (this.isRegionalCanvasActive()) {
                            if (defs.regional.enable_seam_blend !== undefined) {
                                this.state.enable_seam_blend = Boolean(defs.regional.enable_seam_blend);
                                changed = true;
                            }
                            if (defs.regional.blend_denoise !== undefined) {
                                this.state.blend_denoise = Number(defs.regional.blend_denoise);
                                changed = true;
                            }
                        }
                    }
                    if (defs.ideogram46_scheduler_enabled !== undefined) {
                        this.state.ideogram46_scheduler_enabled = Boolean(defs.ideogram46_scheduler_enabled);
                        changed = true;
                    }
                    if (changed) {
                        this.commitState(true);
                    }
                } finally {
                    this.node._ssgHydratingDefaults = false;
                }
            } catch (_) {}
        }
        initBusSubscription() {
            if (this.busUnsubscribe) {
                this.busUnsubscribe();
            }
            this.busUnsubscribe = SSGBusEngine.subscribeToBus(this.node, (signal, detail) => {
                // Squelch self-broadcasts, irrelevant peer sources, and canvas_hydrated (handled once by onNetworkUpdated)
                const src = detail?.source;
                if (src && src !== "model_loader" && src !== "highway" && src !== "prompting" && src !== "loras" && src !== "input" && src !== "initial_subscription") {
                    return;
                }
                if (isCanvasHydrating(this.node)) return;

                const previousFamily = this.state.target_model;
                this.state.target_model = signal.family_key;

                // Sniff aspect ratio from bus prompting/optics channel
                const lane = this.getBusLane();
                const busLane = window.SSG_BUS?.channels?.[lane];
                const incomingAspect = busLane?.optics?.aspect_ratio ||
                    busLane?.prompting?.aspect_ratio ||
                    busLane?.aspect_ratio;
                if (incomingAspect && this.state.aspect_intent !== incomingAspect) {
                    this.state.aspect_intent = incomingAspect;
                    this.commitState(true);
                }
                if (typeof this.node.syncMatrixBaselines === "function") {
                    this.node.syncMatrixBaselines();
                }
                if (typeof this.node.syncResolutionPresets === "function") {
                    this.node.syncResolutionPresets();
                }
                if (typeof this.node.updateChassisFace === "function") {
                    this.node.updateChassisFace();
                }

                // Re-render modal ONLY if the upstream architecture actually changed
                if (this.modalElement && previousFamily !== signal.family_key) {
                    const body = this.modalElement.querySelector(".ssg-chassis-stage");
                    if (body) this.renderActiveTabContent(body);
                }
            });
        }
        mountModal(initialTab = "overview") {
            const targetSocket = this.node.properties?.target_socket ||
                this.node.widgets?.find(w => w.name === "target_socket")?.value || "Unbound";
            this.activeTab = initialTab;
            const highway = SSGBusEngine.getHighwaySignal(this.node);
            const spec = highway.spec || getTaxonomySpec(this.state.target_model);
            const currentLane = this.getBusLane();
            const cleanArch = (spec?.display_name || this.state.target_model).replace(/[\[\]]/g, "").trim().toUpperCase();
            const chassis = createStandardChassis({
                moduleName: "SSG HOLD MY BEER",
                manualId: "hold_my_beer",
                manualTitle: "Hold My Beer",
                busLane: currentLane,
                modelFamily: cleanArch,
                showNav: true,
                hostNode: this.node,
                onClose: () => {
                    this.commitState();
                    this.modalElement = null;
                },
                onReset: () => {
                    this.executeModalSettingsReset(chassis.mainStage);
                },
                onMatrixReset: () => this.executeMasterReset(chassis.mainStage),
                matrixResetDescription: () => {
                    const liveHighway = SSGBusEngine.getHighwaySignal(this.node);
                    const liveSpec = liveHighway.spec || getTaxonomySpec(this.state.target_model);
                    const liveModel = liveHighway.model_name || "";
                    const labelName = liveModel && liveModel !== "None"
                        ? liveModel
                        : (liveSpec?.display_name || this.state.target_model);
                    return `This will clear all saved per-checkpoint Global & Regional sampler memory for "${labelName}" (model_pairings.json) and reset Steps, CFG, Sampler, Scheduler, Hi-Res, FlowMatch Shift, Embedded Guidance, PAG, and NAG back to Central Model Matrix defaults.\n\nYour standard modal settings reset (↺ RESET) remains separate on the right side of the header.`;
                }
            });
            const { mainStage } = chassis;
            this.modalElement = chassis.win;
            this.rebuildSidebarTabs(chassis);
            this.renderActiveTabContent(mainStage);
        }
        async executeModalSettingsReset(stageContainer = null, { skipRemoteDefaults = false } = {}) {
            const highway = SSGBusEngine.getHighwaySignal(this.node);
            const spec = highway.spec || getTaxonomySpec(this.state.target_model);
            const { shiftVal, shouldEnableShift } = resolveFlowMatchShiftDefaults(spec);
            const hasEmb = spec.embedded_guidance !== null && spec.embedded_guidance !== undefined;
            this.node._ssgHydratingDefaults = true;
            try {
                Object.assign(this.state, {
                    aspect_intent: "square",
                    topology_state: "AUTO",
                    hires_scale: "OFF",
                    hires_denoise: 0.35,
                    hires_steps: 0,
                    rescale_cfg: 0.0,
                    rescale_cfg_enabled: false,
                    dyn_threshold_enabled: false,
                    mimic_scale: 7.0,
                    threshold_percentile: 0.995,
                    flowmatch_shift: shiftVal,
                    flowmatch_shift_enabled: shouldEnableShift,
                    embedded_guidance: hasEmb ? Number(spec.embedded_guidance) : 0.0,
                    embedded_guidance_enabled: hasEmb,
                    pag_scale: 0.0,
                    pag_enabled: false,
                    nag_enabled: false,
                    nag_scale: 5.0,
                    nag_alpha: 0.25,
                    nag_tau: 2.5,
                    tiled_vae: true,
                    tile_size: 512,
                    v8_routing_mode: "AUTO",
                    seg_dilation: 10,
                    seg_feather: 8,
                    regional_denoise: 0.85,
                    ...HMB_PERSISTENT_DEFAULTS
                });

                if (!skipRemoteDefaults) {
                    try {
                        const res = await fetch("/ssg/telemetry/module_defaults?module=hold_my_beer");
                        if (res.ok) {
                            const data = await res.json();
                            const defs = (data && typeof data === "object" && !Array.isArray(data))
                                ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                                : {};
                            if (defs.yolo_model) this.state.yolo_model = String(defs.yolo_model);
                            if (defs.segmentation_mode) this.state.segmentation_mode = String(defs.segmentation_mode);
                            if (defs.enable_seam_blend !== undefined) this.state.enable_seam_blend = Boolean(defs.enable_seam_blend);
                            if (defs.blend_denoise !== undefined) this.state.blend_denoise = Number(defs.blend_denoise);
                            if (defs.ideogram46_scheduler_enabled !== undefined) this.state.ideogram46_scheduler_enabled = Boolean(defs.ideogram46_scheduler_enabled);
                        }
                    } catch (_) {}
                }

                const hiresW = this.node.widgets?.find(w => w.name === "hires_scale");
                if (hiresW) hiresW.value = "OFF";
                resetSeedWidgets(this.node, app);

                this.node._activeModelSignature = null;
                this.node._denoiseUserOverridden = false;
                this.node._lastIngestMaskState = null;
                this.node._lastTopologyState = null;
                this.node._ssgUserEditedDefaults = false;

                this.commitState();
                if (typeof this.node.syncResolutionPresets === "function") {
                    this.node.syncResolutionPresets();
                }
                if (typeof this.node.syncSeedLock === "function") {
                    this.node.syncSeedLock();
                }
                if (typeof this.node.updateStatusBanner === "function") {
                    this.node.updateStatusBanner();
                }
                this.node.setDirtyCanvas?.(true, true);
                if (stageContainer) {
                    this.renderActiveTabContent(stageContainer);
                }
            } finally {
                this.node._ssgHydratingDefaults = false;
            }
        }
        async executeMasterReset(stageContainer = null, { skipRemoteReset = false } = {}) {
            const highway = SSGBusEngine.getHighwaySignal(this.node);
            const spec = highway.spec || getTaxonomySpec(this.state.target_model);
            const modelName = highway.model_name || "";

            if (!skipRemoteReset && modelName && modelName !== "None") {
                try {
                    await fetch("/ssg/hmb/sampler_memory/reset", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ model_name: modelName })
                    });
                } catch (_) {}
            }

            const { shiftVal, shouldEnableShift } = resolveFlowMatchShiftDefaults(spec);
            const hasEmb = spec.embedded_guidance !== null && spec.embedded_guidance !== undefined;
            const defaults = {
                aspect_intent: "square",
                hires_scale: "OFF",
                hires_denoise: 0.35,
                hires_steps: 0,
                rescale_cfg: 0.0,
                rescale_cfg_enabled: false,
                dyn_threshold_enabled: false,
                mimic_scale: 7.0,
                threshold_percentile: 0.995,
                flowmatch_shift: shiftVal,
                flowmatch_shift_enabled: shouldEnableShift,
                embedded_guidance: hasEmb ? Number(spec.embedded_guidance) : 0.0,
                embedded_guidance_enabled: hasEmb,
                pag_scale: 0.0,
                pag_enabled: false,
                nag_enabled: false,
                nag_scale: 5.0,
                nag_alpha: 0.25,
                nag_tau: 2.5,
                tiled_vae: true,
                tile_size: 512
            };
            Object.assign(this.state, defaults);

            const hiresW = this.node.widgets?.find(w => w.name === "hires_scale");
            if (hiresW) hiresW.value = "OFF";

            this.node._activeModelSignature = null;
            this.node._denoiseUserOverridden = false;
            this.node._lastIngestMaskState = null;

            this.commitState();
            if (typeof this.node.syncMatrixBaselines === "function") {
                this.node.syncMatrixBaselines();
            }
            if (stageContainer) {
                this.renderActiveTabContent(stageContainer);
            }
        }
        rebuildSidebarTabs(chassis) {
            const { navRail, createTab } = chassis;
            if (!navRail) return;
            navRail.innerHTML = "";
            const tabs = [
                { id: "overview", label: "Overview & VAE", icon: "📊" },
                { id: "guide", label: "V8 Masking & Models", icon: "📖" },
                { id: "tuning", label: "Refiner, CFG & Flow", icon: "⚙" },
                { id: "boosters", label: "Guidance Boosters", icon: "🚀" }
            ];
            tabs.forEach(t => {
                const tab = createTab(t.id, t.label, t.icon);
                if (tab) {
                    tab.element.classList.toggle("active", this.activeTab === t.id);
                    tab.element.addEventListener("click", () => {
                        navRail.querySelectorAll(".ssg-deck-tab-btn").forEach(b => b.classList.remove("active"));
                        tab.element.classList.add("active");
                        this.activeTab = t.id;
                        this.renderActiveTabContent(chassis.mainStage);
                    });
                }
            });
        }
        renderActiveTabContent(container) {
            renderHmbActiveTabContent(this, container);
        }
        renderOverviewTab(container) {
            renderHmbOverviewTab(this, container);
        }
        renderTuningTab(container) {
            renderHmbTuningTab(this, container);
        }
        renderHiresTab(container) {
            renderHmbHiresTab(this, container);
        }
        renderGuidanceTab(container, addTopMargin = false) {
            renderHmbGuidanceTab(this, container, addTopMargin);
        }
        renderArchitectureTab(container, addTopMargin = false) {
            renderHmbArchitectureTab(this, container, addTopMargin);
        }
        renderBoostersTab(container) {
            renderHmbBoostersTab(this, container);
        }
        renderVaeSafetyTab(container, addTopMargin = false) {
            renderHmbVaeSafetyTab(this, container, addTopMargin);
        }
        renderGuideTab(container) {
            renderHmbGuideTab(this, container);
        }
    }
    function mountDomFaceCockpit(node) {
        if (node._domCockpitMounted) return;
        node._domCockpitMounted = true;
        const container = document.createElement("div");
        container.className = "ssg-dom-face-container";
        container.style.boxSizing = "border-box";
        container.style.width = "100%";
        const trapEvent = (e) => e.stopPropagation();
        ["pointerdown", "pointerup", "mousedown", "mouseup", "click"].forEach(evtName => {
            container.addEventListener(evtName, trapEvent);
        });
        // 1. Header 3-Button Badge Switch
        const btnGroup = document.createElement("div");
        btnGroup.className = "ssg-dom-btn-group";
        const btnMan = document.createElement("button");
        btnMan.className = "ssg-dom-mode-btn";
        btnMan.textContent = "MANUAL";
        const btnAuto = document.createElement("button");
        btnAuto.className = "ssg-dom-mode-btn";
        btnAuto.textContent = "AUTO";
        const btnIngest = document.createElement("button");
        btnIngest.className = "ssg-dom-mode-btn";
        btnIngest.textContent = "INGEST";
        btnGroup.appendChild(btnMan);
        btnGroup.appendChild(btnAuto);
        btnGroup.appendChild(btnIngest);
        container.appendChild(btnGroup);
        // 2. Dynamic Viewport Sub-Panel
        const viewportCard = document.createElement("div");
        viewportCard.className = "ssg-dom-viewport-card";
        container.appendChild(viewportCard);
        const widthW = node.widgets?.find(w => w.name === "width");
        const heightW = node.widgets?.find(w => w.name === "height");
        const presetW = node.widgets?.find(w => w.name === "resolution_preset");
        function renderViewport() {
            const currentMode = node.samplerCore?.state?.topology_state || "AUTO";
            btnMan.className = `ssg-dom-mode-btn ${currentMode === "MANUAL" ? "active-manual" : ""}`;
            btnAuto.className = `ssg-dom-mode-btn ${currentMode === "AUTO" ? "active-auto" : ""}`;
            btnIngest.className = `ssg-dom-mode-btn ${currentMode === "INGEST" ? "active-ingest" : ""}`;
            viewportCard.innerHTML = "";
            if (currentMode === "MANUAL") {
                const manGrid = document.createElement("div");
                manGrid.className = "ssg-dom-man-grid";
                const inW = document.createElement("input");
                inW.type = "number";
                inW.className = "ssg-dom-input-num";
                inW.step = "8";
                inW.min = "64";
                inW.max = "8192";
                inW.value = widthW ? widthW.value : 1024;
                inW.title = "Width (pixels)";
                inW.addEventListener("change", (e) => {
                    const val = parseInt(e.target.value, 10);
                    if (!isNaN(val) && widthW) {
                        widthW.value = Math.max(64, Math.min(8192, val));
                        if (widthW.callback) widthW.callback(widthW.value);
                    }
                    if (node.samplerCore) node.samplerCore.commitState();
                });
                const multSign = document.createElement("span");
                multSign.className = "ssg-dom-mult-sign";
                multSign.textContent = "×";
                const inH = document.createElement("input");
                inH.type = "number";
                inH.className = "ssg-dom-input-num";
                inH.step = "8";
                inH.min = "64";
                inH.max = "8192";
                inH.value = heightW ? heightW.value : 1024;
                inH.title = "Height (pixels)";
                inH.addEventListener("change", (e) => {
                    const val = parseInt(e.target.value, 10);
                    if (!isNaN(val) && heightW) {
                        heightW.value = Math.max(64, Math.min(8192, val));
                        if (heightW.callback) heightW.callback(heightW.value);
                    }
                    if (node.samplerCore) node.samplerCore.commitState();
                });
                manGrid.appendChild(inW);
                manGrid.appendChild(multSign);
                manGrid.appendChild(inH);
                viewportCard.appendChild(manGrid);
            } else if (currentMode === "AUTO") {
                const autoWrap = document.createElement("div");
                autoWrap.style.display = "flex";
                autoWrap.style.flexDirection = "column";
                autoWrap.style.gap = "4px";
                autoWrap.style.width = "100%";

                const select = document.createElement("select");
                select.className = "ssg-dom-select-preset";
                const options = presetW?.options?.values || ["1024x1024 (1:1)"];
                options.forEach(opt => {
                    const el = document.createElement("option");
                    el.value = opt;
                    el.textContent = opt;
                    if (presetW && presetW.value === opt) el.selected = true;
                    select.appendChild(el);
                });

                const resReadout = document.createElement("div");
                resReadout.className = "ssg-dom-ingest-row";
                const updateReadout = (val) => {
                    const lipOn = isLipServiceConnected(node);
                    const sourceTag = (val === "Auto (Injected)" && lipOn) ? "INJECTED:" : "TARGET:";
                    resReadout.innerHTML = `
                        <span class="ssg-dom-ingest-label">${sourceTag}</span>
                        <span class="ssg-dom-ingest-val" style="color:${AW_EMERALD};">${computeAutoResolutionPreview(node, val)}</span>
                    `;
                };
                updateReadout(presetW?.value || options[0]);

                select.addEventListener("change", (e) => {
                    const val = e.target.value;
                    node._userSelectedManualBucket = (val !== "Auto (Injected)");
                    if (presetW) {
                        presetW.value = val;
                        if (presetW.callback) presetW.callback(val);
                    }
                    updateReadout(val);
                    if (node.samplerCore) node.samplerCore.commitState();
                });

                autoWrap.appendChild(select);
                autoWrap.appendChild(resReadout);
                viewportCard.appendChild(autoWrap);
            } else if (currentMode === "INGEST") {
                const statusBox = document.createElement("div");
                statusBox.className = "ssg-dom-ingest-status";
                const targetSocket = node.properties?.target_socket ||
                    node.widgets?.find(w => w.name === "target_socket")?.value;
                const socketNode = getSocketNodeForChannel(targetSocket);
                const lane = socketNode?.properties?.bus_lane || 1;
                const inputState = window.SSG_BUS?.channels?.[lane]?.input;
                const resText = inputState?.resolution ? `${inputState.resolution[0]} × ${inputState.resolution[1]}` : "Awaiting Socket Link";
                const maskText = inputState?.has_mask ? "DETECTED" : "NONE (FULL FRAME)";
                statusBox.innerHTML = `
                    <div class="ssg-dom-ingest-row">
                        <span class="ssg-dom-ingest-label">SOURCE:</span>
                        <span class="ssg-dom-ingest-val">${resText}</span>
                    </div>
                    <div class="ssg-dom-ingest-row">
                        <span class="ssg-dom-ingest-label">MASK:</span>
                        <span class="ssg-dom-ingest-val" style="color:${inputState?.has_mask ? AW_EMERALD : AW_TEXT_MUTED};">${maskText}</span>
                    </div>
                `;
                viewportCard.appendChild(statusBox);
            }
        }
        btnMan.addEventListener("click", () => {
            if (node.samplerCore) {
                node.samplerCore.state.topology_state = "MANUAL";
                node.samplerCore.commitState();
            }
            if (typeof node.syncMatrixBaselines === "function") {
                node.syncMatrixBaselines();
            }
            renderViewport();
            node.updateChassisFace();
        });
        btnAuto.addEventListener("click", () => {
            if (node.samplerCore) {
                node.samplerCore.state.topology_state = "AUTO";
                node.samplerCore.commitState();
            }
            if (typeof node.syncMatrixBaselines === "function") {
                node.syncMatrixBaselines();
            }
            renderViewport();
            node.updateChassisFace();
        });
        btnIngest.addEventListener("click", () => {
            if (node.samplerCore) {
                node.samplerCore.state.topology_state = "INGEST";
                node.samplerCore.commitState();
            }
            if (typeof node.syncMatrixBaselines === "function") {
                node.syncMatrixBaselines();
            }
            renderViewport();
            node.updateChassisFace();
        });
        node._ssgSyncDomViewport = renderViewport;
        const widgetOptions = {
            getValue() { return node.samplerCore?.state?.topology_state || "AUTO"; },
            setValue(_) { renderViewport(); },
            computeSize: () => [CHASSIS_WIDTH - 20, (node.samplerCore?.state?.topology_state || "AUTO") === "AUTO" ? 90 : 78]
        };
        if (typeof node.addDOMWidget === "function") {
            const domW = node.addDOMWidget("cockpit", "custom", container, widgetOptions);
            if (domW) {
                domW.serialize = false;
            }
        }
        renderViewport();
    }
    function configureSamplerChassis(node) {
        if (!node || node._ssgSamplerChassisConfigured) return;
        node._ssgSamplerChassisConfigured = true;
        ensureSamplerStyles();
        const widgetsToHide = ["deck_config", "latent_source", "resolution_mode", "width", "height", "resolution_preset", "batch_size"];
        widgetsToHide.forEach(name => {
            const w = node.widgets?.find(x => x.name === name);
            if (w) {
                w.hidden = true;
                w.type = "hidden";
                w.computeSize = () => [0, -4];
            }
        });
        suppressDomManifest(node, widgetsToHide);
        configureStandardChassis(node, {
            id: "ssg_hold_my_beer_launcher_btn",
            label: "⚙ Advanced Settings",
            onClick: () => {
                if (node.samplerCore) node.samplerCore.mountModal("overview");
            }
        }, CHASSIS_WIDTH);

        // ── Position 3 Unified Telemetry Banner ──
        if (!node._ssgHmbBannerWidget) {
            const bannerEl = document.createElement("div");
            bannerEl.className = "ssg-hmb-status-banner";
            bannerEl.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.45); background: #0A0D13; color: #00E5FF;";
            bannerEl.textContent = "FAST PASS · SEAM: 0.22 · TILED VAE";

            const bannerW = node.addDOMWidget("ssg_hmb_status_banner", "custom", bannerEl, {
                serialize: false,
                hideOnZoom: false
            });
            if (bannerW) {
                bannerW.computeSize = (width) => [width || CHASSIS_WIDTH, 38];
                node._ssgHmbBannerWidget = bannerW;
            }
            node._statusBanner = bannerEl;
        }

        node.updateStatusBanner = function () {
            const banner = this._statusBanner;
            if (!banner) return;
            const setBanner = (text, color, borderColor) => {
                banner.textContent = text;
                banner.title = text;
                banner.style.color = color;
                banner.style.borderColor = borderColor;
                banner.style.background = "#0A0D13";
            };

            if (isNodeHardBypassed(this)) {
                setBanner("BYPASSED", "#F59E0B", "rgba(245, 158, 11, 0.45)");
                return;
            }

            const st = this.samplerCore?.state || {};
            const lane = this.samplerCore ? this.samplerCore.getBusLane() : 1;
            const busLane = window.SSG_BUS?.channels?.[lane];
            const regStack = busLane?.loras?.regional_stack;
            const regMap = busLane?.prompting?.regional_lora_map;
            let charLoraCount = 0;
            if (Array.isArray(regStack) && regStack.length > 0) {
                charLoraCount = regStack.length;
            } else if (regMap && typeof regMap === "object") {
                charLoraCount = Object.keys(regMap).length;
            }

            const backend = this._lastBackendStatus;
            const routingMode = String(st.v8_routing_mode || "AUTO").toUpperCase();
            const highway = SSGBusEngine.getHighwaySignal(this);
            const activeFamily = String(highway?.family_key || st.target_model || "sdxl_base").toLowerCase();
            const isDistilled = /(turbo|lightning|schnell|fast)/.test(activeFamily);
            const isClassicUnet = !isDistilled && /^(sd15|sd2|sdxl|pony|illustrious|noob|kolors)/.test(activeFamily);
            const isKrea2 = !isDistilled && activeFamily.startsWith("krea2");

            const backendEngine = (backend && backend.lane === lane) ? String(backend.engine || "") : "";
            let isV8 = false;
            let engineLabel = "FAST PASS";
            let isSinglePassRegional = false;

            if (routingMode === "FORCE_V8") {
                isV8 = true;
                engineLabel = "V8 MULTI-PASS";
            } else if (routingMode === "FAST_SINGLE") {
                isV8 = false;
                engineLabel = (isClassicUnet && charLoraCount > 0) ? "NATIVE HOOKS" : "FAST PASS";
                isSinglePassRegional = (isClassicUnet && charLoraCount > 0);
            } else if (backendEngine === "unet_native_hooks" || (isClassicUnet && charLoraCount > 0)) {
                isV8 = false;
                isSinglePassRegional = true;
                engineLabel = "NATIVE HOOKS";
            } else if (backendEngine === "dit_single_pass_regional" || (isKrea2 && charLoraCount > 0)) {
                isV8 = false;
                isSinglePassRegional = true;
                engineLabel = "DIT REGIONAL";
            } else if (backendEngine === "v8_full_canvas" || backendEngine === "hybrid_bulldog") {
                isV8 = true;
                engineLabel = "V8 MULTI-PASS";
            } else if (!isDistilled && !isClassicUnet && !isKrea2 && charLoraCount > 0) {
                isV8 = true;
                engineLabel = "V8 MULTI-PASS";
            } else {
                isV8 = Boolean(backend && backend.lane === lane && backend.v8_engine_active && charLoraCount === 0 && !busLane?.loras);
                engineLabel = isV8 ? "V8 MULTI-PASS" : "FAST PASS";
            }

            const blendVal = isV8 ? Number(st.blend_denoise !== undefined ? st.blend_denoise : 0.22) : 0.0;
            const seamOn = isV8 && Boolean(st.enable_seam_blend !== false) && blendVal > 0;
            const seamLabel = seamOn ? `SEAM: ${blendVal.toFixed(2)}` : "SEAM: OFF";
            const vaeLabel = (st.tiled_vae !== false) ? "TILED VAE" : "STD VAE";
            const summary = `${engineLabel} · ${seamLabel} · ${vaeLabel}`;

            if (isV8 || isSinglePassRegional) {
                setBanner(summary, AW_EMERALD, "rgba(0, 255, 102, 0.45)");
            } else {
                setBanner(summary, AW_BLUE, "rgba(0, 229, 255, 0.45)");
            }
        };

        mountDomFaceCockpit(node);
        const denoiseWidget = node.widgets?.find(w => w.name === "denoise");
        if (denoiseWidget && !denoiseWidget._ssgDenoiseHooked) {
            const origDenoiseCb = denoiseWidget.callback;
            denoiseWidget.callback = function (v) {
                if (!node._programmaticDenoiseSet) {
                    node._denoiseUserOverridden = true;
                }
                if (origDenoiseCb) origDenoiseCb.apply(this, arguments);
            };
            denoiseWidget._ssgDenoiseHooked = true;
        }
        node.syncMatrixBaselines = () => {
            const highway = SSGBusEngine.getHighwaySignal(node);
            const familyKey = highway.is_bound ? (highway.family_key || "sdxl_base") : (node.samplerCore?.state?.target_model || "sdxl_base");
            const spec = highway.spec || getTaxonomySpec(familyKey);
            if (spec) {
                const targetSocket = node.properties?.target_socket ||
                    node.widgets?.find(w => w.name === "target_socket")?.value || "Unbound";
                const modelName = highway.model_name || "";
                const isRegionalMode = Boolean(node.samplerCore?.isRegionalCanvasActive?.());
                const currentSig = `${targetSocket}_${familyKey}_${modelName}_${isRegionalMode ? "regional" : "global"}`;

                if (node._lastArchitectureKey && node._lastArchitectureKey !== familyKey) {
                    node._denoiseUserOverridden = false;
                    node._lastIngestMaskState = null;
                }
                node._lastArchitectureKey = familyKey;
                const setW = (name, val) => {
                    const w = node.widgets?.find(x => x.name === name);
                    if (w && val !== undefined) {
                        if (typeof w.setValue === "function") {
                            w.setValue(val);
                        } else {
                            w.value = val;
                        }
                    }
                };

                node.saveCheckpointMemory = () => {
                if (node._programmaticSolverSet) return;
                const activeHw = SSGBusEngine.getHighwaySignal(node);
                const activeModel = activeHw?.model_name || "";
                if (!activeModel || activeModel === "None") return;
                const activeFk = activeHw?.is_bound ? (activeHw.family_key || "sdxl_base") : (node.samplerCore?.state?.target_model || "sdxl_base");
                const activeSpec = activeHw?.spec || getTaxonomySpec(activeFk);
                const activeIsNativeHiResDiT = isNativeHiResDiTFamily(activeFk, activeSpec);
                const activeHasPatcher = Boolean(activeSpec?.sampling_patcher);
                const activeIsRegional = Boolean(node.samplerCore?.isRegionalCanvasActive?.());
                const st = node.samplerCore?.state || {};
                clearTimeout(node._saveMemTimer);
                node._saveMemTimer = setTimeout(() => {
                    const memPayload = {
                        steps: node.widgets?.find(x => x.name === "steps")?.value,
                        cfg: node.widgets?.find(x => x.name === "cfg")?.value,
                        sampler_name: node.widgets?.find(x => x.name === "sampler_name")?.value,
                        scheduler: node.widgets?.find(x => x.name === "scheduler")?.value,
                        rescale_cfg: Number(st.rescale_cfg || 0.0),
                        rescale_cfg_enabled: Boolean(st.rescale_cfg_enabled),
                        flowmatch_shift: Number(st.flowmatch_shift || 0.0),
                        flowmatch_shift_enabled: activeHasPatcher ? Boolean(st.flowmatch_shift_enabled) : false,
                        embedded_guidance: Number(st.embedded_guidance || 0.0),
                        embedded_guidance_enabled: Boolean(st.embedded_guidance_enabled),
                        pag_scale: Number(st.pag_scale || 0.0),
                        pag_enabled: Boolean(st.pag_enabled),
                        nag_enabled: Boolean(st.nag_enabled),
                        nag_scale: Number(st.nag_scale || 5.0),
                        nag_alpha: Number(st.nag_alpha || 0.25),
                        nag_tau: Number(st.nag_tau || 2.5),
                        hires_scale: activeIsNativeHiResDiT ? "OFF" : (st.hires_scale || "OFF"),
                        hires_denoise: Number(st.hires_denoise || 0.35),
                        hires_steps: Number(st.hires_steps || 0)
                    };
                    if (activeIsRegional && st.regional_denoise !== undefined) {
                        memPayload.regional_denoise = Number(st.regional_denoise);
                    }
                    fetch("/ssg/hmb/sampler_memory/save", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            model_name: activeModel,
                            family_key: activeFk,
                            is_regional: activeIsRegional,
                            sampler_memory: memPayload
                        })
                    }).catch(() => {});
                }, 150);
            };

            // Hook manual solver widget changes to persist immediately per exact checkpoint
            ["steps", "cfg", "sampler_name", "scheduler"].forEach(wName => {
                const w = node.widgets?.find(x => x.name === wName);
                if (w && !w._ssgSamplerHooked) {
                    w._ssgSamplerHooked = true;
                    const origCb = w.callback;
                    w.callback = function (val) {
                        if (origCb) origCb.apply(this, arguments);
                        if (!node._programmaticSolverSet) {
                            node.saveCheckpointMemory();
                        }
                    };
                }
            });

            // Only hydrate solver and DiT settings on a genuine checkpoint or global/regional profile change
            if (node._activeModelSignature !== currentSig) {
                node._activeModelSignature = currentSig;
                const regOv = (isRegionalMode && spec.regional_overrides && typeof spec.regional_overrides === "object")
                    ? spec.regional_overrides
                    : {};
                const applyMatrixFallback = () => {
                    let targetSteps = (regOv.steps !== undefined) ? Number(regOv.steps) : spec.baseline_steps;
                    if (targetSteps === undefined) {
                        targetSteps = Array.isArray(spec.standard_steps) ? spec.standard_steps[0] : 25;
                    }
                    let targetCfg = (regOv.cfg !== undefined) ? Number(regOv.cfg) : spec.baseline_cfg;
                    if (targetCfg === undefined) {
                        targetCfg = Array.isArray(spec.target_cfg) ? spec.target_cfg[0] : 6.5;
                    }
                    const targetSampler = regOv.sampler || regOv.sampler_name || spec.baseline_sampler || "euler";
                    node._programmaticSolverSet = true;
                    setW("steps", targetSteps);
                    setW("cfg", targetCfg);
                    setW("sampler_name", targetSampler);
                    let targetScheduler = regOv.scheduler || spec.baseline_scheduler || "normal";
                    if (
                        targetScheduler === IDEOGRAM_46_SCHEDULER_NAME &&
                        node.samplerCore &&
                        node.samplerCore.state.ideogram46_scheduler_enabled === false
                    ) {
                        targetScheduler = "simple";
                    }
                    setW("scheduler", targetScheduler);
                    if (node.samplerCore) {
                        const effectiveSpecForShift = (regOv.flowmatch_shift !== undefined)
                            ? Object.assign({}, spec, { flowmatch_shift: regOv.flowmatch_shift })
                            : spec;
                        const { shiftVal, shouldEnableShift } = resolveFlowMatchShiftDefaults(effectiveSpecForShift);
                        const effEmbRaw = (regOv.embedded_guidance !== undefined) ? regOv.embedded_guidance : spec.embedded_guidance;
                        const hasEmb = (effEmbRaw !== null && effEmbRaw !== undefined);
                        node.samplerCore.state.target_model = familyKey;
                        node.samplerCore.state.hires_scale = "OFF";
                        setW("hires_scale", "OFF");
                        node.samplerCore.state.rescale_cfg = 0.0;
                        node.samplerCore.state.rescale_cfg_enabled = false;
                        node.samplerCore.state.dyn_threshold_enabled = false;
                        node.samplerCore.state.flowmatch_shift = shiftVal;
                        node.samplerCore.state.flowmatch_shift_enabled = shouldEnableShift;
                        node.samplerCore.state.embedded_guidance = hasEmb ? Number(effEmbRaw) : 0.0;
                        node.samplerCore.state.embedded_guidance_enabled = hasEmb;
                        node.samplerCore.state.pag_scale = 0.0;
                        node.samplerCore.state.pag_enabled = false;
                        node.samplerCore.state.nag_enabled = false;
                        if (isRegionalMode && regOv.regional_denoise !== undefined) {
                            node.samplerCore.state.regional_denoise = Number(regOv.regional_denoise);
                        }
                        node.samplerCore.commitState();
                    }
                    node._programmaticSolverSet = false;
                };

                if (modelName && modelName !== "None") {
                    const regFlag = isRegionalMode ? "1" : "0";
                    fetch(`/ssg/hmb/sampler_memory/load?model=${encodeURIComponent(modelName)}&family=${encodeURIComponent(familyKey)}&regional=${regFlag}`)
                        .then(r => r.ok ? r.json() : null)
                        .then(data => {
                            if (node._activeModelSignature !== currentSig) return;
                            if (data?.success && data.sampler_memory && Object.keys(data.sampler_memory).length > 0) {
                                const mem = data.sampler_memory;
                                node._programmaticSolverSet = true;
                                if (mem.steps !== undefined) setW("steps", mem.steps);
                                if (mem.cfg !== undefined) setW("cfg", mem.cfg);
                                if (mem.sampler_name) setW("sampler_name", mem.sampler_name);
                                if (mem.scheduler) setW("scheduler", mem.scheduler);
                                if (node.samplerCore) {
                                    node.samplerCore.state.target_model = familyKey;
                                    if (mem.regional_denoise !== undefined) {
                                        node.samplerCore.state.regional_denoise = Number(mem.regional_denoise);
                                    }
                                    if (mem.rescale_cfg !== undefined) node.samplerCore.state.rescale_cfg = Number(mem.rescale_cfg);
                                    if (mem.rescale_cfg_enabled !== undefined) {
                                        node.samplerCore.state.rescale_cfg_enabled = Boolean(mem.rescale_cfg_enabled);
                                    } else if (mem.rescale_cfg !== undefined) {
                                        node.samplerCore.state.rescale_cfg_enabled = Number(mem.rescale_cfg) > 0;
                                    }
                                    if (mem.flowmatch_shift !== undefined) node.samplerCore.state.flowmatch_shift = Number(mem.flowmatch_shift);
                                    if (mem.flowmatch_shift_enabled !== undefined) {
                                        node.samplerCore.state.flowmatch_shift_enabled = Boolean(mem.flowmatch_shift_enabled);
                                    } else if (mem.flowmatch_shift !== undefined) {
                                        node.samplerCore.state.flowmatch_shift_enabled = Number(mem.flowmatch_shift) > 0;
                                    }
                                    const { patcher: specPatcher, shiftVal: specShiftVal } = resolveFlowMatchShiftDefaults(spec);
                                    if (!specPatcher) {
                                        node.samplerCore.state.flowmatch_shift_enabled = false;
                                        if (!Number(node.samplerCore.state.flowmatch_shift || 0.0) && specShiftVal > 0.0) {
                                            node.samplerCore.state.flowmatch_shift = specShiftVal;
                                        }
                                    }
                                    if (mem.embedded_guidance !== undefined) node.samplerCore.state.embedded_guidance = Number(mem.embedded_guidance);
                                    if (mem.embedded_guidance_enabled !== undefined) {
                                        node.samplerCore.state.embedded_guidance_enabled = Boolean(mem.embedded_guidance_enabled);
                                    } else if (mem.embedded_guidance !== undefined) {
                                        node.samplerCore.state.embedded_guidance_enabled = Number(mem.embedded_guidance) > 0;
                                    }
                                    if (mem.pag_scale !== undefined) node.samplerCore.state.pag_scale = Number(mem.pag_scale);
                                    if (mem.pag_enabled !== undefined) {
                                        node.samplerCore.state.pag_enabled = Boolean(mem.pag_enabled);
                                    } else if (mem.pag_scale !== undefined) {
                                        node.samplerCore.state.pag_enabled = Number(mem.pag_scale) > 0;
                                    }
                                    if (mem.nag_enabled !== undefined) node.samplerCore.state.nag_enabled = Boolean(mem.nag_enabled);
                                    if (mem.nag_scale !== undefined) node.samplerCore.state.nag_scale = Number(mem.nag_scale);
                                    if (mem.nag_alpha !== undefined) node.samplerCore.state.nag_alpha = Number(mem.nag_alpha);
                                    if (mem.nag_tau !== undefined) node.samplerCore.state.nag_tau = Number(mem.nag_tau);
                                    const isNativeHiResDiT = isNativeHiResDiTFamily(familyKey, spec);
                                    const effectiveHires = isNativeHiResDiT ? "OFF" : (mem.hires_scale || "OFF");
                                    node.samplerCore.state.hires_scale = effectiveHires;
                                    setW("hires_scale", effectiveHires);
                                    if (mem.hires_denoise !== undefined) node.samplerCore.state.hires_denoise = Number(mem.hires_denoise);
                                    if (mem.hires_steps !== undefined) node.samplerCore.state.hires_steps = Number(mem.hires_steps);
                                    node.samplerCore.commitState();
                                }
                                node._programmaticSolverSet = false;
                            } else {
                                applyMatrixFallback();
                            }
                        })
                        .catch(() => applyMatrixFallback());
                } else {
                    applyMatrixFallback();
                }
            }
                const currentTopology = node.samplerCore?.state?.topology_state || "AUTO";
                const lastTopology = node._lastTopologyState;
                if (currentTopology === "INGEST") {
                    const targetSocket = node.properties?.target_socket ||
                        node.widgets?.find(w => w.name === "target_socket")?.value;
                    const socketNode = getSocketNodeForChannel(targetSocket);
                    const lane = socketNode?.properties?.bus_lane || 1;
                    const inputState = window.SSG_BUS?.channels?.[lane]?.input;
                    const hasMask = Boolean(inputState?.has_mask);
                    const enteredIngest = (lastTopology !== "INGEST");
                    const maskStateFlipped = (node._lastIngestMaskState !== hasMask);
                    if (enteredIngest || maskStateFlipped || !node._denoiseUserOverridden) {
                        const targetDenoise = hasMask
                            ? (spec.denoise_masked !== undefined ? spec.denoise_masked : 0.70)
                            : (spec.denoise_unmasked !== undefined ? spec.denoise_unmasked : 0.30);
                        node._programmaticDenoiseSet = true;
                        setW("denoise", targetDenoise);
                        node._programmaticDenoiseSet = false;
                        node._denoiseUserOverridden = false;
                        node._lastIngestMaskState = hasMask;
                    }
                } else {
                    if (lastTopology === "INGEST") {
                        node._programmaticDenoiseSet = true;
                        setW("denoise", 1.0);
                        node._programmaticDenoiseSet = false;
                        node._denoiseUserOverridden = false;
                        node._lastIngestMaskState = null;
                    }
                }
                node._lastTopologyState = currentTopology;
                if (node.samplerCore && node.samplerCore.state.target_model !== familyKey) {
                    node.samplerCore.state.target_model = familyKey;
                    node.samplerCore.commitState(true);
                }
                node.setDirtyCanvas(true, true);
            }
        };
        const presetWidget = node.widgets?.find(w => w.name === "resolution_preset");
        node.syncResolutionPresets = () => {
            if (!presetWidget) return;
            const highway = SSGBusEngine.getHighwaySignal(node);
            const familyKey = highway.family_key || node.samplerCore?.state?.target_model || "sdxl_base";
            const spec = highway.spec || getTaxonomySpec(familyKey);
            const nativeBuckets = spec.native_resolutions || ["1024x1024"];
            const lipConnected = isLipServiceConnected(node);
            const formattedPresets = lipConnected ? ["Auto (Injected)"] : [];
            nativeBuckets.forEach(b => {
                const parts = b.split("x");
                if (parts.length === 2) {
                    const tag = calculateAspectLabel(parseInt(parts[0], 10), parseInt(parts[1], 10));
                    formattedPresets.push(`${b} (${tag})`);
                } else {
                    formattedPresets.push(b);
                }
            });
            presetWidget.options = presetWidget.options || {};
            presetWidget.options.values = formattedPresets;
            if (lipConnected && !node._userSelectedManualBucket) {
                presetWidget.value = "Auto (Injected)";
            } else if (!formattedPresets.includes(presetWidget.value)) {
                presetWidget.value = formattedPresets[0];
            }
            if (node._ssgSyncDomViewport) {
                node._ssgSyncDomViewport();
            }
        };
        const socketWidget = node.widgets?.find(w => w.name === "target_socket");
        if (socketWidget && !socketWidget._ssgTargetHooked) {
            const origCb = socketWidget.callback;
            socketWidget.callback = function (v) {
                if (origCb) origCb.apply(this, arguments);
                node.properties = node.properties || {};
                node.properties.target_socket = v;
                node._activeModelSignature = null;
                node._denoiseUserOverridden = false;
                node._lastIngestMaskState = null;
                if (!v || v === "None" || v === "Unbound" || v === "No Sockets Available") {
                    clearOwnedBusEntries(node, null);
                } else {
                    const nextLane = node.samplerCore ? node.samplerCore.getBusLane() : 0;
                    clearOwnedBusEntries(node, nextLane > 0 ? nextLane : null);
                }
                if (node.samplerCore) node.samplerCore.commitState();
                if (typeof node.syncMatrixBaselines === "function") node.syncMatrixBaselines();
                if (typeof node.syncResolutionPresets === "function") node.syncResolutionPresets();
                if (typeof node.syncSeedLock === "function") node.syncSeedLock();
                if (node._ssgSyncDomViewport) node._ssgSyncDomViewport();
                node.setDirtyCanvas(true, true);
            };
            socketWidget._ssgTargetHooked = true;
        }
        const reorderWidgets = () => {
            if (!Array.isArray(node.widgets)) return;
            const sockW = node.widgets.find(w => w.name === "target_socket");
            const btnW = node.widgets.find(w => w.ssg_id === "ssg_hold_my_beer_launcher_btn");
            const bannerW = node.widgets.find(w => w.name === "ssg_hmb_status_banner");
            const coreSet = new Set([sockW, btnW, bannerW]);
            const otherWidgets = node.widgets.filter(w => !coreSet.has(w));
            node.widgets = [sockW, btnW, bannerW, ...otherWidgets].filter(Boolean);
        };
        node.reorderWidgets = reorderWidgets;
        reorderWidgets();
        node.computeNaturalHeight = function () {
            let total = 34;
            (this.widgets || []).forEach(w => {
                if (w.hidden || w.options?.hidden || w.type === "hidden") return;
                if (w.name === "cockpit" || w.ssg_id === "ssg_cockpit_view") {
                    total += (this.samplerCore?.state?.topology_state || "AUTO") === "AUTO" ? 98 : 86;
                    return;
                }
                if (typeof w.computeSize === "function") {
                    total += (w.computeSize(CHASSIS_WIDTH)[1] || 24) + 4;
                } else {
                    total += (w.height || 24) + 4;
                }
            });
            return total + 12;
        };
        node.computeSize = function () {
            const h = node.computeNaturalHeight ? node.computeNaturalHeight() : 430;
            return [CHASSIS_WIDTH, h];
        };
        node.updateChassisFace = () => {
            const topState = node.samplerCore?.state?.topology_state || "AUTO";
            const isIngest = (topState === "INGEST");
            const isAuto = (topState === "AUTO");
            const latW = node.widgets?.find(w => w.name === "latent_source");
            const resW = node.widgets?.find(w => w.name === "resolution_mode");
            if (latW) latW.value = !isIngest;
            if (resW) resW.value = isAuto;
            if (node._ssgSyncDomViewport) {
                node._ssgSyncDomViewport();
            }
            if (typeof node.updateStatusBanner === "function") {
                node.updateStatusBanner();
            }
            applyHardBypassVisualState(node);
            node.title = "SSG Hold My Beer";
            const h = node.computeNaturalHeight ? node.computeNaturalHeight() : 430;
            node.size = [CHASSIS_WIDTH, h];
            if (typeof node.setSize === "function") node.setSize([CHASSIS_WIDTH, h]);
            if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        };
        node.getHUDModeBadge = () => {
            const topState = node.samplerCore?.state?.topology_state || "AUTO";
            const hiresVal = node.samplerCore?.state?.hires_scale || "OFF";
            let topColor = AW_EMERALD;
            let topBg = "rgba(0, 255, 102, 0.15)";
            let topTitle = "Auto Tracking Active (Python Injected). Click for Manual.";
            if (topState === "INGEST") {
                topColor = SSG_COLOR_ICE_BLUE;
                topBg = "rgba(56, 189, 248, 0.15)";
                topTitle = "Reading Socket Latent Wire. Commands Mugshot VAE Encode. Click for Auto.";
            } else if (topState === "MANUAL") {
                topColor = AW_BLUE;
                topBg = "rgba(0, 229, 255, 0.15)";
                topTitle = "Manual Dimensions Locked. Click for Ingestion.";
            }
            let hrText = "OFF";
            let hrColor = "#64748B";
            let hrBg = "rgba(100, 116, 139, 0.2)";
            let hrTitle = "Hi-Res Refiner OFF. Click for 1.5x Latent Refine.";
            if (hiresVal === "1.5x") {
                hrText = "1.5";
                hrColor = SSG_COLOR_ICE_BLUE;
                hrBg = "rgba(56, 189, 248, 0.15)";
                hrTitle = "1.5x Bislerp Latent Refine Active. Click for 2.0x.";
            } else if (hiresVal === "2.0x") {
                hrText = "2.0";
                hrColor = AW_EMERALD;
                hrBg = "rgba(0, 255, 102, 0.15)";
                hrTitle = "2.0x Bislerp Latent Refine Active. Click to turn OFF.";
            }
            return [
                {
                    type: "toggle",
                    text: topState,
                    color: topColor,
                    bgColor: topBg,
                    title: topTitle,
                    onToggle: () => {
                        if (node.samplerCore) {
                            if (topState === "AUTO") node.samplerCore.state.topology_state = "MANUAL";
                            else if (topState === "MANUAL") node.samplerCore.state.topology_state = "INGEST";
                            else node.samplerCore.state.topology_state = "AUTO";
                            node.samplerCore.commitState();
                            if (typeof node.syncMatrixBaselines === "function") {
                                node.syncMatrixBaselines();
                            }
                            node.updateChassisFace();
                        }
                    }
                },
                {
                    type: "toggle",
                    text: hrText,
                    color: hrColor,
                    bgColor: hrBg,
                    title: hrTitle,
                    onToggle: () => {
                        if (node.samplerCore) {
                            let nextHr = "OFF";
                            if (hiresVal === "OFF") nextHr = "1.5x";
                            else if (hiresVal === "1.5x") nextHr = "2.0x";
                            node.samplerCore.state.hires_scale = nextHr;
                            const hiresWidget = node.widgets?.find(w => w.name === "hires_scale");
                            if (hiresWidget) hiresWidget.value = nextHr;
                            node.samplerCore.commitState();
                            if (typeof node.saveCheckpointMemory === "function") node.saveCheckpointMemory();
                            node.updateChassisFace();
                        }
                    }
                }
            ];
        };
        const bindSocketSeedObserver = (socketNode) => {
            if (node._observedSeedSocket === socketNode) return;
            if (node._observedSeedSocket && node._observedSeedSocket._ssgSeedLockObservers) {
                node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
            }
            node._observedSeedSocket = socketNode || null;
            if (!socketNode) return;
            if (!socketNode._ssgSeedLockObservers) {
                socketNode._ssgSeedLockObservers = new Set();
                const origSockConn = socketNode.onConnectionsChange;
                socketNode.onConnectionsChange = function () {
                    if (origSockConn) origSockConn.apply(this, arguments);
                    socketNode._ssgSeedLockObservers.forEach(cb => {
                        try { cb(); } catch (_) {}
                    });
                };
            }
            socketNode._ssgSeedLockObservers.add(node.syncSeedLock);
        };
        if (node._observedSeedSocket?._ssgSeedLockObservers && node.syncSeedLock) {
            node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
            node._observedSeedSocket = null;
        }
        node.syncSeedLock = () => {
            const targetSocket = node.properties?.target_socket ||
                node.widgets?.find(w => w.name === "target_socket")?.value;
            const socketNode = getSocketNodeForChannel(targetSocket);
            bindSocketSeedObserver(socketNode);
            const seedLinked = isSeedInputLinked(node, socketNode);
            applySeedWidgetVisibility(node, seedLinked);
            if (typeof node.updateChassisFace === "function") {
                node.updateChassisFace();
            }
        };

        ensureModelMatrixLoaded().then(() => {
            if (isCanvasHydrating(node)) return;
            node.syncMatrixBaselines();
            node.syncResolutionPresets();
            node.syncSeedLock();
        });
    }
    app.registerExtension({
        name: "SSG.HoldMyBeer.Deck",
        async nodeCreated(node) {
            if (node.comfyClass !== "SSGHoldMyBeer" && node.type !== "SSGHoldMyBeer") return;
            try {
                node._activeModelSignature = null;
                node._lastTopologyState = null;
                node._lastIngestMaskState = null;
                node._denoiseUserOverridden = false;
                node._programmaticDenoiseSet = false;
                node._ssgHmbHydratedDone = false;
                if (node._ssgLoadedFromGraph === undefined) node._ssgLoadedFromGraph = false;
                node._ssgUserEditedDefaults = false;
                if (!node._ssgHmbConfigureHooked) {
                    node._ssgHmbConfigureHooked = true;
                    const origOnConfigure = node.onConfigure;
                    node.onConfigure = function () {
                        this._ssgLoadedFromGraph = true;
                        if (origOnConfigure) origOnConfigure.apply(this, arguments);
                    };
                }
                node.samplerCore = new SSGSamplerCore(node, app);
                node._ssgFactoryReset = async (opts = {}) => {
                    if (node.samplerCore && typeof node.samplerCore.executeModalSettingsReset === "function") {
                        await node.samplerCore.executeModalSettingsReset(null, { skipRemoteDefaults: Boolean(opts?.skipRemoteDefaults) });
                    }
                };
                node._ssgMatrixReset = async (opts = {}) => {
                    if (node.samplerCore && typeof node.samplerCore.executeMasterReset === "function") {
                        await node.samplerCore.executeMasterReset(null, { skipRemoteReset: Boolean(opts?.skipRemoteReset) });
                    }
                    if (typeof node.syncResolutionPresets === "function") {
                        node.syncResolutionPresets();
                    }
                    if (typeof node.updateStatusBanner === "function") {
                        node.updateStatusBanner();
                    }
                };
                configureSamplerChassis(node);
                node.samplerCore.hydrateModuleDefaults();
                const onNetworkUpdated = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
                    if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                        return;
                    }
                    if (isHydratedEvt) {
                        node._ssgHmbHydratedDone = true;
                    }
                    if (node.graph) {
                        if (node.samplerCore) {
                            const liveLane = node.samplerCore.getBusLane();
                            if (liveLane === 0) {
                                clearOwnedBusEntries(node, null);
                            } else {
                                clearOwnedBusEntries(node, liveLane);
                            }
                            if (node.samplerCore.state.bus_lane !== liveLane || isHydratedEvt) {
                                node.samplerCore.commitState(liveLane === 0);
                            }
                        }
                        if (typeof node.syncMatrixBaselines === "function") {
                            node.syncMatrixBaselines();
                        }
                        if (typeof node.syncResolutionPresets === "function") {
                            node.syncResolutionPresets();
                        }
                        if (typeof node.syncSeedLock === "function") {
                            node.syncSeedLock();
                        }
                        node.updateChassisFace();
                    }
                };
                const onMatrixHydrated = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    if (isCanvasHydrating(node)) return;
                    onNetworkUpdated(e);
                };
                const onBusLaneUpdated = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    if (isCanvasHydrating(node)) return;
                    const src = e?.detail?.source;
                    if (src && src !== "model_loader" && src !== "prompting" && src !== "input") return;
                    if (node.graph) {
                        const targetSocket = node.properties?.target_socket ||
                            node.widgets?.find(w => w.name === "target_socket")?.value;
                        const socketNode = getSocketNodeForChannel(targetSocket);
                        const lane = socketNode?.properties?.bus_lane || 1;
                        if (e?.detail?.lane === lane) {
                            const busLane = window.SSG_BUS?.channels?.[lane];
                            const incomingAspect = e?.detail?.aspect_ratio ||
                                busLane?.optics?.aspect_ratio ||
                                busLane?.prompting?.aspect_ratio ||
                                busLane?.aspect_ratio;
                            if (incomingAspect && node.samplerCore) {
                                if (node.samplerCore.state.aspect_intent !== incomingAspect) {
                                    node.samplerCore.state.aspect_intent = incomingAspect;
                                    node.samplerCore.commitState();
                                }
                            }
                            if (node._ssgSyncDomViewport) {
                                node._ssgSyncDomViewport();
                            }
                            if (typeof node.updateStatusBanner === "function") {
                                node.updateStatusBanner();
                            }
                        }
                    }
                };
                const onHardBypassChanged = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    applyHardBypassVisualState(node);
                    if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                };
                const onBackendHmbStatus = (e) => {
                    const d = e?.detail;
                    if (!d || !isNodeOnActiveCanvas(node)) return;
                    if (d.node_id && String(d.node_id) !== String(node.id)) return;
                    node._lastBackendStatus = d;
                    if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                };
                const onAspectUpdated = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    if (isCanvasHydrating(node)) return;
                    if (node.graph) {
                        const targetSocket = node.properties?.target_socket ||
                            node.widgets?.find(w => w.name === "target_socket")?.value;
                        const socketNode = getSocketNodeForChannel(targetSocket);
                        const lane = socketNode?.properties?.bus_lane || 1;
                        if (e?.detail?.lane === lane && e?.detail?.aspect_ratio && node.samplerCore) {
                            node._liveResolvedSize = null;
                            node.samplerCore.state.aspect_intent = e.detail.aspect_ratio;
                            node.samplerCore.commitState();
                            if (node._ssgSyncDomViewport) {
                                node._ssgSyncDomViewport();
                            }
                        }
                    }
                };
                const onLiveHmbResolution = (e) => {
                    const d = e?.detail;
                    if (!d || !node.graph) return;
                    const targetSocket = node.properties?.target_socket ||
                        node.widgets?.find(w => w.name === "target_socket")?.value;
                    const socketNode = getSocketNodeForChannel(targetSocket);
                    const lane = socketNode?.properties?.bus_lane || 1;
                    if (d.lane === lane) {
                        node._liveResolvedSize = {
                            width: d.width,
                            height: d.height,
                            aspect: d.aspect
                        };
                        if (node._ssgSyncDomViewport) {
                            node._ssgSyncDomViewport();
                        }
                    }
                };
                window.addEventListener("ssg:network_updated", onNetworkUpdated);
                window.addEventListener("ssg:socket_lane_changed", onNetworkUpdated);
                window.addEventListener("ssg:bus_sync_tick", onNetworkUpdated);
                window.addEventListener("ssg:bus_lane_flushed", onNetworkUpdated);
                window.addEventListener("ssg:canvas_hydrated", onNetworkUpdated);
                window.addEventListener("ssg:matrix_hydrated", onMatrixHydrated);
                window.addEventListener("ssg:bus_lane_updated", onBusLaneUpdated);
                window.addEventListener("ssg:aspect_ratio_updated", onAspectUpdated);
                window.addEventListener("ssg:hard_bypass_changed", onHardBypassChanged);
                api.addEventListener("ssg_hmb_resolution", onLiveHmbResolution);
                api.addEventListener("ssg_hmb_status", onBackendHmbStatus);
                const origConnHmb = node.onConnectionsChange;
                node.onConnectionsChange = function () {
                    if (origConnHmb) origConnHmb.apply(this, arguments);
                    if (!isCanvasHydrating(node) && typeof node.syncSeedLock === "function") node.syncSeedLock();
                };
                if (!isCanvasHydrating(node)) {
                    if (typeof node.syncSeedLock === "function") node.syncSeedLock();
                    if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                }
                const origOnRemoved = node.onRemoved;
                node.onRemoved = function () {
                    clearOwnedBusEntries(node, null);
                    if (node._observedSeedSocket?._ssgSeedLockObservers && node.syncSeedLock) {
                        node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
                        node._observedSeedSocket = null;
                    }
                    if (node.samplerCore?.busUnsubscribe) {
                        node.samplerCore.busUnsubscribe();
                        node.samplerCore.busUnsubscribe = null;
                    }
                    window.removeEventListener("ssg:network_updated", onNetworkUpdated);
                    window.removeEventListener("ssg:socket_lane_changed", onNetworkUpdated);
                    window.removeEventListener("ssg:bus_sync_tick", onNetworkUpdated);
                    window.removeEventListener("ssg:bus_lane_flushed", onNetworkUpdated);
                    window.removeEventListener("ssg:canvas_hydrated", onNetworkUpdated);
                    window.removeEventListener("ssg:matrix_hydrated", onMatrixHydrated);
                    window.removeEventListener("ssg:bus_lane_updated", onBusLaneUpdated);
                    window.removeEventListener("ssg:aspect_ratio_updated", onAspectUpdated);
                    window.removeEventListener("ssg:hard_bypass_changed", onHardBypassChanged);
                    api.removeEventListener("ssg_hmb_resolution", onLiveHmbResolution);
                    api.removeEventListener("ssg_hmb_status", onBackendHmbStatus);
                    if (origOnRemoved) origOnRemoved.apply(this, arguments);
                };
            } catch (err) {
                console.error("[SSG Hold My Beer] Initialization fault in nodeCreated:", err);
            }
        },
        async loadedGraphNode(node) {
            if (node.comfyClass === "SSGHoldMyBeer" || node.type === "SSGHoldMyBeer") {
                node._ssgLoadedFromGraph = true;
                node._activeModelSignature = null;
                node._lastTopologyState = null;
                node._lastIngestMaskState = null;
                node._denoiseUserOverridden = false;
                node._programmaticDenoiseSet = false;
                node._ssgHmbHydratedDone = false;
                const widgetsToHide = ["deck_config", "latent_source", "resolution_mode", "width", "height", "resolution_preset", "batch_size"];
                suppressDomManifest(node, widgetsToHide);
                if (node.samplerCore) {
                    node.samplerCore.state = node.samplerCore.loadState();
                    if (!isCanvasHydrating(node)) {
                        node.samplerCore.commitState(true);
                    }
                }
                configureSamplerChassis(node);
                if (typeof node.reorderWidgets === "function") node.reorderWidgets();
                if (!isCanvasHydrating(node)) {
                    if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                    ensureModelMatrixLoaded().then(() => {
                        if (isCanvasHydrating(node) || node._ssgHmbHydratedDone) return;
                        if (typeof node.syncMatrixBaselines === "function") node.syncMatrixBaselines();
                        if (typeof node.syncResolutionPresets === "function") node.syncResolutionPresets();
                        if (typeof node.syncSeedLock === "function") node.syncSeedLock();
                        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                    });
                    if (typeof node.syncSeedLock === "function") {
                        node.syncSeedLock();
                        setTimeout(() => {
                            if (node.graph && !node._ssgHmbHydratedDone && !isCanvasHydrating(node) && typeof node.syncSeedLock === "function") {
                                node.syncSeedLock();
                            }
                        }, 150);
                    }
                }
            }
        }
    });
})();
