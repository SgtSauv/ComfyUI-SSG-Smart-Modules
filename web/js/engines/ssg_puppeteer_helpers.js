// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_puppeteer_helpers.js
// Status: Pure Stateless Helpers, Constants, Bank Defaults, Search/Modality Utilities, Status Banner Formatter, and Studio CSS Injection for SSG Puppeteer.
// ==========================================================================

import {
    AW_BLUE,
    AW_EMERALD,
    isNodeHardBypassed
} from "../ssg_module_ui.js";
import {
    getTaxonomySpec,
    getSocketNodeForChannel
} from "../ssg_bus.js";

export const BOX_PALETTE = {
    0: "#FFFFFF",
    1: "#EF4444",
    2: "#F97316",
    3: "#EAB308",
    4: "#22C55E",
    5: "#3B82F6",
    6: "#A855F7"
};
export const BOX_LABELS = { 0: "Global", 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };
export const DEPTH_OPTIONS = ["FG", "MG", "BG"];
export const DEPTH_TO_ZINDEX = { BG: 10, MG: 20, FG: 30 };
export const BANK_KEYS = ["A", "B", "C", "D", "E"];
export const CN_TYPES = [
    { value: "pose", label: "Pose" },
    { value: "canny", label: "Canny / Edge" },
    { value: "depth", label: "Depth" },
    { value: "lineart", label: "LineArt" },
    { value: "softedge", label: "SoftEdge" },
    { value: "tile", label: "Tile / Pattern" }
];
export const CN_SOURCES = [
    { value: "stage_canvas", label: "Stage Canvas" },
    { value: "image_ref", label: "image_ref Pin" },
    { value: "asset", label: "Library Asset" }
];
export const MODALITY_ORDER = ["dwpose", "openpose", "pose", "depth", "canny", "lineart", "softedge", "scribble", "normal", "segment", "tile"];
export const MODALITY_DEFAULTS = {
    dwpose: { label: "DWPose", short: "DWP", color: "#00E1FF", strength: 0.90 },
    openpose: { label: "OpenPose", short: "OP", color: "#00E1FF", strength: 0.90 },
    pose: { label: "Pose", short: "POSE", color: "#00E1FF", strength: 0.90 },
    depth: { label: "Depth", short: "DEP", color: "#A855F7", strength: 0.75 },
    canny: { label: "Canny", short: "CAN", color: "#22C55E", strength: 0.65 },
    lineart: { label: "LineArt", short: "LIN", color: "#38BDF8", strength: 0.65 },
    softedge: { label: "SoftEdge", short: "SFT", color: "#F59E0B", strength: 0.70 },
    scribble: { label: "Scribble", short: "SCR", color: "#F59E0B", strength: 0.70 },
    normal: { label: "Normal", short: "NRM", color: "#818CF8", strength: 0.70 },
    segment: { label: "Segment", short: "SEG", color: "#EC4899", strength: 0.70 },
    tile: { label: "Tile", short: "TIL", color: "#14B8A6", strength: 0.65 }
};
export const ASPECT_RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"];
export const TARGET_NODE_WIDTH = 380;
export const MIN_POSE_SCALE = 0.25;
export const MAX_POSE_SCALE = 3.0;
export const GUIDE_HORIZONS = [
    { key: "eye", pct: 0.18, label: "EYE" },
    { key: "chest", pct: 0.38, label: "CHEST" },
    { key: "hip", pct: 0.55, label: "HIP" },
    { key: "floor", pct: 0.92, label: "FLOOR" }
];

export function clampPoseScale(val) {
    const n = Number(val);
    if (!Number.isFinite(n)) return 1.0;
    return Number(Math.max(MIN_POSE_SCALE, Math.min(MAX_POSE_SCALE, n)).toFixed(3));
}

export function clampPoseOffset(val) {
    const n = Number(val);
    if (!Number.isFinite(n)) return 0.0;
    return Number(Math.max(-2.0, Math.min(2.0, n)).toFixed(4));
}

export function getBoxTransform(box) {
    return {
        scale: clampPoseScale(box?.scale ?? 1.0),
        offset_x: clampPoseOffset(box?.offset_x ?? 0.0),
        offset_y: clampPoseOffset(box?.offset_y ?? 0.0)
    };
}

export function isBoxTransformed(box) {
    const t = getBoxTransform(box);
    return Math.abs(t.scale - 1.0) > 0.005 || Math.abs(t.offset_x) > 0.003 || Math.abs(t.offset_y) > 0.003;
}

export function resetBoxTransform(box) {
    if (!box) return;
    box.scale = 1.0;
    box.offset_x = 0.0;
    box.offset_y = 0.0;
}

export function isCapGlobalEndActive(bank) {
    const slotsList = Array.isArray(bank?.controlnet_slots) ? bank.controlnet_slots : [];
    const activeSlots = slotsList.filter(s => s && s.enabled !== false);
    const targetSlots = activeSlots.length > 0 ? activeSlots : slotsList;
    return targetSlots.length > 0 && targetSlots.every(s => s.use_global_end_step === true);
}

