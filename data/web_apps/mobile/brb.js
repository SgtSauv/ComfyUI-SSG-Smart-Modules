// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/brb.js
// Status: Standalone Big Red Button (/ssg/brb) Mobile Client Controller, Multi-Strike Reaper Prompt, Batch Queueing & Output Gallery
// ==========================================================================

import {
  openMobileSweepPrefExplorer,
  closeMobileSweepPrefExplorer,
  isMobileSweepPrefExplorerOpen,
} from "/ssg/mobile/assets/sweep_pref_picker.js";
import {
  createMobileSurgicalUnlockTracker,
  createMobileSurgicalController,
} from "/ssg/mobile/assets/surgical_sweep_ui.js";

const CHIME_KEY = "ssg_brb_chime_enabled";
const BRB_SESSION_STORAGE_KEY = "ssg_brb_session_rel_path";
const SWEEP_SESSION_STORAGE_KEY = "ssg_brb_sweep_session_rel_path";
const CLIENT_ID = `ssg_brb_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
const MAX_MOBILE_BATCH_COUNT = 20;
const MAX_SWEEP_BATCH_COUNT = 200;
const SWEEP_TAP_TARGET = 7;
const SWEEP_TAP_RESET_MS = 1800;

const REAPER_QUOTE_STRIKE_1 =
  "Hey buddy, are you sure you really want to do that? That's a big red button. If you've ever watched any TV or anime, you know what happens when you push a big red button, don't you?";
const REAPER_QUOTE_STRIKE_2 =
  "I'm giving you one last chance. You might not want to do this. I hope you're ready for the consequences.";
const REAPER_QUOTE_FINALE =
  "You found the Easter egg — the classified BRB manual inside the SSG Hub Document Viewer (?) has been decrypted.";

let BRB_STATE = { initialized: false, warning_strikes: 0 };
let BUSY_FLASHING = false;
let SWEEP_ARMED = false;
let SWEEP_MODE = false;
let SURGICAL_MODE = false;
let SWEEP_COMPLETE = false;
let SWEEP_TOTAL_RUNS = 0;
let SWEEP_PREF_COUNT = 0;
let SWEEP_PREF_MAX = 8;
let ACTIVE_BRB_SESSION = "";
let ACTIVE_SWEEP_SESSION = "";
let SURGICAL_CTRL = null;
let SURGICAL_UNLOCK_TRACKER = null;
let SWEEP_TAP_COUNT = 0;
let SWEEP_TAP_TIMER = null;
let BATCH_COUNT = 1;
let ACTIVE_PROMPTS = new Set();
let BRB_WS = null;
let BRB_WS_TIMER = null;
let BRB_WS_PAUSED = false;
let BRB_QUEUE_POLL_TIMER = null;
let BRB_QUEUE_SYNC_INFLIGHT = false;
let BRB_HISTORY_READY = false;
let BRB_POPSTATE_SKIP = 0;
let CHIME_ENABLED = localStorage.getItem(CHIME_KEY) !== "0";
let GALLERY_IMAGES = [];
let LB_IDX = 0;
let ACTIVE_VIEW = "button";
let READY_BANNER_ON_END = null;
let BRB_LB_ZOOM = null;
let OVERSEER_VRAM_LOCK = { locked: false, model: "", vram_mb: 0 };

function applyBrbVramLock(lockInfo) {
  const locked = Boolean(lockInfo && lockInfo.locked);
  const model = String(lockInfo?.model || "Ollama LLM").trim() || "Ollama LLM";
  OVERSEER_VRAM_LOCK = { locked, model, vram_mb: Number(lockInfo?.vram_mb || 0) };

  let banner = document.getElementById("ssgVramLockBanner");
  if (!banner) {
    const topbar = document.querySelector(".ssg-topbar");
    if (topbar && topbar.parentNode) {
      banner = document.createElement("div");
      banner.id = "ssgVramLockBanner";
      banner.className = "ssg-vram-lock-banner";
      banner.setAttribute("role", "alert");
      banner.hidden = true;
      topbar.parentNode.insertBefore(banner, topbar.nextSibling);
    }
  }
  if (banner) {
    banner.hidden = !locked;
    if (locked) {
      banner.innerHTML = `<span class="ssg-vram-lock-dot" aria-hidden="true"></span><span>OVERSEER IN VRAM (${esc(model)}) — COMFYUI LOCKED (Unload VRAM in Overseer :8097 to render)</span>`;
    }
  }
  const dome = document.getElementById("brbDome");
  if (dome) {
    dome.disabled = locked;
    dome.classList.toggle("is-vram-locked", locked);
    dome.title = locked ? `ComfyUI locked while Overseer holds ${model} in VRAM` : "";
  }
}

async function checkBrbVramLock(forceRefresh = false) {
  try {
    const url = forceRefresh ? "/ssg/mobile/vram_lock?refresh=1" : "/ssg/mobile/vram_lock";
    const res = await fetch(url, { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      applyBrbVramLock(data);
      return data;
    }
  } catch (_) {}
  return OVERSEER_VRAM_LOCK;
}

function showToast(msg, isErr = false) {
  const stack = document.getElementById("brbToasts");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `ssg-toast${isErr ? " err" : ""}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function playChime() {
  if (!CHIME_ENABLED) return;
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
      gain.gain.exponentialRampToValueAtTime(0.18, now + start + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + start + dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + start);
      osc.stop(now + start + dur + 0.02);
    }
  } catch (_) {}
}

function getSessionStorageKey(appName) {
  return appName === "matrix_sweep" ? SWEEP_SESSION_STORAGE_KEY : BRB_SESSION_STORAGE_KEY;
}

function getActiveSessionState() {
  const isSweep = Boolean((SWEEP_ARMED || SWEEP_MODE || SWEEP_COMPLETE) && ACTIVE_SWEEP_SESSION);
  return isSweep
    ? { scope: "matrix_sweep", session: ACTIVE_SWEEP_SESSION, prefix: "output/mobile_apps/Matrix_Sweep" }
    : { scope: "brb", session: ACTIVE_BRB_SESSION, prefix: "output/mobile_apps/BRB" };
}

function syncBrbSessionSubtitle() {
  const subEl = document.getElementById("brbSubStatus");
  if (!subEl) return;
  const { scope, session } = getActiveSessionState();
  if (scope === "matrix_sweep" && session) {
    subEl.textContent = `Matrix Sweep · Session ${session}`;
  } else if (session) {
    subEl.textContent = `Session ${session}`;
  } else {
    subEl.textContent = "Zero-Settings Surprise Generator";
  }
}

async function ensureMobileSession(appName = "brb", { forceNew = false } = {}) {
  const cleanApp = appName === "matrix_sweep" ? "matrix_sweep" : "brb";
  const storageKey = getSessionStorageKey(cleanApp);
  let cached = "";
  try {
    cached = String(sessionStorage.getItem(storageKey) || "").trim();
  } catch (_) {
    cached = "";
  }
  const inMemory = cleanApp === "matrix_sweep" ? ACTIVE_SWEEP_SESSION : ACTIVE_BRB_SESSION;
  const currentVal = cached || inMemory;

  let res;
  if (forceNew) {
    const reqBody = { app: cleanApp };
    if (currentVal) reqBody.current_session = currentVal;
    res = await fetch("/ssg/mobile/session/new", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody),
    });
  } else {
    const params = new URLSearchParams({ app: cleanApp });
    if (currentVal) params.set("current_session", currentVal);
    res = await fetch(`/ssg/mobile/session?${params.toString()}`, { cache: "no-store" });
  }
  const data = await res.json();
  if (!res.ok || !data?.rel_path) {
    throw new Error(data?.error || `Session allocation failed (HTTP ${res.status})`);
  }
  const relPath = String(data.rel_path).trim();
  if (cleanApp === "matrix_sweep") {
    ACTIVE_SWEEP_SESSION = relPath;
  } else {
    ACTIVE_BRB_SESSION = relPath;
  }
  try {
    sessionStorage.setItem(storageKey, relPath);
  } catch (_) {}
  syncBrbSessionSubtitle();
  return relPath;
}

