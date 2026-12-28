// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_compiler.js
// Status: Client-Side Positive, Negative & Regional Box Prompt Compiler
// ==========================================================================

/**
 * SSG Smart Modules - Prompt Compiler & Token Assembly
 * File: ./web/js/engines/ssg_lip_service_compiler.js
 */

export function isBooruDialect(dialectKey = "STANDARD") {
    const dUpper = String(dialectKey || "STANDARD").toUpperCase();
    return /BOORU|PONY|ANIME|ILLUSTRIOUS|NOOB|SCORE/.test(dUpper);
}

export function isPonyDialect(dialectKey = "STANDARD") {
    const dUpper = String(dialectKey || "STANDARD").toUpperCase();
    return /PONY|SCORE/.test(dUpper);
}

const CLIP_UNET_FAMILY_RE = /^(?:sd15|sd1\.?5|sd2|sdxl|pony|illustrious|noob|kolors|animatediff_sd)/i;

export function isClipBasedUnet(nodeOrFamily = null, dialectKey = "STANDARD") {
    if (isBooruDialect(dialectKey) || isPonyDialect(dialectKey)) return true;
    const rawFamily = typeof nodeOrFamily === "string"
        ? nodeOrFamily
        : (nodeOrFamily?.upstreamFamily || nodeOrFamily?.family_key || "");
    const fam = String(rawFamily || "").toLowerCase().trim();
    if (fam) {
        if (CLIP_UNET_FAMILY_RE.test(fam)) return true;
        if (/(?:flux|qwen|krea|sana|lumina|chroma|sd3|z_image|zimage|moss|ernie|anima|ideogram|hunyuan|wan|ltx|mochi|cogvideo|cosmos|kandinsky|minimax)/i.test(fam)) {
            return false;
        }
    }
    const spec = (typeof window !== "undefined" && fam) ? window.SSG_TAXONOMY_CACHE?.[fam] : null;
    if (spec) {
        const ch = Number(spec.latent_channels || 4);
        const hasShift = Boolean(spec.flowmatch_shift);
        const clipName = String(spec.primary_clip || "");
        return ch === 4 && !hasShift && /clip/i.test(clipName);
    }
    return String(dialectKey || "STANDARD").toUpperCase() === "STANDARD";
}

export function resolvePerspectiveDepthCue(depth = "FG", isTightFramed = false) {
    if (isTightFramed) return "";
    const plane = String(depth || "FG").toUpperCase().trim();
    if (plane === "MG" || plane === "BG") return "in the midground";
    return "in the foreground";
}

const VERBOSE_WARDROBE_ADJ_RE = /\b(?:intricately|ornately|heavily|lightly|delicately|elaborately|stylishly|beautifully|exquisitely|weathered|distressed|tailored|oversized|cropped|faded|vintage|dark-toned|muted-color|textured|minimalist|embroidered|decorated|patterned|ruffled|layered|flowing|billowing|fitted|tailored|structured|sleek|plush|ribbed|quilted|pleated|draped|tattered|worn|polished|matte|glossy|shimmering|luminous|trimmed|accented|adorned|belted|strapped)\b/gi;

function condenseWardrobeTag(tag = "") {
    const clean = String(tag || "").trim();
    if (!clean) return "";
    const condensed = clean
        .replace(VERBOSE_WARDROBE_ADJ_RE, "")
        .replace(/\s+with\s+[^,]+$/i, "")
        .replace(/\s{2,}/g, " ")
        .replace(/^[\s,-]+|[\s,-]+$/g, "")
        .trim();
    return condensed || clean;
}

const RATIO_BRACKET_RE = /\[\s*\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?\s*\]/g;

function stripRatioBrackets(text) {
    return String(text || "").replace(RATIO_BRACKET_RE, "").replace(/\s+,/g, ",").replace(/\s{2,}/g, " ").trim();
}

export function extractDialectValue(entry, dialectKey = "STANDARD") {
    if (!entry) return "";
    if (typeof entry === "string") {
        return stripRatioBrackets(entry);
    }
    if (typeof entry !== "object") return "";
    const booruMode = isBooruDialect(dialectKey);
    const order = booruMode
        ? ["booru", "danbooru", "tags", "prompt", "prose", "natural"]
        : ["prose", "natural", "prompt", "booru", "danbooru", "tags"];
    for (const k of order) {
        if (typeof entry[k] === "string" && entry[k].trim()) {
            return stripRatioBrackets(entry[k]);
        }
    }
    if (entry.tokens) {
        return resolveDialectCardToken(entry, dialectKey);
    }
    return "";
}

export function formatPonyTags(text, options = {}) {
    const { prependBaseline = null } = options || {};
    const rawParts = [];
    if (Array.isArray(prependBaseline)) {
        for (const p of prependBaseline) {
            if (typeof p === "string" && p.trim()) {
                rawParts.push(...p.split(",").map(s => s.trim()).filter(Boolean));
            }
        }
    } else if (typeof prependBaseline === "string" && prependBaseline.trim()) {
        rawParts.push(...prependBaseline.split(",").map(s => s.trim()).filter(Boolean));
    }
    if (typeof text === "string" && text.trim()) {
        rawParts.push(...text.split(",").map(s => s.trim()).filter(Boolean));
    }

    const seen = new Set();
    const out = [];
    for (const raw of rawParts) {
        const clean = raw.replace(/\s+/g, " ").trim();
        if (!clean || clean.startsWith("vcard_")) continue;
        const low = clean.toLowerCase();
        let formatted;
        if (low.startsWith("score_") || low.startsWith("source_") || low.startsWith("rating_")) {
            formatted = clean;
        } else {
            const weightMatch = clean.match(/^(\(+)([^:()]+)(:[0-9.]+)?(\)+)$/);
            if (weightMatch) {
                const inner = weightMatch[2].trim().replace(/\s+/g, "_");
                formatted = `${weightMatch[1]}${inner}${weightMatch[3] || ""}${weightMatch[4]}`;
            } else {
                formatted = clean.replace(/\s+/g, "_");
            }
        }
        const key = formatted.toLowerCase();
        if (!seen.has(key)) {
            seen.add(key);
            out.push(formatted);
        }
    }
    return out.join(", ");
}

