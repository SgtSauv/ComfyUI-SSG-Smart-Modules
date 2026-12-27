// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_studio.js
// Status: Lip Service 3-Column Studio Modal Layout & Left-Rail Accordion Builder
// ==========================================================================

/**
 * SSG Smart Modules - Studio Layout & Navigation
 * File: ./web/js/engines/ssg_lip_service_studio.js
 */

import {
    createStandardChassis,
    applyLiteGraphGuard,
    createStackBankCockpit,
    hasActiveChildOverlay,
    isNodeHardBypassed,
    AW_BLUE,
    AW_EMERALD
} from "../ssg_module_ui.js";
import { migrateBoxToAnchorXY } from "./ssg_regional_engine.js";
import { ensureModelMatrixLoaded, getSocketNodeForChannel, resolveRootGraph } from "../ssg_bus.js";
import { getMissingLipServiceCompanions } from "./ssg_lip_companion_gate.js";
import { app } from "../../../../scripts/app.js";

function getMissingStudioCompanions(node) {
    return getMissingLipServiceCompanions(node, {
        fallbackGraph: app?.graph || null,
        resolveRootGraph,
        getSocketNodeForChannel,
        isNodeHardBypassed
    });
}

const REGION_LABELS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}
const TAB_ICON_MAP = {
    deck_lora_triggers: "⚡", lora_triggers: "⚡",
    deck_global_canvas: "🎨", global_canvas: "🎨",
    camera: "📷", canvas: "🎨",
    lighting: "💡", poses: "🏃", actions: "🏃", wildcards: "✨", chaos: "🎲"
};

export function getDeckSelectionCount(node, deckId) {
    if (!node.chipEngine) return 0;
    const isArmed = Boolean(node.generatorEngine?.isArmed);

    if (deckId === "deck_lora_triggers") {
        let loraCount = 0;
        for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
            if (!cardId || !cardId.startsWith("card_lora_") || !boxSet || boxSet.size === 0) continue;
            loraCount++;
        }
        return loraCount;
    }

    if (isArmed) {
        let armedCount = 0;
        const deck = node.chipEngine.decks.get(deckId);
        if (!deck) return 0;

        for (const sec of deck.sections || []) {
            const sId = sec.section_id;
            if (sId === "subject_position") continue;
            if (node.chipEngine.isGlobalCanvasSectionLocked?.(sId)) continue;

            if (sId === "base_mediums") {
                armedCount += (node.chipEngine.armedMediumPool ? node.chipEngine.armedMediumPool.size : 0);
            } else {
                const pool = node.chipEngine.armedCandidatePools?.get(sId);
                if (pool) {
                    armedCount += pool.size;
                }
            }
        }
        return armedCount;
    }

    let count = 0;
    for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
        if (!cardId || cardId.startsWith("vcard_") || cardId.startsWith("card_lora_") || !boxSet || boxSet.size === 0) continue;
        const item = node.chipEngine.cardLookup.get(cardId);
        if (item && item.deck_id === deckId) count++;
    }

    const isDesignDeck = deckId === "deck_global_canvas";

    if (isDesignDeck && node.chipEngine.idleSelectedMedium && node.chipEngine.idleSelectedMedium !== "None") {
        count += 1;
    }

    return count;
}

export function createAccordionSection(deckId, title, icon, initialCount = 0) {
    const sec = document.createElement("div");
    sec.className = "ssg-accordion-section";
    sec.dataset.deckId = deckId;
    sec.style.cssText = "background: #101419; border: 1px solid #1E293B; border-radius: 4px; overflow: visible; display: flex; flex-direction: column; flex-shrink: 0;";

    const header = document.createElement("div");
    header.className = "ssg-accordion-header";
    header.title = `Toggle ${title} Deck`;
    header.style.cssText = "display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; cursor: pointer; user-select: none; background: #131922; border-bottom: 1px solid transparent; transition: background 0.12s ease;";

    const titleWrap = document.createElement("div");
    titleWrap.style.cssText = "display: flex; align-items: center; gap: 6px; overflow: hidden;";

    const iconEl = document.createElement("span");
    iconEl.textContent = icon || "📁";
    iconEl.style.fontSize = "11px";

    const labelEl = document.createElement("span");
    labelEl.className = "ssg-accordion-label";
    labelEl.textContent = title;
    labelEl.style.cssText = "font-size: 10px; font-weight: bold; color: #F1F5F9; font-family: monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;";

    titleWrap.appendChild(iconEl);
    titleWrap.appendChild(labelEl);
    header.appendChild(titleWrap);

    const metaWrap = document.createElement("div");
    metaWrap.style.cssText = "display: flex; align-items: center; gap: 6px; flex-shrink: 0;";

    const badge = document.createElement("span");
    badge.className = "ssg-accordion-badge";
    badge.textContent = String(initialCount);
    badge.style.cssText = `font-size: 9px; font-weight: bold; font-family: monospace; padding: 1px 5px; border-radius: 8px; background: ${initialCount > 0 ? "rgba(0, 229, 255, 0.2)" : "rgba(100, 116, 139, 0.2)"}; color: ${initialCount > 0 ? AW_BLUE : "#64748B"}; border: 1px solid ${initialCount > 0 ? AW_BLUE : "transparent"};`;

    const arrow = document.createElement("span");
    arrow.className = "ssg-accordion-arrow";
    arrow.textContent = "▼";
    arrow.style.cssText = "font-size: 8px; color: #64748B; transition: transform 0.2s ease;";

    metaWrap.appendChild(badge);
    metaWrap.appendChild(arrow);
    header.appendChild(metaWrap);

    const body = document.createElement("div");
    body.className = "ssg-accordion-body";
    body.style.cssText = "display: none; flex-direction: column; height: auto; max-height: none; overflow: visible; background: #07090C; padding: 6px;";

    header.onclick = () => {
        const isOpen = body.style.display === "flex";
        body.style.display = isOpen ? "none" : "flex";
        header.style.borderBottomColor = isOpen ? "transparent" : "#1E293B";
        arrow.style.transform = isOpen ? "rotate(0deg)" : "rotate(180deg)";
    };

    sec.appendChild(header);
    sec.appendChild(body);
    return { element: sec, header, badge, body, arrow, deckId };
}

export function updateAccordionBadges(node) {
    if (!node._accordionHandles) return;
    for (const [deckId, handle] of node._accordionHandles.entries()) {
        if (!handle || !handle.badge) continue;
        const count = node.getDeckSelectionCount(deckId);
        handle.badge.textContent = String(count);
        if (count > 0) {
            handle.badge.style.color = AW_BLUE;
            handle.badge.style.background = "rgba(0, 229, 255, 0.2)";
            handle.badge.style.borderColor = AW_BLUE;
        } else {
            handle.badge.style.color = "#64748B";
            handle.badge.style.background = "rgba(100, 116, 139, 0.2)";
            handle.badge.style.borderColor = "transparent";
        }
    }
}

