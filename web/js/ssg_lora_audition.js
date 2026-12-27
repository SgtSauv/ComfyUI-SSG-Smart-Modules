// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_lora_audition.js
// Status: Standalone 380px Duplicate-Character LoRA Audition Deck & Full-Screen
//         Alienware Single-Checkpoint Cull & Quarantine Modal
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
import { resolveModelVariantBadge, sniffModelArchitecture, getTaxonomySpec } from "./ssg_bus.js";

const AW_CYAN = "#00E1FF";
const AW_EMERALD = "#00FF88";
const AW_AMBER = "#F59E0B";
const AW_RED = "#FF3B5C";
const STYLE_ID = "ssg-lora-audition-styles";
const NODE_W = CHASSIS_WIDTH_DECK;
const NODE_H = 260;
const HOVER_PREVIEW_DELAY_MS = 475;

const CURATED_SEED_BANK = [420691337, 104857623, 738492015, 294718362, 885124903];

const MEDIA_BANDS = [
    { key: "raw", label: "None (Raw)", short: "Raw" },
    { key: "photo", label: "Photorealism", short: "Photo" },
    { key: "3d", label: "3D CGI", short: "3D CGI" },
    { key: "anime", label: "Anime", short: "Anime" }
];

const PRESETS_BY_MODE = {
    sfw: [
        { id: "sfw_cyberpunk_street", label: "Cyberpunk Rain Street" },
        { id: "sfw_alpine_meadow", label: "Sunlit Alpine Meadow" },
        { id: "sfw_royal_courtyard", label: "Royal Stone Courtyard" }
    ],
    nsfw: [
        { id: "nsfw_hot_spring", label: "Open-Air Hot Spring" },
        { id: "nsfw_solo_explicit", label: "Solo Explicit Anatomy" },
        { id: "nsfw_neon_boudoir", label: "Neon Cyberpunk Boudoir" }
    ]
};

const _store = {
    family: "ALL",
    nsfwEnabled: false,
    presetId: "sfw_cyberpunk_street",
    selectedMedia: new Set(["raw"]),
    seed: CURATED_SEED_BANK[0],
    seedLocked: true,
    clusters: [],
    duplicateClusters: [],
    singleLoras: [],
    checkpoints: [],
    allCheckpointFamilies: [],
    matrixFamilies: [],
    selectedCheckpoint: "",
    selectedLoras: new Set(),
    loraViewMode: "tree",
    expandedLoraFolders: new Set(),
    expandedCkptFolders: new Set(),
    ckptSearchQuery: "",
    searchQuery: "",
    ignoreWords: [],
    ignorePanelOpen: false,
    ignoreBusy: false,
    quarantineSet: new Set(),
    status: {
        running: false, stopping: false, status: "idle", session_id: "",
        completed: 0, total: 0, current_checkpoint: "", current_medium_label: "",
        current_lora: "", results: [], errors: [], sessions: []
    },
    viewingSessionId: "",
    viewingResults: [],
    loaded: false
};

let _wsHooked = false;
let _activeModalEl = null;
let _activeModalRefresh = null;
let _scanInFlight = null;
let _scanInFlightKey = "";
let _scanReqSeq = 0;

const _ckptPickerState = {
    isOpening: false,
    sessionToken: 0,
    loadingModalEl: null,
    activeExplorerEl: null,
    closeLoading: null
};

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

function resolveCheckpointTargetLoraKey(ckptRel) {
    const clean = String(ckptRel || "").replace(/\\/g, "/").trim();
    if (!clean || clean === "None") return "";
    const lower = clean.toLowerCase();
    const hit = (_store.checkpoints || []).find(
        c => String(c.rel_path || "").replace(/\\/g, "/").toLowerCase() === lower
    );
    if (hit) {
        const direct = normalizeFamilyKey(hit.target_lora_key || "");
        if (direct) return direct;
        if (hit.family_key) {
            const spec = getTaxonomySpec(hit.family_key);
            const fromSpec = normalizeFamilyKey(spec?.target_lora_key || hit.family_key);
            if (fromSpec) return fromSpec;
        }
    }
    const sniffed = sniffModelArchitecture(clean);
    const spec = getTaxonomySpec(sniffed);
    return normalizeFamilyKey(spec?.target_lora_key || sniffed);
}

function getActiveCheckpointFamilyFilter() {
    const selected = String(_store.selectedCheckpoint || "").trim();
    if (!selected || selected === "None") {
        return { active: false, familyKeys: new Set(), primaryKey: "", label: "", checkpoint: "" };
    }
    const key = resolveCheckpointTargetLoraKey(selected);
    const familyKeys = new Set(key ? [key] : []);
    return {
        active: Boolean(key),
        familyKeys,
        primaryKey: key || "",
        label: key ? formatFamilyDisplayLabel(key) : "",
        checkpoint: selected
    };
}

function isLoraCompatibleWithFamilySet(lora, familyKeys) {
    if (!familyKeys || familyKeys.size === 0) return true;
    const lf = normalizeFamilyKey(lora?.lora_family || lora?.family_key || "");
    if (!lf) return true;
    if (familyKeys.has(lf)) return true;
    if (lf === "chroma" && familyKeys.has("flux")) return true;
    if (lf === "flux" && familyKeys.has("chroma")) return true;
    return false;
}

function getFilteredLoraClusters() {
    const fState = getActiveCheckpointFamilyFilter();
    if (!fState.active) return _store.clusters || [];
    const out = [];
    for (const cl of (_store.clusters || [])) {
        const compat = (cl.loras || []).filter(l => isLoraCompatibleWithFamilySet(l, fState.familyKeys));
        if (!compat.length) continue;
        const totalBytes = compat.reduce((acc, l) => acc + (Number(l.size_bytes) || 0), 0);
        out.push({
            ...cl,
            loras: compat,
            count: compat.length,
            is_duplicate: compat.length >= 2,
            total_bytes: totalBytes,
            total_mb: Number((totalBytes / (1024 ** 2)).toFixed(1))
        });
    }
    out.sort((a, b) => {
        if (a.is_duplicate !== b.is_duplicate) return a.is_duplicate ? -1 : 1;
        if (b.count !== a.count) return b.count - a.count;
        return String(a.character_display || "").localeCompare(String(b.character_display || ""));
    });
    return out;
}

function formatSizeMbGb(bytes) {
    const b = Number(bytes) || 0;
    if (b >= 1024 * 1024 * 1024) return `${(b / (1024 ** 3)).toFixed(2)} GB`;
    return `${(b / (1024 ** 2)).toFixed(1)} MB`;
}

function getActiveMedia() {
    const list = MEDIA_BANDS.filter(m => _store.selectedMedia.has(m.key));
    return list.length ? list : [MEDIA_BANDS[0]];
}

function getLoraAuditionNodes(appInst = app) {
    return (appInst?.graph?._nodes || []).filter(
        n => n && (n.type === "SSGLoraAudition" || n.comfyClass === "SSGLoraAudition")
    );
}

function persistConfigToNodes() {
    const activeFilter = getActiveCheckpointFamilyFilter();
    _store.family = activeFilter.primaryKey || "ALL";
    const ckpt = _store.selectedCheckpoint && _store.selectedCheckpoint !== "None" ? _store.selectedCheckpoint : "";
    const payload = JSON.stringify({
        family: _store.family,
        nsfwEnabled: Boolean(_store.nsfwEnabled),
        presetId: _store.presetId,
        selectedMedia: Array.from(_store.selectedMedia),
        seed: _store.seed,
        seedLocked: Boolean(_store.seedLocked),
        selectedCheckpoint: ckpt,
        selectedCheckpoints: ckpt ? [ckpt] : [],
        selectedLoras: Array.from(_store.selectedLoras)
    });
    for (const node of getLoraAuditionNodes(app)) {
        const w = node.widgets?.find(x => x.name === "deck_config");
        if (w) {
            if (typeof w.setValue === "function") w.setValue(payload);
            else w.value = payload;
        }
        node.properties = node.properties || {};
        node.properties.ssg_lora_audition_config = payload;
    }
}

function notifyAllViews() {
    for (const node of getLoraAuditionNodes(app)) {
        if (typeof node._ssgRenderLoraAuditionFace === "function") node._ssgRenderLoraAuditionFace();
    }
    if (typeof _activeModalRefresh === "function") _activeModalRefresh();
}

const LAUD_CSS_A = `
.ssg-laud-deck{width:100%;height:100%;display:flex;flex-direction:column;gap:5px;padding:0 3px 2px;box-sizing:border-box;font-family:monospace;color:#e2e8f0;user-select:none;overflow:hidden}
.ssg-laud-row{display:flex;align-items:center;gap:6px;width:100%;box-sizing:border-box}
.ssg-laud-pill{flex:1;min-width:0;height:26px;line-height:24px;box-sizing:border-box;background:#0A0D13;border:1px solid rgba(0,225,255,.45);color:${AW_CYAN};border-radius:4px;padding:0 8px;font-size:10.5px;font-weight:700;text-align:center;cursor:default;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-laud-lbl{font-size:9px;color:#94a3b8;text-transform:uppercase;letter-spacing:.5px;flex-shrink:0}
.ssg-laud-sel,.ssg-laud-in{height:26px;box-sizing:border-box;background:#0D1117;border:1px solid #263142;color:#f1f5f9;border-radius:4px;font-family:monospace;font-size:11px;padding:3px 7px;outline:none}
.ssg-laud-sel:focus,.ssg-laud-in:focus{border-color:${AW_CYAN}}
.ssg-laud-btn{height:26px;box-sizing:border-box;background:#0D1117;border:1px solid #334155;color:#e2e8f0;border-radius:4px;font-family:monospace;font-size:10.5px;font-weight:700;padding:4px 9px;cursor:pointer;transition:all .14s ease;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;gap:4px}
.ssg-laud-btn:hover:not(:disabled){border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.10)}
.ssg-laud-btn:disabled{opacity:.42;cursor:not-allowed}
.ssg-laud-btn.run{background:rgba(0,255,136,.14);border-color:${AW_EMERALD};color:${AW_EMERALD}}
.ssg-laud-btn.run:hover:not(:disabled){background:rgba(0,255,136,.24);box-shadow:0 0 12px rgba(0,255,136,.28)}
.ssg-laud-btn.stop{background:rgba(255,59,92,.16);border-color:${AW_RED};color:${AW_RED}}
.ssg-laud-btn.cyan{background:rgba(0,225,255,.12);border-color:${AW_CYAN};color:${AW_CYAN}}
.ssg-laud-btn.amber{background:rgba(245,158,11,.14);border-color:${AW_AMBER};color:${AW_AMBER}}
.ssg-laud-btn.danger{background:rgba(255,59,92,.18);border-color:${AW_RED};color:#fff;box-shadow:0 0 14px rgba(255,59,92,.28)}
.ssg-laud-btn.danger:hover:not(:disabled){background:rgba(255,59,92,.34);color:#fff;border-color:#ff6b84}
.ssg-laud-deck .ssg-laud-btn:not(.ssg-laud-rating){background:#0D1117}
.ssg-laud-deck .ssg-laud-btn.run:not(.ssg-laud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(0,255,136,.32)}
.ssg-laud-deck .ssg-laud-btn.stop:not(.ssg-laud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(255,59,92,.34)}
.ssg-laud-deck .ssg-laud-btn.cyan:not(.ssg-laud-rating):hover:not(:disabled){background:#0D1117;box-shadow:0 0 10px rgba(0,225,255,.32)}
.ssg-laud-deck .ssg-laud-btn.ssg-laud-action:active:not(:disabled){transition-duration:.04s}
.ssg-laud-deck .ssg-laud-btn.run.ssg-laud-action:active:not(:disabled){background:rgba(0,255,136,.24);box-shadow:0 0 14px rgba(0,255,136,.58),inset 0 0 8px rgba(0,255,136,.28);color:#d1fae5}
.ssg-laud-deck .ssg-laud-btn.stop.ssg-laud-action:active:not(:disabled){background:rgba(255,59,92,.26);box-shadow:0 0 14px rgba(255,59,92,.58),inset 0 0 8px rgba(255,59,92,.28);color:#ffe4e6}
.ssg-laud-deck .ssg-laud-btn.cyan.ssg-laud-action:active:not(:disabled){background:rgba(0,225,255,.24);box-shadow:0 0 14px rgba(0,225,255,.58),inset 0 0 8px rgba(0,225,255,.28);color:#e0faff}
@keyframes ssg-laud-flash-emerald{0%{background:rgba(0,255,136,.28);box-shadow:0 0 16px rgba(0,255,136,.65),inset 0 0 8px rgba(0,255,136,.30)}100%{background:#0D1117;box-shadow:none}}
@keyframes ssg-laud-flash-red{0%{background:rgba(255,59,92,.30);box-shadow:0 0 16px rgba(255,59,92,.65),inset 0 0 8px rgba(255,59,92,.30)}100%{background:#0D1117;box-shadow:none}}
@keyframes ssg-laud-flash-cyan{0%{background:rgba(0,225,255,.28);box-shadow:0 0 16px rgba(0,225,255,.65),inset 0 0 8px rgba(0,225,255,.30)}100%{background:#0D1117;box-shadow:none}}
.ssg-laud-deck .ssg-laud-btn.ssg-laud-action.is-flash-run{animation:ssg-laud-flash-emerald .24s ease-out}
.ssg-laud-deck .ssg-laud-btn.ssg-laud-action.is-flash-stop{animation:ssg-laud-flash-red .24s ease-out}
.ssg-laud-deck .ssg-laud-btn.ssg-laud-action.is-flash-cyan{animation:ssg-laud-flash-cyan .24s ease-out}
.ssg-laud-med-chip{flex:1;min-width:0;height:26px;box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:4px;padding:0 4px;background:#0D1117;border:1px solid #263447;border-radius:4px;font-size:10px;font-weight:700;color:#94a3b8;cursor:pointer;white-space:nowrap;transition:all .12s ease}
.ssg-laud-med-chip:hover{border-color:rgba(0,225,255,.55);color:#e2e8f0}
.ssg-laud-med-chip.active{border-color:${AW_CYAN};color:${AW_CYAN};background:#0D1117}
.ssg-laud-med-chip input{margin:0;accent-color:${AW_CYAN};cursor:pointer}
.ssg-laud-prog{width:100%;height:16px;background:#070A0F;border:1px solid #1E293B;border-radius:4px;overflow:hidden;position:relative}
.ssg-laud-prog-fill{height:100%;width:0%;background:linear-gradient(90deg,rgba(0,225,255,.65),rgba(0,255,136,.75));transition:width .22s ease}
.ssg-laud-prog-txt{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:9.5px;font-weight:700;color:#f8fafc;text-shadow:0 1px 2px #000}
.ssg-laud-sub{font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center}
.ssg-laud-backdrop{position:fixed;inset:0;z-index:100215;background:rgba(4,6,10,.86);backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:14px;box-sizing:border-box}
.ssg-laud-modal{width:96vw;height:94vh;max-width:1860px;background:#0B0D10;border:1px solid rgba(0,225,255,.45);border-radius:10px;box-shadow:0 24px 64px rgba(0,0,0,.82),0 0 28px rgba(0,225,255,.14);display:flex;flex-direction:column;overflow:hidden;font-family:monospace;color:#e2e8f0}
.ssg-laud-hdr,.ssg-laud-footer{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 16px;background:#0E131A;flex-shrink:0;flex-wrap:wrap}
.ssg-laud-hdr{border-bottom:1px solid #1E293B}
.ssg-laud-footer{border-top:1px solid #1E293B}
.ssg-laud-title{font-size:13.5px;font-weight:800;letter-spacing:.08em;color:${AW_CYAN};display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.ssg-laud-badge{font-size:10px;font-weight:700;padding:2px 8px;border-radius:999px;background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.45);color:${AW_CYAN}}
`;

