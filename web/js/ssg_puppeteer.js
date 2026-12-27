// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_puppeteer.js
// Status: V4 Chassis Integration, Standalone Model Wire Detection, 3-Column Studio Modal (300px / 1fr / 260px), 6-Box Two-Way Lip Service Mirroring, Dual Pose Thumbnail Library + Photo Auto-Conversion, and Union-Prioritized Multi-Slot ControlNet Layer Stacking.
// ==========================================================================

import { app } from "../../../scripts/app.js";
import {
    AW_BLUE,
    AW_EMERALD,
    suppressDomManifest,
    configureStandardChassis,
    createStandardChassis,
    applyLiteGraphGuard,
    createStackBankCockpit,
    hasActiveChildOverlay,
    openManualViewer,
    isNodeHardBypassed,
    clearHardBypassState,
    applyHardBypassVisualState
} from "./ssg_module_ui.js";
import {
    ensureModelMatrixLoaded,
    SSGBusEngine,
    getTaxonomySpec,
    sniffPhysicalModelWireThroughRouter,
    isEventForNodeCanvas,
    isCanvasHydrating
} from "./ssg_bus.js";
import {
    BOX_PALETTE,
    BOX_LABELS,
    DEPTH_OPTIONS,
    DEPTH_TO_ZINDEX,
    BANK_KEYS,
    TARGET_NODE_WIDTH,
    GUIDE_HORIZONS,
    clampPoseScale,
    clampPoseOffset,
    getBoxTransform,
    isBoxTransformed,
    resetBoxTransform,
    isCapGlobalEndActive,
    isImageRefLinked,
    hasActiveImageRefSlot,
    isHmbIngestActiveOnLane,
    selectClosestAspectForResolution,
    isBoxUsingSolidDepth,
    createDefaultBankPayload,
    ensureBanksInitialized,
    clampCoords,
    parseAspectRatioValue,
    aspectToTargetDims,
    formatStatusBannerState,
    injectPuppeteerStyles,
    isControlNetCompatibleWithScan,
    resolveAutoControlNetFromScan
} from "./engines/ssg_puppeteer_helpers.js";
import {
    renderLeftRail as renderLeftRailUI,
    renderPoseLibrary as renderPoseLibraryUI,
    renderRightRail as renderRightRailUI
} from "./engines/ssg_puppeteer_ui.js";