export function renderAccordionNavTree(node) {
    const container = node._leftRailEl;
    if (!container) return;

    const openDeckIds = new Set();
    if (node._accordionHandles) {
        for (const [deckId, handle] of node._accordionHandles.entries()) {
            if (handle?.body && handle.body.style.display === "flex") {
                openDeckIds.add(deckId);
            }
        }
    }

    container.innerHTML = "";
    node._accordionHandles = new Map();

    const restoreAccordionState = (deckId, handle, forceState = null) => {
        const shouldBeOpen = forceState !== null ? forceState : openDeckIds.has(deckId);
        if (shouldBeOpen) {
            handle.body.style.display = "flex";
            handle.header.style.borderBottomColor = "#1E293B";
            handle.arrow.style.transform = "rotate(180deg)";
        } else {
            handle.body.style.display = "none";
            handle.header.style.borderBottomColor = "transparent";
            handle.arrow.style.transform = "rotate(0deg)";
        }
    };

    if (node.chipEngine.decks.has("deck_lora_triggers")) {
        const count = node.getDeckSelectionCount("deck_lora_triggers");
        const loraSec = node.createAccordionSection("deck_lora_triggers", "LoRA Triggers", "⚡", count);
        node._accordionHandles.set("deck_lora_triggers", loraSec);
        node.chipEngine.renderDeckWorkspace("deck_lora_triggers", loraSec.body);
        restoreAccordionState("deck_lora_triggers", loraSec, openDeckIds.has("deck_lora_triggers") ? true : false);
        container.appendChild(loraSec.element);
    }

    const globalCanvasId = "deck_global_canvas";
    const globalDeck = node.chipEngine.decks.get(globalCanvasId);
    if (globalDeck) {
        const gCount = node.getDeckSelectionCount(globalCanvasId);
        const gSec = node.createAccordionSection(globalCanvasId, globalDeck.tab_label || "Global Canvas", "🎨", gCount);
        node._accordionHandles.set(globalCanvasId, gSec);

        node.chipEngine.renderDeckWorkspace(globalCanvasId, gSec.body);
        restoreAccordionState(globalCanvasId, gSec, openDeckIds.has(globalCanvasId) ? true : true);
        container.appendChild(gSec.element);
    }

    const handledDecks = new Set([
        "deck_lora_triggers",
        globalCanvasId
    ]);

    for (const [dId, deck] of node.chipEngine.decks.entries()) {
        if (handledDecks.has(dId)) continue;
        const label = deck.tab_label || deck.name || dId;
        const lower = (dId + " " + label).toLowerCase();
        let icon = "📁";
        for (const [k, ic] of Object.entries(TAB_ICON_MAP)) {
            if (lower.includes(k)) { icon = ic; break; }
        }
        const count = node.getDeckSelectionCount(dId);
        const sec = node.createAccordionSection(dId, label, icon, count);
        node._accordionHandles.set(dId, sec);
        node.chipEngine.renderDeckWorkspace(dId, sec.body);
        restoreAccordionState(dId, sec, openDeckIds.has(dId) ? true : false);
        container.appendChild(sec.element);
    }

    node.updateAccordionBadges();
    node.applyArmedDimmingRules();
}

const CAST_SIZE_ITEMS = [
    { value: "AUTO", label: "RND (1-4)" },
    { value: "1", label: "Solo (1G)" },
    { value: "2", label: "Duo (2R)" },
    { value: "3", label: "Trio (3R)" },
    { value: "4", label: "Quad (4R)" },
    { value: "5", label: "Penta (5R)" },
    { value: "6", label: "Hexa (6R)" }
];

export function flashCastSizeDropdown(node) {
    const sel = node?._castSizeSelectEl;
    if (!sel || !sel.isConnected) return;
    if (node._castSizeFlashTimer) {
        clearInterval(node._castSizeFlashTimer);
        node._castSizeFlashTimer = null;
    }
    const origBorder = sel.style.borderColor || "#4B5563";
    const origColor = sel.style.color || "#E2E8F0";
    const origShadow = sel.style.boxShadow || "none";
    const origBg = sel.style.background || "#111827";
    sel.style.transition = "border-color 0.14s ease, box-shadow 0.14s ease, color 0.14s ease, background 0.14s ease";

    const applyPulse = (on) => {
        if (!sel.isConnected) return;
        if (on) {
            sel.style.borderColor = "#00FF66";
            sel.style.color = "#00FF66";
            sel.style.boxShadow = "0 0 10px rgba(0, 255, 102, 0.85), inset 0 0 6px rgba(0, 255, 102, 0.25)";
            sel.style.background = "rgba(0, 255, 102, 0.16)";
        } else {
            sel.style.borderColor = origBorder;
            sel.style.color = origColor;
            sel.style.boxShadow = origShadow;
            sel.style.background = origBg;
        }
    };

    applyPulse(true);
    let step = 1;
    const totalSteps = 8; // 4 emerald pulses (~1.4s total)
    node._castSizeFlashTimer = setInterval(() => {
        if (!sel.isConnected || step >= totalSteps) {
            clearInterval(node._castSizeFlashTimer);
            node._castSizeFlashTimer = null;
            applyPulse(false);
            return;
        }
        applyPulse(step % 2 === 0);
        step += 1;
    }, 175);
}

const SEG_TIER_CARD_DEFS = [
    {
        key: "sam3",
        title: "Tier 1 (Highest Precision): SAM 3",
        accent: "#00E1FF",
        descHtml: `Best for tightly overlapping or embracing characters. Drop <code>sam3.safetensors</code> or <code>sam3.pt</code> into:<br/><code>ComfyUI/models/sam3/</code>, <code>ComfyUI/models/sams/</code>, or <code>ComfyUI/models/ultralytics/segm/</code>`,
    },
    {
        key: "sam2",
        title: "Tier 2 (Lightweight Low-VRAM): SAM 2.1",
        accent: "#F8FAFC",
        descHtml: `Fast point-prompted separation on smaller GPUs. Drop <code>sam2.1_hiera_base_plus.pt</code>, <code>sam2.1_b.pt</code>, <code>sam2.1_s.pt</code>, or <code>sam2.1_t.pt</code> into:<br/><code>ComfyUI/models/sam2/</code>, <code>ComfyUI/models/sams/</code>, or <code>ComfyUI/models/ultralytics/segm/</code>`,
    },
    {
        key: "yolo",
        title: "Tier 3 (Default — Zero-Setup): YOLOv11x-seg",
        accent: "#4ADE80",
        descHtml: `Active automatically with zero configuration (supports <code>yolo26x-seg.pt</code>, <code>yolo11x-seg.pt</code>, or any <code>yolov8*-seg.pt</code>). Matches detected person silhouettes to your <code>(x, y)</code> chest pins with contour hole-fill &amp; 22px outward dilation.`,
    },
];

const SEG_TIER_LABEL_MAP = {
    sam3: "Tier 1 — SAM 3 (Highest Precision)",
    sam2: "Tier 2 — SAM 2.1 (Low-VRAM Point-Prompted)",
    yolo: "Tier 3 — YOLOv11x-seg / YOLO Baseline",
    radial_fallback: "YOLOv11x-seg Default / Soft Radial Fallback",
};