function syncBrbBatchLock() {
  const locked = Boolean(SWEEP_ARMED || SWEEP_MODE);
  const stepper = document.querySelector(".ssg-stepper");
  const decBtn = document.getElementById("brbBatchDec");
  const incBtn = document.getElementById("brbBatchInc");
  const countEl = document.getElementById("brbBatchCount");
  if (stepper) {
    stepper.classList.toggle("is-sweep-locked", locked);
    stepper.style.opacity = locked ? "0.45" : "";
    stepper.style.pointerEvents = locked ? "none" : "";
  }
  if (decBtn) decBtn.disabled = locked;
  if (incBtn) incBtn.disabled = locked;
  if (countEl) {
    countEl.textContent = locked ? "N/A" : String(BATCH_COUNT);
  }
}

function syncBrbSweepPrefBtn() {
  const btn = document.getElementById("brbSweepPrefBtn");
  const badge = document.getElementById("brbSweepPrefBadge");
  const isSweepActive = Boolean(SWEEP_ARMED || SWEEP_MODE || SWEEP_COMPLETE);
  if (btn) {
    btn.hidden = !isSweepActive;
  }
  if (badge) {
    const hasCount = SWEEP_PREF_COUNT > 0;
    badge.hidden = !hasCount;
    if (hasCount) badge.textContent = `${SWEEP_PREF_COUNT}/${SWEEP_PREF_MAX}`;
  }
}

