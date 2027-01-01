// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_generator_engine.js
// Status: Procedural Generator PRNG, Harmony Gating & Multi-Pool Roller
// ==========================================================================

/**
 * SSG Smart Modules - Procedural Generator Engine
 * File: ./web/js/engines/ssg_generator_engine.js
 * 
 * V4.6 Architecture
 * - Pure Procedural Decision Engine (Zero DOM footprint)
 * - Standalone Theme JSON Rolling Engine (Picks 1 Theme JSON per roll)
 * - Strict SFW / NSFW Rating Enforcement Gate
 * - Single Base Medium Sampling from Armed Pool (Exactly 1 medium sampled per roll)
 * - Live Aspect Ratio & Regional Prompt Bus Push on Queue Roll
 * - Full Theme Component Extraction (environments, wardrobe, poses_actions, lighting, fx, props)
 * - Strict Zero-Bloat Filtering: Composition, Optical Effects, Lighting Rigs, Styles, Moods, Palettes Excluded
 * - Camera Governance:
 *     Camera Framing: Exactly 1 candidate sampled to Global Box 0 (forces canvas aspect ratio update)
 *     Camera Vantage: Exactly 1 candidate sampled to Global Box 0
 *     Subject Position: Exactly 1 candidate sampled per active regional box (assigned strictly via chipEngine)
 * - LoRA Governance & 80/20 Matrix Router: Auto-assigns Character LoRAs 1-per-region, routes solo to Region 1
 * - Synchronous Actor Delegation: Caches and pulls from DNA Vault / Stunt Doubles directly
 * - Strict 1-6 Region Scoping (Protects Global Box 0 from character bleed)
 */
import { extractDialectValue, isBooruDialect } from "./ssg_lip_service_compiler.js";
import {
    computeMaxSafeCastCount,
    parseAspectRatioValue,
    resolveNativePixelBudget
} from "./ssg_regional_engine.js";

import {
    STUNT_BASELINES,
    STUNT_VARIATION_POOLS,
    CAST_SIZE_OPTIONS,
    DISTILLED_CROWD_WARNING,
    AUTO_CAST_WEIGHTS,
    DISTILLED_FAMILY_RE,
    CAMERA_BIAS_WEIGHT,
    resolveModelFamilyContext,
    getRatioCastBudget,
    max_cast_for_family,
    allowed_ratios_for_cast,
    isRatioAllowedForFamilyCast,
    extractCardAspectRatio,
    isTightFramingCard,
    stripLowerBodySegments,
    resolveEnvAnchorTags,
    isUniversalEnvCard,
    passesEnvTagGate,
    isExtremeWideShotCard,
    _isPoseCompatibleWithTightFraming,
    extractCameraBiasHints,
    matchesCameraBiasHint,
    _extractLinkedProp,
    _extractScenarioRole
} from "./ssg_generator_helpers.js";

export {
    ENV_TAG_SCHEMA,
    parseNativeResolution,
    canonicalAspectRatioLabel,
    computeBucketMaxCast,
    resolveModelFamilyContext,
    getRatioCastBuckets,
    getAvailableRatiosForFamily,
    getRatioCastBudget,
    max_cast_for_family,
    allowed_ratios_for_cast,
    isRatioAllowedForFamilyCast,
    maxCastForFamily,
    allowedRatiosForCast,
    inferEnvTags,
    resolveEnvAnchorTags,
    isUniversalEnvCard,
    filterLightingByTimeOfDay,
    passesEnvTagGate,
    isExtremeWideShotCard,
    extractCameraBiasHints,
    matchesCameraBiasHint
} from "./ssg_generator_helpers.js";

