// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_copycat.js
// Status: Nodes 2.0 & Classic Dual Compatibility, Decoupled Chassis Face, Interactive 7-Slot Regional Routing Deck, Static 3-Row Math-Bound Grid, Live Hardware Diagnostic Scanner, and Multi-Channel Highway Synchronization.
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
  AW_BLUE,
  AW_EMERALD,
  AW_BORDER,
  AW_TEXT_MUTED,
  suppressDomManifest,
  configureStandardChassis,
  createStandardChassis,
  createStackBankCockpit,
  attachInlineNumericEditor,
  sniffUpstreamModel,
  isNodeHardBypassed,
  clearHardBypassState,
  applyHardBypassVisualState,
  CHASSIS_WIDTH_STANDARD
} from "./ssg_module_ui.js";
import { getTaxonomySpec, ensureModelMatrixLoaded, SSGBusEngine, sniffModelArchitecture, SSG_TAXONOMY_CACHE, getSocketNodeForChannel, sniffPhysicalModelWireThroughRouter, isCanvasHydrating } from "./ssg_bus.js";

(function () {
  "use strict";

  const AW_FAULT_RED = "#FF3333";
  const SSG_COLOR_CYAN = "#00E5FF";
  const SUBFOLDER_PATH = "ssg_suite/copycat/raw";
  const TARGET_NODE_WIDTH = 380;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function resolveNodeBusLane(n) {
    if (!n) return null;
    const rawLane = n.properties?.bus_lane ?? n.lane;
    if (rawLane !== undefined && rawLane !== null && Number.isFinite(Number(rawLane))) {
      return Number(rawLane);
    }
    const ts = n.properties?.target_socket || n.widgets?.find(w => w.name === "target_socket")?.value;
    if (ts && ts !== "None" && ts !== "No Sockets Available" && ts !== "Unbound") {
      const sock = getSocketNodeForChannel(ts, n);
      if (sock?.properties?.bus_lane !== undefined && Number.isFinite(Number(sock.properties.bus_lane))) {
        return Number(sock.properties.bus_lane);
      }
    }
    return null;
  }

  function hasActiveSSGWorkflowForCopycat(node, signal = null) {
    if (!node) return false;
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const hasSocketName = Boolean(targetSocket && targetSocket !== "None" && targetSocket !== "No Sockets Available" && targetSocket !== "Unbound");
    const socketNode = hasSocketName ? getSocketNodeForChannel(targetSocket, node) : null;
    const sig = signal || SSGBusEngine.getHighwaySignal(node);
    const isBound = Boolean((sig && sig.is_bound && !sig.is_dormant) || (socketNode && !socketNode._isDormant && socketNode.mode !== 4 && !socketNode.properties?.bypass));
    if (!isBound) return false;

    const lane = (socketNode?.properties?.bus_lane !== undefined)
      ? Number(socketNode.properties.bus_lane)
      : (sig?.lane !== undefined && sig?.lane !== null ? Number(sig.lane) : null);
    if (lane === null || !Number.isFinite(lane) || lane <= 0) return false;

    const nodes = node.graph?._nodes || app?.graph?._nodes || [];
    for (const n of nodes) {
      if (!n) continue;
      if (n.type !== "SSGLipService" && n.comfyClass !== "SSGLipService") continue;
      if (n.mode === 4 || Boolean(n.properties?.bypassed) || isNodeHardBypassed(n)) continue;
      const lipLane = resolveNodeBusLane(n);
      if (lipLane === null || lipLane === lane) {
        return true;
      }
    }
    return false;
  }

  function showCopycatModeToast(message) {
    try {
      const existing = document.getElementById("ssg-copycat-mode-toast");
      if (existing) existing.remove();
      const toast = document.createElement("div");
      toast.id = "ssg-copycat-mode-toast";
      toast.textContent = message;
      toast.style.cssText = [
        "position:fixed",
        "bottom:24px",
        "left:50%",
        "transform:translateX(-50%)",
        "z-index:10050",
        "background:rgba(15,23,42,0.96)",
        "color:#F59E0B",
        "border:1px solid rgba(245,158,11,0.55)",
        "border-radius:6px",
        "padding:8px 14px",
        "font-size:12px",
        "font-family:monospace",
        "box-shadow:0 4px 16px rgba(0,0,0,0.45)",
        "pointer-events:none"
      ].join(";");
      document.body.appendChild(toast);
      window.setTimeout(() => { try { toast.remove(); } catch (_) {} }, 3200);
    } catch (_) {
      console.warn("[SSG Copycat]", message);
    }
  }

  let _stylesInjected = false;
  function injectCopycatStyles() {
    if (_stylesInjected) return;
    _stylesInjected = true;

    const style = document.createElement("style");
    style.id = "ssg-copycat-deck-styles";
    style.textContent = `
      .ssg-copycat-studio-stage {
        display: flex !important;
        flex-direction: column !important;
        gap: 10px !important;
        padding: 12px 16px !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        height: 100% !important;
        box-sizing: border-box !important;
        width: 100% !important;
      }
      .ssg-copycat-node-grid {
        display: grid !important;
        grid-template-columns: repeat(3, 1fr) !important;
        gap: 8px !important;
        padding: 10px 10px 14px 10px !important;
        background: transparent !important;
        height: 385px !important;
        min-height: 385px !important;
        max-height: 385px !important;
        box-sizing: border-box !important;
        width: 100% !important;
      }
      .ssg-copycat-node-tile {
        width: 100% !important;
        aspect-ratio: 1 / 1 !important; /* Force 1:1 squares for slots 1-6 */
        background: #0A0D13 !important;
        border: 1px solid #242E3D !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        position: relative !important;
        color: #64748B !important;
        font-family: monospace !important;
        font-size: 10px !important;
        font-weight: 700 !important;
        overflow: hidden !important;
        border-radius: 4px !important;
      }
      .ssg-copycat-node-tile.global {
        grid-column: span 3 !important; /* Force global to span full width */
        aspect-ratio: unset !important;
        height: 115px !important; /* Hardcode height to match the calculated width of 1:1 squares */
      }
      .ssg-copycat-node-tile.armed {
        border-color: ${SSG_COLOR_CYAN} !important;
        color: ${SSG_COLOR_CYAN} !important;
      }
      .ssg-copycat-node-tile.armed.slot-non-zero {
        border-color: ${AW_EMERALD} !important;
        color: ${AW_EMERALD} !important;
      }
      .ssg-copycat-node-tile img {
        width: 100% !important;
        height: 100% !important;
        display: block !important;
        object-fit: contain !important; /* Fits long side, pads short side */
        opacity: 0.85 !important;
      }
      .ssg-copycat-node-tile .badge {
        position: absolute !important;
        bottom: 2px !important;
        right: 2px !important;
        background: rgba(10, 13, 19, 0.85) !important;
        padding: 1px 4px !important;
        border-radius: 2px !important;
        font-size: 9px !important;
      }
      .ssg-copycat-grid-deck {
        display: grid !important;
        grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
        gap: 8px !important;
        width: 100% !important;
        box-sizing: border-box !important;
      }
      @media (max-width: 1100px) {
        .ssg-copycat-grid-deck {
          grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)) !important;
        }
      }
      .ssg-copycat-box-card {
        background: #101419 !important;
        border: 1px solid #1E293B !important;
        border-radius: 6px !important;
        padding: 8px !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 6px !important;
        box-sizing: border-box !important;
        position: relative !important;
        min-width: 0 !important;
        overflow: hidden !important;
      }
      .ssg-copycat-box-card.global {
        border-color: rgba(0, 229, 255, 0.45) !important;
        background: #0E1520 !important;
      }
      .ssg-copycat-box-header {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        font-family: monospace !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        border-bottom: 1px solid #1B2430 !important;
        padding-bottom: 4px !important;
        min-width: 0 !important;
      }
      .ssg-copycat-box-title {
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        white-space: nowrap !important;
        flex: 1 !important;
      }
      .ssg-copycat-dropzone-compact {
        width: 100% !important;
        height: 115px !important;
        background: #05070A !important;
        border: 1px dashed #242E3D !important;
        border-radius: 4px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        overflow: hidden !important;
        position: relative !important;
        transition: border-color 0.15s ease !important;
        box-sizing: border-box !important;
      }
      .ssg-copycat-dropzone-compact:hover {
        border-color: ${SSG_COLOR_CYAN} !important;
      }
      .ssg-copycat-thumb-compact {
        width: 100% !important;
        height: 100% !important;
        object-fit: contain !important;
        background-color: #030507 !important;
        display: block !important;
      }
      .ssg-copycat-zoom-btn {
        position: absolute !important;
        top: 4px !important;
        right: 4px !important;
        background: rgba(10, 15, 22, 0.85) !important;
        border: 1px solid #1E293B !important;
        color: ${SSG_COLOR_CYAN} !important;
        border-radius: 3px !important;
        font-size: 10px !important;
        padding: 1px 5px !important;
        cursor: pointer !important;
        opacity: 0.85 !important;
        transition: opacity 0.15s, border-color 0.15s !important;
        z-index: 5 !important;
      }
      .ssg-copycat-zoom-btn:hover {
        opacity: 1 !important;
        border-color: ${SSG_COLOR_CYAN} !important;
      }
      .ssg-copycat-clear-btn {
        background: transparent !important;
        border: 1px solid #334155 !important;
        color: #94A3B8 !important;
        border-radius: 3px !important;
        font-size: 11px !important;
        line-height: 1 !important;
        padding: 1px 5px !important;
        cursor: pointer !important;
        margin-right: 4px !important;
        transition: color 0.12s ease, border-color 0.12s ease, background 0.12s ease !important;
      }
      .ssg-copycat-clear-btn:hover {
        color: ${AW_FAULT_RED} !important;
        border-color: ${AW_FAULT_RED} !important;
        background: rgba(255, 51, 51, 0.12) !important;
      }
      .ssg-copycat-row-compact {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 4px !important;
        font-size: 10px !important;
        min-width: 0 !important;
      }
      .ssg-copycat-row-compact label {
        color: #94A3B8 !important;
        font-weight: 600 !important;
        flex-shrink: 0 !important;
      }
      .ssg-copycat-control-locked {
        opacity: 0.42 !important;
        cursor: not-allowed !important;
      }
      .ssg-copycat-control-locked input,
      .ssg-copycat-control-locked select {
        cursor: not-allowed !important;
        filter: grayscale(0.85) !important;
      }
      .ssg-copycat-lock-pill {
        font-family: monospace !important;
        font-size: 9px !important;
        color: #94A3B8 !important;
        background: rgba(148, 163, 184, 0.12) !important;
        border: 1px solid #334155 !important;
        border-radius: 3px !important;
        padding: 1px 4px !important;
        white-space: nowrap !important;
      }
      .ssg-copycat-select-constrained {
        max-width: 100% !important;
        width: 100% !important;
        padding: 2px 4px !important;
        font-size: 10px !important;
        box-sizing: border-box !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        white-space: nowrap !important;
      }
      .ssg-copycat-lightbox {
        position: fixed !important;
        inset: 0 !important;
        background: rgba(4, 6, 8, 0.94) !important;
        backdrop-filter: blur(10px) !important;
        z-index: 100210 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 72px 16px 16px 16px !important;
        box-sizing: border-box !important;
        cursor: zoom-out !important;
      }
      .ssg-copycat-lightbox img {
        max-width: 90vw !important;
        max-height: calc(100vh - 96px) !important;
        border-radius: 6px !important;
        border: 1px solid rgba(0, 229, 255, 0.4) !important;
        box-shadow: 0 0 32px rgba(0, 229, 255, 0.25) !important;
        object-fit: contain !important;
      }
    `;
    document.head.appendChild(style);
  }

  function buildStandardViewUrl(filename) {
    if (!filename) return "";
    const clean = filename.replace(/\\/g, "/").split("/").pop();
    return api.apiURL(`/view?filename=${encodeURIComponent(clean)}&type=input&subfolder=${encodeURIComponent(SUBFOLDER_PATH)}`);
  }

  function getEmptySlotConfig(slotIdx) {
    return {
      enabled: slotIdx === 0,
      mode: slotIdx === 0 ? "Full Frame" : "Face",
      weight: 1.0,
      start_step: 0.0,
      end_step: 0.75,
      isolate_bg: false,
      source_type: "local",
      filename: "",
      image_path: "",
      image_thumb: "",
      loaded_file: ""
    };
  }

  function getEmptyBankConfig() {
    const slots = {};
    for (let i = 0; i < 7; i++) {
      slots[String(i)] = getEmptySlotConfig(i);
    }
    return {
      name: "Default Profile",
      has_data: false,
      arch_override: "AUTO",
      active_mode: "Mode B (Turnaround)",
      fusion_strategy: "Weighted Concatenation",
      slots: slots
    };
  }

  function sniffPhysicalModelWire(node) {
    const res = sniffPhysicalModelWireThroughRouter(node, app);
    return res?.family_key || null;
  }

  function resolveSlotFromNode(node, idx) {
    if (!node || !node.properties) return null;
    const sKey = String(idx);
    const bKey = node.properties.active_slot || "A";
    const bank = node.properties.slots?.[bKey];
    if (bank && bank.slots && bank.slots[sKey]) {
      return bank.slots[sKey];
    }
    if (node.properties.slots && node.properties.slots[sKey]) {
      return node.properties.slots[sKey];
    }
    return null;
  }

  function openFullImageLightbox(src) {
    if (!src) return;
    const box = document.createElement("div");
    box.className = "ssg-copycat-lightbox";
    const img = document.createElement("img");
    img.src = src;
    box.appendChild(img);
    let onEscKey = null;
    const closeLightbox = () => {
      if (onEscKey) {
        window.removeEventListener("keydown", onEscKey, true);
        onEscKey = null;
      }
      if (box.parentNode) box.parentNode.removeChild(box);
    };
    onEscKey = (e) => {
      if (e.key === "Escape") {
        if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
        e.preventDefault();
        e.stopPropagation();
        e.stopImmediatePropagation();
        closeLightbox();
      }
    };
    window.addEventListener("keydown", onEscKey, true);
    box.addEventListener("pointerdown", (e) => e.stopPropagation());
    box.addEventListener("click", (e) => {
      e.stopPropagation();
      closeLightbox();
    });
    document.body.appendChild(box);
  }

  app.registerExtension({
    name: "SSG.Copycat",
    async beforeRegisterNodeDef(nodeType, nodeData) {
      if (nodeData.name !== "SSGCopycat") return;

      injectCopycatStyles();

      const onNodeCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        if (onNodeCreated) onNodeCreated.apply(this, arguments);

        const node = this;
        node.properties = node.properties || {};
        node.properties.target_socket = node.properties.target_socket || "None";
        node.properties.active_slot = node.properties.active_slot || "A";
        node.properties.bypassed = Boolean(node.properties.bypassed);
        node.properties.slots = node.properties.slots || {
          "A": getEmptyBankConfig(),
          "B": getEmptyBankConfig(),
          "C": getEmptyBankConfig(),
          "D": getEmptyBankConfig(),
          "E": getEmptyBankConfig()
        };

        node._previewImgs = {};
        node._lastBackendStatus = null;
        node._preflightScan = null;
        node._preflightScanFamily = null;
        node._preflightScanPending = null;

        suppressDomManifest(node, ["deck_config", "bypass"]);

        configureStandardChassis(
          node,
          {
            id: "ssg_copycat_settings_btn",
            label: "⚙ Advanced Settings",
            onClick: () => { node.openCopycatModal(); }
          },
          TARGET_NODE_WIDTH
        );

        // ── Position 3 Unified Telemetry Banner ──
        if (!node._ssgCopycatBannerWidget) {
          const statusBanner = document.createElement("div");
          statusBanner.className = "ssg-copycat-status-banner";
          statusBanner.style.cssText = "display: flex; align-items: center; justify-content: center; width: 100%; height: 26px; min-height: 26px; max-height: 26px; flex: 0 0 26px; padding: 0 8px; border-radius: 4px; font-family: monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.4px; box-sizing: border-box; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; user-select: none; border: 1px solid rgba(0, 229, 255, 0.45); background: #0A0D13; color: #00E5FF;";
          statusBanner.textContent = "DETECTING MODEL...";

          const bannerW = node.addDOMWidget("ssg_copycat_status_banner", "custom", statusBanner, {
            serialize: false,
            hideOnZoom: false
          });
          if (bannerW) {
            bannerW.computeSize = (width) => [width || TARGET_NODE_WIDTH, 38];
            node._ssgCopycatBannerWidget = bannerW;
          }
          node._statusBanner = statusBanner;
        }

        // Core Layout Sizing Math (Bypasses DOM Rendering Completely)
        node.computeDeckHeight = () => {
          return 385;
        };

        node.recalculateSize = function () {
          const widgetH = node.computeDeckHeight();
          const totalH = 34 + 28 + 38 + widgetH + 34; // standard chassis math
          node.size = [TARGET_NODE_WIDTH, totalH];
          if (typeof node.setSize === "function") {
            node.setSize([TARGET_NODE_WIDTH, totalH]);
          }
          if (node.setDirtyCanvas) node.setDirtyCanvas(true, true);
        };

        node.computeSize = function () {
          const widgetH = this.computeDeckHeight ? this.computeDeckHeight() : 385;
          const totalH = 34 + 28 + 38 + widgetH + 34;
          return [TARGET_NODE_WIDTH, totalH];
        };

        node.isBypassed = function () {
          return Boolean(this.properties?.bypassed) || isNodeHardBypassed(this);
        };

        node.setBypassed = function (val) {
          const next = Boolean(val);
          this.properties = this.properties || {};
          this.properties.bypassed = next;
          if (!next) {
            clearHardBypassState(this);
          }
          this.onEngineSync();
          if (typeof window.SSG_updateHUDState === "function") {
            window.SSG_updateHUDState(app);
          }
          if (this.setDirtyCanvas) this.setDirtyCanvas(true, true);
        };

        node.getHUDModeBadge = function () {
          const isBypassed = node.isBypassed();
          const activeBankKey = node.properties.active_slot || "A";
          const currentBankData = node.getActiveBankData();
          const inSSGWorkflow = hasActiveSSGWorkflowForCopycat(node);
          const isModeB = !inSSGWorkflow || currentBankData.active_mode === "Mode B (Turnaround)";

          return [
            {
              type: "toggle",
              text: isBypassed ? "BYPASS" : "ACTIVE",
              color: isBypassed ? "#F59E0B" : AW_EMERALD,
              bgColor: isBypassed ? "rgba(245, 158, 11, 0.15)" : "rgba(0, 255, 102, 0.15)",
              title: isBypassed ? "Copycat Bypassed (Click to activate)" : "Copycat Active (Click to bypass)",
              onToggle: () => {
                node.setBypassed(!node.isBypassed());
              }
            },
            {
              type: "toggle",
              text: isModeB ? "MODE B" : "MODE A",
              color: inSSGWorkflow ? SSG_COLOR_CYAN : AW_TEXT_MUTED,
              bgColor: inSSGWorkflow ? "rgba(0, 229, 255, 0.15)" : "rgba(100, 116, 139, 0.18)",
              title: inSSGWorkflow
                ? "Execution Mode (A: Regional | B: Turnaround)"
                : "Mode A locked: requires an SSG workflow with an active Lip Service node on the same bus lane",
              onToggle: () => {
                if (!hasActiveSSGWorkflowForCopycat(node)) {
                  currentBankData.active_mode = "Mode B (Turnaround)";
                  const modeW = node.widgets?.find(w => w.name === "execution_mode");
                  if (modeW) {
                    if (typeof modeW.setValue === "function") {
                      modeW.setValue("Mode B (Turnaround)", { node, canvas: app.canvas });
                    } else {
                      modeW.value = "Mode B (Turnaround)";
                    }
                  }
                  node.onEngineSync();
                  showCopycatModeToast("Mode A requires an SSG workflow with an active Lip Service node on the same lane.");
                  return;
                }
                const nextMode = isModeB ? "Mode A (Regional)" : "Mode B (Turnaround)";
                currentBankData.active_mode = nextMode;
                const modeW = node.widgets?.find(w => w.name === "execution_mode");
                if (modeW) {
                  if (typeof modeW.setValue === "function") {
                    modeW.setValue(nextMode, { node, canvas: app.canvas });
                  } else {
                    modeW.value = nextMode;
                  }
                }
                node.onEngineSync();
              }
            },
            {
              type: "cycle",
              text: activeBankKey,
              color: SSG_COLOR_CYAN,
              bgColor: "rgba(0, 229, 255, 0.15)",
              title: `Stack Bank [${activeBankKey}] (Click to cycle A - E)`,
              onCycle: () => {
                const banks = ["A", "B", "C", "D", "E"];
                const nextIdx = (banks.indexOf(activeBankKey) + 1) % banks.length;
                node.switchBank(banks[nextIdx]);
              }
            }
          ];
        };

        // Build the DOM Grid Widget for the node face (7 Slots exactly)
        const faceGrid = document.createElement("div");
        faceGrid.className = "ssg-copycat-node-grid";
        node._faceGridTiles = [];

        for (let i = 0; i < 7; i++) {
          const tile = document.createElement("div");
          tile.className = "ssg-copycat-node-tile";
          if (i === 0) {
            tile.classList.add("global"); // Apply widescreen row span to Slot 0
          }
          tile.dataset.slot = i;
          faceGrid.appendChild(tile);
          node._faceGridTiles.push(tile);
        }

        const gridW = node.addDOMWidget("ssg_copycat_face_grid", "SSG Copycat Grid", faceGrid, {
          serialize: false,
          hideOnZoom: false,
          getMinHeight: () => 385 // Hardcoded deterministic height for Classic Mode
        });
        if (gridW) {
          gridW.computeSize = (width) => [width || TARGET_NODE_WIDTH, 385];
        }

        // Ensure target_socket widget changes re-sync Copycat immediately
        node._hookTargetSocketWidget = () => {
          const sockW = node.widgets?.find(w => w.name === "target_socket");
          if (sockW && !sockW._ssgCopycatTargetHooked) {
            const origSockCb = sockW.callback;
            sockW.callback = function (val) {
              if (origSockCb) origSockCb.apply(this, arguments);
              node.properties = node.properties || {};
              node.properties.target_socket = val;
              node.onEngineSync();
            };
            sockW._ssgCopycatTargetHooked = true;
          }
        };

        // Ensure Widgets are Ordered Correctly to Prevent Bounds Overlap
        node.reorderWidgets = () => {
          if (!Array.isArray(node.widgets)) return;
          node._hookTargetSocketWidget?.();
          const sockW = node.widgets.find(w => w.name === "target_socket");
          const btnW = node.widgets.find(w => w.name === "ssg_copycat_settings_btn" || w.ssg_id === "ssg_copycat_settings_btn");
          const bannerW = node.widgets.find(w => w.name === "ssg_copycat_status_banner");
          const gridW = node.widgets.find(w => w.name === "ssg_copycat_face_grid");
          const coreSet = new Set([sockW, btnW, bannerW, gridW]);
          const hiddenWidgets = node.widgets.filter(w => !coreSet.has(w));
          node.widgets = [sockW, btnW, bannerW, gridW, ...hiddenWidgets].filter(Boolean);
        };

        // Dynamic UI updater
        node.updateFaceGrid = function () {
          if (!this._faceGridTiles) return;
          const bankData = typeof this.getActiveBankData === "function" ? this.getActiveBankData() : null;
          const isModeA = (bankData?.active_mode || "Mode B (Turnaround)") !== "Mode B (Turnaround)";
          const LS_LETTERS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };

          for (let i = 0; i < 7; i++) {
            const tile = this._faceGridTiles[i];
            const slot = resolveSlotFromNode(this, i);
            const fname = slot?.filename || (slot?.image_path ? slot.image_path.replace(/\\/g, "/").split("/").pop() : "");

            const hasImage = Boolean(fname);
            const isArmed = Boolean(slot && slot.enabled && fname);
            const isCheckedRegional = Boolean(isModeA && i >= 1 && i <= 6 && slot && slot.enabled);
            const label = i === 0 ? "G" : String(i);

            if (hasImage) {
              if (isArmed) {
                tile.classList.add("armed");
                if (i !== 0) tile.classList.add("slot-non-zero");
              } else {
                tile.classList.remove("armed", "slot-non-zero");
              }

              const targetUrl = buildStandardViewUrl(fname);

              let img = tile.querySelector("img");
              if (!img) {
                tile.innerHTML = ""; // Clear the text fallback

                img = document.createElement("img");
                const badge = document.createElement("div");
                badge.className = "badge";

                tile.appendChild(img);
                tile.appendChild(badge);
              }

              const badge = tile.querySelector(".badge");
              if (badge) {
                badge.style.color = isArmed ? (i === 0 ? SSG_COLOR_CYAN : AW_EMERALD) : "#64748B";
                badge.textContent = label;
              }

              // Apply URL safely without looping
              if (img.getAttribute("data-fname") !== fname) {
                img.setAttribute("data-fname", fname);
                img.src = targetUrl;
              }

              img.style.opacity = isArmed ? "0.85" : "0.25";

            } else {
              tile.classList.remove("armed", "slot-non-zero");
              tile.innerHTML = "";
              tile.textContent = label;
            }

            const existingLsBadge = tile.querySelector(".ssg-ls-link-badge");
            if (isCheckedRegional) {
              const lsLetter = LS_LETTERS[i];
              const lsBadge = existingLsBadge || document.createElement("div");
              lsBadge.className = "ssg-ls-link-badge";
              lsBadge.textContent = `LS${lsLetter}`;
              lsBadge.title = `Lip Service Box ${lsLetter}`;
              lsBadge.style.cssText = "position:absolute;top:2px;right:2px;background:rgba(7,11,18,0.92);border:1px solid #00E5FF;color:#00E5FF;border-radius:2px;padding:0 3px;font-size:8px;font-weight:800;line-height:11px;z-index:4;";
              if (!existingLsBadge) tile.appendChild(lsBadge);
            } else if (existingLsBadge) {
              existingLsBadge.remove();
            }
          }
        };

        node._busUnsub = SSGBusEngine.subscribeToBus(node, (signal, detail) => {
          const src = detail?.source;
          if (src && src !== "model_loader" && src !== "highway" && src !== "initial_subscription" && src !== "canvas_hydrated") {
            return;
          }
          node.onEngineSync(signal);
        });

        node._onBackendCopycatStatus = (e) => {
          const d = e?.detail;
          if (!d) return;
          if (d.node_id && String(d.node_id) !== String(node.id)) return;
          node._lastBackendStatus = d;
          if (d.family_key) {
            node.upstreamFamily = d.family_key;
          }
          node.onEngineSync();
        };
        api.addEventListener("ssg_copycat_status", node._onBackendCopycatStatus);

        ensureModelMatrixLoaded().then(() => {
          if (isCanvasHydrating(node)) return;
          node.onEngineSync();
        });
        node._ssgFactoryReset = () => {
          const bankData = node.getActiveBankData?.();
          if (bankData) {
            Object.assign(bankData, getEmptyBankConfig());
            const modeW = node.widgets?.find(w => w.name === "execution_mode");
            if (modeW && bankData.active_mode) {
              if (typeof modeW.setValue === "function") {
                try { modeW.setValue(bankData.active_mode, { node, canvas: app.canvas }); } catch (_) { modeW.value = bankData.active_mode; }
              } else {
                modeW.value = bankData.active_mode;
              }
            }
          }
          node._lastBackendStatus = null;
          node.onEngineSync?.();
          node.updateFaceGrid?.();
          node.setDirtyCanvas?.(true, true);
        };
        node._ssgMatrixReset = async () => {
          node.onEngineSync?.();
          node.updateFaceGrid?.();
          node.setDirtyCanvas?.(true, true);
        };
        node.reorderWidgets();
        if (!isCanvasHydrating(node)) {
          node.onEngineSync();
          node.recalculateSize();
        }
      };

      const origOnConnectionsChange = nodeType.prototype.onConnectionsChange;
      nodeType.prototype.onConnectionsChange = function () {
        if (origOnConnectionsChange) origOnConnectionsChange.apply(this, arguments);
        if (this.updateStatusBanner) this.updateStatusBanner();
      };

      const origOnSerialize = nodeType.prototype.onSerialize;
      nodeType.prototype.onSerialize = function (o) {
        if (origOnSerialize) origOnSerialize.apply(this, arguments);
        o.properties = o.properties || {};
        o.properties.bypassed = Boolean(this.properties?.bypassed);
      };

      const origOnConfigure = nodeType.prototype.onConfigure;
      nodeType.prototype.onConfigure = function () {
        if (origOnConfigure) origOnConfigure.apply(this, arguments);
        const deckW = this.widgets?.find(w => w.name === "deck_config");
        let parsedDeckCfg = null;
        if (deckW && typeof deckW.value === "string") {
          try {
            const parsed = JSON.parse(deckW.value);
            if (parsed && typeof parsed === "object") {
              parsedDeckCfg = parsed;
              if (this.properties?.bypassed === undefined && typeof parsed.bypassed === "boolean") {
                this.properties.bypassed = parsed.bypassed;
              }
            }
          } catch (_) {}
        }
        this.properties.bypassed = Boolean(this.properties?.bypassed);
        const activeBankKey = this.properties.active_slot || "A";
        const savedSlotMode = this.properties?.slots?.[activeBankKey]?.active_mode;
        const modeW = this.widgets?.find(w => w.name === "execution_mode");
        const bankData = typeof this.getActiveBankData === "function" ? this.getActiveBankData() : null;
        const restoredMode = (
          savedSlotMode
          || parsedDeckCfg?.slots?.[activeBankKey]?.active_mode
          || parsedDeckCfg?.execution_mode
          || modeW?.value
          || "Mode B (Turnaround)"
        );
        if (bankData && restoredMode) {
          bankData.active_mode = restoredMode;
        }
        if (modeW && restoredMode) {
          if (typeof modeW.setValue === "function") {
            modeW.setValue(restoredMode, { node: this, canvas: app.canvas });
          } else {
            modeW.value = restoredMode;
          }
        }
        if (this.reorderWidgets) this.reorderWidgets();
        if (!isCanvasHydrating(this)) {
          this.preloadActiveImages();
          if (this.onEngineSync) this.onEngineSync();
          if (this.recalculateSize) this.recalculateSize();
        }
      };

      const onRemoved = nodeType.prototype.onRemoved;
      nodeType.prototype.onRemoved = function () {
        if (typeof this._busUnsub === "function") {
          this._busUnsub();
          this._busUnsub = null;
        }
        if (this._onBackendCopycatStatus) {
          api.removeEventListener("ssg_copycat_status", this._onBackendCopycatStatus);
          this._onBackendCopycatStatus = null;
        }
        this._refreshOpenCopycatModal = null;
        if (onRemoved) onRemoved.apply(this, arguments);
      };
      nodeType.prototype.getActiveBankData = function () {
        const node = this;
        const bKey = node.properties.active_slot || "A";
        node.properties.slots = node.properties.slots || {};
        if (!node.properties.slots[bKey]) {
          node.properties.slots[bKey] = getEmptyBankConfig();
        }
        return node.properties.slots[bKey];
      };

      nodeType.prototype.switchBank = function (targetBankKey) {
        const node = this;
        node.properties.active_slot = targetBankKey;
        const bankData = node.getActiveBankData();

        const modeW = node.widgets?.find(w => w.name === "execution_mode");
        if (modeW && bankData.active_mode) {
          modeW.value = bankData.active_mode;
        }

        node.onEngineSync();
        if (typeof window.SSG_updateHUDState === "function") {
          window.SSG_updateHUDState(app);
        }
      };

      nodeType.prototype.preloadActiveImages = function () {
        if (this.updateFaceGrid) this.updateFaceGrid();
      };

      nodeType.prototype.onEngineSync = function (signal = null) {
        const node = this;
        if (typeof node._hookTargetSocketWidget === "function") {
          node._hookTargetSocketWidget();
        }
        const prevFamily = String(node.upstreamFamily || "").trim().toLowerCase();
        const targetSocket = node.properties?.target_socket || (node.widgets?.find(w => w.name === "target_socket")?.value);
        const sig = signal || SSGBusEngine.getHighwaySignal(node);
        const bankData = node.getActiveBankData();
        const manualOverride = (bankData.arch_override || node.properties.arch_override || "AUTO").trim();

        if (manualOverride && manualOverride.toUpperCase() !== "AUTO") {
          node.upstreamFamily = manualOverride.toLowerCase();
        } else if (sig && sig.is_bound && !sig.is_dormant && sig.model_state && sig.family_key && sig.family_key !== "UNKNOWN") {
          node.upstreamFamily = sig.family_key;
        } else {
          const wireFamily = sniffPhysicalModelWire(node);
          if (wireFamily) {
            node.upstreamFamily = wireFamily;
          } else if (sig && sig.is_bound && sig.family_key && sig.family_key !== "UNKNOWN") {
            node.upstreamFamily = sig.family_key;
          } else {
            const sniffResult = sniffUpstreamModel(node, targetSocket);
            node.upstreamFamily = (sniffResult && typeof sniffResult === "object")
              ? (sniffResult.family_key || "sdxl_base")
              : (sniffResult || "sdxl_base");
          }
        }

        const nextFamily = String(node.upstreamFamily || "sdxl_base").trim().toLowerCase();
        const familyChanged = prevFamily !== nextFamily;
        if (node._lastBackendStatus) {
          const backendFam = String(node._lastBackendStatus.family_key || "").trim().toLowerCase();
          if (backendFam && backendFam !== nextFamily) {
            node._lastBackendStatus = null;
          }
        }
        if (familyChanged && node._preflightScanFamily && node._preflightScanFamily !== nextFamily) {
          node._preflightScan = null;
          node._preflightScanFamily = null;
        }

        if (bankData && bankData.slots) {
          for (const s of Object.values(bankData.slots)) {
            if (s && (s.filename || s.image_path)) {
              const fname = s.filename || s.image_path.replace(/\\/g, "/").split("/").pop();
              s.filename = fname;
              s.image_thumb = buildStandardViewUrl(fname);
            }
          }
        }

        const socketNode = (targetSocket && targetSocket !== "None" && targetSocket !== "Unbound")
          ? getSocketNodeForChannel(targetSocket)
          : null;
        const resolvedLane = (socketNode?.properties?.bus_lane !== undefined)
          ? socketNode.properties.bus_lane
          : (sig?.is_bound && sig?.lane !== undefined ? sig.lane : 1);

        const inSSGWorkflow = hasActiveSSGWorkflowForCopycat(node, sig);
        node._ssgWorkflowActive = inSSGWorkflow;
        if (!inSSGWorkflow && bankData.active_mode !== "Mode B (Turnaround)") {
          bankData.active_mode = "Mode B (Turnaround)";
          const modeW = node.widgets?.find(w => w.name === "execution_mode");
          if (modeW) {
            if (typeof modeW.setValue === "function") {
              modeW.setValue("Mode B (Turnaround)", { node, canvas: app.canvas });
            } else {
              modeW.value = "Mode B (Turnaround)";
            }
          }
        }

        const activeExecutionMode = inSSGWorkflow
          ? (bankData.active_mode || "Mode B (Turnaround)")
          : "Mode B (Turnaround)";
        const deckWidget = node.widgets?.find(w => w.name === "deck_config");
        if (deckWidget) {
          deckWidget.value = JSON.stringify({
            bus_lane: resolvedLane,
            active_slot: node.properties.active_slot || "A",
            execution_mode: activeExecutionMode,
            bypassed: Boolean(node.properties.bypassed),
            arch_override: manualOverride,
            upstream_family: node.upstreamFamily,
            slots: node.properties.slots
          });
        }

        // Publish live Copycat state to window.SSG_BUS so upstream Lip Service sees it pre-execution
        const busSpec = getTaxonomySpec(nextFamily) || sig?.spec || {};
        const busScan = (node._preflightScanFamily === nextFamily) ? node._preflightScan : null;
        const busBackend = (node._lastBackendStatus && (!node._lastBackendStatus.family_key || node._lastBackendStatus.family_key === nextFamily))
          ? node._lastBackendStatus
          : null;
        const busGroup = Number(
          busBackend?.copycat_group
          || busScan?.copycat_group
          || busSpec.copycat_group
          || (busSpec.ipadapter_supported ? 1 : 4)
        );
        const busIsSupported = (busGroup === 1 || busGroup === 2 || busGroup === 3);
        const busBypassed = typeof node.isBypassed === "function" ? node.isBypassed() : Boolean(node.properties?.bypassed);
        const busActiveSlotCount = Object.values(bankData?.slots || {}).filter(
          s => s && s.enabled && (s.filename || s.image_path)
        ).length;
        const busIsActive = Boolean(!busBypassed && busIsSupported && busActiveSlotCount > 0);
        const checkedRegionalSlots = [];
        for (let sIdx = 1; sIdx <= 6; sIdx++) {
          if (bankData?.slots?.[String(sIdx)]?.enabled) {
            checkedRegionalSlots.push(sIdx);
          }
        }
        const nextIpPayload = {
          node_id: node.id,
          is_active: busIsActive,
          is_supported: busIsSupported,
          bypassed: busBypassed,
          active_slot_count: busActiveSlotCount,
          execution_mode: activeExecutionMode,
          checked_regional_slots: checkedRegionalSlots,
          family_key: nextFamily
        };
        window.SSG_BUS = window.SSG_BUS || { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
        window.SSG_BUS.channels = window.SSG_BUS.channels || { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} };
        window.SSG_BUS.channels[resolvedLane] = window.SSG_BUS.channels[resolvedLane] || {};
        window.SSG_BUS.channels[resolvedLane].ip_adapter = nextIpPayload;
        const nextIpSig = `${resolvedLane}|${JSON.stringify(nextIpPayload)}`;
        if (node._lastPublishedIpAdapterSig !== nextIpSig) {
          node._lastPublishedIpAdapterSig = nextIpSig;
          window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
            detail: { lane: resolvedLane, source: "copycat" }
          }));
        }

        const isModeA = activeExecutionMode === "Mode A (Regional)";
        if (Array.isArray(app?.graph?._nodes)) {
          for (const gNode of app.graph._nodes) {
            if (!gNode || !gNode.regionalEngine || typeof gNode.regionalEngine.selectOrSpawnBox !== "function") continue;
            if (isModeA && checkedRegionalSlots.length > 0) {
              for (const sIdx of checkedRegionalSlots) {
                if (!gNode.regionalEngine.boxes?.has(sIdx)) {
                  gNode.regionalEngine.selectOrSpawnBox(sIdx);
                }
              }
            }
            if (typeof gNode.regionalEngine.renderStage === "function") {
              gNode.regionalEngine.renderStage();
            }
          }
        }

        node.refreshPreflightScan(node.upstreamFamily);
        node.updateStatusBanner(sig);
        if (familyChanged && typeof node._refreshOpenCopycatModal === "function") {
          node._refreshOpenCopycatModal(false);
        }
        applyHardBypassVisualState(node);

        node.preloadActiveImages();
        if (typeof node.recalculateSize === "function") {
          node.recalculateSize();
        }
        if (node.graph) {
          node.graph.setDirtyCanvas(true, true);
        }
      };

      nodeType.prototype.refreshPreflightScan = function (familyKey) {
        const node = this;
        const targetFamily = String(familyKey || "sdxl_base").trim().toLowerCase();
        if (node._preflightScanFamily === targetFamily || node._preflightScanPending === targetFamily) {
          return;
        }
        node._preflightScanPending = targetFamily;
        fetch(`/ssg/copycat/scan_assets?family=${encodeURIComponent(targetFamily)}`)
          .then(res => (res.ok ? res.json() : null))
          .then(data => {
            if (node._preflightScanPending === targetFamily) node._preflightScanPending = null;
            if (data) {
              const currentFamily = String(node.upstreamFamily || "sdxl_base").trim().toLowerCase();
              if (currentFamily !== targetFamily) return;
              node._preflightScan = data;
              node._preflightScanFamily = targetFamily;
              if (typeof node.updateStatusBanner === "function") node.updateStatusBanner();
              if (typeof node._refreshOpenCopycatModal === "function") node._refreshOpenCopycatModal(true);
            }
          })
          .catch(() => {
            if (node._preflightScanPending === targetFamily) node._preflightScanPending = null;
          });
      };

      nodeType.prototype.updateStatusBanner = function (signal = null) {
        const node = this;
        if (!node._statusBanner) return;

        const banner = node._statusBanner;
        const setBanner = (text, color, borderColor) => {
          banner.textContent = text;
          banner.title = text;
          banner.style.color = color;
          banner.style.borderColor = borderColor;
          banner.style.background = "#0A0D13";
        };

        if (typeof node.isBypassed === "function" && node.isBypassed()) {
          setBanner("BYPASSED", "#F59E0B", "rgba(245, 158, 11, 0.45)");
          return;
        }

        const sig = signal || SSGBusEngine.getHighwaySignal(node);
        const family = String(node.upstreamFamily || "sdxl_base").trim().toLowerCase();
        const spec = getTaxonomySpec(family) || sig?.spec || {};
        const scan = (node._preflightScanFamily === family) ? node._preflightScan : null;
        const backend = (node._lastBackendStatus && (!node._lastBackendStatus.family_key || node._lastBackendStatus.family_key === family))
          ? node._lastBackendStatus
          : null;

        const grp = Number(
          backend?.copycat_group
          || scan?.copycat_group
          || spec.copycat_group
          || (spec.ipadapter_supported ? 1 : 4)
        );

        const bankData = node.getActiveBankData();
        const activeSlotCount = Object.values(bankData?.slots || {}).filter(
          s => s && s.enabled && (s.filename || s.image_path)
        ).length;
        const slotWord = activeSlotCount === 1 ? "SLOT" : "SLOTS";
        const diagState = String(backend?.diagnostic_state || "").toUpperCase();

        if (grp === 1) {
          const regTypes = (typeof LiteGraph !== "undefined" && LiteGraph.registered_node_types) ? LiteGraph.registered_node_types : null;
          const packDetectedInUi = regTypes
            ? Boolean(regTypes.IPAdapterAdvanced || regTypes.IPAdapterUnifiedLoader || regTypes.IPAdapterModelLoader)
            : true;
          const packMissing = (backend && backend.pack_installed === false)
            || diagState.includes("PACK MISSING")
            || !packDetectedInUi;

          if (packMissing) {
            setBanner("PACK MISSING", AW_FAULT_RED, "rgba(255, 51, 51, 0.45)");
            return;
          }

          const weightsMissing = (backend && backend.weights_ready === false)
            || diagState.includes("WEIGHTS MISSING")
            || (scan && scan.is_ready === false);

          if (weightsMissing) {
            setBanner("WEIGHTS MISSING", "#F59E0B", "rgba(245, 158, 11, 0.45)");
            return;
          }

          if (diagState.includes("APPLY FAILED") || diagState.includes("MODEL MISSING")) {
            setBanner(diagState, "#F59E0B", "rgba(245, 158, 11, 0.45)");
            return;
          }

          setBanner(`IP-ADAPTER ACTIVE (${activeSlotCount} ${slotWord})`, AW_EMERALD, "rgba(0, 255, 102, 0.45)");
          return;
        }

        if (grp === 2 || grp === 3) {
          const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
          const socketNode = (targetSocket && targetSocket !== "None" && targetSocket !== "Unbound")
            ? getSocketNodeForChannel(targetSocket)
            : null;
          const vaeInputs = socketNode?.inputs || node.inputs || [];
          const vaePin = vaeInputs.find(i => i && (i.name === "vae" || i.type === "VAE" || String(i.label || "").toLowerCase() === "vae"));
          const vaeLinkedInGraph = Boolean(vaePin && vaePin.link !== null && vaePin.link !== undefined);
          const vaeMissing = !vaeLinkedInGraph && !(backend && backend.vae_linked === true);

          if (vaeMissing || diagState.includes("VAE MISSING")) {
            setBanner("VAE MISSING", "#F59E0B", "rgba(245, 158, 11, 0.45)");
            return;
          }

          if (diagState.includes("ENCODE FAILED") || diagState.includes("POSITIVE MISSING")) {
            setBanner(diagState, "#F59E0B", "rgba(245, 158, 11, 0.45)");
            return;
          }

          if (grp === 3) {
            setBanner(`STYLE-REF EXPERIMENTAL (${activeSlotCount} ${slotWord})`, "#F59E0B", "rgba(245, 158, 11, 0.45)");
            return;
          }

          setBanner(`NATIVE EDIT REF ACTIVE (${activeSlotCount} ${slotWord})`, SSG_COLOR_CYAN, "rgba(0, 229, 255, 0.45)");
          return;
        }

        setBanner("AUTO-BYPASS (MODEL UNSUPPORTED)", "#94A3B8", "rgba(148, 163, 184, 0.35)");
      };

      nodeType.prototype.openCopycatModal = async function (initialTab = "overview") {
        const node = this;
        await ensureModelMatrixLoaded();

        let scanResult = null;
        try {
          const res = await fetch(`/ssg/copycat/scan_assets?family=${encodeURIComponent(node.upstreamFamily || "sdxl_base")}`);
          if (res.ok) scanResult = await res.json();
        } catch (e) {
          console.warn("[SSG Copycat] Diagnostic scan deferred:", e);
        }

        let stagedAssets = [];
        try {
          const res = await fetch("/ssg/copycat/browse_assets");
          if (res.ok) {
            const data = await res.json();
            stagedAssets = data.images || [];
          }
        } catch (e) {
          console.warn("[SSG Copycat] Browse assets deferred:", e);
        }

        const sig = SSGBusEngine.getHighwaySignal(node);
        const currentLane = sig.is_bound ? sig.lane : 1;
        const activeArch = sig.spec?.display_name || node.upstreamFamily || "SDXL";

        const chassis = createStandardChassis({
          moduleName: "SSG COPYCAT",
          manualId: "copycat",
          manualTitle: "Copycat",
          busLane: currentLane,
          modelFamily: activeArch,
          showNav: true,
          hostNode: node,
          isBypassed: () => node.isBypassed(),
          onBypass: (nextBypass) => node.setBypassed(nextBypass),
          onClose: () => {
            node._refreshOpenCopycatModal = null;
            node.onEngineSync();
            if (node.graph) node.graph.setDirtyCanvas(true, true);
          },
          onReset: () => {
            node._ssgFactoryReset?.();
            renderMainStage(currentTab);
          },
          onMatrixReset: async () => {
            await ensureModelMatrixLoaded();
            node.onEngineSync();
            chassis.syncTelemetry?.();
            buildSidebar(currentTab);
            renderMainStage(currentTab);
          },
          matrixResetDescription: "This will refresh Central Model Matrix architecture specs and re-sync Copycat's upstream highway telemetry without clearing your staged reference images.\n\nYour standard bank reset (↺ RESET) remains separate on the right side of the header."
        });

        const { navRail, mainStage, centerBay, createTab } = chassis;
        let currentTab = initialTab;

        const bankCockpit = createStackBankCockpit({
          moduleType: "copycat",
          state: {
            active_slot: node.properties.active_slot || "A",
            slots: node.properties.slots
          },
          onSlotSwitch: (slotKey) => {
            node.switchBank(slotKey);
            renderMainStage(currentTab);
          },
          onStateChange: () => {
            node.onEngineSync();
            renderMainStage(currentTab);
          },
          checkSlotHasData: (bank) => {
            if (!bank || !bank.slots) return false;
            return Object.values(bank.slots).some(s => s && (s.filename || s.image_thumb || s.image_path));
          },
          getEmptySlotPayload: () => getEmptyBankConfig(),
          getTargetArch: () => node.upstreamFamily,
          hostNode: node
        });
        centerBay.appendChild(bankCockpit.element);

        function buildSidebar(selectedTabId) {
          if (!navRail) return;
          navRail.innerHTML = "";

          const studioTab = createTab("overview", "Master Studio Deck", "🎙");
          if (studioTab) {
            studioTab.element.classList.toggle("active", selectedTabId === "overview");
            studioTab.element.addEventListener("click", () => {
              currentTab = "overview";
              buildSidebar(currentTab);
              renderMainStage(currentTab);
            });
          }

          const sep = document.createElement("div");
          sep.style.cssText = "height: 1px; background-color: #1E293B; margin: 6px 4px;";
          navRail.appendChild(sep);

          const groupInfo = resolveActiveCopycatGroup();
          const isReady = (groupInfo.isGroup2 || groupInfo.isGroup3)
            ? resolveCopycatVaeLinked(groupInfo)
            : (groupInfo.isGroup4 ? true : Boolean(scanResult?.is_ready));
          const diagTab = createTab("diag", "Diagnostics & Setup", "🔎", isReady ? "READY" : "ALERT");
          if (diagTab) {
            diagTab.element.classList.toggle("active", selectedTabId === "diag");
            diagTab.element.addEventListener("click", () => {
              currentTab = "diag";
              buildSidebar(currentTab);
              renderMainStage(currentTab);
            });
          }
        }

        function resolveActiveCopycatGroup() {
          const activeFamily = String(node.upstreamFamily || "sdxl_base").trim().toLowerCase();
          const activeSpec = getTaxonomySpec(activeFamily) || sig?.spec || {};
          const activeScan = (node._preflightScanFamily === activeFamily) ? node._preflightScan : scanResult;
          const activeBackend = (node._lastBackendStatus && (!node._lastBackendStatus.family_key || node._lastBackendStatus.family_key === activeFamily))
            ? node._lastBackendStatus
            : null;
          const group = Number(
            activeBackend?.copycat_group
            || activeScan?.copycat_group
            || activeSpec.copycat_group
            || (activeSpec.ipadapter_supported ? 1 : 4)
          );
          return {
            family: activeFamily,
            group,
            isGroup1: group === 1,
            isGroup2: group === 2,
            isGroup3: group === 3,
            isGroup4: group === 4,
            isDitRef: group === 2 || group === 3,
            isKrea2: activeFamily.startsWith("krea2")
          };
        }

        function resolveCopycatVaeLinked(groupInfo) {
          const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
          const socketNode = (targetSocket && targetSocket !== "None" && targetSocket !== "Unbound")
            ? getSocketNodeForChannel(targetSocket)
            : null;
          const vaeInputs = socketNode?.inputs || node.inputs || [];
          const vaePin = vaeInputs.find(i => i && (i.name === "vae" || i.type === "VAE" || String(i.label || "").toLowerCase() === "vae"));
          const vaeLinkedInGraph = Boolean(vaePin && vaePin.link !== null && vaePin.link !== undefined);
          const activeBackend = (node._lastBackendStatus && (!node._lastBackendStatus.family_key || node._lastBackendStatus.family_key === groupInfo?.family))
            ? node._lastBackendStatus
            : null;
          return vaeLinkedInGraph || Boolean(activeBackend && activeBackend.vae_linked === true);
        }

        function renderMainStage(tabId) {
          mainStage.innerHTML = "";
          const bodyWrap = document.createElement("div");
          bodyWrap.className = "ssg-copycat-studio-stage";

          const bankData = node.getActiveBankData();
          const slots = bankData.slots;
          const groupInfo = resolveActiveCopycatGroup();
          const isDitRef = groupInfo.isGroup2 || groupInfo.isGroup3;
          const inSSGWorkflow = hasActiveSSGWorkflowForCopycat(node);
          if (!inSSGWorkflow && bankData.active_mode !== "Mode B (Turnaround)") {
            bankData.active_mode = "Mode B (Turnaround)";
            const modeW = node.widgets?.find(w => w.name === "execution_mode");
            if (modeW) {
              if (typeof modeW.setValue === "function") {
                modeW.setValue("Mode B (Turnaround)", { node, canvas: app.canvas });
              } else {
                modeW.value = "Mode B (Turnaround)";
              }
            }
          }
          const effectiveModalMode = inSSGWorkflow ? (bankData.active_mode || "Mode B (Turnaround)") : "Mode B (Turnaround)";
          const isModeA = inSSGWorkflow && effectiveModalMode !== "Mode B (Turnaround)";
          const weightLockedTooltip = groupInfo.isGroup3
            ? "Per-slot Weight is disabled for Category 3 Experimental / Style-Ref DiT models (unweighted in-context reference latents)."
            : "Per-slot Weight is disabled for Category 2 Native Edit DiT models (unweighted in-context reference latents).";
          const fusionLockedTooltip = "Fusion Strategy applies to Category 1 UNet IP-Adapter models only; Categories 2 & 3 use native VAE ReferenceLatent conditioning.";
          const routingPolicyNote = groupInfo.isGroup3
            ? "* Category 3 Experimental / Style-Ref DiT (Krea 2): Uses Qwen3-VL-4B + unweighted VAE reference latents for best-effort lighting, color palette, and aesthetic style transfer (not trained for 1:1 subject/face extraction). Step Clamp applies via timestep intervals, and Mode A scopes Slots 1–6 to matching regional boxes."
            : (groupInfo.isGroup2
              ? "* Category 2 Native Edit DiT: Uses unweighted VAE ReferenceLatent conditioning for full character-preserving outfit, pose, and scene edits (per-slot Weight locked). Step Clamp applies via conditioning timestep intervals."
              : (groupInfo.isGroup4
                ? "* Category 4 Auto-Bypass: Plain-text or incompatible architecture detected. Both model and positive pass through untouched."
                : "* Note: Mode A isolates Slots 1–6 to full-body Lip Service regional footprints and is unavailable outside an SSG workflow with Lip Service. Mode B fuses multiple angles into one subject."));

          if (tabId === "overview") {
            const curOverride = (bankData.arch_override || node.properties.arch_override || "AUTO");
            const archEntries = Object.entries(SSG_TAXONOMY_CACHE || {})
              .filter(([k]) => !k.startsWith("wan_") && !k.startsWith("ltx_") && !k.startsWith("hunyuan_video") && !k.startsWith("cogvideo") && !k.startsWith("mochi") && !k.startsWith("cosmos") && !k.startsWith("minimax") && !k.startsWith("kandinsky"));
            const archOptionsHtml = [
              `<option value="AUTO" ${curOverride === "AUTO" ? "selected" : ""}>AUTO (Bus Lane / Model Wire Sniff)</option>`,
              ...archEntries.map(([k, v]) => `<option value="${k}" ${curOverride === k ? "selected" : ""}>${v.display_name || k}</option>`)
            ].join("");

            const routerCard = document.createElement("div");
            routerCard.className = "ssg-deck-card";
            routerCard.innerHTML = `
                    <div class="ssg-deck-card-title">DISPATCH & ATTENTION ROUTING POLICY</div>
                    <div class="ssg-deck-row" style="min-height: 28px;">
                        <label>Architecture Routing (Standalone / Bus Override):</label>
                        <select class="ssg-deck-input-text" id="copycat_arch_select" style="max-width: 280px; padding: 3px 6px;">
                            ${archOptionsHtml}
                        </select>
                    </div>
                    <div class="ssg-deck-row" style="min-height: 28px;">
                        <label>Operating Mode:</label>
                        <select class="ssg-deck-input-text" id="copycat_mode_select" style="max-width: 280px; padding: 3px 6px;">
                            <option value="Mode A (Regional)" ${effectiveModalMode === "Mode A (Regional)" ? "selected" : ""} ${!inSSGWorkflow ? "disabled title=\"Requires an SSG workflow with an active Lip Service node on the same bus lane\"" : ""}>Mode A: Regional Multi-Character Isolation${!inSSGWorkflow ? " (Requires SSG + Lip Service)" : ""}</option>
                            <option value="Mode B (Turnaround)" ${effectiveModalMode === "Mode B (Turnaround)" ? "selected" : ""}>Mode B: Single Character Multi-Angle Fusion</option>
                        </select>
                    </div>
                    <div class="ssg-deck-row ${isDitRef ? "ssg-copycat-control-locked" : ""}" style="min-height: 28px;" title="${isDitRef ? fusionLockedTooltip : "IP-Adapter embedding combination strategy for Mode B"}">
                        <label>Mode B Fusion Strategy:</label>
                        <select class="ssg-deck-input-text" id="copycat_fusion_select" style="max-width: 280px; padding: 3px 6px;" ${isDitRef ? "disabled" : ""}>
                            <option value="Weighted Concatenation" ${bankData.fusion_strategy === "Weighted Concatenation" ? "selected" : ""}>Weighted Concatenation (High Accuracy)</option>
                            <option value="Normalized Average" ${bankData.fusion_strategy === "Normalized Average" ? "selected" : ""}>Normalized Average (VRAM Saver)</option>
                        </select>
                    </div>
                    <div class="ssg-deck-row" style="margin-top: 4px;">
                        <span style="font-size: 10px; color: ${AW_TEXT_MUTED}; font-style: italic;">${routingPolicyNote}</span>
                    </div>
                `;

            routerCard.querySelector("#copycat_arch_select").addEventListener("change", async (e) => {
              const nextArch = e.target.value;
              bankData.arch_override = nextArch;
              node.properties.arch_override = nextArch;
              node.onEngineSync();
              try {
                const res = await fetch(`/ssg/copycat/scan_assets?family=${encodeURIComponent(node.upstreamFamily || "sdxl_base")}`);
                if (res.ok) scanResult = await res.json();
              } catch (_) { }
              if (chassis.archBadge) {
                const sp = getTaxonomySpec(node.upstreamFamily);
                chassis.archBadge.textContent = (sp?.display_name || node.upstreamFamily || "SDXL").toUpperCase();
              }
              buildSidebar(currentTab);
              renderMainStage(currentTab);
            });

            routerCard.querySelector("#copycat_mode_select").addEventListener("change", (e) => {
              let nextMode = e.target.value;
              if (nextMode === "Mode A (Regional)" && !hasActiveSSGWorkflowForCopycat(node)) {
                nextMode = "Mode B (Turnaround)";
                e.target.value = nextMode;
                showCopycatModeToast("Mode A requires an SSG workflow with an active Lip Service node on the same lane.");
              }
              bankData.active_mode = nextMode;
              const modeW = node.widgets?.find(w => w.name === "execution_mode");
              if (modeW) {
                if (typeof modeW.setValue === "function") {
                  modeW.setValue(nextMode, { node, canvas: app.canvas });
                } else {
                  modeW.value = nextMode;
                }
              }
              node.onEngineSync();
              if (typeof window.SSG_updateHUDState === "function") window.SSG_updateHUDState(app);
              renderMainStage(currentTab);
            });

            routerCard.querySelector("#copycat_fusion_select").addEventListener("change", (e) => {
              bankData.fusion_strategy = e.target.value;
              node.onEngineSync();
            });
            bodyWrap.appendChild(routerCard);

            const gridCard = document.createElement("div");
            gridCard.className = "ssg-deck-card";
            gridCard.innerHTML = `<div class="ssg-deck-card-title">MULTI-REFERENCE ATTENTION STACK (SLOTS 0 - 6)</div>`;

            const grid = document.createElement("div");
            grid.className = "ssg-copycat-grid-deck";

            for (let i = 0; i < 7; i++) {
              const slotKey = String(i);
              if (!slots[slotKey]) {
                slots[slotKey] = getEmptySlotConfig(i);
              }
              const slot = slots[slotKey];

              const filename = slot.filename || (slot.image_path ? slot.image_path.replace(/\\/g, "/").split("/").pop() : "");
              const imgSrc = filename ? buildStandardViewUrl(filename) : "";

              const slotScopeBadge = (isDitRef && groupInfo.isKrea2 && isModeA && i >= 1)
                ? `<span class="ssg-copycat-lock-pill" style="color:${AW_EMERALD};border-color:rgba(0,255,102,0.4);" title="Scoped to Krea 2 Regional Box ${i} in Mode A">BOX ${i}</span>`
                : "";
              const card = document.createElement("div");
              card.className = `ssg-copycat-box-card ${i === 0 ? 'global' : ''}`;
              card.innerHTML = `
                <div class="ssg-copycat-box-header">
                  <span class="ssg-copycat-box-title" style="color:${i === 0 ? SSG_COLOR_CYAN : '#FFFFFF'}">${i === 0 ? "SLOT 0 (GLOBAL)" : "SLOT " + i}</span>
                  ${slotScopeBadge}
                  <button type="button" class="ssg-copycat-clear-btn" data-slot="${i}" title="Clear Slot ${i}">×</button>
                  <input type="checkbox" ${slot.enabled ? "checked" : ""} data-slot="${i}" data-field="enabled">
                </div>
                <div class="ssg-copycat-dropzone-compact" data-slot="${i}">
                  ${imgSrc
                  ? `<img class="ssg-copycat-thumb-compact" src="${escapeHtml(imgSrc)}">
                       <button class="ssg-copycat-zoom-btn" title="View Full High-Res Image">🔎</button>`
                  : `<span style="font-size:10px; color:#64748B;">[Drop / Click]</span>`}
                </div>
                <div class="ssg-copycat-row-compact">
                  <label>Asset:</label>
                  <select class="ssg-deck-input-text ssg-copycat-select-constrained" data-slot="${i}" data-field="asset_select" id="asset_select_${i}">
                    <option value="">-- Choose Staged --</option>
                  </select>
                </div>
                <div class="ssg-copycat-row-compact">
                  <label>Target:</label>
                  <select class="ssg-deck-input-text ssg-copycat-select-constrained" data-slot="${i}" data-field="mode">
                    <option value="Face" ${slot.mode === 'Face' ? 'selected' : ''}>Face</option>
                    <option value="Style" ${slot.mode === 'Style' ? 'selected' : ''}>Style</option>
                    <option value="Full Frame" ${slot.mode === 'Full Frame' ? 'selected' : ''}>Full Frame</option>
                  </select>
                </div>
                <div class="ssg-copycat-row-compact ${isDitRef ? "ssg-copycat-control-locked" : ""}" data-lock-row="weight" title="${isDitRef ? weightLockedTooltip : "IP-Adapter per-slot attention weight"}">
                  <label>Weight:</label>
                  <div style="display:flex; align-items:center; gap:4px; flex:1; justify-content:flex-end; min-width:0;">
                    <input type="range" min="0.00" max="2.00" step="0.05" value="${Number(slot.weight).toFixed(2)}" data-slot="${i}" data-field="weight" style="width:100%; min-width:40px;" ${isDitRef ? "disabled" : ""}>
                    <span class="ssg-deck-slider-val" style="min-width:28px;" id="val_weight_${i}">${isDitRef ? "🔒 N/A" : Number(slot.weight).toFixed(2)}</span>
                  </div>
                </div>
                <div class="ssg-copycat-row-compact" title="${isDitRef ? "Step window [start/end] applied via conditioning timestep intervals." : "IP-Adapter active step interval [start/end]"}">
                  <label>Clamp:</label>
                  <div style="display:flex; align-items:center; gap:3px;">
                    <input type="number" step="0.05" min="0.0" max="1.0" class="ssg-deck-input-text" style="width:38px; padding:2px; font-size:10px; text-align:right;" data-slot="${i}" data-field="start_step" value="${slot.start_step}">
                    <span style="color:#64748B;">/</span>
                    <input type="number" step="0.05" min="0.0" max="1.0" class="ssg-deck-input-text" style="width:38px; padding:2px; font-size:10px; text-align:right;" data-slot="${i}" data-field="end_step" value="${slot.end_step}">
                  </div>
                </div>
                <div class="ssg-copycat-row-compact" title="Optional: strip background onto neutral gray before encoding (falls back cleanly if no remover is installed)">
                  <label for="isolate_bg_${i}">Isolate BG:</label>
                  <input type="checkbox" id="isolate_bg_${i}" ${slot.isolate_bg ? "checked" : ""} data-slot="${i}" data-field="isolate_bg">
                </div>
              `;

              const assetSelect = card.querySelector(`#asset_select_${i}`);
              stagedAssets.forEach(item => {
                const opt = document.createElement("option");
                opt.value = item.filename;
                const shortName = item.filename.length > 22 ? `${item.filename.substring(0, 10)}...${item.filename.slice(-8)}` : item.filename;
                opt.textContent = shortName;
                if (filename === item.filename) {
                  opt.selected = true;
                }
                assetSelect.appendChild(opt);
              });

              assetSelect.addEventListener("change", (e) => {
                const chosen = e.target.value;
                if (!chosen) return;
                slot.filename = chosen;
                slot.image_path = `${SUBFOLDER_PATH}/${chosen}`;
                slot.image_thumb = buildStandardViewUrl(chosen);
                slot.enabled = true;
                bankData.has_data = true;
                node.onEngineSync();
                renderMainStage(tabId);
                bankCockpit.updateVisuals();
              });

              const clearBtn = card.querySelector(".ssg-copycat-clear-btn");
              if (clearBtn) {
                clearBtn.addEventListener("click", (e) => {
                  e.stopPropagation();
                  slot.filename = "";
                  slot.image_path = "";
                  slot.image_thumb = "";
                  slot.isolate_bg = false;
                  slot.enabled = false;
                  bankData.has_data = Object.values(bankData.slots || {}).some(
                    s => s && (s.filename || s.image_thumb || s.image_path)
                  );
                  node.onEngineSync();
                  renderMainStage(tabId);
                  bankCockpit.updateVisuals();
                });
              }

              const zoomBtn = card.querySelector(".ssg-copycat-zoom-btn");
              if (zoomBtn && imgSrc) {
                zoomBtn.addEventListener("click", (e) => {
                  e.stopPropagation();
                  openFullImageLightbox(imgSrc);
                });
              }

              const processUploadResponse = (data) => {
                const cleanFilename = data.filename;
                slot.filename = cleanFilename;
                slot.image_path = data.full_path;
                slot.image_thumb = buildStandardViewUrl(cleanFilename);
                slot.enabled = true;
                bankData.has_data = true;
                node.onEngineSync();
                renderMainStage(tabId);
                bankCockpit.updateVisuals();
              };

              const dropzone = card.querySelector(".ssg-copycat-dropzone-compact");
              dropzone.addEventListener("dragover", (e) => e.preventDefault());
              dropzone.addEventListener("drop", async (e) => {
                e.preventDefault();
                if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                  const file = e.dataTransfer.files[0];
                  const formData = new FormData();
                  formData.append("image", file);

                  try {
                    const res = await fetch("/ssg/copycat/upload_reference", { method: "POST", body: formData });
                    const data = await res.json();
                    if (data.success) {
                      processUploadResponse(data);
                    }
                  } catch (err) {
                    console.error("[SSG Copycat] Upload failed:", err);
                  }
                }
              });

              dropzone.addEventListener("click", () => {
                if (window.event?.target?.tagName === "BUTTON") return;
                const fileInput = document.createElement("input");
                fileInput.type = "file";
                fileInput.accept = "image/*";
                fileInput.onchange = async () => {
                  if (fileInput.files && fileInput.files[0]) {
                    const file = fileInput.files[0];
                    const formData = new FormData();
                    formData.append("image", file);
                    try {
                      const res = await fetch("/ssg/copycat/upload_reference", { method: "POST", body: formData });
                      const data = await res.json();
                      if (data.success) {
                        processUploadResponse(data);
                      }
                    } catch (err) {
                      console.error("[SSG Copycat] Upload failed:", err);
                    }
                  }
                };
                fileInput.click();
              });

              card.querySelectorAll("[data-field]").forEach(input => {
                if (input.id && input.id.startsWith("asset_select_")) return;
                input.addEventListener("input", (e) => {
                  const f = e.target.dataset.field;
                  if (isDitRef && f === "weight") return;
                  const val = e.target.type === "checkbox" ? e.target.checked : (e.target.type === "range" || e.target.type === "number" ? parseFloat(e.target.value) : e.target.value);
                  slot[f] = val;
                  if (f === "weight") {
                    const vEl = card.querySelector(`#val_weight_${i}`);
                    if (vEl) vEl.textContent = Number(val).toFixed(2);
                  }
                  node.onEngineSync();
                });
              });

              grid.appendChild(card);
            }

            gridCard.appendChild(grid);
            bodyWrap.appendChild(gridCard);

          } else if (tabId === "diag") {
            const groupInfo = resolveActiveCopycatGroup();
            const vaeLinked = resolveCopycatVaeLinked(groupInfo);

            let adapterRowsHtml = "";
            if (groupInfo.isGroup2 || groupInfo.isGroup3 || groupInfo.isGroup4) {
              const naColor = groupInfo.isGroup2 ? SSG_COLOR_CYAN : (groupInfo.isGroup3 ? "#F59E0B" : "#94A3B8");
              const naText = groupInfo.isGroup2
                ? "N/A — Native Edit DiT uses linked VAE (working as intended)"
                : (groupInfo.isGroup3
                    ? "N/A — Experimental Style-Ref DiT uses linked VAE (working as intended)"
                    : "N/A — Architecture auto-bypassed (working as intended)");
              adapterRowsHtml = `
              <div class="ssg-deck-row">
                <label>IP-Adapter / CLIP-Vision:</label>
                <span style="font-family:monospace; font-weight:700; color:${naColor}">
                  ${naText}
                </span>
              </div>
              `;
            } else {
              const clipStatusText = scanResult?.clip_vision?.status || "UNKNOWN";
              const clipStatusColor = (scanResult?.clip_vision?.status === "FOUND") ? AW_EMERALD : AW_FAULT_RED;
              const ipaStatusText = scanResult?.ipadapter?.status || "UNKNOWN";
              const ipaStatusColor = (scanResult?.ipadapter?.status === "FOUND") ? AW_EMERALD : AW_FAULT_RED;
              adapterRowsHtml = `
              <div class="ssg-deck-row">
                <label>CLIP-Vision Target (${scanResult?.clip_vision?.target_model || "None"}):</label>
                <span style="font-family:monospace; font-weight:700; color:${clipStatusColor}">
                  ${clipStatusText}
                </span>
              </div>
              <div class="ssg-deck-row">
                <label>IP-Adapter Target (${scanResult?.ipadapter?.target_family || "None"}):</label>
                <span style="font-family:monospace; font-weight:700; color:${ipaStatusColor}">
                  ${ipaStatusText}
                </span>
              </div>
              `;
            }

            const vaeRowHtml = (groupInfo.isGroup2 || groupInfo.isGroup3) ? `
              <div class="ssg-deck-row">
                <label>VAE Reference Encoder Link:</label>
                <span style="font-family:monospace; font-weight:700; color:${vaeLinked ? AW_EMERALD : "#F59E0B"}">
                  ${vaeLinked ? "CONNECTED (READY)" : "NOT LINKED (Wire VAE to Smart Socket)"}
                </span>
              </div>
            ` : "";

            const safeRepoHref = (raw) => {
              const s = String(raw || "").trim();
              if (/^https?:\/\//i.test(s)) return escapeHtml(s);
              return "#";
            };

            const diagCard = document.createElement("div");
            diagCard.className = "ssg-deck-card";
            diagCard.innerHTML = `
              <div class="ssg-deck-card-title">ARCHITECTURE DIAGNOSTIC & PHYSICAL ASSET SCANNER</div>
              <div class="ssg-deck-row">
                <label>Active Highway Architecture:</label>
                <span style="font-family:monospace; font-weight:700; color:${SSG_COLOR_CYAN}">${escapeHtml(scanResult?.display_name || node.upstreamFamily)}</span>
              </div>
              ${adapterRowsHtml}
              ${vaeRowHtml}
            `;

            const infoCard = document.createElement("div");
            infoCard.className = "ssg-deck-card";
            infoCard.style.marginTop = "8px";
            infoCard.innerHTML = `
              <div class="ssg-deck-card-title">COPYCAT 4-CATEGORY ROUTING GUIDE</div>
              
              <div style="margin-bottom: 10px;">
                <div style="font-weight: 700; color: ${AW_EMERALD}; font-size: 11px;">CATEGORY 1 — UNet IP-ADAPTER (ipadapter · Requires ComfyUI_IPAdapter_plus)</div>
                <div style="font-size: 10px; color: ${AW_TEXT_MUTED}; margin-top: 3px; line-height: 1.35;">
                  Models: <b>SD 1.5, SD 2.x, SDXL, Pony, Illustrious, Flux.1, Chroma, Kolors</b>.<br>
                  Uses CLIP-Vision + IP-Adapter Plus / FaceID weights (<code>ComfyUI_IPAdapter_plus</code>) to patch <b>MODEL</b> cross-attention layers for style transfer and facial likeness while passing <b>positive</b> through untouched.
                </div>
              </div>

              <div style="margin-bottom: 10px;">
                <div style="font-weight: 700; color: ${SSG_COLOR_CYAN}; font-size: 11px;">CATEGORY 2 — NATIVE EDIT DiT (native_dit_ref · Full Subject &amp; Scene Edit)</div>
                <div style="font-size: 10px; color: ${AW_TEXT_MUTED}; margin-top: 3px; line-height: 1.35;">
                  Models: <b>FLUX.2 (Klein 4B/9B, Dev), FLUX.3 Klein, FLUX.1 Kontext Dev, Qwen-Image 2.1, Qwen-Image-Edit (Base/2509/2511), MOSS-Image</b>.<br>
                  Encodes reference images through the linked <b>VAE</b> into native <code>ReferenceLatent</code> conditioning for full character-preserving outfit, pose, and scene edits—zero extra IP-Adapter weights required.
                </div>
              </div>

              <div style="margin-bottom: 10px;">
                <div style="font-weight: 700; color: #F59E0B; font-size: 11px;">CATEGORY 3 — EXPERIMENTAL / STYLE-REF DiT (experimental_dit_ref · Best-Effort Style &amp; Vibe)</div>
                <div style="font-size: 10px; color: ${AW_TEXT_MUTED}; margin-top: 3px; line-height: 1.35;">
                  Models: <b>Krea 2 (Raw &amp; Turbo)</b>.<br>
                  Routes reference images through the linked <b>VAE</b> into <code>ReferenceLatent</code> conditioning via Krea 2's <b>Qwen3-VL-4B</b> vision-language encoder for <b>best-effort lighting, color palette, and aesthetic style transfer</b>. Krea 2 was not trained for 1:1 subject or facial extraction, so results are best-effort (Mode A still scopes Slots 1–6 to regional boxes).
                </div>
              </div>

              <div>
                <div style="font-weight: 700; color: #94A3B8; font-size: 11px;">CATEGORY 4 — AUTO-BYPASS (bypass · Text-Only / Incompatible Architectures)</div>
                <div style="font-size: 10px; color: ${AW_TEXT_MUTED}; margin-top: 3px; line-height: 1.35;">
                  Models: <b>Z-Image / Z-Image Turbo</b> (plain-text <code>Qwen3-4B</code> encoder), <b>SD 3.5, Sana, Lumina 2, PixArt, AuraFlow, HunyuanDiT, ERNIE-Image, Anima, Ideogram 4.0, NewBie-Image</b>, and non-AnimateDiff video DiTs.<br>
                  Cleanly passes both <b>model</b> and <b>positive</b> through untouched so unsupported architectures never break or degrade generations.
                </div>
              </div>
            `;

            const repoCard = document.createElement("div");
            repoCard.className = "ssg-deck-card";
            repoCard.innerHTML = `
              <div class="ssg-deck-card-title">OFFICIAL ASSET REPOSITORIES & DEPENDENCIES</div>
              
              <div class="ssg-deck-row" style="margin-bottom: 4px;">
                <label style="color: #FFFFFF;">ComfyUI_IPAdapter_plus (Tier 2 Engine):</label>
                <a href="https://github.com/cubiq/ComfyUI_IPAdapter_plus" target="_blank" style="color:${SSG_COLOR_CYAN}; text-decoration:none; font-family:monospace; font-weight:700;">GitHub ↗</a>
              </div>
              <div class="ssg-deck-row" style="font-size:10px; color:${AW_TEXT_MUTED}; margin-bottom: 12px; font-style: italic;">
                To install: Open ComfyUI Manager > "Install Custom Nodes" > Search for "IPAdapter plus" by cubiq. Restart server.
              </div>

              <div class="ssg-deck-row">
                <label>CLIP-Vision Encoder (models/clip_vision/):</label>
                <a href="${safeRepoHref(scanResult?.clip_vision?.repo_url)}" target="_blank" rel="noopener noreferrer" style="color:${SSG_COLOR_CYAN}; text-decoration:none; font-family:monospace; font-weight:700;">Hugging Face ↗</a>
              </div>
              <div class="ssg-deck-row">
                <label>IP-Adapter Weights (models/ipadapter/):</label>
                <a href="${safeRepoHref(scanResult?.ipadapter?.repo_url)}" target="_blank" rel="noopener noreferrer" style="color:${SSG_COLOR_CYAN}; text-decoration:none; font-family:monospace; font-weight:700;">Hugging Face ↗</a>
              </div>
            `;

            bodyWrap.appendChild(diagCard);
            bodyWrap.appendChild(infoCard);
            bodyWrap.appendChild(repoCard);
          }

          mainStage.appendChild(bodyWrap);
        }

        node._refreshOpenCopycatModal = (fromScan = false) => {
          const activeFam = String(node.upstreamFamily || "sdxl_base").trim().toLowerCase();
          if (node._preflightScanFamily === activeFam && node._preflightScan) {
            scanResult = node._preflightScan;
          } else if (!fromScan) {
            scanResult = null;
          }
          if (chassis.archBadge) {
            const sp = getTaxonomySpec(activeFam);
            chassis.archBadge.textContent = (sp?.display_name || activeFam || "SDXL").replace(/[\[\]]/g, "").trim().toUpperCase();
          }
          if (typeof chassis.syncTelemetry === "function") {
            chassis.syncTelemetry();
            if (chassis.archBadge) {
              const sp = getTaxonomySpec(activeFam);
              chassis.archBadge.textContent = (sp?.display_name || activeFam || "SDXL").replace(/[\[\]]/g, "").trim().toUpperCase();
            }
          }
          buildSidebar(currentTab);
          renderMainStage(currentTab);
        };

        buildSidebar(currentTab);
        renderMainStage(currentTab);
      };
    }
  });
})();
