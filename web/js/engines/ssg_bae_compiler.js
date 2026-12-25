// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_bae_compiler.js
// Status: Unified Species/Lineage Resolution, Coherent Chest Synthesis, Grammatical Natural Prose Compiler, & Zero-Redundancy Deduplication
// ==========================================================================

const SLIDER_MAP = {
    // 1. Identity
    age: [
        { pos_p: "young child", nat: "a young child", pos_b: "child" },
        { pos_p: "young teen", nat: "a young teenager", pos_b: "teenager" },
        { pos_p: "young adult", nat: "a young adult", pos_b: "young_adult" },
        null,
        { pos_p: "mature adult", nat: "a mature adult", pos_b: "mature" },
        { pos_p: "older adult", nat: "an older adult", pos_b: "old" },
        { pos_p: "elderly", nat: "an elderly person", pos_b: "elderly" }
    ],
    anatomical_bias: [
        { pos_p: "hyper-feminine features", nat: "hyper-feminine features", pos_b: "hyper_feminine" },
        { pos_p: "strongly feminine features", nat: "strongly feminine features", pos_b: "feminine" },
        { pos_p: "soft feminine features", nat: "soft feminine features", pos_b: "girly" },
        null,
        { pos_p: "androgynous masculine features", nat: "subtle masculine features", pos_b: "boyish" },
        { pos_p: "strongly masculine features", nat: "strongly masculine features", pos_b: "masculine" },
        { pos_p: "hyper-masculine features", nat: "hyper-masculine features", pos_b: "hyper_masculine" }
    ],

    // 2. Head
    face_shape: [
        { pos_p: "chubby round face", nat: "a chubby round face", pos_b: "round_face, chubby_face" },
        { pos_p: "soft round face", nat: "a soft round face", pos_b: "round_face" },
        { pos_p: "soft facial features", nat: "soft facial features", pos_b: "soft_face" },
        null,
        { pos_p: "defined jawline", nat: "a defined jawline", pos_b: "defined_jawline" },
        { pos_p: "sharp jawline", nat: "a sharp jawline", pos_b: "sharp_jawline" },
        { pos_p: "chiseled angular face", nat: "a chiseled angular face", pos_b: "angular_face, sharp_jawline" }
    ],

    // 3. Body Build
    body_height: [
        { pos_p: "miniature stature", nat: "miniature", pos_b: "extremely_short" },
        { pos_p: "petite stature", nat: "petite", pos_b: "short" },
        { pos_p: "short stature", nat: "short", pos_b: "short" },
        null,
        { pos_p: "tall stature", nat: "tall", pos_b: "tall" },
        { pos_p: "very tall stature", nat: "very tall", pos_b: "very_tall" },
        { pos_p: "towering giant stature", nat: "towering", pos_b: "giant, towering" }
    ],
    body_size: [
        { pos_p: "emaciated frame", nat: "emaciated", pos_b: "emaciated" },
        { pos_p: "slender frame", nat: "slender", pos_b: "slender" },
        { pos_p: "slight petite frame", nat: "slight", pos_b: "petite_frame" },
        null,
        { pos_p: "broad frame", nat: "broad-shouldered", pos_b: "broad_shoulders" },
        { pos_p: "bulky frame", nat: "bulky", pos_b: "bulky" },
        { pos_p: "hulking massive frame", nat: "hulking", pos_b: "massive_frame, hulking" }
    ],
    body_comp: [
        { pos_p: "obese build", nat: "heavy obese build", pos_b: "obese" },
        { pos_p: "chubby build", nat: "chubby build", pos_b: "chubby" },
        { pos_p: "soft curvy build", nat: "soft build", pos_b: "soft_body" },
        null,
        { pos_p: "toned athletic build", nat: "toned athletic build", pos_b: "toned, fit" },
        { pos_p: "muscular build", nat: "muscular build", pos_b: "muscular" },
        { pos_p: "shredded muscular build", nat: "shredded muscular build", pos_b: "shredded, highly_muscular" }
    ],
    butt_size: [
        { pos_p: "flat buttocks", nat: "a flat rear", pos_b: "flat_ass" },
        { pos_p: "small buttocks", nat: "a small rear", pos_b: "small_ass" },
        { pos_p: "modest buttocks", nat: "modest hips and rear", pos_b: "small_ass" },
        null,
        { pos_p: "large buttocks", nat: "a full curvy rear", pos_b: "large_ass" },
        { pos_p: "huge buttocks", nat: "a very large curvy rear", pos_b: "huge_ass" },
        { pos_p: "hyper buttocks", nat: "an exaggerated hyper-curvy rear", pos_b: "hyper_ass" }
    ]
};

