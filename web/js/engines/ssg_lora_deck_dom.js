// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lora_deck_dom.js
// Status: Node-Face Deck Styles, Numeric Pill Drag/Wheel/Prompt Editor, Row Reorder & Stack Section DOM Builder
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import { AW_BLUE, AW_EMERALD, openElevatedPromptDialog } from "../ssg_module_ui.js";
import { getTaxonomySpec } from "../ssg_bus.js";
import {
    classifyFolderTier,
    getAvailableLoraList,
    openSearchableLoraMenu
} from "./ssg_lora_classifier.js";
import { openQuickHud, cloneLoraSlotSnapshot } from "./ssg_lora_inspector.js";
import {
    buildRegionalHeaderCapPill,
    isRegionalCharacterSlot,
    persistSlotWeightOverride
} from "./ssg_lora_cap_ui.js";

const AW_FAULT_RED = "#FF3333";
const AW_TEXT_MUTED = "#94A3B8";
const SSG_PINK_MISMATCH = "#f472b6";

export const SSG_STACK_COLORS = Object.freeze({
    global: {
        hex: AW_BLUE,
        rgb: "0, 229, 255",
        bannerBg: "rgba(0, 229, 255, 0.10)",
        bannerBorder: "rgba(0, 229, 255, 0.25)",
        dimHex: "rgba(0, 229, 255, 0.42)",
        dimBg: "rgba(0, 229, 255, 0.05)"
    },
    regional: {
        // Maid orchid-purple (from Mission Control desktop.css .term-title-overseer / .persona-maid)
        hex: "#e879f9",
        rgb: "217, 70, 239",
        bannerBg: "rgba(217, 70, 239, 0.12)",
        bannerBorder: "rgba(232, 121, 249, 0.34)",
        dimHex: "rgba(232, 121, 249, 0.42)",
        dimBg: "rgba(217, 70, 239, 0.05)"
    },
    detailer: {
        // Cool teal (non-red/orange/yellow substitute for Mission Control Artist rose #fb7185)
        hex: "#2dd4bf",
        rgb: "45, 212, 191",
        bannerBg: "rgba(45, 212, 191, 0.12)",
        bannerBorder: "rgba(45, 212, 191, 0.34)",
        dimHex: "rgba(45, 212, 191, 0.42)",
        dimBg: "rgba(45, 212, 191, 0.05)"
    }
});

export const SSG_LORA_SLOT_MIME = "application/x-ssg-lora-slot";

let _activeLoraDragPayload = null;
let _activeLoraDragSourceEl = null;

let _stylesInjected = false;

