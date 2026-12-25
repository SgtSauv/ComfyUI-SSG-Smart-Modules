// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_smart_assistant_commands.js
// Status: Extracted Full-Graph Command Applicator, Diff-Only Snapshot &
//         Restore Engine, Canvas Context Collector, Copycat Ref-Sheet Loader,
//         and Lip Service Prompt Sync Helpers for SSG Smart Assistant.
// ==========================================================================

import { api } from "../../../../scripts/api.js";
import {
    applyHardBypassVisualState,
    clearHardBypassState,
    isDitArchitecture
} from "../ssg_module_ui.js";
import {
    getActiveCanvasState,
    getSocketNodeForChannel,
    isSocketHardBypassed
} from "../ssg_bus.js";
import {
    getNormalizedState as getCatfishinState,
    captureCurrentToActiveSlot as captureCatfishinSlot
} from "./ssg_catfishin_state.js";
import { compilePromptsAndCommit as compileCatfishinAndCommit } from "./ssg_catfishin_compiler.js";

export function createAssistantCommandEngine(deps) {
    const getApp = () => (typeof deps.getApp === "function" ? deps.getApp() : deps.app);
    const getState = () => deps.getState();
    const setState = (next) => deps.setState(next);
    const getDefaultState = () => deps.getDefaultState();
    const postBackendConfig = (...args) => deps.postBackendConfig(...args);
    const renderAllAssistantNodes = () => deps.renderAllAssistantNodes();
    const fetchBackendState = () => deps.fetchBackendState();
    const detectCanvasLipGeneratorArmed = (appInstance) => deps.detectCanvasLipGeneratorArmed(appInstance);
    const resolveAssistantFamilyKey = (rawFamily, modelHint, dialectHint) => deps.resolveAssistantFamilyKey(rawFamily, modelHint, dialectHint);
    const speakAssistantReply = (text, opts) => (typeof deps.speakAssistantReply === "function" ? deps.speakAssistantReply(text, opts) : undefined);

    function collectActiveCanvasLoraTriggers(appInstance = getApp()) {
        const triggers = [];
        const seen = new Set();
        const addRaw = (val) => {
            if (Array.isArray(val)) { val.forEach(addRaw); return; }
            for (const part of String(val || "").split(",")) {
                const clean = part.trim().replace(/^[,;\s]+|[,;\s]+$/g, "");
                if (clean && !seen.has(clean.toLowerCase())) {
                    seen.add(clean.toLowerCase());
                    triggers.push(clean);
                }
            }
        };
        const scanStack = (arr) => {
            if (!Array.isArray(arr)) return;
            for (const item of arr) {
                if (!item || typeof item !== "object" || item.enabled === false || item.bypass === true) continue;
                if (item.selected_triggers) addRaw(item.selected_triggers);
                if (item.primary_anchor) addRaw(item.primary_anchor);
                if (!item.selected_triggers) addRaw(item.triggers || item.author_triggers);
            }
        };
        const activeLane = getState().bus_snapshot?.lane || 1;
        const busLoras = window.SSG_BUS?.channels?.[activeLane]?.loras || {};
        scanStack(busLoras.stack);
        scanStack(busLoras.regional_stack);
        scanStack(busLoras.detailer_stack);
        for (const tb of findNodesByClass("SSGLoraToolbox", appInstance)) {
            const cfgW = tb.widgets?.find(w => w.name === "deck_config");
            try {
                const parsed = cfgW?.value ? (typeof cfgW.value === "string" ? JSON.parse(cfgW.value) : cfgW.value) : {};
                scanStack(parsed?.stack);
                scanStack(parsed?.regional_stack);
                scanStack(parsed?.detailer_stack);
                scanStack(tb.state?.stack);
                scanStack(tb.state?.regional_stack);
                scanStack(tb.state?.detailer_stack);
            } catch (_) {}
        }
        return triggers;
    }

    function stripDuplicateLoraTriggersClient(promptText, activeTriggers) {
        let cleaned = String(promptText || "").trim();
        if (!cleaned || !Array.isArray(activeTriggers) || activeTriggers.length === 0) return cleaned;
        const sorted = activeTriggers.slice().sort((a, b) => b.length - a.length);
        let touched = false;
        for (const trig of sorted) {
            const esc = trig.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
            const reWeighted = new RegExp(`(^|[\\s,;(])\\(\\s*${esc}\\s*:[0-9.]+\\s*\\)(?=$|[\\s,;.)!?])`, "gi");
            const rePlain = new RegExp(`(^|[\\s,;(])${esc}(?=$|[\\s,;.)!?])`, "gi");
            const next = cleaned.replace(reWeighted, "$1").replace(rePlain, "$1");
            if (next !== cleaned) {
                cleaned = next;
                touched = true;
            }
        }
        if (touched) {
            cleaned = cleaned
                .replace(/\(\s*\)/g, "")
                .replace(/\s*,\s*,+/g, ", ")
                .replace(/\s{2,}/g, " ")
                .replace(/\s+([,.;!?])/g, "$1")
                .replace(/^[\s,;]+|[\s,;]+$/g, "");
        }
        return cleaned;
    }

    function syncLipServicePromptFace(lip, proposal = {}, opts = {}) {
        if (!lip) return { ok: false, message: "No SSG Lip Service node found on active canvas." };
        const { clearIfMissing = false, stripTriggers = true } = opts;
        const activeTrigs = stripTriggers ? collectActiveCanvasLoraTriggers(getApp()) : [];
        const hasPos = proposal && Object.prototype.hasOwnProperty.call(proposal, "positive");
        const hasNeg = proposal && Object.prototype.hasOwnProperty.call(proposal, "negative");

        const posW = lip.widgets?.find(w => w.name === "positive_prompt");
        const negW = lip.widgets?.find(w => w.name === "negative_prompt");
        const updatedFields = [];

        const rawPos = typeof proposal?.positive === "string" ? proposal.positive : "";
        const nextPos = hasPos
            ? (stripTriggers ? stripDuplicateLoraTriggersClient(rawPos, activeTrigs) : rawPos.trim())
            : "";
        const shouldApplyPos = clearIfMissing || (hasPos && typeof proposal?.positive === "string" && nextPos.length > 0);

        if (shouldApplyPos) {
            lip._liveExecutedPositive = null;
            if (lip.regionalEngine) {
                lip.regionalEngine.globalPrompt = nextPos;
                if (lip.regionalEngine.promptInputElement && lip.regionalEngine.activeBoxIndex === 0) {
                    lip.regionalEngine.promptInputElement.value = nextPos;
                }
            }
            if (posW) {
                if (typeof posW.setValue === "function") posW.setValue(nextPos);
                else posW.value = nextPos;
                if (posW.inputEl && posW.inputEl.value !== nextPos) posW.inputEl.value = nextPos;
                if (typeof posW.callback === "function") {
                    try { posW.callback(nextPos); } catch (_) {}
                }
            }
            updatedFields.push("positive");
        }

        const nextNeg = hasNeg && typeof proposal?.negative === "string" ? proposal.negative.trim() : "";
        const shouldApplyNeg = clearIfMissing || (hasNeg && typeof proposal?.negative === "string" && nextNeg.length > 0);

        if (shouldApplyNeg) {
            lip._liveExecutedNegative = null;
            if (lip.regionalEngine) {
                lip.regionalEngine.globalNegative = nextNeg;
                if (lip.regionalEngine.negativeInputElement && lip.regionalEngine.activeBoxIndex === 0) {
                    lip.regionalEngine.negativeInputElement.value = nextNeg;
                }
            }
            if (negW) {
                if (typeof negW.setValue === "function") negW.setValue(nextNeg);
                else negW.value = nextNeg;
                if (negW.inputEl && negW.inputEl.value !== nextNeg) negW.inputEl.value = nextNeg;
                if (typeof negW.callback === "function") {
                    try { negW.callback(nextNeg); } catch (_) {}
                }
            }
            updatedFields.push("negative");
        }

        if (proposal?.regional && typeof proposal.regional === "object" && lip.regionalEngine?.boxes) {
            for (const [k, txt] of Object.entries(proposal.regional)) {
                const bid = parseInt(k, 10);
                const box = lip.regionalEngine.boxes.get(bid);
                const cleanReg = typeof txt === "string" ? (stripTriggers ? stripDuplicateLoraTriggersClient(txt, activeTrigs) : txt.trim()) : "";
                if (box && cleanReg) {
                    box.prompt = cleanReg;
                    updatedFields.push(`box ${bid}`);
                }
            }
        }

        if (updatedFields.length === 0 && !clearIfMissing) {
            return {
                ok: false,
                message: "No non-empty prompt fields to apply to Lip Service.",
                updatedFields,
            };
        }

        if (typeof lip.onEngineStateSync === "function") {
            try { lip.onEngineStateSync(); } catch (_) {}
        }
        if (typeof lip.flushPendingPromptSync === "function") {
            try { lip.flushPendingPromptSync(); } catch (_) {}
        }
        if (typeof lip.setDirtyCanvas === "function") {
            try { lip.setDirtyCanvas(true, true); } catch (_) {}
        }
        const _curApp = getApp();
            if (_curApp?.graph) _curApp.graph.setDirtyCanvas(true, true);
        return {
            ok: true,
            message: `Pushed prompt into Lip Service [#${lip.id}].`,
            updatedFields,
        };
    }

    function pushProposalToLipService(proposal, opts = {}) {
        if (!proposal || typeof proposal !== "object") return { ok: false, message: "No prompt proposal found." };
        const nodes = getApp()?.graph?._nodes || [];
        const lip = nodes.find(n => n && (n.type === "SSGLipService" || n.comfyClass === "SSGLipService" || n._ssgModuleId === "ssg_module_lip_service"));
        if (!lip) return { ok: false, message: "No SSG Lip Service node found on active canvas." };
        return syncLipServicePromptFace(lip, proposal, opts);
    }

    // ==========================================================================
    // FULL-GRAPH COMMAND APPLICATOR & TWO-WAY VOICE HELPERS
    // ==========================================================================

    function setWidgetValueSafe(widget, value) {
        if (!widget) return false;
        if (typeof widget.setValue === "function") widget.setValue(value);
        else widget.value = value;
        if (typeof widget.callback === "function") {
            try { widget.callback(value); } catch (_) {}
        }
        return true;
    }

    function findNodesByClass(className, appInstance = getApp()) {
        return (appInstance?.graph?._nodes || []).filter(
            n => n && (n.type === className || n.comfyClass === className)
        );
    }

    function getOrderedMoneyShots(appInstance = getApp()) {
        const nodes = findNodesByClass("SSGMoneyShot", appInstance);
        return nodes.slice().sort((a, b) => (a.pos?.[0] || 0) - (b.pos?.[0] || 0));
    }

    function getPartnerSocketNode(node) {
        if (!node) return null;
        const targetSocket = node.properties?.target_socket ||
            node.widgets?.find(w => w.name === "target_socket")?.value;
        if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
            return null;
        }
        try { return getSocketNodeForChannel(targetSocket, node) || null; } catch (_) { return null; }
    }

    function isNodeBypassedSafe(node) {
        if (!node) return false;
        if (node.mode === 4) return true;
        try { if (isSocketHardBypassed(node)) return true; } catch (_) {}
        if (typeof node.isBypassed === "function") {
            try { if (node.isBypassed()) return true; } catch (_) {}
        }
        const bw = node.widgets?.find(w => w.name === "bypass");
        if (bw && Boolean(bw.value)) return true;
        return Boolean(node.properties?.bypass) || Boolean(node.properties?.bypassed);
    }

    function captureNodeBypassState(node) {
        const bw = node?.widgets?.find(w => w.name === "bypass");
        const socketNode = getPartnerSocketNode(node);
        return {
            bypassed: isNodeBypassedSafe(node),
            mode: node?.mode ?? 0,
            hasBypassWidget: Boolean(bw),
            widgetBypass: bw ? Boolean(bw.value) : undefined,
            propBypass: node?.properties ? node.properties.bypass : undefined,
            propBypassed: node?.properties ? node.properties.bypassed : undefined,
            socketNode,
            socketMode: socketNode ? (socketNode.mode ?? 0) : undefined,
            socketPropBypass: socketNode?.properties ? socketNode.properties.bypass : undefined
        };
    }

    function restoreNodeBypassState(node, prev, appInstance = getApp()) {
        if (!node || !prev) return false;
        const wasBypassed = Boolean(prev.bypassed);
        if (typeof node.setBypassed === "function") {
            try { node.setBypassed(wasBypassed); } catch (_) {}
        }
        const bw = node.widgets?.find(w => w.name === "bypass");
        if (bw && prev.hasBypassWidget) setWidgetValueSafe(bw, Boolean(prev.widgetBypass));
        node.properties = node.properties || {};
        if (prev.propBypass === undefined) delete node.properties.bypass;
        else node.properties.bypass = prev.propBypass;
        if (prev.propBypassed === undefined) delete node.properties.bypassed;
        else node.properties.bypassed = prev.propBypassed;
        node.mode = prev.mode ?? 0;

        const socketNode = prev.socketNode || getPartnerSocketNode(node);
        if (socketNode && prev.socketMode !== undefined) {
            socketNode.mode = prev.socketMode;
            socketNode.properties = socketNode.properties || {};
            if (prev.socketPropBypass === undefined) delete socketNode.properties.bypass;
            else socketNode.properties.bypass = prev.socketPropBypass;
            if (typeof socketNode.updateSocketBannerState === "function") {
                try { socketNode.updateSocketBannerState(); } catch (_) {}
            }
            try {
                applyHardBypassVisualState(socketNode, socketNode.mode === 4 || node.mode === 4 || Boolean(socketNode.properties?.bypass));
            } catch (_) {}
            socketNode.setDirtyCanvas?.(true, true);
        }
        try { applyHardBypassVisualState(node, isNodeBypassedSafe(node)); } catch (_) {}
        if (typeof window.SSG_updateHUDState === "function") {
            try { window.SSG_updateHUDState(appInstance || getApp()); } catch (_) {}
        }
        try {
            window.dispatchEvent(new CustomEvent("ssg:hard_bypass_changed", {
                detail: { node_id: node.id, mode: node.mode, bypassed: isNodeBypassedSafe(node) }
            }));
        } catch (_) {}
        node.setDirtyCanvas?.(true, true);
        return true;
    }

    function setNodeBypassSafe(node, shouldBypass) {
        if (!node) return false;
        const next = Boolean(shouldBypass);
        if (typeof node.setBypassed === "function") {
            try {
                node.setBypassed(next);
                if (!next) { try { clearHardBypassState(node); } catch (_) {} }
                return true;
            } catch (_) {}
        }
        const bw = node.widgets?.find(w => w.name === "bypass");
        if (bw) {
            setWidgetValueSafe(bw, next);
            node.properties = node.properties || {};
            node.properties.bypass = next;
            node.properties.bypassed = next;
            if (!next) { try { clearHardBypassState(node); } catch (_) {} }
            return true;
        }
        node.mode = next ? 4 : 0;
        if (!next) { try { clearHardBypassState(node); } catch (_) {} }
        return true;
    }

    function readNodeDeckConfig(node) {
        if (!node) return {};
        const cfgW = node.widgets?.find(w => w.name === "deck_config");
        try {
            return cfgW?.value ? (typeof cfgW.value === "string" ? JSON.parse(cfgW.value) : { ...cfgW.value }) : {};
        } catch (_) {
            return {};
        }
    }

    function updateNodeDeckConfig(node, mutatorFn) {
        if (!node) return false;
        const cfgW = node.widgets?.find(w => w.name === "deck_config");
        const cfg = readNodeDeckConfig(node);
        mutatorFn(cfg);
        if (cfgW) setWidgetValueSafe(cfgW, JSON.stringify(cfg));
        return true;
    }

    // ── Universal Diff-Only Snapshot & Restore Helper for Command Overrides ──

    function snapshotValuesEqual(a, b) {
        if (Object.is(a, b)) return true;
        if (typeof a === "boolean" || typeof b === "boolean") return Boolean(a) === Boolean(b);
        if (a && b && typeof a === "object" && typeof b === "object") {
            try { return JSON.stringify(a) === JSON.stringify(b); } catch (_) { return false; }
        }
        return false;
    }

    function cloneSnapshotValue(val) {
        if (val === null || val === undefined || typeof val !== "object") return val;
        try { return JSON.parse(JSON.stringify(val)); } catch (_) { return val; }
    }

    class CommandOverrideSnapshot {
        constructor(meta = {}) {
            this.id = meta.id || `snap_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
            this.intent = meta.intent || "command";
            this.entries = new Map();
            this.assistantPrev = new Map();
            this.restored = false;
            this.managedByBatch = false;
        }

        get size() { return this.entries.size + this.assistantPrev.size; }
        has(key) { return this.entries.has(key) || this.assistantPrev.has(key); }
        keys() {
            return [
                ...Array.from(this.assistantPrev.keys()).map(k => `assistant:${k}`),
                ...Array.from(this.entries.keys())
            ];
        }

        recordIfChanged(key, currentVal, desiredVal, applyRestore, label = key) {
            if (snapshotValuesEqual(currentVal, desiredVal)) return false;
            if (this.entries.has(key)) {
                const existing = this.entries.get(key);
                if (snapshotValuesEqual(existing.baselineCompare, desiredVal)) this.entries.delete(key);
                return true;
            }
            this.entries.set(key, {
                key, label,
                prev: cloneSnapshotValue(currentVal),
                baselineCompare: cloneSnapshotValue(currentVal),
                applyRestore
            });
            return true;
        }

        recordComplexIfChanged(key, currentComparable, desiredComparable, prevPayload, applyRestore, label = key) {
            if (snapshotValuesEqual(currentComparable, desiredComparable)) return false;
            if (this.entries.has(key)) {
                const existing = this.entries.get(key);
                if (snapshotValuesEqual(existing.baselineCompare, desiredComparable)) this.entries.delete(key);
                return true;
            }
            this.entries.set(key, {
                key, label,
                prev: prevPayload,
                baselineCompare: cloneSnapshotValue(currentComparable),
                applyRestore
            });
            return true;
        }

        recordAssistantConfigDiff(key, currentVal, desiredVal, seededPrev = undefined) {
            const hasSeed = seededPrev !== undefined;
            const effectiveCurrent = hasSeed ? seededPrev : currentVal;
            if (!hasSeed && snapshotValuesEqual(currentVal, desiredVal)) return false;
            if (this.assistantPrev.has(key)) {
                if (snapshotValuesEqual(this.assistantPrev.get(key), desiredVal)) this.assistantPrev.delete(key);
                return true;
            }
            if (!snapshotValuesEqual(effectiveCurrent, desiredVal)) {
                this.assistantPrev.set(key, cloneSnapshotValue(effectiveCurrent));
                return true;
            }
            return false;
        }

        async restore(appInstance = getApp()) {
            if (this.restored) return { restoredKeys: [] };
            this.restored = true;
            const assistantRestoreMap = {};
            for (const [k, v] of this.assistantPrev.entries()) assistantRestoreMap[k] = v;
            const entryList = Array.from(this.entries.values());
            this.assistantPrev.clear();
            this.entries.clear();

            const restoredKeys = [];
            for (const entry of entryList) {
                try {
                    await entry.applyRestore(entry.prev);
                    restoredKeys.push(entry.label || entry.key);
                } catch (_) {}
            }
            const assistantKeys = Object.keys(assistantRestoreMap);
            if (assistantKeys.length > 0) {
                try {
                    await postBackendConfig(assistantRestoreMap);
                    restoredKeys.push(...assistantKeys.map(k => `assistant.${k}`));
                } catch (_) {}
                try {
                    await fetch("/ssg/assistant/snapshot/restore", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ snapshot_id: this.id, clear_only: true })
                    });
                } catch (_) {}
            }
            if (appInstance?.graph) appInstance.graph.setDirtyCanvas(true, true);
            return { restoredKeys };
        }
    }

    let _activeCommandSnapshot = null;

    function acquireCommandSnapshot(plan = {}) {
        if (_activeCommandSnapshot && !_activeCommandSnapshot.restored && !_activeCommandSnapshot.managedByBatch) {
            if (plan?.intent) _activeCommandSnapshot.intent = plan.intent;
            return _activeCommandSnapshot;
        }
        return new CommandOverrideSnapshot({
            id: plan?.snapshot_id || plan?.command_id || undefined,
            intent: plan?.intent || "command"
        });
    }

    async function restoreActiveCommandSnapshot(targetSnapshot = null, appInstance = getApp(), _reason = "completed") {
        const snap = targetSnapshot || _activeCommandSnapshot;
        if (!snap || snap.restored) return { restoredKeys: [] };
        if (_activeCommandSnapshot === snap) _activeCommandSnapshot = null;
        return await snap.restore(appInstance);
    }

    function applyDiffNodeBypass(snapshot, node, desiredBypass, appInstance = getApp()) {
        if (!node) return false;
        const target = Boolean(desiredBypass);
        const curBypass = isNodeBypassedSafe(node);
        const key = `bypass:${node.type || node.comfyClass || "node"}:${node.id ?? node.title ?? "0"}`;
        const prevState = curBypass !== target ? captureNodeBypassState(node) : null;
        const changed = snapshot
            ? snapshot.recordComplexIfChanged(
                key,
                curBypass,
                target,
                prevState,
                (prev) => restoreNodeBypassState(node, prev, appInstance),
                `${node.type || node.comfyClass}#${node.id}.bypass`
            )
            : (curBypass !== target);
        if (!changed) return false;
        setNodeBypassSafe(node, target);
        return true;
    }

    function applyDiffNodeMode(snapshot, node, desiredMode, appInstance = getApp()) {
        if (!node) return false;
        const curMode = node.mode ?? 0;
        const key = `mode:${node.type || node.comfyClass || "node"}:${node.id ?? "0"}`;
        const changed = snapshot
            ? snapshot.recordIfChanged(
                key,
                curMode,
                desiredMode,
                (prevMode) => {
                    node.mode = prevMode;
                    try { applyHardBypassVisualState(node, isNodeBypassedSafe(node)); } catch (_) {}
                    if (typeof window.SSG_updateHUDState === "function") {
                        try { window.SSG_updateHUDState(appInstance || getApp()); } catch (_) {}
                    }
                    node.setDirtyCanvas?.(true, true);
                },
                `${node.type || node.comfyClass}#${node.id}.mode`
            )
            : (curMode !== desiredMode);
        if (!changed) return false;
        node.mode = desiredMode;
        return true;
    }

    function applyDiffWidgetValue(snapshot, node, widgetName, desiredVal) {
        if (!node || !widgetName) return false;
        const w = node.widgets?.find(item => item.name === widgetName);
        if (!w) return false;
        const curVal = w.value;
        const key = `widget:${node.type || node.comfyClass || "node"}:${node.id ?? "0"}:${widgetName}`;
        const changed = snapshot
            ? snapshot.recordIfChanged(
                key,
                curVal,
                desiredVal,
                (prevVal) => setWidgetValueSafe(w, prevVal),
                `${node.type || node.comfyClass}#${node.id}.${widgetName}`
            )
            : !snapshotValuesEqual(curVal, desiredVal);
        if (!changed) return false;
        setWidgetValueSafe(w, desiredVal);
        return true;
    }

    function applyDiffDeckConfigKey(snapshot, node, propKey, desiredVal) {
        if (!node || !propKey) return false;
        const cfg = readNodeDeckConfig(node);
        const existed = Object.prototype.hasOwnProperty.call(cfg, propKey);
        const curVal = cfg[propKey];
        const key = `deck:${node.type || node.comfyClass || "node"}:${node.id ?? "0"}:${propKey}`;
        const changed = snapshot
            ? snapshot.recordComplexIfChanged(
                key,
                curVal,
                desiredVal,
                { existed, value: cloneSnapshotValue(curVal) },
                (prevInfo) => {
                    updateNodeDeckConfig(node, (nextCfg) => {
                        if (prevInfo?.existed) nextCfg[propKey] = prevInfo.value;
                        else delete nextCfg[propKey];
                    });
                },
                `${node.type || node.comfyClass}#${node.id}.deck.${propKey}`
            )
            : !snapshotValuesEqual(curVal, desiredVal);
        if (!changed) return false;
        updateNodeDeckConfig(node, (nextCfg) => { nextCfg[propKey] = desiredVal; });
        return true;
    }

    async function applyDiffAssistantConfig(snapshot, desiredConfig, preBackendDiff = null) {
        if (!desiredConfig || typeof desiredConfig !== "object") return false;
        const toPost = {};
        let anyChanged = false;
        for (const [k, desiredVal] of Object.entries(desiredConfig)) {
            const hasSeed = Boolean(preBackendDiff && Object.prototype.hasOwnProperty.call(preBackendDiff, k));
            const curVal = getState().config ? getState().config[k] : undefined;
            const recorded = snapshot
                ? snapshot.recordAssistantConfigDiff(k, curVal, desiredVal, hasSeed ? preBackendDiff[k] : undefined)
                : (hasSeed || !snapshotValuesEqual(curVal, desiredVal));
            if (recorded) anyChanged = true;
            if (!snapshotValuesEqual(curVal, desiredVal)) toPost[k] = desiredVal;
        }
        if (Object.keys(toPost).length > 0) await postBackendConfig(toPost);
        return anyChanged;
    }


    function collectCanvasGraphContext(appInstance = getApp()) {
        const nodes = appInstance?.graph?._nodes || [];
        const lip = nodes.find(n => n && (n.type === "SSGLipService" || n.comfyClass === "SSGLipService"));
        const loraRoster = [];
        for (const tb of findNodesByClass("SSGLoraToolbox", appInstance)) {
            const cfgW = tb.widgets?.find(w => w.name === "deck_config");
            try {
                const parsed = cfgW?.value ? (typeof cfgW.value === "string" ? JSON.parse(cfgW.value) : cfgW.value) : {};
                const stackGroups = [
                    ["global", parsed?.stack],
                    ["regional", parsed?.regional_stack],
                    ["detailer", parsed?.detailer_stack],
                    ["global", tb.state?.stack],
                    ["regional", tb.state?.regional_stack],
                    ["detailer", tb.state?.detailer_stack]
                ];
                for (const [stackLabel, arr] of stackGroups) {
                    if (!Array.isArray(arr)) continue;
                    for (const item of arr) {
                        if (item && typeof item === "object") {
                            loraRoster.push({
                                name: item.name || item.file || item.lora_name || "",
                                file: item.file || item.name || "",
                                stack: stackLabel,
                                enabled: item.enabled !== false,
                                weight: item.strength_model ?? item.weight ?? 1.0,
                                strength_model: item.strength_model ?? item.weight ?? 1.0,
                                strength_clip: item.strength_clip ?? item.strength_model ?? item.weight ?? 1.0,
                                target_box: item.target_box ?? 0,
                                classification: item.classification || "",
                                arch: item.arch || item.base_model || "",
                                primary_anchor: item.primary_anchor || "",
                                selected_triggers: item.selected_triggers || item.author_triggers || []
                            });
                        }
                    }
                }
            } catch (_) {}
        }
        const busChannels = getActiveCanvasState(appInstance)?.bus?.channels || window.SSG_BUS?.channels || {};
        const omnibusLanes = {};
        const omnibusModels = {};
        const omnibuses = findNodesByClass("SSGModelOmnibus", appInstance).sort((a, b) => (a.pos?.[1] || 0) - (b.pos?.[1] || 0));
        omnibuses.forEach((ob, idx) => {
            const rawLane = ob.properties?.bus_lane ?? ob.widgets?.find(w => w.name === "bus_lane")?.value;
            const laneKey = String(rawLane || (idx + 1));
            const busModel = busChannels[laneKey]?.model || busChannels[Number(laneKey)]?.model || busChannels[idx + 1]?.model || {};
            const modelWidgetVal = ob.widgets?.find(w => w.name === "model_name" || w.name === "ckpt_name")?.value || "";
            const rawFam = busModel.family_key || ob.properties?.detected_family || ob.properties?.family_key || ob.state?.family_key || "";
            const modelHint = busModel.model_name || modelWidgetVal || ob.title || "";
            omnibusLanes[laneKey] = resolveAssistantFamilyKey(rawFam, modelHint, lip?.activeDialect || "");
            omnibusModels[laneKey] = String(busModel.model_name || modelWidgetVal || "");
        });
        const activeLane = getState().bus_snapshot?.lane || lip?.lane || 1;
        const busLaneModel = busChannels[activeLane]?.model || busChannels[String(activeLane)]?.model || {};
        const lipDialect = typeof lip?.resolveDialectKey === "function" ? lip.resolveDialectKey() : (lip?.activeDialect || "AUTO");
        let loaderModelHint = omnibusModels[String(activeLane)] || busLaneModel.model_name || "";
        if (!loaderModelHint) {
            const loaderNode = nodes.find(n => n && n.widgets?.some(w => ["ckpt_name", "unet_name", "model_name"].includes(w.name) && w.value && w.value !== "None"));
            const lw = loaderNode?.widgets?.find(w => ["ckpt_name", "unet_name", "model_name"].includes(w.name) && w.value && w.value !== "None");
            if (lw) loaderModelHint = String(lw.value || "");
        }
        const activeFamily = resolveAssistantFamilyKey(
            busLaneModel.family_key || lip?.upstreamFamily || omnibusLanes[String(activeLane)] || getState().bus_snapshot?.family_key || "",
            loaderModelHint,
            lipDialect
        );
        const hmb = findNodesByClass("SSGHoldMyBeer", appInstance)[0] || nodes.find(n => n && (n.type === "KSampler" || n.comfyClass === "KSampler"));
        const readW = (node, names) => {
            for (const nm of names) {
                const w = node?.widgets?.find(x => x.name === nm);
                if (w && w.value !== undefined) return w.value;
            }
            return undefined;
        };
        const hmbCfg = hmb ? readNodeDeckConfig(hmb) : {};
        const seedVal = readW(hmb, ["seed", "noise_seed"]) ?? hmbCfg.seed;
        const samplingInfo = {
            seed: seedVal !== undefined ? Number(seedVal) : null,
            steps: readW(hmb, ["steps"]) ?? hmbCfg.steps ?? null,
            cfg: readW(hmb, ["cfg"]) ?? hmbCfg.cfg ?? null,
            sampler_name: readW(hmb, ["sampler_name", "sampler"]) ?? hmbCfg.sampler_name ?? hmbCfg.sampler ?? "",
            scheduler: readW(hmb, ["scheduler"]) ?? hmbCfg.scheduler ?? "",
            denoise: readW(hmb, ["denoise"]) ?? hmbCfg.denoise ?? null,
            width: readW(hmb, ["width"]) ?? hmbCfg.width ?? null,
            height: readW(hmb, ["height"]) ?? hmbCfg.height ?? null
        };
        const posW = lip?.widgets?.find(w => w.name === "positive_prompt");
        const negW = lip?.widgets?.find(w => w.name === "negative_prompt");
        const moneyShots = getOrderedMoneyShots(appInstance).map((ms, idx) => {
            const cfgW = ms.widgets?.find(w => w.name === "deck_config");
            let parsed = {};
            try { parsed = cfgW?.value ? (typeof cfgW.value === "string" ? JSON.parse(cfgW.value) : cfgW.value) : {}; } catch (_) {}
            return {
                index: idx + 1,
                label: String.fromCharCode(65 + idx),
                id: ms.id,
                bypassed: ms.mode === 4 || Boolean(ms.properties?.bypassed),
                save_mode: parsed.save_mode || "disk"
            };
        });
        return {
            generator_armed: detectCanvasLipGeneratorArmed(appInstance),
            active_dialect: lipDialect || "AUTO",
            active_family: activeFamily,
            model_name: loaderModelHint,
            positive_prompt: String(posW?.value || lip?.regionalEngine?.globalPrompt || ""),
            negative_prompt: String(negW?.value || lip?.regionalEngine?.globalNegative || ""),
            lora_roster: loraRoster,
            omnibus_lanes: omnibusLanes,
            omnibus_models: omnibusModels,
            money_shots: moneyShots,
            sampling: samplingInfo,
            seed: samplingInfo.seed
        };
    }

    async function loadRefSheetIntoCopycat(folderName, options = {}) {
        const payload = {
            folder: folderName,
            slot_start: options.slotStart ?? 1,
            family_key: options.familyKey || getState().bus_snapshot?.family_key || "",
            lane: options.lane ?? getState().bus_snapshot?.lane ?? 1,
            require_ready: Boolean(options.requireReady)
        };
        const res = await fetch("/ssg/assistant/ref_sheets/load_copycat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!data.ok || data.skipped) return data;
        const copycat = findNodesByClass("SSGCopycat", getApp())[0];
        if (copycat) {
            setNodeBypassSafe(copycat, false);
            const bankKey = copycat.properties?.active_slot || "A";
            const bank = copycat.properties?.slots?.[bankKey];
            if (bank && bank.slots) {
                for (const item of (data.loaded || [])) {
                    const s = bank.slots[String(item.slot)];
                    if (s) {
                        s.enabled = true;
                        s.mode = item.mode || "Full Frame";
                        s.filename = item.filename;
                        s.loaded_file = item.filename;
                    }
                }
                if (typeof copycat.onEngineSync === "function") {
                    try { copycat.onEngineSync(); } catch (_) {}
                }
                if (typeof copycat.updateFaceGrid === "function") copycat.updateFaceGrid();
            }
            const _curApp = getApp();
            if (_curApp?.graph) _curApp.graph.setDirtyCanvas(true, true);
        }
        return data;
    }

    async function applyAssistantCommandPlan(plan, appInstance = getApp()) {
        if (!plan || !Array.isArray(plan.actions)) return { ok: false, applied: [] };
        const applied = [];
        const graph = appInstance?.graph;
        const lip = findNodesByClass("SSGLipService", appInstance)[0];
        const genArmed = detectCanvasLipGeneratorArmed(appInstance);

        const isExplicitUnlock = plan.intent === "smart_vault" && plan.sub_intent === "unlock";
        const snapshot = isExplicitUnlock ? null : acquireCommandSnapshot(plan);
        const preBackendDiff = (plan.assistant_config_diff && typeof plan.assistant_config_diff === "object")
            ? plan.assistant_config_diff
            : null;

        if (isExplicitUnlock && _activeCommandSnapshot && !_activeCommandSnapshot.managedByBatch) {
            _activeCommandSnapshot = null;
        }

        for (const act of plan.actions) {
            if (!act || !act.type) continue;
            switch (act.type) {
                case "set_module_bypass": {
                    const targets = findNodesByClass(act.target, appInstance);
                    targets.forEach(n => applyDiffNodeBypass(snapshot, n, Boolean(act.bypass), appInstance));
                    applied.push(`${act.target} -> ${act.bypass ? "BYPASS" : "ACTIVE"} (${targets.length})`);
                    break;
                }
                case "configure_mugshot": {
                    for (const m of findNodesByClass("SSGMugshot", appInstance)) {
                        if (act.auto_segment_mode) applyDiffDeckConfigKey(snapshot, m, "auto_segment_mode", act.auto_segment_mode);
                        if (act.route_target) applyDiffDeckConfigKey(snapshot, m, "assistant_route_target", act.route_target);
                    }
                    applied.push(`Mugshot (${act.route_target || "edit"})`);
                    break;
                }
                case "configure_copycat": {
                    for (const cc of findNodesByClass("SSGCopycat", appInstance)) {
                        applyDiffNodeBypass(snapshot, cc, Boolean(act.bypass), appInstance);
                        if (act.copycat_mode && cc.properties) {
                            cc.properties.copycat_mode = act.copycat_mode;
                        }
                        const bankKey = cc.properties?.active_slot || "A";
                        const slotKey = cc.properties?.slots?.[bankKey]?.slots?.["0"] ? "0" : "1";
                        const slotObj = cc.properties?.slots?.[bankKey]?.slots?.[slotKey];
                        if (slotObj && act.slot_mode && !act.preserve_slots) {
                            const prevEnabled = slotObj.enabled;
                            const prevMode = slotObj.mode;
                            const slotChanged = snapshot
                                ? snapshot.recordComplexIfChanged(
                                    `copycat:${cc.id}:${bankKey}:${slotKey}`,
                                    { enabled: Boolean(prevEnabled), mode: prevMode },
                                    { enabled: true, mode: act.slot_mode },
                                    { enabled: prevEnabled, mode: prevMode },
                                    (prev) => {
                                        slotObj.enabled = prev.enabled;
                                        slotObj.mode = prev.mode;
                                        if (typeof cc.updateFaceGrid === "function") cc.updateFaceGrid();
                                    },
                                    `SSGCopycat#${cc.id}.slot${slotKey}`
                                )
                                : (!prevEnabled || prevMode !== act.slot_mode);
                            if (slotChanged) {
                                slotObj.enabled = true;
                                slotObj.mode = act.slot_mode;
                                if (typeof cc.updateFaceGrid === "function") cc.updateFaceGrid();
                            }
                        }
                    }
                    applied.push(`Copycat (${act.slot_mode || "Face"})`);
                    break;
                }
                case "configure_puppeteer": {
                    for (const pup of findNodesByClass("SSGPuppeteer", appInstance)) {
                        applyDiffNodeBypass(snapshot, pup, false, appInstance);
                        applyDiffDeckConfigKey(snapshot, pup, "source", act.source || "mugshot");
                        applyDiffDeckConfigKey(snapshot, pup, "mode", act.mode || "pose");
                    }
                    applied.push("Puppeteer armed");
                    break;
                }
                case "configure_hold_my_beer": {
                    for (const hmb of findNodesByClass("SSGHoldMyBeer", appInstance)) {
                        if (act.mode) applyDiffDeckConfigKey(snapshot, hmb, "ingest_mode", act.mode);
                        if (act.inpaint_edit !== undefined) applyDiffDeckConfigKey(snapshot, hmb, "inpaint_edit", Boolean(act.inpaint_edit));
                    }
                    applied.push("Hold My Beer configured");
                    break;
                }
                case "set_smart_vault": {
                    const vaults = findNodesByClass("SSGSmartVault", appInstance);
                    for (const v of vaults) {
                        applyDiffWidgetValue(snapshot, v, "cache_switch", Boolean(act.cache_switch));
                        applyDiffWidgetValue(snapshot, v, "flush_switch", Boolean(act.flush_switch));
                    }
                    applied.push(`Smart Vault ${act.lock ? "LOCKED" : "UNLOCKED"} (${vaults.length})`);
                    break;
                }
                case "configure_spit_shine": {
                    for (const sp of findNodesByClass("SSGSpitShine", appInstance)) {
                        if (act.bypass !== undefined) applyDiffNodeBypass(snapshot, sp, Boolean(act.bypass), appInstance);
                        if (act.target_scale) {
                            applyDiffWidgetValue(snapshot, sp, "target_scale", act.target_scale);
                            applyDiffDeckConfigKey(snapshot, sp, "target_scale", act.target_scale);
                        }
                    }
                    applied.push(`Spit Shine -> ${act.target_scale || "ACTIVE"}`);
                    break;
                }
                case "configure_money_shot": {
                    const ms = getOrderedMoneyShots(appInstance)[Math.max(0, Number(act.checkpoint || 1) - 1)];
                    if (ms) {
                        if (act.enable !== undefined) applyDiffNodeMode(snapshot, ms, act.enable ? 0 : 4, appInstance);
                        if (act.preserve) applyDiffNodeMode(snapshot, ms, 4, appInstance);
                        if (act.save_mode) applyDiffDeckConfigKey(snapshot, ms, "save_mode", act.save_mode);
                        applied.push(`SSG Money Shot #${act.checkpoint || 1}`);
                    }
                    break;
                }
                case "configure_money_shots": {
                    const msList = getOrderedMoneyShots(appInstance);
                    if (act.target_strategy === "last_active_save_or_c") {
                        let targetIdx = -1;
                        msList.forEach((ms, i) => {
                            const parsed = readNodeDeckConfig(ms);
                            const isBypassed = isNodeBypassedSafe(ms);
                            if (!isBypassed && String(parsed.save_mode || "disk").toLowerCase() === "disk") {
                                targetIdx = i;
                            }
                        });
                        if (targetIdx < 0) {
                            const requested = Number(act.target_checkpoint || 3) - 1;
                            targetIdx = msList[requested] ? requested : Math.max(0, msList.length - 1);
                        }
                        const targetMs = msList[targetIdx];
                        if (targetMs) {
                            applyDiffNodeMode(snapshot, targetMs, 0, appInstance);
                            applyDiffDeckConfigKey(snapshot, targetMs, "save_mode", "disk");
                            applied.push(`SSG Money Shot ${String.fromCharCode(65 + targetIdx)} active (previews untouched)`);
                        }
                        break;
                    }
                    const activeSet = new Set((act.active_checkpoints || []).map(Number));
                    const mutedSet = new Set((act.muted_checkpoints || []).map(Number));
                    msList.forEach((ms, i) => {
                        if (activeSet.has(i + 1)) applyDiffNodeMode(snapshot, ms, 0, appInstance);
                        else if (mutedSet.has(i + 1) && !act.keep_previews_active) applyDiffNodeMode(snapshot, ms, 4, appInstance);
                    });
                    applied.push(`SSG Money Shots [${Array.from(activeSet).join(",")}]`);
                    break;
                }
                case "switch_router_lane": {
                    for (const r of findNodesByClass("SSGSmartRouter", appInstance)) {
                        applyDiffWidgetValue(snapshot, r, "router_switch", Boolean(act.router_switch));
                    }
                    applied.push(`Router -> Lane ${act.lane}`);
                    break;
                }
                default:
                    await applyAdvancedAssistantAction(act, { appInstance, lip, genArmed, applied, snapshot, preBackendDiff });
                    break;
            }
        }

        if (snapshot && !snapshot.restored) {
            if (snapshot.size > 0) {
                _activeCommandSnapshot = snapshot;
            } else if (_activeCommandSnapshot === snapshot) {
                _activeCommandSnapshot = null;
            }
        }

        if (graph) graph.setDirtyCanvas(true, true);
        return { ok: true, applied, snapshotKeys: snapshot ? snapshot.keys() : [] };
    }

    async function applyAdvancedAssistantAction(act, ctx) {
        const { appInstance, lip, genArmed, applied } = ctx;
        switch (act.type) {
            case "set_lip_prompt": {
                if (genArmed && !act.force_overwrite) {
                    applied.push("Prompt rewrite blocked (Generator ARMED)");
                    return;
                }
                const clearIfMissing = Boolean(act.clear === true || act.clearIfMissing === true);
                const proposal = {};
                if (clearIfMissing) {
                    if (typeof act.positive === "string") proposal.positive = act.positive;
                    if (typeof act.negative === "string") proposal.negative = act.negative;
                } else {
                    if (typeof act.positive === "string" && act.positive.trim().length > 0) {
                        proposal.positive = act.positive;
                    }
                    if (typeof act.negative === "string" && act.negative.trim().length > 0) {
                        proposal.negative = act.negative;
                    }
                }
                if (act.regional && typeof act.regional === "object" && !Array.isArray(act.regional)) {
                    const reg = {};
                    for (const [k, v] of Object.entries(act.regional)) {
                        if (clearIfMissing) {
                            if (typeof v === "string") reg[k] = v;
                        } else if (typeof v === "string" && v.trim().length > 0) {
                            reg[k] = v;
                        }
                    }
                    if (Object.keys(reg).length > 0) {
                        proposal.regional = reg;
                    }
                }
                if (!clearIfMissing && Object.keys(proposal).length === 0) {
                    applied.push("Lip Service prompt unchanged (no non-empty fields provided)");
                    return;
                }
                const res = pushProposalToLipService(proposal, clearIfMissing ? { clearIfMissing: true } : {});
                if (res && res.ok && (clearIfMissing || (Array.isArray(res.updatedFields) && res.updatedFields.length > 0))) {
                    applied.push("Lip Service prompt updated");
                } else {
                    applied.push(res?.message || "Lip Service prompt unchanged (no fields updated)");
                }
                return;
            }
            case "set_model": {
                const targetName = String(act.model_name || "").trim();
                if (!targetName) return;
                const laneIdx = Math.max(0, Number(act.lane || 1) - 1);
                const omnibuses = findNodesByClass("SSGModelOmnibus", appInstance).sort((a, b) => (a.pos?.[1] || 0) - (b.pos?.[1] || 0));
                const targetNode = omnibuses[laneIdx] || omnibuses[0] || (appInstance?.graph?._nodes || []).find(
                    n => n && n.widgets?.some(w => ["model_name", "ckpt_name", "unet_name"].includes(w.name))
                );
                if (!targetNode) {
                    applied.push("No SSG Model Omnibus or checkpoint loader found");
                    return;
                }
                const mw = targetNode.widgets?.find(w => ["model_name", "ckpt_name", "unet_name"].includes(w.name));
                if (mw) {
                    const choices = Array.isArray(mw.options?.values) ? mw.options.values : [];
                    const lowT = targetName.toLowerCase().replace(/\\/g, "/");
                    const baseT = lowT.split("/").pop();
                    const matched = choices.find(v => String(v).toLowerCase().replace(/\\/g, "/") === lowT)
                        || choices.find(v => String(v).toLowerCase().replace(/\\/g, "/").endsWith("/" + lowT) || String(v).toLowerCase().replace(/\\/g, "/").endsWith(baseT))
                        || choices.find(v => String(v).toLowerCase().includes(baseT))
                        || targetName;
                    setWidgetValueSafe(mw, matched);
                    applied.push(`Model -> ${matched}`);
                }
                return;
            }
            case "manage_lora": {
                const tbs = findNodesByClass("SSGLoraToolbox", appInstance);
                if (!tbs.length) {
                    applied.push("No SSG LoRA Toolbox found on canvas");
                    return;
                }
                const tb = tbs[0];
                const actKind = String(act.action || "add").toLowerCase();
                const lName = String(act.name || act.raw_name || "").trim();
                const lLow = lName.toLowerCase();
                const wt = Number.isFinite(Number(act.weight)) ? Number(act.weight) : 1.0;
                const stackKey = String(act.stack || "global").toLowerCase() === "regional" ? "regional_stack" : "stack";
                updateNodeDeckConfig(tb, (cfg) => {
                    const stack = Array.isArray(cfg[stackKey]) ? [...cfg[stackKey]] : [];
                    const findIdx = () => stack.findIndex(item => {
                        const n = String(item?.name || item?.file || item?.lora_name || "").toLowerCase();
                        return lLow && (n === lLow || n.includes(lLow) || lLow.includes(n));
                    });
                    if (actKind === "add" && lName) {
                        const existing = findIdx();
                        if (existing >= 0) {
                            stack[existing].enabled = true;
                            stack[existing].strength_model = wt;
                            stack[existing].strength_clip = wt;
                            if (act.classification) stack[existing].classification = act.classification;
                            if (act.target_box !== undefined) stack[existing].target_box = Number(act.target_box) || 0;
                        } else {
                            stack.push({
                                name: lName, file: lName, enabled: true,
                                strength_model: wt, strength_clip: wt,
                                classification: act.classification || (stackKey === "regional_stack" ? "Subject/Character" : undefined),
                                selected_triggers: Array.isArray(act.triggers) ? act.triggers : [],
                                target_box: act.target_box !== undefined ? (Number(act.target_box) || 0) : (act.slot || 0)
                            });
                        }
                    } else if (actKind === "remove") {
                        const idx = findIdx();
                        if (idx >= 0) stack.splice(idx, 1);
                        else if (act.slot && act.slot >= 1 && act.slot <= stack.length) stack.splice(act.slot - 1, 1);
                    } else if (actKind === "set_weight") {
                        const idx = findIdx() >= 0 ? findIdx() : (act.slot ? act.slot - 1 : -1);
                        if (idx >= 0 && idx < stack.length) {
                            stack[idx].strength_model = wt;
                            stack[idx].strength_clip = wt;
                        }
                    } else if (actKind === "toggle") {
                        const idx = findIdx() >= 0 ? findIdx() : (act.slot ? act.slot - 1 : -1);
                        if (idx >= 0 && idx < stack.length) {
                            stack[idx].enabled = (typeof act.enabled === "boolean") ? act.enabled : (stack[idx].enabled === false);
                        }
                    } else if (actKind === "mute") {
                        let idx = findIdx() >= 0 ? findIdx() : (act.slot ? act.slot - 1 : -1);
                        if (idx < 0) idx = stack.findIndex(item => item && item.enabled !== false);
                        if (idx >= 0 && idx < stack.length) stack[idx].enabled = false;
                    } else if (actKind === "unmute") {
                        const idx = findIdx() >= 0 ? findIdx() : (act.slot ? act.slot - 1 : -1);
                        if (idx >= 0 && idx < stack.length) stack[idx].enabled = true;
                    }
                    cfg[stackKey] = stack;
                });
                applied.push(`LoRA ${actKind}: ${lName || ("slot #" + act.slot)}`);
                return;
            }
            case "configure_generator": {
                const lipNode = lip || findNodesByClass("SSGLipService", appInstance)[0];
                if (!lipNode) {
                    applied.push("No Lip Service node found on canvas");
                    return;
                }
                const changes = [];
                if (act.armed === false) {
                    if (typeof lipNode.generatorEngine?.disarm === "function") lipNode.generatorEngine.disarm(lipNode);
                    else if (lipNode.generatorEngine) lipNode.generatorEngine.isArmed = false;
                    lipNode.chipEngine?.setGeneratorArmed?.(false);
                    changes.push("disarmed");
                } else {
                    if (typeof act.rating === "string" && act.rating.trim()) {
                        lipNode.contentRating = act.rating.trim();
                        lipNode.chipEngine?.setContentRating?.(act.rating.trim());
                        changes.push(`rating=${act.rating.trim()}`);
                    }
                    if (Array.isArray(act.themes) && act.themes.length > 0 && lipNode.chipEngine?.activeThemeFilters) {
                        lipNode.chipEngine.activeThemeFilters.clear();
                        for (const tid of act.themes) {
                            const cleanId = String(tid || "").trim().toLowerCase();
                            if (cleanId) lipNode.chipEngine.activeThemeFilters.add(cleanId);
                        }
                        lipNode.chipEngine.themeSelectionMode = "CUSTOM";
                        changes.push(`themes=${act.themes.join(",")}`);
                    }
                    if (act.armed === true) {
                        if (typeof lipNode.generatorEngine?.arm === "function") lipNode.generatorEngine.arm();
                        else if (lipNode.generatorEngine) lipNode.generatorEngine.isArmed = true;
                        lipNode.chipEngine?.setGeneratorArmed?.(true);
                        changes.push("armed");
                    }
                    if (typeof act.base_medium === "string" && act.base_medium.trim()) {
                        lipNode.chipEngine?.setMediumSelection?.(act.base_medium.trim(), true);
                        changes.push(`medium=${act.base_medium.trim()}`);
                    }
                }
                if (typeof lipNode.onEngineStateSync === "function") {
                    try { lipNode.onEngineStateSync(); } catch (_) {}
                }
                applied.push(`Generator (${changes.join(", ") || "updated"})`);
                return;
            }
            case "convert_lip_dialect": {
                if (!lip) return;
                if (genArmed && !act.force_overwrite) {
                    applied.push("Dialect rewrite skipped (Generator ARMED)");
                    return;
                }
                lip.activeDialect = act.dialect === "booru" ? "BOORU" : (act.dialect === "prose" ? "NATURAL" : "AUTO");
                if (typeof lip.onEngineStateSync === "function") {
                    try { lip.onEngineStateSync(); } catch (_) {}
                }
                applied.push(`Lip dialect -> ${lip.activeDialect}`);
                return;
            }
            case "assign_regional_loras": {
                const tbs = findNodesByClass("SSGLoraToolbox", appInstance);
                const assignments = act.assignments || [];
                for (const tb of tbs) {
                    updateNodeDeckConfig(tb, (cfg) => {
                        const baseStack = Array.isArray(cfg.stack) ? cfg.stack : [];
                        const regStack = Array.isArray(cfg.regional_stack) ? [...cfg.regional_stack] : [];
                        for (const asg of assignments) {
                            const idx = asg.lora_index ? Number(asg.lora_index) - 1 : -1;
                            let item = (idx >= 0 && idx < baseStack.length) ? baseStack[idx] : null;
                            if (!item && asg.lora_name) {
                                item = baseStack.find(x => String(x?.name || x?.file || "").toLowerCase().includes(asg.lora_name.toLowerCase()));
                            }
                            if (item) {
                                item.enabled = true;
                                item.target_box = asg.box_id;
                                const clone = { ...item, target_box: asg.box_id, enabled: true };
                                const existingIdx = regStack.findIndex(r => Number(r?.target_box) === Number(asg.box_id));
                                if (existingIdx >= 0) regStack[existingIdx] = clone;
                                else regStack.push(clone);
                            }
                        }
                        cfg.regional_stack = regStack;
                    });
                }
                applied.push(`Assigned ${assignments.length} regional LoRA slot(s)`);
                return;
            }
            case "configure_lip_regional_cast": {
                if (!lip) return;
                const boxes = Array.isArray(act.boxes) ? act.boxes : [];
                if (lip.regionalEngine?.boxes) {
                    lip.regionalEngine.boxes.clear();
                    for (const b of boxes) {
                        lip.regionalEngine.boxes.set(Number(b.id), {
                            id: Number(b.id), anchor_xy: b.anchor_xy || [0.5, 0.44], coords: b.coords || [0.15, 0.1, 0.85, 0.94],
                            feather: 24, inverted: false, depth: b.depth_plane || "FG", plane: b.depth_plane || "FG",
                            z_index: b.z_index || Number(b.id), position: "AUTO", slot_style: "match_scene",
                            actor: "auto", prompt: "", user_prompt: "", compiled_prompt: ""
                        });
                    }
                    lip.regionalEngine.renderCanvas?.();
                }
                if (lip.chipEngine?.state) lip.chipEngine.state.cast_size = act.cast_size || String(act.cast_count || 2);
                if (lip.generatorEngine?.state) lip.generatorEngine.state.cast_size = act.cast_size || String(act.cast_count || 2);
                updateNodeDeckConfig(lip, (cfg) => { cfg.cast_size = act.cast_size || String(act.cast_count || 2); });
                if (typeof lip.onEngineStateSync === "function") {
                    try { lip.onEngineStateSync(); } catch (_) {}
                }
                applied.push(`Lip Service ${act.cast_count}-cast regional pins placed`);
                return;
            }
            default:
                await applyBatchAndQueueAction(act, ctx);
                return;
        }
    }

    async function reconcileQueueBounceBack(reason = "queue_not_enqueued") {
        const cfg = getState().config || {};
        const autoOn = cfg.auto_swap_on_queue !== false;
        const hasDesign = Boolean(String(cfg.design_model || "").trim());
        if (!autoOn || !hasDesign) return false;
        try {
            const res = await fetch("/ssg/assistant/idle", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ reason, check_queue: true })
            });
            if (res.ok) {
                const d = await res.json();
                if (d?.state && typeof d.state === "object") {
                    const prevState = getState();
                    setState({
                        ...prevState,
                        ...d.state,
                        config: { ...getDefaultState(), ...(d.state.config || {}) },
                        terminal: Array.isArray(d.state.terminal) ? d.state.terminal : prevState.terminal
                    });
                    renderAllAssistantNodes();
                }
                return Boolean(d?.recovered);
            }
        } catch (_) {}
        return false;
    }

    function waitForNextComfyExecution() {
        let cancelFn = () => {};
        const promise = new Promise((resolve) => {
            if (!api || typeof api.addEventListener !== "function") {
                resolve({ status: "no_api" });
                return;
            }
            let started = false;
            let done = false;
            const finish = (outcome) => {
                if (done) return;
                done = true;
                try {
                    api.removeEventListener("execution_start", onStart);
                    api.removeEventListener("execution_success", onSuccess);
                    api.removeEventListener("execution_error", onError);
                    api.removeEventListener("execution_interrupted", onInterrupted);
                    api.removeEventListener("status", onStatus);
                } catch (_) {}
                resolve(outcome);
            };
            cancelFn = () => finish({ status: "cancelled" });
            const onStart = () => { started = true; };
            const onSuccess = (ev) => finish({ status: "success", detail: ev?.detail });
            const onError = (ev) => finish({ status: "error", detail: ev?.detail });
            const onInterrupted = (ev) => finish({ status: "interrupted", detail: ev?.detail });
            const onStatus = (ev) => {
                const rem = ev?.detail?.exec_info?.queue_remaining;
                if (started && typeof rem === "number" && rem === 0) {
                    finish({ status: "idle" });
                }
            };
            api.addEventListener("execution_start", onStart);
            api.addEventListener("execution_success", onSuccess);
            api.addEventListener("execution_error", onError);
            api.addEventListener("execution_interrupted", onInterrupted);
            api.addEventListener("status", onStatus);
        });
        promise.cancel = cancelFn;
        return promise;
    }

    let _activeRefSheetRunId = 0;

    async function applyBatchAndQueueAction(act, ctx) {
        const { appInstance, genArmed, applied, snapshot, preBackendDiff } = ctx;
        switch (act.type) {
            case "run_ab_battle": {
                const routers = findNodesByClass("SSGSmartRouter", appInstance);
                if (snapshot) snapshot.managedByBatch = true;
                for (const hmb of findNodesByClass("SSGHoldMyBeer", appInstance)) {
                    applyDiffWidgetValue(snapshot, hmb, "seed", Number(act.seed));
                }
                if (act.prompt_override && !act.prompt_blocked_by_generator && !genArmed) {
                    pushProposalToLipService({ positive: act.prompt_override });
                }
                const lanes = Array.isArray(act.lanes) && act.lanes.length ? act.lanes : [1, 2];
                const runBattle = async () => {
                    try {
                        for (const laneNum of lanes) {
                            const isB = Number(laneNum) === 2;
                            routers.forEach(r => applyDiffWidgetValue(snapshot, r, "router_switch", isB));
                            if (typeof appInstance?.queuePrompt !== "function") break;
                            const waitRun = waitForNextComfyExecution();
                            let qRes = null;
                            try { qRes = await appInstance.queuePrompt(0, 1); } catch (_) { qRes = false; }
                            if (qRes === false) { waitRun.cancel?.(); break; }
                            const outcome = await waitRun;
                            if (outcome?.status === "interrupted") break;
                        }
                    } finally {
                        await restoreActiveCommandSnapshot(snapshot, appInstance, "ab_battle_complete");
                    }
                };
                runBattle();
                applied.push(`A/B Battle queued across Lanes 1 & 2 (seed ${act.seed})`);
                return;
            }
            case "queue_ref_sheet_batch": {
                if (act.prompt_blocked_by_generator || (genArmed && !act.force_overwrite)) {
                    await restoreActiveCommandSnapshot(snapshot, appInstance, "ref_sheet_blocked");
                    applied.push("Ref sheet prompt queue paused (Generator ARMED)");
                    return;
                }
                const runId = ++_activeRefSheetRunId;
                if (snapshot) snapshot.managedByBatch = true;
                const lipNode = ctx.lip || findNodesByClass("SSGLipService", appInstance)[0];
                const msList = getOrderedMoneyShots(appInstance);
                const angles = Array.isArray(act.angles) ? act.angles : [];
                const autoCopycat = Boolean(act.auto_copycat);
                const autoCopycatSkippedAtPlan = Boolean(act.auto_copycat_skipped);
                const refFamilyKey = String(act.family_key || getState().bus_snapshot?.family_key || "");
                const refLane = getState().bus_snapshot?.lane || 1;
                let targetMsList = msList
                    .filter(ms => !isNodeBypassedSafe(ms) && String(readNodeDeckConfig(ms).save_mode || "disk").toLowerCase() === "disk");
                if (targetMsList.length > 1) targetMsList = [targetMsList[targetMsList.length - 1]];
                if (targetMsList.length === 0 && msList.length > 0) {
                    const activeMs = msList.filter(m => !isNodeBypassedSafe(m));
                    targetMsList = [activeMs.length ? activeMs[activeMs.length - 1] : msList[msList.length - 1]];
                }

                // Immediately clear Lip Service boxes so no stale/mismatched prompt lingers before shot 1 loads
                if (lipNode) {
                    syncLipServicePromptFace(lipNode, { positive: "", negative: "" }, { clearIfMissing: true, stripTriggers: false });
                }

                const runSequential = async () => {
                    let completedShots = 0;
                    let autoCopycatActive = autoCopycat;
                    let autoCopycatWasSkipped = autoCopycatSkippedAtPlan;
                    try {
                        for (let idx = 0; idx < angles.length; idx++) {
                            if (runId !== _activeRefSheetRunId) break;
                            const ang = angles[idx] || {};
                            const shotNum = idx + 1;
                            const shotPos = typeof ang.prompt === "string" ? ang.prompt.trim() : "";
                            const shotNeg = typeof ang.negative === "string" ? ang.negative.trim() : "";
                            if (lipNode) {
                                syncLipServicePromptFace(
                                    lipNode,
                                    shotPos ? { positive: shotPos, negative: shotNeg } : { positive: "", negative: "" },
                                    { clearIfMissing: true, stripTriggers: false }
                                );
                            }
                            const targetSubfolder = String(ang.subfolder || act.folder_rel || "").replace(/^[/\\]+/, "");
                            const targetPrefix = String(ang.angle_id || ang.filename_prefix || `0${shotNum}_angle`).replace(/^[/\\]+/, "");
                            for (const ms of targetMsList) {
                                applyDiffDeckConfigKey(snapshot, ms, "save_mode", "disk");
                                applyDiffDeckConfigKey(snapshot, ms, "subfolder", targetSubfolder);
                                applyDiffDeckConfigKey(snapshot, ms, "filename_prefix", targetPrefix);
                            }
                            getState().banner = `REF SHEET ${shotNum}/${angles.length}: ${targetPrefix.toUpperCase()}`;
                            renderAllAssistantNodes();
                            if (typeof appInstance?.queuePrompt !== "function") break;
                            const waitRun = waitForNextComfyExecution();
                            let qRes = null;
                            try { qRes = await appInstance.queuePrompt(0, 1); } catch (_) { qRes = false; }
                            if (qRes === false) { waitRun.cancel?.(); break; }
                            const outcome = await waitRun;
                            if (outcome?.status === "interrupted" || runId !== _activeRefSheetRunId) break;
                            completedShots += 1;
                            if (autoCopycatActive && act.folder_name) {
                                try {
                                    const ccRes = await loadRefSheetIntoCopycat(act.folder_name, {
                                        requireReady: true,
                                        familyKey: refFamilyKey,
                                        lane: refLane
                                    });
                                    if (ccRes && ccRes.skipped) {
                                        autoCopycatActive = false;
                                        autoCopycatWasSkipped = true;
                                    }
                                } catch (_) {}
                            }
                            if (lipNode && idx + 1 < angles.length) {
                                syncLipServicePromptFace(lipNode, { positive: "", negative: "" }, { clearIfMissing: true, stripTriggers: false });
                            }
                        }
                    } finally {
                        await restoreActiveCommandSnapshot(snapshot, appInstance, "ref_sheet_complete");
                        const ccSuffix = autoCopycatActive
                            ? " · COPYCAT LOADED"
                            : (autoCopycatWasSkipped ? " · COPYCAT SKIPPED (WEIGHTS MISSING)" : "");
                        getState().banner = `REF SHEET DONE (${completedShots}/${angles.length})${ccSuffix}`;
                        if (autoCopycatActive && completedShots >= angles.length) {
                            let charLoraName = "";
                            try {
                                const tb = findNodesByClass("SSGLoraToolbox", appInstance)[0];
                                const stack = tb?.properties?.config?.stack || tb?.properties?.stack || [];
                                const activeLora = Array.isArray(stack) ? stack.find(item => item && item.enabled !== false) : null;
                                charLoraName = String(activeLora?.name || activeLora?.file || activeLora?.lora_name || "").trim();
                            } catch (_) {}
                            const followUpText = "Do you want to run a test render utilizing the reference images?";
                            getState().last_reply = `Ref sheet complete (${completedShots}/${angles.length}) and loaded into Copycat. ${followUpText}`;
                            getState().awaiting_followup = true;
                            getState().followup_kind = "pending_copycat_test";
                            try {
                                await fetch("/ssg/assistant/ref_sheets/copycat_test_pending", {
                                    method: "POST",
                                    headers: { "Content-Type": "application/json" },
                                    body: JSON.stringify({
                                        bus_lane: refLane,
                                        family_key: refFamilyKey,
                                        character_lora_name: charLoraName,
                                        character_name: act.character_name || ""
                                    })
                                });
                            } catch (_) {}
                            if (typeof speakAssistantReply === "function") {
                                try { speakAssistantReply(followUpText); } catch (_) {}
                            }
                        }
                        renderAllAssistantNodes();
                    }
                };
                runSequential();
                const ccTag = autoCopycat
                    ? " (auto-Copycat ON)"
                    : (autoCopycatSkippedAtPlan ? ` (auto-Copycat skipped: ${act.auto_copycat_skip_reason || "IP-Adapter weights missing"})` : "");
                applied.push(`Started ${angles.length}-shot ref sheet${ccTag} -> output/${act.folder_rel}/`);
                return;
            }
            case "configure_assistant": {
                if (act.config && typeof act.config === "object") {
                    await applyDiffAssistantConfig(snapshot, act.config, preBackendDiff);
                    applied.push("Assistant config updated");
                }
                return;
            }
            case "queue_prompt": {
                if (snapshot) snapshot.managedByBatch = true;
                // Ensure any VRAM-resident Ollama model is unloaded before queueing ComfyUI
                try {
                    await fetch("/ssg/assistant/mode", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ queue_swap: true })
                    });
                } catch (_) {}
                const waitRun = waitForNextComfyExecution();
                const batchCount = Math.max(1, Math.min(20, Number(act.batch_count) || 1));
                let queued = false;
                if (typeof appInstance?.queuePrompt === "function") {
                    try {
                        const qRes = await appInstance.queuePrompt(0, batchCount);
                        queued = qRes !== false;
                    } catch (_) {
                        queued = false;
                    }
                }
                if (queued) {
                    applied.push(`Queued prompt (${act.reason || "command"})`);
                    waitRun.finally(() => {
                        restoreActiveCommandSnapshot(snapshot, appInstance, "queue_prompt_complete");
                    });
                } else {
                    waitRun.cancel?.();
                    await restoreActiveCommandSnapshot(snapshot, appInstance, "queue_not_enqueued");
                    applied.push(`Queue did not start (${act.reason || "command"})`);
                }
                await reconcileQueueBounceBack(queued ? "post_queue_idle_check" : "queue_not_enqueued");
                return;
            }
            case "interrupt_queue": {
                try {
                    if (typeof api?.interrupt === "function") await api.interrupt();
                    else await fetch("/interrupt", { method: "POST" });
                    applied.push("Interrupted active ComfyUI queue");
                } catch (_) {}
                return;
            }
            case "set_lip_service_chips": {
                const lipNode = ctx.lip || findNodesByClass("SSGLipService", appInstance)[0];
                if (!lipNode || !lipNode.chipEngine) {
                    applied.push("No Lip Service Chip Engine found on canvas");
                    return;
                }
                const clearSecs = Array.isArray(act.clear_sections) ? act.clear_sections : [];
                for (const secId of clearSecs) {
                    if (secId === "base_mediums") {
                        lipNode.chipEngine.clearMediums?.();
                    } else {
                        const deck = lipNode.chipEngine.decks?.get("deck_global_canvas");
                        const sec = (deck?.sections || []).find(s => s.section_id === secId);
                        for (const c of (sec?.cards || [])) {
                            lipNode.chipEngine.setChip?.(c.card_id || c.id, 0, false);
                        }
                    }
                }
                const sels = (act.selections && typeof act.selections === "object") ? act.selections : {};
                for (const [secId, cardId] of Object.entries(sels)) {
                    if (!cardId) continue;
                    if (secId === "base_mediums") {
                        lipNode.chipEngine.setMediumSelection?.(cardId, true);
                    } else {
                        lipNode.chipEngine.setChip?.(cardId, 0, true);
                    }
                }
                lipNode.chipEngine.refreshVisibleBadges?.();
                if (typeof lipNode.syncFrontCombosFromEngine === "function") {
                    try { lipNode.syncFrontCombosFromEngine(); } catch (_) {}
                }
                if (typeof lipNode.onEngineStateSync === "function") {
                    try { lipNode.onEngineStateSync(); } catch (_) {}
                }
                applied.push(`Lip Service chips: ${(act.labels || Object.values(sels)).join(", ") || "cleared"}`);
                return;
            }
            case "set_catfishin_pass": {
                const cc = findNodesByClass("SSGCatfishin", appInstance)[0];
                if (!cc) { applied.push("No Catfishin' node found on canvas"); return; }
                const passName = String(act.pass_name || "face").toLowerCase();
                const en = Boolean(act.enabled !== false);
                applyDiffDeckConfigKey(snapshot, cc, `enable_${passName}`, en);
                const pw = cc.widgets?.find(w => w.name === `${passName}_pass` || w.name === `enable_${passName}`);
                if (pw) setWidgetValueSafe(pw, en);
                cc.setDirtyCanvas?.(true, true);
                applied.push(`Catfishin' ${passName} pass -> ${en ? "ON" : "OFF"}`);
                return;
            }
            case "move_regional_box": {
                const lipNode = ctx.lip || findNodesByClass("SSGLipService", appInstance)[0];
                const bid = parseInt(act.box_id, 10);
                if (!lipNode?.regionalEngine || !Number.isFinite(bid) || !Array.isArray(act.anchor_xy)) {
                    applied.push(`Unable to move Box ${act.box_id}`);
                    return;
                }
                if (typeof lipNode.regionalEngine.setBoxAnchor === "function") {
                    lipNode.regionalEngine.setBoxAnchor(bid, act.anchor_xy, true);
                } else {
                    const box = lipNode.regionalEngine.boxes?.get?.(bid);
                    if (box) box.anchor_xy = act.anchor_xy.slice(0, 2);
                }
                lipNode.regionalEngine.renderCanvas?.();
                lipNode.onEngineStateSync?.();
                applied.push(`Moved Box ${bid} -> ${act.side || act.anchor_xy.join(",")}`);
                return;
            }
            case "undo_last_edit": {
                applied.push("Rolled back last Assistant edit");
                return;
            }
            case "set_catfishin_chips": {
                const cc = findNodesByClass("SSGCatfishin", appInstance)[0];
                if (!cc || !cc.chipEngine) {
                    applied.push("No Catfishin' Chip Engine found on canvas");
                    return;
                }
                const st = getCatfishinState(cc);
                st.optics_eye_map = st.optics_eye_map || {};
                if (act.clear) {
                    cc.chipEngine.selections?.clear?.();
                    st.optics_eye_map = {};
                } else {
                    const eyeMap = (act.optics_eye_map && typeof act.optics_eye_map === "object") ? act.optics_eye_map : {};
                    for (const cardId of (Array.isArray(act.card_ids) ? act.card_ids : [])) {
                        cc.chipEngine.setChip?.(cardId, 0, true);
                        if (eyeMap[cardId]) st.optics_eye_map[cardId] = eyeMap[cardId];
                    }
                }
                captureCatfishinSlot(cc, st);
                const famKey = getState().bus_snapshot?.family_key || "sdxl_base";
                compileCatfishinAndCommit(cc, st, isDitArchitecture(famKey));
                if (typeof cc.updateStatusBanner === "function") cc.updateStatusBanner();
                applied.push(`Catfishin' chips: ${(act.labels || act.card_ids || []).join(", ") || "cleared"}`);
                return;
            }
            case "set_sampler_params": {
                const hmbNodes = findNodesByClass("SSGHoldMyBeer", appInstance);
                const targets = hmbNodes.length ? hmbNodes : (appInstance?.graph?._nodes || []).filter(
                    n => n && (n.type === "KSampler" || n.comfyClass === "KSampler" || n.type === "KSamplerAdvanced" || n.comfyClass === "KSamplerAdvanced")
                );
                if (!targets.length) {
                    applied.push("No SSGHoldMyBeer or KSampler node found on canvas");
                    return;
                }
                const allowed = ["seed", "steps", "cfg", "sampler_name", "scheduler", "denoise", "width", "height"];
                const changedLabels = [];
                for (const node of targets) {
                    for (const key of allowed) {
                        if (act[key] === undefined || act[key] === null) continue;
                        const val = act[key];
                        const w = node.widgets?.find(item => item.name === key || (key === "sampler_name" && item.name === "sampler"));
                        if (w) applyDiffWidgetValue(snapshot, node, w.name, val);
                        if (node.type === "SSGHoldMyBeer" || node.comfyClass === "SSGHoldMyBeer") {
                            applyDiffDeckConfigKey(snapshot, node, key, val);
                        }
                        if (!changedLabels.includes(`${key}=${val}`)) changedLabels.push(`${key}=${val}`);
                    }
                    node.setDirtyCanvas?.(true, true);
                }
                applied.push(`Sampler params updated: ${changedLabels.join(", ") || "none"}`);
                return;
            }
            case "verify_lora_compatibility": {
                const warns = Array.isArray(act.warnings) ? act.warnings.filter(Boolean) : [];
                if (warns.length > 0) {
                    applied.push(`LoRA compatibility warning (${act.target_family || "target"}): ${warns.slice(0, 2).join("; ")}`);
                }
                return;
            }
            case "set_assistant_mode":
            case "refresh_asset_index": {
                await fetchBackendState();
                return;
            }
            default:
                return;
        }
    }

    return {
        CommandOverrideSnapshot,
        getActiveCommandSnapshot: () => _activeCommandSnapshot,
        restoreActiveCommandSnapshot,
        findNodesByClass,
        collectActiveCanvasLoraTriggers,
        stripDuplicateLoraTriggersClient,
        syncLipServicePromptFace,
        pushProposalToLipService,
        collectCanvasGraphContext,
        loadRefSheetIntoCopycat,
        applyAssistantCommandPlan
    };
}
