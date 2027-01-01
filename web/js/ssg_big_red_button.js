// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_big_red_button.js
// Status: Big Red Button Canvas Node UI, Animated Dome Bezel Cockpit, Multi-Strike Reaper Warnings, Batch Strip & Sweep Mode Controls
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import { openMatrixSweepLoraPreferenceExplorer } from "./engines/ssg_tree_explorer.js";
import {
    createSurgicalUnlockTracker,
    openDesktopSurgicalSweepModal,
} from "./engines/ssg_surgical_sweep_modal.js";
import { runBrbUnlockSequence, runBrbDispensaryDropSequence } from "./engines/ssg_brb_unlock_sequence.js";

const DESKTOP_CHIME_KEY = "ssg_brb_desktop_chime_enabled";

const BASE_NODE_WIDTH = 220;
const BASE_WIDGET_HEIGHT = 204;
const BASE_NODE_HEIGHT = 236;
const BATCH_STRIP_EXTRA_HEIGHT = 32;
const SWEEP_PREF_EXTRA_HEIGHT = 34;
const MIN_BATCH_COUNT = 1;
const MAX_BATCH_COUNT = 50;
const MAX_SWEEP_BATCH_COUNT = 200;

let _cachedSweepPrefCount = 0;
let _cachedSweepPrefMax = 8;

const REAPER_QUOTE_STRIKE_1 =
    "Hey buddy, are you sure you really want to do that? That's a big red button. If you've ever watched any TV or anime, you know what happens when you push a big red button, don't you?";
const REAPER_QUOTE_STRIKE_2 =
    "I'm giving you one last chance. You might not want to do this. I hope you're ready for the consequences.";
const REAPER_QUOTE_FINALE =
    "You found the Easter egg — the classified BRB manual inside the SSG Hub Document Viewer (?) has been decrypted.";

const BRB_BUTTON_CSS = [
    "@keyframes ssg-brb-cyan-flash {",
    "  0%, 100% { border-color: rgba(226,232,240,0.25); box-shadow: inset 0 2px 6px rgba(255,255,255,0.12), inset 0 -4px 8px rgba(0,0,0,0.72), 0 6px 16px rgba(0,0,0,0.6); }",
    "  45% { border-color: #00E5FF; box-shadow: 0 0 14px #00E5FF, 0 0 28px rgba(0,229,255,0.78), inset 0 0 14px rgba(0,229,255,0.65); }",
    "}",
    "@keyframes ssg-brb-red-pulse {",
    "  0%, 100% { border-color: rgba(248,113,113,0.55); box-shadow: 0 0 12px rgba(239,68,68,0.48), 0 0 24px rgba(220,38,38,0.28), inset 0 0 10px rgba(239,68,68,0.35); }",
    "  50% { border-color: rgba(254,202,202,0.92); box-shadow: 0 0 20px rgba(239,68,68,0.85), 0 0 38px rgba(220,38,38,0.62), inset 0 0 14px rgba(248,113,113,0.55); }",
    "}",
    "@keyframes ssg-brb-cyan-running-pulse {",
    "  0%, 100% { border-color: rgba(0,229,255,0.62); box-shadow: 0 0 14px rgba(0,229,255,0.55), 0 0 28px rgba(2,132,199,0.36), inset 0 0 12px rgba(0,229,255,0.4); }",
    "  50% { border-color: #67E8F9; box-shadow: 0 0 22px #00E5FF, 0 0 42px rgba(0,229,255,0.72), inset 0 0 16px rgba(103,232,249,0.65); }",
    "}",
    ".ssg-brb-root { width:100%; box-sizing:border-box; padding:10px 10px 8px; display:flex; flex-direction:column; align-items:center; justify-content:flex-start; user-select:none; -webkit-user-select:none; background:transparent; }",
    ".ssg-brb-bezel { width:146px; height:146px; border-radius:50%; box-sizing:border-box; background:linear-gradient(135deg,#64748B 0%,#334155 35%,#1E293B 70%,#0F172A 100%); border:2px solid rgba(226,232,240,0.25); box-shadow:inset 0 2px 6px rgba(255,255,255,0.12), inset 0 -4px 8px rgba(0,0,0,0.72), 0 6px 16px rgba(0,0,0,0.6); display:flex; align-items:center; justify-content:center; position:relative; flex-shrink:0; transition:box-shadow 0.18s ease, border-color 0.18s ease; }",
    ".ssg-brb-bezel.is-cyan-3 { animation: ssg-brb-cyan-flash 260ms ease-in-out 3; }",
    ".ssg-brb-bezel.is-cyan-2 { animation: ssg-brb-cyan-flash 260ms ease-in-out 2; }",
    ".ssg-brb-bezel.is-running { animation: ssg-brb-red-pulse 1.15s ease-in-out infinite; }",
    ".ssg-brb-bezel.is-sweep-armed { border-color:#00E5FF; box-shadow:0 0 16px rgba(0,229,255,0.72), 0 0 32px rgba(0,229,255,0.34), inset 0 0 12px rgba(0,229,255,0.48); }",
    ".ssg-brb-bezel.is-sweep-running { animation: ssg-brb-cyan-running-pulse 1.15s ease-in-out infinite; }",
    ".ssg-brb-well { width:128px; height:128px; border-radius:50%; background:#05070B; box-shadow:inset 0 4px 10px rgba(0,0,0,0.95); display:flex; align-items:center; justify-content:center; position:relative; }",
    ".ssg-brb-dome { width:120px; height:120px; border-radius:50%; border:1.5px solid rgba(254,202,202,0.28); outline:none; padding:0; margin:0; cursor:pointer; position:relative; overflow:hidden; background:radial-gradient(circle at 34% 30%,#F87171 0%,#DC2626 35%,#991B1B 80%,#5F1111 100%); box-shadow:0 5px 0 #450A0A, 0 8px 14px rgba(0,0,0,0.65), inset 0 -6px 12px rgba(69,10,10,0.72); transition:transform 0.08s ease, box-shadow 0.08s ease, filter 0.15s ease, background 0.18s ease, border-color 0.18s ease; -webkit-tap-highlight-color:transparent; }",
    ".ssg-brb-dome::after { content:\"\"; position:absolute; top:10px; left:19px; width:68px; height:34px; border-radius:50%; transform:rotate(-18deg); pointer-events:none; background:linear-gradient(180deg,rgba(255,255,255,0.48) 0%,rgba(255,255,255,0) 100%); }",
    ".ssg-brb-dome:hover { filter:brightness(1.06); border-color:rgba(254,202,202,0.48); }",
    ".ssg-brb-dome.is-pressed, .ssg-brb-dome:active { transform:translateY(3px); background:radial-gradient(circle at 36% 32%,#EF4444 0%,#B91C1C 50%,#7F1D1D 100%); box-shadow:0 2px 0 #450A0A, 0 3px 6px rgba(0,0,0,0.65), inset 0 2px 8px rgba(69,10,10,0.85); }",
    ".ssg-brb-root.is-sweep-armed .ssg-brb-dome, .ssg-brb-root.is-sweep-running .ssg-brb-dome { border-color:rgba(165,243,252,0.52); background:radial-gradient(circle at 34% 30%,#67E8F9 0%,#00E5FF 35%,#0284C7 80%,#0C4A6E 100%); box-shadow:0 5px 0 #082F49, 0 8px 14px rgba(0,0,0,0.65), inset 0 -6px 12px rgba(8,47,73,0.72); }",
    ".ssg-brb-root.is-sweep-armed .ssg-brb-dome:hover, .ssg-brb-root.is-sweep-running .ssg-brb-dome:hover { filter:brightness(1.06); border-color:rgba(165,243,252,0.76); }",
    ".ssg-brb-root.is-sweep-armed .ssg-brb-dome.is-pressed, .ssg-brb-root.is-sweep-armed .ssg-brb-dome:active, .ssg-brb-root.is-sweep-running .ssg-brb-dome.is-pressed, .ssg-brb-root.is-sweep-running .ssg-brb-dome:active { transform:translateY(3px); background:radial-gradient(circle at 36% 32%,#22D3EE 0%,#0369A1 50%,#0C4A6E 100%); box-shadow:0 2px 0 #082F49, 0 3px 6px rgba(0,0,0,0.65), inset 0 2px 8px rgba(8,47,73,0.85); }",
    ".ssg-brb-sweep-pref-wrap { margin-top:6px; display:inline-flex; align-items:center; justify-content:center; gap:4px; max-width:100%; }",
    ".ssg-brb-sweep-pref-wrap[hidden] { display:none; }",
    ".ssg-brb-sweep-pref-btn { height:24px; padding:0 8px; border-radius:999px; border:1px solid rgba(0,229,255,0.62); background:rgba(0,229,255,0.12); color:#E0F9FF; font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif; font-size:10.5px; font-weight:700; letter-spacing:0.01em; cursor:pointer; display:inline-flex; align-items:center; gap:5px; white-space:nowrap; box-shadow:0 0 10px rgba(0,229,255,0.18); transition:background 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease, transform 0.08s ease; }",
    ".ssg-brb-sweep-pref-btn:hover { background:rgba(0,229,255,0.24); border-color:#00E5FF; box-shadow:0 0 14px rgba(0,229,255,0.42); color:#FFFFFF; }",
    ".ssg-brb-sweep-pref-btn:active { transform:translateY(1px); }",
    ".ssg-brb-sweep-pref-btn:disabled { opacity:0.65; cursor:wait; }",
    ".ssg-brb-sweep-pref-badge { padding:1px 5px; border-radius:999px; background:#00E5FF; color:#040608; font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:9.5px; font-weight:800; line-height:1.2; }",
    ".ssg-brb-sweep-pref-badge[hidden] { display:none; }",
    ".ssg-brb-sweep-disarm-btn { width:24px; height:24px; padding:0; border-radius:999px; border:1px solid rgba(248,113,113,0.48); background:rgba(239,68,68,0.12); color:#FCA5A5; font-size:11px; font-weight:800; cursor:pointer; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; transition:background 0.14s ease, border-color 0.14s ease, color 0.14s ease; }",
    ".ssg-brb-sweep-disarm-btn:hover { background:rgba(239,68,68,0.26); border-color:#F87171; color:#FFFFFF; }",
    ".ssg-brb-sweep-disarm-btn[hidden] { display:none; }",
    ".ssg-brb-controls-row { margin-top:6px; display:inline-flex; align-items:center; justify-content:center; gap:5px; max-width:100%; }",
    ".ssg-brb-controls-row[hidden] { display:none; }",
    ".ssg-brb-batch-strip { height:26px; padding:0 6px; border-radius:6px; background:#0F172A; border:1px solid #1E293B; display:inline-flex; align-items:center; justify-content:center; gap:4px; box-sizing:border-box; font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif; transition:border-color 0.15s ease, box-shadow 0.15s ease, opacity 0.15s ease; }",
    ".ssg-brb-batch-strip[hidden] { display:none; }",
    ".ssg-brb-batch-strip.is-sweep-locked { opacity:0.45; pointer-events:none; }",
    ".ssg-brb-batch-strip:hover, .ssg-brb-batch-strip:focus-within { border-color:rgba(0,229,255,0.55); box-shadow:0 0 8px rgba(0,229,255,0.16); }",
    ".ssg-brb-batch-strip.is-surgical-stage2, .ssg-brb-chime-btn.is-surgical-stage2 { border-color:#00E5FF; box-shadow:0 0 10px rgba(0,229,255,0.5); }",
    ".ssg-brb-batch-strip.is-surgical-unlocked { border-color:#00E5FF; box-shadow:0 0 16px rgba(0,229,255,0.85); }",
    ".ssg-brb-batch-caption { font-size:10.5px; font-weight:600; color:#94A3B8; letter-spacing:0.02em; cursor:pointer; }",
    ".ssg-brb-batch-btn { width:18px; height:18px; padding:0; border-radius:4px; border:1px solid #1E293B; background:#1E293B; color:#94A3B8; font-size:12px; font-weight:700; line-height:1; cursor:pointer; display:inline-flex; align-items:center; justify-content:center; transition:color 0.12s ease, border-color 0.12s ease, background 0.12s ease; }",
    ".ssg-brb-batch-btn:hover { color:#00E5FF; border-color:rgba(0,229,255,0.6); background:rgba(0,229,255,0.1); }",
    ".ssg-brb-batch-btn:active { transform:translateY(1px); }",
    ".ssg-brb-batch-input { width:30px; height:18px; padding:0 2px; border-radius:4px; border:1px solid #1E293B; background:#0B1120; color:#00E5FF; font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:11px; font-weight:700; text-align:center; outline:none; box-sizing:border-box; -moz-appearance:textfield; }",
    ".ssg-brb-batch-input::-webkit-outer-spin-button, .ssg-brb-batch-input::-webkit-inner-spin-button { -webkit-appearance:none; margin:0; }",
    ".ssg-brb-batch-input:focus { border-color:#00E5FF; color:#E2E8F0; }",
    ".ssg-brb-chime-btn { height:26px; padding:0 7px; border-radius:6px; border:1px solid #1E293B; background:#0F172A; color:#64748B; font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif; font-size:10.5px; font-weight:700; cursor:pointer; display:inline-flex; align-items:center; gap:3px; box-sizing:border-box; white-space:nowrap; transition:border-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease, background 0.15s ease; }",
    ".ssg-brb-chime-btn:hover { border-color:rgba(0,229,255,0.55); color:#CBD5E1; }",
    ".ssg-brb-chime-btn.is-active { border-color:rgba(0,229,255,0.6); background:rgba(0,229,255,0.12); color:#00E5FF; }",
];

