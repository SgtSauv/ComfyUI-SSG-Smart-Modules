// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: data/web_apps/mobile/docs_viewer.js
// Status: Mobile-Responsive SSG Document Viewer (/ssg/mobile ? Drawer & /ssg/docs)
// ==========================================================================

function escHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function unescapeAttrEntities(val) {
  return String(val ?? "")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");
}

function sanitizeHref(rawUrl) {
  const trimmed = String(rawUrl || "").trim();
  if (!trimmed) return null;
  if (trimmed.startsWith("#") || (trimmed.startsWith("/") && !trimmed.startsWith("//"))) return trimmed;
  const lower = trimmed.toLowerCase();
  if (lower.startsWith("https://") || lower.startsWith("http://") || lower.startsWith("mailto:")) {
    return trimmed;
  }
  return null;
}

function fmtOverrideVal(val) {
  if (val === null || val === undefined) return "—";
  if (typeof val === "boolean") return val ? "ON (true)" : "OFF (false)";
  if (typeof val === "object") {
    try { return JSON.stringify(val); } catch (_) { return String(val); }
  }
  return String(val);
}

function renderListsMd(listBlock) {
  const lines = listBlock.split("\n");
  const stack = [];
  let output = "";
  const openTag = (tag, top) => (!top ? `<${tag}>` : (tag === "ol" ? '<ol class="ssg-md-num-list">' : '<ul class="ssg-md-list">'));
  const pop = () => {
    const f = stack.pop();
    if (!f) return;
    if (f.openLi) { f.html += "</li>"; f.openLi = false; }
    f.html += `</${f.tag}>`;
    if (stack.length) stack[stack.length - 1].html += f.html;
    else output += f.html;
  };
  for (const line of lines) {
    const m = line.match(/^([ \t]*)([-*]|\d+\.)[ \t]+(.*)$/);
    if (!m) continue;
    const depth = Math.floor(m[1].replace(/\t/g, "  ").length / 2);
    const tag = /^\d+\.$/.test(m[2]) ? "ol" : "ul";
    while (stack.length && stack[stack.length - 1].depth > depth) pop();
    if (stack.length && stack[stack.length - 1].depth === depth && stack[stack.length - 1].tag !== tag) pop();
    if (!stack.length || stack[stack.length - 1].depth < depth) {
      stack.push({ tag, depth, html: `${openTag(tag, !stack.length)}<li>${m[3]}`, openLi: true });
    } else {
      const top = stack[stack.length - 1];
      if (top.openLi) top.html += "</li>";
      top.html += `<li>${m[3]}`;
      top.openLi = true;
    }
  }
  while (stack.length) pop();
  return output;
}

