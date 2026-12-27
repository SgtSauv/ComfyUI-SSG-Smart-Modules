// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_surgical_sweep_modal.js
// Status: Desktop Surgical Sweep DOM Modal, Tap-Sequence Unlock State Machine & Lane 99 Queue Editor
// ==========================================================================

const DEFAULT_SAMPLERS = [
    "euler", "euler_cfg_pp", "euler_ancestral", "euler_ancestral_cfg_pp",
    "heun", "heunpp2", "dpm_2", "dpm_2_ancestral", "lms", "dpm_fast", "dpm_adaptive",
    "dpmpp_2s_ancestral", "dpmpp_sde", "dpmpp_sde_gpu", "dpmpp_2m", "dpmpp_2m_sde",
    "dpmpp_2m_sde_gpu", "dpmpp_3m_sde", "dpmpp_3m_sde_gpu", "ddpm", "lcm",
    "ipndm", "ipndm_v", "deis", "res_multistep", "res_multistep_cfg_pp",
    "gradient_estimation", "ddim", "uni_pc", "uni_pc_bh2",
];

const DEFAULT_SCHEDULERS = [
    "simple", "normal", "karras", "exponential", "sgm_uniform",
    "ddim_uniform", "beta", "linear_quadratic", "kl_optimal",
];

let _cachedSamplerMeta = null;

/**
 * Reusable 7x Chime -> 3x Batch Count unlock sequence state machine.
 */