export function injectLoraDeckStyles() {
    if (_stylesInjected) return;
    _stylesInjected = true;
    const style = document.createElement("style");
    style.id = "ssg-lora-toolbox-deck-styles";
    style.textContent = `
        .ssg-dom-container {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
            font-size: 11px !important;
            color: #E2E8F0 !important;
            user-select: none !important;
            overflow: visible !important;
            padding: 2px 4px !important;
            width: 100% !important;
            box-sizing: border-box !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 6px !important;
        }
        .ssg-stack-section {
            display: flex !important;
            flex-direction: column !important;
            gap: 4px !important;
            border: 1px solid transparent !important;
            border-radius: 4px !important;
            padding: 3px !important;
            transition: border-color 0.15s ease, background 0.15s ease, box-shadow 0.15s ease !important;
        }
        .ssg-stack-section.ssg-section-drop-active {
            border: 1px solid ${AW_BLUE} !important;
            background: rgba(0, 229, 255, 0.08) !important;
            box-shadow: 0 0 10px rgba(0, 229, 255, 0.22), inset 0 0 8px rgba(0, 229, 255, 0.08) !important;
        }
        .ssg-stack-section.ssg-section-warn {
            border: 1px solid ${AW_FAULT_RED} !important;
            background: rgba(255, 51, 51, 0.06) !important;
        }
        .ssg-stack-section.ssg-section-dimmed {
            opacity: 0.45 !important;
            filter: grayscale(0.4) !important;
        }
        .ssg-dom-header {
            display: flex !important;
            align-items: center !important;
            height: 20px !important;
            padding: 0 4px !important;
            gap: 6px !important;
            border-bottom: 1px solid #1E293B !important;
            margin-bottom: 2px !important;
        }
        .ssg-section-banner {
            font-size: 9px !important;
            font-weight: 800 !important;
            letter-spacing: 0.6px !important;
            text-transform: uppercase !important;
            font-family: monospace !important;
            padding: 1px 4px !important;
            border-radius: 2px !important;
        }
        .ssg-banner-global {
            color: ${AW_BLUE} !important;
            background: rgba(0, 229, 255, 0.1) !important;
            border: 1px solid rgba(0, 229, 255, 0.25) !important;
        }
        .ssg-banner-regional {
            color: ${SSG_STACK_COLORS.regional.hex} !important;
            background: ${SSG_STACK_COLORS.regional.bannerBg} !important;
            border: 1px solid ${SSG_STACK_COLORS.regional.bannerBorder} !important;
        }
        .ssg-banner-detailer {
            color: ${SSG_STACK_COLORS.detailer.hex} !important;
            background: ${SSG_STACK_COLORS.detailer.bannerBg} !important;
            border: 1px solid ${SSG_STACK_COLORS.detailer.bannerBorder} !important;
        }
        .ssg-banner-warn {
            color: #FFFFFF !important;
            background: ${AW_FAULT_RED} !important;
            border: 1px solid ${AW_FAULT_RED} !important;
            animation: ssgPulseWarn 1.8s infinite ease-in-out !important;
        }
        @keyframes ssgPulseWarn {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.65; }
        }
        .ssg-dom-spacer {
            flex: 1 1 auto !important;
            min-width: 20px !important;
        }
        .ssg-dom-col-label {
            width: 44px !important;
            flex: 0 0 44px !important;
            text-align: center !important;
            font-weight: 700 !important;
            font-size: 9px !important;
            color: ${AW_BLUE} !important;
            letter-spacing: 0.5px !important;
            text-transform: uppercase !important;
            font-family: monospace !important;
        }
        .ssg-dom-row-stack {
            display: flex !important;
            flex-direction: column !important;
            gap: 3px !important;
        }
        .ssg-dom-row {
            position: relative !important;
            display: flex !important;
            align-items: center !important;
            height: 24px !important;
            min-height: 24px !important;
            max-height: 24px !important;
            padding: 0 6px !important;
            background: rgba(18, 24, 32, 0.88) !important;
            border: 1px solid rgba(30, 41, 59, 0.8) !important;
            border-radius: 4px !important;
            gap: 4px !important;
            transition: border-color 0.12s ease, background 0.12s ease, box-shadow 0.12s ease !important;
        }
        .ssg-dom-row:hover {
            border-color: ${AW_BLUE} !important;
            background: #1e293b !important;
        }
        .ssg-dom-row.ssg-row-disabled {
            opacity: 0.40 !important;
            border-color: rgba(30, 41, 59, 0.3) !important;
            background: rgba(11, 13, 16, 0.45) !important;
        }
        .ssg-dom-row.ssg-row-mismatch {
            border-color: rgba(244, 114, 182, 0.45) !important;
            background: rgba(244, 114, 182, 0.08) !important;
            box-shadow: 0 0 6px rgba(244, 114, 182, 0.15) !important;
        }
        .ssg-dom-row.ssg-row-mismatch:hover {
            border-color: ${SSG_PINK_MISMATCH} !important;
            background: rgba(244, 114, 182, 0.15) !important;
        }
        .ssg-dom-row.ssg-row-warn {
            border-color: ${AW_FAULT_RED} !important;
        }
        .ssg-dom-row.ssg-row-dragging {
            background: rgba(0, 229, 255, 0.14) !important;
            border: 1px dashed ${AW_BLUE} !important;
            opacity: 0.55 !important;
        }
        .ssg-dom-row.ssg-row-drop-target {
            border: 1px solid ${AW_BLUE} !important;
            background: rgba(0, 229, 255, 0.16) !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.35) !important;
        }
        .ssg-dom-row.ssg-row-drop-before::before {
            content: "" !important;
            position: absolute !important;
            left: 2px !important;
            right: 2px !important;
            top: -3px !important;
            height: 2px !important;
            background: ${AW_BLUE} !important;
            box-shadow: 0 0 6px ${AW_BLUE} !important;
            border-radius: 2px !important;
            pointer-events: none !important;
            z-index: 5 !important;
        }
        .ssg-dom-row.ssg-row-drop-after::after {
            content: "" !important;
            position: absolute !important;
            left: 2px !important;
            right: 2px !important;
            bottom: -3px !important;
            height: 2px !important;
            background: ${AW_BLUE} !important;
            box-shadow: 0 0 6px ${AW_BLUE} !important;
            border-radius: 2px !important;
            pointer-events: none !important;
            z-index: 5 !important;
        }
        .ssg-dom-grip {
            flex: 0 0 14px !important;
            text-align: center !important;
            cursor: grab !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: -1px !important;
            color: #64748B !important;
            line-height: 24px !important;
            user-select: none !important;
        }
        .ssg-dom-grip:hover {
            color: ${AW_BLUE} !important;
        }
        .ssg-dom-grip:active {
            cursor: grabbing !important;
        }
        .ssg-dom-grip.ssg-dom-grip-disabled {
            cursor: default !important;
            opacity: 0.25 !important;
            pointer-events: none !important;
        }
        .ssg-dom-mute {
            flex: 0 0 14px !important;
            height: 14px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            cursor: pointer !important;
        }
        .ssg-dom-mute-dot {
            width: 8px !important;
            height: 8px !important;
            border-radius: 50% !important;
            background: #475569 !important;
            transition: background 0.15s, box-shadow 0.15s !important;
        }
        .ssg-dom-mute-dot.ssg-dot-active {
            background: ${AW_EMERALD} !important;
            box-shadow: 0 0 5px ${AW_EMERALD} !important;
        }
        .ssg-dom-mute-dot.ssg-dot-empty {
            background: #334155 !important;
        }
        .ssg-dom-name-wrap {
            flex: 1 1 0 !important;
            min-width: 90px !important;
            display: flex !important;
            align-items: center !important;
            gap: 4px !important;
            overflow: hidden !important;
            cursor: pointer !important;
        }
        .ssg-dom-name-text {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
            font-size: 11px !important;
            font-family: 'Courier New', Courier, monospace !important;
            color: #d1d5db !important;
            font-weight: 500 !important;
        }
        .ssg-dom-row.ssg-row-mismatch .ssg-dom-name-text {
            color: #fbcfe8 !important;
        }
        .ssg-dom-name-wrap:hover .ssg-dom-name-text {
            color: ${AW_BLUE} !important;
        }
        .ssg-dom-info-btn {
            flex: 0 0 15px !important;
            height: 15px !important;
            border-radius: 50% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            font-family: serif !important;
            font-style: italic !important;
            color: #94A3B8 !important;
            background: rgba(255, 255, 255, 0.05) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            cursor: pointer !important;
            transition: color 0.15s, border-color 0.15s !important;
        }
        .ssg-dom-info-btn:hover {
            color: #FFFFFF !important;
            border-color: ${AW_BLUE} !important;
            background: rgba(0, 229, 255, 0.15) !important;
        }
        .ssg-dom-info-btn.ssg-has-civitai {
            color: ${AW_EMERALD} !important;
            border-color: rgba(0, 255, 102, 0.4) !important;
        }
        .ssg-dom-num-pill {
            flex: 0 0 44px !important;
            height: 18px !important;
            background: #0B0D10 !important;
            border: 1px solid rgba(0, 229, 255, 0.4) !important;
            border-radius: 3px !important;
            text-align: center !important;
            line-height: 18px !important;
            font-size: 10px !important;
            font-family: monospace !important;
            font-weight: 700 !important;
            color: #FFFFFF !important;
            cursor: ew-resize !important;
            overflow: hidden !important;
        }
        .ssg-dom-num-pill:hover {
            background: #161B22 !important;
            border-color: ${AW_BLUE} !important;
            box-shadow: 0 0 6px rgba(0, 229, 255, 0.25) !important;
        }
        .ssg-dom-del {
            flex: 0 0 16px !important;
            text-align: center !important;
            color: ${AW_FAULT_RED} !important;
            cursor: pointer !important;
            font-size: 11px !important;
            line-height: 24px !important;
        }
        .ssg-dom-del:hover {
            color: #FF6666 !important;
            font-weight: 700 !important;
        }
        .ssg-dom-add-btn {
            display: block !important;
            width: 100% !important;
            height: 22px !important;
            line-height: 20px !important;
            margin: 4px 0 2px 0 !important;
            padding: 0 !important;
            border-radius: 4px !important;
            font-size: 10px !important;
            font-weight: 600 !important;
            text-align: center !important;
            cursor: pointer !important;
            transition: background 0.12s, border-color 0.12s !important;
        }
        .ssg-btn-global {
            background: rgba(0, 229, 255, 0.06) !important;
            border: 1px dashed rgba(0, 229, 255, 0.3) !important;
            color: ${AW_BLUE} !important;
        }
        .ssg-btn-global:hover {
            background: rgba(0, 229, 255, 0.14) !important;
            border-color: ${AW_BLUE} !important;
            color: #FFFFFF !important;
        }
        .ssg-btn-regional {
            background: rgba(${SSG_STACK_COLORS.regional.rgb}, 0.06) !important;
            border: 1px dashed rgba(${SSG_STACK_COLORS.regional.rgb}, 0.34) !important;
            color: ${SSG_STACK_COLORS.regional.hex} !important;
        }
        .ssg-btn-regional:hover {
            background: rgba(${SSG_STACK_COLORS.regional.rgb}, 0.16) !important;
            border-color: ${SSG_STACK_COLORS.regional.hex} !important;
            color: #FFFFFF !important;
        }
        .ssg-btn-detailer {
            background: rgba(${SSG_STACK_COLORS.detailer.rgb}, 0.06) !important;
            border: 1px dashed rgba(${SSG_STACK_COLORS.detailer.rgb}, 0.34) !important;
            color: ${SSG_STACK_COLORS.detailer.hex} !important;
        }
        .ssg-btn-detailer:hover {
            background: rgba(${SSG_STACK_COLORS.detailer.rgb}, 0.16) !important;
            border-color: ${SSG_STACK_COLORS.detailer.hex} !important;
            color: #FFFFFF !important;
        }
        .ssg-quick-hud {
            position: fixed !important;
            width: 330px !important;
            background: #0B0D10 !important;
            border: 1px solid ${AW_BLUE} !important;
            border-radius: 6px !important;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.85), 0 0 12px rgba(0, 229, 255, 0.3) !important;
            z-index: 100220 !important;
            display: flex !important;
            flex-direction: column !important;
            overflow: hidden !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
        }
        .ssg-hud-hero {
            width: 100% !important;
            height: 180px !important;
            background: #040608 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            overflow: hidden !important;
            position: relative !important;
        }
        .ssg-hud-hero img, .ssg-hud-hero video {
            max-width: 100% !important;
            max-height: 100% !important;
            object-fit: contain !important;
        }
        .ssg-hud-close {
            position: absolute !important;
            top: 6px !important;
            right: 6px !important;
            width: 20px !important;
            height: 20px !important;
            border-radius: 50% !important;
            background: rgba(11, 13, 16, 0.8) !important;
            border: 1px solid #1E293B !important;
            color: #FFFFFF !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            cursor: pointer !important;
            font-size: 11px !important;
            line-height: 1 !important;
        }
        .ssg-hud-close:hover {
            background: ${AW_FAULT_RED} !important;
            border-color: ${AW_FAULT_RED} !important;
        }
        .ssg-hud-body {
            padding: 10px !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 8px !important;
        }
        .ssg-hud-title-wrap {
            display: flex !important;
            justify-content: space-between !important;
            align-items: flex-start !important;
            gap: 8px !important;
        }
        .ssg-hud-name {
            font-size: 12px !important;
            font-weight: 700 !important;
            color: #FFFFFF !important;
            word-break: break-word !important;
        }
        .ssg-hud-meta-row {
            display: flex !important;
            gap: 6px !important;
            align-items: center !important;
            font-size: 10px !important;
            color: ${AW_TEXT_MUTED} !important;
        }
        .ssg-hud-civ-btn {
            background: rgba(0, 229, 255, 0.12) !important;
            border: 1px solid ${AW_BLUE} !important;
            color: #FFFFFF !important;
            border-radius: 3px !important;
            padding: 2px 6px !important;
            font-size: 9px !important;
            cursor: pointer !important;
            text-decoration: none !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 3px !important;
        }
        .ssg-hud-civ-btn:hover {
            background: ${AW_BLUE} !important;
            color: #0B0D10 !important;
        }
        .ssg-trigger-toolbar {
            display: flex !important;
            justify-content: space-between !important;
            align-items: center !important;
            gap: 6px !important;
            margin-bottom: 2px !important;
        }
        .ssg-trigger-toolbar-btns {
            display: flex !important;
            gap: 4px !important;
        }
        .ssg-hud-tag-cloud {
            display: flex !important;
            flex-wrap: wrap !important;
            gap: 4px !important;
            max-height: 110px !important;
            overflow-y: auto !important;
            background: #07090C !important;
            border: 1px solid #1E293B !important;
            border-radius: 4px !important;
            padding: 6px !important;
        }
        .ssg-hud-tag-cloud.ssg-modal-tag-cloud {
            max-height: 260px !important;
            gap: 5px !important;
            padding: 8px !important;
        }
        .ssg-hud-tag-chip {
            background: rgba(30, 41, 59, 0.6) !important;
            border: 1px solid #334155 !important;
            color: #94A3B8 !important;
            font-size: 9px !important;
            border-radius: 3px !important;
            padding: 2px 6px !important;
            cursor: pointer !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 3px !important;
            transition: all 0.12s ease !important;
        }
        .ssg-hud-tag-chip.ssg-chip-raw-filtered {
            background: rgba(15, 23, 42, 0.55) !important;
            border-style: dashed !important;
            border-color: #334155 !important;
            color: #64748B !important;
        }
        .ssg-hud-tag-chip.ssg-chip-raw-filtered:hover {
            border-style: solid !important;
            border-color: #64748B !important;
            color: #E2E8F0 !important;
        }
        .ssg-hud-tag-chip.ssg-chip-raw-filtered.ssg-chip-selected {
            border-style: solid !important;
        }
        .ssg-hud-tag-chip.ssg-chip-author-tag:not(.ssg-primary-anchor):not(.ssg-chip-selected) {
            border-color: rgba(56, 189, 248, 0.45) !important;
            color: #CBD5E1 !important;
        }
        .ssg-hud-tag-chip.ssg-chip-bonus-tag:not(.ssg-primary-anchor):not(.ssg-chip-selected) {
            border-style: dashed !important;
            border-color: rgba(0, 225, 255, 0.45) !important;
            color: #93C5FD !important;
        }
        /* Split Modal Sidebar Stack Sections */
        .ssg-deck-sidebar.ssg-lora-nav-rail {
            display: flex !important;
            flex-direction: column !important;
            overflow: hidden !important;
            gap: 8px !important;
            min-height: 0 !important;
        }
        .ssg-lora-nav-sections {
            flex: 1 1 0 !important;
            min-height: 0 !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 8px !important;
            overflow: hidden !important;
        }
        .ssg-lora-nav-section {
            display: flex !important;
            flex-direction: column !important;
            min-height: 68px !important;
            overflow: hidden !important;
            border-radius: 6px !important;
            background: #090C10 !important;
            border: 1px solid #1E293B !important;
            box-sizing: border-box !important;
        }
        .ssg-lora-nav-section.ssg-nav-global {
            border-color: rgba(0, 229, 255, 0.28) !important;
            border-left: 2px solid ${AW_BLUE} !important;
        }
        .ssg-lora-nav-section.ssg-nav-regional {
            border-color: rgba(${SSG_STACK_COLORS.regional.rgb}, 0.28) !important;
            border-left: 2px solid ${SSG_STACK_COLORS.regional.hex} !important;
        }
        .ssg-lora-nav-section.ssg-nav-detailer {
            border-color: rgba(${SSG_STACK_COLORS.detailer.rgb}, 0.32) !important;
            border-left: 2px solid ${SSG_STACK_COLORS.detailer.hex} !important;
        }
        .ssg-lora-nav-section-header {
            flex: 0 0 auto !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 5px 8px !important;
            font-size: 9px !important;
            font-weight: 800 !important;
            font-family: monospace !important;
            letter-spacing: 0.6px !important;
            text-transform: uppercase !important;
            background: rgba(15, 23, 42, 0.75) !important;
            border-bottom: 1px solid #1E293B !important;
        }
        .ssg-lora-nav-section.ssg-nav-global .ssg-lora-nav-section-header {
            color: ${AW_BLUE} !important;
        }
        .ssg-lora-nav-section.ssg-nav-regional .ssg-lora-nav-section-header {
            color: ${SSG_STACK_COLORS.regional.hex} !important;
        }
        .ssg-lora-nav-section.ssg-nav-detailer .ssg-lora-nav-section-header {
            color: ${SSG_STACK_COLORS.detailer.hex} !important;
        }
        .ssg-lora-nav-section-count {
            font-size: 9px !important;
            font-family: monospace !important;
            padding: 0 5px !important;
            border-radius: 8px !important;
            background: rgba(255, 255, 255, 0.08) !important;
            color: #CBD5E1 !important;
        }
        .ssg-lora-nav-section-list {
            flex: 1 1 auto !important;
            min-height: 0 !important;
            overflow-y: auto !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 3px !important;
            padding: 4px !important;
        }
        .ssg-lora-nav-section-list .ssg-deck-tab-btn {
            flex: 0 0 auto !important;
            padding: 7px 9px !important;
            font-size: 11px !important;
        }
        .ssg-hud-tag-chip:hover {
            border-color: #64748B !important;
            color: #FFFFFF !important;
        }
        .ssg-hud-tag-chip.ssg-chip-selected {
            background: rgba(0, 229, 255, 0.22) !important;
            border-color: ${AW_BLUE} !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        .ssg-hud-tag-chip.ssg-primary-anchor {
            border-color: rgba(0, 255, 102, 0.4) !important;
        }
        .ssg-hud-tag-chip.ssg-primary-anchor.ssg-chip-selected {
            background: rgba(0, 255, 102, 0.2) !important;
            border-color: ${AW_EMERALD} !important;
            color: ${AW_EMERALD} !important;
            font-weight: 700 !important;
        }
        .ssg-hud-tag-chip.ssg-physical-core {
            border-color: rgba(0, 225, 255, 0.55) !important;
            color: #A5F3FC !important;
        }
        .ssg-hud-tag-chip.ssg-physical-secondary {
            border-color: rgba(245, 158, 11, 0.5) !important;
            color: #FDE68A !important;
        }
        .ssg-hud-tag-chip.ssg-physical-core.ssg-chip-selected,
        .ssg-hud-tag-chip.ssg-physical-secondary.ssg-chip-selected {
            background: rgba(0, 225, 255, 0.24) !important;
            border-color: ${AW_BLUE} !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        .ssg-phys-toggle {
            font-size: 9px !important;
            opacity: 0.7 !important;
            margin-left: 2px !important;
            cursor: pointer !important;
        }
        .ssg-phys-toggle:hover {
            opacity: 1 !important;
        }
        /* Native Position-Anchored Searchable Popup Styles */
        .ssg-popup-backdrop {
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 100120 !important;
            background: transparent !important;
        }
        .ssg-popup-menu {
            position: fixed !important;
            width: 280px !important;
            max-height: 420px !important;
            background: #0d1117 !important;
            border: 1px solid #242c37 !important;
            border-radius: 4px !important;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.9), 0 0 0 1px rgba(0, 229, 255, 0.25) !important;
            z-index: 100125 !important;
            display: flex !important;
            flex-direction: column !important;
            overflow: hidden !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
            user-select: none !important;
        }
        .ssg-popup-search-box {
            padding: 6px !important;
            background: #161b22 !important;
            border-bottom: 1px solid #1e293b !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 4px !important;
            flex-shrink: 0 !important;
        }
        .ssg-popup-search-input {
            width: 100% !important;
            background: #0d1117 !important;
            border: 1px solid #242c37 !important;
            border-radius: 3px !important;
            color: #ffffff !important;
            font-family: monospace !important;
            font-size: 11px !important;
            padding: 4px 6px !important;
            outline: none !important;
            box-sizing: border-box !important;
            transition: border-color 0.12s ease !important;
        }
        .ssg-popup-search-input:focus {
            border-color: ${AW_BLUE} !important;
        }
        .ssg-popup-scope-indicator {
            font-size: 9px !important;
            font-family: monospace !important;
            color: #64748b !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
        }
        .ssg-popup-scope-reset {
            color: #f43f5e !important;
            cursor: pointer !important;
            font-weight: bold !important;
        }
        .ssg-popup-scope-reset:hover {
            color: #ff6482 !important;
        }
        .ssg-popup-list {
            flex: 1 1 auto !important;
            overflow-y: auto !important;
            padding: 4px 0 !important;
            display: flex !important;
            flex-direction: column !important;
        }
        .ssg-popup-item {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 6px !important;
            padding: 5px 8px !important;
            font-size: 11px !important;
            color: #d1d5db !important;
            cursor: pointer !important;
            transition: background 0.1s ease, color 0.1s ease !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
        }
        .ssg-popup-item-label {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }
        .ssg-variant-badge {
            display: inline-flex;
            align-items: center;
            padding: 1px 5px;
            border-radius: 3px;
            font-size: 8.5px;
            font-weight: 700;
            font-family: monospace;
            letter-spacing: 0.35px;
            line-height: 1.2;
            flex-shrink: 0;
            white-space: nowrap;
            box-sizing: border-box;
        }
        .ssg-hud-variant-advisory {
            padding: 6px 8px !important;
            border-radius: 4px !important;
            background: rgba(245, 158, 11, 0.12) !important;
            border: 1px solid rgba(245, 158, 11, 0.45) !important;
            color: #FBBF24 !important;
            font-size: 10px !important;
            line-height: 1.35 !important;
        }
        .ssg-popup-item:hover {
            background: #1e293b !important;
            color: #ffffff !important;
        }
        .ssg-popup-item.ssg-item-folder {
            color: #93c5fd !important;
            font-weight: 600 !important;
        }
        .ssg-popup-item.ssg-item-incompatible {
            color: #64748b !important;
            border-top: 1px solid #1e293b !important;
            margin-top: 3px !important;
        }
        .ssg-popup-arrow {
            font-size: 9px !important;
            color: #64748b !important;
        }
    `;
    document.head.appendChild(style);
}

