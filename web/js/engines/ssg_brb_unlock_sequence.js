// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_brb_unlock_sequence.js
// Status: BRB Cipher Unlock "Monitor Glass Drop" Pure CSS/DOM Cinematic Sequence
// ==========================================================================

import { closeManualViewer } from "./ssg_manual_viewer.js";

const OVERLAY_ID = "ssg-brb-drop-overlay";
const STYLE_ID = "ssg-brb-drop-styles";
const BEZEL_BASE_PX = 146;
const DOME_BASE_PX = 120;
const DROP_DURATION_MS = 1080;
const DROP_EASING = "cubic-bezier(0.55, 0.055, 0.675, 0.19)";
const SAFETY_TIMEOUT_MS = DROP_DURATION_MS + 900;

let _sequenceRunning = false;

const BRB_DROP_CSS = [
    "@keyframes ssg-brb-land-bounce {",
    "  0% { transform: scale(1) translateY(0); }",
    "  32% { transform: scale(0.975) translateY(2px); }",
    "  66% { transform: scale(1.012) translateY(-1px); }",
    "  100% { transform: scale(1) translateY(0); }",
    "}",
    ".ssg-brb-land-bounce {",
    "  animation: ssg-brb-land-bounce 240ms cubic-bezier(0.22, 1, 0.36, 1);",
    "}",
    `#${OVERLAY_ID} {`,
    "  position: fixed;",
    "  inset: 0;",
    "  z-index: 999999;",
    "  pointer-events: none;",
    "  overflow: hidden;",
    "  background: transparent;",
    "  opacity: 1;",
    "}",
    ".ssg-brb-drop-backdrop {",
    "  position: absolute;",
    "  inset: 0;",
    "  background: radial-gradient(circle at 50% 45%, rgba(220,38,38,0.92) 0%, rgba(153,27,27,0.96) 55%, rgba(69,10,10,0.98) 100%);",
    "  opacity: 1;",
    "  transition: opacity 520ms ease-out;",
    "}",
    `#${OVERLAY_ID}.is-revealing .ssg-brb-drop-backdrop {`,
    "  opacity: 0;",
    "}",
    ".ssg-brb-drop-actor {",
    "  position: fixed;",
    "  left: 0;",
    "  top: 0;",
    `  width: ${BEZEL_BASE_PX}px;`,
    `  height: ${BEZEL_BASE_PX}px;`,
    "  margin: 0;",
    "  border-radius: 50%;",
    "  box-sizing: border-box;",
    "  background: linear-gradient(135deg,#64748B 0%,#334155 35%,#1E293B 70%,#0F172A 100%);",
    "  border: 2px solid rgba(226,232,240,0.28);",
    "  display: flex;",
    "  align-items: center;",
    "  justify-content: center;",
    "  transform-origin: center center;",
    "  will-change: transform, box-shadow;",
    "  box-shadow: 0 0 0 0 rgba(0,0,0,0), inset 0 2px 6px rgba(255,255,255,0.14), inset 0 -4px 8px rgba(0,0,0,0.72);",
    "}",
    ".ssg-brb-drop-well {",
    "  width: 128px;",
    "  height: 128px;",
    "  border-radius: 50%;",
    "  background: #05070B;",
    "  box-shadow: inset 0 4px 10px rgba(0,0,0,0.95);",
    "  display: flex;",
    "  align-items: center;",
    "  justify-content: center;",
    "}",
    ".ssg-brb-drop-dome {",
    `  width: ${DOME_BASE_PX}px;`,
    `  height: ${DOME_BASE_PX}px;`,
    "  border-radius: 50%;",
    "  border: 1.5px solid rgba(254,202,202,0.3);",
    "  position: relative;",
    "  overflow: hidden;",
    "  background: radial-gradient(circle at 34% 30%,#F87171 0%,#DC2626 35%,#991B1B 80%,#5F1111 100%);",
    "  box-shadow: 0 5px 0 #450A0A, 0 8px 14px rgba(0,0,0,0.65), inset 0 -6px 12px rgba(69,10,10,0.72);",
    "}",
    ".ssg-brb-drop-dome::after {",
    '  content: "";',
    "  position: absolute;",
    "  top: 10px;",
    "  left: 19px;",
    "  width: 68px;",
    "  height: 34px;",
    "  border-radius: 50%;",
    "  transform: rotate(-18deg);",
    "  pointer-events: none;",
    "  background: linear-gradient(180deg,rgba(255,255,255,0.52) 0%,rgba(255,255,255,0) 100%);",
    "}",
].join("\n");

