// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_model_audition.js
// Status: Standalone 380px Wireless Bake-Off Deck & Full-Screen Alienware
//         3-Band Cull/Quarantine DOM Modal (Zero BRB Coupling)
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    CHASSIS_WIDTH_DECK,
    ensureAlienwareModalStyles,
    applyLiteGraphGuard,
    suppressDomManifest,
    openManualViewer
} from "./ssg_module_ui.js";
import {
    mountFolderTreeSelector,
    collectFolderTreePaths,
    openGlobalAssetTreeExplorer,
    fetchGlobalAssetPreviewMeta
} from "./engines/ssg_tree_explorer.js";
import { resolveModelVariantBadge, getTaxonomySpec } from "./ssg_bus.js";

const AW_CYAN = "#00E1FF";
const AW_EMERALD = "#00FF88";
const AW_AMBER = "#F59E0B";
const AW_RED = "#FF3B5C";
const STYLE_ID = "ssg-model-audition-styles";
const AUDITION_NODE_WIDTH = CHASSIS_WIDTH_DECK;
const AUDITION_NODE_HEIGHT = 260;
const HOVER_PREVIEW_DELAY_MS = 475;

const CURATED_SEED_BANK = [420691337, 104857623, 738492015, 294718362, 885124903];

const PRESETS_BY_MODE = {
    sfw: [
        { id: "sfw_cyberpunk_street", label: "Cyberpunk Rain Street", summary: "Neon rain-slicked street, detailed techwear, colorful reflections." },
        { id: "sfw_alpine_meadow", label: "Sunlit Alpine Meadow", summary: "Sunlit alpine meadow daylight, breeze-blown hair, mountain valley." },
        { id: "sfw_royal_courtyard", label: "Royal Stone Courtyard", summary: "Ornate stone courtyard & archway, golden rim light, intricate fabric." }
    ],
    nsfw: [
        { id: "nsfw_hot_spring", label: "Open-Air Hot Spring", summary: "Completely nude on rock pool edge, legs in water, head towel, mountain onsen." },
        { id: "nsfw_solo_explicit", label: "Solo Explicit Anatomy", summary: "Explicit solo full-body anatomical & pose benchmark, crisp bedroom lighting." },
        { id: "nsfw_neon_boudoir", label: "Neon Cyberpunk Boudoir", summary: "Moody cyberpunk neon suite, completely nude, magenta/cyan rim light on wet skin." }
    ]
};

const MEDIA_BANDS = [
    { key: "raw", prefix: "00_raw", label: "None (Raw)", short: "Raw", title: "00 • NONE (RAW AS-IS)" },
    { key: "photo", prefix: "01_photo", label: "Photorealism", short: "Photo", title: "01 • PHOTOREALISM" },
    { key: "3d", prefix: "02_3d", label: "3D CGI", short: "3D CGI", title: "02 • 3D CGI" },
    { key: "anime", prefix: "03_anime", label: "Anime", short: "Anime", title: "03 • ANIME" }
];

const _store = {
    models: [],
    folders: [],
    families: [],
    loras: ["None"],
    selectedModels: new Set(),
    expandedModelFolders: new Set(),
    selectedMedia: new Set(["photo", "3d", "anime"]),
    activeFolderFilter: "ALL",
    activeFamilyFilter: "ALL",
    searchQuery: "",
    nsfwEnabled: false,
    presetId: "sfw_cyberpunk_street",
    loraName: "None",
    loraFamily: "",
    loraFamilyLabel: "",
    loraFamilyResolvedFor: "",
    loraStrength: 1.0,
    loraStrengthSource: "default",
    loraTriggers: [],
    loraSfwTriggers: [],
    loraNsfwTriggers: [],
    seed: CURATED_SEED_BANK[0],
    seedLocked: true,
    customPositive: "",
    customNegative: "",
    previewPromptText: "",
    previewNegText: "",
    previewDialect: "",
    quarantineSet: new Set(),
    status: {
        running: false,
        stopping: false,
        status: "idle",
        session_id: "",
        completed: 0,
        total: 0,
        current_medium: "",
        current_medium_label: "",
        current_model: "",
        results: [],
        errors: [],
        sessions: []
    },
    viewingSessionId: "",
    viewingResults: [],
    loaded: false
};

let _wsHooked = false;
let _activeModalEl = null;
let _activeModalRefresh = null;
let _loraFamilyReqSeq = 0;

const FAMILY_DISPLAY_LABELS = {
    illustrious: "ILLUSTRIOUS", pony: "PONY", sdxl: "SDXL", sd15: "SD 1.5", sd2: "SD 2.x",
    sd3: "SD 3.5", flux: "FLUX.1", chroma: "CHROMA / FLUX", flux2: "FLUX.2",
    flux2_klein: "FLUX.2 KLEIN", flux3_klein: "FLUX.3 KLEIN", krea2: "KREA 2",
    z_image: "Z-IMAGE", qwen_image: "QWEN-IMAGE", lumina2: "LUMINA 2", anima: "ANIMA",
    moss_image: "MOSS-IMAGE", ernie_image: "ERNIE-IMAGE", hunyuan_dit: "HUNYUAN DiT",
    sana: "SANA", kolors: "KOLORS", auraflow: "AURAFLOW", pixart: "PIXART",
    ideogram4: "IDEOGRAM 4", newbie_image: "NEWBIE"
};

function normalizeFamilyKey(raw) {
    const low = String(raw || "").trim().toLowerCase().replace(/[\s-]+/g, "_");
    if (!low || low === "unknown" || low === "none" || low === "other" || low === "all") return "";
    if (low.includes("illustrious") || low.includes("noobai") || low.includes("noob") || low.includes("ilxl") || low.includes("illuxl") || low.includes("animagine")) return "illustrious";
    if (low.includes("pony") || low.includes("pdxl") || low.includes("autism")) return "pony";
    if (low.includes("flux3") || low.includes("flux.3") || low.includes("flux_3") || low.includes("f3_image")) return "flux3_klein";
    if (low.includes("flux2") || low.includes("flux.2") || low.includes("flux_2")) return low.includes("klein") ? "flux2_klein" : "flux2";
    if (low.includes("klein")) return "flux2_klein";
    if (low.includes("chroma") || low.includes("photonic")) return "chroma";
    if (low.includes("flux")) return "flux";
    if (low.includes("krea")) return "krea2";
    if (low.includes("z_image") || low.includes("zimage")) return "z_image";
    if (low.includes("qwen")) return "qwen_image";
    if (low.includes("lumina")) return "lumina2";
    if (low.includes("sd3") || low.includes("sd_3")) return "sd3";
    if (low.includes("sdxl") || low === "xl") return "sdxl";
    if (low.includes("sd15") || low.includes("sd_1.5") || low.includes("sd1.5") || low.includes("v1_5") || low.includes("1.5")) return "sd15";
    if (low.includes("sd2") || low.includes("sd_2") || low.includes("2.1")) return "sd2";
    if (low.includes("anima") && !low.includes("animagine") && !low.includes("animatediff") && !low.includes("animal")) return "anima";
    if (low.includes("moss")) return "moss_image";
    if (low.includes("ernie")) return "ernie_image";
    if (low.includes("hunyuan_dit") || low.includes("hunyuandit")) return "hunyuan_dit";
    if (low.includes("sana")) return "sana";
    if (low.includes("kolors")) return "kolors";
    if (low.includes("auraflow")) return "auraflow";
    if (low.includes("pixart")) return "pixart";
    if (low.includes("ideogram")) return "ideogram4";
    if (low.includes("newbie")) return "newbie_image";
    return "";
}

function formatFamilyDisplayLabel(famKey) {
    const clean = normalizeFamilyKey(famKey);
    return clean ? (FAMILY_DISPLAY_LABELS[clean] || clean.toUpperCase().replace(/_/g, " ")) : "";
}

function inferLoraFamilyFromPath(relPath) {
    const norm = String(relPath || "").replace(/\\/g, "/").trim();
    if (!norm || norm === "None") return "";
    const parts = norm.split("/").filter(Boolean);
    const dirParts = parts.slice(0, -1);
    if (dirParts.length > 0) {
        const dirJoined = dirParts.join("_").toLowerCase();
        if (dirJoined.includes("klein")) {
            return (dirJoined.includes("flux3") || dirJoined.includes("flux.3") || dirJoined.includes("flux_3") || dirJoined.includes("flux-3"))
                ? "flux3_klein"
                : "flux2_klein";
        }
        for (let i = dirParts.length - 1; i >= 0; i--) {
            const cand = normalizeFamilyKey(dirParts[i]);
            if (cand) return cand;
        }
    }
    const base = (parts[parts.length - 1] || "").replace(/\.[^/.]+$/, "");
    for (const tok of base.split(/[\s_\-.()[\]]+/).filter(Boolean)) {
        const cand = normalizeFamilyKey(tok);
        if (cand) return cand;
    }
    return "";
}

function getModelTargetLoraKey(model) {
    if (!model) return "";
    if (model.target_lora_key) {
        const norm = normalizeFamilyKey(model.target_lora_key);
        if (norm) return norm;
    }
    if (model.family_key) {
        const spec = getTaxonomySpec(model.family_key);
        const specNorm = normalizeFamilyKey(spec?.target_lora_key || model.family_key);
        if (specNorm) return specNorm;
    }
    return "";
}

function isModelCompatibleWithLoraFamily(model, loraFamilyKey) {
    const lf = normalizeFamilyKey(loraFamilyKey);
    if (!lf) return true;
    const mt = getModelTargetLoraKey(model);
    if (!mt) return true;
    if (mt === lf) return true;
    return (mt === "flux" && lf === "chroma") || (mt === "chroma" && lf === "flux");
}

function getActiveModelFilterState() {
    const hasLora = Boolean(_store.loraName && _store.loraName !== "None");
    if (!hasLora) return { active: false, familyKey: "", label: "", loraName: "" };
    const fam = normalizeFamilyKey(_store.loraFamily || inferLoraFamilyFromPath(_store.loraName));
    return {
        active: Boolean(fam),
        familyKey: fam,
        label: _store.loraFamilyLabel || formatFamilyDisplayLabel(fam),
        loraName: _store.loraName
    };
}

function getFilteredModels() {
    const fState = getActiveModelFilterState();
    return fState.active ? _store.models.filter(m => isModelCompatibleWithLoraFamily(m, fState.familyKey)) : _store.models;
}

