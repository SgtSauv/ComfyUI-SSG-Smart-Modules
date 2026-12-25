// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_chip_engine.js
// Status: Multi-Box Selection State, Theme Quarantine & Candidate Pool Manager
// ==========================================================================

/**
 * SSG Smart Modules - Core Chip Engine
 * File: ./web/js/engines/ssg_chip_engine.js
 * 
 * V4.6 Decoupled Architecture Implementation
 * - Agnostic UI & Taxonomy Renderer (Zero Canvas/Pixel Math)
 * - Strict Hard Scope Quarantine:
 *     Global Box 0: Framing, Vantage, Composition, Optical Effects, Lighting Rigs, and all Design sections
 *     Multi-Region (Boxes 1..3 or Box 0): Subject Position & Expressions
 * - Two-State Generator-Linked Base Medium Pool Engine:
 *     Armed Mode: Green multi-select pool defines ELIGIBLE CANDIDATES ONLY (rolls exactly 1 medium)
 *     Idle Mode: Blue 1-pick mutually exclusive
 * - Multi-Select Theme Filter Catalog Preservation (Fixes Disappearing Cards Bug)
 * - Direct Token Carrying Serialization Contract ({ card_id, target_box, token })
 * - Zero Synthetic vcard Pollution
 * - Multi-Target Indicator Dot Badges (Box 0 White, Box 1 Red, Box 2 Orange, Box 3 Blue)
 */
const GLOBAL_CANVAS_POOL_SECTIONS = new Set([
    "base_mediums",
    "framing_ratios",
    "shot_framing",
    "vantage_composition",
    "lens_aperture"
]);

const GLOBAL_CANVAS_LOCKED_WHEN_ARMED_SECTIONS = new Set([
    "framing_ratios",
    "shot_framing",
    "vantage_composition",
    "lens_aperture"
]);

const LENS_LEGEND_ROWS = [
    ["24mm f/8", "Wide Deep Focus"],
    ["35mm f/4", "Street / Environmental"],
    ["50mm f/2", "Standard Prime"],
    ["85mm f/1.4", "Portrait Bokeh"],
    ["135mm f/2", "Telephoto Compression"]
];

