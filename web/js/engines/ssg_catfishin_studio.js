// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_catfishin_studio.js
// Status: Catfishin' Modal Styles, Detailer LoRA Stack Card, Split Tab Renderers & Salon Studio Modal
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import {
    AW_BLUE,
    AW_EMERALD,
    createStandardChassis,
    createStackBankCockpit,
    normalizeArchitectureKey,
    isDitArchitecture,
    sniffUpstreamModel,
    isNodeHardBypassed,
    clearHardBypassState
} from "../ssg_module_ui.js";
import { getTaxonomySpec, SSGBusEngine, getSocketNodeForChannel, isEventForNodeCanvas, resetSeedWidgets } from "../ssg_bus.js";
import { SSGChipEngine } from "./ssg_chip_engine.js";
import {
    ensureExpressionMatrixLoaded,
    resolveNodeBusLane,
    isCatfishinStandalone,
    getActiveDetailerLoraStack,
    syncDetailerTriggerToggleToToolbox,
    resolveAutoDetectorTarget,
    compileCatfishinPrompts,
    compilePromptsAndCommit
} from "./ssg_catfishin_compiler.js";

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}
import {
    CATFISHIN_FACTORY_DEFAULTS,
    CATFISHIN_BEST_PACK_WINNERS,
    getCatfishinPassEnabled,
    setCatfishinPassEnabled,
    getEmptyBankPayload,
    getNormalizedState,
    resolveCatfishinMicroExpMode,
    captureCurrentToActiveSlot,
    applySlotToState,
    setCatfishinWidgetValue,
    applyCatfishinSavedDefaultsToState,
    saveCatfishinModuleDefaults,
    clearCatfishinModuleDefaults,
    sanitizeCatfishinWidgetValues
} from "./ssg_catfishin_state.js";

const AW_CYAN = "#00E5FF";
const AW_AMBER = "#F59E0B";

export function ensureCatfishinSpecificStyles() {
    const styleId = "ssg-catfishin-specific-styles";
    if (document.getElementById(styleId)) return;
    const style = document.createElement("style");
    style.id = styleId;
    style.textContent = `
        /* ── 2-COLUMN OVERVIEW GRID ── */
        .ssg-overview-2col-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            width: 100%;
            box-sizing: border-box;
        }
        .ssg-overview-card {
            background: #101419;
            border: 1px solid #1e242c;
            border-radius: 6px;
            padding: 12px;
            display: flex;
            flex-direction: column;
            gap: 8px;
            box-sizing: border-box;
        }
        .ssg-overview-card-title {
            font-size: 11px;
            font-weight: 700;
            color: #ffffff;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            display: flex;
            align-items: center;
            gap: 8px;
            border-bottom: 1px solid #1a222d;
            padding-bottom: 6px;
        }
        .ssg-overview-card-body {
            font-size: 11px;
            color: #94a3b8;
            line-height: 1.5;
            display: flex;
            flex-direction: column;
            gap: 6px;
        }

        /* ── LIVE MONITORS ── */
        .ssg-live-monitor-text-card {
            font-family: monospace;
            font-size: 11px;
            color: #94a3b8;
            line-height: 1.4;
            height: 95px;
            overflow-y: auto;
            word-break: break-word;
            white-space: pre-wrap;
            user-select: text;
            background: #090c10;
            border: 1px solid #161f2e;
            border-radius: 4px;
            padding: 8px;
            box-sizing: border-box;
        }

        /* ── APPEND TEXTAREAS ── */
        .ssg-append-textarea-card {
            width: 100%;
            height: 95px;
            background: #090c10;
            border: 1px solid #1e242c;
            border-radius: 4px;
            color: #e2e8f0;
            font-family: monospace;
            font-size: 11px;
            padding: 8px;
            resize: none;
            outline: none;
            box-sizing: border-box;
            line-height: 1.4;
        }
        .ssg-append-textarea-card:focus {
            border-color: ${AW_BLUE};
            box-shadow: 0 0 0 1px ${AW_BLUE};
        }

        /* ── 3-COLUMN SALON LAYOUT ── */
        .ssg-salon-3col-stage {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 12px;
            width: 100%;
            box-sizing: border-box;
        }
        .ssg-salon-column {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        .ssg-salon-station-card {
            background: #101419;
            border: 1px solid #1E293B;
            border-radius: 5px;
            padding: 10px;
            display: flex;
            flex-direction: column;
            gap: 8px;
            box-sizing: border-box;
        }
        .ssg-salon-station-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #1E2530;
            padding-bottom: 4px;
            font-size: 11px;
            font-weight: 700;
            color: #ffffff;
            text-transform: uppercase;
        }
        .ssg-salon-styles-grid {
            display: flex;
            flex-direction: column;
            gap: 3px;
        }
        .ssg-salon-style-chip {
            padding: 4px 8px;
            font-size: 10px;
            border-radius: 3px;
            border: 1px solid #242C37;
            background: #161B22;
            color: #94A3B8;
            cursor: pointer;
            text-align: left;
            transition: all 0.12s ease;
            display: flex;
            justify-content: space-between;
            align-items: center;
            width: 100%;
            box-sizing: border-box;
        }
        .ssg-salon-style-chip.active {
            border-color: ${AW_CYAN};
            background: rgba(0, 229, 255, 0.18);
            color: #ffffff;
            box-shadow: 0 0 4px rgba(0, 229, 255, 0.25);
        }
        /* ── 2-ROW COLOR PALETTES & FINISHES ── */
        .ssg-palette-header {
            font-size: 9px;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 2px;
        }
        .ssg-palette-swatch-grid {
            display: grid;
            grid-template-columns: repeat(8, 1fr);
            gap: 4px;
        }
        .ssg-palette-swatch {
            width: 100%;
            aspect-ratio: 1;
            border-radius: 3px;
            border: 1px solid #334155;
            cursor: pointer;
            box-sizing: border-box;
            transition: transform 0.1s ease, border-color 0.1s ease;
            position: relative;
        }
        .ssg-palette-swatch:hover {
            transform: scale(1.15);
            z-index: 2;
            border-color: #ffffff;
        }
        .ssg-palette-swatch.active {
            border: 2px solid ${AW_CYAN};
            box-shadow: 0 0 5px ${AW_CYAN};
        }
        .ssg-finish-select {
            width: 100%;
            background: #090c10;
            border: 1px solid #1e242c;
            border-radius: 3px;
            color: #94A3B8;
            font-size: 10px;
            padding: 4px;
            outline: none;
            margin-top: 2px;
        }
        .ssg-finish-select:focus {
            border-color: ${AW_CYAN};
        }
        .ssg-micro-exp-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            background: #101419;
            border: 1px solid #1E293B;
            border-radius: 5px;
            padding: 8px 12px;
            margin-bottom: 10px;
            box-sizing: border-box;
        }
        .ssg-micro-exp-header-info {
            display: flex;
            flex-direction: column;
            gap: 2px;
            min-width: 0;
        }
        .ssg-micro-exp-header-title {
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.04em;
            color: #ffffff;
        }
        .ssg-micro-exp-header-sub {
            font-size: 10px;
            color: #94A3B8;
            line-height: 1.35;
        }
        .ssg-micro-exp-toggle-btn {
            font-family: monospace;
            font-size: 10px;
            font-weight: 700;
            padding: 5px 12px;
            border-radius: 4px;
            cursor: pointer;
            user-select: none;
            white-space: nowrap;
            flex-shrink: 0;
            transition: all 0.14s ease;
        }
        .ssg-micro-exp-auto-dimmed {
            opacity: 0.42;
            filter: grayscale(0.35);
            pointer-events: none;
            user-select: none;
        }

        /* ── INTERACTIVE OCULAR BADGE ── */
        .ssg-ocular-badge {
            display: inline-flex;
            align-items: center;
            border-radius: 3px;
            background: #090c10;
            border: 1px solid #1e293b;
            padding: 1px 4px;
            gap: 3px;
            font-size: 8px;
            font-weight: 700;
            user-select: none;
            margin-left: auto;
            cursor: pointer;
            transition: all 0.12s ease;
        }
        .ssg-ocular-badge:hover {
            border-color: ${AW_CYAN};
            background: #141c26;
        }
        .ssg-ocular-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #1e2530;
            border: 1px solid #334155;
            transition: all 0.15s ease;
        }
        .ssg-ocular-dot.active {
            background: ${AW_CYAN};
            border-color: ${AW_CYAN};
            box-shadow: 0 0 4px ${AW_CYAN};
        }
        .ssg-ocular-tag {
            font-family: monospace;
            font-size: 8px;
            color: #64748b;
            margin-left: 2px;
        }
        .ssg-ocular-tag.active {
            color: ${AW_CYAN};
        }

        /* ── ACTIVE DETAILER LORA STACK CARD ── */
        .ssg-detailer-lora-entry {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .ssg-detailer-lora-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
        }
        .ssg-detailer-lora-name {
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            color: ${AW_AMBER};
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .ssg-detailer-lora-weights {
            font-family: monospace;
            font-size: 10px;
            font-weight: 600;
            color: ${AW_CYAN};
            white-space: nowrap;
            flex-shrink: 0;
        }
        .ssg-detailer-trigger-row {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            align-items: center;
        }
        .ssg-detailer-trigger-chip {
            background: #161b22;
            border: 1px solid #334155;
            color: #94a3b8;
            font-family: monospace;
            font-size: 10px;
            border-radius: 4px;
            padding: 3px 8px;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            transition: all 0.12s ease;
            user-select: none;
        }
        .ssg-detailer-trigger-chip:hover {
            border-color: #64748b;
            color: #ffffff;
        }
        .ssg-detailer-trigger-chip.active {
            background: rgba(0, 229, 255, 0.16);
            border-color: ${AW_CYAN};
            color: #ffffff;
            font-weight: 600;
            box-shadow: 0 0 4px rgba(0, 229, 255, 0.2);
        }
        .ssg-detailer-trigger-chip.primary-anchor.active {
            background: rgba(0, 255, 102, 0.16);
            border-color: ${AW_EMERALD};
            color: ${AW_EMERALD};
            font-weight: 700;
            box-shadow: 0 0 5px rgba(0, 255, 102, 0.2);
        }
        .ssg-detailer-lora-divider {
            height: 1px;
            background: #1e293b;
            margin: 8px 0;
            width: 100%;
        }
    `;
    document.head.appendChild(style);
}

function buildDetailerLoraEntryEl(entry, node, onTriggerToggled) {
    const entryWrap = document.createElement("div");
    entryWrap.className = "ssg-detailer-lora-entry";

    const headerRow = document.createElement("div");
    headerRow.className = "ssg-detailer-lora-header";

    const cleanName = entry.name
        || String(entry.file || "").split(/[/\\]/).pop().replace(/\.[^/.]+$/, "")
        || "Unnamed LoRA";
    const nameEl = document.createElement("span");
    nameEl.className = "ssg-detailer-lora-name";
    nameEl.textContent = cleanName;
    nameEl.title = entry.file || cleanName;

    const strVal = Number(entry.model_weight !== undefined ? entry.model_weight : (entry.str ?? 1.0));
    const clipVal = Number(entry.clip_weight !== undefined ? entry.clip_weight : (entry.clip ?? 1.0));
    const weightsEl = document.createElement("span");
    weightsEl.className = "ssg-detailer-lora-weights";
    weightsEl.textContent = `STR: ${strVal.toFixed(2)} | CLIP: ${clipVal.toFixed(2)}`;

    headerRow.appendChild(nameEl);
    headerRow.appendChild(weightsEl);
    entryWrap.appendChild(headerRow);

    const triggerRow = document.createElement("div");
    triggerRow.className = "ssg-detailer-trigger-row";

    const primaryAnchor = (typeof entry.primary_anchor === "string" && entry.primary_anchor.trim())
        ? entry.primary_anchor.trim()
        : null;
    const rawAll = Array.isArray(entry.all_triggers) ? entry.all_triggers : [];
    const hasUninitializedSelection = (entry.selected_triggers === undefined || entry.selected_triggers === null);
    const rawSelected = hasUninitializedSelection
        ? (primaryAnchor ? [primaryAnchor] : [])
        : (Array.isArray(entry.selected_triggers) ? entry.selected_triggers : []);

    const orderedTriggers = [];
    const seenLower = new Set();
    const pushUnique = (t) => {
        const clean = String(t || "").trim();
        if (!clean) return;
        const k = clean.toLowerCase();
        if (!seenLower.has(k)) {
            seenLower.add(k);
            orderedTriggers.push(clean);
        }
    };
    if (primaryAnchor) pushUnique(primaryAnchor);
    rawAll.forEach(pushUnique);
    rawSelected.forEach(pushUnique);

    const selectedLowerSet = new Set(
        rawSelected.map(t => String(t || "").trim().toLowerCase()).filter(Boolean)
    );

    if (orderedTriggers.length === 0) {
        const noTrig = document.createElement("span");
        noTrig.style.cssText = "font-family: monospace; font-size: 10px; color: #64748b; font-style: italic;";
        noTrig.textContent = "(No triggers detected for this Detailer LoRA)";
        triggerRow.appendChild(noTrig);
    } else {
        orderedTriggers.forEach((trig) => {
            const isAnchor = Boolean(primaryAnchor && trig.toLowerCase() === primaryAnchor.toLowerCase());
            const isSelected = selectedLowerSet.has(trig.toLowerCase());

            const chip = document.createElement("span");
            chip.className = `ssg-detailer-trigger-chip${isAnchor ? " primary-anchor" : ""}${isSelected ? " active" : ""}`;
            chip.textContent = `${isAnchor ? "★ " : ""}${trig}`;
            chip.title = isSelected ? "Click to deselect trigger" : "Click to activate trigger";

            chip.addEventListener("click", (e) => {
                e.stopPropagation();
                const curList = (entry.selected_triggers === undefined || entry.selected_triggers === null)
                    ? (primaryAnchor ? [primaryAnchor] : [])
                    : (Array.isArray(entry.selected_triggers)
                        ? entry.selected_triggers.map(t => String(t || "").trim()).filter(Boolean)
                        : []);
                const matchIdx = curList.findIndex(t => t.toLowerCase() === trig.toLowerCase());
                if (matchIdx >= 0) {
                    curList.splice(matchIdx, 1);
                } else {
                    curList.push(trig);
                }
                entry.selected_triggers = curList;
                syncDetailerTriggerToggleToToolbox(node, entry, curList);
                if (typeof onTriggerToggled === "function") onTriggerToggled();
            });

            triggerRow.appendChild(chip);
        });
    }

    entryWrap.appendChild(triggerRow);
    return entryWrap;
}

