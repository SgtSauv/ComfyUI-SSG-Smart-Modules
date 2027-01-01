// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_spit_shine.js
// Status: Decoupled Standard Chassis Engine, 3-Column Studio Architecture (Preset Rail Left, Single-Scroll Controls Center, Studio Tower Right), A/B Wipe Viewport Top-Right, Super-Res Engine Dock Bottom-Right, Center Bay Stack Bank Cockpit [A-E], Right Rail Hardware Bypass, Bottom Status Telemetry DOM Widget (Classic & Nodes 2.0 Aligned)
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { SSGBusEngine, getSocketNodeForChannel, clearOwnedBusEntries, isEventForNodeCanvas, isCanvasHydrating, isRedundantFlushNetworkEvent } from "./ssg_bus.js";
import {
    AW_BLUE,
    AW_EMERALD,
    createStandardChassis,
    createStackBankCockpit,
    openNativeTreeExplorer,
    attachInlineNumericEditor,
    configureStandardChassis,
    suppressDomManifest,
    isNodeHardBypassed,
    clearHardBypassState,
    applyHardBypassVisualState,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";

const AW_CYAN = "#00E5FF";
const AW_AMBER = "#F59E0B";

function isNodeBypassed(node) {
    const state = getNormalizedSpitShineState(node);
    return Boolean(state.bypass) || isNodeHardBypassed(node);
}

function setNodeBypassed(node, val) {
    const boolVal = Boolean(val);
    const state = getNormalizedSpitShineState(node);
    state.bypass = boolVal;
    node.properties = node.properties || {};
    node.properties.bypass = boolVal;
    const w = node.widgets?.find(x => x.name === "bypass");
    if (w) {
        w.value = boolVal;
        if (typeof w.callback === "function") w.callback(boolVal);
    }
    if (!boolVal) {
        clearHardBypassState(node);
    }
    commitSpitShineState(node, state);
    if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
    if (typeof window.SSG_updateHUDState === "function") {
        window.SSG_updateHUDState(app);
    }
}

function ensureSpitShineSpecificStyles() {
    const styleId = "ssg-spit-shine-deck-styles";
    if (document.getElementById(styleId)) return;
    const style = document.createElement("style");
    style.id = styleId;
    style.textContent = `
        /* ── Lip Service Matching 3-Column Studio Grid ── */
        .ssg-spit-studio-stage {
            display: grid !important;
            grid-template-columns: 1fr 440px !important;
            gap: 14px !important;
            width: 100% !important;
            height: 100% !important;
            min-height: 0 !important;
            user-select: none !important;
            box-sizing: border-box !important;
            padding: 16px !important;
            overflow: hidden !important;
        }
        /* ── Center Column: Single-Scroll Stacked Cards ── */
        .ssg-spit-center-column {
            display: flex !important;
            flex-direction: column !important;
            gap: 12px !important;
            overflow-y: auto !important;
            min-height: 0 !important;
            padding-right: 6px !important;
        }
        .ssg-spit-center-column::-webkit-scrollbar {
            width: 5px !important;
        }
        .ssg-spit-center-column::-webkit-scrollbar-thumb {
            background: #1e293b !important;
            border-radius: 3px !important;
        }
        .ssg-spit-center-column::-webkit-scrollbar-thumb:hover {
            background: ${AW_BLUE} !important;
        }
        /* ── Left Rail: Preset Quick Chips Rack ── */
        .ssg-spit-preset-rail {
            display: flex !important;
            flex-direction: column !important;
            gap: 4px !important;
            overflow-y: visible !important;
            flex: 0 0 auto !important;
            min-height: 0 !important;
            padding-right: 4px !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-preset-rail::-webkit-scrollbar {
            width: 4px !important;
        }
        .ssg-spit-preset-rail::-webkit-scrollbar-thumb {
            background: #1e293b !important;
            border-radius: 2px !important;
        }
        .ssg-spit-preset-btn {
            background: rgba(18, 24, 32, 0.75) !important;
            border: 1px solid #1e293b !important;
            border-radius: 4px !important;
            color: #94a3b8 !important;
            font-family: monospace !important;
            font-size: 10.5px !important;
            font-weight: 600 !important;
            text-align: left !important;
            padding: 6px 10px !important;
            cursor: pointer !important;
            transition: all 0.12s ease !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
        }
        .ssg-spit-preset-btn:hover {
            color: #ffffff !important;
            background: rgba(0, 229, 255, 0.08) !important;
            border-color: rgba(0, 229, 255, 0.3) !important;
        }
        .ssg-spit-preset-btn.active {
            color: ${AW_CYAN} !important;
            background: rgba(0, 229, 255, 0.15) !important;
            border-color: ${AW_CYAN} !important;
            font-weight: 700 !important;
            box-shadow: inset 0 0 6px rgba(0, 229, 255, 0.2) !important;
        }
        /* ── Right Column: Studio Tower (C1 Top Viewer / C2 Bottom Engine) ── */
        .ssg-spit-right-tower {
            display: flex !important;
            flex-direction: column !important;
            gap: 12px !important;
            height: 100% !important;
            min-height: 0 !important;
            overflow-y: auto !important;
            overflow-x: hidden !important;
        }
        .ssg-spit-right-tower::-webkit-scrollbar,
        .ssg-spit-dock-engine::-webkit-scrollbar {
            width: 5px !important;
        }
        .ssg-spit-right-tower::-webkit-scrollbar-thumb,
        .ssg-spit-dock-engine::-webkit-scrollbar-thumb {
            background: #1e293b !important;
            border-radius: 3px !important;
        }
        /* Top C1: Square Viewport Card */
        .ssg-spit-viewport-card {
            position: relative !important;
            width: 100% !important;
            height: 440px !important;
            min-height: 380px !important;
            background: #05070a !important;
            border: 1px solid #1e293b !important;
            border-radius: 6px !important;
            overflow: hidden !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.8) !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            cursor: zoom-in !important;
            flex-shrink: 0 !important;
        }
        .ssg-spit-viewport-card.is-zoomed {
            cursor: zoom-out !important;
        }
        /* Bottom C2: Engine Dock */
        .ssg-spit-dock-engine {
            background: #0d1117 !important;
            border: 1px solid #1e242c !important;
            border-radius: 6px !important;
            padding: 10px 12px !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 6px !important;
            flex: 1 1 auto !important;
            min-height: 0 !important;
            overflow-y: auto !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-dock-title {
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            color: ${AW_BLUE} !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            border-bottom: 1px solid #1e2530 !important;
            padding-bottom: 4px !important;
            margin-bottom: 2px !important;
            user-select: none !important;
        }
        .ssg-spit-dock-row {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            min-height: 24px !important;
            gap: 10px !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-dock-row label {
            font-size: 10px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
            width: 70px !important;
            min-width: 70px !important;
            flex-shrink: 0 !important;
        }
        .ssg-spit-dock-row .ssg-deck-chip-group {
            flex: 1 !important;
            display: flex !important;
            align-items: center !important;
            gap: 4px !important;
            justify-content: flex-start !important;
        }
        .ssg-spit-dock-row .ssg-deck-input-text {
            flex: 1 !important;
            padding: 3px 6px !important;
            font-size: 10px !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-creator-note-box {
            background: #090c10 !important;
            border: 1px solid #1a2332 !important;
            border-radius: 4px !important;
            padding: 8px 10px !important;
            font-size: 10px !important;
            color: #94a3b8 !important;
            line-height: 1.45 !important;
            margin-top: 6px !important;
            flex-shrink: 0 !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-creator-note-header {
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            color: ${AW_BLUE} !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            margin-bottom: 4px !important;
            display: flex !important;
            align-items: center !important;
            gap: 5px !important;
        }
        .ssg-spit-creator-note-sign {
            color: ${AW_BLUE} !important;
            font-weight: 700 !important;
            font-style: normal !important;
            display: block !important;
            margin-top: 5px !important;
            text-align: right !important;
            font-family: monospace !important;
            font-size: 10px !important;
        }
        /* ── Ergonomic Darkroom Rows ── */
        .ssg-spit-tight-row {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 10px !important;
            min-height: 28px !important;
            box-sizing: border-box !important;
        }
        .ssg-spit-tight-row label {
            font-size: 10px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
            flex: 1 !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
        }
        .ssg-spit-tight-control-wrap {
            display: inline-flex !important;
            align-items: center !important;
            gap: 8px !important;
            flex-shrink: 0 !important;
        }
        .ssg-spit-tight-control-wrap input[type="range"] {
            accent-color: ${AW_BLUE} !important;
            width: 155px !important;
            flex-shrink: 0 !important;
            height: 15px !important;
        }
        .ssg-spit-tight-val {
            font-family: monospace !important;
            font-size: 11px !important;
            color: ${AW_BLUE} !important;
            width: 44px !important;
            min-width: 44px !important;
            text-align: right !important;
            cursor: pointer !important;
            user-select: none !important;
            flex-shrink: 0 !important;
        }
        /* ── Wipe Canvas Overlays ── */
        .ssg-spit-canvas-layer {
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            width: 100% !important;
            height: 100% !important;
            object-fit: contain !important;
            pointer-events: none !important;
            transition: transform 0.15s ease-out !important;
        }
        .ssg-spit-after-wrap {
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            height: 100% !important;
            overflow: hidden !important;
            pointer-events: none !important;
            z-index: 2 !important;
        }
        .ssg-spit-after-canvas {
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            height: 100% !important;
            object-fit: contain !important;
            pointer-events: none !important;
            transition: transform 0.15s ease-out !important;
        }
        .ssg-spit-wipe-divider {
            position: absolute !important;
            top: 0 !important;
            bottom: 0 !important;
            width: 4px !important;
            background: ${AW_BLUE} !important;
            box-shadow: 0 0 10px ${AW_BLUE} !important;
            z-index: 10 !important;
            cursor: ew-resize !important;
            touch-action: none !important;
        }
        .ssg-spit-wipe-knob {
            position: absolute !important;
            top: 50% !important;
            left: 50% !important;
            transform: translate(-50%, -50%) !important;
            width: 22px !important;
            height: 22px !important;
            border-radius: 50% !important;
            background: #0b0d10 !important;
            border: 2px solid ${AW_BLUE} !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            color: ${AW_BLUE} !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.5) !important;
            pointer-events: none !important;
        }
        .ssg-stage-indicator-raw {
            position: absolute !important;
            top: 8px !important;
            right: 8px !important;
            background: rgba(11, 13, 16, 0.85) !important;
            border: 1px solid rgba(0, 229, 255, 0.4) !important;
            color: ${AW_BLUE} !important;
            padding: 2px 7px !important;
            border-radius: 3px !important;
            font-family: monospace !important;
            font-size: 9px !important;
            font-weight: 700 !important;
            letter-spacing: 0.05em !important;
            pointer-events: none !important;
            z-index: 15 !important;
        }
        .ssg-stage-indicator-graded {
            position: absolute !important;
            top: 8px !important;
            left: 8px !important;
            background: rgba(11, 13, 16, 0.85) !important;
            border: 1px solid rgba(0, 255, 102, 0.4) !important;
            color: ${AW_EMERALD} !important;
            padding: 2px 7px !important;
            border-radius: 3px !important;
            font-family: monospace !important;
            font-size: 9px !important;
            font-weight: 700 !important;
            letter-spacing: 0.05em !important;
            pointer-events: none !important;
            z-index: 15 !important;
        }
        .ssg-title-bypass-btn {
            font-family: monospace !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            padding: 4px 10px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: all 0.15s ease !important;
            user-select: none !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 5px !important;
        }
        .ssg-title-bypass-btn.active {
            background: rgba(0, 255, 102, 0.12) !important;
            border: 1px solid ${AW_EMERALD} !important;
            color: ${AW_EMERALD} !important;
        }
        .ssg-title-bypass-btn.bypassed {
            background: rgba(245, 158, 11, 0.15) !important;
            border: 1px solid ${AW_AMBER} !important;
            color: ${AW_AMBER} !important;
        }
        .ssg-pane-reset-btn {
            background: rgba(255, 255, 255, 0.04) !important;
            border: 1px solid #242c37 !important;
            color: #94a3b8 !important;
            font-size: 9px !important;
            font-weight: 600 !important;
            padding: 1px 6px !important;
            border-radius: 3px !important;
            cursor: pointer !important;
            transition: all 0.12s ease !important;
        }
        .ssg-pane-reset-btn:hover {
            color: #ff4466 !important;
            border-color: rgba(255, 68, 102, 0.4) !important;
            background: rgba(255, 68, 102, 0.1) !important;
        }
    `;
    document.head.appendChild(style);
}

const SPIT_SHINE_CORE_DEFAULTS = {
    bypass: false,
    exposure: 0.0,
    brightness: 0.0,
    contrast: 1.0,
    highlights: 0.0,
    shadows: 0.0,
    whites: 0.0,
    blacks: 0.0,
    color_temperature: 0.0,
    color_tint: 0.0,
    hue: 0.0,
    saturation: 1.0,
    vibrance: 0.0,
    color_anchor_strength: 0.75,
    lut_name: "None",
    lut_intensity: 0.0,
    sharpness: 0.0,
    micro_clarity: 0.0,
    vignette: 0.0,
    halation_amount: 0.20,
    halation_threshold: 0.85,
    grain_amount: 0.15,
    grain_size: "35mm",
    letterbox_aspect: "None",
    tile_size: 512,
    tile_overlap: 64,
    auto_select_upscaler: false
};

const MASTER_PHOTO_PRESETS = [
    {
        id: "normal",
        name: "Normal / Neutral",
        icon: "⚖",
        patch: {
            exposure: 0.0, brightness: 0.0, contrast: 1.0, highlights: 0.0, shadows: 0.0, whites: 0.0, blacks: 0.0,
            saturation: 1.0, vibrance: 0.0, hue: 0.0, color_temperature: 0.0, color_tint: 0.0,
            sharpness: 0.0, micro_clarity: 0.0, vignette: 0.0, halation_amount: 0.20, halation_threshold: 0.85,
            grain_amount: 0.15, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "commercial_clean",
        name: "True Color Clean",
        icon: "💎",
        patch: {
            exposure: 0.05, brightness: 0.02, contrast: 1.08, highlights: 0.05, shadows: 0.05, whites: 0.05, blacks: -0.05,
            saturation: 1.05, vibrance: 0.15, hue: 0.0, color_temperature: 2.0, color_tint: -2.0,
            sharpness: 0.25, micro_clarity: 0.15, vignette: 0.05, halation_amount: 0.05, halation_threshold: 0.92,
            grain_amount: 0.05, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "monochrome",
        name: "B&W Fine Art",
        icon: "🏁",
        patch: {
            exposure: 0.0, brightness: 0.0, contrast: 1.25, highlights: 0.10, shadows: -0.15, whites: 0.05, blacks: -0.10,
            saturation: 0.0, vibrance: -1.0, hue: 0.0, color_temperature: 0.0, color_tint: 0.0,
            color_anchor_strength: 0.0,
            sharpness: 0.30, micro_clarity: 0.25, vignette: 0.15, halation_amount: 0.0, halation_threshold: 0.90,
            grain_amount: 0.20, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "low_key",
        name: "Noir Low-Key",
        icon: "🌑",
        patch: {
            exposure: -0.60, brightness: -0.10, contrast: 1.40, highlights: -0.10, shadows: -0.30, whites: 0.0, blacks: -0.25,
            saturation: 0.65, vibrance: -0.20, hue: 0.0, color_temperature: -18.0, color_tint: 12.0,
            sharpness: 0.35, micro_clarity: 0.30, vignette: 0.45, halation_amount: 0.10, halation_threshold: 0.88,
            grain_amount: 0.25, grain_size: "16mm", letterbox_aspect: "None"
        }
    },
    {
        id: "high_key",
        name: "High Key Soft",
        icon: "🕊",
        patch: {
            exposure: 0.55, brightness: 0.12, contrast: 0.88, highlights: 0.20, shadows: 0.25, whites: 0.20, blacks: 0.10,
            saturation: 1.10, vibrance: 0.20, hue: 0.0, color_temperature: 6.0, color_tint: -4.0,
            sharpness: 0.05, micro_clarity: -0.15, vignette: 0.0, halation_amount: 0.35, halation_threshold: 0.75,
            grain_amount: 0.08, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "portra_nostalgia",
        name: "Portra 400 Soft",
        icon: "🎞",
        patch: {
            exposure: 0.08, brightness: 0.04, contrast: 0.95, highlights: -0.10, shadows: 0.14, whites: -0.06, blacks: 0.08,
            saturation: 0.92, vibrance: 0.12, hue: 0.0, color_temperature: 16.0, color_tint: 6.0,
            sharpness: 0.15, micro_clarity: 0.05, vignette: 0.12, halation_amount: 0.25, halation_threshold: 0.80,
            grain_amount: 0.18, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "golden_hour",
        name: "Golden Hour Boho",
        icon: "🌅",
        patch: {
            exposure: 0.12, brightness: 0.02, contrast: 1.10, highlights: 0.15, shadows: 0.08, whites: 0.05, blacks: -0.04,
            saturation: 1.15, vibrance: 0.25, hue: 0.0, color_temperature: 38.0, color_tint: 10.0,
            sharpness: 0.20, micro_clarity: 0.10, vignette: 0.18, halation_amount: 0.30, halation_threshold: 0.78,
            grain_amount: 0.12, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "cool_editorial",
        name: "Cool Editorial",
        icon: "❄",
        patch: {
            exposure: 0.10, brightness: 0.0, contrast: 1.20, highlights: 0.12, shadows: -0.08, whites: 0.08, blacks: -0.05,
            saturation: 1.05, vibrance: 0.18, hue: 0.0, color_temperature: -26.0, color_tint: -6.0,
            sharpness: 0.30, micro_clarity: 0.25, vignette: 0.10, halation_amount: 0.10, halation_threshold: 0.90,
            grain_amount: 0.10, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "matte_film",
        name: "Matte Faded Film",
        icon: "📼",
        patch: {
            exposure: -0.05, brightness: 0.03, contrast: 0.90, highlights: -0.18, shadows: 0.22, whites: -0.15, blacks: 0.24,
            saturation: 0.82, vibrance: -0.12, hue: 0.0, color_temperature: 14.0, color_tint: 4.0,
            sharpness: 0.10, micro_clarity: 0.0, vignette: 0.20, halation_amount: 0.22, halation_threshold: 0.82,
            grain_amount: 0.22, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "bleach_bypass",
        name: "Bleach Bypass",
        icon: "⚡",
        patch: {
            exposure: 0.15, brightness: 0.0, contrast: 1.45, highlights: 0.25, shadows: -0.20, whites: 0.15, blacks: -0.15,
            saturation: 0.40, vibrance: -0.60, hue: 0.0, color_temperature: -15.0, color_tint: 5.0,
            sharpness: 0.40, micro_clarity: 0.35, vignette: 0.30, halation_amount: 0.05, halation_threshold: 0.92,
            grain_amount: 0.24, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "teal_orange",
        name: "Cinematic Teal/Orange",
        icon: "🎬",
        patch: {
            exposure: 0.05, brightness: 0.0, contrast: 1.28, highlights: 0.12, shadows: -0.16, whites: 0.08, blacks: -0.12,
            saturation: 1.20, vibrance: 0.30, hue: 4.0, color_temperature: -18.0, color_tint: 14.0,
            sharpness: 0.28, micro_clarity: 0.22, vignette: 0.24, halation_amount: 0.20, halation_threshold: 0.84,
            grain_amount: 0.14, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "moody_pacific",
        name: "Moody Earth / Forest",
        icon: "🌲",
        patch: {
            exposure: -0.15, brightness: -0.04, contrast: 1.15, highlights: -0.20, shadows: 0.08, whites: -0.12, blacks: -0.06,
            saturation: 0.88, vibrance: 0.10, hue: -6.0, color_temperature: -10.0, color_tint: -12.0,
            sharpness: 0.22, micro_clarity: 0.18, vignette: 0.28, halation_amount: 0.12, halation_threshold: 0.86,
            grain_amount: 0.16, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "vintage_kodachrome",
        name: "Retro Kodachrome",
        icon: "📸",
        patch: {
            exposure: 0.10, brightness: 0.0, contrast: 1.30, highlights: 0.14, shadows: -0.12, whites: 0.10, blacks: -0.08,
            saturation: 1.25, vibrance: 0.35, hue: 2.0, color_temperature: 24.0, color_tint: 12.0,
            sharpness: 0.25, micro_clarity: 0.15, vignette: 0.22, halation_amount: 0.35, halation_threshold: 0.78,
            grain_amount: 0.22, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "fuji_pastel",
        name: "Fuji Astia Pastel",
        icon: "🌸",
        patch: {
            exposure: 0.18, brightness: 0.05, contrast: 0.92, highlights: 0.08, shadows: 0.12, whites: 0.04, blacks: 0.06,
            saturation: 0.95, vibrance: 0.18, hue: -2.0, color_temperature: 8.0, color_tint: -6.0,
            sharpness: 0.12, micro_clarity: -0.08, vignette: 0.06, halation_amount: 0.26, halation_threshold: 0.80,
            grain_amount: 0.10, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "cross_process",
        name: "Cross-Processed",
        icon: "🧪",
        patch: {
            exposure: 0.10, brightness: 0.0, contrast: 1.35, highlights: 0.22, shadows: -0.18, whites: 0.15, blacks: -0.14,
            saturation: 1.30, vibrance: 0.40, hue: 15.0, color_temperature: -20.0, color_tint: 30.0,
            sharpness: 0.30, micro_clarity: 0.28, vignette: 0.32, halation_amount: 0.15, halation_threshold: 0.85,
            grain_amount: 0.20, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "sun_drenched",
        name: "Sun-Drenched Riviera",
        icon: "☀️",
        patch: {
            exposure: 0.25, brightness: 0.06, contrast: 1.05, highlights: 0.22, shadows: 0.08, whites: 0.16, blacks: 0.0,
            saturation: 1.18, vibrance: 0.28, hue: -1.0, color_temperature: 32.0, color_tint: 6.0,
            sharpness: 0.18, micro_clarity: 0.08, vignette: 0.14, halation_amount: 0.40, halation_threshold: 0.74,
            grain_amount: 0.10, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "cyber_neon",
        name: "Cyber Neon Night",
        icon: "🏙",
        patch: {
            exposure: -0.20, brightness: -0.05, contrast: 1.38, highlights: 0.20, shadows: -0.25, whites: 0.10, blacks: -0.20,
            saturation: 1.35, vibrance: 0.50, hue: -12.0, color_temperature: -40.0, color_tint: 35.0,
            sharpness: 0.35, micro_clarity: 0.30, vignette: 0.38, halation_amount: 0.35, halation_threshold: 0.76,
            grain_amount: 0.15, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "sepia",
        name: "Archival Sepia",
        icon: "📜",
        patch: {
            exposure: -0.10, brightness: 0.0, contrast: 1.10, highlights: -0.05, shadows: 0.10, whites: 0.0, blacks: 0.05,
            saturation: 0.35, vibrance: -0.50, hue: 0.0, color_temperature: 45.0, color_tint: 10.0,
            color_anchor_strength: 0.0,
            sharpness: 0.10, micro_clarity: 0.10, vignette: 0.25, halation_amount: 0.12, halation_threshold: 0.86,
            grain_amount: 0.20, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "vibrant_pop",
        name: "Vibrant Pop",
        icon: "💥",
        patch: {
            exposure: 0.06, brightness: 0.0, contrast: 1.24, highlights: 0.08, shadows: -0.06, whites: 0.06, blacks: -0.08,
            saturation: 1.38, vibrance: 0.48, hue: 0.0, color_temperature: 6.0, color_tint: 0.0,
            sharpness: 0.25, micro_clarity: 0.20, vignette: 0.15, halation_amount: 0.15, halation_threshold: 0.88,
            grain_amount: 0.08, grain_size: "35mm", letterbox_aspect: "None"
        }
    },
    {
        id: "anamorphic_cinema",
        name: "Anamorphic Scope",
        icon: "📽",
        patch: {
            exposure: 0.0, brightness: 0.0, contrast: 1.22, highlights: 0.12, shadows: -0.14, whites: 0.08, blacks: -0.10,
            saturation: 1.12, vibrance: 0.20, hue: 0.0, color_temperature: -14.0, color_tint: 8.0,
            sharpness: 0.24, micro_clarity: 0.18, vignette: 0.28, halation_amount: 0.30, halation_threshold: 0.80,
            grain_amount: 0.16, grain_size: "35mm", letterbox_aspect: "2.39:1"
        }
    }
];

function getEmptyBankPayload(slotKey) {
    return {
        name: `Spit Shine ${slotKey}`,
        ...SPIT_SHINE_CORE_DEFAULTS
    };
}

function getNormalizedSpitShineState(node) {
    const rawCfgWidget = node.widgets?.find(w => w.name === "deck_config");
    let state = {
        active_slot: "A",
        active_chip: node._lastActiveChip || "normal",
        split_ratio: 0.5,
        slots: {
            A: getEmptyBankPayload("A"),
            B: getEmptyBankPayload("B"),
            C: getEmptyBankPayload("C"),
            D: getEmptyBankPayload("D"),
            E: getEmptyBankPayload("E")
        },
        ...SPIT_SHINE_CORE_DEFAULTS
    };
    if (rawCfgWidget?.value) {
        try {
            const parsed = JSON.parse(rawCfgWidget.value);
            if (typeof parsed === "object" && parsed !== null) {
                state = Object.assign(state, parsed);
                if (parsed.active_chip !== undefined) {
                    node._lastActiveChip = parsed.active_chip;
                }
            }
        } catch (e) {
            console.warn("[SSG Spit Shine] Error parsing deck_config JSON:", e);
        }
    }
    if (node._lastActiveChip !== undefined) {
        state.active_chip = node._lastActiveChip;
    }
    if (!state.slots || typeof state.slots !== "object") {
        state.slots = {
            A: getEmptyBankPayload("A"),
            B: getEmptyBankPayload("B"),
            C: getEmptyBankPayload("C"),
            D: getEmptyBankPayload("D"),
            E: getEmptyBankPayload("E")
        };
    } else {
        ["A", "B", "C", "D", "E"].forEach(k => {
            if (!state.slots[k]) state.slots[k] = getEmptyBankPayload(k);
        });
    }
    state.active_slot = state.active_slot || "A";
    if (node.properties?.bypass !== undefined) {
        state.bypass = Boolean(node.properties.bypass);
    }
    return state;
}

function captureCurrentToActiveSlot(state) {
    const activeKey = state.active_slot || "A";
    const payload = { 
        name: `Spit Shine ${activeKey}`,
        active_chip: state.active_chip !== undefined ? state.active_chip : "normal"
    };
    Object.keys(SPIT_SHINE_CORE_DEFAULTS).forEach(k => {
        payload[k] = state[k];
    });
    state.slots[activeKey] = payload;
}

function applySlotToState(state, slotKey) {
    const slot = state.slots?.[slotKey];
    state.active_slot = slotKey;
    if (slot) {
        if (slot.active_chip !== undefined) {
            state.active_chip = slot.active_chip;
        }
        Object.keys(SPIT_SHINE_CORE_DEFAULTS).forEach(k => {
            if (slot[k] !== undefined && k !== "bypass") {
                state[k] = slot[k];
            }
        });
    }
}

function broadcastSpitShineTelemetry(node) {
    if (!node) return;
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const isUnbound = !targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound";
    const socketNode = isUnbound ? null : getSocketNodeForChannel(targetSocket);
    const isDormant = isUnbound || !socketNode || Boolean(socketNode._isDormant) || socketNode.properties?.bus_lane === 0 || socketNode.properties?.bus_role === "PARKED";
    const lane = isDormant ? 0 : (socketNode.properties?.bus_lane ?? 1);
    if (lane === 0) {
        clearOwnedBusEntries(node, null);
        return;
    }
    clearOwnedBusEntries(node, lane);
    const state = getNormalizedSpitShineState(node);
    const isBypassed = isNodeBypassed(node);
    const getWVal = (name, fallback) => {
        const w = node.widgets?.find(x => x.name === name);
        return w?.value !== undefined ? w.value : fallback;
    };
    window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
    window.SSG_BUS.channels[lane] = window.SSG_BUS.channels[lane] || {};
    window.SSG_BUS.channels[lane].detailers = window.SSG_BUS.channels[lane].detailers || {};
    const activeChipId = state.active_chip || "";
    const matchedPreset = activeChipId ? MASTER_PHOTO_PRESETS.find(p => p.id === activeChipId) : null;
    const presetLabel = matchedPreset ? matchedPreset.name : (activeChipId ? "Custom / Manual" : "None");

    window.SSG_BUS.channels[lane].detailers.spit_shine = {
        node_id: node.id,
        enabled: !isBypassed,
        preset_id: activeChipId,
        preset_name: presetLabel,
        finishing_stage: getWVal("finishing_stage", "FINISH"),
        target_scale: getWVal("target_scale", "2K"),
        upscaler_model: getWVal("upscale_model_name", "None"),
        auto_select_upscaler: Boolean(state.auto_select_upscaler),
        blend: getWVal("blend", 1.0),
        lut_name: state.lut_name || "None",
        lut_intensity: state.lut_intensity || 0.0,
        grain_amount: state.grain_amount || 0.0,
        grain_size: state.grain_size || "35mm",
        halation_amount: state.halation_amount || 0.0,
        vignette: state.vignette || 0.0,
        timestamp: Date.now()
    };
    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
        detail: { lane: lane, source: "spit_shine", enabled: !isBypassed }
    }));
}

function commitSpitShineState(node, state) {
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    const lane = (socketNode?.properties?.bus_lane !== undefined)
        ? socketNode.properties.bus_lane
        : (state.bus_lane ?? 1);
    state.bus_lane = lane;
    state.active_bank = state.active_slot;
    state.loaded_banks = state.slots;
    if (state.active_chip !== undefined) {
        node._lastActiveChip = state.active_chip || "";
    }

    const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
    if (cfgWidget) {
        cfgWidget.value = JSON.stringify(state);
        if (typeof cfgWidget.callback === "function") {
            cfgWidget.callback(cfgWidget.value, app.canvas, node);
        }
    }
    broadcastSpitShineTelemetry(node);
    if (typeof node.updateTelemetryWidget === "function") {
        node.updateTelemetryWidget();
    }
    if (node.graph) node.graph.setDirtyCanvas(true, true);
    if (window.SSG_updateHUDState) {
        window.SSG_updateHUDState(app);
    }
}

const SPIT_SHINE_PERSISTENT_DEFAULTS = {
    lut_name: "None",
    target_scale: "2K",
    finishing_stage: "FINISH",
    tile_size: 512,
    tile_overlap: 64,
    auto_select_upscaler: false
};

function saveSpitShineModuleDefaults(node, stateOverride = null, immediate = false) {
    if (!node || node._ssgHydratingDefaults) return;
    clearTimeout(node._saveSpitDefTimer);
    const runSave = () => {
        const state = stateOverride || getNormalizedSpitShineState(node);
        const getW = (name, fallback) => {
            const w = node.widgets?.find(x => x.name === name);
            return w && w.value !== undefined ? w.value : fallback;
        };
        const payload = {
            upscale_model_name: String(getW("upscale_model_name", "")),
            auto_select_upscaler: Boolean(state.auto_select_upscaler),
            lut_name: String(state.lut_name || getW("lut_name", "None") || "None"),
            target_scale: String(getW("target_scale", SPIT_SHINE_PERSISTENT_DEFAULTS.target_scale)),
            finishing_stage: String(getW("finishing_stage", SPIT_SHINE_PERSISTENT_DEFAULTS.finishing_stage)),
            tile_size: Number(state.tile_size ?? SPIT_SHINE_PERSISTENT_DEFAULTS.tile_size),
            tile_overlap: Number(state.tile_overlap ?? SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap)
        };
        fetch("/ssg/telemetry/module_defaults/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ module: "spit_shine", defaults: payload })
        }).catch(() => {});
    };
    if (immediate) {
        runSave();
    } else {
        node._saveSpitDefTimer = setTimeout(runSave, 150);
    }
}

async function hydrateSpitShineModuleDefaults(node) {
    if (!node || node._ssgLoadedFromGraph || node._ssgUserEditedDefaults) return;
    try {
        const res = await fetch("/ssg/telemetry/module_defaults?module=spit_shine");
        if (!res.ok) return;
        const data = await res.json();
        const defs = (data && typeof data === "object" && !Array.isArray(data))
            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
            : {};
        if (!defs || Object.keys(defs).length === 0) return;
        if (node._ssgLoadedFromGraph || node._ssgUserEditedDefaults) return;

        node._ssgHydratingDefaults = true;
        try {
            const setW = (name, val) => {
                const w = node.widgets?.find(x => x.name === name);
                if (!w || val === undefined || val === null || val === "") return;
                const vals = w.options?.values;
                if (Array.isArray(vals) && vals.length > 0 && !vals.includes(val)) return;
                w.value = val;
            };
            if (defs.upscale_model_name) setW("upscale_model_name", defs.upscale_model_name);
            if (defs.target_scale) setW("target_scale", defs.target_scale);
            if (defs.finishing_stage) setW("finishing_stage", defs.finishing_stage);
            if (defs.lut_name) setW("lut_name", defs.lut_name);

            const state = getNormalizedSpitShineState(node);
            let stateChanged = false;
            if (defs.lut_name !== undefined && defs.lut_name !== null) {
                state.lut_name = String(defs.lut_name);
                stateChanged = true;
            }
            if (defs.tile_size !== undefined && defs.tile_size !== null) {
                state.tile_size = Number(defs.tile_size);
                stateChanged = true;
            }
            if (defs.tile_overlap !== undefined && defs.tile_overlap !== null) {
                state.tile_overlap = Number(defs.tile_overlap);
                stateChanged = true;
            }
            if (defs.auto_select_upscaler !== undefined && defs.auto_select_upscaler !== null) {
                state.auto_select_upscaler = Boolean(defs.auto_select_upscaler);
                stateChanged = true;
            }
            if (stateChanged) {
                captureCurrentToActiveSlot(state);
                commitSpitShineState(node, state);
            } else {
                broadcastSpitShineTelemetry(node);
                if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
                if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
            }
        } finally {
            node._ssgHydratingDefaults = false;
        }
    } catch (_) {}
}

function openSpitShineModal(node) {
    ensureSpitShineSpecificStyles();
    const state = getNormalizedSpitShineState(node);
    captureCurrentToActiveSlot(state);
    const targetSocket = node.properties?.target_socket ||
        node.widgets?.find(w => w.name === "target_socket")?.value || "Unbound";
    const socketNode = getSocketNodeForChannel(targetSocket);
    let currentLane = (socketNode?.properties?.bus_lane !== undefined) ? socketNode.properties.bus_lane : 1;
    const highwaySignal = SSGBusEngine.getHighwaySignal(node, currentLane);
    let modelFamily = (highwaySignal.banner_text || "SDXL").split("|")[0].trim();
    modelFamily = modelFamily.replace(/\.(safetensors|ckpt|pt|bin)$/i, "").replace(/[\[\]]/g, "").trim().toUpperCase();

    let grainCanvas = null;
    let grainCtx = null;
    let grainImgData = null;
    let grainDim = 0;
    let resetSpitShineDefaultsUI = null;

    const chassis = createStandardChassis({
        moduleName: "SSG SPIT SHINE",
        manualId: "spit_shine",
        manualTitle: "Spit Shine",
        busLane: currentLane,
        modelFamily: modelFamily,
        showNav: true,
        hostNode: node,
        onClose: () => {
            window.removeEventListener("resize", syncCanvasLayout);
            node._ssgSyncSpitShineModal = null;
            grainCanvas = null;
            grainCtx = null;
            grainImgData = null;
            grainDim = 0;
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
        },
        onReset: async () => {
            if (typeof node._ssgFactoryReset === "function") {
                await node._ssgFactoryReset({ preserveBypass: true });
                Object.assign(state, getNormalizedSpitShineState(node));
                updatePresetRailVisuals();
                renderUnifiedCenterStage();
                renderGradedCanvas();
                return;
            }
            node._ssgHydratingDefaults = true;
            try {
                const preservedBypass = state.bypass;
                Object.assign(state, SPIT_SHINE_CORE_DEFAULTS);
                state.bypass = preservedBypass;
                state.active_chip = "normal";
                state.color_anchor_override = false;
                try {
                    const res = await fetch("/ssg/telemetry/module_defaults?module=spit_shine");
                    if (res.ok) {
                        const data = await res.json();
                        const defs = (data && typeof data === "object" && !Array.isArray(data))
                            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                            : {};
                        const setW = (name, val) => {
                            const w = node.widgets?.find(x => x.name === name);
                            if (!w || val === undefined || val === null || val === "") return;
                            const vals = w.options?.values;
                            if (Array.isArray(vals) && vals.length > 0 && !vals.includes(val)) return;
                            w.value = val;
                        };
                        if (defs.upscale_model_name) setW("upscale_model_name", defs.upscale_model_name);
                        if (defs.target_scale) setW("target_scale", defs.target_scale);
                        if (defs.finishing_stage) setW("finishing_stage", defs.finishing_stage);
                        if (defs.lut_name !== undefined && defs.lut_name !== null) {
                            setW("lut_name", defs.lut_name);
                            state.lut_name = String(defs.lut_name);
                        }
                        if (defs.tile_size !== undefined && defs.tile_size !== null) {
                            state.tile_size = Number(defs.tile_size);
                        }
                        if (defs.tile_overlap !== undefined && defs.tile_overlap !== null) {
                            state.tile_overlap = Number(defs.tile_overlap);
                        }
                        if (defs.auto_select_upscaler !== undefined && defs.auto_select_upscaler !== null) {
                            state.auto_select_upscaler = Boolean(defs.auto_select_upscaler);
                        }
                    }
                } catch (_) {}
                captureCurrentToActiveSlot(state);
                commitSpitShineState(node, state);
                updatePresetRailVisuals();
                renderUnifiedCenterStage();
                renderGradedCanvas();
            } finally {
                node._ssgHydratingDefaults = false;
            }
        },
        onMatrixReset: async () => {
            try {
                await fetch("/ssg/telemetry/module_defaults/clear", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ module: "spit_shine" })
                });
            } catch (_) {}
            node._ssgHydratingDefaults = true;
            try {
                if (typeof resetSpitShineDefaultsUI === "function") {
                    resetSpitShineDefaultsUI();
                } else {
                    const targetScaleW = node.widgets?.find(w => w.name === "target_scale");
                    const finishingStageW = node.widgets?.find(w => w.name === "finishing_stage");
                    const lutW = node.widgets?.find(w => w.name === "lut_name");
                    if (targetScaleW) targetScaleW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.target_scale;
                    if (finishingStageW) finishingStageW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.finishing_stage;
                    if (lutW) lutW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name;
                    state.lut_name = SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name;
                    state.tile_size = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_size;
                    state.tile_overlap = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap;
                    captureCurrentToActiveSlot(state);
                    commitSpitShineState(node, state);
                    renderUnifiedCenterStage();
                    renderGradedCanvas();
                }
            } finally {
                node._ssgHydratingDefaults = false;
            }
        },
        matrixResetDescription: "This will clear saved Spit Shine persistent defaults in user/ssg_suite/telemetry/module_defaults.json (upscaler model, LUT, target scale, finishing stage, tile size, and tile overlap) and restore baseline defaults.\n\nYour standard modal reset (↺ RESET) remains separate on the right side of the header."
    });

    const { centerBay, rightRail, busBtn, archBadge, mainStage, navRail } = chassis;

    // busBtn lane cycling & archBadge sync are handled by createStandardChassis

    // ── CENTER BAY: Universal Stack Bank Cockpit (A-E Stacks) ──
    const bankCockpit = createStackBankCockpit({
        moduleType: "spit_shine",
        state: state,
        onSlotSwitch: (slotKey) => {
            captureCurrentToActiveSlot(state);
            applySlotToState(state, slotKey);
            commitSpitShineState(node, state);
            updatePresetRailVisuals();
            renderUnifiedCenterStage();
            renderGradedCanvas();
        },
        onStateChange: (slotKey, action) => {
            if (action === "load" || action === "empty") {
                applySlotToState(state, slotKey);
            }
            commitSpitShineState(node, state);
            updatePresetRailVisuals();
            renderUnifiedCenterStage();
            renderGradedCanvas();
        },
        checkSlotHasData: (slot) => {
            if (!slot) return false;
            return Object.keys(SPIT_SHINE_CORE_DEFAULTS).some(k => k !== "bypass" && slot[k] !== undefined && slot[k] !== SPIT_SHINE_CORE_DEFAULTS[k]);
        },
        getEmptySlotPayload: (slotKey) => getEmptyBankPayload(slotKey),
        getTargetArch: () => modelFamily
    });
    centerBay.appendChild(bankCockpit.element);

    // ── RIGHT RAIL: Inward-Stacking Bypass Toggle ──
    const bypassBtn = document.createElement("button");
    function updateBypassBtnUI() {
        const isBypassed = isNodeBypassed(node);
        bypassBtn.className = `ssg-title-bypass-btn ${isBypassed ? "bypassed" : "active"}`;
        bypassBtn.innerHTML = isBypassed ? `<span>⚠</span><span>BYPASS</span>` : `<span>⚡</span><span>ACTIVE</span>`;
        bypassBtn.title = isBypassed ? "Spit Shine Bypassed. Image passes straight through un-graded. Click to activate." : "Spit Shine Active. Grading and super-res active. Click to bypass.";
    }
    bypassBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const nextState = !isNodeBypassed(node);
        setNodeBypassed(node, nextState);
        updateBypassBtnUI();
    });
    updateBypassBtnUI();
    rightRail.appendChild(bypassBtn);

    // ----------------------------------------------------------------------
    // 3-COLUMN STUDIO STAGE (SLOT A PRESET RACK | SLOT B UNIFIED DECK | SLOT C TOWER)
    // ----------------------------------------------------------------------
    mainStage.innerHTML = "";
    mainStage.style.padding = "0";
    mainStage.style.overflow = "hidden";
    const studioStage = document.createElement("div");
    studioStage.className = "ssg-spit-studio-stage";

    // Column B: Center Workspace (Unified Single-Scroll Stack)
    const centerColumn = document.createElement("div");
    centerColumn.className = "ssg-spit-center-column";
    studioStage.appendChild(centerColumn);

    // Column C: Right Tower
    const rightTower = document.createElement("div");
    rightTower.className = "ssg-spit-right-tower";

    // Top C1: Square A/B Viewport Card
    const viewportCard = document.createElement("div");
    viewportCard.className = "ssg-spit-viewport-card";
    const CANVAS_DIM = 2048;
    const canvasBefore = document.createElement("canvas");
    canvasBefore.className = "ssg-spit-canvas-layer";
    canvasBefore.width = CANVAS_DIM;
    canvasBefore.height = CANVAS_DIM;
    const afterWrap = document.createElement("div");
    afterWrap.className = "ssg-spit-after-wrap";
    afterWrap.style.width = `${(state.split_ratio || 0.5) * 100}%`;
    const canvasAfter = document.createElement("canvas");
    canvasAfter.className = "ssg-spit-after-canvas";
    canvasAfter.width = CANVAS_DIM;
    canvasAfter.height = CANVAS_DIM;
    afterWrap.appendChild(canvasAfter);
    const wipeDivider = document.createElement("div");
    wipeDivider.className = "ssg-spit-wipe-divider";
    wipeDivider.style.left = `${(state.split_ratio || 0.5) * 100}%`;
    const knob = document.createElement("div");
    knob.className = "ssg-spit-wipe-knob";
    knob.textContent = "↔";
    wipeDivider.appendChild(knob);
    const badgeGraded = document.createElement("div");
    badgeGraded.className = "ssg-stage-indicator-graded";
    badgeGraded.textContent = "GRADED";
    const badgeRaw = document.createElement("div");
    badgeRaw.className = "ssg-stage-indicator-raw";
    badgeRaw.textContent = "RAW";
    viewportCard.appendChild(canvasBefore);
    viewportCard.appendChild(afterWrap);
    viewportCard.appendChild(wipeDivider);
    viewportCard.appendChild(badgeGraded);
    viewportCard.appendChild(badgeRaw);
    rightTower.appendChild(viewportCard);

    // Bottom C2: Engine & Tiling Dock
    const engineDock = document.createElement("div");
    engineDock.className = "ssg-spit-dock-engine";
    const dockTitle = document.createElement("div");
    dockTitle.className = "ssg-spit-dock-title";
    dockTitle.textContent = "Super-Res Engine & Tiling Pipeline";
    engineDock.appendChild(dockTitle);

    // Row 1: Stage
    const stageRow = document.createElement("div");
    stageRow.className = "ssg-spit-dock-row";
    stageRow.title = "Finishing Stage: RAW (upscale only), COLOR (color grade & optics only), or FINISH (upscale + color grade).";
    stageRow.innerHTML = `<label>Stage:</label>`;
    const stageGroup = document.createElement("div");
    stageGroup.className = "ssg-deck-chip-group";
    const finishingStageW = node.widgets?.find(w => w.name === "finishing_stage");
    const stageTooltips = {
        RAW: "RAW — Run Super-Res upscaling only, bypassing color grading and optics.",
        COLOR: "COLOR — Apply color grading, LUT, and optics only, bypassing upscaling.",
        FINISH: "FINISH — Run full pipeline: Super-Res upscale followed by color grading and optics."
    };
    ["RAW", "COLOR", "FINISH"].forEach(st => {
        const stBtn = document.createElement("button");
        stBtn.className = `ssg-deck-chip ${(finishingStageW?.value || "FINISH") === st ? "active" : ""}`;
        stBtn.style.padding = "2px 8px";
        stBtn.style.fontSize = "9px";
        stBtn.textContent = st;
        stBtn.title = stageTooltips[st];
        stBtn.addEventListener("click", () => {
            if (finishingStageW) {
                finishingStageW.value = st;
                if (finishingStageW.callback) finishingStageW.callback(st);
            }
            stageGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.remove("active"));
            stBtn.classList.add("active");
            commitSpitShineState(node, state);
            node._ssgUserEditedDefaults = true;
            saveSpitShineModuleDefaults(node, state);
        });
        stageGroup.appendChild(stBtn);
    });
    stageRow.appendChild(stageGroup);
    engineDock.appendChild(stageRow);

    // Row 2: Scale
    const scaleRow = document.createElement("div");
    scaleRow.className = "ssg-spit-dock-row";
    scaleRow.title = "Target Scale: final output resolution tier for the Super-Res upscaler (OFF skips upscaling).";
    scaleRow.innerHTML = `<label>Scale:</label>`;
    const scaleGroup = document.createElement("div");
    scaleGroup.className = "ssg-deck-chip-group";
    const targetScaleW = node.widgets?.find(w => w.name === "target_scale");
    const scaleTooltips = {
        OFF: "OFF — Keep native input resolution without upscaling.",
        "2K": "2K — Upscale longest edge to ~2048px (fast, crisp everyday output).",
        "4K": "4K — Upscale longest edge to ~4096px (high-detail print/wallpaper output).",
        "8K": "8K — Upscale longest edge to ~8192px (ultra-high-res; uses tiled upscaling)."
    };
    ["OFF", "2K", "4K", "8K"].forEach(sc => {
        const scBtn = document.createElement("button");
        scBtn.className = `ssg-deck-chip ${(targetScaleW?.value || "2K") === sc ? "active" : ""}`;
        scBtn.style.padding = "2px 8px";
        scBtn.style.fontSize = "9px";
        scBtn.textContent = sc;
        scBtn.title = scaleTooltips[sc];
        scBtn.addEventListener("click", () => {
            if (targetScaleW) {
                targetScaleW.value = sc;
                if (targetScaleW.callback) targetScaleW.callback(sc);
            }
            scaleGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.remove("active"));
            scBtn.classList.add("active");
            commitSpitShineState(node, state);
            node._ssgUserEditedDefaults = true;
            saveSpitShineModuleDefaults(node, state);
        });
        scaleGroup.appendChild(scBtn);
    });
    scaleRow.appendChild(scaleGroup);
    engineDock.appendChild(scaleRow);

    // Row 3: Model + Auto-Select by Medium toggle
    const modelRow = document.createElement("div");
    modelRow.className = "ssg-spit-dock-row";
    modelRow.title = "Super-Res Upscale Model: lock a manual checkpoint or toggle Auto-Select by Medium to pick from installed upscale_models using the generation's base medium.";
    modelRow.innerHTML = `<label>Model:</label>`;
    const modelSelect = document.createElement("select");
    modelSelect.className = "ssg-deck-input-text";
    modelSelect.title = modelRow.title;
    const upscaleModelW = node.widgets?.find(w => w.name === "upscale_model_name");
    const availableModels = upscaleModelW?.options?.values || [];
    availableModels.forEach(m => {
        const opt = document.createElement("option");
        opt.value = m;
        opt.textContent = m;
        if (m === upscaleModelW?.value) opt.selected = true;
        modelSelect.appendChild(opt);
    });
    const autoMediumBtn = document.createElement("button");
    autoMediumBtn.type = "button";
    autoMediumBtn.className = `ssg-deck-chip ${state.auto_select_upscaler ? "active" : ""}`;
    autoMediumBtn.style.padding = "2px 8px";
    autoMediumBtn.style.fontSize = "9px";
    autoMediumBtn.style.whiteSpace = "nowrap";
    autoMediumBtn.style.flexShrink = "0";
    autoMediumBtn.textContent = "AUTO";
    autoMediumBtn.title = "Auto-Select by Medium: automatically pick the best installed upscaler from upscale_models based on the generation's actual base medium (photoreal / anime / 3D / mixed), never locking model families to anime.";
    const syncAutoMediumUI = () => {
        const isAuto = Boolean(state.auto_select_upscaler);
        autoMediumBtn.classList.toggle("active", isAuto);
        modelSelect.disabled = isAuto;
        modelSelect.style.opacity = isAuto ? "0.45" : "1.0";
        modelSelect.style.cursor = isAuto ? "not-allowed" : "pointer";
    };
    autoMediumBtn.addEventListener("click", () => {
        state.auto_select_upscaler = !Boolean(state.auto_select_upscaler);
        syncAutoMediumUI();
        captureCurrentToActiveSlot(state);
        commitSpitShineState(node, state);
        node._ssgUserEditedDefaults = true;
        saveSpitShineModuleDefaults(node, state);
    });
    modelSelect.addEventListener("change", (e) => {
        if (upscaleModelW) {
            upscaleModelW.value = e.target.value;
            if (upscaleModelW.callback) upscaleModelW.callback(e.target.value);
        }
        commitSpitShineState(node, state);
        node._ssgUserEditedDefaults = true;
        saveSpitShineModuleDefaults(node, state);
    });
    modelRow.appendChild(modelSelect);
    modelRow.appendChild(autoMediumBtn);
    syncAutoMediumUI();
    engineDock.appendChild(modelRow);

    // Row 4: Blend
    const blendRow = document.createElement("div");
    blendRow.className = "ssg-spit-dock-row";
    blendRow.title = "Upscale Blend (0.00–1.00): mixes the neural upscaled image with a clean resize (1.00 = full upscaler, lower softens harshness).";
    blendRow.innerHTML = `<label>Blend:</label>`;
    const blendWrap = document.createElement("div");
    blendWrap.className = "ssg-spit-tight-control-wrap";
    const blendSlider = document.createElement("input");
    blendSlider.type = "range";
    blendSlider.min = "0.0";
    blendSlider.max = "1.0";
    blendSlider.step = "0.01";
    blendSlider.title = blendRow.title;
    const blendW = node.widgets?.find(w => w.name === "blend");
    blendSlider.value = blendW ? blendW.value : 1.0;
    const blendVal = document.createElement("span");
    blendVal.className = "ssg-spit-tight-val";
    blendVal.textContent = Number(blendSlider.value).toFixed(2);
    blendSlider.addEventListener("input", (e) => {
        const val = parseFloat(e.target.value);
        blendVal.textContent = val.toFixed(2);
        if (blendW) {
            blendW.value = val;
            if (blendW.callback) blendW.callback(val);
        }
    });
    attachInlineNumericEditor(blendVal, blendSlider, (val) => {
        if (blendW) {
            blendW.value = val;
            if (blendW.callback) blendW.callback(val);
        }
        blendVal.textContent = val.toFixed(2);
    });
    blendWrap.appendChild(blendSlider);
    blendWrap.appendChild(blendVal);
    blendRow.appendChild(blendWrap);
    engineDock.appendChild(blendRow);

    // Row 5: Tile Dim
    const tileRow = document.createElement("div");
    tileRow.className = "ssg-spit-dock-row";
    tileRow.title = "Tile Dimension: splits 2K/4K/8K upscales into GPU-friendly tiles to prevent VRAM out-of-memory crashes.";
    tileRow.innerHTML = `<label>Tile Dim:</label>`;
    const tileGroup = document.createElement("div");
    tileGroup.className = "ssg-deck-chip-group";
    const tileTooltips = {
        512: "512px Tiles — Lowest VRAM usage (best for 8–12 GB GPUs or 8K upscales).",
        768: "768px Tiles — Balanced VRAM usage and upscale speed.",
        1024: "1024px Tiles — Fastest tiling with fewest seams (best for 16–24 GB+ GPUs)."
    };
    [512, 768, 1024].forEach(dim => {
        const chip = document.createElement("button");
        chip.className = `ssg-deck-chip ${Number(state.tile_size) === dim ? "active" : ""}`;
        chip.style.padding = "2px 8px";
        chip.style.fontSize = "9px";
        chip.textContent = `${dim}px`;
        chip.title = tileTooltips[dim];
        chip.addEventListener("click", () => {
            state.tile_size = dim;
            tileGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.remove("active"));
            chip.classList.add("active");
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            node._ssgUserEditedDefaults = true;
            saveSpitShineModuleDefaults(node, state);
        });
        tileGroup.appendChild(chip);
    });
    tileRow.appendChild(tileGroup);
    engineDock.appendChild(tileRow);

    // Row 6: Overlap
    const padRow = document.createElement("div");
    padRow.className = "ssg-spit-dock-row";
    padRow.title = "Tile Overlap (32–128px): pixel border shared between adjacent tiles to blend transitions and prevent visible grid seams.";
    padRow.innerHTML = `<label>Overlap:</label>`;
    const padWrap = document.createElement("div");
    padWrap.className = "ssg-spit-tight-control-wrap";
    const padSlider = document.createElement("input");
    padSlider.type = "range";
    padSlider.min = "32";
    padSlider.max = "128";
    padSlider.step = "8";
    padSlider.title = padRow.title;
    padSlider.value = state.tile_overlap ?? 64;
    const padVal = document.createElement("span");
    padVal.className = "ssg-spit-tight-val";
    padVal.textContent = `${padSlider.value}px`;
    padSlider.addEventListener("input", e => {
        state.tile_overlap = parseInt(e.target.value, 10);
        padVal.textContent = `${state.tile_overlap}px`;
        captureCurrentToActiveSlot(state);
        commitSpitShineState(node, state);
        node._ssgUserEditedDefaults = true;
        saveSpitShineModuleDefaults(node, state);
    });
    attachInlineNumericEditor(padVal, padSlider, (val) => {
        state.tile_overlap = val;
        captureCurrentToActiveSlot(state);
        commitSpitShineState(node, state);
        node._ssgUserEditedDefaults = true;
        saveSpitShineModuleDefaults(node, state);
    }, true);
    padWrap.appendChild(padSlider);
    padWrap.appendChild(padVal);
    padRow.appendChild(padWrap);
    engineDock.appendChild(padRow);

    // Creator Note
    const creatorNoteCard = document.createElement("div");
    creatorNoteCard.className = "ssg-spit-creator-note-box";
    creatorNoteCard.innerHTML = `
        <div class="ssg-spit-creator-note-header">CREATOR NOTE: ZERO-VRAM DARKROOM</div>
        <div>
            Adjusting curves and waiting on render queues wastes GPU cycles. This live test bench gives immediate visual feedback before queuing. Place a 1024x1024 or 2048x2048 png image named <code>example.png</code> in <code>comfyui/user/ssg_suite/example/</code> to replace the default example image.
        </div>
        <span class="ssg-spit-creator-note-sign">— SgtSauv</span>
    `;
    engineDock.appendChild(creatorNoteCard);

    // Darkroom Notes (directly underneath Creator Note inside scrollable engineDock)
    const slimDarkroomNote = document.createElement("div");
    slimDarkroomNote.style.cssText = "flex-shrink:0; margin-top:6px; background:#090c10; border:1px solid #1e242c; border-radius:4px; padding:8px 10px; font-size:9.5px; line-height:1.4; color:#94a3b8; box-sizing:border-box;";
    slimDarkroomNote.innerHTML = `
        <div style="font-family:monospace; font-size:9px; font-weight:700; color:${AW_CYAN}; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px;">DARKROOM NOTES</div>
        <div><b style="color:#ffffff;">Stage:</b> <code>RAW</code> (upscale only) | <code>COLOR</code> (grade only) | <code>FINISH</code> (upscale + grade).</div>
        <div style="margin-top:3px;"><b style="color:#ffffff;">Color Anchor:</b> Locks original color palette so upscalers don't shift skin tones.</div>
        <div style="margin-top:3px;"><b style="color:#ffffff;">Tile / Overlap:</b> Splits 2K/4K/8K upscales into overlapping tiles to prevent VRAM OOM and grid seams.</div>
    `;
    engineDock.appendChild(slimDarkroomNote);

    rightTower.appendChild(engineDock);
    studioStage.appendChild(rightTower);
    mainStage.appendChild(studioStage);

    // ----------------------------------------------------------------------
    // SLOT A: LEFT RAIL PRESET RACK
    // ----------------------------------------------------------------------
    let updatePresetRailVisuals = () => {};

    if (navRail) {
        navRail.innerHTML = "";
        navRail.style.display = "flex";
        navRail.style.flexDirection = "column";
        navRail.style.overflowY = "auto";
        navRail.style.overflowX = "hidden";
        navRail.style.minHeight = "0";

        const railHeader = document.createElement("div");
        railHeader.style.fontSize = "9.5px";
        railHeader.style.fontWeight = "bold";
        railHeader.style.color = AW_BLUE;
        railHeader.style.fontFamily = "monospace";
        railHeader.style.textTransform = "uppercase";
        railHeader.style.letterSpacing = "0.6px";
        railHeader.style.padding = "6px 8px 4px 8px";
        railHeader.style.borderBottom = "1px solid #1e293b";
        railHeader.style.marginBottom = "4px";
        railHeader.style.flexShrink = "0";
        railHeader.textContent = "QUICK CHIPS (20)";
        navRail.appendChild(railHeader);

        const presetRack = document.createElement("div");
        presetRack.className = "ssg-spit-preset-rail";
        presetRack.style.flex = "0 0 auto";
        presetRack.style.overflowY = "visible";
        navRail.appendChild(presetRack);

        updatePresetRailVisuals = () => {
            presetRack.innerHTML = "";
            MASTER_PHOTO_PRESETS.forEach(preset => {
                const btn = document.createElement("button");
                const isSelected = (state.active_chip === preset.id);
                btn.className = `ssg-spit-preset-btn ${isSelected ? "active" : ""}`;
                const lblSpan = document.createElement("span");
                lblSpan.textContent = `${preset.icon} ${preset.name}`;
                btn.appendChild(lblSpan);
                if (isSelected) {
                    const dotSpan = document.createElement("span");
                    dotSpan.style.cssText = "color:#00e5ff; font-size:9px;";
                    dotSpan.textContent = "●";
                    btn.appendChild(dotSpan);
                }
                btn.title = `Apply ${preset.name} preset parameters`;
                btn.addEventListener("click", () => {
                    state.active_chip = preset.id;
                    node._lastActiveChip = preset.id;
                    Object.assign(state, preset.patch);
                    if (preset.patch.color_anchor_strength === undefined) {
                        state.color_anchor_strength = SPIT_SHINE_CORE_DEFAULTS.color_anchor_strength;
                    }
                    state.color_anchor_override = false;
                    captureCurrentToActiveSlot(state);
                    commitSpitShineState(node, state);
                    updatePresetRailVisuals();
                    renderUnifiedCenterStage();
                    renderGradedCanvas();
                });
                presetRack.appendChild(btn);
            });
        };

        updatePresetRailVisuals();

        node._ssgSyncSpitShineModal = () => {
            const freshState = getNormalizedSpitShineState(node);
            Object.assign(state, freshState);
            updatePresetRailVisuals();
            if (typeof resetSpitShineDefaultsUI === "function") {
                resetSpitShineDefaultsUI();
            } else {
                renderUnifiedCenterStage();
                renderGradedCanvas();
            }
        };

        resetSpitShineDefaultsUI = () => {
            const defaultModel = availableModels[0] || "";
            if (upscaleModelW && defaultModel) {
                upscaleModelW.value = defaultModel;
                modelSelect.value = defaultModel;
            }
            if (targetScaleW) targetScaleW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.target_scale;
            if (finishingStageW) finishingStageW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.finishing_stage;
            const lutW = node.widgets?.find(w => w.name === "lut_name");
            if (lutW) lutW.value = SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name;

            state.lut_name = SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name;
            state.tile_size = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_size;
            state.tile_overlap = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap;
            state.auto_select_upscaler = SPIT_SHINE_PERSISTENT_DEFAULTS.auto_select_upscaler;
            syncAutoMediumUI();

            stageGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.toggle("active", b.textContent === SPIT_SHINE_PERSISTENT_DEFAULTS.finishing_stage));
            scaleGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.toggle("active", b.textContent === SPIT_SHINE_PERSISTENT_DEFAULTS.target_scale));
            tileGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.toggle("active", b.textContent === `${SPIT_SHINE_PERSISTENT_DEFAULTS.tile_size}px`));
            padSlider.value = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap;
            padVal.textContent = `${SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap}px`;

            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            renderUnifiedCenterStage();
            renderGradedCanvas();
        };
    }

    // ----------------------------------------------------------------------
    // CANVAS WIPE ENGINE
    // ----------------------------------------------------------------------
    let activeImageSource = new Image();
    let isImageLoaded = false;
    let isZoomed = false;

    function syncCanvasLayout() {
        const stageW = viewportCard.clientWidth || 440;
        canvasAfter.style.width = `${stageW}px`;
    }

    function loadCalibrationSource() {
        isImageLoaded = false;
        activeImageSource = new Image();
        activeImageSource.crossOrigin = "anonymous";
        const defaultAssetUrl = new URL("../../data/assets/SSG_example.png", import.meta.url).href;
        activeImageSource.onload = () => {
            isImageLoaded = true;
            syncCanvasLayout();
            redrawBeforeCanvas();
            renderGradedCanvas();
        };
        activeImageSource.onerror = () => {
            if (activeImageSource.src !== defaultAssetUrl) {
                activeImageSource.src = defaultAssetUrl;
                return;
            }
            const ctxB = canvasBefore.getContext("2d");
            const ctxA = canvasAfter.getContext("2d");
            [ctxB, ctxA].forEach(ctx => {
                ctx.fillStyle = "#0c1015";
                ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
                const grad = ctx.createLinearGradient(0, 0, CANVAS_DIM, CANVAS_DIM);
                grad.addColorStop(0, "#00e5ff");
                grad.addColorStop(0.5, "#ff0077");
                grad.addColorStop(1, "#00ff66");
                ctx.fillStyle = grad;
                ctx.beginPath();
                ctx.arc(CANVAS_DIM / 2, CANVAS_DIM / 2, 600, 0, Math.PI * 2);
                ctx.fill();
            });
            isImageLoaded = true;
            syncCanvasLayout();
            renderGradedCanvas();
        };
        if (node.imgs && node.imgs.length > 0 && node.imgs[0].src) {
            activeImageSource.src = node.imgs[0].src;
        } else {
            const probeImg = new Image();
            probeImg.crossOrigin = "anonymous";
            probeImg.onload = () => {
                activeImageSource.src = `/ssg/example_image?t=${Date.now()}`;
            };
            probeImg.onerror = () => {
                activeImageSource.src = defaultAssetUrl;
            };
            probeImg.src = `/ssg/example_image?t=${Date.now()}`;
        }
    }

    function redrawBeforeCanvas() {
        if (!isImageLoaded || !canvasBefore) return;
        const ctx = canvasBefore.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.clearRect(0, 0, CANVAS_DIM, CANVAS_DIM);
        ctx.drawImage(activeImageSource, 0, 0, CANVAS_DIM, CANVAS_DIM);
    }

    function renderGradedCanvas() {
        if (!isImageLoaded || !canvasAfter) return;
        const ctx = canvasAfter.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.clearRect(0, 0, CANVAS_DIM, CANVAS_DIM);
        const expGain = 2.0 ** (state.exposure || 0.0);
        const brightnessOffset = (state.brightness || 0.0) * 45;
        const brightPct = Math.round(Math.max(0, (expGain * 100) + brightnessOffset));
        let contPct = Math.round((state.contrast ?? 1.0) * 100);
        contPct += Math.round((state.whites || 0.0) * 15 - (state.blacks || 0.0) * 15);
        contPct += Math.round((state.highlights || 0.0) * 12 - (state.shadows || 0.0) * 12);
        contPct = Math.max(10, Math.min(300, contPct));
        let satPct = Math.round((state.saturation ?? 1.0) * 100);
        satPct += Math.round((state.vibrance || 0.0) * 40);
        satPct = Math.max(0, Math.min(300, satPct));
        const hueRotate = Math.round(state.hue || 0.0);
        const lutInt = state.lut_intensity || 0.0;
        const hasLut = state.lut_name && state.lut_name !== "None" && lutInt > 0.0;
        let lutBoostContrast = 0;
        if (hasLut) {
            lutBoostContrast = Math.round(lutInt * 20);
        }
        ctx.filter = `brightness(${brightPct}%) contrast(${contPct + lutBoostContrast}%) saturate(${satPct}%) hue-rotate(${hueRotate}deg)`;
        ctx.drawImage(activeImageSource, 0, 0, CANVAS_DIM, CANVAS_DIM);
        ctx.filter = "none";
        const temp = state.color_temperature || 0.0;
        if (temp !== 0.0) {
            ctx.save();
            ctx.globalCompositeOperation = temp > 0 ? "color" : "soft-light";
            const tempOpacity = Math.min(0.65, Math.abs(temp) / 130.0);
            ctx.fillStyle = temp > 0
                ? `rgba(255, 140, 0, ${tempOpacity})`
                : `rgba(0, 140, 255, ${tempOpacity})`;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const tint = state.color_tint || 0.0;
        if (tint !== 0.0) {
            ctx.save();
            ctx.globalCompositeOperation = "color";
            const tintOpacity = Math.min(0.55, Math.abs(tint) / 140.0);
            ctx.fillStyle = tint > 0
                ? `rgba(255, 0, 160, ${tintOpacity})`
                : `rgba(0, 255, 70, ${tintOpacity})`;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        if (hasLut) {
            ctx.save();
            ctx.globalCompositeOperation = "soft-light";
            ctx.fillStyle = `rgba(0, 200, 220, ${lutInt * 0.35})`;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.globalCompositeOperation = "screen";
            ctx.fillStyle = `rgba(18, 22, 28, ${lutInt * 0.45})`;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const sharp = state.sharpness || 0.0;
        if (sharp > 0.0) {
            ctx.save();
            ctx.globalCompositeOperation = "overlay";
            ctx.filter = `contrast(${100 + sharp * 80}%) brightness(${100 + sharp * 5}%)`;
            ctx.globalAlpha = Math.min(0.7, sharp * 0.85);
            ctx.drawImage(activeImageSource, 0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const halAmt = state.halation_amount || 0.0;
        if (halAmt > 0.0) {
            ctx.save();
            ctx.globalCompositeOperation = "screen";
            ctx.filter = `blur(32px)`;
            ctx.fillStyle = `rgba(255, 90, 20, ${(halAmt ** 2.0) * 0.6})`;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const grainAmt = state.grain_amount || 0.0;
        if (grainAmt > 0.0) {
            ctx.save();
            ctx.globalCompositeOperation = "overlay";
            const scale = state.grain_size === "16mm" ? 4 : 2;
            const targetDim = Math.max(1, Math.round(CANVAS_DIM / scale));
            if (!grainCanvas || grainDim !== targetDim) {
                grainCanvas = grainCanvas || document.createElement("canvas");
                grainCanvas.width = targetDim;
                grainCanvas.height = targetDim;
                grainCtx = grainCanvas.getContext("2d");
                grainImgData = grainCtx.createImageData(targetDim, targetDim);
                grainDim = targetDim;
            }
            const data = grainImgData.data;
            const intensity = (grainAmt ** 1.8) * 120;
            for (let i = 0; i < data.length; i += 4) {
                const val = (Math.random() - 0.5) * intensity;
                data[i] = 128 + val;
                data[i + 1] = 128 + val;
                data[i + 2] = 128 + val;
                data[i + 3] = 255;
            }
            grainCtx.putImageData(grainImgData, 0, 0);
            ctx.drawImage(grainCanvas, 0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const vignAmt = state.vignette || 0.0;
        if (vignAmt > 0.0) {
            ctx.save();
            const grad = ctx.createRadialGradient(
                CANVAS_DIM / 2, CANVAS_DIM / 2, CANVAS_DIM * 0.35,
                CANVAS_DIM / 2, CANVAS_DIM / 2, CANVAS_DIM * 0.72
            );
            grad.addColorStop(0, "rgba(0, 0, 0, 0)");
            grad.addColorStop(1, `rgba(0, 0, 0, ${Math.min(0.95, vignAmt * 1.1)})`);
            ctx.fillStyle = grad;
            ctx.fillRect(0, 0, CANVAS_DIM, CANVAS_DIM);
            ctx.restore();
        }
        const aspect = state.letterbox_aspect || "None";
        if (aspect !== "None" && aspect.includes(":")) {
            const [wRatio, hRatio] = aspect.split(":").map(Number);
            const targetRatio = wRatio / hRatio;
            const curRatio = 1.0;
            if (targetRatio > curRatio) {
                const visibleH = Math.round(CANVAS_DIM / targetRatio);
                const barH = Math.max(0, Math.round((CANVAS_DIM - visibleH) / 2));
                ctx.fillStyle = "#000000";
                ctx.fillRect(0, 0, CANVAS_DIM, barH);
                ctx.fillRect(0, CANVAS_DIM - barH, CANVAS_DIM, barH);
            }
        }
    }

    viewportCard.addEventListener("click", (e) => {
        if (e.target === wipeDivider || isDraggingWipe) return;
        isZoomed = !isZoomed;
        viewportCard.classList.toggle("is-zoomed", isZoomed);
        if (isZoomed) {
            const rect = viewportCard.getBoundingClientRect();
            const relX = ((e.clientX - rect.left) / rect.width) * 100;
            const relY = ((e.clientY - rect.top) / rect.height) * 100;
            const transformStr = `scale(2.0)`;
            const originStr = `${relX}% ${relY}%`;
            canvasBefore.style.transformOrigin = originStr;
            canvasBefore.style.transform = transformStr;
            canvasAfter.style.transformOrigin = originStr;
            canvasAfter.style.transform = transformStr;
        } else {
            canvasBefore.style.transform = "none";
            canvasAfter.style.transform = "none";
        }
    });

    let isDraggingWipe = false;
    function setWipePosition(clientX) {
        const rect = viewportCard.getBoundingClientRect();
        if (rect.width <= 0) return;
        let ratio = (clientX - rect.left) / rect.width;
        ratio = Math.max(0.01, Math.min(0.99, ratio));
        state.split_ratio = ratio;
        wipeDivider.style.left = `${ratio * 100}%`;
        afterWrap.style.width = `${ratio * 100}%`;
        syncCanvasLayout();
    }

    wipeDivider.addEventListener("pointerdown", (e) => {
        isDraggingWipe = true;
        wipeDivider.setPointerCapture(e.pointerId);
        e.preventDefault();
        e.stopPropagation();
    });
    wipeDivider.addEventListener("pointermove", (e) => {
        if (isDraggingWipe) {
            setWipePosition(e.clientX);
        }
    });
    const dropWipe = (e) => {
        if (isDraggingWipe) {
            isDraggingWipe = false;
            try { wipeDivider.releasePointerCapture(e.pointerId); } catch (_) {}
            commitSpitShineState(node, state);
        }
    };
    wipeDivider.addEventListener("pointerup", dropWipe);
    wipeDivider.addEventListener("pointercancel", dropWipe);
    window.addEventListener("resize", syncCanvasLayout);

    function createTightRow(labelStr, min, max, step, valKey, defVal, formatDecimals, tooltipStr = "") {
        const row = document.createElement("div");
        row.className = "ssg-spit-tight-row";
        if (tooltipStr) row.title = tooltipStr;
        const label = document.createElement("label");
        label.textContent = labelStr;
        label.title = tooltipStr || labelStr;
        row.appendChild(label);
        const controlWrap = document.createElement("div");
        controlWrap.className = "ssg-spit-tight-control-wrap";
        const slider = document.createElement("input");
        slider.type = "range";
        slider.min = String(min);
        slider.max = String(max);
        slider.step = String(step);
        slider.value = state[valKey] ?? defVal;
        if (tooltipStr) slider.title = tooltipStr;
        const valSpan = document.createElement("span");
        valSpan.className = "ssg-spit-tight-val";
        valSpan.textContent = formatDecimals === 0
            ? Math.round(slider.value)
            : Number(slider.value).toFixed(formatDecimals);
        slider.addEventListener("input", (e) => {
            const parsedVal = formatDecimals === 0 ? parseInt(e.target.value, 10) : parseFloat(e.target.value);
            state[valKey] = parsedVal;
            if (valKey === "color_anchor_strength") state.color_anchor_override = true;
            valSpan.textContent = formatDecimals === 0 ? parsedVal : parsedVal.toFixed(formatDecimals);
            renderGradedCanvas();
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
        });
        attachInlineNumericEditor(valSpan, slider, (val) => {
            state[valKey] = val;
            if (valKey === "color_anchor_strength") state.color_anchor_override = true;
            renderGradedCanvas();
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
        });
        controlWrap.appendChild(slider);
        controlWrap.appendChild(valSpan);
        row.appendChild(controlWrap);
        return row;
    }

    // ----------------------------------------------------------------------
    // SLOT B: UNIFIED CENTER WORKSPACE (SINGLE-SCROLL FULL STACK)
    // ----------------------------------------------------------------------
    function renderUnifiedCenterStage() {
        centerColumn.innerHTML = "";

        // ── Card 1: Light & Primary Tonal Timing ──
        const gradCard = document.createElement("div");
        gradCard.className = "ssg-deck-card";
        gradCard.style.padding = "10px 12px";
        gradCard.style.gap = "6px";
        const cardHead1 = document.createElement("div");
        cardHead1.className = "ssg-deck-card-head";
        cardHead1.innerHTML = `<div class="ssg-deck-card-title" style="margin:0; padding:0; font-size:10px;">☀️ Light & Primary Tonal Timing</div>`;
        const paneResetBtn1 = document.createElement("button");
        paneResetBtn1.className = "ssg-pane-reset-btn";
        paneResetBtn1.innerHTML = `↺ Reset Tone`;
        paneResetBtn1.title = "Revert Exposure, Brightness, Contrast, Highlights, Shadows, Whites, and Blacks to default.";
        paneResetBtn1.addEventListener("click", () => {
            state.exposure = 0.0;
            state.brightness = 0.0;
            state.contrast = 1.0;
            state.highlights = 0.0;
            state.shadows = 0.0;
            state.whites = 0.0;
            state.blacks = 0.0;
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            renderUnifiedCenterStage();
            renderGradedCanvas();
        });
        cardHead1.appendChild(paneResetBtn1);
        gradCard.appendChild(cardHead1);

        const primaryControls = [
            { id: "exposure", label: "Exposure Compensation (EV):", min: -2.0, max: 2.0, step: 0.05, def: 0.0, format: 2 },
            { id: "brightness", label: "Brightness Offset:", min: -1.0, max: 1.0, step: 0.02, def: 0.0, format: 2 },
            { id: "contrast", label: "Midtone Contrast S-Curve:", min: 0.5, max: 1.5, step: 0.02, def: 1.0, format: 2 },
            { id: "highlights", label: "Highlights Recovery / Lift:", min: -1.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "shadows", label: "Shadows Lift / Crush:", min: -1.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "whites", label: "Whites Clip Point:", min: -1.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "blacks", label: "Blacks Pedestal:", min: -1.0, max: 1.0, step: 0.05, def: 0.0, format: 2 }
        ];
        primaryControls.forEach(ctrl => {
            const r = createTightRow(ctrl.label, ctrl.min, ctrl.max, ctrl.step, ctrl.id, ctrl.def, ctrl.format);
            gradCard.appendChild(r);
        });
        centerColumn.appendChild(gradCard);

        // ── Card 2: Color Temperature, Tint & Gamut ──
        const colorCard = document.createElement("div");
        colorCard.className = "ssg-deck-card";
        colorCard.style.padding = "10px 12px";
        colorCard.style.gap = "6px";
        const cardHead2 = document.createElement("div");
        cardHead2.className = "ssg-deck-card-head";
        cardHead2.innerHTML = `<div class="ssg-deck-card-title" style="margin:0; padding:0; font-size:10px;">🎨 Color Temperature, Tint & Gamut</div>`;
        const paneResetBtn2 = document.createElement("button");
        paneResetBtn2.className = "ssg-pane-reset-btn";
        paneResetBtn2.innerHTML = `↺ Reset Color`;
        paneResetBtn2.title = "Revert Color Temperature, Tint, Hue, Saturation, Vibrance, Anchor, and LUT to default.";
        paneResetBtn2.addEventListener("click", () => {
            state.color_temperature = 0.0;
            state.color_tint = 0.0;
            state.hue = 0.0;
            state.saturation = 1.0;
            state.vibrance = 0.0;
            state.color_anchor_strength = 0.75;
            state.color_anchor_override = false;
            state.lut_name = "None";
            state.lut_intensity = 0.0;
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            renderUnifiedCenterStage();
            renderGradedCanvas();
        });
        cardHead2.appendChild(paneResetBtn2);
        colorCard.appendChild(cardHead2);

        const colorControls = [
            { id: "color_temperature", label: "Color Temp (Amber/Blue):", min: -100, max: 100, step: 1, def: 0.0, format: 0 },
            { id: "color_tint", label: "Tint (Magenta/Green):", min: -100, max: 100, step: 1, def: 0.0, format: 0 },
            { id: "hue", label: "Hue Angle Rotation:", min: -180, max: 180, step: 1, def: 0.0, format: 0 },
            { id: "saturation", label: "Global Saturation:", min: 0.0, max: 2.0, step: 0.05, def: 1.0, format: 2 },
            { id: "vibrance", label: "Adaptive Vibrance:", min: -1.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "color_anchor_strength", label: "Color Anchor Strength:", min: 0.0, max: 1.0, step: 0.05, def: 0.75, format: 2, title: "Color Anchor Strength (0.00–1.00): locks the original color palette so Super-Res upscalers don't shift skin tones or lighting while keeping crisp upscaled detail." }
        ];
        colorControls.forEach(ctrl => {
            const r = createTightRow(ctrl.label, ctrl.min, ctrl.max, ctrl.step, ctrl.id, ctrl.def, ctrl.format, ctrl.title || "");
            colorCard.appendChild(r);
        });

        // LUT Row
        const lutRow = document.createElement("div");
        lutRow.className = "ssg-spit-tight-row";
        lutRow.style.marginTop = "4px";
        const lutLabel = document.createElement("label");
        lutLabel.textContent = "3D .cube LUT Profile:";
        lutRow.appendChild(lutLabel);
        const lutCtrlWrap = document.createElement("div");
        lutCtrlWrap.className = "ssg-spit-tight-control-wrap";
        lutCtrlWrap.style.gap = "6px";
        const lutNameSpan = document.createElement("span");
        lutNameSpan.className = "ssg-deck-input-text";
        lutNameSpan.style.padding = "3px 6px";
        lutNameSpan.style.fontSize = "10px";
        lutNameSpan.style.width = "125px";
        lutNameSpan.style.overflow = "hidden";
        lutNameSpan.style.textOverflow = "ellipsis";
        lutNameSpan.style.whiteSpace = "nowrap";
        lutNameSpan.textContent = state.lut_name || "None";
        lutCtrlWrap.appendChild(lutNameSpan);
        const browseBtn = document.createElement("button");
        browseBtn.className = "ssg-deck-chip";
        browseBtn.style.padding = "3px 8px";
        browseBtn.style.fontSize = "9px";
        browseBtn.textContent = "📁 Browse";
        browseBtn.addEventListener("click", async () => {
            let lutList = ["None"];
            try {
                const res = await api.fetchApi("/object_info/SSGSpitShine");
                const data = await res.json();
                lutList = data?.SSGSpitShine?.input?.optional?.lut_name?.[0] || ["None"];
            } catch (_) { lutList = ["None"]; }
            openNativeTreeExplorer("3D .cube LUT Browser", "COLOR ENGINE", lutList, (chosen) => {
                state.lut_name = chosen || "None";
                const lutW = node.widgets?.find(w => w.name === "lut_name");
                if (lutW) lutW.value = state.lut_name;
                captureCurrentToActiveSlot(state);
                commitSpitShineState(node, state);
                node._ssgUserEditedDefaults = true;
                saveSpitShineModuleDefaults(node, state);
                renderUnifiedCenterStage();
                renderGradedCanvas();
            });
        });
        lutCtrlWrap.appendChild(browseBtn);
        lutRow.appendChild(lutCtrlWrap);
        colorCard.appendChild(lutRow);

        const lutIntRow = createTightRow("LUT Intensity:", 0.0, 1.0, 0.05, "lut_intensity", 0.0, 2);
        colorCard.appendChild(lutIntRow);
        centerColumn.appendChild(colorCard);

        // ── Card 3: Detail, Vignette & Emulsion Optics ──
        const opticsCard = document.createElement("div");
        opticsCard.className = "ssg-deck-card";
        opticsCard.style.padding = "10px 12px";
        opticsCard.style.gap = "6px";
        const cardHead3 = document.createElement("div");
        cardHead3.className = "ssg-deck-card-head";
        cardHead3.innerHTML = `<div class="ssg-deck-card-title" style="margin:0; padding:0; font-size:10px;">🔍 Detail, Vignette & Emulsion Optics</div>`;
        const paneResetBtn3 = document.createElement("button");
        paneResetBtn3.className = "ssg-pane-reset-btn";
        paneResetBtn3.innerHTML = `↺ Reset Optics`;
        paneResetBtn3.title = "Revert Sharpness, Micro-Clarity, Vignette, Halation, Grain, and Letterbox to default.";
        paneResetBtn3.addEventListener("click", () => {
            state.sharpness = 0.0;
            state.micro_clarity = 0.0;
            state.vignette = 0.0;
            state.halation_amount = 0.20;
            state.halation_threshold = 0.85;
            state.grain_amount = 0.15;
            state.grain_size = "35mm";
            state.letterbox_aspect = "None";
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            renderUnifiedCenterStage();
            renderGradedCanvas();
        });
        cardHead3.appendChild(paneResetBtn3);
        opticsCard.appendChild(cardHead3);

        const opticsControls = [
            { id: "sharpness", label: "High-Freq Sharpness:", min: 0.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "micro_clarity", label: "Micro-Clarity Bandpass:", min: -0.50, max: 0.50, step: 0.02, def: 0.0, format: 2 },
            { id: "vignette", label: "Peripheral Vignette:", min: 0.0, max: 1.0, step: 0.05, def: 0.0, format: 2 },
            { id: "halation_amount", label: "Optical Halation Bloom:", min: 0.0, max: 1.0, step: 0.02, def: 0.20, format: 2 },
            { id: "halation_threshold", label: "Halation Cutoff Threshold:", min: 0.60, max: 0.98, step: 0.02, def: 0.85, format: 2 },
            { id: "grain_amount", label: "Film Grain Amount:", min: 0.0, max: 1.0, step: 0.02, def: 0.15, format: 2 }
        ];
        opticsControls.forEach(ctrl => {
            const r = createTightRow(ctrl.label, ctrl.min, ctrl.max, ctrl.step, ctrl.id, ctrl.def, ctrl.format);
            opticsCard.appendChild(r);
        });

        // Grain Stock Row
        const stockRow = document.createElement("div");
        stockRow.className = "ssg-spit-tight-row";
        const stockLabel = document.createElement("label");
        stockLabel.textContent = "Grain Emulsion Stock:";
        stockRow.appendChild(stockLabel);
        const stockGroup = document.createElement("div");
        stockGroup.className = "ssg-deck-chip-group";
        ["35mm", "16mm"].forEach(stock => {
            const chip = document.createElement("button");
            chip.className = `ssg-deck-chip ${state.grain_size === stock ? "active" : ""}`;
            chip.style.padding = "2px 8px";
            chip.style.fontSize = "9px";
            chip.textContent = stock;
            chip.addEventListener("click", () => {
                state.grain_size = stock;
                renderGradedCanvas();
                captureCurrentToActiveSlot(state);
                commitSpitShineState(node, state);
                stockGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.remove("active"));
                chip.classList.add("active");
            });
            stockGroup.appendChild(chip);
        });
        stockRow.appendChild(stockGroup);
        opticsCard.appendChild(stockRow);

        // Letterbox Row
        const lbRow = document.createElement("div");
        lbRow.className = "ssg-spit-tight-row";
        const lbLabel = document.createElement("label");
        lbLabel.textContent = "Cinematic Letterbox:";
        lbRow.appendChild(lbLabel);
        const lbGroup = document.createElement("div");
        lbGroup.className = "ssg-deck-chip-group";
        ["None", "1.85:1", "2.39:1"].forEach(aspect => {
            const chip = document.createElement("button");
            chip.className = `ssg-deck-chip ${state.letterbox_aspect === aspect ? "active" : ""}`;
            chip.style.padding = "2px 8px";
            chip.style.fontSize = "9px";
            chip.textContent = aspect;
            chip.addEventListener("click", () => {
                state.letterbox_aspect = aspect;
                renderGradedCanvas();
                captureCurrentToActiveSlot(state);
                commitSpitShineState(node, state);
                lbGroup.querySelectorAll(".ssg-deck-chip").forEach(b => b.classList.remove("active"));
                chip.classList.add("active");
            });
            lbGroup.appendChild(chip);
        });
        lbRow.appendChild(lbGroup);
        opticsCard.appendChild(lbRow);

        centerColumn.appendChild(opticsCard);
    }

    loadCalibrationSource();
    renderUnifiedCenterStage();
}

function configureSpitShineChassis(node) {
    if (!node) return;
    suppressDomManifest(node, ["deck_config", "lut_name", "bypass"]);
    configureStandardChassis(node, {
        id: "ssg_spit_shine_launcher_btn",
        label: "⚙ Advanced Settings",
        onClick: () => openSpitShineModal(node)
    }, CHASSIS_WIDTH_STANDARD);

    // ── Mount Node Face Telemetry Banner DOM Widget (Position 3, Guarded against re-mount) ──
    if (!node._domTelemetryMounted) {
        node._domTelemetryMounted = true;

        const telemContainer = document.createElement("div");
        telemContainer.className = "ssg-spit-telemetry-container";
        telemContainer.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.45); background: #0A0D13; color: #00E5FF;";
        telemContainer.textContent = "None";

        node._telemetryWidgetElements = {
            container: telemContainer,
            status: telemContainer
        };
        node._statusBanner = telemContainer;

        const telemetryDomWidget = node.addDOMWidget("ssg_spit_telemetry_widget", "custom", telemContainer, {
            hideOnZoom: false,
            serialize: false
        });

        telemetryDomWidget.computeSize = function (width) {
            return [width || CHASSIS_WIDTH_STANDARD, 38];
        };
    }

    node.updateTelemetryWidget = function () {
        if (!node._telemetryWidgetElements) return;
        const { container, status } = node._telemetryWidgetElements;
        const setBanner = (text, color, borderColor) => {
            status.textContent = text;
            container.title = text;
            container.style.color = color;
            container.style.borderColor = borderColor;
            container.style.background = "#0A0D13";
        };

        if (isNodeBypassed(node)) {
            setBanner("BYPASSED", AW_AMBER, "rgba(245, 158, 11, 0.45)");
            return;
        }

        const state = getNormalizedSpitShineState(node);
        const stageW = node.widgets?.find(x => x.name === "finishing_stage");
        const stageVal = String(stageW?.value ?? node._lastBackendStatus?.finishing_stage ?? "FINISH").toUpperCase();
        if (stageVal === "RAW") {
            setBanner("None", "#94A3B8", "rgba(148, 163, 184, 0.35)");
            return;
        }

        const activeChipId = state.active_chip || "";
        if (!activeChipId) {
            const hasActiveLut = Boolean(state.lut_name && state.lut_name !== "None" && Number(state.lut_intensity || 0) > 0.01);
            const hasDrift = hasActiveLut || Object.keys(SPIT_SHINE_CORE_DEFAULTS).some(k => {
                if (["bypass", "lut_name", "tile_size", "tile_overlap", "color_anchor_strength"].includes(k)) return false;
                if (state[k] === undefined) return false;
                const defVal = SPIT_SHINE_CORE_DEFAULTS[k];
                if (typeof defVal === "number") return Math.abs(Number(state[k]) - defVal) > 0.01;
                return String(state[k]) !== String(defVal);
            });
            if (hasDrift) {
                setBanner("Custom", AW_CYAN, "rgba(0, 229, 255, 0.45)");
            } else {
                setBanner("None", "#94A3B8", "rgba(148, 163, 184, 0.35)");
            }
            return;
        }
        const matchedPreset = MASTER_PHOTO_PRESETS.find(p => p.id === activeChipId);

        let isDrifted = false;
        if (matchedPreset) {
            for (const [k, v] of Object.entries(matchedPreset.patch)) {
                if (state[k] === undefined) continue;
                if (typeof v === "number") {
                    if (Math.abs(Number(state[k]) - v) > 0.01) {
                        isDrifted = true;
                        break;
                    }
                } else if (String(state[k]) !== String(v)) {
                    isDrifted = true;
                    break;
                }
            }
            const hasActiveLut = Boolean(state.lut_name && state.lut_name !== "None" && Number(state.lut_intensity || 0) > 0.01);
            if (!isDrifted && hasActiveLut) {
                isDrifted = true;
            }
        } else {
            isDrifted = true;
        }

        if (isDrifted) {
            setBanner("Custom", AW_CYAN, "rgba(0, 229, 255, 0.45)");
        } else if (activeChipId === "normal" || !matchedPreset) {
            setBanner("None", "#94A3B8", "rgba(148, 163, 184, 0.35)");
        } else {
            setBanner(matchedPreset.name, AW_EMERALD, "rgba(0, 255, 102, 0.45)");
        }
    };
    node.updateStatusBanner = node.updateTelemetryWidget;

    node.getHUDModeBadge = function () {
        const state = getNormalizedSpitShineState(node);
        const isBypassed = isNodeBypassed(node);
        const currentBank = state.active_slot || "A";
        const scaleW = node.widgets?.find(w => w.name === "target_scale");
        const scaleVal = scaleW ? scaleW.value : "2K";
        return [
            {
                type: "toggle",
                text: isBypassed ? "BYPASS" : "ACTIVE",
                color: isBypassed ? "#f59e0b" : AW_EMERALD,
                bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
                title: isBypassed 
                    ? "Spit Shine Bypassed. Image passes straight through un-graded. Click to activate." 
                    : "Spit Shine Active. Grading and super-res active. Click to bypass.",
                onToggle: () => {
                    const nextState = !isNodeBypassed(node);
                    setNodeBypassed(node, nextState);
                }
            },
            {
                type: "cycle",
                text: `${scaleVal}`,
                color: scaleVal === "OFF" ? "#64748b" : "#00e5ff",
                bgColor: scaleVal === "OFF" ? "rgba(100, 116, 139, 0.2)" : "rgba(0, 229, 255, 0.15)",
                title: "Target Resolution Scale (Click to cycle OFF -> 2K -> 4K -> 8K)",
                onCycle: () => {
                    if (!scaleW) return;
                    const cycleMap = { "OFF": "2K", "2K": "4K", "4K": "8K", "8K": "OFF", "MAX": "8K" };
                    scaleW.value = cycleMap[scaleW.value] || "2K";
                    if (scaleW.callback) scaleW.callback(scaleW.value);
                    broadcastSpitShineTelemetry(node);
                    node.updateTelemetryWidget();
                    if (node.graph) node.graph.setDirtyCanvas(true, true);
                }
            },
            {
                type: "toggle",
                text: currentBank,
                color: AW_CYAN,
                bgColor: "rgba(0, 229, 255, 0.15)",
                title: `Active Spit Shine Bank ${currentBank}. Click to cycle A-E.`,
                onToggle: async () => {
                    const letters = ["A", "B", "C", "D", "E"];
                    const nextIdx = (letters.indexOf(currentBank) + 1) % letters.length;
                    const nextBank = letters[nextIdx];
                    captureCurrentToActiveSlot(state);
                    applySlotToState(state, nextBank);
                    commitSpitShineState(node, state);
                    if (typeof window.SSG_updateHUDState === "function") {
                        window.SSG_updateHUDState(app);
                    }
                }
            }
        ];
    };

    node.syncBusLaneToConfig = () => {
        const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
        const sockNode = getSocketNodeForChannel(targetSocket);
        const state = getNormalizedSpitShineState(node);
        const lane = (sockNode?.properties?.bus_lane !== undefined)
            ? sockNode.properties.bus_lane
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
    if (socketWidget && !socketWidget._ssgBannerHooked) {
        const origCb = socketWidget.callback;
        socketWidget.callback = function (v) {
            if (origCb) origCb.apply(this, arguments);
            node.properties = node.properties || {};
            node.properties.target_socket = v;
            node.syncBusLaneToConfig();
            broadcastSpitShineTelemetry(node);
            if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
            applyHardBypassVisualState(node);
            if (window.SSG_updateHUDState) {
                window.SSG_updateHUDState(app);
            }
        };
        socketWidget._ssgBannerHooked = true;
    }

    for (const wName of ["target_scale", "finishing_stage", "upscale_model_name", "blend", "lut_name"]) {
        const w = node.widgets?.find(x => x.name === wName);
        if (w && !w._ssgSpitBannerHooked) {
            const origWcb = w.callback;
            w.callback = function () {
                if (origWcb) origWcb.apply(this, arguments);
                broadcastSpitShineTelemetry(node);
                if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
                if (!node._ssgHydratingDefaults && wName !== "blend") {
                    node._ssgUserEditedDefaults = true;
                    saveSpitShineModuleDefaults(node);
                }
            };
            w._ssgSpitBannerHooked = true;
        }
    }

    if (!node._ssgSpitConfigureHooked) {
        node._ssgSpitConfigureHooked = true;
        const origOnConfigure = node.onConfigure;
        node.onConfigure = function () {
            this._ssgLoadedFromGraph = true;
            if (origOnConfigure) origOnConfigure.apply(this, arguments);
        };
    }

    if (!node._ssgSpitBusHooked) {
        node._ssgSpitBusHooked = true;
        const onBusLaneSync = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
            if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                return;
            }
            if (e?.type === "ssg:bus_lane_updated") {
                if (e?.detail?.source !== "model_loader") return;
                const evtLane = e?.detail?.lane;
                if (evtLane !== undefined) {
                    const targetSock = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
                    const sockNode = getSocketNodeForChannel(targetSock);
                    const liveLane = sockNode?.properties?.bus_lane ?? 1;
                    if (evtLane !== liveLane) return;
                }
            }
            if (isHydratedEvt) {
                node._ssgSpitHydratedDone = true;
            }
            node.syncBusLaneToConfig();
            if (e?.type !== "ssg:bus_lane_updated") {
                broadcastSpitShineTelemetry(node);
            }
            if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
            applyHardBypassVisualState(node);
        };
        const onBackendSpitStatus = (e) => {
            const d = e?.detail;
            if (!d) return;
            if (d.node_id && String(d.node_id) !== String(node.id)) return;
            node._lastBackendStatus = d;
            if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
        };
        window.addEventListener("ssg:network_updated", onBusLaneSync);
        window.addEventListener("ssg:socket_lane_changed", onBusLaneSync);
        window.addEventListener("ssg:bus_sync_tick", onBusLaneSync);
        window.addEventListener("ssg:bus_lane_updated", onBusLaneSync);
        window.addEventListener("ssg:bus_lane_flushed", onBusLaneSync);
        window.addEventListener("ssg:hard_bypass_changed", onBusLaneSync);
        window.addEventListener("ssg:canvas_hydrated", onBusLaneSync);
        api.addEventListener("ssg_spit_shine_status", onBackendSpitStatus);

        const origOnRemoved = node.onRemoved;
        node.onRemoved = function () {
            window.removeEventListener("ssg:network_updated", onBusLaneSync);
            window.removeEventListener("ssg:socket_lane_changed", onBusLaneSync);
            window.removeEventListener("ssg:bus_sync_tick", onBusLaneSync);
            window.removeEventListener("ssg:bus_lane_updated", onBusLaneSync);
            window.removeEventListener("ssg:bus_lane_flushed", onBusLaneSync);
            window.removeEventListener("ssg:hard_bypass_changed", onBusLaneSync);
            window.removeEventListener("ssg:canvas_hydrated", onBusLaneSync);
            api.removeEventListener("ssg_spit_shine_status", onBackendSpitStatus);
            clearOwnedBusEntries(node, null);
            if (origOnRemoved) origOnRemoved.apply(this, arguments);
        };
    }
    node.syncBusLaneToConfig();

    const reorderWidgets = () => {
        if (!Array.isArray(node.widgets)) return;
        const sockW = node.widgets.find(w => w.name === "target_socket");
        const btnW = node.widgets.find(w => w.ssg_id === "ssg_spit_shine_launcher_btn" || w.ssg_id === "ssg_deck_btn");
        const telemW = node.widgets.find(w => w.name === "ssg_spit_telemetry_widget");

        const coreSet = new Set([sockW, btnW, telemW]);
        const visibleWidgets = [];
        const dataWidgets = [];

        node.widgets.forEach(w => {
            if (coreSet.has(w)) return;
            if (w.name === "deck_config" || w.name === "lut_name" || w.name === "bypass") {
                dataWidgets.push(w);
            } else {
                visibleWidgets.push(w);
            }
        });

        // Standardized Position 3 Top-Stack: target_socket -> Advanced Settings -> Telemetry Banner
        node.widgets = [sockW, btnW, telemW, ...visibleWidgets, ...dataWidgets].filter(Boolean);
    };

    node._ssgFactoryReset = async (opts = {}) => {
        const skipRemoteDefaults = Boolean(opts?.skipRemoteDefaults);
        const preserveBypass = Boolean(opts?.preserveBypass);
        node._ssgHydratingDefaults = true;
        try {
            const state = getNormalizedSpitShineState(node);
            const preservedBypass = Boolean(state.bypass);
            Object.assign(state, SPIT_SHINE_CORE_DEFAULTS);
            state.active_chip = "normal";
            state.color_anchor_override = false;
            state.bypass = preserveBypass ? preservedBypass : false;
            if (!preserveBypass) {
                node.properties = node.properties || {};
                node.properties.bypass = false;
                const bypassW = node.widgets?.find(w => w.name === "bypass");
                if (bypassW) bypassW.value = false;
            }
            const setW = (name, val) => {
                const w = node.widgets?.find(x => x.name === name);
                if (!w || val === undefined || val === null || val === "") return;
                const vals = w.options?.values;
                if (Array.isArray(vals) && vals.length > 0 && !vals.includes(val)) return;
                w.value = val;
            };
            setW("target_scale", SPIT_SHINE_PERSISTENT_DEFAULTS.target_scale);
            setW("finishing_stage", SPIT_SHINE_PERSISTENT_DEFAULTS.finishing_stage);
            setW("lut_name", SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name);
            const blendW = node.widgets?.find(w => w.name === "blend");
            if (blendW) blendW.value = 1.0;
            state.lut_name = SPIT_SHINE_PERSISTENT_DEFAULTS.lut_name;
            state.tile_size = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_size;
            state.tile_overlap = SPIT_SHINE_PERSISTENT_DEFAULTS.tile_overlap;
            if (!skipRemoteDefaults) {
                try {
                    const res = await fetch("/ssg/telemetry/module_defaults?module=spit_shine");
                    if (res.ok) {
                        const data = await res.json();
                        const defs = (data && typeof data === "object" && !Array.isArray(data))
                            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                            : {};
                        if (defs.upscale_model_name) setW("upscale_model_name", defs.upscale_model_name);
                        if (defs.target_scale) setW("target_scale", defs.target_scale);
                        if (defs.finishing_stage) setW("finishing_stage", defs.finishing_stage);
                        if (defs.lut_name !== undefined && defs.lut_name !== null) {
                            setW("lut_name", defs.lut_name);
                            state.lut_name = String(defs.lut_name);
                        }
                        if (defs.tile_size !== undefined && defs.tile_size !== null) {
                            state.tile_size = Number(defs.tile_size);
                        }
                        if (defs.tile_overlap !== undefined && defs.tile_overlap !== null) {
                            state.tile_overlap = Number(defs.tile_overlap);
                        }
                        if (defs.auto_select_upscaler !== undefined && defs.auto_select_upscaler !== null) {
                            state.auto_select_upscaler = Boolean(defs.auto_select_upscaler);
                        }
                    }
                } catch (_) {}
            }
            captureCurrentToActiveSlot(state);
            commitSpitShineState(node, state);
            if (typeof node._ssgSyncSpitShineModal === "function") {
                node._ssgSyncSpitShineModal();
            }
            broadcastSpitShineTelemetry(node);
            node.updateTelemetryWidget?.();
            applyHardBypassVisualState(node);
            node.setDirtyCanvas?.(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    };
    node._ssgMatrixReset = async () => {
        if (typeof node._ssgSyncSpitShineModal === "function") {
            node._ssgSyncSpitShineModal();
        }
        broadcastSpitShineTelemetry(node);
        node.updateTelemetryWidget?.();
        applyHardBypassVisualState(node);
        node.setDirtyCanvas?.(true, true);
    };
    reorderWidgets();
    setTimeout(reorderWidgets, 50);

    node.computeNaturalHeight = function () {
        let total = 32;
        (this.widgets || []).forEach(w => {
            if (w.hidden || w.options?.hidden || w.type === "hidden" || ["deck_config", "lut_name", "bypass"].includes(w.name)) return;
            if (typeof w.computeSize === "function") {
                total += (w.computeSize(CHASSIS_WIDTH_STANDARD)[1] || 24) + 4;
            } else {
                total += (w.height || 24) + 4;
            }
        });
        return total + 8;
    };

    node.computeSize = function () {
        const h = node.computeNaturalHeight ? node.computeNaturalHeight() : 230;
        return [CHASSIS_WIDTH_STANDARD, h];
    };

    node._ssgSpitHydratedDone = false;
    node.title = "SSG Spit Shine";
    if (!node.flags?.collapsed && typeof node.setSize === "function") {
        node.setSize(node.computeSize());
    }
    if (!isCanvasHydrating(node)) {
        setTimeout(() => {
            if (!node.graph || node._ssgSpitHydratedDone || isCanvasHydrating(node)) return;
            broadcastSpitShineTelemetry(node);
            node.updateTelemetryWidget();
            applyHardBypassVisualState(node);
        }, 150);

        node.setDirtyCanvas(true, true);
    }
}

app.registerExtension({
    name: "SSG.SpitShine.Deck",
    async nodeCreated(node) {
        if (node.type !== "SSGSpitShine" && node.comfyClass !== "SSGSpitShine") return;
        if (node._ssgLoadedFromGraph === undefined) node._ssgLoadedFromGraph = false;
        node._ssgUserEditedDefaults = false;
        configureSpitShineChassis(node);
        hydrateSpitShineModuleDefaults(node);
    },
    async loadedGraphNode(node) {
        if (node.type !== "SSGSpitShine" && node.comfyClass !== "SSGSpitShine") return;
        node._ssgLoadedFromGraph = true;
        configureSpitShineChassis(node);
    }
});