export class SSGChipEngine {
    constructor(options = {}) {
        this.hostScope = options.scope || "lip_service";
        this.nsfwEnabled = options.nsfwEnabled ?? false;
        this.contentRating = options.contentRating || "SFW Only";
        this.symbiosisActive = options.symbiosisActive ?? false;
        this.onStateChange = options.onStateChange || (() => {});
        this.onMediumEdit = options.onMediumEdit || (() => {});
        this.onGlobalPoolEdit = options.onGlobalPoolEdit || (() => {});
        this.onCastSpawn = options.onCastSpawn || (() => {});
        this.onAspectUpdate = options.onAspectUpdate || (() => {});
        this.onExpressionUpdate = options.onExpressionUpdate || (() => {});
        // Master Registries
        this.decks = new Map();
        this.cardLookup = new Map();
        this.availableThemes = [];
        this.dnaVault = [];
        // Active State Engine
        this.selections = new Map(); // cardId -> Set of targetBox indices (0..3)
        this.activeThemeFilters = new Set();
        this.themeSelectionMode = "ALL";
        this.generatorArmed = false;
        this.activeTargetBox = 0;
        // Rolled Theme & Card Tracking
        this.rolledThemeId = null;
        this.rolledThemeLabel = null;
        this.rolledCards = new Set();
        // Base Medium 4-Pillar Foundation Taxonomy
        this.standardMediumCatalog = [
            { id: "medium_photorealistic", label: "Photorealistic", family_tree: "photorealistic", tokens: "raw photograph, analog film still, balanced natural exposure, authentic textures, fine optical grain" },
            { id: "medium_semirealistic_3d", label: "Semi-Realistic / 3D", family_tree: "semirealistic_3d", tokens: "3d dimensional render, raytraced ambient occlusion, physically based shading, subsurface scattering" },
            { id: "medium_anime_illustrated", label: "Anime / Illustrated", family_tree: "anime_illustrated", tokens: "anime illustration, vibrant cel shading, bold dynamic linework, illustrated character aesthetic" },
            { id: "medium_painterly_graphic", label: "Painterly / Graphic", family_tree: "painterly_graphic", tokens: "painterly fine art, visible impasto brushwork, textured canvas surface, rich pigment washes" }
        ];
        // Base Medium Memory Pools
        this.idleSelectedMedium = null; // Idle mode: exactly 1 selected
        this.armedMediumPool = new Set(this.standardMediumCatalog.map(m => m.id)); // Armed mode: 4 pillars
        this.rolledMedium = null;
        this.rolledFraming = null;
        this.rolledShotFraming = null;
        this.rolledVantage = null;
        this.rolledLens = null;
        // Candidate pools for all other cards when ARMED (section_id -> Set of card_ids)
        this.armedCandidatePools = new Map();
        this.customizedArmedPools = new Set();
        // The 6-Slot Rainbow Palette (Box 0 White, Box 1 Red, Box 2 Orange, Box 3 Yellow, Box 4 Green, Box 5 Blue, Box 6 Purple)
        this.rainbowColors = [
        "#FFFFFF", // Box 0: Global Canvas (White)
        "#EF4444", // Box 1: Region A (Red)
        "#F97316", // Box 2: Region B (Orange)
        "#EAB308", // Box 3: Region C (Yellow)
        "#22C55E", // Box 4: Region D (Green)
        "#3B82F6", // Box 5: Region E (Blue)
        "#A855F7"  // Box 6: Region F (Purple)
        ];
    }
    setSymbiosis(active) {
        const nextVal = Boolean(active);
        if (this.symbiosisActive === nextVal) return;
        this.symbiosisActive = nextVal;
    }
    setContentRating(rating) {
        this.contentRating = rating || "SFW Only";
        this.nsfwEnabled = this.contentRating !== "SFW Only";
        if (this.generatorArmed && this.themeSelectionMode === "ALL") {
            this.hydrateAllThemes();
        } else {
            this.validateThemeFiltersAgainstRating();
        }
        this.onStateChange(this.serializeState());
    }
    isThemeNsfw(themeObj) {
        if (!themeObj || typeof themeObj !== "object") return false;
        const ratingStr = String(themeObj.rating || "").toUpperCase().trim();
        return ratingStr === "NSFW" || themeObj.nsfw === true || themeObj.is_nsfw === true;
    }
    validateThemeFiltersAgainstRating() {
        if (this.activeThemeFilters.size === 0) return;
        const toRemove = [];
        for (const tId of this.activeThemeFilters) {
            const theme = this.availableThemes.find(t => (t.theme_id || t.id || "").toLowerCase().trim() === tId);
            if (theme) {
                const isNsfw = this.isThemeNsfw(theme);
                if (this.contentRating === "SFW Only" && isNsfw) {
                    toRemove.push(tId);
                } else if (this.contentRating === "NSFW Only" && !isNsfw) {
                    toRemove.push(tId);
                }
            }
        }
        for (const tId of toRemove) {
            this.activeThemeFilters.delete(tId);
        }
    }
    registerDecks(rawDecks = []) {
        const virtualLoras = this.decks.get("deck_lora_triggers");
        this.decks.clear();
        this.cardLookup.clear();
        if (virtualLoras) {
            this.decks.set("deck_lora_triggers", virtualLoras);
            for (const section of virtualLoras.sections || []) {
                for (const card of section.cards || []) {
                    this.cardLookup.set(card.card_id, {
                        card,
                        section,
                        deck_id: "deck_lora_triggers"
                    });
                }
            }
        }
        for (const deck of rawDecks) {
            const deckId = deck.deck_id || deck.id || deck.name;
            if (!deckId) continue;
            const scopes = deck.target_scopes || deck.scope || [];
            if (this.hostScope === "lip_service") {
                const isCatfishDeck = scopes.some(s => s.toLowerCase().includes("catfish")) ||
                                      deckId.toLowerCase().includes("catfish");
                if (isCatfishDeck) {
                    continue;
                }
            }
            if (this.hostScope === "catfish") {
                const isMacroDeck = scopes.includes("lip_service") && !scopes.includes("catfish");
                if (isMacroDeck) {
                    continue;
                }
            }
            let isAllowed = false;
            if (scopes.length === 0) {
                isAllowed = true;
            } else if (scopes.includes(this.hostScope) || scopes.includes("both") || scopes.includes("all")) {
                isAllowed = true;
            }
            if (!isAllowed) continue;
            deck.deck_id = deckId;
            this.decks.set(deckId, deck);
            for (const section of deck.sections || []) {
                const secId = (section.section_id || "").toLowerCase();
                const secLbl = (section.section_label || "").toLowerCase();
                const isDesignSection = secId.includes("style") || secId.includes("mood") || 
                                        secId.includes("color") || secId.includes("medium") ||
                                        secLbl.includes("style") || secLbl.includes("mood") || 
                                        secLbl.includes("color") || secLbl.includes("medium");
                const isOpticsSection = secId.includes("framing") || secId.includes("vantage") || 
                                        secId.includes("position") || secId.includes("composition") || 
                                        secId.includes("optical") || secId.includes("lighting") ||
                                        secId.includes("lens") || secId.includes("aperture") ||
                                        secLbl.includes("framing") || secLbl.includes("vantage") || 
                                        secLbl.includes("position") || secLbl.includes("composition") || 
                                        secLbl.includes("optical") || secLbl.includes("lighting") ||
                                        secLbl.includes("lens") || secLbl.includes("aperture");
                if (isDesignSection || isOpticsSection || section.multi_select === false || section.mutually_exclusive === true) {
                    section.mutually_exclusive = true;
                } else {
                    const isExplicitMulti = Boolean(
                        section.multi_select ||
                        section.allow_multiple ||
                        secLbl.includes("multi")
                    );
                    section.mutually_exclusive = !isExplicitMulti;
                }
                for (const card of section.cards || []) {
                    const cardId = card.card_id || card.id;
                    if (!cardId) continue;
                    card.card_id = cardId;
                    this.cardLookup.set(cardId, {
                        card,
                        section,
                        deck_id: deckId
                    });
                }
            }
        }
        this.initArmedPoolsIfEmpty();
    }
    setAvailableThemes(themeList = []) {
        this.availableThemes = Array.isArray(themeList) ? themeList : [];
        if (this.generatorArmed && this.themeSelectionMode === "ALL") {
            this.hydrateAllThemes();
        } else {
            this.validateThemeFiltersAgainstRating();
        }
    }
    getAvailableThemePool() {
        if (!this.availableThemes || this.availableThemes.length === 0) {
            return [];
        }
        return this.availableThemes.filter(theme => {
            const isNsfw = this.isThemeNsfw(theme);
            if (this.contentRating === "SFW Only") return !isNsfw;
            if (this.contentRating === "NSFW Only") return isNsfw;
            return true;
        });
    }
    hydrateAllThemes() {
        this.activeThemeFilters.clear();
        const eligible = this.getAvailableThemePool();
        for (const t of eligible) {
            const tId = (t.theme_id || t.id || "").toLowerCase().trim();
            if (tId) {
                this.activeThemeFilters.add(tId);
            }
        }
        this.themeSelectionMode = "ALL";
        this.onStateChange(this.serializeState());
    }
    _resolveMediumFamily(mediumId) {
        if (!mediumId || mediumId === "None") return null;
        const catMatch = (this.standardMediumCatalog || []).find(
            m => m.id === mediumId || m.card_id === mediumId
        );
        if (catMatch?.family_tree) return catMatch.family_tree;
        const lookupCard = this.cardLookup?.get(mediumId)?.card;
        return lookupCard?.family_tree || null;
    }
    getAllowedMediumFamilies() {
        const allowed = new Set();
        if (this.generatorArmed) {
            if (this.armedMediumPool.size > 0) {
                for (const mId of this.armedMediumPool) {
                    const fam = this._resolveMediumFamily(mId);
                    if (fam) allowed.add(fam);
                }
            } else if (this.rolledMedium && !this.customizedArmedPools.has("base_mediums")) {
                const fam = this._resolveMediumFamily(this.rolledMedium);
                if (fam) allowed.add(fam);
            }
        } else {
            const fam = this._resolveMediumFamily(this.idleSelectedMedium);
            if (fam) allowed.add(fam);
        }
        return allowed;
    }
    purgeIncompatibleModularStyles(allowedFamiliesSet = null) {
        const allowed = (allowedFamiliesSet instanceof Set)
            ? allowedFamiliesSet
            : (allowedFamiliesSet && typeof allowedFamiliesSet[Symbol.iterator] === "function"
                ? new Set(allowedFamiliesSet)
                : this.getAllowedMediumFamilies());
        const MODULAR_STYLE_SECTIONS = new Set(["modular_styles", "artistic_styles"]);
        const isModularStyleCard = (cardId) => {
            const item = this.cardLookup.get(cardId);
            const secId = String(item?.section?.section_id || "").toLowerCase().trim();
            if (!MODULAR_STYLE_SECTIONS.has(secId)) return null;
            return { item, secId, family: item?.card?.family_tree || null };
        };

        const purged = [];
        for (const cardId of Array.from(this.selections.keys())) {
            const info = isModularStyleCard(cardId);
            if (!info) continue;
            if (!info.family || !allowed.has(info.family)) {
                this.selections.delete(cardId);
                this.rolledCards?.delete(cardId);
                purged.push(cardId);
            }
        }
        if (this.rolledCards instanceof Set) {
            for (const cardId of Array.from(this.rolledCards)) {
                const info = isModularStyleCard(cardId);
                if (!info) continue;
                if (!info.family || !allowed.has(info.family)) {
                    this.rolledCards.delete(cardId);
                }
            }
        }
        if (allowed.size === 1 && this.armedCandidatePools instanceof Map) {
            for (const secId of MODULAR_STYLE_SECTIONS) {
                const pool = this.armedCandidatePools.get(secId);
                if (!pool) continue;
                for (const cardId of Array.from(pool)) {
                    const info = isModularStyleCard(cardId);
                    if (info && (!info.family || !allowed.has(info.family))) {
                        pool.delete(cardId);
                    }
                }
            }
        }
        return purged;
    }
    toggleMediumSelection(mediumId) {
        if (!mediumId) return;
        if (this.generatorArmed) {
            if (this.armedMediumPool.has(mediumId)) {
                this.armedMediumPool.delete(mediumId);
            } else {
                this.armedMediumPool.add(mediumId);
            }
            this.customizedArmedPools.add("base_mediums");
            this.rolledMedium = null;
        } else {
            this.idleSelectedMedium = (this.idleSelectedMedium === mediumId) ? null : mediumId;
            this.rolledMedium = null;
        }
        this.purgeIncompatibleModularStyles();
        this.onMediumEdit();
        this.onGlobalPoolEdit("base_mediums");
        this.onStateChange(this.serializeState());
    }
    setMediumSelection(mediumId, shouldSelect = true) {
        const normalizedId = (mediumId && mediumId !== "None") ? mediumId : null;
        const nextSelect = Boolean(shouldSelect) && Boolean(normalizedId);
        if (this.generatorArmed) {
            if (!normalizedId) {
                this.armedMediumPool.clear();
                this.customizedArmedPools.add("base_mediums");
                this.rolledMedium = null;
                this.idleSelectedMedium = null;
            } else if (nextSelect) {
                this.armedMediumPool.clear();
                this.armedMediumPool.add(normalizedId);
                this.customizedArmedPools.add("base_mediums");
                this.rolledMedium = null;
            } else {
                this.armedMediumPool.delete(normalizedId);
                this.customizedArmedPools.add("base_mediums");
                if (this.rolledMedium === normalizedId) {
                    this.rolledMedium = null;
                }
            }
        } else {
            if (!normalizedId) {
                this.idleSelectedMedium = null;
                this.rolledMedium = null;
            } else if (nextSelect) {
                this.idleSelectedMedium = normalizedId;
                this.rolledMedium = null;
            } else if (this.idleSelectedMedium === normalizedId) {
                this.idleSelectedMedium = null;
                if (this.rolledMedium === normalizedId) {
                    this.rolledMedium = null;
                }
            }
        }
        this.purgeIncompatibleModularStyles();
        this.onMediumEdit();
        this.onGlobalPoolEdit("base_mediums");
        this.onStateChange(this.serializeState());
        if (!normalizedId) return false;
        return this.generatorArmed
            ? Boolean(this.armedMediumPool.has(normalizedId) && this.armedMediumPool.size === 1)
            : (this.idleSelectedMedium === normalizedId);
    }
    selectAllMediums() {
        if (!this.generatorArmed) return;
        this.armedMediumPool.clear();
        for (const m of this.standardMediumCatalog) {
            this.armedMediumPool.add(m.id);
        }
        this.customizedArmedPools.add("base_mediums");
        this.rolledMedium = null;
        this.onMediumEdit();
        this.onGlobalPoolEdit("base_mediums");
        this.onStateChange(this.serializeState());
    }
    clearMediums() {
        if (this.generatorArmed) {
            this.armedMediumPool.clear();
            this.customizedArmedPools.add("base_mediums");
            this.rolledMedium = null;
        } else {
            this.idleSelectedMedium = null;
            this.rolledMedium = null;
        }
        this.purgeIncompatibleModularStyles(new Set());
        this.onMediumEdit();
        this.onGlobalPoolEdit("base_mediums");
        this.onStateChange(this.serializeState());
    }
    _defaultPoolIdsForSection(sectionId, cards = []) {
        const ids = (cards || []).map(c => c.card_id || c.id).filter(Boolean);
        if (sectionId === "lens_aperture") {
            return ids.filter(id => id !== "lens_none");
        }
        if (sectionId === "shot_framing") {
            return ids.filter(id => id !== "shot_auto");
        }
        return ids;
    }
    _clearRolledStateForSection(sectionId) {
        if (sectionId === "base_mediums") this.rolledMedium = null;
        else if (sectionId === "framing_ratios") this.rolledFraming = null;
        else if (sectionId === "shot_framing") this.rolledShotFraming = null;
        else if (sectionId === "vantage_composition") this.rolledVantage = null;
        else if (sectionId === "lens_aperture") this.rolledLens = null;
    }
    isGlobalCanvasSectionLocked(sectionId) {
        return Boolean(this.generatorArmed && GLOBAL_CANVAS_LOCKED_WHEN_ARMED_SECTIONS.has(sectionId));
    }
    isCardInArmedPool(sectionId, cardId) {
        if (sectionId === "base_mediums") {
            return this.armedMediumPool.has(cardId);
        }
        const pool = this.armedCandidatePools.get(sectionId);
        return pool ? pool.has(cardId) : false;
    }

