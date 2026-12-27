// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_token_telemetry_engine.js
// Status: Standalone Modular Engine, Architecture-Aware Chunk Physics, Scope-Aware (Global vs Regional), Traffic-Light Telemetry & Tooltip Popups
// ==========================================================================

import { isDitArchitecture, normalizeArchitectureKey, ARCH_KEYS } from "./ssg_module_telemetry.js";
import { AW_EMERALD, AW_BLUE } from "./ssg_chassis_factory.js";

export const TOKEN_ZONES = {
    SAFE: "SAFE",
    MOD: "MOD",
    HIGH: "HIGH",
    RISK: "RISK"
};

export const TOKEN_LIMITS = {
    // CLIP Hardware Boundaries (SD1.5, SDXL, Pony, Illustrious)
    CLIP: {
        CHUNK_SIZE: 75,
        REGIONAL: {
            GREEN_MAX: 75,      // 100% full spatial attention (Chunk 1)
            AMBER_MAX: 150,     // Chunk 2 (attenuation warning)
            RED_OVERLOAD: 151   // Chunk 3+ (severe concept bleed / truncation)
        },
        GLOBAL: {
            GREEN_MAX: 150,     // Box 0 tolerates 2 full chunks
            AMBER_MAX: 225,     // Chunk 3 warning
            RED_OVERLOAD: 226   // Bloat / truncation risk
        },
        COMBINED: {
            GREEN_MAX: 225,     // Combined Global + Active Regions safe ceiling
            AMBER_MAX: 300,     // Attention-dilution warning zone
            RED_OVERLOAD: 301   // Severe attention dilution / truncation overload
        }
    },
    // Modern DiT / Large-Context Windows (Flux, Krea, Qwen, SD3.5, MMDiT)
    DIT: {
        NATIVE_MAX: 256,        // Standard native T5 / DiT sequence length
        EXTENDED_MAX: 512,      // 512-pad context window
        CRITICAL_MAX: 513,      // Critical buffer overflow
        COMBINED: {
            GREEN_MAX: 256,     // Native green ceiling
            AMBER_MAX: 512,     // Sequence-crowding warning (tail-end Box 3/4 dropout risk on distilled/turbo)
            RED_OVERLOAD: 513   // Overflow past 512t window
        }
    }
};

/**
 * Resolve effective canonical architecture key & estimation dialect.
 * Handles AUTO pass-through so modelFamily determines DiT vs UNet/CLIP accurately.
 */
export function resolveEffectiveArchAndDialect(modelFamily = "SDXL", archKey = null, dialect = "AUTO") {
    const rawArch = (typeof archKey === "string" && archKey.trim() && archKey.trim().toUpperCase() !== "AUTO")
        ? archKey.trim()
        : "";
    const rawDialect = (typeof dialect === "string" && dialect.trim() && dialect.trim().toUpperCase() !== "AUTO")
        ? dialect.trim()
        : "";

    const mapLabelToArch = (val) => {
        if (!val) return null;
        const low = String(val).toLowerCase();
        if (low.includes("natural") || low.includes("dit")) return ARCH_KEYS.DIT_NATURAL;
        if (low.includes("pony") || low.includes("score")) return ARCH_KEYS.PONY_SCORE;
        if (low.includes("booru") || low.includes("danbooru") || low.includes("illustrious") || low.includes("noob")) return ARCH_KEYS.BOORU_ANIME;
        if (low.includes("standard")) return ARCH_KEYS.STANDARD_DIFFUSION;
        return normalizeArchitectureKey(val);
    };

    const familyArch = normalizeArchitectureKey(modelFamily || "SDXL");
    const archFromParam = rawArch ? mapLabelToArch(rawArch) : null;
    const dialectArch = rawDialect ? mapLabelToArch(rawDialect) : null;

    const effectiveArch = (familyArch && familyArch !== "AUTO")
        ? (archFromParam && archFromParam !== "AUTO" && rawArch !== rawDialect ? archFromParam : familyArch)
        : (archFromParam || dialectArch || ARCH_KEYS.STANDARD_DIFFUSION);

    const isDit = isDitArchitecture(effectiveArch) || (
        !modelFamily && isDitArchitecture(dialectArch || ARCH_KEYS.STANDARD_DIFFUSION)
    );
    const effectiveDialect = dialectArch || effectiveArch;
    return { effectiveArch, effectiveDialect, isDit };
}

