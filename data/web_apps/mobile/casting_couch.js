// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/casting_couch.js
// Status: Standalone Casting Couch (/ssg/casting_couch) Mobile Client Controller, Multi-Select Folder Trees, Dynamic Arch-Synced LoRA Pruning & Session Gallery
// ==========================================================================

const CHIME_KEY = "ssg_cc_chime_enabled";
const SESSION_STORAGE_KEY = "ssg_cc_session";
const CLIENT_ID = `ssg_cc_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
const MAX_BATCH_COUNT = 20;

let CATALOG = null;
let ACTIVE_SESSION = "";
let BATCH_COUNT = 1;
let CHIME_ENABLED = localStorage.getItem(CHIME_KEY) !== "0";
let ACTIVE_VIEW = "setup";
let ACTIVE_PROMPTS = new Set();
let GALLERY_IMAGES = [];
let LB_IDX = 0;
let CC_LB_ZOOM = null;
let ACTIVE_TREE_MODAL = null;
let READY_BANNER_ON_END = null;

let CC_WS = null;
let CC_WS_TIMER = null;
let CC_WS_PAUSED = false;
let CC_QUEUE_POLL_TIMER = null;
let CC_QUEUE_SYNC_INFLIGHT = false;
let CC_HISTORY_READY = false;
let CC_POPSTATE_SKIP = 0;
let LAST_SEQ_WALK_THEME_ID = "";
let OVERSEER_VRAM_LOCK = { locked: false, model: "", vram_mb: 0 };

function applyCcVramLock(lockInfo) {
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
  const btn = document.getElementById("ccLaunchBtn");
  if (btn) {
    btn.disabled = locked;
    btn.title = locked ? `ComfyUI locked while Overseer holds ${model} in VRAM` : "";
  }
}

async function checkCcVramLock(forceRefresh = false) {
  try {
    const url = forceRefresh ? "/ssg/mobile/vram_lock?refresh=1" : "/ssg/mobile/vram_lock";
    const res = await fetch(url, { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      applyCcVramLock(data);
      return data;
    }
  } catch (_) {}
  return OVERSEER_VRAM_LOCK;
}

const CONTENT_RATING_CYCLE = ["SFW Only", "Both", "NSFW"];
const CAST_PAIRING_CYCLE = ["Auto/Any", "Hetero", "Yuri", "BL", "Futa"];

const STATE = {
  selectedModels: new Set(),
  selectedLoras: new Set(),
  contentRating: "SFW Only",
  castPairing: "Auto/Any",
  selectedCasts: new Set(),
  selectedMediums: new Set(),
  selectedThemes: new Set(),
};

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function normPath(p) {
  return String(p || "").replace(/\\/g, "/").trim();
}

function getLocalDateStr() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function showToast(msg, isErr = false) {
  const stack = document.getElementById("ccToasts");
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

function formatSessionDisplay(relPath) {
  const clean = String(relPath || "").trim();
  if (!clean) return "Session pending";
  const parts = clean.split("/");
  if (parts.length === 2) return `Session ${parts[0]} / #${parts[1]}`;
  return `Session ${clean}`;
}

function readCachedTodaySession() {
  try {
    const raw = String(sessionStorage.getItem(SESSION_STORAGE_KEY) || "").trim();
    if (!raw) return "";
    const today = getLocalDateStr();
    if (raw.startsWith(`${today}/`)) return raw;
    try {
      const parsed = JSON.parse(raw);
      if (parsed && parsed.date === today && parsed.rel_path) {
        return String(parsed.rel_path).trim();
      }
    } catch (_) {}
  } catch (_) {}
  return "";
}

function writeCachedSession(relPath) {
  try {
    if (relPath) sessionStorage.setItem(SESSION_STORAGE_KEY, relPath);
  } catch (_) {}
}

async function ensureCastingSession({ forceNew = false } = {}) {
  const currentVal = readCachedTodaySession() || ACTIVE_SESSION;
  let res;
  if (forceNew) {
    const reqBody = { app: "casting_couch" };
    if (currentVal) reqBody.current_session = currentVal;
    res = await fetch("/ssg/mobile/session/new", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody),
    });
  } else {
    const params = new URLSearchParams({ app: "casting_couch" });
    if (currentVal) params.set("current_session", currentVal);
    res = await fetch(`/ssg/mobile/session?${params.toString()}`, { cache: "no-store" });
  }
  const data = await res.json();
  if (!res.ok || !data?.rel_path) {
    throw new Error(data?.error || `Session allocation failed (HTTP ${res.status})`);
  }
  ACTIVE_SESSION = String(data.rel_path).trim();
  writeCachedSession(ACTIVE_SESSION);
  updateHeaderSubtitle();
  return ACTIVE_SESSION;
}

async function startNewSession() {
  try {
    const relPath = await ensureCastingSession({ forceNew: true });
    GALLERY_IMAGES = [];
    hideReadyBanner();
    const card = document.getElementById("ccLatestCard");
    const img = document.getElementById("ccLatestImg");
    if (card) card.hidden = true;
    if (img) img.removeAttribute("src");
    await refreshGallery();
    showToast(`New session started: ${relPath}`);
  } catch (err) {
    showToast(`New session error: ${err.message}`, true);
  }
}

function lookupModelWarning(modelPath) {
  const warnings = CATALOG?.model_warnings;
  if (!warnings || typeof warnings !== "object" || !modelPath) return null;
  const normalized = normPath(modelPath);
  return warnings[normalized] || warnings[modelPath] || null;
}

function getAllModels() {
  return Array.isArray(CATALOG?.models) ? CATALOG.models : [];
}

function getAllLoras() {
  return Array.isArray(CATALOG?.loras) ? CATALOG.loras : [];
}

function normalizeThemeParentCategory(rawCategory) {
  const clean = normPath(rawCategory).replace(/^\/+|\/+$/g, "");
  if (!clean) return "Uncategorized";
  const top = clean.split("/")[0].trim();
  return top || "Uncategorized";
}

function sanitizeThemeLeafLabel(rawLabel) {
  return String(rawLabel || "").replace(/[\\/]+/g, "-").trim();
}

function buildThemeTreePath(theme) {
  const parentCat = normalizeThemeParentCategory(theme?.category);
  const leaf = sanitizeThemeLeafLabel(theme?.label || theme?.theme_id || "Theme");
  return `${parentCat}/${leaf}`;
}

function getVisibleThemes() {
  if (!CATALOG) return [];
  const filterKeepers = (list) =>
    (Array.isArray(list) ? list : []).filter(
      (t) => normalizeThemeParentCategory(t?.category).toLowerCase() !== "keepers"
    );
  if (STATE.contentRating === "SFW Only") {
    const src = Array.isArray(CATALOG.sfw_themes)
      ? CATALOG.sfw_themes
      : (Array.isArray(CATALOG.themes) ? CATALOG.themes.filter((t) => !t.is_nsfw) : []);
    return filterKeepers(src);
  }
  if (STATE.contentRating === "NSFW") {
    const src = Array.isArray(CATALOG.nsfw_themes)
      ? CATALOG.nsfw_themes
      : (Array.isArray(CATALOG.themes) ? CATALOG.themes.filter((t) => Boolean(t.is_nsfw)) : []);
    return filterKeepers(src);
  }
  return filterKeepers(CATALOG.themes);
}

function getActiveModelLoraFamilies() {
  const models = getAllModels();
  const families = new Set();
  const sourceModels = STATE.selectedModels.size > 0
    ? models.filter((m) => STATE.selectedModels.has(m.path))
    : models;

  for (const m of sourceModels) {
    const key = String(m.target_lora_key || "").trim().toLowerCase();
    if (key) families.add(key);
  }
  if (families.size === 0 && STATE.selectedModels.size === 0) {
    for (const f of (CATALOG?.installed_lora_families || [])) {
      const k = String(f || "").trim().toLowerCase();
      if (k) families.add(k);
    }
  }
  return families;
}

