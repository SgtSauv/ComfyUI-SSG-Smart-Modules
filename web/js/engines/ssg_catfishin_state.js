// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_catfishin_state.js
// Status: Catfishin' Bank Payload Normalization (A-E), Persistent Module Defaults, Deterministic Widget Ordering & Cold-Start Sanitization
// ==========================================================================

import { CHASSIS_WIDTH_STANDARD } from "../ssg_module_ui.js";

export const CATFISHIN_FACTORY_DEFAULTS = {
    yolo_model: "AUTO",
    max_faces: 4,
    face_order: "largest_first",
    guide_size: 1024,
    bbox_crop_factor: 2.8,
    bbox_dilation: 8,
    feather: 24,
    denoise: 0.22,
    detailers: {
        eyes: { model: "Anzhc Eyes -seg-hd.pt", denoise: 0.42, crop_factor: 1.9, feather: 5, min_drop_size: 12, eye_mode: "both" },
        hands: { model: "hand_yolov9c.pt", denoise: 0.35, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
        feet: { model: "AUTO", denoise: 0.32, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
        hair: { model: "Anzhc HeadHair seg y8m.pt", denoise: 0.28, crop_factor: 1.8, feather: 16, min_drop_size: 32 },
        clothing: { model: "deepfashion2_yolov8s-seg.pt", denoise: 0.28, crop_factor: 1.5, feather: 16, min_drop_size: 32 },
        anatomy: { model: "Anzhc Breasts Seg v1 1024m.pt", denoise: 0.30, crop_factor: 2.0, feather: 16, min_drop_size: 24 }
    }
};

export const CATFISHIN_BEST_PACK_WINNERS = [
    "Anzhc Face seg 640 v3 y11n.pt",
    "Anzhc Face seg 768MS v2 y8n.pt",
    "face_yolov9c.pt",
    "Anzhc Eyes -seg-hd.pt",
    "hand_yolov9c.pt",
    "foot_anime_yolo11m_v3.pt",
    "foot_yolov8x_v2.pt",
    "Anzhc HeadHair seg y8m.pt",
    "deepfashion2_yolov8s-seg.pt",
    "Anzhc Breasts Seg v1 1024m.pt"
];

export const CATFISHIN_FALLBACK_CHAINS = {
    face_anime: [
        "Anzhc Face seg 640 v3 y11n.pt",
        "Anzhc Face seg 768MS v2 y8n.pt",
        "face_yolov9c.pt",
        "face_yolov8m.pt",
        "face_yolov8n_v2.pt"
    ],
    face_realism: [
        "face_yolov9c.pt",
        "Anzhc Face seg 768MS v2 y8n.pt",
        "face_yolov8m.pt",
        "Anzhc Face seg 640 v3 y11n.pt",
        "face_yolov8n_v2.pt"
    ],
    eyes: [
        "Anzhc Eyes -seg-hd.pt",
        "anzhc-eyes-seg.pt",
        "eye_yolov8s.pt",
        "Eyes.pt"
    ],
    hands: [
        "hand_yolov9c.pt",
        "hand_yolov8s.pt",
        "hand_yolov8n.pt"
    ],
    feet_anime: [
        "foot_anime_yolo11m_v3.pt",
        "foot_anime_yolo11m_v2.pt",
        "foot_yolov8x_v2.pt",
        "foot_yolov8x.pt"
    ],
    feet_realism: [
        "foot_yolov8x_v2.pt",
        "foot_yolov8x.pt",
        "foot_anime_yolo11m_v3.pt",
        "foot_anime_yolo11m_v2.pt"
    ],
    hair: ["Anzhc HeadHair seg y8m.pt"],
    clothing: ["deepfashion2_yolov8s-seg.pt"],
    anatomy: [
        "Anzhc Breasts Seg v1 1024m.pt",
        "Anzhc Breasts Seg v1 1024s.pt",
        "Anzhc Breasts Seg v1 1024n.pt",
        "skin_yolov8m-seg_400.pt"
    ]
};

export const CATFISHIN_LEGACY_FACTORY_MODELS = {
    face: new Set(["face_yolov8m.pt", "face_yolov8n_v2.pt"]),
    eyes: new Set([]),
    hands: new Set(["hand_yolov8s.pt"]),
    feet: new Set(["foot_yolov8x_v2.pt"]),
    hair: new Set([]),
    clothing: new Set([]),
    anatomy: new Set([])
};

const ANIME_ARCH_TOKENS = [
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie",
    "noob",
    "animagine",
    "pony",
    "nai",
    "anime"
];

const REALISM_ARCH_TOKENS = [
    "krea2",
    "flux",
    "sdxl_base",
    "sd35",
    "qwen",
    "z_image",
    "hunyuan",
    "wan",
    "chroma"
];

export function isAnimeModelFamily(archKey = "", modelName = "") {
    const ak = String(archKey || "").trim().toLowerCase();
    const mn = String(modelName || "").trim().toLowerCase();
    if (ANIME_ARCH_TOKENS.some(tok => ak.includes(tok))) return true;
    if (REALISM_ARCH_TOKENS.some(tok => ak.includes(tok))) {
        if (ak === "sdxl_base" && mn && /(illustrious|noob|animagine|pony|anime|rouwei|hassaku)/i.test(mn)) {
            return true;
        }
        return false;
    }
    if (mn && /(illustrious|noob|animagine|pony|anime|nai|rouwei|hassaku)/i.test(mn)) return true;
    return false;
}

export function resolveBestInstalledFromChain(chain, installedFiles = null) {
    if (!Array.isArray(chain) || chain.length === 0) return "";
    if (!installedFiles) return chain[0];
    const lowerMap = new Map();
    for (const f of installedFiles) {
        if (typeof f === "string" && f.trim()) {
            lowerMap.set(f.trim().toLowerCase(), f.trim());
        }
    }
    for (const cand of chain) {
        const hit = lowerMap.get(String(cand).toLowerCase());
        if (hit) return hit;
    }
    return chain[0];
}

export function resolveCatfishinDetectorForArch(passKey, selectedModel, archKey = "", modelName = "", installedFiles = null) {
    const key = String(passKey || "").toLowerCase();
    const req = String(selectedModel || "").trim();
    const isAnime = isAnimeModelFamily(archKey, modelName);
    const familyTag = isAnime ? "ANIME" : "REALISM";
    const chain = (key === "face" || key === "feet")
        ? (CATFISHIN_FALLBACK_CHAINS[`${key}_${isAnime ? "anime" : "realism"}`] || [])
        : (CATFISHIN_FALLBACK_CHAINS[key] || []);

    const lowerInstalled = new Set();
    if (installedFiles) {
        for (const f of installedFiles) {
            if (typeof f === "string" && f.trim()) lowerInstalled.add(f.trim().toLowerCase());
        }
    }
    const isInstalled = (name) => Boolean(name && lowerInstalled.has(String(name).toLowerCase()));

    if (req.toLowerCase() === "none") {
        return { resolvedModel: "None", isAuto: false, familyTag, chain, isInstalled: false, fallbackModel: null };
    }

    const isAuto = !req || req.toUpperCase() === "AUTO";
    if (isAuto) {
        const best = resolveBestInstalledFromChain(chain, installedFiles);
        return {
            resolvedModel: best || (chain[0] || ""),
            isAuto: true,
            familyTag,
            chain,
            isInstalled: installedFiles ? isInstalled(best) : false,
            fallbackModel: null
        };
    }

    const reqInstalled = installedFiles ? isInstalled(req) : false;
    const fallback = (!reqInstalled && installedFiles)
        ? chain.find(c => isInstalled(c)) || null
        : null;
    return {
        resolvedModel: req,
        isAuto: false,
        familyTag,
        chain,
        isInstalled: reqInstalled,
        fallbackModel: fallback
    };
}

export function isLegacyUntouchedModel(passKey, modelValue, explicitFlag = false) {
    if (explicitFlag === true) return false;
    const val = String(modelValue || "").trim();
    if (!val) return true;
    const legacySet = CATFISHIN_LEGACY_FACTORY_MODELS[passKey];
    return Boolean(legacySet && legacySet.has(val));
}

export function setCatfishinWidgetValue(node, widgetName, val, invokeCallback = false) {
    const w = node?.widgets?.find(x => x && x.name === widgetName);
    if (!w) return false;
    if (widgetName === "yolo_model" && typeof val === "string" && val.trim()) {
        w.options = w.options || {};
        if (Array.isArray(w.options.values) && !w.options.values.includes(val)) {
            if (val === "AUTO") w.options.values.unshift("AUTO");
            else w.options.values.push(val);
        }
    }
    if (typeof w.setValue === "function") {
        try {
            w.setValue(val, { node });
        } catch (_) {
            w.value = val;
        }
    } else {
        w.value = val;
    }
    if (invokeCallback && typeof w.callback === "function") {
        w.callback(val);
    }
    return true;
}

export function commitCatfishinStateToNode(node, state) {
    if (!node || !state || typeof state !== "object") return "";
    const serialized = JSON.stringify(state);
    setCatfishinWidgetValue(node, "salon_config", serialized, false);
    node.properties = node.properties || {};
    node.properties.salon_config = serialized;
    return serialized;
}

export const CATFISHIN_VISIBLE_WIDGET_ORDER = [
    "steps",
    "cfg",
    "sampler_name",
    "scheduler",
    "denoise"
];

export const CATFISHIN_HIDDEN_PARAM_WIDGETS = [
    "yolo_model",
    "max_faces",
    "face_order",
    "guide_size",
    "bbox_crop_factor",
    "bbox_dilation",
    "feather",
    "seed",
    "control_after_generate"
];

export const CATFISHIN_TAIL_WIDGET_ORDER = [
    "compiled_positive",
    "compiled_negative",
    "salon_config",
    "bypass"
];

export const CATFISHIN_ALL_HIDDEN_WIDGETS = [
    ...CATFISHIN_HIDDEN_PARAM_WIDGETS.filter(name => name !== "seed" && name !== "control_after_generate"),
    ...CATFISHIN_TAIL_WIDGET_ORDER
];

export const CATFISHIN_NODE_FACE_TOGGLES = [
    { key: "face", label: "Face", ssgId: "ssg_catfishin_toggle_face", pill: false },
    { key: "eyes", label: "Eyes", pillLabel: "EYES", ssgId: "ssg_catfishin_toggle_eyes", pill: true },
    { key: "hands", label: "Hands", pillLabel: "HANDS", ssgId: "ssg_catfishin_toggle_hands", pill: true },
    { key: "feet", label: "Feet", pillLabel: "FEET", ssgId: "ssg_catfishin_toggle_feet", pill: true },
    { key: "hair", label: "Hair", pillLabel: "HAIR", ssgId: "ssg_catfishin_toggle_hair", pill: true },
    { key: "clothing", label: "Clothing", pillLabel: "CLOTH", ssgId: "ssg_catfishin_toggle_clothing", pill: true },
    { key: "anatomy", label: "Anatomy", pillLabel: "ANAT", ssgId: "ssg_catfishin_toggle_anatomy", pill: true }
];

export function getCatfishinPassEnabled(state, passKey) {
    if (!state || typeof state !== "object") return passKey === "face" || passKey === "eyes";
    const ext = state.extremity_repair || {};
    if (passKey === "face") {
        if (typeof state.face_enabled === "boolean") return state.face_enabled;
        if (typeof ext.face_enabled === "boolean") return ext.face_enabled;
        if (typeof ext.face?.enabled === "boolean") return ext.face.enabled;
        return true;
    }
    if (passKey === "eyes") {
        const cfg = ext.eyes;
        if (!cfg) return true;
        return Boolean(cfg.enabled) && String(cfg.eye_mode || "both").toLowerCase() !== "off";
    }
    return Boolean(ext[passKey]?.enabled);
}

export function setCatfishinPassEnabled(state, passKey, enabled) {
    if (!state || typeof state !== "object") return;
    const nextVal = Boolean(enabled);
    state.extremity_repair = state.extremity_repair || {};
    if (passKey === "face") {
        state.face_enabled = nextVal;
        state.extremity_repair.face_enabled = nextVal;
        return;
    }
    const cfg = state.extremity_repair[passKey] || {};
    cfg.enabled = nextVal;
    if (passKey === "eyes" && nextVal && String(cfg.eye_mode || "both").toLowerCase() === "off") {
        cfg.eye_mode = "both";
    }
    state.extremity_repair[passKey] = cfg;
}

export function resolveCatfishinMicroExpMode(state, isSymbiosisActive = false) {
    const raw = String(state?.micro_exp_mode || "").trim().toLowerCase();
    if (raw === "manual") return "manual";
    if (raw === "auto") return "auto";
    return isSymbiosisActive ? "auto" : "manual";
}

export function getEmptyBankPayload(slotKey) {
    return {
        name: `Catfishin' ${slotKey}`,
        chip_state: null,
        optics_eye_map: {},
        micro_exp_mode: null,
        salon_state: {
            eyeliner: { style: null, color: null, finish: null },
            eyeshadow: { style: null, color: null, finish: null },
            blush: { style: null, color: null, finish: null },
            lipstick: { style: null, color: null, finish: null },
            complexion: null,
            accents: [],
            piercings: [],
            visages: []
        },
        custom_positive: "",
        custom_negative: ""
    };
}

export function getNormalizedState(node) {
    const rawCfgWidget = node.widgets?.find(w => w.name === "salon_config");
    let state = {
        active_pane: "overview",
        active_slot: "A",
        arch_override: "AUTO",
        micro_exp_mode: null,
        chip_state: null,
        optics_eye_map: {},
        salon_state: {
            eyeliner: { style: null, color: null, finish: null },
            eyeshadow: { style: null, color: null, finish: null },
            blush: { style: null, color: null, finish: null },
            lipstick: { style: null, color: null, finish: null },
            complexion: null,
            accents: [],
            piercings: [],
            visages: []
        },
        custom_positive: "",
        custom_negative: "",
        injected_expression: "",
        face_enabled: true,
        face_model_explicit: false,
        face_auto_arch_route: true,
        extremity_repair: {
            face_enabled: true,
            eyes: { enabled: true, eye_mode: "both", model: "Anzhc Eyes -seg-hd.pt", model_explicit: false, denoise: 0.30, crop_factor: 2.5, feather: 5, min_drop_size: 12 },
            hands: { enabled: false, model: "hand_yolov9c.pt", model_explicit: false, denoise: 0.35, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
            feet: { enabled: false, model: "AUTO", model_explicit: false, auto_arch_route: true, denoise: 0.32, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
            hair: { enabled: false, model: "Anzhc HeadHair seg y8m.pt", model_explicit: false, denoise: 0.28, crop_factor: 1.8, feather: 16, min_drop_size: 32 },
            clothing: { enabled: false, model: "deepfashion2_yolov8s-seg.pt", model_explicit: false, denoise: 0.28, crop_factor: 1.5, feather: 16, min_drop_size: 32 },
            anatomy: { enabled: false, model: "Anzhc Breasts Seg v1 1024m.pt", model_explicit: false, denoise: 0.30, crop_factor: 2.0, feather: 16, min_drop_size: 24 }
        },
        slots: {
            A: getEmptyBankPayload("A"),
            B: getEmptyBankPayload("B"),
            C: getEmptyBankPayload("C"),
            D: getEmptyBankPayload("D"),
            E: getEmptyBankPayload("E")
        }
    };
    const defaultExtremity = state.extremity_repair;
    const rawJsonStr = (rawCfgWidget && typeof rawCfgWidget.value === "string" && rawCfgWidget.value.trim().startsWith("{"))
        ? rawCfgWidget.value
        : (typeof node.properties?.salon_config === "string" && node.properties.salon_config.trim().startsWith("{")
            ? node.properties.salon_config
            : "");

    if (rawJsonStr) {
        try {
            const parsed = JSON.parse(rawJsonStr);
            if (typeof parsed === "object" && parsed !== null) {
                state = Object.assign(state, parsed);
                if (rawCfgWidget && rawCfgWidget.value !== rawJsonStr) {
                    rawCfgWidget.value = rawJsonStr;
                }
            }
        } catch (e) {
            console.warn("[SSG Catfishin'] Failed parsing salon_config JSON:", e);
        }
    }
    state.extremity_repair = state.extremity_repair || {};
    for (const [k, defObj] of Object.entries(defaultExtremity)) {
        if (k === "face_enabled") continue;
        state.extremity_repair[k] = Object.assign({}, defObj, state.extremity_repair[k] || {});
    }
    let resolvedFaceEnabled = true;
    if (typeof state.face_enabled === "boolean") {
        resolvedFaceEnabled = state.face_enabled;
    } else if (typeof state.extremity_repair.face_enabled === "boolean") {
        resolvedFaceEnabled = state.extremity_repair.face_enabled;
    } else if (typeof state.extremity_repair.face?.enabled === "boolean") {
        resolvedFaceEnabled = state.extremity_repair.face.enabled;
    }
    state.face_enabled = resolvedFaceEnabled;
    state.extremity_repair.face_enabled = resolvedFaceEnabled;
    if (!state.slots || typeof state.slots !== "object") {
        state.slots = {
            A: getEmptyBankPayload("A"),
            B: getEmptyBankPayload("B"),
            C: getEmptyBankPayload("C"),
            D: getEmptyBankPayload("D"),
            E: getEmptyBankPayload("E")
        };
    } else {
        ["A", "B", "C", "D", "E"].forEach(k => {
            if (!state.slots[k]) state.slots[k] = getEmptyBankPayload(k);
        });
    }
    state.active_slot = state.active_slot || "A";
    state.optics_eye_map = state.optics_eye_map || {};
    if (!state.salon_state.piercings) state.salon_state.piercings = [];
    return state;
}

export function captureCurrentToActiveSlot(node, state) {
    const activeKey = state.active_slot || "A";
    state.slots[activeKey] = {
        name: `Catfishin' ${activeKey}`,
        chip_state: node.chipEngine ? node.chipEngine.serializeState() : null,
        optics_eye_map: state.optics_eye_map || {},
        micro_exp_mode: state.micro_exp_mode ?? null,
        salon_state: state.salon_state || {
            eyeliner: { style: null, color: null, finish: null },
            eyeshadow: { style: null, color: null, finish: null },
            blush: { style: null, color: null, finish: null },
            lipstick: { style: null, color: null, finish: null },
            complexion: null,
            accents: [],
            piercings: [],
            visages: []
        },
        custom_positive: state.custom_positive || "",
        custom_negative: state.custom_negative || ""
    };
}

export function applySlotToState(node, state, slotKey) {
    const slot = state.slots?.[slotKey];
    state.active_slot = slotKey;
    if (slot) {
        state.custom_positive = slot.custom_positive || "";
        state.custom_negative = slot.custom_negative || "";
        state.optics_eye_map = slot.optics_eye_map || {};
        state.micro_exp_mode = slot.micro_exp_mode ?? null;
        state.salon_state = slot.salon_state || {
            eyeliner: { style: null, color: null, finish: null },
            eyeshadow: { style: null, color: null, finish: null },
            blush: { style: null, color: null, finish: null },
            lipstick: { style: null, color: null, finish: null },
            complexion: null,
            accents: [],
            piercings: [],
            visages: []
        };
        if (!state.salon_state.piercings) state.salon_state.piercings = [];
        if (node.chipEngine && slot.chip_state) {
            node.chipEngine.loadState(slot.chip_state);
        } else if (node.chipEngine) {
            node.chipEngine.loadState({});
        }
    }
}

export function buildCatfishinDefaultsPayload(node, stateOverride = null) {
    const state = stateOverride || getNormalizedState(node);
    const getW = (name, fallback) => {
        const w = node.widgets?.find(x => x.name === name);
        return w && w.value !== undefined ? w.value : fallback;
    };
    const detailers = {};
    for (const [k, defObj] of Object.entries(CATFISHIN_FACTORY_DEFAULTS.detailers)) {
        const cur = state?.extremity_repair?.[k] || {};
        const modelStr = String(cur.model || defObj.model);
        const entry = {
            model: modelStr,
            model_explicit: Boolean(cur.model_explicit),
            auto_arch_route: Boolean(cur.auto_arch_route) || (modelStr.toUpperCase() === "AUTO"),
            denoise: Number(cur.denoise !== undefined ? cur.denoise : defObj.denoise),
            crop_factor: Number(cur.crop_factor !== undefined ? cur.crop_factor : defObj.crop_factor),
            feather: Math.round(Number(cur.feather !== undefined ? cur.feather : defObj.feather)),
            min_drop_size: Math.round(Number(cur.min_drop_size !== undefined ? cur.min_drop_size : defObj.min_drop_size))
        };
        if (k === "eyes") {
            entry.eye_mode = String(cur.eye_mode || defObj.eye_mode || "both");
        }
        detailers[k] = entry;
    }
    const yoloModelVal = String(getW("yolo_model", CATFISHIN_FACTORY_DEFAULTS.yolo_model));
    return {
        yolo_model: yoloModelVal,
        face_model_explicit: Boolean(state?.face_model_explicit),
        face_auto_arch_route: Boolean(state?.face_auto_arch_route) || (yoloModelVal.toUpperCase() === "AUTO"),
        max_faces: Number(getW("max_faces", CATFISHIN_FACTORY_DEFAULTS.max_faces)),
        face_order: String(getW("face_order", CATFISHIN_FACTORY_DEFAULTS.face_order)),
        guide_size: Number(getW("guide_size", CATFISHIN_FACTORY_DEFAULTS.guide_size)),
        bbox_crop_factor: Number(getW("bbox_crop_factor", CATFISHIN_FACTORY_DEFAULTS.bbox_crop_factor)),
        bbox_dilation: Number(getW("bbox_dilation", CATFISHIN_FACTORY_DEFAULTS.bbox_dilation)),
        feather: Number(getW("feather", CATFISHIN_FACTORY_DEFAULTS.feather)),
        detailers
    };
}

export function applyCatfishinSavedDefaultsToState(node, state, defs, options = {}) {
    const respectExplicit = Boolean(options.respectExplicit);
    const installedFiles = Array.isArray(options.installedFiles) ? options.installedFiles : null;
    const hasDefs = Boolean(defs && typeof defs === "object" && Object.keys(defs).length > 0);
    let stateChanged = false;

    const setW = (name, val) => {
        if (val === undefined || val === null) return;
        setCatfishinWidgetValue(node, name, val, false);
    };

    // 1. Face detector selection (respect explicit/non-legacy workflow choices)
    const yoloW = node.widgets?.find(x => x && x.name === "yolo_model");
    const curFaceVal = String(yoloW?.value ?? "").trim();
    const faceExplicit = Boolean(state?.face_model_explicit);
    const faceIsLegacy = isLegacyUntouchedModel("face", curFaceVal, faceExplicit);
    const faceLocked = respectExplicit && (faceExplicit || (!faceIsLegacy && Boolean(curFaceVal)));

    if (!faceLocked) {
        const savedFace = hasDefs ? String(defs.yolo_model || "").trim() : "";
        const savedFaceExplicit = hasDefs && Boolean(defs.face_model_explicit);
        const savedFaceUsable = savedFace && (!isLegacyUntouchedModel("face", savedFace, savedFaceExplicit));
        if (savedFaceUsable) {
            setW("yolo_model", savedFace);
            state.face_model_explicit = savedFaceExplicit;
            state.face_auto_arch_route = (savedFace.toUpperCase() === "AUTO");
            stateChanged = true;
        } else if (!respectExplicit || faceIsLegacy) {
            setW("yolo_model", "AUTO");
            state.face_model_explicit = false;
            state.face_auto_arch_route = true;
            stateChanged = true;
        }
    }

    if (hasDefs && !respectExplicit) {
        if (defs.max_faces !== undefined) setW("max_faces", Number(defs.max_faces));
        if (defs.face_order) setW("face_order", defs.face_order);
        if (defs.guide_size !== undefined) setW("guide_size", Number(defs.guide_size));
        if (defs.bbox_crop_factor !== undefined) setW("bbox_crop_factor", Number(defs.bbox_crop_factor));
        if (defs.bbox_dilation !== undefined) setW("bbox_dilation", Number(defs.bbox_dilation));
        if (defs.feather !== undefined) setW("feather", Number(defs.feather));
    }

    // 2. Modular detailer passes (Eyes, Hands, Feet, Hair, Clothing, Anatomy)
    const detMap = (hasDefs && defs.detailers && typeof defs.detailers === "object") ? defs.detailers : {};
    for (const passKey of Object.keys(CATFISHIN_FACTORY_DEFAULTS.detailers)) {
        const targetPass = state?.extremity_repair?.[passKey];
        if (!targetPass) continue;

        const curModel = String(targetPass.model || "").trim();
        const curExplicit = Boolean(targetPass.model_explicit);
        const curIsLegacy = isLegacyUntouchedModel(passKey, curModel, curExplicit);
        const passModelLocked = respectExplicit && (curExplicit || (!curIsLegacy && Boolean(curModel)));

        const savedPass = (detMap[passKey] && typeof detMap[passKey] === "object") ? detMap[passKey] : {};
        const savedModel = String(savedPass.model || (hasDefs ? defs[`${passKey}.model`] : "") || "").trim();
        const savedExplicit = Boolean(savedPass.model_explicit);
        const savedUsable = Boolean(savedModel) && (!isLegacyUntouchedModel(passKey, savedModel, savedExplicit));

        if (!passModelLocked) {
            if (savedUsable) {
                if (targetPass.model !== savedModel) stateChanged = true;
                targetPass.model = savedModel;
                targetPass.model_explicit = savedExplicit;
                targetPass.auto_arch_route = (savedModel.toUpperCase() === "AUTO");
            } else if (!respectExplicit || curIsLegacy) {
                let nextModel;
                if (passKey === "feet") {
                    nextModel = "AUTO";
                } else {
                    const chain = CATFISHIN_FALLBACK_CHAINS[passKey] || [CATFISHIN_FACTORY_DEFAULTS.detailers[passKey].model];
                    nextModel = resolveBestInstalledFromChain(chain, installedFiles) || CATFISHIN_FACTORY_DEFAULTS.detailers[passKey].model;
                }
                if (targetPass.model !== nextModel) {
                    targetPass.model = nextModel;
                    stateChanged = true;
                }
                targetPass.auto_arch_route = (nextModel.toUpperCase() === "AUTO");
            }
        }

        if (!respectExplicit) {
            if (savedPass.denoise !== undefined && savedPass.denoise !== null && Number.isFinite(Number(savedPass.denoise))) {
                targetPass.denoise = Number(savedPass.denoise);
                stateChanged = true;
            }
            if (savedPass.crop_factor !== undefined && savedPass.crop_factor !== null && Number.isFinite(Number(savedPass.crop_factor))) {
                targetPass.crop_factor = Number(savedPass.crop_factor);
                stateChanged = true;
            }
            if (savedPass.feather !== undefined && savedPass.feather !== null && Number.isFinite(Number(savedPass.feather))) {
                targetPass.feather = Math.round(Number(savedPass.feather));
                stateChanged = true;
            }
            if (savedPass.min_drop_size !== undefined && savedPass.min_drop_size !== null && Number.isFinite(Number(savedPass.min_drop_size))) {
                targetPass.min_drop_size = Math.round(Number(savedPass.min_drop_size));
                stateChanged = true;
            }
            if (passKey === "eyes" && savedPass.eye_mode) {
                targetPass.eye_mode = String(savedPass.eye_mode);
                stateChanged = true;
            }
        }
    }
    return stateChanged;
}

export function saveCatfishinModuleDefaults(node, stateOverride = null, immediate = false) {
    if (!node || node._ssgHydratingDefaults) return;
    clearTimeout(node._saveCatDefTimer);
    const runSave = () => {
        const payload = buildCatfishinDefaultsPayload(node, stateOverride);
        fetch("/ssg/telemetry/module_defaults/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ module: "catfishin", defaults: payload })
        }).catch(() => {});
    };
    if (immediate) {
        runSave();
    } else {
        node._saveCatDefTimer = setTimeout(runSave, 150);
    }
}

export async function hydrateCatfishinModuleDefaults(node) {
    if (!node || node._ssgUserEditedDefaults) return;
    try {
        const [defsRes, yoloRes] = await Promise.allSettled([
            fetch("/ssg/telemetry/module_defaults?module=catfishin"),
            fetch("/ssg/catfishin/yolo_status")
        ]);

        let defs = {};
        if (defsRes.status === "fulfilled" && defsRes.value?.ok) {
            const data = await defsRes.value.json();
            defs = (data && typeof data === "object" && !Array.isArray(data))
                ? (data.defaults && typeof data.defaults === "object" && data.success !== undefined ? data.defaults : data)
                : {};
        }

        let installedFiles = null;
        if (yoloRes.status === "fulfilled" && yoloRes.value?.ok) {
            const yData = await yoloRes.value.json();
            if (Array.isArray(yData?.installed_files)) {
                installedFiles = yData.installed_files;
                node._ssgCachedInstalledYolos = installedFiles;
            }
        }

        if (node._ssgUserEditedDefaults) return;

        node._ssgHydratingDefaults = true;
        try {
            const state = getNormalizedState(node);
            const changed = applyCatfishinSavedDefaultsToState(node, state, defs, {
                respectExplicit: Boolean(node._ssgLoadedFromGraph),
                installedFiles
            });
            if (changed) {
                commitCatfishinStateToNode(node, state);
            }
            sanitizeCatfishinWidgetValues(node);
            if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
            if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        } finally {
            node._ssgHydratingDefaults = false;
        }
    } catch (_) {}
}

export async function clearCatfishinModuleDefaults(node, state) {
    try {
        await fetch("/ssg/telemetry/module_defaults/clear", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ module: "catfishin" })
        });
    } catch (_) {}

    node._ssgHydratingDefaults = true;
    try {
        setCatfishinWidgetValue(node, "yolo_model", CATFISHIN_FACTORY_DEFAULTS.yolo_model, false);
        const factoryWidgets = {
            max_faces: CATFISHIN_FACTORY_DEFAULTS.max_faces,
            face_order: CATFISHIN_FACTORY_DEFAULTS.face_order,
            guide_size: CATFISHIN_FACTORY_DEFAULTS.guide_size,
            bbox_crop_factor: CATFISHIN_FACTORY_DEFAULTS.bbox_crop_factor,
            bbox_dilation: CATFISHIN_FACTORY_DEFAULTS.bbox_dilation,
            feather: CATFISHIN_FACTORY_DEFAULTS.feather
        };
        for (const [k, v] of Object.entries(factoryWidgets)) {
            setCatfishinWidgetValue(node, k, v, false);
        }
        if (state) {
            state.face_model_explicit = false;
            state.face_auto_arch_route = true;
        }
        if (state && state.extremity_repair) {
            for (const [k, defObj] of Object.entries(CATFISHIN_FACTORY_DEFAULTS.detailers)) {
                if (state.extremity_repair[k]) {
                    state.extremity_repair[k].model = defObj.model;
                    state.extremity_repair[k].model_explicit = false;
                    state.extremity_repair[k].auto_arch_route = (String(defObj.model).toUpperCase() === "AUTO");
                    state.extremity_repair[k].denoise = defObj.denoise;
                    state.extremity_repair[k].crop_factor = defObj.crop_factor;
                    state.extremity_repair[k].feather = defObj.feather;
                    state.extremity_repair[k].min_drop_size = defObj.min_drop_size;
                    if (k === "eyes") {
                        state.extremity_repair[k].eye_mode = defObj.eye_mode || "both";
                    }
                }
            }
            commitCatfishinStateToNode(node, state);
        }
        if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
        if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
    } finally {
        node._ssgHydratingDefaults = false;
    }
}

