// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_smart_assistant.js
// Status: Wireless 380px Deck Supervisor, Live WebSocket Terminal, Zero-Overhead
//         Lifecycle & Modal Orchestration (Modal CSS/Tabs & Command Engine
//         extracted to web/js/engines/ssg_smart_assistant_{modal,commands}.js)
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
    CHASSIS_WIDTH_DECK,
    createModalShell,
    suppressDomManifest,
    isNodeHardBypassed
} from "./ssg_module_ui.js";
import {
    sniffModelArchitecture,
    getTaxonomySpec,
    getSocketNodeForChannel
} from "./ssg_bus.js";
import { createEyeToggleButton, createFloatingPanelController } from "./engines/ssg_floating_panel.js";
import {
    RECOMMENDED_OLLAMA_MODEL,
    ensureAssistantStyles,
    isOpenMicEnabled,
    resolveActiveExecMeta,
    scrollElementToBottom,
    syncOpenSettingsModePills,
    renderAssistantSettingsTab,
    renderAssistantCopilotTab,
    renderAssistantLogsTab
} from "./engines/ssg_smart_assistant_modal.js";
import { createAssistantCommandEngine } from "./engines/ssg_smart_assistant_commands.js";

// ?? Pack 2 Capability Marker (consumed by Pack 1 HUD `A` toggle guard) ??
window.SSG_MODULES_INSTALLED = true;
try {
    window.dispatchEvent(new CustomEvent("ssg:modules_ready", { detail: { smart_assistant: true } }));
} catch (_) {}

const AW_CYAN = "#00E1FF";
const AW_EMERALD = "#00FF88";
const AW_AMBER = "#F59E0B";
const AW_RED = "#FF3B5C";

// Exact Lip Service dual-conditioning footprint (engines/ssg_lip_service_ui.js updateNodeFaceGeometry: 236 + 97 + 97 + 28 = 458)
const ASSISTANT_NODE_WIDTH = CHASSIS_WIDTH_DECK;
const ASSISTANT_DUAL_COND_HEIGHT = 458;

const STAGE_DEPTH_OPTIONS = ["Pass 0 Only", "Pass 0 + Detailer", "Full Pipeline"];
const PROMPT_ENHANCE_OPTIONS = ["Off", "Audit & Fix", "Enhance + Audit"];
const STRICTNESS_OPTIONS = ["Lenient", "Balanced", "Strict"];

const DEFAULT_STATE = {
    active: false,
    armed: true,
    assistant_mode: "run",
    stage_depth: "Pass 0 + Detailer",
    prompt_enhance: "Audit & Fix",
    strictness: "Balanced",
    max_retries: 3,
    compute_target: "CPU Only (Zero VRAM)",
    cpu_thread_mode: "physical",
    ram_sweep_enabled: true,
    ollama_url: "http://127.0.0.1:11434",
    ollama_model: RECOMMENDED_OLLAMA_MODEL,
    design_model: "",
    remote_ollama_url: "",
    remote_ollama_model: "",
    remote_design_model: "",
    auto_swap_on_queue: true,
    design_keep_alive: "5m",
    enable_vlm_secondary: true,
    enable_pin_auto_adjust: true,
    enable_zdepth_auto_swap: true,
    enable_catfishin_auto_route: true,
    enable_physics_sanity_check: true,
    voice_provider: "browser",
    voice_server_url: "",
    voice_api_key: "",
    voice_name: "alloy",
    voice_auto_reply: false
};

const ILLUSTRIOUS_TOKENS = [
    "illustrious", "ilxl", "illuxl", "noobai", "noob", "animagine",
    "wainsfw", "wai_nsfw", "hassaku", "rouwei", "chenkin", "janku",
    "plantmilk", "amanatsu", "konpa", "raemu", "obsession",
    "miaomiao", "ilustmix", "prefectillustrious", "prefect_illustrious",
    "novaanime", "nova_anime", "nova3dcg", "nova_3dcg", "kohaku",
    "derbypie", "sweetpie", "applepie", "cherrypie", "illustrious_pie",
    "illustrious_finetune", "cyberrealistic_il"
];
const ILLUSTRIOUS_BOUNDARY_RE = /(?:^|[^a-z0-9])(?:wai|il)(?:[^a-z0-9]|$)/i;

function matchesIllustriousHint(text) {
    const clean = String(text || "").trim().toLowerCase().replace(/\\/g, "/");
    if (!clean) return false;
    if (ILLUSTRIOUS_TOKENS.some(t => clean.includes(t)) || ILLUSTRIOUS_BOUNDARY_RE.test(clean)) {
        return true;
    }
    const specIl = getTaxonomySpec("illustrious_finetune");
    if (Array.isArray(specIl?.sniff_keywords)) {
        for (const kw of specIl.sniff_keywords) {
            const k = String(kw || "").trim().toLowerCase();
            if (!k) continue;
            if (k.length <= 3) {
                if (new RegExp(`(?:^|[^a-z0-9])${k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?:[^a-z0-9]|$)`, "i").test(clean)) return true;
            } else if (clean.includes(k)) {
                return true;
            }
        }
    }
    return false;
}

function resolveAssistantFamilyKey(rawFamily = "", modelHint = "", dialectHint = "") {
    const raw = String(rawFamily || "").trim().toLowerCase();
    const hint = String(modelHint || "").trim();
    const dial = String(dialectHint || "").trim().toLowerCase();
    if (raw.startsWith("illustrious") || matchesIllustriousHint(raw) || matchesIllustriousHint(hint)) {
        return "illustrious";
    }
    if (hint && hint !== "None") {
        const sniffed = String(sniffModelArchitecture(hint) || "").trim().toLowerCase();
        if (sniffed.startsWith("illustrious")) return "illustrious";
        if (sniffed && sniffed !== "sdxl_base") return sniffed;
    }
    if (raw && !["auto", "none", "unknown", "unfiltered", "sdxl_base"].includes(raw)) {
        return raw;
    }
    if ((dial.includes("booru") || dial.includes("danbooru")) && !raw.includes("pony") && !hint.toLowerCase().includes("pony")) {
        return "illustrious";
    }
    return raw || "sdxl_base";
}

function calcAssistantDeckInnerHeight(nodeH, widgetY = 10) {
    const totalH = Math.max(ASSISTANT_DUAL_COND_HEIGHT, Math.round(Number(nodeH) || ASSISTANT_DUAL_COND_HEIGHT));
    const topOffset = (typeof widgetY === "number" && Number.isFinite(widgetY) && widgetY > 0) ? widgetY : 10;
    return Math.max(240, totalH - topOffset - 10);
}

let _sharedState = {
    config: { ...DEFAULT_STATE },
    banner: "",
    level: "armed",
    generator_armed: false,
    effective_prompt_enhance: "Audit & Fix",
    terminal: [],
    bus_snapshot: { lane: 1, family_key: "sdxl_base", dialect: "prose", box_count: 0, lora_count: 0 }
};

let _copilotHistory = [];
let _copilotTurnSeq = 0;
let _activeCopilotRenderer = null;
const _copilotRenderers = new Set();
let _wsListenersInstalled = false;

function refreshOpenCopilotChat() {
    if (typeof _activeCopilotRenderer === "function") {
        try { _activeCopilotRenderer(); } catch (_) {}
    }
    for (const fn of Array.from(_copilotRenderers)) {
        if (fn === _activeCopilotRenderer) continue;
        try { fn(); } catch (_) {}
    }
}

function getAssistantNodes(appInstance = app) {
    return (appInstance?.graph?._nodes || []).filter(n => n && (n.type === "SSGSmartAssistant" || n.comfyClass === "SSGSmartAssistant"));
}

const ASSISTANT_REQUIRED_COMPANIONS = [
    { type: "SSGModelOmnibus", label: "Model Omnibus" },
    { type: "SSGLoraToolbox", label: "LoRA Toolbox" },
    { type: "SSGLipService", label: "Lip Service" },
    { type: "SSGHoldMyBeer", label: "Hold My Beer" }
];

