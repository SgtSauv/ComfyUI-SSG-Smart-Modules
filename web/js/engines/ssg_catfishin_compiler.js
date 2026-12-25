// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_catfishin_compiler.js
// Status: Expression Matrix Hydration, Face-Crop DNA Sanitization, Bus/Detailer LoRA Lookups, Client-Side Prompt Compiler & Telemetry Broadcast
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import { isDitArchitecture, normalizeArchitectureKey, sniffUpstreamModel } from "../ssg_module_ui.js";
import { getTaxonomySpec, SSGBusEngine, getSocketNodeForChannel } from "../ssg_bus.js";
import {
    CATFISHIN_FACTORY_DEFAULTS,
    getNormalizedState,
    resolveCatfishinDetectorForArch,
    resolveCatfishinMicroExpMode
} from "./ssg_catfishin_state.js";

let _cachedExpressionMatrix = null;

export async function ensureExpressionMatrixLoaded() {
    if (_cachedExpressionMatrix) return _cachedExpressionMatrix;
    try {
        const res = await fetch("/ssg/matrices/expression");
        if (res.ok) {
            _cachedExpressionMatrix = await res.json();
            return _cachedExpressionMatrix;
        }
    } catch (err) {
        console.warn("[SSG Catfishin'] Failed fetching expression matrix:", err);
    }
    return { mappings: {} };
}

export function resolveIntentViaMatrix(node, intentKey, dialect = "natural") {
    if (!_cachedExpressionMatrix || !_cachedExpressionMatrix.mappings) return "";
    const rawKeys = String(intentKey || "").split(",").map(k => k.trim()).filter(Boolean);
    if (rawKeys.length === 0) return "";

    const seenTokens = new Set();
    const tokenParts = [];

    for (const key of rawKeys) {
        const entry = _cachedExpressionMatrix.mappings[key];
        if (!entry) {
            const item = node.chipEngine?.cardLookup?.get(key);
            if (item?.card) {
                const tok = (dialect === "tag" ? (item.card.tokens?.tag || item.card.tokens?.prose) : (item.card.tokens?.natural || item.card.tokens?.prose || item.card.label || "")).trim();
                if (tok && !seenTokens.has(tok.toLowerCase())) {
                    seenTokens.add(tok.toLowerCase());
                    tokenParts.push(tok);
                }
            }
            continue;
        }

        const rawPhysAccents = Array.isArray(entry.physiological_accents)
            ? entry.physiological_accents
            : (entry.physiological_accents ? [entry.physiological_accents] : []);
        const rawCosmAccents = Array.isArray(entry.cosmetic_accents)
            ? entry.cosmetic_accents
            : (entry.cosmetic_accents ? [entry.cosmetic_accents] : []);
        const accentIds = [...new Set([...rawPhysAccents, ...rawCosmAccents].filter(Boolean))];

        const microCardIds = [
            entry.eyebrows,
            entry.eyelids,
            entry.gaze,
            entry.mouth,
            entry.tongue,
            ...accentIds
        ].filter(Boolean);

        for (const cId of microCardIds) {
            if (!cId || cId === "tongue_concealed") continue;
            const item = node.chipEngine?.cardLookup?.get(cId);
            let tok = "";
            if (item?.card) {
                tok = (dialect === "tag" ? (item.card.tokens?.tag || item.card.tokens?.prose) : (item.card.tokens?.natural || item.card.tokens?.prose || item.card.label || cId.replace(/_/g, " "))).trim();
            } else {
                tok = cId.replace(/_/g, " ").trim();
            }
            if (tok && !seenTokens.has(tok.toLowerCase())) {
                seenTokens.add(tok.toLowerCase());
                tokenParts.push(tok);
            }
        }
    }

    return tokenParts.join(", ");
}

export const DNA_BODY_CLAUSE_RE = /(?:^|[^a-z])(?:(?:[a-z]+_)*breasts?|bust|cleavage|(?:large_)?pectorals?|(?:flat|lean|defined|heavily[_\s-]?built)[_\s-]?chest|flat_chest|(?:curvy|flat|small|hyper[_\s-]?curvy)[_\s-]?rear|hips[_\s-]+and[_\s-]+rear|buttocks?|(?:flat|small|large|huge|hyper)[_\s-]?ass|(?:wide[_\s-]?)?hips?|(?:straight|thick|narrow)[_\s-]?waist(?:ed)?|waist|thighs?|legs?|stature|(?:toned[_\s-]+)?athletic[_\s-]+(?:build|v-taper[_\s-]+build)|(?:muscular|shredded|obese|chubby|soft|curvy|inverted[_\s-]+triangle)[_\s-]+build|(?:slight|petite|slender|emaciated|broad|bulky|hulking|massive)[_\s-]+(?:petite[_\s-]+)?frame|petite_frame|massive_frame|broad_shoulders|soft_body|(?:hourglass|pear-shaped|apple-shaped|straight[_\s-]+slender|straight-waisted)[_\s-]+figure|hourglass_figure|pear_shape|apple_shape|inverted_triangle)(?![a-z])/i;

export const DNA_BODY_BOORU_EXACT = new Set([
    "short", "tall", "very_tall", "extremely_short", "giant", "towering",
    "emaciated", "slender", "broad_shoulders", "bulky", "hulking",
    "obese", "chubby", "soft_body", "toned", "fit", "muscular",
    "shredded", "highly_muscular", "flat_chest", "pectorals", "large_pectorals",
    "flat_ass", "small_ass", "large_ass", "huge_ass", "hyper_ass",
    "hourglass_figure", "pear_shape", "wide_hips", "apple_shape",
    "thick_waist", "inverted_triangle", "straight_waist"
]);

