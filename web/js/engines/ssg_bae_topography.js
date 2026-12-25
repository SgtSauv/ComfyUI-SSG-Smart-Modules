// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_bae_topography.js
// Status: 3-Card 14-Parameter Architecture (Dynamic Species -> Lineage Sync)
// ==========================================================================

import { AW_BLUE, AW_EMERALD } from "../ssg_module_ui.js";

export const LINEAGE_MAP = {
    "Human": ["Nordic", "East Asian", "South Asian", "African", "Latin", "Middle Eastern"],
    "Elf": ["High Elf", "Dark Elf (Drow)", "Wood Elf", "Snow Elf"],
    "Orc/Goblinoid": ["Goblin", "Standard Orc", "Uruk/High Orc", "Troll"],
    "Demi-Human": ["Feline", "Canine", "Vulpine", "Lupine", "Lagomorph", "Equine", "Bovine"],
    "Anthro": ["Feline", "Canine", "Vulpine", "Lupine", "Lagomorph", "Equine", "Bovine"],
    "Draconic": ["Classic Dragon", "Lizardman", "Crocodilian", "Serpentine/Naga"],
    "Little Folk": ["Halfling", "Dwarf", "Gnome"],
    "Lycanthrope": ["Classic Wolfman", "Dire Wolf", "Werebear", "Wererat"],
    "Undead": ["Vampire", "Zombie/Ghoul", "Ghost/Wraith", "Lich/Skeletal"],
    "Celestial": ["Archangel", "Seraphim", "Valkyrie"],
    "Fiend": ["Succubus/Incubus", "Tiefling", "Archdevil", "Oni"],
    "Cybernetic / Synth": ["Android", "Cyborg", "Bio-Synth", "Mecha-Frame"]
};

export const PIGMENTS = ["Default", "Albino", "Pale", "Fair", "Peach", "Ivory", "Porcelain", "Tan", "Olive", "Dark Brown", "Obsidian", "Crimson", "Emerald", "Sapphire", "Snow", "Auburn", "Gold", "Silver", "Chrome", "Ash"];
export const HAIR_COLORS = ["Default", "Black", "Blonde", "Brown", "Auburn", "Red", "Orange", "White", "Silver", "Pink", "Blue", "Green", "Purple"];
export const HAIR_STYLES = ["Default", "Long Straight", "Long Wavy", "Short Bob", "Pixie Cut", "Ponytail", "Twin Tails", "Braids", "Messy", "Buzzcut", "Bald"];
export const EYE_COLORS = ["Default", "Blue", "Green", "Brown", "Hazel", "Amber", "Yellow", "Red", "Pink", "Violet", "Cyan", "Black", "Silver", "Glowing Cyan", "Glowing Amber", "Heterochromia"];
export const BODY_SHAPES = ["Default", "Hourglass", "Pear", "Apple", "Inverted Triangle", "Rectangle"];
export const CHEST_TYPES = ["Default", "Natural", "Heavy/Sagging", "Wide-Set", "Enhanced/Fake"];

export const DNA_STATE = {
    // 1. Identity
    species_base: "Human", lineage: "Nordic", biological_sex: "Female", age: 0, anatomical_bias: 0,
    // 2. Head
    hair_color: "Default", hair_style: "Default", eye_color: "Default", face_shape: 0,
    // 3. Body
    body_height: 0, body_size: 0, body_shape: "Default", body_comp: 0, chest_size: 0, chest_type: "Default", butt_size: 0, primary_pigment: "Default", secondary_pigment: "Default"
};

const TOPOGRAPHY = [
    {
        id: "domain_identity", label: "1. Identity", icon: "🧬",
        controls: [
            { id: "species_base", type: "select", label: "Species", options: Object.keys(LINEAGE_MAP) },
            { id: "lineage", type: "select", label: "Lineage", options: LINEAGE_MAP["Human"] },
            { id: "biological_sex", type: "select", label: "Sex", options: ["Female", "Male", "Androgynous"] },
            { id: "age", type: "slider", label: "Age (Child -> Elderly)" },
            { id: "anatomical_bias", type: "slider", label: "Bias (Fem -> Masc)" }
        ]
    },
    {
        id: "domain_head", label: "2. Head", icon: "💀",
        controls: [
            { id: "hair_color", type: "select", label: "Hair Color", options: HAIR_COLORS },
            { id: "hair_style", type: "select", label: "Hair Style", options: HAIR_STYLES },
            { id: "eye_color", type: "select", label: "Eye Color", options: EYE_COLORS },
            { id: "face_shape", type: "slider", label: "Face (Soft -> Chiseled)" }
        ]
    },
    {
        id: "domain_body", label: "3. Body", icon: "🧍",
        controls: [
            { id: "body_height", type: "slider", label: "Height (Petite -> Giant)" },
            { id: "body_size", type: "slider", label: "Size (Slender -> Bulky)" },
            { id: "body_shape", type: "select", label: "Body Shape", options: BODY_SHAPES },
            { id: "body_comp", type: "slider", label: "Comp (Soft/Fat -> Muscle)" },
            { id: "chest_size", type: "slider", label: "Chest Size (Flat -> Huge)" },
            { id: "chest_type", type: "select", label: "Chest Type", options: CHEST_TYPES },
            { id: "butt_size", type: "slider", label: "Butt Size (Flat -> Huge)" },
            { id: "primary_pigment", type: "select", label: "Primary Color", options: PIGMENTS },
            { id: "secondary_pigment", type: "select", label: "Secondary Color", options: PIGMENTS }
        ]
    }
];