function partitionLorasByActiveModels() {
  const activeFamilies = getActiveModelLoraFamilies();
  const allLoras = getAllLoras();
  const compatibleChars = [];
  const incompatibleOrNonChars = [];

  for (const lora of allLoras) {
    const fam = String(lora.family || lora.target_lora_key || "unknown").trim().toLowerCase();
    const isChar = Boolean(lora.is_character);
    const matchesArch = activeFamilies.size > 0 && fam !== "unknown" && activeFamilies.has(fam);
    if (isChar && matchesArch) {
      compatibleChars.push(lora);
    } else {
      let reason = "";
      if (!isChar) {
        reason = lora.classification || "Non-Character";
      } else if (fam === "unknown") {
        reason = "Unknown Arch";
      } else {
        reason = `Arch: ${lora.family || fam}`;
      }
      incompatibleOrNonChars.push({ ...lora, _drawerReason: reason });
    }
  }

  return { compatibleChars, incompatibleOrNonChars, activeFamilies };
}

function pruneLorasForModelSelection({ notify = true } = {}) {
  if (STATE.selectedLoras.size === 0) return 0;
  const { compatibleChars } = partitionLorasByActiveModels();
  const allowed = new Set(compatibleChars.map((l) => l.path));
  let pruned = 0;
  for (const path of Array.from(STATE.selectedLoras)) {
    if (!allowed.has(path)) {
      STATE.selectedLoras.delete(path);
      pruned += 1;
    }
  }
  if (pruned > 0 && notify) {
    showToast(`Pruned ${pruned} incompatible Character LoRA${pruned > 1 ? "s" : ""}`);
  }
  return pruned;
}

function pruneThemesForContentRating({ notify = false } = {}) {
  if (STATE.selectedThemes.size === 0) return 0;
  const allowed = new Set(getVisibleThemes().map((t) => t.theme_id));
  let pruned = 0;
  for (const tid of Array.from(STATE.selectedThemes)) {
    if (!allowed.has(tid)) {
      STATE.selectedThemes.delete(tid);
      pruned += 1;
    }
  }
  if (pruned > 0 && notify) {
    showToast(`Cleared ${pruned} hidden theme${pruned > 1 ? "s" : ""} for ${STATE.contentRating} mode`);
  }
  return pruned;
}

function buildNestedTree(entries, pathFn) {
  const root = { name: "", path: "", folders: new Map(), items: [] };
  for (const entry of entries) {
    const rel = normPath(pathFn(entry)).replace(/^\/+|\/+$/g, "");
    if (!rel) continue;
    const parts = rel.split("/").filter(Boolean);
    let node = root;
    let acc = "";
    for (let i = 0; i < parts.length - 1; i++) {
      const seg = parts[i];
      acc = acc ? `${acc}/${seg}` : seg;
      if (!node.folders.has(seg)) {
        node.folders.set(seg, { name: seg, path: acc, folders: new Map(), items: [] });
      }
      node = node.folders.get(seg);
    }
    node.items.push(entry);
  }
  return root;
}

function collectNodeKeys(node, keyFn, out = []) {
  for (const item of node.items) out.push(keyFn(item));
  for (const child of node.folders.values()) collectNodeKeys(child, keyFn, out);
  return out;
}

function collectCompleteFolderNames(node, selectedSet, keyFn, out = []) {
  for (const child of node.folders.values()) {
    const keys = collectNodeKeys(child, keyFn, []);
    if (keys.length > 0 && keys.every((k) => selectedSet.has(k))) {
      out.push(child.path);
    } else {
      collectCompleteFolderNames(child, selectedSet, keyFn, out);
    }
  }
  return out;
}

function summarizeTreeSelection(selectedSet, entries, keyFn, pathFn, singular, plural) {
  const count = selectedSet.size;
  if (count === 0) {
    return {
      constrained: false,
      title: `All Compatible ${plural} (Random)`,
      sub: `${entries.length} available`,
      pill: "ALL RANDOM",
    };
  }
  const tree = buildNestedTree(entries, pathFn);
  const fullFolders = collectCompleteFolderNames(tree, selectedSet, keyFn, []);
  const title = fullFolders.length > 0
    ? `${fullFolders.length} folder${fullFolders.length > 1 ? "s" : ""} · ${count} ${count === 1 ? singular : plural}`
    : `${count} ${count === 1 ? singular : plural} selected`;

  let sub = "";
  if (fullFolders.length > 0) {
    sub = fullFolders.slice(0, 3).join(", ") + (fullFolders.length > 3 ? ` +${fullFolders.length - 3} more` : "");
  } else {
    const selectedItems = entries.filter((e) => selectedSet.has(keyFn(e)));
    const names = selectedItems.slice(0, 3).map((e) => e.stem || e.label || keyFn(e));
    sub = names.join(", ") + (selectedItems.length > 3 ? ` +${selectedItems.length - 3} more` : "");
  }
  return {
    constrained: true,
    title,
    sub,
    pill: `${count} SELECTED`,
  };
}

function getRatingShortLabel(rating = STATE.contentRating) {
  if (rating === "NSFW") return "NSFW";
  if (rating === "Both") return "BOTH";
  return "SFW";
}

function updateHeaderSubtitle() {
  const subEl = document.getElementById("ccSubStatus");
  if (!subEl) return;
  const parts = [formatSessionDisplay(ACTIVE_SESSION)];
  const filters = [getRatingShortLabel()];
  if (STATE.selectedModels.size > 0) filters.push(`${STATE.selectedModels.size}M`);
  if (STATE.selectedLoras.size > 0) filters.push(`${STATE.selectedLoras.size}L`);
  if (STATE.selectedCasts.size > 0 && STATE.selectedCasts.size < 4) {
    filters.push(`Cast ${Array.from(STATE.selectedCasts).sort((a, b) => a - b).join("/")}`);
  } else {
    filters.push("1–4");
  }
  if (STATE.castPairing && STATE.castPairing !== "Auto/Any") {
    filters.push(STATE.castPairing);
  }
  if (STATE.selectedThemes.size > 0) filters.push(`${STATE.selectedThemes.size}T`);
  parts.push(filters.join(" · "));
  subEl.textContent = parts.join(" · ");
}

function renderMediumChips() {
  const grid = document.getElementById("ccMediumGrid");
  if (!grid) return;
  const mediums = Array.isArray(CATALOG?.base_mediums) ? CATALOG.base_mediums : [];
  if (!mediums.length) {
    grid.innerHTML = `<span class="cc-tree-sub">No base mediums found</span>`;
    return;
  }
  grid.innerHTML = mediums.map((m) => {
    const active = STATE.selectedMediums.has(m.card_id);
    return `<button type="button" class="cc-chip-btn${active ? " active" : ""}" data-cc-medium="${esc(m.card_id)}">${esc(m.label || m.card_id)}</button>`;
  }).join("");
  grid.querySelectorAll("[data-cc-medium]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.ccMedium;
      if (STATE.selectedMediums.has(id)) STATE.selectedMediums.delete(id);
      else STATE.selectedMediums.add(id);
      renderSetupSummaries();
    });
  });
}

function renderPoolCards() {
  const allModels = getAllModels();
  const modelSum = summarizeTreeSelection(
    STATE.selectedModels, allModels, (m) => m.path, (m) => m.path, "model", "models"
  );
  const modelNameEl = document.getElementById("ccModelSummaryName");
  const modelSubEl = document.getElementById("ccModelSummarySub");
  const modelPill = document.getElementById("ccModelCountPill");
  const modelClear = document.getElementById("ccModelClearBtn");
  if (modelNameEl) {
    modelNameEl.textContent = modelSum.constrained ? modelSum.title : "All Compatible Models (Random)";
    modelNameEl.classList.toggle("is-empty", !modelSum.constrained);
  }
  if (modelSubEl) modelSubEl.textContent = modelSum.sub;
  if (modelPill) {
    modelPill.textContent = modelSum.pill;
    modelPill.classList.toggle("ssg-pill-cyan", modelSum.constrained);
  }
  if (modelClear) modelClear.hidden = !modelSum.constrained;

  const { compatibleChars, incompatibleOrNonChars, activeFamilies } = partitionLorasByActiveModels();
  const loraSum = summarizeTreeSelection(
    STATE.selectedLoras, compatibleChars, (l) => l.path, (l) => l.path, "Character LoRA", "Character LoRAs"
  );
  const famList = Array.from(activeFamilies).sort().map((f) => f.toUpperCase()).join(", ");
  const loraNameEl = document.getElementById("ccLoraSummaryName");
  const loraSubEl = document.getElementById("ccLoraSummarySub");
  const loraPill = document.getElementById("ccLoraCountPill");
  const loraClear = document.getElementById("ccLoraClearBtn");
  if (loraNameEl) {
    loraNameEl.textContent = loraSum.constrained
      ? loraSum.title
      : (compatibleChars.length > 0 ? "All Compatible Character LoRAs (Random)" : "No Compatible Character LoRAs");
    loraNameEl.classList.toggle("is-empty", !loraSum.constrained);
  }
  if (loraSubEl) {
    loraSubEl.textContent = loraSum.constrained
      ? loraSum.sub
      : `${compatibleChars.length} compatible (${famList || "any"}) · ${incompatibleOrNonChars.length} filtered`;
  }
  if (loraPill) {
    loraPill.textContent = loraSum.constrained ? loraSum.pill : `${compatibleChars.length} AVAIL`;
    loraPill.classList.toggle("ssg-pill-cyan", loraSum.constrained);
  }
  if (loraClear) loraClear.hidden = !loraSum.constrained;
}