async function fetchBrbSweepPrefSummary() {
  try {
    const res = await fetch("/ssg/brb/matrix_sweep_preferences", { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      SWEEP_PREF_COUNT = Math.max(0, Number(data?.count ?? (Array.isArray(data?.items) ? data.items.length : 0)));
      SWEEP_PREF_MAX = Math.max(1, Number(data?.max_items || 8));
      syncBrbSweepPrefBtn();
    }
  } catch (_) {}
}

async function openBrbSweepPrefPicker() {
  const btn = document.getElementById("brbSweepPrefBtn");
  if (btn && btn.disabled) return;
  if (btn) btn.disabled = true;
  try {
    await openMobileSweepPrefExplorer({
      showToast,
      onPreferencesChanged: (items, maxItems) => {
        SWEEP_PREF_COUNT = Array.isArray(items) ? items.length : 0;
        SWEEP_PREF_MAX = Math.max(1, Number(maxItems || 8));
        syncBrbSweepPrefBtn();
      },
      onClose: ({ fromHistory } = {}) => {
        if (!fromHistory) stepBackBrbHistory("sweep_prefs");
      },
    });
    pushBrbHistoryState("sweep_prefs");
  } catch (err) {
    showToast(`Character Preference error: ${err.message}`, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

function syncBrbDomeVisuals({ running = null, remainingCount = ACTIVE_PROMPTS.size } = {}) {
  const isNormalRunning = running !== null ? Boolean(running) : ACTIVE_PROMPTS.size > 0;
  const bezel = document.getElementById("brbBezel");
  const dome = document.getElementById("brbDome");
  const lbl = document.getElementById("brbDomeLabel");

  const isSweepRunning = Boolean(SWEEP_MODE);
  const isSweepSolid = Boolean(!isSweepRunning && (SWEEP_ARMED || SWEEP_COMPLETE));
  const isRedRunning = Boolean(!isSweepRunning && !isSweepSolid && isNormalRunning);

  if (bezel) {
    if (isSweepRunning || isSweepSolid || isRedRunning) {
      bezel.classList.remove("is-cyan-2", "is-cyan-3");
    }
    bezel.classList.toggle("is-running", isRedRunning);
    bezel.classList.toggle("is-sweep-armed", isSweepSolid);
    bezel.classList.toggle("is-sweep-running", isSweepRunning);
  }
  if (dome) {
    dome.classList.toggle("is-sweep-armed", isSweepSolid);
    dome.classList.toggle("is-sweep-running", isSweepRunning);
  }
  if (lbl) {
    if (isSweepRunning) {
      lbl.textContent = SURGICAL_MODE ? "Surgical Sweep..." : "Matrix Sweep...";
      lbl.style.color = "#67E8F9";
    } else if (SWEEP_ARMED) {
      lbl.textContent = "Matrix Sweep Ready";
      lbl.style.color = "#67E8F9";
    } else if (SWEEP_COMPLETE) {
      lbl.textContent = SURGICAL_MODE ? "Surgical Sweep Complete" : "Matrix Sweep Complete";
      lbl.style.color = "#67E8F9";
    } else if (isRedRunning) {
      const count = Math.max(0, Number(remainingCount || 0));
      lbl.textContent = count > 1 ? `Cooking up a surprise… (${count} left)` : "Cooking up a surprise…";
      lbl.style.color = "#FCA5A5";
    } else {
      lbl.textContent = "The Big Red Button";
      lbl.style.color = "#E2E8F0";
    }
  }
  syncBrbBatchLock();
  syncBrbSweepPrefBtn();
  syncBrbSessionSubtitle();
}

function resetMatrixSweepState({ cancelServer = false, refreshGallery = true } = {}) {
  document.getElementById("brbSweepChoiceOverlay")?.remove();
  if (isMobileSweepPrefExplorerOpen()) closeMobileSweepPrefExplorer({ fromHistory: true });
  SWEEP_ARMED = false;
  SWEEP_MODE = false;
  SURGICAL_MODE = false;
  SWEEP_COMPLETE = false;
  SWEEP_TOTAL_RUNS = 0;
  syncBrbDomeVisuals({ running: false, remainingCount: 0 });
  setProgress(false);
  if (cancelServer) {
    fetch("/ssg/brb/cancel_matrix_sweep", { method: "POST" }).catch(() => {});
  }
  if (refreshGallery) {
    refreshBrbGallery();
  }
}

function openMatrixSweepChoiceModal() {
  document.getElementById("brbSweepChoiceOverlay")?.remove();
  const overlay = document.createElement("div");
  overlay.id = "brbSweepChoiceOverlay";
  overlay.className = "brb-sweep-choice-overlay";

  const card = document.createElement("div");
  card.className = "brb-sweep-choice-card";

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "brb-reaper-close";
  closeBtn.setAttribute("aria-label", "Close");
  closeBtn.textContent = "✕";

  const title = document.createElement("h3");
  title.className = "brb-sweep-choice-title";
  title.textContent = "Matrix Sweep Complete";

  const sub = document.createElement("p");
  sub.className = "brb-sweep-choice-sub";
  sub.textContent = ACTIVE_SWEEP_SESSION
    ? `output/mobile_apps/Matrix_Sweep/${ACTIVE_SWEEP_SESSION}`
    : "Choose your next action";

  const actions = document.createElement("div");
  actions.className = "brb-sweep-choice-actions";

  const backBtn = document.createElement("button");
  backBtn.type = "button";
  backBtn.className = "brb-sweep-choice-btn brb-sweep-choice-btn-red";
  backBtn.textContent = "Back to The Big Red Button";
  backBtn.addEventListener("click", () => {
    overlay.remove();
    resetMatrixSweepState({ cancelServer: false, refreshGallery: true });
  });

  const againBtn = document.createElement("button");
  againBtn.type = "button";
  againBtn.className = "brb-sweep-choice-btn brb-sweep-choice-btn-cyan";
  againBtn.textContent = "Run Another Matrix Sweep";
  againBtn.addEventListener("click", async () => {
    overlay.remove();
    await armMobileMatrixSweep({ forceNewSession: true });
  });

  actions.append(backBtn, againBtn);
  card.append(closeBtn, title, sub, actions);
  overlay.appendChild(card);

  closeBtn.addEventListener("click", () => overlay.remove());
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) overlay.remove();
  });
  document.body.appendChild(overlay);
}

function getSweepProgressState(remainingCount, stepVal = null, stepMax = null) {
  const rem = Math.max(0, Number(remainingCount || 0));
  const total = Math.max(SWEEP_TOTAL_RUNS, rem, 1);
  const completed = Math.max(0, total - rem);
  const currentRun = Math.min(total, completed + 1);
  const modePrefix = SURGICAL_MODE ? "Surgical Sweep" : "Matrix Sweep";
  if (stepVal !== null && stepMax !== null) {
    const safeMax = Math.max(1, Number(stepMax || 1));
    const safeVal = Math.max(0, Math.min(safeMax, Number(stepVal || 0)));
    const pct = ((completed + safeVal / safeMax) / total) * 100;
    return {
      label: `${modePrefix} · Run ${currentRun}/${total} · Step ${safeVal}/${safeMax}`,
      pct,
    };
  }
  const pct = Math.max(5, (completed / total) * 100);
  return {
    label: `${modePrefix} · Run ${currentRun}/${total} (${rem} left)`,
    pct,
  };
}

function setProgress(visible, label = "", pct = 0) {
  const wrap = document.getElementById("brbProgressWrap");
  if (!wrap) return;
  wrap.hidden = !visible;
  if (visible) {
    document.getElementById("brbProgressLabel").textContent = label;
    const c = Math.max(0, Math.min(100, Math.round(pct)));
    document.getElementById("brbProgressPct").textContent = `${c}%`;
    document.getElementById("brbProgressFill").style.width = `${c}%`;
  }
}

function flashCyanBezel(pulses) {
  return new Promise((resolve) => {
    const bezel = document.getElementById("brbBezel");
    if (!bezel) return resolve();
    const cls = pulses === 3 ? "is-cyan-3" : "is-cyan-2";
    bezel.classList.remove("is-running", "is-sweep-armed", "is-sweep-running", "is-cyan-2", "is-cyan-3");
    void bezel.offsetWidth;
    bezel.classList.add(cls);
    const onEnd = () => {
      bezel.removeEventListener("animationend", onEnd);
      bezel.classList.remove(cls);
      resolve();
    };
    bezel.addEventListener("animationend", onEnd);
  });
}

function openReaperModal(quoteText) {
  document.getElementById("brbReaperOverlay")?.remove();
  const overlay = document.createElement("div");
  overlay.id = "brbReaperOverlay";
  overlay.className = "brb-reaper-overlay";

  const card = document.createElement("div");
  card.className = "brb-reaper-card";

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "brb-reaper-close";
  closeBtn.textContent = "✕";

  const avatar = document.createElement("img");
  avatar.className = "brb-reaper-avatar";
  avatar.src = `/ssg/brb/reaper_avatar?t=${Date.now()}`;
  avatar.alt = "";

  const quote = document.createElement("p");
  quote.className = "brb-reaper-quote";
  quote.textContent = `"${quoteText}"`;

  card.append(closeBtn, avatar, quote);

  overlay.appendChild(card);
  closeBtn.addEventListener("click", () => overlay.remove());
  overlay.addEventListener("click", e => { if (e.target === overlay) overlay.remove(); });
  document.body.appendChild(overlay);
}
async function fetchBrbState() {
  try {
    const res = await fetch("/ssg/brb/state", { cache: "no-store" });
    if (res.ok) {
      const d = await res.json();
      BRB_STATE = {
        initialized: Boolean(d?.initialized),
        warning_strikes: Math.max(0, Number(d?.warning_strikes || 0)),
      };
    }
  } catch (_) {}
  return BRB_STATE;
}

async function postBrbState(payload) {
  try {
    const res = await fetch("/ssg/brb/state", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      const d = await res.json();
      BRB_STATE = {
        initialized: Boolean(d?.initialized),
        warning_strikes: Math.max(0, Number(d?.warning_strikes || 0)),
      };
    }
  } catch (_) {}
}

async function queueBrbBatch(count, { isSweep = false, isSurgical = false, sessionSubpath: explicitSession = "" } = {}) {
  const maxBatch = isSweep ? MAX_SWEEP_BATCH_COUNT : MAX_MOBILE_BATCH_COUNT;
  const n = Math.max(1, Math.min(maxBatch, Number(count) || 1));
  let queued = 0;
  if (isSweep) {
    SWEEP_ARMED = false;
    SWEEP_MODE = true;
    SURGICAL_MODE = Boolean(isSurgical);
    SWEEP_COMPLETE = false;
    SWEEP_TOTAL_RUNS = Math.max(SWEEP_TOTAL_RUNS, n);
  }
  syncBrbDomeVisuals({ running: true, remainingCount: ACTIVE_PROMPTS.size + n });
  try {
    const appName = isSweep ? "matrix_sweep" : "brb";
    const sessionSubpath = String(explicitSession || "").trim() || await ensureMobileSession(appName);
    if (isSweep && sessionSubpath) {
      ACTIVE_SWEEP_SESSION = sessionSubpath;
      try {
        sessionStorage.setItem(SWEEP_SESSION_STORAGE_KEY, ACTIVE_SWEEP_SESSION);
      } catch (_) {}
    }
    const extraPayload = {
      ssg_lane: 99,
      ssg_source: isSweep ? "matrix_sweep" : "mobile_brb",
      ssg_app: appName,
      ssg_session_subpath: sessionSubpath,
    };
    for (let i = 0; i < n; i++) {
      const prompt = {
        "1": {
          class_type: "TheBigRedButton",
          inputs: {},
        },
      };
      const res = await fetch("/prompt", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt,
          client_id: CLIENT_ID,
          extra_data: {
            ...extraPayload,
            extra_pnginfo: { ...extraPayload },
          },
        }),
      });
      const json = await res.json();
      if (res.status === 423 || json?.overseer_vram_lock?.locked) {
        if (json?.overseer_vram_lock) applyBrbVramLock(json.overseer_vram_lock);
        else await checkBrbVramLock(true);
        throw new Error(json.error?.message || json.error || "ComfyUI locked by SSG Overseer VRAM.");
      }
      if (!res.ok || json.error) {
        throw new Error(json.error?.message || json.error || `HTTP ${res.status}`);
      }
      if (json.prompt_id) ACTIVE_PROMPTS.add(json.prompt_id);
      queued += 1;
    }
    const rem = ACTIVE_PROMPTS.size || queued;
    syncBrbDomeVisuals({ running: true, remainingCount: rem });
    if (isSweep) {
      const sp = getSweepProgressState(rem);
      setProgress(true, sp.label, sp.pct);
      const labelPrefix = isSurgical ? "Surgical Sweep" : "Matrix Sweep";
      showToast(`${labelPrefix} launched: ${queued} run${queued > 1 ? "s" : ""} queued`);
    } else {
      setProgress(true, `Queued ${rem} surprise${rem > 1 ? "s" : ""}…`, 5);
      showToast(`Queued ${queued} Big Red Button run${queued > 1 ? "s" : ""}!`);
    }
    if (!BRB_WS || BRB_WS.readyState !== WebSocket.OPEN) startBrbQueuePoll();
  } catch (err) {
    if (ACTIVE_PROMPTS.size === 0) {
      if (SWEEP_MODE) {
        resetMatrixSweepState({ cancelServer: true, refreshGallery: true });
      } else {
        syncBrbDomeVisuals({ running: false, remainingCount: 0 });
        setProgress(false);
      }
    } else {
      syncBrbDomeVisuals({ running: true, remainingCount: ACTIVE_PROMPTS.size });
    }
    showToast(`Queue failed: ${err.message}`, true);
  }
}

function resetSweepTapCounter() {
  SWEEP_TAP_COUNT = 0;
  if (SWEEP_TAP_TIMER !== null) {
    clearTimeout(SWEEP_TAP_TIMER);
    SWEEP_TAP_TIMER = null;
  }
}

async function armMobileMatrixSweep({ forceNewSession = false } = {}) {
  if (BUSY_FLASHING || SWEEP_ARMED || SWEEP_MODE) return;
  document.getElementById("brbSweepChoiceOverlay")?.remove();
  BUSY_FLASHING = true;
  try {
    await flashCyanBezel(3);
    const sweepSession = await ensureMobileSession("matrix_sweep", { forceNew: forceNewSession });
    const res = await fetch("/ssg/brb/arm_matrix_sweep", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: "mobile",
        session_subpath: sweepSession,
      }),
    });
    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = null;
    }
    if (!res.ok || !data?.success) {
      throw new Error(data?.error || `HTTP ${res.status}`);
    }
    const totalRuns = Math.max(0, Number(data?.total_runs || 0));
    if (totalRuns <= 0) {
      syncBrbDomeVisuals();
      showToast("Matrix Sweep: no compatible installed image families found.", true);
      return;
    }
    SWEEP_ARMED = true;
    SWEEP_MODE = false;
    SWEEP_COMPLETE = false;
    SWEEP_TOTAL_RUNS = totalRuns;
    if (data?.session_subpath) {
      ACTIVE_SWEEP_SESSION = String(data.session_subpath).trim();
      try {
        sessionStorage.setItem(SWEEP_SESSION_STORAGE_KEY, ACTIVE_SWEEP_SESSION);
      } catch (_) {}
    }
    syncBrbDomeVisuals();
    fetchBrbSweepPrefSummary();
    setProgress(false);
    await refreshBrbGallery();
    showToast(`Matrix Sweep armed (${totalRuns} runs) - tap button to launch`);
  } catch (err) {
    resetMatrixSweepState({ cancelServer: true, refreshGallery: true });
    showToast(`Matrix Sweep failed: ${err.message}`, true);
  } finally {
    BUSY_FLASHING = false;
  }
}