export function renderDetailerLoraStackCard(container, node, onTriggerToggled) {
    container.innerHTML = "";
    const activeLane = resolveNodeBusLane(node);
    const isStandalone = isCatfishinStandalone(node);
    const stack = getActiveDetailerLoraStack(node);

    const card = document.createElement("div");
    card.className = "ssg-overview-card";

    if (stack.length === 0) {
        card.style.padding = "8px 12px";
        const emptyRow = document.createElement("div");
        emptyRow.style.cssText = "font-family: monospace; font-size: 11px; color: #64748b;";
        emptyRow.textContent = isStandalone
            ? "No Detailer LoRAs active (Catfishin' is standalone / unbound)"
            : `No Detailer LoRAs active on Bus Lane B${activeLane}`;
        card.appendChild(emptyRow);
        container.appendChild(card);
        return;
    }

    const hdr = document.createElement("div");
    hdr.className = "ssg-overview-card-title";
    hdr.textContent = `🔍 ACTIVE DETAILER LORA STACK (BUS LANE B${activeLane})`;
    card.appendChild(hdr);

    const body = document.createElement("div");
    body.className = "ssg-overview-card-body";

    stack.forEach((entry, idx) => {
        body.appendChild(buildDetailerLoraEntryEl(entry, node, onTriggerToggled));
        if (idx < stack.length - 1) {
            const divider = document.createElement("div");
            divider.className = "ssg-detailer-lora-divider";
            body.appendChild(divider);
        }
    });

    card.appendChild(body);
    container.appendChild(card);
}

const FACE_PASS_CATALOG = {
    key: "face",
    title: "👤 Face Detailer (Primary YOLO Pass)",
    supportsAuto: true,
    models: [
        "Anzhc Face seg 640 v3 y11n.pt",
        "Anzhc Face seg 768MS v2 y8n.pt",
        "face_yolov9c.pt",
        "face_yolov8m.pt",
        "face_yolov8n_v2.pt"
    ],
    keywords: ["face"],
    bestPick: "AUTO routes Anime (Illustrious/NoobAI/Pony) → Anzhc Face seg 640 v3 y11n.pt and Realism/Flux/Krea → face_yolov9c.pt.",
    modelNotes: {
        "AUTO": "★ AUTO ARCH ROUTER: Automatically routes Anime/Illustrious/Pony → Anzhc Face seg 640 v3 y11n.pt and Realism/Flux/Krea/SDXL → face_yolov9c.pt (with ranked local fallbacks).",
        "Anzhc Face seg 640 v3 y11n.pt": "★ ANIME WINNER (~6.8 MB): YOLO11n face segmentation mask trained for 2D/anime/Illustrious/Pony with crisp jawline & bang separation.",
        "Anzhc Face seg 768MS v2 y8n.pt": "HYBRID HD SEG (~6.9 MB): 768px multi-scale face segmentation; strong fallback for both anime and semi-realistic portraits.",
        "face_yolov9c.pt": "★ REALISM WINNER (~51 MB): High-precision YOLOv9-C face detector; top recall on photographic, Flux, Krea, and realistic SDXL portraits.",
        "face_yolov8m.pt": "LEGACY BALANCED (~52 MB): Classic YOLOv8m face bounding-box fallback.",
        "face_yolov8n_v2.pt": "FAST / LITE (~6.2 MB): Ultra-fast nano face detector fallback."
    }
};

const DETAILER_PASS_CATALOG = [
    {
        key: "eyes",
        title: "👁️ Eyes (Preservation & Iris Detailer)",
        models: ["Anzhc Eyes -seg-hd.pt", "anzhc-eyes-seg.pt", "eye_yolov8s.pt", "Eyes.pt"],
        keywords: ["eye"],
        isEyes: true,
        bestPick: "Anzhc Eyes -seg-hd.pt — sharper iris/eyelid boundary segmentation on 1024px face crops.",
        modelNotes: {
            "Anzhc Eyes -seg-hd.pt": "★ WINNER (~6.9 MB): High-definition 1024px segmentation trained specifically on eye/sclera/iris contours. Cleanest mask exclusion for preserving heterochromia.",
            "anzhc-eyes-seg.pt": "MIRROR FALLBACK (~6.5 MB): Baseline Anzhc eye segmentation weights.",
            "eye_yolov8s.pt": "BBOX FALLBACK (~22 MB): Local bounding-box eye detector fallback.",
            "Eyes.pt": "CLASSIC FALLBACK (~22 MB): Local bounding-box eye detector fallback."
        }
    },
    {
        key: "hands",
        title: "🖐️ Hands & Fingers Repair",
        models: ["hand_yolov9c.pt", "hand_yolov8s.pt", "hand_yolov8n.pt"],
        keywords: ["hand"],
        bestPick: "hand_yolov9c.pt (default winner) for highest finger recall; hand_yolov8s.pt as fast fallback.",
        modelNotes: {
            "hand_yolov9c.pt": "★ WINNER (~51 MB): Deeper YOLOv9-C backbone; best at catching foreshortened, clasped, or overlapping fingers.",
            "hand_yolov8s.pt": "BALANCED FALLBACK (~22 MB): Fast bounding-box detector for standard mid-shot hands.",
            "hand_yolov8n.pt": "FAST / LITE (~6.2 MB): Ultra-lightweight nano model for rapid batch runs."
        }
    },
    {
        key: "feet",
        title: "🦶 Feet & Toes Repair",
        supportsAuto: true,
        models: ["foot_anime_yolo11m_v3.pt", "foot_yolov8x_v2.pt", "foot_anime_yolo11m_v2.pt", "foot_yolov8x.pt"],
        keywords: ["foot", "feet"],
        bestPick: "AUTO routes Anime → foot_anime_yolo11m_v3.pt (0.81 mAP50) and Realism → foot_yolov8x_v2.pt.",
        modelNotes: {
            "AUTO": "★ AUTO ARCH ROUTER: Automatically routes Anime/Illustrious/Pony → foot_anime_yolo11m_v3.pt and Realism/Flux/Krea/SDXL → foot_yolov8x_v2.pt.",
            "foot_anime_yolo11m_v3.pt": "★ ANIME WINNER (~40 MB): YOLO11m v3 (0.81 mAP50) trained specifically on 2D anime/Illustrious/Pony/NoobAI.",
            "foot_yolov8x_v2.pt": "★ REALISM WINNER (~136 MB): Extra-large YOLOv8x v2 detector with top ankle/arch recall on realistic & 3D renders.",
            "foot_anime_yolo11m_v2.pt": "ANIME FALLBACK (~40 MB): Previous anime YOLO11m v2 checkpoint.",
            "foot_yolov8x.pt": "CLASSIC V1 (~136 MB): Original YOLOv8x foot detector fallback."
        }
    },
    {
        key: "hair",
        title: "💇 Hair & Head Outline Seg",
        models: ["Anzhc HeadHair seg y8m.pt"],
        keywords: ["hair", "headhair"],
        bestPick: "Anzhc HeadHair seg y8m.pt — isolates hair mass & bangs without bleeding into face or background.",
        modelNotes: {
            "Anzhc HeadHair seg y8m.pt": "★ WINNER (~52 MB): YOLOv8m segmentation mask tracing hair strands, twin-tails, and bangs cleanly around the face."
        }
    },
    {
        key: "clothing",
        title: "👗 Clothing & Garment Seg",
        models: ["deepfashion2_yolov8s-seg.pt"],
        keywords: ["deepfashion", "cloth", "garment"],
        bestPick: "deepfashion2_yolov8s-seg.pt — segments 13 garment classes to sharpen fabric weave & folds.",
        modelNotes: {
            "deepfashion2_yolov8s-seg.pt": "★ WINNER (~23 MB): Multi-class garment segmentation (tops, dresses, skirts, outerwear) that sharpens fabric & lace while keeping skin untouched."
        }
    },
    {
        key: "anatomy",
        title: "🔞 Anatomy / Bust & Skin Seg",
        models: [
            "Anzhc Breasts Seg v1 1024m.pt",
            "Anzhc Breasts Seg v1 1024s.pt",
            "Anzhc Breasts Seg v1 1024n.pt",
            "skin_yolov8m-seg_400.pt",
            "skin_yolov8n-seg_800.pt"
        ],
        keywords: ["breast", "sensitive", "nsfw", "skin"],
        bestPick: "Anzhc Breasts Seg v1 1024m.pt for bust contour accuracy; skin_yolov8m-seg_400.pt for full-skin/limb passes.",
        modelNotes: {
            "Anzhc Breasts Seg v1 1024m.pt": "★ WINNER (BUST, ~52 MB): 1024px-trained Medium segmentation; highest contour accuracy and smoothest feathered blending.",
            "Anzhc Breasts Seg v1 1024s.pt": "BALANCED (~23 MB): 1024px Small variant; ~2x faster detection.",
            "Anzhc Breasts Seg v1 1024n.pt": "FAST / NANO (~6.5 MB): Lightweight 1024px detector for quick batch passes.",
            "skin_yolov8m-seg_400.pt": "FULL SKIN / LIMB ALT (~52 MB): Medium full-skin segmentation mask for exposed torso, arms, and legs.",
            "skin_yolov8n-seg_800.pt": "FULL SKIN LITE (~6.5 MB): Lightweight 800px full-skin segmentation alternative."
        }
    }
];

