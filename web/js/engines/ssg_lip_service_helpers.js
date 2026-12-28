// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_helpers.js
// Status: Constants, Pure Helpers, LoRA Classification, Execution Reconciliation, Bank Serialization & DNA Vault Hydration for SSG Lip Service.
// ==========================================================================

import { api } from "../../../../scripts/api.js";
import {
    normalizeArchitectureKey,
    isDitArchitecture,
    ARCH_KEYS
} from "../ssg_module_ui.js";
import { getTaxonomySpec, resetSeedWidgets } from "../ssg_bus.js";
import {
    migrateBoxToAnchorXY,
    deriveFootprintFromAnchorXY
} from "./ssg_regional_engine.js";
import {
    getEmptySlotPayload,
    clonePersistedLoraTriggers,
    cloneMutedRegionalBoxes,
    snapshotLoraTriggersToVault
} from "./ssg_lip_service_bus.js";

export const MODULE_TYPE = "lip_service";
export const DEFAULT_LANE = 1;
export const STANDALONE_LANE_ROSTER = {
    1: "sdxl_base",
    2: "flux_dev",
    3: "illustrious",
    4: "pony_v6",
    5: "krea2_turbo"
};

export const QUALITY_BASELINES = {
    STANDARD: {
        pos: ["best quality", "sharp focus"],
        neg: ["low quality", "blurry", "bad anatomy", "bad hands"]
    },
    NATURAL: {
        pos: [],
        neg: []
    },
    BOORU: {
        pos: ["masterpiece", "best quality"],
        neg: ["worst quality", "low quality", "bad anatomy", "bad hands"]
    },
    PONY: {
        pos: ["score_9", "score_8_up", "score_7_up"],
        neg: ["score_4", "score_5", "score_6", "lowres", "bad hands"]
    }
};

export const REGION_LABELS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };

export const FRAMING_OPTIONS = [
    "None",
    "1:1 (Square)",
    "4:5 (Portrait)",
    "3:4 (Editorial)",
    "2:3 (Classic Vertical)",
    "9:16 (Tall Vertical)",
    "4:3 (Academy)",
    "3:2 (Classic Horizontal)",
    "16:9 (Widescreen)",
    "1.85:1 (Theatrical Flat)",
    "2.39:1 (Anamorphic Scope)",
    "21:9 (Panoramic)"
];

export const SHOT_FRAMING_OPTIONS = [
    "Auto / None",
    "Extreme Close-Up",
    "Close-Up / Portrait",
    "Bust / Chest-Up",
    "Waist-Up / Medium",
    "Cowboy / Thighs-Up",
    "Full Body",
    "Wide / Establishing",
    "Epic / Distant Vista"
];

export const SHOT_FRAMING_LABEL_TO_ID = {
    "Auto / None": "shot_auto",
    "Extreme Close-Up": "shot_extreme_closeup",
    "Close-Up / Portrait": "shot_closeup_portrait",
    "Bust / Chest-Up": "shot_bust_chest_up",
    "Waist-Up / Medium": "shot_waist_up_medium",
    "Cowboy / Thighs-Up": "shot_cowboy_thighs_up",
    "Full Body": "shot_full_body",
    "Wide / Establishing": "shot_wide_establishing",
    "Epic / Distant Vista": "shot_epic_distant_vista"
};
export const SHOT_FRAMING_ID_TO_LABEL = Object.fromEntries(
    Object.entries(SHOT_FRAMING_LABEL_TO_ID).map(([lbl, id]) => [id, lbl])
);

export const MEDIUM_OPTIONS = [
    "None",
    "Photorealistic",
    "Semi-Realistic / 3D",
    "Anime / Illustrated",
    "Painterly / Graphic"
];

export const ANGLE_OPTIONS = [
    "None",
    "Eye-Level",
    "Top-Down / Overhead",
    "Low-Angle / Upward",
    "High-Angle",
    "Dutch Angle / Tilted",
    "Wide-Angle / Head-On",
    "Wide-Angle / From Above",
    "Wide-Angle / From Below"
];

export const LENS_OPTIONS = ["None", "24mm f/8", "35mm f/4", "50mm f/2", "85mm f/1.4", "135mm f/2"];
export const LENS_LABEL_TO_ID = {
    "None": "lens_none",
    "24mm f/8": "lens_24mm_f8",
    "35mm f/4": "lens_35mm_f4",
    "50mm f/2": "lens_50mm_f2",
    "85mm f/1.4": "lens_85mm_f1_4",
    "135mm f/2": "lens_135mm_f2"
};
export const LENS_ID_TO_LABEL = {
    "lens_none": "None",
    "lens_24mm_f8": "24mm f/8",
    "lens_35mm_f4": "35mm f/4",
    "lens_50mm_f2": "50mm f/2",
    "lens_85mm_f1_4": "85mm f/1.4",
    "lens_135mm_f2": "135mm f/2"
};

export function createEmptySlotPayload() {
    const payload = getEmptySlotPayload();
    payload.cast_size = "AUTO";
    payload.manual_cast_size_lock = false;
    if (payload.chip_state) payload.chip_state.cast_size = "AUTO";
    if (payload.generator_state) payload.generator_state.cast_size = "AUTO";
    return payload;
}