function handleBrandHeaderTap() {
  if (BUSY_FLASHING || SWEEP_ARMED || SWEEP_MODE) return;
  SWEEP_TAP_COUNT += 1;
  if (SWEEP_TAP_TIMER !== null) {
    clearTimeout(SWEEP_TAP_TIMER);
    SWEEP_TAP_TIMER = null;
  }
  if (SWEEP_TAP_COUNT >= SWEEP_TAP_TARGET) {
    resetSweepTapCounter();
    armMobileMatrixSweep();
    return;
  }
  SWEEP_TAP_TIMER = setTimeout(resetSweepTapCounter, SWEEP_TAP_RESET_MS);
}

async function handleButtonPress() {
  if (BUSY_FLASHING || SWEEP_MODE) return;
  const lockCheck = await checkBrbVramLock(true);
  if (lockCheck?.locked) {
    showToast(`ComfyUI locked while Overseer holds ${lockCheck.model || "LLM"} in VRAM.`, true);
    return;
  }

  if (SWEEP_ARMED) {
    SWEEP_ARMED = false;
    SWEEP_MODE = true;
    SWEEP_COMPLETE = false;
    syncBrbDomeVisuals({ running: true, remainingCount: SWEEP_TOTAL_RUNS });
    await queueBrbBatch(SWEEP_TOTAL_RUNS, { isSweep: true });
    return;
  }

  if (SWEEP_COMPLETE) {
    openMatrixSweepChoiceModal();
    return;
  }

  await fetchBrbState();

  if (!BRB_STATE.initialized && BRB_STATE.warning_strikes === 0) {
    BUSY_FLASHING = true;
    try {
      await flashCyanBezel(3);
      await postBrbState({ warning_strikes: 1 });
      openReaperModal(REAPER_QUOTE_STRIKE_1);
    } finally {
      BUSY_FLASHING = false;
    }
    return;
  }

  if (!BRB_STATE.initialized && BRB_STATE.warning_strikes === 1) {
    BUSY_FLASHING = true;
    try {
      await flashCyanBezel(2);
      await postBrbState({ warning_strikes: 2 });
      openReaperModal(REAPER_QUOTE_STRIKE_2);
    } finally {
      BUSY_FLASHING = false;
    }
    return;
  }

  if (!BRB_STATE.initialized && BRB_STATE.warning_strikes >= 2) {
    BRB_STATE.initialized = true;
    await queueBrbBatch(BATCH_COUNT);
    return;
  }

  await queueBrbBatch(BATCH_COUNT);
}

async function cancelBrbQueue() {
  const wasSweepArmed = SWEEP_ARMED;
  const wasSweepRunning = SWEEP_MODE;
  const wasSweep = wasSweepArmed || wasSweepRunning;
  try {
    if (ACTIVE_PROMPTS.size > 0) {
      try {
        await fetch("/api/queue", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ delete: Array.from(ACTIVE_PROMPTS) }),
        });
      } catch (_) {}
    }
    if (!wasSweepArmed || ACTIVE_PROMPTS.size > 0) {
      await fetch("/interrupt", { method: "POST" });
    }
    if (wasSweep) {
      try {
        await fetch("/ssg/brb/cancel_matrix_sweep", { method: "POST" });
      } catch (_) {}
    }
    ACTIVE_PROMPTS.clear();
    stopBrbQueuePoll();
    if (wasSweep) {
      resetMatrixSweepState({ cancelServer: false, refreshGallery: true });
      showToast(wasSweepArmed ? "Matrix Sweep disarmed" : "Matrix Sweep cancelled");
    } else {
      syncBrbDomeVisuals({ running: false, remainingCount: 0 });
      setProgress(false);
      showToast("Interrupt sent to ComfyUI");
    }
  } catch (err) {
    if (wasSweep) {
      ACTIVE_PROMPTS.clear();
      stopBrbQueuePoll();
      resetMatrixSweepState({ cancelServer: true, refreshGallery: true });
    }
    showToast(`Cancel error: ${err.message}`, true);
  }
}

function isBrbPromptEntry(promptObj, extraData) {
  if (extraData && typeof extraData === "object") {
    const src = String(extraData.ssg_source || extraData.extra_pnginfo?.ssg_source || "").toLowerCase();
    const appTag = String(extraData.ssg_app || extraData.extra_pnginfo?.ssg_app || "").toLowerCase();
    if (src === "casting_couch" || appTag === "casting_couch" || extraData.ssg_casting_couch || extraData.extra_pnginfo?.ssg_casting_couch) {
      return false;
    }
    if (extraData.ssg_lane === 99 || src === "brb" || src === "mobile_brb" || src === "matrix_sweep") return true;
  }
  if (!promptObj || typeof promptObj !== "object") return false;
  for (const node of Object.values(promptObj)) {
    if (!node || typeof node !== "object") continue;
    const cls = String(node.class_type || "");
    if (cls === "TheBigRedButton" || cls === "SSGBigRedButton") return true;
    const inp = node.inputs || {};
    const sock = String(inp.target_socket || "").trim();
    if (sock === "SSG_BRB_LANE_99" || sock === "Lane 99") return true;
    for (const k of ["deck_config", "salon_config"]) {
      const raw = inp[k];
      if (typeof raw === "string" && (raw.replace(/\s+/g, "").includes('"bus_lane":99') || raw.includes("SSG_BRB_LANE_99"))) {
        return true;
      }
    }
  }
  return false;
}

