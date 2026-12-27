// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_catfishin.js
// Status: Slim Entry-Point Orchestrator — Catfishin' Face Detailer Chassis, Telemetry Banner, Matrix Sync & Extension Registration
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    AW_EMERALD,
    configureStandardChassis,
    suppressDomManifest,
    isDitArchitecture,
    sniffUpstreamModel,
    isNodeHardBypassed,
    clearHardBypassState,
    applyHardBypassVisualState,
    CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
import {
    ensureModelMatrixLoaded,
    getTaxonomySpec,
    SSGBusEngine,
    getSocketNodeForChannel,
    isSeedInputLinked,
    applySeedWidgetVisibility,
    resetSeedWidgets,
    isEventForNodeCanvas,
    isCanvasHydrating,
    isRedundantFlushNetworkEvent
} from "./ssg_bus.js";
import {
    ensureExpressionMatrixLoaded,
    resolveIntentViaMatrix,
    resolveNodeBusLane,
    isCatfishinStandalone,
    getActiveDetailerLoraStack,
    compileCatfishinPrompts,
    broadcastCatfishinTelemetry,
    compilePromptsAndCommit
} from "./engines/ssg_catfishin_compiler.js";
import {
    CATFISHIN_ALL_HIDDEN_WIDGETS,
    CATFISHIN_NODE_FACE_TOGGLES,
    CATFISHIN_FACTORY_DEFAULTS,
    getCatfishinPassEnabled,
    setCatfishinPassEnabled,
    getNormalizedState,
    captureCurrentToActiveSlot,
    applySlotToState,
    setCatfishinWidgetValue,
    applyCatfishinSavedDefaultsToState,
    commitCatfishinStateToNode,
    saveCatfishinModuleDefaults,
    hydrateCatfishinModuleDefaults,
    reorderCatfishinWidgets,
    sanitizeCatfishinWidgetValues
} from "./engines/ssg_catfishin_state.js";
import { openSalonModal } from "./engines/ssg_catfishin_studio.js";

const AW_CYAN = "#00E5FF";
const AW_AMBER = "#F59E0B";

function ensureCatfishinStatusBanner(node) {
    if (!node) return null;
    let bannerW = node._ssgCatfishinBannerWidget || node.widgets?.find(w => w.name === "ssg_catfishin_status_banner");
    if (!bannerW) {
        const bannerEl = document.createElement("div");
        bannerEl.className = "ssg-catfishin-status-banner";
        bannerEl.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.45); background: #0A0D13; color: #00E5FF;";
        bannerEl.textContent = "Passes: 0 · LoRA: 0";

        bannerW = node.addDOMWidget("ssg_catfishin_status_banner", "custom", bannerEl, {
            serialize: false,
            hideOnZoom: false
        });
        if (bannerW) {
            bannerW.computeSize = (width) => [width || CHASSIS_WIDTH_STANDARD, 38];
            node._ssgCatfishinBannerWidget = bannerW;
        }
        node._statusBanner = bannerEl;
    } else {
        node._ssgCatfishinBannerWidget = bannerW;
        if (!node._statusBanner && bannerW.element) {
            node._statusBanner = bannerW.element;
        }
    }
    if (bannerW && Array.isArray(node.widgets)) {
        const curIdx = node.widgets.indexOf(bannerW);
        if (curIdx !== -1 && curIdx !== 2) {
            node.widgets.splice(curIdx, 1);
            const btnIdx = node.widgets.findIndex(w => w.ssg_id === "ssg_catfishin_launcher_btn");
            const insertIdx = btnIdx !== -1 ? btnIdx + 1 : Math.min(2, node.widgets.length);
            node.widgets.splice(insertIdx, 0, bannerW);
        }
    }
    return bannerW;
}