export function isAspectLockedByPuppeteer(node) {
    const lane = node?.lane !== undefined ? node.lane : 1;
    const pupState = (typeof window !== "undefined")
        ? window.SSG_BUS?.channels?.[lane]?.puppeteer
        : null;
    return Boolean(
        pupState &&
        pupState.active &&
        pupState.image_ref_connected &&
        pupState.ref_mode === "ratio_lock" &&
        pupState.image_ref_slot_active !== false
    );
}

export function collectLipServiceNodes(rootGraph) {
    const found = [];
    const seen = new Set();
    const walk = (g) => {
        if (!g || !Array.isArray(g._nodes) || seen.has(g)) return;
        seen.add(g);
        for (const n of g._nodes) {
            if (!n) continue;
            if (n._ssgModuleId === "ssg_module_lip_service") found.push(n);
            if (n.subgraph) walk(n.subgraph);
            if (n.innerGraph) walk(n.innerGraph);
        }
    };
    walk(rootGraph);
    return found;
}

export function findDeckCard(node, sectionId, labelOrRatio) {
    if (!node?.chipEngine?.cardLookup) return null;
    const raw = String(labelOrRatio || "").trim();
    const ratioMatch = raw.match(/\b(\d+(?:\.\d+)?:\d+(?:\.\d+)?)\b/);
    const extractedRatio = ratioMatch ? ratioMatch[1] : null;
    for (const [, item] of node.chipEngine.cardLookup.entries()) {
        if (item?.section?.section_id === sectionId) {
            if (item.card?.label === raw) return item.card;
            if (item.card?.aspect_ratio === raw) return item.card;
            if (sectionId === "framing_ratios" && extractedRatio && item.card?.aspect_ratio === extractedRatio) return item.card;
        }
    }
    return null;
}

export function resolveEffectiveCondMode(node) {
    if (node.condMode === "DUAL") return "Dual";
    if (node.condMode === "SINGLE") return "Single";

    const lane = node.lane !== undefined ? node.lane : 1;
    const nagActive = Boolean(window.SSG_BUS?.channels?.[lane]?.sampling?.nag_enabled);
    if (nagActive) return "Dual";

    const fam = (node.upstreamFamily || "sdxl_base").toLowerCase().trim();
    const spec = getTaxonomySpec(fam);
    if (spec) {
        if (spec.conditioning_mode === "single") return "Single";
        if (spec.conditioning_mode === "dual") return "Dual";
        const cat = (spec.prompt_category || "").toLowerCase();
        const dist = (spec.format_distribution || "").toLowerCase();
        const scale = (spec.latent_scale || "").toLowerCase();
        if (cat.includes("single") || cat.includes("natural") || dist.includes("dit") || scale.includes("dit")) {
            return "Single";
        }
    }
    if (isDitArchitecture(fam) || fam.includes("krea") || fam.includes("flux") || fam.includes("chroma") || fam.includes("sana")) {
        return "Single";
    }
    return "Dual";
}

export function resolveDialectKey(node) {
    let key = (node.activeDialect || "AUTO").toUpperCase();
    if (key === "AUTO") {
        const family = node.upstreamFamily || "sdxl_base";
        const spec = getTaxonomySpec(family);
        if (spec && spec.prompt_dialect) {
            const d = spec.prompt_dialect.toLowerCase();
            if (d.includes("danbooru")) return "BOORU";
            if (d.includes("score")) return "PONY";
            if (d.includes("natural")) return "NATURAL";
            return "STANDARD";
        }
        const arch = normalizeArchitectureKey(family);
        if (arch === ARCH_KEYS.DIT_NATURAL) return "NATURAL";
        if (arch === ARCH_KEYS.PONY_SCORE) return "PONY";
        if (arch === ARCH_KEYS.BOORU_ANIME) return "BOORU";
        return "STANDARD";
    }
    if (key.includes("NATURAL")) return "NATURAL";
    if (key.includes("PONY")) return "PONY";
    if (key.includes("BOORU")) return "BOORU";
    return "STANDARD";
}

export function seedQualityPills(node) {
    const dialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : resolveDialectKey(node);
    const fam = String(node.upstreamFamily || node.family_key || "").toLowerCase();
    const isDistilled = /(?:turbo|lightning|schnell|fast|hyper)/i.test(fam);
    const baseline = QUALITY_BASELINES[dialect] || QUALITY_BASELINES.STANDARD;
    node.activeQualityPills.pos.clear();
    node.activeQualityPills.neg.clear();
    if (dialect === "NATURAL" || isDistilled) {
        return;
    }
    const qualWidget = node.widgets?.find(w => w.name === "auto_quality");
    const isAuto = qualWidget ? qualWidget.value : true;
    if (isAuto) {
        baseline.pos.slice(0, 4).forEach(p => node.activeQualityPills.pos.add(p));
        const effMode = typeof node.resolveEffectiveCondMode === "function" ? node.resolveEffectiveCondMode() : resolveEffectiveCondMode(node);
        if (effMode !== "Single") {
            baseline.neg.slice(0, 5).forEach(p => node.activeQualityPills.neg.add(p));
        }
    }
}