function resolveAssistantCompanionLane(n) {
    if (!n) return null;
    const rawLane = n.properties?.bus_lane ?? n.lane;
    if (rawLane !== undefined && rawLane !== null && Number.isFinite(Number(rawLane))) {
        return Number(rawLane);
    }
    const ts = n.properties?.target_socket || n.widgets?.find(w => w.name === "target_socket")?.value;
    if (ts && ts !== "None" && ts !== "No Sockets Available" && ts !== "Unbound") {
        const sock = getSocketNodeForChannel(ts, n);
        if (sock?.properties?.bus_lane !== undefined && Number.isFinite(Number(sock.properties.bus_lane))) {
            return Number(sock.properties.bus_lane);
        }
    }
    return null;
}

function getMissingAssistantCompanions(node, appInstance = app) {
    const nodes = node?.graph?._nodes || appInstance?.graph?._nodes || [];
    const rawLane = _sharedState.bus_snapshot?.lane;
    const assistantLane = (rawLane !== undefined && rawLane !== null && Number.isFinite(Number(rawLane)) && Number(rawLane) > 0)
        ? Number(rawLane)
        : null;
    const missing = [];
    for (const req of ASSISTANT_REQUIRED_COMPANIONS) {
        const foundActive = nodes.some(n => {
            if (!n) return false;
            if (n.type !== req.type && n.comfyClass !== req.type) return false;
            if (n.mode === 4 || Boolean(n.properties?.bypassed) || isNodeHardBypassed(n)) return false;
            if (assistantLane !== null) {
                const cLane = resolveAssistantCompanionLane(n);
                if (cLane !== null && cLane > 0 && cLane !== assistantLane) return false;
            }
            return true;
        });
        if (!foundActive) {
            missing.push(req.label);
        }
    }
    return missing;
}

function isSmartAssistantActive(appInstance = app) {
    return getAssistantNodes(appInstance).length > 0;
}

function detectCanvasLipGeneratorArmed(appInstance = app) {
    for (const n of (appInstance?.graph?._nodes || [])) {
        if (!n) continue;
        if (n.type === "SSGLipService" || n.comfyClass === "SSGLipService" || n._ssgModuleId === "ssg_module_lip_service") {
            if (n.generatorEngine?.isArmed || n.chipEngine?.state?.generator_armed || n.properties?.ssg_deck_config?.current?.generator_state?.is_armed) {
                return true;
            }
        }
    }
    return Boolean(_sharedState.generator_armed);
}

function notifyAssistantStateChanged() {
    try {
        window.dispatchEvent(new CustomEvent("ssg:assistant_state_changed", { detail: { active: isSmartAssistantActive(app) } }));
    } catch (_) {}
}

const COMPACT_MODEL_NOISY_BASE_RE = /[-_](?:abliterated|uncensored|instruct|chat|it|gguf|hf|sft|dpo|rlhf|preview)(?=$|[-_])/gi;
const COMPACT_MODEL_NOISY_TAG_RE = /(?:^|[-_])(?:abliterated|uncensored|instruct|chat|it|gguf|hf|sft|dpo|rlhf|preview|latest)(?=$|[-_])/gi;

function formatCompactModelName(rawModel) {
    const original = String(rawModel || "").trim();
    if (!original) return "";
    const slashIdx = original.lastIndexOf("/");
    const withoutRepo = slashIdx >= 0 ? original.slice(slashIdx + 1) : original;
    if (!withoutRepo) return original;

    const colonIdx = withoutRepo.indexOf(":");
    let baseName = (colonIdx >= 0 ? withoutRepo.slice(0, colonIdx) : withoutRepo).replace(/\.gguf$/i, "");
    let tagPart = colonIdx >= 0 ? withoutRepo.slice(colonIdx + 1) : "";

    const cleanedBase = baseName
        .replace(COMPACT_MODEL_NOISY_BASE_RE, "")
        .replace(/[-_]{2,}/g, "-")
        .replace(/^[-_]+|[-_]+$/g, "");
    if (cleanedBase) baseName = cleanedBase;

    if (tagPart) {
        tagPart = tagPart
            .replace(COMPACT_MODEL_NOISY_TAG_RE, "")
            .replace(/[-_]{2,}/g, "-")
            .replace(/^[-_]+|[-_]+$/g, "");
    }

    const compact = tagPart ? `${baseName}:${tagPart}` : baseName;
    return compact || withoutRepo || original;
}

function formatAssistantBannerText(rawBanner, cfg = {}) {
    const raw = String(rawBanner || "").trim();
    if (!raw) return "";

    let formatted = raw;

    const knownModels = [cfg?.design_model, cfg?.ollama_model, cfg?.remote_design_model, cfg?.remote_ollama_model]
        .map(m => String(m || "").trim())
        .filter(Boolean)
        .sort((a, b) => b.length - a.length);
    for (const modelStr of knownModels) {
        const compact = formatCompactModelName(modelStr);
        if (!compact || compact === modelStr) continue;
        const esc = modelStr.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        formatted = formatted.replace(new RegExp(esc, "gi"), (match) => {
            const isAllUpper = match === match.toUpperCase() && match !== match.toLowerCase();
            return isAllUpper ? compact.toUpperCase() : compact;
        });
    }

    formatted = formatted.replace(
        /\b(?:[A-Za-z0-9._-]+\/)+(?:[A-Za-z0-9._-]+:[A-Za-z0-9._-]*[A-Za-z0-9_]|[A-Za-z0-9._-]*[-_0-9][A-Za-z0-9._-]*[A-Za-z0-9_])\b|\b[A-Za-z0-9._-]+:[A-Za-z0-9._-]*[A-Za-z0-9_]\b/g,
        (token) => {
            if (/^\d+(?:[:/]\d+)+$/.test(token)) return token;
            const compact = formatCompactModelName(token);
            if (!compact) return token;
            const isAllUpper = token === token.toUpperCase() && token !== token.toLowerCase();
            return isAllUpper ? compact.toUpperCase() : compact;
        }
    );

    return formatted;
}

function renderAllAssistantNodes() {
    for (const node of getAssistantNodes(app)) {
        if (typeof node._ssgRenderAssistantFace === "function") node._ssgRenderAssistantFace();
    }
    syncOpenSettingsModePills(_sharedState);
}

async function fetchBackendState() {
    try {
        const res = await fetch("/ssg/assistant/state");
        if (!res.ok) return _sharedState;
        const data = await res.json();
        if (data && typeof data === "object") {
            _sharedState = {
                ..._sharedState, ...data,
                config: { ...DEFAULT_STATE, ...(data.config || {}) },
                terminal: Array.isArray(data.terminal) ? data.terminal : _sharedState.terminal
            };
            renderAllAssistantNodes();
        }
    } catch (_) {}
    return _sharedState;
}

async function postBackendConfig(updates) {
    _sharedState.config = { ..._sharedState.config, ...updates };
    if (updates && typeof updates === "object") {
        const routingKeys = ["ollama_url", "ollama_model", "design_model", "remote_ollama_url", "remote_ollama_model", "remote_design_model", "auto_swap_on_queue", "assistant_mode"];
        if (routingKeys.some(k => k in updates)) {
            delete _sharedState.active_host;
            delete _sharedState.active_mode;
            delete _sharedState.active_model;
            delete _sharedState.active_mode_pill;
            if ("remote_ollama_url" in updates || "remote_ollama_model" in updates || "remote_design_model" in updates) {
                _sharedState.remote_fallback_active = false;
            }
        }
    }
    for (const node of getAssistantNodes(app)) {
        const cfgW = node.widgets?.find(w => w.name === "deck_config");
        const serialized = JSON.stringify(_sharedState.config);
        if (cfgW) {
            if (typeof cfgW.setValue === "function") cfgW.setValue(serialized);
            else cfgW.value = serialized;
        }
        node.properties = node.properties || {};
        node.properties.ssg_assistant_config = { ..._sharedState.config };
    }
    renderAllAssistantNodes();
    try {
        const res = await fetch("/ssg/assistant/state", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(updates)
        });
        if (res.ok) {
            const data = await res.json();
            if (data && typeof data === "object") {
                _sharedState = {
                    ..._sharedState, ...data,
                    config: { ...DEFAULT_STATE, ...(data.config || {}) },
                    terminal: Array.isArray(data.terminal) ? data.terminal : _sharedState.terminal
                };
                renderAllAssistantNodes();
            }
        }
    } catch (_) {}
    return _sharedState;
}