export const DNA_EYE_COLOR_RE = /(?:^|[^a-z])(?:(?:(?:light|dark|deep|bright|pale|vivid|piercing|glowing|icy|ice|warm|cool|soft|muted|rich|blood|fiery|canary|sapphire|emerald|ruby|crimson|honey|amethyst|obsidian|quicksilver|electric|glacial|rose|chestnut|golden|silver|metallic)[\s_-]+)*(?:red|crimson|scarlet|ruby|blue|sapphire|azure|cobalt|navy|cyan|aqua|teal|green|emerald|lime|hazel|brown|chestnut|amber|gold|golden|yellow|orange|violet|purple|amethyst|lavender|pink|rose|gray|grey|silver|black|obsidian|white|glowing|heterochromatic|heterochromia)[\s_-]+eyes?|heterochromia(?:[\s_-]+eyes?)?)(?![a-z])/gi;

export function extractDnaPromptForPreview(dnaPayload, isTagDialect = false) {
    if (!dnaPayload || typeof dnaPayload !== "object") return "";
    const posBucket = dnaPayload.compiled_dialects?.positive;
    if (posBucket && typeof posBucket === "object") {
        const order = isTagDialect ? ["booru", "pony", "prose", "natural"] : ["natural", "prose", "booru", "pony"];
        for (const key of order) {
            const val = posBucket[key];
            if (typeof val === "string" && val.trim()) return val.trim();
        }
    }
    if (typeof dnaPayload._compiled_positive === "string" && dnaPayload._compiled_positive.trim()) {
        return dnaPayload._compiled_positive.trim();
    }
    return "";
}

export function resolveNodeBusLane(node) {
    const targetSocket = node?.properties?.target_socket || node?.widgets?.find(w => w.name === "target_socket")?.value;
    const socketNode = getSocketNodeForChannel(targetSocket);
    return (socketNode?.properties?.bus_lane !== undefined) ? socketNode.properties.bus_lane : 1;
}

export function isCatfishinStandalone(node) {
    const targetSocket = node?.properties?.target_socket || node?.widgets?.find(w => w.name === "target_socket")?.value;
    const clean = String(targetSocket || "").trim();
    return !clean || clean === "None" || clean === "No Sockets Available" || clean === "Unbound";
}

export function getActiveDetailerLoraStack(node) {
    if (!node || isCatfishinStandalone(node)) return [];
    const lane = resolveNodeBusLane(node);
    if (lane === 0) return [];
    const stack = window.SSG_BUS?.channels?.[lane]?.loras?.detailer_stack;
    return Array.isArray(stack) ? stack : [];
}

export function syncDetailerTriggerToggleToToolbox(catfishinNode, entry, updatedSelectedList) {
    const lane = resolveNodeBusLane(catfishinNode);
    const graph = catfishinNode?.graph || app?.graph;
    const busLoras = window.SSG_BUS?.channels?.[lane]?.loras;
    let toolboxNode = null;

    if (graph && Array.isArray(graph._nodes)) {
        if (busLoras?.node_id !== undefined) {
            toolboxNode = graph._nodes.find(
                n => n && n.id === busLoras.node_id && (n.comfyClass === "SSGLoraToolbox" || n.type === "SSGLoraToolbox")
            ) || null;
        }
        if (!toolboxNode) {
            toolboxNode = graph._nodes.find(
                n => n && (n.comfyClass === "SSGLoraToolbox" || n.type === "SSGLoraToolbox") && n.loraCore?.getBusLane?.() === lane
            ) || null;
        }
    }

    if (toolboxNode?.loraCore) {
        const detailerSlots = toolboxNode.loraCore.getDetailerLoras?.() || [];
        const matchSlot = detailerSlots.find(s =>
            entry.id
                ? s.id === entry.id
                : (entry.file && s.name === entry.file)
        );
        if (matchSlot) {
            matchSlot._selected_triggers = new Set(updatedSelectedList);
            matchSlot.selected_triggers = [...updatedSelectedList];
            toolboxNode.loraCore.commitState();
            return true;
        }
    }

    entry.selected_triggers = [...updatedSelectedList];
    return false;
}