export function clearSectionFromBox(node, sectionId, targetBox = 0) {
    if (!node?.chipEngine) return;
    for (const [cId, boxSet] of node.chipEngine.selections.entries()) {
        const item = node.chipEngine.cardLookup.get(cId);
        if (item?.section?.section_id === sectionId && boxSet.has(targetBox)) {
            node.chipEngine.setChip(cId, targetBox, false);
        }
    }
}

export function getCharacterLoraStacks(node) {
    const lane = node.lane !== undefined ? node.lane : 1;
    const loraChannel = window.SSG_BUS?.channels?.[lane]?.loras;
    const isCharItem = (item, fromRegional = false) => {
        if (!item || typeof item !== "object") return false;
        if (item.bypass === true || item.enabled === false) return false;
        const rawClass = String(item.classification || "").trim();
        const clsLower = rawClass.toLowerCase();
        if (clsLower === "subject/character" || clsLower === "character" || clsLower === "subject") {
            return true;
        }
        if (clsLower === "detail/concept" || clsLower === "attire/clothing") {
            return false;
        }
        if (fromRegional || item._from_regional_stack) {
            return true;
        }
        const provGender = String(item.provenance?.gender || "").trim().toLowerCase();
        if (provGender === "female" || provGender === "male") {
            return true;
        }
        const trigParts = [];
        if (typeof item.primary_anchor === "string" && item.primary_anchor.trim()) {
            trigParts.push(item.primary_anchor);
        }
        for (const arrKey of ["triggers", "author_triggers", "selected_triggers", "all_triggers"]) {
            if (Array.isArray(item[arrKey])) {
                for (const t of item[arrKey]) {
                    if (typeof t === "string") trigParts.push(t);
                    else if (t && typeof t.tag === "string") trigParts.push(t.tag);
                }
            }
        }
        const trigBlob = trigParts.join(" ").toLowerCase();
        if (/\b(1girl|1boy|solo)\b/.test(trigBlob)) {
            return true;
        }
        if (clsLower === "style/aesthetic" || clsLower === "style") {
            return false;
        }
        const name = String(item.name || item.file || "").toLowerCase();
        const type = String(item.type || "").toLowerCase();
        if (type === "style" || /style|aesthetic|art|concept|detail|lighting|realism|photo/.test(name)) {
            return false;
        }
        return Boolean(type === "character" || /char|character|waifu|girl|boy|person|cosplay/.test(name));
    };

    const regionalCharLoras = [];
    const globalCharLoras = [];
    const seenReg = new Set();
    const seenGlobal = new Set();

    if (Array.isArray(loraChannel?.regional_stack)) {
        loraChannel.regional_stack.forEach((item, idx) => {
            if (!isCharItem(item, true)) return;
            const fileKey = String(item.file || item.name || "").toLowerCase().trim();
            if (!fileKey) return;
            const key = item.id ? String(item.id).trim() : `${fileKey}::${idx}`;
            if (seenReg.has(key)) return;
            seenReg.add(key);
            regionalCharLoras.push(Object.assign({}, item, { _from_regional_stack: true }));
        });
    }
    if (Array.isArray(loraChannel?.stack)) {
        for (const item of loraChannel.stack) {
            if (!isCharItem(item, false)) continue;
            const key = String(item.file || item.name || "").toLowerCase().trim();
            if (!key || seenGlobal.has(key)) continue;
            seenGlobal.add(key);
            globalCharLoras.push(item);
        }
    }
    return { globalCharLoras, regionalCharLoras };
}

export function hasGlobalCharLoraOnly(node) {
    const { globalCharLoras, regionalCharLoras } = getCharacterLoraStacks(node);
    return regionalCharLoras.length === 0 && globalCharLoras.length > 0;
}

export function hasManualGlobalDnaLock(node) {
    return Boolean(
        node.regionalEngine &&
        !node.regionalEngine.isAutoGlobalActor &&
        (Boolean(node.regionalEngine.globalDnaPayload) || String(node.regionalEngine.globalActor || "").startsWith("dna:")) &&
        (!node.regionalEngine.boxes || node.regionalEngine.boxes.size === 0)
    );
}

export function getActiveCharacterLoras(node) {
    const { globalCharLoras, regionalCharLoras } = getCharacterLoraStacks(node);
    const seen = new Set();
    const combined = [];
    regionalCharLoras.forEach((item, idx) => {
        const fileKey = String(item.file || item.name || "").toLowerCase().trim();
        if (!fileKey) return;
        const key = item.id ? `reg::${String(item.id).trim()}` : `reg::${fileKey}::${idx}`;
        if (seen.has(key)) return;
        seen.add(key);
        combined.push(item);
    });
    for (const item of globalCharLoras) {
        const key = `glob::${String(item.file || item.name || "").toLowerCase().trim()}`;
        if (!key || seen.has(key)) continue;
        seen.add(key);
        combined.push(item);
    }
    return combined;
}

