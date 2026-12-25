// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_ui.js
// Status: Live Compile Panel, Telemetry Widget, Front-Panel Combo Sync, Puppeteer Aspect Sync, Node Face Geometry, HUD Mode Badge & Armed Dimming Rules for SSG Lip Service.
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import {
    updateHUDState,
    CHASSIS_WIDTH_DECK,
    AW_BLUE,
    AW_EMERALD
} from "../ssg_module_ui.js";
import { flashCastSizeDropdown } from "./ssg_lip_service_studio.js";
import {
    REGION_LABELS,
    FRAMING_OPTIONS,
    SHOT_FRAMING_OPTIONS,
    SHOT_FRAMING_ID_TO_LABEL,
    ANGLE_OPTIONS,
    LENS_OPTIONS,
    LENS_ID_TO_LABEL,
    findDeckCard,
    clearSectionFromBox,
    resolveEffectiveCondMode,
    resolveDialectKey
} from "./ssg_lip_service_helpers.js";

const LIP_SELECTOR_HIDDEN_COMBOS = [
    "aspect_ratio",
    "shot_framing",
    "base_medium",
    "camera_angle",
    "lens_aperture",
    "auto_quality"
];

function formatCompactSelectorValue(widgetName, rawVal) {
    if (widgetName === "auto_quality") {
        return rawVal ? "ON" : "OFF";
    }
    const val = String(rawVal || "None").trim();
    if (!val || val === "None") return "None";
    if (widgetName === "aspect_ratio") {
        const m = val.match(/^(\d+(?:\.\d+)?:\d+(?:\.\d+)?)/);
        return m ? m[1] : val;
    }
    if (widgetName === "shot_framing") {
        if (val.startsWith("Auto / None")) return "Auto";
        const shortMap = {
            "Extreme Close-Up": "ECU",
            "Close-Up / Portrait": "Close-Up",
            "Bust / Chest-Up": "Bust",
            "Waist-Up / Medium": "Waist-Up",
            "Cowboy / Thighs-Up": "Cowboy",
            "Full Body": "Full Body",
            "Wide / Establishing": "Wide",
            "Epic / Distant Vista": "Epic"
        };
        return shortMap[val] || val;
    }
    if (widgetName === "base_medium") {
        const shortMap = {
            "Photorealistic": "Photo",
            "Semi-Realistic / 3D": "3D",
            "Anime / Illustrated": "Anime",
            "Painterly / Graphic": "Painterly"
        };
        return shortMap[val] || val;
    }
    if (widgetName === "camera_angle") {
        const shortMap = {
            "Eye-Level": "Eye-Level",
            "Top-Down / Overhead": "Top-Down",
            "Low-Angle / Upward": "Low-Angle",
            "High-Angle": "High-Angle",
            "Dutch Angle / Tilted": "Dutch",
            "Wide-Angle / Head-On": "Wide Head",
            "Wide-Angle / From Above": "Wide High",
            "Wide-Angle / From Below": "Wide Low"
        };
        return shortMap[val] || val;
    }
    return val;
}

let _activeLipDropdownCleanup = null;

function closeActiveLipDropdown() {
    if (typeof _activeLipDropdownCleanup === "function") {
        const cleanup = _activeLipDropdownCleanup;
        _activeLipDropdownCleanup = null;
        cleanup();
    }
    document.querySelectorAll(".ssg-lip-selector-menu").forEach(m => m.remove());
}

function resolveCellAnchorRect(cellEl, clickEvent) {
    const rect = cellEl?.getBoundingClientRect?.();
    if (rect && (rect.width > 0 || rect.height > 0) && (rect.left !== 0 || rect.top !== 0 || rect.bottom !== 0)) {
        return {
            left: rect.left,
            right: rect.right,
            top: rect.top,
            bottom: rect.bottom,
            width: Math.max(rect.width, 110)
        };
    }
    const cx = Number(clickEvent?.clientX);
    const cy = Number(clickEvent?.clientY);
    if (Number.isFinite(cx) && Number.isFinite(cy) && (cx > 0 || cy > 0)) {
        return { left: cx, right: cx + 140, top: cy - 24, bottom: cy, width: 140 };
    }
    const canvasEl = app?.canvas?.canvas;
    const cRect = canvasEl?.getBoundingClientRect?.();
    if (cRect) {
        return {
            left: cRect.left + Math.max(12, Math.round(cRect.width * 0.2)),
            right: cRect.left + Math.max(152, Math.round(cRect.width * 0.2) + 140),
            top: cRect.top + 80,
            bottom: cRect.top + 104,
            width: 140
        };
    }
    return { left: 16, right: 156, top: 16, bottom: 40, width: 140 };
}