export function sanitizeDnaForFaceCrop(dnaText, stripEyeColor = false) {
    if (!dnaText || typeof dnaText !== "string") return "";
    const text = dnaText.trim();
    if (!text) return "";

    const joinNatList = (items) => {
        const clean = items.map(x => String(x || "").trim()).filter(Boolean);
        if (clean.length === 0) return "";
        if (clean.length === 1) return clean[0];
        if (clean.length === 2) return `${clean[0]} and ${clean[1]}`;
        return `${clean.slice(0, -1).join(", ")}, and ${clean[clean.length - 1]}`;
    };

    const hasEyeColor = (s) => {
        DNA_EYE_COLOR_RE.lastIndex = 0;
        return DNA_EYE_COLOR_RE.test(s);
    };

    if (text.includes(".")) {
        const rawSentences = text.split(/(?<=[.!?])\s+/).map(s => s.trim()).filter(Boolean);
        const cleanedSentences = [];
        for (const sent of rawSentences) {
            const hasPeriod = sent.endsWith(".");
            const core = hasPeriod ? sent.slice(0, -1).trim() : sent;

            const mHas = core.match(/^(She|He|They)\s+(has|have)\s+(.+)$/i);
            if (mHas) {
                const [, subj, verb, pred] = mHas;
                const predNorm = pred
                    .replace(/\bwith a firm,\s*rounded artificial shape\b/gi, "with a firm rounded artificial shape")
                    .replace(/\bheavy,\s*natural pendulous breasts\b/gi, "heavy natural pendulous breasts")
                    .replace(/\ba flat,\s*lean chest\b/gi, "a flat lean chest")
                    .replace(/\ba broad,\s*heavily built chest\b/gi, "a broad heavily built chest");
                const rawClauses = predNorm.split(/,\s+and\s+|,\s+|\s+and\s+/i).map(c => c.trim()).filter(Boolean);
                const kept = rawClauses.filter(c => !DNA_BODY_CLAUSE_RE.test(c) && (!stripEyeColor || !hasEyeColor(c)));
                if (kept.length > 0) {
                    cleanedSentences.push(`${subj} ${verb} ${joinNatList(kept)}${hasPeriod ? "." : ""}`);
                }
                continue;
            }

            let rebuilt = core;
            const mWith = core.match(/^(.+?)\s+with\s+(.+)$/i);
            if (mWith) {
                const headPart = mWith[1].trim();
                const withClauses = mWith[2].trim().split(/,\s+and\s+|,\s+|\s+and\s+/i).map(c => c.trim()).filter(Boolean);
                const keptWith = withClauses.filter(c => !DNA_BODY_CLAUSE_RE.test(c) && (!stripEyeColor || !hasEyeColor(c)));
                rebuilt = keptWith.length > 0 ? `${headPart} with ${joinNatList(keptWith)}` : headPart;
            }

            if (DNA_BODY_CLAUSE_RE.test(rebuilt)) {
                rebuilt = rebuilt.split(",").map(p => p.trim()).filter(p => p && !DNA_BODY_CLAUSE_RE.test(p)).join(", ");
            }
            if (stripEyeColor && rebuilt) {
                DNA_EYE_COLOR_RE.lastIndex = 0;
                rebuilt = rebuilt.replace(DNA_EYE_COLOR_RE, "");
            }
            rebuilt = rebuilt.replace(/\s{2,}/g, " ").replace(/\s*,\s*,+/g, ", ").replace(/^[\s,;]+|[\s,;]+$/g, "");
            if (rebuilt) {
                cleanedSentences.push(`${rebuilt}${hasPeriod ? "." : ""}`);
            }
        }
        return cleanedSentences.join(" ").trim();
    }

    const kept = [];
    for (const rawChunk of text.split(",")) {
        let chunk = rawChunk.trim();
        if (!chunk) continue;
        if (DNA_BODY_BOORU_EXACT.has(chunk.toLowerCase())) continue;
        if (DNA_BODY_CLAUSE_RE.test(chunk)) continue;
        if (stripEyeColor && hasEyeColor(chunk)) {
            DNA_EYE_COLOR_RE.lastIndex = 0;
            chunk = chunk.replace(DNA_EYE_COLOR_RE, "").replace(/\s{2,}/g, " ").replace(/^[\s,;-]+|[\s,;-]+$/g, "");
            if (!chunk) continue;
        }
        kept.push(chunk);
    }
    return kept.join(", ");
}

export const DOMAIN_NOISE_RE = /^(?:masterpiece|best quality|high quality|good quality|normal quality|worst quality|low quality|highres|absurdres|ultra detailed|extremely detailed|highly detailed|8k|4k|score_\d+(?:_up)?|source_\w+|rating_\w+|1girl|1boy|2girls|2boys|solo|duo|multiple girls|multiple boys|full body|upper body|lower body|cowboy shot|portrait|close-up|medium shot|wide shot|indoors|outdoors|simple background|white background|depth of field|bokeh|cinematic lighting|soft lighting|natural lighting|studio lighting|dramatic lighting)$/i;

