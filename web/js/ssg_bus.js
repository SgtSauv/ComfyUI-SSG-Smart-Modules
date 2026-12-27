// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_bus.js
// Status: 6-Channel Architecture (B0 Parking + B1-B5 Active Highways), Pure Image Model Taxonomy SSOT, Atomic Architecture Sniffer, Reactive Event Highway & Immediate Hydration Dispatch
// ==========================================================================

import { app } from "../../../scripts/app.js";

// ── Per-Canvas Isolation (Shared With Pack 1 window.SSG_CanvasManager) ──
window.SSG_CANVASES = window.SSG_CANVASES || {};
window._SSG_GraphCanvasIdMap = window._SSG_GraphCanvasIdMap || new WeakMap();
window._SSG_CanvasIdOwners = window._SSG_CanvasIdOwners || new Map();
window._SSG_CanvasIdSeq = window._SSG_CanvasIdSeq || 0;

function _createEmptyBusChannels() {
    return { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} };
}

export function resolveRootGraph(graph) {
    if (window.SSG_CanvasManager?.resolveRootGraph) {
        return window.SSG_CanvasManager.resolveRootGraph(graph);
    }
    if (!graph || typeof graph !== "object") return null;
    let curr = graph;
    const visited = new Set();
    while (curr && !visited.has(curr)) {
        visited.add(curr);
        const parentGraph = curr._subgraph_node?.graph || curr.parent_node?.graph || curr._parent_graph ||
            (curr.rootGraph && curr.rootGraph !== curr ? curr.rootGraph : null);
        if (!parentGraph || parentGraph === curr) break;
        curr = parentGraph;
    }
    return curr;
}

export function getCanvasIdForGraph(graph) {
    if (window.SSG_CanvasManager?.getCanvasIdForGraph) {
        return window.SSG_CanvasManager.getCanvasIdForGraph(graph);
    }
    const root = resolveRootGraph(graph);
    if (!root) return "ssg_canvas_default";

    const idMap = window._SSG_GraphCanvasIdMap;
    const owners = window._SSG_CanvasIdOwners;
    const cached = idMap.get(root);
    if (cached) {
        if (!root.extra || typeof root.extra !== "object") root.extra = {};
        if (root.extra.ssg_canvas_id !== cached) root.extra.ssg_canvas_id = cached;
        return cached;
    }

    let candidateId = (root.extra && typeof root.extra.ssg_canvas_id === "string" && root.extra.ssg_canvas_id.trim())
        ? root.extra.ssg_canvas_id.trim()
        : null;
    if (candidateId) {
        const ownerRef = owners.get(candidateId);
        const existingOwner = ownerRef && typeof ownerRef.deref === "function" ? ownerRef.deref() : ownerRef;
        if (existingOwner && existingOwner !== root) candidateId = null;
    }
    if (!candidateId) {
        window._SSG_CanvasIdSeq = (window._SSG_CanvasIdSeq || 0) + 1;
        const rand = Math.random().toString(36).slice(2, 6);
        candidateId = `ssg_canvas_${Date.now().toString(36)}_${window._SSG_CanvasIdSeq.toString(36)}_${rand}`;
    }
    idMap.set(root, candidateId);
    owners.set(candidateId, typeof WeakRef !== "undefined" ? new WeakRef(root) : root);
    if (!root.extra || typeof root.extra !== "object") root.extra = {};
    root.extra.ssg_canvas_id = candidateId;
    return candidateId;
}

export function getCanvasState(canvasId) {
    if (window.SSG_CanvasManager?.getCanvasState) {
        return window.SSG_CanvasManager.getCanvasState(canvasId);
    }
    const cleanId = (canvasId && typeof canvasId === "string") ? canvasId : "ssg_canvas_default";
    window.SSG_CANVASES = window.SSG_CANVASES || {};
    if (!window.SSG_CANVASES[cleanId]) {
        window.SSG_CANVASES[cleanId] = {
            canvasId: cleanId,
            pipeRegistry: {},
            socketRegistry: {},
            bus: { channels: _createEmptyBusChannels() },
            activeHighlights: new Set()
        };
    }
    const st = window.SSG_CANVASES[cleanId];
    if (!st.pipeRegistry) st.pipeRegistry = {};
    if (!st.socketRegistry) st.socketRegistry = {};
    if (!st.bus) st.bus = { channels: _createEmptyBusChannels() };
    if (!st.bus.channels) st.bus.channels = _createEmptyBusChannels();
    if (st.bus.channels[0] === undefined) st.bus.channels[0] = {};
    if (!st.activeHighlights) st.activeHighlights = new Set();
    return st;
}

export function getActiveCanvasState(appInstance = null) {
    const activeApp = appInstance || app;
    if (window.SSG_CanvasManager?.getActiveCanvasState) {
        return window.SSG_CanvasManager.getActiveCanvasState(activeApp);
    }
    const activeId = activeApp?.graph
        ? getCanvasIdForGraph(activeApp.graph)
        : (window.SSG_ACTIVE_CANVAS_ID || "ssg_canvas_default");
    return getCanvasState(activeId);
}

export function getCanvasStateForNode(nodeOrGraph, appInstance = null) {
    const activeApp = appInstance || app;
    const g = nodeOrGraph?.graph
        || ((nodeOrGraph && (nodeOrGraph._nodes || nodeOrGraph.nodes || nodeOrGraph.extra)) ? nodeOrGraph : null)
        || activeApp?.graph;
    return getCanvasState(getCanvasIdForGraph(g));
}

export function getBusChannelsForNode(nodeOrGraph, appInstance = null) {
    return getCanvasStateForNode(nodeOrGraph, appInstance).bus.channels;
}

export function getSocketRegistryForNode(nodeOrGraph, appInstance = null) {
    return getCanvasStateForNode(nodeOrGraph, appInstance).socketRegistry;
}

export function isNodeOnActiveCanvas(node, appInstance = null) {
    if (!node || !node.graph) return false;
    const activeApp = appInstance || app;
    if (!activeApp?.graph) return true;
    return getCanvasIdForGraph(node.graph) === getCanvasIdForGraph(activeApp.graph);
}

export function isEventForNodeCanvas(node, event, appInstance = null) {
    if (!isNodeOnActiveCanvas(node, appInstance)) return false;
    const evtCanvasId = event?.detail?.canvas_id;
    if (evtCanvasId && node?.graph) {
        return evtCanvasId === getCanvasIdForGraph(node.graph);
    }
    return true;
}

export function isCanvasHydrating(nodeOrGraph, appInstance = null) {
    if (typeof window === "undefined") return false;
    return Boolean(window.SSG_HydrationEngine?.isHydratingCanvas?.(nodeOrGraph, appInstance));
}

export function isRedundantFlushNetworkEvent(nodeOrGraph, event, appInstance = null) {
    if (event?.type !== "ssg:network_updated") return false;
    if (typeof window === "undefined") return false;
    return Boolean(window.SSG_HydrationEngine?.getCanvasHydrationRecord?.(nodeOrGraph, appInstance)?.isFlushing);
}

const _initCanvasState = getActiveCanvasState(app);
window.SSG_BUS = window.SSG_BUS || { channels: _initCanvasState.bus.channels };
if (!window.SSG_BUS.channels) {
    window.SSG_BUS.channels = _initCanvasState.bus.channels;
} else if (window.SSG_BUS.channels[0] === undefined) {
    window.SSG_BUS.channels[0] = {};
}

window.SSG_SocketRegistry = window.SSG_SocketRegistry || _initCanvasState.socketRegistry;
window.SSG_LoraBridges = window.SSG_LoraBridges || {};
window.SSG_ActiveHighlights = window.SSG_ActiveHighlights || _initCanvasState.activeHighlights;

// ── In-Memory Matrix SSOT Cache (Hydrated via /ssg/matrix) ──
export let SSG_TAXONOMY_CACHE = {};
let _matrixLoadPromise = null;

const FALLBACK_SDXL_SPEC = {
    family_key: "sdxl_base",
    display_name: "SDXL 1.0 Base",
    format_distribution: "Checkpoint / Split",
    encoder_topology: "dual",
    conditioning_mode: "dual",
    prompt_dialect: "hybrid_prose_tags",
    primary_clip: "CLIP-L",
    auxiliary_clip: "OpenCLIP ViT-bigG",
    spatial_vae: "SDXL VAE (4-ch)",
    prompt_category: "Hybrid Tag + Prose",
    prompt_weighting_supported: true,
    target_lora_key: "sdxl",
    native_resolutions: ["1024x1024", "896x1152", "1152x896", "832x1216"],
    latent_scale: "8x",
    latent_channels: 4,
    spatial_compression: 8,
    latent_ndim: 4,
    flowmatch_shift: null,
    embedded_guidance: null,
    sampling_patcher: null,
    baseline_sampler: "dpmpp_2m_sde",
    baseline_scheduler: "karras",
    baseline_cfg: 6.5,
    target_cfg: [5.0, 7.5],
    baseline_steps: 30,
    standard_steps: [25, 35],
    denoise_unmasked: 0.30,
    denoise_masked: 0.70,
    face_denoise: 0.22,
    face_denoise_wide: 0.40,
    face_feather: 24,
    face_cfg: 3.8,
    default_negative: "low quality, worst quality, blurry, bad anatomy, bad hands, extra digits, deformed face",
    guidance_notes: "Dual CLIP tokenization required; supports hybrid weighting."
};

/**
 * Asynchronously fetches the master model matrix dictionary with retry resilience.
 */
export async function ensureModelMatrixLoaded(retries = 5, delay = 150) {
    let force = false;
    let maxRetries = retries;
    if (typeof retries === "boolean") {
        force = retries;
        maxRetries = 5;
    }
    if (!force && Object.keys(SSG_TAXONOMY_CACHE).length > 0) {
        return SSG_TAXONOMY_CACHE;
    }
    if (force) {
        _matrixLoadPromise = null;
    } else if (_matrixLoadPromise) {
        return _matrixLoadPromise;
    }
    _matrixLoadPromise = (async () => {
        for (let attempt = 1; attempt <= maxRetries; attempt++) {
            try {
                const res = await fetch("/ssg/matrix", force ? { cache: "no-store" } : undefined);
                if (res.ok) {
                    const data = await res.json();
                    if (data && typeof data === "object" && Object.keys(data).length > 0) {
                        SSG_TAXONOMY_CACHE = data;
                        window.SSG_TAXONOMY_CACHE = SSG_TAXONOMY_CACHE;
                        window.dispatchEvent(new CustomEvent("ssg:matrix_hydrated", {
                            detail: { keyCount: Object.keys(data).length, forced: force }
                        }));
                        return SSG_TAXONOMY_CACHE;
                    }
                }
            } catch (err) {
                // Silent backoff during server startup
            }
            if (attempt < maxRetries) {
                await new Promise(r => setTimeout(r, delay * attempt));
            }
        }
        if (Object.keys(SSG_TAXONOMY_CACHE).length === 0) {
            console.warn("[SSG Bus] Timed out fetching /ssg/matrix, initializing fallback baseline.");
            SSG_TAXONOMY_CACHE["sdxl_base"] = FALLBACK_SDXL_SPEC;
            window.SSG_TAXONOMY_CACHE = SSG_TAXONOMY_CACHE;
        } else if (force) {
            console.warn("[SSG Bus] Forced /ssg/matrix refresh failed; retaining previous in-memory cache.");
        }
        return SSG_TAXONOMY_CACHE;
    })();
    return _matrixLoadPromise;
}
ensureModelMatrixLoaded();