function ensureCatfishinPassPills(node) {
    if (!node) return null;
    const pillDefs = CATFISHIN_NODE_FACE_TOGGLES.filter(d => d.pill);
    let domW = node._ssgCatfishinPassPillsWidget || node.widgets?.find(w => w && w.name === "ssg_catfishin_pass_pills");
    if (!domW) {
        const cardEl = document.createElement("div");
        cardEl.className = "ssg-catfishin-pass-card";
        cardEl.style.cssText = "display:flex;flex-direction:column;gap:5px;width:100%;box-sizing:border-box;padding:6px;margin:0;background:#0f1318;border:1px solid #1e2633;border-radius:5px;user-select:none;";

        const gridEl = document.createElement("div");
        gridEl.className = "ssg-catfishin-pass-pills";
        gridEl.style.cssText = "display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;width:100%;box-sizing:border-box;padding:0;margin:0;user-select:none;";

        const btnRefs = new Map();
        for (const def of pillDefs) {
            const pill = document.createElement("button");
            pill.type = "button";
            pill.className = "ssg-catfishin-pass-pill";
            pill.dataset.passKey = def.key;
            pill.textContent = def.pillLabel || def.label.toUpperCase();
            pill.title = `Toggle ${def.label} detailer pass`;
            pill.style.cssText = "height:27px;min-height:27px;max-height:27px;width:100%;min-width:0;padding:0 4px;border-radius:4px;font-family:monospace;font-size:10px;font-weight:700;letter-spacing:0.4px;cursor:pointer;box-sizing:border-box;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;border:1px solid #2A313C;background:#0D1117;color:#64748B;transition:all 0.12s ease;";

            pill.addEventListener("pointerdown", (e) => e.stopPropagation());
            pill.addEventListener("mousedown", (e) => e.stopPropagation());
            pill.addEventListener("click", (e) => {
                e.stopPropagation();
                const backingW = node.widgets?.find(x => x && x.ssg_id === def.ssgId);
                const st = getNormalizedState(node);
                const nextVal = !getCatfishinPassEnabled(st, def.key);
                if (backingW) {
                    if (typeof backingW.setValue === "function") backingW.setValue(nextVal);
                    else backingW.value = nextVal;
                    if (typeof backingW.callback === "function") backingW.callback(nextVal);
                } else {
                    setCatfishinPassEnabled(st, def.key, nextVal);
                    const hw = SSGBusEngine.getHighwaySignal(node);
                    compilePromptsAndCommit(node, st, isDitArchitecture(hw?.family_key || "sdxl_base"));
                    if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                }
                node._syncPassPillsFromState?.();
                node.setDirtyCanvas?.(true, true);
            });

            gridEl.appendChild(pill);
            btnRefs.set(def.key, { pill, label: def.label });
        }

        const footerEl = document.createElement("div");
        footerEl.className = "ssg-catfishin-pass-footer";
        footerEl.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:6px;width:100%;height:16px;min-height:16px;padding:0 2px;box-sizing:border-box;font-family:monospace;font-size:9px;letter-spacing:0.3px;overflow:hidden;white-space:nowrap;";

        const footerLabel = document.createElement("span");
        footerLabel.textContent = "DETAILERS:";
        footerLabel.style.cssText = "color:#64748b;flex:0 0 auto;";

        const footerVal = document.createElement("span");
        footerVal.className = "ssg-catfishin-pass-footer-val";
        footerVal.textContent = "1/7 · FACE";
        footerVal.style.cssText = "color:#00E5FF;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:right;";

        footerEl.append(footerLabel, footerVal);
        cardEl.append(gridEl, footerEl);

        node._catfishinPassPillRefs = btnRefs;
        node._catfishinPassFooterVal = footerVal;
        domW = node.addDOMWidget("ssg_catfishin_pass_pills", "custom", cardEl, {
            serialize: false,
            hideOnZoom: false
        });
        if (domW) {
            domW.ssg_id = "ssg_catfishin_pass_pills";
            domW.computeSize = (width) => [width || CHASSIS_WIDTH_STANDARD, 90];
            domW.computedHeight = 90;
            node._ssgCatfishinPassPillsWidget = domW;
        }
    } else {
        node._ssgCatfishinPassPillsWidget = domW;
        if (!node._catfishinPassFooterVal && domW.element) {
            node._catfishinPassFooterVal = domW.element.querySelector(".ssg-catfishin-pass-footer-val");
        }
    }

    node._syncPassPillsFromState = () => {
        const refs = node._catfishinPassPillRefs;
        const st = getNormalizedState(node);
        const activeNames = [];
        if (getCatfishinPassEnabled(st, "face")) activeNames.push("FACE");
        if (refs) {
            for (const [passKey, { pill, label }] of refs.entries()) {
                const on = getCatfishinPassEnabled(st, passKey);
                if (on) activeNames.push(pill.textContent || label.toUpperCase());
                pill.setAttribute("aria-pressed", on ? "true" : "false");
                pill.classList.toggle("is-active", on);
                pill.title = `${label} detailer pass: ${on ? "ON" : "OFF"} (click to toggle)`;
                pill.style.background = on ? "rgba(0, 229, 255, 0.18)" : "#0D1117";
                pill.style.borderColor = on ? AW_CYAN : "#2A313C";
                pill.style.color = on ? "#FFFFFF" : "#64748B";
                pill.style.boxShadow = on ? "0 0 6px rgba(0, 229, 255, 0.28)" : "none";
            }
        }
        const footerVal = node._catfishinPassFooterVal;
        if (footerVal) {
            const bypassW = node.widgets?.find(w => w.name === "bypass");
            const isBypassed = Boolean(bypassW?.value) || isNodeHardBypassed(node);
            if (isBypassed) {
                footerVal.textContent = "BYPASSED";
                footerVal.style.color = AW_AMBER;
                footerVal.title = "Catfishin' is currently bypassed";
            } else if (activeNames.length === 0) {
                footerVal.textContent = "0/7 · OFF";
                footerVal.style.color = "#64748b";
                footerVal.title = "No detailer passes enabled";
            } else {
                const preview = activeNames.length <= 2
                    ? activeNames.join(" + ")
                    : `${activeNames.slice(0, 2).join(", ")} +${activeNames.length - 2}`;
                footerVal.textContent = `${activeNames.length}/7 · ${preview}`;
                footerVal.style.color = AW_EMERALD;
                footerVal.title = `Active passes (${activeNames.length}/7): ${activeNames.join(", ")}`;
            }
        }
    };

    node._syncPassPillsFromState();
    return domW;
}