export function estimateClipTokens(text = "") {
    if (!text || typeof text !== "string") return 0;
    const tags = text.split(",").map(t => t.trim()).filter(Boolean);
    let total = 0;
    for (let i = 0; i < tags.length; i++) {
        const words = tags[i].split(/[\s_/()-]+/).filter(Boolean);
        total += Math.max(1, Math.ceil(words.length * 1.25)) + (i < tags.length - 1 ? 1 : 0);
    }
    return total;
}

export function enforceRegionalClipTokenBudget(buckets = {}, dialectKey = "BOORU", maxTokens = 72) {
    const splitClean = (arr) => {
        const res = [];
        for (const item of (arr || [])) {
            if (!item || typeof item !== "string") continue;
            for (const seg of item.split(",")) {
                const s = seg.trim();
                if (s && !s.startsWith("vcard_")) res.push(s);
            }
        }
        return res;
    };

    // Protected Core: ★ Primary Anchor, Core ◆ physical tags, perspective depth cue, theme wardrobe
    const primaryAnchorTags = splitClean(buckets.primaryAnchor || buckets.identity);
    const corePhysTags = splitClean(buckets.corePhysical);
    const depthCueTags = splitClean(buckets.depthCue);
    let wardrobeTags = splitClean(buckets.wardrobe);

    // Deterministic trim tiers: 1) props -> 2) extras -> 3) Secondary ◆ physical tags
    let secondaryPhysTags = splitClean(buckets.secondaryPhysical);
    let poseTags = splitClean(buckets.pose);
    let propTags = splitClean(buckets.prop);
    const extraTags = splitClean(buckets.extra);
    const pony = isPonyDialect(dialectKey);

    const assemble = () => {
        const seen = new Set();
        const deduped = [];
        for (const t of [
            ...primaryAnchorTags,
            ...corePhysTags,
            ...secondaryPhysTags,
            ...wardrobeTags,
            ...depthCueTags,
            ...poseTags,
            ...propTags,
            ...extraTags
        ]) {
            const k = normalizeLoraTriggerKey(t);
            if (k && !seen.has(k)) {
                seen.add(k);
                deduped.push(t);
            }
        }
        const joined = deduped.join(", ");
        return pony ? formatPonyTags(joined) : joined;
    };

    let candidate = assemble();
    if (estimateClipTokens(candidate) <= maxTokens) return candidate;

    // Step 1: Drop props
    propTags = [];
    candidate = assemble();
    if (estimateClipTokens(candidate) <= maxTokens) return candidate;

    // Step 2: Drop extras / minor background fluff
    while (extraTags.length > 0 && estimateClipTokens(candidate) > maxTokens) {
        extraTags.pop();
        candidate = assemble();
    }
    if (estimateClipTokens(candidate) <= maxTokens) return candidate;

    // Step 3: Drop Secondary ◆ physical tags (hair style, secondary traits)
    while (secondaryPhysTags.length > 0 && estimateClipTokens(candidate) > maxTokens) {
        secondaryPhysTags.pop();
        candidate = assemble();
    }
    if (estimateClipTokens(candidate) <= maxTokens) return candidate;

    // Step 4 (Absolute Last Resort): Keep Protected Core intact; trim extra pose clauses,
    // then condense verbose outfit adjectives rather than stripping wardrobe completely
    while (poseTags.length > 1 && estimateClipTokens(candidate) > maxTokens) {
        poseTags.pop();
        candidate = assemble();
    }
    if (estimateClipTokens(candidate) <= maxTokens) return candidate;

    if (wardrobeTags.length > 0 && estimateClipTokens(candidate) > maxTokens) {
        wardrobeTags = wardrobeTags.map(condenseWardrobeTag).filter(Boolean);
        candidate = assemble();
    }
    while (wardrobeTags.length > 1 && estimateClipTokens(candidate) > maxTokens) {
        wardrobeTags.pop();
        candidate = assemble();
    }
    if (poseTags.length > 0 && estimateClipTokens(candidate) > maxTokens) {
        poseTags = [];
        candidate = assemble();
    }
    return candidate;
}

const LORA_VERSION_SUFFIX_RE = /(?:[\s_-]+(?:v\d+(?:\.\d+)?|ver\d+|ilxl|il|xl|sdxl|pony|pdxl|noob|noobai|flux|lora|ckpt|fp16|bf16|final|beta|alpha|rev\d+|r\d+))+$/i;
const LORA_WEIGHT_WRAPPER_RE = /^\(+([^():]+?)(?::[0-9.]+)?\)+$/;

function normalizeLoraTriggerKey(raw = "") {
    let s = String(raw || "").trim();
    if (!s) return "";
    const wm = s.match(LORA_WEIGHT_WRAPPER_RE);
    if (wm) s = wm[1].trim();
    return s.toLowerCase().replace(/[_\s-]+/g, " ").trim();
}

function normalizeLoraTriggerStem(raw = "") {
    const norm = normalizeLoraTriggerKey(raw);
    if (!norm) return "";
    return norm.replace(LORA_VERSION_SUFFIX_RE, "").replace(/[_\s-]+/g, " ").trim() || norm;
}