/**
 * Fast advisory UI fallback sniffer mapping checkpoint paths/filenames to
 * atomic master matrix keys. Authoritative architecture detection is performed
 * backend-side via .safetensors binary header inspection first
 * (Header -> Sidecar -> Filename/Folder) in Model Omnibus.
 */
export function sniffModelArchitecture(modelStr) {
    if (!modelStr || modelStr === "None") return "sdxl_base";
    const clean = modelStr.toLowerCase().replace(/\\/g, "/");

    // ── Specialist New Open DiTs ──
    if (clean.includes("ideogram")) {
        return /ideogram[\s._-]*4[._-]?6(?:$|[^0-9])/i.test(clean) ? "ideogram46" : "ideogram4";
    }
    if (clean.includes("newbie")) return "newbie_image";
    if (clean.includes("ernie")) {
        return (clean.includes("turbo") || clean.includes("fast")) ? "ernie_image_turbo" : "ernie_image";
    }
    if (clean.includes("anima") && !clean.includes("animatediff") && !clean.includes("animagine")) {
        return (clean.includes("turbo") || clean.includes("fast")) ? "anima_turbo" : "anima";
    }

    // ── Flux.3 Klein Ecosystem ──
    if (clean.includes("flux.3") || clean.includes("flux3") || clean.includes("flux-3") || clean.includes("flux_3") || clean.includes("f3-image")) {
        if (clean.includes("distill") || clean.includes("turbo")) return "flux3_klein_distilled";
        return "flux3_klein";
    }

    // ── Flux.2 Ecosystem ──
    if (clean.includes("flux.2") || clean.includes("flux2") || clean.includes("klein")) {
        if (clean.includes("dev") && !clean.includes("klein")) return "flux2_dev";
        if (clean.includes("4b")) return "flux2_klein_4b";
        return "flux2_klein_9b";
    }

    // ── Chroma Single-Stream DiT (before Flux so flux_chroma / gonzalomo / photonic route cleanly) ──
    if (clean.includes("gonzalomo") || clean.includes("gonzalo")) {
        return "chroma_turbo";
    }
    if (clean.includes("chroma") || clean.includes("photonic")) {
        if (clean.includes("turbo") || clean.includes("flash") || clean.includes("fast") || clean.includes("distill") || clean.includes("hyper")) {
            return "chroma_turbo";
        }
        return "chroma";
    }

    // ── Flux.1 Ecosystem (Kontext before generic Flux.1) ──
    if (clean.includes("kontext")) return "flux_kontext";
    if (clean.includes("flux")) {
        if (clean.includes("schnell")) return "flux_schnell";
        if (clean.includes("hyper") || clean.includes("lightning") || clean.includes("fast")) return "flux_fast";
        return "flux_dev";
    }

    // ── MOSS-Image & HunyuanDiT Ecosystems ──
    if (clean.includes("moss")) {
        if (clean.includes("turbo") || clean.includes("fast") || clean.includes("distill")) {
            return "moss_image_turbo";
        }
        return "moss_image_base";
    }
    if (clean.includes("hunyuan")) {
        if (clean.includes("video") || clean.includes("i2v") || clean.includes("t2v") || clean.includes("1.5") || clean.includes("1_5")) {
            return (clean.includes("1.5") || clean.includes("1_5")) ? "hunyuan_video_15" : "hunyuan_video";
        }
        if (clean.includes("turbo") || clean.includes("distill")) {
            return "hunyuan_dit_turbo";
        }
        return "hunyuan_dit";
    }

    // ── Alibaba DiT Ecosystem (Z-Image & Qwen-Image) ──
    if (clean.includes("z_image") || clean.includes("z-image") || clean.includes("zimage")) {
        if (clean.includes("turbo") || clean.includes("fast") || clean.includes("distill")) {
            return "z_image_turbo";
        }
        return "z_image_base";
    }
    if (
        clean.includes("qwen_image_edit") ||
        clean.includes("qwen-image-edit") ||
        clean.includes("qwenimageedit") ||
        (clean.includes("qwen") && clean.includes("edit")) ||
        clean.includes("2509") ||
        clean.includes("2511")
    ) {
        return "qwen_image_edit";
    }
    if (
        clean.includes("noctq") ||
        (clean.includes("qwen") && (clean.includes("image") || clean.includes("2.1") || clean.includes("2_1") || clean.includes("dit")))
    ) {
        if (clean.includes("turbo") || clean.includes("fast")) {
            return "qwen_image_21_turbo";
        }
        return "qwen_image_21";
    }

    // ── Krea 2 Ecosystem ──
    if (clean.includes("krea")) {
        if (clean.includes("turbo") || clean.includes("fast") || clean.includes("distill")) {
            return "krea2_turbo";
        }
        return "krea2_raw";
    }

    // ── SD 3.5 Ecosystem ──
    if (clean.includes("sd3.5") || clean.includes("sd35") || clean.includes("sd3_5") || clean.includes("sd3")) {
        if (clean.includes("turbo") || clean.includes("fast")) return "sd35_large_turbo";
        if (clean.includes("medium")) return "sd35_medium";
        return "sd35_large";
    }

    // ── Specialist & Linear DiT ──
    if (clean.includes("sana")) return "sana";
    if (clean.includes("lumina")) return "lumina2";
    if (clean.includes("pixart")) return "pixart";
    if (clean.includes("auraflow")) return "auraflow";
    if (clean.includes("kolors")) return "kolors";

    // ── Specialized Anime & Scoring ──
    if (clean.includes("pony") || clean.includes("pdxl") || clean.includes("autism")) return "pony_v6";

    const pieSpec = SSG_TAXONOMY_CACHE["illustrious_pie"];
    const pieKeywords = (Array.isArray(pieSpec?.sniff_keywords) && pieSpec.sniff_keywords.length > 0)
        ? pieSpec.sniff_keywords
        : [
            "derbypie", "sweetpie", "applepie", "cherrypie", "illustrious_pie",
            "dessert", "lamington", "kingcake", "king_cake", "king cake",
            "jellyroll", "jelly_roll", "jelly roll", "bananasplit", "banana_split", "banana split",
            "affogato", "chocolatecake", "chocolate_cake", "chocolate cake",
            "donuts", "eclair", "gelato", "honeybun", "honey_bun", "honey bun",
            "icecream", "ice_cream", "ice cream", "macaron", "parfait"
        ];
    const hasFlanToken = /(?:^|[_\-\s./])flan(?:$|[_\-\s./\d]|xl|il|v\d)/i.test(clean);
    if (pieKeywords.some(k => k && clean.includes(String(k).toLowerCase())) || hasFlanToken) {
        return "illustrious_pie";
    }

    const ilFtSpec = SSG_TAXONOMY_CACHE["illustrious_finetune"];
    const ilFtKeywords = (Array.isArray(ilFtSpec?.sniff_keywords) && ilFtSpec.sniff_keywords.length > 0)
        ? ilFtSpec.sniff_keywords
        : [
            "fluffy", "perfectdeliberate", "janku", "chenkin", "rouwei",
            "wai", "wainsfw", "wai_nsfw", "hassaku", "cyberrealistic_il",
            "plantmilk", "amanatsu", "konpa", "raemu", "obsession",
            "miaomiao", "ilustmix", "prefectillustrious", "prefect_illustrious",
            "novaanime", "nova_anime", "nova3dcg", "nova_3dcg", "kohaku_xl"
        ];
    const hasPieToken = /(?:^|[_\-\s./])pie(?:$|[_\-\s./\d]|xl|il|v\d)/i.test(clean) || clean.includes("derbypie");
    const isIllustriousParent = clean.includes("illustrious") || clean.includes("noob") || clean.includes("animagine") || clean.includes("ilxl") || clean.includes("illuxl");
    const isIllustriousFinetuneKw = ilFtKeywords.some(k => k && clean.includes(String(k).toLowerCase()));

    if ((isIllustriousParent || isIllustriousFinetuneKw) && (hasPieToken || hasFlanToken)) {
        return "illustrious_pie";
    }
    if (isIllustriousFinetuneKw) {
        return "illustrious_finetune";
    }
    if (isIllustriousParent) {
        const isFinetune = ["fluffy", "anime", "finetune", "v1.1", "v1.2", "chibi"].some(k => clean.includes(k));
        return isFinetune ? "illustrious_finetune" : "illustrious";
    }

    // ── Dynamic Matrix SSOT sniff_keywords Fallback (for any matrix-defined keywords) ──
    for (const [fKey, fSpec] of Object.entries(SSG_TAXONOMY_CACHE || {})) {
        if (!fSpec || !Array.isArray(fSpec.sniff_keywords) || fSpec.sniff_keywords.length === 0) continue;
        if (fKey === "sdxl_base") continue;
        if (fSpec.sniff_keywords.some(k => k && clean.includes(String(k).toLowerCase()))) {
            return fKey;
        }
    }

    // ── SDXL Ecosystem ──
    if (clean.includes("sdxl")) {
        if (clean.includes("turbo")) return "sdxl_turbo";
        if (clean.includes("lightning") || clean.includes("hyper") || clean.includes("fast")) return "sdxl_lightning";
        return "sdxl_base";
    }
    // ── Video & Audio-Visual Ecosystems ──
    if (clean.includes("wan")) {
        if (clean.includes("2.2") || clean.includes("2_2") || clean.includes("wan22")) {
            return (clean.includes("5b") || clean.includes("ti2v")) ? "wan_22_ti2v_5b" : "wan_22";
        }
        return clean.includes("i2v") ? "wan_21_i2v" : "wan_21_t2v";
    }
    if (clean.includes("skyreels")) return clean.includes("v1") ? "hunyuan_video" : "wan_22";
    if (clean.includes("ltx")) {
        if (clean.includes("2.5") || clean.includes("2_5")) return "ltx_video_25";
        if (clean.includes("2.3") || clean.includes("2_3")) return "ltx_video_23";
        if (clean.includes("2.0") || clean.includes("ltx-2") || clean.includes("ltx2")) return "ltx_video_2";
        return "ltx_video_1";
    }
    if (clean.includes("minimax") || clean.includes("hailuo")) return "minimax_h3";
    if (clean.includes("kandinsky")) {
        if (clean.includes("6")) return "kandinsky_6";
        if (clean.includes("5")) return "kandinsky_5";
    }
    if (clean.includes("cogvideo")) return "cogvideox";
    if (clean.includes("mochi")) return "mochi";
    if (clean.includes("cosmos")) return clean.includes("14b") ? "cosmos_14b" : "cosmos_7b";
    if (clean.includes("animatediff")) return clean.includes("xl") ? "animatediff_sdxl" : "animatediff_sd15";

    if (clean.includes("turbo")) return "sdxl_turbo";
    if (clean.includes("lightning")) return "sdxl_lightning";

    // ── Legacy Diffusion ──
    if (clean.includes("sd2") || clean.includes("sd-2") || clean.includes("sd_2") || clean.includes("768-v") || clean.includes("v2-1")) return "sd2";
    if (clean.includes("sd15") || clean.includes("sd-1.5") || clean.includes("sd_1.5") || clean.includes("v1-5")) return "sd15";

    return "sdxl_base";
}

