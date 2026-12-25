// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_money_shot.js
// Status: Nodes 2.0 Native Deck, Decoupled Standard Chassis Engine, Zero Pinpoint Bus Thrashing / Zero Canvas Timer Conflicts, Standardized DOM Title Bar Cockpit, Backend Telemetry Preserved, Interactive B1-B5 Lane Cycle (HUD + Title Synchronized), Audio Chime, & Sidecar Logger
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { SSGBusEngine, getSocketNodeForChannel, ensureModelMatrixLoaded, isEventForNodeCanvas, isCanvasHydrating, isRedundantFlushNetworkEvent } from "./ssg_bus.js";
import {
    AW_BLUE,
    AW_EMERALD,
    createStandardChassis,
    attachInlineNumericEditor,
    configureStandardChassis,
    suppressDomManifest,
    isNodeHardBypassed,
    clearHardBypassState,
    applyHardBypassVisualState,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
// --------------------------------------------------------------------------
// 1. INLINE MODULE STYLES
// --------------------------------------------------------------------------
function ensureSaveSpecificStyles() {
    const styleId = "ssg-money-shot-specific-styles";
    if (document.getElementById(styleId)) return;
    const style = document.createElement("style");
    style.id = styleId;
    style.textContent = `
        .ssg-money-header-chip {
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            padding: 3px 8px !important;
            border-radius: 4px !important;
            background: #11151c !important;
            border: 1px solid #242c37 !important;
            color: #94a3b8 !important;
            letter-spacing: 0.04em !important;
            line-height: 1 !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
        }
        .ssg-money-header-chip.timer-active {
            color: ${AW_EMERALD} !important;
            border-color: rgba(0, 255, 102, 0.35) !important;
            background: rgba(0, 255, 102, 0.08) !important;
        }
        .ssg-money-mode-toggle-btn {
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            padding: 3px 10px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: all 0.15s ease !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 5px !important;
            user-select: none !important;
        }
        .ssg-money-mode-toggle-btn.mode-save {
            background: rgba(0, 229, 255, 0.12) !important;
            border: 1px solid ${AW_BLUE} !important;
            color: #ffffff !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.3) !important;
        }
        .ssg-money-mode-toggle-btn.mode-save:hover {
            background: ${AW_BLUE} !important;
            color: #0b0d10 !important;
        }
        .ssg-money-mode-toggle-btn.mode-preview {
            background: rgba(100, 116, 139, 0.15) !important;
            border: 1px solid #475569 !important;
            color: #94a3b8 !important;
        }
        .ssg-money-mode-toggle-btn.mode-preview:hover {
            background: #1e293b !important;
            color: #ffffff !important;
        }
        .ssg-deck-card-head {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            margin-bottom: 6px !important;
        }
        .ssg-card-action-btn {
            background: rgba(0, 229, 255, 0.08) !important;
            border: 1px solid rgba(0, 229, 255, 0.3) !important;
            color: ${AW_BLUE} !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            padding: 2px 8px !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: all 0.15s ease !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
        }
        .ssg-card-action-btn:hover {
            background: ${AW_BLUE} !important;
            color: #0b0d10 !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.4) !important;
        }
        .ssg-money-deck-grid {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            gap: 12px !important;
            align-items: stretch !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }
        @media (max-width: 820px) {
            .ssg-money-deck-grid {
                grid-template-columns: minmax(0, 1fr) !important;
            }
        }
        .ssg-money-deck-grid > .ssg-deck-card {
            min-width: 0 !important;
        }
        .ssg-stacked-field {
            display: flex !important;
            flex-direction: column !important;
            gap: 4px !important;
            width: 100% !important;
        }
        .ssg-stacked-field label {
            font-size: 11px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
            letter-spacing: 0.02em !important;
        }
        .ssg-stacked-field input {
            width: 100% !important;
            box-sizing: border-box !important;
        }
        .ssg-stacked-field input.is-focused-target {
            border-color: ${AW_BLUE} !important;
            box-shadow: 0 0 6px rgba(0, 229, 255, 0.3) !important;
        }
        .ssg-quick-folder-label {
            font-size: 11px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
            letter-spacing: 0.02em !important;
            margin-top: 2px !important;
        }
        .ssg-money-chip-row {
            display: flex !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }
        .ssg-money-path-preview {
            margin-top: auto !important;
            padding: 8px 10px !important;
            border-radius: 4px !important;
            background: #0b0f14 !important;
            border: 1px solid #1e293b !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 4px !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
        }
        .ssg-money-path-preview-label {
            font-size: 11px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
            letter-spacing: 0.02em !important;
        }
        .ssg-money-path-preview-value {
            font-family: monospace !important;
            font-size: 11px !important;
            line-height: 1.4 !important;
            color: ${AW_BLUE} !important;
            word-break: break-all !important;
            white-space: pre-wrap !important;
            user-select: text !important;
            cursor: text !important;
        }
        .ssg-money-mem-group {
            margin-top: auto !important;
            padding-top: 10px !important;
            border-top: 1px solid #1e2530 !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 8px !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }
        .ssg-money-mem-note {
            margin-top: 0 !important;
            padding: 8px 10px !important;
            border-radius: 4px !important;
            background: rgba(148, 163, 184, 0.08) !important;
            border-left: 2px solid ${AW_BLUE} !important;
            font-size: 11px !important;
            line-height: 1.45 !important;
            color: #cbd5e1 !important;
            white-space: normal !important;
            word-wrap: break-word !important;
            box-sizing: border-box !important;
        }
        .ssg-format-row-dock {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            flex-wrap: wrap !important;
            gap: 8px !important;
            width: 100% !important;
        }
        .ssg-format-stack-group {
            display: inline-flex !important;
            align-items: center !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
        }
        .ssg-format-stack-group label {
            font-size: 11px !important;
            font-weight: 600 !important;
            color: #94a3b8 !important;
        }
        .ssg-lossless-toggle-chip {
            transition: all 0.15s ease !important;
            user-select: none !important;
        }
        .ssg-lossless-toggle-chip.dormant {
            opacity: 0.15 !important;
            pointer-events: none !important;
            border-color: transparent !important;
            background: transparent !important;
            color: transparent !important;
        }
        .ssg-lossless-toggle-chip.idle {
            opacity: 1 !important;
            pointer-events: auto !important;
            background: #11151c !important;
            border: 1px solid #242c37 !important;
            color: #94a3b8 !important;
        }
        .ssg-lossless-toggle-chip.active {
            opacity: 1 !important;
            pointer-events: auto !important;
            background: rgba(0, 229, 255, 0.15) !important;
            border-color: ${AW_BLUE} !important;
            color: ${AW_BLUE} !important;
            box-shadow: 0 0 6px rgba(0, 229, 255, 0.3) !important;
        }
        .ssg-deck-slider-val.fixed-readout {
            display: inline-block !important;
            min-width: 54px !important;
            text-align: right !important;
            font-family: monospace !important;
        }
        .ssg-deck-slider-wrap.locked-dim {
            opacity: 0.35 !important;
            pointer-events: none !important;
        }
    `;
    document.head.appendChild(style);
}
// --------------------------------------------------------------------------
// 2. WEB AUDIO CHIME GENERATOR
// --------------------------------------------------------------------------
function playCompletionChime(volume = 0.5) {
    if (volume <= 0) return;
    try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        const now = ctx.currentTime;
        osc.frequency.setValueAtTime(880, now);
        osc.frequency.exponentialRampToValueAtTime(1760, now + 0.08);
        gain.gain.setValueAtTime(0.0, now);
        gain.gain.linearRampToValueAtTime(Math.min(1.0, volume), now + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.45);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.50);
        setTimeout(() => ctx.close(), 600);
    } catch (_) {}
}
// --------------------------------------------------------------------------
// 3. STATE PERSISTENCE & SERIALIZATION
// --------------------------------------------------------------------------
const MONEY_SHOT_DEFAULTS = {
    bus_lane: 1,
    target_lane: 1,
    save_mode: "disk",
    subfolder: "",
    filename_prefix: "SSG_%model%_%date:yyyyMMdd%",
    format: "PNG",
    quality: 90,
    lossless_webp: false,
    png_compression: 4,
    save_sidecar_txt: false,
    audio_chime: true,
    chime_volume: 50,
    embed_metadata: true,
    clean_ram_after_save: false,
    clean_vram_after_save: false,
    bypassed: false
};
function getNormalizedSaveState(node) {
    const rawCfgWidget = node.widgets?.find(w => w.name === "deck_config");
    let state = { ...MONEY_SHOT_DEFAULTS };
    if (rawCfgWidget?.value) {
        try {
            const parsed = JSON.parse(rawCfgWidget.value);
            if (typeof parsed === "object" && parsed !== null) {
                state = Object.assign(state, parsed);
            }
        } catch (e) {
            console.warn("[SSG Money Shot] Failed to parse deck_config, reverting to defaults.", e);
        }
    }
    if (node.properties && typeof node.properties.bypassed === "boolean") {
        state.bypassed = node.properties.bypassed;
    }
    return state;
}
function commitSaveState(node, state) {
    if (!node) return;
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    const lane = socketNode?.properties?.bus_lane !== undefined
        ? socketNode.properties.bus_lane
        : (state.bus_lane ?? state.target_lane ?? 1);
    state.bus_lane = lane;
    state.target_lane = lane;
    node.properties = node.properties || {};
    if (typeof state.bypassed === "boolean") {
        node.properties.bypassed = state.bypassed;
    } else {
        state.bypassed = Boolean(node.properties.bypassed);
    }

    // Fresh snapshot instantiation to avoid carrying stale cross-batch artifacts
    const liveChannel = window.SSG_BUS?.channels?.[lane];
    if (liveChannel && typeof liveChannel === "object") {
        state.bus_telemetry = Object.assign({}, JSON.parse(JSON.stringify(liveChannel)));
    } else {
        delete state.bus_telemetry;
    }

    const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
    if (cfgWidget) {
        cfgWidget.value = JSON.stringify(state);
        if (typeof cfgWidget.callback === "function") {
            cfgWidget.callback(cfgWidget.value, app.canvas, node);
        }
    }
    if (typeof node.updateStatusBanner === "function") {
        node.updateStatusBanner();
    }
    if (node.graph && !isCanvasHydrating(node)) node.graph.setDirtyCanvas(true, true);
    const isFlushing = Boolean(window.SSG_HydrationEngine?.getCanvasHydrationRecord?.(node)?.isFlushing);
    if (!isFlushing && !isCanvasHydrating(node) && window.SSG_updateHUDState) {
        window.SSG_updateHUDState(app);
    }
}
function extractModelFamily(bannerText) {
    if (!bannerText) return "STANDARD";
    let cleaned = bannerText.split("|")[0].trim();
    cleaned = cleaned.replace(/\.(safetensors|ckpt|pt|bin)$/i, "").trim();
    return cleaned.replace(/[\[\]]/g, "").toUpperCase();
}
function cycleNodeBusLane(node) {
    const state = getNormalizedSaveState(node);
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    let nextLane;
    if (socketNode && socketNode.properties) {
        const curLane = parseInt(socketNode.properties.bus_lane || 1, 10);
        nextLane = (curLane % 5) + 1;
        if (typeof socketNode.setBusLane === "function") {
            socketNode.setBusLane(nextLane, true);
        } else {
            socketNode.properties.bus_lane = nextLane;
        }
        socketNode.setDirtyCanvas(true, true);
    } else {
        const curLane = parseInt(state.target_lane || 1, 10);
        nextLane = (curLane % 5) + 1;
    }
    state.bus_lane = nextLane;
    state.target_lane = nextLane;
    delete state.bus_telemetry;
    commitSaveState(node, state);
    if (typeof window.SSG_forceNetworkUpdate === "function") {
        window.SSG_forceNetworkUpdate(app);
    }
    if (typeof window.SSG_updateHUDState === "function") {
        window.SSG_updateHUDState(app);
    }
    window.dispatchEvent(new CustomEvent("ssg:network_updated"));
    return nextLane;
}
function resolveOutputPathPreview(state, modelFamily) {
    const now = new Date();
    const pad2 = (n) => String(n).padStart(2, "0");
    const yyyy = String(now.getFullYear());
    const MM = pad2(now.getMonth() + 1);
    const dd = pad2(now.getDate());
    const HH = pad2(now.getHours());
    const mm = pad2(now.getMinutes());
    const ss = pad2(now.getSeconds());
    const sampleModel = (modelFamily && String(modelFamily).trim()) ? String(modelFamily).trim() : "Standard";
    const resolveTokens = (pattern, counterNum = null) => {
        let out = String(pattern || "");
        const tokenMap = {
            "%date:yyyy-MM-dd%": `${yyyy}-${MM}-${dd}`,
            "%date:yyyyMMdd%": `${yyyy}${MM}${dd}`,
            "%date:yyyy-MM%": `${yyyy}-${MM}`,
            "%date:dd%": `${dd}`,
            "%date:yyyyMMdd_HHmmss%": `${yyyy}${MM}${dd}_${HH}${mm}${ss}`,
            "%date:HHmmss%": `${HH}${mm}${ss}`,
            "%model%": sampleModel
        };
        Object.entries(tokenMap).forEach(([tok, val]) => {
            out = out.split(tok).join(val);
        });
        if (counterNum !== null) {
            out = out.replace(/%counter(?::(\d+))?%/g, (_, padStr) => {
                const pad = padStr ? Math.max(1, parseInt(padStr, 10)) : 5;
                return String(counterNum).padStart(pad, "0");
            });
        }
        return out;
    };
    const cleanParts = (raw) =>
        String(raw || "")
            .split(/[\\/]+/)
            .map(s => s.trim())
            .filter(s => s && s !== "." && s !== "..");

    const rawSub = String(state.subfolder || "").trim().replace(/^["']|["']$/g, "");
    const rawPre = String(state.filename_prefix || "SSG_%model%_%date:yyyyMMdd%").trim().replace(/^["']|["']$/g, "");
    const resolvedSub = resolveTokens(rawSub);
    const resolvedPre = resolveTokens(rawPre);

    const subParts = cleanParts(resolvedSub);
    const preNorm = resolvedPre.replace(/\\/g, "/").replace(/^\/+|\/+$/g, "");
    let preDirParts = [];
    let preBase = preNorm;
    if (preNorm.includes("/")) {
        const lastSlash = preNorm.lastIndexOf("/");
        preDirParts = cleanParts(preNorm.slice(0, lastSlash));
        preBase = preNorm.slice(lastSlash + 1);
    }
    if (!preBase) preBase = "SSG";

    let ext = String(state.format || "PNG").toLowerCase();
    if (ext === "jpeg") ext = "jpg";

    const filename = preBase.includes("%counter")
        ? `${resolveTokens(preBase, 1)}.${ext}`
        : `${preBase}_00001.${ext}`;

    if (state.save_mode === "preview") {
        return `temp/${filename}`;
    }
    const combinedDir = [...subParts, ...preDirParts].join("/");
    return combinedDir ? `output/${combinedDir}/${filename}` : `output/${filename}`;
}
// --------------------------------------------------------------------------
// 4. MODAL DECK ENGINE (DECOUPLED V4 STANDARD CHASSIS)
// --------------------------------------------------------------------------
function openSaveDeck(node) {
    ensureSaveSpecificStyles();
    let state = getNormalizedSaveState(node);
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    let currentLane = (socketNode?.properties?.bus_lane !== undefined)
        ? parseInt(socketNode.properties.bus_lane, 10)
        : parseInt(state.target_lane || 1, 10);
    const highwaySignal = SSGBusEngine.getHighwaySignal(node, currentLane);
    const modelFamily = extractModelFamily(highwaySignal.banner_text);
    const chassis = createStandardChassis({
        moduleName: "SSG MONEY SHOT",
        manualId: "money_shot",
        manualTitle: "Money Shot",
        busLane: currentLane,
        modelFamily: modelFamily,
        showNav: true,
        hostNode: node,
        isBypassed: () => (typeof node.isBypassed === "function" ? node.isBypassed() : Boolean(node.properties?.bypassed || state.bypassed)),
        onBypass: (nextBypass) => {
            if (typeof node.setBypassed === "function") {
                node.setBypassed(nextBypass);
            } else {
                state.bypassed = Boolean(nextBypass);
                commitSaveState(node, state);
            }
            state.bypassed = Boolean(node.properties?.bypassed);
        },
        onClose: () => {
            node._ssgSyncModalModeUI = null;
            commitSaveState(node, state);
        },
        onReset: () => {
            if (typeof node._ssgFactoryReset === "function") {
                node._ssgFactoryReset();
            } else {
                state = { ...MONEY_SHOT_DEFAULTS, bus_lane: currentLane, target_lane: currentLane, bypassed: false };
                commitSaveState(node, state);
            }
            chassis.close();
            openSaveDeck(node);
        },
        onMatrixReset: async () => {
            await ensureModelMatrixLoaded();
            delete state.bus_telemetry;
            node._ssg_last_render_time = null;
            node._ssg_last_render_timestamp = null;
            commitSaveState(node, state);
            chassis.close();
            openSaveDeck(node);
        },
        matrixResetDescription: "This will clear Money Shot's cached bus telemetry snapshot and last-render timer readout, then re-sync against live Central Model Matrix specs without overwriting your export folder, format, or save mode.\n\nYour standard module reset (↺ RESET) remains separate on the right side of the header."
    });
    const {
        leftRail,
        centerBay,
        rightRail,
        busBtn,
        archBadge,
        mainStage,
        createTab
    } = chassis;
    // busBtn lane cycling & archBadge sync are handled by createStandardChassis
    const lastDuration = node._ssg_last_render_time ? `${node._ssg_last_render_time.toFixed(1)}s` : "--";
    const lastTimestamp = node._ssg_last_render_timestamp || "--:--:--";
    const durationBadge = document.createElement("span");
    durationBadge.className = "ssg-money-header-chip timer-active";
    durationBadge.textContent = `⏱ LAST: ${lastDuration}`;
    durationBadge.title = "Duration of last completed generation";
    const timeBadge = document.createElement("span");
    timeBadge.className = "ssg-money-header-chip";
    timeBadge.textContent = `AT: ${lastTimestamp}`;
    timeBadge.title = "Timestamp of last completed generation";
    centerBay.appendChild(durationBadge);
    centerBay.appendChild(timeBadge);
    const modeBtn = document.createElement("button");
    function updateModeButtonUI() {
        const isDisk = state.save_mode === "disk";
        modeBtn.className = `ssg-money-mode-toggle-btn ${isDisk ? "mode-save" : "mode-preview"}`;
        modeBtn.innerHTML = isDisk ? `<span>💾</span><span>SAVE TO DISK</span>` : `<span>👁</span><span>PREVIEW ONLY</span>`;
        modeBtn.title = isDisk
            ? "Writing final image files to disk storage. Click to switch to Preview Only."
            : "Preview Only (No Disk Write). Click to enable Save to Disk.";
    }
    let updatePathPreview = () => {};
    modeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        state.save_mode = state.save_mode === "disk" ? "preview" : "disk";
        commitSaveState(node, state);
        updateModeButtonUI();
        updatePathPreview();
    });
    updateModeButtonUI();
    node._ssgSyncModalModeUI = (freshState) => {
        if (freshState && typeof freshState === "object") {
            Object.assign(state, freshState);
        }
        updateModeButtonUI();
        updatePathPreview();
    };
    rightRail.appendChild(modeBtn);
    mainStage.innerHTML = "";
    mainStage.style.overflowY = "auto";
    mainStage.style.padding = "16px";
    const unifiedTab = createTab("settings", "Output & Format", "⚙");
    unifiedTab.element.classList.add("active");
    const deckGrid = document.createElement("div");
    deckGrid.className = "ssg-money-deck-grid";
    const routeCard = document.createElement("div");
    routeCard.className = "ssg-deck-card";
    const routeHead = document.createElement("div");
    routeHead.className = "ssg-deck-card-head";
    const routeTitle = document.createElement("div");
    routeTitle.className = "ssg-deck-card-title";
    routeTitle.style.margin = "0";
    routeTitle.textContent = "Destination & Routing";
    routeHead.appendChild(routeTitle);
    const openFolderBtn = document.createElement("button");
    openFolderBtn.className = "ssg-card-action-btn";
    openFolderBtn.innerHTML = `<span>📂</span><span>Open Output Folder</span>`;
    openFolderBtn.title = "Open active target subfolder in OS File Explorer";
    openFolderBtn.addEventListener("click", async () => {
        try {
            await api.fetchApi("/ssg/open_output_folder", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ subfolder: state.subfolder || "" })
            });
        } catch (e) {
            console.warn("[SSG Money Shot] Error opening folder:", e);
        }
    });
    routeHead.appendChild(openFolderBtn);
    routeCard.appendChild(routeHead);
    let activeInputTarget = "subfolder";
    const subContainer = document.createElement("div");
    subContainer.className = "ssg-stacked-field";
    subContainer.innerHTML = `<label>Output Subfolder:</label>`;
    const subInput = document.createElement("input");
    subInput.type = "text";
    subInput.className = "ssg-deck-input-text is-focused-target";
    subInput.placeholder = "e.g. renders/%model%/...";
    subInput.value = state.subfolder || "";
    subInput.addEventListener("focus", () => {
        activeInputTarget = "subfolder";
        subInput.classList.add("is-focused-target");
        preInput.classList.remove("is-focused-target");
    });
    subInput.addEventListener("input", e => {
        state.subfolder = (e.target.value || "").trim().replace(/^["']|["']$/g, "");
        commitSaveState(node, state);
        updatePathPreview();
    });
    subContainer.appendChild(subInput);
    routeCard.appendChild(subContainer);
    const quickFolderLabel = document.createElement("div");
    quickFolderLabel.className = "ssg-quick-folder-label";
    quickFolderLabel.textContent = "Quick-Select Folders (Overwrites Subfolder):";
    routeCard.appendChild(quickFolderLabel);
    const quickFolderGroup = document.createElement("div");
    quickFolderGroup.className = "ssg-deck-chip-group ssg-money-chip-row";
    const QUICK_FOLDERS = ["renders", "upscales", "portraits", "landscapes", "batch", "test"];
    QUICK_FOLDERS.forEach(folder => {
        const fChip = document.createElement("button");
        fChip.className = "ssg-deck-chip";
        fChip.textContent = `📁 ${folder}`;
        fChip.title = `Click to set "${folder}" as destination subfolder`;
        fChip.addEventListener("click", () => {
            subInput.value = folder;
            state.subfolder = folder;
            commitSaveState(node, state);
            updatePathPreview();
        });
        quickFolderGroup.appendChild(fChip);
    });
    routeCard.appendChild(quickFolderGroup);
    const preContainer = document.createElement("div");
    preContainer.className = "ssg-stacked-field";
    preContainer.style.marginTop = "2px";
    preContainer.innerHTML = `<label>Filename Prefix:</label>`;
    const preInput = document.createElement("input");
    preInput.type = "text";
    preInput.className = "ssg-deck-input-text";
    preInput.placeholder = "e.g. SSG_%model%_%date:yyyyMMdd%...";
    preInput.value = state.filename_prefix || "SSG_%model%_%date:yyyyMMdd%";
    preInput.addEventListener("focus", () => {
        activeInputTarget = "prefix";
        preInput.classList.add("is-focused-target");
        subInput.classList.remove("is-focused-target");
    });
    preInput.addEventListener("input", e => {
        state.filename_prefix = (e.target.value || "").trim().replace(/^["']|["']$/g, "");
        commitSaveState(node, state);
        updatePathPreview();
    });
    preContainer.appendChild(preInput);
    routeCard.appendChild(preContainer);
    const tokenLabel = document.createElement("div");
    tokenLabel.className = "ssg-quick-folder-label";
    tokenLabel.textContent = "Dynamic Token Injector (Targets Focused Field):";
    routeCard.appendChild(tokenLabel);
    const tokenGroup = document.createElement("div");
    tokenGroup.className = "ssg-deck-chip-group ssg-money-chip-row";
    const TOKENS = [
        { token: "%model%", label: "Model Name" },
        { token: "%counter%", label: "Counter (00001)" },
        { token: "%date:yyyy-MM-dd%", label: "Date (ISO)" },
        { token: "%date:yyyyMMdd_HHmmss%", label: "Full Timestamp" },
        { token: "%date:yyyy-MM%", label: "Year-Month" },
        { token: "%date:dd%", label: "Day" },
        { token: "%date:HHmmss%", label: "Time" }
    ];
    TOKENS.forEach(t => {
        const tChip = document.createElement("button");
        tChip.className = "ssg-deck-chip";
        tChip.textContent = `+ ${t.label}`;
        tChip.title = `Append ${t.token} to active field`;
        tChip.addEventListener("click", () => {
            const targetEl = activeInputTarget === "prefix" ? preInput : subInput;
            const curVal = targetEl.value.trim();
            const sep = activeInputTarget === "subfolder" && curVal && !curVal.endsWith("/") ? "/" : "_";
            targetEl.value = curVal ? `${curVal}${sep}${t.token}` : t.token;
            if (activeInputTarget === "prefix") {
                state.filename_prefix = targetEl.value;
            } else {
                state.subfolder = targetEl.value;
            }
            commitSaveState(node, state);
            updatePathPreview();
        });
        tokenGroup.appendChild(tChip);
    });
    routeCard.appendChild(tokenGroup);
    const pathPreviewBox = document.createElement("div");
    pathPreviewBox.className = "ssg-money-path-preview";
    const pathPreviewLabel = document.createElement("div");
    pathPreviewLabel.className = "ssg-money-path-preview-label";
    pathPreviewLabel.textContent = "Full Destination Preview (Read-Only Sample):";
    const pathPreviewValue = document.createElement("div");
    pathPreviewValue.className = "ssg-money-path-preview-value";
    pathPreviewBox.appendChild(pathPreviewLabel);
    pathPreviewBox.appendChild(pathPreviewValue);
    routeCard.appendChild(pathPreviewBox);
    updatePathPreview = () => {
        const resolved = resolveOutputPathPreview(state, modelFamily);
        pathPreviewValue.textContent = resolved;
        pathPreviewValue.title = resolved;
        pathPreviewLabel.textContent = state.save_mode === "preview"
            ? "Full Destination Preview (Preview Only · Temp):"
            : "Full Destination Preview (Read-Only Sample):";
    };
    updatePathPreview();
    const advCard = document.createElement("div");
    advCard.className = "ssg-deck-card";
    advCard.innerHTML = `<div class="ssg-deck-card-title">Format & Export Parameters</div>`;
    const formatRow = document.createElement("div");
    formatRow.className = "ssg-format-row-dock";
    const leftStack = document.createElement("div");
    leftStack.className = "ssg-format-stack-group";
    leftStack.innerHTML = `<label style="margin-right: 4px;">Format:</label>`;
    const formatButtons = {};
    const formats = ["PNG", "JPEG", "WEBP"];
    formats.forEach(fmt => {
        const chip = document.createElement("button");
        chip.className = `ssg-deck-chip ${state.format === fmt ? "active" : ""}`;
        chip.textContent = fmt;
        chip.addEventListener("click", () => {
            state.format = fmt;
            formats.forEach(f => formatButtons[f].classList.toggle("active", f === fmt));
            updateLosslessChipState();
            commitSaveState(node, state);
            renderFormatSlider();
            updatePathPreview();
        });
        formatButtons[fmt] = chip;
        leftStack.appendChild(chip);
    });
    const losslessChip = document.createElement("button");
    losslessChip.className = "ssg-deck-chip ssg-lossless-toggle-chip";
    losslessChip.textContent = "Lossless";
    losslessChip.title = "Toggle WebP Lossless Mode";
    function updateLosslessChipState() {
        const isWebP = state.format === "WEBP";
        losslessChip.classList.remove("dormant", "idle", "active");
        if (!isWebP) {
            losslessChip.classList.add("dormant");
        } else {
            losslessChip.classList.add(state.lossless_webp ? "active" : "idle");
        }
    }
    losslessChip.addEventListener("click", () => {
        if (state.format !== "WEBP") return;
        state.lossless_webp = !state.lossless_webp;
        updateLosslessChipState();
        commitSaveState(node, state);
        renderFormatSlider();
    });
    updateLosslessChipState();
    leftStack.appendChild(losslessChip);
    formatRow.appendChild(leftStack);
    const sliderHost = document.createElement("div");
    sliderHost.className = "ssg-deck-slider-wrap";
    formatRow.appendChild(sliderHost);
    advCard.appendChild(formatRow);
    function renderFormatSlider() {
        sliderHost.innerHTML = "";
        sliderHost.classList.remove("locked-dim");
        if (state.format === "PNG") {
            const slider = document.createElement("input");
            slider.type = "range";
            slider.min = "0";
            slider.max = "9";
            slider.step = "1";
            slider.value = state.png_compression ?? 4;
            slider.title = "PNG Deflate Compression (0=Fastest, 9=Smallest)";
            const valDisplay = document.createElement("span");
            valDisplay.className = "ssg-deck-slider-val fixed-readout";
            valDisplay.textContent = `Comp: ${slider.value}`;
            slider.addEventListener("input", e => {
                state.png_compression = parseInt(e.target.value, 10);
                valDisplay.textContent = `Comp: ${state.png_compression}`;
                commitSaveState(node, state);
            });
            attachInlineNumericEditor(valDisplay, slider, (val) => {
                state.png_compression = val;
                valDisplay.textContent = `Comp: ${val}`;
                commitSaveState(node, state);
            }, true);
            sliderHost.appendChild(slider);
            sliderHost.appendChild(valDisplay);
        } else if (state.format === "WEBP") {
            const slider = document.createElement("input");
            slider.type = "range";
            slider.min = "10";
            slider.max = "100";
            slider.step = "1";
            slider.value = state.lossless_webp ? 100 : (state.quality || 90);
            slider.title = "WebP Quality (10-100)";
            const valDisplay = document.createElement("span");
            valDisplay.className = "ssg-deck-slider-val fixed-readout";
            valDisplay.textContent = `Qual: ${slider.value}`;
            if (state.lossless_webp) {
                sliderHost.classList.add("locked-dim");
            } else {
                slider.addEventListener("input", e => {
                    state.quality = parseInt(e.target.value, 10);
                    valDisplay.textContent = `Qual: ${state.quality}`;
                    commitSaveState(node, state);
                });
                attachInlineNumericEditor(valDisplay, slider, (val) => {
                    state.quality = val;
                    valDisplay.textContent = `Qual: ${val}`;
                    commitSaveState(node, state);
                }, true);
            }
            sliderHost.appendChild(slider);
            sliderHost.appendChild(valDisplay);
        } else if (state.format === "JPEG") {
            const slider = document.createElement("input");
            slider.type = "range";
            slider.min = "10";
            slider.max = "100";
            slider.step = "1";
            slider.value = state.quality || 90;
            slider.title = "JPEG Quality (10-100)";
            const valDisplay = document.createElement("span");
            valDisplay.className = "ssg-deck-slider-val fixed-readout";
            valDisplay.textContent = `Qual: ${slider.value}`;
            slider.addEventListener("input", e => {
                state.quality = parseInt(e.target.value, 10);
                valDisplay.textContent = `Qual: ${state.quality}`;
                commitSaveState(node, state);
            });
            attachInlineNumericEditor(valDisplay, slider, (val) => {
                state.quality = val;
                valDisplay.textContent = `Qual: ${val}`;
                commitSaveState(node, state);
            }, true);
            sliderHost.appendChild(slider);
            sliderHost.appendChild(valDisplay);
        }
    }
    renderFormatSlider();
    const audioRow = document.createElement("div");
    audioRow.className = "ssg-deck-row";
    audioRow.style.flexWrap = "wrap";
    audioRow.innerHTML = `<label>Completion Audio Chime:</label>`;
    const chimeBtn = document.createElement("button");
    chimeBtn.className = `ssg-deck-chip ${state.audio_chime ? "active" : ""}`;
    chimeBtn.textContent = state.audio_chime ? "🔔 Chime: ON" : "🔕 Mute: OFF";
    chimeBtn.addEventListener("click", () => {
        state.audio_chime = !state.audio_chime;
        chimeBtn.textContent = state.audio_chime ? "🔔 Chime: ON" : "🔕 Mute: OFF";
        chimeBtn.classList.toggle("active", state.audio_chime);
        commitSaveState(node, state);
        if (state.audio_chime) {
            playCompletionChime((state.chime_volume ?? 50) / 100.0);
        }
    });
    audioRow.appendChild(chimeBtn);
    const chimeWrap = document.createElement("div");
    chimeWrap.className = "ssg-deck-slider-wrap";
    const chimeSlider = document.createElement("input");
    chimeSlider.type = "range";
    chimeSlider.min = "0";
    chimeSlider.max = "100";
    chimeSlider.step = "5";
    chimeSlider.value = state.chime_volume ?? 50;
    const chimeVal = document.createElement("span");
    chimeVal.className = "ssg-deck-slider-val fixed-readout";
    chimeVal.textContent = `${chimeSlider.value}%`;
    chimeSlider.addEventListener("input", e => {
        state.chime_volume = parseInt(e.target.value, 10);
        chimeVal.textContent = `${state.chime_volume}%`;
        commitSaveState(node, state);
    });
    attachInlineNumericEditor(chimeVal, chimeSlider, (val) => {
        state.chime_volume = val;
        chimeVal.textContent = `${val}%`;
        commitSaveState(node, state);
    }, true);
    chimeWrap.appendChild(chimeSlider);
    chimeWrap.appendChild(chimeVal);
    audioRow.appendChild(chimeWrap);
    advCard.appendChild(audioRow);
    const metaRow = document.createElement("div");
    metaRow.className = "ssg-deck-row";
    metaRow.innerHTML = `<label>Embed ComfyUI Workflow JSON:</label>`;
    const metaBtn = document.createElement("button");
    metaBtn.className = `ssg-deck-chip ${state.embed_metadata ? "active" : ""}`;
    metaBtn.textContent = state.embed_metadata ? "Embed Metadata: YES" : "Sanitize: SCRUBBED";
    metaBtn.addEventListener("click", () => {
        state.embed_metadata = !state.embed_metadata;
        metaBtn.textContent = state.embed_metadata ? "Embed Metadata: YES" : "Sanitize: SCRUBBED";
        metaBtn.classList.toggle("active", state.embed_metadata);
        commitSaveState(node, state);
    });
    metaRow.appendChild(metaBtn);
    advCard.appendChild(metaRow);
    const sidecarRow = document.createElement("div");
    sidecarRow.className = "ssg-deck-row";
    sidecarRow.innerHTML = `<label>Save Telemetry Report File:</label>`;
    const sidecarBtn = document.createElement("button");
    sidecarBtn.className = `ssg-deck-chip ${state.save_sidecar_txt ? "active" : ""}`;
    sidecarBtn.textContent = state.save_sidecar_txt ? "📄 Sidecar .txt: ON" : "📄 Sidecar .txt: OFF";
    sidecarBtn.title = "Write matching executive telemetry report (.txt) right beside the image";
    sidecarBtn.addEventListener("click", () => {
        state.save_sidecar_txt = !state.save_sidecar_txt;
        sidecarBtn.textContent = state.save_sidecar_txt ? "📄 Sidecar .txt: ON" : "📄 Sidecar .txt: OFF";
        sidecarBtn.classList.toggle("active", state.save_sidecar_txt);
        commitSaveState(node, state);
    });
    sidecarRow.appendChild(sidecarBtn);
    advCard.appendChild(sidecarRow);

    const memGroup = document.createElement("div");
    memGroup.className = "ssg-money-mem-group";

    const ramCleanRow = document.createElement("div");
    ramCleanRow.className = "ssg-deck-row";
    const ramCleanLabel = document.createElement("label");
    ramCleanLabel.style.cssText = "display:flex; align-items:center; gap:6px; cursor:pointer;";
    const ramCleanCb = document.createElement("input");
    ramCleanCb.type = "checkbox";
    ramCleanCb.checked = Boolean(state.clean_ram_after_save);
    ramCleanCb.style.accentColor = AW_BLUE;
    ramCleanCb.addEventListener("change", () => {
        state.clean_ram_after_save = ramCleanCb.checked;
        commitSaveState(node, state);
    });
    ramCleanLabel.appendChild(ramCleanCb);
    ramCleanLabel.appendChild(document.createTextNode("RAM Clean (gc.collect after save)"));
    ramCleanRow.appendChild(ramCleanLabel);
    memGroup.appendChild(ramCleanRow);

    const vramCleanRow = document.createElement("div");
    vramCleanRow.className = "ssg-deck-row";
    const vramCleanLabel = document.createElement("label");
    vramCleanLabel.style.cssText = "display:flex; align-items:center; gap:6px; cursor:pointer;";
    const vramCleanCb = document.createElement("input");
    vramCleanCb.type = "checkbox";
    vramCleanCb.checked = Boolean(state.clean_vram_after_save);
    vramCleanCb.style.accentColor = AW_BLUE;
    vramCleanCb.addEventListener("change", () => {
        state.clean_vram_after_save = vramCleanCb.checked;
        commitSaveState(node, state);
    });
    vramCleanLabel.appendChild(vramCleanCb);
    vramCleanLabel.appendChild(document.createTextNode("VRAM Clean (unload models & empty cache after save)"));
    vramCleanRow.appendChild(vramCleanLabel);
    memGroup.appendChild(vramCleanRow);

    const memNote = document.createElement("div");
    memNote.className = "ssg-money-mem-note";
    memNote.textContent = "Note: Leaving these off is recommended — ComfyUI and SSG workflows typically handle memory management just fine. These toggles are provided only for troubleshooting, testing, or as a backup precaution for users experiencing memory issues.";
    memGroup.appendChild(memNote);

    advCard.appendChild(memGroup);

    deckGrid.appendChild(routeCard);
    deckGrid.appendChild(advCard);
    mainStage.appendChild(deckGrid);
}
// --------------------------------------------------------------------------
// 5. CHASSIS GEOMETRY & WIDGET ORDER
// --------------------------------------------------------------------------
function configureSaveImageChassis(node) {
    if (!node) return;
    suppressDomManifest(node, ["deck_config"]);
    node.properties = node.properties || {};
    if (node.properties.bypassed === undefined) {
        const initState = getNormalizedSaveState(node);
        node.properties.bypassed = Boolean(initState.bypassed);
    } else {
        node.properties.bypassed = Boolean(node.properties.bypassed);
    }
    configureStandardChassis(node, {
        id: "ssg_money_shot_launcher_btn",
        label: "⚙ Advanced Settings",
        onClick: () => openSaveDeck(node)
    }, CHASSIS_WIDTH_STANDARD);
    if (!node._ssgMoneyShotBannerWidget) {
        const bannerEl = document.createElement("div");
        bannerEl.className = "ssg-money-shot-status-banner";
        bannerEl.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 255, 102, 0.45); background: #0A0D13; color: #00FF66;";
        bannerEl.textContent = "SAVE · PNG";

        const bannerW = node.addDOMWidget("ssg_money_shot_status_banner", "custom", bannerEl, {
            serialize: false,
            hideOnZoom: false
        });
        if (bannerW) {
            bannerW.computeSize = (width) => [width || CHASSIS_WIDTH_STANDARD, 38];
            node._ssgMoneyShotBannerWidget = bannerW;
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
        const state = getNormalizedSaveState(this);
        state.bypassed = next;
        commitSaveState(this, state);
        if (typeof this.updateStatusBanner === "function") this.updateStatusBanner();
        applyHardBypassVisualState(this);
        if (typeof window.SSG_updateHUDState === "function") {
            window.SSG_updateHUDState(app);
        }
        if (this.setDirtyCanvas) this.setDirtyCanvas(true, true);
    };
    node.updateStatusBanner = function () {
        const banner = this._statusBanner;
        if (!banner) return;
        const setBanner = (text, color, borderColor, title = null) => {
            banner.textContent = text;
            banner.title = title || text;
            banner.style.color = color;
            banner.style.borderColor = borderColor;
            banner.style.background = "#0A0D13";
        };
        if (this.isBypassed()) {
            setBanner("BYPASSED", "#F59E0B", "rgba(245, 158, 11, 0.45)", "SSG Money Shot Bypassed — Output skipped");
            return;
        }
        const state = getNormalizedSaveState(this);
        const isSave = state.save_mode === "disk";
        const rawFmt = String(state.format || "PNG").toUpperCase();
        const fmtLabel = rawFmt === "JPEG" ? "JPG" : rawFmt;
        const modeLabel = isSave ? "SAVE" : "PREV";
        const text = `${modeLabel} · ${fmtLabel}`;
        const title = isSave
            ? `Save to Disk (${rawFmt})`
            : `Preview Only — No Disk Write (${rawFmt})`;
        if (isSave) {
            setBanner(text, AW_EMERALD, "rgba(0, 255, 102, 0.45)", title);
        } else {
            setBanner(text, "#94A3B8", "rgba(148, 163, 184, 0.35)", title);
        }
    };
    node.getHUDModeBadge = () => {
        const state = getNormalizedSaveState(node);
        const isBypassed = node.isBypassed();
        const isSave = state.save_mode === "disk";
        const currentFmt = (state.format || "PNG").toUpperCase();
        return [
            {
                type: "toggle",
                text: isBypassed ? "BYPASS" : "ACTIVE",
                color: isBypassed ? "#F59E0B" : AW_EMERALD,
                bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
                title: isBypassed
                    ? "SSG Money Shot Bypassed (Click to activate)"
                    : "SSG Money Shot Active (Click to bypass saving & preview)",
                onToggle: () => {
                    node.setBypassed(!node.isBypassed());
                }
            },
            {
                type: "toggle",
                text: isSave ? "SAVE" : "PREV",
                color: isSave ? AW_EMERALD : "#64748B",
                bgColor: isSave ? "rgba(0, 255, 102, 0.15)" : "rgba(100, 116, 139, 0.2)",
                title: isSave 
                    ? "Saving to Disk. Click to switch to Preview Only." 
                    : "Preview Only (No Disk Write). Click to enable Save to Disk.",
                onToggle: () => {
                    state.save_mode = isSave ? "preview" : "disk";
                    commitSaveState(node, state);
                }
            },
            {
                type: "cycle",
                text: currentFmt,
                color: AW_BLUE,
                bgColor: "rgba(0, 229, 255, 0.15)",
                title: `Image Export Format: ${currentFmt}. Click to cycle PNG -> JPEG -> WEBP.`,
                onCycle: () => {
                    const cycleMap = { "PNG": "JPEG", "JPEG": "WEBP", "WEBP": "PNG" };
                    state.format = cycleMap[currentFmt] || "PNG";
                    commitSaveState(node, state);
                }
            }
        ];
    };
    const socketWidget = node.widgets?.find(w => w.name === "target_socket");
    if (socketWidget && !socketWidget._ssgBannerHooked) {
        const origCb = socketWidget.callback;
        socketWidget.callback = function (v) {
            if (origCb) origCb.apply(this, arguments);
            node.properties = node.properties || {};
            node.properties.target_socket = v;
            const socketNode = getSocketNodeForChannel(v);
            if (socketNode?.properties?.bus_lane !== undefined) {
                const state = getNormalizedSaveState(node);
                state.bus_lane = socketNode.properties.bus_lane;
                state.target_lane = socketNode.properties.bus_lane;
                delete state.bus_telemetry;
                commitSaveState(node, state);
            }
            if (window.SSG_updateHUDState) {
                window.SSG_updateHUDState(app);
            }
        };
        socketWidget._ssgBannerHooked = true;
    }
    if (!node._ssgMoneyBusHooked) {
        node._ssgMoneyBusHooked = true;
        const onHighwaySignal = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
            if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                return;
            }
            const targetSocket = node.properties?.target_socket || socketWidget?.value;
            const sockNode = getSocketNodeForChannel(targetSocket, node);
            const state = getNormalizedSaveState(node);
            const liveLane = sockNode?.properties?.bus_lane !== undefined
                ? sockNode.properties.bus_lane
                : (state.bus_lane ?? state.target_lane ?? 1);
            if (isHydratedEvt || e?.detail?.lane === undefined || e.detail.lane === liveLane) {
                state.bus_lane = liveLane;
                state.target_lane = liveLane;
                commitSaveState(node, state);
            }
            if (isHydratedEvt) {
                applyHardBypassVisualState(node);
            }
        };
        const onHardBypassSync = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            applyHardBypassVisualState(node);
        };
        window.addEventListener("ssg:network_updated", onHighwaySignal);
        window.addEventListener("ssg:bus_lane_updated", onHighwaySignal);
        window.addEventListener("ssg:bus_lane_flushed", onHighwaySignal);
        window.addEventListener("ssg:socket_lane_changed", onHighwaySignal);
        window.addEventListener("ssg:matrix_hydrated", onHighwaySignal);
        window.addEventListener("ssg:canvas_hydrated", onHighwaySignal);
        window.addEventListener("ssg:hard_bypass_changed", onHardBypassSync);
        const origOnRemoved = node.onRemoved;
        node.onRemoved = function() {
            window.removeEventListener("ssg:network_updated", onHighwaySignal);
            window.removeEventListener("ssg:bus_lane_updated", onHighwaySignal);
            window.removeEventListener("ssg:bus_lane_flushed", onHighwaySignal);
            window.removeEventListener("ssg:socket_lane_changed", onHighwaySignal);
            window.removeEventListener("ssg:matrix_hydrated", onHighwaySignal);
            window.removeEventListener("ssg:canvas_hydrated", onHighwaySignal);
            window.removeEventListener("ssg:hard_bypass_changed", onHardBypassSync);
            if (origOnRemoved) origOnRemoved.apply(this, arguments);
        };
    }
    if (!isCanvasHydrating(node)) {
        commitSaveState(node, getNormalizedSaveState(node));
    }
    const reorderWidgets = () => {
        if (!Array.isArray(node.widgets)) return;
        const sockW = node.widgets.find(w => w.name === "target_socket");
        const btnW = node.widgets.find(w => w.ssg_id === "ssg_money_shot_launcher_btn");
        const bannerW = node.widgets.find(w => w.name === "ssg_money_shot_status_banner");
        const coreSet = new Set([sockW, btnW, bannerW]);
        const visibleWidgets = [];
        const dataWidgets = [];
        node.widgets.forEach(w => {
            if (coreSet.has(w)) return;
            if (w.name === "deck_config") {
                dataWidgets.push(w);
            } else {
                visibleWidgets.push(w);
            }
        });
        node.widgets = [sockW, btnW, bannerW, ...visibleWidgets, ...dataWidgets].filter(Boolean);
    };
    node.reorderWidgets = reorderWidgets;
    if (!node._ssgMoneyConfigureHooked) {
        node._ssgMoneyConfigureHooked = true;
        const origOnSerialize = node.onSerialize;
        node.onSerialize = function (o) {
            if (origOnSerialize) origOnSerialize.apply(this, arguments);
            o.properties = o.properties || {};
            o.properties.bypassed = Boolean(this.properties?.bypassed);
        };
        const origOnConfigure = node.onConfigure;
        node.onConfigure = function () {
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
            if (typeof this.reorderWidgets === "function") this.reorderWidgets();
            if (typeof this.updateStatusBanner === "function") this.updateStatusBanner();
            if (!isCanvasHydrating(this)) {
                applyHardBypassVisualState(this);
            }
        };
    }
    reorderWidgets();
    if (typeof node.updateStatusBanner === "function") {
        node.updateStatusBanner();
    }
    if (!node.flags?.collapsed && typeof node.computeSize === "function" && typeof node.setSize === "function") {
        const minSz = node.computeSize();
        const targetW = Math.max(CHASSIS_WIDTH_STANDARD, minSz?.[0] || 0, node.size?.[0] || 0);
        const targetH = Math.max(minSz?.[1] || 140, node.size?.[1] || 0);
        if (!node.size || node.size[0] < targetW || node.size[1] < targetH) {
            node.setSize([targetW, targetH]);
        }
    }
    if (!isCanvasHydrating(node)) {
        applyHardBypassVisualState(node);
        node.setDirtyCanvas(true, true);
    }
}
// --------------------------------------------------------------------------
// 6. GLOBAL WEBSOCKET EXECUTION & BENCHMARK HOOKS
// --------------------------------------------------------------------------
let activeRenderStartTimes = new Map();
function ensureGlobalTelemetryHooks() {
    if (window._ssg_money_shot_hooks_installed) return;
    window._ssg_money_shot_hooks_installed = true;
    api.addEventListener("execution_start", () => {
        const now = performance.now();
        const moneyNodes = app.graph?._nodes?.filter(n => n.type === "SSGMoneyShot" || n.comfyClass === "SSGMoneyShot") || [];
        moneyNodes.forEach(n => {
            activeRenderStartTimes.set(n.id, now);
            n._ssg_is_running = true;
            const state = getNormalizedSaveState(n);
            commitSaveState(n, state);
        });
    });
    api.addEventListener("executed", (e) => {
        const nodeId = e.detail?.node;
        const node = app.graph?.getNodeById(nodeId);
        if (!node || (node.type !== "SSGMoneyShot" && node.comfyClass !== "SSGMoneyShot")) return;
        node._ssg_is_running = false;
        const startTime = activeRenderStartTimes.get(nodeId);
        if (startTime) {
            node._ssg_last_render_time = (performance.now() - startTime) / 1000.0;
            activeRenderStartTimes.delete(nodeId);
        }
        const now = new Date();
        node._ssg_last_render_timestamp = now.toTimeString().split(" ")[0];
        const state = getNormalizedSaveState(node);
        if (state.audio_chime) {
            playCompletionChime((state.chime_volume ?? 50) / 100.0);
        }
        if (window.SSG_updateHUDState) window.SSG_updateHUDState(app);
        if (node.graph) node.graph.setDirtyCanvas(true, true);
    });
    api.addEventListener("execution_error", () => {
        const moneyNodes = app.graph?._nodes?.filter(n => n.type === "SSGMoneyShot" || n.comfyClass === "SSGMoneyShot") || [];
        moneyNodes.forEach(n => {
            n._ssg_is_running = false;
        });
    });
}
// --------------------------------------------------------------------------
// 7. EXTENSION REGISTRATION
// --------------------------------------------------------------------------
function attachMoneyShotMatrixReset(node) {
    node._ssgFactoryReset = () => {
        const curState = getNormalizedSaveState(node);
        const curLane = curState.bus_lane ?? curState.target_lane ?? 1;
        const fresh = { ...MONEY_SHOT_DEFAULTS, bus_lane: curLane, target_lane: curLane, bypassed: false };
        delete fresh.bus_telemetry;
        node.properties = node.properties || {};
        node.properties.bypassed = false;
        node.properties.bypass = false;
        node._ssg_is_running = false;
        node._ssg_last_render_time = null;
        node._ssg_last_render_timestamp = null;
        commitSaveState(node, fresh);
        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        if (typeof node._ssgSyncModalModeUI === "function") node._ssgSyncModalModeUI(fresh);
        applyHardBypassVisualState(node);
        node.setDirtyCanvas?.(true, true);
    };
    node._ssgMatrixReset = async () => {
        const state = getNormalizedSaveState(node);
        delete state.bus_telemetry;
        node._ssg_last_render_time = null;
        node._ssg_last_render_timestamp = null;
        commitSaveState(node, state);
        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        if (typeof node._ssgSyncModalModeUI === "function") node._ssgSyncModalModeUI(state);
        applyHardBypassVisualState(node);
        node.setDirtyCanvas?.(true, true);
    };
}

app.registerExtension({
    name: "SSG.MoneyShot.Deck",
    async setup() {
        ensureGlobalTelemetryHooks();
    },
    beforeQueued() {
        const moneyNodes = app.graph?._nodes?.filter(n => n.type === "SSGMoneyShot" || n.comfyClass === "SSGMoneyShot") || [];
        moneyNodes.forEach(node => {
            const state = getNormalizedSaveState(node);
            commitSaveState(node, state);
            if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        });
    },
    async nodeCreated(node) {
        if (node.type !== "SSGMoneyShot" && node.comfyClass !== "SSGMoneyShot") return;
        configureSaveImageChassis(node);
        attachMoneyShotMatrixReset(node);
    },
    async loadedGraphNode(node) {
        if (node.type !== "SSGMoneyShot" && node.comfyClass !== "SSGMoneyShot") return;
        configureSaveImageChassis(node);
        attachMoneyShotMatrixReset(node);
    }
});