async function resolveSelectedLoraFamily(loraName) {
    const clean = String(loraName || "").replace(/\\/g, "/").trim();
    const mySeq = ++_loraFamilyReqSeq;
    if (!clean || clean === "None") {
        _store.loraFamily = "";
        _store.loraFamilyLabel = "";
        _store.loraFamilyResolvedFor = "";
        notifyAllViews();
        return;
    }
    const pathFam = inferLoraFamilyFromPath(clean);
    const cached = window.SSG_GlobalTreeMetaCache?.[`lora:${clean}`];
    const cachedFam = cached ? normalizeFamilyKey(cached.base_model || cached.arch_label || "") : "";
    const initialFam = cachedFam || pathFam;
    _store.loraFamily = initialFam;
    _store.loraFamilyLabel = formatFamilyDisplayLabel(initialFam);
    _store.loraFamilyResolvedFor = cachedFam ? clean : "";
    notifyAllViews();
    if (cachedFam) return;
    try {
        const res = await fetch(`/ssg/lora/metadata?name=${encodeURIComponent(clean)}`);
        if (!res.ok || mySeq !== _loraFamilyReqSeq) return;
        const data = await res.json();
        if (mySeq !== _loraFamilyReqSeq) return;
        const metaFam = normalizeFamilyKey(data?.base_model || data?.arch_label || data?.inferred_family || "");
        const resolvedFam = metaFam || pathFam;
        _store.loraFamily = resolvedFam;
        _store.loraFamilyLabel = formatFamilyDisplayLabel(resolvedFam);
        _store.loraFamilyResolvedFor = clean;
        notifyAllViews();
    } catch (_) {
        if (mySeq === _loraFamilyReqSeq) _store.loraFamilyResolvedFor = clean;
    }
}

function formatGb(bytes) {
    const gb = (Number(bytes) || 0) / (1024 * 1024 * 1024);
    return `${gb.toFixed(2)} GB`;
}

function getActiveMediaList() {
    const list = MEDIA_BANDS.filter(m => _store.selectedMedia.has(m.key));
    return list.length > 0 ? list : [MEDIA_BANDS[1]];
}

function getAuditionNodes(appInst = app) {
    return (appInst?.graph?._nodes || []).filter(
        n => n && (n.type === "SSGModelAudition" || n.comfyClass === "SSGModelAudition")
    );
}

function persistConfigToNodes() {
    const payload = JSON.stringify({
        selectedModels: Array.from(_store.selectedModels),
        selectedMedia: Array.from(_store.selectedMedia),
        nsfwEnabled: Boolean(_store.nsfwEnabled),
        presetId: _store.presetId,
        loraName: _store.loraName,
        loraStrength: _store.loraStrength,
        seed: _store.seed,
        seedLocked: Boolean(_store.seedLocked),
        customPositive: _store.customPositive,
        customNegative: _store.customNegative
    });
    for (const node of getAuditionNodes(app)) {
        const w = node.widgets?.find(x => x.name === "deck_config");
        if (w) {
            if (typeof w.setValue === "function") w.setValue(payload);
            else w.value = payload;
        }
        node.properties = node.properties || {};
        node.properties.ssg_audition_config = payload;
    }
}

function notifyAllViews() {
    for (const node of getAuditionNodes(app)) {
        if (typeof node._ssgRenderAuditionFace === "function") {
            node._ssgRenderAuditionFace();
        }
    }
    if (typeof _activeModalRefresh === "function") {
        _activeModalRefresh();
    }
}

const AUDITION_CSS_PART_A = `
.ssg-aud-deck{width:100%;height:100%;display:flex;flex-direction:column;gap:5px;padding:0 3px 2px;box-sizing:border-box;font-family:monospace;color:#e2e8f0;user-select:none;overflow:hidden}
.ssg-aud-row{display:flex;align-items:center;gap:6px;width:100%;box-sizing:border-box}
.ssg-aud-pill{flex:1;min-width:0;height:26px;line-height:24px;box-sizing:border-box;background:#0A0D13;border:1px solid rgba(0,225,255,.45);color:${AW_CYAN};border-radius:4px;padding:0 8px;font-size:10.5px;font-weight:700;text-align:center;cursor:default;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-aud-lbl{font-size:9px;color:#94a3b8;text-transform:uppercase;letter-spacing:.5px;flex-shrink:0}
.ssg-aud-sel,.ssg-aud-in,.ssg-aud-ta{background:#0D1117;border:1px solid #263142;color:#f1f5f9;border-radius:4px;font-family:monospace;font-size:11px;padding:3px 7px;outline:none;box-sizing:border-box}
.ssg-aud-sel,.ssg-aud-in{height:26px;box-sizing:border-box}
.ssg-aud-sel:focus,.ssg-aud-in:focus,.ssg-aud-ta:focus{border-color:${AW_CYAN}}
.ssg-aud-btn{height:26px;box-sizing:border-box;background:#0D1117;border:1px solid #334155;color:#e2e8f0;border-radius:4px;font-family:monospace;font-size:10.5px;font-weight:700;padding:4px 9px;cursor:pointer;transition:all .14s ease;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;gap:4px}
.ssg-aud-btn:hover:not(:disabled){border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.10)}
.ssg-aud-btn:disabled{opacity:.42;cursor:not-allowed}
.ssg-aud-btn.run{background:rgba(0,255,136,.14);border-color:${AW_EMERALD};color:${AW_EMERALD}}
.ssg-aud-btn.run:hover:not(:disabled){background:rgba(0,255,136,.24);box-shadow:0 0 12px rgba(0,255,136,.28)}
.ssg-aud-btn.stop{background:rgba(255,59,92,.16);border-color:${AW_RED};color:${AW_RED}}
.ssg-aud-btn.cyan{background:rgba(0,225,255,.12);border-color:${AW_CYAN};color:${AW_CYAN}}
.ssg-aud-btn.danger{background:rgba(255,59,92,.18);border-color:${AW_RED};color:#fff;box-shadow:0 0 14px rgba(255,59,92,.28)}
.ssg-aud-btn.danger:hover:not(:disabled){background:rgba(255,59,92,.34);color:#fff;border-color:#ff6b84}
.ssg-aud-deck .ssg-aud-btn:not(.ssg-aud-rating){background:#0D1117}
.ssg-aud-deck .ssg-aud-btn.run:not(.ssg-aud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(0,255,136,.32)}
.ssg-aud-deck .ssg-aud-btn.stop:not(.ssg-aud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(255,59,92,.34)}
.ssg-aud-deck .ssg-aud-btn.cyan:not(.ssg-aud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(0,225,255,.32)}
.ssg-aud-deck .ssg-aud-btn.ssg-aud-action:active:not(:disabled){transition-duration:.04s}
.ssg-aud-deck .ssg-aud-btn.run.ssg-aud-action:active:not(:disabled){background:rgba(0,255,136,.24);box-shadow:0 0 14px rgba(0,255,136,.58),inset 0 0 8px rgba(0,255,136,.28);color:#d1fae5}
.ssg-aud-deck .ssg-aud-btn.stop.ssg-aud-action:active:not(:disabled){background:rgba(255,59,92,.26);box-shadow:0 0 14px rgba(255,59,92,.58),inset 0 0 8px rgba(255,59,92,.28);color:#ffe4e6}
.ssg-aud-deck .ssg-aud-btn.cyan.ssg-aud-action:active:not(:disabled){background:rgba(0,225,255,.24);box-shadow:0 0 14px rgba(0,225,255,.58),inset 0 0 8px rgba(0,225,255,.28);color:#e0faff}
@keyframes ssg-aud-flash-emerald{0%{background:rgba(0,255,136,.28);box-shadow:0 0 16px rgba(0,255,136,.65),inset 0 0 8px rgba(0,255,136,.30)}100%{background:#0D1117;box-shadow:none}}
@keyframes ssg-aud-flash-red{0%{background:rgba(255,59,92,.30);box-shadow:0 0 16px rgba(255,59,92,.65),inset 0 0 8px rgba(255,59,92,.30)}100%{background:#0D1117;box-shadow:none}}
@keyframes ssg-aud-flash-cyan{0%{background:rgba(0,225,255,.28);box-shadow:0 0 16px rgba(0,225,255,.65),inset 0 0 8px rgba(0,225,255,.30)}100%{background:#0D1117;box-shadow:none}}
.ssg-aud-deck .ssg-aud-btn.ssg-aud-action.is-flash-run{animation:ssg-aud-flash-emerald .24s ease-out}
.ssg-aud-deck .ssg-aud-btn.ssg-aud-action.is-flash-stop{animation:ssg-aud-flash-red .24s ease-out}
.ssg-aud-deck .ssg-aud-btn.ssg-aud-action.is-flash-cyan{animation:ssg-aud-flash-cyan .24s ease-out}
.ssg-aud-med-chip{flex:1;min-width:0;height:26px;box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:4px;padding:0 4px;background:#0D1117;border:1px solid #263447;border-radius:4px;font-size:10px;font-weight:700;color:#94a3b8;cursor:pointer;white-space:nowrap;transition:all .12s ease}
.ssg-aud-med-chip:hover{border-color:rgba(0,225,255,.55);color:#e2e8f0}
.ssg-aud-med-chip.active{border-color:${AW_CYAN};color:${AW_CYAN};background:#0D1117}
.ssg-aud-med-chip input{margin:0;accent-color:${AW_CYAN};cursor:pointer}
.ssg-aud-prog-wrap{width:100%;height:16px;background:#070A0F;border:1px solid #1E293B;border-radius:4px;overflow:hidden;position:relative}
.ssg-aud-prog-fill{height:100%;width:0%;background:linear-gradient(90deg,rgba(0,225,255,.65),rgba(0,255,136,.75));transition:width .22s ease}
.ssg-aud-prog-txt{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:9.5px;font-weight:700;color:#f8fafc;text-shadow:0 1px 2px #000}
.ssg-aud-substatus{font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center}
.ssg-aud-backdrop{position:fixed;inset:0;z-index:100210;background:rgba(4,6,10,.86);backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:14px;box-sizing:border-box}
.ssg-aud-modal{width:96vw;height:94vh;max-width:1860px;background:#0B0D10;border:1px solid rgba(0,225,255,.45);border-radius:10px;box-shadow:0 24px 64px rgba(0,0,0,.82),0 0 28px rgba(0,225,255,.14);display:flex;flex-direction:column;overflow:hidden;font-family:monospace;color:#e2e8f0}
.ssg-aud-hdr{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 16px;background:#0E131A;border-bottom:1px solid #1E293B;flex-shrink:0;flex-wrap:wrap}
.ssg-aud-title{font-size:13.5px;font-weight:800;letter-spacing:.08em;color:${AW_CYAN};display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.ssg-aud-badge{font-size:10px;font-weight:700;padding:2px 8px;border-radius:999px;background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.45);color:${AW_CYAN}}
.ssg-aud-body{position:relative;display:flex;flex:1;min-height:0;overflow:hidden}
.ssg-aud-sidebar{width:33%;min-width:320px;max-width:540px;flex-shrink:0;background:#0D1117;border-right:1px solid #1E293B;display:flex;flex-direction:column;overflow:hidden;box-sizing:border-box}
.ssg-aud-sidebar.collapsed{width:34px;min-width:34px;max-width:34px;align-items:center;background:#0A0E14}
.ssg-aud-sb-inner{display:flex;flex-direction:column;flex:1;min-height:0;padding:10px 12px;gap:8px;box-sizing:border-box;width:100%}
.ssg-aud-sidebar.collapsed .ssg-aud-sb-inner{display:none}
.ssg-aud-sb-rail{display:none;width:100%;height:100%;background:transparent;border:none;color:${AW_CYAN};cursor:pointer;font-family:monospace;font-size:11px;font-weight:800;writing-mode:vertical-rl;text-orientation:mixed;letter-spacing:.12em;align-items:center;justify-content:center;gap:6px;padding:8px 0}
.ssg-aud-sb-rail:hover{background:rgba(0,225,255,.10)}
.ssg-aud-sidebar.collapsed .ssg-aud-sb-rail{display:flex}
.ssg-aud-sb-hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0}
.ssg-aud-sb-title{font-size:11px;font-weight:800;letter-spacing:.06em;color:#f8fafc;display:flex;align-items:center;gap:6px}
.ssg-aud-sb-bar{display:flex;align-items:center;gap:5px;flex-wrap:wrap;flex-shrink:0}
.ssg-aud-filter-pill{display:none;align-items:center;justify-content:space-between;gap:6px;padding:4px 8px;border-radius:4px;background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.40);color:${AW_CYAN};font-size:10px;font-weight:700;flex-shrink:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-aud-filter-pill.active{display:flex}
.ssg-aud-sb-tree{flex:1;min-height:0;overflow-y:auto}
.ssg-aud-hover-pop{position:absolute;z-index:40;pointer-events:none;display:none;flex-direction:column;gap:6px;padding:8px;box-sizing:border-box;background:rgba(9,13,19,.97);border:1px solid rgba(0,225,255,.55);border-radius:8px;box-shadow:0 18px 48px rgba(0,0,0,.86),0 0 22px rgba(0,225,255,.16);opacity:0;transition:opacity .12s ease;max-width:456px;min-width:200px}
.ssg-aud-hover-pop.visible{opacity:1}
.ssg-aud-hover-media{display:flex;align-items:center;justify-content:center;background:#05070B;border:1px solid #1E293B;border-radius:5px;overflow:hidden;max-width:440px;max-height:440px}
.ssg-aud-hover-media img,.ssg-aud-hover-media video{display:block;max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain}
.ssg-aud-hover-meta{display:flex;flex-direction:column;gap:2px;min-width:0}
.ssg-aud-hover-name{font-size:11px;font-weight:800;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-aud-hover-sub{font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
`;
const AUDITION_CSS_PART_B = `
.ssg-aud-grid-scroll{flex:1;min-width:0;min-height:0;overflow-y:auto;padding:14px 16px;display:flex;flex-direction:column;gap:18px}
.ssg-aud-band{display:flex;flex-direction:column;gap:10px}
.ssg-aud-band-hdr{display:flex;align-items:center;justify-content:space-between;padding:6px 10px;background:#0E141D;border-left:3px solid ${AW_CYAN};border-radius:4px;font-size:12px;font-weight:800;letter-spacing:.07em;color:#f8fafc}
.ssg-aud-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:12px}
.ssg-aud-card{background:#0E131B;border:2px solid #1E293B;border-radius:8px;overflow:hidden;display:flex;flex-direction:column;transition:border-color .14s ease,box-shadow .14s ease,transform .12s ease}
.ssg-aud-card:hover{border-color:rgba(0,229,255,.65)}
.ssg-aud-card.quarantined{border-color:${AW_RED}!important;box-shadow:0 0 18px rgba(255,59,92,.42);background:#1A0D13}
.ssg-aud-thumb-wrap{position:relative;aspect-ratio:3/4;background:#05070B;cursor:zoom-in;overflow:hidden}
.ssg-aud-thumb{width:100%;height:100%;object-fit:cover;display:block;transition:transform .16s ease}
.ssg-aud-thumb-wrap:hover .ssg-aud-thumb{transform:scale(1.02)}
.ssg-aud-q-ribbon{display:none;position:absolute;top:8px;right:8px;background:rgba(255,59,92,.92);color:#fff;font-size:9.5px;font-weight:800;padding:3px 7px;border-radius:4px;letter-spacing:.06em}
.ssg-aud-card.quarantined .ssg-aud-q-ribbon{display:inline-block}
.ssg-aud-card-meta{padding:8px 9px;display:flex;flex-direction:column;gap:5px}
.ssg-aud-card-name{font-size:11px;font-weight:700;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-aud-card-sub{display:flex;align-items:center;justify-content:space-between;gap:6px;font-size:9.5px;color:#94a3b8}
.ssg-aud-q-label{display:flex;align-items:center;gap:6px;padding:4px 7px;border-radius:4px;background:#0A0E14;border:1px solid #263142;font-size:10.5px;font-weight:700;cursor:pointer;color:#cbd5e1}
.ssg-aud-card.quarantined .ssg-aud-q-label{border-color:${AW_RED};color:#ff8fa3;background:rgba(255,59,92,.14)}
.ssg-aud-footer{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 16px;background:#0E131A;border-top:1px solid #1E293B;flex-shrink:0;flex-wrap:wrap}
.ssg-aud-lightbox{position:fixed;inset:0;z-index:100260;background:rgba(3,5,8,.95);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px;box-sizing:border-box;cursor:zoom-out}
.ssg-aud-lb-hud{position:fixed;top:14px;left:20px;right:20px;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 14px;background:rgba(11,13,16,.88);border:1px solid rgba(0,229,255,.45);border-radius:8px;z-index:2;cursor:default;flex-wrap:wrap}
.ssg-aud-lb-img{max-width:94vw;max-height:82vh;object-fit:contain;border-radius:6px;border:2px solid #1E293B;box-shadow:0 20px 60px rgba(0,0,0,.85);margin-top:40px}
.ssg-aud-lb-img.quarantined{border-color:${AW_RED};box-shadow:0 0 36px rgba(255,59,92,.5)}
.ssg-aud-confirm-back{position:fixed;inset:0;z-index:100270;background:rgba(3,5,8,.82);display:flex;align-items:center;justify-content:center;padding:16px}
.ssg-aud-confirm-box{width:520px;max-width:94vw;background:#0D1117;border:1px solid ${AW_RED};border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:12px;box-shadow:0 20px 50px rgba(0,0,0,.9)}
`;