function openNativeComboMenuForWidget(cellEl, node, widget, clickEvent = null) {
    if (!widget || widget.disabled) return;
    const rawVals = widget.options?.values;
    const values = Array.isArray(rawVals) ? rawVals : [];
    if (values.length === 0) return;

    closeActiveLipDropdown();

    const applyChoice = (chosen) => {
        const prevVal = widget.value;
        if (typeof widget.setValue === "function") {
            widget.setValue(chosen, { node, canvas: app.canvas });
        } else {
            widget.value = chosen;
            node.onWidgetChanged?.(widget.name, chosen, prevVal, widget);
        }
        if (typeof widget.callback === "function") {
            widget.callback(chosen);
        }
        node._syncSelectorRowVisuals?.();
        node.setDirtyCanvas?.(true, true);
    };

    const anchor = resolveCellAnchorRect(cellEl, clickEvent);
    const menu = document.createElement("div");
    menu.className = "ssg-lip-selector-menu";
    menu.setAttribute("role", "listbox");
    menu.style.cssText = [
        "position:fixed", "left:0px", "top:0px", "visibility:hidden", "z-index:10060",
        "background:#0D1117", "border:1px solid rgba(0,229,255,0.48)", "border-radius:6px",
        "padding:4px", `min-width:${Math.max(136, Math.round(anchor.width))}px`,
        "max-width:260px", "max-height:280px", "overflow-y:auto",
        "box-shadow:0 12px 30px rgba(0,0,0,0.72), 0 0 12px rgba(0,229,255,0.14)",
        "font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace",
        "font-size:11px", "box-sizing:border-box", "user-select:none", "backdrop-filter:blur(6px)"
    ].join(";");

    const currentVal = widget.value;
    for (const v of values) {
        const isActive = (v === currentVal);
        const item = document.createElement("button");
        item.type = "button";
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", isActive ? "true" : "false");
        item.style.cssText = [
            "display:flex", "align-items:center", "justify-content:space-between", "gap:10px",
            "width:100%", "padding:5px 8px", "margin:0", "border:none",
            `border-left:2px solid ${isActive ? "#00E5FF" : "transparent"}`, "border-radius:4px",
            `background:${isActive ? "rgba(0,229,255,0.14)" : "transparent"}`,
            `color:${isActive ? "#00E5FF" : "#CBD5E1"}`, `font-weight:${isActive ? "700" : "500"}`,
            "font-family:inherit", "font-size:11px", "line-height:1.25", "text-align:left",
            "cursor:pointer", "white-space:nowrap", "box-sizing:border-box",
            "transition:background 0.1s ease, color 0.1s ease"
        ].join(";");

        const labelSpan = document.createElement("span");
        labelSpan.textContent = v;
        labelSpan.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";

        const dot = document.createElement("span");
        dot.textContent = isActive ? "●" : "";
        dot.style.cssText = "flex:0 0 auto;font-size:8px;color:#00E5FF;min-width:8px;text-align:center;";

        item.append(labelSpan, dot);
        item.addEventListener("pointerenter", () => {
            item.style.background = isActive ? "rgba(0,229,255,0.22)" : "rgba(0,229,255,0.11)";
            item.style.color = isActive ? "#7DF9FF" : "#F8FAFC";
        });
        item.addEventListener("pointerleave", () => {
            item.style.background = isActive ? "rgba(0,229,255,0.14)" : "transparent";
            item.style.color = isActive ? "#00E5FF" : "#CBD5E1";
        });
        item.addEventListener("pointerdown", (ev) => ev.stopPropagation());
        item.addEventListener("mousedown", (ev) => ev.stopPropagation());
        item.addEventListener("click", (ev) => {
            ev.stopPropagation();
            ev.preventDefault();
            closeActiveLipDropdown();
            applyChoice(v);
        });
        menu.appendChild(item);
    }

    document.body.appendChild(menu);

    const pad = 8;
    const vw = window.innerWidth || document.documentElement.clientWidth || 1280;
    const vh = window.innerHeight || document.documentElement.clientHeight || 720;
    const mRect = menu.getBoundingClientRect();
    const menuW = Math.min(mRect.width || 160, vw - pad * 2);
    const menuH = Math.min(mRect.height || 180, vh - pad * 2);

    let left = Math.round(anchor.left);
    if (left + menuW > vw - pad) left = Math.round(anchor.right - menuW);
    left = Math.max(pad, Math.min(vw - menuW - pad, left));

    let top = Math.round(anchor.bottom + 4);
    const spaceBelow = vh - anchor.bottom - pad - 4;
    const spaceAbove = anchor.top - pad - 4;
    if (menuH > spaceBelow && spaceAbove > spaceBelow) top = Math.round(anchor.top - menuH - 4);
    top = Math.max(pad, Math.min(vh - menuH - pad, top));

    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
    menu.style.visibility = "visible";

    const dismissOutside = (ev) => { if (!menu.contains(ev.target)) closeActiveLipDropdown(); };
    const dismissKey = (ev) => { if (ev.key === "Escape") closeActiveLipDropdown(); };
    const dismissWheel = (ev) => { if (!menu.contains(ev.target)) closeActiveLipDropdown(); };
    const dismissResize = () => closeActiveLipDropdown();

    window.addEventListener("pointerdown", dismissOutside, true);
    window.addEventListener("keydown", dismissKey, true);
    window.addEventListener("wheel", dismissWheel, { capture: true, passive: true });
    window.addEventListener("resize", dismissResize, { passive: true });

    _activeLipDropdownCleanup = () => {
        window.removeEventListener("pointerdown", dismissOutside, true);
        window.removeEventListener("keydown", dismissKey, true);
        window.removeEventListener("wheel", dismissWheel, true);
        window.removeEventListener("resize", dismissResize);
    };
}

function ensureLipSelectorStyles() {
    if (typeof document === "undefined" || document.getElementById("ssg-lip-selector-styles")) return;
    const style = document.createElement("style");
    style.id = "ssg-lip-selector-styles";
    style.textContent = `
        .ssg-lip-sel-cell:hover:not(:disabled) {
            border-color: rgba(0, 225, 255, 0.72) !important;
            box-shadow: 0 0 6px rgba(0, 225, 255, 0.24) !important;
        }
    `;
    document.head.appendChild(style);
}