function _buildSegTierCard(def) {
    const tierBox = document.createElement("div");
    tierBox.dataset.tierKey = def.key;
    tierBox.style.cssText = "background:rgba(16,24,39,0.9);border:1px solid rgba(148,163,184,0.3);border-radius:6px;padding:8px 10px;transition:border-color 0.15s ease, box-shadow 0.15s ease, opacity 0.15s ease;";

    const topRow = document.createElement("div");
    topRow.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;";

    const titleEl = document.createElement("div");
    titleEl.style.cssText = `font-weight:bold;color:${def.accent};font-size:11px;`;
    titleEl.textContent = def.title;

    const controlsWrap = document.createElement("div");
    controlsWrap.style.cssText = "display:flex;align-items:center;gap:6px;flex-shrink:0;";

    const availBadge = document.createElement("span");
    availBadge.style.cssText = "font-size:9px;font-weight:700;padding:2px 6px;border-radius:999px;border:1px solid #334155;color:#94A3B8;background:rgba(15,23,42,0.85);letter-spacing:0.3px;";
    availBadge.textContent = "Checking...";

    const activeBtn = document.createElement("button");
    activeBtn.type = "button";
    activeBtn.disabled = true;
    activeBtn.style.cssText = "font:bold 9px monospace;padding:2px 7px;border-radius:4px;border:1px solid #334155;background:rgba(15,23,42,0.85);color:#64748B;cursor:not-allowed;opacity:0.55;display:inline-flex;align-items:center;gap:4px;";
    activeBtn.textContent = "☐ Select";

    controlsWrap.append(availBadge, activeBtn);
    topRow.append(titleEl, controlsWrap);

    const modelLine = document.createElement("div");
    modelLine.style.cssText = "font-size:9.5px;color:#94A3B8;margin-top:4px;display:none;";

    const descEl = document.createElement("div");
    descEl.style.cssText = "color:#CBD5E1;font-size:10px;margin-top:4px;";
    descEl.innerHTML = def.descHtml;

    tierBox.append(topRow, modelLine, descEl);
    return { def, tierBox, availBadge, activeBtn, modelLine };
}

function openSegmentationTierInfoModal(anchorParent) {
    const existing = document.querySelector(".ssg-seg-tier-info-backdrop");
    if (existing) existing.remove();

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-seg-tier-info-backdrop";
    backdrop.style.cssText = "position:fixed;inset:0;z-index:100210;background:rgba(4,7,12,0.72);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;padding:72px 16px 16px 16px;box-sizing:border-box;";
    applyLiteGraphGuard(backdrop);

    const card = document.createElement("div");
    card.style.cssText = `width:520px;max-width:94vw;max-height:calc(100vh - 88px);overflow-y:auto;background:#0B111C;border:1.5px solid #00E1FF;border-radius:8px;box-shadow:0 0 28px rgba(0,225,255,0.28);color:#E2E8F0;font-family:monospace;padding:14px 16px;display:flex;flex-direction:column;gap:10px;box-sizing:border-box;`;
    applyLiteGraphGuard(card);

    let onEscKey = null;
    const dismissTierInfo = () => {
        if (onEscKey) {
            window.removeEventListener("keydown", onEscKey, true);
            onEscKey = null;
        }
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
    };
    onEscKey = (e) => {
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            dismissTierInfo();
        }
    };
    window.addEventListener("keydown", onEscKey, true);

    const head = document.createElement("div");
    head.style.cssText = "display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1E293B;padding-bottom:8px;";
    head.innerHTML = `<span style="font-size:12px;font-weight:800;color:#00E1FF;">🎯 Boxless Chest-Pin Segmentation Tiers</span>`;
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.textContent = "✕";
    closeBtn.style.cssText = "background:rgba(0,225,255,0.12);border:1px solid #00E1FF;color:#00E1FF;border-radius:4px;padding:2px 7px;cursor:pointer;font:bold 11px monospace;";
    closeBtn.onclick = dismissTierInfo;
    head.appendChild(closeBtn);

    const statusLine = document.createElement("div");
    statusLine.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:10px;color:#94A3B8;background:#070B12;border:1px solid #1E293B;border-radius:4px;padding:6px 8px;";
    statusLine.innerHTML = `<span>Detected Runtime Tier: <strong style="color:${AW_EMERALD};">Scanning installed models...</strong></span>`;

    const body = document.createElement("div");
    body.style.cssText = "display:flex;flex-direction:column;gap:8px;font-size:11px;line-height:1.45;";

    const tierCards = {};
    let currentData = null;
    let isSwitching = false;

    for (const def of SEG_TIER_CARD_DEFS) {
        const ui = _buildSegTierCard(def);
        tierCards[def.key] = ui;
        body.appendChild(ui.tierBox);
    }

    const fallbackNote = document.createElement("div");
    fallbackNote.style.cssText = "font-size:10px;color:#94A3B8;";
    fallbackNote.innerHTML = `<strong>Soft Radial Fallback:</strong> Whenever overlapping characters merge into one silhouette or Pass 0 hasn't materialized a subject yet, a smooth Z-ordered elliptical mask centered on <code>(x, y)</code> blends automatically with zero hard box seams.`;
    body.appendChild(fallbackNote);

    const renderTierState = (data, errorMsg = null) => {
        if (!statusLine.isConnected) return;
        currentData = data;
        const tiers = data?.tiers || {
            sam3: { available: Boolean(data?.has_sam3), model: null, path: null, runtime_ok: Boolean(data?.has_sam3) },
            sam2: { available: Boolean(data?.has_sam2), model: null, path: null, runtime_ok: Boolean(data?.has_sam2) },
            yolo: { available: Boolean(data?.has_yolo), model: null, path: null, runtime_ok: Boolean(data?.has_yolo) },
        };
        const activeTier = data?.active_tier || "radial_fallback";
        _renderSegTierStatusLine(statusLine, data, isSwitching, () => selectTier("auto"), errorMsg);
        for (const def of SEG_TIER_CARD_DEFS) {
            const meta = tiers[def.key] || { available: false, model: null, path: null, runtime_ok: false };
            _applySegTierCardVisual(tierCards[def.key], meta, activeTier === def.key, isSwitching);
        }
    };

    const selectTier = async (tierKey) => {
        if (isSwitching) return;
        const prevData = currentData;
        if (tierKey !== "auto") {
            const meta = currentData?.tiers?.[tierKey];
            if (!meta?.available) return;
            if (currentData?.active_tier === tierKey && currentData?.override_used) return;
        }
        isSwitching = true;
        if (currentData && tierKey !== "auto") {
            renderTierState({
                ...currentData,
                active_tier: tierKey,
                active_model: currentData.tiers?.[tierKey]?.model || currentData.active_model,
                override_used: true,
                override_tier: tierKey,
            });
        } else if (currentData) {
            renderTierState(currentData);
        }
        try {
            const resp = await fetch("/ssg/models/seg_tier", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ tier: tierKey }),
            });
            const updated = await resp.json().catch(() => null);
            isSwitching = false;
            if (!resp.ok || !updated || updated.status !== "success") {
                renderTierState(prevData, updated?.error || "Tier switch failed");
                return;
            }
            renderTierState(updated);
        } catch (_err) {
            isSwitching = false;
            renderTierState(prevData, "Network error switching tier");
        }
    };

    for (const def of SEG_TIER_CARD_DEFS) {
        const ui = tierCards[def.key];
        ui.activeBtn.onclick = (e) => {
            e.stopPropagation();
            selectTier(def.key);
        };
        ui.tierBox.onclick = () => {
            const meta = currentData?.tiers?.[def.key];
            if (meta?.available && currentData?.active_tier !== def.key) {
                selectTier(def.key);
            }
        };
    }

    card.append(head, statusLine, body);
    backdrop.appendChild(card);
    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) dismissTierInfo();
    });
    (anchorParent?.ownerDocument?.body || document.body).appendChild(backdrop);

    fetch("/ssg/models/seg_tier").then(r => r.ok ? r.json() : null).then(data => {
        if (!data || !statusLine.isConnected) return;
        renderTierState(data);
    }).catch(() => {});
}