/**
 * Universal Token Estimation Engine
 * Accurately estimates token weight based on prompt dialect & formatting
 */
export function estimateTokenCount(text = "", dialect = "AUTO") {
    if (!text || typeof text !== "string") return 0;
    const clean = text.trim();
    if (!clean) return 0;

    const dialectLow = String(dialect || "AUTO").toLowerCase();
    const isTagDialect = (
        dialect === ARCH_KEYS.BOORU_ANIME ||
        dialect === ARCH_KEYS.PONY_SCORE ||
        dialectLow.includes("booru") ||
        dialectLow.includes("pony") ||
        dialectLow.includes("score") ||
        (clean.includes(",") && !clean.includes("."))
    );

    // Tag / Booru comma-delimited stacks (Illustrious, Pony, Danbooru)
    if (isTagDialect) {
        const rawTags = clean.split(",").map(t => t.trim()).filter(Boolean);
        let tokens = 0;
        for (const tag of rawTags) {
            const words = tag.split(/\s+/).length;
            tokens += Math.max(1, Math.ceil(words * 1.25)) + 1;
        }
        return tokens;
    }

    // Natural Language Prose / Standard Prompting
    const words = clean.split(/\s+/).filter(Boolean);
    return Math.ceil(words.length * 1.33);
}

/**
 * Evaluate Combined Sequence Token Budget (Global + Active Regional Boxes)
 * against the active model architecture's total sequence window.
 */
export function evaluateCombinedTokenBudget({
    globalText = "",
    regionalTexts = [],
    modelFamily = "SDXL",
    archKey = null,
    dialect = "AUTO"
} = {}) {
    const { effectiveArch, effectiveDialect, isDit } = resolveEffectiveArchAndDialect(modelFamily, archKey, dialect);

    const globalTokens = estimateTokenCount(globalText, effectiveDialect);
    const boxTokenCounts = (Array.isArray(regionalTexts) ? regionalTexts : []).map(entry => {
        const txt = (typeof entry === "string") ? entry : (entry?.text || "");
        return estimateTokenCount(txt, effectiveDialect);
    });
    const regionalTokens = boxTokenCounts.reduce((acc, v) => acc + v, 0);
    const totalTokens = globalTokens + regionalTokens;
    const boxCount = boxTokenCounts.length;

    const limits = isDit ? TOKEN_LIMITS.DIT.COMBINED : TOKEN_LIMITS.CLIP.COMBINED;
    const greenMax = limits.GREEN_MAX;
    const amberMax = limits.AMBER_MAX;

    let zone = TOKEN_ZONES.SAFE;
    let color = AW_EMERALD;
    let statusTag = isDit ? "NATIVE" : "SAFE";
    let warningText = "";
    let tooltipText = "";

    if (isDit) {
        if (totalTokens <= greenMax) {
            zone = TOKEN_ZONES.SAFE;
            color = AW_EMERALD;
            statusTag = "NATIVE";
            tooltipText = `DiT Combined Sequence: ${totalTokens}/${greenMax}t native ceiling (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). Full attention across all boxes.`;
        } else if (totalTokens <= amberMax) {
            zone = TOKEN_ZONES.MOD;
            color = "#F59E0B";
            statusTag = "CROWDING";
            warningText = "Sequence crowding (257–512t): tail-end boxes (Box 3/4+) risk feature dropout on distilled/turbo schedules.";
            tooltipText = `DiT Combined Sequence: ${totalTokens}/${amberMax}t crowding zone (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). Tail-end regional boxes (Box 3/4) risk feature dropout on distilled/turbo schedules.`;
        } else {
            zone = TOKEN_ZONES.RISK;
            color = "#EF4444";
            statusTag = "OVERFLOW";
            warningText = `Combined sequence overflow (${totalTokens}t > ${amberMax}t): trim Global or regional prompts to prevent tail truncation.`;
            tooltipText = `DiT Combined Sequence: ${totalTokens}t exceeds ${amberMax}t window (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). Severe tail-box truncation risk.`;
        }
    } else {
        if (totalTokens <= greenMax) {
            zone = TOKEN_ZONES.SAFE;
            color = AW_EMERALD;
            statusTag = "SAFE";
            tooltipText = `CLIP Combined Budget: ${totalTokens}/${greenMax}t safe ceiling (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). Balanced spatial attention.`;
        } else if (totalTokens <= amberMax) {
            zone = TOKEN_ZONES.MOD;
            color = "#F59E0B";
            statusTag = "DILUTION";
            warningText = "Attention dilution (226–300t): dense regional conditioning may soften subject details across CLIP chunks.";
            tooltipText = `CLIP Combined Budget: ${totalTokens}/${amberMax}t attention-dilution warning (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). Consider tightening secondary tags.`;
        } else {
            zone = TOKEN_ZONES.RISK;
            color = "#EF4444";
            statusTag = "OVERLOAD";
            warningText = `CLIP overload (${totalTokens}t > ${amberMax}t): high attention dilution & concept bleed risk across regions.`;
            tooltipText = `CLIP Combined Budget: ${totalTokens}t exceeds ${amberMax}t limit (Global ${globalTokens}t + ${boxCount} Region${boxCount === 1 ? "" : "s"} ${regionalTokens}t). High concept bleed & truncation risk.`;
        }
    }

    const trackMax = amberMax;
    const pct = totalTokens === 0 ? 0 : Math.min(100, Math.max(3, Math.round((totalTokens / trackMax) * 100)));

    return {
        totalTokens,
        globalTokens,
        regionalTokens,
        boxTokenCounts,
        boxCount,
        isDit,
        effectiveArch,
        effectiveDialect,
        greenMax,
        amberMax,
        pct,
        zone,
        color,
        statusTag,
        warningText,
        tooltipText
    };
}

