// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_floating_panel.js
// Status: Reusable Modeless Floating DOM Panel & [👁] Pop-Out Row Helper
// ==========================================================================

const AW_CYAN = "#00E1FF";
const STYLE_ID = "ssg-floating-panel-styles";
const PANEL_REGISTRY = new Map();

export function ensureFloatingPanelStyles() {
    if (typeof document === "undefined" || document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
        .ssg-fp-row{display:flex;align-items:center;gap:4px;width:100%;height:24px;min-height:24px;max-height:24px;box-sizing:border-box;margin:0;padding:0;overflow:hidden}
        .ssg-fp-settings-btn{flex:1 1 auto;min-width:0;height:24px;line-height:22px;padding:0 8px;background:#111827;border:1px solid #334155;border-radius:4px;color:#E2E8F0;font-family:monospace;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center;box-sizing:border-box;transition:border-color .14s ease,color .14s ease,box-shadow .14s ease}
        .ssg-fp-settings-btn:hover{border-color:${AW_CYAN};color:${AW_CYAN};background:#111827;box-shadow:0 0 6px rgba(0,225,255,.22)}
        .ssg-fp-eye-btn{flex:0 0 28px;width:28px;height:24px;padding:0;display:inline-flex;align-items:center;justify-content:center;background:#111827;border:1px solid #334155;border-radius:4px;color:#94A3B8;font-size:12px;line-height:1;cursor:pointer;box-sizing:border-box;user-select:none;transition:border-color .14s ease,color .14s ease,box-shadow .14s ease}
        .ssg-fp-eye-btn:hover{border-color:${AW_CYAN};color:${AW_CYAN};background:#111827;box-shadow:0 0 6px rgba(0,225,255,.22)}
        .ssg-fp-eye-btn.is-open{border-color:${AW_CYAN};color:${AW_CYAN};background:#111827;box-shadow:0 0 7px rgba(0,225,255,.32)}
        .ssg-fp-panel{position:fixed;z-index:9900;display:flex;flex-direction:column;background:rgba(9,12,18,.97);border:1px solid rgba(0,225,255,.55);border-radius:8px;box-shadow:0 14px 40px rgba(0,0,0,.78),0 0 16px rgba(0,225,255,.14);color:#E2E8F0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,monospace;overflow:hidden;box-sizing:border-box;pointer-events:auto}
        .ssg-fp-panel.is-collapsed{height:34px!important;min-height:34px!important}
        .ssg-fp-panel.is-collapsed .ssg-fp-body,.ssg-fp-panel.is-collapsed .ssg-fp-resize-r,.ssg-fp-panel.is-collapsed .ssg-fp-resize-b,.ssg-fp-panel.is-collapsed .ssg-fp-resize-se{display:none!important}
        .ssg-fp-header{flex:0 0 34px;height:34px;display:flex;align-items:center;gap:7px;padding:0 10px;background:#0B1018;border-bottom:1px solid #1E293B;cursor:grab;user-select:none;box-sizing:border-box}
        .ssg-fp-header:active{cursor:grabbing}
        .ssg-fp-collapse-dot{flex:0 0 14px;width:14px;height:14px;border-radius:999px;border:1.5px solid #64748B;background:rgba(0,225,255,.2);padding:0;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box}
        .ssg-fp-collapse-dot:hover{border-color:${AW_CYAN};background:rgba(0,225,255,.45)}
        .ssg-fp-panel.is-collapsed .ssg-fp-collapse-dot{background:transparent;border-color:${AW_CYAN}}
        .ssg-fp-title{font-size:11px;font-weight:800;letter-spacing:.04em;color:${AW_CYAN};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1 1 auto;min-width:0}
        .ssg-fp-subtitle{font-size:10px;font-weight:600;color:#94A3B8;white-space:nowrap;flex:0 0 auto}
        .ssg-fp-close-btn{flex:0 0 22px;width:22px;height:22px;border:none;border-radius:4px;background:transparent;color:#94A3B8;font-size:13px;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;padding:0}
        .ssg-fp-close-btn:hover{color:#FF3B5C;background:rgba(255,59,92,.14)}
        .ssg-fp-body{flex:1 1 auto;min-height:0;min-width:0;display:flex;flex-direction:column;padding:10px;gap:8px;overflow-y:auto;overflow-x:hidden;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;box-sizing:border-box;user-select:text}
        .ssg-fp-body::-webkit-scrollbar{width:5px}
        .ssg-fp-body::-webkit-scrollbar-thumb{background:rgba(0,225,255,.35);border-radius:3px}
        .ssg-fp-resize-r{position:absolute;top:34px;right:0;bottom:12px;width:6px;cursor:ew-resize;z-index:2}
        .ssg-fp-resize-b{position:absolute;left:0;right:12px;bottom:0;height:6px;cursor:ns-resize;z-index:2}
        .ssg-fp-resize-se{position:absolute;right:0;bottom:0;width:14px;height:14px;cursor:nwse-resize;z-index:3;background:linear-gradient(135deg,transparent 50%,rgba(0,225,255,.45) 50%,rgba(0,225,255,.45) 70%,transparent 70%)}
        .ssg-fp-section{background:#0D1117;border:1px solid #1E293B;border-radius:6px;padding:8px 10px;display:flex;flex-direction:column;gap:4px;min-width:0;box-sizing:border-box}
        .ssg-fp-sec-hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:10px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:${AW_CYAN};user-select:none}
        .ssg-fp-sec-tag{font-size:9.5px;color:#94A3B8;font-weight:700}
        .ssg-fp-text{font-family:'Cascadia Mono','Fira Code',monospace;font-size:11px;line-height:1.45;color:#E2E8F0;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;margin:0}
        .ssg-fp-text.is-neg{color:#FCA5A5}
        .ssg-fp-text.is-empty{color:#64748B;font-style:italic}
    `;
    document.head.appendChild(style);
}
export function clampRectToViewport(rect = {}, minWidth = 280, minHeight = 160) {
    const vw = (typeof window !== "undefined" && window.innerWidth) ? window.innerWidth : 1280;
    const vh = (typeof window !== "undefined" && window.innerHeight) ? window.innerHeight : 720;
    const margin = 8;
    const width = Math.max(minWidth, Math.min(vw - margin * 2, Math.round(Number(rect.width) || 380)));
    const height = Math.max(minHeight, Math.min(vh - margin * 2, Math.round(Number(rect.height) || 400)));
    const maxX = Math.max(margin, vw - width - margin);
    const maxY = Math.max(margin, vh - Math.min(height, 80) - margin);
    const rawX = Number.isFinite(Number(rect.x)) ? Number(rect.x) : Math.max(margin, vw - width - 28);
    const rawY = Number.isFinite(Number(rect.y)) ? Number(rect.y) : 84;
    return {
        x: Math.round(Math.min(maxX, Math.max(margin, rawX))),
        y: Math.round(Math.min(maxY, Math.max(margin, rawY))),
        width,
        height
    };
}

export function attachCanvasIsolation(el) {
    if (!el) return;
    const stop = (ev) => { ev.stopPropagation(); };
    for (const evtName of ["wheel", "click", "dblclick", "keydown", "keyup", "mousedown", "pointerdown"]) {
        el.addEventListener(evtName, stop, { passive: true });
    }
}

export function createEyeToggleButton({ isOpen = false, title = "Pop out floating panel", onToggle = null } = {}) {
    ensureFloatingPanelStyles();
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `ssg-fp-eye-btn${isOpen ? " is-open" : ""}`;
    btn.textContent = "👁";
    btn.title = title;
    btn.setAttribute("aria-pressed", isOpen ? "true" : "false");
    btn.addEventListener("pointerdown", (e) => e.stopPropagation());
    btn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (typeof onToggle === "function") onToggle();
    });
    return btn;
}

/**
 * Mirrorable helper for Pack 2 modules: splits an existing `Advanced Settings`
 * LiteGraph button widget into a single 24px flex row `[Advanced Settings] [👁]`
 * with zero added widget rows, height, or width changes.
 */
export function replaceSettingsWidgetWithPopoutRow(node, {
    widgetId = "ssg_module_settings_btn",
    buttonLabel = "⚙ Advanced Settings",
    onSettingsClick = null,
    onEyeToggle = null,
    eyeTitle = "Pop out Live Panel",
    width = 380
} = {}) {
    if (!node) return null;
    ensureFloatingPanelStyles();
    const rowEl = document.createElement("div");
    rowEl.className = "ssg-fp-row";
    attachCanvasIsolation(rowEl);

    const settingsBtn = document.createElement("button");
    settingsBtn.type = "button";
    settingsBtn.className = "ssg-fp-settings-btn";
    settingsBtn.textContent = buttonLabel;
    settingsBtn.onclick = (e) => {
        e.stopPropagation();
        if (typeof onSettingsClick === "function") onSettingsClick();
    };
    const eyeBtn = createEyeToggleButton({ isOpen: false, title: eyeTitle, onToggle: onEyeToggle });
    rowEl.append(settingsBtn, eyeBtn);

    const existingIdx = Array.isArray(node.widgets)
        ? node.widgets.findIndex(w => w && (w.ssg_id === widgetId || (w.type === "button" && w.name === buttonLabel)))
        : -1;
    const domWidget = node.addDOMWidget(widgetId, "custom", rowEl, {
        serialize: false,
        hideOnZoom: false
    });
    domWidget.ssg_id = widgetId;
    domWidget.computeSize = () => [width, 24];
    domWidget.computedHeight = 24;

    if (existingIdx !== -1 && Array.isArray(node.widgets)) {
        const addedIdx = node.widgets.indexOf(domWidget);
        if (addedIdx !== -1 && addedIdx !== existingIdx) {
            node.widgets.splice(addedIdx, 1);
            node.widgets.splice(existingIdx, 1, domWidget);
        }
    }
    return { widget: domWidget, rowEl, settingsBtn, eyeBtn };
}
export function createFloatingPanelController({
    node,
    panelKey,
    propKey = "ssg_floating_panel",
    title = "SSG Live Panel",
    subtitle = "",
    defaultRect = { x: null, y: 88, width: 420, height: 460 },
    minWidth = 300,
    minHeight = 180,
    onMountBody = null,
    onRefreshBody = null,
    onStateChange = null
} = {}) {
    ensureFloatingPanelStyles();
    let _nextPanelSeq = 1;
    const rawKey = String(panelKey || `${node?.type || "ssg"}:${node?.id ?? "0"}`);
    const resolvedKey = (rawKey.endsWith(":-1") || rawKey.endsWith(":0") || PANEL_REGISTRY.has(rawKey))
        ? `${rawKey}_${Date.now()}_${PANEL_REGISTRY.size + _nextPanelSeq}`
        : rawKey;

    let state = {
        open: false,
        collapsed: false,
        ...clampRectToViewport(defaultRect, minWidth, minHeight)
    };
    let panelEl = null;
    let bodyEl = null;
    let subtitleEl = null;
    let eyeBtnRef = null;
    let bodyMounted = false;
    let zTop = 9900;

    const persistState = () => {
        if (!node) return;
        node.properties = node.properties || {};
        node.properties[propKey] = {
            open: Boolean(state.open),
            collapsed: Boolean(state.collapsed),
            x: Math.round(state.x),
            y: Math.round(state.y),
            width: Math.round(state.width),
            height: Math.round(state.height)
        };
    };

    const syncEyeButton = () => {
        if (!eyeBtnRef) return;
        eyeBtnRef.classList.toggle("is-open", Boolean(state.open));
        eyeBtnRef.setAttribute("aria-pressed", state.open ? "true" : "false");
    };

    const applyGeometry = () => {
        if (!panelEl) return;
        const clamped = clampRectToViewport(state, minWidth, minHeight);
        state.x = clamped.x;
        state.y = clamped.y;
        state.width = clamped.width;
        state.height = clamped.height;
        panelEl.style.left = `${state.x}px`;
        panelEl.style.top = `${state.y}px`;
        panelEl.style.width = `${state.width}px`;
        panelEl.style.height = `${state.height}px`;
        panelEl.classList.toggle("is-collapsed", Boolean(state.collapsed));
    };

    const bringToFront = () => {
        if (!panelEl) return;
        let maxZ = 9900;
        for (const ctrl of PANEL_REGISTRY.values()) {
            const z = parseInt(ctrl._getZ?.() || "9900", 10);
            if (Number.isFinite(z) && z > maxZ) maxZ = z;
        }
        zTop = maxZ + 1;
        panelEl.style.zIndex = String(zTop);
    };

    const emitChange = () => {
        persistState();
        syncEyeButton();
        if (typeof onStateChange === "function") {
            try { onStateChange({ ...state }); } catch (_) {}
        }
    };
    const buildDom = () => {
        if (panelEl) return;
        panelEl = document.createElement("div");
        panelEl.className = "ssg-fp-panel";
        panelEl.dataset.ssgFloatingPanel = resolvedKey;
        attachCanvasIsolation(panelEl);
        panelEl.addEventListener("pointerdown", () => bringToFront());

        const header = document.createElement("div");
        header.className = "ssg-fp-header";
        const collapseBtn = document.createElement("button");
        collapseBtn.type = "button";
        collapseBtn.className = "ssg-fp-collapse-dot";
        collapseBtn.title = "Collapse / expand panel";
        collapseBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            state.collapsed = !state.collapsed;
            applyGeometry();
            emitChange();
        });
        const titleEl = document.createElement("span");
        titleEl.className = "ssg-fp-title";
        titleEl.textContent = title;
        subtitleEl = document.createElement("span");
        subtitleEl.className = "ssg-fp-subtitle";
        subtitleEl.textContent = subtitle || "";
        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "ssg-fp-close-btn";
        closeBtn.textContent = "✕";
        closeBtn.title = "Close panel";
        closeBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            controller.close();
        });
        header.append(collapseBtn, titleEl, subtitleEl, closeBtn);

        bodyEl = document.createElement("div");
        bodyEl.className = "ssg-fp-body";
        attachCanvasIsolation(bodyEl);

        const resR = document.createElement("div");
        resR.className = "ssg-fp-resize-r";
        const resB = document.createElement("div");
        resB.className = "ssg-fp-resize-b";
        const resSE = document.createElement("div");
        resSE.className = "ssg-fp-resize-se";

        const startDrag = (mode, ev) => {
            if (ev.target === collapseBtn || ev.target === closeBtn) return;
            ev.stopPropagation();
            ev.preventDefault();
            bringToFront();
            const sx = ev.clientX, sy = ev.clientY;
            const start = { x: state.x, y: state.y, width: state.width, height: state.height };
            const onMove = (mv) => {
                const dx = mv.clientX - sx, dy = mv.clientY - sy;
                if (mode === "move") { state.x = start.x + dx; state.y = start.y + dy; }
                else {
                    if (mode === "r" || mode === "se") state.width = Math.max(minWidth, start.width + dx);
                    if (mode === "b" || mode === "se") state.height = Math.max(minHeight, start.height + dy);
                }
                applyGeometry();
            };
            const onUp = () => {
                window.removeEventListener("pointermove", onMove, true);
                window.removeEventListener("pointerup", onUp, true);
                persistState();
            };
            window.addEventListener("pointermove", onMove, true);
            window.addEventListener("pointerup", onUp, true);
        };
        header.addEventListener("pointerdown", (e) => startDrag("move", e));
        resR.addEventListener("pointerdown", (e) => startDrag("r", e));
        resB.addEventListener("pointerdown", (e) => startDrag("b", e));
        resSE.addEventListener("pointerdown", (e) => startDrag("se", e));

        panelEl.append(header, bodyEl, resR, resB, resSE);
        document.body.appendChild(panelEl);
        applyGeometry();
        bringToFront();
        if (typeof onMountBody === "function" && !bodyMounted) {
            bodyMounted = true;
            onMountBody(bodyEl, controller);
        }
    };
    const onResize = () => {
        if (panelEl && state.open) {
            applyGeometry();
            persistState();
        }
    };
    window.addEventListener("resize", onResize);

    const controller = {
        key: resolvedKey,
        _getZ: () => panelEl?.style?.zIndex || zTop,
        getState: () => ({ ...state }),
        setSubtitle: (txt) => { if (subtitleEl) subtitleEl.textContent = String(txt || ""); },
        bindEyeButton: (btn) => { eyeBtnRef = btn; syncEyeButton(); },
        open: () => {
            state.open = true;
            buildDom();
            panelEl.style.display = "flex";
            applyGeometry();
            bringToFront();
            if (typeof onRefreshBody === "function") onRefreshBody(bodyEl, controller);
            emitChange();
        },
        close: () => {
            state.open = false;
            if (panelEl) panelEl.style.display = "none";
            emitChange();
        },
        toggle: () => { if (state.open) controller.close(); else controller.open(); },
        refresh: () => {
            if (state.open && bodyEl && typeof onRefreshBody === "function") {
                onRefreshBody(bodyEl, controller);
            }
        },
        syncFromProperties: (infoProps = null) => {
            const saved = infoProps?.[propKey] || node?.properties?.[propKey];
            if (saved && typeof saved === "object") {
                state = { open: Boolean(saved.open), collapsed: Boolean(saved.collapsed), ...clampRectToViewport(saved, minWidth, minHeight) };
                persistState();
            }
            if (state.open) {
                buildDom();
                panelEl.style.display = "flex";
                applyGeometry();
                if (typeof onRefreshBody === "function") onRefreshBody(bodyEl, controller);
            } else if (panelEl) {
                panelEl.style.display = "none";
            }
            syncEyeButton();
        },
        writeToProperties: (targetProps) => {
            if (!targetProps || typeof targetProps !== "object") return;
            targetProps[propKey] = {
                open: Boolean(state.open), collapsed: Boolean(state.collapsed),
                x: Math.round(state.x), y: Math.round(state.y),
                width: Math.round(state.width), height: Math.round(state.height)
            };
        },
        destroy: () => {
            window.removeEventListener("resize", onResize);
            if (panelEl && panelEl.parentNode) panelEl.parentNode.removeChild(panelEl);
            panelEl = null;
            bodyEl = null;
            bodyMounted = false;
            PANEL_REGISTRY.delete(resolvedKey);
        }
    };
    PANEL_REGISTRY.set(resolvedKey, controller);
    return controller;
}