/**
 * Returns architecture specification from the cached matrix SSOT.
 */
export function getTaxonomySpec(familyKey) {
    const cleanKey = (familyKey || "").toLowerCase().trim();
    if (SSG_TAXONOMY_CACHE[cleanKey]) {
        return SSG_TAXONOMY_CACHE[cleanKey];
    }
    return SSG_TAXONOMY_CACHE["sdxl_base"] || FALLBACK_SDXL_SPEC;
}

const VALID_VARIANT_BADGES = new Set(["RAW", "TURBO", "LIGHTNING", "DISTILLED", "FAST", "BASE"]);

const FAMILY_VARIANT_MAP = {
    krea2_raw: "RAW",
    krea2_turbo: "TURBO",
    sdxl_lightning: "LIGHTNING",
    sdxl_turbo: "TURBO",
    flux3_klein_distilled: "DISTILLED",
    flux_schnell: "DISTILLED",
    flux_fast: "FAST",
    z_image_turbo: "TURBO",
    qwen_image_21_turbo: "TURBO",
    chroma_turbo: "TURBO",
    sd35_large_turbo: "TURBO",
    moss_image_turbo: "TURBO",
    hunyuan_dit_turbo: "TURBO",
    ernie_image_turbo: "TURBO",
    anima_turbo: "TURBO"
};

/**
 * Resolves a standardized uppercase variant badge:
 * "RAW", "TURBO", "LIGHTNING", "DISTILLED", "FAST", "BASE", or null if indeterminate.
 */
export function resolveModelVariantBadge(familyKey = "", fileNameOrMeta = "") {
    const cleanFamily = String(familyKey || "").toLowerCase().trim();

    let explicitBadge = null;
    const probeParts = [];

    if (fileNameOrMeta && typeof fileNameOrMeta === "object") {
        const pre = String(fileNameOrMeta.variant_badge || "").toUpperCase().trim();
        if (VALID_VARIANT_BADGES.has(pre)) explicitBadge = pre;
        const rawJson = (fileNameOrMeta.raw_json && typeof fileNameOrMeta.raw_json === "object") ? fileNameOrMeta.raw_json : {};
        const modelObj = (rawJson.model && typeof rawJson.model === "object") ? rawJson.model : {};
        const strFields = [
            fileNameOrMeta.name, fileNameOrMeta.path, fileNameOrMeta.file,
            fileNameOrMeta.stem, fileNameOrMeta.folder, fileNameOrMeta.base_model,
            fileNameOrMeta.baseModel, rawJson.baseModel, rawJson.base_model,
            rawJson.name, modelObj.name
        ];
        for (const sf of strFields) {
            if (typeof sf === "string" && sf.trim() && !["unknown", "none"].includes(sf.trim().toLowerCase())) {
                probeParts.push(sf.trim());
            }
        }
        const arrayFields = [
            fileNameOrMeta.tags, fileNameOrMeta.category_tags, fileNameOrMeta.triggers,
            rawJson.tags, rawJson.trainedWords, modelObj.tags
        ];
        for (const af of arrayFields) {
            if (!Array.isArray(af)) continue;
            for (const item of af) {
                const tok = typeof item === "string" ? item : (item && typeof item.tag === "string" ? item.tag : "");
                if (tok && tok.trim()) probeParts.push(tok.trim());
            }
        }
    } else if (typeof fileNameOrMeta === "string") {
        const trimmed = fileNameOrMeta.trim();
        if (trimmed && !["none", "unknown"].includes(trimmed.toLowerCase())) {
            probeParts.push(trimmed);
        }
    }

    const probe = probeParts.join(" ").toLowerCase().replace(/\\/g, "/");
    if (probe) {
        if (/(?:^|[_\-\s./()[\]])lightning(?:$|[_\-\s./()[\]\d])/i.test(probe)) return "LIGHTNING";
        if (/(?:^|[_\-\s./()[\]])turbo(?:$|[_\-\s./()[\]\d])/i.test(probe)) return "TURBO";
        if (/(?:^|[_\-\s./()[\]])(?:distill(?:ed)?|schnell)(?:$|[_\-\s./()[\]\d])/i.test(probe)) return "DISTILLED";
        if (/(?:^|[_\-\s./()[\]])raw(?:$|[_\-\s./()[\]\d])/i.test(probe) || probe.includes("krea2_raw") || probe.includes("krea-2-raw")) return "RAW";
        if (/(?:^|[_\-\s./()[\]])(?:hyper|fast|flash|dmd2|lcm)(?:$|[_\-\s./()[\]\d])/i.test(probe)) return "FAST";
        if (/(?:^|[_\-\s./()[\]])base(?:$|[_\-\s./()[\]\d])/i.test(probe)) return "BASE";
    }

    if (explicitBadge) return explicitBadge;

    if (cleanFamily && !["auto", "unknown", "unfiltered"].includes(cleanFamily)) {
        if (FAMILY_VARIANT_MAP[cleanFamily]) return FAMILY_VARIANT_MAP[cleanFamily];
        if (cleanFamily.includes("lightning")) return "LIGHTNING";
        if (cleanFamily.includes("turbo")) return "TURBO";
        if (cleanFamily.includes("distill") || cleanFamily.includes("schnell")) return "DISTILLED";
        if (cleanFamily.includes("raw")) return "RAW";
        if (cleanFamily.includes("fast") || cleanFamily.includes("hyper")) return "FAST";
        return "BASE";
    }

    return probe ? "BASE" : null;
}

export const VARIANT_BADGE_STYLES = {
    LIGHTNING: {
        key: "LIGHTNING",
        letter: "L",
        name: "Lightning",
        color: "#FDE047",
        border: "rgba(253, 224, 71, 0.55)",
        bg: "rgba(253, 224, 71, 0.14)"
    },
    TURBO: {
        key: "TURBO",
        letter: "T",
        name: "Turbo",
        color: "#FB7185",
        border: "rgba(251, 113, 133, 0.55)",
        bg: "rgba(251, 113, 133, 0.14)"
    },
    FAST: {
        key: "FAST",
        letter: "F",
        name: "Fast",
        color: "#FDBA74",
        border: "rgba(253, 186, 116, 0.55)",
        bg: "rgba(253, 186, 116, 0.14)"
    },
    DISTILLED: {
        key: "DISTILLED",
        letter: "D",
        name: "Distilled",
        color: "#7DD3FC",
        border: "rgba(125, 211, 252, 0.55)",
        bg: "rgba(125, 211, 252, 0.14)"
    },
    BASE: {
        key: "BASE",
        letter: "B",
        name: "Base",
        color: "#D6B88D",
        border: "rgba(214, 184, 141, 0.55)",
        bg: "rgba(214, 184, 141, 0.14)"
    },
    RAW: {
        key: "RAW",
        letter: "R",
        name: "Raw",
        color: "#C98A63",
        border: "rgba(201, 138, 99, 0.55)",
        bg: "rgba(201, 138, 99, 0.14)"
    }
};

export function getVariantBadgeMeta(variantTag) {
    const clean = String(variantTag || "").toUpperCase().trim();
    if (!clean || !VALID_VARIANT_BADGES.has(clean)) return null;
    return VARIANT_BADGE_STYLES[clean] || null;
}

export function buildVariantBadgeHtml(variantTag, mode = "full") {
    const meta = getVariantBadgeMeta(variantTag);
    if (!meta) return "";
    const isLetter = String(mode || "full").toLowerCase() === "letter";
    const label = isLetter ? meta.letter : meta.key;
    const pad = isLetter ? "1px 5px" : "1px 6px";
    const minW = isLetter ? "min-width:16px;justify-content:center;" : "";
    const fontSize = isLetter ? "9px" : "8.5px";
    const modeCls = isLetter ? "ssg-variant-badge-letter" : "ssg-variant-badge-full";
    const variantCls = `ssg-variant-${meta.key.toLowerCase()}`;
    return `<span class="ssg-variant-badge ${modeCls} ${variantCls}" title="${meta.name}" style="display:inline-flex;align-items:center;${minW}padding:${pad};border-radius:3px;font-size:${fontSize};font-weight:700;font-family:monospace;letter-spacing:0.35px;line-height:1.2;color:${meta.color};background:${meta.bg};border:1px solid ${meta.border};flex-shrink:0;white-space:nowrap;box-sizing:border-box;">${label}</span>`;
}

export function applyVariantBadgeElement(el, variantTag, mode = "letter") {
    if (!el) return false;
    const meta = getVariantBadgeMeta(variantTag);
    if (!meta) {
        el.style.display = "none";
        el.textContent = "";
        el.title = "";
        return false;
    }
    const isLetter = String(mode || "letter").toLowerCase() === "letter";
    el.className = `ssg-variant-badge ${isLetter ? "ssg-variant-badge-letter" : "ssg-variant-badge-full"} ssg-variant-${meta.key.toLowerCase()}`;
    el.textContent = isLetter ? meta.letter : meta.key;
    el.title = meta.name;
    el.style.cssText = `display:inline-flex;align-items:center;${isLetter ? "min-width:16px;justify-content:center;" : ""}padding:${isLetter ? "1px 5px" : "1px 6px"};border-radius:3px;font-size:${isLetter ? "9px" : "8.5px"};font-weight:700;font-family:monospace;letter-spacing:0.35px;line-height:1.2;color:${meta.color};background:${meta.bg};border:1px solid ${meta.border};flex-shrink:0;white-space:nowrap;box-sizing:border-box;`;
    return true;
}