function renderDetailersTab(ctx) {
    const { node, state, mainStage, updateSidebarBadges } = ctx;
    const DEFAULT_PASS_CONFIGS = {
        eyes: { enabled: true, eye_mode: "both", model: "Anzhc Eyes -seg-hd.pt", denoise: 0.42, crop_factor: 1.9, feather: 5, min_drop_size: 12 },
        hands: { enabled: false, model: "hand_yolov9c.pt", denoise: 0.35, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
        feet: { enabled: false, model: "AUTO", auto_arch_route: true, denoise: 0.32, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
        hair: { enabled: false, model: "Anzhc HeadHair seg y8m.pt", denoise: 0.28, crop_factor: 1.8, feather: 16, min_drop_size: 32 },
        clothing: { enabled: false, model: "deepfashion2_yolov8s-seg.pt", denoise: 0.28, crop_factor: 1.5, feather: 16, min_drop_size: 32 },
        anatomy: { enabled: false, model: "Anzhc Breasts Seg v1 1024m.pt", denoise: 0.30, crop_factor: 2.0, feather: 16, min_drop_size: 24 }
    };
    state.extremity_repair = state.extremity_repair || {};
    for (const [k, defObj] of Object.entries(DEFAULT_PASS_CONFIGS)) {
        state.extremity_repair[k] = Object.assign({}, defObj, state.extremity_repair[k] || {});
    }

    const topBanner = document.createElement("div");
    topBanner.className = "ssg-overview-card";
    topBanner.style.marginBottom = "12px";
    topBanner.innerHTML = `
        <div class="ssg-overview-card-title" style="display:flex; justify-content:space-between; align-items:center; gap:10px; width:100%;">
            <span>🛠️ MODULAR YOLO DETAILER PIPELINE (AUTO-SKIPS IF OFF OR MISSING)</span>
            <button id="ssg_dl_all_detailers_btn" class="ssg-deck-btn" style="padding:3px 10px;font-size:10px;border-color:${AW_CYAN};color:${AW_CYAN};flex-shrink:0;white-space:nowrap;">⬇ Download All Best Winners (Missing)</button>
        </div>
        <div id="ssg_best_pack_status" class="ssg-overview-card-body" style="display:block; width:100%; font-size:10px; line-height:1.5; box-sizing:border-box;">
            Toggle any detailer pass independently, pick <code>AUTO (Anime / Realism Sniffer)</code> on Face &amp; Feet or lock any explicit <code>.pt</code> checkpoint. Segmentation models install into <code>models/ultralytics/segm/</code> and bbox models into <code>models/ultralytics/bbox/</code>.
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; background:#090c10; border:1px solid #1e242c; border-radius:4px; padding:8px 10px; font-size:10px; color:#94a3b8; line-height:1.45;">
            <div>
                <b style="color:${AW_CYAN};">Eye Handling Modes:</b><br>
                • <b style="color:#ffffff;">Preserve:</b> Masks out eyes during face inpainting so Pass 0 eye color and heterochromia stay untouched.<br>
                • <b style="color:#ffffff;">Refine:</b> Runs a dedicated high-res eye pass to sharpen irises and eyelashes.<br>
                • <b style="color:#ffffff;">Both:</b> Protects base iris color during the face pass, then applies a subtle micro-refine pass.<br>
                • <b style="color:#ffffff;">Off:</b> Includes eyes directly inside the main face pass (required if using a Detailer LoRA on the face/eyes).
            </div>
            <div>
                <b style="color:${AW_CYAN};">Detailer Pass Sliders:</b><br>
                • <b style="color:#ffffff;">Denoise:</b> <code>0.20–0.35</code> subtle cleanup; <code>0.40+</code> stronger redraw.<br>
                • <b style="color:#ffffff;">Crop Factor:</b> <code>1.5x–2.8x</code> surrounding context margin.<br>
                • <b style="color:#ffffff;">Feather:</b> <code>5–20px</code> soft edge blend.<br>
                • <b style="color:#ffffff;">Min Drop Size:</b> Skips tiny distant detections.
            </div>
        </div>
    `;
    mainStage.appendChild(topBanner);

    const grid = document.createElement("div");
    grid.className = "ssg-overview-2col-grid";
    const cardRefreshers = [];

    const buildPassCard = (passDef) => {
        const passKey = passDef.key;
        const cfg = state.extremity_repair[passKey];
        const card = document.createElement("div");
        card.className = "ssg-overview-card";

        const eyeModeHtml = passDef.isEyes ? `
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>Eye Handling Mode:</label>
                <select id="ext_${passKey}_eyemode" class="ssg-deck-input-text" style="max-width:210px;">
                    <option value="preserve" ${cfg.eye_mode === "preserve" ? "selected" : ""}>Preserve Pass 0 Eyes (Mask Exclude)</option>
                    <option value="refine" ${cfg.eye_mode === "refine" ? "selected" : ""}>Refine Eyes (Micro-Crop Inpaint)</option>
                    <option value="both" ${cfg.eye_mode === "both" ? "selected" : ""}>Both (Preserve + Micro-Refine)</option>
                    <option value="off" ${cfg.eye_mode === "off" ? "selected" : ""}>Off (Include in Face Pass)</option>
                </select>
            </div>
        ` : "";

        card.innerHTML = `
            <div class="ssg-overview-card-title" style="justify-content:space-between;">
                <span>${escapeHtml(passDef.title)}</span>
                <label style="display:flex;align-items:center;gap:6px;font-size:10px;cursor:pointer;">
                    <input type="checkbox" id="ext_${escapeHtml(passKey)}_enabled" ${cfg.enabled ? "checked" : ""}>
                    <span>ENABLE</span>
                </label>
            </div>
            <div class="ssg-overview-card-body">
                ${eyeModeHtml}
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Active Model Version:</label>
                    <select id="ext_${escapeHtml(passKey)}_model" class="ssg-deck-input-text" style="max-width:210px;">
                        ${passDef.supportsAuto ? `<option value="AUTO" ${String(cfg.model || "").toUpperCase() === "AUTO" ? "selected" : ""}>⚡ Auto (Anime / Realism Sniffer)</option>` : ""}
                        ${passDef.models.map(m => `<option value="${escapeHtml(m)}" ${cfg.model === m ? "selected" : ""}>${escapeHtml(m)}</option>`).join("")}
                    </select>
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;gap:6px;">
                    <span id="ext_${escapeHtml(passKey)}_status" style="font-family:monospace;font-size:10px;color:#94a3b8;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">Checking models...</span>
                    <button id="ext_${escapeHtml(passKey)}_dl" class="ssg-deck-btn" style="padding:3px 8px;font-size:10px;">Download</button>
                    ${passDef.models.length > 1 ? `<button id="ext_${escapeHtml(passKey)}_dl_all" class="ssg-deck-btn" style="padding:3px 8px;font-size:10px;" title="Download all curated variants for this detailer">All</button>` : ""}
                </div>
                <div id="ext_${escapeHtml(passKey)}_info" style="background:#090c10;border:1px solid #161f2e;border-radius:4px;padding:6px 8px;font-family:monospace;font-size:10px;line-height:1.4;color:#94a3b8;"></div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Denoise (0.05–1.00):</label>
                    <input id="ext_${escapeHtml(passKey)}_denoise" type="number" step="0.01" min="0.05" max="1.0" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(cfg.denoise)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Crop Factor (1.0–6.0x):</label>
                    <input id="ext_${escapeHtml(passKey)}_crop" type="number" step="0.1" min="1.0" max="6.0" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(cfg.crop_factor)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Feather (px):</label>
                    <input id="ext_${escapeHtml(passKey)}_feather" type="number" step="1" min="0" max="64" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(cfg.feather)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Min Drop Size (px):</label>
                    <input id="ext_${escapeHtml(passKey)}_minsize" type="number" step="1" min="4" max="256" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(cfg.min_drop_size)}">
                </div>
            </div>
        `;

        const commit = () => {
            compilePromptsAndCommit(node, state, ctx.isDiT);
            node.syncFaceTogglesFromState?.();
            updateSidebarBadges();
        };

        const modelSelect = card.querySelector(`#ext_${passKey}_model`);
        card.querySelector(`#ext_${passKey}_enabled`).addEventListener("change", (e) => { cfg.enabled = e.target.checked; commit(); });
        if (passDef.isEyes) {
            card.querySelector(`#ext_${passKey}_eyemode`).addEventListener("change", (e) => {
                cfg.eye_mode = e.target.value;
                node._ssgUserEditedDefaults = true;
                commit();
                saveCatfishinModuleDefaults(node, state, true);
            });
        }
        modelSelect.addEventListener("change", (e) => {
            const nextVal = e.target.value;
            cfg.model = nextVal;
            cfg.model_explicit = true;
            cfg.auto_arch_route = (String(nextVal).toUpperCase() === "AUTO");
            node._ssgUserEditedDefaults = true;
            commit();
            saveCatfishinModuleDefaults(node, state, true);
            refreshDetectorStatus();
        });
        card.querySelector(`#ext_${passKey}_denoise`).addEventListener("input", (e) => {
            cfg.denoise = parseFloat(e.target.value) || DEFAULT_PASS_CONFIGS[passKey].denoise;
            cfg.denoise_explicit = true;
            node._ssgUserEditedDefaults = true;
            commit();
            saveCatfishinModuleDefaults(node, state);
        });
        card.querySelector(`#ext_${passKey}_crop`).addEventListener("input", (e) => {
            cfg.crop_factor = parseFloat(e.target.value) || DEFAULT_PASS_CONFIGS[passKey].crop_factor;
            node._ssgUserEditedDefaults = true;
            commit();
            saveCatfishinModuleDefaults(node, state);
        });
        card.querySelector(`#ext_${passKey}_feather`).addEventListener("input", (e) => {
            const parsed = parseInt(e.target.value, 10);
            cfg.feather = Number.isFinite(parsed) ? parsed : DEFAULT_PASS_CONFIGS[passKey].feather;
            node._ssgUserEditedDefaults = true;
            commit();
            saveCatfishinModuleDefaults(node, state);
        });
        card.querySelector(`#ext_${passKey}_minsize`).addEventListener("input", (e) => {
            const parsed = parseInt(e.target.value, 10);
            cfg.min_drop_size = Number.isFinite(parsed) ? parsed : DEFAULT_PASS_CONFIGS[passKey].min_drop_size;
            node._ssgUserEditedDefaults = true;
            commit();
            saveCatfishinModuleDefaults(node, state);
        });

        const dlBtn = card.querySelector(`#ext_${passKey}_dl`);
        const dlAllBtn = card.querySelector(`#ext_${passKey}_dl_all`);
        const statusEl = card.querySelector(`#ext_${passKey}_status`);
        const infoEl = card.querySelector(`#ext_${passKey}_info`);
        let downloadableMap = {};
        let currentDownloadTarget = cfg.model;

        function updateModelNotes() {
            if (!infoEl) return;
            const noteText = passDef.modelNotes?.[cfg.model] || "Custom local YOLO detector checkpoint detected in models/ultralytics/.";
            const bestHtml = (passDef.models.length > 1 || passDef.supportsAuto) && passDef.bestPick
                ? `<div style="color:${AW_CYAN};margin-top:3px;border-top:1px solid #161f2e;padding-top:3px;"><strong>Which to pick:</strong> ${passDef.bestPick}</div>`
                : "";
            infoEl.innerHTML = `<div style="color:#cbd5e1;">${noteText}</div>${bestHtml}`;
        }
        updateModelNotes();

        async function refreshDetectorStatus(cachedStatusData = null) {
            updateModelNotes();
            try {
                let data = cachedStatusData;
                if (!data) {
                    const r = await fetch("/ssg/catfishin/yolo_status");
                    if (!r.ok) return;
                    data = await r.json();
                }
                const installedFiles = Array.isArray(data.installed_files) ? data.installed_files : [];
                node._ssgCachedInstalledYolos = installedFiles;
                const installedLower = new Set(installedFiles.map(f => String(f).toLowerCase()));
                const isInst = (name) => Boolean(name && installedLower.has(String(name).toLowerCase()));
                downloadableMap = data.detectors || {};

                const combinedModels = [...passDef.models];
                for (const f of installedFiles) {
                    if (!combinedModels.some(m => m.toLowerCase() === f.toLowerCase()) && passDef.keywords.some(kw => f.toLowerCase().includes(kw))) {
                        combinedModels.push(f);
                    }
                }

                const prevVal = String(cfg.model || (passDef.supportsAuto ? "AUTO" : passDef.models[0]));
                const optionsHtml = [];
                if (passDef.supportsAuto) {
                    optionsHtml.push(`<option value="AUTO" ${prevVal.toUpperCase() === "AUTO" ? "selected" : ""}>⚡ Auto (Anime / Realism Sniffer)</option>`);
                }
                for (const m of combinedModels) {
                    const tag = isInst(m) ? "✓" : "⬇";
                    optionsHtml.push(`<option value="${m}" ${prevVal === m ? "selected" : ""}>${tag} ${m}</option>`);
                }
                modelSelect.innerHTML = optionsHtml.join("");

                const resolved = resolveAutoDetectorTarget(passKey, prevVal, node, state, installedFiles);
                const installedCount = combinedModels.filter(m => isInst(m)).length;
                const downloadableCurated = passDef.models.filter(m => Boolean(downloadableMap[m]));
                const missingDownloadableCurated = downloadableCurated.filter(m => !isInst(m));

                if (resolved.isAuto) {
                    currentDownloadTarget = resolved.resolvedModel;
                    const arrowTarget = resolved.resolvedModel || "(none)";
                    if (resolved.isInstalled) {
                        statusEl.textContent = `AUTO → ${arrowTarget} [${resolved.familyTag}]`;
                        statusEl.title = `Auto-routed to installed ${resolved.familyTag} winner: ${arrowTarget}`;
                        statusEl.style.color = AW_EMERALD;
                        dlBtn.style.display = "none";
                    } else {
                        statusEl.textContent = `AUTO → ${arrowTarget} [${resolved.familyTag}] (MISSING)`;
                        statusEl.title = `Target ${arrowTarget} is missing on disk.`;
                        statusEl.style.color = AW_AMBER;
                        dlBtn.style.display = downloadableMap[arrowTarget] ? "inline-block" : "none";
                    }
                } else if (resolved.isInstalled) {
                    currentDownloadTarget = prevVal;
                    statusEl.textContent = `INSTALLED (${installedCount}/${combinedModels.length} avail)`;
                    statusEl.title = `${prevVal} is installed on disk`;
                    statusEl.style.color = AW_EMERALD;
                    dlBtn.style.display = "none";
                } else {
                    currentDownloadTarget = prevVal;
                    const fbNote = resolved.fallbackModel ? ` · fallback: ${resolved.fallbackModel}` : "";
                    statusEl.textContent = `MISSING${fbNote}`;
                    statusEl.title = `${prevVal} not found on disk${fbNote}`;
                    statusEl.style.color = AW_AMBER;
                    dlBtn.style.display = downloadableMap[prevVal] ? "inline-block" : "none";
                }
                if (dlAllBtn) {
                    dlAllBtn.textContent = `All (${downloadableCurated.length})`;
                    dlAllBtn.style.display = missingDownloadableCurated.length === 0 ? "none" : "inline-block";
                }
            } catch (_) {}
        }

        dlBtn.addEventListener("click", async () => {
            const targetModel = currentDownloadTarget || cfg.model;
            if (!targetModel || targetModel === "AUTO") return;
            dlBtn.disabled = true;
            dlBtn.textContent = "Downloading...";
            try {
                const r = await fetch("/ssg/catfishin/download_yolo", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ model: targetModel })
                });
                const data = await r.json();
                if (data.success) {
                    await refreshDetectorStatus();
                } else {
                    statusEl.textContent = `ERROR: ${data.error || "Download failed"}`;
                    statusEl.style.color = "#FF3333";
                }
            } catch (err) {
                statusEl.textContent = "ERROR: Network/offline";
            } finally {
                dlBtn.disabled = false;
                dlBtn.textContent = "Download";
            }
        });

        if (dlAllBtn) {
            dlAllBtn.addEventListener("click", async () => {
                const targets = passDef.models.filter(m => Boolean(downloadableMap[m]));
                if (targets.length === 0) return;
                dlAllBtn.disabled = true;
                for (let i = 0; i < targets.length; i++) {
                    const mName = targets[i];
                    dlAllBtn.textContent = `${i + 1}/${targets.length}...`;
                    statusEl.textContent = `Fetching ${mName}...`;
                    try {
                        await fetch("/ssg/catfishin/download_yolo", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ model: mName })
                        });
                    } catch (_) {}
                }
                dlAllBtn.disabled = false;
                dlAllBtn.textContent = `All (${targets.length})`;
                await refreshDetectorStatus();
            });
        }

        cardRefreshers.push(refreshDetectorStatus);
        return card;
    };

    const buildFacePassCard = () => {
        const card = document.createElement("div");
        card.className = "ssg-overview-card";
        const getW = (name) => node.widgets?.find(w => w && w.name === name);
        const setWidgetVal = (name, val) => {
            setCatfishinWidgetValue(node, name, val, true);
            node.setDirtyCanvas?.(true, true);
        };
        const yoloW = getW("yolo_model");
        const curYolo = String(yoloW?.value ?? CATFISHIN_FACTORY_DEFAULTS.yolo_model);
        const curDenoise = Number(getW("denoise")?.value ?? CATFISHIN_FACTORY_DEFAULTS.denoise);
        const curCrop = Number(getW("bbox_crop_factor")?.value ?? CATFISHIN_FACTORY_DEFAULTS.bbox_crop_factor);
        const curFeather = Math.round(Number(getW("feather")?.value ?? CATFISHIN_FACTORY_DEFAULTS.feather));
        const curMaxFaces = Math.round(Number(getW("max_faces")?.value ?? CATFISHIN_FACTORY_DEFAULTS.max_faces));
        const faceEnabled = getCatfishinPassEnabled(state, "face");

        card.innerHTML = `
            <div class="ssg-overview-card-title" style="justify-content:space-between;">
                <span>${escapeHtml(FACE_PASS_CATALOG.title)}</span>
                <label style="display:flex;align-items:center;gap:6px;font-size:10px;cursor:pointer;">
                    <input type="checkbox" id="ext_face_enabled" ${faceEnabled ? "checked" : ""}>
                    <span>ENABLE</span>
                </label>
            </div>
            <div class="ssg-overview-card-body">
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Face Detector Model:</label>
                    <select id="ext_face_model" class="ssg-deck-input-text" style="max-width:210px;">
                        <option value="AUTO" ${curYolo.toUpperCase() === "AUTO" ? "selected" : ""}>⚡ Auto (Anime / Realism Sniffer)</option>
                        ${FACE_PASS_CATALOG.models.map(m => `<option value="${escapeHtml(m)}" ${curYolo === m ? "selected" : ""}>${escapeHtml(m)}</option>`).join("")}
                        <option value="None" ${curYolo === "None" ? "selected" : ""}>None</option>
                    </select>
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;gap:6px;">
                    <span id="ext_face_status" style="font-family:monospace;font-size:10px;color:#94a3b8;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">Checking face detectors...</span>
                    <button id="ext_face_dl" class="ssg-deck-btn" style="padding:3px 8px;font-size:10px;display:none;">Download</button>
                </div>
                <div id="ext_face_info" style="background:#090c10;border:1px solid #161f2e;border-radius:4px;padding:6px 8px;font-family:monospace;font-size:10px;line-height:1.4;color:#94a3b8;"></div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Face Denoise (0.05–1.00):</label>
                    <input id="ext_face_denoise" type="number" step="0.01" min="0.05" max="1.0" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(curDenoise)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Crop Factor (1.0–6.0x):</label>
                    <input id="ext_face_crop" type="number" step="0.1" min="1.0" max="6.0" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(curCrop)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Feather (px):</label>
                    <input id="ext_face_feather" type="number" step="1" min="0" max="64" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(curFeather)}">
                </div>
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>Max Faces (1–10):</label>
                    <input id="ext_face_maxfaces" type="number" step="1" min="1" max="10" class="ssg-deck-input-text" style="width:70px;" value="${escapeHtml(curMaxFaces)}">
                </div>
            </div>
        `;

        const faceSelect = card.querySelector("#ext_face_model");
        const faceStatusEl = card.querySelector("#ext_face_status");
        const faceDlBtn = card.querySelector("#ext_face_dl");
        const faceInfoEl = card.querySelector("#ext_face_info");
        let faceDlMap = {};
        let faceDlTarget = null;

        const updateFaceNotes = () => {
            const val = String(getW("yolo_model")?.value ?? CATFISHIN_FACTORY_DEFAULTS.yolo_model);
            const noteText = FACE_PASS_CATALOG.modelNotes[val] || "Custom local YOLO face detector checkpoint in models/ultralytics/.";
            faceInfoEl.innerHTML = `<div style="color:#cbd5e1;">${noteText}</div><div style="color:${AW_CYAN};margin-top:3px;border-top:1px solid #161f2e;padding-top:3px;"><strong>Which to pick:</strong> ${FACE_PASS_CATALOG.bestPick}</div>`;
        };
        updateFaceNotes();

        const refreshFaceStatus = async (cachedStatusData = null) => {
            updateFaceNotes();
            try {
                let data = cachedStatusData;
                if (!data) {
                    const r = await fetch("/ssg/catfishin/yolo_status");
                    if (!r.ok) return;
                    data = await r.json();
                }
                const installedFiles = Array.isArray(data.installed_files) ? data.installed_files : [];
                node._ssgCachedInstalledYolos = installedFiles;
                const installedLower = new Set(installedFiles.map(f => String(f).toLowerCase()));
                const isInst = (name) => Boolean(name && installedLower.has(String(name).toLowerCase()));
                faceDlMap = data.detectors || {};

                const combined = [...FACE_PASS_CATALOG.models];
                for (const f of installedFiles) {
                    if (!combined.some(m => m.toLowerCase() === f.toLowerCase()) && FACE_PASS_CATALOG.keywords.some(kw => f.toLowerCase().includes(kw))) {
                        combined.push(f);
                    }
                }
                const activeVal = String(getW("yolo_model")?.value ?? CATFISHIN_FACTORY_DEFAULTS.yolo_model);
                if (activeVal && activeVal !== "AUTO" && activeVal !== "None" && !combined.includes(activeVal)) {
                    combined.push(activeVal);
                }
                if (yoloW) {
                    yoloW.options = yoloW.options || {};
                    yoloW.options.values = Array.from(new Set(["AUTO", ...combined, "None"]));
                }
                faceSelect.innerHTML = [
                    `<option value="AUTO" ${activeVal.toUpperCase() === "AUTO" ? "selected" : ""}>⚡ Auto (Anime / Realism Sniffer)</option>`,
                    ...combined.map(m => `<option value="${m}" ${activeVal === m ? "selected" : ""}>${isInst(m) ? "✓" : "⬇"} ${m}</option>`),
                    `<option value="None" ${activeVal === "None" ? "selected" : ""}>None (Skip Face)</option>`
                ].join("");

                const resolved = resolveAutoDetectorTarget("face", activeVal, node, state, installedFiles);
                if (activeVal === "None") {
                    faceDlTarget = null;
                    faceStatusEl.textContent = "DISABLED (None selected)";
                    faceStatusEl.style.color = "#94a3b8";
                    faceDlBtn.style.display = "none";
                } else if (resolved.isAuto) {
                    faceDlTarget = resolved.resolvedModel;
                    const target = resolved.resolvedModel || "(none)";
                    faceStatusEl.textContent = resolved.isInstalled
                        ? `AUTO → ${target} [${resolved.familyTag}]`
                        : `AUTO → ${target} [${resolved.familyTag}] (MISSING)`;
                    faceStatusEl.style.color = resolved.isInstalled ? AW_EMERALD : AW_AMBER;
                    faceDlBtn.style.display = (!resolved.isInstalled && faceDlMap[target]) ? "inline-block" : "none";
                } else if (resolved.isInstalled) {
                    faceDlTarget = activeVal;
                    faceStatusEl.textContent = `LOCKED ✓ ${activeVal}`;
                    faceStatusEl.style.color = AW_EMERALD;
                    faceDlBtn.style.display = "none";
                } else {
                    faceDlTarget = activeVal;
                    const fbNote = resolved.fallbackModel ? ` · fallback: ${resolved.fallbackModel}` : "";
                    faceStatusEl.textContent = `MISSING${fbNote}`;
                    faceStatusEl.style.color = AW_AMBER;
                    faceDlBtn.style.display = faceDlMap[activeVal] ? "inline-block" : "none";
                }
            } catch (_) {}
        };

        card.querySelector("#ext_face_enabled").addEventListener("change", (e) => {
            setCatfishinPassEnabled(state, "face", e.target.checked);
            compilePromptsAndCommit(node, state, ctx.isDiT);
            node.syncFaceTogglesFromState?.();
            updateSidebarBadges();
        });
        faceSelect.addEventListener("change", (e) => {
            const nextVal = e.target.value;
            state.face_model_explicit = true;
            state.face_auto_arch_route = (String(nextVal).toUpperCase() === "AUTO");
            node._ssgUserEditedDefaults = true;
            setWidgetVal("yolo_model", nextVal);
            compilePromptsAndCommit(node, state, ctx.isDiT);
            saveCatfishinModuleDefaults(node, state, true);
            updateSidebarBadges();
            refreshFaceStatus();
        });
        faceDlBtn.addEventListener("click", async () => {
            if (!faceDlTarget || faceDlTarget === "AUTO" || faceDlTarget === "None") return;
            faceDlBtn.disabled = true;
            faceDlBtn.textContent = "Downloading...";
            try {
                const r = await fetch("/ssg/catfishin/download_yolo", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ model: faceDlTarget })
                });
                const data = await r.json();
                if (data.success) {
                    await refreshAllCards();
                } else {
                    faceStatusEl.textContent = `ERROR: ${data.error || "Download failed"}`;
                    faceStatusEl.style.color = "#FF3333";
                }
            } catch (_) {
                faceStatusEl.textContent = "ERROR: Network/offline";
            } finally {
                faceDlBtn.disabled = false;
                faceDlBtn.textContent = "Download";
            }
        });
        card.querySelector("#ext_face_denoise").addEventListener("input", (e) => {
            const v = parseFloat(e.target.value);
            if (Number.isFinite(v)) {
                state.face_denoise_manual = true;
                commitCatfishinStateToNode(node, state);
                setWidgetVal("denoise", Math.max(0.05, Math.min(1.0, v)));
            }
        });
        card.querySelector("#ext_face_crop").addEventListener("input", (e) => {
            const v = parseFloat(e.target.value);
            if (Number.isFinite(v)) setWidgetVal("bbox_crop_factor", Math.max(1.0, Math.min(6.0, v)));
        });
        card.querySelector("#ext_face_feather").addEventListener("input", (e) => {
            const v = parseInt(e.target.value, 10);
            if (Number.isFinite(v)) setWidgetVal("feather", Math.max(0, Math.min(64, v)));
        });
        card.querySelector("#ext_face_maxfaces").addEventListener("input", (e) => {
            const v = parseInt(e.target.value, 10);
            if (Number.isFinite(v)) setWidgetVal("max_faces", Math.max(1, Math.min(10, v)));
        });
        cardRefreshers.push(refreshFaceStatus);
        return card;
    };

    const refreshAllCards = async () => {
        let statusData = null;
        try {
            const r = await fetch("/ssg/catfishin/yolo_status");
            if (r.ok) statusData = await r.json();
        } catch (_) {}
        for (const fn of cardRefreshers) {
            await fn(statusData);
        }
    };

    grid.appendChild(buildFacePassCard());
    DETAILER_PASS_CATALOG.forEach(pDef => grid.appendChild(buildPassCard(pDef)));
    mainStage.appendChild(grid);
    refreshAllCards();
    if (typeof ctx.setRefreshDetailerCards === "function") {
        ctx.setRefreshDetailerCards(refreshAllCards);
    }

    const masterDlBtn = topBanner.querySelector("#ssg_dl_all_detailers_btn");
    const bestPackStatusEl = topBanner.querySelector("#ssg_best_pack_status");
    masterDlBtn.addEventListener("click", async () => {
        masterDlBtn.disabled = true;
        masterDlBtn.textContent = `⬇ Downloading Best Pack (${CATFISHIN_BEST_PACK_WINNERS.length} winners)...`;
        try {
            const r = await fetch("/ssg/catfishin/download_best_pack", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({})
            });
            const data = await r.json();
            const dlCount = Array.isArray(data.downloaded) ? data.downloaded.length : 0;
            const existCount = Array.isArray(data.already_installed) ? data.already_installed.length : 0;
            const mirCount = Array.isArray(data.mirrored_segm) ? data.mirrored_segm.length : 0;
            const failCount = Array.isArray(data.failed) ? data.failed.length : 0;
            if (bestPackStatusEl) {
                bestPackStatusEl.textContent = `Best Pack sync complete: ${dlCount} downloaded, ${existCount} already installed${mirCount > 0 ? `, ${mirCount} -seg mirrored to segm/` : ""}${failCount > 0 ? `, ${failCount} failed` : ""}.`;
                bestPackStatusEl.style.color = failCount > 0 ? AW_AMBER : AW_EMERALD;
            }
        } catch (_) {
            if (bestPackStatusEl) {
                bestPackStatusEl.textContent = "Best Pack download failed (network/offline).";
                bestPackStatusEl.style.color = "#FF3333";
            }
        } finally {
            masterDlBtn.disabled = false;
            masterDlBtn.textContent = "⬇ Download All Best Winners (Missing)";
            await refreshAllCards();
        }
    });
}