function populateLineageSelect(selectEl, speciesKey, preferredLineage = null) {
    if (!selectEl) return;
    const options = LINEAGE_MAP[speciesKey] || LINEAGE_MAP["Human"];
    selectEl.innerHTML = "";
    options.forEach(opt => {
        const option = document.createElement("option");
        option.value = opt;
        option.textContent = opt;
        selectEl.appendChild(option);
    });
    const resolved = (preferredLineage && options.includes(preferredLineage))
        ? preferredLineage
        : (options[0] || "");
    DNA_STATE.lineage = resolved;
    selectEl.value = resolved;
}

export function buildControlTopography(container, onUpdateCallback = null) {
    container.innerHTML = "";
    let lineageSelectEl = null;

    if (!LINEAGE_MAP[DNA_STATE.species_base]) {
        DNA_STATE.species_base = "Human";
    }

    TOPOGRAPHY.forEach((domain) => {
        const header = document.createElement("div");
        header.style.cssText = `display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; background: #101419; border: 1px solid #1E293B; border-radius: 4px; cursor: pointer; user-select: none; margin-bottom: 6px; transition: background 0.15s;`;

        const titleWrap = document.createElement("div");
        titleWrap.style.cssText = `font-family: monospace; font-size: 11px; font-weight: bold; color: ${AW_BLUE};`;
        titleWrap.textContent = `${domain.icon} ${domain.label}`;

        const arrow = document.createElement("span");
        arrow.textContent = "▲";
        arrow.style.cssText = "font-size: 9px; color: #64748B;";

        header.appendChild(titleWrap);
        header.appendChild(arrow);

        const body = document.createElement("div");
        body.style.cssText = `display: flex; flex-direction: column; gap: 8px; padding: 10px; background: #090C10; border: 1px solid #1E293B; border-top: none; border-radius: 0 0 4px 4px; margin-top: -6px; margin-bottom: 6px;`;

        domain.controls.forEach(ctrl => {
            const ctrlRow = document.createElement("div");
            ctrlRow.style.cssText = "display: flex; align-items: center; justify-content: space-between; gap: 8px; border-bottom: 1px dotted #1E293B; padding-bottom: 6px;";

            const label = document.createElement("span");
            label.style.cssText = "font-family: monospace; font-size: 9px; color: #94A3B8; flex: 1;";
            label.textContent = ctrl.label;
            ctrlRow.appendChild(label);

            if (ctrl.type === "slider") {
                const sliderWrap = document.createElement("div");
                sliderWrap.style.cssText = "display: flex; align-items: center; gap: 8px; width: 165px; flex-shrink: 0;";

                const slider = document.createElement("input");
                slider.type = "range";
                slider.min = "-3";
                slider.max = "3";
                slider.step = "1";
                slider.value = DNA_STATE[ctrl.id] !== undefined ? DNA_STATE[ctrl.id] : 0;
                slider.style.cssText = `accent-color: ${AW_BLUE}; flex: 1; height: 4px; min-width: 0;`;

                const formatVal = (v) => (v > 0 ? `+${v}` : `${v}`);
                const valReadout = document.createElement("span");
                valReadout.style.cssText = `font-family: monospace; font-size: 9px; color: ${slider.value == 0 ? "#64748B" : AW_BLUE}; width: 18px; text-align: right; flex-shrink: 0;`;
                valReadout.textContent = formatVal(slider.value);

                slider.oninput = (e) => {
                    const val = parseInt(e.target.value, 10);
                    DNA_STATE[ctrl.id] = val;
                    valReadout.textContent = formatVal(val);
                    valReadout.style.color = val === 0 ? "#64748B" : AW_BLUE;
                    if (typeof onUpdateCallback === "function") onUpdateCallback();
                };

                sliderWrap.appendChild(slider);
                sliderWrap.appendChild(valReadout);
                ctrlRow.appendChild(sliderWrap);

            } else if (ctrl.type === "select") {
                const select = document.createElement("select");
                select.style.cssText = `background: #0D1117; color: ${AW_BLUE}; border: 1px solid #1E293B; border-radius: 3px; font-family: monospace; font-size: 9px; padding: 2px 4px; width: 155px; outline: none; flex-shrink: 0;`;

                if (ctrl.id === "lineage") {
                    lineageSelectEl = select;
                    populateLineageSelect(select, DNA_STATE.species_base, DNA_STATE.lineage);
                } else {
                    ctrl.options.forEach(opt => {
                        const option = document.createElement("option");
                        option.value = opt;
                        option.textContent = opt;
                        if (DNA_STATE[ctrl.id] === opt) option.selected = true;
                        select.appendChild(option);
                    });
                    select.value = DNA_STATE[ctrl.id] || ctrl.options[0] || "";
                }

                const handleSelectChange = (e) => {
                    const newVal = e.target.value;
                    DNA_STATE[ctrl.id] = newVal;

                    if (ctrl.id === "species_base") {
                        const targetLineage = lineageSelectEl || container.querySelector("select[data-ctrl-id='lineage']");
                        populateLineageSelect(targetLineage, newVal, null);
                    }
                    if (typeof onUpdateCallback === "function") onUpdateCallback();
                };

                select.dataset.ctrlId = ctrl.id;
                select.addEventListener("change", handleSelectChange);
                ctrlRow.appendChild(select);
            }
            body.appendChild(ctrlRow);
        });

        header.addEventListener("click", () => {
            const isOpen = body.style.display === "flex";
            body.style.display = isOpen ? "none" : "flex";
            arrow.textContent = isOpen ? "▼" : "▲";
            header.style.background = isOpen ? "#101419" : "#161B22";
        });

        container.appendChild(header);
        container.appendChild(body);
    });
}