function ensureAuditionStyles() {
    ensureAlienwareModalStyles();
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = AUDITION_CSS_PART_A + AUDITION_CSS_PART_B;
    document.head.appendChild(style);
}

async function fetchAuditionCatalog() {
    try {
        const res = await fetch("/ssg/audition/models");
        if (!res.ok) return;
        const data = await res.json();
        if (!data || !data.ok) return;
        _store.models = Array.isArray(data.models) ? data.models : [];
        _store.folders = Array.isArray(data.folders) ? data.folders : [];
        _store.families = Array.isArray(data.families) ? data.families : [];
        _store.loras = Array.isArray(data.loras) ? data.loras : ["None"];
        _store.loaded = true;

        const existingSet = new Set(_store.models.map(m => m.rel_path));
        for (const sel of Array.from(_store.selectedModels)) {
            if (!existingSet.has(sel)) _store.selectedModels.delete(sel);
        }
        for (const q of Array.from(_store.quarantineSet)) {
            if (!existingSet.has(q)) _store.quarantineSet.delete(q);
        }
        notifyAllViews();
    } catch (_) {}
}

async function fetchLoraTriggers(loraName, applySidecarStrength = true) {
    if (!loraName || loraName === "None") {
        _store.loraTriggers = [];
        _store.loraSfwTriggers = [];
        _store.loraNsfwTriggers = [];
        _store.loraStrengthSource = "default";
        _store.loraFamily = "";
        _store.loraFamilyLabel = "";
        _store.loraFamilyResolvedFor = "";
        if (applySidecarStrength) {
            _store.loraStrength = 1.0;
            persistConfigToNodes();
        }
        notifyAllViews();
        return;
    }
    resolveSelectedLoraFamily(loraName);
    try {
        const res = await fetch(
            `/ssg/audition/lora_meta?name=${encodeURIComponent(loraName)}&nsfw=${_store.nsfwEnabled ? 1 : 0}`
        );
        if (!res.ok) return;
        const data = await res.json();
        _store.loraTriggers = Array.isArray(data.triggers) ? data.triggers : [];
        _store.loraSfwTriggers = Array.isArray(data.sfw_triggers) ? data.sfw_triggers : [];
        _store.loraNsfwTriggers = Array.isArray(data.nsfw_triggers) ? data.nsfw_triggers : [];
        _store.loraStrengthSource = data.strength_source || "default";
        if (applySidecarStrength) {
            _store.loraStrength = typeof data.recommended_strength === "number" ? data.recommended_strength : 1.0;
            persistConfigToNodes();
        }
        notifyAllViews();
    } catch (_) {}
}

async function fetchAuditionStatus() {
    try {
        const res = await fetch("/ssg/audition/status");
        if (!res.ok) return;
        const data = await res.json();
        if (!data || typeof data !== "object") return;
        _store.status = { ..._store.status, ...data };
        if (!_store.viewingSessionId || _store.viewingSessionId === data.session_id) {
            _store.viewingSessionId = data.session_id || _store.viewingSessionId;
            if (Array.isArray(data.results)) {
                _store.viewingResults = data.results;
            }
        }
        notifyAllViews();
    } catch (_) {}
}

async function loadSessionById(sessionId) {
    if (!sessionId) return;
    try {
        const res = await fetch(`/ssg/audition/sessions?session=${encodeURIComponent(sessionId)}`);
        if (!res.ok) return;
        const data = await res.json();
        if (data?.ok && data.session) {
            _store.viewingSessionId = sessionId;
            _store.viewingResults = Array.isArray(data.session.results) ? data.session.results : [];
            notifyAllViews();
        }
    } catch (_) {}
}

