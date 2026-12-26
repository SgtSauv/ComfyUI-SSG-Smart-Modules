// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/mobile.js
// Status: Zero-Canvas SSG Mobile Companion (/ssg/mobile) 7-Module Client Controller, WebSocket Progress Sync, Model-Aware Forms & Output Gallery
// ==========================================================================

import { mountMobileDocsViewer } from "/ssg/mobile/assets/docs_viewer.js";

const LANE_ID = 98;
const TARGET_SOCKET = "Lane 98";
const CHIME_STORAGE_KEY = "ssg_mobile_chime_enabled";

const NODE_LABELS = {
  "1": "Model Omnibus",
  "2": "LoRA Toolbox",
  "3": "Lip Service",
  "4": "Hold My Beer",
  "5": "Catfishin'",
  "6": "Spit Shine",
  "7": "Money Shot",
};

const CATFISH_PASS_DEFAULTS = {
  eyes: { enabled: true, eye_mode: "both", eye_target: "both", model: "Anzhc Eyes -seg-hd.pt", denoise: 0.30, crop_factor: 2.0, feather: 8, min_drop_size: 12 },
  hands: { enabled: false, model: "hand_yolov8s.pt", denoise: 0.35, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
  feet: { enabled: false, model: "foot_yolov8x_v2.pt", denoise: 0.32, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
  hair: { enabled: false, model: "Anzhc HeadHair seg y8m.pt", denoise: 0.28, crop_factor: 1.8, feather: 16, min_drop_size: 32 },
  clothing: { enabled: false, model: "deepfashion2_yolov8s-seg.pt", denoise: 0.28, crop_factor: 1.5, feather: 16, min_drop_size: 32 },
  anatomy: { enabled: false, model: "Anzhc Breasts Seg v1 1024m.pt", denoise: 0.30, crop_factor: 2.0, feather: 16, min_drop_size: 24 },
};

const CLIENT_ID = `ssg_mobile_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;

let BOOT = null;
let ACTIVE_TAB = "omnibus";
let LAST_MAIN_TAB = "omnibus";
let BATCH_COUNT = 1;
let ACTIVE_PROMPTS = new Set();
let MOBILE_WS = null;
let MOBILE_WS_TIMER = null;
let MOBILE_WS_PAUSED = false;
let MOBILE_QUEUE_POLL_TIMER = null;
let MOBILE_QUEUE_SYNC_INFLIGHT = false;
let MOBILE_HISTORY_READY = false;
let MOBILE_POPSTATE_SKIP = 0;
let MOBILE_PENDING_REPLACE_TAB = null;
let mobileStudioHydrated = false;
let mobileBootstrapInFlight = false;
const STARTUP_FETCH_TIMEOUT_MS = 25000;
let GALLERY_DATA = { folders: [], images: [] };
let GALLERY_FOLDER = "ALL";
let LIGHTBOX_LIST = [];
let LIGHTBOX_IDX = 0;
let ACTIVE_TREE_MODAL = null;
let OVERSEER_VRAM_LOCK = { locked: false, model: "", vram_mb: 0 };

function applyOverseerVramLock(lockInfo) {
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
  const genBtn = document.getElementById("generateBtn");
  if (genBtn) {
    genBtn.disabled = locked;
    genBtn.title = locked ? `ComfyUI locked while Overseer holds ${model} in VRAM` : "";
  }
}

async function checkOverseerVramLock(forceRefresh = false) {
  try {
    const url = forceRefresh ? "/ssg/mobile/vram_lock?refresh=1" : "/ssg/mobile/vram_lock";
    const res = await fetch(url, { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      applyOverseerVramLock(data);
      return data;
    }
  } catch (_) {}
  return OVERSEER_VRAM_LOCK;
}

function randomSeed() {
  const arr = new Uint32Array(2);
  if (window.crypto?.getRandomValues) {
    window.crypto.getRandomValues(arr);
    return (arr[0] * 0x100000 + (arr[1] >>> 12)) % 9007199254740991;
  }
  return Math.floor(Math.random() * 4294967295) + 1;
}

const STATE = {
  omnibus: {
    model_name: "None", clip_name1: "None", clip_name2: "None", clip_name3: "None", vae_name: "None",
    family_key: "", target_lora_key: "", display_name: "No Model", encoder_topology: "single",
    conditioning_mode: "", prompt_dialect: "", is_monolithic: false,
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  lora: {
    global_loras: [], regional_loras: [], detailer_loras: [],
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  lip_service: {
    positive_prompt: "", negative_prompt: "",
    base_medium: "None", framing_ratio: "None", shot_framing: "shot_auto", vantage: "None", lens_aperture: "lens_none",
    armed_medium_pool: null,
    auto_quality: true, seed: randomSeed(), seed_locked: false,
    generator_armed: false, generator_locked_by_regional: false,
    content_rating: "SFW Only", cast_pairing: "Auto/Any", harmony_mode: true,
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  hold_my_beer: {
    steps: 25, cfg: 6.0, sampler_name: "euler", scheduler: "simple", denoise: 1.0,
    flowmatch_shift: null, flowmatch_shift_enabled: false,
    embedded_guidance: null, embedded_guidance_enabled: false,
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  catfishin: {
    yolo_model: "face_yolov8m.pt", eye_model: "Anzhc Eyes -seg-hd.pt",
    steps: 12, cfg: 6.0, denoise: 0.30, sampler_name: "euler", scheduler: "simple",
    passes: { eyes: true, hands: false, feet: false, hair: false, clothing: false, anatomy: false },
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  spit_shine: {
    upscale_model_name: "None", target_scale: "2K", blend: 1.0, active_chip: "normal",
    loaded_bank_name: null, loaded_bank_payload: null,
  },
  money_shot: {
    format: "PNG", quality: 90, lossless_webp: false, png_compression: 4,
    embed_metadata: true, save_sidecar_txt: true,
    chime_enabled: localStorage.getItem(CHIME_STORAGE_KEY) !== "0",
    loaded_bank_name: null, loaded_bank_payload: null,
  },
};

function showToast(msg, isErr = false) {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `ssg-toast${isErr ? " err" : ""}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function playCompletionChime() {
  if (!STATE.money_shot.chime_enabled) return;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;
    const notes = [
      { freq: 659.25, start: 0.0, dur: 0.22 },
      { freq: 987.77, start: 0.14, dur: 0.34 },
    ];
    for (const n of notes) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(n.freq, now + n.start);
      gain.gain.setValueAtTime(0.001, now + n.start);
      gain.gain.exponentialRampToValueAtTime(0.18, now + n.start + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + n.start + n.dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + n.start);
      osc.stop(now + n.start + n.dur + 0.02);
    }
  } catch (_) {}
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function optsHtml(list, selected, includeNone = false) {
  const items = includeNone && !list.includes("None") ? ["None", ...list] : [...list];
  if (selected && !items.includes(selected)) items.unshift(selected);
  return items.map(v => `<option value="${esc(v)}"${v === selected ? " selected" : ""}>${esc(v)}</option>`).join("");
}
function getStackSlug(modKey) {
  return BOOT?.stack_slugs?.[modKey] || modKey;
}

function getStackFiles(modKey) {
  const slug = getStackSlug(modKey);
  return BOOT?.stacks?.[slug] || [];
}

function buildBankBarHtml(modKey) {
  const files = getStackFiles(modKey);
  const st = STATE[modKey];
  const fileOpts = files.length
    ? [`<option value="">Load Saved Bank…</option>`, ...files.map(f => `<option value="${esc(f)}"${f === st.loaded_bank_name ? " selected" : ""}>${esc(f.replace(/\.json$/i, ""))}</option>`)].join("")
    : `<option value="">No Saved Banks Found</option>`;
  const badge = st.loaded_bank_name
    ? `<div class="ssg-bank-badge"><span>Bank Active: ${esc(st.loaded_bank_name.replace(/\.json$/i, ""))}</span><button type="button" class="ssg-bank-clear" data-bank-clear="${modKey}" aria-label="Clear loaded bank">✕</button></div>`
    : "";
  return `
    <div class="ssg-bank-bar">
      <div class="ssg-bank-row">
        <select data-bank-select="${modKey}"${files.length ? "" : " disabled"}>${fileOpts}</select>
        <button type="button" class="ssg-btn-cyan" data-bank-load="${modKey}"${files.length ? "" : " disabled"}>Load</button>
      </div>
      ${badge}
    </div>
  `;
}

function applyLoadedBankToState(modKey, fileName, rawEnvelope) {
  const slotData = (rawEnvelope && typeof rawEnvelope === "object" && rawEnvelope.slot_data && typeof rawEnvelope.slot_data === "object")
    ? rawEnvelope.slot_data
    : (rawEnvelope || {});
  const st = STATE[modKey];
  st.loaded_bank_name = fileName;
  st.loaded_bank_payload = JSON.parse(JSON.stringify(slotData));

  if (modKey === "omnibus") {
    if (slotData.model_name) st.model_name = slotData.model_name;
    if (slotData.clip_name1 !== undefined) st.clip_name1 = slotData.clip_name1 || "None";
    if (slotData.clip_name2 !== undefined) st.clip_name2 = slotData.clip_name2 || "None";
    if (slotData.clip_name3 !== undefined) st.clip_name3 = slotData.clip_name3 || "None";
    if (slotData.vae_name !== undefined) st.vae_name = slotData.vae_name || "None";
    hydrateForModel(st.model_name, true);
    return;
  }
  if (modKey === "lora") {
    const mapRow = (r, isReg = false) => ({
      name: r.name || r.file || "None",
      model_weight: Number(r.model_weight ?? r.str ?? 1.0),
      clip_weight: Number(r.clip_weight ?? r.clip ?? 1.0),
      enabled: r.enabled !== false,
      classification: isReg ? "Subject/Character" : (r.classification || "Style/Aesthetic"),
    });
    const charSet = new Set((BOOT?.loras || []).filter(l => l.classification === "Subject/Character").map(l => l.name));
    st.global_loras = (slotData.global_loras || []).slice(0, 5).map(r => mapRow(r, false));
    st.regional_loras = (slotData.regional_loras || [])
      .filter(r => !r.name || r.name === "None" || charSet.has(r.name) || r.classification === "Subject/Character")
      .slice(0, 4).map(r => mapRow(r, true));
    st.detailer_loras = (slotData.detailer_loras || []).slice(0, 3).map(r => mapRow(r, false));
    syncGeneratorRegionalLock({ notify: true });
    return;
  }
  applyLoadedBankModuleTail(modKey, st, slotData);
}
function applyLoadedBankModuleTail(modKey, st, slotData) {
  if (modKey === "lip_service") {
    const cur = slotData.current && typeof slotData.current === "object" ? slotData.current : slotData;
    const chip = cur.chip_state || {};
    const gen = cur.generator_state || {};
    if (cur.positive_text !== undefined || cur.positive_prompt !== undefined) st.positive_prompt = cur.positive_text ?? cur.positive_prompt ?? "";
    if (cur.negative_text !== undefined || cur.negative_prompt !== undefined) st.negative_prompt = cur.negative_text ?? cur.negative_prompt ?? "";
    if (chip.idle_selected_medium) st.base_medium = chip.idle_selected_medium;
    if (Array.isArray(chip.armed_medium_pool)) {
      const validIds = new Set(getLipBaseMediumOptions().map(c => c.card_id));
      st.armed_medium_pool = chip.armed_medium_pool.filter(id => validIds.has(id));
    }
    const sels = Array.isArray(chip.selections) ? chip.selections : [];
    const framingIds = new Set((BOOT?.lip_service?.framing_ratios || []).map(c => c.card_id));
    const shotOpts = getLipShotFramingOptions();
    const shotIds = new Set(shotOpts.map(c => c.card_id));
    const vantageIds = new Set((BOOT?.lip_service?.vantage_composition || []).map(c => c.card_id));
    const lensOpts = getLipLensApertureOptions();
    const lensIds = new Set(lensOpts.map(c => c.card_id));
    const foundFrame = sels.find(s => framingIds.has(s?.card_id));
    const foundShot = sels.find(s => shotIds.has(s?.card_id));
    const foundVantage = sels.find(s => vantageIds.has(s?.card_id));
    const foundLens = sels.find(s => lensIds.has(s?.card_id));
    if (foundFrame) st.framing_ratio = foundFrame.card_id;
    if (foundShot) st.shot_framing = foundShot.card_id;
    else if (cur.shot_framing) {
      const matchShot = shotOpts.find(c => c.card_id === cur.shot_framing || c.label === cur.shot_framing);
      if (matchShot) st.shot_framing = matchShot.card_id;
    }
    if (foundVantage) st.vantage = foundVantage.card_id;
    if (foundLens) st.lens_aperture = foundLens.card_id;
    else if (cur.lens_aperture) {
      const matchLens = lensOpts.find(c => c.card_id === cur.lens_aperture || c.label === cur.lens_aperture);
      if (matchLens) st.lens_aperture = matchLens.card_id;
    }
    if (cur.auto_quality !== undefined) st.auto_quality = Boolean(cur.auto_quality);
    st.generator_armed = Boolean(gen.is_armed || chip.generator_armed);
    syncGeneratorRegionalLock({ notify: false });
    const rawRating = chip.content_rating || cur.content_rating;
    if (rawRating) st.content_rating = rawRating === "ALL" ? "Both" : (rawRating === "NSFW Only" ? "NSFW" : rawRating);
    if (chip.cast_pairing || cur.cast_pairing) st.cast_pairing = chip.cast_pairing || cur.cast_pairing;
    if (gen.mode !== undefined) st.harmony_mode = String(gen.mode).toLowerCase() !== "chaos";
    else if (gen.harmony_mode !== undefined) st.harmony_mode = Boolean(gen.harmony_mode);
  } else if (modKey === "hold_my_beer") {
    if (slotData.steps !== undefined) st.steps = Number(slotData.steps);
    if (slotData.cfg !== undefined) st.cfg = Number(slotData.cfg);
    if (slotData.sampler_name) st.sampler_name = slotData.sampler_name;
    if (slotData.scheduler) st.scheduler = slotData.scheduler;
    if (slotData.denoise !== undefined) st.denoise = Number(slotData.denoise);
  } else if (modKey === "catfishin") {
    if (slotData.yolo_model) st.yolo_model = slotData.yolo_model;
    if (slotData.steps !== undefined) st.steps = Number(slotData.steps);
    if (slotData.cfg !== undefined) st.cfg = Number(slotData.cfg);
    if (slotData.denoise !== undefined) st.denoise = Number(slotData.denoise);
    if (slotData.sampler_name) st.sampler_name = slotData.sampler_name;
    if (slotData.scheduler) st.scheduler = slotData.scheduler;
    const ext = slotData.extremity_repair || {};
    for (const k of Object.keys(st.passes)) {
      if (ext[k] && typeof ext[k] === "object" && ext[k].enabled !== undefined) st.passes[k] = Boolean(ext[k].enabled);
    }
  } else if (modKey === "spit_shine") {
    if (slotData.upscale_model_name) st.upscale_model_name = slotData.upscale_model_name;
    if (slotData.target_scale && ["OFF", "2K", "4K"].includes(slotData.target_scale)) st.target_scale = slotData.target_scale;
    if (slotData.blend !== undefined) st.blend = Number(slotData.blend);
    if (slotData.active_chip) st.active_chip = slotData.active_chip;
  } else if (modKey === "money_shot") {
    if (slotData.format) st.format = String(slotData.format).toUpperCase() === "JPEG" ? "JPG" : String(slotData.format).toUpperCase();
    if (slotData.quality !== undefined) st.quality = Number(slotData.quality);
    if (slotData.lossless_webp !== undefined) st.lossless_webp = Boolean(slotData.lossless_webp);
    if (slotData.png_compression !== undefined) st.png_compression = Number(slotData.png_compression);
    if (slotData.embed_metadata !== undefined) st.embed_metadata = Boolean(slotData.embed_metadata);
    if (slotData.save_sidecar_txt !== undefined) st.save_sidecar_txt = Boolean(slotData.save_sidecar_txt);
  }
}

async function handleLoadBank(modKey, panelEl) {
  const sel = panelEl.querySelector(`[data-bank-select="${modKey}"]`);
  const fileName = sel?.value;
  if (!fileName) return;
  const slug = getStackSlug(modKey);
  try {
    const res = await fetch(`/ssg/stacks/load?type=${encodeURIComponent(slug)}&name=${encodeURIComponent(fileName)}`, { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = await res.json();
    applyLoadedBankToState(modKey, fileName, json.data);
    renderAllPanels();
    showToast(`Bank Loaded: ${fileName.replace(/\.json$/i, "")}`);
  } catch (err) {
    showToast(`Failed loading bank: ${err.message}`, true);
  }
}

function wireBankBar(modKey, panelEl) {
  const loadBtn = panelEl.querySelector(`[data-bank-load="${modKey}"]`);
  if (loadBtn) loadBtn.addEventListener("click", () => handleLoadBank(modKey, panelEl));
  const clearBtn = panelEl.querySelector(`[data-bank-clear="${modKey}"]`);
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      STATE[modKey].loaded_bank_name = null;
      STATE[modKey].loaded_bank_payload = null;
      renderPanel(modKey);
      showToast("Cleared saved bank overlay");
    });
  }
}
async function fetchWithTimeout(url, options = {}, timeoutMs = STARTUP_FETCH_TIMEOUT_MS) {
  const endpointPath = String(url || "").split("?")[0] || String(url || "");
  const controller = new AbortController();
  const timeoutSec = Math.max(1, Math.round(timeoutMs / 1000));
  const timerId = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (err?.name === "AbortError") {
      throw new Error(`${endpointPath}: Timeout after ${timeoutSec}s`);
    }
    throw new Error(`${endpointPath}: ${err?.message || "Network error"}`);
  } finally {
    clearTimeout(timerId);
  }
}

