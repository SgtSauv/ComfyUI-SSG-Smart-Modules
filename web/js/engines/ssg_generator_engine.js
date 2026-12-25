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

const STUNT_BASELINES = {
    stunt_male: {
        booru_solo: "1boy, solo, handsome male, clean smooth face, short styled hair, friendly expression",
        booru_group: "1boy, handsome male, clean smooth face, short styled hair, friendly expression",
        prose: "a handsome young man with clean smooth skin, neat hair, and a warm friendly expression"
    },
    stunt_female: {
        booru_solo: "1girl, solo, beautiful face, soft features, smooth skin, expressive eyes, gentle smile",
        booru_group: "1girl, beautiful face, soft features, smooth skin, expressive eyes, gentle smile",
        prose: "an attractive young woman with smooth skin, soft facial features, expressive eyes, and a gentle smile"
    }
};

const STUNT_VARIATION_POOLS = {
    hairColors: [
        "auburn", "platinum blonde", "jet black", "chestnut brown",
        "copper red", "ash brown", "silver-streaked"
    ],
    hairCutsFemale: [
        "cropped bob", "long wavy hair", "high ponytail",
        "shoulder-length layered hair", "short textured crop", "swept bangs"
    ],
    hairCutsMale: [
        "short textured crop", "swept bangs", "shoulder-length layered hair",
        "cropped bob", "long wavy hair", "high ponytail"
    ],
    eyeColors: [
        "emerald eyes", "amber eyes", "steel blue eyes",
        "warm hazel eyes", "dark brown eyes"
    ],
    features: [
        "freckled cheeks", "sharp jawline", "athletic build",
        "slender frame", "tall stature", "soft features"
    ]
};