async function startAuditionRun() {
    const models = Array.from(_store.selectedModels);
    if (models.length === 0) {
        return { ok: false, error: "Select at least one checkpoint first (open Call Grid)." };
    }
    const mediaKeys = getActiveMediaList().map(m => m.key);
    const hasLora = Boolean(_store.loraName && _store.loraName !== "None");
    persistConfigToNodes();
    try {
        const res = await fetch("/ssg/audition/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                models,
                media: mediaKeys,
                nsfw_enabled: Boolean(_store.nsfwEnabled),
                preset_id: _store.presetId,
                lora_name: hasLora ? _store.loraName : "None",
                lora_strength: hasLora ? (Number(_store.loraStrength) || 1.0) : 1.0,
                seed: Number(_store.seed) || CURATED_SEED_BANK[0],
                seed_locked: Boolean(_store.seedLocked),
                positive_prompt: _store.customPositive || "",
                negative_prompt: _store.customNegative || ""
            })
        });
        const data = await res.json();
        if (data?.ok && data.status) {
            _store.status = { ..._store.status, ...data.status };
            if (typeof data.status.seed === "number") _store.seed = data.status.seed;
            _store.viewingSessionId = data.session_id || data.status.session_id || "";
            _store.viewingResults = Array.isArray(data.status.results) ? data.status.results : [];
            notifyAllViews();
        }
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    }
}

async function stopAuditionRun() {
    try {
        const res = await fetch("/ssg/audition/stop", { method: "POST" });
        const data = await res.json();
        await fetchAuditionStatus();
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    }
}

async function executeQuarantineSelected() {
    const targets = Array.from(_store.quarantineSet);
    if (targets.length === 0) return { ok: false, error: "No models selected for quarantine." };
    try {
        const res = await fetch("/ssg/audition/quarantine", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ models: targets })
        });
        const data = await res.json();
        if (data?.ok) {
            const movedSet = new Set((data.quarantined_models || []).map(p => String(p).toLowerCase()));
            for (const q of Array.from(_store.quarantineSet)) {
                if (movedSet.has(q.toLowerCase())) _store.quarantineSet.delete(q);
            }
            for (const s of Array.from(_store.selectedModels)) {
                if (movedSet.has(s.toLowerCase())) _store.selectedModels.delete(s);
            }
            _store.viewingResults = (_store.viewingResults || []).filter(
                r => !movedSet.has(String(r.rel_path || "").toLowerCase())
            );
            persistConfigToNodes();
            await fetchAuditionCatalog();
            await fetchAuditionStatus();
        }
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    }
}

function installAuditionWebSocket() {
    if (_wsHooked) return;
    _wsHooked = true;
    api.addEventListener("ssg_audition_progress", (ev) => {
        const d = ev?.detail;
        if (!d || typeof d !== "object") return;
        const prevSession = _store.status.session_id;
        _store.status = { ..._store.status, ...d };
        if (!_store.viewingSessionId || _store.viewingSessionId === prevSession || _store.viewingSessionId === d.session_id) {
            _store.viewingSessionId = d.session_id || _store.viewingSessionId;
            if (Array.isArray(d.results)) {
                _store.viewingResults = d.results;
            }
        }
        notifyAllViews();
    });
}

function toggleModelQuarantine(relPath) {
    if (!relPath) return;
    if (_store.quarantineSet.has(relPath)) _store.quarantineSet.delete(relPath);
    else _store.quarantineSet.add(relPath);
    notifyAllViews();
}

function computeQuarantineStats() {
    let totalBytes = 0;
    const sizeByRel = new Map();
    for (const m of _store.models) sizeByRel.set(m.rel_path, Number(m.size_bytes) || 0);
    for (const r of (_store.viewingResults || [])) {
        if (!sizeByRel.has(r.rel_path) && r.size_bytes) sizeByRel.set(r.rel_path, Number(r.size_bytes) || 0);
    }
    for (const rel of _store.quarantineSet) {
        totalBytes += sizeByRel.get(rel) || 0;
    }
    return { count: _store.quarantineSet.size, bytes: totalBytes, label: formatGb(totalBytes) };
}

function openQuarantineConfirmDialog(onConfirm) {
    const stats = computeQuarantineStats();
    if (stats.count <= 0) return;

    const back = document.createElement("div");
    back.className = "ssg-aud-confirm-back";
    const box = document.createElement("div");
    box.className = "ssg-aud-confirm-box";

    const title = document.createElement("div");
    title.style.cssText = `font-size:13px;font-weight:800;color:${AW_RED};letter-spacing:.06em;`;
    title.textContent = `☣ CONFIRM QUARANTINE (${stats.count} MODEL${stats.count === 1 ? "" : "S"} • ${stats.label})`;

    const desc = document.createElement("div");
    desc.style.cssText = "font-size:11px;color:#cbd5e1;line-height:1.45;";
    desc.textContent = "Each selected checkpoint and ALL matching companion sidecars/previews (.json, .txt, .civitai.info, .preview.png, .png, .webp) will be moved into <checkpoints_dir>/_Quarantine/<subfolder>/.";

    const listEl = document.createElement("div");
    listEl.style.cssText = "max-height:180px;overflow-y:auto;background:#070A0F;border:1px solid #1E293B;border-radius:4px;padding:8px;font-size:10.5px;color:#fda4af;display:flex;flex-direction:column;gap:3px;";
    for (const rel of Array.from(_store.quarantineSet)) {
        const line = document.createElement("div");
        line.textContent = `• ${rel}`;
        listEl.appendChild(line);
    }

    const actions = document.createElement("div");
    actions.style.cssText = "display:flex;justify-content:flex-end;gap:8px;";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-aud-btn";
    cancelBtn.textContent = "Cancel";
    const goBtn = document.createElement("button");
    goBtn.type = "button";
    goBtn.className = "ssg-aud-btn danger";
    goBtn.textContent = `☣ Quarantine ${stats.count} Model${stats.count === 1 ? "" : "s"}`;

    const close = () => { if (back.parentNode) back.parentNode.removeChild(back); };
    cancelBtn.onclick = close;
    back.onclick = (e) => { if (e.target === back) close(); };
    goBtn.onclick = () => { close(); onConfirm(); };

    actions.append(cancelBtn, goBtn);
    box.append(title, desc, listEl, actions);
    back.appendChild(box);
    document.body.appendChild(back);
}

function openAuditionLightbox(initialItem, onSync) {
    const items = (_store.viewingResults || []).slice();
    if (!initialItem || items.length === 0) return;

    let currentMedium = initialItem.medium;
    let currentRel = initialItem.rel_path;

    const lb = document.createElement("div");
    lb.className = "ssg-aud-lightbox";

    const hud = document.createElement("div");
    hud.className = "ssg-aud-lb-hud";
    hud.addEventListener("click", (e) => e.stopPropagation());

    const infoLeft = document.createElement("div");
    infoLeft.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;";
    const medBadge = document.createElement("span");
    medBadge.className = "ssg-aud-badge";
    const titleSpan = document.createElement("span");
    titleSpan.style.cssText = "font-size:12.5px;font-weight:800;color:#f8fafc;";
    const metaSpan = document.createElement("span");
    metaSpan.style.cssText = "font-size:10.5px;color:#94a3b8;";
    infoLeft.append(medBadge, titleSpan, metaSpan);

    const hudRight = document.createElement("div");
    hudRight.style.cssText = "display:flex;align-items:center;gap:8px;";
    const navHint = document.createElement("span");
    navHint.style.cssText = "font-size:10px;color:#64748b;";
    navHint.textContent = "←/→ Model • ↑/↓ Medium • Q Quarantine • Click/Esc Shrink";
    const qBtn = document.createElement("button");
    qBtn.type = "button";
    qBtn.className = "ssg-aud-btn";
    hudRight.append(navHint, qBtn);
    hud.append(infoLeft, hudRight);

    const imgEl = document.createElement("img");
    imgEl.className = "ssg-aud-lb-img";

    const findCurrent = () => {
        const live = _store.viewingResults || [];
        return live.find(r => r.medium === currentMedium && r.rel_path === currentRel)
            || live.find(r => r.rel_path === currentRel)
            || live[0];
    };

    const renderLightbox = () => {
        const cur = findCurrent();
        if (!cur) { closeLightbox(); return; }
        currentMedium = cur.medium;
        currentRel = cur.rel_path;
        const bandItems = (_store.viewingResults || []).filter(r => r.medium === currentMedium);
        const posIdx = Math.max(0, bandItems.findIndex(r => r.rel_path === currentRel));
        const isQ = _store.quarantineSet.has(cur.rel_path);

        medBadge.textContent = (cur.medium_label || cur.medium || "").toUpperCase();
        titleSpan.textContent = cur.clean_name || cur.rel_path;
        metaSpan.textContent = `${cur.folder || "(Root)"} • ${formatGb(cur.size_bytes)} • Seed ${cur.seed} • ${posIdx + 1}/${bandItems.length}`;
        imgEl.src = cur.image_url;
        imgEl.classList.toggle("quarantined", isQ);

        qBtn.className = isQ ? "ssg-aud-btn danger" : "ssg-aud-btn";
        qBtn.textContent = isQ ? "☣ QUARANTINED [Q]" : "☐ Mark Quarantine [Q]";
    };

    const stepModel = (delta) => {
        const bandItems = (_store.viewingResults || []).filter(r => r.medium === currentMedium);
        if (bandItems.length <= 1) return;
        const idx = bandItems.findIndex(r => r.rel_path === currentRel);
        const nextIdx = (idx + delta + bandItems.length) % bandItems.length;
        currentRel = bandItems[nextIdx].rel_path;
        renderLightbox();
    };

    const stepMedium = (delta) => {
        const keys = MEDIA_BANDS.map(b => b.key);
        const idx = keys.indexOf(currentMedium);
        for (let step = 1; step <= keys.length; step++) {
            const candKey = keys[(idx + delta * step + keys.length * 2) % keys.length];
            const hit = (_store.viewingResults || []).find(r => r.medium === candKey && r.rel_path === currentRel);
            if (hit) {
                currentMedium = candKey;
                renderLightbox();
                return;
            }
        }
    };

    qBtn.onclick = (e) => {
        e.stopPropagation();
        toggleModelQuarantine(currentRel);
        renderLightbox();
        if (typeof onSync === "function") onSync();
    };

    const onKeyDown = (e) => {
        if (e.key === "Escape") {
            e.preventDefault(); e.stopImmediatePropagation(); closeLightbox();
        } else if (e.key === "ArrowRight") {
            e.preventDefault(); e.stopImmediatePropagation(); stepModel(1);
        } else if (e.key === "ArrowLeft") {
            e.preventDefault(); e.stopImmediatePropagation(); stepModel(-1);
        } else if (e.key === "ArrowDown") {
            e.preventDefault(); e.stopImmediatePropagation(); stepMedium(1);
        } else if (e.key === "ArrowUp") {
            e.preventDefault(); e.stopImmediatePropagation(); stepMedium(-1);
        } else if (e.key === "q" || e.key === "Q") {
            e.preventDefault(); e.stopImmediatePropagation();
            toggleModelQuarantine(currentRel);
            renderLightbox();
            if (typeof onSync === "function") onSync();
        }
    };

    const closeLightbox = () => {
        window.removeEventListener("keydown", onKeyDown, true);
        if (lb.parentNode) lb.parentNode.removeChild(lb);
    };

    lb.addEventListener("click", () => closeLightbox());
    window.addEventListener("keydown", onKeyDown, true);
    lb.append(hud, imgEl);
    document.body.appendChild(lb);
    renderLightbox();
}