export function dedupeLoraTriggerTokens(tags = [], primaryAnchor = "") {
    const out = [];
    const seenExact = new Set();
    const seenStems = new Set();

    const pushCandidate = (raw, isAnchor = false) => {
        if (!raw || typeof raw !== "string") return;
        for (const seg of raw.split(",")) {
            const clean = seg.trim();
            if (!clean || clean.startsWith("vcard_")) continue;
            const normKey = normalizeLoraTriggerKey(clean);
            const stemKey = normalizeLoraTriggerStem(clean);
            if (!normKey || seenExact.has(normKey)) continue;
            if (stemKey && seenStems.has(stemKey)) continue;
            seenExact.add(normKey);
            if (stemKey && (isAnchor || stemKey !== normKey || stemKey.length >= 3)) {
                seenStems.add(stemKey);
            }
            out.push(clean);
        }
    };

    if (primaryAnchor && typeof primaryAnchor === "string" && primaryAnchor.trim()) {
        pushCandidate(primaryAnchor, true);
    }
    for (const t of (Array.isArray(tags) ? tags : [])) {
        pushCandidate(t, false);
    }
    return out;
}

function isCharacterLoraEntry(lora) {
    if (!lora || typeof lora !== "object") return false;
    const cls = String(lora.classification || "").trim().toLowerCase();
    return cls === "subject/character" || cls === "character" || cls === "subject";
}

function collectCharacterLoraInjectionBuckets(lora) {
    if (!isCharacterLoraEntry(lora)) return { anchor: [], core: [], secondary: [] };
    const anchorStr = String(lora.primary_anchor || "").trim();
    const phys = (lora.physical_descriptors && typeof lora.physical_descriptors === "object") ? lora.physical_descriptors : {};
    const rawCore = Array.isArray(phys.core) && phys.core.length > 0
        ? phys.core
        : (Array.isArray(lora.core_physical_triggers) ? lora.core_physical_triggers : []);
    const rawSec = Array.isArray(phys.secondary) && phys.secondary.length > 0
        ? phys.secondary
        : (Array.isArray(lora.secondary_physical_triggers) ? lora.secondary_physical_triggers : []);

    const deduped = dedupeLoraTriggerTokens([...rawCore, ...rawSec], anchorStr);
    const coreKeys = new Set(rawCore.map(t => normalizeLoraTriggerKey(t)).filter(Boolean));
    const secKeys = new Set(rawSec.map(t => normalizeLoraTriggerKey(t)).filter(Boolean));
    const anchorKey = normalizeLoraTriggerKey(anchorStr);

    const anchor = [];
    const core = [];
    const secondary = [];
    for (const tok of deduped) {
        const k = normalizeLoraTriggerKey(tok);
        if (anchorKey && k === anchorKey) anchor.push(tok);
        else if (coreKeys.has(k)) core.push(tok);
        else if (secKeys.has(k)) secondary.push(tok);
        else anchor.push(tok);
    }
    return { anchor, core, secondary };
}

function resolveCharacterLorasForBox(node, boxIdx) {
    const found = [];
    const seenIds = new Set();
    const pushUnique = (lora) => {
        if (!lora || typeof lora !== "object" || lora.enabled === false || lora.bypass === true) return;
        if (!isCharacterLoraEntry(lora)) return;
        const key = String(lora.id || lora.file || lora.name || "").trim().toLowerCase();
        if (!key || seenIds.has(key)) return;
        seenIds.add(key);
        found.push(lora);
    };

    if (boxIdx > 0 && typeof node.generatorEngine?.getAssignedCharLoraForBox === "function") {
        pushUnique(node.generatorEngine.getAssignedCharLoraForBox(boxIdx));
    }

    const activeLane = Number(node._activeBusLane || node.busLane || 1);
    const busLoras = (typeof window !== "undefined" && window.SSG_BUS?.channels?.[activeLane]?.loras)
        ? window.SSG_BUS.channels[activeLane].loras
        : (node._lastLoraBusPayload || null);
    const regStack = Array.isArray(busLoras?.regional_stack) ? busLoras.regional_stack : [];
    const globStack = Array.isArray(busLoras?.stack) ? busLoras.stack : [];

    if (boxIdx === 0) {
        for (const item of globStack) {
            if (!item || item.enabled === false || item.bypass === true) continue;
            const tBox = Number(item.target_box);
            if (Number.isFinite(tBox) && tBox > 0) continue;
            pushUnique(item);
        }
    } else {
        let regIdx = 0;
        for (const item of regStack) {
            if (!item || item.enabled === false || item.bypass === true) continue;
            regIdx += 1;
            const tBox = Number(item.target_box);
            if (((Number.isFinite(tBox) && tBox > 0) ? tBox : regIdx) === boxIdx) pushUnique(item);
        }
        for (const item of globStack) {
            if (!item || item.enabled === false || item.bypass === true) continue;
            if (Number(item.target_box) === boxIdx) pushUnique(item);
        }
    }
    return found;
}