function _applySegTierCardVisual(ui, meta, isActive, isSwitching) {
    const isAvail = Boolean(meta?.available);
    if (isAvail) {
        ui.availBadge.textContent = "● Available";
        ui.availBadge.style.borderColor = ui.def.key === "sam3" ? "rgba(0,225,255,0.6)" : "rgba(74,222,128,0.55)";
        ui.availBadge.style.color = ui.def.key === "sam3" ? "#00E1FF" : "#4ADE80";
        ui.availBadge.style.background = ui.def.key === "sam3" ? "rgba(0,225,255,0.12)" : "rgba(34,197,94,0.12)";
    } else if (meta?.model && !meta?.runtime_ok) {
        ui.availBadge.textContent = "○ Runtime Missing";
        ui.availBadge.style.borderColor = "rgba(245,158,11,0.5)";
        ui.availBadge.style.color = "#FBBF24";
        ui.availBadge.style.background = "rgba(245,158,11,0.12)";
    } else {
        ui.availBadge.textContent = "○ Unavailable";
        ui.availBadge.style.borderColor = "rgba(248,113,113,0.4)";
        ui.availBadge.style.color = "#94A3B8";
        ui.availBadge.style.background = "rgba(127,29,29,0.22)";
    }

    if (meta?.model) {
        ui.modelLine.style.display = "block";
        ui.modelLine.innerHTML = "";
        const code = document.createElement("code");
        code.style.cssText = isAvail
            ? "color:#00E1FF;background:rgba(0,225,255,0.08);padding:1px 4px;border-radius:3px;"
            : "color:#FBBF24;background:rgba(245,158,11,0.08);padding:1px 4px;border-radius:3px;";
        code.textContent = meta.model;
        ui.modelLine.append(document.createTextNode("Detected: "), code);
    } else {
        ui.modelLine.style.display = "none";
    }

    if (isActive) {
        ui.activeBtn.disabled = isSwitching;
        ui.activeBtn.textContent = "✓ Active";
        ui.activeBtn.style.cssText = "font:bold 9px monospace;padding:2px 7px;border-radius:4px;border:1px solid #00E1FF;background:rgba(0,225,255,0.2);color:#00E1FF;cursor:default;opacity:1;display:inline-flex;align-items:center;gap:4px;";
        ui.tierBox.style.border = "1.5px solid #00E1FF";
        ui.tierBox.style.boxShadow = "0 0 12px rgba(0,225,255,0.2)";
        ui.tierBox.style.opacity = "1";
        ui.tierBox.style.cursor = "default";
    } else if (isAvail) {
        ui.activeBtn.disabled = isSwitching;
        ui.activeBtn.textContent = "☐ Select";
        ui.activeBtn.style.cssText = `font:bold 9px monospace;padding:2px 7px;border-radius:4px;border:1px solid rgba(148,163,184,0.5);background:rgba(15,23,42,0.9);color:#E2E8F0;cursor:${isSwitching ? "wait" : "pointer"};opacity:${isSwitching ? "0.6" : "1"};display:inline-flex;align-items:center;gap:4px;`;
        ui.tierBox.style.border = "1px solid rgba(148,163,184,0.35)";
        ui.tierBox.style.boxShadow = "none";
        ui.tierBox.style.opacity = "1";
        ui.tierBox.style.cursor = isSwitching ? "wait" : "pointer";
    } else {
        ui.activeBtn.disabled = true;
        ui.activeBtn.textContent = "☐ Unavailable";
        ui.activeBtn.style.cssText = "font:bold 9px monospace;padding:2px 7px;border-radius:4px;border:1px solid #1E293B;background:rgba(15,23,42,0.55);color:#475569;cursor:not-allowed;opacity:0.5;display:inline-flex;align-items:center;gap:4px;";
        ui.tierBox.style.border = "1px solid rgba(71,85,105,0.3)";
        ui.tierBox.style.boxShadow = "none";
        ui.tierBox.style.opacity = "0.68";
        ui.tierBox.style.cursor = "default";
    }
}

function _renderSegTierStatusLine(statusLine, data, isSwitching, onResetAuto, errorMsg = null) {
    const activeTier = data?.active_tier || "radial_fallback";
    const tierLabel = SEG_TIER_LABEL_MAP[activeTier] || activeTier;
    const activeModel = data?.active_model || "auto";
    const isPinned = Boolean(data?.override_used);

    statusLine.innerHTML = "";
    const statusText = document.createElement("span");
    statusText.append(document.createTextNode("Detected Runtime Tier: "));
    const tierStrong = document.createElement("strong");
    tierStrong.style.color = "#00E1FF";
    tierStrong.textContent = tierLabel;
    const modelSpan = document.createElement("span");
    modelSpan.style.color = "#94A3B8";
    modelSpan.textContent = ` (${activeModel})`;
    statusText.append(tierStrong, modelSpan);

    if (isPinned) {
        const pinSpan = document.createElement("span");
        pinSpan.style.cssText = "color:#FBBF24;font-weight:bold;";
        pinSpan.textContent = " [Pinned]";
        statusText.append(pinSpan);
    }
    if (errorMsg) {
        const errSpan = document.createElement("span");
        errSpan.style.color = "#F87171";
        errSpan.textContent = ` — ${errorMsg}`;
        statusText.append(errSpan);
    }
    statusLine.appendChild(statusText);

    if (isPinned) {
        const resetBtn = document.createElement("button");
        resetBtn.type = "button";
        resetBtn.textContent = "Reset Auto";
        resetBtn.title = "Clear manual tier override and automatically use highest installed tier";
        resetBtn.disabled = isSwitching;
        resetBtn.style.cssText = "font:bold 9px monospace;padding:2px 6px;border-radius:4px;border:1px solid rgba(251,191,36,0.55);background:rgba(251,191,36,0.12);color:#FBBF24;cursor:pointer;";
        resetBtn.onclick = (e) => {
            e.stopPropagation();
            onResetAuto();
        };
        statusLine.appendChild(resetBtn);
    }
}

