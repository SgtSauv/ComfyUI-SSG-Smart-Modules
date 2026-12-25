// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_mug_shot.js
// Status: Decoupled Standard Chassis Engine, Centered Viewport Auto-Fit, Direct Node-Face Amber Composite Rendering, Auto-Purge on Image Swap, Center Telemetry Bay Badges, Integrated Studio Action Toolbar, Inline Numeric Brush Editor, Title Bar Active Mask Badge & Reset Engine
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    AW_BLUE,
    applyBusLaneChipState,
    createStandardChassis,
    attachInlineNumericEditor,
    configureStandardChassis,
    suppressDomManifest,
    isNodeHardBypassed,
    clearHardBypassState,
    applyHardBypassVisualState,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
import { getSocketNodeForChannel, SSGBusEngine, clearOwnedBusEntries, isEventForNodeCanvas, isCanvasHydrating, isRedundantFlushNetworkEvent } from "./ssg_bus.js";
const AW_EMERALD = "#00FF66";
const AW_CYAN = "#00E5FF";
const AW_AMBER = "#F59E0B";
function ensureMugshotSpecificStyles() {
    const styleId = "ssg-mug-shot-specific-styles";
    if (document.getElementById(styleId)) return;
    const style = document.createElement("style");
    style.id = styleId;
    style.textContent = `
        /* ── Title Bar Custom Telemetry Badges ── */
        .ssg-titlebar-mode-badge {
            font-family: monospace;
            font-size: 10px;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 4px;
            letter-spacing: 0.04em;
            cursor: pointer;
            transition: all 0.15s ease;
            user-select: none;
        }
        .ssg-titlebar-mode-badge.single {
            background: rgba(0, 229, 255, 0.12);
            border: 1px solid ${AW_CYAN};
            color: ${AW_CYAN};
        }
        .ssg-titlebar-mode-badge.batch {
            background: rgba(245, 158, 11, 0.15);
            border: 1px solid ${AW_AMBER};
            color: ${AW_AMBER};
        }
        .ssg-titlebar-center-badge {
            background: rgba(15, 23, 42, 0.8);
            border: 1px solid #1e293b;
            color: #94a3b8;
            font-family: monospace;
            font-size: 10px;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 4px;
            user-select: none;
        }
        .ssg-titlebar-ratio-badge {
            font-family: monospace;
            font-size: 10px;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 4px;
            border: 1px solid #1e293b;
            transition: all 0.15s ease;
            user-select: none;
        }
        .ssg-titlebar-ratio-badge.dimmed {
            background: rgba(15, 23, 42, 0.6);
            color: #64748b;
            border-color: #1e293b;
        }
        .ssg-titlebar-ratio-badge.forced {
            background: rgba(251, 191, 36, 0.12);
            color: #fbbf24;
            border-color: #fbbf24;
            font-weight: 700;
        }
        /* ── Title Bar Right Status Badge ── */
        .ssg-titlebar-mask-status-badge {
            font-family: monospace;
            font-size: 10px;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 4px;
            letter-spacing: 0.05em;
            user-select: none;
            transition: all 0.2s ease;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        .ssg-titlebar-mask-status-badge.idle {
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid #1e293b;
            color: #475569;
        }
        .ssg-titlebar-mask-status-badge.active {
            background: rgba(0, 255, 102, 0.12);
            border: 1px solid ${AW_EMERALD};
            color: ${AW_EMERALD};
            box-shadow: 0 0 8px rgba(0, 255, 102, 0.35);
        }
        /* ── Studio Toolbar Action Buttons ── */
        .ssg-studio-action-btn-save {
            background: rgba(0, 229, 255, 0.12) !important;
            border: 1px solid ${AW_CYAN} !important;
            color: #ffffff !important;
            font-family: monospace !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            padding: 4px 10px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: all 0.15s ease !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 5px !important;
            user-select: none !important;
        }
        .ssg-studio-action-btn-save:hover {
            background: ${AW_CYAN} !important;
            color: #0b0d10 !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.5) !important;
        }
        .ssg-studio-action-btn-clear {
            background: #161b22 !important;
            border: 1px solid #242c37 !important;
            color: #f87171 !important;
            font-family: monospace !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            padding: 4px 10px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: all 0.15s ease !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 5px !important;
            user-select: none !important;
        }
        .ssg-studio-action-btn-clear:hover {
            background: #dc2626 !important;
            color: #ffffff !important;
            border-color: #dc2626 !important;
        }
        /* ── Painting Studio Workstation ── */
        .ssg-mask-studio-container {
            display: flex;
            flex-direction: column;
            gap: 8px;
            width: 100%;
            height: 100%;
            min-height: 520px;
            user-select: none;
            box-sizing: border-box;
        }
        .ssg-mask-studio-toolbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #101419;
            border: 1px solid #1e293b;
            border-radius: 6px;
            padding: 6px 12px;
            gap: 12px;
            flex-shrink: 0;
            box-sizing: border-box;
            height: 48px;
        }
        .ssg-brush-tools-group {
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .ssg-canvas-viewport {
            position: relative;
            flex: 1;
            width: 100%;
            background: #040608;
            border: 1px solid #1e293b;
            border-radius: 6px;
            overflow: auto !important;
            cursor: crosshair;
            box-sizing: border-box;
        }
        .ssg-canvas-viewport.point-snap-mode {
            cursor: crosshair !important;
        }
        .ssg-canvas-viewport::-webkit-scrollbar {
            width: 10px;
            height: 10px;
        }
        .ssg-canvas-viewport::-webkit-scrollbar-track {
            background: #07090c;
            border-left: 1px solid #1e293b;
            border-top: 1px solid #1e293b;
        }
        .ssg-canvas-viewport::-webkit-scrollbar-thumb {
            background: #1e293b;
            border-radius: 4px;
            border: 1px solid #334155;
        }
        .ssg-canvas-viewport::-webkit-scrollbar-thumb:hover {
            background: ${AW_CYAN};
        }
        .ssg-canvas-stage-wrapper {
            display: flex;
            align-items: center;
            justify-content: center;
            min-width: 100%;
            min-height: 100%;
            padding: 30px;
            box-sizing: border-box;
        }
        .ssg-mask-canvas-stack {
            position: relative;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.95);
            line-height: 0;
            transform-origin: center center;
        }
        .ssg-base-image-layer {
            display: block;
            pointer-events: none;
            user-select: none;
        }
        .ssg-paint-canvas-layer {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: auto;
            touch-action: none;
        }
        .ssg-cursor-preview {
            position: fixed;
            border: 1px solid rgba(0, 229, 255, 0.85);
            border-radius: 50%;
            pointer-events: none;
            transform: translate(-50%, -50%);
            display: none;
            z-index: 100060;
            box-shadow: 0 0 6px rgba(0, 229, 255, 0.4);
        }
        .ssg-cursor-preview.reticle {
            border-radius: 0;
            border: 1px solid ${AW_CYAN};
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.8);
        }
        .ssg-zoom-hud {
            position: absolute;
            bottom: 12px;
            right: 14px;
            background: rgba(16, 20, 25, 0.9);
            border: 1px solid #1e293b;
            border-radius: 4px;
            padding: 3px 8px;
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            color: ${AW_CYAN};
            pointer-events: none;
            z-index: 40;
        }
        /* ── Dynamic Multi-State Engine Decision Dialog ── */
        .ssg-prompt-dialog-overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            background: rgba(0, 0, 0, 0.8);
            backdrop-filter: blur(5px);
            z-index: 100210;
            display: flex;
            align-items: center;
            justify-content: center;
            box-sizing: border-box;
            padding: 72px 16px 16px 16px;
        }
        .ssg-prompt-dialog-box {
            background: #0d1117;
            border: 1px solid #1e293b;
            border-radius: 8px;
            width: 100%;
            max-width: 620px;
            max-height: calc(100vh - 88px);
            overflow-y: auto;
            box-shadow: 0 20px 50px rgba(0,0,0,0.95);
            padding: 22px;
            display: flex;
            flex-direction: column;
            gap: 14px;
            box-sizing: border-box;
        }
        .ssg-prompt-dialog-title {
            font-family: monospace;
            font-size: 13px;
            font-weight: 800;
            color: ${AW_CYAN};
            letter-spacing: 0.05em;
            text-transform: uppercase;
            border-bottom: 1px solid #1e2530;
            padding-bottom: 8px;
        }
        .ssg-code-snippet-box {
            background: #040608;
            border: 1px solid #1e293b;
            border-radius: 4px;
            padding: 8px 12px;
            font-family: monospace;
            font-size: 11px;
            color: ${AW_EMERALD};
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            overflow-x: auto;
        }
        .ssg-state-indicator {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 4px;
        }
        .ssg-state-indicator.ok {
            background: rgba(0, 255, 102, 0.12);
            color: ${AW_EMERALD};
            border: 1px solid rgba(0, 255, 102, 0.3);
        }
        .ssg-state-indicator.missing {
            background: rgba(245, 158, 11, 0.12);
            color: ${AW_AMBER};
            border: 1px solid rgba(245, 158, 11, 0.3);
        }
        /* ── Settings View: 2-Column Responsive Matrix ── */
        .ssg-deck-2col-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            width: 100%;
            box-sizing: border-box;
        }
        .ssg-fixed-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            min-height: 34px;
            gap: 10px;
            box-sizing: border-box;
        }
        .ssg-fixed-row label {
            font-size: 11px;
            font-weight: 600;
            color: #94a3b8;
        }
        .ssg-deck-chip.dimmed {
            opacity: 0.45;
            border-color: #1e293b;
        }
        .ssg-deck-select {
            background: #161b22;
            border: 1px solid #242c37;
            color: #f1f5f9;
            font-size: 11px;
            padding: 5px 8px;
            border-radius: 4px;
            outline: none;
            cursor: pointer;
        }
        .ssg-deck-slider-wrap {
            display: flex;
            align-items: center;
            gap: 8px;
            flex: 1;
            justify-content: flex-end;
        }
        .ssg-deck-slider-wrap input[type="range"] {
            accent-color: ${AW_CYAN};
            flex: 1;
            max-width: 180px;
        }
        .ssg-deck-slider-val {
            font-family: monospace;
            font-size: 11px;
            color: ${AW_CYAN};
            min-width: 44px;
            text-align: right;
            cursor: pointer;
            user-select: none;
        }
        .ssg-deck-slider-val:hover {
            text-decoration: underline;
            color: #ffffff;
        }
        .ssg-deck-inline-num-input {
            width: 54px;
            background: #161b22;
            border: 1px solid ${AW_CYAN};
            color: #ffffff;
            font-family: monospace;
            font-size: 11px;
            padding: 2px 4px;
            border-radius: 3px;
            text-align: right;
            outline: none;
        }
        .ssg-deck-helper-box {
            background: rgba(0, 229, 255, 0.04);
            border: 1px dashed rgba(0, 229, 255, 0.25);
            border-radius: 4px;
            padding: 8px 10px;
            font-size: 11px;
            color: #9ca3af;
            line-height: 1.45;
        }
        .ssg-deck-helper-box strong {
            color: #ffffff;
        }
        .ssg-deck-helper-box a {
            color: ${AW_CYAN};
            text-decoration: underline;
        }
    `;
    document.head.appendChild(style);
}
function getNormalizedLoaderState(node) {
    const rawCfgWidget = node.widgets?.find(w => w.name === "deck_config");
    let state = {
        active_pane: "studio",
        ingest_mode: "single",
        folder_path: "",
        recursive: false,
        chunk_size: 2,
        total_limit: 100,
        auto_flush_vram: false,
        current_cursor: 0,
        start_index: 0,
        reset_cursor: false,
        sort_order: "Alphabetical",
        target_ratio: "Original",
        crop_mode: "Center Crop",
        max_res: 2048,
        mask_grow_pixels: 6,
        mask_feather_radius: 8,
        invert_mask: false,
        encode_mask_to_latent: true,
        tiled_encode: false,
        encode_tile_size: 512,
        brush_radius: 35,
        brush_mode: "paint",
        auto_segment_mode: "Person / Subject",
        sam2_choice: "prompt",
        bypassed: false
    };
    if (rawCfgWidget && rawCfgWidget.value) {
        try {
            const parsed = JSON.parse(rawCfgWidget.value);
            if (typeof parsed === "object" && parsed !== null) {
                state = Object.assign(state, parsed);
            }
        } catch (e) {
            console.warn("[SSG Mugshot] Failed to parse deck_config:", e);
        }
    }
    if (node.properties && typeof node.properties.bypassed === "boolean") {
        state.bypassed = node.properties.bypassed;
    }
    return state;
}
const MUGSHOT_PERSISTENT_DEFAULTS = {
    auto_segment_mode: "Person / Subject",
    sam2_choice: "prompt",
    mask_grow_pixels: 6,
    mask_feather_radius: 8,
    invert_mask: false,
    encode_mask_to_latent: true,
    tiled_encode: false,
    encode_tile_size: 512,
    brush_radius: 35,
    target_ratio: "Original",
    crop_mode: "Center Crop",
    max_res: 2048
};