export function createVariantBadgeElement(variantTag, mode = "letter") {
    const meta = getVariantBadgeMeta(variantTag);
    if (!meta) return null;
    const span = document.createElement("span");
    applyVariantBadgeElement(span, variantTag, mode);
    return span;
}

export function getVariantMismatchAdvisory(loraVariant, modelVariant) {
    const lv = String(loraVariant || "").toUpperCase().trim();
    const mv = String(modelVariant || "").toUpperCase().trim();
    if (!lv || !mv || lv === mv) return null;
    const fastSet = new Set(["TURBO", "DISTILLED", "LIGHTNING", "FAST"]);
    const baseSet = new Set(["BASE", "RAW"]);
    if (fastSet.has(lv) && baseSet.has(mv)) {
        return `⚠ [${lv}] LoRA paired with [${mv}] model — consider lowering LoRA strength (e.g. 0.55–0.80) or adjusting steps to prevent over-baking.`;
    }
    if (baseSet.has(lv) && fastSet.has(mv)) {
        return `⚠ [${lv}] LoRA paired with [${mv}] model — turbo/distilled models react strongly; consider tuning LoRA strength (e.g. 0.60–0.85).`;
    }
    return null;
}

export function getSocketNodeForChannel(channelId, nodeOrGraph = null) {
    if (!channelId || channelId === "None" || channelId === "No Sockets Available") return null;
    const targetGraph = resolveRootGraph(
        nodeOrGraph?.graph
        || ((nodeOrGraph && (nodeOrGraph._nodes || nodeOrGraph.nodes || nodeOrGraph.extra)) ? nodeOrGraph : null)
        || app?.graph
    );
    const canvasId = getCanvasIdForGraph(targetGraph);
    const registry = getCanvasState(canvasId).socketRegistry;

    if (registry[channelId]?.node?.graph && getCanvasIdForGraph(registry[channelId].node.graph) === canvasId) {
        return registry[channelId].node;
    }
    const visited = new Set();
    const findSocketInGraph = (graph) => {
        if (!graph || visited.has(graph)) return null;
        visited.add(graph);
        const nodes = graph._nodes || graph.nodes || [];
        for (const n of nodes) {
            if (!n) continue;
            if ((n.type === "SSGSmartSocket" || n.comfyClass === "SSGSmartSocket") && n.properties?.channel_id === channelId) {
                return n;
            }
            if (n.subgraph) {
                const nested = findSocketInGraph(n.subgraph);
                if (nested) return nested;
            }
            if (n.innerGraph) {
                const nested = findSocketInGraph(n.innerGraph);
                if (nested) return nested;
            }
        }
        return null;
    };
    const found = findSocketInGraph(targetGraph);
    if (found) {
        const lane = found.properties?.bus_lane !== undefined ? found.properties.bus_lane : 1;
        const isDormant = (lane === 0) || !!found._isDormant;
        registry[channelId] = {
            node: found,
            channel_id: channelId,
            module_id: found.properties?.module_id || null,
            bus_lane: lane,
            bus_role: isDormant ? "PARKED" : "ACTIVE",
            is_dormant: isDormant,
            bypass: Boolean(found.properties?.bypass) || found.mode === 4
        };
        return found;
    }
    if (registry[channelId]?.node && (!registry[channelId].node.graph || getCanvasIdForGraph(registry[channelId].node.graph) === canvasId)) {
        return registry[channelId].node;
    }
    return null;
}

export function isSocketHardBypassed(node) {
    if (!node) return false;
    if (node.mode === 4) return true;
    const rootGraph = resolveRootGraph(node.graph || app?.graph);
    if (node.type === "SSGSmartSocket" || node.comfyClass === "SSGSmartSocket") {
        if (Boolean(node.properties?.bypass)) return true;
        const chanId = node.properties?.channel_id;
        if (chanId && rootGraph) {
            const allNodes = rootGraph._nodes || rootGraph.nodes || [];
            for (const n of allNodes) {
                if (!n || n === node) continue;
                const ts = n.widgets?.find(w => w?.name === "target_socket")?.value || n.properties?.target_socket;
                if (ts === chanId && n.mode === 4) return true;
            }
        }
        return false;
    }
    const targetSocket = node.widgets?.find(w => w?.name === "target_socket")?.value ||
        node.properties?.target_socket;
    if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
        return false;
    }
    const socketNode = getSocketNodeForChannel(targetSocket, node);
    if (socketNode) {
        return socketNode.mode === 4 || Boolean(socketNode.properties?.bypass);
    }
    const rec = getSocketRegistryForNode(node)?.[targetSocket];
    if (rec && (rec.node?.mode === 4 || (rec.bypass === true && (!rec.node || rec.node.properties?.bypass !== false)))) {
        return true;
    }
    return false;
}

export function isSeedInputLinked(node, socketNode = null) {
    const checkInputs = (inputs) => {
        if (!Array.isArray(inputs)) return false;
        return inputs.some(
            (inp) =>
                inp &&
                (inp.label === "seed_in" || inp.name === "seed_in") &&
                inp.link !== null &&
                inp.link !== undefined
        );
    };
    return checkInputs(socketNode?.inputs) || checkInputs(node?.inputs);
}

export function applySeedWidgetVisibility(node, seedLinked) {
    if (!node || !Array.isArray(node.widgets)) return;
    const hidden = Boolean(seedLinked);
    for (const wName of ["seed", "control_after_generate"]) {
        const w = node.widgets.find((x) => x && x.name === wName);
        if (!w) continue;
        if (w._ssgOrigType === undefined) {
            w._ssgOrigType = w.type;
        }
        if (!Object.prototype.hasOwnProperty.call(w, "_ssgOrigComputeSize")) {
            w._ssgOrigComputeSize = w.computeSize ?? null;
        }
        w.disabled = hidden;
        w.hidden = hidden;
        if (w.options) {
            w.options.hidden = hidden;
        }
        if (hidden) {
            w.type = "hidden";
            w.computeSize = () => [0, -4];
        } else {
            w.type = w._ssgOrigType || "number";
            if (w._ssgOrigComputeSize) {
                w.computeSize = w._ssgOrigComputeSize;
            } else {
                delete w.computeSize;
            }
        }
        const displayVal = hidden ? "none" : "";
        for (const key of ["element", "inputEl"]) {
            const el = w[key];
            if (el?.style) {
                el.style.display = displayVal;
            }
            const domWrapper = el?.closest?.(".dom-widget");
            if (domWrapper?.style) {
                domWrapper.style.display = displayVal;
            }
        }
    }
    if (node.graph) {
        node.arrange?.();
    }
    node.setDirtyCanvas?.(true, true);
}

export function resetSeedWidgets(node, activeApp = null) {
    if (!node || !Array.isArray(node.widgets)) {
        return { seedReset: false, controlReset: false, controlValue: null };
    }
    const canvas = activeApp?.canvas || (typeof window !== "undefined" ? window.app?.canvas : undefined);
    const applyWidgetValue = (w, nextVal) => {
        if (!w) return false;
        const prevVal = w.value;
        if (typeof w.setValue === "function") {
            try {
                w.setValue(nextVal, { node, canvas });
            } catch (_) {
                w.value = nextVal;
            }
        }
        if (w.value !== nextVal) {
            w.value = nextVal;
        }
        if (w.inputEl && "value" in w.inputEl && String(w.inputEl.value) !== String(nextVal)) {
            w.inputEl.value = String(nextVal);
        }
        if (typeof w.callback === "function") {
            try {
                w.callback(nextVal, canvas, node);
            } catch (_) {}
        }
        if (prevVal !== nextVal && typeof node.onWidgetChanged === "function") {
            try {
                node.onWidgetChanged(w.name, nextVal, prevVal, w);
            } catch (_) {}
        }
        return true;
    };

    let seedReset = false;
    let controlReset = false;
    let controlValue = null;

    const seedW = node.widgets.find((x) => x && x.name === "seed");
    if (seedW) {
        seedReset = applyWidgetValue(seedW, 0);
    }

    const ctrlW = node.widgets.find((x) => x && x.name === "control_after_generate");
    if (ctrlW) {
        const rawVals = typeof ctrlW.options?.values === "function"
            ? ctrlW.options.values()
            : ctrlW.options?.values;
        const vals = Array.isArray(rawVals)
            ? rawVals
            : (rawVals && typeof rawVals === "object" ? Object.values(rawVals) : null);
        let targetCtrl = "randomize";
        if (Array.isArray(vals) && vals.length > 0 && !vals.includes("randomize")) {
            targetCtrl = vals.includes("fixed") ? "fixed" : vals[0];
        }
        controlValue = targetCtrl;
        controlReset = applyWidgetValue(ctrlW, targetCtrl);
    }

    if ((seedReset || controlReset) && typeof node.setDirtyCanvas === "function") {
        node.setDirtyCanvas(true, true);
    }
    return { seedReset, controlReset, controlValue };
}

function _collectCanvasGraphNodes(rootGraph) {
    const out = [];
    if (!rootGraph) return out;
    const visited = new Set();
    const walk = (g) => {
        if (!g || visited.has(g)) return;
        visited.add(g);
        const list = g._nodes || g.nodes || [];
        for (const n of list) {
            if (!n) continue;
            out.push(n);
            if (n.subgraph) walk(n.subgraph);
            if (n.innerGraph) walk(n.innerGraph);
        }
    };
    walk(rootGraph);
    return out;
}

export function isSocketLeasedByAnotherNode(channelId, currentNode) {
    if (!channelId || channelId === "None" || channelId === "No Sockets Available") return false;
    const graph = resolveRootGraph(currentNode?.graph || app?.graph);
    if (!graph) return false;
    const allNodes = _collectCanvasGraphNodes(graph);
    for (const node of allNodes) {
        if (!node || node === currentNode) continue;
        const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
        if (targetSocket && String(targetSocket).trim() === channelId) {
            return true;
        }
    }
    return false;
}

export function isSmartRouterBankB(val) {
    return val === true || val === "Bank B" || val === "B" || val === 1 || val === "1";
}