export function updateRegionPillBar(node) {
    const group = node?._regionPillGroupEl;
    if (!group || !node?.regionalEngine) return;
    const activeIdx = node.regionalEngine.activeBoxIndex;
    const pills = group.querySelectorAll("button[data-box-id]");
    for (const pill of pills) {
        const i = Number(pill.dataset.boxId);
        if (!Number.isFinite(i)) continue;
        const col = node.regionalEngine.palette?.[i] || "#FFFFFF";
        const isActive = (activeIdx === i);
        pill.style.background = isActive ? `${col}33` : "rgba(0,0,0,0.4)";
        pill.style.boxShadow = isActive ? `0 0 6px ${col}` : "none";
    }
}

export function buildCenterStudio(node, centerBay) {
    centerBay.innerHTML = "";
    const isArmed = Boolean(node.generatorEngine?.isArmed);
    const isGlobalLoraLock = isArmed && Boolean(typeof node.hasGlobalCharLoraOnly === "function" && node.hasGlobalCharLoraOnly());
    const isManualGlobalDnaLock = isArmed && !isGlobalLoraLock && Boolean(typeof node.hasManualGlobalDnaLock === "function" && node.hasManualGlobalDnaLock());
    const isGlobalCharLock = isGlobalLoraLock || isManualGlobalDnaLock;
    if (isGlobalCharLock) {
        node.castSize = "1";
        if (node.generatorEngine) node.generatorEngine.castSize = "1";
        if (node.regionalEngine?.boxes && node.regionalEngine.boxes.size > 0) {
            node.regionalEngine.boxes.clear();
            node.regionalEngine.activeBoxIndex = 0;
            node.chipEngine?.clearAllRegionalSelections?.();
        }
    }
    const studioTop = document.createElement("div");
    studioTop.className = "ssg-studio-top-bay";
    studioTop.style.cssText = "display: flex; flex-direction: column; flex: 0 0 60%; height: 60%; min-height: 0; max-height: 60%; border-bottom: 1px solid #1E293B; padding: 8px; box-sizing: border-box; overflow: hidden;";

    const controlStrip = document.createElement("div");
    controlStrip.style.cssText = "display: flex; gap: 6px; align-items: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; margin-bottom: 6px; justify-content: space-between; flex-shrink: 0;";

    const leftGroup = document.createElement("div");
    leftGroup.style.cssText = "display: flex; gap: 4px; align-items: center;";
    node._regionPillGroupEl = leftGroup;

    for (let i = 0; i <= node.regionalEngine.maxBoxes; i++) {
        if (i !== 0 && !node.regionalEngine.boxes.has(i)) continue;

        const pill = document.createElement("button");
        pill.dataset.boxId = String(i);
        pill.textContent = i === 0 ? "Global" : (REGION_LABELS[i] || String(i));
        pill.title = i === 0 ? "Switch to Global Base (Box 0)" : `Switch to Region ${REGION_LABELS[i] || String(i)}`;
        const col = node.regionalEngine.palette[i];
        const isActive = (node.regionalEngine.activeBoxIndex === i);

        pill.style.cssText = `font-size: 10px; font-weight: bold; padding: 2px 8px; border-radius: 3px; border: 1px solid ${col}; background: ${isActive ? `${col}33` : "rgba(0,0,0,0.4)"}; color: ${col}; cursor: pointer; box-shadow: ${isActive ? `0 0 6px ${col}` : "none"};`;

        pill.onclick = () => {
            node.regionalEngine.setActiveBox(i);
            node.chipEngine.setActiveTargetBox(i);
            node.buildCenterStudio(centerBay);
            if (node._leftRailEl) node.chipEngine.refreshVisibleBadges(node._leftRailEl);
            node.updateTokenHealthMeter(); // <--- ADD THIS LINE
        };

        leftGroup.appendChild(pill);
    }

    const ceilingWrap = document.createElement("div");
    ceilingWrap.style.cssText = "display: flex; align-items: center; gap: 6px; background: rgba(0,0,0,0.4); border: 1px solid #1E293B; border-radius: 3px; padding: 2px 6px;";

    const ceilingLabel = document.createElement("span");
    ceilingLabel.textContent = "Cast Size:";
    ceilingLabel.style.cssText = "font-size: 10px; color: #94A3B8; font-weight: bold;";

    const ceilingSelect = document.createElement("select");
    ceilingSelect.title = isGlobalLoraLock
        ? "Locked to Solo (1G) while a Character LoRA is in the Global Stack"
        : (isManualGlobalDnaLock
            ? "Locked to Solo (1G) while a Build-a-Bae DNA character is selected on Global Box 0"
            : "Cast Size: RND (1-4) rolls 1-4 when ARMED, or lock to Solo (1G) / Duo (2R)–Hexa (6R)");
    ceilingSelect.style.cssText = "background: #111827; border: 1px solid #4B5563; color: #E2E8F0; font-size: 11px; font-family: monospace; outline: none; border-radius: 2px; cursor: pointer;";
    const castSizeValues = CAST_SIZE_ITEMS.map(item => item.value);
    for (const item of CAST_SIZE_ITEMS) {
        const opt = document.createElement("option");
        opt.value = item.value;
        opt.textContent = item.label;
        if (isGlobalCharLock && item.value !== "1") {
            opt.disabled = true;
        }
        ceilingSelect.appendChild(opt);
    }

    const rawCast = String(node.castSize || "AUTO").toUpperCase();
    const currentCastSize = isGlobalCharLock
        ? "1"
        : (castSizeValues.includes(rawCast) ? rawCast : "AUTO");
    ceilingSelect.value = currentCastSize;
    node._castSizeSelectEl = ceilingSelect;
    ceilingSelect.onchange = (e) => {
        const loraLockedNow = Boolean(node.generatorEngine?.isArmed && typeof node.hasGlobalCharLoraOnly === "function" && node.hasGlobalCharLoraOnly());
        const dnaLockedNow = Boolean(node.generatorEngine?.isArmed && typeof node.hasManualGlobalDnaLock === "function" && node.hasManualGlobalDnaLock());
        const lockedNow = loraLockedNow || dnaLockedNow;
        const val = lockedNow ? "1" : String(e.target.value || "AUTO").toUpperCase();
        node.castSize = val;
        if (!lockedNow) {
            node._manualCastSizeLock = (val !== "AUTO");
        }
        if (typeof node.clearLiveExecutedCache === "function") {
            node.clearLiveExecutedCache();
        }
        if (node.generatorEngine) {
            node.generatorEngine.castSize = val;
        }
        if (loraLockedNow || (!dnaLockedNow && val !== "1")) {
            if (node.regionalEngine) {
                node.regionalEngine.globalActor = "none";
                node.regionalEngine.globalDnaPayload = null;
                node.regionalEngine.isAutoGlobalActor = false;
            }
            if (node.properties) {
                node.properties.global_actor = "none";
            }
        }
        if (val === "AUTO") {
            if (!node.generatorEngine?.isArmed && typeof node.syncAutoCastSizeIdle === "function") {
                node.syncAutoCastSizeIdle();
            }
        } else if (val === "1") {
            node.regionalEngine.clearAllBoxes();
        } else {
            node.regionalEngine.spawnFromCast(Number(val));
        }
        node.buildCenterStudio(centerBay);
        node.onEngineStateSync();
    };

    ceilingWrap.appendChild(ceilingLabel);
    ceilingWrap.appendChild(ceilingSelect);

    const segInfoBtn = document.createElement("button");
    segInfoBtn.type = "button";
    segInfoBtn.textContent = "ℹ Seg Tiers";
    segInfoBtn.title = "View runtime silhouette segmentation tiers (YOLOv11x-seg default, optional SAM 3 / SAM 2.1 upgrades)";
    segInfoBtn.style.cssText = "font-size: 10px; font-family: monospace; font-weight: bold; padding: 2px 7px; border-radius: 3px; border: 1px solid #00E1FF; background: rgba(0, 225, 255, 0.12); color: #00E1FF; cursor: pointer;";
    segInfoBtn.onclick = (e) => {
        e.stopPropagation();
        openSegmentationTierInfoModal(centerBay);
    };

    const resetBtn = document.createElement("button");
    resetBtn.textContent = "Clear Stage";
    resetBtn.title = "Purge all regional pins and reset to a single Global Canvas";
    resetBtn.style.cssText = "font-size: 10px; padding: 2px 6px; border-radius: 3px; border: 1px solid #EF4444; background: rgba(239,68,68,0.15); color: #EF4444; cursor: pointer; margin-left: 4px;";
    resetBtn.onclick = () => {
        node.regionalEngine.clearAllBoxes();
        node.buildCenterStudio(centerBay);
        if (node._leftRailEl) node.chipEngine.refreshVisibleBadges(node._leftRailEl);
        node.updateTokenHealthMeter();
    };


    const rightGroup = document.createElement("div");
    rightGroup.style.cssText = "display: flex; gap: 4px; align-items: center;";
    rightGroup.appendChild(segInfoBtn);
    rightGroup.appendChild(ceilingWrap);
    rightGroup.appendChild(resetBtn);

    controlStrip.appendChild(leftGroup);
    controlStrip.appendChild(rightGroup);
    studioTop.appendChild(controlStrip);

    const viewportWrap = document.createElement("div");
    viewportWrap.className = "ssg-regional-viewport-wrap";
    viewportWrap.style.cssText = "position: relative; flex: 1; width: 100%; min-height: 0; display: flex; align-items: center; justify-content: center; overflow: hidden;";
    studioTop.appendChild(viewportWrap);

    centerBay.appendChild(studioTop);

    const previewDock = document.createElement("div");
    previewDock.className = "ssg-studio-preview-dock";
    previewDock.style.cssText = "display: flex; flex-direction: column; flex: 0 0 40%; height: 40%; min-height: 0; max-height: 40%; overflow: hidden; gap: 6px; padding: 6px 10px 8px 10px; box-sizing: border-box; background: #0B0E14;";

    const dockControlsHost = document.createElement("div");
    dockControlsHost.className = "ssg-studio-dock-controls";
    dockControlsHost.style.cssText = "display: flex; flex-direction: column; gap: 4px; flex-shrink: 0; width: 100%;";
    previewDock.appendChild(dockControlsHost);

    if (isGlobalLoraLock) {
        const amberBanner = document.createElement("div");
        amberBanner.className = "ssg-global-lora-solo-banner";
        amberBanner.style.cssText = "width: 100%; box-sizing: border-box; padding: 4px 8px; border-radius: 3px; border: 1px solid #F59E0B; background: rgba(245, 158, 11, 0.14); color: #FBBF24; font-size: 10px; font-family: monospace; line-height: 1.35; flex-shrink: 0;";
        amberBanner.textContent = "⚠ Character LoRA in Global Stack — locked to Solo (1G). Move Character LoRAs to Regional Stack in SSG LoRA Toolbox for multi-character rolls.";
        previewDock.appendChild(amberBanner);
    } else if (isManualGlobalDnaLock) {
        const dnaBanner = document.createElement("div");
        dnaBanner.className = "ssg-global-dna-solo-banner";
        dnaBanner.style.cssText = "width: 100%; box-sizing: border-box; padding: 4px 8px; border-radius: 3px; border: 1px solid #00E1FF; background: rgba(0, 225, 255, 0.12); color: #00E1FF; font-size: 10px; font-family: monospace; line-height: 1.35; flex-shrink: 0;";
        const lockedLabel = String(node.regionalEngine?.globalDnaPayload?.name || String(node.regionalEngine?.globalActor || "").replace(/^dna:/, "") || "DNA Character");
        dnaBanner.textContent = `🧬 Global DNA locked to Solo (1G): ${lockedLabel}. Set Global Actor to "None (Prompt Only)" to unlock multi-character rolls.`;
        previewDock.appendChild(dnaBanner);
    }

    const previewScroll = document.createElement("div");
    previewScroll.className = "ssg-studio-preview-scroll";
    previewScroll.style.cssText = "flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; box-sizing: border-box;";
    previewDock.appendChild(previewScroll);

    centerBay.appendChild(previewDock);
    node.regionalEngine.mount(viewportWrap, dockControlsHost);

    node._previewDeckContainer = previewScroll;
    node.renderPreviewDeck();
    if (typeof node.updateTokenHealthMeter === "function") {
        node.updateTokenHealthMeter();
    }
}