function buildCatfishinDetectorCard(node, updateSidebarBadges, state = null, isDiT = false) {
    const getW = (name) => node.widgets?.find(w => w && w.name === name);
    const setW = (name, val) => {
        setCatfishinWidgetValue(node, name, val, true);
        node.setDirtyCanvas?.(true, true);
    };
    const yoloW = getW("yolo_model");
    const rawOpts = Array.isArray(yoloW?.options?.values) && yoloW.options.values.length > 0
        ? yoloW.options.values
        : [String(yoloW?.value || CATFISHIN_FACTORY_DEFAULTS.yolo_model), "None"];
    const yoloOpts = Array.from(new Set(["AUTO", ...FACE_PASS_CATALOG.models, ...rawOpts]));
    const curYoloVal = String(yoloW?.value ?? CATFISHIN_FACTORY_DEFAULTS.yolo_model);
    const faceOrderW = getW("face_order");
    const faceOrderOpts = Array.isArray(faceOrderW?.options?.values) && faceOrderW.options.values.length > 0
        ? faceOrderW.options.values
        : ["largest_first", "left_to_right"];

    const resolvedInfo = resolveAutoDetectorTarget("face", curYoloVal, node, state, node._ssgCachedInstalledYolos || null);
    const autoBadgeText = resolvedInfo.isAuto ? `AUTO → ${resolvedInfo.resolvedModel} [${resolvedInfo.familyTag}]` : "";

    const card = document.createElement("div");
    card.className = "ssg-overview-card";
    card.style.gridColumn = "1 / -1";
    card.innerHTML = `
        <div class="ssg-overview-card-title"><span>🎯</span><span>Face Detector & Crop Geometry</span></div>
        <div class="ssg-overview-card-body" style="display:grid;grid-template-columns:1fr 1fr;gap:8px 20px;align-items:center;">
            <div style="grid-column:1 / -1;display:flex;flex-direction:column;gap:4px;">
                <div class="ssg-deck-row" style="justify-content:space-between;">
                    <label>YOLO Model:</label>
                    <select id="cat_w_yolo_model" class="ssg-deck-input-text" style="max-width:320px;">
                        ${yoloOpts.map(v => `<option value="${escapeHtml(v)}" ${curYoloVal === String(v) ? "selected" : ""}>${v === "AUTO" ? "⚡ Auto (Anime / Realism Sniffer)" : escapeHtml(v)}</option>`).join("")}
                    </select>
                </div>
                <div id="cat_w_yolo_auto_status" style="font-family:monospace;font-size:10px;color:${AW_CYAN};display:${autoBadgeText ? "block" : "none"};">${escapeHtml(autoBadgeText)}</div>
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>Max Faces (1–10):</label>
                <input id="cat_w_max_faces" type="number" min="1" max="10" step="1" class="ssg-deck-input-text" style="width:90px;" value="${getW("max_faces")?.value ?? 4}">
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>Face Order:</label>
                <select id="cat_w_face_order" class="ssg-deck-input-text" style="max-width:170px;">
                    ${faceOrderOpts.map(v => `<option value="${v}" ${String(faceOrderW?.value) === String(v) ? "selected" : ""}>${v}</option>`).join("")}
                </select>
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>Guide Size (256–2048):</label>
                <input id="cat_w_guide_size" type="number" min="256" max="2048" step="64" class="ssg-deck-input-text" style="width:90px;" value="${getW("guide_size")?.value ?? 1024}">
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>BBox Crop Factor (1.0–6.0):</label>
                <input id="cat_w_bbox_crop_factor" type="number" min="1.0" max="6.0" step="0.1" class="ssg-deck-input-text" style="width:90px;" value="${getW("bbox_crop_factor")?.value ?? 2.8}">
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>BBox Dilation (0–64):</label>
                <input id="cat_w_bbox_dilation" type="number" min="0" max="64" step="1" class="ssg-deck-input-text" style="width:90px;" value="${getW("bbox_dilation")?.value ?? 8}">
            </div>
            <div class="ssg-deck-row" style="justify-content:space-between;">
                <label>Feather (0–64 px):</label>
                <input id="cat_w_feather" type="number" min="0" max="64" step="1" class="ssg-deck-input-text" style="width:90px;" value="${getW("feather")?.value ?? 24}">
            </div>
        </div>
    `;
    const autoStatusEl = card.querySelector("#cat_w_yolo_auto_status");
    card.querySelector("#cat_w_yolo_model").addEventListener("change", (e) => {
        const nextVal = e.target.value;
        const st = state || getNormalizedState(node);
        st.face_model_explicit = true;
        st.face_auto_arch_route = (String(nextVal).toUpperCase() === "AUTO");
        node._ssgUserEditedDefaults = true;
        setW("yolo_model", nextVal);
        compilePromptsAndCommit(node, st, isDiT);
        saveCatfishinModuleDefaults(node, st, true);
        if (autoStatusEl) {
            const rInfo = resolveAutoDetectorTarget("face", nextVal, node, st, node._ssgCachedInstalledYolos || null);
            autoStatusEl.textContent = rInfo.isAuto ? `AUTO → ${rInfo.resolvedModel} [${rInfo.familyTag}]` : "";
            autoStatusEl.style.display = rInfo.isAuto ? "block" : "none";
        }
        updateSidebarBadges();
    });
    card.querySelector("#cat_w_max_faces").addEventListener("input", (e) => { const v = parseInt(e.target.value, 10); if (Number.isFinite(v)) setW("max_faces", Math.max(1, Math.min(10, v))); });
    card.querySelector("#cat_w_face_order").addEventListener("change", (e) => setW("face_order", e.target.value));
    card.querySelector("#cat_w_guide_size").addEventListener("input", (e) => { const v = parseInt(e.target.value, 10); if (Number.isFinite(v)) setW("guide_size", Math.max(256, Math.min(2048, v))); });
    card.querySelector("#cat_w_bbox_crop_factor").addEventListener("input", (e) => { const v = parseFloat(e.target.value); if (Number.isFinite(v)) setW("bbox_crop_factor", Math.max(1.0, Math.min(6.0, v))); });
    card.querySelector("#cat_w_bbox_dilation").addEventListener("input", (e) => { const v = parseInt(e.target.value, 10); if (Number.isFinite(v)) setW("bbox_dilation", Math.max(0, Math.min(64, v))); });
    card.querySelector("#cat_w_feather").addEventListener("input", (e) => { const v = parseInt(e.target.value, 10); if (Number.isFinite(v)) setW("feather", Math.max(0, Math.min(64, v))); });
    return card;
}

