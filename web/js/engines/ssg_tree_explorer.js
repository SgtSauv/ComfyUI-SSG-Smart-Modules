// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_tree_explorer.js
// Status: Elevated Z-Index Tree Browser, Deep Path Parsing, Filter Search, Scoped Subtree Directory Traversal, Self-Contained Alienware CSS, & Inline Numeric Slider/Badge Binding
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import {
    createVariantBadgeElement,
    sniffModelArchitecture,
    resolveModelVariantBadge,
    getTaxonomySpec,
    ensureModelMatrixLoaded
} from "../ssg_bus.js";

export const AW_BLUE = "#00E5FF";
export const AW_EMERALD = "#00FF66";
const TREE_STYLE_ID = "ssg-tree-explorer-styles";

export function ensureTreeExplorerStyles() {
    if (document.getElementById(TREE_STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = TREE_STYLE_ID;
    style.textContent = `
        .ssg-tree-explorer-modal {
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            background: rgba(4, 6, 8, 0.88) !important;
            backdrop-filter: blur(8px) !important;
            z-index: 100200 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 72px 16px 16px 16px !important;
            user-select: none !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
            box-sizing: border-box !important;
        }
        .ssg-tree-explorer-box {
            width: 680px !important;
            max-width: 92vw !important;
            height: 580px !important;
            max-height: calc(100vh - 88px) !important;
            background: #0d1117 !important;
            border: 1px solid #1e293b !important;
            border-radius: 6px !important;
            box-shadow: 0 16px 48px rgba(0, 0, 0, 0.95), 0 0 0 1px rgba(0, 229, 255, 0.35) !important;
            display: flex !important;
            flex-direction: column !important;
            overflow: hidden !important;
            box-sizing: border-box !important;
        }
        .ssg-tree-header {
            height: 44px !important;
            background: #161b22 !important;
            border-bottom: 1px solid #1e293b !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 0 14px !important;
            flex-shrink: 0 !important;
            box-sizing: border-box !important;
        }
        .ssg-tree-title {
            font-size: 12px !important;
            font-weight: 700 !important;
            color: #ffffff !important;
            letter-spacing: 0.05em !important;
            text-transform: uppercase !important;
            display: flex !important;
            align-items: center !important;
            gap: 8px !important;
        }
        .ssg-tree-title-tag {
            font-size: 9px !important;
            font-family: monospace !important;
            padding: 2px 6px !important;
            border-radius: 3px !important;
            background: rgba(0, 229, 255, 0.12) !important;
            color: ${AW_BLUE} !important;
            border: 1px solid rgba(0, 229, 255, 0.35) !important;
        }
        .ssg-tree-close-btn {
            background: transparent !important;
            border: none !important;
            color: #64748b !important;
            font-size: 16px !important;
            font-weight: 700 !important;
            cursor: pointer !important;
            padding: 2px 6px !important;
            border-radius: 4px !important;
            transition: all 0.15s ease !important;
        }
        .ssg-tree-close-btn:hover {
            color: #f43f5e !important;
            background: rgba(244, 63, 94, 0.1) !important;
        }
        .ssg-tree-search-bar {
            padding: 8px 12px !important;
            background: #0d1117 !important;
            border-bottom: 1px solid #1e293b !important;
            flex-shrink: 0 !important;
            box-sizing: border-box !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 6px !important;
        }
        .ssg-tree-scope-strip {
            display: flex !important;
            align-items: center !important;
            gap: 6px !important;
            font-family: monospace !important;
            font-size: 10px !important;
            color: #94a3b8 !important;
        }
        .ssg-tree-scope-pill {
            display: inline-flex !important;
            align-items: center !important;
            gap: 5px !important;
            padding: 2px 8px !important;
            border-radius: 3px !important;
            background: rgba(0, 229, 255, 0.12) !important;
            color: ${AW_BLUE} !important;
            border: 1px solid rgba(0, 229, 255, 0.35) !important;
            max-width: 480px !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }
        .ssg-tree-search-input {
            width: 100% !important;
            background: #161b22 !important;
            border: 1px solid #242c37 !important;
            border-radius: 4px !important;
            color: #ffffff !important;
            font-size: 11px !important;
            padding: 7px 10px !important;
            outline: none !important;
            box-sizing: border-box !important;
            font-family: monospace !important;
            transition: border-color 0.15s !important;
        }
        .ssg-tree-search-input:focus {
            border-color: ${AW_BLUE} !important;
        }
        .ssg-tree-viewport {
            flex: 1 !important;
            overflow-y: auto !important;
            padding: 8px 12px !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 2px !important;
            box-sizing: border-box !important;
        }
        .ssg-tree-folder-row {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 4px 6px !important;
            cursor: pointer !important;
            border-radius: 3px !important;
            font-weight: 600 !important;
            font-size: 11px !important;
            color: #93c5fd !important;
            transition: background 0.1s !important;
        }
        .ssg-tree-folder-row:hover {
            background: #161b22 !important;
        }
        .ssg-tree-folder-left {
            display: flex !important;
            align-items: center !important;
            gap: 6px !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }
        .ssg-tree-folder-caret {
            font-size: 9px !important;
            width: 12px !important;
            color: #64748b !important;
            display: inline-block !important;
        }
        .ssg-tree-info-btn {
            flex: 0 0 16px !important;
            width: 16px !important;
            height: 16px !important;
            border-radius: 50% !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            font-family: Georgia, serif !important;
            font-style: italic !important;
            color: #94A3B8 !important;
            background: rgba(255, 255, 255, 0.05) !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            cursor: pointer !important;
            padding: 0 !important;
            line-height: 1 !important;
            transition: color 0.14s ease, border-color 0.14s ease, background 0.14s ease !important;
        }
        .ssg-tree-info-btn:hover {
            color: #FFFFFF !important;
            border-color: ${AW_BLUE} !important;
            background: rgba(0, 229, 255, 0.18) !important;
        }
        .ssg-tree-info-btn.ssg-has-civitai {
            color: ${AW_EMERALD} !important;
            border-color: rgba(0, 255, 102, 0.45) !important;
        }
        .ssg-tree-file-row.ssg-tree-active-row {
            background: rgba(0, 229, 255, 0.14) !important;
            border: 1px solid rgba(0, 229, 255, 0.55) !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        .ssg-tree-tier-header {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 5px 8px !important;
            margin-top: 6px !important;
            border-radius: 4px !important;
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 800 !important;
            letter-spacing: 0.06em !important;
            text-transform: uppercase !important;
            cursor: pointer !important;
            background: rgba(15, 23, 42, 0.72) !important;
            border: 1px solid #1e293b !important;
            color: #94a3b8 !important;
        }
        .ssg-tree-tier-header.tier-direct {
            color: ${AW_BLUE} !important;
            border-color: rgba(0, 229, 255, 0.35) !important;
            border-left: 3px solid ${AW_BLUE} !important;
        }
        .ssg-tree-tier-header.tier-compatible {
            color: ${AW_EMERALD} !important;
            border-color: rgba(0, 255, 102, 0.32) !important;
            border-left: 3px solid ${AW_EMERALD} !important;
        }
        .ssg-tree-tier-header.tier-incompatible {
            color: #94a3b8 !important;
            border-color: rgba(100, 116, 139, 0.35) !important;
            border-left: 3px solid #64748b !important;
        }
        .ssg-tree-tier-content {
            display: none;
            flex-direction: column !important;
            gap: 2px !important;
            padding: 3px 0 4px 6px !important;
        }
        .ssg-tree-tier-content.open {
            display: flex !important;
        }
        .ssg-tree-folder-content {
            margin-left: 16px !important;
            border-left: 1px dashed #242c37 !important;
            padding-left: 6px !important;
            display: none;
            flex-direction: column !important;
            gap: 2px !important;
        }
        .ssg-tree-folder-content.open {
            display: flex !important;
        }
        .ssg-tree-file-row {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: 4px 8px !important;
            cursor: pointer !important;
            border-radius: 3px !important;
            font-size: 11px !important;
            color: #d1d5db !important;
            transition: background 0.1s, color 0.1s !important;
        }
        .ssg-tree-file-row:hover {
            background: #1e293b !important;
            color: #ffffff !important;
        }
        .ssg-tree-file-row.ssg-highlight-blue {
            color: ${AW_BLUE} !important;
            font-weight: 600 !important;
        }
        .ssg-tree-file-row.ssg-highlight-emerald {
            color: ${AW_EMERALD} !important;
            font-weight: 600 !important;
        }
        .ssg-tree-badge-match {
            font-size: 9px !important;
            font-weight: 700 !important;
            font-family: monospace !important;
            padding: 1px 5px !important;
            border-radius: 3px !important;
            background: rgba(0, 229, 255, 0.15) !important;
            color: ${AW_BLUE} !important;
            border: 1px solid rgba(0, 229, 255, 0.35) !important;
        }
        .ssg-tree-badge-match.emerald {
            background: rgba(0, 255, 102, 0.15) !important;
            color: ${AW_EMERALD} !important;
            border-color: rgba(0, 255, 102, 0.35) !important;
        }
        .ssg-tree-file-row.ssg-warning-amber {
            color: #fbbf24 !important;
            opacity: 0.72 !important;
        }
        .ssg-tree-badge-warning {
            font-size: 9px !important;
            font-weight: 700 !important;
            font-family: monospace !important;
            padding: 1px 5px !important;
            border-radius: 3px !important;
            background: rgba(245, 158, 11, 0.14) !important;
            color: #fbbf24 !important;
            border: 1px solid rgba(245, 158, 11, 0.45) !important;
            flex-shrink: 0 !important;
        }
        .ssg-tree-badges-right {
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
            flex-shrink: 0 !important;
            margin-left: 8px !important;
        }
        .ssg-tree-explorer-box.ssg-tree-has-preview { width: 920px !important; }
        .ssg-tree-body-split { flex: 1 !important; min-height: 0 !important; display: flex !important; overflow: hidden !important; }
        .ssg-tree-preview-pane {
            width: 278px !important; flex-shrink: 0 !important; background: #090c11 !important;
            border-left: 1px solid #1e293b !important; display: flex !important; flex-direction: column !important;
            overflow-y: auto !important; padding: 10px !important; gap: 8px !important; box-sizing: border-box !important;
        }
        .ssg-tree-preview-hero {
            width: 100% !important; aspect-ratio: 3 / 4 !important; max-height: 245px !important;
            background: #05070b !important; border: 1px solid #1e293b !important; border-radius: 5px !important;
            overflow: hidden !important; display: flex !important; align-items: center !important;
            justify-content: center !important; color: #64748b !important; font-size: 10px !important; font-style: italic !important;
        }
        .ssg-tree-preview-hero img, .ssg-tree-preview-hero video { width: 100% !important; height: 100% !important; object-fit: contain !important; display: block !important; }
        .ssg-tree-preview-title { font-size: 11.5px !important; font-weight: 700 !important; color: #f8fafc !important; word-break: break-word !important; line-height: 1.3 !important; }
        .ssg-tree-preview-path { font-size: 9.5px !important; color: #64748b !important; font-family: monospace !important; word-break: break-all !important; }
        .ssg-tree-preview-meta { display: grid !important; grid-template-columns: 74px 1fr !important; gap: 3px 6px !important; font-size: 10px !important; font-family: monospace !important; }
        .ssg-tree-preview-tags { display: flex !important; flex-wrap: wrap !important; gap: 4px !important; }
        .ssg-tree-preview-tag {
            padding: 1px 5px !important; border-radius: 3px !important; background: rgba(0, 229, 255, 0.1) !important;
            border: 1px solid rgba(0, 229, 255, 0.3) !important; color: ${AW_BLUE} !important; font-size: 9px !important; font-family: monospace !important;
        }
        .ssg-tree-preview-desc {
            max-height: 92px !important; overflow-y: auto !important; padding: 6px !important;
            background: #06090e !important; border: 1px solid #1e293b !important; border-radius: 4px !important;
            font-size: 9.5px !important; color: #94a3b8 !important; line-height: 1.4 !important;
        }
        .ssg-tree-file-row.ssg-tree-staged-row {
            background: rgba(0, 229, 255, 0.16) !important;
            border: 1px solid rgba(0, 229, 255, 0.65) !important;
            color: #ffffff !important;
            font-weight: 600 !important;
        }
        .ssg-tree-footer {
            height: 46px !important;
            background: #161b22 !important;
            border-top: 1px solid #1e293b !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 12px !important;
            padding: 0 14px !important;
            flex-shrink: 0 !important;
            box-sizing: border-box !important;
        }
        .ssg-tree-footer-selection {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            font-family: monospace !important;
            font-size: 10.5px !important;
            color: #94a3b8 !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }
        .ssg-tree-footer-selection.has-value {
            color: #e2e8f0 !important;
        }
        .ssg-tree-footer-actions {
            display: inline-flex !important;
            align-items: center !important;
            gap: 8px !important;
            flex-shrink: 0 !important;
        }
        .ssg-tree-btn-cancel {
            background: #1e293b !important;
            border: 1px solid #334155 !important;
            color: #cbd5e1 !important;
            font-size: 11px !important;
            font-weight: 600 !important;
            padding: 6px 14px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease !important;
        }
        .ssg-tree-btn-cancel:hover {
            background: #334155 !important;
            color: #ffffff !important;
        }
        .ssg-tree-btn-ok {
            background: rgba(0, 229, 255, 0.18) !important;
            border: 1px solid ${AW_BLUE} !important;
            color: ${AW_BLUE} !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.03em !important;
            padding: 6px 16px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            box-shadow: 0 0 12px rgba(0, 229, 255, 0.22) !important;
            transition: background 0.15s ease, color 0.15s ease, box-shadow 0.15s ease, opacity 0.15s ease !important;
        }
        .ssg-tree-btn-ok:hover:not(:disabled) {
            background: ${AW_BLUE} !important;
            color: #040608 !important;
            box-shadow: 0 0 16px rgba(0, 229, 255, 0.45) !important;
        }
        .ssg-tree-btn-ok:disabled {
            opacity: 0.38 !important;
            cursor: not-allowed !important;
            box-shadow: none !important;
        }
        .ssg-inline-tree {
            display: flex !important; flex-direction: column !important; gap: 2px !important; overflow-y: auto !important;
            padding: 4px !important; background: #070a0f !important; border: 1px solid #1e293b !important;
            border-radius: 4px !important; box-sizing: border-box !important;
        }
        .ssg-inline-tree-folder-row {
            display: flex !important; align-items: center !important; gap: 6px !important; padding: 3px 6px !important;
            border-radius: 3px !important; cursor: pointer !important; font-size: 10.5px !important; font-weight: 700 !important;
            color: #93c5fd !important; user-select: none !important;
        }
        .ssg-inline-tree-folder-row:hover { background: #131a26 !important; }
        .ssg-inline-tree-count {
            margin-left: auto !important; font-size: 9px !important; font-family: monospace !important;
            padding: 1px 5px !important; border-radius: 999px !important; background: #111827 !important;
            border: 1px solid #263447 !important; color: #94a3b8 !important; flex-shrink: 0 !important;
        }
        .ssg-inline-tree-count.has-sel { border-color: rgba(0, 229, 255, 0.55) !important; color: ${AW_BLUE} !important; background: rgba(0, 229, 255, 0.12) !important; }
        .ssg-inline-tree-children {
            margin-left: 14px !important; border-left: 1px dashed #242c37 !important; padding-left: 6px !important;
            display: flex !important; flex-direction: column !important; gap: 2px !important;
        }
        .ssg-inline-tree-item {
            display: flex !important; align-items: center !important; gap: 6px !important; padding: 3px 6px !important;
            border-radius: 3px !important; background: #0d121b !important; border: 1px solid transparent !important;
            cursor: pointer !important; font-size: 10.5px !important; color: #e2e8f0 !important; user-select: none !important;
        }
        .ssg-inline-tree-item:hover { border-color: rgba(0, 229, 255, 0.4) !important; background: #131b28 !important; }
        .ssg-inline-tree-item.selected { border-color: ${AW_BLUE} !important; background: rgba(0, 229, 255, 0.1) !important; }
        .ssg-inline-tree-item.disabled { opacity: 0.42 !important; cursor: not-allowed !important; }
        .ssg-tree-mini-thumb {
            width: 20px !important; height: 20px !important; border-radius: 3px !important; object-fit: cover !important;
            flex-shrink: 0 !important; border: 1px solid #263447 !important; background: #05070b !important;
        }
        .ssg-tree-pref-card {
            display: flex !important; flex-direction: column !important; gap: 5px !important;
            padding: 8px 10px !important; border-radius: 5px !important;
            background: #0d131d !important; border: 1px solid #243247 !important;
            transition: border-color 0.15s ease, background 0.15s ease, box-shadow 0.15s ease !important;
        }
        .ssg-tree-pref-card.is-preferred {
            background: rgba(0, 229, 255, 0.12) !important;
            border-color: ${AW_BLUE} !important;
            box-shadow: 0 0 12px rgba(0, 229, 255, 0.2) !important;
        }
        .ssg-tree-pref-card.is-limit-hit {
            border-color: rgba(245, 158, 11, 0.65) !important;
        }
        .ssg-tree-pref-toggle-row {
            display: flex !important; align-items: center !important; justify-content: space-between !important;
            gap: 8px !important; cursor: pointer !important; user-select: none !important;
        }
        .ssg-tree-pref-toggle-left {
            display: flex !important; align-items: center !important; gap: 8px !important; min-width: 0 !important;
        }
        .ssg-tree-pref-checkbox {
            width: 16px !important; height: 16px !important; margin: 0 !important;
            accent-color: ${AW_BLUE} !important; cursor: pointer !important; flex-shrink: 0 !important;
        }
        .ssg-tree-pref-toggle-label {
            font-size: 11px !important; font-weight: 700 !important; color: #f1f5f9 !important;
            line-height: 1.25 !important;
        }
        .ssg-tree-pref-count-pill {
            font-size: 9.5px !important; font-family: monospace !important; font-weight: 800 !important;
            padding: 2px 6px !important; border-radius: 999px !important; flex-shrink: 0 !important;
            background: rgba(0, 229, 255, 0.12) !important; color: ${AW_BLUE} !important;
            border: 1px solid rgba(0, 229, 255, 0.4) !important;
        }
        .ssg-tree-pref-feedback {
            font-size: 9.5px !important; line-height: 1.35 !important; color: #fbbf24 !important;
            font-family: monospace !important;
        }
        .ssg-tree-pref-picks-bar {
            display: flex !important; align-items: center !important; flex-wrap: wrap !important;
            gap: 5px !important; padding-top: 2px !important;
        }
        .ssg-tree-pref-chip {
            display: inline-flex !important; align-items: center !important; gap: 4px !important;
            max-width: 190px !important; padding: 2px 6px !important; border-radius: 4px !important;
            background: rgba(0, 229, 255, 0.11) !important; border: 1px solid rgba(0, 229, 255, 0.4) !important;
            color: #e0f9ff !important; font-size: 9.5px !important; font-family: monospace !important;
            cursor: pointer !important;
        }
        .ssg-tree-pref-chip:hover {
            background: rgba(0, 229, 255, 0.2) !important; border-color: ${AW_BLUE} !important;
        }
        .ssg-tree-pref-chip-name {
            overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important;
        }
        .ssg-tree-pref-chip-rm {
            background: transparent !important; border: none !important; color: #94a3b8 !important;
            font-size: 11px !important; font-weight: 800 !important; line-height: 1 !important;
            padding: 0 2px !important; cursor: pointer !important; flex-shrink: 0 !important;
        }
        .ssg-tree-pref-chip-rm:hover { color: #fca5a5 !important; }
        .ssg-tree-pref-clear-btn {
            margin-left: auto !important; padding: 2px 8px !important; border-radius: 4px !important;
            background: rgba(239, 68, 68, 0.12) !important; border: 1px solid rgba(239, 68, 68, 0.42) !important;
            color: #fca5a5 !important; font-size: 9.5px !important; font-weight: 700 !important;
            cursor: pointer !important; flex-shrink: 0 !important;
        }
        .ssg-tree-pref-clear-btn:hover { background: rgba(239, 68, 68, 0.25) !important; color: #ffffff !important; }
        .ssg-tree-pref-check-badge {
            font-size: 9.5px !important; font-weight: 800 !important; font-family: monospace !important;
            padding: 1px 5px !important; border-radius: 3px !important; flex-shrink: 0 !important;
            background: rgba(0, 229, 255, 0.18) !important; color: ${AW_BLUE} !important;
            border: 1px solid rgba(0, 229, 255, 0.55) !important;
        }
        .ssg-tree-folder-pref-pill {
            font-size: 9px !important; font-family: monospace !important; font-weight: 700 !important;
            padding: 1px 6px !important; border-radius: 999px !important; flex-shrink: 0 !important;
            background: #111827 !important; border: 1px solid #263447 !important; color: #94a3b8 !important;
        }
        .ssg-tree-folder-pref-pill.has-pref {
            background: rgba(0, 229, 255, 0.14) !important; border-color: rgba(0, 229, 255, 0.5) !important;
            color: ${AW_BLUE} !important;
        }
    `;
    document.head.appendChild(style);
}

export function attachInlineNumericEditor(valSpan, slider, onCommit, isPixel = false) {
    valSpan.title = "Double-click to enter value manually";
    valSpan.addEventListener("dblclick", (e) => {
        e.stopPropagation();
        const currentVal = parseFloat(slider.value);
        const input = document.createElement("input");
        input.type = "number";
        input.className = "ssg-deck-inline-num-input";
        input.value = isPixel ? currentVal : currentVal.toFixed(slider.step && String(slider.step).includes(".") ? 2 : 0);
        input.min = slider.min;
        input.max = slider.max;
        input.step = slider.step || "0.05";
        const parent = valSpan.parentNode;
        parent.replaceChild(input, valSpan);
        input.focus();
        input.select();
        let committed = false;
        function commitValue() {
            if (committed) return;
            committed = true;
            let entered = parseFloat(input.value);
            if (isNaN(entered)) entered = currentVal;
            const min = parseFloat(slider.min);
            const max = parseFloat(slider.max);
            entered = Math.max(min, Math.min(max, entered));
            slider.value = entered;
            valSpan.textContent = isPixel ? `${entered}px` : (slider.step && String(slider.step).includes(".") ? entered.toFixed(2) : entered);
            if (parent.contains(input)) {
                parent.replaceChild(valSpan, input);
            }
            onCommit(entered);
        }
        input.addEventListener("keydown", (evt) => {
            if (evt.key === "Enter") {
                commitValue();
            } else if (evt.key === "Escape") {
                committed = true;
                if (parent.contains(input)) {
                    parent.replaceChild(valSpan, input);
                }
            }
            evt.stopPropagation();
        });
        input.addEventListener("blur", commitValue);
    });
}

export function renderTreePreviewPane(previewPane, fullPath, fileName, meta, variantBadgeCheck, getPreviewUrl, extraOptions = null) {
    if (!previewPane) return;
    previewPane.innerHTML = "";
    if (!fullPath) {
        const hint = document.createElement("div");
        hint.style.cssText = "color:#64748b;font-size:10.5px;text-align:center;margin:auto 0;line-height:1.5;";
        hint.textContent = extraOptions?.emptyHint || "Click any file to inspect its preview media, architecture badge, and sidecar metadata.";
        previewPane.appendChild(hint);
        return;
    }
    const hero = document.createElement("div");
    hero.className = "ssg-tree-preview-hero";
    const heroUrl = meta?.hero_preview_url || (getPreviewUrl ? getPreviewUrl(fullPath, fileName) : null);
    if (heroUrl) {
        let decodedLow = String(heroUrl).toLowerCase();
        try { decodedLow = decodeURIComponent(decodedLow).toLowerCase(); } catch (_) { }
        if (decodedLow.includes(".mp4") || decodedLow.includes(".webm")) {
            const v = document.createElement("video");
            v.src = heroUrl; v.autoplay = true; v.loop = true; v.muted = true; v.playsInline = true;
            hero.appendChild(v);
        } else {
            const img = document.createElement("img");
            img.src = heroUrl;
            img.alt = fileName || fullPath;
            img.onerror = () => { hero.textContent = "No preview media on disk"; };
            hero.appendChild(img);
        }
    } else {
        hero.textContent = meta === undefined ? "Loading preview..." : "No preview media on disk";
    }
    previewPane.appendChild(hero);

    const prefToggle = extraOptions && typeof extraOptions === "object" ? extraOptions.preferenceToggle : null;
    if (prefToggle && typeof prefToggle.onToggle === "function") {
        const isPref = Boolean(prefToggle.checked);
        const count = Number(prefToggle.count || 0);
        const maxItems = Number(prefToggle.maxItems || 8);
        const famLabel = String(prefToggle.familyLabel || "").trim();
        const isAtCap = !isPref && count >= maxItems;
        const card = document.createElement("div");
        card.className = `ssg-tree-pref-card${isPref ? " is-preferred" : ""}${prefToggle.feedback ? " is-limit-hit" : ""}`;

        const row = document.createElement("label");
        row.className = "ssg-tree-pref-toggle-row";
        const left = document.createElement("span");
        left.className = "ssg-tree-pref-toggle-left";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.className = "ssg-tree-pref-checkbox";
        cb.checked = isPref;
        cb.disabled = Boolean(prefToggle.busy);
        const lbl = document.createElement("span");
        lbl.className = "ssg-tree-pref-toggle-label";
        lbl.textContent = prefToggle.label || "Preferred for Matrix Sweep";
        left.append(cb, lbl);

        const pill = document.createElement("span");
        pill.className = "ssg-tree-pref-count-pill";
        pill.textContent = `${count}/${maxItems}`;
        if (famLabel) pill.title = `${count} of ${maxItems} preferred for ${famLabel}`;

        row.append(left, pill);
        cb.addEventListener("change", (e) => {
            e.stopPropagation();
            prefToggle.onToggle(cb.checked);
        });
        card.appendChild(row);

        const limitMsg = famLabel
            ? `Max ${maxItems} preferred Character LoRAs reached for ${famLabel}.`
            : `Max ${maxItems} preferred Character LoRAs reached — uncheck one to add another.`;
        const fbText = prefToggle.feedback || (isAtCap ? limitMsg : "");
        if (fbText) {
            const fb = document.createElement("div");
            fb.className = "ssg-tree-pref-feedback";
            fb.textContent = fbText;
            card.appendChild(fb);
        }
        previewPane.appendChild(card);
    }

    const titleDiv = document.createElement("div");
    titleDiv.className = "ssg-tree-preview-title";
    titleDiv.textContent = meta?.display_name || (fileName || fullPath).replace(/\.[^/.]+$/, "");
    previewPane.appendChild(titleDiv);

    const pathDiv = document.createElement("div");
    pathDiv.className = "ssg-tree-preview-path";
    pathDiv.textContent = fullPath;
    previewPane.appendChild(pathDiv);

    const badgeRow = document.createElement("div");
    badgeRow.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:5px;";
    const vTag = variantBadgeCheck ? variantBadgeCheck(fullPath, fileName) : null;
    if (vTag) {
        const vEl = createVariantBadgeElement(vTag, "full");
        if (vEl) badgeRow.appendChild(vEl);
    }
    const resolvedArchLabel = (meta?.arch_label && String(meta.arch_label).trim().toLowerCase() !== "unknown")
        ? String(meta.arch_label).trim()
        : "";
    if (resolvedArchLabel) {
        const aEl = document.createElement("span");
        aEl.className = "ssg-tree-title-tag";
        aEl.textContent = resolvedArchLabel;
        badgeRow.appendChild(aEl);
    }
    if (meta?.quantization && String(meta.quantization).trim().toLowerCase() !== "unknown") {
        const qEl = document.createElement("span");
        qEl.style.cssText = "padding:1px 5px;border-radius:3px;background:rgba(148,163,184,0.12);border:1px solid rgba(148,163,184,0.3);color:#e2e8f0;font-size:9px;font-family:monospace;";
        qEl.textContent = meta.quantization;
        badgeRow.appendChild(qEl);
    }
    if (badgeRow.childNodes.length > 0) previewPane.appendChild(badgeRow);

    if (meta && typeof meta === "object") {
        const grid = document.createElement("div");
        grid.className = "ssg-tree-preview-meta";
        const addRow = (k, v) => {
            if (!v) return;
            const kl = document.createElement("span"); kl.style.color = "#64748b"; kl.textContent = k;
            const vl = document.createElement("span"); vl.style.color = "#e2e8f0"; vl.textContent = String(v);
            grid.append(kl, vl);
        };
        const baseVal = (meta.base_model && String(meta.base_model).trim().toLowerCase() !== "unknown")
            ? String(meta.base_model).trim()
            : resolvedArchLabel;
        addRow("Base:", baseVal || "");
        if (meta.file_size_bytes > 0) {
            const gb = meta.file_size_bytes / (1024 ** 3);
            addRow("Size:", gb >= 1 ? `${gb.toFixed(2)} GB` : `${(meta.file_size_bytes / (1024 ** 2)).toFixed(1)} MB`);
        }
        if (typeof meta.recommended_strength === "number") addRow("Strength:", String(meta.recommended_strength));
        if (meta.hash) addRow("Hash:", `${String(meta.hash).slice(0, 12)}...`);
        if (grid.childNodes.length > 0) previewPane.appendChild(grid);

        const triggers = Array.isArray(meta.triggers) ? meta.triggers : [];
        if (triggers.length > 0) {
            const tWrap = document.createElement("div");
            tWrap.className = "ssg-tree-preview-tags";
            triggers.slice(0, 10).forEach(t => {
                const chip = document.createElement("span");
                chip.className = "ssg-tree-preview-tag";
                chip.textContent = typeof t === "string" ? t : (t?.tag || "");
                if (chip.textContent) tWrap.appendChild(chip);
            });
            if (tWrap.childNodes.length > 0) previewPane.appendChild(tWrap);
        }
        if (meta.description) {
            const plainDesc = String(meta.description).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
            if (plainDesc) {
                const desc = document.createElement("div");
                desc.className = "ssg-tree-preview-desc";
                desc.textContent = plainDesc.slice(0, 420);
                previewPane.appendChild(desc);
            }
        }
    }
}

function _renderPreferencePicksBar(prefPicksBar, prefCtrl, hooks) {
    if (!prefPicksBar || !prefCtrl) return;
    prefPicksBar.innerHTML = "";
    const items = typeof prefCtrl.getItems === "function" ? prefCtrl.getItems() : [];
    const maxItems = Number(prefCtrl.maxItems || 8);
    if (items.length === 0) {
        const emptyHint = document.createElement("span");
        emptyHint.style.cssText = "font-size:10px;color:#94a3b8;font-family:monospace;";
        emptyHint.textContent = `Preferred: 0 total (up to ${maxItems} per model family) — browse a model family & toggle Preferred for Matrix Sweep`;
        prefPicksBar.appendChild(emptyHint);
        return;
    }
    items.forEach((it) => {
        const chip = document.createElement("span");
        chip.className = "ssg-tree-pref-chip";
        chip.title = `${it.family_label || it.family || ""}: ${it.path}`;
        const nm = document.createElement("span");
        nm.className = "ssg-tree-pref-chip-name";
        nm.textContent = `✓ ${it.stem || it.path.split("/").pop()}`;
        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "ssg-tree-pref-chip-rm";
        rm.textContent = "×";
        rm.title = "Remove from preferred list";
        rm.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            hooks.onRemove(it.path);
        });
        chip.addEventListener("click", (e) => {
            e.stopPropagation();
            hooks.onJump(it.path);
        });
        chip.append(nm, rm);
        prefPicksBar.appendChild(chip);
    });
    const clearBtn = document.createElement("button");
    clearBtn.type = "button";
    clearBtn.className = "ssg-tree-pref-clear-btn";
    clearBtn.textContent = "Clear All";
    clearBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        hooks.onClear();
    });
    prefPicksBar.appendChild(clearBtn);
}