function renderRulesCard() {
  const ratingBtn = document.getElementById("ccRatingCycleBtn");
  const ratingVal = document.getElementById("ccRatingCycleVal");
  if (ratingBtn) {
    ratingBtn.classList.toggle("is-rating-sfw", STATE.contentRating === "SFW Only");
    ratingBtn.classList.toggle("is-rating-both", STATE.contentRating === "Both");
    ratingBtn.classList.toggle("is-rating-nsfw", STATE.contentRating === "NSFW");
    ratingBtn.setAttribute("aria-label", `Content rating: ${STATE.contentRating}. Tap to cycle.`);
  }
  if (ratingVal) ratingVal.textContent = STATE.contentRating;

  const pairingBtn = document.getElementById("ccPairingCycleBtn");
  const pairingVal = document.getElementById("ccPairingCycleVal");
  const isDefaultPairing = !STATE.castPairing || STATE.castPairing === "Auto/Any";
  if (pairingBtn) {
    pairingBtn.classList.toggle("is-pairing-default", isDefaultPairing);
    pairingBtn.classList.toggle("is-pairing-active", !isDefaultPairing);
    pairingBtn.setAttribute("aria-label", `Cast pairing: ${STATE.castPairing}. Tap to cycle.`);
  }
  if (pairingVal) pairingVal.textContent = STATE.castPairing;

  document.querySelectorAll("[data-cc-cast]").forEach((btn) => {
    const n = Number(btn.dataset.ccCast);
    btn.classList.toggle("active", STATE.selectedCasts.has(n));
  });
  const castArr = Array.from(STATE.selectedCasts).sort((a, b) => a - b);
  const castText = (castArr.length === 0 || castArr.length === 4) ? "Random 1–4" : `Cast: ${castArr.join(", ")}`;
  const castHint = document.getElementById("ccCastHint");
  if (castHint) castHint.textContent = castText;

  const medCount = STATE.selectedMediums.size;
  const medHint = document.getElementById("ccMediumHint");
  const medClear = document.getElementById("ccMediumClearBtn");
  if (medHint) medHint.textContent = medCount > 0 ? `${medCount} selected` : "All Random";
  if (medClear) medClear.hidden = medCount === 0;
  renderMediumChips();

  const visibleThemes = getVisibleThemes();
  const themeSum = summarizeTreeSelection(
    STATE.selectedThemes, visibleThemes, (t) => t.theme_id, buildThemeTreePath, "theme", "themes"
  );
  const themeNameEl = document.getElementById("ccThemeSummaryName");
  const themeSubEl = document.getElementById("ccThemeSummarySub");
  const themeHint = document.getElementById("ccThemeHint");
  const themeClear = document.getElementById("ccThemeClearBtn");
  if (themeNameEl) {
    themeNameEl.textContent = themeSum.constrained ? themeSum.title : "All Themes (Random)";
    themeNameEl.classList.toggle("is-empty", !themeSum.constrained);
  }
  if (themeSubEl) {
    const ratingScopeLabel = STATE.contentRating === "NSFW"
      ? "NSFW"
      : (STATE.contentRating === "Both" ? "SFW + NSFW" : "SFW");
    const randomPoolCount = visibleThemes.filter((t) => !t?.is_benchmark).length;
    themeSubEl.textContent = themeSum.constrained
      ? themeSum.sub
      : `${randomPoolCount} ${ratingScopeLabel} themes available`;
  }
  if (themeHint) themeHint.textContent = themeSum.constrained ? `${STATE.selectedThemes.size} selected` : "All Random";
  if (themeClear) themeClear.hidden = !themeSum.constrained;

  const rulesPill = document.getElementById("ccRulesPill");
  if (rulesPill) {
    const ratingShort = getRatingShortLabel();
    const castShort = (castArr.length === 0 || castArr.length === 4) ? "1–4" : castArr.join("/");
    const pillParts = [ratingShort, castShort];
    if (!isDefaultPairing) pillParts.push(STATE.castPairing);
    rulesPill.textContent = pillParts.join(" · ");
    rulesPill.classList.toggle("ssg-pill-cyan", STATE.contentRating === "SFW Only");
    rulesPill.classList.toggle("ssg-pill-amber", STATE.contentRating === "Both");
    rulesPill.classList.toggle("ssg-pill-red", STATE.contentRating === "NSFW");
  }
}

function renderSetupSummaries() {
  if (!CATALOG) return;
  renderPoolCards();
  renderRulesCard();
  updateHeaderSubtitle();
}

function closeTreeModal({ fromHistory = false } = {}) {
  if (!ACTIVE_TREE_MODAL) return;
  const active = ACTIVE_TREE_MODAL;
  ACTIVE_TREE_MODAL = null;
  if (active.onKeydown) window.removeEventListener("keydown", active.onKeydown);
  if (active.el?.parentNode) active.el.parentNode.removeChild(active.el);
  if (!fromHistory) stepBackHistory("tree");
  if (typeof active.onClose === "function") active.onClose();
}

function buildTreeLeafRow(entry, ctx, { selectable = true } = {}) {
  const key = ctx.keyFn(entry);
  const isSelected = selectable && ctx.selectedSet.has(key);
  const warnInfo = ctx.warningFn ? ctx.warningFn(entry) : null;
  const hasWarn = Boolean(warnInfo && (warnInfo.badge || warnInfo.reason));

  const row = document.createElement("div");
  row.className = "ssg-tree-file";
  if (isSelected) row.classList.add("is-selected");
  if (hasWarn) row.classList.add("is-warn");
  if (!selectable) row.classList.add("cc-tree-file-disabled");

  const left = document.createElement("div");
  left.className = "ssg-tree-file-left";

  if (selectable) {
    const box = document.createElement("span");
    box.className = "cc-tree-checkbox";
    box.setAttribute("aria-hidden", "true");
    box.textContent = isSelected ? "✓" : "";
    left.appendChild(box);
  } else {
    const icon = document.createElement("span");
    icon.className = "ssg-tree-file-icon";
    icon.textContent = "⊘";
    left.appendChild(icon);
  }

  const info = document.createElement("div");
  info.className = "ssg-tree-file-info";

  const nameSpan = document.createElement("span");
  nameSpan.className = "ssg-tree-file-name";
  nameSpan.textContent = ctx.labelFn(entry);
  info.appendChild(nameSpan);

  const pillInfo = ctx.pillFn ? ctx.pillFn(entry, warnInfo) : null;
  const subText = ctx.subFn ? ctx.subFn(entry, warnInfo) : "";
  if ((pillInfo && pillInfo.text) || subText) {
    const metaRow = document.createElement("div");
    metaRow.className = "cc-tree-meta-row";
    if (pillInfo && pillInfo.text) {
      const pillSpan = document.createElement("span");
      pillSpan.className = `cc-tree-meta-pill ${pillInfo.cls || "cc-tree-badge-fam"}`;
      pillSpan.textContent = pillInfo.text;
      metaRow.appendChild(pillSpan);
    }
    if (subText) {
      const subSpan = document.createElement("span");
      subSpan.className = hasWarn ? "ssg-tree-file-reason" : "cc-tree-sub";
      subSpan.textContent = subText;
      metaRow.appendChild(subSpan);
    }
    info.appendChild(metaRow);
  }

  left.appendChild(info);
  row.appendChild(left);

  const badgeInfo = ctx.badgeFn ? ctx.badgeFn(entry, warnInfo) : null;
  if (badgeInfo && badgeInfo.text) {
    const badge = document.createElement("span");
    badge.className = `ssg-tree-badge ${badgeInfo.cls || "cc-tree-badge-fam"}`;
    badge.textContent = badgeInfo.text;
    row.appendChild(badge);
  }

  if (selectable) {
    row.addEventListener("click", () => {
      if (ctx.selectedSet.has(key)) ctx.selectedSet.delete(key);
      else ctx.selectedSet.add(key);
      ctx.onMutate();
    });
  }
  return row;
}