function formatLoraPickerLabel(loraPath) {
    const clean = String(loraPath || "").replace(/\\/g, "/").trim();
    if (!clean || clean === "None") return "📁 None (Pick Character LoRA...)";
    const base = clean.split("/").pop().replace(/\.[^/.]+$/, "");
    return `📁 ${base}`;
}

async function openCharacterLoraTreePicker(onSync) {
    if (!_store.loaded) await fetchAuditionCatalog();
    openGlobalAssetTreeExplorer({
        title: "Select Character LoRA",
        tagLabel: "LORA",
        rawList: _store.loras,
        currentPath: _store.loraName || "None",
        assetKind: "lora",
        allowNone: true,
        onSelect: (chosen) => {
            _store.loraName = chosen || "None";
            persistConfigToNodes();
            fetchLoraTriggers(_store.loraName, true);
            if (typeof onSync === "function") onSync();
            notifyAllViews();
        }
    });
}

function buildModelSidebarPanel(getSidebarOpen, setSidebarOpen, onSelectionChanged) {
    const sidebar = document.createElement("aside");
    sidebar.className = "ssg-aud-sidebar";

    const railBtn = document.createElement("button");
    railBtn.type = "button";
    railBtn.className = "ssg-aud-sb-rail";
    railBtn.title = "Show Models sidebar";
    railBtn.textContent = "▶ SHOW MODELS";
    railBtn.onclick = () => { setSidebarOpen(true); onSelectionChanged(); };

    const inner = document.createElement("div");
    inner.className = "ssg-aud-sb-inner";

    const sbHdr = document.createElement("div");
    sbHdr.className = "ssg-aud-sb-hdr";
    const sbTitle = document.createElement("div");
    sbTitle.className = "ssg-aud-sb-title";
    const sbTitleTxt = document.createElement("span");
    const sbCountBadge = document.createElement("span");
    sbCountBadge.className = "ssg-aud-badge";
    sbTitle.append(sbTitleTxt, sbCountBadge);
    const hideBtn = document.createElement("button");
    hideBtn.type = "button";
    hideBtn.className = "ssg-aud-btn";
    hideBtn.textContent = "◀ Hide";
    hideBtn.title = "Collapse sidebar to expand Cull Grid";
    hideBtn.onclick = () => { setSidebarOpen(false); onSelectionChanged(); };
    sbHdr.append(sbTitle, hideBtn);

    const actionBar = document.createElement("div");
    actionBar.className = "ssg-aud-sb-bar";
    const expAllBtn = document.createElement("button");
    expAllBtn.type = "button"; expAllBtn.className = "ssg-aud-btn"; expAllBtn.textContent = "⊞ Expand All"; expAllBtn.title = "Expand all folders";
    const colAllBtn = document.createElement("button");
    colAllBtn.type = "button"; colAllBtn.className = "ssg-aud-btn"; colAllBtn.textContent = "⊟ Collapse All"; colAllBtn.title = "Collapse all folders";
    const selAllBtn = document.createElement("button");
    selAllBtn.type = "button"; selAllBtn.className = "ssg-aud-btn"; selAllBtn.textContent = "Select Shown";
    const clrSelBtn = document.createElement("button");
    clrSelBtn.type = "button"; clrSelBtn.className = "ssg-aud-btn"; clrSelBtn.textContent = "Clear";
    actionBar.append(expAllBtn, colAllBtn, selAllBtn, clrSelBtn);

    const filterPill = document.createElement("div");
    filterPill.className = "ssg-aud-filter-pill";

    const treeEl = document.createElement("div");
    treeEl.className = "ssg-aud-sb-tree";
    inner.append(sbHdr, actionBar, filterPill, treeEl);
    sidebar.append(railBtn, inner);

    const getModelRowTitle = (m) => `${m.rel_path} [${m.family_display}] • ${m.size_gb.toFixed(2)} GB`;
    const rowTitleMap = new Map();

    const lookupModelForRow = (rowEl) => {
        if (!rowEl) return null;
        const t = rowEl.title || "";
        if (rowTitleMap.has(t)) return rowTitleMap.get(t);
        const rel = t.split(" [")[0];
        if (!rel) return null;
        return _store.models.find(m => m.rel_path === rel) || null;
    };

    const renderPicker = () => {
        sidebar.classList.toggle("collapsed", !getSidebarOpen());
        const fState = getActiveModelFilterState();
        const visibleModels = getFilteredModels();
        rowTitleMap.clear();
        for (const m of visibleModels) rowTitleMap.set(getModelRowTitle(m), m);

        sbTitleTxt.textContent = fState.active
            ? `MODELS (${visibleModels.length}/${_store.models.length})`
            : `MODELS (${_store.models.length})`;
        sbCountBadge.textContent = `${_store.selectedModels.size} sel`;

        if (fState.active) {
            filterPill.classList.add("active");
            const loraBase = fState.loraName.replace(/\\/g, "/").split("/").pop().replace(/\.[^/.]+$/, "");
            filterPill.textContent = `🎯 Family: ${fState.label} (LoRA: ${loraBase})`;
            filterPill.title = `Filtered by Character LoRA: ${fState.loraName} → compatible ${fState.label} models`;
        } else {
            filterPill.classList.remove("active");
            filterPill.textContent = "";
            filterPill.title = "";
        }

        if (!getSidebarOpen()) return;

        mountFolderTreeSelector(treeEl, {
            items: visibleModels,
            getPath: (m) => m.rel_path,
            getValue: (m) => m.rel_path,
            getLabel: (m) => m.clean_name,
            getTitle: getModelRowTitle,
            getPreviewUrl: (m) => m.preview_url || null,
            getVariantTag: (m) => resolveModelVariantBadge(m.family_key, m.rel_path),
            getSubtext: (m) => `${m.size_gb.toFixed(1)}G`,
            selectedSet: _store.selectedModels,
            multiSelect: true,
            filterText: "",
            expandedFolders: _store.expandedModelFolders,
            emptyText: _store.loaded
                ? (fState.active ? `No checkpoints compatible with ${fState.label} LoRA.` : "No checkpoints found.")
                : "Scanning checkpoints...",
            onChange: () => {
                persistConfigToNodes();
                onSelectionChanged();
            }
        });
    };

    expAllBtn.onclick = () => {
        for (const fp of collectFolderTreePaths(getFilteredModels(), m => m.rel_path)) _store.expandedModelFolders.add(fp);
        renderPicker();
    };
    colAllBtn.onclick = () => {
        _store.expandedModelFolders.clear();
        _store.expandedModelFolders._ssgTreeExpandedInit = true;
        renderPicker();
    };
    selAllBtn.onclick = () => {
        for (const m of getFilteredModels()) _store.selectedModels.add(m.rel_path);
        persistConfigToNodes();
        onSelectionChanged();
    };
    clrSelBtn.onclick = () => {
        _store.selectedModels.clear();
        persistConfigToNodes();
        onSelectionChanged();
    };

    return { sidebar, treeEl, renderPicker, lookupModelForRow };
}

function renderThreeBandGrid(gridEl, onSync) {
    gridEl.innerHTML = "";
    const results = _store.viewingResults || [];
    if (results.length === 0) {
        const empty = document.createElement("div");
        empty.style.cssText = "padding:48px 20px;text-align:center;color:#64748b;font-size:12px;border:1px dashed #1E293B;border-radius:8px;";
        empty.textContent = _store.status.running
            ? "Audition batch starting — thumbnails will stream into the selected medium bands as each render finishes..."
            : "No audition renders loaded yet. Select checkpoints in the left sidebar and click ▶ Run Audition, or choose a past session.";
        gridEl.appendChild(empty);
        return;
    }

    const presentMedia = new Set(results.map(r => r.medium));
    const bandsToShow = MEDIA_BANDS.filter(b => presentMedia.has(b.key) || (_store.status.running && _store.selectedMedia.has(b.key)));
    for (const band of (bandsToShow.length ? bandsToShow : getActiveMediaList())) {
        const bandItems = results.filter(r => r.medium === band.key);
        const sec = document.createElement("section");
        sec.className = "ssg-aud-band";

        const hdr = document.createElement("div");
        hdr.className = "ssg-aud-band-hdr";
        hdr.innerHTML = `<span>${band.title}</span><span style="font-size:10.5px;color:${AW_CYAN};">${bandItems.length} RENDER${bandItems.length === 1 ? "" : "S"}</span>`;
        sec.appendChild(hdr);

        const cardsWrap = document.createElement("div");
        cardsWrap.className = "ssg-aud-cards";

        if (bandItems.length === 0) {
            const pending = document.createElement("div");
            pending.style.cssText = "font-size:11px;color:#475569;padding:8px 4px;";
            pending.textContent = _store.status.running ? "Queued for this medium pass..." : "No renders in this medium band.";
            cardsWrap.appendChild(pending);
        } else {
            for (const item of bandItems) {
                const isQ = _store.quarantineSet.has(item.rel_path);
                const card = document.createElement("div");
                card.className = `ssg-aud-card ${isQ ? "quarantined" : ""}`;
                card.dataset.relPath = item.rel_path;

                const thumbWrap = document.createElement("div");
                thumbWrap.className = "ssg-aud-thumb-wrap";
                thumbWrap.title = "Click to expand full-screen Lightbox";
                const img = document.createElement("img");
                img.className = "ssg-aud-thumb";
                img.loading = "lazy";
                img.src = item.image_url;
                img.alt = `${item.clean_name} (${band.label})`;
                const ribbon = document.createElement("span");
                ribbon.className = "ssg-aud-q-ribbon";
                ribbon.textContent = "☣ QUARANTINE";
                thumbWrap.append(img, ribbon);
                thumbWrap.onclick = () => openAuditionLightbox(item, onSync);

                const meta = document.createElement("div");
                meta.className = "ssg-aud-card-meta";
                const nameEl = document.createElement("div");
                nameEl.className = "ssg-aud-card-name";
                nameEl.textContent = item.clean_name || item.rel_path;
                nameEl.title = item.rel_path;

                const sub = document.createElement("div");
                sub.className = "ssg-aud-card-sub";
                const folderSpan = document.createElement("span");
                folderSpan.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
                folderSpan.textContent = item.folder || "(Root)";
                const sizeSpan = document.createElement("span");
                sizeSpan.style.cssText = "flex-shrink:0;font-weight:700;color:#cbd5e1;";
                sizeSpan.textContent = formatGb(item.size_bytes);
                sub.append(folderSpan, sizeSpan);

                const qLabel = document.createElement("label");
                qLabel.className = "ssg-aud-q-label";
                const qCb = document.createElement("input");
                qCb.type = "checkbox";
                qCb.checked = isQ;
                qCb.style.accentColor = AW_RED;
                qCb.onchange = () => {
                    toggleModelQuarantine(item.rel_path);
                    onSync();
                };
                const qTxt = document.createElement("span");
                qTxt.textContent = isQ ? "☣ Quarantined (All 3 Media)" : "Quarantine Model";
                qLabel.append(qCb, qTxt);

                meta.append(nameEl, sub, qLabel);
                card.append(thumbWrap, meta);
                cardsWrap.appendChild(card);
            }
        }
        sec.appendChild(cardsWrap);
        gridEl.appendChild(sec);
    }
}