export function syncAutoCastSizeIdle(node, charLoraCountOverride = null) {
    if (node._manualCastSizeLock) return;
    if ((node.castSize || "AUTO") !== "AUTO") return;
    if (node.generatorEngine?.isArmed) return;
    if (!node.regionalEngine || typeof node.regionalEngine.syncAutoBoxes !== "function") return;
    const hasOwnedOrMuted = Boolean(
        (node._mutedRegionalBoxes && Object.keys(node._mutedRegionalBoxes).length > 0)
        || Array.from(node.regionalEngine.boxes.values()).some(b => Boolean(b?.owner_slot_id))
    );
    if (hasOwnedOrMuted && charLoraCountOverride === null && typeof node.syncLoraTriggersFromBus === "function") {
        node.syncLoraTriggersFromBus();
        return;
    }
    const charCount = typeof charLoraCountOverride === "number"
        ? charLoraCountOverride
        : getCharacterLoraStacks(node).regionalCharLoras.length;
    const targetBoxes = charCount >= 2 ? Math.min(6, charCount) : 0;
    node.regionalEngine.syncAutoBoxes(targetBoxes);
    if (node._centerBayEl && node._activeChassisModal) {
        node.buildCenterStudio(node._centerBayEl);
    }
    node.updateTelemetryWidget();
}


export async function hydrateDnaVaultFromPayload(node, dnaData) {
    if (!node.chipEngine || !dnaData) return;
    const rawEntries = Array.isArray(dnaData)
        ? dnaData
        : (Array.isArray(dnaData?.files) ? dnaData.files : []);

    const normalizeSex = (rawVal) => {
        const s = String(rawVal || "").trim().toLowerCase();
        if (s === "female" || s === "girl" || s === "woman") return "female";
        if (s === "male" || s === "boy" || s === "man") return "male";
        return s;
    };

    const resolved = await Promise.all(rawEntries.map(async (entry) => {
        if (typeof entry === "string") {
            const fileName = entry.trim();
            if (!fileName) return null;
            const id = fileName.replace(/\.json$/i, "");
            let name = id;
            let sex = "";
            try {
                const loadRes = await api.fetchApi(`/ssg/dna_chars/load?name=${encodeURIComponent(fileName)}`);
                if (loadRes.ok) {
                    const loaded = await loadRes.json();
                    const payload = loaded?.data || loaded || {};
                    name = payload?.name || id;
                    sex = normalizeSex(
                        payload?.dna?.biological_sex ||
                        payload?.biological_sex ||
                        payload?.gender ||
                        payload?.sex ||
                        ""
                    );
                }
            } catch (_) {}
            return { id, name, gender: sex, sex };
        }
        if (entry && typeof entry === "object") {
            const rawId = entry.id || (entry.file ? String(entry.file).replace(/\.json$/i, "") : entry.name);
            if (!rawId) return null;
            const sex = normalizeSex(
                entry?.dna?.biological_sex ||
                entry?.biological_sex ||
                entry?.gender ||
                entry?.sex ||
                ""
            );
            return {
                id: String(rawId),
                name: String(entry.name || rawId),
                gender: sex,
                sex
            };
        }
        return null;
    }));

    node.chipEngine.dnaVault = resolved.filter(entry => Boolean(entry && entry.id));
}

export function resetNodeToFactoryDefaults(node) {
    node._localEditEpoch = (node._localEditEpoch || 0) + 1;
    node.clearLiveExecutedCache();
    node._lastRolledMediumId = null;
    node._lastRolledFramingLabel = null;
    node._lastRolledShotFramingLabel = null;
    node._lastRolledVantageLabel = null;
    node._lastRolledLensLabel = null;
    node._pendingShotFraming = SHOT_FRAMING_OPTIONS[0];
    node._pendingLensAperture = "None";
    node.castSize = "AUTO";
    node._manualCastSizeLock = false;
    if (node.generatorEngine) {
        node.generatorEngine.castSize = "AUTO";
    }
    node.properties = node.properties || {};
    node.properties.global_actor = "none";
    node.properties.ssg_regional_manifest = null;
    if (node.regionalEngine) {
        node.regionalEngine.globalActor = "none";
        node.regionalEngine.globalDnaPayload = null;
        node.regionalEngine.isAutoGlobalActor = false;
        node.regionalEngine.globalPrompt = "";
        node.regionalEngine.globalNegative = "";
        if (node.regionalEngine.boxes) {
            node.regionalEngine.boxes.clear();
        }
    }
    const posW = node.widgets?.find(w => w.name === "positive_prompt");
    if (posW) posW.value = "";
    const negW = node.widgets?.find(w => w.name === "negative_prompt");
    if (negW) negW.value = "";
    node.bankSlots = {
        A: createEmptySlotPayload(),
        B: createEmptySlotPayload(),
        C: createEmptySlotPayload(),
        D: createEmptySlotPayload(),
        E: createEmptySlotPayload()
    };
    node._persistedLoraTriggers = {};
    node._mutedRegionalBoxes = {};
    node._skipNextLoraVaultBackup = false;
    node._serializedSlotJsonCache = {};
    node._lastGlobalCharLoraLock = false;
    node.activeSlot = "A";
    node.importSlotPayload(node.bankSlots.A);
    resetSeedWidgets(node);
    if (node._activeChassisModal) {
        node.refreshStudioModal(node._activeChassisModal);
    }
    node.onEngineStateSync?.();
    node.updateTelemetryWidget();
    node.setDirtyCanvas?.(true, true);
}