function injectDropStylesOnce() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = BRB_DROP_CSS;
    document.head.appendChild(style);
}

function nextFrame() {
    return new Promise((resolve) => requestAnimationFrame(() => resolve()));
}

function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

function prefersReducedMotion() {
    try {
        return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
    } catch (_) {
        return false;
    }
}

function buildOverlay() {
    const existing = document.getElementById(OVERLAY_ID);
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);

    const overlay = document.createElement("div");
    overlay.id = OVERLAY_ID;
    overlay.setAttribute("aria-hidden", "true");

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-brb-drop-backdrop";

    const actor = document.createElement("div");
    actor.className = "ssg-brb-drop-actor";

    const well = document.createElement("div");
    well.className = "ssg-brb-drop-well";

    const dome = document.createElement("div");
    dome.className = "ssg-brb-drop-dome";

    well.appendChild(dome);
    actor.appendChild(well);
    overlay.appendChild(backdrop);
    overlay.appendChild(actor);

    const vw = window.innerWidth || document.documentElement?.clientWidth || 1920;
    const vh = window.innerHeight || document.documentElement?.clientHeight || 1080;
    const diag = Math.hypot(vw, vh);
    const startScale = Math.max(22, Math.ceil(diag / DOME_BASE_PX) + 10);
    const startX = vw / 2 - BEZEL_BASE_PX / 2;
    const startY = vh / 2 - BEZEL_BASE_PX / 2;

    actor.style.transform = `translate3d(${startX}px, ${startY}px, 0) scale(${startScale})`;
    return { overlay, actor, vw, vh };
}

function closeOpenModals() {
    try {
        window.dispatchEvent(new CustomEvent("ssg:brb_close_docs_modal"));
    } catch (_) {}
    try {
        closeManualViewer();
    } catch (_) {}
    try {
        const docsBackdrop = document.querySelector(".ssg-docs-backdrop");
        if (docsBackdrop && docsBackdrop.parentNode) {
            docsBackdrop.parentNode.removeChild(docsBackdrop);
        }
    } catch (_) {}
}

function getActiveCanvasGraph(app) {
    return app?.canvas?.subgraph || app?.canvas?.graph || app?.graph || null;
}

function computeViewportCenterGraphPos(app, node) {
    const ds = app?.canvas?.ds;
    const canvasEl = app?.canvas?.canvas;
    if (!ds || !canvasEl) return [400, 300];
    const cRect = canvasEl.getBoundingClientRect();
    const scale = Math.max(0.05, Number(ds.scale || 1));
    const offsetX = Number(ds.offset?.[0] || 0);
    const offsetY = Number(ds.offset?.[1] || 0);
    const graphCenterX = cRect.width / 2 / scale - offsetX;
    const graphCenterY = cRect.height / 2 / scale - offsetY;
    const nodeW = Number(node?.size?.[0] || 220);
    const nodeH = Number(node?.size?.[1] || 220);
    return [
        Math.round(graphCenterX - nodeW / 2),
        Math.round(graphCenterY - nodeH / 2),
    ];
}

async function openFreshBlankWorkflowTab(app) {
    const emptyWorkflowData = {
        last_node_id: 0,
        last_link_id: 0,
        nodes: [],
        links: [],
        groups: [],
        config: {},
        extra: {},
        version: 0.4,
    };

    try {
        const wfStore = app?.extensionManager?.workflow;
        if (wfStore && typeof wfStore.createTemporary === "function") {
            const wf = await wfStore.createTemporary(undefined, emptyWorkflowData);
            if (wf && wfStore.activeWorkflow !== wf && typeof wfStore.openWorkflow === "function") {
                await wfStore.openWorkflow(wf);
            }
            return true;
        }
    } catch (err) {
        console.warn("[The Big Red Button] createTemporary fallback:", err);
    }

    try {
        const cmd = app?.extensionManager?.command;
        if (cmd && typeof cmd.execute === "function") {
            await cmd.execute("Comfy.NewBlankWorkflow");
            return true;
        }
    } catch (err) {
        console.warn("[The Big Red Button] NewBlankWorkflow command fallback:", err);
    }

    return false;
}