export function isImageRefLinked(node) {
    return Boolean(node?.inputs?.find(i => i && i.name === "image_ref")?.link != null);
}

export function isMaskRefLinked(node) {
    return Boolean(node?.inputs?.find(i => i && i.name === "mask_ref")?.link != null);
}

export function hasActiveImageRefSlot(bank) {
    const slots = Array.isArray(bank?.controlnet_slots) ? bank.controlnet_slots : [];
    return slots.some(s => (
        s
        && s.enabled !== false
        && !s.muted
        && String(s.source || "").trim().toLowerCase() === "image_ref"
    ));
}

export function isHmbIngestActiveOnLane(lane, appInstance = null) {
    const busState = window.SSG_BUS?.channels?.[lane]?.sampling?.topology_state;
    if (String(busState || "").toUpperCase() === "INGEST") return true;
    const graphNodes = appInstance?.graph?._nodes;
    if (Array.isArray(graphNodes)) {
        for (const cand of graphNodes) {
            if (!cand || cand.type !== "SSGHoldMyBeer") continue;
            const candSock = cand.properties?.target_socket || cand.widgets?.find(w => w.name === "target_socket")?.value;
            const sockNode = getSocketNodeForChannel(candSock);
            const candLane = sockNode?.properties?.bus_lane ?? cand.lane ?? 1;
            if (candLane === lane && String(cand.samplerCore?.state?.topology_state || "").toUpperCase() === "INGEST") {
                return true;
            }
        }
    }
    return false;
}

export function selectClosestAspectForResolution(familyKey, resPair) {
    if (!Array.isArray(resPair) || resPair.length < 2) return null;
    const rw = Number(resPair[0]);
    const rh = Number(resPair[1]);
    if (!(rw > 0 && rh > 0)) return null;
    const refAr = rw / rh;
    const spec = getTaxonomySpec(familyKey);
    const buckets = Array.isArray(spec?.native_resolutions) ? spec.native_resolutions : [];
    let bestBucketAr = refAr;
    let bestBucketDist = Infinity;
    for (const bStr of buckets) {
        const parts = String(bStr || "").toLowerCase().split("x").map(Number);
        if (parts.length === 2 && parts[0] > 0 && parts[1] > 0) {
            const ar = parts[0] / parts[1];
            const d = Math.abs(Math.log(ar / refAr));
            if (d < bestBucketDist) { bestBucketDist = d; bestBucketAr = ar; }
        }
    }
    let bestRatio = ASPECT_RATIOS[0];
    let bestDist = Infinity;
    for (const arStr of ASPECT_RATIOS) {
        const d = Math.abs(Math.log(parseAspectRatioValue(arStr) / bestBucketAr));
        if (d < bestDist) { bestDist = d; bestRatio = arStr; }
    }
    return bestRatio;
}

export function getModalityMeta(modKey) {
    const k = String(modKey || "").trim().toLowerCase();
    if (MODALITY_DEFAULTS[k]) return { id: k, ...MODALITY_DEFAULTS[k] };
    const cleanLabel = k ? k.replace(/[_-]+/g, " ").replace(/\b\w/g, c => c.toUpperCase()) : "Pose";
    return { id: k, label: cleanLabel, short: (k || "POS").slice(0, 3).toUpperCase(), color: "#00E1FF", strength: 0.75 };
}

export function buildModalitiesForAsset(asset, prevModalities = null) {
    if (!asset) return {};
    const modMap = {};
    const ownMod = String(asset.modality || "").trim().toLowerCase();
    const siblings = (asset.siblings && typeof asset.siblings === "object") ? asset.siblings : {};
    const available = {};
    if (ownMod) available[ownMod] = asset.name;
    for (const [m, relPath] of Object.entries(siblings)) {
        const mk = String(m || "").trim().toLowerCase();
        if (mk && relPath) available[mk] = relPath;
    }
    const orderedKeys = Object.keys(available).sort((a, b) => {
        const ia = MODALITY_ORDER.indexOf(a);
        const ib = MODALITY_ORDER.indexOf(b);
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
    });
    const prevEnabledKeys = new Set(
        Object.entries(prevModalities && typeof prevModalities === "object" ? prevModalities : {})
            .filter(([, v]) => v && v.enabled)
            .map(([k]) => String(k).toLowerCase())
    );
    for (const mk of orderedKeys) {
        const meta = getModalityMeta(mk);
        const prev = prevModalities?.[mk];
        const shouldEnable = mk === ownMod || (prevEnabledKeys.size > 1 && prevEnabledKeys.has(mk));
        modMap[mk] = {
            enabled: Boolean(shouldEnable),
            file: available[mk],
            source: asset.source || "builtin",
            strength: typeof prev?.strength === "number" ? prev.strength : meta.strength
        };
    }
    return modMap;
}

