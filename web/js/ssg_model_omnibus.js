// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_model_omnibus.js
// Status: Native Intrinsic Keel Chassis, Non-Destructive Data Preservation, Strict Family VAE Matrix Matching, Real-Time HUD Bus Sync, Decoupled Standard Chassis Engine, 6-Slot Universal Image & Video Deck, Stack Bank Multiplexer [A-E] (Preset Ingestion & Live Recall)
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    AW_BLUE,
    AW_EMERALD,
    createStandardChassis,
    createStackBankCockpit,
    configureStandardChassis,
    suppressDomManifest,
    openNativeTreeExplorer,
    clampFloatingOverlayToViewport,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
import { fetchGlobalAssetPreviewMeta } from "./engines/ssg_tree_explorer.js";
import {
    OMNIBUS_CLIP_TYPE_OPTIONS,
    formatOmnibusHudFamilyBadge,
    isClipHighlighted,
    isVaeHighlighted,
    isAudioVaeHighlighted,
    detectOmnibusSuiteContext,
    buildOmnibusModelDisplayList,
    resolveOmnibusWarningDisplay
} from "./engines/ssg_omnibus_taxonomy.js";
export {
    OMNIBUS_CLIP_TYPE_OPTIONS,
    formatOmnibusHudFamilyBadge,
    isClipHighlighted,
    isVaeHighlighted,
    isAudioVaeHighlighted,
    detectOmnibusSuiteContext,
    buildOmnibusModelDisplayList,
    resolveOmnibusWarningDisplay
};
import {
    SSGBusEngine,
    getTaxonomySpec,
    sniffModelArchitecture,
    getSocketNodeForChannel,
    ensureModelMatrixLoaded,
    SSG_TAXONOMY_CACHE,
    resolveModelVariantBadge,
    buildVariantBadgeHtml,
    isEventForNodeCanvas,
    getSocketRegistryForNode,
    isCanvasHydrating,
    isRedundantFlushNetworkEvent
} from "./ssg_bus.js";