const LAUD_CSS_B = `
.ssg-laud-body{position:relative;display:flex;flex:1;min-height:0;overflow:hidden}
.ssg-laud-sidebar{width:33%;min-width:320px;max-width:540px;flex-shrink:0;background:#0D1117;border-right:1px solid #1E293B;display:flex;flex-direction:column;overflow:hidden;box-sizing:border-box}
.ssg-laud-sidebar.collapsed{width:34px;min-width:34px;max-width:34px;align-items:center;background:#0A0E14}
.ssg-laud-sb-inner{display:flex;flex-direction:column;flex:1;min-height:0;padding:10px 12px;gap:8px;box-sizing:border-box;width:100%}
.ssg-laud-sidebar.collapsed .ssg-laud-sb-inner{display:none}
.ssg-laud-sb-rail{display:none;width:100%;height:100%;background:transparent;border:none;color:${AW_CYAN};cursor:pointer;font-family:monospace;font-size:11px;font-weight:800;writing-mode:vertical-rl;text-orientation:mixed;letter-spacing:.12em;align-items:center;justify-content:center;gap:6px;padding:8px 0}
.ssg-laud-sb-rail:hover{background:rgba(0,225,255,.10)}
.ssg-laud-sidebar.collapsed .ssg-laud-sb-rail{display:flex}
.ssg-laud-sb-hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0}
.ssg-laud-sb-title{font-size:11px;font-weight:800;letter-spacing:.06em;color:#f8fafc;display:flex;align-items:center;gap:6px}
.ssg-laud-sb-bar{display:flex;align-items:center;gap:5px;flex-wrap:wrap;flex-shrink:0}
.ssg-laud-filter-pill{display:none;align-items:center;justify-content:space-between;gap:6px;padding:4px 8px;border-radius:4px;background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.40);color:${AW_CYAN};font-size:10px;font-weight:700;flex-shrink:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-laud-filter-pill.active{display:flex}
.ssg-laud-sb-tree{flex:1;min-height:0;overflow-y:auto;display:flex;flex-direction:column;gap:6px}
.ssg-laud-hover-pop{position:absolute;z-index:40;pointer-events:none;display:none;flex-direction:column;gap:6px;padding:8px;box-sizing:border-box;background:rgba(9,13,19,.97);border:1px solid rgba(0,225,255,.55);border-radius:8px;box-shadow:0 18px 48px rgba(0,0,0,.86),0 0 22px rgba(0,225,255,.16);opacity:0;transition:opacity .12s ease;max-width:456px;min-width:200px}
.ssg-laud-hover-pop.visible{opacity:1}
.ssg-laud-hover-media{display:flex;align-items:center;justify-content:center;background:#05070B;border:1px solid #1E293B;border-radius:5px;overflow:hidden;max-width:440px;max-height:440px}
.ssg-laud-hover-media img,.ssg-laud-hover-media video{display:block;max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain}
.ssg-laud-hover-meta{display:flex;flex-direction:column;gap:2px;min-width:0}
.ssg-laud-hover-name{font-size:11px;font-weight:800;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-laud-hover-sub{font-size:9.5px;color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ssg-laud-cluster{background:#0E141D;border:1px solid #1E293B;border-radius:6px;padding:7px 9px;display:flex;flex-direction:column;gap:5px}
.ssg-laud-cluster.dupe{border-color:rgba(245,158,11,.55)}
.ssg-laud-match-row{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;padding:3px 6px;border-radius:4px;background:rgba(10,14,20,.78);border:1px solid rgba(245,158,11,.24)}
.ssg-laud-match-badge{display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap;font-size:9.5px;font-weight:700;color:#fde68a;min-width:0}
.ssg-laud-match-lbl{color:#94a3b8;font-weight:600}
.ssg-laud-match-tok{display:inline-flex;align-items:center;padding:1px 5px;border-radius:3px;background:rgba(245,158,11,.14);border:1px solid rgba(245,158,11,.42);color:#fbbf24;font-family:monospace;font-size:9.5px;font-weight:700;cursor:pointer;transition:all .12s ease}
.ssg-laud-match-tok:hover:not(:disabled){background:rgba(255,59,92,.20);border-color:${AW_RED};color:#fecdd3}
.ssg-laud-match-tok:disabled{opacity:.5;cursor:not-allowed}
.ssg-laud-ignore-btn{height:20px;padding:1px 6px;font-size:9px;border-color:rgba(255,59,92,.48);color:#fda4af;background:rgba(255,59,92,.10)}
.ssg-laud-ignore-btn:hover:not(:disabled){border-color:${AW_RED};color:#fff;background:rgba(255,59,92,.26)}
.ssg-laud-ignore-panel{display:none;flex-direction:column;gap:6px;padding:8px 9px;border-radius:6px;background:#0A0F16;border:1px solid rgba(0,225,255,.42);box-shadow:0 8px 24px rgba(0,0,0,.45);flex-shrink:0}
.ssg-laud-ignore-panel.open{display:flex}
.ssg-laud-ignore-hdr{display:flex;align-items:center;justify-content:space-between;gap:6px;font-size:10px;font-weight:800;color:${AW_CYAN};letter-spacing:.05em}
.ssg-laud-ignore-hint{font-size:9.5px;color:#94a3b8;line-height:1.35}
.ssg-laud-ignore-chips{display:flex;flex-wrap:wrap;gap:5px;max-height:92px;overflow-y:auto;padding-top:2px}
.ssg-laud-ignore-chip{display:inline-flex;align-items:center;gap:4px;padding:2px 6px;border-radius:999px;background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.42);color:#e2e8f0;font-size:10px;font-weight:700}
.ssg-laud-chip-x{background:transparent;border:none;color:#fda4af;cursor:pointer;font-family:monospace;font-size:11px;font-weight:800;line-height:1;padding:0 2px;border-radius:3px}
.ssg-laud-chip-x:hover:not(:disabled){color:#fff;background:rgba(255,59,92,.35)}
.ssg-laud-chip-x:disabled{opacity:.45;cursor:not-allowed}
.ssg-laud-chk{display:flex;align-items:center;gap:6px;padding:4px 7px;background:#0F141D;border:1px solid #1E293B;border-radius:4px;cursor:pointer;font-size:10.5px}
.ssg-laud-chk.selected{border-color:${AW_CYAN};background:rgba(0,225,255,.09)}
.ssg-laud-results{flex:1;min-width:0;min-height:0;overflow-y:auto;padding:14px 16px;display:flex;flex-direction:column;gap:18px}
.ssg-laud-band-hdr{display:flex;align-items:center;justify-content:space-between;padding:6px 10px;background:#0E141D;border-left:3px solid ${AW_CYAN};border-radius:4px;font-size:12px;font-weight:800;color:#f8fafc}
.ssg-laud-subhdr{font-size:10.5px;font-weight:700;color:#94a3b8;padding:2px 6px;border-left:2px solid #334155;margin-top:4px}
.ssg-laud-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:12px}
.ssg-laud-card{background:#0E131B;border:2px solid #1E293B;border-radius:8px;overflow:hidden;display:flex;flex-direction:column}
.ssg-laud-card.quarantined{border-color:${AW_RED}!important;box-shadow:0 0 18px rgba(255,59,92,.42);background:#1A0D13}
.ssg-laud-thumb-wrap{position:relative;aspect-ratio:1/1;background:#05070B;cursor:zoom-in;overflow:hidden}
.ssg-laud-thumb{width:100%;height:100%;object-fit:cover;display:block}
.ssg-laud-q-ribbon{display:none;position:absolute;top:8px;right:8px;background:rgba(255,59,92,.92);color:#fff;font-size:9.5px;font-weight:800;padding:3px 7px;border-radius:4px}
.ssg-laud-card.quarantined .ssg-laud-q-ribbon{display:inline-block}
.ssg-laud-q-label{display:flex;align-items:center;gap:6px;padding:4px 7px;border-radius:4px;background:#0A0E14;border:1px solid #263142;font-size:10px;font-weight:700;cursor:pointer;color:#cbd5e1}
.ssg-laud-card.quarantined .ssg-laud-q-label{border-color:${AW_RED};color:#ff8fa3;background:rgba(255,59,92,.14)}
.ssg-laud-lb{position:fixed;inset:0;z-index:100265;background:rgba(3,5,8,.95);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px;cursor:zoom-out}
.ssg-laud-lb-hud{position:fixed;top:14px;left:20px;right:20px;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 14px;background:rgba(11,13,16,.88);border:1px solid rgba(0,225,255,.45);border-radius:8px;cursor:default;flex-wrap:wrap}
.ssg-laud-lb-img{max-width:94vw;max-height:82vh;object-fit:contain;border-radius:6px;border:2px solid #1E293B;margin-top:40px}
.ssg-laud-lb-img.quarantined{border-color:${AW_RED};box-shadow:0 0 36px rgba(255,59,92,.5)}
.ssg-laud-confirm-back{position:fixed;inset:0;z-index:100275;background:rgba(3,5,8,.82);display:flex;align-items:center;justify-content:center;padding:16px}
.ssg-laud-confirm-box{width:520px;max-width:94vw;background:#0D1117;border:1px solid ${AW_RED};border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:12px}
.ssg-laud-picker-load-back{position:fixed;inset:0;z-index:100260;background:rgba(4,6,10,.78);backdrop-filter:blur(5px);display:flex;align-items:center;justify-content:center;padding:16px;box-sizing:border-box}
.ssg-laud-picker-load-box{width:460px;max-width:92vw;background:#0B0D10;border:1px solid rgba(0,225,255,.45);border-radius:10px;box-shadow:0 20px 56px rgba(0,0,0,.8),0 0 24px rgba(0,225,255,.14);font-family:monospace;color:#e2e8f0;overflow:hidden;display:flex;flex-direction:column}
.ssg-laud-picker-load-hdr{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 14px;background:#0E131A;border-bottom:1px solid #1E293B}
.ssg-laud-picker-load-body{padding:24px 18px;display:flex;flex-direction:column;align-items:center;gap:12px;text-align:center}
.ssg-laud-picker-spinner{width:26px;height:26px;border-radius:50%;border:2.5px solid rgba(0,225,255,.18);border-top-color:${AW_CYAN};animation:ssg-laud-spin .85s linear infinite}
@keyframes ssg-laud-spin{to{transform:rotate(360deg)}}
`;