function saveMugshotModuleDefaults(node, state, immediate = false) {
    if (!node || !state || node._ssgHydratingDefaults) return;
    clearTimeout(node._saveMugDefTimer);
    const runSave = () => {
        const payload = {};
        for (const k of Object.keys(MUGSHOT_PERSISTENT_DEFAULTS)) {
            if (state[k] !== undefined) payload[k] = state[k];
        }
        fetch("/ssg/telemetry/module_defaults/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ module: "mug_shot", defaults: payload })
        }).catch(() => {});
    };
    if (immediate) {
        runSave();
    } else {
        node._saveMugDefTimer = setTimeout(runSave, 150);
    }
}

async function hydrateMugshotModuleDefaults(node) {
    if (!node || node._ssgLoadedFromGraph || node._ssgUserEditedDefaults) return;
    try {
        const res = await fetch("/ssg/telemetry/module_defaults?module=mug_shot");
        if (!res.ok) return;
        const data = await res.json();
        const defs = (data && typeof data === "object" && !Array.isArray(data))
            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
            : {};
        if (!defs || Object.keys(defs).length === 0) return;
        if (node._ssgLoadedFromGraph || node._ssgUserEditedDefaults) return;

        node._ssgHydratingDefaults = true;
        try {
            const state = getNormalizedLoaderState(node);
            let changed = false;
            for (const k of Object.keys(MUGSHOT_PERSISTENT_DEFAULTS)) {
                if (defs[k] !== undefined && defs[k] !== null) {
                    state[k] = defs[k];
                    changed = true;
                }
            }
            if (changed) {
                commitLoaderState(node, state, true);
            }
        } finally {
            node._ssgHydratingDefaults = false;
        }
    } catch (_) {}
}

