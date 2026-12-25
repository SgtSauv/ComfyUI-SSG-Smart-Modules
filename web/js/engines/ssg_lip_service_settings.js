// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_settings.js
// Status: Lip Service Right-Rail Engine Controls, Dialects & Token Health Meter
// ==========================================================================

/**
 * SSG Smart Modules - Engine Settings & Controls
 * File: ./web/js/engines/ssg_lip_service_settings.js
 */

import { AW_BLUE, AW_EMERALD, updateHUDState, SSGTokenHealthMeter } from "../ssg_module_ui.js";
import { app } from "../../../../scripts/app.js";
import { openBuildABaeModal } from "./ssg_build_a_bae.js";
import { flashCastSizeDropdown } from "./ssg_lip_service_studio.js";


export const CAST_SIZE_OPTIONS = ["AUTO", "1", "2", "3", "4", "5", "6"];

export function updateTokenHealthMeter(node) {
    if (!node) return null;
    if (!node._tokenMeter && !node._combinedTokenMeter) return null;

    const regionalEngine = node.regionalEngine;
    const activeBox = (regionalEngine && regionalEngine.activeBoxIndex !== undefined) ? regionalEngine.activeBoxIndex : 0;
    const isGlobal = (activeBox === 0);
    const modelFamily = node.upstreamFamily || "SDXL";
    const resolvedDialect = (typeof node.resolveDialectKey === "function" && (!node.activeDialect || node.activeDialect === "AUTO"))
        ? node.resolveDialectKey()
        : (node.activeDialect || "AUTO");

    const globalPosText = node._liveExecutedPositive
        || (node.compilePositivePrompt ? node.compilePositivePrompt() : (regionalEngine?.globalPrompt || ""));

    if (node._tokenMeter) {
        let activeText = "";
        let meterLabel = "GLOBAL TOKENS";

        if (isGlobal) {
            meterLabel = "GLOBAL TOKENS";
            activeText = (globalPosText || "").trim();
        } else {
            const REGION_LABELS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };
            const labelLetter = REGION_LABELS[activeBox] || String(activeBox);
            meterLabel = `BOX ${activeBox} (${labelLetter}) TOKENS`;

            if (regionalEngine && regionalEngine.boxes && regionalEngine.boxes.has(activeBox)) {
                const box = regionalEngine.boxes.get(activeBox);
                const liveRegText = node._liveExecutedRegionalPrompts?.[activeBox]
                    || node._liveExecutedRegionalPrompts?.[String(activeBox)]
                    || box.compiled_prompt
                    || (typeof node.compileBoxRegionalPrompt === "function" ? node.compileBoxRegionalPrompt(activeBox) : "");
                if (liveRegText && liveRegText.trim()) {
                    activeText = liveRegText.trim();
                } else {
                    const dnaPos = typeof regionalEngine.getCompiledDnaForBox === "function"
                        ? regionalEngine.getCompiledDnaForBox(activeBox, null, false)
                        : "";
                    const manualPos = (box.prompt || box.user_prompt || "").trim();
                    activeText = [dnaPos, manualPos].filter(Boolean).join(", ");
                }
            }
        }

        node._tokenMeter.setLabel(meterLabel);
        node._tokenMeter.update({
            text: activeText,
            modelFamily,
            archKey: "AUTO",
            dialect: resolvedDialect,
            scope: isGlobal ? "global" : "regional"
        });
    }

    // Combined Sequence Budget (Global + all active regional boxes)
    let combinedReport = null;
    if (node._combinedTokenMeter && typeof node._combinedTokenMeter.updateCombined === "function") {
        const regionalTexts = [];
        if (regionalEngine && regionalEngine.boxes) {
            const sortedIds = Array.from(regionalEngine.boxes.keys())
                .filter(id => id >= 1 && id <= (regionalEngine.maxBoxes || 6))
                .sort((a, b) => a - b);
            for (const boxId of sortedIds) {
                const box = regionalEngine.boxes.get(boxId);
                if (!box) continue;
                const liveBoxText = node._liveExecutedRegionalPrompts?.[boxId]
                    || node._liveExecutedRegionalPrompts?.[String(boxId)]
                    || box.compiled_prompt
                    || (typeof node.compileBoxRegionalPrompt === "function" ? node.compileBoxRegionalPrompt(boxId) : "");
                if (liveBoxText && liveBoxText.trim()) {
                    regionalTexts.push(liveBoxText.trim());
                } else {
                    const dnaPos = typeof regionalEngine.getCompiledDnaForBox === "function"
                        ? regionalEngine.getCompiledDnaForBox(boxId, null, false)
                        : "";
                    const manualPos = (box.prompt || box.user_prompt || "").trim();
                    regionalTexts.push([dnaPos, manualPos].filter(Boolean).join(", "));
                }
            }
        }
        combinedReport = node._combinedTokenMeter.updateCombined({
            globalText: globalPosText,
            regionalTexts,
            modelFamily,
            archKey: "AUTO",
            dialect: resolvedDialect
        });
        node._lastCombinedTokenBudget = combinedReport;
    }

    return combinedReport;
}