const DOMAIN_PATTERNS = {
    face: {
        include: /(?<![a-z])(?:smil(?:e|ing)|grin(?:ning)?|smirk(?:ing)?|frown(?:ing)?|pout(?:ing)?|scowl(?:ing)?|glar(?:e|ing)|angry|annoyed|sad|cry(?:ing)?|tears?|teary|happy|cheerful|laugh(?:ing)?|giggl(?:e|ing)|blush(?:ing)?|flushed|embarrassed|shy|surprised|shocked|seductive|sultry|smug|playful|teasing|mischievous|ahegao|orgasm|ecstasy|aroused|bedroom[\s_-]+eyes|heavy[\s_-]+breathing|sweatdrop|expression(?:less)?|stoic|serious|confused|worried|scared|fearful|nervous|yandere|tsundere|dazed|drunk|sleepy|tired|bored|wink(?:ing)?|one[\s_-]+eye[\s_-]+closed|closed[\s_-]+eyes|squint(?:ing)?|raised[\s_-]+eyebrows?|furrowed[\s_-]+brows?|eyebrows?|tongue(?:[\s_-]+out)?|licking(?:[\s_-]+lips)?|open[\s_-]+mouth|mouth[\s_-]+open|closed[\s_-]+mouth|parted[\s_-]+lips|pursed[\s_-]+lips|biting[\s_-]+lips?|puckered[\s_-]+lips|lips?|lipstick|lip[\s_-]+gloss|fangs?|sharp[\s_-]+teeth|teeth|saliva|drool(?:ing)?|kiss(?:ing)?|cat[\s_-]+mouth|wavy[\s_-]+mouth|gasp(?:ing)?|pant(?:ing)?|looking[\s_-]+at[\s_-]+(?:viewer|camera|another)|eye[\s_-]+contact|direct[\s_-]+gaze|looking[\s_-]+(?:away|aside|up|down|back|to[\s_-]+the[\s_-]+side)|sideways[\s_-]+glance|glanc(?:e|ing)|staring|gaze|upturned[\s_-]+eyes|rolling[\s_-]+eyes|cross-eyed|freckles|mole|beauty[\s_-]+mark|dimples|face[\s_-]+paint|facial[\s_-]+scar|beard|mustache|stubble|makeup|eyeliner|eyeshadow|mascara)(?![a-z])|(?::[3dpo]\b)/i,
        exclude: /(?<![a-z])(?:dress|skirt|shirt|jacket|coat|pants|jeans|shorts|bikini|lingerie|armor|breasts?|bust|cleavage|thighs?|gloves?|boots?|shoes?|heels?|socks?|thighhighs|stockings|barefoot|long[\s_-]+\w*[\s_-]*hair|short[\s_-]+\w*[\s_-]*hair|ponytail|twintails)(?![a-z])/i
    },
    eyes: {
        include: /(?<![a-z])(?:eyes?|iris(?:es)?|pupils?|sclera|heterochromi(?:a|c)|eyelash(?:es)?|lashes|eyelids?|eyeliner|eyeshadow|eye[\s_-]+makeup|mascara|wink(?:ing)?|half[\s_-]?closed[\s_-]+eyes?|narrowed[\s_-]+eyes?|wide[\s_-]+eyes?|wide-eyed|sparkling[\s_-]+eyes?|glowing[\s_-]+eyes?|empty[\s_-]+eyes?|heart-shaped[\s_-]+pupils?|slit[\s_-]+pupils?|cat[\s_-]+eyes?|tareme|tsurime|sanpaku|jitome|glasses|eyeglasses|sunglasses|goggles|monocle|eye[\s_-]?patch|blindfold|visor|teary[\s_-]+eyes?|watery[\s_-]+eyes?)(?![a-z])/i,
        exclude: /(?<![a-z])(?:looking[\s_-]+at[\s_-]+(?:viewer|camera)|eyebrows?)(?![a-z])/i
    },
    hair: {
        include: /(?<![a-z])(?:hair(?:style|cut|band|pin|clip|tie|bow|ribbon|ornament)?|bangs|fringe|ahoge|ponytail|twin[\s_-]?tails?|pigtails?|braids?|braided|hair[\s_-]+bun|double[\s_-]+bun|chignon|bob[\s_-]+cut|pixie[\s_-]+cut|hime[\s_-]+cut|wolf[\s_-]+cut|undercut|mullet|mohawk|afro|dreadlocks|cornrows|curls|curly[\s_-]+hair|wavy[\s_-]+hair|straight[\s_-]+hair|messy[\s_-]+hair|sidelocks|drill[\s_-]+hair|ringlets|headband|scrunchie|tiara|crown|circlet|veil|hat|cap|beanie|beret|fedora|hood|helmet|headset|headphones|horns?|antlers|halo|(?:cat|fox|wolf|bunny|rabbit|dog|elf|pointy|animal)[\s_-]+ears?|kemonomimi|blonde|brunette|redhead|ginger|(?:silver|white|black|pink|blue|green|purple|red|gold|brown|grey|gray)-haired)(?![a-z])/i,
        exclude: /(?<![a-z])(?:pubic[\s_-]+hair|armpit[\s_-]+hair|body[\s_-]+hair|chest[\s_-]+hair|facial[\s_-]+hair)(?![a-z])/i
    },
    clothing: {
        include: /(?<![a-z])(?:dress|gown|sundress|skirt|miniskirt|shirt|t-shirt|blouse|crop[\s_-]+top|tank[\s_-]+top|camisole|tube[\s_-]+top|halter|sweater|cardigan|hoodie|jacket|coat|blazer|vest|waistcoat|suit|tuxedo|uniform|serafuku|maid|kimono|yukata|cheongsam|qipao|hanfu|bodysuit|leotard|jumpsuit|romper|overalls|catsuit|plugsuit|armor|armour|breastplate|pauldrons|cuirass|chainmail|cloak|cape|mantle|robe|tunic|poncho|shawl|scarf|pants|trousers|jeans|shorts|hotpants|leggings|tights|pantyhose|stockings|thighhighs|garter|bikini|swimsuit|lingerie|bra|bralette|corset|bustier|panties|underwear|apron|collar|choker|necktie|bow[\s_-]?tie|ribbon|belt|sash|suspenders|sleeves|off-shoulder|strapless|backless|neckline|turtleneck|frills?|frilled|lace|lacy|ruffles?|ruffled|silk|satin|velvet|denim|leather|latex|vinyl|mesh|fishnet|sheer|see-through|plaid|tartan|striped|polka[\s_-]+dot|floral[\s_-]+print|embroider(?:ed|y)|outfit|costume|attire|garment|clothing|clothes)(?![a-z])/i,
        exclude: /(?<![a-z])(?:hair[\s_-]+ribbon|hair[\s_-]+bow)(?![a-z])/i
    },
    anatomy: {
        include: /(?<![a-z])(?:breasts?|bust(?:y)?|bosom|chest|flat[\s_-]+chest|cleavage|sideboob|underboob|nipples?|areolae?|pectorals?|pecs|torso|midriff|belly|stomach|navel|abs|abdominal|ribcage|collarbone|clavicle|decollete|bare[\s_-]+shoulders|waist|hips|curvy|hourglass|plump|voluptuous|slender|petite|athletic|muscular|toned|(?:pale|fair|tan|tanned|dark|brown|ebony|olive|glossy|oiled|wet)[\s_-]+skin|tan[\s_-]?lines?|sweaty|sweat|body[\s_-]+freckles|stretch[\s_-]+marks|tattoo)(?![a-z])/i,
        exclude: /(?<![a-z])(?:hair|shoes?|boots?|gloves?|hat)(?![a-z])/i
    },
    hands: {
        include: /(?<![a-z])(?:hands?|fingers?|palm|wrists?|knuckles|gloves?|gauntlets?|mittens?|nails?|nail[\s_-]+polish|manicure|claws|rings?|bracelets?|bangle|wristband|wristwatch|cuffs|handcuffs|shackles|holding|grasping|gripping|clenching|pointing|peace[\s_-]+sign|v[\s_-]+sign|thumbs[\s_-]+up|waving|fist)(?![a-z])/i,
        exclude: /(?<![a-z])(?:toenails?|earrings?|nose[\s_-]+ring|lip[\s_-]+ring)(?![a-z])/i
    },
    feet: {
        include: /(?<![a-z])(?:foot|feet|barefoot|bare[\s_-]+feet|toes?|soles?|high[\s_-]+heels?|stilettos?|ankles?|anklets?|shoes?|boots?|sneakers?|trainers|sandals?|flip-flops|slippers?|loafers|mary[\s_-]+janes|pumps|wedges|platform[\s_-]+shoes?|geta|zori|socks?|thighhighs|thigh[\s_-]+highs|stockings|leg[\s_-]+warmers|toenails?|pedicure|footwear)(?![a-z])/i,
        exclude: /(?<![a-z])(?:head|hair|eyes?|mouth)(?![a-z])/i
    }
};