function commitLoaderState(node, state, skipPersistDefaults = false) {
    const targetSocket = node.properties?.target_socket ||
        node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    const lane = (socketNode?.properties?.bus_lane !== undefined)
        ? socketNode.properties.bus_lane
        : (state.bus_lane ?? 1);
    state.bus_lane = lane;
    node.properties = node.properties || {};
    if (typeof state.bypassed === "boolean") {
        node.properties.bypassed = state.bypassed;
    } else {
        state.bypassed = Boolean(node.properties.bypassed);
    }
    const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
    if (cfgWidget) {
        cfgWidget.value = JSON.stringify(state);
    }
    if (!skipPersistDefaults && !node._ssgHydratingDefaults) {
        node._ssgUserEditedDefaults = true;
        saveMugshotModuleDefaults(node, state);
    }
    if (typeof node.syncModuleState === "function") {
        node.syncModuleState();
    }
    if (typeof node.updateStatusBanner === "function") {
        node.updateStatusBanner();
    }
    node.setDirtyCanvas(true, true);
}
function updateNodeFaceCompositedPreview(node) {
    const reqToken = (node._ssgPreviewToken = (node._ssgPreviewToken || 0) + 1);
    const imgWidget = node.widgets?.find(w => w.name === "image");
    const filename = imgWidget ? String(imgWidget.value || "") : "";
    if (!filename || filename === "None") {
        node.imgs = null;
        node._ssgCompositedImg = null;
        node.setDirtyCanvas(true, true);
        return;
    }
    const baseImg = new Image();
    baseImg.src = `/view?filename=${encodeURIComponent(filename)}&type=input`;
    baseImg.onload = () => {
        if (node._ssgPreviewToken !== reqToken) return;
        const natW = baseImg.naturalWidth;
        const natH = baseImg.naturalHeight;
        node._cachedImageResolution = [natW, natH];
        const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
        const maskDataVal = maskWidget?.value || "";
        if (maskDataVal && maskDataVal.length > 50) {
            const maskImg = new Image();
            maskImg.src = maskDataVal;
            maskImg.onload = () => {
                if (node._ssgPreviewToken !== reqToken) return;
                const compCanvas = document.createElement("canvas");
                compCanvas.width = natW;
                compCanvas.height = natH;
                const ctx = compCanvas.getContext("2d");
                ctx.drawImage(baseImg, 0, 0, natW, natH);
                const offCanvas = document.createElement("canvas");
                offCanvas.width = natW;
                offCanvas.height = natH;
                const offCtx = offCanvas.getContext("2d");
                offCtx.drawImage(maskImg, 0, 0, natW, natH);
                const maskData = offCtx.getImageData(0, 0, natW, natH);
                const amberOverlay = ctx.createImageData(natW, natH);
                for (let i = 0; i < maskData.data.length; i += 4) {
                    if (maskData.data[i] > 10) {
                        amberOverlay.data[i] = 245;
                        amberOverlay.data[i + 1] = 158;
                        amberOverlay.data[i + 2] = 11;
                        amberOverlay.data[i + 3] = 180;
                    }
                }
                const tintCanvas = document.createElement("canvas");
                tintCanvas.width = natW;
                tintCanvas.height = natH;
                tintCanvas.getContext("2d").putImageData(amberOverlay, 0, 0);
                ctx.drawImage(tintCanvas, 0, 0);
                const resultImg = new Image();
                resultImg.src = compCanvas.toDataURL("image/png");
                resultImg.onload = () => {
                    if (node._ssgPreviewToken !== reqToken) return;
                    node.imgs = [resultImg];
                    node._ssgCompositedImg = resultImg;
                    node.setDirtyCanvas(true, true);
                    if (app.canvas) app.canvas.draw(true, true);
                };
            };
        } else {
            node.imgs = [baseImg];
            node._ssgCompositedImg = baseImg;
            node.setDirtyCanvas(true, true);
            if (app.canvas) app.canvas.draw(true, true);
        }
        broadcastMugshotTelemetry(node);
        if (typeof node.updateStatusBanner === "function") {
            node.updateStatusBanner();
        }
    };
}
function broadcastMugshotTelemetry(node) {
    const targetSocket = node.properties?.target_socket ||
        node.widgets?.find(w => w.name === "target_socket")?.value;
    const isUnbound = !targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound";
    const socketNode = isUnbound ? null : getSocketNodeForChannel(targetSocket);
    const isDormant = isUnbound || !socketNode || Boolean(socketNode._isDormant) || socketNode.properties?.bus_lane === 0 || socketNode.properties?.bus_role === "PARKED";
    const lane = isDormant ? 0 : (socketNode.properties?.bus_lane ?? 1);
    if (lane === 0) {
        clearOwnedBusEntries(node, null);
        return;
    }
    clearOwnedBusEntries(node, lane);
    const state = getNormalizedLoaderState(node);
    let resolution = node._cachedImageResolution || null;
    const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
    const hasCustomMask = Boolean(maskWidget?.value && maskWidget.value.length > 50);
    const imgWidget = node.widgets?.find(w => w.name === "image");
    const filename = state.ingest_mode === "single" ? String(imgWidget?.value || "") : (state.folder_path || "Batch");
    window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
    window.SSG_BUS.channels[lane] = window.SSG_BUS.channels[lane] || {};
    window.SSG_BUS.channels[lane].input = {
        node_id: node.id,
        filename: filename,
        resolution: resolution,
        aspect_ratio: state.target_ratio || "Original",
        ingest_mode: state.ingest_mode || "single",
        has_mask: hasCustomMask,
        bypassed: Boolean(typeof node.isBypassed === "function" ? node.isBypassed() : node.properties?.bypassed),
        timestamp: Date.now()
    };
    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
        detail: { lane: lane, source: "input", resolution: resolution, has_mask: hasCustomMask }
    }));
}
function showEngineDecisionModal(diagnostics, onSelectChoice) {
    const overlay = document.createElement("div");
    overlay.className = "ssg-prompt-dialog-overlay";
    const box = document.createElement("div");
    box.className = "ssg-prompt-dialog-box";
    const packageOk = diagnostics?.package_installed === true;
    const weightsOk = diagnostics?.weights_installed === true;
    const sam3WeightsOk = diagnostics?.sam3_weights_installed === true;
    const sam2WeightsOk = diagnostics?.sam2_weights_installed === true;
    let proActionHtml = "";
    if (packageOk && !weightsOk) {
        proActionHtml = `
            <div style="font-size: 11px; color: #cbd5e1; line-height: 1.45;">
                The SAM runtime is installed in Python, but <strong>model weights</strong> are missing from <code>models/sam3/</code> and <code>models/sam2/</code>.
            </div>
            <button id="ssg_fetch_weights_btn" class="ssg-studio-action-btn-save" style="margin-top: 4px; justify-content: center; width: 100%;">
                ⚡ Auto-Download SAM 2 Weights (~325 MB)
            </button>
            <button id="ssg_choice_halt_btn" class="ssg-studio-action-btn-clear" style="margin-top: 4px; justify-content: center; color: #cbd5e1; border-color: #334155; width: 100%;">
                Dismiss & Place Manually
            </button>
        `;
    } else {
        proActionHtml = `
            <div style="font-size: 11px; color: #cbd5e1; line-height: 1.45;">
                SAM 3 / SAM 2 runtime is not installed in this Python environment. Copy the command below to build and install SAM 2 (or install a SAM 3 loader):
            </div>
            <div class="ssg-code-snippet-box">
                <span id="ssg_pip_cmd_text">pip install git+https://github.com/facebookresearch/segment-anything-2.git</span>
                <button id="ssg_copy_pip_btn" class="ssg-deck-chip" style="padding: 2px 8px; font-size: 10px;">Copy</button>
            </div>
            <button id="ssg_choice_halt_btn" class="ssg-studio-action-btn-clear" style="margin-top: 4px; justify-content: center; color: #cbd5e1; border-color: #334155; width: 100%;">
                Halt Execution to Install SAM
            </button>
        `;
    }
    const weightsLabel = sam3WeightsOk ? "SAM3 FOUND" : (sam2WeightsOk ? "SAM2 FOUND" : (weightsOk ? "FOUND" : "MISSING"));
    box.innerHTML = `
        <div class="ssg-prompt-dialog-title">Garment Segmentation Engine Selection</div>
        <div style="display: flex; align-items: center; justify-content: space-between; background: #080a0f; border: 1px solid #1e293b; padding: 6px 12px; border-radius: 6px;">
            <span style="font-size: 11px; color: #94a3b8; font-weight: 600;">System Status:</span>
            <div style="display: flex; gap: 8px;">
                <span class="ssg-state-indicator ${packageOk ? 'ok' : 'missing'}">
                    ${packageOk ? '✔' : '✖'} SAM Runtime: ${packageOk ? 'INSTALLED' : 'MISSING'}
                </span>
                <span id="ssg_weights_indicator" class="ssg-state-indicator ${(weightsOk || sam3WeightsOk || sam2WeightsOk) ? 'ok' : 'missing'}">
                    ${(weightsOk || sam3WeightsOk || sam2WeightsOk) ? '✔' : '✖'} Weights: ${weightsLabel}
                </span>
            </div>
        </div>
        <div style="background: rgba(16, 20, 25, 0.95); border: 1px solid #1e293b; border-radius: 6px; padding: 12px; display: flex; flex-direction: column; gap: 8px;">
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <span style="font-family: monospace; font-size: 12px; font-weight: 700; color: #f8fafc;">Option A: Baseline Fashion Parser (ATR)</span>
                <span style="font-size: 10px; color: ${AW_AMBER}; font-weight: 700;">OUT-OF-THE-BOX</span>
            </div>
            <div style="font-size: 11px; color: #94a3b8;">
                Zero extra setup. Uses the built-in 69 MB ATR ONNX model to segment Tops, Bottoms, and Outfits immediately.
            </div>
            <button id="ssg_choice_baseline_btn" class="ssg-studio-action-btn-save" style="margin-top: 4px; justify-content: center;">
                Continue with Baseline ATR
            </button>
        </div>
        <div style="background: rgba(16, 20, 25, 0.95); border: 1px solid #1e293b; border-radius: 6px; padding: 12px; display: flex; flex-direction: column; gap: 8px;">
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <span style="font-family: monospace; font-size: 12px; font-weight: 700; color: #f8fafc;">Option B: SAM 3 / SAM 2 (Segment Anything)</span>
                <span style="font-size: 10px; color: ${AW_CYAN}; font-weight: 700;">PRO PRECISION</span>
            </div>
            ${proActionHtml}
        </div>
        <div style="display: flex; align-items: center; justify-content: space-between; padding-top: 4px;">
            <label style="font-size: 11px; color: #94a3b8; display: flex; align-items: center; gap: 6px; cursor: pointer;">
                <input type="checkbox" id="ssg_remember_choice_chk" style="accent-color: ${AW_CYAN}; cursor: pointer;">
                Remember my choice (Don't ask again)
            </label>
            <button id="ssg_close_dialog_btn" class="ssg-deck-chip" style="font-size: 10px;">Dismiss</button>
        </div>
    `;
    overlay.appendChild(box);
    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
        overlay.addEventListener(evtName, (e) => {
            e.stopPropagation();
            if (evtName === "wheel" || evtName === "keydown" || evtName === "keyup") {
                e.stopImmediatePropagation();
            }
        }, { passive: false });
    });
    let onEscKey = null;
    const closeOverlay = () => {
        if (onEscKey) {
            window.removeEventListener("keydown", onEscKey, true);
            onEscKey = null;
        }
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
    };
    onEscKey = (e) => {
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            closeOverlay();
        }
    };
    window.addEventListener("keydown", onEscKey, true);
    overlay.addEventListener("pointerdown", (e) => {
        if (e.target === overlay) closeOverlay();
    });
    document.body.appendChild(overlay);
    const copyPipBtn = box.querySelector("#ssg_copy_pip_btn");
    if (copyPipBtn) {
        copyPipBtn.addEventListener("click", () => {
            navigator.clipboard.writeText("pip install git+https://github.com/facebookresearch/segment-anything-2.git");
            copyPipBtn.textContent = "Copied!";
            setTimeout(() => { copyPipBtn.textContent = "Copy"; }, 1200);
        });
    }
    const fetchWeightsBtn = box.querySelector("#ssg_fetch_weights_btn");
    if (fetchWeightsBtn) {
        fetchWeightsBtn.addEventListener("click", async () => {
            fetchWeightsBtn.disabled = true;
            fetchWeightsBtn.innerHTML = `<span>⏳</span><span>Downloading SAM 2 Weights (~325 MB)...</span>`;
            fetchWeightsBtn.style.opacity = "0.75";
            try {
                const res = await api.fetchApi("/ssg/mugshot/download_sam2_weights", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" }
                });
                const json = await res.json();
                if (json.success) {
                    fetchWeightsBtn.innerHTML = `<span>✔</span><span>Weights Installed!</span>`;
                    const ind = box.querySelector("#ssg_weights_indicator");
                    if (ind) {
                        ind.className = "ssg-state-indicator ok";
                        ind.textContent = "✔ Weights: FOUND";
                    }
                    setTimeout(() => {
                        closeOverlay();
                        onSelectChoice("pro", false);
                    }, 1000);
                } else {
                    fetchWeightsBtn.disabled = false;
                    fetchWeightsBtn.style.opacity = "1.0";
                    fetchWeightsBtn.innerHTML = `<span>⚠</span><span>Download Failed. Click to Retry</span>`;
                }
            } catch (e) {
                console.error("[SSG Mugshot] Download route failure:", e);
                fetchWeightsBtn.disabled = false;
                fetchWeightsBtn.style.opacity = "1.0";
                fetchWeightsBtn.innerHTML = `<span>⚠</span><span>Network Error. Click to Retry</span>`;
            }
        });
    }
    box.querySelector("#ssg_choice_baseline_btn").addEventListener("click", () => {
        const remember = box.querySelector("#ssg_remember_choice_chk").checked;
        closeOverlay();
        onSelectChoice("baseline", remember);
    });
    const haltBtn = box.querySelector("#ssg_choice_halt_btn");
    if (haltBtn) {
        haltBtn.addEventListener("click", () => {
            const remember = box.querySelector("#ssg_remember_choice_chk").checked;
            closeOverlay();
            onSelectChoice("pro", remember);
        });
    }
    box.querySelector("#ssg_close_dialog_btn").addEventListener("click", closeOverlay);
}
function openLoaderDeck(node) {
    ensureMugshotSpecificStyles();
    const state = getNormalizedLoaderState(node);
    const targetSocket = node.properties?.target_socket || "None";
    const socketNode = getSocketNodeForChannel(targetSocket);
    let currentLane = (socketNode?.properties?.bus_lane !== undefined) ? socketNode.properties.bus_lane : 1;
    const highwaySig = SSGBusEngine.getHighwaySignal(node, currentLane);
    const detectedArch = (highwaySig.spec?.display_name || highwaySig.family_key || "STANDARD").replace(/[\[\]]/g, "").toUpperCase();
    let cursorPreviewRef = null;
    let triggerStudioSave = null;
    let triggerStudioClear = null;
    const cleanupCursorPreview = () => {
        if (cursorPreviewRef && cursorPreviewRef.parentNode) {
            cursorPreviewRef.parentNode.removeChild(cursorPreviewRef);
        }
        cursorPreviewRef = null;
        if (typeof document !== "undefined") {
            document.querySelectorAll(".ssg-cursor-preview").forEach(el => {
                if (el.parentNode) el.parentNode.removeChild(el);
            });
        }
        if (node._ssgCleanupCursorPreview === cleanupCursorPreview) {
            node._ssgCleanupCursorPreview = null;
        }
    };
    node._ssgCleanupCursorPreview = cleanupCursorPreview;
    const chassis = createStandardChassis({
        moduleName: (node.title || "SSG MUG SHOT").toUpperCase(),
        manualId: "mug_shot",
        manualTitle: "Mugshot",
        busLane: currentLane,
        modelFamily: detectedArch,
        showNav: true,
        hostNode: node,
        isBypassed: () => (typeof node.isBypassed === "function" ? node.isBypassed() : Boolean(node.properties?.bypassed)),
        onBypass: (nextBypass) => {
            if (typeof node.setBypassed === "function") {
                node.setBypassed(nextBypass);
            } else {
                state.bypassed = Boolean(nextBypass);
                commitLoaderState(node, state);
            }
            state.bypassed = Boolean(node.properties?.bypassed);
        },
        onClose: () => {
            cleanupCursorPreview();
            commitLoaderState(node, state);
            updateNodeFaceCompositedPreview(node);
        },
        onReset: async () => {
            if (typeof node._ssgFactoryReset === "function") {
                await node._ssgFactoryReset();
                Object.assign(state, getNormalizedLoaderState(node));
                updateMaskStatusBadge();
                renderDeckPane(state.active_pane || "studio");
                return;
            }
            node._ssgHydratingDefaults = true;
            try {
                const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
                if (maskWidget) maskWidget.value = "";
                const defaults = {
                    ingest_mode: "single",
                    folder_path: "",
                    recursive: false,
                    chunk_size: 2,
                    brush_mode: "paint",
                    ...MUGSHOT_PERSISTENT_DEFAULTS
                };
                Object.assign(state, defaults);
                try {
                    const res = await fetch("/ssg/telemetry/module_defaults?module=mug_shot");
                    if (res.ok) {
                        const data = await res.json();
                        const defs = (data && typeof data === "object" && !Array.isArray(data))
                            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                            : {};
                        for (const k of Object.keys(MUGSHOT_PERSISTENT_DEFAULTS)) {
                            if (defs[k] !== undefined && defs[k] !== null) {
                                state[k] = defs[k];
                            }
                        }
                    }
                } catch (_) {}
                commitLoaderState(node, state, true);
                updateNodeFaceCompositedPreview(node);
                updateMaskStatusBadge();
                renderDeckPane(state.active_pane || "studio");
            } finally {
                node._ssgHydratingDefaults = false;
            }
        },
        onMatrixReset: async () => {
            try {
                await fetch("/ssg/telemetry/module_defaults/clear", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ module: "mug_shot" })
                });
            } catch (_) {}
            node._ssgHydratingDefaults = true;
            try {
                Object.assign(state, MUGSHOT_PERSISTENT_DEFAULTS);
                commitLoaderState(node, state, true);
                updateNodeFaceCompositedPreview(node);
                updateMaskStatusBadge();
                renderDeckPane(state.active_pane || "studio");
            } finally {
                node._ssgHydratingDefaults = false;
            }
        },
        matrixResetDescription: "This will clear saved Mug Shot persistent defaults in user/ssg_suite/telemetry/module_defaults.json (segmentation engine, mask grow/feather/invert, brush radius, and encoding/geometry defaults) and restore factory defaults.\n\nYour standard modal reset (↺ RESET) remains separate on the right side of the header."
    });
    const { busBtn, centerBay, rightRail, mainStage, createTab } = chassis;
    if (busBtn) {
        busBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            currentLane = (currentLane % 5) + 1;
            applyBusLaneChipState(busBtn, currentLane);
            if (socketNode && socketNode.properties) {
                socketNode.properties.bus_lane = currentLane;
                socketNode.setDirtyCanvas(true, true);
            }
            state.bus_lane = currentLane;
            commitLoaderState(node, state);
            broadcastMugshotTelemetry(node);
        });
    }
    // ── CENTER BAY: Custom Mugshot Telemetry Badges ──
    const modeBadge = document.createElement("button");
    const isSingle = (state.ingest_mode !== "folder");
    modeBadge.className = `ssg-titlebar-mode-badge ${isSingle ? "single" : "batch"}`;
    modeBadge.textContent = isSingle ? "SINGLE" : "BATCH";
    modeBadge.title = "Click to toggle Single File vs Directory Batch mode";
    modeBadge.addEventListener("click", () => {
        state.ingest_mode = isSingle ? "folder" : "single";
        commitLoaderState(node, state);
        updateNodeFaceCompositedPreview(node);
        renderDeckPane(state.active_pane || "settings");
    });
    const resBadge = document.createElement("span");
    resBadge.className = "ssg-titlebar-center-badge";
    const res = node._cachedImageResolution;
    resBadge.textContent = res ? `${res[0]} × ${res[1]}` : "IMAGE INGEST";
    const ratioBadge = document.createElement("span");
    const isOriginalRatio = (!state.target_ratio || state.target_ratio === "Original");
    ratioBadge.className = `ssg-titlebar-ratio-badge ${isOriginalRatio ? "dimmed" : "forced"}`;
    ratioBadge.textContent = isOriginalRatio ? "Original Ratio" : state.target_ratio;
    centerBay.appendChild(modeBadge);
    centerBay.appendChild(resBadge);
    centerBay.appendChild(ratioBadge);
    // ── RIGHT RAIL: Mask Status Badge ──
    const maskStatusBadge = document.createElement("span");
    function updateMaskStatusBadge() {
        const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
        const hasMask = Boolean(maskWidget?.value && maskWidget.value.length > 50);
        maskStatusBadge.className = `ssg-titlebar-mask-status-badge ${hasMask ? "active" : "idle"}`;
        maskStatusBadge.innerHTML = hasMask ? `<span>✔</span><span>MASK: ACTIVE</span>` : `<span>○</span><span>MASK: IDLE</span>`;
        maskStatusBadge.title = hasMask 
            ? "Active Mask Detected: Painting data is parsed and outputting to graph" 
            : "Mask Idle: No custom painting data stored";
    }
    updateMaskStatusBadge();
    rightRail.appendChild(maskStatusBadge);
    // ── SIDEBAR NAVIGATION & MAIN STAGE ──
    const tabControllers = {};
    function switchTab(targetId) {
        state.active_pane = targetId;
        Object.keys(tabControllers).forEach(id => {
            tabControllers[id].element.classList.toggle("active", id === targetId);
        });
        renderDeckPane(targetId);
    }
    tabControllers["studio"] = createTab("studio", "Mask Studio", "🎨");
    tabControllers["studio"].element.addEventListener("click", () => switchTab("studio"));
    tabControllers["settings"] = createTab("settings", "Settings", "⚙");
    tabControllers["settings"].element.addEventListener("click", () => switchTab("settings"));
    function renderDeckPane(paneId) {
        state.active_pane = paneId;
        mainStage.innerHTML = "";
        triggerStudioSave = null;
        triggerStudioClear = null;

        if (cursorPreviewRef && cursorPreviewRef.parentNode) {
            cursorPreviewRef.parentNode.removeChild(cursorPreviewRef);
            cursorPreviewRef = null;
        }

        const currentIsSingle = (state.ingest_mode !== "folder");
        modeBadge.className = `ssg-titlebar-mode-badge ${currentIsSingle ? "single" : "batch"}`;
        modeBadge.textContent = currentIsSingle ? "SINGLE" : "BATCH";
        const currentIsOrig = (!state.target_ratio || state.target_ratio === "Original");
        ratioBadge.className = `ssg-titlebar-ratio-badge ${currentIsOrig ? "dimmed" : "forced"}`;
        ratioBadge.textContent = currentIsOrig ? "Original Ratio" : state.target_ratio;
        // ==================================================================
        // TAB 1: 🎨 MASK STUDIO (PAINT, AUTO-HYBRID & POINT-SNAP CANVAS)
        // ==================================================================
        if (paneId === "studio") {
            mainStage.style.overflow = "hidden";
            mainStage.style.padding = "16px";
            const container = document.createElement("div");
            container.className = "ssg-mask-studio-container";
            const toolbar = document.createElement("div");
            toolbar.className = "ssg-mask-studio-toolbar";
            const leftGroup = document.createElement("div");
            leftGroup.className = "ssg-brush-tools-group";
            let isPointSnapActive = false;
            const brushBtn = document.createElement("button");
            brushBtn.className = `ssg-deck-chip ${state.brush_mode === "paint" ? "active" : ""}`;
            brushBtn.textContent = "🖌 Paint";
            brushBtn.addEventListener("click", () => {
                state.brush_mode = "paint";
                isPointSnapActive = false;
                pointSnapBtn.classList.remove("active");
                pointSnapBtn.classList.add("dimmed");
                autoRunBtn.classList.remove("dimmed");
                brushBtn.classList.add("active");
                eraseBtn.classList.remove("active");
                cursorPreview.classList.remove("reticle");
                viewport.classList.remove("point-snap-mode");
                updateCursorPreview();
            });
            const eraseBtn = document.createElement("button");
            eraseBtn.className = `ssg-deck-chip ${state.brush_mode === "erase" ? "active" : ""}`;
            eraseBtn.textContent = "🧹 Eraser";
            eraseBtn.addEventListener("click", () => {
                state.brush_mode = "erase";
                isPointSnapActive = false;
                pointSnapBtn.classList.remove("active");
                pointSnapBtn.classList.add("dimmed");
                autoRunBtn.classList.remove("dimmed");
                eraseBtn.classList.add("active");
                brushBtn.classList.remove("active");
                cursorPreview.classList.remove("reticle");
                viewport.classList.remove("point-snap-mode");
                updateCursorPreview();
            });
            const undoBtn = document.createElement("button");
            undoBtn.className = "ssg-deck-chip";
            undoBtn.textContent = "↶ Undo";
            const redoBtn = document.createElement("button");
            redoBtn.className = "ssg-deck-chip";
            redoBtn.textContent = "↷ Redo";
            const sizeWrap = document.createElement("div");
            sizeWrap.className = "ssg-deck-slider-wrap";
            sizeWrap.style.marginLeft = "8px";
            const sizeSlider = document.createElement("input");
            sizeSlider.type = "range";
            sizeSlider.min = "1";
            sizeSlider.max = "250";
            sizeSlider.value = state.brush_radius || 35;
            const sizeVal = document.createElement("span");
            sizeVal.className = "ssg-deck-slider-val";
            sizeVal.textContent = `${sizeSlider.value}px`;
            sizeSlider.addEventListener("input", (e) => {
                state.brush_radius = parseInt(e.target.value, 10);
                sizeVal.textContent = `${state.brush_radius}px`;
                updateCursorPreview();
                node._ssgUserEditedDefaults = true;
                saveMugshotModuleDefaults(node, state);
            });
            // Wire double-click manual numeric entry
            attachInlineNumericEditor(sizeVal, sizeSlider, (v) => {
                state.brush_radius = Math.max(1, Math.min(250, Math.round(v)));
                sizeSlider.value = state.brush_radius;
                sizeVal.textContent = `${state.brush_radius}px`;
                updateCursorPreview();
                node._ssgUserEditedDefaults = true;
                saveMugshotModuleDefaults(node, state);
            }, true);
            sizeWrap.appendChild(sizeSlider);
            sizeWrap.appendChild(sizeVal);
            leftGroup.appendChild(brushBtn);
            leftGroup.appendChild(eraseBtn);
            leftGroup.appendChild(undoBtn);
            leftGroup.appendChild(redoBtn);
            leftGroup.appendChild(sizeWrap);
            toolbar.appendChild(leftGroup);
            const centerAutoGroup = document.createElement("div");
            centerAutoGroup.className = "ssg-brush-tools-group";
            const autoSelect = document.createElement("select");
            autoSelect.className = "ssg-deck-select";
            [
                "Person / Subject",
                "Upper Body (Tops)",
                "Lower Body (Bottoms)",
                "Full Outfit",
                "Face & Skin",
                "Background (Invert)"
            ].forEach(opt => {
                const o = document.createElement("option");
                o.value = opt;
                o.textContent = opt;
                if (state.auto_segment_mode === opt) o.selected = true;
                autoSelect.appendChild(o);
            });
            autoSelect.addEventListener("change", (e) => {
                state.auto_segment_mode = e.target.value;
                commitLoaderState(node, state);
            });
            const autoRunBtn = document.createElement("button");
            autoRunBtn.className = "ssg-deck-chip active";
            autoRunBtn.textContent = "⚡ Auto-Mask";
            autoRunBtn.title = "Run Auto-Hybrid segmentation (BiRefNet or ATR+SAM3/SAM2 Refinement)";
            const pointSnapBtn = document.createElement("button");
            pointSnapBtn.className = "ssg-deck-chip dimmed";
            pointSnapBtn.textContent = "🎯 Point-Snap";
            pointSnapBtn.title = "Click directly on the image to snap to boundaries with SAM 2";
            pointSnapBtn.addEventListener("click", () => {
                isPointSnapActive = !isPointSnapActive;
                if (isPointSnapActive) {
                    pointSnapBtn.classList.add("active");
                    pointSnapBtn.classList.remove("dimmed");
                    autoRunBtn.classList.add("dimmed");
                    brushBtn.classList.remove("active");
                    eraseBtn.classList.remove("active");
                    cursorPreview.classList.add("reticle");
                    viewport.classList.add("point-snap-mode");
                } else {
                    pointSnapBtn.classList.remove("active");
                    pointSnapBtn.classList.add("dimmed");
                    autoRunBtn.classList.remove("dimmed");
                    if (state.brush_mode === "paint") brushBtn.classList.add("active");
                    else eraseBtn.classList.add("active");
                    cursorPreview.classList.remove("reticle");
                    viewport.classList.remove("point-snap-mode");
                }
                updateCursorPreview();
            });
            centerAutoGroup.appendChild(autoSelect);
            centerAutoGroup.appendChild(autoRunBtn);
            centerAutoGroup.appendChild(pointSnapBtn);
            toolbar.appendChild(centerAutoGroup);
            // Integrated Right Group: View controls + Save/Clear Workstation Actions
            const rightGroup = document.createElement("div");
            rightGroup.className = "ssg-brush-tools-group";
            const resetZoomBtn = document.createElement("button");
            resetZoomBtn.className = "ssg-deck-chip";
            resetZoomBtn.textContent = "🔍 Reset View";
            const invertBtn = document.createElement("button");
            invertBtn.className = "ssg-deck-chip";
            invertBtn.textContent = "⇄ Invert";
            const studioSaveBtn = document.createElement("button");
            studioSaveBtn.className = "ssg-studio-action-btn-save";
            studioSaveBtn.innerHTML = `<span>💾</span><span>Save Mask</span>`;
            const studioClearBtn = document.createElement("button");
            studioClearBtn.className = "ssg-studio-action-btn-clear";
            studioClearBtn.innerHTML = `<span>✖</span><span>Clear</span>`;
            studioSaveBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                if (typeof triggerStudioSave === "function") {
                    triggerStudioSave();
                }
            });
            studioClearBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                if (typeof triggerStudioClear === "function") {
                    triggerStudioClear();
                }
            });
            rightGroup.appendChild(resetZoomBtn);
            rightGroup.appendChild(invertBtn);
            rightGroup.appendChild(studioSaveBtn);
            rightGroup.appendChild(studioClearBtn);
            toolbar.appendChild(rightGroup);
            container.appendChild(toolbar);
            const viewport = document.createElement("div");
            viewport.className = "ssg-canvas-viewport";
            const stageWrapper = document.createElement("div");
            stageWrapper.className = "ssg-canvas-stage-wrapper";
            const stack = document.createElement("div");
            stack.className = "ssg-mask-canvas-stack";
            const baseImg = document.createElement("img");
            baseImg.className = "ssg-base-image-layer";
            const paintCanvas = document.createElement("canvas");
            paintCanvas.className = "ssg-paint-canvas-layer";
            const cursorPreview = document.createElement("div");
            cursorPreview.className = "ssg-cursor-preview";
            document.body.appendChild(cursorPreview);
            cursorPreviewRef = cursorPreview;
            const zoomHud = document.createElement("div");
            zoomHud.className = "ssg-zoom-hud";
            zoomHud.textContent = "100%";
            viewport.appendChild(zoomHud);
            const imageWidget = node.widgets?.find(w => w.name === "image");
            const filename = imageWidget ? String(imageWidget.value || "") : "";
            baseImg.src = filename && filename !== "None" ? `/view?filename=${encodeURIComponent(filename)}&type=input` : "";
            const pCtx = paintCanvas.getContext("2d", { willReadFrequently: true });
            let isDrawing = false;
            let lastPos = null;
            let zoom = 1.0;
            const undoStack = [];
            const redoStack = [];
            const MAX_HISTORY = 24;
            const saveHistoryState = () => {
                redoStack.length = 0;
                undoStack.push(pCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height));
                if (undoStack.length > MAX_HISTORY) undoStack.shift();
            };
            const performUndo = () => {
                if (undoStack.length === 0) return;
                redoStack.push(pCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height));
                pCtx.putImageData(undoStack.pop(), 0, 0);
            };
            const performRedo = () => {
                if (redoStack.length === 0) return;
                undoStack.push(pCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height));
                pCtx.putImageData(redoStack.pop(), 0, 0);
            };
            undoBtn.addEventListener("click", performUndo);
            redoBtn.addEventListener("click", performRedo);
            const updateCursorPreview = () => {
                if (isPointSnapActive) {
                    cursorPreview.style.width = "18px";
                    cursorPreview.style.height = "18px";
                } else {
                    const screenRadius = (state.brush_radius || 35) * zoom;
                    cursorPreview.style.width = `${screenRadius * 2}px`;
                    cursorPreview.style.height = `${screenRadius * 2}px`;
                }
            };
            const maskDataWidget = node.widgets?.find(w => w.name === "custom_mask_data");
            const centerCanvasInViewport = () => {
                requestAnimationFrame(() => {
                    const scrollX = (stageWrapper.scrollWidth - viewport.clientWidth) / 2;
                    const scrollY = (stageWrapper.scrollHeight - viewport.clientHeight) / 2;
                    viewport.scrollLeft = Math.max(0, scrollX);
                    viewport.scrollTop = Math.max(0, scrollY);
                });
            };
            baseImg.onload = () => {
                const natW = baseImg.naturalWidth;
                const natH = baseImg.naturalHeight;
                paintCanvas.width = natW;
                paintCanvas.height = natH;
                baseImg.style.width = `${natW}px`;
                baseImg.style.height = `${natH}px`;
                stack.style.width = `${natW}px`;
                stack.style.height = `${natH}px`;
                const availW = Math.max(200, viewport.clientWidth - 80);
                const availH = Math.max(200, viewport.clientHeight - 80);
                const fitScale = Math.min(availW / natW, availH / natH, 1.0);
                zoom = Math.max(0.15, fitScale);
                applyZoom();
                centerCanvasInViewport();
                pCtx.clearRect(0, 0, natW, natH);
                if (maskDataWidget && maskDataWidget.value && maskDataWidget.value.length > 50) {
                    const savedMask = new Image();
                    savedMask.src = maskDataWidget.value;
                    savedMask.onload = () => {
                        const offCanvas = document.createElement("canvas");
                        offCanvas.width = natW;
                        offCanvas.height = natH;
                        const offCtx = offCanvas.getContext("2d");
                        offCtx.drawImage(savedMask, 0, 0, natW, natH);
                        const imgData = offCtx.getImageData(0, 0, natW, natH);
                        const outData = pCtx.createImageData(natW, natH);
                        for (let i = 0; i < imgData.data.length; i += 4) {
                            if (imgData.data[i] > 10) {
                                outData.data[i] = 245;
                                outData.data[i + 1] = 158;
                                outData.data[i + 2] = 11;
                                outData.data[i + 3] = 180;
                            }
                        }
                        pCtx.putImageData(outData, 0, 0);
                        updateMaskStatusBadge();
                    };
                }
            };
            const executeAutoMaskRequest = async (acknowledgedBaseline = false) => {
                if (!filename || filename === "None") return;
                autoRunBtn.textContent = "⏳ Parsing...";
                try {
                    const res = await api.fetchApi("/ssg/mugshot/auto_segment", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            image: filename,
                            target_mode: state.auto_segment_mode || "Person / Subject",
                            acknowledged_sam2: acknowledgedBaseline || (state.sam2_choice === "baseline")
                        })
                    });
                    const json = await res.json();
                    if (json.needs_engine_decision) {
                        autoRunBtn.textContent = "⚡ Auto-Mask";
                        showEngineDecisionModal(json, (choice, remember) => {
                            if (remember) {
                                state.sam2_choice = choice;
                                commitLoaderState(node, state);
                            }
                            if (choice === "baseline") {
                                executeAutoMaskRequest(true);
                            } else if (choice === "pro") {
                                executeAutoMaskRequest(false);
                            }
                        });
                        return;
                    }
                    if (json.success && json.mask_data) {
                        saveHistoryState();
                        const parsedImg = new Image();
                        parsedImg.src = json.mask_data;
                        parsedImg.onload = () => {
                            const offCanvas = document.createElement("canvas");
                            offCanvas.width = paintCanvas.width;
                            offCanvas.height = paintCanvas.height;
                            const offCtx = offCanvas.getContext("2d");
                            offCtx.drawImage(parsedImg, 0, 0, paintCanvas.width, paintCanvas.height);
                            const imgData = offCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height);
                            const outData = pCtx.createImageData(paintCanvas.width, paintCanvas.height);
                            for (let i = 0; i < imgData.data.length; i += 4) {
                                if (imgData.data[i] > 10) {
                                    outData.data[i] = 245;
                                    outData.data[i + 1] = 158;
                                    outData.data[i + 2] = 11;
                                    outData.data[i + 3] = 180;
                                }
                            }
                            pCtx.putImageData(outData, 0, 0);
                            autoRunBtn.textContent = "✔ Injected!";
                            setTimeout(() => { autoRunBtn.textContent = "⚡ Auto-Mask"; }, 1400);
                        };
                    } else {
                        autoRunBtn.textContent = "⚠ Failed";
                        setTimeout(() => { autoRunBtn.textContent = "⚡ Auto-Mask"; }, 1400);
                    }
                } catch (e) {
                    console.error("[SSG Mugshot] Segmentation route error:", e);
                    autoRunBtn.textContent = "⚠ Error";
                    setTimeout(() => { autoRunBtn.textContent = "⚡ Auto-Mask"; }, 1400);
                }
            };
            autoRunBtn.addEventListener("click", () => executeAutoMaskRequest(false));
            const executePointSnapRequest = async (x, y, isNegative) => {
                if (!filename || filename === "None") return;
                pointSnapBtn.textContent = "⏳ Snapping...";
                try {
                    const res = await api.fetchApi("/ssg/mugshot/sam2_point", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            image: filename,
                            points: [[x, y]],
                            labels: [isNegative ? 0 : 1]
                        })
                    });
                    const json = await res.json();
                    if (json.needs_engine_decision) {
                        pointSnapBtn.textContent = "🎯 Point-Snap";
                        showEngineDecisionModal(json, (choice, remember) => {
                            if (remember) {
                                state.sam2_choice = choice;
                                commitLoaderState(node, state);
                            }
                            if (choice === "pro") {
                                executePointSnapRequest(x, y, isNegative);
                            }
                        });
                        return;
                    }
                    if (json.success && json.mask_data) {
                        saveHistoryState();
                        const snappedImg = new Image();
                        snappedImg.src = json.mask_data;
                        snappedImg.onload = () => {
                            const offCanvas = document.createElement("canvas");
                            offCanvas.width = paintCanvas.width;
                            offCanvas.height = paintCanvas.height;
                            const offCtx = offCanvas.getContext("2d");
                            offCtx.drawImage(snappedImg, 0, 0, paintCanvas.width, paintCanvas.height);
                            const snapData = offCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height);
                            const currentData = pCtx.getImageData(0, 0, paintCanvas.width, paintCanvas.height);
                            for (let i = 0; i < snapData.data.length; i += 4) {
                                if (snapData.data[i] > 10) {
                                    if (isNegative) {
                                        currentData.data[i + 3] = 0;
                                    } else {
                                        currentData.data[i] = 245;
                                        currentData.data[i + 1] = 158;
                                        currentData.data[i + 2] = 11;
                                        currentData.data[i + 3] = 180;
                                    }
                                }
                            }
                            pCtx.putImageData(currentData, 0, 0);
                            pointSnapBtn.textContent = "✔ Snapped!";
                            setTimeout(() => { pointSnapBtn.textContent = "🎯 Point-Snap"; }, 1000);
                        };
                    } else {
                        pointSnapBtn.textContent = "⚠ No Snap";
                        setTimeout(() => { pointSnapBtn.textContent = "🎯 Point-Snap"; }, 1200);
                    }
                } catch (e) {
                    console.error("[SSG Mugshot] Point-Snap failure:", e);
                    pointSnapBtn.textContent = "⚠ Error";
                    setTimeout(() => { pointSnapBtn.textContent = "🎯 Point-Snap"; }, 1200);
                }
            };
            const applyZoom = () => {
                stack.style.transform = `scale(${zoom})`;
                zoomHud.textContent = `${Math.round(zoom * 100)}%`;
                const natW = baseImg.naturalWidth || 512;
                const natH = baseImg.naturalHeight || 512;
                stageWrapper.style.minWidth = `${Math.max(viewport.clientWidth, (natW * zoom) + 80)}px`;
                stageWrapper.style.minHeight = `${Math.max(viewport.clientHeight, (natH * zoom) + 80)}px`;
                updateCursorPreview();
            };
            viewport.addEventListener("wheel", (e) => {
                e.preventDefault();
                const prevZoom = zoom;
                const zoomFactor = e.deltaY < 0 ? 1.15 : 0.87;
                zoom = Math.min(8.0, Math.max(0.15, zoom * zoomFactor));
                const scrollCenterX = viewport.scrollLeft + (viewport.clientWidth / 2);
                const scrollCenterY = viewport.scrollTop + (viewport.clientHeight / 2);
                applyZoom();
                viewport.scrollLeft = (scrollCenterX * (zoom / prevZoom)) - (viewport.clientWidth / 2);
                viewport.scrollTop = (scrollCenterY * (zoom / prevZoom)) - (viewport.clientHeight / 2);
            }, { passive: false });
            resetZoomBtn.addEventListener("click", () => {
                const availW = Math.max(200, viewport.clientWidth - 80);
                const availH = Math.max(200, viewport.clientHeight - 80);
                zoom = Math.min(availW / (baseImg.naturalWidth || 512), availH / (baseImg.naturalHeight || 512), 1.0);
                applyZoom();
                centerCanvasInViewport();
            });
            const getCanvasCoords = (e) => {
                const rect = paintCanvas.getBoundingClientRect();
                return {
                    x: (e.clientX - rect.left) * (paintCanvas.width / rect.width),
                    y: (e.clientY - rect.top) * (paintCanvas.height / rect.height)
                };
            };
            const paintStroke = (pos) => {
                if (!lastPos) lastPos = pos;
                pCtx.save();
                pCtx.lineCap = "round";
                pCtx.lineJoin = "round";
                pCtx.lineWidth = (state.brush_radius || 35) * 2;
                if (state.brush_mode === "erase") {
                    pCtx.globalCompositeOperation = "destination-out";
                    pCtx.strokeStyle = "rgba(0,0,0,1)";
                } else {
                    pCtx.globalCompositeOperation = "source-over";
                    pCtx.strokeStyle = "rgba(245, 158, 11, 0.70)";
                }
                pCtx.beginPath();
                pCtx.moveTo(lastPos.x, lastPos.y);
                pCtx.lineTo(pos.x, pos.y);
                pCtx.stroke();
                pCtx.restore();
                lastPos = pos;
            };
            paintCanvas.addEventListener("pointerdown", (e) => {
                if (isPointSnapActive) {
                    const coords = getCanvasCoords(e);
                    const isNeg = e.shiftKey || (e.button === 2);
                    executePointSnapRequest(coords.x, coords.y, isNeg);
                    return;
                }
                if (e.button === 0) {
                    saveHistoryState();
                    isDrawing = true;
                    paintCanvas.setPointerCapture(e.pointerId);
                    lastPos = getCanvasCoords(e);
                    paintStroke(lastPos);
                }
            });
            paintCanvas.addEventListener("contextmenu", (e) => {
                if (isPointSnapActive) {
                    e.preventDefault();
                    const coords = getCanvasCoords(e);
                    executePointSnapRequest(coords.x, coords.y, true);
                }
            });
            viewport.addEventListener("pointermove", (e) => {
                cursorPreview.style.left = `${e.clientX}px`;
                cursorPreview.style.top = `${e.clientY}px`;
                cursorPreview.style.display = "block";
                if (isDrawing && !isPointSnapActive) {
                    paintStroke(getCanvasCoords(e));
                }
            });
            const stopDrawing = (e) => {
                if (isDrawing) {
                    isDrawing = false;
                    lastPos = null;
                    if (e.pointerId) {
                        try { paintCanvas.releasePointerCapture(e.pointerId); } catch (_) {}
                    }
                }
            };
            paintCanvas.addEventListener("pointerup", stopDrawing);
            viewport.addEventListener("pointerleave", () => {
                cursorPreview.style.display = "none";
                if (isDrawing) {
                    isDrawing = false;
                    lastPos = null;
                }
            });
            invertBtn.addEventListener("click", () => {
                saveHistoryState();
                const w = paintCanvas.width;
                const h = paintCanvas.height;
                const imgData = pCtx.getImageData(0, 0, w, h);
                for (let i = 0; i < imgData.data.length; i += 4) {
                    if (imgData.data[i + 3] > 10) {
                        imgData.data[i + 3] = 0;
                    } else {
                        imgData.data[i] = 245;
                        imgData.data[i + 1] = 158;
                        imgData.data[i + 2] = 11;
                        imgData.data[i + 3] = 180;
                    }
                }
                pCtx.putImageData(imgData, 0, 0);
            });
            triggerStudioClear = () => {
                saveHistoryState();
                pCtx.clearRect(0, 0, paintCanvas.width, paintCanvas.height);
                if (maskDataWidget) {
                    maskDataWidget.value = "";
                }
                commitLoaderState(node, state);
                updateNodeFaceCompositedPreview(node);
                updateMaskStatusBadge();
                studioClearBtn.innerHTML = `<span>✔</span><span>Cleared</span>`;
                setTimeout(() => { studioClearBtn.innerHTML = `<span>✖</span><span>Clear</span>`; }, 1200);
            };
            triggerStudioSave = () => {
                const w = paintCanvas.width;
                const h = paintCanvas.height;
                const exportCanvas = document.createElement("canvas");
                exportCanvas.width = w;
                exportCanvas.height = h;
                const expCtx = exportCanvas.getContext("2d");
                const liveData = pCtx.getImageData(0, 0, w, h);
                const monoData = expCtx.createImageData(w, h);
                let hasDrawnPixels = false;
                for (let i = 0; i < liveData.data.length; i += 4) {
                    const isPainted = liveData.data[i + 3] > 10;
                    if (isPainted) hasDrawnPixels = true;
                    const val = isPainted ? 255 : 0;
                    monoData.data[i] = val;
                    monoData.data[i + 1] = val;
                    monoData.data[i + 2] = val;
                    monoData.data[i + 3] = 255;
                }
                expCtx.putImageData(monoData, 0, 0);
                if (maskDataWidget) {
                    maskDataWidget.value = hasDrawnPixels ? exportCanvas.toDataURL("image/png") : "";
                }
                commitLoaderState(node, state);
                updateNodeFaceCompositedPreview(node);
                updateMaskStatusBadge();
                studioSaveBtn.innerHTML = `<span>✔</span><span>Saved!</span>`;
                setTimeout(() => { studioSaveBtn.innerHTML = `<span>💾</span><span>Save Mask</span>`; }, 1400);
            };
            stack.appendChild(baseImg);
            stack.appendChild(paintCanvas);
            stageWrapper.appendChild(stack);
            viewport.appendChild(stageWrapper);
            container.appendChild(viewport);
            mainStage.appendChild(container);
        // ==================================================================
        // TAB 2: ⚙ SETTINGS (CLEAN 2-COLUMN MATRIX WITH FIELD GUIDANCE)
        // ==================================================================
        } else if (paneId === "settings") {
            mainStage.style.overflowY = "auto";
            mainStage.style.padding = "16px";
            const grid = document.createElement("div");
            grid.className = "ssg-deck-2col-grid";
            // ── COLUMN 1: INGESTION, GEOMETRY & FIELD GUIDE ──
            const col1 = document.createElement("div");
            col1.style.display = "flex";
            col1.style.flexDirection = "column";
            col1.style.gap = "14px";
            const ingestCard = document.createElement("div");
            ingestCard.className = "ssg-deck-card";
            ingestCard.innerHTML = `<div class="ssg-deck-card-title">Image Ingestion & Batch Mode</div>`;
            const modeRow = document.createElement("div");
            modeRow.className = "ssg-fixed-row";
            modeRow.innerHTML = `<label>Mode:</label>`;
            const modeChips = document.createElement("div");
            modeChips.className = "ssg-deck-chip-group";
            [
                { id: "single", label: "Single File" },
                { id: "folder", label: "Directory Batch" }
            ].forEach(m => {
                const chip = document.createElement("button");
                chip.className = `ssg-deck-chip ${state.ingest_mode === m.id ? "active" : ""}`;
                chip.textContent = m.label;
                chip.addEventListener("click", () => {
                    state.ingest_mode = m.id;
                    commitLoaderState(node, state);
                    updateNodeFaceCompositedPreview(node);
                    renderDeckPane("settings");
                });
                modeChips.appendChild(chip);
            });
            modeRow.appendChild(modeChips);
            ingestCard.appendChild(modeRow);
            const pathRow = document.createElement("div");
            pathRow.className = "ssg-fixed-row";
            pathRow.style.opacity = state.ingest_mode === "folder" ? "1.0" : "0.35";
            pathRow.style.pointerEvents = state.ingest_mode === "folder" ? "auto" : "none";
            const pathInput = document.createElement("input");
            pathInput.type = "text";
            pathInput.className = "ssg-deck-input-text";
            pathInput.placeholder = "Enter absolute folder path...";
            pathInput.value = state.folder_path || "";
            pathInput.addEventListener("input", (e) => {
                state.folder_path = (e.target.value || "").replace(/^["']|["']$/g, "").trim();
                commitLoaderState(node, state);
            });
            pathRow.appendChild(pathInput);
            ingestCard.appendChild(pathRow);
            const recRow = document.createElement("div");
            recRow.className = "ssg-fixed-row";
            recRow.innerHTML = `<label>Include Subdirectories:</label>`;
            const recBtn = document.createElement("button");
            recBtn.className = `ssg-deck-chip ${state.recursive ? "active" : ""}`;
            recBtn.textContent = state.recursive ? "Recursive: ON" : "Recursive: OFF";
            recBtn.addEventListener("click", () => {
                state.recursive = !state.recursive;
                recBtn.textContent = state.recursive ? "Recursive: ON" : "Recursive: OFF";
                recBtn.classList.toggle("active", state.recursive);
                commitLoaderState(node, state);
            });
            recRow.appendChild(recBtn);
            ingestCard.appendChild(recRow);
            const chunkRow = document.createElement("div");
            chunkRow.className = "ssg-fixed-row";
            chunkRow.innerHTML = `<label>Chunk Size (Step):</label>`;
            const chunkWrap = document.createElement("div");
            chunkWrap.className = "ssg-deck-slider-wrap";
            const chunkSlider = document.createElement("input");
            chunkSlider.type = "range";
            chunkSlider.min = "1";
            chunkSlider.max = "32";
            chunkSlider.value = state.chunk_size || 2;
            const chunkVal = document.createElement("span");
            chunkVal.className = "ssg-deck-slider-val";
            chunkVal.textContent = chunkSlider.value;
            chunkSlider.addEventListener("input", e => {
                state.chunk_size = parseInt(e.target.value, 10);
                chunkVal.textContent = state.chunk_size;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(chunkVal, chunkSlider, (v) => {
                state.chunk_size = Math.max(1, Math.min(32, Math.round(v)));
                chunkSlider.value = state.chunk_size;
                chunkVal.textContent = state.chunk_size;
                commitLoaderState(node, state);
            }, true);
            chunkWrap.appendChild(chunkSlider);
            chunkWrap.appendChild(chunkVal);
            chunkRow.appendChild(chunkWrap);
            ingestCard.appendChild(chunkRow);

            const sortRow = document.createElement("div");
            sortRow.className = "ssg-fixed-row";
            sortRow.innerHTML = `<label>Sort Order:</label>`;
            const sortSelect = document.createElement("select");
            sortSelect.className = "ssg-deck-select";
            ["Alphabetical", "Date Modified", "Reverse"].forEach(s => {
                const o = document.createElement("option");
                o.value = s;
                o.textContent = s;
                if ((state.sort_order || "Alphabetical") === s) o.selected = true;
                sortSelect.appendChild(o);
            });
            sortSelect.addEventListener("change", e => {
                state.sort_order = e.target.value;
                commitLoaderState(node, state);
            });
            sortRow.appendChild(sortSelect);
            ingestCard.appendChild(sortRow);

            const limitRow = document.createElement("div");
            limitRow.className = "ssg-fixed-row";
            limitRow.innerHTML = `<label>Batch File Limit:</label>`;
            const limitWrap = document.createElement("div");
            limitWrap.className = "ssg-deck-slider-wrap";
            const limitSlider = document.createElement("input");
            limitSlider.type = "range";
            limitSlider.min = "1";
            limitSlider.max = "500";
            limitSlider.value = state.total_limit || 100;
            const limitVal = document.createElement("span");
            limitVal.className = "ssg-deck-slider-val";
            limitVal.textContent = limitSlider.value;
            limitSlider.addEventListener("input", e => {
                state.total_limit = parseInt(e.target.value, 10);
                limitVal.textContent = state.total_limit;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(limitVal, limitSlider, (v) => {
                state.total_limit = Math.max(1, Math.min(500, Math.round(v)));
                limitSlider.value = state.total_limit;
                limitVal.textContent = state.total_limit;
                commitLoaderState(node, state);
            }, true);
            limitWrap.appendChild(limitSlider);
            limitWrap.appendChild(limitVal);
            limitRow.appendChild(limitWrap);
            ingestCard.appendChild(limitRow);

            const cursorRow = document.createElement("div");
            cursorRow.className = "ssg-fixed-row";
            cursorRow.innerHTML = `<label>Batch Cursor:</label>`;
            const resetCursorBtn = document.createElement("button");
            resetCursorBtn.className = "ssg-deck-chip";
            resetCursorBtn.textContent = "↺ Reset to Start";
            resetCursorBtn.addEventListener("click", () => {
                state.current_cursor = 0;
                state.reset_cursor = true;
                commitLoaderState(node, state);
                resetCursorBtn.textContent = "✔ Cursor Reset";
                setTimeout(() => {
                    state.reset_cursor = false;
                    commitLoaderState(node, state);
                    resetCursorBtn.textContent = "↺ Reset to Start";
                }, 1200);
            });
            cursorRow.appendChild(resetCursorBtn);
            ingestCard.appendChild(cursorRow);
            col1.appendChild(ingestCard);
            const geomCard = document.createElement("div");
            geomCard.className = "ssg-deck-card";
            geomCard.innerHTML = `<div class="ssg-deck-card-title">Geometry & Normalization</div>`;
            const ratioRow = document.createElement("div");
            ratioRow.className = "ssg-fixed-row";
            ratioRow.innerHTML = `<label>Aspect Ratio:</label>`;
            const ratioSelect = document.createElement("select");
            ratioSelect.className = "ssg-deck-select";
            ["Original", "1:1 (Square)", "16:9 (Widescreen)", "9:16 (Portrait)", "4:3 (Landscape)", "3:4 (Portrait)", "21:9 (Cinematic)"].forEach(r => {
                const opt = document.createElement("option");
                opt.value = r;
                opt.textContent = r;
                if (state.target_ratio === r) opt.selected = true;
                ratioSelect.appendChild(opt);
            });
            ratioSelect.addEventListener("change", e => {
                state.target_ratio = e.target.value;
                commitLoaderState(node, state);
                const isOrig = (!state.target_ratio || state.target_ratio === "Original");
                ratioBadge.className = `ssg-titlebar-ratio-badge ${isOrig ? "dimmed" : "forced"}`;
                ratioBadge.textContent = isOrig ? "Original Ratio" : state.target_ratio;
            });
            ratioRow.appendChild(ratioSelect);
            geomCard.appendChild(ratioRow);
            const cropRow = document.createElement("div");
            cropRow.className = "ssg-fixed-row";
            cropRow.innerHTML = `<label>Framing Policy:</label>`;
            const cropChips = document.createElement("div");
            cropChips.className = "ssg-deck-chip-group";
            ["Center Crop", "Pad / Letterbox"].forEach(m => {
                const chip = document.createElement("button");
                chip.className = `ssg-deck-chip ${state.crop_mode === m ? "active" : ""}`;
                chip.textContent = m;
                chip.addEventListener("click", () => {
                    state.crop_mode = m;
                    cropChips.querySelectorAll(".ssg-deck-chip").forEach(c => c.classList.remove("active"));
                    chip.classList.add("active");
                    commitLoaderState(node, state);
                });
                cropChips.appendChild(chip);
            });
            cropRow.appendChild(cropChips);
            geomCard.appendChild(cropRow);

            const maxResRow = document.createElement("div");
            maxResRow.className = "ssg-fixed-row";
            maxResRow.innerHTML = `<label>Max Resolution:</label>`;
            const maxResWrap = document.createElement("div");
            maxResWrap.className = "ssg-deck-slider-wrap";
            const maxResSlider = document.createElement("input");
            maxResSlider.type = "range";
            maxResSlider.min = "512";
            maxResSlider.max = "4096";
            maxResSlider.step = "64";
            maxResSlider.value = state.max_res || 2048;
            const maxResVal = document.createElement("span");
            maxResVal.className = "ssg-deck-slider-val";
            maxResVal.textContent = `${maxResSlider.value}px`;
            maxResSlider.addEventListener("input", e => {
                state.max_res = parseInt(e.target.value, 10);
                maxResVal.textContent = `${state.max_res}px`;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(maxResVal, maxResSlider, (v) => {
                state.max_res = Math.max(512, Math.min(4096, Math.round(v)));
                maxResSlider.value = state.max_res;
                maxResVal.textContent = `${state.max_res}px`;
                commitLoaderState(node, state);
            }, true);
            maxResWrap.appendChild(maxResSlider);
            maxResWrap.appendChild(maxResVal);
            maxResRow.appendChild(maxResWrap);
            geomCard.appendChild(maxResRow);
            col1.appendChild(geomCard);
            const infoCard = document.createElement("div");
            infoCard.className = "ssg-deck-card";
            infoCard.innerHTML = `
                <div class="ssg-deck-card-title">Operational Field Guide</div>
                <div class="ssg-deck-helper-box" style="margin-bottom: 6px;">
                    <strong>💡 Windows Path Tip:</strong> Highlight your target folder in File Explorer and press <strong>Ctrl + Shift + C</strong> (Copy as path). Quotes are automatically stripped.
                </div>
                <div class="ssg-deck-helper-box" style="margin-bottom: 6px;">
                    <strong>🎯 Point-Snap Mode:</strong><br/>
                    • <strong>Left Click:</strong> Add object / garment contour to mask.<br/>
                    • <strong>Right Click or Shift+Click:</strong> Subtract clicked area from mask.
                </div>
                <div class="ssg-deck-helper-box">
                    <strong>⚡ Single Source of Truth:</strong> Whatever mask is painted in Mask Studio governs queue generation directly. Clearing the mask outputs a pure zero mask. Selecting a new image purges existing masks automatically.
                </div>
            `;
            col1.appendChild(infoCard);
            grid.appendChild(col1);
            // ── COLUMN 2: MASKING ENGINE, VAE TILING & MODEL DIRECTIVES ──
            const col2 = document.createElement("div");
            col2.style.display = "flex";
            col2.style.flexDirection = "column";
            col2.style.gap = "14px";
            const maskEngineCard = document.createElement("div");
            maskEngineCard.className = "ssg-deck-card";
            maskEngineCard.innerHTML = `<div class="ssg-deck-card-title">Masking & Morphological Engine</div>`;
            const autoModeRow = document.createElement("div");
            autoModeRow.className = "ssg-fixed-row";
            autoModeRow.innerHTML = `<label>Headless Auto-Mode:</label>`;
            const autoSelect = document.createElement("select");
            autoSelect.className = "ssg-deck-select";
            [
                "None / Manual Only",
                "Person / Subject",
                "Upper Body (Tops)",
                "Lower Body (Bottoms)",
                "Full Outfit",
                "Face & Skin",
                "Background (Invert)"
            ].forEach(opt => {
                const o = document.createElement("option");
                o.value = opt;
                o.textContent = opt;
                if (state.auto_segment_mode === opt) o.selected = true;
                autoSelect.appendChild(o);
            });
            autoSelect.addEventListener("change", e => {
                state.auto_segment_mode = e.target.value;
                commitLoaderState(node, state);
            });
            autoModeRow.appendChild(autoSelect);
            maskEngineCard.appendChild(autoModeRow);
            const growRow = document.createElement("div");
            growRow.className = "ssg-fixed-row";
            growRow.innerHTML = `<label>Mask Boundary Grow:</label>`;
            const growWrap = document.createElement("div");
            growWrap.className = "ssg-deck-slider-wrap";
            const growSlider = document.createElement("input");
            growSlider.type = "range";
            growSlider.min = "0";
            growSlider.max = "64";
            growSlider.value = state.mask_grow_pixels ?? 6;
            const growVal = document.createElement("span");
            growVal.className = "ssg-deck-slider-val";
            growVal.textContent = `${growSlider.value}px`;
            growSlider.addEventListener("input", e => {
                state.mask_grow_pixels = parseInt(e.target.value, 10);
                growVal.textContent = `${state.mask_grow_pixels}px`;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(growVal, growSlider, (v) => {
                state.mask_grow_pixels = Math.max(0, Math.min(64, Math.round(v)));
                growSlider.value = state.mask_grow_pixels;
                growVal.textContent = `${state.mask_grow_pixels}px`;
                commitLoaderState(node, state);
            }, true);
            growWrap.appendChild(growSlider);
            growWrap.appendChild(growVal);
            growRow.appendChild(growWrap);
            maskEngineCard.appendChild(growRow);
            const featherRow = document.createElement("div");
            featherRow.className = "ssg-fixed-row";
            featherRow.innerHTML = `<label>Gaussian Feather:</label>`;
            const featherWrap = document.createElement("div");
            featherWrap.className = "ssg-deck-slider-wrap";
            const featherSlider = document.createElement("input");
            featherSlider.type = "range";
            featherSlider.min = "0";
            featherSlider.max = "32";
            featherSlider.value = state.mask_feather_radius ?? 8;
            const featherVal = document.createElement("span");
            featherVal.className = "ssg-deck-slider-val";
            featherVal.textContent = `${featherSlider.value}px`;
            featherSlider.addEventListener("input", e => {
                state.mask_feather_radius = parseInt(e.target.value, 10);
                featherVal.textContent = `${state.mask_feather_radius}px`;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(featherVal, featherSlider, (v) => {
                state.mask_feather_radius = Math.max(0, Math.min(32, Math.round(v)));
                featherSlider.value = state.mask_feather_radius;
                featherVal.textContent = `${state.mask_feather_radius}px`;
                commitLoaderState(node, state);
            }, true);
            featherWrap.appendChild(featherSlider);
            featherWrap.appendChild(featherVal);
            featherRow.appendChild(featherWrap);
            maskEngineCard.appendChild(featherRow);

            const invertRow = document.createElement("div");
            invertRow.className = "ssg-fixed-row";
            invertRow.innerHTML = `<label>Invert Output Mask:</label>`;
            const invertToggleBtn = document.createElement("button");
            invertToggleBtn.className = `ssg-deck-chip ${state.invert_mask ? "active" : ""}`;
            invertToggleBtn.textContent = state.invert_mask ? "Invert: ON" : "Invert: OFF";
            invertToggleBtn.addEventListener("click", () => {
                state.invert_mask = !state.invert_mask;
                invertToggleBtn.textContent = state.invert_mask ? "Invert: ON" : "Invert: OFF";
                invertToggleBtn.classList.toggle("active", state.invert_mask);
                commitLoaderState(node, state);
            });
            invertRow.appendChild(invertToggleBtn);
            maskEngineCard.appendChild(invertRow);
            col2.appendChild(maskEngineCard);
            const vaeCard = document.createElement("div");
            vaeCard.className = "ssg-deck-card";
            vaeCard.innerHTML = `<div class="ssg-deck-card-title">Latent Encoding & VAE Tiling Setup</div>`;
            const packRow = document.createElement("div");
            packRow.className = "ssg-fixed-row";
            packRow.innerHTML = `<label>Pack Noise Mask into Latent:</label>`;
            const packBtn = document.createElement("button");
            packBtn.className = `ssg-deck-chip ${state.encode_mask_to_latent ? "active" : ""}`;
            packBtn.textContent = state.encode_mask_to_latent ? "Pack Mask: ON" : "Pack Mask: OFF";
            packBtn.addEventListener("click", () => {
                state.encode_mask_to_latent = !state.encode_mask_to_latent;
                packBtn.textContent = state.encode_mask_to_latent ? "Pack Mask: ON" : "Pack Mask: OFF";
                packBtn.classList.toggle("active", state.encode_mask_to_latent);
                commitLoaderState(node, state);
            });
            packRow.appendChild(packBtn);
            vaeCard.appendChild(packRow);
            const tRow = document.createElement("div");
            tRow.className = "ssg-fixed-row";
            tRow.innerHTML = `<label>Tiled Encoding (OOM Defense):</label>`;
            const tBtn = document.createElement("button");
            tBtn.className = `ssg-deck-chip ${state.tiled_encode ? "active" : ""}`;
            tBtn.textContent = state.tiled_encode ? "Tiled: ENABLED" : "Tiled: OFF";
            tBtn.addEventListener("click", () => {
                state.tiled_encode = !state.tiled_encode;
                tBtn.textContent = state.tiled_encode ? "Tiled: ENABLED" : "Tiled: OFF";
                tBtn.classList.toggle("active", state.tiled_encode);
                commitLoaderState(node, state);
            });
            tRow.appendChild(tBtn);
            vaeCard.appendChild(tRow);
            const tileRow = document.createElement("div");
            tileRow.className = "ssg-fixed-row";
            tileRow.innerHTML = `<label>Tile Dimension (Pixels):</label>`;
            const tileWrap = document.createElement("div");
            tileWrap.className = "ssg-deck-slider-wrap";
            const tileSlider = document.createElement("input");
            tileSlider.type = "range";
            tileSlider.min = "256";
            tileSlider.max = "2048";
            tileSlider.step = "64";
            tileSlider.value = state.encode_tile_size || 512;
            const tileVal = document.createElement("span");
            tileVal.className = "ssg-deck-slider-val";
            tileVal.textContent = `${tileSlider.value}px`;
            tileSlider.addEventListener("input", e => {
                state.encode_tile_size = parseInt(e.target.value, 10);
                tileVal.textContent = `${state.encode_tile_size}px`;
                commitLoaderState(node, state);
            });
            attachInlineNumericEditor(tileVal, tileSlider, (v) => { state.encode_tile_size = v; commitLoaderState(node, state); }, true);
            tileWrap.appendChild(tileSlider);
            tileWrap.appendChild(tileVal);
            tileRow.appendChild(tileWrap);
            vaeCard.appendChild(tileRow);
            col2.appendChild(vaeCard);
            const guideCard = document.createElement("div");
            guideCard.className = "ssg-deck-card";
            guideCard.innerHTML = `
                <div class="ssg-deck-card-title">Model Directives & Segmentation Stack</div>
                <div class="ssg-deck-helper-box">
                    <strong>Subject & Body Isolation:</strong><br/>
                    • Engine: <code>BiRefNet-general</code> (Zero-wire ONNX)<br/>
                    • Directory: <code>ComfyUI/models/onnx/</code> or <code>models/background_removal/</code><br/>
                    • Purpose: Sub-pixel alpha matting for hair, limbs, and complex silhouettes.<br/>
                </div>
                <div class="ssg-deck-helper-box" style="margin-top: 6px;">
                    <strong>Garment & Precision Parsing:</strong><br/>
                    • <strong>Coarse Guidance:</strong> <code>schp-atr-18-int8-static.onnx</code> in <code>models/onnx/</code><br/>
                    • <strong>Boundary Snap:</strong> <code>sam3.safetensors</code> in <code>models/sam3/</code> (auto-fallback to <code>sam2.1_hiera_base_plus.pt</code> in <code>models/sam2/</code>)<br/>
                    • <strong>Interaction:</strong> Use <code>⚡ Auto-Mask</code> for automated hybrid bounding or <code>🎯 Point-Snap</code> for interactive clicks.
                </div>
            `;
            col2.appendChild(guideCard);
            grid.appendChild(col2);
            mainStage.appendChild(grid);
        }
    }
    switchTab(state.active_pane || "studio");
}
function getMugshotOutputMode(node) {
    const outputs = Array.isArray(node?.outputs) ? node.outputs : [];
    const hasOutputLinks = (pinName) => {
        const out = outputs.find(o => o && o.name === pinName);
        return Boolean(out && Array.isArray(out.links) && out.links.length > 0);
    };
    const latentLinked = hasOutputLinks("latent");
    const maskLinked = hasOutputLinks("mask");
    const targetSocket = node?.properties?.target_socket || node?.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    const lane = socketNode?.properties?.bus_lane ?? 1;
    const busChan = window.SSG_BUS?.channels?.[lane] || {};
    const samplingState = busChan.sampling || {};
    const pupState = busChan.puppeteer || {};
    const hmbDemand = samplingState.inbound_required === true || String(samplingState.topology_state || "").toUpperCase() === "INGEST";
    const pupWantsMask = pupState.requires_person_mask === true && !hmbDemand;
    const maskWidget = node?.widgets?.find(w => w.name === "custom_mask_data");
    const hasMask = Boolean(maskWidget?.value && maskWidget.value.length > 50);

    if (hmbDemand) {
        return {
            code: "LAT",
            color: "#C084FC",
            bgColor: "rgba(192, 132, 252, 0.15)",
            title: "Latent Mode: Outputting latent to Hold My Beer"
        };
    }
    if (pupWantsMask) {
        return {
            code: "MSK",
            color: AW_EMERALD,
            bgColor: "rgba(0, 255, 102, 0.15)",
            title: "Mask Mode: Outputting mask to Puppeteer"
        };
    }
    if (latentLinked) {
        return {
            code: "LAT",
            color: "#C084FC",
            bgColor: "rgba(192, 132, 252, 0.15)",
            title: "Latent Mode: Outputting latent to Hold My Beer"
        };
    }
    if (maskLinked) {
        return {
            code: "MSK",
            color: AW_EMERALD,
            bgColor: "rgba(0, 255, 102, 0.15)",
            title: "Mask Mode: Outputting mask to Puppeteer"
        };
    }
    return {
        code: "IMG",
        color: AW_CYAN,
        bgColor: "rgba(0, 229, 255, 0.12)",
        title: hasMask
            ? "Image Mode: Outputting image only (local mask painted)"
            : "Image Mode: Outputting image only"
    };
}
function configureImageLoaderChassis(node) {
    if (!node) return;
    const identifier = node.type || node.comfyClass;
    if (identifier !== "SSGMugshot") return;
    ensureMugshotSpecificStyles();
    node.properties = node.properties || {};
    if (node.properties.bypassed === undefined) {
        const initState = getNormalizedLoaderState(node);
        node.properties.bypassed = Boolean(initState.bypassed);
    } else {
        node.properties.bypassed = Boolean(node.properties.bypassed);
    }
    suppressDomManifest(node, ["deck_config", "custom_mask_data"]);
    configureStandardChassis(node, {
        id: "ssg_mug_shot_launcher_btn",
        label: "⚙ Advanced Settings",
        onClick: () => openLoaderDeck(node)
    }, CHASSIS_WIDTH_STANDARD);

    if (!node._ssgMugshotBannerWidget) {
        const bannerEl = document.createElement("div");
        bannerEl.className = "ssg-mugshot-status-banner";
        bannerEl.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.45); background: #0A0D13; color: #00E5FF;";
        bannerEl.textContent = "IMG · NO MASK · SINGLE";

        const bannerW = node.addDOMWidget("ssg_mug_shot_status_banner", "custom", bannerEl, {
            serialize: false,
            hideOnZoom: false
        });
        if (bannerW) {
            bannerW.computeSize = (width) => [width || CHASSIS_WIDTH_STANDARD, 38];
            node._ssgMugshotBannerWidget = bannerW;
        }
        node._statusBanner = bannerEl;
    }

    node.isBypassed = function () {
        return Boolean(this.properties?.bypassed) || isNodeHardBypassed(this);
    };

    node.setBypassed = function (val) {
        const next = Boolean(val);
        this.properties = this.properties || {};
        this.properties.bypassed = next;
        if (!next) {
            clearHardBypassState(this);
        }
        const state = getNormalizedLoaderState(this);
        state.bypassed = next;
        const cfgWidget = this.widgets?.find(w => w.name === "deck_config");
        if (cfgWidget) {
            cfgWidget.value = JSON.stringify(state);
        }
        this.onEngineSync();
        if (typeof window.SSG_updateHUDState === "function") {
            window.SSG_updateHUDState(app);
        }
        if (this.setDirtyCanvas) this.setDirtyCanvas(true, true);
    };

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

        if (this.isBypassed()) {
            setBanner("BYPASSED", AW_AMBER, "rgba(245, 158, 11, 0.45)");
            return;
        }

        const state = getNormalizedLoaderState(this);
        const maskWidget = this.widgets?.find(w => w.name === "custom_mask_data");
        const hasDomMask = Boolean(maskWidget?.value && maskWidget.value.length > 50);
        const hasBackendMask = Boolean(this._lastBackendStatus && !this._lastBackendStatus.bypassed && this._lastBackendStatus.has_mask);
        const hasMask = hasDomMask || hasBackendMask;
        const outMode = getMugshotOutputMode(this);
        const maskLabel = hasMask ? "MASK ON" : "NO MASK";
        const modeLabel = (state.ingest_mode === "folder") ? "BULK" : "SINGLE";
        const tiledSuffix = state.tiled_encode ? " · TILED" : "";
        const summary = `${outMode.code} · ${maskLabel} · ${modeLabel}${tiledSuffix}`;

        if (outMode.code === "LAT") {
            setBanner(summary, outMode.color, "rgba(192, 132, 252, 0.45)");
        } else if (hasMask || outMode.code === "MSK") {
            setBanner(summary, AW_EMERALD, "rgba(0, 255, 102, 0.45)");
        } else {
            setBanner(summary, AW_CYAN, "rgba(0, 229, 255, 0.45)");
        }
    };
    // Override background draw pass to ensure node face displays the live amber composite
    if (!node._ssgMugshotBgHooked) {
        node._ssgMugshotBgHooked = true;
        const originalDrawBackground = node.onDrawBackground;
        node.onDrawBackground = function (ctx) {
            if (originalDrawBackground) {
                originalDrawBackground.apply(this, arguments);
            }
            if (this.flags?.collapsed) return;
            const displayImg = this._ssgCompositedImg || (this.imgs && this.imgs[0]);
            if (displayImg && displayImg.complete && displayImg.naturalWidth > 0) {
                let startY = 152;
                if (Array.isArray(this.widgets)) {
                    for (const w of this.widgets) {
                        if (!w || w.hidden || w.options?.hidden || w.type === "hidden") continue;
                        if (typeof w.last_y === "number" && w.last_y > 0) {
                            const wh = typeof w.computeSize === "function"
                                ? (w.computeSize(this.size?.[0] || CHASSIS_WIDTH_STANDARD)?.[1] ?? 24)
                                : (w.height || 24);
                            startY = Math.max(startY, w.last_y + wh + 8);
                        }
                    }
                }
                const availW = this.size[0] - 20;
                const availH = this.size[1] - startY - 14;
                if (availW > 20 && availH > 20) {
                    const imgW = displayImg.naturalWidth;
                    const imgH = displayImg.naturalHeight;
                    const scale = Math.min(availW / imgW, availH / imgH);
                    const drawW = imgW * scale;
                    const drawH = imgH * scale;
                    const drawX = 10 + (availW - drawW) / 2;
                    const drawY = startY + (availH - drawH) / 2;
                    ctx.save();
                    ctx.fillStyle = "#040608";
                    ctx.fillRect(drawX, drawY, drawW, drawH);
                    ctx.drawImage(displayImg, drawX, drawY, drawW, drawH);
                    ctx.strokeStyle = "#1e293b";
                    ctx.lineWidth = 1;
                    ctx.strokeRect(drawX, drawY, drawW, drawH);
                    ctx.restore();
                }
            }
        };
    }
    node.getHUDModeBadge = function () {
        const isBypassed = node.isBypassed();
        const state = getNormalizedLoaderState(node);
        const isFolder = (state.ingest_mode === "folder");
        const outMode = getMugshotOutputMode(node);
        const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
        const hasMask = Boolean(maskWidget?.value && maskWidget.value.length > 50);
        return [
            {
                type: "toggle",
                text: isBypassed ? "BYPASS" : "ACTIVE",
                color: isBypassed ? AW_AMBER : AW_EMERALD,
                bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
                title: isBypassed
                    ? "Mugshot Bypassed (Click to activate)"
                    : "Mugshot Active (Click to soft-bypass & suppress preview bar)",
                onToggle: () => {
                    node.setBypassed(!node.isBypassed());
                }
            },
            {
                type: "toggle",
                text: hasMask ? "MASK" : (isFolder ? "DIR" : "IMG"),
                color: hasMask ? AW_EMERALD : (isFolder ? AW_AMBER : AW_CYAN),
                bgColor: hasMask ? "rgba(0, 255, 102, 0.15)" : (isFolder ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 229, 255, 0.12)"),
                title: hasMask ? "Active Native DOM Mask Painted" : (isFolder ? "Directory Batch Sweep Active" : "Single Image Ingestion")
            },
            {
                type: "badge",
                text: outMode.code,
                color: outMode.color,
                bgColor: outMode.bgColor,
                title: outMode.title
            }
        ];
    };
    const imageWidget = node.widgets?.find(w => w.name === "image");
    if (imageWidget && !imageWidget._ssgMugshotHooked) {
        node._lastLoadedImageName = String(imageWidget.value || "");
        const origCb = imageWidget.callback;
        imageWidget.callback = function (v) {
            const newName = String(v || "");
            if (node._lastLoadedImageName && node._lastLoadedImageName !== newName) {
                // Auto-Purge stale mask data when switching to a different file
                const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
                if (maskWidget) {
                    maskWidget.value = "";
                }
            }
            node._lastLoadedImageName = newName;
            if (origCb) origCb.apply(this, arguments);
            updateNodeFaceCompositedPreview(node);
        };
        imageWidget._ssgMugshotHooked = true;
    }
    node.syncBusLaneToConfig = () => {
        const targetSocket = node.properties?.target_socket ||
            node.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        const state = getNormalizedLoaderState(node);
        const lane = (socketNode?.properties?.bus_lane !== undefined)
            ? socketNode.properties.bus_lane
            : (state.bus_lane ?? 1);
        if (state.bus_lane !== lane) {
            state.bus_lane = lane;
            const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                cfgWidget.value = JSON.stringify(state);
            }
        }
    };
    const socketWidget = node.widgets?.find(w => w.name === "target_socket");
    if (socketWidget && !socketWidget._ssgTargetHooked) {
        const origCb = socketWidget.callback;
        socketWidget.callback = function (v) {
            if (origCb) origCb.apply(this, arguments);
            node.properties = node.properties || {};
            node.properties.target_socket = v;
            node.syncBusLaneToConfig();
            broadcastMugshotTelemetry(node);
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            applyHardBypassVisualState(node);
            node.setDirtyCanvas(true, true);
        };
        socketWidget._ssgTargetHooked = true;
    }
    if (!node._ssgMugshotBusHooked) {
        node._ssgMugshotBusHooked = true;
        const onBusSync = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
            if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                return;
            }
            if (e?.type === "ssg:bus_lane_updated") {
                if (e?.detail?.source !== "sampling" && e?.detail?.source !== "puppeteer") return;
                const evtLane = e?.detail?.lane;
                if (evtLane !== undefined) {
                    const targetSock = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
                    const sockNode = getSocketNodeForChannel(targetSock);
                    const liveLane = sockNode?.properties?.bus_lane ?? 1;
                    if (evtLane !== liveLane) return;
                }
            }
            node.syncBusLaneToConfig();
            if (e?.type !== "ssg:bus_lane_updated") {
                broadcastMugshotTelemetry(node);
            }
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            applyHardBypassVisualState(node);
            const isFlushing = Boolean(window.SSG_HydrationEngine?.getCanvasHydrationRecord?.(node)?.isFlushing);
            if (!isFlushing && typeof window.SSG_updateHUDState === "function") {
                window.SSG_updateHUDState(app);
            }
        };
        const onBackendMugshotStatus = (e) => {
            const d = e?.detail;
            if (!d) return;
            if (d.node_id && String(d.node_id) !== String(node.id)) return;
            node._lastBackendStatus = d;
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        };
        window.addEventListener("ssg:network_updated", onBusSync);
        window.addEventListener("ssg:socket_lane_changed", onBusSync);
        window.addEventListener("ssg:bus_sync_tick", onBusSync);
        window.addEventListener("ssg:bus_lane_updated", onBusSync);
        window.addEventListener("ssg:bus_lane_flushed", onBusSync);
        window.addEventListener("ssg:hard_bypass_changed", onBusSync);
        window.addEventListener("ssg:canvas_hydrated", onBusSync);
        api.addEventListener("ssg_mug_shot_status", onBackendMugshotStatus);
        const origOnRemoved = node.onRemoved;
        node.onRemoved = function () {
            if (typeof node._ssgCleanupCursorPreview === "function") {
                node._ssgCleanupCursorPreview();
            }
            if (node._ssgCompositedImg) {
                try {
                    node._ssgCompositedImg.onload = null;
                    node._ssgCompositedImg.onerror = null;
                } catch (_) {}
                node._ssgCompositedImg = null;
            }
            if (Array.isArray(node.imgs)) {
                for (const im of node.imgs) {
                    try {
                        if (im) {
                            im.onload = null;
                            im.onerror = null;
                        }
                    } catch (_) {}
                }
            }
            node.imgs = null;
            clearOwnedBusEntries(node, null);
            window.removeEventListener("ssg:network_updated", onBusSync);
            window.removeEventListener("ssg:socket_lane_changed", onBusSync);
            window.removeEventListener("ssg:bus_sync_tick", onBusSync);
            window.removeEventListener("ssg:bus_lane_updated", onBusSync);
            window.removeEventListener("ssg:bus_lane_flushed", onBusSync);
            window.removeEventListener("ssg:hard_bypass_changed", onBusSync);
            window.removeEventListener("ssg:canvas_hydrated", onBusSync);
            api.removeEventListener("ssg_mug_shot_status", onBackendMugshotStatus);
            if (origOnRemoved) origOnRemoved.apply(this, arguments);
        };
    }
    node._ssgFactoryReset = async (opts = {}) => {
        const skipRemoteDefaults = Boolean(opts?.skipRemoteDefaults);
        node._ssgHydratingDefaults = true;
        try {
            const maskWidget = node.widgets?.find(w => w.name === "custom_mask_data");
            if (maskWidget) maskWidget.value = "";
            node._ssgPreviewToken = (node._ssgPreviewToken || 0) + 1;
            if (node._ssgCompositedImg) {
                try {
                    node._ssgCompositedImg.onload = null;
                    node._ssgCompositedImg.onerror = null;
                } catch (_) {}
                node._ssgCompositedImg = null;
            }
            if (Array.isArray(node.imgs)) {
                for (const im of node.imgs) {
                    try {
                        if (im) {
                            im.onload = null;
                            im.onerror = null;
                        }
                    } catch (_) {}
                }
            }
            node.imgs = null;
            node._cachedImageResolution = null;
            node._lastBackendStatus = null;
            node._lastLoadedImageName = null;
            const state = getNormalizedLoaderState(node);
            Object.assign(state, {
                ingest_mode: "single",
                folder_path: "",
                recursive: false,
                chunk_size: 2,
                brush_mode: "paint",
                ...MUGSHOT_PERSISTENT_DEFAULTS
            });
            if (!skipRemoteDefaults) {
                try {
                    const res = await fetch("/ssg/telemetry/module_defaults?module=mug_shot");
                    if (res.ok) {
                        const data = await res.json();
                        const defs = (data && typeof data === "object" && !Array.isArray(data))
                            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                            : {};
                        for (const k of Object.keys(MUGSHOT_PERSISTENT_DEFAULTS)) {
                            if (defs[k] !== undefined && defs[k] !== null) {
                                state[k] = defs[k];
                            }
                        }
                    }
                } catch (_) {}
            }
            commitLoaderState(node, state, true);
            if (typeof updateNodeFaceCompositedPreview === "function") {
                updateNodeFaceCompositedPreview(node);
            }
            broadcastMugshotTelemetry(node);
            node.updateStatusBanner?.();
            node.setDirtyCanvas?.(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    };
    node._ssgMatrixReset = async () => {
        node._ssgHydratingDefaults = true;
        try {
            node._ssgPreviewToken = (node._ssgPreviewToken || 0) + 1;
            if (node._ssgCompositedImg) {
                try {
                    node._ssgCompositedImg.onload = null;
                    node._ssgCompositedImg.onerror = null;
                } catch (_) {}
                node._ssgCompositedImg = null;
            }
            if (Array.isArray(node.imgs)) {
                for (const im of node.imgs) {
                    try {
                        if (im) {
                            im.onload = null;
                            im.onerror = null;
                        }
                    } catch (_) {}
                }
            }
            node.imgs = null;
            node._cachedImageResolution = null;
            node._lastBackendStatus = null;
            if (typeof updateNodeFaceCompositedPreview === "function") {
                updateNodeFaceCompositedPreview(node);
            }
            broadcastMugshotTelemetry(node);
            node.updateStatusBanner?.();
            node.setDirtyCanvas?.(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    };
    if (!node._ssgMugshotSerializeHooked) {
        node._ssgMugshotSerializeHooked = true;
        const origOnSerialize = node.onSerialize;
        node.onSerialize = function (o) {
            if (origOnSerialize) origOnSerialize.apply(this, arguments);
            o.properties = o.properties || {};
            o.properties.bypassed = Boolean(this.properties?.bypassed);
        };
        const origOnConfigure = node.onConfigure;
        node.onConfigure = function () {
            this._ssgLoadedFromGraph = true;
            if (origOnConfigure) origOnConfigure.apply(this, arguments);
            const deckW = this.widgets?.find(w => w.name === "deck_config");
            if (this.properties?.bypassed === undefined && deckW && typeof deckW.value === "string") {
                try {
                    const parsed = JSON.parse(deckW.value);
                    if (parsed && typeof parsed.bypassed === "boolean") {
                        this.properties.bypassed = parsed.bypassed;
                    }
                } catch (_) {}
            }
            this.properties = this.properties || {};
            this.properties.bypassed = Boolean(this.properties.bypassed);
            if (typeof this.syncBusLaneToConfig === "function") this.syncBusLaneToConfig();
            if (!isCanvasHydrating(this) && typeof this.onEngineSync === "function") {
                this.onEngineSync();
            }
        };
    }
    node.syncBusLaneToConfig();
    node.syncModuleState = () => {
        const state = getNormalizedLoaderState(node);
        state.bypassed = Boolean(node.properties?.bypassed);
        const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
        if (cfgWidget) {
            cfgWidget.value = JSON.stringify(state);
        }
        if (imageWidget) {
            imageWidget.disabled = (state.ingest_mode === "folder");
        }
        if (state.ingest_mode === "folder") {
            node.imgs = null;
            node._ssgCompositedImg = null;
        }
        broadcastMugshotTelemetry(node);
        if (typeof node.updateStatusBanner === "function") {
            node.updateStatusBanner();
        }
        applyHardBypassVisualState(node);
        node.setDirtyCanvas(true, true);
    };
    node.onEngineSync = () => {
        node.syncBusLaneToConfig();
        node.syncModuleState();
    };
    const reorderWidgets = () => {
        if (!Array.isArray(node.widgets)) return;
        const sockW = node.widgets.find(w => w.name === "target_socket");
        const btnW = node.widgets.find(w => w.ssg_id === "ssg_mug_shot_launcher_btn");
        const bannerW = node.widgets.find(w => w.name === "ssg_mug_shot_status_banner");
        const coreSet = new Set([sockW, btnW, bannerW]);
        const visibleWidgets = [];
        const dataWidgets = [];
        node.widgets.forEach(w => {
            if (coreSet.has(w)) return;
            if (w.name === "deck_config" || w.name === "custom_mask_data") {
                dataWidgets.push(w);
            } else {
                visibleWidgets.push(w);
            }
        });
        node.widgets = [sockW, btnW, bannerW, ...visibleWidgets, ...dataWidgets].filter(Boolean);
    };
    if (!node._ssgMugshotConnHooked) {
        node._ssgMugshotConnHooked = true;
        const origConn = node.onConnectionsChange;
        node.onConnectionsChange = function () {
            if (origConn) origConn.apply(this, arguments);
            if (typeof this.updateStatusBanner === "function") this.updateStatusBanner();
            const isFlushing = Boolean(window.SSG_HydrationEngine?.getCanvasHydrationRecord?.(this)?.isFlushing);
            if (!isFlushing && !isCanvasHydrating(this) && typeof window.SSG_updateHUDState === "function") {
                window.SSG_updateHUDState(app);
            }
        };
    }
    reorderWidgets();
    node.onExecuted = function (message) {
        if (node.isBypassed()) {
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            return;
        }
        if (message?.images && message.images.length > 0) {
            const firstImg = message.images[0];
            const img = new Image();
            const subfolderParam = firstImg.subfolder ? `&subfolder=${encodeURIComponent(firstImg.subfolder)}` : "";
            img.src = `/view?filename=${encodeURIComponent(firstImg.filename)}${subfolderParam}&type=${firstImg.type || "input"}`;
            img.onload = () => {
                node.imgs = [img];
                node._cachedImageResolution = [img.naturalWidth, img.naturalHeight];
                updateNodeFaceCompositedPreview(node);
                broadcastMugshotTelemetry(node);
                if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                node.setDirtyCanvas(true, true);
            };
        }
    };
    updateNodeFaceCompositedPreview(node);
    if (!isCanvasHydrating(node)) {
        node.onEngineSync();
    }
}
app.registerExtension({
    name: "SSG.Mugshot.Deck",
    async nodeCreated(node) {
        if (node.type !== "SSGMugshot" && node.comfyClass !== "SSGMugshot") return;
        if (node._ssgLoadedFromGraph === undefined) node._ssgLoadedFromGraph = false;
        node._ssgUserEditedDefaults = false;
        configureImageLoaderChassis(node);
        hydrateMugshotModuleDefaults(node);
    },
    async loadedGraphNode(node) {
        if (node.type !== "SSGMugshot" && node.comfyClass !== "SSGMugshot") return;
        node._ssgLoadedFromGraph = true;
        configureImageLoaderChassis(node);
    }
});