function renderOverviewTab(ctx) {
    const {
        node,
        state,
        mainStage,
        isSymbiosisActiveOnLane,
        updateSidebarBadges,
        refreshLiveMonitors,
        setLiveMonitors,
        setRefreshDetailerLoraCard
    } = ctx;

    const grid = document.createElement("div");
    grid.className = "ssg-overview-2col-grid";

    // Row 1: Left - "📡 Telemetry & Architecture"
    const teleCard = document.createElement("div");
    teleCard.className = "ssg-overview-card";
    teleCard.innerHTML = `
        <div class="ssg-overview-card-title"><span>📡</span><span>Telemetry & Architecture</span></div>
        <div class="ssg-overview-card-body">
            <div><strong>Target Architecture:</strong> ${ctx.eff.arch}</div>
            <div><strong>Conditioning Dialect:</strong> ${ctx.isDiT ? "Natural Prose (DiT Normalized)" : "Danbooru / CLIP Standard"}</div>
            <div><strong>Hardware Vault:</strong> Active Bank [${state.active_slot}]</div>
            <div><strong>Lip Service Expression Link:</strong> ${state.injected_expression ? `<span style="color:${AW_EMERALD}">${escapeHtml(state.injected_expression)}</span>` : "Listening on Bus..."}</div>
            <div><strong>Symbiosis Highway:</strong> ${isSymbiosisActiveOnLane() ? `<span style="color:${AW_EMERALD}">ENGAGED</span>` : "STANDALONE"} <span style="color:#64748B;">(Micro-Exp: ${resolveCatfishinMicroExpMode(state, isSymbiosisActiveOnLane()).toUpperCase()})</span></div>
        </div>
    `;
    grid.appendChild(teleCard);

    // Row 1: Right - "📐 Slim Chassis & Pipeline"
    const canvasCard = document.createElement("div");
    canvasCard.className = "ssg-overview-card";
    canvasCard.innerHTML = `
        <div class="ssg-overview-card-title"><span>📐</span><span>Slim Chassis & Pipeline</span></div>
        <div class="ssg-overview-card-body">
            <div><strong>Node Face Controls:</strong> 7 clean On/Off toggles (Face, Eyes, Hands, Feet, Hair, Clothing, Anatomy).</div>
            <div><strong>Sampler &amp; Seed:</strong> Live on the node face (<code>steps</code>, <code>cfg</code>, <code>sampler_name</code>, <code>scheduler</code>, <code>denoise</code>; <code>seed</code> &amp; <code>control_after_generate</code> auto-show when <code>seed_in</code> is unwired).</div>
            <div><strong>Detector &amp; Geometry:</strong> All 7 face detector and crop geometry controls are edited directly below in this modal.</div>
            <div><strong>Dynamic LoRAs:</strong> Per-crop regional isolation with zero canvas bleed.</div>
            <div><strong>v-Prediction Parity:</strong> Automatic NoobAI / RouWei <code>v_prediction + ztsnr</code> model sampling patcher on bus.</div>
        </div>
    `;
    grid.appendChild(canvasCard);

    // Row 2: Full-width Face Detector & Crop Geometry Controls
    grid.appendChild(buildCatfishinDetectorCard(node, updateSidebarBadges, state, ctx.isDiT));

    // Row 3: Left - "⚡ Live Compiled Positive"
    const livePosCard = document.createElement("div");
    livePosCard.className = "ssg-overview-card";
    livePosCard.innerHTML = `<div class="ssg-overview-card-title"><span>⚡</span><span>Live Compiled Positive</span></div>`;
    const livePosEl = document.createElement("div");
    livePosEl.className = "ssg-live-monitor-text-card";
    livePosCard.appendChild(livePosEl);
    grid.appendChild(livePosCard);

    // Row 2: Right - "⚡ Live Compiled Negative"
    const liveNegCard = document.createElement("div");
    liveNegCard.className = "ssg-overview-card";
    liveNegCard.innerHTML = `<div class="ssg-overview-card-title"><span>⚡</span><span>Live Compiled Negative</span></div>`;
    const liveNegEl = document.createElement("div");
    liveNegEl.className = "ssg-live-monitor-text-card";
    liveNegCard.appendChild(liveNegEl);
    grid.appendChild(liveNegCard);

    setLiveMonitors(livePosEl, liveNegEl);

    // Row 3: Left - "✍️ Positive Append"
    const posAppendCard = document.createElement("div");
    posAppendCard.className = "ssg-overview-card";
    posAppendCard.innerHTML = `<div class="ssg-overview-card-title"><span>✍️</span><span>Positive Append</span></div>`;
    const posArea = document.createElement("textarea");
    posArea.className = "ssg-append-textarea-card";
    posArea.placeholder = "Enter custom tokens appended directly to face inpainter...";
    posArea.value = state.custom_positive || "";
    posArea.addEventListener("input", (e) => {
        state.custom_positive = e.target.value;
        captureCurrentToActiveSlot(node, state);
        compilePromptsAndCommit(node, state, ctx.isDiT);
        refreshLiveMonitors();
    });
    posAppendCard.appendChild(posArea);
    grid.appendChild(posAppendCard);

    // Row 3: Right - "✍️ Negative Append"
    const negAppendCard = document.createElement("div");
    negAppendCard.className = "ssg-overview-card";
    negAppendCard.innerHTML = `<div class="ssg-overview-card-title"><span>✍️</span><span>Negative Append</span></div>`;
    const negArea = document.createElement("textarea");
    negArea.className = "ssg-append-textarea-card";
    negArea.placeholder = "Enter negative tokens appended directly to face suppression...";
    negArea.value = state.custom_negative || "";
    negArea.addEventListener("input", (e) => {
        state.custom_negative = e.target.value;
        captureCurrentToActiveSlot(node, state);
        compilePromptsAndCommit(node, state, ctx.isDiT);
        refreshLiveMonitors();
    });
    negAppendCard.appendChild(negArea);
    grid.appendChild(negAppendCard);

    mainStage.appendChild(grid);

    // Row 3.5: Expanding Active Detailer LoRA Stack Card (synced via Bus Lane)
    const detailerCardHost = document.createElement("div");
    detailerCardHost.style.marginTop = "12px";
    mainStage.appendChild(detailerCardHost);

    const refreshCard = () => {
        renderDetailerLoraStackCard(detailerCardHost, node, () => {
            compilePromptsAndCommit(node, getNormalizedState(node), ctx.isDiT);
            refreshCard();
            refreshLiveMonitors();
        });
    };
    setRefreshDetailerLoraCard(refreshCard);
    refreshCard();

    // Row 4: Persistent Module Defaults Card
    const defCard = document.createElement("div");
    defCard.className = "ssg-overview-card";
    defCard.style.marginTop = "12px";
    const defHdr = document.createElement("div");
    defHdr.className = "ssg-overview-card-title";
    defHdr.style.justifyContent = "space-between";
    defHdr.innerHTML = `<span>🧭 Persistent Module Defaults</span>`;
    const clearDefBtn = document.createElement("button");
    clearDefBtn.textContent = "↺ Clear Saved Defaults";
    clearDefBtn.style.cssText = "background: rgba(245, 158, 11, 0.15); border: 1px solid #F59E0B; color: #FBBF24; font-family: monospace; font-size: 10px; font-weight: 700; padding: 3px 10px; border-radius: 4px; cursor: pointer;";
    clearDefBtn.addEventListener("click", async () => {
        clearDefBtn.disabled = true;
        await clearCatfishinModuleDefaults(node, state);
        captureCurrentToActiveSlot(node, state);
        compilePromptsAndCommit(node, state, ctx.isDiT);
        updateSidebarBadges();
        clearDefBtn.textContent = "✔ Defaults Cleared";
        clearDefBtn.style.borderColor = AW_EMERALD;
        clearDefBtn.style.color = AW_EMERALD;
        setTimeout(() => {
            clearDefBtn.disabled = false;
            clearDefBtn.textContent = "↺ Clear Saved Defaults";
            clearDefBtn.style.borderColor = "#F59E0B";
            clearDefBtn.style.color = "#FBBF24";
        }, 1800);
    });
    defHdr.appendChild(clearDefBtn);
    defCard.appendChild(defHdr);

    const defBody = document.createElement("div");
    defBody.className = "ssg-overview-card-body";
    defBody.innerHTML = `
        <div>Your adjusted YOLO detector weights (face + 6 modular detailers) and non-model-dependent geometry/traversal settings (<code>max_faces</code>, <code>face_order</code>, <code>guide_size</code>, <code>bbox_crop_factor</code>, <code>bbox_dilation</code>, <code>feather</code>) are saved automatically in <code>user/ssg_suite/telemetry/module_defaults.json</code> and carried forward as defaults into new workflows.</div>
    `;
    defCard.appendChild(defBody);
    mainStage.appendChild(defCard);

    refreshLiveMonitors();
}