function ensureLoraAuditionStyles() {
    ensureAlienwareModalStyles();
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = LAUD_CSS_A + LAUD_CSS_B;
    document.head.appendChild(style);
}

async function scanLoraDuplicates(force = false) {
    const reqKey = _store.nsfwEnabled ? "1" : "0";
    if (!force && _scanInFlight && _scanInFlightKey === reqKey) {
        return _scanInFlight;
    }
    const reqSeq = ++_scanReqSeq;
    const task = (async () => {
        try {
            const q = new URLSearchParams({ family: "ALL", nsfw: reqKey });
            const res = await fetch(`/ssg/lora_audition/scan?${q.toString()}`);
            if (!res.ok) return false;
            const data = await res.json();
            if (!data?.ok) return false;
            if (reqSeq !== _scanReqSeq) return true;
            _store.clusters = Array.isArray(data.clusters) ? data.clusters : [];
            _store.duplicateClusters = Array.isArray(data.duplicate_clusters) ? data.duplicate_clusters : [];
            _store.singleLoras = Array.isArray(data.single_loras) ? data.single_loras : [];
            _store.checkpoints = Array.isArray(data.checkpoints) ? data.checkpoints : [];
            _store.allCheckpointFamilies = Array.isArray(data.all_checkpoint_families) ? data.all_checkpoint_families : [];
            _store.matrixFamilies = Array.isArray(data.matrix_families) ? data.matrix_families : [];
            if (Array.isArray(data.ignore_words)) _store.ignoreWords = data.ignore_words;
            _store.loaded = true;

            const validCkpts = new Set(_store.checkpoints.map(c => c.rel_path));
            if (_store.selectedCheckpoint && !validCkpts.has(_store.selectedCheckpoint)) _store.selectedCheckpoint = "";
            const validLoras = new Set(_store.clusters.flatMap(c => c.loras.map(l => l.rel_path)));
            for (const l of Array.from(_store.selectedLoras)) if (!validLoras.has(l)) _store.selectedLoras.delete(l);
            for (const ql of Array.from(_store.quarantineSet)) if (!validLoras.has(ql)) _store.quarantineSet.delete(ql);
            notifyAllViews();
            return true;
        } catch (_) {
            return false;
        }
    })().finally(() => {
        if (_scanInFlight === task) {
            _scanInFlight = null;
            _scanInFlightKey = "";
        }
    });
    _scanInFlight = task;
    _scanInFlightKey = reqKey;
    return task;
}

async function fetchIgnoreWords() {
    try {
        const res = await fetch("/ssg/lora_audition/ignore_words");
        if (!res.ok) return _store.ignoreWords;
        const data = await res.json();
        if (data?.ok && Array.isArray(data.ignore_words)) {
            _store.ignoreWords = data.ignore_words;
            notifyAllViews();
        }
        return _store.ignoreWords;
    } catch (_) {
        return _store.ignoreWords;
    }
}

async function addIgnoreWord(rawWord) {
    const clean = String(rawWord || "").trim();
    if (!clean || _store.ignoreBusy) return { ok: false, error: "Enter a word to ignore." };
    _store.ignoreBusy = true;
    notifyAllViews();
    try {
        const res = await fetch("/ssg/lora_audition/ignore_words", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: "add", word: clean })
        });
        const data = await res.json();
        if (data?.ok && Array.isArray(data.ignore_words)) {
            _store.ignoreWords = data.ignore_words;
            await scanLoraDuplicates(true);
        }
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    } finally {
        _store.ignoreBusy = false;
        notifyAllViews();
    }
}

async function removeIgnoreWord(rawWord) {
    const clean = String(rawWord || "").trim();
    if (!clean || _store.ignoreBusy) return { ok: false, error: "Invalid word." };
    _store.ignoreBusy = true;
    notifyAllViews();
    try {
        const res = await fetch("/ssg/lora_audition/ignore_words", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: "remove", word: clean })
        });
        const data = await res.json();
        if (data?.ok && Array.isArray(data.ignore_words)) {
            _store.ignoreWords = data.ignore_words;
            await scanLoraDuplicates(true);
        }
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    } finally {
        _store.ignoreBusy = false;
        notifyAllViews();
    }
}

async function fetchLoraStatus() {
    try {
        const res = await fetch("/ssg/lora_audition/status");
        if (!res.ok) return;
        const data = await res.json();
        if (!data || typeof data !== "object") return;
        _store.status = { ..._store.status, ...data };
        if (!_store.viewingSessionId || _store.viewingSessionId === data.session_id) {
            _store.viewingSessionId = data.session_id || _store.viewingSessionId;
            if (Array.isArray(data.results)) _store.viewingResults = data.results;
        }
        notifyAllViews();
    } catch (_) {}
}

async function loadLoraSessionById(sessionId) {
    if (!sessionId) return;
    try {
        const res = await fetch(`/ssg/lora_audition/sessions?session=${encodeURIComponent(sessionId)}`);
        if (!res.ok) return;
        const data = await res.json();
        if (data?.ok && data.session) {
            _store.viewingSessionId = sessionId;
            _store.viewingResults = Array.isArray(data.session.results) ? data.session.results : [];
            notifyAllViews();
        }
    } catch (_) {}
}

async function startLoraRun() {
    const checkpoint = String(_store.selectedCheckpoint || "").trim();
    const loras = Array.from(_store.selectedLoras);
    if (!checkpoint || checkpoint === "None") return { ok: false, error: "Select a Model / Checkpoint on the node face first." };
    if (loras.length === 0) return { ok: false, error: "Select at least one character LoRA (or click Select All Dupes)." };
    const activeFilter = getActiveCheckpointFamilyFilter();
    const effectiveFamily = activeFilter.primaryKey || "ALL";
    _store.family = effectiveFamily;
    persistConfigToNodes();
    try {
        const res = await fetch("/ssg/lora_audition/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                checkpoint,
                loras,
                family: effectiveFamily,
                media: getActiveMedia().map(m => m.key),
                nsfw_enabled: Boolean(_store.nsfwEnabled),
                preset_id: _store.presetId,
                seed: Number(_store.seed) || CURATED_SEED_BANK[0],
                seed_locked: Boolean(_store.seedLocked)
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

async function stopLoraRun() {
    try {
        const res = await fetch("/ssg/lora_audition/stop", { method: "POST" });
        const data = await res.json();
        await fetchLoraStatus();
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    }
}

async function executeQuarantineLoras() {
    const targets = Array.from(_store.quarantineSet);
    if (!targets.length) return { ok: false, error: "No LoRAs marked for quarantine." };
    try {
        const res = await fetch("/ssg/lora_audition/quarantine", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ loras: targets })
        });
        const data = await res.json();
        if (data?.ok) {
            const movedSet = new Set((data.quarantined_loras || []).map(p => String(p).toLowerCase()));
            for (const q of Array.from(_store.quarantineSet)) if (movedSet.has(q.toLowerCase())) _store.quarantineSet.delete(q);
            for (const s of Array.from(_store.selectedLoras)) if (movedSet.has(s.toLowerCase())) _store.selectedLoras.delete(s);
            _store.viewingResults = (_store.viewingResults || []).filter(r => !movedSet.has(String(r.lora_rel || "").toLowerCase()));
            persistConfigToNodes();
            await scanLoraDuplicates(true);
            await fetchLoraStatus();
        }
        return data;
    } catch (err) {
        return { ok: false, error: err.message };
    }
}

function installLoraWebSocket() {
    if (_wsHooked) return;
    _wsHooked = true;
    api.addEventListener("ssg_lora_audition_progress", (ev) => {
        const d = ev?.detail;
        if (!d || typeof d !== "object") return;
        const prev = _store.status.session_id;
        _store.status = { ..._store.status, ...d };
        if (!_store.viewingSessionId || _store.viewingSessionId === prev || _store.viewingSessionId === d.session_id) {
            _store.viewingSessionId = d.session_id || _store.viewingSessionId;
            if (Array.isArray(d.results)) _store.viewingResults = d.results;
        }
        notifyAllViews();
    });
}

function toggleLoraQuarantine(loraRel) {
    if (!loraRel) return;
    if (_store.quarantineSet.has(loraRel)) _store.quarantineSet.delete(loraRel);
    else _store.quarantineSet.add(loraRel);
    notifyAllViews();
}

function computeQuarantineStats() {
    let totalBytes = 0;
    const sizeMap = new Map();
    for (const c of _store.clusters) for (const l of (c.loras || [])) sizeMap.set(l.rel_path, Number(l.size_bytes) || 0);
    for (const r of (_store.viewingResults || [])) if (!sizeMap.has(r.lora_rel) && r.size_bytes) sizeMap.set(r.lora_rel, Number(r.size_bytes) || 0);
    for (const rel of _store.quarantineSet) totalBytes += sizeMap.get(rel) || 0;
    return { count: _store.quarantineSet.size, bytes: totalBytes, label: formatSizeMbGb(totalBytes) };
}

function openQuarantineConfirmDialog(onConfirm) {
    const stats = computeQuarantineStats();
    if (stats.count <= 0) return;

    const back = document.createElement("div");
    back.className = "ssg-laud-confirm-back";
    const box = document.createElement("div");
    box.className = "ssg-laud-confirm-box";

    const title = document.createElement("div");
    title.style.cssText = `font-size:13px;font-weight:800;color:${AW_RED};letter-spacing:.06em;`;
    title.textContent = `☣ CONFIRM LORA QUARANTINE (${stats.count} LORA${stats.count === 1 ? "" : "S"} • ${stats.label})`;

    const desc = document.createElement("div");
    desc.style.cssText = "font-size:11px;color:#cbd5e1;line-height:1.45;";
    desc.textContent = "Each checked LoRA and ALL matching sidecars/previews (.json, .civitai.info, .txt, .preview.png, .webp) will be moved into <loras_root>/_Quarantine/<subfolder>/.";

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
    cancelBtn.type = "button"; cancelBtn.className = "ssg-laud-btn"; cancelBtn.textContent = "Cancel";
    const goBtn = document.createElement("button");
    goBtn.type = "button"; goBtn.className = "ssg-laud-btn danger";
    goBtn.textContent = `☣ Quarantine ${stats.count} LoRA${stats.count === 1 ? "" : "s"}`;

    const close = () => { if (back.parentNode) back.parentNode.removeChild(back); };
    cancelBtn.onclick = close;
    back.onclick = (e) => { if (e.target === back) close(); };
    goBtn.onclick = () => { close(); onConfirm(); };

    actions.append(cancelBtn, goBtn);
    box.append(title, desc, listEl, actions);
    back.appendChild(box);
    document.body.appendChild(back);
}