const CAST_SIZE_OPTIONS = ["AUTO", "1", "2", "3", "4", "5", "6"];
const DISTILLED_CROWD_WARNING = "Distilled/Turbo model active: full base model recommended for 3+ character regional passes";
const AUTO_CAST_WEIGHTS = [
    { count: 1, weight: 0.35 },
    { count: 2, weight: 0.40 },
    { count: 3, weight: 0.15 },
    { count: 4, weight: 0.10 }
];
const CANONICAL_ASPECT_RATIOS = [
    ["9:16", 9 / 16],
    ["2:3", 2 / 3],
    ["3:4", 3 / 4],
    ["4:5", 4 / 5],
    ["1:1", 1.0],
    ["4:3", 4 / 3],
    ["3:2", 3 / 2],
    ["16:9", 16 / 9],
    ["21:9", 21 / 9]
];
const CANONICAL_RATIO_LOG_TOLERANCE = 0.12;
const RATIO_MATCH_LOG_TOLERANCE = 0.10;
const DISTILLED_FAMILY_RE = /(turbo|lightning|schnell|fast)/i;
const TIGHT_FRAMING_IDS = new Set(["tight_portrait", "extreme_closeup", "shot_extreme_closeup", "shot_closeup_portrait", "shot_bust_chest_up"]);
const TIGHT_FRAMING_RE = /tight\s*bust|chest[\s-]*up|close[\s-]*up|bust\s*portrait/i;
const EXTREME_WIDE_SHOT_IDS = new Set([
    "shot_wide_establishing",
    "shot_epic_distant_vista",
    "shot_extreme_wide",
    "shot_drone_aerial",
    "shot_aerial_establishing"
]);
const EXTREME_WIDE_SHOT_RE = /\b(wide[\s/-]*establishing|epic[\s/-]*distant|distant\s+vista|extreme\s+wide|drone|aerial\s+(?:shot|view|establishing)|sweeping\s+expansive\s+landscape|vast\s+landscape|bird'?s[\s-]*eye\s+establishing)\b/i;
const TIGHT_INCOMPATIBLE_POSE_RE = /\b(lying\s+(?:on|down|flat)|kneeling|crouching|squatting|jumping|leaping|running|sprinting|striding|walking|kicking|splits|handstand|cartwheel|sitting\s+on\s+(?:floor|ground|rug|step)|crossed\s+legs|tiptoe|tiptoeing|barefoot|feet\s+up)\b/i;
const LOWER_BODY_SEGMENT_RE = /\b(?:[\w-]*boots?|[\w-]*shoes?|[\w-]*heels?|[\w-]*sneakers?|[\w-]*sandals?|[\w-]*stockings?|thigh[\s_-]?highs?|ankle[\w-]*)\b/i;
const LOWER_BODY_CLAUSE_RE = /(?:\s*\b(?:and|with|in|wearing)\b\s+(?:[\w-]+\s+){0,2})?\b(?:[\w-]*boots?|[\w-]*shoes?|[\w-]*heels?|[\w-]*sneakers?|[\w-]*sandals?|[\w-]*stockings?|thigh[\s_-]?highs?|ankle(?:\s+[\w-]+)?)\b/gi;
const CAMERA_BIAS_WEIGHT = 4.0;

export const ENV_TAG_SCHEMA = Object.freeze({
    setting: Object.freeze(["indoor", "outdoor", "vehicle", "water", "void"]),
    weather: Object.freeze(["clear", "rain", "snow", "fog", "storm", "none"]),
    time: Object.freeze(["day", "golden_hour", "night", "artificial"]),
    temp: Object.freeze(["cold", "mild", "hot"]),
    vibe: Object.freeze(["modern", "fantasy", "scifi", "casual", "formal", "nsfw"]),
    space: Object.freeze(["tight", "open"])
});

const ENV_SCHEMA_SETS = Object.freeze({
    setting: new Set(ENV_TAG_SCHEMA.setting),
    weather: new Set(ENV_TAG_SCHEMA.weather),
    time: new Set(ENV_TAG_SCHEMA.time),
    temp: new Set(ENV_TAG_SCHEMA.temp),
    vibe: new Set(ENV_TAG_SCHEMA.vibe),
    space: new Set(ENV_TAG_SCHEMA.space)
});

const ENV_TAG_ALIASES = Object.freeze({
    indoors: "indoor",
    outdoors: "outdoor",
    goldenhour: "golden_hour",
    golden_hr: "golden_hour",
    sunset: "golden_hour",
    sunrise: "golden_hour",
    daytime: "day",
    nighttime: "night",
    sci_fi: "scifi",
    science_fiction: "scifi",
    explicit: "nsfw",
    r18: "nsfw",
    cramped: "tight",
    confined: "tight",
    enclosed: "tight",
    expansive: "open",
    vast: "open"
});

function _gcdInt(a, b) {
    let x = Math.abs(Math.trunc(a));
    let y = Math.abs(Math.trunc(b));
    while (y !== 0) {
        const t = x % y;
        x = y;
        y = t;
    }
    return x || 1;
}

export function parseNativeResolution(resStr) {
    const m = String(resStr || "").match(/(\d+)\s*[xX]\s*(\d+)/);
    if (!m) return null;
    const width = Number(m[1]);
    const height = Number(m[2]);
    if (!Number.isFinite(width) || !Number.isFinite(height) || width < 64 || height < 64) return null;
    return { width, height };
}

export function canonicalAspectRatioLabel(width, height) {
    if (!width || !height || width <= 0 || height <= 0) return "1:1";
    const ar = width / height;
    let bestLbl = "1:1";
    let bestDist = Infinity;
    for (const [lbl, val] of CANONICAL_ASPECT_RATIOS) {
        const dist = Math.abs(Math.log(ar / val));
        if (dist < bestDist) {
            bestDist = dist;
            bestLbl = lbl;
        }
    }
    if (bestDist <= CANONICAL_RATIO_LOG_TOLERANCE) return bestLbl;
    const g = _gcdInt(width, height);
    return `${Math.trunc(width / g)}:${Math.trunc(height / g)}`;
}

export function computeBucketMaxCast(width, height, { isDistilled = false, isVideo = false } = {}) {
    if (!width || !height || width <= 0 || height <= 0) return 1;
    const pixels = width * height;
    const ar = width / height;

    let areaCap;
    if (pixels < 360000) {
        areaCap = 1;
    } else if (pixels < 720000) {
        areaCap = 2;
    } else {
        areaCap = Math.max(2, Math.min(6, Math.floor(pixels / 235000)));
    }

    const widthCap = Math.max(1, Math.min(6, Math.floor(width / 288)));

    let ratioCap;
    if (ar < 0.50) {
        ratioCap = 1;
    } else if (ar < 0.72) {
        ratioCap = 2;
    } else if (ar < 0.88) {
        ratioCap = 3;
    } else {
        ratioCap = 6;
    }

    let cap = Math.min(6, areaCap, widthCap, ratioCap);
    if (isDistilled || isVideo) {
        cap = Math.min(cap, 2);
    }
    return Math.max(1, cap);
}

function _getWindowRef() {
    return (typeof window !== "undefined") ? window : null;
}

function _isDistilledSpec(familyKey = "", spec = null) {
    const fk = String(familyKey || spec?.family_key || "").toLowerCase().trim();
    if (fk && DISTILLED_FAMILY_RE.test(fk)) return true;
    const baseSteps = Number(spec?.baseline_steps ?? NaN);
    if (Number.isFinite(baseSteps) && baseSteps > 0 && baseSteps <= 12) return true;
    return false;
}

export function resolveModelFamilyContext(hostNodeOrFamily = null) {
    const win = _getWindowRef();
    const taxonomyCache = win?.SSG_TAXONOMY_CACHE || null;

    if (hostNodeOrFamily && typeof hostNodeOrFamily === "object" && hostNodeOrFamily._isModelFamilyContext) {
        return hostNodeOrFamily;
    }

    let familyKey = "";
    let spec = null;

    if (typeof hostNodeOrFamily === "string") {
        familyKey = hostNodeOrFamily.trim().toLowerCase();
        spec = (familyKey && taxonomyCache) ? (taxonomyCache[familyKey] || null) : null;
    } else if (hostNodeOrFamily && typeof hostNodeOrFamily === "object") {
        if (Array.isArray(hostNodeOrFamily.native_resolutions) || (hostNodeOrFamily.ratio_cast_buckets && typeof hostNodeOrFamily.ratio_cast_buckets === "object")) {
            spec = hostNodeOrFamily;
            familyKey = String(hostNodeOrFamily.family_key || "").trim().toLowerCase();
        } else {
            const lane = hostNodeOrFamily.lane !== undefined ? hostNodeOrFamily.lane : 1;
            const busModel = win?.SSG_BUS?.channels?.[lane]?.model || null;
            familyKey = String(
                busModel?.family_key ||
                busModel?.spec?.family_key ||
                hostNodeOrFamily.family_key ||
                hostNodeOrFamily.upstreamFamily ||
                ""
            ).trim().toLowerCase();
            spec = busModel?.spec ||
                (familyKey && taxonomyCache ? taxonomyCache[familyKey] : null) ||
                hostNodeOrFamily.modelSpec ||
                null;
            if (!spec && busModel && Array.isArray(busModel.native_resolutions)) {
                spec = busModel;
            }
        }
    }

    const isDistilled = _isDistilledSpec(familyKey, spec);
    const isVideo = Boolean(spec?.is_video);

    let buckets = null;
    if (spec?.ratio_cast_buckets && typeof spec.ratio_cast_buckets === "object" && Object.keys(spec.ratio_cast_buckets).length > 0) {
        buckets = {};
        for (const [ratioKey, rawBucket] of Object.entries(spec.ratio_cast_buckets)) {
            if (!rawBucket || typeof rawBucket !== "object") continue;
            buckets[ratioKey] = {
                aspect_ratio: String(rawBucket.aspect_ratio || ratioKey),
                resolution: String(rawBucket.resolution || `${rawBucket.width || 0}x${rawBucket.height || 0}`),
                width: Number(rawBucket.width) || 0,
                height: Number(rawBucket.height) || 0,
                pixels: Number(rawBucket.pixels) || ((Number(rawBucket.width) || 0) * (Number(rawBucket.height) || 0)),
                ratio_value: Number(rawBucket.ratio_value) || (Number(rawBucket.height) > 0 ? Number((Number(rawBucket.width) / Number(rawBucket.height)).toFixed(4)) : 1.0),
                max_cast: Math.max(1, Math.min(6, Math.trunc(Number(rawBucket.max_cast) || 1)))
            };
        }
    } else if (Array.isArray(spec?.native_resolutions) && spec.native_resolutions.length > 0) {
        buckets = {};
        for (const resStr of spec.native_resolutions) {
            const parsed = parseNativeResolution(resStr);
            if (!parsed) continue;
            const { width, height } = parsed;
            const pixels = width * height;
            const lbl = canonicalAspectRatioLabel(width, height);
            const maxCast = computeBucketMaxCast(width, height, { isDistilled, isVideo });
            const entry = {
                aspect_ratio: lbl,
                resolution: `${width}x${height}`,
                width,
                height,
                pixels,
                ratio_value: Number((width / height).toFixed(4)),
                max_cast: maxCast
            };
            const prev = buckets[lbl];
            if (!prev || maxCast > prev.max_cast || (maxCast === prev.max_cast && pixels > prev.pixels)) {
                buckets[lbl] = entry;
            }
        }
    }

    const hasFamilyMetadata = Boolean(buckets && Object.keys(buckets).length > 0);
    const maxCast = hasFamilyMetadata
        ? Math.max(...Object.values(buckets).map(b => b.max_cast))
        : (isDistilled || isVideo ? 2 : 6);
    const nativePixels = resolveNativePixelBudget(spec || hostNodeOrFamily || null);

    return {
        _isModelFamilyContext: true,
        familyKey,
        spec,
        nativePixels,
        isDistilled,
        isVideo,
        buckets: hasFamilyMetadata ? buckets : null,
        maxCast,
        hasFamilyMetadata
    };
}

export function getRatioCastBuckets(modelFamilyOrSpec = null) {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    return ctx.buckets ? { ...ctx.buckets } : {};
}

export function getAvailableRatiosForFamily(modelFamilyOrSpec = null) {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    return ctx.buckets ? Object.keys(ctx.buckets) : [];
}

export function getRatioCastBudget(modelFamilyOrSpec = null, aspectRatio = "1:1") {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    if (!ctx.buckets) return null;
    const clean = String(aspectRatio || "").trim();
    if (clean && ctx.buckets[clean]) {
        return { ...ctx.buckets[clean] };
    }
    const parsed = parseAspectRatioValue(clean);
    const targetAr = parsed?.ratio;
    if (!Number.isFinite(targetAr) || targetAr <= 0) return null;

    let bestEntry = null;
    let bestDist = Infinity;
    for (const entry of Object.values(ctx.buckets)) {
        const bAr = Number(entry?.ratio_value || 0);
        if (!Number.isFinite(bAr) || bAr <= 0) continue;
        const dist = Math.abs(Math.log(targetAr / bAr));
        if (dist <= RATIO_MATCH_LOG_TOLERANCE && (
            dist < bestDist - 1e-9 ||
            (Math.abs(dist - bestDist) <= 1e-9 && entry.max_cast > (bestEntry?.max_cast || 0))
        )) {
            bestDist = dist;
            bestEntry = entry;
        }
    }
    return bestEntry ? { ...bestEntry } : null;
}

export function max_cast_for_family(modelFamilyOrSpec = null) {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    return ctx.maxCast;
}

export function allowed_ratios_for_cast(modelFamilyOrSpec = null, castCount = 1) {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    if (!ctx.buckets) return [];
    const needed = Math.max(1, Math.trunc(Number(castCount) || 1));
    return Object.entries(ctx.buckets)
        .filter(([, b]) => Number(b.max_cast) >= needed)
        .map(([ratio]) => ratio);
}

export function isRatioAllowedForFamilyCast(modelFamilyOrSpec = null, aspectRatio = "1:1", castCount = 1) {
    const ctx = resolveModelFamilyContext(modelFamilyOrSpec);
    const needed = Math.max(1, Math.trunc(Number(castCount) || 1));
    if (!ctx.hasFamilyMetadata) {
        const ar = parseAspectRatioValue(aspectRatio)?.ratio || 1.0;
        if (needed >= 3 && ar < 0.72) return false;
        if (needed >= 2 && ar < 0.50) return false;
        return true;
    }
    const budget = getRatioCastBudget(ctx, aspectRatio);
    return Boolean(budget && budget.max_cast >= needed);
}

export const maxCastForFamily = max_cast_for_family;
export const allowedRatiosForCast = allowed_ratios_for_cast;

function extractCardAspectRatio(card) {
    if (!card || typeof card !== "object") return "";
    const direct = String(card.aspect_ratio || "").trim();
    if (direct) return direct;
    const lbl = String(card.label || "");
    const m = lbl.match(/(\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?)/);
    return m ? m[1].replace(/\s+/g, "") : "";
}

function cardSearchBlob(card) {
    if (!card || typeof card !== "object") return "";
    const parts = [String(card.card_id || card.id || ""), String(card.label || "")];
    if (typeof card.tokens === "string") {
        parts.push(card.tokens);
    } else if (card.tokens && typeof card.tokens === "object") {
        for (const v of Object.values(card.tokens)) {
            if (v) parts.push(String(v));
        }
    }
    return parts.join(" ").toLowerCase();
}

function isTightFramingCard(card) {
    if (!card || typeof card !== "object") return false;
    const cId = String(card.card_id || card.id || "").toLowerCase().trim();
    if (TIGHT_FRAMING_IDS.has(cId)) return true;
    return TIGHT_FRAMING_RE.test(cardSearchBlob(card));
}

function stripLowerBodySegments(text) {
    if (!text || typeof text !== "string") return "";
    const out = [];
    for (const rawSeg of text.split(",")) {
        const seg = rawSeg.trim();
        if (!seg) continue;
        if (!LOWER_BODY_SEGMENT_RE.test(seg)) {
            out.push(seg);
            continue;
        }
        const words = seg.split(/\s+/).filter(Boolean);
        if (words.length > 4 || /\b(and|with)\b/i.test(seg)) {
            const cleaned = seg
                .replace(LOWER_BODY_CLAUSE_RE, "")
                .replace(/\s+\b(and|with)\b\s*$/i, "")
                .replace(/\s{2,}/g, " ")
                .replace(/^[,.\s]+|[\s,]+$/g, "")
                .trim();
            if (cleaned && !LOWER_BODY_SEGMENT_RE.test(cleaned)) {
                out.push(cleaned);
            }
        }
    }
    return out.join(", ").replace(/,\s*,+/g, ", ").trim();
}

function _normalizeTagToken(raw) {
    if (raw === null || raw === undefined) return "";
    const s = String(raw).toLowerCase().trim();
    if (!s) return "";
    const colonIdx = s.indexOf(":");
    if (colonIdx > 0) {
        const prefix = s.slice(0, colonIdx).trim().replace(/[\s-]+/g, "_");
        const valRaw = s.slice(colonIdx + 1).trim().replace(/[\s-]+/g, "_");
        const valNorm = ENV_TAG_ALIASES[valRaw] || valRaw;
        return prefix && valNorm ? `${prefix}:${valNorm}` : "";
    }
    const clean = s.replace(/[\s-]+/g, "_");
    return ENV_TAG_ALIASES[clean] || clean;
}

function _normalizeEnvTextBlob(envCard, theme = null) {
    const parts = [];
    if (typeof envCard === "string") {
        parts.push(envCard);
    } else if (envCard && typeof envCard === "object") {
        for (const k of ["id", "card_id", "label", "booru", "prose", "prompt", "natural", "danbooru"]) {
            if (typeof envCard[k] === "string" && envCard[k].trim()) parts.push(envCard[k]);
        }
        if (typeof envCard.tokens === "string") {
            parts.push(envCard.tokens);
        } else if (envCard.tokens && typeof envCard.tokens === "object") {
            for (const v of Object.values(envCard.tokens)) {
                if (typeof v === "string" && v.trim()) parts.push(v);
            }
        }
    }
    const envText = parts.join(" ").toLowerCase().replace(/_/g, " ");
    const themeParts = [];
    if (theme && typeof theme === "object") {
        for (const k of ["theme_id", "id", "label", "theme_name", "category", "rating"]) {
            if (typeof theme[k] === "string" && theme[k].trim()) themeParts.push(theme[k]);
        }
    }
    const themeText = themeParts.join(" ").toLowerCase().replace(/_/g, " ");
    return { envText, themeText, fullText: `${envText} ${themeText}`.trim() };
}

function _inferSettingWeatherTime(primary) {
    let setting = "outdoor";
    const isVoid = /\b(void|zero[\s-]?gravity|outer\s+space|starfield|limbo|abstract\s+backdrop|endless\s+(?:white|black)|orbital\s+void)\b/.test(primary);
    const isVehicle = /\b(cockpit|car\s+interior|sedan|limousine|train\s+(?:car|compartment)|subway\s+car|bus\s+interior|airplane|aircraft|jet\s+cabin|yacht\s+cabin|ship\s+cabin|catamaran|spaceship|starship|mech\s+cockpit|convertible|van\s+interior|truck\s+cab|submarine|carriage)\b/.test(primary);
    const isWater = /\b(underwater|submerged|swimming\s+pool|infinity\s+pool|hot\s+spring|onsen|bathhouse|jacuzzi|hot\s+tub|coral\s+reef|in\s+the\s+water|open\s+ocean|deep\s+sea)\b/.test(primary);
    const isOutdoorAnchor = /\b(porch|veranda|balcony|terrace|rooftop|patio|clearing|trail|footpath|forest|woods|mountain|alpine|peak|valley|canyon|desert|dune|beach|coast|coastal|cliff|cliffside|island|cove|garden|courtyard|park|street|alley|alleyway|boardwalk|pier|bridge|plaza|square|ruins|battlefield|meadow|field|fjord|glacier|tundra|savanna|jungle|swamp|marsh|wasteland|highway|road|sidewalk|cityscape|skyline|overlook|pavilion|cabana|campsite|outdoor|outside|open[\s-]air)\b/.test(primary);
    const isIndoorAnchor = /\b(interior|room|lounge|kitchen|bedroom|loft|hall|hallway|corridor|attic|basement|cellar|dungeon|boudoir|salon|studio|office|library|tavern|bar\s+interior|cafe|coffee\s+shop|diner|restaurant|club|nightclub|cathedral|sanctum|throne\s+room|vault|bunker|laboratory|lab|ward|clinic|classroom|dojo|gym|locker\s+room|sauna|closet|elevator|stairwell|warehouse|garage|workshop|greenhouse|conservatory|window\s+(?:seat|nook)|nook|hearth\s+lounge|fireplace|woodshed|brothel|saloon|apothecary|chamber|penthouse|apartment|suite|hotel|indoor)\b/.test(primary);

    if (isVoid) setting = "void";
    else if (isVehicle) setting = "vehicle";
    else if (isWater && !isIndoorAnchor) setting = "water";
    else if (isIndoorAnchor && !isOutdoorAnchor) setting = "indoor";
    else if (isOutdoorAnchor && !isIndoorAnchor) setting = "outdoor";
    else if (isIndoorAnchor && isOutdoorAnchor) {
        setting = /\b(interior|room|lounge|kitchen|bedroom|loft|nook|chamber|dungeon|boudoir|studio|office|library|elevator|closet|corridor|hallway|cellar|basement)\b/.test(primary)
            ? "indoor"
            : "outdoor";
    } else if (/\b(wall|ceiling|floor|furniture|desk|sofa|bed|couch|rug|curtain|rafter)\b/.test(primary)) {
        setting = "indoor";
    }

    let weather = (setting === "indoor" || setting === "vehicle" || setting === "void") ? "none" : "clear";
    if (setting === "outdoor" || setting === "water") {
        if (/\b(storm|thunder|lightning|blizzard|tempest|hurricane|typhoon|gale|downpour|torrential)\b/.test(primary)) weather = "storm";
        else if (/\b(snow|snowfall|snowy|snowbound|snowdrift|frost|frosted|icicle|powder\s+snow|glacier|ice|icy)\b/.test(primary)) weather = "snow";
        else if (/\b(rain|rainy|rainfall|rain[\s-]slicked|rain[\s-]soaked|wet\s+pavement|drizzle|puddle|monsoon)\b/.test(primary)) weather = "rain";
        else if (/\b(fog|foggy|mist|misty|haze|hazy|smog|cloud[\s-]shrouded)\b/.test(primary)) weather = "fog";
    }

    let time;
    if (/\b(sunset|sunrise|golden\s+hour|alpenglow|dusk|dawn|twilight|late[\s-]afternoon)\b/.test(primary)) time = "golden_hour";
    else if (/\b(night|midnight|moonlight|moonlit|starlight|starry|nocturnal|after\s+dark|dark\s+sky|late\s+night)\b/.test(primary)) time = "night";
    else if (/\b(daylight|midday|morning|afternoon|sunlit|sunshine|sunny|noon|bright\s+blue\s+sky|bright\s+sky|overcast\s+day)\b/.test(primary)) time = "day";
    else if (setting === "indoor" || setting === "vehicle" || /\b(neon|fluorescent|spotlight|stage\s+light|studio\s+light|lamp|lantern|candle|candlelight|fireplace|hearth|chandelier|fairy\s+lights|club\s+light|hologram|terminal)\b/.test(primary)) time = "artificial";
    else time = "day";

    return { setting, weather, time };
}

export function inferEnvTags(envCard = null, theme = null) {
    const { envText, themeText, fullText } = _normalizeEnvTextBlob(envCard, theme);
    const primary = envText || fullText;
    const { setting, weather, time } = _inferSettingWeatherTime(primary);

    let temp = "mild";
    const warmInterior = setting === "indoor" && /\b(warm|cozy|fireplace|hearth|heated|stove|candle|firelight)\b/.test(primary);
    if (/\b(sauna|boiler\s+room|forge|foundry|volcanic|lava|inferno|desert|dune|sun[\s-]baked|sweltering|scorching|arid|tropical|jungle|savanna|beach|lagoon|summer\s+heat|humid)\b/.test(primary)) temp = "hot";
    else if (!warmInterior && /\b(snow|winter|frost|frosted|ice|icy|freezing|chilly|glacial|alpine|arctic|tundra|fjord|blizzard|cold\s+air|icicle|polar)\b/.test(primary)) temp = "cold";
    else if (/\b(tropical|desert|volcanic|summer\s+beach)\b/.test(themeText) && setting !== "indoor") temp = "hot";
    else if (/\b(winter|arctic|tundra|alpine|fjord|snowbound)\b/.test(themeText) && !warmInterior && setting !== "indoor") temp = "cold";

    const vibeSet = new Set();
    const isNsfwTheme = Boolean(theme?._is_nsfw || /^(nsfw|explicit|r18|adult)$/i.test(String(theme?.rating || "").trim()));
    if (isNsfwTheme || /\b(nsfw|boudoir|brothel|bdsm|fetish|lingerie|erotic|sensual|strip\s+club|love\s+hotel|harem|succubus)\b/.test(fullText)) vibeSet.add("nsfw");
    if (/\b(cyberpunk|sci[\s-]?fi|futuristic|neon|hologram|holographic|spaceship|starship|orbital|zero[\s-]?gravity|mech|android|cybernetic|synthwave|space\s+station|laser|plasma|megacity|cryo|airlock)\b/.test(fullText)) vibeSet.add("scifi");
    if (/\b(fantasy|medieval|castle|tavern|wizard|witch|apothecary|dragon|elven|elf|fae|fairy|magic|magical|arcane|rune|sorcery|vampire|sanctum|dungeon|kingdom|knight|viking|mythic|enchanted|alchemy)\b/.test(fullText)) vibeSet.add("fantasy");
    if (/\b(ballroom|gala|masquerade|opera|palace|mansion|penthouse|chandelier|banquet|red\s+carpet|cocktail\s+lounge|luxury|velvet|vip|embassy|formal|royal|aristocrat|black[\s-]tie|cathedral)\b/.test(fullText)) vibeSet.add("formal");
    if (/\b(cozy|cabin|cafe|coffee|beach|resort|park|living\s+room|kitchen|bedroom|porch|backyard|diner|laundromat|apartment|dorm|picnic|camp|pub|casual|lounge|boardwalk|poolside)\b/.test(fullText)) vibeSet.add("casual");
    if (/\b(modern|urban|city|street|alley|office|subway|penthouse|apartment|gym|studio|cafe|diner|club|nightclub|hotel|resort|rooftop|highway|mall|classroom|clinic|lab|laboratory|contemporary)\b/.test(fullText)) vibeSet.add("modern");
    if (vibeSet.size === 0) vibeSet.add("modern");

    let space = setting === "vehicle" ? "tight" : "open";
    const isTightSpace = /\b(tight|cramped|narrow|small|closet|elevator|cockpit|booth|nook|alcove|corridor|hallway|alley|alleyway|cell|cage|tunnel|shaft|crawlspace|car\s+interior|sedan|limousine|loft|attic|van\s+interior|truck\s+cab|stairwell|changing\s+room|dressing\s+room|phone\s+booth|shower|hot\s+tub|bunk|pod|capsule|tiny|intimate|confined|enclosed|woodshed|pantry|kitchenette|train\s+compartment)\b/.test(primary);
    const isOpenSpace = /\b(open|vast|expansive|sweeping|wide|panorama|panoramic|horizon|vista|clearing|plaza|square|beach|ocean|sea|mountain|valley|canyon|desert|field|meadow|fjord|rooftop|balcony|overlook|terrace|courtyard|stadium|arena|cathedral|grand\s+hall|ballroom|hangar|warehouse|atrium|skyline|boardwalk|lagoon|cove|cliffside|savanna|tundra|wasteland|landscape)\b/.test(primary);
    if (isTightSpace && !isOpenSpace) space = "tight";
    else if (isOpenSpace && !isTightSpace) space = "open";
    else if (isTightSpace && isOpenSpace) {
        space = /\b(closet|elevator|cockpit|booth|nook|alcove|cell|cage|tunnel|shaft|car\s+interior|train\s+compartment|capsule|pod|loft|woodshed|alley|alleyway|corridor|hallway)\b/.test(primary) ? "tight" : "open";
    }

    return { setting, weather, time, temp, vibe: Array.from(vibeSet), space };
}

function _buildEnvTagSet(anchor = null) {
    const tagSet = new Set();
    if (!anchor) return tagSet;
    if (anchor instanceof Set) {
        for (const t of anchor) {
            const norm = _normalizeTagToken(t);
            if (norm) tagSet.add(norm);
        }
        return tagSet;
    }
    if (Array.isArray(anchor)) {
        for (const t of anchor) {
            const norm = _normalizeTagToken(t);
            if (norm) tagSet.add(norm);
        }
        return tagSet;
    }
    if (typeof anchor !== "object") return tagSet;
    if (anchor.tags instanceof Set) {
        for (const t of anchor.tags) {
            const norm = _normalizeTagToken(t);
            if (norm) tagSet.add(norm);
        }
    } else if (Array.isArray(anchor.tags)) {
        for (const t of anchor.tags) {
            const norm = _normalizeTagToken(t);
            if (norm) tagSet.add(norm);
        }
    }
    const addField = (field, rawVal) => {
        if (!rawVal) return;
        const vals = Array.isArray(rawVal) ? rawVal : [rawVal];
        for (const v of vals) {
            const norm = _normalizeTagToken(v);
            if (!norm) continue;
            tagSet.add(norm);
            if (!norm.includes(":")) tagSet.add(`${field}:${norm}`);
        }
    };
    for (const field of ["setting", "weather", "time", "temp", "vibe", "space"]) {
        if (anchor[field] !== undefined && anchor[field] !== null) {
            addField(field, anchor[field]);
        }
    }
    return tagSet;
}

export function resolveEnvAnchorTags(envCard = null, theme = null) {
    const rawExplicit = (envCard && typeof envCard === "object")
        ? (envCard.env_tags || envCard.env || null)
        : null;

    const explicitFields = {};
    const extraTags = [];

    if (Array.isArray(rawExplicit)) {
        const vibeArr = [];
        for (const raw of rawExplicit) {
            const norm = _normalizeTagToken(raw);
            if (!norm) continue;
            const colonIdx = norm.indexOf(":");
            if (colonIdx > 0) {
                const f = norm.slice(0, colonIdx);
                const v = norm.slice(colonIdx + 1);
                if (f === "vibe" && ENV_SCHEMA_SETS.vibe.has(v)) vibeArr.push(v);
                else if (ENV_SCHEMA_SETS[f]?.has(v)) explicitFields[f] = v;
                else extraTags.push(norm);
            } else if (ENV_SCHEMA_SETS.setting.has(norm)) explicitFields.setting = norm;
            else if (ENV_SCHEMA_SETS.weather.has(norm)) explicitFields.weather = norm;
            else if (ENV_SCHEMA_SETS.time.has(norm)) explicitFields.time = norm;
            else if (ENV_SCHEMA_SETS.temp.has(norm)) explicitFields.temp = norm;
            else if (ENV_SCHEMA_SETS.vibe.has(norm)) vibeArr.push(norm);
            else if (ENV_SCHEMA_SETS.space.has(norm)) explicitFields.space = norm;
            else extraTags.push(norm);
        }
        if (vibeArr.length > 0) explicitFields.vibe = Array.from(new Set(vibeArr));
    } else if (rawExplicit && typeof rawExplicit === "object") {
        for (const field of ["setting", "weather", "time", "temp", "space"]) {
            if (rawExplicit[field] !== undefined && rawExplicit[field] !== null) {
                const norm = _normalizeTagToken(rawExplicit[field]);
                if (ENV_SCHEMA_SETS[field].has(norm)) explicitFields[field] = norm;
                else if (norm) extraTags.push(`${field}:${norm}`);
            }
        }
        if (rawExplicit.vibe !== undefined && rawExplicit.vibe !== null) {
            const rawVibes = Array.isArray(rawExplicit.vibe) ? rawExplicit.vibe : [rawExplicit.vibe];
            const cleaned = [];
            for (const v of rawVibes) {
                const norm = _normalizeTagToken(v);
                if (!norm) continue;
                if (ENV_SCHEMA_SETS.vibe.has(norm)) cleaned.push(norm);
                else extraTags.push(norm);
            }
            if (cleaned.length > 0) explicitFields.vibe = Array.from(new Set(cleaned));
        }
        if (Array.isArray(rawExplicit.tags)) {
            for (const t of rawExplicit.tags) {
                const norm = _normalizeTagToken(t);
                if (norm) extraTags.push(norm);
            }
        }
    }

    const explicitCount = Object.keys(explicitFields).length;
    const inferred = explicitCount === 6 ? null : inferEnvTags(envCard, theme);
    const setting = explicitFields.setting || inferred.setting;
    const weather = explicitFields.weather || inferred.weather;
    const time = explicitFields.time || inferred.time;
    const temp = explicitFields.temp || inferred.temp;
    const vibe = explicitFields.vibe || inferred.vibe;
    const space = explicitFields.space || inferred.space;

    const anchor = {
        setting,
        weather,
        time,
        temp,
        vibe: Array.isArray(vibe) ? [...vibe] : [vibe],
        space,
        envId: (envCard && typeof envCard === "object") ? String(envCard.id || envCard.card_id || "") : "",
        source: explicitCount === 6 ? "explicit" : (explicitCount > 0 ? "hybrid" : "inferred"),
        tags: new Set()
    };
    anchor.tags = _buildEnvTagSet(anchor);
    for (const extra of extraTags) anchor.tags.add(extra);
    return anchor;
}

export function isUniversalEnvCard(card) {
    if (!card || typeof card !== "object") return true;
    const hasReq = Array.isArray(card.requires) && card.requires.filter(Boolean).length > 0;
    const hasExc = Array.isArray(card.excludes) && card.excludes.filter(Boolean).length > 0;
    return !hasReq && !hasExc;
}

const LIGHT_TIME_DAY_RE = /\b(?:daylight|daytime|midday|morning|afternoon|sunlit|sunshine|sunny|high[\s-]?noon|noon|direct\s+sunlight|slanted\s+sunlight|clear[\s-]sky\s+(?:afternoon|day)|bright\s+sun(?:light)?|overcast\s+day(?:light)?)\b/i;
const LIGHT_TIME_GOLDEN_RE = /\b(?:golden[\s-]?hour|sunset|sunrise|dawn|dusk|twilight|alpenglow|late[\s-]?afternoon)\b/i;
const LIGHT_TIME_NIGHT_RE = /\b(?:night|nighttime|after[\s-]?dark|midnight|moonlight|moonlit|starlight|starry|starlit|nocturnal|late[\s-]?night|dark\s+(?:urban\s+)?sky|night\s+sky|floodlight(?:s|ed)?\s+night|stadium\s+floodlights)\b/i;

function _cardTextBlobForTime(card) {
    if (typeof card === "string") return card.toLowerCase().replace(/_/g, " ");
    if (!card || typeof card !== "object") return "";
    const parts = [];
    for (const k of ["id", "card_id", "label", "booru", "prose", "prompt", "natural", "danbooru"]) {
        if (typeof card[k] === "string" && card[k].trim()) parts.push(card[k]);
    }
    if (typeof card.tokens === "string" && card.tokens.trim()) {
        parts.push(card.tokens);
    } else if (card.tokens && typeof card.tokens === "object") {
        for (const v of Object.values(card.tokens)) {
            if (typeof v === "string" && v.trim()) parts.push(v);
        }
    }
    return parts.join(" ").toLowerCase().replace(/_/g, " ");
}

function _resolveEnvTimeOfDay(envCard = null, envTags = null) {
    let tVal = "";
    if (envTags && typeof envTags === "object" && !Array.isArray(envTags) && !(envTags instanceof Set)) {
        tVal = _normalizeTagToken(envTags.time);
    } else if (envTags) {
        const tagSet = _buildEnvTagSet(envTags);
        for (const cand of ["night", "golden_hour", "day", "artificial"]) {
            if (tagSet.has(cand) || tagSet.has(`time:${cand}`)) {
                tVal = cand;
                break;
            }
        }
    }
    const blob = _cardTextBlobForTime(envCard);
    if (blob) {
        if (LIGHT_TIME_NIGHT_RE.test(blob) && tVal !== "night") {
            if (/\b(?:after[\s-]?dark|midnight|moonlight|moonlit|nocturnal|nighttime|late[\s-]?night|dark\s+sky)\b/i.test(blob)) {
                return "night";
            }
        }
        if (!tVal) {
            if (LIGHT_TIME_GOLDEN_RE.test(blob)) return "golden_hour";
            if (LIGHT_TIME_NIGHT_RE.test(blob)) return "night";
            if (LIGHT_TIME_DAY_RE.test(blob)) return "day";
        }
    }
    return tVal;
}

function _classifyLightingTime(card) {
    if (!card || typeof card !== "object") return "neutral";
    const reqList = Array.isArray(card.requires) ? card.requires.map(_normalizeTagToken) : [];
    const excList = Array.isArray(card.excludes) ? card.excludes.map(_normalizeTagToken) : [];
    if (reqList.includes("night") || reqList.includes("time:night")) return "night";
    if (reqList.includes("day") || reqList.includes("time:day")) return "day";
    if (reqList.includes("golden_hour") || reqList.includes("time:golden_hour")) return "golden_hour";

    const blob = _cardTextBlobForTime(card);
    const hasDay = LIGHT_TIME_DAY_RE.test(blob);
    const hasGolden = LIGHT_TIME_GOLDEN_RE.test(blob);
    const hasNight = LIGHT_TIME_NIGHT_RE.test(blob);

    if (hasNight && !hasDay && !hasGolden) return "night";
    if (hasDay && !hasNight) return "day";
    if (hasGolden && !hasNight && !hasDay) return "golden_hour";
    if (hasNight && (hasDay || hasGolden)) {
        if (excList.includes("night") || excList.includes("time:night")) {
            return hasDay ? "day" : "golden_hour";
        }
        return "night";
    }
    return "neutral";
}

export function filterLightingByTimeOfDay(pool = [], envCard = null, envTags = null, mode = "harmony", fallbackPool = null) {
    const items = Array.isArray(pool) ? pool.filter(Boolean) : [];
    if (items.length === 0) return [];
    if (String(mode || "harmony").toLowerCase().trim() === "chaos") return items;

    const envTime = _resolveEnvTimeOfDay(envCard, envTags);
    if (envTime !== "night" && envTime !== "day" && envTime !== "golden_hour") return items;

    const partition = (cands) => {
        const exact = [];
        const neutral = [];
        const softAlt = [];
        for (const c of cands) {
            const lt = _classifyLightingTime(c);
            if (envTime === "night") {
                if (lt === "night") exact.push(c);
                else if (lt === "neutral") neutral.push(c);
                else if (lt === "golden_hour") softAlt.push(c);
            } else if (envTime === "day") {
                if (lt === "day") exact.push(c);
                else if (lt === "neutral") neutral.push(c);
                else if (lt === "golden_hour") softAlt.push(c);
            } else if (envTime === "golden_hour") {
                if (lt === "golden_hour") exact.push(c);
                else if (lt === "neutral") neutral.push(c);
                else if (lt === "day") softAlt.push(c);
            }
        }
        return { exact, neutral, softAlt };
    };

    const { exact, neutral, softAlt } = partition(items);
    if (envTime === "night") {
        const compat = [...exact, ...neutral];
        if (compat.length > 0) return compat;
    } else {
        const compat = [...exact, ...neutral, ...softAlt];
        if (compat.length > 0) return compat;
    }

    if (Array.isArray(fallbackPool) && fallbackPool.length > 0) {
        const allItems = fallbackPool.filter(Boolean);
        const fb = partition(allItems);
        if (envTime === "night") {
            const fbCompat = [...fb.exact, ...fb.neutral];
            if (fbCompat.length > 0) return fbCompat;
            if (fb.softAlt.length > 0) return fb.softAlt;
        } else {
            const fbCompat = [...fb.exact, ...fb.neutral, ...fb.softAlt];
            if (fbCompat.length > 0) return fbCompat;
        }
    }

    if (softAlt.length > 0) return softAlt;
    return items;
}

export function passesEnvTagGate(card, envTags, mode = "harmony") {
    if (String(mode || "harmony").toLowerCase().trim() === "chaos") return true;
    if (!card || typeof card !== "object") return true;
    const reqList = Array.isArray(card.requires) ? card.requires.filter(Boolean) : [];
    const excList = Array.isArray(card.excludes) ? card.excludes.filter(Boolean) : [];
    if (reqList.length === 0 && excList.length === 0) return true;
    const tagSet = _buildEnvTagSet(envTags);
    for (const rawReq of reqList) {
        const req = _normalizeTagToken(rawReq);
        if (req && !tagSet.has(req)) return false;
    }
    for (const rawExc of excList) {
        const exc = _normalizeTagToken(rawExc);
        if (exc && tagSet.has(exc)) return false;
    }
    return true;
}

export function isExtremeWideShotCard(card) {
    if (!card || typeof card !== "object") return false;
    const cId = String(card.card_id || card.id || "").toLowerCase().trim();
    if (EXTREME_WIDE_SHOT_IDS.has(cId)) return true;
    return EXTREME_WIDE_SHOT_RE.test(cardSearchBlob(card));
}

function _isPoseCompatibleWithTightFraming(poseEntry, scenario = null) {
    for (const item of [poseEntry, scenario]) {
        if (!item || typeof item !== "object") continue;
        if (item.tight_safe === false) return false;
        if (item.tight_safe === true) return true;
        const exc = Array.isArray(item.excludes) ? item.excludes.map(_normalizeTagToken) : [];
        if (exc.includes("tight_framing") || exc.includes("closeup") || exc.includes("bust")) return false;
        const req = Array.isArray(item.requires) ? item.requires.map(_normalizeTagToken) : [];
        if (req.includes("full_body") || req.includes("wide_shot")) return false;
    }
    const text = [
        typeof poseEntry === "string" ? poseEntry : "",
        poseEntry?.label || "",
        poseEntry?.booru || "",
        poseEntry?.prose || "",
        poseEntry?.prompt || ""
    ].join(" ");
    if (text && TIGHT_INCOMPATIBLE_POSE_RE.test(text)) return false;
    return true;
}

export function extractCameraBiasHints(envCard = null, themeCard = null, sectionId = "") {
    const secKey = String(sectionId || "").toLowerCase().trim();
    const out = [];
    const collect = (raw) => {
        if (!raw) return;
        if (Array.isArray(raw)) {
            for (const item of raw) {
                if (typeof item === "string" && item.trim()) out.push(item.trim().toLowerCase());
            }
        } else if (typeof raw === "object") {
            const keys = [secKey];
            if (secKey === "shot_framing") keys.push("framing", "shot");
            else if (secKey === "vantage_composition") keys.push("vantage", "angle");
            else if (secKey === "lens_aperture") keys.push("lens", "aperture");
            for (const k of keys) {
                const v = raw[k];
                if (Array.isArray(v)) {
                    for (const item of v) {
                        if (typeof item === "string" && item.trim()) out.push(item.trim().toLowerCase());
                    }
                } else if (typeof v === "string" && v.trim()) {
                    out.push(v.trim().toLowerCase());
                }
            }
        }
    };
    collect(envCard?.camera_bias);
    collect(envCard?.camera_hints);
    collect(themeCard?.camera_bias);
    collect(themeCard?.camera_hints);
    return Array.from(new Set(out));
}

export function matchesCameraBiasHint(card, hints = []) {
    if (!card || typeof card !== "object" || !Array.isArray(hints) || hints.length === 0) return false;
    const cId = String(card.card_id || card.id || "").toLowerCase().trim();
    const cIdSpaced = cId.replace(/[_-]+/g, " ");
    const blob = cardSearchBlob(card).replace(/[_-]+/g, " ");
    for (const rawHint of hints) {
        const h = String(rawHint || "").toLowerCase().trim();
        if (!h) continue;
        const hUnderscored = h.replace(/[\s-]+/g, "_");
        const hSpaced = h.replace(/[_-]+/g, " ");
        if (cId === h || cId === hUnderscored) return true;
        if (cId.includes(hUnderscored) || cIdSpaced.includes(hSpaced)) return true;
        if (blob.includes(hSpaced)) return true;
    }
    return false;
}

function _extractLinkedProp(roleEntry = null, fallbackScenario = null) {
    const check = (obj) => {
        if (!obj || typeof obj !== "object") return null;
        const lp = obj.linked_prop;
        if (typeof lp === "string" && lp.trim()) return lp.trim();
        if (lp && typeof lp === "object" && Object.keys(lp).length > 0) return lp;
        return null;
    };
    return check(roleEntry) || check(fallbackScenario);
}

function _extractScenarioRole(scenario, slotIdx = 0) {
    if (scenario === null || scenario === undefined) return null;
    if (typeof scenario !== "object") return scenario;
    const roleKey = String(slotIdx + 1);
    if (scenario[roleKey] !== undefined) return scenario[roleKey];
    if (Array.isArray(scenario.roles) && scenario.roles.length > 0) {
        return scenario.roles[slotIdx % scenario.roles.length];
    }
    const numKeys = Object.keys(scenario).filter(k => /^\d+$/.test(k)).sort((a, b) => Number(a) - Number(b));
    if (numKeys.length > 0) return scenario[numKeys[slotIdx % numKeys.length]];
    return slotIdx === 0 ? scenario : null;
}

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
        const scenarios = activeTheme?.scenarios || {};
        const castKeys = { 1: "solo", 2: "duo", 3: "trio", 4: "quad", 5: "penta", 6: "hexa" };
        let scList = Array.isArray(scenarios[castKeys[castCount]]) && scenarios[castKeys[castCount]].length > 0
            ? scenarios[castKeys[castCount]]
            : null;
        if (!scList && castCount >= 5 && Array.isArray(scenarios.quad) && scenarios.quad.length > 0) scList = scenarios.quad;
        if (!scList && Array.isArray(scenarios.solo) && scenarios.solo.length > 0) scList = scenarios.solo;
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
        const rawPropPool = Array.isArray(activeTheme.props_held_items)
            ? activeTheme.props_held_items.filter(Boolean)
            : (Array.isArray(activeTheme.props) ? activeTheme.props.filter(Boolean) : []);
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

        // Top-Down Roll Order inside Theme (Phase 2B):
        // 1. ENV (stamps this.activeEnvTags)
        const envPool = Array.isArray(activeTheme.environments) ? activeTheme.environments.filter(Boolean) : [];
        this.activeRolledEnvironment = envPool.length > 0
            ? this._pickThemePoolItem(envPool, `env_${themeId}`)
            : null;
        this.activeEnvTags = resolveEnvAnchorTags(this.activeRolledEnvironment, activeTheme);

        // 2. Lighting (gated by ENV + time-of-day conflict guard; required category)
        const rawLightPool = Array.isArray(activeTheme.thematic_lighting) && activeTheme.thematic_lighting.length > 0
            ? activeTheme.thematic_lighting
            : (Array.isArray(activeTheme.lighting) ? activeTheme.lighting : []);
        const gatedLightPool = filterLightingByTimeOfDay(
            this._filterPoolByEnvGate(rawLightPool, { optional: false }),
            this.activeRolledEnvironment,
            this.activeEnvTags,
            this.mode,
            rawLightPool
        );
        this.activeRolledLighting = gatedLightPool.length > 0
            ? this._pickThemePoolItem(gatedLightPool, `light_${themeId}`)
            : null;

        // 3. FX (gated by ENV; optional category — empty pool skips cleanly)
        const rawFxPool = Array.isArray(activeTheme.atmospheric_fx) && activeTheme.atmospheric_fx.length > 0
            ? activeTheme.atmospheric_fx
            : (Array.isArray(activeTheme.fx) ? activeTheme.fx : []);
        const gatedFxPool = this._filterPoolByEnvGate(rawFxPool, { optional: true });
        this.activeRolledFx = gatedFxPool.length > 0
            ? this._pickThemePoolItem(gatedFxPool, `fx_${themeId}`)
            : null;

        // 4. Wardrobe per character (gated by ENV; required category)
        const unisexW = this._filterPoolByEnvGate(activeTheme.wardrobe_unisex || [], { optional: false });
        const femaleW = this._filterPoolByEnvGate(activeTheme.wardrobe_female || [], { optional: false });
        const maleW = this._filterPoolByEnvGate(activeTheme.wardrobe_male || [], { optional: false });
        const wardrobePools = { femaleW, maleW, unisexW };

        const boxIds = (this.regionalEngine?.boxes && this.regionalEngine.boxes.size > 0)
            ? Array.from(this.regionalEngine.boxes.keys()).filter(id => id >= 1 && id <= 6).sort((a, b) => a - b)
            : [];

        const isSoloGlobal = boxIds.length === 0;
        const slotList = isSoloGlobal ? [0] : boxIds;

        const chosenWardrobeBySlot = new Map();
        if (isSoloGlobal) {
            let soloGender = this._soloTargetGender || null;
            if (!soloGender) {
                const gActor = String(this.regionalEngine?.globalActor || "none").trim();
                if (gActor === "stunt_male" || gActor === "male") soloGender = "male";
                else if (gActor === "stunt_female" || gActor === "female") soloGender = "female";
                else soloGender = this._resolveGlobalDnaGender(gActor);
            }
            chosenWardrobeBySlot.set(0, this._pickWardrobeForGender(soloGender, wardrobePools));
        } else {
            slotList.forEach(boxId => {
                const box = this.regionalEngine.boxes.get(boxId);
                chosenWardrobeBySlot.set(boxId, this._pickWardrobeForGender(box?.gender, wardrobePools));
            });
        }

        // 5. Poses per character (gated by ENV + this._rolledFramingIsTight)
        const scCandidates = this._resolveScenarioPoolForTheme(activeTheme, isSoloGlobal ? 1 : castCount, slotList.length);
        const selectedScenario = scCandidates.length > 0
            ? scCandidates[Math.floor(Math.random() * scCandidates.length)]
            : null;
        const fallbackPosePool = !selectedScenario ? this._resolvePosePoolForTheme(activeTheme) : [];

        const chosenPoseBySlot = new Map();
        slotList.forEach((slotId, idx) => {
            const roleEntry = selectedScenario
                ? _extractScenarioRole(selectedScenario, idx)
                : (fallbackPosePool.length > 0 ? fallbackPosePool[Math.floor(Math.random() * fallbackPosePool.length)] : null);
            chosenPoseBySlot.set(slotId, roleEntry);

            if (!isSoloGlobal) {
                const box = this.regionalEngine.boxes.get(slotId);
                let roleBounds = null;
                if (roleEntry && typeof roleEntry === "object" && Array.isArray(roleEntry.boxes) && roleEntry.boxes.length === 4) {
                    roleBounds = roleEntry.boxes;
                } else if (selectedScenario && Array.isArray(selectedScenario.boxes) && Array.isArray(selectedScenario.boxes[idx]) && selectedScenario.boxes[idx].length === 4) {
                    roleBounds = selectedScenario.boxes[idx];
                }
                if (roleBounds && box && !box.isManualGeometry && typeof this.regionalEngine.setBoxCoords === "function") {
                    this.regionalEngine.setBoxCoords(slotId, roleBounds, false);
                }
            }
        });

        // 6. Props per character (gated by ENV; linked_prop auto-injects & skips random prop roll; empty pool skips cleanly)
        const rawPropPool = Array.isArray(activeTheme.props_held_items)
            ? activeTheme.props_held_items.filter(Boolean)
            : (Array.isArray(activeTheme.props) ? activeTheme.props.filter(Boolean) : []);
        const gatedPropPool = this._filterPoolByEnvGate(rawPropPool, { optional: true });

        slotList.forEach(slotId => {
            const roleEntry = chosenPoseBySlot.get(slotId) ?? null;
            const chosenWardrobe = chosenWardrobeBySlot.get(slotId) ?? null;
            const rawLinkedProp = _extractLinkedProp(roleEntry, slotId === 0 ? selectedScenario : null);

            let allowProp = !(roleEntry && typeof roleEntry === "object" && roleEntry.allow_prop === false);
            let chosenProp = null;
            let hasLinkedProp = false;

            if (rawLinkedProp) {
                chosenProp = this._resolveLinkedPropValue(rawLinkedProp, rawPropPool);
                allowProp = true;
                hasLinkedProp = true;
                this.rolledLinkedPropSlots.add(slotId);
            } else {
                this.rolledLinkedPropSlots.delete(slotId);
                if (allowProp && gatedPropPool.length > 0 && Math.random() < 0.60) {
                    chosenProp = gatedPropPool[Math.floor(Math.random() * gatedPropPool.length)];
                }
            }

            this.rolledAllowProp.set(slotId, allowProp);
            this.rolledBoxComponents.set(slotId, {
                pose: roleEntry,
                wardrobe: chosenWardrobe,
                prop: chosenProp,
                allowProp,
                hasLinkedProp,
                propSkippedRandom: hasLinkedProp
            });
        });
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