const commandEngine = createAssistantCommandEngine({
    getApp: () => app,
    getState: () => _sharedState,
    setState: (next) => { _sharedState = next; },
    getDefaultState: () => DEFAULT_STATE,
    postBackendConfig,
    renderAllAssistantNodes,
    fetchBackendState,
    detectCanvasLipGeneratorArmed,
    resolveAssistantFamilyKey,
    speakAssistantReply: (text, opts) => speakAssistantReply(text, opts)
});

window.SSG_CommandOverrideSnapshot = commandEngine.CommandOverrideSnapshot;
window.SSG_restoreActiveCommandSnapshot = commandEngine.restoreActiveCommandSnapshot;

let _activeTtsAudio = null;
let _activeTtsUrl = null;
let _activeTtsAbort = null;
let _activeTtsResolve = null;
let _ttsSpeakSeq = 0;
let _desktopBargeInStream = null;
let _desktopBargeInCtx = null;
let _desktopBargeInRaf = null;
let _desktopIsSpeaking = false;
let _desktopBargedIn = false;

function stopDesktopBargeInMonitor() {
    if (_desktopBargeInRaf) {
        try { cancelAnimationFrame(_desktopBargeInRaf); } catch (_) {}
        _desktopBargeInRaf = null;
    }
    if (_desktopBargeInStream) {
        try { _desktopBargeInStream.getTracks().forEach(t => t.stop()); } catch (_) {}
        _desktopBargeInStream = null;
    }
    if (_desktopBargeInCtx) {
        try { _desktopBargeInCtx.close(); } catch (_) {}
        _desktopBargeInCtx = null;
    }
}

async function startDesktopBargeInMonitor(onBargeIn) {
    stopDesktopBargeInMonitor();
    if (!isOpenMicEnabled() || typeof onBargeIn !== "function") return;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
        });
        if (!_desktopIsSpeaking || !isOpenMicEnabled()) {
            stream.getTracks().forEach(t => t.stop());
            return;
        }
        _desktopBargeInStream = stream;
        _desktopBargeInCtx = new AC();
        const src = _desktopBargeInCtx.createMediaStreamSource(stream);
        const analyser = _desktopBargeInCtx.createAnalyser();
        analyser.fftSize = 512;
        src.connect(analyser);
        const buf = new Float32Array(analyser.fftSize);
        let hotFrames = 0;
        const startedAt = Date.now();
        const tick = () => {
            if (!_desktopIsSpeaking || !_desktopBargeInCtx || !isOpenMicEnabled()) {
                stopDesktopBargeInMonitor();
                return;
            }
            analyser.getFloatTimeDomainData(buf);
            let sum = 0;
            for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
            const rms = Math.sqrt(sum / buf.length);
            if (Date.now() - startedAt > 350 && rms > 0.065) {
                hotFrames += 1;
                if (hotFrames >= 4) {
                    _desktopBargedIn = true;
                    stopAssistantSpeech();
                    onBargeIn();
                    return;
                }
            } else {
                hotFrames = Math.max(0, hotFrames - 1);
            }
            _desktopBargeInRaf = requestAnimationFrame(tick);
        };
        _desktopBargeInRaf = requestAnimationFrame(tick);
    } catch (_) {}
}

function stopAssistantSpeech() {
    _ttsSpeakSeq += 1;
    _desktopIsSpeaking = false;
    stopDesktopBargeInMonitor();
    if (_activeTtsAbort) {
        try { _activeTtsAbort.abort(); } catch (_) {}
        _activeTtsAbort = null;
    }
    if (_activeTtsAudio) {
        try {
            _activeTtsAudio.onended = null;
            _activeTtsAudio.onerror = null;
            _activeTtsAudio.pause();
            _activeTtsAudio.removeAttribute("src");
        } catch (_) {}
        _activeTtsAudio = null;
    }
    if (_activeTtsUrl) {
        try { URL.revokeObjectURL(_activeTtsUrl); } catch (_) {}
        _activeTtsUrl = null;
    }
    try {
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    } catch (_) {}
    if (_activeTtsResolve) {
        const fn = _activeTtsResolve;
        _activeTtsResolve = null;
        fn({ ok: false, bargedIn: _desktopBargedIn });
    }
}

async function speakAssistantReply(text, opts = {}) {
    const clean = String(text || "").trim();
    if (!clean || !_sharedState.config?.voice_auto_reply) return { ok: false, bargedIn: false };
    stopAssistantSpeech();
    const myTtsSeq = _ttsSpeakSeq;
    _desktopBargedIn = false;
    _desktopIsSpeaking = true;
    const onBargeIn = (isOpenMicEnabled() && typeof opts?.onBargeIn === "function") ? opts.onBargeIn : null;
    if (onBargeIn) startDesktopBargeInMonitor(onBargeIn);
    const provider = _sharedState.config?.voice_provider || "browser";
    if (provider !== "browser") {
        const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
        _activeTtsAbort = controller;
        try {
            const res = await fetch(`/ssg/assistant/tts?seq=${myTtsSeq}&t=${Date.now()}`, {
                method: "POST",
                cache: "no-store",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: clean }),
                signal: controller ? controller.signal : undefined
            });
            if (myTtsSeq !== _ttsSpeakSeq) { stopDesktopBargeInMonitor(); _desktopIsSpeaking = false; return { ok: false, bargedIn: _desktopBargedIn }; }
            const ctype = (res.headers.get("Content-Type") || "").toLowerCase();
            if (res.ok && !ctype.includes("application/json")) {
                const blob = await res.blob();
                if (_activeTtsAbort === controller) _activeTtsAbort = null;
                if (myTtsSeq !== _ttsSpeakSeq || !blob || blob.size === 0) { stopDesktopBargeInMonitor(); _desktopIsSpeaking = false; return { ok: false, bargedIn: _desktopBargedIn }; }
                const url = URL.createObjectURL(blob);
                const audio = new Audio(url);
                _activeTtsAudio = audio;
                _activeTtsUrl = url;
                return await new Promise((resolve) => {
                    _activeTtsResolve = resolve;
                    const done = (ok = true) => {
                        stopDesktopBargeInMonitor();
                        _desktopIsSpeaking = false;
                        if (_activeTtsUrl === url) _activeTtsUrl = null;
                        if (_activeTtsAudio === audio) _activeTtsAudio = null;
                        try { URL.revokeObjectURL(url); } catch (_) {}
                        if (_activeTtsResolve === resolve) { _activeTtsResolve = null; resolve({ ok, bargedIn: _desktopBargedIn }); }
                    };
                    audio.onended = () => done(true);
                    audio.onerror = () => done(false);
                    audio.play().catch(() => done(false));
                });
            }
        } catch (_) {
            if (_activeTtsAbort === controller) _activeTtsAbort = null;
            if (myTtsSeq !== _ttsSpeakSeq) { stopDesktopBargeInMonitor(); _desktopIsSpeaking = false; return { ok: false, bargedIn: _desktopBargedIn }; }
        } finally {
            if (_activeTtsAbort === controller) _activeTtsAbort = null;
        }
    }
    if (myTtsSeq !== _ttsSpeakSeq) { stopDesktopBargeInMonitor(); _desktopIsSpeaking = false; return { ok: false, bargedIn: _desktopBargedIn }; }
    if ("speechSynthesis" in window) {
        return await new Promise((resolve) => {
            _activeTtsResolve = resolve;
            const done = (ok = true) => {
                stopDesktopBargeInMonitor();
                _desktopIsSpeaking = false;
                if (_activeTtsResolve === resolve) { _activeTtsResolve = null; resolve({ ok, bargedIn: _desktopBargedIn }); }
            };
            try {
                window.speechSynthesis.cancel();
                const utt = new SpeechSynthesisUtterance(clean.slice(0, 320));
                utt.rate = 1.05;
                utt.onend = () => done(true);
                utt.onerror = () => done(false);
                window.speechSynthesis.speak(utt);
            } catch (_) {
                done(false);
            }
        });
    }
    stopDesktopBargeInMonitor();
    _desktopIsSpeaking = false;
    return { ok: false, bargedIn: _desktopBargedIn };
}