function renderTreeBranch(container, node, depth, ctx, { selectable = true } = {}) {
  const { isFiltering, lowerFilter, openFolders, selectedSet, keyFn, searchFn, onMutate } = ctx;
  const folderNames = Array.from(node.folders.keys()).sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: "base" })
  );
  let hasVisible = false;

  for (const fname of folderNames) {
    const child = node.folders.get(fname);
    const allKeys = collectNodeKeys(child, keyFn, []);
    if (allKeys.length === 0) continue;

    const folderWrap = document.createElement("div");
    const row = document.createElement("div");
    row.className = "ssg-tree-folder";

    const isOpen = isFiltering || openFolders.has(child.path);

    const left = document.createElement("div");
    left.className = "ssg-tree-folder-left";

    const caret = document.createElement("span");
    caret.className = "ssg-tree-caret";
    caret.textContent = isOpen ? "▼" : "▶";

    const icon = document.createElement("span");
    icon.textContent = "📁";

    const nameEl = document.createElement("span");
    nameEl.className = "ssg-tree-folder-name";
    nameEl.textContent = `${child.name} (${allKeys.length})`;

    left.append(caret, icon, nameEl);
    row.appendChild(left);

    if (selectable) {
      let selectedCount = 0;
      for (const k of allKeys) if (selectedSet.has(k)) selectedCount += 1;
      const isAll = selectedCount === allKeys.length;
      const isPartial = selectedCount > 0 && !isAll;

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = `cc-tree-folder-toggle${isAll ? " is-all" : (isPartial ? " is-partial" : "")}`;
      toggleBtn.textContent = isAll
        ? `✓ All (${allKeys.length})`
        : (isPartial ? `◐ ${selectedCount}/${allKeys.length}` : "Select Folder");
      toggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (isAll) {
          for (const k of allKeys) selectedSet.delete(k);
        } else {
          for (const k of allKeys) selectedSet.add(k);
        }
        onMutate();
      });
      row.appendChild(toggleBtn);
    }

    const childrenWrap = document.createElement("div");
    childrenWrap.className = `ssg-tree-children${isOpen ? " open" : ""}`;

    row.addEventListener("click", (e) => {
      e.stopPropagation();
      const nextOpen = !childrenWrap.classList.contains("open");
      if (nextOpen) openFolders.add(child.path);
      else openFolders.delete(child.path);
      childrenWrap.classList.toggle("open", nextOpen);
      caret.textContent = nextOpen ? "▼" : "▶";
    });

    folderWrap.append(row, childrenWrap);
    const childVisible = renderTreeBranch(childrenWrap, child, depth + 1, ctx, { selectable });
    if (childVisible || !isFiltering) {
      container.appendChild(folderWrap);
      hasVisible = true;
    }
  }

  const sortedItems = [...node.items].sort((a, b) =>
    ctx.labelFn(a).localeCompare(ctx.labelFn(b), undefined, { sensitivity: "base" })
  );
  for (const item of sortedItems) {
    if (isFiltering && !searchFn(item).toLowerCase().includes(lowerFilter)) continue;
    hasVisible = true;
    container.appendChild(buildTreeLeafRow(item, ctx, { selectable }));
  }
  return hasVisible;
}