export function renderPreviewDeck(node) {
    const container = node._previewDeckContainer;
    if (!container) return;
    container.innerHTML = "";

    const isSingle = (node.resolveEffectiveCondMode() === "Single");
    const globalCard = document.createElement("div");
    globalCard.style.cssText = "background: rgba(16, 20, 25, 0.85); border: 1px solid #FFFFFF; border-radius: 4px; padding: 8px; display: flex; flex-direction: column; gap: 4px;";

    const globalHead = document.createElement("div");
    globalHead.style.cssText = "font-size: 10px; font-weight: bold; color: #FFFFFF; font-family: monospace; display: flex; justify-content: space-between;";
    const hasLiveGlobal = Boolean(node._liveExecutedPositive);
    const liveGlobalBadge = hasLiveGlobal
        ? ` <span style="color:${AW_EMERALD}; font-size:9px; border:1px solid ${AW_EMERALD}; border-radius:3px; padding:0 4px; margin-left:4px;">ROLLED</span>`
        : "";
    const has2dInPhoto = Array.from(node.regionalEngine.boxes.values()).some(b => String(b?.slot_style || "") === "2d_anime");
    const mode2dBadge = has2dInPhoto
        ? ` <span style="color:#00E1FF; font-size:9px; border:1px solid #00E1FF; background:rgba(0,225,255,0.14); border-radius:3px; padding:0 5px; margin-left:4px;">2D-IN-PHOTO · PASS 1: PHOTOREAL</span>`
        : "";
    globalHead.innerHTML = `<span>[GLOBAL BASE]${liveGlobalBadge}${mode2dBadge}</span> <span style="color:#94A3B8;">Aspect: ${node.regionalEngine.aspectRatio}</span>`;
    globalCard.appendChild(globalHead);

    const activePosText = node._liveExecutedPositive || node.compilePositivePrompt() || "(No active conditioning selected)";
    const posRow = document.createElement("div");
    posRow.style.cssText = "color:#F1F5F9; font-family:monospace; font-size:11px; word-break:break-all; line-height: 1.4;";
    posRow.innerHTML = `<span style="color:${AW_BLUE}; font-weight:bold;">POS:</span> `;
    posRow.appendChild(document.createTextNode(String(activePosText)));
    globalCard.appendChild(posRow);

    if (!isSingle) {
        const activeNegText = node._liveExecutedNegative || node.compileNegativePrompt() || "(No active negative conditioning)";
        const negRow = document.createElement("div");
        negRow.style.cssText = "color:#F1F5F9; font-family:monospace; font-size:11px; word-break:break-all; line-height: 1.4;";
        negRow.innerHTML = `<span style="color:#FFB300; font-weight:bold;">NEG:</span> `;
        negRow.appendChild(document.createTextNode(String(activeNegText)));
        globalCard.appendChild(negRow);
    }
    container.appendChild(globalCard);

    for (const [boxId, box] of node.regionalEngine.boxes.entries()) {
        if (boxId > node.regionalEngine.maxBoxes) continue;
        const col = node.regionalEngine.palette[boxId] || "#FFFFFF";
        const letter = REGION_LABELS[boxId] || String(boxId);
        const regCard = document.createElement("div");
        regCard.style.cssText = `background: rgba(16, 20, 25, 0.85); border: 1px solid ${col}; border-radius: 4px; padding: 8px; display: flex; flex-direction: column; gap: 4px;`;

        const regHead = document.createElement("div");
        regHead.style.cssText = `font-size: 10px; font-weight: bold; color: ${col}; font-family: monospace; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px;`;

        const depthVal = String(box.depth || "FG").toUpperCase();
        const facingVal = box.position || "AUTO";
        const [cx, cy] = migrateBoxToAnchorXY(box);
        const depthCol = depthVal === "FG" ? "#00E1FF" : (depthVal === "MG" ? "#FBBF24" : "#94A3B8");
        const facingCol = facingVal === "AUTO" ? "#94A3B8" : "#38BDF8";

        let actorText = "";
        if (box.actor && box.actor !== "none") {
            if (box.actor === "stunt_male") actorText = " | 🧍‍♂️ Stunt";
            else if (box.actor === "stunt_female") actorText = " | 🧍‍♀️ Stunt";
            else if (box.actor === "auto") actorText = " | 🎲 Auto";
            else if (box.actor === "female") actorText = " | 👩 Female";
            else if (box.actor === "male") actorText = " | 👨 Male";
            else actorText = ` | 🧬 ${escapeHtml(String(box.actor).replace("dna:", ""))}`;
        }

        const liveRegText =
            node._liveExecutedRegionalPrompts?.[boxId] ||
            node._liveExecutedRegionalPrompts?.[String(boxId)] ||
            box.compiled_prompt ||
            "";
        const liveRegBadge = liveRegText
            ? ` <span style="color:${AW_EMERALD}; font-size:9px; border:1px solid ${AW_EMERALD}; border-radius:3px; padding:0 4px; margin-left:4px;">ROLLED</span>`
            : "";

        const depthBadge = `<span class="ssg-preview-depth-badge" style="color:${depthCol}; background:rgba(0,0,0,0.45); border:1px solid ${depthCol}; border-radius:3px; padding:0 5px; font-size:9px;">DEPTH: ${depthVal}</span>`;
        const facingBadge = `<span class="ssg-preview-facing-badge" style="color:${facingCol}; background:rgba(0,0,0,0.45); border:1px solid ${facingCol}; border-radius:3px; padding:0 5px; font-size:9px;">FACING: ${facingVal}</span>`;
        const is2dSlotCard = String(box.slot_style || "") === "2d_anime";
        const styleBadge = is2dSlotCard
            ? `<span class="ssg-preview-style-badge" style="color:#00E1FF; background:rgba(0,225,255,0.16); border:1px solid #00E1FF; border-radius:3px; padding:0 5px; font-size:9px;">STYLE: 2D / ANIME</span>`
            : "";
        const pinCoordsTag = `<span style="color:#64748B; font-size:9px;">(${Math.round(cx * 100)}%,${Math.round(cy * 100)}%)</span>`;

        regHead.innerHTML = `<span style="display:flex;align-items:center;gap:4px;">[REGION ${letter}]${liveRegBadge} ${pinCoordsTag}</span> <span style="display:flex;align-items:center;gap:5px;color:#94A3B8;">${depthBadge}${facingBadge}${styleBadge}${actorText}</span>`;
        regCard.appendChild(regHead);

        const regPrompt = liveRegText || node.compileBoxRegionalPrompt(boxId) || box.prompt || "(No prompt or chips assigned to this region)";
        const regRow = document.createElement("div");
        regRow.style.cssText = "color:#F1F5F9; font-family:monospace; font-size:11px; word-break:break-all; line-height: 1.4;";
        regRow.innerHTML = `<span style="color:${col}; font-weight:bold;">REG POS:</span> `;
        regRow.appendChild(document.createTextNode(String(regPrompt)));
        regCard.appendChild(regRow);

        container.appendChild(regCard);
    }
}