(function () {
    "use strict";

    function openPuppeteerManualInHudViewer() {
        openManualViewer("puppeteer", { title: "Puppeteer" });
    }

    function sniffPhysicalModelWireDetails(node) {
        const res = sniffPhysicalModelWireThroughRouter(node, app);
        return {
            family_key: res?.family_key || null,
            model_name: String(res?.model_name || "").trim()
        };
    }
    app.registerExtension({
        name: "SSG.Puppeteer",
        async beforeRegisterNodeDef(nodeType, nodeData) {
            if (nodeData.name !== "SSGPuppeteer") return;
            injectPuppeteerStyles();

            const onNodeCreated = nodeType.prototype.onNodeCreated;
            nodeType.prototype.onNodeCreated = function () {
                if (onNodeCreated) onNodeCreated.apply(this, arguments);

                const node = this;
                node.properties = node.properties || {};
                node.properties.target_socket = node.properties.target_socket || "None";
                ensureBanksInitialized(node);

                suppressDomManifest(node, ["deck_config", "bypass"]);

                configureStandardChassis(
                    node,
                    {
                        id: "ssg_puppeteer_settings_btn",
                        label: "⚙ Advanced Settings",
                        onClick: () => node.openPuppeteerModal()
                    },
                    TARGET_NODE_WIDTH
                );

                // ── Position 3 Unified Telemetry Banner ──
                if (!node._ssgPuppeteerBannerWidget) {
                    const statusBanner = document.createElement("div");
                    statusBanner.className = "ssg-puppeteer-status-banner";
                    statusBanner.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.55); background: #0A0D13; color: #00E5FF; box-shadow: 0 0 8px rgba(0, 229, 255, 0.26);";
                    statusBanner.textContent = "STAGE READY · 0 LAYERS";

                    const bannerW = node.addDOMWidget("ssg_puppeteer_status_banner", "custom", statusBanner, {
                        serialize: false,
                        hideOnZoom: false
                    });
                    if (bannerW) {
                        bannerW.computeSize = (width) => [width || TARGET_NODE_WIDTH, 38];
                        node._ssgPuppeteerBannerWidget = bannerW;
                    }
                    node._statusBanner = statusBanner;
                }

                // Clone Copycat's exact 380px Classic + Nodes 2.0 sizing math
                node.computeDeckHeight = () => {
                    return 385;
                };

                node.recalculateSize = function () {
                    const widgetH = node.computeDeckHeight();
                    const totalH = 34 + 28 + 38 + widgetH + 34;
                    node.size = [TARGET_NODE_WIDTH, totalH];
                    if (typeof node.setSize === "function") {
                        node.setSize([TARGET_NODE_WIDTH, totalH]);
                    }
                    if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
                };

                node.computeSize = function () {
                    const widgetH = this.computeDeckHeight ? this.computeDeckHeight() : 385;
                    const totalH = 34 + 28 + 38 + widgetH + 34;
                    return [TARGET_NODE_WIDTH, totalH];
                };

                for (const wName of ["master_strength", "ending_step"]) {
                    const w = node.widgets?.find(x => x.name === wName);
                    if (w && !w._pupWrapped) {
                        const origCb = w.callback;
                        w.callback = function () {
                            if (origCb) origCb.apply(this, arguments);
                            if (typeof node._refreshModalRightControls === "function") node._refreshModalRightControls();
                            node.onEngineStateSync();
                        };
                        w._pupWrapped = true;
                    }
                }

                node.isBypassed = function () {
                    const bypassW = this.widgets?.find(w => w.name === "bypass");
                    return Boolean(bypassW?.value) || isNodeHardBypassed(this);
                };

                node.setBypassed = function (val) {
                    const wasBypassed = this.isBypassed();
                    const next = Boolean(val);
                    const bypassW = this.widgets?.find(w => w.name === "bypass");
                    if (bypassW) {
                        bypassW.value = next;
                        if (bypassW.callback) bypassW.callback(next);
                    }
                    if (!next) {
                        clearHardBypassState(this);
                        if (wasBypassed && !isCanvasHydrating(this) && typeof this.applyPuppeteerAspectSync === "function") {
                            this.applyPuppeteerAspectSync("1:1", { clearFramingCombo: true, skipEngineSync: true });
                        }
                    }
                    if (typeof this.updateStatusBanner === "function") this.updateStatusBanner();
                    this.onEngineStateSync();
                    if (typeof this._refreshOpenStudioModal === "function") {
                        this._refreshOpenStudioModal(false);
                    }
                    if (typeof window.SSG_updateHUDState === "function") {
                        window.SSG_updateHUDState(app);
                    }
                    this.setDirtyCanvas(true, true);
                };

                node.getHUDModeBadge = function () {
                    const isBypassed = node.isBypassed();
                    const activeBankKey = node.properties.active_slot || "A";
                    return [
                        {
                            type: "toggle",
                            text: isBypassed ? "BYPASS" : "ACTIVE",
                            color: isBypassed ? "#F59E0B" : AW_EMERALD,
                            bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
                            title: isBypassed ? "Puppeteer Bypassed (Click to activate)" : "Toggle Puppeteer ControlNet Bypass",
                            onToggle: () => {
                                node.setBypassed(!node.isBypassed());
                            }
                        },
                        {
                            type: "cycle",
                            text: activeBankKey,
                            color: AW_BLUE,
                            bgColor: "rgba(0, 229, 255, 0.15)",
                            title: `Puppeteer Bank [${activeBankKey}] (Click to cycle A - E)`,
                            onCycle: () => {
                                const nextIdx = (BANK_KEYS.indexOf(activeBankKey) + 1) % BANK_KEYS.length;
                                node.switchBank(BANK_KEYS[nextIdx]);
                            }
                        }
                    ];
                };

                // 3-Row Thumbnail Grid (G widescreen + 1-3 + 4-6) cloned from Copycat
                const faceGrid = document.createElement("div");
                faceGrid.className = "ssg-pup-node-grid";
                node._faceGridTiles = [];

                for (let i = 0; i < 7; i++) {
                    const tile = document.createElement("div");
                    tile.className = "ssg-pup-node-tile";
                    if (i === 0) {
                        tile.classList.add("global");
                    }
                    tile.dataset.slot = i;
                    tile.title = i === 0 ? "Global Stage Pose (Click to edit)" : `Box ${i} Pose (Click to edit)`;
                    tile.addEventListener("click", (e) => {
                        e.stopPropagation();
                        node.openPuppeteerModal(i);
                    });
                    faceGrid.appendChild(tile);
                    node._faceGridTiles.push(tile);
                }

                const gridW = node.addDOMWidget("ssg_puppeteer_face_grid", "SSG Puppeteer Grid", faceGrid, {
                    serialize: false,
                    hideOnZoom: false,
                    getMinHeight: () => 385
                });
                if (gridW) {
                    gridW.computeSize = (width) => [width || TARGET_NODE_WIDTH, 385];
                }

                node._hookTargetSocketWidget = () => {
                    const sockW = node.widgets?.find(w => w.name === "target_socket");
                    if (sockW && !sockW._ssgPuppeteerTargetHooked) {
                        const origSockCb = sockW.callback;
                        sockW.callback = function (val) {
                            const prevSocket = node.properties?.target_socket;
                            const prevFamily = node._resolvedArchInfo?.familyKey;
                            const prevModelName = node._resolvedArchInfo?.modelName || "";
                            if (origSockCb) origSockCb.apply(this, arguments);
                            node.properties = node.properties || {};
                            node.properties.target_socket = val;
                            const nextInfo = node.sniffArchitecture();
                            const familyChanged = Boolean(prevFamily && prevFamily !== nextInfo.familyKey);
                            const modelChanged = Boolean(nextInfo.modelName && prevModelName !== nextInfo.modelName);
                            node.pullBoxesFromBus();
                            const isBoundChoice = Boolean(val && val !== "None" && val !== "Unbound" && val !== "No Sockets Available");
                            if (isBoundChoice && val !== prevSocket && nextInfo.isBound && !node.isBypassed() && !isCanvasHydrating(node)) {
                                node.applyPuppeteerAspectSync("1:1", { clearFramingCombo: true, skipEngineSync: true });
                            }
                            node.onEngineStateSync();
                            if (typeof node._refreshOpenStudioModal === "function") {
                                node._refreshOpenStudioModal(true, { familyChanged, modelChanged, forceSwap: familyChanged });
                            } else if (familyChanged || modelChanged || (isBoundChoice && val !== prevSocket)) {
                                node.syncControlNetForArch?.({ familyChanged, modelChanged, forceSwap: familyChanged });
                            }
                        };
                        sockW._ssgPuppeteerTargetHooked = true;
                    }
                };

                node.reorderWidgets = () => {
                    if (!Array.isArray(node.widgets)) return;
                    node._hookTargetSocketWidget?.();
                    const sockW = node.widgets.find(w => w.name === "target_socket");
                    const btnW = node.widgets.find(w => w.name === "ssg_puppeteer_settings_btn" || w.ssg_id === "ssg_puppeteer_settings_btn");
                    const bannerW = node.widgets.find(w => w.name === "ssg_puppeteer_status_banner");
                    const gridW = node.widgets.find(w => w.name === "ssg_puppeteer_face_grid");
                    const strW = node.widgets.find(w => w.name === "master_strength");
                    const endW = node.widgets.find(w => w.name === "ending_step");
                    const coreOrdered = [sockW, btnW, bannerW, gridW, strW, endW].filter(Boolean);
                    const coreSet = new Set(coreOrdered);
                    const hiddenWidgets = node.widgets.filter(w => !coreSet.has(w));
                    node.widgets = [...coreOrdered, ...hiddenWidgets];
                };

                node._busUnsub = SSGBusEngine.subscribeToBus(node, (signal, detail) => {
                    if (node._isPushingBoxes) return;
                    const src = detail?.source;
                    if (src && src !== "model_loader" && src !== "highway" && src !== "prompting" && src !== "initial_subscription" && src !== "canvas_hydrated") {
                        return;
                    }
                    const prevFamily = node._resolvedArchInfo?.familyKey;
                    const prevModelName = node._resolvedArchInfo?.modelName || "";
                    const nextInfo = node.sniffArchitecture(signal);
                    const familyChanged = Boolean(prevFamily && prevFamily !== nextInfo?.familyKey);
                    const modelChanged = Boolean(nextInfo?.modelName && prevModelName !== nextInfo.modelName);
                    if (src === "prompting" || src === "initial_subscription" || src === "canvas_hydrated") {
                        node.pullBoxesFromBus();
                    }
                    node.onEngineStateSync();
                    const needsCnSync = src === "model_loader" || familyChanged || modelChanged;
                    if (typeof node._refreshOpenStudioModal === "function") {
                        node._refreshOpenStudioModal(needsCnSync, { familyChanged, modelChanged, forceSwap: familyChanged });
                    } else if (needsCnSync || src === "initial_subscription" || src === "canvas_hydrated") {
                        node.syncControlNetForArch?.({ familyChanged, modelChanged, forceSwap: familyChanged });
                    }
                    if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
                });

                const onAspectUpdated = (e) => {
                    if (!isEventForNodeCanvas(node, e)) return;
                    if (isCanvasHydrating(node)) return;
                    if (node.isBypassed() || node._isSyncingAspectRatio) return;
                    if (e?.detail?.source === "puppeteer" && String(e?.detail?.origin_node_id) === String(node.id)) return;
                    const info = node.sniffArchitecture();
                    if (info.isBound && e?.detail?.lane === info.lane && e?.detail?.aspect_ratio) {
                        const nextRatio = String(e.detail.aspect_ratio).trim() || "1:1";
                        const activeBank = node.getActiveBank();
                        if (activeBank.aspect_ratio !== nextRatio) {
                            node._isSyncingAspectRatio = true;
                            try {
                                activeBank.aspect_ratio = nextRatio;
                                node.onEngineStateSync();
                                if (typeof node._refreshOpenStudioModal === "function") node._refreshOpenStudioModal(false);
                            } finally {
                                node._isSyncingAspectRatio = false;
                            }
                        }
                    }
                };
                node._puppeteerWindowListeners = [
                    ["ssg:aspect_ratio_updated", onAspectUpdated]
                ];
                for (const [evt, fn] of node._puppeteerWindowListeners) window.addEventListener(evt, fn);

                ensureModelMatrixLoaded().then(() => {
                    if (isCanvasHydrating(node)) return;
                    const info = node.sniffArchitecture();
                    node.pullBoxesFromBus();
                    if (info.sourceMode !== "default" && info.familyKey && info.familyKey !== "unfiltered") {
                        node.syncControlNetForArch?.({ familyChanged: false, modelChanged: false, forceSwap: false });
                    }
                    node.onEngineStateSync();
                });
                node._ssgFactoryReset = () => {
                    node.properties = node.properties || {};
                    const curKey = node.properties.active_slot || "A";
                    node.properties.bank_slots = node.properties.bank_slots || {};
                    node.properties.bank_slots[curKey] = createDefaultBankPayload(curKey);
                    node._lastScanData = null;
                    node._resolvedArchInfo = null;
                    node.onEngineStateSync?.();
                    node.pushBoxesToBus?.();
                    node.setDirtyCanvas?.(true, true);
                };
                node._ssgMatrixReset = async () => {
                    const curKey = node.properties?.active_slot || "A";
                    const slot = node.properties?.bank_slots?.[curKey];
                    if (slot && Array.isArray(slot.boxes)) {
                        slot.boxes.forEach(b => resetBoxTransform(b));
                    }
                    node._lastScanData = null;
                    node.sniffArchitecture?.();
                    node.onEngineStateSync?.();
                    node.pushBoxesToBus?.();
                    node.setDirtyCanvas?.(true, true);
                };
                node.reorderWidgets();
                if (!isCanvasHydrating(node)) {
                    node.onEngineStateSync();
                    node.recalculateSize();
                }
                const origOnConn = node.onConnectionsChange;
                node.onConnectionsChange = function () {
                    if (origOnConn) origOnConn.apply(this, arguments);
                    if (isCanvasHydrating(node)) return;
                    const bank = node.getActiveBank();
                    const prevFamily = node._resolvedArchInfo?.familyKey;
                    const prevModelName = node._resolvedArchInfo?.modelName || "";
                    const info = node.sniffArchitecture();
                    const familyChanged = Boolean(prevFamily && prevFamily !== info.familyKey);
                    const modelChanged = Boolean(info.modelName && prevModelName !== info.modelName);
                    if (isImageRefLinked(node) && hasActiveImageRefSlot(bank) && (bank.image_ref_mode || "ratio_lock") === "ratio_lock") {
                        const inputRes = window.SSG_BUS?.channels?.[info.lane]?.input?.resolution;
                        const closest = selectClosestAspectForResolution(info.familyKey, inputRes);
                        if (closest && closest !== bank.aspect_ratio) {
                            node.applyPuppeteerAspectSync(closest, { clearFramingCombo: closest === "1:1", skipEngineSync: true });
                        }
                    }
                    node.onEngineStateSync();
                    if (typeof node._refreshOpenStudioModal === "function") {
                        node._refreshOpenStudioModal(familyChanged || modelChanged, { familyChanged, modelChanged, forceSwap: familyChanged });
                    } else if (familyChanged || modelChanged) {
                        node.syncControlNetForArch?.({ familyChanged, modelChanged, forceSwap: familyChanged });
                    }
                };
            };

            const origOnSerialize = nodeType.prototype.onSerialize;
            nodeType.prototype.onSerialize = function (o) {
                if (origOnSerialize) origOnSerialize.apply(this, arguments);
                ensureBanksInitialized(this);
                o.properties = o.properties || {};
                o.properties.active_slot = this.properties.active_slot || "A";
                o.properties.active_bank = o.properties.active_slot;
                o.properties.bank_slots = this.properties.bank_slots;
                o.properties.banks = this.properties.bank_slots;
                o.properties.pose_lib_show_nsfw = Boolean(this.properties.pose_lib_show_nsfw);
                o.properties.delete_staging_after_convert = Boolean(this.properties.delete_staging_after_convert);
            };

            const origOnConfigure = nodeType.prototype.onConfigure;
            nodeType.prototype.onConfigure = function () {
                if (origOnConfigure) origOnConfigure.apply(this, arguments);
                ensureBanksInitialized(this);
                const deckW = this.widgets?.find(w => w.name === "deck_config");
                if (deckW && typeof deckW.value === "string" && deckW.value.trim()) {
                    try {
                        const parsed = JSON.parse(deckW.value);
                        if (parsed && typeof parsed === "object") {
                            const restoredBank = parsed.active_slot || parsed.active_bank;
                            if (restoredBank && BANK_KEYS.includes(restoredBank)) {
                                this.properties.active_slot = restoredBank;
                                this.properties.active_bank = restoredBank;
                            }
                            if (parsed.banks && typeof parsed.banks === "object") {
                                this.properties.bank_slots = Object.assign(this.properties.bank_slots || {}, parsed.banks);
                                this.properties.banks = this.properties.bank_slots;
                            } else {
                                const b = this.getActiveBank();
                                if (Array.isArray(parsed.slots)) b.controlnet_slots = parsed.slots;
                                if (Array.isArray(parsed.boxes) && parsed.boxes.length > 0) b.boxes = parsed.boxes;
                                if (parsed.standalone_family) b.standalone_family = parsed.standalone_family;
                                if (parsed.aspect_ratio) b.aspect_ratio = parsed.aspect_ratio;
                                if (typeof parsed.lock_boxes === "boolean") b.lock_boxes = parsed.lock_boxes;
                            }
                        }
                    } catch (_) {}
                }
                ensureBanksInitialized(this);
                if (this.reorderWidgets) this.reorderWidgets();
                if (!isCanvasHydrating(this)) {
                    this.sniffArchitecture();
                    this.onEngineStateSync();
                    if (this.recalculateSize) this.recalculateSize();
                }
            };

            const onRemoved = nodeType.prototype.onRemoved;
            nodeType.prototype.onRemoved = function () {
                if (typeof this._busUnsub === "function") {
                    this._busUnsub();
                    this._busUnsub = null;
                }
                if (Array.isArray(this._puppeteerWindowListeners)) {
                    for (const [evt, fn] of this._puppeteerWindowListeners) {
                        window.removeEventListener(evt, fn);
                    }
                    this._puppeteerWindowListeners = [];
                }
                if (typeof this._cleanupPuppeteerModal === "function") {
                    this._cleanupPuppeteerModal();
                }
                const existingModal = document.querySelector(`.ssg-deck-backdrop[data-pup-node-id="${this.id}"]`);
                if (existingModal && existingModal.parentNode) {
                    existingModal.parentNode.removeChild(existingModal);
                }
                if (onRemoved) onRemoved.apply(this, arguments);
            };
            nodeType.prototype.getActiveBank = function () {
                ensureBanksInitialized(this);
                return this.properties.bank_slots[this.properties.active_slot || "A"];
            };

            nodeType.prototype.applyPuppeteerAspectSync = function (ratio, options = {}) {
                const node = this;
                const cleanRatio = String(ratio || "1:1").trim() || "1:1";
                const bank = node.getActiveBank();
                const info = node.sniffArchitecture();
                node._isSyncingAspectRatio = true;
                try {
                    bank.aspect_ratio = cleanRatio;
                    if (info.isBound) {
                        window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
                        window.SSG_BUS.channels[info.lane] = window.SSG_BUS.channels[info.lane] || {};
                        const ch = window.SSG_BUS.channels[info.lane];
                        ch.aspect_ratio = cleanRatio;
                        ch.optics = ch.optics || {};
                        ch.optics.aspect_ratio = cleanRatio;
                        if (ch.prompting && typeof ch.prompting === "object") {
                            ch.prompting.aspect_ratio = cleanRatio;
                        }
                        window.dispatchEvent(new CustomEvent("ssg:aspect_ratio_updated", {
                            detail: {
                                lane: info.lane,
                                aspect_ratio: cleanRatio,
                                source: "puppeteer",
                                origin_node_id: node.id,
                                clear_framing_combo: Boolean(options.clearFramingCombo || cleanRatio === "1:1")
                            }
                        }));
                    }
                    if (!options.skipEngineSync) {
                        node.onEngineStateSync();
                    }
                } finally {
                    node._isSyncingAspectRatio = false;
                }
            };

            nodeType.prototype.sniffArchitecture = function (signal = null) {
                const node = this;
                const sig = signal || SSGBusEngine.getHighwaySignal(node);
                const bank = node.getActiveBank();
                const isBound = Boolean(sig?.is_bound);
                const lane = isBound ? (sig.lane ?? 1) : 1;
                const wireDetails = sniffPhysicalModelWireDetails(node);
                const wireFamily = wireDetails.family_key;
                const manualChoice = String(bank.standalone_family || "AUTO").trim();

                let familyKey = "";
                let sourceMode = "default";
                let modelName = "";

                if (manualChoice.toLowerCase() === "unfiltered") {
                    familyKey = "unfiltered";
                    sourceMode = "unfiltered";
                } else if (isBound && !sig?.is_dormant && sig?.model_state && sig?.family_key && sig.family_key !== "UNKNOWN") {
                    familyKey = sig.family_key;
                    sourceMode = "bus";
                    modelName = String(sig?.model_name || "").trim();
                } else if (wireFamily) {
                    familyKey = wireFamily;
                    sourceMode = "wire";
                    modelName = String(wireDetails.model_name || "").trim();
                } else if (isBound && sig?.family_key && sig.family_key !== "UNKNOWN") {
                    familyKey = sig.family_key;
                    sourceMode = "bus";
                    modelName = String(sig?.model_name || "").trim();
                } else if (manualChoice && manualChoice.toUpperCase() !== "AUTO") {
                    familyKey = manualChoice.toLowerCase();
                    sourceMode = "manual";
                }

                if (modelName.toLowerCase() === "none") modelName = "";

                node._resolvedArchInfo = {
                    isBound,
                    lane,
                    familyKey,
                    wireFamily,
                    modelName,
                    sourceMode,
                    displayName: familyKey === "unfiltered"
                        ? "Unfiltered (All ControlNets)"
                        : (familyKey ? (getTaxonomySpec(familyKey)?.display_name || familyKey) : "NO MODEL")
                };
                return node._resolvedArchInfo;
            };

            nodeType.prototype.reconcileControlNetsForArch = function (scanData, options = {}) {
                const node = this;
                if (!scanData || typeof scanData !== "object") return false;
                if (scanData._noModel || scanData.sourceMode === "default") return false;
                const targetFam = String(scanData.family_key || "").trim().toLowerCase();
                if (!targetFam || targetFam === "none" || targetFam === "unknown" || targetFam === "unfiltered" || targetFam === "all") return false;
                const curInfo = node._resolvedArchInfo || node.sniffArchitecture?.();
                if (curInfo && (curInfo.sourceMode === "default" || !curInfo.familyKey || curInfo.familyKey === "none")) return false;
                const bank = node.getActiveBank();
                const slots = Array.isArray(bank?.controlnet_slots) ? bank.controlnet_slots : [];
                if (slots.length === 0) return false;

                const familyChanged = Boolean(options.familyChanged);
                const modelChanged = Boolean(options.modelChanged);
                const forceSwap = Boolean(options.forceSwap || familyChanged);
                const resolvedCn = resolveAutoControlNetFromScan(scanData);
                const recSource = String(scanData.recommended_source || "none").toLowerCase();

                let changed = false;
                for (const slot of slots) {
                    if (!slot || typeof slot !== "object") continue;
                    const curCn = String(slot.controlnet_name || "").trim();
                    const curCompat = curCn ? isControlNetCompatibleWithScan(curCn, scanData) : false;

                    if (!curCn) {
                        if (resolvedCn) {
                            slot.controlnet_name = resolvedCn;
                            changed = true;
                        }
                    } else if (!curCompat) {
                        if (slot.controlnet_name !== resolvedCn) {
                            slot.controlnet_name = resolvedCn;
                            changed = true;
                        }
                    } else if (forceSwap) {
                        if (slot.controlnet_name !== resolvedCn) {
                            slot.controlnet_name = resolvedCn;
                            changed = true;
                        }
                    } else if (modelChanged && recSource === "model_pairing" && resolvedCn && slot.controlnet_name !== resolvedCn) {
                        slot.controlnet_name = resolvedCn;
                        changed = true;
                    }
                }
                if (changed && !options.skipEngineSync) {
                    node.onEngineStateSync();
                }
                return changed;
            };

            nodeType.prototype.syncControlNetForArch = async function (options = {}) {
                const node = this;
                if (node.isBypassed?.() || isCanvasHydrating(node)) return null;
                const info = node.sniffArchitecture();
                const famKey = String(info?.familyKey || "").trim().toLowerCase();
                if (!info || info.sourceMode === "default" || !famKey || famKey === "none" || famKey === "unknown" || famKey === "unfiltered") {
                    node._lastScanData = null;
                    return null;
                }
                const seq = (node._cnScanSeq || 0) + 1;
                node._cnScanSeq = seq;
                try {
                    const params = new URLSearchParams({ family: famKey });
                    if (info.modelName) params.set("model", info.modelName);
                    const r = await fetch(`/ssg/puppeteer/scan_controlnets?${params.toString()}`);
                    if (!r.ok || seq !== node._cnScanSeq) return null;
                    const data = await r.json();
                    node._lastScanData = data;
                    node.reconcileControlNetsForArch(data, options);
                    return data;
                } catch (_) {
                    return null;
                }
            };

            nodeType.prototype.syncEndingStepDimState = function () {
                const node = this;
                const bank = node.getActiveBank();
                const capActive = isCapGlobalEndActive(bank);
                const endW = node.widgets?.find(w => w.name === "ending_step");
                if (endW) {
                    endW.disabled = !capActive;
                    if (endW.inputEl) {
                        endW.inputEl.disabled = !capActive;
                        endW.inputEl.style.opacity = capActive ? "1" : "0.4";
                        endW.inputEl.style.pointerEvents = capActive ? "auto" : "none";
                    }
                }
                if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
                return capActive;
            };

            nodeType.prototype.pullBoxesFromBus = function () {
                const node = this;
                const info = node.sniffArchitecture();
                if (!info.isBound) return false;
                const ch = window.SSG_BUS?.channels?.[info.lane];
                const prompting = ch?.prompting;
                if (!prompting) return false;

                const bank = node.getActiveBank();
                const refLocked = isImageRefLinked(node) && hasActiveImageRefSlot(bank) && (bank.image_ref_mode || "ratio_lock") === "ratio_lock";
                if (!refLocked && (prompting.aspect_ratio || ch.aspect_ratio)) {
                    bank.aspect_ratio = prompting.aspect_ratio || ch.aspect_ratio;
                }

                const busBoxes = Array.isArray(prompting.regional_boxes)
                    ? prompting.regional_boxes
                    : (Array.isArray(prompting.regional_manifest?.boxes) ? prompting.regional_manifest.boxes : null);
                if (!busBoxes) return false;
                if (bank.lock_boxes) return false;

                const existingById = new Map((bank.boxes || []).map(b => [Number(b.id), b]));
                const prevGlobal = existingById.get(0);
                const globalBox = prevGlobal || {
                    id: 0, label: "Global", coords: [0, 0, 1, 1], depth: "BG", z_index: 0,
                    pose_file: "", pose_source: "builtin", scale: 1.0, offset_x: 0.0, offset_y: 0.0
                };

                const merged = [globalBox];
                for (const bb of busBoxes) {
                    const bid = Number(bb.id);
                    if (!(bid >= 1 && bid <= 6)) continue;
                    const prev = existingById.get(bid);
                    const depthStr = String(bb.depth || prev?.depth || "FG").toUpperCase();
                    const prevT = getBoxTransform(prev || bb);
                    merged.push({
                        id: bid,
                        label: BOX_LABELS[bid] || String(bid),
                        coords: clampCoords(bb.coords || prev?.coords || [0.1, 0.1, 0.5, 0.9]),
                        depth: DEPTH_OPTIONS.includes(depthStr) ? depthStr : "FG",
                        z_index: DEPTH_TO_ZINDEX[depthStr] ?? 30,
                        pose_file: prev ? (prev.pose_file || "") : (bb.pose_file || ""),
                        pose_source: prev ? (prev.pose_source || "builtin") : (bb.pose_source || "builtin"),
                        modalities: prev && prev.modalities && typeof prev.modalities === "object" ? prev.modalities : (bb.modalities || {}),
                        scale: prevT.scale,
                        offset_x: prevT.offset_x,
                        offset_y: prevT.offset_y
                    });
                }
                bank.boxes = merged;
                const activeId = Number(bank.active_box || 0);
                if (activeId !== 0 && !merged.some(b => Number(b.id) === activeId)) {
                    bank.active_box = 0;
                }
                return true;
            };

            nodeType.prototype.pushBoxesToBus = function () {
                const node = this;
                const info = node.sniffArchitecture();
                if (!info.isBound) return;
                const bank = node.getActiveBank();
                const regionalOnly = (bank.boxes || []).filter(b => Number(b.id) >= 1 && Number(b.id) <= 6);

                node._isPushingBoxes = true;
                try {
                    window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
                    window.SSG_BUS.channels[info.lane] = window.SSG_BUS.channels[info.lane] || {};
                    const ch = window.SSG_BUS.channels[info.lane];
                    ch.prompting = ch.prompting || {};

                    const existingList = Array.isArray(ch.prompting.regional_boxes)
                        ? ch.prompting.regional_boxes
                        : (Array.isArray(ch.prompting.regional_manifest?.boxes) ? ch.prompting.regional_manifest.boxes : []);
                    const existingMap = new Map(existingList.map(b => [Number(b.id), b]));

                    const updatedBusBoxes = regionalOnly.map(b => {
                        const prev = existingMap.get(Number(b.id)) || {};
                        const t = getBoxTransform(b);
                        return Object.assign({}, prev, {
                            id: Number(b.id),
                            label: BOX_LABELS[b.id] || String(b.id),
                            coords: [...b.coords],
                            depth: b.depth || "FG",
                            z_index: DEPTH_TO_ZINDEX[b.depth] ?? 30,
                            color: BOX_PALETTE[b.id] || "#FFFFFF",
                            pose_file: b.pose_file || "",
                            pose_source: b.pose_source || "builtin",
                            modalities: b.modalities && typeof b.modalities === "object" ? b.modalities : {},
                            scale: t.scale,
                            offset_x: t.offset_x,
                            offset_y: t.offset_y
                        });
                    });

                    ch.prompting.regional_boxes = updatedBusBoxes;
                    if (ch.prompting.regional_manifest && typeof ch.prompting.regional_manifest === "object") {
                        ch.prompting.regional_manifest.boxes = updatedBusBoxes;
                        ch.prompting.regional_manifest.count = updatedBusBoxes.length;
                    }

                    // Two-way sync: create, update, AND delete boxes in Lip Service's regionalEngine.boxes
                    const incomingIds = new Set(updatedBusBoxes.map(b => Number(b.id)));
                    if (app.graph && Array.isArray(app.graph._nodes)) {
                        for (const cand of app.graph._nodes) {
                            if (!cand || cand.type !== "SSGLipService" || !cand.regionalEngine?.boxes) continue;
                            const lipLane = cand.lane !== undefined ? cand.lane : cand.properties?.bus_lane;
                            if (lipLane !== info.lane) continue;
                            const re = cand.regionalEngine;
                            let changed = false;
                            for (const [eid] of Array.from(re.boxes.entries())) {
                                if (!incomingIds.has(Number(eid))) { re.boxes.delete(eid); changed = true; }
                            }
                            for (const rb of updatedBusBoxes) {
                                const bid = Number(rb.id);
                                const lipBox = re.boxes.get(bid);
                                const cx = Number(((rb.coords[0] + rb.coords[2]) / 2).toFixed(4));
                                const cy = Number((rb.coords[1] + (rb.coords[3] - rb.coords[1]) * 0.34).toFixed(4));
                                if (lipBox) {
                                    Object.assign(lipBox, {
                                        coords: [...rb.coords], depth: rb.depth, plane: rb.depth,
                                        z_index: rb.z_index, anchor_xy: [cx, cy],
                                        pose_file: rb.pose_file || "", pose_source: rb.pose_source || "builtin",
                                        modalities: rb.modalities || {}
                                    });
                                } else {
                                    re.boxes.set(bid, {
                                        id: bid, owner_slot_id: null, anchor_xy: [cx, cy], coords: [...rb.coords],
                                        feather: 24, inverted: false, depth: rb.depth || "FG", plane: rb.depth || "FG",
                                        z_index: rb.z_index ?? 30, position: "AUTO", slot_style: "match_scene",
                                        actor: "none", dna_payload: null, prompt: "", user_prompt: "", user_negative: "",
                                        compiled_prompt: "", pose_file: rb.pose_file || "", pose_source: rb.pose_source || "builtin",
                                        modalities: rb.modalities || {}, isManualGeometry: true, isAutoActor: false, isAutoCast: false
                                    });
                                }
                                changed = true;
                            }
                            if (updatedBusBoxes.length === 0 || (re.activeBoxIndex !== 0 && !re.boxes.has(re.activeBoxIndex))) {
                                re.activeBoxIndex = 0;
                                if (re.stageElement) re.stageElement.style.borderColor = re.palette?.[0] || "#FFFFFF";
                                changed = true;
                            }
                            if (changed) {
                                re.renderCanvas?.();
                                re._updatePromptBarState?.();
                                cand.renderPreviewDeck?.();
                                cand.updateTokenHealthMeter?.();
                                cand.onEngineStateSync?.();
                            }
                        }
                    }

                    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                        detail: { lane: info.lane, source: "puppeteer", regional_boxes: updatedBusBoxes }
                    }));
                } finally {
                    node._isPushingBoxes = false;
                }
            };

            nodeType.prototype.updateStatusBanner = function () {
                const node = this;
                if (!node._statusBanner) return;
                const banner = node._statusBanner;
                const state = formatStatusBannerState(node);
                banner.textContent = state.text;
                banner.title = state.title || state.text;
                banner.style.color = state.color;
                banner.style.borderColor = state.borderColor;
                banner.style.boxShadow = state.boxShadow || "none";
                banner.style.background = "#0A0D13";
            };
            nodeType.prototype.updateFaceGrid = function () {
                if (!this._faceGridTiles) return;
                const bank = this.getActiveBank();
                const boxes = Array.isArray(bank?.boxes) ? bank.boxes : [];
                const boxById = new Map(boxes.map(b => [Number(b.id), b]));

                for (let i = 0; i < 7; i++) {
                    const tile = this._faceGridTiles[i];
                    const box = boxById.get(i);
                    const poseFile = String(box?.pose_file || "").trim();
                    const poseSource = String(box?.pose_source || "").trim().toLowerCase();
                    const label = i === 0 ? "G" : String(i);

                    if (poseFile) {
                        tile.classList.add("has-pose", "armed");
                        if (i !== 0) tile.classList.add("slot-non-zero");
                        else tile.classList.remove("slot-non-zero");

                        const thumbKey = `${poseSource}::${poseFile}`;
                        const targetUrl = `/ssg/puppeteer/thumb?name=${encodeURIComponent(poseFile)}${poseSource ? `&source=${encodeURIComponent(poseSource)}` : ""}`;
                        const shortStem = poseFile.replace(/\\/g, "/").split("/").pop().replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");

                        let img = tile.querySelector("img");
                        if (!img) {
                            tile.innerHTML = "";
                            img = document.createElement("img");
                            const poseLbl = document.createElement("div");
                            poseLbl.className = "pose-label";
                            const badge = document.createElement("div");
                            badge.className = "badge";
                            tile.appendChild(img);
                            tile.appendChild(poseLbl);
                            tile.appendChild(badge);
                        }

                        if (img.getAttribute("data-pose-key") !== thumbKey) {
                            img.setAttribute("data-pose-key", thumbKey);
                            img.src = targetUrl;
                        }

                        const poseLbl = tile.querySelector(".pose-label");
                        if (poseLbl) poseLbl.textContent = shortStem;

                        const badge = tile.querySelector(".badge");
                        if (badge) {
                            badge.style.color = i === 0 ? AW_BLUE : AW_EMERALD;
                            badge.textContent = label;
                        }
                        tile.title = `${i === 0 ? "Global" : "Box " + i}: ${shortStem} (Click to edit)`;
                    } else {
                        tile.classList.remove("has-pose", "armed", "slot-non-zero");
                        tile.innerHTML = "";
                        tile.textContent = label;
                        tile.title = i === 0 ? "Global Stage Pose (Click to assign)" : `Box ${i} Pose (Click to assign)`;
                    }
                }
            };

            nodeType.prototype.onEngineStateSync = function () {
                const node = this;
                const bank = node.getActiveBank();
                const info = node.sniffArchitecture();
                const dims = aspectToTargetDims(bank.aspect_ratio || "1:1");
                const refLinked = isImageRefLinked(node);
                const refSlotActive = !node.isBypassed() && hasActiveImageRefSlot(bank);
                const refActive = refLinked && refSlotActive;
                const refMode = bank.image_ref_mode === "character_mask" ? "character_mask" : "ratio_lock";
                if (info.isBound) {
                    window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
                    window.SSG_BUS.channels[info.lane] = window.SSG_BUS.channels[info.lane] || {};
                    const hmbIngest = isHmbIngestActiveOnLane(info.lane, app);
                    const lipLocked = Boolean(refActive && refMode === "ratio_lock");
                    window.SSG_BUS.channels[info.lane].puppeteer = {
                        node_id: node.id,
                        active: !node.isBypassed(),
                        image_ref_connected: refLinked,
                        image_ref_slot_active: refSlotActive,
                        ref_mode: refMode,
                        locked_aspect_ratio: lipLocked ? (bank.aspect_ratio || "1:1") : null,
                        requires_person_mask: Boolean(refActive && refMode === "character_mask" && !hmbIngest),
                        timestamp: Date.now()
                    };
                    if (app.graph && Array.isArray(app.graph._nodes)) {
                        for (const cand of app.graph._nodes) {
                            if (!cand || cand.type !== "SSGLipService") continue;
                            const lipLane = cand.lane !== undefined ? cand.lane : cand.properties?.bus_lane;
                            if (lipLane !== info.lane) continue;
                            const aw = cand.widgets?.find(w => w.name === "aspect_ratio");
                            if (aw && aw.disabled !== lipLocked) {
                                aw.disabled = lipLocked;
                                if (cand.setDirtyCanvas) cand.setDirtyCanvas(true, true);
                            }
                        }
                    }
                }
                bank.has_data = Boolean(
                    (bank.boxes || []).some(b => Boolean(b.pose_file))
                    || (bank.controlnet_slots || []).some(s => Boolean(s.controlnet_name))
                );

                const activeKey = node.properties.active_slot || "A";
                node.properties.active_bank = activeKey;
                node.properties.banks = node.properties.bank_slots;

                const deckW = node.widgets?.find(w => w.name === "deck_config");
                if (deckW) {
                    deckW.value = JSON.stringify({
                        bus_lane: info.lane,
                        active_slot: activeKey,
                        active_bank: activeKey,
                        standalone_family: bank.standalone_family || "AUTO",
                        lock_boxes: Boolean(bank.lock_boxes),
                        show_guides: Boolean(bank.show_guides),
                        image_ref_mode: refMode,
                        aspect_ratio: bank.aspect_ratio || "1:1",
                        width: dims.width,
                        height: dims.height,
                        boxes: bank.boxes || [],
                        slots: bank.controlnet_slots || [],
                        banks: node.properties.bank_slots
                    });
                }
                if (typeof node.syncEndingStepDimState === "function") node.syncEndingStepDimState();
                if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                if (typeof node.updateFaceGrid === "function") node.updateFaceGrid();
                applyHardBypassVisualState(node);
                if (typeof node.recalculateSize === "function") node.recalculateSize();
                if (node.graph) node.graph._version = (node.graph._version || 0) + 1;
                if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
            };

            nodeType.prototype.switchBank = function (targetKey) {
                if (!BANK_KEYS.includes(targetKey)) return;
                ensureBanksInitialized(this);
                this.properties.active_slot = targetKey;
                this.properties.active_bank = targetKey;
                this.pullBoxesFromBus();
                this.onEngineStateSync();
                if (typeof this._refreshOpenStudioModal === "function") {
                    this._refreshOpenStudioModal(false);
                }
                if (typeof window.SSG_updateHUDState === "function") {
                    window.SSG_updateHUDState(app);
                }
            };
            nodeType.prototype.openPuppeteerModal = async function (initialBoxId = null) {
                const node = this;
                await ensureModelMatrixLoaded();
                node.pullBoxesFromBus();

                const existing = document.querySelector(`.ssg-deck-backdrop[data-pup-node-id="${node.id}"]`);
                if (existing) existing.remove();
                if (typeof node._cleanupPuppeteerModal === "function") node._cleanupPuppeteerModal();

                const initInfo = node.sniffArchitecture();
                let stageResizeObserver = null;
                let activeDrag = null;

                const modalCtx = {
                    node,
                    app,
                    chassis: null,
                    bankCockpit: null,
                    leftRail: null,
                    libraryBottomBay: null,
                    rightRail: null,
                    scanData: null,
                    poseAssets: [],
                    poseTiers: [],
                    poseModalities: [],
                    poseCategories: [],
                    userPosesDir: "",
                    stagingDir: "",
                    activeTier: "all",
                    activeModality: "all",
                    activeFilter: "all",
                    showNsfwPoses: Boolean(node.properties?.pose_lib_show_nsfw),
                    searchQuery: "",
                    convertMode: "dwpose",
                    uploadTier: "SFW",
                    batchConvertStatus: "",
                    downloadingCnIds: new Set(),
                    cnDownloadError: "",
                    fetchScanData: null,
                    fetchPoseAssets: null,
                    getBoxById: null,
                    ensureBox: null,
                    openManual: openPuppeteerManualInHudViewer,
                    renderLeftRail: null,
                    renderCenterCanvas: null,
                    renderPoseLibrary: null,
                    renderRightRail: null,
                    renderAll: null
                };

                async function fetchScanData(familyKey, modelName = "") {
                    const cleanFam = String(familyKey || "").trim().toLowerCase();
                    if (!cleanFam || cleanFam === "none" || cleanFam === "unknown") {
                        modalCtx.scanData = null;
                        node._lastScanData = null;
                        return null;
                    }
                    const seq = (node._cnScanSeq || 0) + 1;
                    node._cnScanSeq = seq;
                    try {
                        const params = new URLSearchParams({ family: cleanFam });
                        const cleanModel = String(modelName || "").trim();
                        if (cleanModel) params.set("model", cleanModel);
                        const r = await fetch(`/ssg/puppeteer/scan_controlnets?${params.toString()}`);
                        if (r.ok && seq === node._cnScanSeq) {
                            modalCtx.scanData = await r.json();
                            node._lastScanData = modalCtx.scanData;
                        }
                    } catch (_) {}
                    return modalCtx.scanData;
                }

                async function fetchPoseAssets() {
                    try {
                        const r = await fetch("/ssg/puppeteer/poses");
                        if (r.ok) {
                            const data = await r.json();
                            modalCtx.poseAssets = Array.isArray(data.poses) ? data.poses : [];
                            modalCtx.poseTiers = Array.isArray(data.tiers) ? data.tiers : [];
                            modalCtx.poseModalities = Array.isArray(data.modalities) ? data.modalities : [];
                            modalCtx.poseCategories = Array.isArray(data.categories) ? data.categories : [];
                            if (typeof data.user_poses_dir === "string" && data.user_poses_dir) {
                                modalCtx.userPosesDir = data.user_poses_dir;
                            }
                            if (typeof data.staging_dir === "string" && data.staging_dir) {
                                modalCtx.stagingDir = data.staging_dir;
                            }
                        }
                    } catch (_) {}
                    return modalCtx.poseAssets;
                }
                modalCtx.fetchScanData = fetchScanData;
                modalCtx.fetchPoseAssets = fetchPoseAssets;

                await Promise.all([fetchScanData(initInfo.familyKey, initInfo.modelName), fetchPoseAssets()]);
                if (modalCtx.scanData) {
                    node.reconcileControlNetsForArch(modalCtx.scanData, {
                        familyChanged: false,
                        modelChanged: false,
                        forceSwap: false
                    });
                }

                const onModalKeyDown = (e) => {
                    if (e.key === "Escape") {
                        if (hasActiveChildOverlay()) return;
                        e.preventDefault();
                        e.stopPropagation();
                        chassis.close();
                    }
                };
                node._cleanupPuppeteerModal = () => {
                    window.removeEventListener("keydown", onModalKeyDown, true);
                    if (typeof modalCtx._cleanupThumbScroll === "function") {
                        modalCtx._cleanupThumbScroll();
                        modalCtx._cleanupThumbScroll = null;
                    }
                    if (stageResizeObserver) { stageResizeObserver.disconnect(); stageResizeObserver = null; }
                    activeDrag = null;
                    node._refreshOpenStudioModal = null;
                    node._refreshModalRightControls = null;
                };

                const chassis = createStandardChassis({
                    moduleName: "SSG PUPPETEER",
                    manualId: "puppeteer",
                    manualTitle: "Puppeteer",
                    busLane: initInfo.isBound ? initInfo.lane : 1,
                    modelFamily: modalCtx.scanData?.display_name || initInfo.displayName,
                    showNav: false,
                    hostNode: node,
                    isBypassed: () => node.isBypassed(),
                    onBypass: (nextBypass) => node.setBypassed(nextBypass),
                    onClose: () => { if (typeof node._cleanupPuppeteerModal === "function") node._cleanupPuppeteerModal(); node.onEngineStateSync(); },
                    onReset: () => {
                        node._ssgFactoryReset?.();
                        renderAll();
                    },
                    onMatrixReset: async () => {
                        await ensureModelMatrixLoaded();
                        const curKey = node.properties.active_slot || "A";
                        const slot = node.properties.bank_slots?.[curKey];
                        if (slot && Array.isArray(slot.boxes)) {
                            slot.boxes.forEach(b => resetBoxTransform(b));
                        }
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderAll();
                    },
                    matrixResetDescription: "This will reload Central Model Matrix specs and reset pose box zoom/pan transforms in the active bank back to centered 1.0x defaults without deleting your assigned poses or ControlNet slots.\n\nYour standard bank reset (↺ RESET) remains separate on the right side of the header."
                });

                chassis.backdrop.dataset.pupNodeId = String(node.id);
                applyLiteGraphGuard(chassis.win);
                applyLiteGraphGuard(chassis.backdrop);

                const modalW = Math.min(1600, Math.floor(window.innerWidth * 0.94));
                const modalH = Math.min(940, Math.floor(window.innerHeight * 0.90));
                Object.assign(chassis.win.style, { width: `${modalW}px`, height: `${modalH}px`, maxWidth: `${modalW}px`, maxHeight: `${modalH}px` });
                window.addEventListener("keydown", onModalKeyDown, true);

                const bankCockpit = createStackBankCockpit({
                    moduleType: "puppeteer",
                    hostNode: node,
                    state: {
                        get active_slot() { return node.properties.active_slot || "A"; },
                        set active_slot(v) { node.properties.active_slot = v; },
                        get slots() { return ensureBanksInitialized(node); },
                        set slots(v) { node.properties.bank_slots = v; },
                        target_model: initInfo.familyKey
                    },
                    onSlotSwitch: (targetKey) => { node.switchBank(targetKey); renderAll(); },
                    onStateChange: () => { node.onEngineStateSync(); renderAll(); },
                    checkSlotHasData: (slot) => Boolean(slot?.has_data || (slot?.boxes || []).some(b => b?.pose_file) || (slot?.controlnet_slots || []).some(s => s?.controlnet_name)),
                    getEmptySlotPayload: (slotKey) => createDefaultBankPayload(slotKey),
                    getTargetArch: () => node.sniffArchitecture().familyKey
                });
                chassis.centerBay.appendChild(bankCockpit.element);

                const stage = chassis.mainStage;
                stage.innerHTML = "";
                stage.style.cssText = "display:grid; grid-template-columns:300px 1fr 260px; height:100%; min-height:0; min-width:0; overflow:hidden; background:#07090C;";

                const leftRail = document.createElement("div");
                leftRail.style.cssText = "border-right:1px solid #1E293B; overflow-y:auto; height:100%; min-height:0; display:flex; flex-direction:column; gap:8px; padding:10px; box-sizing:border-box; background:#090C10;";

                const centerBay = document.createElement("div");
                centerBay.style.cssText = "display:flex; flex-direction:column; height:100%; min-height:0; overflow:hidden; background:#0D1117;";

                const canvasTopBay = document.createElement("div");
                canvasTopBay.className = "ssg-pup-top-bay";
                canvasTopBay.style.cssText = "display:flex; flex-direction:column; flex:0 0 60%; height:60%; min-height:0; max-height:60%; border-bottom:1px solid #1E293B; padding:8px; box-sizing:border-box; overflow:hidden;";

                const libraryBottomBay = document.createElement("div");
                libraryBottomBay.className = "ssg-pup-bottom-bay";
                libraryBottomBay.style.cssText = "display:flex; flex-direction:column; flex:0 0 40%; height:40%; min-height:0; max-height:40%; padding:8px 10px; box-sizing:border-box; background:#0B0E14; gap:6px; overflow:hidden;";

                centerBay.appendChild(canvasTopBay);
                centerBay.appendChild(libraryBottomBay);

                const rightRail = document.createElement("div");
                rightRail.style.cssText = "border-left:1px solid #1E293B; overflow-y:auto; height:100%; min-height:0; display:flex; flex-direction:column; gap:8px; padding:10px; box-sizing:border-box; background:#090C10;";

                stage.appendChild(leftRail);
                stage.appendChild(centerBay);
                stage.appendChild(rightRail);

                function getBoxById(boxId) {
                    const bank = node.getActiveBank();
                    return (bank.boxes || []).find(b => Number(b.id) === Number(boxId)) || null;
                }

                function ensureBox(boxId) {
                    const bank = node.getActiveBank();
                    let found = getBoxById(boxId);
                    if (found) return found;
                    const id = Number(boxId);
                    if (id === 0) {
                        found = { id: 0, label: "Global", coords: [0, 0, 1, 1], depth: "BG", z_index: 0, pose_file: "", pose_source: "builtin" };
                        bank.boxes.unshift(found);
                        return found;
                    }
                    const existingReg = (bank.boxes || []).filter(b => Number(b.id) >= 1 && Number(b.id) <= 6).length;
                    const x1 = Math.min(0.62, 0.06 + existingReg * 0.14);
                    found = {
                        id,
                        label: BOX_LABELS[id] || String(id),
                        coords: clampCoords([x1, 0.10, Math.min(0.96, x1 + 0.34), 0.94]),
                        depth: "FG",
                        z_index: DEPTH_TO_ZINDEX.FG,
                        pose_file: "",
                        pose_source: "builtin",
                        scale: 1.0,
                        offset_x: 0.0,
                        offset_y: 0.0
                    };
                    bank.boxes.push(found);
                    return found;
                }

                modalCtx.chassis = chassis;
                modalCtx.bankCockpit = bankCockpit;
                modalCtx.leftRail = leftRail;
                modalCtx.libraryBottomBay = libraryBottomBay;
                modalCtx.rightRail = rightRail;
                modalCtx.getBoxById = getBoxById;
                modalCtx.ensureBox = ensureBox;
                modalCtx.renderLeftRail = () => renderLeftRailUI(modalCtx);
                modalCtx.renderCenterCanvas = () => renderCenterCanvas();
                modalCtx.renderPoseLibrary = () => renderPoseLibraryUI(modalCtx);
                modalCtx.renderRightRail = () => renderRightRailUI(modalCtx);
                modalCtx.renderAll = renderAll;
                function renderCenterCanvas() {
                    canvasTopBay.innerHTML = "";
                    const bank = node.getActiveBank();
                    const activeBoxId = Number(bank.active_box || 0);

                    const strip = document.createElement("div");
                    strip.style.cssText = "display:flex; gap:6px; align-items:center; justify-content:space-between; height:26px; min-height:26px; max-height:26px; margin-bottom:6px; flex-shrink:0; overflow:hidden;";

                    const pillGroup = document.createElement("div");
                    pillGroup.style.cssText = "display:flex; gap:4px; align-items:center; flex-wrap:nowrap;";
                    for (let i = 0; i <= 6; i++) {
                        const exists = i === 0 || Boolean(getBoxById(i));
                        const col = BOX_PALETTE[i];
                        const isSel = activeBoxId === i;
                        const pill = document.createElement("button");
                        pill.textContent = BOX_LABELS[i];
                        pill.title = i === 0
                            ? "Select Global Background Layer (Box 0)"
                            : (exists ? `Select Region ${BOX_LABELS[i]}` : `Spawn & Select Region ${BOX_LABELS[i]}`);
                        pill.style.cssText = `font-family:monospace; font-size:10px; font-weight:800; padding:2px 8px; border-radius:3px; cursor:pointer; border:1px solid ${exists ? col : "#334155"}; background:${isSel ? `${col}33` : "rgba(0,0,0,0.45)"}; color:${exists ? col : "#64748B"}; opacity:${exists ? "1" : "0.6"}; box-shadow:${isSel ? `0 0 6px ${col}` : "none"};`;
                        pill.onclick = () => {
                            if (!exists) ensureBox(i);
                            bank.active_box = i;
                            node.onEngineStateSync();
                            if (!exists) node.pushBoxesToBus();
                            renderCenterCanvas();
                            modalCtx.renderLeftRail();
                            modalCtx.renderPoseLibrary();
                        };
                        pillGroup.appendChild(pill);
                    }

                    const actionGroup = document.createElement("div");
                    actionGroup.style.cssText = "display:flex; gap:5px; align-items:center; flex-shrink:0;";

                    const guidesBtn = document.createElement("button");
                    guidesBtn.className = "ssg-pup-btn";
                    guidesBtn.textContent = bank.show_guides ? "Guides: ON" : "Guides: OFF";
                    guidesBtn.style.borderColor = bank.show_guides ? AW_BLUE : "#334155";
                    guidesBtn.style.color = bank.show_guides ? AW_BLUE : "#94A3B8";
                    guidesBtn.title = "Toggle subtle eye / chest / hip / floor guide overlay";
                    guidesBtn.onclick = () => {
                        bank.show_guides = !bank.show_guides;
                        node.onEngineStateSync();
                        renderCenterCanvas();
                    };

                    const lockBtn = document.createElement("button");
                    lockBtn.className = "ssg-pup-btn";
                    lockBtn.textContent = bank.lock_boxes ? "🔒 Boxes Locked" : "🔓 Lock Boxes";
                    lockBtn.style.borderColor = bank.lock_boxes ? "#F59E0B" : "#334155";
                    lockBtn.style.color = bank.lock_boxes ? "#F59E0B" : "#CBD5E1";
                    lockBtn.title = "Lock box frames (when locked, dragging pans the pose inside each box)";
                    lockBtn.onclick = () => {
                        bank.lock_boxes = !bank.lock_boxes;
                        node.onEngineStateSync();
                        renderCenterCanvas();
                    };

                    const clearPosesBtn = document.createElement("button");
                    clearPosesBtn.className = "ssg-pup-btn";
                    clearPosesBtn.textContent = "Clear Poses";
                    clearPosesBtn.style.borderColor = "#EF4444";
                    clearPosesBtn.style.color = "#EF4444";
                    clearPosesBtn.style.background = "rgba(239,68,68,0.14)";
                    clearPosesBtn.onclick = () => {
                        for (const b of bank.boxes || []) {
                            b.pose_file = "";
                            b.modalities = {};
                            resetBoxTransform(b);
                        }
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderAll();
                    };

                    const clearBoxesBtn = document.createElement("button");
                    clearBoxesBtn.className = "ssg-pup-btn";
                    clearBoxesBtn.textContent = "Clear Boxes";
                    clearBoxesBtn.title = "Delete all spawned regional boxes (A–F) and sync to Lip Service";
                    clearBoxesBtn.style.borderColor = "#F97316";
                    clearBoxesBtn.style.color = "#FB923C";
                    clearBoxesBtn.style.background = "rgba(249,115,22,0.14)";
                    clearBoxesBtn.onclick = () => {
                        bank.boxes = (bank.boxes || []).filter(b => Number(b.id) === 0);
                        if (bank.boxes.length === 0) ensureBox(0);
                        bank.active_box = 0;
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderAll();
                    };

                    actionGroup.append(guidesBtn, lockBtn, clearPosesBtn, clearBoxesBtn);
                    strip.appendChild(pillGroup);
                    strip.appendChild(actionGroup);
                    canvasTopBay.appendChild(strip);

                    const viewportWrap = document.createElement("div");
                    viewportWrap.style.cssText = "position:relative; flex:1; min-height:0; width:100%; display:flex; align-items:center; justify-content:center; background:#06080D; border:1px solid #1E293B; border-radius:4px; overflow:hidden; padding:6px; box-sizing:border-box;";
                    canvasTopBay.appendChild(viewportWrap);

                    const stageEl = document.createElement("div");
                    stageEl.style.cssText = `position:relative; background:#000000; border:2px solid ${BOX_PALETTE[activeBoxId] || "#FFFFFF"}; box-shadow:0 0 18px rgba(0,0,0,0.85); user-select:none; touch-action:none; overflow:hidden; flex-shrink:0;`;
                    viewportWrap.appendChild(stageEl);

                    function updateStageDims() {
                        const pw = viewportWrap.clientWidth - 16;
                        const ph = viewportWrap.clientHeight - 16;
                        if (pw <= 0 || ph <= 0) return;
                        const ar = parseAspectRatioValue(bank.aspect_ratio || "1:1");
                        let fw, fh;
                        if (pw / ph > ar) { fh = ph; fw = ph * ar; }
                        else { fw = pw; fh = pw / ar; }
                        stageEl.style.width = `${Math.max(100, Math.floor(fw))}px`;
                        stageEl.style.height = `${Math.max(100, Math.floor(fh))}px`;
                    }

                    if (stageResizeObserver) stageResizeObserver.disconnect();
                    if (window.ResizeObserver) {
                        stageResizeObserver = new ResizeObserver(updateStageDims);
                        stageResizeObserver.observe(viewportWrap);
                    }
                    updateStageDims();
                    requestAnimationFrame(updateStageDims);

                    if (bank.show_guides) {
                        const gOverlay = document.createElement("div");
                        gOverlay.style.cssText = "position:absolute; inset:0; pointer-events:none; z-index:2; overflow:hidden;";
                        const hLines = GUIDE_HORIZONS.map(h => `<line x1="0" y1="${(h.pct * 1000).toFixed(1)}" x2="1000" y2="${(h.pct * 1000).toFixed(1)}" stroke="rgba(148,163,184,0.20)" stroke-width="1" stroke-dasharray="4 5" vector-effect="non-scaling-stroke" />`).join("");
                        gOverlay.innerHTML = `<svg width="100%" height="100%" viewBox="0 0 1000 1000" preserveAspectRatio="none" style="position:absolute;inset:0;pointer-events:none;">
                            <line x1="333.3" y1="0" x2="333.3" y2="1000" stroke="rgba(148,163,184,0.14)" stroke-width="1" stroke-dasharray="4 4" vector-effect="non-scaling-stroke" />
                            <line x1="666.7" y1="0" x2="666.7" y2="1000" stroke="rgba(148,163,184,0.14)" stroke-width="1" stroke-dasharray="4 4" vector-effect="non-scaling-stroke" />
                            ${hLines}
                        </svg>`;
                        for (const h of GUIDE_HORIZONS) {
                            const lbl = document.createElement("span");
                            lbl.textContent = h.label;
                            lbl.style.cssText = `position:absolute; left:3px; top:${h.pct * 100}%; transform:translateY(-50%); font:bold 7px monospace; color:rgba(148,163,184,0.55); pointer-events:none;`;
                            gOverlay.appendChild(lbl);
                        }
                        stageEl.appendChild(gOverlay);
                    }

                    const applyImgTransformStyle = (imgEl, box) => {
                        const t = getBoxTransform(box);
                        imgEl.style.transform = `translate(${t.offset_x * 100}%, ${t.offset_y * 100}%) scale(${t.scale})`;
                        imgEl.style.transformOrigin = "center center";
                    };

                    const attachTransformControls = (boxEl, box) => {
                        if (!box || !box.pose_file || !isBoxTransformed(box)) return;
                        const t = getBoxTransform(box);
                        const chip = document.createElement("button");
                        chip.type = "button";
                        chip.textContent = `${t.scale.toFixed(2)}× ↺`;
                        chip.title = "Click or double-click box to reset pose zoom & pan (1.0x centered)";
                        chip.style.cssText = "position:absolute; bottom:2px; left:2px; background:rgba(7,9,12,0.88); color:#00E1FF; border:1px solid rgba(0,225,255,0.55); font-family:monospace; font-size:8px; font-weight:800; padding:1px 4px; border-radius:2px; cursor:pointer; z-index:6;";
                        chip.onpointerdown = (e) => { e.stopPropagation(); };
                        chip.onclick = (e) => {
                            e.stopPropagation();
                            resetBoxTransform(box);
                            node.onEngineStateSync();
                            node.pushBoxesToBus();
                            renderCenterCanvas();
                        };
                        boxEl.appendChild(chip);
                    };

                    // Global (Box 0) is interactive & selectable (no pointer-events:none lock)
                    const globalBox = ensureBox(0);
                    const [gx1, gy1, gx2, gy2] = globalBox.coords || [0, 0, 1, 1];
                    const gBoxEl = document.createElement("div");
                    gBoxEl.dataset.boxId = "0";
                    gBoxEl.style.cssText = `position:absolute; left:${gx1 * 100}%; top:${gy1 * 100}%; width:${(gx2 - gx1) * 100}%; height:${(gy2 - gy1) * 100}%; overflow:hidden; z-index:3; cursor:${globalBox.pose_file ? "grab" : "default"};`;
                    if (globalBox.pose_file) {
                        const gImg = document.createElement("img");
                        gImg.src = `/ssg/puppeteer/asset?name=${encodeURIComponent(globalBox.pose_file)}&source=${encodeURIComponent(globalBox.pose_source || "builtin")}`;
                        gImg.draggable = false;
                        gImg.style.cssText = "position:absolute; inset:0; width:100%; height:100%; object-fit:contain; opacity:0.92; user-select:none;";
                        applyImgTransformStyle(gImg, globalBox);
                        gBoxEl.appendChild(gImg);
                        attachTransformControls(gBoxEl, globalBox);
                    }
                    stageEl.appendChild(gBoxEl);

                    const regBoxes = (bank.boxes || [])
                        .filter(b => Number(b.id) >= 1 && Number(b.id) <= 6)
                        .sort((a, b) => (DEPTH_TO_ZINDEX[a.depth] ?? 20) - (DEPTH_TO_ZINDEX[b.depth] ?? 20));

                    for (const box of regBoxes) {
                        const bid = Number(box.id);
                        const col = BOX_PALETTE[bid] || "#FFFFFF";
                        const isSel = bid === activeBoxId;
                        const [x1, y1, x2, y2] = clampCoords(box.coords);
                        const zVal = DEPTH_TO_ZINDEX[box.depth] ?? 30;

                        const boxEl = document.createElement("div");
                        boxEl.dataset.boxId = String(bid);
                        boxEl.style.cssText = `position:absolute; left:${x1 * 100}%; top:${y1 * 100}%; width:${(x2 - x1) * 100}%; height:${(y2 - y1) * 100}%; border:2px solid ${col}; background:${isSel ? `${col}26` : `${col}12`}; box-shadow:${isSel ? `0 0 10px ${col}88` : "none"}; box-sizing:border-box; overflow:hidden; z-index:${zVal + (isSel ? 5 : 0)}; cursor:${bank.lock_boxes ? (box.pose_file ? "grab" : "pointer") : "move"};`;

                        if (box.pose_file) {
                            const pImg = document.createElement("img");
                            pImg.src = `/ssg/puppeteer/asset?name=${encodeURIComponent(box.pose_file)}&source=${encodeURIComponent(box.pose_source || "builtin")}`;
                            pImg.draggable = false;
                            pImg.style.cssText = "position:absolute; inset:0; width:100%; height:100%; object-fit:contain; user-select:none;";
                            applyImgTransformStyle(pImg, box);
                            boxEl.appendChild(pImg);
                        }
                        attachTransformControls(boxEl, box);

                        // Explicit bottom-right × delete button for regional boxes 1-6
                        const delBoxBtn = document.createElement("button");
                        delBoxBtn.type = "button";
                        delBoxBtn.textContent = "×";
                        delBoxBtn.title = `Delete Region ${BOX_LABELS[bid]} (syncs to Lip Service)`;
                        const rightOffset = (isSel && !bank.lock_boxes) ? "12px" : "2px";
                        delBoxBtn.style.cssText = `position:absolute; bottom:2px; right:${rightOffset}; width:15px; height:15px; padding:0; line-height:13px; text-align:center; background:rgba(127,29,29,0.92); color:#FCA5A5; border:1px solid #EF4444; border-radius:2px; font-family:monospace; font-size:11px; font-weight:900; cursor:pointer; z-index:7;`;
                        delBoxBtn.onpointerdown = (e) => { e.stopPropagation(); };
                        delBoxBtn.onclick = (e) => {
                            e.stopPropagation();
                            bank.boxes = (bank.boxes || []).filter(x => Number(x.id) !== bid);
                            if (Number(bank.active_box || 0) === bid) bank.active_box = 0;
                            node.onEngineStateSync();
                            node.pushBoxesToBus();
                            renderAll();
                        };
                        boxEl.appendChild(delBoxBtn);

                        const lblBadge = document.createElement("span");
                        lblBadge.textContent = BOX_LABELS[bid];
                        lblBadge.style.cssText = `position:absolute; top:2px; left:2px; background:${col}; color:#000000; font-family:monospace; font-size:9px; font-weight:900; padding:1px 4px; border-radius:2px; pointer-events:none;`;
                        boxEl.appendChild(lblBadge);

                        const depthBadge = document.createElement("button");
                        depthBadge.textContent = box.depth || "FG";
                        depthBadge.title = "Click to cycle depth (FG / MG / BG)";
                        depthBadge.style.cssText = "position:absolute; top:2px; right:2px; background:rgba(7,9,12,0.85); color:#F8FAFC; border:1px solid rgba(255,255,255,0.35); font-family:monospace; font-size:8px; font-weight:700; padding:1px 4px; border-radius:2px; cursor:pointer; z-index:4;";
                        depthBadge.onpointerdown = (e) => {
                            e.stopPropagation();
                            const next = DEPTH_OPTIONS[(DEPTH_OPTIONS.indexOf(box.depth || "FG") + 1) % DEPTH_OPTIONS.length];
                            box.depth = next;
                            box.z_index = DEPTH_TO_ZINDEX[next];
                            node.onEngineStateSync();
                            node.pushBoxesToBus();
                            renderCenterCanvas();
                            modalCtx.renderLeftRail();
                        };
                        boxEl.appendChild(depthBadge);

                        if (isBoxUsingSolidDepth(modalCtx.poseAssets, box)) {
                            const solidPill = document.createElement("span");
                            solidPill.className = "ssg-pup-thumb-solid";
                            solidPill.textContent = "SOLID";
                            solidPill.title = "Solid background — may clip overlapping poses.";
                            boxEl.appendChild(solidPill);
                        }

                        if (isSel && !bank.lock_boxes) {
                            for (const h of ["nw", "ne", "sw", "se"]) {
                                const hEl = document.createElement("div");
                                hEl.dataset.handle = h;
                                hEl.dataset.boxId = String(bid);
                                const pos = h === "nw" ? "top:0;left:0;cursor:nwse-resize;"
                                    : h === "ne" ? "top:0;right:0;cursor:nesw-resize;"
                                    : h === "sw" ? "bottom:0;left:0;cursor:nesw-resize;"
                                    : "bottom:0;right:0;cursor:nwse-resize;";
                                hEl.style.cssText = `position:absolute; width:9px; height:9px; background:${col}; border:1.5px solid #FFFFFF; border-radius:2px; z-index:8; ${pos}`;
                                boxEl.appendChild(hEl);
                            }
                        }

                        stageEl.appendChild(boxEl);
                    }

                    stageEl.onpointerdown = (e) => {
                        if (e.button !== 0) return;
                        const handleEl = e.target.closest("[data-handle]");
                        const boxTarget = e.target.closest("[data-box-id]");
                        const bid = boxTarget ? Number(boxTarget.dataset.boxId) : 0;
                        const box = getBoxById(bid) || ensureBox(0);
                        bank.active_box = bid;
                        const rect = stageEl.getBoundingClientRect();
                        if (rect.width <= 0 || rect.height <= 0) return;

                        const wantsPanPose = (bid === 0) || Boolean(bank.lock_boxes) || e.shiftKey;
                        if (wantsPanPose) {
                            if (!box.pose_file && bid === 0) {
                                renderCenterCanvas(); modalCtx.renderLeftRail(); modalCtx.renderPoseLibrary(); return;
                            }
                            const t = getBoxTransform(box);
                            const boxDom = stageEl.querySelector(`[data-box-id="${bid}"]`);
                            const boxRect = boxDom ? boxDom.getBoundingClientRect() : rect;
                            activeDrag = {
                                pointerId: e.pointerId,
                                boxId: bid,
                                mode: "pan_pose",
                                startX: e.clientX,
                                startY: e.clientY,
                                origOffsetX: t.offset_x,
                                origOffsetY: t.offset_y,
                                rect: boxRect
                            };
                            try { stageEl.setPointerCapture(e.pointerId); } catch (_) {}
                            return;
                        }
                        if (!boxTarget) {
                            renderCenterCanvas(); modalCtx.renderLeftRail(); modalCtx.renderPoseLibrary(); return;
                        }
                        activeDrag = {
                            pointerId: e.pointerId,
                            boxId: bid,
                            mode: handleEl ? handleEl.dataset.handle : "move",
                            startX: e.clientX,
                            startY: e.clientY,
                            origCoords: [...box.coords],
                            rect
                        };
                        try { stageEl.setPointerCapture(e.pointerId); } catch (_) {}
                    };

                    stageEl.onpointermove = (e) => {
                        if (!activeDrag) return;
                        const box = getBoxById(activeDrag.boxId);
                        if (!box) return;
                        if (activeDrag.mode === "pan_pose") {
                            const dx = (e.clientX - activeDrag.startX) / Math.max(1, activeDrag.rect.width);
                            const dy = (e.clientY - activeDrag.startY) / Math.max(1, activeDrag.rect.height);
                            box.offset_x = clampPoseOffset(activeDrag.origOffsetX + dx);
                            box.offset_y = clampPoseOffset(activeDrag.origOffsetY + dy);
                            const imgEl = stageEl.querySelector(`[data-box-id="${activeDrag.boxId}"] img`);
                            if (imgEl) applyImgTransformStyle(imgEl, box);
                            return;
                        }
                        const dx = (e.clientX - activeDrag.startX) / activeDrag.rect.width;
                        const dy = (e.clientY - activeDrag.startY) / activeDrag.rect.height;
                        let [x1, y1, x2, y2] = activeDrag.origCoords;
                        if (activeDrag.mode === "move") {
                            const bw = x2 - x1; const bh = y2 - y1;
                            x1 = Math.max(0, Math.min(1 - bw, x1 + dx));
                            y1 = Math.max(0, Math.min(1 - bh, y1 + dy));
                            x2 = x1 + bw; y2 = y1 + bh;
                        } else {
                            if (activeDrag.mode.includes("w")) x1 += dx;
                            if (activeDrag.mode.includes("e")) x2 += dx;
                            if (activeDrag.mode.includes("n")) y1 += dy;
                            if (activeDrag.mode.includes("s")) y2 += dy;
                        }
                        box.coords = clampCoords([x1, y1, x2, y2]);
                        const domBox = stageEl.querySelector(`[data-box-id="${activeDrag.boxId}"]`);
                        if (domBox) {
                            domBox.style.left = `${box.coords[0] * 100}%`;
                            domBox.style.top = `${box.coords[1] * 100}%`;
                            domBox.style.width = `${(box.coords[2] - box.coords[0]) * 100}%`;
                            domBox.style.height = `${(box.coords[3] - box.coords[1]) * 100}%`;
                        }
                    };

                    stageEl.onwheel = (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        const boxTarget = e.target.closest("[data-box-id]");
                        const bid = boxTarget ? Number(boxTarget.dataset.boxId) : Number(bank.active_box || 0);
                        const box = getBoxById(bid);
                        if (!box || !box.pose_file) return;
                        bank.active_box = bid;
                        const t = getBoxTransform(box);
                        const factor = e.deltaY < 0 ? 1.08 : (1 / 1.08);
                        box.scale = clampPoseScale(t.scale * factor);
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderCenterCanvas();
                    };

                    stageEl.ondblclick = (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        const boxTarget = e.target.closest("[data-box-id]");
                        const bid = boxTarget ? Number(boxTarget.dataset.boxId) : Number(bank.active_box || 0);
                        const box = getBoxById(bid);
                        if (!box) return;
                        resetBoxTransform(box);
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderCenterCanvas();
                    };

                    const finishDrag = () => {
                        if (!activeDrag) return;
                        try {
                            if (stageEl.hasPointerCapture(activeDrag.pointerId)) stageEl.releasePointerCapture(activeDrag.pointerId);
                        } catch (_) {}
                        activeDrag = null;
                        node.onEngineStateSync();
                        node.pushBoxesToBus();
                        renderCenterCanvas();
                        modalCtx.renderLeftRail();
                        modalCtx.renderPoseLibrary();
                    };
                    stageEl.onpointerup = finishDrag;
                    stageEl.onpointercancel = finishDrag;
                }
                function renderAll() {
                    modalCtx.renderLeftRail();
                    modalCtx.renderCenterCanvas();
                    modalCtx.renderPoseLibrary();
                    modalCtx.renderRightRail();
                    bankCockpit.updateVisuals();
                }

                if (initialBoxId !== null && initialBoxId !== undefined) {
                    const focusId = Number(initialBoxId);
                    if (focusId >= 0 && focusId <= 6) {
                        ensureBox(focusId);
                        node.getActiveBank().active_box = focusId;
                        node.onEngineStateSync();
                    }
                }

                node._refreshModalRightControls = () => modalCtx.renderRightRail();
                node._refreshOpenStudioModal = async (refetchScan = false, swapOpts = null) => {
                    const nextInfo = node.sniffArchitecture();
                    if (refetchScan) {
                        const prevScan = modalCtx.scanData;
                        await fetchScanData(nextInfo.familyKey, nextInfo.modelName);
                        const opts = swapOpts || {
                            familyChanged: Boolean(prevScan?.family_key && prevScan.family_key !== nextInfo.familyKey),
                            modelChanged: false,
                            forceSwap: Boolean(prevScan?.family_key && prevScan.family_key !== nextInfo.familyKey)
                        };
                        if (modalCtx.scanData) node.reconcileControlNetsForArch(modalCtx.scanData, opts);
                    }
                    if (chassis.archBadge) chassis.archBadge.textContent = String(modalCtx.scanData?.display_name || nextInfo.displayName).toUpperCase();
                    renderAll();
                };

                renderAll();
            };
        }
    });
})();