export function segmentMatchesTerm(segment, term) {
    const segLow = String(segment || "").trim().toLowerCase();
    const t = String(term || "").trim().toLowerCase();
    if (!segLow || !t) return false;
    const segSpaced = segLow.replace(/[_\-\s]+/g, " ").trim();
    const tSpaced = t.replace(/[_\-\s]+/g, " ").trim();
    if (segLow === t || segSpaced === tSpaced) return true;
    const segWords = segLow.split(/[_\-\s]+/).filter(Boolean);
    if (segWords.includes(t)) return true;
    if (t.length >= 3 && (segLow.startsWith(t) || segWords.some(w => w.startsWith(t)))) return true;
    return false;
}

export function getNestedFolderSegments(asset) {
    const tags = Array.isArray(asset?.folder_tags) ? asset.folder_tags.map(s => String(s || "").trim()).filter(Boolean) : [];
    const tierLow = String(asset?.tier || "").trim().toLowerCase();
    const nested = (tags.length > 0 && tags[0].toLowerCase() === tierLow) ? tags.slice(1) : [...tags];
    const seen = new Set(nested.map(s => s.toLowerCase()));
    const mod = String(asset?.modality || "").trim();
    const cat = String(asset?.category || "").trim();
    if (mod && !seen.has(mod.toLowerCase())) { nested.push(mod); seen.add(mod.toLowerCase()); }
    if (cat && cat.toLowerCase() !== tierLow && !seen.has(cat.toLowerCase())) nested.push(cat);
    return nested;
}

export function waterfallSearchPoses(assets, query) {
    const rawQ = String(query || "").trim();
    if (!rawQ) return assets;
    const terms = rawQ.toLowerCase().split(/\s+/).filter(Boolean);
    if (terms.length === 0) return assets;

    let pool = assets;

    // Level 1 — Tier Lock (SFW / NSFW / backgrounds / any top-level folder)
    const knownTiers = new Set(pool.map(a => String(a?.tier || "").trim().toLowerCase()).filter(Boolean));
    const tierTerms = [];
    const afterL1 = [];
    for (const t of terms) {
        const tSpaced = t.replace(/[_\-\s]+/g, " ");
        const matched = [...knownTiers].filter(kt => kt === t || kt.replace(/[_\-\s]+/g, " ") === tSpaced);
        if (matched.length > 0) tierTerms.push(...matched);
        else afterL1.push(t);
    }
    if (tierTerms.length > 0) {
        const allowed = new Set(tierTerms);
        pool = pool.filter(a => allowed.has(String(a?.tier || "").trim().toLowerCase()));
    }

    // Level 2 — Nested Folders / Modalities Lock (zero filename pollution)
    const afterL2 = [];
    for (const t of afterL1) {
        const folderHits = pool.filter(a => getNestedFolderSegments(a).some(seg => segmentMatchesTerm(seg, t)));
        if (folderHits.length > 0) pool = folderHits;
        else afterL2.push(t);
    }

    // Level 3 — Filename / Label / Pose Stem Fallback
    for (const t of afterL2) {
        const tSpaced = t.replace(/[_\-\s]+/g, " ").trim();
        pool = pool.filter(a => {
            const base = String(a?.name || "").replace(/\\/g, "/").split("/").pop().replace(/\.[^.]+$/, "").toLowerCase();
            const label = String(a?.label || "").toLowerCase();
            const stem = String(a?.pose_stem || "").toLowerCase();
            const hay = `${base} ${base.replace(/[_\-]+/g, " ")} ${label} ${stem} ${stem.replace(/[_\-]+/g, " ")}`;
            return hay.includes(t) || (tSpaced && hay.includes(tSpaced));
        });
    }
    return pool;
}

export function countEnabledModalitiesAcrossBoxes(boxes) {
    const mods = new Set();
    for (const b of (Array.isArray(boxes) ? boxes : [])) {
        if (!b || typeof b.modalities !== "object" || !b.modalities) continue;
        for (const [mk, cfg] of Object.entries(b.modalities)) {
            if (cfg && cfg.enabled && cfg.file) mods.add(String(mk).toLowerCase());
        }
    }
    return mods.size;
}

export function formatPoseCategoryLabel(catId, fallbackLabel = "") {
    const base = String(fallbackLabel || catId || "")
        .replace(/[_-]+/g, " ")
        .trim()
        .replace(/\b\w/g, ch => ch.toUpperCase());
    return (base || "General")
        .replace(/\bSfw\b/g, "SFW")
        .replace(/\bNsfw\b/g, "NSFW");
}

export function isPoseAssetNsfw(asset) {
    if (!asset) return false;
    if (typeof asset.is_nsfw === "boolean") return asset.is_nsfw;
    const cat = String(asset.category || "").toLowerCase();
    const name = String(asset.name || "").toLowerCase();
    return cat.includes("nsfw") || name.includes("nsfw");
}

