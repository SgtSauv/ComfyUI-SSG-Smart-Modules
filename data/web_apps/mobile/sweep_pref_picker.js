// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/sweep_pref_picker.js
// Status: Mobile Matrix Sweep Character Preference Filtered Directory Explorer & Preview Pane Checkmark Controller
// ==========================================================================

let ACTIVE_MODAL = null;
const META_CACHE = new Map();

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function normPath(p) {
  return String(p || "").replace(/\\/g, "/").trim();
}

function buildTree(items) {
  const root = { name: "", path: "", folders: new Map(), items: [] };
  for (const item of items) {
    const rel = normPath(item.tree_path || item.path).replace(/^\/+|\/+$/g, "");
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
    node.items.push(item);
  }
  return root;
}

function countTree(node, prefSet) {
  let total = node.items.length;
  let pref = 0;
  for (const it of node.items) {
    if (prefSet.has(normPath(it.path).toLowerCase())) pref += 1;
  }
  for (const ch of node.folders.values()) {
    const sub = countTree(ch, prefSet);
    total += sub.total;
    pref += sub.pref;
  }
  return { total, pref };
}

async function fetchLoraMeta(actualPath, fileName) {
  const clean = normPath(actualPath);
  if (!clean) return null;
  if (META_CACHE.has(clean)) return META_CACHE.get(clean);
  try {
    const res = await fetch(`/ssg/lora/metadata?name=${encodeURIComponent(clean)}`);
    if (!res.ok) return null;
    const raw = await res.json();
    if (!raw || raw.error) return null;
    const norm = {
      display_name: raw.model_name || raw.display_name || (fileName || clean).replace(/\.[^/.]+$/, ""),
      hero_preview_url: raw.hero_preview_url || raw.carousel_previews?.[0]?.url || null,
      base_model: raw.base_model || raw.arch_label || "",
      recommended_strength: typeof raw.recommended_strength === "number" ? raw.recommended_strength : null,
      file_size_bytes: Number(raw.file_size_bytes || 0),
      triggers: Array.isArray(raw.structured_triggers) && raw.structured_triggers.length
        ? raw.structured_triggers
        : (Array.isArray(raw.triggers) ? raw.triggers : []),
    };
    META_CACHE.set(clean, norm);
    return norm;
  } catch (_) {
    return null;
  }
}

export function isMobileSweepPrefExplorerOpen() {
  return Boolean(ACTIVE_MODAL && ACTIVE_MODAL.el?.isConnected);
}

export function closeMobileSweepPrefExplorer({ fromHistory = false } = {}) {
  if (!ACTIVE_MODAL) return;
  const cur = ACTIVE_MODAL;
  ACTIVE_MODAL = null;
  if (cur.onKeydown) window.removeEventListener("keydown", cur.onKeydown);
  if (cur.el?.parentNode) cur.el.parentNode.removeChild(cur.el);
  if (typeof cur.onClose === "function") cur.onClose({ fromHistory });
}

function getFamilyKey(fam) {
  const f = String(fam || "").trim().toLowerCase();
  return f || "unknown";
}

function getFamilyCount(preferred, fam) {
  const target = getFamilyKey(fam);
  let n = 0;
  for (const p of (Array.isArray(preferred) ? preferred : [])) {
    if (getFamilyKey(p?.family) === target) n += 1;
  }
  return n;
}