const BODY_SHAPE_MAP = {
    "Default": null,
    "Hourglass": { pos_p: "hourglass figure", nat: "an hourglass figure", pos_b: "hourglass_figure" },
    "Pear": { pos_p: "pear-shaped figure", nat: "a pear-shaped figure with wide hips", pos_b: "pear_shape, wide_hips" },
    "Apple": { pos_p: "apple-shaped figure", nat: "an apple-shaped figure", pos_b: "apple_shape, thick_waist" },
    "Inverted Triangle": { pos_p: "inverted triangle build", nat: "an athletic V-taper build", pos_b: "inverted_triangle, broad_shoulders" },
    "Rectangle": { pos_p: "straight slender figure", nat: "a straight-waisted figure", pos_b: "straight_waist" }
};

function resolveSpeciesAndLineage(speciesBase, lineage, sex) {
    const sp = (speciesBase || "Human").trim();
    const lin = (lineage || "").trim();
    const linLower = lin.toLowerCase();
    const isFemale = sex === "Female";
    const isMale = sex === "Male";

    if (sp === "Human") {
        if (!lin || linLower === "nordic") {
            return { prose: "", natAdj: "", booru: "", isNonHuman: false };
        }
        return {
            prose: linLower,
            natAdj: lin,
            booru: linLower.replace(/\s+/g, "_"),
            isNonHuman: false
        };
    }

    if (sp === "Elf") {
        const label = linLower || "elf";
        const booruExtra = linLower.includes("dark") || linLower.includes("drow") ? "dark_elf, pointy_ears" : "elf, pointy_ears";
        return { prose: label.replace(/\s*\(drow\)/i, ""), natAdj: lin || "elven", booru: booruExtra, isNonHuman: true };
    }

    if (sp === "Orc/Goblinoid") {
        if (linLower.includes("goblin")) return { prose: "goblin", natAdj: "goblin", booru: "goblin, pointy_ears", isNonHuman: true };
        if (linLower.includes("troll")) return { prose: "troll", natAdj: "troll", booru: "troll, tusks", isNonHuman: true };
        if (linLower.includes("uruk") || linLower.includes("high")) return { prose: "high orc", natAdj: "high orc", booru: "orc, tusks", isNonHuman: true };
        return { prose: "orc", natAdj: "orc", booru: "orc, tusks", isNonHuman: true };
    }

    if (sp === "Demi-Human") {
        const map = {
            "feline": { prose: "feline demi-human", nat: "cat-eared demi-human", booru: isFemale ? "catgirl, cat_ears, cat_tail" : (isMale ? "catboy, cat_ears, cat_tail" : "kemonomimi, cat_ears, cat_tail") },
            "canine": { prose: "canine demi-human", nat: "dog-eared demi-human", booru: isFemale ? "doggirl, dog_ears, dog_tail" : "kemonomimi, dog_ears, dog_tail" },
            "vulpine": { prose: "vulpine demi-human", nat: "fox-eared demi-human", booru: isFemale ? "foxgirl, fox_ears, fox_tail" : "kemonomimi, fox_ears, fox_tail" },
            "lupine": { prose: "lupine demi-human", nat: "wolf-eared demi-human", booru: isFemale ? "wolfgirl, wolf_ears, wolf_tail" : "kemonomimi, wolf_ears, wolf_tail" },
            "lagomorph": { prose: "rabbit demi-human", nat: "rabbit-eared demi-human", booru: isFemale ? "bunny_girl, rabbit_ears, rabbit_tail" : "kemonomimi, rabbit_ears, rabbit_tail" },
            "equine": { prose: "equine demi-human", nat: "horse-eared demi-human", booru: "kemonomimi, horse_ears, horse_tail" },
            "bovine": { prose: "bovine demi-human", nat: "cow-eared demi-human", booru: isFemale ? "cowgirl, cow_ears, horns, cow_tail" : "kemonomimi, cow_ears, horns" }
        };
        const hit = map[linLower] || { prose: "demi-human", nat: "demi-human", booru: "kemonomimi, animal_ears" };
        return { prose: hit.prose, natAdj: hit.nat, booru: hit.booru, isNonHuman: true };
    }

    if (sp === "Anthro") {
        const animal = linLower || "feline";
        return {
            prose: `anthropomorphic ${animal}`,
            natAdj: `anthropomorphic ${animal}`,
            booru: `furry, anthro, ${animal}`,
            isNonHuman: true
        };
    }

    if (sp === "Draconic") {
        if (linLower.includes("lizard")) return { prose: "lizardfolk humanoid", natAdj: "reptilian lizardfolk", booru: "lizardfolk, reptilian, scales", isNonHuman: true };
        if (linLower.includes("croc")) return { prose: "crocodilian humanoid", natAdj: "crocodilian", booru: "reptilian, scales, tail", isNonHuman: true };
        if (linLower.includes("serpent") || linLower.includes("naga")) return { prose: "serpentine naga", natAdj: "serpentine naga", booru: "naga, lamia, snake_tail, scales", isNonHuman: true };
        const dracBooru = isFemale ? "dragon_girl, horns, dragon_tail, scales" : (isMale ? "dragon_boy, horns, dragon_tail, scales" : "dragonkin, horns, dragon_tail, scales");
        return { prose: "dragonkin humanoid", natAdj: "dragonkin", booru: dracBooru, isNonHuman: true };
    }

    if (sp === "Little Folk") {
        const label = linLower || "halfling";
        return { prose: label, natAdj: label, booru: label, isNonHuman: true };
    }

    if (sp === "Lycanthrope") {
        if (linLower.includes("bear")) return { prose: "werebear", natAdj: "werebear", booru: "werebear, monster", isNonHuman: true };
        if (linLower.includes("rat")) return { prose: "wererat", natAdj: "wererat", booru: "wererat, monster", isNonHuman: true };
        if (linLower.includes("dire")) return { prose: "dire werewolf", natAdj: "dire werewolf", booru: "werewolf, monster", isNonHuman: true };
        return { prose: "werewolf", natAdj: "werewolf", booru: "werewolf, monster", isNonHuman: true };
    }

    if (sp === "Undead") {
        if (linLower.includes("vampire")) return { prose: "vampire", natAdj: "vampiric", booru: "vampire, fangs, pale_skin", isNonHuman: true };
        if (linLower.includes("ghost") || linLower.includes("wraith")) return { prose: "spectral wraith", natAdj: "spectral wraith", booru: "ghost, translucent, undead", isNonHuman: true };
        if (linLower.includes("lich") || linLower.includes("skeletal")) return { prose: "skeletal lich", natAdj: "skeletal lich", booru: "lich, skeleton, undead", isNonHuman: true };
        return { prose: "undead zombie", natAdj: "undead", booru: "zombie, undead", isNonHuman: true };
    }

    if (sp === "Celestial") {
        if (linLower.includes("seraph")) return { prose: "seraphim angel", natAdj: "seraphic", booru: "angel, wings, halo", isNonHuman: true };
        if (linLower.includes("valkyrie")) return { prose: "valkyrie", natAdj: "valkyrie", booru: "valkyrie, winged_helmet", isNonHuman: true };
        return { prose: "archangel", natAdj: "angelic", booru: "angel, wings, halo", isNonHuman: true };
    }

    if (sp === "Fiend") {
        if (linLower.includes("succubus")) {
            const noun = isMale ? "incubus" : (isFemale ? "succubus" : "fiend");
            return { prose: noun, natAdj: noun, booru: `${noun}, horns, demon_tail, demon_wings`, isNonHuman: true };
        }
        if (linLower.includes("tiefling")) return { prose: "tiefling", natAdj: "tiefling", booru: "tiefling, demon_horns, demon_tail", isNonHuman: true };
        if (linLower.includes("oni")) return { prose: "oni", natAdj: "oni", booru: "oni, horns", isNonHuman: true };
        return { prose: "archdevil", natAdj: "demonic", booru: "demon, horns, demon_wings", isNonHuman: true };
    }

    if (sp === "Cybernetic / Synth") {
        if (linLower.includes("cyborg")) return { prose: "cyborg", natAdj: "cybernetically augmented cyborg", booru: "cyborg, cybernetic, mechanical_limbs", isNonHuman: true };
        if (linLower.includes("bio-synth") || linLower.includes("biosynth")) return { prose: "bio-synthetic", natAdj: "bio-synthetic", booru: "android, artificial_human", isNonHuman: true };
        if (linLower.includes("mecha")) return { prose: "mecha-frame android", natAdj: "armored mecha-frame", booru: isFemale ? "mecha_musume, robot, mechanical_parts" : "robot, mecha, mechanical_parts", isNonHuman: true };
        return { prose: "android", natAdj: "synthetic android", booru: "android, mechanical_parts", isNonHuman: true };
    }

    return { prose: sp.toLowerCase(), natAdj: sp.toLowerCase(), booru: sp.toLowerCase().replace(/\s+/g, "_"), isNonHuman: true };
}

