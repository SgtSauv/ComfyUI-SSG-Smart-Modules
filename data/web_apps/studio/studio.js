// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/studio/studio.js
// Status: Zero-Canvas SSG Studio (/ssg/studio) Desktop Control Deck Client Controller, Full-Rig Execution, Vault Playback & Scoped Output Gallery
// ==========================================================================

const LANE_ID = 1;
const TARGET_SOCKET = "Lane 1";
const CLIENT_ID = `ssg_studio_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;

const NODE_LABELS = {
  "1": "Model Omnibus",
  "2": "LoRA Toolbox",
  "3": "Lip Service",
  "4": "Mugshot",
  "5": "Copycat",
  "6": "Puppeteer",
  "7": "Hold My Beer",
  "8": "Money Shot A (Raw)",
  "9": "Catfishin'",
  "10": "Money Shot B (Detailed)",
  "11": "Spit Shine",
  "12": "Money Shot C (Finished)",
};

const NAV_MODULES = [
  { id: "rig_a", label: "Rig A · Models & LoRAs", sub: "Omnibus A + LoRA A", icon: "A" },
  { id: "rig_b", label: "Rig B · Models & LoRAs", sub: "Omnibus B + LoRA B", icon: "B" },
  { id: "lip_service", label: "Lip Service · Director", sub: "Canvas · 6-Box · DNA", icon: "LS" },
  { id: "mug_shot", label: "Mugshot · Ingest & Mask", sub: "Image · Crop · AutoSeg", icon: "MS", bypassable: true },
  { id: "copycat", label: "Copycat · Visual Ref", sub: "7-Slot Ref · Scanner", icon: "CC", bypassable: true },
  { id: "puppeteer", label: "Puppeteer · Pose & CN", sub: "Pose Stage · CN Stack", icon: "PP", bypassable: true },
  { id: "hold_my_beer", label: "Hold My Beer · Sampler", sub: "CFG · FlowMatch · V8", icon: "HB" },
  { id: "catfishin", label: "Catfishin' · Detailer", sub: "Face · 6 Pass · Salon", icon: "CF", bypassable: true },
  { id: "spit_shine", label: "Spit Shine · Finish", sub: "Upscale · Chips · LUT", icon: "SS", bypassable: true },
  { id: "vault_output", label: "Vault & Output", sub: "Vault · Tap A / B / C", icon: "VO" },
];

const CATFISH_PASS_DEFAULTS = {
  eyes: { enabled: true, eye_mode: "both", eye_target: "both", model: "Anzhc Eyes -seg-hd.pt", denoise: 0.30, crop_factor: 2.0, feather: 8, min_drop_size: 12 },
  hands: { enabled: false, model: "hand_yolov8s.pt", denoise: 0.35, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
  feet: { enabled: false, model: "foot_yolov8x_v2.pt", denoise: 0.32, crop_factor: 2.5, feather: 20, min_drop_size: 24 },
  hair: { enabled: false, model: "Anzhc HeadHair seg y8m.pt", denoise: 0.28, crop_factor: 1.8, feather: 16, min_drop_size: 32 },
  clothing: { enabled: false, model: "deepfashion2_yolov8s-seg.pt", denoise: 0.28, crop_factor: 1.5, feather: 16, min_drop_size: 32 },
  anatomy: { enabled: false, model: "Anzhc Breasts Seg v1 1024m.pt", denoise: 0.30, crop_factor: 2.0, feather: 16, min_drop_size: 24 },
};

const MUGSHOT_RATIOS = ["Original", "1:1 (Square)", "16:9 (Widescreen)", "9:16 (Portrait)", "4:3 (Landscape)", "3:4 (Portrait)", "21:9 (Cinematic)"];
const MUGSHOT_CROP_MODES = ["Center Crop", "Fit / Pad", "Stretch"];
const MUGSHOT_SEG_MODES = ["None / Manual Only", "Auto Subject (BiRefNet)", "Auto Clothes (ATR)", "Auto Face/Hair (ATR)", "SAM 2 Point Mask"];
const COPYCAT_SLOT_MODES = ["Full Frame", "Face", "Style", "Composition", "Outfit"];
const CN_TYPES = ["pose", "canny", "depth", "lineart", "tile"];
const CN_SOURCES = ["stage_canvas", "image_ref", "asset"];
const DARKROOM_SLIDERS = [
  ["exposure", "Exposure", -2.0, 2.0, 0.05, 0.0],
  ["brightness", "Brightness", -0.5, 0.5, 0.02, 0.0],
  ["contrast", "Contrast", 0.5, 2.0, 0.02, 1.0],
  ["highlights", "Highlights", -1.0, 1.0, 0.02, 0.0],
  ["shadows", "Shadows", -1.0, 1.0, 0.02, 0.0],
  ["whites", "Whites", -1.0, 1.0, 0.02, 0.0],
  ["blacks", "Blacks", -1.0, 1.0, 0.02, 0.0],
  ["saturation", "Saturation", 0.0, 2.0, 0.02, 1.0],
  ["vibrance", "Vibrance", -1.0, 1.0, 0.02, 0.0],
  ["hue", "Hue Shift", -45, 45, 1, 0.0],
  ["color_temperature", "Temperature", -60, 60, 1, 0.0],
  ["color_tint", "Tint", -60, 60, 1, 0.0],
  ["sharpness", "Sharpness", 0.0, 1.0, 0.02, 0.0],
  ["micro_clarity", "Micro Clarity", -0.5, 1.0, 0.02, 0.0],
  ["vignette", "Vignette", 0.0, 1.0, 0.02, 0.0],
  ["halation_amount", "Halation Amt", 0.0, 1.0, 0.02, 0.20],
  ["halation_threshold", "Halation Thr", 0.5, 0.99, 0.01, 0.85],
  ["grain_amount", "Film Grain", 0.0, 1.0, 0.02, 0.15],
  ["color_anchor_strength", "LAB Anchor", 0.0, 1.0, 0.05, 0.75],
  ["lut_intensity", "LUT Intensity", 0.0, 1.0, 0.05, 0.75],
];

let BOOT = null;
let ACTIVE_MODULE = "rig_a";
let BATCH_COUNT = 1;
let MONITOR_VIEW = "stack";
let STUDIO_WS = null;
let WS_RECONNECT_TIMER = null;
let HUD_POLL_TIMER = null;
let HUD_AVAILABLE = true;
let HUD_UNITS = { cpu: "pct", ram: "pct", gpu: "pct", vram: "pct", temp: "c" };
let HUD_LAST_DATA = null;
let HUD_HIDE_VALS = false;
let ACTIVE_PROMPTS = new Set();
let SAVE_STATE_TIMER = null;
let PUPPETEER_POSES = [];
let DOCS_CACHE = null;
let GALLERY_DATA = { roots: [], folders: [], images: [] };
let GALLERY_FOLDER = "ALL";
let LIGHTBOX_LIST = [];
let LIGHTBOX_IDX = 0;
let LIGHTBOX_ZOOM = null;
let COPYCAT_SCAN_INFO = null;
let OMNI_COMPAT_INFO = { A: null, B: null };
let CRT_RUNNING = false;
let CRT_START_TS = 0;
let CRT_RAF = null;
const TAPS = { A: null, B: null, C: null };


function randomSeed() {
  const arr = new Uint32Array(2);
  if (window.crypto?.getRandomValues) {
    window.crypto.getRandomValues(arr);
    return (arr[0] * 0x100000 + (arr[1] >>> 12)) % 9007199254740991;
  }
  return Math.floor(Math.random() * 4294967295) + 1;
}

function deepClone(obj) {
  return JSON.parse(JSON.stringify(obj ?? {}));
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function optsHtml(list, selected, includeNone = false) {
  const arr = Array.isArray(list) ? [...list] : [];
  const items = includeNone && !arr.includes("None") ? ["None", ...arr] : arr;
  if (selected && !items.includes(selected)) items.unshift(selected);
  return items.map(v => `<option value="${esc(v)}"${v === selected ? " selected" : ""}>${esc(v)}</option>`).join("");
}

function showToast(msg, isErr = false) {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `studio-toast${isErr ? " err" : ""}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

function makeDefaultRig() {
  return {
    omnibus: {
      model_name: "None", clip_name1: "None", clip_name2: "None", clip_name3: "None",
      vae_name: "None", audio_vae_name: "None",
      weight_dtype: "default", clip_type: "AUTO", target_model: "AUTO",
      family_key: "sdxl_base", display_name: "SDXL 1.0 Base",
      encoder_topology: "single", is_monolithic: false,
      active_bank: "A", banks: {},
    },
    lora: {
      master_strength: 1.0,
      global_loras: [], regional_loras: [], detailer_loras: [],
      active_bank: "A", banks: {},
    },
  };
}

function makeDefaultCopycatSlots() {
  const slots = {};
  for (let i = 0; i < 7; i++) {
    slots[String(i)] = {
      enabled: i === 0,
      filename: "",
      mode: i === 0 ? "Full Frame" : "Face",
      weight: 0.85,
      start_step: 0.0,
      end_step: 0.75,
    };
  }
  return slots;
}

function makeDefaultState() {
  return {
    active_rig: "A",
    rig_a: makeDefaultRig(),
    rig_b: makeDefaultRig(),
    lip_service: {
      positive_prompt: "", negative_prompt: "",
      base_medium: "None", framing_ratio: "None", vantage: "None",
      lens_aperture: "", active_dialect: "AUTO", auto_quality: true,
      seed: randomSeed(), seed_locked: false,
      generator_armed: false, content_rating: "SFW Only",
      cast_pairing: "Auto/Any", cast_size: "AUTO", harmony_mode: true,
      regional_enabled: true, global_prompt: "", global_dna_id: "",
      boxes: [],
      active_bank: "A", banks: {},
    },
    mug_shot: {
      bypass: true, ingest_mode: "single", image: "None", folder_path: "",
      target_ratio: "Original", crop_mode: "Center Crop", max_res: 2048,
      auto_segment_mode: "None / Manual Only",
      mask_grow_pixels: 6, mask_feather_radius: 8, invert_mask: false,
      encode_mask_to_latent: true,
      active_bank: "A", banks: {},
    },
    copycat: {
      bypass: true, execution_mode: "Mode A (Regional)", master_strength: 1.0,
      arch_override: "AUTO", fusion_strategy: "Weighted Concatenation",
      slots: makeDefaultCopycatSlots(),
      active_bank: "A", banks: {},
    },
    puppeteer: {
      bypass: true, master_strength: 1.0, ending_step: 0.60,
      global_pose_file: "", global_pose_source: "builtin",
      boxes: [], controlnet_slots: [],
      active_bank: "A", banks: {},
    },
    hold_my_beer: {
      steps: 25, cfg: 6.0, sampler_name: "euler", scheduler: "simple", denoise: 1.0,
      topology_state: "AUTO", resolution_preset: "Auto (Injected)", width: 1024, height: 1024,
      hires_scale: "OFF", tiled_vae: true, tile_size: 512,
      flowmatch_shift: 3.0, flowmatch_shift_enabled: false,
      embedded_guidance: 3.5, embedded_guidance_enabled: false,
      nag_enabled: false, nag_scale: 5.0, nag_alpha: 0.25, nag_tau: 2.5,
      pag_enabled: false, pag_scale: 0.0,
      rescale_cfg_enabled: false, rescale_cfg: 0.0,
      v8_routing_mode: "AUTO", regional_denoise: 0.55,
      active_bank: "A", banks: {},
    },
    catfishin: {
      bypass: false, yolo_model: "face_yolov8m.pt", max_faces: 4, face_order: "largest_first",
      guide_size: 1024, bbox_crop_factor: 2.8, bbox_dilation: 8, feather: 8,
      steps: 12, cfg: 6.0, denoise: 0.30, sampler_name: "euler", scheduler: "simple",
      compiled_positive: "", compiled_negative: "",
      passes: deepClone(CATFISH_PASS_DEFAULTS),
      salon: { iris_color: "", eyeliner: "", eyeshadow: "", lipstick: "", blush: "", micro_brow: "", micro_mouth: "" },
      active_bank: "A", banks: {},
    },
    spit_shine: {
      bypass: false, upscale_model_name: "None", target_scale: "2K", finishing_stage: "FINISH",
      blend: 1.0, active_chip: "normal", lut_name: "None", grain_size: "35mm", letterbox_aspect: "None",
      tile_size: 512, tile_overlap: 64,
      darkroom: Object.fromEntries(DARKROOM_SLIDERS.map(([k, , , , , d]) => [k, d])),
      active_bank: "A", banks: {},
    },
    vault: { mode: "Buffer", cached_raw: null },
    money_shot_a: { save_mode: "preview", format: "PNG", quality: 90, subfolder: "studio/raw", filename_prefix: "SSG_RAW_%date:yyyyMMdd_HHmmss%" },
    money_shot_b: { save_mode: "preview", format: "PNG", quality: 90, subfolder: "studio/detailed", filename_prefix: "SSG_DET_%date:yyyyMMdd_HHmmss%" },
    money_shot_c: {
      save_mode: "disk", subfolder: "studio/%date:yyyy-MM-dd%",
      filename_prefix: "SSG_%model%_%date:yyyyMMdd_HHmmss%",
      format: "PNG", quality: 90, lossless_webp: false, png_compression: 4,
      embed_metadata: true, save_sidecar_txt: true,
      active_bank: "A", banks: {},
    },
  };
}

let STATE = makeDefaultState();

function mergeDeep(target, src) {
  if (!src || typeof src !== "object" || Array.isArray(src)) return target;
  for (const [k, v] of Object.entries(src)) {
    if (v && typeof v === "object" && !Array.isArray(v) && target[k] && typeof target[k] === "object" && !Array.isArray(target[k])) {
      mergeDeep(target[k], v);
    } else if (v !== undefined) {
      target[k] = v;
    }
  }
  return target;
}

function scheduleSaveState() {
  clearTimeout(SAVE_STATE_TIMER);
  SAVE_STATE_TIMER = setTimeout(async () => {
    try {
      await fetch("/ssg/studio/state", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(STATE),
      });
    } catch (_) {}
  }, 550);
}

function getActiveRigObj() {
  return STATE.active_rig === "B" ? STATE.rig_b : STATE.rig_a;
}

function updateTopBarRig() {
  const isB = STATE.active_rig === "B";
  document.getElementById("rigBtnA")?.classList.toggle("active", !isB);
  document.getElementById("rigBtnB")?.classList.toggle("active", isB);
  const rig = getActiveRigObj();
  const shortModel = (rig.omnibus.model_name || "None").split("/").pop();
  const pill = document.getElementById("topModelPill");
  if (pill) pill.textContent = shortModel && shortModel !== "None" ? `[${STATE.active_rig}] ${shortModel}` : `[${STATE.active_rig}] No Model`;
  const fam = document.getElementById("crtFamily");
  if (fam) fam.textContent = (rig.omnibus.display_name || rig.omnibus.family_key || "SDXL").toUpperCase().slice(0, 14);
}

function formatCrtTime(ms) {
  const totalCs = Math.max(0, Math.floor(ms / 10));
  const cs = totalCs % 100;
  const totalSec = Math.floor(totalCs / 100);
  const sec = totalSec % 60;
  const min = Math.floor(totalSec / 60);
  return `${String(min).padStart(2, "0")}:${String(sec).padStart(2, "0")}.${String(cs).padStart(2, "0")}`;
}

function startCrtTimer() {
  CRT_RUNNING = true;
  CRT_START_TS = performance.now();
  document.getElementById("crtTimerBox")?.classList.add("running");
  const tick = () => {
    if (!CRT_RUNNING) return;
    const el = document.getElementById("crtClock");
    if (el) el.textContent = formatCrtTime(performance.now() - CRT_START_TS);
    CRT_RAF = requestAnimationFrame(tick);
  };
  cancelAnimationFrame(CRT_RAF);
  CRT_RAF = requestAnimationFrame(tick);
}

function stopCrtTimer() {
  if (!CRT_RUNNING) return;
  CRT_RUNNING = false;
  cancelAnimationFrame(CRT_RAF);
  document.getElementById("crtTimerBox")?.classList.remove("running");
  const el = document.getElementById("crtClock");
  if (el && CRT_START_TS > 0) el.textContent = formatCrtTime(performance.now() - CRT_START_TS);
}



// ── 5-BOX HUD TELEMETRY & PURGE CLUSTER ──
function applyMeterClass(el, pct) {
  if (!el) return;
  el.classList.remove("warn", "hot");
  if (pct >= 88) el.classList.add("hot");
  else if (pct >= 70) el.classList.add("warn");
}

function renderHudMetrics(m) {
  HUD_LAST_DATA = m;
  if (!m) return;
  const cpuPct = Number(m.cpu_pct ?? 0);
  const ramPct = Number(m.ram_pct ?? 0);
  const gpuPct = m.gpu_pct != null ? Number(m.gpu_pct) : null;
  const vramPct = Number(m.vram_pct ?? 0);
  const tempC = m.temp_c != null ? Number(m.temp_c) : null;

  const setBox = (idVal, idBar, text, pct) => {
    const vEl = document.getElementById(idVal);
    const bEl = document.getElementById(idBar);
    if (vEl) { vEl.textContent = text; applyMeterClass(vEl, pct); }
    if (bEl) { bEl.style.width = `${Math.max(0, Math.min(100, pct))}%`; applyMeterClass(bEl, pct); }
  };

  setBox("hudCpuVal", "hudCpuBar", HUD_UNITS.cpu === "pct" ? `${cpuPct}%` : `${Number(m.proc_ram_gb ?? 0).toFixed(1)}G`, cpuPct);
  setBox("hudRamVal", "hudRamBar", HUD_UNITS.ram === "pct" ? `${ramPct}%` : `${Number(m.ram_used_gb ?? 0).toFixed(0)}/${Number(m.ram_total_gb ?? 0).toFixed(0)}G`, ramPct);
  setBox("hudGpuVal", "hudGpuBar", gpuPct == null ? "--" : (HUD_UNITS.gpu === "pct" ? `${gpuPct}%` : `${m.gpu_watts ?? "--"}W`), gpuPct ?? 0);
  setBox("hudVramVal", "hudVramBar", HUD_UNITS.vram === "pct" ? `${vramPct}%` : `${Number(m.vram_used_gb ?? 0).toFixed(1)}/${Number(m.vram_total_gb ?? 0).toFixed(0)}G`, vramPct);
  const tempText = tempC == null ? "--" : (HUD_UNITS.temp === "c" ? `${tempC}°C` : `${Math.round(tempC * 1.8 + 32)}°F`);
  setBox("hudTempVal", "hudTempBar", tempText, tempC == null ? 0 : Math.min(100, Math.max(0, ((tempC - 30) / 60) * 100)));
}