export function ensureLipServiceSelectorRows(node) {
    if (!node) return null;
    ensureLipSelectorStyles();
    const hideBackingCombos = () => {
        for (const wName of LIP_SELECTOR_HIDDEN_COMBOS) {
            const w = node.widgets?.find(x => x && x.name === wName);
            if (!w) continue;
            w.hidden = true;
            w.options = Object.assign({}, w.options, { hidden: true });
            w.computeSize = () => [0, 0];
            w.draw = function () {};
            w.mouse = () => false;
            w.y = -9999;
        }
    };

    hideBackingCombos();

    let domW = node.widgets?.find(w => w && w.name === "ssg_lip_selector_rows");
    if (!domW) {
        const gridEl = document.createElement("div");
        gridEl.className = "ssg-lip-selector-rows";
        gridEl.style.cssText = "display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;width:100%;box-sizing:border-box;padding:0;margin:0;user-select:none;";

        const defs = [
            { name: "base_medium", shortLabel: "Medium", title: "Base Medium", isToggle: false },
            { name: "aspect_ratio", shortLabel: "Ratio", title: "Aspect Ratio (pure canvas geometry)", isToggle: false },
            { name: "shot_framing", shortLabel: "Crop", title: "Shot Framing / Crop (pure subject distance)", isToggle: false },
            { name: "camera_angle", shortLabel: "Angle", title: "Camera Angle & Perspective", isToggle: false },
            { name: "lens_aperture", shortLabel: "Lens", title: "Lens & Aperture Optics", isToggle: false },
            { name: "auto_quality", shortLabel: "Quality", title: "Auto Quality Baseline Tags (Click to Toggle)", isToggle: true }
        ];

        const cellRefs = new Map();
        for (const def of defs) {
            const cell = document.createElement("button");
            cell.type = "button";
            cell.className = "ssg-lip-sel-cell";
            cell.dataset.widgetName = def.name;
            cell.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:3px;height:26px;min-height:26px;max-height:26px;width:100%;min-width:0;padding:0 5px;box-sizing:border-box;background:#0D1117;border:1px solid #1E293B;border-radius:4px;color:#F1F5F9;font-family:monospace;font-size:9.5px;cursor:pointer;overflow:hidden;transition:border-color 0.14s ease, box-shadow 0.14s ease;";

            const lbl = document.createElement("span");
            lbl.textContent = def.shortLabel;
            lbl.style.cssText = "flex:0 0 auto;color:#94A3B8;font-size:8.5px;text-transform:uppercase;letter-spacing:0.25px;";

            const valSpan = document.createElement("span");
            valSpan.className = "ssg-lip-sel-val";
            valSpan.textContent = def.isToggle ? "ON" : "None";
            valSpan.style.cssText = "flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:right;font-weight:700;color:#F1F5F9;";

            if (def.isToggle) {
                cell.append(lbl, valSpan);
            } else {
                const caret = document.createElement("span");
                caret.textContent = "▾";
                caret.style.cssText = "flex:0 0 auto;color:#94A3B8;font-size:8.5px;";
                cell.append(lbl, valSpan, caret);
            }
            cell.title = def.title;

            cell.addEventListener("pointerdown", (e) => e.stopPropagation());
            cell.addEventListener("mousedown", (e) => e.stopPropagation());
            cell.addEventListener("click", (e) => {
                e.stopPropagation();
                const backingW = node.widgets?.find(w => w && w.name === def.name);
                const isArmedLocked = Boolean(
                    node.generatorEngine?.isArmed &&
                    ["aspect_ratio", "shot_framing", "camera_angle", "lens_aperture"].includes(def.name)
                );
                if (!backingW || backingW.disabled || isArmedLocked) return;
                if (def.isToggle) {
                    const prevVal = Boolean(backingW.value);
                    const nextVal = !prevVal;
                    if (typeof backingW.setValue === "function") backingW.setValue(nextVal, { node, canvas: app.canvas });
                    else { backingW.value = nextVal; node.onWidgetChanged?.(backingW.name, nextVal, prevVal, backingW); }
                    if (typeof backingW.callback === "function") backingW.callback(nextVal);
                    node.seedQualityPills?.();
                    node._syncSelectorRowVisuals?.();
                    node.onEngineStateSync?.();
                    node.setDirtyCanvas?.(true, true);
                    return;
                }
                openNativeComboMenuForWidget(cell, node, backingW, e);
            });

            gridEl.appendChild(cell);
            cellRefs.set(def.name, { cell, valSpan, baseTitle: def.title, isToggle: def.isToggle });
        }

        node._lipSelectorCells = cellRefs;
        domW = node.addDOMWidget("ssg_lip_selector_rows", "custom", gridEl, {
            serialize: false,
            hideOnZoom: false
        });
        if (domW) {
            domW.ssg_id = "ssg_lip_selector_rows";
            domW.computeSize = () => [CHASSIS_WIDTH_DECK, 58];
            domW.computedHeight = 58;
        }
    }

    node._syncSelectorRowVisuals = () => {
        hideBackingCombos();
        const refs = node._lipSelectorCells;
        if (!refs) return;
        for (const [wName, { cell, valSpan, baseTitle, isToggle }] of refs.entries()) {
            const w = node.widgets?.find(x => x && x.name === wName);
            const isArmedLocked = Boolean(
                node.generatorEngine?.isArmed &&
                ["aspect_ratio", "shot_framing", "camera_angle", "lens_aperture"].includes(wName)
            );
            const isDisabled = Boolean(w?.disabled) || isArmedLocked;
            if (isToggle) {
                const isOn = !isDisabled && (w ? Boolean(w.value) : true);
                valSpan.textContent = isOn ? "ON" : "OFF";
                cell.setAttribute("aria-pressed", isOn ? "true" : "false");
                valSpan.style.color = isDisabled ? "#64748B" : (isOn ? AW_BLUE : "#94A3B8");
                cell.style.background = isDisabled ? "#0A0D12" : "#0D1117";
                cell.style.borderColor = isDisabled ? "#1E293B" : (isOn ? "rgba(0, 225, 255, 0.72)" : "#1E293B");
                cell.style.boxShadow = isDisabled ? "none" : (isOn ? "0 0 6px rgba(0, 225, 255, 0.28)" : "none");
                cell.style.opacity = isDisabled ? "0.55" : "1.0";
                cell.style.cursor = isDisabled ? "not-allowed" : "pointer";
                cell.disabled = isDisabled;
                cell.title = isDisabled ? `${baseTitle}: Disabled (DiT model loaded)` : `${baseTitle}: ${isOn ? "ON" : "OFF"} (click to toggle)`;
                continue;
            }
            const rawVal = w ? w.value : "None";
            valSpan.textContent = formatCompactSelectorValue(wName, rawVal);
            const isNeutral = !rawVal || rawVal === "None" || String(rawVal).startsWith("Auto / None");
            valSpan.style.color = isDisabled ? "#64748B" : (isNeutral ? "#E2E8F0" : "#F1F5F9");
            cell.style.background = isDisabled ? "#0A0D12" : "#0D1117";
            cell.style.borderColor = isDisabled ? "#1E293B" : (isNeutral ? "#1E293B" : "rgba(0, 225, 255, 0.60)");
            cell.style.boxShadow = isDisabled ? "none" : (isNeutral ? "none" : "0 0 5px rgba(0, 225, 255, 0.20)");
            cell.style.opacity = isDisabled ? "0.45" : "1.0";
            cell.style.cursor = isDisabled ? "not-allowed" : "pointer";
            cell.disabled = isDisabled;
            cell.title = isArmedLocked
                ? `${baseTitle}: ${rawVal} (Locked while Generator is Armed)`
                : (isDisabled ? `${baseTitle}: ${rawVal} (Locked by Puppeteer)` : `${baseTitle}: ${rawVal}`);
        }
    };

    node._syncSelectorRowVisuals();
    return domW;
}

