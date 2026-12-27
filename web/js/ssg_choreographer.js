// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_choreographer.js
// Status: V4 Slim Node Face, Single Security-Camera Video Preview, Active-Only Smart Socket Pin Awareness, Full-Screen 2-Tab DOM Modal (Compact Controls + Dedicated Library), Live VRAM Chunk Meter & Nodes 2.0 / Classic Dual Compatibility
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";
import {
  AW_BLUE,
  AW_EMERALD,
  AW_BORDER,
  AW_TEXT_MUTED,
  CHASSIS_WIDTH_STANDARD,
  suppressDomManifest,
  configureStandardChassis,
  createStandardChassis,
  applyLiteGraphGuard,
  isNodeHardBypassed,
  clearHardBypassState,
  applyHardBypassVisualState
} from "./ssg_module_ui.js";
import {
  getTaxonomySpec,
  ensureModelMatrixLoaded,
  SSGBusEngine,
  getSocketNodeForChannel,
  isEventForNodeCanvas
} from "./ssg_bus.js";

(function () {
  "use strict";

  const AW_CYAN = "#00E1FF";
  const AW_AMBER = "#F59E0B";
  const AW_RED = "#FF3333";
  const TARGET_NODE_WIDTH = CHASSIS_WIDTH_STANDARD;
  const SECURITY_CAM_INTERVAL_MS = 2500;
  const LIVE_STATUS_POLL_MS = 1000;

  const PREVIEW_PASSES = [
    { key: "source", label: "SOURCE", pin: "source_video" },
    { key: "pose", label: "POSE", pin: "pose_video" },
    { key: "depth", label: "DEPTH", pin: "depth_video" },
    { key: "canny", label: "CANNY", pin: "canny_video" },
    { key: "lineart", label: "LINEART", pin: "lineart_video" },
    { key: "face_video", label: "FACE", pin: "face_video" }
  ];
  const PREVIEW_PASS_KEYS = new Set(PREVIEW_PASSES.map(p => p.key));

  function normalizePreviewPass(passName) {
    const raw = String(passName || "").trim().toLowerCase();
    if (!raw) return "";
    if (raw === "source" || raw === "source_video") return "source";
    if (raw === "face" || raw === "face_video") return "face_video";
    if (raw === "face_mask" || raw === "person_mask") return "";
    return PREVIEW_PASS_KEYS.has(raw) ? raw : "";
  }

  function isMaskPreviewPath(filePath) {
    const p = String(filePath || "").trim().toLowerCase();
    return p.endsWith("_face_mask.mp4") || p.endsWith("_person_mask.mp4");
  }

  const FALLBACK_VIDEO_ARCHS = [
    { family_key: "wan_22", display_name: "Wan 2.2", native_fps: 16, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "wan_21_t2v", display_name: "Wan 2.1 T2V", native_fps: 16, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "wan_21_i2v", display_name: "Wan 2.1 I2V", native_fps: 16, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "wan_22_ti2v_5b", display_name: "Wan 2.2 TI2V 5B", native_fps: 16, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 121 },
    { family_key: "ltx_video_25", display_name: "LTX-Video 2.5", native_fps: 25, frame_modulo_step: 8, frame_modulo_offset: 1, spatial_grid_modulo: 32, has_audio_vae: true, recommended_max_frames_16gb: 97 },
    { family_key: "ltx_video_23", display_name: "LTX-Video 2.3", native_fps: 25, frame_modulo_step: 8, frame_modulo_offset: 1, spatial_grid_modulo: 32, has_audio_vae: true, recommended_max_frames_16gb: 97 },
    { family_key: "ltx_video_2", display_name: "LTX-Video 2.0", native_fps: 24, frame_modulo_step: 8, frame_modulo_offset: 1, spatial_grid_modulo: 32, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "ltx_video_1", display_name: "LTX-Video 0.9.x", native_fps: 24, frame_modulo_step: 8, frame_modulo_offset: 1, spatial_grid_modulo: 32, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "hunyuan_video_15", display_name: "HunyuanVideo 1.5", native_fps: 24, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 97 },
    { family_key: "hunyuan_video", display_name: "HunyuanVideo 1.0", native_fps: 24, frame_modulo_step: 4, frame_modulo_offset: 1, spatial_grid_modulo: 16, has_audio_vae: false, recommended_max_frames_16gb: 85 }
  ];

  function getDefaultConfig() {
    return {
      source_video: "",
      active_clip_hash: "",
      custom_cache_dir: "",
      architecture: "auto",
      force_manual_architecture: false,
      pixel_budget_tier: "480p",
      rescale_mode: "crop",
      split_mode: "smart",
      max_frames: 97,
      audio_sync: true,
      stitch_full_files: true,
      force_reextract: false,
      auto_fetch_weights: false,
      canny_low: 80,
      canny_high: 180,
      lineart_invert: true,
      passes: {
        pose: true,
        depth: true,
        canny: true,
        lineart: false,
        face_mask: false,
        face_video: false,
        person_mask: false
      }
    };
  }

  function snapFrameCount(rawFrames, step = 4, offset = 1) {
    const r = Math.max(1, Math.round(Number(rawFrames) || 1));
    const s = Math.max(1, Math.round(Number(step) || 1));
    const o = Math.max(0, Math.round(Number(offset) || 0));
    if (s <= 1) return r;
    return Math.max(o + s, Math.floor((r - o) / s) * s + o);
  }

  function formatModuloRule(step, offset) {
    if (Number(step) <= 1) return "Any Frame Count (1n)";
    return Number(offset) > 0 ? `${step}n + ${offset}` : `${step}n`;
  }

  function setWidgetValue(node, widgetName, nextVal) {
    const w = node?.widgets?.find(x => x && x.name === widgetName);
    if (!w) return;
    if (typeof w.setValue === "function") {
      w.setValue(nextVal, { node, canvas: app.canvas });
    } else {
      w.value = nextVal;
    }
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }


  let _stylesInjected = false;
  function injectChoreographerStyles() {
    if (_stylesInjected || document.getElementById("ssg-choreographer-styles")) return;
    _stylesInjected = true;
    const style = document.createElement("style");
    style.id = "ssg-choreographer-styles";
    style.textContent = [
      `.ssg-choreo-quick-box{display:flex;flex-direction:column;gap:6px;width:100%;padding:4px 2px;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,monospace}`,
      `.ssg-choreo-quick-row{display:flex;align-items:center;gap:4px;width:100%;min-width:0}`,
      `.ssg-choreo-select{flex:1;min-width:0;height:24px;background:#0D1117;border:1px solid #242E3D;border-radius:4px;color:#E2E8F0;font-family:monospace;font-size:9.5px;padding:0 5px;outline:none;cursor:pointer}`,
      `.ssg-choreo-select:focus{border-color:${AW_CYAN}}`,
      `.ssg-choreo-mini-btn{height:24px;min-width:22px;padding:0 5px;background:#141A23;border:1px solid #263142;border-radius:4px;color:#CBD5E1;font-family:monospace;font-size:9.5px;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}`,
      `.ssg-choreo-mini-btn:hover{border-color:${AW_CYAN};color:${AW_CYAN}}`,
      `.ssg-choreo-mini-btn:disabled{opacity:0.35;cursor:not-allowed}`,
      `.ssg-choreo-chunk-readout{flex:1;min-width:0;height:24px;background:#0A0D13;border:1px solid #1E293B;border-radius:4px;color:#E2E8F0;font-family:monospace;font-size:9px;font-weight:700;display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:0 3px;user-select:none}`,
      `.ssg-choreo-auto-adv{height:24px;padding:0 5px;border-radius:4px;border:1px solid #263142;background:#11161F;color:#94A3B8;font-family:monospace;font-size:8.5px;font-weight:700;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:3px;flex-shrink:0}`,
      `.ssg-choreo-auto-adv.on{border-color:${AW_EMERALD};background:rgba(0,255,102,0.12);color:${AW_EMERALD}}`,
      `.ssg-choreo-preview-wrap{display:flex;flex-direction:column;gap:5px;width:100%;box-sizing:border-box;padding:2px}`,
      `.ssg-choreo-video-stage{position:relative;width:100%;height:150px;background:#05070A;border:1px solid #1E293B;border-radius:5px;overflow:hidden;display:flex;align-items:center;justify-content:center}`,
      `.ssg-choreo-video-stage video{width:100%;height:100%;object-fit:contain;display:block;background:#030507}`,
      `.ssg-choreo-video-empty{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;color:#64748B;font-family:monospace;font-size:9.5px;text-align:center;padding:8px;pointer-events:none}`,
      `.ssg-choreo-video-hud{position:absolute;top:5px;left:6px;right:6px;display:flex;align-items:center;justify-content:space-between;pointer-events:none;z-index:3}`,
      `.ssg-choreo-hud-tag{background:rgba(5,8,12,0.84);border:1px solid rgba(0,225,255,0.35);color:${AW_CYAN};font-family:monospace;font-size:8.5px;font-weight:700;padding:1px 4px;border-radius:3px}`,
      `.ssg-choreo-pill-bar{display:flex;flex-direction:column;gap:3px;width:100%}`,
      `.ssg-choreo-pill-row-4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px;width:100%}`,
      `.ssg-choreo-pill-row-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3px;width:100%}`,
      `.ssg-choreo-pass-pill{height:21px;padding:0 2px;background:#0E131B;border:1px solid #1E293B;border-radius:3px;color:#94A3B8;font-family:monospace;font-size:8px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}`,
      `.ssg-choreo-sync-badge{font-family:monospace;font-size:11px;font-weight:700;padding:4px 10px;border-radius:4px;display:inline-flex;align-items:center;gap:5px;white-space:nowrap;user-select:none;letter-spacing:0.02em;border:1px solid #00E5FF;color:#00E5FF;background:rgba(0,229,255,0.14)}`,
      `.ssg-choreo-pass-pill:hover{border-color:#38BDF8;color:#F1F5F9}`,
      `.ssg-choreo-pass-pill.wired{color:#E2E8F0;border-color:#2D3C50}`,
      `.ssg-choreo-pass-pill.active-cycle{background:rgba(0,225,255,0.14);border-color:${AW_CYAN};color:${AW_CYAN}}`,
      `.ssg-choreo-pass-pill.locked{background:rgba(0,255,102,0.14);border-color:${AW_EMERALD};color:${AW_EMERALD}}`,
      `.ssg-choreo-pass-pill.dimmed,.ssg-choreo-pass-pill:disabled{opacity:0.32;cursor:not-allowed;filter:grayscale(1);color:#64748B;border-color:#1A2230}`,
      `.ssg-choreo-pass-pill.dimmed:hover,.ssg-choreo-pass-pill:disabled:hover{border-color:#1A2230;color:#64748B}`,
      `.ssg-choreo-modal-stage{display:flex;flex-direction:column;gap:10px;padding:12px 16px;overflow-y:auto;height:100%;box-sizing:border-box}`,
      `.ssg-choreo-modal-stage .ssg-deck-card{padding:10px 12px;gap:7px}`,
      `.ssg-choreo-modal-stage .ssg-deck-card-title{font-size:10.5px;margin:0}`,
      `.ssg-choreo-modal-stage .ssg-deck-row{gap:7px;flex-wrap:wrap}`,
      `.ssg-choreo-modal-stage .ssg-deck-row label{font-size:10.5px}`,
      `.ssg-choreo-top-bar{padding:8px 12px!important;gap:6px!important}`,
      `.ssg-choreo-top-controls{display:flex;align-items:center;gap:10px;flex-wrap:wrap}`,
      `.ssg-choreo-top-sel-group{display:flex;align-items:center;gap:7px;flex-shrink:0}`,
      `.ssg-choreo-arch-select{width:340px!important;flex:0 0 340px!important;min-width:300px!important;max-width:440px!important;padding:3px 8px!important;font-size:10.5px!important;height:26px}`,
      `.ssg-choreo-top-note{flex:1;min-width:220px;font-size:10px;line-height:1.3;color:#94A3B8;border-left:2px solid ${AW_CYAN};padding:2px 8px;background:rgba(15,23,42,0.55);border-radius:0 4px 4px 0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}`,
      `.ssg-choreo-grid-2col{display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:stretch}`,
      `.ssg-choreo-half-card{display:flex;flex-direction:column;min-width:0;height:100%;box-sizing:border-box}`,
      `.ssg-choreo-half-card-body{display:flex;flex-direction:column;gap:7px;flex:1;min-width:0}`,
      `.ssg-choreo-helper{font-size:10px;line-height:1.35;color:#94A3B8;background:rgba(15,23,42,0.55);border-left:2px solid ${AW_CYAN};padding:5px 8px;border-radius:0 4px 4px 0;margin-top:auto}`,
      `.ssg-choreo-dropzone{position:relative;border:1px dashed #334155;background:#070A0F;border-radius:6px;padding:12px;text-align:center;cursor:pointer;color:#CBD5E1;font-family:monospace;font-size:10.5px;flex:1 1 220px;min-height:220px;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;box-sizing:border-box}`,
      `.ssg-choreo-dropzone.has-preview{padding:0;border-style:solid;border-color:#263142;background:#030507;justify-content:space-between}`,
      `.ssg-choreo-dropzone:hover,.ssg-choreo-dropzone.dragover{border-color:${AW_CYAN};background:rgba(0,225,255,0.06);color:${AW_CYAN}}`,
      `.ssg-choreo-dropzone.has-preview:hover{background:#030507}`,
      `.ssg-choreo-dz-video-wrap{position:relative;width:100%;flex:1;min-height:180px;display:flex;align-items:center;justify-content:center;overflow:hidden;background:#030507}`,
      `.ssg-choreo-dz-video{width:100%;height:100%;object-fit:contain;display:block;background:#030507}`,
      `.ssg-choreo-dz-replace-badge{position:absolute;top:7px;right:7px;background:rgba(5,8,12,0.82);border:1px solid rgba(148,163,184,0.35);color:#CBD5E1;font-family:monospace;font-size:9px;font-weight:700;padding:2px 7px;border-radius:4px;white-space:nowrap;pointer-events:none;z-index:2}`,
      `.ssg-choreo-dz-controls{width:100%;display:flex;align-items:center;gap:6px;padding:5px 7px;background:rgba(7,10,15,0.94);border-top:1px solid #1E293B;box-sizing:border-box;cursor:default;z-index:3}`,
      `.ssg-choreo-dz-btn{height:22px;min-width:22px;padding:0 5px;background:#141A23;border:1px solid #263142;border-radius:4px;color:#E2E8F0;font-family:monospace;font-size:10px;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}`,
      `.ssg-choreo-dz-btn:hover{border-color:${AW_CYAN};color:${AW_CYAN}}`,
      `.ssg-choreo-dz-scrub{flex:1;min-width:60px;height:4px;accent-color:${AW_CYAN};cursor:pointer;margin:0}`,
      `.ssg-choreo-dz-time{font-family:monospace;font-size:9px;color:#94A3B8;white-space:nowrap;min-width:56px;text-align:right;flex-shrink:0}`,
      `.ssg-choreo-src-controls{display:flex;flex-direction:column;gap:7px;margin-top:auto;flex-shrink:0}`,
      `.ssg-choreo-section-divider{border-top:1px solid #1E293B;padding-top:8px;margin-top:4px;display:flex;flex-direction:column;gap:7px}`,
      `.ssg-choreo-dir-bar{display:flex!important;flex-direction:row!important;align-items:center!important;gap:8px!important;flex-wrap:nowrap!important;padding:6px 10px!important;flex-shrink:0}`,
      `.ssg-choreo-lib-card{display:flex;flex-direction:column;flex:1;min-height:0;overflow:hidden}`,
      `.ssg-choreo-clip-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;overflow-y:auto;padding-right:3px;flex:1;align-content:start;max-height:calc(100vh - 230px)}`,
      `.ssg-choreo-clip-item{background:#0B0F15;border:1px solid #1E293B;border-radius:6px;padding:7px 8px;display:flex;flex-direction:column;justify-content:space-between;gap:6px;min-width:0;overflow:hidden}`,
      `.ssg-choreo-clip-item.selected{border-color:${AW_CYAN};background:rgba(0,225,255,0.06)}`,
      `.ssg-choreo-clip-thumb{position:relative;width:100%;aspect-ratio:16/10;background:#030507;border:1px solid #1A2332;border-radius:4px;overflow:hidden;display:flex;align-items:center;justify-content:center;flex-shrink:0}`,
      `.ssg-choreo-clip-thumb video{width:100%;height:100%;object-fit:cover;display:block;background:#030507}`,
      `.ssg-choreo-clip-thumb-empty{position:absolute;inset:0;display:none;align-items:center;justify-content:center;font-family:monospace;font-size:8.5px;color:#475569;text-align:center;padding:4px;pointer-events:none}`,
      `.ssg-choreo-pass-row{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 8px;background:#0B0F15;border:1px solid #1E293B;border-radius:5px}`,
      `.ssg-choreo-meter-track{position:relative;width:100%;height:12px;background:#0A0E14;border:1px solid #1E293B;border-radius:6px;overflow:hidden}`,
      `.ssg-choreo-meter-fill{height:100%;border-radius:5px;transition:width 0.2s ease,background-color 0.2s ease}`,
      `.ssg-choreo-stat-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}`,
      `.ssg-choreo-stat-box{background:#0B0F15;border:1px solid #1E293B;border-radius:4px;padding:4px 8px;display:flex;flex-direction:column;gap:1px;min-width:0}`,
      `.ssg-choreo-stat-label{font-family:monospace;font-size:8.5px;color:#64748B;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}`,
      `.ssg-choreo-stat-val{font-family:monospace;font-size:10.5px;font-weight:700;color:#F1F5F9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}`,
      `@media (max-width:960px){.ssg-choreo-stat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}`,
      `@media (max-width:860px){.ssg-choreo-grid-2col{grid-template-columns:1fr}.ssg-choreo-clip-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}`
    ].join("\n");
    document.head.appendChild(style);
  }


  function getPairedSocketNode(node) {
    const ts = node?.properties?.target_socket || node?.widgets?.find(w => w.name === "target_socket")?.value;
    if (!ts || ts === "None" || ts === "Unbound" || ts === "No Sockets Available") return null;
    return getSocketNodeForChannel(ts);
  }

  function getWiredControlPasses(node) {
    const socketNode = getPairedSocketNode(node);
    const wired = new Set();
    if (socketNode && Array.isArray(socketNode.outputs)) {
      for (const p of PREVIEW_PASSES) {
        const out = socketNode.outputs.find(o => o && o.name === p.pin);
        if (out && Array.isArray(out.links) && out.links.length > 0) {
          wired.add(p.key);
        }
      }
    }
    return wired;
  }

  function resolveVideoGridForNode(node, signal = null) {
    const cfg = node.getChoreoConfig();
    const archList = node._videoArchs?.length ? node._videoArchs : FALLBACK_VIDEO_ARCHS;
    const findSpec = (key) => {
      const k = String(key || "").trim().toLowerCase();
      const fromList = archList.find(a => a.family_key === k);
      if (fromList) return fromList;
      const tax = getTaxonomySpec(k);
      if (tax && tax.is_video) {
        return {
          family_key: k,
          display_name: tax.display_name || k,
          native_fps: Number(tax.native_fps || 16),
          frame_modulo_step: Number(tax.frame_modulo_step || 4),
          frame_modulo_offset: Number(tax.frame_modulo_offset || 1),
          spatial_grid_modulo: Number(tax.spatial_grid_modulo || 16),
          has_audio_vae: Boolean(tax.has_audio_vae),
          recommended_max_frames_16gb: Number(tax.recommended_max_frames_16gb || 97)
        };
      }
      return null;
    };

    const sig = signal || SSGBusEngine.getHighwaySignal(node);
    const manualKey = String(cfg.architecture || "auto").trim().toLowerCase();
    const forceManual = Boolean(cfg.force_manual_architecture) && manualKey && manualKey !== "auto";

    if (!forceManual && sig && sig.is_bound && sig.lane !== 0 && sig.family_key) {
      const busSpec = findSpec(sig.family_key);
      if (busSpec) {
        return { spec: busSpec, source: `BUS LANE B${sig.lane ?? 1}`, sourceType: "bus", lane: sig.lane ?? 1 };
      }
    }
    if (manualKey && manualKey !== "auto") {
      const manSpec = findSpec(manualKey);
      if (manSpec) {
        return { spec: manSpec, source: "STANDALONE MANUAL", sourceType: "manual", lane: sig?.lane ?? 1 };
      }
    }
    if (sig && sig.is_bound && sig.family_key) {
      const busSpec = findSpec(sig.family_key);
      if (busSpec) {
        return { spec: busSpec, source: `BUS LANE B${sig.lane ?? 1}`, sourceType: "bus", lane: sig.lane ?? 1 };
      }
    }
    return { spec: findSpec("wan_22") || FALLBACK_VIDEO_ARCHS[0], source: "DEFAULT (WAN 2.2)", sourceType: "default", lane: sig?.lane ?? 1 };
  }

  function buildPreviewUrl(clipHash, chunkIdx, passName, customCacheDir) {
    const safePass = normalizePreviewPass(passName) || "source";
    const params = new URLSearchParams({
      clip_hash: String(clipHash || ""),
      chunk: String(Math.max(1, Number(chunkIdx) || 1)),
      pass: safePass
    });
    if (customCacheDir) params.set("cache_dir", customCacheDir);
    return `/ssg/choreographer/preview?${params.toString()}`;
  }

  function buildSourcePreviewInfo(node, cfg, localObjectUrl = "") {
    if (localObjectUrl) {
      const srcName = String(cfg.source_video || "").replace(/\\/g, "/").split("/").pop() || "Uploaded Video";
      return { url: localObjectUrl, label: srcName };
    }
    const activeClip = node.getActiveClip();
    const raw = String(cfg.source_video || "").trim();
    if (activeClip) {
      const params = new URLSearchParams({
        clip_hash: String(activeClip.clip_hash || "")
      });
      if (cfg.custom_cache_dir) params.set("cache_dir", cfg.custom_cache_dir);
      return {
        url: `/ssg/choreographer/source_preview?${params.toString()}`,
        label: activeClip.name || activeClip.clip_hash
      };
    }
    if (!raw) return null;
    const norm = raw.replace(/\\/g, "/");
    const fileName = norm.split("/").pop();
    if (!fileName) return null;
    const params = new URLSearchParams({ path: raw });
    if (cfg.custom_cache_dir) params.set("cache_dir", cfg.custom_cache_dir);
    return {
      url: `/ssg/choreographer/source_preview?${params.toString()}`,
      label: fileName
    };
  }

  function formatPlayerTime(sec) {
    const s = Math.max(0, Number.isFinite(sec) ? Math.floor(sec) : 0);
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${m}:${String(r).padStart(2, "0")}`;
  }

  app.registerExtension({
    name: "SSG.Choreographer",
    async beforeRegisterNodeDef(nodeType, nodeData) {
      if (nodeData.name !== "SSGChoreographer") return;

      injectChoreographerStyles();

      const origOnNodeCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        if (origOnNodeCreated) origOnNodeCreated.apply(this, arguments);

        const node = this;
        node.properties = node.properties || {};
        node.properties.target_socket = node.properties.target_socket || "None";
        node.properties.bypassed = Boolean(node.properties.bypassed);
        if (node.properties.auto_advance === undefined) {
          node.properties.auto_advance = true;
        }
        node.properties.choreo = Object.assign(getDefaultConfig(), node.properties.choreo || {});
        node.properties.choreo.passes = Object.assign(
          { pose: true, depth: true, canny: true, lineart: false, face_mask: false, face_video: false, person_mask: false },
          node.properties.choreo.passes || {}
        );

        node._cachedClips = [];
        node._videoArchs = [...FALLBACK_VIDEO_ARCHS];
        node._detectors = null;
        node._defaultCacheDir = "";
        node._activeCacheDir = "";
        node._vramBudget = null;
        node._liveState = null;
        node._isExtracting = false;
        node._lastLivePreviewPath = "";
        node._previewLockPass = null;
        node._previewCyclePass = "pose";
        node._previewCycleTimer = null;
        node._livePollTimer = null;
        node._executedThisRun = false;
        node._executedChunkIndex = null;
        node._executionHadError = false;
        node._lastUiChunkMeta = null;

        suppressDomManifest(node, ["bypass", "source_video", "chunk_index", "auto_advance", "deck_config"]);

        configureStandardChassis(
          node,
          {
            id: "ssg_choreographer_settings_btn",
            label: "⚙ Advanced Settings",
            onClick: () => node.openChoreographerModal()
          },
          TARGET_NODE_WIDTH
        );

        // ── Slot 0 Status Banner ──
        const statusBanner = document.createElement("div");
        statusBanner.className = "ssg-choreo-status-banner";
        statusBanner.style.cssText = "display:flex;align-items:center;justify-content:center;width:100%;height:26px;min-height:26px;max-height:26px;padding:0 8px;border-radius:4px;font-family:monospace;font-size:10px;font-weight:700;letter-spacing:0.4px;box-sizing:border-box;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;user-select:none;border:1px solid rgba(0,225,255,0.45);background:#0A0D13;color:#00E1FF;";
        statusBanner.textContent = "NOMINAL";
        const bannerW = node.addDOMWidget("ssg_choreographer_status_banner", "custom", statusBanner, {
          serialize: false,
          hideOnZoom: false
        });
        if (bannerW) bannerW.computeSize = (w) => [w || TARGET_NODE_WIDTH, 34];
        node._statusBanner = statusBanner;

        // ── 2 Essential Node-Face Quick Controls (Clip Selector + Chunk/Auto-Advance) ──
        const quickBox = document.createElement("div");
        quickBox.className = "ssg-choreo-quick-box";
        applyLiteGraphGuard(quickBox);

        const clipRow = document.createElement("div");
        clipRow.className = "ssg-choreo-quick-row";
        const clipSelect = document.createElement("select");
        clipSelect.className = "ssg-choreo-select";
        clipSelect.title = "Switch directly between cached clips or your active source video";
        clipSelect.innerHTML = `<option value="">-- Select Cached Clip --</option>`;
        clipSelect.addEventListener("change", () => {
          const val = clipSelect.value;
          const cfg = node.getChoreoConfig();
          const match = node._cachedClips.find(c => c.clip_hash === val);
          if (match) {
            cfg.active_clip_hash = match.clip_hash;
            cfg.source_video = match.clip_hash;
            node.setChunkIndex(Math.min(node.getChunkIndex(), Math.max(1, match.chunk_count || 1)));
          } else {
            cfg.active_clip_hash = "";
            cfg.source_video = val;
          }
          node.onEngineSync();
          node.refreshPreviewVideo(true);
        });
        const refreshClipsBtn = document.createElement("button");
        refreshClipsBtn.className = "ssg-choreo-mini-btn";
        refreshClipsBtn.textContent = "↻";
        refreshClipsBtn.title = "Rescan cached clip library from disk";
        refreshClipsBtn.addEventListener("click", () => node.fetchLibraryData());
        clipRow.appendChild(clipSelect);
        clipRow.appendChild(refreshClipsBtn);

        const chunkRow = document.createElement("div");
        chunkRow.className = "ssg-choreo-quick-row";
        const prevBtn = document.createElement("button");
        prevBtn.className = "ssg-choreo-mini-btn";
        prevBtn.textContent = "◀";
        prevBtn.title = "Previous chunk";
        prevBtn.addEventListener("click", () => node.stepChunk(-1));

        const chunkReadout = document.createElement("div");
        chunkReadout.className = "ssg-choreo-chunk-readout";
        chunkReadout.textContent = "Chunk 1 of 1";
        chunkReadout.title = "Active chunk index out of total chunks for the selected clip";

        const nextBtn = document.createElement("button");
        nextBtn.className = "ssg-choreo-mini-btn";
        nextBtn.textContent = "▶";
        nextBtn.title = "Next chunk";
        nextBtn.addEventListener("click", () => node.stepChunk(1));

        const autoAdvBtn = document.createElement("button");
        autoAdvBtn.className = "ssg-choreo-auto-adv on";
        autoAdvBtn.textContent = "AUTO-ADV: ON";
        autoAdvBtn.title = "Auto-Advance: automatically increment Chunk Index after each completed run";
        autoAdvBtn.addEventListener("click", () => {
          node.setAutoAdvance(!node.getAutoAdvance());
        });

        chunkRow.appendChild(prevBtn);
        chunkRow.appendChild(chunkReadout);
        chunkRow.appendChild(nextBtn);
        chunkRow.appendChild(autoAdvBtn);
        quickBox.appendChild(clipRow);
        quickBox.appendChild(chunkRow);

        const quickW = node.addDOMWidget("ssg_choreographer_quick_controls", "custom", quickBox, {
          serialize: false,
          hideOnZoom: false
        });
        if (quickW) quickW.computeSize = (w) => [w || TARGET_NODE_WIDTH, 64];

        // ── Bottom Native Video Preview (Single Player + Active-Pass Switcher Pill Bar) ──
        const previewWrap = document.createElement("div");
        previewWrap.className = "ssg-choreo-preview-wrap";
        applyLiteGraphGuard(previewWrap);

        const videoStage = document.createElement("div");
        videoStage.className = "ssg-choreo-video-stage";

        const videoEl = document.createElement("video");
        videoEl.autoplay = true;
        videoEl.loop = true;
        videoEl.muted = true;
        videoEl.playsInline = true;
        videoEl.preload = "auto";
        videoEl.style.display = "none";
        videoEl.addEventListener("error", () => {
          if (!node._preview || !node._preview.currentUrl) return;
          videoEl.style.display = "none";
          emptyEl.style.display = "flex";
          const span = emptyEl.querySelector("span:last-child");
          if (span) span.textContent = "Preview failed to load or decode";
        });
        videoEl.addEventListener("loadeddata", () => {
          if (!node._preview || !node._preview.currentUrl) return;
          videoEl.style.display = "block";
          emptyEl.style.display = "none";
        });

        const emptyEl = document.createElement("div");
        emptyEl.className = "ssg-choreo-video-empty";
        emptyEl.innerHTML = `<span>SECURITY-CAMERA PREVIEW</span><span style="opacity:0.75">Open ⚙ Advanced Settings to select or upload a reference video</span>`;

        const hudOverlay = document.createElement("div");
        hudOverlay.className = "ssg-choreo-video-hud";
        const hudLeft = document.createElement("span");
        hudLeft.className = "ssg-choreo-hud-tag";
        hudLeft.textContent = "AUTO";
        const hudRight = document.createElement("span");
        hudRight.className = "ssg-choreo-hud-tag";
        hudRight.textContent = "C1/1";
        hudOverlay.appendChild(hudLeft);
        hudOverlay.appendChild(hudRight);

        videoStage.appendChild(videoEl);
        videoStage.appendChild(emptyEl);
        videoStage.appendChild(hudOverlay);

        const pillBar = document.createElement("div");
        pillBar.className = "ssg-choreo-pill-bar";
        const pillRow1 = document.createElement("div");
        pillRow1.className = "ssg-choreo-pill-row-4";
        const pillRow2 = document.createElement("div");
        pillRow2.className = "ssg-choreo-pill-row-3";
        pillBar.appendChild(pillRow1);
        pillBar.appendChild(pillRow2);
        const pills = {};

        const makePill = (rowEl, key, label, title) => {
          const btn = document.createElement("button");
          btn.className = "ssg-choreo-pass-pill";
          btn.textContent = label;
          btn.title = title;
          btn.addEventListener("click", () => {
            if (key === "auto") {
              node._previewLockPass = null;
            } else {
              const eligible = node.getEligiblePreviewPasses();
              if (!eligible.includes(key) && node._previewLockPass !== key) return;
              if (node._previewLockPass === key) {
                node._previewLockPass = null;
              } else {
                node._previewLockPass = key;
                node._previewCyclePass = key;
              }
            }
            node.updatePillBarVisuals();
            node.refreshPreviewVideo(true);
            node.ensureSecurityCamTimer();
          });
          rowEl.appendChild(btn);
          pills[key] = btn;
        };

        makePill(pillRow1, "auto", "AUTO", "Security-Camera Mode: automatically rotates through wired/available video tracks every ~2.5s");
        makePill(pillRow1, "source", "SOURCE", "Lock preview to aligned source video (click again to resume AUTO)");
        makePill(pillRow1, "pose", "POSE", "Lock preview to DWPose skeleton pass (click again to resume AUTO)");
        makePill(pillRow1, "depth", "DEPTH", "Lock preview to Depth Anything V2 pass (click again to resume AUTO)");
        makePill(pillRow2, "canny", "CANNY", "Lock preview to Canny edge pass (click again to resume AUTO)");
        makePill(pillRow2, "lineart", "LINEART", "Lock preview to LineArt pass (click again to resume AUTO)");
        makePill(pillRow2, "face_video", "FACE", "Lock preview to cropped 512x512 face video pass (click again to resume AUTO)");

        previewWrap.appendChild(videoStage);
        previewWrap.appendChild(pillBar);

        const previewW = node.addDOMWidget("ssg_choreographer_preview", "custom", previewWrap, {
          serialize: false,
          hideOnZoom: false
        });
        if (previewW) previewW.computeSize = (w) => [w || TARGET_NODE_WIDTH, 210];
        node._preview = { videoEl, emptyEl, hudLeft, hudRight, pills, currentUrl: "" };

        node.reorderWidgets = () => {
          if (!Array.isArray(node.widgets)) return;
          const sockW = node.widgets.find(w => w.name === "target_socket");
          const btnW = node.widgets.find(w => w.ssg_id === "ssg_choreographer_settings_btn");
          const bW = node.widgets.find(w => w.name === "ssg_choreographer_status_banner");
          const qW = node.widgets.find(w => w.name === "ssg_choreographer_quick_controls");
          const pW = node.widgets.find(w => w.name === "ssg_choreographer_preview");
          const core = new Set([sockW, btnW, bW, qW, pW]);
          const hidden = node.widgets.filter(w => !core.has(w));
          node.widgets = [sockW, btnW, bW, qW, pW, ...hidden].filter(Boolean);
        };

        node.recalculateSize = function () {
          const totalH = 388;
          node.size = [TARGET_NODE_WIDTH, totalH];
          if (typeof node.setSize === "function") node.setSize([TARGET_NODE_WIDTH, totalH]);
          node.setDirtyCanvas?.(true, true);
        };
        node.computeSize = () => [TARGET_NODE_WIDTH, 388];

        node.isBypassed = function () {
          return Boolean(this.properties?.bypassed) || isNodeHardBypassed(this);
        };
        node.setBypassed = function (val) {
          const next = Boolean(val);
          this.properties.bypassed = next;
          setWidgetValue(this, "bypass", next);
          if (!next) clearHardBypassState(this);
          this.onEngineSync();
          if (typeof window.SSG_updateHUDState === "function") window.SSG_updateHUDState(app);
        };

        node._ui = { clipSelect, prevBtn, nextBtn, chunkReadout, autoAdvBtn };


        node.getHUDModeBadge = function () {
          const isByp = node.isBypassed();
          const clip = node.getActiveClip();
          const total = Math.max(1, clip?.chunk_count || 1);
          const cur = Math.max(1, Math.min(total, node.getChunkIndex()));
          const adv = node.getAutoAdvance();
          return [
            {
              type: "toggle",
              text: isByp ? "BYPASS" : "ACTIVE",
              color: isByp ? AW_AMBER : AW_EMERALD,
              bgColor: isByp ? "rgba(245,158,11,0.15)" : "rgba(0,255,102,0.15)",
              title: isByp ? "Choreographer Bypassed (Click to activate)" : "Choreographer Active (Click to bypass)",
              onToggle: () => node.setBypassed(!node.isBypassed())
            },
            {
              type: "toggle",
              text: `C${cur}/${total}`,
              color: AW_CYAN,
              bgColor: "rgba(0,225,255,0.12)",
              title: `Active Chunk ${cur} of ${total} (Click to step next)`,
              onToggle: () => node.stepChunk(cur >= total ? -(total - 1) : 1)
            },
            {
              type: "toggle",
              text: adv ? "ADV:ON" : "ADV:OFF",
              color: adv ? AW_EMERALD : "#94A3B8",
              bgColor: adv ? "rgba(0,255,102,0.12)" : "rgba(148,163,184,0.10)",
              title: "Toggle Auto-Advance for sequential multi-chunk runs",
              onToggle: () => node.setAutoAdvance(!node.getAutoAdvance())
            }
          ];
        };

        node._busUnsub = SSGBusEngine.subscribeToBus(node, (sig) => {
          node.onEngineSync(sig);
          if (typeof node._modalSyncBadgeUpdate === "function") {
            node._modalSyncBadgeUpdate(sig);
          }
        });

        node._onNetUpdated = (e) => {
          if (!isEventForNodeCanvas(node, e)) return;
          node.updatePillBarVisuals();
          node.updateStatusBanner();
        };
        window.addEventListener("ssg:network_updated", node._onNetUpdated);

        const _extractEventNodeId = (detail) => {
          if (detail === null || detail === undefined) return null;
          const raw = (typeof detail === "object")
            ? (detail.node ?? detail.display_node ?? detail.id ?? null)
            : detail;
          if (raw === null || raw === undefined) return null;
          const s = String(raw);
          return s.includes(":") ? s.split(":").pop() : s;
        };

        node._onApiExecStart = () => {
          node._executionHadError = false;
          node._executedChunkIndex = null;
          node._lastUiChunkMeta = null;
        };
        node._onApiExecuting = (e) => {
          const cleanExec = _extractEventNodeId(e?.detail);
          if (cleanExec === null) {
            node.handleExecutionFinished(!node._executionHadError);
            return;
          }
          const socketNode = getPairedSocketNode(node);
          if (cleanExec === String(node.id) || (socketNode && cleanExec === String(socketNode.id))) {
            node._executedThisRun = true;
            if (node._executedChunkIndex === null) {
              node._executedChunkIndex = node.getChunkIndex();
            }
            node.startLiveExtractionPolling();
          }
        };
        node._onApiExecuted = (e) => {
          const cleanExec = _extractEventNodeId(e?.detail);
          if (cleanExec === String(node.id)) {
            node._executedThisRun = true;
            const info = e?.detail?.output?.ssg_choreo?.[0];
            if (info && typeof info === "object") {
              node._lastUiChunkMeta = info;
              if (Number.isFinite(Number(info.chunk_index))) {
                node._executedChunkIndex = Math.max(1, Math.round(Number(info.chunk_index)));
              }
            } else if (node._executedChunkIndex === null) {
              node._executedChunkIndex = node.getChunkIndex();
            }
          }
        };
        node._onApiExecSuccess = () => node.handleExecutionFinished(true);
        node._onApiExecFail = () => {
          node._executionHadError = true;
          node.handleExecutionFinished(false);
        };

        api.addEventListener("execution_start", node._onApiExecStart);
        api.addEventListener("executing", node._onApiExecuting);
        api.addEventListener("executed", node._onApiExecuted);
        api.addEventListener("execution_success", node._onApiExecSuccess);
        api.addEventListener("execution_error", node._onApiExecFail);
        api.addEventListener("execution_interrupted", node._onApiExecFail);

        ensureModelMatrixLoaded().then(() => node.onEngineSync());
        node.onEngineSync();
        node._ssgFactoryReset = async () => {
          node.stopLiveExtractionPolling?.();
          node._executedThisRun = false;
          node._lastLivePreviewPath = "";
          node._previewLockPass = null;
          node.properties = node.properties || {};
          node.properties.choreo = getDefaultConfig();
          node.setChunkIndex?.(1);
          node.setAutoAdvance?.(true);
          await node.fetchVramBudget?.();
          if (node._vramBudget?.recommended_max_frames) {
            node.properties.choreo.max_frames = node._vramBudget.recommended_max_frames;
          }
          node.onEngineSync?.();
          node.refreshPreviewVideo?.(true);
          node.updatePillBarVisuals?.();
          node.updateStatusBanner?.();
          node.setDirtyCanvas?.(true, true);
        };
        node._ssgMatrixReset = async () => {
          const cfg = node.getChoreoConfig?.();
          if (cfg) {
            cfg.architecture = "auto";
            cfg.force_manual_architecture = false;
            await node.fetchVramBudget?.();
            if (node._vramBudget?.recommended_max_frames) {
              cfg.max_frames = node._vramBudget.recommended_max_frames;
            }
          }
          node.onEngineSync?.();
          node.updatePillBarVisuals?.();
          node.updateStatusBanner?.();
          node.setDirtyCanvas?.(true, true);
        };
        node.reorderWidgets();
        node.recalculateSize();
        node.fetchLibraryData();
        node.ensureSecurityCamTimer();
      };

      const origOnSerialize = nodeType.prototype.onSerialize;
      nodeType.prototype.onSerialize = function (o) {
        if (origOnSerialize) origOnSerialize.apply(this, arguments);
        o.properties = o.properties || {};
        o.properties.bypassed = Boolean(this.properties?.bypassed);
        o.properties.choreo = this.getChoreoConfig();
      };

      const origOnConfigure = nodeType.prototype.onConfigure;
      nodeType.prototype.onConfigure = function () {
        if (origOnConfigure) origOnConfigure.apply(this, arguments);
        const deckW = this.widgets?.find(w => w.name === "deck_config");
        if (deckW && typeof deckW.value === "string" && deckW.value.trim().startsWith("{")) {
          try {
            const parsed = JSON.parse(deckW.value);
            if (parsed && typeof parsed === "object") {
              this.properties.choreo = Object.assign(getDefaultConfig(), this.properties.choreo || {}, parsed);
              this.properties.choreo.passes = Object.assign(
                { pose: true, depth: true, canny: true, lineart: false, face_mask: false, face_video: false, person_mask: false },
                parsed.passes || this.properties.choreo.passes || {}
              );
              if (typeof parsed.bypassed === "boolean" && this.properties.bypassed === undefined) {
                this.properties.bypassed = parsed.bypassed;
              }
            }
          } catch (_) {}
        }
        this.properties.bypassed = Boolean(this.properties?.bypassed);
        this.onEngineSync();
        this.reorderWidgets?.();
        this.recalculateSize?.();
        this.fetchLibraryData();
        this.ensureSecurityCamTimer();
      };

      const origOnRemoved = nodeType.prototype.onRemoved;
      nodeType.prototype.onRemoved = function () {
        this.stopSecurityCamTimer?.();
        this.stopLiveExtractionPolling?.();
        if (typeof this._busUnsub === "function") {
          this._busUnsub();
          this._busUnsub = null;
        }
        if (this._onNetUpdated) {
          window.removeEventListener("ssg:network_updated", this._onNetUpdated);
          this._onNetUpdated = null;
        }
        if (this._onApiExecStart) {
          api.removeEventListener("execution_start", this._onApiExecStart);
          this._onApiExecStart = null;
        }
        if (this._onApiExecuting) {
          api.removeEventListener("executing", this._onApiExecuting);
          this._onApiExecuting = null;
        }
        if (this._onApiExecuted) {
          api.removeEventListener("executed", this._onApiExecuted);
          this._onApiExecuted = null;
        }
        if (this._onApiExecSuccess) {
          api.removeEventListener("execution_success", this._onApiExecSuccess);
          this._onApiExecSuccess = null;
        }
        if (this._onApiExecFail) {
          api.removeEventListener("execution_error", this._onApiExecFail);
          api.removeEventListener("execution_interrupted", this._onApiExecFail);
          this._onApiExecFail = null;
        }
        if (origOnRemoved) origOnRemoved.apply(this, arguments);
      };

      nodeType.prototype.getChoreoConfig = function () {
        this.properties = this.properties || {};
        if (!this.properties.choreo) {
          this.properties.choreo = getDefaultConfig();
        }
        if (!this.properties.choreo.passes) {
          this.properties.choreo.passes = { pose: true, depth: true, canny: true, lineart: false, face_mask: false, face_video: false, person_mask: false };
        } else {
          if (this.properties.choreo.passes.face_video === undefined) this.properties.choreo.passes.face_video = false;
          if (this.properties.choreo.passes.person_mask === undefined) this.properties.choreo.passes.person_mask = false;
        }
        return this.properties.choreo;
      };

      nodeType.prototype.getActiveClip = function () {
        const cfg = this.getChoreoConfig();
        const key = String(cfg.active_clip_hash || cfg.source_video || "").trim();
        if (!key) return null;
        return this._cachedClips.find(c => c.clip_hash === key) || null;
      };

      nodeType.prototype.getChunkIndex = function () {
        const w = this.widgets?.find(x => x.name === "chunk_index");
        const val = Number(this.properties?.chunk_index ?? w?.value ?? 1);
        return Math.max(1, Number.isFinite(val) ? Math.round(val) : 1);
      };

      nodeType.prototype.setChunkIndex = function (nextIdx) {
        const clip = this.getActiveClip();
        const maxChunks = Math.max(1, clip?.chunk_count || 9999);
        const clamped = Math.max(1, Math.min(maxChunks, Math.round(Number(nextIdx) || 1)));
        this.properties.chunk_index = clamped;
        setWidgetValue(this, "chunk_index", clamped);
        this.updateQuickControls();
        this.updateStatusBanner();
        this.refreshPreviewVideo(true);
        if (typeof window.SSG_updateHUDState === "function") window.SSG_updateHUDState(app);
      };

      nodeType.prototype.stepChunk = function (delta) {
        const clip = this.getActiveClip();
        const total = Math.max(1, clip?.chunk_count || 1);
        const next = Math.max(1, Math.min(total, this.getChunkIndex() + delta));
        this.setChunkIndex(next);
      };

      nodeType.prototype.getAutoAdvance = function () {
        const w = this.widgets?.find(x => x.name === "auto_advance");
        if (this.properties?.auto_advance !== undefined) return Boolean(this.properties.auto_advance);
        if (w?.value !== undefined) return Boolean(w.value);
        return true;
      };

      nodeType.prototype.setAutoAdvance = function (val) {
        const next = Boolean(val);
        this.properties.auto_advance = next;
        setWidgetValue(this, "auto_advance", next);
        this.updateQuickControls();
        this.onEngineSync();
        if (typeof window.SSG_updateHUDState === "function") window.SSG_updateHUDState(app);
      };

      nodeType.prototype.onEngineSync = function (signal = null) {
        const node = this;
        const cfg = node.getChoreoConfig();
        const resolved = resolveVideoGridForNode(node, signal);
        const socketNode = getPairedSocketNode(node);
        const lane = (socketNode?.properties?.bus_lane !== undefined)
          ? socketNode.properties.bus_lane
          : (resolved.lane ?? 1);

        cfg.max_frames = snapFrameCount(
          cfg.max_frames || resolved.spec.recommended_max_frames_16gb || 97,
          resolved.spec.frame_modulo_step,
          resolved.spec.frame_modulo_offset
        );

        const activeSource = String(cfg.active_clip_hash || cfg.source_video || "").trim();
        setWidgetValue(node, "source_video", activeSource);
        setWidgetValue(node, "bypass", Boolean(node.properties.bypassed));
        setWidgetValue(node, "chunk_index", node.getChunkIndex());
        setWidgetValue(node, "auto_advance", node.getAutoAdvance());

        const payload = Object.assign({}, cfg, {
          bus_lane: lane,
          bypassed: Boolean(node.properties.bypassed),
          resolved_architecture: resolved.spec.family_key,
          target_fps: resolved.spec.native_fps
        });
        setWidgetValue(node, "deck_config", JSON.stringify(payload));

        node.updateQuickControls();
        node.updateStatusBanner(signal);
        node.updatePillBarVisuals();
        applyHardBypassVisualState(node);
        node.setDirtyCanvas?.(true, true);
      };

      nodeType.prototype.updateQuickControls = function () {
        if (!this._ui) return;
        const { clipSelect, prevBtn, nextBtn, chunkReadout, autoAdvBtn } = this._ui;
        const cfg = this.getChoreoConfig();
        const curVal = String(cfg.active_clip_hash || cfg.source_video || "").trim();

        const options = [`<option value="">-- Select Cached Clip --</option>`];
        const hasMatchInCache = this._cachedClips.some(c => c.clip_hash === curVal);
        if (curVal && !hasMatchInCache) {
          const shortSrc = curVal.replace(/\\/g, "/").split("/").pop();
          options.push(`<option value="${escapeHtml(curVal)}" selected>[SOURCE] ${escapeHtml(shortSrc)}</option>`);
        }
        for (const c of this._cachedClips) {
          const sel = c.clip_hash === curVal ? "selected" : "";
          const label = `${c.name} (${c.resolution} • ${Math.round(c.fps)}fps • ${c.chunk_count}c)`;
          options.push(`<option value="${escapeHtml(c.clip_hash)}" ${sel}>${escapeHtml(label)}</option>`);
        }
        clipSelect.innerHTML = options.join("");
        clipSelect.value = curVal;

        const clip = this.getActiveClip();
        let total, cur;
        if (this._isExtracting && Number(this._liveState?.total_chunks) > 0) {
          total = Math.max(1, Number(this._liveState.total_chunks) || 1);
          cur = Math.max(1, Math.min(total, Number(this._liveState.current_chunk) || 1));
        } else {
          total = Math.max(1, clip?.chunk_count || 1);
          cur = Math.max(1, Math.min(total, this.getChunkIndex()));
        }
        chunkReadout.textContent = `Chunk ${cur} of ${total}`;

        prevBtn.disabled = cur <= 1;
        nextBtn.disabled = cur >= total;

        const adv = this.getAutoAdvance();
        autoAdvBtn.classList.toggle("on", adv);
        autoAdvBtn.textContent = adv ? "AUTO-ADV: ON" : "AUTO-ADV: OFF";
      };

      nodeType.prototype.updateStatusBanner = function (signal = null) {
        const banner = this._statusBanner;
        if (!banner) return;
        const setB = (text, color, border, title = null) => {
          banner.textContent = text;
          banner.title = title || text;
          banner.style.color = color;
          banner.style.borderColor = border;
        };
        if (this.isBypassed()) {
          return setB("BYPASSED", AW_AMBER, "rgba(245,158,11,0.45)");
        }
        const missingWeights = Array.isArray(this._liveState?.missing_weights)
          ? this._liveState.missing_weights.filter(Boolean)
          : [];
        const missingTitle = missingWeights.length > 0
          ? `Missing detector weights (${missingWeights.join(", ")}). Download manually or enable "Auto-Fetch Missing Detector Weights" in Advanced Settings.`
          : null;
        if (this._isExtracting && this._liveState) {
          const msg = this._liveState.message || `EXTRACTING C${this._liveState.current_chunk || 1}/${this._liveState.total_chunks || "?"}`;
          return setB(msg.toUpperCase(), AW_CYAN, "rgba(0,225,255,0.55)", missingTitle);
        }
        const socketNode = getPairedSocketNode(this);
        if (!socketNode) {
          return setB("UNPAIRED — ASSIGN SMART SOCKET", AW_AMBER, "rgba(245,158,11,0.45)");
        }
        if (missingWeights.length > 0) {
          const shortList = missingWeights.map(w => String(w).toUpperCase()).join(",");
          return setB(`MISSING WEIGHTS: ${shortList}`, AW_AMBER, "rgba(245,158,11,0.5)", missingTitle);
        }
        const cfg = this.getChoreoConfig();
        const clip = this.getActiveClip();
        if (cfg.force_reextract && (clip || cfg.source_video)) {
          return setB("RE-EXTRACT ARMED ON NEXT RUN", AW_AMBER, "rgba(245,158,11,0.5)");
        }
        if (clip) {
          const cur = Math.min(clip.chunk_count || 1, this.getChunkIndex());
          return setB(`CACHED PLAYBACK • C${cur}/${clip.chunk_count || 1}`, AW_EMERALD, "rgba(0,255,102,0.45)");
        }
        if (cfg.source_video) {
          const resolved = resolveVideoGridForNode(this, signal);
          return setB(`NOMINAL • READY (${resolved.spec.display_name})`, AW_EMERALD, "rgba(0,255,102,0.45)");
        }
        setB("NO SOURCE VIDEO SELECTED", AW_AMBER, "rgba(245,158,11,0.45)");
      };

      nodeType.prototype.getEligiblePreviewPasses = function () {
        const clip = this.getActiveClip();
        const cfg = this.getChoreoConfig();
        if (!clip && !cfg.source_video && !this._isExtracting) return [];
        const avail = [];
        if (clip) {
          if (clip.has_source_video) avail.push("source");
          const passSet = new Set(
            (clip.available_passes || []).map(normalizePreviewPass).filter(Boolean)
          );
          for (const p of PREVIEW_PASSES) {
            if (p.key !== "source" && passSet.has(p.key)) avail.push(p.key);
          }
        } else {
          if (cfg.source_video) avail.push("source");
          for (const p of PREVIEW_PASSES) {
            if (p.key !== "source" && Boolean(cfg.passes?.[p.key])) avail.push(p.key);
          }
        }

        const wired = getWiredControlPasses(this);
        if (wired.size > 0) {
          const wiredAvail = avail.filter(p => wired.has(p));
          if (wiredAvail.length > 0) return wiredAvail;
        }
        if (avail.length > 0) return avail;
        return (clip?.has_source_video || cfg.source_video) ? ["source"] : [];
      };

      nodeType.prototype.updatePillBarVisuals = function () {
        if (!this._preview?.pills) return;
        const { pills } = this._preview;
        const clip = this.getActiveClip();
        const cfg = this.getChoreoConfig();
        const availSet = new Set();
        if (clip) {
          if (clip.has_source_video) availSet.add("source");
          for (const rawPass of (clip.available_passes || [])) {
            const norm = normalizePreviewPass(rawPass);
            if (norm) availSet.add(norm);
          }
        } else if (cfg.source_video || this._isExtracting) {
          if (cfg.source_video) availSet.add("source");
          for (const p of PREVIEW_PASSES) {
            if (p.key !== "source" && Boolean(cfg.passes?.[p.key])) availSet.add(p.key);
          }
        }

        const wired = getWiredControlPasses(this);
        const locked = normalizePreviewPass(this._previewLockPass) || null;
        if (this._previewLockPass && !locked) this._previewLockPass = null;
        const curPass = normalizePreviewPass(this._previewCyclePass) || null;

        pills.auto.className = `ssg-choreo-pass-pill ${!locked ? "active-cycle" : ""}`;
        for (const p of PREVIEW_PASSES) {
          const btn = pills[p.key];
          if (!btn) continue;
          const isWired = wired.has(p.key);
          const isAvail = availSet.has(p.key);
          const isLocked = locked === p.key;
          const isCycling = !locked && curPass === p.key && isAvail;
          const isDimmed = !isAvail || (wired.size > 0 && !isWired && !isLocked);

          btn.className = "ssg-choreo-pass-pill";
          if (isWired && isAvail) btn.classList.add("wired");
          if (isLocked) btn.classList.add("locked");
          else if (isCycling) btn.classList.add("active-cycle");
          if (isDimmed) btn.classList.add("dimmed");
          btn.disabled = !isAvail && !isLocked;

          const wireNote = isWired ? "Wired on Smart Socket" : "Not wired on Smart Socket";
          const availNote = clip
            ? (isAvail ? "Cached in clip" : "Not extracted in this clip")
            : (isAvail ? "Enabled in run config" : "Disabled / no source");
          btn.title = isAvail
            ? `${p.label} (${wireNote} • ${availNote}) — Click to lock; click again for AUTO`
            : `${p.label} (${availNote}) — Unavailable / skipped by AUTO`;
        }
      };

      nodeType.prototype.refreshPreviewVideo = function (forceReload = false) {
        if (!this._preview) return;
        const { videoEl, emptyEl, hudLeft, hudRight } = this._preview;
        const cfg = this.getChoreoConfig();

        if (this._isExtracting && this._liveState?.live_preview_path) {
          const previewPath = String(this._liveState.live_preview_path);
          let livePass = normalizePreviewPass(this._liveState.live_preview_pass);
          if (!livePass) {
            const m = previewPath.match(/chunk_\d+_([a-z0-9_]+)\.[^.\\/]+$/i);
            if (m) livePass = normalizePreviewPass(m[1]);
          }
          if (livePass && !isMaskPreviewPath(previewPath)) {
            const liveUrl = `/ssg/choreographer/preview?clip_hash=live&t=${encodeURIComponent(this._liveState.updated_at || Date.now())}`;
            const liveLabel = PREVIEW_PASSES.find(p => p.key === livePass)?.label || livePass.toUpperCase();
            const liveChunk = this._liveState.live_preview_chunk || this._liveState.current_chunk || 1;
            this._previewCyclePass = livePass;
            hudLeft.textContent = `LIVE • ${liveLabel}`;
            hudRight.textContent = `C${liveChunk}/${this._liveState.total_chunks || "?"}`;
            this.updatePillBarVisuals();
            if (forceReload || this._preview.currentUrl !== liveUrl) {
              this._preview.currentUrl = liveUrl;
              videoEl.src = liveUrl;
              videoEl.style.display = "block";
              emptyEl.style.display = "none";
              videoEl.play?.().catch(() => {});
            }
          } else {
            this.updatePillBarVisuals();
          }
          return;
        }

        const clip = this.getActiveClip();
        if (!clip) {
          if (this._preview.currentUrl) {
            videoEl.pause?.();
            videoEl.removeAttribute("src");
            videoEl.load?.();
            this._preview.currentUrl = "";
          }
          videoEl.style.display = "none";
          emptyEl.style.display = "flex";
          const safeLock = normalizePreviewPass(this._previewLockPass);
          hudLeft.textContent = safeLock ? `LOCK • ${safeLock.toUpperCase()}` : "AUTO";
          hudRight.textContent = "NO CACHE";
          this.updatePillBarVisuals();
          return;
        }

        const eligible = this.getEligiblePreviewPasses();
        if (eligible.length === 0) {
          if (this._preview.currentUrl) {
            videoEl.pause?.();
            videoEl.removeAttribute("src");
            videoEl.load?.();
            this._preview.currentUrl = "";
          }
          videoEl.style.display = "none";
          emptyEl.style.display = "flex";
          hudLeft.textContent = "AUTO";
          hudRight.textContent = "NO VIDEO PASS";
          this.updatePillBarVisuals();
          return;
        }

        let safeLock = normalizePreviewPass(this._previewLockPass);
        if (safeLock && !eligible.includes(safeLock)) {
          safeLock = "";
          this._previewLockPass = null;
        }
        const curCycle = normalizePreviewPass(this._previewCyclePass);
        const chosenPass = safeLock || (curCycle && eligible.includes(curCycle) ? curCycle : eligible[0]);
        this._previewCyclePass = chosenPass;
        const chunkIdx = Math.max(1, Math.min(clip.chunk_count || 1, this.getChunkIndex()));
        const url = buildPreviewUrl(clip.clip_hash, chunkIdx, chosenPass, cfg.custom_cache_dir);

        const passLabel = (PREVIEW_PASSES.find(p => p.key === chosenPass)?.label || chosenPass.toUpperCase());
        hudLeft.textContent = `${safeLock ? "LOCK" : "AUTO"} • ${passLabel}`;
        hudRight.textContent = `C${chunkIdx}/${clip.chunk_count || 1}`;
        this.updatePillBarVisuals();

        if (forceReload || this._preview.currentUrl !== url) {
          this._preview.currentUrl = url;
          videoEl.src = url;
          videoEl.style.display = "block";
          emptyEl.style.display = "none";
          videoEl.play?.().catch(() => {});
        }
      };

      nodeType.prototype.stopSecurityCamTimer = function () {
        if (this._previewCycleTimer) {
          clearInterval(this._previewCycleTimer);
          this._previewCycleTimer = null;
        }
      };

      nodeType.prototype.ensureSecurityCamTimer = function () {
        this.stopSecurityCamTimer();
        if (this._previewLockPass) return;
        this._previewCycleTimer = setInterval(() => {
          if (!this.graph) {
            this.stopSecurityCamTimer();
            return;
          }
          if (this._isExtracting || this._previewLockPass) return;
          const eligible = this.getEligiblePreviewPasses();
          if (eligible.length === 0) {
            this._previewCyclePass = "";
            this.updatePillBarVisuals();
            return;
          }
          if (eligible.length === 1) {
            this._previewCyclePass = eligible[0];
            this.updatePillBarVisuals();
            return;
          }
          const curCycle = normalizePreviewPass(this._previewCyclePass);
          const idx = eligible.indexOf(curCycle);
          this._previewCyclePass = idx === -1 ? eligible[0] : eligible[(idx + 1) % eligible.length];
          this.refreshPreviewVideo(false);
        }, SECURITY_CAM_INTERVAL_MS);
      };

      nodeType.prototype.stopLiveExtractionPolling = function () {
        if (this._livePollTimer) {
          clearInterval(this._livePollTimer);
          this._livePollTimer = null;
        }
        this._isExtracting = false;
      };

      nodeType.prototype.startLiveExtractionPolling = function () {
        this.stopLiveExtractionPolling();
        this._isExtracting = true;
        const pollOnce = async () => {
          try {
            const res = await fetch("/ssg/choreographer/status");
            if (!res.ok) return;
            const data = await res.json();
            if (data?.detectors) this._detectors = data.detectors;
            const live = data?.live || null;
            this._liveState = live;
            if (live && live.state === "extracting") {
              this._isExtracting = true;
              const chunkSig = `${live.current_chunk || 0}/${live.total_chunks || 0}`;
              if (chunkSig !== this._lastLiveChunkSig) {
                this._lastLiveChunkSig = chunkSig;
                this.updateQuickControls();
              }
              this.updateStatusBanner();
              let livePass = normalizePreviewPass(live.live_preview_pass);
              if (!livePass && live.live_preview_path) {
                const m = String(live.live_preview_path).match(/chunk_\d+_([a-z0-9_]+)\.[^.\\/]+$/i);
                if (m) livePass = normalizePreviewPass(m[1]);
              }
              if (
                livePass &&
                live.live_preview_path &&
                !isMaskPreviewPath(live.live_preview_path) &&
                live.live_preview_path !== this._lastLivePreviewPath
              ) {
                this._lastLivePreviewPath = live.live_preview_path;
                this.refreshPreviewVideo(true);
              }
            }
          } catch (_) {}
        };
        pollOnce();
        this._livePollTimer = setInterval(pollOnce, LIVE_STATUS_POLL_MS);
      };

      nodeType.prototype.handleExecutionFinished = async function (shouldAdvance = true) {
        const ran = this._executedThisRun;
        const baseChunk = this._executedChunkIndex;
        const uiMeta = this._lastUiChunkMeta;
        const hadError = this._executionHadError;
        this._executedThisRun = false;
        this._executedChunkIndex = null;
        this._lastUiChunkMeta = null;
        this.stopLiveExtractionPolling();
        this._lastLivePreviewPath = "";
        if (!ran) return;

        const cfg = this.getChoreoConfig();
        if (cfg.force_reextract && !hadError) {
          cfg.force_reextract = false;
        }
        if (uiMeta?.clip_hash) {
          cfg.active_clip_hash = uiMeta.clip_hash;
          cfg.source_video = uiMeta.clip_hash;
        } else {
          try {
            const stRes = await fetch("/ssg/choreographer/status");
            if (stRes.ok) {
              const st = await stRes.json();
              if (st?.live?.clip_hash) {
                cfg.active_clip_hash = st.live.clip_hash;
                cfg.source_video = st.live.clip_hash;
              }
            }
          } catch (_) {}
        }

        await this.fetchLibraryData();
        const clip = this.getActiveClip();
        const totalChunks = Math.max(1, Number(uiMeta?.chunk_count || clip?.chunk_count || 1));
        if (shouldAdvance && !hadError && this.getAutoAdvance() && totalChunks > 1) {
          const cur = Math.max(1, Number(baseChunk ?? this.getChunkIndex()));
          if (cur < totalChunks) {
            this.setChunkIndex(cur + 1);
          }
        }
        this.onEngineSync();
        this.refreshPreviewVideo(true);
      };

      nodeType.prototype.fetchLibraryData = async function () {
        const cfg = this.getChoreoConfig();
        const q = cfg.custom_cache_dir ? `?cache_dir=${encodeURIComponent(cfg.custom_cache_dir)}` : "";
        try {
          const res = await fetch(`/ssg/choreographer/library${q}`);
          if (!res.ok) return null;
          const data = await res.json();
          this._cachedClips = Array.isArray(data.clips) ? data.clips : [];
          if (Array.isArray(data.video_architectures) && data.video_architectures.length > 0) {
            this._videoArchs = data.video_architectures;
          }
          if (data.detectors) this._detectors = data.detectors;
          this._defaultCacheDir = data.default_cache_dir || "";
          this._activeCacheDir = data.active_cache_dir || this._defaultCacheDir;
          this.updateQuickControls();
          this.updateStatusBanner();
          this.refreshPreviewVideo(false);
          return data;
        } catch (err) {
          console.warn("[SSG Choreographer] Library fetch failed:", err);
          return null;
        }
      };

      nodeType.prototype.fetchVramBudget = async function (archKey = null, tier = null) {
        const cfg = this.getChoreoConfig();
        const resolved = resolveVideoGridForNode(this);
        const a = archKey || resolved.spec.family_key || "wan_22";
        const t = tier || cfg.pixel_budget_tier || "480p";
        try {
          const res = await fetch(`/ssg/choreographer/vram_budget?arch=${encodeURIComponent(a)}&tier=${encodeURIComponent(t)}`);
          if (!res.ok) return null;
          const data = await res.json();
          this._vramBudget = data;
          return data;
        } catch (_) {
          return null;
        }
      };

      nodeType.prototype.openChoreographerModal = async function (initialTab = "controls") {
        const node = this;
        let inputVideos = [];
        let localPreviewUrl = "";
        const revokeLocalPreview = () => {
          if (localPreviewUrl) {
            try { URL.revokeObjectURL(localPreviewUrl); } catch (_) {}
            localPreviewUrl = "";
          }
        };
        await Promise.all([
          node.fetchLibraryData(),
          node.fetchVramBudget(),
          fetch("/ssg/choreographer/input_videos")
            .then(r => (r.ok ? r.json() : null))
            .then(d => { if (Array.isArray(d?.videos)) inputVideos = d.videos; })
            .catch(() => {})
        ]);

        const resolvedInit = resolveVideoGridForNode(node);
        const chassis = createStandardChassis({
          moduleName: "SSG CHOREOGRAPHER",
          manualId: "choreographer",
          manualTitle: "Choreographer",
          busLane: resolvedInit.lane,
          modelFamily: resolvedInit.spec.display_name || "WAN 2.2",
          showNav: true,
          hostNode: node,
          isBypassed: () => node.isBypassed(),
          onBypass: (nextBypass) => node.setBypassed(nextBypass),
          onClose: () => {
            node._modalSyncBadgeUpdate = null;
            revokeLocalPreview();
            node.onEngineSync();
            node.refreshPreviewVideo(true);
            if (node.graph) node.graph.setDirtyCanvas(true, true);
          },
          onReset: async () => {
            revokeLocalPreview();
            await node._ssgFactoryReset?.();
            syncModalArchBadge();
            syncModalSyncBadge();
            buildSidebar(currentTab);
            renderTab(currentTab);
          },
          onMatrixReset: async () => {
            await ensureModelMatrixLoaded();
            const cfg = node.getChoreoConfig();
            cfg.architecture = "auto";
            cfg.force_manual_architecture = false;
            await node.fetchVramBudget();
            if (node._vramBudget?.recommended_max_frames) {
              cfg.max_frames = node._vramBudget.recommended_max_frames;
            }
            node.onEngineSync();
            syncModalArchBadge();
            syncModalSyncBadge();
            buildSidebar(currentTab);
            renderTab(currentTab);
          },
          matrixResetDescription: "This will reload Central Model Matrix video grid specs, revert any manual architecture override back to AUTO (Bus sync), and refresh the recommended VRAM max-frame budget without clearing your source video or passes.\n\nYour standard module reset (↺ RESET) remains separate on the right side of the header."
        });

        const { navRail, mainStage, rightRail, archBadge, createTab } = chassis;
        let currentTab = (initialTab === "library") ? "library" : "controls";

        const syncBadgeEl = document.createElement("span");
        syncBadgeEl.className = "ssg-choreo-sync-badge";
        if (rightRail) {
          rightRail.appendChild(syncBadgeEl);
        }

        function syncModalSyncBadge(signal = null) {
          const cfg = node.getChoreoConfig();
          const sig = signal || SSGBusEngine.getHighwaySignal(node);
          const socketNode = getPairedSocketNode(node);
          const busActive = Boolean(socketNode && sig && sig.is_bound && sig.lane !== 0);
          const isManualOverride = Boolean(cfg.force_manual_architecture && cfg.architecture && cfg.architecture !== "auto");
          if (!busActive) {
            syncBadgeEl.textContent = "STANDALONE";
            syncBadgeEl.style.color = "#22C55E";
            syncBadgeEl.style.borderColor = "#22C55E";
            syncBadgeEl.style.background = "rgba(34,197,94,0.14)";
            syncBadgeEl.title = "No SSG Bus workflow present — running solo / standalone";
          } else if (isManualOverride) {
            syncBadgeEl.textContent = "MANUAL";
            syncBadgeEl.style.color = "#FF7700";
            syncBadgeEl.style.borderColor = "#FF7700";
            syncBadgeEl.style.background = "rgba(255,119,0,0.15)";
            syncBadgeEl.title = "SSG Bus active — Target Architecture manually overridden";
          } else {
            syncBadgeEl.textContent = "AUTO: BUS";
            syncBadgeEl.style.color = "#00E5FF";
            syncBadgeEl.style.borderColor = "#00E5FF";
            syncBadgeEl.style.background = "rgba(0,229,255,0.14)";
            syncBadgeEl.title = `SSG Bus active & synced on Lane B${sig?.lane ?? 1}`;
          }
        }
        node._modalSyncBadgeUpdate = syncModalSyncBadge;
        syncModalSyncBadge();

        function syncModalArchBadge() {
          const r = resolveVideoGridForNode(node);
          if (archBadge) {
            archBadge.textContent = String(r.spec.display_name || r.spec.family_key || "WAN 2.2").toUpperCase();
            archBadge.title = `Active Video Architecture (${r.source})`;
          }
          syncModalSyncBadge();
        }
        syncModalArchBadge();

        function buildSidebar(selectedId) {
          if (!navRail) return;
          navRail.innerHTML = "";
          const cfg = node.getChoreoConfig();
          const activePassCount = Object.values(cfg.passes || {}).filter(Boolean).length;
          const r = resolveVideoGridForNode(node);

          const tabs = [
            { id: "controls", label: "Controls", icon: "🎛", badge: `${activePassCount} ON • ${r.spec.native_fps}FPS` },
            { id: "library", label: "Library", icon: "📚", badge: String(node._cachedClips.length) }
          ];
          for (const t of tabs) {
            const tabObj = createTab(t.id, t.label, t.icon, t.badge);
            if (tabObj) {
              tabObj.element.classList.toggle("active", selectedId === t.id);
              tabObj.element.addEventListener("click", () => {
                currentTab = t.id;
                buildSidebar(currentTab);
                renderTab(currentTab);
              });
            }
          }
        }

        function renderControlsTab(wrap) {
          const cfg = node.getChoreoConfig();
          const resolved = resolveVideoGridForNode(node);
          const sp = resolved.spec;
          const archList = node._videoArchs?.length ? node._videoArchs : FALLBACK_VIDEO_ARCHS;

          // ── Top Full-Width Slim Bar: Model Grid Telemetry & Standalone Selector ──
          const gridCard = document.createElement("div");
          gridCard.className = "ssg-deck-card ssg-choreo-top-bar";
          const curSel = (cfg.force_manual_architecture && cfg.architecture && cfg.architecture !== "auto") ? cfg.architecture : "auto";
          const archOpts = [
            `<option value="auto" ${curSel === "auto" ? "selected" : ""}>AUTO (Bus Sync)</option>`,
            ...archList.map(a => `<option value="${escapeHtml(a.family_key)}" ${curSel === a.family_key ? "selected" : ""} title="${escapeHtml(a.display_name)} (${a.native_fps} fps • ${formatModuloRule(a.frame_modulo_step, a.frame_modulo_offset)} • mod ${a.spatial_grid_modulo})">${escapeHtml(a.display_name)}</option>`)
          ].join("");

          gridCard.innerHTML = `
            <div class="ssg-deck-card-title">MODEL GRID TELEMETRY & STANDALONE SELECTOR</div>
            <div class="ssg-choreo-stat-grid">
              <div class="ssg-choreo-stat-box" title="Active video model architecture">
                <span class="ssg-choreo-stat-label">Active Model</span>
                <span class="ssg-choreo-stat-val">${escapeHtml(sp.display_name)}</span>
              </div>
              <div class="ssg-choreo-stat-box" title="Target frame rate used during PyAV real-time resampling">
                <span class="ssg-choreo-stat-label">Native FPS</span>
                <span class="ssg-choreo-stat-val">${sp.native_fps} FPS</span>
              </div>
              <div class="ssg-choreo-stat-box" title="Temporal latent stride enforced on every chunk">
                <span class="ssg-choreo-stat-label">Frame Modulo</span>
                <span class="ssg-choreo-stat-val">${escapeHtml(formatModuloRule(sp.frame_modulo_step, sp.frame_modulo_offset))}</span>
              </div>
              <div class="ssg-choreo-stat-box" title="Spatial width/height divisibility enforced during rescaling">
                <span class="ssg-choreo-stat-label">Spatial Grid</span>
                <span class="ssg-choreo-stat-val">mod ${sp.spatial_grid_modulo}</span>
              </div>
              <div class="ssg-choreo-stat-box" title="Whether the active architecture has a native joint Audio VAE">
                <span class="ssg-choreo-stat-label">Audio Path</span>
                <span class="ssg-choreo-stat-val">${sp.has_audio_vae ? "Native Audio VAE" : "External Mux"}</span>
              </div>
            </div>
            <div class="ssg-choreo-top-controls">
              <div class="ssg-choreo-top-sel-group">
                <label style="font-size:10.5px;color:#CBD5E1;white-space:nowrap;" title="Use Bus sync or manually pick a video architecture for standalone vanilla ComfyUI workflows">Target Architecture:</label>
                <select class="ssg-deck-input-text ssg-choreo-arch-select" id="choreo_arch_sel" title="Select AUTO to follow the SSG Bus or choose a manual video model preset">${archOpts}</select>
              </div>
              <div class="ssg-choreo-top-note">Syncs FPS, frame modulo, and spatial grid from Bus Lane. Pick a model manually when running standalone in vanilla workflows.</div>
            </div>
          `;
          gridCard.querySelector("#choreo_arch_sel").addEventListener("change", async (e) => {
            const v = e.target.value;
            if (v === "auto") {
              cfg.architecture = "auto";
              cfg.force_manual_architecture = false;
            } else {
              cfg.architecture = v;
              cfg.force_manual_architecture = true;
            }
            const nextRes = resolveVideoGridForNode(node);
            await node.fetchVramBudget(nextRes.spec.family_key, cfg.pixel_budget_tier);
            if (node._vramBudget?.recommended_max_frames) {
              cfg.max_frames = node._vramBudget.recommended_max_frames;
            }
            node.onEngineSync();
            syncModalArchBadge();
            buildSidebar(currentTab);
            renderTab("controls");
          });
          wrap.appendChild(gridCard);

          // ── 2-Column Grid of Half-Width Control Cards ──
          const grid2 = document.createElement("div");
          grid2.className = "ssg-choreo-grid-2col";
          wrap.appendChild(grid2);

          // ── Half Card 1 (Top-Left): Reference Video Source ──
          const srcCard = document.createElement("div");
          srcCard.className = "ssg-deck-card ssg-choreo-half-card";
          const vidOpts = [
            `<option value="">-- Pick video from ComfyUI/input --</option>`,
            ...inputVideos.map(v => `<option value="${escapeHtml(v.path)}" ${cfg.source_video === v.path ? "selected" : ""}>${escapeHtml(v.name)} (${v.size_mb} MB)</option>`)
          ].join("");
          const previewInfo = buildSourcePreviewInfo(node, cfg, localPreviewUrl);
          const hasPreview = Boolean(previewInfo?.url);
          const dzInner = hasPreview
            ? `
              <div class="ssg-choreo-dz-video-wrap">
                <video class="ssg-choreo-dz-video" id="choreo_src_video_el" src="${escapeHtml(previewInfo.url)}" loop muted playsinline autoplay preload="metadata"></video>
                <span class="ssg-choreo-dz-replace-badge">Click / Drop to Replace</span>
              </div>
              <div class="ssg-choreo-dz-controls" id="choreo_src_controls_bar">
                <button type="button" class="ssg-choreo-dz-btn" id="choreo_src_play_btn" title="Play / Pause preview">⏸</button>
                <button type="button" class="ssg-choreo-dz-btn" id="choreo_src_restart_btn" title="Restart video from beginning">↺</button>
                <input type="range" class="ssg-choreo-dz-scrub" id="choreo_src_scrub" min="0" max="100" step="0.1" value="0" title="Scrub playback position">
                <span class="ssg-choreo-dz-time" id="choreo_src_time">0:00 / 0:00</span>
                <button type="button" class="ssg-choreo-dz-btn" id="choreo_src_mute_btn" title="Mute / Unmute preview audio">🔇</button>
              </div>
              <input type="file" id="choreo_file_input" accept="video/*,.mkv,.mov,.webm,.avi,.gif" style="display:none;">
            `
            : `
              <div>📁 Drop reference video here or click to browse</div>
              <div style="font-size:9.5px;color:#64748B;margin-top:3px;">.mp4, .mov, .mkv, .webm, .avi, .m4v, .gif</div>
              <input type="file" id="choreo_file_input" accept="video/*,.mkv,.mov,.webm,.avi,.gif" style="display:none;">
            `;

          const hasLoadedSource = Boolean(cfg.active_clip_hash || cfg.source_video);
          const matchesInputVideo = Boolean(cfg.source_video && inputVideos.some(v => v.path === cfg.source_video));
          const activeClipObj = cfg.active_clip_hash ? (node._cachedClips.find(c => c.clip_hash === cfg.active_clip_hash) || null) : null;
          const showCachedBadge = Boolean(cfg.active_clip_hash && !matchesInputVideo);
          const cachedClipLabel = activeClipObj
            ? `${activeClipObj.name || activeClipObj.clip_hash}${activeClipObj.name && activeClipObj.name !== activeClipObj.clip_hash ? ` (${String(activeClipObj.clip_hash).slice(0, 10)})` : ""}`
            : String(cfg.active_clip_hash || "");
          const cachedRowInner = showCachedBadge
            ? `<div style="min-width:0;flex:1;display:flex;align-items:center;gap:6px;overflow:hidden;">
                 <span style="min-width:96px;font-size:10.5px;color:#94A3B8;flex-shrink:0;">Cached Clip:</span>
                 <span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:monospace;font-size:10px;color:${AW_CYAN};background:rgba(0,225,255,0.08);border:1px solid rgba(0,225,255,0.3);border-radius:4px;padding:2px 7px;" title="${escapeHtml(cachedClipLabel)} — loaded from jailed cache library">${escapeHtml(cachedClipLabel)}</span>
               </div>`
            : `<div style="min-width:0;flex:1;"></div>`;
          srcCard.innerHTML = `
            <div class="ssg-deck-card-title">REFERENCE VIDEO SOURCE</div>
            <div class="ssg-choreo-half-card-body">
              <div class="ssg-choreo-dropzone ${hasPreview ? "has-preview" : ""}" id="choreo_dropzone" title="Click or drag-and-drop a reference video file to upload into ComfyUI/input/ssg_choreographer/">
                ${dzInner}
              </div>
              <div class="ssg-choreo-src-controls">
                <div class="ssg-deck-row">
                  <label style="min-width:96px;" title="Videos found inside ComfyUI/input/ and ComfyUI/input/ssg_choreographer/">Input Video:</label>
                  <select class="ssg-deck-input-text" id="choreo_input_vid_sel" style="min-width:0;flex:1;" title="Select a video from ComfyUI's input directory">${vidOpts}</select>
                  <button class="ssg-deck-chip" id="choreo_unload_btn" ${hasLoadedSource ? "" : "disabled"} style="width:142px;text-align:center;justify-content:center;flex-shrink:0;${hasLoadedSource ? "" : "opacity:0.45;cursor:not-allowed;"}" title="Unload the active reference video / cached clip from this node (does not delete cached files on disk)">Force Unload</button>
                </div>
                <div class="ssg-deck-row">
                  ${cachedRowInner}
                  <button class="ssg-deck-chip ${cfg.force_reextract ? "active" : ""}" id="choreo_force_btn" style="width:142px;text-align:center;justify-content:center;flex-shrink:0;${cfg.force_reextract ? `border-color:${AW_AMBER};color:${AW_AMBER};background:rgba(245,158,11,0.14);` : ""}" title="Ignore cached files and re-run full extraction on the next ComfyUI run">${cfg.force_reextract ? "⚠ RE-EXTRACT ARMED" : "↻ Force Re-Extract"}</button>
                </div>
              </div>
            </div>
            <div class="ssg-choreo-helper">Extracted passes cache permanently on disk for instant zero-overhead playback on future runs.</div>
          `;

          const dropzone = srcCard.querySelector("#choreo_dropzone");
          const fileInput = srcCard.querySelector("#choreo_file_input");
          const srcVideoEl = srcCard.querySelector("#choreo_src_video_el");
          const ctrlBar = srcCard.querySelector("#choreo_src_controls_bar");
          if (srcVideoEl && ctrlBar) {
            const playBtn = srcCard.querySelector("#choreo_src_play_btn");
            const restartBtn = srcCard.querySelector("#choreo_src_restart_btn");
            const scrubEl = srcCard.querySelector("#choreo_src_scrub");
            const timeEl = srcCard.querySelector("#choreo_src_time");
            const muteBtn = srcCard.querySelector("#choreo_src_mute_btn");
            let isScrubbing = false;

            const syncPlayerUi = () => {
              const dur = Number.isFinite(srcVideoEl.duration) ? srcVideoEl.duration : 0;
              const cur = Number.isFinite(srcVideoEl.currentTime) ? srcVideoEl.currentTime : 0;
              if (playBtn) playBtn.textContent = srcVideoEl.paused ? "▶" : "⏸";
              if (muteBtn) muteBtn.textContent = srcVideoEl.muted ? "🔇" : "🔊";
              if (timeEl) timeEl.textContent = `${formatPlayerTime(cur)} / ${formatPlayerTime(dur)}`;
              if (scrubEl && !isScrubbing && dur > 0) {
                scrubEl.value = String(Math.min(100, Math.max(0, (cur / dur) * 100)));
              }
            };

            ctrlBar.addEventListener("click", (e) => e.stopPropagation());
            ctrlBar.addEventListener("mousedown", (e) => e.stopPropagation());
            srcVideoEl.addEventListener("loadedmetadata", syncPlayerUi);
            srcVideoEl.addEventListener("timeupdate", syncPlayerUi);
            srcVideoEl.addEventListener("play", syncPlayerUi);
            srcVideoEl.addEventListener("pause", syncPlayerUi);
            srcVideoEl.addEventListener("volumechange", syncPlayerUi);
            srcVideoEl.play?.().catch(() => syncPlayerUi());

            playBtn?.addEventListener("click", (e) => {
              e.stopPropagation();
              if (srcVideoEl.paused) srcVideoEl.play?.().catch(() => {});
              else srcVideoEl.pause?.();
              syncPlayerUi();
            });
            restartBtn?.addEventListener("click", (e) => {
              e.stopPropagation();
              srcVideoEl.currentTime = 0;
              srcVideoEl.play?.().catch(() => {});
              syncPlayerUi();
            });
            muteBtn?.addEventListener("click", (e) => {
              e.stopPropagation();
              srcVideoEl.muted = !srcVideoEl.muted;
              syncPlayerUi();
            });
            scrubEl?.addEventListener("input", (e) => {
              e.stopPropagation();
              isScrubbing = true;
              const dur = Number.isFinite(srcVideoEl.duration) ? srcVideoEl.duration : 0;
              if (dur > 0) {
                srcVideoEl.currentTime = (Number(scrubEl.value) / 100) * dur;
              }
              syncPlayerUi();
            });
            scrubEl?.addEventListener("change", (e) => {
              e.stopPropagation();
              isScrubbing = false;
              syncPlayerUi();
            });
          }
          const uploadFile = async (file) => {
            if (!file) return;
            revokeLocalPreview();
            try { localPreviewUrl = URL.createObjectURL(file); } catch (_) { localPreviewUrl = ""; }
            dropzone.textContent = `Uploading ${file.name}...`;
            const fd = new FormData();
            fd.append("video", file);
            try {
              const res = await fetch("/ssg/choreographer/upload_video", { method: "POST", body: fd });
              const data = await res.json();
              if (res.ok && data?.path) {
                cfg.source_video = data.path;
                cfg.active_clip_hash = "";
                node.setChunkIndex(1);
                const ivRes = await fetch("/ssg/choreographer/input_videos");
                if (ivRes.ok) {
                  const ivData = await ivRes.json();
                  if (Array.isArray(ivData?.videos)) inputVideos = ivData.videos;
                }
                node.onEngineSync();
                renderTab("controls");
              } else {
                revokeLocalPreview();
                dropzone.textContent = `Upload failed: ${data?.error || "Unknown error"}`;
              }
            } catch (e) {
              revokeLocalPreview();
              dropzone.textContent = `Upload failed: ${e.message}`;
            }
          };
          dropzone.addEventListener("click", () => fileInput.click());
          fileInput.addEventListener("change", () => uploadFile(fileInput.files?.[0]));
          dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
          dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
          dropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropzone.classList.remove("dragover");
            uploadFile(e.dataTransfer?.files?.[0]);
          });

          srcCard.querySelector("#choreo_input_vid_sel").addEventListener("change", (e) => {
            const p = e.target.value;
            if (!p) return;
            revokeLocalPreview();
            cfg.source_video = p;
            cfg.active_clip_hash = "";
            node.setChunkIndex(1);
            node.onEngineSync();
            renderTab("controls");
          });
          srcCard.querySelector("#choreo_unload_btn").addEventListener("click", () => {
            if (!cfg.active_clip_hash && !cfg.source_video) return;
            revokeLocalPreview();
            cfg.source_video = "";
            cfg.active_clip_hash = "";
            cfg.force_reextract = false;
            node._liveState = null;
            node.setChunkIndex?.(1);
            node.onEngineSync?.();
            node.refreshPreviewVideo?.(true);
            node.updateStatusBanner?.();
            node.updatePillBarVisuals?.();
            node.ensureSecurityCamTimer?.();
            renderTab("controls");
          });
          srcCard.querySelector("#choreo_force_btn").addEventListener("click", () => {
            cfg.force_reextract = !cfg.force_reextract;
            node.onEngineSync();
            renderTab("controls");
          });
          grid2.appendChild(srcCard);

          // ── Half Card 2 (Top-Right): Control Video Passes & Detector Status ──
          const detPasses = node._detectors?.passes || {};
          const passCard = document.createElement("div");
          passCard.className = "ssg-deck-card ssg-choreo-half-card";
          passCard.innerHTML = `<div class="ssg-deck-card-title">CONTROL VIDEO PASSES & DETECTOR STATUS</div>`;
          const passBody = document.createElement("div");
          passBody.className = "ssg-choreo-half-card-body";
          passCard.appendChild(passBody);

          const passDefs = [
            { key: "source_video", label: "Source Video (Silent Chunk)", desc: "Aligned clean RGB frames (source_video)", fetchKeys: [], alwaysOn: true },
            { key: "pose", label: "DWPose [Body+Hands+Face]", desc: "133-keypoint skeleton (pose_video)", fetchKeys: ["dwpose_det", "dwpose_pose"] },
            { key: "depth", label: "Depth Anything V2", desc: "Metric-normalized depth map (depth_video)", fetchKeys: ["depth_anything_v2"] },
            { key: "canny", label: "Canny Edge", desc: "Structural outline map (canny_video)", fetchKeys: [] },
            { key: "lineart", label: "LineArt (Optional)", desc: "Ink-style line map / XDoG (lineart_video)", fetchKeys: [] },
            { key: "face_mask", label: "Face / Head Track Mask", desc: "Feathered 3D face/head mask (face_mask)", fetchKeys: ["face_yolo"] },
            { key: "face_video", label: "Face Video (512×512)", desc: "Centered cropped RGB face crop (face_video)", fetchKeys: ["face_yolo"] },
            { key: "person_mask", label: "Person Mask (Silhouette)", desc: "Body silhouette mask via YOLO-seg (person_mask)", fetchKeys: [] }
          ];

          for (const pd of passDefs) {
            const info = detPasses[pd.key] || { installed: true, backend: "ready" };
            const isOn = pd.alwaysOn ? true : Boolean(cfg.passes?.[pd.key]);
            const isReady = Boolean(info.installed);
            const row = document.createElement("div");
            row.className = "ssg-choreo-pass-row";
            row.innerHTML = `
              <label style="display:flex;align-items:flex-start;gap:7px;cursor:${pd.alwaysOn ? "default" : "pointer"};flex:1;min-width:0;" title="${escapeHtml(pd.desc)}">
                <input type="checkbox" ${isOn ? "checked" : ""} ${pd.alwaysOn ? "disabled" : ""} data-pass="${pd.key}" style="margin-top:2px;flex-shrink:0;">
                <div style="display:flex;flex-direction:column;gap:1px;min-width:0;">
                  <span style="font-family:monospace;font-size:10.5px;font-weight:700;color:${isOn ? "#F8FAFC" : "#94A3B8"};overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(pd.label)}</span>
                  <span style="font-size:9.5px;color:#64748B;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(pd.desc)}</span>
                </div>
              </label>
              <div style="display:flex;align-items:center;gap:4px;flex-shrink:0;">
                <span style="font-family:monospace;font-size:8.5px;padding:1px 5px;border-radius:3px;border:1px solid ${isReady ? "rgba(0,255,102,0.4)" : "rgba(245,158,11,0.45)"};color:${isReady ? AW_EMERALD : AW_AMBER};white-space:nowrap;" title="Detected local backend">${pd.alwaysOn ? "ALWAYS ON" : (isReady ? "READY" : "FALLBACK")}: ${escapeHtml(info.backend || "auto")}</span>
                ${(!isReady && pd.fetchKeys.length) ? `<button class="ssg-deck-chip" data-fetch="${pd.fetchKeys.join(",")}" style="padding:1px 6px;font-size:9.5px;" title="Download official ONNX/YOLO detector weights into ComfyUI/models/">⬇ Fetch</button>` : ""}
              </div>
            `;
            if (!pd.alwaysOn) {
              row.querySelector(`input[data-pass="${pd.key}"]`).addEventListener("change", (e) => {
                cfg.passes[pd.key] = e.target.checked;
                node.onEngineSync();
                buildSidebar(currentTab);
                renderTab("controls");
              });
            }
            const fetchBtn = row.querySelector("[data-fetch]");
            if (fetchBtn) {
              fetchBtn.addEventListener("click", async () => {
                fetchBtn.disabled = true;
                fetchBtn.textContent = "Fetching...";
                for (const k of pd.fetchKeys) {
                  await fetch("/ssg/choreographer/download_detector", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ detector: k })
                  }).catch(() => {});
                }
                await node.fetchLibraryData();
                renderTab("controls");
              });
            }
            passBody.appendChild(row);
          }

          const optRow = document.createElement("div");
          optRow.className = "ssg-deck-row";
          optRow.style.justifyContent = "space-between";
          optRow.innerHTML = `
            <label style="display:flex;align-items:center;gap:5px;cursor:pointer;font-size:10px;" title="Automatically download missing DWPose / Depth Anything V2 / Face YOLO weights when extraction runs">
              <input type="checkbox" id="choreo_autofetch" ${cfg.auto_fetch_weights ? "checked" : ""}>
              <span>Auto-Fetch Missing Detector Weights</span>
            </label>
            <div style="display:flex;align-items:center;gap:4px;">
              <span style="font-size:9.5px;color:#94A3B8;" title="Canny edge hysteresis thresholds">Canny Lo/Hi:</span>
              <input type="number" id="choreo_canny_lo" class="ssg-deck-input-text" style="width:46px;flex:none;padding:2px 4px;font-size:10px;" min="10" max="250" value="${Number(cfg.canny_low ?? 80)}" title="Canny low threshold">
              <input type="number" id="choreo_canny_hi" class="ssg-deck-input-text" style="width:46px;flex:none;padding:2px 4px;font-size:10px;" min="20" max="300" value="${Number(cfg.canny_high ?? 180)}" title="Canny high threshold">
            </div>
          `;
          optRow.querySelector("#choreo_autofetch").addEventListener("change", (e) => { cfg.auto_fetch_weights = e.target.checked; node.onEngineSync(); });
          optRow.querySelector("#choreo_canny_lo").addEventListener("change", (e) => { cfg.canny_low = Math.max(10, Math.min(250, Number(e.target.value) || 80)); node.onEngineSync(); });
          optRow.querySelector("#choreo_canny_hi").addEventListener("change", (e) => { cfg.canny_high = Math.max(20, Math.min(300, Number(e.target.value) || 180)); node.onEngineSync(); });
          passBody.appendChild(optRow);

          const passHelper = document.createElement("div");
          passHelper.className = "ssg-choreo-helper";
          passHelper.textContent = "DWPose, Depth & Canny default ON; LineArt & Face Mask optional. VRAM flushes between passes.";
          passCard.appendChild(passHelper);
          grid2.appendChild(passCard);

          // ── Half Card 3 (Row 2, Left): Hardware VRAM Chunk Meter & Smart Chunker ──
          const step = Number(resolved.spec.frame_modulo_step || 4);
          const offset = Number(resolved.spec.frame_modulo_offset || 1);
          const fps = Number(resolved.spec.native_fps || 16);
          const budget = node._vramBudget || {
            gpu_name: "Detecting GPU...", vram_total_gb: 16, vram_free_gb: 14, vram_tier: "16GB",
            recommended_max_frames: snapFrameCount(resolved.spec.recommended_max_frames_16gb || 97, step, offset),
            hard_ceiling_frames: snapFrameCount(Math.round((resolved.spec.recommended_max_frames_16gb || 97) / 0.78), step, offset),
            thresholds: { green_max: 97, yellow_max: 113, red_above: 113 }
          };
          const minFrames = snapFrameCount(offset + step * 2, step, offset);
          const sliderMax = snapFrameCount(Math.max(budget.hard_ceiling_frames + step * 6, 193), step, offset);
          cfg.max_frames = snapFrameCount(cfg.max_frames || budget.recommended_max_frames, step, offset);

          const chunkCard = document.createElement("div");
          chunkCard.className = "ssg-deck-card ssg-choreo-half-card";
          chunkCard.innerHTML = `
            <div class="ssg-deck-card-title" style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <span>HARDWARE VRAM CHUNK METER</span>
              <button class="ssg-deck-chip active" id="choreo_autosafe_btn" style="padding:2px 7px;font-size:9.5px;flex-shrink:0;" title="Snap Max Chunk Frames ~20-25% below your GPU ceiling (${budget.recommended_max_frames} frames)">🛡 Auto-Safe Default (${budget.recommended_max_frames}f)</button>
            </div>
            <div class="ssg-choreo-half-card-body">
              <div style="display:flex;justify-content:space-between;font-family:monospace;font-size:10px;color:#CBD5E1;gap:6px;">
                <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="Detected CUDA GPU and VRAM capacity">${escapeHtml(budget.gpu_name)} (${budget.vram_total_gb}GB • ${escapeHtml(budget.vram_tier)})</span>
                <span id="choreo_vram_zone_lbl" style="font-weight:700;white-space:nowrap;"></span>
              </div>
              <div class="ssg-choreo-meter-track" title="Live VRAM gauge: Green = safe headroom, Yellow = tight VRAM, Red = OOM risk">
                <div class="ssg-choreo-meter-fill" id="choreo_vram_fill"></div>
              </div>
              <div style="display:flex;justify-content:space-between;font-family:monospace;font-size:9px;color:#64748B;">
                <span>Green ≤ ${budget.thresholds?.green_max || budget.recommended_max_frames}f</span>
                <span>Yellow ≤ ${budget.thresholds?.yellow_max || budget.hard_ceiling_frames}f</span>
                <span>Ceil ~${budget.hard_ceiling_frames}f (${escapeHtml(cfg.pixel_budget_tier)})</span>
              </div>
              <div class="ssg-deck-row">
                <label style="white-space:nowrap;" title="Max frames per chunk, auto-snapped to ${escapeHtml(formatModuloRule(step, offset))}">Max Frames (${escapeHtml(formatModuloRule(step, offset))}):</label>
                <input type="range" id="choreo_maxf_slider" min="${minFrames}" max="${sliderMax}" step="${Math.max(1, step)}" value="${cfg.max_frames}" style="flex:1;min-width:70px;" title="Adjust max frames per chunk">
                <input type="number" id="choreo_maxf_num" class="ssg-deck-input-text" style="width:58px;flex:none;text-align:right;padding:2px 4px;" min="${minFrames}" max="${sliderMax}" step="${Math.max(1, step)}" value="${cfg.max_frames}" title="Exact frame count per chunk">
                <span id="choreo_maxf_sec" style="font-family:monospace;font-size:10px;color:${AW_CYAN};min-width:44px;text-align:right;" title="Chunk duration at active native FPS"></span>
              </div>
              <div class="ssg-deck-row">
                <label style="white-space:nowrap;" title="How long videos are split into chunks">Chunk Split Mode:</label>
                <select class="ssg-deck-input-text" id="choreo_split_mode" style="flex:1;min-width:0;" title="Choose smart cut/pause splitting or fixed modulo chunks">
                  <option value="smart" ${cfg.split_mode !== "fixed" ? "selected" : ""}>Scene Cut + Low-Motion Pause</option>
                  <option value="fixed" ${cfg.split_mode === "fixed" ? "selected" : ""}>Fixed Modulo Intervals</option>
                </select>
              </div>
            </div>
            <div class="ssg-choreo-helper">Snaps chunk length to ${escapeHtml(formatModuloRule(step, offset))}. Stay Green for ~20–25% headroom; Smart Split cuts on pauses.</div>
          `;

          const fillEl = chunkCard.querySelector("#choreo_vram_fill");
          const zoneLbl = chunkCard.querySelector("#choreo_vram_zone_lbl");
          const sliderEl = chunkCard.querySelector("#choreo_maxf_slider");
          const numEl = chunkCard.querySelector("#choreo_maxf_num");
          const secEl = chunkCard.querySelector("#choreo_maxf_sec");

          const refreshMeter = (val) => {
            const snapped = snapFrameCount(val, step, offset);
            cfg.max_frames = snapped;
            sliderEl.value = String(snapped);
            numEl.value = String(snapped);
            secEl.textContent = `${(snapped / Math.max(1, fps)).toFixed(2)}s`;

            const gMax = Number(budget.thresholds?.green_max || budget.recommended_max_frames || 97);
            const yMax = Number(budget.thresholds?.yellow_max || budget.hard_ceiling_frames || 113);
            const ceil = Math.max(yMax, Number(budget.hard_ceiling_frames || 125));
            const pct = Math.max(6, Math.min(100, Math.round((snapped / (ceil * 1.15)) * 100)));

            let col = AW_EMERALD;
            let txt = "GREEN • SAFE HEADROOM";
            if (snapped > yMax) { col = AW_RED; txt = "RED • OOM RISK"; }
            else if (snapped > gMax) { col = AW_AMBER; txt = "YELLOW • TIGHT VRAM"; }

            fillEl.style.width = `${pct}%`;
            fillEl.style.backgroundColor = col;
            zoneLbl.style.color = col;
            zoneLbl.textContent = txt;
          };
          refreshMeter(cfg.max_frames);

          sliderEl.addEventListener("input", () => { refreshMeter(sliderEl.value); node.onEngineSync(); });
          numEl.addEventListener("change", () => { refreshMeter(numEl.value); node.onEngineSync(); });
          chunkCard.querySelector("#choreo_autosafe_btn").addEventListener("click", () => { refreshMeter(budget.recommended_max_frames); node.onEngineSync(); });
          chunkCard.querySelector("#choreo_split_mode").addEventListener("change", (e) => { cfg.split_mode = e.target.value; node.onEngineSync(); });
          grid2.appendChild(chunkCard);


          // ── Half Card 4 (Row 2, Right): Single-Pass Auto-Rescale & Pixel Budget ──
          const scaleCard = document.createElement("div");
          scaleCard.className = "ssg-deck-card ssg-choreo-half-card";
          scaleCard.innerHTML = `
            <div class="ssg-deck-card-title">SINGLE-PASS AUTO-RESCALE & PIXEL BUDGET</div>
            <div class="ssg-choreo-half-card-body">
              <div class="ssg-deck-row">
                <label style="white-space:nowrap;" title="How non-matching aspect ratios are fitted to the model spatial grid">Auto-Rescale:</label>
                <select class="ssg-deck-input-text" id="choreo_rescale_sel" style="flex:1;min-width:0;" title="Center Crop preserves framing without black bars; Letterbox keeps full width/height; Off snaps native size only">
                  <option value="crop" ${cfg.rescale_mode === "crop" ? "selected" : ""}>Preserve Aspect + Center Crop</option>
                  <option value="pad" ${cfg.rescale_mode === "pad" ? "selected" : ""}>Pad / Letterbox</option>
                  <option value="off" ${cfg.rescale_mode === "off" ? "selected" : ""}>Off (Snap Native Size Only)</option>
                </select>
              </div>
              <div class="ssg-deck-row">
                <label style="white-space:nowrap;" title="Maximum pixel area cap used to protect GPU VRAM">VRAM Pixel Budget:</label>
                <div class="ssg-deck-chip-group" style="flex-wrap:wrap;">
                  <button class="ssg-deck-chip ${cfg.pixel_budget_tier !== "720p" && cfg.pixel_budget_tier !== "1080p" ? "active" : ""}" data-tier="480p" title="480p tier (~400K pixels, e.g. 832x480 or 640x640) — safest for 12-16 GB GPUs">480p (~400K)</button>
                  <button class="ssg-deck-chip ${cfg.pixel_budget_tier === "720p" ? "active" : ""}" data-tier="720p" title="720p tier (~920K pixels, e.g. 1280x720 or 1280x704) — higher detail for 16-24 GB+ GPUs">720p (~920K)</button>
                  <button class="ssg-deck-chip ${cfg.pixel_budget_tier === "1080p" ? "active" : ""}" data-tier="1080p" title="1080p tier (~2.07M pixels, e.g. 1920x1080 snapped cleanly to model grid) — conservative ~0.42x safe frame count for 24-32 GB+ GPUs">1080p (~2.07M)</button>
                </div>
              </div>
              <div class="ssg-choreo-section-divider">
                <label style="display:flex;align-items:center;gap:8px;cursor:pointer;" title="Stitches aligned clean RGB chunks into a single full_source.mp4 reference video (muxed with source audio if present). All ControlNet passes remain chunks-only.">
                  <input type="checkbox" id="choreo_stitch_full" ${cfg.stitch_full_files !== false ? "checked" : ""}>
                  <span style="color:#E2E8F0;font-size:10.5px;">Stitch Full-Length Reference Video (<code>full_source.mp4</code> w/ audio)</span>
                </label>
              </div>
            </div>
            <div class="ssg-choreo-helper">Single aspect-preserving rescale snapped to model grid (mod 32 LTX, mod 16 Wan). Synced chunk audio is always on when present; stitching builds only the single aligned <code>full_source.mp4</code> reference video with audio (passes stay chunks-only).</div>
          `;
          scaleCard.querySelector("#choreo_rescale_sel").addEventListener("change", (e) => {
            cfg.rescale_mode = e.target.value;
            node.onEngineSync();
          });
          scaleCard.querySelectorAll("[data-tier]").forEach(btn => {
            btn.addEventListener("click", async () => {
              cfg.pixel_budget_tier = btn.dataset.tier;
              await node.fetchVramBudget(resolved.spec.family_key, cfg.pixel_budget_tier);
              if (node._vramBudget?.recommended_max_frames) {
                cfg.max_frames = node._vramBudget.recommended_max_frames;
              }
              node.onEngineSync();
              renderTab("controls");
            });
          });
          scaleCard.querySelector("#choreo_stitch_full").addEventListener("change", (e) => {
            cfg.stitch_full_files = e.target.checked;
            node.onEngineSync();
          });
          grid2.appendChild(scaleCard);
        }

        function renderLibraryTab(wrap) {
          const cfg = node.getChoreoConfig();

          // ── Slim Single-Line Horizontal Bar: Custom Library Directory Override ──
          const dirCard = document.createElement("div");
          dirCard.className = "ssg-deck-card ssg-choreo-dir-bar";
          const defaultDirLabel = node._defaultCacheDir || "ComfyUI/user/ssg_suite/choreographer_cache/";
          dirCard.innerHTML = `
            <span class="ssg-deck-card-title" style="white-space:nowrap;flex-shrink:0;">CACHE DIR:</span>
            <input type="text" class="ssg-deck-input-text" id="choreo_cache_dir" style="flex:1;min-width:0;" value="${escapeHtml(cfg.custom_cache_dir || "")}" placeholder="Blank = default git-safe folder (${escapeHtml(defaultDirLabel)})" title="Blank = default git-safe folder (${escapeHtml(defaultDirLabel)}). Point to a fast SSD or shared drive to override.">
            <button class="ssg-deck-chip active" id="choreo_cache_apply" style="flex-shrink:0;" title="Save custom cache directory and reload clip library">Apply</button>
            <button class="ssg-deck-chip" id="choreo_cache_reset" style="flex-shrink:0;" title="Restore default ComfyUI/user/ssg_suite/choreographer_cache/ directory">Default</button>
          `;
          dirCard.querySelector("#choreo_cache_apply").addEventListener("click", async () => {
            cfg.custom_cache_dir = dirCard.querySelector("#choreo_cache_dir").value.trim();
            await node.fetchLibraryData();
            node.onEngineSync();
            buildSidebar(currentTab);
            renderTab("library");
          });
          dirCard.querySelector("#choreo_cache_reset").addEventListener("click", async () => {
            cfg.custom_cache_dir = "";
            await node.fetchLibraryData();
            node.onEngineSync();
            buildSidebar(currentTab);
            renderTab("library");
          });
          wrap.appendChild(dirCard);

          // ── Scrollable Grid: Cached Clip Library ──
          const libCard = document.createElement("div");
          libCard.className = "ssg-deck-card ssg-choreo-lib-card";
          libCard.innerHTML = `
            <div class="ssg-deck-card-title" style="display:flex;justify-content:space-between;align-items:center;">
              <span>CACHED CLIP LIBRARY (${node._cachedClips.length})</span>
              <button class="ssg-deck-chip" id="choreo_lib_refresh" style="padding:2px 8px;font-size:10px;" title="Rescan cache directory for extracted clips">↻ Refresh</button>
            </div>
          `;
          libCard.querySelector("#choreo_lib_refresh").addEventListener("click", async () => {
            await node.fetchLibraryData();
            buildSidebar(currentTab);
            renderTab("library");
          });

          const gridEl = document.createElement("div");
          gridEl.className = "ssg-choreo-clip-grid";
          if (!node._cachedClips.length) {
            gridEl.style.display = "block";
            gridEl.innerHTML = `<div style="padding:24px;text-align:center;font-family:monospace;font-size:11px;color:#64748B;">No cached clips found in ${escapeHtml(node._activeCacheDir || "choreographer_cache/")}. Select a reference video in Controls and queue a run to extract your first clip.</div>`;
          } else {
            for (const clip of node._cachedClips) {
              const isSel = (cfg.active_clip_hash || cfg.source_video) === clip.clip_hash;
              const item = document.createElement("div");
              item.className = `ssg-choreo-clip-item ${isSel ? "selected" : ""}`;
              const passTags = [...(clip.available_passes || []), ...(clip.has_audio ? ["audio"] : [])]
                .map(p => `<span style="font-family:monospace;font-size:8px;padding:1px 4px;border-radius:3px;border:1px solid #263142;color:#94A3B8;white-space:nowrap;">${escapeHtml(p.toUpperCase())}</span>`)
                .join(" ");
              const srcParams = new URLSearchParams({ clip_hash: String(clip.clip_hash || "") });
              if (cfg.custom_cache_dir) srcParams.set("cache_dir", cfg.custom_cache_dir);
              const primaryThumbUrl = `/ssg/choreographer/source_preview?${srcParams.toString()}`;
              const fallbackThumbUrl = buildPreviewUrl(clip.clip_hash, 1, "pose", cfg.custom_cache_dir);
              item.innerHTML = `
                <div class="ssg-choreo-clip-thumb" title="Preview: ${escapeHtml(clip.name)}">
                  <video muted preload="metadata" playsinline src="${escapeHtml(primaryThumbUrl)}"></video>
                  <div class="ssg-choreo-clip-thumb-empty">NO PREVIEW</div>
                </div>
                <div style="display:flex;flex-direction:column;gap:3px;min-width:0;">
                  <div style="font-family:monospace;font-size:10px;font-weight:700;color:${isSel ? AW_CYAN : "#F1F5F9"};overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${escapeHtml(clip.name)} (${escapeHtml(clip.clip_hash)})">${escapeHtml(clip.name)}</div>
                  <div style="font-family:monospace;font-size:8.75px;color:#94A3B8;line-height:1.25;">${escapeHtml(clip.resolution)} • ${Math.round(clip.fps)}fps • ${clip.chunk_count}c • ${clip.size_mb}MB</div>
                  <div style="font-family:monospace;font-size:8.5px;color:#64748B;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${escapeHtml(clip.architecture_name)}">${escapeHtml(clip.architecture_name)}</div>
                  <div style="display:flex;gap:2px;flex-wrap:wrap;margin-top:1px;">${passTags}</div>
                </div>
                <div style="display:flex;gap:4px;justify-content:flex-end;margin-top:2px;">
                  <button class="ssg-deck-chip ${isSel ? "active" : ""}" data-act="load" style="flex:1;min-width:0;padding:3px 5px;font-size:9.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="Load this cached clip into Choreographer for instant playback">${isSel ? "✓ Loaded" : "Load"}</button>
                  <button class="ssg-deck-chip" data-act="del" style="flex-shrink:0;padding:3px 6px;font-size:9.5px;white-space:nowrap;border-color:rgba(255,51,51,0.4);color:#FCA5A5;" title="Permanently delete this cached clip folder from disk">🗑 Delete</button>
                </div>
              `;
              const thumbVideo = item.querySelector(".ssg-choreo-clip-thumb video");
              const thumbEmpty = item.querySelector(".ssg-choreo-clip-thumb-empty");
              if (thumbVideo) {
                thumbVideo.addEventListener("loadeddata", () => {
                  thumbVideo.style.display = "block";
                  if (thumbEmpty) thumbEmpty.style.display = "none";
                });
                thumbVideo.addEventListener("error", () => {
                  if (thumbVideo.dataset.fb !== "1") {
                    thumbVideo.dataset.fb = "1";
                    thumbVideo.src = fallbackThumbUrl;
                  } else {
                    thumbVideo.style.display = "none";
                    if (thumbEmpty) thumbEmpty.style.display = "flex";
                  }
                });
              }
              item.querySelector('[data-act="load"]').addEventListener("click", () => {
                revokeLocalPreview();
                cfg.active_clip_hash = clip.clip_hash;
                cfg.source_video = clip.clip_hash;
                node.setChunkIndex(1);
                node.onEngineSync();
                node.refreshPreviewVideo(true);
                renderTab("library");
              });
              item.querySelector('[data-act="del"]').addEventListener("click", async () => {
                if (!window.confirm(`Delete cached clip "${clip.name}" (${clip.size_mb} MB)?\nYour original source video is untouched.`)) return;
                const res = await fetch("/ssg/choreographer/delete_clip", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ clip_hash: clip.clip_hash, cache_dir: cfg.custom_cache_dir || "" })
                });
                if (res.ok) {
                  if (cfg.active_clip_hash === clip.clip_hash || cfg.source_video === clip.clip_hash) {
                    cfg.active_clip_hash = "";
                    cfg.source_video = "";
                  }
                  await node.fetchLibraryData();
                  node.onEngineSync();
                  buildSidebar(currentTab);
                  renderTab("library");
                }
              });
              gridEl.appendChild(item);
            }
          }
          libCard.appendChild(gridEl);
          wrap.appendChild(libCard);
        }

        function renderTab(tabId) {
          mainStage.innerHTML = "";
          const wrap = document.createElement("div");
          wrap.className = "ssg-choreo-modal-stage";
          if (tabId === "library") renderLibraryTab(wrap);
          else renderControlsTab(wrap);
          mainStage.appendChild(wrap);
        }

        buildSidebar(currentTab);
        renderTab(currentTab);
      };
    }
  });
})();