function renderPreviewPane(pane, item, meta, state, onToggle) {
  pane.innerHTML = "";
  if (!item) {
    const hint = document.createElement("div");
    hint.className = "ssg-empty";
    hint.style.cssText = "margin:auto 0;padding:12px 6px;font-size:12px;line-height:1.45;";
    hint.textContent = `Tap any Character LoRA on the left to inspect its preview and toggle Preferred for Matrix Sweep (up to ${state.maxItems} per model family).`;
    pane.appendChild(hint);
    return;
  }

  const hero = document.createElement("div");
  hero.className = "ssg-tree-preview-hero";
  const heroUrl = meta?.hero_preview_url || null;
  if (heroUrl) {
    let low = String(heroUrl).toLowerCase();
    try { low = decodeURIComponent(low).toLowerCase(); } catch (_) {}
    if (low.includes(".mp4") || low.includes(".webm")) {
      const v = document.createElement("video");
      v.src = heroUrl; v.autoplay = true; v.loop = true; v.muted = true; v.playsInline = true;
      hero.appendChild(v);
    } else {
      const img = document.createElement("img");
      img.src = heroUrl; img.alt = item.stem || item.path;
      img.onerror = () => { hero.textContent = "No preview media on disk"; };
      hero.appendChild(img);
    }
  } else {
    hero.textContent = meta === undefined ? "Loading preview…" : "No preview media on disk";
  }
  pane.appendChild(hero);

  const isPref = state.prefSet.has(normPath(item.path).toLowerCase());
  const famLabel = item.family_label || item.family || "Unknown";
  const count = getFamilyCount(state.preferred, item.family);
  const isAtCap = !isPref && count >= state.maxItems;
  const card = document.createElement("div");
  card.className = `ssg-tree-pref-card${isPref ? " is-preferred" : ""}${state.feedback ? " is-limit" : ""}`;

  const row = document.createElement("label");
  row.className = "ssg-tree-pref-toggle";
  const left = document.createElement("span");
  left.className = "ssg-tree-pref-toggle-left";
  const cb = document.createElement("input");
  cb.type = "checkbox";
  cb.checked = isPref;
  cb.disabled = Boolean(state.busy);
  const lbl = document.createElement("span");
  lbl.className = "ssg-tree-pref-toggle-lbl";
  lbl.textContent = "Preferred for Matrix Sweep";
  left.append(cb, lbl);

  const pill = document.createElement("span");
  pill.className = "ssg-pill ssg-pill-cyan";
  pill.textContent = `${count}/${state.maxItems}`;
  pill.title = `${count} of ${state.maxItems} preferred for ${famLabel}`;
  row.append(left, pill);
  cb.addEventListener("change", (e) => { e.stopPropagation(); onToggle(item); });
  card.appendChild(row);

  const fbMsg = state.feedback || (isAtCap ? `Max ${state.maxItems} preferred Character LoRAs reached for ${famLabel}.` : "");
  if (fbMsg) {
    const fb = document.createElement("div");
    fb.className = "ssg-tree-pref-fb";
    fb.textContent = fbMsg;
    card.appendChild(fb);
  }
  pane.appendChild(card);

  const titleEl = document.createElement("div");
  titleEl.className = "ssg-tree-preview-title";
  titleEl.textContent = meta?.display_name || item.stem || item.path;
  pane.appendChild(titleEl);

  const pathEl = document.createElement("div");
  pathEl.className = "ssg-tree-preview-path";
  pathEl.textContent = item.path;
  pane.appendChild(pathEl);

  const kv = document.createElement("div");
  kv.className = "ssg-tree-preview-kv";
  const addKv = (k, v) => {
    if (!v) return;
    const ke = document.createElement("span"); ke.style.color = "#64748B"; ke.textContent = k;
    const ve = document.createElement("span"); ve.style.color = "#E2E8F0"; ve.textContent = String(v);
    kv.append(ke, ve);
  };
  addKv("Family:", item.family_label || item.family || "");
  addKv("Base:", meta?.base_model || item.base_model || "");
  if (meta?.file_size_bytes > 0) {
    const gb = meta.file_size_bytes / (1024 ** 3);
    addKv("Size:", gb >= 1 ? `${gb.toFixed(2)} GB` : `${(meta.file_size_bytes / (1024 ** 2)).toFixed(1)} MB`);
  }
  if (typeof meta?.recommended_strength === "number") addKv("Weight:", String(meta.recommended_strength));
  if (kv.childNodes.length > 0) pane.appendChild(kv);

  const triggers = Array.isArray(meta?.triggers) ? meta.triggers : [];
  if (triggers.length > 0) {
    const tWrap = document.createElement("div");
    tWrap.className = "ssg-tree-preview-tags";
    triggers.slice(0, 8).forEach((t) => {
      const txt = typeof t === "string" ? t : (t?.tag || "");
      if (!txt) return;
      const chip = document.createElement("span");
      chip.className = "ssg-tree-preview-tag";
      chip.textContent = txt;
      tWrap.appendChild(chip);
    });
    if (tWrap.childNodes.length > 0) pane.appendChild(tWrap);
  }
}