function getLinkFromGraphs(linkId, nodeGraph = null, rootGraph = null) {
    if (linkId === null || linkId === undefined) return null;
    const strId = String(linkId);
    for (const g of [nodeGraph, rootGraph]) {
        const links = g?.links;
        if (!links) continue;
        if (Array.isArray(links)) {
            const found = links.find(l => l && String(l.id) === strId);
            if (found) return found;
        } else if (typeof links === "object") {
            if (links[linkId]) return links[linkId];
            if (links[strId]) return links[strId];
            for (const k in links) {
                if (links[k] && String(links[k].id) === strId) return links[k];
            }
        }
    }
    return null;
}

function getNodeByIdFromGraphs(nodeId, nodeGraph = null, rootGraph = null) {
    if (nodeId === null || nodeId === undefined) return null;
    for (const g of [nodeGraph, rootGraph]) {
        if (!g) continue;
        if (typeof g.getNodeById === "function") {
            const found = g.getNodeById(nodeId);
            if (found) return found;
        }
        const list = g._nodes || g.nodes || [];
        const match = list.find(n => n && (n.id === nodeId || String(n.id) === String(nodeId)));
        if (match) return match;
    }
    return null;
}

export function getActiveRouterModelInputs(routerNode) {
    if (!routerNode || !Array.isArray(routerNode.inputs)) return [];
    const swW = routerNode.widgets?.find(w => w && w.name === "router_switch");
    const isBankB = isSmartRouterBankB(swW?.value);
    const suffix = isBankB ? "_B" : "_A";

    const bankInputs = [];
    for (let idx = 0; idx < routerNode.inputs.length; idx++) {
        const inp = routerNode.inputs[idx];
        if (!inp || inp.link === null || inp.link === undefined) continue;
        const name = String(inp.name || "");
        const matchesSuffix = name.endsWith(suffix);
        const matchesParity = !name.endsWith("_A") && !name.endsWith("_B") && ((idx % 2 === 1) === isBankB);
        if (matchesSuffix || matchesParity) {
            bankInputs.push(inp);
        }
    }

    const scoreInput = (inp) => {
        const t = String(inp.type || "").toUpperCase();
        const lbl = String(inp.label || "").toLowerCase();
        const nm = String(inp.name || "").toLowerCase();
        if (t === "MODEL" || lbl.includes("model") || nm.includes("model")) return 0;
        if (t === "*") return 1;
        return 2;
    };

    return bankInputs.sort((a, b) => scoreInput(a) - scoreInput(b));
}

export function extractOmnibusModelInfo(omnibusNode) {
    if (!omnibusNode) return null;
    const modelWidget = omnibusNode.widgets?.find(w => w && ["model_name", "ckpt_name", "unet_name"].includes(w.name));
    const liveWidgetModel = (modelWidget?.value && typeof modelWidget.value === "string" && modelWidget.value !== "None")
        ? modelWidget.value.trim()
        : "";

    let manualTarget = "";
    let slotModel = "";
    let hintFamily = "";
    const cfgWidget = omnibusNode.widgets?.find(w => w && w.name === "deck_config");
    if (cfgWidget?.value) {
        try {
            const cfg = typeof cfgWidget.value === "string" ? JSON.parse(cfgWidget.value) : cfgWidget.value;
            if (cfg && typeof cfg === "object") {
                const rawTarget = String(cfg.target_model || "").trim();
                if (rawTarget && !["AUTO", "UNKNOWN"].includes(rawTarget.toUpperCase())) {
                    manualTarget = rawTarget;
                }
                const activeSlot = cfg.slots?.[cfg.active_slot || "A"];
                if (activeSlot?.model_name && activeSlot.model_name !== "None") {
                    slotModel = String(activeSlot.model_name).trim();
                }
                if (cfg.sniffed_family_hint && String(cfg.sniffed_family_hint).trim().toUpperCase() !== "UNKNOWN") {
                    hintFamily = String(cfg.sniffed_family_hint).trim();
                }
            }
        } catch (_) { }
    }

    const effectiveModel = liveWidgetModel || slotModel;
    if (manualTarget) {
        return { family_key: manualTarget, model_name: effectiveModel || "" };
    }
    if (effectiveModel) {
        const inferred = sniffModelArchitecture(effectiveModel);
        if (inferred && inferred !== "UNKNOWN") {
            return { family_key: inferred, model_name: effectiveModel };
        }
    }
    if (hintFamily) {
        return { family_key: hintFamily, model_name: effectiveModel || "" };
    }
    return null;
}

export function resolvePairedOmnibusForSocket(socketNode, graphInstance = null) {
    if (!socketNode) return null;
    const chanId = socketNode.properties?.channel_id;
    if (!chanId) return null;
    const rootGraph = graphInstance || socketNode.graph || app?.graph;
    if (!rootGraph) return null;

    const visited = new Set();
    const findInGraph = (g) => {
        if (!g || visited.has(g)) return null;
        visited.add(g);
        const list = g._nodes || g.nodes || [];
        for (const n of list) {
            if (!n || n === socketNode) continue;
            const isOmnibus = n.comfyClass === "SSGModelOmnibus" || n.type === "SSGModelOmnibus" || n.properties?.is_model_publisher === true;
            if (isOmnibus) {
                const ts = n.properties?.target_socket || n.widgets?.find(w => w && w.name === "target_socket")?.value;
                if (ts && String(ts).trim() === String(chanId).trim()) {
                    return n;
                }
            }
            if (n.subgraph) {
                const nested = findInGraph(n.subgraph);
                if (nested) return nested;
            }
            if (n.innerGraph) {
                const nested = findInGraph(n.innerGraph);
                if (nested) return nested;
            }
        }
        return null;
    };
    return findInGraph(rootGraph);
}

/**
 * Router-aware physical model wire sniffer:
 * Traces upstream from a node (or its paired Smart Socket's model pin) across
 * Reroute, SSGSmartRouter (strictly following the active Bank A / Bank B pin),
 * and upstream SSGSmartSocket -> paired SSGModelOmnibus or standard loader nodes.
 */
export function sniffPhysicalModelWireThroughRouter(node, appInstance = null) {
    const activeApp = appInstance || app;
    const rootGraph = node?.graph || activeApp?.graph;
    if (!rootGraph || !node) return null;

    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w && w.name === "target_socket")?.value;
    const socketNode = (targetSocket && targetSocket !== "None" && targetSocket !== "Unbound" && targetSocket !== "No Sockets Available")
        ? getSocketNodeForChannel(targetSocket)
        : null;

    const findModelPin = (inputs) => {
        if (!Array.isArray(inputs)) return null;
        return inputs.find(i => i && i.link !== null && i.link !== undefined && (
            i.type === "MODEL"
            || String(i.name || "").toLowerCase() === "model"
            || String(i.label || "").toLowerCase() === "model"
        )) || null;
    };

    const startPin = findModelPin(socketNode?.inputs) || findModelPin(node.inputs);
    if (!startPin || startPin.link === null || startPin.link === undefined) return null;

    const startGraph = (socketNode && socketNode.inputs?.includes(startPin)) ? (socketNode.graph || rootGraph) : (node.graph || rootGraph);
    const firstLink = getLinkFromGraphs(startPin.link, startGraph, rootGraph);
    let current = firstLink ? getNodeByIdFromGraphs(firstLink.origin_id, startGraph, rootGraph) : null;
    const visited = new Set();
    let depth = 0;

    while (current && depth < 16) {
        const visitKey = current.id !== undefined ? current.id : current;
        if (visited.has(visitKey)) break;
        visited.add(visitKey);

        const cType = String(current.type || current.comfyClass || "");

        if (cType === "Reroute" || cType.toLowerCase().includes("reroute")) {
            const rLinkId = current.inputs?.[0]?.link;
            const rLink = getLinkFromGraphs(rLinkId, current.graph || rootGraph, rootGraph);
            current = rLink ? getNodeByIdFromGraphs(rLink.origin_id, current.graph || rootGraph, rootGraph) : null;
            depth++;
            continue;
        }

        if (cType === "SSGSmartRouter") {
            const activeInputs = getActiveRouterModelInputs(current);
            const activePin = activeInputs[0] || null;
            const rLink = activePin ? getLinkFromGraphs(activePin.link, current.graph || rootGraph, rootGraph) : null;
            current = rLink ? getNodeByIdFromGraphs(rLink.origin_id, current.graph || rootGraph, rootGraph) : null;
            depth++;
            continue;
        }

        if (cType === "SSGModelOmnibus" || current.properties?.is_model_publisher === true) {
            const omInfo = extractOmnibusModelInfo(current);
            if (omInfo?.family_key) {
                return { family_key: omInfo.family_key, model_name: omInfo.model_name || "", origin_node: current };
            }
        }

        if (cType === "SSGSmartSocket") {
            const pairedOmnibus = resolvePairedOmnibusForSocket(current, current.graph || rootGraph);
            if (pairedOmnibus) {
                const omInfo = extractOmnibusModelInfo(pairedOmnibus);
                if (omInfo?.family_key) {
                    return { family_key: omInfo.family_key, model_name: omInfo.model_name || "", origin_node: pairedOmnibus };
                }
            }
            const sockModelPin = findModelPin(current.inputs);
            if (sockModelPin) {
                const sLink = getLinkFromGraphs(sockModelPin.link, current.graph || rootGraph, rootGraph);
                current = sLink ? getNodeByIdFromGraphs(sLink.origin_id, current.graph || rootGraph, rootGraph) : null;
                depth++;
                continue;
            }
            return null;
        }

        if (current.properties?.family_key && !["AUTO", "UNKNOWN", "UNFILTERED"].includes(String(current.properties.family_key).toUpperCase())) {
            return { family_key: String(current.properties.family_key).trim(), model_name: "", origin_node: current };
        }
        const loaderW = current.widgets?.find(w => w && ["ckpt_name", "unet_name", "model_name", "diffusion_model", "gguf_name", "checkpoint_name"].includes(w.name) && typeof w.value === "string" && w.value.trim() && w.value !== "None");
        if (loaderW) {
            const str = String(loaderW.value).trim();
            const inferred = sniffModelArchitecture(str);
            if (inferred && inferred !== "UNKNOWN") {
                return { family_key: inferred, model_name: str, origin_node: current };
            }
        }

        const titleCandidates = [current.title, current.type].filter(Boolean);
        for (const c of titleCandidates) {
            const str = String(c);
            if (!str || str === "None" || str === "Load Checkpoint" || str === "Load Diffusion Model") continue;
            const inferred = sniffModelArchitecture(str);
            if (inferred && inferred !== "sdxl_base") {
                return { family_key: inferred, model_name: "", origin_node: current };
            }
            if (str.toLowerCase().includes("sdxl")) {
                return { family_key: "sdxl_base", model_name: "", origin_node: current };
            }
        }

        const prevPin = findModelPin(current.inputs) || current.inputs?.[0];
        const prevLinkId = prevPin?.link;
        const prevLink = getLinkFromGraphs(prevLinkId, current.graph || rootGraph, rootGraph);
        current = prevLink ? getNodeByIdFromGraphs(prevLink.origin_id, current.graph || rootGraph, rootGraph) : null;
        depth++;
    }

    return null;
}