function renderSalonTab(ctx) {
    const { node, state, mainStage, updateSidebarBadges, renderPaneContent } = ctx;
    const stage = document.createElement("div");
    stage.className = "ssg-salon-3col-stage";

    const col1 = document.createElement("div");
    col1.className = "ssg-salon-column";
    const col2 = document.createElement("div");
    col2.className = "ssg-salon-column";
    const col3 = document.createElement("div");
    col3.className = "ssg-salon-column";

    const deck = node._salonDeck;
    const slState = state.salon_state;

    if (deck && Array.isArray(deck.stations)) {
        deck.stations.forEach(st => {
            const card = document.createElement("div");
            card.className = "ssg-salon-station-card";

            const hdr = document.createElement("div");
            hdr.className = "ssg-salon-station-header";
            hdr.innerHTML = `<span>${st.station_label}</span>`;

            const clrBtn = document.createElement("button");
            clrBtn.textContent = "Clear";
            clrBtn.style.cssText = "font-size:9px; padding:2px 6px; background:rgba(239,68,68,0.15); border:1px solid #EF4444; color:#EF4444; border-radius:3px; cursor:pointer;";
            clrBtn.onclick = (e) => {
                e.stopPropagation();
                if (st.station_id === "station_eyeliner") slState.eyeliner = { style: null, color: null, finish: null };
                else if (st.station_id === "station_eyeshadow") slState.eyeshadow = { style: null, color: null, finish: null };
                else if (st.station_id === "station_blush") slState.blush = { style: null, color: null, finish: null };
                else if (st.station_id === "station_lipstick") slState.lipstick = { style: null, color: null, finish: null };
                else if (st.station_id === "station_canvas_complexion") slState.complexion = null;
                else if (st.station_id === "station_accents_addons") slState.accents = [];
                else if (st.station_id === "station_facial_piercings") slState.piercings = [];
                else if (st.station_id === "station_facepaint_tattoos" || st.station_id === "station_full_visages") slState.visages = [];
                captureCurrentToActiveSlot(node, state);
                compilePromptsAndCommit(node, state, ctx.isDiT);
                updateSidebarBadges();
                renderPaneContent("catfish_02_salon");
            };
            hdr.appendChild(clrBtn);
            card.appendChild(hdr);

            // Core Stations (Styles + Palette + Finish Dropdown)
            if (st.styles) {
                const stKey = st.station_id.replace("station_", "");
                const curSt = slState[stKey] || { style: null, color: null, finish: null };

                const sGrid = document.createElement("div");
                sGrid.className = "ssg-salon-styles-grid";
                st.styles.forEach(s => {
                    const btn = document.createElement("button");
                    btn.className = `ssg-salon-style-chip ${curSt.style === s.style_id ? "active" : ""}`;
                    btn.textContent = s.label;
                    btn.onclick = (e) => {
                        e.stopPropagation();
                        curSt.style = (curSt.style === s.style_id) ? null : s.style_id;
                        slState[stKey] = curSt;
                        captureCurrentToActiveSlot(node, state);
                        compilePromptsAndCommit(node, state, ctx.isDiT);
                        updateSidebarBadges();
                        renderPaneContent("catfish_02_salon");
                    };
                    sGrid.appendChild(btn);
                });
                card.appendChild(sGrid);

                if (st.palette) {
                    const pLabel = document.createElement("div");
                    pLabel.className = "ssg-palette-header";
                    pLabel.textContent = "Color Palette (2 Rows)";
                    card.appendChild(pLabel);

                    const pGrid = document.createElement("div");
                    pGrid.className = "ssg-palette-swatch-grid";
                    st.palette.forEach(c => {
                        const sw = document.createElement("div");
                        sw.className = `ssg-palette-swatch ${curSt.color === c.id ? "active" : ""}`;
                        sw.style.backgroundColor = c.hex;
                        sw.title = c.label;
                        sw.onclick = (e) => {
                            e.stopPropagation();
                            curSt.color = (curSt.color === c.id) ? null : c.id;
                            slState[stKey] = curSt;
                            captureCurrentToActiveSlot(node, state);
                            compilePromptsAndCommit(node, state, ctx.isDiT);
                            updateSidebarBadges();
                            renderPaneContent("catfish_02_salon");
                        };
                        pGrid.appendChild(sw);
                    });
                    card.appendChild(pGrid);
                }

                if (st.finishes) {
                    const fSelect = document.createElement("select");
                    fSelect.className = "ssg-finish-select";
                    const defOpt = document.createElement("option");
                    defOpt.value = "";
                    defOpt.textContent = "-- Default Finish --";
                    fSelect.appendChild(defOpt);

                    st.finishes.forEach(f => {
                        const opt = document.createElement("option");
                        opt.value = f.id;
                        opt.textContent = f.label;
                        if (curSt.finish === f.id) opt.selected = true;
                        fSelect.appendChild(opt);
                    });

                    fSelect.onchange = (e) => {
                        curSt.finish = e.target.value || null;
                        slState[stKey] = curSt;
                        captureCurrentToActiveSlot(node, state);
                        compilePromptsAndCommit(node, state, ctx.isDiT);
                        updateSidebarBadges();
                    };
                    card.appendChild(fSelect);
                }
            }

            // Multi-Cards (Complexion, Accents, Piercings, Visages)
            if (st.cards) {
                const cGrid = document.createElement("div");
                cGrid.className = "ssg-salon-styles-grid";
                st.cards.forEach(c => {
                    const btn = document.createElement("button");
                    let isActive = false;
                    if (st.station_id === "station_canvas_complexion") {
                        isActive = (slState.complexion === c.card_id);
                    } else if (st.station_id === "station_accents_addons") {
                        isActive = (slState.accents || []).includes(c.card_id);
                    } else if (st.station_id === "station_facial_piercings") {
                        isActive = (slState.piercings || []).includes(c.card_id);
                    } else if (st.station_id === "station_facepaint_tattoos" || st.station_id === "station_full_visages") {
                        isActive = (slState.visages || []).includes(c.card_id);
                    }

                    btn.className = `ssg-salon-style-chip ${isActive ? "active" : ""}`;
                    btn.textContent = c.label;
                    btn.onclick = (e) => {
                        e.stopPropagation();
                        if (st.station_id === "station_canvas_complexion") {
                            slState.complexion = (slState.complexion === c.card_id) ? null : c.card_id;
                        } else if (st.station_id === "station_accents_addons") {
                            slState.accents = slState.accents || [];
                            const idx = slState.accents.indexOf(c.card_id);
                            if (idx >= 0) slState.accents.splice(idx, 1);
                            else slState.accents.push(c.card_id);
                        } else if (st.station_id === "station_facial_piercings") {
                            slState.piercings = slState.piercings || [];
                            const idx = slState.piercings.indexOf(c.card_id);
                            if (idx >= 0) slState.piercings.splice(idx, 1);
                            else slState.piercings.push(c.card_id);
                        } else if (st.station_id === "station_facepaint_tattoos" || st.station_id === "station_full_visages") {
                            slState.visages = slState.visages || [];
                            const idx = slState.visages.indexOf(c.card_id);
                            if (idx >= 0) slState.visages.splice(idx, 1);
                            else slState.visages.push(c.card_id);
                        }
                        captureCurrentToActiveSlot(node, state);
                        compilePromptsAndCommit(node, state, ctx.isDiT);
                        updateSidebarBadges();
                        renderPaneContent("catfish_02_salon");
                    };
                    cGrid.appendChild(btn);
                });
                card.appendChild(cGrid);
            }

            if (st.column === 1) col1.appendChild(card);
            else if (st.column === 2) col2.appendChild(card);
            else col3.appendChild(card);
        });
    }

    stage.appendChild(col1);
    stage.appendChild(col2);
    stage.appendChild(col3);
    mainStage.appendChild(stage);
}