export function extractDomainPromptTokens(rawPrompt, domain = "face", isTagDialect = false) {
    if (!rawPrompt || typeof rawPrompt !== "string") return "";
    const rules = DOMAIN_PATTERNS[domain];
    if (!rules) return "";

    const cleaned = rawPrompt.replace(/<lora:[^>]+>/gi, " ").trim();
    if (!cleaned) return "";

    const candidates = [];
    const hasProseSentences = !isTagDialect && /[.!?]/.test(cleaned);
    if (hasProseSentences) {
        const sentences = cleaned.split(/(?<=[.!?])\s+|[;]+/).map(s => s.trim()).filter(Boolean);
        for (const sent of sentences) {
            const core = sent.replace(/[.!?]+$/, "").trim();
            if (!core) continue;
            const clauses = core.split(/,\s*|\s+(?:and|while)\s+/i).map(c => c.trim()).filter(Boolean);
            for (const clause of clauses) candidates.push(clause);
        }
    } else {
        let depth = 0;
        let buf = "";
        for (let i = 0; i < cleaned.length; i++) {
            const ch = cleaned[i];
            if (ch === "(") depth++;
            else if (ch === ")" && depth > 0) depth--;
            if ((ch === "," || ch === "\n" || ch === ";") && depth === 0) {
                if (buf.trim()) candidates.push(buf.trim());
                buf = "";
            } else {
                buf += ch;
            }
        }
        if (buf.trim()) candidates.push(buf.trim());
    }

    const seen = new Set();
    const matched = [];
    for (const rawTok of candidates) {
        const tok = rawTok.trim();
        if (!tok) continue;
        const inner = tok.replace(/^\(+|\)+$/g, "").replace(/:[0-9.]+$/, "").trim();
        if (!inner || DOMAIN_NOISE_RE.test(inner)) continue;
        if (!rules.include.test(inner)) continue;
        if (rules.exclude && rules.exclude.test(inner)) {
            if (domain !== "face" || !/(?:tongue|smile|smirk|frown|pout|blush|mouth|lips|looking|gaze|wink|tears|crying|fangs)/i.test(inner)) {
                continue;
            }
        }
        const key = inner.toLowerCase();
        if (!seen.has(key)) {
            seen.add(key);
            matched.push(tok);
        }
    }
    return matched.join(", ");
}

function _collectBusIdentityAndContext(node, state, lane, isDiT) {
    const busChannel = window.SSG_BUS?.channels?.[lane] || {};
    const prompting = busChannel.prompting || {};
    const highway = SSGBusEngine.getHighwaySignal(node, lane);
    const archKey = (state.arch_override && state.arch_override !== "AUTO")
        ? normalizeArchitectureKey(state.arch_override)
        : (highway?.family_key || busChannel.model?.family_key || "sdxl_base");
    const spec = getTaxonomySpec(archKey);
    const rawDialect = String(
        prompting.active_dialect ||
        prompting.resolved_dialect ||
        spec?.prompt_dialect ||
        ""
    ).toLowerCase();
    const archLow = String(archKey || "").toLowerCase();
    const isBooruAnime = !isDiT && (
        rawDialect.includes("booru") ||
        rawDialect.includes("score") ||
        rawDialect.includes("pony") ||
        archLow.includes("illustrious") ||
        archLow.includes("pony") ||
        archLow.includes("noob")
    );

    const tierIdentity = [];
    const globalStack = Array.isArray(busChannel.loras?.stack) ? busChannel.loras.stack : [];
    const regionalStack = Array.isArray(busChannel.loras?.regional_stack) ? busChannel.loras.regional_stack : [];
    const regManifest = (prompting.regional_manifest && typeof prompting.regional_manifest === "object")
        ? prompting.regional_manifest : {};
    const manifestBoxes = Array.isArray(regManifest.boxes)
        ? regManifest.boxes
        : (Array.isArray(prompting.regional_boxes) ? prompting.regional_boxes : []);

    let hasCharLoraIdentity = false;
    const appendLoraIdentity = (loraObj) => {
        if (!loraObj || typeof loraObj !== "object" || loraObj.enabled === false || loraObj.bypass === true) return false;
        const clsLow = String(loraObj.classification || "").trim().toLowerCase();
        const provGender = String(loraObj.provenance?.gender || "").trim().toLowerCase();
        const provCast = String(loraObj.provenance?.cast || "").trim().toLowerCase();
        const anchorStr = String(loraObj.primary_anchor || "").trim();
        const selList = Array.isArray(loraObj.selected_triggers) ? loraObj.selected_triggers : [];
        const allBlob = `${anchorStr} ${selList.join(" ")}`.toLowerCase();
        const isChar = (
            clsLow === "subject/character" || clsLow === "character" || clsLow === "subject" ||
            (clsLow !== "attire/clothing" && clsLow !== "detail/concept" && (
                provGender === "female" || provGender === "male" ||
                provCast.includes("1girl") || provCast.includes("1boy") ||
                allBlob.includes("1girl") || allBlob.includes("1boy")
            ))
        );
        if (!isChar) return false;
        if (provGender === "female" || provCast.includes("1girl")) tierIdentity.push("1girl");
        else if (provGender === "male" || provCast.includes("1boy")) tierIdentity.push("1boy");
        if (anchorStr) tierIdentity.push(anchorStr);
        for (const t of selList) {
            const cleanT = String(t || "").trim();
            if (cleanT) tierIdentity.push(cleanT);
        }
        return true;
    };

    if (manifestBoxes.length > 0) {
        const boxLora = manifestBoxes[0]?.matched_lora || manifestBoxes[0]?.lora || regionalStack[0] || null;
        if (boxLora && appendLoraIdentity(boxLora)) hasCharLoraIdentity = true;
    } else if (regionalStack.length === 0 && globalStack.length > 0) {
        for (const gLora of globalStack) {
            if (appendLoraIdentity(gLora)) hasCharLoraIdentity = true;
        }
    }

    const activeBoxDna = manifestBoxes.find(b => b && b.dna_payload && typeof b.dna_payload === "object")?.dna_payload || null;
    const globalDna = (regManifest.global_dna_payload && typeof regManifest.global_dna_payload === "object")
        ? regManifest.global_dna_payload : null;
    const previewDnaPayload = (manifestBoxes.length > 0 && activeBoxDna) ? activeBoxDna : (globalDna || activeBoxDna);
    if (previewDnaPayload && (!hasCharLoraIdentity || activeBoxDna)) {
        const rawDnaPrompt = extractDnaPromptForPreview(previewDnaPayload, isBooruAnime);
        const sanitizedDna = sanitizeDnaForFaceCrop(rawDnaPrompt, false);
        if (sanitizedDna) tierIdentity.push(sanitizedDna);
    }

    let upstreamFaceSource = "";
    if (manifestBoxes.length > 0) {
        const firstBox = manifestBoxes[0];
        const firstId = firstBox?.id ?? 1;
        const regPrompts = prompting.regional_prompts || {};
        const p0Prompts = prompting.pass0_regional_prompts || {};
        upstreamFaceSource = String(
            firstBox?.prompt || firstBox?.pose_text ||
            regPrompts[firstId] || regPrompts[String(firstId)] ||
            p0Prompts[firstId] || p0Prompts[String(firstId)] ||
            prompting.positive_prompt || ""
        );
    } else {
        upstreamFaceSource = String(prompting.positive_prompt || "");
    }

    return {
        isBooruAnime,
        isSymbiosisActive: Boolean(prompting.symbiosis_active),
        tierIdentity,
        upstreamFaceSource
    };
}