export const SSG_BUS_OWNED_DOMAINS = [
    "prompting",
    "sampling",
    "input",
    "detailers",
    "loras",
    "image_fx",
];

/**
 * Evicts any window.SSG_BUS channel domain entries owned by `node.id` across lanes 0-5
 * (preserving `preserveLane` if provided) and dispatches `ssg:bus_lane_updated` for
 * any evicted active lane (> 0).
 */
export function clearOwnedBusEntries(node, preserveLane = null) {
    const evicted = [];
    if (!node || node.id === undefined || node.id === null) return evicted;
    const canvasState = getCanvasStateForNode(node);
    const channels = canvasState.bus?.channels;
    if (!channels) return evicted;

    const ownerId = node.id;
    const ownerIdStr = String(ownerId);
    const matchesOwner = (entry) => (
        entry &&
        typeof entry === "object" &&
        entry.node_id !== undefined &&
        entry.node_id !== null &&
        (entry.node_id === ownerId || String(entry.node_id) === ownerIdStr)
    );

    const preserveNum = (preserveLane !== null && preserveLane !== undefined && Number.isFinite(Number(preserveLane)))
        ? Math.trunc(Number(preserveLane))
        : null;

    const dispatchQueue = [];

    for (let ch = 0; ch <= 5; ch++) {
        if (preserveNum !== null && ch === preserveNum) continue;
        const laneObj = channels[ch];
        if (!laneObj || typeof laneObj !== "object") continue;

        for (const domain of SSG_BUS_OWNED_DOMAINS) {
            const entry = laneObj[domain];
            if (!entry || typeof entry !== "object") continue;

            if (domain === "detailers") {
                if (matchesOwner(entry)) {
                    delete laneObj.detailers;
                    evicted.push({ lane: ch, domain: "detailers" });
                    if (ch > 0) dispatchQueue.push({ lane: ch, source: "detailers" });
                    continue;
                }
                for (const subKey of Object.keys(entry)) {
                    if (matchesOwner(entry[subKey])) {
                        delete entry[subKey];
                        evicted.push({ lane: ch, domain: `detailers.${subKey}` });
                        if (ch > 0) dispatchQueue.push({ lane: ch, source: subKey });
                    }
                }
                if (Object.keys(entry).length === 0) {
                    delete laneObj.detailers;
                }
            } else if (matchesOwner(entry)) {
                if (domain === "loras") {
                    laneObj.loras = null;
                } else {
                    delete laneObj[domain];
                }
                if (domain === "prompting" && matchesOwner(laneObj.metadata)) {
                    delete laneObj.metadata;
                }
                evicted.push({ lane: ch, domain });
                if (ch > 0) dispatchQueue.push({ lane: ch, source: domain });
            }
        }
    }

    for (const item of dispatchQueue) {
        const detail = {
            canvas_id: canvasState.canvasId,
            lane: item.lane,
            source: item.source,
            evicted: true
        };
        if (item.source === "loras") {
            detail.count = 0;
            detail.evicted_anchors = [];
            detail.removed_lora_files = [];
        } else if (item.source === "spit_shine") {
            detail.enabled = false;
        }
        window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", { detail }));
    }

    return evicted;
}