export function buildSettingsDeck(node, container) {
    container.innerHTML = "";

    const bannerBg = "#0A0D13";
    const btnBaseCss = "width: 100%; padding: 5px 6px; border-radius: 3px; font-size: 9px; font-weight: bold; cursor: pointer; user-select: none; font-family: monospace; text-align: center; box-sizing: border-box; transition: all 0.12s ease;";
    const gridBtnBaseCss = `width: 100%; min-width: 0; padding: 5px 3px; border-radius: 3px; font-size: 9px; font-weight: bold; cursor: pointer; user-select: none; font-family: monospace; text-align: center; box-sizing: border-box; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; background: ${bannerBg}; transition: all 0.12s ease;`;

    // --- NEW DNA LAB LAUNCHER (TOP STANDALONE BUTTON) ---
    const baeBtn = document.createElement("button");
    baeBtn.title = "Launch DNA Lab (Build-a-Bae)";
    baeBtn.textContent = "🧬 Build-a-Bae Lab";
    baeBtn.style.cssText = btnBaseCss;
    baeBtn.style.background = "rgba(0, 229, 255, 0.15)";
    baeBtn.style.border = `1px solid ${AW_BLUE}`;
    baeBtn.style.color = AW_BLUE;

    baeBtn.onclick = () => {
        if (typeof openBuildABaeModal === "function") {
            openBuildABaeModal(node);
        } else {
            console.warn("[SSG Modules] Build-a-Bae module not loaded.");
        }
    };
    container.appendChild(baeBtn);
    // ----------------------------

    const controlsWrap = document.createElement("div");
    controlsWrap.style.cssText = "display: flex; flex-direction: column; width: 100%;";

    const title = document.createElement("div");
    title.style.cssText = `font-size: 10px; font-weight: 800; color: ${AW_BLUE}; letter-spacing: 0.05em; text-transform: uppercase; margin-bottom: 4px; font-family: monospace; text-align: center;`;
    title.textContent = "ENGINE CONTROLS";
    controlsWrap.appendChild(title);

    const controlsGrid = document.createElement("div");
    controlsGrid.style.cssText = "display: grid; grid-template-columns: 1fr 1fr; gap: 4px; width: 100%;";

    const armBtn = document.createElement("button");
    armBtn.title = "Toggle Generator Auto-Roll (ARMED / IDLE)";
    const updateArmVisual = () => {
        const armed = node.generatorEngine.isArmed;
        armBtn.textContent = armed ? "Gen: ARMED" : "Gen: IDLE";
        armBtn.style.background = bannerBg;
        armBtn.style.border = `1px solid ${armed ? AW_EMERALD : "#64748B"}`;
        armBtn.style.color = armed ? AW_EMERALD : "#94A3B8";
    };
    armBtn.style.cssText = gridBtnBaseCss;
    armBtn.onclick = () => {
        if (typeof node.clearLiveExecutedCache === "function") {
            node.clearLiveExecutedCache();
        }
        const nowArmed = node.generatorEngine.toggleArmed(node);
        node.symbiosisActive = true;
        if (node.chipEngine && typeof node.chipEngine.setSymbiosis === "function") {
            node.chipEngine.setSymbiosis(true);
        }
        if (typeof node.syncLoraTriggersFromBus === "function") {
            node.syncLoraTriggersFromBus();
        }
        let shouldFlashCast = false;
        if (nowArmed) {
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
                if (node.properties) {
                    node.properties.global_actor = "none";
                }
            } else if (hasManualGlobalDna) {
                node.castSize = "1";
                node.generatorEngine.castSize = "1";
                node.regionalEngine?.clearAllBoxes?.();
            } else if (node._manualCastSizeLock && node.castSize && node.castSize !== "AUTO") {
                node.generatorEngine.castSize = node.castSize;
                if (node.castSize !== "1" && node.regionalEngine) {
                    node.regionalEngine.globalActor = "none";
                    node.regionalEngine.globalDnaPayload = null;
                    node.regionalEngine.isAutoGlobalActor = false;
                    if (node.properties) {
                        node.properties.global_actor = "none";
                    }
                }
            } else {
                node.castSize = "AUTO";
                node.generatorEngine.castSize = "AUTO";
                if (node.regionalEngine) {
                    node.regionalEngine.globalActor = "none";
                    node.regionalEngine.globalDnaPayload = null;
                    node.regionalEngine.isAutoGlobalActor = false;
                }
                if (node.properties) {
                    node.properties.global_actor = "none";
                }
                shouldFlashCast = true;
            }
        } else {
            node.regionalEngine?.clearAutoRolledState?.();
            if (!node._manualCastSizeLock && (node.castSize || "AUTO") === "AUTO") {
                node.castSize = "AUTO";
                node.generatorEngine.castSize = "AUTO";
                if (typeof node.syncAutoCastSizeIdle === "function") {
                    node.syncAutoCastSizeIdle();
                }
            }
        }
        node.onEngineStateSync();
        updateArmVisual();
        node.setDirtyCanvas(true, true);
        updateHUDState(app);

        if (node._activeChassisModal) {
            if (node._centerBayEl && typeof node.buildCenterStudio === "function") {
                node.buildCenterStudio(node._centerBayEl);
            }
            if (typeof node.renderAccordionNavTree === "function") {
                node.renderAccordionNavTree();
            }
            if (typeof node.updateAccordionBadges === "function") {
                node.updateAccordionBadges();
            }
            if (typeof node.applyArmedDimmingRules === "function") {
                node.applyArmedDimmingRules();
            }
            node.buildSettingsDeck(node._rightRailEl || container);
            if (typeof node.renderPreviewDeck === "function") {
                node.renderPreviewDeck();
            }
            if (typeof node.updateTokenHealthMeter === "function") {
                node.updateTokenHealthMeter();
            }
            if (shouldFlashCast) {
                flashCastSizeDropdown(node);
            }
        } else {
            node.buildSettingsDeck(container);
        }
    };
    updateArmVisual();

    const modeBtn = document.createElement("button");
    modeBtn.title = "Toggle Generator Strategy (Harmony = Thematic / Chaos = Random)";
    const updateModeVisual = () => {
        const isChaos = (node.generatorEngine.mode === "chaos");
        modeBtn.textContent = isChaos ? "Chaos Mode" : "Harmony Mode";
        modeBtn.style.background = bannerBg;
        modeBtn.style.border = `1px solid ${isChaos ? "#EF4444" : AW_BLUE}`;
        modeBtn.style.color = isChaos ? "#EF4444" : AW_BLUE;
    };
    modeBtn.style.cssText = gridBtnBaseCss;
    modeBtn.onclick = () => {
        node.generatorEngine.toggleMode();
        updateModeVisual();
    };
    updateModeVisual();

    const ratingBtn = document.createElement("button");
    ratingBtn.title = "Cycle Content Rating Limits (SFW / ALL / NSFW)";
    const updateRatingVisual = () => {
        ratingBtn.textContent = `Rating: ${node.contentRating}`;
        ratingBtn.style.background = bannerBg;
        if (node.contentRating === "SFW Only") {
            ratingBtn.style.color = AW_EMERALD;
            ratingBtn.style.border = `1px solid ${AW_EMERALD}`;
        } else if (node.contentRating === "ALL") {
            ratingBtn.style.color = "#FFB300";
            ratingBtn.style.border = "1px solid #FFB300";
        } else {
            ratingBtn.style.color = "#FF3366";
            ratingBtn.style.border = "1px solid #FF3366";
        }
    };
    ratingBtn.style.cssText = gridBtnBaseCss;
    ratingBtn.onclick = () => {
        const modes = ["SFW Only", "ALL", "NSFW Only"];
        const nextIdx = (modes.indexOf(node.contentRating) + 1) % modes.length;
        node.contentRating = modes[nextIdx];
        node.chipEngine.setContentRating(node.contentRating);

        if (node.contentRating === "SFW Only" && node.chipEngine.activeThemeFilters) {
            const eligibleIds = new Set(node.chipEngine.getAvailableThemePool().map(t => (t.theme_id || t.id || "").toLowerCase()));
            for (const fid of Array.from(node.chipEngine.activeThemeFilters)) {
                if (!eligibleIds.has(fid)) {
                    node.chipEngine.activeThemeFilters.delete(fid);
                }
            }
        }

        updateRatingVisual();
        node.renderAccordionNavTree();
        node.buildSettingsDeck(container);
    };
    updateRatingVisual();

    const pairingModes = [
        { id: "Auto/Any", label: "Pairing: Auto/Any", color: "#38BDF8", border: "#38BDF8" },
        { id: "Hetero", label: "Pairing: Hetero", color: AW_EMERALD, border: AW_EMERALD },
        { id: "Yuri", label: "Pairing: Yuri", color: "#FF1493", border: "#FF1493" },
        { id: "BL", label: "Pairing: BL", color: "#8B5CF6", border: "#8B5CF6" },
        { id: "Futa", label: "Pairing: Futa", color: "#F97316", border: "#F97316" }
    ];
    const pairingBtn = document.createElement("button");
    pairingBtn.title = "Cycle Character Gender Pairing Rules";
    const updatePairingVisual = () => {
        const currentMode = node.castPairing || "Auto/Any";
        const cur = pairingModes.find(m => m.id === currentMode) || pairingModes[0];
        pairingBtn.textContent = cur.label;
        pairingBtn.style.color = cur.color;
        pairingBtn.style.border = `1px solid ${cur.border}`;
        pairingBtn.style.background = bannerBg;
    };
    pairingBtn.style.cssText = gridBtnBaseCss;
    pairingBtn.onclick = () => {
        const currentMode = node.castPairing || "Auto/Any";
        const idx = pairingModes.findIndex(m => m.id === currentMode);
        const next = pairingModes[(idx + 1) % pairingModes.length];
        node.castPairing = next.id;
        if (node.chipEngine) {
            node.chipEngine.castPairing = next.id;
        }
        updatePairingVisual();
        node.onEngineStateSync();
    };
    updatePairingVisual();

    const rngModes = [
        { id: "Session No-Repeat", label: "Random: No-Repeat", color: "#38BDF8" },
        { id: "Pure Random", label: "Random: Pure", color: "#A855F7" }
    ];
    const normalizeRngMode = (rawMode) => (rawMode === "Pure Random" ? "Pure Random" : "Session No-Repeat");
    const rngBtn = document.createElement("button");
    rngBtn.title = "Toggle RNG Seed Logic (No-Repeat / Pure)";
    const updateRngVisual = () => {
        const normalized = normalizeRngMode(node.generatorEngine.rngMode);
        if (node.generatorEngine.rngMode !== normalized) {
            node.generatorEngine.rngMode = normalized;
        }
        const cur = rngModes.find(m => m.id === normalized) || rngModes[0];
        rngBtn.textContent = cur.label;
        rngBtn.style.color = cur.color;
        rngBtn.style.border = `1px solid ${cur.color}`;
        rngBtn.style.background = bannerBg;
    };
    rngBtn.style.cssText = gridBtnBaseCss;
    rngBtn.onclick = () => {
        const normalized = normalizeRngMode(node.generatorEngine.rngMode);
        const idx = rngModes.findIndex(d => d.id === normalized);
        const next = rngModes[(idx + 1) % rngModes.length];
        node.generatorEngine.rngMode = next.id;
        updateRngVisual();
    };
    updateRngVisual();

    const qualWidget = node.widgets?.find(w => w.name === "auto_quality");
    const autoQualBtn = document.createElement("button");
    autoQualBtn.title = "Toggle Automatic Quality Modifiers";
    const updateAutoQual = () => {
        const isDiTDialect = (typeof node.resolveDialectKey === "function" && node.resolveDialectKey() === "NATURAL");
        if (isDiTDialect) {
            autoQualBtn.textContent = "🚫DiT Loaded";
            autoQualBtn.disabled = true;
            autoQualBtn.style.opacity = "0.45";
            autoQualBtn.style.pointerEvents = "none";
            autoQualBtn.style.color = "#94A3B8";
            autoQualBtn.style.border = "1px solid #475569";
            autoQualBtn.style.background = bannerBg;
            autoQualBtn.title = "Auto Quality tags are disabled on Natural-Prose DiT models.";
            return;
        }
        const isAuto = qualWidget ? qualWidget.value : true;
        autoQualBtn.textContent = isAuto ? "Auto Quality: ON" : "Auto Quality: OFF";
        autoQualBtn.disabled = false;
        autoQualBtn.style.opacity = "1.0";
        autoQualBtn.style.pointerEvents = "auto";
        autoQualBtn.style.color = isAuto ? AW_EMERALD : "#94A3B8";
        autoQualBtn.style.border = `1px solid ${isAuto ? AW_EMERALD : "#64748B"}`;
        autoQualBtn.style.background = bannerBg;
        autoQualBtn.title = "Toggle Automatic Quality Modifiers";
    };
    autoQualBtn.style.cssText = gridBtnBaseCss;
    autoQualBtn.onclick = () => {
        if (qualWidget) {
            const prevVal = qualWidget.value;
            const nextVal = !prevVal;
            if (typeof qualWidget.setValue === "function") {
                qualWidget.setValue(nextVal, { node, canvas: app.canvas });
            } else {
                qualWidget.value = nextVal;
                node.onWidgetChanged?.(qualWidget.name, nextVal, prevVal, qualWidget);
            }
        }
        node.seedQualityPills();
        updateAutoQual();
        node.onEngineStateSync();
    };
    updateAutoQual();

    // Assemble 3-Row x 2-Column (6-Button) Engine Controls Grid
    controlsGrid.appendChild(armBtn);
    controlsGrid.appendChild(autoQualBtn);
    controlsGrid.appendChild(ratingBtn);
    controlsGrid.appendChild(pairingBtn);
    controlsGrid.appendChild(modeBtn);
    controlsGrid.appendChild(rngBtn);

    controlsWrap.appendChild(controlsGrid);
    container.appendChild(controlsWrap);

    // Clean up any stale meter instances before re-building deck
    if (node._tokenMeter && typeof node._tokenMeter.destroy === "function") {
        node._tokenMeter.destroy();
        node._tokenMeter = null;
    }
    if (node._combinedTokenMeter && typeof node._combinedTokenMeter.destroy === "function") {
        node._combinedTokenMeter.destroy();
        node._combinedTokenMeter = null;
    }

    const meterHost = document.createElement("div");
    meterHost.style.cssText = "width: 100%; margin-top: 0; margin-bottom: 0;";
    container.appendChild(meterHost);

    node._tokenMeter = new SSGTokenHealthMeter({
        label: "GLOBAL TOKENS",
        scope: "global",
        mountPoint: meterHost
    });

    const combinedMeterHost = document.createElement("div");
    combinedMeterHost.style.cssText = "width: 100%; margin-top: 0; margin-bottom: 0;";
    container.appendChild(combinedMeterHost);

    node._combinedTokenMeter = new SSGTokenHealthMeter({
        label: "COMBINED SEQUENCE",
        scope: "combined",
        mountPoint: combinedMeterHost
    });

    const themeAccordion = document.createElement("div");
    themeAccordion.className = "ssg-theme-accordion";
    themeAccordion.style.cssText = "background: #101419; border: 1px solid #1E293B; border-radius: 4px; overflow: visible; display: flex; flex-direction: column; margin-top: 0;";

    const themeHeader = document.createElement("div");
    themeHeader.style.cssText = "display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; cursor: pointer; user-select: none; background: #131922; border-bottom: 1px solid #1E293B; flex-shrink: 0;";

    const themeTitleWrap = document.createElement("div");
    themeTitleWrap.style.cssText = "display: flex; align-items: center; gap: 5px;";

    const themeIcon = document.createElement("span");
    themeIcon.textContent = "🎭";
    themeIcon.style.fontSize = "11px";

    const themeTitleText = document.createElement("span");
    const isAllActive = node.chipEngine.themeSelectionMode === "ALL";
    themeTitleText.textContent = `THEMES ${isAllActive ? "(ALL ACTIVE)" : "(CUSTOM)"}`;
    themeTitleText.style.cssText = `font-size: 10px; font-weight: bold; color: ${isAllActive ? AW_EMERALD : AW_BLUE}; font-family: monospace;`;

    themeTitleWrap.appendChild(themeIcon);
    themeTitleWrap.appendChild(themeTitleText);
    themeHeader.appendChild(themeTitleWrap);

    const themeMetaWrap = document.createElement("div");
    themeMetaWrap.style.cssText = "display: flex; align-items: center; gap: 4px;";

    const allThemeBtn = document.createElement("button");
    allThemeBtn.textContent = "All";
    allThemeBtn.style.cssText = "font-size: 8px; padding: 1px 5px; background: rgba(0, 229, 255, 0.1); border: 1px solid rgba(0, 229, 255, 0.3); color: #00E5FF; border-radius: 2px; cursor: pointer;";

    const clearAllBtn = document.createElement("button");
    clearAllBtn.textContent = "Clear";
    clearAllBtn.style.cssText = "font-size: 8px; padding: 1px 5px; background: rgba(239, 68, 68, 0.15); border: 1px solid #EF4444; color: #EF4444; border-radius: 2px; cursor: pointer;";

    const arrow = document.createElement("span");
    arrow.textContent = "▲";
    arrow.style.cssText = "font-size: 9px; color: #64748B; transition: transform 0.2s ease;";

    themeMetaWrap.appendChild(allThemeBtn);
    themeMetaWrap.appendChild(clearAllBtn);
    themeMetaWrap.appendChild(arrow);
    themeHeader.appendChild(themeMetaWrap);

    const themeBody = document.createElement("div");
    themeBody.className = "ssg-theme-body";
    themeBody.style.cssText = "display: flex; flex-direction: column; gap: 3px; height: auto; max-height: none; overflow: visible; padding: 6px; box-sizing: border-box; background: #07090C;";

    themeHeader.onclick = () => {
        const isOpen = themeBody.style.display === "flex";
        themeBody.style.display = isOpen ? "none" : "flex";
        themeHeader.style.borderBottomColor = isOpen ? "transparent" : "#1E293B";
        arrow.style.transform = isOpen ? "rotate(180deg)" : "rotate(0deg)";
    };

    const eligibleThemes = node.chipEngine.getAvailableThemePool();

    allThemeBtn.onclick = (e) => {
        e.stopPropagation();
        node.chipEngine.activeThemeFilters.clear();
        for (const t of eligibleThemes) {
            const tid = (t.theme_id || t.id || "").toLowerCase().trim();
            if (tid) node.chipEngine.activeThemeFilters.add(tid);
        }
        node.chipEngine.themeSelectionMode = "CUSTOM";
        node.buildSettingsDeck(container);
        node.onEngineStateSync();
    };

    clearAllBtn.onclick = (e) => {
        e.stopPropagation();
        node.chipEngine.clearThemeFilters();
        node.buildSettingsDeck(container);
        node.onEngineStateSync();
    };

    if (eligibleThemes.length === 0) {
        const emptyMsg = document.createElement("div");
        emptyMsg.style.cssText = "color:#64748B; font-size:9px; font-family:monospace; padding:4px;";
        emptyMsg.textContent = `No themes eligible under '${node.contentRating}'`;
        themeBody.appendChild(emptyMsg);
    } else {
        const isArmedNow = Boolean(node.generatorEngine?.isArmed);
        const activeRolledThemeId = String(node.chipEngine?.rolledThemeId || "").toLowerCase().trim();
        eligibleThemes.forEach(themeObj => {
            const themeId = (themeObj.theme_id || themeObj.id || "").toLowerCase().trim();
            const label = themeObj.label || themeObj.theme_name || themeId.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
            const isSelected = node.chipEngine.activeThemeFilters.has(themeId);
            const isRolled = isArmedNow && Boolean(activeRolledThemeId) && activeRolledThemeId === themeId;
            const isCustom = Boolean(themeObj.is_user_custom);
            const isNsfw = node.chipEngine.isThemeNsfw(themeObj);
            const chip = document.createElement("button");
            const badgeText = isNsfw ? " [NSFW]" : "";
            const rolledPrefix = isRolled ? "⚡ " : "";
            chip.textContent = isCustom ? `${rolledPrefix}★ ${label}${badgeText}` : `${rolledPrefix}${label}${badgeText}`;
            chip.title = `${isRolled ? "Active Rolled Theme | " : ""}${isNsfw ? "NSFW Theme" : "SFW Theme"} | ${themeObj.description || ""}`;
            const borderCol = isRolled ? AW_EMERALD : (isSelected ? (isNsfw ? "#FF3366" : AW_BLUE) : "#242C37");
            const bgCol = isRolled ? "rgba(0, 255, 102, 0.22)" : (isSelected ? (isNsfw ? "rgba(255, 51, 102, 0.2)" : "rgba(0, 229, 255, 0.2)") : "#161B22");
            const txtCol = (isRolled || isSelected) ? "#FFFFFF" : "#94A3B8";
            const shadowCss = isRolled ? "0 0 8px rgba(0, 255, 102, 0.45)" : (isSelected ? (isNsfw ? "0 0 6px rgba(255, 51, 102, 0.35)" : "0 0 6px rgba(0, 229, 255, 0.35)") : "none");
            chip.style.cssText = `display: flex; justify-content: space-between; align-items: center; width: 100%; font-size: 9px; padding: 4px 6px; border-radius: 3px; border: 1px solid ${borderCol}; background: ${bgCol}; color: ${txtCol}; cursor: pointer; user-select: none; font-family: monospace; text-align: left; box-shadow: ${shadowCss}; transition: all 0.12s ease;`;

            chip.onclick = (e) => {
                e.stopPropagation();
                node.chipEngine.toggleThemeFilter(themeId);
                node.buildSettingsDeck(container);
                node.onEngineStateSync();
            };
            themeBody.appendChild(chip);
        });
    }

    themeAccordion.appendChild(themeHeader);
    themeAccordion.appendChild(themeBody);
    container.appendChild(themeAccordion);

    node.updateTokenHealthMeter();
}
