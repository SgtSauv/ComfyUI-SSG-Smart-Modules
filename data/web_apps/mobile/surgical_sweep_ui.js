// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/surgical_sweep_ui.js
// Status: Mobile (/ssg/brb) Surgical Sweep Screen-Swap Controller, Unlock State Machine & Queue Editor
// ==========================================================================

const DEFAULT_SAMPLERS = [
  "euler",
  "euler_cfg_pp",
  "euler_ancestral",
  "euler_ancestral_cfg_pp",
  "heun",
  "heunpp2",
  "dpm_2",
  "dpm_2_ancestral",
  "lms",
  "dpm_fast",
  "dpm_adaptive",
  "dpmpp_2s_ancestral",
  "dpmpp_sde",
  "dpmpp_sde_gpu",
  "dpmpp_2m",
  "dpmpp_2m_sde",
  "dpmpp_2m_sde_gpu",
  "dpmpp_3m_sde",
  "dpmpp_3m_sde_gpu",
  "ddpm",
  "lcm",
  "ipndm",
  "ipndm_v",
  "deis",
  "res_multistep",
  "res_multistep_cfg_pp",
  "gradient_estimation",
  "ddim",
  "uni_pc",
  "uni_pc_bh2",
];

const DEFAULT_SCHEDULERS = [
  "simple",
  "normal",
  "karras",
  "exponential",
  "sgm_uniform",
  "ddim_uniform",
  "beta",
  "linear_quadratic",
  "kl_optimal",
];

let _cachedSamplerMeta = null;

export function createMobileSurgicalUnlockTracker({
  chimeTarget = 7,
  batchTarget = 3,
  resetMs = 2500,
  onStage2Armed = null,
  onReset = null,
  onUnlock = null,
} = {}) {
  let stage = "chime";
  let chimeCount = 0;
  let batchCount = 0;
  let timer = null;

  const clearTimer = () => {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  };

  const reset = (notify = true) => {
    const hadProgress = chimeCount > 0 || batchCount > 0 || stage !== "chime";
    clearTimer();
    stage = "chime";
    chimeCount = 0;
    batchCount = 0;
    if (notify && hadProgress && typeof onReset === "function") {
      onReset();
    }
  };

  const bumpTimer = () => {
    clearTimer();
    timer = setTimeout(() => reset(true), resetMs);
  };

  const tapChime = () => {
    if (stage !== "chime") {
      reset(true);
      return false;
    }
    chimeCount += 1;
    if (chimeCount >= chimeTarget) {
      stage = "batch";
      batchCount = 0;
      bumpTimer();
      if (typeof onStage2Armed === "function") onStage2Armed();
      return true;
    }
    bumpTimer();
    return false;
  };

  const tapBatch = () => {
    if (stage !== "batch") {
      reset(true);
      return false;
    }
    batchCount += 1;
    if (batchCount >= batchTarget) {
      reset(true);
      if (typeof onUnlock === "function") onUnlock();
      return true;
    }
    bumpTimer();
    return false;
  };

  const tapOther = () => reset(true);

  return {
    tapChime,
    tapBatch,
    tapOther,
    reset: () => reset(true),
    destroy: () => reset(false),
    getState: () => ({ stage, chimeCount, batchCount }),
  };
}

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function generateRandomSeed() {
  try {
    if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
      const arr = new Uint32Array(2);
      crypto.getRandomValues(arr);
      const hi = arr[0] & 0x001fffff;
      const val = hi * 4294967296 + arr[1];
      return val > 0 ? val : 1;
    }
  } catch (_) {}
  return Math.max(1, Math.floor(Math.random() * 9007199254740000) + 1);
}