function renderPicksBar(picksBar, clearFootBtn, state, hooks) {
  picksBar.innerHTML = "";
  if (clearFootBtn) clearFootBtn.hidden = state.preferred.length === 0;
  if (state.preferred.length === 0) {
    const hint = document.createElement("span");
    hint.className = "ssg-tree-scope-lbl";
    hint.style.cssText = "font-size:11px;color:#94A3B8;text-transform:none;";
    hint.textContent = `Preferred: 0 total (up to ${state.maxItems} per model family; popularity fallback when empty)`;
    picksBar.appendChild(hint);
    return;
  }
  for (const p of state.preferred) {
    const chip = document.createElement("span");
    chip.className = "ssg-tree-pick-chip";
    const nm = document.createElement("span");
    nm.className = "ssg-tree-pick-chip-name";
    nm.textContent = `✓ ${p.stem || p.path.split("/").pop()}`;
    const rm = document.createElement("button");
    rm.type = "button";
    rm.className = "ssg-tree-pick-chip-rm";
    rm.textContent = "×";
    rm.addEventListener("click", (e) => { e.stopPropagation(); hooks.onRemove(p.path, p.family || ""); });
    chip.addEventListener("click", () => hooks.onJump(p.path));
    chip.append(nm, rm);
    picksBar.appendChild(chip);
  }
}

function renderMobileTreeBranch(container, node, ctx) {
  let hasVis = false;
  const fNames = Array.from(node.folders.keys()).sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: "base" })
  );
  for (const fname of fNames) {
    const ch = node.folders.get(fname);
    const stats = countTree(ch, ctx.state.prefSet);
    if (stats.total === 0) continue;
    const isOpen = ctx.isFiltering || ctx.openFolders.has(ch.path);
    const wrap = document.createElement("div");
    const row = document.createElement("div");
    row.className = "ssg-tree-folder";
    row.innerHTML = `
      <div class="ssg-tree-folder-left">
        <span class="ssg-tree-caret">${isOpen ? "▼" : "▶"}</span>
        <span>📁</span>
        <span class="ssg-tree-folder-name">${esc(ch.name)}</span>
      </div>
      <span class="ssg-pill${stats.pref > 0 ? " ssg-pill-cyan" : ""}">${stats.pref > 0 ? `★ ${stats.pref}/${stats.total}` : stats.total}</span>
    `;
    const kids = document.createElement("div");
    kids.className = `ssg-tree-children${isOpen ? " open" : ""}`;
    row.addEventListener("click", () => {
      const next = !kids.classList.contains("open");
      if (next) ctx.openFolders.add(ch.path); else ctx.openFolders.delete(ch.path);
      kids.classList.toggle("open", next);
      const cEl = row.querySelector(".ssg-tree-caret");
      if (cEl) cEl.textContent = next ? "▼" : "▶";
    });
    wrap.append(row, kids);
    if (renderMobileTreeBranch(kids, ch, ctx) || !ctx.isFiltering) {
      container.appendChild(wrap);
      hasVis = true;
    }
  }
  const itemsSorted = [...node.items].sort((a, b) =>
    (a.stem || a.path).localeCompare(b.stem || b.path, undefined, { sensitivity: "base" })
  );
  for (const it of itemsSorted) {
    const blob = `${it.tree_path || ""} ${it.path || ""} ${it.family_label || ""}`.toLowerCase();
    if (ctx.isFiltering && !blob.includes(ctx.lowerFilter)) continue;
    hasVis = true;
    const isPref = ctx.state.prefSet.has(normPath(it.path).toLowerCase());
    const isActive = Boolean(ctx.state.selectedItem && normPath(ctx.state.selectedItem.path) === normPath(it.path));
    const row = document.createElement("div");
    row.className = `ssg-tree-file${isActive ? " is-selected" : ""}${isPref ? " is-match" : ""}`;
    row.innerHTML = `
      <div class="ssg-tree-file-left">
        <span class="ssg-tree-file-icon">${isPref ? "★" : "📄"}</span>
        <div class="ssg-tree-file-info"><span class="ssg-tree-file-name">${esc(it.stem || it.path)}</span></div>
      </div>
      ${isPref ? `<span class="ssg-tree-check-pill">✓</span>` : ""}
    `;
    row.addEventListener("click", () => ctx.onSelect(it));
    container.appendChild(row);
  }
  return hasVis;
}