function closeAuditionModal() {
    if (_activeModalEl && _activeModalEl._ssgCleanup) {
        _activeModalEl._ssgCleanup();
    }
    _activeModalEl = null;
    _activeModalRefresh = null;
}

function buildModalChrome() {
    const hdr = document.createElement("div");
    hdr.className = "ssg-aud-hdr";
    const titleWrap = document.createElement("div");
    titleWrap.className = "ssg-aud-title";
    const titleTxt = document.createElement("span");
    titleTxt.textContent = "SSG MODEL AUDITION • CULL & QUARANTINE GRID";
    const countBadge = document.createElement("span");
    countBadge.className = "ssg-aud-badge";
    const progBadge = document.createElement("span");
    progBadge.className = "ssg-aud-badge";
    progBadge.style.borderColor = "#334155";
    progBadge.style.color = "#cbd5e1";
    titleWrap.append(titleTxt, countBadge, progBadge);

    const hdrActions = document.createElement("div");
    hdrActions.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;";
    const sessionSel = document.createElement("select");
    sessionSel.className = "ssg-aud-sel";
    sessionSel.style.maxWidth = "210px";
    const runStopBtn = document.createElement("button");
    runStopBtn.type = "button";
    runStopBtn.className = "ssg-aud-btn run";
    const docsBtn = document.createElement("button");
    docsBtn.type = "button";
    docsBtn.className = "ssg-aud-btn";
    docsBtn.textContent = "?";
    docsBtn.title = "Open Model Audition Manual";
    docsBtn.setAttribute("aria-label", "Open Model Audition Manual");
    docsBtn.onclick = (e) => {
        e.stopPropagation();
        openManualViewer("model_audition", { title: "Model Audition" });
    };
    const refreshBtn = document.createElement("button");
    refreshBtn.type = "button";
    refreshBtn.className = "ssg-aud-btn";
    refreshBtn.textContent = "⟳";
    refreshBtn.title = "Refresh checkpoints & sessions";
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-aud-btn";
    closeBtn.textContent = "✕";
    hdrActions.append(sessionSel, runStopBtn, refreshBtn, docsBtn, closeBtn);
    hdr.append(titleWrap, hdrActions);

    const footer = document.createElement("div");
    footer.className = "ssg-aud-footer";
    const footerLeft = document.createElement("div");
    footerLeft.style.cssText = "display:flex;align-items:center;gap:10px;flex-wrap:wrap;";
    const qStatsEl = document.createElement("span");
    qStatsEl.style.cssText = "font-size:12px;font-weight:800;color:#f8fafc;";
    const clearQBtn = document.createElement("button");
    clearQBtn.type = "button"; clearQBtn.className = "ssg-aud-btn"; clearQBtn.textContent = "Clear Marks";
    const toastEl = document.createElement("span");
    toastEl.style.cssText = "font-size:11px;color:#94a3b8;";
    footerLeft.append(qStatsEl, clearQBtn, toastEl);

    const quarantineBtn = document.createElement("button");
    quarantineBtn.type = "button";
    quarantineBtn.className = "ssg-aud-btn danger";
    quarantineBtn.textContent = "☣ Quarantine Selected Models + Sidecars";
    footer.append(footerLeft, quarantineBtn);

    return {
        hdr, countBadge, progBadge, sessionSel, runStopBtn, refreshBtn, closeBtn,
        footer, qStatsEl, clearQBtn, toastEl, quarantineBtn
    };
}

function wireModalActions(ui, setSidebarOpen, syncModal) {
    ui.sessionSel.onchange = () => { if (ui.sessionSel.value) loadSessionById(ui.sessionSel.value); };
    ui.refreshBtn.onclick = async () => {
        await fetchAuditionCatalog();
        await fetchAuditionStatus();
        syncModal();
    };
    ui.runStopBtn.onclick = async () => {
        if (_store.status.running) {
            await stopAuditionRun();
            ui.toastEl.style.color = AW_AMBER;
            ui.toastEl.textContent = "Stop signal sent — finishing active render and purging VRAM...";
        } else {
            const res = await startAuditionRun();
            if (res?.ok) {
                setSidebarOpen(false);
                ui.toastEl.style.color = AW_EMERALD;
                ui.toastEl.textContent = `Started Audition ${res.session_id} (${getActiveMediaList().map(m => m.short).join(" → ")}).`;
            } else {
                ui.toastEl.style.color = AW_RED;
                ui.toastEl.textContent = res?.error || "Could not start audition.";
            }
        }
        syncModal();
    };
    ui.clearQBtn.onclick = () => { _store.quarantineSet.clear(); notifyAllViews(); };
    ui.quarantineBtn.onclick = () => {
        openQuarantineConfirmDialog(async () => {
            ui.quarantineBtn.disabled = true;
            ui.toastEl.style.color = AW_AMBER;
            ui.toastEl.textContent = "Moving selected checkpoints + sidecars to _Quarantine...";
            const res = await executeQuarantineSelected();
            if (res?.ok) {
                ui.toastEl.style.color = AW_EMERALD;
                ui.toastEl.textContent = `Quarantined ${(res.quarantined_models || []).length} model(s) (${res.moved_files_count || 0} files) • Reclaimed ${formatGb(res.reclaimed_bytes)}!`;
            } else {
                ui.toastEl.style.color = AW_RED;
                ui.toastEl.textContent = res?.error || (res?.errors || []).join("; ") || "Quarantine failed.";
            }
            syncModal();
        });
    };
}

function createModelHoverPreview(bodyEl, sidebarEl, treeEl, getSidebarOpen, lookupModelForRow) {
    const pop = document.createElement("div");
    pop.className = "ssg-aud-hover-pop";
    const mediaBox = document.createElement("div");
    mediaBox.className = "ssg-aud-hover-media";
    const metaBox = document.createElement("div");
    metaBox.className = "ssg-aud-hover-meta";
    const nameEl = document.createElement("div");
    nameEl.className = "ssg-aud-hover-name";
    const subEl = document.createElement("div");
    subEl.className = "ssg-aud-hover-sub";
    metaBox.append(nameEl, subEl);
    pop.append(mediaBox, metaBox);
    bodyEl.appendChild(pop);

    const lazyUrlCache = new Map();
    let timer = null;
    let activeRow = null;
    let reqToken = 0;

    const cancelTimer = () => { if (timer !== null) { clearTimeout(timer); timer = null; } };
    const hide = () => {
        cancelTimer();
        reqToken++;
        activeRow = null;
        pop.classList.remove("visible");
        pop.style.display = "none";
        pop.style.visibility = "";
        mediaBox.innerHTML = "";
    };

    const positionAndReveal = (row, token) => {
        if (token !== reqToken || !bodyEl.isConnected || !row.isConnected || _store.status.running || !getSidebarOpen()) {
            hide();
            return;
        }
        const sbW = sidebarEl.offsetWidth || 340;
        pop.style.maxWidth = `${Math.min(456, Math.max(220, bodyEl.clientWidth - sbW - 28))}px`;
        pop.style.left = `${sbW + 12}px`;
        pop.style.display = "flex";
        pop.style.visibility = "hidden";

        const bodyRect = bodyEl.getBoundingClientRect();
        const rowRect = row.getBoundingClientRect();
        const rowCenterY = (rowRect.top - bodyRect.top) + (rowRect.height / 2);
        const popH = pop.offsetHeight || 320;
        const maxTop = Math.max(10, bodyEl.clientHeight - popH - 10);
        pop.style.top = `${Math.max(10, Math.min(maxTop, Math.round(rowCenterY - popH / 2)))}px`;
        pop.style.visibility = "";

        requestAnimationFrame(() => {
            if (token === reqToken && pop.style.display === "flex" && !_store.status.running && getSidebarOpen()) {
                pop.classList.add("visible");
            }
        });
    };

    const loadPreviewForItem = async (row, item, token) => {
        if (token !== reqToken || !bodyEl.isConnected || !row.isConnected || _store.status.running || !getSidebarOpen()) return;
        let url = item.preview_url || (lazyUrlCache.has(item.rel_path) ? lazyUrlCache.get(item.rel_path) : undefined);
        if (url === undefined) {
            try {
                const meta = await fetchGlobalAssetPreviewMeta(item.rel_path, "model");
                url = meta?.hero_preview_url || null;
            } catch (_) {
                url = null;
            }
            lazyUrlCache.set(item.rel_path, url);
        }
        if (token !== reqToken || !url || !bodyEl.isConnected || !row.isConnected || _store.status.running || !getSidebarOpen()) return;

        const sbW = sidebarEl.offsetWidth || 340;
        const maxMediaW = Math.max(180, Math.min(440, bodyEl.clientWidth - sbW - 46));
        const maxMediaH = Math.max(180, Math.min(440, bodyEl.clientHeight - 78));
        mediaBox.style.maxWidth = `${maxMediaW}px`;
        mediaBox.style.maxHeight = `${maxMediaH}px`;
        mediaBox.innerHTML = "";
        nameEl.textContent = item.clean_name || item.rel_path;
        subEl.textContent = `${item.family_display || item.family_key || ""} • ${Number(item.size_gb || 0).toFixed(2)} GB`;

        let decodedLow = String(url).toLowerCase();
        try { decodedLow = decodeURIComponent(decodedLow).toLowerCase(); } catch (_) {}
        const isVid = decodedLow.includes(".mp4") || decodedLow.includes(".webm");
        const mediaEl = document.createElement(isVid ? "video" : "img");
        mediaEl.style.maxWidth = `${maxMediaW}px`;
        mediaEl.style.maxHeight = `${maxMediaH}px`;
        if (isVid) {
            mediaEl.autoplay = true; mediaEl.loop = true; mediaEl.muted = true; mediaEl.playsInline = true;
            mediaEl.onloadeddata = () => positionAndReveal(row, token);
        } else {
            mediaEl.alt = item.clean_name || item.rel_path;
            mediaEl.onload = () => positionAndReveal(row, token);
        }
        mediaEl.onerror = () => { if (token === reqToken) hide(); };
        mediaEl.src = url;
        mediaBox.appendChild(mediaEl);
    };

    const onMouseOver = (e) => {
        const row = e.target?.closest?.(".ssg-inline-tree-item");
        if (!row || !treeEl.contains(row)) {
            if (activeRow) hide();
            return;
        }
        if (row === activeRow) return;
        hide();
        if (_store.status.running || !getSidebarOpen()) return;
        const item = lookupModelForRow(row);
        if (!item) return;
        activeRow = row;
        const myToken = ++reqToken;
        timer = setTimeout(() => { timer = null; loadPreviewForItem(row, item, myToken); }, HOVER_PREVIEW_DELAY_MS);
    };
    const onFolderClick = (e) => { if (e.target?.closest?.(".ssg-inline-tree-folder-row")) hide(); };

    treeEl.addEventListener("mouseover", onMouseOver);
    treeEl.addEventListener("mouseleave", hide);
    treeEl.addEventListener("scroll", hide, { passive: true });
    treeEl.addEventListener("click", onFolderClick);
    sidebarEl.addEventListener("mouseleave", hide);

    return {
        hide,
        destroy: () => {
            hide();
            treeEl.removeEventListener("mouseover", onMouseOver);
            treeEl.removeEventListener("mouseleave", hide);
            treeEl.removeEventListener("scroll", hide);
            treeEl.removeEventListener("click", onFolderClick);
            sidebarEl.removeEventListener("mouseleave", hide);
            if (pop.parentNode) pop.parentNode.removeChild(pop);
        }
    };
}