export function renderMobileMarkdown(mdText, extensionFolder = "ComfyUI-SSG-Smart-Suite") {
  if (!mdText) return "<p>No documentation found.</p>";

  let text = String(mdText).replace(/\r\n/g, "\n");
  text = escHtml(text);

  const codeBlocks = [];
  text = text.replace(/```([a-zA-Z0-9_-]*)[ \t]*\n([\s\S]*?)```/g, (_, _lang, code) => {
    const idx = codeBlocks.length;
    codeBlocks.push(`<pre class="ssg-md-pre"><code>${code}</code></pre>`);
    return `\x00CODEBLOCK_${idx}\x00`;
  });

  const inlineCodes = [];
  text = text.replace(/`([^`\n]+)`/g, (_, code) => {
    const idx = inlineCodes.length;
    inlineCodes.push(`<span class="ssg-md-code">${code}</span>`);
    return `\x00INLINECODE_${idx}\x00`;
  });

  text = text.replace(/\$\\rightarrow\$/g, "→").replace(/\\rightarrow/g, "→");
  const safeExtFolder = String(extensionFolder || "ComfyUI-SSG-Smart-Suite").replace(/[^a-zA-Z0-9._-]/g, "");
  const rewriteImgSrc = (src) => {
    let s = unescapeAttrEntities(src).trim();
    if (!s) return null;
    const lower = s.toLowerCase();
    if (lower.startsWith("https://") || lower.startsWith("http://") || /^data:image\/(?:png|jpeg|jpg|gif|webp);base64,/i.test(s)) {
      return escHtml(s);
    }
    if (/^[a-z][a-z0-9+.-]*:/i.test(s) || s.startsWith("//")) {
      return null;
    }
    s = `/extensions/${safeExtFolder}/${s.replace(/^(\.\/|\/)?(web\/)?/, "")}`;
    return escHtml(s);
  };
  const renderEscapedImg = (attrs) => {
    const srcM = attrs.match(/\bsrc=(?:&quot;(.*?)&quot;|&#39;(.*?)&#39;)/i);
    const altM = attrs.match(/\balt=(?:&quot;(.*?)&quot;|&#39;(.*?)&#39;)/i);
    const s = rewriteImgSrc(srcM ? (srcM[1] ?? srcM[2] ?? "") : "");
    if (!s) return "";
    const alt = escHtml(unescapeAttrEntities(altM ? (altM[1] ?? altM[2] ?? "") : ""));
    return `<img src="${s}" alt="${alt}" class="ssg-md-img" />`;
  };
  text = text.replace(
    /^&lt;p\s+align=(?:&quot;|&#39;)center(?:&quot;|&#39;)&gt;[ \t]*&lt;img\s+((?:(?!&gt;)[^\n])*?)\/?&gt;[ \t]*&lt;\/p&gt;[ \t]*$/gim,
    (_, attrs) => {
      const imgHtml = renderEscapedImg(attrs);
      return imgHtml ? `<p style="text-align:center;margin:8px 0 14px 0;">${imgHtml}</p>` : "";
    }
  );
  text = text.replace(/&lt;img\s+((?:(?!&gt;)[^\n])*?)\/?&gt;/gi, (_, attrs) => renderEscapedImg(attrs));
  text = text.replace(/\[!\[(.*?)\]\((.*?)\)\]\((.*?)\)/g, (_, alt, imgSrc, targetUrl) => {
    const s = rewriteImgSrc(imgSrc);
    const safeHref = sanitizeHref(unescapeAttrEntities(targetUrl));
    const imgHtml = s ? `<img src="${s}" alt="${alt}" class="ssg-md-img" />` : alt;
    if (!safeHref) return imgHtml;
    return `<a href="${escHtml(safeHref)}" target="_blank" rel="noopener noreferrer">${imgHtml}</a>`;
  });
  text = text.replace(/!\[(.*?)\]\((.*?)\)/g, (_, alt, src) => {
    const s = rewriteImgSrc(src);
    if (!s) return alt;
    return `<img src="${s}" alt="${alt}" class="ssg-md-img" />`;
  });
  text = text.replace(/\[(.*?)\]\((.*?)\)/g, (_, label, url) => {
    const safeHref = sanitizeHref(unescapeAttrEntities(url));
    if (!safeHref) return label;
    const attrs = /^https?:\/\//i.test(safeHref) ? ' target="_blank" rel="noopener noreferrer"' : "";
    return `<a href="${escHtml(safeHref)}"${attrs} class="ssg-md-link">${label}</a>`;
  });
  text = text.replace(/((?:^(?:&gt;|>)[ \t]?[^\n]*(?:\n|$))+)/gm, (bqMatch) => {
    const lines = bqMatch.trim().split("\n").map(l => l.replace(/^(?:&gt;|>)[ \t]?/, "").trim()).filter(Boolean);
    return `<blockquote class="ssg-md-quote">${lines.map(l => `<p>${l}</p>`).join("")}</blockquote>\n`;
  });
  text = text.replace(/^(?:---|\*\*\*|___)[ \t]*$/gm, '<hr class="ssg-md-hr" />');
  text = text.replace(/((?:^|\n)\|[^\n]+\|\n\|[-:| ]+\|\n(?:\|[^\n]+\|\n?)+)/g, (tableMatch) => {
    const lines = tableMatch.trim().split("\n").map(l => l.trim()).filter(Boolean);
    if (lines.length < 2) return tableMatch;
    const cells = (row) => row.replace(/^\||\|$/g, "").split("|").map(c => c.trim());
    const ths = cells(lines[0]).map(c => `<th>${c}</th>`).join("");
    let trs = "";
    for (let i = 2; i < lines.length; i++) trs += `<tr>${cells(lines[i]).map(c => `<td>${c}</td>`).join("")}</tr>`;
    return `<div class="ssg-md-table-wrap"><table class="ssg-md-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></div>`;
  });
  text = text.replace(/^#### (.*$)/gim, '<div class="ssg-md-h4">$1</div>');
  text = text.replace(/^### (.*$)/gim, '<div class="ssg-md-h3">$1</div>');
  text = text.replace(/^## (.*$)/gim, '<div class="ssg-md-h2">$1</div>');
  text = text.replace(/^# (.*$)/gim, '<div class="ssg-md-h1">$1</div>');
  text = text.replace(/\*\*\*(.*?)\*\*\*/g, "<strong><em>$1</em></strong>");
  text = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/\*(?!\s)([^*\n]+?)(?<!\s)\*/g, "<em>$1</em>");
  text = text.replace(/^[ \t]*(?:[-*]|\d+\.)[ \t]+.*(?:\n[ \t]*(?:[-*]|\d+\.)[ \t]+.*)*/gm, renderListsMd);
  text = text.replace(
    /^&lt;p align=&quot;center&quot;&gt;&lt;span style=&quot;color:#DC2626&quot;&gt;([^\n]*?)&lt;\/span&gt;&lt;\/p&gt;[ \t]*$/gm,
    '<p style="text-align:center;color:#DC2626;font-family:monospace;opacity:0.85;margin:14px 0 4px 0;">$1</p>'
  );
  text = text.split(/\n{2,}/).map(block => {
    const t = block.trim();
    if (!t) return "";
    if (/^<(?:div|blockquote|pre|ul|ol|hr|table|p\s+style="text-align:center;|img\b)/i.test(t) || t.startsWith("\x00CODEBLOCK_")) return t;
    return `<p>${t.replace(/\n/g, "<br/>")}</p>`;
  }).join("\n");
  text = text.replace(/\x00INLINECODE_(\d+)\x00/g, (_, idx) => inlineCodes[Number(idx)]);
  text = text.replace(/\x00CODEBLOCK_(\d+)\x00/g, (_, idx) => codeBlocks[Number(idx)]);
  return text;
}

function openMobileResetConfirm(onConfirm) {
  document.getElementById("ssgMobileResetConfirm")?.remove();
  const overlay = document.createElement("div");
  overlay.id = "ssgMobileResetConfirm";
  overlay.className = "ssg-mdocs-confirm-overlay";

  const card = document.createElement("div");
  card.className = "ssg-mdocs-confirm-card";
  card.innerHTML = `
    <div style="font-family:monospace;font-size:14px;font-weight:800;color:#FCA5A5;">Confirm Complete Reset</div>
    <p style="margin:0;font-size:13px;line-height:1.5;color:#E2E8F0;">Are you sure? This will wipe all saved default overrides and restore factory Matrix defaults.</p>
    <div class="ssg-mdocs-confirm-actions">
      <button type="button" class="ssg-btn-ghost" id="ssgMResetCancel">Cancel</button>
      <button type="button" class="ssg-mdocs-reset-btn" id="ssgMResetConfirm">Complete Reset</button>
    </div>
  `;
  overlay.appendChild(card);

  const cancelBtn = card.querySelector("#ssgMResetCancel");
  const confirmBtn = card.querySelector("#ssgMResetConfirm");
  cancelBtn.onclick = () => overlay.remove();
  overlay.addEventListener("click", e => { if (e.target === overlay && !confirmBtn.disabled) overlay.remove(); });
  confirmBtn.onclick = async () => {
    confirmBtn.disabled = true;
    cancelBtn.disabled = true;
    confirmBtn.textContent = "Resetting…";
    try { await onConfirm(); } finally { overlay.remove(); }
  };
  document.body.appendChild(overlay);
}

function renderMobileOverridesGroup(title, subtitle, mapObj) {
  const entries = Object.entries(mapObj || {});
  if (!entries.length) return "";
  const cards = entries.map(([subjectKey, fields]) => {
    const lines = Object.entries(fields || {})
      .map(([k, v]) => `<div class="ssg-mdocs-override-kv"><span class="ssg-md-code">${escHtml(k)}</span> = ${escHtml(fmtOverrideVal(v))}</div>`)
      .join("");
    return `<div class="ssg-mdocs-override-card"><div class="ssg-mdocs-override-key">${escHtml(subjectKey)}</div>${lines || "—"}</div>`;
  }).join("");
  return `
    <div class="ssg-md-h2">${escHtml(title)} (${entries.length})</div>
    ${subtitle ? `<p style="color:#94A3B8;font-size:12px;margin:0 0 8px;">${escHtml(subtitle)}</p>` : ""}
    ${cards}
  `;
}

function renderMobileSavedOverrides(contentEl) {
  contentEl.scrollTop = 0;
  contentEl.innerHTML = `
    <div class="ssg-mdocs-overrides-bar">
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0;">
        <span style="font-family:monospace;font-size:14px;font-weight:800;color:#fff;">Saved Overrides</span>
        <span class="ssg-pill" id="ssgMOvrCount">Loading…</span>
      </div>
      <button type="button" class="ssg-mdocs-reset-btn" id="ssgMOvrResetBtn" disabled>Complete Reset</button>
    </div>
    <div id="ssgMOvrNotice"></div>
    <p style="color:#94A3B8;font-size:12.5px;margin:0 0 10px;">
      Read-only view of your saved default overrides from <span class="ssg-md-code">ComfyUI/user/ssg_suite/</span> (CLIP/VAE pairings, per-checkpoint sampler memory, and module defaults). LoRA caches, character DNA, saved A–E banks, telemetry logs, and internal state flags are excluded and never touched by Complete Reset.
    </p>
    <div id="ssgMOvrBody"><p style="color:#94A3B8;font-family:monospace;">Fetching saved overrides…</p></div>
  `;

  const countEl = contentEl.querySelector("#ssgMOvrCount");
  const resetBtn = contentEl.querySelector("#ssgMOvrResetBtn");
  const noticeEl = contentEl.querySelector("#ssgMOvrNotice");
  const bodyEl = contentEl.querySelector("#ssgMOvrBody");

  const showNotice = (msg, isErr = false) => {
    noticeEl.innerHTML = msg ? `<div class="ssg-mdocs-notice${isErr ? " err" : ""}">${escHtml(msg)}</div>` : "";
  };

  const loadOverrides = async () => {
    bodyEl.innerHTML = `<p style="color:#94A3B8;font-family:monospace;">Loading saved overrides…</p>`;
    try {
      const resp = await fetch("/ssg/telemetry/saved_overrides", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      const total = Number(data?.total_entries || 0);
      countEl.textContent = `${total} active`;
      resetBtn.disabled = false;

      const htmlParts = [
        renderMobileOverridesGroup("Model Omnibus — CLIP / VAE Pairings", "Saved per-model CLIP, VAE, and Audio VAE overrides.", data?.model_pairings),
        renderMobileOverridesGroup("Hold My Beer — Global Sampler Memory", "Saved global/solo steps, CFG, sampler, scheduler, and guidance overrides per checkpoint.", data?.sampler_memory),
        renderMobileOverridesGroup("Hold My Beer — Regional Sampler Memory", "Saved multi-character regional steps, CFG, sampler, scheduler, denoise, and guidance overrides per checkpoint.", data?.regional_sampler_memory),
        renderMobileOverridesGroup("Catfishin' — Detailer Memory", "Saved detailer steps, CFG, denoise, sampler, and scheduler overrides per checkpoint.", data?.catfishin_memory),
        renderMobileOverridesGroup("Module-Wide Default Overrides", "Saved global & regional defaults across SSG modules.", data?.module_defaults),
      ].filter(Boolean);

      bodyEl.innerHTML = htmlParts.length
        ? htmlParts.join("")
        : `<p style="color:#64748B;font-style:italic;">No saved default overrides found — all modules are currently using factory Model &amp; NetHub Matrix defaults.</p>`;
    } catch (err) {
      countEl.textContent = "Error";
      resetBtn.disabled = false;
      bodyEl.innerHTML = `<p style="color:#FCA5A5;font-family:monospace;">Failed to load saved overrides: ${escHtml(err?.message || err)}</p>`;
    }
  };

  resetBtn.onclick = () => {
    openMobileResetConfirm(async () => {
      try {
        const resp = await fetch("/ssg/telemetry/saved_overrides/reset", { method: "POST" });
        const json = await resp.json().catch(() => ({}));
        if (!resp.ok || json?.success === false) throw new Error(json?.error || `HTTP ${resp.status}`);
        showNotice("All saved default overrides wiped. Factory Matrix defaults restored.", false);
        await loadOverrides();
      } catch (err) {
        showNotice(`Complete Reset failed: ${err?.message || err}`, true);
      }
    });
  };

  loadOverrides();
}


function renderMobileTelemetry(contentEl, benchmarks) {
  contentEl.scrollTop = 0;
  const families = Object.keys(benchmarks || {}).sort();
  if (!families.length) {
    contentEl.innerHTML = `
      <div class="ssg-md-h1">Telemetry &amp; Hardware Benchmarks</div>
      <p style="color:#64748B;font-style:italic;">No generation telemetry recorded yet. Complete workflow runs with SSG nodes active to populate.</p>
    `;
    return;
  }
  const rows = families.map(f => {
    const it = benchmarks[f] || {};
    return `<tr>
      <td style="color:#00E5FF;font-weight:700;">${escHtml(f)}</td>
      <td style="text-align:center;">${Number(it.runs || 0)}</td>
      <td style="text-align:right;">${Number(it.total_time || 0).toFixed(2)}s</td>
      <td style="text-align:right;color:#00FF88;font-weight:700;">${Number(it.avg_time || 0).toFixed(2)}s</td>
    </tr>`;
  }).join("");
  contentEl.innerHTML = `
    <div class="ssg-md-h1">Telemetry &amp; Hardware Benchmarks</div>
    <p style="color:#94A3B8;font-size:12.5px;">Persistent generation counts and rolling average runtimes by Model Family.</p>
    <div class="ssg-md-table-wrap"><table class="ssg-md-table">
      <thead><tr><th>Model Family</th><th style="text-align:center;">Runs</th><th style="text-align:right;">Total</th><th style="text-align:right;">Avg</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
  `;
}

function renderMobileBuildLog(contentEl, item) {
  const BREAKDOWN_RE = /logs\/([a-z0-9_]+)\.md$/i;
  const MASTER_RE = /SSG_V4_COMPLETE_BUILD_LOG\.md$/i;

  const bindLinks = (el) => {
    el.addEventListener("click", (e) => {
      const a = e.target?.closest?.("a");
      if (!a) return;
      const href = (a.getAttribute("href") || "").trim().replace(/\\/g, "/");
      if (!href) return;
      if (MASTER_RE.test(href)) { e.preventDefault(); renderMaster(); return; }
      const m = href.match(BREAKDOWN_RE);
      if (m && /^[a-z0-9_]+$/.test(m[1])) { e.preventDefault(); renderGroup(m[1]); }
    });
  };

  const renderMaster = () => {
    contentEl.scrollTop = 0;
    contentEl.innerHTML = `<div id="ssgMLogBody">${renderMobileMarkdown(item.content, item.folder)}</div>`;
    bindLinks(contentEl.querySelector("#ssgMLogBody"));
  };

  const renderGroup = async (group) => {
    contentEl.scrollTop = 0;
    contentEl.innerHTML = `
      <div class="ssg-mdocs-overrides-bar">
        <button type="button" class="ssg-btn-cyan" id="ssgMLogBack" style="min-height:34px;padding:6px 11px;font-size:12px;">← Master Index</button>
        <span class="ssg-pill">${escHtml(group)}.md</span>
      </div>
      <div id="ssgMLogBody"><p style="color:#94A3B8;font-family:monospace;">Loading ${escHtml(group)}.md…</p></div>
    `;
    contentEl.querySelector("#ssgMLogBack").onclick = renderMaster;
    const bodyEl = contentEl.querySelector("#ssgMLogBody");
    try {
      const resp = await fetch(`/ssg/build_log/${encodeURIComponent(group)}`, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      bodyEl.innerHTML = renderMobileMarkdown(data?.content || "No entries found.", item.folder);
      bindLinks(bodyEl);
    } catch (err) {
      bodyEl.innerHTML = `<p style="color:#FCA5A5;font-family:monospace;">Could not load ${escHtml(group)}.md: ${escHtml(err?.message || err)}</p>`;
    }
  };

  renderMaster();
}
function buildMobileDocCategories(suiteDocs, modulesDocs, benchmarksData) {
  const mobileAppIds = new Set(["mobile", "mobile_companion", "casting_couch"]);
  const mainItems = [
    { id: "hud_guide", title: "HUD Command Guide", content: suiteDocs.hud_guide || "No HUD documentation found.", folder: "ComfyUI-SSG-Smart-Suite" },
    { id: "suite_docs", title: "Smart Suite", isSplit: true, readme: suiteDocs.readme, manual: suiteDocs.manual, folder: "ComfyUI-SSG-Smart-Suite" },
  ];
  if (modulesDocs.modules_readme || modulesDocs.modules_manual) {
    mainItems.push({ id: "modules_main", title: "Smart Modules", isSplit: true, readme: modulesDocs.modules_readme, manual: modulesDocs.modules_manual, folder: "ComfyUI-SSG-Smart-Modules" });
  }
  const moduleItems = [];
  (Array.isArray(modulesDocs.modules) ? modulesDocs.modules : []).forEach(m => {
    if (!m) return;
    const item = { id: `mod_${m.id}`, title: m.title || m.id, manual: m.manual, locked: Boolean(m.locked), folder: "ComfyUI-SSG-Smart-Modules" };
    if (mobileAppIds.has(m.id)) mainItems.push(item);
    else moduleItems.push(item);
  });

  const diagItems = [];
  if (modulesDocs.matrix_doc) diagItems.push({ id: "nethub_matrix", title: "NetHub Matrix", content: modulesDocs.matrix_doc, folder: "ComfyUI-SSG-Smart-Modules" });
  diagItems.push({ id: "saved_overrides", title: "Saved Overrides", isSavedOverrides: true });
  diagItems.push({ id: "telemetry", title: "Telemetry Benchmarks", isTelemetry: true, benchmarks: benchmarksData });
  if (modulesDocs.build_log && String(modulesDocs.build_log).trim()) {
    diagItems.push({ id: "complete_build_log", title: "Complete Build Log", content: modulesDocs.build_log, folder: "ComfyUI-SSG-Smart-Modules" });
  }

  return [
    { id: "main", title: "Main Docs", items: mainItems },
    ...(moduleItems.length ? [{ id: "modules", title: "Modules", items: moduleItems }] : []),
    { id: "diag", title: "Diagnostics & Overrides", items: diagItems },
  ];
}

export async function mountMobileDocsViewer(containerEl, { standalone = false, onClose = null, backHref = "/ssg/mobile" } = {}) {
  if (!containerEl) return;

  containerEl.innerHTML = `
    <div class="ssg-mdocs-shell">
      <header class="ssg-mdocs-header">
        <div class="ssg-mdocs-head-left">
          <span class="ssg-mdocs-title">SSG DOCS &amp; OVERRIDES</span>
          <span class="ssg-pill ssg-pill-cyan" id="ssgMDocsVer">v4.0</span>
        </div>
        <div class="ssg-mdocs-head-right">
          ${standalone
            ? `<a href="${escHtml(backHref)}" class="ssg-docs-top-btn" style="text-decoration:none;display:inline-flex;align-items:center;">← Mobile</a>`
            : `<button type="button" class="ssg-btn-ghost" id="ssgMDocsClose" style="min-height:34px;padding:4px 12px;" aria-label="Close docs">✕</button>`}
        </div>
      </header>
      <div class="ssg-mdocs-nav-bar">
        <div class="ssg-mdocs-cat-pills" id="ssgMDocsCats" role="tablist"></div>
        <div class="ssg-mdocs-topic-row">
          <select class="ssg-mdocs-topic-select" id="ssgMDocsTopicSelect" aria-label="Select documentation topic"></select>
        </div>
      </div>
      <main class="ssg-mdocs-content" id="ssgMDocsContent">
        <div class="ssg-loading">Loading SSG manuals &amp; matrix…</div>
      </main>
    </div>
  `;

  if (!standalone && typeof onClose === "function") {
    containerEl.querySelector("#ssgMDocsClose")?.addEventListener("click", onClose);
  }

  const verEl = containerEl.querySelector("#ssgMDocsVer");
  const catsEl = containerEl.querySelector("#ssgMDocsCats");
  const selectEl = containerEl.querySelector("#ssgMDocsTopicSelect");
  const contentEl = containerEl.querySelector("#ssgMDocsContent");

  let suiteDocs = { version: "4.0", readme: null, manual: null, hud_guide: null };
  let modulesDocs = { modules_readme: null, modules_manual: null, matrix_doc: null, build_log: null, modules: [] };
  let benchmarksData = {};

  await Promise.all([
    fetch("/ssg/suite/docs", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(d => { if (d) suiteDocs = d; }).catch(() => {}),
    fetch("/ssg/docs/data", { cache: "no-store" })
      .then(r => r.ok ? r.json() : fetch("/ssg/docs?format=json", { cache: "no-store" }).then(r2 => r2.ok ? r2.json() : null))
      .then(d => { if (d) modulesDocs = d; }).catch(() => {}),
    fetch("/ssg/telemetry/benchmarks", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(d => { if (d) benchmarksData = d; }).catch(() => {}),
  ]);

  if (suiteDocs.version && verEl) verEl.textContent = `v${suiteDocs.version}`;
  const categories = buildMobileDocCategories(suiteDocs, modulesDocs, benchmarksData);
  let activeCatIdx = 0;

  const renderItem = (item) => {
    contentEl.scrollTop = 0;
    if (!item) return;
    if (item.isSavedOverrides) { renderMobileSavedOverrides(contentEl); return; }
    if (item.isTelemetry) { renderMobileTelemetry(contentEl, item.benchmarks); return; }
    if (item.id === "complete_build_log" && item.content) { renderMobileBuildLog(contentEl, item); return; }
    if (item.isSplit) {
      contentEl.innerHTML = `
        <div class="ssg-mdocs-subbar">
          <button type="button" class="ssg-mdocs-subbtn active" id="ssgMSplitOverview">Overview (README)</button>
          <button type="button" class="ssg-mdocs-subbtn" id="ssgMSplitManual">Full Manual</button>
        </div>
        <div id="ssgMSplitBody">${renderMobileMarkdown(item.readme || "No overview provided.", item.folder)}</div>
      `;
      const ovBtn = contentEl.querySelector("#ssgMSplitOverview");
      const manBtn = contentEl.querySelector("#ssgMSplitManual");
      const body = contentEl.querySelector("#ssgMSplitBody");
      ovBtn.onclick = () => {
        ovBtn.classList.add("active"); manBtn.classList.remove("active");
        body.innerHTML = renderMobileMarkdown(item.readme || "No overview provided.", item.folder);
      };
      manBtn.onclick = () => {
        manBtn.classList.add("active"); ovBtn.classList.remove("active");
        body.innerHTML = renderMobileMarkdown(item.manual || "No manual provided.", item.folder);
      };
      return;
    }
    contentEl.innerHTML = renderMobileMarkdown(item.manual || item.content || "No manual available.", item.folder);
  };

  const selectCategory = (catIdx) => {
    activeCatIdx = Math.max(0, Math.min(categories.length - 1, catIdx));
    catsEl.querySelectorAll(".ssg-mdocs-cat-pill").forEach((p, idx) => p.classList.toggle("active", idx === activeCatIdx));
    const cat = categories[activeCatIdx];
    selectEl.innerHTML = cat.items.map((it, idx) => `<option value="${idx}">${escHtml(it.title)}</option>`).join("");
    selectEl.value = "0";
    renderItem(cat.items[0]);
  };

  catsEl.innerHTML = categories.map((cat, idx) =>
    `<button type="button" class="ssg-mdocs-cat-pill${idx === 0 ? " active" : ""}" data-cat-idx="${idx}">${escHtml(cat.title)}</button>`
  ).join("");
  catsEl.querySelectorAll(".ssg-mdocs-cat-pill").forEach(btn => {
    btn.addEventListener("click", () => selectCategory(Number(btn.dataset.catIdx)));
  });
  selectEl.addEventListener("change", () => {
    const cat = categories[activeCatIdx];
    renderItem(cat.items[Number(selectEl.value) || 0]);
  });

  selectCategory(0);
}