function openMultiSelectTreeModal(opts) {
  if (ACTIVE_TREE_MODAL) closeTreeModal({ fromHistory: true });
  const {
    title, tagLabel, entries, selectedSet, keyFn, pathFn, labelFn,
    subFn = null, pillFn = null, badgeFn = null, warningFn = null, searchFn = pathFn,
    emptyText = "No items available.",
    expandTopLevel = true,
    drawerTitle = "", drawerEntries = [], drawerSubFn = null, drawerPillFn = null, drawerBadgeFn = null,
    onChange = () => {},
  } = opts;

  const treeRoot = buildNestedTree(entries, pathFn);
  const drawerRoot = drawerEntries.length ? buildNestedTree(drawerEntries, pathFn) : null;
  const openFolders = new Set();
  if (expandTopLevel) {
    for (const child of treeRoot.folders.values()) openFolders.add(child.path);
  }
  for (const entry of entries) {
    if (!selectedSet.has(keyFn(entry))) continue;
    const segs = normPath(pathFn(entry)).split("/").filter(Boolean);
    let acc = "";
    for (let i = 0; i < segs.length - 1; i++) {
      acc = acc ? `${acc}/${segs[i]}` : segs[i];
      openFolders.add(acc);
    }
  }
  const drawerOpenFolders = new Set();
  let drawerExpanded = false;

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
      <div class="cc-tree-summary-bar">
        <span class="cc-tree-summary-text" id="ccTreeSummaryText"></span>
        <div class="cc-tree-summary-actions">
          <button type="button" class="cc-clear-pill" id="ccTreeClearTop" hidden>Clear All</button>
        </div>
      </div>
      <input type="text" class="ssg-tree-search" placeholder="Search folders or names…" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
    </div>
    <div class="ssg-tree-body"></div>
    <div class="cc-tree-footer">
      <button type="button" class="ssg-btn-ghost" id="ccTreeClearFoot">All Random</button>
      <button type="button" class="ssg-btn-cyan" id="ccTreeDoneBtn">Done</button>
    </div>
  `;

  const bodyEl = modal.querySelector(".ssg-tree-body");
  const searchEl = modal.querySelector(".ssg-tree-search");
  const sumTextEl = modal.querySelector("#ccTreeSummaryText");
  const clearTopBtn = modal.querySelector("#ccTreeClearTop");

  const redraw = () => {
    const scrollTop = bodyEl.scrollTop;
    const rawFilter = String(searchEl.value || "").trim();
    const isFiltering = rawFilter.length > 0;
    const lowerFilter = rawFilter.toLowerCase();

    const cnt = selectedSet.size;
    if (sumTextEl) {
      sumTextEl.textContent = cnt > 0
        ? `${cnt} of ${entries.length} selected`
        : `All ${entries.length} eligible (Random)`;
    }
    if (clearTopBtn) clearTopBtn.hidden = cnt === 0;

    bodyEl.innerHTML = "";
    const ctx = {
      isFiltering, lowerFilter, openFolders, selectedSet, keyFn, labelFn,
      subFn, pillFn, badgeFn, warningFn, searchFn,
      onMutate: () => {
        onChange();
        redraw();
      },
    };
    const anyVisible = renderTreeBranch(bodyEl, treeRoot, 0, ctx, { selectable: true });
    if (!anyVisible) {
      const emp = document.createElement("div");
      emp.className = "ssg-empty";
      emp.textContent = isFiltering ? "No matches for filter." : emptyText;
      bodyEl.appendChild(emp);
    }

    if (drawerRoot && drawerEntries.length > 0) {
      const drawerWrap = document.createElement("div");
      drawerWrap.className = "cc-tree-drawer";

      const headBtn = document.createElement("button");
      headBtn.type = "button";
      headBtn.className = "cc-tree-drawer-head";
      headBtn.innerHTML = `<span>${drawerExpanded ? "▼" : "▶"} ${esc(drawerTitle)}</span><span class="ssg-pill">${drawerEntries.length}</span>`;

      const drawerBody = document.createElement("div");
      drawerBody.className = "cc-tree-drawer-body";
      drawerBody.hidden = !drawerExpanded;

      headBtn.addEventListener("click", () => {
        drawerExpanded = !drawerExpanded;
        drawerBody.hidden = !drawerExpanded;
        headBtn.querySelector("span").textContent = `${drawerExpanded ? "▼" : "▶"} ${drawerTitle}`;
      });

      const drawerCtx = {
        isFiltering, lowerFilter, openFolders: drawerOpenFolders,
        selectedSet: new Set(), keyFn, labelFn,
        subFn: drawerSubFn || subFn,
        pillFn: drawerPillFn || pillFn,
        badgeFn: drawerBadgeFn || badgeFn,
        warningFn: null, searchFn, onMutate: () => {},
      };
      renderTreeBranch(drawerBody, drawerRoot, 0, drawerCtx, { selectable: false });
      drawerWrap.append(headBtn, drawerBody);
      bodyEl.appendChild(drawerWrap);
    }

    bodyEl.scrollTop = scrollTop;
  };

  const clearSelection = () => {
    selectedSet.clear();
    onChange();
    redraw();
  };

  modal.querySelector(".ssg-tree-close")?.addEventListener("click", () => closeTreeModal());
  modal.querySelector("#ccTreeDoneBtn")?.addEventListener("click", () => closeTreeModal());
  clearTopBtn?.addEventListener("click", clearSelection);
  modal.querySelector("#ccTreeClearFoot")?.addEventListener("click", clearSelection);
  searchEl?.addEventListener("input", redraw);

  const onKeydown = (e) => { if (e.key === "Escape") closeTreeModal(); };
  window.addEventListener("keydown", onKeydown);

  document.body.appendChild(modal);
  ACTIVE_TREE_MODAL = { el: modal, onKeydown, onClose: () => renderSetupSummaries() };
  pushHistoryState("tree");
  redraw();
}

function syncSequentialWalkBatch({ notify = true } = {}) {
  if (!CATALOG || STATE.selectedThemes.size !== 1) {
    LAST_SEQ_WALK_THEME_ID = "";
    return;
  }
  const [onlyId] = Array.from(STATE.selectedThemes);
  const pool = [...getVisibleThemes(), ...(Array.isArray(CATALOG.themes) ? CATALOG.themes : [])];
  const theme = pool.find((t) => t && t.theme_id === onlyId);
  const scCount = Number(theme?.scenario_count || 0);
  if (theme && theme.sequential_walk === true && scCount > 0) {
    if (LAST_SEQ_WALK_THEME_ID !== onlyId) {
      LAST_SEQ_WALK_THEME_ID = onlyId;
      BATCH_COUNT = Math.min(MAX_BATCH_COUNT, scCount);
      const countEl = document.getElementById("ccBatchCount");
      if (countEl) countEl.textContent = String(BATCH_COUNT);
      if (notify) {
        showToast(`Sequential walk theme: batch set to ${BATCH_COUNT} scenarios`);
      }
    }
  } else {
    LAST_SEQ_WALK_THEME_ID = "";
  }
}

function openModelTreeModal() {
  if (!CATALOG) return;
  openMultiSelectTreeModal({
    title: "Model Pool",
    tagLabel: "MODELS",
    entries: getAllModels(),
    selectedSet: STATE.selectedModels,
    keyFn: (m) => m.path,
    pathFn: (m) => m.path,
    labelFn: (m) => m.stem || m.path.split("/").pop(),
    warningFn: (m) => lookupModelWarning(m.path),
    pillFn: (m) => {
      const fam = m.display_name || m.target_lora_key || m.family_key || "";
      return fam ? { text: fam, cls: "cc-tree-badge-fam" } : null;
    },
    subFn: (m, warn) => (warn?.reason ? `⚠ ${warn.reason}` : ""),
    badgeFn: (m, warn) => (warn?.badge ? { text: `⚠ ${warn.badge}`, cls: "is-warn" } : null),
    searchFn: (m) => `${m.path} ${m.display_name || ""} ${m.target_lora_key || ""}`,
    emptyText: "No compatible image models installed.",
    onChange: () => {
      pruneLorasForModelSelection({ notify: true });
      renderSetupSummaries();
    },
  });
}

function openLoraTreeModal() {
  if (!CATALOG) return;
  const { compatibleChars, incompatibleOrNonChars, activeFamilies } = partitionLorasByActiveModels();
  const archTag = activeFamilies.size > 0
    ? Array.from(activeFamilies).sort().slice(0, 3).map((s) => s.toUpperCase()).join("/")
    : "CHARACTERS";

  openMultiSelectTreeModal({
    title: "Character LoRA Pool",
    tagLabel: archTag,
    entries: compatibleChars,
    selectedSet: STATE.selectedLoras,
    keyFn: (l) => l.path,
    pathFn: (l) => l.path,
    labelFn: (l) => l.stem || l.path.split("/").pop(),
    subFn: (l) => (l.primary_anchor ? `Trigger: ${l.primary_anchor}` : ""),
    badgeFn: (l) => (l.family ? { text: String(l.family).toUpperCase(), cls: "cc-tree-badge-fam" } : null),
    searchFn: (l) => `${l.path} ${l.primary_anchor || ""} ${l.family || ""} ${(l.triggers || []).join(" ")}`,
    emptyText: "No Character LoRAs match the active Model Pool architectures.",
    drawerTitle: "Incompatible / Non-Character",
    drawerEntries: incompatibleOrNonChars,
    drawerSubFn: (l) => (l.primary_anchor ? `${l._drawerReason} · ${l.primary_anchor}` : l._drawerReason),
    drawerBadgeFn: (l) => ({ text: l._drawerReason || "Filtered", cls: "is-warn" }),
    onChange: () => renderSetupSummaries(),
  });
}

function openThemeTreeModal() {
  if (!CATALOG) return;
  const visibleThemes = getVisibleThemes();
  const tagLabel = STATE.contentRating === "NSFW"
    ? "NSFW ONLY"
    : (STATE.contentRating === "Both" ? "SFW + NSFW" : "SFW ONLY");
  openMultiSelectTreeModal({
    title: "Theme Selection",
    tagLabel,
    entries: visibleThemes,
    selectedSet: STATE.selectedThemes,
    keyFn: (t) => t.theme_id,
    pathFn: buildThemeTreePath,
    labelFn: (t) => t.label || t.theme_id,
    subFn: () => "",
    badgeFn: (t) => (t.is_nsfw ? { text: "NSFW", cls: "cc-tree-badge-nsfw" } : null),
    searchFn: (t) => `${normalizeThemeParentCategory(t.category)} ${t.label || ""} ${t.theme_id || ""}`,
    emptyText: "No themes available for this rating.",
    expandTopLevel: false,
    onChange: () => {
      syncSequentialWalkBatch({ notify: true });
      renderSetupSummaries();
    },
  });
}

function setProgress(visible, label = "", pct = 0) {
  const wrap = document.getElementById("ccProgressWrap");
  if (!wrap) return;
  wrap.hidden = !visible;
  if (visible) {
    document.getElementById("ccProgressLabel").textContent = label;
    const c = Math.max(0, Math.min(100, Math.round(pct)));
    document.getElementById("ccProgressPct").textContent = `${c}%`;
    document.getElementById("ccProgressFill").style.width = `${c}%`;
  }
}

function syncLaunchVisuals(remainingCount = ACTIVE_PROMPTS.size) {
  const btn = document.getElementById("ccLaunchBtn");
  if (!btn) return;
  const running = remainingCount > 0;
  btn.classList.toggle("is-running", running);
  btn.textContent = running
    ? (remainingCount > 1 ? `CASTING… (${remainingCount})` : "CASTING…")
    : "ROLL CASTING";
}

function buildQueuePayload(sessionSubpath) {
  const castArr = Array.from(STATE.selectedCasts).sort((a, b) => a - b);
  return {
    models: Array.from(STATE.selectedModels),
    loras: Array.from(STATE.selectedLoras),
    base_mediums: Array.from(STATE.selectedMediums),
    cast_counts: (castArr.length > 0 && castArr.length < 4) ? castArr : [],
    themes: Array.from(STATE.selectedThemes),
    content_rating: STATE.contentRating,
    cast_pairing: STATE.castPairing,
    session_subpath: sessionSubpath,
    batch_count: BATCH_COUNT,
    client_id: CLIENT_ID,
  };
}

async function launchCastingBatch() {
  if (!CATALOG) {
    showToast("Catalog still loading…", true);
    return;
  }
  const lockCheck = await checkCcVramLock(true);
  if (lockCheck?.locked) {
    showToast(`ComfyUI locked while Overseer holds ${lockCheck.model || "LLM"} in VRAM.`, true);
    return;
  }
  const btn = document.getElementById("ccLaunchBtn");
  if (btn) btn.disabled = true;
  try {
    const sessionSubpath = await ensureCastingSession();
    const payload = buildQueuePayload(sessionSubpath);
    const res = await fetch("/ssg/casting_couch/queue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (res.status === 423 || data?.overseer_vram_lock?.locked) {
      if (data?.overseer_vram_lock) applyCcVramLock(data.overseer_vram_lock);
      else await checkCcVramLock(true);
      throw new Error(data?.error?.message || data?.error || "ComfyUI locked by SSG Overseer VRAM.");
    }
    if (!res.ok || data?.status === "error") {
      throw new Error(data?.error?.message || data?.error || `HTTP ${res.status}`);
    }
    const ids = Array.isArray(data?.prompt_ids) ? data.prompt_ids : [];
    for (const pid of ids) ACTIVE_PROMPTS.add(String(pid));
    if (data?.session_subpath) {
      ACTIVE_SESSION = String(data.session_subpath).trim();
      writeCachedSession(ACTIVE_SESSION);
      updateHeaderSubtitle();
    }
    const total = ACTIVE_PROMPTS.size || ids.length || BATCH_COUNT;
    syncLaunchVisuals(total);
    setProgress(true, `Queued ${total} Casting Couch run${total > 1 ? "s" : ""}…`, 5);
    showToast(`Queued ${ids.length || BATCH_COUNT} Casting Couch run${(ids.length || BATCH_COUNT) > 1 ? "s" : ""}!`);
    if (!CC_WS || CC_WS.readyState !== WebSocket.OPEN) startQueuePoll();
  } catch (err) {
    if (ACTIVE_PROMPTS.size === 0) {
      syncLaunchVisuals(0);
      setProgress(false);
    }
    showToast(`Queue failed: ${err.message}`, true);
  } finally {
    if (btn) btn.disabled = Boolean(OVERSEER_VRAM_LOCK.locked);
  }
}

async function cancelCastingQueue() {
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
    stopQueuePoll();
    syncLaunchVisuals(0);
    setProgress(false);
    showToast("Interrupt sent to ComfyUI");
  } catch (err) {
    showToast(`Cancel error: ${err.message}`, true);
  }
}

function isCastingPromptEntry(extraData) {
  if (!extraData || typeof extraData !== "object") return false;
  const src = String(extraData.ssg_source || extraData.extra_pnginfo?.ssg_source || "").toLowerCase();
  const appTag = String(extraData.ssg_app || extraData.extra_pnginfo?.ssg_app || "").toLowerCase();
  return Boolean(
    src === "casting_couch" ||
    appTag === "casting_couch" ||
    extraData.ssg_casting_couch ||
    extraData.extra_pnginfo?.ssg_casting_couch
  );
}

async function fetchQueueSnapshot() {
  try {
    const res = await fetch("/ssg/mobile/queue_status?scope=casting_couch", { cache: "no-store" });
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
    const res = await fetch("/queue", { cache: "no-store" });
    if (!res.ok) return null;
    const q = await res.json();
    const extract = (list) => {
      const ids = [];
      for (const entry of (Array.isArray(list) ? list : [])) {
        if (!Array.isArray(entry) || entry.length < 4) continue;
        const pid = String(entry[1] || "");
        if (pid && isCastingPromptEntry(entry[3])) ids.push(pid);
      }
      return ids;
    };
    return { runningIds: extract(q?.queue_running), pendingIds: extract(q?.queue_pending) };
  } catch (_) {
    return null;
  }
}

function stopQueuePoll() {
  if (CC_QUEUE_POLL_TIMER !== null) {
    clearInterval(CC_QUEUE_POLL_TIMER);
    CC_QUEUE_POLL_TIMER = null;
  }
}

function startQueuePoll() {
  if (CC_QUEUE_POLL_TIMER !== null || CC_WS_PAUSED || document.hidden) return;
  CC_QUEUE_POLL_TIMER = setInterval(() => {
    if (document.hidden || ACTIVE_PROMPTS.size === 0) {
      stopQueuePoll();
      return;
    }
    syncQueueStatus();
  }, 3000);
}

async function syncQueueStatus() {
  if (CC_QUEUE_SYNC_INFLIGHT) return;
  CC_QUEUE_SYNC_INFLIGHT = true;
  try {
    const snap = await fetchQueueSnapshot();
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
      refreshGallery().then(() => {
        if (GALLERY_IMAGES.length > 0) flashReadyBanner();
      });
    }

    if (total > 0) {
      syncLaunchVisuals(total);
      const wrap = document.getElementById("ccProgressWrap");
      if (wrap && wrap.hidden) {
        const lbl = snap.runningIds.length > 0
          ? (total > 1 ? `Casting Couch running · ${total} left…` : "Casting Couch running…")
          : `${total} run${total > 1 ? "s" : ""} queued…`;
        setProgress(true, lbl, snap.runningIds.length > 0 ? 15 : 5);
      }
      if (!CC_WS || CC_WS.readyState !== WebSocket.OPEN) startQueuePoll();
      else stopQueuePoll();
    } else {
      stopQueuePoll();
      if (prevIds.size > 0) {
        playChime();
        syncLaunchVisuals(0);
        setProgress(false);
        showToast("Casting batch complete!");
      } else {
        syncLaunchVisuals(0);
      }
    }
  } finally {
    CC_QUEUE_SYNC_INFLIGHT = false;
  }
}

function pauseWs() {
  CC_WS_PAUSED = true;
  stopQueuePoll();
  if (CC_WS_TIMER !== null) {
    clearTimeout(CC_WS_TIMER);
    CC_WS_TIMER = null;
  }
  const ws = CC_WS;
  CC_WS = null;
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
    try { ws.close(1000, "page_hidden"); } catch (_) {}
  }
  const dot = document.getElementById("ccWsDot");
  if (dot) dot.className = "ssg-status-dot";
}

function resumeWs() {
  if (document.hidden) return;
  CC_WS_PAUSED = false;
  const wsOpen = CC_WS && (CC_WS.readyState === WebSocket.OPEN || CC_WS.readyState === WebSocket.CONNECTING);
  if (!wsOpen) connectWs();
  syncQueueStatus();
  refreshGallery();
}

function connectWs() {
  if (CC_WS_PAUSED || document.hidden) return;
  if (CC_WS_TIMER !== null) {
    clearTimeout(CC_WS_TIMER);
    CC_WS_TIMER = null;
  }
  const prev = CC_WS;
  CC_WS = null;
  if (prev && (prev.readyState === WebSocket.OPEN || prev.readyState === WebSocket.CONNECTING)) {
    try { prev.close(1000, "reconnect"); } catch (_) {}
  }
  const dot = document.getElementById("ccWsDot");
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws?clientId=${encodeURIComponent(CLIENT_ID)}`);
  CC_WS = ws;

  ws.addEventListener("open", () => {
    if (ws !== CC_WS) return;
    if (dot) dot.className = "ssg-status-dot online";
    stopQueuePoll();
    syncQueueStatus();
  });

  ws.addEventListener("close", () => {
    if (ws !== CC_WS) return;
    CC_WS = null;
    if (dot) dot.className = "ssg-status-dot error";
    if (!CC_WS_PAUSED && !document.hidden) {
      if (ACTIVE_PROMPTS.size > 0) startQueuePoll();
      CC_WS_TIMER = setTimeout(connectWs, 3000);
    }
  });

  ws.addEventListener("message", (evt) => {
    if (ws !== CC_WS || typeof evt.data !== "string") return;
    let msg;
    try { msg = JSON.parse(evt.data); } catch (_) { return; }
    const { type, data } = msg || {};
    const pid = data?.prompt_id;

    if (type === "status") {
      if (ACTIVE_PROMPTS.size > 0) syncQueueStatus();
      return;
    }

    if (type === "executed") {
      if (pid && !ACTIVE_PROMPTS.has(pid)) return;
      refreshGallery().then(() => {
        if (GALLERY_IMAGES.length > 0) flashReadyBanner();
      });
    } else if (type === "executing") {
      if (pid && !ACTIVE_PROMPTS.has(pid)) return;
      if (data.node === null) {
        if (pid) ACTIVE_PROMPTS.delete(pid);
        refreshGallery().then(() => {
          if (GALLERY_IMAGES.length > 0) flashReadyBanner();
        });
        if (ACTIVE_PROMPTS.size === 0) {
          stopQueuePoll();
          playChime();
          syncLaunchVisuals(0);
          setProgress(false);
          showToast("Casting batch complete!");
        } else {
          syncLaunchVisuals(ACTIVE_PROMPTS.size);
          setProgress(true, `${ACTIVE_PROMPTS.size} remaining in batch…`, 8);
        }
      } else {
        syncLaunchVisuals(ACTIVE_PROMPTS.size);
        const remTxt = ACTIVE_PROMPTS.size > 1 ? ` (${ACTIVE_PROMPTS.size} left)` : "";
        setProgress(true, `Running Casting Couch${remTxt}…`, 15);
      }
    } else if (type === "progress") {
      if (pid && ACTIVE_PROMPTS.size > 0 && !ACTIVE_PROMPTS.has(pid)) return;
      const val = Number(data?.value || 0);
      const max = Math.max(1, Number(data?.max || 1));
      const remTxt = ACTIVE_PROMPTS.size > 1 ? ` · ${ACTIVE_PROMPTS.size} left` : "";
      setProgress(true, `Sampling · Step ${val}/${max}${remTxt}`, (val / max) * 100);
    } else if (type === "execution_error") {
      if (pid) ACTIVE_PROMPTS.delete(pid);
      if (ACTIVE_PROMPTS.size === 0) {
        stopQueuePoll();
        syncLaunchVisuals(0);
        setProgress(false);
      } else {
        syncLaunchVisuals(ACTIVE_PROMPTS.size);
      }
      showToast(`Error: ${data?.exception_message || "Check ComfyUI console"}`, true);
    } else if (type === "execution_interrupted") {
      ACTIVE_PROMPTS.clear();
      stopQueuePoll();
      syncLaunchVisuals(0);
      setProgress(false);
      showToast("Cancelled");
    }
  });
}