export function reconcileExecutedRegionalBoxes(node, payload) {
    if (!Array.isArray(payload?.regional_boxes) || !node?.regionalEngine?.boxes) return;
    const prevConfiguring = node._isConfiguring;
    node._isConfiguring = true;
    try {
        const isManualBox = (b) => Boolean(
            b && (
                b.isManualGeometry
                || (b.user_prompt || b.prompt || "").trim()
                || (b.actor && b.actor !== "none" && b.actor !== "auto" && !b.isAutoActor)
                || (b.dna_payload && !b.isAutoActor)
            )
        );
        if (payload.is_armed && payload.regional_boxes.length === 0) {
            const hasManual = Array.from(node.regionalEngine.boxes.values()).some(isManualBox);
            if (!hasManual) {
                node.regionalEngine.clearAllBoxes?.();
            }
        } else {
            let geoChanged = false;
            const incomingIds = new Set();
            for (const rb of payload.regional_boxes) {
                const bid = parseInt(rb?.id, 10);
                if (bid < 1 || bid > 6) continue;
                incomingIds.add(bid);
                const existing = node.regionalEngine.boxes.get(bid);
                const resolvedAnchor = migrateBoxToAnchorXY(rb);
                if (existing) {
                    if (!existing.isManualGeometry) {
                        if (Array.isArray(rb?.anchor_xy) && rb.anchor_xy.length >= 2 && typeof node.regionalEngine.setBoxAnchor === "function") {
                            if (node.regionalEngine.setBoxAnchor(bid, rb.anchor_xy, false)) geoChanged = true;
                        } else if (Array.isArray(rb?.coords) && rb.coords.length === 4) {
                            if (node.regionalEngine.setBoxCoords(bid, rb.coords, false)) geoChanged = true;
                        }
                    }
                    const hasManualActor = Boolean(
                        (existing.actor && existing.actor !== "none" && existing.actor !== "auto" && !existing.isAutoActor)
                        || (existing.dna_payload && !existing.isAutoActor)
                    );
                    if (payload.is_armed && !hasManualActor && (existing.isAutoActor || existing.actor === "auto" || existing.actor === "none")) {
                        if (rb?.actor) existing.actor = rb.actor;
                        if (rb?.dna_payload !== undefined) existing.dna_payload = rb.dna_payload || null;
                        existing.isAutoActor = true;
                    }
                    if (rb?.depth && !existing.isManualGeometry) {
                        existing.depth = rb.depth;
                        existing.plane = rb.plane || rb.depth;
                    }
                    if (rb?.position && (!existing.position || existing.position === "AUTO")) existing.position = rb.position;
                    if (rb?.slot_style && !existing.slot_style) existing.slot_style = rb.slot_style;
                    if (rb?.gender) existing.gender = rb.gender;
                    if (rb?.compiled_prompt !== undefined) existing.compiled_prompt = String(rb.compiled_prompt || "");
                } else if (payload.is_armed) {
                    const depthVal = rb?.depth || (bid === 1 ? "FG" : (bid === 2 ? "MG" : "BG"));
                    const rawCoords = (Array.isArray(rb?.coords) && rb.coords.length === 4)
                        ? rb.coords.map(Number)
                        : deriveFootprintFromAnchorXY(resolvedAnchor, depthVal, rb?.stature_scale || 1.0);
                    const safeCoords = typeof node.regionalEngine._clampCoords === "function" ? node.regionalEngine._clampCoords(rawCoords) : rawCoords;
                    node.regionalEngine.boxes.set(bid, {
                        id: bid, owner_slot_id: rb?.owner_slot_id || null, anchor_xy: resolvedAnchor, coords: safeCoords, feather: rb?.feather || 24, inverted: Boolean(rb?.inverted),
                        depth: depthVal, plane: rb?.plane || depthVal,
                        position: rb?.position || "AUTO", slot_style: rb?.slot_style || "match_scene", actor: rb?.actor || "auto", gender: rb?.gender || undefined,
                        dna_payload: rb?.dna_payload || null, prompt: String(rb?.user_prompt || ""), user_prompt: String(rb?.user_prompt || ""),
                        compiled_prompt: String(rb?.compiled_prompt || ""),
                        isManualGeometry: Boolean(rb?.is_manual_geometry), isAutoActor: Boolean(rb?.is_auto_actor ?? true),
                        isAutoCast: Boolean(rb?.is_auto_cast ?? true)
                    });
                    geoChanged = true;
                }
            }
            if (payload.is_armed) {
                for (const [id, box] of Array.from(node.regionalEngine.boxes.entries())) {
                    if (!incomingIds.has(id) && !isManualBox(box)) {
                        node.regionalEngine.boxes.delete(id);
                        node.chipEngine?.clearBoxSelections?.(id);
                        geoChanged = true;
                    }
                }
                if (node.regionalEngine.activeBoxIndex !== 0 && !node.regionalEngine.boxes.has(node.regionalEngine.activeBoxIndex)) {
                    node.regionalEngine.activeBoxIndex = 0;
                }
            }
            if (geoChanged && node._activeChassisModal) {
                node.regionalEngine.renderCanvas();
                node.regionalEngine._updatePromptBarState?.();
            }
        }
    } finally {
        node._isConfiguring = prevConfiguring;
    }
}