export function compileCatfishinPrompts(node, state, isDiT = false) {
    const negTokens = [];
    const lane = resolveNodeBusLane(node);
    const { isBooruAnime, isSymbiosisActive, tierIdentity, upstreamFaceSource } = _collectBusIdentityAndContext(node, state, lane, isDiT);

    // Tier 1: Quality baseline (unconditional on tag/Booru dialects)
    const tierQuality = isBooruAnime ? ["masterpiece, best quality"] : [];

    // Tier 3: Active expression / micro-expression & Tier 4: Salon cosmetics / optics
    const tierExpression = [];
    const tierSalonOptics = [];
    let hasExplicitExpressionOverride = false;
    const microExpMode = resolveCatfishinMicroExpMode(state, isSymbiosisActive);
    const useManualMicro = (microExpMode === "manual");

    if (!useManualMicro && isSymbiosisActive && state.injected_expression && state.injected_expression.trim()) {
        tierExpression.push(state.injected_expression.trim());
        hasExplicitExpressionOverride = true;
    }

    // 1. Chip Engine Selections (Optics & Manual Micro Exp)
    if (node.chipEngine) {
        for (const [cardId, boxSet] of node.chipEngine.selections.entries()) {
            if (boxSet.size === 0) continue;
            const item = node.chipEngine.cardLookup.get(cardId);
            if (!item?.card) continue;
            const isMicroDeck = (item.deck_id === "catfish_03_micro_exp" || item.deck_id === "catfish_05_micro_exp");
            if (!useManualMicro && isMicroDeck) continue;

            const card = item.card;
            let tokenStr = "";
            if (card.tokens) {
                tokenStr = isDiT ? (card.tokens.natural || card.tokens.prose || "") : (card.tokens.tag || card.tokens.prose || "");
            } else if (card.prompt) {
                tokenStr = card.prompt;
            }

            if (tokenStr && tokenStr.trim()) {
                if (isMicroDeck) {
                    tierExpression.push(tokenStr.trim());
                    hasExplicitExpressionOverride = true;
                } else {
                    const isPigment = item.section?.section_id === "iris_master_pigments";
                    if (isPigment) {
                        const side = state.optics_eye_map?.[cardId] || "BOTH";
                        if (side === "LEFT") {
                            tierSalonOptics.push(isDiT ? `heterochromia with left eye ${tokenStr.trim()}` : `heterochromia, left eye ${tokenStr.trim()}`);
                        } else if (side === "RIGHT") {
                            tierSalonOptics.push(isDiT ? `heterochromia with right eye ${tokenStr.trim()}` : `heterochromia, right eye ${tokenStr.trim()}`);
                        } else {
                            tierSalonOptics.push(tokenStr.trim());
                        }
                    } else {
                        tierSalonOptics.push(tokenStr.trim());
                    }
                }
            }
        }
    }

    if (!hasExplicitExpressionOverride) {
        const slicedFaceExpr = extractDomainPromptTokens(upstreamFaceSource, "face", isBooruAnime);
        if (slicedFaceExpr) tierExpression.push(slicedFaceExpr);
    }

    // 2. Salon Deck Tokens (Eyeliner, Eyeshadow, Blush, Lipstick, Complexion, Accents, Piercings, Visages)
    const salon = state.salon_state;
    if (salon && node._salonDeck) {
        if (salon.complexion) {
            const card = node._salonLookup?.get(salon.complexion);
            if (card?.tokens) {
                tierSalonOptics.push(isDiT ? card.tokens.natural : card.tokens.tag);
            }
        }

        ["eyeliner", "eyeshadow", "blush", "lipstick"].forEach(stKey => {
            const stState = salon[stKey];
            if (!stState) return;

            const sObj = stState.style ? node._salonLookup?.get(stState.style) : null;
            const cObj = stState.color ? node._salonLookup?.get(stState.color) : null;
            const fObj = stState.finish ? node._salonLookup?.get(stState.finish) : null;

            if (!sObj && !cObj && !fObj) return;

            if (isDiT) {
                let phrase = "";
                const colorStr = cObj?.tokens?.natural || "";
                const styleStr = sObj?.tokens?.natural || (stKey === "lipstick" ? "lipstick" : stKey);
                const finishStr = fObj?.tokens?.natural || "";

                if (colorStr && styleStr) {
                    phrase = `${colorStr} ${styleStr}`;
                } else {
                    phrase = styleStr || colorStr;
                }

                if (finishStr) {
                    phrase = `${phrase} ${finishStr}`;
                }

                if (phrase.trim()) tierSalonOptics.push(phrase.trim());
            } else {
                const tagParts = [];
                if (cObj?.tokens?.tag) tagParts.push(cObj.tokens.tag);
                if (sObj?.tokens?.tag) tagParts.push(sObj.tokens.tag);
                if (fObj?.tokens?.tag) tagParts.push(fObj.tokens.tag);
                if (tagParts.length > 0) tierSalonOptics.push(tagParts.join(", "));
            }
        });

        if (Array.isArray(salon.accents)) {
            salon.accents.forEach(aId => {
                const aObj = node._salonLookup?.get(aId);
                if (aObj?.tokens) tierSalonOptics.push(isDiT ? aObj.tokens.natural : aObj.tokens.tag);
            });
        }

        if (Array.isArray(salon.piercings)) {
            salon.piercings.forEach(pId => {
                const pObj = node._salonLookup?.get(pId);
                if (pObj?.tokens) tierSalonOptics.push(isDiT ? pObj.tokens.natural : pObj.tokens.tag);
            });
        }

        if (Array.isArray(salon.visages)) {
            salon.visages.forEach(vId => {
                const vObj = node._salonLookup?.get(vId);
                if (vObj?.tokens) tierSalonOptics.push(isDiT ? vObj.tokens.natural : vObj.tokens.tag);
            });
        }
    }

    // Tier 5: User Append Text (appends rather than erasing baseline/identity)
    const tierUserAppend = [];
    if (state.custom_positive && state.custom_positive.trim()) {
        tierUserAppend.push(state.custom_positive.trim());
    }
    if (state.custom_negative && state.custom_negative.trim()) {
        negTokens.push(state.custom_negative.trim());
    }

    // Tier 6: Active Detailer LoRA Triggers (from paired Bus Lane)
    const tierDetailerTriggers = [];
    const detailerStack = getActiveDetailerLoraStack(node);
    for (const dEntry of detailerStack) {
        if (!dEntry || typeof dEntry !== "object") continue;
        if (dEntry.selected_triggers === undefined || dEntry.selected_triggers === null) {
            if (typeof dEntry.primary_anchor === "string" && dEntry.primary_anchor.trim()) {
                tierDetailerTriggers.push(dEntry.primary_anchor.trim());
            }
        } else if (Array.isArray(dEntry.selected_triggers)) {
            const cleanSel = dEntry.selected_triggers.map(t => String(t || "").trim()).filter(Boolean);
            if (cleanSel.length > 0) {
                tierDetailerTriggers.push(...cleanSel);
            }
        }
    }

    // Tier 7: Baseline facial detail polish (unconditional unless explicitly suppressed)
    const tierBaselinePolish = [];
    if (!state.suppress_baseline_polish) {
        if (isBooruAnime) {
            tierBaselinePolish.push("detailed face, clear expressive eyes, smooth cel shading, soft blush");
        } else {
            tierBaselinePolish.push("detailed face with sharp facial features, clear expressive eyes, and natural skin texture");
        }
    }

    const posTokens = [
        ...tierQuality,
        ...tierIdentity,
        ...tierExpression,
        ...tierSalonOptics,
        ...tierUserAppend,
        ...tierDetailerTriggers,
        ...tierBaselinePolish
    ];

    const dedupTokens = (list) => {
        const seen = new Set();
        const result = [];
        for (const item of list) {
            if (!item) continue;
            const parts = String(item).split(",").map(p => p.trim()).filter(Boolean);
            for (const p of parts) {
                const k = p.toLowerCase();
                if (!seen.has(k)) {
                    seen.add(k);
                    result.push(p);
                }
            }
        }
        return result.join(", ");
    };

    return {
        pos: dedupTokens(posTokens),
        neg: dedupTokens(negTokens)
    };
}