function openAuditionModal(openSidebar = true) {
    ensureAuditionStyles();
    closeAuditionModal();

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-aud-backdrop";
    const modal = document.createElement("div");
    modal.className = "ssg-aud-modal";
    applyLiteGraphGuard(modal);

    const ui = buildModalChrome();
    let sidebarOpen = Boolean(openSidebar);

    const body = document.createElement("div");
    body.className = "ssg-aud-body";

    const picker = buildModelSidebarPanel(
        () => sidebarOpen,
        (v) => { sidebarOpen = Boolean(v); },
        () => { notifyAllViews(); }
    );

    const gridScroll = document.createElement("div");
    gridScroll.className = "ssg-aud-grid-scroll";
    body.append(picker.sidebar, gridScroll);

    const hoverPreview = createModelHoverPreview(
        body,
        picker.sidebar,
        picker.treeEl,
        () => sidebarOpen,
        picker.lookupModelForRow
    );

    const syncModal = () => {
        const st = _store.status;
        const isRunning = Boolean(st.running);
        if (isRunning || !sidebarOpen) hoverPreview.hide();
        const activeMedCount = getActiveMediaList().length;
        ui.countBadge.textContent = `${_store.selectedModels.size} SELECTED`;
        ui.progBadge.textContent = st.total > 0
            ? `${st.completed}/${st.total} RENDERS${isRunning ? ` • ${(st.current_medium_label || "").toUpperCase()}` : ` • ${(st.status || "IDLE").toUpperCase()}`}`
            : "IDLE";
        ui.progBadge.style.color = isRunning ? AW_EMERALD : "#cbd5e1";

        ui.runStopBtn.className = isRunning ? "ssg-aud-btn stop" : "ssg-aud-btn run";
        ui.runStopBtn.textContent = isRunning ? "⏹ Stop Audition" : `▶ Run Audition (${_store.selectedModels.size * activeMedCount})`;
        ui.runStopBtn.disabled = !isRunning && _store.selectedModels.size === 0;

        ui.sessionSel.innerHTML = "";
        const sessions = Array.isArray(st.sessions) ? st.sessions : [];
        if (sessions.length === 0) {
            const o = document.createElement("option");
            o.value = ""; o.textContent = "Session: (None yet)";
            ui.sessionSel.appendChild(o);
        } else {
            for (const s of sessions) {
                const o = document.createElement("option");
                o.value = s.session_id;
                o.textContent = `${s.session_id} (${s.result_count} imgs)`;
                o.selected = s.session_id === _store.viewingSessionId;
                ui.sessionSel.appendChild(o);
            }
        }

        picker.renderPicker();
        renderThreeBandGrid(gridScroll, () => syncModal());

        const qStats = computeQuarantineStats();
        ui.qStatsEl.textContent = `Selected for Quarantine: ${qStats.count} Model${qStats.count === 1 ? "" : "s"} (${qStats.label})`;
        ui.qStatsEl.style.color = qStats.count > 0 ? AW_RED : "#94a3b8";
        ui.clearQBtn.disabled = qStats.count === 0;
        ui.quarantineBtn.disabled = qStats.count === 0;
    };

    wireModalActions(ui, (v) => { sidebarOpen = Boolean(v); }, syncModal);

    const onEsc = (e) => {
        if (e.key === "Escape" && !document.querySelector(".ssg-manual-viewer-backdrop, .ssg-aud-lightbox, .ssg-aud-confirm-back")) {
            e.preventDefault();
            closeAuditionModal();
        }
    };
    const cleanup = () => {
        hoverPreview.destroy();
        window.removeEventListener("keydown", onEsc, true);
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
    };
    backdrop._ssgCleanup = cleanup;
    ui.closeBtn.onclick = closeAuditionModal;
    backdrop.addEventListener("pointerdown", (e) => { if (e.target === backdrop) closeAuditionModal(); });
    window.addEventListener("keydown", onEsc, true);

    modal.append(ui.hdr, body, ui.footer);
    backdrop.appendChild(modal);
    document.body.appendChild(backdrop);

    _activeModalEl = backdrop;
    _activeModalRefresh = syncModal;

    if (_store.loraName && _store.loraName !== "None" && _store.loraFamilyResolvedFor !== _store.loraName) {
        resolveSelectedLoraFamily(_store.loraName);
    }
    syncModal();
    fetchAuditionCatalog();
    fetchAuditionStatus();
}

function restoreConfigFromNode(node) {
    const raw = node?.properties?.ssg_audition_config
        || node?.widgets?.find(w => w.name === "deck_config")?.value;
    if (!raw || typeof raw !== "string") return;
    try {
        const cfg = JSON.parse(raw);
        if (!cfg || typeof cfg !== "object") return;
        if (Array.isArray(cfg.selectedModels)) _store.selectedModels = new Set(cfg.selectedModels.filter(Boolean));
        if (Array.isArray(cfg.selectedMedia) && cfg.selectedMedia.length > 0) _store.selectedMedia = new Set(cfg.selectedMedia.filter(Boolean));
        if (typeof cfg.nsfwEnabled === "boolean") _store.nsfwEnabled = cfg.nsfwEnabled;
        if (typeof cfg.presetId === "string" && cfg.presetId) _store.presetId = cfg.presetId;
        if (typeof cfg.loraName === "string") {
            _store.loraName = cfg.loraName;
            const fam = (cfg.loraName && cfg.loraName !== "None") ? inferLoraFamilyFromPath(cfg.loraName) : "";
            _store.loraFamily = fam;
            _store.loraFamilyLabel = formatFamilyDisplayLabel(fam);
            _store.loraFamilyResolvedFor = "";
        }
        if (cfg.loraStrength !== undefined) _store.loraStrength = Number(cfg.loraStrength) || 1.0;
        if (cfg.seed !== undefined) _store.seed = Number(cfg.seed) || CURATED_SEED_BANK[0];
        if (typeof cfg.seedLocked === "boolean") _store.seedLocked = cfg.seedLocked;
        if (typeof cfg.customPositive === "string") _store.customPositive = cfg.customPositive;
        if (typeof cfg.customNegative === "string") _store.customNegative = cfg.customNegative;
    } catch (_) {}
}

function triggerAuditionBtnFlash(btn) {
    if (!btn) return;
    const flashCls = btn.classList.contains("stop")
        ? "is-flash-stop"
        : (btn.classList.contains("run") ? "is-flash-run" : "is-flash-cyan");
    btn.classList.remove("is-flash-run", "is-flash-stop", "is-flash-cyan");
    void btn.offsetWidth;
    btn.classList.add(flashCls);
    btn.addEventListener("animationend", () => {
        btn.classList.remove(flashCls);
    }, { once: true });
}

function createNodeFaceElements() {
    const root = document.createElement("div");
    root.className = "ssg-aud-deck";

    // Row 1 — Static Banner (Full Width, non-clickable div)
    const topRow = document.createElement("div"); topRow.className = "ssg-aud-row";
    const statusBanner = document.createElement("div");
    statusBanner.className = "ssg-aud-pill";
    topRow.append(statusBanner);

    // Row 2 — Rating + Theme
    const modeRow = document.createElement("div"); modeRow.className = "ssg-aud-row";
    const ratingBtn = document.createElement("button");
    ratingBtn.type = "button"; ratingBtn.className = "ssg-aud-btn ssg-aud-rating"; ratingBtn.style.cssText = "padding:4px 7px;flex-shrink:0;";
    const presetSel = document.createElement("select");
    presetSel.className = "ssg-aud-sel"; presetSel.style.cssText = "flex:1;min-width:0;";
    modeRow.append(ratingBtn, presetSel);

    // Row 3 — Target Picker (Full Width, No Strength Box)
    const loraRow = document.createElement("div"); loraRow.className = "ssg-aud-row";
    const loraLbl = document.createElement("span"); loraLbl.className = "ssg-aud-lbl"; loraLbl.textContent = "LoRA";
    const loraPickBtn = document.createElement("button");
    loraPickBtn.type = "button";
    loraPickBtn.className = "ssg-aud-btn";
    loraPickBtn.style.cssText = "flex:1;min-width:0;justify-content:flex-start;overflow:hidden;text-overflow:ellipsis;padding:4px 7px;font-weight:600;";
    loraRow.append(loraLbl, loraPickBtn);

    // Row 4 — Medium Checkboxes (Raw / Photo / 3D CGI / Anime)
    const medRow = document.createElement("div"); medRow.className = "ssg-aud-row";
    const medBoxes = new Map();
    for (const mb of MEDIA_BANDS) {
        const lbl = document.createElement("label");
        lbl.className = "ssg-aud-med-chip";
        lbl.title = `Toggle ${mb.label} medium pass`;
        const cb = document.createElement("input");
        cb.type = "checkbox";
        const sp = document.createElement("span");
        sp.textContent = mb.short;
        lbl.append(cb, sp);
        medRow.appendChild(lbl);
        medBoxes.set(mb.key, { cb, lbl });
    }

    // Row 5 — Seed Controls
    const seedRow = document.createElement("div"); seedRow.className = "ssg-aud-row";
    const seedLbl = document.createElement("span"); seedLbl.className = "ssg-aud-lbl"; seedLbl.textContent = "Seed";
    const seedIn = document.createElement("input"); seedIn.type = "number"; seedIn.className = "ssg-aud-in"; seedIn.style.cssText = "flex:1;min-width:0;";
    const bankBtn = document.createElement("button");
    bankBtn.type = "button"; bankBtn.className = "ssg-aud-btn"; bankBtn.textContent = "S1"; bankBtn.title = "Cycle curated 5-seed benchmark bank";
    const lockBtn = document.createElement("button");
    lockBtn.type = "button"; lockBtn.className = "ssg-aud-btn"; lockBtn.title = "Toggle Lock / Randomize Seed";
    seedRow.append(seedLbl, seedIn, bankBtn, lockBtn);

    // Row 6 — Actions
    const actionRow = document.createElement("div"); actionRow.className = "ssg-aud-row";
    const runStopBtn = document.createElement("button");
    runStopBtn.type = "button"; runStopBtn.className = "ssg-aud-btn run ssg-aud-action"; runStopBtn.style.flex = "1";
    const callGridBtn = document.createElement("button");
    callGridBtn.type = "button"; callGridBtn.className = "ssg-aud-btn cyan ssg-aud-action"; callGridBtn.style.flex = "1"; callGridBtn.textContent = "🖼 Call Grid";
    actionRow.append(runStopBtn, callGridBtn);

    // Row 7 — Footer Telemetry
    const progWrap = document.createElement("div"); progWrap.className = "ssg-aud-prog-wrap";
    const progFill = document.createElement("div"); progFill.className = "ssg-aud-prog-fill";
    const progTxt = document.createElement("div"); progTxt.className = "ssg-aud-prog-txt";
    progWrap.append(progFill, progTxt);

    const subStatus = document.createElement("div"); subStatus.className = "ssg-aud-substatus";

    root.append(topRow, modeRow, loraRow, medRow, seedRow, actionRow, progWrap, subStatus);
    return { root, statusBanner, ratingBtn, presetSel, loraPickBtn, medBoxes, seedIn, bankBtn, lockBtn, runStopBtn, callGridBtn, progFill, progTxt, subStatus };
}