export function renderLipServiceLiveCompilePanel(node, bodyEl) {
    if (!node || !bodyEl) return;
    bodyEl.innerHTML = "";
    const lane = node.lane !== undefined ? node.lane : 1;
    const dialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : resolveDialectKey(node);
    const fam = String(node.upstreamFamily || "sdxl_base");
    node._ssgCompilePanel?.setSubtitle?.(`B${lane} · ${dialect}`);

    const makeSection = (titleText, tagText, bodyText, extraCls = "") => {
        const sec = document.createElement("div");
        sec.className = "ssg-fp-section";
        const hdr = document.createElement("div");
        hdr.className = "ssg-fp-sec-hdr";
        const t = document.createElement("span");
        t.textContent = titleText;
        const tg = document.createElement("span");
        tg.className = "ssg-fp-sec-tag";
        tg.textContent = tagText || "";
        hdr.append(t, tg);
        const txt = document.createElement("pre");
        txt.className = `ssg-fp-text ${extraCls} ${bodyText ? "" : "is-empty"}`.trim();
        txt.textContent = bodyText || "(empty)";
        sec.append(hdr, txt);
        return sec;
    };

    // Global (Box 0)
    const rawPos = node._liveExecutedPositive !== null && node._liveExecutedPositive !== undefined
        ? String(node._liveExecutedPositive)
        : String(typeof node.compilePositivePrompt === "function" ? (node.compilePositivePrompt() || "") : "");
    const rawNeg = node._liveExecutedNegative !== null && node._liveExecutedNegative !== undefined
        ? String(node._liveExecutedNegative)
        : String(typeof node.compileNegativePrompt === "function" ? (node.compileNegativePrompt() || "") : "");
    bodyEl.appendChild(makeSection("Global (Box 0) — Positive", fam.toUpperCase(), rawPos.trim()));
    if (node.resolveEffectiveCondMode?.() !== "Single" || rawNeg.trim()) {
        bodyEl.appendChild(makeSection("Global (Box 0) — Negative", dialect, rawNeg.trim(), "is-neg"));
    }

    // Regional (Boxes 1–6)
    const boxMap = node.regionalEngine?.boxes;
    const regIds = (boxMap instanceof Map)
        ? Array.from(boxMap.keys()).map(k => parseInt(k, 10)).filter(id => id >= 1 && id <= 6).sort((a, b) => a - b)
        : [];
    const divider = document.createElement("div");
    divider.className = "ssg-fp-sec-hdr";
    divider.style.cssText = "padding:4px 2px 0;border-top:1px solid #1E293B;margin-top:2px;color:#94A3B8;";
    divider.textContent = regIds.length > 0 ? `REGIONAL (BOXES 1–6) · ${regIds.length} ACTIVE` : "REGIONAL (BOXES 1–6) · NONE";
    bodyEl.appendChild(divider);

    for (const bid of regIds) {
        const box = boxMap.get(bid);
        const execReg = node._liveExecutedRegionalPrompts?.[bid] ?? node._liveExecutedRegionalPrompts?.[String(bid)];
        const compiled = execReg !== undefined && execReg !== null
            ? String(execReg)
            : String(box?.compiled_prompt || (typeof node.compileBoxRegionalPrompt === "function" ? node.compileBoxRegionalPrompt(bid) : "") || box?.prompt || "");
        const planeTag = String(box?.depth || box?.plane || "FG").toUpperCase();
        const actorTag = box?.actor && box.actor !== "none" && box.actor !== "auto" ? `${planeTag} · ${box.actor}` : planeTag;
        bodyEl.appendChild(makeSection(`Box ${bid} (${REGION_LABELS[bid] || bid})`, actorTag, compiled.trim()));
    }
}