export function reconcileExecutedRolledSelections(node, payload) {
    if (payload.is_armed) {
        const rolledThemeKey = String(payload.rolled_theme || "").toLowerCase().trim();
        if (node.generatorEngine) {
            node.generatorEngine.activeRolledTheme = rolledThemeKey
                ? ((node.availableThemes || []).find(t => String(t?.theme_id || t?.id || "").toLowerCase().trim() === rolledThemeKey) || {
                    theme_id: rolledThemeKey,
                    label: payload.rolled_theme_label || rolledThemeKey
                })
                : null;
        }
        node.chipEngine?.setRolledTheme?.(payload.rolled_theme || null, payload.rolled_theme_label || null);

        const lockedSections = node.generatorEngine?.lockedSections || new Set();
        const clearSecs = new Set(
            ["framing_ratios", "shot_framing", "vantage_composition", "lens_aperture", "base_mediums"].filter(s => !lockedSections.has(s))
        );
        if (node.chipEngine?.selections instanceof Map && clearSecs.size > 0) {
            for (const [cId, boxSet] of Array.from(node.chipEngine.selections.entries())) {
                if (!boxSet.has(0)) continue;
                const cItem = node.chipEngine.cardLookup?.get(cId);
                const secId = cItem?.section?.section_id || (LENS_ID_TO_LABEL[cId] ? "lens_aperture" : (SHOT_FRAMING_ID_TO_LABEL[cId] ? "shot_framing" : null));
                if (secId && clearSecs.has(secId)) {
                    boxSet.delete(0);
                    if (boxSet.size === 0) node.chipEngine.selections.delete(cId);
                    node.chipEngine.rolledCards?.delete(cId);
                }
            }
        }
        if (!lockedSections.has("framing_ratios")) {
            node._lastRolledFramingLabel = payload.rolled_framing_label || null;
            const fCard = payload.rolled_framing_label ? findDeckCard(node, "framing_ratios", payload.rolled_framing_label) : null;
            node.chipEngine?.setRolledFraming?.(fCard?.card_id || null);
        }
        if (!lockedSections.has("shot_framing") && payload.rolled_shot_framing_label !== undefined) {
            node._lastRolledShotFramingLabel = payload.rolled_shot_framing_label || null;
            const sfCard = payload.rolled_shot_framing_label ? findDeckCard(node, "shot_framing", payload.rolled_shot_framing_label) : null;
            node.chipEngine?.setRolledShotFraming?.(sfCard?.card_id || null);
        }
        if (!lockedSections.has("vantage_composition")) {
            node._lastRolledVantageLabel = payload.rolled_vantage_label || null;
            const vCard = payload.rolled_vantage_label ? findDeckCard(node, "vantage_composition", payload.rolled_vantage_label) : null;
            node.chipEngine?.setRolledVantage?.(vCard?.card_id || null);
        }
        if (!lockedSections.has("lens_aperture")) {
            node._lastRolledLensLabel = payload.rolled_lens_label || null;
            const lensId = payload.rolled_lens_label
                ? (LENS_LABEL_TO_ID[payload.rolled_lens_label] || findDeckCard(node, "lens_aperture", payload.rolled_lens_label)?.card_id || null)
                : null;
            node.chipEngine?.setRolledLens?.(lensId);
        }
        if (!lockedSections.has("base_mediums")) {
            node._lastRolledMediumId = payload.rolled_medium || null;
            node.chipEngine?.setRolledMedium?.(payload.rolled_medium || null);
        }
    } else {
        if (payload.rolled_framing_label !== undefined) {
            node._lastRolledFramingLabel = payload.rolled_framing_label || null;
        }
        if (payload.rolled_shot_framing_label !== undefined) {
            node._lastRolledShotFramingLabel = payload.rolled_shot_framing_label || null;
        }
        if (payload.rolled_vantage_label !== undefined) {
            node._lastRolledVantageLabel = payload.rolled_vantage_label || null;
        }
        if (payload.rolled_lens_label !== undefined) {
            node._lastRolledLensLabel = payload.rolled_lens_label || null;
            node.chipEngine?.setRolledLens?.(LENS_LABEL_TO_ID[payload.rolled_lens_label] || null);
        }
        if (payload.rolled_medium !== undefined) {
            node._lastRolledMediumId = payload.rolled_medium || null;
            node.chipEngine?.setRolledMedium?.(payload.rolled_medium || null);
        }
    }
}