const BRB_MODAL_CSS = [
    ".ssg-brb-label { margin-top:12px; font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif; font-size:13px; font-weight:700; line-height:1.25; color:#E2E8F0; text-align:center; letter-spacing:0.01em; transition:color 0.18s ease; }",
    ".ssg-brb-root.is-running .ssg-brb-label { color:#FCA5A5; }",
    ".ssg-brb-root.is-sweep-armed .ssg-brb-label, .ssg-brb-root.is-sweep-running .ssg-brb-label { color:#67E8F9; }",
    ".ssg-brb-reaper-overlay { position:fixed; inset:0; z-index:100200; background:rgba(3,7,18,0.8); backdrop-filter:blur(4px); display:flex; align-items:center; justify-content:center; padding:72px 20px 20px 20px; box-sizing:border-box; }",
    ".ssg-brb-reaper-card { position:relative; width:min(460px,92vw); background:#0B0E14; border:1.5px solid #00E5FF; border-radius:10px; padding:22px 22px 20px; box-sizing:border-box; box-shadow:0 0 28px rgba(0,229,255,0.28), 0 20px 60px rgba(0,0,0,0.88); display:flex; flex-direction:column; align-items:center; text-align:center; font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif; }",
    ".ssg-brb-reaper-close { position:absolute; top:10px; right:10px; width:28px; height:28px; border-radius:6px; border:1px solid rgba(0,229,255,0.4); background:rgba(15,23,42,0.9); color:#E2E8F0; font-size:14px; font-weight:700; line-height:1; cursor:pointer; display:flex; align-items:center; justify-content:center; }",
    ".ssg-brb-reaper-close:hover { background:rgba(0,229,255,0.18); border-color:#00E5FF; color:#FFFFFF; }",
    ".ssg-brb-reaper-avatar { display:block; max-height:300px; max-width:100%; width:auto; height:auto; object-fit:contain; border-radius:6px; border:1px solid #00E5FF; background:#04060A; margin-bottom:16px; }",
    ".ssg-brb-reaper-quote { margin:0; color:#E2E8F0; font-size:14px; line-height:1.55; font-style:italic; letter-spacing:0.01em; }",
    ".ssg-brb-reaper-folder-box { margin-top:16px; width:100%; box-sizing:border-box; padding:10px 12px; border-radius:6px; border:1px solid rgba(0,229,255,0.4); background:rgba(4,6,10,0.85); text-align:left; }",
    ".ssg-brb-reaper-folder-label { font-size:11px; font-weight:700; letter-spacing:0.04em; text-transform:uppercase; color:#00E5FF; margin-bottom:4px; }",
    ".ssg-brb-reaper-folder-meta { margin:0; max-width:100%; font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:11px; line-height:1.4; color:#E2E8F0; word-break:break-all; user-select:text; -webkit-user-select:text; }",
];

function isBigRedButtonNode(node) {
    if (!node) return false;
    return node.comfyClass === "TheBigRedButton" || node.type === "TheBigRedButton";
}

function injectStylesOnce() {
    if (document.getElementById("ssg-brb-styles")) return;
    const style = document.createElement("style");
    style.id = "ssg-brb-styles";
    style.textContent = [...BRB_BUTTON_CSS, ...BRB_MODAL_CSS].join("\n");
    document.head.appendChild(style);
}