async function fetchJsonEndpoint(url, { timeoutMs = STARTUP_FETCH_TIMEOUT_MS, cache = "no-store" } = {}) {
  const endpointPath = String(url || "").split("?")[0] || String(url || "");
  const res = await fetchWithTimeout(url, { cache }, timeoutMs);
  if (!res.ok) {
    throw new Error(`${endpointPath}: HTTP ${res.status}`);
  }
  try {
    return await res.json();
  } catch (err) {
    throw new Error(`${endpointPath}: Invalid JSON (${err?.message || "parse error"})`);
  }
}

async function hydrateForModel(modelName, preserveOmnibusSelections = false) {
  if (!modelName || modelName === "None") return;
  const url = `/ssg/mobile/model_defaults?model=${encodeURIComponent(modelName)}`;
  try {
    const data = await fetchJsonEndpoint(url, { timeoutMs: STARTUP_FETCH_TIMEOUT_MS, cache: "no-store" });
    if (data.status !== "success") return;

    STATE.omnibus.family_key = data.family_key || "sdxl_base";
    STATE.omnibus.display_name = data.display_name || data.family_key || "SDXL";
    const spec = BOOT?.matrix_specs?.[STATE.omnibus.family_key];
    STATE.omnibus.target_lora_key = String(data.target_lora_key || spec?.target_lora_key || "").toLowerCase().trim();
    const specTopo = spec?.encoder_topology;
    STATE.omnibus.encoder_topology = String(data.omnibus?.encoder_topology || specTopo || "single").toLowerCase();
    STATE.omnibus.conditioning_mode = String(data.conditioning_mode || spec?.conditioning_mode || "").toLowerCase();
    STATE.omnibus.prompt_dialect = String(data.prompt_dialect || spec?.prompt_dialect || "").toLowerCase();
    STATE.omnibus.is_monolithic = Boolean(data.omnibus?.is_monolithic);
    if (!preserveOmnibusSelections && data.omnibus) {
      STATE.omnibus.clip_name1 = data.omnibus.clip_name1 || "None";
      STATE.omnibus.clip_name2 = data.omnibus.clip_name2 || "None";
      STATE.omnibus.clip_name3 = data.omnibus.clip_name3 || "None";
      STATE.omnibus.vae_name = data.omnibus.vae_name || "None";
    }
    if (data.hold_my_beer) {
      STATE.hold_my_beer.steps = Number(data.hold_my_beer.steps ?? 25);
      STATE.hold_my_beer.cfg = Number(data.hold_my_beer.cfg ?? 6.0);
      STATE.hold_my_beer.sampler_name = data.hold_my_beer.sampler_name || "euler";
      STATE.hold_my_beer.scheduler = data.hold_my_beer.scheduler || "simple";
      STATE.hold_my_beer.denoise = Number(data.hold_my_beer.denoise ?? 1.0);
      STATE.hold_my_beer.flowmatch_shift = data.hold_my_beer.flowmatch_shift ?? null;
      STATE.hold_my_beer.flowmatch_shift_enabled = Boolean(data.hold_my_beer.flowmatch_shift_enabled);
      STATE.hold_my_beer.embedded_guidance = data.hold_my_beer.embedded_guidance ?? null;
      STATE.hold_my_beer.embedded_guidance_enabled = Boolean(data.hold_my_beer.embedded_guidance_enabled);
    }
    if (data.catfishin) {
      STATE.catfishin.steps = Number(data.catfishin.steps ?? 12);
      STATE.catfishin.cfg = Number(data.catfishin.cfg ?? 6.0);
      STATE.catfishin.denoise = Number(data.catfishin.denoise ?? 0.30);
      STATE.catfishin.sampler_name = data.catfishin.sampler_name || "euler";
      STATE.catfishin.scheduler = data.catfishin.scheduler || "simple";
    }
    updateTopBarSummary();
    renderPanel("omnibus");
    renderPanel("lora");
    renderPanel("lip_service");
    renderPanel("hold_my_beer");
    renderPanel("catfishin");
  } catch (err) {
    console.warn(`[SSG Mobile] Model defaults hydration failed (${err?.message || err})`);
    showToast(`Model auto-populate failed: ${err?.message || err}`, true);
  }
}

function normalizeTreePath(rawPath) {
  return String(rawPath || "").replace(/\\/g, "/").trim();
}

function lookupMobileModelWarning(modelPath) {
  const warnings = BOOT?.model_warnings;
  if (!warnings || typeof warnings !== "object" || !modelPath || modelPath === "None") return null;
  const normalized = normalizeTreePath(modelPath);
  return warnings[normalized] || warnings[modelPath] || null;
}

function isClipVideoHighlighted(fKey, slotNum, name) {
  if (fKey.startsWith("wan")) return name.includes("umt5");
  if (fKey === "hunyuan_video_15") {
    return slotNum === 1 ? (name.includes("qwen") && (name.includes("2.5") || name.includes("2_5"))) : name.includes("byt5");
  }
  if (fKey === "hunyuan_video") {
    return slotNum === 1 ? (name.includes("clip_l") || name.includes("clip-l")) : (name.includes("llava") || name.includes("llama"));
  }
  if (fKey === "ltx_video_25") {
    return slotNum === 1
      ? (name.includes("gemma") && (name.includes("gemma4") || name.includes("gemma-4") || name.includes("gemma_4") || (name.includes("4") && name.includes("12b"))) &&
          !name.includes("4b") && !name.includes("-2b") && !name.includes("_2b") &&
          !name.includes("gemma-3") && !name.includes("gemma3") && !name.includes("gemma_3") &&
          !name.includes("gemma-2") && !name.includes("gemma2") && !name.includes("gemma_2"))
      : ((name.includes("proj") || (name.includes("ltx") && !name.includes("gemma"))) && !name.includes("2.3") && !name.includes("2_3"));
  }
  if (fKey === "ltx_video_23") {
    return slotNum === 1
      ? (name.includes("gemma") && (name.includes("gemma3") || name.includes("gemma-3") || name.includes("gemma_3") || (name.includes("3") && name.includes("12b"))) &&
          name.includes("12b") && !name.includes("4b") && !name.includes("-2b") && !name.includes("_2b") &&
          !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4") &&
          !name.includes("gemma2") && !name.includes("gemma-2") && !name.includes("gemma_2"))
      : ((name.includes("proj") || (name.includes("ltx") && !name.includes("gemma"))) && !name.includes("2.5") && !name.includes("2_5"));
  }
  if (fKey.startsWith("ltx") || fKey.includes("cogvideo") || fKey.includes("mochi") || fKey.includes("cosmos")) {
    return name.includes("t5") && !name.includes("umt5") && !name.includes("byt5") && !name.includes("mt5");
  }
  if (fKey.includes("minimax")) return (name.includes("qwen") && name.includes("vl")) || name.includes("minimax") || name.includes("h3");
  if (fKey.includes("kandinsky")) {
    return slotNum === 1 ? (name.includes("qwen") && (name.includes("2.5") || name.includes("2_5"))) : (name.includes("clip_l") || name.includes("clip-l"));
  }
  return null;
}