function updateLatestPreview() {
  const card = document.getElementById("ccLatestCard");
  const img = document.getElementById("ccLatestImg");
  if (!card || !img) return;
  if (GALLERY_IMAGES.length > 0) {
    const latest = GALLERY_IMAGES[0];
    card.hidden = false;
    if (img.getAttribute("src") !== latest.image_url) {
      img.src = latest.image_url;
    }
    img.alt = latest.filename || "Latest Casting Couch render";
  } else {
    card.hidden = true;
  }
}

function hideReadyBanner() {
  const banner = document.getElementById("ccReadyBanner");
  if (!banner) return;
  if (READY_BANNER_ON_END) {
    banner.removeEventListener("animationend", READY_BANNER_ON_END);
    READY_BANNER_ON_END = null;
  }
  banner.classList.remove("is-flashing");
  banner.hidden = true;
}

function flashReadyBanner() {
  const banner = document.getElementById("ccReadyBanner");
  const panel = document.getElementById("ccPanelSetup");
  if (!banner || (panel && panel.hidden)) return;
  hideReadyBanner();
  banner.hidden = false;
  void banner.offsetWidth;
  READY_BANNER_ON_END = () => hideReadyBanner();
  banner.addEventListener("animationend", READY_BANNER_ON_END);
  banner.classList.add("is-flashing");
}