function createCopilotVoiceController(inputEl, micBtn, toastEl, onTranscriptReady) {
    let listening = false;
    let recognition = null;
    let recorder = null;
    let chunks = [];

    const setRec = (active) => {
        listening = active;
        micBtn.classList.toggle("recording", active);
        micBtn.title = active ? "Listening... Click to stop & send" : "Push-to-Talk Voice Command";
    };

    const startBrowserStt = () => {
        stopAssistantSpeech();
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) {
            toastEl.style.color = AW_AMBER;
            toastEl.textContent = "Browser SpeechRecognition unavailable — configure Custom STT or use Mobile Voice Relay (/ssg/assistant/voice).";
            return;
        }
        recognition = new SR();
        recognition.lang = "en-US";
        recognition.interimResults = true;
        recognition.continuous = false;
        let finalTranscript = "";
        recognition.onstart = () => { setRec(true); toastEl.style.color = AW_CYAN; toastEl.textContent = "Listening (Browser STT)..."; };
        recognition.onspeechstart = () => { stopAssistantSpeech(); };
        recognition.onresult = (ev) => {
            stopAssistantSpeech();
            let interim = "";
            for (let i = ev.resultIndex; i < ev.results.length; i++) {
                const t = ev.results[i][0].transcript;
                if (ev.results[i].isFinal) finalTranscript += t;
                else interim += t;
            }
            inputEl.value = (finalTranscript + " " + interim).trim();
        };
        recognition.onerror = (ev) => { setRec(false); toastEl.style.color = AW_AMBER; toastEl.textContent = `Mic error: ${ev.error}`; };
        recognition.onend = () => {
            setRec(false);
            const finalText = (finalTranscript || inputEl.value || "").trim();
            if (finalText) onTranscriptReady(finalText);
        };
        recognition.start();
    };

    const toggleRemoteStt = async () => {
        stopAssistantSpeech();
        if (listening && recorder) { recorder.stop(); return; }
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            chunks = [];
            recorder = new MediaRecorder(stream);
            recorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
            recorder.onstop = async () => {
                stream.getTracks().forEach(t => t.stop());
                setRec(false);
                toastEl.style.color = AW_CYAN;
                toastEl.textContent = "Transcribing audio via configured STT server...";
                const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
                const fd = new FormData();
                fd.append("file", blob, "voice.webm");
                try {
                    const r = await fetch("/ssg/assistant/stt", { method: "POST", body: fd });
                    const d = await r.json();
                    if (d.ok && d.text) { inputEl.value = d.text; onTranscriptReady(d.text); }
                    else { toastEl.style.color = AW_RED; toastEl.textContent = `STT error: ${d.error || "no transcript"}`; }
                } catch (err) { toastEl.style.color = AW_RED; toastEl.textContent = `STT failed: ${err.message}`; }
            };
            recorder.start();
            setRec(true);
            toastEl.style.color = AW_CYAN;
            toastEl.textContent = "Recording... click mic again to transcribe & send.";
        } catch (_) {
            startBrowserStt();
        }
    };

    return () => {
        const provider = _sharedState.config?.voice_provider || "browser";
        if (provider !== "browser" && navigator.mediaDevices && window.MediaRecorder) {
            toggleRemoteStt();
            return;
        }
        if (listening && recognition) { try { recognition.stop(); } catch (_) {} return; }
        startBrowserStt();
    };
}

function toggleSmartAssistantOnCanvas(appInstance = app, hudEl = null) {
    const activeApp = appInstance || app;
    const graph = activeApp?.graph;
    if (!graph) return false;
    const existing = getAssistantNodes(activeApp);
    if (existing.length > 0) {
        for (const n of existing) graph.remove(n);
        graph.setDirtyCanvas(true, true);
        postBackendConfig({ active: false });
        notifyAssistantStateChanged();
        return false;
    }

    const LiteGraphRef = window.LiteGraph;
    if (!LiteGraphRef || typeof LiteGraphRef.createNode !== "function") return false;
    const node = LiteGraphRef.createNode("SSGSmartAssistant");
    if (!node) return false;

    const ds = activeApp.canvas?.ds;
    const scale = ds?.scale || 1;
    const offset = ds?.offset || [0, 0];
    let screenX = Math.max(40, window.innerWidth - 740);
    let screenY = 90;
    if (hudEl && typeof hudEl.getBoundingClientRect === "function") {
        const rect = hudEl.getBoundingClientRect();
        if (rect.width > 0) {
            screenX = rect.left > CHASSIS_WIDTH_DECK + 40 ? rect.left - CHASSIS_WIDTH_DECK - 24 : rect.right + 24;
            screenY = Math.max(60, rect.top);
        }
    }
    node.pos = [(screenX / scale) - offset[0], (screenY / scale) - offset[1]];
    node.size = [ASSISTANT_NODE_WIDTH, ASSISTANT_DUAL_COND_HEIGHT];
    graph.add(node);
    if (typeof node._ssgSyncDeckGeometry === "function") node._ssgSyncDeckGeometry(node.size);
    graph.setDirtyCanvas(true, true);
    postBackendConfig({ active: true });
    notifyAssistantStateChanged();
    return true;
}

window.SSG_toggleSmartAssistant = toggleSmartAssistantOnCanvas;
window.SSG_isSmartAssistantActive = isSmartAssistantActive;

function buildAssistantModalContext() {
    return {
        app,
        defaultState: DEFAULT_STATE,
        getState: () => _sharedState,
        postBackendConfig,
        getCopilotHistory: () => _copilotHistory,
        setCopilotHistory: (next) => { _copilotHistory = Array.isArray(next) ? next : []; },
        nextCopilotTurnSeq: () => { _copilotTurnSeq += 1; return _copilotTurnSeq; },
        getCopilotTurnSeq: () => _copilotTurnSeq,
        registerCopilotRenderer: (fn) => {
            _copilotRenderers.add(fn);
            _activeCopilotRenderer = fn;
        },
        unregisterCopilotRenderer: (fn) => {
            _copilotRenderers.delete(fn);
            if (_activeCopilotRenderer === fn) _activeCopilotRenderer = null;
        },
        stopDesktopBargeInMonitor,
        stopAssistantSpeech,
        speakAssistantReply,
        createCopilotVoiceController,
        loadRefSheetIntoCopycat: commandEngine.loadRefSheetIntoCopycat,
        applyAssistantCommandPlan: commandEngine.applyAssistantCommandPlan,
        pushProposalToLipService: commandEngine.pushProposalToLipService,
        collectCanvasGraphContext: commandEngine.collectCanvasGraphContext,
        onRoutedModelUpdate: (meta) => {
            if (!meta || typeof meta !== "object") return;
            if (meta.active_host) _sharedState.active_host = meta.active_host;
            if (meta.active_mode) _sharedState.active_mode = meta.active_mode;
            if (meta.active_model) _sharedState.active_model = meta.active_model;
            if (meta.active_model_size) _sharedState.active_model_size = meta.active_model_size;
            if (meta.active_mode_pill) _sharedState.active_mode_pill = meta.active_mode_pill;
            if (typeof meta.active_use_gpu === "boolean") _sharedState.active_use_gpu = meta.active_use_gpu;
            renderAllAssistantNodes();
        }
    };
}