export function resolveActiveArchContext(node, stateOverride = null, laneOverride = null) {
    const state = stateOverride || (node ? getNormalizedState(node) : {});
    const lane = laneOverride !== null && laneOverride !== undefined ? laneOverride : resolveNodeBusLane(node);
    const busChannel = window.SSG_BUS?.channels?.[lane] || {};
    const highway = node ? SSGBusEngine.getHighwaySignal(node, lane) : null;
    const targetSocket = node?.properties?.target_socket || node?.widgets?.find(w => w.name === "target_socket")?.value;

    let archKey = "";
    let modelName = "";

    if (state?.arch_override && state.arch_override !== "AUTO") {
        archKey = normalizeArchitectureKey(state.arch_override);
        modelName = highway?.model_name || busChannel.model?.model_name || "";
    } else if (highway && highway.is_bound && highway.family_key) {
        archKey = highway.family_key;
        modelName = highway.model_name || busChannel.model?.model_name || "";
    } else if (node) {
        const sniffed = sniffUpstreamModel(node, targetSocket, app);
        archKey = sniffed?.family_key || sniffed?.arch || busChannel.model?.family_key || "sdxl_base";
        modelName = sniffed?.model_name || busChannel.model?.model_name || "";
    } else {
        archKey = busChannel.model?.family_key || "sdxl_base";
        modelName = busChannel.model?.model_name || "";
    }

    return { archKey, modelName, lane };
}

export function resolveAutoDetectorTarget(passKey, selectedModel, node, stateOverride = null, installedFiles = null) {
    const { archKey, modelName } = resolveActiveArchContext(node, stateOverride);
    const res = resolveCatfishinDetectorForArch(passKey, selectedModel, archKey, modelName, installedFiles);
    return Object.assign(res, { archKey, modelName });
}