function openLoraLightbox(initialItem, onSync) {
    const items = (_store.viewingResults || []).slice();
    if (!initialItem || !items.length) return;
    let curIdx = Math.max(0, items.findIndex(r => r.filename === initialItem.filename));

    const lb = document.createElement("div");
    lb.className = "ssg-laud-lb";
    const hud = document.createElement("div");
    hud.className = "ssg-laud-lb-hud";
    hud.addEventListener("click", (e) => e.stopPropagation());

    const infoLeft = document.createElement("div");
    infoLeft.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;";
    const charBadge = document.createElement("span"); charBadge.className = "ssg-laud-badge";
    const titleSpan = document.createElement("span"); titleSpan.style.cssText = "font-size:12px;font-weight:800;color:#f8fafc;";
    const metaSpan = document.createElement("span"); metaSpan.style.cssText = "font-size:10px;color:#94a3b8;";
    infoLeft.append(charBadge, titleSpan, metaSpan);

    const hudRight = document.createElement("div");
    hudRight.style.cssText = "display:flex;align-items:center;gap:8px;";
    const hint = document.createElement("span"); hint.style.cssText = "font-size:10px;color:#64748b;";
    hint.textContent = "←/→ Next • Q Quarantine • Click/Esc Shrink";
    const qBtn = document.createElement("button"); qBtn.type = "button"; qBtn.className = "ssg-laud-btn";
    hudRight.append(hint, qBtn);
    hud.append(infoLeft, hudRight);

    const imgEl = document.createElement("img");
    imgEl.className = "ssg-laud-lb-img";

    const renderLb = () => {
        const live = _store.viewingResults || [];
        if (!live.length) { closeLb(); return; }
        curIdx = ((curIdx % live.length) + live.length) % live.length;
        const cur = live[curIdx];
        const isQ = _store.quarantineSet.has(cur.lora_rel);
        charBadge.textContent = `${(cur.character_display || "CHAR").toUpperCase()} • ${(cur.medium_label || "RAW").toUpperCase()}`;
        titleSpan.textContent = cur.lora_name || cur.lora_rel;
        metaSpan.textContent = `CKPT: ${cur.checkpoint_name} • str ${cur.lora_strength} • ${formatSizeMbGb(cur.size_bytes)} • ${curIdx + 1}/${live.length}`;
        imgEl.src = cur.image_url;
        imgEl.classList.toggle("quarantined", isQ);
        qBtn.className = isQ ? "ssg-laud-btn danger" : "ssg-laud-btn";
        qBtn.textContent = isQ ? "☣ QUARANTINED [Q]" : "☐ Mark Quarantine [Q]";
    };

    const toggleCur = () => {
        const live = _store.viewingResults || [];
        const cur = live[curIdx];
        if (!cur) return;
        toggleLoraQuarantine(cur.lora_rel);
        renderLb();
        if (typeof onSync === "function") onSync();
    };
    qBtn.onclick = (e) => { e.stopPropagation(); toggleCur(); };

    const onKeyDown = (e) => {
        if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); closeLb(); }
        else if (e.key === "ArrowRight") { e.preventDefault(); e.stopImmediatePropagation(); curIdx++; renderLb(); }
        else if (e.key === "ArrowLeft") { e.preventDefault(); e.stopImmediatePropagation(); curIdx--; renderLb(); }
        else if (e.key === "q" || e.key === "Q") { e.preventDefault(); e.stopImmediatePropagation(); toggleCur(); }
    };
    const closeLb = () => {
        window.removeEventListener("keydown", onKeyDown, true);
        if (lb.parentNode) lb.parentNode.removeChild(lb);
    };

    lb.addEventListener("click", closeLb);
    window.addEventListener("keydown", onKeyDown, true);
    lb.append(hud, imgEl);
    document.body.appendChild(lb);
    renderLb();
}

function buildClusterCardEl(cl, onToggle) {
    const box = document.createElement("div");
    box.className = `ssg-laud-cluster ${cl.is_duplicate ? "dupe" : ""}`;
    const hdr = document.createElement("div"); hdr.className = "ssg-laud-row";
    const title = document.createElement("span");
    title.style.cssText = `font-size:11px;font-weight:800;color:${cl.is_duplicate ? AW_AMBER : "#cbd5e1"};flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;`;
    title.textContent = `${cl.character_display} ${cl.is_duplicate ? `(${cl.count} DUPES • ${cl.total_mb}MB)` : `(1 • ${cl.total_mb}MB)`}`;
    title.title = title.textContent;
    hdr.appendChild(title);
    if (cl.is_duplicate) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "ssg-laud-btn amber";
        b.style.padding = "2px 7px"; b.style.fontSize = "9.5px"; b.textContent = "Select All Duplicates";
        b.onclick = () => { for (const l of cl.loras) _store.selectedLoras.add(l.rel_path); onToggle(); };
        hdr.appendChild(b);
    }
    box.appendChild(hdr);

    const matchedTokens = Array.isArray(cl.matched_tokens) && cl.matched_tokens.length
        ? cl.matched_tokens.filter(Boolean)
        : String(cl.character_key || "").split(/\s+/).filter(Boolean);
    const primaryToken = String(cl.primary_match_token || matchedTokens[0] || "").trim();

    if (cl.is_duplicate && matchedTokens.length > 0) {
        const matchRow = document.createElement("div");
        matchRow.className = "ssg-laud-match-row";

        const badge = document.createElement("div");
        badge.className = "ssg-laud-match-badge";
        const lbl = document.createElement("span");
        lbl.className = "ssg-laud-match-lbl";
        lbl.textContent = "Matched:";
        badge.appendChild(lbl);

        for (const tok of matchedTokens) {
            const tokBtn = document.createElement("button");
            tokBtn.type = "button";
            tokBtn.className = "ssg-laud-match-tok";
            tokBtn.textContent = tok;
            tokBtn.disabled = Boolean(_store.ignoreBusy);
            tokBtn.title = `Click to ignore "${tok}" and re-scan clusters`;
            tokBtn.onclick = async (e) => {
                e.stopPropagation();
                await addIgnoreWord(tok);
            };
            badge.appendChild(tokBtn);
        }

        const ignBtn = document.createElement("button");
        ignBtn.type = "button";
        ignBtn.className = "ssg-laud-btn ssg-laud-ignore-btn";
        ignBtn.disabled = Boolean(_store.ignoreBusy) || !primaryToken;
        ignBtn.textContent = "Ignore Word";
        ignBtn.title = matchedTokens.length > 1
            ? `Ignore "${primaryToken}" and re-scan (or click any matched token badge)`
            : `Add "${primaryToken}" to ignore list and re-scan`;
        ignBtn.onclick = async (e) => {
            e.stopPropagation();
            if (!primaryToken) return;
            await addIgnoreWord(primaryToken);
        };

        matchRow.append(badge, ignBtn);
        box.appendChild(matchRow);
    }

    for (const l of cl.loras) {
        const row = document.createElement("label");
        const isSel = _store.selectedLoras.has(l.rel_path);
        row.className = `ssg-laud-chk ${isSel ? "selected" : ""}`;
        row.dataset.loraRel = l.rel_path;
        const cb = document.createElement("input");
        cb.type = "checkbox"; cb.checked = isSel; cb.style.accentColor = AW_CYAN;
        cb.onchange = () => { if (cb.checked) _store.selectedLoras.add(l.rel_path); else _store.selectedLoras.delete(l.rel_path); onToggle(); };
        const name = document.createElement("span");
        name.style.cssText = "flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
        name.textContent = l.clean_name;
        name.title = `${l.rel_path}\nTriggers: ${(l.triggers || []).join(", ")}`;
        const meta = document.createElement("span");
        meta.style.cssText = "font-size:9.5px;color:#94a3b8;flex-shrink:0;";
        meta.textContent = `str ${l.recommended_strength} • ${l.size_mb}MB`;
        row.append(cb, name, meta);
        box.appendChild(row);
    }
    return box;
}

function collectLorasFromClusters(clusters) {
    const out = [];
    const seen = new Set();
    for (const cl of (clusters || [])) {
        for (const l of (cl.loras || [])) {
            if (!l?.rel_path || seen.has(l.rel_path)) continue;
            seen.add(l.rel_path);
            out.push({
                ...l,
                is_duplicate: Boolean(cl.is_duplicate),
                cluster_count: Number(cl.count || 1),
                character_display: cl.character_display || ""
            });
        }
    }
    return out;
}

function collectAllLorasAnnotated() {
    return collectLorasFromClusters(_store.clusters || []);
}

function collectFilteredLorasAnnotated() {
    return collectLorasFromClusters(getFilteredLoraClusters());
}

function formatCheckpointPickerLabel(checkpoint) {
    const clean = String(checkpoint || "").trim();
    if (!clean || clean === "None") return "📁 None (Pick Model / Checkpoint...)";
    const base = clean.replace(/\\/g, "/").split("/").pop().replace(/\.[^/.]+$/, "");
    return `📁 ${base}`;
}

function focusExistingCheckpointPickerModal() {
    if (_ckptPickerState.activeExplorerEl && _ckptPickerState.activeExplorerEl.isConnected) {
        const searchIn = _ckptPickerState.activeExplorerEl.querySelector(".ssg-tree-search-input");
        if (searchIn && typeof searchIn.focus === "function") searchIn.focus();
        return true;
    }
    _ckptPickerState.activeExplorerEl = null;

    if (_ckptPickerState.loadingModalEl && _ckptPickerState.loadingModalEl.isConnected) {
        const focusEl = _ckptPickerState.loadingModalEl.querySelector("button");
        if (focusEl && typeof focusEl.focus === "function") focusEl.focus();
        return true;
    }
    _ckptPickerState.loadingModalEl = null;
    _ckptPickerState.closeLoading = null;
    return false;
}

function dismissCheckpointLoadingModal(userCancelled = false) {
    if (typeof _ckptPickerState.closeLoading === "function") {
        const closeFn = _ckptPickerState.closeLoading;
        _ckptPickerState.closeLoading = null;
        closeFn();
    } else if (_ckptPickerState.loadingModalEl?.parentNode) {
        _ckptPickerState.loadingModalEl.parentNode.removeChild(_ckptPickerState.loadingModalEl);
    }
    _ckptPickerState.loadingModalEl = null;
    _ckptPickerState.isOpening = false;
    if (userCancelled) {
        _ckptPickerState.sessionToken++;
    }
    notifyAllViews();
}

function launchCheckpointExplorer(onSync) {
    if (focusExistingCheckpointPickerModal()) return;
    const rawList = (_store.checkpoints || []).map(c => c.rel_path).filter(Boolean);
    const currentFirst = _store.selectedCheckpoint || "None";
    const beforeModals = new Set(document.querySelectorAll(".ssg-tree-explorer-modal"));
    openGlobalAssetTreeExplorer({
        title: "Select Model / Checkpoint",
        tagLabel: "CHECKPOINT",
        rawList,
        currentPath: currentFirst,
        assetKind: "model",
        allowNone: true,
        onSelect: (chosen) => {
            _ckptPickerState.activeExplorerEl = null;
            _store.selectedCheckpoint = (chosen && chosen !== "None") ? String(chosen).trim() : "";
            persistConfigToNodes();
            if (typeof onSync === "function") onSync();
            notifyAllViews();
        }
    });
    const afterModals = Array.from(document.querySelectorAll(".ssg-tree-explorer-modal"));
    const created = afterModals.find(el => !beforeModals.has(el)) || afterModals[afterModals.length - 1] || null;
    _ckptPickerState.activeExplorerEl = created;
}