function openAssistantModal(node, initialTab = "copilot") {
    ensureAssistantStyles();
    const lane = _sharedState.bus_snapshot?.lane || 1;
    const exec = resolveActiveExecMeta(_sharedState);
    const targetBadge = `${exec.hostLabel} • ${exec.modeLabel} (${exec.sizeTag})`;
    const shell = createModalShell("SSG SMART ASSISTANT", lane, targetBadge, null, null, {
        manualId: "smart_assistant",
        manualTitle: "Smart Assistant"
    });
    const shellArchBadge = shell?.win?.querySelector?.(".ssg-deck-arch-chip");
    if (shellArchBadge) {
        shellArchBadge.setAttribute("data-ssg-sa-shell-badge", "1");
        shellArchBadge.title = `Active ${exec.host === "cloud" ? "Remote" : "Local"} model: ${exec.model}`;
    }
    const contentRoot = shell?.body || shell?.content || shell?.win;
    if (!contentRoot) return;
    if (shell?.sidebar) shell.sidebar.style.display = "none";
    contentRoot.innerHTML = "";
    contentRoot.style.display = "flex";
    contentRoot.style.flexDirection = "row";
    contentRoot.style.overflow = "hidden";
    contentRoot.style.flex = "1";
    contentRoot.style.minHeight = "0";
    contentRoot.style.minWidth = "0";

    let activeTabRefreshFn = null;
    if (shell?.actionsGroup) {
        const modalRefreshBtn = document.createElement("button");
        modalRefreshBtn.type = "button";
        modalRefreshBtn.className = "ssg-deck-reset-btn";
        modalRefreshBtn.dataset.ssgSaModalRefresh = "1";
        modalRefreshBtn.innerHTML = `<span>↻</span><span>REFRESH</span>`;
        modalRefreshBtn.title = "Refresh Smart Assistant dropdowns, Ollama models, and state";
        modalRefreshBtn.addEventListener("mouseenter", () => {
            modalRefreshBtn.style.color = AW_CYAN;
            modalRefreshBtn.style.borderColor = "rgba(0, 225, 255, 0.45)";
            modalRefreshBtn.style.background = "rgba(0, 225, 255, 0.10)";
        });
        modalRefreshBtn.addEventListener("mouseleave", () => {
            modalRefreshBtn.style.color = "";
            modalRefreshBtn.style.borderColor = "";
            modalRefreshBtn.style.background = "";
        });
        modalRefreshBtn.addEventListener("click", async (e) => {
            e.stopPropagation();
            if (modalRefreshBtn.disabled) return;
            modalRefreshBtn.disabled = true;
            modalRefreshBtn.innerHTML = `<span>⏳</span><span>REFRESH</span>`;
            try {
                await fetchBackendState();
                if (typeof activeTabRefreshFn === "function") {
                    await activeTabRefreshFn();
                }
            } finally {
                modalRefreshBtn.disabled = false;
                modalRefreshBtn.innerHTML = `<span>↻</span><span>REFRESH</span>`;
            }
        });
        shell.actionsGroup.insertBefore(modalRefreshBtn, shell.actionsGroup.firstChild);
    }

    const tabsBar = document.createElement("div");
    tabsBar.className = "ssg-sa-modal-tabs";
    const tabBody = document.createElement("div");
    tabBody.className = "ssg-sa-tab-body";

    const tabDefs = [
        { id: "copilot", label: "💬 Co-Pilot Chat" },
        { id: "settings", label: "⚙ Advanced Settings" },
        { id: "logs", label: "📜 Log Viewer" }
    ];
    let activeTab = initialTab;
    const tabBtns = {};

    const renderActiveTab = () => {
        Object.entries(tabBtns).forEach(([id, btn]) => btn.classList.toggle("active", id === activeTab));
        tabBody.innerHTML = "";
        tabBody.style.overflowY = "";
        tabBody.style.overflowX = "hidden";
        activeTabRefreshFn = null;
        const modalCtx = buildAssistantModalContext();
        if (activeTab === "copilot") {
            activeTabRefreshFn = renderAssistantCopilotTab(modalCtx, tabBody);
        } else if (activeTab === "settings") {
            activeTabRefreshFn = renderAssistantSettingsTab(modalCtx, tabBody);
        } else {
            activeTabRefreshFn = renderAssistantLogsTab(tabBody);
        }
    };

    for (const def of tabDefs) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ssg-sa-tab-btn";
        btn.textContent = def.label;
        btn.onclick = () => { activeTab = def.id; renderActiveTab(); };
        tabBtns[def.id] = btn;
        tabsBar.appendChild(btn);
    }

    contentRoot.appendChild(tabsBar);
    contentRoot.appendChild(tabBody);
    renderActiveTab();
}