async function postSweepPref(payload) {
  const postRes = await fetch("/api/ssg/brb/matrix_sweep_preferences", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await postRes.json().catch(() => null);
  return { ok: postRes.ok && body?.status === "success", body };
}

function buildExplorerModalEl(maxItems) {
  const modal = document.createElement("div");
  modal.className = "ssg-tree-modal";
  modal.dataset.mode = "matrix_sweep_preference";
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  modal.innerHTML = `
    <div class="ssg-tree-head">
      <div class="ssg-tree-title-wrap">
        <span class="ssg-tree-title">Character Preference</span>
        <span class="ssg-pill ssg-pill-cyan">MAX ${Number(maxItems)}/FAMILY</span>
      </div>
      <button type="button" class="ssg-tree-close" aria-label="Close">✕</button>
    </div>
    <div class="ssg-tree-controls">
      <div class="ssg-tree-picks-bar" id="brbPrefPicksBar"></div>
      <input type="text" class="ssg-tree-search" placeholder="Optional filter by family or character…" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
    </div>
    <div class="ssg-tree-split">
      <div class="ssg-tree-body"></div>
      <div class="ssg-tree-preview"></div>
    </div>
    <div class="cc-tree-footer">
      <button type="button" class="ssg-btn-ghost" id="brbPrefClearFoot">Clear Picks</button>
      <button type="button" class="ssg-btn-cyan" id="brbPrefDoneBtn">Done</button>
    </div>
  `;
  return modal;
}

export async function openMobileSweepPrefExplorer({
  onPreferencesChanged = null,
  onClose = null,
  showToast = null,
} = {}) {
  if (ACTIVE_MODAL) closeMobileSweepPrefExplorer({ fromHistory: true });
  const res = await fetch("/api/ssg/brb/matrix_sweep_character_loras", { cache: "no-store" });
  if (!res.ok) throw new Error(`Failed loading Character LoRAs (HTTP ${res.status})`);
  const data = await res.json();
  const catalogItems = Array.isArray(data?.items) ? data.items : [];
  const itemByPathLow = new Map(catalogItems.map((it) => [normPath(it.path).toLowerCase(), it]));
  const treeRoot = buildTree(catalogItems);
  const openFolders = new Set();

  const state = {
    maxItems: Number(data?.max_items || 8),
    preferred: Array.isArray(data?.preferred) ? data.preferred.slice() : [],
    prefSet: new Set((data?.preferred || []).map((p) => normPath(p.path).toLowerCase())),
    selectedItem: null,
    selectedMeta: null,
    busy: false,
    feedback: "",
    reqToken: 0,
  };

  const syncPreferred = (nextItems) => {
    state.preferred = Array.isArray(nextItems) ? nextItems.slice() : [];
    state.prefSet = new Set(state.preferred.map((p) => normPath(p.path).toLowerCase()));
    if (typeof onPreferencesChanged === "function") onPreferencesChanged(state.preferred, state.maxItems);
  };

  const modal = buildExplorerModalEl(state.maxItems);
  const picksBar = modal.querySelector("#brbPrefPicksBar");
  const searchEl = modal.querySelector(".ssg-tree-search");
  const bodyEl = modal.querySelector(".ssg-tree-body");
  const previewEl = modal.querySelector(".ssg-tree-preview");
  const clearFootBtn = modal.querySelector("#brbPrefClearFoot");

  const selectForPreview = (item) => {
    state.selectedItem = item || null;
    state.feedback = "";
    const tok = ++state.reqToken;
    if (!item) {
      state.selectedMeta = null;
      renderPreviewPane(previewEl, null, null, state, handleToggle);
      return;
    }
    state.selectedMeta = undefined;
    renderTree();
    renderPreviewPane(previewEl, item, undefined, state, handleToggle);
    fetchLoraMeta(item.path, item.stem).then((meta) => {
      if (tok !== state.reqToken || !modal.isConnected) return;
      state.selectedMeta = meta || null;
      renderPreviewPane(previewEl, item, state.selectedMeta, state, handleToggle);
    });
  };

  const handleToggle = async (item) => {
    if (state.busy || !item) return;
    state.busy = true;
    state.feedback = "";
    renderPreviewPane(previewEl, state.selectedItem, state.selectedMeta, state, handleToggle);
    try {
      const { ok, body } = await postSweepPref({ action: "toggle", path: item.path, family: item.family || "" });
      if (!ok) {
        const famLabel = item.family_label || item.family || "Unknown";
        state.feedback = body?.error || `Max ${state.maxItems} preferred Character LoRAs reached for ${famLabel}.`;
        if (typeof showToast === "function") showToast(state.feedback, true);
      } else {
        syncPreferred(body.items || []);
      }
    } catch (err) {
      state.feedback = err?.message || "Could not save preference.";
    } finally {
      state.busy = false;
      redrawAll();
    }
  };

  const renderTree = () => {
    const st = bodyEl.scrollTop;
    const raw = String(searchEl.value || "").trim();
    const isFiltering = raw.length > 0;
    bodyEl.innerHTML = "";
    const anyVis = renderMobileTreeBranch(bodyEl, treeRoot, {
      state, openFolders, isFiltering, lowerFilter: raw.toLowerCase(), onSelect: selectForPreview,
    });
    if (!anyVis) {
      const emp = document.createElement("div");
      emp.className = "ssg-empty";
      emp.textContent = isFiltering ? "No matching Character LoRAs." : "No eligible Character LoRAs installed.";
      bodyEl.appendChild(emp);
    }
    bodyEl.scrollTop = st;
  };

  const redrawAll = () => {
    renderPicksBar(picksBar, clearFootBtn, state, {
      onRemove: async (path, family = "") => {
        if (state.busy) return;
        state.busy = true;
        try {
          const { ok, body } = await postSweepPref({ action: "toggle", path, family });
          if (ok) syncPreferred(body.items || []);
        } finally { state.busy = false; redrawAll(); }
      },
      onJump: (path) => {
        const hit = itemByPathLow.get(normPath(path).toLowerCase());
        if (!hit) return;
        const segs = normPath(hit.tree_path || hit.path).split("/").filter(Boolean);
        let acc = "";
        for (let i = 0; i < segs.length - 1; i++) { acc = acc ? `${acc}/${segs[i]}` : segs[i]; openFolders.add(acc); }
        selectForPreview(hit);
      },
    });
    renderTree();
    renderPreviewPane(previewEl, state.selectedItem, state.selectedMeta, state, handleToggle);
  };

  modal.querySelector(".ssg-tree-close")?.addEventListener("click", () => closeMobileSweepPrefExplorer());
  modal.querySelector("#brbPrefDoneBtn")?.addEventListener("click", () => closeMobileSweepPrefExplorer());
  clearFootBtn?.addEventListener("click", async () => {
    if (state.busy) return;
    state.busy = true; state.feedback = "";
    try {
      const { ok, body } = await postSweepPref({ action: "clear" });
      if (ok) syncPreferred(body.items || []);
    } finally { state.busy = false; redrawAll(); }
  });
  searchEl?.addEventListener("input", renderTree);
  const onKeydown = (e) => { if (e.key === "Escape") closeMobileSweepPrefExplorer(); };
  window.addEventListener("keydown", onKeydown);

  document.body.appendChild(modal);
  ACTIVE_MODAL = { el: modal, onKeydown, onClose };
  redrawAll();
}