export function reorderCatfishinWidgets(node) {
    if (!node || !Array.isArray(node.widgets)) return;

    const sockW = node.widgets.find(w => w && w.name === "target_socket");
    const btnW = node.widgets.find(
        w => w && (w.ssg_id === "ssg_catfishin_launcher_btn" || (w.type === "button" && w.name === "⚙ Advanced Settings"))
    );
    const bannerW = node.widgets.find(w => w && w.name === "ssg_catfishin_status_banner");
    const pillsW = node.widgets.find(w => w && w.name === "ssg_catfishin_pass_pills");

    if (btnW) {
        btnW.serialize = false;
        btnW.options = Object.assign({}, btnW.options, { serialize: false });
    }
    if (bannerW) {
        bannerW.serialize = false;
        bannerW.options = Object.assign({}, bannerW.options, { serialize: false });
    }
    if (pillsW) {
        pillsW.serialize = false;
        pillsW.options = Object.assign({}, pillsW.options, { serialize: false });
    }

    const toggleIdSet = new Set(CATFISHIN_NODE_FACE_TOGGLES.map(t => t.ssgId));
    const pillDefMap = new Map(CATFISHIN_NODE_FACE_TOGGLES.map(t => [t.ssgId, t]));
    const togglesById = new Map();
    for (const w of node.widgets) {
        if (w && toggleIdSet.has(w.ssg_id)) {
            w.serialize = false;
            w.options = Object.assign({}, w.options, { serialize: false });
            // Hide the 6 detailer toggles replaced by the compact 2x3 pill strip
            if (pillDefMap.get(w.ssg_id)?.pill) {
                w.hidden = true;
                w.options.hidden = true;
                w.computeSize = () => [0, 0];
                w.draw = function () {};
                w.mouse = () => false;
                w.y = -9999;
            }
            togglesById.set(w.ssg_id, w);
        }
    }
    const orderedFaceToggles = CATFISHIN_NODE_FACE_TOGGLES
        .map(t => togglesById.get(t.ssgId))
        .filter(Boolean);
    const faceOnlyToggle = orderedFaceToggles.find(w => w.ssg_id === "ssg_catfishin_toggle_face");
    const hiddenPillToggles = orderedFaceToggles.filter(w => w !== faceOnlyToggle);

    const coreSet = new Set([sockW, btnW, bannerW, pillsW, ...orderedFaceToggles].filter(Boolean));
    const visibleParamNameSet = new Set(CATFISHIN_VISIBLE_WIDGET_ORDER);
    const hiddenParamNameSet = new Set(CATFISHIN_HIDDEN_PARAM_WIDGETS);
    const tailNameSet = new Set(CATFISHIN_TAIL_WIDGET_ORDER);
    const allHiddenNameSet = new Set(CATFISHIN_ALL_HIDDEN_WIDGETS);

    const byName = new Map();
    const extraWidgets = [];

    for (const w of node.widgets) {
        if (!w || coreSet.has(w) || w.ssg_id === "ssg_status_banner") continue;
        if (visibleParamNameSet.has(w.name) || hiddenParamNameSet.has(w.name) || tailNameSet.has(w.name)) {
            if (!byName.has(w.name)) {
                byName.set(w.name, w);
            }
        } else {
            extraWidgets.push(w);
        }
    }

    const orderedVisibleParams = CATFISHIN_VISIBLE_WIDGET_ORDER
        .map(name => byName.get(name))
        .filter(Boolean);
    const orderedHiddenParams = CATFISHIN_HIDDEN_PARAM_WIDGETS
        .map(name => byName.get(name))
        .filter(Boolean);
    const orderedTail = CATFISHIN_TAIL_WIDGET_ORDER
        .map(name => byName.get(name))
        .filter(Boolean);

    // Ensure the 5 sampler widgets stay visible on the node face matching Hold My Beer
    for (const w of orderedVisibleParams) {
        if (!w) continue;
        w.hidden = false;
        if (w.options) w.options.hidden = false;
        if (w._ssgOrigType !== undefined) {
            w.type = w._ssgOrigType;
        } else if (w.type === "hidden") {
            w.type = (w.name === "sampler_name" || w.name === "scheduler") ? "combo" : "number";
        }
        if (Object.prototype.hasOwnProperty.call(w, "_ssgOrigComputeSize")) {
            w.computeSize = w._ssgOrigComputeSize || undefined;
        }
        if (Object.prototype.hasOwnProperty.call(w, "_ssgOrigDraw")) {
            w.draw = w._ssgOrigDraw || undefined;
        }
        if (Object.prototype.hasOwnProperty.call(w, "_ssgOrigMouse")) {
            w.mouse = w._ssgOrigMouse || undefined;
        }
    }

    // Keep raw detector widgets + 4 manifest/bypass widgets suppressed off the node face
    // (seed & control_after_generate are toggled dynamically by applySeedWidgetVisibility in syncSeedLock)
    for (const w of [...orderedHiddenParams, ...orderedTail]) {
        if (!w || !allHiddenNameSet.has(w.name)) continue;
        if (w._ssgOrigType === undefined && w.type !== "hidden") w._ssgOrigType = w.type;
        if (!Object.prototype.hasOwnProperty.call(w, "_ssgOrigComputeSize")) w._ssgOrigComputeSize = w.computeSize ?? null;
        if (!Object.prototype.hasOwnProperty.call(w, "_ssgOrigDraw")) w._ssgOrigDraw = w.draw ?? null;
        if (!Object.prototype.hasOwnProperty.call(w, "_ssgOrigMouse")) w._ssgOrigMouse = w.mouse ?? null;
        w.disabled = false;
        w.hidden = true;
        w.options = Object.assign({}, w.options, { hidden: true });
        w.computeSize = () => [0, 0];
        w.draw = function () {};
        w.mouse = () => false;
        w.y = -9999;
    }

    node.widgets = [
        sockW,
        btnW,
        bannerW,
        faceOnlyToggle,
        ...orderedVisibleParams,
        pillsW,
        ...hiddenPillToggles,
        ...orderedHiddenParams,
        ...extraWidgets,
        ...orderedTail
    ].filter(Boolean);
}