export function exportSlotPayload(node) {
    if (!node._skipNextLoraVaultBackup) {
        snapshotLoraTriggersToVault(node);
    }
    const virtualLoraCards = {};
    const loraDeck = node.chipEngine.decks.get("deck_lora_triggers");
    if (loraDeck) {
        for (const section of loraDeck.sections || []) {
            for (const card of section.cards || []) {
                virtualLoraCards[card.card_id] = card;
            }
        }
    }
    const chipStatePayload = node.chipEngine.serializeState();
    const activeLeadGender = node.leadGender || (node.chipEngine && node.chipEngine.leadGender) || "AUTO";
    const activeCastSize = node.castSize || node.generatorEngine?.castSize || "AUTO";
    chipStatePayload.cast_pairing = node.castPairing || "Auto/Any";
    chipStatePayload.lead_gender = activeLeadGender;
    chipStatePayload.cast_size = activeCastSize;

    // Ensure regional manifest is fully materialized with all active boxes
    const regionalSerialized = node.regionalEngine.serialize();
    regionalSerialized.manifest = node.regionalEngine.exportManifest();
    regionalSerialized.boxes = regionalSerialized.manifest.boxes || [];

    const lane = node.lane !== undefined ? node.lane : 1;
    const nagEnabled = Boolean(window.SSG_BUS?.channels?.[lane]?.sampling?.nag_enabled);
    const resolvedDialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : resolveDialectKey(node);

    return {
        bus_lane: lane,
        nag_enabled: nagEnabled,
        upstream_family: node.upstreamFamily || "sdxl_base",
        active_dialect: node.activeDialect || "AUTO",
        resolved_dialect: resolvedDialect,
        edit_epoch: node._localEditEpoch || 0,
        chip_state: chipStatePayload,
        regional_state: regionalSerialized,
        slot_style_map: regionalSerialized.manifest?.slot_style_map || {},
        has_2d_in_photo_mode: Boolean(regionalSerialized.manifest?.has_2d_in_photo_mode),
        generator_state: node.generatorEngine.serialize(),
        virtual_lora_cards: virtualLoraCards,
        persisted_lora_triggers: clonePersistedLoraTriggers(node._persistedLoraTriggers),
        muted_regional_boxes: cloneMutedRegionalBoxes(node._mutedRegionalBoxes),
        positive_text: node.widgets?.find(w => w.name === "positive_prompt")?.value || "",
        negative_text: node.widgets?.find(w => w.name === "negative_prompt")?.value || "",
        shot_framing: node.widgets?.find(w => w.name === "shot_framing")?.value || "Auto / None",
        lens_aperture: node.widgets?.find(w => w.name === "lens_aperture")?.value || "None",
        quality_pills: {
            pos: Array.from(node.activeQualityPills.pos),
            neg: Array.from(node.activeQualityPills.neg)
        },
        cond_mode: node.condMode,
        symbiosis_active: node.symbiosisActive,
        cast_pairing: node.castPairing || "Auto/Any",
        lead_gender: activeLeadGender,
        cast_size: activeCastSize,
        manual_cast_size_lock: Boolean(node._manualCastSizeLock),
        lora_mute_overrides: Object.fromEntries(node.generatorEngine?.activeLoraMuteMap || []),
        timestamp: Date.now()
    };
}


function applySlotShotFraming(node, shotFraming) {
    const autoLabel = SHOT_FRAMING_OPTIONS[0];
    const target = SHOT_FRAMING_OPTIONS.includes(shotFraming)
        ? shotFraming
        : (SHOT_FRAMING_ID_TO_LABEL[shotFraming] || autoLabel);
    node._pendingShotFraming = target;
    const sfW = node.widgets?.find(w => w.name === "shot_framing");
    if (sfW) sfW.value = target;
    if (target === autoLabel) {
        for (const cId of Array.from(node.chipEngine.selections.keys())) {
            const cItem = node.chipEngine.cardLookup.get(cId);
            if (cItem?.section?.section_id === "shot_framing" || SHOT_FRAMING_ID_TO_LABEL[cId]) {
                node.chipEngine.selections.delete(cId);
            }
        }
        node._lastRolledShotFramingLabel = null;
    } else if (!node.generatorEngine?.isArmed) {
        const card = findDeckCard(node, "shot_framing", target);
        const targetId = card?.card_id || SHOT_FRAMING_LABEL_TO_ID[target] || null;
        if (card && card.card_id !== "shot_auto") {
            node.chipEngine.setChip(card.card_id, 0, true);
        } else if (targetId && targetId !== "shot_auto" && !node.chipEngine.selections.has(targetId)) {
            node.chipEngine.selections.set(targetId, new Set([0]));
        }
    }
}

function applySlotLensAperture(node, lensAperture) {
    const targetLens = LENS_OPTIONS.includes(lensAperture) ? lensAperture : "None";
    node._pendingLensAperture = targetLens;
    const lensW = node.widgets?.find(w => w.name === "lens_aperture");
    if (lensW) lensW.value = targetLens;
    if (targetLens === "None") {
        for (const cId of Array.from(node.chipEngine.selections.keys())) {
            const cItem = node.chipEngine.cardLookup.get(cId);
            if (cItem?.section?.section_id === "lens_aperture" || LENS_ID_TO_LABEL[cId]) {
                node.chipEngine.selections.delete(cId);
            }
        }
        node._lastRolledLensLabel = null;
    } else if (!node.generatorEngine?.isArmed) {
        const card = findDeckCard(node, "lens_aperture", targetLens);
        const targetId = card?.card_id || LENS_LABEL_TO_ID[targetLens] || null;
        if (card && card.card_id !== "lens_none") {
            node.chipEngine.setChip(card.card_id, 0, true);
        } else if (targetId && targetId !== "lens_none" && !node.chipEngine.selections.has(targetId)) {
            node.chipEngine.selections.set(targetId, new Set([0]));
        }
    }
}