/**
 * Standalone UI Component: SSGTokenHealthMeter
 */
export class SSGTokenHealthMeter {
    constructor(options = {}) {
        this.label = options.label || "TOKENS";
        this.scope = options.scope || "regional"; // "regional" | "global" | "combined"
        this.compact = Boolean(options.compact);
        this.mountPoint = options.mountPoint || null;
        this.onWarning = options.onWarning || null;

        this.currentTokens = 0;
        this.currentArch = ARCH_KEYS.STANDARD_DIFFUSION;
        this.isDit = false;
        this.lastCombinedReport = null;

        this.dom = {
            wrapper: null,
            head: null,
            labelEl: null,
            readoutEl: null,
            bar: null,
            fill: null,
            ticksWrap: null,
            noticeEl: null,
            tooltip: null
        };

        this._initDOM();
        if (this.mountPoint) {
            this.mountPoint.appendChild(this.dom.wrapper);
        }
    }

    _initDOM() {
        const wrap = document.createElement("div");
        wrap.className = this.compact ? "ssg-token-meter-instance ssg-token-meter-compact" : "ssg-token-meter-instance";
        wrap.style.cssText = this.compact
            ? "display: flex; flex-direction: row; align-items: center; gap: 8px; width: 100%; height: 22px; min-height: 22px; max-height: 22px; position: relative; margin-top: 0; user-select: none; box-sizing: border-box;"
            : "display: flex; flex-direction: column; gap: 3px; width: 100%; position: relative; margin-top: 2px; user-select: none;";

        // Header Row
        const head = document.createElement("div");
        head.style.cssText = "display: flex; justify-content: space-between; align-items: center; font-size: 8.5px; font-family: monospace; font-weight: bold;";

        const labelEl = document.createElement("span");
        labelEl.style.cssText = this.compact
            ? "color: #94A3B8; font-size: 8.5px; font-family: monospace; font-weight: bold; white-space: nowrap; flex-shrink: 0;"
            : "color: #94A3B8;";
        labelEl.textContent = this.label;

        const readoutEl = document.createElement("span");
        readoutEl.style.cssText = this.compact
            ? `color: ${AW_EMERALD}; font-size: 8.5px; font-family: monospace; font-weight: bold; white-space: nowrap; flex-shrink: 0;`
            : `color: ${AW_EMERALD};`;
        readoutEl.textContent = "0t (SAFE)";

        if (!this.compact) {
            head.appendChild(labelEl);
            head.appendChild(readoutEl);
        }

        // Progress Track
        const bar = document.createElement("div");
        bar.style.cssText = this.compact
            ? "height: 5px; flex: 1; min-width: 60px; background: #0E131A; border-radius: 2px; position: relative; overflow: hidden; border: 1px solid #1E293B;"
            : "height: 5px; width: 100%; background: #0E131A; border-radius: 2px; position: relative; overflow: hidden; border: 1px solid #1E293B;";

        const fill = document.createElement("div");
        fill.style.cssText = `height: 100%; width: 0%; background: ${AW_EMERALD}; transition: width 0.25s ease, background 0.25s ease; border-radius: 1px;`;

        const ticksWrap = document.createElement("div");
        ticksWrap.style.cssText = "position: absolute; inset: 0; pointer-events: none; display: flex;";

        bar.appendChild(fill);
        bar.appendChild(ticksWrap);

        // Inline micro warning notice (shown for combined amber/red advisories)
        const noticeEl = document.createElement("div");
        noticeEl.className = "ssg-token-meter-notice";
        noticeEl.style.cssText = "display: none; font-size: 8.5px; font-family: monospace; line-height: 1.3; padding: 2px 6px; border-radius: 3px; border: 1px solid transparent; margin-top: 1px;";

        // Interactive Telemetry Tooltip
        const tooltip = document.createElement("div");
        tooltip.className = "ssg-token-telemetry-tooltip";
        tooltip.style.cssText = `
            position: absolute; bottom: 100%; right: 0; margin-bottom: 6px;
            background: #0B0E14; border: 1px solid #242C37; border-radius: 4px;
            padding: 6px 8px; font-family: monospace; font-size: 9px; color: #CBD5E1;
            white-space: normal; max-width: 340px; box-shadow: 0 4px 12px rgba(0,0,0,0.6);
            opacity: 0; pointer-events: none; transition: opacity 0.15s ease; z-index: 9999;
        `;

        if (this.compact) {
            wrap.appendChild(labelEl);
            wrap.appendChild(bar);
            wrap.appendChild(readoutEl);
            wrap.appendChild(tooltip);
        } else {
            wrap.appendChild(head);
            wrap.appendChild(bar);
            wrap.appendChild(noticeEl);
            wrap.appendChild(tooltip);
        }

        // Hover Handlers
        wrap.addEventListener("mouseenter", () => {
            tooltip.style.opacity = "1";
        });
        wrap.addEventListener("mouseleave", () => {
            tooltip.style.opacity = "0";
        });

        this.dom = { wrapper: wrap, head, labelEl, readoutEl, bar, fill, ticksWrap, noticeEl, tooltip };
        this._renderBoundaryTicks();
    }