export function findPoseAssetForBox(poseAssets, box) {
    if (!box || !box.pose_file || !Array.isArray(poseAssets)) return null;
    return poseAssets.find(a => a.name === box.pose_file && (!box.pose_source || a.source === box.pose_source))
        || poseAssets.find(a => a.name === box.pose_file)
        || null;
}

export function isBoxUsingSolidDepth(poseAssets, box) {
    if (!box) return false;
    const primaryAsset = findPoseAssetForBox(poseAssets, box);
    if (primaryAsset && String(primaryAsset.modality || "").toLowerCase() === "depth" && primaryAsset.multi_safe === false) {
        return true;
    }
    const depthCfg = box.modalities && typeof box.modalities === "object" ? box.modalities.depth : null;
    if (depthCfg && depthCfg.enabled && depthCfg.file && Array.isArray(poseAssets)) {
        const depthAsset = poseAssets.find(a => a.name === depthCfg.file && (!depthCfg.source || a.source === depthCfg.source))
            || poseAssets.find(a => a.name === depthCfg.file)
            || null;
        if (depthAsset && depthAsset.multi_safe === false) {
            return true;
        }
    }
    return false;
}

export function createDefaultControlNetSlot(idx = 1, type = "pose") {
    return {
        id: `slot_${Date.now()}_${idx}_${Math.floor(Math.random() * 1000)}`,
        enabled: true,
        muted: false,
        type: type,
        source: type === "pose" ? "stage_canvas" : "image_ref",
        controlnet_name: "",
        asset_name: "",
        asset_source: "builtin",
        strength: 1.0,
        start_step: 0.0,
        end_step: 0.60,
        use_global_end_step: false,
        auto_preprocess: true
    };
}

export function createDefaultBankPayload(bankKey = "A") {
    return {
        name: `Puppeteer ${bankKey}`,
        has_data: false,
        standalone_family: "AUTO",
        lock_boxes: false,
        show_guides: false,
        image_ref_mode: "ratio_lock",
        aspect_ratio: "1:1",
        active_box: 0,
        boxes: [
            {
                id: 0,
                label: "Global",
                coords: [0.0, 0.0, 1.0, 1.0],
                depth: "BG",
                z_index: 0,
                pose_file: "",
                pose_source: "builtin",
                scale: 1.0,
                offset_x: 0.0,
                offset_y: 0.0
            }
        ],
        controlnet_slots: []
    };
}

export function ensureBanksInitialized(node) {
    node.properties = node.properties || {};
    const rawActive = node.properties.active_slot || node.properties.active_bank || "A";
    const resolvedActive = BANK_KEYS.includes(rawActive) ? rawActive : "A";
    node.properties.active_slot = resolvedActive;
    node.properties.active_bank = resolvedActive;
    if (!node.properties.bank_slots || typeof node.properties.bank_slots !== "object") {
        node.properties.bank_slots = (node.properties.banks && typeof node.properties.banks === "object")
            ? node.properties.banks
            : {};
    }
    node.properties.banks = node.properties.bank_slots;
    for (const k of BANK_KEYS) {
        const b = node.properties.bank_slots[k];
        if (!b || typeof b !== "object") {
            node.properties.bank_slots[k] = createDefaultBankPayload(k);
        } else {
            if (!Array.isArray(b.boxes) || !b.boxes.some(x => Number(x.id) === 0)) {
                b.boxes = [
                    { id: 0, label: "Global", coords: [0, 0, 1, 1], depth: "BG", z_index: 0, pose_file: "", pose_source: "builtin", scale: 1.0, offset_x: 0.0, offset_y: 0.0 },
                    ...(Array.isArray(b.boxes) ? b.boxes : [])
                ];
            }
            for (const box of b.boxes) {
                if (!box || typeof box !== "object") continue;
                const t = getBoxTransform(box);
                box.scale = t.scale;
                box.offset_x = t.offset_x;
                box.offset_y = t.offset_y;
            }
            if (!Array.isArray(b.controlnet_slots)) {
                b.controlnet_slots = [];
            }
            if (!b.standalone_family) b.standalone_family = "AUTO";
            if (!b.aspect_ratio) b.aspect_ratio = "1:1";
            if (typeof b.show_guides !== "boolean") b.show_guides = false;
            if (b.image_ref_mode !== "character_mask") b.image_ref_mode = "ratio_lock";
        }
    }
    return node.properties.bank_slots;
}