async function pollHudMetrics() {
  if (document.hidden || !HUD_AVAILABLE) return;
  try {
    const res = await fetch("/ssg/hud/metrics", { cache: "no-store" });
    if (res.status === 404) { HUD_AVAILABLE = false; return; }
    if (!res.ok) return;
    renderHudMetrics(await res.json());
  } catch (_) {}
}

function startHudPolling() {
  stopHudPolling();
  if (!HUD_AVAILABLE || document.hidden) return;
  pollHudMetrics();
  HUD_POLL_TIMER = setInterval(pollHudMetrics, 1600);
}

function stopHudPolling() {
  clearInterval(HUD_POLL_TIMER);
  HUD_POLL_TIMER = null;
}

async function triggerPurge(purgeRam, purgeVram) {
  const btns = document.querySelectorAll(".purge-btn");
  btns.forEach(b => b.classList.add("busy"));
  try {
    let ok = false;
    if (HUD_AVAILABLE) {
      const res = await fetch("/ssg/hud/purge", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ram: purgeRam, vram: purgeVram }),
      });
      if (res.ok) {
        const j = await res.json();
        if (j.metrics) renderHudMetrics(j.metrics);
        ok = true;
      }
    }
    if (!ok) {
      await fetch("/free", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ unload_models: purgeVram, free_memory: purgeRam }),
      });
    }
    const label = purgeRam && purgeVram ? "RAM + VRAM" : (purgeRam ? "RAM" : "VRAM");
    showToast(`Purged ${label}`);
  } catch (e) {
    showToast(`Purge error: ${e.message}`, true);
  } finally {
    btns.forEach(b => b.classList.remove("busy"));
  }
}

// ── NAVIGATION RAIL ──
function renderNavRail() {
  const rail = document.getElementById("navRail");
  if (!rail) return;
  rail.innerHTML = NAV_MODULES.map(m => {
    const isByp = m.bypassable ? Boolean(STATE[m.id]?.bypass) : false;
    const active = ACTIVE_MODULE === m.id;
    const isActiveRig = (m.id === "rig_a" && STATE.active_rig === "A") || (m.id === "rig_b" && STATE.active_rig === "B");
    return `
      <div class="nav-item${active ? " active" : ""}${isByp ? " bypassed" : ""}" data-nav="${m.id}" role="button" tabindex="0">
        <span class="nav-badge">${esc(m.icon)}</span>
        <div class="nav-text">
          <span class="nav-title">${esc(m.label)}</span>
          <span class="nav-sub">${isActiveRig ? "● ACTIVE RIG · " : ""}${esc(m.sub)}</span>
        </div>
        ${m.bypassable ? `<button type="button" class="byp-pill${isByp ? " is-byp" : ""}" data-toggle-byp="${m.id}">${isByp ? "BYP" : "ON"}</button>` : ""}
      </div>
    `;
  }).join("");

  rail.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", (e) => {
      if (e.target.closest("[data-toggle-byp]")) return;
      ACTIVE_MODULE = item.dataset.nav;
      renderNavRail();
      renderActiveModule();
    });
  });

  rail.querySelectorAll("[data-toggle-byp]").forEach(btn => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const id = btn.dataset.toggleByp;
      if (!STATE[id]) return;
      STATE[id].bypass = !STATE[id].bypass;
      scheduleSaveState();
      renderNavRail();
      if (ACTIVE_MODULE === id) renderActiveModule();
      showToast(`${id.replace("_", " ").toUpperCase()} ${STATE[id].bypass ? "BYPASSED" : "ENABLED"}`);
    });
  });
}

// ── READ/WRITE PRESET BANK (A-E) & SAVED STACK BAR ──
function getModuleStateRef(bankKey) {
  if (bankKey === "omnibus_a") return STATE.rig_a.omnibus;
  if (bankKey === "omnibus_b") return STATE.rig_b.omnibus;
  if (bankKey === "lora_a") return STATE.rig_a.lora;
  if (bankKey === "lora_b") return STATE.rig_b.lora;
  if (bankKey === "money_shot") return STATE.money_shot_c;
  return STATE[bankKey];
}

function getStackSlug(bankKey) {
  const clean = bankKey.replace(/_[ab]$/, "");
  return BOOT?.stack_slugs?.[clean] || clean;
}

function snapshotModuleState(st) {
  const copy = deepClone(st);
  delete copy.banks;
  delete copy.active_bank;
  return copy;
}

function buildBankBarHtml(bankKey, label = "PRESET BANK") {
  const st = getModuleStateRef(bankKey) || {};
  const slug = getStackSlug(bankKey);
  const files = BOOT?.stacks?.[slug] || [];
  const activeSlot = st.active_bank || "A";
  const banks = st.banks || {};
  const slotBtns = ["A", "B", "C", "D", "E"].map(s => {
    const pop = banks[s] ? " populated" : "";
    return `<button type="button" class="bank-slot-btn${activeSlot === s ? " active" : ""}${pop}" data-bank-slot="${bankKey}:${s}" title="Switch / Recall Bank ${s}">${s}</button>`;
  }).join("");

  const fileOpts = [`<option value="">Saved Stacks (${files.length})…</option>`]
    .concat(files.map(f => `<option value="${esc(f)}">${esc(f.replace(/\.json$/i, ""))}</option>`))
    .join("");

  return `
    <div class="bank-bar">
      <div class="bank-slots">
        <span class="bank-label">${esc(label)}</span>
        ${slotBtns}
        <button type="button" class="btn-sm" data-bank-store="${bankKey}" title="Store current settings into active Bank slot">Store ${esc(activeSlot)}</button>
      </div>
      <div class="stack-io">
        <select data-stack-sel="${bankKey}">${fileOpts}</select>
        <button type="button" class="btn-sm btn-cyan" data-stack-load="${bankKey}">Load</button>
        <input type="text" data-stack-name="${bankKey}" placeholder="Preset name…">
        <button type="button" class="btn-sm" data-stack-save="${bankKey}">Save Stack</button>
      </div>
    </div>
  `;
}