export class SSGBusEngine {
    /**
     * Publishes model state to the highway backplane.
     * Dormant or parked sockets are shunted to Channel 0 (isolated parking).
     */
    static publishModelSignal(modelLoaderNode, payload) {
        if (!modelLoaderNode) return;
        if (modelLoaderNode.properties?.is_model_publisher !== true) {
            return;
        }
        const targetSocket = modelLoaderNode.properties?.target_socket ||
            modelLoaderNode.widgets?.find(w => w.name === "target_socket")?.value;
        const socketNode = getSocketNodeForChannel(targetSocket, modelLoaderNode);
        if (!socketNode) return;

        const canvasState = getCanvasStateForNode(modelLoaderNode);
        const busChannels = canvasState.bus.channels;
        const isDormant = !!socketNode._isDormant || socketNode.properties?.bus_lane === 0;
        const lane = isDormant ? 0 : (socketNode.properties?.bus_lane ?? 1);
        const now = Date.now();
        const incomingModelName = payload?.model_name || "None";
        const existingModel = busChannels?.[lane]?.model;
        const alreadyOwnsLane = existingModel && existingModel.node_id === modelLoaderNode.id && existingModel.model_name === incomingModelName;
        if (
            alreadyOwnsLane &&
            modelLoaderNode._lastPublishTime &&
            (now - modelLoaderNode._lastPublishTime) < 50 &&
            modelLoaderNode._lastPublishedModel === incomingModelName &&
            modelLoaderNode._lastPublishedLane === lane
        ) {
            return;
        }
        modelLoaderNode._lastPublishTime = now;
        modelLoaderNode._lastPublishedModel = incomingModelName;
        modelLoaderNode._lastPublishedLane = lane;

        const role = isDormant ? "PARKED" : "ACTIVE";
        const rawModelName = payload.model_name || "None";
        const familyKey = payload.family_key || sniffModelArchitecture(rawModelName);
        const spec = getTaxonomySpec(familyKey);
        const cleanStem = rawModelName.replace(/\\/g, "/").split("/").pop();
        const bannerText = payload.banner_text || `${spec.display_name} | ${cleanStem}`;
        const laneObj = busChannels[lane] || {};
        const prevModel = laneObj.model?.model_name;
        const isSwap = prevModel && prevModel !== "None" && prevModel !== rawModelName;

        // Preserve existing channel modules (loras, optics, prompt data) instead of nuking the channel
        busChannels[lane] = laneObj;

        // Channel-level monotonic revision tick
        const nextRevision = (laneObj._revision || 0) + 1;
        busChannels[lane]._revision = nextRevision;

        busChannels[lane].model = {
            node_id: modelLoaderNode.id,
            authority_weight: 100,
            family_key: familyKey,
            model_family: familyKey,
            spec: spec,
            banner_text: bannerText,
            model_name: rawModelName,
            model_stem: cleanStem,
            revision: nextRevision,
            weight_dtype: payload.weight_dtype || "default",
            clip_type: payload.clip_type || "AUTO",
            clip_device: payload.clip_device || "default",
            conditioning_mode: payload.conditioning_mode || spec.conditioning_mode || "dual",
            encoder_topology: payload.encoder_topology || spec.encoder_topology || "single",
            prompt_dialect: payload.prompt_dialect || spec.prompt_dialect || "natural_prose",
            timestamp: Date.now()
        };

        if (isSwap && !isDormant) {
            window.dispatchEvent(new CustomEvent("ssg:bus_lane_flushed", {
                detail: {
                    canvas_id: canvasState.canvasId,
                    lane: lane,
                    previous_model: prevModel,
                    new_model: rawModelName,
                    family_key: familyKey,
                    revision: nextRevision
                }
            }));
        }
        window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
            detail: {
                canvas_id: canvasState.canvasId,
                lane: lane,
                source: "model_loader",
                role: role,
                is_dormant: isDormant,
                family_key: familyKey,
                spec: spec,
                revision: nextRevision,
                socket_id: targetSocket
            }
        }));
    }

    /**
     * Queries the highway for active model signals on the node's bound lane.
     * Returns dormant indicators when parked on Lane 0.
     */
    static getHighwaySignal(currentNode, fallbackLane = null) {
        const targetSocket = currentNode?.properties?.target_socket ||
            currentNode?.widgets?.find(w => w.name === "target_socket")?.value;
        const canvasState = getCanvasStateForNode(currentNode);
        const busChannels = canvasState.bus.channels;
        const socketNode = getSocketNodeForChannel(targetSocket, currentNode);
        if (!socketNode) {
            const hasFallbackLane = fallbackLane !== null && fallbackLane !== undefined && Number.isFinite(Number(fallbackLane));
            if (hasFallbackLane) {
                const lane = Number(fallbackLane);
                const channelState = busChannels?.[lane]?.model;
                if (channelState && channelState.family_key) {
                    const cleanFamKey = String(channelState.family_key).toLowerCase().trim();
                    const spec = SSG_TAXONOMY_CACHE[cleanFamKey] || channelState.spec || getTaxonomySpec(channelState.family_key);
                    const famKeyLower = (spec.family_key || channelState.family_key || "").toLowerCase();
                    const isDit = !famKeyLower.includes("animatediff") && Boolean(
                        spec.format_distribution?.toLowerCase().includes("dit") ||
                        spec.latent_scale?.toLowerCase().includes("dit") ||
                        [
                            "flux", "chroma", "z_image", "qwen", "krea", "sd3", "sana", "lumina", "auraflow", "pixart", "moss", "hunyuan",
                            "ernie", "anima", "ideogram", "newbie", "wan", "ltx", "minimax", "kandinsky", "cogvideo", "mochi", "cosmos"
                        ].some(k => famKeyLower.includes(k))
                    );
                    return {
                        is_bound: true,
                        lane: lane,
                        role: "ACTIVE",
                        is_dormant: false,
                        family_key: channelState.family_key,
                        model_name: channelState.model_name || "",
                        spec: spec,
                        banner_text: channelState.banner_text || spec.display_name,
                        is_dit: isDit,
                        weights_allowed: Boolean(spec.prompt_weighting_supported),
                        conditioning_mode: channelState.conditioning_mode || spec.conditioning_mode || "dual",
                        encoder_topology: channelState.encoder_topology || spec.encoder_topology || "single",
                        prompt_dialect: channelState.prompt_dialect || spec.prompt_dialect || "natural_prose",
                        model_state: channelState
                    };
                }
            }
            const defaultSpec = getTaxonomySpec("sdxl_base");
            return {
                is_bound: false,
                lane: hasFallbackLane ? Number(fallbackLane) : null,
                role: "UNBOUND",
                is_dormant: false,
                family_key: "sdxl_base",
                spec: defaultSpec,
                banner_text: "UNPAIRED (No Socket)",
                is_dit: false,
                weights_allowed: true,
                conditioning_mode: "dual",
                encoder_topology: "dual",
                prompt_dialect: "hybrid_prose_tags"
            };
        }

        const isDormant = !!socketNode._isDormant || socketNode.properties?.bus_lane === 0;
        const isHardBypassed = isSocketHardBypassed(currentNode);
        const lane = isDormant ? 0 : (socketNode.properties?.bus_lane ?? 1);
        const role = isDormant ? "PARKED" : "ACTIVE";
        const channelState = busChannels?.[lane]?.model;

        if (channelState && channelState.family_key) {
            const cleanFamKey = String(channelState.family_key).toLowerCase().trim();
            const spec = SSG_TAXONOMY_CACHE[cleanFamKey] || channelState.spec || getTaxonomySpec(channelState.family_key);
            const famKeyLower = (spec.family_key || channelState.family_key || "").toLowerCase();
            const isDit = !famKeyLower.includes("animatediff") && Boolean(
                spec.format_distribution?.toLowerCase().includes("dit") ||
                spec.latent_scale?.toLowerCase().includes("dit") ||
                [
                    "flux", "chroma", "z_image", "qwen", "krea", "sd3", "sana", "lumina", "auraflow", "pixart", "moss", "hunyuan",
                    "ernie", "anima", "ideogram", "newbie", "wan", "ltx", "minimax", "kandinsky", "cogvideo", "mochi", "cosmos"
                ].some(k => famKeyLower.includes(k))
            );
            return {
                is_bound: true,
                lane: lane,
                role: role,
                is_dormant: isDormant,
                is_hard_bypassed: isHardBypassed,
                family_key: channelState.family_key,
                model_name: channelState.model_name || "",
                spec: spec,
                banner_text: isDormant ? "[B0: PARKED]" : (channelState.banner_text || spec.display_name),
                is_dit: isDit,
                weights_allowed: Boolean(spec.prompt_weighting_supported),
                conditioning_mode: channelState.conditioning_mode || spec.conditioning_mode || "dual",
                encoder_topology: channelState.encoder_topology || spec.encoder_topology || "single",
                prompt_dialect: channelState.prompt_dialect || spec.prompt_dialect || "natural_prose",
                model_state: channelState
            };
        }

        const fallbackKey = "sdxl_base";
        const fallbackSpec = getTaxonomySpec(fallbackKey);
        return {
            is_bound: true,
            lane: lane,
            role: role,
            is_dormant: isDormant,
            is_hard_bypassed: isHardBypassed,
            family_key: fallbackKey,
            spec: fallbackSpec,
            banner_text: isDormant ? "[B0: PARKED]" : `${fallbackSpec.display_name} (Default)`,
            is_dit: false,
            weights_allowed: true,
            conditioning_mode: "dual",
            encoder_topology: "dual",
            prompt_dialect: "hybrid_prose_tags"
        };
    }

    /**
     * Subscribes a node component to reactive bus events on its assigned lane.
     * Fires an immediate snapshot sync upon registration so newly created
     * or dropped nodes never start stale.
     */
    static subscribeToBus(currentNode, callback, fallbackLane = null) {
        if (!currentNode || typeof callback !== "function") return () => { };

        const resolveFallbackLane = () => {
            const raw = (typeof fallbackLane === "function") ? fallbackLane(currentNode) : fallbackLane;
            return (raw !== undefined) ? raw : null;
        };

        const listener = (e) => {
            if (!isEventForNodeCanvas(currentNode, e)) return;
            const isHydratedEvent = (e?.type === "ssg:canvas_hydrated");
            if (!isHydratedEvent && (isCanvasHydrating(currentNode) || isRedundantFlushNetworkEvent(currentNode, e))) {
                return;
            }
            if (typeof window.SSG_applyHardBypassVisualState === "function") {
                window.SSG_applyHardBypassVisualState(currentNode);
            }
            const currentSignal = SSGBusEngine.getHighwaySignal(currentNode, resolveFallbackLane());
            if (isHydratedEvent) {
                callback(currentSignal, Object.assign({}, e?.detail || {}, { source: "canvas_hydrated", lane: currentSignal.lane }));
                return;
            }
            if (e?.type === "ssg:hard_bypass_changed" || e?.type === "ssg:canvas_switched") {
                callback(currentSignal, e.detail);
                return;
            }
            const eventLane = e?.detail?.lane;
            if (currentSignal.lane !== null) {
                if (eventLane === undefined || eventLane === currentSignal.lane) {
                    callback(currentSignal, e.detail);
                }
                return;
            }
            // Standalone / physically-wired nodes (lane === null) still react to bus sync, router bank switches, and model flushes
            if (
                eventLane === undefined ||
                e?.type === "ssg:bus_lane_flushed" ||
                e?.type === "ssg:socket_lane_changed" ||
                e?.type === "ssg:bus_sync_tick" ||
                e?.type === "ssg:network_updated" ||
                e?.type === "ssg:matrix_hydrated" ||
                (e?.type === "ssg:bus_lane_updated" && e?.detail?.source === "model_loader")
            ) {
                callback(currentSignal, e.detail);
            }
        };

        window.addEventListener("ssg:network_updated", listener);
        window.addEventListener("ssg:matrix_hydrated", listener);
        window.addEventListener("ssg:bus_lane_updated", listener);
        window.addEventListener("ssg:bus_lane_flushed", listener);
        window.addEventListener("ssg:bus_sync_tick", listener);
        window.addEventListener("ssg:socket_lane_changed", listener);
        window.addEventListener("ssg:hard_bypass_changed", listener);
        window.addEventListener("ssg:canvas_switched", listener);
        window.addEventListener("ssg:canvas_hydrated", listener);

        // Immediate snapshot dispatch: eliminates cold-drop desync (deferred when canvas is actively hydrating)
        if (!isCanvasHydrating(currentNode)) {
            try {
                if (typeof window.SSG_applyHardBypassVisualState === "function") {
                    window.SSG_applyHardBypassVisualState(currentNode);
                }
                const initialSignal = SSGBusEngine.getHighwaySignal(currentNode, resolveFallbackLane());
                callback(initialSignal, { source: "initial_subscription", lane: initialSignal.lane });
            } catch (err) {
                console.warn("[SSG Bus] Initial subscription sync failed:", err);
            }
        }

        return () => {
            window.removeEventListener("ssg:network_updated", listener);
            window.removeEventListener("ssg:matrix_hydrated", listener);
            window.removeEventListener("ssg:bus_lane_updated", listener);
            window.removeEventListener("ssg:bus_lane_flushed", listener);
            window.removeEventListener("ssg:bus_sync_tick", listener);
            window.removeEventListener("ssg:socket_lane_changed", listener);
            window.removeEventListener("ssg:hard_bypass_changed", listener);
            window.removeEventListener("ssg:canvas_switched", listener);
            window.removeEventListener("ssg:canvas_hydrated", listener);
        };
    }
}
window.SSGBusEngine = SSGBusEngine;

// ── Suite-Wide Master Reset (Pack 1 HUD Chord: Ctrl + Alt + Shift -> MASTER RESET) ──
let _ssgMasterResetInFlight = false;

function _ensureMasterResetToastStyles() {
    if (typeof document === "undefined" || !document.head) return;
    if (document.getElementById("ssg-master-reset-toast-styles")) return;
    const style = document.createElement("style");
    style.id = "ssg-master-reset-toast-styles";
    style.textContent = `
@keyframes ssgMasterResetToastLife {
    0% { opacity: 0; transform: translate(-50%, 10px); }
    8% { opacity: 1; transform: translate(-50%, 0); }
    82% { opacity: 1; transform: translate(-50%, 0); }
    100% { opacity: 0; transform: translate(-50%, -6px); }
}
.ssg-master-reset-toast {
    position: fixed;
    left: 50%;
    bottom: 24px;
    transform: translate(-50%, 0);
    z-index: 100020;
    padding: 10px 18px;
    border-radius: 8px;
    border: 1px solid #00E1FF;
    background: rgba(8, 12, 20, 0.96);
    color: #E2F8FF;
    font: 600 12px/1.4 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.55), 0 0 18px rgba(0, 225, 255, 0.25);
    cursor: pointer;
    pointer-events: auto;
    animation: ssgMasterResetToastLife 4.2s ease forwards;
}
.ssg-master-reset-toast.warn {
    border-color: #F59E0B;
    color: #FEF3C7;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.55), 0 0 18px rgba(245, 158, 11, 0.25);
}
`;
    document.head.appendChild(style);
}

function _showMasterResetToast(message, isWarn = false) {
    if (typeof document === "undefined" || !document.body) return;
    _ensureMasterResetToastStyles();
    const existing = document.querySelector(".ssg-master-reset-toast");
    if (existing) existing.remove();
    const toast = document.createElement("div");
    toast.className = `ssg-master-reset-toast${isWarn ? " warn" : ""}`;
    toast.setAttribute("role", "status");
    toast.textContent = message;
    toast.addEventListener("click", () => toast.remove());
    toast.addEventListener("animationend", () => toast.remove(), { once: true });
    document.body.appendChild(toast);
}
function _isSocketChannelBound(channelId) {
    return Boolean(
        channelId
        && channelId !== "None"
        && channelId !== "No Sockets Available"
        && channelId !== "Unbound"
    );
}