function createCheckpointLoadingModal(onCancel, onRetry) {
    ensureLoraAuditionStyles();
    const back = document.createElement("div");
    back.className = "ssg-laud-picker-load-back";

    const box = document.createElement("div");
    box.className = "ssg-laud-picker-load-box";

    const hdr = document.createElement("div");
    hdr.className = "ssg-laud-picker-load-hdr";
    const titleWrap = document.createElement("div");
    titleWrap.className = "ssg-laud-title";
    titleWrap.style.fontSize = "12px";
    const titleTxt = document.createElement("span");
    titleTxt.textContent = "Select Model / Checkpoint";
    const tag = document.createElement("span");
    tag.className = "ssg-laud-badge";
    tag.textContent = "CHECKPOINT";
    titleWrap.append(titleTxt, tag);

    const closeX = document.createElement("button");
    closeX.type = "button";
    closeX.className = "ssg-laud-btn";
    closeX.style.cssText = "height:24px;padding:0 8px;font-size:14px;line-height:1;";
    closeX.innerHTML = "&times;";
    closeX.title = "Cancel and close";
    hdr.append(titleWrap, closeX);

    const body = document.createElement("div");
    body.className = "ssg-laud-picker-load-body";
    const spinner = document.createElement("div");
    spinner.className = "ssg-laud-picker-spinner";
    const msgEl = document.createElement("div");
    msgEl.style.cssText = "font-size:12px;font-weight:700;color:#f8fafc;";
    msgEl.textContent = "Scanning checkpoints & LoRAs...";
    const subEl = document.createElement("div");
    subEl.style.cssText = "font-size:10.5px;color:#94a3b8;line-height:1.4;";
    subEl.textContent = "The folder tree will open automatically as soon as the scan completes.";

    const actions = document.createElement("div");
    actions.style.cssText = "display:flex;align-items:center;justify-content:center;gap:8px;margin-top:4px;";
    const retryBtn = document.createElement("button");
    retryBtn.type = "button";
    retryBtn.className = "ssg-laud-btn cyan";
    retryBtn.textContent = "↻ Retry";
    retryBtn.style.display = "none";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-laud-btn";
    cancelBtn.textContent = "Cancel";
    actions.append(retryBtn, cancelBtn);

    body.append(spinner, msgEl, subEl, actions);
    box.append(hdr, body);
    back.appendChild(box);

    const onKeyDown = (e) => {
        if (!back.isConnected) {
            cleanup();
            return;
        }
        if (e.key === "Escape") {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            onCancel();
        }
    };
    const cleanup = () => {
        window.removeEventListener("keydown", onKeyDown, true);
        if (back.parentNode) back.parentNode.removeChild(back);
    };

    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
        back.addEventListener(evtName, (e) => {
            e.stopPropagation();
            if (evtName === "wheel" || evtName === "keydown" || evtName === "keyup") {
                e.stopImmediatePropagation();
            }
        }, { passive: false });
    });

    closeX.onclick = (e) => { e.stopPropagation(); onCancel(); };
    cancelBtn.onclick = (e) => { e.stopPropagation(); onCancel(); };
    retryBtn.onclick = (e) => { e.stopPropagation(); onRetry(); };
    back.addEventListener("pointerdown", (e) => { if (e.target === back) onCancel(); });
    window.addEventListener("keydown", onKeyDown, true);

    document.body.appendChild(back);
    cancelBtn.focus();

    return {
        el: back,
        cleanup,
        setError(errMsg) {
            spinner.style.display = "none";
            msgEl.style.color = AW_RED;
            msgEl.textContent = errMsg || "Failed to load checkpoints.";
            subEl.textContent = "Close this dialog or click Retry to scan again.";
            retryBtn.style.display = "inline-flex";
            cancelBtn.textContent = "Close";
        }
    };
}

async function openCheckpointTreePicker(onSync) {
    if (focusExistingCheckpointPickerModal()) return;
    if (_ckptPickerState.isOpening) return;

    if (_store.loaded) {
        launchCheckpointExplorer(onSync);
        return;
    }

    _ckptPickerState.isOpening = true;
    const token = ++_ckptPickerState.sessionToken;
    notifyAllViews();

    const loadingUi = createCheckpointLoadingModal(
        () => dismissCheckpointLoadingModal(true),
        () => {
            dismissCheckpointLoadingModal(true);
            openCheckpointTreePicker(onSync);
        }
    );
    _ckptPickerState.loadingModalEl = loadingUi.el;
    _ckptPickerState.closeLoading = loadingUi.cleanup;

    let ok = false;
    try {
        ok = await scanLoraDuplicates(false);
    } catch (_) {
        ok = false;
    }

    if (token !== _ckptPickerState.sessionToken || !loadingUi.el.isConnected) {
        if (_ckptPickerState.sessionToken === token) {
            _ckptPickerState.isOpening = false;
            notifyAllViews();
        }
        return;
    }

    if (ok || _store.loaded || (_store.checkpoints && _store.checkpoints.length > 0)) {
        dismissCheckpointLoadingModal(false);
        if (token !== _ckptPickerState.sessionToken) return;
        launchCheckpointExplorer(onSync);
    } else {
        _ckptPickerState.isOpening = false;
        loadingUi.setError("Could not scan checkpoints from ComfyUI.");
        notifyAllViews();
    }
}

function getLoraRowTitle(l) {
    return `${l.rel_path}\nCharacter: ${l.character_display || "N/A"}\nTriggers: ${(l.triggers || []).join(", ")}`;
}

function renderLoraFolderTreeInto(listEl, visibleLoras, emptyText, onTreeChanged) {
    mountFolderTreeSelector(listEl, {
        items: visibleLoras,
        getPath: (l) => l.rel_path,
        getValue: (l) => l.rel_path,
        getLabel: (l) => l.clean_name,
        getTitle: getLoraRowTitle,
        getPreviewUrl: (l) => l.preview_url || null,
        getVariantTag: (l) => resolveModelVariantBadge(l.lora_family || l.family_key || "", l.rel_path),
        getExtraBadge: (l) => l.is_duplicate
            ? { text: `DUPE ×${l.cluster_count}`, color: AW_AMBER, borderColor: "rgba(245,158,11,0.55)", bgColor: "rgba(245,158,11,0.12)" }
            : null,
        getSubtext: (l) => `str ${l.recommended_strength} • ${l.size_mb}MB`,
        selectedSet: _store.selectedLoras,
        multiSelect: true,
        filterText: "",
        expandedFolders: _store.expandedLoraFolders,
        emptyText,
        onChange: onTreeChanged
    });
}

function buildLoraSidebarPanel(getSidebarOpen, setSidebarOpen, onChange) {
    const sidebar = document.createElement("aside");
    sidebar.className = "ssg-laud-sidebar";

    const railBtn = document.createElement("button");
    railBtn.type = "button";
    railBtn.className = "ssg-laud-sb-rail";
    railBtn.title = "Show LoRAs sidebar";
    railBtn.textContent = "▶ SHOW LORAS";
    railBtn.onclick = () => { setSidebarOpen(true); onChange(); };

    const inner = document.createElement("div");
    inner.className = "ssg-laud-sb-inner";

    const sbHdr = document.createElement("div");
    sbHdr.className = "ssg-laud-sb-hdr";
    const sbTitle = document.createElement("div");
    sbTitle.className = "ssg-laud-sb-title";
    const sbTitleTxt = document.createElement("span");
    const sbCountBadge = document.createElement("span");
    sbCountBadge.className = "ssg-laud-badge";
    sbTitle.append(sbTitleTxt, sbCountBadge);
    const hideBtn = document.createElement("button");
    hideBtn.type = "button";
    hideBtn.className = "ssg-laud-btn";
    hideBtn.textContent = "◀ Hide";
    hideBtn.title = "Collapse sidebar to expand Cull Grid";
    hideBtn.onclick = () => { setSidebarOpen(false); onChange(); };
    sbHdr.append(sbTitle, hideBtn);

    const treeBar = document.createElement("div");
    treeBar.className = "ssg-laud-sb-bar";
    const expAllBtn = document.createElement("button");
    expAllBtn.type = "button"; expAllBtn.className = "ssg-laud-btn"; expAllBtn.textContent = "⊞ Expand All"; expAllBtn.title = "Expand all folders";
    const colAllBtn = document.createElement("button");
    colAllBtn.type = "button"; colAllBtn.className = "ssg-laud-btn"; colAllBtn.textContent = "⊟ Collapse All"; colAllBtn.title = "Collapse all folders";
    const selAllBtn = document.createElement("button");
    selAllBtn.type = "button"; selAllBtn.className = "ssg-laud-btn"; selAllBtn.textContent = "Select Shown";
    const clrBtn = document.createElement("button");
    clrBtn.type = "button"; clrBtn.className = "ssg-laud-btn"; clrBtn.textContent = "Clear";
    treeBar.append(expAllBtn, colAllBtn, selAllBtn, clrBtn);

    const loraBar = document.createElement("div");
    loraBar.className = "ssg-laud-sb-bar";
    const selAllDupBtn = document.createElement("button");
    selAllDupBtn.type = "button"; selAllDupBtn.className = "ssg-laud-btn amber"; selAllDupBtn.textContent = "Select All Dupes";
    selAllDupBtn.title = "Select all LoRAs belonging to duplicate character clusters";
    const clusterModeBtn = document.createElement("button");
    clusterModeBtn.type = "button"; clusterModeBtn.className = "ssg-laud-btn"; clusterModeBtn.textContent = "🧬 Group by Duplicate";
    clusterModeBtn.title = "Toggle between Folder Tree and Duplicate Character Clusters";
    const ignorePanelBtn = document.createElement("button");
    ignorePanelBtn.type = "button"; ignorePanelBtn.className = "ssg-laud-btn"; ignorePanelBtn.textContent = "🚫 Ignored Words";
    ignorePanelBtn.title = "Manage ignored filename tokens stripped before duplicate clustering";
    loraBar.append(selAllDupBtn, clusterModeBtn, ignorePanelBtn);

    const ignorePanel = document.createElement("div");
    ignorePanel.className = "ssg-laud-ignore-panel";
    const ignoreHdr = document.createElement("div");
    ignoreHdr.className = "ssg-laud-ignore-hdr";
    const ignoreHdrTxt = document.createElement("span");
    ignoreHdrTxt.textContent = "IGNORED WORDS";
    const ignoreCloseBtn = document.createElement("button");
    ignoreCloseBtn.type = "button";
    ignoreCloseBtn.className = "ssg-laud-btn";
    ignoreCloseBtn.style.cssText = "height:20px;padding:0 6px;font-size:10px;";
    ignoreCloseBtn.textContent = "✕";
    ignoreCloseBtn.title = "Close Ignored Words panel";
    ignoreHdr.append(ignoreHdrTxt, ignoreCloseBtn);

    const ignoreInputRow = document.createElement("div");
    ignoreInputRow.className = "ssg-laud-row";
    const ignoreInput = document.createElement("input");
    ignoreInput.type = "text";
    ignoreInput.className = "ssg-laud-in";
    ignoreInput.style.cssText = "flex:1;min-width:0;height:24px;font-size:10.5px;";
    ignoreInput.placeholder = "Type word to ignore (e.g. woomy)...";
    const ignoreAddBtn = document.createElement("button");
    ignoreAddBtn.type = "button";
    ignoreAddBtn.className = "ssg-laud-btn cyan";
    ignoreAddBtn.style.cssText = "height:24px;padding:2px 8px;font-size:10px;";
    ignoreAddBtn.textContent = "+ Add";
    ignoreInputRow.append(ignoreInput, ignoreAddBtn);

    const ignoreChipsEl = document.createElement("div");
    ignoreChipsEl.className = "ssg-laud-ignore-chips";
    ignorePanel.append(ignoreHdr, ignoreInputRow, ignoreChipsEl);

    const filterPill = document.createElement("div");
    filterPill.className = "ssg-laud-filter-pill";

    const listEl = document.createElement("div");
    listEl.className = "ssg-laud-sb-tree";
    inner.append(sbHdr, treeBar, loraBar, ignorePanel, filterPill, listEl);
    sidebar.append(railBtn, inner);

    let lastIgnoreChipsSig = null;
    const renderIgnoreChips = () => {
        const words = Array.isArray(_store.ignoreWords) ? _store.ignoreWords : [];
        const sig = `${_store.ignoreBusy ? "1" : "0"}|${words.join("\u0001")}`;
        if (sig === lastIgnoreChipsSig) return;
        lastIgnoreChipsSig = sig;
        ignoreHdrTxt.textContent = words.length ? `IGNORED WORDS (${words.length})` : "IGNORED WORDS";
        ignoreAddBtn.disabled = Boolean(_store.ignoreBusy);
        ignoreChipsEl.innerHTML = "";
        if (!words.length) {
            const hint = document.createElement("div");
            hint.className = "ssg-laud-ignore-hint";
            hint.textContent = "No ignored words yet. Add creator handles (e.g. woomy) to split false clusters.";
            ignoreChipsEl.appendChild(hint);
            return;
        }
        for (const w of words) {
            const chip = document.createElement("span");
            chip.className = "ssg-laud-ignore-chip";
            const txt = document.createElement("span");
            txt.textContent = w;
            const rmBtn = document.createElement("button");
            rmBtn.type = "button";
            rmBtn.className = "ssg-laud-chip-x";
            rmBtn.textContent = "×";
            rmBtn.disabled = Boolean(_store.ignoreBusy);
            rmBtn.title = `Remove "${w}" and re-scan`;
            rmBtn.onclick = async (e) => {
                e.stopPropagation();
                await removeIgnoreWord(w);
            };
            chip.append(txt, rmBtn);
            ignoreChipsEl.appendChild(chip);
        }
    };

    const submitIgnoreInput = async () => {
        const raw = String(ignoreInput.value || "").trim();
        if (!raw || _store.ignoreBusy) return;
        const res = await addIgnoreWord(raw);
        if (res?.ok) {
            ignoreInput.value = "";
        }
    };
    ignoreAddBtn.onclick = (e) => { e.stopPropagation(); submitIgnoreInput(); };
    ignoreInput.addEventListener("keydown", (e) => {
        e.stopPropagation();
        if (e.key === "Enter") {
            e.preventDefault();
            submitIgnoreInput();
        } else if (e.key === "Escape") {
            e.preventDefault();
            _store.ignorePanelOpen = false;
            renderSidebar();
        }
    });
    ignoreCloseBtn.onclick = (e) => {
        e.stopPropagation();
        _store.ignorePanelOpen = false;
        renderSidebar();
    };
    ignorePanelBtn.onclick = (e) => {
        e.stopPropagation();
        _store.ignorePanelOpen = !_store.ignorePanelOpen;
        renderSidebar();
        if (_store.ignorePanelOpen) {
            fetchIgnoreWords();
            requestAnimationFrame(() => ignoreInput.focus());
        }
    };

    const loraByRel = new Map();
    const lookupLoraForRow = (rowEl) => {
        if (!rowEl) return null;
        const rel = rowEl.dataset?.loraRel || String(rowEl.title || "").split("\n")[0];
        if (!rel) return null;
        if (loraByRel.has(rel)) return loraByRel.get(rel);
        for (const l of collectAllLorasAnnotated()) {
            if (l.rel_path === rel) return l;
        }
        return null;
    };

    const renderSidebar = () => {
        sidebar.classList.toggle("collapsed", !getSidebarOpen());
        const fState = getActiveCheckpointFamilyFilter();
        const totalLoras = collectAllLorasAnnotated().length;
        const visibleClusters = getFilteredLoraClusters();
        const visibleLoras = collectLorasFromClusters(visibleClusters);
        loraByRel.clear();
        for (const l of visibleLoras) loraByRel.set(l.rel_path, l);

        sbTitleTxt.textContent = fState.active
            ? `LORAS (${visibleLoras.length}/${totalLoras})`
            : `LORAS (${totalLoras})`;
        sbCountBadge.textContent = `${_store.selectedLoras.size} sel`;
        clusterModeBtn.className = _store.loraViewMode === "clusters" ? "ssg-laud-btn cyan" : "ssg-laud-btn";
        clusterModeBtn.textContent = _store.loraViewMode === "clusters" ? "🧬 Clusters (Active)" : "🧬 Group by Duplicate";

        const ignCount = Array.isArray(_store.ignoreWords) ? _store.ignoreWords.length : 0;
        ignorePanelBtn.className = _store.ignorePanelOpen ? "ssg-laud-btn cyan" : "ssg-laud-btn";
        ignorePanelBtn.textContent = ignCount > 0 ? `🚫 Ignored (${ignCount})` : "🚫 Ignored Words";
        ignorePanel.classList.toggle("open", Boolean(_store.ignorePanelOpen));
        renderIgnoreChips();

        if (fState.active) {
            filterPill.classList.add("active");
            const ckptBase = fState.checkpoint.replace(/\\/g, "/").split("/").pop().replace(/\.[^/.]+$/, "");
            filterPill.textContent = `🎯 Family: ${fState.label} (Model: ${ckptBase})`;
            filterPill.title = `Filtered by Model / Checkpoint: ${fState.checkpoint} → compatible ${fState.label} LoRAs`;
        } else {
            filterPill.classList.remove("active");
            filterPill.textContent = "";
            filterPill.title = "";
        }

        if (!getSidebarOpen()) return;

        const emptyText = _store.loaded
            ? (fState.active ? `No LoRAs compatible with ${fState.label} model.` : "No LoRAs found.")
            : "Scanning loras/...";

        if (_store.loraViewMode === "tree") {
            renderLoraFolderTreeInto(listEl, visibleLoras, emptyText, () => { persistConfigToNodes(); onChange(); });
            return;
        }

        listEl.classList.remove("ssg-inline-tree");
        listEl.innerHTML = "";
        if (!visibleClusters.length) {
            const e = document.createElement("div");
            e.style.cssText = "font-size:11px;color:#64748b;padding:12px;text-align:center;";
            e.textContent = emptyText;
            listEl.appendChild(e);
            return;
        }
        for (const cl of visibleClusters) {
            listEl.appendChild(buildClusterCardEl(cl, () => { persistConfigToNodes(); onChange(); }));
        }
    };

    expAllBtn.onclick = () => {
        _store.loraViewMode = "tree";
        for (const fp of collectFolderTreePaths(collectFilteredLorasAnnotated(), l => l.rel_path)) _store.expandedLoraFolders.add(fp);
        renderSidebar();
    };
    colAllBtn.onclick = () => {
        _store.loraViewMode = "tree";
        _store.expandedLoraFolders.clear();
        _store.expandedLoraFolders._ssgTreeExpandedInit = true;
        renderSidebar();
    };
    selAllBtn.onclick = () => {
        for (const l of collectFilteredLorasAnnotated()) _store.selectedLoras.add(l.rel_path);
        persistConfigToNodes();
        onChange();
    };
    clrBtn.onclick = () => {
        _store.selectedLoras.clear();
        persistConfigToNodes();
        onChange();
    };
    selAllDupBtn.onclick = () => {
        for (const cl of getFilteredLoraClusters()) {
            if (!cl.is_duplicate) continue;
            for (const l of (cl.loras || [])) _store.selectedLoras.add(l.rel_path);
        }
        persistConfigToNodes();
        onChange();
    };
    clusterModeBtn.onclick = () => {
        _store.loraViewMode = _store.loraViewMode === "clusters" ? "tree" : "clusters";
        renderSidebar();
    };

    return { sidebar, listEl, renderSidebar, lookupLoraForRow };
}