function clampBatchCount(val) {
    const n = Number.parseInt(String(val ?? ""), 10);
    if (!Number.isFinite(n)) return MIN_BATCH_COUNT;
    return Math.max(MIN_BATCH_COUNT, Math.min(MAX_BATCH_COUNT, n));
}

function readDesktopChimeEnabled() {
    try {
        return localStorage.getItem(DESKTOP_CHIME_KEY) === "1";
    } catch (_) {
        return false;
    }
}

function setDesktopChimeEnabled(enabled) {
    const next = Boolean(enabled);
    try {
        localStorage.setItem(DESKTOP_CHIME_KEY, next ? "1" : "0");
    } catch (_) {}
    const nodes = app.graph?._nodes || [];
    for (const n of nodes) {
        if (!isBigRedButtonNode(n)) continue;
        if (n._brbChimeBtnEl) {
            n._brbChimeBtnEl.classList.toggle("is-active", next);
            n._brbChimeBtnEl.setAttribute("aria-pressed", next ? "true" : "false");
        }
    }
    return next;
}

function playDesktopChime() {
    if (!readDesktopChimeEnabled()) return;
    try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();
        const now = ctx.currentTime;
        for (const [freq, start, dur] of [[659.25, 0, 0.22], [987.77, 0.14, 0.34]]) {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = "sine";
            osc.frequency.setValueAtTime(freq, now + start);
            gain.gain.setValueAtTime(0.001, now + start);
            gain.gain.exponentialRampToValueAtTime(0.16, now + start + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.001, now + start + dur);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(now + start);
            osc.stop(now + start + dur + 0.02);
        }
    } catch (_) {}
}

function fetchComfyApi(route, options) {
    if (typeof api?.fetchApi === "function") {
        return api.fetchApi(route, options);
    }
    return fetch(route, options);
}

function isBrbQueueEntry(entry) {
    if (!Array.isArray(entry) || entry.length < 3) return false;
    const promptObj = entry[2];
    const extraData = entry[3];
    if (extraData && typeof extraData === "object") {
        if (extraData.ssg_lane === 99 || extraData.ssg_source === "brb") {
            return true;
        }
    }
    if (!promptObj || typeof promptObj !== "object") return false;
    for (const promptNode of Object.values(promptObj)) {
        if (!promptNode || typeof promptNode !== "object") continue;
        const cls = String(promptNode.class_type || "");
        if (cls === "TheBigRedButton" || cls === "SSGBigRedButton") {
            return true;
        }
    }
    return false;
}

async function fetchLiveBrbQueueIds() {
    try {
        const res = await fetchComfyApi("/queue", { cache: "no-store" });
        if (!res.ok) return null;
        const q = await res.json();
        const ids = new Set();
        const collect = (list) => {
            for (const entry of Array.isArray(list) ? list : []) {
                if (!isBrbQueueEntry(entry)) continue;
                const pid = String(entry[1] || "");
                if (pid) ids.add(pid);
            }
        };
        collect(q?.queue_running);
        collect(q?.queue_pending);
        return ids;
    } catch (err) {
        console.warn("[The Big Red Button] Queue check fallback:", err);
        return null;
    }
}

function setBrbAddNodeVisibility(unlocked) {
    const isUnlocked = Boolean(unlocked);
    try {
        localStorage.setItem("ssg_brb_unlocked", isUnlocked ? "true" : "false");
    } catch (_) {}
    const ctor = typeof LiteGraph !== "undefined" ? LiteGraph.registered_node_types?.TheBigRedButton : null;
    if (ctor) {
        ctor.skip_list = !isUnlocked;
    }
    return isUnlocked;
}

function readLocalBrbUnlocked() {
    try {
        return localStorage.getItem("ssg_brb_unlocked") === "true";
    } catch (_) {
        return false;
    }
}

function notifyBrbUnlocked(isManualUnlocked = true) {
    const next = Boolean(isManualUnlocked);
    setBrbAddNodeVisibility(next);
    if (next) {
        window.dispatchEvent(new CustomEvent("ssg:brb_unlocked", { detail: { unlocked: true } }));
    }
}

function handleBrbExecutedOutput(targetNode, output, allowOpenFinale = true) {
    if (Array.isArray(output?.is_first_init) && output.is_first_init[0] === true) {
        const outputDir =
            (Array.isArray(output?.output_dir) && typeof output.output_dir[0] === "string"
                ? output.output_dir[0].trim()
                : "") ||
            (typeof targetNode._brbState?.output_dir === "string" ? targetNode._brbState.output_dir.trim() : "");
        const nextState = {
            initialized: true,
            warning_strikes: Math.max(2, Number(targetNode._brbState?.warning_strikes || 0)),
            brb_manual_unlocked: Boolean(targetNode._brbState?.brb_manual_unlocked),
            output_dir: outputDir,
        };
        targetNode._brbFirstRunPending = false;
        broadcastStateToAllBrbNodes(nextState);
        if (allowOpenFinale) {
            openReaperModal(REAPER_QUOTE_FINALE, { showOutputPath: true, outputDir });
        }
        return true;
    }
    if (targetNode._brbFirstRunPending) {
        targetNode._brbFirstRunPending = false;
        fetchBrbState().then((st) => {
            broadcastStateToAllBrbNodes(st);
            setBrbAddNodeVisibility(Boolean(st?.brb_manual_unlocked));
        });
    }
    return false;
}

async function fetchBrbState() {
    try {
        const res = await fetch("/api/ssg/brb/state", { cache: "no-store" });
        if (res.ok) {
            const data = await res.json();
            return {
                initialized: Boolean(data?.initialized),
                warning_strikes: Math.max(0, Number(data?.warning_strikes || 0)),
                brb_manual_unlocked: Boolean(data?.brb_manual_unlocked),
                dispensary_drop_animation: Boolean(data?.dispensary_drop_animation),
                output_dir: typeof data?.output_dir === "string" ? data.output_dir : "",
            };
        }
    } catch (err) {
        console.warn("[The Big Red Button] State fetch fallback:", err);
    }
    return { initialized: false, warning_strikes: 0, brb_manual_unlocked: false, dispensary_drop_animation: false, output_dir: "" };
}

