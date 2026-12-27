// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_lora_toolbox.js
// Status: Slim Entry-Point Orchestrator — Nodes 2.0 Native DOM Stack, Dual-Stack Hardware Architecture, Bus Bridge & Lifecycle Wiring
// ==========================================================================

import { app } from "../../../scripts/app.js";
import {
    suppressDomManifest,
    configureStandardChassis,
    CHASSIS_WIDTH_DECK
} from "./ssg_module_ui.js";
import {
    SSGBusEngine,
    getTaxonomySpec,
    getSocketNodeForChannel,
    clearOwnedBusEntries,
    isNodeOnActiveCanvas,
    isEventForNodeCanvas,
    getBusChannelsForNode,
    getSocketRegistryForNode,
    isCanvasHydrating,
    isRedundantFlushNetworkEvent
} from "./ssg_bus.js";
import {
    closeSearchableMenu,
    hydrateLoraVariantMap,
    formatArchBadgeLabel,
    getGlobalSectionVisibility,
    getDetailerSectionVisibility,
    getRegionalSectionVisibility,
    extractModelFamilyFromOmnibus,
    resolveUpstreamNodeFamily,
    traceUpstreamModelWire
} from "./engines/ssg_lora_classifier.js";
import {
    fetchLoraMetadata,
    closeQuickHud,
    resetSlotMetadataAndTriggers,
    applyLoraMetadataToSlot,
    normalizeDetailerSlotTriggers,
    extractSlotAllTriggers,
    seedStackSlotTriggers,
    serializeLoraBusSlot,
    hydrateDroppedLoraSlot,
    resetLoraSlotToEmpty,
    rehydrateSlotMetadataIfNeeded,
    renderLoraOverviewTab,
    renderDedicatedLoraInspectorTab,
    mountLoraModal,
    rebuildLoraSidebarTabs,
    renderLoraActiveTabContent,
    dispatchLoraTriggersChanged
} from "./engines/ssg_lora_inspector.js";
import {
    injectLoraDeckStyles,
    buildLoraStackSection,
    SSG_STACK_COLORS
} from "./engines/ssg_lora_deck_dom.js";
import {
    REGIONAL_LORA_DEFAULT_WEIGHT,
    isUnetSdxlCapFamily,
    hydrateLoraWeightOverrides,
    rebalanceRegionalCapWeights
} from "./engines/ssg_lora_cap_ui.js";