export function setupNumericPillDrag(pillEl, key, rowIdx, nodeRef, stackType) {
    pillEl.draggable = false;
    pillEl.addEventListener("mousedown", (e) => {
        e.stopPropagation();
    });
    pillEl.addEventListener("dragstart", (e) => {
        e.preventDefault();
        e.stopPropagation();
    });
    pillEl.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        e.stopPropagation();

        const startX = e.clientX;
        const loras = nodeRef.loraCore?.getLorasByStackType(stackType);
        const slot = loras?.[rowIdx];
        if (!slot) return;

        const startVal = Number(slot[key] !== undefined ? slot[key] : (key === "str" ? slot.model_weight : 1.0));
        let moved = false;

        pillEl.setPointerCapture(e.pointerId);

        const onMove = (me) => {
            const deltaX = me.clientX - startX;
            if (Math.abs(deltaX) > 2) moved = true;
            if (moved) {
                let newVal = startVal + (deltaX * 0.01);
                newVal = Math.round(newVal * 20) / 20;
                newVal = Math.max(-20.0, Math.min(20.0, newVal));
                pillEl.textContent = newVal.toFixed(2);
                pillEl.innerText = newVal.toFixed(2);
                slot[key] = newVal;
                slot._manualWeight = true;
                slot.manual_weight = true;
                slot._autoRegionalCapWeight = false;
                if (key === "str") slot.model_weight = newVal;
                if (key === "clip") slot.clip_weight = newVal;
                nodeRef.loraCore.commitState();
            }
        };

        const onUp = (ue) => {
            pillEl.releasePointerCapture(ue.pointerId);
            pillEl.removeEventListener("pointermove", onMove);
            pillEl.removeEventListener("pointerup", onUp);

            if (moved) {
                if (stackType === "regional" && isRegionalCharacterSlot(slot)) {
                    persistSlotWeightOverride(slot);
                }
            } else {
                const currentVal = slot[key] !== undefined ? slot[key] : (key === "str" ? slot.model_weight : 1.0);
                openElevatedPromptDialog({
                    title: `Set ${key.toUpperCase()} Weight`,
                    label: `Enter ${key.toUpperCase()} (-20.0 to 20.0):`,
                    defaultValue: Number(currentVal).toFixed(2),
                    placeholder: "1.00",
                    confirmText: "Apply",
                    onConfirm: (v) => {
                        const parsed = parseFloat(v);
                        if (!isNaN(parsed)) {
                            const clamped = Math.max(-20.0, Math.min(20.0, Math.round(parsed * 20) / 20));
                            slot[key] = clamped;
                            slot._manualWeight = true;
                            slot.manual_weight = true;
                            slot._autoRegionalCapWeight = false;
                            if (key === "str") slot.model_weight = clamped;
                            if (key === "clip") slot.clip_weight = clamped;
                            if (stackType === "regional" && isRegionalCharacterSlot(slot)) {
                                persistSlotWeightOverride(slot);
                            }
                            pillEl.textContent = clamped.toFixed(2);
                            pillEl.innerText = clamped.toFixed(2);
                            void pillEl.offsetHeight;
                            pillEl.dispatchEvent(new Event("change", { bubbles: true }));
                            nodeRef.loraCore.commitState();
                            if (typeof nodeRef.rebuildDomRows === "function") {
                                nodeRef.rebuildDomRows();
                            }
                            if (typeof nodeRef.setDirtyCanvas === "function") {
                                nodeRef.setDirtyCanvas(true, true);
                            }
                            if (app.canvas?.setDirty) {
                                app.canvas.setDirty(true, true);
                            }
                        }
                    }
                });
            }
        };

        pillEl.addEventListener("pointermove", onMove);
        pillEl.addEventListener("pointerup", onUp);
    });

    pillEl.addEventListener("wheel", (e) => {
        e.preventDefault();
        e.stopPropagation();
        const loras = nodeRef.loraCore?.getLorasByStackType(stackType);
        const slot = loras?.[rowIdx];
        if (!slot) return;

        const delta = e.deltaY < 0 ? 0.05 : -0.05;
        const currentVal = Number(slot[key] !== undefined ? slot[key] : (key === "str" ? slot.model_weight : 1.0));
        const newVal = Math.max(-20.0, Math.min(20.0, Math.round((currentVal + delta) * 20) / 20));

        slot[key] = newVal;
        slot._manualWeight = true;
        slot.manual_weight = true;
        slot._autoRegionalCapWeight = false;
        if (key === "str") slot.model_weight = newVal;
        if (key === "clip") slot.clip_weight = newVal;
        if (stackType === "regional" && isRegionalCharacterSlot(slot)) {
            persistSlotWeightOverride(slot);
        }
        pillEl.textContent = newVal.toFixed(2);
        pillEl.innerText = newVal.toFixed(2);
        nodeRef.loraCore.commitState();
    }, { passive: false });
}

