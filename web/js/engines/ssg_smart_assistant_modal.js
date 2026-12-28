// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_smart_assistant_modal.js
// Status: Extracted Modal/Deck Stylesheet, Open-Mic/History/Mode-Pill Helpers,
//         and 3 DOM Modal Tab Renderers (Settings, Co-Pilot Chat, Log Viewer)
//         for SSG Smart Assistant.
// ==========================================================================

import { ensureAlienwareModalStyles } from "../ssg_module_ui.js";

const AW_CYAN = "#00E1FF";
const AW_EMERALD = "#00FF88";
const AW_AMBER = "#F59E0B";
const AW_RED = "#FF3B5C";
export const STYLE_ID = "ssg-smart-assistant-styles";
export const RECOMMENDED_OLLAMA_MODEL = "";
export const RECOMMENDED_RUN_MODELS = ["huihui_ai/qwen3.5-abliterated:4b"];
export const RECOMMENDED_DESIGN_MODELS = ["huihui_ai/qwen3.5-abliterated:9b"];
const VLM_MODEL_HINT_RE = /qwen3\.?5|qwen3[-_]?vl|qwen2\.5[-_]?vl|qwen2[-_]?vl|llava|minicpm-v|llama3\.2-vision|gemma3|moondream|vision|-vl|vl:/i;
const CPU_THREAD_MODE_OPTIONS = [
    { value: "physical", label: "Physical Cores (50% — Recommended)" },
    { value: "balanced", label: "Balanced (75% Logical)" },
    { value: "max", label: "Max Threads (100% Logical)" }
];

const VOICE_PROVIDER_OPTIONS = [
    { value: "browser", label: "Browser Default (Zero Config)" },
    { value: "custom_openai", label: "Custom OpenAI-Compatible TTS/STT" },
    { value: "companion_bridge", label: "Local Companion Bridge (:8097)" }
];

const OPEN_MIC_STORAGE_KEY = "ssg_assistant_open_mic";
const OPEN_MIC_TOOLTIP =
    "Leave Open Mic OFF if you are using open speakers without echo cancellation or a headset, " +
    "or on a browser with flaky continuous listening — avoids speaker feedback loops while keeping " +
    "Push-to-Talk and typing fully active. Turn Open Mic ON when using a headset, a supported browser, " +
    "or a separate TTS setup for continuous listening and TTS barge-in during multi-step confirmations.";

let _openMicMemoryFallback = false;

export function isOpenMicEnabled() {
    try {
        const raw = window.localStorage.getItem(OPEN_MIC_STORAGE_KEY);
        if (raw === null) return false;
        return raw === "1";
    } catch (_) {
        return Boolean(_openMicMemoryFallback);
    }
}

export function setOpenMicEnabled(nextVal) {
    const enabled = Boolean(nextVal);
    _openMicMemoryFallback = enabled;
    try {
        window.localStorage.setItem(OPEN_MIC_STORAGE_KEY, enabled ? "1" : "0");
    } catch (_) {}
    return enabled;
}

const QUICK_FILL_MACROS = [
    { label: "Commands", template: "Show command list", autoRun: true },
    { label: "Ref Sheet", template: "Shoot a ref set for " },
    { label: "Mugshot Edit", template: "Using Mugshot, keep the face and change " },
    { label: "Lock Vault", template: "Lock the Smart Vault on Hold My Beer and re-run " },
    { label: "A/B Lane Battle", template: "Start an A/B lane battle" },
    { label: "Cast Setup", template: "Set up a regional cast for " },
    { label: "Draft Mode", template: "Switch pipeline to Fast Draft Mode" },
    { label: "Full Finish", template: "Switch pipeline to Full Finish Mode" },
    { label: "Translate Prompt", template: "Translate prompt to loaded model" },
    { label: "Find LoRA", template: "Find lora " },
    { label: "Design Mode", template: "Enter design mode" },
    { label: "Run Mode", template: "Switch to run mode" },
    { label: "Refresh Index", template: "Refresh asset index" }
];

export function scrollElementToBottom(el) {
    if (!el) return;
    const flush = () => {
        if (!el || el.isConnected === false) return;
        el.scrollTop = el.scrollHeight;
        const last = el.lastElementChild;
        if (last && typeof last.scrollIntoView === "function") {
            try { last.scrollIntoView({ block: "end", inline: "nearest" }); } catch (_) {}
        }
        el.scrollTop = el.scrollHeight;
    };
    flush();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(flush);
    }
}

export function buildCleanCopilotHistory(items, maxItems = 12) {
    let out = Array.isArray(items)
        ? items
            .filter(m => m && !m.pending && !m.isError && (m.role === "user" || m.role === "assistant") && String(m.content || "").trim())
            .map(m => ({ role: m.role, content: String(m.content) }))
        : [];
    if (out.length > maxItems) {
        out = out.slice(-maxItems);
    }
    while (out.length > 0 && out[0].role !== "user") {
        out.shift();
    }
    while (out.length > 0 && out[out.length - 1].role === "user") {
        out.pop();
    }
    return out;
}

