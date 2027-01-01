// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_hold_my_beer_modal.js
// Status: Extracted Modal Stylesheet, Responsive 2-Column Card Grid CSS, Slider Readout Helper, and 4 Modal Tab Renderers (Overview/VAE + batch_size stepper, Tuning, Boosters, Guide) for SSG Hold My Beer.
// ==========================================================================

import {
    AW_BLUE,
    AW_EMERALD,
    AW_TEXT_MUTED,
    attachInlineNumericEditor
} from "../ssg_module_ui.js";
import {
    SSGBusEngine,
    getTaxonomySpec
} from "../ssg_bus.js";

const SSG_COLOR_ICE_BLUE = "#38bdf8";

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

let _modalStylesInjected = false;

export function ensureHmbModalStyles() {
    if (_modalStylesInjected) return;
    _modalStylesInjected = true;
    const style = document.createElement("style");
    style.id = "ssg-hold-my-beer-modal-styles";
    style.textContent = `
        .ssg-dimmed-widget {
            opacity: 0.35 !important;
            pointer-events: none !important;
            filter: grayscale(0.5) !important;
        }
        .ssg-ghost-locked {
            opacity: 0.38 !important;
            pointer-events: none !important;
            filter: grayscale(0.65) !important;
            position: relative !important;
        }
        .ssg-card-lock-badge {
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
            padding: 2px 6px !important;
            border-radius: 3px !important;
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            background: rgba(245, 158, 11, 0.15) !important;
            color: #F59E0B !important;
            border: 1px solid rgba(245, 158, 11, 0.35) !important;
            text-transform: uppercase !important;
        }
        .ssg-card-active-badge {
            display: inline-flex !important;
            align-items: center !important;
            gap: 4px !important;
            padding: 2px 6px !important;
            border-radius: 3px !important;
            font-family: monospace !important;
            font-size: 10px !important;
            font-weight: 700 !important;
            background: rgba(0, 255, 102, 0.12) !important;
            color: ${AW_EMERALD} !important;
            border: 1px solid rgba(0, 255, 102, 0.35) !important;
            text-transform: uppercase !important;
        }
        .ssg-flow-diagram {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 6px !important;
            background: #0B0D10 !important;
            border: 1px solid #1E293B !important;
            border-radius: 6px !important;
            padding: 12px 14px !important;
            margin-bottom: 12px !important;
            font-family: monospace !important;
            font-size: 10px !important;
        }
        .ssg-flow-node {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            gap: 2px !important;
            background: #161B22 !important;
            border: 1px solid #242C37 !important;
            border-radius: 4px !important;
            padding: 6px 8px !important;
            color: #FFFFFF !important;
            min-width: 60px !important;
            text-align: center !important;
        }
        .ssg-flow-arrow {
            color: ${AW_BLUE} !important;
            font-weight: 700 !important;
        }
        .ssg-cockpit-guide-card {
            background: #101419 !important;
            border: 1px solid #1E242C !important;
            border-radius: 6px !important;
            padding: 12px !important;
            margin-top: 10px !important;
            font-size: 11px !important;
            color: ${AW_TEXT_MUTED} !important;
            line-height: 1.5 !important;
        }
        .ssg-cockpit-guide-card b {
            color: #FFFFFF !important;
        }
        .ssg-matrix-spec-table {
            width: 100% !important;
            border-collapse: collapse !important;
            margin-top: 8px !important;
            font-family: monospace !important;
            font-size: 10px !important;
        }
        .ssg-matrix-spec-table td {
            padding: 4px 6px !important;
            border-bottom: 1px solid #1E242C !important;
        }
        .ssg-matrix-spec-label {
            color: ${AW_TEXT_MUTED} !important;
            width: 140px !important;
        }
        .ssg-matrix-spec-value {
        color: #FFFFFF !important;
        font-weight: 600 !important;
        }
        .ssg-guide-container {
            display: flex;
            flex-direction: column;
            gap: 12px;
            padding: 4px;
            font-family: monospace;
            font-size: 11px;
            color: #94A3B8;
            line-height: 1.5;
        }
        .ssg-guide-card {
            background: #101419;
            border: 1px solid #1E293B;
            border-radius: 6px;
            padding: 12px;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        .ssg-guide-title {
            font-size: 11px;
            font-weight: 700;
            color: #FFFFFF;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            display: flex;
            align-items: center;
            gap: 8px;
            border-bottom: 1px solid #1E2530;
            padding-bottom: 6px;
        }
        .ssg-guide-code {
            background: #080A0E;
            border: 1px solid #1E2633;
            border-radius: 4px;
            padding: 6px 8px;
            color: #00FF66;
            font-size: 10px;
            word-break: break-all;
            user-select: text;
        }
        .ssg-guide-link {
            color: #00E5FF;
            text-decoration: underline;
            cursor: pointer;
        }    
        .ssg-deck-slider-val {
            cursor: pointer !important;
            user-select: none !important;
            border-radius: 3px !important;
            padding: 1px 5px !important;
            transition: background-color 0.12s ease, color 0.12s ease !important;
        }
        .ssg-deck-slider-val:hover {
            background: rgba(0, 229, 255, 0.16) !important;
            color: ${AW_BLUE} !important;
        }
        /* 2-Column Half-Width Card Grid (Hold My Beer Modal Tabs) */
        .ssg-hmb-card-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            align-items: stretch;
            width: 100%;
            box-sizing: border-box;
        }
        .ssg-hmb-card-grid > .ssg-deck-card {
            margin-top: 0 !important;
            margin-bottom: 0 !important;
            height: 100%;
            min-width: 0;
            padding: 10px 12px !important;
            gap: 7px !important;
        }
        .ssg-hmb-card-span-2 {
            grid-column: 1 / -1;
        }
        .ssg-hmb-card-row-span-2 {
            grid-row: span 2;
        }
        .ssg-hmb-card-grid .ssg-deck-card-title {
            padding-bottom: 5px;
            font-size: 10.5px;
            min-width: 0;
            line-height: 1.25;
        }
        .ssg-hmb-card-grid .ssg-deck-row {
            min-height: 26px;
            gap: 8px;
        }
        .ssg-hmb-card-grid .ssg-hmb-card-header-row {
            flex-wrap: wrap;
            gap: 6px;
            border-bottom: 1px solid #192028;
            padding-bottom: 6px;
        }
        .ssg-hmb-card-grid .ssg-hmb-card-header-row .ssg-deck-card-title {
            border: none;
            padding: 0;
            flex: 1 1 auto;
        }
        .ssg-hmb-card-grid .ssg-card-lock-badge,
        .ssg-hmb-card-grid .ssg-card-active-badge {
            flex-shrink: 0;
            white-space: nowrap;
            font-size: 9.5px !important;
        }
        .ssg-hmb-card-grid .ssg-deck-row label {
            flex: 1 1 auto;
            min-width: 0;
            font-size: 10.5px;
            line-height: 1.25;
        }
        .ssg-hmb-card-grid .ssg-deck-slider-wrap {
            flex: 0 0 auto;
            max-width: 54%;
            min-width: 118px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .ssg-hmb-card-grid .ssg-deck-slider-wrap input[type="range"] {
            min-width: 68px;
            flex: 1 1 auto;
        }
        .ssg-hmb-card-grid select.ssg-deck-input-text {
            flex: 0 1 56%;
            min-width: 0;
            max-width: 58%;
            padding: 4px 6px;
            font-size: 10.5px;
        }
        .ssg-hmb-card-grid .ssg-cockpit-guide-card {
            padding: 8px 10px !important;
            margin-top: auto !important;
            font-size: 10px !important;
            line-height: 1.4 !important;
        }
        .ssg-hmb-card-grid .ssg-flow-diagram {
            padding: 8px 10px !important;
            margin-bottom: 0 !important;
        }
        .ssg-hmb-card-grid .ssg-flow-node {
            flex: 1 1 0;
            min-width: 0 !important;
            padding: 5px 6px !important;
        }
        .ssg-hmb-card-grid .ssg-matrix-spec-table {
            margin-top: 2px !important;
        }
        .ssg-hmb-card-grid .ssg-matrix-spec-table td {
            padding: 3px 5px !important;
        }
        .ssg-hmb-stepper {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            flex: 0 0 auto;
        }
        .ssg-hmb-stepper-btn {
            width: 24px;
            height: 24px;
            padding: 0;
            border-radius: 4px;
            border: 1px solid #2b3441;
            background: #161b22;
            color: ${AW_BLUE};
            font-family: monospace;
            font-size: 13px;
            font-weight: 700;
            line-height: 1;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            transition: background 0.12s ease, border-color 0.12s ease;
        }
        .ssg-hmb-stepper-btn:hover {
            background: rgba(0, 225, 255, 0.14);
            border-color: ${AW_BLUE};
        }
        .ssg-hmb-stepper-input {
            width: 54px;
            height: 24px;
            background: #0d1117;
            border: 1px solid #2b3441;
            border-radius: 4px;
            color: #f1f5f9;
            font-family: monospace;
            font-size: 11px;
            font-weight: 700;
            text-align: center;
            outline: none;
            box-sizing: border-box;
            padding: 0 4px;
        }
        .ssg-hmb-stepper-input:focus {
            border-color: ${AW_BLUE};
        }
        @media (max-width: 980px) {
            .ssg-hmb-card-grid {
                grid-template-columns: minmax(0, 1fr);
            }
            .ssg-hmb-card-row-span-2 {
                grid-row: auto;
            }
        }
    `;
    document.head.appendChild(style);
}