async function fetchSamplerMeta() {
  if (_cachedSamplerMeta) return _cachedSamplerMeta;
  try {
    const res = await fetch("/object_info/KSampler", { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      const reqIn = data?.KSampler?.input?.required || {};
      const samplers = Array.isArray(reqIn.sampler_name?.[0]) && reqIn.sampler_name[0].length
        ? reqIn.sampler_name[0].map((v) => String(v))
        : DEFAULT_SAMPLERS;
      const schedulers = Array.isArray(reqIn.scheduler?.[0]) && reqIn.scheduler[0].length
        ? reqIn.scheduler[0].map((v) => String(v))
        : DEFAULT_SCHEDULERS;
      _cachedSamplerMeta = { samplers, schedulers };
      return _cachedSamplerMeta;
    }
  } catch (_) {}
  return { samplers: DEFAULT_SAMPLERS, schedulers: DEFAULT_SCHEDULERS };
}

function deepCloneEditable(ed) {
  return {
    seed: ed?.seed ?? "",
    sampler_name: String(ed?.sampler_name || "euler"),
    scheduler: String(ed?.scheduler || "simple"),
    steps: Number(ed?.steps ?? 25),
    cfg: Number(ed?.cfg ?? 6.0),
    denoise: Number(ed?.denoise ?? 1.0),
    flowmatch_shift:
      ed?.flowmatch_shift === null || ed?.flowmatch_shift === undefined || ed?.flowmatch_shift === ""
        ? null
        : Number(ed.flowmatch_shift),
    width: Number(ed?.width ?? 1024),
    height: Number(ed?.height ?? 1024),
    global_prompt: String(ed?.global_prompt || ""),
    negative_prompt: String(ed?.negative_prompt || ""),
    regional_boxes: Array.isArray(ed?.regional_boxes)
      ? ed.regional_boxes.map((b) => ({
          id: Number(b.id),
          color: String(b.color || "#00E5FF"),
          coords: Array.isArray(b.coords) ? b.coords.slice(0, 4).map(Number) : [0, 0, 1, 1],
          prompt: String(b.prompt || ""),
        }))
      : [],
  };
}

function buildMobileImageThumbUrl(sessionSubpath, imageFilename) {
  if (!sessionSubpath || !imageFilename) return "";
  const q = new URLSearchParams({
    scope: "matrix_sweep",
    subfolder: sessionSubpath,
    filename: imageFilename,
  });
  return `/ssg/mobile/image?${q.toString()}`;
}

function buildSelectOptionsHtml(list, currentVal) {
  const cur = String(currentVal || "").trim();
  const seen = new Set();
  const opts = [];
  if (cur && !list.includes(cur)) {
    seen.add(cur);
    opts.push(cur);
  }
  for (const item of list) {
    const s = String(item || "").trim();
    if (!s || seen.has(s)) continue;
    seen.add(s);
    opts.push(s);
  }
  return opts
    .map((v) => `<option value="${esc(v)}"${v === cur ? " selected" : ""}>${esc(v)}</option>`)
    .join("");
}

function formatLoraChipText(l) {
  const name = String(l?.name || "").trim() || "LoRA";
  const w = typeof l?.weight === "number" ? l.weight.toFixed(2) : String(l?.weight ?? "1.0");
  const scope = l?.scope === "regional"
    ? (l?.target_box != null ? `Box ${l.target_box}` : `Reg ${l?.region || ""}`.trim())
    : (l?.region || l?.scope || "Global");
  const anc = l?.anchor ? ` · ${l.anchor}` : "";
  return `[${scope}] ${name} (${w})${anc}`;
}

function createEmptyMobileNoticeHtml(sessionSubpath, hasSession, errorMsg = "") {
  const sessLine = sessionSubpath
    ? `output/mobile_apps/Matrix_Sweep/${sessionSubpath}`
    : "No active Matrix Sweep session";
  const bodyMsg = errorMsg
    ? errorMsg
    : hasSession
      ? "No Matrix Sweep sidecar reports were found in this session's Surprise Gallery folder yet. Wait for at least one Matrix Sweep run to complete, then tap Refresh."
      : "Mobile Surgical Sweep is strictly scoped to the current session's Matrix Sweep Surprise Gallery folder. Run a Matrix Sweep in this session first so its sidecars are available here.";
  return `
    <div class="ssg-surg-m-header">
      <button type="button" class="ssg-surg-m-back-btn" id="surgMobBackBtn">← Back to BRB</button>
      <div class="ssg-surg-m-title-wrap">
        <div class="ssg-surg-m-title">SURGICAL SWEEP</div>
        <div class="ssg-surg-m-sub">${esc(sessLine)}</div>
      </div>
      ${hasSession ? `<button type="button" class="ssg-surg-m-icon-btn" id="surgMobRefreshBtn" title="Refresh sidecars">↻</button>` : ""}
    </div>
    <div class="ssg-surg-m-notice-card">
      <div class="ssg-surg-m-notice-icon">⚡</div>
      <div class="ssg-surg-m-notice-title">No Session Sidecars Available</div>
      <p class="ssg-surg-m-notice-body">${esc(bodyMsg)}</p>
      <div class="ssg-surg-m-notice-actions">
        ${hasSession ? `<button type="button" class="ssg-btn-ghost" id="surgMobNoticeRefresh">↻ Refresh</button>` : ""}
        <button type="button" class="ssg-btn-cyan" id="surgMobNoticeBack">← Back to BRB</button>
      </div>
    </div>
  `;
}

export function createMobileSurgicalController({
  container,
  getSessionSubpath,
  onBack,
  onLaunchSurgicalSweep,
  checkVramLock,
  showToast,
}) {
  const state = {
    sessionSubpath: "",
    sweepDir: "",
    sidecars: [],
    selectedSidecarPath: "",
    parsed: null,
    draft: null,
    editingQueueIndex: -1,
    queue: [],
    samplers: DEFAULT_SAMPLERS,
    schedulers: DEFAULT_SCHEDULERS,
    loading: false,
    parsing: false,
    arming: false,
    error: "",
  };

  const notify = (msg, isErr = false) => {
    if (typeof showToast === "function") showToast(msg, isErr);
  };

  if (container) {
    container.addEventListener(
      "error",
      (ev) => {
        const target = ev?.target;
        if (target instanceof HTMLImageElement && target.classList.contains("ssg-surg-m-thumb")) {
          target.style.display = "none";
        }
      },
      true
    );
  }

  function readDraftFromDom() {
    if (!state.draft || !container) return;
    const val = (id) => container.querySelector(`#${id}`)?.value;
    const rawSeed = String(val("surgMobSeed") ?? "").trim();
    const parsedSeed = rawSeed === "" ? "" : Number.parseInt(rawSeed, 10);
    state.draft.seed = Number.isFinite(parsedSeed) && parsedSeed >= 0 ? parsedSeed : state.draft.seed;
    state.draft.sampler_name = String(val("surgMobSampler") || state.draft.sampler_name || "euler");
    state.draft.scheduler = String(val("surgMobScheduler") || state.draft.scheduler || "simple");

    const steps = Number.parseInt(String(val("surgMobSteps") ?? ""), 10);
    if (Number.isFinite(steps)) state.draft.steps = Math.max(1, Math.min(150, steps));
    const cfg = Number.parseFloat(String(val("surgMobCfg") ?? ""));
    if (Number.isFinite(cfg)) state.draft.cfg = Math.max(0, Math.min(30, cfg));
    const denoise = Number.parseFloat(String(val("surgMobDenoise") ?? ""));
    if (Number.isFinite(denoise)) state.draft.denoise = Math.max(0, Math.min(1, denoise));

    const rawFs = String(val("surgMobFlowShift") ?? "").trim();
    if (rawFs === "") {
      state.draft.flowmatch_shift = null;
    } else {
      const fs = Number.parseFloat(rawFs);
      if (Number.isFinite(fs)) state.draft.flowmatch_shift = Math.max(0, Math.min(20, fs));
    }

    const w = Number.parseInt(String(val("surgMobWidth") ?? ""), 10);
    if (Number.isFinite(w)) state.draft.width = Math.max(64, w);
    const h = Number.parseInt(String(val("surgMobHeight") ?? ""), 10);
    if (Number.isFinite(h)) state.draft.height = Math.max(64, h);

    state.draft.global_prompt = String(val("surgMobGlobalPrompt") ?? "");
    state.draft.negative_prompt = String(val("surgMobNegPrompt") ?? "");

    if (Array.isArray(state.draft.regional_boxes)) {
      state.draft.regional_boxes.forEach((box, idx) => {
        const ta = container.querySelector(`[data-surg-mob-box="${idx}"]`);
        if (ta) box.prompt = String(ta.value ?? "");
      });
    }
  }

  async function loadSidecars() {
    state.sessionSubpath = String(getSessionSubpath?.() || "").trim();
    state.error = "";
    state.sidecars = [];
    state.selectedSidecarPath = "";
    state.parsed = null;
    state.draft = null;
    state.editingQueueIndex = -1;

    if (!state.sessionSubpath) {
      state.loading = false;
      render();
      return;
    }

    state.loading = true;
    render();
    try {
      const [meta, res] = await Promise.all([
        fetchSamplerMeta(),
        fetch(`/api/ssg/brb/surgical/sidecars?session_subpath=${encodeURIComponent(state.sessionSubpath)}`, {
          cache: "no-store",
        }),
      ]);
      state.samplers = meta.samplers;
      state.schedulers = meta.schedulers;
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        if (res.status === 404) {
          state.sidecars = [];
          state.error = "";
        } else {
          state.error = data?.error || `Failed to load sidecars (HTTP ${res.status})`;
        }
      } else {
        state.sweepDir = String(data.sweep_dir || "");
        state.sidecars = Array.isArray(data.sidecars) ? data.sidecars : [];
        if (state.sidecars.length > 0) {
          state.loading = false;
          render();
          await selectSidecar(state.sidecars[0].sidecar_path);
          return;
        }
      }
    } catch (err) {
      state.error = err?.message || "Could not load session sidecars.";
    } finally {
      state.loading = false;
      render();
    }
  }

  async function selectSidecar(sidecarPath) {
    if (!sidecarPath) return;
    state.selectedSidecarPath = sidecarPath;
    state.editingQueueIndex = -1;
    state.parsing = true;
    state.error = "";
    render();
    try {
      const res = await fetch("/api/ssg/brb/surgical/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sidecar_path: sidecarPath,
          session_subpath: state.sessionSubpath,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data?.status === "error") {
        throw new Error(data?.error || `Parse failed (HTTP ${res.status})`);
      }
      state.parsed = data;
      state.draft = deepCloneEditable(data.editable);
    } catch (err) {
      state.parsed = null;
      state.draft = null;
      state.error = err?.message || "Sidecar parse error.";
    } finally {
      state.parsing = false;
      render();
    }
  }

  function addOrUpdateQueue() {
    if (!state.parsed || !state.draft) return;
    readDraftFromDom();
    const locked = state.parsed.locked || {};
    const jobItem = {
      source_sidecar: locked.source_sidecar || state.selectedSidecarPath,
      sweep_dir: locked.sweep_dir || state.sweepDir,
      session_subpath: state.sessionSubpath,
      locked: { ...locked, loras: Array.isArray(locked.loras) ? [...locked.loras] : [] },
      editable: deepCloneEditable(state.draft),
    };
    if (state.editingQueueIndex >= 0 && state.editingQueueIndex < state.queue.length) {
      state.queue[state.editingQueueIndex] = jobItem;
      state.editingQueueIndex = -1;
      notify("Updated queued surgical shot");
    } else {
      state.queue.push(jobItem);
      notify(`Added to Surgical Queue (${state.queue.length})`);
    }
    render();
  }

  async function runSurgicalSweep() {
    if (state.arming) return;
    if (!state.queue.length) {
      notify("Add at least one edited shot to the Surgical Queue first.", true);
      return;
    }
    if (typeof checkVramLock === "function") {
      const lockCheck = await checkVramLock(true);
      if (lockCheck?.locked) {
        notify(`ComfyUI locked while Overseer holds ${lockCheck.model || "LLM"} in VRAM.`, true);
        return;
      }
    }
    state.arming = true;
    state.error = "";
    render();
    try {
      const payload = {
        jobs: state.queue.map((q) => ({
          source_sidecar: q.source_sidecar,
          session_subpath: state.sessionSubpath,
          editable: deepCloneEditable(q.editable),
        })),
        session_subpath: state.sessionSubpath,
        source: "mobile",
      };
      const res = await fetch("/api/ssg/brb/surgical/arm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data?.success) {
        throw new Error(data?.error || `Arm failed (HTTP ${res.status})`);
      }
      state.queue = [];
      state.editingQueueIndex = -1;
      if (typeof onLaunchSurgicalSweep === "function") {
        await onLaunchSurgicalSweep(data);
      }
    } catch (err) {
      state.error = err?.message || "Failed to arm Surgical Sweep.";
      notify(`Surgical Sweep error: ${state.error}`, true);
    } finally {
      state.arming = false;
      render();
    }
  }


  function renderEditorHtml() {
    if (state.parsing) return `<div class="ssg-empty">Parsing sidecar report…</div>`;
    if (!state.parsed || !state.draft) {
      return `<div class="ssg-empty">Select a sidecar above to inspect and edit its surgical overrides.</div>`;
    }
    const lk = state.parsed.locked || {};
    const dr = state.draft;
    const loras = Array.isArray(lk.loras) ? lk.loras : [];
    const boxes = Array.isArray(dr.regional_boxes) ? dr.regional_boxes : [];
    const stripped = Array.isArray(state.parsed.stripped_sections) ? state.parsed.stripped_sections : [];
    const isEditing = state.editingQueueIndex >= 0;

    return `
      <div class="ssg-surg-m-card">
        <div class="ssg-surg-m-sec-title">
          <span>Locked From Sidecar (Read-Only)</span>
          ${isEditing ? `<span class="ssg-pill ssg-pill-cyan">Editing #${state.editingQueueIndex + 1}</span>` : ""}
        </div>
        <div class="ssg-surg-m-chips">
          <span class="ssg-surg-m-chip"><strong>Model</strong> ${esc(lk.display_name || lk.family_key || "N/A")} · ${esc(lk.model_name || "N/A")}</span>
          <span class="ssg-surg-m-chip"><strong>Cast</strong> ${esc(lk.cast_count || 1)} · ${esc(lk.aspect_target || "N/A")}</span>
          <span class="ssg-surg-m-chip"><strong>Theme</strong> ${esc(lk.theme_card || "None / Manual")}</span>
          ${loras.length
            ? loras.map((l) => `<span class="ssg-surg-m-chip is-lora">${esc(formatLoraChipText(l))}</span>`).join("")
            : `<span class="ssg-surg-m-chip"><strong>LoRAs</strong> None</span>`}
          ${stripped.length ? `<span class="ssg-surg-m-chip is-warn">Stripped: ${esc(stripped.join(", "))}</span>` : ""}
        </div>
      </div>
      <div class="ssg-surg-m-card">
        <div class="ssg-surg-m-sec-title"><span>Sampling &amp; Dimensions</span></div>
        <div class="ssg-surg-m-field">
          <label for="surgMobSeed">Seed</label>
          <div class="ssg-surg-m-seed-row">
            <input id="surgMobSeed" type="number" min="0" step="1" class="ssg-surg-m-input" value="${esc(dr.seed ?? "")}">
            <button type="button" class="ssg-surg-m-mini-btn" id="surgMobSeedPlus">+1</button>
            <button type="button" class="ssg-surg-m-mini-btn" id="surgMobSeedRand">🎲 Rand</button>
          </div>
        </div>
        <div class="ssg-surg-m-grid-2">
          <div class="ssg-surg-m-field">
            <label for="surgMobSampler">Sampler</label>
            <select id="surgMobSampler" class="ssg-surg-m-select">${buildSelectOptionsHtml(state.samplers, dr.sampler_name)}</select>
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobScheduler">Scheduler</label>
            <select id="surgMobScheduler" class="ssg-surg-m-select">${buildSelectOptionsHtml(state.schedulers, dr.scheduler)}</select>
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobSteps">Steps</label>
            <input id="surgMobSteps" type="number" min="1" max="150" step="1" class="ssg-surg-m-input" value="${esc(dr.steps)}">
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobCfg">CFG</label>
            <input id="surgMobCfg" type="number" min="0" max="30" step="0.1" class="ssg-surg-m-input" value="${esc(dr.cfg)}">
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobDenoise">Denoise</label>
            <input id="surgMobDenoise" type="number" min="0" max="1" step="0.01" class="ssg-surg-m-input" value="${esc(dr.denoise)}">
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobFlowShift">FlowMatch Shift</label>
            <input id="surgMobFlowShift" type="number" min="0" max="20" step="0.1" placeholder="Auto / N/A" class="ssg-surg-m-input" value="${dr.flowmatch_shift === null ? "" : esc(dr.flowmatch_shift)}">
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobWidth">Width</label>
            <input id="surgMobWidth" type="number" min="64" step="8" class="ssg-surg-m-input" value="${esc(dr.width)}">
          </div>
          <div class="ssg-surg-m-field">
            <label for="surgMobHeight">Height</label>
            <input id="surgMobHeight" type="number" min="64" step="8" class="ssg-surg-m-input" value="${esc(dr.height)}">
          </div>
        </div>
      </div>
      <div class="ssg-surg-m-card">
        <div class="ssg-surg-m-sec-title"><span>Prompt Split Editor</span></div>
        <div class="ssg-surg-m-field">
          <label for="surgMobGlobalPrompt">Global Prompt</label>
          <textarea id="surgMobGlobalPrompt" class="ssg-surg-m-textarea" rows="4">${esc(dr.global_prompt)}</textarea>
        </div>
        <div class="ssg-surg-m-field">
          <label for="surgMobNegPrompt">Negative Prompt</label>
          <textarea id="surgMobNegPrompt" class="ssg-surg-m-textarea" rows="3">${esc(dr.negative_prompt)}</textarea>
        </div>
        ${boxes.map((box, idx) => `
          <div class="ssg-surg-m-region">
            <div class="ssg-surg-m-region-head">
              <span><span class="ssg-surg-m-swatch" style="background:${esc(box.color || "#00E5FF")};"></span>Box ${esc(box.id)}</span>
              <span>[${esc((box.coords || []).join(", "))}]</span>
            </div>
            <textarea data-surg-mob-box="${idx}" class="ssg-surg-m-textarea" rows="3">${esc(box.prompt)}</textarea>
          </div>
        `).join("")}
        <div class="ssg-surg-m-editor-actions">
          <button type="button" class="ssg-btn-cyan" id="surgMobAddQueueBtn">${isEditing ? "✓ Update Queued Shot" : "+ Add to Surgical Queue"}</button>
          ${isEditing ? `<button type="button" class="ssg-btn-ghost" id="surgMobCancelEditBtn">Cancel Edit</button>` : ""}
          <button type="button" class="ssg-btn-ghost" id="surgMobResetBtn">Reset</button>
        </div>
      </div>
    `;
  }


  function renderQueueHtml() {
    const count = state.queue.length;
    return `
      <div class="ssg-surg-m-card">
        <div class="ssg-surg-m-sec-title">
          <span>Surgical Run Queue (${count})</span>
          ${count ? `<button type="button" class="cc-clear-pill" id="surgMobClearQueueBtn">Clear</button>` : ""}
        </div>
        ${count ? `
          <div class="ssg-surg-m-q-list">
            ${state.queue.map((item, idx) => {
              const lk = item.locked || {};
              const ed = item.editable || {};
              const srcName = String(item.source_sidecar || "").split("/").pop();
              const isEd = idx === state.editingQueueIndex;
              return `
                <div class="ssg-surg-m-q-item${isEd ? " is-editing" : ""}">
                  <div class="ssg-surg-m-q-top">
                    <span class="ssg-surg-m-q-title">#${idx + 1} · ${esc(lk.display_name || lk.family_key || "Shot")}</span>
                    <span class="ssg-surg-m-q-seed">Seed ${esc(ed.seed)}</span>
                  </div>
                  <div class="ssg-surg-m-q-meta">${esc(srcName)}</div>
                  <div class="ssg-surg-m-q-meta">${esc(ed.width)}×${esc(ed.height)} · ${esc(ed.steps)}st · CFG ${esc(ed.cfg)} · ${esc(ed.sampler_name)}/${esc(ed.scheduler)}</div>
                  <div class="ssg-surg-m-q-actions">
                    <button type="button" class="ssg-surg-m-mini-btn" data-surg-q-edit="${idx}">Edit</button>
                    <button type="button" class="ssg-surg-m-mini-btn" data-surg-q-dup="${idx}">+1 Dup</button>
                    <button type="button" class="ssg-surg-m-mini-btn is-danger" data-surg-q-del="${idx}">Remove</button>
                  </div>
                </div>
              `;
            }).join("")}
          </div>
        ` : `<div class="ssg-surg-m-empty-inline">Queue is empty. Edit a sidecar above and tap <strong>+ Add to Surgical Queue</strong>.</div>`}
        <button type="button" class="ssg-surg-m-run-btn" id="surgMobRunBtn" ${count && !state.arming ? "" : "disabled"}>
          ${state.arming ? "Arming Lane 99…" : `▶ Run Surgical Sweep (${count})`}
        </button>
      </div>
    `;
  }

  function render() {
    if (!container) return;
    if (state.loading) {
      container.innerHTML = `
        <div class="ssg-surg-m-header">
          <button type="button" class="ssg-surg-m-back-btn" id="surgMobBackBtn">← Back to BRB</button>
          <div class="ssg-surg-m-title-wrap">
            <div class="ssg-surg-m-title">SURGICAL SWEEP</div>
            <div class="ssg-surg-m-sub">Loading session sidecars…</div>
          </div>
        </div>
        <div class="ssg-empty">Loading session sidecars…</div>
      `;
      container.querySelector("#surgMobBackBtn")?.addEventListener("click", () => onBack?.());
      return;
    }

    if (!state.sessionSubpath || state.sidecars.length === 0) {
      container.innerHTML = createEmptyMobileNoticeHtml(
        state.sessionSubpath,
        Boolean(state.sessionSubpath),
        state.error
      );
      container.querySelector("#surgMobBackBtn")?.addEventListener("click", () => onBack?.());
      container.querySelector("#surgMobNoticeBack")?.addEventListener("click", () => onBack?.());
      container.querySelector("#surgMobRefreshBtn")?.addEventListener("click", () => loadSidecars());
      container.querySelector("#surgMobNoticeRefresh")?.addEventListener("click", () => loadSidecars());
      return;
    }

    const sessPath = `output/mobile_apps/Matrix_Sweep/${state.sessionSubpath}`;
    container.innerHTML = `
      <div class="ssg-surg-m-header">
        <button type="button" class="ssg-surg-m-back-btn" id="surgMobBackBtn">← Back to BRB</button>
        <div class="ssg-surg-m-title-wrap">
          <div class="ssg-surg-m-title">SURGICAL SWEEP</div>
          <div class="ssg-surg-m-sub">${esc(sessPath)}</div>
        </div>
        <button type="button" class="ssg-surg-m-icon-btn" id="surgMobRefreshBtn" title="Refresh sidecars">↻</button>
      </div>
      ${state.error ? `<div class="ssg-mdocs-notice err">${esc(state.error)}</div>` : ""}
      <div class="ssg-surg-m-card">
        <div class="ssg-surg-m-sec-title">
          <span>Session Sidecars (${state.sidecars.length})</span>
          <span class="ssg-surg-m-hint">Tap to load</span>
        </div>
        <div class="ssg-surg-m-sidecar-list">
          ${state.sidecars.map((sc) => {
            const active = sc.sidecar_path === state.selectedSidecarPath;
            const thumb = sc.has_image ? buildMobileImageThumbUrl(state.sessionSubpath, sc.image_filename) : "";
            return `
              <button type="button" class="ssg-surg-m-sc-item${active ? " is-selected" : ""}" data-surg-mob-sc="${esc(sc.sidecar_path)}">
                ${thumb ? `<img class="ssg-surg-m-thumb" loading="lazy" src="${esc(thumb)}" alt="">` : ""}
                <span class="ssg-surg-m-sc-meta">
                  <span class="ssg-surg-m-sc-name">${esc(sc.filename)}</span>
                  <span class="ssg-surg-m-sc-sub">${esc(sc.display_name || sc.family_key || "Model")} · ${esc(sc.cast_count || 1)}c · ${esc(sc.width)}×${esc(sc.height)}</span>
                  <span class="ssg-surg-m-sc-sub">Seed ${esc(sc.seed ?? "N/A")}${sc.theme_card ? ` · ${esc(sc.theme_card)}` : ""}</span>
                </span>
              </button>
            `;
          }).join("")}
        </div>
      </div>
      ${renderEditorHtml()}
      ${renderQueueHtml()}
    `;
    wireEvents();
  }


  function wireEvents() {
    container.querySelector("#surgMobBackBtn")?.addEventListener("click", () => onBack?.());
    container.querySelector("#surgMobRefreshBtn")?.addEventListener("click", () => loadSidecars());
    container.querySelectorAll("[data-surg-mob-sc]").forEach((btn) => {
      btn.addEventListener("click", () => selectSidecar(btn.dataset.surgMobSc));
    });
    container.querySelector("#surgMobSeedPlus")?.addEventListener("click", () => {
      readDraftFromDom();
      const cur = Number.parseInt(String(state.draft?.seed ?? ""), 10);
      state.draft.seed = Number.isFinite(cur) && cur >= 0 ? cur + 1 : 1;
      const inp = container.querySelector("#surgMobSeed");
      if (inp) inp.value = String(state.draft.seed);
    });
    container.querySelector("#surgMobSeedRand")?.addEventListener("click", () => {
      readDraftFromDom();
      state.draft.seed = generateRandomSeed();
      const inp = container.querySelector("#surgMobSeed");
      if (inp) inp.value = String(state.draft.seed);
    });
    container.querySelector("#surgMobAddQueueBtn")?.addEventListener("click", addOrUpdateQueue);
    container.querySelector("#surgMobCancelEditBtn")?.addEventListener("click", () => {
      state.editingQueueIndex = -1;
      if (state.parsed) state.draft = deepCloneEditable(state.parsed.editable);
      render();
    });
    container.querySelector("#surgMobResetBtn")?.addEventListener("click", () => {
      if (state.parsed) {
        state.draft = deepCloneEditable(state.parsed.editable);
        render();
      }
    });
    container.querySelector("#surgMobClearQueueBtn")?.addEventListener("click", () => {
      state.queue = [];
      state.editingQueueIndex = -1;
      render();
    });
    container.querySelectorAll("[data-surg-q-edit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.surgQEdit);
        const item = state.queue[idx];
        if (!item) return;
        state.editingQueueIndex = idx;
        state.selectedSidecarPath = item.source_sidecar;
        state.parsed = { locked: item.locked, editable: deepCloneEditable(item.editable), stripped_sections: [] };
        state.draft = deepCloneEditable(item.editable);
        render();
      });
    });
    container.querySelectorAll("[data-surg-q-dup]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.surgQDup);
        const item = state.queue[idx];
        if (!item) return;
        const nextEd = deepCloneEditable(item.editable);
        const curSeed = Number.parseInt(String(nextEd.seed ?? ""), 10);
        nextEd.seed = Number.isFinite(curSeed) && curSeed >= 0 ? curSeed + 1 : generateRandomSeed();
        state.queue.splice(idx + 1, 0, {
          ...item,
          locked: { ...item.locked, loras: Array.isArray(item.locked?.loras) ? [...item.locked.loras] : [] },
          editable: nextEd,
        });
        notify("Duplicated shot (+1 seed)");
        render();
      });
    });
    container.querySelectorAll("[data-surg-q-del]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.surgQDel);
        state.queue.splice(idx, 1);
        if (state.editingQueueIndex === idx) state.editingQueueIndex = -1;
        else if (state.editingQueueIndex > idx) state.editingQueueIndex -= 1;
        render();
      });
    });
    container.querySelector("#surgMobRunBtn")?.addEventListener("click", runSurgicalSweep);
  }

  return {
    open: loadSidecars,
    refresh: loadSidecars,
    render,
  };
}