export function ensureAssistantStyles() {
    ensureAlienwareModalStyles();
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
        .ssg-sa-deck{width:100%;height:100%;display:flex;flex-direction:column;gap:6px;padding:4px 2px 2px;box-sizing:border-box;font-family:monospace;color:#e2e8f0;user-select:none;overflow:hidden}
        .ssg-sa-pinned-top{flex:0 0 auto;display:flex;flex-direction:column;gap:6px;width:100%;min-width:0;max-width:100%;box-sizing:border-box;overflow:hidden}
        .ssg-sa-topbar{display:flex;align-items:center;gap:6px;flex-shrink:0}
        .ssg-sa-btn{background:#111827;border:1px solid #334155;color:#e2e8f0;border-radius:4px;font-family:monospace;font-size:11px;font-weight:700;padding:5px 8px;cursor:pointer;transition:all .14s ease;white-space:nowrap}
        .ssg-sa-btn:hover{border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.08)}
        .ssg-sa-btn-settings{flex:1;text-align:center}
        .ssg-sa-power{min-width:82px;text-align:center;letter-spacing:.5px}
        .ssg-sa-power.is-armed{background:rgba(0,255,136,.14);border-color:${AW_EMERALD};color:${AW_EMERALD};box-shadow:0 0 8px rgba(0,255,136,.22)}
        .ssg-sa-power.is-bypass{background:rgba(245,158,11,.14);border-color:${AW_AMBER};color:${AW_AMBER}}
        .ssg-sa-banner{display:flex;align-items:center;justify-content:center;width:100%;max-width:100%;min-width:0;height:26px;min-height:26px;padding:0 8px;border-radius:4px;box-sizing:border-box;font-size:10px;font-weight:700;letter-spacing:.4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;background:#0A0D13;border:1px solid rgba(0,225,255,.45);color:${AW_CYAN};flex-shrink:0}
        .ssg-sa-banner-text{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;max-width:100%}
        .ssg-sa-banner.lvl-armed{border-color:rgba(0,225,255,.55);color:${AW_CYAN}}
        .ssg-sa-banner.lvl-inspect{border-color:rgba(0,255,136,.65);color:${AW_EMERALD}}
        .ssg-sa-banner.lvl-warn,.ssg-sa-banner.lvl-bypass{border-color:rgba(245,158,11,.65);color:${AW_AMBER}}
        .ssg-sa-banner.lvl-error{border-color:rgba(255,59,92,.78);color:${AW_RED};background:rgba(255,59,92,.10)}
        .ssg-sa-banner.lvl-idle{border-color:#334155;color:#94a3b8}
        .ssg-sa-controls{display:grid;grid-template-columns:1fr 1fr;gap:5px;flex-shrink:0}
        .ssg-sa-ctrl{background:#0D1117;border:1px solid #1E293B;border-radius:4px;padding:4px 6px;display:flex;flex-direction:column;gap:2px;cursor:pointer;transition:border-color .14s ease}
        .ssg-sa-ctrl:hover{border-color:rgba(0,225,255,.55)}
        .ssg-sa-ctrl-label{font-size:8.5px;color:#64748b;text-transform:uppercase;letter-spacing:.6px}
        .ssg-sa-ctrl-val{font-size:10.5px;font-weight:700;color:#f1f5f9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .ssg-sa-ctrl-val.is-locked{color:${AW_AMBER}}
        .ssg-sa-stepper-row{display:flex;align-items:center;justify-content:space-between;gap:6px}
        .ssg-sa-step-btn{width:22px;height:18px;border-radius:3px;border:1px solid #334155;background:#161B22;color:${AW_CYAN};font-weight:700;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
        .ssg-sa-step-btn:hover{background:rgba(0,225,255,.18);border-color:${AW_CYAN}}
        .ssg-sa-terminal{flex:1 1 auto;min-height:0;background:#05070B;border:1px solid #1E293B;border-radius:4px;padding:6px 7px;overflow-y:auto;overflow-x:hidden;font-family:'Cascadia Mono','Fira Code',monospace;font-size:10px;line-height:1.38;color:#cbd5e1;user-select:text;box-sizing:border-box}
        .ssg-sa-terminal::-webkit-scrollbar{width:4px}
        .ssg-sa-terminal::-webkit-scrollbar-thumb{background:rgba(0,225,255,.35);border-radius:2px}
        .ssg-sa-term-line{margin-bottom:2px;word-break:break-word}
        .ssg-sa-term-ts{color:#475569;margin-right:4px}
        .ssg-sa-term-tag{font-weight:700;margin-right:4px;color:${AW_CYAN}}
        .ssg-sa-term-tag.t-error{color:${AW_RED}}
        .ssg-sa-term-tag.t-warn{color:${AW_AMBER}}
        .ssg-sa-term-tag.t-ok{color:${AW_EMERALD}}
        .ssg-sa-modal-tabs{display:flex;flex-direction:column;gap:6px;width:185px;min-width:170px;max-width:200px;flex:0 0 185px;padding:12px 10px;background:#0B0F15;border-right:1px solid #1E293B;box-sizing:border-box;overflow-y:auto}
        .ssg-sa-tab-btn{width:100%;text-align:left;background:#111827;border:1px solid #1E293B;color:#94a3b8;border-radius:4px;padding:8px 10px;font-family:monospace;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;box-sizing:border-box;transition:all .14s ease}
        .ssg-sa-tab-btn:hover{border-color:rgba(0,225,255,.45);color:#e2e8f0;background:rgba(0,225,255,.06)}
        .ssg-sa-tab-btn.active{background:rgba(0,225,255,.14);border-color:${AW_CYAN};color:${AW_CYAN};box-shadow:0 0 10px rgba(0,225,255,.2)}
        .ssg-sa-tab-body{flex:1;min-width:0;min-height:0;overflow:hidden;display:flex;flex-direction:column;padding:14px;gap:10px;box-sizing:border-box}
        .ssg-sa-card{background:#0D1117;border:1px solid #1E293B;border-radius:6px;padding:10px 12px;display:flex;flex-direction:column;gap:7px;min-width:0;box-sizing:border-box}
        .ssg-sa-settings-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:stretch;width:100%;box-sizing:border-box}
        .ssg-sa-settings-grid .ssg-sa-card{height:100%}
        .ssg-sa-settings-full{grid-column:1 / -1}
        .ssg-sa-field{display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:11px;min-width:0}
        .ssg-sa-field>span{min-width:0;line-height:1.35}
        .ssg-sa-select,.ssg-sa-input{background:#161B22;border:1px solid #30363D;color:#f1f5f9;border-radius:4px;padding:4px 7px;font-family:monospace;font-size:11px;outline:none;max-width:100%;min-width:0;box-sizing:border-box}
        .ssg-sa-select:focus,.ssg-sa-input:focus{border-color:${AW_CYAN}}
        .ssg-sa-card-hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:24px}
        .ssg-sa-card-title{color:${AW_CYAN};font-weight:700;font-size:11.5px;letter-spacing:.3px;white-space:nowrap}
        .ssg-sa-ctrl-pair{display:flex;align-items:center;gap:6px;justify-content:flex-end;flex-shrink:0;min-width:0}
        .ssg-sa-compact-btn{padding:4px 7px;font-size:10.5px;min-width:60px;text-align:center;flex-shrink:0}
        .ssg-sa-pull-btn.is-ready{border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.10);box-shadow:0 0 8px rgba(0,225,255,.18);opacity:1;cursor:pointer}
        .ssg-sa-pull-btn.is-ready:hover{background:rgba(0,225,255,.20);color:#ffffff}
        .ssg-sa-pull-btn.is-dimmed{border-color:#1E293B;color:#475569;background:#0B1018;opacity:.45;cursor:not-allowed;box-shadow:none}
        .ssg-sa-pull-btn.is-dimmed:hover{border-color:#1E293B;color:#475569;background:#0B1018}
        .ssg-sa-ping-line{font-size:10px;line-height:1.3;color:#94a3b8;padding:4px 8px;background:#070A0F;border-radius:4px;border:1px solid #1E293B;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:auto}
        .ssg-sa-helper-note{font-size:10px;line-height:1.38;color:#94a3b8;background:#070A0F;border:1px solid #1E293B;border-radius:4px;padding:5px 8px}
        .ssg-sa-mode-pill{display:inline-flex;align-items:center;gap:6px;padding:3px 9px;border-radius:999px;font-family:monospace;font-size:10px;font-weight:700;letter-spacing:.3px;user-select:none;pointer-events:none;cursor:default;white-space:nowrap}
        .ssg-sa-mode-pill.is-design{background:rgba(0,225,255,.12);border:1px solid rgba(0,225,255,.55);color:${AW_CYAN}}
        .ssg-sa-mode-pill.is-run{background:rgba(0,255,136,.12);border:1px solid rgba(0,255,136,.50);color:${AW_EMERALD}}
        .ssg-sa-chat-log{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden;background:#05070B;border:1px solid #1E293B;border-radius:6px;padding:10px;display:flex;flex-direction:column;gap:8px;user-select:text}
        .ssg-sa-msg{padding:8px 10px;border-radius:6px;font-size:11.5px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word}
        .ssg-sa-msg.user{background:rgba(0,225,255,.10);border:1px solid rgba(0,225,255,.32);align-self:flex-end;max-width:84%}
        .ssg-sa-msg.assistant{background:#0F172A;border:1px solid #1E293B;align-self:flex-start;max-width:90%}
        .ssg-sa-logs-split{flex:1;min-height:0;min-width:0;display:grid;grid-template-columns:240px minmax(0,1fr);gap:10px;overflow:hidden}
        .ssg-sa-log-tree{min-height:0;min-width:0;background:#070A0F;border:1px solid #1E293B;border-radius:6px;padding:8px;overflow-y:auto}
        .ssg-sa-log-view{min-height:0;min-width:0;background:#05070B;border:1px solid #1E293B;border-radius:6px;padding:12px;overflow-y:auto;font-size:11.5px;line-height:1.5;white-space:pre-wrap;user-select:text}
        .ssg-sa-macro-strip{display:flex;flex-wrap:wrap;gap:5px;flex-shrink:0}
        .ssg-sa-macro-chip{background:#0D131D;border:1px solid #263447;color:#cbd5e1;border-radius:999px;padding:4px 9px;font-family:monospace;font-size:10px;font-weight:700;cursor:pointer;transition:all .14s ease;white-space:nowrap}
        .ssg-sa-macro-chip:hover{border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.12);box-shadow:0 0 8px rgba(0,225,255,.18)}
        .ssg-sa-macro-chip.is-autorun{background:rgba(192,132,252,.16);border-color:#C084FC;color:#E9D5FF;box-shadow:0 0 8px rgba(192,132,252,.22)}
        .ssg-sa-macro-chip.is-autorun:hover{background:rgba(192,132,252,.28);border-color:#D8B4FE;color:#FFFFFF;box-shadow:0 0 12px rgba(192,132,252,.38)}
        .ssg-sa-voice-pill{background:#0B111A;border:1px solid #334155;color:#94a3b8;border-radius:999px;padding:4px 10px;font-family:monospace;font-size:10.5px;font-weight:700;cursor:pointer;transition:all .14s ease}
        .ssg-sa-voice-pill.active{border-color:${AW_EMERALD};color:${AW_EMERALD};background:rgba(0,255,136,.12);box-shadow:0 0 8px rgba(0,255,136,.18)}
        .ssg-sa-mic-btn{min-width:44px;display:inline-flex;align-items:center;justify-content:center;font-size:14px}
        .ssg-sa-mic-btn.recording{border-color:${AW_RED};color:${AW_RED};background:rgba(255,59,92,.16);box-shadow:0 0 12px rgba(255,59,92,.35)}
    `;
    document.head.appendChild(style);
}

export function extractModelSizeTag(modelName = "", fallback = "") {
    const m = String(modelName || "").match(/(\d+(?:\.\d+)?)\s*b\b/i);
    return m ? `${m[1].toUpperCase()}B` : String(fallback || "").trim();
}

function extractModelParamB(modelName = "") {
    const m = String(modelName || "").match(/(\d+(?:\.\d+)?)\s*b\b/i);
    if (!m) return null;
    const n = parseFloat(m[1]);
    return Number.isFinite(n) ? n : null;
}

function isVisionModelTag(name = "", entryIsVlm = false) {
    return Boolean(entryIsVlm) || VLM_MODEL_HINT_RE.test(String(name || ""));
}

function isSmallRunModelEntry(m) {
    if (!m || !m.name) return false;
    const p = extractModelParamB(m.name);
    if (p !== null) return p <= 6.0;
    const gb = Number(m.size_gb || 0);
    return gb > 0 && gb <= 4.5;
}

function isLargeDesignModelEntry(m) {
    if (!m || !m.name) return false;
    const p = extractModelParamB(m.name);
    if (p !== null) return p > 6.0;
    const gb = Number(m.size_gb || 0);
    return gb > 4.5 || gb === 0;
}

export function resolveActiveExecMeta(state = {}) {
    const cfg = state?.config || {};
    let host = String(state?.active_host || "").trim().toLowerCase();
    let mode = String(state?.active_mode || "").trim().toLowerCase();
    let model = String(state?.active_model || "").trim();

    if (host !== "cloud" && host !== "local") {
        const remoteUrl = String(cfg.remote_ollama_url || "").trim();
        const remoteDesign = String(cfg.remote_design_model || "").trim();
        const remoteRun = String(cfg.remote_ollama_model || "").trim();
        if (remoteUrl && (remoteDesign || remoteRun) && !state?.remote_fallback_active) {
            host = "cloud";
            mode = remoteDesign ? "design" : "run";
            model = remoteDesign || remoteRun;
        } else {
            host = "local";
            const localDesign = String(cfg.design_model || "").trim();
            const comfyBusy = Boolean(state?.comfy_running);
            const designEnabled = Boolean(localDesign) && !comfyBusy && (
                String(cfg.assistant_mode || "run").toLowerCase() === "design" ||
                cfg.auto_swap_on_queue !== false
            );
            mode = designEnabled ? "design" : "run";
            model = designEnabled ? localDesign : String(cfg.ollama_model || RECOMMENDED_OLLAMA_MODEL).trim();
        }
    }
    if (mode !== "design" && mode !== "run") {
        mode = "run";
    }
    if (!model) {
        model = String(cfg.ollama_model || RECOMMENDED_OLLAMA_MODEL).trim() || RECOMMENDED_OLLAMA_MODEL;
    }
    const isDesign = mode === "design";
    const sizeTag = extractModelSizeTag(model, isDesign ? "VRAM" : "CPU");
    const hostLabel = host === "cloud" ? "CLOUD" : "LOCAL";
    const modeLabel = isDesign ? "DESIGN" : "RUN";
    const pillText = `Active: ${isDesign ? "Design" : "Run"} (${sizeTag})`;
    const bannerText = `${hostLabel} • ${modeLabel} • ${sizeTag}`;
    return { host, hostLabel, mode, modeLabel, isDesign, model, sizeTag, pillText, bannerText };
}

export function formatActiveModePillText(state = {}) {
    if (typeof state?.active_mode_pill === "string" && state.active_mode_pill.trim()) {
        return state.active_mode_pill.trim();
    }
    return resolveActiveExecMeta(state).pillText;
}

export function syncOpenSettingsModePills(state = {}) {
    const exec = resolveActiveExecMeta(state);
    const pillText = formatActiveModePillText(state);
    document.querySelectorAll("[data-ssg-sa-mode-pill]").forEach((el) => {
        const cardHost = String(el.getAttribute("data-ssg-sa-mode-pill") || "").trim().toLowerCase();
        if (cardHost === "local" || cardHost === "cloud") {
            el.style.display = cardHost === exec.host ? "inline-flex" : "none";
        }
        el.className = `ssg-sa-mode-pill ${exec.isDesign ? "is-design" : "is-run"}`;
        el.textContent = `● ${pillText}`;
        el.title = `Active ${exec.host === "cloud" ? "Remote" : "Local"} model: ${exec.model}`;
    });
    document.querySelectorAll("[data-ssg-sa-copilot-badge]").forEach((el) => {
        const activeFam = el.getAttribute("data-ssg-sa-active-fam") || "SDXL_BASE";
        el.textContent = `CO-PILOT • ${exec.hostLabel} ${exec.modeLabel} (${exec.sizeTag}) • ${activeFam}`;
    });
    document.querySelectorAll("[data-ssg-sa-shell-badge]").forEach((el) => {
        el.textContent = `${exec.hostLabel} • ${exec.modeLabel} (${exec.sizeTag})`;
        el.title = `Active ${exec.host === "cloud" ? "Remote" : "Local"} model: ${exec.model}`;
    });
}

function populateTierModelSelect(selectEl, { recommended, listedModels, selectedVal, allowOff, tier }) {
    const installedMap = new Map();
    for (const m of (Array.isArray(listedModels) ? listedModels : [])) {
        if (m && m.name) installedMap.set(m.name, m);
    }
    selectEl.innerHTML = "";
    const seen = new Set();
    if (allowOff) {
        const offOpt = document.createElement("option");
        offOpt.value = "";
        offOpt.textContent = "Off — None";
        if (!selectedVal) offOpt.selected = true;
        selectEl.appendChild(offOpt);
        seen.add("");
    }
    for (const rec of recommended) {
        const inst = installedMap.get(rec);
        const opt = document.createElement("option");
        opt.value = rec;
        const vlm = isVisionModelTag(rec, inst?.is_vlm) ? " [VLM]" : "";
        opt.textContent = inst
            ? `★ ${rec}${vlm}${inst.size_gb ? ` (${inst.size_gb} GB)` : ""}`
            : `★ ${rec}${vlm} (Not Installed)`;
        if (selectedVal === rec) opt.selected = true;
        selectEl.appendChild(opt);
        seen.add(rec);
    }
    const matcher = tier === "run" ? isSmallRunModelEntry : isLargeDesignModelEntry;
    for (const m of (Array.isArray(listedModels) ? listedModels : [])) {
        if (!m?.name || seen.has(m.name) || !matcher(m)) continue;
        const opt = document.createElement("option");
        opt.value = m.name;
        const vlm = isVisionModelTag(m.name, m.is_vlm) ? " [VLM]" : "";
        opt.textContent = `${m.name}${vlm}${m.size_gb ? ` (${m.size_gb} GB)` : ""}`;
        if (selectedVal === m.name) opt.selected = true;
        selectEl.appendChild(opt);
        seen.add(m.name);
    }
    if (selectedVal && !seen.has(selectedVal)) {
        const inst = installedMap.get(selectedVal);
        const opt = document.createElement("option");
        opt.value = selectedVal;
        const vlm = isVisionModelTag(selectedVal, inst?.is_vlm) ? " [VLM]" : "";
        opt.textContent = `${selectedVal}${vlm}${inst?.size_gb ? ` (${inst.size_gb} GB)` : ""}`;
        opt.selected = true;
        selectEl.appendChild(opt);
    }
    return new Set(installedMap.keys());
}

function syncTierPullButton(btn, selectEl, recommendedList, installedSet, endpointUrl) {
    const selected = String(selectEl?.value || "").trim();
    const hasUrl = Boolean(String(endpointUrl || "").trim());
    const enabled = hasUrl && Boolean(selected) && recommendedList.includes(selected) && !installedSet.has(selected);
    btn.disabled = !enabled;
    btn.className = `ssg-sa-btn ssg-sa-compact-btn ssg-sa-pull-btn ${enabled ? "is-ready" : "is-dimmed"}`;
    btn.title = enabled
        ? `Pull ${selected} onto ${endpointUrl.trim()}`
        : (!hasUrl
            ? "Enter an Ollama endpoint URL first"
            : (!selected
                ? "Select a missing recommended model to pull"
                : (installedSet.has(selected) ? `${selected} is already installed` : "Pull enabled for missing recommended models")));
}

function bindOllamaPullButton({ btn, sel, targetField, urlInput, pingStatus, getState, queryModels, syncPulls }) {
    btn.onclick = async () => {
        const modelToPull = String(sel.value || "").trim();
        const epUrl = urlInput.value.trim();
        if (btn.disabled || !modelToPull || !epUrl) return;
        btn.disabled = true;
        btn.textContent = "⏳...";
        pingStatus.style.color = AW_CYAN;
        pingStatus.textContent = `Pulling ${modelToPull} on ${epUrl}...`;
        pingStatus.title = pingStatus.textContent;
        try {
            const r = await fetch("/ssg/assistant/pull_model", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ model: modelToPull, ollama_url: epUrl, set_default: true, target_field: targetField })
            });
            const data = await r.json();
            if (data.ok) {
                getState().config[targetField] = modelToPull;
                pingStatus.style.color = AW_EMERALD;
                pingStatus.textContent = `✔ ${data.message} (${data.latency_ms}ms)`;
                await queryModels();
            } else {
                pingStatus.style.color = AW_RED;
                pingStatus.textContent = `✖ ${data.message || data.error || "Pull failed"}`;
            }
        } catch (err) {
            pingStatus.style.color = AW_RED;
            pingStatus.textContent = `✖ Pull error: ${err.message}`;
        } finally {
            pingStatus.title = pingStatus.textContent;
            btn.textContent = "⬇ Pull";
            syncPulls();
        }
    };
}

function wireOllamaCardHandlers({
    getState, postBackendConfig, cfg, isRemote, urlField, runField, designField, allowOffRun,
    urlInput, pingBtn, runSel, runPullBtn, designSel, designPullBtn, threadSel, pingStatus
}) {
    let installedSet = new Set();
    const syncPulls = () => {
        syncTierPullButton(runPullBtn, runSel, RECOMMENDED_RUN_MODELS, installedSet, urlInput.value);
        syncTierPullButton(designPullBtn, designSel, RECOMMENDED_DESIGN_MODELS, installedSet, urlInput.value);
    };
    const applyModels = (listedModels = []) => {
        const liveCfg = getState().config || cfg;
        const curRun = String(liveCfg[runField] ?? (allowOffRun ? "" : RECOMMENDED_OLLAMA_MODEL)).trim();
        const curDesign = String(liveCfg[designField] || "").trim();
        installedSet = populateTierModelSelect(runSel, {
            recommended: RECOMMENDED_RUN_MODELS, listedModels, selectedVal: curRun, allowOff: allowOffRun, tier: "run"
        });
        populateTierModelSelect(designSel, {
            recommended: RECOMMENDED_DESIGN_MODELS, listedModels, selectedVal: curDesign, allowOff: true, tier: "design"
        });
        syncPulls();
        syncOpenSettingsModePills(getState());
    };
    const queryModels = async () => {
        const epUrl = urlInput.value.trim();
        if (!epUrl) {
            applyModels([]);
            if (isRemote) {
                pingStatus.style.color = "#94a3b8";
                pingStatus.textContent = "Optional — enter a remote Ollama URL for remote-first routing.";
                pingStatus.title = pingStatus.textContent;
            }
            return;
        }
        try {
            const r = await fetch(`/ssg/assistant/ollama/models?url=${encodeURIComponent(epUrl)}`);
            const data = await r.json();
            const listed = Array.isArray(data.models) ? data.models : [];
            applyModels(listed);
            pingStatus.style.color = data.reachable ? AW_EMERALD : AW_AMBER;
            pingStatus.textContent = data.reachable
                ? `Online — ${listed.length} model(s) on ${epUrl}`
                : `Offline / unreachable: ${data.error || epUrl}`;
            pingStatus.title = pingStatus.textContent;
        } catch (err) {
            applyModels([]);
            pingStatus.style.color = AW_RED;
            pingStatus.textContent = `Query error: ${err.message}`;
            pingStatus.title = pingStatus.textContent;
        }
    };
    bindOllamaPullButton({ btn: runPullBtn, sel: runSel, targetField: runField, urlInput, pingStatus, getState, queryModels, syncPulls });
    bindOllamaPullButton({ btn: designPullBtn, sel: designSel, targetField: designField, urlInput, pingStatus, getState, queryModels, syncPulls });
    urlInput.onchange = async () => {
        urlInput.value = urlInput.value.trim();
        await postBackendConfig({ [urlField]: urlInput.value });
        await queryModels();
    };
    runSel.onchange = async () => {
        await postBackendConfig({ [runField]: runSel.value.trim() });
        syncPulls();
        syncOpenSettingsModePills(getState());
    };
    designSel.onchange = async () => {
        await postBackendConfig({ [designField]: designSel.value.trim() });
        syncPulls();
        syncOpenSettingsModePills(getState());
    };
    pingBtn.onclick = async () => {
        const epUrl = urlInput.value.trim();
        if (!epUrl) {
            pingStatus.style.color = AW_AMBER;
            pingStatus.textContent = "Enter an Ollama endpoint URL first.";
            pingStatus.title = pingStatus.textContent;
            return;
        }
        const probeModel = isRemote
            ? (designSel.value.trim() || runSel.value.trim())
            : (runSel.value.trim() || RECOMMENDED_OLLAMA_MODEL);
        pingStatus.style.color = AW_CYAN;
        pingStatus.textContent = isRemote ? `Pinging remote ${epUrl}...` : "Pinging local Ollama (CPU · num_gpu=0)...";
        pingStatus.title = pingStatus.textContent;
        try {
            const r = await fetch("/ssg/assistant/ollama/ping", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ollama_url: epUrl, ollama_model: probeModel, is_remote: isRemote,
                    cpu_thread_mode: threadSel ? threadSel.value : (getState().config.cpu_thread_mode || "physical"),
                    ram_sweep_enabled: getState().config.ram_sweep_enabled
                })
            });
            const data = await r.json();
            if (Array.isArray(data.models) && data.models.length > 0) applyModels(data.models);
            if (isRemote && data.ok) {
                getState().remote_fallback_active = false;
                delete getState().active_host;
                syncOpenSettingsModePills(getState());
            }
            pingStatus.style.color = data.ok ? AW_EMERALD : AW_RED;
            pingStatus.textContent = `${data.ok ? "✔" : "✖"} ${data.message} (${data.latency_ms}ms)`;
            pingStatus.title = pingStatus.textContent;
        } catch (err) {
            pingStatus.style.color = AW_RED;
            pingStatus.textContent = `✖ Ping error: ${err.message}`;
            pingStatus.title = pingStatus.textContent;
        }
    };
    applyModels([]);
    return { queryModels };
}

function buildOllamaSettingsCard({
    getState, postBackendConfig, cfg, cardKey, title, hostKey, isRemote,
    urlField, runField, designField, defaultUrl, urlPlaceholder, runLabel, designLabel, allowOffRun
}) {
    const card = document.createElement("div");
    card.className = "ssg-sa-card";
    card.dataset.ssgSaCard = cardKey;

    const hdr = document.createElement("div");
    hdr.className = "ssg-sa-card-hdr";
    const titleEl = document.createElement("span");
    titleEl.className = "ssg-sa-card-title";
    titleEl.textContent = title;
    const pill = document.createElement("span");
    pill.setAttribute("data-ssg-sa-mode-pill", hostKey);
    pill.className = "ssg-sa-mode-pill is-run";
    pill.textContent = `● ${formatActiveModePillText(getState())}`;
    hdr.append(titleEl, pill);

    const urlRow = document.createElement("div");
    urlRow.className = "ssg-sa-field";
    urlRow.innerHTML = `<span>Endpoint URL</span>`;
    const urlPair = document.createElement("div");
    urlPair.className = "ssg-sa-ctrl-pair";
    const pingBtn = document.createElement("button");
    pingBtn.type = "button";
    pingBtn.className = "ssg-sa-btn ssg-sa-compact-btn";
    pingBtn.textContent = "⚡ Ping";
    const urlInput = document.createElement("input");
    urlInput.className = "ssg-sa-input";
    urlInput.style.width = "195px";
    urlInput.placeholder = urlPlaceholder;
    const initialUrl = String(cfg[urlField] ?? "").trim();
    urlInput.value = initialUrl || defaultUrl;
    urlPair.append(pingBtn, urlInput);
    urlRow.appendChild(urlPair);

    const runRow = document.createElement("div");
    runRow.className = "ssg-sa-field";
    runRow.innerHTML = `<span>${runLabel}</span>`;
    const runPair = document.createElement("div");
    runPair.className = "ssg-sa-ctrl-pair";
    const runPullBtn = document.createElement("button");
    runPullBtn.type = "button";
    runPullBtn.textContent = "⬇ Pull";
    const runSel = document.createElement("select");
    runSel.className = "ssg-sa-select";
    runSel.style.width = "195px";
    runPair.append(runPullBtn, runSel);
    runRow.appendChild(runPair);

    let midRow = null;
    if (!isRemote) {
        const swapRow = document.createElement("label");
        swapRow.className = "ssg-sa-field";
        swapRow.style.cursor = "pointer";
        const swapSpan = document.createElement("span");
        swapSpan.innerHTML = `<strong>Design Mode</strong> <span style="color:#94a3b8;">(Auto-swap to VRAM when ComfyUI is idle)</span>`;
        const swapCb = document.createElement("input");
        swapCb.type = "checkbox";
        swapCb.checked = cfg.auto_swap_on_queue !== false;
        swapCb.style.accentColor = AW_CYAN;
        swapCb.onchange = async () => {
            await postBackendConfig({ auto_swap_on_queue: swapCb.checked });
            syncOpenSettingsModePills(getState());
        };
        swapRow.append(swapSpan, swapCb);
        midRow = swapRow;
    } else {
        const note = document.createElement("div");
        note.className = "ssg-sa-helper-note";
        note.innerHTML =
            `Any combination of Ollama models is acceptable. Remote models are tried <strong style="color:${AW_CYAN};">first</strong> with local as automatic fallback. ` +
            `Remote design models stay available even when ComfyUI is generating.`;
        midRow = note;
    }

    const designRow = document.createElement("div");
    designRow.className = "ssg-sa-field";
    designRow.innerHTML = `<span>${designLabel}</span>`;
    const designPair = document.createElement("div");
    designPair.className = "ssg-sa-ctrl-pair";
    const designPullBtn = document.createElement("button");
    designPullBtn.type = "button";
    designPullBtn.textContent = "⬇ Pull";
    const designSel = document.createElement("select");
    designSel.className = "ssg-sa-select";
    designSel.style.width = "195px";
    designPair.append(designPullBtn, designSel);
    designRow.appendChild(designPair);

    let threadRow = null;
    let threadSel = null;
    if (!isRemote) {
        threadRow = document.createElement("div");
        threadRow.className = "ssg-sa-field";
        threadRow.innerHTML = `<span>CPU Thread Tuning</span>`;
        threadSel = document.createElement("select");
        threadSel.className = "ssg-sa-select";
        threadSel.style.width = "195px";
        CPU_THREAD_MODE_OPTIONS.forEach(opt => {
            const o = document.createElement("option");
            o.value = opt.value;
            o.textContent = opt.label;
            o.selected = (cfg.cpu_thread_mode || "physical") === opt.value;
            threadSel.appendChild(o);
        });
        threadSel.onchange = () => postBackendConfig({ cpu_thread_mode: threadSel.value });
        threadRow.appendChild(threadSel);
    }

    const pingStatus = document.createElement("div");
    pingStatus.className = "ssg-sa-ping-line";
    pingStatus.textContent = isRemote
        ? (urlInput.value.trim() ? `Ready — querying ${urlInput.value.trim()}...` : "Optional — enter a remote Ollama URL for remote-first routing.")
        : "Ready — Local CPU (num_gpu=0, use_mmap=True)";
    pingStatus.title = pingStatus.textContent;

    const { queryModels } = wireOllamaCardHandlers({
        getState, postBackendConfig, cfg, isRemote, urlField, runField, designField, allowOffRun,
        urlInput, pingBtn, runSel, runPullBtn, designSel, designPullBtn, threadSel, pingStatus
    });

    if (threadRow) card.append(hdr, urlRow, runRow, midRow, designRow, threadRow, pingStatus);
    else card.append(hdr, urlRow, runRow, midRow, designRow, pingStatus);
    return { card, queryModels };
}

export function renderAssistantSettingsTab(ctx, container) {
    const getState = ctx.getState;
    const postBackendConfig = ctx.postBackendConfig;
    const defaultState = ctx.defaultState || {};
    const cfg = { ...defaultState, ...(getState().config || {}) };
    container.style.overflowY = "auto";

    const settingsGrid = document.createElement("div");
    settingsGrid.className = "ssg-sa-settings-grid";
    container.appendChild(settingsGrid);

    // ── Row 1 Left: Card 1 — Local Ollama ──
    const localCardCtrl = buildOllamaSettingsCard({
        getState, postBackendConfig, cfg,
        cardKey: "local_ollama", title: "LOCAL OLLAMA", hostKey: "local", isRemote: false,
        urlField: "ollama_url", runField: "ollama_model", designField: "design_model",
        defaultUrl: "http://127.0.0.1:11434", urlPlaceholder: "http://127.0.0.1:11434",
        runLabel: "Run Model (CPU Only)", designLabel: "Design Model (VRAM)", allowOffRun: false
    });
    settingsGrid.appendChild(localCardCtrl.card);

    // ── Row 1 Right: Card 2 — Remote Ollama ──
    const remoteCardCtrl = buildOllamaSettingsCard({
        getState, postBackendConfig, cfg,
        cardKey: "remote_ollama", title: "REMOTE OLLAMA", hostKey: "cloud", isRemote: true,
        urlField: "remote_ollama_url", runField: "remote_ollama_model", designField: "remote_design_model",
        defaultUrl: "", urlPlaceholder: "http://192.168.1.50:11434",
        runLabel: "Run Model", designLabel: "Design Model", allowOffRun: true
    });
    settingsGrid.appendChild(remoteCardCtrl.card);
    syncOpenSettingsModePills(getState());

    // ── Row 3 Full Width Bottom (appended after Row 2 cards): Local Asset Index ──
    const idxCard = document.createElement("div");
    idxCard.className = "ssg-sa-card ssg-sa-settings-full";
    idxCard.dataset.ssgSaCard = "index";
    idxCard.innerHTML = `<div style="color:${AW_CYAN};font-weight:700;font-size:11.5px;">LOCAL ASSET INDEX (METADATA-ONLY · DELTA SCAN)</div>`;
    const idxRow = document.createElement("div");
    idxRow.className = "ssg-sa-field";
    const idxStatus = document.createElement("span");
    idxStatus.style.cssText = "font-size:11px;color:#cbd5e1;";
    const renderIdxStats = (st) => {
        const s = st || getState().asset_index_stats || {};
        const parts = Object.entries(s.by_type || {}).map(([k, v]) => `${k}: ${v}`).join(" · ");
        idxStatus.textContent = `Indexed: ${s.total || 0} asset(s)${parts ? ` (${parts})` : ""}${s.elapsed_ms ? ` · ${s.elapsed_ms}ms` : ""}`;
    };
    renderIdxStats();
    const idxRefreshBtn = document.createElement("button");
    idxRefreshBtn.type = "button"; idxRefreshBtn.className = "ssg-sa-btn"; idxRefreshBtn.textContent = "↻ Refresh Index";
    idxRefreshBtn.onclick = async () => {
        idxRefreshBtn.disabled = true; idxRefreshBtn.textContent = "⏳ Scanning...";
        try {
            const r = await fetch("/ssg/assistant/index/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
            const st = await r.json();
            getState().asset_index_stats = st;
            renderIdxStats(st);
        } catch (err) { idxStatus.textContent = `Index refresh error: ${err.message}`; }
        finally { idxRefreshBtn.disabled = false; idxRefreshBtn.textContent = "↻ Refresh Index"; }
    };
    idxRow.append(idxStatus, idxRefreshBtn);
    idxCard.appendChild(idxRow);
    fetch("/ssg/assistant/index/status").then(r => r.json()).then(st => { getState().asset_index_stats = st; renderIdxStats(st); }).catch(() => {});
    localCardCtrl.queryModels();
    remoteCardCtrl.queryModels();

    // ── Row 2 Left: Feature Selectors (Vision QC, Self-Healing & Memory Sweeps) ──
    const togglesCard = document.createElement("div");
    togglesCard.className = "ssg-sa-card";
    togglesCard.dataset.ssgSaCard = "selectors";
    togglesCard.innerHTML = `<div style="color:${AW_CYAN};font-weight:700;font-size:11.5px;">VISION QC, SELF-HEALING &amp; MEMORY SWEEPS</div>`;
    [
        ["ram_sweep_enabled", "RAM Sweep Between Stages (keep_alive: 0 + gc.collect())"],
        ["enable_vlm_secondary", "VLM Secondary Audit (Run model on CPU/RAM after YOLO check)"],
        ["enable_physics_sanity_check", "Physics / Ground-Clipping Sanity Check (waist-deep holes, floating limbs, merged torsos)"],
        ["enable_pin_auto_adjust", "Chest Pin (x, y) Auto-Adjust (within safe bounds [0.12, 0.88])"],
        ["enable_zdepth_auto_swap", "Z-Depth (FG / MG / BG) Auto-Swap on perspective mismatch"],
        ["enable_catfishin_auto_route", "Catfishin' Pass Auto-Routing (dynamic Face / Hands / Feet toggles)"]
    ].forEach(([key, label]) => {
        const row = document.createElement("label");
        row.className = "ssg-sa-field"; row.style.cursor = "pointer";
        const span = document.createElement("span"); span.textContent = label;
        const cb = document.createElement("input");
        cb.type = "checkbox"; cb.checked = Boolean(cfg[key]); cb.style.accentColor = AW_CYAN;
        cb.onchange = () => postBackendConfig({ [key]: cb.checked });
        row.append(span, cb);
        togglesCard.appendChild(row);
    });
    settingsGrid.appendChild(togglesCard);

    // ── Row 2 Right: Two-Way Voice & Hands-Free Mobile Voice Relay ──
    const voiceCard = document.createElement("div");
    voiceCard.className = "ssg-sa-card";
    voiceCard.dataset.ssgSaCard = "voice";
    voiceCard.innerHTML = `<div style="color:${AW_CYAN};font-weight:700;font-size:11.5px;">TWO-WAY VOICE &amp; HANDS-FREE MOBILE VOICE RELAY</div>`;

    const provRow = document.createElement("div");
    provRow.className = "ssg-sa-field";
    provRow.innerHTML = `<span>Voice Provider</span>`;
    const provSel = document.createElement("select");
    provSel.className = "ssg-sa-select";
    provSel.style.width = "215px";
    VOICE_PROVIDER_OPTIONS.forEach(opt => {
        const o = document.createElement("option");
        o.value = opt.value; o.textContent = opt.label; o.selected = (cfg.voice_provider || "browser") === opt.value;
        provSel.appendChild(o);
    });
    provRow.appendChild(provSel);

    const vUrlRow = document.createElement("div");
    vUrlRow.className = "ssg-sa-field";
    vUrlRow.innerHTML = `<span>Voice Server URL</span>`;
    const vUrlWrap = document.createElement("div");
    vUrlWrap.style.cssText = "display:flex;gap:5px;align-items:center;min-width:0;";
    const vUrlIn = document.createElement("input");
    vUrlIn.className = "ssg-sa-input";
    vUrlIn.style.width = "165px";
    vUrlIn.placeholder = "http://127.0.0.1:8097";
    vUrlIn.value = cfg.voice_server_url || "";
    const vPingBtn = document.createElement("button");
    vPingBtn.type = "button"; vPingBtn.className = "ssg-sa-btn"; vPingBtn.textContent = "⚡ Ping";
    vUrlWrap.append(vUrlIn, vPingBtn);
    vUrlRow.appendChild(vUrlWrap);

    const vMetaRow = document.createElement("div");
    vMetaRow.className = "ssg-sa-field";
    vMetaRow.innerHTML = `<span>Voice &amp; API Key</span>`;
    const vMetaWrap = document.createElement("div");
    vMetaWrap.style.cssText = "display:flex;gap:5px;align-items:center;min-width:0;";
    const vNameIn = document.createElement("input");
    vNameIn.className = "ssg-sa-input"; vNameIn.style.width = "88px"; vNameIn.placeholder = "alloy"; vNameIn.value = cfg.voice_name || "alloy";
    const vKeyIn = document.createElement("input");
    vKeyIn.className = "ssg-sa-input"; vKeyIn.type = "password"; vKeyIn.style.width = "130px"; vKeyIn.placeholder = (cfg.voice_api_key_set || getState().voice_api_key_set) ? "•••••••• (saved)" : "Optional API Key"; vKeyIn.value = "";
    vMetaWrap.append(vNameIn, vKeyIn);
    vMetaRow.appendChild(vMetaWrap);

    const vAutoRow = document.createElement("label");
    vAutoRow.className = "ssg-sa-field"; vAutoRow.style.cursor = "pointer";
    const vAutoSpan = document.createElement("span"); vAutoSpan.textContent = "Voice Auto-Reply (speak Co-Pilot & command replies)";
    const vAutoCb = document.createElement("input");
    vAutoCb.type = "checkbox"; vAutoCb.checked = Boolean(cfg.voice_auto_reply); vAutoCb.style.accentColor = AW_CYAN;
    vAutoRow.append(vAutoSpan, vAutoCb);

    const vStatus = document.createElement("div");
    vStatus.style.cssText = "font-size:10.5px;color:#94a3b8;padding:4px 8px;background:#070A0F;border-radius:4px;border:1px solid #1E293B;";
    vStatus.textContent = "Browser Default active (zero dependencies). Open /ssg/assistant/voice on mobile for PTT relay.";

    const relayRow = document.createElement("div");
    relayRow.className = "ssg-sa-field";
    const getRelayUrl = () => {
        const detected = String(getState().mobile_voice_relay_url || "").trim();
        return detected || `${window.location.origin}/ssg/assistant/voice`;
    };
    const relayUrl = getRelayUrl();
    relayRow.innerHTML = `<span>Mobile Voice Relay</span>`;
    const relayWrap = document.createElement("div");
    relayWrap.style.cssText = "display:flex;gap:5px;align-items:center;flex:1;min-width:0;";
    const relayCode = document.createElement("code");
    relayCode.style.cssText = `font-size:10px;color:${AW_CYAN};background:#070A0F;padding:4px 6px;border-radius:4px;border:1px solid #1E293B;user-select:text;flex:1;min-width:0;overflow-x:auto;white-space:nowrap;`;
    relayCode.textContent = relayUrl;
    relayCode.title = relayUrl;
    const syncRelayUrl = () => {
        const cur = getRelayUrl();
        relayCode.textContent = cur;
        relayCode.title = cur;
    };
    const copyRelayBtn = document.createElement("button");
    copyRelayBtn.type = "button"; copyRelayBtn.className = "ssg-sa-btn"; copyRelayBtn.textContent = "📋 Copy";
    copyRelayBtn.style.flexShrink = "0";
    copyRelayBtn.onclick = async () => {
        const currentUrl = getRelayUrl();
        let copied = false;
        try {
            if (navigator.clipboard?.writeText) {
                await navigator.clipboard.writeText(currentUrl);
                copied = true;
            }
        } catch (_) { /* fall through to textarea fallback */ }
        if (!copied) {
            const ta = document.createElement("textarea");
            ta.value = currentUrl;
            ta.style.cssText = "position:fixed;opacity:0;pointer-events:none;";
            document.body.appendChild(ta);
            ta.select();
            try { copied = document.execCommand("copy"); } catch (_) {}
            ta.remove();
        }
        if (copied) {
            copyRelayBtn.textContent = "✔ Copied";
            setTimeout(() => { copyRelayBtn.textContent = "📋 Copy"; }, 1600);
        }
    };
    const openRelayBtn = document.createElement("button");
    openRelayBtn.type = "button"; openRelayBtn.className = "ssg-sa-btn"; openRelayBtn.textContent = "📱 Open";
    openRelayBtn.title = "Open to view the phone-friendly voice web app";
    openRelayBtn.style.flexShrink = "0";
    openRelayBtn.onclick = () => window.open("/ssg/assistant/voice", "_blank", "noopener");
    relayWrap.append(relayCode, copyRelayBtn, openRelayBtn);
    relayRow.appendChild(relayWrap);

    provSel.onchange = () => {
        if (provSel.value === "companion_bridge" && !vUrlIn.value.trim()) vUrlIn.value = "http://127.0.0.1:8097";
        postBackendConfig({ voice_provider: provSel.value, voice_server_url: vUrlIn.value.trim() });
    };
    vUrlIn.onchange = () => postBackendConfig({ voice_server_url: vUrlIn.value.trim() });
    vNameIn.onchange = () => postBackendConfig({ voice_name: vNameIn.value.trim() || "alloy" });
    vKeyIn.onchange = () => {
        const typedKey = vKeyIn.value.trim();
        if (typedKey) {
            postBackendConfig({ voice_api_key: typedKey });
            vKeyIn.value = "";
            vKeyIn.placeholder = "•••••••• (saved)";
        }
    };
    vAutoCb.onchange = () => postBackendConfig({ voice_auto_reply: vAutoCb.checked });
    vPingBtn.onclick = async () => {
        vStatus.style.color = AW_CYAN; vStatus.textContent = "Pinging configured voice endpoint...";
        try {
            const pingBody = { voice_provider: provSel.value, voice_server_url: vUrlIn.value.trim() };
            const typedKey = vKeyIn.value.trim();
            if (typedKey) pingBody.voice_api_key = typedKey;
            const r = await fetch("/ssg/assistant/voice/ping", {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify(pingBody)
            });
            const d = await r.json();
            vStatus.style.color = d.ok ? AW_EMERALD : AW_RED;
            vStatus.textContent = `${d.ok ? "✔" : "✖"} ${d.message} (${d.latency_ms ?? 0}ms)`;
        } catch (err) { vStatus.style.color = AW_RED; vStatus.textContent = `✖ Ping error: ${err.message}`; }
    };

    voiceCard.append(provRow, vUrlRow, vMetaRow, vAutoRow, vStatus, relayRow);
    settingsGrid.appendChild(voiceCard);
    // ── Row 3 Full Width Bottom: Local Asset Index ──
    settingsGrid.appendChild(idxCard);

    // ── Row 4 Full Width Bottom: Vision QC & Self-Healing Toggles ──
    const quickGuideCard = document.createElement("div");
    quickGuideCard.className = "ssg-sa-card ssg-sa-settings-full";
    quickGuideCard.dataset.ssgSaCard = "quick_guide";
    quickGuideCard.innerHTML = `<div style="color:${AW_CYAN};font-weight:700;font-size:11.5px;margin-bottom:4px;">VISION QC &amp; SELF-HEALING TOGGLES</div>
<ul style="margin:0;padding-left:18px;font-size:11px;line-height:1.5;color:#cbd5e1;display:flex;flex-direction:column;gap:4px;">
<li><strong style="color:#e2e8f0;">RAM Sweep Between Stages:</strong> Uncheck to keep your model warm for faster back-to-back replies. Keep checked to unload memory after each stage.</li>
<li><strong style="color:#e2e8f0;">VLM Secondary Audit:</strong> Runs your active Run model after YOLO to double-check framing, cast, and prompt adherence.</li>
<li><strong style="color:#e2e8f0;">Physics / Ground-Clipping Sanity Check:</strong> Flags waist-deep clipping, floating limbs, or merged torsos during audits.</li>
<li><strong style="color:#e2e8f0;">Chest Pin Auto-Adjust:</strong> Nudges overlapping regional chest pins (<code>x, y</code>) within safe bounds <code>[0.12, 0.88]</code> to separate characters.</li>
<li><strong style="color:#e2e8f0;">Z-Depth Auto-Swap:</strong> Reorders <code>FG / MG / BG</code> depth planes automatically when perspective looks inverted.</li>
<li><strong style="color:#e2e8f0;">Catfishin' Pass Auto-Routing:</strong> Dynamically toggles Face / Hands / Feet detailer passes based on what needs fixing.</li>
</ul>`;
    settingsGrid.appendChild(quickGuideCard);

    return async () => {
        syncRelayUrl();
        await Promise.all([localCardCtrl.queryModels(), remoteCardCtrl.queryModels()]);
        try {
            const stRes = await fetch("/ssg/assistant/index/status");
            if (stRes.ok) {
                const st = await stRes.json();
                getState().asset_index_stats = st;
                renderIdxStats(st);
            }
        } catch (_) {}
    };
}

export function renderAssistantCopilotTab(ctx, container) {
    const getState = ctx.getState;
    const postBackendConfig = ctx.postBackendConfig;
    const getCopilotHistory = ctx.getCopilotHistory;
    const setCopilotHistory = ctx.setCopilotHistory;
    const nextCopilotTurnSeq = ctx.nextCopilotTurnSeq;
    const getCopilotTurnSeq = ctx.getCopilotTurnSeq;
    const registerCopilotRenderer = ctx.registerCopilotRenderer;
    const unregisterCopilotRenderer = ctx.unregisterCopilotRenderer;
    const stopDesktopBargeInMonitor = ctx.stopDesktopBargeInMonitor;
    const stopAssistantSpeech = ctx.stopAssistantSpeech;
    const speakAssistantReply = ctx.speakAssistantReply;
    const createCopilotVoiceController = ctx.createCopilotVoiceController;
    const loadRefSheetIntoCopycat = ctx.loadRefSheetIntoCopycat;
    const applyAssistantCommandPlan = ctx.applyAssistantCommandPlan;
    const pushProposalToLipService = ctx.pushProposalToLipService;
    const collectCanvasGraphContext = ctx.collectCanvasGraphContext;
    const onRoutedModelUpdate = ctx.onRoutedModelUpdate;
    const appInstance = ctx.app;
    const topBar = document.createElement("div");
    topBar.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0;flex-wrap:wrap;";
    const badge = document.createElement("span");
    badge.setAttribute("data-ssg-sa-copilot-badge", "1");
    badge.style.cssText = `font-size:11px;color:${AW_CYAN};font-weight:700;`;
    const syncBadge = () => {
        const exec = resolveActiveExecMeta(getState());
        let liveFam = "";
        try {
            const liveCtx = typeof collectCanvasGraphContext === "function" ? collectCanvasGraphContext(appInstance) : null;
            const rawLiveFam = String(liveCtx?.active_family || "").trim();
            if (rawLiveFam && !["auto", "none", "unknown"].includes(rawLiveFam.toLowerCase())) {
                liveFam = rawLiveFam;
            }
        } catch (_) {}
        const activeFam = (liveFam || getState().bus_snapshot?.family_key || "sdxl_base").toUpperCase();
        badge.setAttribute("data-ssg-sa-active-fam", activeFam);
        badge.textContent = `CO-PILOT • ${exec.hostLabel} ${exec.modeLabel} (${exec.sizeTag}) • ${activeFam}`;
    };
    syncBadge();

    const rightControls = document.createElement("div");
    rightControls.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;";
    const openMicPill = document.createElement("button");
    openMicPill.type = "button";
    openMicPill.dataset.ssgSaOpenMic = "1";
    openMicPill.title = OPEN_MIC_TOOLTIP;
    const syncOpenMicPill = () => {
        const on = isOpenMicEnabled();
        openMicPill.className = `ssg-sa-voice-pill ${on ? "active" : ""}`;
        openMicPill.textContent = on ? "🎙 Open Mic: ON" : "🎙 Open Mic: OFF";
        openMicPill.title = OPEN_MIC_TOOLTIP;
    };
    syncOpenMicPill();
    openMicPill.onclick = () => {
        const next = setOpenMicEnabled(!isOpenMicEnabled());
        syncOpenMicPill();
        if (!next) stopDesktopBargeInMonitor();
    };
    const voicePill = document.createElement("button");
    voicePill.type = "button";
    const syncVoicePill = () => {
        const on = Boolean(getState().config?.voice_auto_reply);
        voicePill.className = `ssg-sa-voice-pill ${on ? "active" : ""}`;
        voicePill.textContent = on ? "🔊 Voice Reply: ON" : "🔇 Voice Reply: OFF";
    };
    syncVoicePill();
    voicePill.onclick = () => {
        postBackendConfig({ voice_auto_reply: !Boolean(getState().config?.voice_auto_reply) });
        syncVoicePill();
    };
    const ctxLabel = document.createElement("label");
    ctxLabel.style.cssText = "display:inline-flex;align-items:center;gap:4px;font-size:11px;color:#94a3b8;cursor:pointer;";
    const ctxCb = document.createElement("input");
    ctxCb.type = "checkbox"; ctxCb.checked = true; ctxCb.style.accentColor = AW_CYAN;
    ctxLabel.append(ctxCb, document.createTextNode("Include Bus Context"));

    const clearBtn = document.createElement("button");
    clearBtn.type = "button"; clearBtn.className = "ssg-sa-btn"; clearBtn.textContent = "Clear Chat";
    rightControls.append(openMicPill, voicePill, ctxLabel, clearBtn);
    topBar.append(badge, rightControls);

    const chatLog = document.createElement("div");
    chatLog.className = "ssg-sa-chat-log";

    const pushToast = document.createElement("div");
    pushToast.style.cssText = "font-size:11px;color:#94a3b8;min-height:16px;";

    const renderMessages = () => {
        chatLog.innerHTML = "";
        if (getCopilotHistory().length === 0) {
            const empty = document.createElement("div");
            empty.style.cssText = "color:#64748b;font-size:11.5px;padding:10px;";
            empty.textContent = "Issue full-pipeline commands (click a Quick-Fill chip or use the Mic) or brainstorm prompts with your local Ollama LLM (Zero VRAM).";
            chatLog.appendChild(empty);
            return;
        }
        for (const item of getCopilotHistory()) {
            const msgEl = document.createElement("div");
            msgEl.className = `ssg-sa-msg ${item.role}`;
            const header = document.createElement("div");
            header.style.cssText = `font-size:9.5px;font-weight:700;margin-bottom:4px;color:${item.role === "user" ? AW_CYAN : AW_EMERALD};`;
            header.textContent = item.role === "user" ? "YOU" : `SMART ASSISTANT (${item.model || "PIPELINE"})`;
            const body = document.createElement("div");
            body.textContent = item.content;
            msgEl.append(header, body);

            if (item.role === "assistant" && item.refSheetFolder) {
                const loadCcBtn = document.createElement("button");
                loadCcBtn.type = "button";
                loadCcBtn.className = "ssg-sa-btn";
                loadCcBtn.style.cssText = `margin-top:8px;border-color:${AW_CYAN};color:${AW_CYAN};`;
                loadCcBtn.textContent = "🎭 Quick-Load Ref Sheet into Copycat";
                loadCcBtn.onclick = async () => {
                    loadCcBtn.disabled = true;
                    try {
                        const res = await loadRefSheetIntoCopycat(item.refSheetFolder);
                        if (res.ok) {
                            const doneCnt = res.completed_angles ?? (res.loaded || []).length;
                            const totalCnt = res.total_angles ?? 6;
                            pushToast.style.color = doneCnt >= totalCnt ? AW_EMERALD : AW_CYAN;
                            pushToast.textContent = res.status || `Loaded ${doneCnt}/${totalCnt} final angle(s) from ${item.refSheetFolder} into Copycat.`;
                        } else {
                            pushToast.style.color = AW_AMBER;
                            pushToast.textContent = res.error || "Waiting on ref sheet images to finish rendering on disk.";
                        }
                    } finally {
                        loadCcBtn.disabled = false;
                    }
                };
                msgEl.appendChild(loadCcBtn);
            } else if (item.role === "assistant" && item.confirmSmallPayload) {
                const payload = item.confirmSmallPayload;
                const confirmBtn = document.createElement("button");
                confirmBtn.type = "button";
                confirmBtn.className = "ssg-sa-btn";
                confirmBtn.style.cssText = `margin-top:8px;border-color:${AW_AMBER};color:${AW_AMBER};background:rgba(245,158,11,.12);`;
                confirmBtn.textContent = payload.confirmed ? "✔ Continued on Small Model" : "⚡ Continue on Small Model";
                confirmBtn.disabled = Boolean(payload.confirmed);
                confirmBtn.onclick = () => {
                    if (payload.confirmed) return;
                    payload.confirmed = true;
                    confirmBtn.disabled = true;
                    confirmBtn.textContent = "✔ Continued on Small Model";
                    sendMessage(payload.original_message, "copilot", { forceSmall: true });
                };
                msgEl.appendChild(confirmBtn);
            } else if (item.role === "assistant" && item.proposal?.proposal_type === "fix_it_bundle") {
                const bundle = item.proposal;
                const fixBtn = document.createElement("button");
                fixBtn.type = "button";
                fixBtn.className = "ssg-sa-btn";
                fixBtn.style.cssText = `margin-top:8px;border-color:${AW_CYAN};color:${AW_CYAN};background:rgba(0,225,255,.12);`;
                fixBtn.textContent = bundle.confirmed ? "✔ Fix-It Bundle Applied" : `🔧 Confirm & Apply ${bundle.title || "Fix-It Bundle"}`;
                fixBtn.disabled = Boolean(bundle.confirmed);
                fixBtn.onclick = async () => {
                    if (bundle.confirmed) return;
                    fixBtn.disabled = true;
                    const execRes = await applyAssistantCommandPlan({ intent: "fix_it_apply", actions: bundle.actions || [] }, appInstance);
                    bundle.confirmed = true;
                    fixBtn.textContent = "✔ Fix-It Bundle Applied";
                    pushToast.style.color = AW_EMERALD;
                    pushToast.textContent = `Applied Fix-It Bundle: ${(execRes.applied || []).join(" · ") || "done"}`;
                };
                msgEl.appendChild(fixBtn);
            } else if (item.role === "assistant" && !item.isCommand && !item.pending && !item.isError) {
                const proposal = (item.proposal && typeof item.proposal === "object") ? item.proposal : null;
                const hasRegionalEntries = Boolean(
                    proposal?.regional &&
                    typeof proposal.regional === "object" &&
                    Object.values(proposal.regional).some(v => typeof v === "string" && v.trim().length > 0)
                );
                const hasPromptProposal = Boolean(
                    proposal && (
                        (typeof proposal.positive === "string" && proposal.positive.trim().length > 0) ||
                        (typeof proposal.negative === "string" && proposal.negative.trim().length > 0) ||
                        hasRegionalEntries
                    )
                );
                if (hasPromptProposal) {
                    const pushBtn = document.createElement("button");
                    pushBtn.type = "button";
                    pushBtn.className = "ssg-sa-btn";
                    pushBtn.style.cssText = `margin-top:8px;border-color:${AW_EMERALD};color:${AW_EMERALD};`;
                    pushBtn.textContent = "⚡ Push to Lip Service";
                    pushBtn.onclick = () => {
                        const res = pushProposalToLipService(proposal);
                        pushToast.style.color = res.ok ? AW_EMERALD : AW_AMBER;
                        pushToast.textContent = res.message;
                    };
                    msgEl.appendChild(pushBtn);
                }
            }
            chatLog.appendChild(msgEl);
        }
        scrollElementToBottom(chatLog);
    };

    const thisRenderer = () => {
        if (!chatLog.isConnected) {
            unregisterCopilotRenderer(thisRenderer);
            return;
        }
        renderMessages();
    };
    registerCopilotRenderer(thisRenderer);

    clearBtn.onclick = () => {
        nextCopilotTurnSeq();
        setCopilotHistory([]);
        stopAssistantSpeech();
        renderMessages();
    };

    const macroStrip = document.createElement("div");
    macroStrip.className = "ssg-sa-macro-strip";

    const inputRow = document.createElement("div");
    inputRow.style.cssText = "display:flex;gap:6px;flex-shrink:0;";
    const inputEl = document.createElement("textarea");
    inputEl.className = "ssg-sa-input";
    inputEl.rows = 2;
    inputEl.style.cssText = "flex:1;resize:none;";
    inputEl.placeholder = "Type or speak a pipeline command (e.g. Lock Vault, 2-Cast LoRAs #1 and #4, Ref Sheet) or brainstorm prompts... (Enter to send)";

    for (const macro of QUICK_FILL_MACROS) {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = macro.autoRun ? "ssg-sa-macro-chip is-autorun" : "ssg-sa-macro-chip";
        chip.textContent = macro.label;
        chip.title = macro.autoRun ? `${macro.template} (runs immediately)` : macro.template;
        chip.onclick = () => {
            inputEl.value = macro.template;
            if (macro.autoRun) {
                sendMessage(macro.template);
                return;
            }
            inputEl.focus();
            const len = inputEl.value.length;
            try { inputEl.setSelectionRange(len, len); } catch (_) {}
        };
        macroStrip.appendChild(chip);
    }

    const micBtn = document.createElement("button");
    micBtn.type = "button";
    micBtn.className = "ssg-sa-btn ssg-sa-mic-btn";
    micBtn.textContent = "🎙";
    micBtn.title = "Push-to-Talk Voice Command";

    const sendBtn = document.createElement("button");
    sendBtn.type = "button";
    sendBtn.className = "ssg-sa-btn";
    sendBtn.style.cssText = `min-width:88px;border-color:${AW_CYAN};color:${AW_CYAN};`;
    sendBtn.textContent = "Send ▶";

    const sendMessage = async (overrideText = null, source = "copilot", opts = {}) => {
        const forceSmall = Boolean(opts && opts.forceSmall);
        const text = String(overrideText !== null ? overrideText : inputEl.value).trim();
        if (!text || sendBtn.disabled) return;
        const mySeq = nextCopilotTurnSeq();
        stopAssistantSpeech();

        // Snapshot committed prior history BEFORE appending this turn so concurrent WS events
        // or failed turns can never shift the request history off by one.
        const priorHistory = buildCleanCopilotHistory(getCopilotHistory(), 12);
        const userItem = { role: "user", content: text };
        const pendingItem = { role: "assistant", content: "Thinking...", model: "RUNNING", pending: true, _seq: mySeq };
        const removePending = () => {
            const hist = getCopilotHistory();
            const idx = hist.indexOf(pendingItem);
            if (idx !== -1) hist.splice(idx, 1);
        };

        inputEl.value = "";
        getCopilotHistory().push(userItem, pendingItem);
        renderMessages();
        sendBtn.disabled = true;
        sendBtn.textContent = "Running...";
        try {
            if (!forceSmall) {
                const cmdRes = await fetch("/ssg/assistant/command", {
                    method: "POST",
                    cache: "no-store",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        command: text,
                        lane: getState().bus_snapshot?.lane || 1,
                        source,
                        graph_context: collectCanvasGraphContext(appInstance)
                    })
                });
                const cmdData = await cmdRes.json();
                if (mySeq !== getCopilotTurnSeq()) return;
                if (cmdData && cmdData.matched) {
                    const execRes = await applyAssistantCommandPlan(cmdData, appInstance);
                    if (mySeq !== getCopilotTurnSeq()) return;
                    removePending();
                    const appliedNote = execRes.applied?.length ? `\nApplied: ${execRes.applied.join(" · ")}` : "";
                    getCopilotHistory().push({
                        role: "assistant",
                        content: `${cmdData.reply || "Command executed."}${appliedNote}`,
                        model: `COMMAND:${(cmdData.intent || "EXEC").toUpperCase()}`,
                        isCommand: !Boolean(cmdData.proposal),
                        proposal: cmdData.proposal || null,
                        refSheetFolder: (!cmdData.awaiting_followup && cmdData.ref_sheet?.folder_name) ? cmdData.ref_sheet.folder_name : null
                    });
                    if (cmdData.intent === "command_list") {
                        pushToast.textContent = "";
                    } else {
                        pushToast.style.color = cmdData.generator_protected ? AW_AMBER : AW_EMERALD;
                        pushToast.textContent = cmdData.reply || "Pipeline command applied.";
                    }
                    renderMessages();
                    const openMicOn = isOpenMicEnabled();
                    const ttsRes = await speakAssistantReply(
                        cmdData.spoken_reply || cmdData.reply,
                        openMicOn ? {
                            onBargeIn: () => {
                                if (isOpenMicEnabled() && mySeq === getCopilotTurnSeq()) {
                                    sendBtn.disabled = false;
                                    sendBtn.textContent = "Send ▶";
                                    triggerVoiceMic();
                                }
                            }
                        } : {}
                    );
                    if (isOpenMicEnabled() && !ttsRes?.bargedIn && mySeq === getCopilotTurnSeq() && (cmdData.awaiting_followup || source === "voice")) {
                        triggerVoiceMic();
                    }
                    return;
                }
            }

            const gctx = collectCanvasGraphContext(appInstance);
            const r = await fetch("/ssg/assistant/chat", {
                method: "POST",
                cache: "no-store",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: text,
                    history: priorHistory,
                    include_bus: ctxCb.checked,
                    lane: getState().bus_snapshot?.lane || 1,
                    graph_context: gctx,
                    turn_seq: mySeq,
                    force_small: forceSmall
                })
            });
            const data = await r.json();
            if (mySeq !== getCopilotTurnSeq()) return;
            removePending();
            if (data && (data.active_model || data.model) && !data.deferred && !data.needs_confirm) {
                const routedMeta = {
                    active_host: data.active_host || data.host,
                    active_mode: data.active_mode || data.mode,
                    active_model: data.active_model || data.model,
                    active_model_size: data.active_model_size,
                    active_mode_pill: data.active_mode_pill,
                    active_use_gpu: data.use_gpu
                };
                if (typeof onRoutedModelUpdate === "function") {
                    onRoutedModelUpdate(routedMeta);
                } else {
                    const st = getState();
                    if (routedMeta.active_host) st.active_host = routedMeta.active_host;
                    if (routedMeta.active_mode) st.active_mode = routedMeta.active_mode;
                    if (routedMeta.active_model) st.active_model = routedMeta.active_model;
                    if (routedMeta.active_model_size) st.active_model_size = routedMeta.active_model_size;
                    if (routedMeta.active_mode_pill) st.active_mode_pill = routedMeta.active_mode_pill;
                    if (typeof routedMeta.active_use_gpu === "boolean") st.active_use_gpu = routedMeta.active_use_gpu;
                }
                syncBadge();
                syncOpenSettingsModePills(getState());
            }
            if (data.ok) {
                let toolNote = "";
                if (Array.isArray(data.client_actions) && data.client_actions.length > 0) {
                    const execRes = await applyAssistantCommandPlan({ actions: data.client_actions }, appInstance);
                    if (mySeq !== getCopilotTurnSeq()) return;
                    if (execRes.applied?.length) {
                        toolNote = `\n[Pilot Tools] ${execRes.applied.join(" · ")}`;
                        pushToast.style.color = AW_EMERALD;
                        pushToast.textContent = `Pilot tool applied: ${execRes.applied.join(" · ")}`;
                    }
                }
                const modeTag = data.use_gpu ? " [VRAM]" : "";
                getCopilotHistory().push({
                    role: "assistant",
                    content: `${data.reply || ""}${toolNote}`,
                    model: `${data.model || "OLLAMA"}${modeTag}`,
                    proposal: data.proposal || null,
                    confirmSmallPayload: (data.needs_confirm && data.confirm_small_payload) ? { ...data.confirm_small_payload } : null
                });
                renderMessages();
                const openMicOn = isOpenMicEnabled();
                const ttsRes = await speakAssistantReply(
                    data.spoken_reply || data.reply,
                    openMicOn ? {
                        onBargeIn: () => {
                            if (isOpenMicEnabled() && mySeq === getCopilotTurnSeq()) {
                                sendBtn.disabled = false;
                                sendBtn.textContent = "Send ▶";
                                triggerVoiceMic();
                            }
                        }
                    } : {}
                );
                if (isOpenMicEnabled() && source === "voice" && !ttsRes?.bargedIn && mySeq === getCopilotTurnSeq()) {
                    triggerVoiceMic();
                }
            } else {
                userItem.isError = true;
                getCopilotHistory().push({ role: "assistant", content: `Error: ${data.error || "Ollama call failed"}`, model: data.model || "offline", isError: true });
                renderMessages();
            }
        } catch (err) {
            removePending();
            if (mySeq === getCopilotTurnSeq()) {
                userItem.isError = true;
                getCopilotHistory().push({ role: "assistant", content: `Network error: ${err.message}`, model: "error", isError: true });
                renderMessages();
            }
        } finally {
            removePending();
            sendBtn.disabled = false;
            sendBtn.textContent = "Send ▶";
            renderMessages();
        }
    };

    const triggerVoiceMic = createCopilotVoiceController(inputEl, micBtn, pushToast, (spoken) => sendMessage(spoken, "voice"));
    micBtn.onclick = triggerVoiceMic;
    sendBtn.onclick = () => sendMessage();
    inputEl.onkeydown = (e) => {
        if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
    };
    inputRow.append(inputEl, micBtn, sendBtn);
    container.append(topBar, chatLog, pushToast, macroStrip, inputRow);
    renderMessages();
    return async () => {
        syncBadge();
        syncOpenMicPill();
        syncVoicePill();
        renderMessages();
    };
}

export function renderAssistantLogsTab(container) {
    let selectedRelPath = null;
    const topBar = document.createElement("div");
    topBar.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0;";
    const title = document.createElement("span");
    title.style.cssText = `font-size:11px;color:${AW_CYAN};font-weight:700;`;
    title.textContent = "HIERARCHICAL MARKDOWN LOGS (DATE / HOUR)";

    const actions = document.createElement("div");
    actions.style.cssText = "display:flex;gap:6px;";
    const refreshBtn = document.createElement("button");
    refreshBtn.type = "button"; refreshBtn.className = "ssg-sa-btn"; refreshBtn.textContent = "↻ Refresh";
    const clearOneBtn = document.createElement("button");
    clearOneBtn.type = "button"; clearOneBtn.className = "ssg-sa-btn"; clearOneBtn.textContent = "Delete Selected";
    const clearAllBtn = document.createElement("button");
    clearAllBtn.type = "button"; clearAllBtn.className = "ssg-sa-btn"; clearAllBtn.style.borderColor = AW_RED; clearAllBtn.style.color = AW_RED;
    clearAllBtn.textContent = "Clear All Logs";
    actions.append(refreshBtn, clearOneBtn, clearAllBtn);
    topBar.append(title, actions);

    const split = document.createElement("div");
    split.className = "ssg-sa-logs-split";
    const treeEl = document.createElement("div");
    treeEl.className = "ssg-sa-log-tree";
    const viewEl = document.createElement("div");
    viewEl.className = "ssg-sa-log-view";
    viewEl.textContent = "Select a run log on the left to inspect Markdown telemetry and captured workflow errors.";
    split.append(treeEl, viewEl);
    container.append(topBar, split);

    const openLog = async (relPath) => {
        selectedRelPath = relPath;
        viewEl.textContent = "Loading log...";
        try {
            const r = await fetch(`/ssg/assistant/logs/read?path=${encodeURIComponent(relPath)}`);
            const data = await r.json();
            viewEl.textContent = data.content || data.error || "(Empty log)";
        } catch (err) {
            viewEl.textContent = `Failed to read log: ${err.message}`;
        }
    };

    const loadTree = async () => {
        treeEl.innerHTML = `<div style="color:#64748b;font-size:11px;">Loading...</div>`;
        try {
            const r = await fetch("/ssg/assistant/logs");
            const data = await r.json();
            treeEl.innerHTML = "";
            const dates = data.dates || [];
            if (dates.length === 0) {
                treeEl.innerHTML = `<div style="color:#64748b;font-size:11px;padding:6px;">No assistant run logs recorded yet.</div>`;
                return;
            }
            for (const dObj of dates) {
                const dDet = document.createElement("details");
                dDet.open = true;
                dDet.style.marginBottom = "6px";
                const dSum = document.createElement("summary");
                dSum.style.cssText = `cursor:pointer;color:${AW_CYAN};font-weight:700;font-size:11px;padding:2px 0;`;
                dSum.textContent = `📅 ${dObj.date}`;
                dDet.appendChild(dSum);

                for (const hObj of (dObj.hours || [])) {
                    const hDet = document.createElement("details");
                    hDet.open = true;
                    hDet.style.paddingLeft = "12px";
                    const hSum = document.createElement("summary");
                    hSum.style.cssText = "cursor:pointer;color:#94a3b8;font-weight:700;font-size:10.5px;padding:2px 0;";
                    hSum.textContent = `🕒 ${hObj.hour}:00 (${(hObj.files || []).length})`;
                    hDet.appendChild(hSum);

                    for (const fObj of (hObj.files || [])) {
                        const fBtn = document.createElement("div");
                        fBtn.style.cssText = "padding:3px 6px 3px 14px;cursor:pointer;font-size:10.5px;color:#cbd5e1;border-radius:3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
                        fBtn.textContent = `📄 ${fObj.name}`;
                        fBtn.title = fObj.rel_path;
                        fBtn.onmouseenter = () => { fBtn.style.background = "rgba(0,225,255,0.12)"; };
                        fBtn.onmouseleave = () => { fBtn.style.background = "transparent"; };
                        fBtn.onclick = () => openLog(fObj.rel_path);
                        hDet.appendChild(fBtn);
                    }
                    dDet.appendChild(hDet);
                }
                treeEl.appendChild(dDet);
            }
        } catch (err) {
            treeEl.innerHTML = "";
            const errDiv = document.createElement("div");
            errDiv.style.cssText = `color:${AW_RED};font-size:11px;`;
            errDiv.textContent = "Error: " + (err?.message ?? err);
            treeEl.appendChild(errDiv);
        }
    };

    refreshBtn.onclick = loadTree;
    clearOneBtn.onclick = async () => {
        if (!selectedRelPath) return;
        await fetch("/ssg/assistant/logs/clear", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ path: selectedRelPath })
        });
        selectedRelPath = null;
        viewEl.textContent = "Deleted selected log.";
        loadTree();
    };
    clearAllBtn.onclick = async () => {
        await fetch("/ssg/assistant/logs/clear", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({})
        });
        selectedRelPath = null;
        viewEl.textContent = "All assistant logs cleared.";
        loadTree();
    };
    loadTree();
    return loadTree;
}