export function createSurgicalUnlockTracker({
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

async function fetchSamplerAndSchedulerOptions(fetchApiFn) {
    if (_cachedSamplerMeta) return _cachedSamplerMeta;
    const req = typeof fetchApiFn === "function" ? fetchApiFn : fetch;
    try {
        const res = await req("/object_info/KSampler", { cache: "no-store" });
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

function buildComfyViewUrl(sweepDir, imageFilename) {
    if (!imageFilename) return "";
    const params = new URLSearchParams({
        filename: imageFilename,
        subfolder: String(sweepDir || "").replace(/^\/+|\/+$/g, ""),
        type: "output",
    });
    return `/view?${params.toString()}`;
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

const SURGICAL_MODAL_CSS_1 = `
.ssg-surg-overlay {
    position: fixed; inset: 0; z-index: 100250;
    background: rgba(3, 7, 18, 0.84); backdrop-filter: blur(5px);
    display: flex; align-items: center; justify-content: center;
    padding: 20px; box-sizing: border-box;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #E2E8F0;
}
.ssg-surg-modal {
    width: min(1240px, 96vw); height: min(860px, 92vh);
    background: #0B0E14; border: 1.5px solid #00E5FF; border-radius: 12px;
    box-shadow: 0 0 32px rgba(0, 229, 255, 0.22), 0 24px 64px rgba(0, 0, 0, 0.9);
    display: flex; flex-direction: column; overflow: hidden; box-sizing: border-box;
}
.ssg-surg-head {
    flex-shrink: 0; display: flex; align-items: center; justify-content: space-between;
    gap: 12px; padding: 12px 16px; background: #0E131D;
    border-bottom: 1px solid rgba(0, 229, 255, 0.28);
}
.ssg-surg-head-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
.ssg-surg-title {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 14px; font-weight: 800; letter-spacing: 0.05em; color: #00E5FF; white-space: nowrap;
}
.ssg-surg-sub-pill {
    padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
    font-family: ui-monospace, Consolas, monospace;
    background: rgba(0, 229, 255, 0.12); border: 1px solid rgba(0, 229, 255, 0.42);
    color: #A5F3FC; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.ssg-surg-head-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.ssg-surg-btn {
    appearance: none; border-radius: 6px; padding: 6px 11px; font-size: 12px; font-weight: 700;
    cursor: pointer; border: 1px solid #334155; background: #131B2A; color: #E2E8F0;
    transition: background 0.14s, border-color 0.14s, color 0.14s, box-shadow 0.14s;
}
.ssg-surg-btn:hover:not(:disabled) { border-color: #00E5FF; color: #FFF; background: rgba(0, 229, 255, 0.14); }
.ssg-surg-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.ssg-surg-btn-cyan { border-color: #00E5FF; background: rgba(0, 229, 255, 0.16); color: #00E5FF; box-shadow: 0 0 12px rgba(0, 229, 255, 0.16); }
.ssg-surg-btn-cyan:hover:not(:disabled) { background: #00E5FF; color: #06090F; box-shadow: 0 0 18px rgba(0, 229, 255, 0.5); }
.ssg-surg-btn-danger { border-color: rgba(248, 113, 113, 0.5); background: rgba(239, 68, 68, 0.12); color: #FCA5A5; }
.ssg-surg-btn-danger:hover:not(:disabled) { border-color: #EF4444; background: rgba(239, 68, 68, 0.28); color: #FFF; }
.ssg-surg-body { flex: 1 1 auto; min-height: 0; display: grid; grid-template-columns: 310px 1fr 310px; overflow: hidden; }
@media (max-width: 1020px) { .ssg-surg-body { grid-template-columns: 250px 1fr 250px; } }
.ssg-surg-col { display: flex; flex-direction: column; min-height: 0; overflow: hidden; border-right: 1px solid #1E293B; }
.ssg-surg-col:last-child { border-right: none; }
.ssg-surg-col-head { flex-shrink: 0; padding: 10px 12px; background: #0D121B; border-bottom: 1px solid #1E293B; display: flex; flex-direction: column; gap: 7px; }
.ssg-surg-col-title-row { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.ssg-surg-col-title { font-family: ui-monospace, Consolas, monospace; font-size: 11px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: #94A3B8; }
.ssg-surg-scroll { flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 10px; }
.ssg-surg-select, .ssg-surg-input, .ssg-surg-textarea {
    width: 100%; box-sizing: border-box; border-radius: 6px; border: 1px solid #263246;
    background: #070A10; color: #F1F5F9; font-size: 12px; padding: 6px 8px; outline: none;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.ssg-surg-select:focus, .ssg-surg-input:focus, .ssg-surg-textarea:focus { border-color: #00E5FF; box-shadow: 0 0 0 2px rgba(0, 229, 255, 0.16); }
.ssg-surg-textarea { resize: vertical; min-height: 76px; line-height: 1.42; font-size: 11.5px; }
.ssg-surg-sidecar-item { display: flex; gap: 8px; padding: 8px; border-radius: 8px; border: 1px solid #1E293B; background: #0E141F; cursor: pointer; transition: border-color 0.12s, background 0.12s; }
.ssg-surg-sidecar-item:hover { border-color: rgba(0, 229, 255, 0.45); background: #131B2A; }
.ssg-surg-sidecar-item.is-selected { border-color: #00E5FF; background: rgba(0, 229, 255, 0.1); box-shadow: 0 0 12px rgba(0, 229, 255, 0.16); }
.ssg-surg-thumb { width: 48px; height: 64px; border-radius: 5px; object-fit: cover; background: #05070B; border: 1px solid #1E293B; flex-shrink: 0; }
.ssg-surg-sc-meta { min-width: 0; flex: 1 1 auto; display: flex; flex-direction: column; gap: 3px; }
.ssg-surg-sc-name { font-size: 11.5px; font-weight: 700; color: #F1F5F9; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ssg-surg-sc-sub { font-family: ui-monospace, Consolas, monospace; font-size: 10.5px; color: #94A3B8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
`;

const SURGICAL_MODAL_CSS_2 = `
.ssg-surg-chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.ssg-surg-chip {
    display: inline-flex; align-items: center; gap: 5px; padding: 3px 8px; border-radius: 6px;
    font-size: 11px; font-family: ui-monospace, Consolas, monospace;
    background: #111827; border: 1px solid #263246; color: #CBD5E1;
}
.ssg-surg-chip strong { color: #00E5FF; font-weight: 800; }
.ssg-surg-chip.is-lora { border-color: rgba(168, 85, 247, 0.42); background: rgba(168, 85, 247, 0.1); color: #E9D5FF; }
.ssg-surg-chip.is-warn { border-color: rgba(245, 158, 11, 0.42); background: rgba(245, 158, 11, 0.1); color: #FDE68A; }
.ssg-surg-section {
    background: #0E131D; border: 1px solid #1E293B; border-radius: 8px;
    padding: 10px; display: flex; flex-direction: column; gap: 8px;
}
.ssg-surg-section-title {
    font-family: ui-monospace, Consolas, monospace; font-size: 10.5px; font-weight: 800;
    letter-spacing: 0.06em; text-transform: uppercase; color: #67E8F9;
    display: flex; align-items: center; justify-content: space-between;
}
.ssg-surg-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.ssg-surg-grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.ssg-surg-field { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.ssg-surg-field label { font-size: 10.5px; font-weight: 700; color: #94A3B8; letter-spacing: 0.03em; text-transform: uppercase; }
.ssg-surg-seed-row { display: flex; gap: 6px; align-items: center; }
.ssg-surg-seed-row .ssg-surg-input { flex: 1 1 auto; }
.ssg-surg-region-card { border: 1px solid #263246; border-radius: 6px; padding: 8px; background: #090D15; display: flex; flex-direction: column; gap: 6px; }
.ssg-surg-region-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: #CBD5E1; }
.ssg-surg-swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block; border: 1px solid rgba(255,255,255,0.4); vertical-align: middle; margin-right: 5px; }
.ssg-surg-q-card { background: #0E141F; border: 1px solid #1E293B; border-radius: 8px; padding: 8px 9px; display: flex; flex-direction: column; gap: 5px; }
.ssg-surg-q-card.is-editing { border-color: #00E5FF; box-shadow: 0 0 12px rgba(0, 229, 255, 0.22); }
.ssg-surg-q-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.ssg-surg-q-title { font-size: 11.5px; font-weight: 800; color: #E2E8F0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ssg-surg-q-meta { font-family: ui-monospace, Consolas, monospace; font-size: 10.5px; color: #94A3B8; line-height: 1.38; }
.ssg-surg-q-actions { display: flex; gap: 5px; flex-wrap: wrap; }
.ssg-surg-q-actions .ssg-surg-btn { padding: 3px 7px; font-size: 10.5px; }
.ssg-surg-footer-run { flex-shrink: 0; padding: 10px 12px; background: #0D121B; border-top: 1px solid #1E293B; display: flex; flex-direction: column; gap: 7px; }
.ssg-surg-status-msg {
    font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: #67E8F9;
    padding: 6px 8px; border-radius: 6px; background: rgba(0, 229, 255, 0.08);
    border: 1px solid rgba(0, 229, 255, 0.28); word-break: break-word;
}
.ssg-surg-status-msg.is-err { color: #FCA5A5; background: rgba(239, 68, 68, 0.12); border-color: rgba(239, 68, 68, 0.45); }
.ssg-surg-empty { margin: auto 0; text-align: center; padding: 20px 10px; font-size: 12px; color: #64748B; line-height: 1.5; }
`;

function injectSurgicalModalStylesOnce() {
    if (document.getElementById("ssg-surgical-modal-styles")) return;
    const style = document.createElement("style");
    style.id = "ssg-surgical-modal-styles";
    style.textContent = SURGICAL_MODAL_CSS_1 + "\n" + SURGICAL_MODAL_CSS_2;
    document.head.appendChild(style);
}

function escapeHtml(s) {
    return String(s ?? "")
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function buildOptionsHtml(list, currentVal) {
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
        .map((v) => `<option value="${escapeHtml(v)}"${v === cur ? " selected" : ""}>${escapeHtml(v)}</option>`)
        .join("");
}

function formatLoraBadge(l) {
    const name = String(l?.name || "").trim() || "LoRA";
    const w = typeof l?.weight === "number" ? l.weight.toFixed(2) : String(l?.weight ?? "1.0");
    const scope = l?.scope === "regional"
        ? (l?.target_box != null ? `Box ${l.target_box}` : `Reg ${l?.region || ""}`.trim())
        : (l?.region || l?.scope || "Global");
    const anc = l?.anchor ? ` · ${l.anchor}` : "";
    return `[${scope}] ${name} (${w})${anc}`;
}


export async function openDesktopSurgicalSweepModal({
    fetchApi = fetch,
    onRunSurgicalSweep = null,
} = {}) {
    injectSurgicalModalStylesOnce();
    document.getElementById("ssg-surgical-sweep-overlay")?.remove();

    const state = {
        folders: [],
        sweepDir: "",
        sidecars: [],
        filterText: "",
        selectedSidecarPath: "",
        parsed: null,
        draft: null,
        editingQueueIndex: -1,
        queue: [],
        samplers: DEFAULT_SAMPLERS,
        schedulers: DEFAULT_SCHEDULERS,
        loadingFolders: true,
        loadingSidecars: false,
        parsing: false,
        arming: false,
        statusText: "",
        statusError: false,
    };

    const overlay = document.createElement("div");
    overlay.id = "ssg-surgical-sweep-overlay";
    overlay.className = "ssg-surg-overlay";

    const modal = document.createElement("div");
    modal.className = "ssg-surg-modal";
    modal.innerHTML = `
        <div class="ssg-surg-head">
            <div class="ssg-surg-head-left">
                <span class="ssg-surg-title">⚡ SURGICAL SWEEP // LANE 99</span>
                <span class="ssg-surg-sub-pill" id="ssgSurgFolderPill">Loading sweep folders…</span>
            </div>
            <div class="ssg-surg-head-right">
                <button type="button" class="ssg-surg-btn" id="ssgSurgRefreshBtn">↻ Refresh</button>
                <button type="button" class="ssg-surg-btn" id="ssgSurgCloseBtn" aria-label="Close">✕</button>
            </div>
        </div>
        <div class="ssg-surg-body">
            <div class="ssg-surg-col">
                <div class="ssg-surg-col-head">
                    <div class="ssg-surg-col-title-row">
                        <span class="ssg-surg-col-title">1. Sweep Folder &amp; Sidecars</span>
                        <span class="ssg-surg-col-title" id="ssgSurgSidecarCount">0</span>
                    </div>
                    <select class="ssg-surg-select" id="ssgSurgFolderSelect" aria-label="Matrix Sweep Folder"></select>
                    <input type="text" class="ssg-surg-input" id="ssgSurgFilterInput" placeholder="Filter by model, theme, filename…">
                </div>
                <div class="ssg-surg-scroll" id="ssgSurgSidecarList"></div>
            </div>
            <div class="ssg-surg-col">
                <div class="ssg-surg-col-head">
                    <div class="ssg-surg-col-title-row">
                        <span class="ssg-surg-col-title">2. Surgical Override Editor</span>
                        <span class="ssg-surg-col-title" id="ssgSurgEditBadge"></span>
                    </div>
                </div>
                <div class="ssg-surg-scroll" id="ssgSurgEditorPane"></div>
            </div>
            <div class="ssg-surg-col">
                <div class="ssg-surg-col-head">
                    <div class="ssg-surg-col-title-row">
                        <span class="ssg-surg-col-title">3. Surgical Run Queue (<span id="ssgSurgQueueCount">0</span>)</span>
                        <button type="button" class="ssg-surg-btn ssg-surg-btn-danger" id="ssgSurgClearQueueBtn" disabled>Clear</button>
                    </div>
                </div>
                <div class="ssg-surg-scroll" id="ssgSurgQueueList"></div>
                <div class="ssg-surg-footer-run">
                    <div class="ssg-surg-status-msg" id="ssgSurgStatusMsg" hidden></div>
                    <button type="button" class="ssg-surg-btn ssg-surg-btn-cyan" id="ssgSurgRunBtn" disabled>
                        ▶ Run Surgical Sweep (0)
                    </button>
                </div>
            </div>
        </div>
    `;
    overlay.appendChild(modal);

    const $ = (sel) => modal.querySelector(sel);
    const folderPill = $("#ssgSurgFolderPill");
    const folderSelect = $("#ssgSurgFolderSelect");
    const filterInput = $("#ssgSurgFilterInput");
    const sidecarCountEl = $("#ssgSurgSidecarCount");
    const sidecarListEl = $("#ssgSurgSidecarList");
    const editorPaneEl = $("#ssgSurgEditorPane");
    const editBadgeEl = $("#ssgSurgEditBadge");
    const queueCountEl = $("#ssgSurgQueueCount");
    const queueListEl = $("#ssgSurgQueueList");
    const clearQueueBtn = $("#ssgSurgClearQueueBtn");
    const statusMsgEl = $("#ssgSurgStatusMsg");
    const runBtn = $("#ssgSurgRunBtn");
    const refreshBtn = $("#ssgSurgRefreshBtn");
    const closeBtn = $("#ssgSurgCloseBtn");

    const setStatus = (text, isErr = false) => {
        state.statusText = String(text || "").trim();
        state.statusError = Boolean(isErr);
        statusMsgEl.hidden = !state.statusText;
        statusMsgEl.textContent = state.statusText;
        statusMsgEl.classList.toggle("is-err", state.statusError);
    };

    const dismiss = () => {
        window.removeEventListener("keydown", onKeyDown, true);
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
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

    modal.addEventListener("keydown", (e) => e.stopPropagation());
    closeBtn.addEventListener("click", (e) => { e.preventDefault(); dismiss(); });
    overlay.addEventListener("click", (e) => { if (e.target === overlay) dismiss(); });
    window.addEventListener("keydown", onKeyDown, true);
    document.body.appendChild(overlay);

    function readDraftFromDom() {
        if (!state.draft) return;
        const val = (id) => editorPaneEl.querySelector(`#${id}`)?.value;
        const rawSeed = String(val("ssgSurgSeed") ?? "").trim();
        const parsedSeed = rawSeed === "" ? "" : Number.parseInt(rawSeed, 10);
        state.draft.seed = Number.isFinite(parsedSeed) && parsedSeed >= 0 ? parsedSeed : state.draft.seed;
        state.draft.sampler_name = String(val("ssgSurgSampler") || state.draft.sampler_name || "euler");
        state.draft.scheduler = String(val("ssgSurgScheduler") || state.draft.scheduler || "simple");

        const steps = Number.parseInt(String(val("ssgSurgSteps") ?? ""), 10);
        if (Number.isFinite(steps)) state.draft.steps = Math.max(1, Math.min(150, steps));
        const cfg = Number.parseFloat(String(val("ssgSurgCfg") ?? ""));
        if (Number.isFinite(cfg)) state.draft.cfg = Math.max(0, Math.min(30, cfg));
        const denoise = Number.parseFloat(String(val("ssgSurgDenoise") ?? ""));
        if (Number.isFinite(denoise)) state.draft.denoise = Math.max(0, Math.min(1, denoise));

        const rawFs = String(val("ssgSurgFlowShift") ?? "").trim();
        if (rawFs === "") {
            state.draft.flowmatch_shift = null;
        } else {
            const fs = Number.parseFloat(rawFs);
            if (Number.isFinite(fs)) state.draft.flowmatch_shift = Math.max(0, Math.min(20, fs));
        }

        const w = Number.parseInt(String(val("ssgSurgWidth") ?? ""), 10);
        if (Number.isFinite(w)) state.draft.width = Math.max(64, w);
        const h = Number.parseInt(String(val("ssgSurgHeight") ?? ""), 10);
        if (Number.isFinite(h)) state.draft.height = Math.max(64, h);

        state.draft.global_prompt = String(val("ssgSurgGlobalPrompt") ?? "");
        state.draft.negative_prompt = String(val("ssgSurgNegPrompt") ?? "");

        if (Array.isArray(state.draft.regional_boxes)) {
            state.draft.regional_boxes.forEach((box, idx) => {
                const ta = editorPaneEl.querySelector(`[data-ssg-surg-box="${idx}"]`);
                if (ta) box.prompt = String(ta.value ?? "");
            });
        }
    }

    function renderFolders() {
        if (!state.folders.length) {
            folderSelect.innerHTML = `<option value="">No Matrix_Sweep folders found</option>`;
            folderSelect.disabled = true;
            folderPill.textContent = "No sweep folders";
            return;
        }
        folderSelect.disabled = false;
        folderSelect.innerHTML = state.folders
            .map((f) => {
                const selected = f.sweep_dir === state.sweepDir ? " selected" : "";
                return `<option value="${escapeHtml(f.sweep_dir)}"${selected}>${escapeHtml(f.label || f.sweep_dir)}</option>`;
            })
            .join("");
        folderPill.textContent = state.sweepDir || state.folders[0].sweep_dir;
    }

    function renderSidecars() {
        const q = state.filterText.trim().toLowerCase();
        const filtered = state.sidecars.filter((sc) => {
            if (!q) return true;
            const hay = `${sc.filename} ${sc.family_key} ${sc.display_name} ${sc.model_name} ${sc.theme_card} ${sc.seed ?? ""}`.toLowerCase();
            return hay.includes(q);
        });
        sidecarCountEl.textContent = `${filtered.length}/${state.sidecars.length}`;

        if (state.loadingFolders || state.loadingSidecars) {
            sidecarListEl.innerHTML = `<div class="ssg-surg-empty">Loading sidecars…</div>`;
            return;
        }
        if (!state.folders.length) {
            sidecarListEl.innerHTML = `<div class="ssg-surg-empty">No Matrix_Sweep folders found in ComfyUI output yet.<br>Run a Matrix Sweep first to generate sidecar reports.</div>`;
            return;
        }
        if (!filtered.length) {
            sidecarListEl.innerHTML = `<div class="ssg-surg-empty">No sidecar reports match this folder or filter.</div>`;
            return;
        }

        sidecarListEl.innerHTML = filtered
            .map((sc) => {
                const sel = sc.sidecar_path === state.selectedSidecarPath ? " is-selected" : "";
                const thumbUrl = sc.has_image ? buildComfyViewUrl(sc.sweep_dir, sc.image_filename) : "";
                return `
                    <div class="ssg-surg-sidecar-item${sel}" data-sidecar-path="${escapeHtml(sc.sidecar_path)}">
                        ${thumbUrl ? `<img class="ssg-surg-thumb" loading="lazy" src="${escapeHtml(thumbUrl)}" alt="">` : ""}
                        <div class="ssg-surg-sc-meta">
                            <div class="ssg-surg-sc-name" title="${escapeHtml(sc.filename)}">${escapeHtml(sc.filename)}</div>
                            <div class="ssg-surg-sc-sub">${escapeHtml(sc.display_name || sc.family_key || "Model")} · ${escapeHtml(sc.cast_count || 1)}c · ${escapeHtml(sc.width)}×${escapeHtml(sc.height)}</div>
                            <div class="ssg-surg-sc-sub">Seed ${escapeHtml(sc.seed ?? "N/A")}${sc.theme_card ? ` · ${escapeHtml(sc.theme_card)}` : ""}</div>
                        </div>
                    </div>
                `;
            })
            .join("");

        sidecarListEl.querySelectorAll("img.ssg-surg-thumb").forEach((img) => {
            img.addEventListener("error", () => {
                img.style.display = "none";
            });
        });

        sidecarListEl.querySelectorAll("[data-sidecar-path]").forEach((el) => {
            el.addEventListener("click", () => selectSidecar(el.dataset.sidecarPath));
        });
    }



    function renderLockedSectionHtml(lk, stripped) {
        const loras = Array.isArray(lk.loras) ? lk.loras : [];
        const loraHtml = loras.length
            ? loras.map((l) => `<span class="ssg-surg-chip is-lora">${escapeHtml(formatLoraBadge(l))}</span>`).join("")
            : `<span class="ssg-surg-chip"><strong>LoRAs</strong> None</span>`;
        const stripHtml = stripped.length
            ? `<span class="ssg-surg-chip is-warn">Stripped: ${escapeHtml(stripped.join(", "))}</span>`
            : "";
        return `
            <div class="ssg-surg-section">
                <div class="ssg-surg-section-title"><span>Locked Metadata (Read-Only)</span></div>
                <div class="ssg-surg-chip-row">
                    <span class="ssg-surg-chip"><strong>Model</strong> ${escapeHtml(lk.display_name || lk.family_key || "N/A")} · ${escapeHtml(lk.model_name || "N/A")}</span>
                    <span class="ssg-surg-chip"><strong>Cast</strong> ${escapeHtml(lk.cast_count || 1)}c · ${escapeHtml(lk.aspect_target || "N/A")} (${escapeHtml(lk.mode_slug || "")})</span>
                    <span class="ssg-surg-chip"><strong>Theme</strong> ${escapeHtml(lk.theme_card || "None / Manual")}</span>
                    ${loraHtml}${stripHtml}
                </div>
            </div>`;
    }

    function renderParamsSectionHtml(dr) {
        const fsVal = dr.flowmatch_shift === null ? "" : escapeHtml(dr.flowmatch_shift);
        return `
            <div class="ssg-surg-section">
                <div class="ssg-surg-section-title"><span>Sampling &amp; Dimensions</span></div>
                <div class="ssg-surg-field">
                    <label for="ssgSurgSeed">Seed</label>
                    <div class="ssg-surg-seed-row">
                        <input id="ssgSurgSeed" type="number" min="0" step="1" class="ssg-surg-input" value="${escapeHtml(dr.seed ?? "")}">
                        <button type="button" class="ssg-surg-btn" id="ssgSurgSeedPlus">+1</button>
                        <button type="button" class="ssg-surg-btn" id="ssgSurgSeedRand">🎲 Randomize</button>
                    </div>
                </div>
                <div class="ssg-surg-grid-2">
                    <div class="ssg-surg-field"><label for="ssgSurgSampler">Sampler</label><select id="ssgSurgSampler" class="ssg-surg-select">${buildOptionsHtml(state.samplers, dr.sampler_name)}</select></div>
                    <div class="ssg-surg-field"><label for="ssgSurgScheduler">Scheduler</label><select id="ssgSurgScheduler" class="ssg-surg-select">${buildOptionsHtml(state.schedulers, dr.scheduler)}</select></div>
                </div>
                <div class="ssg-surg-grid-4">
                    <div class="ssg-surg-field"><label for="ssgSurgSteps">Steps</label><input id="ssgSurgSteps" type="number" min="1" max="150" step="1" class="ssg-surg-input" value="${escapeHtml(dr.steps)}"></div>
                    <div class="ssg-surg-field"><label for="ssgSurgCfg">CFG</label><input id="ssgSurgCfg" type="number" min="0" max="30" step="0.1" class="ssg-surg-input" value="${escapeHtml(dr.cfg)}"></div>
                    <div class="ssg-surg-field"><label for="ssgSurgDenoise">Denoise</label><input id="ssgSurgDenoise" type="number" min="0" max="1" step="0.01" class="ssg-surg-input" value="${escapeHtml(dr.denoise)}"></div>
                    <div class="ssg-surg-field"><label for="ssgSurgFlowShift">FlowMatch Shift</label><input id="ssgSurgFlowShift" type="number" min="0" max="20" step="0.1" placeholder="Auto" class="ssg-surg-input" value="${fsVal}"></div>
                </div>
                <div class="ssg-surg-grid-2">
                    <div class="ssg-surg-field"><label for="ssgSurgWidth">Width</label><input id="ssgSurgWidth" type="number" min="64" step="8" class="ssg-surg-input" value="${escapeHtml(dr.width)}"></div>
                    <div class="ssg-surg-field"><label for="ssgSurgHeight">Height</label><input id="ssgSurgHeight" type="number" min="64" step="8" class="ssg-surg-input" value="${escapeHtml(dr.height)}"></div>
                </div>
            </div>`;

    function renderEditor() {
        const isEditing = state.editingQueueIndex >= 0;
        editBadgeEl.textContent = isEditing ? `Editing Queue #${state.editingQueueIndex + 1}` : "";
        if (state.parsing) {
            editorPaneEl.innerHTML = `<div class="ssg-surg-empty">Parsing sidecar report…</div>`;
            return;
        }
        if (!state.parsed || !state.draft) {
            editorPaneEl.innerHTML = `<div class="ssg-surg-empty">Select a Matrix Sweep sidecar on the left to inspect locked metadata and edit surgical overrides.</div>`;
            return;
        }
        const lk = state.parsed.locked || {};
        const dr = state.draft;
        const boxes = Array.isArray(dr.regional_boxes) ? dr.regional_boxes : [];
        const stripped = Array.isArray(state.parsed.stripped_sections) ? state.parsed.stripped_sections : [];
        const boxHtml = boxes.map((box, idx) => `
            <div class="ssg-surg-region-card">
                <div class="ssg-surg-region-head">
                    <span><span class="ssg-surg-swatch" style="background:${escapeHtml(box.color || "#00E5FF")};"></span>Regional Box ${escapeHtml(box.id)}</span>
                    <span>[${escapeHtml((box.coords || []).join(", "))}]</span>
                </div>
                <textarea data-ssg-surg-box="${idx}" class="ssg-surg-textarea" rows="3">${escapeHtml(box.prompt)}</textarea>
            </div>`).join("");

        editorPaneEl.innerHTML = `
            ${renderLockedSectionHtml(lk, stripped)}
            ${renderParamsSectionHtml(dr)}
            <div class="ssg-surg-section">
                <div class="ssg-surg-section-title"><span>Prompt Split Editor</span></div>
                <div class="ssg-surg-field">
                    <label for="ssgSurgGlobalPrompt">Global Prompt</label>
                    <textarea id="ssgSurgGlobalPrompt" class="ssg-surg-textarea" rows="4">${escapeHtml(dr.global_prompt)}</textarea>
                </div>
                <div class="ssg-surg-field">
                    <label for="ssgSurgNegPrompt">Negative Prompt</label>
                    <textarea id="ssgSurgNegPrompt" class="ssg-surg-textarea" rows="3">${escapeHtml(dr.negative_prompt)}</textarea>
                </div>
                ${boxHtml}
                <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:4px;">
                    <button type="button" class="ssg-surg-btn ssg-surg-btn-cyan" id="ssgSurgAddQueueBtn">${isEditing ? "✓ Update Queued Shot" : "+ Add to Surgical Queue"}</button>
                    ${isEditing ? `<button type="button" class="ssg-surg-btn" id="ssgSurgCancelEditBtn">Cancel Edit</button>` : ""}
                    <button type="button" class="ssg-surg-btn" id="ssgSurgResetDraftBtn">Reset to Sidecar</button>
                </div>
            </div>
        `;

        editorPaneEl.querySelector("#ssgSurgSeedPlus")?.addEventListener("click", () => {
            readDraftFromDom();
            const cur = Number.parseInt(String(state.draft?.seed ?? ""), 10);
            state.draft.seed = Number.isFinite(cur) && cur >= 0 ? cur + 1 : 1;
            const inp = editorPaneEl.querySelector("#ssgSurgSeed");
            if (inp) inp.value = String(state.draft.seed);
        });
        editorPaneEl.querySelector("#ssgSurgSeedRand")?.addEventListener("click", () => {
            readDraftFromDom();
            state.draft.seed = generateRandomSeed();
            const inp = editorPaneEl.querySelector("#ssgSurgSeed");
            if (inp) inp.value = String(state.draft.seed);
        });
        editorPaneEl.querySelector("#ssgSurgAddQueueBtn")?.addEventListener("click", addOrUpdateQueue);
        editorPaneEl.querySelector("#ssgSurgCancelEditBtn")?.addEventListener("click", () => {
            state.editingQueueIndex = -1;
            if (state.parsed) state.draft = deepCloneEditable(state.parsed.editable);
            renderEditor();
            renderQueue();
        });
        editorPaneEl.querySelector("#ssgSurgResetDraftBtn")?.addEventListener("click", () => {
            if (state.parsed) {
                state.draft = deepCloneEditable(state.parsed.editable);
                renderEditor();
            }
        });
    }

    }

    function renderQueue() {
        const count = state.queue.length;
        queueCountEl.textContent = String(count);
        clearQueueBtn.disabled = count === 0 || state.arming;
        runBtn.disabled = count === 0 || state.arming;
        runBtn.textContent = state.arming
            ? "Arming Lane 99…"
            : `▶ Run Surgical Sweep (${count})`;

        if (!count) {
            queueListEl.innerHTML = `<div class="ssg-surg-empty">No shots queued yet.<br>Edit a sidecar and click <strong>+ Add to Surgical Queue</strong>.</div>`;
            return;
        }
        queueListEl.innerHTML = state.queue.map((item, idx) => {
            const lk = item.locked || {};
            const ed = item.editable || {};
            const srcName = String(item.source_sidecar || "").split("/").pop();
            const editingCls = idx === state.editingQueueIndex ? " is-editing" : "";
            return `
                <div class="ssg-surg-q-card${editingCls}">
                    <div class="ssg-surg-q-top">
                        <span class="ssg-surg-q-title">#${idx + 1} · ${escapeHtml(lk.display_name || lk.family_key || "Shot")}</span>
                        <span class="ssg-surg-q-meta">Seed ${escapeHtml(ed.seed)}</span>
                    </div>
                    <div class="ssg-surg-q-meta" title="${escapeHtml(srcName)}">${escapeHtml(srcName)}</div>
                    <div class="ssg-surg-q-meta">${escapeHtml(ed.width)}×${escapeHtml(ed.height)} · ${escapeHtml(ed.steps)}st · CFG ${escapeHtml(ed.cfg)} · ${escapeHtml(ed.sampler_name)}/${escapeHtml(ed.scheduler)}</div>
                    <div class="ssg-surg-q-actions">
                        <button type="button" class="ssg-surg-btn" data-q-edit="${idx}">Edit</button>
                        <button type="button" class="ssg-surg-btn" data-q-dup="${idx}">+1 Dup</button>
                        <button type="button" class="ssg-surg-btn ssg-surg-btn-danger" data-q-del="${idx}">Remove</button>
                    </div>
                </div>
            `;
        }).join("");

        queueListEl.querySelectorAll("[data-q-edit]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const idx = Number(btn.dataset.qEdit);
                const item = state.queue[idx];
                if (!item) return;
                state.editingQueueIndex = idx;
                state.selectedSidecarPath = item.source_sidecar;
                state.parsed = { locked: item.locked, editable: deepCloneEditable(item.editable), stripped_sections: [] };
                state.draft = deepCloneEditable(item.editable);
                renderSidecars();
                renderEditor();
                renderQueue();
            });
        });
        queueListEl.querySelectorAll("[data-q-dup]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const idx = Number(btn.dataset.qDup);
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
                renderQueue();
            });
        });
        queueListEl.querySelectorAll("[data-q-del]").forEach((btn) => {
            btn.addEventListener("click", () => {
                const idx = Number(btn.dataset.qDel);
                state.queue.splice(idx, 1);
                if (state.editingQueueIndex === idx) state.editingQueueIndex = -1;
                else if (state.editingQueueIndex > idx) state.editingQueueIndex -= 1;
                renderEditor();
                renderQueue();
            });
        });
    }

    function addOrUpdateQueue() {
        if (!state.parsed || !state.draft) return;
        readDraftFromDom();
        const lk = state.parsed.locked || {};
        const jobItem = {
            source_sidecar: lk.source_sidecar || state.selectedSidecarPath,
            sweep_dir: lk.sweep_dir || state.sweepDir,
            locked: { ...lk, loras: Array.isArray(lk.loras) ? [...lk.loras] : [] },
            editable: deepCloneEditable(state.draft),
        };
        if (state.editingQueueIndex >= 0 && state.editingQueueIndex < state.queue.length) {
            state.queue[state.editingQueueIndex] = jobItem;
            state.editingQueueIndex = -1;
            setStatus("Updated queued shot.", false);
        } else {
            state.queue.push(jobItem);
            setStatus(`Queued shot #${state.queue.length} (${jobItem.editable.width}×${jobItem.editable.height}, seed ${jobItem.editable.seed}).`, false);
        }
        renderEditor();
        renderQueue();
    }

    async function selectSidecar(sidecarPath) {
        if (!sidecarPath) return;
        state.selectedSidecarPath = sidecarPath;
        state.editingQueueIndex = -1;
        state.parsing = true;
        setStatus("");
        renderSidecars();
        renderEditor();
        try {
            const res = await fetch("/api/ssg/brb/surgical/parse", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    sidecar_path: sidecarPath,
                    sweep_dir: state.sweepDir,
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
            setStatus(err?.message || "Failed to parse sidecar.", true);
        } finally {
            state.parsing = false;
            renderEditor();
            renderQueue();
        }
    }

    async function loadSidecarsForFolder(sweepDir) {
        state.sweepDir = String(sweepDir || "");
        state.sidecars = [];
        state.selectedSidecarPath = "";
        state.parsed = null;
        state.draft = null;
        state.editingQueueIndex = -1;
        state.queue = [];
        state.loadingSidecars = true;
        setStatus("");
        renderFolders();
        renderSidecars();
        renderEditor();
        renderQueue();
        if (!state.sweepDir) {
            state.loadingSidecars = false;
            renderSidecars();
            return;
        }
        try {
            const res = await fetch(`/api/ssg/brb/surgical/sidecars?sweep_dir=${encodeURIComponent(state.sweepDir)}`, {
                cache: "no-store",
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok || data?.status === "error") {
                throw new Error(data?.error || `Failed to load sidecars (HTTP ${res.status})`);
            }
            state.sidecars = Array.isArray(data.sidecars) ? data.sidecars : [];
            state.loadingSidecars = false;
            renderSidecars();
            if (state.sidecars.length > 0) {
                await selectSidecar(state.sidecars[0].sidecar_path);
            }
        } catch (err) {
            state.loadingSidecars = false;
            setStatus(err?.message || "Could not load sidecars.", true);
            renderSidecars();
        }
    }

    async function loadFolders() {
        state.loadingFolders = true;
        setStatus("");
        renderSidecars();
        try {
            const [meta, res] = await Promise.all([
                fetchSamplerAndSchedulerOptions(fetchApi),
                fetch("/api/ssg/brb/surgical/folders", { cache: "no-store" }),
            ]);
            state.samplers = meta.samplers;
            state.schedulers = meta.schedulers;
            const data = await res.json().catch(() => ({}));
            if (!res.ok || data?.status === "error") {
                throw new Error(data?.error || `Failed to load sweep folders (HTTP ${res.status})`);
            }
            state.folders = Array.isArray(data.folders) ? data.folders : [];
            const defDir = String(data.default_sweep_dir || state.folders[0]?.sweep_dir || "");
            state.loadingFolders = false;
            await loadSidecarsForFolder(defDir);
        } catch (err) {
            state.loadingFolders = false;
            state.folders = [];
            renderFolders();
            renderSidecars();
            setStatus(err?.message || "Failed to discover Matrix_Sweep folders.", true);
        }
    }

    async function runSurgicalSweep() {
        if (state.arming || !state.queue.length) return;
        state.arming = true;
        setStatus("Arming Surgical Sweep on Lane 99…", false);
        renderQueue();
        try {
            const res = await fetch("/api/ssg/brb/surgical/arm", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    jobs: state.queue.map((q) => ({
                        source_sidecar: q.source_sidecar,
                        sweep_dir: state.sweepDir,
                        editable: deepCloneEditable(q.editable),
                    })),
                    sweep_dir: state.sweepDir,
                    source: "canvas",
                }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok || !data?.success) {
                throw new Error(data?.error || `Arm failed (HTTP ${res.status})`);
            }
            const totalRuns = Math.max(0, Number(data.total_runs || 0));
            if (totalRuns <= 0) {
                throw new Error("Armed surgical plan returned 0 runnable jobs.");
            }
            dismiss();
            if (typeof onRunSurgicalSweep === "function") {
                await onRunSurgicalSweep(data);
            }
        } catch (err) {
            setStatus(err?.message || "Failed to arm Surgical Sweep.", true);
        } finally {
            state.arming = false;
            if (overlay.isConnected) renderQueue();
        }
    }

    folderSelect.addEventListener("change", () => loadSidecarsForFolder(folderSelect.value));
    filterInput.addEventListener("input", () => {
        state.filterText = filterInput.value;
        renderSidecars();
    });
    refreshBtn.addEventListener("click", () => loadFolders());
    clearQueueBtn.addEventListener("click", () => {
        state.queue = [];
        state.editingQueueIndex = -1;
        setStatus("Surgical queue cleared.", false);
        renderEditor();
        renderQueue();
    });
    runBtn.addEventListener("click", runSurgicalSweep);

    renderQueue();
    await loadFolders();
}