function buildAssistantNodeFace(node) {
    ensureAssistantStyles();
    suppressDomManifest(node, ["deck_config"]);
    while (node.inputs && node.inputs.length > 0) node.removeInput(0);
    while (node.outputs && node.outputs.length > 0) node.removeOutput(0);

    const root = document.createElement("div");
    root.className = "ssg-sa-deck";

    const topBar = document.createElement("div");
    topBar.className = "ssg-sa-topbar";
    const settingsBtn = document.createElement("button");
    settingsBtn.type = "button";
    settingsBtn.className = "ssg-sa-btn ssg-sa-btn-settings";
    settingsBtn.textContent = "⚙ Advanced Settings";
    settingsBtn.onclick = (e) => { e.stopPropagation(); openAssistantModal(node, "copilot"); };

    if (!node._ssgChatPanel) {
        let panelRefresh = null;
        node._ssgChatPanel = createFloatingPanelController({
            node,
            panelKey: `smart_assistant:${node.id ?? "0"}`,
            propKey: "ssg_floating_chat_panel",
            title: "SSG Smart Assistant — Live Chat",
            subtitle: `B${_sharedState.bus_snapshot?.lane || 1}`,
            defaultRect: { x: null, y: 84, width: 460, height: 520 },
            minWidth: 320,
            minHeight: 260,
            onMountBody: (bodyEl) => {
                bodyEl.style.overflow = "hidden";
                bodyEl.style.display = "flex";
                bodyEl.style.flexDirection = "column";
                panelRefresh = renderAssistantCopilotTab(buildAssistantModalContext(), bodyEl);
            },
            onRefreshBody: () => {
                node._ssgChatPanel?.setSubtitle?.(`B${_sharedState.bus_snapshot?.lane || 1}`);
                if (typeof panelRefresh === "function") panelRefresh();
            }
        });
    }
    const chatEyeBtn = createEyeToggleButton({
        isOpen: Boolean(node._ssgChatPanel?.getState?.()?.open),
        title: "Pop out / close floating Live Chat panel",
        onToggle: () => node._ssgChatPanel?.toggle?.()
    });
    node._ssgChatPanel?.bindEyeButton?.(chatEyeBtn);

    const powerBtn = document.createElement("button");
    powerBtn.type = "button";
    powerBtn.className = "ssg-sa-btn ssg-sa-power is-armed";
    powerBtn.textContent = "● ARMED";
    powerBtn.onclick = (e) => {
        e.stopPropagation();
        const missing = getMissingAssistantCompanions(node, app);
        if (missing.length > 0) {
            if (typeof node._ssgRenderAssistantFace === "function") {
                node._ssgRenderAssistantFace();
            }
            console.warn(`[SSG Smart Assistant] Engagement blocked — missing/inactive required module(s): ${missing.join(", ")}`);
            return;
        }
        postBackendConfig({ active: true, armed: !Boolean(_sharedState.config.armed) });
    };
    topBar.append(settingsBtn, chatEyeBtn, powerBtn);

    const bannerEl = document.createElement("div");
    bannerEl.className = "ssg-sa-banner lvl-armed";
    const bannerTextEl = document.createElement("span");
    bannerTextEl.className = "ssg-sa-banner-text";
    bannerTextEl.textContent = formatAssistantBannerText(_sharedState.banner, _sharedState.config);
    bannerEl.title = _sharedState.banner;
    bannerTextEl.title = _sharedState.banner;
    bannerEl.appendChild(bannerTextEl);

    const controlsGrid = document.createElement("div");
    controlsGrid.className = "ssg-sa-controls";

    const makeCycler = (label, onClick) => {
        const box = document.createElement("div");
        box.className = "ssg-sa-ctrl";
        const lbl = document.createElement("span"); lbl.className = "ssg-sa-ctrl-label"; lbl.textContent = label;
        const val = document.createElement("span"); val.className = "ssg-sa-ctrl-val";
        box.append(lbl, val);
        box.onclick = (e) => { e.stopPropagation(); onClick(); };
        return { box, val };
    };

    const stageCtrl = makeCycler("Stage Depth", () => {
        const idx = STAGE_DEPTH_OPTIONS.indexOf(_sharedState.config.stage_depth);
        postBackendConfig({ stage_depth: STAGE_DEPTH_OPTIONS[(idx + 1) % STAGE_DEPTH_OPTIONS.length] });
    });
    const promptCtrl = makeCycler("Prompt Enhance", () => {
        if (detectCanvasLipGeneratorArmed(app)) return;
        const idx = PROMPT_ENHANCE_OPTIONS.indexOf(_sharedState.config.prompt_enhance);
        postBackendConfig({ prompt_enhance: PROMPT_ENHANCE_OPTIONS[(idx + 1) % PROMPT_ENHANCE_OPTIONS.length] });
    });
    const strictCtrl = makeCycler("Strictness", () => {
        const idx = STRICTNESS_OPTIONS.indexOf(_sharedState.config.strictness);
        postBackendConfig({ strictness: STRICTNESS_OPTIONS[(idx + 1) % STRICTNESS_OPTIONS.length] });
    });

    const retriesBox = document.createElement("div");
    retriesBox.className = "ssg-sa-ctrl";
    retriesBox.style.cursor = "default";
    const retLbl = document.createElement("span"); retLbl.className = "ssg-sa-ctrl-label"; retLbl.textContent = "Max Retries";
    const stepRow = document.createElement("div"); stepRow.className = "ssg-sa-stepper-row";
    const decBtn = document.createElement("button"); decBtn.type = "button"; decBtn.className = "ssg-sa-step-btn"; decBtn.textContent = "−";
    const retVal = document.createElement("span"); retVal.className = "ssg-sa-ctrl-val"; retVal.textContent = "3";
    const incBtn = document.createElement("button"); incBtn.type = "button"; incBtn.className = "ssg-sa-step-btn"; incBtn.textContent = "+";
    decBtn.onclick = (e) => { e.stopPropagation(); postBackendConfig({ max_retries: Math.max(1, (parseInt(_sharedState.config.max_retries, 10) || 3) - 1) }); };
    incBtn.onclick = (e) => { e.stopPropagation(); postBackendConfig({ max_retries: Math.min(5, (parseInt(_sharedState.config.max_retries, 10) || 3) + 1) }); };
    stepRow.append(decBtn, retVal, incBtn);
    retriesBox.append(retLbl, stepRow);

    controlsGrid.append(stageCtrl.box, promptCtrl.box, strictCtrl.box, retriesBox);

    const pinnedTop = document.createElement("div");
    pinnedTop.className = "ssg-sa-pinned-top";
    pinnedTop.append(topBar, bannerEl, controlsGrid);

    const terminalEl = document.createElement("div");
    terminalEl.className = "ssg-sa-terminal";
    root.append(pinnedTop, terminalEl);
    const domWidget = node.addDOMWidget("ssg_smart_assistant_deck", "custom", root, {
        serialize: false,
        hideOnZoom: false,
        getMinHeight: () => calcAssistantDeckInnerHeight(ASSISTANT_DUAL_COND_HEIGHT, domWidget?.last_y ?? domWidget?.y)
    });
    node._ssgDeckRoot = root;
    node._ssgDeckWidget = domWidget;

    node._ssgSyncDeckGeometry = function (explicitSize) {
        const targetSize = Array.isArray(explicitSize) ? explicitSize : (Array.isArray(this.size) ? this.size : [ASSISTANT_NODE_WIDTH, ASSISTANT_DUAL_COND_HEIGHT]);
        targetSize[0] = ASSISTANT_NODE_WIDTH;
        targetSize[1] = Math.max(ASSISTANT_DUAL_COND_HEIGHT, Math.round(Number(targetSize[1]) || ASSISTANT_DUAL_COND_HEIGHT));
        if (this.size !== targetSize) {
            this.size = [targetSize[0], targetSize[1]];
        }
        const innerH = calcAssistantDeckInnerHeight(targetSize[1], domWidget?.last_y ?? domWidget?.y);
        if (domWidget) {
            domWidget.computedHeight = innerH;
        }
        const pxH = `${innerH}px`;
        root.style.width = "100%";
        root.style.height = pxH;
        root.style.minHeight = pxH;
        root.style.maxHeight = pxH;
        root.style.boxSizing = "border-box";
        root.style.overflow = "hidden";
        const hostEl = root.parentElement;
        if (hostEl && hostEl !== document.body && hostEl !== document.documentElement) {
            const idAndCls = `${hostEl.id || ""} ${hostEl.className || ""}`;
            const isGlobalCanvasHost = /canvas|comfyui-body/i.test(idAndCls) || Boolean(hostEl.querySelector?.("canvas"));
            const isWidgetWrapper = !isGlobalCanvasHost && (
                /widget/i.test(String(hostEl.className || "")) ||
                (hostEl.children && hostEl.children.length === 1 && hostEl.children[0] === root)
            );
            if (isWidgetWrapper) {
                hostEl.style.height = pxH;
                hostEl.style.minHeight = pxH;
            }
        }
        return [targetSize[0], targetSize[1]];
    };

    if (domWidget) {
        domWidget.computeSize = () => [
            ASSISTANT_NODE_WIDTH,
            calcAssistantDeckInnerHeight(node.size?.[1], domWidget.last_y ?? domWidget.y)
        ];
    }
    node.computeSize = function () {
        const curH = Math.max(ASSISTANT_DUAL_COND_HEIGHT, Math.round(Number(this.size?.[1]) || ASSISTANT_DUAL_COND_HEIGHT));
        return [ASSISTANT_NODE_WIDTH, curH];
    };

    node._ssgRenderAssistantFace = function () {
        const cfg = { ...DEFAULT_STATE, ...(_sharedState.config || {}) };
        const isArmed = Boolean(cfg.armed);
        const genArmed = detectCanvasLipGeneratorArmed(app);
        const missingCompanions = getMissingAssistantCompanions(node, app);
        const isGated = missingCompanions.length > 0;
        node._lastSaGateSig = missingCompanions.join("|");

        powerBtn.className = `ssg-sa-btn ssg-sa-power ${isArmed && !isGated ? "is-armed" : "is-bypass"}`;
        powerBtn.textContent = isGated ? "⊘ LOCKED" : (isArmed ? "● ARMED" : "⊘ BYPASS");
        powerBtn.disabled = isGated;
        powerBtn.style.opacity = isGated ? "0.45" : "";
        powerBtn.style.cursor = isGated ? "not-allowed" : "";
        powerBtn.title = isGated
            ? `Engagement locked — missing/inactive SSG module(s): ${missingCompanions.join(", ")}`
            : (isArmed ? "Smart Assistant armed (click to bypass)" : "Smart Assistant bypassed (click to arm)");

        const exec = resolveActiveExecMeta(_sharedState);
        const rawBackendBanner = String(_sharedState.banner || "").trim();
        const isTransientBanner = Boolean(
            rawBackendBanner &&
            /STAGE\s+\d|PULLING|WORKFLOW ERROR|VRAM GUARD|SELF-HEALING|STANDBY|BYPASSED|ABORT/i.test(rawBackendBanner)
        );
        const rawBanner = !isArmed
            ? "BYPASSED — SUPERVISOR PAUSED"
            : (isTransientBanner ? rawBackendBanner : exec.bannerText);
        const bannerLvl = !isArmed
            ? "bypass"
            : (isTransientBanner ? (_sharedState.level || "armed") : (exec.isDesign ? "inspect" : "armed"));
        bannerEl.className = `ssg-sa-banner lvl-${bannerLvl}`;
        bannerTextEl.textContent = formatAssistantBannerText(rawBanner, cfg);
        const bannerTooltip = isArmed
            ? `${exec.hostLabel} ${exec.modeLabel} · ${exec.model}${isTransientBanner ? ` — ${rawBanner}` : ""}`
            : rawBanner;
        bannerEl.title = bannerTooltip;
        bannerTextEl.title = bannerTooltip;

        stageCtrl.val.textContent = cfg.stage_depth || "Pass 0 + Detailer";
        if (genArmed) {
            promptCtrl.val.textContent = "OFF (GEN ARMED)";
            promptCtrl.val.classList.add("is-locked");
            promptCtrl.box.title = "Lip Service Generator is ARMED — Prompt Enhance is automatically forced OFF while Visual QC stays active.";
        } else {
            promptCtrl.val.textContent = cfg.prompt_enhance || "Audit & Fix";
            promptCtrl.val.classList.remove("is-locked");
            promptCtrl.box.title = "Click to cycle Off → Audit & Fix → Enhance + Audit";
        }
        strictCtrl.val.textContent = cfg.strictness || "Balanced";
        retVal.textContent = String(cfg.max_retries ?? 3);

        terminalEl.innerHTML = "";
        const lines = _sharedState.terminal || [];
        if (lines.length === 0) {
            terminalEl.innerHTML = `<div class="ssg-sa-term-line"><span class="ssg-sa-term-tag t-ok">[READY]</span>Wireless supervisor listening on SSG Bus (0 VRAM).</div>`;
        } else {
            for (const entry of lines) {
                const row = document.createElement("div");
                row.className = "ssg-sa-term-line";
                const tagCls = (entry.tag === "ERROR" || entry.level === "error") ? "t-error" : (entry.tag === "SELF-HEAL" || entry.level === "warn" ? "t-warn" : (entry.tag === "ARMED" || entry.level === "ok" ? "t-ok" : ""));
                const tsSpan = document.createElement("span");
                tsSpan.className = "ssg-sa-term-ts";
                tsSpan.textContent = entry.ts || "";
                const tagSpan = document.createElement("span");
                tagSpan.className = `ssg-sa-term-tag ${tagCls}`;
                tagSpan.textContent = `[${entry.tag || "INFO"}]`;
                row.appendChild(tsSpan);
                row.appendChild(tagSpan);
                row.appendChild(document.createTextNode(entry.message || ""));
                terminalEl.appendChild(row);
            }
            scrollElementToBottom(terminalEl);
        }
    };

    node.size = [ASSISTANT_NODE_WIDTH, Math.max(ASSISTANT_DUAL_COND_HEIGHT, Math.round(Number(node.size?.[1]) || ASSISTANT_DUAL_COND_HEIGHT))];
    node._ssgSyncDeckGeometry(node.size);
    node._ssgRenderAssistantFace();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(() => {
            if (typeof node._ssgSyncDeckGeometry === "function") {
                node._ssgSyncDeckGeometry(node.size);
            }
        });
    }
}