function wireBankBar(container, bankKey) {
  const st = getModuleStateRef(bankKey);
  if (!st) return;

  container.querySelectorAll(`[data-bank-slot^="${bankKey}:"]`).forEach(btn => {
    btn.addEventListener("click", () => {
      const slot = btn.dataset.bankSlot.split(":")[1];
      if (!st.banks) st.banks = {};
      st.active_bank = slot;
      if (st.banks[slot]) {
        const banksBackup = st.banks;
        mergeDeep(st, deepClone(st.banks[slot]));
        st.banks = banksBackup;
        st.active_bank = slot;
        showToast(`Recalled Bank ${slot}`);
      } else {
        showToast(`Switched to empty Bank ${slot}`);
      }
      scheduleSaveState();
      updateTopBarRig();
      renderActiveModule();
    });
  });

  container.querySelector(`[data-bank-store="${bankKey}"]`)?.addEventListener("click", () => {
    if (!st.banks) st.banks = {};
    const slot = st.active_bank || "A";
    st.banks[slot] = snapshotModuleState(st);
    scheduleSaveState();
    renderActiveModule();
    showToast(`Stored into Bank ${slot}`);
  });

  container.querySelector(`[data-stack-load="${bankKey}"]`)?.addEventListener("click", async () => {
    const sel = container.querySelector(`[data-stack-sel="${bankKey}"]`);
    const fileName = sel?.value;
    if (!fileName) return;
    const slug = getStackSlug(bankKey);
    try {
      const res = await fetch(`/ssg/stacks/load?type=${encodeURIComponent(slug)}&name=${encodeURIComponent(fileName)}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      const raw = json.data?.slot_data && typeof json.data.slot_data === "object" ? json.data.slot_data : (json.data || {});
      applyStackPayloadToModule(bankKey, raw);
      scheduleSaveState();
      updateTopBarRig();
      renderActiveModule();
      showToast(`Loaded Stack: ${fileName.replace(/\.json$/i, "")}`);
    } catch (err) {
      showToast(`Load failed: ${err.message}`, true);
    }
  });

  container.querySelector(`[data-stack-save="${bankKey}"]`)?.addEventListener("click", async () => {
    const inp = container.querySelector(`[data-stack-name="${bankKey}"]`);
    const name = (inp?.value || "").trim();
    if (!name) { showToast("Enter a preset name first", true); return; }
    const slug = getStackSlug(bankKey);
    try {
      const payload = { slot_data: snapshotModuleState(st) };
      const res = await fetch("/ssg/stacks/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type: slug, name, data: payload, overwrite: true }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
      if (!BOOT.stacks[slug]) BOOT.stacks[slug] = [];
      if (!BOOT.stacks[slug].includes(json.file)) BOOT.stacks[slug].push(json.file);
      BOOT.stacks[slug].sort();
      renderActiveModule();
      showToast(`Saved Stack: ${json.file}`);
    } catch (err) {
      showToast(`Save failed: ${err.message}`, true);
    }
  });
}

function applyStackPayloadToModule(bankKey, data) {
  const st = getModuleStateRef(bankKey);
  if (!st || !data || typeof data !== "object") return;
  const banksBackup = st.banks || {};
  const activeBank = st.active_bank || "A";
  if (bankKey === "lip_service" && data.current) {
    const cur = data.current;
    if (cur.positive_text !== undefined) st.positive_prompt = cur.positive_text;
    if (cur.negative_text !== undefined) st.negative_prompt = cur.negative_text;
    if (cur.auto_quality !== undefined) st.auto_quality = Boolean(cur.auto_quality);
    if (cur.chip_state?.idle_selected_medium) st.base_medium = cur.chip_state.idle_selected_medium;
    if (cur.regional_state?.boxes) st.boxes = deepClone(cur.regional_state.boxes);
  } else {
    mergeDeep(st, deepClone(data));
  }
  st.banks = banksBackup;
  st.active_bank = activeBank;
}

async function hydrateRigModel(rigId, modelName, preserveClips = false) {
  const rig = rigId === "B" ? STATE.rig_b : STATE.rig_a;
  if (!modelName || modelName === "None") return;
  try {
    const [defRes, compatRes] = await Promise.all([
      fetch(`/ssg/mobile/model_defaults?model=${encodeURIComponent(modelName)}`, { cache: "no-store" }),
      fetch(`/ssg/omnibus/model_compatibility?model=${encodeURIComponent(modelName)}`, { cache: "no-store" }).catch(() => null),
    ]);
    if (defRes.ok) {
      const d = await defRes.json();
      if (d.status === "success") {
        rig.omnibus.family_key = d.family_key || "sdxl_base";
        rig.omnibus.display_name = d.display_name || d.family_key || "SDXL";
        rig.omnibus.encoder_topology = d.omnibus?.encoder_topology || "single";
        rig.omnibus.is_monolithic = Boolean(d.omnibus?.is_monolithic);
        if (!preserveClips && d.omnibus) {
          rig.omnibus.clip_name1 = d.omnibus.clip_name1 || "None";
          rig.omnibus.clip_name2 = d.omnibus.clip_name2 || "None";
          rig.omnibus.clip_name3 = d.omnibus.clip_name3 || "None";
          rig.omnibus.vae_name = d.omnibus.vae_name || "None";
        }
        if (STATE.active_rig === rigId && d.hold_my_beer) {
          STATE.hold_my_beer.steps = Number(d.hold_my_beer.steps ?? 25);
          STATE.hold_my_beer.cfg = Number(d.hold_my_beer.cfg ?? 6.0);
          STATE.hold_my_beer.sampler_name = d.hold_my_beer.sampler_name || "euler";
          STATE.hold_my_beer.scheduler = d.hold_my_beer.scheduler || "simple";
          STATE.hold_my_beer.flowmatch_shift = Number(d.hold_my_beer.flowmatch_shift ?? 3.0);
          STATE.hold_my_beer.flowmatch_shift_enabled = Boolean(d.hold_my_beer.flowmatch_shift_enabled);
          STATE.hold_my_beer.embedded_guidance = Number(d.hold_my_beer.embedded_guidance ?? 3.5);
          STATE.hold_my_beer.embedded_guidance_enabled = Boolean(d.hold_my_beer.embedded_guidance_enabled);
        }
        if (STATE.active_rig === rigId && d.catfishin) {
          STATE.catfishin.steps = Number(d.catfishin.steps ?? 12);
          STATE.catfishin.cfg = Number(d.catfishin.cfg ?? 6.0);
          STATE.catfishin.denoise = Number(d.catfishin.denoise ?? 0.30);
          STATE.catfishin.sampler_name = d.catfishin.sampler_name || "euler";
          STATE.catfishin.scheduler = d.catfishin.scheduler || "simple";
        }
      }
    }
    if (compatRes && compatRes.ok) {
      OMNI_COMPAT_INFO[rigId] = await compatRes.json();
    }
  } catch (_) {}
  scheduleSaveState();
  updateTopBarRig();
  renderActiveModule();
}

// ── MODULE 1 & 2: RIG A / RIG B (MODEL OMNIBUS + LORA TOOLBOX) ──
function renderLoraTierHtml(tierKey, title, rows, options, maxCount) {
  const catalog = BOOT.loras || [];
  const rowsHtml = rows.map((row, idx) => {
    const meta = catalog.find(l => l.name === row.name) || {};
    const clsBadge = tierKey === "regional_loras" ? "Character" : (meta.classification || row.classification || "Style");
    const trigs = (meta.triggers || []).slice(0, 8);
    const selTrigs = Array.isArray(row.selected_triggers) ? row.selected_triggers : (meta.primary_anchor ? [meta.primary_anchor] : []);
    return `
      <div class="item-row" data-lora-row="${tierKey}:${idx}">
        <div class="row-inline">
          <input type="checkbox" data-lf="enabled"${row.enabled !== false ? " checked" : ""} title="Enable LoRA">
          <select data-lf="name">${optsHtml(options, row.name, true)}</select>
          <span class="ws-pill">${esc(clsBadge)}</span>
          <button type="button" class="btn-sm btn-danger" data-lora-del="${tierKey}:${idx}">✕</button>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>Model Weight</label><input type="number" step="0.05" min="-2" max="2" data-lf="model_weight" value="${esc(row.model_weight ?? 1.0)}"></div>
          <div class="field"><label>CLIP Weight</label><input type="number" step="0.05" min="-2" max="2" data-lf="clip_weight" value="${esc(row.clip_weight ?? 1.0)}"></div>
        </div>
        ${trigs.length ? `<div class="trigger-chips">${trigs.map(t => `<button type="button" class="chip-btn${selTrigs.includes(t) ? " active" : ""}" data-lora-trig="${tierKey}:${idx}:${esc(t)}">${esc(t)}</button>`).join("")}</div>` : ""}
      </div>
    `;
  }).join("");

  return `
    <div class="studio-card">
      <div class="card-head">
        <span class="card-title">${esc(title)}</span>
        <div class="row-inline">
          <span class="ws-pill">${rows.length} / ${maxCount}</span>
          <button type="button" class="btn-sm btn-cyan" data-lora-add="${tierKey}"${rows.length >= maxCount ? " disabled" : ""}>+ Add</button>
        </div>
      </div>
      ${rowsHtml || `<div class="tap-empty" style="padding:10px;">No LoRAs loaded in this tier.</div>`}
    </div>
  `;
}

function renderRigWorkspace(el, rigId) {
  const rig = rigId === "B" ? STATE.rig_b : STATE.rig_a;
  const omni = rig.omnibus;
  const lora = rig.lora;
  const rk = rigId.toLowerCase();
  const topo = omni.encoder_topology || "single";
  const showClip3 = topo === "triple" || (omni.clip_name3 && omni.clip_name3 !== "None");
  const famList = ["AUTO", ...Object.keys(BOOT.matrix_specs || {})];
  const compat = OMNI_COMPAT_INFO[rigId];
  const allLoras = (BOOT.loras || []).map(l => l.name);
  const charLoras = (BOOT.loras || []).filter(l => l.is_character || l.classification === "Subject/Character").map(l => l.name);

  let compatHtml = "";
  if (compat?.warnings?.length) compatHtml = `<div class="compat-banner">⚠ ${esc(compat.warnings.join(" · "))}</div>`;
  else if (compat?.compatible === true) compatHtml = `<div class="compat-banner ok">✓ Verified Matrix Topology (${esc(omni.display_name)})</div>`;

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Rig ${rigId} · Model Omnibus &amp; LoRA Toolbox</h2>
        <span class="ws-pill${STATE.active_rig === rigId ? " ok" : ""}">${STATE.active_rig === rigId ? "ACTIVE ON LANE 1" : "STANDBY (PARKED)"}</span>
      </div>
      <button type="button" class="btn-sm btn-cyan" id="activateRigBtn">Set Rig ${rigId} Active</button>
    </div>
    ${buildBankBarHtml(`omnibus_${rk}`, `OMNIBUS ${rigId} BANK`)}
    <div class="studio-card">
      <div class="card-head">
        <span class="card-title">Model Omnibus ${rigId}</span>
        <span class="ws-pill">${esc(omni.display_name)} · ${esc(topo.toUpperCase())}</span>
      </div>
      ${compatHtml}
      <div class="field-grid-2">
        <div class="field"><label>Primary Checkpoint / Diffusion Model</label><select id="omniModel">${optsHtml(BOOT.models || [], omni.model_name, true)}</select></div>
        <div class="field"><label>Target Family Override</label><select id="omniTarget">${optsHtml(famList, omni.target_model || "AUTO")}</select></div>
      </div>
      <div class="field-grid-3">
        <div class="field"><label>CLIP 1</label><select id="omniClip1">${optsHtml(BOOT.clips || [], omni.clip_name1, true)}</select></div>
        <div class="field"><label>CLIP 2</label><select id="omniClip2">${optsHtml(BOOT.clips || [], omni.clip_name2, true)}</select></div>
        ${showClip3 ? `<div class="field"><label>CLIP 3</label><select id="omniClip3">${optsHtml(BOOT.clips || [], omni.clip_name3, true)}</select></div>` : `<div class="field"><label>VAE</label><select id="omniVae">${optsHtml(BOOT.vaes || [], omni.vae_name, true)}</select></div>`}
      </div>
      <div class="field-grid-4">
        ${showClip3 ? `<div class="field"><label>VAE</label><select id="omniVae">${optsHtml(BOOT.vaes || [], omni.vae_name, true)}</select></div>` : ""}
        <div class="field"><label>Audio VAE</label><select id="omniAudioVae">${optsHtml(BOOT.vaes || [], omni.audio_vae_name || "None", true)}</select></div>
        <div class="field"><label>Weight Dtype</label><select id="omniDtype">${optsHtml(["default", "fp8_e4m3fn", "fp8_e4m3fn_fast", "fp8_e5m2"], omni.weight_dtype || "default")}</select></div>
        <div class="field"><label>CLIP Type</label><select id="omniClipType">${optsHtml(["AUTO", "stable_diffusion", "sdxl", "sd3", "flux", "flux2", "wan", "hunyuan_video", "qwen_image", "ltxv", "lumina2", "chroma"], omni.clip_type || "AUTO")}</select></div>
      </div>
    </div>
    ${buildBankBarHtml(`lora_${rk}`, `LORA ${rigId} BANK`)}
    <div class="studio-card">
      <div class="card-head">
        <span class="card-title">LoRA Toolbox ${rigId}</span>
        <div class="row-inline"><label style="font-size:11px;color:var(--text-dim);">Master</label><input type="number" id="loraMasterStr" step="0.05" min="0" max="2" value="${esc(lora.master_strength ?? 1.0)}" style="width:72px;background:var(--bg-input);border:1px solid var(--border);color:var(--text);padding:4px 6px;border-radius:4px;"></div>
      </div>
      <div class="card-grid-3">
        ${renderLoraTierHtml("global_loras", "Global Stack", lora.global_loras || [], allLoras, 5)}
        ${renderLoraTierHtml("regional_loras", "Regional (Characters)", lora.regional_loras || [], charLoras, 4)}
        ${renderLoraTierHtml("detailer_loras", "Detailer Stack", lora.detailer_loras || [], allLoras, 3)}
      </div>
    </div>
  `;

  wireBankBar(el, `omnibus_${rk}`);
  wireBankBar(el, `lora_${rk}`);
  wireRigEvents(el, rigId, rig);
}

function wireRigEvents(el, rigId, rig) {
  const omni = rig.omnibus;
  const lora = rig.lora;
  el.querySelector("#activateRigBtn")?.addEventListener("click", () => {
    STATE.active_rig = rigId;
    scheduleSaveState(); updateTopBarRig(); renderNavRail(); renderActiveModule();
    showToast(`Switched Active Pipeline to RIG ${rigId}`);
  });
  el.querySelector("#omniModel")?.addEventListener("change", e => { omni.model_name = e.target.value; hydrateRigModel(rigId, omni.model_name, false); });
  el.querySelector("#omniTarget")?.addEventListener("change", e => { omni.target_model = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniClip1")?.addEventListener("change", e => { omni.clip_name1 = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniClip2")?.addEventListener("change", e => { omni.clip_name2 = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniClip3")?.addEventListener("change", e => { omni.clip_name3 = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniVae")?.addEventListener("change", e => { omni.vae_name = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniAudioVae")?.addEventListener("change", e => { omni.audio_vae_name = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniDtype")?.addEventListener("change", e => { omni.weight_dtype = e.target.value; scheduleSaveState(); });
  el.querySelector("#omniClipType")?.addEventListener("change", e => { omni.clip_type = e.target.value; scheduleSaveState(); });
  el.querySelector("#loraMasterStr")?.addEventListener("change", e => { lora.master_strength = Number(e.target.value) || 1.0; scheduleSaveState(); });

  const limits = { global_loras: 5, regional_loras: 4, detailer_loras: 3 };
  el.querySelectorAll("[data-lora-add]").forEach(btn => btn.addEventListener("click", () => {
    const t = btn.dataset.loraAdd;
    if (!Array.isArray(lora[t])) lora[t] = [];
    if (lora[t].length >= limits[t]) return;
    lora[t].push({ name: "None", model_weight: 1.0, clip_weight: 1.0, enabled: true, selected_triggers: [], classification: t === "regional_loras" ? "Subject/Character" : "Style/Aesthetic" });
    scheduleSaveState(); renderActiveModule();
  }));
  el.querySelectorAll("[data-lora-del]").forEach(btn => btn.addEventListener("click", () => {
    const [t, i] = btn.dataset.loraDel.split(":");
    lora[t]?.splice(Number(i), 1);
    scheduleSaveState(); renderActiveModule();
  }));
  el.querySelectorAll("[data-lora-row]").forEach(rowEl => {
    const [t, i] = rowEl.dataset.loraRow.split(":");
    const item = lora[t]?.[Number(i)];
    if (!item) return;
    rowEl.querySelectorAll("[data-lf]").forEach(inp => inp.addEventListener("change", () => {
      const f = inp.dataset.lf;
      if (f === "enabled") item.enabled = inp.checked;
      else if (f === "name") { item.name = inp.value; item.selected_triggers = []; renderActiveModule(); }
      else item[f] = Number(inp.value) || 0;
      scheduleSaveState();
    }));
  });
  el.querySelectorAll("[data-lora-trig]").forEach(btn => btn.addEventListener("click", () => {
    const [t, i, ...rest] = btn.dataset.loraTrig.split(":");
    const trig = rest.join(":");
    const item = lora[t]?.[Number(i)];
    if (!item) return;
    if (!Array.isArray(item.selected_triggers)) item.selected_triggers = [];
    const idx = item.selected_triggers.indexOf(trig);
    if (idx >= 0) item.selected_triggers.splice(idx, 1);
    else item.selected_triggers.push(trig);
    scheduleSaveState(); renderActiveModule();
  }));
}

function cardOptsHtml(cards, selected) {
  const opts = [`<option value="None"${selected === "None" ? " selected" : ""}>None</option>`];
  for (const c of cards || []) {
    opts.push(`<option value="${esc(c.card_id)}"${c.card_id === selected ? " selected" : ""}>${esc(c.label)}</option>`);
  }
  return opts.join("");
}

// ── MODULE 3: LIP SERVICE · DIRECTOR (CANVAS, 6-BOX STAGE, GENERATOR & DNA LAB) ──
function buildLipBoxEditorsHtml(boxes, dnaList, regLoras) {
  return boxes.map((b, idx) => {
    const c = b.coords || [0.05, 0.05, 0.5, 0.95];
    const dnaSel = [`<option value="">No DNA</option>`]
      .concat(dnaList.map(d => `<option value="${esc(d.id)}"${d.id === (b.dna_id || "") ? " selected" : ""}>DNA: ${esc(d.name)}</option>`))
      .join("");
    return `
      <div class="item-row" data-lip-box="${idx}">
        <div class="row-inline">
          <span class="ws-pill">BOX ${b.id}</span>
          <select data-bf="depth" style="max-width:74px;">${optsHtml(["BG", "MG", "FG"], b.depth || "FG")}</select>
          <select data-bf="dna_id">${dnaSel}</select>
          <select data-bf="lora_name">${optsHtml(regLoras, b.lora_name || "None", true)}</select>
          <button type="button" class="btn-sm btn-danger" data-box-del="${idx}">✕</button>
        </div>
        <div class="field-grid-4">
          <div class="field"><label>X1</label><input type="number" step="0.05" min="0" max="0.95" data-bf="x1" value="${esc(c[0])}"></div>
          <div class="field"><label>Y1</label><input type="number" step="0.05" min="0" max="0.95" data-bf="y1" value="${esc(c[1])}"></div>
          <div class="field"><label>X2</label><input type="number" step="0.05" min="0.05" max="1" data-bf="x2" value="${esc(c[2])}"></div>
          <div class="field"><label>Y2</label><input type="number" step="0.05" min="0.05" max="1" data-bf="y2" value="${esc(c[3])}"></div>
        </div>
        <div class="field"><input type="text" data-bf="user_prompt" placeholder="Box ${b.id} character/action prompt…" value="${esc(b.user_prompt || "")}"></div>
      </div>
    `;
  }).join("");
}

function wireLipServiceEvents(el, st) {
  const bind = (sel, ev, fn) => el.querySelector(sel)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#lipPos", "input", e => { st.positive_prompt = e.target.value; });
  bind("#lipNeg", "input", e => { st.negative_prompt = e.target.value; });
  bind("#lipMedium", "change", e => { st.base_medium = e.target.value; });
  bind("#lipFraming", "change", e => { st.framing_ratio = e.target.value; });
  bind("#lipVantage", "change", e => { st.vantage = e.target.value; });
  bind("#lipLens", "input", e => { st.lens_aperture = e.target.value; });
  bind("#lipDialect", "change", e => { st.active_dialect = e.target.value; });
  bind("#lipAutoQ", "change", e => { st.auto_quality = e.target.checked; });
  bind("#lipSeed", "change", e => { st.seed = Math.max(0, Number(e.target.value) || 0); });
  bind("#lipSeedRand", "click", () => { st.seed = randomSeed(); renderActiveModule(); });
  bind("#lipSeedLock", "click", () => { st.seed_locked = !st.seed_locked; renderActiveModule(); });
  bind("#lipGenIdle", "click", () => { st.generator_armed = false; renderActiveModule(); });
  bind("#lipGenArm", "click", () => { st.generator_armed = true; renderActiveModule(); });
  bind("#lipPair", "change", e => { st.cast_pairing = e.target.value; });
  bind("#lipCastSize", "change", e => { st.cast_size = e.target.value; });
  bind("#lipHarmony", "change", e => { st.harmony_mode = e.target.checked; });
  bind("#lipGlobalDna", "change", e => { st.global_dna_id = e.target.value; });
  bind("#lipRegOn", "change", e => { st.regional_enabled = e.target.checked; });
  el.querySelectorAll("[data-lip-rate]").forEach(btn => btn.addEventListener("click", () => { st.content_rating = btn.dataset.lipRate; scheduleSaveState(); renderActiveModule(); }));
  wireLipBoxesAndDna(el, st);
}

function wireLipBoxesAndDna(el, st) {
  el.querySelector("#lipAddBoxBtn")?.addEventListener("click", () => {
    if (!Array.isArray(st.boxes)) st.boxes = [];
    if (st.boxes.length >= 6) return;
    const nextId = st.boxes.length + 1;
    const x1 = Number(Math.min(0.6, (nextId - 1) * 0.22).toFixed(2));
    st.boxes.push({ id: nextId, depth: "FG", z_index: 2, coords: [x1, 0.08, Math.min(1.0, Number((x1 + 0.38).toFixed(2))), 0.95], dna_id: "", lora_name: "None", user_prompt: "", is_manual_geometry: true });
    scheduleSaveState(); renderActiveModule();
  });

  el.querySelectorAll("[data-box-del]").forEach(btn => btn.addEventListener("click", () => {
    st.boxes.splice(Number(btn.dataset.boxDel), 1);
    st.boxes.forEach((b, i) => { b.id = i + 1; });
    scheduleSaveState(); renderActiveModule();
  }));

  el.querySelectorAll("[data-lip-box]").forEach(rowEl => {
    const b = st.boxes[Number(rowEl.dataset.lipBox)];
    if (!b) return;
    rowEl.querySelectorAll("[data-bf]").forEach(inp => inp.addEventListener("change", () => {
      const f = inp.dataset.bf;
      if (f === "depth") { b.depth = inp.value; b.z_index = inp.value === "BG" ? 0 : (inp.value === "MG" ? 1 : 2); }
      else if (["x1", "y1", "x2", "y2"].includes(f)) {
        const idx = ["x1", "y1", "x2", "y2"].indexOf(f);
        b.coords[idx] = Math.max(0, Math.min(1, Number(inp.value) || 0));
        b.is_manual_geometry = true;
        renderActiveModule();
      } else { b[f] = inp.value; }
      scheduleSaveState();
    }));
  });

  el.querySelector("#dnaSaveBtn")?.addEventListener("click", async () => {
    const name = (el.querySelector("#dnaNewName")?.value || "").trim();
    if (!name) { showToast("Enter DNA character name", true); return; }
    const sex = el.querySelector("#dnaNewSex")?.value || "Female";
    const traits = (el.querySelector("#dnaNewTraits")?.value || "").trim();
    const desc = (el.querySelector("#dnaNewDesc")?.value || "").trim();
    const payload = { name, dna: { biological_sex: sex, hair_and_eyes: traits, custom_traits: desc } };
    try {
      const res = await fetch("/ssg/dna_chars/save", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, data: payload }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const listRes = await fetch("/ssg/build_a_bae/dna_list", { cache: "no-store" });
      if (listRes.ok) {
        const entries = await listRes.json();
        BOOT.dna_chars = entries.map(e => ({ ...e, dna: e.id === name ? payload.dna : (BOOT.dna_chars.find(x => x.id === e.id)?.dna || {}) }));
      }
      renderActiveModule();
      showToast(`Saved DNA: ${name}`);
    } catch (err) { showToast(`DNA save failed: ${err.message}`, true); }
  });
}

function buildLipCanvasCardsHtml(st, lipOpts, dnaList) {
  const ratings = ["SFW Only", "NSFW", "Both"];
  const castSizes = ["AUTO", "1", "2", "3", "4", "5", "6"];
  const dnaOpts = [`<option value="">None</option>`]
    .concat(dnaList.map(d => `<option value="${esc(d.id)}"${d.id === st.global_dna_id ? " selected" : ""}>${esc(d.name)} (${esc(d.sex || "DNA")})</option>`))
    .join("");
  return `
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Global Canvas &amp; Optics</span></div>
        <div class="field"><label>Positive Prompt</label><textarea id="lipPos" placeholder="Describe your scene…">${esc(st.positive_prompt)}</textarea></div>
        <div class="field"><label>Negative Prompt</label><textarea id="lipNeg" placeholder="Unwanted elements…">${esc(st.negative_prompt)}</textarea></div>
        <div class="field-grid-3">
          <div class="field"><label>Base Medium</label><select id="lipMedium">${cardOptsHtml(lipOpts.base_mediums, st.base_medium)}</select></div>
          <div class="field"><label>Framing Ratio</label><select id="lipFraming">${cardOptsHtml(lipOpts.framing_ratios, st.framing_ratio)}</select></div>
          <div class="field"><label>Vantage</label><select id="lipVantage">${cardOptsHtml(lipOpts.vantage_composition, st.vantage)}</select></div>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>Lens / Aperture</label><input type="text" id="lipLens" value="${esc(st.lens_aperture || "")}" placeholder="85mm f/1.8…"></div>
          <div class="field"><label>Dialect</label><select id="lipDialect">${optsHtml(["AUTO", "natural_prose", "danbooru_tags", "score_syntax", "comma_tags"], st.active_dialect || "AUTO")}</select></div>
        </div>
        <div class="field-grid-2">
          <div class="field">
            <label>Master Seed <span>${st.seed_locked ? "LOCKED" : "RANDOM"}</span></label>
            <div class="row-inline"><input type="number" id="lipSeed" value="${esc(st.seed)}"><button type="button" class="btn-sm" id="lipSeedRand">🎲</button><button type="button" class="btn-sm${st.seed_locked ? " btn-cyan" : ""}" id="lipSeedLock">${st.seed_locked ? "🔒" : "🔓"}</button></div>
          </div>
          <div class="field"><label>Quality Guard</label><div class="toggle-row"><span>Auto Quality</span><input type="checkbox" id="lipAutoQ"${st.auto_quality ? " checked" : ""}></div></div>
        </div>
      </div>
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Procedural Generator &amp; DNA Lab</span></div>
        <div class="seg-group">
          <button type="button" class="seg-btn${!st.generator_armed ? " active" : ""}" id="lipGenIdle">Generator Idle</button>
          <button type="button" class="seg-btn${st.generator_armed ? " armed" : ""}" id="lipGenArm">Generator Armed</button>
        </div>
        <div class="field"><label>Content Rating</label><div class="seg-group">${ratings.map(r => `<button type="button" class="seg-btn${st.content_rating === r ? (r === "SFW Only" ? " active" : " nsfw") : ""}" data-lip-rate="${esc(r)}">${esc(r)}</button>`).join("")}</div></div>
        <div class="field-grid-2">
          <div class="field"><label>Cast Pairing</label><select id="lipPair">${optsHtml(lipOpts.cast_pairings || ["Auto/Any", "Hetero", "Yuri", "BL"], st.cast_pairing)}</select></div>
          <div class="field"><label>Cast Size</label><select id="lipCastSize">${optsHtml(castSizes, st.cast_size || "AUTO")}</select></div>
        </div>
        <div class="toggle-row"><span>Harmony Mode</span><input type="checkbox" id="lipHarmony"${st.harmony_mode ? " checked" : ""}></div>
        <div class="card-head" style="margin-top:4px;"><span class="card-title">Build-a-Bae DNA Vault</span><span class="ws-pill">${dnaList.length} Saved</span></div>
        <div class="field"><label>Solo Global DNA Actor</label><select id="lipGlobalDna">${dnaOpts}</select></div>
        <div class="field-grid-3">
          <div class="field"><label>Name</label><input type="text" id="dnaNewName" placeholder="Amber_V4"></div>
          <div class="field"><label>Sex</label><select id="dnaNewSex">${optsHtml(["Female", "Male", "Androgynous"], "Female")}</select></div>
          <div class="field"><label>Hair/Eyes</label><input type="text" id="dnaNewTraits" placeholder="auburn, green"></div>
        </div>
        <div class="row-inline"><input type="text" id="dnaNewDesc" placeholder="Face/body/skin traits…" style="background:var(--bg-input);border:1px solid var(--border);color:var(--text);padding:6px 8px;border-radius:5px;"><button type="button" class="btn-sm btn-cyan" id="dnaSaveBtn">Save DNA</button></div>
      </div>
    </div>`;
}

function renderLipService(el) {
  const st = STATE.lip_service;
  const dnaList = BOOT.dna_chars || [];
  const boxes = Array.isArray(st.boxes) ? st.boxes : [];
  const regLoras = (getActiveRigObj().lora.regional_loras || []).filter(r => r.name && r.name !== "None").map(r => r.name);
  const stageBoxesHtml = boxes.map(b => {
    const [x1, y1, x2, y2] = b.coords || [0.1, 0.1, 0.5, 0.9];
    return `<div class="stage-box" style="left:${(x1 * 100).toFixed(1)}%;top:${(y1 * 100).toFixed(1)}%;width:${Math.max(5, (x2 - x1) * 100).toFixed(1)}%;height:${Math.max(8, (y2 - y1) * 100).toFixed(1)}%;">B${b.id} · ${esc(b.depth || "FG")}${b.dna_id ? ` · ${esc(b.dna_id)}` : ""}</div>`;
  }).join("");

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Lip Service · Director &amp; DNA Lab</h2>
        <span class="ws-pill${st.generator_armed ? " ok" : ""}">${st.generator_armed ? "PROCEDURAL ARMED" : "MANUAL PROMPT"}</span>
      </div>
    </div>
    ${buildBankBarHtml("lip_service", "LIP SERVICE BANK")}
    ${buildLipCanvasCardsHtml(st, BOOT.lip_service || {}, dnaList)}
    <div class="studio-card">
      <div class="card-head">
        <span class="card-title">6-Box Regional Stage</span>
        <div class="row-inline">
          <label class="row-inline" style="font-size:11.5px;color:var(--text-dim);"><input type="checkbox" id="lipRegOn"${st.regional_enabled ? " checked" : ""}> Enabled</label>
          <button type="button" class="btn-sm btn-cyan" id="lipAddBoxBtn"${boxes.length >= 6 ? " disabled" : ""}>+ Add Box (${boxes.length}/6)</button>
        </div>
      </div>
      <div class="stage-canvas">${stageBoxesHtml || `<div class="tap-empty" style="padding-top:78px;">Global Solo Stage (Add Regional Boxes 1–6)</div>`}</div>
      <div class="card-grid-2">${buildLipBoxEditorsHtml(boxes, dnaList, regLoras)}</div>
    </div>`;
  wireBankBar(el, "lip_service");
  wireLipServiceEvents(el, st);
}

// ── MODULE 4: MUGSHOT · INGEST & MASK ──
function renderMugshot(el) {
  const st = STATE.mug_shot;
  const samDiag = BOOT.sam2_diagnostics || {};
  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Mugshot · Ingest &amp; Mask Engine</h2>
        <span class="ws-pill${st.bypass ? " warn" : " ok"}">${st.bypass ? "BYPASSED" : "ACTIVE"}</span>
      </div>
      <button type="button" class="btn-sm${st.bypass ? " btn-cyan" : " btn-danger"}" id="mugBypBtn">${st.bypass ? "Enable Mugshot" : "Bypass Mugshot"}</button>
    </div>
    ${buildBankBarHtml("mug_shot", "MUGSHOT BANK")}
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Source Ingestion</span></div>
        <div class="field"><label>Ingest Mode</label>
          <div class="seg-group">
            <button type="button" class="seg-btn${st.ingest_mode === "single" ? " active" : ""}" data-mug-mode="single">Single Image</button>
            <button type="button" class="seg-btn${st.ingest_mode === "folder" ? " active" : ""}" data-mug-mode="folder">Folder Batch</button>
          </div>
        </div>
        ${st.ingest_mode === "single"
          ? `<div class="field"><label>Input Image (ComfyUI/input)</label><select id="mugImg">${optsHtml(BOOT.input_images || [], st.image, true)}</select></div>`
          : `<div class="field"><label>Folder Path (inside ComfyUI/input)</label><input type="text" id="mugFolder" value="${esc(st.folder_path || "")}" placeholder="batch_images"></div>`}
        <div class="field-grid-3">
          <div class="field"><label>Target Ratio</label><select id="mugRatio">${optsHtml(MUGSHOT_RATIOS, st.target_ratio)}</select></div>
          <div class="field"><label>Crop Mode</label><select id="mugCrop">${optsHtml(MUGSHOT_CROP_MODES, st.crop_mode)}</select></div>
          <div class="field"><label>Max Resolution</label><input type="number" id="mugMaxRes" step="64" min="512" max="4096" value="${esc(st.max_res)}"></div>
        </div>
      </div>
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Auto-Segment &amp; Mask Polish</span><span class="ws-pill">${samDiag.is_ready ? "SAM2 READY" : "ONNX/STD"}</span></div>
        <div class="field"><label>Auto-Segment Mode</label><select id="mugSeg">${optsHtml(MUGSHOT_SEG_MODES, st.auto_segment_mode)}</select></div>
        <div class="field-grid-2">
          <div class="field"><label>Mask Grow (px)</label><input type="number" id="mugGrow" min="0" max="64" value="${esc(st.mask_grow_pixels)}"></div>
          <div class="field"><label>Feather Radius (px)</label><input type="number" id="mugFeather" min="0" max="64" value="${esc(st.mask_feather_radius)}"></div>
        </div>
        <div class="toggle-row"><span>Invert Mask</span><input type="checkbox" id="mugInvert"${st.invert_mask ? " checked" : ""}></div>
        <div class="toggle-row"><span>Encode Mask into Latent (Inpaint)</span><input type="checkbox" id="mugEncLat"${st.encode_mask_to_latent ? " checked" : ""}></div>
      </div>
    </div>`;
  wireBankBar(el, "mug_shot");
  el.querySelector("#mugBypBtn")?.addEventListener("click", () => { st.bypass = !st.bypass; scheduleSaveState(); renderNavRail(); renderActiveModule(); });
  el.querySelectorAll("[data-mug-mode]").forEach(b => b.addEventListener("click", () => { st.ingest_mode = b.dataset.mugMode; scheduleSaveState(); renderActiveModule(); }));
  const bind = (s, ev, fn) => el.querySelector(s)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#mugImg", "change", e => { st.image = e.target.value; });
  bind("#mugFolder", "input", e => { st.folder_path = e.target.value; });
  bind("#mugRatio", "change", e => { st.target_ratio = e.target.value; });
  bind("#mugCrop", "change", e => { st.crop_mode = e.target.value; });
  bind("#mugMaxRes", "change", e => { st.max_res = Number(e.target.value) || 2048; });
  bind("#mugSeg", "change", e => { st.auto_segment_mode = e.target.value; });
  bind("#mugGrow", "change", e => { st.mask_grow_pixels = Number(e.target.value) || 0; });
  bind("#mugFeather", "change", e => { st.mask_feather_radius = Number(e.target.value) || 0; });
  bind("#mugInvert", "change", e => { st.invert_mask = e.target.checked; });
  bind("#mugEncLat", "change", e => { st.encode_mask_to_latent = e.target.checked; });
}

// ── MODULE 5: COPYCAT · VISUAL REFERENCE ENGINE ──
function renderCopycat(el) {
  const st = STATE.copycat;
  if (!st.slots) st.slots = makeDefaultCopycatSlots();
  const refFiles = BOOT.copycat_images || [];
  const scan = COPYCAT_SCAN_INFO;
  const scanStatusLabel = scan
    ? (scan.copycat_group === 4
      ? "AUTO-BYPASS"
      : (scan.copycat_group === 3
        ? "EXPERIMENTAL STYLE-REF (VAE)"
        : (scan.is_ready ? "READY" : "ASSETS MISSING")))
    : "";
  const scanHtml = scan
    ? `<div class="compat-banner${scan.is_ready ? " ok" : ""}">Category ${scan.copycat_group} (${esc(scan.copycat_mode)}) · ${scanStatusLabel} · CLIP-V: ${esc(scan.clip_vision?.status || "N/A")} · Adapter: ${esc(scan.ipadapter?.status || "N/A")}</div>`
    : "";

  const slotCards = Array.from({ length: 7 }, (_, i) => {
    const k = String(i);
    const s = st.slots[k] || { enabled: false, filename: "", mode: i === 0 ? "Full Frame" : "Face", weight: 0.85, start_step: 0.0, end_step: 0.75 };
    return `
      <div class="item-row" data-cc-slot="${k}">
        <div class="row-inline">
          <input type="checkbox" data-cf="enabled"${s.enabled ? " checked" : ""}>
          <span class="ws-pill">${i === 0 ? "SLOT 0 · GLOBAL" : `SLOT ${i} · BOX ${i}`}</span>
          <select data-cf="mode">${optsHtml(COPYCAT_SLOT_MODES, s.mode)}</select>
        </div>
        <div class="field"><label>Reference Image (copycat/raw)</label><select data-cf="filename">${optsHtml(refFiles, s.filename || "None", true)}</select></div>
        <div class="field-grid-3">
          <div class="field"><label>Weight</label><input type="number" step="0.05" min="0" max="2" data-cf="weight" value="${esc(s.weight)}"></div>
          <div class="field"><label>Start</label><input type="number" step="0.05" min="0" max="1" data-cf="start_step" value="${esc(s.start_step)}"></div>
          <div class="field"><label>End</label><input type="number" step="0.05" min="0" max="1" data-cf="end_step" value="${esc(s.end_step)}"></div>
        </div>
      </div>`;
  }).join("");

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Copycat · 7-Slot Visual Reference</h2>
        <span class="ws-pill${st.bypass ? " warn" : " ok"}">${st.bypass ? "BYPASSED" : "ACTIVE"}</span>
      </div>
      <div class="row-inline">
        <button type="button" class="btn-sm btn-cyan" id="ccScanBtn">Scan Assets</button>
        <button type="button" class="btn-sm${st.bypass ? " btn-cyan" : " btn-danger"}" id="ccBypBtn">${st.bypass ? "Enable Copycat" : "Bypass Copycat"}</button>
      </div>
    </div>
    ${buildBankBarHtml("copycat", "COPYCAT BANK")}
    ${scanHtml}
    <div class="studio-card">
      <div class="card-head">
        <span class="card-title">Execution Mode &amp; Upload</span>
        <label class="btn-sm btn-cyan" style="display:inline-flex;align-items:center;cursor:pointer;">+ Upload Ref<input type="file" id="ccUploadInp" accept="image/*" hidden></label>
      </div>
      <div class="field-grid-3">
        <div class="field"><label>Execution Mode</label><select id="ccMode">${optsHtml(["Mode A (Regional)", "Mode B (Turnaround)"], st.execution_mode)}</select></div>
        <div class="field"><label>Master Strength <span>${Number(st.master_strength).toFixed(2)}</span></label><input type="range" id="ccMaster" min="0" max="2" step="0.05" value="${esc(st.master_strength)}"></div>
        <div class="field"><label>Fusion Strategy</label><select id="ccFusion">${optsHtml(["Weighted Concatenation", "Average Blend", "Style Priority"], st.fusion_strategy || "Weighted Concatenation")}</select></div>
      </div>
    </div>
    <div class="card-grid-2">${slotCards}</div>`;

  wireBankBar(el, "copycat");
  el.querySelector("#ccBypBtn")?.addEventListener("click", () => { st.bypass = !st.bypass; scheduleSaveState(); renderNavRail(); renderActiveModule(); });
  el.querySelector("#ccMode")?.addEventListener("change", e => { st.execution_mode = e.target.value; scheduleSaveState(); });
  el.querySelector("#ccMaster")?.addEventListener("input", e => { st.master_strength = Number(e.target.value); scheduleSaveState(); renderActiveModule(); });
  el.querySelector("#ccFusion")?.addEventListener("change", e => { st.fusion_strategy = e.target.value; scheduleSaveState(); });
  el.querySelector("#ccScanBtn")?.addEventListener("click", async () => {
    const fam = getActiveRigObj().omnibus.family_key || "sdxl_base";
    try {
      const r = await fetch(`/ssg/copycat/scan_assets?family=${encodeURIComponent(fam)}`, { cache: "no-store" });
      if (r.ok) { COPYCAT_SCAN_INFO = await r.json(); renderActiveModule(); showToast(`Copycat scan: ${COPYCAT_SCAN_INFO.is_ready ? "READY" : "Check Assets"}`); }
    } catch (e) { showToast(`Scan error: ${e.message}`, true); }
  });
  el.querySelector("#ccUploadInp")?.addEventListener("change", async e => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData(); fd.append("image", file);
    try {
      const r = await fetch("/ssg/copycat/upload_reference", { method: "POST", body: fd });
      const j = await r.json();
      if (!r.ok || !j.success) throw new Error(j.error || `HTTP ${r.status}`);
      if (!BOOT.copycat_images.includes(j.filename)) BOOT.copycat_images.unshift(j.filename);
      renderActiveModule(); showToast(`Uploaded Ref: ${j.filename}`);
    } catch (err) { showToast(`Upload failed: ${err.message}`, true); }
  });
  el.querySelectorAll("[data-cc-slot]").forEach(rowEl => {
    const s = st.slots[rowEl.dataset.ccSlot];
    rowEl.querySelectorAll("[data-cf]").forEach(inp => inp.addEventListener("change", () => {
      const f = inp.dataset.cf;
      if (f === "enabled") s.enabled = inp.checked;
      else if (f === "filename") s.filename = inp.value === "None" ? "" : inp.value;
      else if (f === "mode") s.mode = inp.value;
      else s[f] = Number(inp.value) || 0;
      scheduleSaveState();
    }));
  });
}

// ── MODULE 6: PUPPETEER · POSE & CONTROLNET STACK ──
async function ensurePuppeteerPoses() {
  if (PUPPETEER_POSES.length) return;
  try {
    const r = await fetch("/ssg/puppeteer/poses", { cache: "no-store" });
    if (r.ok) {
      const j = await r.json();
      PUPPETEER_POSES = Array.isArray(j.poses) ? j.poses : (Array.isArray(j) ? j : []);
    }
  } catch (_) {}
}

function renderPuppeteer(el) {
  const st = STATE.puppeteer;
  if (!Array.isArray(st.controlnet_slots)) st.controlnet_slots = [];
  if (!Array.isArray(st.boxes)) st.boxes = [];
  const poseOpts = [`<option value="">None</option>`].concat(
    PUPPETEER_POSES.map(p => `<option value="${esc(p.source || "builtin")}|${esc(p.rel_path || p.file || p.name)}">[${esc((p.source || "builtin").toUpperCase())}] ${esc(p.category || "")} / ${esc(p.name || p.rel_path)}</option>`)
  ).join("");
  const curGlobalVal = st.global_pose_file ? `${st.global_pose_source || "builtin"}|${st.global_pose_file}` : "";

  const cnRows = st.controlnet_slots.map((s, idx) => `
    <div class="item-row" data-cn-row="${idx}">
      <div class="row-inline">
        <input type="checkbox" data-cnf="enabled"${s.enabled !== false ? " checked" : ""}>
        <span class="ws-pill">CN ${idx + 1}</span>
        <select data-cnf="type" style="max-width:96px;">${optsHtml(CN_TYPES, s.type || "pose")}</select>
        <select data-cnf="source" style="max-width:128px;">${optsHtml(CN_SOURCES, s.source || "stage_canvas")}</select>
        <button type="button" class="btn-sm btn-danger" data-cn-del="${idx}">✕</button>
      </div>
      <div class="field"><label>ControlNet Model</label><select data-cnf="controlnet_name">${optsHtml(BOOT.controlnet_models || ["None"], s.controlnet_name || "None")}</select></div>
      <div class="field-grid-3">
        <div class="field"><label>Strength</label><input type="number" step="0.05" min="0" max="2" data-cnf="strength" value="${esc(s.strength ?? 0.85)}"></div>
        <div class="field"><label>Start</label><input type="number" step="0.05" min="0" max="1" data-cnf="start_percent" value="${esc(s.start_percent ?? 0.0)}"></div>
        <div class="field"><label>End</label><input type="number" step="0.05" min="0" max="1" data-cnf="end_percent" value="${esc(s.end_percent ?? 0.75)}"></div>
      </div>
    </div>`).join("");

  const lipBoxes = STATE.lip_service.boxes || [];
  const boxRows = lipBoxes.map(lb => {
    let pb = st.boxes.find(x => Number(x.id) === Number(lb.id));
    const curVal = pb?.pose_file ? `${pb.pose_source || "builtin"}|${pb.pose_file}` : "";
    return `
      <div class="item-row">
        <div class="row-inline">
          <span class="ws-pill">BOX ${lb.id} (${esc(lb.depth || "FG")})</span>
          <select data-pup-box="${lb.id}">${poseOpts}</select>
        </div>
      </div>`;
  }).join("");

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Puppeteer · Pose Stage &amp; ControlNet</h2>
        <span class="ws-pill${st.bypass ? " warn" : " ok"}">${st.bypass ? "BYPASSED" : "ACTIVE"}</span>
      </div>
      <div class="row-inline">
        <button type="button" class="btn-sm" id="pupRefreshPoses">↻ Refresh Poses (${PUPPETEER_POSES.length})</button>
        <button type="button" class="btn-sm${st.bypass ? " btn-cyan" : " btn-danger"}" id="pupBypBtn">${st.bypass ? "Enable Puppeteer" : "Bypass Puppeteer"}</button>
      </div>
    </div>
    ${buildBankBarHtml("puppeteer", "PUPPETEER BANK")}
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Global &amp; 6-Box Pose Assignment</span></div>
        <div class="field-grid-2">
          <div class="field"><label>Master Strength <span>${Number(st.master_strength).toFixed(2)}</span></label><input type="range" id="pupMaster" min="0" max="2" step="0.05" value="${esc(st.master_strength)}"></div>
          <div class="field"><label>Ending Step <span>${Number(st.ending_step).toFixed(2)}</span></label><input type="range" id="pupEnd" min="0" max="1" step="0.05" value="${esc(st.ending_step)}"></div>
        </div>
        <div class="field"><label>Global Box 0 Pose Asset</label><select id="pupGlobalPose">${poseOpts}</select></div>
        ${boxRows || `<div class="tap-empty" style="padding:10px;">Add Regional Boxes in Lip Service to assign per-box poses.</div>`}
      </div>
      <div class="studio-card">
        <div class="card-head">
          <span class="card-title">Multi-Slot ControlNet Stack</span>
          <button type="button" class="btn-sm btn-cyan" id="pupAddCnBtn">+ Add ControlNet</button>
        </div>
        ${cnRows || `<div class="tap-empty" style="padding:14px;">No ControlNet slots configured.</div>`}
      </div>
    </div>`;

  if (curGlobalVal) { const gp = el.querySelector("#pupGlobalPose"); if (gp) gp.value = curGlobalVal; }
  lipBoxes.forEach(lb => {
    const pb = st.boxes.find(x => Number(x.id) === Number(lb.id));
    const sel = el.querySelector(`[data-pup-box="${lb.id}"]`);
    if (sel && pb?.pose_file) sel.value = `${pb.pose_source || "builtin"}|${pb.pose_file}`;
  });
  wireBankBar(el, "puppeteer");
  wirePuppeteerEvents(el, st);
}

function wirePuppeteerEvents(el, st) {
  el.querySelector("#pupBypBtn")?.addEventListener("click", () => { st.bypass = !st.bypass; scheduleSaveState(); renderNavRail(); renderActiveModule(); });
  el.querySelector("#pupRefreshPoses")?.addEventListener("click", async () => { PUPPETEER_POSES = []; await ensurePuppeteerPoses(); renderActiveModule(); showToast(`Loaded ${PUPPETEER_POSES.length} poses`); });
  el.querySelector("#pupMaster")?.addEventListener("input", e => { st.master_strength = Number(e.target.value); scheduleSaveState(); renderActiveModule(); });
  el.querySelector("#pupEnd")?.addEventListener("input", e => { st.ending_step = Number(e.target.value); scheduleSaveState(); renderActiveModule(); });
  el.querySelector("#pupGlobalPose")?.addEventListener("change", e => {
    const [src, ...rest] = (e.target.value || "").split("|");
    st.global_pose_source = src || "builtin";
    st.global_pose_file = rest.join("|") || "";
    scheduleSaveState();
  });
  el.querySelectorAll("[data-pup-box]").forEach(sel => sel.addEventListener("change", () => {
    const bid = Number(sel.dataset.pupBox);
    const [src, ...rest] = (sel.value || "").split("|");
    const file = rest.join("|") || "";
    let entry = st.boxes.find(x => Number(x.id) === bid);
    if (!entry) { entry = { id: bid }; st.boxes.push(entry); }
    entry.pose_source = src || "builtin";
    entry.pose_file = file;
    scheduleSaveState();
  }));
  el.querySelector("#pupAddCnBtn")?.addEventListener("click", () => {
    st.controlnet_slots.push({ enabled: true, type: "pose", source: "stage_canvas", controlnet_name: "None", strength: 0.85, start_percent: 0.0, end_percent: 0.75 });
    scheduleSaveState(); renderActiveModule();
  });
  el.querySelectorAll("[data-cn-del]").forEach(btn => btn.addEventListener("click", () => {
    st.controlnet_slots.splice(Number(btn.dataset.cnDel), 1); scheduleSaveState(); renderActiveModule();
  }));
  el.querySelectorAll("[data-cn-row]").forEach(rowEl => {
    const slot = st.controlnet_slots[Number(rowEl.dataset.cnRow)];
    if (!slot) return;
    rowEl.querySelectorAll("[data-cnf]").forEach(inp => inp.addEventListener("change", () => {
      const f = inp.dataset.cnf;
      if (f === "enabled") slot.enabled = inp.checked;
      else if (["strength", "start_percent", "end_percent"].includes(f)) slot[f] = Number(inp.value) || 0;
      else slot[f] = inp.value;
      scheduleSaveState();
    }));
  });
}

// ── MODULE 7: HOLD MY BEER · MASTER SAMPLER & V8 ENGINE ──
function renderHoldMyBeer(el) {
  const st = STATE.hold_my_beer;
  const presets = ["Auto (Injected)", "1024x1024 (1:1)", "896x1152 (3:4)", "1152x896 (4:3)", "832x1216 (2:3)", "1216x832 (3:2)", "768x1344 (9:16)", "1344x768 (16:9)", "Manual"];
  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Hold My Beer · Master Sampler</h2>
        <span class="ws-pill">${esc(st.topology_state || "AUTO")} · ${esc(st.sampler_name)}</span>
      </div>
    </div>
    ${buildBankBarHtml("hold_my_beer", "HOLD MY BEER BANK")}
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Core Sampling &amp; Resolution</span></div>
        <div class="field-grid-3">
          <div class="field"><label>Steps</label><input type="number" id="hmbSteps" min="1" max="150" value="${esc(st.steps)}"></div>
          <div class="field"><label>CFG</label><input type="number" id="hmbCfg" step="0.1" min="0" max="30" value="${esc(st.cfg)}"></div>
          <div class="field"><label>Denoise</label><input type="number" id="hmbDenoise" step="0.02" min="0" max="1" value="${esc(st.denoise)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>Sampler</label><select id="hmbSampler">${optsHtml(BOOT.samplers || [], st.sampler_name)}</select></div>
          <div class="field"><label>Scheduler</label><select id="hmbSched">${optsHtml(BOOT.schedulers || [], st.scheduler)}</select></div>
        </div>
        <div class="field"><label>Latent Topology</label>
          <div class="seg-group">${["AUTO", "MANUAL", "INGEST"].map(m => `<button type="button" class="seg-btn${st.topology_state === m ? " active" : ""}" data-hmb-topo="${m}">${m}</button>`).join("")}</div>
        </div>
        <div class="field-grid-3">
          <div class="field"><label>Preset</label><select id="hmbResPre">${optsHtml(presets, st.resolution_preset || "Auto (Injected)")}</select></div>
          <div class="field"><label>Width</label><input type="number" id="hmbW" step="64" min="256" max="4096" value="${esc(st.width)}"></div>
          <div class="field"><label>Height</label><input type="number" id="hmbH" step="64" min="256" max="4096" value="${esc(st.height)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>Hi-Res Pass</label><select id="hmbHires">${optsHtml(["OFF", "1.5x", "2.0x"], st.hires_scale || "OFF")}</select></div>
          <div class="field"><label>Tiled VAE</label><div class="toggle-row"><span>Enable (${st.tile_size}px)</span><input type="checkbox" id="hmbTiled"${st.tiled_vae ? " checked" : ""}></div></div>
        </div>
      </div>

      <div class="studio-card">
        <div class="card-head"><span class="card-title">DiT Guidance, NAG/PAG &amp; V8 Multi-Pass</span></div>
        <div class="field-grid-2">
          <div class="toggle-row"><span>FlowMatch Shift</span><input type="checkbox" id="hmbFmOn"${st.flowmatch_shift_enabled ? " checked" : ""}></div>
          <div class="field"><input type="number" id="hmbFmVal" step="0.1" min="0" max="15" value="${esc(st.flowmatch_shift ?? 3.0)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="toggle-row"><span>Embedded Guidance</span><input type="checkbox" id="hmbEgOn"${st.embedded_guidance_enabled ? " checked" : ""}></div>
          <div class="field"><input type="number" id="hmbEgVal" step="0.1" min="0" max="15" value="${esc(st.embedded_guidance ?? 3.5)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="toggle-row"><span>PAG Guidance</span><input type="checkbox" id="hmbPagOn"${st.pag_enabled ? " checked" : ""}></div>
          <div class="field"><input type="number" id="hmbPagVal" step="0.1" min="0" max="10" value="${esc(st.pag_scale ?? 0.0)}"></div>
        </div>
        <div class="toggle-row"><span>NAG (Distilled Negative Attention)</span><input type="checkbox" id="hmbNagOn"${st.nag_enabled ? " checked" : ""}></div>
        <div class="field-grid-3">
          <div class="field"><label>NAG Scale</label><input type="number" id="hmbNagScale" step="0.5" value="${esc(st.nag_scale ?? 5.0)}"></div>
          <div class="field"><label>NAG Alpha</label><input type="number" id="hmbNagAlpha" step="0.05" value="${esc(st.nag_alpha ?? 0.25)}"></div>
          <div class="field"><label>NAG Tau</label><input type="number" id="hmbNagTau" step="0.1" value="${esc(st.nag_tau ?? 2.5)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>V8 Multi-Pass</label><select id="hmbV8Mode">${optsHtml(["AUTO", "FORCE_V8", "OFF"], st.v8_routing_mode || "AUTO")}</select></div>
          <div class="field"><label>Regional Denoise</label><input type="number" id="hmbRegDen" step="0.05" min="0.1" max="1" value="${esc(st.regional_denoise ?? 0.55)}"></div>
        </div>
      </div>
    </div>`;
  wireBankBar(el, "hold_my_beer");
  wireHoldMyBeerEvents(el, st);
}

function wireHoldMyBeerEvents(el, st) {
  el.querySelectorAll("[data-hmb-topo]").forEach(b => b.addEventListener("click", () => { st.topology_state = b.dataset.hmbTopo; scheduleSaveState(); renderActiveModule(); }));
  const bind = (s, ev, fn) => el.querySelector(s)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#hmbSteps", "change", e => { st.steps = Math.max(1, Number(e.target.value) || 25); });
  bind("#hmbCfg", "change", e => { st.cfg = Math.max(0, Number(e.target.value) || 1); });
  bind("#hmbDenoise", "change", e => { st.denoise = Math.max(0, Math.min(1, Number(e.target.value) || 1)); });
  bind("#hmbSampler", "change", e => { st.sampler_name = e.target.value; });
  bind("#hmbSched", "change", e => { st.scheduler = e.target.value; });
  bind("#hmbResPre", "change", e => { st.resolution_preset = e.target.value; });
  bind("#hmbW", "change", e => { st.width = Number(e.target.value) || 1024; });
  bind("#hmbH", "change", e => { st.height = Number(e.target.value) || 1024; });
  bind("#hmbHires", "change", e => { st.hires_scale = e.target.value; });
  bind("#hmbTiled", "change", e => { st.tiled_vae = e.target.checked; });
  bind("#hmbFmOn", "change", e => { st.flowmatch_shift_enabled = e.target.checked; });
  bind("#hmbFmVal", "change", e => { st.flowmatch_shift = Number(e.target.value) || 0; });
  bind("#hmbEgOn", "change", e => { st.embedded_guidance_enabled = e.target.checked; });
  bind("#hmbEgVal", "change", e => { st.embedded_guidance = Number(e.target.value) || 0; });
  bind("#hmbPagOn", "change", e => { st.pag_enabled = e.target.checked; });
  bind("#hmbPagVal", "change", e => { st.pag_scale = Number(e.target.value) || 0; });
  bind("#hmbNagOn", "change", e => { st.nag_enabled = e.target.checked; });
  bind("#hmbNagScale", "change", e => { st.nag_scale = Number(e.target.value) || 5.0; });
  bind("#hmbNagAlpha", "change", e => { st.nag_alpha = Number(e.target.value) || 0.25; });
  bind("#hmbNagTau", "change", e => { st.nag_tau = Number(e.target.value) || 2.5; });
  bind("#hmbV8Mode", "change", e => { st.v8_routing_mode = e.target.value; });
  bind("#hmbRegDen", "change", e => { st.regional_denoise = Number(e.target.value) || 0.55; });
}

// ── MODULE 8: CATFISHIN' · FACE, 6 EXTREMITY PASSES & SALON ──
function getSalonDeckOpts(deckName, stationOrSecId, idKey = "style_id") {
  const deck = BOOT?.catfish_decks?.[deckName] || {};
  const list = deck.stations
    ? (deck.stations.find(s => s.station_id === stationOrSecId)?.styles || [])
    : (deck.sections?.find(s => s.section_id === stationOrSecId)?.cards || []);
  return [{ id: "", label: "None" }, ...list.map(x => ({ id: x[idKey] || x.card_id, label: x.label }))];
}

function salonOptsHtml(items, selected) {
  return items.map(x => `<option value="${esc(x.id)}"${x.id === (selected || "") ? " selected" : ""}>${esc(x.label)}</option>`).join("");
}

function renderCatfishin(el) {
  const st = STATE.catfishin;
  if (!st.passes) st.passes = deepClone(CATFISH_PASS_DEFAULTS);
  if (!st.salon) st.salon = {};
  const yolos = BOOT.yolo_models || BOOT.catfishin_face_models || ["None"];
  const passNames = [["eyes", "Eyes"], ["hands", "Hands"], ["feet", "Feet"], ["hair", "Hair & Head"], ["clothing", "Clothing"], ["anatomy", "Anatomy"]];

  const passCards = passNames.map(([pk, lbl]) => {
    const p = st.passes[pk] || deepClone(CATFISH_PASS_DEFAULTS[pk]);
    st.passes[pk] = p;
    return `
      <div class="item-row" data-cat-pass="${pk}">
        <div class="row-inline">
          <input type="checkbox" data-pf="enabled"${p.enabled ? " checked" : ""}>
          <span class="ws-pill">${lbl}</span>
          ${pk === "eyes" ? `<select data-pf="eye_mode" style="max-width:110px;">${optsHtml(["both", "preserve", "left", "right", "off"], p.eye_mode || "both")}</select>` : ""}
        </div>
        <div class="field"><label>Detector</label><select data-pf="model">${optsHtml(yolos, p.model, true)}</select></div>
        <div class="field-grid-3">
          <div class="field"><label>Denoise</label><input type="number" step="0.02" min="0.05" max="1" data-pf="denoise" value="${esc(p.denoise)}"></div>
          <div class="field"><label>Crop</label><input type="number" step="0.1" min="1" max="5" data-pf="crop_factor" value="${esc(p.crop_factor)}"></div>
          <div class="field"><label>Feather</label><input type="number" min="0" max="64" data-pf="feather" value="${esc(p.feather)}"></div>
        </div>
      </div>`;
  }).join("");

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Catfishin' · Multi-Pass Detailer &amp; Salon</h2>
        <span class="ws-pill${st.bypass ? " warn" : " ok"}">${st.bypass ? "BYPASSED" : "ACTIVE"}</span>
      </div>
      <button type="button" class="btn-sm${st.bypass ? " btn-cyan" : " btn-danger"}" id="catBypBtn">${st.bypass ? "Enable Catfishin'" : "Bypass Catfishin'"}</button>
    </div>
    ${buildBankBarHtml("catfishin", "CATFISHIN' BANK")}
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">Primary Face YOLO &amp; Solver</span></div>
        <div class="field"><label>Face YOLO Model</label><select id="catYolo">${optsHtml(yolos, st.yolo_model, true)}</select></div>
        <div class="field-grid-4">
          <div class="field"><label>Max Faces</label><input type="number" id="catMaxF" min="1" max="10" value="${esc(st.max_faces)}"></div>
          <div class="field"><label>Order</label><select id="catOrder">${optsHtml(["largest_first", "left_to_right"], st.face_order)}</select></div>
          <div class="field"><label>Guide Size</label><input type="number" id="catGuide" step="64" min="256" max="2048" value="${esc(st.guide_size)}"></div>
          <div class="field"><label>Crop</label><input type="number" id="catCrop" step="0.1" min="1" max="6" value="${esc(st.bbox_crop_factor)}"></div>
        </div>
        <div class="field-grid-3">
          <div class="field"><label>Steps</label><input type="number" id="catSteps" min="1" max="50" value="${esc(st.steps)}"></div>
          <div class="field"><label>CFG</label><input type="number" id="catCfg" step="0.1" min="0.5" max="20" value="${esc(st.cfg)}"></div>
          <div class="field"><label>Denoise</label><input type="number" id="catDen" step="0.02" min="0.05" max="1" value="${esc(st.denoise)}"></div>
        </div>
        <div class="field-grid-2">
          <div class="field"><label>Sampler</label><select id="catSamp">${optsHtml(BOOT.samplers || [], st.sampler_name)}</select></div>
          <div class="field"><label>Scheduler</label><select id="catSched">${optsHtml(BOOT.schedulers || [], st.scheduler)}</select></div>
        </div>
      </div>

      <div class="studio-card">
        <div class="card-head"><span class="card-title">Salon Optics, Makeup &amp; Overrides</span></div>
        <div class="field-grid-2">
          <div class="field"><label>Iris Pigment</label><select id="salIris">${salonOptsHtml(getSalonDeckOpts("optics", "iris_master_pigments", "card_id"), st.salon.iris_color)}</select></div>
          <div class="field"><label>Eyeliner</label><select id="salLiner">${salonOptsHtml(getSalonDeckOpts("salon", "station_eyeliner"), st.salon.eyeliner)}</select></div>
          <div class="field"><label>Eyeshadow</label><select id="salShadow">${salonOptsHtml(getSalonDeckOpts("salon", "station_eyeshadow"), st.salon.eyeshadow)}</select></div>
          <div class="field"><label>Lipstick</label><select id="salLips">${salonOptsHtml(getSalonDeckOpts("salon", "station_lipstick"), st.salon.lipstick)}</select></div>
        </div>
        <div class="field"><label>Custom Face Positive Prompt</label><input type="text" id="catPos" value="${esc(st.compiled_positive || "")}" placeholder="Optional face detail tokens…"></div>
        <div class="field"><label>Custom Face Negative Prompt</label><input type="text" id="catNeg" value="${esc(st.compiled_negative || "")}" placeholder="Optional negative tokens…"></div>
      </div>
    </div>
    <div class="studio-card">
      <div class="card-head"><span class="card-title">6-Pass Modular Extremity Detailers</span></div>
      <div class="card-grid-3">${passCards}</div>
    </div>`;
  wireBankBar(el, "catfishin");
  wireCatfishinEvents(el, st);
}

function wireCatfishinEvents(el, st) {
  el.querySelector("#catBypBtn")?.addEventListener("click", () => { st.bypass = !st.bypass; scheduleSaveState(); renderNavRail(); renderActiveModule(); });
  const bind = (s, ev, fn) => el.querySelector(s)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#catYolo", "change", e => { st.yolo_model = e.target.value; });
  bind("#catMaxF", "change", e => { st.max_faces = Number(e.target.value) || 4; });
  bind("#catOrder", "change", e => { st.face_order = e.target.value; });
  bind("#catGuide", "change", e => { st.guide_size = Number(e.target.value) || 1024; });
  bind("#catCrop", "change", e => { st.bbox_crop_factor = Number(e.target.value) || 2.8; });
  bind("#catSteps", "change", e => { st.steps = Number(e.target.value) || 8; });
  bind("#catCfg", "change", e => { st.cfg = Number(e.target.value) || 3.0; });
  bind("#catDen", "change", e => { st.denoise = Number(e.target.value) || 0.30; });
  bind("#catSamp", "change", e => { st.sampler_name = e.target.value; });
  bind("#catSched", "change", e => { st.scheduler = e.target.value; });
  bind("#salIris", "change", e => { st.salon.iris_color = e.target.value; });
  bind("#salLiner", "change", e => { st.salon.eyeliner = e.target.value; });
  bind("#salShadow", "change", e => { st.salon.eyeshadow = e.target.value; });
  bind("#salLips", "change", e => { st.salon.lipstick = e.target.value; });
  bind("#catPos", "input", e => { st.compiled_positive = e.target.value; });
  bind("#catNeg", "input", e => { st.compiled_negative = e.target.value; });
  el.querySelectorAll("[data-cat-pass]").forEach(rowEl => {
    const pk = rowEl.dataset.catPass;
    const p = st.passes[pk];
    rowEl.querySelectorAll("[data-pf]").forEach(inp => inp.addEventListener("change", () => {
      const f = inp.dataset.pf;
      if (f === "enabled") p.enabled = inp.checked;
      else if (f === "eye_mode") { p.eye_mode = inp.value; p.eye_target = inp.value; }
      else if (f === "model") p.model = inp.value;
      else p[f] = Number(inp.value) || 0;
      scheduleSaveState();
    }));
  });
}

// ── MODULE 9: SPIT SHINE · UPSCALE, 20 QUICK CHIPS & DARKROOM ──
function renderSpitShine(el) {
  const st = STATE.spit_shine;
  const spMeta = BOOT.spit_shine || {};
  const chips = spMeta.quick_chips || [];
  if (!st.darkroom) st.darkroom = Object.fromEntries(DARKROOM_SLIDERS.map(([k, , , , , d]) => [k, d]));

  const slidersHtml = DARKROOM_SLIDERS.map(([k, lbl, min, max, step, def]) => {
    const val = st.darkroom[k] !== undefined ? Number(st.darkroom[k]) : def;
    return `<div class="field"><label>${esc(lbl)} <span data-dr-val="${k}">${val.toFixed(step < 1 ? 2 : 0)}</span></label><input type="range" data-dr-key="${k}" min="${min}" max="${max}" step="${step}" value="${val}"></div>`;
  }).join("");

  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Spit Shine · Super-Res &amp; Darkroom</h2>
        <span class="ws-pill${st.bypass ? " warn" : " ok"}">${st.bypass ? "BYPASSED" : "ACTIVE"}</span>
      </div>
      <button type="button" class="btn-sm${st.bypass ? " btn-cyan" : " btn-danger"}" id="spitBypBtn">${st.bypass ? "Enable Spit Shine" : "Bypass Spit Shine"}</button>
    </div>
    ${buildBankBarHtml("spit_shine", "SPIT SHINE BANK")}
    <div class="studio-card">
      <div class="card-head"><span class="card-title">Super-Resolution &amp; Pipeline</span></div>
      <div class="field-grid-4">
        <div class="field"><label>Upscaler Model</label><select id="spitUp">${optsHtml(spMeta.upscale_models || ["None"], st.upscale_model_name, true)}</select></div>
        <div class="field"><label>Target Scale</label><select id="spitScale">${optsHtml(["OFF", "2K", "4K", "8K"], st.target_scale)}</select></div>
        <div class="field"><label>Finishing Stage</label><select id="spitStage">${optsHtml(["RAW", "COLOR", "FINISH"], st.finishing_stage || "FINISH")}</select></div>
        <div class="field"><label>Blend <span id="spitBlendV">${Number(st.blend).toFixed(2)}</span></label><input type="range" id="spitBlend" min="0" max="1" step="0.02" value="${esc(st.blend)}"></div>
      </div>
      <div class="field-grid-3">
        <div class="field"><label>3D .cube LUT</label><select id="spitLut">${optsHtml(BOOT.luts || ["None"], st.lut_name || "None", true)}</select></div>
        <div class="field"><label>Film Grain Size</label><select id="spitGrainSz">${optsHtml(["35mm", "16mm"], st.grain_size || "35mm")}</select></div>
        <div class="field"><label>Letterbox Aspect</label><select id="spitMatte">${optsHtml(["None", "2.39:1", "2.35:1", "1.85:1", "16:9"], st.letterbox_aspect || "None")}</select></div>
      </div>
    </div>
    <div class="studio-card">
      <div class="card-head"><span class="card-title">20 Photographic Quick Chips</span></div>
      <div class="chip-grid">${chips.map(c => `<button type="button" class="look-chip${st.active_chip === c.id ? " active" : ""}" data-spit-chip="${esc(c.id)}">${esc(c.icon || "")} ${esc(c.name)}</button>`).join("")}</div>
    </div>
    <div class="studio-card">
      <div class="card-head"><span class="card-title">Darkroom Grading Sliders</span><button type="button" class="btn-sm" id="spitResetDr">Reset Sliders</button></div>
      <div class="field-grid-4">${slidersHtml}</div>
    </div>`;

  wireBankBar(el, "spit_shine");
  wireSpitShineEvents(el, st, chips);
}

function wireSpitShineEvents(el, st, chips) {
  el.querySelector("#spitBypBtn")?.addEventListener("click", () => { st.bypass = !st.bypass; scheduleSaveState(); renderNavRail(); renderActiveModule(); });
  const bind = (s, ev, fn) => el.querySelector(s)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#spitUp", "change", e => { st.upscale_model_name = e.target.value; });
  bind("#spitScale", "change", e => { st.target_scale = e.target.value; });
  bind("#spitStage", "change", e => { st.finishing_stage = e.target.value; });
  bind("#spitLut", "change", e => { st.lut_name = e.target.value; });
  bind("#spitGrainSz", "change", e => { st.grain_size = e.target.value; });
  bind("#spitMatte", "change", e => { st.letterbox_aspect = e.target.value; });
  el.querySelector("#spitBlend")?.addEventListener("input", e => {
    st.blend = Number(e.target.value);
    const v = el.querySelector("#spitBlendV"); if (v) v.textContent = st.blend.toFixed(2);
    scheduleSaveState();
  });
  el.querySelectorAll("[data-spit-chip]").forEach(btn => btn.addEventListener("click", () => {
    st.active_chip = btn.dataset.spitChip;
    const found = chips.find(c => c.id === st.active_chip);
    if (found?.patch) {
      for (const [k, v] of Object.entries(found.patch)) {
        if (k === "grain_size") st.grain_size = v;
        else if (k === "letterbox_aspect") st.letterbox_aspect = v;
        else st.darkroom[k] = Number(v);
      }
    }
    scheduleSaveState(); renderActiveModule();
  }));
  el.querySelector("#spitResetDr")?.addEventListener("click", () => {
    st.darkroom = Object.fromEntries(DARKROOM_SLIDERS.map(([k, , , , , d]) => [k, d]));
    st.active_chip = "normal"; scheduleSaveState(); renderActiveModule();
  });
  el.querySelectorAll("[data-dr-key]").forEach(inp => inp.addEventListener("input", () => {
    const k = inp.dataset.drKey;
    st.darkroom[k] = Number(inp.value);
    const vEl = el.querySelector(`[data-dr-val="${k}"]`);
    if (vEl) vEl.textContent = Number(inp.value).toFixed(Number(inp.step) < 1 ? 2 : 0);
    scheduleSaveState();
  }));
}

// ── MODULE 10: VAULT & OUTPUT (SSG_VAULT_1 + MONEY SHOT A / B / C) ──
function renderVaultAndOutput(el) {
  const v = STATE.vault, ma = STATE.money_shot_a, mb = STATE.money_shot_b, mc = STATE.money_shot_c;
  el.innerHTML = `
    <div class="ws-header">
      <div class="ws-title-group">
        <h2 class="ws-title">Vault &amp; 3-Stage Money Shot Output</h2>
        <span class="ws-pill">${esc(v.mode.toUpperCase())}</span>
      </div>
    </div>
    ${buildBankBarHtml("money_shot", "MONEY SHOT C BANK")}
    <div class="card-grid-2">
      <div class="studio-card">
        <div class="card-head"><span class="card-title">SSG_Vault_1 · Cache &amp; Playback</span></div>
        <div class="seg-group">
          ${["Buffer", "Playback", "Frozen"].map(m => `<button type="button" class="seg-btn${v.mode === m ? " active" : ""}" data-vault-mode="${m}">${m}</button>`).join("")}
        </div>
        <div class="compat-banner${v.cached_raw ? " ok" : ""}">
          ${v.cached_raw ? `Cached Raw Frame: ${esc(v.cached_raw.filename)} (${esc(v.cached_raw.type)})` : "No cached Tap A raw render captured yet. Run a Full-Rig pass first."}
        </div>
        <div class="row-inline">
          <button type="button" class="btn-sm btn-cyan" id="vaultRunPostBtn"${v.cached_raw ? "" : " disabled"}>▶ Re-Run Post on Vault Frame</button>
          <button type="button" class="btn-sm btn-danger" id="vaultClearBtn"${v.cached_raw ? "" : " disabled"}>Clear Cache</button>
        </div>
        <div class="card-head" style="margin-top:6px;"><span class="card-title">Tap A (Raw) &amp; Tap B (Detailed)</span></div>
        <div class="field-grid-2">
          <div class="field"><label>Tap A Save Mode</label><select id="msAMode">${optsHtml(["preview", "disk"], ma.save_mode)}</select></div>
          <div class="field"><label>Tap B Save Mode</label><select id="msBMode">${optsHtml(["preview", "disk"], mb.save_mode)}</select></div>
        </div>
      </div>

      <div class="studio-card">
        <div class="card-head"><span class="card-title">Money Shot C · Final Disk Export</span></div>
        <div class="field-grid-2">
          <div class="field"><label>Save Mode</label><select id="msCMode">${optsHtml(["disk", "preview"], mc.save_mode)}</select></div>
          <div class="field"><label>Format</label><select id="msCFmt">${optsHtml(["PNG", "WEBP", "JPEG"], mc.format)}</select></div>
        </div>
        <div class="field"><label>Output Subfolder (ComfyUI/output/)</label><input type="text" id="msCSub" value="${esc(mc.subfolder)}"></div>
        <div class="field"><label>Filename Prefix</label><input type="text" id="msCPrefix" value="${esc(mc.filename_prefix)}"></div>
        <div class="field-grid-2">
          <div class="field"><label>Quality</label><input type="number" id="msCQual" min="1" max="100" value="${esc(mc.quality)}"></div>
          <div class="field"><label>PNG Comp (0–9)</label><input type="number" id="msCPng" min="0" max="9" value="${esc(mc.png_compression)}"></div>
        </div>
        <div class="toggle-row"><span>Lossless WebP</span><input type="checkbox" id="msCLossless"${mc.lossless_webp ? " checked" : ""}></div>
        <div class="toggle-row"><span>Embed Workflow Metadata</span><input type="checkbox" id="msCMeta"${mc.embed_metadata ? " checked" : ""}></div>
        <div class="toggle-row"><span>Save Executive Report (.txt)</span><input type="checkbox" id="msCTxt"${mc.save_sidecar_txt ? " checked" : ""}></div>
      </div>
    </div>`;

  wireBankBar(el, "money_shot");
  el.querySelectorAll("[data-vault-mode]").forEach(b => b.addEventListener("click", () => { v.mode = b.dataset.vaultMode; scheduleSaveState(); updateVaultButtonState(); renderActiveModule(); }));
  el.querySelector("#vaultRunPostBtn")?.addEventListener("click", () => queueVaultPostRerun());
  el.querySelector("#vaultClearBtn")?.addEventListener("click", () => { v.cached_raw = null; scheduleSaveState(); updateVaultButtonState(); renderActiveModule(); });
  const bind = (s, ev, fn) => el.querySelector(s)?.addEventListener(ev, e => { fn(e); scheduleSaveState(); });
  bind("#msAMode", "change", e => { ma.save_mode = e.target.value; });
  bind("#msBMode", "change", e => { mb.save_mode = e.target.value; });
  bind("#msCMode", "change", e => { mc.save_mode = e.target.value; });
  bind("#msCFmt", "change", e => { mc.format = e.target.value; });
  bind("#msCSub", "input", e => { mc.subfolder = e.target.value; });
  bind("#msCPrefix", "input", e => { mc.filename_prefix = e.target.value; });
  bind("#msCQual", "change", e => { mc.quality = Number(e.target.value) || 90; });
  bind("#msCPng", "change", e => { mc.png_compression = Number(e.target.value) || 4; });
  bind("#msCLossless", "change", e => { mc.lossless_webp = e.target.checked; });
  bind("#msCMeta", "change", e => { mc.embed_metadata = e.target.checked; });
  bind("#msCTxt", "change", e => { mc.save_sidecar_txt = e.target.checked; });
}

function renderActiveModule() {
  const el = document.getElementById("workspacePane");
  if (!el || !BOOT) return;
  if (ACTIVE_MODULE === "rig_a") renderRigWorkspace(el, "A");
  else if (ACTIVE_MODULE === "rig_b") renderRigWorkspace(el, "B");
  else if (ACTIVE_MODULE === "lip_service") renderLipService(el);
  else if (ACTIVE_MODULE === "mug_shot") renderMugshot(el);
  else if (ACTIVE_MODULE === "copycat") renderCopycat(el);
  else if (ACTIVE_MODULE === "puppeteer") { ensurePuppeteerPoses().then(() => { if (ACTIVE_MODULE === "puppeteer") renderPuppeteer(el); }); renderPuppeteer(el); }
  else if (ACTIVE_MODULE === "hold_my_beer") renderHoldMyBeer(el);
  else if (ACTIVE_MODULE === "catfishin") renderCatfishin(el);
  else if (ACTIVE_MODULE === "spit_shine") renderSpitShine(el);
  else if (ACTIVE_MODULE === "vault_output") renderVaultAndOutput(el);
}

// ── HEADLESS 12-NODE FULL-RIG API GRAPH COMPILER ──
function enrichLoraRow(row, isRegional = false) {
  const meta = (BOOT?.loras || []).find(l => l.name === row.name) || {};
  const anchor = meta.primary_anchor || null;
  const selTrigs = Array.isArray(row.selected_triggers) && row.selected_triggers.length
    ? row.selected_triggers
    : (anchor ? [anchor] : []);
  return {
    id: `stu_${isRegional ? "reg" : "std"}_${Math.random().toString(36).slice(2, 7)}`,
    name: row.name,
    file: row.name,
    enabled: row.enabled !== false,
    model_weight: Number(row.model_weight ?? 1.0),
    clip_weight: Number(row.clip_weight ?? 1.0),
    classification: isRegional ? "Subject/Character" : (meta.classification || row.classification || "Style/Aesthetic"),
    primary_anchor: anchor,
    triggers: meta.triggers || [],
    selected_triggers: selTrigs,
    provenance: meta.provenance || { gender: "unknown", cast: null, is_multi: false },
    context_buckets: meta.context_buckets || { attire: [], scene: [], optics: [] },
  };
}

function buildLipServiceDeck(omni) {
  const lip = STATE.lip_service;
  const framingCards = BOOT?.lip_service?.framing_ratios || [];
  const chosenFrame = framingCards.find(c => c.card_id === lip.framing_ratio);
  const selections = [];
  const lockedSections = [];
  if (lip.framing_ratio && lip.framing_ratio !== "None") {
    selections.push({ card_id: lip.framing_ratio, target_box: 0, locked: true, manual: true });
    if (lip.generator_armed) lockedSections.push("framing_ratios");
  }
  if (lip.vantage && lip.vantage !== "None") {
    selections.push({ card_id: lip.vantage, target_box: 0, locked: true, manual: true });
    if (lip.generator_armed) lockedSections.push("vantage_composition");
  }
  if (lip.base_medium && lip.base_medium !== "None" && lip.generator_armed) lockedSections.push("base_mediums");

  const dnaMap = Object.fromEntries((BOOT?.dna_chars || []).map(d => [d.id, d]));
  const globalDna = lip.global_dna_id && dnaMap[lip.global_dna_id] ? dnaMap[lip.global_dna_id] : null;
  const boxes = (lip.boxes || []).map(b => ({
    ...b,
    dna_payload: b.dna_id && dnaMap[b.dna_id] ? dnaMap[b.dna_id] : null,
  }));
  const posCombined = [lip.positive_prompt, lip.lens_aperture].filter(Boolean).join(", ");
  return {
    bus_lane: LANE_ID,
    upstream_family: omni.family_key || "sdxl_base",
    current: {
      positive_text: posCombined,
      negative_text: lip.negative_prompt || "",
      active_dialect: lip.active_dialect || "AUTO",
      auto_quality: Boolean(lip.auto_quality),
      symbiosis_active: Boolean(lip.generator_armed),
      content_rating: lip.content_rating,
      cast_pairing: lip.cast_pairing,
      chip_state: {
        selections,
        idle_selected_medium: lip.base_medium && lip.base_medium !== "None" ? lip.base_medium : null,
        generator_armed: Boolean(lip.generator_armed),
        symbiosis_active: Boolean(lip.generator_armed),
        content_rating: lip.content_rating,
        cast_pairing: lip.cast_pairing,
        cast_size: lip.cast_size || "AUTO",
      },
      generator_state: {
        is_armed: Boolean(lip.generator_armed),
        mode: lip.harmony_mode ? "harmony" : "chaos",
        harmony_mode: Boolean(lip.harmony_mode),
        cast_size: lip.cast_size || "AUTO",
        locked_sections: lockedSections,
      },
      regional_state: {
        enabled: Boolean(lip.regional_enabled),
        aspect_ratio: chosenFrame?.aspect_ratio || "1:1",
        global_dna_payload: globalDna,
        boxes,
        manifest: { count: boxes.length, boxes, global_dna_payload: globalDna },
      },
    },
  };
}

function buildCatfishSalonConfig() {
  const cat = STATE.catfishin;
  const sal = cat.salon || {};
  const stations = {};
  if (sal.eyeliner) stations.eyeliner = { style: sal.eyeliner };
  if (sal.eyeshadow) stations.eyeshadow = { style: sal.eyeshadow };
  if (sal.lipstick) stations.lipstick = { style: sal.lipstick };
  return {
    bus_lane: LANE_ID,
    extremity_repair: deepClone(cat.passes || CATFISH_PASS_DEFAULTS),
    optics: sal.iris_color ? { iris_master_pigments: [sal.iris_color] } : {},
    salon: stations,
  };
}

function buildSpitShineDeck() {
  const sp = STATE.spit_shine;
  return {
    bus_lane: LANE_ID,
    bypass: Boolean(sp.bypass),
    active_chip: sp.active_chip || "normal",
    lut_name: sp.lut_name || "None",
    grain_size: sp.grain_size || "35mm",
    letterbox_aspect: sp.letterbox_aspect || "None",
    tile_size: Number(sp.tile_size || 512),
    tile_overlap: Number(sp.tile_overlap || 64),
    ...(sp.darkroom || {}),
  };
}

function buildStudioPromptGraph(runSeed) {
  const rig = getActiveRigObj();
  const omni = rig.omnibus, lora = rig.lora;
  const lip = STATE.lip_service, mug = STATE.mug_shot, cc = STATE.copycat, pup = STATE.puppeteer;
  const hmb = STATE.hold_my_beer, cat = STATE.catfishin, sp = STATE.spit_shine;
  const ma = STATE.money_shot_a, mb = STATE.money_shot_b, mc = STATE.money_shot_c;

  const omniDeck = {
    bus_lane: LANE_ID,
    target_model: omni.target_model && omni.target_model !== "AUTO" ? omni.target_model : (omni.family_key || "AUTO"),
    weight_dtype: omni.weight_dtype || "default",
    clip_type: omni.clip_type || "AUTO",
  };
  const loraDeck = {
    bus_lane: LANE_ID,
    active_slot: "A",
    master_strength: Number(lora.master_strength ?? 1.0),
    slots: {
      A: {
        global_loras: (lora.global_loras || []).filter(r => r.name && r.name !== "None").slice(0, 5).map(r => enrichLoraRow(r, false)),
        regional_loras: (lora.regional_loras || []).filter(r => r.name && r.name !== "None").slice(0, 4).map(r => enrichLoraRow(r, true)),
        detailer_loras: (lora.detailer_loras || []).filter(r => r.name && r.name !== "None").slice(0, 3).map(r => enrichLoraRow(r, false)),
      },
    },
  };
  const mugDeck = {
    bus_lane: LANE_ID, bypassed: Boolean(mug.bypass), bypass: Boolean(mug.bypass),
    ingest_mode: mug.ingest_mode || "single", folder_path: mug.folder_path || "",
    target_ratio: mug.target_ratio || "Original", crop_mode: mug.crop_mode || "Center Crop",
    max_res: Number(mug.max_res || 2048), auto_segment_mode: mug.auto_segment_mode || "None / Manual Only",
    mask_grow_pixels: Number(mug.mask_grow_pixels || 6), mask_feather_radius: Number(mug.mask_feather_radius || 8),
    invert_mask: Boolean(mug.invert_mask), encode_mask_to_latent: Boolean(mug.encode_mask_to_latent),
  };
  const ccDeck = {
    bus_lane: LANE_ID, bypassed: Boolean(cc.bypass), upstream_family: omni.family_key || "sdxl_base",
    arch_override: cc.arch_override || "AUTO", active_slot: "A",
    slots: { A: { fusion_strategy: cc.fusion_strategy || "Weighted Concatenation", slots: cc.slots || makeDefaultCopycatSlots() } },
  };
  const pupBoxes = [];
  if (pup.global_pose_file) pupBoxes.push({ id: 0, z_index: 0, coords: [0, 0, 1, 1], pose_file: pup.global_pose_file, pose_source: pup.global_pose_source || "builtin" });
  for (const lb of lip.boxes || []) {
    const pb = (pup.boxes || []).find(x => Number(x.id) === Number(lb.id));
    if (pb?.pose_file) pupBoxes.push({ id: lb.id, depth: lb.depth || "FG", coords: lb.coords || [0, 0, 1, 1], pose_file: pb.pose_file, pose_source: pb.pose_source || "builtin" });
  }
  const pupDeck = { bus_lane: LANE_ID, active_slot: "A", slots: pup.controlnet_slots || [], boxes: pupBoxes, width: Number(hmb.width || 1024), height: Number(hmb.height || 1024) };

  const hmbDeck = {
    bus_lane: LANE_ID, target_model: omni.family_key || "sdxl_base",
    topology_state: hmb.topology_state || "AUTO", tiled_vae: Boolean(hmb.tiled_vae), use_tiled_vae: Boolean(hmb.tiled_vae),
    tile_size: Number(hmb.tile_size || 512), vae_tile_size: Number(hmb.tile_size || 512),
    flowmatch_shift: Number(hmb.flowmatch_shift ?? 3.0), flowmatch_shift_enabled: Boolean(hmb.flowmatch_shift_enabled),
    embedded_guidance: Number(hmb.embedded_guidance ?? 3.5), embedded_guidance_enabled: Boolean(hmb.embedded_guidance_enabled),
    pag_enabled: Boolean(hmb.pag_enabled), pag_scale: Number(hmb.pag_scale ?? 0.0),
    nag_enabled: Boolean(hmb.nag_enabled), nag_scale: Number(hmb.nag_scale ?? 5.0),
    nag_alpha: Number(hmb.nag_alpha ?? 0.25), nag_tau: Number(hmb.nag_tau ?? 2.5),
    v8_routing_mode: hmb.v8_routing_mode || "AUTO", regional_denoise: Number(hmb.regional_denoise ?? 0.55),
  };

  return assembleTwelveNodeGraph(runSeed, omni, omniDeck, loraDeck, lip, buildLipServiceDeck(omni), mug, mugDeck, cc, ccDeck, pup, pupDeck, hmb, hmbDeck, cat, sp, ma, mb, mc);
}

function assembleTwelveNodeGraph(runSeed, omni, omniDeck, loraDeck, lip, lipDeck, mug, mugDeck, cc, ccDeck, pup, pupDeck, hmb, hmbDeck, cat, sp, ma, mb, mc) {
  const msADeck = { bus_lane: LANE_ID, target_lane: LANE_ID, save_mode: ma.save_mode || "preview", subfolder: ma.subfolder || "studio/raw", filename_prefix: ma.filename_prefix || "SSG_RAW_%date:yyyyMMdd_HHmmss%", format: ma.format || "PNG", quality: Number(ma.quality || 90), embed_metadata: false, save_sidecar_txt: false };
  const msBDeck = { bus_lane: LANE_ID, target_lane: LANE_ID, save_mode: mb.save_mode || "preview", subfolder: mb.subfolder || "studio/detailed", filename_prefix: mb.filename_prefix || "SSG_DET_%date:yyyyMMdd_HHmmss%", format: mb.format || "PNG", quality: Number(mb.quality || 90), embed_metadata: false, save_sidecar_txt: false };
  const msCDeck = {
    bus_lane: LANE_ID, target_lane: LANE_ID,
    save_mode: mc.save_mode || "disk", subfolder: mc.subfolder || "studio/%date:yyyy-MM-dd%",
    filename_prefix: mc.filename_prefix || "SSG_%model%_%date:yyyyMMdd_HHmmss%",
    format: mc.format === "JPG" ? "JPEG" : (mc.format || "PNG"),
    quality: Number(mc.quality || 90), lossless_webp: Boolean(mc.lossless_webp),
    png_compression: Number(mc.png_compression ?? 4),
    embed_metadata: Boolean(mc.embed_metadata), save_sidecar_txt: Boolean(mc.save_sidecar_txt),
  };

  return {
    "1": {
      class_type: "SSGModelOmnibus",
      inputs: {
        target_socket: TARGET_SOCKET, model_name: omni.model_name,
        clip_name1: omni.clip_name1 || "None", clip_name2: omni.clip_name2 || "None", clip_name3: omni.clip_name3 || "None",
        vae_name: omni.vae_name || "None", audio_vae_name: omni.audio_vae_name || "None",
        deck_config: JSON.stringify(omniDeck),
      },
    },
    "2": {
      class_type: "SSGLoraToolbox",
      inputs: { target_socket: TARGET_SOCKET, deck_config: JSON.stringify(loraDeck), model: ["1", 0], clip: ["1", 1] },
    },
    "3": {
      class_type: "SSGLipService",
      inputs: {
        target_socket: TARGET_SOCKET, positive_prompt: lip.positive_prompt || "", negative_prompt: lip.negative_prompt || "",
        deck_config: JSON.stringify(lipDeck), auto_quality: Boolean(lip.auto_quality), seed: Number(runSeed),
        model: ["2", 0], clip: ["2", 1],
      },
    },
    "4": {
      class_type: "SSGMugshot",
      inputs: { target_socket: TARGET_SOCKET, image: mug.image || "None", deck_config: JSON.stringify(mugDeck), custom_mask_data: "", vae: ["1", 2] },
    },
    "5": {
      class_type: "SSGCopycat",
      inputs: {
        target_socket: TARGET_SOCKET, master_strength: Number(cc.master_strength ?? 1.0),
        execution_mode: cc.execution_mode || "Mode A (Regional)", deck_config: JSON.stringify(ccDeck),
        model: ["2", 0], positive: ["3", 1], vae: ["1", 2],
      },
    },
    "6": {
      class_type: "SSGPuppeteer",
      inputs: {
        target_socket: TARGET_SOCKET, bypass: Boolean(pup.bypass),
        master_strength: Number(pup.master_strength ?? 1.0), ending_step: Number(pup.ending_step ?? 0.60),
        deck_config: JSON.stringify(pupDeck),
        model: ["5", 0], positive: ["5", 1], negative: ["3", 2], image_ref: ["4", 0], vae: ["1", 2],
      },
    },
    "7": {
      class_type: "SSGHoldMyBeer",
      inputs: {
        target_socket: TARGET_SOCKET, hires_scale: hmb.hires_scale || "OFF",
        latent_source: hmb.topology_state !== "INGEST", resolution_mode: hmb.topology_state === "AUTO",
        resolution_preset: hmb.resolution_preset || "Auto (Injected)",
        width: Number(hmb.width || 1024), height: Number(hmb.height || 1024), batch_size: 1,
        seed: Number(runSeed), steps: Number(hmb.steps), cfg: Number(hmb.cfg),
        sampler_name: hmb.sampler_name, scheduler: hmb.scheduler, denoise: Number(hmb.denoise),
        deck_config: JSON.stringify(hmbDeck),
        model: ["6", 0], positive: ["6", 1], negative: ["6", 2], clip: ["3", 3], latent_image: ["4", 2], vae: ["1", 2], seed_in: ["3", 4],
      },
    },
    "8": { class_type: "SSGMoneyShot", inputs: { target_socket: TARGET_SOCKET, deck_config: JSON.stringify(msADeck), image: ["7", 0] } },
    "9": {
      class_type: "SSGCatfishin",
      inputs: {
        target_socket: TARGET_SOCKET, bypass: Boolean(cat.bypass), yolo_model: cat.yolo_model || "None",
        max_faces: Number(cat.max_faces || 4), face_order: cat.face_order || "largest_first",
        guide_size: Number(cat.guide_size || 1024), bbox_crop_factor: Number(cat.bbox_crop_factor || 2.8),
        bbox_dilation: Number(cat.bbox_dilation ?? 8), feather: Number(cat.feather ?? 8),
        steps: Number(cat.steps), cfg: Number(cat.cfg), denoise: Number(cat.denoise),
        sampler_name: cat.sampler_name, scheduler: cat.scheduler, seed: Number(runSeed),
        compiled_positive: cat.compiled_positive || "", compiled_negative: cat.compiled_negative || "",
        salon_config: JSON.stringify(buildCatfishSalonConfig()),
        image: ["7", 0], model: ["6", 0], clip: ["3", 3], vae: ["1", 2], seed_in: ["3", 4],
      },
    },
    "10": { class_type: "SSGMoneyShot", inputs: { target_socket: TARGET_SOCKET, deck_config: JSON.stringify(msBDeck), image: ["9", 0] } },
    "11": {
      class_type: "SSGSpitShine",
      inputs: {
        target_socket: TARGET_SOCKET, image: ["9", 0],
        upscale_model_name: sp.upscale_model_name || "None", target_scale: sp.target_scale || "2K",
        finishing_stage: sp.finishing_stage || "FINISH", blend: Number(sp.blend ?? 1.0),
        deck_config: JSON.stringify(buildSpitShineDeck()), lut_name: sp.lut_name || "None",
      },
    },
    "12": { class_type: "SSGMoneyShot", inputs: { target_socket: TARGET_SOCKET, deck_config: JSON.stringify(msCDeck), image: ["11", 0] } },
  };
}

function buildVaultPostGraph(runSeed, stagedFilename) {
  const full = buildStudioPromptGraph(runSeed);
  const mugVaultDeck = { bus_lane: LANE_ID, bypassed: false, bypass: false, ingest_mode: "single", target_ratio: "Original", crop_mode: "Center Crop", max_res: 4096, auto_segment_mode: "None / Manual Only" };
  return {
    "1": full["1"],
    "2": full["2"],
    "4": {
      class_type: "SSGMugshot",
      inputs: { target_socket: TARGET_SOCKET, image: stagedFilename, deck_config: JSON.stringify(mugVaultDeck), custom_mask_data: "", vae: ["1", 2] },
    },
    "9": {
      ...full["9"],
      inputs: { ...full["9"].inputs, image: ["4", 0], model: ["2", 0], clip: ["2", 1], vae: ["1", 2], seed_in: undefined },
    },
    "10": full["10"],
    "11": full["11"],
    "12": full["12"],
  };
}

function updateVaultButtonState() {
  const btn = document.getElementById("vaultRerunBtn");
  if (btn) btn.disabled = !STATE.vault?.cached_raw;
}

async function dispatchPromptGraph(graph) {
  // Strip undefined optional inputs cleanly
  for (const node of Object.values(graph)) {
    for (const [k, v] of Object.entries(node.inputs || {})) {
      if (v === undefined) delete node.inputs[k];
    }
  }
  const res = await fetch("/prompt", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: graph, client_id: CLIENT_ID }),
  });
  const json = await res.json();
  if (!res.ok || json.error) throw new Error(json.error?.message || json.error || `HTTP ${res.status}`);
  if (json.prompt_id) ACTIVE_PROMPTS.add(json.prompt_id);
  return json;
}

async function queueVaultPostRerun() {
  const cached = STATE.vault?.cached_raw;
  if (!cached) { showToast("No cached Tap A raw image in Vault", true); return; }
  const rig = getActiveRigObj();
  if (!rig.omnibus.model_name || rig.omnibus.model_name === "None") { showToast("Select a model in the active Rig first", true); return; }
  try {
    const stRes = await fetch("/ssg/studio/stage_vault", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cached),
    });
    const stJson = await stRes.json();
    if (!stRes.ok || stJson.status !== "success") throw new Error(stJson.error || `HTTP ${stRes.status}`);
    const runSeed = STATE.lip_service.seed_locked ? Number(STATE.lip_service.seed) : randomSeed();
    const graph = buildVaultPostGraph(runSeed, stJson.staged_filename);
    await dispatchPromptGraph(graph);
    startCrtTimer();
    document.getElementById("generateBtn")?.classList.add("busy");
    showToast("Queued Vault Post-Processing Pass (Nodes 9–12)");
  } catch (err) {
    showToast(`Vault Playback failed: ${err.message}`, true);
  }
}

async function queueGenerate() {
  if ((STATE.vault?.mode === "Playback" || STATE.vault?.mode === "Frozen") && STATE.vault?.cached_raw) {
    return queueVaultPostRerun();
  }
  const rig = getActiveRigObj();
  if (!rig.omnibus.model_name || rig.omnibus.model_name === "None") {
    showToast(`Select a model in Rig ${STATE.active_rig} first`, true);
    return;
  }
  const count = Math.max(1, Math.min(50, Number(BATCH_COUNT) || 1));
  try {
    for (let i = 0; i < count; i++) {
      const runSeed = STATE.lip_service.seed_locked ? Number(STATE.lip_service.seed) : randomSeed();
      if (!STATE.lip_service.seed_locked) STATE.lip_service.seed = runSeed;
      const graph = buildStudioPromptGraph(runSeed);
      await dispatchPromptGraph(graph);
    }
    startCrtTimer();
    document.getElementById("generateBtn")?.classList.add("busy");
    showToast(`Queued ${count}× Rig ${STATE.active_rig} Full-Rig Render${count > 1 ? "s" : ""}`);
  } catch (err) {
    showToast(`Queue failed: ${err.message}`, true);
  }
}

async function cancelQueue() {
  try {
    await fetch("/interrupt", { method: "POST" });
    ACTIVE_PROMPTS.clear();
    stopCrtTimer();
    document.getElementById("generateBtn")?.classList.remove("busy");
    setProgressUi("INTERRUPTED", 0, 0);
    showToast("Interrupted active execution");
  } catch (err) {
    showToast(`Cancel error: ${err.message}`, true);
  }
}

// ── LIVE PROGRESS, 3-TAP MONITOR & LIFECYCLE-SAFE WEBSOCKET ──
function setProgressUi(label, val, max) {
  const nEl = document.getElementById("progressNode");
  const sEl = document.getElementById("progressStep");
  const fEl = document.getElementById("progressFill");
  if (nEl) nEl.textContent = label || "IDLE · READY";
  const pct = max > 0 ? Math.min(100, Math.round((val / max) * 100)) : 0;
  if (sEl) sEl.textContent = max > 0 ? `Step ${val}/${max} (${pct}%)` : "0 / 0";
  if (fEl) fEl.style.width = `${pct}%`;
}

function makeViewUrl(imgObj) {
  const q = new URLSearchParams({
    filename: imgObj.filename || "",
    subfolder: imgObj.subfolder || "",
    type: imgObj.type || "temp",
    t: String(Date.now()),
  });
  return `/view?${q.toString()}`;
}

function updateTapPreview(tapKey, imgObj) {
  if (!imgObj || !imgObj.filename) return;
  const url = makeViewUrl(imgObj);
  const reportUrl = imgObj.type === "output"
    ? `/ssg/studio/report?${new URLSearchParams({ subfolder: imgObj.subfolder || "", filename: imgObj.filename }).toString()}`
    : null;
  TAPS[tapKey] = { ...imgObj, image_url: url, report_url: reportUrl, has_report: Boolean(reportUrl && STATE.money_shot_c.save_sidecar_txt) };

  const frame = document.getElementById(`tap${tapKey}Frame`);
  const badge = document.getElementById(`tap${tapKey}Badge`);
  if (frame) {
    frame.innerHTML = `<img src="${esc(url)}" alt="Tap ${tapKey}">`;
    frame.onclick = () => {
      const list = ["A", "B", "C"].map(k => TAPS[k]).filter(Boolean);
      const idx = list.findIndex(x => x.image_url === url);
      openLightboxWithList(list, Math.max(0, idx));
    };
  }
  if (badge) badge.textContent = imgObj.filename.slice(-22);

  if (tapKey === "A" && STATE.vault.mode !== "Frozen") {
    STATE.vault.cached_raw = { filename: imgObj.filename, subfolder: imgObj.subfolder || "", type: imgObj.type || "temp" };
    updateVaultButtonState();
    scheduleSaveState();
  }
  if (tapKey === "C") {
    const repBtn = document.getElementById("tapCReportBtn");
    if (repBtn) {
      repBtn.hidden = !TAPS.C.has_report;
      repBtn.onclick = () => openReportUrl(TAPS.C.report_url);
    }
  }
}

function setWsDot(cls) {
  const dot = document.getElementById("wsDot");
  if (!dot) return;
  dot.classList.remove("online", "error");
  if (cls) dot.classList.add(cls);
}

function disconnectStudioWs() {
  clearTimeout(WS_RECONNECT_TIMER);
  WS_RECONNECT_TIMER = null;
  if (STUDIO_WS) {
    try { STUDIO_WS.onclose = null; STUDIO_WS.close(); } catch (_) {}
    STUDIO_WS = null;
  }
}

function connectStudioWs() {
  if (document.hidden) return;
  disconnectStudioWs();
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws?clientId=${encodeURIComponent(CLIENT_ID)}`);
  STUDIO_WS = ws;

  ws.onopen = () => setWsDot("online");
  ws.onerror = () => setWsDot("error");
  ws.onclose = () => {
    setWsDot("");
    if (!document.hidden) WS_RECONNECT_TIMER = setTimeout(connectStudioWs, 2200);
  };
  ws.onmessage = (ev) => {
    if (typeof ev.data !== "string") return;
    let msg;
    try { msg = JSON.parse(ev.data); } catch (_) { return; }
    const { type, data } = msg || {};
    if (type === "execution_start") {
      startCrtTimer();
      setProgressUi("STARTING PIPELINE…", 0, 1);
    } else if (type === "executing") {
      const nid = data?.node;
      if (nid == null) {
        if (data?.prompt_id) ACTIVE_PROMPTS.delete(data.prompt_id);
        stopCrtTimer();
        document.getElementById("generateBtn")?.classList.remove("busy");
        setProgressUi("COMPLETE · READY", 1, 1);
        if (!document.getElementById("galleryDrawer")?.hidden) refreshStudioGallery();
      } else {
        setProgressUi(`RUNNING: ${NODE_LABELS[String(nid)] || `Node ${nid}`}`, 0, 0);
      }
    } else if (type === "progress") {
      const nid = String(data?.node || "");
      setProgressUi(NODE_LABELS[nid] || "SAMPLING…", Number(data?.value || 0), Number(data?.max || 0));
    } else if (type === "executed") {
      const nid = String(data?.node || "");
      const imgs = data?.output?.images || [];
      if (imgs.length) {
        if (nid === "8") updateTapPreview("A", imgs[0]);
        else if (nid === "10") updateTapPreview("B", imgs[0]);
        else if (nid === "12") updateTapPreview("C", imgs[0]);
      }
    } else if (type === "execution_error") {
      stopCrtTimer();
      document.getElementById("generateBtn")?.classList.remove("busy");
      setProgressUi("ERROR", 0, 0);
      showToast(`Execution Error (${data?.node_type || "Node"}): ${data?.exception_message || "Failed"}`, true);
    } else if (type === "execution_interrupted") {
      stopCrtTimer();
      document.getElementById("generateBtn")?.classList.remove("busy");
      setProgressUi("INTERRUPTED", 0, 0);
    }
  };
}

// ── ZOOM / PAN LIGHTBOX, EXECUTIVE REPORT & STUDIO GALLERY ──
function attachZoomPan(stageEl, imgEl) {
  if (!stageEl || !imgEl) return { reset() {} };
  imgEl.draggable = false;
  let s = 1, tx = 0, ty = 0, dragging = false, sx = 0, sy = 0, stx = 0, sty = 0;
  const apply = (anim = false) => {
    imgEl.style.transition = anim ? "transform 0.16s ease-out" : "none";
    imgEl.style.transform = `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) scale(${s.toFixed(3)})`;
    imgEl.style.cursor = s > 1.02 ? (dragging ? "grabbing" : "grab") : "zoom-in";
  };
  const reset = (anim = false) => { s = 1; tx = 0; ty = 0; dragging = false; apply(anim); };
  stageEl.addEventListener("wheel", (e) => {
    if (e.target.closest(".lb-nav")) return;
    e.preventDefault();
    const ns = Math.max(1, Math.min(6, s * (e.deltaY < 0 ? 1.18 : 1 / 1.18)));
    if (ns <= 1.01) { reset(false); return; }
    const r = stageEl.getBoundingClientRect();
    const px = e.clientX - (r.left + r.width / 2), py = e.clientY - (r.top + r.height / 2);
    tx = px - ((px - tx) / s) * ns; ty = py - ((py - ty) / s) * ns; s = ns; apply(false);
  }, { passive: false });
  stageEl.addEventListener("dblclick", (e) => {
    if (e.target.closest(".lb-nav")) return;
    if (s > 1.05) { reset(true); return; }
    s = 2.5; tx = 0; ty = 0; apply(true);
  });
  stageEl.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || s <= 1.02 || e.target.closest(".lb-nav")) return;
    e.preventDefault(); dragging = true; sx = e.clientX; sy = e.clientY; stx = tx; sty = ty; apply(false);
  });
  window.addEventListener("mousemove", (e) => { if (!dragging) return; tx = stx + (e.clientX - sx); ty = sty + (e.clientY - sy); apply(false); });
  window.addEventListener("mouseup", () => { if (!dragging) return; dragging = false; apply(false); });
  return { reset };
}

function openLightboxWithList(list, idx = 0) {
  if (!list || !list.length) return;
  LIGHTBOX_LIST = list;
  LIGHTBOX_IDX = ((idx % list.length) + list.length) % list.length;
  renderLightboxFrame();
  document.getElementById("lightboxModal").hidden = false;
}

function renderLightboxFrame() {
  const item = LIGHTBOX_LIST[LIGHTBOX_IDX];
  if (!item) return;
  LIGHTBOX_ZOOM?.reset(false);
  document.getElementById("lbFilename").textContent = item.filename || "Preview";
  document.getElementById("lbSubfolder").textContent = item.subfolder || item.type || "studio";
  document.getElementById("lbImage").src = item.image_url;
  const repBtn = document.getElementById("lbReportBtn");
  if (repBtn) repBtn.hidden = !(item.has_report && item.report_url);
}

async function openReportUrl(url) {
  if (!url) return;
  try {
    const res = await fetch(url, { cache: "no-store" });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
    document.getElementById("reportTitle").textContent = json.filename || "Executive Report";
    document.getElementById("reportContent").textContent = json.report || "";
    document.getElementById("reportModal").hidden = false;
  } catch (err) {
    showToast(`Report unavailable: ${err.message}`, true);
  }
}

function getGalleryRootsQuery() {
  const rawSub = String(STATE.money_shot_c?.subfolder || "studio").replace(/\\/g, "/");
  const firstSeg = rawSub.split("/")[0]?.replace(/%[^%]+%/g, "").trim();
  const roots = new Set(["studio", "test"]);
  if (firstSeg && /^[a-zA-Z0-9_\- ]+$/.test(firstSeg)) roots.add(firstSeg);
  return Array.from(roots).join(",");
}

async function refreshStudioGallery() {
  try {
    const res = await fetch(`/ssg/studio/gallery?roots=${encodeURIComponent(getGalleryRootsQuery())}`, { cache: "no-store" });
    if (!res.ok) return;
    GALLERY_DATA = await res.json();
    if (GALLERY_FOLDER !== "ALL" && !(GALLERY_DATA.folders || []).includes(GALLERY_FOLDER)) GALLERY_FOLDER = "ALL";
    renderStudioGallery();
  } catch (_) {}
}

function renderStudioGallery() {
  const fBar = document.getElementById("galleryFolders");
  const grid = document.getElementById("galleryGrid");
  if (!fBar || !grid) return;
  const all = GALLERY_DATA.images || [];
  const visible = GALLERY_FOLDER === "ALL" ? all : all.filter(i => i.subfolder === GALLERY_FOLDER);
  fBar.innerHTML = [`<button type="button" class="chip-btn${GALLERY_FOLDER === "ALL" ? " active" : ""}" data-gf="ALL">All (${all.length})</button>`]
    .concat((GALLERY_DATA.folders || []).map(f => `<button type="button" class="chip-btn${GALLERY_FOLDER === f ? " active" : ""}" data-gf="${esc(f)}">${esc(f)}</button>`))
    .join("");
  fBar.querySelectorAll("[data-gf]").forEach(b => b.addEventListener("click", () => { GALLERY_FOLDER = b.dataset.gf; renderStudioGallery(); }));

  grid.innerHTML = visible.length
    ? visible.map((img, i) => `<div class="gal-card" data-gi="${i}"><img loading="lazy" src="${esc(img.image_url)}" alt="${esc(img.filename)}"><div class="gal-meta">${esc(img.filename)}</div></div>`).join("")
    : `<div class="tap-empty" style="grid-column:1/-1;">No outputs found in ComfyUI/output/(studio|test).</div>`;
  grid.querySelectorAll("[data-gi]").forEach(c => c.addEventListener("click", () => openLightboxWithList(visible, Number(c.dataset.gi))));
}

// ── OFFLINE MANUALS & COMPLETE BUILD LOG VIEWER (?) ──
function renderMarkdown(md) {
  let html = esc(md || "");
  html = html.replace(/```[\s\S]*?```/g, m => `<pre><code>${m.replace(/^```[^\n]*\n?/, "").replace(/```$/, "")}</code></pre>`);
  html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  html = html.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  html = html.replace(/^# (.+)$/gm, "<h1>$1</h1>");
  html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/^- (.+)$/gm, "<li>$1</li>");
  html = html.replace(/\n{2,}/g, "</p><p>");
  return `<p>${html}</p>`;
}

async function openDocsModal() {
  document.getElementById("docsModal").hidden = false;
  if (!DOCS_CACHE) {
    const entries = [];
    const [modRes, suiteRes] = await Promise.all([
      fetch("/ssg/docs", { cache: "no-store" }).catch(() => null),
      fetch("/ssg/suite/docs", { cache: "no-store" }).catch(() => null),
    ]);
    if (modRes?.ok) {
      const d = await modRes.json();
      if (d.modules_manual) entries.push({ id: "mod_manual", title: "Pack 2 · Master Manual", body: d.modules_manual });
      if (d.matrix_doc) entries.push({ id: "matrix_doc", title: "59-Model NetHub Matrix", body: d.matrix_doc });
      if (d.build_log) entries.push({ id: "build_log", title: "Complete V4 Build Log", body: d.build_log });
      if (d.modules_readme) entries.push({ id: "mod_readme", title: "Pack 2 · README", body: d.modules_readme });
      for (const m of d.modules || []) entries.push({ id: `m_${m.id}`, title: `Module · ${m.title}`, body: m.manual });
    }
    if (suiteRes?.ok) {
      const s = await suiteRes.json();
      if (s.manual) entries.push({ id: "suite_manual", title: "Pack 1 · Smart Suite Manual", body: s.manual });
      if (s.hud_guide) entries.push({ id: "suite_hud", title: "Pack 1 · Smart HUD Guide", body: s.hud_guide });
    }
    DOCS_CACHE = entries;
  }
  renderDocsSidebar("");
  if (DOCS_CACHE.length) selectDocEntry(DOCS_CACHE[0].id);
}

function renderDocsSidebar(filterText) {
  const sb = document.getElementById("docsSidebar");
  if (!sb || !DOCS_CACHE) return;
  const q = (filterText || "").toLowerCase().trim();
  const list = q ? DOCS_CACHE.filter(d => d.title.toLowerCase().includes(q) || (d.body || "").toLowerCase().includes(q)) : DOCS_CACHE;
  sb.innerHTML = list.map(d => `<button type="button" class="doc-nav-btn" data-doc-id="${esc(d.id)}">${esc(d.title)}</button>`).join("")
    || `<div class="tap-empty">No matching docs</div>`;
  sb.querySelectorAll("[data-doc-id]").forEach(b => b.addEventListener("click", () => selectDocEntry(b.dataset.docId)));
}

function selectDocEntry(id) {
  const entry = (DOCS_CACHE || []).find(d => d.id === id);
  document.querySelectorAll(".doc-nav-btn").forEach(b => b.classList.toggle("active", b.dataset.docId === id));
  const c = document.getElementById("docsContent");
  if (c) c.innerHTML = entry ? renderMarkdown(entry.body) : "Document not found.";
}

// ── GLOBAL CONTROLS, VISIBILITY LIFECYCLE & BOOTSTRAP ──
function wireGlobalControls() {
  document.querySelectorAll("[data-rig]").forEach(btn => btn.addEventListener("click", () => {
    STATE.active_rig = btn.dataset.rig;
    scheduleSaveState(); updateTopBarRig(); renderNavRail();
    if (ACTIVE_MODULE === "rig_a" || ACTIVE_MODULE === "rig_b") renderActiveModule();
    showToast(`Active Rig: RIG ${STATE.active_rig}`);
  }));

  document.querySelectorAll("[data-meter]").forEach(box => box.addEventListener("click", () => {
    const k = box.dataset.meter;
    if (k === "temp") HUD_UNITS.temp = HUD_UNITS.temp === "c" ? "f" : "c";
    else HUD_UNITS[k] = HUD_UNITS[k] === "pct" ? "alt" : "pct";
    if (HUD_LAST_DATA) renderHudMetrics(HUD_LAST_DATA);
  }));

  document.getElementById("hudPctToggle")?.addEventListener("click", (e) => {
    HUD_HIDE_VALS = !HUD_HIDE_VALS;
    e.currentTarget.classList.toggle("active", !HUD_HIDE_VALS);
    document.getElementById("hudMeters")?.classList.toggle("hide-vals", HUD_HIDE_VALS);
  });

  document.getElementById("purgeRamBtn")?.addEventListener("click", () => triggerPurge(true, false));
  document.getElementById("purgeBothBtn")?.addEventListener("click", () => triggerPurge(true, true));
  document.getElementById("purgeVramBtn")?.addEventListener("click", () => triggerPurge(false, true));

  const batchInp = document.getElementById("batchInput");
  const setBatch = (v) => { BATCH_COUNT = Math.max(1, Math.min(50, Number(v) || 1)); if (batchInp) batchInp.value = String(BATCH_COUNT); };
  document.getElementById("batchDecBtn")?.addEventListener("click", () => setBatch(BATCH_COUNT - 1));
  document.getElementById("batchIncBtn")?.addEventListener("click", () => setBatch(BATCH_COUNT + 1));
  batchInp?.addEventListener("change", e => setBatch(e.target.value));

  document.getElementById("generateBtn")?.addEventListener("click", queueGenerate);
  document.getElementById("cancelBtn")?.addEventListener("click", cancelQueue);
  document.getElementById("vaultRerunBtn")?.addEventListener("click", queueVaultPostRerun);

  document.querySelectorAll("[data-view]").forEach(btn => btn.addEventListener("click", () => {
    MONITOR_VIEW = btn.dataset.view;
    document.querySelectorAll("[data-view]").forEach(b => b.classList.toggle("active", b.dataset.view === MONITOR_VIEW));
    document.getElementById("monitorStage")?.classList.toggle("compare-mode", MONITOR_VIEW === "compare");
  }));

  document.getElementById("galleryBtn")?.addEventListener("click", () => { document.getElementById("galleryDrawer").hidden = false; refreshStudioGallery(); });
  document.getElementById("galleryCloseBtn")?.addEventListener("click", () => { document.getElementById("galleryDrawer").hidden = true; });
  document.getElementById("galleryRefreshBtn")?.addEventListener("click", refreshStudioGallery);

  document.getElementById("docsBtn")?.addEventListener("click", openDocsModal);
  document.getElementById("docsCloseBtn")?.addEventListener("click", () => { document.getElementById("docsModal").hidden = true; });
  document.getElementById("docsSearchInput")?.addEventListener("input", e => renderDocsSidebar(e.target.value));

  LIGHTBOX_ZOOM = attachZoomPan(document.getElementById("lightboxStage"), document.getElementById("lbImage"));
  document.getElementById("lbCloseBtn")?.addEventListener("click", () => { document.getElementById("lightboxModal").hidden = true; });
  document.getElementById("lbResetZoomBtn")?.addEventListener("click", () => LIGHTBOX_ZOOM?.reset(true));
  document.getElementById("lbPrevBtn")?.addEventListener("click", () => { LIGHTBOX_IDX = (LIGHTBOX_IDX - 1 + LIGHTBOX_LIST.length) % LIGHTBOX_LIST.length; renderLightboxFrame(); });
  document.getElementById("lbNextBtn")?.addEventListener("click", () => { LIGHTBOX_IDX = (LIGHTBOX_IDX + 1) % LIGHTBOX_LIST.length; renderLightboxFrame(); });
  document.getElementById("lbReportBtn")?.addEventListener("click", () => openReportUrl(LIGHTBOX_LIST[LIGHTBOX_IDX]?.report_url));

  document.getElementById("reportCloseBtn")?.addEventListener("click", () => { document.getElementById("reportModal").hidden = true; });
  document.getElementById("reportCopyBtn")?.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(document.getElementById("reportContent")?.textContent || ""); showToast("Report copied"); } catch (_) {}
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { stopHudPolling(); disconnectStudioWs(); }
    else { startHudPolling(); connectStudioWs(); }
  });
}

async function bootStudio() {
  wireGlobalControls();
  try {
    const res = await fetch("/ssg/studio/bootstrap", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    BOOT = await res.json();
    if (BOOT.studio_state && Object.keys(BOOT.studio_state).length) mergeDeep(STATE, BOOT.studio_state);
    if (!STATE.rig_a.omnibus.model_name || STATE.rig_a.omnibus.model_name === "None") {
      const firstModel = (BOOT.models || []).find(m => m && m !== "None");
      if (firstModel) { STATE.rig_a.omnibus.model_name = firstModel; hydrateRigModel("A", firstModel, false); }
    }
    updateTopBarRig();
    updateVaultButtonState();
    renderNavRail();
    renderActiveModule();
    startHudPolling();
    connectStudioWs();
  } catch (err) {
    const ws = document.getElementById("workspacePane");
    if (ws) ws.innerHTML = `<div class="workspace-loading">Studio Bootstrap Failed: ${esc(err.message)}</div>`;
    showToast(`Bootstrap error: ${err.message}`, true);
  }
}

document.addEventListener("DOMContentLoaded", bootStudio);




























