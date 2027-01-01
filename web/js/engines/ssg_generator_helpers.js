// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_generator_helpers.js
// Status: Pure Constants, Ratio/Model-Family Resolvers, Environment Tag Gating,
//         Time-of-Day Lighting Filters & Camera Bias Helpers for Generator Engine
// ==========================================================================

import {
    parseAspectRatioValue,
    resolveNativePixelBudget
} from "./ssg_regional_engine.js";

export const STUNT_BASELINES = {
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

export const STUNT_VARIATION_POOLS = {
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

export const CAST_SIZE_OPTIONS = ["AUTO", "1", "2", "3", "4", "5", "6"];
export const DISTILLED_CROWD_WARNING = "Distilled/Turbo model active: full base model recommended for 3+ character regional passes";
export const AUTO_CAST_WEIGHTS = [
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
export const DISTILLED_FAMILY_RE = /(turbo|lightning|schnell|fast)/i;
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
export const CAMERA_BIAS_WEIGHT = 4.0;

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

export function extractCardAspectRatio(card) {
    if (!card || typeof card !== "object") return "";
    const direct = String(card.aspect_ratio || "").trim();
    if (direct) return direct;
    const lbl = String(card.label || "");
    const m = lbl.match(/(\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?)/);
    return m ? m[1].replace(/\s+/g, "") : "";
}

export function cardSearchBlob(card) {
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

export function isTightFramingCard(card) {
    if (!card || typeof card !== "object") return false;
    const cId = String(card.card_id || card.id || "").toLowerCase().trim();
    if (TIGHT_FRAMING_IDS.has(cId)) return true;
    return TIGHT_FRAMING_RE.test(cardSearchBlob(card));
}

export function stripLowerBodySegments(text) {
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

export function _isPoseCompatibleWithTightFraming(poseEntry, scenario = null) {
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
    collect(envCard?.engine_defaults);
    collect(themeCard?.camera_bias);
    collect(themeCard?.camera_hints);
    collect(themeCard?.engine_defaults);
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

export function _extractLinkedProp(roleEntry = null, fallbackScenario = null) {
    const check = (obj) => {
        if (!obj || typeof obj !== "object") return null;
        const lp = obj.linked_prop;
        if (typeof lp === "string" && lp.trim()) return lp.trim();
        if (lp && typeof lp === "object" && Object.keys(lp).length > 0) return lp;
        return null;
    };
    return check(roleEntry) || check(fallbackScenario);
}

export function _extractScenarioRole(scenario, slotIdx = 0) {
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

