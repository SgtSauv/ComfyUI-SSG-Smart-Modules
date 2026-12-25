// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_lip_service.js
// Status: Lip Service V4.6 Node Orchestrator, Bi-Directional Combos & Bank Multiplexer
// ==========================================================================

/**
 * SSG Smart Modules - SSG Lip Service Node & Studio Orchestrator
 * File: ./web/js/ssg_lip_service.js
 * 
 * V4.6 Architecture Implementation
 * - Symmetric Three-Column Cockpit Layout (300px Left Accordion | 1fr Center Bay | 260px Right Settings)
 * - Strict Taxonomy:
 *     [📷] Optics: Camera Framing, Subject Position, Camera Vantage, Composition, Optical Effects, Lighting Rigs
 *     [🎨] Design: Medium, Style, Mood, Color (Mutually Exclusive 1-Pick; Style/Mood/Color have NO "All" button)
 *     [🎭] Expressions: Animated/Playful, Sultry/Intimate, Hostile/Dominant, Stoic/Vulnerable
 * - Single Fluid Left-Rail Scrollbar (All Child Containers Set to overflow: visible, height: auto)
 * - Instant Cond-Mode Canvas Redraw & Node Face Re-bounding
 * - Strict Rating Theme Scoping (SFW Cold-Boot Quarantine & Scoped All/Clear)
 * - Evicted LoRA Anchor Purging Across Global & Regional Text Bars
 * - Zero Event-Loop Thrashing / Single-Bound Bus Listeners
 * - Atomic Queue Prompt Serialization Commit
 * - Defensive Regional Manifest Traversal on Workflow Deserialization
 * - Bi-Directional Mirroring: DOM ↔ LiteGraph Native Widgets
 * - Synchronous DNA Vault Caching for Generator Delegation
 */
import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    configureStandardChassis,
    suppressDomManifest,
    updateHUDState,
    isNodeHardBypassed,
    CHASSIS_WIDTH_DECK
} from "./ssg_module_ui.js";
import {
    ensureModelMatrixLoaded,
    isCanvasHydrating,
    getSocketNodeForChannel,
    resolveRootGraph
} from "./ssg_bus.js";
import {
    diagnoseLipServiceCompanions as _diagnoseLipServiceCompanions,
    getMissingLipServiceCompanions as _getMissingLipServiceCompanions
} from "./engines/ssg_lip_companion_gate.js";

export function diagnoseLipServiceCompanions(node) {
    return _diagnoseLipServiceCompanions(node, {
        fallbackGraph: app?.graph || null,
        resolveRootGraph,
        getSocketNodeForChannel,
        isNodeHardBypassed
    });
}

export function getMissingLipServiceCompanions(node) {
    return _getMissingLipServiceCompanions(node, {
        fallbackGraph: app?.graph || null,
        resolveRootGraph,
        getSocketNodeForChannel,
        isNodeHardBypassed
    });
}
import { SSGChipEngine } from "./engines/ssg_chip_engine.js";
import { SSGRegionalEngine } from "./engines/ssg_regional_engine.js";
import { SSGGeneratorEngine } from "./engines/ssg_generator_engine.js";
import {
    compileBoxRegionalPrompt,
    compileCatfishManifest,
    compilePositivePrompt,
    compileNegativePrompt
} from "./engines/ssg_lip_service_compiler.js";
import {
    clonePersistedLoraTriggers,
    cloneMutedRegionalBoxes,
    mirrorLoraTriggersToToolbox,
    resolveLiveLipServiceLane,
    refreshModalAfterLoraSync,
    syncBusLaneFromSocket,
    syncLoraTriggersFromBus,
    bindBusHooks,
    unbindBusHooks,
    sniffUpstreamHighway,
    broadcastBusTelemetry
} from "./engines/ssg_lip_service_bus.js";
import {
    openStudioModal,
    buildStudioWorkspace,
    buildCenterStudio,
    updateRegionPillBar,
    flashCastSizeDropdown,
    renderPreviewDeck,
    renderAccordionNavTree,
    createAccordionSection,
    updateAccordionBadges,
    getDeckSelectionCount
} from "./engines/ssg_lip_service_studio.js";
import {
    buildSettingsDeck,
    updateTokenHealthMeter
} from "./engines/ssg_lip_service_settings.js";
import {
    replaceSettingsWidgetWithPopoutRow,
    createFloatingPanelController
} from "./engines/ssg_floating_panel.js";
import {
    MODULE_TYPE,
    DEFAULT_LANE,
    STANDALONE_LANE_ROSTER,
    FRAMING_OPTIONS,
    SHOT_FRAMING_OPTIONS,
    SHOT_FRAMING_LABEL_TO_ID,
    MEDIUM_OPTIONS,
    ANGLE_OPTIONS,
    LENS_OPTIONS,
    LENS_LABEL_TO_ID,
    LENS_ID_TO_LABEL,
    createEmptySlotPayload,
    isAspectLockedByPuppeteer,
    collectLipServiceNodes,
    findDeckCard,
    clearSectionFromBox,
    resolveEffectiveCondMode,
    resolveDialectKey,
    seedQualityPills,
    getCharacterLoraStacks,
    hasGlobalCharLoraOnly,
    hasManualGlobalDnaLock,
    getActiveCharacterLoras,
    syncAutoCastSizeIdle,
    hydrateDnaVaultFromPayload,
    reconcileExecutedRegionalBoxes,
    reconcileExecutedRolledSelections,
    exportSlotPayload,
    importSlotPayload,
    resetNodeToFactoryDefaults
} from "./engines/ssg_lip_service_helpers.js";
import {
    renderLipServiceLiveCompilePanel,
    createTelemetryWidgetElements,
    updateTelemetryWidget,
    updateCondModeVisibility,
    reorderCanvasWidgets,
    ensureLipServiceSelectorRows,
    updateNodeFaceGeometry,
    computeNaturalHeight,
    applyAspectFromPuppeteer,
    syncFrontCombosFromEngine,
    buildHUDModeBadge,
    applyArmedDimmingRules
} from "./engines/ssg_lip_service_ui.js";