function spawnAndCenterBrbNode(app) {
    if (typeof LiteGraph === "undefined" || !app?.graph) return null;
    try {
        const ctor = LiteGraph.registered_node_types?.TheBigRedButton;
        if (ctor) ctor.skip_list = false;

        const node = LiteGraph.createNode("TheBigRedButton");
        if (!node) return null;

        node.pos = [400, 300];
        app.graph.add(node);
        node.setDirtyCanvas?.(true, true);

        if (app.canvas && typeof app.canvas.centerOnNode === "function") {
            app.canvas.centerOnNode(node);
        }
        app.canvas?.setDirty?.(true, true);
        return node;
    } catch (err) {
        console.warn("[The Big Red Button] Could not spawn BRB node:", err);
        return null;
    }
}

function computeTargetMetrics(app, node, vw, vh) {
    const fallback = {
        x: vw / 2 - BEZEL_BASE_PX / 2,
        y: vh / 2 - BEZEL_BASE_PX / 2,
        scale: 1,
    };
    if (!node) return fallback;

    const bezelEl = node._brbBezelEl || node._brbDomeEl;
    if (bezelEl && typeof bezelEl.getBoundingClientRect === "function") {
        const rect = bezelEl.getBoundingClientRect();
        if (rect.width > 8 && rect.height > 8) {
            const scale = Math.max(0.25, rect.width / BEZEL_BASE_PX);
            const cx = rect.left + rect.width / 2;
            const cy = rect.top + rect.height / 2;
            return {
                x: cx - BEZEL_BASE_PX / 2,
                y: cy - BEZEL_BASE_PX / 2,
                scale,
            };
        }
    }

    const ds = app?.canvas?.ds;
    const canvasEl = app?.canvas?.canvas;
    if (ds && canvasEl && Array.isArray(node.pos)) {
        const cRect = canvasEl.getBoundingClientRect();
        const scale = Math.max(0.25, Number(ds.scale || 1));
        const offsetX = Number(ds.offset?.[0] || 0);
        const offsetY = Number(ds.offset?.[1] || 0);
        const w = Number(node.size?.[0] || 220);
        const cx = cRect.left + (node.pos[0] + w / 2 + offsetX) * scale;
        const cy = cRect.top + (node.pos[1] + 92 + offsetY) * scale;
        return {
            x: cx - BEZEL_BASE_PX / 2,
            y: cy - BEZEL_BASE_PX / 2,
            scale,
        };
    }

    return fallback;
}

function spawnBrbNodeInCurrentCanvasCenter(app) {
    const activeGraph = getActiveCanvasGraph(app);
    if (typeof LiteGraph === "undefined" || !activeGraph) return null;
    try {
        const ctor = LiteGraph.registered_node_types?.TheBigRedButton;
        if (ctor) ctor.skip_list = false;

        const node = LiteGraph.createNode("TheBigRedButton");
        if (!node) return null;

        node.pos = computeViewportCenterGraphPos(app, node);
        activeGraph.add(node);
        node.setDirtyCanvas?.(true, true);
        app.canvas?.setDirty?.(true, true);
        return node;
    } catch (err) {
        console.warn("[The Big Red Button] Could not spawn BRB node in viewport center:", err);
        return null;
    }
}

function triggerLandingBounce(node) {
    const el = node?._brbBezelEl || node?._brbRootEl;
    if (!el) return;
    el.classList.remove("ssg-brb-land-bounce");
    void el.offsetWidth;
    el.classList.add("ssg-brb-land-bounce");
    setTimeout(() => el.classList.remove("ssg-brb-land-bounce"), 300);
}