(function () {
    "use strict";
    const SSG_COLOR_ICE_BLUE = "#38bdf8";
    const CHASSIS_MIN_WIDTH_STANDARD = CHASSIS_WIDTH_DECK;

    window.SSG_LoraMetaCache = window.SSG_LoraMetaCache || {};
    window.SSG_LoraBridges = window.SSG_LoraBridges || {};

    const _loraToolboxCores = new Set();
    window.SSG_LoraToolboxCores = _loraToolboxCores;
    let _globalLoraSyncBound = false;

    function isLoraNodeParkedOrUnbound(loraNode) {
        if (!loraNode) return true;
        const targetSocket = loraNode.properties?.target_socket
            || loraNode.widgets?.find(w => w.name === "target_socket")?.value;
        if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
            return true;
        }
        const sockNode = getSocketNodeForChannel(targetSocket);
        const rec = window.SSG_SocketRegistry?.[targetSocket] || window.SSG_SOCKET_REGISTRY?.[targetSocket] || null;
        if (!sockNode && !rec) return true;
        if (sockNode) {
            return Boolean(sockNode._isDormant) || sockNode.properties?.bus_lane === 0 || sockNode.properties?.bus_role === "PARKED";
        }
        return Boolean(rec.is_dormant) || rec.bus_lane === 0 || rec.bus_role === "PARKED";
    }

    function evictDormantLoraChannels(targetLane = null) {
        const channels = window.SSG_BUS?.channels;
        if (!channels) return;

        const activeLaneOwners = new Map();
        for (const core of _loraToolboxCores) {
            const n = core?.node;
            if (!n || !n.graph) continue;
            const lane = core.getBusLane();
            if (lane > 0 && !isLoraNodeParkedOrUnbound(n)) {
                if (!activeLaneOwners.has(lane)) activeLaneOwners.set(lane, new Set());
                activeLaneOwners.get(lane).add(String(n.id));
            }
        }

        const lanesToInspect = (targetLane !== null && targetLane !== undefined) ? [targetLane] : [1, 2, 3, 4, 5];
        for (const ch of lanesToInspect) {
            const laneObj = channels[ch];
            const loraEntry = laneObj?.loras;
            if (!loraEntry || typeof loraEntry !== "object") continue;

            const ownerId = loraEntry.node_id;
            if (ownerId === undefined || ownerId === null) continue;
            const ownerIdStr = String(ownerId);
            if (activeLaneOwners.get(ch)?.has(ownerIdStr)) continue;

            let ownerNode = null;
            for (const core of _loraToolboxCores) {
                if (core?.node && String(core.node.id) === ownerIdStr) {
                    ownerNode = core.node;
                    break;
                }
            }
            if (!ownerNode && app?.graph?._nodes) {
                ownerNode = app.graph._nodes.find(n => n && String(n.id) === ownerIdStr) || null;
            }

            const ownerDormantOrMissing = !ownerNode || !ownerNode.graph || isLoraNodeParkedOrUnbound(ownerNode);
            const activeOwnersOnLane = activeLaneOwners.get(ch);
            if (ownerDormantOrMissing) {
                laneObj.loras = null;
                if (!activeOwnersOnLane || activeOwnersOnLane.size === 0) {
                    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                        detail: { lane: ch, source: "loras", count: 0, evicted: true, evicted_anchors: [], removed_lora_files: [] }
                    }));
                }
            }
        }
    }

    function runCoordinatedLoraBusSync(e) {
        const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
        const cores = Array.from(_loraToolboxCores).filter(c => {
            if (!c || !c.node || !isEventForNodeCanvas(c.node, e)) return false;
            if (!isHydratedEvt && (isCanvasHydrating(c.node) || isRedundantFlushNetworkEvent(c.node, e))) {
                return false;
            }
            return true;
        });
        if (cores.length === 0) return;
        const parkedCores = [];
        const activeCores = [];
        for (const core of cores) {
            const lane = core.getBusLane();
            if (lane === 0 || isLoraNodeParkedOrUnbound(core.node)) parkedCores.push(core);
            else activeCores.push(core);
        }

        // Phase 1 (Park-First): Evict all parked/unbound LoRA Toolboxes BEFORE any active core broadcasts
        for (const core of parkedCores) {
            core.syncBusLaneToConfig(true);
            core.broadcastLoraBridge();
            if (typeof core._updateModalArchBadge === "function") core._updateModalArchBadge();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            if (typeof core.node.updateChassisFace === "function") core.node.updateChassisFace();
        }

        evictDormantLoraChannels(e?.type === "ssg:bus_lane_flushed" ? e?.detail?.lane : null);

        // Phase 2: Active (lane > 0) LoRA Toolboxes broadcast onto their active lanes
        for (const core of activeCores) {
            core.syncBusLaneToConfig(true);
            core.broadcastLoraBridge();
            if (typeof core._updateModalArchBadge === "function") core._updateModalArchBadge();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            if (typeof core.node.updateChassisFace === "function") core.node.updateChassisFace();
        }
    }

    function ensureGlobalLoraSyncListeners() {
        if (_globalLoraSyncBound) return;
        _globalLoraSyncBound = true;
        window.addEventListener("ssg:network_updated", runCoordinatedLoraBusSync);
        window.addEventListener("ssg:socket_lane_changed", runCoordinatedLoraBusSync);
        window.addEventListener("ssg:bus_sync_tick", runCoordinatedLoraBusSync);
        window.addEventListener("ssg:bus_lane_flushed", runCoordinatedLoraBusSync);
        window.addEventListener("ssg:canvas_hydrated", runCoordinatedLoraBusSync);
    }

    class SSGLoraDeckCore {
        constructor(node, appInstance) {
            this.node = node;
            this.app = appInstance;
            this.modalElement = null;
            this.activeTab = "overview";
            this.busUnsubscribe = null;
            this._knownActiveAnchors = new Set();
            this._pendingRemovedLoraFiles = [];
            this._pendingRemovedSlotIds = [];
            this._pendingReplacedSlotMap = {};
            this.state = this.loadState();
            this.initBusSubscription();
        }

        normalizeDetailerSlotTriggers(slot) { return normalizeDetailerSlotTriggers(slot); }
        extractSlotAllTriggers(slot) { return extractSlotAllTriggers(slot); }

        mintSlotId(stackType = "global") {
            const rand = Math.random().toString(36).slice(2, 6);
            return `slot_${stackType}_${Date.now()}_${rand}`;
        }

        recordRemovedSlotId(slotId) {
            if (!slotId || typeof slotId !== "string") return;
            const clean = slotId.trim();
            if (!clean) return;
            if (!Array.isArray(this._pendingRemovedSlotIds)) {
                this._pendingRemovedSlotIds = [];
            }
            if (!this._pendingRemovedSlotIds.includes(clean)) {
                this._pendingRemovedSlotIds.push(clean);
            }
        }

        recordReplacedSlot(oldSlotId, newSlotId) {
            if (!oldSlotId || !newSlotId || oldSlotId === newSlotId) return;
            if (!this._pendingReplacedSlotMap || typeof this._pendingReplacedSlotMap !== "object") {
                this._pendingReplacedSlotMap = {};
            }
            this._pendingReplacedSlotMap[String(oldSlotId).trim()] = String(newSlotId).trim();
        }

        recordRemovedLoraFile(filePath) {
            if (!filePath || typeof filePath !== "string") return;
            const clean = filePath.trim();
            if (!clean || clean === "None") return;
            const normTarget = clean.replace(/\\/g, "/").toLowerCase();
            const bank = this.getActiveBank();
            const remaining = [
                ...(Array.isArray(bank?.global_loras) ? bank.global_loras : []),
                ...(Array.isArray(bank?.regional_loras) ? bank.regional_loras : []),
                ...(Array.isArray(bank?.detailer_loras) ? bank.detailer_loras : [])
            ];
            const stillMounted = remaining.some(s =>
                s && typeof s.name === "string" && s.name !== "None" &&
                s.name.replace(/\\/g, "/").trim().toLowerCase() === normTarget
            );
            if (!stillMounted) {
                if (!Array.isArray(this._pendingRemovedLoraFiles)) {
                    this._pendingRemovedLoraFiles = [];
                }
                if (!this._pendingRemovedLoraFiles.includes(clean)) {
                    this._pendingRemovedLoraFiles.push(clean);
                }
            }
        }

        loadState() {
            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            let parsed = {};
            if (cfgWidget && cfgWidget.value) {
                try {
                    parsed = typeof cfgWidget.value === "string" ? JSON.parse(cfgWidget.value) : cfgWidget.value;
                } catch (e) {
                    console.warn("[SSG LoRA Toolbox] Failed parsing deck_config, resetting defaults.", e);
                }
            }

            const active_slot = parsed.active_slot || "A";
            let slots = parsed.slots;
            if (!slots || typeof slots !== "object") {
                slots = {
                    A: { name: "Stack A", global_loras: [], regional_loras: [], detailer_loras: [] },
                    B: { name: "Stack B", global_loras: [], regional_loras: [], detailer_loras: [] },
                    C: { name: "Stack C", global_loras: [], regional_loras: [], detailer_loras: [] },
                    D: { name: "Stack D", global_loras: [], regional_loras: [], detailer_loras: [] },
                    E: { name: "Stack E", global_loras: [], regional_loras: [], detailer_loras: [] }
                };
            } else {
                ["A", "B", "C", "D", "E"].forEach(k => {
                    if (!slots[k]) {
                        slots[k] = { name: `Stack ${k}`, global_loras: [], regional_loras: [], detailer_loras: [] };
                    } else {
                        if (!Array.isArray(slots[k].global_loras)) slots[k].global_loras = [];
                        if (!Array.isArray(slots[k].regional_loras)) slots[k].regional_loras = [];
                        if (!Array.isArray(slots[k].detailer_loras)) slots[k].detailer_loras = [];
                        slots[k].detailer_loras.forEach(slot => this.normalizeDetailerSlotTriggers(slot));
                    }
                });
            }

            const pairedLane = this.resolvePairedBusLane();
            const persistedLane = (typeof parsed.bus_lane === "number" && Number.isFinite(parsed.bus_lane))
                ? Math.max(0, Math.min(5, Math.trunc(parsed.bus_lane)))
                : null;
            const resolvedBusLane = pairedLane !== null ? pairedLane : (persistedLane !== null ? persistedLane : 1);

            const hasNewMeta = parsed.auto_fetch_civitai_meta !== undefined;
            const hasNewPreview = parsed.auto_download_civitai_preview !== undefined;
            const legacyAutoFetch = Boolean(parsed.auto_fetch_civitai);

            const loadedState = {
                bus_lane: resolvedBusLane,
                arch_override: parsed.arch_override || "AUTO",
                target_model: parsed.target_model || "unfiltered",
                master_strength: parsed.master_strength !== undefined ? parsed.master_strength : 1.0,
                force_single_strength: Boolean(parsed.force_single_strength),
                dispatch_mode: parsed.dispatch_mode || "auto",
                civitai_provider: parsed.civitai_provider || "civitai",
                auto_fetch_civitai_meta: hasNewMeta ? Boolean(parsed.auto_fetch_civitai_meta) : true,
                auto_download_civitai_preview: hasNewPreview ? Boolean(parsed.auto_download_civitai_preview) : legacyAutoFetch,
                active_slot: active_slot,
                slots: slots
            };
            if (parsed.allow_incompatible !== undefined) {
                loadedState.allow_incompatible = Boolean(parsed.allow_incompatible);
            }
            return loadedState;
        }

        getActiveBank() {
            const slotKey = this.state.active_slot || "A";
            if (!this.state.slots[slotKey]) {
                this.state.slots[slotKey] = { name: `Stack ${slotKey}`, global_loras: [], regional_loras: [], detailer_loras: [] };
            }
            if (!Array.isArray(this.state.slots[slotKey].detailer_loras)) {
                this.state.slots[slotKey].detailer_loras = [];
            }
            return this.state.slots[slotKey];
        }

        getGlobalLoras() { return this.getActiveBank().global_loras; }
        getRegionalLoras() { return this.getActiveBank().regional_loras; }
        getDetailerLoras() { return this.getActiveBank().detailer_loras; }

        getLorasByStackType(stackType) {
            if (stackType === "regional") return this.getRegionalLoras();
            if (stackType === "detailer") return this.getDetailerLoras();
            return this.getGlobalLoras();
        }

        getGlobalSectionVisibility() {
            return getGlobalSectionVisibility(this.node, this.app, this.getBusLane());
        }

        getDetailerSectionVisibility() {
            return getDetailerSectionVisibility(this.node, this.app, this.getBusLane());
        }

        getRegionalSectionVisibility() {
            return getRegionalSectionVisibility(this.node, this.app, this.getBusLane());
        }

        switchSlot(slotKey) {
            if (!slotKey || !["A", "B", "C", "D", "E"].includes(slotKey)) return;
            this.state.active_slot = slotKey;
            this.commitState();
            if (typeof this.node.rebuildDomRows === "function") {
                this.node.rebuildDomRows();
            }
            if (typeof this.node.recalculateSize === "function") {
                this.node.recalculateSize();
            }
        }

        commitState() {
            this.state.target_model = this.resolveActiveArchitecture();
            this.state.bus_lane = this.getBusLane();

            if (this.state.slots && typeof this.state.slots === "object") {
                Object.values(this.state.slots).forEach(bank => {
                    ["global_loras", "regional_loras", "detailer_loras"].forEach(stackKey => {
                        if (Array.isArray(bank?.[stackKey])) {
                            bank[stackKey].forEach(slot => {
                                if (!slot || typeof slot !== "object") return;
                                if (stackKey === "detailer_loras") {
                                    this.normalizeDetailerSlotTriggers(slot);
                                } else if (slot._selected_triggers instanceof Set) {
                                    slot.selected_triggers = Array.from(slot._selected_triggers);
                                } else if (Array.isArray(slot._selected_triggers)) {
                                    slot.selected_triggers = [...slot._selected_triggers];
                                }
                                slot.all_triggers = this.extractSlotAllTriggers(slot);
                            });
                        }
                    });
                });
            }

            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                cfgWidget.value = JSON.stringify(this.state);
                if (typeof cfgWidget.callback === "function") {
                    cfgWidget.callback(cfgWidget.value, app.canvas, this.node);
                }
            }

            this.broadcastLoraBridge();

            if (typeof this.node.updateChassisFace === "function") {
                this.node.updateChassisFace();
            }
            if (this.node.setDirtyCanvas) {
                this.node.setDirtyCanvas(true, true);
            }
            if (window.SSG_updateHUDState) {
                window.SSG_updateHUDState(this.app);
            }
        }

        resolvePairedBusLane() {
            const targetSocket = this.node.properties?.target_socket || this.node.widgets?.find(w => w.name === "target_socket")?.value;
            if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
                return null;
            }
            const primaryRecord = window.SSG_SocketRegistry?.[targetSocket] || null;
            const legacyRecord = window.SSG_SOCKET_REGISTRY?.[targetSocket] || null;
            const socketRecord = primaryRecord || legacyRecord;
            const sockNode = getSocketNodeForChannel(targetSocket) || socketRecord?.node || null;
            if (!sockNode && !socketRecord) return null;

            let resolvedLane = 1;
            let isDormant = false;
            if (sockNode) {
                const liveLane = sockNode.properties?.bus_lane;
                isDormant = Boolean(sockNode._isDormant) || liveLane === 0;
                const rawLane = isDormant ? 0 : (liveLane !== undefined && liveLane !== null ? liveLane : (socketRecord?.bus_lane ?? 1));
                const numLane = Number(rawLane);
                resolvedLane = (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) ? Math.trunc(numLane) : 1;
                const nextDormant = isDormant || resolvedLane === 0;
                for (const rec of [primaryRecord, legacyRecord]) {
                    if (!rec) continue;
                    rec.node = sockNode;
                    rec.bus_lane = resolvedLane;
                    rec.is_dormant = nextDormant;
                    if ("bus_role" in rec) {
                        rec.bus_role = nextDormant ? "PARKED" : "ACTIVE";
                    }
                }
            } else {
                isDormant = Boolean(socketRecord.is_dormant) || socketRecord.bus_lane === 0;
                const rawLane = isDormant ? 0 : (socketRecord.bus_lane ?? 1);
                const numLane = Number(rawLane);
                resolvedLane = (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) ? Math.trunc(numLane) : 1;
            }
            return resolvedLane;
        }

        getBusLane() {
            const pairedLane = this.resolvePairedBusLane();
            if (pairedLane !== null) return pairedLane;
            if (typeof this.state?.bus_lane === "number" && Number.isFinite(this.state.bus_lane)) {
                return Math.max(0, Math.min(5, Math.trunc(this.state.bus_lane)));
            }
            return 1;
        }

        syncBusLaneToConfig(forceWrite = false) {
            if (!this.state) return false;
            const lane = this.getBusLane();
            const resolvedArch = this.resolveActiveArchitecture();
            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            const missingInWidget = cfgWidget && (typeof cfgWidget.value !== "string" || !cfgWidget.value.includes('"bus_lane"'));
            if (this.state.bus_lane !== lane || this.state.target_model !== resolvedArch || forceWrite || missingInWidget) {
                this.state.bus_lane = lane;
                this.state.target_model = resolvedArch;
                if (cfgWidget) {
                    cfgWidget.value = JSON.stringify(this.state);
                }
                return true;
            }
            return false;
        }

        disposeBusSubscription() {
            if (this.busUnsubscribe) {
                this.busUnsubscribe();
                this.busUnsubscribe = null;
            }
            if (this._crossLaneModelListener) {
                window.removeEventListener("ssg:bus_lane_updated", this._crossLaneModelListener);
                window.removeEventListener("ssg:bus_lane_flushed", this._crossLaneModelListener);
                window.removeEventListener("ssg:matrix_hydrated", this._crossLaneModelListener);
                this._crossLaneModelListener = null;
            }
            if (this._modalBusUnsub) {
                this._modalBusUnsub();
                this._modalBusUnsub = null;
            }
        }

        initBusSubscription() {
            this.disposeBusSubscription();
            const handleSync = () => {
                const prevArch = this.state.target_model;
                this.state.target_model = this.resolveActiveArchitecture();
                if (prevArch !== this.state.target_model && this.rebalanceRegionalWeights()) {
                    this.commitState();
                } else {
                    this.syncBusLaneToConfig();
                }
                if (this.node.rebuildDomRows) this.node.rebuildDomRows();
                if (this.node.recalculateSize) this.node.recalculateSize();
                if (typeof this.node.updateChassisFace === "function") {
                    this.node.updateChassisFace();
                }
                if (typeof this._updateModalArchBadge === "function") {
                    this._updateModalArchBadge();
                }
            };
            this.busUnsubscribe = SSGBusEngine.subscribeToBus(
                this.node,
                (signal, detail) => {
                    if (detail?.source === "loras" || detail?.source === "canvas_hydrated") return;
                    if (isCanvasHydrating(this.node)) return;
                    handleSync();
                },
                () => this.getBusLane()
            );
            this._crossLaneModelListener = (e) => {
                if (!isEventForNodeCanvas(this.node, e)) return;
                if (isCanvasHydrating(this.node)) return;
                if (e?.type === "ssg:matrix_hydrated") {
                    handleSync();
                    return;
                }
                if (e?.type === "ssg:bus_lane_updated" && e.detail?.source) {
                    const src = e.detail.source;
                    if (src === "catfishin" || src === "detailers" || src === "lip_service" || src === "sampling") {
                        handleSync();
                        return;
                    }
                    if (src !== "model_loader") {
                        return;
                    }
                }
                const nextArch = this.resolveActiveArchitecture();
                if (this.state.target_model !== nextArch) {
                    handleSync();
                } else if (typeof this._updateModalArchBadge === "function") {
                    this._updateModalArchBadge();
                }
            };
            window.addEventListener("ssg:bus_lane_updated", this._crossLaneModelListener);
            window.addEventListener("ssg:bus_lane_flushed", this._crossLaneModelListener);
            window.addEventListener("ssg:matrix_hydrated", this._crossLaneModelListener);
        }

        extractModelFamilyFromOmnibus(omnibusNode) {
            return extractModelFamilyFromOmnibus(omnibusNode);
        }

        resolveUpstreamNodeFamily(curr, graph) {
            return resolveUpstreamNodeFamily(this.node, curr, graph);
        }

        traceUpstreamModelWire(targetSocket) {
            return traceUpstreamModelWire(this.node, this.app, targetSocket);
        }

        resolveActiveArchitecture() {
            const override = String(this.state?.arch_override || "AUTO").trim();
            if (override && override.toUpperCase() !== "AUTO") {
                return override.toLowerCase() === "unfiltered" ? "unfiltered" : override;
            }

            const targetSocket = this.node.properties?.target_socket
                || this.node.widgets?.find(w => w.name === "target_socket")?.value
                || "None";
            const wireAnalysis = this.traceUpstreamModelWire(targetSocket);
            if (wireAnalysis && wireAnalysis.state === "LOCKED" && wireAnalysis.family_key && wireAnalysis.family_key !== "UNKNOWN") {
                return wireAnalysis.family_key;
            }

            const highway = SSGBusEngine.getHighwaySignal(this.node, this.getBusLane());
            if (highway && highway.is_bound && highway.model_state && highway.family_key && highway.family_key !== "UNKNOWN") {
                return highway.family_key;
            }

            return "unfiltered";
        }

        broadcastLoraBridge(broadcastOpts = {}) {
            try {
                const origin = broadcastOpts?.origin || null;
                const originNodeId = broadcastOpts?.originNodeId ?? null;
                const lane = this.getBusLane();
                const isParkedOrUnbound = (lane === 0) || isLoraNodeParkedOrUnbound(this.node);
                window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };

                // Complete B0 (Parked Lane) & Unbound Isolation: evict all owned lanes and never publish to channel 0
                if (isParkedOrUnbound) {
                    clearOwnedBusEntries(this.node, null);
                    const prevLane = this._lastBroadcastLane;
                    if (prevLane !== undefined && prevLane !== 0) {
                        const oldEntry = window.SSG_BUS?.channels?.[prevLane]?.loras;
                        if (oldEntry && oldEntry.node_id === this.node.id) {
                            window.SSG_BUS.channels[prevLane].loras = null;
                            window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                                detail: { lane: prevLane, source: "loras", count: 0, evicted: true, evicted_anchors: [], removed_lora_files: [], removed_slot_ids: [], replaced_slot_map: {} }
                            }));
                        }
                    }
                    const zeroEntry = window.SSG_BUS?.channels?.[0]?.loras;
                    if (zeroEntry && zeroEntry.node_id === this.node.id) {
                        window.SSG_BUS.channels[0].loras = null;
                    }
                    this._lastBroadcastLane = 0;
                    this._pendingRemovedLoraFiles = [];
                    this._pendingRemovedSlotIds = [];
                    this._pendingReplacedSlotMap = {};
                    return;
                }

                const mountedGlobalRaw = this.getGlobalLoras().filter(s => s && s.name && s.name !== "None");
                const mountedRegionalRaw = this.getRegionalLoras().filter(s => s && s.name && s.name !== "None");
                const mountedDetailerRaw = this.getDetailerLoras().filter(s => s && s.name && s.name !== "None");

                const globalLoras = mountedGlobalRaw.filter(s => s.enabled !== false);
                const regionalLoras = mountedRegionalRaw.filter(s => s.enabled !== false);
                const detailerLoras = mountedDetailerRaw.filter(s => s.enabled !== false);
                const masterStr = parseFloat(this.state.master_strength || 1.0);

                const serializeSlot = (slot, applyMaster, defaultClassification = null) =>
                    serializeLoraBusSlot(slot, applyMaster, masterStr, defaultClassification);

                const globalStack = globalLoras.map(s => serializeSlot(s, true, "Style/Aesthetic"));
                const regionalStack = regionalLoras.map(s => serializeSlot(s, false, "Subject/Character"));
                // Detailer LoRAs use raw weights (unaffected by master_strength) and stay excluded from tier1/tier2/tier3 prompt broadcasts
                const detailerStack = detailerLoras.map(s => serializeSlot(s, false, "Detail/Concept"));
                const mountedGlobalStack = mountedGlobalRaw.map(s => serializeSlot(s, true, "Style/Aesthetic"));
                const mountedRegionalStack = mountedRegionalRaw.map(s => serializeSlot(s, false, "Subject/Character"));
                const mountedDetailerStack = mountedDetailerRaw.map(s => serializeSlot(s, false, "Detail/Concept"));
                const mutedLoraFiles = [...mountedGlobalRaw, ...mountedRegionalRaw, ...mountedDetailerRaw]
                    .filter(s => s.enabled === false)
                    .map(s => s.name);
                const removedLoraFiles = Array.from(new Set(this._pendingRemovedLoraFiles || []));
                this._pendingRemovedLoraFiles = [];
                const removedSlotIds = Array.from(new Set(this._pendingRemovedSlotIds || []));
                this._pendingRemovedSlotIds = [];
                const replacedSlotMap = Object.assign({}, this._pendingReplacedSlotMap || {});
                this._pendingReplacedSlotMap = {};
                const combinedStack = [...globalStack, ...regionalStack];

                const tier1Anchors = new Set();
                const tier1PhysicalCore = new Set();
                const tier2PhysicalSecondary = new Set();
                const tier2HighFreq = new Set();
                const tier3Context = { attire: new Set(), scene: new Set(), optics: new Set() };

                combinedStack.forEach(slot => {
                    if (slot.primary_anchor) tier1Anchors.add(slot.primary_anchor);
                    (slot.author_triggers || []).forEach(t => tier1Anchors.add(t));
                    if (slot.classification === "Subject/Character" && slot.physical_descriptors) {
                        (slot.physical_descriptors.core || []).forEach(t => tier1PhysicalCore.add(t));
                        (slot.physical_descriptors.secondary || []).forEach(t => tier2PhysicalSecondary.add(t));
                    }
                    (slot.all_triggers || []).forEach(t => {
                        if (!tier1Anchors.has(t)) tier2HighFreq.add(t);
                    });
                    if (slot.context_buckets) {
                        (slot.context_buckets.attire || []).forEach(t => tier3Context.attire.add(t));
                        (slot.context_buckets.scene || []).forEach(t => tier3Context.scene.add(t));
                        (slot.context_buckets.optics || []).forEach(t => tier3Context.optics.add(t));
                    }
                });

                const currentAnchorSet = new Set(tier1Anchors);
                const evictedAnchors = [];
                this._knownActiveAnchors.forEach(oldA => {
                    if (!currentAnchorSet.has(oldA)) {
                        evictedAnchors.push(oldA);
                    }
                });
                this._knownActiveAnchors = currentAnchorSet;

                clearOwnedBusEntries(this.node, lane);
                this._lastBroadcastLane = lane;
                window.SSG_BUS.channels[lane] = window.SSG_BUS.channels[lane] || {};
                window.SSG_BUS.channels[lane].loras = {
                    node_id: this.node.id,
                    active_slot: this.state.active_slot || "A",
                    active_count: globalStack.length,
                    regional_count: regionalStack.length,
                    detailer_count: detailerStack.length,
                    master_strength: masterStr,
                    stack: globalStack,
                    regional_stack: regionalStack,
                    detailer_stack: detailerStack,
                    mounted_stack: mountedGlobalStack,
                    mounted_regional_stack: mountedRegionalStack,
                    mounted_detailer_stack: mountedDetailerStack,
                    muted_lora_files: mutedLoraFiles,
                    removed_lora_files: removedLoraFiles,
                    removed_slot_ids: removedSlotIds,
                    replaced_slot_map: replacedSlotMap,
                    tier1_anchors: Array.from(tier1Anchors),
                    tier1_physical_core: Array.from(tier1PhysicalCore),
                    tier2_physical_secondary: Array.from(tier2PhysicalSecondary),
                    tier2_high_freq: Array.from(tier2HighFreq),
                    tier3_context: {
                        attire: Array.from(tier3Context.attire),
                        scene: Array.from(tier3Context.scene),
                        optics: Array.from(tier3Context.optics)
                    },
                    evicted_anchors: evictedAnchors,
                    timestamp: Date.now()
                };

                window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                    detail: {
                        lane: lane,
                        source: "loras",
                        origin: origin,
                        origin_node_id: originNodeId,
                        count: combinedStack.length,
                        evicted_anchors: evictedAnchors,
                        removed_lora_files: removedLoraFiles,
                        removed_slot_ids: removedSlotIds,
                        replaced_slot_map: replacedSlotMap
                    }
                }));
            } catch (err) {
                console.warn("[SSG LoRA Toolbox] Broadcast fault:", err);
            }
        }

        applyExternalTriggerSelection(slotId, loraName, selectedTriggers = [], options = {}) {
            const bank = this.getActiveBank();
            const allSlots = [
                ...(Array.isArray(bank?.global_loras) ? bank.global_loras : []),
                ...(Array.isArray(bank?.regional_loras) ? bank.regional_loras : []),
                ...(Array.isArray(bank?.detailer_loras) ? bank.detailer_loras : [])
            ];
            const cleanSlotId = slotId ? String(slotId).trim() : "";
            const normLoraName = String(loraName || "").replace(/\\/g, "/").trim().toLowerCase();
            let slot = cleanSlotId ? allSlots.find(s => s && s.id === cleanSlotId) : null;
            if (!slot && normLoraName && normLoraName !== "none") {
                slot = allSlots.find(s => s && String(s.name || "").replace(/\\/g, "/").trim().toLowerCase() === normLoraName);
            }
            if (!slot) return false;

            const canonicalByLower = new Map();
            const registerTag = (raw) => {
                const t = typeof raw === "string" ? raw.trim() : String(raw?.tag || "").trim();
                if (t && !canonicalByLower.has(t.toLowerCase())) {
                    canonicalByLower.set(t.toLowerCase(), t);
                }
            };
            if (slot.primary_anchor) registerTag(slot.primary_anchor);
            if (Array.isArray(slot.structured_triggers)) slot.structured_triggers.forEach(registerTag);
            if (Array.isArray(slot.raw_triggers)) slot.raw_triggers.forEach(registerTag);

            const nextArr = [];
            const seenLower = new Set();
            for (const rawT of (Array.isArray(selectedTriggers) ? selectedTriggers : [])) {
                const clean = String(rawT || "").trim();
                if (!clean) continue;
                const low = clean.toLowerCase();
                if (seenLower.has(low)) continue;
                seenLower.add(low);
                nextArr.push(canonicalByLower.get(low) || clean);
            }

            const existingRaw = slot._selected_triggers instanceof Set
                ? Array.from(slot._selected_triggers)
                : (Array.isArray(slot._selected_triggers)
                    ? slot._selected_triggers
                    : (Array.isArray(slot.selected_triggers) ? slot.selected_triggers : []));
            const prevSig = Array.from(new Set(existingRaw.map(t => String(t || "").trim().toLowerCase()).filter(Boolean))).sort().join("|");
            const nextSig = Array.from(seenLower).sort().join("|");
            if (prevSig === nextSig) {
                if (!(slot._selected_triggers instanceof Set)) {
                    slot._selected_triggers = new Set(nextArr);
                    slot.selected_triggers = [...nextArr];
                }
                return false;
            }

            slot._selected_triggers = new Set(nextArr);
            slot.selected_triggers = [...nextArr];
            slot.all_triggers = this.extractSlotAllTriggers(slot);

            const cfgWidget = this.node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                cfgWidget.value = JSON.stringify(this.state);
                if (typeof cfgWidget.callback === "function") {
                    cfgWidget.callback(cfgWidget.value, app.canvas, this.node);
                }
            }

            this.broadcastLoraBridge({
                origin: options.origin || "lip_service_mirror",
                originNodeId: options.originNodeId ?? null
            });

            dispatchLoraTriggersChanged({
                slotId: slot.id || null,
                loraName: slot.name || "",
                selectedTriggers: [...nextArr],
                source: options.source || "lip_service",
                lane: this.getBusLane(),
                nodeId: this.node?.id ?? null
            });

            if (this.node.setDirtyCanvas) {
                this.node.setDirtyCanvas(true, true);
            }
            return true;
        }

        rebalanceRegionalWeights(freshSlot = null) {
            return rebalanceRegionalCapWeights(this, { freshSlot });
        }

        async addLoraSlot(stackType = "global", loraName = "None", weight = 1.0) {
            const activeArch = this.resolveActiveArchitecture();
            const initWeight = (stackType === "regional" && weight === 1.0 && isUnetSdxlCapFamily(activeArch))
                ? REGIONAL_LORA_DEFAULT_WEIGHT
                : weight;
            const newSlot = {
                id: this.mintSlotId(stackType),
                name: loraName,
                enabled: true,
                str: initWeight,
                clip: initWeight,
                model_weight: initWeight,
                clip_weight: initWeight,
                classification: stackType === "regional" ? "Subject/Character" : (stackType === "detailer" ? "Detail/Concept" : "Style/Aesthetic"),
                _manualClassification: false,
                manual_classification: false,
                _classificationSynced: false,
                _autoRegionalCapWeight: stackType === "regional" && weight === 1.0 && isUnetSdxlCapFamily(activeArch),
                primary_anchor: null,
                all_triggers: [],
                author_triggers: [],
                triggers: [],
                physical_descriptors: { core: [], secondary: [], all: [] },
                stature_tier: "standard",
                base_model: "Unknown",
                structured_triggers: [],
                raw_triggers: [],
                selected_triggers: [],
                _selected_triggers: null,
                provenance: { gender: "unknown", cast: null, is_multi: false },
                context_buckets: { attire: [], scene: [], optics: [] },
                metadata_tier: "Pending",
                hero_preview_url: null,
                carousel_previews: [],
                civitai_id: null,
                civitai_version_id: null,
                hash: null,
                raw_json: null
            };

            if (loraName !== "None") {
                const meta = await fetchLoraMetadata(loraName, false, this.state.civitai_provider);
                if (meta) {
                    const useRecWeight = weight === 1.0 && !(stackType === "regional" && isUnetSdxlCapFamily(activeArch));
                    applyLoraMetadataToSlot(newSlot, meta, "Local Disk", { applyRecommendedWeight: useRecWeight });
                    seedStackSlotTriggers(newSlot, stackType);
                }
            }

            const targetArray = this.getLorasByStackType(stackType);
            targetArray.push(newSlot);
            if (stackType === "regional" && loraName !== "None") {
                this.rebalanceRegionalWeights(newSlot);
            }
            this.commitState();
            if (this.node.rebuildDomRows) this.node.rebuildDomRows();
            if (this.node.recalculateSize) this.node.recalculateSize();
            if (this.modalElement && this.modalElement.isConnected) {
                this.renderActiveTabContent();
            }
        }

        async updateSlotModel(stackType, slotIndex, newLoraName) {
            const targetArray = this.getLorasByStackType(stackType);
            if (slotIndex < 0 || slotIndex >= targetArray.length) return;
            const slot = targetArray[slotIndex];
            const prevLoraName = slot.name;
            const prevSlotId = slot.id;
            const fileChanged = prevLoraName !== newLoraName;

            // 1. Synchronously wipe all stale trigger and metadata fields BEFORE fetching new metadata
            resetSlotMetadataAndTriggers(slot, stackType);
            slot.name = newLoraName;

            // 2. Mint a fresh unique slot.id whenever the LoRA file changes and record replaced ID + filename
            if (fileChanged) {
                const nextSlotId = this.mintSlotId(stackType);
                slot.id = nextSlotId;
                if (prevSlotId) {
                    this.recordRemovedSlotId(prevSlotId);
                    if (newLoraName && newLoraName !== "None") {
                        this.recordReplacedSlot(prevSlotId, nextSlotId);
                    }
                    if (this.activeTab === `lora_${prevSlotId}`) {
                        this.activeTab = `lora_${nextSlotId}`;
                    }
                }
                if (prevLoraName && prevLoraName !== "None") {
                    this.recordRemovedLoraFile(prevLoraName);
                }
            }

            const expectedSlotId = slot.id;
            const activeArch = this.resolveActiveArchitecture();
            const isRegionalUnetCap = stackType === "regional" && isUnetSdxlCapFamily(activeArch);
            if (newLoraName !== "None") {
                slot.metadata_tier = "Pending";
                const meta = await fetchLoraMetadata(newLoraName, false, this.state.civitai_provider);
                // Guard against concurrent overwrite while async metadata fetch was in flight
                if (slot.id !== expectedSlotId || slot.name !== newLoraName) return;
                if (meta) {
                    applyLoraMetadataToSlot(slot, meta, "Local Disk", { applyRecommendedWeight: !isRegionalUnetCap });
                    seedStackSlotTriggers(slot, stackType);
                } else {
                    slot.metadata_tier = "None";
                }
                if (stackType === "regional") {
                    this.rebalanceRegionalWeights(slot);
                }
            } else {
                slot.metadata_tier = "None";
                if (stackType === "regional") {
                    this.rebalanceRegionalWeights();
                }
            }

            this.commitState();
            if (this.node.rebuildDomRows) this.node.rebuildDomRows();
            if (this.modalElement && this.modalElement.isConnected) {
                this.renderActiveTabContent();
            }
        }

        removeLoraSlot(stackType, index) {
            const targetArray = this.getLorasByStackType(stackType);
            if (index >= 0 && index < targetArray.length) {
                const removedSlot = targetArray[index];
                targetArray.splice(index, 1);
                if (removedSlot?.id) {
                    this.recordRemovedSlotId(removedSlot.id);
                }
                if (removedSlot?.name && removedSlot.name !== "None") {
                    this.recordRemovedLoraFile(removedSlot.name);
                }
                if (stackType === "regional") {
                    this.rebalanceRegionalWeights();
                }
                this.commitState();
                if (this.node.rebuildDomRows) this.node.rebuildDomRows();
                if (this.node.recalculateSize) this.node.recalculateSize();
                if (this.modalElement && this.modalElement.isConnected) {
                    this.renderActiveTabContent();
                }
            }
        }

        findCoreByNodeId(nodeId) {
            if (nodeId === undefined || nodeId === null) return null;
            const targetIdStr = String(nodeId);
            if (this.node && String(this.node.id) === targetIdStr) {
                return this;
            }
            for (const core of _loraToolboxCores) {
                if (core?.node && String(core.node.id) === targetIdStr) {
                    return core;
                }
            }
            const graphNodes = this.node?.graph?._nodes || this.app?.graph?._nodes || app?.graph?._nodes || [];
            const matchNode = graphNodes.find(n => n && String(n.id) === targetIdStr && n.loraCore);
            return matchNode?.loraCore || null;
        }

        _markGraphAndNodeDirty() {
            if (typeof this.node?.setDirtyCanvas === "function") {
                this.node.setDirtyCanvas(true, true);
            }
            if (typeof this.app?.canvas?.setDirty === "function") {
                this.app.canvas.setDirty(true, true);
            } else if (typeof app?.canvas?.setDirty === "function") {
                app.canvas.setDirty(true, true);
            }
        }

        _refreshUiAfterSlotMutation() {
            if (typeof this.node?.rebuildDomRows === "function") {
                this.node.rebuildDomRows();
            }
            if (typeof this.node?.recalculateSize === "function") {
                this.node.recalculateSize();
            }
            if (typeof this._updateModalArchBadge === "function") {
                this._updateModalArchBadge();
            }
            if (this.modalElement && this.modalElement.isConnected) {
                this.renderActiveTabContent();
            }
            this._markGraphAndNodeDirty();
        }

        reorderSlotInStack(stackType, fromIndex, toIndex) {
            const stackArr = this.getLorasByStackType(stackType);
            if (!Array.isArray(stackArr) || stackArr.length < 2) return false;
            if (fromIndex < 0 || fromIndex >= stackArr.length) return false;
            const clampedTo = Math.max(0, Math.min(toIndex, stackArr.length - 1));
            if (fromIndex === clampedTo) return false;

            const [moved] = stackArr.splice(fromIndex, 1);
            stackArr.splice(clampedTo, 0, moved);
            this.commitState();
            this._refreshUiAfterSlotMutation();
            return true;
        }

        resetSlotAt(stackType, slotIndex, { commit = true, expectedSlotId = null, expectedLoraName = null } = {}) {
            const stackArr = this.getLorasByStackType(stackType);
            if (!Array.isArray(stackArr) || slotIndex < 0 || slotIndex >= stackArr.length) return false;

            let resolvedIdx = slotIndex;
            const candidate = stackArr[resolvedIdx];
            const idMatches = !expectedSlotId || (candidate && candidate.id === expectedSlotId);
            const nameMatches = !expectedLoraName || (candidate && candidate.name === expectedLoraName);
            if (!idMatches || !nameMatches) {
                const fallbackIdx = stackArr.findIndex(s =>
                    s && ((expectedSlotId && s.id === expectedSlotId) || (expectedLoraName && s.name === expectedLoraName))
                );
                if (fallbackIdx === -1) return false;
                resolvedIdx = fallbackIdx;
            }

            const slot = stackArr[resolvedIdx];
            if (!slot) return false;

            const prevSlotId = slot.id;
            const prevLoraName = slot.name;

            resetLoraSlotToEmpty(slot, stackType, (st) => this.mintSlotId(st));

            if (prevSlotId) {
                this.recordRemovedSlotId(prevSlotId);
                if (this.activeTab === `lora_${prevSlotId}`) {
                    this.activeTab = "overview";
                }
            }
            if (prevLoraName && prevLoraName !== "None") {
                this.recordRemovedLoraFile(prevLoraName);
            }

            if (stackType === "regional") {
                this.rebalanceRegionalWeights();
            }

            if (commit) {
                this.commitState();
                this._refreshUiAfterSlotMutation();
            }
            return true;
        }

        receiveSlotDrop(payload, dropTarget, options = {}) {
            if (!payload || !payload.slotData || !payload.slotData.name || payload.slotData.name === "None") {
                return false;
            }
            const validStacks = ["global", "regional", "detailer"];
            const targetStack = validStacks.includes(dropTarget?.targetStack) ? dropTarget.targetStack : "global";
            const targetIndex = Number.isInteger(dropTarget?.targetIndex) ? dropTarget.targetIndex : null;
            const dropPosition = dropTarget?.dropPosition || "into";
            const isCopy = Boolean(options?.copy);

            const sourceNodeId = payload.sourceNodeId;
            const sourceStack = validStacks.includes(payload.sourceStack) ? payload.sourceStack : "global";
            const sourceIndex = Number.isInteger(payload.sourceIndex) ? payload.sourceIndex : -1;
            const sourceSlotId = payload.sourceSlotId || payload.slotData?.id || null;
            const isSameNode = sourceNodeId !== undefined && sourceNodeId !== null
                && String(sourceNodeId) === String(this.node?.id);

            // Case 1: Same Node, Same Stack (Reorder without Ctrl/Meta)
            if (isSameNode && sourceStack === targetStack && !isCopy) {
                const stackArr = this.getLorasByStackType(targetStack);
                if (!Array.isArray(stackArr) || sourceIndex < 0 || sourceIndex >= stackArr.length) return false;
                if (targetIndex === null || targetIndex < 0 || targetIndex >= stackArr.length) return false;
                let destIdx = targetIndex;
                if (dropPosition === "before") {
                    destIdx = sourceIndex < targetIndex ? targetIndex - 1 : targetIndex;
                } else if (dropPosition === "after") {
                    destIdx = sourceIndex < targetIndex ? targetIndex : targetIndex + 1;
                }
                destIdx = Math.max(0, Math.min(destIdx, stackArr.length - 1));
                if (destIdx === sourceIndex) return false;
                return this.reorderSlotInStack(targetStack, sourceIndex, destIdx);
            }

            // Case 2 & 3: Clone, Intra-Node Cross-Stack, or Cross-Node Transfer
            const targetArr = this.getLorasByStackType(targetStack);
            if (!Array.isArray(targetArr)) return false;

            const incomingSlot = hydrateDroppedLoraSlot(
                payload.slotData,
                targetStack,
                (st) => this.mintSlotId(st)
            );

            if (targetIndex !== null && targetIndex >= 0 && targetIndex < targetArr.length) {
                const existingTarget = targetArr[targetIndex];
                const targetIsEmpty = !existingTarget || !existingTarget.name || existingTarget.name === "None";
                if (targetIsEmpty) {
                    targetArr[targetIndex] = incomingSlot;
                } else if (dropPosition === "after") {
                    targetArr.splice(targetIndex + 1, 0, incomingSlot);
                } else {
                    targetArr.splice(targetIndex, 0, incomingSlot);
                }
            } else {
                const firstOpenIdx = targetArr.findIndex(s => !s || !s.name || s.name === "None");
                if (firstOpenIdx !== -1) {
                    targetArr[firstOpenIdx] = incomingSlot;
                } else {
                    targetArr.push(incomingSlot);
                }
            }

            if (!isCopy && sourceIndex >= 0) {
                if (isSameNode) {
                    if (sourceStack !== targetStack) {
                        const prevTabWasSource = sourceSlotId && this.activeTab === `lora_${sourceSlotId}`;
                        this.resetSlotAt(sourceStack, sourceIndex, {
                            commit: false,
                            expectedSlotId: sourceSlotId,
                            expectedLoraName: payload.slotData.name
                        });
                        if (prevTabWasSource) this.activeTab = `lora_${incomingSlot.id}`;
                    }
                } else {
                    const sourceCore = this.findCoreByNodeId(sourceNodeId);
                    if (sourceCore && sourceCore !== this) {
                        sourceCore.resetSlotAt(sourceStack, sourceIndex, {
                            commit: true,
                            expectedSlotId: sourceSlotId,
                            expectedLoraName: payload.slotData.name
                        });
                    }
                }
            }

            this.state.target_model = this.resolveActiveArchitecture();
            if (targetStack === "regional" || sourceStack === "regional") {
                this.rebalanceRegionalWeights(targetStack === "regional" ? incomingSlot : null);
            }
            this.commitState();
            this._refreshUiAfterSlotMutation();

            rehydrateSlotMetadataIfNeeded(incomingSlot, targetStack, this.state.civitai_provider)
                .then((updated) => {
                    if (updated) {
                        this.commitState();
                        this._refreshUiAfterSlotMutation();
                    }
                })
                .catch(() => { });

            return true;
        }

        formatArchBadgeLabel(archKey) { return formatArchBadgeLabel(archKey); }
        mountModal(initialTab = "overview") { return mountLoraModal(this, initialTab); }
        rebuildSidebarTabs(chassis) { return rebuildLoraSidebarTabs(this, chassis); }
        renderActiveTabContent(stageEl) { return renderLoraActiveTabContent(this, stageEl); }
        renderOverviewTab(container) { return renderLoraOverviewTab(this, container); }
        renderDedicatedLoraTab(container, slot, stackTypeOrRegional = "global") {
            return renderDedicatedLoraInspectorTab(this, container, slot, stackTypeOrRegional);
        }
    }

    function configureLoraChassis(node) {
        if (!node) return;
        suppressDomManifest(node, ["deck_config"]);

        configureStandardChassis(node, {
            id: "ssg_lora_toolbox_launcher_btn",
            label: "⚙ Advanced Settings",
            onClick: () => {
                if (node.loraCore) node.loraCore.mountModal("overview");
            }
        }, CHASSIS_MIN_WIDTH_STANDARD);

        const countLoadedSlots = (list) => (
            Array.isArray(list) ? list.filter(s => s && s.name && s.name !== "None").length : 0
        );

        node.getHUDModeBadge = () => {
            const activeSlot = node.loraCore?.state?.active_slot || "A";
            const badges = [];
            const flags = (typeof node._ssgGetStackSectionFlags === "function")
                ? node._ssgGetStackSectionFlags()
                : null;

            const pushStackPill = (key, letter, label, isVisible, isDimmed, list) => {
                if (!isVisible) return;
                const palette = SSG_STACK_COLORS[key];
                const count = countLoadedSlots(list);
                const stateNote = isDimmed ? " (off-bus / dimmed)" : "";
                badges.push({
                    type: "toggle",
                    text: `${letter}${count}`,
                    color: isDimmed ? palette.dimHex : palette.hex,
                    bgColor: isDimmed ? palette.dimBg : palette.bannerBg,
                    title: `${label} LoRAs: ${count}${stateNote}. Click to configure.`,
                    onToggle: () => {
                        if (node.loraCore) node.loraCore.mountModal("overview");
                    }
                });
            };

            if (flags) {
                pushStackPill("global", "G", "Global", flags.showGlobal, flags.globalDimmed, flags.gLoras);
                pushStackPill("regional", "R", "Regional", flags.showRegional, flags.regionalDimmed, flags.rLoras);
                pushStackPill("detailer", "D", "Detailer", flags.showDetailer, flags.detailerDimmed, flags.dLoras);
            }

            const handleBankCycle = () => {
                if (node.loraCore) {
                    const slots = ["A", "B", "C", "D", "E"];
                    const curIdx = slots.indexOf(node.loraCore.state.active_slot || "A");
                    const nextSlot = slots[(curIdx + 1) % slots.length];
                    node.loraCore.switchSlot(nextSlot);
                }
            };
            badges.push({
                type: "cycle",
                text: activeSlot,
                color: SSG_COLOR_ICE_BLUE,
                bgColor: "rgba(56, 189, 248, 0.15)",
                title: `Active LoRA Stack Bank [${activeSlot}]. Click to cycle A-E.`,
                onCycle: handleBankCycle,
                onToggle: handleBankCycle,
                onClick: handleBankCycle
            });
            return badges;
        };

        const reorderWidgets = () => {
            if (!Array.isArray(node.widgets)) return;
            const sockW = node.widgets.find(w => w.name === "target_socket");
            const btnW = node.widgets.find(w => w.ssg_id === "ssg_lora_toolbox_launcher_btn" || w.ssg_id === "ssg_bolt_ons_launcher_btn" || w.ssg_id === "ssg_lora_launcher_btn");
            const stackW = node.widgets.find(w => w.name === "ssg_deck_widget");
            const coreSet = new Set([sockW, btnW, stackW]);
            const hiddenWidgets = node.widgets.filter(w => !coreSet.has(w));
            node.widgets = [sockW, btnW, stackW, ...hiddenWidgets].filter(Boolean);
        };
        reorderWidgets();

        const computeStackSectionFlags = (core) => {
            const gLoras = core?.getGlobalLoras?.() || [];
            const rLoras = core?.getRegionalLoras?.() || [];
            const dLoras = core?.getDetailerLoras?.() || [];
            const globalVis = core?.getGlobalSectionVisibility?.() || { visible: false, dimmed: false };
            const regionalVis = core?.getRegionalSectionVisibility?.() || { visible: false, dimmed: false };
            const detailerVis = core?.getDetailerSectionVisibility?.() || { visible: false, dimmed: false };

            const showGlobal = Boolean(globalVis.visible || gLoras.length > 0);
            const showRegional = Boolean(regionalVis.visible || rLoras.length > 0);
            const showDetailer = Boolean(detailerVis.visible || dLoras.length > 0);

            const globalDimmed = Boolean(globalVis.dimmed || (!globalVis.visible && gLoras.length > 0));
            const regionalDimmed = Boolean(regionalVis.dimmed || (!regionalVis.visible && rLoras.length > 0));
            const detailerDimmed = Boolean(detailerVis.dimmed || (!detailerVis.visible && dLoras.length > 0));

            return {
                gLoras,
                rLoras,
                dLoras,
                globalVis,
                regionalVis,
                detailerVis,
                showGlobal,
                showRegional,
                showDetailer,
                globalDimmed,
                regionalDimmed,
                detailerDimmed,
                isEmptyNoSampler: !showGlobal && !showRegional && !showDetailer
            };
        };
        node._ssgGetStackSectionFlags = () => computeStackSectionFlags(node.loraCore);

        node.computeDeckHeight = () => {
            const flags = computeStackSectionFlags(node.loraCore);
            if (flags.isEmptyNoSampler) {
                return 28 + 12;
            }

            let height = 0;

            if (flags.showGlobal) {
                height += 26 + (flags.gLoras.length * 27) + 28 + 12;
            }

            if (flags.showRegional) {
                height += 26 + (flags.rLoras.length * 27) + 28 + 16;
            }

            if (flags.showDetailer) {
                height += 26 + (flags.dLoras.length * 27) + 28 + 16;
            }

            return height;
        };

        node.getRequiredChassisWidth = () => {
            const arch = node.loraCore?.resolveActiveArchitecture() || "unfiltered";
            const spec = arch === "unfiltered" ? null : getTaxonomySpec(arch);
            const lKey = (spec?.target_lora_key || arch || "").toLowerCase();
            const isLtxMulti = arch !== "unfiltered"
                && (lKey === "ltxv" || arch.toLowerCase().includes("ltx"))
                && !Boolean(node.loraCore?.state?.force_single_strength);
            return isLtxMulti ? (CHASSIS_MIN_WIDTH_STANDARD + 192) : CHASSIS_MIN_WIDTH_STANDARD;
        };

        node.recalculateSize = () => {
            const widgetH = node.computeDeckHeight();
            const totalH = 34 + 28 + widgetH + 34;
            const minWidth = node.getRequiredChassisWidth ? node.getRequiredChassisWidth() : CHASSIS_MIN_WIDTH_STANDARD;
            const currentWidth = (node.size && node.size[0]) ? node.size[0] : minWidth;
            const targetWidth = (minWidth > CHASSIS_MIN_WIDTH_STANDARD) ? Math.max(minWidth, currentWidth) : CHASSIS_MIN_WIDTH_STANDARD;
            node.size = [targetWidth, totalH];
            if (typeof node.setSize === "function") {
                node.setSize([targetWidth, totalH]);
            }
            if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        };

        node.computeSize = function () {
            const widgetH = node.computeDeckHeight ? node.computeDeckHeight() : 120;
            const totalH = 34 + 28 + widgetH + 34;
            const minWidth = node.getRequiredChassisWidth ? node.getRequiredChassisWidth() : CHASSIS_MIN_WIDTH_STANDARD;
            return [minWidth, totalH];
        };

        node.updateChassisFace = () => {
            node.recalculateSize();
        };

        const origOnDrawForeground = node.onDrawForeground;
        node.onDrawForeground = function (ctx) {
            if (origOnDrawForeground) origOnDrawForeground.apply(this, arguments);
            if (isCanvasHydrating(node)) return;
            const activeArch = node.loraCore?.resolveActiveArchitecture?.() || "unfiltered";
            const activeLane = node.loraCore?.getBusLane?.() ?? 1;
            const flags = computeStackSectionFlags(node.loraCore);
            const gCount = flags.gLoras.length;
            const rCount = flags.rLoras.length;
            const dCount = flags.dLoras.length;
            const globVisCode = flags.globalVis.visible ? (flags.globalVis.dimmed ? 2 : 1) : 0;
            const regVisCode = flags.regionalVis.visible ? (flags.regionalVis.dimmed ? 2 : 1) : 0;
            const detVisCode = flags.detailerVis.visible ? (flags.detailerVis.dimmed ? 2 : 1) : 0;
            const curStateSignature = `${activeArch}_L${activeLane}_${node.loraCore?.state?.active_slot}_g${gCount}_r${rCount}_d${dCount}_gv${globVisCode}_rv${regVisCode}_dv${detVisCode}`;

            if (node._lastBusStateSignature !== curStateSignature) {
                node._lastBusStateSignature = curStateSignature;
                if (node.loraCore) node.loraCore.syncBusLaneToConfig();
                if (node.rebuildDomRows) node.rebuildDomRows();
                node.updateChassisFace();
            }
        };

        const origOnConnectionsChange = node.onConnectionsChange;
        node.onConnectionsChange = function (type, index, isConnected, link_info) {
            if (origOnConnectionsChange) origOnConnectionsChange.apply(this, arguments);
            if (node.rebuildDomRows) node.rebuildDomRows();
            node.updateChassisFace();
        };

        const origRefresh = node._ssgRefreshSocketDropdown;
        node._ssgRefreshSocketDropdown = function () {
            if (origRefresh) origRefresh.apply(this, arguments);
            if (node.loraCore) node.loraCore.syncBusLaneToConfig();
            node.updateChassisFace();
        };

        const sockWidget = node.widgets?.find(w => w.name === "target_socket");
        if (sockWidget && !sockWidget._ssgLoraTargetHooked) {
            const origSockCb = sockWidget.callback;
            sockWidget.callback = function (val) {
                if (origSockCb) origSockCb.apply(this, arguments);
                node.properties = node.properties || {};
                node.properties.target_socket = val;
                if (node.loraCore) {
                    node.loraCore.syncBusLaneToConfig(true);
                    node.loraCore.broadcastLoraBridge();
                    if (typeof node.loraCore._updateModalArchBadge === "function") {
                        node.loraCore._updateModalArchBadge();
                    }
                }
                if (node.rebuildDomRows) node.rebuildDomRows();
                node.updateChassisFace();
            };
            sockWidget._ssgLoraTargetHooked = true;
        }

        node.updateChassisFace();
    }

    app.registerExtension({
        name: "SSG.LoraToolbox.Deck",
        async setup() {
            hydrateLoraVariantMap();
            hydrateLoraWeightOverrides();
        },
        async nodeCreated(node) {
            if (node.comfyClass !== "SSGLoraToolbox") return;
            try {
                injectLoraDeckStyles();
                node.loraCore = new SSGLoraDeckCore(node, app);
                suppressDomManifest(node, ["deck_config"]);

                const container = document.createElement("div");
                container.className = "ssg-dom-container";
                container.addEventListener("wheel", (e) => {
                    e.preventDefault();
                    const cv = app.canvas?.canvas || document.querySelector("canvas");
                    if (cv) cv.dispatchEvent(new WheelEvent("wheel", e));
                }, { passive: false });

                node.rebuildDomRows = () => {
                    container.innerHTML = "";

                    const flags = (typeof node._ssgGetStackSectionFlags === "function")
                        ? node._ssgGetStackSectionFlags()
                        : (() => {
                            const gLoras = node.loraCore?.getGlobalLoras?.() || [];
                            const rLoras = node.loraCore?.getRegionalLoras?.() || [];
                            const dLoras = node.loraCore?.getDetailerLoras?.() || [];
                            const globalVis = node.loraCore?.getGlobalSectionVisibility?.() || { visible: false, dimmed: false };
                            const regionalVis = node.loraCore?.getRegionalSectionVisibility?.() || { visible: false, dimmed: false };
                            const detailerVis = node.loraCore?.getDetailerSectionVisibility?.() || { visible: false, dimmed: false };
                            const showGlobal = Boolean(globalVis.visible || gLoras.length > 0);
                            const showRegional = Boolean(regionalVis.visible || rLoras.length > 0);
                            const showDetailer = Boolean(detailerVis.visible || dLoras.length > 0);
                            return {
                                showGlobal,
                                showRegional,
                                showDetailer,
                                globalDimmed: Boolean(globalVis.dimmed || (!globalVis.visible && gLoras.length > 0)),
                                regionalDimmed: Boolean(regionalVis.dimmed || (!regionalVis.visible && rLoras.length > 0)),
                                detailerDimmed: Boolean(detailerVis.dimmed || (!detailerVis.visible && dLoras.length > 0)),
                                isEmptyNoSampler: !showGlobal && !showRegional && !showDetailer
                            };
                        })();

                    if (flags.isEmptyNoSampler) {
                        const emptyBox = document.createElement("div");
                        emptyBox.className = "ssg-stack-section ssg-no-sampler-banner";
                        emptyBox.style.cssText = "border: 1px solid rgba(239, 68, 68, 0.38) !important; background: rgba(127, 29, 29, 0.18) !important; border-radius: 4px !important; padding: 3px !important;";

                        const emptyHeader = document.createElement("div");
                        emptyHeader.className = "ssg-dom-header";
                        emptyHeader.style.cssText = "display: flex !important; align-items: center !important; justify-content: center !important; height: 20px !important; padding: 0 4px !important; border-bottom: none !important; margin-bottom: 0 !important;";

                        const emptyBadge = document.createElement("span");
                        emptyBadge.className = "ssg-section-banner ssg-banner-no-sampler";
                        emptyBadge.textContent = "NO SAMPLER FOUND";
                        emptyBadge.title = "Add an SSG Hold My Beer, SSG Lip Service, SSG Catfishin', or KSampler node on this lane/graph to enable LoRA stacks.";
                        emptyBadge.style.cssText = "color: #F87171 !important; background: rgba(239, 68, 68, 0.12) !important; border: 1px solid rgba(239, 68, 68, 0.35) !important;";

                        emptyHeader.appendChild(emptyBadge);
                        emptyBox.appendChild(emptyHeader);
                        container.appendChild(emptyBox);
                        return;
                    }

                    if (flags.showGlobal) {
                        const globalSection = buildLoraStackSection(node, "global", true, false, flags.globalDimmed);
                        container.appendChild(globalSection);
                    }

                    if (flags.showRegional) {
                        const regionalSection = buildLoraStackSection(node, "regional", true, false, flags.regionalDimmed);
                        container.appendChild(regionalSection);
                    }

                    if (flags.showDetailer) {
                        const detailerSection = buildLoraStackSection(node, "detailer", true, false, flags.detailerDimmed);
                        container.appendChild(detailerSection);
                    }

                    const gCount = (flags.gLoras || []).filter(s => s && s.name && s.name !== "None").length;
                    const rCount = (flags.rLoras || []).filter(s => s && s.name && s.name !== "None").length;
                    const dCount = (flags.dLoras || []).filter(s => s && s.name && s.name !== "None").length;
                    const activeBank = node.loraCore?.state?.active_slot || "A";
                    const hudSig = `${flags.showGlobal ? 1 : 0}:${flags.globalDimmed ? 1 : 0}:${gCount}|${flags.showRegional ? 1 : 0}:${flags.regionalDimmed ? 1 : 0}:${rCount}|${flags.showDetailer ? 1 : 0}:${flags.detailerDimmed ? 1 : 0}:${dCount}|${activeBank}`;
                    if (node._ssgLastHudPillSig !== hudSig) {
                        node._ssgLastHudPillSig = hudSig;
                        if (typeof window.SSG_updateHUDState === "function") {
                            window.SSG_updateHUDState(app);
                        }
                    }
                };

                const domWidget = node.addDOMWidget("ssg_deck_widget", "custom", container, {
                    hideOnZoom: false,
                    serialize: false,
                    getValue: () => JSON.stringify(node.loraCore?.state || {}),
                    setValue: (v) => {
                        if (v && node.loraCore) {
                            try {
                                node.loraCore.state = node.loraCore.loadState();
                                node.rebuildDomRows();
                            } catch (_) { }
                        }
                    }
                });

                domWidget.computeSize = function () {
                    const minWidth = node.getRequiredChassisWidth ? node.getRequiredChassisWidth() : CHASSIS_MIN_WIDTH_STANDARD;
                    return [minWidth, node.computeDeckHeight ? node.computeDeckHeight() : 120];
                };

                configureLoraChassis(node);
                node._ssgFactoryReset = () => {
                    if (!node.loraCore) return;
                    const core = node.loraCore;
                    const bank = core.getActiveBank();
                    const clearedSlots = [
                        ...(bank.global_loras || []),
                        ...(bank.regional_loras || []),
                        ...(bank.detailer_loras || [])
                    ];
                    bank.global_loras.length = 0;
                    bank.regional_loras.length = 0;
                    bank.detailer_loras.length = 0;
                    clearedSlots.forEach(s => {
                        if (s?.id && typeof core.recordRemovedSlotId === "function") {
                            core.recordRemovedSlotId(s.id);
                        }
                        if (s?.name && s.name !== "None" && typeof core.recordRemovedLoraFile === "function") {
                            core.recordRemovedLoraFile(s.name);
                        }
                    });
                    core.state.master_strength = 1.0;
                    core.state.arch_override = "AUTO";
                    core.state.target_model = "unfiltered";
                    core.state.force_single_strength = false;
                    core.state.dispatch_mode = "auto";
                    core.commitState();
                    node.rebuildDomRows?.();
                    node.recalculateSize?.();
                    node.updateChassisFace?.();
                    node.setDirtyCanvas?.(true, true);
                };
                node._ssgMatrixReset = async () => {
                    if (!node.loraCore) return;
                    node.loraCore.commitState();
                    node.rebuildDomRows?.();
                    node.recalculateSize?.();
                    node.updateChassisFace?.();
                    node.setDirtyCanvas?.(true, true);
                };
                if (node.loraCore) {
                    _loraToolboxCores.add(node.loraCore);
                    ensureGlobalLoraSyncListeners();
                    node.loraCore.syncBusLaneToConfig();
                }
                if (!isCanvasHydrating(node)) {
                    node.rebuildDomRows();
                    node.recalculateSize();
                }

                const origOnConfigure = node.onConfigure;
                node.onConfigure = function () {
                    if (origOnConfigure) origOnConfigure.apply(this, arguments);
                    if (this.loraCore) {
                        this.loraCore.state = this.loraCore.loadState();
                        this.loraCore.syncBusLaneToConfig();
                        if (!isCanvasHydrating(this)) {
                            this.loraCore.broadcastLoraBridge();
                            this.rebuildDomRows();
                        }
                    }
                    configureLoraChassis(this);
                };

                const origOnRemoved = node.onRemoved;
                node.onRemoved = function () {
                    closeQuickHud();
                    closeSearchableMenu();
                    if (node.loraCore) {
                        _loraToolboxCores.delete(node.loraCore);
                    }
                    if (node.loraCore?.disposeBusSubscription) {
                        node.loraCore.disposeBusSubscription();
                    } else if (node.loraCore?.busUnsubscribe) {
                        node.loraCore.busUnsubscribe();
                        node.loraCore.busUnsubscribe = null;
                    }
                    clearOwnedBusEntries(node, null);
                    if (origOnRemoved) origOnRemoved.apply(this, arguments);
                };
            } catch (err) {
                console.error("[SSG LoRA Toolbox] Initialization fault in nodeCreated:", err);
            }
        },
        async loadedGraphNode(node) {
            if (node.comfyClass === "SSGLoraToolbox") {
                suppressDomManifest(node, ["deck_config"]);
                if (node.loraCore) {
                    _loraToolboxCores.add(node.loraCore);
                    ensureGlobalLoraSyncListeners();
                    node.loraCore.state = node.loraCore.loadState();
                    node.loraCore.syncBusLaneToConfig();
                    if (!isCanvasHydrating(node)) {
                        node.loraCore.broadcastLoraBridge();
                        if (node.rebuildDomRows) node.rebuildDomRows();
                    }
                }
                configureLoraChassis(node);
            }
        }
    });
})();