function clearRowDropHighlights() {
    if (typeof document === "undefined") return;
    document.querySelectorAll(".ssg-row-drop-before, .ssg-row-drop-after, .ssg-row-drop-target").forEach((el) => {
        el.classList.remove("ssg-row-drop-before", "ssg-row-drop-after", "ssg-row-drop-target");
        delete el.dataset.ssgDropPos;
    });
}

function clearSectionDropHighlights(exceptSection = null) {
    if (typeof document === "undefined") return;
    document.querySelectorAll(".ssg-section-drop-active").forEach((el) => {
        if (el !== exceptSection) el.classList.remove("ssg-section-drop-active");
    });
}

export function clearAllLoraDropHighlights() {
    clearRowDropHighlights();
    clearSectionDropHighlights(null);
    if (_activeLoraDragSourceEl) {
        _activeLoraDragSourceEl.classList.remove("ssg-row-dragging");
    }
}

function hasLoraSlotDrag(e) {
    if (_activeLoraDragPayload) return true;
    const types = e?.dataTransfer?.types;
    if (!types) return false;
    try {
        return Array.from(types).includes(SSG_LORA_SLOT_MIME);
    } catch (_) {
        return false;
    }
}

function readLoraSlotPayload(e) {
    const dt = e?.dataTransfer;
    if (dt) {
        try {
            const rawMime = dt.getData(SSG_LORA_SLOT_MIME);
            if (rawMime) {
                const parsed = JSON.parse(rawMime);
                if (parsed && parsed.slotData && parsed.slotData.name && parsed.slotData.name !== "None") {
                    return parsed;
                }
            }
        } catch (_) { }
        try {
            const rawText = dt.getData("text/plain");
            if (rawText && rawText.startsWith("{")) {
                const parsed = JSON.parse(rawText);
                if (parsed && parsed.__ssg_lora_slot__ && parsed.slotData && parsed.slotData.name && parsed.slotData.name !== "None") {
                    return parsed;
                }
            }
        } catch (_) { }
    }
    if (_activeLoraDragPayload && _activeLoraDragPayload.slotData?.name && _activeLoraDragPayload.slotData.name !== "None") {
        try {
            return JSON.parse(JSON.stringify(_activeLoraDragPayload));
        } catch (_) {
            return _activeLoraDragPayload;
        }
    }
    return null;
}