async function postBrbState(payload) {
    try {
        const res = await fetch("/api/ssg/brb/state", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        if (res.ok) {
            const data = await res.json();
            return {
                initialized: Boolean(data?.initialized),
                warning_strikes: Math.max(0, Number(data?.warning_strikes || 0)),
                brb_manual_unlocked: Boolean(data?.brb_manual_unlocked),
                dispensary_drop_animation: Boolean(data?.dispensary_drop_animation),
            };
        }
    } catch (err) {
        console.warn("[The Big Red Button] State post warning:", err);
    }
    return null;
}

function syncSweepPrefBadgeOnNode(node) {
    if (!node) return;
    if (node._brbSweepPrefBadgeEl) {
        const hasCount = _cachedSweepPrefCount > 0;
        node._brbSweepPrefBadgeEl.hidden = !hasCount;
        if (hasCount) {
            node._brbSweepPrefBadgeEl.textContent = `${_cachedSweepPrefCount}`;
            node._brbSweepPrefBadgeEl.title = `${_cachedSweepPrefCount} preferred Character LoRAs selected (up to ${_cachedSweepPrefMax} per model family)`;
        }
    }
}

function broadcastSweepPrefCountToAllBrbNodes(count, maxItems = 8) {
    _cachedSweepPrefCount = Math.max(0, Number(count || 0));
    _cachedSweepPrefMax = Math.max(1, Number(maxItems || 8));
    const nodes = app.graph?._nodes || [];
    for (const n of nodes) {
        if (!isBigRedButtonNode(n)) continue;
        syncSweepPrefBadgeOnNode(n);
    }
}

async function fetchSweepPrefSummary() {
    try {
        const res = await fetch("/api/ssg/brb/matrix_sweep_preferences", { cache: "no-store" });
        if (res.ok) {
            const data = await res.json();
            broadcastSweepPrefCountToAllBrbNodes(
                Number(data?.count ?? (Array.isArray(data?.items) ? data.items.length : 0)),
                Number(data?.max_items || 8)
            );
        }
    } catch (_) {}
}

function syncNodeSizeForExtras(node) {
    if (!node) return;
    const showBatch = Boolean(node._brbBatchVisible);
    const showSweepPref = Boolean(node._brbSweepPrefVisible);
    const extraH = (showBatch ? BATCH_STRIP_EXTRA_HEIGHT : 0) + (showSweepPref ? SWEEP_PREF_EXTRA_HEIGHT : 0);
    const targetH = BASE_NODE_HEIGHT + extraH;
    const curW = Math.max(BASE_NODE_WIDTH, Number(node.size?.[0] || BASE_NODE_WIDTH));
    const curH = Number(node.size?.[1] || BASE_NODE_HEIGHT);
    const maxAutoH = BASE_NODE_HEIGHT + BATCH_STRIP_EXTRA_HEIGHT + SWEEP_PREF_EXTRA_HEIGHT + 8;
    const nextH = curH > maxAutoH ? curH : targetH;
    if (Math.abs(curH - nextH) >= 1) {
        if (typeof node.setSize === "function") {
            node.setSize([curW, nextH]);
        } else {
            node.size = [curW, nextH];
        }
        if (typeof node.setDirtyCanvas === "function") {
            node.setDirtyCanvas(true, true);
        }
    }
}

function syncBatchStripVisibility(node) {
    if (!node) return;
    const shouldShow = Boolean(node._brbState?.initialized);
    const wasVisible = Boolean(node._brbBatchVisible);
    node._brbBatchVisible = shouldShow;
    if (node._brbControlsRowEl) {
        node._brbControlsRowEl.hidden = !shouldShow;
    }
    if (node._brbBatchStripEl) {
        node._brbBatchStripEl.hidden = !shouldShow;
    }
    if (wasVisible !== shouldShow) {
        syncNodeSizeForExtras(node);
    }
}

function broadcastStateToAllBrbNodes(state) {
    const nodes = app.graph?._nodes || [];
    for (const n of nodes) {
        if (!isBigRedButtonNode(n)) continue;
        n._brbState = {
            initialized: Boolean(state.initialized),
            warning_strikes: Math.max(0, Number(state.warning_strikes || 0)),
            brb_manual_unlocked:
                state.brb_manual_unlocked !== undefined
                    ? Boolean(state.brb_manual_unlocked)
                    : Boolean(n._brbState?.brb_manual_unlocked),
            dispensary_drop_animation:
                state.dispensary_drop_animation !== undefined
                    ? Boolean(state.dispensary_drop_animation)
                    : Boolean(n._brbState?.dispensary_drop_animation),
        };
        if (n._brbState.initialized) {
            n._brbFirstRunPending = false;
        }
        syncBatchStripVisibility(n);
    }
}

function syncBatchStripSweepLock(node) {
    if (!node) return;
    const locked = Boolean(node._brbSweepArmed || node._brbSweepMode);
    if (node._brbBatchStripEl) {
        node._brbBatchStripEl.classList.toggle("is-sweep-locked", locked);
        node._brbBatchStripEl.style.opacity = locked ? "0.45" : "";
        node._brbBatchStripEl.style.pointerEvents = locked ? "none" : "";
    }
    if (node._brbBatchDecBtn) {
        node._brbBatchDecBtn.disabled = locked;
    }
    if (node._brbBatchIncBtn) {
        node._brbBatchIncBtn.disabled = locked;
    }
    if (node._brbBatchInputEl) {
        node._brbBatchInputEl.disabled = locked;
        if (locked) {
            node._brbBatchInputEl.type = "text";
            node._brbBatchInputEl.value = "N/A";
        } else {
            node._brbBatchInputEl.type = "number";
            node._brbBatchInputEl.value = String(clampBatchCount(node._brbBatchCount));
        }
    }
}

function syncSweepControlsVisibility(node) {
    if (!node) return;
    const showSweepPref = Boolean(node._brbSweepArmed || node._brbSweepMode);
    const wasVisible = Boolean(node._brbSweepPrefVisible);
    node._brbSweepPrefVisible = showSweepPref;
    if (node._brbSweepPrefWrapEl) {
        node._brbSweepPrefWrapEl.hidden = !showSweepPref;
    }
    if (node._brbSweepDisarmBtnEl) {
        node._brbSweepDisarmBtnEl.hidden = !(node._brbSweepArmed && !node._brbSweepMode);
    }
    syncSweepPrefBadgeOnNode(node);
    if (wasVisible !== showSweepPref) {
        syncNodeSizeForExtras(node);
    }
}

function setNodeRunningVisual(node, isRunning) {
    node._brbRunning = Boolean(isRunning);
    if (!node._brbRunning) {
        if (node._brbSweepMode) {
            node._brbSweepArmed = false;
            node._brbSweepMode = false;
            node._brbSurgicalMode = false;
            node._brbSweepTotalRuns = 0;
        }
        node._brbBatchTotal = 0;
    }
    const isSweepRunning = Boolean(node._brbRunning && node._brbSweepMode);
    const isSweepArmed = Boolean(!isSweepRunning && node._brbSweepArmed);
    if (node._brbRootEl) {
        node._brbRootEl.classList.toggle("is-running", node._brbRunning && !isSweepRunning && !isSweepArmed);
        node._brbRootEl.classList.toggle("is-sweep-armed", isSweepArmed);
        node._brbRootEl.classList.toggle("is-sweep-running", isSweepRunning);
    }
    if (node._brbBezelEl) {
        if (node._brbRunning || isSweepArmed) {
            node._brbBezelEl.classList.remove("is-cyan-2", "is-cyan-3");
        }
        node._brbBezelEl.classList.toggle("is-running", node._brbRunning && !isSweepRunning && !isSweepArmed);
        node._brbBezelEl.classList.toggle("is-sweep-armed", isSweepArmed);
        node._brbBezelEl.classList.toggle("is-sweep-running", isSweepRunning);
    }
    if (node._brbLabelEl) {
        if (isSweepRunning) {
            node._brbLabelEl.textContent = node._brbSurgicalMode ? "Surgical Sweep..." : "Matrix Sweep...";
        } else if (isSweepArmed) {
            node._brbLabelEl.textContent = "Matrix Sweep Ready";
        } else if (node._brbRunning) {
            const rem = Math.max(0, Number(node._brbBatchRemaining || 0));
            if (rem > 1) {
                node._brbLabelEl.textContent = `Cooking (${rem} left)...`;
            } else {
                node._brbLabelEl.textContent = "Cooking...";
            }
        } else {
            node._brbLabelEl.textContent = "The Big Red Button";
        }
    }
    syncBatchStripSweepLock(node);
    syncSweepControlsVisibility(node);
}

function flashCyanBezel(bezelEl, pulses) {
    return new Promise((resolve) => {
        if (!bezelEl) {
            resolve();
            return;
        }
        const cls = pulses === 3 ? "is-cyan-3" : "is-cyan-2";
        bezelEl.classList.remove("is-running", "is-sweep-running", "is-cyan-2", "is-cyan-3");
        void bezelEl.offsetWidth;
        bezelEl.classList.add(cls);
        const durationMs = pulses * 260 + 80;
        setTimeout(() => {
            bezelEl.classList.remove(cls);
            resolve();
        }, durationMs);
    });
}

function openReaperModal(quoteText, options = {}) {
    const existing = document.getElementById("ssg-brb-reaper-overlay");
    if (existing) existing.remove();

    const overlay = document.createElement("div");
    overlay.id = "ssg-brb-reaper-overlay";
    overlay.className = "ssg-brb-reaper-overlay";

    const card = document.createElement("div");
    card.className = "ssg-brb-reaper-card";

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-brb-reaper-close";
    closeBtn.textContent = "✕";

    const avatar = document.createElement("img");
    avatar.className = "ssg-brb-reaper-avatar";
    avatar.src = `/api/ssg/brb/reaper_avatar?t=${Date.now()}`;
    avatar.alt = "";

    const quote = document.createElement("p");
    quote.className = "ssg-brb-reaper-quote";
    quote.textContent = `"${quoteText}"`;

    card.appendChild(closeBtn);
    card.appendChild(avatar);
    card.appendChild(quote);

    if (options.showOutputPath || options.showFolderButton) {
        const folderBox = document.createElement("div");
        folderBox.className = "ssg-brb-reaper-folder-box";

        const folderLabel = document.createElement("div");
        folderLabel.className = "ssg-brb-reaper-folder-label";
        folderLabel.textContent = "Output Folder";

        const folderMeta = document.createElement("div");
        folderMeta.className = "ssg-brb-reaper-folder-meta";
        const initialPath = typeof options.outputDir === "string" ? options.outputDir.trim() : "";
        folderMeta.textContent = initialPath || "output/The Big Red Button";

        folderBox.appendChild(folderLabel);
        folderBox.appendChild(folderMeta);
        card.appendChild(folderBox);

        if (!initialPath) {
            fetchBrbState()
                .then((st) => {
                    const resolved = typeof st?.output_dir === "string" ? st.output_dir.trim() : "";
                    if (resolved && overlay.isConnected) {
                        folderMeta.textContent = resolved;
                    }
                })
                .catch(() => {});
        }
    }

    overlay.appendChild(card);

    const dismiss = () => {
        window.removeEventListener("keydown", onKeyDown, true);
        if (overlay.parentNode) {
            overlay.parentNode.removeChild(overlay);
        }
    };

    const onKeyDown = (e) => {
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            dismiss();
        }
    };

    closeBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        dismiss();
    });

    overlay.addEventListener("click", (e) => {
        if (e.target === overlay) {
            dismiss();
        }
    });

    window.addEventListener("keydown", onKeyDown, true);
    document.body.appendChild(overlay);
}