    _renderBoundaryTicks() {
        if (!this.dom.ticksWrap) return;
        this.dom.ticksWrap.innerHTML = "";

        if (this.scope === "combined") {
            const pct = this.isDit ? 50 : 75; // DiT: 256/512 (50%), CLIP: 225/300 (75%)
            const tick = document.createElement("div");
            tick.style.cssText = `position: absolute; left: ${pct}%; top: 0; bottom: 0; width: 1px; background: rgba(255,255,255,0.35);`;
            this.dom.ticksWrap.appendChild(tick);
            return;
        }

        if (this.isDit) {
            // DiT Ticks at 256 (50%) and 512 (100%)
            const tick = document.createElement("div");
            tick.style.cssText = "position: absolute; left: 50%; top: 0; bottom: 0; width: 1px; background: rgba(255,255,255,0.25);";
            this.dom.ticksWrap.appendChild(tick);
        } else {
            // CLIP Ticks: 75 / 150
            const maxRange = this.scope === "global" ? 225 : 150;
            const pct1 = (75 / maxRange) * 100;
            const pct2 = (150 / maxRange) * 100;

            const tick1 = document.createElement("div");
            tick1.style.cssText = `position: absolute; left: ${pct1}%; top: 0; bottom: 0; width: 1px; background: rgba(255,255,255,0.25);`;
            this.dom.ticksWrap.appendChild(tick1);

            if (this.scope === "global") {
                const tick2 = document.createElement("div");
                tick2.style.cssText = `position: absolute; left: ${pct2}%; top: 0; bottom: 0; width: 1px; background: rgba(255,255,255,0.25);`;
                this.dom.ticksWrap.appendChild(tick2);
            }
        }
    }