function isClipHighlighted(familyKey, slotNum, fileName) {
  const name = String(fileName || "").toLowerCase();
  const fKey = String(familyKey || "").toLowerCase();
  if (slotNum !== 1 && (fKey.startsWith("flux2") || fKey.startsWith("flux3") || fKey.includes("klein") || fKey.startsWith("krea") ||
      fKey.includes("chroma") || fKey.includes("z_image") || fKey.includes("qwen") || fKey.includes("moss") ||
      fKey.includes("ernie") || fKey.includes("anima") || fKey.includes("ideogram") ||
      fKey.includes("sana") || fKey.includes("lumina") || fKey.includes("pixart") || fKey.includes("auraflow") || fKey.includes("kolors") ||
      fKey.startsWith("wan") || fKey.includes("minimax") || fKey.includes("cogvideo") || fKey.includes("mochi") || fKey.includes("cosmos") ||
      fKey === "ltx_video_1" || fKey === "ltx_video_2")) {
    return false;
  }
  const vidMatch = isClipVideoHighlighted(fKey, slotNum, name);
  if (vidMatch !== null) return vidMatch;
  if (fKey.includes("moss")) return name.includes("moss") || ((name.includes("qwen3.5") || name.includes("qwen_3.5") || name.includes("qwen3_5")) && !name.includes("flux3"));
  if (fKey.includes("newbie")) {
    return slotNum === 1
      ? (name.includes("gemma") && (name.includes("3") || name.includes("4b")) && !name.includes("gemma-2") && !name.includes("gemma2") && !name.includes("gemma_2") && !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4") && !name.includes("12b") && !name.includes("2b"))
      : name.includes("jina");
  }
  if (fKey.includes("ernie")) return name.includes("ministral") || name.includes("ernie");
  if (fKey.includes("anima")) return name.includes("qwen") && (name.includes("0.6b") || name.includes("0_6b") || name.includes("06b"));
  if (fKey.includes("ideogram")) return name.includes("qwen") && name.includes("vl") && name.includes("8b");
  if (fKey.includes("hunyuan")) return slotNum === 1 ? (name.includes("mt5") || name.includes("t5")) : (name.includes("clip_l") || name.includes("clip-l") || name.includes("vi-l"));
  if (fKey.startsWith("flux3")) return (name.includes("qwen") && name.includes("vl") && name.includes("4b")) || (name.includes("flux3") && !name.includes("9b") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("upsampler"));
  if (fKey === "flux2_dev") return name.includes("mistral") && !name.includes("ministral");
  if (fKey === "flux2_klein_4b") return name.includes("qwen") && name.includes("4b") && !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("8b") && !name.includes("9b") && !name.includes("0.6b") && !name.includes("0_6b");
  if (fKey.startsWith("flux2") || fKey.includes("klein")) return name.includes("qwen") && name.includes("8b") && !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("4b");
  if (fKey.includes("z_image")) return name.includes("z_image") || ((name.includes("qwen3") || name.includes("qwen_3") || name.includes("qwen-3")) && name.includes("4b") && !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("8b") && !name.includes("9b") && !name.includes("0.6b") && !name.includes("0_6b"));
  if (fKey.includes("qwen_image")) {
    if (name.includes("32b") || name.includes("minimax") || name.includes("h3") || name.includes("4b") || name.includes("0.6b") || name.includes("0_6b") || name.includes("flux3") || name.includes("3.5") || name.includes("3_5") || name.includes("9b") || name.includes("pe_t2i") || name.includes("pe_i2i") || name.includes("upsampler")) return false;
    if (name.includes("qwen2.5-vl-7b") || name.includes("qwen_2.5_vl_7b")) return true;
    if (name.includes("2.5") || name.includes("2_5")) return false;
    return name.includes("qwen") && (name.includes("8b") || name.includes("qwen_image") || name.includes("qwen-image"));
  }
  if (fKey.includes("chroma")) return (name.includes("t5") || name.includes("t5xxl")) && !name.includes("umt5") && !name.includes("byt5") && !name.includes("mt5");
  if (fKey.includes("sana") || fKey.includes("lumina")) return name.includes("gemma") && (name.includes("2b") || name.includes("gemma-2") || name.includes("gemma2") || name.includes("gemma_2")) && !name.includes("12b") && !name.includes("4b") && !name.includes("gemma3") && !name.includes("gemma-3") && !name.includes("gemma_3") && !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4");
  if (fKey.startsWith("flux")) return slotNum === 1 ? (name.includes("clip_l") || name.includes("vi-l")) : (name.includes("t5") || name.includes("t5xxl"));
  if (fKey.startsWith("sd3")) return slotNum === 1 ? name.includes("clip_l") : (slotNum === 2 ? (name.includes("clip_g") || name.includes("openclip") || name.includes("bigg")) : (slotNum === 3 ? (name.includes("t5") || name.includes("t5xxl")) : false));
  if (fKey.startsWith("krea")) return name.includes("krea") || (name.includes("qwen") && name.includes("vl") && name.includes("4b"));
  if (fKey.startsWith("sdxl") || fKey.startsWith("sd15") || fKey.startsWith("sd2") || fKey.startsWith("pony") || fKey.startsWith("illustrious")) {
    return slotNum === 1 ? (name.includes("clip_l") || name.includes("clip_g") || name.includes("openai")) : (name.includes("clip_g") || name.includes("vit-bigg") || name.includes("big_g"));
  }
  if (fKey.startsWith("kolors")) return name.includes("chatglm") || name.includes("glm");
  if (fKey.startsWith("pixart") || fKey.startsWith("auraflow")) return name.includes("t5");
  return false;
}

function isVaeHighlighted(familyKey, fileName) {
  const name = String(fileName || "").toLowerCase();
  const baseName = name.replace(/\\/g, "/").split("/").pop();
  const fKey = String(familyKey || "").toLowerCase();

  if (baseName.includes("audio") || baseName.includes("vocoder")) return false;
  if (fKey.includes("sana")) return baseName.includes("sana") || baseName.includes("dc-ae") || baseName.includes("dcae");
  if (fKey.includes("anima")) {
    return (baseName.includes("anima") || baseName.includes("qwen_image_vae")) && !baseName.includes("2.1") && !baseName.includes("2_1");
  }
  if (fKey.includes("qwen_image")) {
    return (baseName.includes("qwen") || baseName.includes("qwen_image_vae")) && !baseName.includes("4b") && !baseName.includes("0.6b");
  }
  if (fKey.startsWith("flux2") || fKey.startsWith("flux3") || fKey.includes("moss") || fKey.includes("ernie") || fKey.includes("ideogram")) {
    return (baseName.includes("flux2") || baseName.includes("flux_2") || baseName.includes("flux.2") || baseName.includes("flux-2") || baseName.includes("full_encoder_small_decoder")) &&
      !baseName.includes("ltx") && !baseName.includes("qwen") && !baseName.includes("wan");
  }
  if (fKey.startsWith("flux") || fKey.includes("chroma") || fKey.includes("z_image") || fKey.includes("newbie") || fKey.includes("auraflow")) {
    const isFlux1Ae = baseName === "ae.safetensors" || baseName === "ae.sft" || baseName.startsWith("ae.") ||
      baseName.includes("flux1") || baseName.includes("flux_1") || baseName.includes("flux-1") || baseName === "flux_vae.safetensors";
    return isFlux1Ae && !baseName.includes("flux2") && !baseName.includes("flux_2") && !baseName.includes("flux.2") && !baseName.includes("flux-2") &&
      !baseName.includes("ltx") && !baseName.includes("qwen") && !baseName.includes("wan");
  }
  if (fKey.startsWith("sd3")) return baseName.includes("sd3");
  if (fKey.startsWith("krea")) return (baseName.includes("krea") || baseName.includes("qwen_image_vae")) && !baseName.includes("2.1") && !baseName.includes("2_1");
  if (fKey.startsWith("lumina")) return baseName.includes("lumina");
  if (fKey === "wan_22_ti2v_5b") return baseName.includes("wan2.2") || baseName.includes("wan_2.2");
  if (fKey.startsWith("wan")) return baseName.includes("wan") && !baseName.includes("2.2");
  if (fKey === "hunyuan_video_15") return baseName.includes("hunyuan") && baseName.includes("1.5");
  if (fKey.includes("hunyuan") || fKey.includes("kandinsky")) return baseName.includes("hunyuan") && !baseName.includes("1.5");
  if (fKey === "ltx_video_25") return baseName.includes("ltx") && (baseName.includes("2.5") || baseName.includes("2_5"));
  if (fKey === "ltx_video_23") return baseName.includes("ltx") && (baseName.includes("2.3") || baseName.includes("2_3"));
  if (fKey.startsWith("ltx")) return baseName.includes("ltx");
  if (fKey.includes("minimax")) return baseName.includes("h3") || baseName.includes("minimax");
  if (fKey.includes("cogvideo")) return baseName.includes("cogvideo");
  if (fKey.includes("mochi")) return baseName.includes("mochi");
  if (fKey.includes("cosmos")) return baseName.includes("cosmos");
  if (fKey.startsWith("sdxl") || fKey.startsWith("sd15") || fKey.startsWith("sd2") ||
      fKey.startsWith("pony") || fKey.startsWith("illustrious") || fKey.startsWith("kolors") || fKey.startsWith("pixart")) {
    return (baseName.includes("sdxl") || baseName.includes("mse") || baseName.includes("vae-ft") || baseName.includes("sd15")) &&
      !baseName.includes("flux") && !baseName.includes("wan") && !baseName.includes("ltx");
  }
  return false;
}

function buildTreeTriggerHtml({ id = "", extraAttrs = "", value = "None", warningInfo = null } = {}) {
  const norm = normalizeTreePath(value);
  const isNone = !norm || norm === "None";
  const parts = isNone ? [] : norm.split("/").filter(Boolean);
  const baseName = isNone ? "None" : (parts[parts.length - 1] || norm);
  const parentPath = parts.length > 1 ? parts.slice(0, -1).join(" / ") : "";
  const hasWarn = Boolean(warningInfo && (warningInfo.badge || warningInfo.reason));
  const warnText = hasWarn ? `⚠ ${warningInfo.badge || "Incompatible"}${warningInfo.reason ? ` — ${warningInfo.reason}` : ""}` : "";
  const idAttr = id ? ` id="${esc(id)}"` : "";
  const attrStr = extraAttrs ? ` ${extraAttrs}` : "";
  return `
    <button type="button" class="ssg-tree-trigger${hasWarn ? " is-warn" : ""}"${idAttr}${attrStr}>
      <span class="ssg-tree-trigger-text">
        <span class="ssg-tree-trigger-name${isNone ? " is-empty" : ""}">${esc(baseName)}</span>
        ${parentPath ? `<span class="ssg-tree-trigger-path">${esc(parentPath)}</span>` : ""}
        ${warnText ? `<span class="ssg-tree-trigger-warn">${esc(warnText)}</span>` : ""}
      </span>
      <span class="ssg-tree-trigger-caret" aria-hidden="true">▾</span>
    </button>
  `;
}

function updateTopBarSummary() {
  const sub = document.getElementById("activeModelSummary");
  const badge = document.getElementById("familyBadge");
  if (sub) {
    sub.style.color = "";
    const shortName = (STATE.omnibus.model_name || "None").split("/").pop();
    sub.textContent = shortName && shortName !== "None" ? shortName : "Select a model";
  }
  if (badge) {
    badge.textContent = `${(STATE.omnibus.display_name || "LANE 98").toUpperCase()}`;
  }
}

function renderOmnibus(el) {
  const st = STATE.omnibus;
  const hasModel = Boolean(st.model_name && st.model_name !== "None");
  const showExternalSlots = hasModel && !st.is_monolithic;
  const specTopo = BOOT?.matrix_specs?.[st.family_key]?.encoder_topology;
  const topo = String(st.encoder_topology || specTopo || "single").toLowerCase();
  const showClip2 = topo === "dual" || topo === "triple" || (st.clip_name2 && st.clip_name2 !== "None");
  const showClip3 = topo === "triple" || (st.clip_name3 && st.clip_name3 !== "None");
  const modelWarn = lookupMobileModelWarning(st.model_name);

  el.innerHTML = `
    ${buildBankBarHtml("omnibus")}
    <div class="ssg-card">
      <div class="ssg-card-title">
        <span>Model Omnibus</span>
        <span class="ssg-pill">${esc(st.display_name)}</span>
      </div>
      <div class="ssg-field">
        <label>Model</label>
        ${buildTreeTriggerHtml({ id: "omniModel", value: st.model_name, warningInfo: modelWarn })}
      </div>
      ${hasModel && st.is_monolithic ? `<div class="ssg-inline-hint">Monolithic checkpoint — CLIP &amp; VAE are built in; external pickers are hidden.</div>` : ""}
      ${showExternalSlots ? `
      <div class="ssg-field">
        <label>CLIP 1</label>
        ${buildTreeTriggerHtml({ id: "omniClip1", value: st.clip_name1 })}
      </div>
      ${showClip2 ? `<div class="ssg-field"><label>CLIP 2</label>${buildTreeTriggerHtml({ id: "omniClip2", value: st.clip_name2 })}</div>` : ""}
      ${showClip3 ? `<div class="ssg-field"><label>CLIP 3</label>${buildTreeTriggerHtml({ id: "omniClip3", value: st.clip_name3 })}</div>` : ""}
      <div class="ssg-field">
        <label>VAE</label>
        ${buildTreeTriggerHtml({ id: "omniVae", value: st.vae_name })}
      </div>
      ` : ""}
    </div>
  `;
  wireBankBar("omnibus", el);

  el.querySelector("#omniModel")?.addEventListener("click", () => {
    openMobileTreeExplorer({
      title: "Select Model",
      tagLabel: "MODEL",
      items: BOOT.models || [],
      selectedValue: st.model_name,
      warningCheck: (fullPath) => lookupMobileModelWarning(fullPath),
      onSelect: (chosenPath) => {
        st.model_name = chosenPath || "None";
        if (!chosenPath || chosenPath === "None") {
          st.clip_name1 = "None";
          st.clip_name2 = "None";
          st.clip_name3 = "None";
          st.vae_name = "None";
          st.family_key = "";
          st.target_lora_key = "";
          st.display_name = "No Model";
          st.encoder_topology = "single";
          st.conditioning_mode = "";
          st.prompt_dialect = "";
          st.is_monolithic = false;
          updateTopBarSummary();
          renderPanel("omnibus");
          renderPanel("lora");
          renderPanel("lip_service");
        } else {
          hydrateForModel(chosenPath, false);
        }
      },
    });
  });

  const wireClipSlot = (btnId, slotNum, stateKey) => {
    el.querySelector(btnId)?.addEventListener("click", () => {
      openMobileTreeExplorer({
        title: `Select CLIP ${slotNum}`,
        tagLabel: `CLIP ${slotNum}`,
        items: BOOT.clips || [],
        selectedValue: st[stateKey],
        highlightCheck: (fileName) => isClipHighlighted(st.family_key, slotNum, fileName),
        onSelect: (chosenPath) => {
          st[stateKey] = chosenPath;
          renderPanel("omnibus");
        },
      });
    });
  };
  wireClipSlot("#omniClip1", 1, "clip_name1");
  wireClipSlot("#omniClip2", 2, "clip_name2");
  wireClipSlot("#omniClip3", 3, "clip_name3");

  el.querySelector("#omniVae")?.addEventListener("click", () => {
    openMobileTreeExplorer({
      title: "Select VAE",
      tagLabel: "VAE",
      items: BOOT.vaes || [],
      selectedValue: st.vae_name,
      highlightCheck: (fileName) => isVaeHighlighted(st.family_key, fileName),
      onSelect: (chosenPath) => {
        st.vae_name = chosenPath;
        renderPanel("omnibus");
      },
    });
  });
}
function renderLoraSectionHtml(key, title, rows, options, maxCount) {
  const rowsHtml = rows.map((row, idx) => `
    <div class="ssg-lora-row" data-lora-group="${key}" data-lora-idx="${idx}">
      <div class="ssg-lora-head">
        <label class="ssg-switch">
          <input type="checkbox" data-lora-field="enabled"${row.enabled ? " checked" : ""}>
          <span class="ssg-slider"></span>
        </label>
        ${buildTreeTriggerHtml({ value: row.name, extraAttrs: `data-lora-pick="${key}:${idx}"` })}
        <button type="button" class="ssg-btn-danger-sm" data-lora-remove="${key}:${idx}" aria-label="Remove LoRA">✕</button>
      </div>
      <div class="ssg-lora-weights">
        <div class="ssg-lora-w-item">
          <span>Model Strength</span>
          <input type="number" step="0.05" min="-2" max="2" data-lora-field="model_weight" value="${esc(row.model_weight)}">
        </div>
        <div class="ssg-lora-w-item">
          <span>CLIP Strength</span>
          <input type="number" step="0.05" min="-2" max="2" data-lora-field="clip_weight" value="${esc(row.clip_weight)}">
        </div>
      </div>
    </div>
  `).join("");
  const lockNotice = (key === "regional_loras" && hasActiveRegionalCharacterLora())
    ? `<div class="ssg-lock-note" style="margin-bottom:8px;">🔒 Active Regional Character LoRA auto-arms and locks the Generator ON in Director.</div>`
    : "";
  return `
    <div class="ssg-card">
      <div class="ssg-card-title">
        <span>${title}</span>
        <span class="ssg-pill">${rows.length} / ${maxCount}</span>
      </div>
      ${lockNotice}
      ${rowsHtml || `<div class="ssg-empty" style="padding:10px;">No LoRAs added</div>`}
      <button type="button" class="ssg-btn-add" data-lora-add="${key}"${rows.length >= maxCount ? " disabled" : ""}>+ Add LoRA</button>
    </div>
  `;
}

const INCOMPATIBLE_LORA_FOLDER = "Incompatible / Other Families";
const INCOMPATIBLE_LORA_PREFIX = `${INCOMPATIBLE_LORA_FOLDER}/`;
const KLEIN_VARIANT_FAMILIES = new Set([
  "flux2_klein_4b",
  "flux2_klein_9b",
  "flux3_klein",
  "flux3_klein_distilled",
]);

function stripIncompatibleLoraPrefix(rawPath) {
  const norm = normalizeTreePath(rawPath);
  if (norm.startsWith(INCOMPATIBLE_LORA_PREFIX)) {
    return norm.slice(INCOMPATIBLE_LORA_PREFIX.length);
  }
  return norm;
}

function getActiveLoraFilterContext() {
  const modelName = normalizeTreePath(STATE.omnibus.model_name);
  if (!modelName || modelName === "None") {
    return { hasModel: false, familyKey: "", targetLoraKey: "", displayName: "No Model" };
  }
  const familyKey = String(STATE.omnibus.family_key || "").toLowerCase().trim();
  const spec = BOOT?.matrix_specs?.[familyKey];
  const targetLoraKey = String(
    STATE.omnibus.target_lora_key || spec?.target_lora_key || familyKey || ""
  ).toLowerCase().trim();
  return {
    hasModel: true,
    familyKey,
    targetLoraKey,
    displayName: STATE.omnibus.display_name || familyKey || "Model",
  };
}

function checkMobileLoraCompatibility(loraEntry, filterCtx = getActiveLoraFilterContext()) {
  if (!filterCtx || !filterCtx.hasModel || (!filterCtx.familyKey && !filterCtx.targetLoraKey)) {
    return { compatible: true, unchecked: true, family: String(loraEntry?.target_lora_key || loraEntry?.family || "unknown").toLowerCase().trim() || "unknown", reason: "No model selected" };
  }
  const cleanLora = String(loraEntry?.target_lora_key || loraEntry?.family || "").toLowerCase().trim();
  const cleanFamily = String(filterCtx.familyKey || "").toLowerCase().trim();
  const cleanTarget = String(filterCtx.targetLoraKey || cleanFamily).toLowerCase().trim();
  if (!cleanLora || cleanLora === "unknown") {
    return { compatible: true, unchecked: true, family: "unknown", reason: "Unchecked" };
  }
  if (KLEIN_VARIANT_FAMILIES.has(cleanLora) || KLEIN_VARIANT_FAMILIES.has(cleanFamily)) {
    if (cleanLora === cleanFamily) {
      return { compatible: true, unchecked: false, family: cleanLora, reason: "Exact Match" };
    }
    return { compatible: false, unchecked: false, family: cleanLora, reason: `LoRA is [${cleanLora}], model requires [${cleanFamily}]` };
  }
  if (cleanLora === cleanTarget) {
    return { compatible: true, unchecked: false, family: cleanLora, reason: "Exact Match" };
  }
  if ((cleanLora === "chroma" && cleanTarget === "flux") || (cleanLora === "flux" && cleanTarget === "chroma")) {
    return { compatible: true, unchecked: false, family: cleanLora, reason: "Chroma/FLUX Compatible" };
  }
  if (["illustrious", "pony", "sdxl"].includes(cleanTarget) && ["illustrious", "pony", "sdxl"].includes(cleanLora)) {
    return { compatible: true, unchecked: false, family: cleanLora, reason: "Cross-XL Compatible" };
  }
  return { compatible: false, unchecked: false, family: cleanLora, reason: `LoRA is [${cleanLora}], model requires [${cleanTarget}]` };
}

function buildFilteredLoraPickerData(loraEntries) {
  const filterCtx = getActiveLoraFilterContext();
  const items = [];
  const warningByPath = new Map();
  let compatCount = 0;
  let incompatCount = 0;

  for (const entry of loraEntries || []) {
    const cleanName = normalizeTreePath(entry?.name);
    if (!cleanName || cleanName === "None") continue;
    const compat = checkMobileLoraCompatibility(entry, filterCtx);
    if (filterCtx.hasModel && !compat.compatible) {
      incompatCount += 1;
      const prefixed = `${INCOMPATIBLE_LORA_PREFIX}${cleanName}`;
      items.push(prefixed);
      warningByPath.set(prefixed, {
        badge: compat.family ? compat.family.toUpperCase() : "OTHER",
        reason: compat.reason,
      });
    } else {
      compatCount += 1;
      items.push(cleanName);
    }
  }

  return { filterCtx, items, warningByPath, compatCount, incompatCount };
}

function renderLora(el) {
  const st = STATE.lora;
  const allEntries = BOOT.loras || [];
  const charEntries = allEntries.filter(l => l.classification === "Subject/Character");
  const filterCtx = getActiveLoraFilterContext();
  const statusPill = filterCtx.hasModel
    ? `<span class="ssg-pill ssg-pill-cyan">FILTER: ${esc((filterCtx.targetLoraKey || filterCtx.familyKey).toUpperCase())}</span>`
    : `<span class="ssg-pill">NO MODEL — SHOWING ALL</span>`;

  el.innerHTML = `
    ${buildBankBarHtml("lora")}
    <div style="display:flex;align-items:center;justify-content:space-between;padding:2px 4px 8px;">
      <span style="font-size:12px;color:var(--muted);">${filterCtx.hasModel ? `Compatible LoRAs shown first for ${esc(filterCtx.displayName)}` : "No model selected — all LoRAs grouped by folder"}</span>
      ${statusPill}
    </div>
    ${renderLoraSectionHtml("global_loras", "Global Stack", st.global_loras, allEntries.map(l => l.name), 5)}
    ${renderLoraSectionHtml("regional_loras", "Regional Stack (Characters Only)", st.regional_loras, charEntries.map(l => l.name), 4)}
    ${renderLoraSectionHtml("detailer_loras", "Detailer Stack", st.detailer_loras, allEntries.map(l => l.name), 3)}
  `;
  wireBankBar("lora", el);

  const limits = { global_loras: 5, regional_loras: 4, detailer_loras: 3 };
  const groupMeta = {
    global_loras: { title: "Select Global LoRA", tag: "GLOBAL", pool: allEntries },
    regional_loras: { title: "Select Character LoRA", tag: "REGIONAL", pool: charEntries },
    detailer_loras: { title: "Select Detailer LoRA", tag: "DETAILER", pool: allEntries },
  };

  el.querySelectorAll("[data-lora-add]").forEach(btn => {
    btn.addEventListener("click", () => {
      const grp = btn.dataset.loraAdd;
      if (st[grp].length >= limits[grp]) return;
      st[grp].push({
        name: "None", model_weight: 1.0, clip_weight: 1.0, enabled: true,
        classification: grp === "regional_loras" ? "Subject/Character" : "Style/Aesthetic",
      });
      renderPanel("lora");
    });
  });

  el.querySelectorAll("[data-lora-remove]").forEach(btn => {
    btn.addEventListener("click", () => {
      const [grp, idxStr] = btn.dataset.loraRemove.split(":");
      st[grp].splice(Number(idxStr), 1);
      if (grp === "regional_loras") {
        syncGeneratorRegionalLock({ notify: false });
        renderPanel("lip_service");
      }
      renderPanel("lora");
    });
  });

  el.querySelectorAll("[data-lora-pick]").forEach(btn => {
    btn.addEventListener("click", () => {
      const [grp, idxStr] = btn.dataset.loraPick.split(":");
      const item = st[grp]?.[Number(idxStr)];
      const meta = groupMeta[grp];
      if (!item || !meta) return;
      const { filterCtx: activeCtx, items, warningByPath } = buildFilteredLoraPickerData(meta.pool);
      const normCurrent = normalizeTreePath(item.name);
      const selectedPrefixed = warningByPath.has(`${INCOMPATIBLE_LORA_PREFIX}${normCurrent}`)
        ? `${INCOMPATIBLE_LORA_PREFIX}${normCurrent}`
        : normCurrent;
      openMobileTreeExplorer({
        title: meta.title,
        tagLabel: activeCtx.hasModel ? `${meta.tag} · ${(activeCtx.targetLoraKey || activeCtx.familyKey).toUpperCase()}` : `${meta.tag} · ALL`,
        items,
        selectedValue: selectedPrefixed,
        warningCheck: (fullPath) => warningByPath.get(normalizeTreePath(fullPath)) || null,
        onSelect: (chosenPath) => {
          item.name = (!chosenPath || chosenPath === "None") ? "None" : stripIncompatibleLoraPrefix(chosenPath);
          if (grp === "regional_loras") {
            const shouldNotify = Boolean(item.enabled !== false && item.name && item.name !== "None");
            syncGeneratorRegionalLock({ notify: shouldNotify });
            renderPanel("lip_service");
          }
          renderPanel("lora");
        },
      });
    });
  });

  el.querySelectorAll(".ssg-lora-row").forEach(rowEl => {
    const grp = rowEl.dataset.loraGroup;
    const idx = Number(rowEl.dataset.loraIdx);
    const item = st[grp]?.[idx];
    if (!item) return;
    rowEl.querySelectorAll("[data-lora-field]").forEach(inp => {
      const field = inp.dataset.loraField;
      inp.addEventListener("change", () => {
        if (field === "enabled") {
          item.enabled = inp.checked;
          if (grp === "regional_loras") {
            const shouldNotify = Boolean(item.enabled && item.name && item.name !== "None");
            syncGeneratorRegionalLock({ notify: shouldNotify });
            renderPanel("lip_service");
            renderPanel("lora");
          }
        } else {
          item[field] = Number(inp.value) || 0;
        }
      });
    });
  });
}
const FALLBACK_BASE_MEDIUMS = [
  { card_id: "medium_photorealistic", label: "Photorealistic" },
  { card_id: "medium_semirealistic_3d", label: "Semi-Realistic / 3D" },
  { card_id: "medium_anime_illustrated", label: "Anime / Illustrated" },
  { card_id: "medium_painterly_graphic", label: "Painterly / Graphic" },
];

const FALLBACK_SHOT_FRAMING = [
  { card_id: "shot_auto", label: "Auto / None" },
  { card_id: "shot_extreme_closeup", label: "Extreme Close-Up" },
  { card_id: "shot_closeup_portrait", label: "Close-Up / Portrait" },
  { card_id: "shot_bust_chest_up", label: "Bust / Chest-Up" },
  { card_id: "shot_waist_up_medium", label: "Waist-Up / Medium" },
  { card_id: "shot_cowboy_thighs_up", label: "Cowboy / Thighs-Up" },
  { card_id: "shot_full_body", label: "Full Body" },
  { card_id: "shot_wide_establishing", label: "Wide / Establishing" },
  { card_id: "shot_epic_distant_vista", label: "Epic / Distant Vista" },
];

const FALLBACK_LENS_APERTURE = [
  { card_id: "lens_none", label: "None" },
  { card_id: "lens_24mm_f8", label: "24mm f/8" },
  { card_id: "lens_35mm_f4", label: "35mm f/4" },
  { card_id: "lens_50mm_f2", label: "50mm f/2" },
  { card_id: "lens_85mm_f1_4", label: "85mm f/1.4" },
  { card_id: "lens_135mm_f2", label: "135mm f/2" },
];

function getLipBaseMediumOptions() {
  const raw = BOOT?.lip_service?.base_mediums;
  return Array.isArray(raw) && raw.length ? raw : FALLBACK_BASE_MEDIUMS;
}

function getLipShotFramingOptions() {
  const raw = BOOT?.lip_service?.shot_framing;
  return Array.isArray(raw) && raw.length ? raw : FALLBACK_SHOT_FRAMING;
}

function getLipLensApertureOptions() {
  const raw = BOOT?.lip_service?.lens_aperture;
  return Array.isArray(raw) && raw.length ? raw : FALLBACK_LENS_APERTURE;
}

function getArmedMediumPool() {
  const allIds = getLipBaseMediumOptions().map(c => c.card_id);
  const saved = STATE.lip_service.armed_medium_pool;
  if (!Array.isArray(saved)) return [...allIds];
  return saved.filter(id => allIds.includes(id));
}

function hasActiveRegionalCharacterLora() {
  const rows = STATE.lora?.regional_loras || [];
  return rows.some(r => r && r.enabled !== false && r.name && r.name !== "None");
}

function syncGeneratorRegionalLock({ notify = false } = {}) {
  const locked = hasActiveRegionalCharacterLora();
  const prevLocked = Boolean(STATE.lip_service.generator_locked_by_regional);
  const prevArmed = Boolean(STATE.lip_service.generator_armed);
  STATE.lip_service.generator_locked_by_regional = locked;
  if (locked) {
    STATE.lip_service.generator_armed = true;
    if (notify && (!prevLocked || !prevArmed)) {
      showToast("Regional Character LoRA active — Generator auto-armed & locked ON.");
    }
  }
  return locked;
}

function isSingleConditioningModel() {
  const omni = STATE.omnibus;
  if (!omni.model_name || omni.model_name === "None") return false;
  const fam = String(omni.family_key || "").toLowerCase().trim();
  const spec = BOOT?.matrix_specs?.[fam];
  const rawMode = String(omni.conditioning_mode || spec?.conditioning_mode || "").toLowerCase().trim();
  if (rawMode === "single") return true;
  if (rawMode === "dual") return false;
  return fam.includes("krea") || fam.includes("flux") || fam.includes("chroma") || fam.includes("sana");
}

function isNaturalDialectModel() {
  const omni = STATE.omnibus;
  if (!omni.model_name || omni.model_name === "None") return false;
  const fam = String(omni.family_key || "").toLowerCase().trim();
  const spec = BOOT?.matrix_specs?.[fam];
  return String(omni.prompt_dialect || spec?.prompt_dialect || "").toLowerCase().includes("natural");
}

function cardOptsHtml(cards, selected, includeNone = true) {
  const list = Array.isArray(cards) ? cards : [];
  const opts = [];
  const hasExplicitDefault = list.some(c => c.card_id === "None" || c.card_id === "shot_auto" || c.card_id === "lens_none");
  if (includeNone && !hasExplicitDefault) {
    opts.push(`<option value="None"${selected === "None" ? " selected" : ""}>None</option>`);
  }
  for (const c of list) {
    opts.push(`<option value="${esc(c.card_id)}"${c.card_id === selected ? " selected" : ""}>${esc(c.label)}</option>`);
  }
  return opts.join("");
}

function buildLipServiceIdleHtml(st, lipOpts, mediums, shotOptions, lensOptions, isSingleCond, isNaturalDialect) {
  return `
    <div class="ssg-field">
      <label>Positive Prompt ${isSingleCond ? `<span class="ssg-field-cond-tag">Single Cond · No Negative</span>` : ""}</label>
      <textarea id="lipPos" placeholder="Describe your scene…">${esc(st.positive_prompt)}</textarea>
    </div>
    ${!isSingleCond ? `
    <div class="ssg-field">
      <label>Negative Prompt</label>
      <textarea id="lipNeg" placeholder="Unwanted elements…">${esc(st.negative_prompt)}</textarea>
    </div>` : ""}
    <hr class="ssg-director-divider">
    <div class="ssg-grid-2">
      <div class="ssg-field">
        <label>Base Medium</label>
        <select id="lipMedium">${cardOptsHtml(mediums, st.base_medium, true)}</select>
      </div>
      <div class="ssg-field">
        <label>Aspect Ratio</label>
        <select id="lipFraming">${cardOptsHtml(lipOpts.framing_ratios, st.framing_ratio, true)}</select>
      </div>
      <div class="ssg-field">
        <label>Shot Framing / Crop</label>
        <select id="lipShotFraming">${cardOptsHtml(shotOptions, st.shot_framing || "shot_auto", false)}</select>
      </div>
      <div class="ssg-field">
        <label>Camera Angle</label>
        <select id="lipVantage">${cardOptsHtml(lipOpts.vantage_composition, st.vantage, true)}</select>
      </div>
      <div class="ssg-field">
        <label>Lens &amp; Aperture</label>
        <select id="lipLens">${cardOptsHtml(lensOptions, st.lens_aperture || "lens_none", false)}</select>
      </div>
      <div class="ssg-field">
        <label>Auto Quality</label>
        <select id="lipAutoQ"${isNaturalDialect ? ' disabled title="Disabled for Natural Prose / DiT models"' : ""}>
          <option value="on"${st.auto_quality && !isNaturalDialect ? " selected" : ""}>ON</option>
          <option value="off"${!st.auto_quality || isNaturalDialect ? " selected" : ""}>OFF</option>
        </select>
      </div>
    </div>
    <hr class="ssg-director-divider">
    <div class="ssg-field">
      <label>Master Seed <span>${st.seed_locked ? "LOCKED" : "RANDOM EACH RUN"}</span></label>
      <div class="ssg-seed-row">
        <input type="number" id="lipSeed" value="${esc(st.seed)}">
        <button type="button" class="ssg-btn-ghost" id="lipSeedRandBtn" aria-label="Randomize seed">🎲</button>
        <button type="button" class="${st.seed_locked ? "ssg-btn-cyan" : "ssg-btn-ghost"}" id="lipSeedLockBtn">${st.seed_locked ? "🔒" : "🔓"}</button>
      </div>
    </div>
  `;
}

function buildLipServiceArmedHtml(st, mediums, selectedMediumPool, ratings, pairings) {
  const selectedSet = new Set(selectedMediumPool);
  const countLbl = selectedMediumPool.length === mediums.length
    ? "All allowed (auto)"
    : (selectedMediumPool.length === 0 ? "None selected" : `${selectedMediumPool.length} / ${mediums.length} allowed`);
  return `
    <hr class="ssg-director-divider">
    <div class="ssg-field">
      <div class="ssg-medium-head">
        <label style="margin:0;">Base Medium</label>
        <div class="ssg-medium-actions">
          <span class="ssg-field-cond-tag">${esc(countLbl)}</span>
          <button type="button" class="ssg-mini-pill" id="lipMedAllBtn">All</button>
          <button type="button" class="ssg-mini-pill" id="lipMedClearBtn">Clear</button>
        </div>
      </div>
      <div class="cc-chip-grid" role="group" aria-label="Allowed Base Mediums">
        ${mediums.map(m => {
          const on = selectedSet.has(m.card_id);
          return `<button type="button" class="cc-chip-btn${on ? " active" : ""}" data-lip-armed-medium="${esc(m.card_id)}" aria-pressed="${on ? "true" : "false"}">${esc(m.label || m.card_id)}</button>`;
        }).join("")}
      </div>
    </div>
    <div class="ssg-field">
      <label>Content Rating</label>
      <div class="ssg-seg">
        ${ratings.map(r => `<button type="button" class="ssg-seg-btn${st.content_rating === r ? (r === "SFW Only" ? " active" : " nsfw-active") : ""}" data-lip-rating="${esc(r)}">${esc(r)}</button>`).join("")}
      </div>
    </div>
    <div class="ssg-field">
      <label>Cast Pairing</label>
      <select id="lipPairing">${optsHtml(pairings, st.cast_pairing, false)}</select>
    </div>
    <div class="ssg-toggle-row">
      <span class="ssg-toggle-lbl">Harmony Mode</span>
      <label class="ssg-switch"><input type="checkbox" id="lipHarmony"${st.harmony_mode ? " checked" : ""}><span class="ssg-slider"></span></label>
    </div>
  `;
}

function renderLipService(el) {
  const st = STATE.lip_service;
  const isLocked = syncGeneratorRegionalLock({ notify: false });
  const isArmed = Boolean(st.generator_armed);
  const lipOpts = BOOT.lip_service || {};
  const mediums = getLipBaseMediumOptions();
  const shotOptions = getLipShotFramingOptions();
  const lensOptions = getLipLensApertureOptions();
  const ratings = ["SFW Only", "NSFW", "Both"];
  const pairings = lipOpts.cast_pairings || ["Auto/Any", "Hetero", "Yuri", "BL", "Futa"];
  const modePill = isLocked
    ? `<span class="ssg-pill ssg-pill-green">🔒 GEN LOCKED</span>`
    : (isArmed ? `<span class="ssg-pill ssg-pill-green">GEN ARMED</span>` : `<span class="ssg-pill">IDLE · MANUAL</span>`);
  const bodyHtml = isArmed
    ? buildLipServiceArmedHtml(st, mediums, getArmedMediumPool(), ratings, pairings)
    : buildLipServiceIdleHtml(st, lipOpts, mediums, shotOptions, lensOptions, isSingleConditioningModel(), isNaturalDialectModel());

  el.innerHTML = `
    ${buildBankBarHtml("lip_service")}
    <div class="ssg-card">
      <div class="ssg-card-title"><span>Director</span>${modePill}</div>
      <div class="ssg-field">
        <div class="ssg-seg" role="group" aria-label="Generator mode">
          <button type="button" class="ssg-seg-btn${!isArmed ? " active" : ""}" id="lipGenIdleBtn"${isLocked ? ' disabled title="Locked ON while a Regional Character LoRA is active"' : ""}>Generator Idle</button>
          <button type="button" class="ssg-seg-btn${isArmed ? " armed" : ""}" id="lipGenArmBtn"${isLocked ? ' title="Auto-armed and locked ON by active Regional Character LoRA"' : ""}>${isLocked ? "🔒 Generator Armed" : "Generator Armed"}</button>
        </div>
        ${isLocked ? `<div class="ssg-lock-note" role="status">🔒 Auto-armed &amp; locked ON while a Regional Character LoRA is active. Disable or remove Regional Character LoRAs in the LoRAs tab to unlock.</div>` : ""}
      </div>
      ${bodyHtml}
    </div>
  `;
  wireBankBar("lip_service", el);
  el.querySelector("#lipGenIdleBtn")?.addEventListener("click", () => {
    if (syncGeneratorRegionalLock({ notify: false })) {
      showToast("Disable or remove Regional Character LoRAs to unlock Generator.");
      return;
    }
    st.generator_armed = false;
    renderPanel("lip_service");
  });
  el.querySelector("#lipGenArmBtn")?.addEventListener("click", () => {
    st.generator_armed = true;
    renderPanel("lip_service");
  });
  wireLipServiceBodyEvents(el, st, isArmed, mediums);
}

function wireLipServiceBodyEvents(el, st, isArmed, mediums) {
  if (isArmed) {
    el.querySelectorAll("[data-lip-armed-medium]").forEach(btn => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.lipArmedMedium;
        const pool = new Set(getArmedMediumPool());
        if (pool.has(id)) pool.delete(id);
        else pool.add(id);
        st.armed_medium_pool = Array.from(pool);
        renderPanel("lip_service");
      });
    });
    el.querySelector("#lipMedAllBtn")?.addEventListener("click", () => {
      st.armed_medium_pool = mediums.map(m => m.card_id);
      renderPanel("lip_service");
    });
    el.querySelector("#lipMedClearBtn")?.addEventListener("click", () => {
      st.armed_medium_pool = [];
      renderPanel("lip_service");
    });
    el.querySelectorAll("[data-lip-rating]").forEach(btn => {
      btn.addEventListener("click", () => { st.content_rating = btn.dataset.lipRating; renderPanel("lip_service"); });
    });
    el.querySelector("#lipPairing")?.addEventListener("change", e => { st.cast_pairing = e.target.value; });
    el.querySelector("#lipHarmony")?.addEventListener("change", e => { st.harmony_mode = e.target.checked; });
  } else {
    el.querySelector("#lipPos")?.addEventListener("input", e => { st.positive_prompt = e.target.value; });
    el.querySelector("#lipNeg")?.addEventListener("input", e => { st.negative_prompt = e.target.value; });
    el.querySelector("#lipMedium")?.addEventListener("change", e => { st.base_medium = e.target.value; });
    el.querySelector("#lipFraming")?.addEventListener("change", e => { st.framing_ratio = e.target.value; });
    el.querySelector("#lipShotFraming")?.addEventListener("change", e => { st.shot_framing = e.target.value; });
    el.querySelector("#lipVantage")?.addEventListener("change", e => { st.vantage = e.target.value; });
    el.querySelector("#lipLens")?.addEventListener("change", e => { st.lens_aperture = e.target.value; });
    el.querySelector("#lipAutoQ")?.addEventListener("change", e => { st.auto_quality = e.target.value === "on"; });
    el.querySelector("#lipSeed")?.addEventListener("change", e => { st.seed = Math.max(0, Number(e.target.value) || 0); });
    el.querySelector("#lipSeedRandBtn")?.addEventListener("click", () => { st.seed = randomSeed(); renderPanel("lip_service"); });
    el.querySelector("#lipSeedLockBtn")?.addEventListener("click", () => { st.seed_locked = !st.seed_locked; renderPanel("lip_service"); });
  }
}
function renderHoldMyBeer(el) {
  const st = STATE.hold_my_beer;
  el.innerHTML = `
    ${buildBankBarHtml("hold_my_beer")}
    <div class="ssg-card">
      <div class="ssg-card-title">
        <span>Hold My Beer</span>
        <span class="ssg-pill">AUTO RES · BATCH 1</span>
      </div>
      <div class="ssg-grid-2">
        <div class="ssg-field"><label>Steps</label><input type="number" id="hmbSteps" min="1" max="150" value="${esc(st.steps)}"></div>
        <div class="ssg-field"><label>CFG</label><input type="number" id="hmbCfg" step="0.1" min="0" max="30" value="${esc(st.cfg)}"></div>
      </div>
      <div class="ssg-field"><label>Sampler</label><select id="hmbSampler">${optsHtml(BOOT.samplers || [], st.sampler_name)}</select></div>
      <div class="ssg-field"><label>Scheduler</label><select id="hmbScheduler">${optsHtml(BOOT.schedulers || [], st.scheduler)}</select></div>
      <div class="ssg-field">
        <label>Denoise <span id="hmbDenoiseVal">${Number(st.denoise).toFixed(2)}</span></label>
        <input type="range" id="hmbDenoise" min="0" max="1" step="0.01" value="${esc(st.denoise)}">
      </div>
    </div>
  `;
  wireBankBar("hold_my_beer", el);
  el.querySelector("#hmbSteps")?.addEventListener("change", e => { st.steps = Math.max(1, Number(e.target.value) || 25); });
  el.querySelector("#hmbCfg")?.addEventListener("change", e => { st.cfg = Math.max(0, Number(e.target.value) || 1); });
  el.querySelector("#hmbSampler")?.addEventListener("change", e => { st.sampler_name = e.target.value; });
  el.querySelector("#hmbScheduler")?.addEventListener("change", e => { st.scheduler = e.target.value; });
  el.querySelector("#hmbDenoise")?.addEventListener("input", e => {
    st.denoise = Number(e.target.value);
    const v = el.querySelector("#hmbDenoiseVal");
    if (v) v.textContent = st.denoise.toFixed(2);
  });
}