export function createTelemetryWidgetElements() {
    const telemetryContainer = document.createElement("div");
    telemetryContainer.className = "ssg-lip-telemetry-container";
    telemetryContainer.style.position = "relative";
    telemetryContainer.style.width = "100%";
    telemetryContainer.style.boxSizing = "border-box";
    telemetryContainer.style.height = "26px";
    telemetryContainer.style.minHeight = "26px";
    telemetryContainer.style.maxHeight = "26px";
    telemetryContainer.style.flex = "0 0 26px";
    telemetryContainer.style.padding = "2px 8px";
    telemetryContainer.style.background = "rgba(10, 13, 17, 0.95)";
    telemetryContainer.style.border = "1px solid rgba(0, 229, 255, 0.35)";
    telemetryContainer.style.borderRadius = "3px";
    telemetryContainer.style.display = "flex";
    telemetryContainer.style.alignItems = "center";
    telemetryContainer.style.justifyContent = "center";
    telemetryContainer.style.fontFamily = "'Courier New', Courier, monospace";
    telemetryContainer.style.fontSize = "10px";
    telemetryContainer.style.userSelect = "none";
    telemetryContainer.style.marginTop = "4px";

    const statusBadge = document.createElement("span");
    statusBadge.className = "ssg-lip-status-badge";
    statusBadge.style.fontWeight = "bold";
    statusBadge.style.letterSpacing = "0.5px";

    telemetryContainer.appendChild(statusBadge);

    return {
        container: telemetryContainer,
        status: statusBadge
    };
}

export function updateTelemetryWidget(node) {
    if (!node?._telemetryWidgetElements || !node.regionalEngine) return;
    const { status } = node._telemetryWidgetElements;

    // Query the actual boxes Map directly from the engine
    const boxMap = node.regionalEngine.boxes;
    let boxCount = 0;
    if (boxMap instanceof Map) {
        for (const [id] of boxMap.entries()) {
            const numId = parseInt(id, 10);
            if (numId >= 1 && numId <= 6) boxCount++;
        }
    }

    const isArmed = Boolean(node.generatorEngine?.isArmed);
    const genPrefix = isArmed ? "Gen: Armed" : "Gen: Idle";

    if (boxCount === 0) {
        status.textContent = `${genPrefix} • Regional Studio: Global Only`;
        status.style.color = isArmed ? AW_EMERALD : AW_BLUE;
    } else {
        status.textContent = `${genPrefix} • Regional Studio: [${boxCount}] Active`;
        status.style.color = AW_EMERALD;
    }

    const telemW = node.widgets?.find(w => w.name === "ssg_lip_telemetry_widget");
    if (telemW) {
        const prevVal = telemW.value;
        const nextVal = status.textContent;
        if (typeof telemW.setValue === "function") {
            telemW.setValue(nextVal, { node, canvas: app.canvas });
        } else {
            telemW.value = nextVal;
            node.onWidgetChanged?.(telemW.name, nextVal, prevVal, telemW);
        }
    }
    app.graph?.setDirtyCanvas(true, true);
    app.canvas?.setDirty(true, true);
}