async function _runBrbDropSequence({ app, playChime = null, isDispensaryDrop = false } = {}) {
    if (_sequenceRunning || typeof document === "undefined") return false;
    _sequenceRunning = true;

    let overlay = null;
    let safetyTimer = null;
    let hiddenNodeRoot = null;
    let prevNodeVisibility = "";
    let prevNodeOpacity = "";

    const revealNodeRoot = () => {
        if (!hiddenNodeRoot) return;
        hiddenNodeRoot.style.visibility = prevNodeVisibility;
        hiddenNodeRoot.style.opacity = prevNodeOpacity;
        hiddenNodeRoot = null;
    };

    const removeOverlay = () => {
        if (safetyTimer !== null) {
            clearTimeout(safetyTimer);
            safetyTimer = null;
        }
        if (overlay && overlay.parentNode) {
            overlay.parentNode.removeChild(overlay);
        }
        overlay = null;
    };

    try {
        injectDropStylesOnce();

        // Respect reduced motion preference: skip the zoom overlay.
        if (prefersReducedMotion()) {
            let node = null;
            if (isDispensaryDrop) {
                node = spawnBrbNodeInCurrentCanvasCenter(app);
            } else {
                closeOpenModals();
                await openFreshBlankWorkflowTab(app);
                await nextFrame();
                node = spawnAndCenterBrbNode(app);
            }
            triggerLandingBounce(node);
            if (typeof playChime === "function") playChime();
            return Boolean(node);
        }

        // Step A: Immediately flood the screen glossy BRB red.
        const built = buildOverlay();
        overlay = built.overlay;
        const { actor, vw, vh } = built;
        document.body.appendChild(overlay);

        safetyTimer = setTimeout(() => {
            removeOverlay();
        }, SAFETY_TIMEOUT_MS);

        // Let the browser paint the solid red glass frame first.
        await nextFrame();
        await nextFrame();

        // Step B: Work behind the curtain.
        let node = null;
        if (isDispensaryDrop) {
            node = spawnBrbNodeInCurrentCanvasCenter(app);
        } else {
            closeOpenModals();
            await openFreshBlankWorkflowTab(app);
            await nextFrame();
            await nextFrame();
            node = spawnAndCenterBrbNode(app);
        }
        await nextFrame();
        await nextFrame();
        await sleep(60);

        const nodeRoot = node?._brbRootEl || node?._brbBezelEl || null;
        if (nodeRoot && nodeRoot.style) {
            hiddenNodeRoot = nodeRoot;
            prevNodeVisibility = nodeRoot.style.visibility;
            prevNodeOpacity = nodeRoot.style.opacity;
            nodeRoot.style.visibility = "hidden";
            nodeRoot.style.opacity = "0";
        }

        const target = computeTargetMetrics(app, node, vw, vh);

        // Step C: Pull away from the monitor glass and land on the real node.
        void actor.offsetWidth;
        overlay.classList.add("is-revealing");
        actor.style.transition = `transform ${DROP_DURATION_MS}ms ${DROP_EASING}, box-shadow ${DROP_DURATION_MS}ms ${DROP_EASING}`;
        actor.style.boxShadow =
            "0 22px 46px rgba(0,0,0,0.72), 0 8px 18px rgba(0,0,0,0.58), inset 0 2px 6px rgba(255,255,255,0.14), inset 0 -4px 8px rgba(0,0,0,0.72)";
        actor.style.transform = `translate3d(${target.x}px, ${target.y}px, 0) scale(${target.scale})`;

        await sleep(DROP_DURATION_MS);

        // Step D: Remove overlay cleanly, reveal real node, trigger micro-bounce, and chime.
        revealNodeRoot();
        removeOverlay();
        triggerLandingBounce(node);
        if (typeof playChime === "function") {
            try { playChime(); } catch (_) {}
        }
        return Boolean(node);
    } catch (err) {
        console.warn("[The Big Red Button] Drop cinematic fallback:", err);
        return false;
    } finally {
        revealNodeRoot();
        removeOverlay();
        _sequenceRunning = false;
    }
}

/**
 * Pure CSS/DOM "Monitor Glass Drop" cinematic sequence triggered when
 * the user enters the BRB cipher unlock code.
 */
export async function runBrbUnlockSequence({ app, playChime = null } = {}) {
    return _runBrbDropSequence({ app, playChime, isDispensaryDrop: false });
}

/**
 * Opt-in "Monitor Glass Drop" sequence when grabbing The Big Red Button
 * from the node dispensary onto the current canvas.
 */
export async function runBrbDispensaryDropSequence({ app, playChime = null } = {}) {
    return _runBrbDropSequence({ app, playChime, isDispensaryDrop: true });
}