function resolveChestPhrase(dnaState) {
    const sizeVal = parseInt(dnaState.chest_size ?? 0, 10) || 0;
    const typeVal = dnaState.chest_type || "Default";
    const sex = dnaState.biological_sex || "Female";
    const biasVal = parseInt(dnaState.anatomical_bias ?? 0, 10) || 0;

    if (sizeVal === 0 && typeVal === "Default") return null;

    // Male chest handling (unless anatomical_bias leans feminine < 0)
    const isFeminineChest = sex !== "Male" || biasVal < 0;
    if (!isFeminineChest) {
        if (sizeVal <= -2) return { prose: "flat lean chest", nat: "a flat, lean chest", booru: "flat_chest" };
        if (sizeVal >= 2) return { prose: "broad muscular pectorals", nat: "a broad, heavily built chest", booru: "pectorals, large_pectorals" };
        if (sizeVal === 1) return { prose: "defined chest", nat: "a defined chest", booru: "pectorals" };
        return null;
    }

    const sizeAdjMap = {
        "-3": { adj: "flat", booru: "flat_chest" },
        "-2": { adj: "small", booru: "small_breasts" },
        "-1": { adj: "modest", booru: "small_breasts" },
        "0": { adj: "", booru: "" },
        "1": { adj: "large", booru: "large_breasts" },
        "2": { adj: "huge", booru: "huge_breasts" },
        "3": { adj: "hyper", booru: "hyper_breasts" }
    };
    const sInfo = sizeAdjMap[String(sizeVal)] || { adj: "", booru: "" };

    if (sizeVal === -3 && (typeVal === "Default" || typeVal === "Natural")) {
        return { prose: "flat chest", nat: "a flat chest", booru: "flat_chest" };
    }

    if (typeVal === "Enhanced/Fake") {
        const sizePrefix = sInfo.adj ? `${sInfo.adj} ` : "";
        return {
            prose: `${sizePrefix}fake augmented breasts`.trim(),
            nat: `${sizePrefix}augmented breasts with a firm, rounded artificial shape`.trim(),
            booru: [sInfo.booru, "fake_breasts, augmented_breasts"].filter(Boolean).join(", ")
        };
    }

    if (typeVal === "Heavy/Sagging") {
        const sizePrefix = sInfo.adj ? `${sInfo.adj} ` : "";
        return {
            prose: `${sizePrefix}heavy pendulous breasts`.trim(),
            nat: `${sizePrefix}heavy, natural pendulous breasts`.trim(),
            booru: [sInfo.booru, "heavy_breasts, sagging_breasts"].filter(Boolean).join(", ")
        };
    }

    if (typeVal === "Wide-Set") {
        const sizePrefix = sInfo.adj ? `${sInfo.adj} ` : "";
        return {
            prose: `${sizePrefix}wide-set breasts`.trim(),
            nat: `${sizePrefix}wide-set breasts`.trim(),
            booru: [sInfo.booru, "wide_set_breasts"].filter(Boolean).join(", ")
        };
    }

    if (typeVal === "Natural") {
        const sizePrefix = sInfo.adj ? `${sInfo.adj} ` : "";
        return {
            prose: `${sizePrefix}natural breasts`.trim(),
            nat: `${sizePrefix}natural breasts`.trim(),
            booru: [sInfo.booru, "natural_breasts"].filter(Boolean).join(", ")
        };
    }

    // Default chest_type with non-zero size
    return {
        prose: `${sInfo.adj} breasts`.trim(),
        nat: `${sInfo.adj} breasts`.trim(),
        booru: sInfo.booru
    };
}