export function bindEditableSliderReadout(valSpan, slider, onCommit) {
    attachInlineNumericEditor(valSpan, slider, onCommit);
    valSpan.title = "Click or double-click to enter value manually";
    valSpan.addEventListener("click", (e) => {
        e.stopPropagation();
        valSpan.dispatchEvent(new MouseEvent("dblclick", { bubbles: false }));
    });
}

export function renderHmbActiveTabContent(ctx, container) {
    ensureHmbModalStyles();
    container.innerHTML = "";
    container.style.overflowY = "auto";
    container.style.padding = "12px 14px";
    if (ctx.activeTab === "overview") {
        renderHmbOverviewTab(ctx, container);
    } else if (ctx.activeTab === "guide") {
        renderHmbGuideTab(ctx, container);
    } else if (ctx.activeTab === "tuning") {
        renderHmbTuningTab(ctx, container);
    } else if (ctx.activeTab === "boosters") {
        renderHmbBoostersTab(ctx, container);
    }
}
export function renderHmbOverviewTab(ctx, container) {
    const grid = document.createElement("div");
    grid.className = "ssg-hmb-card-grid";

    const card = document.createElement("div");
    card.className = "ssg-deck-card ssg-hmb-card-span-2";
    const title = document.createElement("div");
    title.className = "ssg-deck-card-title";
    title.textContent = "SIGNAL FLOW & TOPOLOGY";
    card.appendChild(title);
    const isIngest = (ctx.state.topology_state === "INGEST");
    const sourceLabel = isIngest ? "INGESTED LATENT (SOCKET)" : "EMPTY LATENT (INTERNAL)";
    const flow = document.createElement("div");
    flow.className = "ssg-flow-diagram";
    flow.innerHTML = `
        <div class="ssg-flow-node"><span>MODEL</span><span style="color:${AW_BLUE};">UNet/DiT</span></div>
        <div class="ssg-flow-arrow">➔</div>
        <div class="ssg-flow-node"><span>LATENT</span><span style="color:${AW_EMERALD};">${sourceLabel}</span></div>
        <div class="ssg-flow-arrow">➔</div>
        <div class="ssg-flow-node"><span>SOLVER</span><span style="color:#FFFFFF;">KSampler</span></div>
        <div class="ssg-flow-arrow">➔</div>
        <div class="ssg-flow-node"><span>OUTPUT</span><span style="color:${AW_BLUE};">Tensors</span></div>
    `;
    card.appendChild(flow);
    grid.appendChild(card);
    const highway = SSGBusEngine.getHighwaySignal(ctx.node);
    const spec = highway.spec || getTaxonomySpec(ctx.state.target_model);
    const specCard = document.createElement("div");
    specCard.className = "ssg-deck-card";
    const specTitle = document.createElement("div");
    specTitle.className = "ssg-deck-card-title";
    specTitle.textContent = `ACTIVE ARCHITECTURE SSOT BASELINE ➔ ${spec.display_name}`;
    specCard.appendChild(specTitle);
    const baseSteps = spec.baseline_steps !== undefined ? spec.baseline_steps : 25;
    const minSteps = Array.isArray(spec.standard_steps) ? spec.standard_steps[0] : 20;
    const maxSteps = Array.isArray(spec.standard_steps) ? spec.standard_steps[1] : 30;
    const baseCfg = spec.baseline_cfg !== undefined ? Number(spec.baseline_cfg).toFixed(1) : "6.5";
    const minCfg = Array.isArray(spec.target_cfg) ? Number(spec.target_cfg[0]).toFixed(1) : "5.0";
    const maxCfg = Array.isArray(spec.target_cfg) ? Number(spec.target_cfg[1]).toFixed(1) : "7.5";
    const unmaskedDenoise = spec.denoise_unmasked !== undefined ? Number(spec.denoise_unmasked).toFixed(2) : "0.30";
    const maskedDenoise = spec.denoise_masked !== undefined ? Number(spec.denoise_masked).toFixed(2) : "0.70";
    const table = document.createElement("table");
    table.className = "ssg-matrix-spec-table";
    table.innerHTML = `
        <tr>
            <td class="ssg-matrix-spec-label">Architecture Key:</td>
            <td class="ssg-matrix-spec-value" style="color:${AW_BLUE};">${escapeHtml(spec.family_key || ctx.state.target_model)}</td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Baseline Sampler:</td>
            <td class="ssg-matrix-spec-value">${escapeHtml(spec.baseline_sampler)}</td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Baseline Scheduler:</td>
            <td class="ssg-matrix-spec-value">${escapeHtml(spec.baseline_scheduler)}</td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Baseline CFG:</td>
            <td class="ssg-matrix-spec-value" style="color:${AW_EMERALD};">${escapeHtml(baseCfg)} <span style="color:${AW_TEXT_MUTED}; font-size:9px;">(Range: ${escapeHtml(minCfg)} - ${escapeHtml(maxCfg)})</span></td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Baseline Steps:</td>
            <td class="ssg-matrix-spec-value" style="color:${AW_EMERALD};">${escapeHtml(baseSteps)} <span style="color:${AW_TEXT_MUTED}; font-size:9px;">(Range: ${escapeHtml(minSteps)} - ${escapeHtml(maxSteps)})</span></td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Img2Img Denoise (Unmasked):</td>
            <td class="ssg-matrix-spec-value" style="color:${SSG_COLOR_ICE_BLUE};">${escapeHtml(unmaskedDenoise)} <span style="color:${AW_TEXT_MUTED}; font-size:9px;">(Full-Frame Ingest Mode)</span></td>
        </tr>
        <tr>
            <td class="ssg-matrix-spec-label">Inpaint Denoise (Masked):</td>
            <td class="ssg-matrix-spec-value" style="color:${SSG_COLOR_ICE_BLUE};">${escapeHtml(maskedDenoise)} <span style="color:${AW_TEXT_MUTED}; font-size:9px;">(Active Mask Gating Mode)</span></td>
        </tr>
        <tr>
                <td class="ssg-matrix-spec-label">FlowMatch Shift:</td>
                <td class="ssg-matrix-spec-value" style="color:${spec.flowmatch_shift ? AW_EMERALD : AW_TEXT_MUTED};">${spec.flowmatch_shift ? escapeHtml(Number(spec.flowmatch_shift).toFixed(2)) : "None (Standard Diffusion)"}</td>
            </tr>
            <tr>
                <td class="ssg-matrix-spec-label">Embedded Guidance:</td>
                <td class="ssg-matrix-spec-value" style="color:${spec.embedded_guidance ? AW_EMERALD : AW_TEXT_MUTED};">${spec.embedded_guidance ? escapeHtml(Number(spec.embedded_guidance).toFixed(1)) : "None (External CFG)"}</td>
            </tr>
            <tr>
                <td class="ssg-matrix-spec-label">Latent Channels / Scale:</td>
                <td class="ssg-matrix-spec-value">${escapeHtml(spec.latent_channels)} ch (${escapeHtml(spec.latent_scale)})</td>
            </tr>
            <tr>
                <td class="ssg-matrix-spec-label">Prompt Weighting:</td>
                <td class="ssg-matrix-spec-value" style="color:${spec.prompt_weighting_supported ? AW_EMERALD : "#F59E0B"};">
                    ${spec.prompt_weighting_supported ? "Supported" : "Forbidden (T5/LLM Distorts)"}
                </td>
            </tr>
    `;
    specCard.appendChild(table);
    if (spec.guidance_notes) {
        const notes = document.createElement("div");
        notes.style.fontSize = "10px";
        notes.style.color = AW_TEXT_MUTED;
        notes.style.marginTop = "8px";
        notes.style.lineHeight = "1.4";
        const notesLbl = document.createElement("b");
        notesLbl.style.color = "#FFFFFF";
        notesLbl.textContent = "Guidance: ";
        notes.appendChild(notesLbl);
        notes.appendChild(document.createTextNode(String(spec.guidance_notes)));
        specCard.appendChild(notes);
    }
    grid.appendChild(specCard);
    renderHmbVaeSafetyTab(ctx, grid, false);

    const guide = document.createElement("div");
    guide.className = "ssg-deck-card";
    const guideTitle = document.createElement("div");
    guideTitle.className = "ssg-deck-card-title";
    guideTitle.textContent = "OPERATIONAL MODES & BUS SWITCHBOARD";
    guide.appendChild(guideTitle);
    const guideBody = document.createElement("div");
    guideBody.style.cssText = `font-size: 10.5px; color: ${AW_TEXT_MUTED}; line-height: 1.42;`;
    guideBody.innerHTML = `
        • <b style="color:#FFFFFF;">[ MANUAL ]:</b> Manual geometry override. Width and height inputs unlocked.<br>
        • <b style="color:#FFFFFF;">[ AUTO ]:</b> Dynamic budget scaling. Native aspect buckets selected from master matrix.<br>
        • <b style="color:#FFFFFF;">[ INGEST ]:</b> Uses incoming latent. Auto-seeds denoise (${unmaskedDenoise} full / ${maskedDenoise} masked), unlocked for tweaks.<br>
        • <b style="color:#FFFFFF;">Two-Pass Hi-Res:</b> [OFF] (Native 1.0x) ➔ [1.5x] (1.5x Bislerp Refiner) ➔ [2.0x] (2.0x Bislerp Refiner).
    `;
    guide.appendChild(guideBody);
    grid.appendChild(guide);

    const ideoCard = document.createElement("div");
    ideoCard.className = "ssg-deck-card";
    const ideoHeader = document.createElement("div");
    ideoHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const ideoTitle = document.createElement("div");
    ideoTitle.className = "ssg-deck-card-title";
    ideoTitle.textContent = "SSG IDEOGRAM 4.6 SCHEDULER";
    ideoHeader.appendChild(ideoTitle);
    const ideoEnabled = ctx.state.ideogram46_scheduler_enabled !== false;
    const ideoBadge = document.createElement("span");
    const syncIdeoBadge = (enabled) => {
        ideoBadge.className = enabled ? "ssg-card-active-badge" : "ssg-card-lock-badge";
        ideoBadge.textContent = enabled ? "ACTIVE (BUILT-IN)" : "BYPASSED";
    };
    syncIdeoBadge(ideoEnabled);
    ideoHeader.appendChild(ideoBadge);
    ideoCard.appendChild(ideoHeader);

    const ideoToggleRow = document.createElement("div");
    ideoToggleRow.className = "ssg-deck-row";
    ideoToggleRow.style.marginTop = "4px";
    ideoToggleRow.innerHTML = `
        <label for="ssg_ideogram46_sched_toggle" style="color:#FFFFFF;">Enable Built-In SSG Ideogram 4.6 Scheduler:</label>
        <input type="checkbox" id="ssg_ideogram46_sched_toggle" style="accent-color:${AW_BLUE}; cursor:pointer;" ${ideoEnabled ? "checked" : ""}>
    `;
    const ideoToggleEl = ideoToggleRow.querySelector("#ssg_ideogram46_sched_toggle");
    ideoToggleEl.addEventListener("change", (e) => {
        const nextVal = Boolean(e.target.checked);
        ctx.state.ideogram46_scheduler_enabled = nextVal;
        syncIdeoBadge(nextVal);
        ctx.commitState();
        if (typeof ctx.saveModuleDefaults === "function") {
            ctx.saveModuleDefaults(true);
        }
    });
    ideoCard.appendChild(ideoToggleRow);

    const ideoDesc = document.createElement("div");
    ideoDesc.style.cssText = `font-size: 10.5px; color: ${AW_TEXT_MUTED}; line-height: 1.42;`;
    ideoDesc.innerHTML = `
        Provides our built-in zero-dependency Ideogram 4.6 sigma math (<b style="color:#FFFFFF;">mu 1.25</b>, <b style="color:#FFFFFF;">sigma 2.25</b>, <b style="color:#FFFFFF;">alpha 0.25</b>).
        It appears as <b style="color:${AW_BLUE};">SSG Ideogram 4.6</b> in the scheduler dropdown so it never collides with external schedulers.
        Turning it <b style="color:#FFFFFF;">OFF</b> bypasses our math so you can run stock or downloaded schedulers instead (full dropdown list updates on next restart/refresh).
    `;
    ideoCard.appendChild(ideoDesc);
    grid.appendChild(ideoCard);

    container.appendChild(grid);
}
export function renderHmbTuningTab(ctx, container) {
    const grid = document.createElement("div");
    grid.className = "ssg-hmb-card-grid";
    renderHmbHiresTab(ctx, grid);
    renderHmbArchitectureTab(ctx, grid, false);
    renderHmbGuidanceTab(ctx, grid, false);
    container.appendChild(grid);
}
export function renderHmbHiresTab(ctx, container) {
    const card = document.createElement("div");
    card.className = "ssg-deck-card";
    const title = document.createElement("div");
    title.className = "ssg-deck-card-title";
    title.textContent = "TWO-PASS LATENT HI-RES FIX REFINER";
    card.appendChild(title);
    const scaleRow = document.createElement("div");
    scaleRow.className = "ssg-deck-row";
    scaleRow.style.marginTop = "8px";
    scaleRow.innerHTML = `<label>Latent Upscale Multiplier:</label>`;
    const scaleSelect = document.createElement("select");
    scaleSelect.className = "ssg-deck-input-text";
    scaleSelect.innerHTML = `
        <option value="OFF">OFF (Single Pass - 1.0x Native)</option>
        <option value="1.5x">1.5x (Bicubic Latent Interpolation)</option>
        <option value="2.0x">2.0x (Bicubic Latent Interpolation)</option>
    `;
    scaleSelect.value = ctx.state.hires_scale || "OFF";
    scaleSelect.addEventListener("change", (e) => {
        ctx.state.hires_scale = e.target.value;
        const hiresW = ctx.node.widgets?.find(w => w.name === "hires_scale");
        if (hiresW) hiresW.value = ctx.state.hires_scale;
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    scaleRow.appendChild(scaleSelect);
    card.appendChild(scaleRow);
    const denoiseRow = document.createElement("div");
    denoiseRow.className = "ssg-deck-row";
    denoiseRow.style.marginTop = "10px";
    denoiseRow.innerHTML = `<label>Second Pass Refiner Denoise:</label>`;
    const denoiseWrap = document.createElement("div");
    denoiseWrap.className = "ssg-deck-slider-wrap";
    const denoiseSlider = document.createElement("input");
    denoiseSlider.type = "range";
    denoiseSlider.min = "0.05";
    denoiseSlider.max = "1.00";
    denoiseSlider.step = "0.01";
    denoiseSlider.value = Number(ctx.state.hires_denoise).toFixed(2);
    const denoiseVal = document.createElement("span");
    denoiseVal.className = "ssg-deck-slider-val";
    denoiseVal.textContent = Number(ctx.state.hires_denoise).toFixed(2);
    denoiseSlider.addEventListener("input", () => {
        ctx.state.hires_denoise = parseFloat(denoiseSlider.value);
        denoiseVal.textContent = ctx.state.hires_denoise.toFixed(2);
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(denoiseVal, denoiseSlider, (v) => {
        ctx.state.hires_denoise = Math.max(0.05, Math.min(1.0, v));
        denoiseSlider.value = ctx.state.hires_denoise.toFixed(2);
        denoiseVal.textContent = ctx.state.hires_denoise.toFixed(2);
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    denoiseWrap.appendChild(denoiseSlider);
    denoiseWrap.appendChild(denoiseVal);
    denoiseRow.appendChild(denoiseWrap);
    card.appendChild(denoiseRow);
    const stepsRow = document.createElement("div");
    stepsRow.className = "ssg-deck-row";
    stepsRow.style.marginTop = "10px";
    stepsRow.innerHTML = `<label>Second Pass Refiner Steps (0 = Auto Ratio):</label>`;
    const stepsWrap = document.createElement("div");
    stepsWrap.className = "ssg-deck-slider-wrap";
    const stepsSlider = document.createElement("input");
    stepsSlider.type = "range";
    stepsSlider.min = "0";
    stepsSlider.max = "50";
    stepsSlider.step = "1";
    stepsSlider.value = String(ctx.state.hires_steps || 0);
    const stepsVal = document.createElement("span");
    stepsVal.className = "ssg-deck-slider-val";
    stepsVal.textContent = ctx.state.hires_steps > 0 ? String(ctx.state.hires_steps) : "Auto";
    stepsSlider.addEventListener("input", () => {
        ctx.state.hires_steps = parseInt(stepsSlider.value, 10);
        stepsVal.textContent = ctx.state.hires_steps > 0 ? String(ctx.state.hires_steps) : "Auto";
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(stepsVal, stepsSlider, (v) => {
        const parsed = Math.max(0, Math.min(50, Math.round(v)));
        ctx.state.hires_steps = parsed;
        stepsSlider.value = String(parsed);
        stepsVal.textContent = parsed > 0 ? String(parsed) : "Auto";
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    stepsWrap.appendChild(stepsSlider);
    stepsWrap.appendChild(stepsVal);
    stepsRow.appendChild(stepsWrap);
    card.appendChild(stepsRow);
    const guide = document.createElement("div");
    guide.className = "ssg-cockpit-guide-card";
    guide.innerHTML = `
        <b>Two-Pass Latent Refinement Architecture:</b><br>
        • <b>Pass 1:</b> Generates initial composition via primary solver pass at native pixel budget.<br>
        • <b>Spherical Latent Interpolation:</b> Scales tensor boundaries cleanly via <code>bislerp</code>, handling both 4D spatial and 5D video latents.<br>
        • <b>Refiner Denoise:</b> 0.25–0.35 recommended for structural fidelity; 0.65–0.75+ for accelerated distillation models.
    `;
    card.appendChild(guide);
    container.appendChild(card);
}
export function renderHmbGuidanceTab(ctx, container, addTopMargin = false) {
    const highway = SSGBusEngine.getHighwaySignal(ctx.node);
    const isDiT = highway.is_dit;
    const rCard = document.createElement("div");
    rCard.className = "ssg-deck-card";
    if (addTopMargin) rCard.style.marginTop = "14px";
    const rHeader = document.createElement("div");
    rHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const rTitle = document.createElement("div");
    rTitle.className = "ssg-deck-card-title";
    rTitle.textContent = "RESCALE CFG (CONTRAST STABILIZATION)";
    rHeader.appendChild(rTitle);
    const rBadge = document.createElement("span");
    const syncRescaleBadge = () => {
        if (isDiT) {
            rBadge.className = "ssg-card-lock-badge";
            rBadge.textContent = "🔒 UNRECOMMENDED (DiT)";
        } else if (ctx.state.rescale_cfg_enabled && Number(ctx.state.rescale_cfg) > 0) {
            rBadge.className = "ssg-card-active-badge";
            rBadge.textContent = "ACTIVE (SD / SDXL)";
        } else {
            rBadge.className = "ssg-card-lock-badge";
            rBadge.textContent = "BYPASSED";
        }
    };
    syncRescaleBadge();
    rHeader.appendChild(rBadge);
    rCard.appendChild(rHeader);
    const rBody = document.createElement("div");
    if (isDiT) rBody.className = "ssg-ghost-locked";
    const rToggleRow = document.createElement("div");
    rToggleRow.className = "ssg-deck-row";
    rToggleRow.style.marginTop = "10px";
    rToggleRow.innerHTML = `
        <label>Enable Rescale CFG (preserves slider value when OFF):</label>
        <input type="checkbox" id="ssg_rescale_toggle" style="accent-color:${AW_BLUE}; cursor:pointer;" ${ctx.state.rescale_cfg_enabled ? "checked" : ""}>
    `;
    const rToggleEl = rToggleRow.querySelector("#ssg_rescale_toggle");
    rToggleEl.addEventListener("change", (e) => {
        ctx.state.rescale_cfg_enabled = e.target.checked;
        syncRescaleBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    rBody.appendChild(rToggleRow);
    const rRow = document.createElement("div");
    rRow.className = "ssg-deck-row";
    rRow.style.marginTop = "8px";
    rRow.innerHTML = `<label>Rescale Factor (0.00 = Disabled, 0.70 = Balanced):</label>`;
    const rWrap = document.createElement("div");
    rWrap.className = "ssg-deck-slider-wrap";
    const rSlider = document.createElement("input");
    rSlider.type = "range";
    rSlider.min = "0.00";
    rSlider.max = "1.00";
    rSlider.step = "0.05";
    rSlider.value = Number(ctx.state.rescale_cfg).toFixed(2);
    const rVal = document.createElement("span");
    rVal.className = "ssg-deck-slider-val";
    rVal.textContent = Number(ctx.state.rescale_cfg).toFixed(2);
    rSlider.addEventListener("input", () => {
        ctx.state.rescale_cfg = parseFloat(rSlider.value);
        rVal.textContent = ctx.state.rescale_cfg.toFixed(2);
        if (ctx.state.rescale_cfg > 0 && !ctx.state.rescale_cfg_enabled) {
            ctx.state.rescale_cfg_enabled = true;
            rToggleEl.checked = true;
        }
        syncRescaleBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(rVal, rSlider, (val) => {
        const clamped = Math.max(0.0, Math.min(1.0, val));
        ctx.state.rescale_cfg = clamped;
        rSlider.value = clamped.toFixed(2);
        rVal.textContent = clamped.toFixed(2);
        if (clamped > 0 && !ctx.state.rescale_cfg_enabled) {
            ctx.state.rescale_cfg_enabled = true;
            rToggleEl.checked = true;
        }
        syncRescaleBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    rWrap.appendChild(rSlider);
    rWrap.appendChild(rVal);
    rRow.appendChild(rWrap);
    rBody.appendChild(rRow);
    rCard.appendChild(rBody);
    const rGuide = document.createElement("div");
    rGuide.className = "ssg-cockpit-guide-card";
    rGuide.innerHTML = `
        <b>Contrast Stabilization:</b> Prevents burned contrast, neon over-saturation, and "fried" colors when pushing higher CFG scales on SD 1.5 / SDXL / Illustrious / Pony.<br>
        Leave at <b>0.00 (Disabled)</b> for normal CFG (<code>4–7</code>); use <b>0.50–0.70</b> when running high CFG (<code>8+</code>).
    `;
    rCard.appendChild(rGuide);
    container.appendChild(rCard);
    const tCard = document.createElement("div");
    tCard.className = "ssg-deck-card";
    tCard.style.marginTop = "14px";
    const tHeader = document.createElement("div");
    tHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const tTitle = document.createElement("div");
    tTitle.className = "ssg-deck-card-title";
    tTitle.textContent = "DYNAMIC THRESHOLDING (CFG MIMICKING)";
    tHeader.appendChild(tTitle);
    const tBadge = document.createElement("span");
    tBadge.className = isDiT ? "ssg-card-lock-badge" : "ssg-card-active-badge";
    tBadge.textContent = isDiT ? "🔒 LOCKED (DiT Natural)" : "ACTIVE (SD / SDXL / Pony)";
    tHeader.appendChild(tBadge);
    tCard.appendChild(tHeader);
    const tBody = document.createElement("div");
    if (isDiT) tBody.className = "ssg-ghost-locked";
    const tRowToggle = document.createElement("div");
    tRowToggle.className = "ssg-deck-row";
    tRowToggle.style.marginTop = "10px";
    tRowToggle.innerHTML = `
        <label>Enable Dynamic Threshold Clamping:</label>
        <input type="checkbox" id="ssg_dt_toggle" style="accent-color:${AW_BLUE}; cursor:pointer;" ${ctx.state.dyn_threshold_enabled ? "checked" : ""}>
    `;
    tRowToggle.querySelector("#ssg_dt_toggle").addEventListener("change", (e) => {
        ctx.state.dyn_threshold_enabled = e.target.checked;
        ctx.commitState();
    });
    tBody.appendChild(tRowToggle);
    const tRowScale = document.createElement("div");
    tRowScale.className = "ssg-deck-row";
    tRowScale.style.marginTop = "8px";
    tRowScale.innerHTML = `<label>Mimic Scale Target:</label>`;
    const scaleWrap = document.createElement("div");
    scaleWrap.className = "ssg-deck-slider-wrap";
    const scaleSlider = document.createElement("input");
    scaleSlider.type = "range";
    scaleSlider.min = "1.0";
    scaleSlider.max = "30.0";
    scaleSlider.step = "0.5";
    scaleSlider.value = Number(ctx.state.mimic_scale).toFixed(1);
    const scaleVal = document.createElement("span");
    scaleVal.className = "ssg-deck-slider-val";
    scaleVal.textContent = Number(ctx.state.mimic_scale).toFixed(1);
    scaleSlider.addEventListener("input", () => {
        ctx.state.mimic_scale = parseFloat(scaleSlider.value);
        scaleVal.textContent = ctx.state.mimic_scale.toFixed(1);
        ctx.commitState();
    });
    bindEditableSliderReadout(scaleVal, scaleSlider, (v) => {
        const clamped = Math.max(1.0, Math.min(30.0, v));
        ctx.state.mimic_scale = clamped;
        scaleSlider.value = clamped.toFixed(1);
        scaleVal.textContent = clamped.toFixed(1);
        ctx.commitState();
    });
    scaleWrap.appendChild(scaleSlider);
    scaleWrap.appendChild(scaleVal);
    tRowScale.appendChild(scaleWrap);
    tBody.appendChild(tRowScale);
    tCard.appendChild(tBody);
    const tGuide = document.createElement("div");
    tGuide.className = "ssg-cockpit-guide-card";
    tGuide.innerHTML = `
        <b>CFG Mimicking:</b> Clamps extreme latent values each step so you can push high prompt adherence (<code>CFG 10–15+</code>) while keeping colors and contrast natural like a lower <b>Mimic Scale</b> (<code>6.5–8.0</code>).<br>
        Automatically locked on DiT models.
    `;
    tCard.appendChild(tGuide);
    container.appendChild(tCard);
}
export function renderHmbArchitectureTab(ctx, container, addTopMargin = false) {
    const highway = SSGBusEngine.getHighwaySignal(ctx.node);
    const spec = highway.spec || getTaxonomySpec(ctx.state.target_model);
    const isFlowOrDit = Boolean(
        highway.is_dit ||
        (spec.flowmatch_shift !== null && spec.flowmatch_shift !== undefined) ||
        (spec.embedded_guidance !== null && spec.embedded_guidance !== undefined) ||
        Number(ctx.state.flowmatch_shift) > 0 ||
        Number(ctx.state.embedded_guidance) > 0
    );
    const fCard = document.createElement("div");
    fCard.className = "ssg-deck-card";
    if (addTopMargin) fCard.style.marginTop = "14px";
    const fHeader = document.createElement("div");
    fHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const fTitle = document.createElement("div");
    fTitle.className = "ssg-deck-card-title";
    fTitle.textContent = "FLOWMATCH SHIFT & EMBEDDED GUIDANCE (DiT)";
    fHeader.appendChild(fTitle);
    const fBadge = document.createElement("span");
    fBadge.className = isFlowOrDit ? "ssg-card-active-badge" : "ssg-card-lock-badge";
    fBadge.textContent = isFlowOrDit ? "ACTIVE (DiT Flow)" : "🔒 LOCKED (Requires DiT/Flow)";
    fHeader.appendChild(fBadge);
    fCard.appendChild(fHeader);
    const fBody = document.createElement("div");
    if (!isFlowOrDit) fBody.className = "ssg-ghost-locked";

    // FlowMatch Shift Enable Checkbox + Slider (0.00 - 12.00)
    const fToggleRow = document.createElement("div");
    fToggleRow.className = "ssg-deck-row";
    fToggleRow.style.marginTop = "10px";
    fToggleRow.innerHTML = `
        <label>Enable FlowMatch Shift (preserves slider value when OFF):</label>
        <input type="checkbox" id="ssg_flowmatch_toggle" style="accent-color:${AW_EMERALD}; cursor:pointer;" ${ctx.state.flowmatch_shift_enabled ? "checked" : ""}>
    `;
    const fToggleEl = fToggleRow.querySelector("#ssg_flowmatch_toggle");
    fToggleEl.addEventListener("change", (e) => {
        ctx.state.flowmatch_shift_enabled = e.target.checked;
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    fBody.appendChild(fToggleRow);

    const fRow = document.createElement("div");
    fRow.className = "ssg-deck-row";
    fRow.style.marginTop = "8px";
    fRow.innerHTML = `<label>FlowMatch Shift (0.00 = Off | 3.0–6.0 DiT | 7.0–8.0 Video):</label>`;
    const fWrap = document.createElement("div");
    fWrap.className = "ssg-deck-slider-wrap";
    const fSlider = document.createElement("input");
    fSlider.type = "range";
    fSlider.min = "0.00";
    fSlider.max = "12.00";
    fSlider.step = "0.05";
    fSlider.value = Number(ctx.state.flowmatch_shift).toFixed(2);
    const fVal = document.createElement("span");
    fVal.className = "ssg-deck-slider-val";
    fVal.textContent = Number(ctx.state.flowmatch_shift).toFixed(2);
    fSlider.addEventListener("input", () => {
        ctx.state.flowmatch_shift = parseFloat(fSlider.value);
        fVal.textContent = ctx.state.flowmatch_shift.toFixed(2);
        if (ctx.state.flowmatch_shift > 0 && !ctx.state.flowmatch_shift_enabled) {
            ctx.state.flowmatch_shift_enabled = true;
            fToggleEl.checked = true;
        }
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(fVal, fSlider, (val) => {
        ctx.state.flowmatch_shift = Math.max(0.0, Math.min(12.0, val));
        fSlider.value = ctx.state.flowmatch_shift.toFixed(2);
        fVal.textContent = ctx.state.flowmatch_shift.toFixed(2);
        if (ctx.state.flowmatch_shift > 0 && !ctx.state.flowmatch_shift_enabled) {
            ctx.state.flowmatch_shift_enabled = true;
            fToggleEl.checked = true;
        }
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    fWrap.appendChild(fSlider);
    fWrap.appendChild(fVal);
    fRow.appendChild(fWrap);
    fBody.appendChild(fRow);

    // Embedded Guidance Enable Checkbox + Slider (FluxGuidance: 0.00 - 10.00)
    const gToggleRow = document.createElement("div");
    gToggleRow.className = "ssg-deck-row";
    gToggleRow.style.marginTop = "12px";
    gToggleRow.innerHTML = `
        <label>Enable Embedded Guidance / FluxGuidance (preserves slider value when OFF):</label>
        <input type="checkbox" id="ssg_emb_guidance_toggle" style="accent-color:${AW_EMERALD}; cursor:pointer;" ${ctx.state.embedded_guidance_enabled ? "checked" : ""}>
    `;
    const gToggleEl = gToggleRow.querySelector("#ssg_emb_guidance_toggle");
    gToggleEl.addEventListener("change", (e) => {
        ctx.state.embedded_guidance_enabled = e.target.checked;
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    fBody.appendChild(gToggleRow);

    const gRow = document.createElement("div");
    gRow.className = "ssg-deck-row";
    gRow.style.marginTop = "8px";
    gRow.innerHTML = `<label>Embedded Guidance / FluxGuidance (0.0 = Off | 3.5 Flux/Chroma):</label>`;
    const gWrap = document.createElement("div");
    gWrap.className = "ssg-deck-slider-wrap";
    const gSlider = document.createElement("input");
    gSlider.type = "range";
    gSlider.min = "0.00";
    gSlider.max = "10.00";
    gSlider.step = "0.10";
    gSlider.value = Number(ctx.state.embedded_guidance).toFixed(2);
    const gVal = document.createElement("span");
    gVal.className = "ssg-deck-slider-val";
    gVal.textContent = Number(ctx.state.embedded_guidance).toFixed(2);
    gSlider.addEventListener("input", () => {
        ctx.state.embedded_guidance = parseFloat(gSlider.value);
        gVal.textContent = ctx.state.embedded_guidance.toFixed(2);
        if (ctx.state.embedded_guidance > 0 && !ctx.state.embedded_guidance_enabled) {
            ctx.state.embedded_guidance_enabled = true;
            gToggleEl.checked = true;
        }
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(gVal, gSlider, (val) => {
        ctx.state.embedded_guidance = Math.max(0.0, Math.min(10.0, val));
        gSlider.value = ctx.state.embedded_guidance.toFixed(2);
        gVal.textContent = ctx.state.embedded_guidance.toFixed(2);
        if (ctx.state.embedded_guidance > 0 && !ctx.state.embedded_guidance_enabled) {
            ctx.state.embedded_guidance_enabled = true;
            gToggleEl.checked = true;
        }
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    gWrap.appendChild(gSlider);
    gWrap.appendChild(gVal);
    gRow.appendChild(gWrap);
    fBody.appendChild(gRow);

    fCard.appendChild(fBody);
    const fGuide = document.createElement("div");
    fGuide.className = "ssg-cockpit-guide-card";
    fGuide.innerHTML = `
        <b>FlowMatch Shift:</b> Controls how early vs. late sampling steps allocate detail (<code>0.00</code> = Off/Default, <b>3.0–6.0</b> for high-res image DiTs like Flux/SD3.5/Qwen, <b>7.0–8.0</b> for video models).<br>
        <b>Embedded Guidance (<code>FluxGuidance</code>):</b> Sets internal prompt adherence on distilled DiTs (<b>3.5</b> for Flux.1/Flux.2/Chroma while main <code>CFG</code> stays <code>1.0</code>).
    `;
    fCard.appendChild(fGuide);
    container.appendChild(fCard);
}
export function renderHmbBoostersTab(ctx, container) {
    const grid = document.createElement("div");
    grid.className = "ssg-hmb-card-grid";
    const highway = SSGBusEngine.getHighwaySignal(ctx.node);
    const spec = highway.spec || getTaxonomySpec(ctx.state.target_model);
    const isSingleCond = (spec.conditioning_mode === "single");

    // 1. PAG (PerturbedAttentionGuidance) Card
    const pagCard = document.createElement("div");
    pagCard.className = "ssg-deck-card";
    const pagHeader = document.createElement("div");
    pagHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const pagTitle = document.createElement("div");
    pagTitle.className = "ssg-deck-card-title";
    pagTitle.textContent = "PAG — PERTURBED ATTENTION GUIDANCE";
    pagHeader.appendChild(pagTitle);
    const pagBadge = document.createElement("span");
    const syncPagBadge = () => {
        const active = Boolean(ctx.state.pag_enabled) && Number(ctx.state.pag_scale) > 0;
        pagBadge.className = active ? "ssg-card-active-badge" : "ssg-card-lock-badge";
        pagBadge.textContent = active ? "ACTIVE" : "BYPASSED";
    };
    syncPagBadge();
    pagHeader.appendChild(pagBadge);
    pagCard.appendChild(pagHeader);

    const pagToggleRow = document.createElement("div");
    pagToggleRow.className = "ssg-deck-row";
    pagToggleRow.style.marginTop = "10px";
    pagToggleRow.innerHTML = `
        <label>Enable PAG (preserves slider value when OFF):</label>
        <input type="checkbox" id="ssg_pag_toggle" style="accent-color:${AW_EMERALD}; cursor:pointer;" ${ctx.state.pag_enabled ? "checked" : ""}>
    `;
    const pagToggleEl = pagToggleRow.querySelector("#ssg_pag_toggle");
    pagToggleEl.addEventListener("change", (e) => {
        ctx.state.pag_enabled = e.target.checked;
        syncPagBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    pagCard.appendChild(pagToggleRow);

    const pagRow = document.createElement("div");
    pagRow.className = "ssg-deck-row";
    pagRow.style.marginTop = "8px";
    pagRow.innerHTML = `<label>PAG Scale (0.00 = Off | 2.0–3.0 Structure/Prompt Rescue):</label>`;
    const pagWrap = document.createElement("div");
    pagWrap.className = "ssg-deck-slider-wrap";
    const pagSlider = document.createElement("input");
    pagSlider.type = "range";
    pagSlider.min = "0.00";
    pagSlider.max = "10.00";
    pagSlider.step = "0.10";
    pagSlider.value = Number(ctx.state.pag_scale).toFixed(2);
    const pagVal = document.createElement("span");
    pagVal.className = "ssg-deck-slider-val";
    pagVal.textContent = Number(ctx.state.pag_scale).toFixed(2);
    pagSlider.addEventListener("input", () => {
        ctx.state.pag_scale = parseFloat(pagSlider.value);
        pagVal.textContent = ctx.state.pag_scale.toFixed(2);
        if (ctx.state.pag_scale > 0 && !ctx.state.pag_enabled) {
            ctx.state.pag_enabled = true;
            pagToggleEl.checked = true;
        }
        syncPagBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    bindEditableSliderReadout(pagVal, pagSlider, (v) => {
        ctx.state.pag_scale = Math.max(0.0, Math.min(10.0, v));
        pagSlider.value = ctx.state.pag_scale.toFixed(2);
        pagVal.textContent = ctx.state.pag_scale.toFixed(2);
        if (ctx.state.pag_scale > 0 && !ctx.state.pag_enabled) {
            ctx.state.pag_enabled = true;
            pagToggleEl.checked = true;
        }
        syncPagBadge();
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    pagWrap.appendChild(pagSlider);
    pagWrap.appendChild(pagVal);
    pagRow.appendChild(pagWrap);
    pagCard.appendChild(pagRow);

    const pagGuide = document.createElement("div");
    pagGuide.className = "ssg-cockpit-guide-card";
    pagGuide.innerHTML = `
        <b>Native ComfyUI PAG Patcher:</b> Perturbs self-attention maps during sampling to sharpen anatomy, structural coherence, and prompt adherence on SDXL, Flux, and DiTs without extra checkpoints. Leave at <b>0.00</b> for zero overhead.
    `;
    pagCard.appendChild(pagGuide);
    grid.appendChild(pagCard);

    // 2. NAG (Normalized Attention Guidance) Card
    const nagCard = document.createElement("div");
    nagCard.className = "ssg-deck-card";
    const nagHeader = document.createElement("div");
    nagHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const nagTitle = document.createElement("div");
    nagTitle.className = "ssg-deck-card-title";
    nagTitle.textContent = "NAG — NORMALIZED ATTENTION GUIDANCE (DISTILLED NEGATIVE)";
    nagHeader.appendChild(nagTitle);
    const nagBadge = document.createElement("span");
    nagBadge.className = ctx.state.nag_enabled ? "ssg-card-active-badge" : "ssg-card-lock-badge";
    nagBadge.textContent = ctx.state.nag_enabled ? "ACTIVE (LIP SERVICE NEG UNLOCKED)" : (isSingleCond ? "READY (CFG=1.0 DiT)" : "OFF (DUAL CFG ACTIVE)");
    nagHeader.appendChild(nagBadge);
    nagCard.appendChild(nagHeader);

    const nagToggleRow = document.createElement("div");
    nagToggleRow.className = "ssg-deck-row";
    nagToggleRow.style.marginTop = "10px";
    nagToggleRow.innerHTML = `
        <label>Enable NAG Negative Conditioning on Distilled Models:</label>
        <input type="checkbox" id="ssg_nag_toggle" style="accent-color:${AW_EMERALD}; cursor:pointer;" ${ctx.state.nag_enabled ? "checked" : ""}>
    `;
    nagToggleRow.querySelector("#ssg_nag_toggle").addEventListener("change", (e) => {
        ctx.state.nag_enabled = e.target.checked;
        nagBadge.className = ctx.state.nag_enabled ? "ssg-card-active-badge" : "ssg-card-lock-badge";
        nagBadge.textContent = ctx.state.nag_enabled ? "ACTIVE (LIP SERVICE NEG UNLOCKED)" : (isSingleCond ? "READY (CFG=1.0 DiT)" : "OFF (DUAL CFG ACTIVE)");
        ctx.commitState();
        if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
    });
    nagCard.appendChild(nagToggleRow);

    const buildNagSlider = (labelText, key, minV, maxV, stepV, decimals) => {
        const r = document.createElement("div");
        r.className = "ssg-deck-row";
        r.style.marginTop = "8px";
        r.innerHTML = `<label>${labelText}:</label>`;
        const wrap = document.createElement("div");
        wrap.className = "ssg-deck-slider-wrap";
        const sl = document.createElement("input");
        sl.type = "range";
        sl.min = String(minV);
        sl.max = String(maxV);
        sl.step = String(stepV);
        sl.value = Number(ctx.state[key]).toFixed(decimals);
        const valEl = document.createElement("span");
        valEl.className = "ssg-deck-slider-val";
        valEl.textContent = Number(ctx.state[key]).toFixed(decimals);
        sl.addEventListener("input", () => {
            ctx.state[key] = parseFloat(sl.value);
            valEl.textContent = ctx.state[key].toFixed(decimals);
            ctx.commitState();
            if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
        });
        bindEditableSliderReadout(valEl, sl, (v) => {
            ctx.state[key] = Math.max(minV, Math.min(maxV, v));
            sl.value = ctx.state[key].toFixed(decimals);
            valEl.textContent = ctx.state[key].toFixed(decimals);
            ctx.commitState();
            if (typeof ctx.node.saveCheckpointMemory === "function") ctx.node.saveCheckpointMemory();
        });
        wrap.appendChild(sl);
        wrap.appendChild(valEl);
        r.appendChild(wrap);
        nagCard.appendChild(r);
    };

    buildNagSlider("NAG Scale (Negative Guidance Strength, default 5.0)", "nag_scale", 1.0, 15.0, 0.5, 1);
    buildNagSlider("NAG Alpha (Blending Factor, default 0.25)", "nag_alpha", 0.05, 1.0, 0.05, 2);
    buildNagSlider("NAG Tau (Normalization Clamp, default 2.5)", "nag_tau", 1.0, 5.0, 0.1, 1);

    const nagGuide = document.createElement("div");
    nagGuide.className = "ssg-cockpit-guide-card";
    nagGuide.innerHTML = `
        <b>Cross-Module Lip Service Reactivation:</b> Distilled CFG=1.0 models (Z-Image Turbo, Flux Schnell, Krea 2 Turbo, FLUX.2 Klein) normally suppress negative prompts. Enabling NAG automatically unlocks <b>Lip Service's negative prompt box</b> on this bus lane and applies normalized negative guidance without destabilizing CFG=1.0 distillation.
    `;
    nagCard.appendChild(nagGuide);
    grid.appendChild(nagCard);
    container.appendChild(grid);
}
export function renderHmbVaeSafetyTab(ctx, container, addTopMargin = false) {
    const card = document.createElement("div");
    card.className = "ssg-deck-card";
    if (addTopMargin) card.style.marginTop = "12px";
    const title = document.createElement("div");
    title.className = "ssg-deck-card-title";
    title.textContent = "TILED VAE DECODING & MEMORY MANAGEMENT";
    card.appendChild(title);
    const tRow = document.createElement("div");
    tRow.className = "ssg-deck-row";
    tRow.style.marginTop = "8px";
    tRow.innerHTML = `
        <label>Automatic Tiled VAE Decoding (OOM Fallback):</label>
        <input type="checkbox" id="ssg_tiled_vae_toggle" style="accent-color:${AW_BLUE}; cursor:pointer;" ${ctx.state.tiled_vae ? "checked" : ""}>
    `;
    tRow.querySelector("#ssg_tiled_vae_toggle").addEventListener("change", (e) => {
        ctx.state.tiled_vae = e.target.checked;
        ctx.commitState();
    });
    card.appendChild(tRow);
    const sizeRow = document.createElement("div");
    sizeRow.className = "ssg-deck-row";
    sizeRow.style.marginTop = "10px";
    sizeRow.innerHTML = `<label>Tile Dimension (Pixels):</label>`;
    const sizeWrap = document.createElement("div");
    sizeWrap.className = "ssg-deck-slider-wrap";
    const sizeSlider = document.createElement("input");
    sizeSlider.type = "range";
    sizeSlider.min = "256";
    sizeSlider.max = "2048";
    sizeSlider.step = "64";
    sizeSlider.value = String(ctx.state.tile_size);
    const sizeVal = document.createElement("span");
    sizeVal.className = "ssg-deck-slider-val";
    sizeVal.textContent = String(ctx.state.tile_size);
    sizeSlider.addEventListener("input", () => {
        ctx.state.tile_size = parseInt(sizeSlider.value, 10);
        sizeVal.textContent = String(ctx.state.tile_size);
        ctx.commitState();
    });
    bindEditableSliderReadout(sizeVal, sizeSlider, (v) => {
        const clamped = Math.max(256, Math.min(2048, Math.round(v / 64) * 64));
        ctx.state.tile_size = clamped;
        sizeSlider.value = String(clamped);
        sizeVal.textContent = String(clamped);
        ctx.commitState();
    });
    sizeWrap.appendChild(sizeSlider);
    sizeWrap.appendChild(sizeVal);
    sizeRow.appendChild(sizeWrap);
    card.appendChild(sizeRow);

    // Hidden batch_size node widget control (keeps node face clean & preserves widgets_values index)
    const batchW = ctx.node.widgets?.find(w => w.name === "batch_size");
    const currentBatch = Math.max(1, Math.min(4096, parseInt(batchW?.value, 10) || 1));
    const batchRow = document.createElement("div");
    batchRow.className = "ssg-deck-row";
    batchRow.style.marginTop = "6px";
    batchRow.innerHTML = `<label>Batch Size (Latent Count, 1–4096):</label>`;
    const stepper = document.createElement("div");
    stepper.className = "ssg-hmb-stepper";
    const decBtn = document.createElement("button");
    decBtn.type = "button";
    decBtn.className = "ssg-hmb-stepper-btn";
    decBtn.textContent = "−";
    decBtn.title = "Decrease batch size";
    const batchInput = document.createElement("input");
    batchInput.type = "number";
    batchInput.id = "ssg_hmb_batch_size_input";
    batchInput.className = "ssg-hmb-stepper-input";
    batchInput.min = "1";
    batchInput.max = "4096";
    batchInput.step = "1";
    batchInput.value = String(currentBatch);
    batchInput.title = "Module-level batch size (synced directly to hidden batch_size widget)";
    const incBtn = document.createElement("button");
    incBtn.type = "button";
    incBtn.className = "ssg-hmb-stepper-btn";
    incBtn.textContent = "+";
    incBtn.title = "Increase batch size";
    const applyBatchSize = (rawVal) => {
        const parsed = parseInt(rawVal, 10);
        const nextVal = Number.isFinite(parsed) ? Math.max(1, Math.min(4096, parsed)) : 1;
        batchInput.value = String(nextVal);
        const targetW = ctx.node.widgets?.find(w => w.name === "batch_size");
        if (targetW) {
            const prevVal = targetW.value;
            if (typeof targetW.setValue === "function") {
                targetW.setValue(nextVal, { node: ctx.node, canvas: ctx.app?.canvas });
            } else {
                targetW.value = nextVal;
                ctx.node.onWidgetChanged?.(targetW.name, nextVal, prevVal, targetW);
            }
            if (typeof targetW.callback === "function") {
                targetW.callback(nextVal);
            }
        }
        ctx.commitState();
        ctx.node.setDirtyCanvas?.(true, true);
    };
    ["pointerdown", "pointerup", "mousedown", "mouseup", "click", "keydown"].forEach(evt => {
        stepper.addEventListener(evt, (e) => e.stopPropagation());
    });
    decBtn.addEventListener("click", () => applyBatchSize((parseInt(batchInput.value, 10) || 1) - 1));
    incBtn.addEventListener("click", () => applyBatchSize((parseInt(batchInput.value, 10) || 1) + 1));
    batchInput.addEventListener("change", () => applyBatchSize(batchInput.value));
    stepper.appendChild(decBtn);
    stepper.appendChild(batchInput);
    stepper.appendChild(incBtn);
    batchRow.appendChild(stepper);
    card.appendChild(batchRow);

    const guide = document.createElement("div");
    guide.className = "ssg-cockpit-guide-card";
    guide.innerHTML = `
        <b>Decoupled Output Safety:</b><br>
        When a VAE is linked to the paired Smart Socket, latents are decoded directly. Tiled decoding divides large latents into manageable chunks to prevent CUDA out-of-memory crashes on high-resolution renders or larger batches.
    `;
    card.appendChild(guide);
    container.appendChild(card);
}
export function renderHmbGuideTab(ctx, container) {
    const grid = document.createElement("div");
    grid.className = "ssg-hmb-card-grid";

    const controls = document.createElement("div");
    controls.className = "ssg-deck-card ssg-hmb-card-row-span-2";

    const title = document.createElement("div");
    title.className = "ssg-deck-card-title";
    title.textContent = "SILHOUETTE MASKING CONTROLS";
    controls.appendChild(title);

    // Regional Routing Engine Selector
    const routingRow = document.createElement("div");
    routingRow.className = "ssg-deck-row";
    routingRow.style.marginTop = "8px";
    routingRow.innerHTML = `<label>Regional Routing Engine:</label>`;
    const routingSelect = document.createElement("select");
    routingSelect.className = "ssg-deck-input-text";
    routingSelect.innerHTML = `
        <option value="AUTO">AUTO (Matrix Default — Single-Pass / Auto V8)</option>
        <option value="FORCE_V8">FORCE_V8 (Multi-Pass Silhouette / Footprint Inpaint)</option>
        <option value="FAST_SINGLE">FAST_SINGLE (Force Single-Pass Only)</option>
    `;
    ["mousedown", "mouseup", "click", "pointerdown", "pointerup"].forEach(evt => {
        routingSelect.addEventListener(evt, e => e.stopPropagation());
    });
    routingSelect.value = ctx.state.v8_routing_mode || "AUTO";
    routingSelect.addEventListener("change", (e) => {
        ctx.state.v8_routing_mode = e.target.value;
        ctx.commitState();
        if (typeof ctx.node.updateStatusBanner === "function") {
            ctx.node.updateStatusBanner();
        }
    });
    routingRow.appendChild(routingSelect);
    controls.appendChild(routingRow);

    // Mode Toggle
    const modeRow = document.createElement("div");
    modeRow.className = "ssg-deck-row";
    modeRow.style.marginTop = "8px";
    modeRow.innerHTML = `<label>Masking Engine (Auto = YOLO Silhouettes):</label>`;
    const modeSelect = document.createElement("select");
    modeSelect.className = "ssg-deck-input-text";
    modeSelect.innerHTML = `
        <option value="AUTO">AUTO (YOLO Silhouette / Fallback to Box)</option>
        <option value="BOX_ONLY">BOX ONLY (Classic Feathered Bounding Box)</option>
    `;
    modeSelect.value = ctx.state.segmentation_mode || "AUTO";
    modeSelect.addEventListener("change", (e) => {
        ctx.state.segmentation_mode = e.target.value;
        ctx.commitState();
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
    });
    modeRow.appendChild(modeSelect);
    controls.appendChild(modeRow);

    // YOLO Model Toggle (Dynamic Local Discovery with Event Trap)
    const yoloRow = document.createElement("div");
    yoloRow.className = "ssg-deck-row";
    yoloRow.style.marginTop = "10px";
    yoloRow.innerHTML = `<label>Segmentation Model Checkpoint:</label>`;
    const yoloSelect = document.createElement("select");
    yoloSelect.className = "ssg-deck-input-text";

    // Prevent LiteGraph canvas from intercepting click and stealing focus
    ["mousedown", "mouseup", "click", "pointerdown", "pointerup"].forEach(evt => {
        yoloSelect.addEventListener(evt, e => e.stopPropagation());
    });

    const populateOptions = (models) => {
        yoloSelect.innerHTML = "";
        let matched = false;
        models.forEach(m => {
            const opt = document.createElement("option");
            opt.value = m;
            opt.textContent = m;
            if (m === ctx.state.yolo_model) {
                opt.selected = true;
                matched = true;
            }
            yoloSelect.appendChild(opt);
        });
        // If current setting is invalid/unmatched, default to yolov8x or person_yolov8m
        if (!matched && models.length > 0) {
            const preferred = models.find(m => m.includes("yolov8x") || m.includes("person") || m.includes("yolov8m")) || models[0];
            yoloSelect.value = preferred;
            ctx.state.yolo_model = preferred;
            ctx.commitState(true);
        }
    };

    if (ctx._cachedYoloModels && ctx._cachedYoloModels.length > 0) {
        populateOptions(ctx._cachedYoloModels);
    } else {
        yoloSelect.innerHTML = "";
        const fallbackOpt = document.createElement("option");
        fallbackOpt.value = ctx.state.yolo_model || "yolov8m-seg.pt";
        fallbackOpt.textContent = ctx.state.yolo_model || "Loading models...";
        yoloSelect.appendChild(fallbackOpt);
        fetch("/ssg/models/yolo_seg")
            .then(r => r.json())
            .then(data => {
                if (data?.models?.length > 0) {
                    ctx._cachedYoloModels = data.models;
                    populateOptions(data.models);
                }
            })
            .catch(err => console.warn("[SSG HMB] YOLO model list fetch deferred:", err));
    }

    yoloSelect.addEventListener("change", (e) => {
        ctx.state.yolo_model = e.target.value;
        ctx.commitState(true); // Silent save: do not trigger reactive bus redraw loop
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
    });
    yoloRow.appendChild(yoloSelect);
    controls.appendChild(yoloRow);

    // Dilation Slider
    const dRow = document.createElement("div");
    dRow.className = "ssg-deck-row";
    dRow.style.marginTop = "10px";
    dRow.innerHTML = `<label>Silhouette Dilation (Expand contour):</label>`;
    const dWrap = document.createElement("div");
    dWrap.className = "ssg-deck-slider-wrap";
    const dSlider = document.createElement("input");
    dSlider.type = "range";
    dSlider.min = "0"; dSlider.max = "32"; dSlider.step = "1";
    dSlider.value = String(ctx.state.seg_dilation);
    const dVal = document.createElement("span");
    dVal.className = "ssg-deck-slider-val";
    dVal.textContent = String(ctx.state.seg_dilation);
    dSlider.addEventListener("input", () => {
        ctx.state.seg_dilation = parseInt(dSlider.value, 10);
        dVal.textContent = String(ctx.state.seg_dilation);
        ctx.commitState();
    });
    bindEditableSliderReadout(dVal, dSlider, (v) => {
        const clamped = Math.max(0, Math.min(32, Math.round(v)));
        ctx.state.seg_dilation = clamped;
        dSlider.value = String(clamped);
        dVal.textContent = String(clamped);
        ctx.commitState();
    });
    dWrap.appendChild(dSlider);
    dWrap.appendChild(dVal);
    dRow.appendChild(dWrap);
    controls.appendChild(dRow);

    // Feather Slider
    const fRow = document.createElement("div");
    fRow.className = "ssg-deck-row";
    fRow.style.marginTop = "10px";
    fRow.innerHTML = `<label>Silhouette Feather (Soften edges):</label>`;
    const fWrap = document.createElement("div");
    fWrap.className = "ssg-deck-slider-wrap";
    const fSlider = document.createElement("input");
    fSlider.type = "range";
    fSlider.min = "0"; fSlider.max = "32"; fSlider.step = "1";
    fSlider.value = String(ctx.state.seg_feather);
    const fVal = document.createElement("span");
    fVal.className = "ssg-deck-slider-val";
    fVal.textContent = String(ctx.state.seg_feather);
    fSlider.addEventListener("input", () => {
        ctx.state.seg_feather = parseInt(fSlider.value, 10);
        fVal.textContent = String(ctx.state.seg_feather);
        ctx.commitState(true);
    });
    bindEditableSliderReadout(fVal, fSlider, (v) => {
        const clamped = Math.max(0, Math.min(32, Math.round(v)));
        ctx.state.seg_feather = clamped;
        fSlider.value = String(clamped);
        fVal.textContent = String(clamped);
        ctx.commitState(true);
    });
    fWrap.appendChild(fSlider);
    fWrap.appendChild(fVal);
    fRow.appendChild(fWrap);
    controls.appendChild(fRow);

    // Regional Inpaint Denoise Slider
    const regRow = document.createElement("div");
    regRow.className = "ssg-deck-row";
    regRow.style.marginTop = "10px";
    regRow.innerHTML = `<label>Regional Character Denoise (LoRA Sculpting):</label>`;
    const regWrap = document.createElement("div");
    regWrap.className = "ssg-deck-slider-wrap";
    const regSlider = document.createElement("input");
    regSlider.type = "range";
    regSlider.min = "0.40"; regSlider.max = "1.00"; regSlider.step = "0.01";
    regSlider.value = Number(ctx.state.regional_denoise).toFixed(2);
    const regVal = document.createElement("span");
    regVal.className = "ssg-deck-slider-val";
    regVal.textContent = Number(ctx.state.regional_denoise).toFixed(2);
    regSlider.addEventListener("input", () => {
        ctx.state.regional_denoise = parseFloat(regSlider.value);
        regVal.textContent = ctx.state.regional_denoise.toFixed(2);
        ctx.commitState(true);
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
        if (ctx.isRegionalCanvasActive?.() && typeof ctx.node.saveCheckpointMemory === "function") {
            ctx.node.saveCheckpointMemory();
        }
    });
    bindEditableSliderReadout(regVal, regSlider, (v) => {
        const clamped = Math.max(0.40, Math.min(1.00, v));
        ctx.state.regional_denoise = clamped;
        regSlider.value = clamped.toFixed(2);
        regVal.textContent = clamped.toFixed(2);
        ctx.commitState(true);
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
        if (ctx.isRegionalCanvasActive?.() && typeof ctx.node.saveCheckpointMemory === "function") {
            ctx.node.saveCheckpointMemory();
        }
    });
    regWrap.appendChild(regSlider);
    regWrap.appendChild(regVal);
    regRow.appendChild(regWrap);
    controls.appendChild(regRow);

    // Whole-Canvas Seam Polish Controls
    const seamRow = document.createElement("div");
    seamRow.className = "ssg-deck-row";
    seamRow.style.marginTop = "10px";
    seamRow.innerHTML = `
    <label>Enable Seam Polish Pass (Pristine Base Model):</label>
    <input type="checkbox" id="ssg_seam_blend_toggle" style="accent-color:${AW_BLUE}; cursor:pointer;" ${ctx.state.enable_seam_blend ? "checked" : ""}>
`;
    seamRow.querySelector("#ssg_seam_blend_toggle").addEventListener("change", (e) => {
        ctx.state.enable_seam_blend = e.target.checked;
        ctx.commitState(true);
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
    });
    controls.appendChild(seamRow);

    const blendRow = document.createElement("div");
    blendRow.className = "ssg-deck-row";
    blendRow.style.marginTop = "8px";
    blendRow.innerHTML = `<label>Seam Polish Denoise (0.15 - 0.25):</label>`;
    const blendWrap = document.createElement("div");
    blendWrap.className = "ssg-deck-slider-wrap";
    const blendSlider = document.createElement("input");
    blendSlider.type = "range";
    blendSlider.min = "0.05"; blendSlider.max = "0.40"; blendSlider.step = "0.01";
    blendSlider.value = Number(ctx.state.blend_denoise).toFixed(2);
    const blendVal = document.createElement("span");
    blendVal.className = "ssg-deck-slider-val";
    blendVal.textContent = Number(ctx.state.blend_denoise).toFixed(2);
    blendSlider.addEventListener("input", () => {
        ctx.state.blend_denoise = parseFloat(blendSlider.value);
        blendVal.textContent = ctx.state.blend_denoise.toFixed(2);
        ctx.commitState(true);
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
    });
    bindEditableSliderReadout(blendVal, blendSlider, (v) => {
        const clamped = Math.max(0.05, Math.min(0.40, v));
        ctx.state.blend_denoise = clamped;
        blendSlider.value = clamped.toFixed(2);
        blendVal.textContent = clamped.toFixed(2);
        ctx.commitState(true);
        ctx.node._ssgUserEditedDefaults = true;
        ctx.saveModuleDefaults();
    });
    blendWrap.appendChild(blendSlider);
    blendWrap.appendChild(blendVal);
    blendRow.appendChild(blendWrap);
    controls.appendChild(blendRow);

    grid.appendChild(controls);

    // Persistent Module Defaults Card (V8 / Pipeline Settings)
    const defCard = document.createElement("div");
    defCard.className = "ssg-deck-card";
    const defHeader = document.createElement("div");
    defHeader.className = "ssg-deck-row ssg-hmb-card-header-row";
    const defTitle = document.createElement("div");
    defTitle.className = "ssg-deck-card-title";
    defTitle.textContent = "🧭 PERSISTENT MODULE DEFAULTS";
    defHeader.appendChild(defTitle);

    const clearDefBtn = document.createElement("button");
    clearDefBtn.className = "ssg-hmb-clear-defaults-btn";
    clearDefBtn.textContent = "↺ Clear Saved Defaults";
    clearDefBtn.style.cssText = "background: rgba(245, 158, 11, 0.15); border: 1px solid #F59E0B; color: #FBBF24; font-family: monospace; font-size: 9.5px; font-weight: 700; padding: 3px 8px; border-radius: 4px; cursor: pointer; flex-shrink: 0; white-space: nowrap;";
    clearDefBtn.addEventListener("click", async () => {
        clearDefBtn.disabled = true;
        try {
            await fetch("/ssg/telemetry/module_defaults/clear", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ module: "hold_my_beer" })
            });
        } catch (_) {}
        ctx.node._ssgHydratingDefaults = true;
        try {
            Object.assign(ctx.state, ctx.persistentDefaults || {});
            ctx.commitState(true);
        } finally {
            ctx.node._ssgHydratingDefaults = false;
        }
        renderHmbActiveTabContent(ctx, container);
        const refreshedBtn = container.querySelector(".ssg-hmb-clear-defaults-btn");
        if (refreshedBtn) {
            refreshedBtn.textContent = "✔ Defaults Cleared";
            refreshedBtn.style.borderColor = AW_EMERALD;
            refreshedBtn.style.color = AW_EMERALD;
            setTimeout(() => {
                refreshedBtn.textContent = "↺ Clear Saved Defaults";
                refreshedBtn.style.borderColor = "#F59E0B";
                refreshedBtn.style.color = "#FBBF24";
            }, 1800);
        }
    });
    defHeader.appendChild(clearDefBtn);
    defCard.appendChild(defHeader);

    const defBody = document.createElement("div");
    defBody.style.cssText = `font-size: 10.5px; color: ${AW_TEXT_MUTED}; line-height: 1.42;`;
    defBody.innerHTML = `
        Your adjusted V8 segmentation detector (<code>yolo_model</code>), <code>segmentation_mode</code>, <code>enable_seam_blend</code>, and <code>blend_denoise</code> settings are saved automatically in <code>user/ssg_suite/telemetry/module_defaults.json</code> and carried forward as defaults into new workflows.
    `;
    defCard.appendChild(defBody);
    const defScopeHint = document.createElement("div");
    defScopeHint.style.cssText = "font-size: 9.5px; color: #64748B; line-height: 1.35; margin-top: 2px;";
    defScopeHint.textContent = "Note: Global and Regional canvas settings are saved separately.";
    defCard.appendChild(defScopeHint);
    grid.appendChild(defCard);

    const guideHost = document.createElement("div");
    guideHost.innerHTML = `
        <div class="ssg-deck-card">
            <div class="ssg-deck-card-title">⚡ V8 MULTI-PASS ENGINE: SILHOUETTE MASKING PIPELINE</div>
            <div style="font-size: 10.5px; color: ${AW_TEXT_MUTED}; line-height: 1.42;">
                Traditional regional bounding boxes inpaint rectangular zones, re-sampling background textures with character LoRA weights and causing visible seams. 
                The <b>SSG V8 Engine</b> decodes the Pass 0 composition, runs person segmentation, and extracts <b>exact anatomical silhouettes</b> for isolated character passes.
            </div>
            <div style="background: #080A0E; border: 1px solid #1E2633; border-radius: 4px; padding: 8px; font-family: monospace; font-size: 9.5px; color: #00E5FF; margin-top: auto;">
                Pass 0 (Base Poses &amp; Env) ➔ YOLO-Seg Silhouette ➔ Z-Index LoRA Sculpting ➔ 0.22 Seam Polish
            </div>
        </div>

        <div class="ssg-deck-card">
            <div class="ssg-deck-card-title">📂 REQUIRED MODEL WEIGHTS &amp; DIRECTORY PATHS</div>
            <div style="font-size: 10.5px; color: ${AW_TEXT_MUTED}; line-height: 1.42;">Place your YOLO segmentation model checkpoint into either of the following folders:</div>
            <div class="ssg-guide-code">ComfyUI/models/ultralytics/segm/</div>
            <div class="ssg-guide-code">ComfyUI/models/yolo/</div>
            <div style="margin-top: auto; font-size: 9.5px; color: #64748B;">
                * Auto-discovers and binds on startup; falls back to feathered bounding boxes if missing.
            </div>
        </div>

        <div class="ssg-deck-card">
            <div class="ssg-deck-card-title">🎯 MODEL TIER ROSTER &amp; OPTIONS</div>
            <table style="width: 100%; border-collapse: collapse; font-size: 10px; font-family: monospace;">
                <tr style="border-bottom: 1px solid #1E2633; color: #FFFFFF;">
                    <th style="text-align: left; padding: 3px 4px;">Model Checkpoint</th>
                    <th style="text-align: left; padding: 3px 4px;">Profile</th>
                    <th style="text-align: left; padding: 3px 4px;">Speed / VRAM</th>
                </tr>
                <tr style="border-bottom: 1px solid #1E2633;">
                    <td style="padding: 3px 4px; color: #00FF66; font-weight: bold;">yolov8m-seg.pt</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">Balanced (Standard)</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">~18ms | Low</td>
                </tr>
                <tr style="border-bottom: 1px solid #1E2633;">
                    <td style="padding: 3px 4px; color: #00E5FF; font-weight: bold;">yolov8x-seg.pt</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">Ultra-Precision</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">~26ms | Mod</td>
                </tr>
                <tr>
                    <td style="padding: 3px 4px; color: #F59E0B; font-weight: bold;">yolov8n-seg.pt</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">Nano / High Speed</td>
                    <td style="padding: 3px 4px; color: #94A3B8;">~8ms | Min</td>
                </tr>
            </table>
            <div style="margin-top: auto; font-size: 10px; color: #94A3B8;">
                Weights: <a class="ssg-guide-link" href="https://github.com/ultralytics/assets/releases" target="_blank">Ultralytics GitHub Releases</a>
            </div>
        </div>
    `;
    while (guideHost.firstElementChild) {
        grid.appendChild(guideHost.firstElementChild);
    }
    container.appendChild(grid);
}