function renderClusterResultsGrid(gridEl, onSync) {
    gridEl.innerHTML = "";
    const results = _store.viewingResults || [];
    if (!results.length) {
        const empty = document.createElement("div");
        empty.style.cssText = "padding:48px 20px;text-align:center;color:#64748b;font-size:12px;border:1px dashed #1E293B;border-radius:8px;";
        empty.textContent = _store.status.running
            ? "LoRA audition batch running — renders will stream grouped by Character Cluster..."
            : "No LoRA audition renders loaded yet. Pick a Model / Checkpoint on the node face, select LoRAs in the left sidebar, and click ▶ Run LoRA Audition.";
        gridEl.appendChild(empty);
        return;
    }

    // Group by Character Cluster (single reference checkpoint)
    const byChar = new Map();
    for (const r of results) {
        const cKey = r.character_key || "character";
        if (!byChar.has(cKey)) byChar.set(cKey, { display: r.character_display || cKey, items: [] });
        byChar.get(cKey).items.push(r);
    }

    const uniqueCkpts = new Set(results.map(r => r.checkpoint_name || r.checkpoint_rel).filter(Boolean));
    const activeCkptLabel = results[0]?.checkpoint_name || results[0]?.checkpoint_rel || "";

    for (const [, charGrp] of byChar.entries()) {
        const sec = document.createElement("section");
        sec.style.cssText = "display:flex;flex-direction:column;gap:8px;";
        const ckptTag = uniqueCkpts.size === 1 && activeCkptLabel
            ? ` • CKPT: ${activeCkptLabel}`
            : (uniqueCkpts.size > 1 ? ` • ${uniqueCkpts.size} CKPT (LEGACY)` : "");
        const hdr = document.createElement("div");
        hdr.className = "ssg-laud-band-hdr";
        const hdrTitle = document.createElement("span");
        hdrTitle.textContent = `CLUSTER • ${String(charGrp.display ?? "").toUpperCase()}`;
        const hdrMeta = document.createElement("span");
        hdrMeta.style.cssText = `font-size:10.5px;color:${AW_CYAN};`;
        hdrMeta.textContent = `${charGrp.items.length} RENDERS${ckptTag}`;
        hdr.append(hdrTitle, hdrMeta);
        sec.appendChild(hdr);

        const cardsWrap = document.createElement("div");
        cardsWrap.className = "ssg-laud-cards";
        for (const item of charGrp.items) {
            const isQ = _store.quarantineSet.has(item.lora_rel);
            const card = document.createElement("div");
            card.className = `ssg-laud-card ${isQ ? "quarantined" : ""}`;

            const thumbWrap = document.createElement("div");
            thumbWrap.className = "ssg-laud-thumb-wrap";
            thumbWrap.title = "Click to expand full-screen Lightbox";
            const img = document.createElement("img");
            img.className = "ssg-laud-thumb"; img.loading = "lazy"; img.src = item.image_url;
            img.alt = `${item.lora_name} on ${item.checkpoint_name}`;
            const ribbon = document.createElement("span");
            ribbon.className = "ssg-laud-q-ribbon"; ribbon.textContent = "☣ QUARANTINE";
            thumbWrap.append(img, ribbon);
            thumbWrap.onclick = () => openLoraLightbox(item, onSync);

            const meta = document.createElement("div");
            meta.style.cssText = "padding:8px 9px;display:flex;flex-direction:column;gap:5px;";
            const nameEl = document.createElement("div");
            nameEl.style.cssText = "font-size:11px;font-weight:700;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;";
            nameEl.textContent = item.lora_name || item.lora_rel; nameEl.title = item.lora_rel;
            const sub = document.createElement("div");
            sub.style.cssText = "display:flex;justify-content:space-between;font-size:9.5px;color:#94a3b8;";
            const subLeft = document.createElement("span");
            subLeft.textContent = `${item.medium_label || "Raw"} • str ${item.lora_strength}`;
            const subRight = document.createElement("span");
            subRight.style.cssText = "color:#cbd5e1;font-weight:700;";
            subRight.textContent = formatSizeMbGb(item.size_bytes);
            sub.append(subLeft, subRight);

            const qLabel = document.createElement("label");
            qLabel.className = "ssg-laud-q-label";
            const qCb = document.createElement("input");
            qCb.type = "checkbox"; qCb.checked = isQ; qCb.style.accentColor = AW_RED;
            qCb.onchange = () => { toggleLoraQuarantine(item.lora_rel); onSync(); };
            const qTxt = document.createElement("span");
            qTxt.textContent = isQ ? "☣ Quarantined (Synced)" : "Quarantine LoRA";
            qLabel.append(qCb, qTxt);

            meta.append(nameEl, sub, qLabel);
            card.append(thumbWrap, meta);
            cardsWrap.appendChild(card);
        }
        sec.appendChild(cardsWrap);
        gridEl.appendChild(sec);
    }
}

function closeLoraAuditionModal() {
    if (_activeModalEl && _activeModalEl._ssgCleanup) _activeModalEl._ssgCleanup();
    _activeModalEl = null;
    _activeModalRefresh = null;
}

function buildLoraModalChrome() {
    const hdr = document.createElement("div"); hdr.className = "ssg-laud-hdr";
    const titleWrap = document.createElement("div");
    titleWrap.className = "ssg-laud-title";
    const titleTxt = document.createElement("span");
    titleTxt.textContent = "SSG LORA AUDITION • CULL & QUARANTINE GRID";
    const countBadge = document.createElement("span");
    countBadge.className = "ssg-laud-badge";
    const progBadge = document.createElement("span");
    progBadge.className = "ssg-laud-badge";
    progBadge.style.borderColor = "#334155";
    progBadge.style.color = "#cbd5e1";
    titleWrap.append(titleTxt, countBadge, progBadge);

    const hdrActions = document.createElement("div");
    hdrActions.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;";
    const sessionSel = document.createElement("select");
    sessionSel.className = "ssg-laud-sel";
    sessionSel.style.maxWidth = "210px";
    const runStopBtn = document.createElement("button");
    runStopBtn.type = "button";
    runStopBtn.className = "ssg-laud-btn run";
    const docsBtn = document.createElement("button");
    docsBtn.type = "button";
    docsBtn.className = "ssg-laud-btn";
    docsBtn.textContent = "?";
    docsBtn.title = "Open LoRA Audition Manual";
    docsBtn.setAttribute("aria-label", "Open LoRA Audition Manual");
    docsBtn.onclick = (e) => {
        e.stopPropagation();
        openManualViewer("lora_audition", { title: "LoRA Audition" });
    };
    const refreshBtn = document.createElement("button");
    refreshBtn.type = "button";
    refreshBtn.className = "ssg-laud-btn";
    refreshBtn.textContent = "⟳";
    refreshBtn.title = "Refresh LoRAs & sessions";
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-laud-btn";
    closeBtn.textContent = "✕";
    hdrActions.append(sessionSel, runStopBtn, refreshBtn, docsBtn, closeBtn);
    hdr.append(titleWrap, hdrActions);

    const footer = document.createElement("div"); footer.className = "ssg-laud-footer";
    const fLeft = document.createElement("div"); fLeft.style.cssText = "display:flex;align-items:center;gap:10px;flex-wrap:wrap;";
    const qStatsEl = document.createElement("span"); qStatsEl.style.cssText = "font-size:12px;font-weight:800;color:#f8fafc;";
    const clearQBtn = document.createElement("button"); clearQBtn.type = "button"; clearQBtn.className = "ssg-laud-btn"; clearQBtn.textContent = "Clear Marks";
    const toastEl = document.createElement("span"); toastEl.style.cssText = "font-size:11px;color:#94a3b8;";
    fLeft.append(qStatsEl, clearQBtn, toastEl);
    const qExecBtn = document.createElement("button"); qExecBtn.type = "button"; qExecBtn.className = "ssg-laud-btn danger";
    qExecBtn.textContent = "☣ Quarantine Selected LoRAs + Sidecars";
    footer.append(fLeft, qExecBtn);

    return { hdr, countBadge, progBadge, sessionSel, runStopBtn, refreshBtn, closeBtn, footer, qStatsEl, clearQBtn, toastEl, qExecBtn };
}