export function broadcastCatfishinTelemetry(node) {
    if (!node) return;
    const lane = resolveNodeBusLane(node);
    const bypassWidget = node.widgets?.find(w => w.name === "bypass");
    const isBypassed = !!bypassWidget?.value;
    const getWVal = (name, fallback) => {
        const w = node.widgets?.find(x => x.name === name);
        return w?.value !== undefined ? w.value : fallback;
    };
    window.SSG_BUS = window.SSG_BUS || { channels: { 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
    window.SSG_BUS.channels[lane] = window.SSG_BUS.channels[lane] || {};
    window.SSG_BUS.channels[lane].detailers = window.SSG_BUS.channels[lane].detailers || {};
    const st = getNormalizedState(node);
    const ext = st.extremity_repair || {};
    const faceDetectorVal = getWVal("yolo_model", CATFISHIN_FACTORY_DEFAULTS.yolo_model);
    const feetDetectorVal = ext.feet?.model || CATFISHIN_FACTORY_DEFAULTS.detailers.feet.model;
    const resolvedFace = resolveAutoDetectorTarget("face", faceDetectorVal, node, st, node._ssgCachedInstalledYolos || null);
    const resolvedFeet = resolveAutoDetectorTarget("feet", feetDetectorVal, node, st, node._ssgCachedInstalledYolos || null);
    window.SSG_BUS.channels[lane].detailers.catfishin = {
        node_id: node.id,
        enabled: !isBypassed,
        face_enabled: Boolean(st.face_enabled !== false),
        detector: faceDetectorVal,
        resolved_detector: resolvedFace.resolvedModel || faceDetectorVal,
        max_faces: getWVal("max_faces", 2),
        face_order: getWVal("face_order", "largest_first"),
        guide_size: getWVal("guide_size", 1024),
        bbox_crop_factor: getWVal("bbox_crop_factor", 2.8),
        bbox_dilation: getWVal("bbox_dilation", 8),
        feather: getWVal("feather", 24),
        steps: getWVal("steps", 6),
        cfg: getWVal("cfg", 3.0),
        denoise: getWVal("denoise", 0.22),
        sampler_name: getWVal("sampler_name", "euler"),
        scheduler: getWVal("scheduler", "simple"),
        compiled_positive: getWVal("compiled_positive", ""),
        compiled_negative: getWVal("compiled_negative", ""),
        eyes: {
            enabled: Boolean(ext.eyes?.enabled ?? true),
            eye_mode: ext.eyes?.eye_mode || "both",
            detector: ext.eyes?.model || "Anzhc Eyes -seg-hd.pt",
            denoise: ext.eyes?.denoise ?? 0.42,
            crop_factor: ext.eyes?.crop_factor ?? 1.9,
            feather: ext.eyes?.feather ?? 5
        },
        hands: {
            enabled: Boolean(ext.hands?.enabled),
            detector: ext.hands?.model || "hand_yolov9c.pt",
            denoise: ext.hands?.denoise ?? 0.35,
            crop_factor: ext.hands?.crop_factor ?? 2.5,
            feather: ext.hands?.feather ?? 20
        },
        feet: {
            enabled: Boolean(ext.feet?.enabled),
            detector: feetDetectorVal,
            resolved_detector: resolvedFeet.resolvedModel || feetDetectorVal,
            denoise: ext.feet?.denoise ?? 0.32,
            crop_factor: ext.feet?.crop_factor ?? 2.5,
            feather: ext.feet?.feather ?? 20
        },
        hair: {
            enabled: Boolean(ext.hair?.enabled),
            detector: ext.hair?.model || "Anzhc HeadHair seg y8m.pt",
            denoise: ext.hair?.denoise ?? 0.28,
            crop_factor: ext.hair?.crop_factor ?? 1.8,
            feather: ext.hair?.feather ?? 16
        },
        clothing: {
            enabled: Boolean(ext.clothing?.enabled),
            detector: ext.clothing?.model || "deepfashion2_yolov8s-seg.pt",
            denoise: ext.clothing?.denoise ?? 0.28,
            crop_factor: ext.clothing?.crop_factor ?? 1.5,
            feather: ext.clothing?.feather ?? 16
        },
        anatomy: {
            enabled: Boolean(ext.anatomy?.enabled),
            detector: ext.anatomy?.model || "Anzhc Breasts Seg v1 1024m.pt",
            denoise: ext.anatomy?.denoise ?? 0.30,
            crop_factor: ext.anatomy?.crop_factor ?? 2.0,
            feather: ext.anatomy?.feather ?? 16
        },
        timestamp: Date.now()
    };
    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
        detail: { lane: lane, source: "catfishin", enabled: !isBypassed }
    }));
    if (typeof node.syncFaceTogglesFromState === "function") {
        node.syncFaceTogglesFromState();
    }
    if (typeof node.updateStatusBanner === "function") {
        node.updateStatusBanner();
    }
}

export function compilePromptsAndCommit(node, state, isDiT = false) {
    const compiled = compileCatfishinPrompts(node, state, isDiT);
    const posWidget = node.widgets?.find(w => w.name === "compiled_positive");
    const negWidget = node.widgets?.find(w => w.name === "compiled_negative");
    const cfgWidget = node.widgets?.find(w => w.name === "salon_config");
    state.bus_lane = resolveNodeBusLane(node);
    const serializedState = JSON.stringify(state);
    if (posWidget) posWidget.value = compiled.pos;
    if (negWidget) negWidget.value = compiled.neg;
    if (cfgWidget) {
        cfgWidget.value = serializedState;
        if (typeof cfgWidget.callback === "function") {
            cfgWidget.callback(serializedState, app.canvas, node);
        }
    }
    node.properties = node.properties || {};
    node.properties.salon_config = serializedState;
    broadcastCatfishinTelemetry(node);
    node.setDirtyCanvas(true, true);
    if (typeof window.SSG_updateHUDState === "function") {
        window.SSG_updateHUDState(app);
    }
    return compiled;
}
