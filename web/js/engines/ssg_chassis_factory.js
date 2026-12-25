// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_chassis_factory.js
// Status: Responsive Modal Shells, Standard Chassis V4, Socket-Bound Title Bar Badges & Event Shielding
// ==========================================================================

import {
    getSocketNodeForChannel,
    getTaxonomySpec,
    SSGBusEngine,
    isSocketHardBypassed,
    isEventForNodeCanvas,
    getCanvasIdForGraph,
    isCanvasHydrating,
    isRedundantFlushNetworkEvent
} from "../ssg_bus.js";
import { app } from "../../../../scripts/app.js";
import { openManualViewer, closeManualViewer } from "./ssg_manual_viewer.js";
export { openManualViewer, closeManualViewer };
export const AW_BLUE = "#00E5FF";
export const AW_EMERALD = "#00FF66";
export const AW_DARK = "#0B0D10";
export const AW_BORDER = "#1E293B";
export const AW_TEXT_MUTED = "#94A3B8";
export const BUS_LANE_PALETTE = Object.freeze({
    0: Object.freeze({ label: "B0", text: "#94A3B8", bg: "rgba(100, 116, 139, 0.15)", hoverBg: "rgba(100, 116, 139, 0.28)", hoverText: "#CBD5E1" }),
    1: Object.freeze({ label: "B1", text: "#00E5FF", bg: "rgba(0, 229, 255, 0.15)", hoverBg: "rgba(0, 229, 255, 0.28)", hoverText: "#E0FBFF" }),
    2: Object.freeze({ label: "B2", text: "#6ED3B4", bg: "rgba(110, 211, 180, 0.14)", hoverBg: "rgba(110, 211, 180, 0.26)", hoverText: "#D4F5EB" }),
    3: Object.freeze({ label: "B3", text: "#C4A1E6", bg: "rgba(196, 161, 230, 0.14)", hoverBg: "rgba(196, 161, 230, 0.26)", hoverText: "#ECE0F8" }),
    4: Object.freeze({ label: "B4", text: "#E091A3", bg: "rgba(224, 145, 163, 0.14)", hoverBg: "rgba(224, 145, 163, 0.26)", hoverText: "#F6DCE2" }),
    5: Object.freeze({ label: "B5", text: "#DCC978", bg: "rgba(220, 201, 120, 0.14)", hoverBg: "rgba(220, 201, 120, 0.26)", hoverText: "#F4ECC7" })
});
export function getBusLanePalette(lane) {
    const parsed = Number(lane);
    const idx = Number.isFinite(parsed) ? Math.max(0, Math.min(5, Math.trunc(parsed))) : 1;
    return BUS_LANE_PALETTE[idx] || BUS_LANE_PALETTE[1];
}
export function applyBusLaneChipState(busBtn, lane, { text = null, title = null } = {}) {
    if (!busBtn) return;
    const parsed = Number(lane);
    const idx = Number.isFinite(parsed) ? Math.max(0, Math.min(5, Math.trunc(parsed))) : 1;
    const isParked = (idx === 0);
    const pal = BUS_LANE_PALETTE[idx] || BUS_LANE_PALETTE[1];
    busBtn.dataset.busLane = String(idx);
    busBtn.className = `ssg-deck-bus-chip bus-lane-${idx}${isParked ? " parked" : ""}`;
    busBtn.style.setProperty("--ssg-bus-fg", pal.text);
    busBtn.style.setProperty("--ssg-bus-bg", pal.bg);
    busBtn.style.setProperty("--ssg-bus-hover-bg", pal.hoverBg);
    busBtn.style.setProperty("--ssg-bus-hover-fg", pal.hoverText);
    busBtn.style.color = "";
    busBtn.style.backgroundColor = "";
    busBtn.style.borderColor = "";
    busBtn.style.border = "";
    busBtn.textContent = text !== null ? text : (isParked ? "[B0: PARKED]" : `B${idx}`);
    if (title !== null) {
        busBtn.title = title;
    }
}
export const SSG_MODULE_SIDEBAR_WIDTH = 220;
export const CHASSIS_WIDTH_STANDARD = 270;
export const CHASSIS_WIDTH_DECK = 380;
export const CHASSIS_WIDTH_LTX = 540;
const STYLE_ID = "ssg-alienware-core-styles";
const HARD_BYPASS_STYLE_ID = "ssg-hard-bypass-visual-styles";
const LITE_DIALOG_SELECTOR = ".litegraph.liteprompt, .liteprompt, .graphdialog, .litedialog";
export const SSG_CHILD_OVERLAY_SELECTOR = [
    ".ssg-manual-viewer-backdrop",
    ".ssg-elevated-prompt-backdrop",
    ".ssg-tree-explorer-modal",
    ".ssg-bank-context-menu",
    ".ssg-quick-hud",
    ".ssg-model-quick-hud",
    ".ssg-seg-tier-info-backdrop",
    ".ssg-prompt-dialog-overlay",
    ".ssg-copycat-lightbox",
    ".ssg-matrix-reset-backdrop",
    ".ssg-popup-backdrop",
    ".ssg-popup-menu",
    ".liteprompt",
    ".graphdialog",
    ".litedialog"
].join(", ");
let activeOpenModal = null;
let activeModalUnsubscribe = null;
let activeModalOnClose = null;
let activeModalEscapeHandler = null;
let _activeElevatedPromptCleanup = null;
let _liteDialogObserver = null;
let _hardBypassKeyHookInstalled = false;
let _isSyncingHardBypassHUD = false;

export function hasActiveChildOverlay() {
    if (typeof document === "undefined") return false;
    return Boolean(document.querySelector(SSG_CHILD_OVERLAY_SELECTOR));
}

export function clampFloatingOverlayToViewport(el, { minTop = 72, margin = 16, fallbackWidth = 300, fallbackHeight = 120 } = {}) {
    if (!el || typeof window === "undefined") return;
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 720;
    const rect = typeof el.getBoundingClientRect === "function" ? el.getBoundingClientRect() : null;
    const measuredW = (rect && rect.width > 0) ? rect.width : (el.offsetWidth || parseFloat(el.style.width) || fallbackWidth);
    const measuredH = (rect && rect.height > 0) ? rect.height : (el.offsetHeight || parseFloat(el.style.height) || fallbackHeight);
    const rawLeft = Number.isFinite(parseFloat(el.style.left))
        ? parseFloat(el.style.left)
        : (rect && Number.isFinite(rect.left) ? rect.left : margin);
    const rawTop = Number.isFinite(parseFloat(el.style.top))
        ? parseFloat(el.style.top)
        : (rect && Number.isFinite(rect.top) ? rect.top : minTop);
    const maxLeft = Math.max(margin, vw - measuredW - margin);
    const maxTop = Math.max(minTop, vh - measuredH - margin);
    const clampedLeft = Math.round(Math.min(maxLeft, Math.max(margin, rawLeft)));
    const clampedTop = Math.round(Math.min(maxTop, Math.max(minTop, rawTop)));
    el.style.setProperty("position", "fixed", "important");
    el.style.setProperty("left", `${clampedLeft}px`, "important");
    el.style.setProperty("top", `${clampedTop}px`, "important");
    el.style.removeProperty("right");
    el.style.removeProperty("bottom");
}

function _enhanceLiteGraphDialog(el) {
    if (!el || el.nodeType !== 1 || el.dataset?.ssgDialogGuarded === "1") return;
    el.dataset.ssgDialogGuarded = "1";
    let clamping = false;
    const enforceGeometry = () => {
        if (!el.isConnected || clamping) return;
        clamping = true;
        try {
            el.style.setProperty("position", "fixed", "important");
            el.style.setProperty("z-index", "100240", "important");
            clampFloatingOverlayToViewport(el, { minTop: 72, margin: 16, fallbackWidth: 320, fallbackHeight: 96 });
        } finally {
            clamping = false;
        }
    };
    const focusPrimaryInput = () => {
        if (!el.isConnected) return;
        const input = el.querySelector('input:not([type="hidden"]):not([type="button"]):not([type="submit"]), textarea');
        if (input && typeof input.focus === "function") {
            input.focus();
            if (typeof input.select === "function") {
                try { input.select(); } catch (_) {}
            }
        }
    };
    enforceGeometry();
    focusPrimaryInput();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(() => {
            enforceGeometry();
            focusPrimaryInput();
        });
    }
    if (typeof MutationObserver !== "undefined") {
        const attrObs = new MutationObserver(() => {
            if (!el.isConnected) {
                attrObs.disconnect();
                return;
            }
            enforceGeometry();
        });
        attrObs.observe(el, { attributes: true, attributeFilter: ["style", "class"] });
    }
}

function _scanAndEnhanceLiteDialogs(rootNode) {
    if (!rootNode || rootNode.nodeType !== 1) return;
    if (typeof rootNode.matches === "function" && rootNode.matches(LITE_DIALOG_SELECTOR)) {
        _enhanceLiteGraphDialog(rootNode);
    }
    if (typeof rootNode.querySelectorAll === "function") {
        rootNode.querySelectorAll(LITE_DIALOG_SELECTOR).forEach(_enhanceLiteGraphDialog);
    }
}

function ensureLiteDialogGuardObserver() {
    if (_liteDialogObserver || typeof MutationObserver === "undefined" || typeof document === "undefined") return;
    const startObserving = () => {
        if (_liteDialogObserver || !document.body) return;
        _scanAndEnhanceLiteDialogs(document.body);
        _liteDialogObserver = new MutationObserver((mutations) => {
            for (const m of mutations) {
                for (const added of m.addedNodes) {
                    if (added && added.nodeType === 1) {
                        _scanAndEnhanceLiteDialogs(added);
                    }
                }
            }
        });
        _liteDialogObserver.observe(document.body, { childList: true, subtree: true });
    };
    if (document.body) {
        startObserving();
    } else {
        document.addEventListener("DOMContentLoaded", startObserving, { once: true });
    }
}