(function () {
    "use strict";
    const AW_TEXT_MUTED = "#94A3B8";
    const SSG_COLOR_ICE_BLUE = "#38bdf8";
    const CHASSIS_WIDTH = CHASSIS_WIDTH_STANDARD;
    const INCOMPATIBLE_FOLDER_PREFIX = "Incompatible (Flagged)/";
    const INCOMPATIBLE_PREFIX_REGEX = /^Incompatible \(Flagged\)\//;
    let _stylesInjected = false;
    let cachedModelWarnings = null;
    let _cachedModelWarningsTs = 0;
    const MODEL_WARNINGS_CACHE_TTL_MS = 30000;
    let _compatRefreshInFlight = null;
    let _cachedObjectInfoInputs = null;

    function isModelWarningsCacheStale() {
        if (cachedModelWarnings === null || typeof cachedModelWarnings !== "object") return true;
        if (_cachedModelWarningsTs <= 0) return true;
        return (Date.now() - _cachedModelWarningsTs) > MODEL_WARNINGS_CACHE_TTL_MS;
    }

    function stripIncompatiblePrefix(modelPath) {
        if (typeof modelPath !== "string") return modelPath;
        return modelPath.replace(/\\/g, "/").replace(INCOMPATIBLE_PREFIX_REGEX, "");
    }

    function lookupModelWarning(modelPath) {
        if (!cachedModelWarnings || !modelPath || modelPath === "None") return null;
        const normalized = String(modelPath).replace(/\\/g, "/").trim();
        const stripped = stripIncompatiblePrefix(normalized);
        return cachedModelWarnings[normalized] || cachedModelWarnings[stripped] || null;
    }

    function unwrapComboValues(raw) {
        if (!raw) return [];
        if (typeof raw === "function") {
            try { return unwrapComboValues(raw()); } catch (_) { return []; }
        }
        if (Array.isArray(raw)) return raw.map(v => String(v)).filter(Boolean);
        if (raw instanceof Set) return Array.from(raw).map(v => String(v)).filter(Boolean);
        if (typeof raw === "object") {
            if (raw.values !== undefined && raw.values !== raw) {
                return unwrapComboValues(raw.values);
            }
            if (typeof raw[Symbol.iterator] === "function") {
                try { return Array.from(raw).map(v => String(v)).filter(Boolean); } catch (_) { return []; }
            }
        }
        return [];
    }

    async function fetchOmnibusObjectInfoInputs() {
        if (_cachedObjectInfoInputs) return _cachedObjectInfoInputs;
        const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
        const timer = controller ? setTimeout(() => controller.abort(), 3000) : null;
        try {
            const res = await api.fetchApi(
                "/object_info/SSGModelOmnibus",
                controller ? { signal: controller.signal } : undefined
            );
            if (!res || !res.ok) return null;
            const data = await res.json();
            const nodeInfo = data?.SSGModelOmnibus || data;
            const inputDef = nodeInfo?.input || {};
            _cachedObjectInfoInputs = Object.assign({}, inputDef.required || {}, inputDef.optional || {});
            return _cachedObjectInfoInputs;
        } catch (e) {
            console.warn("[SSG Model Omnibus] /object_info/SSGModelOmnibus fallback failed:", e);
            return null;
        } finally {
            if (timer) clearTimeout(timer);
        }
    }

    async function resolveWidgetValues(targetWidget) {
        if (!targetWidget) return [];
        const localVals = unwrapComboValues(targetWidget.options?.values ?? targetWidget.options);
        if (localVals.length > 0) return localVals;
        const inputsMap = await fetchOmnibusObjectInfoInputs();
        const slotDef = inputsMap?.[targetWidget.name];
        if (Array.isArray(slotDef) && slotDef.length > 0) {
            const fallbackVals = unwrapComboValues(slotDef[0]);
            if (fallbackVals.length > 0) {
                targetWidget.options = targetWidget.options || {};
                targetWidget.options.values = fallbackVals;
                return fallbackVals;
            }
        }
        return [];
    }

    function setNodeWidgetValue(node, targetWidgetOrName, val, { invokeCallback = true, emptyFallback = "None" } = {}) {
        const w = typeof targetWidgetOrName === "string"
            ? node.widgets?.find(x => x.name === targetWidgetOrName)
            : targetWidgetOrName;
        if (!w) return false;
        const targetVal = (val !== undefined && val !== null && String(val).trim() !== "") ? val : emptyFallback;
        const prevVal = w.value;
        if (typeof w.setValue === "function") {
            try { w.setValue(targetVal); } catch (_) { w.value = targetVal; }
        }
        if (w.value !== targetVal) w.value = targetVal;
        if (invokeCallback && typeof w.callback === "function") {
            w.callback(w.value, app.canvas, node);
        }
        if (typeof w.triggerDraw === "function") w.triggerDraw();
        if (w.inputEl) {
            w.inputEl.value = targetVal;
            w.inputEl.dispatchEvent(new Event("input", { bubbles: true }));
            w.inputEl.dispatchEvent(new Event("change", { bubbles: true }));
        }
        return prevVal !== targetVal;
    }

    function refreshModelCompatibilityWarnings() {
        if (_compatRefreshInFlight) return _compatRefreshInFlight;
        const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
        const timer = controller ? setTimeout(() => controller.abort(), 15000) : null;
        _compatRefreshInFlight = api.fetchApi(
            "/ssg/omnibus/model_compatibility",
            controller ? { signal: controller.signal } : undefined
        )
            .then(res => (res && res.ok ? res.json() : null))
            .then(data => {
                if (data && data.warnings && typeof data.warnings === "object") {
                    const normalizedMap = {};
                    Object.entries(data.warnings).forEach(([k, v]) => {
                        if (k && v && typeof v === "object") {
                            normalizedMap[String(k).replace(/\\/g, "/").trim()] = v;
                        }
                    });
                    cachedModelWarnings = normalizedMap;
                    _cachedModelWarningsTs = Date.now();
                }
                return cachedModelWarnings || {};
            })
            .catch(e => {
                if (e?.name === "AbortError") {
                    console.warn("[SSG Model Omnibus] Model compatibility scan timed out (15000ms); using cached state.");
                } else {
                    console.warn("[SSG Model Omnibus] Model compatibility scan failed:", e);
                }
                return cachedModelWarnings || {};
            })
            .finally(() => {
                if (timer) clearTimeout(timer);
                _compatRefreshInFlight = null;
            });
        return _compatRefreshInFlight;
    }

    function ensureLoaderStyles() {
        if (_stylesInjected) return;
        _stylesInjected = true;
        const style = document.createElement("style");
        style.id = "ssg-model-omnibus-deck-styles";
        style.textContent = `
            /* ── Native DOM Flex Deck Container ── */
            .ssg-asset-deck-container {
                display: flex !important;
                flex-direction: column !important;
                gap: 3px !important;
                width: 100% !important;
                box-sizing: border-box !important;
                padding: 2px 0 !important;
                user-select: none !important;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace !important;
            }
            .ssg-asset-row {
                display: flex !important;
                align-items: center !important;
                justify-content: space-between !important;
                height: 24px !important;
                min-height: 24px !important;
                max-height: 24px !important;
                box-sizing: border-box !important;
                padding: 0 8px !important;
                background-color: #0D1117 !important;
                border: 1px solid rgba(30, 41, 59, 0.8) !important;
                border-radius: 4px !important;
                cursor: pointer !important;
                transition: background-color 0.12s ease, border-color 0.12s ease !important;
            }
            .ssg-asset-row:hover:not(.ssg-row-disabled) {
                background-color: #1e293b !important;
                border-color: ${AW_BLUE} !important;
            }
            .ssg-asset-row.ssg-row-disabled {
                background-color: rgba(11, 13, 16, 0.45) !important;
                border-color: rgba(30, 41, 59, 0.3) !important;
                opacity: 0.35 !important;
                pointer-events: none !important;
                cursor: default !important;
            }
            .ssg-asset-row.ssg-row-warning {
                background-color: rgba(45, 16, 20, 0.88) !important;
                border-color: rgba(239, 68, 68, 0.55) !important;
            }
            .ssg-asset-row.ssg-row-warning:hover:not(.ssg-row-disabled) {
                background-color: rgba(65, 22, 28, 0.94) !important;
                border-color: #f87171 !important;
            }
            .ssg-asset-tag {
                font-size: 10px !important;
                font-family: 'Courier New', Courier, monospace !important;
                font-weight: 700 !important;
                letter-spacing: 0.05em !important;
                color: ${AW_BLUE} !important;
                width: 46px !important;
                flex-shrink: 0 !important;
            }
            .ssg-asset-tag.disabled {
                color: #475569 !important;
            }
            .ssg-asset-stem {
                flex: 1 !important;
                font-size: 11px !important;
                font-family: 'Courier New', Courier, monospace !important;
                color: #d1d5db !important;
                overflow: hidden !important;
                text-overflow: ellipsis !important;
                white-space: nowrap !important;
                padding: 0 6px !important;
                text-align: left !important;
            }
            .ssg-asset-stem.unselected {
                color: ${AW_TEXT_MUTED} !important;
            }
            .ssg-asset-stem.disabled {
                color: #475569 !important;
            }
            .ssg-asset-stem.warning {
                color: #fca5a5 !important;
            }
            .ssg-asset-icon {
                font-size: 11px !important;
                color: #64748b !important;
                flex-shrink: 0 !important;
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
            }
            .ssg-asset-icon.warning {
                color: #f87171 !important;
            }
            /* ── Red Warning Badges inside Tree Explorer ── */
            .ssg-tree-explorer-modal .ssg-tree-file-row.ssg-warning-amber {
                color: #f87171 !important;
                opacity: 0.88 !important;
            }
            .ssg-tree-explorer-modal .ssg-tree-badge-warning {
                background: rgba(239, 68, 68, 0.16) !important;
                color: #f87171 !important;
                border: 1px solid rgba(239, 68, 68, 0.55) !important;
            }
            /* ── Master Settings Modal Matrix Tables ── */
            .ssg-matrix-table {
                width: 100% !important;
                border-collapse: collapse !important;
                font-size: 11px !important;
                text-align: left !important;
                margin-top: 4px !important;
            }
            .ssg-matrix-table th {
                background: #141920 !important;
                color: ${AW_BLUE} !important;
                padding: 6px 8px !important;
                border: 1px solid #1e2530 !important;
                font-family: monospace !important;
                text-transform: uppercase !important;
            }
            .ssg-matrix-table td {
                background: #0d1014 !important;
                color: #d1d5db !important;
                padding: 6px 8px !important;
                border: 1px solid #1e2530 !important;
                line-height: 1.4 !important;
            }
            .ssg-matrix-table tr:hover td {
                background: #161222 !important;
            }
            .ssg-tag-arch {
                display: inline-block !important;
                background: rgba(0, 229, 255, 0.1) !important;
                color: ${AW_BLUE} !important;
                border: 1px solid rgba(0, 229, 255, 0.3) !important;
                border-radius: 3px !important;
                padding: 1px 5px !important;
                font-weight: 600 !important;
                font-family: monospace !important;
            }
            .ssg-deck-select {
                width: 100% !important;
                background: #0D1117 !important;
                border: 1px solid #242c37 !important;
                border-radius: 4px !important;
                color: #ffffff !important;
                font-family: monospace !important;
                font-size: 11px !important;
                padding: 6px 8px !important;
                outline: none !important;
            }
            .ssg-deck-select:focus {
                border-color: ${AW_BLUE} !important;
            }
            .ssg-asset-controls { display:inline-flex !important; align-items:center !important; gap:4px !important; flex-shrink:0 !important; }
            .ssg-dom-info-btn { flex:0 0 15px !important; width:15px !important; height:15px !important; border-radius:50% !important; display:inline-flex !important; align-items:center !important; justify-content:center !important; font-size:10px !important; font-weight:700 !important; font-family:Georgia,serif !important; font-style:italic !important; color:#94A3B8 !important; background:rgba(255,255,255,0.05) !important; border:1px solid rgba(255,255,255,0.16) !important; cursor:pointer !important; padding:0 !important; line-height:1 !important; transition:color 0.15s,border-color 0.15s,background 0.15s !important; }
            .ssg-dom-info-btn:hover { color:#FFFFFF !important; border-color:${AW_BLUE} !important; background:rgba(0,229,255,0.16) !important; }
            .ssg-dom-info-btn.ssg-has-civitai { color:${AW_EMERALD} !important; border-color:rgba(0,255,102,0.45) !important; }
            .ssg-model-quick-hud { position:fixed !important; width:340px !important; max-width:92vw !important; background:#0B0D10 !important; border:1px solid ${AW_BLUE} !important; border-radius:6px !important; box-shadow:0 12px 32px rgba(0,0,0,0.9),0 0 14px rgba(0,229,255,0.28) !important; z-index:100220 !important; display:flex !important; flex-direction:column !important; overflow:hidden !important; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,monospace !important; user-select:text !important; }
            .ssg-model-hud-hero { width:100% !important; height:185px !important; background:#040608 !important; display:flex !important; align-items:center !important; justify-content:center !important; overflow:hidden !important; position:relative !important; border-bottom:1px solid #1E293B !important; }
            .ssg-model-hud-hero img, .ssg-model-hud-hero video { max-width:100% !important; max-height:100% !important; object-fit:contain !important; }
            .ssg-model-hud-close { position:absolute !important; top:6px !important; right:6px !important; width:22px !important; height:22px !important; border-radius:50% !important; background:rgba(11,13,16,0.82) !important; border:1px solid #334155 !important; color:#FFFFFF !important; display:flex !important; align-items:center !important; justify-content:center !important; cursor:pointer !important; font-size:11px !important; line-height:1 !important; }
            .ssg-model-hud-close:hover { background:#FF3333 !important; border-color:#FF3333 !important; }
            .ssg-model-hud-body { padding:10px 12px !important; display:flex !important; flex-direction:column !important; gap:8px !important; font-size:11px !important; color:#CBD5E1 !important; }
            .ssg-model-hud-civ-btn { background:rgba(0,229,255,0.12) !important; border:1px solid ${AW_BLUE} !important; color:#FFFFFF !important; border-radius:3px !important; padding:2px 6px !important; font-size:9px !important; cursor:pointer !important; text-decoration:none !important; display:inline-flex !important; align-items:center !important; gap:3px !important; flex-shrink:0 !important; }
            .ssg-model-hud-civ-btn:hover { background:${AW_BLUE} !important; color:#0B0D10 !important; }
            .ssg-omnibus-nav-divider { margin:8px 0 4px 0 !important; padding:4px 8px !important; font-family:monospace !important; font-size:9px !important; font-weight:800 !important; letter-spacing:0.08em !important; text-transform:uppercase !important; color:${AW_BLUE} !important; background:rgba(0,229,255,0.08) !important; border-left:2px solid ${AW_BLUE} !important; border-radius:3px !important; }
            .ssg-omnibus-hero-stage { width:100% !important; height:240px !important; background:#040608 !important; border:1px solid #1E293B !important; border-radius:6px !important; display:flex !important; align-items:center !important; justify-content:center !important; overflow:hidden !important; }
            .ssg-omnibus-hero-stage img, .ssg-omnibus-hero-stage video { max-width:100% !important; max-height:100% !important; object-fit:contain !important; }
            .ssg-omnibus-thumb-strip { display:flex !important; gap:6px !important; overflow-x:auto !important; padding:4px 0 !important; }
            .ssg-omnibus-thumb { width:56px !important; height:56px !important; flex:0 0 56px !important; border-radius:4px !important; overflow:hidden !important; border:1px solid #1E293B !important; cursor:pointer !important; background:#040608 !important; }
            .ssg-omnibus-thumb.active, .ssg-omnibus-thumb:hover { border-color:${AW_BLUE} !important; }
            .ssg-omnibus-thumb img, .ssg-omnibus-thumb video { width:100% !important; height:100% !important; object-fit:cover !important; }
        `;
        document.head.appendChild(style);
    }

    async function recallModelPairing(node, modelName) {
        if (!modelName || modelName === "None" || modelName.toLowerCase().startsWith("checkpoints/")) {
            const state = getNormalizedLoaderState(node);
            if (state.is_monolithic) {
                state.is_monolithic = false;
                captureActiveStateToSlot(node, state);
                commitLoaderState(node, state);
            }
            return;
        }
        const suiteCtx = detectOmnibusSuiteContext(node, app?.graph);
        const warning = lookupModelWarning(modelName);
        const sniffedSpec = getTaxonomySpec(sniffModelArchitecture(modelName));
        const isNativeUnsupported = Boolean(
            (warning && (
                warning.badge === "REQUIRES WRAPPER NODE" ||
                String(warning.badge || "").toUpperCase().includes("WRAPPER")
            )) ||
            sniffedSpec?.native_comfy_supported === false
        );
        const isSuiteUnsupported = Boolean(
            !suiteCtx.isStandalone && (
                warning?.ssg_workflow_supported === false ||
                sniffedSpec?.ssg_workflow_supported === false
            )
        );
        if (isNativeUnsupported || isSuiteUnsupported) {
            const state = getNormalizedLoaderState(node);
            if (state.is_monolithic) {
                state.is_monolithic = false;
                captureActiveStateToSlot(node, state);
                commitLoaderState(node, state);
            }
            return;
        }
        try {
            const res = await api.fetchApi(`/ssg/omnibus/memory/get?model=${encodeURIComponent(modelName)}`);
            const data = await res.json();
            const inferredSpec = data?.inferred_family ? getTaxonomySpec(data.inferred_family) : null;
            if (inferredSpec?.native_comfy_supported === false) {
                return;
            }
            if (!suiteCtx.isStandalone && inferredSpec?.ssg_workflow_supported === false) {
                return;
            }
            if (data.success && data.record) {
                const rec = data.record;
                setNodeWidgetValue(node, "clip_name1", rec.clip_name1);
                setNodeWidgetValue(node, "clip_name2", rec.clip_name2);
                setNodeWidgetValue(node, "clip_name3", rec.clip_name3);
                setNodeWidgetValue(node, "vae_name", rec.vae_name);
                setNodeWidgetValue(node, "audio_vae_name", rec.audio_vae_name);
                const state = getNormalizedLoaderState(node);
                state.is_monolithic = Boolean(rec.is_monolithic);
                captureActiveStateToSlot(node, state);
                commitLoaderState(node, state);
                node.updateChassisFace();
            }
        } catch (e) {
            console.warn("[SSG Model Omnibus] Failed to recall pairing memory:", e);
        }
    }

    async function persistModelPairing(node) {
        const getVal = (name) => {
            const w = node.widgets?.find(x => x.name === name);
            return String(w?.value || "None");
        };
        const mVal = getVal("model_name");
        if (!mVal || mVal === "None" || mVal.toLowerCase().startsWith("checkpoints/")) return;
        const payload = {
            model_name: mVal,
            clip_name1: getVal("clip_name1"),
            clip_name2: getVal("clip_name2"),
            clip_name3: getVal("clip_name3"),
            vae_name: getVal("vae_name"),
            audio_vae_name: getVal("audio_vae_name")
        };
        try {
            await api.fetchApi("/ssg/omnibus/memory/save", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
        } catch (e) {
            console.warn("[SSG Model Omnibus] Failed to save pairing record:", e);
        }
    }

    function getEmptySlotData(slotKey) {
        return {
            name: `Model Stack ${slotKey}`,
            has_data: false,
            model_name: "None",
            clip_name1: "None",
            clip_name2: "None",
            clip_name3: "None",
            vae_name: "None",
            audio_vae_name: "None",
            weight_dtype: "default",
            clip_type: "AUTO",
            clip_device: "default",
            sage_attention_mode: "auto",
            torch_compile_mode: "off",
            ffn_chunking_mode: "auto",
            ffn_chunks: 8,
            is_monolithic: false
        };
    }

    function resolvePairedBusLane(node) {
        const socketWidget = node.widgets?.find(w => w.name === "target_socket");
        const targetSocket = node.properties?.target_socket || socketWidget?.value;
        if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available") {
            return null;
        }
        const socketRegistry = window.SSG_SocketRegistry || {};
        const socketRecord = socketRegistry[targetSocket] || null;
        const socketNode = socketRecord?.node || getSocketNodeForChannel(targetSocket);
        if (!socketNode && !socketRecord) return null;
        const isDormant = !!socketNode?._isDormant || socketNode?.properties?.bus_lane === 0 || socketRecord?.bus_lane === 0;
        const rawLane = isDormant ? 0 : (socketNode?.properties?.bus_lane ?? socketRecord?.bus_lane ?? 1);
        const numLane = Number(rawLane);
        if (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) {
            return Math.trunc(numLane);
        }
        return 1;
    }

    function getNormalizedLoaderState(node) {
        const rawCfgWidget = node.widgets?.find(w => w.name === "deck_config");
        let state = {
            active_pane: "overrides",
            active_slot: "A",
            slots: {
                A: getEmptySlotData("A"),
                B: getEmptySlotData("B"),
                C: getEmptySlotData("C"),
                D: getEmptySlotData("D"),
                E: getEmptySlotData("E")
            },
            weight_dtype: "default",
            clip_type: "AUTO",
            clip_device: "default",
            sage_attention_mode: "auto",
            torch_compile_mode: "off",
            ffn_chunking_mode: "auto",
            ffn_chunks: 8,
            target_model: "AUTO",
            sniffed_family_hint: "",
            is_monolithic: false,
            civitai_provider: "civitai",
            auto_fetch_civitai_meta: true,
            auto_download_civitai_preview: false
        };
        if (rawCfgWidget && rawCfgWidget.value) {
            try {
                const parsed = JSON.parse(rawCfgWidget.value);
                if (typeof parsed === "object" && parsed !== null) {
                    state = Object.assign(state, parsed);
                    state.auto_fetch_civitai_meta = parsed.auto_fetch_civitai_meta !== undefined
                        ? Boolean(parsed.auto_fetch_civitai_meta)
                        : true;
                    state.auto_download_civitai_preview = Boolean(parsed.auto_download_civitai_preview);
                    state.civitai_provider = parsed.civitai_provider || "civitai";
                    const validPerf = ["auto", "on", "off"];
                    state.sage_attention_mode = validPerf.includes(parsed.sage_attention_mode) ? parsed.sage_attention_mode : "auto";
                    state.torch_compile_mode = validPerf.includes(parsed.torch_compile_mode) ? parsed.torch_compile_mode : "off";
                    state.ffn_chunking_mode = validPerf.includes(parsed.ffn_chunking_mode) ? parsed.ffn_chunking_mode : "auto";
                    const parsedChunks = Number(parsed.ffn_chunks);
                    state.ffn_chunks = Number.isFinite(parsedChunks) ? Math.max(2, Math.min(32, Math.round(parsedChunks))) : 8;
                }
            } catch (e) {
                console.warn("[SSG Model Omnibus] Failed to parse deck_config, reverting to defaults.", e);
            }
        }
        if (!state.slots || typeof state.slots !== "object") {
            state.slots = {
                A: getEmptySlotData("A"),
                B: getEmptySlotData("B"),
                C: getEmptySlotData("C"),
                D: getEmptySlotData("D"),
                E: getEmptySlotData("E")
            };
        } else {
            ["A", "B", "C", "D", "E"].forEach(k => {
                if (!state.slots[k]) state.slots[k] = getEmptySlotData(k);
            });
        }
        return state;
    }

    function commitLoaderState(node, state) {
        const pairedLane = resolvePairedBusLane(node);
        if (pairedLane !== null) {
            state.bus_lane = pairedLane;
        }
        if (!state.manual_target_model) {
            state.target_model = "AUTO";
        }
        const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
        if (cfgWidget) {
            setNodeWidgetValue(node, cfgWidget, JSON.stringify(state), { emptyFallback: "{}" });
        }
        if (typeof node.updateChassisFace === "function") {
            node.updateChassisFace();
        }
        if (node.graph) {
            node.setDirtyCanvas(true, true);
        }
    }

    function captureActiveStateToSlot(node, state) {
        const activeKey = state.active_slot || "A";
        const getVal = (name) => String(node.widgets?.find(x => x.name === name)?.value || "None");
        const mVal = getVal("model_name");

        // Keep target_model as "AUTO" unless explicitly overridden so Python's
        // .safetensors header sniffer remains authoritative; store JS hint separately.
        if (!state.manual_target_model) {
            state.target_model = "AUTO";
        }
        state.sniffed_family_hint = (!mVal || mVal === "None") ? "" : sniffModelArchitecture(mVal);
        const pairedLane = resolvePairedBusLane(node);
        if (pairedLane !== null) {
            state.bus_lane = pairedLane;
        }

        state.slots[activeKey] = {
            name: `Model Stack ${activeKey}`,
            has_data: (mVal !== "None" && mVal.length > 0),
            model_name: mVal,
            clip_name1: getVal("clip_name1"),
            clip_name2: getVal("clip_name2"),
            clip_name3: getVal("clip_name3"),
            vae_name: getVal("vae_name"),
            audio_vae_name: getVal("audio_vae_name"),
            weight_dtype: state.weight_dtype || "default",
            clip_type: state.clip_type || "AUTO",
            clip_device: state.clip_device || "default",
            sage_attention_mode: state.sage_attention_mode || "auto",
            torch_compile_mode: state.torch_compile_mode || "off",
            ffn_chunking_mode: state.ffn_chunking_mode || "auto",
            ffn_chunks: Math.max(2, Math.min(32, Math.round(Number(state.ffn_chunks) || 8))),
            is_monolithic: Boolean(state.is_monolithic)
        };
    }

    function applySlotToNode(node, state, slotKey) {
        const slot = state.slots?.[slotKey];
        if (!slot) return;
        state.active_slot = slotKey;
        state.weight_dtype = slot.weight_dtype || "default";
        state.clip_type = slot.clip_type || "AUTO";
        state.clip_device = slot.clip_device || "default";
        state.sage_attention_mode = slot.sage_attention_mode || "auto";
        state.torch_compile_mode = slot.torch_compile_mode || "off";
        state.ffn_chunking_mode = slot.ffn_chunking_mode || "auto";
        state.ffn_chunks = Math.max(2, Math.min(32, Math.round(Number(slot.ffn_chunks) || 8)));
        state.is_monolithic = Boolean(slot.is_monolithic);
        setNodeWidgetValue(node, "model_name", slot.model_name);
        setNodeWidgetValue(node, "clip_name1", slot.clip_name1);
        setNodeWidgetValue(node, "clip_name2", slot.clip_name2);
        setNodeWidgetValue(node, "clip_name3", slot.clip_name3);
        setNodeWidgetValue(node, "vae_name", slot.vae_name);
        setNodeWidgetValue(node, "audio_vae_name", slot.audio_vae_name);
        commitLoaderState(node, state);
    }

    window.SSG_ModelMetaCache = window.SSG_ModelMetaCache || {};
    const _modelMetaInFlight = {};
    let activeModelQuickHudEl = null;
    let activeModelQuickHudCleanup = null;

    function _escapeHtml(raw) {
        return String(raw ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function _formatBytes(bytes) {
        const num = Number(bytes);
        if (!Number.isFinite(num) || num <= 0) return "—";
        const units = ["B", "KB", "MB", "GB", "TB"];
        let idx = 0;
        let val = num;
        while (val >= 1024 && idx < units.length - 1) {
            val /= 1024;
            idx++;
        }
        return `${val.toFixed(idx >= 2 ? 2 : 0)} ${units[idx]}`;
    }

    function _createOmnibusMediaEl(url, isHero = true) {
        const lower = String(url || "").toLowerCase();
        const isVideo = lower.includes(".mp4") || lower.includes(".webm");
        let el;
        if (isVideo) {
            el = document.createElement("video");
            el.autoplay = true;
            el.loop = true;
            el.muted = true;
            el.defaultMuted = true;
            el.playsInline = true;
            el.setAttribute("playsinline", "");
            el.setAttribute("muted", "");
            el.src = url;
        } else {
            el = document.createElement("img");
            el.src = url;
        }
        el.style.objectFit = isHero ? "contain" : "cover";
        return el;
    }

    async function fetchOmnibusAssetMetadata(assetName, kind = "model") {
        if (!assetName || assetName === "None") return null;
        const cleanName = stripIncompatiblePrefix(String(assetName).trim());
        const cacheKey = `${kind}:${cleanName}`;
        if (window.SSG_ModelMetaCache[cacheKey]) {
            return window.SSG_ModelMetaCache[cacheKey];
        }
        if (_modelMetaInFlight[cacheKey]) {
            return _modelMetaInFlight[cacheKey];
        }
        _modelMetaInFlight[cacheKey] = api.fetchApi(
            `/ssg/omnibus/asset_metadata?name=${encodeURIComponent(cleanName)}&kind=${encodeURIComponent(kind)}`
        )
            .then(res => (res && res.ok ? res.json() : null))
            .then(data => {
                if (data && data.status === "success") {
                    window.SSG_ModelMetaCache[cacheKey] = data;
                    if (kind === "model") {
                        window.SSG_ModelMetaCache[cleanName] = data;
                    }
                    return data;
                }
                return null;
            })
            .catch(() => null)
            .finally(() => {
                delete _modelMetaInFlight[cacheKey];
            });
        return _modelMetaInFlight[cacheKey];
    }

    function closeModelQuickHud() {
        if (activeModelQuickHudCleanup) {
            activeModelQuickHudCleanup();
            activeModelQuickHudCleanup = null;
        }
        if (activeModelQuickHudEl) {
            activeModelQuickHudEl.remove();
            activeModelQuickHudEl = null;
        }
    }

    function _buildModelHudBodyHtml(cleanName, meta, hostNode) {
        const famKey = meta?.family_key || sniffModelArchitecture(cleanName);
        const spec = getTaxonomySpec(famKey);
        const archLabel = (spec?.display_name || famKey || "Unknown").replace(/[\[\]]/g, "").trim();
        const vTag = resolveModelVariantBadge(famKey, meta ? Object.assign({}, meta, { name: cleanName }) : cleanName);
        const vBadgeHtml = buildVariantBadgeHtml(vTag, "full");
        const nodeState = hostNode ? getNormalizedLoaderState(hostNode) : null;
        const quantLabel = meta?.quantization || (nodeState?.weight_dtype && nodeState.weight_dtype !== "default" ? nodeState.weight_dtype.toUpperCase() : "Default");
        const titleStem = meta?.display_name || cleanName.split("/").pop().replace(/\.[^/.]+$/, "");
        const civBtnHtml = meta?.civitai_id
            ? `<a class="ssg-model-hud-civ-btn" href="https://civitai.com/models/${encodeURIComponent(meta.civitai_id)}" target="_blank" rel="noopener">🌐 Civitai</a>`
            : "";
        const tagsHtml = Array.isArray(meta?.tags) && meta.tags.length > 0
            ? `<div style="display:flex;flex-wrap:wrap;gap:4px;">${meta.tags.slice(0, 8).map(t => `<span style="padding:1px 5px;border-radius:3px;background:#111827;border:1px solid #1E293B;color:#94A3B8;font-size:9px;font-family:monospace;">${_escapeHtml(t)}</span>`).join("")}</div>`
            : "";
        const descHtml = meta?.description
            ? `<div style="max-height:72px;overflow-y:auto;padding:6px 8px;background:#07090C;border:1px solid #1E293B;border-radius:4px;font-size:10px;color:#94A3B8;line-height:1.4;">${_escapeHtml(meta.description)}</div>`
            : "";

        return `
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
                <div style="font-size:12px;font-weight:700;color:#FFFFFF;word-break:break-word;">${_escapeHtml(titleStem)}</div>
                ${civBtnHtml}
            </div>
            <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;">
                ${vBadgeHtml}
                <span class="ssg-tag-arch" style="font-size:9.5px;">${_escapeHtml(archLabel)}</span>
                <span style="padding:1px 5px;border-radius:3px;background:rgba(148,163,184,0.12);border:1px solid rgba(148,163,184,0.3);color:#E2E8F0;font-family:monospace;font-size:9px;">${_escapeHtml(quantLabel)}</span>
            </div>
            <div style="display:grid;grid-template-columns:86px 1fr;gap:3px 8px;font-size:10px;font-family:monospace;">
                <span style="color:#64748B;">Base Model:</span><span style="color:#E2E8F0;">${_escapeHtml(meta?.base_model || archLabel)}</span>
                <span style="color:#64748B;">File Size:</span><span style="color:#E2E8F0;">${_formatBytes(meta?.file_size_bytes)}</span>
                <span style="color:#64748B;">Hash:</span><span style="color:${AW_BLUE};">${_escapeHtml(meta?.hash ? `${String(meta.hash).slice(0, 12)}...` : "N/A")}</span>
            </div>
            ${tagsHtml}${descHtml}
        `;
    }

    function openModelQuickHud(anchorEvent, modelName, hostNode = null, kind = "model") {
        ensureLoaderStyles();
        closeModelQuickHud();
        const cleanName = stripIncompatiblePrefix(String(modelName || "").trim());
        if (!cleanName || cleanName === "None") return;

        const hud = document.createElement("div");
        hud.className = "ssg-model-quick-hud";
        ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
            hud.addEventListener(evtName, (e) => e.stopPropagation());
        });
        hud.style.left = `${Math.min(Math.max(16, window.innerWidth - 360), Math.max(16, (anchorEvent?.clientX || 220) + 12))}px`;
        hud.style.top = `${Math.min(Math.max(72, window.innerHeight - 440), Math.max(72, (anchorEvent?.clientY || 140) - 40))}px`;

        const heroBox = document.createElement("div");
        heroBox.className = "ssg-model-hud-hero";
        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "ssg-model-hud-close";
        closeBtn.innerHTML = "✖";
        closeBtn.addEventListener("click", (e) => { e.stopPropagation(); closeModelQuickHud(); });

        const body = document.createElement("div");
        body.className = "ssg-model-hud-body";
        hud.appendChild(heroBox);
        hud.appendChild(body);

        const renderHudContent = (meta) => {
            if (!hud.isConnected) return;
            heroBox.innerHTML = "";
            if (meta?.hero_preview_url) {
                heroBox.appendChild(_createOmnibusMediaEl(meta.hero_preview_url, true));
            } else {
                const empty = document.createElement("span");
                empty.style.cssText = "color:#64748B;font-style:italic;font-size:11px;";
                empty.textContent = meta ? "No Preview Found on Disk" : "Loading preview & metadata...";
                heroBox.appendChild(empty);
            }
            heroBox.appendChild(closeBtn);
            body.innerHTML = _buildModelHudBodyHtml(cleanName, meta, hostNode);
            if (typeof requestAnimationFrame === "function") {
                requestAnimationFrame(() => {
                    if (hud.isConnected) {
                        clampFloatingOverlayToViewport(hud, { minTop: 72, margin: 16, fallbackWidth: 340, fallbackHeight: 380 });
                    }
                });
            }
        };

        document.body.appendChild(hud);
        activeModelQuickHudEl = hud;

        const existingMeta = window.SSG_ModelMetaCache[`${kind}:${cleanName}`] || null;
        renderHudContent(existingMeta);
        if (!existingMeta) {
            fetchOmnibusAssetMetadata(cleanName, kind).then((fetched) => {
                renderHudContent(fetched || { name: cleanName, kind });
            });
        }

        const onOutsideClick = (e) => { if (!hud.contains(e.target)) closeModelQuickHud(); };
        const onEscapeKey = (e) => {
            if (e.key === "Escape") {
                if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
                e.preventDefault();
                e.stopPropagation();
                e.stopImmediatePropagation();
                closeModelQuickHud();
            }
        };
        activeModelQuickHudCleanup = () => {
            document.removeEventListener("pointerdown", onOutsideClick, true);
            window.removeEventListener("keydown", onEscapeKey, true);
        };
        window.addEventListener("keydown", onEscapeKey, true);
        if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(() => {
                if (activeModelQuickHudEl === hud && hud.isConnected) {
                    clampFloatingOverlayToViewport(hud, { minTop: 72, margin: 16, fallbackWidth: 340, fallbackHeight: 380 });
                    document.addEventListener("pointerdown", onOutsideClick, true);
                }
            });
        } else {
            document.addEventListener("pointerdown", onOutsideClick, true);
        }
    }

    function _buildOmnibusArchSpecCard(familyKey) {
        const spec = (SSG_TAXONOMY_CACHE && SSG_TAXONOMY_CACHE[familyKey]) || getTaxonomySpec(familyKey);
        if (!spec) return null;
        const card = document.createElement("div");
        card.className = "ssg-deck-card";
        const topo = String(spec.encoder_topology || "single").toUpperCase();
        const cond = String(spec.conditioning_mode || "dual").toUpperCase();
        const resList = Array.isArray(spec.native_resolutions) ? spec.native_resolutions.slice(0, 6).join(", ") : "1024x1024";
        const shiftStr = (spec.flowmatch_shift !== null && spec.flowmatch_shift !== undefined) ? Number(spec.flowmatch_shift).toFixed(2) : "—";
        const embStr = (spec.embedded_guidance !== null && spec.embedded_guidance !== undefined) ? Number(spec.embedded_guidance).toFixed(1) : "—";
        const cfgStr = Array.isArray(spec.target_cfg) ? `${spec.target_cfg[0]}–${spec.target_cfg[1]} (base ${spec.baseline_cfg})` : String(spec.baseline_cfg ?? "—");
        const stepsStr = Array.isArray(spec.standard_steps) ? `${spec.standard_steps[0]}–${spec.standard_steps[1]} (base ${spec.baseline_steps})` : String(spec.baseline_steps ?? "—");
        const regOv = (spec.regional_overrides && typeof spec.regional_overrides === "object") ? spec.regional_overrides : {};
        const regKeys = Object.keys(regOv);
        let regSummary = "Same as Global";
        if (regKeys.length > 0) {
            const rParts = [];
            const rSamp = regOv.sampler || regOv.sampler_name;
            const rSched = regOv.scheduler;
            if (rSamp || rSched) rParts.push(`${rSamp || spec.baseline_sampler || "euler"}/${rSched || spec.baseline_scheduler || "simple"}`);
            if (regOv.steps !== undefined) rParts.push(`${regOv.steps}st`);
            if (regOv.cfg !== undefined) rParts.push(`CFG ${Number(regOv.cfg).toFixed(1)}`);
            if (regOv.flowmatch_shift !== undefined && regOv.flowmatch_shift !== null) rParts.push(`Shift ${Number(regOv.flowmatch_shift).toFixed(2)}`);
            if (regOv.regional_denoise !== undefined) rParts.push(`RegD ${Number(regOv.regional_denoise).toFixed(2)}`);
            if (regOv.max_pixel_budget) rParts.push(`Cap ${(Number(regOv.max_pixel_budget) / 1048576).toFixed(2)}MP`);
            regSummary = rParts.join(" • ") || "Custom Regional Profile";
        }
        card.innerHTML = `
            <div class="ssg-deck-card-title">ARCHITECTURE FAMILY SPECS (SSG TAXONOMY SSOT)</div>
            <div style="display:grid;grid-template-columns:165px 1fr;gap:6px 12px;font-size:11px;font-family:monospace;">
                <span style="color:#64748B;">Architecture Family:</span><span style="color:#FFFFFF;"><span class="ssg-tag-arch">${_escapeHtml(spec.display_name || familyKey)}</span> <small style="color:#64748B;">(${_escapeHtml(spec.family_key || familyKey)})</small></span>
                <span style="color:#64748B;">Topology / Conditioning:</span><span style="color:#E2E8F0;">${_escapeHtml(topo)} / ${_escapeHtml(cond)}</span>
                <span style="color:#64748B;">Primary / Aux CLIP:</span><span style="color:#E2E8F0;">${_escapeHtml(spec.primary_clip || "None")}${spec.auxiliary_clip ? ` + ${_escapeHtml(spec.auxiliary_clip)}` : ""}</span>
                <span style="color:#64748B;">Spatial VAE Manifold:</span><span style="color:#E2E8F0;">${_escapeHtml(spec.spatial_vae || "—")}</span>
                <span style="color:#64748B;">Global Baseline Solver:</span><span style="color:${AW_BLUE};">${_escapeHtml(spec.baseline_sampler || "euler")} / ${_escapeHtml(spec.baseline_scheduler || "simple")}</span>
                <span style="color:#64748B;">Global Steps / CFG:</span><span style="color:#E2E8F0;">${_escapeHtml(stepsStr)} • CFG ${_escapeHtml(cfgStr)}</span>
                <span style="color:#64748B;">Regional Profile:</span><span style="color:${regKeys.length > 0 ? "#10b981" : "#94A3B8"};">${_escapeHtml(regSummary)}</span>
                <span style="color:#64748B;">FlowMatch Shift / Emb:</span><span style="color:#E2E8F0;">Shift ${_escapeHtml(shiftStr)} • Embedded ${_escapeHtml(embStr)}</span>
                <span style="color:#64748B;">Prompt Dialect:</span><span style="color:#E2E8F0;">${_escapeHtml(spec.prompt_category || spec.prompt_dialect || "—")}</span>
                <span style="color:#64748B;">Native Resolutions:</span><span style="color:#94A3B8;">${_escapeHtml(resList)}</span>
            </div>
        `;
        return card;
    }

    function _buildOmnibusSidecarCard(cleanName, meta, vBadgeHtml, quantLabel) {
        const sidecarCard = document.createElement("div");
        sidecarCard.className = "ssg-deck-card";
        const sidecarTitle = document.createElement("div");
        sidecarTitle.className = "ssg-deck-card-title";
        sidecarTitle.style.cssText = "display:flex;justify-content:space-between;align-items:center;";
        sidecarTitle.innerHTML = `<span>LOCAL SIDECAR METADATA &amp; FILE TELEMETRY</span>`;
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "ssg-deck-chip";
        copyBtn.textContent = "📋 Copy JSON";
        copyBtn.addEventListener("click", () => {
            navigator.clipboard.writeText(JSON.stringify(meta?.raw_json || meta || { name: cleanName }, null, 2));
            copyBtn.textContent = "✔ Copied!";
            setTimeout(() => { copyBtn.textContent = "📋 Copy JSON"; }, 1500);
        });
        sidecarTitle.appendChild(copyBtn);
        sidecarCard.appendChild(sidecarTitle);

        const grid = document.createElement("div");
        grid.style.cssText = "display:grid;grid-template-columns:165px 1fr;gap:6px 12px;font-size:11px;font-family:monospace;padding:4px 0;";
        grid.innerHTML = `
            <span style="color:#64748B;">Asset Path:</span><span style="color:#E2E8F0;word-break:break-all;">${_escapeHtml(cleanName)}</span>
            <span style="color:#64748B;">Base Model / Variant:</span><span style="color:#FFFFFF;display:inline-flex;align-items:center;gap:6px;">${_escapeHtml(meta?.base_model || "Unknown")}${vBadgeHtml}</span>
            <span style="color:#64748B;">Quantization / Dtype:</span><span style="color:${AW_BLUE};">${_escapeHtml(quantLabel)}</span>
            <span style="color:#64748B;">File Size:</span><span style="color:#E2E8F0;">${_formatBytes(meta?.file_size_bytes)}</span>
            <span style="color:#64748B;">Civitai Model ID:</span><span style="color:#E2E8F0;">${_escapeHtml(meta?.civitai_id || "None")}</span>
            <span style="color:#64748B;">Civitai Version ID:</span><span style="color:#E2E8F0;">${_escapeHtml(meta?.civitai_version_id || "None")}</span>
            <span style="color:#64748B;">SHA-256 Hash:</span><span style="color:${AW_BLUE};word-break:break-all;">${_escapeHtml(meta?.hash || "Not Indexed")}</span>
        `;
        sidecarCard.appendChild(grid);

        if (meta?.description) {
            const descEl = document.createElement("div");
            descEl.style.cssText = "margin-top:8px;padding:8px 10px;background:#07090C;border:1px solid #1E293B;border-radius:4px;font-size:11px;color:#94A3B8;line-height:1.45;";
            descEl.textContent = meta.description;
            sidecarCard.appendChild(descEl);
        }

        const rawDetails = document.createElement("details");
        rawDetails.style.cssText = "margin-top:8px;font-size:11px;";
        rawDetails.innerHTML = `
            <summary style="cursor:pointer;color:${AW_BLUE};outline:none;">View Formatted .metadata.json Payload</summary>
            <pre style="background:#07090C;border:1px solid #1E293B;padding:10px;border-radius:4px;max-height:220px;overflow:auto;color:#94A3B8;font-size:10px;margin-top:6px;">${_escapeHtml(meta?.raw_json ? JSON.stringify(meta.raw_json, null, 2) : "// No .metadata.json sidecar found next to this asset on disk.")}</pre>
        `;
        sidecarCard.appendChild(rawDetails);
        return sidecarCard;
    }

    function renderOmnibusAssetInspectorPane(container, asset, state) {
        container.innerHTML = `<div class="ssg-deck-card"><div class="ssg-deck-card-title">${_escapeHtml(asset.label.toUpperCase())} INSPECTOR</div><div style="padding:12px;color:#64748B;font-family:monospace;font-size:11px;">Loading sidecar metadata &amp; preview...</div></div>`;
        const renderToken = Symbol("omnibus_inspector");
        container._ssgInspectorToken = renderToken;

        Promise.all([
            fetchOmnibusAssetMetadata(asset.value, asset.kind),
            ensureModelMatrixLoaded()
        ]).then(([meta]) => {
            if (container._ssgInspectorToken !== renderToken || !container.isConnected) return;
            container.innerHTML = "";

            const cleanName = stripIncompatiblePrefix(asset.value);
            const famKey = asset.kind === "model" ? (meta?.family_key || sniffModelArchitecture(cleanName)) : "";
            const vTag = resolveModelVariantBadge(famKey, meta ? Object.assign({}, meta, { name: cleanName }) : cleanName);
            const vBadgeHtml = buildVariantBadgeHtml(vTag, "full");
            const displayTitle = meta?.display_name || cleanName.split("/").pop().replace(/\.[^/.]+$/, "");
            const quantLabel = meta?.quantization || (state?.weight_dtype && state.weight_dtype !== "default" ? state.weight_dtype.toUpperCase() : "Default");

            const heroCard = document.createElement("div");
            heroCard.className = "ssg-deck-card";
            const headerRow = document.createElement("div");
            headerRow.className = "ssg-deck-card-title";
            headerRow.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;";
            headerRow.innerHTML = `
                <span style="display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    <span>${_escapeHtml(asset.label.toUpperCase())} • ${_escapeHtml(displayTitle)}</span>
                    ${vBadgeHtml}
                </span>
                ${meta?.civitai_id ? `<a class="ssg-model-hud-civ-btn" href="https://civitai.com/models/${encodeURIComponent(meta.civitai_id)}" target="_blank" rel="noopener">🌐 Open on Civitai</a>` : ""}
            `;
            heroCard.appendChild(headerRow);

            const stage = document.createElement("div");
            stage.className = "ssg-omnibus-hero-stage";
            const setHeroUrl = (url) => {
                stage.innerHTML = "";
                if (url) stage.appendChild(_createOmnibusMediaEl(url, true));
                else stage.innerHTML = `<span style="color:#64748B;font-style:italic;font-size:11px;">No Preview Media Found on Disk</span>`;
            };
            setHeroUrl(meta?.hero_preview_url || null);
            heroCard.appendChild(stage);

            const previews = Array.isArray(meta?.carousel_previews) ? meta.carousel_previews : [];
            if (previews.length > 1) {
                const strip = document.createElement("div");
                strip.className = "ssg-omnibus-thumb-strip";
                previews.forEach((p, idx) => {
                    const thumb = document.createElement("div");
                    thumb.className = `ssg-omnibus-thumb ${idx === 0 ? "active" : ""}`.trim();
                    thumb.appendChild(_createOmnibusMediaEl(p.url, false));
                    thumb.addEventListener("click", () => {
                        strip.querySelectorAll(".ssg-omnibus-thumb").forEach(t => t.classList.remove("active"));
                        thumb.classList.add("active");
                        setHeroUrl(p.url);
                    });
                    strip.appendChild(thumb);
                });
                heroCard.appendChild(strip);
            }
            container.appendChild(heroCard);

            if (asset.kind === "model" && famKey) {
                const archCard = _buildOmnibusArchSpecCard(famKey);
                if (archCard) container.appendChild(archCard);
            }
            container.appendChild(_buildOmnibusSidecarCard(cleanName, meta, vBadgeHtml, quantLabel));
        });
    }

    function openModelLoaderDeck(node) {
        ensureLoaderStyles();
        let state = getNormalizedLoaderState(node);
        captureActiveStateToSlot(node, state);

        const targetSocket = node.properties?.target_socket || "Unbound";
        const mVal = node.widgets?.find(w => w.name === "model_name")?.value || "None";
        const familyKey = sniffModelArchitecture(mVal);
        const spec = getTaxonomySpec(familyKey);
        const socketNode = getSocketNodeForChannel(targetSocket);
        let currentLane = (socketNode?.properties?.bus_lane !== undefined)
            ? socketNode.properties.bus_lane
            : 1;
        const role = socketNode?.properties?.bus_role || (currentLane === 0 ? "PARKED" : "ACTIVE");
        const isShadow = (role === "SHADOW");
        const displayArch = (spec?.display_name || familyKey).replace(/[\[\]]/g, "").trim().toUpperCase();

        const chassis = createStandardChassis({
            moduleName: "SSG MODEL OMNIBUS",
            manualId: "model_omnibus",
            manualTitle: "Model Omnibus",
            busLane: currentLane,
            modelFamily: displayArch,
            showNav: true,
            hostNode: node,
            onClose: () => {
                captureActiveStateToSlot(node, state);
                commitLoaderState(node, state);
            },
            onReset: () => {
                node._ssgFactoryReset?.();
                chassis.close();
                openModelLoaderDeck(node);
            },
            onMatrixReset: async () => {
                ["model_name", "clip_name1", "clip_name2", "clip_name3", "vae_name", "audio_vae_name"].forEach(w => setNodeWidgetValue(node, w, "None"));
                state.is_monolithic = false;
                captureActiveStateToSlot(node, state);
                commitLoaderState(node, state);
                await ensureModelMatrixLoaded();
                reconcileConfiguredOmnibusState(node);
                node.updateChassisFace();
                chassis.close();
                openModelLoaderDeck(node);
            },
            matrixResetDescription: "Clears the active model and paired CLIP/VAE overrides to None, reloads Model Matrix specs, and restores a clean naked baseline state.\n\nNo other module's model_pairings.json entries are deleted."
        });

        const { busBtn, centerBay, mainStage, navRail, createTab } = chassis;
        if (busBtn && isShadow) {
            busBtn.textContent = `B${currentLane}*`;
            busBtn.style.color = SSG_COLOR_ICE_BLUE;
            busBtn.style.borderColor = SSG_COLOR_ICE_BLUE;
        }

        const tabControllers = {};
        function getLoadedAssetInspectors() {
            const getW = (name) => String(node.widgets?.find(w => w.name === name)?.value || "None").trim();
            const defs = [
                { id: "inspect_model", widget: "model_name", kind: "model", label: "Model", icon: "🧠" },
                { id: "inspect_clip1", widget: "clip_name1", kind: "clip", label: "CLIP 1", icon: "📝" },
                { id: "inspect_clip2", widget: "clip_name2", kind: "clip", label: "CLIP 2", icon: "📝" },
                { id: "inspect_clip3", widget: "clip_name3", kind: "clip", label: "CLIP 3", icon: "📝" },
                { id: "inspect_vae", widget: "vae_name", kind: "vae", label: "VAE", icon: "🎨" },
                { id: "inspect_audio_vae", widget: "audio_vae_name", kind: "audio_vae", label: "Audio VAE", icon: "♫" }
            ];
            return defs
                .map(d => Object.assign({}, d, { value: stripIncompatiblePrefix(getW(d.widget)) }))
                .filter(d => d.value && d.value !== "None");
        }

        function switchTab(targetId) {
            const validId = tabControllers[targetId] ? targetId : "overrides";
            state.active_pane = validId;
            Object.keys(tabControllers).forEach(id => {
                tabControllers[id].element.classList.toggle("active", id === validId);
            });
            renderDeckPane(validId);
        }

        function rebuildSidebarTabs() {
            if (!navRail) return;
            navRail.innerHTML = "";
            Object.keys(tabControllers).forEach(k => delete tabControllers[k]);

            tabControllers["overrides"] = createTab("overrides", "Precision & Encoders", "⚙");
            tabControllers["overrides"].element.addEventListener("click", () => switchTab("overrides"));

            tabControllers["cheatsheet"] = createTab("cheatsheet", "Architecture Matrix", "📊");
            tabControllers["cheatsheet"].element.addEventListener("click", () => switchTab("cheatsheet"));

            const loadedAssets = getLoadedAssetInspectors();
            if (loadedAssets.length > 0) {
                const divider = document.createElement("div");
                divider.className = "ssg-omnibus-nav-divider";
                divider.textContent = "Loaded Assets";
                navRail.appendChild(divider);

                loadedAssets.forEach(asset => {
                    const stem = asset.value.split("/").pop().replace(/\.[^/.]+$/, "");
                    const shortStem = stem.length > 16 ? `${stem.slice(0, 15)}…` : stem;
                    const tab = createTab(asset.id, `${asset.label}: ${shortStem}`, asset.icon);
                    if (tab) {
                        tab.element.title = `${asset.label}: ${asset.value}`;
                        tab.element.addEventListener("click", () => switchTab(asset.id));
                        tabControllers[asset.id] = tab;
                    }
                });
            }
        }

        // ── CENTER BAY: Universal Stack Bank Cockpit (A-E Models) ──
        const bankCockpit = createStackBankCockpit({
            moduleType: "models",
            state: state,
            onSlotSwitch: (slotKey) => {
                captureActiveStateToSlot(node, state);
                applySlotToNode(node, state, slotKey);
                rebuildSidebarTabs();
                switchTab(state.active_pane || "overrides");
            },
            onStateChange: (slotKey, action) => {
                if (action === "load" || action === "empty") {
                    applySlotToNode(node, state, slotKey);
                }
                commitLoaderState(node, state);
                rebuildSidebarTabs();
                switchTab(state.active_pane || "overrides");
            },
            checkSlotHasData: (slot) => {
                return Boolean(slot && slot.model_name && slot.model_name !== "None");
            },
            getEmptySlotPayload: (slotKey) => getEmptySlotData(slotKey),
            getTargetArch: () => {
                const curM = node.widgets?.find(x => x.name === "model_name")?.value;
                return sniffModelArchitecture(curM || "sdxl");
            }
        });
        centerBay.appendChild(bankCockpit.element);

        // ------------------------------------------------------------------
        // WORKSPACE & TABS (SLOTS A-E & DEDICATED ASSET INSPECTORS)
        // ------------------------------------------------------------------
        mainStage.innerHTML = "";
        mainStage.style.overflowY = "auto";
        mainStage.style.padding = "16px";
        rebuildSidebarTabs();

        function renderDeckPane(paneId) {
            mainStage.innerHTML = "";
            if (paneId === "overrides") {
                const overridesGrid = document.createElement("div");
                overridesGrid.style.cssText = "display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; align-items: start;";

                const card = document.createElement("div");
                card.className = "ssg-deck-card";
                card.style.margin = "0";

                const title = document.createElement("div");
                title.className = "ssg-deck-card-title";
                title.textContent = `Model Precision & Weight Quantization (Bank ${state.active_slot || "A"})`;
                card.appendChild(title);

                const rowDtype = document.createElement("div");
                rowDtype.className = "ssg-deck-row";
                rowDtype.innerHTML = `<label>Model Weight Dtype:</label>`;

                const selectDtype = document.createElement("select");
                selectDtype.className = "ssg-deck-select";
                const dtypes = [
                    { id: "default", label: "Default (Inferred from Model)" },
                    { id: "fp8_e4m3fn", label: "fp8_e4m3fn (Modern Scaled Quant)" },
                    { id: "fp8_e5m2", label: "fp8_e5m2 (Standard FP8)" },
                    { id: "fp16", label: "fp16 (Full Precision Half)" },
                    { id: "bf16", label: "bf16 (Bfloat16 Precision)" }
                ];
                dtypes.forEach(d => {
                    const opt = document.createElement("option");
                    opt.value = d.id;
                    opt.textContent = d.label;
                    opt.selected = state.weight_dtype === d.id;
                    selectDtype.appendChild(opt);
                });
                selectDtype.addEventListener("change", (e) => {
                    state.weight_dtype = e.target.value;
                    captureActiveStateToSlot(node, state);
                    commitLoaderState(node, state);
                });
                rowDtype.appendChild(selectDtype);
                card.appendChild(rowDtype);

                const clipCard = document.createElement("div");
                clipCard.className = "ssg-deck-card";
                clipCard.style.margin = "0";

                const clipTitle = document.createElement("div");
                clipTitle.className = "ssg-deck-card-title";
                clipTitle.textContent = "Text Encoder (CLIP) Routing Policy";
                clipCard.appendChild(clipTitle);

                const rowClip = document.createElement("div");
                rowClip.className = "ssg-deck-row";
                rowClip.innerHTML = `<label>CLIP Type Override:</label>`;

                const selectClip = document.createElement("select");
                selectClip.className = "ssg-deck-select";
                const clipTypes = OMNIBUS_CLIP_TYPE_OPTIONS;
                clipTypes.forEach(c => {
                    const opt = document.createElement("option");
                    opt.value = c.id;
                    opt.textContent = c.label;
                    opt.selected = state.clip_type === c.id;
                    selectClip.appendChild(opt);
                });
                selectClip.addEventListener("change", (e) => {
                    state.clip_type = e.target.value;
                    captureActiveStateToSlot(node, state);
                    commitLoaderState(node, state);
                });
                rowClip.appendChild(selectClip);
                clipCard.appendChild(rowClip);

                const rowDev = document.createElement("div");
                rowDev.className = "ssg-deck-row";
                rowDev.innerHTML = `<label>Text Encoder Device:</label>`;

                const devGroup = document.createElement("div");
                devGroup.className = "ssg-deck-chip-group";
                ["default", "cpu"].forEach(dev => {
                    const chip = document.createElement("button");
                    chip.className = `ssg-deck-chip ${state.clip_device === dev ? "active" : ""}`;
                    chip.textContent = dev === "cpu" ? "CPU (Offload / Low VRAM)" : "Default (VRAM)";
                    chip.addEventListener("click", () => {
                        state.clip_device = dev;
                        captureActiveStateToSlot(node, state);
                        commitLoaderState(node, state);
                        renderDeckPane("overrides");
                    });
                    devGroup.appendChild(chip);
                });
                rowDev.appendChild(devGroup);
                clipCard.appendChild(rowDev);

                overridesGrid.appendChild(card);
                overridesGrid.appendChild(clipCard);

                // Resolve active model's Matrix performance defaults for hint text
                const curModelVal = node.widgets?.find(x => x.name === "model_name")?.value || "None";
                const curFamilyKey = (state.manual_target_model && state.target_model && state.target_model !== "AUTO")
                    ? String(state.target_model).toLowerCase()
                    : (state.sniffed_family_hint || sniffModelArchitecture(curModelVal || "sdxl_base"));
                const activeSpec = (SSG_TAXONOMY_CACHE && SSG_TAXONOMY_CACHE[curFamilyKey]) || getTaxonomySpec(curFamilyKey) || {};
                const sageDef = Boolean(activeSpec.sage_attention_default);
                const compileDef = Boolean(activeSpec.torch_compile_default);
                const ffnDef = Boolean(activeSpec.ffn_chunking_default);
                const ffnChunksDef = Number.isFinite(Number(activeSpec.ffn_chunks_default)) ? Math.max(2, Math.min(32, Math.round(Number(activeSpec.ffn_chunks_default)))) : 8;

                const perfCard = document.createElement("div");
                perfCard.className = "ssg-deck-card";
                perfCard.style.margin = "0";

                const perfTitle = document.createElement("div");
                perfTitle.className = "ssg-deck-card-title";
                perfTitle.textContent = "Performance & Acceleration";
                perfCard.appendChild(perfTitle);

                const makeModeChips = (labelText, stateKey, defaultBool, hintExtra) => {
                    const row = document.createElement("div");
                    row.className = "ssg-deck-row";
                    row.style.marginBottom = "8px";
                    const lbl = document.createElement("label");
                    lbl.innerHTML = `${labelText}<br><small style="color:#64748B;">Matrix default: <b style="color:${defaultBool ? '#10b981' : '#94a3b8'};">${defaultBool ? "ON" : "OFF"}</b>${hintExtra ? ` • ${hintExtra}` : ""}</small>`;
                    row.appendChild(lbl);

                    const group = document.createElement("div");
                    group.className = "ssg-deck-chip-group";
                    const curMode = ["auto", "on", "off"].includes(state[stateKey]) ? state[stateKey] : (stateKey === "torch_compile_mode" ? "off" : "auto");
                    ["auto", "on", "off"].forEach(m => {
                        const chip = document.createElement("button");
                        chip.className = `ssg-deck-chip ${curMode === m ? "active" : ""}`;
                        chip.textContent = m === "auto" ? "Auto" : (m === "on" ? "On" : "Off");
                        chip.addEventListener("click", () => {
                            state[stateKey] = m;
                            captureActiveStateToSlot(node, state);
                            commitLoaderState(node, state);
                            renderDeckPane("overrides");
                        });
                        group.appendChild(chip);
                    });
                    row.appendChild(group);
                    return row;
                };

                perfCard.appendChild(makeModeChips("SageAttention:", "sage_attention_mode", sageDef, "SDPA fallback"));
                perfCard.appendChild(makeModeChips("torch.compile:", "torch_compile_mode", compileDef, "Opt-in dynamic"));
                perfCard.appendChild(makeModeChips("Safe FFN Chunking:", "ffn_chunking_mode", ffnDef, "LoRA-safe"));

                const chunksRow = document.createElement("div");
                chunksRow.className = "ssg-deck-row";
                chunksRow.style.marginTop = "4px";
                chunksRow.innerHTML = `<label>FFN Chunks (2–32):<br><small style="color:#64748B;">Applied when seq_len &ge; chunks &times; 100 (default ${ffnChunksDef}).</small></label>`;
                const chunksInput = document.createElement("input");
                chunksInput.type = "number";
                chunksInput.min = "2";
                chunksInput.max = "32";
                chunksInput.step = "1";
                chunksInput.className = "ssg-deck-select";
                chunksInput.style.cssText = "width: 78px; max-width: 78px; text-align: center;";
                chunksInput.value = String(Math.max(2, Math.min(32, Math.round(Number(state.ffn_chunks) || ffnChunksDef))));
                chunksInput.addEventListener("change", (e) => {
                    const parsed = Number(e.target.value);
                    const clamped = Number.isFinite(parsed) ? Math.max(2, Math.min(32, Math.round(parsed))) : 8;
                    state.ffn_chunks = clamped;
                    e.target.value = String(clamped);
                    captureActiveStateToSlot(node, state);
                    commitLoaderState(node, state);
                });
                chunksRow.appendChild(chunksInput);
                perfCard.appendChild(chunksRow);

                overridesGrid.appendChild(perfCard);

                const civitaiCard = document.createElement("div");
                civitaiCard.className = "ssg-deck-card";
                civitaiCard.style.margin = "0";

                const civTitle = document.createElement("div");
                civTitle.className = "ssg-deck-card-title";
                civTitle.textContent = "Civitai Metadata & Preview Sidecars (On-Run)";
                civitaiCard.appendChild(civTitle);

                const provRow = document.createElement("div");
                provRow.className = "ssg-deck-row";
                provRow.innerHTML = `<label>Civitai Web &amp; API Service Provider:</label>`;
                const provSelect = document.createElement("select");
                provSelect.className = "ssg-deck-select";
                provSelect.style.maxWidth = "240px";
                provSelect.innerHTML = `
                    <option value="civitai">Civitai Standard (civitai.com)</option>
                    <option value="civitai_red">Civitai Red (civitai.red)</option>
                `;
                provSelect.value = state.civitai_provider || "civitai";
                provSelect.addEventListener("change", (e) => {
                    state.civitai_provider = e.target.value;
                    commitLoaderState(node, state);
                });
                provRow.appendChild(provSelect);
                civitaiCard.appendChild(provRow);

                const metaToggleWrap = document.createElement("div");
                metaToggleWrap.style.marginTop = "8px";
                const metaRow = document.createElement("div");
                metaRow.className = "ssg-deck-row";
                const metaChecked = state.auto_fetch_civitai_meta !== false;
                metaRow.innerHTML = `
                    <label for="ssg_omnibus_auto_fetch_meta_cb" style="cursor:pointer;">Auto-Fetch Civitai Metadata on Run<br><small style="color:#64748B;">Populates missing <code>.metadata.json</code> sidecars by SHA-256 for executed models, CLIPs, and VAEs.</small></label>
                    <input type="checkbox" id="ssg_omnibus_auto_fetch_meta_cb" style="accent-color:${AW_BLUE}; cursor:pointer;" ${metaChecked ? "checked" : ""}>
                `;
                const metaCb = metaRow.querySelector("#ssg_omnibus_auto_fetch_meta_cb");
                metaCb.addEventListener("change", (e) => {
                    state.auto_fetch_civitai_meta = Boolean(e.target.checked);
                    commitLoaderState(node, state);
                });
                metaToggleWrap.appendChild(metaRow);

                const metaWarn = document.createElement("div");
                metaWarn.style.cssText = "margin-top:6px; padding:7px 10px; border-radius:4px; background:rgba(245, 158, 11, 0.10); border:1px solid rgba(245, 158, 11, 0.45); color:#F59E0B; font-size:11px; line-height:1.45;";
                metaWarn.innerHTML = "&#9888; Disabling this degrades architecture auto-detection and sampling calibration when local <code>.metadata.json</code> sidecars are missing.";
                metaToggleWrap.appendChild(metaWarn);
                civitaiCard.appendChild(metaToggleWrap);

                const prevRow = document.createElement("div");
                prevRow.className = "ssg-deck-row";
                prevRow.style.marginTop = "10px";
                const prevChecked = Boolean(state.auto_download_civitai_preview);
                prevRow.innerHTML = `
                    <label for="ssg_omnibus_auto_dl_preview_cb" style="cursor:pointer;">Auto-Download Civitai Preview on Run<br><small style="color:#64748B;">Opt-in: saves a local preview image alongside <code>.metadata.json</code> if no local preview exists on disk.</small></label>
                    <input type="checkbox" id="ssg_omnibus_auto_dl_preview_cb" style="accent-color:${AW_BLUE}; cursor:pointer;" ${prevChecked ? "checked" : ""}>
                `;
                const prevCb = prevRow.querySelector("#ssg_omnibus_auto_dl_preview_cb");
                prevCb.addEventListener("change", (e) => {
                    state.auto_download_civitai_preview = Boolean(e.target.checked);
                    commitLoaderState(node, state);
                });
                civitaiCard.appendChild(prevRow);

                overridesGrid.appendChild(civitaiCard);

                const guideCard = document.createElement("div");
                guideCard.className = "ssg-deck-card";
                guideCard.style.margin = "0";
                guideCard.style.gridColumn = "1 / -1";
                guideCard.innerHTML = `
                    <div class="ssg-deck-card-title">Quick Reference — Precision, Encoders &amp; Acceleration</div>
                    <div style="background:#090c10; border:1px solid #1e242c; border-radius:4px; padding:10px 12px; font-size:11px; color:#94a3b8; line-height:1.5; display:flex; flex-direction:column; gap:6px;">
                        <div><b style="color:#00E5FF;">Model Weight Dtype:</b> <code>Default</code> loads native checkpoint precision. <b style="color:#ffffff;">fp8_e4m3fn</b> cuts VRAM usage nearly in half on RTX 40/50-series GPUs with minimal quality loss; <code>bf16</code> / <code>fp16</code> uses full 16-bit precision.</div>
                        <div><b style="color:#00E5FF;">CLIP Type Override:</b> Leave on <b style="color:#ffffff;">AUTO</b> so Omnibus matches the active model architecture automatically; only override for custom/unrecognized merges.</div>
                        <div><b style="color:#00E5FF;">Text Encoder Device:</b> <b style="color:#ffffff;">Default (VRAM)</b> runs text encoders on your GPU for maximum speed. Switch to <b style="color:#ffffff;">CPU (Offload / Low VRAM)</b> if large encoders (T5-XXL, Mistral 3, Qwen3-8B) cause out-of-memory errors on 12–16 GB GPUs.</div>
                        <div><b style="color:#00E5FF;">SageAttention:</b> Applies a model-scoped attention override on the cloned MODEL (never global); <code>Auto</code> follows the Matrix default for heavy DiT/video families and falls back silently to PyTorch SDPA if missing.</div>
                        <div><b style="color:#00E5FF;">torch.compile:</b> Opt-in dynamic compilation wrapper around <code>diffusion_model</code>; defaults to OFF across all families to keep model switching instant, with automatic eager fallback on error.</div>
                        <div><b style="color:#00E5FF;">Safe FFN Chunking:</b> Wraps qualifying <code>.ff</code> forward methods without altering module hierarchy (LoRA-safe) to reduce peak VRAM when <code>seq_len &ge; chunks &times; 100</code>; <code>Auto</code> enables on heavy video families (LTX, MiniMax).</div>
                    </div>
                `;
                overridesGrid.appendChild(guideCard);
                mainStage.appendChild(overridesGrid);
            } else if (paneId === "cheatsheet") {
                const card = document.createElement("div");
                card.className = "ssg-deck-card";
                card.innerHTML = `
                    <div class="ssg-deck-card-title">Master Architecture Reference Matrix (Live Runtime SSOT)</div>
                    <div style="color: #9ca3af; font-size: 11px; margin-bottom: 8px;">Live-synced directly from <code>ssg_model_matrix.py</code>. Maps every image and video/audio-visual architecture to its text encoders, VAE manifold, Global vs. Regional sampling profiles, FlowMatch shift, embedded guidance, and native resolutions.</div>
                    <div id="ssg_omnibus_live_matrix_wrap" style="overflow-x:auto;">Loading matrix...</div>
                `;
                mainStage.appendChild(card);

                ensureModelMatrixLoaded().then(() => {
                    const wrap = card.querySelector("#ssg_omnibus_live_matrix_wrap");
                    if (!wrap) return;
                    const entries = Object.values(SSG_TAXONOMY_CACHE || {});
                    const rowsHtml = entries.map(sp => {
                        const topo = (sp.encoder_topology || "single").toUpperCase();
                        const cond = (sp.conditioning_mode || "dual").toUpperCase();
                        const c1 = sp.primary_clip ? `<strong>${sp.primary_clip}</strong>` : `<em>None</em>`;
                        const c2 = sp.auxiliary_clip ? `<strong>${sp.auxiliary_clip}</strong>` : `<em>—</em>`;
                        const vaeStr = sp.spatial_vae || "—";
                        const sampStr = `${sp.baseline_sampler || "euler"} / ${sp.baseline_scheduler || "simple"}`;
                        const stepCfg = `${sp.baseline_steps ?? 25}st • CFG ${Number(sp.baseline_cfg ?? 1.0).toFixed(1)}`;
                        const regOv = (sp.regional_overrides && typeof sp.regional_overrides === "object") ? sp.regional_overrides : {};
                        const regDef = (sp.regional_defaults && typeof sp.regional_defaults === "object") ? sp.regional_defaults : null;
                        const hasRegOv = Object.keys(regOv).length > 0;
                        let regCellHtml = `<span style="color:#64748b;font-style:italic;">Same as Global</span>`;
                        if (hasRegOv) {
                            const rSamp = (regDef?.sampler || regOv.sampler || sp.baseline_sampler || "euler");
                            const rSched = (regDef?.scheduler || regOv.scheduler || sp.baseline_scheduler || "simple");
                            const rSteps = (regDef?.steps ?? regOv.steps ?? sp.baseline_steps ?? 25);
                            const rCfg = Number(regDef?.cfg ?? regOv.cfg ?? sp.baseline_cfg ?? 1.0).toFixed(1);
                            const extras = [];
                            if (regOv.regional_denoise !== undefined) extras.push(`D:${Number(regOv.regional_denoise).toFixed(2)}`);
                            if (regOv.flowmatch_shift !== undefined && regOv.flowmatch_shift !== null && Number(regOv.flowmatch_shift) !== Number(sp.flowmatch_shift)) {
                                extras.push(`Sh:${Number(regOv.flowmatch_shift).toFixed(2)}`);
                            }
                            if (regOv.max_pixel_budget) extras.push(`${(Number(regOv.max_pixel_budget) / 1048576).toFixed(2)}MP`);
                            const extraStr = extras.length ? ` • ${extras.join(" ")}` : "";
                            const solverChanged = (rSamp !== (sp.baseline_sampler || "euler") || rSched !== (sp.baseline_scheduler || "simple"));
                            const line1 = solverChanged
                                ? `<span style="color:#10b981;">${_escapeHtml(rSamp)} / ${_escapeHtml(rSched)}</span>`
                                : `<span style="color:#10b981;">${rSteps}st • CFG ${rCfg}</span>`;
                            const line2 = solverChanged
                                ? `<span style="color:#94a3b8;">${rSteps}st • CFG ${rCfg}${_escapeHtml(extraStr)}</span>`
                                : `<span style="color:#94a3b8;">${_escapeHtml(extras.join(" • ") || "Tuned Regional")}</span>`;
                            regCellHtml = `${line1}<br>${line2}`;
                        }
                        const shiftVal = (sp.flowmatch_shift !== null && sp.flowmatch_shift !== undefined) ? Number(sp.flowmatch_shift).toFixed(2) : "—";
                        const embVal = (sp.embedded_guidance !== null && sp.embedded_guidance !== undefined) ? Number(sp.embedded_guidance).toFixed(1) : "—";
                        const resList = Array.isArray(sp.native_resolutions) ? sp.native_resolutions.slice(0, 4).join(", ") : "1024x1024";
                        let statusBadgeHtml = `<span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:9px;font-weight:700;letter-spacing:0.03em;color:#00E1FF;border:1px solid rgba(0,225,255,0.45);background:rgba(0,225,255,0.10);" title="Supported in SSG workflow">SUPPORTED</span>`;
                        if (sp.native_comfy_supported === false) {
                            statusBadgeHtml = `<span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:9px;font-weight:700;letter-spacing:0.03em;color:#fbbf24;border:1px solid rgba(251,191,36,0.5);background:rgba(251,191,36,0.12);" title="Requires third-party wrapper custom node">REQUIRES WRAPPER</span>`;
                        } else if (sp.ssg_workflow_supported === false) {
                            const badLabel = _escapeHtml(sp.ssg_unsupported_badge || "UNSUPPORTED (SSG)");
                            const badReason = _escapeHtml(sp.ssg_unsupported_reason || sp.guidance_notes || "Unsupported in SSG workflow.");
                            statusBadgeHtml = `<span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:9px;font-weight:700;letter-spacing:0.03em;color:#f87171;border:1px solid rgba(248,113,113,0.5);background:rgba(248,113,113,0.12);" title="${badReason}">${badLabel}</span>`;
                        }
                        return `
                            <tr>
                                <td><span class="ssg-tag-arch">${sp.display_name || sp.family_key}</span></td>
                                <td style="white-space:nowrap;">${statusBadgeHtml}</td>
                                <td>${topo} / ${cond}</td>
                                <td>${c1}</td>
                                <td>${c2}</td>
                                <td>${vaeStr}</td>
                                <td style="font-family:monospace;font-size:10px;">${sampStr}<br><span style="color:#94a3b8;">${stepCfg}</span></td>
                                <td style="font-family:monospace;font-size:10px;">${regCellHtml}</td>
                                <td style="font-family:monospace;font-size:10px;">Shift: ${shiftVal}<br>Emb: ${embVal}</td>
                                <td style="font-family:monospace;font-size:10px;color:#94a3b8;">${resList}</td>
                            </tr>
                        `;
                    }).join("");

                    wrap.innerHTML = `
                        <table class="ssg-matrix-table">
                            <thead>
                                <tr>
                                    <th>Architecture / Family</th>
                                    <th>SSG Status</th>
                                    <th>Topo / Cond</th>
                                    <th>CLIP 1</th>
                                    <th>CLIP 2 / 3</th>
                                    <th>VAE Manifold</th>
                                    <th>Global Baseline</th>
                                    <th>Regional Profile</th>
                                    <th>Shift / Guid</th>
                                    <th>Native Resolutions</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr>
                                    <td><span class="ssg-tag-arch">Monolithic Checkpoints</span></td>
                                    <td style="white-space:nowrap;"><span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:9px;font-weight:700;letter-spacing:0.03em;color:#00E1FF;border:1px solid rgba(0,225,255,0.45);background:rgba(0,225,255,0.10);">SUPPORTED</span></td>
                                    <td>BAKED / DUAL</td>
                                    <td><em>Baked-in</em></td>
                                    <td><em>—</em></td>
                                    <td><em>Baked-in</em></td>
                                    <td style="font-family:monospace;font-size:10px;">Auto-sniffed</td>
                                    <td style="font-family:monospace;font-size:10px;color:#64748b;"><em>Per family</em></td>
                                    <td>—</td>
                                    <td style="font-family:monospace;font-size:10px;color:#94a3b8;">Per checkpoint family</td>
                                </tr>
                                ${rowsHtml}
                            </tbody>
                        </table>
                    `;
                });
            } else if (paneId.startsWith("inspect_")) {
                const asset = getLoadedAssetInspectors().find(a => a.id === paneId);
                if (!asset) {
                    switchTab("overrides");
                    return;
                }
                renderOmnibusAssetInspectorPane(mainStage, asset, state);
            }
        }
        switchTab(state.active_pane || "overrides");
    }

    function mountNativeAssetDeck(node) {
        if (node._ssgAssetDeck) return;
        const deckContainer = document.createElement("div");
        deckContainer.className = "ssg-asset-deck-container";

        const slotKeys = [
            { id: "model_name", tag: "MODEL", kind: "model" },
            { id: "clip_name1", tag: "CLIP 1", kind: "clip" },
            { id: "clip_name2", tag: "CLIP 2", kind: "clip" },
            { id: "clip_name3", tag: "CLIP 3", kind: "clip" },
            { id: "vae_name", tag: "VAE", kind: "vae" },
            { id: "audio_vae_name", tag: "AUDIO", kind: "audio_vae" }
        ];

        const rowElements = {};
        slotKeys.forEach(slot => {
            const row = document.createElement("div");
            row.className = "ssg-asset-row";
            row.dataset.slotId = slot.id;

            const tag = document.createElement("span");
            tag.className = "ssg-asset-tag";
            tag.textContent = slot.tag;

            const stem = document.createElement("span");
            stem.className = "ssg-asset-stem unselected";
            stem.textContent = "[Select File...]";

            const icon = document.createElement("span");
            icon.className = "ssg-asset-icon";
            icon.textContent = "📁";

            row.appendChild(tag);
            row.appendChild(stem);
            row.appendChild(icon);

            row.addEventListener("pointerdown", (e) => {
                e.stopPropagation();
            });

            row.addEventListener("click", async (e) => {
                e.stopPropagation();
                if (row.classList.contains("ssg-row-disabled")) return;

                const targetWidget = node.widgets?.find(w => w.name === slot.id);
                if (!targetWidget) return;

                const fileEntries = await resolveWidgetValues(targetWidget);
                const mVal = node.widgets?.find(w => w.name === "model_name")?.value || "None";
                const familyKey = sniffModelArchitecture(mVal);

                let highlightFn = null;
                if (slot.id === "clip_name1") highlightFn = (fn) => isClipHighlighted(familyKey, 1, fn);
                else if (slot.id === "clip_name2") highlightFn = (fn) => isClipHighlighted(familyKey, 2, fn);
                else if (slot.id === "clip_name3") highlightFn = (fn) => isClipHighlighted(familyKey, 3, fn);
                else if (slot.id === "vae_name") highlightFn = (fn) => isVaeHighlighted(familyKey, fn);
                else if (slot.id === "audio_vae_name") highlightFn = (fn) => isAudioVaeHighlighted(familyKey, fn);

                const suiteCtx = detectOmnibusSuiteContext(node, app?.graph);
                let displayFiles = fileEntries;
                let warningFn = null;
                let variantBadgeFn = null;
                if (slot.id === "model_name") {
                    if (isModelWarningsCacheStale()) {
                        await refreshModelCompatibilityWarnings();
                        if (node.graph && typeof node.updateChassisFace === "function") {
                            node.updateChassisFace();
                        }
                    }
                    displayFiles = buildOmnibusModelDisplayList(
                        fileEntries,
                        lookupModelWarning,
                        suiteCtx.isStandalone,
                        INCOMPATIBLE_FOLDER_PREFIX
                    );
                    warningFn = (fullPath) => resolveOmnibusWarningDisplay(
                        lookupModelWarning(fullPath),
                        suiteCtx.isStandalone
                    );
                    variantBadgeFn = (fullPath) => {
                        const stripped = stripIncompatiblePrefix(fullPath);
                        const fam = sniffModelArchitecture(stripped);
                        return resolveModelVariantBadge(fam, stripped);
                    };
                }

                const rawCurrentVal = String(targetWidget.value || "").replace(/\\/g, "/").trim();
                let resolvedCurrentPath = (rawCurrentVal && rawCurrentVal !== "None") ? rawCurrentVal : "";
                if (slot.id === "model_name" && resolvedCurrentPath) {
                    const strippedCur = stripIncompatiblePrefix(resolvedCurrentPath);
                    resolvedCurrentPath = (!suiteCtx.isStandalone && lookupModelWarning(strippedCur))
                        ? `${INCOMPATIBLE_FOLDER_PREFIX}${strippedCur}`
                        : strippedCur;
                }

                const slotKind = slot.kind || "model";
                const treeTagLabel = (slot.id === "model_name" && suiteCtx.isStandalone)
                    ? `${slot.tag} · STANDALONE`
                    : slot.tag;
                const treeOptions = {
                    showPreviewPane: true,
                    currentPath: resolvedCurrentPath,
                    fetchPreviewMeta: (fullPath) => fetchGlobalAssetPreviewMeta(stripIncompatiblePrefix(fullPath), slotKind)
                };

                openNativeTreeExplorer(
                    `Select ${slot.tag}`,
                    treeTagLabel,
                    displayFiles,
                    async (chosen) => {
                        const cleanChosen = (slot.id === "model_name" && typeof chosen === "string")
                            ? stripIncompatiblePrefix(chosen)
                            : chosen;
                        setNodeWidgetValue(node, targetWidget, cleanChosen);
                        if (slot.id === "model_name") {
                            await recallModelPairing(node, cleanChosen);
                        } else {
                            await persistModelPairing(node);
                        }
                        const state = getNormalizedLoaderState(node);
                        captureActiveStateToSlot(node, state);
                        commitLoaderState(node, state);
                        node.updateChassisFace();
                    },
                    highlightFn,
                    false,
                    warningFn,
                    variantBadgeFn,
                    treeOptions
                );
            });

            deckContainer.appendChild(row);
            rowElements[slot.id] = { row, tag, stem, icon };
        });

        const domWidget = node.addDOMWidget("model_asset_deck", "custom", deckContainer, {
            serialize: false,
            hideOnZoom: false,
            getValue() { return ""; },
            setValue() { }
        });

        domWidget.computeSize = function (width) {
            return [width || CHASSIS_WIDTH, 164];
        };

        node._ssgAssetDeck = domWidget;
        node._ssgAssetRows = rowElements;
    }

    function isLeakedJsonValue(val) {
        if (typeof val !== "string") return false;
        const t = val.trim();
        return t.startsWith("{") && t.endsWith("}");
    }

    function reconcileConfiguredOmnibusState(node) {
        if (!node || !Array.isArray(node.widgets)) return;
        const assetSlots = ["model_name", "clip_name1", "clip_name2", "clip_name3", "vae_name", "audio_vae_name"];
        const cfgWidget = node.widgets.find(w => w.name === "deck_config");
        const rawCfg = String(cfgWidget?.value || "").trim();

        // Recover deck_config if a legacy widgets_values shift leaked JSON into an asset slot
        if (!rawCfg || rawCfg === "{}") {
            for (const slotName of assetSlots) {
                const w = node.widgets.find(x => x.name === slotName);
                if (w && isLeakedJsonValue(w.value)) {
                    try {
                        const parsed = JSON.parse(w.value);
                        if (parsed && typeof parsed === "object" && parsed.slots) {
                            setNodeWidgetValue(node, cfgWidget, w.value, { invokeCallback: false, emptyFallback: "{}" });
                            setNodeWidgetValue(node, w, "None", { invokeCallback: false });
                            break;
                        }
                    } catch (_) {}
                }
            }
        }

        const state = getNormalizedLoaderState(node);
        const activeKey = state.active_slot || "A";
        const activeSlot = state.slots?.[activeKey];
        const modelWidget = node.widgets.find(w => w.name === "model_name");
        const rawModel = String(modelWidget?.value || "None").trim();
        const modelValid = Boolean(rawModel && rawModel !== "None" && !isLeakedJsonValue(rawModel));

        if (!modelValid && activeSlot && activeSlot.model_name && activeSlot.model_name !== "None" && !isLeakedJsonValue(activeSlot.model_name)) {
            setNodeWidgetValue(node, "model_name", activeSlot.model_name, { invokeCallback: false });
            setNodeWidgetValue(node, "clip_name1", activeSlot.clip_name1, { invokeCallback: false });
            setNodeWidgetValue(node, "clip_name2", activeSlot.clip_name2, { invokeCallback: false });
            setNodeWidgetValue(node, "clip_name3", activeSlot.clip_name3, { invokeCallback: false });
            setNodeWidgetValue(node, "vae_name", activeSlot.vae_name, { invokeCallback: false });
            setNodeWidgetValue(node, "audio_vae_name", activeSlot.audio_vae_name, { invokeCallback: false });
        } else {
            const auxSlots = ["clip_name1", "clip_name2", "clip_name3", "vae_name", "audio_vae_name"];
            const sameModelAsSlot = Boolean(activeSlot && activeSlot.model_name === rawModel);
            auxSlots.forEach(slotName => {
                const w = node.widgets.find(x => x.name === slotName);
                if (!w) return;
                const curVal = String(w.value || "None").trim();
                const slotVal = activeSlot?.[slotName];
                const slotValClean = (slotVal && !isLeakedJsonValue(slotVal)) ? slotVal : "None";
                if (isLeakedJsonValue(curVal)) {
                    setNodeWidgetValue(node, w, sameModelAsSlot ? slotValClean : "None", { invokeCallback: false });
                } else if (sameModelAsSlot && (!curVal || curVal === "None") && slotValClean !== "None") {
                    setNodeWidgetValue(node, w, slotValClean, { invokeCallback: false });
                }
            });
            captureActiveStateToSlot(node, state);
            if (cfgWidget) {
                setNodeWidgetValue(node, cfgWidget, JSON.stringify(state), { invokeCallback: false, emptyFallback: "{}" });
            }
        }
        if (typeof node.updateChassisFace === "function" && !isCanvasHydrating(node)) {
            node.updateChassisFace();
        }
    }

    function clearOwnedBusModelEntries(node, preserveLane = null, targetSocket = null) {
        const channels = window.SSG_BUS?.channels;
        if (!channels || !node) return;
        const candidateLanes = new Set([0, 1, 2, 3, 4, 5]);
        if (typeof node._lastBroadcastLane === "number") {
            candidateLanes.add(node._lastBroadcastLane);
        }
        for (const ch of candidateLanes) {
            if (preserveLane !== null && ch === preserveLane) continue;
            const laneObj = channels[ch];
            const entry = laneObj?.model;
            if (!entry || entry.node_id !== node.id) continue;
            const prevModel = entry.model_name;
            delete laneObj.model;
            if (ch > 0) {
                const nextRevision = (laneObj._revision || 0) + 1;
                laneObj._revision = nextRevision;
                window.dispatchEvent(new CustomEvent("ssg:bus_lane_flushed", {
                    detail: {
                        lane: ch,
                        previous_model: prevModel,
                        new_model: "None",
                        family_key: null,
                        revision: nextRevision
                    }
                }));
                window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                    detail: {
                        lane: ch,
                        source: "model_loader",
                        role: "PARKED",
                        is_dormant: true,
                        family_key: null,
                        spec: null,
                        revision: nextRevision,
                        socket_id: targetSocket
                    }
                }));
            }
        }
    }

    function broadcastOmnibusModelState(node, opts = {}) {
        if (!node) return;
        const socketWidget = node.widgets?.find(w => w.name === "target_socket");
        const targetSocket = node.properties?.target_socket || socketWidget?.value;
        const hasSocketBinding = Boolean(
            targetSocket &&
            targetSocket !== "None" &&
            targetSocket !== "No Sockets Available" &&
            targetSocket !== "Unbound"
        );
        if (!hasSocketBinding) {
            clearOwnedBusModelEntries(node, null, null);
            node._lastBroadcastLane = 0;
            return;
        }

        const socketRegistry = window.SSG_SocketRegistry || {};
        const socketRecord = socketRegistry[targetSocket] || null;
        const graphRef = node.graph || app.graph;
        const socketNode = socketRecord?.node
            || getSocketNodeForChannel(targetSocket)
            || (graphRef ? (graphRef._nodes || []).find(n => (n?.type === "SSGSmartSocket" || n?.comfyClass === "SSGSmartSocket") && n.properties?.channel_id === targetSocket) : null);

        if (!socketNode && !socketRecord) {
            clearOwnedBusModelEntries(node, null, targetSocket);
            node._lastBroadcastLane = 0;
            return;
        }

        const isDormant = !!socketNode?._isDormant
            || socketNode?.properties?.bus_lane === 0
            || socketNode?.properties?.bus_role === "PARKED"
            || (!socketNode && (socketRecord?.bus_lane === 0 || socketRecord?.bus_role === "PARKED" || !!socketRecord?.is_dormant));
        const rawLane = isDormant ? 0 : (socketNode?.properties?.bus_lane ?? socketRecord?.bus_lane ?? 1);
        const numLane = Number(rawLane);
        const lane = (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) ? Math.trunc(numLane) : 1;
        const role = (isDormant || lane === 0) ? "PARKED" : (socketNode?.properties?.bus_role ?? socketRecord?.bus_role ?? "ACTIVE");

        if (socketRecord) {
            socketRecord.bus_lane = lane;
            socketRecord.bus_role = role;
            socketRecord.is_dormant = (lane === 0 || role === "PARKED");
        }

        // Parked on B0: evict any stale bus model entry owned by this Omnibus without clobbering the newly active bank
        if (lane === 0 || role === "PARKED") {
            clearOwnedBusModelEntries(node, null, targetSocket);
            node._lastBroadcastLane = 0;
            return;
        }

        // Active lane (> 0): clear any stale entry owned by this Omnibus on other lanes first
        clearOwnedBusModelEntries(node, lane, targetSocket);

        const state = getNormalizedLoaderState(node);
        const modelWidget = node.widgets?.find(x => x.name === "model_name");
        const activeSlotModel = state?.slots?.[state.active_slot || "A"]?.model_name;
        const mVal = opts.mVal !== undefined
            ? String(opts.mVal || "None")
            : (modelWidget ? String(modelWidget.value || "None") : String(activeSlotModel || "None"));

        if (!mVal || mVal === "None") {
            const laneObj = window.SSG_BUS?.channels?.[lane];
            if (laneObj && laneObj.model && (laneObj.model.node_id === undefined || laneObj.model.node_id === node.id)) {
                const prevModel = laneObj.model.model_name;
                delete laneObj.model;
                const nextRevision = (laneObj._revision || 0) + 1;
                laneObj._revision = nextRevision;
                window.dispatchEvent(new CustomEvent("ssg:bus_lane_flushed", {
                    detail: {
                        lane: lane,
                        previous_model: prevModel,
                        new_model: "None",
                        family_key: null,
                        revision: nextRevision
                    }
                }));
                window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                    detail: {
                        lane: lane,
                        source: "model_loader",
                        role: role,
                        is_dormant: false,
                        family_key: null,
                        spec: null,
                        revision: nextRevision,
                        socket_id: targetSocket
                    }
                }));
            }
            node._lastBroadcastLane = lane;
            return;
        }

        const familyKey = opts.familyKey || sniffModelArchitecture(mVal);
        const spec = opts.spec || getTaxonomySpec(familyKey);
        const cleanStem = mVal.replace(/\\/g, "/").split("/").pop();
        const bannerText = `${spec.display_name} | ${cleanStem}`;

        // Bypass the 50ms same-model publish debounce when taking ownership of a lane after a Router bank switch
        const existingBusModel = window.SSG_BUS?.channels?.[lane]?.model;
        const busNeedsOwnerUpdate = !existingBusModel
            || existingBusModel.node_id !== node.id
            || existingBusModel.model_name !== mVal
            || existingBusModel.family_key !== familyKey
            || node._lastBroadcastLane !== lane;
        if (busNeedsOwnerUpdate) {
            node._lastPublishTime = 0;
        }

        SSGBusEngine.publishModelSignal(node, {
            model_name: mVal,
            family_key: familyKey,
            banner_text: bannerText,
            weight_dtype: state.weight_dtype,
            clip_type: state.clip_type,
            clip_device: state.clip_device,
            sage_attention_mode: state.sage_attention_mode || "auto",
            torch_compile_mode: state.torch_compile_mode || "off",
            ffn_chunking_mode: state.ffn_chunking_mode || "auto",
            ffn_chunks: Math.max(2, Math.min(32, Math.round(Number(state.ffn_chunks) || 8))),
            conditioning_mode: spec.conditioning_mode || "dual",
            encoder_topology: spec.encoder_topology || "single",
            prompt_dialect: spec.prompt_dialect || "natural_prose"
        });
        node._lastBroadcastLane = lane;
    }

    function configureModelLoaderChassis(node) {
        if (!node) return;
        const identifier = node.type || node.comfyClass;
        if (identifier !== "SSGModelOmnibus") return;

        node.properties = node.properties || {};
        node.properties.is_model_publisher = true;
        ensureLoaderStyles();

        const targetWidgets = ["model_name", "clip_name1", "clip_name2", "clip_name3", "vae_name", "audio_vae_name", "deck_config"];
        suppressDomManifest(node, targetWidgets);

        configureStandardChassis(node, {
            id: "ssg_model_omnibus_launcher_btn",
            label: "⚙ Advanced Settings",
            onClick: () => openModelLoaderDeck(node)
        }, CHASSIS_WIDTH_STANDARD);

        mountNativeAssetDeck(node);

        node.getHUDModeBadge = () => {
            const state = getNormalizedLoaderState(node);
            const activeSlot = state.active_slot || "A";
            const mVal = String(node.widgets?.find(w => w.name === "model_name")?.value || "None");
            const hasModel = mVal && mVal !== "None";
            const familyKey = hasModel ? sniffModelArchitecture(mVal) : "";
            const spec = familyKey ? getTaxonomySpec(familyKey) : null;
            const fullFamilyLabel = String(spec?.display_name || familyKey || "")
                .replace(/[\[\]]/g, "")
                .trim();
            const shortFamilyLabel = hasModel ? formatOmnibusHudFamilyBadge(familyKey, spec) : "";
            const handleBankCycle = () => {
                const slots = ["A", "B", "C", "D", "E"];
                const curIdx = slots.indexOf(state.active_slot || "A");
                const nextSlot = slots[(curIdx + 1) % slots.length];
                captureActiveStateToSlot(node, state);
                applySlotToNode(node, state, nextSlot);
                node.updateChassisFace();
                if (typeof window.SSG_updateHUDState === "function") {
                    window.SSG_updateHUDState(app);
                }
            };
            const badges = [];
            if (shortFamilyLabel) {
                badges.push({
                    type: "info",
                    text: shortFamilyLabel,
                    color: "rgba(186, 230, 253, 0.78)",
                    bgColor: "rgba(148, 163, 184, 0.12)",
                    title: `Active Model Family: ${fullFamilyLabel || shortFamilyLabel}. Click to open Model Omnibus.`,
                    onClick: () => openModelLoaderDeck(node)
                });
            }
            badges.push({
                type: "cycle",
                text: activeSlot,
                color: SSG_COLOR_ICE_BLUE,
                bgColor: "rgba(56, 189, 248, 0.15)",
                title: `Active Model Preset Bank [${activeSlot}]. Click to cycle A-E.`,
                onCycle: handleBankCycle,
                onToggle: handleBankCycle,
                onClick: handleBankCycle
            });
            return badges;
        };

        const reorderWidgets = () => {
            if (!Array.isArray(node.widgets)) return;
            const sockW = node.widgets.find(w => w.name === "target_socket");
            const btnW = node.widgets.find(w => w.ssg_id === "ssg_model_omnibus_launcher_btn");
            const deckW = node._ssgAssetDeck;
            const coreSet = new Set([sockW, btnW, deckW]);
            const hiddenWidgets = node.widgets.filter(w => !coreSet.has(w));
            const ordered = [sockW, btnW, deckW, ...hiddenWidgets].filter(Boolean);
            node.widgets = ordered;
        };
        reorderWidgets();

        const socketWidget = node.widgets.find(w => w.name === "target_socket");
        if (socketWidget && !socketWidget._ssgOmnibusTargetHooked) {
            const origCb = socketWidget.callback;
            socketWidget.callback = function (v) {
                if (origCb) origCb.apply(this, arguments);
                node.properties = node.properties || {};
                node.properties.target_socket = v;
                node.updateChassisFace();
            };
            socketWidget._ssgOmnibusTargetHooked = true;
        }

        const modelNameWidget = node.widgets.find(w => w.name === "model_name");
        if (modelNameWidget && !modelNameWidget._ssgOmnibusModelHooked) {
            const origModelCb = modelNameWidget.callback;
            modelNameWidget.callback = function (v) {
                if (origModelCb) origModelCb.apply(this, arguments);
                if (!node._ssgUpdatingOmnibusModel) {
                    node._ssgUpdatingOmnibusModel = true;
                    try {
                        const state = getNormalizedLoaderState(node);
                        captureActiveStateToSlot(node, state);
                        const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
                        if (cfgWidget) {
                            cfgWidget.value = JSON.stringify(state);
                        }
                        node.updateChassisFace();
                    } finally {
                        node._ssgUpdatingOmnibusModel = false;
                    }
                }
            };
            modelNameWidget._ssgOmnibusModelHooked = true;
        }

        node.computeNaturalHeight = function () {
            const titleBarH = 30;
            const sockH = 28;
            const btnH = 28;
            const deckH = 164;
            const chinPadding = 10;
            return titleBarH + sockH + btnH + deckH + chinPadding;
        };

        node.computeSize = function () {
            const naturalH = node.computeNaturalHeight ? node.computeNaturalHeight() : 260;
            return [CHASSIS_WIDTH, naturalH];
        };

        node.updateChassisFace = () => {
            const getVal = (name) => {
                const w = node.widgets?.find(x => x.name === name);
                return String(w?.value || "None");
            };
            const mVal = getVal("model_name");
            const c1Val = getVal("clip_name1");
            const c2Val = getVal("clip_name2");
            const c3Val = getVal("clip_name3");
            const vVal = getVal("vae_name");
            const aVal = getVal("audio_vae_name");

            const familyKey = sniffModelArchitecture(mVal);
            const spec = getTaxonomySpec(familyKey);

            const loaderState = getNormalizedLoaderState(node);
            const isCheckpoint = mVal.toLowerCase().startsWith("checkpoints/");
            const isMonolithic = isCheckpoint || Boolean(loaderState.is_monolithic);
            const isC1Disabled = isMonolithic;

            // CLIP 2 is disabled if checkpoint/monolithic, or if architecture topology is single encoder
            const isSingleTopology = (spec.encoder_topology === "single") || (!spec.auxiliary_clip || spec.auxiliary_clip === "None");
            const isC2Disabled = isSingleTopology || isMonolithic;
            // CLIP 3 is enabled only for triple-encoder architectures (e.g., SD 3.5)
            const isC3Disabled = isMonolithic || spec.encoder_topology !== "triple";
            const isVDisabled = isMonolithic;
            const isAudioDisabled = isMonolithic || !String(spec.spatial_vae || "").toLowerCase().includes("audio");

            const resetDisabledClipWidget = (wName) => {
                const w = node.widgets?.find(x => x.name === wName);
                if (w && w.value && w.value !== "None") {
                    setNodeWidgetValue(node, w, "None");
                    return true;
                }
                return false;
            };

            let clearedStaleClip = false;
            if (isC2Disabled && resetDisabledClipWidget("clip_name2")) clearedStaleClip = true;
            if (isC3Disabled && resetDisabledClipWidget("clip_name3")) clearedStaleClip = true;

            const pairedLane = resolvePairedBusLane(node);
            const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                const state = getNormalizedLoaderState(node);
                let stateChanged = false;
                if (clearedStaleClip) {
                    const activeKey = state.active_slot || "A";
                    if (state.slots?.[activeKey]) {
                        if (isC2Disabled) state.slots[activeKey].clip_name2 = "None";
                        if (isC3Disabled) state.slots[activeKey].clip_name3 = "None";
                    }
                    stateChanged = true;
                }
                if (!state.manual_target_model && state.target_model !== "AUTO") {
                    state.target_model = "AUTO";
                    stateChanged = true;
                }
                const nextHint = (!mVal || mVal === "None") ? "" : familyKey;
                if (state.sniffed_family_hint !== nextHint) {
                    state.sniffed_family_hint = nextHint;
                    stateChanged = true;
                }
                if (pairedLane !== null && state.bus_lane !== pairedLane) {
                    state.bus_lane = pairedLane;
                    stateChanged = true;
                }
                if (stateChanged) {
                    setNodeWidgetValue(node, cfgWidget, JSON.stringify(state), { invokeCallback: false, emptyFallback: "{}" });
                }
            }

            if (node._ssgAssetRows) {
                const updateRow = (slotId, rawVal, isDisabled) => {
                    const el = node._ssgAssetRows[slotId];
                    if (!el) return;
                    const activeWarning = (!isDisabled && slotId === "model_name")
                        ? lookupModelWarning(rawVal)
                        : null;
                    if (isDisabled) {
                        el.row.classList.add("ssg-row-disabled");
                        el.row.classList.remove("ssg-row-warning");
                        el.row.title = "";
                        el.tag.classList.add("disabled");
                        el.stem.classList.add("disabled");
                        el.stem.classList.remove("unselected", "warning");
                        el.stem.textContent = "[Disabled]";
                        el.icon.classList.remove("warning");
                        el.icon.textContent = "📁";
                    } else {
                        el.row.classList.remove("ssg-row-disabled");
                        el.tag.classList.remove("disabled");
                        el.stem.classList.remove("disabled");
                        if (!rawVal || rawVal === "None") {
                            el.row.classList.remove("ssg-row-warning");
                            el.row.title = "";
                            el.stem.classList.add("unselected");
                            el.stem.classList.remove("warning");
                            el.stem.textContent = "[Select File...]";
                            el.icon.classList.remove("warning");
                            el.icon.textContent = "📁";
                        } else {
                            el.stem.classList.remove("unselected");
                            const cleanModelStr = stripIncompatiblePrefix(String(rawVal));
                            const stemText = cleanModelStr.split("/").pop();
                            if (activeWarning) {
                                const badgeText = activeWarning.badge || "INCOMPATIBLE";
                                const reasonText = activeWarning.reason || "Flagged incompatible model.";
                                el.row.classList.add("ssg-row-warning");
                                el.row.title = `⚠ ${badgeText}: ${reasonText}`;
                                el.stem.classList.add("warning");
                                el.stem.textContent = `⚠ ${stemText}`;
                                el.icon.classList.add("warning");
                                el.icon.textContent = "⚠";
                            } else {
                                el.row.classList.remove("ssg-row-warning");
                                el.row.title = stemText;
                                el.stem.classList.remove("warning");
                                el.stem.textContent = stemText;
                                el.icon.classList.remove("warning");
                                el.icon.textContent = "📁";
                            }
                        }
                    }
                };

                updateRow("model_name", mVal, false);
                updateRow("clip_name1", c1Val, isC1Disabled);
                updateRow("clip_name2", c2Val, isC2Disabled);
                updateRow("clip_name3", c3Val, isC3Disabled);
                updateRow("vae_name", vVal, isVDisabled);
                updateRow("audio_vae_name", aVal, isAudioDisabled);
            }

            broadcastOmnibusModelState(node, { mVal, familyKey, spec });

            const nextHudFamSig = (mVal && mVal !== "None") ? `${familyKey}|${loaderState.active_slot || "A"}` : `none|${loaderState.active_slot || "A"}`;
            if (node._ssgLastHudFamSig !== nextHudFamSig) {
                node._ssgLastHudFamSig = nextHudFamSig;
                if (typeof window.SSG_updateHUDState === "function") {
                    window.SSG_updateHUDState(app);
                }
            }

            const targetSockSig = node.properties?.target_socket || socketWidget?.value;
            const nodeSockRegSig = getSocketRegistryForNode(node);
            const sockRecSig = (targetSockSig && nodeSockRegSig) ? nodeSockRegSig[targetSockSig] : null;
            const sockNodeSig = sockRecSig?.node || (targetSockSig ? getSocketNodeForChannel(targetSockSig, node) : null);
            const sigLane = sockNodeSig?.properties?.bus_lane ?? sockRecSig?.bus_lane ?? 1;
            const sigRole = sockNodeSig?.properties?.bus_role ?? sockRecSig?.bus_role ?? (sigLane === 0 ? "PARKED" : "ACTIVE");
            node._lastBusStateSignature = (sockNodeSig || sockRecSig) ? `${sigLane}_${sigRole}_${targetSockSig}` : "unbound";

            const naturalH = node.computeNaturalHeight ? node.computeNaturalHeight() : 260;
            const targetW = Math.max(node.size[0] || 0, CHASSIS_WIDTH);
            node.size = [targetW, naturalH];
            if (typeof node.setSize === "function") {
                node.setSize([targetW, naturalH]);
            }
            if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        };

        if (!node._ssgOmnibusHooksBound) {
            node._ssgOmnibusHooksBound = true;

            const origOnConfigure = node.onConfigure;
            node.onConfigure = function (info) {
                if (origOnConfigure) origOnConfigure.apply(this, arguments);
                reconcileConfiguredOmnibusState(node);
            };

            const origOnDrawForeground = node.onDrawForeground;
            node.onDrawForeground = function (ctx) {
                if (origOnDrawForeground) origOnDrawForeground.apply(this, arguments);
                if (isCanvasHydrating(node)) return;
                const targetSocket = node.properties?.target_socket || socketWidget?.value;
                const nodeSockReg = getSocketRegistryForNode(node);
                const socketRecord = (targetSocket && nodeSockReg) ? nodeSockReg[targetSocket] : null;
                const socketNode = socketRecord?.node || (targetSocket ? getSocketNodeForChannel(targetSocket, node) : null);
                const lane = socketNode?.properties?.bus_lane ?? socketRecord?.bus_lane ?? 1;
                const role = socketNode?.properties?.bus_role ?? socketRecord?.bus_role ?? "ACTIVE";
                const curStateSignature = socketNode ? `${lane}_${role}_${targetSocket}` : "unbound";

                if (node._lastBusStateSignature !== curStateSignature) {
                    node._lastBusStateSignature = curStateSignature;
                    node.updateChassisFace();
                }
            };

            const origRefresh = node._ssgRefreshSocketDropdown;
            node._ssgRefreshSocketDropdown = function () {
                const prevSock = socketWidget?.value;
                if (origRefresh) origRefresh.apply(this, arguments);
                const nextSock = socketWidget?.value;
                const isFlushing = Boolean(window.SSG_HydrationEngine?.getCanvasHydrationRecord?.(node)?.isFlushing);
                if (!isCanvasHydrating(node) && !isFlushing && prevSock !== nextSock) {
                    node.updateChassisFace();
                }
            };
        }

        if (!node._ssgOmnibusEventsBound) {
            node._ssgOmnibusEventsBound = true;
            const onBusSyncEvent = (e) => {
                if (!isEventForNodeCanvas(node, e) || node._ssgHandlingBusEvent) return;
                const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
                if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                    return;
                }
                node._ssgHandlingBusEvent = true;
                try {
                    const pairedLane = resolvePairedBusLane(node);
                    // On lane flush, only re-claim immediately if this Omnibus is active on an active lane (or owns a stale lane)
                    if (e?.type === "ssg:bus_lane_flushed") {
                        const flushLane = e?.detail?.lane;
                        if (pairedLane !== null && pairedLane > 0 && (flushLane === undefined || flushLane === pairedLane)) {
                            node.updateChassisFace();
                        }
                        return;
                    }
                    // On canvas hydration, router wake-up, socket lane change, or network sync, update & publish cleanly
                    node.updateChassisFace();
                } finally {
                    node._ssgHandlingBusEvent = false;
                }
            };
            window.addEventListener("ssg:network_updated", onBusSyncEvent);
            window.addEventListener("ssg:socket_lane_changed", onBusSyncEvent);
            window.addEventListener("ssg:bus_sync_tick", onBusSyncEvent);
            window.addEventListener("ssg:bus_lane_flushed", onBusSyncEvent);
            window.addEventListener("ssg:canvas_hydrated", onBusSyncEvent);
            const origOnRemoved = node.onRemoved;
            node.onRemoved = function () {
                window.removeEventListener("ssg:network_updated", onBusSyncEvent);
                window.removeEventListener("ssg:socket_lane_changed", onBusSyncEvent);
                window.removeEventListener("ssg:bus_sync_tick", onBusSyncEvent);
                window.removeEventListener("ssg:bus_lane_flushed", onBusSyncEvent);
                window.removeEventListener("ssg:canvas_hydrated", onBusSyncEvent);
                node._ssgOmnibusEventsBound = false;
                clearOwnedBusModelEntries(node, null, node.properties?.target_socket || socketWidget?.value || null);
                node._lastBroadcastLane = 0;
                if (origOnRemoved) origOnRemoved.apply(this, arguments);
            };
        }

        node._ssgFactoryReset = () => {
            const state = getNormalizedLoaderState(node);
            const activeKey = state.active_slot || "A";
            state.slots = state.slots || {};
            state.slots[activeKey] = getEmptySlotData(activeKey);
            state.manual_target_model = false;
            state.target_model = "AUTO";
            state.sniffed_family_hint = "";
            applySlotToNode(node, state, activeKey);
            reconcileConfiguredOmnibusState(node);
            node.updateChassisFace?.();
            node.setDirtyCanvas?.(true, true);
        };
        node._ssgMatrixReset = async () => {
            reconcileConfiguredOmnibusState(node);
            node.updateChassisFace?.();
            node.setDirtyCanvas?.(true, true);
        };
        reconcileConfiguredOmnibusState(node);
    }

    app.registerExtension({
        name: "SSG.ModelOmnibus.Deck",
        async setup() {
            if (!window._ssgOmnibusModelLoadedListenerBound) {
                window._ssgOmnibusModelLoadedListenerBound = true;
                api.addEventListener("ssg_omnibus_model_loaded", (event) => {
                    try {
                        window.SSG_LAST_OMNIBUS_MODEL = event?.detail || null;
                    } catch (_) {}
                });
            }
        },
        async nodeCreated(node) {
            const id = node.type || node.comfyClass;
            if (id === "SSGModelOmnibus") {
                configureModelLoaderChassis(node);
            }
        },
        async loadedGraphNode(node) {
            const id = node.type || node.comfyClass;
            if (id === "SSGModelOmnibus") {
                configureModelLoaderChassis(node);
            }
        }
    });
})();