function renderCatfishin(el) {
  const st = STATE.catfishin;
  const passList = [
    ["eyes", "Eyes"],
    ["hands", "Hands"],
    ["feet", "Feet"],
    ["hair", "Hair & Head"],
    ["clothing", "Clothing"],
    ["anatomy", "Anatomy"],
  ];
  el.innerHTML = `
    ${buildBankBarHtml("catfishin")}
    <div class="ssg-card">
      <div class="ssg-card-title"><span>Face Detailer</span></div>
      <div class="ssg-field">
        <label>Face YOLO Model</label>
        <select id="catYolo">${optsHtml(BOOT.catfishin_face_models || [], st.yolo_model, true)}</select>
      </div>
      <div class="ssg-grid-2">
        <div class="ssg-field"><label>Steps</label><input type="number" id="catSteps" min="1" max="50" value="${esc(st.steps)}"></div>
        <div class="ssg-field"><label>CFG</label><input type="number" id="catCfg" step="0.1" min="0.5" max="20" value="${esc(st.cfg)}"></div>
      </div>
      <div class="ssg-field">
        <label>Denoise <span id="catDenoiseVal">${Number(st.denoise).toFixed(2)}</span></label>
        <input type="range" id="catDenoise" min="0.05" max="1" step="0.01" value="${esc(st.denoise)}">
      </div>
      <div class="ssg-field"><label>Sampler</label><select id="catSampler">${optsHtml(BOOT.samplers || [], st.sampler_name)}</select></div>
      <div class="ssg-field"><label>Scheduler</label><select id="catScheduler">${optsHtml(BOOT.schedulers || [], st.scheduler)}</select></div>
    </div>

    <div class="ssg-card">
      <div class="ssg-card-title"><span>Detailer Passes</span></div>
      <div class="ssg-pass-grid">
        ${passList.map(([k, lbl]) => `
          <button type="button" class="ssg-pass-pill${st.passes[k] ? " on" : ""}" data-cat-pass="${k}">
            <span>${lbl}</span>
            <span class="ssg-pass-state">${st.passes[k] ? "ON" : "OFF"}</span>
          </button>
        `).join("")}
      </div>
    </div>
  `;
  wireBankBar("catfishin", el);
  el.querySelector("#catYolo")?.addEventListener("change", e => { st.yolo_model = e.target.value; });
  el.querySelector("#catSteps")?.addEventListener("change", e => { st.steps = Math.max(1, Number(e.target.value) || 8); });
  el.querySelector("#catCfg")?.addEventListener("change", e => { st.cfg = Math.max(0.5, Number(e.target.value) || 1); });
  el.querySelector("#catDenoise")?.addEventListener("input", e => {
    st.denoise = Number(e.target.value);
    const v = el.querySelector("#catDenoiseVal");
    if (v) v.textContent = st.denoise.toFixed(2);
  });
  el.querySelector("#catSampler")?.addEventListener("change", e => { st.sampler_name = e.target.value; });
  el.querySelector("#catScheduler")?.addEventListener("change", e => { st.scheduler = e.target.value; });
  el.querySelectorAll("[data-cat-pass]").forEach(btn => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.catPass;
      st.passes[k] = !st.passes[k];
      renderPanel("catfishin");
    });
  });
}
function renderSpitShine(el) {
  const st = STATE.spit_shine;
  const spitMeta = BOOT.spit_shine || {};
  const chips = spitMeta.quick_chips || [];
  const scales = ["OFF", "2K", "4K"];

  el.innerHTML = `
    ${buildBankBarHtml("spit_shine")}
    <div class="ssg-card">
      <div class="ssg-card-title"><span>Spit Shine</span></div>
      <div class="ssg-field">
        <label>Upscale Model</label>
        <select id="spitUpscaler">${optsHtml(spitMeta.upscale_models || ["None"], st.upscale_model_name, true)}</select>
      </div>
      <div class="ssg-field">
        <label>Target Scale</label>
        <div class="ssg-seg">
          ${scales.map(sc => `<button type="button" class="ssg-seg-btn${st.target_scale === sc ? " active" : ""}" data-spit-scale="${sc}">${sc}</button>`).join("")}
        </div>
      </div>
      <div class="ssg-field">
        <label>Blend <span id="spitBlendVal">${Number(st.blend).toFixed(2)}</span></label>
        <input type="range" id="spitBlend" min="0" max="1" step="0.01" value="${esc(st.blend)}">
      </div>
      <div class="ssg-field">
        <label>Quick Chip Look</label>
        <select id="spitChip">
          ${chips.map(c => `<option value="${esc(c.id)}"${c.id === st.active_chip ? " selected" : ""}>${esc(c.icon || "")} ${esc(c.name)}</option>`).join("")}
        </select>
      </div>
    </div>
  `;
  wireBankBar("spit_shine", el);
  el.querySelector("#spitUpscaler")?.addEventListener("change", e => { st.upscale_model_name = e.target.value; });
  el.querySelectorAll("[data-spit-scale]").forEach(btn => {
    btn.addEventListener("click", () => { st.target_scale = btn.dataset.spitScale; renderPanel("spit_shine"); });
  });
  el.querySelector("#spitBlend")?.addEventListener("input", e => {
    st.blend = Number(e.target.value);
    const v = el.querySelector("#spitBlendVal");
    if (v) v.textContent = st.blend.toFixed(2);
  });
  el.querySelector("#spitChip")?.addEventListener("change", e => { st.active_chip = e.target.value; });
}