export function setupStackSectionDropTarget(sectionEl, nodeRef, stackType) {
    sectionEl.dataset.ssgStackType = stackType;

    sectionEl.addEventListener("dragenter", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        if (e.dataTransfer) {
            e.dataTransfer.dropEffect = (e.ctrlKey || e.metaKey) ? "copy" : "move";
        }
        clearSectionDropHighlights(sectionEl);
        sectionEl.classList.add("ssg-section-drop-active");
    });

    sectionEl.addEventListener("dragover", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        if (e.dataTransfer) {
            e.dataTransfer.dropEffect = (e.ctrlKey || e.metaKey) ? "copy" : "move";
        }
        clearRowDropHighlights();
        clearSectionDropHighlights(sectionEl);
        sectionEl.classList.add("ssg-section-drop-active");
    });

    sectionEl.addEventListener("dragleave", (e) => {
        if (!sectionEl.contains(e.relatedTarget)) {
            sectionEl.classList.remove("ssg-section-drop-active");
        }
    });

    sectionEl.addEventListener("drop", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        const payload = readLoraSlotPayload(e);
        const isCopy = Boolean(e.ctrlKey || e.metaKey);
        clearAllLoraDropHighlights();
        _activeLoraDragPayload = null;
        _activeLoraDragSourceEl = null;

        if (payload && typeof nodeRef?.loraCore?.receiveSlotDrop === "function") {
            nodeRef.loraCore.receiveSlotDrop(
                payload,
                { targetStack: stackType, targetIndex: null, dropPosition: "into" },
                { copy: isCopy }
            );
        }
    });
}