export function clampCoords(coords) {
    if (!Array.isArray(coords) || coords.length !== 4) return [0.1, 0.1, 0.5, 0.9];
    let [x1, y1, x2, y2] = coords.map(v => Number(v));
    if (Number.isNaN(x1)) x1 = 0.1;
    if (Number.isNaN(y1)) y1 = 0.1;
    if (Number.isNaN(x2)) x2 = 0.5;
    if (Number.isNaN(y2)) y2 = 0.9;
    if (x2 < x1) [x1, x2] = [x2, x1];
    if (y2 < y1) [y1, y2] = [y2, y1];
    const minSpan = 0.08;
    if (x2 - x1 < minSpan) { x2 = Math.min(1.0, x1 + minSpan); x1 = Math.max(0.0, x2 - minSpan); }
    if (y2 - y1 < minSpan) { y2 = Math.min(1.0, y1 + minSpan); y1 = Math.max(0.0, y2 - minSpan); }
    return [
        Number(Math.max(0.0, Math.min(1.0 - minSpan, x1)).toFixed(4)),
        Number(Math.max(0.0, Math.min(1.0 - minSpan, y1)).toFixed(4)),
        Number(Math.max(minSpan, Math.min(1.0, x2)).toFixed(4)),
        Number(Math.max(minSpan, Math.min(1.0, y2)).toFixed(4))
    ];
}

export function parseAspectRatioValue(ratioStr) {
    const clean = String(ratioStr || "1:1").trim();
    if (clean.includes(":")) {
        const parts = clean.split(":").map(Number);
        if (parts.length === 2 && parts[0] > 0 && parts[1] > 0) return parts[0] / parts[1];
    }
    return 1.0;
}

export function aspectToTargetDims(ratioStr, pixelBudget = 1048576) {
    const ratio = parseAspectRatioValue(ratioStr);
    const w = Math.max(64, Math.floor(Math.round(Math.sqrt(pixelBudget * ratio)) / 64) * 64);
    const h = Math.max(64, Math.floor(Math.round(Math.sqrt(pixelBudget / ratio)) / 64) * 64);
    return { width: w, height: h };
}

const _CN_FAMILY_GROUP_PATTERNS = [
    ["flux", /(?:^|[_\-\s/\\.])(flux|chroma)(?:$|[_\-\s/\\.\d])/i],
    ["z_image", /(?:z[_\-\s]?image|zimage)/i],
    ["qwen", /(?:^|[_\-\s/\\.])qwen(?:$|[_\-\s/\\.\d])/i],
    ["sd35", /(?:sd[_\-\s]?3\.?5|sd35|sd3(?:$|[_\-\s/\\.]))/i],
    ["sd15", /(?:sd[_\-\s]?1\.?5|sd15|control_v11|v11p_sd15)/i],
    ["sdxl", /(?:sd[_\-\s]?xl|sdxl|promax|pony|pdxl|illustrious|noobai|noob[_\-\s]?xl|xl[_\-\s])/i],
    ["anima", /(?:^|[_\-\s/\\.])anima(?:$|[_\-\s/\\.\d])/i],
    ["hunyuan", /(?:hunyuan|hy[_\-\s]?dit)/i],
    ["lumina", /lumina/i],
    ["sana", /(?:^|[_\-\s/\\.])sana(?:$|[_\-\s/\\.\d])/i],
    ["krea", /(?:^|[_\-\s/\\.])krea(?:$|[_\-\s/\\.\d])/i],
    ["wan", /(?:^|[_\-\s/\\.])wan(?:$|[_\-\s/\\.\d])/i],
    ["ltx", /(?:^|[_\-\s/\\.])ltx(?:$|[_\-\s/\\.\d])/i]
];
const _GENERIC_CN_BASENAMES = new Set(["diffusion_pytorch_model.safetensors", "diffusion_pytorch_model", "model.safetensors", "model"]);

function _getCnFamilyGroup(familyKey) {
    const fam = String(familyKey || "").trim().toLowerCase();
    if (!fam || ["auto", "unfiltered", "all", "none", "unknown"].includes(fam)) return "";
    if (["sdxl", "pony", "illustrious", "noob", "pdxl"].some(k => fam.includes(k))) return "sdxl";
    if (fam === "sd15" || fam === "sd1.5" || fam === "sd_15" || fam.startsWith("sd15")) return "sd15";
    if (fam.includes("sd35") || fam.includes("sd3.5") || fam.startsWith("sd3")) return "sd35";
    if (fam.includes("flux") || fam.includes("chroma")) return "flux";
    if (fam.includes("z_image") || fam.includes("zimage")) return "z_image";
    if (fam.includes("qwen")) return "qwen";
    for (const k of ["anima", "hunyuan", "lumina", "sana", "krea"]) if (fam.includes(k)) return k;
    for (const p of ["wan", "ltx"]) if (fam.startsWith(p)) return p;
    return fam;
}

function _detectCnFamilyGroups(cnName) {
    const low = String(cnName || "").replace(/\\/g, "/").toLowerCase();
    if (!low) return [];
    return _CN_FAMILY_GROUP_PATTERNS.filter(([, rx]) => rx.test(low)).map(([g]) => g);
}