function renderMoneyShot(el) {
  const st = STATE.money_shot;
  const fmts = ["PNG", "WEBP", "JPG"];
  el.innerHTML = `
    ${buildBankBarHtml("money_shot")}
    <div class="ssg-card">
      <div class="ssg-card-title">
        <span>Output Format</span>
        <span class="ssg-pill">output/mobile/</span>
      </div>
      <div class="ssg-field">
        <label>Format</label>
        <div class="ssg-seg">
          ${fmts.map(f => `<button type="button" class="ssg-seg-btn${st.format === f ? " active" : ""}" data-ms-fmt="${f}">${f}</button>`).join("")}
        </div>
      </div>
      ${st.format === "PNG" ? `
        <div class="ssg-field">
          <label>PNG Compression <span id="msPngVal">${st.png_compression}</span></label>
          <input type="range" id="msPngComp" min="0" max="9" step="1" value="${esc(st.png_compression)}">
        </div>
      ` : `
        <div class="ssg-field">
          <label>Quality <span id="msQualVal">${st.quality}</span></label>
          <input type="range" id="msQuality" min="1" max="100" step="1" value="${esc(st.quality)}">
        </div>
      `}
      ${st.format === "WEBP" ? `
        <div class="ssg-toggle-row">
          <span class="ssg-toggle-lbl">Lossless WebP</span>
          <label class="ssg-switch"><input type="checkbox" id="msLossless"${st.lossless_webp ? " checked" : ""}><span class="ssg-slider"></span></label>
        </div>
      ` : ""}
    </div>

    <div class="ssg-card">
      <div class="ssg-card-title"><span>Advanced &amp; Alerts</span></div>
      <div class="ssg-toggle-row">
        <span class="ssg-toggle-lbl">Embed Workflow Metadata</span>
        <label class="ssg-switch"><input type="checkbox" id="msMeta"${st.embed_metadata ? " checked" : ""}><span class="ssg-slider"></span></label>
      </div>
      <div class="ssg-toggle-row">
        <span class="ssg-toggle-lbl">Save Executive Report (.txt)</span>
        <label class="ssg-switch"><input type="checkbox" id="msSidecar"${st.save_sidecar_txt ? " checked" : ""}><span class="ssg-slider"></span></label>
      </div>
      <div class="ssg-toggle-row">
        <span class="ssg-toggle-lbl">Phone Completion Chime</span>
        <label class="ssg-switch"><input type="checkbox" id="msChime"${st.chime_enabled ? " checked" : ""}><span class="ssg-slider"></span></label>
      </div>
    </div>
  `;
  wireBankBar("money_shot", el);
  el.querySelectorAll("[data-ms-fmt]").forEach(btn => {
    btn.addEventListener("click", () => { st.format = btn.dataset.msFmt; renderPanel("money_shot"); });
  });
  el.querySelector("#msPngComp")?.addEventListener("input", e => {
    st.png_compression = Number(e.target.value);
    const v = el.querySelector("#msPngVal");
    if (v) v.textContent = String(st.png_compression);
  });
  el.querySelector("#msQuality")?.addEventListener("input", e => {
    st.quality = Number(e.target.value);
    const v = el.querySelector("#msQualVal");
    if (v) v.textContent = String(st.quality);
  });
  el.querySelector("#msLossless")?.addEventListener("change", e => { st.lossless_webp = e.target.checked; });
  el.querySelector("#msMeta")?.addEventListener("change", e => { st.embed_metadata = e.target.checked; });
  el.querySelector("#msSidecar")?.addEventListener("change", e => { st.save_sidecar_txt = e.target.checked; });
  el.querySelector("#msChime")?.addEventListener("change", e => {
    st.chime_enabled = e.target.checked;
    localStorage.setItem(CHIME_STORAGE_KEY, st.chime_enabled ? "1" : "0");
    if (st.chime_enabled) playCompletionChime();
  });
}
async function refreshGallery() {
  try {
    GALLERY_DATA = await fetchJsonEndpoint("/ssg/mobile/gallery?scope=mobile", {
      timeoutMs: STARTUP_FETCH_TIMEOUT_MS,
      cache: "no-store",
    });
    if (GALLERY_FOLDER !== "ALL" && !(GALLERY_DATA.folders || []).includes(GALLERY_FOLDER)) {
      GALLERY_FOLDER = "ALL";
    }
    if (ACTIVE_TAB === "gallery") renderPanel("gallery");
  } catch (err) {
    console.warn(`[SSG Mobile] Gallery refresh failed (${err?.message || err})`);
  }
}

function renderGallery(el) {
  const folders = GALLERY_DATA.folders || [];
  const allImgs = GALLERY_DATA.images || [];
  const visible = GALLERY_FOLDER === "ALL"
    ? allImgs
    : allImgs.filter(i => i.scope_subfolder === GALLERY_FOLDER);
  LIGHTBOX_LIST = visible;

  el.innerHTML = `
    <div class="ssg-gallery-bar">
      <button type="button" class="ssg-folder-chip${GALLERY_FOLDER === "ALL" ? " active" : ""}" data-folder="ALL">All (${allImgs.length})</button>
      ${folders.map(f => `<button type="button" class="ssg-folder-chip${GALLERY_FOLDER === f ? " active" : ""}" data-folder="${esc(f)}">${esc(f)}</button>`).join("")}
      <button type="button" class="ssg-folder-chip" id="galRefreshBtn">↻ Refresh</button>
    </div>
    ${visible.length ? `
      <div class="ssg-gallery-grid">
        ${visible.map((img, idx) => `
          <div class="ssg-thumb-card" data-lb-idx="${idx}">
            <img loading="lazy" src="${esc(img.image_url)}" alt="${esc(img.filename)}">
          </div>
        `).join("")}
      </div>
    ` : `<div class="ssg-empty">No images in output/mobile/ yet.</div>`}
  `;
  el.querySelectorAll("[data-folder]").forEach(btn => {
    btn.addEventListener("click", () => { GALLERY_FOLDER = btn.dataset.folder; renderPanel("gallery"); });
  });
  el.querySelector("#galRefreshBtn")?.addEventListener("click", () => refreshGallery());
  el.querySelectorAll("[data-lb-idx]").forEach(card => {
    card.addEventListener("click", () => openLightbox(Number(card.dataset.lbIdx)));
  });
}

let LIGHTBOX_ZOOM = null;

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

function initMobileHistory() {
  if (MOBILE_HISTORY_READY || !window.history?.replaceState) return;
  MOBILE_HISTORY_READY = true;
  try {
    history.replaceState({ ssgView: "base" }, "");
    history.pushState({ ssgView: "main", tab: LAST_MAIN_TAB }, "");
  } catch (_) {}
  window.addEventListener("popstate", handleMobilePopstate);
}

function pushMobileHistoryState(stateObj) {
  if (!window.history?.pushState) return;
  if (history.state?.ssgView === stateObj.ssgView) return;
  try {
    history.pushState(stateObj, "");
  } catch (_) {}
}

function stepBackMobileHistory(expectedView, replaceTabAfterBack = null) {
  if (!window.history?.back) return;
  if (history.state?.ssgView === expectedView) {
    MOBILE_POPSTATE_SKIP += 1;
    if (replaceTabAfterBack) MOBILE_PENDING_REPLACE_TAB = replaceTabAfterBack;
    history.back();
  }
}