app.registerExtension({
    name: "TheBigRedButton.Node",

    setup() {
        injectStylesOnce();
        setBrbAddNodeVisibility(readLocalBrbUnlocked());
        window.addEventListener("ssg:brb_unlocked", (e) => {
            setBrbAddNodeVisibility(true);
            if (e?.detail?.source === "cipher_unlock") {
                runBrbUnlockSequence({
                    app,
                    playChime: () => playDesktopChime(),
                });
            }
        });
        window.addEventListener("ssg:brb_dispensary_drop", (e) => {
            if (e?.detail) e.detail.handled = true;
            runBrbDispensaryDropSequence({
                app,
                playChime: () => playDesktopChime(),
            });
        });
        window.addEventListener("ssg:matrix_sweep_prefs_updated", (e) => {
            const det = e?.detail || {};
            broadcastSweepPrefCountToAllBrbNodes(
                Number(det.count ?? (Array.isArray(det.items) ? det.items.length : 0)),
                Number(det.max_items || 8)
            );
        });
        fetchSweepPrefSummary();
        fetchBrbState().then((st) => {
            const manualUnlocked = Boolean(st?.brb_manual_unlocked);
            setBrbAddNodeVisibility(manualUnlocked);
            if (manualUnlocked) {
                window.dispatchEvent(new CustomEvent("ssg:brb_unlocked", { detail: { unlocked: true } }));
            }
            broadcastStateToAllBrbNodes(st);
        });

        let latestQueueRemaining = null;
        let statusVerifyInflight = false;
        let statusVerifyPending = false;

        const getBrbNodes = () => (app.graph?._nodes || []).filter((n) => isBigRedButtonNode(n));

        const ensureActivePrompts = (node) => {
            if (!(node._brbActivePrompts instanceof Set)) {
                node._brbActivePrompts = new Set();
            }
            return node._brbActivePrompts;
        };

        const getBrbNodeKey = (node) => String(node?.id ?? "");

        const revokeBrbUrl = (url) => {
            if (typeof url === "string" && url.startsWith("blob:")) {
                try {
                    URL.revokeObjectURL(url);
                } catch (_) {}
            }
        };

        const clearNodeLivePreview = (node, { clearOutputs = false, clearImgs = false } = {}) => {
            if (!node) return;
            const nodeKey = getBrbNodeKey(node);
            if (node._brbPendingPreviewUrl && node._brbPendingPreviewUrl !== node._brbLivePreviewUrl) {
                revokeBrbUrl(node._brbPendingPreviewUrl);
            }
            node._brbPendingPreviewUrl = null;
            if (node._brbLivePreviewUrl) {
                revokeBrbUrl(node._brbLivePreviewUrl);
                node._brbLivePreviewUrl = null;
            }
            node._brbLastPreviewBlob = null;
            node._brbPreviewGen = Number(node._brbPreviewGen || 0) + 1;
            if (app.nodePreviewImages && typeof app.nodePreviewImages === "object" && nodeKey in app.nodePreviewImages) {
                delete app.nodePreviewImages[nodeKey];
            }
            if (clearOutputs && app.nodeOutputs && typeof app.nodeOutputs === "object" && nodeKey in app.nodeOutputs) {
                delete app.nodeOutputs[nodeKey];
            }
            if (clearImgs) {
                node.imgs = null;
                node.imageIndex = null;
            }
            node.setDirtyCanvas?.(true, true);
        };

        const applyBrbPreviewBlob = (node, blob) => {
            if (!node || !(blob instanceof Blob) || blob.size === 0) return;
            if (node._brbLastPreviewBlob === blob) return;
            node._brbLastPreviewBlob = blob;

            const nodeKey = getBrbNodeKey(node);
            const gen = Number(node._brbPreviewGen || 0) + 1;
            node._brbPreviewGen = gen;

            const nextUrl = URL.createObjectURL(blob);
            const prevPending = node._brbPendingPreviewUrl;
            node._brbPendingPreviewUrl = nextUrl;
            if (prevPending && prevPending !== node._brbLivePreviewUrl) {
                revokeBrbUrl(prevPending);
            }

            if (app.nodePreviewImages && typeof app.nodePreviewImages === "object") {
                app.nodePreviewImages[nodeKey] = [nextUrl];
            }

            const img = new Image();
            img.onload = () => {
                if (node._brbPreviewGen !== gen) {
                    if (nextUrl !== node._brbLivePreviewUrl) {
                        revokeBrbUrl(nextUrl);
                    }
                    return;
                }
                const prevUrl = node._brbLivePreviewUrl;
                node._brbLivePreviewUrl = nextUrl;
                if (node._brbPendingPreviewUrl === nextUrl) {
                    node._brbPendingPreviewUrl = null;
                }
                if (prevUrl && prevUrl !== nextUrl) {
                    revokeBrbUrl(prevUrl);
                }
                node.imgs = [img];
                node.imageIndex = 0;
                node.setDirtyCanvas?.(true, false);
            };
            img.onerror = () => {
                if (node._brbPendingPreviewUrl === nextUrl) {
                    node._brbPendingPreviewUrl = null;
                }
                if (nextUrl !== node._brbLivePreviewUrl) {
                    revokeBrbUrl(nextUrl);
                }
            };
            img.src = nextUrl;
            node.setDirtyCanvas?.(true, false);
        };

        const clearNodeRunningState = (node) => {
            ensureActivePrompts(node).clear();
            node._brbBatchRemaining = 0;
            node._brbBatchTotal = 0;
            node._brbSweepArmed = false;
            node._brbSweepMode = false;
            node._brbSurgicalMode = false;
            node._brbSweepTotalRuns = 0;
            node._brbFirstRunPending = false;
            node._brbLastExecutingPromptId = null;
            clearNodeLivePreview(node, { clearOutputs: false, clearImgs: false });
            setNodeRunningVisual(node, false);
        };

        const forceStopAllBrbNodes = () => {
            for (const n of getBrbNodes()) {
                clearNodeRunningState(n);
            }
        };

        const verifyBrbQueueIdle = async () => {
            const hasTrackedOrRunning = getBrbNodes().some(
                (n) =>
                    n._brbRunning ||
                    (n._brbActivePrompts instanceof Set && n._brbActivePrompts.size > 0) ||
                    Number(n._brbBatchRemaining || 0) > 0
            );
            if (!hasTrackedOrRunning) return;
            if (statusVerifyInflight) {
                statusVerifyPending = true;
                return;
            }
            statusVerifyInflight = true;
            try {
                const liveIds = await fetchLiveBrbQueueIds();
                if (liveIds === null) return;
                if (latestQueueRemaining !== 0) return;
                if (liveIds.size === 0) {
                    for (const n of getBrbNodes()) {
                        if (Number(n._brbQueueingCount || 0) > 0) continue;
                        clearNodeRunningState(n);
                    }
                }
            } finally {
                statusVerifyInflight = false;
                if (statusVerifyPending) {
                    statusVerifyPending = false;
                    if (latestQueueRemaining === 0) {
                        verifyBrbQueueIdle();
                    }
                }
            }
        };

        api.addEventListener("executed", ({ detail }) => {
            const promptId = detail?.prompt_id ? String(detail.prompt_id) : null;
            let openedFinale = false;
            for (const n of getBrbNodes()) {
                const active = ensureActivePrompts(n);
                const matchesPrompt = promptId ? active.has(promptId) : active.size > 0;
                if (!matchesPrompt) continue;
                // Clear live preview slot so the final saved PNG takes over cleanly
                // and no stale 512x512 Catfishin' crop lingers after completion.
                clearNodeLivePreview(n, { clearOutputs: false, clearImgs: true });
                if (detail?.output && typeof detail.output === "object") {
                    if (app.nodeOutputs && typeof app.nodeOutputs === "object") {
                        app.nodeOutputs[String(n.id)] = detail.output;
                    }
                    if (typeof n.setDirtyCanvas === "function") {
                        n.setDirtyCanvas(true, true);
                    }
                }
                const didFirstInit = handleBrbExecutedOutput(n, detail?.output, !openedFinale);
                if (didFirstInit) {
                    openedFinale = true;
                }
            }
        });

        api.addEventListener("b_preview_with_metadata", ({ detail }) => {
            const blob = detail?.blob;
            if (!(blob instanceof Blob) || blob.size === 0) return;
            const jobId = detail?.jobId ? String(detail.jobId) : null;
            const rawNodeId = detail?.displayNodeId ?? detail?.nodeId ?? null;
            const targetNodeId = rawNodeId !== null && rawNodeId !== undefined ? String(rawNodeId) : null;

            for (const n of getBrbNodes()) {
                const active = ensureActivePrompts(n);
                const matchesJob = Boolean(jobId && active.has(jobId));
                const matchesNode = Boolean(targetNodeId && targetNodeId === getBrbNodeKey(n) && (n._brbRunning || active.size > 0));
                const matchesLoose = !jobId && !targetNodeId && n._brbRunning === true;
                if (matchesJob || matchesNode || matchesLoose) {
                    applyBrbPreviewBlob(n, blob);
                }
            }
        });

        api.addEventListener("b_preview", ({ detail }) => {
            for (const n of getBrbNodes()) {
                if (n._brbRunning !== true) continue;
                if (detail instanceof Blob && detail.size > 0) {
                    applyBrbPreviewBlob(n, detail);
                } else {
                    n.setDirtyCanvas?.(true, false);
                }
            }
        });

        api.addEventListener("executing", ({ detail }) => {
            const isObj = typeof detail === "object" && detail !== null;
            const activeNodeId = isObj ? (detail.node ?? null) : (detail ?? null);
            const promptId = isObj && detail.prompt_id ? String(detail.prompt_id) : null;
            const isPromptDone = detail === null || (isObj && detail.node === null);

            for (const n of getBrbNodes()) {
                const active = ensureActivePrompts(n);
                if (isPromptDone) {
                    if (active.size > 0) {
                        if (promptId) {
                            if (!active.has(promptId)) continue;
                            active.delete(promptId);
                            if (n._brbLastExecutingPromptId === promptId) {
                                n._brbLastExecutingPromptId = null;
                            }
                        } else {
                            const oldest = active.values().next().value;
                            if (oldest !== undefined) {
                                active.delete(oldest);
                                if (n._brbLastExecutingPromptId === oldest) {
                                    n._brbLastExecutingPromptId = null;
                                }
                            }
                        }
                        n._brbBatchRemaining = active.size;
                        setNodeRunningVisual(n, active.size > 0);
                        playDesktopChime();
                    } else if (n._brbRunning && Number(n._brbQueueingCount || 0) === 0) {
                        n._brbBatchRemaining = 0;
                        n._brbLastExecutingPromptId = null;
                        setNodeRunningVisual(n, false);
                    }
                    continue;
                }

                const matchesPrompt = Boolean(promptId && active.has(promptId));
                const matchesNodeId = Boolean(activeNodeId !== null && String(n.id) === String(activeNodeId));
                if (matchesPrompt || active.size > 0 || matchesNodeId) {
                    if (
                        (matchesPrompt || matchesNodeId) &&
                        promptId &&
                        n._brbLastExecutingPromptId !== promptId
                    ) {
                        n._brbLastExecutingPromptId = promptId;
                        // Fresh batch tick: wipe previous run's preview & final PNG so live frames start clean.
                        clearNodeLivePreview(n, { clearOutputs: true, clearImgs: true });
                    }
                    if (matchesPrompt || active.size > 0) {
                        n._brbBatchRemaining = active.size;
                    }
                    setNodeRunningVisual(n, true);
                }
            }
        });

        api.addEventListener("execution_error", () => forceStopAllBrbNodes());
        api.addEventListener("execution_interrupted", () => {
            forceStopAllBrbNodes();
            fetch("/api/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
        });
        api.addEventListener("status", ({ detail }) => {
            const queueRem = detail?.exec_info?.queue_remaining;
            if (typeof queueRem === "number") {
                latestQueueRemaining = queueRem;
            }
            if (queueRem === 0) {
                verifyBrbQueueIdle();
            }
        });
    },

    nodeCreated(node) {
        if (!isBigRedButtonNode(node)) return;
        injectStylesOnce();

        node.title = " ";
        node.color = "#12151C";
        node.bgcolor = "#0B0E14";
        node.resizable = true;

        node._brbRunning = false;
        node._brbSweepArmed = false;
        node._brbSweepMode = false;
        node._brbSurgicalMode = false;
        node._brbSweepTotalRuns = 0;
        node._brbSweepPrefVisible = false;
        node._brbBusyFlashing = false;
        node._brbFirstRunPending = false;
        node._brbActivePrompts = new Set();
        node._brbQueueingCount = 0;
        node._brbBatchRemaining = 0;
        node._brbBatchTotal = 0;
        node._brbBatchCount = MIN_BATCH_COUNT;
        node._brbBatchVisible = false;
        node._brbState = { initialized: false, warning_strikes: 0, brb_manual_unlocked: readLocalBrbUnlocked() };
        node._brbStatePromise = fetchBrbState().then((st) => {
            node._brbState = st;
            syncBatchStripVisibility(node);
            const manualUnlocked = Boolean(st?.brb_manual_unlocked);
            setBrbAddNodeVisibility(manualUnlocked);
            if (manualUnlocked) {
                notifyBrbUnlocked(true);
            }
            return st;
        });

        const root = document.createElement("div");
        root.className = "ssg-brb-root";

        const bezel = document.createElement("div");
        bezel.className = "ssg-brb-bezel";

        const well = document.createElement("div");
        well.className = "ssg-brb-well";

        const dome = document.createElement("button");
        dome.type = "button";
        dome.className = "ssg-brb-dome";

        well.appendChild(dome);
        bezel.appendChild(well);

        const label = document.createElement("div");
        label.className = "ssg-brb-label";
        label.textContent = "The Big Red Button";

        const controlsRow = document.createElement("div");
        controlsRow.className = "ssg-brb-controls-row";
        controlsRow.hidden = true;

        const batchStrip = document.createElement("div");
        batchStrip.className = "ssg-brb-batch-strip";
        batchStrip.hidden = true;

        const batchCaption = document.createElement("span");
        batchCaption.className = "ssg-brb-batch-caption";
        batchCaption.textContent = "Batch:";

        const decBtn = document.createElement("button");
        decBtn.type = "button";
        decBtn.className = "ssg-brb-batch-btn";
        decBtn.textContent = "−";
        decBtn.title = "Decrease batch count";

        const batchInput = document.createElement("input");
        batchInput.type = "number";
        batchInput.className = "ssg-brb-batch-input";
        batchInput.min = String(MIN_BATCH_COUNT);
        batchInput.max = String(MAX_BATCH_COUNT);
        batchInput.step = "1";
        batchInput.value = String(MIN_BATCH_COUNT);
        batchInput.setAttribute("aria-label", "Batch count");

        const incBtn = document.createElement("button");
        incBtn.type = "button";
        incBtn.className = "ssg-brb-batch-btn";
        incBtn.textContent = "+";
        incBtn.title = "Increase batch count";

        const chimeBtn = document.createElement("button");
        chimeBtn.type = "button";
        chimeBtn.className = "ssg-brb-chime-btn";
        chimeBtn.title = "Toggle completion chime";
        chimeBtn.textContent = "🔔 Chime";
        const initChime = readDesktopChimeEnabled();
        chimeBtn.classList.toggle("is-active", initChime);
        chimeBtn.setAttribute("aria-pressed", initChime ? "true" : "false");

        const setBatchCount = (nextVal) => {
            const clamped = clampBatchCount(nextVal);
            node._brbBatchCount = clamped;
            if (!node._brbSweepArmed && !node._brbSweepMode) batchInput.value = String(clamped);
            return clamped;
        };

        const surgicalUnlock = createSurgicalUnlockTracker({
            chimeTarget: 7,
            batchTarget: 3,
            resetMs: 2500,
            onStage2Armed: () => {
                chimeBtn.classList.add("is-surgical-stage2");
                batchStrip.classList.add("is-surgical-stage2");
            },
            onReset: () => {
                chimeBtn.classList.remove("is-surgical-stage2");
                batchStrip.classList.remove("is-surgical-stage2");
            },
            onUnlock: async () => {
                chimeBtn.classList.remove("is-surgical-stage2");
                batchStrip.classList.remove("is-surgical-stage2");
                batchStrip.classList.add("is-surgical-unlocked");
                if (!node._brbRunning && !node._brbBusyFlashing) {
                    node._brbBusyFlashing = true;
                    try { await flashCyanBezel(bezel, 2); } finally { node._brbBusyFlashing = false; }
                }
                batchStrip.classList.remove("is-surgical-unlocked");
                openDesktopSurgicalSweepModal({
                    fetchApi: fetchComfyApi,
                    onRunSurgicalSweep: async (armData) => {
                        const totalRuns = Math.max(0, Number(armData?.total_runs || 0));
                        if (totalRuns <= 0) return;
                        node._brbSweepArmed = false;
                        node._brbSweepMode = true;
                        node._brbSurgicalMode = true;
                        node._brbSweepTotalRuns = totalRuns;
                        setNodeRunningVisual(node, true);
                        await queueBrbRuns(totalRuns);
                    },
                });
            },
        });

        const onDocReset = (e) => {
            if (!chimeBtn.contains(e.target) && !batchStrip.contains(e.target)) surgicalUnlock.tapOther();
        };
        document.addEventListener("pointerdown", onDocReset, true);
        const origOnRemoved = node.onRemoved;
        node.onRemoved = function () {
            document.removeEventListener("pointerdown", onDocReset, true);
            surgicalUnlock.destroy();
            if (typeof origOnRemoved === "function") origOnRemoved.apply(this, arguments);
        };

        for (const evtName of ["pointerdown", "mousedown", "click"]) {
            controlsRow.addEventListener(evtName, (e) => e.stopPropagation());
        }
        batchInput.addEventListener("keydown", (e) => e.stopPropagation());
        batchInput.addEventListener("input", () => {
            const parsed = Number.parseInt(batchInput.value.trim(), 10);
            if (Number.isFinite(parsed)) node._brbBatchCount = clampBatchCount(parsed);
        });
        batchInput.addEventListener("change", () => setBatchCount(batchInput.value));
        batchInput.addEventListener("blur", () => setBatchCount(batchInput.value));
        decBtn.addEventListener("click", (e) => {
            e.preventDefault(); e.stopPropagation();
            surgicalUnlock.tapOther();
            setBatchCount(clampBatchCount(node._brbBatchCount) - 1);
        });
        incBtn.addEventListener("click", (e) => {
            e.preventDefault(); e.stopPropagation();
            surgicalUnlock.tapOther();
            setBatchCount(clampBatchCount(node._brbBatchCount) + 1);
        });
        chimeBtn.addEventListener("click", (e) => {
            e.preventDefault(); e.stopPropagation();
            if (setDesktopChimeEnabled(!readDesktopChimeEnabled())) playDesktopChime();
            surgicalUnlock.tapChime();
        });
        batchStrip.addEventListener("click", (e) => {
            if (!decBtn.contains(e.target) && !incBtn.contains(e.target)) surgicalUnlock.tapBatch();
        });

        batchStrip.append(batchCaption, decBtn, batchInput, incBtn);
        controlsRow.append(batchStrip, chimeBtn);

        const sweepPrefWrap = document.createElement("div");
        sweepPrefWrap.className = "ssg-brb-sweep-pref-wrap";
        sweepPrefWrap.hidden = true;

        const sweepPrefBtn = document.createElement("button");
        sweepPrefBtn.type = "button";
        sweepPrefBtn.className = "ssg-brb-sweep-pref-btn";
        sweepPrefBtn.title = "Pick up to 8 preferred Character LoRAs per model family for Matrix Sweep";
        const sweepPrefIcon = document.createElement("span");
        sweepPrefIcon.textContent = "★";
        const sweepPrefLbl = document.createElement("span");
        sweepPrefLbl.textContent = "Character Preference";
        const sweepPrefBadge = document.createElement("span");
        sweepPrefBadge.className = "ssg-brb-sweep-pref-badge";
        sweepPrefBadge.hidden = true;
        sweepPrefBtn.append(sweepPrefIcon, sweepPrefLbl, sweepPrefBadge);

        const sweepDisarmBtn = document.createElement("button");
        sweepDisarmBtn.type = "button";
        sweepDisarmBtn.className = "ssg-brb-sweep-disarm-btn";
        sweepDisarmBtn.textContent = "✕";
        sweepDisarmBtn.title = "Disarm Matrix Sweep and return to Big Red Button";
        sweepDisarmBtn.hidden = true;

        for (const evtName of ["pointerdown", "mousedown", "click"]) {
            sweepPrefWrap.addEventListener(evtName, (e) => e.stopPropagation());
        }
        sweepPrefBtn.addEventListener("click", async (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (sweepPrefBtn.disabled) return;
            sweepPrefBtn.disabled = true;
            try {
                await openMatrixSweepLoraPreferenceExplorer({
                    onPreferencesChanged: (items, maxItems) => {
                        broadcastSweepPrefCountToAllBrbNodes(items.length, maxItems);
                    },
                });
            } catch (err) {
                console.error("[The Big Red Button] Character Preference picker error:", err);
            } finally {
                sweepPrefBtn.disabled = false;
            }
        });
        sweepDisarmBtn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (node._brbSweepMode) return;
            node._brbSweepArmed = false;
            node._brbSweepTotalRuns = 0;
            setNodeRunningVisual(node, false);
            fetch("/api/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
        });

        sweepPrefWrap.append(sweepPrefBtn, sweepDisarmBtn);

        root.appendChild(bezel);
        root.appendChild(label);
        root.appendChild(sweepPrefWrap);
        root.appendChild(controlsRow);

        node._brbRootEl = root;
        node._brbBezelEl = bezel;
        node._brbDomeEl = dome;
        node._brbLabelEl = label;
        node._brbSweepPrefWrapEl = sweepPrefWrap;
        node._brbSweepPrefBtnEl = sweepPrefBtn;
        node._brbSweepPrefBadgeEl = sweepPrefBadge;
        node._brbSweepDisarmBtnEl = sweepDisarmBtn;
        node._brbControlsRowEl = controlsRow;
        node._brbBatchStripEl = batchStrip;
        node._brbBatchInputEl = batchInput;
        node._brbBatchDecBtn = decBtn;
        node._brbBatchIncBtn = incBtn;
        node._brbChimeBtnEl = chimeBtn;
        syncSweepPrefBadgeOnNode(node);

        const queueBrbRuns = async (batchCount) => {
            const maxBatch = node._brbSweepMode ? MAX_SWEEP_BATCH_COUNT : MAX_BATCH_COUNT;
            const parsedBatch = Number.parseInt(String(batchCount ?? MIN_BATCH_COUNT), 10);
            const safeBatch = Math.max(
                MIN_BATCH_COUNT,
                Math.min(maxBatch, Number.isFinite(parsedBatch) ? parsedBatch : MIN_BATCH_COUNT)
            );
            if (!(node._brbActivePrompts instanceof Set)) {
                node._brbActivePrompts = new Set();
            }
            const targetNodeKey = String(node.id);
            const activeWorkflowId = String(app.rootGraph?.id || app.graph?.id || "").trim();
            const isFreshStart = node._brbActivePrompts.size === 0;
            node._brbQueueingCount = Number(node._brbQueueingCount || 0) + 1;
            if (isFreshStart) {
                node._brbLastExecutingPromptId = null;
                if (node._brbPendingPreviewUrl && node._brbPendingPreviewUrl !== node._brbLivePreviewUrl) {
                    try { URL.revokeObjectURL(node._brbPendingPreviewUrl); } catch (_) {}
                }
                node._brbPendingPreviewUrl = null;
                if (node._brbLivePreviewUrl) {
                    try { URL.revokeObjectURL(node._brbLivePreviewUrl); } catch (_) {}
                    node._brbLivePreviewUrl = null;
                }
                node._brbLastPreviewBlob = null;
                node._brbPreviewGen = Number(node._brbPreviewGen || 0) + 1;
                if (app.nodePreviewImages && typeof app.nodePreviewImages === "object") {
                    delete app.nodePreviewImages[targetNodeKey];
                }
                if (app.nodeOutputs && typeof app.nodeOutputs === "object") {
                    delete app.nodeOutputs[targetNodeKey];
                }
                node.imgs = null;
                node.imageIndex = null;
                node.setDirtyCanvas?.(true, true);
            }
            setNodeRunningVisual(node, true);
            try {
                for (let i = 0; i < safeBatch; i++) {
                    const payload = {
                        prompt: {
                            [targetNodeKey]: {
                                class_type: "TheBigRedButton",
                                inputs: {},
                            },
                        },
                        client_id: api?.clientId || "",
                        extra_data: {
                            ssg_lane: 99,
                            ssg_source: node._brbSweepMode ? "matrix_sweep" : "brb",
                            ...(node._brbSweepMode ? { ssg_app: "matrix_sweep" } : {}),
                            ...(activeWorkflowId ? { extra_pnginfo: { workflow: { id: activeWorkflowId } } } : {}),
                        },
                    };
                    const res = await fetchComfyApi("/prompt", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(payload),
                    });
                    let json = null;
                    try {
                        json = await res.json();
                    } catch (_) {
                        json = null;
                    }
                    if (!res.ok || json?.error) {
                        const errMsg = json?.error?.message || json?.error || `HTTP ${res.status}`;
                        throw new Error(typeof errMsg === "string" ? errMsg : JSON.stringify(errMsg));
                    }
                    if (json?.prompt_id) {
                        node._brbActivePrompts.add(String(json.prompt_id));
                    }
                    node._brbBatchRemaining = node._brbActivePrompts.size;
                    node._brbBatchTotal = Math.max(Number(node._brbBatchTotal || 0), node._brbBatchRemaining);
                    setNodeRunningVisual(node, true);
                }
            } catch (err) {
                node._brbBatchRemaining = node._brbActivePrompts.size;
                if (node._brbActivePrompts.size === 0) {
                    const wasSweep = Boolean(node._brbSweepMode);
                    node._brbFirstRunPending = false;
                    setNodeRunningVisual(node, false);
                    if (wasSweep) {
                        fetch("/api/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
                    }
                } else {
                    setNodeRunningVisual(node, true);
                }
                console.error("[The Big Red Button] Queue error:", err);
            } finally {
                node._brbQueueingCount = Math.max(0, Number(node._brbQueueingCount || 0) - 1);
            }
        };

        const depressBriefly = () => {
            dome.classList.add("is-pressed");
            setTimeout(() => dome.classList.remove("is-pressed"), 160);
        };

        dome.addEventListener("pointerdown", (e) => {
            if (e.button !== undefined && e.button !== 0) return;
            e.stopPropagation();
            dome.classList.add("is-pressed");
        });
        dome.addEventListener("pointerup", () => dome.classList.remove("is-pressed"));
        dome.addEventListener("pointerleave", () => dome.classList.remove("is-pressed"));
        dome.addEventListener("mousedown", (e) => e.stopPropagation());

        dome.addEventListener("click", async (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (node._brbBusyFlashing) return;

            const isMatrixSweep = Boolean(e.ctrlKey && e.altKey && e.shiftKey);
            if (isMatrixSweep) {
                if (node._brbSweepMode && node._brbBatchRemaining > 0) return;
                if (node._brbSweepArmed && !node._brbSweepMode) {
                    depressBriefly();
                    node._brbSweepArmed = false;
                    node._brbSweepTotalRuns = 0;
                    setNodeRunningVisual(node, false);
                    fetch("/api/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
                    return;
                }
                depressBriefly();
                node._brbBusyFlashing = true;
                node._brbSweepArmed = true;
                syncBatchStripSweepLock(node);
                try {
                    await flashCyanBezel(bezel, 3);
                    const res = await fetch("/api/ssg/brb/arm_matrix_sweep", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ source: "canvas" }),
                    });
                    if (res.ok) {
                        const data = await res.json();
                        const totalRuns = Math.max(0, Number(data?.total_runs || 0));
                        if (totalRuns > 0) {
                            node._brbSweepArmed = true;
                            node._brbSweepMode = false;
                            node._brbSweepTotalRuns = totalRuns;
                            fetchSweepPrefSummary();
                            setNodeRunningVisual(node, false);
                        } else {
                            node._brbSweepArmed = false;
                            node._brbSweepTotalRuns = 0;
                            setNodeRunningVisual(node, false);
                        }
                    } else {
                        node._brbSweepArmed = false;
                        node._brbSweepTotalRuns = 0;
                        setNodeRunningVisual(node, false);
                    }
                } catch (err) {
                    node._brbSweepArmed = false;
                    node._brbSweepMode = false;
                    node._brbSweepTotalRuns = 0;
                    setNodeRunningVisual(node, false);
                    fetch("/api/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
                    console.error("[The Big Red Button] Matrix Sweep arm error:", err);
                } finally {
                    node._brbBusyFlashing = false;
                }
                return;
            }

            if (node._brbSweepMode) return;
            if (node._brbSweepArmed) {
                depressBriefly();
                const plannedRuns = Math.max(0, Number(node._brbSweepTotalRuns || 0));
                if (plannedRuns > 0) {
                    node._brbSweepArmed = false;
                    node._brbSweepMode = true;
                    setNodeRunningVisual(node, true);
                    await queueBrbRuns(plannedRuns);
                } else {
                    node._brbSweepArmed = false;
                    setNodeRunningVisual(node, false);
                }
                return;
            }

            if (node._brbStatePromise) {
                try {
                    await node._brbStatePromise;
                } catch (_) {
                    // Fallback to default state
                }
                node._brbStatePromise = null;
            }

            depressBriefly();
            const state = node._brbState || { initialized: false, warning_strikes: 0 };

            if (!state.initialized && state.warning_strikes === 0) {
                node._brbBusyFlashing = true;
                try {
                    await flashCyanBezel(bezel, 3);
                    const nextState = { initialized: false, warning_strikes: 1 };
                    node._brbState = nextState;
                    broadcastStateToAllBrbNodes(nextState);
                    postBrbState({ warning_strikes: 1 });
                    openReaperModal(REAPER_QUOTE_STRIKE_1);
                } finally {
                    node._brbBusyFlashing = false;
                }
                return;
            }

            if (!state.initialized && state.warning_strikes === 1) {
                node._brbBusyFlashing = true;
                try {
                    await flashCyanBezel(bezel, 2);
                    const nextState = { initialized: false, warning_strikes: 2 };
                    node._brbState = nextState;
                    broadcastStateToAllBrbNodes(nextState);
                    postBrbState({ warning_strikes: 2 });
                    openReaperModal(REAPER_QUOTE_STRIKE_2);
                } finally {
                    node._brbBusyFlashing = false;
                }
                return;
            }

            if (!state.initialized && state.warning_strikes >= 2) {
                if (node._brbFirstRunPending) return;
                node._brbFirstRunPending = true;
                await queueBrbRuns(1);
                return;
            }

            const batchCount = setBatchCount(batchInput.value);
            await queueBrbRuns(batchCount);
        });

        if (typeof node.addDOMWidget === "function") {
            const domWidget = node.addDOMWidget("brb_ui", "custom", root, {
                serialize: false,
                hideOnZoom: false,
                computeSize: (width) => {
                    const w = Math.max(BASE_NODE_WIDTH, Number(width || BASE_NODE_WIDTH));
                    const extraH =
                        (node._brbBatchVisible ? BATCH_STRIP_EXTRA_HEIGHT : 0) +
                        (node._brbSweepPrefVisible ? SWEEP_PREF_EXTRA_HEIGHT : 0);
                    return [w, BASE_WIDGET_HEIGHT + extraH];
                },
            });
            if (domWidget) {
                domWidget.serialize = false;
            }
        }

        if (typeof node.setSize === "function") {
            node.setSize([BASE_NODE_WIDTH, BASE_NODE_HEIGHT]);
        } else {
            node.size = [BASE_NODE_WIDTH, BASE_NODE_HEIGHT];
        }

        const origOnExecuted = node.onExecuted;
        node.onExecuted = function (message) {
            if (typeof origOnExecuted === "function") {
                origOnExecuted.apply(this, arguments);
            }
            if (this._brbActivePrompts instanceof Set && this._brbActivePrompts.size > 0) {
                return;
            }
            handleBrbExecutedOutput(this, message);
        };

        const origOnRemovedPreview = node.onRemoved;
        node.onRemoved = function () {
            if (this._brbPendingPreviewUrl && this._brbPendingPreviewUrl !== this._brbLivePreviewUrl) {
                try { URL.revokeObjectURL(this._brbPendingPreviewUrl); } catch (_) {}
            }
            this._brbPendingPreviewUrl = null;
            if (this._brbLivePreviewUrl) {
                try { URL.revokeObjectURL(this._brbLivePreviewUrl); } catch (_) {}
                this._brbLivePreviewUrl = null;
            }
            this._brbLastPreviewBlob = null;
            if (typeof origOnRemovedPreview === "function") {
                return origOnRemovedPreview.apply(this, arguments);
            }
        };
    },
});