function createLoraHoverPreview(bodyEl, sidebarEl, listEl, getSidebarOpen, lookupLoraForRow) {
    const pop = document.createElement("div");
    pop.className = "ssg-laud-hover-pop";
    const mediaBox = document.createElement("div");
    mediaBox.className = "ssg-laud-hover-media";
    const metaBox = document.createElement("div");
    metaBox.className = "ssg-laud-hover-meta";
    const nameEl = document.createElement("div");
    nameEl.className = "ssg-laud-hover-name";
    const subEl = document.createElement("div");
    subEl.className = "ssg-laud-hover-sub";
    metaBox.append(nameEl, subEl);
    pop.append(mediaBox, metaBox);
    bodyEl.appendChild(pop);

    const lazyUrlCache = new Map();
    let timer = null;
    let activeRow = null;
    let reqToken = 0;

    const hide = () => {
        if (timer !== null) { clearTimeout(timer); timer = null; }
        reqToken++;
        activeRow = null;
        pop.classList.remove("visible");
        pop.style.display = "none";
        pop.style.visibility = "";
        mediaBox.innerHTML = "";
    };

    const canShow = (row, token) => token === reqToken && bodyEl.isConnected && row.isConnected && !_store.status.running && getSidebarOpen();

    const positionAndReveal = (row, token) => {
        if (!canShow(row, token)) { hide(); return; }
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
            if (canShow(row, token) && pop.style.display === "flex") pop.classList.add("visible");
        });
    };

    const loadPreviewForItem = async (row, item, token) => {
        if (!canShow(row, token)) return;
        let url = item.preview_url || (lazyUrlCache.has(item.rel_path) ? lazyUrlCache.get(item.rel_path) : undefined);
        if (url === undefined) {
            try {
                const meta = await fetchGlobalAssetPreviewMeta(item.rel_path, "lora");
                url = meta?.hero_preview_url || null;
            } catch (_) { url = null; }
            lazyUrlCache.set(item.rel_path, url);
        }
        if (!url || !canShow(row, token)) return;

        const sbW = sidebarEl.offsetWidth || 340;
        const maxMediaW = Math.max(180, Math.min(440, bodyEl.clientWidth - sbW - 46));
        const maxMediaH = Math.max(180, Math.min(440, bodyEl.clientHeight - 78));
        mediaBox.style.maxWidth = `${maxMediaW}px`;
        mediaBox.style.maxHeight = `${maxMediaH}px`;
        mediaBox.innerHTML = "";
        nameEl.textContent = item.clean_name || item.rel_path;
        const famLbl = formatFamilyDisplayLabel(item.lora_family || item.family_key || "");
        const parts = [famLbl, item.character_display, `str ${item.recommended_strength}`, item.size_mb !== undefined ? `${item.size_mb} MB` : ""].filter(Boolean);
        subEl.textContent = parts.join(" • ");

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
        const row = e.target?.closest?.(".ssg-inline-tree-item, .ssg-laud-chk");
        if (!row || !listEl.contains(row)) { if (activeRow) hide(); return; }
        if (row === activeRow) return;
        hide();
        if (_store.status.running || !getSidebarOpen()) return;
        const item = lookupLoraForRow(row);
        if (!item) return;
        activeRow = row;
        const myToken = ++reqToken;
        timer = setTimeout(() => { timer = null; loadPreviewForItem(row, item, myToken); }, HOVER_PREVIEW_DELAY_MS);
    };
    const onFolderClick = (e) => { if (e.target?.closest?.(".ssg-inline-tree-folder-row")) hide(); };

    listEl.addEventListener("mouseover", onMouseOver);
    listEl.addEventListener("mouseleave", hide);
    listEl.addEventListener("scroll", hide, { passive: true });
    listEl.addEventListener("click", onFolderClick);
    sidebarEl.addEventListener("mouseleave", hide);

    return {
        hide,
        destroy: () => {
            hide();
            listEl.removeEventListener("mouseover", onMouseOver);
            listEl.removeEventListener("mouseleave", hide);
            listEl.removeEventListener("scroll", hide);
            listEl.removeEventListener("click", onFolderClick);
            sidebarEl.removeEventListener("mouseleave", hide);
            if (pop.parentNode) pop.parentNode.removeChild(pop);
        }
    };
}

function openLoraAuditionModal(openSidebar = true) {
    ensureLoraAuditionStyles();
    closeLoraAuditionModal();

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-laud-backdrop";
    const modal = document.createElement("div");
    modal.className = "ssg-laud-modal";
    applyLiteGraphGuard(modal);

    const ui = buildLoraModalChrome();
    let sidebarOpen = Boolean(openSidebar);

    const body = document.createElement("div");
    body.className = "ssg-laud-body";

    const picker = buildLoraSidebarPanel(
        () => sidebarOpen,
        (v) => { sidebarOpen = Boolean(v); },
        () => { notifyAllViews(); }
    );

    const gridScroll = document.createElement("div");
    gridScroll.className = "ssg-laud-results";
    body.append(picker.sidebar, gridScroll);

    const hoverPreview = createLoraHoverPreview(
        body,
        picker.sidebar,
        picker.listEl,
        () => sidebarOpen,
        picker.lookupLoraForRow
    );

    const syncModal = () => {
        const st = _store.status;
        const isRunning = Boolean(st.running);
        if (isRunning || !sidebarOpen) hoverPreview.hide();
        const hasCkpt = Boolean(_store.selectedCheckpoint && _store.selectedCheckpoint !== "None");
        const totalPlan = (hasCkpt ? 1 : 0) * _store.selectedLoras.size * getActiveMedia().length;
        ui.countBadge.textContent = `${_store.selectedLoras.size} SELECTED`;
        ui.progBadge.textContent = st.total > 0
            ? `${st.completed}/${st.total} RENDERS${isRunning ? ` • ${(st.current_medium_label || "").toUpperCase()}` : ` • ${(st.status || "IDLE").toUpperCase()}`}`
            : "IDLE";
        ui.progBadge.style.color = isRunning ? AW_EMERALD : "#cbd5e1";

        ui.runStopBtn.className = isRunning ? "ssg-laud-btn stop" : "ssg-laud-btn run";
        ui.runStopBtn.textContent = isRunning ? "⏹ Stop Audition" : `▶ Run LoRA Audition (${totalPlan})`;
        ui.runStopBtn.disabled = !isRunning && (!hasCkpt || _store.selectedLoras.size === 0);

        ui.sessionSel.innerHTML = "";
        const sessions = Array.isArray(st.sessions) ? st.sessions : [];
        if (!sessions.length) {
            const o = document.createElement("option"); o.value = ""; o.textContent = "Session: (None yet)"; ui.sessionSel.appendChild(o);
        } else {
            for (const s of sessions) {
                const o = document.createElement("option");
                o.value = s.session_id; o.textContent = `${s.session_id} (${s.result_count} imgs)`;
                o.selected = s.session_id === _store.viewingSessionId;
                ui.sessionSel.appendChild(o);
            }
        }

        picker.renderSidebar();
        renderClusterResultsGrid(gridScroll, () => syncModal());

        const qStats = computeQuarantineStats();
        ui.qStatsEl.textContent = `Selected for Quarantine: ${qStats.count} LoRA${qStats.count === 1 ? "" : "s"} (${qStats.label})`;
        ui.qStatsEl.style.color = qStats.count > 0 ? AW_RED : "#94a3b8";
        ui.clearQBtn.disabled = qStats.count === 0;
        ui.qExecBtn.disabled = qStats.count === 0;
    };

    ui.sessionSel.onchange = () => { if (ui.sessionSel.value) loadLoraSessionById(ui.sessionSel.value); };
    ui.refreshBtn.onclick = async () => { await scanLoraDuplicates(true); await fetchLoraStatus(); syncModal(); };
    ui.clearQBtn.onclick = () => { _store.quarantineSet.clear(); notifyAllViews(); };
    ui.runStopBtn.onclick = async () => {
        if (_store.status.running) {
            await stopLoraRun();
            ui.toastEl.style.color = AW_AMBER; ui.toastEl.textContent = "Stopping after active render & purging VRAM...";
        } else {
            const res = await startLoraRun();
            if (res?.ok) { sidebarOpen = false; ui.toastEl.style.color = AW_EMERALD; ui.toastEl.textContent = `Started LoRA Audition ${res.session_id}.`; }
            else { ui.toastEl.style.color = AW_RED; ui.toastEl.textContent = res?.error || "Could not start LoRA audition."; }
        }
        syncModal();
    };
    ui.qExecBtn.onclick = () => {
        openQuarantineConfirmDialog(async () => {
            ui.qExecBtn.disabled = true; ui.toastEl.style.color = AW_AMBER; ui.toastEl.textContent = "Moving checked LoRAs + sidecars to _Quarantine...";
            const res = await executeQuarantineLoras();
            if (res?.ok) {
                ui.toastEl.style.color = AW_EMERALD;
                ui.toastEl.textContent = `Quarantined ${(res.quarantined_loras || []).length} LoRA(s) (${res.moved_files_count || 0} files) • Reclaimed ${formatSizeMbGb(res.reclaimed_bytes)}!`;
            } else {
                ui.toastEl.style.color = AW_RED; ui.toastEl.textContent = res?.error || (res?.errors || []).join("; ") || "Quarantine failed.";
            }
            syncModal();
        });
    };

    const onEsc = (e) => {
        if (e.key === "Escape" && !document.querySelector(".ssg-manual-viewer-backdrop, .ssg-laud-lb, .ssg-laud-confirm-back")) {
            e.preventDefault();
            if (_store.ignorePanelOpen) {
                _store.ignorePanelOpen = false;
                syncModal();
            } else {
                closeLoraAuditionModal();
            }
        }
    };
    backdrop._ssgCleanup = () => {
        hoverPreview.destroy();
        window.removeEventListener("keydown", onEsc, true);
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
    };
    ui.closeBtn.onclick = closeLoraAuditionModal;
    backdrop.addEventListener("pointerdown", (e) => { if (e.target === backdrop) closeLoraAuditionModal(); });
    window.addEventListener("keydown", onEsc, true);

    modal.append(ui.hdr, body, ui.footer);
    backdrop.appendChild(modal);
    document.body.appendChild(backdrop);
    _activeModalEl = backdrop;
    _activeModalRefresh = syncModal;

    syncModal();
    scanLoraDuplicates();
    fetchLoraStatus();
}

function restoreConfigFromNode(node) {
    const raw = node?.properties?.ssg_lora_audition_config
        || node?.widgets?.find(w => w.name === "deck_config")?.value;
    if (!raw || typeof raw !== "string") return;
    try {
        const cfg = JSON.parse(raw);
        if (!cfg || typeof cfg !== "object") return;
        _store.family = "ALL";
        if (typeof cfg.nsfwEnabled === "boolean") _store.nsfwEnabled = cfg.nsfwEnabled;
        if (typeof cfg.presetId === "string" && cfg.presetId) _store.presetId = cfg.presetId;
        if (Array.isArray(cfg.selectedMedia) && cfg.selectedMedia.length) _store.selectedMedia = new Set(cfg.selectedMedia.filter(Boolean));
        if (cfg.seed !== undefined) _store.seed = Number(cfg.seed) || CURATED_SEED_BANK[0];
        if (typeof cfg.seedLocked === "boolean") _store.seedLocked = cfg.seedLocked;
        if (typeof cfg.selectedCheckpoint === "string" && cfg.selectedCheckpoint && cfg.selectedCheckpoint !== "None") {
            _store.selectedCheckpoint = cfg.selectedCheckpoint.trim();
        } else if (Array.isArray(cfg.selectedCheckpoints)) {
            const firstValid = cfg.selectedCheckpoints.find(p => typeof p === "string" && p.trim() && p.trim() !== "None");
            _store.selectedCheckpoint = firstValid ? firstValid.trim() : "";
        }
        if (Array.isArray(cfg.selectedLoras)) _store.selectedLoras = new Set(cfg.selectedLoras.filter(Boolean));
    } catch (_) {}
}