function activateIrisPigment(node, state, cardId) {
    const activePigments = Array.from(node.chipEngine.selections.keys()).filter(id => {
        const it = node.chipEngine.cardLookup.get(id);
        return it?.section?.section_id === "iris_master_pigments";
    });

    if (activePigments.length === 0) {
        node.chipEngine.selections.set(cardId, new Set([0]));
        state.optics_eye_map[cardId] = "BOTH";
    } else if (activePigments.length === 1) {
        const firstId = activePigments[0];
        state.optics_eye_map[firstId] = "LEFT";
        node.chipEngine.selections.set(cardId, new Set([0]));
        state.optics_eye_map[cardId] = "RIGHT";
    } else {
        const oldest = activePigments[0];
        node.chipEngine.selections.delete(oldest);
        delete state.optics_eye_map[oldest];

        const remaining = activePigments[1];
        state.optics_eye_map[remaining] = "LEFT";
        node.chipEngine.selections.set(cardId, new Set([0]));
        state.optics_eye_map[cardId] = "RIGHT";
    }
}

function renderChipDeckTab(ctx, paneId) {
    const { node, state, mainStage, updateSidebarBadges, refreshLiveMonitors, renderPaneContent, isSymbiosisActiveOnLane } = ctx;
    const deck = node.chipEngine.decks.get(paneId);
    const isMicroDeck = (paneId === "catfish_03_micro_exp" || paneId === "catfish_05_micro_exp");
    const isSymbiosis = Boolean(isSymbiosisActiveOnLane?.());
    const microMode = isMicroDeck ? resolveCatfishinMicroExpMode(state, isSymbiosis) : "manual";
    const isMicroAuto = isMicroDeck && (microMode === "auto");

    if (isMicroDeck) {
        const hdrBar = document.createElement("div");
        hdrBar.className = "ssg-micro-exp-header";

        const infoCol = document.createElement("div");
        infoCol.className = "ssg-micro-exp-header-info";

        const titleEl = document.createElement("div");
        titleEl.className = "ssg-micro-exp-header-title";
        titleEl.innerHTML = isMicroAuto
            ? `⚡ MICRO-EXPRESSIONS: <span style="color:${AW_EMERALD}">AUTO</span>`
            : `✋ MICRO-EXPRESSIONS: <span style="color:${AW_CYAN}">MANUAL</span>`;

        const subEl = document.createElement("div");
        subEl.className = "ssg-micro-exp-header-sub";
        subEl.textContent = isMicroAuto
            ? (isSymbiosis
                ? "Following Lip Service Symbiosis macro expression (or sniffing upstream face/expression prompt tokens). Switch to Manual to override with micro chips."
                : "Sniffing face/expression tokens from upstream manual prompts. Switch to Manual to select micro-expression chips directly.")
            : "Manual override active — Catfishin' uses your selected micro-expression chips below instead of upstream Symbiosis macro expressions.";

        infoCol.appendChild(titleEl);
        infoCol.appendChild(subEl);

        const modeToggleBtn = document.createElement("button");
        modeToggleBtn.type = "button";
        modeToggleBtn.className = "ssg-micro-exp-toggle-btn";
        modeToggleBtn.textContent = isMicroAuto ? "Mode: AUTO ⇄ Manual" : "Mode: MANUAL ⇄ Auto";
        modeToggleBtn.title = isMicroAuto
            ? "Click to unlock micro-expression cards for manual selection"
            : "Click to return to Auto (Symbiosis / upstream prompt expression sniffing)";
        modeToggleBtn.style.background = isMicroAuto ? "rgba(0, 255, 102, 0.14)" : "rgba(0, 229, 255, 0.16)";
        modeToggleBtn.style.border = `1px solid ${isMicroAuto ? AW_EMERALD : AW_CYAN}`;
        modeToggleBtn.style.color = isMicroAuto ? AW_EMERALD : AW_CYAN;

        modeToggleBtn.onclick = (e) => {
            e.stopPropagation();
            state.micro_exp_mode = isMicroAuto ? "manual" : "auto";
            captureCurrentToActiveSlot(node, state);
            compilePromptsAndCommit(node, state, ctx.isDiT);
            updateSidebarBadges();
            refreshLiveMonitors?.();
            renderPaneContent(paneId);
        };

        hdrBar.appendChild(infoCol);
        hdrBar.appendChild(modeToggleBtn);
        mainStage.appendChild(hdrBar);
    }

    const stage = document.createElement("div");
    stage.className = `ssg-salon-3col-stage${isMicroAuto ? " ssg-micro-exp-auto-dimmed" : ""}`;
    if (isMicroAuto) {
        stage.setAttribute("aria-disabled", "true");
    }

    const col1 = document.createElement("div");
    col1.className = "ssg-salon-column";
    const col2 = document.createElement("div");
    col2.className = "ssg-salon-column";
    const col3 = document.createElement("div");
    col3.className = "ssg-salon-column";

    if (deck && Array.isArray(deck.sections)) {
        deck.sections.forEach(sec => {
            const secCard = document.createElement("div");
            secCard.className = "ssg-salon-station-card";

            const hdr = document.createElement("div");
            hdr.className = "ssg-salon-station-header";
            hdr.innerHTML = `<span>${sec.section_label || sec.section_id}</span>`;

            const clrBtn = document.createElement("button");
            clrBtn.textContent = "Clear";
            clrBtn.disabled = isMicroAuto;
            clrBtn.style.cssText = "font-size:9px; padding:2px 6px; background:rgba(239,68,68,0.15); border:1px solid #EF4444; color:#EF4444; border-radius:3px; cursor:pointer;";
            clrBtn.onclick = (e) => {
                e.stopPropagation();
                if (isMicroAuto) return;
                node.chipEngine.clearSection(paneId, sec.section_id);
                if (sec.section_id === "iris_master_pigments") {
                    state.optics_eye_map = {};
                }
                captureCurrentToActiveSlot(node, state);
                compilePromptsAndCommit(node, state, ctx.isDiT);
                updateSidebarBadges();
                renderPaneContent(paneId);
            };
            hdr.appendChild(clrBtn);
            secCard.appendChild(hdr);

            const cGrid = document.createElement("div");
            cGrid.className = "ssg-salon-styles-grid";

            (sec.cards || []).forEach(c => {
                const btn = document.createElement("button");
                btn.disabled = isMicroAuto;
                const isOptics = (paneId === "catfish_01_optics");
                const boxSet = node.chipEngine.selections.get(c.card_id);
                const isActive = Boolean(boxSet && boxSet.size > 0);

                btn.className = `ssg-salon-style-chip ${isActive ? "active" : ""}`;

                const labelSpan = document.createElement("span");
                labelSpan.textContent = c.label || c.card_id;
                btn.appendChild(labelSpan);

                if (isOptics && sec.section_id === "iris_master_pigments") {
                    const badge = document.createElement("div");
                    badge.className = "ssg-ocular-badge";

                    const targetMode = isActive ? (state.optics_eye_map[c.card_id] || "BOTH") : "NONE";

                    const leftDot = document.createElement("span");
                    leftDot.className = `ssg-ocular-dot ${isActive && (targetMode === "BOTH" || targetMode === "LEFT") ? "active" : ""}`;
                    leftDot.title = "Left Eye (Viewer Right)";

                    const rightDot = document.createElement("span");
                    rightDot.className = `ssg-ocular-dot ${isActive && (targetMode === "BOTH" || targetMode === "RIGHT") ? "active" : ""}`;
                    rightDot.title = "Right Eye (Viewer Left)";

                    const modeTag = document.createElement("span");
                    modeTag.className = `ssg-ocular-tag ${isActive ? "active" : ""}`;
                    modeTag.textContent = isActive ? targetMode : "";

                    badge.appendChild(leftDot);
                    badge.appendChild(rightDot);
                    if (isActive) badge.appendChild(modeTag);

                    badge.onclick = (e) => {
                        e.stopPropagation();
                        state.optics_eye_map = state.optics_eye_map || {};
                        if (!isActive) {
                            activateIrisPigment(node, state, c.card_id);
                        } else {
                            const current = state.optics_eye_map[c.card_id] || "BOTH";
                            const next = current === "BOTH" ? "LEFT" : (current === "LEFT" ? "RIGHT" : "BOTH");
                            state.optics_eye_map[c.card_id] = next;
                        }
                        captureCurrentToActiveSlot(node, state);
                        compilePromptsAndCommit(node, state, ctx.isDiT);
                        updateSidebarBadges();
                        renderPaneContent(paneId);
                    };

                    btn.appendChild(badge);
                }

                btn.onclick = (e) => {
                    e.stopPropagation();
                    if (isMicroAuto) return;
                    state.optics_eye_map = state.optics_eye_map || {};
                    if (isOptics && sec.section_id === "iris_master_pigments") {
                        if (isActive) {
                            node.chipEngine.selections.delete(c.card_id);
                            delete state.optics_eye_map[c.card_id];
                        } else {
                            activateIrisPigment(node, state, c.card_id);
                        }
                    } else {
                        node.chipEngine.toggleChip(c.card_id);
                    }
                    captureCurrentToActiveSlot(node, state);
                    compilePromptsAndCommit(node, state, ctx.isDiT);
                    updateSidebarBadges();
                    renderPaneContent(paneId);
                };

                cGrid.appendChild(btn);
            });

            secCard.appendChild(cGrid);

            if (paneId === "catfish_01_optics") {
                if (sec.section_id === "iris_master_pigments") {
                    col1.appendChild(secCard);
                } else if (sec.section_id === "sclera_morphology" || sec.section_id === "pupil_geometry") {
                    col2.appendChild(secCard);
                } else {
                    col3.appendChild(secCard);
                }
            } else {
                const countCol1 = col1.children.length;
                const countCol2 = col2.children.length;
                const countCol3 = col3.children.length;
                if (countCol1 <= countCol2 && countCol1 <= countCol3) col1.appendChild(secCard);
                else if (countCol2 <= countCol3) col2.appendChild(secCard);
                else col3.appendChild(secCard);
            }
        });
    }

    stage.appendChild(col1);
    stage.appendChild(col2);
    stage.appendChild(col3);
    mainStage.appendChild(stage);
}