export class SSGGeneratorEngine {
    constructor(chipEngine, regionalEngine, options = {}) {
        this.chipEngine = chipEngine;
        this.regionalEngine = regionalEngine;
        this.hostNode = options.hostNode || null;
        this.onRollComplete = options.onRollComplete || (() => {});
        this.onLoraMuteUpdate = options.onLoraMuteUpdate || (() => {});
        // Engine State
        this.isArmed = false;
        this.mode = "harmony";
        this.detailLevel = "Balanced";
        this.rngMode = "Session No-Repeat";
        this.castSize = CAST_SIZE_OPTIONS.includes(String(options.castSize || "AUTO").toUpperCase())
            ? String(options.castSize || "AUTO").toUpperCase()
            : "AUTO";
        // Session History for No-Repeat Arbitration
        this.recentRollHistory = new Set();
        this.maxHistorySize = 64;
        // Locks & Exclusions
        this.lockedSections = new Set();
        this.excludedCards = new Set();
        // Per-Box Registries for Active Roll
        this.activeLoraMuteMap = new Map();
        this.selectedCharLoras = [];
        this._assignedCharLoraByBox = new Map();
        this._lastRollSeed = 1;
        this.activeRolledTheme = null;
        this.activeEnvTags = null;
        this.activeRolledEnvironment = null;
        this.activeRolledLighting = null;
        this.activeRolledFx = null;
        this.rolledStuntEntries = new Map();
        this.rolledBoxComponents = new Map();
        this.rolledAllowProp = new Map();
        this.rolledLinkedPropSlots = new Set();
        this._rolledFramingIsTight = false;
        this._activeModelContext = null;
    }
    arm() {
        this.isArmed = true;
        this.chipEngine.setGeneratorArmed(true);
    }
    disarm(hostNode = null) {
        const targetHost = hostNode || this.hostNode || null;
        this.isArmed = false;

        // 1. Clear all generator-rolled internal registries
        this.activeRolledTheme = null;
        this.activeEnvTags = null;
        this.activeRolledEnvironment = null;
        this.activeRolledLighting = null;
        this.activeRolledFx = null;
        this.rolledBoxComponents.clear();
        this.rolledStuntEntries.clear();
        this.rolledAllowProp.clear();
        this.rolledLinkedPropSlots.clear();
        this._rolledFramingIsTight = false;
        this.activeLoraMuteMap.clear();
        this.selectedCharLoras = [];
        this._assignedCharLoraByBox.clear();
        this._activeModelContext = null;
        this.onLoraMuteUpdate(this.activeLoraMuteMap);

        // 2. Clear rolled theme & rolled chips on chipEngine (WITHOUT touching deck_lora_triggers)
        if (this.chipEngine) {
            this.chipEngine.generatorArmed = false;
            this.chipEngine.setRolledTheme?.(null, null);
            this.chipEngine.setRolledMedium?.(null);
            this.chipEngine.setRolledFraming?.(null);
            this.chipEngine.setRolledShotFraming?.(null);
            this.chipEngine.setRolledVantage?.(null);
            this.chipEngine.setRolledLens?.(null);

            for (const cId of Array.from(this.chipEngine.rolledCards || [])) {
                if (String(cId).startsWith("card_lora_")) continue;
                this.chipEngine.selections.delete(cId);
                this.chipEngine.rolledCards.delete(cId);
            }
        }

        // 3. Purge generator-spawned regional boxes & auto-assigned actors (preserve manual work)
        this.regionalEngine?.clearAutoRolledState?.();
        if (this.regionalEngine?.isAutoGlobalActor) {
            this.regionalEngine.globalActor = "none";
            this.regionalEngine.globalDnaPayload = null;
            this.regionalEngine.isAutoGlobalActor = false;
            if (targetHost?.properties) {
                targetHost.properties.global_actor = "none";
            }
        }

        // 4. Clear stale cached preview strings on hostNode
        if (targetHost) {
            targetHost._liveExecutedPositive = null;
            targetHost._liveExecutedNegative = null;
            targetHost._liveExecutedRegionalPrompts = {};
            targetHost.lastExpressionIntent = "";
            targetHost._lastRolledFramingLabel = null;
            targetHost._lastRolledShotFramingLabel = null;
            targetHost._lastRolledVantageLabel = null;
            targetHost._lastRolledLensLabel = null;
            targetHost._lastRolledMediumId = null;
        }

        this.chipEngine?.setGeneratorArmed(false);
    }
    toggleArmed(hostNode = null) {
        if (this.isArmed) {
            this.disarm(hostNode);
        } else {
            this.arm();
        }
        return this.isArmed;
    }
    toggleMode() {
        this.mode = (this.mode === "harmony") ? "chaos" : "harmony";
        return this.mode;
    }
    getRolledStuntPrompt(boxIdx, dialectKey = "STANDARD") {
        const entry = this.rolledStuntEntries.get(boxIdx);
        if (!entry) return "";
        return isBooruDialect(dialectKey) ? entry.booru : entry.prose;
    }
    getRolledThemeSceneComponents(dialectKey = "STANDARD") {
        return {
            environment: extractDialectValue(this.activeRolledEnvironment, dialectKey),
            lighting: extractDialectValue(this.activeRolledLighting, dialectKey),
            fx: extractDialectValue(this.activeRolledFx, dialectKey),
            envTags: this.activeEnvTags || null
        };
    }
    getRolledBoxComponents(boxIdx, dialectKey = "STANDARD") {
        const raw = this.rolledBoxComponents.get(boxIdx);
        if (!raw) return null;
        let wardrobe = extractDialectValue(raw.wardrobe, dialectKey);
        const prop = raw.allowProp === false ? "" : extractDialectValue(raw.prop, dialectKey);
        if (this.mode === "harmony" && this._rolledFramingIsTight && isUniversalEnvCard(raw.wardrobe)) {
            wardrobe = stripLowerBodySegments(wardrobe);
        }
        return {
            pose: extractDialectValue(raw.pose, dialectKey),
            wardrobe,
            prop,
            allowProp: raw.allowProp !== false,
            hasLinkedProp: Boolean(raw.hasLinkedProp)
        };
    }
    _rollWeightedAutoCastSize() {
        const r = Math.random();
        let acc = 0;
        for (const item of AUTO_CAST_WEIGHTS) {
            acc += item.weight;
            if (r <= acc) return item.count;
        }
        return 2;
    }
    _isDistilledModelActive(hostNode = null) {
        const targetHost = hostNode || this.hostNode || null;
        const win = _getWindowRef();
        const lane = targetHost?.lane !== undefined ? targetHost.lane : 1;
        const modelCh = win?.SSG_BUS?.channels?.[lane]?.model || {};
        const familyKey = String(
            modelCh.family_key ||
            targetHost?.family_key ||
            targetHost?.upstreamFamily ||
            ""
        ).toLowerCase().trim();
        if (DISTILLED_FAMILY_RE.test(familyKey)) {
            return true;
        }
        const spec = modelCh.spec || win?.SSG_TAXONOMY_CACHE?.[familyKey] || targetHost?.modelSpec || null;
        const baseSteps = Number(
            modelCh.baseline_steps ??
            spec?.baseline_steps ??
            NaN
        );
        if (Number.isFinite(baseSteps) && baseSteps > 0 && baseSteps <= 12) {
            return true;
        }
        return false;
    }
    _emitDistilledCrowdWarning(hostNode = null) {
        const targetHost = hostNode || this.hostNode || null;
        const win = _getWindowRef();
        this.lastStatusWarning = DISTILLED_CROWD_WARNING;
        if (targetHost) {
            targetHost._distilledCrowdWarning = DISTILLED_CROWD_WARNING;
        }
        console.warn(`[SSG Generator] ${DISTILLED_CROWD_WARNING}`);
        try {
            if (win?.app?.extensionManager?.toast?.add) {
                win.app.extensionManager.toast.add({
                    severity: "warn",
                    summary: "SSG Generator",
                    detail: DISTILLED_CROWD_WARNING,
                    life: 5000
                });
            }
        } catch (_) {}
    }
    _inferLoraGender(loraItem) {
        if (!loraItem || typeof loraItem !== "object") return null;
        const provG = String(loraItem.provenance?.gender || loraItem.gender || "").toLowerCase().trim();
        if (provG === "female" || provG === "male") return provG;
        const text = `${loraItem.name || ""} ${(loraItem.selected_triggers || loraItem.triggers || []).join(" ")}`.toLowerCase();
        if (/\b(1girl|female|woman|waifu)\b/.test(text)) return "female";
        if (/\b(1boy|male|man|husbando)\b/.test(text)) return "male";
        return null;
    }
    _buildStuntDoubleVariant(stuntKey, occurrenceIdx, castCount, poolState) {
        const isMale = stuntKey === "stunt_male";
        const base = STUNT_BASELINES[stuntKey] || STUNT_BASELINES.stunt_female;

        if (occurrenceIdx <= 1) {
            return {
                booru: castCount > 1 ? base.booru_group : base.booru_solo,
                prose: base.prose
            };
        }

        const drawUnique = (key, sourceArr) => {
            if (!poolState[key] || poolState[key].length === 0) {
                poolState[key] = this._shuffle([...sourceArr]);
            }
            return poolState[key].pop();
        };

        const hairColor = drawUnique("hairColors", STUNT_VARIATION_POOLS.hairColors);
        const hairCut = drawUnique(
            isMale ? "hairCutsMale" : "hairCutsFemale",
            isMale ? STUNT_VARIATION_POOLS.hairCutsMale : STUNT_VARIATION_POOLS.hairCutsFemale
        );
        const eyeColor = drawUnique("eyeColors", STUNT_VARIATION_POOLS.eyeColors);
        const feature = drawUnique("features", STUNT_VARIATION_POOLS.features);

        const subjectBooru = isMale ? "1boy" : "1girl";
        const subjectProse = isMale ? "young man" : "young woman";
        const hairPhrase = `${hairColor} ${hairCut}`;

        // Token order & phrasing jitter per duplicate slot (2, 3, 4+)
        const slotVariant = (occurrenceIdx - 2) % 3;
        if (slotVariant === 0) {
            return {
                booru: `${subjectBooru}, ${hairColor} hair, ${hairCut}, ${eyeColor}, ${feature}, distinct face`,
                prose: `a ${subjectProse} with ${hairPhrase}, ${eyeColor}, and ${feature}`
            };
        }
        if (slotVariant === 1) {
            return {
                booru: `${subjectBooru}, ${feature}, ${eyeColor}, ${hairCut}, ${hairColor} hair, expressive face`,
                prose: `a ${subjectProse} featuring ${eyeColor}, ${hairPhrase}, and ${feature}`
            };
        }
        return {
            booru: `${subjectBooru}, ${eyeColor}, ${hairColor} hair, ${feature}, ${hairCut}, confident expression`,
            prose: `another distinct ${subjectProse} distinguished by ${eyeColor}, ${feature}, and ${hairPhrase}`
        };
    }
    getAssignedCharLoraForBox(boxIdx) {
        return this._assignedCharLoraByBox?.get(boxIdx) || null;
    }
    roll(loraStack = [], hostNode = null, options = {}) {
        if (!this.isArmed) return null;
        if (this.rngMode !== "Pure Random") {
            this.rngMode = "Session No-Repeat";
        }

        // Clean slate purge for fresh seed roll
        this._lastRollSeed = (typeof options?.seed === "number" && Number.isFinite(options.seed))
            ? Math.trunc(options.seed)
            : (Math.floor(Math.random() * 1e9) + 1);
        this.activeLoraMuteMap = new Map();
        this.selectedCharLoras = [];
        this._assignedCharLoraByBox = new Map();
        this.activeRolledTheme = null;
        this.activeEnvTags = null;
        this.activeRolledEnvironment = null;
        this.activeRolledLighting = null;
        this.activeRolledFx = null;
        this.rolledStuntEntries = new Map();
        this.rolledBoxComponents = new Map();
        this.rolledAllowProp = new Map();
        this.rolledLinkedPropSlots = new Set();
        this._rolledFramingIsTight = false;

        if (this.chipEngine) {
            if (this.chipEngine.rolledCards instanceof Set) {
                this.chipEngine.rolledCards.clear();
            }
            if (typeof this.chipEngine.setRolledTheme === "function") {
                this.chipEngine.setRolledTheme(null, null);
            }
            if (typeof this.chipEngine.setRolledMedium === "function") {
                this.chipEngine.setRolledMedium(null);
            }
            if (typeof this.chipEngine.setRolledFraming === "function") {
                this.chipEngine.setRolledFraming(null);
            }
            if (typeof this.chipEngine.setRolledShotFraming === "function") {
                this.chipEngine.setRolledShotFraming(null);
            }
            if (typeof this.chipEngine.setRolledVantage === "function") {
                this.chipEngine.setRolledVantage(null);
            }
            if (typeof this.chipEngine.setRolledLens === "function") {
                this.chipEngine.setRolledLens(null);
            }
        }

        if (hostNode) {
            hostNode.lastExpressionIntent = "";
            hostNode._liveExecutedPositive = null;
            hostNode._liveExecutedNegative = null;
            hostNode._liveExecutedRegionalPrompts = {};
            hostNode._lastRolledFramingLabel = null;
            hostNode._lastRolledShotFramingLabel = null;
            hostNode._lastRolledVantageLabel = null;
            hostNode._lastRolledLensLabel = null;
            hostNode._lastRolledMediumId = null;
        }

        this._clearUnlockedSelections();
        
        // Parse LoRAs upstream: separate Global vs. Regional Character LoRAs and prioritize
        // explicit classification & regional stack membership before type/filename heuristics
        const charLoras = [];
        const regionalCharLoras = [];
        const globalCharLoras = [];
        const styleLoras = [];
        const seenLoraKeys = new Set();
        const combinedStack = [];

        let regionalPushSeq = 0;
        const pushUniqueLora = (item, fromRegional = false) => {
            if (!item || typeof item !== "object") return;
            if (item.bypass === true || item.enabled === false) return;
            const fileKey = String(item.file || item.name || "").toLowerCase().trim();
            if (!fileKey) return;
            const key = fromRegional
                ? (item.id ? `reg::${String(item.id).trim()}` : `reg::${fileKey}::${regionalPushSeq++}`)
                : `glob::${fileKey}`;
            if (seenLoraKeys.has(key)) return;
            seenLoraKeys.add(key);
            combinedStack.push(fromRegional ? Object.assign({}, item, { _from_regional_stack: true }) : item);
        };

        if (Array.isArray(loraStack)) {
            loraStack.forEach(item => pushUniqueLora(item, Boolean(item?._from_regional_stack)));
        }
        if (hostNode) {
            const win = _getWindowRef();
            const lane = hostNode.lane !== undefined ? hostNode.lane : 1;
            const loraChannel = win?.SSG_BUS?.channels?.[lane]?.loras;
            if (Array.isArray(loraChannel?.regional_stack)) {
                loraChannel.regional_stack.forEach(item => pushUniqueLora(item, true));
            }
            if (Array.isArray(loraChannel?.stack)) {
                loraChannel.stack.forEach(item => pushUniqueLora(item, false));
            }
        }

        const pushCharLora = (item, isFromRegional) => {
            charLoras.push(item);
            if (isFromRegional) regionalCharLoras.push(item);
            else globalCharLoras.push(item);
        };

        combinedStack.forEach(item => {
            const rawClass = String(item.classification || "").trim();
            const clsLower = rawClass.toLowerCase();
            const isFromRegional = Boolean(
                item._from_regional_stack ||
                (typeof item.target_box === "number" && item.target_box >= 1)
            );

            // 1. Explicit non-character classifications never enter charLoras
            //    (Regional non-character LoRAs are skipped/ignored for the armed cast roll.)
            if (
                clsLower === "detail/concept" ||
                clsLower === "attire/clothing" ||
                clsLower === "style/aesthetic" ||
                clsLower === "style"
            ) {
                if (!isFromRegional) {
                    styleLoras.push(item);
                }
                return;
            }
            // 2. Explicit character classifications enter charLoras (preserving regional vs. global origin)
            if (
                clsLower === "subject/character" ||
                clsLower === "character" ||
                clsLower === "subject"
            ) {
                pushCharLora(item, isFromRegional);
                return;
            }
            // Any other explicit non-empty classification (excluding missing/"none") is treated as non-character
            if (clsLower && clsLower !== "none" && clsLower !== "unknown" && clsLower !== "unclassified") {
                if (!isFromRegional) {
                    styleLoras.push(item);
                }
                return;
            }

            // 3. Fallback to item.type & filename heuristics only when classification is missing
            const name = (item.name || "").toLowerCase();
            const type = (item.type || "").toLowerCase();
            if (type === "style" || /style|aesthetic|art|concept|detail|lighting|realism|photo/.test(name)) {
                if (!isFromRegional) {
                    styleLoras.push(item);
                }
            } else if (type === "character" || /char|character|waifu|girl|boy|person|cosplay/.test(name)) {
                pushCharLora(item, isFromRegional);
            }
        });

        // Locked Top-Down Pipeline Order (Phase 2A):
        // 1. Model Family Check -> 2. Cast Count Roll -> 3. Allowed Aspect Ratios ->
        // 4. Theme -> 5. Independent Camera Axes -> 6. Base Medium -> 7. Stage Geometry
        const modelContext = this._executeStep1ModelFamilyCheck(hostNode);
        const castCount = this._executeTier1Cast(charLoras, hostNode, { globalCharLoras, regionalCharLoras }, modelContext);
        this._executeTierLoraDistribution(charLoras, styleLoras);
        const aspectResult = this._executeStep3AspectRatio(castCount, hostNode, modelContext);
        this._executeTierTheme(castCount, hostNode);
        this._executeTier3Camera(castCount, hostNode);
        this._executeTier4BaseMedium(hostNode);
        this._applyGeneratorStageGeometry(castCount, hostNode, modelContext, aspectResult?.chosenAspectRatio || null);

        this.chipEngine?.enforceGlobalCanvasSingleSelection?.();
        const exportedState = this.chipEngine.serializeState();
        this.onRollComplete(exportedState);
        return exportedState;
    }
    _executeStep1ModelFamilyCheck(hostNode = null) {
        const targetHost = hostNode || this.hostNode || null;
        const ctx = resolveModelFamilyContext(targetHost);
        this._activeModelContext = ctx;
        return ctx;
    }
    _applyGeneratorStageGeometry(castCount, hostNode = null, modelContext = null, chosenAspectRatio = null) {
        if (!this.regionalEngine || !this.regionalEngine.boxes || this.regionalEngine.boxes.size === 0) return null;
        if (typeof this.regionalEngine.applyGeneratorStageGeometry !== "function") return null;
        const targetHost = hostNode || this.hostNode || null;
        const ctx = modelContext || this._activeModelContext || resolveModelFamilyContext(targetHost);
        const aspectRatio = chosenAspectRatio || this.regionalEngine.aspectRatio || "1:1";
        const matchedBucket = ctx?.hasFamilyMetadata ? getRatioCastBudget(ctx, aspectRatio) : null;
        const nativePixels = matchedBucket?.pixels || ctx?.nativePixels || resolveNativePixelBudget(targetHost);
        return this.regionalEngine.applyGeneratorStageGeometry({
            seed: this._lastRollSeed || 1,
            aspectRatio,
            nativePixels,
            charLorasByBox: this._assignedCharLoraByBox,
            dnaVault: Array.isArray(this.chipEngine?.dnaVault) ? this.chipEngine.dnaVault : [],
            rolledStuntEntries: this.rolledStuntEntries,
            respectManualGeometry: true,
            assignDefaultPlanes: true
        });
    }
    _clearUnlockedSelections() {
        const userExclusiveDomains = [
            "composition", "optical", "optical_effects", "lens", "lighting", "lighting_rigs",
            "style", "art", "art_style", "artistic_styles", "mood", "moods",
            "atmospheric_mood", "palette", "palettes", "color", "color_palettes"
        ];
        for (const [deckId, deck] of this.chipEngine.decks.entries()) {
            if (deckId === "deck_lora_triggers") {
                continue;
            }
            for (const section of deck.sections || []) {
                const secId = (section.section_id || "").toLowerCase();
                const secLabel = (section.section_label || "").toLowerCase();
                // Protect base mediums, camera framing, vantage, and lens & aperture from being purged on roll
                if (
                    secId.includes("medium") ||
                    secId.includes("framing") ||
                    secId.includes("vantage") ||
                    secId.includes("lens") ||
                    secId.includes("aperture") ||
                    secId.includes("canvas")
                ) {
                    continue;
                }
                const isExcludedDomain = userExclusiveDomains.some(d => secId.includes(d) || secLabel.includes(d));
                if (isExcludedDomain) {
                    continue;
                }
                if (!this.lockedSections.has(section.section_id)) {
                    this.chipEngine.clearSection(deckId, section.section_id, "ALL");
                }
            }
        }
    }
    _resolveGlobalDnaGender(rawGlobalActor = "") {
        const normalizeSex = (val) => {
            const s = String(val || "").toLowerCase().trim();
            if (s === "male" || s === "boy" || s === "man") return "male";
            if (s === "female" || s === "girl" || s === "woman") return "female";
            return null;
        };
        const payload = this.regionalEngine?.globalDnaPayload;
        if (payload && typeof payload === "object") {
            const direct = normalizeSex(
                payload.dna?.biological_sex ||
                payload.dna?.gender ||
                payload.biological_sex ||
                payload.gender ||
                payload.sex
            );
            if (direct) return direct;
        }
        const actorStr = String(rawGlobalActor || this.regionalEngine?.globalActor || "").trim();
        if (actorStr.startsWith("dna:")) {
            const dnaKey = actorStr.slice(4).trim().toLowerCase();
            if (dnaKey && dnaKey !== "custom") {
                const match = (this.chipEngine?.dnaVault || []).find(
                    d => String(d?.id || "").toLowerCase() === dnaKey || String(d?.name || "").toLowerCase() === dnaKey
                );
                if (match) {
                    const vaultSex = normalizeSex(
                        match.dna?.biological_sex ||
                        match.dna?.gender ||
                        match.biological_sex ||
                        match.gender ||
                        match.sex
                    );
                    if (vaultSex) return vaultSex;
                }
            }
        }
        return null;
    }
    _executeTier1Cast(charLoras = [], hostNode = null, loraGroups = null, modelContext = null) {
        const regionalCharLoras = Array.isArray(loraGroups?.regionalCharLoras)
            ? loraGroups.regionalCharLoras
            : charLoras.filter(item => Boolean(item?._from_regional_stack || (typeof item?.target_box === "number" && item.target_box >= 1)));
        const globalCharLoras = Array.isArray(loraGroups?.globalCharLoras)
            ? loraGroups.globalCharLoras
            : charLoras.filter(item => !regionalCharLoras.includes(item));
        const hasGlobalCharOnly = (regionalCharLoras.length === 0 && globalCharLoras.length > 0);

        const rawGlobalActor = String(this.regionalEngine?.globalActor || hostNode?.properties?.global_actor || "none").trim();
        const hasManualGlobalDna = Boolean(
            !hasGlobalCharOnly &&
            !this.regionalEngine?.isAutoGlobalActor &&
            (this.regionalEngine?.globalDnaPayload || rawGlobalActor.startsWith("dna:"))
        );
        const isGlobalSoloLock = hasGlobalCharOnly || hasManualGlobalDna;

        const rawMode = String(hostNode?.castSize || this.castSize || "1").toUpperCase();
        const castMode = isGlobalSoloLock
            ? "1"
            : (CAST_SIZE_OPTIONS.includes(rawMode) ? rawMode : "1");
        this.castSize = castMode;
        if (isGlobalSoloLock && hostNode) {
            hostNode.castSize = "1";
        }

        const ctx = modelContext || this._activeModelContext || resolveModelFamilyContext(hostNode || this.hostNode || null);
        const isDistilledActive = Boolean(ctx?.isDistilled || this._isDistilledModelActive(hostNode));
        const familyMaxCast = ctx?.hasFamilyMetadata
            ? Math.max(1, max_cast_for_family(ctx))
            : (isDistilledActive ? 2 : 6);

        let requestedManualCast = null;
        let targetBoxCount;
        if (isGlobalSoloLock) {
            targetBoxCount = 1;
        } else if (castMode === "AUTO") {
            if (isDistilledActive) {
                const rolledAutoN = Math.random() < 0.45 ? 1 : 2;
                targetBoxCount = Math.min(2, Math.max(rolledAutoN, Math.min(2, regionalCharLoras.length)));
            } else {
                const rolledAutoN = this._rollWeightedAutoCastSize();
                targetBoxCount = Math.max(rolledAutoN, Math.min(4, regionalCharLoras.length));
            }
            if (ctx?.hasFamilyMetadata) {
                targetBoxCount = Math.min(targetBoxCount, familyMaxCast);
            } else {
                const safeCastCheck = computeMaxSafeCastCount(
                    this.regionalEngine?.aspectRatio || "1:1",
                    hostNode || this.hostNode || null,
                    4
                );
                const autoSafeCeiling = Math.max(1, safeCastCheck.maxSafeCast || 1);
                targetBoxCount = Math.min(targetBoxCount, familyMaxCast, autoSafeCeiling);
            }
        } else {
            requestedManualCast = Math.max(1, Math.min(6, parseInt(castMode, 10) || 1));
            targetBoxCount = Math.min(requestedManualCast, familyMaxCast);
        }

        const existingBoxes = this.regionalEngine?.boxes ? Array.from(this.regionalEngine.boxes.values()) : [];
        const hasManualBoxes = !isGlobalSoloLock && existingBoxes.some(
            b => b.isManualGeometry || (b.user_prompt && b.user_prompt.trim()) || (b.actor && b.actor !== "none" && b.actor !== "auto" && !b.isAutoActor)
        );

        const effectiveRegionalCount = Math.max(targetBoxCount, requestedManualCast || 0, hasManualBoxes ? existingBoxes.length : 0);
        if (isDistilledActive && effectiveRegionalCount >= 3) {
            this._emitDistilledCrowdWarning(hostNode);
        } else {
            this.lastStatusWarning = null;
            if (hostNode) hostNode._distilledCrowdWarning = null;
        }

        const activePoolForCast = hasGlobalCharOnly ? globalCharLoras : regionalCharLoras;

        if (targetBoxCount === 1 && !hasManualBoxes) {
            this.regionalEngine?.clearAllBoxes?.();
            const pickedLoras = activePoolForCast.length > 1
                ? (hasGlobalCharOnly ? [...activePoolForCast] : this._shuffle([...activePoolForCast]).slice(0, 1))
                : [...activePoolForCast];
            this.selectedCharLoras = pickedLoras;

            const lockedGenders = new Map();
            if (pickedLoras.length > 0) {
                const loraG = this._inferLoraGender(pickedLoras[0]);
                if (loraG) lockedGenders.set(1, loraG);
            }
            const pairingMode = hostNode?.castPairing || this.chipEngine?.castPairing || "Auto/Any";
            const targetGender = this._resolvePairingGendersForSlots(1, lockedGenders, pairingMode).get(1) || "female";

            if (hasManualGlobalDna && pickedLoras.length === 0) {
                const lockedDnaGender = this._resolveGlobalDnaGender(rawGlobalActor);
                this._soloTargetGender = lockedDnaGender || targetGender;
                if (this.regionalEngine) {
                    if (!this.regionalEngine.globalActor || this.regionalEngine.globalActor === "none") {
                        this.regionalEngine.globalActor = rawGlobalActor.startsWith("dna:") ? rawGlobalActor : "dna:custom";
                    }
                    this.regionalEngine.isAutoGlobalActor = false;
                }
                if (hostNode) {
                    hostNode.properties = hostNode.properties || {};
                    hostNode.properties.global_actor = this.regionalEngine?.globalActor || rawGlobalActor;
                }
                if (typeof this.regionalEngine?._updatePromptBarState === "function") {
                    this.regionalEngine._updatePromptBarState();
                }
                return targetBoxCount;
            }

            this._soloTargetGender = targetGender;

            let rolledGlobalActor = "none";
            if (pickedLoras.length > 0) {
                rolledGlobalActor = "none";
            } else {
                const dnaVault = Array.isArray(this.chipEngine?.dnaVault) ? [...this.chipEngine.dnaVault] : [];
                const eligibleDna = dnaVault.filter(d => {
                    if (!d || !d.id) return false;
                    const g = String(d.dna?.biological_sex || d.gender || d.sex || "").toLowerCase().trim();
                    if (!g) return pairingMode === "Auto/Any";
                    return g === targetGender;
                });
                if (eligibleDna.length > 0) {
                    const chosenDna = eligibleDna[Math.floor(Math.random() * eligibleDna.length)];
                    rolledGlobalActor = `dna:${chosenDna.id}`;
                } else {
                    const stuntKey = targetGender === "male" ? "stunt_male" : "stunt_female";
                    rolledGlobalActor = stuntKey;
                    this.rolledStuntEntries.set(0, this._buildStuntDoubleVariant(stuntKey, 1, 1, {}));
                }
            }

            this.regionalEngine.globalActor = rolledGlobalActor;
            this.regionalEngine.globalDnaPayload = null;
            this.regionalEngine.isAutoGlobalActor = (rolledGlobalActor !== "none");
            if (hostNode) {
                hostNode.properties = hostNode.properties || {};
                hostNode.properties.global_actor = rolledGlobalActor;
            }
            if (typeof this.regionalEngine._updatePromptBarState === "function") {
                this.regionalEngine._updatePromptBarState();
            }
            return targetBoxCount;
        }

        if (this.regionalEngine?.isAutoGlobalActor) {
            this.regionalEngine.globalActor = "none";
            this.regionalEngine.globalDnaPayload = null;
            this.regionalEngine.isAutoGlobalActor = false;
            if (hostNode?.properties) {
                hostNode.properties.global_actor = "none";
            }
        }

        const currentRegionCount = this.regionalEngine.boxes ? this.regionalEngine.boxes.size : 0;
        if (currentRegionCount !== targetBoxCount) {
            this.regionalEngine.spawnFromCast(targetBoxCount);
        }

        this._assignActorsWaterfall(targetBoxCount, regionalCharLoras, hostNode);
        return targetBoxCount;
    }
    _resolvePairingGendersForSlots(targetBoxCount, lockedGenders, pairingMode = "Auto/Any") {
        const resolved = new Map(lockedGenders || []);
        const mode = String(pairingMode || "Auto/Any").trim();

        if (mode === "Yuri") {
            for (let i = 1; i <= targetBoxCount; i++) if (!resolved.has(i)) resolved.set(i, "female");
            return resolved;
        }
        if (mode === "BL") {
            for (let i = 1; i <= targetBoxCount; i++) if (!resolved.has(i)) resolved.set(i, "male");
            return resolved;
        }
        if (mode === "Hetero") {
            let femaleCount = 0;
            let maleCount = 0;
            for (let i = 1; i <= targetBoxCount; i++) {
                const g = resolved.get(i);
                if (g === "female") femaleCount++;
                else if (g === "male") maleCount++;
            }
            for (let i = 1; i <= targetBoxCount; i++) {
                if (!resolved.has(i)) {
                    let pick;
                    if (femaleCount < maleCount) {
                        pick = "female";
                    } else if (maleCount < femaleCount) {
                        pick = "male";
                    } else {
                        pick = Math.random() < 0.5 ? "female" : "male";
                    }
                    resolved.set(i, pick);
                    if (pick === "female") femaleCount++;
                    else maleCount++;
                }
            }
            return resolved;
        }
        for (let i = 1; i <= targetBoxCount; i++) {
            if (!resolved.has(i)) resolved.set(i, Math.random() < 0.5 ? "female" : "male");
        }
        return resolved;
    }
    _assignActorsWaterfall(targetBoxCount, charLoras = [], hostNode = null) {
        if (!this.regionalEngine.boxes || targetBoxCount === 0) return;

        // Priority 1: Loaded Character LoRAs (sample without replacement when charLoras > N)
        const pickedLoras = charLoras.length > targetBoxCount
            ? this._shuffle([...charLoras]).slice(0, targetBoxCount)
            : [...charLoras];
        this.selectedCharLoras = pickedLoras;

        const lockedGenders = new Map();
        const manualActorSlots = new Set();

        for (let i = 1; i <= targetBoxCount; i++) {
            const box = this.regionalEngine.boxes.get(i);
            if (!box) continue;
            const isManual = Boolean(box.actor && box.actor !== "none" && box.actor !== "auto" && !box.isAutoActor);
            if (isManual) {
                manualActorSlots.add(i);
                if (box.actor === "female" || box.actor === "stunt_female") lockedGenders.set(i, "female");
                else if (box.actor === "male" || box.actor === "stunt_male") lockedGenders.set(i, "male");
                else if (box.gender === "female" || box.gender === "male") lockedGenders.set(i, box.gender);
            } else if (i <= pickedLoras.length) {
                const loraG = this._inferLoraGender(pickedLoras[i - 1]);
                if (loraG) lockedGenders.set(i, loraG);
            }
        }

        const pairingMode = hostNode?.castPairing || this.chipEngine?.castPairing || "Auto/Any";
        const slotGenders = this._resolvePairingGendersForSlots(targetBoxCount, lockedGenders, pairingMode);
        const dnaVault = Array.isArray(this.chipEngine?.dnaVault) ? [...this.chipEngine.dnaVault] : [];
        const usedDnaIds = new Set();
        const stuntCounts = { stunt_male: 0, stunt_female: 0 };
        const stuntPoolState = {};

        for (let i = 1; i <= targetBoxCount; i++) {
            const box = this.regionalEngine.boxes.get(i);
            if (!box) continue;
            const targetGender = slotGenders.get(i) || "female";
            box.gender = targetGender;

            if (manualActorSlots.has(i)) {
                if (box.actor === "stunt_male" || box.actor === "stunt_female") {
                    stuntCounts[box.actor] = (stuntCounts[box.actor] || 0) + 1;
                    this.rolledStuntEntries.set(i, this._buildStuntDoubleVariant(box.actor, stuntCounts[box.actor], targetBoxCount, stuntPoolState));
                }
                continue;
            }

            if (i <= pickedLoras.length) {
                box.actor = "none";
                box.dna_payload = null;
                box.isAutoActor = true;
                this._assignedCharLoraByBox.set(i, pickedLoras[i - 1]);
            } else {
                // Priority 2: Build-a-Bae DNA Vault (filtered by Pairing, sampled without replacement)
                const eligibleDna = dnaVault.filter(d => {
                    if (!d || !d.id || usedDnaIds.has(d.id)) return false;
                    const g = String(d.gender || d.sex || "").toLowerCase().trim();
                    if (!g) return pairingMode === "Auto/Any";
                    return g === targetGender;
                });

                if (eligibleDna.length > 0) {
                    const chosenDna = eligibleDna[Math.floor(Math.random() * eligibleDna.length)];
                    usedDnaIds.add(chosenDna.id);
                    box.actor = `dna:${chosenDna.id}`;
                    box.dna_payload = null;
                    box.isAutoActor = true;
                } else {
                    // Priority 3: Stunt Double with Anti-Clone Variation
                    const stuntKey = targetGender === "male" ? "stunt_male" : "stunt_female";
                    box.actor = stuntKey;
                    box.dna_payload = null;
                    box.isAutoActor = true;
                    stuntCounts[stuntKey] = (stuntCounts[stuntKey] || 0) + 1;
                    this.rolledStuntEntries.set(i, this._buildStuntDoubleVariant(stuntKey, stuntCounts[stuntKey], targetBoxCount, stuntPoolState));
                }
            }
            if (typeof this.regionalEngine._updateBoxPillDOM === "function") {
                this.regionalEngine._updateBoxPillDOM(i, "actor", box.actor);
            }
        }
        if (typeof this.regionalEngine._updatePromptBarState === "function") {
            this.regionalEngine._updatePromptBarState();
        }
    }
    _executeTierLoraDistribution(charLoras = [], styleLoras = []) {
        this.activeLoraMuteMap.clear();
        const pickedSet = new Set((this.selectedCharLoras || []).map(l => String(l?.file || l?.name || "").toLowerCase().trim()));
        charLoras.forEach(lora => {
            const key = String(lora?.file || lora?.name || "").toLowerCase().trim();
            const isPicked = pickedSet.size > 0 ? pickedSet.has(key) : true;
            this.activeLoraMuteMap.set(lora.name, !isPicked);
        });
        styleLoras.forEach(lora => {
            this.activeLoraMuteMap.set(lora.name, false);
        });
        this.onLoraMuteUpdate(this.activeLoraMuteMap);
    }
    _filterPoolByEnvGate(pool = [], { optional = false, envTags = null, mode = null } = {}) {
        const list = Array.isArray(pool) ? pool.filter(Boolean) : [];
        if (list.length === 0) return [];
        const effMode = String(mode || this.mode || "harmony").toLowerCase().trim();
        if (effMode === "chaos") return list;
        const anchor = envTags || this.activeEnvTags;
        const gated = list.filter(card => passesEnvTagGate(card, anchor, effMode));
        if (gated.length > 0) return gated;
        if (optional) return [];
        return list.filter(isUniversalEnvCard);
    }
    _pickThemePoolItem(pool = [], historyPrefix = "") {
        if (!Array.isArray(pool) || pool.length === 0) return null;
        let candidates = pool;
        if (this.rngMode === "Session No-Repeat" && pool.length > 1 && historyPrefix) {
            const unvisited = pool.filter((item, idx) => {
                const key = (item && typeof item === "object")
                    ? (item.id || item.card_id || item.label || String(idx))
                    : String(item);
                return !this.recentRollHistory.has(`${historyPrefix}_${key}`);
            });
            if (unvisited.length > 0) candidates = unvisited;
        }
        const chosen = candidates[Math.floor(Math.random() * candidates.length)];
        if (this.rngMode === "Session No-Repeat" && historyPrefix && chosen) {
            const key = (chosen && typeof chosen === "object")
                ? (chosen.id || chosen.card_id || chosen.label || "")
                : String(chosen);
            if (key) this._recordHistory(`${historyPrefix}_${key}`);
        }
        return chosen;
    }
    _resolveLinkedPropValue(rawLinkedProp, rawPropPool = []) {
        if (!rawLinkedProp) return null;
        if (typeof rawLinkedProp === "string") {
            const key = rawLinkedProp.trim();
            if (!key) return null;
            const match = (Array.isArray(rawPropPool) ? rawPropPool : []).find(
                p => p && typeof p === "object" && (p.id === key || p.card_id === key)
            );
            return match || key;
        }
        return rawLinkedProp;
    }
    _resolveScenarioPoolForTheme(activeTheme, castCount, slotCount) {
        let scList = null;
        const v2Key = String(Math.min(Math.max(1, Number(castCount) || 1), 4));
        const envSc = this.activeRolledEnvironment?.scenarios;
        if (envSc && Array.isArray(envSc[v2Key]) && envSc[v2Key].length > 0) {
            scList = envSc[v2Key];
        } else if (envSc && typeof envSc === "object") {
            for (const k of ["4", "3", "2", "1"]) {
                if (Number(k) <= Math.max(1, Number(castCount) || 1) && Array.isArray(envSc[k]) && envSc[k].length > 0) {
                    scList = envSc[k];
                    break;
                }
            }
        }
        if (!scList && Array.isArray(activeTheme?.environments)) {
            for (const env of activeTheme.environments) {
                if (env?.scenarios && Array.isArray(env.scenarios[v2Key]) && env.scenarios[v2Key].length > 0) {
                    scList = env.scenarios[v2Key];
                    break;
                }
            }
        }
        if (!scList) return [];

        const effMode = String(this.mode || "harmony").toLowerCase().trim();
        if (effMode === "chaos") return scList.filter(Boolean);

        const anchor = this.activeEnvTags;
        const count = Math.max(1, slotCount);
        const scenarioPassesEnv = (sc) => {
            if (!passesEnvTagGate(sc, anchor, effMode)) return false;
            for (let i = 0; i < count; i++) {
                const r = _extractScenarioRole(sc, i);
                if (r && r !== sc && !passesEnvTagGate(r, anchor, effMode)) return false;
            }
            return true;
        };
        const scenarioIsUniversal = (sc) => {
            if (!isUniversalEnvCard(sc)) return false;
            for (let i = 0; i < count; i++) {
                const r = _extractScenarioRole(sc, i);
                if (r && r !== sc && !isUniversalEnvCard(r)) return false;
            }
            return true;
        };

        let eligible = scList.filter(sc => sc && scenarioPassesEnv(sc));
        if (eligible.length === 0) {
            eligible = scList.filter(sc => sc && scenarioIsUniversal(sc));
        }
        if (eligible.length > 0 && this._rolledFramingIsTight) {
            const tightCompatible = eligible.filter(sc => {
                for (let i = 0; i < count; i++) {
                    const r = _extractScenarioRole(sc, i);
                    if (!_isPoseCompatibleWithTightFraming(r, sc)) return false;
                }
                return true;
            });
            if (tightCompatible.length > 0) return tightCompatible;
            const universalFallback = eligible.filter(scenarioIsUniversal);
            if (universalFallback.length > 0) return universalFallback;
        }
        return eligible;
    }
    _resolvePosePoolForTheme(activeTheme) {
        const rawPoses = Array.isArray(activeTheme?.poses_actions) && activeTheme.poses_actions.length > 0
            ? activeTheme.poses_actions
            : (Array.isArray(activeTheme?.poses) ? activeTheme.poses : []);
        if (rawPoses.length === 0) return [];
        const envEligible = this._filterPoolByEnvGate(rawPoses, { optional: false });
        if (this.mode === "harmony" && this._rolledFramingIsTight && envEligible.length > 0) {
            const tightCompatible = envEligible.filter(p => _isPoseCompatibleWithTightFraming(p));
            if (tightCompatible.length > 0) return tightCompatible;
            const universalFallback = envEligible.filter(isUniversalEnvCard);
            if (universalFallback.length > 0) return universalFallback;
        }
        return envEligible;
    }
    _pickWardrobeForGender(gender, { femaleW = [], maleW = [], unisexW = [] } = {}) {
        const genderPool = (gender === "male") ? maleW : femaleW;
        if (unisexW.length > 0 && genderPool.length > 0) {
            const pool = Math.random() < 0.22 ? unisexW : genderPool;
            return pool[Math.floor(Math.random() * pool.length)];
        }
        if (genderPool.length > 0) return genderPool[Math.floor(Math.random() * genderPool.length)];
        if (unisexW.length > 0) return unisexW[Math.floor(Math.random() * unisexW.length)];
        return null;
    }
    _reconcilePosesForTightFraming() {
        if (this.mode !== "harmony" || !this._rolledFramingIsTight || !this.activeRolledTheme || this.rolledBoxComponents.size === 0) {
            return;
        }
        const entries = Array.from(this.rolledBoxComponents.entries());
        const needsReconcile = entries.some(([, comp]) => comp?.pose && !_isPoseCompatibleWithTightFraming(comp.pose));
        if (!needsReconcile) return;

        const activeTheme = this.activeRolledTheme;
        const rawPropPool = Array.isArray(activeTheme?.vars?.props?.items)
            ? activeTheme.vars.props.items.filter(Boolean)
            : [];
        const gatedPropPool = this._filterPoolByEnvGate(rawPropPool, { optional: true });
        const slotCount = entries.length;
        const scCandidates = this._resolveScenarioPoolForTheme(activeTheme, slotCount, slotCount);
        const poseCandidates = scCandidates.length === 0 ? this._resolvePosePoolForTheme(activeTheme) : [];
        const pickedScenario = scCandidates.length > 0 ? scCandidates[Math.floor(Math.random() * scCandidates.length)] : null;

        entries.forEach(([slotId, comp], idx) => {
            if (!comp?.pose || _isPoseCompatibleWithTightFraming(comp.pose)) return;
            const newPose = pickedScenario
                ? _extractScenarioRole(pickedScenario, idx)
                : (poseCandidates.length > 0 ? poseCandidates[Math.floor(Math.random() * poseCandidates.length)] : comp.pose);
            if (!newPose || newPose === comp.pose) return;

            const rawLinkedProp = _extractLinkedProp(newPose, slotId === 0 ? pickedScenario : null);
            let chosenProp = comp.prop;
            let allowProp = !(newPose && typeof newPose === "object" && newPose.allow_prop === false);
            if (rawLinkedProp) {
                chosenProp = this._resolveLinkedPropValue(rawLinkedProp, rawPropPool);
                allowProp = true;
                this.rolledLinkedPropSlots.add(slotId);
            } else {
                this.rolledLinkedPropSlots.delete(slotId);
                chosenProp = (allowProp && gatedPropPool.length > 0 && Math.random() < 0.60)
                    ? gatedPropPool[Math.floor(Math.random() * gatedPropPool.length)]
                    : null;
            }
            this.rolledAllowProp.set(slotId, allowProp);
            this.rolledBoxComponents.set(slotId, {
                pose: newPose,
                wardrobe: comp.wardrobe,
                prop: chosenProp,
                allowProp,
                hasLinkedProp: Boolean(rawLinkedProp),
                propSkippedRandom: Boolean(rawLinkedProp)
            });
        });
    }
    _executeTierThemeV2(activeTheme, castCount, hostNode = null) {
        const pick = (arr) => (Array.isArray(arr) && arr.length > 0 ? arr[Math.floor(Math.random() * arr.length)] : null);
        const cleanTxt = (txt) => String(txt || "")
            .replace(/\{[a-zA-Z0-9_]+\}/g, "").replace(/\s*\(\s*[,;\s]*\)/g, "")
            .replace(/\s+([,.;:])/g, "$1").replace(/(?:\s*,\s*){2,}/g, ", ")
            .replace(/\s{2,}/g, " ").replace(/^[\s,;]+|[\s,;]+$/g, "");
        const getVal = (entry, preferBooru) => {
            if (!entry) return "";
            if (typeof entry === "string") return entry.trim();
            if (preferBooru && typeof entry.booru === "string") return entry.booru.trim();
            if (!preferBooru && typeof entry.prose === "string") return entry.prose.trim();
            return String((preferBooru ? (entry.booru || entry.prose) : (entry.prose || entry.booru)) || "").trim();
        };
        const boxIds = (this.regionalEngine?.boxes && this.regionalEngine.boxes.size > 0)
            ? Array.from(this.regionalEngine.boxes.keys()).filter(id => id >= 1 && id <= 6).sort((a, b) => a - b)
            : [];
        const isSoloGlobal = boxIds.length === 0;
        const slotList = isSoloGlobal ? [0] : boxIds;
        const effCast = isSoloGlobal ? Math.max(1, Number(castCount) || 1) : slotList.length;
        const scKey = String(Math.min(effCast, 4));
        const envs = Array.isArray(activeTheme.environments) ? activeTheme.environments.filter(Boolean) : [];
        const matchEnvs = envs.filter(e => e?.scenarios && Array.isArray(e.scenarios[scKey]) && e.scenarios[scKey].length > 0);
        const rawEnv = pick(matchEnvs.length > 0 ? matchEnvs : envs);
        const vars = (activeTheme.vars && typeof activeTheme.vars === "object") ? activeTheme.vars : {};
        const chosenLight = pick(vars.lighting);
        const chosenMood = pick(vars.mood);
        const chosenFx = pick(vars.fx);
        const renderScene = (tmpl, l, m, f) => {
            const raw = String(tmpl || "");
            let s = raw.replace(/\{lighting(?:_booru)?\}/g, l).replace(/\{mood(?:_booru)?\}/g, m).replace(/\{fx(?:_booru)?\}/g, f);
            if (!/\{fx(?:_booru)?\}/.test(raw) && f && !s.toLowerCase().includes(f.toLowerCase())) s = s ? `${s}, ${f}` : f;
            if (!/\{mood(?:_booru)?\}/.test(raw) && m && !s.toLowerCase().includes(m.toLowerCase())) s = s ? `${s}, ${m}` : m;
            return cleanTxt(s);
        };
        const scList = rawEnv?.scenarios
            ? (Array.isArray(rawEnv.scenarios[scKey]) && rawEnv.scenarios[scKey].length > 0
                ? rawEnv.scenarios[scKey]
                : (Object.values(rawEnv.scenarios).find(v => Array.isArray(v) && v.length > 0) || []))
            : [];
        const selectedScenario = pick(scList);
        const envOw = String(rawEnv?.outerwear || "optional").toLowerCase().trim();
        const scOw = String(selectedScenario?.outerwear || "inherit").toLowerCase().trim();
        const effOwMode = scOw === "off" ? "off" : (scOw === "allow" || scOw === "ignore_weather" ? "optional" : envOw);
        const envOwChance = typeof rawEnv?.outerwear_chance === "number" ? rawEnv.outerwear_chance : (effOwMode === "required" ? 0.9 : (effOwMode === "off" ? 0 : 0.3));
        const envAmb = rawEnv?.ambient_cast, scAmb = selectedScenario?.ambient_cast;
        const envAmbMode = typeof envAmb === "object" && envAmb ? String(envAmb.mode || "off").toLowerCase() : String(envAmb || "off").toLowerCase();
        const scAmbMode = typeof scAmb === "object" && scAmb ? String(scAmb.mode || "inherit").toLowerCase() : String(scAmb || "inherit").toLowerCase();
        const effAmbMode = (!scAmbMode || scAmbMode === "inherit") ? envAmbMode : scAmbMode;
        const ambObj = (effAmbMode === "sparse" || effAmbMode === "crowded")
            ? { mode: effAmbMode, prose: scAmb?.prose || envAmb?.prose || "distant background figures out of focus", booru: scAmb?.booru || envAmb?.booru || "background people" }
            : null;
        this.activeRolledEnvironment = rawEnv ? {
            ...rawEnv,
            prose: renderScene(rawEnv.scene_prose, getVal(chosenLight, false), getVal(chosenMood, false), getVal(chosenFx, false)),
            booru: renderScene(rawEnv.scene_booru, getVal(chosenLight, true), getVal(chosenMood, true), getVal(chosenFx, true)),
            env_tags: [...(Array.isArray(rawEnv.weather) ? rawEnv.weather : []), ...(Array.isArray(rawEnv.time_of_day) ? rawEnv.time_of_day.map(t => `time:${t}`) : [])],
            engine_defaults: rawEnv.engine_defaults || null, outerwear_mode: effOwMode, ambient_cast: ambObj
        } : null;
        this.activeEnvTags = resolveEnvAnchorTags(this.activeRolledEnvironment, activeTheme);
        this.activeRolledLighting = chosenLight || null;
        this.activeRolledFx = chosenFx || null;
        this.activeRolledMood = chosenMood || null;
        this.activeRolledAmbientCast = ambObj;
        this._executeTierThemeV2Slots({ vars, selectedScenario, slotList, isSoloGlobal, effOwMode, envOwChance, cleanTxt, getVal, pick });
    }
    _executeTierThemeV2Slots({ vars, selectedScenario, slotList, isSoloGlobal, effOwMode, envOwChance, cleanTxt, getVal, pick }) {
        const adjObj = vars.garment_adj || {};
        const adjP = Array.isArray(adjObj.prose) ? adjObj.prose : [];
        const adjB = Array.isArray(adjObj.booru) ? adjObj.booru : adjP;
        const wardrobe = (Array.isArray(vars.wardrobe) ? vars.wardrobe : []).filter(w => w && typeof w === "object");
        const states = (Array.isArray(vars.garment_state) ? vars.garment_state : []).filter(Boolean);
        const exprs = (Array.isArray(vars.facial_expressions) ? vars.facial_expressions : []).filter(Boolean);
        const gazes = (Array.isArray(vars.gaze_orientation) ? vars.gaze_orientation : []).filter(Boolean);
        const propsCfg = vars.props || {};
        const propItems = (Array.isArray(propsCfg.items) ? propsCfg.items : []).filter(Boolean);
        const propChance = typeof propsCfg.chance === "number" ? propsCfg.chance : 0.25;
        const bareSet = new Set(["bare", "nude", "naked", "bare_minimal"]);
        const isBare = (it) => String(it?.slot || "").toLowerCase() === "bare_minimal"
            || (Array.isArray(it?.tags) && it.tags.some(t => bareSet.has(String(t).toLowerCase())));
        const isOw = (it) => String(it?.slot || "").toLowerCase() === "outerwear"
            || (Array.isArray(it?.tags) && it.tags.some(t => String(t).toLowerCase() === "outerwear"));
        const gOk = (it, g) => {
            const m = /^(male|man|boy|m)$/i.test(String(g || ""));
            const s = new Set();
            if (typeof it?.gender === "string" && it.gender.trim()) s.add(it.gender.trim().toLowerCase());
            else if (Array.isArray(it?.gender)) it.gender.forEach(x => x && s.add(String(x).trim().toLowerCase()));
            if (Array.isArray(it?.tags)) it.tags.forEach(t => { const l = String(t).toLowerCase(); if (["female", "male", "unisex", "futa"].includes(l)) s.add(l); });
            return s.size === 0 || s.has("unisex") || (m ? s.has("male") : (s.has("female") || s.has("futa")));
        };
        const rAdj = (txt, pool) => (!txt || !txt.includes("{adj}")) ? cleanTxt(txt) : cleanTxt(txt.replace(/\{adj\}/g, String(pick(pool) || "").trim()));
        const roles = Array.isArray(selectedScenario?.roles) ? selectedScenario.roles.filter(Boolean) : [];
        slotList.forEach((slotId, idx) => {
            const box = !isSoloGlobal ? this.regionalEngine?.boxes?.get(slotId) : null;
            const ga = isSoloGlobal ? String(this.regionalEngine?.globalActor || "none").trim() : "";
            const gender = isSoloGlobal ? (this._soloTargetGender || (ga === "stunt_male" || ga === "male" ? "male" : "female")) : (box?.gender || "female");
            let pool = wardrobe.filter(w => gOk(w, gender));
            if (effOwMode === "off") pool = pool.filter(w => !isOw(w));
            const bySlot = {};
            pool.forEach(w => { (bySlot[String(w.slot || "misc").toLowerCase()] ||= []).push(w); });
            const items = [];
            const cores = ["bare_minimal", "one_piece", "lingerie", "swimwear"].filter(k => bySlot[k]?.length);
            if (bySlot.top?.length || bySlot.bottom?.length) cores.push("top_bottom");
            const cp = pick(cores);
            if (cp === "top_bottom") { [pick(bySlot.top), pick(bySlot.bottom)].forEach(x => x && items.push(x)); }
            else if (cp) { const x = pick(bySlot[cp]); if (x) items.push(x); }
            if (effOwMode !== "off" && bySlot.outerwear?.length && (effOwMode === "required" || Math.random() < envOwChance)) {
                const ow = pick(bySlot.outerwear); if (ow) items.push(ow);
            }
            const bare = items.some(isBare);
            const oP = items.map(it => rAdj(getVal(it, false), adjP)).filter(Boolean).join(", ");
            const oB = items.map(it => rAdj(getVal(it, true), adjB)).filter(Boolean).join(", ");
            const st = (!bare && states.length && items.length) ? pick(states) : null;
            const ex = pick(exprs), gz = pick(gazes);
            const pr = (propItems.length && Math.random() < propChance) ? pick(propItems) : null;
            const role = roles[idx] || roles[roles.length - 1] || null;
            const n = idx + 1;
            const fill = (tmpl, b) => cleanTxt(String(tmpl || "")
                .replace(new RegExp(`\\{outfit_${n}(?:_booru)?\\}`, "g"), b ? oB : oP)
                .replace(new RegExp(`\\{state_${n}(?:_booru)?\\}`, "g"), getVal(st, b))
                .replace(new RegExp(`\\{expression_${n}(?:_booru)?\\}`, "g"), getVal(ex, b))
                .replace(new RegExp(`\\{gaze_${n}(?:_booru)?\\}`, "g"), getVal(gz, b))
                .replace(new RegExp(`\\{prop_${n}(?:_booru)?\\}`, "g"), getVal(pr, b)));
            const pose = role ? { ...role, prose: fill(role.prose, false), booru: fill(role.booru, true) } : null;
            this.rolledLinkedPropSlots.delete(slotId);
            this.rolledAllowProp.set(slotId, true);
            this.rolledBoxComponents.set(slotId, {
                pose, wardrobe: items.length ? { prose: oP, booru: oB } : null,
                prop: pr, allowProp: true, hasLinkedProp: false, propSkippedRandom: false,
                garmentState: st, outerwearMode: effOwMode, ambientCast: this.activeRolledAmbientCast || null
            });
        });
    }
    _executeTierTheme(castCount, hostNode = null) {
        const allPool = this.chipEngine.getAvailableThemePool();
        let themePool = allPool;
        if (this.chipEngine.themeSelectionMode === "CUSTOM" && this.chipEngine.activeThemeFilters?.size > 0) {
            const scoped = allPool.filter(t => this.chipEngine.activeThemeFilters.has((t.theme_id || t.id || "").toLowerCase().trim()));
            if (scoped.length > 0) themePool = scoped;
        }
        if (!themePool || themePool.length === 0) {
            this.activeRolledTheme = null;
            this.activeEnvTags = null;
            this.activeRolledEnvironment = null;
            this.activeRolledLighting = null;
            this.activeRolledFx = null;
            if (typeof this.chipEngine.setRolledTheme === "function") this.chipEngine.setRolledTheme(null, null);
            return;
        }
        let candidates = themePool;
        if (this.rngMode === "Session No-Repeat" && themePool.length > 1) {
            const unvisited = themePool.filter(t => !this.recentRollHistory.has(`theme_${t.theme_id || t.id}`));
            if (unvisited.length > 0) candidates = unvisited;
        }
        const activeTheme = candidates[Math.floor(Math.random() * candidates.length)];
        this.activeRolledTheme = activeTheme;
        const themeId = (activeTheme.theme_id || activeTheme.id || "").toLowerCase().trim();
        const themeLabel = activeTheme.label || activeTheme.theme_name || themeId.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
        if (this.rngMode === "Session No-Repeat" && themeId) this._recordHistory(`theme_${themeId}`);
        if (typeof this.chipEngine.setRolledTheme === "function") this.chipEngine.setRolledTheme(themeId, themeLabel);

        // If shot_framing is already locked to a tight crop, honor it during pose gating
        if (!this._rolledFramingIsTight && this.lockedSections.has("shot_framing") && this.chipEngine?.selections instanceof Map) {
            for (const [cId, boxSet] of this.chipEngine.selections.entries()) {
                if (!boxSet.has(0) || cId === "shot_auto") continue;
                const cItem = this.chipEngine.cardLookup?.get(cId);
                if (cItem?.section?.section_id === "shot_framing" && cItem.card) {
                    this._rolledFramingIsTight = isTightFramingCard(cItem.card);
                    break;
                }
            }
        }

        this._executeTierThemeV2(activeTheme, castCount, hostNode);
    }
    _resolveArmedSectionCandidates(sectionId, cards = []) {
        const allCards = Array.isArray(cards) ? cards : [];
        const isLockedGlobal = Boolean(this.chipEngine?.isGlobalCanvasSectionLocked?.(sectionId));
        if (!isLockedGlobal) {
            const pool = this.chipEngine?.armedCandidatePools?.get(sectionId);
            const isCustomized = Boolean(this.chipEngine?.customizedArmedPools?.has(sectionId));

            if (pool instanceof Set) {
                if (pool.size === 0 && isCustomized) return [];
                if (pool.size > 0) {
                    return allCards.filter(c => pool.has(c.card_id || c.id) && !this.excludedCards.has(c.card_id || c.id));
                }
            }
            if (isCustomized) return [];
        }
        return allCards.filter(c => {
            const cId = c.card_id || c.id;
            if (!cId || this.excludedCards.has(cId)) return false;
            if (sectionId === "lens_aperture" && cId === "lens_none") return false;
            if (sectionId === "shot_framing" && cId === "shot_auto") return false;
            return true;
        });
    }
    _purgeGlobalCanvasPillarSelections(sectionId) {
        if (!this.chipEngine?.selections || !sectionId) return;
        const targetSec = String(sectionId).toLowerCase().trim();
        for (const cardId of Array.from(this.chipEngine.selections.keys())) {
            const pillar = typeof this.chipEngine._resolveGlobalPillarSection === "function"
                ? this.chipEngine._resolveGlobalPillarSection(cardId)
                : String(this.chipEngine.cardLookup?.get(cardId)?.section?.section_id || "").toLowerCase().trim();
            if (pillar === targetSec) {
                this.chipEngine.selections.delete(cardId);
                this.chipEngine.rolledCards?.delete(cardId);
            }
        }
    }
    _sampleGlobalCanvasSection(foundSection, onPicked, candidateFilter = null, weightFn = null) {
        if (!foundSection) return null;
        const sId = foundSection.section.section_id;
        if (this.lockedSections.has(sId)) {
            this.chipEngine?.enforceGlobalCanvasSingleSelection?.();
            return null;
        }
        this.chipEngine.clearSection(foundSection.deckId, sId, "ALL");
        this._purgeGlobalCanvasPillarSelections(sId);
        let candidates = this._resolveArmedSectionCandidates(sId, foundSection.section.cards || []);
        if (typeof candidateFilter === "function" && candidates.length > 0) {
            const filtered = candidates.filter(candidateFilter);
            if (filtered.length > 0) candidates = filtered;
        }
        if (candidates.length === 0) return null;
        const chosen = this._pickCandidate(candidates, true, weightFn);
        if (!chosen) return null;
        const cId = chosen.card_id || chosen.id;
        if (cId && !(sId === "lens_aperture" && cId === "lens_none")) {
            if (this.chipEngine.rolledCards) this.chipEngine.rolledCards.add(cId);
            this.chipEngine.setChip(cId, 0, true);
        }
        if (typeof onPicked === "function") onPicked(chosen, cId);
        return chosen;
    }
    _executeStep3AspectRatio(castCount, hostNode = null, modelContext = null) {
        const framingSection = this._findSectionByKeywords(
            ["framing_ratios", "camera_framing", "camera framing", "framing", "shot_type"],
            "global_canvas"
        ) || this._findSectionByKeywords(["framing_ratios", "camera_framing", "framing", "shot_type"]);

        const ctx = modelContext || this._activeModelContext || resolveModelFamilyContext(hostNode || this.hostNode || null);
        const neededCast = Math.max(1, Math.trunc(Number(castCount) || 1));

        let framingFilter = null;
        if (ctx?.hasFamilyMetadata) {
            const allowedCanonical = allowed_ratios_for_cast(ctx, neededCast);
            const allowedBucketValues = allowedCanonical
                .map(r => ctx.buckets?.[r]?.ratio_value)
                .filter(v => Number.isFinite(v) && v > 0);
            const rawCandidates = framingSection
                ? this._resolveArmedSectionCandidates(framingSection.section.section_id, framingSection.section.cards || [])
                : [];
            const strictMatches = rawCandidates.filter(card => {
                const ratio = extractCardAspectRatio(card);
                return ratio ? isRatioAllowedForFamilyCast(ctx, ratio, neededCast) : false;
            });

            if (strictMatches.length > 0) {
                const strictIds = new Set(strictMatches.map(c => c.card_id || c.id));
                framingFilter = (card) => strictIds.has(card?.card_id || card?.id);
            } else if (allowedBucketValues.length > 0 && rawCandidates.length > 0) {
                // Secondary nearest-bucket match when no deck card falls within strict log-ratio tolerance
                const scored = rawCandidates
                    .map(card => {
                        const ratioStr = extractCardAspectRatio(card);
                        const cardAr = parseAspectRatioValue(ratioStr)?.ratio;
                        if (!Number.isFinite(cardAr) || cardAr <= 0) return null;
                        if (neededCast >= 3 && cardAr < 0.72) return null;
                        if (neededCast >= 2 && cardAr < 0.50) return null;
                        const minDist = Math.min(...allowedBucketValues.map(bv => Math.abs(Math.log(cardAr / bv))));
                        return { id: card.card_id || card.id, dist: minDist };
                    })
                    .filter(Boolean);
                if (scored.length > 0) {
                    const bestDist = Math.min(...scored.map(s => s.dist));
                    const nearestIds = new Set(scored.filter(s => s.dist <= bestDist + 0.08).map(s => s.id));
                    framingFilter = (card) => nearestIds.has(card?.card_id || card?.id);
                }
            }
        } else if (neededCast >= 2) {
            // Safe geometric fallback when no model family metadata is available
            framingFilter = (card) => {
                const ratio = extractCardAspectRatio(card);
                if (!ratio) return true;
                const ar = parseAspectRatioValue(ratio)?.ratio || 1.0;
                if (neededCast >= 3 && ar < 0.72) return false;
                if (ar < 0.50) return false;
                return true;
            };
        }

        let chosenFramingCard = this._sampleGlobalCanvasSection(framingSection, (chosen, cId) => {
            if (typeof this.chipEngine.setRolledFraming === "function") this.chipEngine.setRolledFraming(cId);
            if (hostNode) hostNode._lastRolledFramingLabel = chosen.label || null;
            if (chosen.aspect_ratio && this.regionalEngine) this.regionalEngine.setAspectRatio(chosen.aspect_ratio);
        }, framingFilter);

        if (!chosenFramingCard && this.chipEngine?.selections instanceof Map) {
            for (const [cId, boxSet] of this.chipEngine.selections.entries()) {
                if (!boxSet.has(0)) continue;
                const cItem = this.chipEngine.cardLookup?.get(cId);
                if (cItem?.section?.section_id === "framing_ratios" && cItem.card) {
                    chosenFramingCard = cItem.card;
                    break;
                }
            }
        }

        const chosenAspectRatio = chosenFramingCard?.aspect_ratio || extractCardAspectRatio(chosenFramingCard) || this.regionalEngine?.aspectRatio || "1:1";
        return { chosenFramingCard, chosenAspectRatio };
    }
    _buildCameraBiasWeightFn(sectionId) {
        if (this.mode !== "harmony") return null;
        const hints = extractCameraBiasHints(this.activeRolledEnvironment, this.activeRolledTheme, sectionId);
        if (hints.length === 0) return null;
        return (card) => (matchesCameraBiasHint(card, hints) ? CAMERA_BIAS_WEIGHT : 1.0);
    }
    _executeTier3Camera(castCount, hostNode = null) {
        // Step 5: Independent Camera Axes (shot_framing, vantage_composition, lens_aperture)
        const isHarmony = this.mode === "harmony";
        const isTightSpace = Boolean(isHarmony && this.activeEnvTags?.space === "tight");

        const shotFramingSection = this._findSectionByKeywords(
            ["shot_framing", "shot framing", "crop"],
            "global_canvas"
        ) || this._findSectionByKeywords(["shot_framing"]);

        const shotFramingFilter = (card) => {
            const cId = card?.card_id || card?.id;
            if (cId === "shot_auto") return false;
            if (isTightSpace && isExtremeWideShotCard(card)) return false;
            return true;
        };
        const shotFramingWeightFn = this._buildCameraBiasWeightFn("shot_framing");

        let chosenShotFramingCard = this._sampleGlobalCanvasSection(shotFramingSection, (chosen, cId) => {
            if (cId === "shot_auto") return;
            if (typeof this.chipEngine.setRolledShotFraming === "function") this.chipEngine.setRolledShotFraming(cId);
            if (hostNode) hostNode._lastRolledShotFramingLabel = chosen.label || null;
        }, shotFramingFilter, shotFramingWeightFn);

        if (!chosenShotFramingCard && this.chipEngine?.selections instanceof Map) {
            for (const [cId, boxSet] of this.chipEngine.selections.entries()) {
                if (!boxSet.has(0) || cId === "shot_auto") continue;
                const cItem = this.chipEngine.cardLookup?.get(cId);
                if (cItem?.section?.section_id === "shot_framing" && cItem.card) {
                    chosenShotFramingCard = cItem.card;
                    break;
                }
            }
        }
        this._rolledFramingIsTight = isTightFramingCard(chosenShotFramingCard);
        if (this._rolledFramingIsTight) {
            this._reconcilePosesForTightFraming();
        }

        const vantageSection = this._findSectionByKeywords(
            ["vantage_composition", "camera_vantage", "camera vantage", "vantage", "camera_angles"],
            "global_canvas"
        ) || this._findSectionByKeywords(["vantage_composition", "camera_vantage", "vantage", "camera_angles"]);

        const vantageWeightFn = this._buildCameraBiasWeightFn("vantage_composition");
        this._sampleGlobalCanvasSection(vantageSection, (chosen, cId) => {
            if (typeof this.chipEngine.setRolledVantage === "function") this.chipEngine.setRolledVantage(cId);
            if (hostNode) hostNode._lastRolledVantageLabel = chosen.label || null;
        }, null, vantageWeightFn);

        const lensSection = this._findSectionByKeywords(
            ["lens_aperture", "lens & aperture"],
            "global_canvas"
        ) || this._findSectionByKeywords(["lens_aperture"]);

        const lensWeightFn = this._buildCameraBiasWeightFn("lens_aperture");
        this._sampleGlobalCanvasSection(lensSection, (chosen, cId) => {
            if (typeof this.chipEngine.setRolledLens === "function") this.chipEngine.setRolledLens(cId);
            if (hostNode) hostNode._lastRolledLensLabel = chosen.label || "None";
        }, null, lensWeightFn);

        // Only assign subject positions if regional boxes are actually present
        if (castCount > 0 && this.regionalEngine.boxes && this.regionalEngine.boxes.size > 0) {
            const posSection = this._findSectionByKeywords(
                ["subject_position", "subject position", "subject_facing", "facing"]
            );
            if (posSection && !this.lockedSections.has(posSection.section.section_id)) {
                this.chipEngine.clearSection(posSection.deckId, posSection.section.section_id, "ALL");
                const posCards = (posSection.section.cards || []).filter(c => !this.excludedCards.has(c.card_id));
                if (posCards.length > 0) {
                    const targetBoxes = Array.from(this.regionalEngine.boxes.keys()).filter(id => id >= 1 && id <= 6);
                    targetBoxes.forEach(boxIdx => {
                        const chosenPos = this._pickCandidate(posCards, true);
                        if (chosenPos) {
                            if (this.chipEngine.rolledCards) this.chipEngine.rolledCards.add(chosenPos.card_id);
                            this.chipEngine.setChip(chosenPos.card_id, boxIdx, true);
                        }
                    });
                }
            }
        }
    }
    _executeTier4BaseMedium(hostNode) {
        this._purgeGlobalCanvasPillarSelections("base_mediums");
        if (this.lockedSections.has("base_mediums")) return;
        const isMediumCustomized = Boolean(this.chipEngine?.customizedArmedPools?.has("base_mediums"));
        if (isMediumCustomized && (!this.chipEngine.armedMediumPool || this.chipEngine.armedMediumPool.size === 0)) {
            this.chipEngine.setRolledMedium(null);
            if (hostNode) hostNode._lastRolledMediumId = null;
            return;
        }

        let chosenMediumId = null;
        if (this.chipEngine.armedMediumPool && this.chipEngine.armedMediumPool.size > 0) {
            const candidatePool = Array.from(this.chipEngine.armedMediumPool).filter(id => !this.excludedCards.has(id));
            if (candidatePool.length > 0) {
                chosenMediumId = candidatePool[Math.floor(Math.random() * candidatePool.length)];
            }
        } else if (this.chipEngine.idleSelectedMedium) {
            chosenMediumId = this.chipEngine.idleSelectedMedium;
        }

        if (chosenMediumId) {
            this.chipEngine.setRolledMedium(chosenMediumId);
            if (hostNode) hostNode._lastRolledMediumId = chosenMediumId;
        }
    }
    _filterCandidates(cards = [], allowGeneralFallback = true) {
        return cards.filter(card => {
            const cId = card.card_id || card.id;
            if (this.excludedCards.has(cId)) return false;
            if (this.rngMode === "Session No-Repeat" && this.recentRollHistory.has(cId)) {
                return false;
            }
            return true;
        });
    }
    _pickCandidate(cards = [], ignoreThemeFilter = false, weightFn = null) {
        let pool = this._filterCandidates(cards);
        if (pool.length === 0 && cards.length > 0) {
            pool = cards.filter(c => !this.excludedCards.has(c.card_id || c.id));
        }
        if (pool.length === 0 && this.rngMode === "Session No-Repeat") {
            this.recentRollHistory.clear();
            pool = cards.filter(c => !this.excludedCards.has(c.card_id || c.id));
        }
        if (pool.length === 0) return null;
        let available = (this.rngMode === "Session No-Repeat")
            ? pool.filter(c => !this.recentRollHistory.has(c.card_id || c.id))
            : pool;
        if (available.length === 0) {
            available = pool;
        }
        let pick;
        if (typeof weightFn === "function" && available.length > 1) {
            let totalWeight = 0;
            const weights = available.map(c => {
                const w = Number(weightFn(c));
                const safeW = Number.isFinite(w) && w > 0 ? w : 0;
                totalWeight += safeW;
                return safeW;
            });
            if (totalWeight > 0) {
                let r = Math.random() * totalWeight;
                pick = available[available.length - 1];
                for (let i = 0; i < available.length; i++) {
                    r -= weights[i];
                    if (r <= 0) {
                        pick = available[i];
                        break;
                    }
                }
            } else {
                pick = available[Math.floor(Math.random() * available.length)];
            }
        } else {
            pick = available[Math.floor(Math.random() * available.length)];
        }
        if (this.rngMode === "Session No-Repeat" && pick) {
            this._recordHistory(pick.card_id || pick.id);
        }
        return pick;
    }
    _recordHistory(cardId) {
        this.recentRollHistory.add(cardId);
        if (this.recentRollHistory.size > this.maxHistorySize) {
            const first = this.recentRollHistory.values().next().value;
            this.recentRollHistory.delete(first);
        }
    }
    _shuffle(array) {
        for (let i = array.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [array[i], array[j]] = [array[j], array[i]];
        }
        return array;
    }
    _findSectionByKeywords(keywords = [], preferredDeckHint = null) {
        if (preferredDeckHint) {
            const hintLower = preferredDeckHint.toLowerCase();
            for (const [deckId, deck] of this.chipEngine.decks.entries()) {
                const dName = `${deckId} ${deck.name || ""}`.toLowerCase();
                if (!dName.includes(hintLower)) continue;
                for (const section of deck.sections || []) {
                    const secId = (section.section_id || "").toLowerCase();
                    const secLbl = (section.section_label || "").toLowerCase();
                    if (keywords.some(k => secId === k || secId.includes(k) || secLbl === k || secLbl.includes(k))) {
                        return { deckId, section };
                    }
                }
            }
        }
        for (const [deckId, deck] of this.chipEngine.decks.entries()) {
            for (const section of deck.sections || []) {
                const secId = (section.section_id || "").toLowerCase();
                const secLbl = (section.section_label || "").toLowerCase();
                if (keywords.some(k => secId === k || secId.includes(k) || secLbl === k || secLbl.includes(k))) {
                    return { deckId, section };
                }
            }
        }
        return null;
    }
    serialize() {
        return {
            is_armed: this.isArmed,
            mode: this.mode,
            detail_level: this.detailLevel,
            rng_mode: this.rngMode === "Pure Random" ? "Pure Random" : "Session No-Repeat",
            cast_size: this.castSize || "AUTO",
            locked_sections: Array.from(this.lockedSections),
            excluded_cards: Array.from(this.excludedCards),
            active_lora_mute_map: Object.fromEntries(this.activeLoraMuteMap || [])
        };
    }
    deserialize(data = {}) {
        this.isArmed = Boolean(data.is_armed);
        this.mode = data.mode || "harmony";
        this.detailLevel = data.detail_level || "Balanced";
        const rawRngMode = data.rng_mode;
        this.rngMode = rawRngMode === "Pure Random" ? "Pure Random" : "Session No-Repeat";
        const rawCast = String(data.cast_size || "AUTO").toUpperCase();
        this.castSize = CAST_SIZE_OPTIONS.includes(rawCast) ? rawCast : "AUTO";
        this.lockedSections = new Set(data.locked_sections || []);
        this.excludedCards = new Set(data.excluded_cards || []);
        this.chipEngine.setGeneratorArmed(this.isArmed);
    }
}