async function refreshGallery() {
  try {
    let session = ACTIVE_SESSION;
    if (!session) session = await ensureCastingSession();
    const params = new URLSearchParams({ scope: "casting_couch", subfolder: session });
    const res = await fetch(`/ssg/mobile/gallery?${params.toString()}`, { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    GALLERY_IMAGES = Array.isArray(data?.images) ? data.images : [];
    updateLatestPreview();
    renderGallery();
  } catch (_) {}
}

function renderGallery() {
  const el = document.getElementById("ccPanelGallery");
  if (!el) return;
  const folderDisplay = ACTIVE_SESSION
    ? `output/mobile_apps/Casting_Couch/${ACTIVE_SESSION}`
    : "output/mobile_apps/Casting_Couch";
  el.innerHTML = `
    <div class="ssg-gallery-bar">
      <span class="ssg-pill ssg-pill-cyan">${esc(folderDisplay)} (${GALLERY_IMAGES.length})</span>
      <button type="button" class="ssg-folder-chip" id="ccGalRefresh">↻ Refresh</button>
    </div>
    ${GALLERY_IMAGES.length ? `
      <div class="ssg-gallery-grid">
        ${GALLERY_IMAGES.map((img, idx) => `
          <div class="ssg-thumb-card" data-cc-lb="${idx}">
            <img loading="lazy" src="${esc(img.image_url)}" alt="${esc(img.filename)}">
          </div>
        `).join("")}
      </div>
    ` : `<div class="ssg-empty">No renders in this session yet. Tap ROLL CASTING!</div>`}
  `;
  el.querySelector("#ccGalRefresh")?.addEventListener("click", refreshGallery);
  el.querySelectorAll("[data-cc-lb]").forEach((card) => {
    card.addEventListener("click", () => openLightbox(Number(card.dataset.ccLb)));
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

function initHistory() {
  if (CC_HISTORY_READY || !window.history?.replaceState) return;
  CC_HISTORY_READY = true;
  try {
    history.replaceState({ ssgView: "base" }, "");
    history.pushState({ ssgView: "main" }, "");
  } catch (_) {}
  window.addEventListener("popstate", handlePopstate);
}

function pushHistoryState(view) {
  if (!window.history?.pushState) return;
  if (history.state?.ssgView === view) return;
  try { history.pushState({ ssgView: view }, ""); } catch (_) {}
}

function stepBackHistory(expectedView) {
  if (!window.history?.back) return;
  if (history.state?.ssgView === expectedView) {
    CC_POPSTATE_SKIP += 1;
    history.back();
  }
}

function handlePopstate(evt) {
  if (CC_POPSTATE_SKIP > 0) {
    CC_POPSTATE_SKIP -= 1;
    return;
  }
  const view = evt.state?.ssgView || "base";
  const reportModal = document.getElementById("ccReportModal");
  const lbModal = document.getElementById("ccLightbox");

  if (view === "lightbox") {
    if (ACTIVE_TREE_MODAL) closeTreeModal({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeReport({ fromHistory: true });
    return;
  }
  if (view === "gallery") {
    if (ACTIVE_TREE_MODAL) closeTreeModal({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
    if (ACTIVE_VIEW !== "gallery") switchView("gallery", { fromHistory: true });
    return;
  }
  if (view === "main") {
    if (ACTIVE_TREE_MODAL) closeTreeModal({ fromHistory: true });
    if (reportModal && !reportModal.hidden) closeReport({ fromHistory: true });
    if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
    if (ACTIVE_VIEW !== "setup") switchView("setup", { fromHistory: true });
    return;
  }
  if (ACTIVE_TREE_MODAL) closeTreeModal({ fromHistory: true });
  if (reportModal && !reportModal.hidden) closeReport({ fromHistory: true });
  if (lbModal && !lbModal.hidden) closeLightbox({ fromHistory: true });
  if (ACTIVE_VIEW !== "setup") switchView("setup", { fromHistory: true });
  try { history.pushState({ ssgView: "main" }, ""); } catch (_) {}
}

function openLightbox(idx) {
  if (!GALLERY_IMAGES.length) return;
  LB_IDX = ((idx % GALLERY_IMAGES.length) + GALLERY_IMAGES.length) % GALLERY_IMAGES.length;
  const item = GALLERY_IMAGES[LB_IDX];
  const lbEl = document.getElementById("ccLightbox");
  const wasHidden = lbEl.hidden;
  CC_LB_ZOOM?.reset(false);
  document.getElementById("ccLbName").textContent = item.filename;
  const subEl = document.getElementById("ccLbSub");
  if (subEl) {
    subEl.textContent = ACTIVE_SESSION
      ? `output/mobile_apps/Casting_Couch/${ACTIVE_SESSION}`
      : "output/mobile_apps/Casting_Couch";
  }
  document.getElementById("ccLbImg").src = item.image_url;
  document.getElementById("ccLbReportBtn").hidden = !item.has_report;
  lbEl.hidden = false;
  if (wasHidden) pushHistoryState("lightbox");
}

function closeLightbox({ fromHistory = false } = {}) {
  const lbEl = document.getElementById("ccLightbox");
  const repEl = document.getElementById("ccReportModal");
  if (repEl && !repEl.hidden) repEl.hidden = true;
  CC_LB_ZOOM?.reset(false);
  if (lbEl) lbEl.hidden = true;
  if (!fromHistory) stepBackHistory("lightbox");
}

async function openReport() {
  const item = GALLERY_IMAGES[LB_IDX];
  if (!item || !item.has_report) return;
  try {
    const res = await fetch(item.report_url, { cache: "no-store" });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
    const repEl = document.getElementById("ccReportModal");
    const wasHidden = repEl.hidden;
    document.getElementById("ccReportTitle").textContent = json.filename || "Executive Report";
    document.getElementById("ccReportBody").textContent = json.report || "";
    repEl.hidden = false;
    if (wasHidden) pushHistoryState("report");
  } catch (err) {
    showToast(`Report error: ${err.message}`, true);
  }
}

function closeReport({ fromHistory = false } = {}) {
  const repEl = document.getElementById("ccReportModal");
  if (repEl) repEl.hidden = true;
  if (!fromHistory) stepBackHistory("report");
}

function switchView(view, { fromHistory = false } = {}) {
  const prevView = ACTIVE_VIEW;
  ACTIVE_VIEW = view === "gallery" ? "gallery" : "setup";
  const inGallery = ACTIVE_VIEW === "gallery";
  const toggleBtn = document.getElementById("ccGalleryToggleBtn");
  if (toggleBtn) {
    toggleBtn.classList.toggle("active", inGallery);
    toggleBtn.setAttribute("aria-pressed", inGallery ? "true" : "false");
  }
  document.getElementById("ccPanelSetup").hidden = inGallery || !CATALOG;
  document.getElementById("ccPanelGallery").hidden = !inGallery;
  if (!fromHistory) {
    if (inGallery && prevView !== "gallery") pushHistoryState("gallery");
    else if (!inGallery && prevView === "gallery") stepBackHistory("gallery");
  }
  if (inGallery) {
    hideReadyBanner();
    refreshGallery();
  }
}

async function loadCatalog() {
  const loader = document.getElementById("ccLoading");
  try {
    const res = await fetch("/ssg/casting_couch/catalog", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (data?.status !== "success") throw new Error(data?.error || "Catalog error");
    CATALOG = data;
    if (data?.overseer_vram_lock) applyCcVramLock(data.overseer_vram_lock);
    if (loader) loader.hidden = true;
    document.getElementById("ccPanelSetup").hidden = ACTIVE_VIEW === "gallery";
    renderSetupSummaries();
  } catch (err) {
    if (loader) {
      loader.innerHTML = `
        <div>Failed to load Casting Couch catalog: ${esc(err.message)}</div>
        <button type="button" class="ssg-btn-cyan" id="ccRetryCatalogBtn" style="margin-top:12px;">Retry</button>
      `;
      loader.querySelector("#ccRetryCatalogBtn")?.addEventListener("click", () => {
        loader.textContent = "Loading Casting Couch catalog…";
        loadCatalog();
      });
    }
    showToast(`Catalog error: ${err.message}`, true);
  }
}

function initCastingCouchApp() {
  initHistory();

  document.getElementById("ccNewSessionBtn")?.addEventListener("click", startNewSession);
  document.getElementById("ccGalleryToggleBtn")?.addEventListener("click", () => {
    switchView(ACTIVE_VIEW === "gallery" ? "setup" : "gallery");
  });

  document.getElementById("ccLatestCard")?.addEventListener("click", () => {
    if (GALLERY_IMAGES.length > 0) openLightbox(0);
  });

  document.getElementById("ccModelTreeBtn")?.addEventListener("click", openModelTreeModal);
  document.getElementById("ccModelClearBtn")?.addEventListener("click", () => {
    STATE.selectedModels.clear();
    pruneLorasForModelSelection({ notify: false });
    renderSetupSummaries();
  });

  document.getElementById("ccLoraTreeBtn")?.addEventListener("click", openLoraTreeModal);
  document.getElementById("ccLoraClearBtn")?.addEventListener("click", () => {
    STATE.selectedLoras.clear();
    renderSetupSummaries();
  });

  document.getElementById("ccRatingCycleBtn")?.addEventListener("click", () => {
    const idx = CONTENT_RATING_CYCLE.indexOf(STATE.contentRating);
    const next = CONTENT_RATING_CYCLE[(idx + 1) % CONTENT_RATING_CYCLE.length];
    STATE.contentRating = next;
    pruneThemesForContentRating({ notify: true });
    syncSequentialWalkBatch({ notify: false });
    renderSetupSummaries();
  });

  document.getElementById("ccPairingCycleBtn")?.addEventListener("click", () => {
    const idx = CAST_PAIRING_CYCLE.indexOf(STATE.castPairing);
    STATE.castPairing = CAST_PAIRING_CYCLE[(idx + 1) % CAST_PAIRING_CYCLE.length];
    renderSetupSummaries();
  });

  document.querySelectorAll("[data-cc-cast]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const n = Number(btn.dataset.ccCast);
      if (STATE.selectedCasts.has(n)) STATE.selectedCasts.delete(n);
      else STATE.selectedCasts.add(n);
      renderSetupSummaries();
    });
  });

  document.getElementById("ccMediumClearBtn")?.addEventListener("click", () => {
    STATE.selectedMediums.clear();
    renderSetupSummaries();
  });

  document.getElementById("ccThemeTreeBtn")?.addEventListener("click", openThemeTreeModal);
  document.getElementById("ccThemeClearBtn")?.addEventListener("click", () => {
    STATE.selectedThemes.clear();
    syncSequentialWalkBatch({ notify: false });
    renderSetupSummaries();
  });

  document.getElementById("ccBatchDec")?.addEventListener("click", () => {
    BATCH_COUNT = Math.max(1, BATCH_COUNT - 1);
    document.getElementById("ccBatchCount").textContent = String(BATCH_COUNT);
  });
  document.getElementById("ccBatchInc")?.addEventListener("click", () => {
    BATCH_COUNT = Math.min(MAX_BATCH_COUNT, BATCH_COUNT + 1);
    document.getElementById("ccBatchCount").textContent = String(BATCH_COUNT);
  });

  document.getElementById("ccLaunchBtn")?.addEventListener("click", launchCastingBatch);
  document.getElementById("ccCancelBtn")?.addEventListener("click", cancelCastingQueue);

  const chimeEl = document.getElementById("ccChimeToggle");
  if (chimeEl) {
    chimeEl.checked = CHIME_ENABLED;
    chimeEl.addEventListener("change", () => {
      CHIME_ENABLED = chimeEl.checked;
      localStorage.setItem(CHIME_KEY, CHIME_ENABLED ? "1" : "0");
      if (CHIME_ENABLED) playChime();
    });
  }

  document.getElementById("ccLbCloseBtn")?.addEventListener("click", () => closeLightbox());
  document.getElementById("ccLbPrev")?.addEventListener("click", () => openLightbox(LB_IDX - 1));
  document.getElementById("ccLbNext")?.addEventListener("click", () => openLightbox(LB_IDX + 1));
  document.getElementById("ccLbReportBtn")?.addEventListener("click", openReport);
  CC_LB_ZOOM = attachLightboxZoomPan(
    document.querySelector("#ccLightbox .ssg-lightbox-stage"),
    document.getElementById("ccLbImg")
  );
  document.getElementById("ccReportClose")?.addEventListener("click", () => closeReport());
  document.getElementById("ccReportModal")?.addEventListener("click", (e) => {
    if (e.target.id === "ccReportModal") closeReport();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseWs();
    else { resumeWs(); checkCcVramLock(true); }
  });
  window.addEventListener("focus", () => {
    if (!document.hidden) checkCcVramLock(true);
  });
  window.addEventListener("pagehide", pauseWs);
  window.addEventListener("pageshow", () => {
    if (!document.hidden) { resumeWs(); checkCcVramLock(true); }
  });

  syncQueueStatus();
  checkCcVramLock();
  if (!document.hidden) connectWs();
  else pauseWs();

  ensureCastingSession()
    .then(() => refreshGallery())
    .catch(() => refreshGallery());

  loadCatalog();
}

initCastingCouchApp();