export async function openSalonModal(node, initialPane = null) {
    ensureCatfishinSpecificStyles();
    await ensureExpressionMatrixLoaded();
    node.syncMatrixBaselines?.();

    const targetSocket = node.properties?.target_socket || "Unbound";
    const socketNode = getSocketNodeForChannel(targetSocket);
    let currentLane = (socketNode?.properties?.bus_lane !== undefined) ? socketNode.properties.bus_lane : 1;

    function resolveArchitecture() {
        const state = getNormalizedState(node);
        if (state.arch_override && state.arch_override !== "AUTO") {
            return { arch: normalizeArchitectureKey(state.arch_override), isOverride: true };
        }
        const highway = SSGBusEngine.getHighwaySignal(node, currentLane);
        if (highway && highway.is_bound && highway.family_key) {
            return { arch: highway.family_key, isOverride: false };
        }
        const sniffed = sniffUpstreamModel(node, targetSocket, app);
        return { arch: sniffed.arch || "sdxl_base", isOverride: false };
    }

    let eff = resolveArchitecture();
    let isDiT = isDitArchitecture(eff.arch);

    const tabControllers = {};

    function getDeckActiveCount(deckId) {
        const state = getNormalizedState(node);
        if (deckId === "extremity_repair") {
            const yoloVal = String(node.widgets?.find(w => w.name === "yolo_model")?.value ?? "").trim();
            const keys = ["face", "eyes", "hands", "feet", "hair", "clothing", "anatomy"];
            return keys.filter(k => {
                if (k === "face") return getCatfishinPassEnabled(state, "face") && yoloVal !== "None";
                return getCatfishinPassEnabled(state, k);
            }).length;
        }
        if (deckId === "catfish_02_salon") {
            const sl = state.salon_state || {};
            let count = 0;
            ["eyeliner", "eyeshadow", "blush", "lipstick"].forEach(k => {
                if (sl[k]?.style) count++;
                if (sl[k]?.color) count++;
                if (sl[k]?.finish) count++;
            });
            if (sl.complexion) count++;
            if (Array.isArray(sl.accents)) count += sl.accents.length;
            if (Array.isArray(sl.piercings)) count += sl.piercings.length;
            if (Array.isArray(sl.visages)) count += sl.visages.length;
            return count;
        }
        if (!node.chipEngine?.selections) return 0;
        let count = 0;
        for (const cardId of node.chipEngine.selections.keys()) {
            const item = node.chipEngine.cardLookup.get(cardId);
            if (item && item.deck_id === deckId) count++;
        }
        return count;
    }

    function isSymbiosisActiveOnLane() {
        const lane = socketNode?.properties?.bus_lane || currentLane || 1;
        return Boolean(window.SSG_BUS?.channels?.[lane]?.prompting?.symbiosis_active);
    }

    function updateSidebarBadges() {
        if (!tabControllers || Object.keys(tabControllers).length === 0) return;
        const isSymbiosis = isSymbiosisActiveOnLane();
        const curState = getNormalizedState(node);
        for (const [dId, ctrl] of Object.entries(tabControllers)) {
            if (!ctrl || dId === "overview") continue;
            const isMicroDeck = (dId === "catfish_03_micro_exp" || dId === "catfish_05_micro_exp");
            if (isMicroDeck) {
                const mode = resolveCatfishinMicroExpMode(curState, isSymbiosis);
                if (mode === "auto") {
                    ctrl.element.title = "Micro-Expressions: Auto (Symbiosis / upstream expression sniffing). Open tab to switch to Manual.";
                    ctrl.setBadge("AUTO");
                } else {
                    ctrl.element.title = "Micro-Expressions: Manual override active.";
                    ctrl.setBadge(getDeckActiveCount(dId));
                }
            } else {
                ctrl.element.title = "";
                ctrl.setBadge(getDeckActiveCount(dId));
            }
        }
    }

    let livePosMonitor = null;
    let liveNegMonitor = null;
    let refreshDetailerLoraCard = null;
    let refreshDetailerCards = null;
    function refreshLiveMonitors() {
        if (!livePosMonitor || !liveNegMonitor) return;
        const res = compileCatfishinPrompts(node, getNormalizedState(node), isDiT);
        livePosMonitor.textContent = res.pos || "(Empty Signal - No Active Positive Tokens)";
        liveNegMonitor.textContent = res.neg || "(Empty Signal - No Active Negative Tokens)";
    }

    const onModalBusUpdate = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (e?.type === "ssg:bus_lane_updated" && e?.detail?.source === "catfishin") return;
        currentLane = resolveNodeBusLane(node);
        eff = resolveArchitecture();
        isDiT = isDitArchitecture(eff.arch);
        if (typeof refreshDetailerLoraCard === "function") {
            refreshDetailerLoraCard();
        }
        if (typeof refreshDetailerCards === "function") {
            refreshDetailerCards();
        }
        refreshLiveMonitors();
        updateSidebarBadges();
        const curPane = getNormalizedState(node)?.active_pane;
        if (curPane === "catfish_03_micro_exp" || curPane === "catfish_05_micro_exp") {
            renderPaneContent(curPane);
        }
    };
    window.addEventListener("ssg:bus_lane_updated", onModalBusUpdate);
    window.addEventListener("ssg:bus_lane_flushed", onModalBusUpdate);
    window.addEventListener("ssg:network_updated", onModalBusUpdate);
    window.addEventListener("ssg:socket_lane_changed", onModalBusUpdate);

    // Initial Chip Engine Setup (TDZ-Safe)
    if (!node.chipEngine) {
        node.chipEngine = new SSGChipEngine({
            scope: "catfish",
            nsfwEnabled: true,
            onStateChange: () => {
                const s = getNormalizedState(node);
                captureCurrentToActiveSlot(node, s);
                compilePromptsAndCommit(node, s, isDiT);
                updateSidebarBadges();
                refreshLiveMonitors();
            }
        });
        await node.loadStockDecks();
    } else {
        node.chipEngine.onStateChange = () => {
            const s = getNormalizedState(node);
            captureCurrentToActiveSlot(node, s);
            compilePromptsAndCommit(node, s, isDiT);
            updateSidebarBadges();
            refreshLiveMonitors();
        };
    }

    const state = getNormalizedState(node);
    captureCurrentToActiveSlot(node, state);

    const spec = getTaxonomySpec(eff.arch);
    const cleanArch = (spec?.display_name || eff.arch).replace(/[\[\]]/g, "").trim().toUpperCase();

    const chassis = createStandardChassis({
        moduleName: "SSG CATFISHIN'",
        manualId: "catfishin",
        manualTitle: "Catfishin'",
        busLane: currentLane,
        modelFamily: cleanArch,
        showNav: true,
        hostNode: node,
        onClose: () => {
            window.removeEventListener("ssg:bus_lane_updated", onModalBusUpdate);
            window.removeEventListener("ssg:bus_lane_flushed", onModalBusUpdate);
            window.removeEventListener("ssg:network_updated", onModalBusUpdate);
            window.removeEventListener("ssg:socket_lane_changed", onModalBusUpdate);
            node._onFaceToggleChangedInModal = null;
            captureCurrentToActiveSlot(node, state);
            compilePromptsAndCommit(node, state, isDiT);
            node.syncFaceTogglesFromState?.();
            if (node._ssgUserEditedDefaults) {
                saveCatfishinModuleDefaults(node, state, true);
            }
        },
        onReset: () => {
            executeCatfishinModalReset(state.active_pane || "overview");
        },
        onMatrixReset: () => executeCatfishinMasterReset(state.active_pane || "overview"),
        matrixResetDescription: () => {
            const highway = SSGBusEngine.getHighwaySignal(node, currentLane);
            const modelName = highway?.model_name || "";
            const labelName = modelName && modelName !== "None" ? modelName : (spec?.display_name || eff.arch);
            return `This will clear saved per-checkpoint detailer sampler memory for "${labelName}" (model_pairings.json), reset Steps/CFG/Denoise/Sampler/Scheduler to Central Model Matrix defaults, and clear active Salon & Expression selections.\n\nYour standard modal reset (↺ RESET) remains separate on the right side of the header.`;
        }
    });

    async function executeCatfishinModalReset(targetPane = "overview") {
        if (typeof node._ssgFactoryReset === "function") {
            await node._ssgFactoryReset();
            Object.assign(state, getNormalizedState(node));
            updateSidebarBadges();
            renderPaneContent(targetPane);
            return;
        }
        node._ssgHydratingDefaults = true;
        try {
            if (node.chipEngine) node.chipEngine.selections.clear();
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
            node._ssgUserEditedDefaults = false;
            node._ssgUserEditedFeather = false;
            node._activeModelSignature = null;
            resetSeedWidgets(node, app);
            sanitizeCatfishinWidgetValues(node);
            captureCurrentToActiveSlot(node, state);
            compilePromptsAndCommit(node, state, isDiT);
            node.syncFaceTogglesFromState?.();
            node.syncSeedLock?.();
            node.updateStatusBanner?.();
            node.setDirtyCanvas?.(true, true);
            updateSidebarBadges();
            renderPaneContent(targetPane);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    }

    async function executeCatfishinMasterReset(targetPane = "overview") {
        const highway = SSGBusEngine.getHighwaySignal(node, currentLane);
        const modelName = highway?.model_name || "";

        if (modelName && modelName !== "None") {
            try {
                await fetch("/ssg/catfishin/sampler_memory/reset", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ model_name: modelName })
                });
            } catch (_) {}
        }

        if (node.chipEngine) node.chipEngine.selections.clear();
        state.micro_exp_mode = null;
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
        captureCurrentToActiveSlot(node, state);
        compilePromptsAndCommit(node, state, isDiT);

        node._ssgUserEditedFeather = false;
        node._activeModelSignature = null;
        if (typeof node.syncMatrixBaselines === "function") {
            node.syncMatrixBaselines();
        }
        updateSidebarBadges();
        renderPaneContent(targetPane);
    }

    const { centerBay, rightRail, mainStage, createTab } = chassis;

    const bankCockpit = createStackBankCockpit({
        moduleType: "catfishin",
        state: state,
        onSlotSwitch: (slotKey) => {
            captureCurrentToActiveSlot(node, state);
            applySlotToState(node, state, slotKey);
            compilePromptsAndCommit(node, state, isDiT);
            updateSidebarBadges();
            renderPaneContent(state.active_pane || "overview");
        },
        onStateChange: (slotKey, action) => {
            if (action === "load" || action === "empty") applySlotToState(node, state, slotKey);
            compilePromptsAndCommit(node, state, isDiT);
            updateSidebarBadges();
            renderPaneContent(state.active_pane || "overview");
        },
        checkSlotHasData: (slot) => {
            const hasChips = slot?.chip_state?.selections && slot.chip_state.selections.length > 0;
            const hasSalon = slot?.salon_state && Object.values(slot.salon_state).some(v => Array.isArray(v) ? v.length > 0 : Boolean(v));
            return Boolean(hasChips || hasSalon || slot?.custom_positive || slot?.custom_negative);
        },
        getEmptySlotPayload: (slotKey) => getEmptyBankPayload(slotKey),
        getTargetArch: () => eff.arch
    });
    centerBay.appendChild(bankCockpit.element);

    const bypassWidget = node.widgets?.find(w => w.name === "bypass");
    const bypassBtn = document.createElement("button");
    function updateBypassBtnUI() {
        const isBypassed = !!bypassWidget?.value || isNodeHardBypassed(node);
        bypassBtn.className = `ssg-title-bypass-btn ${isBypassed ? "bypassed" : "active"}`;
        bypassBtn.innerHTML = isBypassed ? `<span>⚠</span><span>BYPASS</span>` : `<span>⚡</span><span>ACTIVE</span>`;
    }
    bypassBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const nextBypass = !(!!bypassWidget?.value || isNodeHardBypassed(node));
        if (bypassWidget) {
            bypassWidget.value = nextBypass;
            if (bypassWidget.callback) bypassWidget.callback(bypassWidget.value);
        }
        if (!nextBypass) {
            clearHardBypassState(node);
        }
        updateBypassBtnUI();
        if (typeof window.SSG_updateHUDState === "function") {
            window.SSG_updateHUDState(app);
        }
        node.setDirtyCanvas(true, true);
    });
    updateBypassBtnUI();
    rightRail.appendChild(bypassBtn);

    mainStage.innerHTML = "";
    mainStage.style.overflowY = "auto";
    mainStage.style.padding = "14px";

    const ctx = {
        node,
        state,
        mainStage,
        get isDiT() { return isDiT; },
        get eff() { return eff; },
        get currentLane() { return currentLane; },
        isSymbiosisActiveOnLane,
        updateSidebarBadges,
        refreshLiveMonitors,
        renderPaneContent,
        setLiveMonitors: (posEl, negEl) => {
            livePosMonitor = posEl;
            liveNegMonitor = negEl;
        },
        setRefreshDetailerLoraCard: (fn) => {
            refreshDetailerLoraCard = fn;
        },
        setRefreshDetailerCards: (fn) => {
            refreshDetailerCards = fn;
        }
    };

    function renderPaneContent(paneId) {
        state.active_pane = paneId;
        mainStage.innerHTML = "";
        livePosMonitor = null;
        liveNegMonitor = null;
        refreshDetailerLoraCard = null;
        refreshDetailerCards = null;

        Object.keys(tabControllers).forEach(id => {
            tabControllers[id].element.classList.toggle("active", id === paneId);
        });

        if (paneId === "extremity_repair") {
            renderDetailersTab(ctx);
        } else if (paneId === "overview") {
            renderOverviewTab(ctx);
        } else if (paneId === "catfish_02_salon") {
            renderSalonTab(ctx);
        } else if (node.chipEngine?.decks.has(paneId)) {
            renderChipDeckTab(ctx, paneId);
        }
    }

    // Tab 1: Overview
    const overviewTab = createTab("overview", "Overview", "📊", null);
    if (overviewTab) {
        tabControllers["overview"] = overviewTab;
        overviewTab.element.addEventListener("click", () => renderPaneContent("overview"));
    }

    // Tab 2: Salon
    const salonTab = createTab("catfish_02_salon", "Salon", "💄", getDeckActiveCount("catfish_02_salon"));
    if (salonTab) {
        tabControllers["catfish_02_salon"] = salonTab;
        salonTab.element.addEventListener("click", () => renderPaneContent("catfish_02_salon"));
    }

    // Dynamic Decks
    if (node.chipEngine) {
        for (const [deckId, deck] of node.chipEngine.decks.entries()) {
            if (deckId === "catfish_02_salon") continue;
            const label = deck.tab_label || deck.name || deckId;
            const count = getDeckActiveCount(deckId);
            const tab = createTab(deckId, label, "✨", count);
            if (tab) {
                tabControllers[deckId] = tab;
                tab.element.addEventListener("click", () => renderPaneContent(deckId));
            }
        }
    }

    // Unified Detailers Tab
    const extremityTab = createTab("extremity_repair", "Detailers", "🛠️", getDeckActiveCount("extremity_repair"));
    if (extremityTab) {
        tabControllers["extremity_repair"] = extremityTab;
        extremityTab.element.addEventListener("click", () => renderPaneContent("extremity_repair"));
    }

    node._onFaceToggleChangedInModal = (passKey, enabled) => {
        setCatfishinPassEnabled(state, passKey, enabled);
        const cb = mainStage.querySelector(`#ext_${passKey}_enabled`);
        if (cb && cb.checked !== Boolean(enabled)) {
            cb.checked = Boolean(enabled);
        }
        updateSidebarBadges();
    };

    updateSidebarBadges();
    renderPaneContent(initialPane || state.active_pane || "overview");
}
