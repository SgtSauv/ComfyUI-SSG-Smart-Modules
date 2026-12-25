// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_regional_engine.js
// Status: 6-Box Rainbow Spatial Stage, Drag/Resize Lifecycle & Parametric DNA Vault
// ==========================================================================

/**
 * SSG Smart Modules - Regional Spatial Engine
 * File: ./web/js/engines/ssg_regional_engine.js
 * 
 * V4 Decoupled Architecture Implementation
 * - Native Scoped Drag Lifecycle with explicit element PointerCapture
 * - Zero Window Listener Leaks & Zero LiteGraph Event Interception
 * - The 6-Slot Rainbow Architecture (Red, Orange, Yellow, Green, Blue, Purple)
 * - Integrated On-Box Micro Controls (Position Cycler & Actor Dropdown)
 * - Clean Callback Hooks: onBoxFocusChange, onManifestChange, onBoxRemoved, onAllBoxesCleared
 * - Native ResizeObserver for Zero-Race Stage Geometry Mounting
 * - Synchronous Actor Caching & Lazy DOM Hydration for DNA Vault
 */
const DEPTH_OPTIONS = ["FG", "MG", "BG"];
const POS_OPTIONS = ["AUTO", "Front", "3/4 L", "3/4 R", "Prof L", "Prof R", "Rear L", "Rear R", "Away"];
const SLOT_STYLE_OPTIONS = [
    { value: "match_scene", label: "Match Scene" },
    { value: "2d_anime", label: "2D / Anime Slot" }
];
const REGION_LABELS = { 1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F" };
const DEPTH_TO_ZINDEX = { "FG": 2, "MG": 1, "BG": 0 };

import {
    normalizeSlotStyle,
    LATENT_MIN_PX,
    isDitRegionalHost,
    getLatentGridStride,
    snapCoordsToLatentGrid,
    PLANE_STAGE_SPECS,
    PLANE_FOOTPRINT_SPECS,
    DEFAULT_PIN_PRESETS,
    clampAnchorXY,
    migrateBoxToAnchorXY,
    deriveFootprintFromAnchorXY,
    parseAspectRatioValue,
    resolveNativePixelBudget,
    computeRealOutputDimensions,
    getPlanePixelFloors,
    getDefaultDepthPlanesForCount,
    computeMaxSafeCastCount,
    resolveCharacterStature,
    computeStaggeredFootOffset,
    annotateSamePlaneNeighbors,
    ANATOMICAL_HORIZON_TICKS,
    detectPosePlacementHint,
    computeMagneticSnap,
    snapBoxToPlaneGeometry,
    revalidateBoxesGeometry,
    autoArrangeBoxes,
    clampStageCoords
} from './ssg_regional_geometry.js';

export {
    normalizeSlotStyle,
    LATENT_MIN_PX,
    isDitRegionalHost,
    getLatentGridStride,
    snapCoordsToLatentGrid,
    PLANE_STAGE_SPECS,
    PLANE_FOOTPRINT_SPECS,
    DEFAULT_PIN_PRESETS,
    clampAnchorXY,
    migrateBoxToAnchorXY,
    deriveFootprintFromAnchorXY,
    parseAspectRatioValue,
    resolveNativePixelBudget,
    computeRealOutputDimensions,
    getPlanePixelFloors,
    getDefaultDepthPlanesForCount,
    computeMaxSafeCastCount,
    resolveCharacterStature,
    computeStaggeredFootOffset,
    annotateSamePlaneNeighbors,
    ANATOMICAL_HORIZON_TICKS,
    detectPosePlacementHint,
    computeMagneticSnap,
    snapBoxToPlaneGeometry,
    revalidateBoxesGeometry,
    autoArrangeBoxes,
    clampStageCoords
};

export class SSGRegionalEngine {
    constructor(options = {}) {
        this.hostNode = options.hostNode || null;
        this.onBoxFocusChange = options.onBoxFocusChange || (() => { });
        this.onManifestChange = options.onManifestChange || (() => { });
        this.onBoxRemoved = options.onBoxRemoved || (() => { });
        this.onAllBoxesCleared = options.onAllBoxesCleared || (() => { });
        this.onGlobalPromptChange = options.onGlobalPromptChange || (() => { });
        this.onGlobalNegativeChange = options.onGlobalNegativeChange || (() => { });

        this.maxBoxes = 6;
        this.activeBoxIndex = 0; // 0 = Global Base (White)
        this.globalPrompt = "";
        this.globalNegative = "";
        this.globalDepth = "FG";
        this.globalActor = this.hostNode?.properties?.global_actor || "none";
        this.globalDnaPayload = null;
        this.isAutoGlobalActor = false;
        this._activeDnaDialect = "prose";

        // The 6-Slot Rainbow Palette
        this.palette = [
            "#FFFFFF", // 0: Global Canvas (White)
            "#EF4444", // 1: Region A (Red)
            "#F97316", // 2: Region B (Orange)
            "#EAB308", // 3: Region C (Yellow)
            "#22C55E", // 4: Region D (Green)
            "#3B82F6", // 5: Region E (Blue)
            "#A855F7"  // 6: Region F (Purple)
        ];

        this.boxes = new Map();
        this.stageElement = null;
        this.viewportContainer = null;
        this.promptBarContainer = null;
        this.promptInputElement = null;
        this.negativeInputElement = null;
        this.promptLabelElement = null;
        this.actorSelectElement = null;
        this.aspectRatio = "1:1";
        this.showGuides = true;
        this.snapToGuides = true;
        this._lastValidatedAspectRatio = null;
        this._activeSnapGuides = { x: [], y: [] };
        this._activeDrag = null;
        this._resizeObserver = null;

        // Authoritative Macro Spatial Layout Coordinates [X1, Y1, X2, Y2]
        this.layoutPresets = {
            "adjacent": [
                [0.08, 0.10, 0.48, 0.95],
                [0.52, 0.10, 0.92, 0.95]
            ],
            "trio": [
                [0.05, 0.10, 0.33, 0.95],
                [0.36, 0.10, 0.64, 0.95],
                [0.67, 0.10, 0.95, 0.95]
            ],
            "quad": [
                [0.02, 0.10, 0.25, 0.95],
                [0.27, 0.10, 0.50, 0.95],
                [0.52, 0.10, 0.75, 0.95],
                [0.77, 0.10, 0.98, 0.95]
            ],
            "penta": [
                [0.01, 0.10, 0.19, 0.95],
                [0.21, 0.10, 0.39, 0.95],
                [0.41, 0.10, 0.59, 0.95],
                [0.61, 0.10, 0.79, 0.95],
                [0.81, 0.10, 0.99, 0.95]
            ],
            "hexa": [
                [0.01, 0.10, 0.16, 0.95],
                [0.17, 0.10, 0.32, 0.95],
                [0.33, 0.10, 0.49, 0.95],
                [0.51, 0.10, 0.66, 0.95],
                [0.67, 0.10, 0.83, 0.95],
                [0.84, 0.10, 0.99, 0.95]
            ],
            "overlap": [
                [0.15, 0.10, 0.60, 0.95],
                [0.40, 0.10, 0.85, 0.95]
            ]
        };
    }

    setActiveBox(index) {
        this.activeBoxIndex = Math.max(0, Math.min(this.maxBoxes, index));
        this._updateBoxVisualClasses();
        this._updatePromptBarState();
        this.onBoxFocusChange(this.activeBoxIndex);
    }

    selectOrSpawnBox(index) {
        if (index === 0) {
            this.setActiveBox(0);
            return;
        }
        if (index > this.maxBoxes) return;
        if (!this.boxes.has(index)) {
            const totalCount = Math.max(1, Math.min(this.maxBoxes, this.boxes.size + 1));
            const pinPreset = DEFAULT_PIN_PRESETS[totalCount] || DEFAULT_PIN_PRESETS[2];
            const defaultPlanes = getDefaultDepthPlanesForCount(totalCount);
            const slotIdx = Math.min(pinPreset.length - 1, this.boxes.size);
            const anchorXY = clampAnchorXY(pinPreset[slotIdx] || [0.5, 0.38]);
            const plane = defaultPlanes[slotIdx] || "FG";
            const footprint = deriveFootprintFromAnchorXY(anchorXY, plane, 1.0);
            this.addBox(index, footprint, 24, false, plane, "", "AUTO", "none", null, false, false, anchorXY);
        }
        this.setActiveBox(index);
    }

  spawnFromCast(boxCount) {
    const targetCount = Math.max(1, Math.min(this.maxBoxes, Number(boxCount) || 1));
    if (this.boxes.size === targetCount) {
      this._notifyManifest();
      return;
    }
    const preservedPrompts = new Map();
    const preservedDepths = new Map();
    const preservedPositions = new Map();
    const preservedActors = new Map();
    const preservedCoords = new Map();
    const preservedDnaPayloads = new Map();
    const preservedManualGeo = new Map();
    const preservedAutoActor = new Map();
    const preservedOwnerSlotIds = new Map();

    for (const [id, box] of this.boxes.entries()) {
      const userP = box.user_prompt !== undefined ? box.user_prompt : (box.prompt || "");
      if (userP) preservedPrompts.set(id, userP);
      if (box.depth) preservedDepths.set(id, box.depth);
      if (box.position) preservedPositions.set(id, box.position);
      if (box.actor) preservedActors.set(id, box.actor);
      if (box.coords) preservedCoords.set(id, [...box.coords]);
      if (box.dna_payload) preservedDnaPayloads.set(id, box.dna_payload);
      preservedManualGeo.set(id, Boolean(box.isManualGeometry));
      preservedAutoActor.set(id, Boolean(box.isAutoActor));
      if (box.owner_slot_id) preservedOwnerSlotIds.set(id, box.owner_slot_id);
    }

    this.boxes.clear();
    for (let b = targetCount + 1; b <= this.maxBoxes; b++) {
      this.onBoxRemoved(b);
    }

    if (targetCount === 1) {
      const isManual = Boolean(preservedManualGeo.get(1));
      const prev = preservedCoords.get(1);
      const coords = (isManual && prev) ? prev : [0.25, 0.08, 0.75, 0.95];
      this.addBox(1, coords, 16, false, preservedDepths.get(1) || "FG", preservedPrompts.get(1) || "", preservedPositions.get(1) || "AUTO", preservedActors.get(1) || "none", preservedDnaPayloads.get(1) || null, isManual, Boolean(preservedAutoActor.get(1)), null, preservedOwnerSlotIds.get(1) || null);
    } else if (targetCount === 2) {
      this.applyLayoutPreset("adjacent", preservedPrompts, preservedDepths, preservedPositions, preservedActors, preservedCoords, preservedDnaPayloads, preservedManualGeo, preservedAutoActor, preservedOwnerSlotIds);
    } else if (targetCount === 3) {
      this.applyLayoutPreset("trio", preservedPrompts, preservedDepths, preservedPositions, preservedActors, preservedCoords, preservedDnaPayloads, preservedManualGeo, preservedAutoActor, preservedOwnerSlotIds);
    } else if (targetCount === 4) {
      this.applyLayoutPreset("quad", preservedPrompts, preservedDepths, preservedPositions, preservedActors, preservedCoords, preservedDnaPayloads, preservedManualGeo, preservedAutoActor, preservedOwnerSlotIds);
    } else if (targetCount === 5) {
      this.applyLayoutPreset("penta", preservedPrompts, preservedDepths, preservedPositions, preservedActors, preservedCoords, preservedDnaPayloads, preservedManualGeo, preservedAutoActor, preservedOwnerSlotIds);
    } else if (targetCount === 6) {
      this.applyLayoutPreset("hexa", preservedPrompts, preservedDepths, preservedPositions, preservedActors, preservedCoords, preservedDnaPayloads, preservedManualGeo, preservedAutoActor, preservedOwnerSlotIds);
    }

    this.setActiveBox(1);
    this._notifyManifest();
  }

  _isManualBox(box) {
    if (!box) return false;
    const hasUserText = Boolean((box.user_prompt || box.prompt || "").trim());
    const hasManualActor = Boolean(
      (box.actor && box.actor !== "none" && box.actor !== "auto" && !box.isAutoActor)
      || (box.dna_payload && !box.isAutoActor)
    );
    return Boolean(box.isManualGeometry || hasUserText || hasManualActor);
  }

  syncAutoBoxes(targetCount) {
    const clampedTarget = Math.max(0, Math.min(this.maxBoxes, Number(targetCount) || 0));
    const layoutByCount = {
      1: [[0.25, 0.08, 0.75, 0.95]],
      2: this.layoutPresets.adjacent,
      3: this.layoutPresets.trio,
      4: this.layoutPresets.quad,
      5: this.layoutPresets.penta,
      6: this.layoutPresets.hexa
    };

    const evictAutoBox = (id, box) => {
      if (box) {
        box.actor = "none";
        box.dna_payload = null;
        box.compiled_prompt = "";
        box.prompt = "";
        box.user_prompt = "";
        box.isAutoActor = false;
        box.isAutoCast = false;
      }
      this.boxes.delete(id);
      this.onBoxRemoved(id);
    };

    if (clampedTarget === 0) {
      let changed = false;
      for (const [id, box] of Array.from(this.boxes.entries())) {
        if (!this._isManualBox(box)) {
          evictAutoBox(id, box);
          changed = true;
        }
      }
      if (this.activeBoxIndex !== 0 && !this.boxes.has(this.activeBoxIndex)) {
        this.setActiveBox(0);
      }
      if (changed) {
        this.renderCanvas();
        this._updatePromptBarState();
        this._notifyManifest();
      }
      return;
    }

    const preset = layoutByCount[clampedTarget] || this.layoutPresets.adjacent;
    let changed = false;

    for (const [id, box] of Array.from(this.boxes.entries())) {
      if (id > clampedTarget && !this._isManualBox(box)) {
        evictAutoBox(id, box);
        changed = true;
      }
    }

    for (let i = 1; i <= clampedTarget; i++) {
      const pinPreset = DEFAULT_PIN_PRESETS[clampedTarget] || DEFAULT_PIN_PRESETS[2];
      const defaultPlanes = getDefaultDepthPlanesForCount(clampedTarget);
      const targetAnchor = clampAnchorXY(pinPreset[i - 1] || migrateBoxToAnchorXY(preset[i - 1] || [0.10, 0.10, 0.90, 0.95]));
      const targetPlane = defaultPlanes[i - 1] || "FG";
      const targetCoords = deriveFootprintFromAnchorXY(targetAnchor, targetPlane, 1.0);
      const existing = this.boxes.get(i);
      if (!existing) {
        this.boxes.set(i, {
          id: i, owner_slot_id: null, anchor_xy: targetAnchor, coords: targetCoords, feather: 24, inverted: false,
          depth: targetPlane, plane: targetPlane, position: "AUTO", slot_style: "match_scene", actor: "none", dna_payload: null,
          prompt: "", user_prompt: "", compiled_prompt: "",
          isManualGeometry: false, isAutoActor: false, isAutoCast: true
        });
        changed = true;
      } else if (!existing.isManualGeometry) {
        const prevA = existing.anchor_xy || [];
        if (prevA.length !== 2 || prevA.some((v, idx) => Math.abs(v - targetAnchor[idx]) > 1e-4)) {
          existing.anchor_xy = targetAnchor;
          existing.coords = deriveFootprintFromAnchorXY(targetAnchor, existing.depth || targetPlane, existing.stature_scale || 1.0);
          changed = true;
        }
      }
    }

    if (this.activeBoxIndex !== 0 && !this.boxes.has(this.activeBoxIndex)) {
      this.setActiveBox(this.boxes.has(1) ? 1 : 0);
    }
    if (changed) {
      this.renderCanvas();
      this._updatePromptBarState();
      this._notifyManifest();
    }
  }

  getLowestFreeBoxId() {
    for (let i = 1; i <= this.maxBoxes; i++) {
      if (!this.boxes.has(i)) return i;
    }
    return null;
  }

  findBoxIdByOwnerSlotId(slotId) {
    if (!slotId) return null;
    const target = String(slotId).trim();
    if (!target) return null;
    for (const [id, box] of this.boxes.entries()) {
      if (box && box.owner_slot_id === target) {
        return id;
      }
    }
    return null;
  }

  snapshotBoxState(boxId) {
    const box = this.boxes.get(boxId);
    if (!box) return null;
    const anchorXY = Array.isArray(box.anchor_xy) && box.anchor_xy.length >= 2
      ? clampAnchorXY(box.anchor_xy)
      : migrateBoxToAnchorXY(box);
    const depthVal = String(box.depth || box.plane || "FG").toUpperCase();
    const statureScale = (typeof box.stature_scale === "number" && Number.isFinite(box.stature_scale))
      ? box.stature_scale
      : 1.0;
    const coords = (Array.isArray(box.coords) && box.coords.length === 4)
      ? [...box.coords]
      : deriveFootprintFromAnchorXY(anchorXY, depthVal, statureScale);
    const userPrompt = box.user_prompt !== undefined ? String(box.user_prompt || "") : String(box.prompt || "");
    return {
      id: boxId,
      owner_slot_id: box.owner_slot_id || null,
      anchor_xy: anchorXY,
      coords,
      plane: depthVal,
      depth: depthVal,
      position: box.position || "AUTO",
      slot_style: normalizeSlotStyle(box.slot_style),
      actor: box.actor || "none",
      dna_payload: box.dna_payload ? JSON.parse(JSON.stringify(box.dna_payload)) : null,
      stature: box.stature || "standard",
      stature_scale: statureScale,
      feather: box.feather || 24,
      inverted: Boolean(box.inverted),
      prompt: userPrompt,
      user_prompt: userPrompt,
      isManualGeometry: Boolean(box.isManualGeometry),
      isAutoActor: Boolean(box.isAutoActor),
      isAutoCast: Boolean(box.isAutoCast)
    };
  }

  restoreBoxFromSnapshot(snapshot, preferredId = null) {
    if (!snapshot || typeof snapshot !== "object") return null;
    const prefNum = Number(preferredId !== null && preferredId !== undefined ? preferredId : snapshot.id);
    const targetId = (Number.isInteger(prefNum) && prefNum >= 1 && prefNum <= this.maxBoxes && !this.boxes.has(prefNum))
      ? prefNum
      : this.getLowestFreeBoxId();
    if (!targetId) return null;

    const depthVal = String(snapshot.depth || snapshot.plane || "FG").toUpperCase();
    const statureScale = (typeof snapshot.stature_scale === "number" && Number.isFinite(snapshot.stature_scale))
      ? snapshot.stature_scale
      : 1.0;
    const anchorXY = Array.isArray(snapshot.anchor_xy) && snapshot.anchor_xy.length >= 2
      ? clampAnchorXY(snapshot.anchor_xy)
      : migrateBoxToAnchorXY(snapshot);
    const coords = (Array.isArray(snapshot.coords) && snapshot.coords.length === 4)
      ? this._clampCoords(snapshot.coords.map(Number))
      : deriveFootprintFromAnchorXY(anchorXY, depthVal, statureScale);
    const userPrompt = snapshot.user_prompt !== undefined ? String(snapshot.user_prompt || "") : String(snapshot.prompt || "");

    this.boxes.set(targetId, {
      id: targetId,
      owner_slot_id: snapshot.owner_slot_id || null,
      anchor_xy: anchorXY,
      coords,
      feather: snapshot.feather || 24,
      inverted: Boolean(snapshot.inverted),
      depth: depthVal,
      plane: depthVal,
      stature: snapshot.stature || "standard",
      stature_scale: statureScale,
      position: snapshot.position || "AUTO",
      slot_style: normalizeSlotStyle(snapshot.slot_style),
      actor: snapshot.actor || "none",
      dna_payload: snapshot.dna_payload ? JSON.parse(JSON.stringify(snapshot.dna_payload)) : null,
      prompt: userPrompt,
      user_prompt: userPrompt,
      compiled_prompt: "",
      isManualGeometry: Boolean(snapshot.isManualGeometry),
      isAutoActor: Boolean(snapshot.isAutoActor),
      isAutoCast: Boolean(snapshot.isAutoCast)
    });
    return targetId;
  }

  reflowNonManualBoxes() {
    const activeIds = Array.from(this.boxes.keys())
      .filter(id => id >= 1 && id <= this.maxBoxes)
      .sort((a, b) => a - b);
    const count = activeIds.length;
    if (count === 0) return false;
    const pinPreset = DEFAULT_PIN_PRESETS[count] || DEFAULT_PIN_PRESETS[Math.min(6, count)] || DEFAULT_PIN_PRESETS[2];
    const defaultPlanes = getDefaultDepthPlanesForCount(count);
    let changed = false;

    activeIds.forEach((boxId, idx) => {
      const box = this.boxes.get(boxId);
      if (!box || box.isManualGeometry) return;
      const targetAnchor = clampAnchorXY(pinPreset[idx] || [0.5, 0.38]);
      const targetPlane = String(box.depth || box.plane || defaultPlanes[idx] || "FG").toUpperCase();
      const targetCoords = deriveFootprintFromAnchorXY(targetAnchor, targetPlane, box.stature_scale || 1.0);
      const prevA = Array.isArray(box.anchor_xy) ? box.anchor_xy : [];
      if (prevA.length !== 2 || prevA.some((v, k) => Math.abs(v - targetAnchor[k]) > 1e-4)) {
        box.anchor_xy = targetAnchor;
        box.coords = targetCoords;
        box.depth = targetPlane;
        box.plane = targetPlane;
        changed = true;
      }
    });
    return changed;
  }

  compactBoxes() {
    const sortedEntries = Array.from(this.boxes.entries())
      .filter(([id]) => id >= 1 && id <= this.maxBoxes)
      .sort((a, b) => a[0] - b[0]);

    const idRemap = new Map();
    const nextBoxes = new Map();
    sortedEntries.forEach(([oldId, box], idx) => {
      const newId = idx + 1;
      idRemap.set(oldId, newId);
      box.id = newId;
      nextBoxes.set(newId, box);
    });

    this.boxes = nextBoxes;
    if (this.activeBoxIndex > 0) {
      if (idRemap.has(this.activeBoxIndex)) {
        this.activeBoxIndex = idRemap.get(this.activeBoxIndex);
      } else {
        this.activeBoxIndex = this.boxes.size > 0 ? 1 : 0;
      }
    }
    this.reflowNonManualBoxes();
    return idRemap;
  }

  setBoxAnchor(boxId, anchorXY, isManual = false) {
    const box = this.boxes.get(boxId);
    if (!box || !Array.isArray(anchorXY) || anchorXY.length < 2) return false;
    if (!isManual && box.isManualGeometry) return false;
    const clamped = clampAnchorXY(anchorXY);
    const rawFootprint = deriveFootprintFromAnchorXY(clamped, box.depth || box.plane || "FG", box.stature_scale || 1.0);
    box.coords = this.snapCoordsToLatentGrid(rawFootprint);
    box.anchor_xy = clamped;
    if (isManual) box.isManualGeometry = true;
    this.renderCanvas();
    this._updatePromptBarState();
    return true;
  }

  setBoxCoords(boxId, coords, isManual = false) {
    const box = this.boxes.get(boxId);
    if (!box || !Array.isArray(coords) || coords.length !== 4) return false;
    if (!isManual && box.isManualGeometry) return false;
    box.coords = this.snapCoordsToLatentGrid(this._clampCoords(coords.map(Number)));
    box.anchor_xy = migrateBoxToAnchorXY(box.coords);
    if (isManual) box.isManualGeometry = true;
    this.renderCanvas();
    this._updatePromptBarState();
    return true;
  }

  applyLayoutPreset(layoutType, preservedPrompts = null, preservedDepths = null, preservedPositions = null, preservedActors = null, preservedCoords = null, preservedDnaPayloads = null, preservedManualGeo = null, preservedAutoActor = null, preservedOwnerSlotIds = null) {
    const preset = this.layoutPresets[layoutType] || this.layoutPresets["adjacent"];

    if (!preservedPrompts) preservedPrompts = new Map();
    if (!preservedDepths) preservedDepths = new Map();
    if (!preservedPositions) preservedPositions = new Map();
    if (!preservedActors) preservedActors = new Map();
    if (!preservedCoords) preservedCoords = new Map();
    if (!preservedDnaPayloads) preservedDnaPayloads = new Map();
    if (!preservedManualGeo) preservedManualGeo = new Map();
    if (!preservedAutoActor) preservedAutoActor = new Map();
    if (!preservedOwnerSlotIds) preservedOwnerSlotIds = new Map();

    this.boxes.clear();
    preset.forEach((coords, idx) => {
      const boxId = idx + 1;
      if (boxId <= this.maxBoxes) {
        const defaultDepth = idx === 0 ? "FG" : (idx === 1 ? "MG" : "BG");
        const pVal = preservedPrompts.get(boxId) || "";
        const prevC = preservedCoords.get(boxId);
        const isManual = Boolean(preservedManualGeo.get(boxId));

        let finalCoords = [...coords];
        if (isManual && prevC && prevC.length === 4) {
          finalCoords = [...prevC];
        } else if (prevC && prevC.length === 4) {
          const bw = prevC[2] - prevC[0];
          const bh = prevC[3] - prevC[1];
          const isProne = (bw / Math.max(0.01, bh)) > 1.35;
          const isCustomY = (prevC[1] > 0.20 || prevC[3] < 0.85);

          if (isProne) {
            finalCoords = [...prevC];
          } else if (isCustomY) {
            finalCoords = [coords[0], prevC[1], coords[2], prevC[3]];
          }
        }

        const finalClamped = this._clampCoords(finalCoords);
        const depthVal = preservedDepths.get(boxId) || defaultDepth;
        const pinPreset = DEFAULT_PIN_PRESETS[preset.length] || DEFAULT_PIN_PRESETS[2];
        const anchorXY = isManual ? migrateBoxToAnchorXY(finalClamped) : clampAnchorXY(pinPreset[idx] || migrateBoxToAnchorXY(finalClamped));

        this.boxes.set(boxId, {
          id: boxId,
          owner_slot_id: preservedOwnerSlotIds.get(boxId) || null,
          anchor_xy: anchorXY,
          coords: isManual ? finalClamped : deriveFootprintFromAnchorXY(anchorXY, depthVal, 1.0),
          feather: 24,
          inverted: false,
          depth: depthVal,
          plane: depthVal,
          position: preservedPositions.get(boxId) || "AUTO",
          slot_style: "match_scene",
          actor: preservedActors.get(boxId) || "none",
          dna_payload: preservedDnaPayloads.get(boxId) || null,
          prompt: pVal,
          user_prompt: pVal,
          isManualGeometry: isManual,
          isAutoActor: Boolean(preservedAutoActor.get(boxId))
        });
      }
    });

    this.setActiveBox(1);
    this.renderCanvas();
    this._updatePromptBarState();
    this._notifyManifest();
  }
    addBox(id, coords = [0.2, 0.1, 0.8, 0.9], feather = 24, inverted = false, depth = "FG", prompt = "", position = "AUTO", actor = "none", dnaPayload = null, isManualGeometry = false, isAutoActor = false, anchorXY = null, ownerSlotId = null) {
        if (id < 1 || id > this.maxBoxes) return null;
        const cleanP = prompt || "";
        const depthVal = depth || "FG";
        const clampedCoords = this.snapCoordsToLatentGrid(this._clampCoords(coords));
        const resolvedAnchor = Array.isArray(anchorXY) && anchorXY.length >= 2
            ? clampAnchorXY(anchorXY)
            : migrateBoxToAnchorXY(clampedCoords);
        const boxData = {
            id,
            owner_slot_id: ownerSlotId || null,
            anchor_xy: resolvedAnchor,
            coords: clampedCoords,
            feather,
            inverted,
            depth: depthVal,
            plane: depthVal,
            position: position || "AUTO",
            slot_style: "match_scene",
            actor: actor || "none",
            dna_payload: dnaPayload || null,
            prompt: cleanP,
            user_prompt: cleanP,
            isManualGeometry: Boolean(isManualGeometry),
            isAutoActor: Boolean(isAutoActor)
        };
        this.boxes.set(id, boxData);
        this.renderCanvas();
        this._notifyManifest();
        return boxData;
    }

    removeBox(id) {
        if (this.boxes.has(id)) {
            this.boxes.delete(id);
            this.onBoxRemoved(id);
            if (this.activeBoxIndex === id) {
                this.setActiveBox(0);
            }
            this.renderCanvas();
            this._notifyManifest();
        }
    }

    clearAllBoxes() {
        if (this.stageElement) {
            this.stageElement.style.borderColor = this.palette[0] || "#FFFFFF";
        }
        this.boxes.clear();
        this._cleanActiveDrag();
        this.onAllBoxesCleared();
        this.activeBoxIndex = 0;
        this.setActiveBox(0);
        this.renderCanvas();
        this._updatePromptBarState();
        this._notifyManifest();
    }

    clearAutoRolledState() {
        for (const [id, box] of Array.from(this.boxes.entries())) {
            box.compiled_prompt = "";
            if (!this._isManualBox(box)) {
                box.actor = "none";
                box.dna_payload = null;
                box.isAutoActor = false;
                box.isAutoCast = false;
                this.boxes.delete(id);
                this.onBoxRemoved(id);
            } else if (box.isAutoActor === true || box.actor === "auto") {
                box.actor = "none";
                box.dna_payload = null;
                box.isAutoActor = false;
            }
        }
        if (this.isAutoGlobalActor) {
            this.globalActor = "none";
            this.globalDnaPayload = null;
            this.isAutoGlobalActor = false;
            if (this.hostNode?.properties) {
                this.hostNode.properties.global_actor = "none";
            }
        }
        if (this.activeBoxIndex !== 0 && !this.boxes.has(this.activeBoxIndex)) {
            this.setActiveBox(0);
        }
        this.renderCanvas();
        this._updatePromptBarState();
        this._notifyManifest();
    }

    setBoxPrompt(id, promptText, isNegative = false) {
        const cleanVal = String(promptText ?? "");
        if (id === 0) {
            if (isNegative) {
                this.globalNegative = cleanVal;
                this.onGlobalNegativeChange(cleanVal);
            } else {
                this.globalPrompt = cleanVal;
                this.onGlobalPromptChange(cleanVal);
            }
            if (typeof this.hostNode?.updateTokenHealthMeter === "function") {
                this.hostNode.updateTokenHealthMeter();
            }
            if (this.stageElement && this.showGuides && !this._activeDrag) {
                this._renderCompositionOverlay();
            }
            if (this.hostNode && typeof this.hostNode._schedulePromptStateSync === "function") {
                this.hostNode._schedulePromptStateSync();
            } else {
                this._notifyManifest();
            }
            return;
        }

        // For Regional Boxes (1-6)
        const box = this.boxes.get(id);
        if (box) {
            if (isNegative) {
                box.user_negative = cleanVal;
                box.negative = cleanVal;
            } else {
                box.user_prompt = cleanVal;
                box.prompt = cleanVal;
            }
            if (typeof this.hostNode?.updateTokenHealthMeter === "function") {
                this.hostNode.updateTokenHealthMeter();
            }
            if (this.stageElement && this.showGuides && !this._activeDrag) {
                this._renderCompositionOverlay();
            }
            if (this.hostNode && typeof this.hostNode._schedulePromptStateSync === "function") {
                this.hostNode._schedulePromptStateSync();
            } else {
                this._notifyManifest();
            }
        }
    }

    setBoxMetadata(id, key, val) {
        if (id === 0 && key === "depth") {
            this.globalDepth = val;
            this.renderCanvas();
            this._updatePromptBarState();
            this._notifyManifest();
            if (typeof this.hostNode?.renderPreviewDeck === "function") {
                this.hostNode.renderPreviewDeck();
            }
            return;
        }
        const box = this.boxes.get(id);
        if (box) {
            box[key] = val;
            if (key === "depth") {
                box.plane = val;
                const anchor = migrateBoxToAnchorXY(box);
                box.anchor_xy = anchor;
                box.coords = deriveFootprintFromAnchorXY(anchor, val, box.stature_scale || 1.0);
                if (this.isGeneratorArmed()) {
                    this._snapBoxToPlaneGeometry(box, this._lastStageSeed || 1);
                }
            }
            this.renderCanvas();
            this._updatePromptBarState();
            this._notifyManifest();
            if (typeof this.hostNode?.renderPreviewDeck === "function") {
                this.hostNode.renderPreviewDeck();
            }
        }
    }

    isGeneratorArmed() {
        return Boolean(this.hostNode?.generatorEngine?.isArmed);
    }

    getActiveOutputGeometry(nativePixelsOverride = null, aspectRatioOverride = null) {
        const ar = aspectRatioOverride || this.aspectRatio || "1:1";
        const specOrBudget = nativePixelsOverride || this.hostNode || null;
        const dimensions = computeRealOutputDimensions(ar, specOrBudget, 64);
        const floors = getPlanePixelFloors(dimensions.nativePixels);
        return { dimensions, floors };
    }

    isDitArchitectureActive(familyOverride = null) {
        return isDitRegionalHost(familyOverride || this.hostNode || null);
    }

    getLatentStride(familyOverride = null) {
        return getLatentGridStride(familyOverride || this.hostNode || null);
    }

    snapCoordsToLatentGrid(coords, { geom = null, stride = null, minBoxPx = null } = {}) {
        const activeGeom = geom || this.getActiveOutputGeometry();
        const activeStride = (stride === 8 || stride === 16) ? stride : this.getLatentStride();
        return snapCoordsToLatentGrid(coords, activeGeom.dimensions, activeStride, minBoxPx);
    }

    revalidateBoxesForGeometry(geomOverride = null) {
        const geom = geomOverride || this.getActiveOutputGeometry();
        const { dimensions, floors } = geom;
        const stride = this.getLatentStride();
        this._lastValidatedAspectRatio = this.aspectRatio || "1:1";
        return revalidateBoxesGeometry(this.boxes, { dimensions, floors, stride });
    }

    _snapBoxToPlaneGeometry(box, seed = 1, indexInPlane = 0, planeCount = 1, geomOverride = null, strideOverride = null) {
        const { dimensions, floors } = geomOverride || this.getActiveOutputGeometry();
        const stride = (strideOverride === 8 || strideOverride === 16) ? strideOverride : this.getLatentStride();
        snapBoxToPlaneGeometry(box, { dimensions, floors, stride, seed, indexInPlane, planeCount });
    }

    autoArrangeBoxes(options = {}) {
        const {
            boxIds = null,
            seed = this._lastStageSeed || 1,
            aspectRatio = null,
            nativePixels = null,
            modelFamily = null,
            respectManualGeometry = false,
            assignDepthPlanes = null,
            render = true,
            notify = true
        } = options || {};

        if (!this.boxes || this.boxes.size === 0) return null;
        const geom = this.getActiveOutputGeometry(nativePixels, aspectRatio);
        const isDit = this.isDitArchitectureActive(modelFamily);
        const stride = isDit ? 16 : 8;

        const result = autoArrangeBoxes(this.boxes, {
            boxIds,
            maxBoxes: this.maxBoxes,
            seed,
            aspectRatio: aspectRatio || this.aspectRatio || "1:1",
            nativePixels,
            hostNode: this.hostNode,
            modelFamily,
            isDit,
            stride,
            geom,
            respectManualGeometry,
            assignDepthPlanes
        });

        const hasCandidates = Array.isArray(boxIds)
            ? boxIds.some(id => this.boxes.has(id))
            : Array.from(this.boxes.keys()).some(id => {
                if (id < 1 || id > this.maxBoxes) return false;
                const b = this.boxes.get(id);
                return b && (!respectManualGeometry || !b.isManualGeometry);
            });
        if (!hasCandidates) return result;

        if (render) this.renderCanvas();
        if (notify) this._notifyManifest();
        return result;
    }

    applyGeneratorStageGeometry(options = {}) {
        const {
            seed = 1,
            aspectRatio = null,
            nativePixels = null,
            charLorasByBox = null,
            dnaVault = null,
            rolledStuntEntries = null,
            respectManualGeometry = true,
            assignDefaultPlanes = false
        } = options || {};

        if (!this.boxes || this.boxes.size === 0) return null;
        this._lastStageSeed = seed;
        const geom = this.getActiveOutputGeometry(nativePixels, aspectRatio);
        const { dimensions } = geom;

        const orderedIds = Array.from(this.boxes.keys()).filter(id => id >= 1 && id <= this.maxBoxes).sort((a, b) => a - b);
        const defaultPlanes = getDefaultDepthPlanesForCount(orderedIds.length);
        const autoIds = [];

        orderedIds.forEach((boxId, idx) => {
            const box = this.boxes.get(boxId);
            if (!box) return;
            if (assignDefaultPlanes && !box.isManualGeometry) {
                box.depth = defaultPlanes[idx] || "FG";
            }
            box.plane = String(box.depth || "FG").toUpperCase();

            const lora = charLorasByBox instanceof Map ? charLorasByBox.get(boxId) : (charLorasByBox?.[boxId] || null);
            let dnaVaultEntry = null;
            if (!box.dna_payload && typeof box.actor === "string" && box.actor.startsWith("dna:") && Array.isArray(dnaVault)) {
                const key = box.actor.slice(4).trim().toLowerCase();
                dnaVaultEntry = dnaVault.find(d => String(d?.id || "").toLowerCase() === key || String(d?.name || "").toLowerCase() === key) || null;
            }
            const stuntEntry = rolledStuntEntries instanceof Map ? rolledStuntEntries.get(boxId) : null;
            const stuntText = stuntEntry ? `${stuntEntry.booru || ""} ${stuntEntry.prose || ""}` : "";
            const stature = resolveCharacterStature({ lora, dnaPayload: box.dna_payload, dnaVaultEntry, stuntText });
            box.stature = stature.tier;
            box.stature_scale = stature.scale;

            if (!respectManualGeometry || !box.isManualGeometry) {
                autoIds.push(boxId);
            }
        });

        if (autoIds.length > 0) {
            this.autoArrangeBoxes({
                boxIds: autoIds,
                seed,
                aspectRatio,
                nativePixels,
                respectManualGeometry,
                assignDepthPlanes: assignDefaultPlanes || this.isDitArchitectureActive(),
                render: false,
                notify: false
            });
        }

        this.renderCanvas();
        this._notifyManifest();
        return geom;
    }

    setAspectRatio(ratioString) {
        this.aspectRatio = ratioString || "1:1";
        const boxesUpdated = this.revalidateBoxesForGeometry();
        this.updateGeometry();
        if (boxesUpdated) {
            this.renderCanvas();
            this._updatePromptBarState();
            this._notifyManifest();
        }
    }

    mount(viewportContainer, dockControlsContainer = null) {
        if (!viewportContainer) return;
        this.cleanup();
        this.viewportContainer = viewportContainer;
        viewportContainer.innerHTML = "";
        viewportContainer.style.cssText = "position: relative; width: 100%; height: 100%; min-height: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #06080D; border: 1px solid #1E293B; border-radius: 4px; overflow: hidden; box-sizing: border-box; padding: 6px;";

        const stageWrapper = document.createElement("div");
        stageWrapper.className = "ssg-regional-stage-wrapper";
        stageWrapper.style.cssText = "position: relative; width: 100%; height: 100%; flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; overflow: hidden;";
        this.stageWrapper = stageWrapper;
        viewportContainer.appendChild(stageWrapper);

        this.stageElement = document.createElement("div");
        this.stageElement.className = "ssg-regional-stage";
        this.stageElement.style.cssText = "position: relative; box-shadow: 0 0 18px rgba(0,0,0,0.85); border: 2px solid #FFFFFF; background: #111827; cursor: default; user-select: none; touch-action: none; flex-shrink: 0;";
        stageWrapper.appendChild(this.stageElement);

        const controlsHost = dockControlsContainer || viewportContainer;
        if (dockControlsContainer) dockControlsContainer.innerHTML = "";
        this._mountSlotControlBar(controlsHost);
        this._mountPromptBar(controlsHost);
        this._bindStageEvents();

        if (window.ResizeObserver) {
            this._resizeObserver = new ResizeObserver(() => {
                this.updateGeometry();
            });
            this._resizeObserver.observe(stageWrapper);
        }
        this.updateGeometry();
        requestAnimationFrame(() => this.updateGeometry());
        this.renderCanvas();
        this._updatePromptBarState();
    }

    cleanup() {
        this._cleanActiveDrag();
        if (this._resizeObserver) {
            this._resizeObserver.disconnect();
            this._resizeObserver = null;
        }
    }

    updateGeometry() {
        const aspectChanged = this._lastValidatedAspectRatio !== (this.aspectRatio || "1:1");
        const boxesRevalidated = aspectChanged ? this.revalidateBoxesForGeometry() : false;
        if (!this.stageElement || !this.viewportContainer) {
            return;
        }
        const parentWrapper = this.stageElement.parentElement;
        if (!parentWrapper) return;
        const parentW = parentWrapper.clientWidth - 16;
        const parentH = parentWrapper.clientHeight - 16;
        if (parentW <= 0 || parentH <= 0) return;

        let [rw, rh] = [1, 1];
        if (this.aspectRatio.includes(":")) {
            const parts = this.aspectRatio.split(":").map(Number);
            if (parts.length === 2 && parts[0] > 0 && parts[1] > 0) {
                [rw, rh] = parts;
            }
        }

        const targetRatio = rw / rh;
        let finalW, finalH;
        if (parentW / parentH > targetRatio) {
            finalH = parentH;
            finalW = parentH * targetRatio;
        } else {
            finalW = parentW;
            finalH = parentW / targetRatio;
        }

        const wPx = `${Math.max(100, Math.floor(finalW))}px`;
        const hPx = `${Math.max(100, Math.floor(finalH))}px`;
        if (this.stageElement.style.width !== wPx || this.stageElement.style.height !== hPx || boxesRevalidated) {
            this.stageElement.style.width = wPx;
            this.stageElement.style.height = hPx;
            this.renderCanvas();
        }
    }

    _resolveDnaDialectKey(targetDialect = null) {
        const raw = targetDialect || (typeof this.hostNode?.resolveDialectKey === "function" ? this.hostNode.resolveDialectKey() : (this.hostNode?.activeDialect || "AUTO"));
        const upper = String(raw || "AUTO").toUpperCase();
        if (upper.includes("NATURAL")) return "natural";
        if (upper.includes("PONY") || upper.includes("SCORE")) return "pony";
        if (upper.includes("BOORU") || upper.includes("DANBOORU")) return "booru";
        if (upper.includes("STANDARD") || upper.includes("PROSE")) return "prose";

        const fam = String(this.hostNode?.upstreamFamily || "").toLowerCase();
        if (["flux", "krea", "sd3", "qwen", "moss", "ernie", "ideogram", "lumina", "sana", "chroma", "z_image", "hunyuan"].some(k => fam.includes(k))) {
            return "natural";
        }
        if (fam.includes("illustrious") || fam.includes("noob")) return "booru";
        if (fam.includes("pony")) return "pony";
        return "prose";
    }

    _selectDnaTextFromPayload(dnaPayload, dialectKey, isNegative = false) {
        if (!dnaPayload || typeof dnaPayload !== "object") return "";
        const compiled = dnaPayload.compiled_dialects;
        if (!compiled || typeof compiled !== "object") return "";
        const bucket = isNegative ? compiled.negative : compiled.positive;
        if (!bucket || typeof bucket !== "object") return "";

        const orders = {
            natural: ["natural", "prose", "booru", "pony"],
            booru: ["booru", "pony", "prose", "natural"],
            pony: ["pony", "booru", "prose", "natural"],
            prose: ["prose", "natural", "booru", "pony"]
        };
        const order = orders[dialectKey] || orders.prose;
        for (const k of order) {
            if (typeof bucket[k] === "string" && bucket[k].trim()) {
                return bucket[k].trim();
            }
        }
        return "";
    }

    getCompiledDnaForBox(boxId, targetDialect = null, isNegative = false) {
        const dialectKey = this._resolveDnaDialectKey(targetDialect);
        if (boxId === 0) {
            if (this.boxes && this.boxes.size > 0) return "";
            return this._selectDnaTextFromPayload(this.globalDnaPayload, dialectKey, isNegative);
        }
        const box = this.boxes.get(boxId);
        if (!box || !box.dna_payload) return "";
        return this._selectDnaTextFromPayload(box.dna_payload, dialectKey, isNegative);
    }

    attachDnaToBox(boxId, dnaPayload, actorId = null) {
        if (!dnaPayload || typeof dnaPayload !== "object") return;
        const resolvedActor = actorId || (dnaPayload.name && dnaPayload.name !== "Custom_Bae" ? `dna:${dnaPayload.name}` : "dna:custom");
        const dialectKey = this._resolveDnaDialectKey();
        const stampedPayload = Object.assign({}, dnaPayload, {
            _active_dialect: dialectKey,
            _compiled_positive: this._selectDnaTextFromPayload(dnaPayload, dialectKey, false),
            _compiled_negative: this._selectDnaTextFromPayload(dnaPayload, dialectKey, true)
        });

        if (boxId === 0) {
            this.globalDnaPayload = stampedPayload;
            this.globalActor = resolvedActor;
            this.isAutoGlobalActor = false;
            if (this.hostNode) {
                this.hostNode.properties = this.hostNode.properties || {};
                this.hostNode.properties.global_actor = resolvedActor;
                if (this.hostNode.generatorEngine?.isArmed) {
                    this.hostNode.castSize = "1";
                    this.hostNode.generatorEngine.castSize = "1";
                    if (this.boxes && this.boxes.size > 0) {
                        this.boxes.clear();
                        this.activeBoxIndex = 0;
                        this.onAllBoxesCleared();
                    }
                }
            }
            for (const box of this.boxes.values()) {
                if (box.dna_payload || String(box.actor || "").startsWith("dna:")) {
                    box.dna_payload = null;
                    if (String(box.actor || "").startsWith("dna:")) {
                        box.actor = "none";
                    }
                }
            }
        } else {
            const box = this.boxes.get(boxId);
            if (!box) return;
            box.dna_payload = stampedPayload;
            box.actor = resolvedActor;
            box.isAutoActor = false;
            this.globalDnaPayload = null;
            if (String(this.globalActor || "").startsWith("dna:")) {
                this.globalActor = "none";
                this.isAutoGlobalActor = false;
                if (this.hostNode) {
                    this.hostNode.properties = this.hostNode.properties || {};
                    this.hostNode.properties.global_actor = "none";
                }
            }
        }

        this._ensureCustomActorOption(this.actorSelectElement, resolvedActor, stampedPayload.name);
        this.renderCanvas();
        this._updatePromptBarState();
        this._notifyManifest();
    }

    clearDnaOnBox(boxId) {
        if (boxId === 0) {
            this.globalDnaPayload = null;
        } else {
            const box = this.boxes.get(boxId);
            if (box) box.dna_payload = null;
        }
    }

    recompileAttachedDNA(targetDialect = null) {
        const dialectKey = this._resolveDnaDialectKey(targetDialect);
        this._activeDnaDialect = dialectKey;

        if (this.globalDnaPayload && typeof this.globalDnaPayload === "object") {
            this.globalDnaPayload._active_dialect = dialectKey;
            this.globalDnaPayload._compiled_positive = this._selectDnaTextFromPayload(this.globalDnaPayload, dialectKey, false);
            this.globalDnaPayload._compiled_negative = this._selectDnaTextFromPayload(this.globalDnaPayload, dialectKey, true);
        }

        for (const box of this.boxes.values()) {
            if (box.dna_payload && typeof box.dna_payload === "object") {
                box.dna_payload._active_dialect = dialectKey;
                box.dna_payload._compiled_positive = this._selectDnaTextFromPayload(box.dna_payload, dialectKey, false);
                box.dna_payload._compiled_negative = this._selectDnaTextFromPayload(box.dna_payload, dialectKey, true);
            }
        }

        this._updatePromptBarState();
        if (typeof this.hostNode?.renderPreviewDeck === "function") {
            this.hostNode.renderPreviewDeck();
        }
        if (typeof this.hostNode?.updateTokenHealthMeter === "function") {
            this.hostNode.updateTokenHealthMeter();
        }
        return dialectKey;
    }

    _ensureCustomActorOption(selectEl, actorValue, labelName = "Custom_Bae") {
        if (!selectEl || !actorValue || !String(actorValue).startsWith("dna:")) return;
        const exists = Array.from(selectEl.options || []).some(o => o.value === actorValue);
        if (!exists) {
            const opt = document.createElement("option");
            opt.value = actorValue;
            opt.textContent = actorValue === "dna:custom" ? `🧬 ${labelName || "Custom_Bae"}` : actorValue.replace("dna:", "");
            selectEl.appendChild(opt);
        }
    }

    getCurrentActor() {
        if (this.activeBoxIndex === 0) {
            return this.globalActor || this.hostNode?.properties?.global_actor || "none";
        }
        const box = this.boxes.get(this.activeBoxIndex);
        return (box && box.actor) ? box.actor : "none";
    }

    async _populateActorDropdown(selectEl) {
        if (!selectEl) return;
        const activeActor = this.getCurrentActor();
        selectEl.innerHTML = "";

        const defaultOptions = [
            { value: "none", label: "None (Prompt Only)" },
            { value: "female", label: "Female (1girl)" },
            { value: "male", label: "Male (1boy)" },
            { value: "stunt_female", label: "Stunt Double (F)" },
            { value: "stunt_male", label: "Stunt Double (M)" }
        ];

        defaultOptions.forEach(opt => {
            const option = document.createElement("option");
            option.value = opt.value;
            option.textContent = opt.label;
            if (opt.value === activeActor) option.selected = true;
            selectEl.appendChild(option);
        });

        selectEl.value = activeActor;

        try {
            const res = await fetch("/ssg/dna_chars");
            if (res.ok) {
                const json = await res.json();
                const files = json.files || [];

                if (files.length > 0) {
                    const existingGroup = selectEl.querySelector("optgroup");
                    if (existingGroup) existingGroup.remove();

                    const optgroup = document.createElement("optgroup");
                    optgroup.label = "Build-a-Bae DNA Vault";

                    files.forEach(f => {
                        const cleanName = f.replace(/\.json$/i, "");
                        const option = document.createElement("option");
                        option.value = `dna:${cleanName}`;
                        option.textContent = cleanName;
                        if (option.value === this.getCurrentActor()) option.selected = true;
                        optgroup.appendChild(option);
                    });

                    selectEl.appendChild(optgroup);
                    const curActor = this.getCurrentActor();
                    if (curActor && curActor.startsWith("dna:")) {
                        const activePayload = this.activeBoxIndex === 0
                            ? this.globalDnaPayload
                            : this.boxes.get(this.activeBoxIndex)?.dna_payload;
                        this._ensureCustomActorOption(selectEl, curActor, activePayload?.name);
                    }
                    selectEl.value = curActor;
                } else if (activeActor && activeActor.startsWith("dna:")) {
                    const activePayload = this.activeBoxIndex === 0
                        ? this.globalDnaPayload
                        : this.boxes.get(this.activeBoxIndex)?.dna_payload;
                    this._ensureCustomActorOption(selectEl, activeActor, activePayload?.name);
                    selectEl.value = activeActor;
                }
            }
        } catch (e) {
            console.warn("[Lip Service] Could not fetch DNA characters for regional dropdown:", e);
        }
    }

    _mountPromptBar(container) {
        this.promptBarContainer = document.createElement("div");
        this.promptBarContainer.className = "ssg-contextual-prompt-bar";
        this.promptBarContainer.style.cssText = "position: relative; width: 100%; height: 34px; min-height: 34px; display: flex; align-items: center; gap: 8px; margin-top: 6px; box-sizing: border-box; flex-shrink: 0; z-index: 100;";

        this.promptLabelElement = document.createElement("div");
        this.promptLabelElement.className = "ssg-contextual-prompt-label";
        this.promptLabelElement.style.cssText = "padding: 4px 8px; font-size: 11px; font-weight: 800; font-family: monospace; border-radius: 3px; background: #FFFFFF; color: #000000; text-transform: uppercase; white-space: nowrap; user-select: none;";
        this.promptLabelElement.textContent = "GLOBAL";

        this.promptInputElement = document.createElement("input");
        this.promptInputElement.type = "text";
        this.promptInputElement.className = "ssg-contextual-prompt-input";
        this.promptInputElement.placeholder = "Global Base Context / Shared Environment...";
        this.promptInputElement.style.cssText = "flex: 1; height: 100%; background: #1F2937; border: 1.5px solid #FFFFFF; border-radius: 4px; color: #F9FAFB; padding: 0 10px; font-size: 12px; font-family: monospace; outline: none; box-sizing: border-box;";

        this.negativeInputElement = document.createElement("input");
        this.negativeInputElement.type = "text";
        this.negativeInputElement.className = "ssg-contextual-prompt-input ssg-negative-input";
        this.negativeInputElement.placeholder = "Global Negative Environment...";
        this.negativeInputElement.style.cssText = "flex: 1; height: 100%; background: #1F2937; border: 1.5px solid #FFB300; border-radius: 4px; color: #F9FAFB; padding: 0 10px; font-size: 12px; font-family: monospace; outline: none; box-sizing: border-box; display: none;";

        this.actorSelectElement = document.createElement("select");
        this.actorSelectElement.className = "ssg-contextual-actor-select";
        this.actorSelectElement.style.cssText = "height: 100%; background: #111827; border: 1px solid #4B5563; border-radius: 4px; color: #E5E7EB; padding: 0 8px; font-size: 11px; font-family: monospace; outline: none; box-sizing: border-box; display: none; max-width: 140px;";

        this._populateActorDropdown(this.actorSelectElement);

        const stopGraphKey = (e) => e.stopPropagation();

        this.promptInputElement.addEventListener("pointerdown", stopGraphKey);
        this.promptInputElement.addEventListener("mousedown", stopGraphKey);
        this.promptInputElement.addEventListener("keydown", stopGraphKey);
        this.promptInputElement.addEventListener("keyup", stopGraphKey);
        this.promptInputElement.addEventListener("input", (e) => {
            e.stopPropagation();
            this.setBoxPrompt(this.activeBoxIndex, e.target.value, false);
        });

        this.negativeInputElement.addEventListener("pointerdown", stopGraphKey);
        this.negativeInputElement.addEventListener("mousedown", stopGraphKey);
        this.negativeInputElement.addEventListener("keydown", stopGraphKey);
        this.negativeInputElement.addEventListener("keyup", stopGraphKey);
        this.negativeInputElement.addEventListener("input", (e) => {
            e.stopPropagation();
            this.setBoxPrompt(this.activeBoxIndex, e.target.value, true);
        });

        this.actorSelectElement.addEventListener("pointerdown", stopGraphKey);
        this.actorSelectElement.addEventListener("mousedown", stopGraphKey);
        this.actorSelectElement.addEventListener("change", async (e) => {
            e.stopPropagation();
            const val = e.target.value;

            // If it's a saved DNA character, load JSON and attach parametrically (never pollute manual prompt)
            if (val.startsWith("dna:")) {
                const charName = val.replace("dna:", "");
                if (this.activeBoxIndex === 0) {
                    this.globalActor = val;
                    this.isAutoGlobalActor = false;
                    if (this.hostNode) {
                        this.hostNode.properties = this.hostNode.properties || {};
                        this.hostNode.properties.global_actor = val;
                        if (this.hostNode.generatorEngine?.isArmed) {
                            this.hostNode.castSize = "1";
                            this.hostNode.generatorEngine.castSize = "1";
                            if (this.boxes && this.boxes.size > 0) {
                                this.boxes.clear();
                                this.activeBoxIndex = 0;
                                this.onAllBoxesCleared();
                            }
                        }
                    }
                }
                if (val === "dna:custom") {
                    this._updatePromptBarState();
                    this._notifyManifest();
                    if (typeof this.hostNode?.onEngineStateSync === "function") {
                        this.hostNode.onEngineStateSync();
                    }
                    if (this.activeBoxIndex === 0 && this.hostNode?.generatorEngine?.isArmed && this.hostNode?._activeChassisModal && this.hostNode?._centerBayEl && typeof this.hostNode.buildCenterStudio === "function") {
                        this.hostNode.buildCenterStudio(this.hostNode._centerBayEl);
                    }
                    return;
                }
                let attached = false;
                try {
                    const res = await fetch(`/ssg/dna_chars/load?name=${encodeURIComponent(charName)}`);
                    if (res.ok) {
                        const payload = await res.json();
                        const data = payload?.data;
                        if (data && data.compiled_dialects) {
                            const dnaPayload = {
                                name: data.name || charName,
                                dna: data.dna || {},
                                compiled_dialects: data.compiled_dialects
                            };
                            this.attachDnaToBox(this.activeBoxIndex, dnaPayload, val);
                            attached = true;
                        }
                    }
                } catch (err) {
                    console.warn("[Lip Service] Error loading DNA character payload:", err);
                }
                if (!attached) {
                    this._updatePromptBarState();
                    this._notifyManifest();
                }
                if (typeof this.hostNode?.updateTokenHealthMeter === "function") {
                    this.hostNode.updateTokenHealthMeter();
                }
                if (typeof this.hostNode?.renderPreviewDeck === "function") {
                    this.hostNode.renderPreviewDeck();
                }
                if (typeof this.hostNode?.onEngineStateSync === "function") {
                    this.hostNode.onEngineStateSync();
                }
                if (this.activeBoxIndex === 0 && this.hostNode?.generatorEngine?.isArmed && this.hostNode?._activeChassisModal && this.hostNode?._centerBayEl && typeof this.hostNode.buildCenterStudio === "function") {
                    this.hostNode.buildCenterStudio(this.hostNode._centerBayEl);
                }
                return;
            }

            // Selecting "none", "female", "male", "stunt_female", or "stunt_male":
            // Immediately wipe any parametric DNA attachment on the active box
            this.clearDnaOnBox(this.activeBoxIndex);

            if (this.activeBoxIndex === 0) {
                this.globalActor = val;
                this.globalDnaPayload = null;
                this.isAutoGlobalActor = false;
                if (this.hostNode) {
                    this.hostNode.properties = this.hostNode.properties || {};
                    this.hostNode.properties.global_actor = val;
                }
            } else {
                const targetBox = this.boxes.get(this.activeBoxIndex);
                if (targetBox) targetBox.isAutoActor = false;
                this.setBoxMetadata(this.activeBoxIndex, "actor", val);
                // When assigning a regional actor, clear any stale Box 0 DNA attachment
                if (val !== "none" && (this.globalDnaPayload || String(this.globalActor || "").startsWith("dna:"))) {
                    this.globalDnaPayload = null;
                    if (String(this.globalActor || "").startsWith("dna:")) {
                        this.globalActor = "none";
                        this.isAutoGlobalActor = false;
                        if (this.hostNode) {
                            this.hostNode.properties = this.hostNode.properties || {};
                            this.hostNode.properties.global_actor = "none";
                        }
                    }
                }
            }

            this._updatePromptBarState();
            this._notifyManifest();
            if (typeof this.hostNode?.updateTokenHealthMeter === "function") {
                this.hostNode.updateTokenHealthMeter();
            }
            if (typeof this.hostNode?.renderPreviewDeck === "function") {
                this.hostNode.renderPreviewDeck();
            }
            if (typeof this.hostNode?.onEngineStateSync === "function") {
                this.hostNode.onEngineStateSync();
            }
            if (this.activeBoxIndex === 0 && this.hostNode?.generatorEngine?.isArmed && this.hostNode?._activeChassisModal && this.hostNode?._centerBayEl && typeof this.hostNode.buildCenterStudio === "function") {
                this.hostNode.buildCenterStudio(this.hostNode._centerBayEl);
            }
        });

        this.promptBarContainer.appendChild(this.promptLabelElement);
        this.promptBarContainer.appendChild(this.promptInputElement);
        this.promptBarContainer.appendChild(this.negativeInputElement);
        this.promptBarContainer.appendChild(this.actorSelectElement);
        container.appendChild(this.promptBarContainer);
    }

    _mountSlotControlBar(container) {
        this.slotControlBar = document.createElement("div");
        this.slotControlBar.className = "ssg-slot-control-bar";
        this.slotControlBar.style.cssText = "width:100%;min-height:28px;display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:4px;padding:3px 8px;background:rgba(15,23,42,0.9);border:1px solid #1E293B;border-radius:4px;box-sizing:border-box;flex-shrink:0;font-family:monospace;font-size:10px;z-index:95;";
        container.appendChild(this.slotControlBar);
    }

    _updateSlotControlBar() {
        if (!this.slotControlBar) return;
        this.slotControlBar.innerHTML = "";
        const left = document.createElement("div");
        left.style.cssText = "display:flex;align-items:center;gap:6px;min-width:0;";
        const right = document.createElement("div");
        right.style.cssText = "display:flex;align-items:center;gap:6px;flex-shrink:0;";

        const buildStageToggleBtn = (label, isOn, title, className, onToggle) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = className;
            btn.textContent = `${label}: ${isOn ? "ON" : "OFF"}`;
            btn.title = title;
            btn.style.cssText = isOn
                ? "font:bold 9px monospace;padding:2px 6px;border-radius:3px;background:rgba(0,225,255,0.16);border:1px solid #00E1FF;color:#00E1FF;cursor:pointer;"
                : "font:bold 9px monospace;padding:2px 6px;border-radius:3px;background:rgba(15,23,42,0.85);border:1px solid #475569;color:#94A3B8;cursor:pointer;";
            btn.onclick = (e) => {
                e.stopPropagation();
                onToggle();
            };
            return btn;
        };

        const guidesBtn = buildStageToggleBtn(
            "Guides",
            this.showGuides,
            "Toggle Rule-of-Thirds, Anatomical Horizon Ticks & Pose Placement Hints",
            "ssg-stage-guides-toggle",
            () => {
                this.showGuides = !this.showGuides;
                this.renderCanvas();
                this._updateSlotControlBar();
            }
        );
        const snapBtn = buildStageToggleBtn(
            "Snap",
            this.snapToGuides,
            "Toggle Magnetic Snap-to-Guides (hold Alt while dragging to bypass)",
            "ssg-stage-snap-toggle",
            () => {
                this.snapToGuides = !this.snapToGuides;
                this._updateSlotControlBar();
            }
        );
        right.append(guidesBtn, snapBtn);

        if (this.boxes.size > 0) {
            const arrangeBtn = document.createElement("button");
            arrangeBtn.type = "button";
            arrangeBtn.className = "ssg-stage-arrange-btn";
            arrangeBtn.textContent = "Arrange";
            arrangeBtn.title = "Auto-arrange regional boxes with architecture-aware seam spacing & latent-grid snapping";
            arrangeBtn.style.cssText = "font:bold 9px monospace;padding:2px 6px;border-radius:3px;background:rgba(15,23,42,0.95);border:1px solid #64748B;color:#E2E8F0;cursor:pointer;";
            arrangeBtn.onclick = (e) => {
                e.stopPropagation();
                this.autoArrangeBoxes({ respectManualGeometry: false });
                this._updateSlotControlBar();
            };
            right.appendChild(arrangeBtn);
        }

        if (this.activeBoxIndex === 0 || !this.boxes.has(this.activeBoxIndex)) {
            const badge = document.createElement("span");
            badge.textContent = "GLOBAL STAGE";
            badge.style.cssText = "font-weight:800;color:#FFF;background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.45);border-radius:3px;padding:1px 6px;";
            const hint = document.createElement("span");
            hint.textContent = this.boxes.size > 0
                ? "Drag Chest Pins (A–F) • Click a pin for Depth & Facing"
                : "Solo Stage • Pick Cast Size 2R–6R for Chest-Anchor Pins";
            hint.style.cssText = "color:#94A3B8;font-size:9px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;";
            left.append(badge, hint);

            const globalDepthBtn = document.createElement("button");
            globalDepthBtn.type = "button";
            globalDepthBtn.textContent = `Depth: ${this.globalDepth || "FG"}`;
            globalDepthBtn.title = "Cycle Global Depth: FG -> MG -> BG";
            globalDepthBtn.style.cssText = "font:bold 10px monospace;padding:2px 8px;border-radius:3px;background:#0B1120;border:1px solid #FFF;color:#FFF;cursor:pointer;";
            globalDepthBtn.onclick = (e) => {
                e.stopPropagation();
                const nextIdx = (DEPTH_OPTIONS.indexOf(this.globalDepth || "FG") + 1) % DEPTH_OPTIONS.length;
                this.setBoxMetadata(0, "depth", DEPTH_OPTIONS[nextIdx]);
            };
            right.appendChild(globalDepthBtn);
        } else {
            const id = this.activeBoxIndex;
            const box = this.boxes.get(id);
            const col = this.palette[id] || "#FFFFFF";
            const letter = REGION_LABELS[id] || String(id);
            const [cx, cy] = migrateBoxToAnchorXY(box);
            const depthVal = String(box.depth || "FG").toUpperCase();
            const facingVal = box.position || "AUTO";

            const badge = document.createElement("span");
            badge.textContent = `PIN ${letter}`;
            badge.style.cssText = `font-weight:800;color:#000;background:${col};border-radius:3px;padding:1px 7px;`;
            const xySpan = document.createElement("span");
            xySpan.className = "ssg-pin-xy-readout";
            xySpan.textContent = `Chest (${Math.round(cx * 100)}%, ${Math.round(cy * 100)}%)`;
            xySpan.style.cssText = "color:#CBD5E1;font-size:10px;";
            left.append(badge, xySpan);

            const depthBtn = document.createElement("button");
            depthBtn.type = "button";
            depthBtn.className = "ssg-slot-depth-btn";
            depthBtn.textContent = `Depth: ${depthVal}`;
            depthBtn.title = "Cycle Depth plane: FG -> MG -> BG";
            depthBtn.style.cssText = `font:bold 10px monospace;padding:2px 8px;border-radius:3px;background:rgba(0,225,255,0.12);border:1px solid ${col};color:#F8FAFC;cursor:pointer;`;
            depthBtn.onclick = (e) => {
                e.stopPropagation();
                const nextIdx = (DEPTH_OPTIONS.indexOf(depthVal) + 1) % DEPTH_OPTIONS.length;
                this.setBoxMetadata(id, "depth", DEPTH_OPTIONS[nextIdx]);
            };

            const facingBtn = document.createElement("button");
            facingBtn.type = "button";
            facingBtn.className = "ssg-slot-facing-btn";
            facingBtn.textContent = `Facing: ${facingVal}`;
            facingBtn.title = "Cycle Facing: AUTO, Front, 3/4 L/R, Prof L/R, Rear L/R, Away";
            facingBtn.style.cssText = `font:bold 10px monospace;padding:2px 8px;border-radius:3px;background:rgba(15,23,42,0.95);border:1px solid ${col};color:#F8FAFC;cursor:pointer;`;
            facingBtn.onclick = (e) => {
                e.stopPropagation();
                const nextIdx = (POS_OPTIONS.indexOf(facingVal) + 1) % POS_OPTIONS.length;
                this.setBoxMetadata(id, "position", POS_OPTIONS[nextIdx]);
            };

            const slotStyleVal = normalizeSlotStyle(box.slot_style);
            const is2dSlot = (slotStyleVal === "2d_anime");
            const styleBtn = document.createElement("button");
            styleBtn.type = "button";
            styleBtn.className = "ssg-slot-style-btn";
            styleBtn.textContent = is2dSlot ? "Style: 2D / Anime Slot" : "Style: Match Scene";
            styleBtn.title = "Per-Slot Style Lock: Match Scene vs. 2D / Anime Slot (forces Photoreal Global Pass 1 + tight 8-10px 2D silhouette pass)";
            styleBtn.style.cssText = is2dSlot
                ? "font:bold 10px monospace;padding:2px 8px;border-radius:3px;background:rgba(0,225,255,0.22);border:1px solid #00E1FF;color:#00E1FF;cursor:pointer;box-shadow:0 0 6px rgba(0,225,255,0.45);"
                : `font:bold 10px monospace;padding:2px 8px;border-radius:3px;background:rgba(15,23,42,0.95);border:1px solid #475569;color:#CBD5E1;cursor:pointer;`;
            styleBtn.onclick = (e) => {
                e.stopPropagation();
                const nextStyle = is2dSlot ? "match_scene" : "2d_anime";
                this.setBoxMetadata(id, "slot_style", nextStyle);
            };

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.textContent = "✕";
            delBtn.title = `Remove Pin ${letter}`;
            delBtn.style.cssText = "font:bold 10px monospace;padding:2px 6px;border-radius:3px;background:rgba(239,68,68,0.16);border:1px solid #EF4444;color:#FCA5A5;cursor:pointer;";
            delBtn.onclick = (e) => {
                e.stopPropagation();
                this.removeBox(id);
            };
            right.append(depthBtn, facingBtn, styleBtn, delBtn);
        }
        this.slotControlBar.append(left, right);
    }

    _updatePromptBarState() {
        if (!this.promptInputElement || !this.promptLabelElement || !this.actorSelectElement || !this.negativeInputElement) return;
        const color = this.palette[this.activeBoxIndex] || "#FFFFFF";

        const condMode = this.hostNode && typeof this.hostNode.resolveEffectiveCondMode === "function"
            ? this.hostNode.resolveEffectiveCondMode()
            : "Dual";

        const currentTargetActor = this.getCurrentActor();
        const activeDnaPayload = this.activeBoxIndex === 0
            ? this.globalDnaPayload
            : this.boxes.get(this.activeBoxIndex)?.dna_payload;

        if (currentTargetActor && currentTargetActor.startsWith("dna:")) {
            this._ensureCustomActorOption(this.actorSelectElement, currentTargetActor, activeDnaPayload?.name);
        }

        this.actorSelectElement.style.display = "block";
        this.actorSelectElement.style.borderColor = color;
        this.actorSelectElement.value = currentTargetActor;

        if (this.activeBoxIndex === 0) {
            this.promptLabelElement.textContent = "GLOBAL";
            this.promptLabelElement.style.background = "#FFFFFF";
            this.promptLabelElement.style.color = "#000000";

            this.promptInputElement.style.borderColor = "#FFFFFF";
            this.promptInputElement.placeholder = this.globalDnaPayload
                ? `🧬 DNA Active: ${this.globalDnaPayload.name || "Custom_Bae"} — add optional scene context...`
                : "Global Positive Context / Shared Environment (Box 0)...";
            this.promptInputElement.value = this.globalPrompt || "";

            if (condMode === "Dual" || condMode === "DUAL") {
                this.negativeInputElement.style.display = "block";
                this.negativeInputElement.value = this.globalNegative || "";
            } else {
                this.negativeInputElement.style.display = "none";
            }
        } else {
            const letter = REGION_LABELS[this.activeBoxIndex] || this.activeBoxIndex;
            this.promptLabelElement.textContent = `REGION ${letter}`;
            this.promptLabelElement.style.background = color;
            this.promptLabelElement.style.color = "#000000";

            this.promptInputElement.style.borderColor = color;

            const box = this.boxes.get(this.activeBoxIndex);
            this.promptInputElement.placeholder = box?.dna_payload
                ? `🧬 DNA Active: ${box.dna_payload.name || "Custom_Bae"} — add optional prompt for Region ${letter}...`
                : `Explicit prompt tokens for Region ${letter}...`;
            const activeText = box ? (box.user_prompt !== undefined ? box.user_prompt : (box.prompt || "")) : "";
            this.promptInputElement.value = activeText;

            if (condMode === "Dual" || condMode === "DUAL") {
                this.negativeInputElement.style.display = "block";
                this.negativeInputElement.style.borderColor = color;
                this.negativeInputElement.value = box ? (box.user_negative !== undefined ? box.user_negative : (box.negative || "")) : "";
            } else {
                this.negativeInputElement.style.display = "none";
            }
        }
        this._updateSlotControlBar();
    }

    _updateBoxPillDOM() {
        this._updateSlotControlBar();
    }

    _updateBoxVisualClasses() {
        if (!this.stageElement) return;
        const activeBorderCol = this.activeBoxIndex === 0 ? "#FFFFFF" : this.palette[this.activeBoxIndex];
        this.stageElement.style.borderColor = activeBorderCol;

        const allBoxes = this.stageElement.querySelectorAll(".ssg-regional-box");
        for (const el of allBoxes) {
            const bId = Number(el.dataset.boxId);
            const color = this.palette[bId] || "#FFFFFF";
            const isActive = (bId === this.activeBoxIndex);
            el.style.zIndex = isActive ? "22" : "12";
            el.style.borderWidth = isActive ? "1.5px" : "1px";
            el.style.borderColor = isActive ? color : `${color}88`;
            el.style.background = isActive ? `${color}18` : `${color}0A`;
            el.style.boxShadow = isActive ? `inset 0 0 12px ${color}28` : "none";
        }

        const allPins = this.stageElement.querySelectorAll(".ssg-chest-pin");
        for (const el of allPins) {
            const bId = Number(el.dataset.boxId);
            const color = this.palette[bId] || "#FFFFFF";
            const isActive = (bId === this.activeBoxIndex);
            el.style.zIndex = isActive ? "30" : "15";
            const ring = el.querySelector(".ssg-pin-ring");
            if (ring) {
                ring.style.boxShadow = isActive ? `0 0 16px ${color}, inset 0 0 10px ${color}66` : `0 0 6px ${color}44`;
                ring.style.borderWidth = isActive ? "2px" : "1.5px";
                ring.style.background = isActive ? `${color}28` : `${color}12`;
            }
            const core = el.querySelector(".ssg-pin-core");
            if (core) {
                core.style.transform = isActive ? "scale(1.12)" : "scale(1.0)";
                core.style.boxShadow = isActive ? `0 0 10px ${color}` : "0 2px 6px rgba(0,0,0,0.7)";
            }
        }
    }

    _cleanActiveDrag() {
        if (this._activeDrag) {
            if (this.stageElement && this._activeDrag.pointerId !== undefined) {
                try {
                    if (this.stageElement.hasPointerCapture(this._activeDrag.pointerId)) {
                        this.stageElement.releasePointerCapture(this._activeDrag.pointerId);
                    }
                } catch (_) { }
            }
            this._activeDrag = null;
        }
        this._activeSnapGuides = { x: [], y: [] };
        this._renderSnapGuides();
    }

    _updateLiveDimPill(boxId, coords, visible = true) {
        if (!this.stageElement) return;
        const boxEl = this.stageElement.querySelector(`.ssg-regional-box[data-box-id="${boxId}"]`);
        const pill = boxEl?.querySelector(".ssg-live-dim-pill");
        if (!pill) return;
        if (!visible || !Array.isArray(coords) || coords.length !== 4) {
            pill.style.opacity = "0";
            return;
        }
        const { dimensions, floors } = this.getActiveOutputGeometry();
        const wNorm = Math.max(0.01, coords[2] - coords[0]);
        const hNorm = Math.max(0.01, coords[3] - coords[1]);
        const pxW = Math.round(wNorm * dimensions.width);
        const pxH = Math.round(hNorm * dimensions.height);
        const pctW = Math.round(wNorm * 100);
        const belowMinW = pxW < floors.FG.minW;

        pill.textContent = belowMinW
            ? `⚠ ${pxW} × ${pxH} px · ${pctW}% W`
            : `${pxW} × ${pxH} px · ${pctW}% W`;
        pill.style.opacity = "1";
        pill.style.borderColor = belowMinW ? "#F59E0B" : "#00E1FF";
        pill.style.color = belowMinW ? "#FCD34D" : "#F8FAFC";
        pill.style.background = belowMinW ? "rgba(120, 53, 15, 0.92)" : "rgba(7, 11, 18, 0.92)";
        pill.style.boxShadow = belowMinW ? "0 0 8px rgba(245,158,11,0.55)" : "0 0 8px rgba(0,225,255,0.35)";
    }

    _syncBoxDOMPosition(boxId, box) {
        if (!this.stageElement || !box) return;
        const [x1, y1, x2, y2] = box.coords;
        const boxEl = this.stageElement.querySelector(`.ssg-regional-box[data-box-id="${boxId}"]`);
        if (boxEl) {
            boxEl.style.left = `${x1 * 100}%`;
            boxEl.style.top = `${y1 * 100}%`;
            boxEl.style.width = `${(x2 - x1) * 100}%`;
            boxEl.style.height = `${(y2 - y1) * 100}%`;
        }
        const pinEl = this.stageElement.querySelector(`.ssg-chest-pin[data-box-id="${boxId}"]`);
        if (pinEl && Array.isArray(box.anchor_xy)) {
            pinEl.style.left = `${box.anchor_xy[0] * 100}%`;
            pinEl.style.top = `${box.anchor_xy[1] * 100}%`;
        }
        const xyEl = this.slotControlBar?.querySelector(".ssg-pin-xy-readout");
        if (xyEl && Array.isArray(box.anchor_xy)) {
            xyEl.textContent = `Chest (${Math.round(box.anchor_xy[0] * 100)}%, ${Math.round(box.anchor_xy[1] * 100)}%)`;
        }
    }

    _bindStageEvents() {
        const stage = this.stageElement;
        if (!stage) return;

        stage.addEventListener("pointerdown", (e) => {
            if (e.button !== 0) return;
            const rect = stage.getBoundingClientRect();
            if (rect.width <= 0 || rect.height <= 0) return;

            const handleTarget = e.target.closest(".ssg-resize-handle");
            const pinTarget = e.target.closest(".ssg-chest-pin");
            const boxTarget = e.target.closest(".ssg-regional-box");
            const activeTarget = handleTarget || pinTarget || boxTarget;
            if (!activeTarget) {
                this.setActiveBox(0);
                e.preventDefault();
                e.stopPropagation();
                return;
            }

            const boxId = Number(activeTarget.dataset.boxId || boxTarget?.dataset.boxId);
            const box = this.boxes.get(boxId);
            if (!box) return;
            if (this.activeBoxIndex !== boxId) this.setActiveBox(boxId);

            e.preventDefault();
            e.stopPropagation();
            try { stage.setPointerCapture(e.pointerId); } catch (_) { }

            const mode = handleTarget ? "resize" : (pinTarget ? "pin" : "move");
            const handle = handleTarget ? (handleTarget.dataset.handle || "se") : null;
            const startCoords = (Array.isArray(box.coords) && box.coords.length === 4)
                ? [...box.coords.map(Number)]
                : deriveFootprintFromAnchorXY(migrateBoxToAnchorXY(box), box.depth || box.plane || "FG", box.stature_scale || 1.0);

            this._activeDrag = {
                pointerId: e.pointerId,
                boxId,
                mode,
                handle,
                startCoords,
                startAnchor: [...migrateBoxToAnchorXY(box)],
                startScreenX: e.clientX,
                startScreenY: e.clientY,
                rect
            };
            this._updateLiveDimPill(boxId, startCoords, true);
        });

        stage.addEventListener("pointermove", (e) => {
            if (!this._activeDrag || this._activeDrag.pointerId !== e.pointerId) return;
            e.preventDefault();
            e.stopPropagation();

            const drag = this._activeDrag;
            const box = this.boxes.get(drag.boxId);
            if (!box) return;

            const dx = (e.clientX - drag.startScreenX) / Math.max(1, drag.rect.width);
            const dy = (e.clientY - drag.startScreenY) / Math.max(1, drag.rect.height);
            const [sx1, sy1, sx2, sy2] = drag.startCoords;
            const sw = sx2 - sx1;
            const sh = sy2 - sy1;

            let cand = [sx1, sy1, sx2, sy2];
            if (drag.mode === "move" || drag.mode === "pin") {
                const nx1 = Math.max(0.0, Math.min(1.0 - sw, sx1 + dx));
                const ny1 = Math.max(0.0, Math.min(1.0 - sh, sy1 + dy));
                cand = [nx1, ny1, nx1 + sw, ny1 + sh];
            } else if (drag.mode === "resize" && drag.handle) {
                let [nx1, ny1, nx2, ny2] = [sx1, sy1, sx2, sy2];
                const h = drag.handle;
                const minW = Math.min(0.85, Math.max(0.04, 24 / Math.max(80, drag.rect.width)));
                const minH = Math.min(0.85, Math.max(0.04, 24 / Math.max(80, drag.rect.height)));
                if (h.includes("w")) nx1 = Math.max(0.0, Math.min(nx2 - minW, sx1 + dx));
                if (h.includes("e")) nx2 = Math.min(1.0, Math.max(nx1 + minW, sx2 + dx));
                if (h.includes("n")) ny1 = Math.max(0.0, Math.min(ny2 - minH, sy1 + dy));
                if (h.includes("s")) ny2 = Math.min(1.0, Math.max(ny1 + minH, sy2 + dy));
                cand = [nx1, ny1, nx2, ny2];
            }

            const otherBoxes = [];
            for (const [oid, obox] of this.boxes.entries()) {
                if (oid !== drag.boxId && obox) otherBoxes.push(obox);
            }
            const mag = computeMagneticSnap({
                candidateCoords: cand,
                mode: drag.mode,
                handle: drag.handle,
                otherBoxes,
                stageW: drag.rect.width,
                stageH: drag.rect.height,
                thresholdPx: 8,
                enabled: this.snapToGuides,
                altKey: Boolean(e.altKey)
            });

            const snappedCoords = this.snapCoordsToLatentGrid(this._clampCoords(mag.coords));
            box.coords = snappedCoords;
            if (drag.mode === "move" || drag.mode === "pin") {
                box.anchor_xy = clampAnchorXY([
                    drag.startAnchor[0] + (snappedCoords[0] - sx1),
                    drag.startAnchor[1] + (snappedCoords[1] - sy1)
                ]);
            } else {
                box.anchor_xy = migrateBoxToAnchorXY(snappedCoords);
            }

            this._activeSnapGuides = { x: mag.snappedX, y: mag.snappedY };
            this._renderSnapGuides();
            this._syncBoxDOMPosition(drag.boxId, box);
            this._updateLiveDimPill(drag.boxId, snappedCoords, true);
        });

        const endPointerInteraction = (e) => {
            if (!this._activeDrag || this._activeDrag.pointerId !== e.pointerId) return;
            e.preventDefault();
            e.stopPropagation();
            const drag = this._activeDrag;
            const box = this.boxes.get(drag.boxId);
            if (box) {
                box.coords = this.snapCoordsToLatentGrid(this._clampCoords(box.coords || drag.startCoords));
                box.anchor_xy = drag.mode === "resize"
                    ? migrateBoxToAnchorXY(box.coords)
                    : clampAnchorXY(box.anchor_xy || migrateBoxToAnchorXY(box.coords));
                if (drag.startCoords && drag.startCoords.some((val, idx) => Math.abs(val - box.coords[idx]) > 1e-4)) {
                    box.isManualGeometry = true;
                }
            }
            this._updateLiveDimPill(drag.boxId, null, false);
            this._cleanActiveDrag();
            this.renderCanvas();
            this._updateSlotControlBar();
            this._notifyManifest();
        };

        stage.addEventListener("pointerup", endPointerInteraction);
        stage.addEventListener("pointercancel", endPointerInteraction);
        stage.addEventListener("lostpointercapture", endPointerInteraction);
    }

    _getPoseInspectionTexts(boxId = 0) {
        const globalParts = [this.globalPrompt || ""];
        if (this.hostNode) {
            const livePos = this.hostNode._liveExecutedPositive;
            if (livePos) globalParts.push(livePos);
            else if (typeof this.hostNode.compilePositivePrompt === "function") {
                globalParts.push(this.hostNode.compilePositivePrompt());
            }
        }
        const globalText = globalParts.filter(Boolean).join(", ");
        if (boxId === 0) return { boxText: "", globalText };

        const box = this.boxes.get(boxId);
        const boxParts = [];
        if (box) {
            if (box.user_prompt) boxParts.push(box.user_prompt);
            if (box.prompt && box.prompt !== box.user_prompt) boxParts.push(box.prompt);
            if (box.compiled_prompt) boxParts.push(box.compiled_prompt);
        }
        const liveReg = this.hostNode?._liveExecutedRegionalPrompts?.[boxId]
            || this.hostNode?._liveExecutedRegionalPrompts?.[String(boxId)];
        if (liveReg) boxParts.push(liveReg);
        else if (typeof this.hostNode?.compileBoxRegionalPrompt === "function") {
            boxParts.push(this.hostNode.compileBoxRegionalPrompt(boxId));
        }
        return { boxText: boxParts.filter(Boolean).join(", "), globalText };
    }

    _renderSnapGuides() {
        if (!this.stageElement) return;
        let layer = this.stageElement.querySelector(".ssg-snap-guides-layer");
        if (!layer) {
            layer = document.createElement("div");
            layer.className = "ssg-snap-guides-layer";
            layer.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:45;";
            this.stageElement.appendChild(layer);
        }
        layer.innerHTML = "";
        for (const x of (this._activeSnapGuides?.x || [])) {
            const line = document.createElement("div");
            line.className = "ssg-snap-guide-v";
            line.style.cssText = `position:absolute;top:0;bottom:0;left:${x * 100}%;width:0;border-left:1px dashed #00E1FF;box-shadow:0 0 6px rgba(0,225,255,0.8);pointer-events:none;`;
            layer.appendChild(line);
        }
        for (const y of (this._activeSnapGuides?.y || [])) {
            const line = document.createElement("div");
            line.className = "ssg-snap-guide-h";
            line.style.cssText = `position:absolute;left:0;right:0;top:${y * 100}%;height:0;border-top:1px dashed #00E1FF;box-shadow:0 0 6px rgba(0,225,255,0.8);pointer-events:none;`;
            layer.appendChild(line);
        }
    }

    _renderCompositionOverlay() {
        if (!this.stageElement) return;
        const prev = this.stageElement.querySelector(".ssg-composition-overlay");
        if (prev) prev.remove();
        if (!this.showGuides) return;

        const overlay = document.createElement("div");
        overlay.className = "ssg-composition-overlay";
        overlay.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:5;overflow:hidden;";

        const horizonLinesSvg = ANATOMICAL_HORIZON_TICKS.map(t => {
            const y = (t.pct * 1000).toFixed(1);
            return `<line x1="0" y1="${y}" x2="1000" y2="${y}" stroke="rgba(148,163,184,0.16)" stroke-width="1" stroke-dasharray="2 5" vector-effect="non-scaling-stroke" />
                    <line x1="0" y1="${y}" x2="26" y2="${y}" stroke="rgba(0,225,255,0.55)" stroke-width="1.2" vector-effect="non-scaling-stroke" />
                    <line x1="974" y1="${y}" x2="1000" y2="${y}" stroke="rgba(0,225,255,0.55)" stroke-width="1.2" vector-effect="non-scaling-stroke" />`;
        }).join("");

        overlay.innerHTML = `<svg width="100%" height="100%" viewBox="0 0 1000 1000" preserveAspectRatio="none" style="position:absolute;inset:0;pointer-events:none;">
            <line x1="333.3" y1="0" x2="333.3" y2="1000" stroke="rgba(148,163,184,0.22)" stroke-width="1" stroke-dasharray="5 4" vector-effect="non-scaling-stroke" />
            <line x1="666.7" y1="0" x2="666.7" y2="1000" stroke="rgba(148,163,184,0.22)" stroke-width="1" stroke-dasharray="5 4" vector-effect="non-scaling-stroke" />
            <line x1="0" y1="333.3" x2="1000" y2="333.3" stroke="rgba(148,163,184,0.22)" stroke-width="1" stroke-dasharray="5 4" vector-effect="non-scaling-stroke" />
            <line x1="0" y1="666.7" x2="1000" y2="666.7" stroke="rgba(148,163,184,0.22)" stroke-width="1" stroke-dasharray="5 4" vector-effect="non-scaling-stroke" />
            <line x1="500" y1="0" x2="500" y2="1000" stroke="rgba(0,225,255,0.20)" stroke-width="1" stroke-dasharray="2 5" vector-effect="non-scaling-stroke" />
            <line x1="0" y1="500" x2="1000" y2="500" stroke="rgba(0,225,255,0.20)" stroke-width="1" stroke-dasharray="2 5" vector-effect="non-scaling-stroke" />
            ${horizonLinesSvg}
        </svg>`;

        const reticle = document.createElement("div");
        reticle.className = "ssg-center-crosshair";
        reticle.style.cssText = "position:absolute;left:50%;top:50%;width:12px;height:12px;transform:translate(-50%,-50%);pointer-events:none;";
        reticle.innerHTML = `<span style="position:absolute;left:50%;top:0;bottom:0;width:1px;background:rgba(0,225,255,0.55);transform:translateX(-50%);"></span><span style="position:absolute;top:50%;left:0;right:0;height:1px;background:rgba(0,225,255,0.55);transform:translateY(-50%);"></span>`;
        overlay.appendChild(reticle);

        for (const tick of ANATOMICAL_HORIZON_TICKS) {
            const lblL = document.createElement("div");
            lblL.className = `ssg-horizon-tick ssg-horizon-tick-${tick.key}`;
            lblL.textContent = tick.label;
            lblL.style.cssText = `position:absolute;left:4px;top:${tick.pct * 100}%;transform:translateY(-50%);font:bold 7.5px monospace;color:rgba(203,213,225,0.72);background:rgba(7,10,16,0.72);padding:0 3px;border-radius:2px;letter-spacing:0.03em;pointer-events:none;white-space:nowrap;`;
            overlay.appendChild(lblL);
        }

        const appendPoseZone = (hint, x1, x2, labelPrefix, isEmphasized) => {
            if (!hint) return;
            const zone = document.createElement("div");
            zone.className = `ssg-pose-hint-zone ssg-pose-${hint.pose}`;
            const spanW = Math.max(hint.minSpanX || 0.24, x2 - x1);
            const cx = (x1 + x2) / 2;
            const zx1 = Math.max(0.02, Math.min(0.98 - spanW, cx - spanW / 2));
            const zx2 = Math.min(0.98, zx1 + spanW);
            const opacity = isEmphasized ? "0.95" : "0.52";
            zone.style.cssText = `position:absolute;left:${zx1 * 100}%;top:${hint.y1 * 100}%;width:${(zx2 - zx1) * 100}%;height:${(hint.y2 - hint.y1) * 100}%;border:1.5px dashed ${hint.color};background:${hint.color}12;border-radius:4px;box-sizing:border-box;pointer-events:none;opacity:${opacity};`;

            const badge = document.createElement("div");
            badge.className = "ssg-pose-hint-badge";
            badge.textContent = labelPrefix ? `${labelPrefix} · ${hint.badge}` : hint.badge;
            badge.style.cssText = `position:absolute;top:2px;right:3px;font:800 8px monospace;color:${hint.color};background:rgba(7,10,16,0.88);border:1px solid ${hint.color};border-radius:2px;padding:0 4px;line-height:12px;white-space:nowrap;pointer-events:none;`;
            zone.appendChild(badge);
            overlay.appendChild(zone);
        };

        if (this.boxes.size === 0) {
            const { globalText } = this._getPoseInspectionTexts(0);
            const hint = detectPosePlacementHint("", globalText);
            if (hint) appendPoseZone(hint, 0.20, 0.80, "GLOBAL", true);
        } else {
            for (const [id, box] of this.boxes.entries()) {
                if (id > this.maxBoxes || !box) continue;
                const { boxText, globalText } = this._getPoseInspectionTexts(id);
                const hint = detectPosePlacementHint(boxText, globalText);
                if (!hint) continue;
                const coords = (Array.isArray(box.coords) && box.coords.length === 4)
                    ? box.coords
                    : deriveFootprintFromAnchorXY(migrateBoxToAnchorXY(box), box.depth || "FG", box.stature_scale || 1.0);
                const letter = REGION_LABELS[id] || String(id);
                appendPoseZone(hint, coords[0], coords[2], letter, this.activeBoxIndex === id || this.activeBoxIndex === 0);
            }
        }

        this.stageElement.prepend(overlay);
    }

    renderCanvas() {
        if (!this.stageElement) return;
        this.stageElement.innerHTML = "";

        const activeBorderCol = this.activeBoxIndex === 0 ? "#FFFFFF" : this.palette[this.activeBoxIndex];
        this.stageElement.style.borderColor = activeBorderCol;

        this._renderCompositionOverlay();

        if (this.boxes.size === 0) {
            const soloWatermark = document.createElement("div");
            soloWatermark.style.cssText = "position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none;color:rgba(148,163,184,0.55);font-family:monospace;font-size:11px;gap:4px;z-index:8;";
            soloWatermark.innerHTML = `<span style="font-weight:bold;color:rgba(255,255,255,0.75);">SOLO GLOBAL CANVAS (${this.aspectRatio})</span><span>Depth: ${this.globalDepth || "FG"}</span>`;
            this.stageElement.appendChild(soloWatermark);
            this._renderSnapGuides();
            return;
        }

        const RESIZE_HANDLES = [
            { id: "nw", css: "top:-4px;left:-4px;cursor:nwse-resize;" },
            { id: "n",  css: "top:-4px;left:50%;transform:translateX(-50%);cursor:ns-resize;" },
            { id: "ne", css: "top:-4px;right:-4px;cursor:nesw-resize;" },
            { id: "e",  css: "top:50%;right:-4px;transform:translateY(-50%);cursor:ew-resize;" },
            { id: "se", css: "bottom:-4px;right:-4px;cursor:nwse-resize;" },
            { id: "s",  css: "bottom:-4px;left:50%;transform:translateX(-50%);cursor:ns-resize;" },
            { id: "sw", css: "bottom:-4px;left:-4px;cursor:nesw-resize;" },
            { id: "w",  css: "top:50%;left:-4px;transform:translateY(-50%);cursor:ew-resize;" }
        ];

        for (const [id, box] of this.boxes.entries()) {
            if (id > this.maxBoxes) continue;
            const depthVal = String(box.depth || "FG").toUpperCase();
            if (!Array.isArray(box.coords) || box.coords.length !== 4) {
                box.coords = this.snapCoordsToLatentGrid(
                    deriveFootprintFromAnchorXY(migrateBoxToAnchorXY(box), depthVal, box.stature_scale || 1.0)
                );
            }
            const [x1, y1, x2, y2] = box.coords;
            const [cx, cy] = migrateBoxToAnchorXY(box);
            box.anchor_xy = [cx, cy];
            const { ringPx, corePx } = PLANE_FOOTPRINT_SPECS[depthVal] || PLANE_FOOTPRINT_SPECS.FG;
            const color = this.palette[id] || "#FFFFFF";
            const isActive = (this.activeBoxIndex === id);
            const letter = REGION_LABELS[id] || String(id);
            const facingVal = box.position || "AUTO";

            const boxEl = document.createElement("div");
            boxEl.className = "ssg-regional-box";
            boxEl.dataset.boxId = id;
            boxEl.style.cssText = `position:absolute;left:${x1 * 100}%;top:${y1 * 100}%;width:${(x2 - x1) * 100}%;height:${(y2 - y1) * 100}%;border:${isActive ? "1.5px" : "1px"} solid ${isActive ? color : `${color}88`};background:${isActive ? `${color}18` : `${color}0A`};box-shadow:${isActive ? `inset 0 0 12px ${color}28` : "none"};box-sizing:border-box;cursor:move;touch-action:none;pointer-events:auto;z-index:${isActive ? 22 : 12};`;

            const livePill = document.createElement("div");
            livePill.className = "ssg-live-dim-pill";
            livePill.style.cssText = "position:absolute;top:4px;left:50%;transform:translateX(-50%);white-space:nowrap;font:800 9px monospace;color:#F8FAFC;background:rgba(7,11,18,0.92);border:1px solid #00E1FF;border-radius:10px;padding:1px 7px;line-height:13px;pointer-events:none;opacity:0;transition:opacity 0.1s ease;z-index:40;";
            boxEl.appendChild(livePill);

            const busLane = (this.hostNode && this.hostNode.lane !== undefined) ? this.hostNode.lane : 1;
            const ipPayload = (typeof window !== "undefined")
                ? (window.SSG_BUS?.channels?.[busLane]?.ip_adapter || Object.values(window.SSG_BUS?.channels || {}).find(ch => ch?.ip_adapter)?.ip_adapter)
                : null;
            const isCopycatModeA = Boolean(ipPayload && !String(ipPayload.execution_mode || "").startsWith("Mode B"));
            const isCopycatLinked = Boolean(isCopycatModeA && Array.isArray(ipPayload.checked_regional_slots) && ipPayload.checked_regional_slots.includes(id));
            if (isCopycatLinked) {
                const ccBadge = document.createElement("div");
                ccBadge.className = "ssg-cc-link-badge";
                ccBadge.textContent = `CC${id}`;
                ccBadge.title = `CopyCat ${id}`;
                ccBadge.style.cssText = "position:absolute;top:4px;right:4px;font:800 9px monospace;color:#00E1FF;background:rgba(7,11,18,0.92);border:1px solid #00E1FF;border-radius:3px;padding:1px 4px;line-height:11px;pointer-events:auto;z-index:38;";
                boxEl.appendChild(ccBadge);
            }

            for (const h of RESIZE_HANDLES) {
                const handleEl = document.createElement("div");
                handleEl.className = "ssg-resize-handle";
                handleEl.dataset.boxId = id;
                handleEl.dataset.handle = h.id;
                handleEl.style.cssText = `position:absolute;width:8px;height:8px;border-radius:2px;background:${color};border:1px solid #0B0E14;box-sizing:border-box;pointer-events:auto;z-index:35;${h.css}`;
                boxEl.appendChild(handleEl);
            }
            this.stageElement.appendChild(boxEl);

            const pinEl = document.createElement("div");
            pinEl.className = "ssg-chest-pin";
            pinEl.dataset.boxId = id;
            pinEl.title = `Region ${letter} Chest Pin (${Math.round(cx * 100)}%, ${Math.round(cy * 100)}%) • Depth: ${depthVal} • Facing: ${facingVal} — Drag to move`;
            pinEl.style.cssText = `position:absolute;left:${cx * 100}%;top:${cy * 100}%;transform:translate(-50%,-50%);width:${ringPx}px;height:${ringPx}px;display:flex;align-items:center;justify-content:center;cursor:grab;touch-action:none;pointer-events:auto;z-index:${isActive ? 30 : 15};`;

            const ringEl = document.createElement("div");
            ringEl.className = "ssg-pin-ring";
            ringEl.style.cssText = `position:absolute;inset:0;border-radius:50%;border:${isActive ? "2px" : "1.5px"} dashed ${color};background:${isActive ? `${color}28` : `${color}12`};box-shadow:${isActive ? `0 0 16px ${color},inset 0 0 10px ${color}66` : `0 0 6px ${color}44`};pointer-events:none;`;
            pinEl.appendChild(ringEl);

            const coreEl = document.createElement("div");
            coreEl.className = "ssg-pin-core";
            coreEl.textContent = letter;
            coreEl.style.cssText = `position:relative;width:${corePx}px;height:${corePx}px;border-radius:50%;background:${color};color:#000;border:2px solid #FFF;display:flex;align-items:center;justify-content:center;font:900 ${Math.max(10, Math.round(corePx * 0.46))}px monospace;pointer-events:none;transform:${isActive ? "scale(1.12)" : "scale(1.0)"};box-shadow:${isActive ? `0 0 10px ${color}` : "0 2px 6px rgba(0,0,0,0.7)"};`;
            pinEl.appendChild(coreEl);

            const captionEl = document.createElement("div");
            const is2dPin = normalizeSlotStyle(box.slot_style) === "2d_anime";
            captionEl.textContent = `${depthVal}${facingVal !== "AUTO" ? ` · ${facingVal}` : ""}${is2dPin ? " · 2D" : ""}`;
            captionEl.style.cssText = `position:absolute;top:calc(100% + 2px);left:50%;transform:translateX(-50%);white-space:nowrap;font:bold 9px monospace;color:${is2dPin ? "#00E1FF" : "#F8FAFC"};background:rgba(7,9,12,0.88);border:1px solid ${is2dPin ? "#00E1FF" : `${color}88`};border-radius:3px;padding:0 4px;line-height:13px;pointer-events:none;`;
            pinEl.appendChild(captionEl);

            this.stageElement.appendChild(pinEl);
        }
        this._renderSnapGuides();
    }



    _clampCoords(coords) {
        const stageW = (this.stageElement && this.stageElement.clientWidth > 0) ? this.stageElement.clientWidth : 340;
        const stageH = (this.stageElement && this.stageElement.clientHeight > 0) ? this.stageElement.clientHeight : 340;
        return clampStageCoords(coords, stageW, stageH);
    }

    _notifyManifest() {
        this.onManifestChange(this.exportManifest());
        // Bulletproof Save: Force write to the node's JSON config so workflow saves don't blank out
        if (this.hostNode && typeof this.hostNode.onEngineStateSync === "function") {
            if (!this.hostNode._isConfiguring) {
                this.hostNode.onEngineStateSync();
            }
        }
    }

    exportManifest() {
        const boxList = [];
        const { dimensions, floors } = this.getActiveOutputGeometry();
        for (const [id, box] of this.boxes.entries()) {
            if (id > this.maxBoxes) continue;
            const userP = box.user_prompt !== undefined ? box.user_prompt : (box.prompt || "");
            const depthStr = String(box.depth || "FG").toUpperCase();
            const posStr = box.position || "AUTO";
            const actorStr = box.actor || "none";
            const zIndexVal = DEPTH_TO_ZINDEX[depthStr] !== undefined ? DEPTH_TO_ZINDEX[depthStr] : 1;
            const statureTier = box.stature || "standard";
            const statureScale = (typeof box.stature_scale === "number" && Number.isFinite(box.stature_scale)) ? box.stature_scale : 1.0;

            const anchorXY = migrateBoxToAnchorXY(box);
            const softCoords = (Array.isArray(box.coords) && box.coords.length === 4)
                ? [...box.coords]
                : deriveFootprintFromAnchorXY(anchorXY, depthStr, statureScale);

            const slotStyleStr = normalizeSlotStyle(box.slot_style);
            boxList.push({
                id,
                owner_slot_id: box.owner_slot_id || null,
                label: REGION_LABELS[id] || String(id),
                anchor_xy: anchorXY,
                coords: softCoords,
                feather: box.feather || 24,
                inverted: box.inverted,
                depth: depthStr,
                plane: depthStr,
                stature: statureTier,
                stature_scale: statureScale,
                position: posStr,
                slot_style: slotStyleStr,
                actor: actorStr,
                dna_payload: box.dna_payload || null,
                z_index: zIndexVal,
                prompt: userP,
                user_prompt: userP,
                is_manual_geometry: Boolean(box.isManualGeometry),
                is_auto_actor: Boolean(box.isAutoActor),
                is_auto_cast: Boolean(box.isAutoCast),
                color: this.palette[id] || "#FFFFFF"
            });
        }
        annotateSamePlaneNeighbors(boxList);
        const slotStyleMap = {};
        let has2dInPhoto = false;
        for (const bx of boxList) {
            slotStyleMap[bx.id] = bx.slot_style || "match_scene";
            if (bx.slot_style === "2d_anime") has2dInPhoto = true;
        }
        return {
            count: boxList.length,
            global_prompt: this.globalPrompt || "",
            global_negative: this.globalNegative || "",
            global_depth: this.globalDepth || "FG",
            global_actor: this.globalActor || "none",
            global_dna_payload: this.globalDnaPayload || null,
            is_auto_global_actor: Boolean(this.isAutoGlobalActor),
            global_z_index: DEPTH_TO_ZINDEX[this.globalDepth] !== undefined ? DEPTH_TO_ZINDEX[this.globalDepth] : 2,
            slot_style_map: slotStyleMap,
            has_2d_in_photo_mode: has2dInPhoto,
            stage_dimensions: {
                width: dimensions.width,
                height: dimensions.height,
                native_pixels: dimensions.nativePixels,
                aspect_ratio: dimensions.aspectRatio,
                plane_floors: floors
            },
            boxes: boxList
        };
    }

    serialize() {
        return {
            active_box: this.activeBoxIndex,
            aspect_ratio: this.aspectRatio,
            show_guides: Boolean(this.showGuides),
            snap_to_guides: Boolean(this.snapToGuides),
            global_prompt: this.globalPrompt,
            global_negative: this.globalNegative,
            global_depth: this.globalDepth,
            global_actor: this.globalActor || "none",
            global_dna_payload: this.globalDnaPayload || null,
            is_auto_global_actor: Boolean(this.isAutoGlobalActor),
            manifest: this.exportManifest()
        };
    }

    deserialize(data = {}) {
        this.boxes.clear();
        this.activeBoxIndex = typeof data.active_box === "number" ? Math.min(this.maxBoxes, data.active_box) : 0;
        this.aspectRatio = data.aspect_ratio || "1:1";
        if (data.show_guides !== undefined) this.showGuides = Boolean(data.show_guides);
        if (data.snap_to_guides !== undefined) this.snapToGuides = Boolean(data.snap_to_guides);
        this.globalPrompt = data.global_prompt || (data.manifest && data.manifest.global_prompt) || "";
        this.globalNegative = data.global_negative || (data.manifest && data.manifest.global_negative) || "";
        this.globalDepth = data.global_depth || (data.manifest && data.manifest.global_depth) || "FG";
        this.globalActor = data.global_actor || (data.manifest && data.manifest.global_actor) || this.hostNode?.properties?.global_actor || "none";
        this.globalDnaPayload = data.global_dna_payload || (data.manifest && data.manifest.global_dna_payload) || null;
        const rawAutoGlobal = (data.is_auto_global_actor !== undefined)
            ? data.is_auto_global_actor
            : data.manifest?.is_auto_global_actor;
        this.isAutoGlobalActor = (rawAutoGlobal !== undefined)
            ? Boolean(rawAutoGlobal)
            : false;
        if (this.hostNode) {
            this.hostNode.properties = this.hostNode.properties || {};
            this.hostNode.properties.global_actor = this.globalActor;
        }

        // Support both data.manifest.boxes and root data.boxes
        const rawBoxes = (data.manifest && Array.isArray(data.manifest.boxes))
            ? data.manifest.boxes
            : (Array.isArray(data.boxes) ? data.boxes : []);

        for (const b of rawBoxes) {
            const bId = parseInt(b.id, 10);
            if (bId < 1 || bId > this.maxBoxes) continue;
            const manualPrompt = (b.user_prompt !== undefined && b.user_prompt !== null && b.user_prompt !== "")
                ? String(b.user_prompt)
                : String(b.prompt || "");

            const defaultCoords = bId === 1 ? [0.08, 0.10, 0.48, 0.95] : [0.52, 0.10, 0.92, 0.95];
            const depthVal = b.depth || b.plane || "FG";
            const statureScale = (typeof b.stature_scale === "number" && Number.isFinite(b.stature_scale)) ? b.stature_scale : 1.0;
            const hasSavedAnchor = Array.isArray(b.anchor_xy) && b.anchor_xy.length >= 2;
            const anchorXY = hasSavedAnchor
                ? clampAnchorXY(b.anchor_xy)
                : migrateBoxToAnchorXY(Array.isArray(b.coords) && b.coords.length === 4 ? b.coords : defaultCoords);
            const safeCoords = (Array.isArray(b.coords) && b.coords.length === 4)
                ? this._clampCoords(b.coords)
                : deriveFootprintFromAnchorXY(anchorXY, depthVal, statureScale);

            this.boxes.set(bId, {
                id: bId,
                owner_slot_id: b.owner_slot_id || null,
                anchor_xy: anchorXY,
                coords: safeCoords,
                feather: b.feather || 24,
                inverted: Boolean(b.inverted),
                depth: depthVal,
                plane: depthVal,
                stature: b.stature || "standard",
                stature_scale: statureScale,
                position: b.position || "AUTO",
                slot_style: normalizeSlotStyle(b.slot_style),
                actor: b.actor || "none",
                dna_payload: b.dna_payload || null,
                prompt: manualPrompt,
                user_prompt: manualPrompt,
                compiled_prompt: "",
                isManualGeometry: Boolean(b.is_manual_geometry || b.isManualGeometry),
                isAutoActor: Boolean(b.is_auto_actor || b.isAutoActor),
                isAutoCast: Boolean(b.is_auto_cast || b.isAutoCast)
            });
        }

        this.renderCanvas();
        this._updatePromptBarState();
        this._notifyManifest();
    }
}