function ensureHardBypassStyles() {
    if (document.getElementById(HARD_BYPASS_STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = HARD_BYPASS_STYLE_ID;
    style.textContent = `
        .ssg-hard-bypassed-node,
        .ssg-hard-bypassed-widget {
            opacity: 0.42 !important;
            filter: grayscale(0.65) !important;
            transition: opacity 0.15s ease, filter 0.15s ease !important;
        }
        .ssg-hard-bypassed-node .ssg-hard-bypassed-widget {
            opacity: 1 !important;
            filter: none !important;
        }
    `;
    document.head.appendChild(style);
}

function findVueNodeContainer(node) {
    if (!node) return null;
    if (Array.isArray(node.widgets)) {
        for (const w of node.widgets) {
            const el = w?.element || w?.inputEl;
            if (!el || typeof el.closest !== "function") continue;
            const card = el.closest("[data-node-id], .lg-node, .comfy-vue-node, .vue-node");
            if (card && !card.closest(".ssg-hud-container") && !card.closest(".ssg-deck-backdrop")) {
                return card;
            }
        }
    }
    if (node.id !== undefined && node.id !== null) {
        const candidates = document.querySelectorAll(`[data-node-id="${node.id}"]`);
        for (const el of candidates) {
            if (el && !el.closest(".ssg-hud-container") && !el.closest(".ssg-deck-backdrop")) {
                return el;
            }
        }
    }
    return null;
}

export function isNodeHardBypassed(node) {
    return isSocketHardBypassed(node);
}

export function applyHardBypassVisualState(node, isHardBypassed = null) {
    if (!node) return false;
    const dimmed = (isHardBypassed === null || isHardBypassed === undefined)
        ? isNodeHardBypassed(node)
        : Boolean(isHardBypassed);
    const widgetCount = Array.isArray(node.widgets) ? node.widgets.length : 0;
    const nextSig = `${node.id}_${dimmed ? 1 : 0}_${widgetCount}`;

    if (node._ssgHardBypassDomSig === nextSig && node._ssgHardBypassed === dimmed) {
        const cachedCard = node._ssgHardBypassVueCard;
        const cardMatches = !cachedCard
            ? true
            : Boolean(
                cachedCard.isConnected !== false &&
                Boolean(cachedCard.classList?.contains?.("ssg-hard-bypassed-node")) === dimmed
            );
        let widgetsMatch = true;
        const cachedWidgets = node._ssgHardBypassWidgetEls;
        if (Array.isArray(cachedWidgets)) {
            for (const el of cachedWidgets) {
                if (!el || el.isConnected === false || Boolean(el.classList?.contains?.("ssg-hard-bypassed-widget")) !== dimmed) {
                    widgetsMatch = false;
                    break;
                }
            }
        }
        if (cardMatches && widgetsMatch) {
            return dimmed;
        }
    }

    ensureHardBypassStyles();
    const prevDimmed = node._ssgHardBypassed;
    node._ssgHardBypassed = dimmed;

    const vueCard = findVueNodeContainer(node);
    if (vueCard && vueCard.classList) {
        vueCard.classList.toggle("ssg-hard-bypassed-node", dimmed);
    }
    node._ssgHardBypassVueCard = vueCard || null;

    const touchedWidgetEls = [];
    if (Array.isArray(node.widgets)) {
        for (const w of node.widgets) {
            if (!w) continue;
            for (const key of ["element", "inputEl"]) {
                const el = w[key];
                if (!el) continue;
                const domWrapper = el.closest?.(".dom-widget");
                if (domWrapper && domWrapper.classList) {
                    domWrapper.classList.toggle("ssg-hard-bypassed-widget", dimmed);
                    touchedWidgetEls.push(domWrapper);
                } else if (el.classList) {
                    el.classList.toggle("ssg-hard-bypassed-widget", dimmed);
                    touchedWidgetEls.push(el);
                }
            }
        }
    }
    node._ssgHardBypassWidgetEls = touchedWidgetEls;
    node._ssgHardBypassDomSig = nextSig;

    if (prevDimmed !== dimmed && (prevDimmed !== undefined || dimmed)) {
        if (typeof node.updateStatusBanner === "function") {
            try { node.updateStatusBanner(); } catch (_) {}
        }
        if (typeof node.updateTelemetryWidget === "function") {
            try { node.updateTelemetryWidget(); } catch (_) {}
        }
        if (typeof node.updateSocketBannerState === "function") {
            try { node.updateSocketBannerState(); } catch (_) {}
        }
    }

    return dimmed;
}

export function clearHardBypassState(node) {
    if (!node) return;
    if (node.mode === 4) {
        node.mode = 0;
    }
    const targetSocket = node.properties?.target_socket ||
        node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = (targetSocket && targetSocket !== "None" && targetSocket !== "No Sockets Available" && targetSocket !== "Unbound")
        ? getSocketNodeForChannel(targetSocket)
        : null;
    if (socketNode) {
        if (socketNode.mode === 4) {
            socketNode.mode = 0;
        }
        if (socketNode.properties && socketNode.properties.bypass) {
            socketNode.properties.bypass = false;
        }
        if (typeof socketNode.updateSocketBannerState === "function") {
            socketNode.updateSocketBannerState();
        }
        applyHardBypassVisualState(socketNode, false);
        socketNode.setDirtyCanvas?.(true, true);
    }
    applyHardBypassVisualState(node, false);
    window.dispatchEvent(new CustomEvent("ssg:hard_bypass_changed", {
        detail: { node_id: node.id, bypassed: false }
    }));
    if (app?.graph) {
        app.graph._version = (app.graph._version || 0) + 1;
        app.graph.setDirtyCanvas(true, true);
    }
    if (app?.canvas) {
        app.canvas.setDirty(true, true);
    }
}

export function syncAllHardBypassVisuals(appInstance = null) {
    const activeApp = appInstance || app;
    const graph = appInstance ? appInstance.graph : activeApp?.graph;
    if (!graph) return;
    const targetCanvasId = getCanvasIdForGraph(graph);
    const activeCanvasId = app?.graph ? getCanvasIdForGraph(app.graph) : targetCanvasId;
    const isTargetActiveCanvas = (targetCanvasId === activeCanvasId);

    const allNodes = [];
    const visited = new Set();
    const collect = (g) => {
        if (!g || visited.has(g)) return;
        if (g !== graph && getCanvasIdForGraph(g) !== targetCanvasId) return;
        visited.add(g);
        const list = g._nodes || g.nodes || [];
        for (const n of list) {
            if (!n) continue;
            allNodes.push(n);
            if (n.subgraph) collect(n.subgraph);
            if (n.innerGraph) collect(n.innerGraph);
        }
    };
    collect(graph);

    let anyChanged = false;
    for (const n of allNodes) {
        if (!n) continue;
        const typeStr = String(n.type || n.comfyClass || "");
        if (!typeStr.startsWith("SSG")) continue;
        const prev = n._ssgHardBypassed;
        const next = applyHardBypassVisualState(n);
        if (prev !== undefined && prev !== next) {
            anyChanged = true;
        }
    }
    if (anyChanged && isTargetActiveCanvas && !_isSyncingHardBypassHUD) {
        _isSyncingHardBypassHUD = true;
        try {
            if (typeof window.SSG_updateHUDState === "function") {
                window.SSG_updateHUDState(activeApp);
            }
            activeApp?.canvas?.setDirty?.(true, true);
        } finally {
            _isSyncingHardBypassHUD = false;
        }
    }
}

function ensureGlobalHardBypassShortcutHook() {
    if (_hardBypassKeyHookInstalled) return;
    _hardBypassKeyHookInstalled = true;
    window.addEventListener("keyup", (e) => {
        if ((e.ctrlKey || e.metaKey) && (e.key === "b" || e.key === "B")) {
            setTimeout(() => {
                syncAllHardBypassVisuals(app);
                if (typeof window.SSG_updateHUDState === "function") {
                    window.SSG_updateHUDState(app);
                }
            }, 40);
        }
    });
}

window.SSG_applyHardBypassVisualState = applyHardBypassVisualState;
window.SSG_syncAllHardBypassVisuals = syncAllHardBypassVisuals;
window.SSG_isNodeHardBypassed = isNodeHardBypassed;
window.SSG_clearHardBypassState = clearHardBypassState;
ensureLiteDialogGuardObserver();

export function ensureAlienwareModalStyles() {
    ensureLiteDialogGuardObserver();
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
        .litegraph.liteprompt,
        .liteprompt,
        .graphdialog,
        .litedialog {
            position: fixed !important;
            z-index: 100240 !important;
            background: #0d1117 !important;
            border: 1px solid ${AW_BLUE} !important;
            box-shadow: 0 16px 48px rgba(0, 0, 0, 0.95), 0 0 0 1px rgba(0, 229, 255, 0.35) !important;
            border-radius: 6px !important;
            color: #ffffff !important;
        }
        .liteprompt input,
        .graphdialog input,
        .litedialog input {
            background: #161b22 !important;
            border: 1px solid #242c37 !important;
            color: #ffffff !important;
            font-family: monospace !important;
            outline: none !important;
        }
        .liteprompt input:focus,
        .graphdialog input:focus,
        .litedialog input:focus {
            border-color: ${AW_BLUE} !important;
        }
        .ssg-elevated-prompt-backdrop {
            position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important;
            z-index: 100250 !important; background: rgba(4, 6, 8, 0.72) !important; backdrop-filter: blur(4px) !important;
            display: flex !important; align-items: center !important; justify-content: center !important;
            padding: 72px 16px 16px 16px !important; box-sizing: border-box !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
        }
        .ssg-elevated-prompt-box {
            width: min(440px, calc(100vw - 32px)) !important; max-height: calc(100vh - 88px) !important;
            background: #0D1117 !important; border: 1px solid ${AW_BLUE} !important; border-radius: 8px !important;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.95), 0 0 18px rgba(0, 229, 255, 0.25) !important;
            color: #F8FAFC !important; display: flex !important; flex-direction: column !important;
            overflow: hidden !important; box-sizing: border-box !important;
        }
        .ssg-elevated-prompt-header {
            display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 10px !important;
            padding: 10px 14px !important; background: #090C10 !important; border-bottom: 1px solid #1E293B !important; user-select: none !important;
        }
        .ssg-elevated-prompt-title {
            font-family: monospace !important; font-size: 12px !important; font-weight: 800 !important;
            color: ${AW_BLUE} !important; letter-spacing: 0.06em !important; text-transform: uppercase !important;
        }
        .ssg-elevated-prompt-close {
            background: transparent !important; border: none !important; color: #94A3B8 !important; font-size: 15px !important;
            font-weight: 700 !important; cursor: pointer !important; padding: 2px 6px !important; border-radius: 4px !important; line-height: 1 !important;
        }
        .ssg-elevated-prompt-close:hover { color: #F43F5E !important; background: rgba(244, 63, 94, 0.12) !important; }
        .ssg-elevated-prompt-body { padding: 14px !important; display: flex !important; flex-direction: column !important; gap: 10px !important; }
        .ssg-elevated-prompt-label { font-family: monospace !important; font-size: 11px !important; font-weight: 600 !important; color: #CBD5E1 !important; line-height: 1.4 !important; }
        .ssg-elevated-prompt-input {
            width: 100% !important; background: #161B22 !important; border: 1px solid #30363D !important; border-radius: 4px !important;
            color: #FFFFFF !important; font-family: monospace !important; font-size: 12px !important; padding: 8px 10px !important;
            outline: none !important; box-sizing: border-box !important; transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }
        .ssg-elevated-prompt-input:focus { border-color: ${AW_BLUE} !important; box-shadow: 0 0 0 2px rgba(0, 229, 255, 0.22) !important; }
        .ssg-elevated-prompt-actions {
            display: flex !important; align-items: center !important; justify-content: flex-end !important; gap: 8px !important;
            padding: 10px 14px !important; background: #090C10 !important; border-top: 1px solid #1E293B !important;
        }
        .ssg-elevated-prompt-btn {
            font-family: monospace !important; font-size: 11px !important; font-weight: 700 !important;
            padding: 6px 14px !important; border-radius: 4px !important; cursor: pointer !important; transition: all 0.15s ease !important;
        }
        .ssg-elevated-prompt-btn.cancel { background: #161B22 !important; border: 1px solid #30363D !important; color: #94A3B8 !important; }
        .ssg-elevated-prompt-btn.cancel:hover { color: #FFFFFF !important; border-color: #64748B !important; }
        .ssg-elevated-prompt-btn.confirm { background: rgba(0, 229, 255, 0.14) !important; border: 1px solid ${AW_BLUE} !important; color: ${AW_BLUE} !important; }
        .ssg-elevated-prompt-btn.confirm:hover { background: ${AW_BLUE} !important; color: #0B0D10 !important; box-shadow: 0 0 10px rgba(0, 229, 255, 0.45) !important; }
        .ssg-deck-backdrop {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            background: rgba(4, 6, 8, 0.85);
            backdrop-filter: blur(8px);
            z-index: 100050;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace;
            color: #d1d5db;
            user-select: auto;
            box-sizing: border-box;
            padding: clamp(12px, 2vw, 24px);
        }
        .ssg-deck-window {
            width: clamp(960px, 90vw, 1560px);
            height: clamp(580px, 86vh, 960px);
            max-width: calc(100vw - 32px);
            max-height: calc(100vh - 32px);
            background: #090c10;
            border: 1px solid #1e293b;
            border-radius: 8px;
            box-shadow: 0 16px 48px rgba(0, 0, 0, 0.95);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            box-sizing: border-box;
            position: relative;
        }
        .ssg-deck-header {
            height: 44px;
            background: #0d1117;
            border-bottom: 1px solid #1e293b;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 16px;
            flex-shrink: 0;
            user-select: none;
            gap: 10px;
            box-sizing: border-box;
        }
        .ssg-deck-header-left {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-shrink: 0;
        }
        .ssg-deck-banner-title {
            font-family: monospace;
            font-size: 13px;
            font-weight: 800;
            color: #f8fafc;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .ssg-deck-bus-chip {
            background: var(--ssg-bus-bg, rgba(0, 229, 255, 0.15));
            border: none;
            color: var(--ssg-bus-fg, ${AW_BLUE});
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 4px;
            cursor: pointer;
            transition: background-color 0.15s ease, color 0.15s ease, filter 0.15s ease;
        }
        .ssg-deck-bus-chip:hover {
            background: var(--ssg-bus-hover-bg, rgba(0, 229, 255, 0.28));
            color: var(--ssg-bus-hover-fg, #E0FBFF);
            filter: brightness(1.08);
        }
        .ssg-deck-bus-chip:focus-visible {
            outline: 1px solid var(--ssg-bus-fg, ${AW_BLUE});
            outline-offset: 1px;
        }
        .ssg-deck-bus-chip.bus-lane-0,
        .ssg-deck-bus-chip.parked {
            --ssg-bus-fg: #94A3B8;
            --ssg-bus-bg: rgba(100, 116, 139, 0.15);
            --ssg-bus-hover-bg: rgba(100, 116, 139, 0.28);
            --ssg-bus-hover-fg: #CBD5E1;
        }
        .ssg-deck-bus-chip.bus-lane-1 {
            --ssg-bus-fg: #00E5FF;
            --ssg-bus-bg: rgba(0, 229, 255, 0.15);
            --ssg-bus-hover-bg: rgba(0, 229, 255, 0.28);
            --ssg-bus-hover-fg: #E0FBFF;
        }
        .ssg-deck-bus-chip.bus-lane-2 {
            --ssg-bus-fg: #6ED3B4;
            --ssg-bus-bg: rgba(110, 211, 180, 0.14);
            --ssg-bus-hover-bg: rgba(110, 211, 180, 0.26);
            --ssg-bus-hover-fg: #D4F5EB;
        }
        .ssg-deck-bus-chip.bus-lane-3 {
            --ssg-bus-fg: #C4A1E6;
            --ssg-bus-bg: rgba(196, 161, 230, 0.14);
            --ssg-bus-hover-bg: rgba(196, 161, 230, 0.26);
            --ssg-bus-hover-fg: #ECE0F8;
        }
        .ssg-deck-bus-chip.bus-lane-4 {
            --ssg-bus-fg: #E091A3;
            --ssg-bus-bg: rgba(224, 145, 163, 0.14);
            --ssg-bus-hover-bg: rgba(224, 145, 163, 0.26);
            --ssg-bus-hover-fg: #F6DCE2;
        }
        .ssg-deck-bus-chip.bus-lane-5 {
            --ssg-bus-fg: #DCC978;
            --ssg-bus-bg: rgba(220, 201, 120, 0.14);
            --ssg-bus-hover-bg: rgba(220, 201, 120, 0.26);
            --ssg-bus-hover-fg: #F4ECC7;
        }
        .ssg-deck-arch-chip {
            background: #161b22;
            border: 1px solid #30363d;
            color: #f0f6fc;
            font-family: monospace;
            font-size: 11px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
            letter-spacing: 0.04em;
        }
        .ssg-deck-header-left-rail {
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .ssg-deck-header-center {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            min-width: 0;
        }
        .ssg-deck-header-actions {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-shrink: 0;
        }
        .ssg-deck-header-right-rail {
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .ssg-title-bypass-btn {
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            padding: 4px 10px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
            user-select: none;
            display: inline-flex;
            align-items: center;
            gap: 5px;
        }
        .ssg-title-bypass-btn.active {
            background: rgba(0, 255, 102, 0.12);
            border: 1px solid ${AW_EMERALD};
            color: ${AW_EMERALD};
        }
        .ssg-title-bypass-btn.bypassed {
            background: rgba(245, 158, 11, 0.15);
            border: 1px solid #F59E0B;
            color: #F59E0B;
        }
        .ssg-deck-docs-btn {
            background: transparent;
            border: 1px solid transparent;
            color: #94a3b8;
            font-family: monospace;
            font-size: 12px;
            font-weight: 800;
            padding: 3px 8px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            line-height: 1;
        }
        .ssg-deck-docs-btn:hover {
            color: #00E1FF;
            border-color: rgba(0, 225, 255, 0.45);
            background: rgba(0, 225, 255, 0.1);
        }
        .ssg-deck-reset-btn {
            background: transparent;
            border: 1px solid transparent;
            color: #94a3b8;
            font-family: monospace;
            font-size: 11px;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        .ssg-deck-reset-btn:hover {
            color: #fb923c;
            border-color: rgba(251, 146, 60, 0.4);
            background: rgba(251, 146, 60, 0.1);
        }
        .ssg-deck-matrix-reset-btn {
            background: rgba(239, 68, 68, 0.14);
            border: 1px solid #ef4444;
            color: #f87171;
            font-family: monospace;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 0.04em;
            padding: 3px 9px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            margin-left: 10px;
            flex-shrink: 0;
            white-space: nowrap;
        }
        .ssg-deck-matrix-reset-btn:hover {
            background: #dc2626;
            border-color: #ff6b6b;
            color: #ffffff;
            box-shadow: 0 0 10px rgba(239, 68, 68, 0.45);
        }
        .ssg-matrix-reset-backdrop {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100vh;
            z-index: 100260;
            background: rgba(4, 6, 8, 0.78);
            backdrop-filter: blur(4px);
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 16px;
            box-sizing: border-box;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace;
        }
        .ssg-matrix-reset-box {
            width: min(470px, calc(100vw - 32px));
            background: #0d1117;
            border: 1px solid #ef4444;
            border-radius: 8px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.95), 0 0 20px rgba(239, 68, 68, 0.28);
            color: #f8fafc;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            box-sizing: border-box;
        }
        .ssg-matrix-reset-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            padding: 11px 14px;
            background: linear-gradient(90deg, rgba(127, 29, 29, 0.42), #090c10);
            border-bottom: 1px solid rgba(239, 68, 68, 0.4);
            user-select: none;
        }
        .ssg-matrix-reset-title {
            font-family: monospace;
            font-size: 12px;
            font-weight: 800;
            color: #f87171;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }
        .ssg-matrix-reset-close {
            background: transparent;
            border: none;
            color: #94a3b8;
            font-size: 15px;
            font-weight: 700;
            cursor: pointer;
            padding: 2px 6px;
            border-radius: 4px;
            line-height: 1;
        }
        .ssg-matrix-reset-close:hover {
            color: #f87171;
            background: rgba(239, 68, 68, 0.14);
        }
        .ssg-matrix-reset-body {
            padding: 15px 16px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            font-size: 12px;
            line-height: 1.5;
            color: #cbd5e1;
        }
        .ssg-matrix-reset-module {
            display: inline-flex;
            align-self: flex-start;
            font-family: monospace;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.05em;
            color: #fca5a5;
            background: rgba(239, 68, 68, 0.12);
            border: 1px solid rgba(239, 68, 68, 0.4);
            border-radius: 4px;
            padding: 2px 7px;
            text-transform: uppercase;
        }
        .ssg-matrix-reset-desc {
            color: #cbd5e1;
            font-size: 12px;
            line-height: 1.5;
            white-space: pre-line;
        }
        .ssg-matrix-reset-actions {
            display: flex;
            align-items: center;
            justify-content: flex-end;
            gap: 8px;
            padding: 11px 14px;
            background: #090c10;
            border-top: 1px solid #1e293b;
        }
        .ssg-matrix-reset-btn {
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            padding: 6px 14px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .ssg-matrix-reset-btn:disabled {
            opacity: 0.55;
            cursor: wait;
        }
        .ssg-matrix-reset-btn.cancel {
            background: #161b22;
            border: 1px solid #30363d;
            color: #94a3b8;
        }
        .ssg-matrix-reset-btn.cancel:hover {
            color: #ffffff;
            border-color: #64748b;
        }
        .ssg-matrix-reset-btn.confirm {
            background: rgba(239, 68, 68, 0.18);
            border: 1px solid #ef4444;
            color: #f87171;
            font-weight: 800;
        }
        .ssg-matrix-reset-btn.confirm:hover:not(:disabled) {
            background: #dc2626;
            border-color: #ff6b6b;
            color: #ffffff;
            box-shadow: 0 0 12px rgba(239, 68, 68, 0.45);
        }
        .ssg-deck-close-btn {
            background: transparent;
            border: none;
            color: #64748b;
            font-size: 16px;
            font-weight: 700;
            cursor: pointer;
            padding: 2px 6px;
            border-radius: 4px;
            transition: all 0.15s ease;
            margin-left: 4px;
        }
        .ssg-deck-close-btn:hover {
            color: #f43f5e;
            background: rgba(244, 63, 94, 0.1);
        }
        .ssg-deck-body,
        .ssg-modal-body {
            display: flex;
            flex: 1;
            min-height: 0;
            overflow: hidden;
            box-sizing: border-box;
            position: relative;
        }
        .ssg-deck-sidebar,
        .ssg-modal-sidebar {
            width: clamp(190px, 16vw, 240px);
            background: #0d1117;
            border-right: 1px solid #1e293b;
            display: flex;
            flex-direction: column;
            padding: 12px 8px;
            gap: 6px;
            flex-shrink: 0;
            overflow-y: auto;
            box-sizing: border-box;
            user-select: none;
        }
        .ssg-deck-tab-btn {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 6px;
            color: #94a3b8;
            font-size: 12px;
            font-weight: 600;
            padding: 10px 12px;
            text-align: left;
            cursor: pointer;
            transition: all 0.15s ease;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .ssg-deck-tab-btn:hover {
            background: rgba(30, 41, 59, 0.5);
            color: #f1f5f9;
        }
        .ssg-deck-tab-btn.active {
            background: rgba(0, 229, 255, 0.08);
            border-color: rgba(0, 229, 255, 0.4);
            color: ${AW_BLUE};
        }
        .ssg-deck-tab-badge {
            font-size: 10px;
            font-family: monospace;
            padding: 1px 6px;
            border-radius: 10px;
            background: rgba(0, 229, 255, 0.15);
            color: ${AW_BLUE};
            border: 1px solid rgba(0, 229, 255, 0.35);
        }
        .ssg-deck-content {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
            background: #07090c;
            display: flex;
            flex-direction: column;
            gap: 16px;
            box-sizing: border-box;
        }
        .ssg-chassis-stage {
            flex: 1;
            min-height: 0;
            min-width: 0;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            box-sizing: border-box;
            position: relative;
            background: #07090c;
        }
        .ssg-floating-drawer {
            position: absolute;
            bottom: 0;
            left: 0;
            right: 0;
            height: 220px;
            background: #0a0d12;
            border-top: 1px solid #1e293b;
            box-shadow: 0 -8px 24px rgba(0, 0, 0, 0.75);
            z-index: 100;
            display: flex;
            flex-direction: column;
            box-sizing: border-box;
            transition: transform 0.22s cubic-bezier(0.4, 0, 0.2, 1);
            transform: translateY(calc(100% - 24px));
        }
        .ssg-floating-drawer.open {
            transform: translateY(0);
        }
        .ssg-floating-drawer-handle {
            height: 24px;
            background: #111620;
            border-bottom: 1px solid #1e293b;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 14px;
            cursor: pointer;
            user-select: none;
            font-family: monospace;
            font-size: 10px;
            font-weight: 700;
            color: #94a3b8;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .ssg-floating-drawer-handle:hover {
            color: ${AW_BLUE};
            background: #161c28;
        }
        .ssg-floating-drawer-content {
            flex: 1;
            padding: 12px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 8px;
            box-sizing: border-box;
        }
        .ssg-deck-card {
            background: #101419;
            border: 1px solid #1e293b;
            border-radius: 6px;
            padding: 14px;
            display: flex;
            flex-direction: column;
            gap: 12px;
            box-sizing: border-box;
        }
        .ssg-deck-card-title {
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            color: ${AW_BLUE};
            text-transform: uppercase;
            letter-spacing: 0.05em;
            border-bottom: 1px solid #1e2530;
            padding-bottom: 6px;
            user-select: none;
        }
        .ssg-deck-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            min-height: 34px;
            gap: 10px;
            box-sizing: border-box;
        }
        .ssg-deck-row label {
            font-size: 11px;
            font-weight: 600;
            color: #94a3b8;
        }
        .ssg-deck-input-text {
            background: #0d1117;
            border: 1px solid #242c37;
            color: #f1f5f9;
            font-size: 11px;
            padding: 6px 10px;
            border-radius: 4px;
            flex: 1;
            outline: none;
            box-sizing: border-box;
        }
        .ssg-deck-input-text:focus {
            border-color: ${AW_BLUE};
        }
        .ssg-deck-chip-group {
            display: flex;
            align-items: center;
            gap: 6px;
            flex-wrap: wrap;
            user-select: none;
        }
        .ssg-deck-chip {
            background: #161b22;
            border: 1px solid #242c37;
            color: #94a3b8;
            font-size: 11px;
            font-weight: 600;
            padding: 5px 10px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .ssg-deck-chip:hover {
            color: #f8fafc;
            border-color: #3b4252;
        }
        .ssg-deck-chip.active {
            background: rgba(0, 229, 255, 0.12);
            border-color: ${AW_BLUE};
            color: ${AW_BLUE};
        }
    `;
    document.head.appendChild(style);
}
export function closeActiveModal() {
    if (typeof activeModalEscapeHandler === "function") {
        window.removeEventListener("keydown", activeModalEscapeHandler, true);
        activeModalEscapeHandler = null;
    }
    const onCloseFn = activeModalOnClose;
    activeModalOnClose = null;
    if (typeof onCloseFn === "function") {
        try {
            onCloseFn();
        } catch (_) {}
    }
    if (typeof activeModalUnsubscribe === "function") {
        try {
            activeModalUnsubscribe();
        } catch (_) {}
        activeModalUnsubscribe = null;
    }
    if (activeOpenModal && activeOpenModal.parentNode) {
        activeOpenModal.parentNode.removeChild(activeOpenModal);
    }
    activeOpenModal = null;
}

export function openElevatedPromptDialog({
    title = "SSG Input",
    label = "",
    defaultValue = "",
    placeholder = "",
    confirmText = "Confirm",
    cancelText = "Cancel",
    onConfirm = null,
    onCancel = null
} = {}) {
    ensureAlienwareModalStyles();
    if (typeof _activeElevatedPromptCleanup === "function") {
        _activeElevatedPromptCleanup(false);
    }

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-elevated-prompt-backdrop";
    backdrop.style.position = "fixed";
    backdrop.style.zIndex = "100250";

    const box = document.createElement("div");
    box.className = "ssg-elevated-prompt-box";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");

    const header = document.createElement("div");
    header.className = "ssg-elevated-prompt-header";
    const titleEl = document.createElement("span");
    titleEl.className = "ssg-elevated-prompt-title";
    titleEl.textContent = String(title || "SSG Input");
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-elevated-prompt-close";
    closeBtn.textContent = "✕";
    closeBtn.title = "Cancel (Escape)";
    header.appendChild(titleEl);
    header.appendChild(closeBtn);

    const body = document.createElement("div");
    body.className = "ssg-elevated-prompt-body";
    if (label) {
        const labelEl = document.createElement("label");
        labelEl.className = "ssg-elevated-prompt-label";
        labelEl.textContent = String(label);
        body.appendChild(labelEl);
    }
    const input = document.createElement("input");
    input.type = "text";
    input.className = "ssg-elevated-prompt-input";
    input.value = defaultValue !== undefined && defaultValue !== null ? String(defaultValue) : "";
    if (placeholder) input.placeholder = String(placeholder);
    body.appendChild(input);

    const actions = document.createElement("div");
    actions.className = "ssg-elevated-prompt-actions";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-elevated-prompt-btn cancel";
    cancelBtn.textContent = String(cancelText || "Cancel");
    const confirmBtn = document.createElement("button");
    confirmBtn.type = "button";
    confirmBtn.className = "ssg-elevated-prompt-btn confirm";
    confirmBtn.textContent = String(confirmText || "Confirm");
    actions.appendChild(cancelBtn);
    actions.appendChild(confirmBtn);

    box.appendChild(header);
    box.appendChild(body);
    box.appendChild(actions);
    backdrop.appendChild(box);

    let closed = false;
    const cleanup = (triggerCancel = false) => {
        if (closed) return;
        closed = true;
        window.removeEventListener("keydown", onWindowKeyDown, true);
        window.removeEventListener("keyup", onWindowKeyUp, true);
        if (_activeElevatedPromptCleanup === cleanup) _activeElevatedPromptCleanup = null;
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
        if (triggerCancel && typeof onCancel === "function") {
            try { onCancel(); } catch (_) {}
        }
    };

    const handleConfirm = () => {
        if (closed) return;
        const val = input.value;
        cleanup(false);
        if (typeof onConfirm === "function") onConfirm(val);
    };
    const handleCancel = () => cleanup(true);

    const onWindowKeyDown = (e) => {
        if (closed) return;
        if (e.key === "Escape") {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            handleCancel();
            return;
        }
        if (e.key === "Enter" && (e.target === input || box.contains(e.target))) {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            handleConfirm();
            return;
        }
        if (backdrop.contains(e.target) || e.target === document.body) {
            e.stopPropagation();
            e.stopImmediatePropagation();
        }
    };
    const onWindowKeyUp = (e) => {
        if (closed) return;
        if (backdrop.contains(e.target) || e.target === document.body) {
            e.stopPropagation();
            e.stopImmediatePropagation();
        }
    };

    ["pointerdown", "pointermove", "pointerup", "mousedown", "mousemove", "mouseup", "click", "dblclick", "wheel"].forEach((evtName) => {
        backdrop.addEventListener(evtName, (e) => {
            e.stopPropagation();
            if (evtName === "wheel") e.stopImmediatePropagation();
        }, { passive: false });
    });

    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) { e.preventDefault(); handleCancel(); }
    });
    closeBtn.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); handleCancel(); });
    cancelBtn.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); handleCancel(); });
    confirmBtn.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); handleConfirm(); });

    _activeElevatedPromptCleanup = cleanup;
    window.addEventListener("keydown", onWindowKeyDown, true);
    window.addEventListener("keyup", onWindowKeyUp, true);
    document.body.appendChild(backdrop);

    const focusInput = () => {
        if (closed || !input.isConnected) return;
        input.focus();
        if (typeof input.select === "function") {
            try { input.select(); } catch (_) {}
        }
    };
    focusInput();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(focusInput);
    }

    return { backdrop, box, input, close: handleCancel, confirm: handleConfirm };
}
export function applyLiteGraphGuard(element) {
    if (!element) return;
    const guardedEvents = ['pointerdown', 'pointermove', 'pointerup', 'mousedown', 'mousemove', 'mouseup', 'click', 'dblclick', 'wheel', 'keydown', 'keyup'];
    guardedEvents.forEach(eventType => {
        element.addEventListener(eventType, (event) => {
            const isMenu = event.target.classList?.contains('ssg-dropdown') || 
                           event.target.closest?.('.ssg-dropdown') ||
                           event.target.tagName?.toLowerCase() === 'select';
            if (!isMenu) {
                event.stopPropagation();
            }
            if (eventType === 'wheel' || eventType === 'keydown' || eventType === 'keyup') {
                event.stopImmediatePropagation();
            }
        }, { passive: false });
    });
}
export const applyGraphGuard = applyLiteGraphGuard;
export function createModalShell(moduleName, busLane = 1, modelFamily = "FLUX.2 KLEIN 9B", onCloseCallback = null, hostNode = null, options = null) {
    ensureAlienwareModalStyles();
    closeActiveModal();
    let effectiveCallback = null;
    let effectiveLane = 1;
    let effectiveArch = "FLUX.2 KLEIN 9B";
    if (typeof busLane === "function") {
        effectiveCallback = busLane;
    } else if (typeof modelFamily === "function") {
        effectiveLane = busLane ?? 1;
        effectiveCallback = modelFamily;
    } else {
        effectiveLane = busLane !== undefined ? busLane : 1;
        effectiveArch = (typeof modelFamily === "string" && modelFamily.length > 0) ? modelFamily : "FLUX.2 KLEIN 9B";
        effectiveCallback = onCloseCallback;
    }
    if (hostNode) {
        const signal = SSGBusEngine.getHighwaySignal(hostNode);
        if (signal && signal.is_bound) {
            effectiveLane = signal.lane ?? effectiveLane;
            if (signal.spec?.display_name) {
                effectiveArch = signal.spec.display_name;
            }
        }
    }
    const backdrop = document.createElement("div");
    backdrop.className = "ssg-deck-backdrop";
    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) {
            closeActiveModal();
        }
        e.stopPropagation();
    });
    backdrop.addEventListener("keydown", (e) => e.stopPropagation());
    backdrop.addEventListener("keyup", (e) => e.stopPropagation());
    const win = document.createElement("div");
    win.className = "ssg-deck-window";
    win.addEventListener("pointerdown", (e) => e.stopPropagation());
    win.addEventListener("mousedown", (e) => e.stopPropagation());
    win.addEventListener("pointerup", (e) => e.stopPropagation());
    win.addEventListener("mouseup", (e) => e.stopPropagation());
    win.addEventListener("click", (e) => e.stopPropagation());
    win.addEventListener("dblclick", (e) => e.stopPropagation());
    const header = document.createElement("div");
    header.className = "ssg-deck-header";
    const leftGroup = document.createElement("div");
    leftGroup.className = "ssg-deck-header-left";
    const bannerTitle = document.createElement("span");
    bannerTitle.className = "ssg-deck-banner-title";
    bannerTitle.textContent = (moduleName || "SSG MODULE").trim().toUpperCase();
    const busBtn = document.createElement("button");
    const archBadge = document.createElement("span");
    archBadge.className = "ssg-deck-arch-chip";
    function syncHeaderTelemetry(signal = null) {
        const sig = signal || (hostNode ? SSGBusEngine.getHighwaySignal(hostNode) : null);
        let curLane = effectiveLane;
        let curArch = effectiveArch;
        if (sig && sig.is_bound) {
            curLane = sig.lane ?? curLane;
            if (sig.spec?.display_name) {
                curArch = sig.spec.display_name;
            }
        }
        const isParked = (curLane === 0);
        applyBusLaneChipState(busBtn, curLane, {
            title: isParked
                ? "Socket is parked on Lane 0 (Click to activate B1)"
                : "Click to cycle active bus lane (B1 - B5)"
        });
        archBadge.textContent = String(curArch).replace(/[\[\]]/g, "").trim().toUpperCase();
    }
    syncHeaderTelemetry();
    busBtn.addEventListener("click", () => {
        const targetSocket = hostNode?.properties?.target_socket ||
            hostNode?.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        if (socketNode && typeof socketNode.setBusLane === "function") {
            const curLane = socketNode.properties?.bus_lane ?? 0;
            const nextLane = (curLane >= 5 || curLane === 0) ? 1 : curLane + 1;
            socketNode.setBusLane(nextLane);
            syncHeaderTelemetry();
        }
    });
    leftGroup.appendChild(bannerTitle);
    leftGroup.appendChild(busBtn);
    leftGroup.appendChild(archBadge);
    const centerGroup = document.createElement("div");
    centerGroup.className = "ssg-deck-header-center";
    const actionsGroup = document.createElement("div");
    actionsGroup.className = "ssg-deck-header-actions";
    let docsBtn = null;
    const shellManualId = options && typeof options === "object" ? options.manualId : null;
    const shellManualTitle = (options && typeof options === "object" && options.manualTitle)
        ? options.manualTitle
        : (moduleName || "SSG Module");
    if (shellManualId) {
        docsBtn = document.createElement("button");
        docsBtn.type = "button";
        docsBtn.className = "ssg-deck-docs-btn";
        docsBtn.textContent = "?";
        docsBtn.title = `Open ${shellManualTitle} Manual`;
        docsBtn.setAttribute("aria-label", `Open ${shellManualTitle} Manual`);
        docsBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            openManualViewer(shellManualId, { title: shellManualTitle });
        });
        actionsGroup.appendChild(docsBtn);
    }
    const closeBtn = document.createElement("button");
    closeBtn.className = "ssg-deck-close-btn";
    closeBtn.textContent = "✕";
    closeBtn.title = "Close Modal";
    closeBtn.addEventListener("click", () => {
        if (typeof effectiveCallback === "function") effectiveCallback();
        closeActiveModal();
    });
    actionsGroup.appendChild(closeBtn);
    header.appendChild(leftGroup);
    header.appendChild(centerGroup);
    header.appendChild(actionsGroup);
    win.appendChild(header);
    const body = document.createElement("div");
    body.className = "ssg-deck-body ssg-modal-body";
    const sidebar = document.createElement("div");
    sidebar.className = "ssg-deck-sidebar ssg-modal-sidebar";
    const content = document.createElement("div");
    content.className = "ssg-deck-content";
    body.appendChild(sidebar);
    body.appendChild(content);
    win.appendChild(body);
    backdrop.appendChild(win);
    document.body.appendChild(backdrop);
    activeOpenModal = backdrop;
    activeModalOnClose = (typeof effectiveCallback === "function") ? effectiveCallback : null;
    activeModalEscapeHandler = (e) => {
        if (e.key === "Escape" && activeOpenModal === backdrop) {
            if (hasActiveChildOverlay()) return;
            e.preventDefault();
            e.stopPropagation();
            closeActiveModal();
        }
    };
    window.addEventListener("keydown", activeModalEscapeHandler, true);
    if (hostNode) {
        const unsub = SSGBusEngine.subscribeToBus(hostNode, (signal) => {
            syncHeaderTelemetry(signal);
        });
        activeModalUnsubscribe = unsub;
    }
    return {
        backdrop,
        win,
        header,
        leftGroup,
        centerGroup,
        actionsGroup,
        docsBtn,
        busBtn,
        archBadge,
        sidebar,
        content,
        syncTelemetry: syncHeaderTelemetry,
        close: () => {
            closeActiveModal();
        }
    };
}
export function createMatrixResetConfirmModal({
    moduleName = "SSG MODULE",
    description = null,
    onConfirm = null,
    onCancel = null,
    container = null
} = {}) {
    ensureAlienwareModalStyles();
    const mountRoot = container || document.body;
    const existing = mountRoot.querySelector?.(".ssg-matrix-reset-backdrop")
        || document.querySelector?.(".ssg-matrix-reset-backdrop");
    if (existing && existing.parentNode) {
        existing.parentNode.removeChild(existing);
    }

    const displayModule = String(moduleName || "SSG MODULE").trim().toUpperCase();
    const resolvedDesc = (typeof description === "function" ? description() : description)
        || `This will clear saved per-checkpoint pairings and remembered telemetry overrides for ${displayModule}, restoring baseline Central Model Matrix defaults.\n\nYour standard module workspace reset (↺ RESET) remains separate on the right side of the header.`;

    const overlay = document.createElement("div");
    overlay.className = "ssg-matrix-reset-backdrop";
    applyLiteGraphGuard(overlay);

    const box = document.createElement("div");
    box.className = "ssg-matrix-reset-box";
    box.setAttribute("role", "alertdialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", `${displayModule} Matrix Reset Confirmation`);
    applyLiteGraphGuard(box);

    const header = document.createElement("div");
    header.className = "ssg-matrix-reset-header";
    const titleEl = document.createElement("span");
    titleEl.className = "ssg-matrix-reset-title";
    titleEl.innerHTML = `<span>↺</span><span>MATRIX RESET</span>`;
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-matrix-reset-close";
    closeBtn.textContent = "✕";
    closeBtn.title = "Cancel (Escape)";
    header.appendChild(titleEl);
    header.appendChild(closeBtn);

    const body = document.createElement("div");
    body.className = "ssg-matrix-reset-body";
    const modChip = document.createElement("span");
    modChip.className = "ssg-matrix-reset-module";
    modChip.textContent = displayModule;
    const descEl = document.createElement("div");
    descEl.className = "ssg-matrix-reset-desc";
    descEl.textContent = String(resolvedDesc);
    body.appendChild(modChip);
    body.appendChild(descEl);

    const actions = document.createElement("div");
    actions.className = "ssg-matrix-reset-actions";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-matrix-reset-btn cancel";
    cancelBtn.textContent = "Cancel";
    const confirmBtn = document.createElement("button");
    confirmBtn.type = "button";
    confirmBtn.className = "ssg-matrix-reset-btn confirm";
    confirmBtn.textContent = "Confirm Matrix Reset";
    actions.appendChild(cancelBtn);
    actions.appendChild(confirmBtn);

    box.appendChild(header);
    box.appendChild(body);
    box.appendChild(actions);
    overlay.appendChild(box);

    let closed = false;
    let confirming = false;
    const close = (triggerCancel = false) => {
        if (closed) return;
        closed = true;
        window.removeEventListener("keydown", onKeyDown, true);
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        if (triggerCancel && typeof onCancel === "function") {
            try { onCancel(); } catch (_) {}
        }
    };

    const onKeyDown = (e) => {
        if (closed) return;
        if (e.key === "Escape") {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            if (!confirming) close(true);
        }
    };

    overlay.addEventListener("pointerdown", (e) => {
        if (e.target === overlay && !confirming) {
            e.preventDefault();
            e.stopPropagation();
            close(true);
        }
    });
    closeBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!confirming) close(true);
    });
    cancelBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!confirming) close(true);
    });
    confirmBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (closed || confirming) return;
        confirming = true;
        cancelBtn.disabled = true;
        confirmBtn.disabled = true;
        closeBtn.disabled = true;
        confirmBtn.textContent = "Resetting…";
        try {
            if (typeof onConfirm === "function") {
                await onConfirm();
            }
        } catch (err) {
            console.error("[SSG Matrix Reset] Callback failed:", err);
        } finally {
            confirming = false;
            close(false);
        }
    });

    window.addEventListener("keydown", onKeyDown, true);
    mountRoot.appendChild(overlay);
    if (typeof cancelBtn.focus === "function") {
        try { cancelBtn.focus(); } catch (_) {}
    }

    return {
        backdrop: overlay,
        box,
        cancelBtn,
        confirmBtn,
        close: () => close(true)
    };
}

export function createStandardChassis({
    moduleName = "SSG MODULE",
    busLane = 1,
    modelFamily = "SDXL",
    onClose = null,
    onReset = null,
    onMatrixReset = null,
    matrixResetDescription = null,
    isBypassed = null,
    onBypass = null,
    showNav = true,
    hostNode = null,
    manualId = null,
    manualTitle = null
}) {
    ensureAlienwareModalStyles();
    closeActiveModal();
    let initialLane = busLane !== undefined ? busLane : 1;
    let initialArch = String(modelFamily || "SDXL").replace(/[\[\]]/g, "").trim().toUpperCase();
    if (hostNode) {
        const signal = SSGBusEngine.getHighwaySignal(hostNode);
        if (signal && signal.is_bound) {
            initialLane = signal.lane ?? initialLane;
            if (signal.spec?.display_name) {
                initialArch = signal.spec.display_name.toUpperCase();
            }
        }
    }
    const backdrop = document.createElement("div");
    backdrop.className = "ssg-deck-backdrop";
    applyLiteGraphGuard(backdrop);
    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) {
            closeActiveModal();
        }
    });
    const win = document.createElement("div");
    win.className = "ssg-deck-window";
    applyLiteGraphGuard(win);
    const header = document.createElement("div");
    header.className = "ssg-deck-header";
    const leftAnchor = document.createElement("div");
    leftAnchor.className = "ssg-deck-header-left";
    const bannerTitle = document.createElement("span");
    bannerTitle.className = "ssg-deck-banner-title";
    bannerTitle.textContent = (moduleName || "SSG MODULE").trim().toUpperCase();
    const busBtn = document.createElement("button");
    const archBadge = document.createElement("span");
    archBadge.className = "ssg-deck-arch-chip";
    function syncHeaderTelemetry(signal = null) {
        const sig = signal || (hostNode ? SSGBusEngine.getHighwaySignal(hostNode) : null);
        let curLane = initialLane;
        let curArch = initialArch;
        if (sig && sig.is_bound) {
            curLane = sig.lane ?? curLane;
            if (sig.spec?.display_name) {
                curArch = sig.spec.display_name.toUpperCase();
            }
        }
        const isParked = (curLane === 0);
        applyBusLaneChipState(busBtn, curLane, {
            title: isParked
                ? "Socket is parked on Lane 0 (Click to activate B1)"
                : "Highway Bus Lane (Click to cycle B1 - B5)"
        });
        archBadge.textContent = String(curArch).replace(/[\[\]]/g, "").trim().toUpperCase();
    }
    syncHeaderTelemetry();
    busBtn.addEventListener("click", () => {
        const targetSocket = hostNode?.properties?.target_socket ||
            hostNode?.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        if (socketNode && typeof socketNode.setBusLane === "function") {
            const curLane = socketNode.properties?.bus_lane ?? 0;
            const nextLane = (curLane >= 5 || curLane === 0) ? 1 : curLane + 1;
            socketNode.setBusLane(nextLane);
            syncHeaderTelemetry();
        }
    });
    const leftRail = document.createElement("div");
    leftRail.className = "ssg-deck-header-left-rail";
    let matrixResetBtn = null;
    if (typeof onMatrixReset === "function") {
        matrixResetBtn = document.createElement("button");
        matrixResetBtn.type = "button";
        matrixResetBtn.className = "ssg-deck-matrix-reset-btn";
        matrixResetBtn.innerHTML = `<span>↺</span><span>MATRIX</span>`;
        matrixResetBtn.title = "Matrix Reset: Clear saved per-checkpoint pairings / telemetry overrides and restore Matrix defaults";
        matrixResetBtn.setAttribute("aria-label", `Matrix Reset for ${bannerTitle.textContent}`);
        matrixResetBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            createMatrixResetConfirmModal({
                moduleName: bannerTitle.textContent,
                description: matrixResetDescription,
                onConfirm: onMatrixReset,
                container: backdrop
            });
        });
    }
    leftAnchor.appendChild(bannerTitle);
    leftAnchor.appendChild(busBtn);
    leftAnchor.appendChild(archBadge);
    leftAnchor.appendChild(leftRail);
    if (matrixResetBtn) leftAnchor.appendChild(matrixResetBtn);
    const centerBay = document.createElement("div");
    centerBay.className = "ssg-deck-header-center";
    const rightAnchor = document.createElement("div");
    rightAnchor.className = "ssg-deck-header-actions";
    const rightRail = document.createElement("div");
    rightRail.className = "ssg-deck-header-right-rail";
    let bypassBtn = null;
    let syncBypassBtn = () => {};
    if (typeof onBypass === "function") {
        bypassBtn = document.createElement("button");
        const readBypassed = () => Boolean(typeof isBypassed === "function" ? isBypassed() : isBypassed);
        syncBypassBtn = (explicitVal) => {
            const bypassed = explicitVal !== undefined ? Boolean(explicitVal) : readBypassed();
            bypassBtn.className = `ssg-title-bypass-btn ${bypassed ? "bypassed" : "active"}`;
            bypassBtn.innerHTML = bypassed ? `<span>⚠</span><span>BYPASS</span>` : `<span>⚡</span><span>ACTIVE</span>`;
            bypassBtn.title = bypassed
                ? `${bannerTitle.textContent} Bypassed (Click to activate)`
                : `${bannerTitle.textContent} Active (Click to bypass)`;
        };
        bypassBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const nextState = !readBypassed();
            onBypass(nextState);
            syncBypassBtn();
        });
        syncBypassBtn();
    }
    let docsBtn = null;
    if (manualId) {
        const resolvedManualTitle = manualTitle || moduleName || "SSG Module";
        docsBtn = document.createElement("button");
        docsBtn.type = "button";
        docsBtn.className = "ssg-deck-docs-btn";
        docsBtn.textContent = "?";
        docsBtn.title = `Open ${resolvedManualTitle} Manual`;
        docsBtn.setAttribute("aria-label", `Open ${resolvedManualTitle} Manual`);
        docsBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            openManualViewer(manualId, { title: resolvedManualTitle });
        });
    }
    let resetBtn = null;
    if (typeof onReset === "function") {
        resetBtn = document.createElement("button");
        resetBtn.className = "ssg-deck-reset-btn";
        resetBtn.innerHTML = `<span>↺</span><span>RESET</span>`;
        resetBtn.title = "Factory Reset: Restore module default configuration";
        resetBtn.addEventListener("click", () => {
            const confirmed = window.confirm(`[SSG FACTORY RESET]\nRestore default settings for ${bannerTitle.textContent}?`);
            if (confirmed) onReset();
        });
    }
    const closeBtn = document.createElement("button");
    closeBtn.className = "ssg-deck-close-btn";
    closeBtn.textContent = "✕";
    closeBtn.title = "Close Modal";
    closeBtn.addEventListener("click", () => {
        closeActiveModal();
    });
    rightAnchor.appendChild(rightRail);
    if (bypassBtn) rightAnchor.appendChild(bypassBtn);
    if (resetBtn) rightAnchor.appendChild(resetBtn);
    if (docsBtn) rightAnchor.appendChild(docsBtn);
    rightAnchor.appendChild(closeBtn);
    header.appendChild(leftAnchor);
    header.appendChild(centerBay);
    header.appendChild(rightAnchor);
    win.appendChild(header);
    const body = document.createElement("div");
    body.className = "ssg-deck-body ssg-modal-body";
    let navRail = null;
    if (showNav) {
        navRail = document.createElement("div");
        navRail.className = "ssg-deck-sidebar ssg-modal-sidebar";
        body.appendChild(navRail);
    }
    const mainStage = document.createElement("div");
    mainStage.className = "ssg-chassis-stage";
    body.appendChild(mainStage);
    win.appendChild(body);
    backdrop.appendChild(win);
    document.body.appendChild(backdrop);
    activeOpenModal = backdrop;
    activeModalOnClose = (typeof onClose === "function") ? onClose : null;
    activeModalEscapeHandler = (e) => {
        if (e.key === "Escape" && activeOpenModal === backdrop) {
            if (hasActiveChildOverlay()) return;
            e.preventDefault();
            e.stopPropagation();
            closeActiveModal();
        }
    };
    window.addEventListener("keydown", activeModalEscapeHandler, true);
    if (hostNode) {
        const unsub = SSGBusEngine.subscribeToBus(hostNode, (signal) => {
            syncHeaderTelemetry(signal);
        });
        activeModalUnsubscribe = unsub;
    }
    function createTab(id, label, icon = null, initialBadge = null) {
        if (!navRail) return null;
        const tabBtn = document.createElement("button");
        tabBtn.className = "ssg-deck-tab-btn";
        const textSpan = document.createElement("span");
        textSpan.innerHTML = icon ? `${icon} ${label}` : label;
        tabBtn.appendChild(textSpan);
        let badgeEl = null;
        if (initialBadge !== null && initialBadge !== undefined) {
            badgeEl = document.createElement("span");
            badgeEl.className = "ssg-deck-tab-badge";
            badgeEl.textContent = initialBadge;
            tabBtn.appendChild(badgeEl);
        }
        navRail.appendChild(tabBtn);
        return {
            element: tabBtn,
            setBadge: (val) => {
                if (val === null || val === undefined || val === 0) {
                    if (badgeEl && badgeEl.parentNode) badgeEl.parentNode.removeChild(badgeEl);
                    badgeEl = null;
                } else {
                    if (!badgeEl) {
                        badgeEl = document.createElement("span");
                        badgeEl.className = "ssg-deck-tab-badge";
                        tabBtn.appendChild(badgeEl);
                    }
                    badgeEl.textContent = val;
                }
            }
        };
    }
    function attachFloatingDrawer({ title = "Telemetry & Logs", defaultOpen = false } = {}) {
        const drawer = document.createElement("div");
        drawer.className = `ssg-floating-drawer ${defaultOpen ? "open" : ""}`;
        const handle = document.createElement("div");
        handle.className = "ssg-floating-drawer-handle";
        handle.innerHTML = `<span>${title}</span><span class="ssg-drawer-arrow">${defaultOpen ? "▼" : "▲"}</span>`;
        const drawerContent = document.createElement("div");
        drawerContent.className = "ssg-floating-drawer-content";
        handle.addEventListener("click", () => {
            const isOpen = drawer.classList.toggle("open");
            const arrow = handle.querySelector(".ssg-drawer-arrow");
            if (arrow) arrow.textContent = isOpen ? "▼" : "▲";
        });
        drawer.appendChild(handle);
        drawer.appendChild(drawerContent);
        mainStage.appendChild(drawer);
        return {
            drawer,
            handle,
            content: drawerContent,
            toggle: (openState) => {
                const isOpen = drawer.classList.toggle("open", openState);
                const arrow = handle.querySelector(".ssg-drawer-arrow");
                if (arrow) arrow.textContent = isOpen ? "▼" : "▲";
            }
        };
    }
    return {
        backdrop,
        win,
        header,
        leftAnchor,
        leftRail,
        centerBay,
        rightAnchor,
        rightRail,
        busBtn,
        archBadge,
        bypassBtn,
        syncBypassBtn,
        docsBtn,
        resetBtn,
        matrixResetBtn,
        closeBtn,
        body,
        navRail,
        mainStage,
        createTab,
        attachFloatingDrawer,
        syncTelemetry: syncHeaderTelemetry,
        close: () => {
            closeActiveModal();
        }
    };
}
export function suppressDomManifest(node, widgetNames = ["deck_config", "compiled_positive", "compiled_negative", "salon_config", "generator_enabled"]) {
    if (!node || !node.widgets) return;
    node.widgets.forEach(w => {
        if (widgetNames.includes(w.name)) {
            w.disabled = false;
            w.hidden = true;
            w.options = w.options || {};
            w.options.hidden = true;
            w.computeSize = () => [0, 0];
            w.draw = function () {};
            w.mouse = () => false;
            w.y = -9999;
            for (const key of ["element", "inputEl"]) {
                const el = w[key];
                if (el?.style) {
                    el.style.display = "none";
                }
                const domWrapper = el?.closest?.(".dom-widget");
                if (domWrapper?.style) {
                    domWrapper.style.display = "none";
                    domWrapper.style.pointerEvents = "none";
                }
            }
        }
    });
}
export function updateHUDState(appInstance) {
    if (typeof window.SSG_updateHUDState === "function") {
        window.SSG_updateHUDState(appInstance || app);
    } else if (appInstance?.canvas) {
        appInstance.canvas.setDirty(true, true);
    }
}
export function configureStandardChassis(node, buttonConfig = null, minChassisWidth = CHASSIS_WIDTH_STANDARD) {
    if (!node) return;
    Object.defineProperty(node, "widgets_start_y", {
        get() { return 30; },
        set(_) {},
        configurable: true
    });
    suppressDomManifest(node);
    const origComputeSize = node.computeSize;
    node.computeSize = function (out) {
        let size = null;
        if (origComputeSize) {
            size = origComputeSize.apply(this, arguments);
        }
        const naturalW = size && size[0] ? size[0] : minChassisWidth;
        const naturalH = size && size[1] ? size[1] : 100;
        return [Math.max(minChassisWidth, naturalW), naturalH];
    };
    const origOnResize = node.onResize;
    node.onResize = function (sz) {
        if (origOnResize) origOnResize.apply(this, arguments);
        if (sz && sz[0] < minChassisWidth) {
            sz[0] = minChassisWidth;
        }
        if (this.size && this.size[0] < minChassisWidth) {
            this.size[0] = minChassisWidth;
        }
    };
    if (Array.isArray(node.widgets)) {
        const spacerIdx = node.widgets.findIndex(w => w.ssg_id === "ssg_top_spacer");
        if (spacerIdx !== -1) {
            node.widgets.splice(spacerIdx, 1);
        }
    }
    if (buttonConfig) {
        let deckBtn = node.widgets?.find(w => w.ssg_id === buttonConfig.id);
        if (!deckBtn) {
            deckBtn = node.addWidget("button", buttonConfig.label, null, buttonConfig.onClick, { serialize: false });
            deckBtn.ssg_id = buttonConfig.id;
        } else {
            deckBtn.callback = buttonConfig.onClick;
            if (!deckBtn.options) deckBtn.options = {};
            deckBtn.options.serialize = false;
        }
        deckBtn.name = buttonConfig.label;
        deckBtn.label = buttonConfig.label;
    }
    if (Array.isArray(node.widgets)) {
        const socketW = node.widgets.find(w => w.name === "target_socket");
        const btnW = node.widgets.find(w => w.ssg_id === (buttonConfig?.id || "ssg_module_settings_btn") || (w.type === "button" && w.name === (buttonConfig?.label || "⚙ Advanced Settings")));
        const ordered = [socketW, btnW].filter(Boolean);
        const orderedSet = new Set(ordered);
        const remaining = node.widgets.filter(w => !orderedSet.has(w));
        node.widgets = [...ordered, ...remaining];
    }
    if (!node._ssgArrangeHooked) {
        const origOnAdded = node.onAdded;
        node.onAdded = function (graph) {
            if (origOnAdded) origOnAdded.apply(this, arguments);
            if (this.graph && typeof this.arrange === "function") {
                this.arrange();
            }
            if (!isCanvasHydrating(this)) {
                applyHardBypassVisualState(this);
                if (this.setDirtyCanvas) this.setDirtyCanvas(true, true);
            }
        };
        const origOnConfigure = node.onConfigure;
        node.onConfigure = function () {
            if (origOnConfigure) origOnConfigure.apply(this, arguments);
            if (this.graph && typeof this.arrange === "function") {
                this.arrange();
            }
            if (!isCanvasHydrating(this)) {
                applyHardBypassVisualState(this);
                if (this.setDirtyCanvas) this.setDirtyCanvas(true, true);
            }
        };
        node._ssgArrangeHooked = true;
    }
    if (!node._ssgHardBypassHooked) {
        node._ssgHardBypassHooked = true;
        ensureGlobalHardBypassShortcutHook();
        node._ssgSyncHardBypass = () => applyHardBypassVisualState(node);

        const syncPartnerSocketAndHUD = (targetNode, dimmed) => {
            const targetSock = targetNode.properties?.target_socket ||
                targetNode.widgets?.find(w => w.name === "target_socket")?.value;
            const sockNode = (targetSock && targetSock !== "None" && targetSock !== "No Sockets Available" && targetSock !== "Unbound")
                ? getSocketNodeForChannel(targetSock)
                : null;
            if (sockNode) {
                if (typeof sockNode.updateSocketBannerState === "function") {
                    sockNode.updateSocketBannerState();
                }
                applyHardBypassVisualState(sockNode, sockNode.mode === 4 || targetNode.mode === 4 || Boolean(sockNode.properties?.bypass));
                sockNode.setDirtyCanvas?.(true, true);
            }
            if (!_isSyncingHardBypassHUD && typeof window.SSG_updateHUDState === "function") {
                _isSyncingHardBypassHUD = true;
                try {
                    window.SSG_updateHUDState(app);
                } finally {
                    _isSyncingHardBypassHUD = false;
                }
            }
        };

        const origOnModeChange = node.onModeChange;
        node.onModeChange = function (mode) {
            if (origOnModeChange) origOnModeChange.apply(this, arguments);
            const dimmed = applyHardBypassVisualState(this);
            syncPartnerSocketAndHUD(this, dimmed);
            window.dispatchEvent(new CustomEvent("ssg:hard_bypass_changed", {
                detail: { node_id: this.id, mode: this.mode, bypassed: dimmed }
            }));
            this.setDirtyCanvas?.(true, true);
        };

        const origOnDrawForeground = node.onDrawForeground;
        node.onDrawForeground = function (ctx) {
            if (origOnDrawForeground) origOnDrawForeground.apply(this, arguments);
            const dimmed = isNodeHardBypassed(this);
            if (this._ssgHardBypassed !== dimmed) {
                applyHardBypassVisualState(this, dimmed);
                syncPartnerSocketAndHUD(this, dimmed);
            }
            if (dimmed && ctx && this.size) {
                const titleH = (typeof LiteGraph !== "undefined" && LiteGraph.NODE_TITLE_HEIGHT) ? LiteGraph.NODE_TITLE_HEIGHT : 30;
                const collapsed = Boolean(this.flags?.collapsed);
                const w = this.size[0] || 200;
                const h = collapsed ? titleH : (this.size[1] + titleH);
                ctx.save();
                ctx.fillStyle = this.mode === 4 ? "rgba(8, 11, 16, 0.36)" : "rgba(8, 11, 16, 0.52)";
                ctx.beginPath();
                if (typeof ctx.roundRect === "function") {
                    ctx.roundRect(0, -titleH, w, h, [8]);
                } else {
                    ctx.rect(0, -titleH, w, h);
                }
                ctx.fill();
                ctx.strokeStyle = "rgba(100, 116, 139, 0.55)";
                ctx.lineWidth = 1.5;
                ctx.stroke();
                ctx.restore();
            }
        };

        const scheduleHardBypassSync = () => {
            if (node._ssgBypassRafPending) return;
            node._ssgBypassRafPending = true;
            const runBypassCheck = () => {
                node._ssgBypassRafPending = false;
                node._ssgBypassRafId = null;
                if (!node.graph) return;
                applyHardBypassVisualState(node);
            };
            if (typeof requestAnimationFrame === "function") {
                node._ssgBypassRafIsTimeout = false;
                node._ssgBypassRafId = requestAnimationFrame(runBypassCheck);
            } else {
                node._ssgBypassRafIsTimeout = true;
                node._ssgBypassRafId = setTimeout(runBypassCheck, 16);
            }
        };

        const onHardBypassEvent = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            if (e?.type !== "ssg:canvas_hydrated" && e?.type !== "ssg:hard_bypass_changed") {
                if (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e)) return;
            }
            scheduleHardBypassSync();
        };
        window.addEventListener("ssg:hard_bypass_changed", onHardBypassEvent);
        window.addEventListener("ssg:network_updated", onHardBypassEvent);
        window.addEventListener("ssg:bus_sync_tick", onHardBypassEvent);
        window.addEventListener("ssg:canvas_hydrated", onHardBypassEvent);

        const origOnRemoved = node.onRemoved;
        node.onRemoved = function () {
            if (node._ssgBypassRafId !== null && node._ssgBypassRafId !== undefined) {
                if (node._ssgBypassRafIsTimeout) {
                    clearTimeout(node._ssgBypassRafId);
                } else if (typeof cancelAnimationFrame === "function") {
                    cancelAnimationFrame(node._ssgBypassRafId);
                }
                node._ssgBypassRafId = null;
            }
            node._ssgBypassRafPending = false;
            window.removeEventListener("ssg:hard_bypass_changed", onHardBypassEvent);
            window.removeEventListener("ssg:network_updated", onHardBypassEvent);
            window.removeEventListener("ssg:bus_sync_tick", onHardBypassEvent);
            window.removeEventListener("ssg:canvas_hydrated", onHardBypassEvent);
            if (origOnRemoved) origOnRemoved.apply(this, arguments);
        };
    }
    if (node.graph && typeof node.arrange === "function") {
        node.arrange();
    }
    if (!node._ssgChassisRafPending) {
        node._ssgChassisRafPending = true;
        const runChassisFrame = () => {
            node._ssgChassisRafPending = false;
            suppressDomManifest(node);
            if (!isCanvasHydrating(node)) {
                applyHardBypassVisualState(node);
            }
            if (node.graph && typeof node.arrange === "function") {
                node.arrange();
            }
            if (node.graph && !isCanvasHydrating(node) && node.setDirtyCanvas) {
                node.setDirtyCanvas(true, true);
            }
        };
        if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(runChassisFrame);
        } else {
            setTimeout(runChassisFrame, 16);
        }
    }
}
export function updateWeightGating(sliderGroupElement, familyOrDiT) {
    if (!sliderGroupElement) return;
    if (typeof familyOrDiT === "boolean") {
        sliderGroupElement.style.display = familyOrDiT ? "none" : "flex";
        return;
    }
    const spec = getTaxonomySpec(familyOrDiT);
    sliderGroupElement.style.display = spec.prompt_weighting_supported ? "flex" : "none";
}
export function createStyledButton(text, onClick, styles = {}, icon = null) {
    const btn = document.createElement("button");
    Object.assign(btn.style, {
        display: "inline-flex",
        alignItems: "center",
        gap: "4px",
        padding: "3px 10px",
        borderRadius: "4px",
        cursor: "pointer",
        fontFamily: "monospace",
        fontSize: "11px",
        fontWeight: "600",
        transition: "all 0.15s ease",
        ...styles
    });
    if (icon) {
        btn.innerHTML = `<span>${icon}</span> <span>${text}</span>`;
    } else {
        btn.textContent = text;
    }
    btn.addEventListener("click", onClick);
    return btn;
}
export function createChip(text, isActive, onClick, styles = {}) {
    const chip = document.createElement("button");
    Object.assign(chip.style, {
        padding: "2px 8px",
        borderRadius: "10px",
        fontSize: "10px",
        fontWeight: "600",
        cursor: "pointer",
        border: "1px solid " + (isActive ? AW_BLUE : AW_BORDER),
        backgroundColor: isActive ? "rgba(0, 229, 255, 0.15)" : "transparent",
        color: isActive ? AW_BLUE : AW_TEXT_MUTED,
        transition: "all 0.2s ease",
        ...styles
    });
    chip.textContent = text;
    chip.addEventListener("click", (e) => {
        setTimeout(() => onClick(e), 0);
    });
    return chip;
}
export function createHeaderComponent(moduleName, effectiveLane, effectiveArch, onClose, centerNode = null, rightNode = null, hostNode = null) {
    let resolvedLane = effectiveLane ?? 1;
    let resolvedArch = (effectiveArch || "SDXL").replace(/[\[\]]/g, "").trim().toUpperCase();
    if (hostNode) {
        const signal = SSGBusEngine.getHighwaySignal(hostNode);
        if (signal && signal.is_bound) {
            resolvedLane = signal.lane ?? resolvedLane;
            if (signal.spec?.display_name) {
                resolvedArch = signal.spec.display_name.toUpperCase();
            }
        }
    }
    const header = document.createElement("div");
    header.className = "ssg-deck-header";
    Object.assign(header.style, {
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "8px 12px",
        backgroundColor: AW_DARK,
        borderBottom: `1px solid ${AW_BORDER}`
    });
    const leftGroup = document.createElement("div");
    leftGroup.style.display = "flex";
    leftGroup.style.gap = "8px";
    leftGroup.style.alignItems = "center";
    const bannerTitle = document.createElement("span");
    Object.assign(bannerTitle.style, {
        fontSize: "12px",
        fontWeight: "bold",
        color: AW_BLUE,
        letterSpacing: "0.5px"
    });
    bannerTitle.textContent = (moduleName || "SSG MODULE").toUpperCase();
    const busBtn = document.createElement("button");
    const archBadge = document.createElement("span");
    archBadge.className = "ssg-deck-arch-chip";
    Object.assign(archBadge.style, {
        padding: "2px 6px",
        fontSize: "10px",
        color: AW_TEXT_MUTED,
        border: `1px solid ${AW_BORDER}`,
        borderRadius: "4px"
    });
    function syncHeaderTelemetry(signal = null) {
        const sig = signal || (hostNode ? SSGBusEngine.getHighwaySignal(hostNode) : null);
        let curLane = resolvedLane;
        let curArch = resolvedArch;
        if (sig && sig.is_bound) {
            curLane = sig.lane ?? curLane;
            if (sig.spec?.display_name) {
                curArch = sig.spec.display_name.toUpperCase();
            }
        }
        const isParked = (curLane === 0);
        applyBusLaneChipState(busBtn, curLane, {
            title: isParked ? "Socket parked on Lane 0 (Click to activate B1)" : "Highway Bus Lane"
        });
        Object.assign(busBtn.style, {
            padding: "2px 6px",
            fontSize: "10px",
            borderRadius: "4px",
            cursor: "pointer"
        });
        archBadge.textContent = String(curArch).replace(/[\[\]]/g, "").trim().toUpperCase();
    }
    syncHeaderTelemetry();
    busBtn.addEventListener("click", () => {
        const targetSocket = hostNode?.properties?.target_socket ||
            hostNode?.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        if (socketNode && typeof socketNode.setBusLane === "function") {
            const curLane = socketNode.properties?.bus_lane ?? 0;
            const nextLane = (curLane >= 5 || curLane === 0) ? 1 : curLane + 1;
            socketNode.setBusLane(nextLane);
            syncHeaderTelemetry();
        }
    });
    leftGroup.appendChild(bannerTitle);
    leftGroup.appendChild(busBtn);
    leftGroup.appendChild(archBadge);
    const centerGroup = document.createElement("div");
    centerGroup.style.display = "flex";
    centerGroup.style.flex = "1";
    centerGroup.style.justifyContent = "center";
    if (centerNode) centerGroup.appendChild(centerNode);
    const rightGroup = document.createElement("div");
    rightGroup.style.display = "flex";
    rightGroup.style.gap = "8px";
    rightGroup.style.alignItems = "center";
    if (rightNode) rightGroup.appendChild(rightNode);
    const closeBtn = createStyledButton("✕", onClose, { 
        padding: "2px 8px", 
        backgroundColor: "transparent",
        color: AW_TEXT_MUTED
    });
    rightGroup.appendChild(closeBtn);
    header.appendChild(leftGroup);
    header.appendChild(centerGroup);
    header.appendChild(rightGroup);
    return header;
}