export function compileBoxRegionalPrompt(node, boxIdx) {
    const dialectKey = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : "STANDARD";
    const ponyMode = isPonyDialect(dialectKey);
    const clipUnetMode = isClipBasedUnet(node, dialectKey);

    const primaryAnchorParts = [];
    const corePhysicalParts = [];
    const secondaryPhysicalParts = [];
    const extraParts = [];

    const dnaText = typeof node.regionalEngine?.getCompiledDnaForBox === "function"
        ? node.regionalEngine.getCompiledDnaForBox(boxIdx, null, false)
        : "";
    if (dnaText && dnaText.trim()) primaryAnchorParts.push(dnaText.trim());

    const box = node.regionalEngine.boxes.get(boxIdx);
    const hasManualPrompt = Boolean(box && box.prompt && typeof box.prompt === "string" && box.prompt.trim() && !box.prompt.startsWith("vcard_"));
    if (hasManualPrompt) primaryAnchorParts.push(box.prompt.trim());

    if (!dnaText && !hasManualPrompt && box && (box.actor === "stunt_male" || box.actor === "stunt_female")) {
        const stuntText = typeof node.generatorEngine?.getRolledStuntPrompt === "function"
            ? node.generatorEngine.getRolledStuntPrompt(boxIdx, dialectKey)
            : "";
        if (stuntText) primaryAnchorParts.push(stuntText);
    }

    // Always-on auto-inject ★ Primary Anchor + ◆ physical tags (Core & Secondary) on Character LoRAs
    // regardless of whether Generator is armed or disarmed.
    const boxCharLoras = resolveCharacterLorasForBox(node, boxIdx);
    for (const charLora of boxCharLoras) {
        const buckets = collectCharacterLoraInjectionBuckets(charLora);
        primaryAnchorParts.push(...buckets.anchor);
        corePhysicalParts.push(...buckets.core);
        secondaryPhysicalParts.push(...buckets.secondary);
    }

    const loraTokensByVault = new Map();
    for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
        if (cardId.startsWith("vcard_")) continue;
        if (boxSet.has(boxIdx)) {
            const item = node.chipEngine.cardLookup.get(cardId);
            if (!item || !item.card?.tokens) continue;
            const token = stripRatioBrackets(resolveDialectCardToken(item.card, dialectKey) || item.card.label || cardId);
            if (token && !token.startsWith("vcard_")) {
                if (cardId.startsWith("card_lora_")) {
                    const vKey = String(item.card._lora_vault_key || item.card._lora_file || cardId);
                    if (!loraTokensByVault.has(vKey)) {
                        loraTokensByVault.set(vKey, { anchor: [], core: [], secondary: [], other: [] });
                    }
                    const grp = loraTokensByVault.get(vKey);
                    if (item.card._is_primary_anchor) grp.anchor.push(token);
                    else if (item.card._is_physical_descriptor && item.card._physical_tier === "core") grp.core.push(token);
                    else if (item.card._is_physical_descriptor && item.card._physical_tier === "secondary") grp.secondary.push(token);
                    else grp.other.push(token);
                } else {
                    extraParts.push(token);
                }
            }
        }
    }
    for (const grp of loraTokensByVault.values()) {
        const dedupedAll = dedupeLoraTriggerTokens(
            [...grp.anchor, ...grp.core, ...grp.secondary, ...grp.other],
            grp.anchor[0] || ""
        );
        const coreSet = new Set(grp.core.map(t => normalizeLoraTriggerKey(t)));
        const secSet = new Set(grp.secondary.map(t => normalizeLoraTriggerKey(t)));
        for (const tok of dedupedAll) {
            const k = normalizeLoraTriggerKey(tok);
            if (coreSet.has(k)) corePhysicalParts.push(tok);
            else if (secSet.has(k)) secondaryPhysicalParts.push(tok);
            else primaryAnchorParts.push(tok);
        }
    }

    const rolledThemeBox = typeof node.generatorEngine?.getRolledBoxComponents === "function"
        ? node.generatorEngine.getRolledBoxComponents(boxIdx, dialectKey)
        : null;

    const wardrobeParts = rolledThemeBox?.wardrobe ? [rolledThemeBox.wardrobe] : [];
    const poseParts = rolledThemeBox?.pose ? [rolledThemeBox.pose] : [];
    const propParts = rolledThemeBox?.prop ? [rolledThemeBox.prop] : [];

    const depthCue = box ? resolvePerspectiveDepthCue(box.depth || box.plane || "FG") : "";
    const existingTextLow = [...primaryAnchorParts, ...poseParts, ...extraParts].join(" ").toLowerCase();
    const depthCueParts = (depthCue && !/\bin the (?:foreground|midground|background)\b/i.test(existingTextLow)) ? [depthCue] : [];

    if (clipUnetMode) {
        return enforceRegionalClipTokenBudget(
            {
                primaryAnchor: primaryAnchorParts,
                corePhysical: corePhysicalParts,
                secondaryPhysical: secondaryPhysicalParts,
                depthCue: depthCueParts,
                wardrobe: wardrobeParts,
                pose: poseParts,
                prop: propParts,
                extra: extraParts
            },
            dialectKey,
            72
        );
    }

    const seen = new Set();
    const merged = [];
    for (const part of [...primaryAnchorParts, ...corePhysicalParts, ...secondaryPhysicalParts, ...wardrobeParts, ...depthCueParts, ...poseParts, ...propParts, ...extraParts]) {
        if (!part || typeof part !== "string") continue;
        for (const seg of part.split(",")) {
            const clean = seg.trim();
            const normKey = normalizeLoraTriggerKey(clean);
            if (clean && normKey && !seen.has(normKey)) {
                seen.add(normKey);
                merged.push(clean);
            }
        }
    }
    const joined = merged.join(", ");
    return ponyMode ? formatPonyTags(joined) : joined;
}

export function compileCatfishManifest(node) {
    const catfishMap = {};
    if (node.lastExpressionIntent) {
        catfishMap["box_0"] = {
            box_id: 0,
            coords: [0.0, 0.0, 1.0, 1.0],
            intents: [node.lastExpressionIntent],
            prompt: node.lastExpressionIntent
        };
    }
    return catfishMap;
}

export function resolveDialectCardToken(card, dialectKey = "STANDARD") {
    if (!card || !card.tokens) return "";
    if (typeof card.tokens === "string") {
        return stripRatioBrackets(card.tokens);
    }
    if (typeof card.tokens !== "object") return "";
    let cand = "";
    if (isBooruDialect(dialectKey)) {
        cand = card.tokens.booru || card.tokens.danbooru || card.tokens.tags || card.tokens.prose || card.tokens.natural || "";
    } else {
        cand = card.tokens.prose || card.tokens.natural || card.tokens.booru || card.tokens.danbooru || "";
    }
    return stripRatioBrackets(cand);
}