export function isControlNetCompatibleWithScan(cnName, scanData) {
    const clean = String(cnName || "").trim();
    if (!clean) return false;
    const fam = String(scanData?.family_key || "").trim().toLowerCase();
    if (!fam || fam === "unfiltered" || fam === "all") return true;
    if (scanData?.supported === false) return false;
    if (Array.isArray(scanData?.compatible_controlnets)) {
        const cleanLow = clean.replace(/\\/g, "/").toLowerCase();
        return scanData.compatible_controlnets.some(fn => String(fn || "").replace(/\\/g, "/").toLowerCase() === cleanLow);
    }
    const targetGroup = _getCnFamilyGroup(fam);
    const cnGroups = _detectCnFamilyGroups(clean);
    if (cnGroups.length > 0 && targetGroup) return cnGroups.includes(targetGroup);
    return true;
}

export function resolveAutoControlNetFromScan(scanData) {
    if (!scanData || typeof scanData !== "object") return "";
    const fam = String(scanData.family_key || "").trim().toLowerCase();
    if (fam === "unfiltered" || fam === "all" || scanData.supported === false) return "";
    if (typeof scanData.recommended_controlnet === "string") {
        return scanData.recommended_controlnet.trim();
    }
    if (Array.isArray(scanData.matched_union_controlnets) && scanData.matched_union_controlnets.length > 0) {
        return String(scanData.matched_union_controlnets[0] || "").trim();
    }
    return "";
}

export function buildRankedControlNetOptions(scanData) {
    const installed = Array.isArray(scanData?.installed_controlnets) ? scanData.installed_controlnets : [];
    const unionCompatible = Boolean(scanData?.union_compatible);
    const familyKey = String(scanData?.family_key || "").toLowerCase();
    const targetGroup = _getCnFamilyGroup(familyKey);
    const backendUnions = Array.isArray(scanData?.matched_union_controlnets)
        ? new Set(scanData.matched_union_controlnets.map(s => String(s || "").replace(/\\/g, "/").toLowerCase()))
        : null;
    const unionHints = (scanData?.union_filenames || [])
        .map(s => String(s || "").toLowerCase())
        .filter(h => h && !_GENERIC_CN_BASENAMES.has(h));

    const isUnionMatch = (fn) => {
        if (!unionCompatible) return false;
        const low = String(fn || "").replace(/\\/g, "/").toLowerCase();
        if (backendUnions) return backendUnions.has(low);
        const cnGroups = _detectCnFamilyGroups(low);
        if (unionHints.some(h => low.endsWith(h) || low.includes(h.replace(".safetensors", "")))) {
            return !cnGroups.length || !targetGroup || cnGroups.includes(targetGroup);
        }
        if (low.includes("union") || low.includes("promax")) {
            if (targetGroup && cnGroups.length > 0) return cnGroups.includes(targetGroup);
            return targetGroup === "sdxl" && cnGroups.length === 0;
        }
        return false;
    };

    const unionItems = [];
    const compatOther = [];
    const incompatOther = [];
    for (const fn of installed) {
        if (isUnionMatch(fn)) unionItems.push({ value: fn, label: `[UNION] ${fn}`, isUnion: true, compatible: true });
        else if (isControlNetCompatibleWithScan(fn, scanData)) compatOther.push({ value: fn, label: fn, isUnion: false, compatible: true });
        else incompatOther.push({ value: fn, label: `${fn} (other arch)`, isUnion: false, compatible: false });
    }
    return [...unionItems, ...compatOther, ...incompatOther];
}

export function formatStatusBannerState(node) {
    const isBypassed = typeof node.isBypassed === "function"
        ? node.isBypassed()
        : (Boolean(node.widgets?.find(w => w.name === "bypass")?.value) || isNodeHardBypassed(node));

    if (isBypassed) {
        return {
            text: "BYPASSED",
            color: "#F59E0B",
            borderColor: "rgba(245, 158, 11, 0.55)",
            boxShadow: "0 0 8px rgba(245, 158, 11, 0.25)",
            title: "BYPASSED"
        };
    }

    const bank = node.getActiveBank();
    const refSlotActive = hasActiveImageRefSlot(bank);
    const hasImgRef = isImageRefLinked(node) && refSlotActive;
    const hasMaskRef = isMaskRefLinked(node) && refSlotActive;
    const refTags = [];
    if (hasImgRef) refTags.push("IMG");
    if (hasMaskRef) refTags.push("MSK");
    const refSuffix = refTags.length > 0 ? ` · ${refTags.join("+")}` : "";
    const refTitleParts = [];
    if (hasImgRef) refTitleParts.push("image_ref active");
    if (hasMaskRef) refTitleParts.push("mask_ref active");
    const refTitleNote = refTitleParts.length > 0 ? ` (${refTitleParts.join(", ")})` : "";

    const activeSlots = (bank.controlnet_slots || []).filter(
        s => s && s.enabled && !s.muted && Boolean(s.controlnet_name)
    );

    if (activeSlots.length > 0) {
        const usesUnion = activeSlots.some(s => {
            const low = String(s.controlnet_name || "").toLowerCase();
            return low.includes("union") || low.includes("promax");
        });
        const dispatchLabel = usesUnion ? "UNION" : "DISCRETE";
        const stackedMods = countEnabledModalitiesAcrossBoxes(bank.boxes);
        const modTag = stackedMods > 1 ? ` · ${stackedMods} ${refTags.length > 0 ? "MOD" : "MODALITIES"}` : "";
        const layerWord = activeSlots.length === 1 ? "LAYER" : "LAYERS";
        const text = `${dispatchLabel} · ${activeSlots.length} ${layerWord}${modTag}${refSuffix}`;
        return {
            text,
            color: AW_EMERALD,
            borderColor: "rgba(0, 255, 102, 0.55)",
            boxShadow: "0 0 8px rgba(0, 255, 102, 0.28)",
            title: `${text}${refTitleNote}`
        };
    }
    const text = `STAGE READY · 0 LAYERS${refSuffix}`;
    return {
        text,
        color: AW_BLUE,
        borderColor: "rgba(0, 229, 255, 0.55)",
        boxShadow: "0 0 8px rgba(0, 229, 255, 0.26)",
        title: `${text}${refTitleNote}`
    };
}