function handleMobilePopstate(evt) {
  if (MOBILE_POPSTATE_SKIP > 0) {
    MOBILE_POPSTATE_SKIP -= 1;
    if (MOBILE_PENDING_REPLACE_TAB) {
      const targetTab = MOBILE_PENDING_REPLACE_TAB;
      MOBILE_PENDING_REPLACE_TAB = null;
      try {
        history.replaceState({ ssgView: "main", tab: targetTab }, "");
      } catch (_) {}
    }
    return;
  }
  const st = evt.state || {};
  const view = st.ssgView || "base";
  const reportModal = document.getElementById("reportModal");
  const lbModal = document.getElementById("lightboxModal");
  const docsDrawer = document.getElementById("mobileDocsDrawer");

  if (docsDrawer && !docsDrawer.hidden && view !== "docs") {
    closeMobileDocsDrawer({ fromHistory: true });
  }

  if (view === "lightbox") {
    if (ACTIVE_TREE_MODAL) closeMobileTreeExplorer({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeCurrentReport({ fromHistory: true });
    return;
  }
  if (view === "gallery") {
    if (ACTIVE_TREE_MODAL) closeMobileTreeExplorer({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeCurrentReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
    if (ACTIVE_TAB !== "gallery") switchTab("gallery", { fromHistory: true });
    return;
  }
  if (view === "main") {
    if (ACTIVE_TREE_MODAL) closeMobileTreeExplorer({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeCurrentReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
    const targetTab = (st.tab && st.tab !== "gallery") ? st.tab : (LAST_MAIN_TAB || "omnibus");
    if (ACTIVE_TAB !== targetTab) switchTab(targetTab, { fromHistory: true });
    return;
  }
  if (ACTIVE_TREE_MODAL) closeMobileTreeExplorer({ fromHistory: true });
  if (reportModal && !reportModal.hidden) closeCurrentReport({ fromHistory: true });
  if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
  const fallbackTab = LAST_MAIN_TAB || "omnibus";
  if (ACTIVE_TAB !== fallbackTab) switchTab(fallbackTab, { fromHistory: true });
  try {
    history.pushState({ ssgView: "main", tab: fallbackTab }, "");
  } catch (_) {}
}

function openLightbox(idx) {
  if (!LIGHTBOX_LIST.length) return;
  LIGHTBOX_IDX = ((idx % LIGHTBOX_LIST.length) + LIGHTBOX_LIST.length) % LIGHTBOX_LIST.length;
  const item = LIGHTBOX_LIST[LIGHTBOX_IDX];
  const modal = document.getElementById("lightboxModal");
  const wasHidden = modal.hidden;
  LIGHTBOX_ZOOM?.reset(false);
  document.getElementById("lbFilename").textContent = item.filename;
  document.getElementById("lbSubfolder").textContent = item.subfolder || "mobile";
  document.getElementById("lbImage").src = item.image_url;
  const repBtn = document.getElementById("lbReportBtn");
  repBtn.hidden = !item.has_report;
  modal.hidden = false;
  if (wasHidden) pushMobileHistoryState({ ssgView: "lightbox" });
}

function closeLightbox({ fromHistory = false } = {}) {
  const modal = document.getElementById("lightboxModal");
  const repModal = document.getElementById("reportModal");
  if (repModal && !repModal.hidden) repModal.hidden = true;
  LIGHTBOX_ZOOM?.reset(false);
  if (modal) modal.hidden = true;
  if (!fromHistory) stepBackMobileHistory("lightbox");
}

async function openCurrentReport() {
  const item = LIGHTBOX_LIST[LIGHTBOX_IDX];
  if (!item || !item.has_report) return;
  try {
    const res = await fetch(item.report_url, { cache: "no-store" });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
    const repModal = document.getElementById("reportModal");
    const wasHidden = repModal.hidden;
    document.getElementById("reportTitle").textContent = json.filename || "Executive Report";
    document.getElementById("reportContent").textContent = json.report || "";
    repModal.hidden = false;
    if (wasHidden) pushMobileHistoryState({ ssgView: "report" });
  } catch (err) {
    showToast(`Report error: ${err.message}`, true);
  }
}

function closeCurrentReport({ fromHistory = false } = {}) {
  const repModal = document.getElementById("reportModal");
  if (repModal) repModal.hidden = true;
  if (!fromHistory) stepBackMobileHistory("report");
}

function openMobileDocsDrawer() {
  const drawer = document.getElementById("mobileDocsDrawer");
  if (!drawer) return;
  const wasHidden = drawer.hidden;
  drawer.hidden = false;
  mountMobileDocsViewer(drawer, {
    standalone: false,
    onClose: () => closeMobileDocsDrawer(),
  });
  if (wasHidden) pushMobileHistoryState({ ssgView: "docs" });
}

function closeMobileDocsDrawer({ fromHistory = false } = {}) {
  const drawer = document.getElementById("mobileDocsDrawer");
  if (drawer) {
    drawer.hidden = true;
    drawer.innerHTML = "";
  }
  if (!fromHistory) stepBackMobileHistory("docs");
}

function closeMobileTreeExplorer({ fromHistory = false } = {}) {
  if (!ACTIVE_TREE_MODAL) return;
  const active = ACTIVE_TREE_MODAL;
  ACTIVE_TREE_MODAL = null;
  if (active.onKeydown) window.removeEventListener("keydown", active.onKeydown);
  if (active.el?.parentNode) active.el.parentNode.removeChild(active.el);
  if (!fromHistory) stepBackMobileHistory("tree");
}

function buildMobileTreeData(items) {
  const treeRoot = {};
  (Array.isArray(items) ? items : []).forEach((rawPath) => {
    const normalized = normalizeTreePath(rawPath);
    if (!normalized || normalized === "None") return;
    const parts = normalized.split("/").filter(Boolean);
    if (!parts.length) return;
    let curr = treeRoot;
    for (let i = 0; i < parts.length - 1; i++) {
      const folder = parts[i];
      curr[folder] = curr[folder] || { _files: [] };
      curr = curr[folder];
    }
    curr._files = curr._files || [];
    curr._files.push({ name: parts[parts.length - 1], fullPath: normalized });
  });
  return treeRoot;
}

function resolveScopedTreeBranch(root, scopePath) {
  if (!scopePath) return { node: root, prefix: "" };
  const segments = scopePath.split("/").filter(Boolean);
  let curr = root;
  for (const seg of segments) {
    if (!curr[seg]) return { node: null, prefix: scopePath };
    curr = curr[seg];
  }
  return { node: curr, prefix: scopePath.endsWith("/") ? scopePath : `${scopePath}/` };
}

function buildTreeFileRow({ file, normalizedSelected, highlightCheck, warningCheck, onPick }) {
  const fileRow = document.createElement("div");
  fileRow.className = "ssg-tree-file";

  const isSelected = Boolean(normalizedSelected && file.fullPath === normalizedSelected);
  const warningInfo = warningCheck ? warningCheck(file.fullPath, file.name) : null;
  const hasWarning = Boolean(warningInfo && (warningInfo.badge || warningInfo.reason));
  const isMatch = (!hasWarning && highlightCheck) ? Boolean(highlightCheck(file.name, file.fullPath)) : false;

  if (isSelected) fileRow.classList.add("is-selected");
  if (hasWarning) fileRow.classList.add("is-warn");
  else if (isMatch) fileRow.classList.add("is-match");

  const left = document.createElement("div");
  left.className = "ssg-tree-file-left";

  const iconSpan = document.createElement("span");
  iconSpan.className = "ssg-tree-file-icon";
  iconSpan.textContent = hasWarning ? "⚠" : "📄";

  const info = document.createElement("div");
  info.className = "ssg-tree-file-info";

  const nameSpan = document.createElement("span");
  nameSpan.className = "ssg-tree-file-name";
  nameSpan.textContent = file.name;
  info.appendChild(nameSpan);

  if (hasWarning && warningInfo.reason) {
    const reasonSpan = document.createElement("span");
    reasonSpan.className = "ssg-tree-file-reason";
    reasonSpan.textContent = warningInfo.reason;
    info.appendChild(reasonSpan);
  }

  left.appendChild(iconSpan);
  left.appendChild(info);
  fileRow.appendChild(left);

  if (hasWarning) {
    const warnBadge = document.createElement("span");
    warnBadge.className = "ssg-tree-badge is-warn";
    warnBadge.textContent = `⚠ ${warningInfo.badge || "WARN"}`;
    fileRow.appendChild(warnBadge);
  } else if (isMatch) {
    const matchBadge = document.createElement("span");
    matchBadge.className = "ssg-tree-badge is-match";
    matchBadge.textContent = "MATCH";
    fileRow.appendChild(matchBadge);
  }

  fileRow.addEventListener("click", () => onPick(file.fullPath));
  return { row: fileRow, isSelected };
}

function renderMobileTreeBranch(container, branchObj, pathAcc, depth, ctx) {
  const { isFiltering, lowerFilter, selectedAncestors, normalizedSelected, highlightCheck, warningCheck, onFocusFolder, onPick } = ctx;
  const folders = Object.keys(branchObj)
    .filter((k) => k !== "_files")
    .sort((a, b) => {
      const aInc = a === INCOMPATIBLE_LORA_FOLDER ? 1 : 0;
      const bInc = b === INCOMPATIBLE_LORA_FOLDER ? 1 : 0;
      if (aInc !== bInc) return aInc - bInc;
      return a.localeCompare(b, undefined, { sensitivity: "base" });
    });
  let hasVisibleDescendant = false;

  folders.forEach((folder) => {
    const folderFullPath = `${pathAcc}${folder}/`;
    const folderWrap = document.createElement("div");
    const row = document.createElement("div");
    row.className = "ssg-tree-folder";

    let isOpen = isFiltering;

    const left = document.createElement("div");
    left.className = "ssg-tree-folder-left";

    const caret = document.createElement("span");
    caret.className = "ssg-tree-caret";
    caret.textContent = isOpen ? "▼" : "▶";

    const icon = document.createElement("span");
    icon.textContent = "📁";

    const nameEl = document.createElement("span");
    nameEl.className = "ssg-tree-folder-name";
    nameEl.textContent = folder;

    left.append(caret, icon, nameEl);

    const focusBtn = document.createElement("button");
    focusBtn.type = "button";
    focusBtn.className = "ssg-tree-focus-btn";
    focusBtn.textContent = "Focus";
    focusBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      onFocusFolder(folderFullPath);
    });

    row.append(left, focusBtn);

    const childrenWrap = document.createElement("div");
    childrenWrap.className = `ssg-tree-children${isOpen ? " open" : ""}`;

    row.addEventListener("click", (e) => {
      e.stopPropagation();
      isOpen = !isOpen;
      childrenWrap.classList.toggle("open", isOpen);
      caret.textContent = isOpen ? "▼" : "▶";
    });

    folderWrap.append(row, childrenWrap);
    const childMatched = renderMobileTreeBranch(childrenWrap, branchObj[folder], folderFullPath, depth + 1, ctx);
    if (childMatched || !isFiltering) {
      container.appendChild(folderWrap);
      hasVisibleDescendant = true;
    }
  });

  const files = Array.isArray(branchObj._files)
    ? [...branchObj._files].sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" }))
    : [];

  files.forEach((file) => {
    if (isFiltering && !file.fullPath.toLowerCase().includes(lowerFilter)) return;
    hasVisibleDescendant = true;
    const { row, isSelected } = buildTreeFileRow({
      file,
      normalizedSelected,
      highlightCheck,
      warningCheck,
      onPick,
    });
    if (isSelected) ctx.selectedRowEl = row;
    container.appendChild(row);
  });

  return hasVisibleDescendant;
}

function openMobileTreeExplorer({
  title = "Select File",
  tagLabel = "TREE",
  items = [],
  selectedValue = "None",
  onSelect = () => {},
  highlightCheck = null,
  warningCheck = null,
} = {}) {
  if (ACTIVE_TREE_MODAL) closeMobileTreeExplorer({ fromHistory: true });

  const normalizedSelected = normalizeTreePath(selectedValue);
  const selectedAncestors = new Set();
  if (normalizedSelected && normalizedSelected !== "None") {
    const segs = normalizedSelected.split("/").filter(Boolean);
    let acc = "";
    for (let i = 0; i < segs.length - 1; i++) {
      acc += `${segs[i]}/`;
      selectedAncestors.add(acc);
    }
  }

  const treeRoot = buildMobileTreeData(items);
  const modal = document.createElement("div");
  modal.className = "ssg-tree-modal";
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  modal.innerHTML = `
    <div class="ssg-tree-head">
      <div class="ssg-tree-title-wrap">
        <span class="ssg-tree-title">${esc(title)}</span>
        <span class="ssg-pill ssg-pill-cyan">${esc(tagLabel)}</span>
      </div>
      <button type="button" class="ssg-tree-close" aria-label="Close">✕</button>
    </div>
    <div class="ssg-tree-controls">
      <div class="ssg-tree-scope-bar"></div>
      <input type="text" class="ssg-tree-search" placeholder="Filter by filename or child path..." autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
    </div>
    <div class="ssg-tree-body"></div>
  `;

  const closeBtn = modal.querySelector(".ssg-tree-close");
  const scopeBar = modal.querySelector(".ssg-tree-scope-bar");
  const searchInput = modal.querySelector(".ssg-tree-search");
  const bodyEl = modal.querySelector(".ssg-tree-body");
  let currentScopePath = "";

  function updateScopeBar() {
    scopeBar.innerHTML = "";
    const lbl = document.createElement("span");
    lbl.className = "ssg-tree-scope-lbl";
    lbl.textContent = "Search Scope:";
    scopeBar.appendChild(lbl);

    const pill = document.createElement("span");
    pill.className = "ssg-tree-scope-pill";
    const txt = document.createElement("span");
    txt.className = "ssg-tree-scope-path";
    txt.textContent = currentScopePath ? `/${currentScopePath}` : "All Folders (Root)";
    pill.appendChild(txt);

    if (currentScopePath) {
      const clearBtn = document.createElement("button");
      clearBtn.type = "button";
      clearBtn.className = "ssg-tree-scope-clear";
      clearBtn.textContent = "×";
      clearBtn.setAttribute("aria-label", "Reset folder scope");
      clearBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        currentScopePath = "";
        updateScopeBar();
        renderTree(searchInput.value);
      });
      pill.appendChild(clearBtn);
    }
    scopeBar.appendChild(pill);
  }

  function pickPath(chosenPath) {
    closeMobileTreeExplorer();
    onSelect(chosenPath);
  }

  function renderTree(filterText = "") {
    bodyEl.innerHTML = "";
    const lowerFilter = String(filterText || "").toLowerCase().trim();
    const isFiltering = lowerFilter.length > 0;

    const noneRow = document.createElement("div");
    noneRow.className = `ssg-tree-file${(!normalizedSelected || normalizedSelected === "None") ? " is-selected" : ""}`;
    noneRow.innerHTML = `<span class="ssg-tree-file-left"><span class="ssg-tree-file-icon">○</span><span class="ssg-tree-file-info"><span class="ssg-tree-file-name">[None / Clear Slot]</span></span></span>`;
    noneRow.addEventListener("click", () => pickPath("None"));
    bodyEl.appendChild(noneRow);

    const { node: activeBranch, prefix: activePrefix } = resolveScopedTreeBranch(treeRoot, currentScopePath);
    if (!activeBranch) {
      const emptyEl = document.createElement("div");
      emptyEl.className = "ssg-empty";
      emptyEl.textContent = `No items found under '/${currentScopePath}'.`;
      bodyEl.appendChild(emptyEl);
      return;
    }

    const ctx = {
      isFiltering,
      lowerFilter,
      selectedAncestors,
      normalizedSelected,
      highlightCheck,
      warningCheck,
      selectedRowEl: null,
      onFocusFolder: (folderFullPath) => {
        currentScopePath = folderFullPath;
        updateScopeBar();
        renderTree(searchInput.value);
      },
      onPick: pickPath,
    };

    const hadMatches = renderMobileTreeBranch(bodyEl, activeBranch, activePrefix, 0, ctx);
    if (!hadMatches && isFiltering) {
      const emptyEl = document.createElement("div");
      emptyEl.className = "ssg-empty";
      emptyEl.textContent = `No matches for "${filterText}".`;
      bodyEl.appendChild(emptyEl);
    } else if (!isFiltering && ctx.selectedRowEl && typeof ctx.selectedRowEl.scrollIntoView === "function") {
      ctx.selectedRowEl.scrollIntoView({ block: "nearest" });
    }
  }

  closeBtn.addEventListener("click", () => closeMobileTreeExplorer());
  searchInput.addEventListener("input", (e) => renderTree(e.target.value));
  const onKeydown = (e) => { if (e.key === "Escape") closeMobileTreeExplorer(); };
  window.addEventListener("keydown", onKeydown);

  ACTIVE_TREE_MODAL = { el: modal, onKeydown };
  document.body.appendChild(modal);
  pushMobileHistoryState({ ssgView: "tree" });

  updateScopeBar();
  renderTree();
}

function renderPanel(tabKey) {
  const el = document.getElementById(`panel-${tabKey}`);
  if (!el || !BOOT) return;
  if (tabKey === "omnibus") renderOmnibus(el);
  else if (tabKey === "lora") renderLora(el);
  else if (tabKey === "lip_service") renderLipService(el);
  else if (tabKey === "hold_my_beer") renderHoldMyBeer(el);
  else if (tabKey === "catfishin") renderCatfishin(el);
  else if (tabKey === "spit_shine") renderSpitShine(el);
  else if (tabKey === "money_shot") renderMoneyShot(el);
  else if (tabKey === "gallery") renderGallery(el);
}

function renderAllPanels() {
  ["omnibus", "lora", "lip_service", "hold_my_beer", "catfishin", "spit_shine", "money_shot", "gallery"].forEach(renderPanel);
}

function switchTab(tabKey, { fromHistory = false } = {}) {
  const prevTab = ACTIVE_TAB;
  ACTIVE_TAB = tabKey;
  if (tabKey !== "gallery") LAST_MAIN_TAB = tabKey;
  document.querySelectorAll(".ssg-tab").forEach(t => t.classList.toggle("active", t.dataset.tab === tabKey));
  document.querySelectorAll(".ssg-panel").forEach(p => { p.hidden = p.dataset.panel !== tabKey; });
  if (!fromHistory) {
    if (tabKey === "gallery" && prevTab !== "gallery") {
      pushMobileHistoryState({ ssgView: "gallery", prevTab: LAST_MAIN_TAB });
    } else if (tabKey !== "gallery" && prevTab === "gallery") {
      stepBackMobileHistory("gallery", tabKey);
    } else if (tabKey !== "gallery" && history.state?.ssgView === "main") {
      try {
        history.replaceState({ ssgView: "main", tab: tabKey }, "");
      } catch (_) {}
    }
  }
  if (tabKey === "gallery") refreshGallery();
  else renderPanel(tabKey);
}
function enrichLoraRow(row, isRegional = false) {
  const meta = (BOOT?.loras || []).find(l => l.name === row.name) || {};
  const anchor = meta.primary_anchor || null;
  return {
    id: `mob_${isRegional ? "reg" : "std"}_${Math.random().toString(36).slice(2, 7)}`,
    name: row.name,
    file: row.name,
    enabled: Boolean(row.enabled),
    model_weight: Number(row.model_weight ?? 1.0),
    clip_weight: Number(row.clip_weight ?? 1.0),
    classification: isRegional ? "Subject/Character" : (meta.classification || row.classification || "Style/Aesthetic"),
    primary_anchor: anchor,
    triggers: meta.triggers || [],
    selected_triggers: anchor ? [anchor] : [],
    provenance: meta.provenance || { gender: "unknown", cast: NoneIfNull(null), is_multi: false },
    context_buckets: meta.context_buckets || { attire: [], scene: [], optics: [] },
  };
}

function NoneIfNull(v) { return v === undefined ? null : v; }

function buildHeadlessPromptGraph(runSeed) {
  const omni = STATE.omnibus;
  const lora = STATE.lora;
  const lip = STATE.lip_service;
  const hmb = STATE.hold_my_beer;
  const cat = STATE.catfishin;
  const spit = STATE.spit_shine;
  const ms = STATE.money_shot;

  // 1. Model Omnibus
  const omniDeck = Object.assign({}, omni.loaded_bank_payload || {}, {
    bus_lane: LANE_ID,
    target_model: omni.family_key || "AUTO",
  });

  // 2. LoRA Toolbox
  const loraBankBase = lora.loaded_bank_payload || {};
  const loraDeck = Object.assign({}, loraBankBase, {
    bus_lane: LANE_ID,
    active_slot: "A",
    master_strength: Number(loraBankBase.master_strength ?? 1.0),
    slots: {
      A: {
        global_loras: lora.global_loras.filter(r => r.name && r.name !== "None").slice(0, 5).map(r => enrichLoraRow(r, false)),
        regional_loras: lora.regional_loras.filter(r => r.name && r.name !== "None").slice(0, 4).map(r => enrichLoraRow(r, true)),
        detailer_loras: lora.detailer_loras.filter(r => r.name && r.name !== "None").slice(0, 3).map(r => enrichLoraRow(r, false)),
      },
    },
  });

  // 3. Lip Service
  syncGeneratorRegionalLock({ notify: false });
  const lipBankCur = (lip.loaded_bank_payload?.current && typeof lip.loaded_bank_payload.current === "object")
    ? JSON.parse(JSON.stringify(lip.loaded_bank_payload.current))
    : JSON.parse(JSON.stringify(lip.loaded_bank_payload || {}));
  const framingCards = BOOT?.lip_service?.framing_ratios || [];
  const chosenFrameCard = !lip.generator_armed ? framingCards.find(c => c.card_id === lip.framing_ratio) : null;
  const selections = [];
  const lockedSections = [];
  const existingChip = lipBankCur.chip_state || {};
  const existingGen = lipBankCur.generator_state || {};
  const existingReg = lipBankCur.regional_state || {};
  const customizedArmedPools = new Set(Array.isArray(existingChip.customized_armed_pools) ? existingChip.customized_armed_pools : []);
  let armedMediumPool = Array.isArray(existingChip.armed_medium_pool) ? [...existingChip.armed_medium_pool] : [];
  let idleSelectedMedium = lip.base_medium && lip.base_medium !== "None" ? lip.base_medium : null;

  if (lip.generator_armed) {
    const allMediumIds = getLipBaseMediumOptions().map(c => c.card_id);
    const chosenPool = getArmedMediumPool();
    armedMediumPool = chosenPool;
    if (chosenPool.length === allMediumIds.length) {
      customizedArmedPools.delete("base_mediums");
    } else {
      customizedArmedPools.add("base_mediums");
    }
    idleSelectedMedium = null;
  } else {
    if (lip.framing_ratio && lip.framing_ratio !== "None") {
      selections.push({ card_id: lip.framing_ratio, target_box: 0, locked: true, manual: true });
    }
    if (lip.shot_framing && lip.shot_framing !== "shot_auto" && lip.shot_framing !== "None") {
      selections.push({ card_id: lip.shot_framing, target_box: 0, locked: true, manual: true });
    }
    if (lip.vantage && lip.vantage !== "None") {
      selections.push({ card_id: lip.vantage, target_box: 0, locked: true, manual: true });
    }
    if (lip.lens_aperture && lip.lens_aperture !== "lens_none" && lip.lens_aperture !== "None") {
      selections.push({ card_id: lip.lens_aperture, target_box: 0, locked: true, manual: true });
    }
  }

  const activeRegionalLoras = (loraDeck?.slots?.A?.regional_loras || []).filter(
    r => r && r.enabled !== false && r.name && r.name !== "None"
  );
  const armedNoExplicitFraming = Boolean(lip.generator_armed);
  const resolvedRegionalAspect = chosenFrameCard?.aspect_ratio
    || (armedNoExplicitFraming ? (activeRegionalLoras.length >= 3 ? "16:9" : "1:1") : (existingReg.aspect_ratio || "1:1"));

  const lipCurrent = Object.assign({}, lipBankCur, {
    positive_text: lip.positive_prompt,
    negative_text: lip.negative_prompt,
    auto_quality: Boolean(lip.auto_quality),
    shot_framing: !lip.generator_armed && lip.shot_framing && lip.shot_framing !== "shot_auto" ? lip.shot_framing : "Auto / None",
    lens_aperture: !lip.generator_armed && lip.lens_aperture && lip.lens_aperture !== "lens_none" ? lip.lens_aperture : "None",
    symbiosis_active: lip.generator_armed ? true : Boolean(lipBankCur.symbiosis_active),
    content_rating: lip.content_rating,
    cast_pairing: lip.cast_pairing,
    chip_state: Object.assign({}, existingChip, {
      selections,
      idle_selected_medium: idleSelectedMedium,
      armed_medium_pool: armedMediumPool,
      customized_armed_pools: Array.from(customizedArmedPools),
      generator_armed: Boolean(lip.generator_armed),
      symbiosis_active: lip.generator_armed ? true : Boolean(existingChip.symbiosis_active),
      content_rating: lip.content_rating,
      cast_pairing: lip.cast_pairing,
    }),
    generator_state: Object.assign({}, existingGen, {
      is_armed: Boolean(lip.generator_armed),
      mode: lip.harmony_mode ? "harmony" : "chaos",
      harmony_mode: Boolean(lip.harmony_mode),
      locked_sections: lockedSections,
    }),
    regional_state: Object.assign({}, existingReg, {
      aspect_ratio: resolvedRegionalAspect,
    }),
  });
  const lipDeck = { bus_lane: LANE_ID, upstream_family: omni.family_key || "sdxl_base", current: lipCurrent };

  return assembleDownstreamNodes(runSeed, omni, omniDeck, loraDeck, lip, lipDeck, hmb, cat, spit, ms);
}
function resolveMobileLandscapeFallback(familyKey) {
  const nativeList = BOOT?.matrix_specs?.[familyKey]?.native_resolutions || [];
  const wideBuckets = [];
  for (const entry of nativeList) {
    const m = String(entry || "").match(/(\d+)\s*[xX]\s*(\d+)/);
    if (!m) continue;
    const bw = Number(m[1]), bh = Number(m[2]);
    if (bw > bh && bw >= 256 && bh >= 256) {
      wideBuckets.push({ bw, bh, ar: bw / bh });
    }
  }
  if (wideBuckets.length > 0) {
    const targetAr = 16 / 9;
    wideBuckets.sort((a, b) => Math.abs(a.ar - targetAr) - Math.abs(b.ar - targetAr));
    return { width: wideBuckets[0].bw, height: wideBuckets[0].bh };
  }
  return { width: 1344, height: 768 };
}

function resolveInstalledEyeDetector(bootData) {
  const catDefEye = bootData?.module_defaults?.catfishin?.detailers?.eyes?.model || "";
  const explicitEyeList = Array.isArray(bootData?.catfishin_eye_models)
    ? bootData.catfishin_eye_models.filter(m => m && m !== "None")
    : null;
  const faceList = Array.isArray(bootData?.catfishin_face_models)
    ? bootData.catfishin_face_models.filter(m => m && m !== "None")
    : [];
  const eyeCandidates = explicitEyeList !== null
    ? explicitEyeList
    : faceList.filter(m => /eye/i.test(String(m)));

  const findMatch = (target) => {
    if (!target) return null;
    const low = String(target).toLowerCase();
    return eyeCandidates.find(m => String(m).toLowerCase() === low) || null;
  };

  if (eyeCandidates.length > 0) {
    return (
      findMatch(catDefEye) ||
      findMatch("Anzhc Eyes -seg-hd.pt") ||
      findMatch("anzhc-eyes-seg.pt") ||
      eyeCandidates[0]
    );
  }
  return catDefEye || "Anzhc Eyes -seg-hd.pt";
}
function assembleDownstreamNodes(runSeed, omni, omniDeck, loraDeck, lip, lipDeck, hmb, cat, spit, ms) {
  const modDefs = BOOT?.module_defaults || {};

  // 4. Hold My Beer (Locked to AUTO res, batch_size=1, architecture-matched hires, Tiled VAE ON)
  const hmbBase = Object.assign({}, modDefs.hold_my_beer || {}, hmb.loaded_bank_payload || {});
  const armedNoExplicitFraming = Boolean(lip.generator_armed);
  const activeRegionalLoras = (loraDeck?.slots?.A?.regional_loras || []).filter(
    r => r && r.enabled !== false && r.name && r.name !== "None"
  );
  const explicitCastNum = Number(lipDeck?.current?.generator_state?.cast_size);
  const expectsWideCast = activeRegionalLoras.length >= 3 || (Number.isFinite(explicitCastNum) && explicitCastNum >= 3);
  const familyKey = omni.family_key || "sdxl_base";
  const familyKeyLow = String(familyKey).trim().toLowerCase();
  const hmbSpec = BOOT?.matrix_specs?.[familyKey] || BOOT?.matrix_specs?.[familyKeyLow] || null;
  const UNET_FAMILY_KEYS = new Set([
    "sd15", "sd2", "sdxl_base", "sdxl_turbo", "sdxl_lightning",
    "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie",
    "kolors", "animatediff_sd15", "animatediff_sdxl",
  ]);
  const UNET_PREFIXES = ["sd15", "sd2", "sdxl", "pony", "illustrious", "noob", "kolors", "animatediff_sd"];
  const isUnetArch = UNET_FAMILY_KEYS.has(familyKeyLow)
    || UNET_PREFIXES.some(p => familyKeyLow.startsWith(p))
    || (!familyKeyLow && hmbSpec
      ? Number(hmbSpec.latent_channels || 4) === 4 && (hmbSpec.flowmatch_shift === null || hmbSpec.flowmatch_shift === undefined)
      : !familyKeyLow);
  const isNativeHiresDit = familyKeyLow.startsWith("krea2")
    || (!Boolean(hmbSpec?.is_video) && !isUnetArch && Number(hmbSpec?.latent_channels || 4) >= 16);
  const hiresScale = (isUnetArch && !isNativeHiresDit) ? "1.5x" : "OFF";
  const lipRegBoxes = lipDeck?.current?.regional_state?.boxes;
  const isRegional = Boolean(
    activeRegionalLoras.length >= 2
    || (Array.isArray(lipRegBoxes) && lipRegBoxes.filter(b => b && b.enabled !== false).length >= 2)
  );

  const hmbDeck = Object.assign({}, hmbBase, {
    bus_lane: LANE_ID,
    target_model: familyKey,
    is_regional: isRegional,
    topology_state: "AUTO",
    latent_mode: "AUTO",
    tiled_vae: true,
    use_tiled_vae: true,
    tile_size: Number(hmbBase.tile_size || 512),
    vae_tile_size: Number(hmbBase.vae_tile_size || 512),
    v8_routing_mode: "AUTO",
    segmentation_mode: "AUTO",
    enable_seam_blend: true,
    blend_denoise: 0.28,
    hires_scale: hiresScale,
  });
  if (hiresScale !== "OFF") {
    hmbDeck.hires_denoise = 0.35;
    hmbDeck.hires_steps = Math.max(10, Math.round(Number(hmb.steps || 25) * 0.50));
  }
  let fallbackW = 1024;
  let fallbackH = 1024;
  if (armedNoExplicitFraming) {
    delete hmbDeck.resolution_preset;
    delete hmbDeck.width;
    delete hmbDeck.height;
    hmbDeck.aspect_intent = expectsWideCast ? "16:9" : "landscape";
    hmbDeck.landscape_guardrail_3plus = true;
    const landDim = resolveMobileLandscapeFallback(omni.family_key || "sdxl_base");
    fallbackW = landDim.width;
    fallbackH = landDim.height;
  } else if (lip.framing_ratio && lip.framing_ratio !== "None") {
    const explicitAspect = lipDeck?.current?.regional_state?.aspect_ratio;
    if (explicitAspect) hmbDeck.aspect_intent = explicitAspect;
  }
  if (hmb.flowmatch_shift !== null && hmb.flowmatch_shift !== undefined && hmbDeck.flowmatch_shift === undefined) {
    hmbDeck.flowmatch_shift = Number(hmb.flowmatch_shift);
    hmbDeck.flowmatch_shift_enabled = Boolean(hmb.flowmatch_shift_enabled);
  }
  if (hmb.embedded_guidance !== null && hmb.embedded_guidance !== undefined && hmbDeck.embedded_guidance === undefined) {
    hmbDeck.embedded_guidance = Number(hmb.embedded_guidance);
    hmbDeck.embedded_guidance_enabled = Boolean(hmb.embedded_guidance_enabled);
  }

  // 5. Catfishin' (Locked geometry; Eyes locked to "both" when ON)
  const catBank = cat.loaded_bank_payload || {};
  const catDefDet = modDefs.catfishin?.detailers || {};
  const bankExt = catBank.extremity_repair || {};
  const installedEyePool = Array.isArray(BOOT?.catfishin_eye_models)
    ? BOOT.catfishin_eye_models.filter(m => m && m !== "None")
    : (BOOT?.catfishin_face_models || []).filter(m => m && m !== "None" && /eye/i.test(String(m)));
  const installedEyeLowSet = new Set(installedEyePool.map(m => String(m).toLowerCase()));
  const extremityRepair = {};
  for (const [passKey, factoryDef] of Object.entries(CATFISH_PASS_DEFAULTS)) {
    const merged = Object.assign({}, factoryDef, catDefDet[passKey] || {}, bankExt[passKey] || {});
    merged.enabled = Boolean(cat.passes[passKey]);
    if (passKey === "eyes") {
      if (cat.eye_model) {
        const curModelLow = String(merged.model || "").toLowerCase();
        if (!curModelLow || (installedEyeLowSet.size > 0 && !installedEyeLowSet.has(curModelLow))) {
          merged.model = cat.eye_model;
        }
      }
      merged.eye_mode = merged.enabled ? "both" : "off";
      merged.eye_target = merged.enabled ? "both" : "off";
    }
    extremityRepair[passKey] = merged;
  }
  const catSalon = Object.assign({}, catBank, {
    bus_lane: LANE_ID,
    extremity_repair: extremityRepair,
  });

  // 6. Spit Shine (Locked finishing_stage="FINISH", tile defaults + Quick Chip + hidden darkroom/LUT)
  const spitDef = modDefs.spit_shine || {};
  const spitBank = spit.loaded_bank_payload || {};
  const chipObj = (BOOT?.spit_shine?.quick_chips || []).find(c => c.id === spit.active_chip);
  const spitDeck = Object.assign(
    { tile_size: Number(spitDef.tile_size || 512), tile_overlap: Number(spitDef.tile_overlap || 64), lut_name: "None" },
    chipObj?.patch || {},
    spitBank,
    spitBank.active_chip === spit.active_chip ? {} : (chipObj?.patch || {}),
    { bus_lane: LANE_ID, active_chip: spit.active_chip, bypass: false }
  );
  const spitLut = spitDeck.lut_name || "None";

  // 7. Money Shot (Locked save_mode="disk", subfolder="mobile/%date:yyyy-MM-dd%", filename_prefix)
  const msBank = ms.loaded_bank_payload || {};
  const msFormat = ms.format === "JPG" ? "JPEG" : ms.format;
  const msDeck = Object.assign({}, msBank, {
    bus_lane: LANE_ID,
    target_lane: LANE_ID,
    save_mode: "disk",
    subfolder: "mobile/%date:yyyy-MM-dd%",
    filename_prefix: "SSG_%model%_%date:yyyyMMdd_HHmmss%",
    format: msFormat,
    quality: Number(ms.quality),
    lossless_webp: Boolean(ms.lossless_webp),
    png_compression: Number(ms.png_compression),
    embed_metadata: Boolean(ms.embed_metadata),
    save_sidecar_txt: Boolean(ms.save_sidecar_txt),
  });
  return {
    "1": {
      class_type: "SSGModelOmnibus",
      inputs: {
        target_socket: TARGET_SOCKET,
        model_name: omni.model_name,
        clip_name1: omni.clip_name1 || "None",
        clip_name2: omni.clip_name2 || "None",
        clip_name3: omni.clip_name3 || "None",
        vae_name: omni.vae_name || "None",
        audio_vae_name: "None",
        deck_config: JSON.stringify(omniDeck),
      },
    },
    "2": {
      class_type: "SSGLoraToolbox",
      inputs: {
        target_socket: TARGET_SOCKET,
        deck_config: JSON.stringify(loraDeck),
        model: ["1", 0],
        clip: ["1", 1],
      },
    },
    "3": {
      class_type: "SSGLipService",
      inputs: {
        target_socket: TARGET_SOCKET,
        positive_prompt: lip.positive_prompt || "",
        negative_prompt: lip.negative_prompt || "",
        deck_config: JSON.stringify(lipDeck),
        auto_quality: Boolean(lip.auto_quality),
        seed: Number(runSeed),
        model: ["2", 0],
        clip: ["2", 1],
      },
    },
    "4": {
      class_type: "SSGHoldMyBeer",
      inputs: {
        target_socket: TARGET_SOCKET,
        hires_scale: hiresScale,
        latent_source: true,
        resolution_mode: true,
        resolution_preset: "Auto (Injected)",
        width: fallbackW,
        height: fallbackH,
        batch_size: 1,
        seed: Number(runSeed),
        steps: Number(hmb.steps),
        cfg: Number(hmb.cfg),
        sampler_name: hmb.sampler_name,
        scheduler: hmb.scheduler,
        denoise: Number(hmb.denoise),
        deck_config: JSON.stringify(hmbDeck),
        model: ["3", 0],
        positive: ["3", 1],
        negative: ["3", 2],
        clip: ["3", 3],
        vae: ["1", 2],
        seed_in: ["3", 4],
      },
    },
    "5": {
      class_type: "SSGCatfishin",
      inputs: {
        target_socket: TARGET_SOCKET,
        bypass: false,
        yolo_model: cat.yolo_model || "None",
        max_faces: 4,
        face_order: "largest_first",
        guide_size: 1024,
        bbox_crop_factor: 2.8,
        bbox_dilation: 8,
        feather: 8,
        steps: Number(cat.steps),
        cfg: Number(cat.cfg),
        denoise: Number(cat.denoise),
        sampler_name: cat.sampler_name,
        scheduler: cat.scheduler,
        seed: Number(runSeed),
        compiled_positive: "",
        compiled_negative: "",
        salon_config: JSON.stringify(catSalon),
        image: ["4", 0],
        model: ["3", 0],
        clip: ["3", 3],
        vae: ["1", 2],
        seed_in: ["3", 4],
      },
    },
    "6": {
      class_type: "SSGSpitShine",
      inputs: {
        target_socket: TARGET_SOCKET,
        image: ["5", 0],
        upscale_model_name: spit.upscale_model_name || "None",
        target_scale: spit.target_scale || "2K",
        finishing_stage: "FINISH",
        blend: Number(spit.blend),
        deck_config: JSON.stringify(spitDeck),
        lut_name: spitLut,
      },
    },
    "7": {
      class_type: "SSGMoneyShot",
      inputs: {
        target_socket: TARGET_SOCKET,
        deck_config: JSON.stringify(msDeck),
        image: ["6", 0],
      },
    },
  };
}
function setProgress(visible, label = "", pct = 0) {
  const wrap = document.getElementById("progressWrap");
  const lbl = document.getElementById("progressLabel");
  const pctEl = document.getElementById("progressPct");
  const fill = document.getElementById("progressFill");
  if (!wrap) return;
  wrap.hidden = !visible;
  if (visible) {
    if (lbl) lbl.textContent = label;
    const clamped = Math.max(0, Math.min(100, Math.round(pct)));
    if (pctEl) pctEl.textContent = `${clamped}%`;
    if (fill) fill.style.width = `${clamped}%`;
  }
}

function setMobileRunningVisual(running, remainingCount = ACTIVE_PROMPTS.size) {
  const genBtn = document.getElementById("generateBtn");
  if (!genBtn) return;
  const active = Boolean(running);
  genBtn.classList.toggle("is-running", active);
  const count = Math.max(0, Number(remainingCount || 0));
  if (active) {
    genBtn.textContent = count > 1 ? `Running (${count} left)` : "Running…";
  } else {
    genBtn.textContent = "Generate";
  }
}

async function submitQueueBatch() {
  if (!BOOT) return;
  const lockCheck = await checkOverseerVramLock(true);
  if (lockCheck?.locked) {
    showToast(`ComfyUI locked while Overseer holds ${lockCheck.model || "LLM"} in VRAM.`, true);
    return;
  }
  if (!STATE.omnibus.model_name || STATE.omnibus.model_name === "None") {
    showToast("Select a model in Omnibus first.", true);
    switchTab("omnibus");
    return;
  }
  const genBtn = document.getElementById("generateBtn");
  genBtn.disabled = true;
  let queued = 0;
  try {
    for (let i = 0; i < BATCH_COUNT; i++) {
      const useSeed = (BATCH_COUNT === 1 && STATE.lip_service.seed_locked)
        ? STATE.lip_service.seed
        : randomSeed();
      if (i === 0 && !STATE.lip_service.seed_locked) {
        STATE.lip_service.seed = useSeed;
      }
      const prompt = buildHeadlessPromptGraph(useSeed);
      const res = await fetch("/prompt", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt,
          client_id: CLIENT_ID,
          extra_data: { ssg_lane: LANE_ID, ssg_source: "mobile" },
        }),
      });
      const json = await res.json();
      if (res.status === 423 || json?.overseer_vram_lock?.locked) {
        if (json?.overseer_vram_lock) applyOverseerVramLock(json.overseer_vram_lock);
        else await checkOverseerVramLock(true);
        throw new Error(json.error?.message || json.error || "ComfyUI locked by SSG Overseer VRAM.");
      }
      if (!res.ok || json.error) {
        throw new Error(json.error?.message || json.error || `HTTP ${res.status}`);
      }
      if (json.prompt_id) ACTIVE_PROMPTS.add(json.prompt_id);
      queued += 1;
    }
    const rem = ACTIVE_PROMPTS.size || queued;
    setMobileRunningVisual(true, rem);
    setProgress(true, `Queued ${rem} job${rem > 1 ? "s" : ""}…`, 4);
    if (!MOBILE_WS || MOBILE_WS.readyState !== WebSocket.OPEN) startMobileQueuePoll();
    showToast(`Queued ${queued} render${queued > 1 ? "s" : ""} on Lane 98`);
    if (ACTIVE_TAB === "lip_service") renderPanel("lip_service");
  } catch (err) {
    if (ACTIVE_PROMPTS.size === 0) setMobileRunningVisual(false, 0);
    else setMobileRunningVisual(true, ACTIVE_PROMPTS.size);
    showToast(`Queue failed: ${err.message}`, true);
  } finally {
    genBtn.disabled = Boolean(OVERSEER_VRAM_LOCK.locked);
  }
}