export function setupRowDragAndDrop(gripEl, rowEl, sectionEl, rowIdx, nodeRef, stackType, slot) {
    const isPopulated = Boolean(slot && slot.name && slot.name !== "None");
    rowEl.draggable = isPopulated;
    rowEl.setAttribute("draggable", isPopulated ? "true" : "false");
    rowEl.dataset.ssgStackType = stackType;
    rowEl.dataset.ssgSlotIndex = String(rowIdx);

    const stopBubble = (e) => { e.stopPropagation(); };
    rowEl.addEventListener("pointerdown", stopBubble);
    rowEl.addEventListener("mousedown", stopBubble);
    gripEl.addEventListener("pointerdown", stopBubble);
    gripEl.addEventListener("mousedown", stopBubble);

    if (isPopulated) {
        let dragBlockedByControl = false;
        const markControlBlock = (e) => {
            const t = e.target;
            dragBlockedByControl = Boolean(
                t && typeof t.closest === "function"
                && t.closest(".ssg-dom-num-pill, .ssg-dom-mute, .ssg-dom-info-btn, .ssg-dom-del, input, button")
            );
        };
        rowEl.addEventListener("pointerdown", markControlBlock, true);
        rowEl.addEventListener("mousedown", markControlBlock, true);

        rowEl.addEventListener("dragstart", (e) => {
            if (dragBlockedByControl) {
                dragBlockedByControl = false;
                e.preventDefault();
                e.stopPropagation();
                return;
            }
            e.stopPropagation();
            const liveLoras = nodeRef.loraCore?.getLorasByStackType(stackType);
            const liveSlot = liveLoras?.[rowIdx] || slot;
            if (!liveSlot || !liveSlot.name || liveSlot.name === "None") {
                e.preventDefault();
                return;
            }

            const payload = {
                sourceNodeId: nodeRef.id,
                sourceStack: stackType,
                sourceIndex: rowIdx,
                sourceSlotId: liveSlot.id || null,
                slotData: cloneLoraSlotSnapshot(liveSlot)
            };

            _activeLoraDragPayload = payload;
            _activeLoraDragSourceEl = rowEl;

            if (e.dataTransfer) {
                e.dataTransfer.effectAllowed = "copyMove";
                try { e.dataTransfer.setData(SSG_LORA_SLOT_MIME, JSON.stringify(payload)); } catch (_) { }
                try { e.dataTransfer.setData("text/plain", JSON.stringify(Object.assign({ __ssg_lora_slot__: true }, payload))); } catch (_) { }
            }
            rowEl.classList.add("ssg-row-dragging");
        });

        rowEl.addEventListener("dragend", (e) => {
            e.stopPropagation();
            dragBlockedByControl = false;
            rowEl.classList.remove("ssg-row-dragging");
            _activeLoraDragPayload = null;
            _activeLoraDragSourceEl = null;
            clearAllLoraDropHighlights();
        });
    } else {
        rowEl.addEventListener("dragstart", (e) => {
            e.preventDefault();
            e.stopPropagation();
        });
    }

    rowEl.addEventListener("dragenter", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        if (e.dataTransfer) e.dataTransfer.dropEffect = (e.ctrlKey || e.metaKey) ? "copy" : "move";
        clearSectionDropHighlights(sectionEl);
        if (sectionEl) sectionEl.classList.add("ssg-section-drop-active");
    });

    rowEl.addEventListener("dragover", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        if (e.dataTransfer) e.dataTransfer.dropEffect = (e.ctrlKey || e.metaKey) ? "copy" : "move";

        clearSectionDropHighlights(sectionEl);
        if (sectionEl) sectionEl.classList.add("ssg-section-drop-active");
        clearRowDropHighlights();

        if (!isPopulated) {
            rowEl.dataset.ssgDropPos = "into";
            rowEl.classList.add("ssg-row-drop-target");
        } else {
            const rect = rowEl.getBoundingClientRect();
            const isTopHalf = rect.height > 0 ? ((e.clientY - rect.top) < (rect.height / 2)) : true;
            rowEl.dataset.ssgDropPos = isTopHalf ? "before" : "after";
            rowEl.classList.add(isTopHalf ? "ssg-row-drop-before" : "ssg-row-drop-after");
        }
    });

    rowEl.addEventListener("dragleave", (e) => {
        if (!rowEl.contains(e.relatedTarget)) {
            rowEl.classList.remove("ssg-row-drop-before", "ssg-row-drop-after", "ssg-row-drop-target");
            delete rowEl.dataset.ssgDropPos;
        }
    });

    rowEl.addEventListener("drop", (e) => {
        if (!hasLoraSlotDrag(e)) return;
        e.preventDefault();
        e.stopPropagation();
        const payload = readLoraSlotPayload(e);
        const dropPos = rowEl.dataset.ssgDropPos || (!isPopulated ? "into" : "before");
        const isCopy = Boolean(e.ctrlKey || e.metaKey);
        clearAllLoraDropHighlights();
        _activeLoraDragPayload = null;
        _activeLoraDragSourceEl = null;

        if (payload && typeof nodeRef?.loraCore?.receiveSlotDrop === "function") {
            nodeRef.loraCore.receiveSlotDrop(
                payload,
                { targetStack: stackType, targetIndex: rowIdx, dropPosition: dropPos },
                { copy: isCopy }
            );
        }
    });
}

