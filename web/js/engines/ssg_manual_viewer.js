// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_manual_viewer.js
// Status: Standalone Distraction-Free Markdown Manual Viewer (Read-Only)
// ==========================================================================

const STYLE_ID = "ssg-manual-viewer-styles";
const BACKDROP_CLASS = "ssg-manual-viewer-backdrop";
const AW_CYAN = "#00E1FF";

let _activeViewerBackdrop = null;
let _activeViewerCleanup = null;
let _activeRequestToken = 0;

function ensureManualViewerStyles() {
    if (typeof document === "undefined" || document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
        .${BACKDROP_CLASS} {
            position: fixed; inset: 0; width: 100vw; height: 100vh; z-index: 100260;
            background: rgba(4, 6, 10, 0.82); backdrop-filter: blur(6px);
            display: flex; align-items: center; justify-content: center;
            padding: 24px 16px; box-sizing: border-box;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
            color: #e2e8f0;
        }
        .ssg-manual-viewer-sheet {
            width: min(92vw, 980px); max-width: 980px; max-height: 88vh; min-height: 240px;
            background: #0b0f14; border: 1px solid #1e293b; border-radius: 10px;
            box-shadow: 0 24px 72px rgba(0, 0, 0, 0.92), 0 0 0 1px rgba(0, 225, 255, 0.14);
            display: flex; flex-direction: column; overflow: hidden; box-sizing: border-box;
        }
        .ssg-manual-viewer-header {
            height: 46px; padding: 0 18px; background: #0d1117; border-bottom: 1px solid #1e293b;
            display: flex; align-items: center; justify-content: space-between; gap: 12px;
            flex-shrink: 0; user-select: none; box-sizing: border-box;
        }
        .ssg-manual-viewer-title {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 13px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase;
            color: #f8fafc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        }
        .ssg-manual-viewer-title .ssg-manual-viewer-tag { color: ${AW_CYAN}; margin-right: 8px; }
        .ssg-manual-viewer-close {
            background: transparent; border: 1px solid transparent; color: #94a3b8;
            font-size: 16px; font-weight: 700; line-height: 1; width: 30px; height: 30px;
            border-radius: 6px; cursor: pointer; display: inline-flex; align-items: center;
            justify-content: center; transition: all 0.15s ease; flex-shrink: 0;
        }
        .ssg-manual-viewer-close:hover {
            color: #f43f5e; border-color: rgba(244, 63, 94, 0.35); background: rgba(244, 63, 94, 0.12);
        }
        .ssg-manual-viewer-body {
            flex: 1; min-height: 0; overflow-y: auto; padding: 26px 34px 36px; box-sizing: border-box;
            font-size: 14.5px; line-height: 1.62; color: #dbe4ee; user-select: text; -webkit-user-select: text;
        }
        .ssg-manual-viewer-body::-webkit-scrollbar { width: 9px; }
        .ssg-manual-viewer-body::-webkit-scrollbar-track { background: #0b0f14; }
        .ssg-manual-viewer-body::-webkit-scrollbar-thumb { background: #243041; border-radius: 5px; }
        .ssg-manual-viewer-body::-webkit-scrollbar-thumb:hover { background: #334155; }
        .ssg-manual-viewer-status {
            padding: 40px 16px; text-align: center;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 13px; color: #94a3b8;
        }
        .ssg-manual-viewer-status.error { color: #fca5a5; }
        .ssg-manual-viewer-body > :first-child { margin-top: 0; }
        .ssg-manual-viewer-body > :last-child { margin-bottom: 0; }
        .ssg-manual-viewer-body h1 { font-size: 1.65em; font-weight: 800; color: #f8fafc; margin: 1.3em 0 0.55em; padding-bottom: 0.3em; border-bottom: 1px solid #1e293b; line-height: 1.3; }
        .ssg-manual-viewer-body h2 { font-size: 1.3em; font-weight: 700; color: ${AW_CYAN}; margin: 1.35em 0 0.45em; padding-bottom: 0.22em; border-bottom: 1px solid rgba(30, 41, 59, 0.85); line-height: 1.35; }
        .ssg-manual-viewer-body h3 { font-size: 1.1em; font-weight: 700; color: #f1f5f9; margin: 1.2em 0 0.4em; line-height: 1.35; }
        .ssg-manual-viewer-body h4 { font-size: 0.98em; font-weight: 700; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.04em; margin: 1.1em 0 0.35em; line-height: 1.4; }
        .ssg-manual-viewer-body p { margin: 0.7em 0; }
        .ssg-manual-viewer-body strong { color: #f8fafc; font-weight: 700; }
        .ssg-manual-viewer-body em { color: #cbd5e1; font-style: italic; }
        .ssg-manual-viewer-body a { color: ${AW_CYAN}; text-decoration: underline; text-underline-offset: 2px; }
        .ssg-manual-viewer-body a:hover { color: #7df0ff; }
        .ssg-manual-viewer-body code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 0.89em; background: #161d27; border: 1px solid #263244; color: #7dd3fc; padding: 1px 5px; border-radius: 4px; }
        .ssg-manual-viewer-body pre { background: #070a0e; border: 1px solid #1e293b; border-radius: 7px; padding: 13px 16px; margin: 0.9em 0; overflow-x: auto; box-sizing: border-box; }
        .ssg-manual-viewer-body pre code { background: transparent; border: none; color: #e2e8f0; padding: 0; font-size: 13px; line-height: 1.55; white-space: pre; }
        .ssg-manual-viewer-body ul, .ssg-manual-viewer-body ol { margin: 0.65em 0; padding-left: 1.55em; }
        .ssg-manual-viewer-body li { margin: 0.3em 0; }
        .ssg-manual-viewer-body li > ul, .ssg-manual-viewer-body li > ol { margin: 0.25em 0; }
        .ssg-manual-viewer-body blockquote { margin: 0.9em 0; padding: 10px 16px; border-left: 3px solid ${AW_CYAN}; background: rgba(0, 225, 255, 0.05); color: #cbd5e1; border-radius: 0 6px 6px 0; }
        .ssg-manual-viewer-body blockquote > :first-child { margin-top: 0; }
        .ssg-manual-viewer-body blockquote > :last-child { margin-bottom: 0; }
        .ssg-manual-viewer-body hr { border: none; border-top: 1px solid #1e293b; margin: 1.5em 0; }
        .ssg-manual-viewer-table-wrap { overflow-x: auto; margin: 1em 0; border: 1px solid #1e293b; border-radius: 6px; }
        .ssg-manual-viewer-body table { width: 100%; border-collapse: collapse; font-size: 13.5px; line-height: 1.5; }
        .ssg-manual-viewer-body th, .ssg-manual-viewer-body td { padding: 9px 12px; border-bottom: 1px solid #1e293b; text-align: left; vertical-align: top; }
        .ssg-manual-viewer-body th { background: #111827; color: #f8fafc; font-weight: 700; white-space: nowrap; }
        .ssg-manual-viewer-body tr:last-child td { border-bottom: none; }
        .ssg-manual-viewer-body tbody tr:nth-child(even) { background: rgba(15, 23, 42, 0.35); }
    `;
    document.head.appendChild(style);
}
function escapeHtml(text) {
    return String(text ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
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

function formatInlineMarkdown(rawText) {
    const codeTokens = [];
    const withCode = String(rawText ?? "").replace(/`([^`\n]+)`/g, (_, code) => {
        const idx = codeTokens.length;
        codeTokens.push(`<code>${escapeHtml(code)}</code>`);
        return `\u0000CODE_${idx}\u0000`;
    });

    const linkTokens = [];
    let html = escapeHtml(withCode);
    html = html.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, rawHref) => {
        const unescaped = rawHref.replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
        const safe = sanitizeHref(unescaped);
        if (!safe) return label;
        const idx = linkTokens.length;
        const attrs = /^https?:\/\//i.test(safe) ? ' target="_blank" rel="noopener noreferrer"' : "";
        linkTokens.push(`<a href="${escapeHtml(safe)}"${attrs}>${label}</a>`);
        return `\u0000LINK_${idx}\u0000`;
    });

    html = html.replace(/\*\*\*([^*\n]+)\*\*\*/g, "<strong><em>$1</em></strong>");
    html = html.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/__([^_\n]+)__/g, "<strong>$1</strong>");
    html = html.replace(/(?<!\*)\*([^*\n]+)\*(?!\*)/g, "<em>$1</em>");
    html = html.replace(/(?<!\w)_([^_\n]+)_(?!\w)/g, "<em>$1</em>");
    html = html.replace(/\u0000LINK_(\d+)\u0000/g, (_, i) => linkTokens[Number(i)] || "");
    html = html.replace(/\u0000CODE_(\d+)\u0000/g, (_, i) => codeTokens[Number(i)] || "");
    return html;
}

function splitTableRow(line) {
    let s = line.trim();
    if (s.startsWith("|")) s = s.slice(1);
    if (s.endsWith("|")) s = s.slice(0, -1);
    const cells = [];
    let current = "";
    for (let i = 0; i < s.length; i++) {
        if (s[i] === "\\" && s[i + 1] === "|") { current += "|"; i++; }
        else if (s[i] === "|") { cells.push(current.trim()); current = ""; }
        else { current += s[i]; }
    }
    cells.push(current.trim());
    return cells;
}

function isTableSeparatorLine(line) {
    const trimmed = line.trim();
    if (!trimmed.includes("|") && !trimmed.includes("-")) return false;
    const cells = splitTableRow(trimmed);
    return cells.length > 0 && cells.every((c) => /^:?-{3,}:?$/.test(c));
}

function parseListBlock(lines, startIndex) {
    const firstMatch = lines[startIndex].match(/^(\s*)([-*+]|\d+\.)\s+(.*)$/);
    if (!firstMatch) return { html: "", nextIndex: startIndex };
    const baseIndent = firstMatch[1].length;
    const ordered = /\d+\./.test(firstMatch[2]);
    const tag = ordered ? "ol" : "ul";
    const items = [];
    let i = startIndex;
    while (i < lines.length) {
        const line = lines[i];
        if (!line.trim()) {
            const next = lines[i + 1];
            if (next && /^(\s*)([-*+]|\d+\.)\s+/.test(next)) {
                const nextIndent = next.match(/^(\s*)/)[1].length;
                if (nextIndent === baseIndent && /\d+\./.test(next.trim().split(/\s+/)[0]) === ordered) {
                    i++; continue;
                }
            }
            break;
        }
        const m = line.match(/^(\s*)([-*+]|\d+\.)\s+(.*)$/);
        if (m) {
            const indent = m[1].length;
            const itemOrdered = /\d+\./.test(m[2]);
            if (indent < baseIndent) break;
            if (indent > baseIndent) {
                const nested = parseListBlock(lines, i);
                if (items.length > 0) items[items.length - 1].nested.push(nested.html);
                else items.push({ text: "", nested: [nested.html] });
                i = nested.nextIndex;
                continue;
            }
            if (itemOrdered !== ordered) break;
            items.push({ text: m[3], nested: [] });
            i++;
        } else if (items.length > 0 && /^\s{2,}/.test(line)) {
            items[items.length - 1].text += " " + line.trim();
            i++;
        } else {
            break;
        }
    }
    const body = items.map((it) => `<li>${formatInlineMarkdown(it.text)}${it.nested.join("")}</li>`).join("");
    return { html: `<${tag}>${body}</${tag}>`, nextIndex: i };
}
function renderMarkdown(markdownText) {
    const normalized = String(markdownText ?? "").replace(/\r\n?/g, "\n");
    const lines = normalized.split("\n");
    const out = [];
    let i = 0;

    while (i < lines.length) {
        const line = lines[i];
        const trimmed = line.trim();
        if (!trimmed) { i++; continue; }

        const fenceMatch = line.match(/^\s*(`{3,}|~{3,})([^`]*)$/);
        if (fenceMatch) {
            const fence = fenceMatch[1];
            const lang = fenceMatch[2].trim().replace(/[^a-zA-Z0-9_-]/g, "");
            const codeLines = [];
            i++;
            while (i < lines.length) {
                if (lines[i].trim().startsWith(fence[0].repeat(fence.length))) { i++; break; }
                codeLines.push(lines[i]);
                i++;
            }
            const langAttr = lang ? ` class="language-${escapeHtml(lang)}"` : "";
            out.push(`<pre><code${langAttr}>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
            continue;
        }

        if (/^(?:---+|\*\*\*+|___+)$/.test(trimmed)) { out.push("<hr>"); i++; continue; }

        const headingMatch = line.match(/^\s{0,3}(#{1,6})\s+(.*)$/);
        if (headingMatch) {
            const level = Math.min(4, headingMatch[1].length);
            const content = headingMatch[2].replace(/\s+#+\s*$/, "");
            out.push(`<h${level}>${formatInlineMarkdown(content)}</h${level}>`);
            i++;
            continue;
        }

        if (/^\s{0,3}>\s?/.test(line)) {
            const quoteLines = [];
            while (i < lines.length && /^\s{0,3}>\s?/.test(lines[i])) {
                quoteLines.push(lines[i].replace(/^\s{0,3}>\s?/, ""));
                i++;
            }
            out.push(`<blockquote>${renderMarkdown(quoteLines.join("\n"))}</blockquote>`);
            continue;
        }

        if (line.includes("|") && i + 1 < lines.length && isTableSeparatorLine(lines[i + 1])) {
            const headerCells = splitTableRow(line);
            const alignCells = splitTableRow(lines[i + 1]).map((c) => {
                if (c.startsWith(":") && c.endsWith(":")) return "center";
                if (c.endsWith(":")) return "right";
                return "left";
            });
            i += 2;
            const bodyRows = [];
            while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
                bodyRows.push(splitTableRow(lines[i]));
                i++;
            }
            const thead = `<thead><tr>${headerCells.map((cell, idx) => `<th style="text-align:${alignCells[idx] || "left"}">${formatInlineMarkdown(cell)}</th>`).join("")}</tr></thead>`;
            const tbody = bodyRows.length
                ? `<tbody>${bodyRows.map((row) => `<tr>${headerCells.map((_, idx) => `<td style="text-align:${alignCells[idx] || "left"}">${formatInlineMarkdown(row[idx] ?? "")}</td>`).join("")}</tr>`).join("")}</tbody>`
                : "";
            out.push(`<div class="ssg-manual-viewer-table-wrap"><table>${thead}${tbody}</table></div>`);
            continue;
        }

        if (/^\s*([-*+]|\d+\.)\s+/.test(line)) {
            const listBlock = parseListBlock(lines, i);
            out.push(listBlock.html);
            i = listBlock.nextIndex;
            continue;
        }

        const paraLines = [];
        while (i < lines.length) {
            const cur = lines[i];
            const curTrim = cur.trim();
            if (!curTrim) break;
            if (/^\s*(`{3,}|~{3,})/.test(cur)) break;
            if (/^\s{0,3}#{1,6}\s+/.test(cur)) break;
            if (/^\s{0,3}>\s?/.test(cur)) break;
            if (/^(?:---+|[*]{3,}|_{3,})$/.test(curTrim)) break;
            if (/^\s*([-*+]|\d+\.)\s+/.test(cur)) break;
            if (cur.includes("|") && i + 1 < lines.length && isTableSeparatorLine(lines[i + 1])) break;
            paraLines.push(curTrim);
            i++;
        }
        if (paraLines.length > 0) {
            out.push(`<p>${paraLines.map((pl) => formatInlineMarkdown(pl)).join("<br>")}</p>`);
        } else {
            i++;
        }
    }
    return out.join("\n");
}
function formatFallbackTitle(manualId) {
    return String(manualId || "Module")
        .replace(/[_-]+/g, " ")
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

async function fetchManualPayload(cleanId) {
    const res = await fetch(`/ssg/modules/manual/${encodeURIComponent(cleanId)}`, { cache: "no-store" });
    if (res.ok) {
        const data = await res.json();
        return {
            title: data?.title || formatFallbackTitle(cleanId),
            text: data?.content ?? data?.manual ?? ""
        };
    }

    if (res.status === 404) {
        try {
            const docsRes = await fetch("/ssg/docs/data", { cache: "no-store" });
            if (docsRes.ok) {
                const docsData = await docsRes.json();
                const entry = Array.isArray(docsData?.modules)
                    ? docsData.modules.find((m) => String(m?.id || "").toLowerCase() === cleanId)
                    : null;
                if (entry && typeof entry.manual === "string") {
                    return {
                        title: entry.title || formatFallbackTitle(cleanId),
                        text: entry.manual
                    };
                }
            }
        } catch (_) {}
    }

    throw new Error(`Could not load manual '${cleanId}' (HTTP ${res.status}).`);
}

export function closeManualViewer() {
    _activeRequestToken++;
    if (typeof _activeViewerCleanup === "function") {
        const fn = _activeViewerCleanup;
        _activeViewerCleanup = null;
        fn();
    } else if (_activeViewerBackdrop && _activeViewerBackdrop.parentNode) {
        _activeViewerBackdrop.parentNode.removeChild(_activeViewerBackdrop);
    }
    _activeViewerBackdrop = null;
}
export async function openManualViewer(manualId, { title } = {}) {
    if (typeof document === "undefined") return null;
    const cleanId = String(manualId || "").trim().toLowerCase().replace(/[^a-z0-9_]/g, "");
    if (!cleanId) return null;

    ensureManualViewerStyles();
    closeManualViewer();

    const requestToken = ++_activeRequestToken;
    const initialTitle = title ? String(title).trim() : formatFallbackTitle(cleanId);

    const backdrop = document.createElement("div");
    backdrop.className = BACKDROP_CLASS;
    backdrop.dataset.manualId = cleanId;
    backdrop.style.zIndex = "100260";

    const sheet = document.createElement("div");
    sheet.className = "ssg-manual-viewer-sheet";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-modal", "true");
    sheet.setAttribute("aria-label", `${initialTitle} Manual`);

    const header = document.createElement("div");
    header.className = "ssg-manual-viewer-header";

    const titleEl = document.createElement("div");
    titleEl.className = "ssg-manual-viewer-title";
    const tagSpan = document.createElement("span");
    tagSpan.className = "ssg-manual-viewer-tag";
    tagSpan.textContent = "MANUAL";
    const nameSpan = document.createElement("span");
    nameSpan.textContent = initialTitle;
    titleEl.appendChild(tagSpan);
    titleEl.appendChild(nameSpan);

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-manual-viewer-close";
    closeBtn.textContent = "✕";
    closeBtn.title = "Close Manual (Escape)";
    closeBtn.setAttribute("aria-label", "Close Manual");

    header.appendChild(titleEl);
    header.appendChild(closeBtn);

    const body = document.createElement("div");
    body.className = "ssg-manual-viewer-body";
    const loadingEl = document.createElement("div");
    loadingEl.className = "ssg-manual-viewer-status";
    loadingEl.textContent = `Loading ${initialTitle} manual...`;
    body.appendChild(loadingEl);

    sheet.appendChild(header);
    sheet.appendChild(body);
    backdrop.appendChild(sheet);

    let closed = false;
    const onKeyDown = (e) => {
        if (closed) return;
        if (e.key === "Escape") {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            closeManualViewer();
            return;
        }
        e.stopPropagation();
    };
    const onKeyUp = (e) => {
        if (closed) return;
        e.stopPropagation();
    };

    const cleanup = () => {
        if (closed) return;
        closed = true;
        window.removeEventListener("keydown", onKeyDown, true);
        window.removeEventListener("keyup", onKeyUp, true);
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
    };

    ["pointerdown", "pointermove", "pointerup", "mousedown", "mousemove", "mouseup", "click", "dblclick", "wheel"].forEach((evtName) => {
        backdrop.addEventListener(evtName, (e) => {
            e.stopPropagation();
        }, { passive: false });
    });

    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) {
            e.preventDefault();
            closeManualViewer();
        }
    });
    closeBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        closeManualViewer();
    });

    _activeViewerBackdrop = backdrop;
    _activeViewerCleanup = cleanup;
    window.addEventListener("keydown", onKeyDown, true);
    window.addEventListener("keyup", onKeyUp, true);
    document.body.appendChild(backdrop);

    try {
        const payload = await fetchManualPayload(cleanId);
        if (closed || requestToken !== _activeRequestToken) return backdrop;
        const displayTitle = title ? String(title).trim() : (payload.title || initialTitle);
        nameSpan.textContent = displayTitle;
        sheet.setAttribute("aria-label", `${displayTitle} Manual`);
        body.innerHTML = renderMarkdown(payload.text || "No manual content available.");
        body.scrollTop = 0;
    } catch (err) {
        if (closed || requestToken !== _activeRequestToken) return backdrop;
        body.innerHTML = "";
        const errEl = document.createElement("div");
        errEl.className = "ssg-manual-viewer-status error";
        errEl.textContent = err?.message || `Failed to load manual '${cleanId}'.`;
        body.appendChild(errEl);
    }

    return backdrop;
}