function ensureCatfishinFaceToggles(node) {
    if (!node) return [];
    const state = getNormalizedState(node);
    const created = [];

    for (const def of CATFISHIN_NODE_FACE_TOGGLES) {
        let w = node.widgets?.find(x => x && x.ssg_id === def.ssgId);
        const isFaceSwitch = (def.key === "face");
        const curBool = getCatfishinPassEnabled(state, def.key);
        const curVal = isFaceSwitch ? (curBool ? "ON" : "OFF") : curBool;
        if (!w) {
            if (isFaceSwitch) {
                w = node.addWidget(
                    "combo",
                    def.label,
                    curVal,
                    (val) => {
                        if (node._syncingFaceToggles) return;
                        const nextBool = (typeof val === "string")
                            ? val.trim().toUpperCase() === "ON"
                            : Boolean(val);
                        const st = getNormalizedState(node);
                        setCatfishinPassEnabled(st, def.key, nextBool);
                        const hw = SSGBusEngine.getHighwaySignal(node);
                        const isDiT = isDitArchitecture(hw?.family_key || "sdxl_base");
                        compilePromptsAndCommit(node, st, isDiT);
                        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                        node._syncPassPillsFromState?.();
                        if (typeof node._onFaceToggleChangedInModal === "function") {
                            node._onFaceToggleChangedInModal(def.key, nextBool);
                        }
                    },
                    { values: ["OFF", "ON"], serialize: false }
                );
            } else {
                w = node.addWidget(
                    "toggle",
                    def.label,
                    curVal,
                    (val) => {
                        if (node._syncingFaceToggles) return;
                        const st = getNormalizedState(node);
                        setCatfishinPassEnabled(st, def.key, Boolean(val));
                        const hw = SSGBusEngine.getHighwaySignal(node);
                        const isDiT = isDitArchitecture(hw?.family_key || "sdxl_base");
                        compilePromptsAndCommit(node, st, isDiT);
                        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
                        if (typeof node._onFaceToggleChangedInModal === "function") {
                            node._onFaceToggleChangedInModal(def.key, Boolean(val));
                        }
                    },
                    { serialize: false, on: "ON", off: "OFF" }
                );
            }
            if (w) {
                w.ssg_id = def.ssgId;
                w.serialize = false;
                w.options = isFaceSwitch
                    ? Object.assign({}, w.options, { values: ["OFF", "ON"], serialize: false })
                    : Object.assign({}, w.options, { serialize: false, on: "ON", off: "OFF" });
            }
        } else {
            w.serialize = false;
            if (isFaceSwitch) {
                w.type = "combo";
                w.options = Object.assign({}, w.options, { values: ["OFF", "ON"], serialize: false });
            } else {
                w.options = Object.assign({}, w.options, { serialize: false, on: "ON", off: "OFF" });
            }
        }
        if (w && def.pill) {
            w.hidden = true;
            w.options.hidden = true;
            w.computeSize = () => [0, 0];
            w.draw = function () {};
            w.mouse = () => false;
            w.y = -9999;
        }
        if (w) created.push(w);
    }

    ensureCatfishinPassPills(node);

    node.syncFaceTogglesFromState = function () {
        const st = getNormalizedState(this);
        this._syncingFaceToggles = true;
        try {
            for (const def of CATFISHIN_NODE_FACE_TOGGLES) {
                const w = this.widgets?.find(x => x && x.ssg_id === def.ssgId);
                if (!w) continue;
                const nextBool = getCatfishinPassEnabled(st, def.key);
                const nextVal = (def.key === "face") ? (nextBool ? "ON" : "OFF") : nextBool;
                if (w.value !== nextVal) {
                    if (typeof w.setValue === "function") {
                        w.setValue(nextVal);
                    } else {
                        w.value = nextVal;
                    }
                }
            }
        } finally {
            this._syncingFaceToggles = false;
        }
        this._syncPassPillsFromState?.();
    };

    node.syncFaceTogglesFromState();
    return created;
}