export function importSlotPayload(node, payload = {}) {
    const virtualDeckId = "deck_lora_triggers";
    const existingLoraDeck = node.chipEngine.decks.get(virtualDeckId);
    if (existingLoraDeck) {
        for (const section of existingLoraDeck.sections || []) {
            for (const card of section.cards || []) {
                node.chipEngine.cardLookup.delete(card.card_id);
            }
        }
        node.chipEngine.decks.delete(virtualDeckId);
    }
    const hasSavedVault = Boolean(payload.persisted_lora_triggers && typeof payload.persisted_lora_triggers === "object");
    node._persistedLoraTriggers = hasSavedVault
        ? clonePersistedLoraTriggers(payload.persisted_lora_triggers)
        : {};
    node._mutedRegionalBoxes = (payload.muted_regional_boxes && typeof payload.muted_regional_boxes === "object")
        ? cloneMutedRegionalBoxes(payload.muted_regional_boxes)
        : {};
    node._skipNextLoraVaultBackup = hasSavedVault;

    if (payload.virtual_lora_cards && typeof payload.virtual_lora_cards === "object") {
        let loraDeck = node.chipEngine.decks.get(virtualDeckId);
        if (!loraDeck) {
            loraDeck = {
                deck_id: virtualDeckId,
                name: "LoRA Triggers",
                tab_label: "LoRA Triggers",
                target_scopes: ["all", "lip_service"],
                sections: []
            };
            node.chipEngine.decks.set(virtualDeckId, loraDeck);
        }
        for (const [cardId, cardObj] of Object.entries(payload.virtual_lora_cards)) {
            if (!node.chipEngine.cardLookup.has(cardId)) {
                node.chipEngine.cardLookup.set(cardId, {
                    card: cardObj,
                    section: { section_id: "sec_hydrated_loras", section_label: "Loaded LoRA Triggers", mutually_exclusive: false },
                    deck_id: virtualDeckId
                });
            }
        }
    }
    if (payload.chip_state) {
        node.chipEngine.loadState(payload.chip_state);
        if (!hasSavedVault) {
            snapshotLoraTriggersToVault(node);
            node._skipNextLoraVaultBackup = true;
        }
        if (payload.chip_state.content_rating) node.contentRating = payload.chip_state.content_rating;
        if (payload.chip_state.cast_pairing) {
            node.castPairing = payload.chip_state.cast_pairing;
            node.chipEngine.castPairing = payload.chip_state.cast_pairing;
        }
        if (payload.chip_state.lead_gender) {
            node.leadGender = payload.chip_state.lead_gender;
            node.chipEngine.leadGender = payload.chip_state.lead_gender;
        }
    }
    if (payload.cast_pairing) {
        node.castPairing = payload.cast_pairing;
        if (node.chipEngine) node.chipEngine.castPairing = payload.cast_pairing;
    }
    if (payload.lead_gender) {
        node.leadGender = payload.lead_gender;
        if (node.chipEngine) node.chipEngine.leadGender = payload.lead_gender;
    }
    const validCastSizes = ["AUTO", "1", "2", "3", "4", "5", "6"];
    const rawCastSize = payload.cast_size || payload.generator_state?.cast_size || payload.chip_state?.cast_size || "AUTO";
    const normalizedCastSize = validCastSizes.includes(String(rawCastSize).toUpperCase())
        ? String(rawCastSize).toUpperCase()
        : "AUTO";
    node.castSize = normalizedCastSize;
    node._manualCastSizeLock = Boolean(payload.manual_cast_size_lock && normalizedCastSize !== "AUTO");
    if (node.generatorEngine) node.generatorEngine.castSize = normalizedCastSize;
    if (payload.active_dialect) node.activeDialect = payload.active_dialect;
    if (payload.regional_state) {
        if (node.properties?.global_actor && (!payload.regional_state.global_actor || payload.regional_state.global_actor === "none")) {
            payload.regional_state.global_actor = node.properties.global_actor;
        }
        node.regionalEngine.deserialize(payload.regional_state);
    }
    if (payload.generator_state) node.generatorEngine.deserialize(payload.generator_state);
    const posW = node.widgets?.find(w => w.name === "positive_prompt");
    if (posW && payload.positive_text !== undefined) posW.value = payload.positive_text;
    const negW = node.widgets?.find(w => w.name === "negative_prompt");
    if (negW && payload.negative_text !== undefined) negW.value = payload.negative_text;
    if (payload.shot_framing !== undefined) applySlotShotFraming(node, payload.shot_framing);
    if (payload.lens_aperture !== undefined) applySlotLensAperture(node, payload.lens_aperture);
    if (payload.cond_mode) {
        node.condMode = payload.cond_mode;
        node.updateCondModeVisibility();
    }
    node.symbiosisActive = true;
    node.chipEngine.setSymbiosis(true);
    if (payload.quality_pills) {
        node.activeQualityPills.pos = new Set(payload.quality_pills.pos || []);
        node.activeQualityPills.neg = new Set(payload.quality_pills.neg || []);
    }
    if (!node._isConfiguring && node._isHydrated) {
        node.syncLoraTriggersFromBus({ skipBackup: true });
    } else {
        node.onEngineStateSync();
    }
    node.updateTelemetryWidget();
}