async function fetchBrbQueueSnapshot() {
  try {
    const res = await fetch("/ssg/mobile/queue_status?scope=brb", { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      if (data?.status === "success") {
        return {
          runningIds: Array.isArray(data.running_ids) ? data.running_ids : [],
          pendingIds: Array.isArray(data.pending_ids) ? data.pending_ids : [],
        };
      }
    }
  } catch (_) {}
  try {
    const res = await fetch("/api/queue", { cache: "no-store" });
    if (!res.ok) return null;
    const q = await res.json();
    const extract = (list) => {
      const ids = [];
      for (const entry of (Array.isArray(list) ? list : [])) {
        if (!Array.isArray(entry) || entry.length < 3) continue;
        const pid = String(entry[1] || "");
        if (pid && isBrbPromptEntry(entry[2], entry[3])) ids.push(pid);
      }
      return ids;
    };
    return {
      runningIds: extract(q?.queue_running),
      pendingIds: extract(q?.queue_pending),
    };
  } catch (_) {
    return null;
  }
}

function stopBrbQueuePoll() {
  if (BRB_QUEUE_POLL_TIMER !== null) {
    clearInterval(BRB_QUEUE_POLL_TIMER);
    BRB_QUEUE_POLL_TIMER = null;
  }
}

function startBrbQueuePoll() {
  if (BRB_QUEUE_POLL_TIMER !== null || BRB_WS_PAUSED || document.hidden) return;
  BRB_QUEUE_POLL_TIMER = setInterval(() => {
    if (document.hidden || ACTIVE_PROMPTS.size === 0) {
      stopBrbQueuePoll();
      return;
    }
    syncBrbQueueStatus();
  }, 3000);
}

async function syncBrbQueueStatus() {
  if (BRB_QUEUE_SYNC_INFLIGHT) return;
  BRB_QUEUE_SYNC_INFLIGHT = true;
  try {
    const snap = await fetchBrbQueueSnapshot();
    if (!snap) return;
    const prevIds = new Set(ACTIVE_PROMPTS);
    const liveIds = new Set([...snap.runningIds, ...snap.pendingIds]);
    let completedAny = false;
    for (const oldId of prevIds) {
      if (!liveIds.has(oldId)) {
        completedAny = true;
        break;
      }
    }
    ACTIVE_PROMPTS = liveIds;
    const total = liveIds.size;

    if (completedAny) {
      refreshBrbGallery().then(() => {
        if (GALLERY_IMAGES.length > 0) flashSurpriseReadyBanner();
      });
    }

    if (total > 0) {
      syncBrbDomeVisuals({ running: true, remainingCount: total });
      const wrap = document.getElementById("brbProgressWrap");
      if (wrap && wrap.hidden) {
        if (SWEEP_MODE) {
          const sp = getSweepProgressState(total);
          setProgress(true, sp.label, sp.pct);
        } else {
          const lbl = snap.runningIds.length > 0
            ? (total > 1 ? `Running The Big Red Button · ${total} remaining…` : "Running The Big Red Button…")
            : `${total} surprise${total > 1 ? "s" : ""} queued…`;
          setProgress(true, lbl, snap.runningIds.length > 0 ? 15 : 5);
        }
      }
      if (!BRB_WS || BRB_WS.readyState !== WebSocket.OPEN) startBrbQueuePoll();
      else stopBrbQueuePoll();
    } else {
      stopBrbQueuePoll();
      const bezel = document.getElementById("brbBezel");
      if (SWEEP_MODE) {
        SWEEP_MODE = false;
        SWEEP_COMPLETE = true;
        syncBrbDomeVisuals({ running: false, remainingCount: 0 });
        setProgress(false);
      } else if (
        prevIds.size > 0 ||
        bezel?.classList.contains("is-running") ||
        bezel?.classList.contains("is-sweep-running")
      ) {
        syncBrbDomeVisuals({ running: false, remainingCount: 0 });
        setProgress(false);
      }
    }
  } finally {
    BRB_QUEUE_SYNC_INFLIGHT = false;
  }
}

function pauseBrbWs() {
  BRB_WS_PAUSED = true;
  stopBrbQueuePoll();
  if (BRB_WS_TIMER !== null) {
    clearTimeout(BRB_WS_TIMER);
    BRB_WS_TIMER = null;
  }
  const ws = BRB_WS;
  BRB_WS = null;
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
    try { ws.close(1000, "page_hidden"); } catch (_) {}
  }
  const dot = document.getElementById("brbWsDot");
  if (dot) dot.className = "ssg-status-dot";
}

function resumeBrbWs() {
  if (document.hidden) return;
  BRB_WS_PAUSED = false;
  const wsOpen = BRB_WS && (BRB_WS.readyState === WebSocket.OPEN || BRB_WS.readyState === WebSocket.CONNECTING);
  if (!wsOpen) {
    connectBrbWs();
  }
  syncBrbQueueStatus();
  refreshBrbGallery();
}