export function buildStudioWorkspace(node, chassis) {
    const stage = chassis.mainStage;
    stage.innerHTML = "";
    stage.style.cssText = "display: grid; grid-template-columns: 300px 1fr 260px; height: 100%; min-height: 0; min-width: 0; overflow: hidden; background: #07090C;";

    const leftRail = document.createElement("div");
    leftRail.className = "ssg-studio-left-rail";
    leftRail.style.cssText = "border-right: 1px solid #1E293B; overflow-y: auto; height: 100%; min-height: 0; flex: 1; display: flex; flex-direction: column; gap: 6px; padding: 10px; box-sizing: border-box; background: #090C10;";

    const centerBay = document.createElement("div");
    centerBay.className = "ssg-studio-center-bay";
    centerBay.style.cssText = "display: flex; flex-direction: column; height: 100%; min-height: 0; overflow: hidden; background: #0D1117;";

    const rightRail = document.createElement("div");
    rightRail.className = "ssg-studio-right-rail";
    rightRail.style.cssText = "border-left: 1px solid #1E293B; overflow-y: auto; height: 100%; min-height: 0; display: flex; flex-direction: column; gap: 8px; padding: 8px; box-sizing: border-box; background: #090C10;";

    stage.appendChild(leftRail);
    stage.appendChild(centerBay);
    stage.appendChild(rightRail);

    node._leftRailEl = leftRail;
    node._centerBayEl = centerBay;
    node._rightRailEl = rightRail;

    node.renderAccordionNavTree();
    node.buildCenterStudio(centerBay);
    node.buildSettingsDeck(rightRail);
    node.applyArmedDimmingRules();
}