function configureFaceDetailerChassis(node) {
    if (!node) return;
    const identifier = node.type || node.comfyClass;
    if (identifier !== "SSGCatfishin") return;

    if (!node._salonLookup) node._salonLookup = new Map();

    node.loadStockDecks = async function() {
        try {
            await ensureExpressionMatrixLoaded();
            const res = await fetch("/ssg/catfishin/list");
            if (res.ok) {
                const deckData = await res.json();
                if (Array.isArray(deckData)) {
                    const standardDecks = [];
                    node._salonLookup.clear();

                    deckData.forEach(d => {
                        const dId = d.deck_id || d.id;
                        if (dId === "catfish_02_salon") {
                            node._salonDeck = d;
                            (d.stations || []).forEach(st => {
                                (st.styles || []).forEach(s => node._salonLookup.set(s.style_id, s));
                                (st.palette || []).forEach(c => node._salonLookup.set(c.id, c));
                                (st.finishes || []).forEach(f => node._salonLookup.set(f.id, f));
                                (st.cards || []).forEach(c => node._salonLookup.set(c.card_id, c));
                            });
                        } else {
                            standardDecks.push(d);
                        }
                    });

                    node.chipEngine.registerDecks(standardDecks);
                    const curState = getNormalizedState(node);
                    const curSlot = curState.slots?.[curState.active_slot || "A"];
                    if (curSlot?.chip_state) node.chipEngine.loadState(curSlot.chip_state);
                }
            }
        } catch (err) {
            console.warn("[SSG Catfishin'] Stock decks fetch deferred:", err);
        }
    };

    suppressDomManifest(node, CATFISHIN_ALL_HIDDEN_WIDGETS);
    configureStandardChassis(node, {
        id: "ssg_catfishin_launcher_btn",
        label: "⚙ Advanced Settings",
        onClick: () => openSalonModal(node)
    }, CHASSIS_WIDTH_STANDARD);

    // ── Position 3 Unified Telemetry Banner ──
    ensureCatfishinStatusBanner(node);
    // ── Positions 4–10: 7 Clean Detailer On/Off Toggles (Face..Anatomy) ──
    ensureCatfishinFaceToggles(node);

    node.updateStatusBanner = function () {
        const banner = this._statusBanner;
        if (!banner) return;
        const setBanner = (text, color, borderColor, tooltip = text) => {
            banner.textContent = text;
            banner.title = tooltip;
            banner.style.color = color;
            banner.style.borderColor = borderColor;
            banner.style.background = "#0A0D13";
        };

        const bypassW = this.widgets?.find(w => w.name === "bypass");
        const isBypassed = Boolean(bypassW?.value) || isNodeHardBypassed(this);
        if (isBypassed) {
            setBanner("BYPASSED", AW_AMBER, "rgba(245, 158, 11, 0.45)");
            return;
        }

        const state = getNormalizedState(this);
        const yoloW = this.widgets?.find(w => w.name === "yolo_model");
        const yoloVal = String(yoloW?.value ?? "").trim();

        const activePasses = [];
        if (getCatfishinPassEnabled(state, "face") && yoloVal && yoloVal !== "None") {
            activePasses.push("FACE");
        }
        const passDefs = [
            ["eyes", "EYES"],
            ["hands", "HANDS"],
            ["feet", "FEET"],
            ["hair", "HAIR"],
            ["clothing", "CLOTHING"],
            ["anatomy", "ANATOMY"]
        ];
        for (const [key, label] of passDefs) {
            if (getCatfishinPassEnabled(state, key)) {
                activePasses.push(label);
            }
        }

        const passCount = activePasses.length;
        const detailerStack = getActiveDetailerLoraStack(this);
        const backendLoraCount = Number(this._lastBackendStatus?.detailer_lora_count || 0);
        const loraCount = detailerStack.length > 0
            ? detailerStack.length
            : (isCatfishinStandalone(this) ? 0 : backendLoraCount);

        const text = `Passes: ${passCount} · LoRA: ${loraCount}`;
        const tooltip = activePasses.length > 0 ? `${text} (${activePasses.join(", ")})` : text;

        if (passCount === 0) {
            setBanner(text, "#94A3B8", "rgba(148, 163, 184, 0.35)", tooltip);
        } else if (loraCount > 0) {
            setBanner(text, AW_EMERALD, "rgba(0, 255, 102, 0.45)", tooltip);
        } else {
            setBanner(text, AW_CYAN, "rgba(0, 229, 255, 0.45)", tooltip);
        }
        this._syncPassPillsFromState?.();
    };

    for (const wName of ["yolo_model", "bypass"]) {
        const w = node.widgets?.find(x => x.name === wName);
        if (w && !w._ssgCatBannerHooked) {
            const origWcb = w.callback;
            w.callback = function () {
                if (origWcb) origWcb.apply(this, arguments);
                if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            };
            w._ssgCatBannerHooked = true;
        }
    }

    node.getHUDModeBadge = function () {
        const state = getNormalizedState(node);
        const bypassWidget = node.widgets?.find(w => w.name === "bypass");
        const isBypassed = !!bypassWidget?.value || isNodeHardBypassed(node);
        const currentBank = state.active_slot || "A";
        const yoloW = node.widgets?.find(w => w.name === "yolo_model");
        const yoloVal = String(yoloW?.value ?? "").trim();
        const detailerLabels = [
            ["face", "Face"],
            ["eyes", "Eyes"],
            ["hands", "Hands"],
            ["feet", "Feet"],
            ["hair", "Hair"],
            ["clothing", "Clothing"],
            ["anatomy", "Anatomy"]
        ];
        const enabledNames = detailerLabels
            .filter(([key]) => {
                if (key === "face") return getCatfishinPassEnabled(state, "face") && yoloVal !== "None";
                return getCatfishinPassEnabled(state, key);
            })
            .map(([, label]) => label);
        const activeDetailerCount = enabledNames.length;
        const detailerTitle = activeDetailerCount > 0
            ? `Active Detailers (${activeDetailerCount}/7): ${enabledNames.join(", ")}. Click to configure.`
            : "No Detailers enabled (0/7). Click to configure.";

        return [
            {
                type: "toggle",
                text: isBypassed ? "BYPASS" : "ACTIVE",
                color: isBypassed ? "#f59e0b" : AW_EMERALD,
                bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
                title: isBypassed ? "Catfishin' Bypassed. Click to engage." : "Catfishin' Active. Click to bypass.",
                onToggle: () => {
                    const nextBypass = !isBypassed;
                    if (bypassWidget) {
                        bypassWidget.value = nextBypass;
                        if (bypassWidget.callback) bypassWidget.callback(bypassWidget.value);
                    }
                    if (!nextBypass) {
                        clearHardBypassState(node);
                    }
                    broadcastCatfishinTelemetry(node);
                    node.setDirtyCanvas(true, true);
                }
            },
            {
                type: "toggle",
                text: `D:${activeDetailerCount}`,
                color: AW_CYAN,
                bgColor: "rgba(0, 229, 255, 0.15)",
                title: detailerTitle,
                onToggle: () => {
                    openSalonModal(node, "extremity_repair");
                }
            },
            {
                type: "toggle",
                text: currentBank,
                color: AW_CYAN,
                bgColor: "rgba(0, 229, 255, 0.15)",
                title: `Active Hardware Bank [${currentBank}]. Click to cycle A-E.`,
                onToggle: async () => {
                    const letters = ["A", "B", "C", "D", "E"];
                    const nextBank = letters[(letters.indexOf(currentBank) + 1) % letters.length];
                    captureCurrentToActiveSlot(node, state);
                    applySlotToState(node, state, nextBank);
                    compilePromptsAndCommit(node, state, false);
                }
            }
        ];
    };

    node.computeNaturalHeight = function () {
        let total = 34;
        if (Array.isArray(this.widgets)) {
            for (const w of this.widgets) {
                if (w.hidden || w.options?.hidden || w.type === "hidden") continue;
                if (w.name === "ssg_catfishin_pass_pills" || w.ssg_id === "ssg_catfishin_pass_pills") {
                    total += 98;
                    continue;
                }
                if (typeof w.computeSize === "function") total += Math.max(0, (w.computeSize(CHASSIS_WIDTH_STANDARD)?.[1] ?? 24) + 4);
                else total += Math.max(0, (w.height || 24) + 4);
            }
        }
        return total + 12;
    };
    node.computeSize = function () { return [CHASSIS_WIDTH_STANDARD, this.computeNaturalHeight()]; };
    node.updateChassisFace = () => {
        const naturalH = node.computeNaturalHeight();
        node.size[0] = CHASSIS_WIDTH_STANDARD;
        node.size[1] = naturalH;
        if (typeof node.setSize === "function") node.setSize([CHASSIS_WIDTH_STANDARD, naturalH]);
        node.setDirtyCanvas(true, true);
    };

    node.syncMatrixBaselines = () => {
        const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
        if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available") return;
        let familyKey = null;
        let modelName = "None";
        const highway = SSGBusEngine.getHighwaySignal(node);
        if (highway && highway.is_bound && !highway.is_dormant && highway.model_state && highway.family_key) {
            familyKey = highway.family_key;
            modelName = highway.model_name || "None";
        } else {
            const sniffed = sniffUpstreamModel(node, targetSocket, app);
            if (sniffed && sniffed.family_key) {
                familyKey = sniffed.family_key;
                modelName = sniffed.model_name || "None";
            } else if (highway && highway.is_bound && highway.family_key) {
                familyKey = highway.family_key;
                modelName = highway.model_name || "None";
            }
        }
        const socketNode = getSocketNodeForChannel(targetSocket);
        const lane = socketNode?.properties?.bus_lane || 1;
        const promptingState = window.SSG_BUS?.channels?.[lane]?.prompting;
        const isSymbiosisActive = Boolean(promptingState?.symbiosis_active);
        const state = getNormalizedState(node);
        let shouldCommit = false;

        const isDiTTarget = isDitArchitecture(familyKey || "sdxl_base");
        const dialect = isDiTTarget ? "natural" : "tag";

        if (isSymbiosisActive && promptingState?.catfish_face_prompts !== undefined) {
            const incomingRaw = String(promptingState.catfish_face_prompts || "").trim();
            const resolvedExpression = resolveIntentViaMatrix(node, incomingRaw, dialect);
            if (state.injected_expression !== resolvedExpression) {
                state.injected_expression = resolvedExpression;
                shouldCommit = true;
            }
        } else if (!isSymbiosisActive && state.injected_expression !== "") {
            state.injected_expression = "";
            shouldCommit = true;
        }

        if (shouldCommit) {
            captureCurrentToActiveSlot(node, state);
            compilePromptsAndCommit(node, state, isDiTTarget);
        } else {
            const posWidget = node.widgets?.find(w => w.name === "compiled_positive");
            const compiled = compileCatfishinPrompts(node, state, isDiTTarget);
            if (posWidget && posWidget.value !== compiled.pos) {
                posWidget.value = compiled.pos;
                broadcastCatfishinTelemetry(node);
                node.setDirtyCanvas(true, true);
            }
        }

        node.saveCatfishinMemory = () => {
            if (node._programmaticSolverSet) return;
            const hw = SSGBusEngine.getHighwaySignal(node);
            const activeModel = hw?.model_name || "";
            if (!activeModel || activeModel === "None") return;
            clearTimeout(node._saveCatMemTimer);
            node._saveCatMemTimer = setTimeout(() => {
                fetch("/ssg/catfishin/sampler_memory/save", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        model_name: activeModel,
                        catfishin_memory: {
                            steps: node.widgets?.find(x => x.name === "steps")?.value,
                            cfg: node.widgets?.find(x => x.name === "cfg")?.value,
                            denoise: node.widgets?.find(x => x.name === "denoise")?.value,
                            sampler_name: node.widgets?.find(x => x.name === "sampler_name")?.value,
                            scheduler: node.widgets?.find(x => x.name === "scheduler")?.value
                        }
                    })
                }).catch(() => {});
            }, 150);
        };

        ["steps", "cfg", "denoise", "sampler_name", "scheduler"].forEach(wName => {
            const w = node.widgets?.find(x => x.name === wName);
            if (w && !w._ssgCatHooked) {
                w._ssgCatHooked = true;
                const origCb = w.callback;
                w.callback = function () {
                    if (origCb) origCb.apply(this, arguments);
                    if (!node._programmaticSolverSet) {
                        if (wName === "denoise") {
                            const st = getNormalizedState(node);
                            st.face_denoise_manual = true;
                            commitCatfishinStateToNode(node, st);
                        }
                        node.saveCatfishinMemory();
                        broadcastCatfishinTelemetry(node);
                    }
                };
            }
        });

        ["yolo_model", "max_faces", "face_order", "guide_size", "bbox_crop_factor", "bbox_dilation", "feather"].forEach(wName => {
            const w = node.widgets?.find(x => x.name === wName);
            if (w && !w._ssgCatDefHooked) {
                w._ssgCatDefHooked = true;
                const origCb = w.callback;
                w.callback = function () {
                    if (origCb) origCb.apply(this, arguments);
                    if (!node._ssgHydratingDefaults) {
                        node._ssgUserEditedDefaults = true;
                        if (wName === "feather") {
                            node._ssgUserEditedFeather = true;
                        }
                        if (wName === "yolo_model") {
                            const st = getNormalizedState(node);
                            const vStr = String(w.value || "").trim();
                            st.face_model_explicit = true;
                            st.face_auto_arch_route = (vStr.toUpperCase() === "AUTO");
                            commitCatfishinStateToNode(node, st);
                            saveCatfishinModuleDefaults(node, st, true);
                            broadcastCatfishinTelemetry(node);
                            return;
                        }
                        saveCatfishinModuleDefaults(node);
                    }
                };
            }
        });

        if (!familyKey) return;
        const upstreamSampling = window.SSG_BUS?.channels?.[lane]?.sampling;
        const rawBusSteps = Number(upstreamSampling?.steps);
        const busSteps = Number.isFinite(rawBusSteps) && rawBusSteps > 0 ? Math.round(rawBusSteps) : null;
        const currentSig = `${targetSocket}_${familyKey}_${modelName}_${busSteps ?? "matrix"}`;
        if (node._activeModelSignature === currentSig) return;
        node._activeModelSignature = currentSig;

        const spec = getTaxonomySpec(familyKey);
        if (spec) {
            const setW = (name, val) => {
                const w = node.widgets?.find(x => x.name === name);
                if (w && val !== undefined) {
                    w.value = val;
                }
            };
            const applyMatrixDefaults = () => {
                const baseSteps = spec.baseline_steps ?? 20;
                const refSteps = busSteps !== null ? busSteps : baseSteps;
                const isSingleCond = String(spec.conditioning_mode || "").toLowerCase() === "single";
                const isDistilledTurbo = (
                    isSingleCond &&
                    baseSteps <= 16
                );
                const inpaintSteps = isDistilledTurbo
                    ? Math.max(4, Math.round(refSteps))
                    : Math.max(14, Math.round(refSteps * 0.65));
                const resolvedFaceCfg = (spec.face_cfg !== undefined && spec.face_cfg !== null)
                    ? Number(spec.face_cfg)
                    : (isSingleCond ? 1.0 : Math.min(Number(spec.baseline_cfg ?? 3.5), 3.8));
                const resolvedFaceDenoise = (spec.face_denoise !== undefined && spec.face_denoise !== null)
                    ? Number(spec.face_denoise)
                    : 0.22;
                const resolvedFaceFeather = (spec.face_feather !== undefined && spec.face_feather !== null)
                    ? Math.round(Number(spec.face_feather))
                    : 24;
                node._programmaticSolverSet = true;
                setW("steps", inpaintSteps);
                setW("cfg", resolvedFaceCfg);
                setW("denoise", resolvedFaceDenoise);
                setW("sampler_name", spec.baseline_sampler || "euler");
                setW("scheduler", spec.baseline_scheduler || "normal");
                const st = getNormalizedState(node);
                st.face_denoise_manual = false;
                commitCatfishinStateToNode(node, st);
                if (!node._ssgUserEditedFeather) {
                    const prevHydrating = node._ssgHydratingDefaults;
                    node._ssgHydratingDefaults = true;
                    setW("feather", resolvedFaceFeather);
                    node._ssgHydratingDefaults = prevHydrating;
                }
                node._programmaticSolverSet = false;
                broadcastCatfishinTelemetry(node);
                node.setDirtyCanvas(true, true);
            };

            if (modelName && modelName !== "None") {
                fetch(`/ssg/catfishin/sampler_memory/load?model=${encodeURIComponent(modelName)}`)
                    .then(r => r.ok ? r.json() : null)
                    .then(data => {
                        if (data?.success && data.catfishin_memory) {
                            const mem = data.catfishin_memory;
                            node._programmaticSolverSet = true;
                            if (mem.steps !== undefined) setW("steps", mem.steps);
                            if (mem.cfg !== undefined) setW("cfg", mem.cfg);
                            if (mem.denoise !== undefined) setW("denoise", mem.denoise);
                            if (mem.sampler_name) setW("sampler_name", mem.sampler_name);
                            if (mem.scheduler) setW("scheduler", mem.scheduler);
                            const st = getNormalizedState(node);
                            const baseFaceD = Number(spec.face_denoise ?? 0.22);
                            st.face_denoise_manual = (
                                mem.denoise !== undefined &&
                                Math.abs(Number(mem.denoise) - baseFaceD) > 0.025
                            );
                            commitCatfishinStateToNode(node, st);
                            node._programmaticSolverSet = false;
                            broadcastCatfishinTelemetry(node);
                            node.setDirtyCanvas(true, true);
                        } else {
                            applyMatrixDefaults();
                        }
                    })
                    .catch(() => applyMatrixDefaults());
            } else {
                applyMatrixDefaults();
            }
        }
    };

    node.syncBusLaneToConfig = () => {
        const lane = resolveNodeBusLane(node);
        const state = getNormalizedState(node);
        if (state.bus_lane !== lane) {
            state.bus_lane = lane;
            const serializedState = JSON.stringify(state);
            const cfgWidget = node.widgets?.find(w => w.name === "salon_config");
            if (cfgWidget) cfgWidget.value = serializedState;
            node.properties = node.properties || {};
            node.properties.salon_config = serializedState;
        }
    };

    const socketWidget = node.widgets?.find(w => w.name === "target_socket");
    if (socketWidget && !socketWidget._ssgTargetHooked) {
        const origCb = socketWidget.callback;
        socketWidget.callback = function (v) {
            if (origCb) origCb.apply(this, arguments);
            node.properties = node.properties || {};
            node.properties.target_socket = v;
            node._activeModelSignature = null;
            if (typeof node.syncBusLaneToConfig === "function") node.syncBusLaneToConfig();
            node.syncMatrixBaselines();
            if (typeof node.syncSeedLock === "function") node.syncSeedLock();
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            node.updateChassisFace();
        };
        socketWidget._ssgTargetHooked = true;
    }

    if (!node._ssgMatrixHooked) {
        node._ssgMatrixHooked = true;
        const onNetUpdate = (e) => {
            if (!isEventForNodeCanvas(node, e)) return;
            const isHydratedEvt = (e?.type === "ssg:canvas_hydrated");
            if (!isHydratedEvt && (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e))) {
                return;
            }
            if (e?.type === "ssg:bus_lane_updated") {
                const src = e?.detail?.source;
                if (src && src !== "model_loader" && src !== "prompting" && src !== "sampling" && src !== "loras") {
                    return;
                }
                const evtLane = e?.detail?.lane;
                if (evtLane !== undefined && evtLane !== resolveNodeBusLane(node)) {
                    return;
                }
            }
            if (isHydratedEvt) {
                node._ssgCatfishinHydratedDone = true;
            }
            if (typeof node.syncBusLaneToConfig === "function") node.syncBusLaneToConfig();
            node.syncMatrixBaselines();
            if (typeof node.syncSeedLock === "function") node.syncSeedLock();
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            applyHardBypassVisualState(node);
            node.updateChassisFace();
        };
        const onBackendCatfishinStatus = (e) => {
            const d = e?.detail;
            if (!d) return;
            if (d.node_id && String(d.node_id) !== String(node.id)) return;
            node._lastBackendStatus = d;
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        };
        window.addEventListener("ssg:network_updated", onNetUpdate);
        window.addEventListener("ssg:bus_lane_updated", onNetUpdate);
        window.addEventListener("ssg:bus_lane_flushed", onNetUpdate);
        window.addEventListener("ssg:bus_sync_tick", onNetUpdate);
        window.addEventListener("ssg:socket_lane_changed", onNetUpdate);
        window.addEventListener("ssg:matrix_hydrated", onNetUpdate);
        window.addEventListener("ssg:hard_bypass_changed", onNetUpdate);
        window.addEventListener("ssg:canvas_hydrated", onNetUpdate);
        api.addEventListener("ssg_catfishin_status", onBackendCatfishinStatus);

        const origOnRemoved = node.onRemoved;
        node.onRemoved = function () {
            if (node._observedSeedSocket?._ssgSeedLockObservers && node.syncSeedLock) {
                node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
                node._observedSeedSocket = null;
            }
            if (node._saveCatMemTimer) {
                clearTimeout(node._saveCatMemTimer);
                node._saveCatMemTimer = null;
            }
            if (node._saveCatDefTimer) {
                clearTimeout(node._saveCatDefTimer);
                node._saveCatDefTimer = null;
            }
            window.removeEventListener("ssg:network_updated", onNetUpdate);
            window.removeEventListener("ssg:bus_lane_updated", onNetUpdate);
            window.removeEventListener("ssg:bus_lane_flushed", onNetUpdate);
            window.removeEventListener("ssg:bus_sync_tick", onNetUpdate);
            window.removeEventListener("ssg:socket_lane_changed", onNetUpdate);
            window.removeEventListener("ssg:matrix_hydrated", onNetUpdate);
            window.removeEventListener("ssg:hard_bypass_changed", onNetUpdate);
            window.removeEventListener("ssg:canvas_hydrated", onNetUpdate);
            api.removeEventListener("ssg_catfishin_status", onBackendCatfishinStatus);
            if (origOnRemoved) origOnRemoved.apply(this, arguments);
        };
    }

    node.reorderWidgets = () => reorderCatfishinWidgets(node);
    const bindSocketSeedObserver = (socketNode) => {
        if (node._observedSeedSocket === socketNode) return;
        if (node._observedSeedSocket && node._observedSeedSocket._ssgSeedLockObservers && node.syncSeedLock) {
            node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
        }
        node._observedSeedSocket = socketNode || null;
        if (!socketNode) return;
        if (!socketNode._ssgSeedLockObservers) {
            socketNode._ssgSeedLockObservers = new Set();
            const origSockConn = socketNode.onConnectionsChange;
            socketNode.onConnectionsChange = function () {
                if (origSockConn) origSockConn.apply(this, arguments);
                socketNode._ssgSeedLockObservers.forEach(cb => {
                    try { cb(); } catch (_) {}
                });
            };
        }
        if (node.syncSeedLock) {
            socketNode._ssgSeedLockObservers.add(node.syncSeedLock);
        }
    };

    if (node._observedSeedSocket?._ssgSeedLockObservers && node.syncSeedLock) {
        node._observedSeedSocket._ssgSeedLockObservers.delete(node.syncSeedLock);
        node._observedSeedSocket = null;
    }

    node.syncSeedLock = () => {
        const targetSocket = node.properties?.target_socket ||
            node.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket);
        bindSocketSeedObserver(socketNode);
        const seedLinked = isSeedInputLinked(node, socketNode);
        node._seedInputLinked = Boolean(seedLinked);
        // Keep raw detector/internal widgets hidden while seed & control_after_generate follow seed_in wiring
        suppressDomManifest(node, CATFISHIN_ALL_HIDDEN_WIDGETS);
        reorderCatfishinWidgets(node);
        applySeedWidgetVisibility(node, seedLinked);
        if (typeof node.updateChassisFace === "function") {
            node.updateChassisFace();
        }
    };
    if (!node._ssgConnHooked) {
        node._ssgConnHooked = true;
        const origConnCat = node.onConnectionsChange;
        node.onConnectionsChange = function () {
            if (origConnCat) origConnCat.apply(this, arguments);
            if (typeof node.syncSeedLock === "function") node.syncSeedLock();
        };
    }
    reorderCatfishinWidgets(node);
    sanitizeCatfishinWidgetValues(node);
    node._ssgFactoryReset = async (opts = {}) => {
        const skipRemoteDefaults = Boolean(opts?.skipRemoteDefaults);
        node._ssgHydratingDefaults = true;
        try {
            const state = getNormalizedState(node);
            if (node.chipEngine?.selections) node.chipEngine.selections.clear();
            state.chip_state = null;
            state.arch_override = "AUTO";
            state.micro_exp_mode = null;
            state.injected_expression = "";
            state.optics_eye_map = {};
            state.salon_state = {
                eyeliner: { style: null, color: null, finish: null },
                eyeshadow: { style: null, color: null, finish: null },
                blush: { style: null, color: null, finish: null },
                lipstick: { style: null, color: null, finish: null },
                complexion: null,
                accents: [],
                piercings: [],
                visages: []
            };
            state.custom_positive = "";
            state.custom_negative = "";
            state.face_enabled = true;
            state.face_model_explicit = false;
            state.face_auto_arch_route = true;
            state.extremity_repair = {
                face_enabled: true,
                eyes: { enabled: true, model_explicit: false, ...CATFISHIN_FACTORY_DEFAULTS.detailers.eyes },
                hands: { enabled: false, model_explicit: false, ...CATFISHIN_FACTORY_DEFAULTS.detailers.hands },
                feet: { enabled: false, model_explicit: false, auto_arch_route: true, ...CATFISHIN_FACTORY_DEFAULTS.detailers.feet },
                hair: { enabled: false, model_explicit: false, ...CATFISHIN_FACTORY_DEFAULTS.detailers.hair },
                clothing: { enabled: false, model_explicit: false, ...CATFISHIN_FACTORY_DEFAULTS.detailers.clothing },
                anatomy: { enabled: false, model_explicit: false, ...CATFISHIN_FACTORY_DEFAULTS.detailers.anatomy }
            };
            setCatfishinWidgetValue(node, "yolo_model", CATFISHIN_FACTORY_DEFAULTS.yolo_model, false);
            setCatfishinWidgetValue(node, "max_faces", CATFISHIN_FACTORY_DEFAULTS.max_faces, false);
            setCatfishinWidgetValue(node, "face_order", CATFISHIN_FACTORY_DEFAULTS.face_order, false);
            setCatfishinWidgetValue(node, "guide_size", CATFISHIN_FACTORY_DEFAULTS.guide_size, false);
            setCatfishinWidgetValue(node, "bbox_crop_factor", CATFISHIN_FACTORY_DEFAULTS.bbox_crop_factor, false);
            setCatfishinWidgetValue(node, "bbox_dilation", CATFISHIN_FACTORY_DEFAULTS.bbox_dilation, false);
            setCatfishinWidgetValue(node, "feather", CATFISHIN_FACTORY_DEFAULTS.feather, false);
            setCatfishinWidgetValue(node, "denoise", CATFISHIN_FACTORY_DEFAULTS.denoise, false);
            if (!skipRemoteDefaults) {
                try {
                    const res = await fetch("/ssg/telemetry/module_defaults?module=catfishin");
                    if (res.ok) {
                        const data = await res.json();
                        const defs = (data && typeof data === "object" && !Array.isArray(data))
                            ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                            : {};
                        applyCatfishinSavedDefaultsToState(node, state, defs);
                    }
                } catch (_) {}
            }
            node._ssgUserEditedDefaults = false;
            node._ssgUserEditedFeather = false;
            node._activeModelSignature = null;
            resetSeedWidgets(node, app);
            sanitizeCatfishinWidgetValues(node);
            captureCurrentToActiveSlot(node, state);
            const hw = SSGBusEngine.getHighwaySignal(node);
            compilePromptsAndCommit(node, state, isDitArchitecture(hw?.family_key || "sdxl_base"));
            node.syncFaceTogglesFromState?.();
            node.syncSeedLock?.();
            node.updateStatusBanner?.();
            node.setDirtyCanvas?.(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    };
    node._ssgMatrixReset = async () => {
        node._ssgHydratingDefaults = true;
        try {
            node._ssgUserEditedFeather = false;
            node._activeModelSignature = null;
            if (typeof node.syncMatrixBaselines === "function") {
                node.syncMatrixBaselines();
            }
            node.syncFaceTogglesFromState?.();
            node.updateStatusBanner?.();
            node.setDirtyCanvas?.(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    };
    node.syncFaceTogglesFromState?.();
    node.syncBusLaneToConfig();
    node.title = "SSG Catfishin'";
    if (!isCanvasHydrating(node)) {
        node.syncSeedLock();
        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        applyHardBypassVisualState(node);
        node.updateChassisFace();
        ensureModelMatrixLoaded().then(() => {
            if (isCanvasHydrating(node) || node._ssgCatfishinHydratedDone) return;
            node.syncBusLaneToConfig();
            node.syncMatrixBaselines();
            node.syncSeedLock();
            node.syncFaceTogglesFromState?.();
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        });
    }
}

app.registerExtension({
    name: "SSG.Catfishin.Engine",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SSGCatfishin") return;
        const origOnNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            if (origOnNodeCreated) origOnNodeCreated.apply(this, arguments);
            suppressDomManifest(this, CATFISHIN_ALL_HIDDEN_WIDGETS);
            configureStandardChassis(this, {
                id: "ssg_catfishin_launcher_btn",
                label: "⚙ Advanced Settings",
                onClick: () => openSalonModal(this)
            }, CHASSIS_WIDTH_STANDARD);
            ensureCatfishinStatusBanner(this);
            ensureCatfishinFaceToggles(this);
            reorderCatfishinWidgets(this);
        };
        const origOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            this._ssgLoadedFromGraph = true;
            reorderCatfishinWidgets(this);
            if (origOnConfigure) origOnConfigure.apply(this, arguments);
            sanitizeCatfishinWidgetValues(this);
            suppressDomManifest(this, CATFISHIN_ALL_HIDDEN_WIDGETS);
            if (typeof this.syncFaceTogglesFromState === "function") {
                this.syncFaceTogglesFromState();
            }
        };
    },
    async nodeCreated(node) {
        if (node.type !== "SSGCatfishin" && node.comfyClass !== "SSGCatfishin") return;
        node._activeModelSignature = null;
        if (node._ssgLoadedFromGraph === undefined) node._ssgLoadedFromGraph = false;
        node._ssgUserEditedDefaults = false;
        node._ssgUserEditedFeather = false;
        configureFaceDetailerChassis(node);
        hydrateCatfishinModuleDefaults(node);
    },
    async loadedGraphNode(node) {
        if (node.type !== "SSGCatfishin" && node.comfyClass !== "SSGCatfishin") return;
        node._ssgLoadedFromGraph = true;
        node._activeModelSignature = null;
        node._ssgCatfishinHydratedDone = false;
        configureFaceDetailerChassis(node);
        suppressDomManifest(node, CATFISHIN_ALL_HIDDEN_WIDGETS);
        reorderCatfishinWidgets(node);
        sanitizeCatfishinWidgetValues(node);
        if (typeof node.syncFaceTogglesFromState === "function") {
            node.syncFaceTogglesFromState();
        }
        if (typeof node.syncBusLaneToConfig === "function") {
            node.syncBusLaneToConfig();
        }
        hydrateCatfishinModuleDefaults(node);
        if (!isCanvasHydrating(node)) {
            if (typeof node.updateStatusBanner === "function") {
                node.updateStatusBanner();
            }
            if (typeof node.syncSeedLock === "function") {
                node.syncSeedLock();
                setTimeout(() => {
                    if (node.graph && !node._ssgCatfishinHydratedDone && !isCanvasHydrating(node) && typeof node.syncSeedLock === "function") {
                        if (typeof node.syncBusLaneToConfig === "function") node.syncBusLaneToConfig();
                        node.syncSeedLock();
                    }
                }, 150);
            }
        }
    }
});