let _stylesInjected = false;
export function injectPuppeteerStyles() {
    if (_stylesInjected) return;
    _stylesInjected = true;
    const style = document.createElement("style");
    style.id = "ssg-puppeteer-studio-styles";
    style.textContent = `
        .ssg-pup-node-grid {
            display: grid !important;
            grid-template-columns: repeat(3, 1fr) !important;
            gap: 8px !important;
            padding: 10px 10px 14px 10px !important;
            background: transparent !important;
            height: 385px !important;
            min-height: 385px !important;
            max-height: 385px !important;
            box-sizing: border-box !important;
            width: 100% !important;
        }
        .ssg-pup-node-tile {
            width: 100% !important;
            aspect-ratio: 1 / 1 !important;
            background: #0A0D13 !important;
            border: 1px solid #242E3D !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            position: relative !important;
            color: #64748B !important;
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            overflow: hidden !important;
            border-radius: 4px !important;
            cursor: pointer !important;
            transition: border-color 0.14s ease !important;
        }
        .ssg-pup-node-tile:hover {
            border-color: ${AW_BLUE} !important;
        }
        .ssg-pup-node-tile.global {
            grid-column: span 3 !important;
            aspect-ratio: unset !important;
            height: 115px !important;
        }
        .ssg-pup-node-tile.has-pose {
            background-color: #0D121B !important;
            background-image:
                linear-gradient(45deg, #141C29 25%, transparent 25%),
                linear-gradient(-45deg, #141C29 25%, transparent 25%),
                linear-gradient(45deg, transparent 75%, #141C29 75%),
                linear-gradient(-45deg, transparent 75%, #141C29 75%) !important;
            background-size: 12px 12px !important;
            background-position: 0 0, 0 6px, 6px -6px, -6px 0 !important;
        }
        .ssg-pup-node-tile.armed {
            border-color: ${AW_BLUE} !important;
            color: ${AW_BLUE} !important;
        }
        .ssg-pup-node-tile.armed.slot-non-zero {
            border-color: ${AW_EMERALD} !important;
            color: ${AW_EMERALD} !important;
        }
        .ssg-pup-node-tile img {
            width: 100% !important;
            height: 100% !important;
            display: block !important;
            object-fit: contain !important;
            opacity: 0.92 !important;
        }
        .ssg-pup-node-tile .badge {
            position: absolute !important;
            bottom: 2px !important;
            right: 2px !important;
            background: rgba(10, 13, 19, 0.85) !important;
            padding: 1px 4px !important;
            border-radius: 2px !important;
            font-size: 9px !important;
        }
        .ssg-pup-node-tile .pose-label {
            position: absolute !important;
            bottom: 2px !important;
            left: 2px !important;
            max-width: calc(100% - 26px) !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
            background: rgba(10, 13, 19, 0.82) !important;
            color: #CBD5E1 !important;
            padding: 1px 4px !important;
            border-radius: 2px !important;
            font-size: 8px !important;
            font-weight: 600 !important;
        }
        .ssg-pup-rail-card { background:#101419; border:1px solid #1E293B; border-radius:5px; padding:8px; display:flex; flex-direction:column; gap:6px; box-sizing:border-box; }
        .ssg-pup-rail-header { display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid #1E293B; padding-bottom:5px; font-family:monospace; font-size:10px; font-weight:800; color:${AW_BLUE}; letter-spacing:0.05em; text-transform:uppercase; }
        .ssg-pup-slot-card { background:#0B0F15; border:1px solid #1E293B; border-radius:4px; padding:7px; display:flex; flex-direction:column; gap:5px; font-family:monospace; font-size:10px; }
        .ssg-pup-slot-card.muted { opacity:0.55; border-style:dashed; }
        .ssg-pup-row { display:flex; align-items:center; justify-content:space-between; gap:6px; min-width:0; }
        .ssg-pup-select, .ssg-pup-input { background:#111827; border:1px solid #2A3444; color:#F1F5F9; font-family:monospace; font-size:10px; padding:3px 5px; border-radius:3px; outline:none; min-width:0; box-sizing:border-box; }
        .ssg-pup-select:focus, .ssg-pup-input:focus { border-color:${AW_BLUE}; }
        .ssg-pup-thumb-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(92px, 1fr)); gap:8px; padding:4px 2px; }
        .ssg-pup-thumb-card { background:#101419; border:1px solid #1E293B; border-radius:4px; padding:4px; cursor:pointer; display:flex; flex-direction:column; gap:4px; transition:border-color 0.14s ease, box-shadow 0.14s ease; user-select:none; }
        .ssg-pup-thumb-card:hover { border-color:${AW_BLUE}; }
        .ssg-pup-thumb-card.active { border-color:${AW_EMERALD}; box-shadow:0 0 8px rgba(0,255,102,0.35); }
        .ssg-pup-thumb-img-wrap { width:100%; aspect-ratio:1/1; background:#0D1117; border-radius:3px; overflow:hidden; position:relative; display:flex; align-items:center; justify-content:center; }
        .ssg-pup-thumb-img-wrap img { width:100%; height:100%; object-fit:contain; display:block; }
        .ssg-pup-thumb-src { position:absolute; top:2px; right:2px; font-size:8px; font-family:monospace; font-weight:700; padding:1px 4px; border-radius:2px; background:rgba(7,9,12,0.85); }
        .ssg-pup-thumb-mod { position:absolute; top:2px; left:2px; font-size:8px; font-family:monospace; font-weight:700; padding:1px 4px; border-radius:2px; background:rgba(7,9,12,0.88); color:#00E1FF; border:1px solid rgba(0,225,255,0.35); }
        .ssg-pup-thumb-sibs { position:absolute; bottom:2px; right:2px; font-size:8px; font-family:monospace; font-weight:800; padding:1px 4px; border-radius:2px; background:rgba(0,225,255,0.18); color:#00E1FF; border:1px solid rgba(0,225,255,0.5); }
        .ssg-pup-thumb-solid { position:absolute; bottom:2px; left:2px; font-size:8px; font-family:monospace; font-weight:800; padding:1px 4px; border-radius:2px; background:rgba(245,158,11,0.22); color:#FBBF24; border:1px solid rgba(245,158,11,0.75); line-height:1.2; letter-spacing:0.03em; z-index:4; }
        .ssg-pup-thumb-label { font-family:monospace; font-size:9px; color:#CBD5E1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-align:center; }
        .ssg-pup-btn { font-family:monospace; font-size:10px; font-weight:700; padding:3px 8px; border-radius:3px; cursor:pointer; border:1px solid #334155; background:#161B22; color:#E2E8F0; transition:all 0.12s ease; }
        .ssg-pup-btn:hover { border-color:${AW_BLUE}; color:${AW_BLUE}; }
        .ssg-pup-mod-bar { background:#0B1018; border:1px solid rgba(0,225,255,0.35); border-radius:4px; padding:5px 7px; display:flex; flex-wrap:wrap; align-items:center; gap:6px; flex-shrink:0; font-family:monospace; font-size:10px; }
        .ssg-pup-mod-pill { display:flex; align-items:center; gap:4px; background:#111827; border:1px solid #2A3444; border-radius:3px; padding:2px 6px; color:#CBD5E1; }
        .ssg-pup-mod-pill.active { border-color:#00E1FF; background:rgba(0,225,255,0.12); color:#F8FAFC; }
        .ssg-pup-mod-pill input[type="range"] { width:56px; height:12px; accent-color:#00E1FF; cursor:pointer; }
        .ssg-pup-import-panel { background:#0B1018; border:1px solid #1E293B; border-radius:4px; padding:6px 8px; display:flex; flex-direction:column; gap:5px; flex-shrink:0; font-family:monospace; font-size:10px; }
        .ssg-pup-import-row { display:flex; flex-wrap:wrap; align-items:center; gap:6px; }
        .ssg-pup-dropzone { flex:1; min-width:190px; border:1px dashed #334155; border-radius:4px; padding:4px 8px; background:#0F1520; color:#94A3B8; cursor:pointer; text-align:center; font-size:10px; font-weight:700; transition:border-color 0.14s ease, background 0.14s ease, color 0.14s ease; user-select:none; }
        .ssg-pup-dropzone:hover, .ssg-pup-dropzone.drag-over { border-color:${AW_BLUE}; background:rgba(0,225,255,0.12); color:${AW_BLUE}; }
        .ssg-pup-import-help { font-size:9px; color:#94A3B8; line-height:1.4; display:flex; flex-direction:column; gap:3px; }
        .ssg-pup-path-row { display:flex; align-items:center; gap:5px; flex-wrap:wrap; }
        .ssg-pup-path-code { background:#090D13; border:1px solid #1E293B; border-radius:3px; padding:1px 5px; color:#E2E8F0; font-size:9px; word-break:break-all; user-select:text; }
    `;
    document.head.appendChild(style);
}