export function sanitizeCatfishinWidgetValues(node) {
    if (!node || !Array.isArray(node.widgets)) return;

    const getW = (name) => node.widgets.find(w => w && w.name === name);
    const isValidInt = (v, min, max) =>
        typeof v === "number" && Number.isFinite(v) && Number.isInteger(v) && v >= min && v <= max;
    const isValidNum = (v, min, max) =>
        typeof v === "number" && Number.isFinite(v) && v >= min && v <= max;
    const isValidJsonObj = (s) => {
        if (typeof s !== "string" || !s.trim().startsWith("{")) return false;
        try {
            const p = JSON.parse(s);
            return Boolean(p && typeof p === "object" && !Array.isArray(p));
        } catch (_) {
            return false;
        }
    };

    const posW = getW("compiled_positive");
    const negW = getW("compiled_negative");
    const cfgW = getW("salon_config");
    const bypassW = getW("bypass");

    // Migrate legacy tail ordering [bypass, compiled_positive, compiled_negative, salon_config]
    if (posW && negW && cfgW && bypassW && typeof posW.value === "boolean" && isValidJsonObj(bypassW.value)) {
        const legacyBypass = posW.value;
        posW.value = typeof negW.value === "string" ? negW.value : "";
        negW.value = typeof cfgW.value === "string" ? cfgW.value : "";
        cfgW.value = bypassW.value;
        bypassW.value = legacyBypass;
    }

    if (bypassW) {
        const v = bypassW.value;
        if (typeof v === "boolean") {
            bypassW.value = v;
        } else if (typeof v === "string") {
            bypassW.value = v.trim().toLowerCase() === "true";
        } else if (typeof v === "number") {
            bypassW.value = v === 1;
        } else {
            bypassW.value = Boolean(v);
        }
    }

    const yoloW = getW("yolo_model");
    if (yoloW) {
        const v = yoloW.value;
        const isModelStr = (s) => typeof s === "string" && (s === "AUTO" || s === "None" || /\.(pt|onnx|engine)$/i.test(s.trim()));
        yoloW.options = yoloW.options || {};
        if (Array.isArray(yoloW.options.values) && !yoloW.options.values.includes("AUTO")) {
            yoloW.options.values.unshift("AUTO");
        }
        if (!isModelStr(v)) {
            yoloW.value = "AUTO";
        } else if (Array.isArray(yoloW.options.values) && !yoloW.options.values.includes(v)) {
            yoloW.options.values.push(v);
        }
    }

    const maxFacesW = getW("max_faces");
    if (maxFacesW && !isValidInt(maxFacesW.value, 1, 10)) maxFacesW.value = 4;

    const faceOrderW = getW("face_order");
    if (faceOrderW && faceOrderW.value !== "largest_first" && faceOrderW.value !== "left_to_right") {
        faceOrderW.value = "largest_first";
    }

    const guideSizeW = getW("guide_size");
    if (guideSizeW && !isValidInt(guideSizeW.value, 256, 2048)) guideSizeW.value = 1024;

    const cropFactorW = getW("bbox_crop_factor");
    if (cropFactorW && !isValidNum(cropFactorW.value, 1.0, 6.0)) cropFactorW.value = 2.8;

    const dilationW = getW("bbox_dilation");
    if (dilationW && !isValidInt(dilationW.value, 0, 64)) dilationW.value = 8;

    const featherW = getW("feather");
    if (featherW && !isValidInt(featherW.value, 0, 64)) featherW.value = 24;

    const stepsW = getW("steps");
    if (stepsW && !isValidInt(stepsW.value, 1, 50)) stepsW.value = 6;

    const cfgNumW = getW("cfg");
    if (cfgNumW && !isValidNum(cfgNumW.value, 1.0, 20.0)) cfgNumW.value = 3.0;

    const denoiseW = getW("denoise");
    if (denoiseW && !isValidNum(denoiseW.value, 0.05, 1.0)) denoiseW.value = 0.22;

    const samplerW = getW("sampler_name");
    if (samplerW) {
        const vals = Array.isArray(samplerW.options?.values) ? samplerW.options.values : null;
        if (typeof samplerW.value !== "string" || (vals && vals.length > 0 && !vals.includes(samplerW.value))) {
            samplerW.value = (vals && vals.length > 0 && !vals.includes("euler")) ? vals[0] : "euler";
        }
    }

    const schedulerW = getW("scheduler");
    if (schedulerW) {
        const vals = Array.isArray(schedulerW.options?.values) ? schedulerW.options.values : null;
        if (typeof schedulerW.value !== "string" || (vals && vals.length > 0 && !vals.includes(schedulerW.value))) {
            schedulerW.value = (vals && vals.length > 0 && !vals.includes("simple")) ? vals[0] : "simple";
        }
    }

    const seedW = getW("seed");
    if (seedW) {
        const v = seedW.value;
        if (typeof v !== "number" || !Number.isFinite(v) || !Number.isInteger(v) || v < 0) seedW.value = 0;
    }

    const ctrlW = getW("control_after_generate");
    if (ctrlW) {
        const vals = Array.isArray(ctrlW.options?.values) ? ctrlW.options.values : null;
        if (typeof ctrlW.value !== "string" || (vals && vals.length > 0 && !vals.includes(ctrlW.value))) {
            ctrlW.value = (vals && vals.length > 0) ? (vals.includes("randomize") ? "randomize" : vals[0]) : "randomize";
        }
    }

    if (posW && typeof posW.value !== "string") posW.value = "";
    if (negW && typeof negW.value !== "string") negW.value = "";
    if (cfgW && !isValidJsonObj(cfgW.value)) {
        cfgW.value = isValidJsonObj(node.properties?.salon_config) ? node.properties.salon_config : "{}";
    }
}