async function cancelQueue() {
  try {
    if (ACTIVE_PROMPTS.size > 0) {
      try {
        await fetch("/queue", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ delete: Array.from(ACTIVE_PROMPTS) }),
        });
      } catch (_) {}
    }
    await fetch("/interrupt", { method: "POST" });
    ACTIVE_PROMPTS.clear();
    stopMobileQueuePoll();
    setMobileRunningVisual(false, 0);
    setProgress(false);
    showToast("Interrupt sent to ComfyUI");
  } catch (err) {
    showToast(`Cancel error: ${err.message}`, true);
  }
}

function isMobilePromptEntry(promptObj, extraData) {
  if (extraData && typeof extraData === "object") {
    if (extraData.ssg_lane === 98 || extraData.ssg_source === "mobile") return true;
  }
  if (!promptObj || typeof promptObj !== "object") return false;
  for (const node of Object.values(promptObj)) {
    if (!node || typeof node !== "object") continue;
    const inp = node.inputs || {};
    const sock = String(inp.target_socket || "").trim();
    if (sock === "Lane 98" || sock === "SSG_MOBILE_LANE_98") return true;
    for (const k of ["deck_config", "salon_config"]) {
      const raw = inp[k];
      if (typeof raw === "string" && (raw.replace(/\s+/g, "").includes('"bus_lane":98') || raw.includes("SSG_MOBILE_LANE_98"))) {
        return true;
      }
    }
  }
  return false;
}