    setScope(newScope) {
        if (newScope !== "regional" && newScope !== "global" && newScope !== "combined") return;
        if (this.scope === newScope) return;
        this.scope = newScope;
        this._renderBoundaryTicks();
    }

    setLabel(newLabel) {
        this.label = newLabel;
        if (this.dom.labelEl) this.dom.labelEl.textContent = newLabel;
    }

    /**
     * Live Combined Sequence Update (Global + Active Regional Boxes)
     */
    updateCombined({ globalText = "", regionalTexts = [], modelFamily = "SDXL", archKey = null, dialect = "AUTO" } = {}) {
        if (this.scope !== "combined") {
            this.scope = "combined";
            this._renderBoundaryTicks();
        }

        const report = evaluateCombinedTokenBudget({
            globalText,
            regionalTexts,
            modelFamily,
            archKey,
            dialect
        });

        const wasDit = this.isDit;
        this.isDit = report.isDit;
        this.currentArch = report.effectiveArch;
        this.currentTokens = report.totalTokens;
        this.lastCombinedReport = report;

        if (wasDit !== this.isDit) {
            this._renderBoundaryTicks();
        }

        const archBadge = report.isDit ? "DiT" : "CLIP";
        const breakdown = report.boxCount > 0
            ? `G:${report.globalTokens} + R:${report.regionalTokens} (${report.boxCount}R)`
            : `G:${report.globalTokens}`;

        this.dom.fill.style.width = `${report.pct}%`;
        this.dom.fill.style.background = report.color;
        this.dom.readoutEl.style.color = report.color;
        this.dom.readoutEl.textContent = `${report.totalTokens}t · ${report.statusTag}`;
        this.dom.tooltip.textContent = "";
        const tipLabel = document.createElement("span");
        tipLabel.style.color = report.color;
        tipLabel.style.fontWeight = "bold";
        tipLabel.textContent = this.label;
        this.dom.tooltip.append(tipLabel, document.createTextNode(`: ${report.tooltipText}`));

        if (this.dom.noticeEl) {
            if (report.warningText && !this.compact) {
                const isRisk = report.zone === TOKEN_ZONES.RISK;
                this.dom.noticeEl.style.display = "block";
                this.dom.noticeEl.style.color = isRisk ? "#FCA5A5" : "#FCD34D";
                this.dom.noticeEl.style.borderColor = isRisk ? "rgba(239, 68, 68, 0.55)" : "rgba(245, 158, 11, 0.55)";
                this.dom.noticeEl.style.background = isRisk ? "rgba(239, 68, 68, 0.14)" : "rgba(245, 158, 11, 0.14)";
                this.dom.noticeEl.textContent = `⚠ ${report.warningText}`;
            } else {
                this.dom.noticeEl.style.display = "none";
                this.dom.noticeEl.textContent = "";
            }
        }

        if (report.zone === TOKEN_ZONES.RISK && typeof this.onWarning === "function") {
            this.onWarning({ tokens: report.totalTokens, zone: TOKEN_ZONES.RISK, report });
        }
        return report;
    }