export function setupRowDragReorder(gripEl, rowEl, rowIdx, nodeRef, stackType, sectionEl = null, slot = null) {
    const resolvedSection = sectionEl || rowEl?.closest?.(".ssg-stack-section") || rowEl?.parentElement;
    const resolvedSlot = slot || nodeRef?.loraCore?.getLorasByStackType?.(stackType)?.[rowIdx] || null;
    setupRowDragAndDrop(gripEl, rowEl, resolvedSection, rowIdx, nodeRef, stackType, resolvedSlot);
}

export function buildLoraStackSection(node, stackType, isWired, isWarning, isDimmed = false) {
    injectLoraDeckStyles();
    const section = document.createElement("div");
    section.className = `ssg-stack-section ${isDimmed ? "ssg-section-dimmed" : ""}`.trim();
    if (isDimmed) {
        section.style.opacity = "0.45";
        section.style.filter = "grayscale(0.4)";
    }
    setupStackSectionDropTarget(section, node, stackType);

    const header = document.createElement("div");
    header.className = "ssg-dom-header";

    const badge = document.createElement("span");
    if (stackType === "detailer") {
        badge.className = "ssg-section-banner ssg-banner-detailer";
        badge.textContent = isDimmed ? "DETAILER STACK (BYPASSED)" : "DETAILER STACK";
        badge.title = isDimmed
            ? "SSG Catfishin' is module-bypassed. Saved Detailer LoRAs will activate when Catfishin' is engaged."
            : "Isolated Detailer LoRAs routed strictly to SSG Catfishin' crops (Pass 0 untouched).";
    } else if (stackType === "regional") {
        badge.className = "ssg-section-banner ssg-banner-regional";
        badge.textContent = isDimmed ? "REGIONAL STACK (BYPASSED)" : "REGIONAL STACK";
        if (isDimmed) {
            badge.title = "SSG Lip Service is module-bypassed. Saved Regional LoRAs will activate when Lip Service is engaged.";
        }
    } else {
        badge.className = "ssg-section-banner ssg-banner-global";
        badge.textContent = "GLOBAL STACK";
    }
    header.appendChild(badge);

    const activeArchForCols = node.loraCore?.resolveActiveArchitecture() || "unfiltered";
    const lorasForHeader = node.loraCore?.getLorasByStackType(stackType) || [];
    if (stackType === "regional") {
        const capPill = buildRegionalHeaderCapPill(node, activeArchForCols, lorasForHeader);
        if (capPill) {
            header.appendChild(capPill);
        }
    }

    const spacer = document.createElement("div");
    spacer.className = "ssg-dom-spacer";
    header.appendChild(spacer);

    const activeSpecForCols = activeArchForCols === "unfiltered" ? null : getTaxonomySpec(activeArchForCols);
    const activeLoraKeyForCols = (activeSpecForCols?.target_lora_key || activeArchForCols || "").toLowerCase();
    const isLtxMultiModal = stackType !== "detailer"
        && activeArchForCols !== "unfiltered"
        && (activeLoraKeyForCols === "ltxv" || activeArchForCols.toLowerCase().includes("ltx"))
        && !Boolean(node.loraCore?.state?.force_single_strength);

    const cols = isLtxMultiModal
        ? [
            { key: "str", label: "VID" },
            { key: "clip", label: "CLIP" },
            { key: "v2a", label: "V2A" },
            { key: "aud", label: "AUD" },
            { key: "a2v", label: "A2V" },
            { key: "oth", label: "OTH" }
        ]
        : [
            { key: "str", label: "STR" },
            { key: "clip", label: "CLIP" }
        ];

    cols.forEach(col => {
        const lbl = document.createElement("span");
        lbl.className = "ssg-dom-col-label";
        lbl.textContent = col.label;
        header.appendChild(lbl);
    });

    const delSpacer = document.createElement("span");
    delSpacer.style.flex = "0 0 16px";
    header.appendChild(delSpacer);
    section.appendChild(header);

    const rowsStack = document.createElement("div");
    rowsStack.className = "ssg-dom-row-stack";

    const loras = node.loraCore?.getLorasByStackType(stackType);
    const activeArch = node.loraCore?.resolveActiveArchitecture() || "unfiltered";

    (loras || []).forEach((slot, idx) => {
        let isMismatch = false;
        if (slot.name && slot.name !== "None") {
            const normalizedPath = slot.name.replace(/\\/g, "/");
            const tier = classifyFolderTier(normalizedPath, activeArch, slot.base_model);
            isMismatch = (tier === "incompatible");
        }

        const rowEl = document.createElement("div");
        rowEl.className = `ssg-dom-row ${!slot.enabled ? "ssg-row-disabled" : ""} ${isMismatch ? "ssg-row-mismatch" : ""}`;
        if (isMismatch) {
            rowEl.title = `Architecture Mismatch: LoRA may be incompatible with active model [${activeArch.toUpperCase()}]`;
        }

        const isPopulated = Boolean(slot.name && slot.name !== "None");
        const grip = document.createElement("span");
        grip.className = `ssg-dom-grip ${isPopulated ? "" : "ssg-dom-grip-disabled"}`.trim();
        grip.textContent = "⋮⋮";
        grip.title = isPopulated
            ? "Drag to reorder, move across stacks/nodes (Ctrl+Drag to clone)"
            : "Empty slot (drop target)";
        setupRowDragAndDrop(grip, rowEl, section, idx, node, stackType, slot);
        rowEl.appendChild(grip);

        const mute = document.createElement("span");
        mute.className = "ssg-dom-mute";
        const dot = document.createElement("span");
        dot.className = `ssg-dom-mute-dot ${slot.name === "None" ? "ssg-dot-empty" : (slot.enabled ? "ssg-dot-active" : "")}`;
        mute.appendChild(dot);
        mute.addEventListener("click", (e) => {
            e.stopPropagation();
            slot.enabled = !slot.enabled;
            dot.className = `ssg-dom-mute-dot ${slot.name === "None" ? "ssg-dot-empty" : (slot.enabled ? "ssg-dot-active" : "")}`;
            rowEl.classList.toggle("ssg-row-disabled", !slot.enabled);
            if (stackType === "regional") {
                node.loraCore?.rebalanceRegionalWeights?.();
            }
            node.loraCore.commitState();
            if (stackType === "regional" && typeof node.rebuildDomRows === "function") {
                node.rebuildDomRows();
            }
            if (stackType === "regional" && node.loraCore?.modalElement?.isConnected) {
                node.loraCore.renderActiveTabContent();
            }
        });
        rowEl.appendChild(mute);

        const nameWrap = document.createElement("div");
        nameWrap.className = "ssg-dom-name-wrap";
        const nameText = document.createElement("span");
        nameText.className = "ssg-dom-name-text";
        nameText.textContent = slot.name && slot.name !== "None"
            ? slot.name.split(/[/\\]/).pop().replace(/\.[^/.]+$/, "")
            : "[Load LoRA]";
        nameWrap.appendChild(nameText);

        nameWrap.addEventListener("click", (e) => {
            e.stopPropagation();
            getAvailableLoraList().then(availableFiles => {
                const liveArch = node.loraCore?.resolveActiveArchitecture() || "unfiltered";
                openSearchableLoraMenu(
                    e,
                    availableFiles,
                    liveArch,
                    (chosenPath) => {
                        node.loraCore.updateSlotModel(stackType, idx, chosenPath);
                    },
                    {
                        currentLoraPath: slot.name,
                        hostNode: node
                    }
                );
            });
        });
        rowEl.appendChild(nameWrap);

        if (slot.name && slot.name !== "None") {
            const infoBtn = document.createElement("button");
            infoBtn.className = `ssg-dom-info-btn ${slot.civitai_id ? "ssg-has-civitai" : ""}`;
            infoBtn.innerHTML = "i";
            infoBtn.title = "View Quick-HUD Card";
            infoBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                openQuickHud(e, slot, node);
            });
            rowEl.appendChild(infoBtn);
        }

        cols.forEach(col => {
            const pill = document.createElement("span");
            pill.className = "ssg-dom-num-pill";
            let val = slot[col.key];
            if (val === undefined) {
                val = (col.key === "clip") ? 1.0 : Number(slot.str ?? slot.model_weight ?? 1.0);
                slot[col.key] = val;
            }
            pill.textContent = Number(val).toFixed(2);
            pill.innerText = Number(val).toFixed(2);
            setupNumericPillDrag(pill, col.key, idx, node, stackType);
            rowEl.appendChild(pill);
        });

        const del = document.createElement("span");
        del.className = "ssg-dom-del";
        del.innerHTML = "✖";
        del.title = "Remove Slot";
        del.addEventListener("click", (e) => {
            e.stopPropagation();
            node.loraCore.removeLoraSlot(stackType, idx);
        });
        rowEl.appendChild(del);

        rowsStack.appendChild(rowEl);
    });

    section.appendChild(rowsStack);

    const addBtn = document.createElement("button");
    addBtn.className = `ssg-dom-add-btn ${stackType === "detailer" ? "ssg-btn-detailer" : (stackType === "regional" ? "ssg-btn-regional" : "ssg-btn-global")}`;
    addBtn.textContent = stackType === "detailer"
        ? "+ Add Detailer LoRA Slot"
        : (stackType === "regional" ? "+ Add Region LoRA Slot" : "+ Add Global LoRA Slot");
    addBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        node.loraCore.addLoraSlot(stackType, "None");
    });
    section.appendChild(addBtn);

    return section;
}