const GLOBAL_OPTICS_PILLAR_SECTIONS = new Set([
    "base_mediums",
    "framing_ratios",
    "shot_framing",
    "vantage_composition",
    "lens_aperture"
]);
const GLOBAL_OPTICS_FOCAL_MM_RE = /\b(\d{1,3})\s*mm\b/i;
const GLOBAL_OPTICS_FSTOP_RE = /\bf\/(\d+(?:\.\d+)?)\b/i;
const GLOBAL_OPTICS_FRAMING_RE = /\b(?:(?:macro\s+)?extreme\s+(?:macro\s+)?close[\s-]*up|close[\s-]*up\s+portrait|bust\s+(?:portrait|shot)|tight\s+bust\s+portrait|glamour\s+editorial\s+(?:framing|shot)|cowboy\s+shot|full\s+body\s+(?:vertical\s+)?(?:shot|perspective)|medium\s+(?:still\s+)?shot|cinematic\s+wide\s+shot|wide\s+establishing\s+shot|theatrical\s+flat\s+(?:wide\s+)?shot|anamorphic\s+cinemascope\s+(?:framing|frame)|panoramic\s+ultrawide\s+establishing\s+shot|epic\s+wide[\s-]*angle\s+scenic\s+vista|epic\s+wide\s+shot)\b/i;

// ==========================================================================
// FINAL GLOBAL "SANDPAPER" NORMALIZATION PASS
// Runs once on compiled Global Positive & Global Negative right before output
// (individual Regional Boxes are left intact).
// ==========================================================================

const SANDPAPER_POS_CLUSTERS = new Map([
    ["masterpiece", "pos_quality"], ["best quality", "pos_quality"], ["high quality", "pos_quality"],
    ["top quality", "pos_quality"], ["amazing quality", "pos_quality"], ["very aesthetic", "pos_quality"], ["aesthetic", "pos_quality"],
    ["ultra detailed", "pos_detail"], ["highly detailed", "pos_detail"], ["extremely detailed", "pos_detail"],
    ["intricate details", "pos_detail"], ["hyper detailed", "pos_detail"], ["super detailed", "pos_detail"],
    ["finely detailed", "pos_detail"], ["richly detailed", "pos_detail"],
    ["highres", "pos_res"], ["absurdres", "pos_res"], ["8k", "pos_res"], ["8k uhd", "pos_res"],
    ["8k resolution", "pos_res"], ["4k", "pos_res"], ["4k uhd", "pos_res"],
    ["high resolution", "pos_res"], ["ultra high res", "pos_res"], ["uhd", "pos_res"],
    ["sharp focus", "pos_sharp"], ["razor sharp", "pos_sharp"], ["crisp focus", "pos_sharp"],
    ["tack sharp", "pos_sharp"], ["in focus", "pos_sharp"],
]);

const SANDPAPER_NEG_CLUSTERS = new Map([
    ["worst quality", "neg_quality"], ["low quality", "neg_quality"], ["normal quality", "neg_quality"],
    ["bad quality", "neg_quality"], ["poor quality", "neg_quality"], ["terrible quality", "neg_quality"],
    ["lowres", "neg_quality"], ["low resolution", "neg_quality"],
    ["blur", "neg_blur"], ["blurry", "neg_blur"], ["out of focus", "neg_blur"], ["soft focus", "neg_blur"], ["fuzzy", "neg_blur"],
    ["bad hands", "neg_hands"], ["malformed hands", "neg_hands"], ["mutated hands", "neg_hands"],
    ["deformed hands", "neg_hands"], ["poorly drawn hands", "neg_hands"],
    ["bad anatomy", "neg_anatomy"], ["wrong anatomy", "neg_anatomy"], ["poorly drawn anatomy", "neg_anatomy"],
    ["mutated anatomy", "neg_anatomy"], ["deformed anatomy", "neg_anatomy"],
    ["missing fingers", "neg_fingers"], ["extra fingers", "neg_fingers"], ["too many fingers", "neg_fingers"],
    ["fused fingers", "neg_fingers"], ["bad fingers", "neg_fingers"],
    ["extra limbs", "neg_limbs"], ["missing limbs", "neg_limbs"], ["malformed limbs", "neg_limbs"],
    ["mutated limbs", "neg_limbs"], ["floating limbs", "neg_limbs"], ["disconnected limbs", "neg_limbs"],
    ["extra people", "neg_crowd"], ["extra characters", "neg_crowd"], ["extra bodies", "neg_crowd"],
    ["crowd", "neg_crowd"], ["duplicate person", "neg_crowd"], ["extra person", "neg_crowd"],
    ["multiple people", "neg_crowd"], ["background people", "neg_crowd"],
    ["extra figures", "neg_crowd"], ["duplicate character", "neg_crowd"],
]);

const MULTICAST_CROWD_SUPPRESSION_TOKENS = new Set([
    "extra people", "extra characters", "extra bodies", "crowd", "duplicate person",
    "extra person", "multiple people", "background people", "extra figures", "duplicate character",
]);

const CONFLICT_GENDER_EQUIV = [
    new Set(["man", "male", "1boy", "boy", "men", "boys"]),
    new Set(["woman", "female", "1girl", "girl", "women", "girls"]),
];