    /**
     * Live State Update
     */
    update({ text = "", modelFamily = "SDXL", archKey = null, dialect = "AUTO", scope = null }) {
        if (scope) this.setScope(scope);

        const resolved = resolveEffectiveArchAndDialect(modelFamily, archKey, dialect);
        const wasDit = this.isDit;
        this.isDit = resolved.isDit;
        this.currentArch = resolved.effectiveArch;

        if (wasDit !== this.isDit) {
            this._renderBoundaryTicks();
        }

        const count = estimateTokenCount(text, resolved.effectiveDialect);
        this.currentTokens = count;

        let pct = 0;
        let color = AW_EMERALD;
        let statusTag = TOKEN_ZONES.SAFE;
        let tooltipText = "";

        if (this.isDit) {
            // DiT Math: Native 256, Extended 512
            pct = Math.min(100, Math.max(3, Math.round((count / TOKEN_LIMITS.DIT.EXTENDED_MAX) * 100)));

            if (count <= TOKEN_LIMITS.DIT.NATIVE_MAX) {
                color = AW_EMERALD;
                statusTag = "SAFE (NATIVE)";
                tooltipText = `DiT Context: ${count}/256t native. Full attention, zero chunking.`;
            } else if (count <= TOKEN_LIMITS.DIT.EXTENDED_MAX) {
                color = "#F59E0B";
                statusTag = "MOD (EXTENDED)";
                tooltipText = `DiT Context: ${count}/512t extended range. May truncate on 256-pad setups.`;
            } else {
                color = "#EF4444";
                statusTag = "RISK (OVERFLOW)";
                tooltipText = `DiT Context: ${count}t exceeds 512t capacity. Automatic pruning advised.`;
            }
        } else {
            // CLIP Math: 75-token chunks
            const maxTrack = this.scope === "global" ? TOKEN_LIMITS.CLIP.GLOBAL.RED_OVERLOAD : TOKEN_LIMITS.CLIP.REGIONAL.AMBER_MAX;
            pct = Math.min(100, Math.max(4, Math.round((count / maxTrack) * 100)));

            const greenCeiling = this.scope === "global" ? TOKEN_LIMITS.CLIP.GLOBAL.GREEN_MAX : TOKEN_LIMITS.CLIP.REGIONAL.GREEN_MAX;
            const amberCeiling = this.scope === "global" ? TOKEN_LIMITS.CLIP.GLOBAL.AMBER_MAX : TOKEN_LIMITS.CLIP.REGIONAL.AMBER_MAX;

            if (count <= greenCeiling) {
                color = AW_EMERALD;
                const chunkId = this.scope === "global" && count > 75 ? "CHUNK 2" : "CHUNK 1";
                statusTag = `SAFE [${chunkId}]`;
                tooltipText = `CLIP: ${count}t / ${greenCeiling}t ceiling. 100% spatial attention in mask.`;
            } else if (count <= amberCeiling) {
                color = "#F59E0B";
                statusTag = "MOD [CHUNK 2]";
                tooltipText = `CLIP: ${count}t (Chunk 2). Softening spatial attention across mask bounds.`;
            } else {
                color = "#EF4444";
                statusTag = "RISK [CHUNK 3+]";
                tooltipText = `CLIP: ${count}t (Chunk 3+ Overload). High bleed & prompt truncation risk.`;
            }
        }

        // Apply DOM Updates
        this.dom.fill.style.width = `${pct}%`;
        this.dom.fill.style.background = color;
        this.dom.readoutEl.style.color = color;
        this.dom.readoutEl.textContent = `${count}t • ${statusTag}`;
        this.dom.tooltip.textContent = "";
        const tipLabel = document.createElement("span");
        tipLabel.style.color = color;
        tipLabel.style.fontWeight = "bold";
        tipLabel.textContent = this.label;
        this.dom.tooltip.append(tipLabel, document.createTextNode(`: ${tooltipText}`));

        if (statusTag.includes("RISK") && typeof this.onWarning === "function") {
            this.onWarning({ tokens: count, zone: TOKEN_ZONES.RISK });
        }
    }

    destroy() {
        if (this.dom.wrapper && this.dom.wrapper.parentNode) {
            this.dom.wrapper.parentNode.removeChild(this.dom.wrapper);
        }
        this.dom = null;
    }
}