export function openNativeTreeExplorer(
    title,
    tagLabel,
    rawList,
    onSelect,
    highlightCheck = null,
    isAudio = false,
    warningCheck = null,
    variantBadgeCheck = null,
    options = {}
) {
    ensureTreeExplorerStyles();
    const opts = (options && typeof options === "object") ? options : {};
    const explorerMode = String(opts.mode || "").trim();
    const isPrefMode = explorerMode === "matrix_sweep_preference";
    const prefCtrl = isPrefMode && opts.preferenceController && typeof opts.preferenceController === "object"
        ? opts.preferenceController
        : null;
    const onInfoClick = typeof opts.onInfoClick === "function" ? opts.onInfoClick : null;
    const hasMetadataCheck = typeof opts.hasMetadataCheck === "function" ? opts.hasMetadataCheck : null;
    const allowNone = isPrefMode ? false : (opts.allowNone !== false);
    const showPreviewPane = isPrefMode ? true : Boolean(opts.showPreviewPane);
    const fetchPreviewMeta = typeof opts.fetchPreviewMeta === "function" ? opts.fetchPreviewMeta : null;
    const getPreviewUrl = typeof opts.getPreviewUrl === "function" ? opts.getPreviewUrl : null;
    const openFolders = new Set();
    const currentPathNorm = (typeof opts.currentPath === "string" && opts.currentPath && opts.currentPath !== "None")
        ? opts.currentPath.replace(/\\/g, "/").trim()
        : "";
    const currentPathBare = currentPathNorm.replace(/^Incompatible \(Flagged\)\//, "");
    const activeAncestorFolders = new Set();
    if (currentPathNorm) {
        const segs = currentPathNorm.split("/");
        let acc = "";
        for (let i = 0; i < segs.length - 1; i++) {
            acc += `${segs[i]}/`;
            activeAncestorFolders.add(acc);
        }
    }

    const modalBackdrop = document.createElement("div");
    modalBackdrop.className = "ssg-tree-explorer-modal";
    const box = document.createElement("div");
    box.className = `ssg-tree-explorer-box${showPreviewPane ? " ssg-tree-has-preview" : ""}`;
    const header = document.createElement("div");
    header.className = "ssg-tree-header";
    const titleEl = document.createElement("div");
    titleEl.className = "ssg-tree-title";
    const titleSpan = document.createElement("span");
    titleSpan.textContent = title ?? "";
    const tagSpan = document.createElement("span");
    tagSpan.className = "ssg-tree-title-tag";
    tagSpan.textContent = tagLabel ?? "";
    titleEl.append(titleSpan, tagSpan);

    let keyHandler = null;
    function safeDismiss() {
        if (keyHandler) {
            window.removeEventListener("keydown", keyHandler, true);
            keyHandler = null;
        }
        if (modalBackdrop.parentNode) {
            modalBackdrop.parentNode.removeChild(modalBackdrop);
        }
        if (app.canvas?.canvas) {
            app.canvas.canvas.focus();
        }
    }

    let stagedPath = showPreviewPane ? currentPathNorm : "";
    let stagedFileName = stagedPath ? (stagedPath.split("/").pop() || stagedPath) : "";
    let footerSelectionEl = null;
    let footerOkBtn = null;
    const rowElMap = new Map();
    const infoBtnMap = new Map();

    function commitStagedSelection() {
        if (!stagedPath) return;
        const chosen = stagedPath;
        safeDismiss();
        onSelect(chosen);
    }

    keyHandler = (e) => {
        if (!modalBackdrop.isConnected) {
            safeDismiss();
            return;
        }
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .ssg-quick-hud, .ssg-model-quick-hud, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            safeDismiss();
        } else if (!isPrefMode && showPreviewPane && e.key === "Enter" && !e.isComposing && stagedPath) {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .ssg-quick-hud, .ssg-model-quick-hud, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            commitStagedSelection();
        }
    };
    window.addEventListener("keydown", keyHandler, true);
    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
        modalBackdrop.addEventListener(evtName, (e) => {
            e.stopPropagation();
            if (evtName === "wheel" || evtName === "keydown" || evtName === "keyup") {
                e.stopImmediatePropagation();
            }
        }, { passive: false });
    });

    const closeBtn = document.createElement("button");
    closeBtn.className = "ssg-tree-close-btn";
    closeBtn.innerHTML = "&times;";
    closeBtn.addEventListener("click", safeDismiss);
    header.appendChild(titleEl);
    header.appendChild(closeBtn);
    box.appendChild(header);

    const searchBar = document.createElement("div");
    searchBar.className = "ssg-tree-search-bar";

    let prefPicksBar = null;
    let prefFeedbackText = "";
    let prefBusy = false;
    let lastPreviewMeta = null;
    let prefClearFooterBtn = null;
    if (isPrefMode && prefCtrl) {
        prefPicksBar = document.createElement("div");
        prefPicksBar.className = "ssg-tree-pref-picks-bar";
        searchBar.appendChild(prefPicksBar);
    }

    const searchInput = document.createElement("input");
    searchInput.type = "text";
    searchInput.className = "ssg-tree-search-input";
    searchInput.placeholder = isPrefMode
        ? "Optional filter by model family or character LoRA..."
        : "Filter by filename or child path...";
    searchBar.appendChild(searchInput);
    box.appendChild(searchBar);

    const viewport = document.createElement("div");
    viewport.className = "ssg-tree-viewport";
    let previewPane = null;
    let activePreviewPath = "";
    let previewReqToken = 0;

    function buildPreviewExtraOptions(treePath) {
        if (!isPrefMode || !prefCtrl) return null;
        if (!treePath) {
            return {
                emptyHint: `Select a Character LoRA on the left to inspect its preview photo and toggle Preferred for Matrix Sweep (up to ${Number(prefCtrl.maxItems || 8)} per model family).`,
            };
        }
        const items = typeof prefCtrl.getItems === "function" ? prefCtrl.getItems() : [];
        const checked = typeof prefCtrl.isPreferred === "function" ? Boolean(prefCtrl.isPreferred(treePath)) : false;
        const famInfo = typeof prefCtrl.getFamilyInfo === "function" ? prefCtrl.getFamilyInfo(treePath) : null;
        const famCount = typeof prefCtrl.getFamilyCount === "function" ? Number(prefCtrl.getFamilyCount(treePath) || 0) : items.length;
        return {
            preferenceToggle: {
                checked,
                count: famCount,
                familyLabel: famInfo?.label || "",
                maxItems: Number(prefCtrl.maxItems || 8),
                busy: prefBusy,
                feedback: prefFeedbackText,
                label: "Preferred for Matrix Sweep",
                onToggle: async () => {
                    if (prefBusy || typeof prefCtrl.toggleByTreePath !== "function") return;
                    prefBusy = true;
                    prefFeedbackText = "";
                    renderCurrentPreview();
                    try {
                        const res = await prefCtrl.toggleByTreePath(treePath);
                        if (res && res.ok === false && res.feedback) prefFeedbackText = String(res.feedback);
                    } catch (err) {
                        prefFeedbackText = err?.message || "Could not update preference.";
                    } finally {
                        prefBusy = false;
                        refreshPreferenceUi();
                    }
                },
            },
        };
    }

    function renderCurrentPreview() {
        if (!showPreviewPane || !previewPane) return;
        const displayPath = (isPrefMode && prefCtrl && typeof prefCtrl.getActualPath === "function" && activePreviewPath)
            ? prefCtrl.getActualPath(activePreviewPath)
            : activePreviewPath;
        const fName = activePreviewPath ? (activePreviewPath.split("/").pop() || activePreviewPath) : "";
        renderTreePreviewPane(
            previewPane, displayPath, fName, activePreviewPath ? lastPreviewMeta : null,
            variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(activePreviewPath)
        );
    }

    function refreshPreferenceUi() {
        if (!isPrefMode || !prefCtrl) return;
        _renderPreferencePicksBar(prefPicksBar, prefCtrl, {
            onRemove: async (actualPath) => {
                if (prefBusy || typeof prefCtrl.removeByActualPath !== "function") return;
                prefBusy = true; prefFeedbackText = "";
                try { await prefCtrl.removeByActualPath(actualPath); } finally { prefBusy = false; refreshPreferenceUi(); }
            },
            onJump: (actualPath) => {
                const tp = typeof prefCtrl.getTreePathForActual === "function" ? prefCtrl.getTreePathForActual(actualPath) : null;
                if (!tp) return;
                const segs = tp.split("/");
                let acc = "";
                for (let i = 0; i < segs.length - 1; i++) { acc += `${segs[i]}/`; openFolders.add(acc); }
                stageFileSelection(tp, segs[segs.length - 1], false);
                renderTree(searchInput.value);
            },
            onClear: async () => {
                if (prefBusy || typeof prefCtrl.clearAll !== "function") return;
                prefBusy = true; prefFeedbackText = "";
                try { await prefCtrl.clearAll(); } finally { prefBusy = false; refreshPreferenceUi(); }
            },
        });
        syncStagedFooterAndRows();
        renderTree(searchInput.value);
        renderCurrentPreview();
    }

    function syncStagedFooterAndRows() {
        if (!showPreviewPane) return;
        const stagedBare = stagedPath ? stagedPath.replace(/^Incompatible \(Flagged\)\//, "") : "";
        rowElMap.forEach((rowEl, pathKey) => {
            const bare = pathKey.replace(/^Incompatible \(Flagged\)\//, "");
            const isStaged = Boolean(stagedPath && (pathKey === stagedPath || bare === stagedBare));
            rowEl.classList.toggle("ssg-tree-staged-row", isStaged);
            rowEl.classList.toggle("ssg-tree-active-row", isStaged);
        });
        if (isPrefMode && prefCtrl) {
            const items = typeof prefCtrl.getItems === "function" ? prefCtrl.getItems() : [];
            const maxItems = Number(prefCtrl.maxItems || 8);
            if (footerSelectionEl) {
                const activeFam = (activePreviewPath && typeof prefCtrl.getFamilyInfo === "function")
                    ? prefCtrl.getFamilyInfo(activePreviewPath)
                    : null;
                const activeFamCount = (activePreviewPath && typeof prefCtrl.getFamilyCount === "function")
                    ? Number(prefCtrl.getFamilyCount(activePreviewPath) || 0)
                    : null;
                footerSelectionEl.textContent = (activeFam && activeFamCount !== null)
                    ? `${activeFam.label}: ${activeFamCount}/${maxItems} · Total: ${items.length}`
                    : `Preferred Character LoRAs: ${items.length} total (${maxItems}/family)`;
                footerSelectionEl.title = items.map(i => i.path).join("\n");
                footerSelectionEl.classList.toggle("has-value", items.length > 0);
            }
            if (prefClearFooterBtn) prefClearFooterBtn.hidden = items.length === 0;
            if (footerOkBtn) footerOkBtn.disabled = false;
            return;
        }
        if (footerSelectionEl) {
            footerSelectionEl.textContent = stagedPath ? stagedPath : "No file selected";
            footerSelectionEl.title = stagedPath || "";
            footerSelectionEl.classList.toggle("has-value", Boolean(stagedPath));
        }
        if (footerOkBtn) {
            footerOkBtn.disabled = !stagedPath;
        }
    }

    function updateHoverPreview(fullPath, fileName, force = false) {
        if (!showPreviewPane || !previewPane) return;
        if (!force && activePreviewPath === fullPath) return;
        activePreviewPath = fullPath;
        prefFeedbackText = "";
        const token = ++previewReqToken;
        const displayPath = (isPrefMode && prefCtrl && typeof prefCtrl.getActualPath === "function" && fullPath)
            ? prefCtrl.getActualPath(fullPath)
            : fullPath;
        if (!fetchPreviewMeta) {
            lastPreviewMeta = null;
            renderTreePreviewPane(previewPane, displayPath, fileName, null, variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(fullPath));
            return;
        }
        lastPreviewMeta = undefined;
        renderTreePreviewPane(previewPane, displayPath, fileName, undefined, variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(fullPath));
        Promise.resolve(fetchPreviewMeta(displayPath, fileName)).then((meta) => {
            if (token !== previewReqToken || !previewPane.isConnected) return;
            lastPreviewMeta = meta || null;
            renderTreePreviewPane(previewPane, displayPath, fileName, lastPreviewMeta, variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(fullPath));
            const btn = infoBtnMap.get(fullPath);
            if (btn && meta && (meta.has_civitai || meta.hero_preview_url || meta.hash)) {
                btn.classList.add("ssg-has-civitai");
            }
        }).catch(() => {
            if (token !== previewReqToken || !previewPane.isConnected) return;
            lastPreviewMeta = null;
            renderTreePreviewPane(previewPane, displayPath, fileName, null, variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(fullPath));
        });
    }

    function stageFileSelection(fullPath, fileName, forcePreview = false) {
        stagedPath = fullPath;
        stagedFileName = fileName || (fullPath ? (fullPath.split("/").pop() || fullPath) : "");
        syncStagedFooterAndRows();
        updateHoverPreview(stagedPath, stagedFileName, forcePreview);
    }

    if (showPreviewPane) {
        const split = document.createElement("div");
        split.className = "ssg-tree-body-split";
        previewPane = document.createElement("div");
        previewPane.className = "ssg-tree-preview-pane";
        split.appendChild(viewport);
        split.appendChild(previewPane);
        box.appendChild(split);
        renderTreePreviewPane(previewPane, "", "", null, variantBadgeCheck, getPreviewUrl, buildPreviewExtraOptions(""));

        const footer = document.createElement("div");
        footer.className = "ssg-tree-footer";
        footerSelectionEl = document.createElement("div");
        footerSelectionEl.className = "ssg-tree-footer-selection";
        footerSelectionEl.textContent = stagedPath ? stagedPath : "No file selected";
        footerSelectionEl.title = stagedPath || "";
        if (stagedPath) footerSelectionEl.classList.add("has-value");

        const footerActions = document.createElement("div");
        footerActions.className = "ssg-tree-footer-actions";

        if (isPrefMode && prefCtrl) {
            prefClearFooterBtn = document.createElement("button");
            prefClearFooterBtn.type = "button";
            prefClearFooterBtn.className = "ssg-tree-btn-cancel";
            prefClearFooterBtn.textContent = "Clear Picks";
            prefClearFooterBtn.addEventListener("click", async (e) => {
                e.preventDefault();
                e.stopPropagation();
                if (prefBusy || typeof prefCtrl.clearAll !== "function") return;
                prefBusy = true; prefFeedbackText = "";
                try { await prefCtrl.clearAll(); } finally { prefBusy = false; refreshPreferenceUi(); }
            });

            footerOkBtn = document.createElement("button");
            footerOkBtn.type = "button";
            footerOkBtn.className = "ssg-tree-btn-ok";
            footerOkBtn.textContent = "Done";
            footerOkBtn.addEventListener("click", (e) => {
                e.preventDefault();
                e.stopPropagation();
                safeDismiss();
                if (typeof onSelect === "function") onSelect(typeof prefCtrl.getItems === "function" ? prefCtrl.getItems() : []);
            });
            footerActions.append(prefClearFooterBtn, footerOkBtn);
        } else {
            const cancelBtn = document.createElement("button");
            cancelBtn.type = "button";
            cancelBtn.className = "ssg-tree-btn-cancel";
            cancelBtn.textContent = "Cancel";
            cancelBtn.addEventListener("click", (e) => {
                e.preventDefault();
                e.stopPropagation();
                safeDismiss();
            });

            footerOkBtn = document.createElement("button");
            footerOkBtn.type = "button";
            footerOkBtn.className = "ssg-tree-btn-ok";
            footerOkBtn.textContent = "OK / Select";
            footerOkBtn.disabled = !stagedPath;
            footerOkBtn.addEventListener("click", (e) => {
                e.preventDefault();
                e.stopPropagation();
                commitStagedSelection();
            });
            footerActions.append(cancelBtn, footerOkBtn);
        }

        footer.append(footerSelectionEl, footerActions);
        box.appendChild(footer);
    } else {
        box.appendChild(viewport);
    }
    modalBackdrop.appendChild(box);
    document.body.appendChild(modalBackdrop);

    const treeRoot = {};
    const effectiveList = Array.isArray(rawList) ? rawList : (rawList?.values || []);
    effectiveList.forEach(rawPath => {
        if (!rawPath || rawPath === "None") return;
        const normalized = rawPath.replace(/\\/g, "/");
        const parts = normalized.split("/");
        let curr = treeRoot;
        for (let i = 0; i < parts.length - 1; i++) {
            const folder = parts[i];
            curr[folder] = curr[folder] || { _files: [] };
            curr = curr[folder];
        }
        curr._files = curr._files || [];
        curr._files.push({ name: parts[parts.length - 1], fullPath: normalized });
    });

    let didInitialScroll = false;

    function renderTree(filterText = "") {
        viewport.innerHTML = "";
        rowElMap.clear();
        infoBtnMap.clear();
        const lowerFilter = filterText.toLowerCase().trim();
        const isFiltering = lowerFilter.length > 0;
        let activeRowToScroll = null;

        if (allowNone) {
            const noneRow = document.createElement("div");
            noneRow.className = "ssg-tree-file-row";
            noneRow.innerHTML = `<span>[None / Clear Slot]</span>`;
            noneRow.addEventListener("click", () => {
                safeDismiss();
                onSelect("None");
            });
            viewport.appendChild(noneRow);
        }

        function countBranchStats(branchObj) {
            let total = Array.isArray(branchObj._files) ? branchObj._files.length : 0;
            let pref = 0;
            if (isPrefMode && prefCtrl && Array.isArray(branchObj._files)) {
                for (const f of branchObj._files) {
                    if (prefCtrl.isPreferred(f.fullPath)) pref += 1;
                }
            }
            for (const k of Object.keys(branchObj)) {
                if (k === "_files") continue;
                const sub = countBranchStats(branchObj[k]);
                total += sub.total;
                pref += sub.pref;
            }
            return { total, pref };
        }

        function renderBranch(container, branchObj, pathAcc, depth = 0) {
            const folders = Object.keys(branchObj).filter(k => k !== "_files").sort();
            let hasAnyVisibleDescendant = false;

            folders.forEach(folder => {
                const folderFullPath = `${pathAcc}${folder}/`;
                const folderWrap = document.createElement("div");

                const row = document.createElement("div");
                row.className = "ssg-tree-folder-row";

                const left = document.createElement("div");
                left.className = "ssg-tree-folder-left";

                const caret = document.createElement("span");
                caret.className = "ssg-tree-folder-caret";
                let isOpen = isFiltering || activeAncestorFolders.has(folderFullPath) || openFolders.has(folderFullPath);
                caret.textContent = isOpen ? "▼" : "▶";

                const icon = document.createElement("span");
                icon.textContent = "📁";

                const name = document.createElement("span");
                name.textContent = folder;

                left.appendChild(caret);
                left.appendChild(icon);
                left.appendChild(name);

                row.appendChild(left);

                if (isPrefMode && prefCtrl) {
                    const stats = countBranchStats(branchObj[folder]);
                    const pill = document.createElement("span");
                    pill.className = `ssg-tree-folder-pref-pill${stats.pref > 0 ? " has-pref" : ""}`;
                    pill.textContent = stats.pref > 0 ? `★ ${stats.pref} / ${stats.total}` : String(stats.total);
                    row.appendChild(pill);
                }

                const contentWrap = document.createElement("div");
                contentWrap.className = `ssg-tree-folder-content ${isOpen ? "open" : ""}`;

                row.addEventListener("click", (e) => {
                    e.stopPropagation();
                    isOpen = !isOpen;
                    if (isOpen) {
                        openFolders.add(folderFullPath);
                        contentWrap.classList.add("open");
                    } else {
                        openFolders.delete(folderFullPath);
                        contentWrap.classList.remove("open");
                    }
                    caret.textContent = isOpen ? "▼" : "▶";
                });

                folderWrap.appendChild(row);
                folderWrap.appendChild(contentWrap);

                const childMatched = renderBranch(contentWrap, branchObj[folder], folderFullPath, depth + 1);
                if (childMatched || !isFiltering) {
                    container.appendChild(folderWrap);
                    hasAnyVisibleDescendant = true;
                }
            });

            if (branchObj._files) {
                branchObj._files.sort((a, b) => a.name.localeCompare(b.name)).forEach(file => {
                    if (isFiltering) {
                        const relativeOrFull = file.fullPath.toLowerCase();
                        const actualLow = (isPrefMode && prefCtrl && typeof prefCtrl.getActualPath === "function")
                            ? String(prefCtrl.getActualPath(file.fullPath) || "").toLowerCase()
                            : "";
                        if (!relativeOrFull.includes(lowerFilter) && !actualLow.includes(lowerFilter)) {
                            return;
                        }
                    }
                    hasAnyVisibleDescendant = true;

                    const fileRow = document.createElement("div");
                    fileRow.className = "ssg-tree-file-row";
                    fileRow.dataset.fullPath = file.fullPath;
                    rowElMap.set(file.fullPath, fileRow);
                    const warningInfo = warningCheck ? warningCheck(file.fullPath, file.name) : null;
                    const hasWarning = Boolean(warningInfo && warningInfo.badge);
                    const isMatch = highlightCheck ? highlightCheck(file.name) : false;
                    const isPrefChecked = Boolean(isPrefMode && prefCtrl && prefCtrl.isPreferred(file.fullPath));
                    const fileBare = file.fullPath.replace(/^Incompatible \(Flagged\)\//, "");
                    const activeTarget = showPreviewPane ? stagedPath : currentPathNorm;
                    const activeTargetBare = activeTarget ? activeTarget.replace(/^Incompatible \(Flagged\)\//, "") : "";
                    const isActiveFile = Boolean(activeTarget && (file.fullPath === activeTarget || fileBare === activeTargetBare));
                    if (isActiveFile) {
                        fileRow.classList.add("ssg-tree-active-row");
                        if (showPreviewPane) fileRow.classList.add("ssg-tree-staged-row");
                        activeRowToScroll = fileRow;
                    }
                    if ((isMatch || isPrefChecked) && !hasWarning) {
                        fileRow.classList.add(isAudio ? "ssg-highlight-emerald" : "ssg-highlight-blue");
                    }
                    if (hasWarning) {
                        fileRow.classList.add("ssg-warning-amber");
                        fileRow.title = warningInfo.reason || warningInfo.badge;
                    }

                    const left = document.createElement("div");
                    left.style.cssText = "display:flex;align-items:center;gap:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:1 1 auto;";

                    const iconSpan = document.createElement("span");
                    iconSpan.textContent = hasWarning ? "⚠" : (isPrefChecked ? "★" : (isAudio ? "♫" : "📄"));
                    const nameSpan = document.createElement("span");
                    nameSpan.textContent = file.name;
                    nameSpan.style.cssText = "overflow:hidden;text-overflow:ellipsis;";
                    left.appendChild(iconSpan);
                    left.appendChild(nameSpan);
                    fileRow.appendChild(left);

                    const variantTag = variantBadgeCheck ? variantBadgeCheck(file.fullPath, file.name) : null;
                    const showInfoBtn = Boolean(onInfoClick && !showPreviewPane);
                    if (isPrefChecked || variantTag || hasWarning || isMatch || showInfoBtn) {
                        const badgeGroup = document.createElement("span");
                        badgeGroup.className = "ssg-tree-badges-right";
                        if (isPrefChecked) {
                            const prefBadge = document.createElement("span");
                            prefBadge.className = "ssg-tree-pref-check-badge";
                            prefBadge.textContent = "✓";
                            prefBadge.title = "Preferred for Matrix Sweep";
                            badgeGroup.appendChild(prefBadge);
                        }
                        if (hasWarning) {
                            const warnBadge = document.createElement("span");
                            warnBadge.className = "ssg-tree-badge-warning";
                            warnBadge.textContent = warningInfo.badge;
                            badgeGroup.appendChild(warnBadge);
                        } else if (isMatch) {
                            const badge = document.createElement("span");
                            badge.className = `ssg-tree-badge-match ${isAudio ? "emerald" : ""}`;
                            badge.textContent = isAudio ? "AUDIO VAE" : "MATCH";
                            badgeGroup.appendChild(badge);
                        }
                        if (showInfoBtn) {
                            const infoBtn = document.createElement("button");
                            const hasMeta = hasMetadataCheck ? Boolean(hasMetadataCheck(file.fullPath, file.name)) : false;
                            infoBtn.type = "button";
                            infoBtn.className = `ssg-tree-info-btn ${hasMeta ? "ssg-has-civitai" : ""}`.trim();
                            infoBtn.textContent = "i";
                            infoBtn.title = "Quick-Preview Card";
                            infoBtnMap.set(file.fullPath, infoBtn);
                            infoBtn.addEventListener("pointerdown", (e) => e.stopPropagation());
                            infoBtn.addEventListener("dblclick", (e) => e.stopPropagation());
                            infoBtn.addEventListener("click", (e) => {
                                e.preventDefault();
                                e.stopPropagation();
                                if (showPreviewPane) {
                                    stageFileSelection(file.fullPath, file.name, true);
                                }
                                if (onInfoClick) {
                                    onInfoClick(e, file.fullPath, file.name);
                                }
                            });
                            badgeGroup.appendChild(infoBtn);
                        }
                        if (variantTag) {
                            const vBadge = createVariantBadgeElement(variantTag, "letter");
                            if (vBadge) badgeGroup.appendChild(vBadge);
                        }
                        fileRow.appendChild(badgeGroup);
                    }

                    if (isPrefMode && prefCtrl) {
                        fileRow.addEventListener("click", () => {
                            stageFileSelection(file.fullPath, file.name, false);
                        });
                    } else if (showPreviewPane) {
                        fileRow.addEventListener("click", () => {
                            stageFileSelection(file.fullPath, file.name, false);
                        });
                        fileRow.addEventListener("dblclick", (e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            stagedPath = file.fullPath;
                            commitStagedSelection();
                        });
                    } else {
                        fileRow.addEventListener("click", () => {
                            const chosenPath = file.fullPath;
                            safeDismiss();
                            onSelect(chosenPath);
                        });
                    }
                    container.appendChild(fileRow);
                });
            }

            return hasAnyVisibleDescendant;
        }

        const hadVisible = renderBranch(viewport, treeRoot, "", 0);
        if (!hadVisible && isPrefMode) {
            const emp = document.createElement("div");
            emp.className = "ssg-tree-file-row";
            emp.style.cssText = "color:#64748b;font-style:italic;cursor:default;";
            emp.textContent = isFiltering
                ? "No matching Character LoRAs found."
                : "No eligible Character LoRAs found on disk.";
            viewport.appendChild(emp);
        }

        if (!didInitialScroll && activeRowToScroll) {
            didInitialScroll = true;
            requestAnimationFrame(() => {
                try { activeRowToScroll.scrollIntoView({ block: "center" }); } catch (_) { }
            });
        }
    }

    searchInput.addEventListener("input", (e) => renderTree(e.target.value));

    if (isPrefMode && prefCtrl) {
        refreshPreferenceUi();
    } else {
        renderTree();
    }
    if (showPreviewPane && currentPathNorm) {
        const fname = currentPathNorm.split("/").pop() || currentPathNorm;
        updateHoverPreview(currentPathNorm, fname);
    }
    searchInput.focus();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(() => {
            if (searchInput.isConnected) searchInput.focus();
        });
    }

    modalBackdrop.addEventListener("click", (e) => {
        if (e.target === modalBackdrop) safeDismiss();
    });
}

const _globalTreeMetaCache = (window.SSG_GlobalTreeMetaCache = window.SSG_GlobalTreeMetaCache || {});
const _globalTreeMetaInFlight = {};

export async function fetchGlobalAssetPreviewMeta(fullPath, assetKind = "model") {
    const clean = String(fullPath || "").replace(/\\/g, "/").trim();
    if (!clean || clean === "None") return null;
    const kind = String(assetKind || "model").toLowerCase();
    const cacheKey = `${kind}:${clean}`;
    if (_globalTreeMetaCache[cacheKey]) return _globalTreeMetaCache[cacheKey];
    if (_globalTreeMetaInFlight[cacheKey]) return _globalTreeMetaInFlight[cacheKey];

    const famKey = sniffModelArchitecture(clean);
    const spec = getTaxonomySpec(famKey);
    const fallbackArch = (spec?.display_name || famKey || "").replace(/[\[\]]/g, "").trim();
    const cleanArchVal = (v) => {
        const s = String(v || "").replace(/[\[\]]/g, "").trim();
        return (!s || s.toLowerCase() === "unknown") ? "" : s;
    };

    const task = (async () => {
        try {
            if (kind === "lora") {
                const res = await fetch(`/ssg/lora/metadata?name=${encodeURIComponent(clean)}`);
                if (res.ok) {
                    const d = await res.json();
                    const trigList = Array.isArray(d?.structured_triggers) && d.structured_triggers.length
                        ? d.structured_triggers
                        : (Array.isArray(d?.raw_triggers) ? d.raw_triggers : []);
                    const resolvedBase = cleanArchVal(d?.base_model) || cleanArchVal(d?.arch_label) || fallbackArch;
                    const resolvedArch = cleanArchVal(d?.arch_label) || resolvedBase;
                    const out = {
                        display_name: d?.model_name || d?.display_name || clean.split("/").pop().replace(/\.[^/.]+$/, ""),
                        hero_preview_url: d?.hero_preview_url || d?.carousel_previews?.[0]?.url || null,
                        base_model: resolvedBase,
                        arch_label: resolvedArch,
                        recommended_strength: typeof d?.recommended_strength === "number" ? d.recommended_strength : null,
                        file_size_bytes: Number(d?.file_size_bytes || 0),
                        triggers: trigList,
                        description: d?.description || d?.usage_tips || "",
                        hash: d?.hash || d?.sha256 || "",
                        has_civitai: Boolean(d?.civitai_id || d?.hero_preview_url || (d?.carousel_previews && d.carousel_previews.length) || d?.hash)
                    };
                    _globalTreeMetaCache[cacheKey] = out;
                    return out;
                }
            } else {
                const res = await fetch(
                    `/ssg/omnibus/asset_metadata?name=${encodeURIComponent(clean)}&kind=${encodeURIComponent(kind)}`
                );
                if (res.ok) {
                    const d = await res.json();
                    const fk = d?.family_key || famKey;
                    const sp = getTaxonomySpec(fk);
                    const specArch = cleanArchVal(sp?.display_name || fk);
                    const archLbl = cleanArchVal(d?.arch_label) || specArch || fallbackArch;
                    const baseModel = cleanArchVal(d?.base_model) || archLbl;
                    const out = {
                        display_name: d?.display_name || clean.split("/").pop().replace(/\.[^/.]+$/, ""),
                        hero_preview_url: d?.hero_preview_url || d?.carousel_previews?.[0]?.url || null,
                        base_model: baseModel,
                        arch_label: archLbl,
                        quantization: d?.quantization || "",
                        file_size_bytes: Number(d?.file_size_bytes || 0),
                        triggers: Array.isArray(d?.tags) ? d.tags : [],
                        description: d?.description || "",
                        hash: d?.hash || "",
                        has_civitai: Boolean(d?.has_civitai || d?.has_preview || d?.hero_preview_url || d?.civitai_id)
                    };
                    _globalTreeMetaCache[cacheKey] = out;
                    return out;
                }
            }
        } catch (_) {}
        const fallback = {
            display_name: clean.split("/").pop().replace(/\.[^/.]+$/, ""),
            hero_preview_url: null,
            base_model: fallbackArch,
            arch_label: fallbackArch,
            has_civitai: false
        };
        _globalTreeMetaCache[cacheKey] = fallback;
        return fallback;
    })().finally(() => {
        delete _globalTreeMetaInFlight[cacheKey];
    });

    _globalTreeMetaInFlight[cacheKey] = task;
    return task;
}

export function openGlobalAssetTreeExplorer({
    title = "Select Asset",
    tagLabel = "MODEL",
    rawList = [],
    currentPath = "",
    assetKind = "model",
    allowNone = true,
    onSelect
} = {}) {
    ensureModelMatrixLoaded().catch(() => {});
    const kindKey = String(assetKind || "model").toLowerCase();
    const variantFn = (fullPath) => {
        const fam = sniffModelArchitecture(fullPath);
        return resolveModelVariantBadge(fam, fullPath);
    };
    const hasMetaFn = (fullPath) => {
        const clean = String(fullPath || "").replace(/\\/g, "/").trim();
        return Boolean(_globalTreeMetaCache[`${kindKey}:${clean}`]?.has_civitai);
    };
    openNativeTreeExplorer(
        title,
        tagLabel,
        rawList,
        (chosen) => {
            if (typeof onSelect === "function") onSelect(chosen);
        },
        null,
        false,
        null,
        variantFn,
        {
            allowNone,
            currentPath,
            showPreviewPane: true,
            hasMetadataCheck: hasMetaFn,
            fetchPreviewMeta: (fullPath) => fetchGlobalAssetPreviewMeta(fullPath, assetKind)
        }
    );
}

export function collectFolderTreePaths(items, getPath = (x) => String(x || "")) {
    const folders = new Set();
    for (const item of Array.isArray(items) ? items : []) {
        const norm = String(getPath(item) || "").replace(/\\/g, "/").trim();
        if (!norm || norm === "None") continue;
        const parts = norm.split("/").filter(Boolean);
        let acc = "";
        for (let i = 0; i < parts.length - 1; i++) {
            acc += `${parts[i]}/`;
            folders.add(acc);
        }
    }
    return folders;
}

function buildInlineTreeStructure(items, config) {
    const { getPath, getValue, getLabel, filterText, expandedFolders, expandedInitKey, defaultExpandDepth } = config;
    const lowerFilter = String(filterText || "").trim().toLowerCase();
    const isFiltering = lowerFilter.length > 0;
    const treeRoot = { _files: [], _folders: {} };

    for (const item of Array.isArray(items) ? items : []) {
        const rawPath = String(getPath(item) || "").replace(/\\/g, "/").trim();
        if (!rawPath || rawPath === "None") continue;
        const val = String(getValue(item) || rawPath);
        const parts = rawPath.split("/").filter(Boolean);
        const fileName = parts[parts.length - 1] || rawPath;
        const label = String(getLabel(item, fileName) || fileName);
        if (isFiltering && !`${rawPath} ${label}`.toLowerCase().includes(lowerFilter)) continue;

        let curr = treeRoot;
        let acc = "";
        for (let i = 0; i < parts.length - 1; i++) {
            const seg = parts[i];
            acc += `${seg}/`;
            if (!curr._folders[seg]) curr._folders[seg] = { _path: acc, _files: [], _folders: {} };
            if (!expandedFolders[expandedInitKey] && i < defaultExpandDepth) expandedFolders.add(acc);
            curr = curr._folders[seg];
        }
        curr._files.push({ item, val, rawPath, fileName, label });
    }
    expandedFolders[expandedInitKey] = true;
    return { treeRoot, isFiltering };
}

function collectBranchLeafValues(branch) {
    const vals = [];
    for (const f of branch._files) vals.push(f.val);
    for (const key of Object.keys(branch._folders)) {
        vals.push(...collectBranchLeafValues(branch._folders[key]));
    }
    return vals;
}

function createInlineTreeFileRow(f, cfg) {
    const {
        selectedSet, multiSelect, maxSelected, getTitle, getPreviewUrl,
        getExtraBadge, getVariantTag, getSubtext, onChange, onSingleSelect
    } = cfg;
    const isSel = selectedSet.has(f.val);
    const isDisabled = Boolean(multiSelect && !isSel && maxSelected && selectedSet.size >= maxSelected);
    const row = document.createElement("label");
    row.className = `ssg-inline-tree-item${isSel ? " selected" : ""}${isDisabled ? " disabled" : ""}`;
    row.title = String(getTitle(f.item) || f.rawPath);

    if (multiSelect) {
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = isSel;
        cb.disabled = isDisabled;
        cb.style.accentColor = AW_BLUE;
        cb.addEventListener("change", () => {
            if (cb.checked) {
                if (!maxSelected || selectedSet.size < maxSelected) selectedSet.add(f.val);
            } else {
                selectedSet.delete(f.val);
            }
            if (typeof onChange === "function") onChange();
        });
        row.appendChild(cb);
    } else {
        row.addEventListener("click", (e) => {
            e.preventDefault();
            if (typeof onSingleSelect === "function") onSingleSelect(f.item, f.val);
        });
    }

    const prevUrl = typeof getPreviewUrl === "function" ? getPreviewUrl(f.item) : null;
    if (prevUrl) {
        const img = document.createElement("img");
        img.className = "ssg-tree-mini-thumb";
        img.loading = "lazy";
        img.src = prevUrl;
        img.alt = "";
        img.onerror = () => { img.style.display = "none"; };
        row.appendChild(img);
    }

    const nm = document.createElement("span");
    nm.style.cssText = "flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    nm.textContent = f.label;
    row.appendChild(nm);

    const extra = typeof getExtraBadge === "function" ? getExtraBadge(f.item) : null;
    if (extra && extra.text) {
        const eb = document.createElement("span");
        eb.style.cssText = `font-size:8.5px;font-weight:800;padding:1px 5px;border-radius:3px;flex-shrink:0;color:${extra.color || AW_BLUE};border:1px solid ${extra.borderColor || "rgba(0,229,255,0.4)"};background:${extra.bgColor || "rgba(0,229,255,0.1)"};`;
        eb.textContent = extra.text;
        row.appendChild(eb);
    }

    const vTag = typeof getVariantTag === "function" ? getVariantTag(f.item) : null;
    if (vTag) {
        const vEl = createVariantBadgeElement(vTag, "letter");
        if (vEl) row.appendChild(vEl);
    }

    const subTxt = typeof getSubtext === "function" ? getSubtext(f.item) : "";
    if (subTxt) {
        const st = document.createElement("span");
        st.style.cssText = "font-size:9px;color:#94a3b8;flex-shrink:0;font-family:monospace;";
        st.textContent = subTxt;
        row.appendChild(st);
    }
    return row;
}

export function mountFolderTreeSelector(container, config = {}) {
    if (!container) return;
    ensureTreeExplorerStyles();
    const cfg = {
        items: [],
        getPath: (item) => (typeof item === "string" ? item : String(item?.rel_path || item?.path || "")),
        getValue: (item) => (typeof item === "string" ? item : String(item?.rel_path || item?.path || "")),
        getLabel: (item, fileName) => (typeof item === "object" && item?.clean_name) ? item.clean_name : fileName,
        getTitle: (item) => (typeof item === "string" ? item : String(item?.rel_path || item?.path || "")),
        getSubtext: null,
        getPreviewUrl: null,
        getVariantTag: null,
        getExtraBadge: null,
        selectedSet: new Set(),
        multiSelect: true,
        maxSelected: null,
        filterText: "",
        expandedFolders: new Set(),
        expandedInitKey: "_ssgTreeExpandedInit",
        defaultExpandDepth: 1,
        emptyText: "No matching items.",
        onChange: null,
        onSingleSelect: null,
        ...config
    };

    container.classList.add("ssg-inline-tree");
    container.innerHTML = "";

    const { treeRoot, isFiltering } = buildInlineTreeStructure(cfg.items, cfg);
    if (collectBranchLeafValues(treeRoot).length === 0) {
        const empty = document.createElement("div");
        empty.style.cssText = "font-size:10.5px;color:#64748b;padding:12px 8px;text-align:center;";
        empty.textContent = cfg.emptyText;
        container.appendChild(empty);
        return;
    }

    const renderBranch = (parentEl, branch) => {
        const folderNames = Object.keys(branch._folders).sort((a, b) => a.localeCompare(b));
        for (const fName of folderNames) {
            const sub = branch._folders[fName];
            const folderPath = sub._path;
            const branchVals = collectBranchLeafValues(sub);
            if (branchVals.length === 0) continue;

            const isOpen = isFiltering || cfg.expandedFolders.has(folderPath);
            const checkedCount = branchVals.reduce((acc, v) => acc + (cfg.selectedSet.has(v) ? 1 : 0), 0);
            const allChecked = checkedCount === branchVals.length && branchVals.length > 0;
            const someChecked = checkedCount > 0 && checkedCount < branchVals.length;

            const wrap = document.createElement("div");
            const row = document.createElement("div");
            row.className = "ssg-inline-tree-folder-row";

            const caret = document.createElement("span");
            caret.className = "ssg-tree-folder-caret";
            caret.textContent = isOpen ? "▼" : "▶";
            row.appendChild(caret);

            if (cfg.multiSelect) {
                const fCb = document.createElement("input");
                fCb.type = "checkbox";
                fCb.checked = allChecked;
                fCb.indeterminate = someChecked;
                fCb.style.accentColor = AW_BLUE;
                fCb.title = allChecked ? `Unselect all in ${fName}` : `Select all in ${fName}`;
                fCb.addEventListener("click", (e) => e.stopPropagation());
                fCb.addEventListener("change", (e) => {
                    e.stopPropagation();
                    if (allChecked) {
                        for (const v of branchVals) cfg.selectedSet.delete(v);
                    } else {
                        for (const v of branchVals) {
                            if (cfg.selectedSet.has(v)) continue;
                            if (cfg.maxSelected && cfg.selectedSet.size >= cfg.maxSelected) break;
                            cfg.selectedSet.add(v);
                        }
                    }
                    if (typeof cfg.onChange === "function") cfg.onChange();
                });
                row.appendChild(fCb);
            }

            const icon = document.createElement("span");
            icon.textContent = "📁";
            const nameEl = document.createElement("span");
            nameEl.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
            nameEl.textContent = fName;
            const countEl = document.createElement("span");
            countEl.className = `ssg-inline-tree-count${checkedCount > 0 ? " has-sel" : ""}`;
            countEl.textContent = cfg.multiSelect ? `${checkedCount}/${branchVals.length}` : String(branchVals.length);

            row.append(icon, nameEl, countEl);
            row.addEventListener("click", (e) => {
                e.stopPropagation();
                if (cfg.expandedFolders.has(folderPath)) cfg.expandedFolders.delete(folderPath);
                else cfg.expandedFolders.add(folderPath);
                mountFolderTreeSelector(container, cfg);
            });
            wrap.appendChild(row);

            if (isOpen) {
                const childWrap = document.createElement("div");
                childWrap.className = "ssg-inline-tree-children";
                renderBranch(childWrap, sub);
                wrap.appendChild(childWrap);
            }
            parentEl.appendChild(wrap);
        }

        const filesSorted = branch._files.slice().sort((a, b) => a.label.localeCompare(b.label));
        for (const f of filesSorted) {
            parentEl.appendChild(createInlineTreeFileRow(f, cfg));
        }
    };

    renderBranch(container, treeRoot);
}

export async function openMatrixSweepLoraPreferenceExplorer({ onPreferencesChanged = null } = {}) {
    ensureTreeExplorerStyles();
    const res = await fetch("/api/ssg/brb/matrix_sweep_character_loras", { cache: "no-store" });
    if (!res.ok) throw new Error(`Failed loading Character LoRAs (HTTP ${res.status})`);
    const data = await res.json();
    const maxItems = Number(data?.max_items || 8);
    const catalogItems = Array.isArray(data?.items) ? data.items : [];
    let preferredItems = Array.isArray(data?.preferred) ? data.preferred.slice() : [];

    const byTreePath = new Map();
    const treePathByActualLow = new Map();
    const treePaths = [];
    for (const item of catalogItems) {
        const tp = String(item.tree_path || item.path || "").replace(/\\/g, "/").trim();
        const ap = String(item.path || "").replace(/\\/g, "/").trim();
        if (!tp || !ap) continue;
        byTreePath.set(tp, item);
        treePathByActualLow.set(ap.toLowerCase(), tp);
        treePaths.push(tp);
    }

    const metaCache = (window.SSG_LoraMetaCache = window.SSG_LoraMetaCache || {});
    const notifyChange = (nextItems) => {
        preferredItems = Array.isArray(nextItems) ? nextItems.slice() : [];
        if (typeof onPreferencesChanged === "function") onPreferencesChanged(preferredItems, maxItems);
        window.dispatchEvent(new CustomEvent("ssg:matrix_sweep_prefs_updated", {
            detail: { items: preferredItems, count: preferredItems.length, max_items: maxItems },
        }));
    };

    const postPref = async (payload) => {
        const postRes = await fetch("/api/ssg/brb/matrix_sweep_preferences", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const body = await postRes.json().catch(() => null);
        return { ok: postRes.ok && body?.status === "success", body };
    };

    const normFam = (f) => String(f || "").trim().toLowerCase() || "unknown";
    const prefController = {
        maxItems,
        getItems: () => preferredItems.slice(),
        getFamilyInfo: (tp) => {
            const rec = byTreePath.get(tp);
            if (!rec) return null;
            const key = normFam(rec.family);
            return { key, label: rec.family_label || rec.family || "Unknown" };
        },
        getFamilyCount: (tp) => {
            const rec = byTreePath.get(tp);
            const target = normFam(rec?.family);
            return preferredItems.filter((p) => normFam(p?.family) === target).length;
        },
        getActualPath: (tp) => byTreePath.get(tp)?.path || tp,
        getTreePathForActual: (ap) => treePathByActualLow.get(String(ap || "").replace(/\\/g, "/").trim().toLowerCase()) || null,
        isPreferred: (tp) => {
            const ap = (byTreePath.get(tp)?.path || tp).toLowerCase();
            return preferredItems.some((p) => String(p.path || "").toLowerCase() === ap);
        },
        toggleByTreePath: async (tp) => {
            const rec = byTreePath.get(tp);
            if (!rec) return { ok: false, feedback: "Unknown Character LoRA." };
            const famLabel = rec.family_label || rec.family || "Unknown";
            const { ok, body } = await postPref({ action: "toggle", path: rec.path, family: rec.family || "" });
            if (!ok) return { ok: false, feedback: body?.error || `Max ${maxItems} preferred Character LoRAs reached for ${famLabel}.` };
            notifyChange(body.items || []);
            return { ok: true, selected: Boolean(body.selected) };
        },
        removeByActualPath: async (actualPath) => {
            const existing = preferredItems.find((p) => String(p.path || "").toLowerCase() === String(actualPath || "").toLowerCase());
            const { ok, body } = await postPref({ action: "toggle", path: actualPath, family: existing?.family || "" });
            if (ok) notifyChange(body.items || []);
        },
        clearAll: async () => {
            const { ok, body } = await postPref({ action: "clear" });
            if (ok) notifyChange(body.items || []);
        },
    };

    const fetchMeta = async (actualPath, fileName) => {
        const clean = String(actualPath || "").replace(/\\/g, "/").trim();
        if (!clean) return null;
        if (metaCache[clean]) return metaCache[clean];
        try {
            const mRes = await fetch(`/ssg/lora/metadata?name=${encodeURIComponent(clean)}`);
            if (!mRes.ok) return null;
            const raw = await mRes.json();
            if (!raw || raw.error) return null;
            const normalized = {
                display_name: raw.model_name || raw.display_name || (fileName || clean).replace(/\.[^/.]+$/, ""),
                hero_preview_url: raw.hero_preview_url || raw.carousel_previews?.[0]?.url || null,
                base_model: raw.base_model || "",
                arch_label: raw.arch_label || raw.base_model || "",
                recommended_strength: typeof raw.recommended_strength === "number" ? raw.recommended_strength : null,
                file_size_bytes: Number(raw.file_size_bytes || 0),
                hash: raw.hash || raw.sha256 || "",
                triggers: Array.isArray(raw.structured_triggers) && raw.structured_triggers.length
                    ? raw.structured_triggers
                    : (Array.isArray(raw.triggers) ? raw.triggers : []),
                description: raw.description || raw.usage_tips || "",
                has_civitai: Boolean(raw.civitai_id || raw.hero_preview_url || raw.hash),
            };
            metaCache[clean] = normalized;
            return normalized;
        } catch (_) {
            return null;
        }
    };

    openNativeTreeExplorer(
        "Matrix Sweep · Character Preference",
        `CHARACTERS ONLY · MAX ${maxItems}/FAMILY`,
        treePaths,
        () => {},
        null,
        false,
        null,
        (tp) => byTreePath.get(tp)?.variant_badge || null,
        {
            mode: "matrix_sweep_preference",
            allowNone: false,
            showPreviewPane: true,
            preferenceController: prefController,
            fetchPreviewMeta: fetchMeta,
        }
    );
}