function _clearNodeAndBoundSocketBypass(node, activeApp = null, seenSockets = null) {
    if (!node) return false;
    let cleared = false;

    const isSocketNode = node.type === "SSGSmartSocket" || node.comfyClass === "SSGSmartSocket";
    if (node.mode === 2 || node.mode === 4) {
        node.mode = 0;
        cleared = true;
    }

    node.properties = node.properties || {};
    if (node.properties.bypass || "bypass" in node.properties) {
        if (node.properties.bypass !== false) cleared = true;
        node.properties.bypass = false;
    }
    if (node.properties.bypassed || "bypassed" in node.properties) {
        if (node.properties.bypassed !== false) cleared = true;
        node.properties.bypassed = false;
    }

    if (Array.isArray(node.widgets)) {
        for (const w of node.widgets) {
            if (!w || w.name !== "bypass") continue;
            if (w.value !== false) {
                w.value = false;
                cleared = true;
                if (typeof w.callback === "function") {
                    try {
                        w.callback(false, activeApp?.canvas, node);
                    } catch (_) {}
                }
            }
        }
    }

    if (isSocketNode) {
        const chanId = node.properties.channel_id;
        if (chanId) {
            const reg = getSocketRegistryForNode(node, activeApp);
            if (reg && reg[chanId]) reg[chanId].bypass = false;
        }
        if (typeof node.updateSocketBannerState === "function") {
            try { node.updateSocketBannerState(); } catch (_) {}
        }
        if (typeof window !== "undefined" && typeof window.SSG_applyHardBypassVisualState === "function") {
            try { window.SSG_applyHardBypassVisualState(node, false); } catch (_) {}
        }
        node.setDirtyCanvas?.(true, true);
    } else {
        const targetSocket = node.properties.target_socket
            || node.widgets?.find(w => w && w.name === "target_socket")?.value;
        if (_isSocketChannelBound(targetSocket)) {
            const socketNode = getSocketNodeForChannel(targetSocket, node);
            if (socketNode && (!seenSockets || !seenSockets.has(socketNode))) {
                seenSockets?.add(socketNode);
                if (socketNode.mode === 2 || socketNode.mode === 4) {
                    socketNode.mode = 0;
                    cleared = true;
                }
                socketNode.properties = socketNode.properties || {};
                if (socketNode.properties.bypass !== false) {
                    socketNode.properties.bypass = false;
                    cleared = true;
                }
                if (Array.isArray(socketNode.widgets)) {
                    const sbw = socketNode.widgets.find(w => w && w.name === "bypass");
                    if (sbw && sbw.value !== false) {
                        sbw.value = false;
                        cleared = true;
                        if (typeof sbw.callback === "function") {
                            try { sbw.callback(false, activeApp?.canvas, socketNode); } catch (_) {}
                        }
                    }
                }
                const reg = getSocketRegistryForNode(node, activeApp);
                if (reg && reg[targetSocket]) {
                    reg[targetSocket].bypass = false;
                }
                if (typeof socketNode.updateSocketBannerState === "function") {
                    try { socketNode.updateSocketBannerState(); } catch (_) {}
                }
                if (typeof window !== "undefined" && typeof window.SSG_applyHardBypassVisualState === "function") {
                    try { window.SSG_applyHardBypassVisualState(socketNode, false); } catch (_) {}
                }
                socketNode.setDirtyCanvas?.(true, true);
            }
        }
    }

    if (typeof window !== "undefined") {
        if (typeof window.SSG_clearHardBypassState === "function") {
            try { window.SSG_clearHardBypassState(node); } catch (_) {}
        } else if (typeof window.SSG_applyHardBypassVisualState === "function") {
            try { window.SSG_applyHardBypassVisualState(node, false); } catch (_) {}
        }
    }
    return cleared;
}

const SSG_DEFAULT_EXAMPLE_IMAGE = "SSG_example.png";

function _isResettableImageNode(node) {
    if (!node) return false;
    return (
        node.comfyClass === "LoadImage"
        || node.type === "LoadImage"
        || node.comfyClass === "SSGMugshot"
        || node.type === "SSGMugshot"
    );
}

function _resetLoadImageNode(node, activeApp = null, targetImage = SSG_DEFAULT_EXAMPLE_IMAGE) {
    if (!_isResettableImageNode(node)) return false;

    const imgWidget = Array.isArray(node.widgets)
        ? node.widgets.find(w => w && w.name === "image")
        : null;
    if (!imgWidget) return false;

    const values = imgWidget.options?.values;
    if (Array.isArray(values) && values.length > 0 && !values.includes(targetImage)) {
        return false;
    }

    const changed = imgWidget.value !== targetImage;
    if (typeof imgWidget.setValue === "function") {
        try {
            imgWidget.setValue(targetImage, { node, canvas: activeApp?.canvas });
        } catch (_) {
            imgWidget.value = targetImage;
        }
    }
    if (imgWidget.value !== targetImage) {
        imgWidget.value = targetImage;
    }

    if (typeof imgWidget.callback === "function") {
        try {
            imgWidget.callback(targetImage, activeApp?.canvas, node);
        } catch (_) {}
    }

    node.setDirtyCanvas?.(true, true);
    return changed;
}

export async function handleMasterResetRequest(event = null) {
    if (_ssgMasterResetInFlight) {
        return { ok: false, skipped: true, reason: "already_in_flight" };
    }
    _ssgMasterResetInFlight = true;

    let telemetryOk = false;
    let cleared = [];
    let resetNodes = 0;
    let resetLoadImages = 0;
    let failedNodes = 0;
    let unbypassedNodes = 0;
    let canvasReloaded = false;
    const errors = [];

    try {
        // 1. Wipe saved telemetry overrides (model_pairings.json & module_defaults.json)
        try {
            let res = await fetch("/ssg/telemetry/master_reset", {
                method: "POST",
                headers: { "Content-Type": "application/json" }
            });
            if (res && res.status === 404) {
                res = await fetch("/ssg/telemetry/saved_overrides/reset", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" }
                });
            }
            if (res && res.ok) {
                const payload = await res.json().catch(() => ({}));
                telemetryOk = payload?.success !== false;
                cleared = Array.isArray(payload?.cleared)
                    ? payload.cleared
                    : ["model_pairings.json", "module_defaults.json"];
            } else {
                errors.push(`Telemetry reset HTTP ${res?.status ?? "error"}`);
            }
        } catch (err) {
            errors.push(`Telemetry reset failed: ${err?.message || err}`);
            console.warn("[SSG Master Reset] Failed clearing telemetry overrides:", err);
        }

        // 2. Force-reload Central Model Matrix specs
        try {
            await ensureModelMatrixLoaded(true);
        } catch (err) {
            errors.push(`Matrix reload failed: ${err?.message || err}`);
            console.warn("[SSG Master Reset] Failed reloading Model Matrix:", err);
        }

        // 3. Clear bypasses, re-point image loaders, and run silent factory + matrix resets on every node
        const activeApp = (typeof window !== "undefined" && window.app) ? window.app : app;
        const graph = activeApp?.graph || null;
        const nodes = Array.isArray(graph?._nodes) ? graph._nodes : [];
        const seenSockets = new Set();
        const source = event?.detail?.source || "master_reset";

        for (const node of nodes) {
            if (!node) continue;
            const factoryResetFn = typeof node._ssgFactoryReset === "function" ? node._ssgFactoryReset : null;
            const matrixResetFn = typeof node._ssgMatrixReset === "function" ? node._ssgMatrixReset : null;
            const nodeType = String(node.comfyClass || node.type || "");
            const isSocketNode = nodeType === "SSGSmartSocket";
            const isPack2OrSSG = Boolean(factoryResetFn || matrixResetFn) || isSocketNode || nodeType.startsWith("SSG");

            if (isPack2OrSSG) {
                try {
                    if (_clearNodeAndBoundSocketBypass(node, activeApp, seenSockets)) {
                        unbypassedNodes += 1;
                    }
                } catch (err) {
                    console.warn(`[SSG Master Reset] Failed clearing bypass on ${nodeType || `Node#${node.id ?? "?"}`}:`, err);
                }
            }

            if (_isResettableImageNode(node)) {
                try {
                    if (_resetLoadImageNode(node, activeApp, SSG_DEFAULT_EXAMPLE_IMAGE)) {
                        resetLoadImages += 1;
                    }
                } catch (err) {
                    console.warn(`[SSG Master Reset] Failed resetting ${nodeType || `Node#${node.id ?? "?"}`}:`, err);
                }
            }

            if (!factoryResetFn && !matrixResetFn) continue;
            try {
                if (factoryResetFn) {
                    await factoryResetFn.call(node, { skipRemoteDefaults: true, source });
                }
                if (matrixResetFn) {
                    await matrixResetFn.call(node, { skipRemoteReset: true, source });
                }
                resetNodes += 1;
            } catch (err) {
                failedNodes += 1;
                const label = nodeType || `Node#${node.id ?? "?"}`;
                errors.push(`${label}: ${err?.message || err}`);
                console.warn(`[SSG Master Reset] Failed resetting ${label}:`, err);
            }
        }

        // 4. Refresh bus telemetry, visuals, hydration & dirty marks in place (NO loadGraphData / reload)
        const canvasId = graph ? getCanvasIdForGraph(graph) : null;
        const busDetail = { source, canvasId };
        window.dispatchEvent(new CustomEvent("ssg:network_updated", { detail: busDetail }));
        window.dispatchEvent(new CustomEvent("ssg:bus_sync_tick", { detail: busDetail }));
        if (graph) {
            try {
                graph._version = (graph._version || 0) + 1;
                window.SSG_HydrationEngine?.flushGraphHydration?.(graph, activeApp);
                window.dispatchEvent(new CustomEvent("ssg:canvas_hydrated", { detail: busDetail }));
                canvasReloaded = true;
            } catch (err) {
                console.warn("[SSG Master Reset] In-place hydration refresh failed:", err);
            }
        }
        if (typeof window !== "undefined") {
            if (typeof window.SSG_syncAllHardBypassVisuals === "function") {
                try { window.SSG_syncAllHardBypassVisuals(activeApp); } catch (_) {}
            }
            if (typeof window.SSG_updateHUDState === "function") {
                try { window.SSG_updateHUDState(activeApp); } catch (_) {}
            }
        }
        try {
            const refreshedGraph = activeApp?.graph || graph;
            if (refreshedGraph && typeof refreshedGraph.setDirtyCanvas === "function") {
                refreshedGraph.setDirtyCanvas(true, true);
            }
            if (activeApp?.canvas && typeof activeApp.canvas.setDirty === "function") {
                activeApp.canvas.setDirty(true, true);
            }
        } catch (_) {}

        const ok = telemetryOk && failedNodes === 0;
        const msg = ok
            ? `Master Reset complete — cleared ${cleared.length || 2} telemetry files & reset ${resetNodes} module(s) to Matrix defaults.`
            : `Master Reset finished with warnings — telemetry: ${telemetryOk ? "cleared" : "failed"}, reset ${resetNodes} module(s), ${failedNodes} error(s).`;

        if (ok) {
            console.info(`[SSG Master Reset] ${msg}`);
        } else {
            console.warn(`[SSG Master Reset] ${msg}`, errors);
        }
        _showMasterResetToast(msg, !ok);

        const summary = { ok, telemetryOk, cleared, resetNodes, resetLoadImages, unbypassedNodes, failedNodes, canvasReloaded, errors };
        window.dispatchEvent(new CustomEvent("ssg:master_reset_complete", { detail: summary }));
        return summary;
    } finally {
        _ssgMasterResetInFlight = false;
    }
}

if (typeof window !== "undefined" && !window.__ssgMasterResetListenerRegistered) {
    window.__ssgMasterResetListenerRegistered = true;
    window.addEventListener("ssg:master_reset_request", (e) => {
        void handleMasterResetRequest(e);
    });
}