function installAssistantWebSocketHooks() {
    if (_wsListenersInstalled) return;
    _wsListenersInstalled = true;

    api.addEventListener("ssg_assistant_event", (ev) => {
        if (!isSmartAssistantActive(app)) return;
        const d = ev?.detail;
        if (!d) return;
        if (d.banner) _sharedState.banner = d.banner;
        if (d.level) _sharedState.level = d.level;
        if (d.entry) {
            _sharedState.terminal = [...(_sharedState.terminal || []), d.entry].slice(-120);
        }
        renderAllAssistantNodes();
    });

    api.addEventListener("ssg_assistant_state", (ev) => {
        if (!isSmartAssistantActive(app)) return;
        const d = ev?.detail;
        if (d && typeof d === "object") {
            _sharedState = {
                ..._sharedState, ...d,
                config: { ...DEFAULT_STATE, ...(d.config || {}) },
                terminal: Array.isArray(d.terminal) ? d.terminal : _sharedState.terminal
            };
            renderAllAssistantNodes();
        }
    });

    // Hands-Free Mobile Voice Relay Remote Command Executor
    api.addEventListener("ssg_assistant_remote_command", async (ev) => {
        const d = ev?.detail;
        if (!d || !d.plan) return;
        const res = await commandEngine.applyAssistantCommandPlan(d.plan, app);
        const appliedNote = res.applied?.length ? ` (${res.applied.join(" · ")})` : "";
        _copilotHistory.push(
            { role: "user", content: `[MOBILE VOICE] ${d.command || ""}` },
            {
                role: "assistant",
                content: `${d.plan.reply || "Remote command applied."}${appliedNote}`,
                model: `REMOTE:${(d.plan.intent || "CMD").toUpperCase()}`,
                isCommand: true,
                refSheetFolder: (!d.plan.awaiting_followup && d.plan.ref_sheet?.folder_name) ? d.plan.ref_sheet.folder_name : null
            }
        );
        if (d.plan.banner) _sharedState.banner = d.plan.banner;
        renderAllAssistantNodes();
        refreshOpenCopilotChat();
        fetch("/ssg/assistant/command_ack", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                command_id: d.command_id,
                lane: d.lane || 1,
                message: `Mobile Voice applied: ${res.applied.join(", ") || d.plan.intent}`
            })
        }).catch(() => {});
    });

    // Overseer Phone-as-a-Mic Bridge Remote Chat Echo
    api.addEventListener("ssg_assistant_remote_chat", async (ev) => {
        const d = ev?.detail;
        if (!d) return;
        const userText = String(d.message || "").trim();
        const replyText = String(d.reply || "").trim();
        if (userText) {
            _copilotHistory.push({ role: "user", content: `[PHONE] ${userText}` });
        }
        if (Array.isArray(d.client_actions) && d.client_actions.length > 0) {
            await commandEngine.applyAssistantCommandPlan({ actions: d.client_actions }, app);
        }
        if (replyText) {
            _copilotHistory.push({
                role: "assistant",
                content: replyText,
                model: d.model || "PHONE BRIDGE",
                proposal: d.proposal || null
            });
        }
        if (d.active_host || d.host) _sharedState.active_host = d.active_host || d.host;
        if (d.active_mode || d.mode) _sharedState.active_mode = d.active_mode || d.mode;
        if (d.active_model || d.model) _sharedState.active_model = d.active_model || d.model;
        if (d.active_model_size) _sharedState.active_model_size = d.active_model_size;
        if (d.active_mode_pill) _sharedState.active_mode_pill = d.active_mode_pill;
        if (typeof d.use_gpu === "boolean") _sharedState.active_use_gpu = d.use_gpu;
        if (isSmartAssistantActive(app)) renderAllAssistantNodes();
        refreshOpenCopilotChat();
    });

    // Run + Design Auto-Swap: bounce back to Design Mode (8B) when ComfyUI finishes or recovers from crash
    let _comfyWasBusy = false;
    let _idleRecoverInFlight = false;
    const notifyComfyIdle = (reason, { checkQueue = false } = {}) => {
        if (_idleRecoverInFlight) return;
        _idleRecoverInFlight = true;
        fetch("/ssg/assistant/idle", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ reason, check_queue: Boolean(checkQueue) })
        })
            .then(r => r.ok ? r.json() : null)
            .then(d => {
                if (d?.state && typeof d.state === "object") {
                    _sharedState = {
                        ..._sharedState,
                        ...d.state,
                        config: { ...DEFAULT_STATE, ...(d.state.config || {}) },
                        terminal: Array.isArray(d.state.terminal) ? d.state.terminal : _sharedState.terminal
                    };
                    renderAllAssistantNodes();
                }
            })
            .catch(() => {})
            .finally(() => { _idleRecoverInFlight = false; });
    };

    api.addEventListener("execution_start", () => {
        _comfyWasBusy = true;
    });

    api.addEventListener("execution_success", () => {
        _comfyWasBusy = false;
        const _activeSnap = commandEngine.getActiveCommandSnapshot();
        if (_activeSnap && !_activeSnap.managedByBatch) {
            commandEngine.restoreActiveCommandSnapshot(_activeSnap, app, "execution_success");
        }
        notifyComfyIdle("execution_success");
    });

    api.addEventListener("status", (ev) => {
        const queueRem = ev?.detail?.exec_info?.queue_remaining;
        if (typeof queueRem === "number") {
            if (queueRem > 0) {
                _comfyWasBusy = true;
            } else {
                const wasBusy = _comfyWasBusy;
                const _activeSnap = commandEngine.getActiveCommandSnapshot();
                if (wasBusy && _activeSnap && !_activeSnap.managedByBatch) {
                    commandEngine.restoreActiveCommandSnapshot(_activeSnap, app, "queue_idle");
                }
                const cfg = _sharedState.config || {};
                const autoSwapNeedsBounce = (
                    cfg.auto_swap_on_queue !== false &&
                    Boolean(String(cfg.design_model || "").trim()) &&
                    String(cfg.assistant_mode || "run").toLowerCase() !== "design"
                );
                if (wasBusy || autoSwapNeedsBounce) {
                    _comfyWasBusy = false;
                    notifyComfyIdle("queue_idle", { checkQueue: true });
                }
            }
        }
    });

    // Global Workflow Error & Exception Catcher + Crash Recovery to idle -> Design Mode (8B)
    api.addEventListener("execution_error", (ev) => {
        _comfyWasBusy = false;
        const _activeSnap = commandEngine.getActiveCommandSnapshot();
        if (_activeSnap && !_activeSnap.managedByBatch) {
            commandEngine.restoreActiveCommandSnapshot(_activeSnap, app, "execution_error");
        }
        const d = ev?.detail || {};
        if (!isSmartAssistantActive(app)) {
            notifyComfyIdle("crash_recovery");
            return;
        }
        const nodeId = String(d.node_id ?? "?");
        const graphNode = app?.graph?.getNodeById?.(Number(nodeId)) || (app?.graph?._nodes || []).find(n => String(n?.id) === nodeId);
        const nodeTitle = graphNode?.title || d.node_type || "Unknown Node";
        const tb = Array.isArray(d.traceback) ? d.traceback.join("") : String(d.traceback || "");
        fetch("/ssg/assistant/report_error", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                node_id: nodeId,
                node_title: nodeTitle,
                message: d.exception_message || d.exception_type || "Execution error",
                traceback: tb,
                source: "comfyui_execution_error"
            })
        }).then(() => fetchBackendState()).catch(() => {});
    });

    api.addEventListener("execution_interrupted", (ev) => {
        _comfyWasBusy = false;
        const _activeSnap = commandEngine.getActiveCommandSnapshot();
        if (_activeSnap && !_activeSnap.managedByBatch) {
            commandEngine.restoreActiveCommandSnapshot(_activeSnap, app, "execution_interrupted");
        }
        const d = ev?.detail || {};
        if (!isSmartAssistantActive(app)) {
            notifyComfyIdle("interrupt_recovery");
            return;
        }
        fetch("/ssg/assistant/report_error", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                node_id: String(d.node_id ?? "?"),
                node_title: String(d.node_type || "Workflow Interrupted"),
                message: "Execution interrupted",
                traceback: "",
                source: "comfyui_execution_interrupted"
            })
        }).then(() => fetchBackendState()).catch(() => {});
    });

    window.addEventListener("ssg:network_updated", () => {
        if (!isSmartAssistantActive(app)) return;
        const ctx = commandEngine.collectCanvasGraphContext(app);
        if (ctx.active_family && _sharedState.bus_snapshot) {
            _sharedState.bus_snapshot.family_key = ctx.active_family;
        }
        renderAllAssistantNodes();
    });

    const onAssistantGraphChange = () => {
        if (!isSmartAssistantActive(app)) return;
        renderAllAssistantNodes();
    };
    window.addEventListener("ssg:bus_lane_updated", onAssistantGraphChange);
    window.addEventListener("ssg:bus_lane_flushed", onAssistantGraphChange);
    window.addEventListener("ssg:socket_lane_changed", onAssistantGraphChange);

    api.addEventListener("ssg_omnibus_model_loaded", (ev) => {
        const d = ev?.detail;
        if (!d || typeof d !== "object") return;
        const modelName = d.model_name || d.clean_name || d.checkpoint_name || "";
        const resolved = resolveAssistantFamilyKey(
            d.family_key || "",
            modelName,
            d.prompt_dialect || ""
        );
        _sharedState.bus_snapshot = {
            ...(_sharedState.bus_snapshot || {}),
            family_key: resolved,
            ...(modelName ? { model_name: modelName } : {}),
            ...(d.prompt_dialect ? { dialect: d.prompt_dialect } : {})
        };
        if (isSmartAssistantActive(app)) renderAllAssistantNodes();
    });

    api.addEventListener("ssg_copycat_status", (ev) => {
        if (!isSmartAssistantActive(app)) return;
        const detail = ev?.detail;
        if (!detail?.verbose_summary) return;
        const diag = String(detail.diagnostic_state || "").toUpperCase();
        const level = detail.is_active
            ? "ok"
            : (diag.includes("MISSING") || diag.includes("FAILED") ? "error" : "warn");
        const ts = new Date().toLocaleTimeString([], {
            hour12: false,
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
        });
        _sharedState.terminal = [
            ...(_sharedState.terminal || []),
            { ts, tag: "COPYCAT", level, message: detail.verbose_summary }
        ].slice(-120);
        renderAllAssistantNodes();
    });
}

