// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_build_a_bae.js
// Status: Pure JS DOM Overlay, Clean 2-Column Grid, Coherent Randomizer, & Full DiT Dialect Auto-Routing
// ==========================================================================

import { AW_BLUE, AW_EMERALD, createModalShell, openElevatedPromptDialog, SSGTokenHealthMeter } from "../ssg_module_ui.js";
import { app } from "../../../../scripts/app.js";
import { buildControlTopography, DNA_STATE, LINEAGE_MAP, PIGMENTS, HAIR_COLORS, HAIR_STYLES, EYE_COLORS, BODY_SHAPES, CHEST_TYPES } from "./ssg_bae_topography.js";
import { compileDNA } from "./ssg_bae_compiler.js";

export function openBuildABaeModal(hostNode) {
    let updateDialectsFn = null;

    const shell = createModalShell(
        "SSG BUILD-A-BAE (DNA LAB)",
        hostNode?.properties?.bus_lane || 1,
        hostNode?.upstreamFamily || "PARAMETRIC ENTITY BUILDER",
        () => {
            import("./ssg_lip_service_studio.js").then(module => {
                if (hostNode && typeof module.openStudioModal === "function") {
                    module.openStudioModal(hostNode);
                }
            }).catch(() => {
                if (hostNode && typeof hostNode.onDblClick === "function") {
                    hostNode.onDblClick(new MouseEvent("dblclick"));
                }
            });
        },
        hostNode,
        { manualId: "build_a_bae", manualTitle: "Build-a-Bae" }
    );

    if (shell.sidebar && shell.sidebar.parentNode) {
        shell.sidebar.parentNode.removeChild(shell.sidebar);
    }

    // ── CENTER TITLE BAR: DNA VAULT CONTROLS ──
    const centerVault = document.createElement("div");
    centerVault.className = "ssg-header-dna-vault";
    centerVault.style.cssText = "display: flex; align-items: center; gap: 6px; user-select: none;";

    const charSelect = document.createElement("select");
    charSelect.style.cssText = `background: #090C10; color: ${AW_BLUE}; border: 1px solid #1E293B; border-radius: 3px; font-family: monospace; font-size: 10px; padding: 2px 6px; outline: none; height: 22px; max-width: 140px; cursor: pointer;`;

    async function refreshCharDropdown() {
        charSelect.innerHTML = "<option value=''>-- Saved BAEs --</option>";
        try {
            const res = await fetch("/ssg/dna_chars");
            if (res.ok) {
                const json = await res.json();
                (json.files || []).forEach(f => {
                    const cleanName = f.replace(/\.json$/i, "");
                    const opt = document.createElement("option");
                    opt.value = cleanName;
                    opt.textContent = cleanName;
                    charSelect.appendChild(opt);
                });
            }
        } catch (e) {
            console.warn("[Build-a-Bae] Could not list saved DNA characters", e);
        }
    }

    // Load Character
    charSelect.addEventListener("change", async (e) => {
        const charName = e.target.value;
        if (!charName) return;
        try {
            const res = await fetch(`/ssg/dna_chars/load?name=${encodeURIComponent(charName)}`);
            if (res.ok) {
                const payload = await res.json();
                if (payload.data && payload.data.dna) {
                    Object.assign(DNA_STATE, payload.data.dna);
                    buildControlTopography(colControls, updateDialectsFn);
                    updateDialectsFn();
                }
            }
        } catch (err) {
            console.warn("[Build-a-Bae] Error loading character:", err);
        }
    });

    // Save Character
    const saveBtn = document.createElement("button");
    saveBtn.className = "ssg-deck-action-btn";
    saveBtn.style.cssText = `font-family: monospace; font-size: 10px; font-weight: bold; background: rgba(0, 229, 255, 0.15); border: 1px solid ${AW_BLUE}; color: ${AW_BLUE}; padding: 2px 8px; border-radius: 3px; cursor: pointer; height: 22px;`;
    saveBtn.textContent = "💾 Save";
    saveBtn.title = "Save current DNA configuration to disk";
    saveBtn.onclick = () => {
        openElevatedPromptDialog({
            title: "Save DNA Character",
            label: "Enter character name to save:",
            defaultValue: charSelect.value || "New_Bae",
            placeholder: "New_Bae",
            confirmText: "Save DNA",
            onConfirm: async (rawName) => {
                const name = String(rawName || "").trim();
                if (!name) return;

                const dialects = compileDNA(DNA_STATE);
                const payload = {
                    name,
                    dna: Object.assign({}, DNA_STATE),
                    compiled_dialects: dialects,
                    timestamp: Date.now()
                };

                try {
                    const res = await fetch("/ssg/dna_chars/save", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ name, data: payload })
                    });
                    if (res.ok) {
                        await refreshCharDropdown();
                        charSelect.value = name;
                        if (hostNode && typeof hostNode.refreshDnaVault === "function") {
                            hostNode.refreshDnaVault();
                        }
                    }
                } catch (err) {
                    console.warn("[Build-a-Bae] Error saving character:", err);
                }
            }
        });
    };

    // Push into Lip Service Regional Box (Live Parametric DNA Attachment)
    const pushBoxBtn = document.createElement("button");
    pushBoxBtn.className = "ssg-deck-action-btn";
    pushBoxBtn.style.cssText = `font-family: monospace; font-size: 10px; font-weight: bold; background: rgba(0, 255, 102, 0.15); border: 1px solid ${AW_EMERALD}; color: ${AW_EMERALD}; padding: 2px 8px; border-radius: 3px; cursor: pointer; height: 22px;`;
    pushBoxBtn.textContent = "⚡ Push to Box";
    pushBoxBtn.title = "Attach live parametric character DNA to the active Lip Service box";
    pushBoxBtn.onclick = () => {
        if (!hostNode || !hostNode.regionalEngine) {
            alert("No host Lip Service node connected.");
            return;
        }

        const dialects = compileDNA(DNA_STATE);
        const activeBox = hostNode.regionalEngine.activeBoxIndex;
        const selectedName = (charSelect.value || "").trim();
        const activeName = selectedName || "Custom_Bae";
        const actorId = selectedName ? `dna:${selectedName}` : "dna:custom";

        const dnaPayload = {
            name: activeName,
            dna: Object.assign({}, DNA_STATE),
            compiled_dialects: dialects
        };

        if (typeof hostNode.regionalEngine.attachDnaToBox === "function") {
            hostNode.regionalEngine.attachDnaToBox(activeBox, dnaPayload, actorId);
        }

        if (hostNode.updateTokenHealthMeter) hostNode.updateTokenHealthMeter();
        if (hostNode.renderPreviewDeck) hostNode.renderPreviewDeck();
        if (hostNode.onEngineStateSync) hostNode.onEngineStateSync();

        pushBoxBtn.textContent = "✓ Attached!";
        setTimeout(() => { pushBoxBtn.textContent = "⚡ Push to Box"; }, 1400);
    };

    centerVault.appendChild(charSelect);
    centerVault.appendChild(saveBtn);
    centerVault.appendChild(pushBoxBtn);

    if (shell.centerGroup) {
        shell.centerGroup.appendChild(centerVault);
    }
    refreshCharDropdown();

    // ── HEADER ACTIONS: RANDOMIZE & RESET ──
    const randomizeBtn = document.createElement("button");
    randomizeBtn.className = "ssg-deck-reset-btn";
    randomizeBtn.style.cssText = "font-family: monospace; font-size: 10px; font-weight: bold; padding: 2px 8px; border-radius: 3px; border: 1px solid #A855F7; background: rgba(168, 85, 247, 0.15); color: #C084FC; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; height: 22px; margin-right: 4px;";
    randomizeBtn.innerHTML = `<span>🎲</span><span>RANDOM</span>`;
    randomizeBtn.title = "Roll random, coherent character configuration";

    randomizeBtn.addEventListener("click", () => {
        ["age", "anatomical_bias", "face_shape", "body_height", "body_size", "body_comp", "chest_size", "butt_size"].forEach(key => {
            DNA_STATE[key] = (Math.random() < 0.4) ? 0 : Math.floor(Math.random() * 7) - 3;
        });

        const speciesKeys = Object.keys(LINEAGE_MAP);
        DNA_STATE.species_base = speciesKeys[Math.floor(Math.random() * speciesKeys.length)];
        const lineageOptions = LINEAGE_MAP[DNA_STATE.species_base] || ["Nordic"];
        DNA_STATE.lineage = lineageOptions[Math.floor(Math.random() * lineageOptions.length)];

        DNA_STATE.biological_sex = ["Female", "Male"][Math.floor(Math.random() * 2)];
        DNA_STATE.hair_style = HAIR_STYLES[Math.floor(Math.random() * HAIR_STYLES.length)];
        DNA_STATE.hair_color = (DNA_STATE.hair_style === "Bald")
            ? "Default"
            : HAIR_COLORS[Math.floor(Math.random() * HAIR_COLORS.length)];
        DNA_STATE.eye_color = EYE_COLORS[Math.floor(Math.random() * EYE_COLORS.length)];
        DNA_STATE.body_shape = BODY_SHAPES[Math.floor(Math.random() * BODY_SHAPES.length)];
        DNA_STATE.chest_type = (DNA_STATE.biological_sex === "Male" && DNA_STATE.anatomical_bias >= 0)
            ? "Default"
            : CHEST_TYPES[Math.floor(Math.random() * CHEST_TYPES.length)];

        if (Math.random() < 0.2) {
            DNA_STATE.primary_pigment = PIGMENTS[Math.floor(Math.random() * PIGMENTS.length)];
            DNA_STATE.secondary_pigment = (Math.random() < 0.5) ? "Default" : PIGMENTS[Math.floor(Math.random() * PIGMENTS.length)];
        } else {
            DNA_STATE.primary_pigment = "Default";
            DNA_STATE.secondary_pigment = "Default";
        }

        buildControlTopography(colControls, updateDialectsFn);
        updateDialectsFn();
    });

    const resetBtn = document.createElement("button");
    resetBtn.className = "ssg-deck-reset-btn";
    resetBtn.innerHTML = `<span>↺</span><span>RESET</span>`;
    resetBtn.title = "Factory Reset: Clear all sliders to DNA baseline";
    resetBtn.addEventListener("click", () => {
        const confirmed = window.confirm("[BUILD-A-BAE RESET]\nClear all current DNA slider values back to baseline?");
        if (confirmed) {
            Object.assign(DNA_STATE, {
                species_base: "Human", lineage: "Nordic", biological_sex: "Female", age: 0, anatomical_bias: 0,
                hair_color: "Default", hair_style: "Default", eye_color: "Default", face_shape: 0,
                body_height: 0, body_size: 0, body_shape: "Default", body_comp: 0, chest_size: 0, chest_type: "Default", butt_size: 0,
                primary_pigment: "Default", secondary_pigment: "Default"
            });
            buildControlTopography(colControls, updateDialectsFn);
            updateDialectsFn();
        }
    });

    const resetAnchor = shell.docsBtn || shell.actionsGroup.lastElementChild || shell.actionsGroup.firstChild;
    shell.actionsGroup.insertBefore(resetBtn, resetAnchor);
    shell.actionsGroup.insertBefore(randomizeBtn, resetBtn);

    // 2. Setup the 2-Column Command Deck
    shell.content.style.display = "grid";
    shell.content.style.gridTemplateColumns = "420px 1fr";
    shell.content.style.gap = "16px";
    shell.content.style.padding = "16px";
    shell.content.style.height = "100%";
    shell.content.style.overflow = "hidden";

    // --- COLUMN 1: CONTROL TOPOGRAPHY (Left) ---
    const colControls = document.createElement("div");
    colControls.style.cssText = "display: flex; flex-direction: column; gap: 6px; overflow-y: auto; padding-right: 8px; min-height: 0;";

    // --- COLUMN 2: DIALECTS & METERS (Right) ---
    const colIO = document.createElement("div");
    colIO.style.cssText = "display: flex; flex-direction: column; gap: 10px; padding-left: 8px; min-height: 0;";

    const ioTitle = document.createElement("div");
    ioTitle.style.cssText = `font-family: monospace; font-size: 12px; font-weight: bold; color: ${AW_EMERALD}; border-bottom: 1px solid #1E293B; padding-bottom: 6px; flex-shrink: 0;`;
    ioTitle.textContent = "COMPILED DIALECT TELEMETRY";
    colIO.appendChild(ioTitle);

    const dialectBox = document.createElement("div");
    dialectBox.style.cssText = "display: flex; flex-direction: column; gap: 10px; flex: 1; overflow-y: auto; min-height: 0; padding-right: 4px;";

    const readoutsPos = {};
    const metersPos = {};

    const dialectConfigs = [
        { id: "prose", label: "Prose (SDXL/1.5)", arch: "Standard_Diffusion", scope: "regional" },
        { id: "natural", label: "Natural (Flux/DiT)", arch: "DiT_Natural", scope: "regional" },
        { id: "booru", label: "Booru Tags", arch: "Booru_Anime", scope: "regional" },
        { id: "pony", label: "Pony Score", arch: "Pony_Score", scope: "regional" }
    ];

    dialectConfigs.forEach(cfg => {
        const wrapper = document.createElement("div");
        wrapper.style.cssText = "background: #090C10; border: 1px solid #1E293B; border-radius: 4px; padding: 8px; display: flex; flex-direction: column; gap: 6px; flex: 1; min-height: 92px;";

        const titleHeader = document.createElement("div");
        titleHeader.style.cssText = "font-family: monospace; font-size: 10px; font-weight: bold; color: #94A3B8; margin-bottom: 2px;";
        titleHeader.textContent = cfg.label;
        wrapper.appendChild(titleHeader);

        const meterHostPos = document.createElement("div");
        meterHostPos.style.cssText = "width: 100%;";
        wrapper.appendChild(meterHostPos);
        metersPos[cfg.id] = new SSGTokenHealthMeter({ label: "Positive", scope: cfg.scope, mountPoint: meterHostPos });

        const textAreaPos = document.createElement("textarea");
        textAreaPos.readOnly = true;
        textAreaPos.style.cssText = `width: 100%; flex: 1; background: #0D1117; color: ${AW_EMERALD}; border: 1px solid #242C37; border-radius: 2px; font-family: monospace; font-size: 10px; padding: 6px; resize: none; outline: none; box-sizing: border-box; min-height: 48px;`;
        wrapper.appendChild(textAreaPos);
        readoutsPos[cfg.id] = textAreaPos;

        dialectBox.appendChild(wrapper);
    });

    colIO.appendChild(dialectBox);

    shell.content.appendChild(colControls);
    shell.content.appendChild(colIO);

    // --- 3. LIVE UPDATE PIPELINE ---
    updateDialectsFn = () => {
        const dialects = compileDNA(DNA_STATE);

        dialectConfigs.forEach(cfg => {
            const posText = dialects.positive[cfg.id] || "";

            readoutsPos[cfg.id].value = posText;

            metersPos[cfg.id].update({ text: posText, archKey: cfg.arch, scope: cfg.scope });
        });
    };

    buildControlTopography(colControls, updateDialectsFn);
    updateDialectsFn();
}