export function openStudioModal(node) {
    const missingCompanions = getMissingStudioCompanions(node);
    if (missingCompanions.length > 0) {
        if (typeof node?._syncLipSettingsGate === "function") {
            node._syncLipSettingsGate(true);
        }
        console.warn(`[SSG Lip Service] Studio modal blocked — missing/inactive required module(s): ${missingCompanions.join(", ")}`);
        return;
    }
    const posW = node.widgets?.find(w => w.name === "positive_prompt");
    const negW = node.widgets?.find(w => w.name === "negative_prompt");
    if (node.regionalEngine) {
        if (posW && posW.value !== undefined) {
            node.regionalEngine.globalPrompt = posW.value;
        }
        if (negW && negW.value !== undefined) {
            node.regionalEngine.globalNegative = negW.value;
        }
    }

    const busSeqNow = Number(node._busTelemetrySeq || 0);
    const busNewer = busSeqNow > Number(node._lastModalBusSyncSeq || 0);
    const localEditedSinceQueue = Number(node._localEditEpoch || 0) > Number(node._lastQueuedEditEpoch || 0);
    const preserveLive = Boolean(node.generatorEngine?.isArmed && !busNewer && !localEditedSinceQueue);
    const savedLivePos = preserveLive ? node._liveExecutedPositive : null;
    const savedLiveNeg = preserveLive ? node._liveExecutedNegative : null;
    const savedLiveReg = preserveLive ? node._liveExecutedRegionalPrompts : null;

    if (!preserveLive && typeof node.clearLiveExecutedCache === "function") {
        node.clearLiveExecutedCache();
    }

    node.sniffUpstreamHighway();
    node.syncLoraTriggersFromBus({ skipBackup: true });
    node._lastModalBusSyncSeq = Number(node._busTelemetrySeq || 0);

    if (preserveLive) {
        if (savedLivePos !== null && savedLivePos !== undefined) node._liveExecutedPositive = savedLivePos;
        if (savedLiveNeg !== null && savedLiveNeg !== undefined) node._liveExecutedNegative = savedLiveNeg;
        if (savedLiveReg !== null && savedLiveReg !== undefined) node._liveExecutedRegionalPrompts = savedLiveReg;
    } else if (typeof node.clearLiveExecutedCache === "function") {
        node.clearLiveExecutedCache();
    }

    const existingModal = document.querySelector(`.ssg-deck-backdrop[data-node-id="${node.id}"]`);
    if (existingModal) existingModal.remove();

    const chassis = createStandardChassis({
        moduleName: "SSG Lip Service",
        manualId: "lip_service",
        manualTitle: "Lip Service",
        busLane: node.lane,
        modelFamily: node.upstreamFamily || "SDXL",
        showNav: false,
        hostNode: node,
        onClose: () => {
            node._cleanupModalEvents();
            if (node._combinedTokenMeter && typeof node._combinedTokenMeter.destroy === "function") {
                node._combinedTokenMeter.destroy();
                node._combinedTokenMeter = null;
            }
            if (node._tokenMeter && typeof node._tokenMeter.destroy === "function") {
                node._tokenMeter.destroy();
                node._tokenMeter = null;
            }
            node._activeChassisModal = null;
            node._bankCockpit = null;
            node._regionPillGroupEl = null;
            node.onEngineStateSync();
        },
        onReset: () => node.resetToFactoryDefaults(),
        onMatrixReset: async () => {
            await ensureModelMatrixLoaded();
            if (typeof node.clearLiveExecutedCache === "function") {
                node.clearLiveExecutedCache();
            }
            node.sniffUpstreamHighway?.();
            node.syncLoraTriggersFromBus?.({ skipBackup: true });
            node.onEngineStateSync?.();
            chassis.syncTelemetry?.();
        },
        matrixResetDescription: "This will reload Central Model Matrix specs, clear Lip Service's cached live-executed prompt readout, and re-sync upstream highway dialect & LoRA trigger telemetry without wiping your prompt banks or regional layout.\n\nYour standard factory reset (↺ RESET) remains separate on the right side of the header."
    });

    node._activeChassisModal = chassis;
    chassis.backdrop.dataset.nodeId = node.id;
    applyLiteGraphGuard(chassis.win);
    applyLiteGraphGuard(chassis.backdrop);

    const snifferW = Math.min(1600, Math.floor(window.innerWidth * 0.94));
    const snifferH = Math.min(940, Math.floor(window.innerHeight * 0.90));
    chassis.win.style.width = `${snifferW}px`;
    chassis.win.style.height = `${snifferH}px`;
    chassis.win.style.maxWidth = `${snifferW}px`;
    chassis.win.style.maxHeight = `${snifferH}px`;
    chassis.win.style.display = "flex";
    chassis.win.style.flexDirection = "column";

    const onKeyDown = (e) => {
        if (e.key === "Escape") {
            if (hasActiveChildOverlay()) return;
            e.preventDefault();
            e.stopPropagation();
            chassis.close();
        }
    };
    window.addEventListener("keydown", onKeyDown, true);
    node._cleanupModalEvents = () => {
        window.removeEventListener("keydown", onKeyDown, true);
    };

    const handleModalClose = (e) => {
        if (e) {
            e.preventDefault();
            e.stopPropagation();
        }
        if (node.regionalEngine && typeof node.regionalEngine.cleanup === "function") {
            node.regionalEngine.cleanup();
        }
        chassis.close();
    };

    chassis.closeBtn.addEventListener("pointerdown", handleModalClose);
    chassis.closeBtn.addEventListener("click", handleModalClose);
    chassis.backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === chassis.backdrop) handleModalClose(e);
    });
    chassis.backdrop.addEventListener("click", (e) => {
        if (e.target === chassis.backdrop) handleModalClose(e);
    });

    const bankCockpit = createStackBankCockpit({
        moduleType: "lip_service",
        hostNode: node,
        state: {
            get active_slot() { return node.activeSlot; },
            set active_slot(v) { node.activeSlot = v; },
            get slots() { return node.bankSlots; },
            set slots(v) { node.bankSlots = v; },
            target_model: node.upstreamFamily || "SDXL"
        },
        onSlotSwitch: (targetSlot) => {
            node.switchSlot(targetSlot);
            node.refreshStudioModal(chassis);
        },
        onStateChange: () => {
            node.onEngineStateSync();
        },
        checkSlotHasData: (slot) => Boolean(slot?.timestamp)
    });
    node._bankCockpit = bankCockpit;
    chassis.centerBay.appendChild(bankCockpit.element);
    node.buildStudioWorkspace(chassis);
}