function escapeRegexLiteral(str = "") {
    return String(str || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function normalizeSandpaperToken(raw = "") {
    let s = String(raw || "").trim();
    if (!s) return "";
    const wm = s.match(LORA_WEIGHT_WRAPPER_RE);
    if (wm) s = wm[1].trim();
    return s.toLowerCase().replace(/[_\-\s]+/g, " ").trim();
}

export function isLegacyCrowdSensitiveEncoder(modelFamily = "") {
    const fam = String(modelFamily || "").toLowerCase().trim();
    if (!fam) return false;
    return (
        /^sd1\.?5\b/.test(fam) ||
        /^sd_?15\b/.test(fam) ||
        /^sd2(?:[._]?[01])?\b/.test(fam) ||
        /^sd_?2[01]?\b/.test(fam) ||
        fam === "sdxl" ||
        fam === "sdxl_base" ||
        fam === "sdxl_1.0" ||
        fam === "sdxl_refiner" ||
        fam === "sdxl_turbo" ||
        fam === "sdxl_lightning" ||
        fam === "animatediff_sd15" ||
        fam === "animatediff_sdxl"
    );
}

function dedupeSandpaperTokens(rawText = "", clusterMap = null) {
    if (!rawText || typeof rawText !== "string") return [];
    const seenExact = new Set();
    const seenClusters = new Set();
    const out = [];
    for (const seg of rawText.split(",")) {
        const clean = seg.trim();
        if (!clean || clean.startsWith("vcard_")) continue;
        const norm = normalizeSandpaperToken(clean);
        if (!norm || seenExact.has(norm)) continue;
        const cluster = clusterMap ? clusterMap.get(norm) : null;
        if (cluster && seenClusters.has(cluster)) continue;
        seenExact.add(norm);
        if (cluster) seenClusters.add(cluster);
        out.push(clean);
    }
    return out;
}

function buildPositiveConflictIndex(globalPositive = "", regionalPositives = []) {
    const tokenSet = new Set();
    const corpusParts = [];
    const allTexts = [globalPositive, ...(Array.isArray(regionalPositives) ? regionalPositives : [])];
    for (const text of allTexts) {
        if (!text || typeof text !== "string") continue;
        const normCorpus = text.toLowerCase().replace(/[_\-]+/g, " ").replace(/\s+/g, " ").trim();
        if (normCorpus) corpusParts.push(normCorpus);
        for (const seg of text.split(",")) {
            const norm = normalizeSandpaperToken(seg);
            if (norm) tokenSet.add(norm);
        }
    }
    const corpus = corpusParts.join(" , ");
    const activeGenderGroups = [];
    for (const grp of CONFLICT_GENDER_EQUIV) {
        for (const word of grp) {
            if (tokenSet.has(word) || new RegExp(`\\b${escapeRegexLiteral(word)}\\b`, "i").test(corpus)) {
                activeGenderGroups.push(grp);
                break;
            }
        }
    }
    return { tokenSet, corpus, activeGenderGroups };
}

function doesNegativeCollideWithPositives(negNorm, conflictIndex) {
    if (!negNorm || !conflictIndex) return false;
    if (conflictIndex.tokenSet.has(negNorm)) return true;
    for (const grp of conflictIndex.activeGenderGroups) {
        if (grp.has(negNorm)) return true;
    }
    if (conflictIndex.corpus) {
        const re = new RegExp(`\\b${escapeRegexLiteral(negNorm)}\\b`, "i");
        if (re.test(conflictIndex.corpus)) return true;
    }
    return false;
}

export function sandpaperGlobalPrompts({
    globalPositive = "",
    globalNegative = "",
    regionalPositives = [],
    castCount = 1,
    modelFamily = ""
} = {}) {
    const posTokens = dedupeSandpaperTokens(globalPositive, SANDPAPER_POS_CLUSTERS);
    const cleanGlobalPos = posTokens.join(", ");
    if (!globalNegative || typeof globalNegative !== "string" || !globalNegative.trim()) {
        return { globalPositive: cleanGlobalPos, globalNegative: "" };
    }
    const negTokens = dedupeSandpaperTokens(globalNegative, SANDPAPER_NEG_CLUSTERS);
    const conflictIndex = buildPositiveConflictIndex(cleanGlobalPos, regionalPositives);
    const dropCrowdSuppression = Number(castCount || 0) >= 2 && isLegacyCrowdSensitiveEncoder(modelFamily);
    const filteredNeg = [];
    for (const tok of negTokens) {
        const norm = normalizeSandpaperToken(tok);
        if (!norm) continue;
        if (dropCrowdSuppression && MULTICAST_CROWD_SUPPRESSION_TOKENS.has(norm)) continue;
        if (doesNegativeCollideWithPositives(norm, conflictIndex)) continue;
        filteredNeg.push(tok);
    }
    return { globalPositive: cleanGlobalPos, globalNegative: filteredNeg.join(", ") };
}

function resolveNodeCastCount(node) {
    const boxCount = node?.regionalEngine?.boxes?.size || 0;
    const rawCast = Number(node?.castSize);
    const numericCast = Number.isFinite(rawCast) ? rawCast : 0;
    return Math.max(boxCount, numericCast, 1);
}

function resolveNodeModelFamily(node) {
    return String(node?.upstreamFamily || node?.family_key || "").trim();
}

function collectNodeRegionalPositives(node) {
    const out = [];
    const boxes = node?.regionalEngine?.boxes;
    if (!boxes || typeof boxes.keys !== "function" || boxes.size === 0) return out;
    const sortedIds = Array.from(boxes.keys()).filter(id => Number(id) >= 1).sort((a, b) => a - b);
    for (const boxId of sortedIds) {
        const box = boxes.get(boxId);
        if (!box) continue;
        let text = typeof node.compileBoxRegionalPrompt === "function"
            ? String(node.compileBoxRegionalPrompt(boxId) || "")
            : String(compileBoxRegionalPrompt(node, boxId) || "");
        if (!text.trim() && box.compiled_prompt) text = String(box.compiled_prompt);
        if (text.trim()) out.push(text.trim());
    }
    return out;
}

export function compilePositivePrompt(node) {
    const tokenList = [];
    const hasRegionalBoxes = Boolean(node.regionalEngine.boxes && node.regionalEngine.boxes.size > 0);
    const dialectKey = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : "STANDARD";

    // 1. Ingest Optics, Shot Framing, Vantage, and Lens & Aperture that target Box 0 (Pass 0)
    // Aspect Ratio (`framing_ratios`) is pure canvas geometry — zero prompt tokens emitted.
    const seenGlobalPillars = new Set();
    const preferredRolledByPillar = node.chipEngine?.generatorArmed
        ? {
            framing_ratios: node.chipEngine.rolledFraming || null,
            shot_framing: node.chipEngine.rolledShotFraming || null,
            vantage_composition: node.chipEngine.rolledVantage || null,
            lens_aperture: node.chipEngine.rolledLens || null,
        }
        : {};
    const orderedBox0Selections = [];
    for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
        if (cardId.startsWith("vcard_") || cardId === "lens_none" || cardId === "shot_auto") continue;
        if (!boxSet.has(0)) continue;
        const item = node.chipEngine.cardLookup.get(cardId);
        const sId = (item?.section?.section_id || "").toLowerCase();
        const isPreferred = Boolean(preferredRolledByPillar[sId] && preferredRolledByPillar[sId] === cardId);
        if (isPreferred) orderedBox0Selections.unshift([cardId, item]);
        else orderedBox0Selections.push([cardId, item]);
    }
    for (const [cardId, item] of orderedBox0Selections) {
        const dId = (item?.deck_id || "").toLowerCase();
        const sId = (item?.section?.section_id || "").toLowerCase();
        if (hasRegionalBoxes && (sId === "subject_position" || sId.includes("subject_position"))) {
            continue;
        }
        if (sId === "framing_ratios" || cardId.startsWith("aspect_")) {
            continue; // Pure canvas geometry only — zero prompt framing tokens
        }
        if (
            dId.includes("optics") ||
            dId.includes("global_canvas") ||
            sId === "shot_framing" ||
            sId === "vantage_composition" ||
            sId === "lens_aperture"
        ) {
            if (sId.includes("medium")) continue; // Handled separately in medium pass
            if (GLOBAL_OPTICS_PILLAR_SECTIONS.has(sId)) {
                if (seenGlobalPillars.has(sId)) continue;
                seenGlobalPillars.add(sId);
            }
            const tok = stripRatioBrackets(resolveDialectCardToken(item?.card, dialectKey));
            if (tok && !tok.startsWith("vcard_")) {
                tokenList.push(tok);
            }
        }
    }

    // 2. Ingest parametric Global Box 0 DNA attachment (when no regional boxes exist) & user-typed canvas positive prompt
    if (!hasRegionalBoxes && typeof node.regionalEngine?.getCompiledDnaForBox === "function") {
        const globalDnaPos = node.regionalEngine.getCompiledDnaForBox(0, null, false);
        if (globalDnaPos && globalDnaPos.trim()) {
            tokenList.push(globalDnaPos.trim());
        }
    }
    const baseText = node.widgets?.find(w => w.name === "positive_prompt")?.value;
    if (baseText && typeof baseText === "string" && baseText.trim() && !baseText.startsWith("{") && !baseText.startsWith("vcard_")) {
        tokenList.push(baseText.trim());
    }

    // 3. Ingest Base Medium tokens (strictly at most 1 base medium)
    const activeMediumTokens = node.chipEngine.getActiveMediumTokens();
    for (const mTok of activeMediumTokens) {
        if (mTok && !mTok.startsWith("vcard_")) {
            tokenList.push(mTok);
            break;
        }
    }

    // 4. Ingest Design tokens and LoRA triggers mapped to Box 0
    // Always-on auto-inject ★ Primary Anchor + ◆ physical tags on Global Character/Subject LoRAs
    // regardless of whether Generator is armed or disarmed.
    const globalCharLoras = resolveCharacterLorasForBox(node, 0);
    for (const charLora of globalCharLoras) {
        const buckets = collectCharacterLoraInjectionBuckets(charLora);
        tokenList.push(...buckets.anchor, ...buckets.core, ...buckets.secondary);
    }

    const globalLoraGroups = new Map();
    for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
        if (cardId.startsWith("vcard_") || cardId === "lens_none" || cardId === "shot_auto") continue;
        if (boxSet.has(0)) {
            const item = node.chipEngine.cardLookup.get(cardId);
            const dId = (item?.deck_id || "").toLowerCase();
            const sId = (item?.section?.section_id || "").toLowerCase();
            if (
                dId.includes("optics") ||
                dId.includes("global_canvas") ||
                sId.includes("medium") ||
                sId === "framing_ratios" ||
                sId === "shot_framing" ||
                sId === "vantage_composition" ||
                sId === "lens_aperture"
            ) continue;
            if (item?.card?.tokens) {
                const tok = stripRatioBrackets(resolveDialectCardToken(item.card, dialectKey) || item.card.label);
                if (tok && !tok.startsWith("vcard_")) {
                    if (cardId.startsWith("card_lora_")) {
                        const vKey = String(item.card._lora_vault_key || item.card._lora_file || cardId);
                        if (!globalLoraGroups.has(vKey)) globalLoraGroups.set(vKey, { anchor: "", tags: [] });
                        const grp = globalLoraGroups.get(vKey);
                        if (item.card._is_primary_anchor && !grp.anchor) grp.anchor = tok;
                        else grp.tags.push(tok);
                    } else {
                        tokenList.push(tok);
                    }
                }
            }
        }
    }
    for (const grp of globalLoraGroups.values()) {
        tokenList.push(...dedupeLoraTriggerTokens(grp.tags, grp.anchor));
    }

    // 5. Append Auto Quality tokens if enabled
    const qualWidget = node.widgets?.find(w => w.name === "auto_quality");
    if (!qualWidget || qualWidget.value) {
        for (const p of node.activeQualityPills.pos) {
            if (p && !p.startsWith("vcard_")) tokenList.push(p);
        }
    }

    const seen = new Set();
    const deduped = [];
    let seenFocalMm = null;
    let seenFstop = null;
    let seenFraming = false;
    for (const item of tokenList) {
        if (!item) continue;
        const parts = typeof item === "string" ? item.split(",") : [String(item)];
        for (let part of parts) {
            part = stripRatioBrackets(part);
            if (!part || part.startsWith("vcard_")) continue;
            const mmMatch = part.match(GLOBAL_OPTICS_FOCAL_MM_RE);
            if (mmMatch) {
                if (seenFocalMm === null) {
                    seenFocalMm = mmMatch[1];
                } else {
                    continue;
                }
            }
            const fstopMatch = part.match(GLOBAL_OPTICS_FSTOP_RE);
            if (fstopMatch) {
                const fVal = fstopMatch[1];
                if (seenFstop === null) {
                    seenFstop = fVal;
                } else if (seenFstop !== fVal) {
                    continue;
                }
            }
            if (GLOBAL_OPTICS_FRAMING_RE.test(part)) {
                if (seenFraming) continue;
                seenFraming = true;
            }
            const key = normalizeLoraTriggerKey(part);
            if (key && !seen.has(key)) {
                seen.add(key);
                deduped.push(part);
            }
        }
    }
    const joined = deduped.join(", ");
    let finalPositive = joined;
    if (isPonyDialect(dialectKey)) {
        const qualEnabled = !qualWidget || qualWidget.value;
        const ponyBaseline = qualEnabled
            ? (node.activeQualityPills?.pos?.size > 0
                ? Array.from(node.activeQualityPills.pos)
                : ["score_9", "score_8_up", "score_7_up"])
            : null;
        finalPositive = formatPonyTags(joined, { prependBaseline: ponyBaseline });
    }
    return sandpaperGlobalPrompts({
        globalPositive: finalPositive,
        globalNegative: "",
        castCount: resolveNodeCastCount(node),
        modelFamily: resolveNodeModelFamily(node),
    }).globalPositive;
}