app.registerExtension({
    name: "SSG.SmartModules.SmartAssistant",
    async setup() {
        window.SSG_MODULES_INSTALLED = true;
        installAssistantWebSocketHooks();
        try {
            window.dispatchEvent(new CustomEvent("ssg:modules_ready", { detail: { smart_assistant: true } }));
        } catch (_) {}
    },
    afterConfigureGraph() {
        const mounted = isSmartAssistantActive(app);
        if (mounted) {
            postBackendConfig({ active: true }).then(() => {
                fetch("/ssg/assistant/idle", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ reason: "boot_recovery" })
                }).then(() => fetchBackendState()).catch(() => {});
            });
        } else {
            // Guarantee zero-memory idle state when loaded workflow has no Assistant node
            fetch("/ssg/assistant/state", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ active: false })
            }).catch(() => {});
        }
        notifyAssistantStateChanged();
    },
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if ((nodeData?.name || "") !== "SSGSmartAssistant") return;
        const origCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            if (origCreated) origCreated.apply(this, arguments);
            this.title = "SSG Smart Assistant";
            this.resizable = true;
            buildAssistantNodeFace(this);
            fetchBackendState().then(() => postBackendConfig({ active: true })).then(() => {
                fetch("/ssg/assistant/idle", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ reason: "boot_recovery" })
                }).then(() => fetchBackendState()).catch(() => {});
            });
            notifyAssistantStateChanged();
        };

        const origDrawForeground = nodeType.prototype.onDrawForeground;
        nodeType.prototype.onDrawForeground = function (ctx) {
            const sig = getMissingAssistantCompanions(this, app).join("|");
            if (this._lastSaGateSig !== sig && typeof this._ssgRenderAssistantFace === "function") {
                this._ssgRenderAssistantFace();
            }
            if (origDrawForeground) origDrawForeground.apply(this, arguments);
        };

        const origResize = nodeType.prototype.onResize;
        nodeType.prototype.onResize = function (size) {
            if (size) {
                size[0] = ASSISTANT_NODE_WIDTH;
                size[1] = Math.max(ASSISTANT_DUAL_COND_HEIGHT, Math.round(Number(size[1]) || ASSISTANT_DUAL_COND_HEIGHT));
                if (typeof this._ssgSyncDeckGeometry === "function") {
                    this._ssgSyncDeckGeometry(size);
                }
            }
            if (origResize) origResize.apply(this, arguments);
        };

        const origSerialize = nodeType.prototype.onSerialize;
        nodeType.prototype.onSerialize = function (info) {
            if (origSerialize) origSerialize.apply(this, arguments);
            if (info && this._ssgChatPanel) {
                info.properties = info.properties || {};
                this._ssgChatPanel.writeToProperties(info.properties);
            }
        };

        const origConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function (info) {
            if (origConfigure) origConfigure.apply(this, arguments);
            const saved = info?.properties?.ssg_assistant_config;
            if (saved && typeof saved === "object") {
                postBackendConfig({ ...saved, active: true });
            }
            if (this._ssgChatPanel) {
                this._ssgChatPanel.syncFromProperties(info?.properties || this.properties);
            }
            if (typeof this._ssgSyncDeckGeometry === "function") {
                this._ssgSyncDeckGeometry(this.size);
                if (typeof requestAnimationFrame === "function") {
                    requestAnimationFrame(() => {
                        if (typeof this._ssgSyncDeckGeometry === "function") {
                            this._ssgSyncDeckGeometry(this.size);
                        }
                    });
                }
            }
            notifyAssistantStateChanged();
        };

        const origRemoved = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            if (origRemoved) origRemoved.apply(this, arguments);
            if (this._ssgChatPanel) {
                try { this._ssgChatPanel.destroy(); } catch (_) {}
                this._ssgChatPanel = null;
            }
            if (!isSmartAssistantActive(app)) {
                postBackendConfig({ active: false });
            }
            notifyAssistantStateChanged();
        };
    }
});