function connectBrbWs() {
  if (BRB_WS_PAUSED || document.hidden) return;
  if (BRB_WS_TIMER !== null) {
    clearTimeout(BRB_WS_TIMER);
    BRB_WS_TIMER = null;
  }
  const prev = BRB_WS;
  BRB_WS = null;
  if (prev && (prev.readyState === WebSocket.OPEN || prev.readyState === WebSocket.CONNECTING)) {
    try { prev.close(1000, "reconnect"); } catch (_) {}
  }
  const dot = document.getElementById("brbWsDot");
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws?clientId=${encodeURIComponent(CLIENT_ID)}`);
  BRB_WS = ws;

  ws.addEventListener("open", () => {
    if (ws !== BRB_WS) return;
    if (dot) dot.className = "ssg-status-dot online";
    stopBrbQueuePoll();
    syncBrbQueueStatus();
  });
  ws.addEventListener("close", () => {
    if (ws !== BRB_WS) return;
    BRB_WS = null;
    if (dot) dot.className = "ssg-status-dot error";
    if (!BRB_WS_PAUSED && !document.hidden) {
      if (ACTIVE_PROMPTS.size > 0) startBrbQueuePoll();
      BRB_WS_TIMER = setTimeout(connectBrbWs, 3000);
    }
  });
  ws.addEventListener("message", (evt) => {
    if (ws !== BRB_WS) return;
    if (typeof evt.data !== "string") return;
    let msg;
    try { msg = JSON.parse(evt.data); } catch (_) { return; }
    const { type, data } = msg || {};
    const pid = data?.prompt_id;

    if (type === "status") {
      const bezel = document.getElementById("brbBezel");
      if (
        ACTIVE_PROMPTS.size > 0 ||
        SWEEP_MODE ||
        bezel?.classList.contains("is-running") ||
        bezel?.classList.contains("is-sweep-running")
      ) {
        syncBrbQueueStatus();
      }
      return;
    }

    if (type === "executed") {
      if (pid && !ACTIVE_PROMPTS.has(pid)) return;
      if (Array.isArray(data?.output?.is_first_init) && data.output.is_first_init[0] === true) {
        BRB_STATE.initialized = true;
        openReaperModal(REAPER_QUOTE_FINALE);
      }
      refreshBrbGallery();
    } else if (type === "executing") {
      if (pid && !ACTIVE_PROMPTS.has(pid)) return;
      if (data.node === null) {
        if (pid) ACTIVE_PROMPTS.delete(pid);
        playChime();
        refreshBrbGallery().then(() => {
          if (GALLERY_IMAGES.length > 0) flashSurpriseReadyBanner();
        });
        if (ACTIVE_PROMPTS.size === 0) {
          const wasSweep = SWEEP_MODE;
          const wasSurgical = SURGICAL_MODE;
          stopBrbQueuePoll();
          if (wasSweep) {
            SWEEP_MODE = false;
            SWEEP_COMPLETE = true;
          }
          syncBrbDomeVisuals({ running: false, remainingCount: 0 });
          setProgress(false);
          showToast(wasSurgical ? "Surgical Sweep complete!" : (wasSweep ? "Matrix Sweep complete!" : "Surprise ready!"));
        } else {
          syncBrbDomeVisuals({ running: true, remainingCount: ACTIVE_PROMPTS.size });
          if (SWEEP_MODE) {
            const sp = getSweepProgressState(ACTIVE_PROMPTS.size);
            setProgress(true, sp.label, sp.pct);
          } else {
            setProgress(true, `${ACTIVE_PROMPTS.size} remaining in batch…`, 8);
          }
        }
      } else {
        syncBrbDomeVisuals({ running: true, remainingCount: ACTIVE_PROMPTS.size });
        if (SWEEP_MODE) {
          const sp = getSweepProgressState(ACTIVE_PROMPTS.size);
          setProgress(true, sp.label, sp.pct);
        } else {
          const remTxt = ACTIVE_PROMPTS.size > 1 ? ` (${ACTIVE_PROMPTS.size} left)` : "";
          setProgress(true, `Running The Big Red Button${remTxt}…`, 15);
        }
      }
    } else if (type === "progress") {
      if (pid && ACTIVE_PROMPTS.size > 0 && !ACTIVE_PROMPTS.has(pid)) return;
      const val = Number(data?.value || 0);
      const max = Math.max(1, Number(data?.max || 1));
      if (SWEEP_MODE) {
        const sp = getSweepProgressState(ACTIVE_PROMPTS.size, val, max);
        setProgress(true, sp.label, sp.pct);
      } else {
        const remTxt = ACTIVE_PROMPTS.size > 1 ? ` · ${ACTIVE_PROMPTS.size} left` : "";
        setProgress(true, `Sampling · Step ${val}/${max}${remTxt}`, (val / max) * 100);
      }
    } else if (type === "execution_error") {
      if (pid) ACTIVE_PROMPTS.delete(pid);
      if (SWEEP_MODE || ACTIVE_PROMPTS.size === 0) {
        if (SWEEP_MODE) {
          ACTIVE_PROMPTS.clear();
          SWEEP_MODE = false;
          SWEEP_COMPLETE = true;
        }
        stopBrbQueuePoll();
        syncBrbDomeVisuals({ running: false, remainingCount: 0 });
        setProgress(false);
      } else {
        syncBrbDomeVisuals({ running: true, remainingCount: ACTIVE_PROMPTS.size });
      }
      showToast(`Error: ${data?.exception_message || "Check ComfyUI console"}`, true);
    } else if (type === "execution_interrupted") {
      const wasSweep = SWEEP_MODE || SWEEP_ARMED;
      ACTIVE_PROMPTS.clear();
      stopBrbQueuePoll();
      if (wasSweep) {
        resetMatrixSweepState({ cancelServer: true, refreshGallery: true });
      } else {
        syncBrbDomeVisuals({ running: false, remainingCount: 0 });
        setProgress(false);
      }
      showToast(wasSweep ? "Matrix Sweep cancelled" : "Cancelled");
    }
  });
}
function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function updateLatestPreview() {
  const card = document.getElementById("brbLatestCard");
  const img = document.getElementById("brbLatestImg");
  if (!card || !img) return;
  if (GALLERY_IMAGES.length > 0) {
    const latest = GALLERY_IMAGES[0];
    card.hidden = false;
    if (img.getAttribute("src") !== latest.image_url) {
      img.src = latest.image_url;
    }
    img.alt = latest.filename || "Latest surprise render";
  } else {
    card.hidden = true;
  }
}

function hideSurpriseReadyBanner() {
  const banner = document.getElementById("brbReadyBanner");
  if (!banner) return;
  if (READY_BANNER_ON_END) {
    banner.removeEventListener("animationend", READY_BANNER_ON_END);
    READY_BANNER_ON_END = null;
  }
  banner.classList.remove("is-flashing");
  banner.hidden = true;
}

function flashSurpriseReadyBanner() {
  const banner = document.getElementById("brbReadyBanner");
  const panel = document.getElementById("brbPanelButton");
  if (!banner || (panel && panel.hidden)) return;
  hideSurpriseReadyBanner();
  banner.hidden = false;
  void banner.offsetWidth;
  READY_BANNER_ON_END = () => hideSurpriseReadyBanner();
  banner.addEventListener("animationend", READY_BANNER_ON_END);
  banner.classList.add("is-flashing");
}

async function refreshBrbGallery() {
  try {
    let { scope, session } = getActiveSessionState();
    if (!session) {
      session = await ensureMobileSession(scope);
    }
    const params = new URLSearchParams({ scope, subfolder: session });
    const res = await fetch(`/ssg/mobile/gallery?${params.toString()}`, { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    GALLERY_IMAGES = data.images || [];
    updateLatestPreview();
    renderBrbGallery();
  } catch (_) {}
}

function renderBrbGallery() {
  const el = document.getElementById("brbPanelGallery");
  if (!el) return;
  const { scope, session, prefix } = getActiveSessionState();
  const folderDisplay = session ? `${prefix}/${session}` : prefix;
  let emptyMsg = "No surprises yet. Press The Big Red Button!";
  if (scope === "matrix_sweep") {
    if (SWEEP_MODE) {
      emptyMsg = "Matrix Sweep running — waiting for the first render…";
    } else if (SWEEP_ARMED) {
      emptyMsg = "Matrix Sweep ready — tap the blue button to launch!";
    } else {
      emptyMsg = "No renders found in this Matrix Sweep session folder.";
    }
  }
  el.innerHTML = `
    <div class="ssg-gallery-bar">
      <span class="ssg-pill ssg-pill-cyan">${esc(folderDisplay)} (${GALLERY_IMAGES.length})</span>
      <button type="button" class="ssg-folder-chip" id="brbGalRefresh">↻ Refresh</button>
    </div>
    ${GALLERY_IMAGES.length ? `
      <div class="ssg-gallery-grid">
        ${GALLERY_IMAGES.map((img, idx) => `
          <div class="ssg-thumb-card" data-brb-lb="${idx}">
            <img loading="lazy" src="${esc(img.image_url)}" alt="${esc(img.filename)}">
          </div>
        `).join("")}
      </div>
    ` : `<div class="ssg-empty">${esc(emptyMsg)}</div>`}
  `;
  el.querySelector("#brbGalRefresh")?.addEventListener("click", refreshBrbGallery);
  el.querySelectorAll("[data-brb-lb]").forEach(card => {
    card.addEventListener("click", () => openBrbLightbox(Number(card.dataset.brbLb)));
  });
}

function attachLightboxZoomPan(stageEl, imgEl) {
  if (!stageEl || !imgEl) return { reset() {} };
  imgEl.draggable = false;
  const MIN_S = 1, MAX_S = 5, DTAP_S = 2.5;
  let s = 1, tx = 0, ty = 0;
  let pinching = false, panning = false, moved = false, dragging = false;
  let pDist = 1, pS = 1, pTx = 0, pTy = 0, pMx = 0, pMy = 0;
  let sX = 0, sY = 0, sTx = 0, sTy = 0, lastTap = 0, ltX = 0, ltY = 0;

  const clamp = () => {
    if (s <= 1.01) { s = 1; tx = 0; ty = 0; return; }
    const bw = imgEl.offsetWidth || 1, bh = imgEl.offsetHeight || 1;
    const sw = stageEl.clientWidth || bw, sh = stageEl.clientHeight || bh;
    const mx = Math.max(0, (bw * s - sw) / 2), my = Math.max(0, (bh * s - sh) / 2);
    tx = Math.max(-mx, Math.min(mx, tx));
    ty = Math.max(-my, Math.min(my, ty));
  };
  const apply = (anim = false) => {
    imgEl.style.transition = anim ? "transform 0.18s ease-out" : "none";
    imgEl.style.transform = `translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) scale(${s.toFixed(4)})`;
    imgEl.style.cursor = s > 1.01 ? (dragging ? "grabbing" : "grab") : "";
  };
  const reset = (anim = false) => {
    s = 1; tx = 0; ty = 0; pinching = false; panning = false; dragging = false;
    apply(anim);
  };
  const toggleZoom = (cx, cy) => {
    if (s > 1.05) { reset(true); return; }
    const r = stageEl.getBoundingClientRect();
    const px = cx - (r.left + r.width / 2), py = cy - (r.top + r.height / 2);
    s = DTAP_S; tx = -px * (s - 1); ty = -py * (s - 1);
    clamp(); apply(true);
  };

  stageEl.addEventListener("touchstart", (e) => {
    if (e.target.closest(".ssg-lb-nav")) return;
    if (e.touches.length === 2) {
      e.preventDefault();
      const [a, b] = e.touches, r = stageEl.getBoundingClientRect();
      pinching = true; panning = false; moved = true;
      pDist = Math.hypot(b.clientX - a.clientX, b.clientY - a.clientY) || 1;
      pS = s; pTx = tx; pTy = ty;
      pMx = (a.clientX + b.clientX) / 2 - (r.left + r.width / 2);
      pMy = (a.clientY + b.clientY) / 2 - (r.top + r.height / 2);
    } else if (e.touches.length === 1) {
      pinching = false; moved = false;
      sX = e.touches[0].clientX; sY = e.touches[0].clientY; sTx = tx; sTy = ty;
      panning = s > 1.01;
    }
  }, { passive: false });

  stageEl.addEventListener("touchmove", (e) => {
    if (e.target.closest(".ssg-lb-nav")) return;
    if (pinching && e.touches.length === 2) {
      e.preventDefault();
      const [a, b] = e.touches, r = stageEl.getBoundingClientRect();
      const d = Math.hypot(b.clientX - a.clientX, b.clientY - a.clientY) || 1;
      const mx = (a.clientX + b.clientX) / 2 - (r.left + r.width / 2);
      const my = (a.clientY + b.clientY) / 2 - (r.top + r.height / 2);
      const ns = Math.max(MIN_S, Math.min(MAX_S, pS * (d / pDist)));
      tx = mx - ((pMx - pTx) / pS) * ns;
      ty = my - ((pMy - pTy) / pS) * ns;
      s = ns; clamp(); apply(false);
    } else if (e.touches.length === 1) {
      const dx = e.touches[0].clientX - sX, dy = e.touches[0].clientY - sY;
      if (Math.hypot(dx, dy) > 6) moved = true;
      if (panning && s > 1.01) {
        e.preventDefault();
        tx = sTx + dx; ty = sTy + dy; clamp(); apply(false);
      }
    }
  }, { passive: false });

  const onTouchEnd = (e) => {
    if (e.target.closest(".ssg-lb-nav")) return;
    if (e.touches.length === 1 && pinching) {
      pinching = false;
      sX = e.touches[0].clientX; sY = e.touches[0].clientY; sTx = tx; sTy = ty;
      panning = s > 1.01;
      return;
    }
    if (e.touches.length === 0) {
      if (!pinching && !moved && e.changedTouches.length === 1) {
        const t = e.changedTouches[0], now = Date.now();
        if (now - lastTap < 300 && Math.hypot(t.clientX - ltX, t.clientY - ltY) < 36) {
          e.preventDefault(); lastTap = 0; toggleZoom(t.clientX, t.clientY);
        } else { lastTap = now; ltX = t.clientX; ltY = t.clientY; }
      }
      pinching = false; panning = false;
      if (s <= 1.01) reset(false);
    }
  };
  stageEl.addEventListener("touchend", onTouchEnd, { passive: false });
  stageEl.addEventListener("touchcancel", onTouchEnd, { passive: false });

  stageEl.addEventListener("wheel", (e) => {
    if (e.target.closest(".ssg-lb-nav")) return;
    e.preventDefault();
    const ns = Math.max(MIN_S, Math.min(MAX_S, s * (e.deltaY < 0 ? 1.15 : 1 / 1.15)));
    const r = stageEl.getBoundingClientRect();
    const px = e.clientX - (r.left + r.width / 2), py = e.clientY - (r.top + r.height / 2);
    if (ns <= 1.01) { s = 1; tx = 0; ty = 0; }
    else { tx = px - ((px - tx) / s) * ns; ty = py - ((py - ty) / s) * ns; s = ns; clamp(); }
    apply(false);
  }, { passive: false });

  stageEl.addEventListener("dblclick", (e) => {
    if (e.target.closest(".ssg-lb-nav")) return;
    toggleZoom(e.clientX, e.clientY);
  });
  stageEl.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || s <= 1.01 || e.target.closest(".ssg-lb-nav")) return;
    e.preventDefault(); dragging = true;
    sX = e.clientX; sY = e.clientY; sTx = tx; sTy = ty; apply(false);
  });
  window.addEventListener("mousemove", (e) => {
    if (!dragging) return;
    tx = sTx + (e.clientX - sX); ty = sTy + (e.clientY - sY); clamp(); apply(false);
  });
  window.addEventListener("mouseup", () => {
    if (!dragging) return; dragging = false; apply(false);
  });
  return { reset };
}

function initBrbHistory() {
  if (BRB_HISTORY_READY || !window.history?.replaceState) return;
  BRB_HISTORY_READY = true;
  try {
    history.replaceState({ ssgView: "base" }, "");
    history.pushState({ ssgView: "main" }, "");
  } catch (_) {}
  window.addEventListener("popstate", handleBrbPopstate);
}

function pushBrbHistoryState(view) {
  if (!window.history?.pushState) return;
  if (history.state?.ssgView === view) return;
  try {
    history.pushState({ ssgView: view }, "");
  } catch (_) {}
}

function stepBackBrbHistory(expectedView) {
  if (!window.history?.back) return;
  if (history.state?.ssgView === expectedView) {
    BRB_POPSTATE_SKIP += 1;
    history.back();
  }
}

function handleBrbPopstate(evt) {
  if (BRB_POPSTATE_SKIP > 0) {
    BRB_POPSTATE_SKIP -= 1;
    return;
  }
  const view = evt.state?.ssgView || "base";
  const reportModal = document.getElementById("brbReportModal");
  const lbModal = document.getElementById("brbLightbox");

  if (view === "lightbox") {
    if (reportModal && !reportModal.hidden) closeBrbReport({ fromHistory: true });
    return;
  }
  if (view === "surgical") {
    if (reportModal && !reportModal.hidden) closeBrbReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeBrbLightbox({ fromHistory: true });
    if (ACTIVE_VIEW !== "surgical") switchTab("surgical", { fromHistory: true });
    return;
  }
  if (view === "gallery") {
    if (reportModal && !reportModal.hidden) closeBrbReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeBrbLightbox({ fromHistory: true });
    if (ACTIVE_VIEW !== "gallery") switchTab("gallery", { fromHistory: true });
    return;
  }
  if (view === "main") {
    if (isMobileSweepPrefExplorerOpen()) closeMobileSweepPrefExplorer({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeBrbReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeBrbLightbox({ fromHistory: true });
    if (ACTIVE_VIEW !== "button") switchTab("button", { fromHistory: true });
    document.getElementById("brbReaperOverlay")?.remove();
    document.getElementById("brbSweepChoiceOverlay")?.remove();
    return;
  }
  if (isMobileSweepPrefExplorerOpen()) closeMobileSweepPrefExplorer({ fromHistory: true });
  if (reportModal && !reportModal.hidden) closeBrbReport({ fromHistory: true });
  if (lbModal && !lbModal.hidden) closeBrbLightbox({ fromHistory: true });
  if (ACTIVE_VIEW !== "button") switchTab("button", { fromHistory: true });
  document.getElementById("brbReaperOverlay")?.remove();
  document.getElementById("brbSweepChoiceOverlay")?.remove();
  try {
    history.pushState({ ssgView: "main" }, "");
  } catch (_) {}
}

function openBrbLightbox(idx) {
  if (!GALLERY_IMAGES.length) return;
  LB_IDX = ((idx % GALLERY_IMAGES.length) + GALLERY_IMAGES.length) % GALLERY_IMAGES.length;
  const item = GALLERY_IMAGES[LB_IDX];
  const lbEl = document.getElementById("brbLightbox");
  const wasHidden = lbEl.hidden;
  BRB_LB_ZOOM?.reset(false);
  document.getElementById("brbLbName").textContent = item.filename;
  const subEl = lbEl.querySelector(".ssg-lightbox-sub");
  if (subEl) {
    const { session, prefix } = getActiveSessionState();
    subEl.textContent = session ? `${prefix}/${session}` : prefix;
  }
  document.getElementById("brbLbImg").src = item.image_url;
  document.getElementById("brbLbReportBtn").hidden = !item.has_report;
  lbEl.hidden = false;
  if (wasHidden) pushBrbHistoryState("lightbox");
}

function closeBrbLightbox({ fromHistory = false } = {}) {
  const lbEl = document.getElementById("brbLightbox");
  const repEl = document.getElementById("brbReportModal");
  if (repEl && !repEl.hidden) repEl.hidden = true;
  BRB_LB_ZOOM?.reset(false);
  if (lbEl) lbEl.hidden = true;
  if (!fromHistory) stepBackBrbHistory("lightbox");
}

async function openBrbReport() {
  const item = GALLERY_IMAGES[LB_IDX];
  if (!item || !item.has_report) return;
  try {
    const res = await fetch(item.report_url, { cache: "no-store" });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
    const repEl = document.getElementById("brbReportModal");
    const wasHidden = repEl.hidden;
    document.getElementById("brbReportTitle").textContent = json.filename || "Executive Report";
    document.getElementById("brbReportBody").textContent = json.report || "";
    repEl.hidden = false;
    if (wasHidden) pushBrbHistoryState("report");
  } catch (err) {
    showToast(`Report error: ${err.message}`, true);
  }
}

function closeBrbReport({ fromHistory = false } = {}) {
  const repEl = document.getElementById("brbReportModal");
  if (repEl) repEl.hidden = true;
  if (!fromHistory) stepBackBrbHistory("report");
}

function switchTab(tab, { fromHistory = false } = {}) {
  const prevView = ACTIVE_VIEW;
  ACTIVE_VIEW = tab === "gallery" ? "gallery" : (tab === "surgical" ? "surgical" : "button");
  const inGallery = ACTIVE_VIEW === "gallery";
  const inSurgical = ACTIVE_VIEW === "surgical";
  const toggleBtn = document.getElementById("brbGalleryToggleBtn");
  if (toggleBtn) {
    toggleBtn.classList.toggle("active", inGallery);
    toggleBtn.setAttribute("aria-pressed", inGallery ? "true" : "false");
  }
  const btnPanel = document.getElementById("brbPanelButton");
  const galPanel = document.getElementById("brbPanelGallery");
  const surgPanel = document.getElementById("brbPanelSurgical");
  const actionBar = document.getElementById("brbActionBar");
  if (btnPanel) btnPanel.hidden = inGallery || inSurgical;
  if (galPanel) galPanel.hidden = !inGallery;
  if (surgPanel) surgPanel.hidden = !inSurgical;
  if (actionBar) actionBar.hidden = inSurgical;

  if (!fromHistory) {
    if (inGallery && prevView !== "gallery") {
      pushBrbHistoryState("gallery");
    } else if (inSurgical && prevView !== "surgical") {
      pushBrbHistoryState("surgical");
    } else if (ACTIVE_VIEW === "button" && (prevView === "gallery" || prevView === "surgical")) {
      stepBackBrbHistory(prevView);
    }
  }
  if (inGallery) {
    hideSurpriseReadyBanner();
    refreshBrbGallery();
  } else if (inSurgical) {
    hideSurpriseReadyBanner();
    SURGICAL_CTRL?.open();
  }
}

function initBrbApp() {
  initBrbHistory();

  try {
    const savedSweep = String(sessionStorage.getItem(SWEEP_SESSION_STORAGE_KEY) || "").trim();
    if (savedSweep) ACTIVE_SWEEP_SESSION = savedSweep;
  } catch (_) {}

  SURGICAL_CTRL = createMobileSurgicalController({
    container: document.getElementById("brbPanelSurgical"),
    getSessionSubpath: () => {
      if (ACTIVE_SWEEP_SESSION) return ACTIVE_SWEEP_SESSION;
      try {
        return String(sessionStorage.getItem(SWEEP_SESSION_STORAGE_KEY) || "").trim();
      } catch (_) {
        return "";
      }
    },
    onBack: () => switchTab("button"),
    checkVramLock: checkBrbVramLock,
    showToast,
    onLaunchSurgicalSweep: async (armData) => {
      const totalRuns = Math.max(0, Number(armData?.total_runs || 0));
      if (totalRuns <= 0) return;
      const sess = String(armData?.session_subpath || ACTIVE_SWEEP_SESSION || "").trim();
      if (sess) {
        ACTIVE_SWEEP_SESSION = sess;
        try { sessionStorage.setItem(SWEEP_SESSION_STORAGE_KEY, sess); } catch (_) {}
      }
      SWEEP_TOTAL_RUNS = totalRuns;
      switchTab("button");
      await queueBrbBatch(totalRuns, { isSweep: true, isSurgical: true, sessionSubpath: sess });
    },
  });

  const chimeAreaEl = document.getElementById("brbChimeArea");
  const batchValEl = document.getElementById("brbBatchVal");

  SURGICAL_UNLOCK_TRACKER = createMobileSurgicalUnlockTracker({
    chimeTarget: 7,
    batchTarget: 3,
    resetMs: 2500,
    onStage2Armed: () => {
      chimeAreaEl?.classList.add("is-surgical-stage2");
      batchValEl?.classList.add("is-surgical-stage2");
    },
    onReset: () => {
      chimeAreaEl?.classList.remove("is-surgical-stage2");
      batchValEl?.classList.remove("is-surgical-stage2");
    },
    onUnlock: async () => {
      chimeAreaEl?.classList.remove("is-surgical-stage2");
      batchValEl?.classList.remove("is-surgical-stage2");
      batchValEl?.classList.add("is-surgical-unlocked");
      if (!BUSY_FLASHING && !SWEEP_MODE && ACTIVE_PROMPTS.size === 0) {
        BUSY_FLASHING = true;
        try { await flashCyanBezel(2); } finally { BUSY_FLASHING = false; }
      }
      batchValEl?.classList.remove("is-surgical-unlocked");
      showToast("Surgical Sweep unlocked");
      switchTab("surgical");
    },
  });

  document.addEventListener("pointerdown", (e) => {
    if (ACTIVE_VIEW === "surgical") return;
    if (chimeAreaEl?.contains(e.target) || batchValEl?.contains(e.target)) return;
    SURGICAL_UNLOCK_TRACKER?.tapOther();
  }, true);

  document.getElementById("brbBrandTrigger")?.addEventListener("click", handleBrandHeaderTap);

  document.getElementById("brbGalleryToggleBtn")?.addEventListener("click", () => {
    switchTab(ACTIVE_VIEW === "gallery" ? "button" : "gallery");
  });

  const dome = document.getElementById("brbDome");
  dome?.addEventListener("click", handleButtonPress);
  document.getElementById("brbSweepPrefBtn")?.addEventListener("click", openBrbSweepPrefPicker);
  document.getElementById("brbLatestCard")?.addEventListener("click", () => {
    if (GALLERY_IMAGES.length > 0) openBrbLightbox(0);
  });
  document.getElementById("brbCancelBtn")?.addEventListener("click", cancelBrbQueue);

  document.getElementById("brbBatchDec")?.addEventListener("click", () => {
    SURGICAL_UNLOCK_TRACKER?.tapOther();
    if (SWEEP_ARMED || SWEEP_MODE) return;
    BATCH_COUNT = Math.max(1, BATCH_COUNT - 1);
    document.getElementById("brbBatchCount").textContent = String(BATCH_COUNT);
  });
  document.getElementById("brbBatchInc")?.addEventListener("click", () => {
    SURGICAL_UNLOCK_TRACKER?.tapOther();
    if (SWEEP_ARMED || SWEEP_MODE) return;
    BATCH_COUNT = Math.min(20, BATCH_COUNT + 1);
    document.getElementById("brbBatchCount").textContent = String(BATCH_COUNT);
  });
  batchValEl?.addEventListener("click", () => {
    if (ACTIVE_VIEW === "surgical") return;
    SURGICAL_UNLOCK_TRACKER?.tapBatch();
  });

  const chimeEl = document.getElementById("brbChimeToggle");
  if (chimeEl) {
    chimeEl.checked = CHIME_ENABLED;
    chimeEl.addEventListener("change", () => {
      CHIME_ENABLED = chimeEl.checked;
      localStorage.setItem(CHIME_KEY, CHIME_ENABLED ? "1" : "0");
      if (CHIME_ENABLED) playChime();
      if (ACTIVE_VIEW !== "surgical") SURGICAL_UNLOCK_TRACKER?.tapChime();
    });
  }

  document.getElementById("brbLbCloseBtn")?.addEventListener("click", () => closeBrbLightbox());
  document.getElementById("brbLbPrev")?.addEventListener("click", () => openBrbLightbox(LB_IDX - 1));
  document.getElementById("brbLbNext")?.addEventListener("click", () => openBrbLightbox(LB_IDX + 1));
  document.getElementById("brbLbReportBtn")?.addEventListener("click", openBrbReport);
  BRB_LB_ZOOM = attachLightboxZoomPan(
    document.querySelector("#brbLightbox .ssg-lightbox-stage"),
    document.getElementById("brbLbImg")
  );
  document.getElementById("brbReportClose")?.addEventListener("click", () => closeBrbReport());
  document.getElementById("brbReportModal")?.addEventListener("click", e => {
    if (e.target.id === "brbReportModal") closeBrbReport();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseBrbWs();
    else { resumeBrbWs(); checkBrbVramLock(true); }
  });
  window.addEventListener("focus", () => {
    if (!document.hidden) checkBrbVramLock(true);
  });
  window.addEventListener("pagehide", pauseBrbWs);
  window.addEventListener("pageshow", () => {
    if (!document.hidden) { resumeBrbWs(); checkBrbVramLock(true); }
  });

  fetchBrbState();
  fetchBrbSweepPrefSummary();
  checkBrbVramLock();
  syncBrbBatchLock();
  syncBrbSweepPrefBtn();
  syncBrbQueueStatus();
  if (!document.hidden) connectBrbWs();
  else pauseBrbWs();
  ensureMobileSession("brb")
    .then(() => refreshBrbGallery())
    .catch(() => refreshBrbGallery());
}

initBrbApp();