async function fetchMobileQueueSnapshot() {
  try {
    const data = await fetchJsonEndpoint("/ssg/mobile/queue_status?scope=mobile", {
      timeoutMs: STARTUP_FETCH_TIMEOUT_MS,
      cache: "no-store",
    });
    if (data?.status === "success") {
      return {
        runningIds: Array.isArray(data.running_ids) ? data.running_ids : [],
        pendingIds: Array.isArray(data.pending_ids) ? data.pending_ids : [],
      };
    }
  } catch (_) {}
  try {
    const q = await fetchJsonEndpoint("/queue", {
      timeoutMs: STARTUP_FETCH_TIMEOUT_MS,
      cache: "no-store",
    });
    const extract = (list) => {
      const ids = [];
      for (const entry of (Array.isArray(list) ? list : [])) {
        if (!Array.isArray(entry) || entry.length < 3) continue;
        const pid = String(entry[1] || "");
        if (pid && isMobilePromptEntry(entry[2], entry[3])) ids.push(pid);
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

function stopMobileQueuePoll() {
  if (MOBILE_QUEUE_POLL_TIMER !== null) {
    clearInterval(MOBILE_QUEUE_POLL_TIMER);
    MOBILE_QUEUE_POLL_TIMER = null;
  }
}

function startMobileQueuePoll() {
  if (MOBILE_QUEUE_POLL_TIMER !== null || MOBILE_WS_PAUSED || document.hidden) return;
  MOBILE_QUEUE_POLL_TIMER = setInterval(() => {
    if (document.hidden || ACTIVE_PROMPTS.size === 0) {
      stopMobileQueuePoll();
      return;
    }
    syncMobileQueueStatus();
  }, 3000);
}

async function syncMobileQueueStatus() {
  if (MOBILE_QUEUE_SYNC_INFLIGHT) return;
  MOBILE_QUEUE_SYNC_INFLIGHT = true;
  try {
    const snap = await fetchMobileQueueSnapshot();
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
      refreshGallery();
    }

    if (total > 0) {
      setMobileRunningVisual(true, total);
      const wrap = document.getElementById("progressWrap");
      if (wrap && wrap.hidden) {
        const lbl = snap.runningIds.length > 0
          ? (total > 1 ? `Running Lane 98 · ${total} remaining…` : "Running Lane 98…")
          : `${total} job${total > 1 ? "s" : ""} queued on Lane 98…`;
        setProgress(true, lbl, snap.runningIds.length > 0 ? 12 : 4);
      }
      if (!MOBILE_WS || MOBILE_WS.readyState !== WebSocket.OPEN) startMobileQueuePoll();
      else stopMobileQueuePoll();
    } else {
      stopMobileQueuePoll();
      const genBtn = document.getElementById("generateBtn");
      if (prevIds.size > 0 || genBtn?.classList.contains("is-running")) {
        setMobileRunningVisual(false, 0);
        setProgress(false);
      }
    }
  } finally {
    MOBILE_QUEUE_SYNC_INFLIGHT = false;
  }
}

function pauseMobileWs() {
  MOBILE_WS_PAUSED = true;
  stopMobileQueuePoll();
  if (MOBILE_WS_TIMER !== null) {
    clearTimeout(MOBILE_WS_TIMER);
    MOBILE_WS_TIMER = null;
  }
  const ws = MOBILE_WS;
  MOBILE_WS = null;
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
    try { ws.close(1000, "page_hidden"); } catch (_) {}
  }
  const dot = document.getElementById("wsStatusDot");
  if (dot) dot.className = "ssg-status-dot";
}

function resumeMobileWs() {
  if (document.hidden) return;
  MOBILE_WS_PAUSED = false;
  const wsOpen = MOBILE_WS && (MOBILE_WS.readyState === WebSocket.OPEN || MOBILE_WS.readyState === WebSocket.CONNECTING);
  if (!wsOpen) {
    connectWebSocket();
  } else if (!mobileStudioHydrated && !mobileBootstrapInFlight) {
    bootstrapMobileStudio();
  }
  syncMobileQueueStatus();
  if (mobileStudioHydrated) refreshGallery();
}

function connectWebSocket() {
  if (MOBILE_WS_PAUSED || document.hidden) return;
  if (MOBILE_WS_TIMER !== null) {
    clearTimeout(MOBILE_WS_TIMER);
    MOBILE_WS_TIMER = null;
  }
  const prev = MOBILE_WS;
  MOBILE_WS = null;
  if (prev && (prev.readyState === WebSocket.OPEN || prev.readyState === WebSocket.CONNECTING)) {
    try { prev.close(1000, "reconnect"); } catch (_) {}
  }
  const dot = document.getElementById("wsStatusDot");
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws?clientId=${encodeURIComponent(CLIENT_ID)}`);
  MOBILE_WS = ws;

  ws.addEventListener("open", () => {
    if (ws !== MOBILE_WS) return;
    if (dot) dot.className = "ssg-status-dot online";
    stopMobileQueuePoll();
    syncMobileQueueStatus();
    if (!mobileStudioHydrated && !mobileBootstrapInFlight) {
      bootstrapMobileStudio();
    }
  });
  ws.addEventListener("close", () => {
    if (ws !== MOBILE_WS) return;
    MOBILE_WS = null;
    if (dot) dot.className = "ssg-status-dot error";
    if (!MOBILE_WS_PAUSED && !document.hidden) {
      if (ACTIVE_PROMPTS.size > 0) startMobileQueuePoll();
      MOBILE_WS_TIMER = setTimeout(connectWebSocket, 3000);
    }
  });
  ws.addEventListener("message", (evt) => {
    if (ws !== MOBILE_WS) return;
    if (typeof evt.data !== "string") return;
    let msg;
    try { msg = JSON.parse(evt.data); } catch (_) { return; }
    const { type, data } = msg || {};
    const pid = data?.prompt_id;

    if (type === "status") {
      if (ACTIVE_PROMPTS.size > 0 || document.getElementById("generateBtn")?.classList.contains("is-running")) {
        syncMobileQueueStatus();
      }
      return;
    }

    if (type === "executing") {
      if (pid && !ACTIVE_PROMPTS.has(pid)) return;
      if (data.node === null) {
        if (pid) ACTIVE_PROMPTS.delete(pid);
        playCompletionChime();
        refreshGallery();
        if (ACTIVE_PROMPTS.size === 0) {
          stopMobileQueuePoll();
          setMobileRunningVisual(false, 0);
          setProgress(false);
          showToast("Render complete!");
        } else {
          setMobileRunningVisual(true, ACTIVE_PROMPTS.size);
          setProgress(true, `${ACTIVE_PROMPTS.size} remaining in batch…`, 5);
        }
      } else {
        setMobileRunningVisual(true, ACTIVE_PROMPTS.size);
        const nodeLabel = NODE_LABELS[String(data.node)] || `Node ${data.node}`;
        const remTxt = ACTIVE_PROMPTS.size > 1 ? ` (${ACTIVE_PROMPTS.size} left)` : "";
        setProgress(true, `Running: ${nodeLabel}${remTxt}`, 12);
      }
    } else if (type === "progress") {
      if (pid && ACTIVE_PROMPTS.size > 0 && !ACTIVE_PROMPTS.has(pid)) return;
      const val = Number(data?.value || 0);
      const max = Math.max(1, Number(data?.max || 1));
      const pct = (val / max) * 100;
      const nodeLabel = NODE_LABELS[String(data?.node)] || "Sampling";
      const remTxt = ACTIVE_PROMPTS.size > 1 ? ` · ${ACTIVE_PROMPTS.size} left` : "";
      setProgress(true, `${nodeLabel} · Step ${val}/${max}${remTxt}`, pct);
    } else if (type === "execution_error") {
      if (pid) ACTIVE_PROMPTS.delete(pid);
      if (ACTIVE_PROMPTS.size === 0) {
        stopMobileQueuePoll();
        setMobileRunningVisual(false, 0);
        setProgress(false);
      } else {
        setMobileRunningVisual(true, ACTIVE_PROMPTS.size);
      }
      showToast(`Execution error: ${data?.exception_message || "Check ComfyUI console"}`, true);
    } else if (type === "execution_interrupted") {
      ACTIVE_PROMPTS.clear();
      stopMobileQueuePoll();
      setMobileRunningVisual(false, 0);
      setProgress(false);
      showToast("Execution cancelled");
    }
  });
}
function renderBootstrapBanner(state, message = "") {
  const loader = document.getElementById("bootstrapLoader");
  const sub = document.getElementById("activeModelSummary");
  const dot = document.getElementById("wsStatusDot");

  if (state === "ready") {
    if (loader) {
      loader.hidden = true;
      loader.innerHTML = "";
    }
    return;
  }

  if (state === "loading") {
    const text = message || "Connecting to ComfyUI SSG backend…";
    if (loader) {
      loader.hidden = false;
      loader.innerHTML = `<div style="padding:12px 16px;color:var(--muted);">${esc(text)}</div>`;
    }
    if (sub && !mobileStudioHydrated) {
      sub.style.color = "";
      sub.textContent = "Loading studio…";
    }
    return;
  }

  const errMsg = message || "Bootstrap failed to launch";
  if (dot && (!MOBILE_WS || MOBILE_WS.readyState !== WebSocket.OPEN)) {
    dot.className = "ssg-status-dot error";
  }
  if (sub && !mobileStudioHydrated) {
    sub.style.color = "#FCA5A5";
    sub.textContent = errMsg;
  }
  if (loader) {
    loader.hidden = false;
    loader.innerHTML = `
      <div role="alert" style="max-width:460px;margin:16px auto;padding:18px 16px;border-radius:10px;background:rgba(239,68,68,0.14);border:1px solid rgba(239,68,68,0.65);color:#FECACA;display:flex;flex-direction:column;align-items:center;gap:14px;text-align:center;">
        <div style="font-weight:700;font-size:14px;line-height:1.45;word-break:break-word;">${esc(errMsg)}</div>
        <button type="button" id="bootstrapRetryBtn" class="ssg-btn-cyan" style="min-height:46px;min-width:150px;padding:10px 24px;font-size:14px;">Retry</button>
      </div>
    `;
    const retryBtn = loader.querySelector("#bootstrapRetryBtn");
    if (retryBtn) {
      retryBtn.disabled = mobileBootstrapInFlight;
      retryBtn.addEventListener("click", () => {
        if (!mobileBootstrapInFlight && !mobileStudioHydrated) {
          bootstrapMobileStudio();
        }
      });
    }
  }
}

async function bootstrapMobileStudio() {
  if (mobileBootstrapInFlight || mobileStudioHydrated) return;
  mobileBootstrapInFlight = true;
  renderBootstrapBanner("loading", "Connecting to ComfyUI SSG backend…");

  try {
    const bootData = await fetchJsonEndpoint("/ssg/mobile/bootstrap", {
      timeoutMs: STARTUP_FETCH_TIMEOUT_MS,
      cache: "no-store",
    });
    if (!bootData || typeof bootData !== "object") {
      throw new Error("/ssg/mobile/bootstrap: Empty or malformed payload");
    }
    BOOT = bootData;
    if (bootData.overseer_vram_lock) {
      applyOverseerVramLock(bootData.overseer_vram_lock);
    }

    STATE.omnibus.model_name = "None";
    STATE.omnibus.clip_name1 = "None";
    STATE.omnibus.clip_name2 = "None";
    STATE.omnibus.clip_name3 = "None";
    STATE.omnibus.vae_name = "None";
    STATE.omnibus.family_key = "";
    STATE.omnibus.target_lora_key = "";
    STATE.omnibus.display_name = "No Model";
    STATE.omnibus.encoder_topology = "single";
    STATE.omnibus.conditioning_mode = "";
    STATE.omnibus.prompt_dialect = "";
    STATE.omnibus.is_monolithic = false;

    const catDef = BOOT.module_defaults?.catfishin || {};
    const faceList = BOOT.catfishin_face_models || [];
    if (catDef.yolo_model && faceList.includes(catDef.yolo_model)) STATE.catfishin.yolo_model = catDef.yolo_model;
    else if (faceList.includes("face_yolov8m.pt")) STATE.catfishin.yolo_model = "face_yolov8m.pt";
    else STATE.catfishin.yolo_model = faceList[0] || "None";

    const resolvedEyeModel = resolveInstalledEyeDetector(BOOT);
    STATE.catfishin.eye_model = resolvedEyeModel;
    CATFISH_PASS_DEFAULTS.eyes.model = resolvedEyeModel;

    const spitDef = BOOT.module_defaults?.spit_shine || {};
    const upList = BOOT.spit_shine?.upscale_models || ["None"];
    if (spitDef.upscale_model_name && upList.includes(spitDef.upscale_model_name)) {
      STATE.spit_shine.upscale_model_name = spitDef.upscale_model_name;
    } else {
      const twoX = upList.find(u => u && u !== "None" && u.toLowerCase().includes("2x"));
      STATE.spit_shine.upscale_model_name = twoX || upList.find(u => u && u !== "None") || "None";
    }

    renderBootstrapBanner("ready");
    renderAllPanels();
    switchTab("omnibus", { fromHistory: true });
    updateTopBarSummary();
    mobileStudioHydrated = true;
    refreshGallery();
  } catch (err) {
    mobileStudioHydrated = false;
    const detail = err?.message || "Unknown error";
    const bannerMsg = `Bootstrap failed (${detail})`;
    console.error(`[SSG Mobile] ${bannerMsg}`, err);
    renderBootstrapBanner("error", bannerMsg);
  } finally {
    mobileBootstrapInFlight = false;
    const retryBtn = document.getElementById("bootstrapRetryBtn");
    if (retryBtn) retryBtn.disabled = false;
  }
}

async function initApp() {
  initMobileHistory();

  document.querySelectorAll(".ssg-tab").forEach(tab => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
  });
  document.getElementById("batchDecBtn")?.addEventListener("click", () => {
    BATCH_COUNT = Math.max(1, BATCH_COUNT - 1);
    document.getElementById("batchCountVal").textContent = String(BATCH_COUNT);
  });
  document.getElementById("batchIncBtn")?.addEventListener("click", () => {
    BATCH_COUNT = Math.min(20, BATCH_COUNT + 1);
    document.getElementById("batchCountVal").textContent = String(BATCH_COUNT);
  });
  document.getElementById("mobileDocsBtn")?.addEventListener("click", openMobileDocsDrawer);
  document.getElementById("generateBtn")?.addEventListener("click", submitQueueBatch);
  document.getElementById("cancelBtn")?.addEventListener("click", cancelQueue);
  document.getElementById("lbCloseBtn")?.addEventListener("click", () => closeLightbox());
  document.getElementById("lbPrevBtn")?.addEventListener("click", () => openLightbox(LIGHTBOX_IDX - 1));
  document.getElementById("lbNextBtn")?.addEventListener("click", () => openLightbox(LIGHTBOX_IDX + 1));
  document.getElementById("lbReportBtn")?.addEventListener("click", openCurrentReport);
  LIGHTBOX_ZOOM = attachLightboxZoomPan(
    document.getElementById("lbStage"),
    document.getElementById("lbImage")
  );
  document.getElementById("reportCloseBtn")?.addEventListener("click", () => closeCurrentReport());
  document.getElementById("reportModal")?.addEventListener("click", e => {
    if (e.target.id === "reportModal") closeCurrentReport();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseMobileWs();
    else { resumeMobileWs(); checkOverseerVramLock(true); }
  });
  window.addEventListener("focus", () => {
    if (!document.hidden) checkOverseerVramLock(true);
  });
  window.addEventListener("pagehide", pauseMobileWs);
  window.addEventListener("pageshow", () => {
    if (!document.hidden) { resumeMobileWs(); checkOverseerVramLock(true); }
  });

  syncMobileQueueStatus();
  checkOverseerVramLock();
  if (!document.hidden) connectWebSocket();
  else pauseMobileWs();

  await bootstrapMobileStudio();
}

initApp();