app.registerExtension({
    name: "SSG.SmartModules.LipService",
    async setup() {
        if (window._ssg_lip_service_hooks_installed) return;
        window._ssg_lip_service_hooks_installed = true;

        api.addEventListener("ssg_lip_service_executed", (event) => {
            const payload = event.detail;
            if (!payload || !app.graph?._nodes) return;

            const normalizedPayloadId = payload.node_id !== undefined && payload.node_id !== null
                ? String(payload.node_id).split(":").pop()
                : "";
            const targetNodes = collectLipServiceNodes(app.graph);
            for (const node of targetNodes) {
                const thisId = String(node.id);
                if (normalizedPayloadId && normalizedPayloadId !== thisId && payload.lane !== node.lane) {
                    continue;
                }
                const prevBoxCount = node.regionalEngine?.boxes?.size || 0;
                const prevBoxIds = node.regionalEngine?.boxes
                    ? Array.from(node.regionalEngine.boxes.keys()).sort((a, b) => a - b).join(",")
                    : "";

                if (payload.positive_prompt !== undefined) {
                    node._liveExecutedPositive = payload.positive_prompt;
                }
                if (payload.negative_prompt !== undefined) {
                    node._liveExecutedNegative = payload.negative_prompt;
                }
                if (payload.regional_prompts !== undefined) {
                    node._liveExecutedRegionalPrompts = payload.regional_prompts;
                }
                if (payload.aspect_ratio) {
                    node.regionalEngine.aspectRatio = payload.aspect_ratio;
                }
                if (Array.isArray(payload.regional_boxes) && payload.regional_boxes.length > 0) {
                    if (node.regionalEngine) {
                        node.regionalEngine.globalActor = "none";
                        node.regionalEngine.globalDnaPayload = null;
                        node.regionalEngine.isAutoGlobalActor = false;
                    }
                    if (node.properties) node.properties.global_actor = "none";
                }
                reconcileExecutedRegionalBoxes(node, payload);
                reconcileExecutedRolledSelections(node, payload);
                if (payload.cond_mode !== undefined && node.condMode === "AUTO") {
                    node.updateCondModeVisibility();
                }
                if (payload.catfish_face_prompts !== undefined) {
                    node.lastExpressionIntent = payload.catfish_face_prompts;
                }
                if (typeof node.syncFrontCombosFromEngine === "function") {
                    node.syncFrontCombosFromEngine();
                }
                if (node._activeChassisModal) {
                    const nextBoxCount = node.regionalEngine?.boxes?.size || 0;
                    const nextBoxIds = node.regionalEngine?.boxes
                        ? Array.from(node.regionalEngine.boxes.keys()).sort((a, b) => a - b).join(",")
                        : "";
                    const boxesChanged = (nextBoxCount !== prevBoxCount) || (nextBoxIds !== prevBoxIds);
                    if (boxesChanged && node._centerBayEl && typeof node.buildCenterStudio === "function") {
                        node.buildCenterStudio(node._centerBayEl);
                    } else {
                        node.regionalEngine?.renderCanvas?.();
                        node.regionalEngine?._updatePromptBarState?.();
                    }
                    if (typeof node.renderAccordionNavTree === "function") {
                        node.renderAccordionNavTree();
                    }
                    node.chipEngine?.refreshVisibleBadges?.(node._activeChassisModal.win);
                    node.renderPreviewDeck();
                    if (typeof node.updateAccordionBadges === "function") {
                        node.updateAccordionBadges();
                    }
                    if (typeof node.updateTokenHealthMeter === "function") {
                        node.updateTokenHealthMeter();
                    }
                    if (node._rightRailEl && typeof node.buildSettingsDeck === "function") {
                        node.buildSettingsDeck(node._rightRailEl);
                    }
                }
                if (typeof node.updateTelemetryWidget === "function") {
                    node.updateTelemetryWidget();
                }
                if (node._ssgCompilePanel) {
                    node._ssgCompilePanel.refresh();
                }
                node.setDirtyCanvas(true, true);
                app.graph?.setDirtyCanvas(true, true);
                app.canvas?.setDirty(true, true);
                const lane = node.lane !== undefined ? node.lane : 1;
                if (window.SSG_BUS?.channels?.[lane]) {
                    window.SSG_BUS.channels[lane].prompting = Object.assign(
                        {},
                        window.SSG_BUS.channels[lane].prompting || {},
                        payload
                    );
                }
                window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                    detail: { lane, source: "lip_service_executed" }
                }));
            }
        });

        const origQueuePrompt = app.queuePrompt;
        app.queuePrompt = async function () {
            if (app.graph?._nodes) {
                const activeLipNodes = collectLipServiceNodes(app.graph);
                for (const node of activeLipNodes) {
                    if (typeof node.flushPendingPromptSync === "function") {
                        node.flushPendingPromptSync();
                    }
                    node.sniffUpstreamHighway();
                    if (node.generatorEngine && node.generatorEngine.isArmed) {
                        const hasGlobalOnly = Boolean(typeof node.hasGlobalCharLoraOnly === "function" && node.hasGlobalCharLoraOnly());
                        const hasManualGlobalDna = Boolean(!hasGlobalOnly && typeof node.hasManualGlobalDnaLock === "function" && node.hasManualGlobalDnaLock());
                        if (hasGlobalOnly) {
                            node.castSize = "1";
                            node.generatorEngine.castSize = "1";
                            node.regionalEngine?.clearAllBoxes?.();
                            if (node.regionalEngine) {
                                node.regionalEngine.globalActor = "none";
                                node.regionalEngine.globalDnaPayload = null;
                                node.regionalEngine.isAutoGlobalActor = false;
                            }
                            if (node.properties) node.properties.global_actor = "none";
                        } else if (hasManualGlobalDna) {
                            node.castSize = "1";
                            node.generatorEngine.castSize = "1";
                        } else {
                            node.generatorEngine.castSize = node.castSize || "AUTO";
                        }
                        const lane = node.lane !== undefined ? node.lane : 1;
                        const loraChannel = window.SSG_BUS?.channels?.[lane]?.loras;
                        const loraStack = [
                            ...(Array.isArray(loraChannel?.stack) ? loraChannel.stack : []),
                            ...(Array.isArray(loraChannel?.regional_stack) ? loraChannel.regional_stack.map(x => Object.assign({}, x, { _from_regional_stack: true })) : [])
                        ];
                        node.generatorEngine.roll(loraStack, node);
                        node.onEngineStateSync();
                        if (node._activeChassisModal) {
                            if (node._centerBayEl) {
                                node.buildCenterStudio(node._centerBayEl);
                            }
                            node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                            node.renderPreviewDeck();
                            node.updateAccordionBadges();
                            node.applyArmedDimmingRules();
                        }
                    } else {
                        node.onEngineStateSync();
                    }
                    node._lastQueuedEditEpoch = node._localEditEpoch || 0;
                }
            }
            return origQueuePrompt.apply(this, arguments);
        };
    },

    async beforeRegisterNodeDef(nodeType, nodeData) {
        const isLipService =
            nodeData.name === "SSGLipService" ||
            nodeData.name?.toLowerCase() === "ssglipservice";
        if (!isLipService) {
            return;
        }

        const onNodeCreatedOrig = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            if (onNodeCreatedOrig) {
                onNodeCreatedOrig.apply(this, arguments);
            }
            const node = this;
            node._ssgModuleId = "ssg_module_lip_service";
            node.ssg_signature = { module_type: MODULE_TYPE, version: "4.6.0" };
            node.lane = DEFAULT_LANE;
            node.properties = node.properties || {};
            node.properties.bus_lane = DEFAULT_LANE;
            node.activeSlot = "A";
            node.contentRating = "SFW Only";
            node.castPairing = "Auto/Any";
            node.leadGender = "AUTO";
            node.castSize = "AUTO";
            node._manualCastSizeLock = false;
            node._busTelemetrySeq = 0;
            node._lastModalBusSyncSeq = 0;
            node.activeDialect = "AUTO";
            node.condMode = "AUTO";
            node.symbiosisActive = true;
            node._localEditEpoch = 0;
            node._lastQueuedEditEpoch = 0;
            node.activeQualityPills = { pos: new Set(), neg: new Set() };
            node.upstreamFamily = STANDALONE_LANE_ROSTER[DEFAULT_LANE];
            node._activeCheckpointName = "";
            node._persistedLoraTriggers = {};
            node._mutedRegionalBoxes = {};
            node._skipNextLoraVaultBackup = false;
            node._promptSyncTimer = null;
            node._promptSyncPending = false;
            node._serializedSlotJsonCache = {};
            node.bankSlots = {
                A: createEmptySlotPayload(),
                B: createEmptySlotPayload(),
                C: createEmptySlotPayload(),
                D: createEmptySlotPayload(),
                E: createEmptySlotPayload()
            };

            node.chipEngine = new SSGChipEngine({
                scope: "lip_service",
                nsfwEnabled: node.contentRating !== "SFW Only",
                contentRating: node.contentRating,
                symbiosisActive: node.symbiosisActive,
                castPairing: node.castPairing,
                onStateChange: () => node.onEngineStateSync(),
                onMediumEdit: () => {
                    node._lastRolledMediumId = null;
                    node._liveExecutedPositive = null;
                    if (typeof node.clearLiveExecutedCache === "function") {
                        node.clearLiveExecutedCache();
                    }
                    node._localEditEpoch = (node._localEditEpoch || 0) + 1;
                },
                onGlobalPoolEdit: (sectionId) => {
                    if (sectionId === "base_mediums") node._lastRolledMediumId = null;
                    else if (sectionId === "framing_ratios") node._lastRolledFramingLabel = null;
                    else if (sectionId === "shot_framing") node._lastRolledShotFramingLabel = null;
                    else if (sectionId === "vantage_composition") node._lastRolledVantageLabel = null;
                    else if (sectionId === "lens_aperture") node._lastRolledLensLabel = null;
                    node._localEditEpoch = (node._localEditEpoch || 0) + 1;
                },
                onCastSpawn: (count) => node.regionalEngine.spawnFromCast(count),
                onAspectUpdate: (ratio) => node.handleAspectUpdate(ratio),
                onExpressionUpdate: (intentKey) => node.handleExpressionUpdate(intentKey)
            });

            node.regionalEngine = new SSGRegionalEngine({
                hostNode: node,
                onBoxFocusChange: (boxIdx) => {
                    node.chipEngine.setActiveTargetBox(boxIdx);
                    if (node._activeChassisModal) {
                        updateRegionPillBar(node);
                        node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                        node.renderPreviewDeck();
                    }
                    node.updateTokenHealthMeter(); // <--- ADD THIS LINE
                },

                onManifestChange: () => node.onEngineStateSync(),
                onBoxRemoved: (boxId) => {
                    node.chipEngine.clearBoxSelections(boxId);
                    if (node._activeChassisModal) {
                        node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                    }
                    node.onEngineStateSync();
                },
                onAllBoxesCleared: () => {
                    node.chipEngine.clearAllRegionalSelections();
                    if (node._activeChassisModal) {
                        node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                    }
                    node.onEngineStateSync();
                },
                onGlobalPromptChange: (val) => {
                    const posW = node.widgets?.find(w => w.name === "positive_prompt");
                    if (posW && posW.value !== val) {
                        posW.value = val;
                        node._liveExecutedPositive = null;
                    }
                },
                onGlobalNegativeChange: (val) => {
                    const negW = node.widgets?.find(w => w.name === "negative_prompt");
                    if (negW && negW.value !== val) {
                        negW.value = val;
                        node._liveExecutedNegative = null;
                    }
                }
            });

            node.generatorEngine = new SSGGeneratorEngine(
                node.chipEngine,
                node.regionalEngine,
                {
                    hostNode: node,
                    castSize: node.castSize,
                    onRollComplete: () => node.onEngineStateSync()
                }
            );

            configureStandardChassis(node, {
                id: "ssg_module_settings_btn",
                label: "⚙ Advanced Settings",
                onClick: () => node.openStudioModal()
            }, CHASSIS_WIDTH_DECK);

            node._ssgCompilePanel = createFloatingPanelController({
                node,
                panelKey: `lip_service:${node.id ?? "0"}`,
                propKey: "ssg_floating_compile_panel",
                title: "SSG Lip Service — Live Prompt Compile",
                subtitle: `B${node.lane ?? 1}`,
                defaultRect: { x: null, y: 120, width: 420, height: 480 },
                minWidth: 300,
                minHeight: 200,
                onRefreshBody: (bodyEl) => renderLipServiceLiveCompilePanel(node, bodyEl)
            });
            const popoutRow = replaceSettingsWidgetWithPopoutRow(node, {
                widgetId: "ssg_module_settings_btn",
                buttonLabel: "⚙ Advanced Settings",
                onSettingsClick: () => node.openStudioModal(),
                onEyeToggle: () => node._ssgCompilePanel?.toggle?.(),
                eyeTitle: "Pop out / close Live Prompt Compile panel",
                width: CHASSIS_WIDTH_DECK
            });
            node._lipSettingsBtn = popoutRow?.settingsBtn || null;
            node._syncLipSettingsGate = function (force = false) {
                const btn = this._lipSettingsBtn;
                if (!btn) return;
                const { missing, reasons } = diagnoseLipServiceCompanions(this);
                const gated = missing.length > 0;
                const sig = missing.join("|");
                if (!force && this._lastLipGateSig === sig && Boolean(btn.disabled) === gated) return;
                const prevSig = this._lastLipGateSig;
                this._lastLipGateSig = sig;
                btn.disabled = gated;
                btn.style.opacity = gated ? "0.45" : "";
                btn.style.cursor = gated ? "not-allowed" : "";
                btn.title = gated
                    ? `Advanced Settings locked — requires active: ${missing.join(", ")}`
                    : "Open Lip Service Studio";
                if (prevSig !== sig) {
                    if (gated) {
                        const details = missing.map(label => `${label}: ${reasons[label] || "unavailable"}`).join("; ");
                        console.debug(`[SSG Lip Service] Advanced Settings gate locked (${details})`);
                    } else if (prevSig !== undefined) {
                        console.debug("[SSG Lip Service] Advanced Settings gate unlocked (all companions active)");
                    }
                }
            };
            node._syncLipSettingsGate();
            if (popoutRow?.eyeBtn) {
                node._ssgCompilePanel.bindEyeButton(popoutRow.eyeBtn);
            }

            suppressDomManifest(node, ["deck_config"]);

            const { container: telemetryContainer, status: statusBadge } = createTelemetryWidgetElements();
            node._telemetryWidgetElements = {
                container: telemetryContainer,
                status: statusBadge
            };

            const telemetryDomWidget = node.addDOMWidget("ssg_lip_telemetry_widget", "custom", telemetryContainer, {
                hideOnZoom: false,
                serialize: false
            });

            telemetryDomWidget.computeSize = function () {
                return [CHASSIS_WIDTH_DECK, 38];
            };

            // ── Native Front-Panel Combo Controls (Bi-Directional Mirroring) ──
            // Direct section-scoped card search helper
            node._findDeckCard = (sectionId, labelOrRatio) => findDeckCard(node, sectionId, labelOrRatio);

            const framingWidget = node.addWidget("combo", "aspect_ratio", "None", function (val) {
                if (node._suppressComboSync) return;
                if (isAspectLockedByPuppeteer(node)) {
                    return;
                }
                node._suppressComboSync = true;
                clearSectionFromBox(node, "framing_ratios", 0);

                if (!val || val === "None") {
                    node._lastRolledFramingLabel = null;
                    if (typeof node.chipEngine.setRolledFraming === "function") node.chipEngine.setRolledFraming(null);
                    node.handleAspectUpdate("1:1");
                } else {
                    const match = val.match(/\b(\d+(?:\.\d+)?:\d+(?:\.\d+)?)\b/);
                    const ratio = match ? match[1] : "1:1";
                    const card = node._findDeckCard("framing_ratios", val);
                    if (card) {
                        node._lastRolledFramingLabel = card.label || val;
                        if (typeof node.chipEngine.setRolledFraming === "function") node.chipEngine.setRolledFraming(card.card_id);
                        if (node.generatorEngine?.isArmed) {
                            let pool = node.chipEngine.armedCandidatePools.get("framing_ratios");
                            if (!pool) {
                                pool = new Set();
                                node.chipEngine.armedCandidatePools.set("framing_ratios", pool);
                            }
                            pool.add(card.card_id);
                        }
                        node.chipEngine.setChip(card.card_id, 0, true);
                    }
                    node.handleAspectUpdate(ratio);
                }
                node._suppressComboSync = false;
                node.onEngineStateSync();
                if (node._activeChassisModal) {
                    node.renderAccordionNavTree();
                    node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                }
            }, { values: FRAMING_OPTIONS });

            node.applyAspectFromPuppeteer = function (ratio, options = {}) {
                return applyAspectFromPuppeteer(node, ratio, options, framingWidget);
            };

            const mediumWidget = node.addWidget("combo", "base_medium", "None", function (val) {
                if (node._suppressComboSync) return;
                node._suppressComboSync = true;
                node._lastRolledMediumId = null;
                node._liveExecutedPositive = null;
                if (typeof node.clearLiveExecutedCache === "function") {
                    node.clearLiveExecutedCache();
                }
                if (node.chipEngine?.selections instanceof Map) {
                    for (const [cId, boxSet] of Array.from(node.chipEngine.selections.entries())) {
                        const item = node.chipEngine.cardLookup?.get(cId);
                        if (item?.section?.section_id === "base_mediums" && boxSet.has(0)) {
                            boxSet.delete(0);
                            if (boxSet.size === 0) node.chipEngine.selections.delete(cId);
                        }
                    }
                }

                if (!val || val === "None") {
                    node.chipEngine.setMediumSelection(null, false);
                    node._lastRolledMediumId = null;
                } else {
                    const catalogMatch = (node.chipEngine?.standardMediumCatalog || []).find(
                        m => m.label === val || m.id === val
                    );
                    const card = node._findDeckCard("base_mediums", val);
                    const targetId = card?.card_id || catalogMatch?.id || null;
                    if (targetId) {
                        node.chipEngine.setMediumSelection(targetId, true);
                    }
                }
                node._suppressComboSync = false;
                node.onEngineStateSync();
                if (node._activeChassisModal) {
                    node.renderAccordionNavTree();
                    node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                    node.renderPreviewDeck();
                }
            }, { values: MEDIUM_OPTIONS });

            const angleWidget = node.addWidget("combo", "camera_angle", "None", function (val) {
                if (node._suppressComboSync) return;
                node._suppressComboSync = true;
                clearSectionFromBox(node, "vantage_composition", 0);

                if (!val || val === "None") {
                    node._lastRolledVantageLabel = null;
                    if (typeof node.chipEngine.setRolledVantage === "function") node.chipEngine.setRolledVantage(null);
                } else {
                    const card = node._findDeckCard("vantage_composition", val);
                    if (card) {
                        node._lastRolledVantageLabel = card.label || val;
                        if (typeof node.chipEngine.setRolledVantage === "function") node.chipEngine.setRolledVantage(card.card_id);
                        if (node.generatorEngine?.isArmed) {
                            let pool = node.chipEngine.armedCandidatePools.get("vantage_composition");
                            if (!pool) {
                                pool = new Set();
                                node.chipEngine.armedCandidatePools.set("vantage_composition", pool);
                            }
                            pool.add(card.card_id);
                        }
                        node.chipEngine.setChip(card.card_id, 0, true);
                    }
                }
                node._suppressComboSync = false;
                node.onEngineStateSync();
                if (node._activeChassisModal) {
                    node.renderAccordionNavTree();
                    node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                }
            }, { values: ANGLE_OPTIONS });

            const lensWidget = node.addWidget("combo", "lens_aperture", "None", function (val) {
                if (node._suppressComboSync) return;
                node._suppressComboSync = true;
                clearSectionFromBox(node, "lens_aperture", 0);

                if (!val || val === "None") {
                    node._pendingLensAperture = "None";
                    node._lastRolledLensLabel = null;
                    if (typeof node.chipEngine.setRolledLens === "function") node.chipEngine.setRolledLens(null);
                } else {
                    node._pendingLensAperture = val;
                    const card = node._findDeckCard("lens_aperture", val);
                    const targetId = card?.card_id || LENS_LABEL_TO_ID[val] || null;
                    node._lastRolledLensLabel = card?.label || val;
                    if (typeof node.chipEngine.setRolledLens === "function") node.chipEngine.setRolledLens(targetId);
                    if (node.generatorEngine?.isArmed && targetId && targetId !== "lens_none") {
                        let pool = node.chipEngine.armedCandidatePools.get("lens_aperture");
                        if (!pool) {
                            pool = new Set();
                            node.chipEngine.armedCandidatePools.set("lens_aperture", pool);
                        }
                        pool.add(targetId);
                    }
                    if (card && card.card_id !== "lens_none") {
                        node.chipEngine.setChip(card.card_id, 0, true);
                    }
                }
                node._suppressComboSync = false;
                node.onEngineStateSync();
                if (node._activeChassisModal) {
                    node.renderAccordionNavTree();
                    node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                }
            }, { values: LENS_OPTIONS });

            const shotFramingWidget = node.addWidget("combo", "shot_framing", SHOT_FRAMING_OPTIONS[0], function (val) {
                if (node._suppressComboSync) return;
                node._suppressComboSync = true;
                clearSectionFromBox(node, "shot_framing", 0);

                const autoLabel = SHOT_FRAMING_OPTIONS[0];
                if (!val || val === autoLabel || val === "None") {
                    node._pendingShotFraming = autoLabel;
                    node._lastRolledShotFramingLabel = null;
                    if (typeof node.chipEngine.setRolledShotFraming === "function") node.chipEngine.setRolledShotFraming(null);
                } else {
                    node._pendingShotFraming = val;
                    const card = node._findDeckCard("shot_framing", val);
                    const targetId = card?.card_id || SHOT_FRAMING_LABEL_TO_ID[val] || null;
                    node._lastRolledShotFramingLabel = card?.label || val;
                    if (typeof node.chipEngine.setRolledShotFraming === "function") node.chipEngine.setRolledShotFraming(targetId);
                    if (node.generatorEngine?.isArmed && targetId && targetId !== "shot_auto") {
                        let pool = node.chipEngine.armedCandidatePools.get("shot_framing");
                        if (!pool) {
                            pool = new Set();
                            node.chipEngine.armedCandidatePools.set("shot_framing", pool);
                        }
                        pool.add(targetId);
                    }
                    if (card && card.card_id !== "shot_auto") {
                        node.chipEngine.setChip(card.card_id, 0, true);
                    } else if (targetId && targetId !== "shot_auto") {
                        node.chipEngine.selections.set(targetId, new Set([0]));
                    }
                }
                node._suppressComboSync = false;
                node.onEngineStateSync();
                if (node._activeChassisModal) {
                    node.renderAccordionNavTree();
                    node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                }
            }, { values: SHOT_FRAMING_OPTIONS, serialize: false });
            if (shotFramingWidget) {
                shotFramingWidget.serialize = false;
                shotFramingWidget.options = Object.assign({}, shotFramingWidget.options, { serialize: false });
            }

            ensureLipServiceSelectorRows(node);

            // Bi-Directional: Sync modal clicks & armed rolls back to combo widgets
            node.syncFrontCombosFromEngine = function () {
                syncFrontCombosFromEngine(node);
            };

            node.updateTelemetryWidget = function () {
                updateTelemetryWidget(node);
            };

            node.reorderCanvasWidgets();

            const targetSocketWidget = node.widgets?.find(w => w.name === "target_socket");
            if (targetSocketWidget && !targetSocketWidget._ssgLipTargetHooked) {
                const origCallback = targetSocketWidget.callback;
                targetSocketWidget.callback = function (val) {
                    if (origCallback) origCallback.apply(this, arguments);
                    node.properties = node.properties || {};
                    node.properties.target_socket = val;
                    node.syncBusLaneFromSocket(val);
                    if (!val || val === "None" || val === "Unbound") {
                        node.sniffUpstreamHighway();
                        node.syncLoraTriggersFromBus();
                        node.onEngineStateSync();
                    }
                };
                targetSocketWidget._ssgLipTargetHooked = true;
            }

            const posW = node.widgets?.find(w => w.name === "positive_prompt");
            if (posW) {
                const origPosCb = posW.callback;
                posW.callback = function () {
                    if (origPosCb) origPosCb.apply(this, arguments);
                    if (node._isConfiguring) return; // Suppress during workflow load
                    node._liveExecutedPositive = null;
                    const val = posW.value || "";
                    if (node.regionalEngine) {
                        node.regionalEngine.globalPrompt = val;
                        if (node.regionalEngine.promptInputElement && node.regionalEngine.activeBoxIndex === 0) {
                            node.regionalEngine.promptInputElement.value = val;
                        }
                    }
                    if (typeof node.updateTokenHealthMeter === "function") {
                        node.updateTokenHealthMeter();
                    }
                    node._schedulePromptStateSync();
                };
            }

            const negW = node.widgets?.find(w => w.name === "negative_prompt");
            if (negW) {
                const origNegCb = negW.callback;
                negW.callback = function () {
                    if (origNegCb) origNegCb.apply(this, arguments);
                    if (node._isConfiguring) return; // Suppress during workflow load
                    node._liveExecutedNegative = null;
                    const val = negW.value || "";
                    if (node.regionalEngine) {
                        node.regionalEngine.globalNegative = val;
                        if (node.regionalEngine.negativeInputElement && node.regionalEngine.activeBoxIndex === 0) {
                            node.regionalEngine.negativeInputElement.value = val;
                        }
                    }
                    if (typeof node.updateTokenHealthMeter === "function") {
                        node.updateTokenHealthMeter();
                    }
                    node._schedulePromptStateSync();
                };
            }

            node.seedQualityPills();
            node.loadStockDecks();
            node.bindBusHooks();

            node.computeNaturalHeight = function () {
                return computeNaturalHeight(this);
            };

            node.computeSize = function () {
                const h = node.computeNaturalHeight ? node.computeNaturalHeight() : 280;
                return [CHASSIS_WIDTH_DECK, h];
            };

            // Bus sync and highway sniffing are deferred until workflow hydration completes
            node._isHydrated = false;

            // Fresh node fallback: if not loading a workflow, hydrate cleanly after synchronous configure
            queueMicrotask(() => {
                if (!node._isConfiguring && !node._isHydrated) {
                    node._isHydrated = true;
                    const targetSocket = node.properties?.target_socket ||
                        node.widgets?.find(w => w.name === "target_socket")?.value;
                    if (targetSocket && targetSocket !== "None") {
                        node.syncBusLaneFromSocket(targetSocket);
                    }
                    node.sniffUpstreamHighway();
                    node.syncLoraTriggersFromBus();
                    node.updateCondModeVisibility();
                    node.updateTelemetryWidget();
                    node.onEngineStateSync();
                    if (typeof node._syncLipSettingsGate === "function") {
                        node._syncLipSettingsGate(true);
                    }
                }
            });
        };

        const onRemovedOrig = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            if (onRemovedOrig) onRemovedOrig.apply(this, arguments);
            const node = this;
            if (node._promptSyncTimer) {
                clearTimeout(node._promptSyncTimer);
                node._promptSyncTimer = null;
            }
            node._promptSyncPending = false;
            if (typeof node._busUnsubscribe === "function") {
                node._busUnsubscribe();
                node._busUnsubscribe = null;
            }
            unbindBusHooks(node);
            if (node.regionalEngine && typeof node.regionalEngine.cleanup === "function") {
                node.regionalEngine.cleanup();
            }
            if (node._activeChassisModal && typeof node._activeChassisModal.close === "function") {
                node._activeChassisModal.close();
            }
            if (node._ssgCompilePanel) {
                try { node._ssgCompilePanel.destroy(); } catch (_) {}
                node._ssgCompilePanel = null;
            }
        };

        const origOnSerialize = nodeType.prototype.onSerialize;
        nodeType.prototype.onSerialize = function (info) {
            if (origOnSerialize) {
                origOnSerialize.apply(this, arguments);
            }
            const node = this;
            if (typeof node.flushPendingPromptSync === "function") {
                node.flushPendingPromptSync();
            }
            info.properties = info.properties || {};

            // Authoritative persistence: stamp raw state directly into LiteGraph properties
            const slotPayload = node.exportSlotPayload();
            node.bankSlots[node.activeSlot] = slotPayload;
            
            const manifest = node.regionalEngine ? node.regionalEngine.exportManifest() : null;
            const persistedLoraTriggers = clonePersistedLoraTriggers(node._persistedLoraTriggers);
            const mutedRegionalBoxes = cloneMutedRegionalBoxes(node._mutedRegionalBoxes);
            const deckConfig = {
                active_slot: node.activeSlot,
                slots: node.bankSlots,
                current: slotPayload,
                persisted_lora_triggers: persistedLoraTriggers,
                muted_regional_boxes: mutedRegionalBoxes
            };

            // Mirror synchronously to both node.properties and serialization payload
            node.properties.ssg_regional_manifest = manifest;
            node.properties.ssg_deck_config = deckConfig;
            node.properties.persisted_lora_triggers = persistedLoraTriggers;
            node.properties.muted_regional_boxes = mutedRegionalBoxes;
            node.properties.upstream_family = node.upstreamFamily;

            info.properties.ssg_regional_manifest = manifest;
            info.properties.ssg_deck_config = deckConfig;
            info.properties.persisted_lora_triggers = persistedLoraTriggers;
            info.properties.muted_regional_boxes = mutedRegionalBoxes;
            info.properties.upstream_family = node.upstreamFamily;
            if (node._ssgCompilePanel) {
                node._ssgCompilePanel.writeToProperties(info.properties);
            }
        };

        const origOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function (info) {
            const node = this;
            node._isConfiguring = true;
            node._isHydrated = false;

            if (origOnConfigure) {
                origOnConfigure.apply(this, arguments);
            }

            // 1. Resolve source of truth (info.properties > deck_config widget)
            let configData = info?.properties?.ssg_deck_config || node.properties?.ssg_deck_config;
            if (!configData) {
                const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
                if (cfgWidget && cfgWidget.value) {
                    try {
                        configData = typeof cfgWidget.value === "string" ? JSON.parse(cfgWidget.value) : cfgWidget.value;
                    } catch (err) {
                        console.warn("[SSG Lip Service] Error parsing fallback deck_config:", err);
                    }
                }
            }

            // 2. Synchronous payload unpacking
            if (configData && typeof configData === "object") {
                if (configData.slots && typeof configData.slots === "object") {
                    node.bankSlots = Object.assign(node.bankSlots || {}, configData.slots);
                }
                if (configData.active_slot && node.bankSlots[configData.active_slot]) {
                    node.activeSlot = configData.active_slot;
                }
                const activePayload = configData.current || node.bankSlots[node.activeSlot];
                if (activePayload) {
                    const hydratedPayload = Object.assign({}, activePayload);
                    if (!hydratedPayload.persisted_lora_triggers) {
                        const fallbackVault = configData.persisted_lora_triggers ||
                            info?.properties?.persisted_lora_triggers ||
                            node.properties?.persisted_lora_triggers;
                        if (fallbackVault && typeof fallbackVault === "object") {
                            hydratedPayload.persisted_lora_triggers = fallbackVault;
                        }
                    }
                    if (!hydratedPayload.muted_regional_boxes) {
                        const fallbackMuted = configData.muted_regional_boxes ||
                            info?.properties?.muted_regional_boxes ||
                            node.properties?.muted_regional_boxes;
                        if (fallbackMuted && typeof fallbackMuted === "object") {
                            hydratedPayload.muted_regional_boxes = fallbackMuted;
                        }
                    }
                    node.importSlotPayload(hydratedPayload);
                    if (activePayload.regional_state && node.regionalEngine) {
                        node.regionalEngine.deserialize(activePayload.regional_state);
                    }
                }
            } else {
                const directVault = info?.properties?.persisted_lora_triggers || node.properties?.persisted_lora_triggers;
                if (directVault && typeof directVault === "object") {
                    node._persistedLoraTriggers = clonePersistedLoraTriggers(directVault);
                    node._skipNextLoraVaultBackup = true;
                }
                const directMuted = info?.properties?.muted_regional_boxes || node.properties?.muted_regional_boxes;
                if (directMuted && typeof directMuted === "object") {
                    node._mutedRegionalBoxes = cloneMutedRegionalBoxes(directMuted);
                }
            }

            // Restore persistent upstream family to prevent cross-cluster false wipes
            const savedFamily = info?.properties?.upstream_family || node.properties?.upstream_family;
            if (savedFamily) {
                node.upstreamFamily = savedFamily;
            }

            // Fallback: If regional manifest was stored standalone in properties
            const directManifest = info?.properties?.ssg_regional_manifest || node.properties?.ssg_regional_manifest;
            if (directManifest && node.regionalEngine && (!node.regionalEngine.boxes || node.regionalEngine.boxes.size === 0)) {
                node.regionalEngine.deserialize(directManifest.manifest ? directManifest : { manifest: directManifest });
            }

            if (node.properties?.global_actor && node.regionalEngine) {
                node.regionalEngine.globalActor = node.properties.global_actor;
            }

            // 3. Release hydration latch & grant startup immunity
            node._isConfiguring = false;
            node._isHydrated = true;
            node._workflowHydrated = true;

            if (node._ssgCompilePanel) {
                node._ssgCompilePanel.syncFromProperties(info?.properties || node.properties);
            }

            // 4. Synchronous execution in deterministic sequence (defer cross-node bus sync while hydrating)
            const targetSocket = node.properties?.target_socket ||
                node.widgets?.find(w => w.name === "target_socket")?.value;
            if (isCanvasHydrating(node)) {
                resolveLiveLipServiceLane(node);
                node.updateCondModeVisibility();
            } else {
                if (targetSocket && targetSocket !== "None") {
                    node.syncBusLaneFromSocket(targetSocket);
                }
                node.sniffUpstreamHighway();
                node.syncLoraTriggersFromBus({ skipBackup: true });
                node.updateCondModeVisibility();
                node.updateTelemetryWidget();
                node.onEngineStateSync();
                if (typeof node._syncLipSettingsGate === "function") {
                    node._syncLipSettingsGate(true);
                }

                // Clear startup immunity after the graph has stabilized
                queueMicrotask(() => {
                    node._workflowHydrated = false;
                    if (typeof node._syncLipSettingsGate === "function") {
                        node._syncLipSettingsGate(true);
                    }
                });
            }
        };

        nodeType.prototype.resolveEffectiveCondMode = function () {
            return resolveEffectiveCondMode(this);
        };

        nodeType.prototype.updateCondModeVisibility = function () {
            updateCondModeVisibility(this);
        };

        nodeType.prototype.reorderCanvasWidgets = function () {
            reorderCanvasWidgets(this);
        };

        nodeType.prototype.updateNodeFaceGeometry = function () {
            updateNodeFaceGeometry(this);
        };

        nodeType.prototype.resolveDialectKey = function () {
            return resolveDialectKey(this);
        };

        nodeType.prototype.seedQualityPills = function () {
            seedQualityPills(this);
        };

        nodeType.prototype.getHUDModeBadge = function () {
            return buildHUDModeBadge(this);
        };

        const origOnDrawForeground = nodeType.prototype.onDrawForeground;
        nodeType.prototype.onDrawForeground = function (ctx) {
            if (typeof this._syncLipSettingsGate === "function") {
                this._syncLipSettingsGate();
            }
            if (origOnDrawForeground) {
                origOnDrawForeground.apply(this, arguments);
            }
        };

        const origOnMouseDown = nodeType.prototype.onMouseDown;
        nodeType.prototype.onMouseDown = function (e, pos) {
            if (origOnMouseDown) {
                return origOnMouseDown.apply(this, arguments);
            }
        };

        nodeType.prototype.syncBusLaneFromSocket = function (targetSocket) {
            syncBusLaneFromSocket(this, targetSocket);
        };

        nodeType.prototype.syncLoraTriggersFromBus = function (options) {
            const prevBoxCount = this.regionalEngine?.boxes?.size || 0;
            const prevBoxIds = this.regionalEngine?.boxes
                ? Array.from(this.regionalEngine.boxes.keys()).sort((a, b) => a - b).join(",")
                : "";
            const res = syncLoraTriggersFromBus(this, Object.assign({}, options, { deferModalRefresh: true }));
            const isArmed = Boolean(this.generatorEngine?.isArmed);
            const hasGlobalOnly = Boolean(isArmed && this.hasGlobalCharLoraOnly());
            const lockFlipped = (this._lastGlobalCharLoraLock !== hasGlobalOnly);
            this._lastGlobalCharLoraLock = hasGlobalOnly;
            if (hasGlobalOnly) {
                this.castSize = "1";
                if (this.generatorEngine) this.generatorEngine.castSize = "1";
                if (this.regionalEngine?.boxes && this.regionalEngine.boxes.size > 0) {
                    this.regionalEngine.clearAllBoxes();
                }
                if (this.regionalEngine) {
                    this.regionalEngine.globalActor = "none";
                    this.regionalEngine.globalDnaPayload = null;
                    this.regionalEngine.isAutoGlobalActor = false;
                }
                if (this.properties) this.properties.global_actor = "none";
                this.onEngineStateSync();
            }
            refreshModalAfterLoraSync(this, prevBoxCount, prevBoxIds, lockFlipped);
            return res;
        };

        nodeType.prototype.clearLiveExecutedCache = function () {
            this._liveExecutedPositive = null;
            this._liveExecutedNegative = null;
            this._liveExecutedRegionalPrompts = null;
            if (this.regionalEngine?.boxes) {
                for (const box of this.regionalEngine.boxes.values()) {
                    if (box && box.compiled_prompt) {
                        box.compiled_prompt = "";
                    }
                }
            }
        };

        nodeType.prototype.getCharacterLoraStacks = function () {
            return getCharacterLoraStacks(this);
        };

        nodeType.prototype.hasGlobalCharLoraOnly = function () {
            return hasGlobalCharLoraOnly(this);
        };

        nodeType.prototype.hasManualGlobalDnaLock = function () {
            return hasManualGlobalDnaLock(this);
        };

        nodeType.prototype.getActiveCharacterLoras = function () {
            return getActiveCharacterLoras(this);
        };

        nodeType.prototype.syncAutoCastSizeIdle = function (charLoraCountOverride = null) {
            syncAutoCastSizeIdle(this, charLoraCountOverride);
        };

        nodeType.prototype.bindBusHooks = function () {
            bindBusHooks(this);
        };

        nodeType.prototype.sniffUpstreamHighway = function () {
            sniffUpstreamHighway(this);
        };

        nodeType.prototype._hydrateDnaVaultFromPayload = async function (dnaData) {
            return hydrateDnaVaultFromPayload(this, dnaData);
        };

        nodeType.prototype.loadStockDecks = async function () {
            const node = this;
            try {
                await ensureModelMatrixLoaded();

                // Fetch Wildcards, Themes, and DNA Vault Concurrently
                const [deckRes, themeRes, dnaRes] = await Promise.all([
                    api.fetchApi("/ssg/wildcards/list").catch(() => ({ ok: false })),
                    api.fetchApi("/ssg/themes/list").catch(() => ({ ok: false })),
                    api.fetchApi("/ssg/dna_chars").catch(() => ({ ok: false }))
                ]);

                if (deckRes.ok) {
                    const deckData = await deckRes.json();
                    if (Array.isArray(deckData)) {
                        node.chipEngine.registerDecks(deckData);
                        if (!node.generatorEngine?.isArmed && node._pendingLensAperture && node._pendingLensAperture !== "None") {
                            const hasLensSel = Array.from(node.chipEngine.selections.keys()).some(
                                id => id !== "lens_none" && (node.chipEngine.cardLookup.get(id)?.section?.section_id === "lens_aperture" || Boolean(LENS_ID_TO_LABEL[id]))
                            );
                            if (!hasLensSel) {
                                const card = node._findDeckCard("lens_aperture", node._pendingLensAperture);
                                if (card && card.card_id !== "lens_none") {
                                    node.chipEngine.setChip(card.card_id, 0, true);
                                }
                            }
                        }
                        if (typeof node.syncFrontCombosFromEngine === "function") {
                            node.syncFrontCombosFromEngine();
                        }
                        if (node._activeChassisModal) {
                            node.renderAccordionNavTree();
                        }
                    }
                }

                if (themeRes.ok) {
                    const themeData = await themeRes.json();
                    if (Array.isArray(themeData)) {
                        node.availableThemes = themeData;
                        node.chipEngine.setAvailableThemes(themeData);
                    }
                }

                if (dnaRes.ok) {
                    const dnaData = await dnaRes.json();
                    await node._hydrateDnaVaultFromPayload(dnaData);
                }
            } catch (err) {
                console.warn("[SSG Lip Service] Stock deck / DNA fetch deferred:", err);
            }
        };

        nodeType.prototype.refreshDnaVault = async function () {
            const node = this;
            try {
                const res = await api.fetchApi("/ssg/dna_chars");
                if (res.ok) {
                    const dnaData = await res.json();
                    await node._hydrateDnaVaultFromPayload(dnaData);
                }
            } catch (err) {
                console.warn("[SSG Lip Service] DNA vault refresh failed:", err);
            }
        };

        nodeType.prototype.recompileAttachedDNA = function (targetDialect = null) {
            const node = this;
            if (node.regionalEngine && typeof node.regionalEngine.recompileAttachedDNA === "function") {
                return node.regionalEngine.recompileAttachedDNA(targetDialect || node.resolveDialectKey());
            }
            return null;
        };

        nodeType.prototype.switchSlot = function (newSlot) {
            const node = this;
            if (!newSlot || node.activeSlot === newSlot) return;
            if (typeof node.flushPendingPromptSync === "function") {
                node.flushPendingPromptSync();
            }
            node.bankSlots[node.activeSlot] = node.exportSlotPayload();
            node.activeSlot = newSlot;
            node.clearLiveExecutedCache();
            const targetData = node.bankSlots[newSlot] || createEmptySlotPayload();
            node.importSlotPayload(targetData);

            // Purge any unpinned isAutoActor / isAutoCast residue that does not match the active bank or cast size
            if (node.regionalEngine?.boxes) {
                const effCast = String(node.castSize || "AUTO").toUpperCase();
                if (effCast === "1") {
                    node.regionalEngine.clearAutoRolledState?.();
                } else if (effCast !== "AUTO") {
                    const maxN = Math.max(1, Math.min(6, Number(effCast) || 1));
                    for (const [bid, box] of Array.from(node.regionalEngine.boxes.entries())) {
                        if (bid > maxN && !node.regionalEngine._isManualBox?.(box)) {
                            node.regionalEngine.boxes.delete(bid);
                            node.chipEngine?.clearBoxSelections?.(bid);
                        }
                    }
                } else if (!node.generatorEngine?.isArmed && !node._manualCastSizeLock) {
                    node.regionalEngine.clearAutoRolledState?.();
                    node.syncAutoCastSizeIdle?.();
                }
            }

            node.onEngineStateSync();
            node.setDirtyCanvas(true, true);
            if (node._bankCockpit) {
                node._bankCockpit.updateVisuals();
            }
            if (node._activeChassisModal) {
                if (node._centerBayEl) node.buildCenterStudio(node._centerBayEl);
                node.renderAccordionNavTree();
                node.updateAccordionBadges();
                if (node._rightRailEl) node.buildSettingsDeck(node._rightRailEl);
                node.renderPreviewDeck();
                node.updateTokenHealthMeter();
            }
            updateHUDState(app);
            node.updateTelemetryWidget();
        };

        nodeType.prototype.exportSlotPayload = function () {
            return exportSlotPayload(this);
        };

        nodeType.prototype.importSlotPayload = function (payload = {}) {
            importSlotPayload(this, payload);
        };

        nodeType.prototype._schedulePromptStateSync = function (delayMs = 180) {
            const node = this;
            if (node._isConfiguring || !node._isHydrated) return;
            if (typeof node.updateTokenHealthMeter === "function") {
                node.updateTokenHealthMeter();
            }
            node._promptSyncPending = true;
            if (node._promptSyncTimer) {
                clearTimeout(node._promptSyncTimer);
                node._promptSyncTimer = null;
            }
            node._promptSyncTimer = setTimeout(() => {
                node._promptSyncTimer = null;
                if (!node._promptSyncPending) return;
                node._promptSyncPending = false;
                node.onEngineStateSync();
            }, delayMs);
        };

        nodeType.prototype.flushPendingPromptSync = function (forceSync = false) {
            const node = this;
            const hadPending = Boolean(node._promptSyncPending || node._promptSyncTimer);
            if (node._promptSyncTimer) {
                clearTimeout(node._promptSyncTimer);
                node._promptSyncTimer = null;
            }
            node._promptSyncPending = false;
            if (hadPending || forceSync) {
                node.onEngineStateSync();
                return true;
            }
            return false;
        };

        nodeType.prototype.onEngineStateSync = function () {
            const node = this;
            if (node._isConfiguring || !node._isHydrated) return;
            if (node._promptSyncTimer) {
                clearTimeout(node._promptSyncTimer);
                node._promptSyncTimer = null;
            }
            node._promptSyncPending = false;
            node._localEditEpoch = (node._localEditEpoch || 0) + 1;
            node.clearLiveExecutedCache();

            if (typeof node.syncFrontCombosFromEngine === "function") {
                node.syncFrontCombosFromEngine();
            }

            const isDiTDialect = (typeof node.resolveDialectKey === "function" && node.resolveDialectKey() === "NATURAL");
            const qualW = node.widgets?.find(w => w.name === "auto_quality");
            if (qualW) qualW.disabled = isDiTDialect;

            const aspectLockedByPuppeteer = isAspectLockedByPuppeteer(node);
            const aspectWidget = node.widgets?.find(w => w.name === "aspect_ratio");
            if (aspectWidget) aspectWidget.disabled = aspectLockedByPuppeteer;
            node._syncSelectorRowVisuals?.();

            // Sync Box 0 global prompts back to the canvas textarea widgets if modal modified them
            if (node.regionalEngine && !node._suppressPromptSync) {
                node._suppressPromptSync = true;
                const posW = node.widgets?.find(w => w.name === "positive_prompt");
                if (posW && node.regionalEngine.globalPrompt !== undefined && posW.value !== node.regionalEngine.globalPrompt) {
                    posW.value = node.regionalEngine.globalPrompt;
                }
                const negW = node.widgets?.find(w => w.name === "negative_prompt");
                if (negW && node.regionalEngine.globalNegative !== undefined && negW.value !== node.regionalEngine.globalNegative) {
                    negW.value = node.regionalEngine.globalNegative;
                }
                node._suppressPromptSync = false;
            }

            const compiledPosStr = node.compilePositivePrompt();
            const compiledNegStr = node.compileNegativePrompt();
            const compiledPayload = node.exportSlotPayload();

            if (!node._isSyncingFromLoraBus) {
                mirrorLoraTriggersToToolbox(node);
            }

            node.bankSlots[node.activeSlot] = compiledPayload;

            const cfgWidget = node.widgets?.find(w => w.name === "deck_config");
            if (cfgWidget) {
                const lane = node.lane !== undefined ? node.lane : 1;
                const nagEnabled = Boolean(window.SSG_BUS?.channels?.[lane]?.sampling?.nag_enabled);
                if (!node._serializedSlotJsonCache || typeof node._serializedSlotJsonCache !== "object") {
                    node._serializedSlotJsonCache = {};
                }
                const slotKeys = Object.keys(node.bankSlots || {});
                const slotPairs = [];
                for (const sk of slotKeys) {
                    const slotObj = node.bankSlots[sk];
                    if (sk === node.activeSlot) {
                        const activeJson = JSON.stringify(slotObj);
                        node._serializedSlotJsonCache[sk] = { ref: slotObj, json: activeJson };
                        slotPairs.push(`${JSON.stringify(sk)}:${activeJson}`);
                    } else {
                        const cached = node._serializedSlotJsonCache[sk];
                        if (cached && cached.ref === slotObj && typeof cached.json === "string") {
                            slotPairs.push(`${JSON.stringify(sk)}:${cached.json}`);
                        } else {
                            const slotJson = JSON.stringify(slotObj);
                            node._serializedSlotJsonCache[sk] = { ref: slotObj, json: slotJson };
                            slotPairs.push(`${JSON.stringify(sk)}:${slotJson}`);
                        }
                    }
                }
                const currentObj = Object.assign({}, compiledPayload, {
                    compiled_positive: compiledPosStr,
                    compiled_negative: compiledNegStr
                });
                const loraVaultJson = JSON.stringify(clonePersistedLoraTriggers(node._persistedLoraTriggers));
                const mutedBoxesJson = JSON.stringify(cloneMutedRegionalBoxes(node._mutedRegionalBoxes));
                cfgWidget.value =
                    `{"active_slot":${JSON.stringify(node.activeSlot)}` +
                    `,"bus_lane":${JSON.stringify(lane)}` +
                    `,"nag_enabled":${JSON.stringify(nagEnabled)}` +
                    `,"upstream_family":${JSON.stringify(node.upstreamFamily || "sdxl_base")}` +
                    `,"persisted_lora_triggers":${loraVaultJson}` +
                    `,"muted_regional_boxes":${mutedBoxesJson}` +
                    `,"slots":{${slotPairs.join(",")}}` +
                    `,"current":${JSON.stringify(currentObj)}}`;
            }

            node.broadcastBusTelemetry(compiledPayload);
            node.renderPreviewDeck();
            node.updateTokenHealthMeter();
            if (typeof node.updateAccordionBadges === "function") {
                node.updateAccordionBadges();
            }
            if (node._bankCockpit) {
                node._bankCockpit.updateVisuals();
            }
            if (node.graph) {
                node.setDirtyCanvas(true, true);
            }
            node.updateTelemetryWidget();
            if (node._ssgCompilePanel) {
                node._ssgCompilePanel.refresh();
            }
        };

        nodeType.prototype.broadcastBusTelemetry = function (payload) {
            broadcastBusTelemetry(this, payload);
        };

        nodeType.prototype.compileBoxRegionalPrompt = function (boxIdx) {
            return compileBoxRegionalPrompt(this, boxIdx);
        };

        nodeType.prototype.compileCatfishManifest = function () {
            return compileCatfishManifest(this);
        };

        nodeType.prototype.compilePositivePrompt = function () {
            return compilePositivePrompt(this);
        };

        nodeType.prototype.compileNegativePrompt = function () {
            return compileNegativePrompt(this);
        };

        nodeType.prototype.handleAspectUpdate = function (ratio) {
            const node = this;
            if (!ratio) return;
            node.regionalEngine.setAspectRatio(ratio);
            const lane = node.lane !== undefined ? node.lane : 1;
            if (!window.SSG_BUS) window.SSG_BUS = { channels: {} };
            if (!window.SSG_BUS.channels[lane]) window.SSG_BUS.channels[lane] = {};
            if (!window.SSG_BUS.channels[lane].optics) window.SSG_BUS.channels[lane].optics = {};
            window.SSG_BUS.channels[lane].optics.aspect_ratio = ratio;
            window.SSG_BUS.channels[lane].aspect_ratio = ratio;
            window.dispatchEvent(new CustomEvent("ssg:aspect_ratio_updated", {
                detail: { lane: lane, aspect_ratio: ratio, source: "lip_service", origin_node_id: node.id }
            }));
            window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
                detail: { lane: lane, source: "optics" }
            }));
            node.onEngineStateSync();
            node.updateTelemetryWidget();
        };

        nodeType.prototype.handleExpressionUpdate = function (intentKey) {
            this.lastExpressionIntent = intentKey;
        };

        nodeType.prototype.resetToFactoryDefaults = function () {
            resetNodeToFactoryDefaults(this);
        };

        nodeType.prototype._ssgFactoryReset = function () {
            resetNodeToFactoryDefaults(this);
        };

        nodeType.prototype._ssgMatrixReset = async function () {
            if (typeof this.clearLiveExecutedCache === "function") {
                this.clearLiveExecutedCache();
            }
            this.sniffUpstreamHighway?.();
            this.syncLoraTriggersFromBus?.({ skipBackup: true });
            this.onEngineStateSync?.();
            this.setDirtyCanvas?.(true, true);
        };

        nodeType.prototype.applyArmedDimmingRules = function () {
            applyArmedDimmingRules(this);
        };

        nodeType.prototype.getDeckSelectionCount = function (deckId) {
            return getDeckSelectionCount(this, deckId);
        };

        nodeType.prototype.createAccordionSection = function (deckId, title, icon, initialCount = 0) {
            return createAccordionSection(deckId, title, icon, initialCount);
        };

        nodeType.prototype.updateAccordionBadges = function () {
            updateAccordionBadges(this);
        };

        nodeType.prototype.openStudioModal = function () {
            const { missing, reasons } = diagnoseLipServiceCompanions(this);
            if (typeof this._syncLipSettingsGate === "function") {
                this._syncLipSettingsGate(true);
            }
            if (missing.length > 0) {
                const details = missing.map(label => `${label} (${reasons[label] || "unavailable"})`).join(", ");
                console.warn(`[SSG Lip Service] Advanced Settings modal blocked — missing/inactive required module(s): ${details}`);
                return;
            }
            const posW = this.widgets?.find(w => w.name === "positive_prompt");
            const negW = this.widgets?.find(w => w.name === "negative_prompt");
            if (this.regionalEngine) {
                if (posW && posW.value !== undefined) {
                    this.regionalEngine.globalPrompt = posW.value;
                }
                if (negW && negW.value !== undefined) {
                    this.regionalEngine.globalNegative = negW.value;
                }
            }
            if (typeof this.flushPendingPromptSync === "function") {
                this.flushPendingPromptSync();
            }
            if (!this.generatorEngine?.isArmed) {
                this.clearLiveExecutedCache();
            }
            openStudioModal(this);
        };

        nodeType.prototype.buildStudioWorkspace = function (chassis) {
            buildStudioWorkspace(this, chassis);
        };

        nodeType.prototype.buildCenterStudio = function (centerBay) {
            buildCenterStudio(this, centerBay);
        };

        nodeType.prototype.updateRegionPillBar = function () {
            updateRegionPillBar(this);
        };

        nodeType.prototype.flashCastSizeDropdown = function () {
            flashCastSizeDropdown(this);
        };

        nodeType.prototype.renderPreviewDeck = function () {
            renderPreviewDeck(this);
        };

        nodeType.prototype.renderAccordionNavTree = function () {
            renderAccordionNavTree(this);
        };

        nodeType.prototype.buildSettingsDeck = function (container) {
            buildSettingsDeck(this, container);
        };

        nodeType.prototype.updateTokenHealthMeter = function () {
            updateTokenHealthMeter(this);
        };

        nodeType.prototype.refreshStudioModal = function (chassis) {
            this.buildStudioWorkspace(chassis);
        };
    }
});