export function compileNegativePrompt(node) {
    if (node.resolveEffectiveCondMode() === "Single") return "";
    const tokenList = [];
    const hasRegionalBoxes = Boolean(node.regionalEngine?.boxes && node.regionalEngine.boxes.size > 0);
    const baseText = node.widgets?.find(w => w.name === "negative_prompt")?.value;
    if (baseText && typeof baseText === "string" && baseText.trim() && !baseText.startsWith("vcard_")) {
        tokenList.push(baseText.trim());
    }
    if (!hasRegionalBoxes && typeof node.regionalEngine?.getCompiledDnaForBox === "function") {
        const globalDnaNeg = node.regionalEngine.getCompiledDnaForBox(0, null, true);
        if (globalDnaNeg && globalDnaNeg.trim()) {
            tokenList.push(globalDnaNeg.trim());
        }
    }
    const qualWidget = node.widgets?.find(w => w.name === "auto_quality");
    const autoQualityOn = !qualWidget || Boolean(qualWidget.value);
    const suppressDefaultNeg = Boolean(
        !autoQualityOn ||
        node.disableDefaultNegative ||
        node.properties?.disable_default_negative
    );
    if (!suppressDefaultNeg) {
        const modelFamily = resolveNodeModelFamily(node).toLowerCase();
        const spec = (typeof window !== "undefined" && modelFamily)
            ? window.SSG_TAXONOMY_CACHE?.[modelFamily]
            : null;
        const matrixDefaultNeg = typeof spec?.default_negative === "string" ? spec.default_negative.trim() : "";
        if (matrixDefaultNeg) {
            const existingNorms = new Set();
            for (const entry of tokenList) {
                for (const seg of String(entry).split(",")) {
                    const n = normalizeSandpaperToken(seg);
                    if (n) existingNorms.add(n);
                }
            }
            const missingBaseline = [];
            for (const seg of matrixDefaultNeg.split(",")) {
                const clean = seg.trim();
                const n = normalizeSandpaperToken(clean);
                if (clean && n && !existingNorms.has(n)) {
                    existingNorms.add(n);
                    missingBaseline.push(clean);
                }
            }
            if (missingBaseline.length > 0) {
                tokenList.unshift(missingBaseline.join(", "));
            }
        }
    }
    if (autoQualityOn) {
        for (const p of node.activeQualityPills.neg) {
            if (p && !p.startsWith("vcard_")) {
                tokenList.push(p);
            }
        }
    }
    const compiledPositive = typeof node.compilePositivePrompt === "function"
        ? String(node.compilePositivePrompt() || "")
        : String(compilePositivePrompt(node) || "");
    if (!/\b(camera|camcorder|photographer|recording)/i.test(compiledPositive)) {
        tokenList.push("camera, camcorder, viewfinder, REC, recording overlay, timestamp");
    }
    const rawNegative = tokenList.filter(Boolean).join(", ");
    const regionalPositives = collectNodeRegionalPositives(node);
    return sandpaperGlobalPrompts({
        globalPositive: compiledPositive,
        globalNegative: rawNegative,
        regionalPositives,
        castCount: resolveNodeCastCount(node),
        modelFamily: resolveNodeModelFamily(node),
    }).globalNegative;
}