    toggleArmedPoolCard(sectionId, cardId) {
        if (sectionId === "base_mediums") {
            this.toggleMediumSelection(cardId);
            return;
        }
        if (this.isGlobalCanvasSectionLocked(sectionId)) {
            return;
        }
        let pool = this.armedCandidatePools.get(sectionId);
        if (!pool) {
            pool = new Set();
            this.armedCandidatePools.set(sectionId, pool);
        }
        if (pool.has(cardId)) {
            pool.delete(cardId);
        } else {
            pool.add(cardId);
        }
        this.customizedArmedPools.add(sectionId);
        this._clearRolledStateForSection(sectionId);
        this.onGlobalPoolEdit(sectionId);
        this.onStateChange(this.serializeState());
    }

    selectAllInArmedPool(sectionId, cards = []) {
        if (sectionId === "base_mediums") {
            this.selectAllMediums();
            return;
        }
        if (this.isGlobalCanvasSectionLocked(sectionId)) {
            return;
        }
        let pool = this.armedCandidatePools.get(sectionId);
        if (!pool) {
            pool = new Set();
            this.armedCandidatePools.set(sectionId, pool);
        }
        pool.clear();
        for (const id of this._defaultPoolIdsForSection(sectionId, cards)) {
            pool.add(id);
        }
        this.customizedArmedPools.add(sectionId);
        this._clearRolledStateForSection(sectionId);
        this.onGlobalPoolEdit(sectionId);
        this.onStateChange(this.serializeState());
    }

    clearArmedPool(sectionId) {
        if (sectionId === "base_mediums") {
            this.clearMediums();
            return;
        }
        if (this.isGlobalCanvasSectionLocked(sectionId)) {
            return;
        }
        let pool = this.armedCandidatePools.get(sectionId);
        if (!pool) {
            pool = new Set();
            this.armedCandidatePools.set(sectionId, pool);
        }
        pool.clear();
        this.customizedArmedPools.add(sectionId);
        this._clearRolledStateForSection(sectionId);
        this.onGlobalPoolEdit(sectionId);
        this.onStateChange(this.serializeState());
    }