export function updateCondModeVisibility(node) {
    const effMode = typeof node.resolveEffectiveCondMode === "function" ? node.resolveEffectiveCondMode() : resolveEffectiveCondMode(node);
    const isSingle = (effMode === "Single");
    const dialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : resolveDialectKey(node);
    const isDiTDialect = (dialect === "NATURAL");
    const qualW = node.widgets?.find(w => w.name === "auto_quality");
    if (qualW) qualW.disabled = isDiTDialect;
    node._syncSelectorRowVisuals?.();
    const negW = node.widgets?.find(w => w.name === "negative_prompt");
    if (negW) {
        negW.hidden = isSingle;
        negW.type = isSingle ? "hidden" : "customtext";
        if (negW.options) negW.options.hidden = isSingle;
        for (const k of ["element", "inputEl"]) {
            if (negW[k]?.style) negW[k].style.display = isSingle ? "none" : "";
            const wrapper = negW[k]?.closest?.(".dom-widget");
            if (wrapper?.style) wrapper.style.display = isSingle ? "none" : "";
        }
    }

    if (node.regionalEngine && typeof node.regionalEngine._updatePromptBarState === "function") {
        node.regionalEngine._updatePromptBarState();
    }

    node.updateNodeFaceGeometry();

    if (typeof node.setSize === "function") {
        node.setSize(node.size);
    }
    if (app.canvas) {
        app.canvas.draw(true, true);
        if (typeof app.canvas.setDirty === "function") {
            app.canvas.setDirty(true, true);
        }
    }
    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

export function reorderCanvasWidgets(node) {
    if (!Array.isArray(node.widgets)) return;
    const sockW = node.widgets.find(w => w.name === "target_socket");
    const btnW = node.widgets.find(w => w.ssg_id === "ssg_module_settings_btn");
    const qualW = node.widgets.find(w => w.name === "auto_quality");
    const selectorRowsW = node.widgets.find(w => w.name === "ssg_lip_selector_rows");
    const framingW = node.widgets.find(w => w.name === "aspect_ratio");
    const mediumW = node.widgets.find(w => w.name === "base_medium");
    const angleW = node.widgets.find(w => w.name === "camera_angle");
    const lensW = node.widgets.find(w => w.name === "lens_aperture");
    const shotFramingW = node.widgets.find(w => w.name === "shot_framing");
    const seedW = node.widgets.find(w => w.name === "seed");
    const telemW = node.widgets.find(w => w.name === "ssg_lip_telemetry_widget");
    const posW = node.widgets.find(w => w.name === "positive_prompt");
    const negW = node.widgets.find(w => w.name === "negative_prompt");

    const controlWidgets = node.widgets.filter(w => w && w.name && w.name.toLowerCase().includes("control") && w !== telemW);

    // Keep original serialized widget order intact while presenting the compact 2x3 selector grid on the node face.
    // `auto_quality` stays hidden with its serialization intact; `shot_framing` is serialize:false so legacy widgets_values indices never shift.
    const topStack = [sockW, btnW, telemW, qualW, selectorRowsW, framingW, mediumW, angleW, lensW, seedW, ...controlWidgets].filter(Boolean);
    const bottomPrompts = [posW, negW].filter(Boolean);
    const tailHidden = [shotFramingW].filter(Boolean);

    const claimedSet = new Set([...topStack, ...bottomPrompts, ...tailHidden]);
    const remainder = node.widgets.filter(w => !claimedSet.has(w));

    node.widgets = [...topStack, ...remainder, ...bottomPrompts, ...tailHidden].filter(Boolean);
    node._syncSelectorRowVisuals?.();
}

export function updateNodeFaceGeometry(node) {
    const baseW = CHASSIS_WIDTH_DECK;
    // Preserve Lip Service's standard 458px dual-conditioning spawned outer height:
    // 236 (header + controls + 2x3 selector grid) + 97 (pos) + 97 (neg) + 28 (control_after_generate) = 458.
    // Vertical space reclaimed from folding auto_quality into the 2x3 grid expands the prompt boxes (+37px each vs 60px).
    const hasControlWidget = (node.widgets || []).some(w => w && w.name && w.name.toLowerCase().includes("control"));
    const controlH = hasControlWidget ? 28 : 0;
    const posW = node.widgets?.find(w => w.name === "positive_prompt");
    const negW = node.widgets?.find(w => w.name === "negative_prompt");
    const showPos = Boolean(posW && !posW.hidden);
    const showNeg = Boolean(negW && !negW.hidden);
    let calcH = 236 + controlH;
    if (showPos && showNeg) {
        calcH += 97 + 97;
    } else if (showPos) {
        calcH += 134;
    } else if (showNeg) {
        calcH += 97;
    }
    node.size = [baseW, calcH];
    if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
}

export function computeNaturalHeight(node) {
    let total = 28;
    let visiblePromptCount = 0;
    (node.widgets || []).forEach(w => {
        if (w.hidden || w.options?.hidden || w.type === "hidden") return;
        if (w.name === "ssg_lip_telemetry_widget") {
            total += 30;
            return;
        }
        if (w.name === "ssg_lip_selector_rows") {
            total += 62;
            return;
        }
        if (w.name === "positive_prompt" || w.name === "negative_prompt") {
            const el = w.inputEl || w.element;
            if (el && el.style?.display === "none") return;
            visiblePromptCount++;
            const measuredH = el?.getBoundingClientRect?.().height || 0;
            const promptH = measuredH > 20 ? measuredH : 102;
            total += promptH + 6;
            return;
        }
        if (typeof w.computeSize === "function") {
            total += (w.computeSize(CHASSIS_WIDTH_DECK)[1] || 24) + 4;
        } else {
            total += (w.height || 24) + 4;
        }
    });
    const minOuterH = visiblePromptCount >= 2 ? 458 : (visiblePromptCount === 1 ? 398 : 264);
    return Math.max(minOuterH, total + 10);
}


export function applyAspectFromPuppeteer(node, ratio, options = {}, framingWidget = null) {
    if (node._isConfiguring || !node._isHydrated || node._isSyncingAspectFromPuppeteer || node._suppressComboSync) {
        return false;
    }
    const cleanRatio = String(ratio || "1:1").trim() || "1:1";
    const fW = node.widgets?.find(w => w.name === "aspect_ratio") || framingWidget;
    let targetLabel = "None";
    if (cleanRatio === "1:1" && options.clearFramingCombo !== false) {
        targetLabel = "None";
    } else {
        targetLabel = FRAMING_OPTIONS.find(
            opt => opt.startsWith(`${cleanRatio} `) || opt === cleanRatio || opt.includes(`(${cleanRatio})`)
        ) || "None";
    }
    const currentRatio = node.regionalEngine?.aspectRatio || "1:1";
    if (currentRatio === cleanRatio && (!fW || fW.value === targetLabel)) {
        return false;
    }
    node._isSyncingAspectFromPuppeteer = true;
    node._suppressComboSync = true;
    try {
        clearSectionFromBox(node, "framing_ratios", 0);
        if (targetLabel === "None") {
            node._lastRolledFramingLabel = null;
            if (typeof node.chipEngine?.setRolledFraming === "function") node.chipEngine.setRolledFraming(null);
        } else {
            const card = findDeckCard(node, "framing_ratios", targetLabel);
            if (card) {
                node._lastRolledFramingLabel = card.label || targetLabel;
                if (typeof node.chipEngine?.setRolledFraming === "function") node.chipEngine.setRolledFraming(card.card_id);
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
        }
        node.regionalEngine?.setAspectRatio(cleanRatio);
        if (fW) {
            const prevVal = fW.value;
            if (typeof fW.setValue === "function") {
                fW.setValue(targetLabel, { node, canvas: app.canvas });
            } else {
                fW.value = targetLabel;
                node.onWidgetChanged?.(fW.name, targetLabel, prevVal, fW);
            }
        }
        const lane = node.lane !== undefined ? node.lane : 1;
        if (!window.SSG_BUS) window.SSG_BUS = { channels: {} };
        if (!window.SSG_BUS.channels[lane]) window.SSG_BUS.channels[lane] = {};
        if (!window.SSG_BUS.channels[lane].optics) window.SSG_BUS.channels[lane].optics = {};
        window.SSG_BUS.channels[lane].optics.aspect_ratio = cleanRatio;
        window.SSG_BUS.channels[lane].aspect_ratio = cleanRatio;
    } finally {
        node._suppressComboSync = false;
        node._isSyncingAspectFromPuppeteer = false;
    }
    node.onEngineStateSync();
    if (typeof node.updateTelemetryWidget === "function") node.updateTelemetryWidget();
    if (node._activeChassisModal) {
        node.regionalEngine?.renderCanvas?.();
        node.renderAccordionNavTree?.();
        node.chipEngine?.refreshVisibleBadges?.(node._activeChassisModal.win);
    }
    return true;
}


function resolveFramingComboLabel(node, isArmed) {
    let matchedLabel = "None";
    if (isArmed && node._lastRolledFramingLabel) {
        matchedLabel = FRAMING_OPTIONS.find(
            opt => opt === node._lastRolledFramingLabel || opt.toLowerCase() === String(node._lastRolledFramingLabel).toLowerCase()
        ) || "None";
    }
    if (matchedLabel === "None") {
        for (const [cId, boxSet] of (node.chipEngine?.selections || new Map()).entries()) {
            if (boxSet.has(0)) {
                const cItem = node.chipEngine.cardLookup.get(cId);
                if (cItem?.section?.section_id === "framing_ratios") {
                    matchedLabel = cItem.card?.label || "None";
                    break;
                }
            }
        }
    }
    if (matchedLabel === "None") {
        const curRatio = node.regionalEngine?.aspectRatio || "1:1";
        if (curRatio !== "1:1") {
            matchedLabel = FRAMING_OPTIONS.find(
                opt => opt.startsWith(`${curRatio} `) || opt === curRatio || opt.includes(`(${curRatio})`)
            ) || "None";
        }
    }
    return matchedLabel;
}

function resolveMediumComboLabel(node, isArmed) {
    let activeMediumLabel = "None";
    let curMediumId = null;
    if (isArmed) {
        const pool = node.chipEngine?.armedMediumPool;
        const isClearedPool = Boolean(node.chipEngine?.customizedArmedPools?.has("base_mediums") && (!pool || pool.size === 0));
        const poolAllows = (id) => Boolean(id && id !== "None" && (!pool || pool.size === 0 || pool.has(id)));
        if (poolAllows(node._lastRolledMediumId) && !isClearedPool) {
            curMediumId = node._lastRolledMediumId;
        } else if (poolAllows(node.chipEngine?.rolledMedium) && !isClearedPool) {
            curMediumId = node.chipEngine.rolledMedium;
        } else if (pool && pool.size === 1) {
            curMediumId = Array.from(pool)[0];
        } else if (!isClearedPool && (!pool || pool.size === 0)) {
            curMediumId = node.chipEngine?.idleSelectedMedium || null;
        }
    } else {
        curMediumId = node.chipEngine?.idleSelectedMedium || null;
    }

    if (curMediumId && curMediumId !== "None") {
        const catalog = node.chipEngine?.standardMediumCatalog || [];
        const matched = catalog.find(m => m.id === curMediumId || m.card_id === curMediumId);
        if (matched) {
            activeMediumLabel = matched.label || "None";
        } else {
            const cItem = node.chipEngine?.cardLookup?.get(curMediumId);
            if (cItem?.card?.label) activeMediumLabel = cItem.card.label;
        }
    }
    if (activeMediumLabel === "None") {
        for (const [cId, boxSet] of (node.chipEngine?.selections || new Map()).entries()) {
            if (boxSet.has(0)) {
                const cItem = node.chipEngine.cardLookup.get(cId);
                if (cItem?.section?.section_id === "base_mediums") {
                    activeMediumLabel = cItem.card?.label || "None";
                    break;
                }
            }
        }
    }
    return activeMediumLabel;
}

function resolveAngleComboLabel(node, isArmed) {
    let activeAngleLabel = "None";
    if (isArmed && node._lastRolledVantageLabel) {
        activeAngleLabel = ANGLE_OPTIONS.find(
            opt => opt === node._lastRolledVantageLabel || opt.toLowerCase() === String(node._lastRolledVantageLabel).toLowerCase()
        ) || "None";
    }
    if (activeAngleLabel === "None") {
        for (const [cId, boxSet] of (node.chipEngine?.selections || new Map()).entries()) {
            if (boxSet.has(0)) {
                const cItem = node.chipEngine.cardLookup.get(cId);
                if (cItem?.section?.section_id === "vantage_composition") {
                    activeAngleLabel = cItem.card?.label || "None";
                    break;
                }
            }
        }
    }
    return activeAngleLabel;
}

function resolveLensComboLabel(node, isArmed) {
    let activeLensLabel = "None";
    if (isArmed) {
        const rolledLbl = node._lastRolledLensLabel || (node.chipEngine?.rolledLens ? LENS_ID_TO_LABEL[node.chipEngine.rolledLens] : null);
        if (rolledLbl) {
            activeLensLabel = LENS_OPTIONS.find(
                opt => opt === rolledLbl || opt.toLowerCase() === String(rolledLbl).toLowerCase()
            ) || "None";
        }
    }
    if (activeLensLabel === "None") {
        for (const [cId, boxSet] of (node.chipEngine?.selections || new Map()).entries()) {
            if (cId === "lens_none") continue;
            if (boxSet.has(0)) {
                const cItem = node.chipEngine.cardLookup.get(cId);
                if (cItem?.section?.section_id === "lens_aperture") {
                    activeLensLabel = cItem.card?.label || LENS_ID_TO_LABEL[cId] || "None";
                    break;
                }
                if (LENS_ID_TO_LABEL[cId]) {
                    activeLensLabel = LENS_ID_TO_LABEL[cId];
                    break;
                }
            }
        }
    }
    if (activeLensLabel === "None" && !isArmed && (!node.chipEngine?.cardLookup || node.chipEngine.cardLookup.size === 0) && node._pendingLensAperture) {
        activeLensLabel = LENS_OPTIONS.find(
            opt => opt === node._pendingLensAperture || opt.toLowerCase() === String(node._pendingLensAperture).toLowerCase()
        ) || "None";
    }
    return activeLensLabel;
}


function resolveShotFramingComboLabel(node, isArmed) {
    const autoLabel = SHOT_FRAMING_OPTIONS[0];
    let matchedLabel = autoLabel;
    if (isArmed && node._lastRolledShotFramingLabel) {
        matchedLabel = SHOT_FRAMING_OPTIONS.find(
            opt => opt === node._lastRolledShotFramingLabel || opt.toLowerCase() === String(node._lastRolledShotFramingLabel).toLowerCase()
        ) || autoLabel;
    }
    if (matchedLabel === autoLabel) {
        for (const [cId, boxSet] of (node.chipEngine?.selections || new Map()).entries()) {
            if (cId === "shot_auto") continue;
            if (boxSet.has(0)) {
                const cItem = node.chipEngine.cardLookup?.get(cId);
                if (cItem?.section?.section_id === "shot_framing") {
                    matchedLabel = cItem.card?.label || SHOT_FRAMING_ID_TO_LABEL[cId] || autoLabel;
                    break;
                }
                if (SHOT_FRAMING_ID_TO_LABEL[cId]) {
                    matchedLabel = SHOT_FRAMING_ID_TO_LABEL[cId];
                    break;
                }
            }
        }
    }
    if (matchedLabel === autoLabel && !isArmed && (!node.chipEngine?.cardLookup || node.chipEngine.cardLookup.size === 0) && node._pendingShotFraming) {
        matchedLabel = SHOT_FRAMING_OPTIONS.find(
            opt => opt === node._pendingShotFraming || opt.toLowerCase() === String(node._pendingShotFraming).toLowerCase()
        ) || autoLabel;
    }
    return matchedLabel;
}

export function syncFrontCombosFromEngine(node) {
    if (node._suppressComboSync) return;
    node._suppressComboSync = true;
    try {
        const isArmed = Boolean(node.generatorEngine?.isArmed);
        const applyReactiveComboValue = (w, nextVal) => {
            if (!w) return;
            const prevVal = w.value;
            if (typeof w.setValue === "function") {
                w.setValue(nextVal, { node, canvas: app.canvas });
            } else {
                w.value = nextVal;
                node.onWidgetChanged?.(w.name, nextVal, prevVal, w);
            }
        };

        const fW = node.widgets?.find(w => w.name === "aspect_ratio");
        if (fW) applyReactiveComboValue(fW, resolveFramingComboLabel(node, isArmed));

        const sfW = node.widgets?.find(w => w.name === "shot_framing");
        if (sfW) applyReactiveComboValue(sfW, resolveShotFramingComboLabel(node, isArmed));

        const mW = node.widgets?.find(w => w.name === "base_medium");
        if (mW) applyReactiveComboValue(mW, resolveMediumComboLabel(node, isArmed));

        const aW = node.widgets?.find(w => w.name === "camera_angle");
        if (aW) applyReactiveComboValue(aW, resolveAngleComboLabel(node, isArmed));

        const lW = node.widgets?.find(w => w.name === "lens_aperture");
        if (lW) applyReactiveComboValue(lW, resolveLensComboLabel(node, isArmed));
    } finally {
        node._suppressComboSync = false;
    }
    node._syncSelectorRowVisuals?.();
    app.graph?.setDirtyCanvas(true, true);
    app.canvas?.setDirty(true, true);
}

export function applyArmedDimmingRules(node) {
    // When armed, lock & dim Global Canvas sections except base_mediums (which stays interactive).
    node?.chipEngine?.updateGeneratorControlsVisibility?.();
    const root = node?._activeChassisModal?.win || (typeof document !== "undefined" ? document : null);
    if (root) {
        node?.chipEngine?.refreshVisibleBadges?.(root);
    }
    node?._syncSelectorRowVisuals?.();
}



export function buildHUDModeBadge(node) {
    const isArmed = node.generatorEngine?.isArmed ?? false;
    return [
        {
            text: isArmed ? "GEN" : "NORM",
            color: isArmed ? AW_EMERALD : "#64748B",
            bgColor: isArmed ? "rgba(0, 255, 102, 0.15)" : "rgba(100, 116, 139, 0.2)",
            border: isArmed ? "rgba(0, 255, 102, 0.4)" : "rgba(100, 116, 139, 0.3)",
            title: isArmed ? "Generator Armed (Auto-rolls on Queue). Click to switch to Manual." : "Manual Mode. Click to arm Generator.",
            onClick: () => {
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
                node.setDirtyCanvas(true, true);
                updateHUDState(app);
                if (node._activeChassisModal) {
                    if (node._centerBayEl) node.buildCenterStudio(node._centerBayEl);
                    node.renderAccordionNavTree();
                    node.updateAccordionBadges();
                    node.applyArmedDimmingRules();
                    if (node._rightRailEl) node.buildSettingsDeck(node._rightRailEl);
                    node.renderPreviewDeck();
                    node.updateTokenHealthMeter();
                    if (shouldFlashCast) {
                        flashCastSizeDropdown(node);
                    }
                }
            }
        },
        {
            text: node.activeSlot || "A",
            color: "#38bdf8",
            bgColor: "rgba(56, 189, 248, 0.15)",
            border: "rgba(56, 189, 248, 0.4)",
            title: `Active Prompt Bank [${node.activeSlot}]. Click to cycle A-E.`,
            onClick: () => {
                const slots = ["A", "B", "C", "D", "E"];
                const nextIdx = (slots.indexOf(node.activeSlot) + 1) % slots.length;
                node.switchSlot(slots[nextIdx]);
            }
        }
    ];
}