function dedupeCommaString(str) {
    if (!str) return "";
    const seen = new Set();
    const out = [];
    for (const raw of str.split(",")) {
        const clean = raw.replace(/\s+/g, " ").trim();
        if (!clean) continue;
        const key = clean.toLowerCase();
        if (!seen.has(key)) {
            seen.add(key);
            out.push(clean);
        }
    }
    return out.join(", ");
}

function joinListNatural(items) {
    const clean = items.map(x => String(x || "").replace(/\s+/g, " ").trim()).filter(Boolean);
    if (clean.length === 0) return "";
    if (clean.length === 1) return clean[0];
    if (clean.length === 2) return `${clean[0]} and ${clean[1]}`;
    return `${clean.slice(0, -1).join(", ")}, and ${clean[clean.length - 1]}`;
}

export function compileDNA(dnaState) {
    const posProse = [];
    const posBooru = [];

    const pushTokens = (pP, pB) => {
        if (pP) posProse.push(pP);
        if (pB) posBooru.push(pB);
    };

    const sex = dnaState.biological_sex || "Female";
    const pronounSubj = sex === "Male" ? "He" : (sex === "Androgynous" ? "They" : "She");
    const pronounVerb = sex === "Male" ? "has" : (sex === "Androgynous" ? "have" : "has");
    const sexNoun = sex === "Male" ? "man" : (sex === "Androgynous" ? "person" : "woman");

    // 1. Biological Sex Baseline (positive descriptors only — no aggressive counter-negatives)
    if (sex === "Female") {
        pushTokens("woman", "1girl");
    } else if (sex === "Male") {
        pushTokens("man", "1boy");
    } else {
        pushTokens("androgynous person", "androgynous");
    }

    // 2. Unified Species & Lineage (Zero Duplication)
    const speciesInfo = resolveSpeciesAndLineage(dnaState.species_base, dnaState.lineage, sex);
    if (speciesInfo.prose || speciesInfo.booru) {
        pushTokens(speciesInfo.prose, speciesInfo.booru);
    }

    // 3. Hair (Bald suppresses hair color cleanly)
    const rawHairStyle = dnaState.hair_style || "Default";
    const rawHairColor = dnaState.hair_color || "Default";
    let naturalHairPhrase = "";

    if (rawHairStyle === "Bald") {
        pushTokens("bald", "bald");
        naturalHairPhrase = "a bald head";
    } else if (rawHairStyle !== "Default" || rawHairColor !== "Default") {
        const hStyle = rawHairStyle !== "Default" ? rawHairStyle.toLowerCase() : "";
        const hColor = rawHairColor !== "Default" ? rawHairColor.toLowerCase() : "";
        const combinedHair = [hStyle, hColor, "hair"].filter(Boolean).join(" ");
        const booruHair = [
            hStyle ? `${hStyle.replace(/\s+/g, "_")}_hair` : "",
            hColor ? `${hColor.replace(/\s+/g, "_")}_hair` : ""
        ].filter(Boolean).join(", ");
        pushTokens(combinedHair, booruHair);
        naturalHairPhrase = combinedHair;
    }

    // 4. Eyes
    let naturalEyePhrase = "";
    if (dnaState.eye_color && dnaState.eye_color !== "Default") {
        const eColor = dnaState.eye_color.toLowerCase();
        if (eColor === "heterochromia") {
            pushTokens("heterochromia eyes", "heterochromia", "", "");
            naturalEyePhrase = "heterochromatic eyes";
        } else if (eColor === "glowing cyan") {
            pushTokens("glowing cyan eyes", "glowing_eyes, aqua_eyes", "", "");
            naturalEyePhrase = "glowing cyan eyes";
        } else if (eColor === "glowing amber") {
            pushTokens("glowing amber eyes", "glowing_eyes, amber_eyes", "", "");
            naturalEyePhrase = "glowing amber eyes";
        } else {
            pushTokens(`${eColor} eyes`, `${eColor.replace(/\s+/g, "_")}_eyes`, "", "");
            naturalEyePhrase = `${eColor} eyes`;
        }
    }

    // 5. Skin Pigment & Markings
    let naturalSkinPhrase = "";
    if (dnaState.primary_pigment && dnaState.primary_pigment !== "Default") {
        const pPig = dnaState.primary_pigment.toLowerCase();
        pushTokens(`${pPig} skin`, `${pPig.replace(/\s+/g, "_")}_skin`, "", "");
        naturalSkinPhrase = `${pPig} skin`;
    }
    let naturalMarkingsPhrase = "";
    if (dnaState.secondary_pigment && dnaState.secondary_pigment !== "Default") {
        const sPig = dnaState.secondary_pigment.toLowerCase();
        pushTokens(`${sPig} markings`, `${sPig.replace(/\s+/g, "_")}_markings`, "", "");
        naturalMarkingsPhrase = `${sPig} body markings`;
    }

    // 6. Body Shape & Unified Chest Descriptor
    const shapeEntry = BODY_SHAPE_MAP[dnaState.body_shape];
    if (shapeEntry) {
        pushTokens(shapeEntry.pos_p, shapeEntry.pos_b);
    }

    const chestEntry = resolveChestPhrase(dnaState);
    if (chestEntry) {
        pushTokens(chestEntry.prose, chestEntry.booru);
    }

    // 7. Sliders (-3 to +3)
    const sliderReadings = {};
    const bodyHeightVal = parseInt(dnaState.body_height ?? 0, 10) || 0;
    const isTallStature = bodyHeightVal >= 1;
    for (const [key, mapArray] of Object.entries(SLIDER_MAP)) {
        if (dnaState[key] !== undefined && dnaState[key] !== null) {
            const val = parseInt(dnaState[key], 10);
            if (isNaN(val) || val === 0) continue;
            let bandData = mapArray[val + 3];
            if (bandData) {
                if (key === "body_size" && val === -1 && isTallStature) {
                    // Prevent contradictory stature tokens (e.g. "tall petite frame") when tall height pairs with slight frame
                    bandData = {
                        pos_p: "slight frame",
                        nat: "slight",
                        pos_b: "slim_frame"
                    };
                }
                sliderReadings[key] = bandData;
                pushTokens(bandData.pos_p, bandData.pos_b);
            }
        }
    }

    // 8. Assemble True Grammatical Natural Prose (2-3 crisp sentences, <= 75 tokens)
    const identityAdjs = [];
    if (sliderReadings.body_height) identityAdjs.push(sliderReadings.body_height.nat);
    if (sliderReadings.body_size) identityAdjs.push(sliderReadings.body_size.nat);
    if (speciesInfo.natAdj) identityAdjs.push(speciesInfo.natAdj);

    const subjectNoun = sliderReadings.age ? sliderReadings.age.nat : `a ${sexNoun}`;
    let sentence1 = subjectNoun;
    if (identityAdjs.length > 0) {
        const adjStr = identityAdjs.join(", ");
        const article = /^[aeiou]/i.test(adjStr) ? "an" : "a";
        const baseNoun = sliderReadings.age ? sliderReadings.age.nat.replace(/^(a|an)\s+/i, "") : sexNoun;
        sentence1 = `${article} ${adjStr} ${baseNoun}`;
    }

    const headWithClauses = [];
    if (sliderReadings.face_shape) headWithClauses.push(sliderReadings.face_shape.nat);
    if (sliderReadings.anatomical_bias) headWithClauses.push(sliderReadings.anatomical_bias.nat);
    if (naturalSkinPhrase) headWithClauses.push(naturalSkinPhrase);
    if (headWithClauses.length > 0) {
        sentence1 += ` with ${joinListNatural(headWithClauses)}`;
    }
    sentence1 = sentence1.charAt(0).toUpperCase() + sentence1.slice(1) + ".";

    const sentences = [sentence1];

    const featureClauses = [];
    if (naturalHairPhrase) featureClauses.push(naturalHairPhrase);
    if (naturalEyePhrase) featureClauses.push(naturalEyePhrase);
    if (naturalMarkingsPhrase) featureClauses.push(naturalMarkingsPhrase);
    if (featureClauses.length > 0) {
        sentences.push(`${pronounSubj} ${pronounVerb} ${joinListNatural(featureClauses)}.`);
    }

    const bodyClauses = [];
    if (shapeEntry) bodyClauses.push(shapeEntry.nat);
    if (sliderReadings.body_comp) bodyClauses.push(`a ${sliderReadings.body_comp.nat}`);
    if (chestEntry) bodyClauses.push(chestEntry.nat);
    if (sliderReadings.butt_size) bodyClauses.push(sliderReadings.butt_size.nat);
    if (bodyClauses.length > 0) {
        sentences.push(`${pronounSubj} ${pronounVerb} ${joinListNatural(bodyClauses)}.`);
    }

    const finalPosProse = dedupeCommaString(posProse.join(", "));
    const finalPosBooru = dedupeCommaString(posBooru.join(", "));
    const finalNatural = sentences.join(" ").replace(/\s+/g, " ").trim();

    return {
        positive: {
            prose: finalPosProse,
            natural: finalNatural,
            booru: finalPosBooru,
            pony: finalPosBooru
        },
        negative: {
            prose: "",
            natural: "",
            booru: "",
            pony: ""
        }
    };
}