    initArmedPoolsIfEmpty() {
        if (!this.generatorArmed) return;
        if (this.armedMediumPool.size === 0 && !this.customizedArmedPools.has("base_mediums")) {
            this.armedMediumPool = new Set(this.standardMediumCatalog.map(m => m.id));
        }
        for (const [deckId, deck] of this.decks.entries()) {
            if (deckId === "deck_lora_triggers") continue;
            for (const sec of deck.sections || []) {
                const sId = sec.section_id;
                if (sId === "subject_position" || sId === "base_mediums") continue;
                if (!this.customizedArmedPools.has(sId) && !this.armedCandidatePools.has(sId)) {
                    this.armedCandidatePools.set(sId, new Set(this._defaultPoolIdsForSection(sId, sec.cards || [])));
                }
            }
        }
    }
    setRolledMedium(mediumId) {
        this.rolledMedium = mediumId;
    }
    setRolledFraming(cardId) {
        this.rolledFraming = cardId || null;
    }
    setRolledShotFraming(cardId) {
        this.rolledShotFraming = cardId || null;
    }
    setRolledVantage(cardId) {
        this.rolledVantage = cardId || null;
    }
    setRolledLens(cardId) {
        this.rolledLens = cardId || null;
    }
    setRolledTheme(themeId, themeLabel) {
        this.rolledThemeId = themeId || null;
        this.rolledThemeLabel = themeLabel || null;
    }
    _resolveMediumTokenById(mediumId) {
        if (!mediumId || mediumId === "None") return null;
        const entry = this.standardMediumCatalog.find(m => m.id === mediumId || m.card_id === mediumId);
        if (entry && entry.tokens) {
            if (typeof entry.tokens === "string" && entry.tokens.trim()) {
                return entry.tokens.trim();
            }
            if (typeof entry.tokens === "object") {
                const tok = entry.tokens.prose || entry.tokens.natural || entry.tokens.danbooru;
                if (tok && String(tok).trim()) return String(tok).trim();
            }
        }
        const lookupItem = this.cardLookup.get(mediumId);
        if (lookupItem && lookupItem.card) {
            const cardTok = lookupItem.card.tokens;
            if (typeof cardTok === "string" && cardTok.trim()) {
                return cardTok.trim();
            }
            if (cardTok && typeof cardTok === "object") {
                const tok = cardTok.prose || cardTok.natural || cardTok.danbooru;
                if (tok && String(tok).trim()) return String(tok).trim();
            }
        }
        return null;
    }
    getActiveMediumTokens() {
        if (this.generatorArmed) {
            const isClearedPool = this.customizedArmedPools.has("base_mediums") && this.armedMediumPool.size === 0;
            const validRolled = (this.rolledMedium && (this.armedMediumPool.size === 0 || this.armedMediumPool.has(this.rolledMedium)))
                ? this.rolledMedium
                : null;
            const chosenId = validRolled
                || (this.armedMediumPool.size > 0 ? Array.from(this.armedMediumPool)[0] : null)
                || (isClearedPool ? null : this.idleSelectedMedium);
            if (!chosenId) return [];
            const resolved = this._resolveMediumTokenById(chosenId);
            return resolved ? [resolved] : [];
        } else {
            if (!this.idleSelectedMedium) return [];
            const resolved = this._resolveMediumTokenById(this.idleSelectedMedium);
            return resolved ? [resolved] : [];
        }
    }
    // Themes are purely procedural data pools and do not inject virtual deck workspaces
    isMicroChip(cardId) {
        const item = this.cardLookup.get(cardId);
        if (!item) return false;
        const dId = (item.deck_id || "").toLowerCase();
        const sId = (item.section?.section_id || "").toLowerCase();
        const sLabel = (item.section?.section_label || "").toLowerCase();
        return (
            dId.includes("catfish") ||
            sId.includes("catfish") ||
            sId.includes("facial") ||
            sId.includes("gaze") ||
            sId.includes("mouth") ||
            sId.includes("eyes") ||
            sId.includes("micro") ||
            sLabel.includes("micro")
        );
    }
    setActiveTargetBox(boxIndex) {
        this.activeTargetBox = Math.max(0, Math.min(6, boxIndex));
        this.refreshVisibleBadges();
    }
    clearBoxSelections(boxId) {
        for (const [cardId, boxSet] of this.selections.entries()) {
        if (String(cardId).startsWith("card_lora_")) continue;
        if (boxSet.has(boxId)) {
            boxSet.delete(boxId);
            if (boxSet.size === 0) {
            this.selections.delete(cardId);
            }
        }
        }
        this.refreshVisibleBadges();
        this.onStateChange(this.serializeState());
    }
    extractBoxSelections(boxId, silent = true) {
        const extracted = [];
        for (const [cardId, boxSet] of Array.from(this.selections.entries())) {
            if (String(cardId).startsWith("card_lora_")) continue;
            if (boxSet.has(boxId)) {
                extracted.push(cardId);
                boxSet.delete(boxId);
                if (boxSet.size === 0) {
                    this.selections.delete(cardId);
                }
            }
        }
        if (!silent) {
            this.refreshVisibleBadges();
            this.onStateChange(this.serializeState());
        }
        return extracted;
    }
    restoreBoxSelections(boxId, cardIds = [], silent = true) {
        if (!Array.isArray(cardIds) || cardIds.length === 0) return;
        for (const cardId of cardIds) {
            if (!cardId || String(cardId).startsWith("card_lora_")) continue;
            let boxSet = this.selections.get(cardId);
            if (!boxSet) {
                boxSet = new Set();
                this.selections.set(cardId, boxSet);
            }
            boxSet.add(boxId);
        }
        if (!silent) {
            this.refreshVisibleBadges();
            this.onStateChange(this.serializeState());
        }
    }
    remapBoxSelections(idRemap, silent = true) {
        if (!(idRemap instanceof Map)) return;
        for (const [cardId, boxSet] of Array.from(this.selections.entries())) {
            const nextSet = new Set();
            for (const b of boxSet) {
                if (b === 0) {
                    nextSet.add(0);
                } else if (idRemap.has(b)) {
                    nextSet.add(idRemap.get(b));
                }
            }
            if (nextSet.size === 0) {
                this.selections.delete(cardId);
            } else {
                this.selections.set(cardId, nextSet);
            }
        }
        if (this.activeTargetBox > 0) {
            this.activeTargetBox = idRemap.get(this.activeTargetBox) ?? 0;
        }
        if (!silent) {
            this.refreshVisibleBadges();
            this.onStateChange(this.serializeState());
        }
    }
    clearAllRegionalSelections() {
        for (const [cardId, boxSet] of this.selections.entries()) {
        for (let b = 1; b <= 6; b++) {
            boxSet.delete(b);
        }
        if (boxSet.size === 0) {
            this.selections.delete(cardId);
        }
        }
        this.refreshVisibleBadges();
        this.onStateChange(this.serializeState());
    }
    isGlobalOnlyCard(cardId, section) {
        if (
            String(cardId || "").startsWith("card_lora_") ||
            this.cardLookup.get(cardId)?.deck_id === "deck_lora_triggers" ||
            String(section?.section_id || "").startsWith("sec_lora_")
        ) {
            return false;
        }
        const sId = (section?.section_id || "").toLowerCase();
        const sLbl = (section?.section_label || "").toLowerCase();
        if (sId === "subject_position" || sId.includes("subject_position") || sLbl === "subject position") {
            return false;
        }
        if (
            sId.includes("framing") || sLbl.includes("framing") ||
            sId.includes("vantage") || sLbl.includes("vantage") ||
            sId.includes("composition") || sLbl.includes("composition") ||
            sId.includes("optical") || sId.includes("lens") || sId.includes("aperture") ||
            sLbl.includes("optical") || sLbl.includes("lens") || sLbl.includes("aperture") ||
            sId.includes("lighting") || sLbl.includes("lighting")
        ) {
            return true;
        }
        if (
            sId.includes("medium") || sLbl.includes("medium") ||
            sId.includes("style") || sLbl.includes("style") ||
            sId.includes("mood") || sLbl.includes("mood") ||
            sId.includes("color") || sLbl.includes("color") || sLbl.includes("palette")
        ) {
            return true;
        }
        return false;
    }
    _resolveGlobalPillarSection(cardId) {
        if (!cardId || typeof cardId !== "string") return null;
        if (this.standardMediumCatalog.some(m => m.id === cardId)) return "base_mediums";
        const item = this.cardLookup.get(cardId);
        const sId = String(item?.section?.section_id || "").toLowerCase().trim();
        if (GLOBAL_CANVAS_POOL_SECTIONS.has(sId)) return sId;
        if (cardId.startsWith("medium_")) return "base_mediums";
        if (cardId.startsWith("aspect_")) return "framing_ratios";
        if (cardId.startsWith("shot_")) return "shot_framing";
        if (cardId.startsWith("vantage_")) return "vantage_composition";
        if (cardId.startsWith("lens_")) return "lens_aperture";
        return null;
    }
    enforceGlobalCanvasSingleSelection(preferredBySection = null) {
        const preferred = {
            framing_ratios: preferredBySection?.framing_ratios || (this.generatorArmed ? this.rolledFraming : null),
            shot_framing: preferredBySection?.shot_framing || (this.generatorArmed ? this.rolledShotFraming : null),
            vantage_composition: preferredBySection?.vantage_composition || (this.generatorArmed ? this.rolledVantage : null),
            lens_aperture: preferredBySection?.lens_aperture || (this.generatorArmed ? this.rolledLens : null),
        };
        const pillarCards = {
            framing_ratios: [],
            shot_framing: [],
            vantage_composition: [],
            lens_aperture: [],
        };
        for (const [cardId, boxSet] of Array.from(this.selections.entries())) {
            const pillar = this._resolveGlobalPillarSection(cardId);
            if (!pillar) continue;
            if (pillar === "base_mediums") {
                this.selections.delete(cardId);
                continue;
            }
            if (boxSet && boxSet.has(0)) {
                pillarCards[pillar].push(cardId);
            }
        }
        for (const [pillar, ids] of Object.entries(pillarCards)) {
            if (ids.length <= 1) continue;
            const prefId = preferred[pillar];
            const keepId = (prefId && ids.includes(prefId)) ? prefId : ids[ids.length - 1];
            for (const cid of ids) {
                if (cid === keepId) continue;
                const bSet = this.selections.get(cid);
                if (bSet) {
                    bSet.delete(0);
                    if (bSet.size === 0) this.selections.delete(cid);
                }
            }
        }
    }
    setChip(cardId, explicitBox = null, shouldSelect = true) {
        const item = this.cardLookup.get(cardId);
        if (!item) return false;
        const { card, section } = item;
        const pillar = this._resolveGlobalPillarSection(cardId);
        if (pillar === "base_mediums") {
            return this.setMediumSelection(cardId, Boolean(shouldSelect));
        }
        let targetBox = explicitBox !== null ? explicitBox : this.activeTargetBox;
        if (this.isGlobalOnlyCard(cardId, section)) {
        targetBox = 0;
        } else {
        targetBox = Math.max(0, Math.min(6, targetBox));
        }
        let boxSet = this.selections.get(cardId);
        if (!boxSet) {
            boxSet = new Set();
            this.selections.set(cardId, boxSet);
        }
        if (!shouldSelect) {
            boxSet.delete(targetBox);
            if (boxSet.size === 0) {
                this.selections.delete(cardId);
            }
        } else {
            const isExclusive = section.mutually_exclusive !== false || Boolean(pillar);
            if (isExclusive && Array.isArray(section.cards)) {
                for (const sibling of section.cards) {
                    const siblingId = sibling.card_id || sibling.id;
                    if (siblingId && siblingId !== cardId && this.selections.has(siblingId)) {
                        const siblingSet = this.selections.get(siblingId);
                        siblingSet.delete(targetBox);
                        if (siblingSet.size === 0) {
                            this.selections.delete(siblingId);
                        }
                    }
                }
            }
            boxSet.add(targetBox);
            if (pillar && targetBox === 0) {
                this.enforceGlobalCanvasSingleSelection({ [pillar]: cardId });
            }
            this._handleTelemetryBridges(card);
        }
        this.onStateChange(this.serializeState());
        return shouldSelect;
    }
    toggleChip(cardId, explicitBox = null) {
        const item = this.cardLookup.get(cardId);
        if (!item) return false;
        const { card, section } = item;
        let targetBox = explicitBox !== null ? explicitBox : this.activeTargetBox;
        if (this.isGlobalOnlyCard(cardId, section)) {
            targetBox = 0;
        } else {
            targetBox = Math.max(0, Math.min(6, targetBox));
        }
        let boxSet = this.selections.get(cardId);
        if (!boxSet) {
            boxSet = new Set();
            this.selections.set(cardId, boxSet);
        }
        const isCurrentlyActive = boxSet.has(targetBox);
        return this.setChip(cardId, targetBox, !isCurrentlyActive);
    }
    _handleTelemetryBridges(card) {
        if (card.aspect_ratio) {
            this.onAspectUpdate(card.aspect_ratio);
        }
        if (typeof card.box_count === "number" && card.box_count > 0) {
            this.onCastSpawn(card.box_count);
        }
        if (card.catfish_intent) {
            this.onExpressionUpdate(card.catfish_intent);
        }
    }
    setGeneratorArmed(isArmed) {
        const wasArmed = this.generatorArmed;
        this.generatorArmed = Boolean(isArmed);
        if (this.generatorArmed) {
            if (this.themeSelectionMode === "ALL" || this.activeThemeFilters.size === 0) {
                this.hydrateAllThemes();
            }
            // Populate candidate pools when armed; locked Global Canvas sections always roll from full pools
            for (const [deckId, deck] of this.decks.entries()) {
                if (deckId === "deck_lora_triggers") continue;
                for (const sec of deck.sections || []) {
                    const sId = sec.section_id;
                    if (sId === "subject_position" || sId === "base_mediums") continue;
                    if (GLOBAL_CANVAS_LOCKED_WHEN_ARMED_SECTIONS.has(sId)) {
                        this.customizedArmedPools.delete(sId);
                        this.armedCandidatePools.set(sId, new Set(this._defaultPoolIdsForSection(sId, sec.cards || [])));
                        continue;
                    }
                    const pool = this.armedCandidatePools.get(sId);
                    if (!this.customizedArmedPools.has(sId) && (!pool || pool.size === 0)) {
                        this.armedCandidatePools.set(sId, new Set(this._defaultPoolIdsForSection(sId, sec.cards || [])));
                    }
                }
            }
            // When newly armed from IDLE, start with all 4 base mediums selected so the user can toggle any off
            if (!wasArmed || (this.armedMediumPool.size === 0 && !this.customizedArmedPools.has("base_mediums"))) {
                this.armedMediumPool = new Set(this.standardMediumCatalog.map(m => m.id));
                this.customizedArmedPools.delete("base_mediums");
            }
        } else {
            this.rolledMedium = null;
            this.rolledFraming = null;
            this.rolledShotFraming = null;
            this.rolledVantage = null;
            this.rolledLens = null;
            this.rolledThemeId = null;
            this.rolledThemeLabel = null;
            // Purge rolled-only selections so IDLE mode reverts cleanly to manual single-pick
            if (this.rolledCards && this.rolledCards.size > 0) {
                for (const rolledId of Array.from(this.rolledCards)) {
                    if (String(rolledId).startsWith("card_lora_")) continue;
                    this.selections.delete(rolledId);
                }
                this.rolledCards.clear();
            }
        }
        this.updateGeneratorControlsVisibility();
        this.refreshVisibleBadges();
        this.onStateChange(this.serializeState());
    }
    toggleThemeFilter(themeTag) {
        if (!themeTag) return false;
        const tag = themeTag.toLowerCase().trim();
        this.themeSelectionMode = "CUSTOM";
        if (this.activeThemeFilters.has(tag)) {
            this.activeThemeFilters.delete(tag);
        } else {
            this.activeThemeFilters.add(tag);
        }
        this.onStateChange(this.serializeState());
        return this.activeThemeFilters.has(tag);
    }
    clearThemeFilters() {
        this.activeThemeFilters.clear();
        this.themeSelectionMode = "CUSTOM";
        this.rolledThemeId = null;
        this.rolledThemeLabel = null;
        this.onStateChange(this.serializeState());
    }
    selectAllInSection(deckId, sectionId) {
        const deck = this.decks.get(deckId);
        if (!deck) return;
        const section = (deck.sections || []).find(s => s.section_id === sectionId);
        if (!section || section.mutually_exclusive) return;
        for (const card of section.cards || []) {
            const cardId = card.card_id || card.id;
            let boxSet = this.selections.get(cardId);
            if (!boxSet) {
                boxSet = new Set();
                this.selections.set(cardId, boxSet);
            }
            const targetBox = this.isGlobalOnlyCard(cardId, section) ? 0 : this.activeTargetBox;
            boxSet.add(targetBox);
        }
        this.onStateChange(this.serializeState());
    }
    clearSection(deckId, sectionId, explicitBox = null) {
        if (sectionId === "base_mediums") {
            this.clearMediums();
            return;
        }
        const deck = this.decks.get(deckId);
        if (!deck) return;
        const section = (deck.sections || []).find(s => s.section_id === sectionId);
        if (!section) return;
        for (const card of section.cards || []) {
            const cardId = card.card_id || card.id;
            if (this.selections.has(cardId)) {
                if (explicitBox === "ALL") {
                    this.selections.delete(cardId);
                } else {
                    const boxSet = this.selections.get(cardId);
                    const targetBox = explicitBox !== null ? explicitBox : this.activeTargetBox;
                    boxSet.delete(targetBox);
                    if (boxSet.size === 0) {
                        this.selections.delete(cardId);
                    }
                }
            }
        }
        this.onStateChange(this.serializeState());
    }
    getCardTokenText(cardId, dialect = "STANDARD") {
        if (!cardId || typeof cardId !== "string" || cardId.startsWith("vcard_") || cardId === "lens_none") {
            return "";
        }
        const item = this.cardLookup.get(cardId);
        if (!item || !item.card) return "";
        const c = item.card;
        const dialectUpper = String(dialect || "STANDARD").toUpperCase();
        const isBooru = /BOORU|PONY|ANIME|ILLUSTRIOUS|NOOB/.test(dialectUpper);
        if (c.tokens) {
            if (typeof c.tokens === "string") {
                return c.tokens.replace(/\[\d+:\d+\]/g, "").trim();
            }
            if (typeof c.tokens === "object") {
                const cand = isBooru
                    ? (c.tokens.booru || c.tokens.danbooru || c.tokens.tags || c.tokens.prose || c.tokens.natural)
                    : (c.tokens.prose || c.tokens.natural || c.tokens.booru || c.tokens.danbooru);
                if (cand && String(cand).trim()) {
                    return String(cand).replace(/\[\d+:\d+\]/g, "").trim();
                }
                return "";
            }
        }
        if (c.label && String(c.label).trim()) {
            return String(c.label).replace(/^★\s*/, "").replace(/\[\d+:\d+\]/g, "").trim();
        }
        return "";
    }
    serializeState() {
        this.enforceGlobalCanvasSingleSelection();
        const serialized = [];
        const seenGlobalPillars = new Set();
        for (const [card_id, boxSet] of this.selections.entries()) {
            if (!card_id || card_id.startsWith("vcard_") || card_id === "lens_none") continue;
            const pillar = this._resolveGlobalPillarSection(card_id);
            if (pillar === "base_mediums") continue;
            if (pillar && boxSet.has(0)) {
                if (seenGlobalPillars.has(pillar)) continue;
                seenGlobalPillars.add(pillar);
            }
            const tokenText = this.getCardTokenText(card_id);
            if (!tokenText) continue;
            const isManualUserChoice = !this.rolledCards.has(card_id);
            for (const target_box of boxSet) {
                if (target_box <= 6) {
                    serialized.push({
                        card_id,
                        target_box,
                        token: tokenText,
                        locked: isManualUserChoice,
                        manual: isManualUserChoice
                    });
                }
            }
        }
        const serializedPools = {};
        for (const [sId, poolSet] of this.armedCandidatePools.entries()) {
            serializedPools[sId] = Array.from(poolSet);
        }
        return {
            selections: serialized,
            active_themes: Array.from(this.activeThemeFilters),
            theme_selection_mode: this.themeSelectionMode,
            idle_selected_medium: this.idleSelectedMedium,
            armed_medium_pool: Array.from(this.armedMediumPool),
            armed_candidate_pools: serializedPools,
            customized_armed_pools: Array.from(this.customizedArmedPools),
            rolled_medium: this.rolledMedium,
            rolled_framing: this.rolledFraming,
            rolled_shot_framing: this.rolledShotFraming,
            rolled_vantage: this.rolledVantage,
            rolled_lens: this.rolledLens,
            rolled_theme: this.rolledThemeId,
            rolled_theme_label: this.rolledThemeLabel,
            content_rating: this.contentRating,
            generator_armed: this.generatorArmed,
            active_target_box: this.activeTargetBox,
            symbiosis_active: this.symbiosisActive
        };
    }
    loadState(state = {}) {
        this.selections.clear();
        this.activeThemeFilters.clear();
        this.armedMediumPool.clear();
        this.armedCandidatePools.clear();
        this.customizedArmedPools.clear();
        if (Array.isArray(state.selections)) {
            for (const item of state.selections) {
                if (!item.card_id || item.card_id.startsWith("vcard_") || item.card_id === "lens_none") continue;
                let boxSet = this.selections.get(item.card_id);
                if (!boxSet) {
                    boxSet = new Set();
                    this.selections.set(item.card_id, boxSet);
                }
                const b = typeof item.target_box === "number" ? item.target_box : 0;
                if (b <= 6) boxSet.add(b);
            }
        }
        if (Array.isArray(state.active_themes)) {
            for (const t of state.active_themes) {
                if (t) this.activeThemeFilters.add(t.toLowerCase().trim());
            }
        }
        if (state.idle_selected_medium && state.idle_selected_medium !== "None") {
            this.idleSelectedMedium = state.idle_selected_medium;
        } else {
            this.idleSelectedMedium = null;
        }
        if (Array.isArray(state.customized_armed_pools)) {
            for (const sId of state.customized_armed_pools) {
                if (sId) this.customizedArmedPools.add(sId);
            }
        }
        if (Array.isArray(state.armed_medium_pool)) {
            for (const m of state.armed_medium_pool) {
                if (m && m !== "None") this.armedMediumPool.add(m);
            }
        }
        if (state.armed_candidate_pools && typeof state.armed_candidate_pools === "object") {
            for (const [sId, arr] of Object.entries(state.armed_candidate_pools)) {
                if (Array.isArray(arr)) {
                    this.armedCandidatePools.set(sId, new Set(arr.filter(Boolean)));
                }
            }
        }
        this.rolledMedium = state.rolled_medium || null;
        this.rolledFraming = state.rolled_framing || null;
        this.rolledShotFraming = state.rolled_shot_framing || null;
        this.rolledVantage = state.rolled_vantage || null;
        this.rolledLens = state.rolled_lens || null;
        this.rolledThemeId = state.rolled_theme || null;
        this.rolledThemeLabel = state.rolled_theme_label || null;
        this.themeSelectionMode = state.theme_selection_mode || (this.activeThemeFilters.size > 0 ? "CUSTOM" : "ALL");
        this.contentRating = state.content_rating || "SFW Only";
        this.nsfwEnabled = this.contentRating !== "SFW Only";
        this.generatorArmed = Boolean(state.generator_armed);
        if (this.generatorArmed) {
            if (this.armedMediumPool.size === 0 && !this.customizedArmedPools.has("base_mediums")) {
                for (const m of this.standardMediumCatalog) {
                    this.armedMediumPool.add(m.id);
                }
            }
            this.initArmedPoolsIfEmpty();
        }
        this.activeTargetBox = typeof state.active_target_box === "number" ? Math.min(6, state.active_target_box) : 0;
        this.symbiosisActive = Boolean(state.symbiosis_active);
        this.enforceGlobalCanvasSingleSelection();
        this.validateThemeFiltersAgainstRating();
        this.onStateChange(this.serializeState());
    }
    renderDeckWorkspace(deckId, containerElement) {
        if (!containerElement) return;
        containerElement.innerHTML = "";
        const deck = this.decks.get(deckId);
        if (!deck) return;
        const deckWrapper = document.createElement("div");
        deckWrapper.className = "ssg-deck-workspace";
        deckWrapper.style.cssText = "display: flex; flex-direction: column; gap: 8px; padding: 4px 0; overflow: visible; box-sizing: border-box;";

        // Guarantee Lens & Aperture always renders last at the very bottom of Global Canvas
        const rawSections = Array.isArray(deck.sections) ? deck.sections : [];
        const orderedSections = [
            ...rawSections.filter(s => s.section_id !== "lens_aperture"),
            ...rawSections.filter(s => s.section_id === "lens_aperture")
        ];

        for (const section of orderedSections) {
            const sId = section.section_id || "";
            const isLoraSection = deckId === "deck_lora_triggers" || sId.startsWith("sec_lora_");
            const isMediumSection = !isLoraSection && (sId === "base_mediums" || sId.toLowerCase().includes("medium"));
            const isLensSection = !isLoraSection && sId === "lens_aperture";
            const isGlobalPoolSection = !isLoraSection && (GLOBAL_CANVAS_POOL_SECTIONS.has(sId) || isMediumSection);
            const isLockedArmedGlobal = !isLoraSection && !isMediumSection && this.isGlobalCanvasSectionLocked(sId);
            const isExclusive = Boolean(section.mutually_exclusive);
            const isArmed = this.generatorArmed;

            const cardPanel = document.createElement("div");
            cardPanel.className = isLockedArmedGlobal ? "ssg-deck-card ssg-armed-locked" : "ssg-deck-card";
            cardPanel.dataset.sectionId = sId;
            cardPanel.dataset.armedLocked = isLockedArmedGlobal ? "true" : "false";
            cardPanel.style.cssText = `background: #101419; border: 1px solid #1E293B; border-radius: 5px; padding: 10px; display: flex; flex-direction: column; gap: 6px; overflow: visible; opacity: ${isLockedArmedGlobal ? "0.42" : "1.0"}; cursor: ${isLockedArmedGlobal ? "not-allowed" : "default"}; transition: opacity 0.15s ease;`;
            if (isLockedArmedGlobal) {
                cardPanel.title = "Locked while Generator is Armed (Auto-Rolled)";
            }
            const headerRow = document.createElement("div");
            headerRow.style.cssText = "display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1E2530; padding-bottom: 4px;";
            const title = document.createElement("span");
            title.className = "ssg-deck-card-title";
            title.textContent = section.section_label || section.section_id;
            headerRow.appendChild(title);
            const controls = document.createElement("div");
            controls.className = "ssg-card-actions";
            controls.style.cssText = `display: flex; gap: 4px; align-items: center;${isLockedArmedGlobal ? " pointer-events: none;" : ""}`;
            if (!isExclusive || (isMediumSection && isArmed)) {
                const allBtn = document.createElement("button");
                allBtn.textContent = "All";
                allBtn.className = "ssg-action-all-btn";
                if (isGlobalPoolSection) {
                    const allInteractive = isArmed && !isLockedArmedGlobal;
                    allBtn.disabled = !allInteractive;
                    allBtn.style.cssText = `font-size: 9px; padding: 2px 7px; border-radius: 3px; cursor: ${allInteractive ? "pointer" : "not-allowed"}; font-weight: bold; border: 1px solid ${allInteractive ? "#00FF66" : "#334155"}; background: ${allInteractive ? "rgba(0, 255, 102, 0.2)" : "rgba(51, 65, 85, 0.2)"}; color: ${allInteractive ? "#00FF66" : "#64748B"}; opacity: ${allInteractive ? "1.0" : "0.45"}; transition: all 0.15s ease;`;
                    allBtn.onclick = (e) => {
                        e.stopPropagation();
                        if (!this.generatorArmed || this.isGlobalCanvasSectionLocked(sId)) return;
                        if (isMediumSection) {
                            this.selectAllMediums();
                        } else {
                            this.selectAllInArmedPool(sId, section.cards || []);
                        }
                        this.refreshVisibleBadges(cardPanel);
                    };
                } else {
                    allBtn.style.cssText = "font-size: 9px; padding: 2px 7px; background: rgba(0, 229, 255, 0.1); border: 1px solid rgba(0, 229, 255, 0.3); color: #00E5FF; border-radius: 3px; cursor: pointer;";
                    allBtn.onclick = (e) => {
                        e.stopPropagation();
                        this.selectAllInSection(deckId, sId);
                        this.refreshVisibleBadges(cardPanel);
                    };
                }
                controls.appendChild(allBtn);
            }
            const clearBtn = document.createElement("button");
            clearBtn.textContent = "Clear";
            clearBtn.className = "ssg-action-clear-btn";
            clearBtn.disabled = isLockedArmedGlobal;
            clearBtn.style.cssText = `font-size: 9px; padding: 2px 7px; background: rgba(239, 68, 68, 0.15); border: 1px solid #EF4444; color: #EF4444; border-radius: 3px; cursor: ${isLockedArmedGlobal ? "not-allowed" : "pointer"}; opacity: ${isLockedArmedGlobal ? "0.45" : "1.0"};${isLockedArmedGlobal ? " pointer-events: none;" : ""}`;
            clearBtn.onclick = (e) => {
                e.stopPropagation();
                if (this.isGlobalCanvasSectionLocked(sId)) return;
                if (isMediumSection) {
                    this.clearMediums();
                } else if (isGlobalPoolSection && this.generatorArmed) {
                    this.clearArmedPool(sId);
                } else {
                    this.clearSection(deckId, sId, isGlobalPoolSection ? "ALL" : null);
                }
                this.refreshVisibleBadges(isMediumSection ? deckWrapper : cardPanel);
            };
            controls.appendChild(clearBtn);
            headerRow.appendChild(controls);
            cardPanel.appendChild(headerRow);
            const chipGrid = document.createElement("div");
            chipGrid.className = "ssg-deck-chip-group";
            chipGrid.style.cssText = `display: flex; flex-direction: column; width: 100%; gap: 3px; padding-top: 2px; box-sizing: border-box;${isLockedArmedGlobal ? " pointer-events: none;" : ""}`;
            const cardList = isMediumSection ? this.standardMediumCatalog : (section.cards || []);
            for (const card of cardList) {
                const cardId = card.card_id || card.id;
                const chip = document.createElement("button");
                chip.className = "ssg-deck-chip";
                chip.dataset.cardId = cardId;
                chip.dataset.sectionId = sId;
                chip.disabled = isLockedArmedGlobal;
                chip.style.cssText = `position: relative; display: flex; width: 100%; justify-content: space-between; align-items: center; padding: 4px 8px; font-size: 10px; cursor: ${isLockedArmedGlobal ? "not-allowed" : "pointer"}; user-select: none; border-radius: 3px; box-sizing: border-box; transition: border-color 0.12s ease, background 0.12s ease; text-align: left;${isLockedArmedGlobal ? " pointer-events: none;" : ""}`;
                const label = document.createElement("span");
                label.textContent = card.label || cardId;
                label.style.cssText = "overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; margin-right: 6px;";
                chip.appendChild(label);
                const badgeContainer = document.createElement("span");
                badgeContainer.className = "ssg-chip-badge-dock";
                badgeContainer.style.cssText = "display: inline-flex; gap: 3px; align-items: center; flex-shrink: 0;";
                chip.appendChild(badgeContainer);
                chip.onclick = (e) => {
                    e.stopPropagation();
                    if (this.isGlobalCanvasSectionLocked(sId)) return;
                    if (isMediumSection) {
                        this.toggleMediumSelection(cardId);
                    } else if (isGlobalPoolSection && this.generatorArmed) {
                        this.toggleArmedPoolCard(sId, cardId);
                    } else if (isLensSection && cardId === "lens_none") {
                        this.clearSection(deckId, sId, "ALL");
                    } else if (sId === "shot_framing" && cardId === "shot_auto") {
                        this.clearSection(deckId, sId, "ALL");
                    } else {
                        this.toggleChip(cardId, isGlobalPoolSection ? 0 : null);
                    }
                    this.refreshVisibleBadges(isMediumSection ? deckWrapper : cardPanel);
                };
                this.updateChipVisual(chip, cardId);
                chipGrid.appendChild(chip);
            }
            cardPanel.appendChild(chipGrid);
            if (isLensSection) {
                const legend = document.createElement("div");
                legend.className = "ssg-lens-aperture-legend";
                legend.style.cssText = "margin-top: 4px; padding: 6px 8px; background: #0B0F15; border: 1px solid #1E293B; border-radius: 4px; font-family: 'Courier New', Courier, monospace; font-size: 9px; line-height: 1.45; color: #94A3B8; display: flex; flex-direction: column; gap: 1px;";
                for (const [spec, desc] of LENS_LEGEND_ROWS) {
                    const row = document.createElement("div");
                    row.style.cssText = "white-space: nowrap; overflow: hidden; text-overflow: ellipsis;";
                    row.innerHTML = `<span style="color: #E2E8F0; font-weight: bold;">${spec}</span> <span style="color: #64748B;">—</span> ${desc}`;
                    legend.appendChild(row);
                }
                cardPanel.appendChild(legend);
            }
            deckWrapper.appendChild(cardPanel);
        }
        containerElement.appendChild(deckWrapper);
        this.refreshVisibleBadges(containerElement);
    }
    updateChipVisual(chipElement, cardId) {
        if (!chipElement) return;
        const isMedium = this.standardMediumCatalog.some(m => m.id === cardId);
        const lookupItem = this.cardLookup.get(cardId);
        const sectionId = chipElement.dataset.sectionId || lookupItem?.section?.section_id || (isMedium ? "base_mediums" : "");
        const isGlobalPoolSection = GLOBAL_CANVAS_POOL_SECTIONS.has(sectionId);
        const isLockedArmedGlobal = !isMedium && this.isGlobalCanvasSectionLocked(sectionId);
        const badgeDock = chipElement.querySelector(".ssg-chip-badge-dock");
        if (badgeDock) badgeDock.innerHTML = "";
        if (isLockedArmedGlobal) {
            const rolledForSection = (
                (sectionId === "framing_ratios" && this.rolledFraming === cardId) ||
                (sectionId === "shot_framing" && this.rolledShotFraming === cardId) ||
                (sectionId === "vantage_composition" && this.rolledVantage === cardId) ||
                (sectionId === "lens_aperture" && this.rolledLens === cardId)
            );
            chipElement.disabled = true;
            chipElement.style.cursor = "not-allowed";
            chipElement.style.pointerEvents = "none";
            if (rolledForSection) {
                chipElement.classList.add("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "rgba(0, 255, 102, 0.45)";
                chipElement.style.background = "rgba(0, 255, 102, 0.10)";
                chipElement.style.color = "#CBD5E1";
                chipElement.style.boxShadow = "none";
            } else {
                chipElement.classList.remove("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "#1E293B";
                chipElement.style.background = "#12171E";
                chipElement.style.color = "#64748B";
                chipElement.style.boxShadow = "none";
            }
            return;
        }
        chipElement.disabled = false;
        chipElement.style.cursor = "pointer";
        chipElement.style.pointerEvents = "";
        if (this.generatorArmed && isMedium) {
            const isSelected = this.armedMediumPool.has(cardId);
            if (isSelected) {
                chipElement.classList.add("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "#00FF66";
                chipElement.style.background = "rgba(0, 255, 102, 0.2)";
                chipElement.style.color = "#FFFFFF";
                chipElement.style.boxShadow = "0 0 6px rgba(0, 255, 102, 0.35)";
            } else {
                chipElement.classList.remove("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "#242C37";
                chipElement.style.background = "#161B22";
                chipElement.style.color = "#94A3B8";
                chipElement.style.boxShadow = "none";
            }
            return;
        }
        if (isMedium) {
            const isSelected = (this.idleSelectedMedium === cardId);
            if (isSelected) {
                chipElement.classList.add("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "#00E5FF";
                chipElement.style.background = "rgba(0, 229, 255, 0.2)";
                chipElement.style.color = "#FFFFFF";
                chipElement.style.boxShadow = "0 0 6px rgba(0, 229, 255, 0.35)";
            } else {
                chipElement.classList.remove("active");
                chipElement.style.opacity = "1.0";
                chipElement.style.borderColor = "#242C37";
                chipElement.style.background = "#161B22";
                chipElement.style.color = "#94A3B8";
                chipElement.style.boxShadow = "none";
            }
            return;
        }
        const boxSet = this.selections.get(cardId);
        if (!boxSet || boxSet.size === 0) {
            chipElement.classList.remove("active");
            chipElement.style.opacity = "1.0";
            chipElement.style.borderColor = "#242C37";
            chipElement.style.background = "#161B22";
            chipElement.style.color = "#94A3B8";
            chipElement.style.boxShadow = "none";
            return;
        }
        const isAssignedToActiveBox = isGlobalPoolSection ? boxSet.has(0) : boxSet.has(this.activeTargetBox);
        chipElement.classList.add("active");
        const AW_BLUE = "#00E5FF";
        if (isAssignedToActiveBox) {
            chipElement.style.opacity = "1.0";
            chipElement.style.borderColor = AW_BLUE;
            chipElement.style.background = "rgba(0, 229, 255, 0.2)";
            chipElement.style.color = "#FFFFFF";
            chipElement.style.boxShadow = "0 0 6px rgba(0, 229, 255, 0.35)";
        } else {
            chipElement.style.opacity = "0.35";
            chipElement.style.borderColor = "#1E293B";
            chipElement.style.background = "rgba(0, 229, 255, 0.08)";
            chipElement.style.color = "#64748B";
            chipElement.style.boxShadow = "none";
        }
        if (badgeDock) {
        const sortedBoxes = Array.from(boxSet).filter(b => b <= 6).sort((a, b) => a - b);
        const REG_LABELS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };
        for (const boxIdx of sortedBoxes) {
            const dot = document.createElement("span");
            const col = this.rainbowColors[boxIdx] || "#FFFFFF";
            const label = boxIdx === 0 ? "Global" : (REG_LABELS[boxIdx] || String(boxIdx));
            dot.style.cssText = `width: 6px; height: 6px; border-radius: 50%; background: ${col}; display: inline-block; box-shadow: 0 0 3px ${col}; flex-shrink: 0;`;
            dot.title = boxIdx === 0 ? "Global Base (Box 0)" : `Region ${label}`;
            badgeDock.appendChild(dot);
        }
        }
    }
    refreshVisibleBadges(rootElement = (typeof document !== "undefined" ? document : null)) {
        if (!rootElement || typeof rootElement.querySelectorAll !== "function") return;
        const chips = rootElement.querySelectorAll(".ssg-deck-chip[data-card-id]");
        for (const chip of chips) {
            const cardId = chip.dataset.cardId;
            if (cardId) this.updateChipVisual(chip, cardId);
        }
    }
    updateGeneratorControlsVisibility() {
        if (typeof document === "undefined") return;
        const isArmed = this.generatorArmed;
        for (const sId of GLOBAL_CANVAS_POOL_SECTIONS) {
            const isLocked = this.isGlobalCanvasSectionLocked(sId);
            const panels = document.querySelectorAll(`.ssg-deck-card[data-section-id="${sId}"]`);
            for (const panel of panels) {
                panel.classList.toggle("ssg-armed-locked", isLocked);
                panel.dataset.armedLocked = isLocked ? "true" : "false";
                panel.style.opacity = isLocked ? "0.42" : "1.0";
                panel.style.cursor = isLocked ? "not-allowed" : "default";
                panel.title = isLocked ? "Locked while Generator is Armed (Auto-Rolled)" : "";

                const actions = panel.querySelector(".ssg-card-actions");
                if (actions) actions.style.pointerEvents = isLocked ? "none" : "";
                const chipGroup = panel.querySelector(".ssg-deck-chip-group");
                if (chipGroup) chipGroup.style.pointerEvents = isLocked ? "none" : "";

                const allBtn = panel.querySelector(".ssg-action-all-btn");
                if (allBtn) {
                    const allInteractive = isArmed && !isLocked;
                    allBtn.disabled = !allInteractive;
                    allBtn.style.cursor = allInteractive ? "pointer" : "not-allowed";
                    allBtn.style.borderColor = allInteractive ? "#00FF66" : "#334155";
                    allBtn.style.background = allInteractive ? "rgba(0, 255, 102, 0.2)" : "rgba(51, 65, 85, 0.2)";
                    allBtn.style.color = allInteractive ? "#00FF66" : "#64748B";
                    allBtn.style.opacity = allInteractive ? "1.0" : "0.45";
                }
                const clearBtn = panel.querySelector(".ssg-action-clear-btn");
                if (clearBtn) {
                    clearBtn.disabled = isLocked;
                    clearBtn.style.cursor = isLocked ? "not-allowed" : "pointer";
                    clearBtn.style.opacity = isLocked ? "0.45" : "1.0";
                    clearBtn.style.pointerEvents = isLocked ? "none" : "";
                }
                const chips = panel.querySelectorAll(".ssg-deck-chip");
                for (const chip of chips) {
                    chip.disabled = isLocked;
                    chip.style.cursor = isLocked ? "not-allowed" : "pointer";
                    chip.style.pointerEvents = isLocked ? "none" : "";
                }
            }
        }
    }
}