function buildAuditionNodeFace(node) {
    ensureAuditionStyles();
    suppressDomManifest(node, ["deck_config"]);
    while (node.inputs && node.inputs.length > 0) node.removeInput(0);
    while (node.outputs && node.outputs.length > 0) node.removeOutput(0);

    const els = createNodeFaceElements();
    els.callGridBtn.onclick = (e) => { e.stopPropagation(); triggerAuditionBtnFlash(els.callGridBtn); openAuditionModal(true); };

    els.ratingBtn.onclick = (e) => {
        e.stopPropagation();
        _store.nsfwEnabled = !_store.nsfwEnabled;
        _store.presetId = (_store.nsfwEnabled ? PRESETS_BY_MODE.nsfw : PRESETS_BY_MODE.sfw)[0].id;
        persistConfigToNodes();
        if (_store.loraName && _store.loraName !== "None") fetchLoraTriggers(_store.loraName, false);
        notifyAllViews();
    };
    els.presetSel.onchange = (e) => {
        e.stopPropagation();
        _store.presetId = els.presetSel.value;
        persistConfigToNodes();
        notifyAllViews();
    };
    els.loraPickBtn.onclick = (e) => {
        e.stopPropagation();
        openCharacterLoraTreePicker();
    };
    for (const [key, { cb, lbl }] of els.medBoxes.entries()) {
        lbl.onclick = (e) => e.stopPropagation();
        cb.onclick = (e) => e.stopPropagation();
        cb.onchange = (e) => {
            e.stopPropagation();
            if (cb.checked) _store.selectedMedia.add(key);
            else if (_store.selectedMedia.size > 1) _store.selectedMedia.delete(key);
            else { cb.checked = true; return; }
            persistConfigToNodes();
            notifyAllViews();
        };
    }
    els.seedIn.onchange = (e) => {
        e.stopPropagation();
        _store.seed = Math.max(0, parseInt(els.seedIn.value, 10) || CURATED_SEED_BANK[0]);
        _store.seedLocked = true;
        persistConfigToNodes();
        notifyAllViews();
    };
    els.bankBtn.onclick = (e) => {
        e.stopPropagation();
        const idx = CURATED_SEED_BANK.indexOf(Number(_store.seed));
        _store.seed = CURATED_SEED_BANK[(idx + 1) % CURATED_SEED_BANK.length];
        _store.seedLocked = true;
        persistConfigToNodes();
        notifyAllViews();
    };
    els.lockBtn.onclick = (e) => {
        e.stopPropagation();
        _store.seedLocked = !_store.seedLocked;
        if (!_store.seedLocked) _store.seed = Math.floor(Math.random() * 2147483647);
        persistConfigToNodes();
        notifyAllViews();
    };
    els.runStopBtn.onclick = async (e) => {
        e.stopPropagation();
        triggerAuditionBtnFlash(els.runStopBtn);
        if (_store.status.running) {
            await stopAuditionRun();
        } else {
            if (_store.selectedModels.size === 0) {
                openAuditionModal(true);
                return;
            }
            const res = await startAuditionRun();
            if (!res?.ok) {
                els.subStatus.style.color = AW_RED;
                els.subStatus.textContent = res?.error || "Failed to start audition.";
            }
        }
    };

    const domWidget = node.addDOMWidget("ssg_model_audition_deck", "custom", els.root, {
        serialize: false,
        hideOnZoom: false,
        getMinHeight: () => AUDITION_NODE_HEIGHT - 34
    });
    if (domWidget) {
        domWidget.computeSize = () => [AUDITION_NODE_WIDTH, AUDITION_NODE_HEIGHT - 34];
    }
    node.computeSize = () => [AUDITION_NODE_WIDTH, AUDITION_NODE_HEIGHT];
    node.size = [AUDITION_NODE_WIDTH, AUDITION_NODE_HEIGHT];

    node._ssgRenderAuditionFace = function () {
        const selCount = _store.selectedModels.size;
        const activeMed = getActiveMediaList();
        els.statusBanner.textContent = selCount > 0
            ? `${selCount} MODEL${selCount === 1 ? "" : "S"} • ${activeMed.length}M (${selCount * activeMed.length} RENDERS)`
            : `0 MODELS SELECTED • ${_store.models.length} AVAIL`;

        els.ratingBtn.textContent = _store.nsfwEnabled ? "🔞 NSFW" : "🛡 SFW";
        els.ratingBtn.className = _store.nsfwEnabled ? "ssg-aud-btn stop ssg-aud-rating" : "ssg-aud-btn run ssg-aud-rating";
        const modeList = _store.nsfwEnabled ? PRESETS_BY_MODE.nsfw : PRESETS_BY_MODE.sfw;
        if (!modeList.some(p => p.id === _store.presetId)) _store.presetId = modeList[0].id;
        els.presetSel.innerHTML = "";
        for (const p of modeList) {
            const o = document.createElement("option");
            o.value = p.id; o.textContent = p.label; o.selected = _store.presetId === p.id;
            els.presetSel.appendChild(o);
        }

        const hasLoraFace = Boolean(_store.loraName && _store.loraName !== "None");
        els.loraPickBtn.textContent = formatLoraPickerLabel(_store.loraName);
        els.loraPickBtn.title = hasLoraFace ? `${_store.loraName} (Click to browse LoRA folder tree)` : "Browse Character LoRAs in folder tree";
        els.loraPickBtn.className = hasLoraFace ? "ssg-aud-btn cyan" : "ssg-aud-btn";

        for (const [k, { cb, lbl }] of els.medBoxes.entries()) {
            const on = _store.selectedMedia.has(k);
            cb.checked = on;
            lbl.classList.toggle("active", on);
        }

        els.seedIn.value = String(_store.seed);
        const bankIdx = CURATED_SEED_BANK.indexOf(Number(_store.seed));
        els.bankBtn.textContent = bankIdx >= 0 ? `S${bankIdx + 1}` : "S★";
        els.lockBtn.textContent = _store.seedLocked ? "🔒" : "🎲";
        els.lockBtn.className = _store.seedLocked ? "ssg-aud-btn cyan" : "ssg-aud-btn";

        const st = _store.status;
        const isRunning = Boolean(st.running);
        els.runStopBtn.className = isRunning ? "ssg-aud-btn stop ssg-aud-action" : "ssg-aud-btn run ssg-aud-action";
        els.runStopBtn.textContent = isRunning ? "⏹ Stop" : "▶ Run Audition";

        const done = Number(st.completed) || 0;
        const tot = Number(st.total) || 0;
        const pct = tot > 0 ? Math.min(100, Math.round((done / tot) * 100)) : 0;
        els.progFill.style.width = `${pct}%`;
        els.progTxt.textContent = tot > 0 ? `${done} / ${tot} renders (${pct}%)` : "0 / 0 renders • Ready";

        els.subStatus.style.color = isRunning ? AW_EMERALD : "#94a3b8";
        if (isRunning) {
            const curName = (st.current_model || "").split("/").pop() || "";
            els.subStatus.textContent = `[${(st.current_medium_label || "").toUpperCase()}] ${curName}`;
        } else if (st.status === "completed" && tot > 0) {
            els.subStatus.textContent = `Completed ${done} renders • Open Call Grid to inspect & quarantine`;
        } else if (st.status === "stopped") {
            els.subStatus.textContent = `Stopped at ${done}/${tot} renders (VRAM purged)`;
        } else {
            els.subStatus.textContent = _store.loraTriggers.length
                ? `${_store.nsfwEnabled ? "NSFW" : "SFW"} Triggers: ${_store.loraTriggers.slice(0, 3).join(", ")}`
                : `${activeMed.map(m => m.short).join(" → ")} • Auto Sidecar→Matrix`;
        }
    };

    node._ssgRenderAuditionFace();
}

app.registerExtension({
    name: "SSG.SmartModules.ModelAudition",
    async setup() {
        installAuditionWebSocket();
    },
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if ((nodeData?.name || "") !== "SSGModelAudition") return;
        const origCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            if (origCreated) origCreated.apply(this, arguments);
            this.title = "SSG Model Audition";
            this.resizable = false;
            buildAuditionNodeFace(this);
            fetchAuditionCatalog();
            fetchAuditionStatus();
        };

        const origConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            if (origConfigure) origConfigure.apply(this, arguments);
            restoreConfigFromNode(this);
            if (_store.loraName && _store.loraName !== "None") {
                fetchLoraTriggers(_store.loraName);
            }
            notifyAllViews();
        };
    }
});