function triggerLoraBtnFlash(btn) {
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

function createLoraNodeFaceElements() {
    const root = document.createElement("div"); root.className = "ssg-laud-deck";

    // Row 1 — Static Banner (Full Width, non-clickable div)
    const topRow = document.createElement("div"); topRow.className = "ssg-laud-row";
    const statusBanner = document.createElement("div"); statusBanner.className = "ssg-laud-pill";
    topRow.append(statusBanner);

    // Row 2 — Rating + Theme
    const modeRow = document.createElement("div"); modeRow.className = "ssg-laud-row";
    const ratingBtn = document.createElement("button"); ratingBtn.type = "button"; ratingBtn.className = "ssg-laud-btn ssg-laud-rating"; ratingBtn.style.cssText = "padding:4px 7px;flex-shrink:0;";
    const presetSel = document.createElement("select"); presetSel.className = "ssg-laud-sel"; presetSel.style.cssText = "flex:1;min-width:0;";
    modeRow.append(ratingBtn, presetSel);

    // Row 3 — Target Picker (Full Width Model / Checkpoint Picker)
    const ckptRow = document.createElement("div"); ckptRow.className = "ssg-laud-row";
    const ckptLbl = document.createElement("span"); ckptLbl.className = "ssg-laud-lbl"; ckptLbl.textContent = "Model";
    const ckptPickBtn = document.createElement("button");
    ckptPickBtn.type = "button";
    ckptPickBtn.className = "ssg-laud-btn";
    ckptPickBtn.style.cssText = "flex:1;min-width:0;justify-content:flex-start;overflow:hidden;text-overflow:ellipsis;padding:4px 7px;font-weight:600;";
    ckptRow.append(ckptLbl, ckptPickBtn);

    // Row 4 — Medium Checkboxes (Raw / Photo / 3D CGI / Anime)
    const medRow = document.createElement("div"); medRow.className = "ssg-laud-row";
    const medBoxes = new Map();
    for (const mb of MEDIA_BANDS) {
        const lbl = document.createElement("label");
        lbl.className = "ssg-laud-med-chip";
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
    const seedRow = document.createElement("div"); seedRow.className = "ssg-laud-row";
    const seedLbl = document.createElement("span"); seedLbl.className = "ssg-laud-lbl"; seedLbl.textContent = "Seed";
    const seedIn = document.createElement("input"); seedIn.type = "number"; seedIn.className = "ssg-laud-in"; seedIn.style.cssText = "flex:1;min-width:0;";
    const bankBtn = document.createElement("button"); bankBtn.type = "button"; bankBtn.className = "ssg-laud-btn"; bankBtn.textContent = "S1"; bankBtn.title = "Cycle curated 5-seed benchmark bank";
    const lockBtn = document.createElement("button"); lockBtn.type = "button"; lockBtn.className = "ssg-laud-btn"; lockBtn.title = "Toggle Lock / Randomize Seed";
    seedRow.append(seedLbl, seedIn, bankBtn, lockBtn);

    // Row 6 — Actions
    const actionRow = document.createElement("div"); actionRow.className = "ssg-laud-row";
    const runStopBtn = document.createElement("button"); runStopBtn.type = "button"; runStopBtn.className = "ssg-laud-btn run ssg-laud-action"; runStopBtn.style.flex = "1";
    const callGridBtn = document.createElement("button"); callGridBtn.type = "button"; callGridBtn.className = "ssg-laud-btn cyan ssg-laud-action"; callGridBtn.style.flex = "1"; callGridBtn.textContent = "🖼 Call Grid";
    actionRow.append(runStopBtn, callGridBtn);

    // Row 7 — Footer Telemetry
    const progWrap = document.createElement("div"); progWrap.className = "ssg-laud-prog";
    const progFill = document.createElement("div"); progFill.className = "ssg-laud-prog-fill";
    const progTxt = document.createElement("div"); progTxt.className = "ssg-laud-prog-txt";
    progWrap.append(progFill, progTxt);
    const subStatus = document.createElement("div"); subStatus.className = "ssg-laud-sub";

    root.append(topRow, modeRow, ckptRow, medRow, seedRow, actionRow, progWrap, subStatus);
    return { root, statusBanner, ratingBtn, presetSel, ckptPickBtn, medBoxes, seedIn, bankBtn, lockBtn, runStopBtn, callGridBtn, progFill, progTxt, subStatus };
}

function buildLoraAuditionNodeFace(node) {
    ensureLoraAuditionStyles();
    suppressDomManifest(node, ["deck_config"]);
    while (node.inputs && node.inputs.length > 0) node.removeInput(0);
    while (node.outputs && node.outputs.length > 0) node.removeOutput(0);

    const els = createLoraNodeFaceElements();
    els.callGridBtn.onclick = (e) => { e.stopPropagation(); triggerLoraBtnFlash(els.callGridBtn); openLoraAuditionModal(true); };
    els.ratingBtn.onclick = async (e) => {
        e.stopPropagation();
        _store.nsfwEnabled = !_store.nsfwEnabled;
        _store.presetId = (_store.nsfwEnabled ? PRESETS_BY_MODE.nsfw : PRESETS_BY_MODE.sfw)[0].id;
        persistConfigToNodes();
        await scanLoraDuplicates(true);
        notifyAllViews();
    };
    els.presetSel.onchange = (e) => {
        e.stopPropagation();
        _store.presetId = els.presetSel.value;
        persistConfigToNodes();
        notifyAllViews();
    };
    els.ckptPickBtn.onclick = (e) => {
        e.stopPropagation();
        openCheckpointTreePicker();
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
    els.seedIn.onchange = (e) => { e.stopPropagation(); _store.seed = Math.max(0, parseInt(els.seedIn.value, 10) || CURATED_SEED_BANK[0]); _store.seedLocked = true; persistConfigToNodes(); notifyAllViews(); };
    els.bankBtn.onclick = (e) => { e.stopPropagation(); const i = CURATED_SEED_BANK.indexOf(Number(_store.seed)); _store.seed = CURATED_SEED_BANK[(i + 1) % CURATED_SEED_BANK.length]; _store.seedLocked = true; persistConfigToNodes(); notifyAllViews(); };
    els.lockBtn.onclick = (e) => { e.stopPropagation(); _store.seedLocked = !_store.seedLocked; if (!_store.seedLocked) _store.seed = Math.floor(Math.random() * 2147483647); persistConfigToNodes(); notifyAllViews(); };
    els.runStopBtn.onclick = async (e) => {
        e.stopPropagation();
        triggerLoraBtnFlash(els.runStopBtn);
        if (_store.status.running) {
            await stopLoraRun();
        } else if (!_store.selectedCheckpoint || _store.selectedCheckpoint === "None") {
            openCheckpointTreePicker();
        } else if (_store.selectedLoras.size === 0) {
            openLoraAuditionModal(true);
        } else {
            const res = await startLoraRun();
            if (!res?.ok) { els.subStatus.style.color = AW_RED; els.subStatus.textContent = res?.error || "Failed to start."; }
        }
    };

    const domW = node.addDOMWidget("ssg_lora_audition_deck", "custom", els.root, { serialize: false, hideOnZoom: false, getMinHeight: () => NODE_H - 34 });
    if (domW) domW.computeSize = () => [NODE_W, NODE_H - 34];
    node.computeSize = () => [NODE_W, NODE_H];
    node.size = [NODE_W, NODE_H];

    node._ssgRenderLoraAuditionFace = function () {
        const dupeCount = getFilteredLoraClusters().filter(c => c.is_duplicate).length;
        const activeMed = getActiveMedia();
        const hasCkptFace = Boolean(_store.selectedCheckpoint && _store.selectedCheckpoint !== "None");
        const plan = (hasCkptFace ? 1 : 0) * _store.selectedLoras.size * activeMed.length;
        els.statusBanner.textContent = plan > 0
            ? `${_store.selectedLoras.size} LORA${_store.selectedLoras.size === 1 ? "" : "S"} × 1 CKPT • ${activeMed.length}M (${plan} RENDERS)`
            : `${_store.selectedLoras.size} LORAS • ${dupeCount} DUPE CLUSTERS`;

        els.ratingBtn.textContent = _store.nsfwEnabled ? "🔞 NSFW" : "🛡 SFW";
        els.ratingBtn.className = _store.nsfwEnabled ? "ssg-laud-btn stop ssg-laud-rating" : "ssg-laud-btn run ssg-laud-rating";
        const modeList = _store.nsfwEnabled ? PRESETS_BY_MODE.nsfw : PRESETS_BY_MODE.sfw;
        if (!modeList.some(p => p.id === _store.presetId)) _store.presetId = modeList[0].id;
        els.presetSel.innerHTML = "";
        for (const p of modeList) {
            const o = document.createElement("option");
            o.value = p.id; o.textContent = p.label; o.selected = _store.presetId === p.id;
            els.presetSel.appendChild(o);
        }

        const isPickerBusy = Boolean(_ckptPickerState.isOpening);
        els.ckptPickBtn.disabled = isPickerBusy;
        els.ckptPickBtn.textContent = isPickerBusy
            ? "⏳ Scanning Models..."
            : formatCheckpointPickerLabel(_store.selectedCheckpoint);
        els.ckptPickBtn.title = isPickerBusy
            ? "Scanning checkpoints & LoRAs... (modal open)"
            : (hasCkptFace ? `${_store.selectedCheckpoint} (Click to browse Checkpoints)` : "Browse Models / Checkpoints in folder tree");
        els.ckptPickBtn.className = (hasCkptFace || isPickerBusy) ? "ssg-laud-btn cyan" : "ssg-laud-btn";

        for (const [k, { cb, lbl }] of els.medBoxes.entries()) {
            const on = _store.selectedMedia.has(k);
            cb.checked = on;
            lbl.classList.toggle("active", on);
        }

        els.seedIn.value = String(_store.seed);
        const bi = CURATED_SEED_BANK.indexOf(Number(_store.seed));
        els.bankBtn.textContent = bi >= 0 ? `S${bi + 1}` : "S★";
        els.lockBtn.textContent = _store.seedLocked ? "🔒" : "🎲";
        els.lockBtn.className = _store.seedLocked ? "ssg-laud-btn cyan" : "ssg-laud-btn";

        const st = _store.status;
        const isRunning = Boolean(st.running);
        els.runStopBtn.className = isRunning ? "ssg-laud-btn stop ssg-laud-action" : "ssg-laud-btn run ssg-laud-action";
        els.runStopBtn.textContent = isRunning ? "⏹ Stop" : "▶ Run LoRA";

        const done = Number(st.completed) || 0;
        const tot = Number(st.total) || 0;
        const pct = tot > 0 ? Math.min(100, Math.round((done / tot) * 100)) : 0;
        els.progFill.style.width = `${pct}%`;
        els.progTxt.textContent = tot > 0 ? `${done} / ${tot} renders (${pct}%)` : "0 / 0 renders • Ready";

        els.subStatus.style.color = isRunning ? AW_EMERALD : "#94a3b8";
        if (isRunning) {
            els.subStatus.textContent = `[${(st.current_checkpoint || "").split("/").pop()}] ${(st.current_lora || "").split("/").pop()}`;
        } else if (st.status === "completed" && tot > 0) {
            els.subStatus.textContent = `Completed ${done} renders • Open Call Grid to inspect & quarantine`;
        } else if (st.status === "stopped") {
            els.subStatus.textContent = `Stopped at ${done}/${tot} renders (VRAM purged)`;
        } else {
            els.subStatus.textContent = `${activeMed.map(m => m.short).join(" → ")} • ${dupeCount} dupe cluster(s)`;
        }
    };
    node._ssgRenderLoraAuditionFace();
}

app.registerExtension({
    name: "SSG.SmartModules.LoraAudition",
    async setup() { installLoraWebSocket(); },
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if ((nodeData?.name || "") !== "SSGLoraAudition") return;
        const origCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            if (origCreated) origCreated.apply(this, arguments);
            this.title = "SSG LoRA Audition";
            this.resizable = false;
            buildLoraAuditionNodeFace(this);
            scanLoraDuplicates();
            fetchLoraStatus();
        };
        const origConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            if (origConfigure) origConfigure.apply(this, arguments);
            restoreConfigFromNode(this);
            scanLoraDuplicates();
            notifyAllViews();
        };
    }
});
