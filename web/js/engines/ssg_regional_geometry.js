// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_regional_geometry.js
// Status: Pure Geometry, Latent Grid-Snapping, Magnetic Snap, Character Stature & Auto-Arrange Math for SSG Regional Engine.
// ==========================================================================

export function normalizeSlotStyle(rawStyle) {
    const s = String(rawStyle || "").trim().toLowerCase();
    if (s === "2d_anime" || s.includes("2d") || s.includes("anime")) return "2d_anime";
    return "match_scene";
}

export const LATENT_MIN_PX = 96; // 12 latent cells * 8px

const REGIONAL_DIT_FAMILY_RE = /(?:krea|flux|qwen|sd3|chroma|sana|lumina|hunyuan|wan|ltx|mochi|cogvideo|pixart|auraflow|kolors|ernie|anima|ideogram|newbie|moss|z_image|zimage|kandinsky|cosmos|minimax|natural|dit)/i;
const REGIONAL_UNET_FAMILY_RE = /(?:animatediff|sd15|sd1\.?5|sd2|sdxl|pony|pdxl|illustrious|noob|animagine|booru)/i;

export function isDitRegionalHost(hostNodeOrFamily = null) {
    const checkRaw = (raw) => {
        if (!raw || typeof raw !== "string") return null;
        const low = raw.trim().toLowerCase();
        if (!low || low === "auto") return null;
        if (REGIONAL_UNET_FAMILY_RE.test(low)) return false;
        if (REGIONAL_DIT_FAMILY_RE.test(low)) return true;
        return null;
    };
    if (typeof hostNodeOrFamily === "string") {
        return checkRaw(hostNodeOrFamily) === true;
    }
    if (hostNodeOrFamily && typeof hostNodeOrFamily === "object") {
        const lane = hostNodeOrFamily.lane !== undefined ? hostNodeOrFamily.lane : 1;
        const busModel = (typeof window !== "undefined") ? window.SSG_BUS?.channels?.[lane]?.model : null;
        const candidates = [
            hostNodeOrFamily.family_key,
            busModel?.family_key,
            busModel?.spec?.family_key,
            hostNodeOrFamily.upstreamFamily,
            hostNodeOrFamily.activeDialect
        ];
        for (const c of candidates) {
            const res = checkRaw(c);
            if (res !== null) return res;
        }
        const fam = String(busModel?.family_key || hostNodeOrFamily.upstreamFamily || "").toLowerCase().trim();
        const cached = (typeof window !== "undefined" && fam) ? window.SSG_TAXONOMY_CACHE?.[fam] : null;
        if (cached) {
            const dist = String(cached.format_distribution || "").toLowerCase();
            if (dist.includes("dit") || Boolean(cached.flowmatch_shift)) return true;
        }
    }
    return false;
}

export function getLatentGridStride(hostNodeOrFamily = null) {
    return isDitRegionalHost(hostNodeOrFamily) ? 16 : 8;
}

export function snapCoordsToLatentGrid(coords, dimensions = { width: 1024, height: 1024 }, stride = 8, minBoxPx = null) {
    if (!Array.isArray(coords) || coords.length !== 4) return [0.0, 0.0, 1.0, 1.0];
    const step = (stride === 16) ? 16 : 8;
    const dimW = Math.max(step, Math.round((Number(dimensions?.width) || 1024) / step) * step);
    const dimH = Math.max(step, Math.round((Number(dimensions?.height) || 1024) / step) * step);

    let x1 = Math.min(Number(coords[0]) || 0, Number(coords[2]) || 0);
    let y1 = Math.min(Number(coords[1]) || 0, Number(coords[3]) || 0);
    let x2 = Math.max(Number(coords[0]) || 0, Number(coords[2]) || 0);
    let y2 = Math.max(Number(coords[1]) || 0, Number(coords[3]) || 0);

    let px1 = Math.round((x1 * dimW) / step) * step;
    let py1 = Math.round((y1 * dimH) / step) * step;
    let px2 = Math.round((x2 * dimW) / step) * step;
    let py2 = Math.round((y2 * dimH) / step) * step;

    const reqMinW = Math.min(
        dimW,
        Math.max(step, minBoxPx?.minW ? Math.ceil(Number(minBoxPx.minW) / step) * step : step)
    );
    const reqMinH = Math.min(
        dimH,
        Math.max(step, minBoxPx?.minH ? Math.ceil(Number(minBoxPx.minH) / step) * step : step)
    );

    px1 = Math.max(0, Math.min(dimW - reqMinW, px1));
    px2 = Math.max(reqMinW, Math.min(dimW, px2));
    if (px2 - px1 < reqMinW) {
        const cx = Math.round(((px1 + px2) / 2) / step) * step;
        px1 = Math.max(0, Math.min(dimW - reqMinW, Math.round((cx - reqMinW / 2) / step) * step));
        px2 = Math.min(dimW, px1 + reqMinW);
    }

    py1 = Math.max(0, Math.min(dimH - reqMinH, py1));
    py2 = Math.max(reqMinH, Math.min(dimH, py2));
    if (py2 - py1 < reqMinH) {
        const cy = Math.round(((py1 + py2) / 2) / step) * step;
        py1 = Math.max(0, Math.min(dimH - reqMinH, Math.round((cy - reqMinH / 2) / step) * step));
        py2 = Math.min(dimH, py1 + reqMinH);
    }

    return [
        Number((px1 / dimW).toFixed(6)),
        Number((py1 / dimH).toFixed(6)),
        Number((px2 / dimW).toFixed(6)),
        Number((py2 / dimH).toFixed(6))
    ];
}

export const PLANE_STAGE_SPECS = {
    FG: { plane: "FG", baseHeight: 0.82, floorY2: 0.96, minFloorY2: 0.93, maxFloorY2: 0.98, depthCue: "in the foreground", hdMinW: 256, hdMinH: 384, floorMinW: 144, floorMinH: 224 },
    MG: { plane: "MG", baseHeight: 0.74, floorY2: 0.92, minFloorY2: 0.89, maxFloorY2: 0.95, depthCue: "in the midground", hdMinW: 208, hdMinH: 304, floorMinW: 120, floorMinH: 176 },
    BG: { plane: "BG", baseHeight: 0.66, floorY2: 0.88, minFloorY2: 0.85, maxFloorY2: 0.91, depthCue: "in the background", hdMinW: 160, hdMinH: 224, floorMinW: 96, floorMinH: 128 }
};

export const PLANE_FOOTPRINT_SPECS = {
    FG: { halfW: 0.22, height: 0.82, ringPx: 56, corePx: 28 },
    MG: { halfW: 0.18, height: 0.74, ringPx: 44, corePx: 24 },
    BG: { halfW: 0.15, height: 0.66, ringPx: 34, corePx: 20 }
};

export const DEFAULT_PIN_PRESETS = {
    1: [[0.50, 0.36]],
    2: [[0.28, 0.37], [0.72, 0.37]],
    3: [[0.20, 0.37], [0.50, 0.40], [0.80, 0.42]],
    4: [[0.15, 0.37], [0.38, 0.37], [0.62, 0.40], [0.85, 0.42]],
    5: [[0.12, 0.37], [0.31, 0.37], [0.50, 0.40], [0.69, 0.40], [0.88, 0.42]],
    6: [[0.10, 0.37], [0.26, 0.37], [0.42, 0.40], [0.58, 0.40], [0.74, 0.42], [0.90, 0.42]]
};

export function clampAnchorXY(anchor) {
    if (!Array.isArray(anchor) || anchor.length < 2) return [0.5, 0.38];
    const cx = Number(anchor[0]);
    const cy = Number(anchor[1]);
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return [0.5, 0.38];
    return [
        Number(Math.max(0.05, Math.min(0.95, cx)).toFixed(4)),
        Number(Math.max(0.05, Math.min(0.95, cy)).toFixed(4))
    ];
}

export function migrateBoxToAnchorXY(boxOrCoords) {
    if (boxOrCoords && typeof boxOrCoords === "object" && !Array.isArray(boxOrCoords)) {
        if (Array.isArray(boxOrCoords.anchor_xy) && boxOrCoords.anchor_xy.length >= 2) {
            return clampAnchorXY(boxOrCoords.anchor_xy);
        }
        if (Array.isArray(boxOrCoords.coords) && boxOrCoords.coords.length >= 4) {
            return migrateBoxToAnchorXY(boxOrCoords.coords);
        }
        return [0.5, 0.38];
    }
    if (Array.isArray(boxOrCoords) && boxOrCoords.length >= 4) {
        const x1 = Math.min(Number(boxOrCoords[0]), Number(boxOrCoords[2]));
        const x2 = Math.max(Number(boxOrCoords[0]), Number(boxOrCoords[2]));
        const y1 = Math.min(Number(boxOrCoords[1]), Number(boxOrCoords[3]));
        const y2 = Math.max(Number(boxOrCoords[1]), Number(boxOrCoords[3]));
        if (Number.isFinite(x1) && Number.isFinite(x2) && Number.isFinite(y1) && Number.isFinite(y2)) {
            return clampAnchorXY([(x1 + x2) / 2.0, y1 + (y2 - y1) * 0.32]);
        }
    }
    return [0.5, 0.38];
}

export function deriveFootprintFromAnchorXY(anchorXY, plane = "FG", statureScale = 1.0) {
    const [cx, cy] = clampAnchorXY(anchorXY);
    const pKey = String(plane || "FG").toUpperCase();
    const spec = PLANE_FOOTPRINT_SPECS[pKey] || PLANE_FOOTPRINT_SPECS.FG;
    const scale = (typeof statureScale === "number" && Number.isFinite(statureScale))
        ? Math.max(0.75, Math.min(1.35, statureScale))
        : 1.0;
    const halfW = spec.halfW * scale;
    const fullH = spec.height * scale;
    const x1 = Math.max(0.0, Math.min(0.95, cx - halfW));
    const x2 = Math.max(x1 + 0.05, Math.min(1.0, cx + halfW));
    const y1 = Math.max(0.0, Math.min(0.95, cy - fullH * 0.32));
    const y2 = Math.max(y1 + 0.05, Math.min(1.0, cy + fullH * 0.68));
    return [Number(x1.toFixed(4)), Number(y1.toFixed(4)), Number(x2.toFixed(4)), Number(y2.toFixed(4))];
}

const NAMED_ASPECT_RATIOS = { square: [1, 1], portrait: [2, 3], tall: [9, 16], landscape: [3, 2], wide: [16, 9], ultrawide: [21, 9] };

export function parseAspectRatioValue(aspectRatio = "1:1") {
    const clean = String(aspectRatio || "1:1").trim().toLowerCase().split(/\s+/)[0];
    if (NAMED_ASPECT_RATIOS[clean]) {
        const [rw, rh] = NAMED_ASPECT_RATIOS[clean];
        return { rw, rh, ratio: rw / rh, label: `${rw}:${rh}` };
    }
    if (clean.includes(":")) {
        const parts = clean.split(":").map(Number);
        if (parts.length === 2 && Number.isFinite(parts[0]) && Number.isFinite(parts[1]) && parts[0] > 0 && parts[1] > 0) {
            return { rw: parts[0], rh: parts[1], ratio: parts[0] / parts[1], label: `${parts[0]}:${parts[1]}` };
        }
    }
    const asNum = Number(clean);
    if (Number.isFinite(asNum) && asNum > 0.1 && asNum < 10) return { rw: asNum, rh: 1, ratio: asNum, label: clean };
    return { rw: 1, rh: 1, ratio: 1.0, label: "1:1" };
}

export function resolveNativePixelBudget(hostNodeOrSpec = null) {
    if (typeof hostNodeOrSpec === "number" && Number.isFinite(hostNodeOrSpec) && hostNodeOrSpec >= 65536) return Math.round(hostNodeOrSpec);
    const parseResStr = (resStr) => {
        const m = String(resStr || "").match(/(\d+)\s*[xX]\s*(\d+)/);
        if (!m) return null;
        const px = Number(m[1]) * Number(m[2]);
        return (Number.isFinite(px) && px >= 65536) ? px : null;
    };
    const fromSpec = (spec) => {
        if (!spec || typeof spec !== "object") return null;
        if (typeof spec.native_pixels === "number" && spec.native_pixels >= 65536) return Math.round(spec.native_pixels);
        if (typeof spec.base_resolution === "number" && spec.base_resolution >= 256) return Math.round(spec.base_resolution * spec.base_resolution);
        if (Array.isArray(spec.native_resolutions) && spec.native_resolutions.length > 0) return parseResStr(spec.native_resolutions[0]);
        return null;
    };
    const fromFamilyKey = (fk) => {
        const low = String(fk || "").toLowerCase().trim();
        if (!low) return null;
        const cached = (typeof window !== "undefined") ? window.SSG_TAXONOMY_CACHE?.[low] : null;
        const specPx = fromSpec(cached);
        if (specPx) return specPx;
        if (low.includes("sd15") || low.includes("sd1.5") || low.includes("animatediff_sd15")) return 512 * 512;
        if (low === "sd2" || low.includes("sd21") || low.includes("sd2.1")) return 768 * 768;
        if (low.includes("sdxl") || low.includes("pony") || low.includes("illustrious") || low.includes("noob") || low.includes("flux")) return 1024 * 1024;
        return null;
    };
    if (typeof hostNodeOrSpec === "string") return fromFamilyKey(hostNodeOrSpec) || (1024 * 1024);
    if (hostNodeOrSpec && typeof hostNodeOrSpec === "object") {
        const direct = fromSpec(hostNodeOrSpec);
        if (direct) return direct;
        const lane = hostNodeOrSpec.lane !== undefined ? hostNodeOrSpec.lane : 1;
        const busModel = (typeof window !== "undefined") ? window.SSG_BUS?.channels?.[lane]?.model : null;
        const busPx = fromSpec(busModel?.spec) || fromSpec(busModel) || fromFamilyKey(busModel?.family_key) || fromFamilyKey(hostNodeOrSpec.upstreamFamily);
        if (busPx) return busPx;
    }
    return 1024 * 1024;
}

export function computeRealOutputDimensions(aspectRatio = "1:1", nativePixelsOrSpec = null, snap = 64) {
    const nativePixels = resolveNativePixelBudget(nativePixelsOrSpec);
    const { ratio, label } = parseAspectRatioValue(aspectRatio);
    const step = (snap === 8 || snap === 16 || snap === 32 || snap === 64) ? snap : 64;
    const width = Math.max(64, Math.floor(Math.round(Math.sqrt(nativePixels * ratio)) / step) * step);
    const height = Math.max(64, Math.floor(Math.round(Math.sqrt(nativePixels / ratio)) / step) * step);
    return { width, height, nativePixels, ratio, aspectRatio: label };
}

export function getPlanePixelFloors(nativePixelsOrSpec = null) {
    const nativePixels = resolveNativePixelBudget(nativePixelsOrSpec);
    const resScale = Math.sqrt(Math.max(262144, nativePixels) / 1048576);
    const snap8 = (v) => Math.max(LATENT_MIN_PX, Math.round(v / 8) * 8);
    const buildFloor = (spec) => ({
        plane: spec.plane,
        minW: Math.max(LATENT_MIN_PX, spec.floorMinW, snap8(spec.hdMinW * resScale)),
        minH: Math.max(LATENT_MIN_PX, spec.floorMinH, snap8(spec.hdMinH * resScale))
    });
    const bg = buildFloor(PLANE_STAGE_SPECS.BG);
    const mg = buildFloor(PLANE_STAGE_SPECS.MG);
    const fg = buildFloor(PLANE_STAGE_SPECS.FG);
    if (mg.minW <= bg.minW) mg.minW = bg.minW + 16;
    if (fg.minW <= mg.minW) fg.minW = mg.minW + 16;
    if (mg.minH <= bg.minH) mg.minH = bg.minH + 24;
    if (fg.minH <= mg.minH) fg.minH = mg.minH + 24;
    return { FG: fg, MG: mg, BG: bg };
}

export function getDefaultDepthPlanesForCount(count) {
    const n = Math.max(1, Math.min(6, Math.trunc(Number(count) || 1)));
    const map = {
        1: ["FG"],
        2: ["FG", "FG"],
        3: ["FG", "MG", "BG"],
        4: ["FG", "FG", "MG", "BG"],
        5: ["FG", "FG", "MG", "MG", "BG"],
        6: ["FG", "FG", "MG", "MG", "BG", "BG"]
    };
    return map[n] || ["FG"];
}

export function computeMaxSafeCastCount(aspectRatio = "1:1", nativePixelsOrSpec = null, maxAllowed = 6) {
    const dimensions = computeRealOutputDimensions(aspectRatio, nativePixelsOrSpec, 64);
    const floors = getPlanePixelFloors(dimensions.nativePixels);
    const cap = Math.max(1, Math.min(6, Math.trunc(Number(maxAllowed) || 6)));
    const usableW = dimensions.width * 0.94;
    const gapPx = Math.max(8, Math.round(dimensions.width * 0.015));
    let maxSafeCast = 1;
    for (let n = cap; n >= 1; n--) {
        const planes = getDefaultDepthPlanesForCount(n);
        const reqW = planes.reduce((acc, p) => acc + (floors[p]?.minW || LATENT_MIN_PX), 0) + Math.max(0, n - 1) * gapPx;
        const maxReqH = planes.reduce((m, p) => Math.max(m, floors[p]?.minH || LATENT_MIN_PX), LATENT_MIN_PX);
        if (reqW <= usableW && maxReqH <= dimensions.height * 0.96) {
            maxSafeCast = n;
            break;
        }
    }
    return { maxSafeCast, dimensions, floors };
}

export function resolveCharacterStature({ lora = null, dnaPayload = null, dnaVaultEntry = null, stuntText = "" } = {}) {
    const loraTags = [];
    if (lora && typeof lora === "object") {
        if (lora.physical_descriptors && typeof lora.physical_descriptors === "object") {
            loraTags.push(...(lora.physical_descriptors.core || []), ...(lora.physical_descriptors.all || []));
        }
        if (Array.isArray(lora.core_physical_triggers)) loraTags.push(...lora.core_physical_triggers);
        if (Array.isArray(lora.structured_triggers)) {
            lora.structured_triggers.forEach(t => {
                if (typeof t === "object" && t && t.is_physical_descriptor && t.tag) loraTags.push(t.tag);
            });
        }
        const blob = loraTags.join(" ");
        if (/\b(?:towering|giant(?:ess)?|very[\s_]+tall|amazonesque)\b/i.test(blob)) return { tier: "tall", scale: 1.14, source: "lora" };
        if (/\b(?:tall(?:\s+stature)?|statuesque|lanky)\b/i.test(blob) || lora.stature_tier === "tall") return { tier: "tall", scale: 1.09, source: "lora" };
        if (/\b(?:miniature|extremely[\s_]+short|diminutive)\b/i.test(blob)) return { tier: "petite", scale: 0.86, source: "lora" };
        if (/\b(?:petite|short(?:\s+stature)?|small\s+stature)\b/i.test(blob) || lora.stature_tier === "petite") return { tier: "petite", scale: 0.90, source: "lora" };
    }
    const dnaObj = dnaPayload?.dna || dnaVaultEntry?.dna || null;
    if (dnaObj && typeof dnaObj === "object" && dnaObj.body_height !== undefined && dnaObj.body_height !== null) {
        const bh = Number(dnaObj.body_height);
        if (Number.isFinite(bh)) {
            if (bh <= -3) return { tier: "petite", scale: 0.86, source: "dna" };
            if (bh === -2) return { tier: "petite", scale: 0.89, source: "dna" };
            if (bh === -1) return { tier: "petite", scale: 0.92, source: "dna" };
            if (bh === 1) return { tier: "tall", scale: 1.08, source: "dna" };
            if (bh === 2) return { tier: "tall", scale: 1.11, source: "dna" };
            if (bh >= 3) return { tier: "tall", scale: 1.14, source: "dna" };
            return { tier: "standard", scale: 1.00, source: "dna" };
        }
    }
    const dnaText = [dnaPayload?._compiled_positive, dnaPayload?.compiled_dialects?.positive?.prose, dnaPayload?.compiled_dialects?.positive?.booru, dnaVaultEntry?.compiled_dialects?.positive?.prose, dnaVaultEntry?.compiled_dialects?.positive?.booru, stuntText].filter(Boolean).join(" ");
    if (/\b(?:towering|giant(?:ess)?|very[\s_]+tall)\b/i.test(dnaText)) return { tier: "tall", scale: 1.13, source: "text" };
    if (/\b(?:tall\s+stature|very\s+tall|\btall\b)\b/i.test(dnaText)) return { tier: "tall", scale: 1.08, source: "text" };
    if (/\b(?:miniature|extremely[\s_]+short)\b/i.test(dnaText)) return { tier: "petite", scale: 0.86, source: "text" };
    if (/\b(?:petite(?:\s+stature)?|short\s+stature)\b/i.test(dnaText)) return { tier: "petite", scale: 0.90, source: "text" };
    return { tier: "standard", scale: 1.00, source: "default" };
}

export function computeStaggeredFootOffset(seed = 1, boxId = 1, indexInPlane = 0, planeCount = 1) {
    const s = Math.abs(Math.trunc(Number(seed) || 1));
    let h = ((s * 2654435761) ^ (boxId * 2246822519) ^ ((indexInPlane + 1) * 3266489917)) >>> 0;
    h = ((h ^ (h >>> 16)) * 0x45d9f3b) >>> 0;
    const unit = (h % 10000) / 10000;
    if (planeCount <= 1) return Number((((unit * 2) - 1) * 0.008).toFixed(4));
    const magnitude = 0.03 + (unit * 0.02); // ±3% to ±5% of canvas height
    const baseSign = ((s + indexInPlane) % 2 === 0) ? 1 : -1;
    const spread = planeCount >= 3 ? ((indexInPlane % 3) - 1) * 0.005 : 0;
    return Number((baseSign * magnitude + spread).toFixed(4));
}

export function annotateSamePlaneNeighbors(boxesList = []) {
    if (!Array.isArray(boxesList)) return [];
    const byPlane = new Map();
    for (const b of boxesList) {
        if (!b || !Array.isArray(b.coords) || b.coords.length !== 4) continue;
        const plane = String(b.plane || b.depth || "FG").toUpperCase();
        b.plane = plane;
        if (!byPlane.has(plane)) byPlane.set(plane, []);
        byPlane.get(plane).push(b);
    }
    for (const b of boxesList) {
        if (!b || !Array.isArray(b.coords) || b.coords.length !== 4) continue;
        const plane = b.plane || b.depth || "FG";
        const [x1, y1, x2, y2] = b.coords.map(Number);
        const myH = Math.max(0.01, y2 - y1);
        const myCx = (x1 + x2) / 2.0;
        const peers = (byPlane.get(plane) || []).filter(other => other.id !== b.id);
        let leftNeighborX2 = null;
        let rightNeighborX1 = null;
        const neighbors = [];
        for (const other of peers) {
            const [ox1, oy1, ox2, oy2] = other.coords.map(Number);
            const otherH = Math.max(0.01, oy2 - oy1);
            const otherCx = (ox1 + ox2) / 2.0;
            if (otherCx < myCx) {
                if (leftNeighborX2 === null || ox2 > leftNeighborX2) leftNeighborX2 = Number(ox2.toFixed(4));
            } else {
                if (rightNeighborX1 === null || ox1 < rightNeighborX1) rightNeighborX1 = Number(ox1.toFixed(4));
            }
            neighbors.push({
                id: other.id,
                x1: Number(ox1.toFixed(4)), y1: Number(oy1.toFixed(4)),
                x2: Number(ox2.toFixed(4)), y2: Number(oy2.toFixed(4)),
                plane,
                stature: other.stature || "standard",
                stature_scale: Number(other.stature_scale || 1.0),
                relative_height_ratio: Number((myH / otherH).toFixed(3))
            });
        }
        const meanNeighborH = neighbors.length > 0 ? neighbors.reduce((s, n) => s + Math.max(0.01, n.y2 - n.y1), 0) / neighbors.length : myH;
        const meanNeighborY1 = neighbors.length > 0 ? neighbors.reduce((s, n) => s + n.y1, 0) / neighbors.length : y1;
        const meanNeighborY2 = neighbors.length > 0 ? neighbors.reduce((s, n) => s + n.y2, 0) / neighbors.length : y2;
        b.same_plane_neighbors = neighbors;
        b.neighbor_framing = {
            plane,
            same_plane_count: neighbors.length,
            mean_neighbor_height: Number(meanNeighborH.toFixed(4)),
            mean_neighbor_y1: Number(meanNeighborY1.toFixed(4)),
            mean_neighbor_y2: Number(meanNeighborY2.toFixed(4)),
            relative_height_ratio: Number((myH / Math.max(0.01, meanNeighborH)).toFixed(3)),
            left_neighbor_x2: leftNeighborX2,
            right_neighbor_x1: rightNeighborX1
        };
    }
    return boxesList;
}

export const ANATOMICAL_HORIZON_TICKS = [
    { key: "eye", pct: 0.18, label: "EYE ~18%" },
    { key: "chest", pct: 0.38, label: "CHEST ~38%" },
    { key: "hip", pct: 0.55, label: "HIP ~55%" },
    { key: "floor", pct: 0.92, label: "FLOOR ~92%" }
];

const POSE_HINT_RULES = [
    {
        pose: "recline",
        badge: "RECLINE",
        re: /\b(?:lying|laying\s+down|laying\s+on|reclining|on\s+(?:a\s+|the\s+)?bed|on\s+(?:her|his|their)?\s*back|on\s+(?:her|his|their)?\s*stomach|prone|supine)\b/i,
        y1: 0.55,
        y2: 0.94,
        minSpanX: 0.52,
        color: "#A855F7",
        hint: "Wide lower-frame target (55%–94% Y)"
    },
    {
        pose: "kneel",
        badge: "LOW / KNEEL",
        re: /\b(?:on\s+all\s+fours|hands\s+and\s+knees|kneeling|crouching|crawling|squatting)\b/i,
        y1: 0.48,
        y2: 0.94,
        minSpanX: 0.36,
        color: "#F59E0B",
        hint: "Low-profile horizontal band (48%–94% Y)"
    },
    {
        pose: "seated",
        badge: "SEATED",
        re: /\b(?:sitting|seated|chair|bench|on\s+(?:the\s+)?ground|on\s+(?:the\s+)?floor|sofa|couch|stool)\b/i,
        y1: 0.38,
        y2: 0.92,
        minSpanX: 0.30,
        color: "#38BDF8",
        hint: "Lower-to-mid target zone (38%–92% Y)"
    },
    {
        pose: "stand",
        badge: "STAND",
        re: /\b(?:standing|walking|full[\s_-]*body)\b/i,
        y1: 0.12,
        y2: 0.93,
        minSpanX: 0.24,
        color: "#22C55E",
        hint: "Full-height vertical span (12%–93% Y)"
    }
];

export function detectPosePlacementHint(boxText = "", globalText = "") {
    const inspect = (txt) => {
        const clean = String(txt || "").trim();
        if (!clean) return null;
        for (const rule of POSE_HINT_RULES) {
            if (rule.re.test(clean)) {
                return {
                    pose: rule.pose,
                    badge: rule.badge,
                    y1: rule.y1,
                    y2: rule.y2,
                    minSpanX: rule.minSpanX,
                    color: rule.color,
                    hint: rule.hint
                };
            }
        }
        return null;
    };
    const fromBox = inspect(boxText);
    if (fromBox) return Object.assign({ source: "box" }, fromBox);
    const fromGlobal = inspect(globalText);
    if (fromGlobal) return Object.assign({ source: "global" }, fromGlobal);
    return null;
}

export function computeMagneticSnap({
    candidateCoords,
    mode = "move",
    handle = null,
    otherBoxes = [],
    stageW = 340,
    stageH = 340,
    thresholdPx = 8,
    enabled = true,
    altKey = false
} = {}) {
    if (!Array.isArray(candidateCoords) || candidateCoords.length !== 4) {
        return { coords: [0.0, 0.0, 1.0, 1.0], snappedX: [], snappedY: [] };
    }
    let [x1, y1, x2, y2] = candidateCoords.map(Number);
    if (!enabled || altKey) {
        return { coords: [x1, y1, x2, y2], snappedX: [], snappedY: [] };
    }

    const threshX = thresholdPx / Math.max(80, Number(stageW) || 340);
    const threshY = thresholdPx / Math.max(80, Number(stageH) || 340);

    const xTargets = [1 / 3, 0.5, 2 / 3];
    const yTargets = [1 / 3, 0.5, 2 / 3];

    for (const nb of (otherBoxes || [])) {
        const c = Array.isArray(nb?.coords) ? nb.coords : (Array.isArray(nb) ? nb : null);
        if (!c || c.length !== 4) continue;
        xTargets.push(Number(c[0]), Number(c[2]));
        yTargets.push(Number(c[1]), Number(c[3]));
    }

    const snappedX = [];
    const snappedY = [];

    const findBestDelta = (anchors, targets, thresh) => {
        let best = null;
        for (const a of anchors) {
            for (const t of targets) {
                const dist = Math.abs(a.val - t);
                if (dist <= thresh && (!best || dist < best.dist)) {
                    best = { dist, delta: t - a.val, target: t, edge: a.edge };
                }
            }
        }
        return best;
    };

    if (mode === "move" || mode === "pin") {
        const w = x2 - x1;
        const h = y2 - y1;
        const cx = (x1 + x2) / 2;
        const cy = (y1 + y2) / 2;

        const bestX = findBestDelta(
            [{ val: x1, edge: "x1" }, { val: x2, edge: "x2" }, { val: cx, edge: "cx" }],
            xTargets,
            threshX
        );
        if (bestX) {
            const nx1 = Math.max(0.0, Math.min(1.0 - w, x1 + bestX.delta));
            x1 = nx1;
            x2 = nx1 + w;
            snappedX.push(bestX.target);
        }

        const bestY = findBestDelta(
            [{ val: y1, edge: "y1" }, { val: y2, edge: "y2" }, { val: cy, edge: "cy" }],
            yTargets,
            threshY
        );
        if (bestY) {
            const ny1 = Math.max(0.0, Math.min(1.0 - h, y1 + bestY.delta));
            y1 = ny1;
            y2 = ny1 + h;
            snappedY.push(bestY.target);
        }
    } else if (mode === "resize" && handle) {
        const hStr = String(handle).toLowerCase();
        if (hStr.includes("w")) {
            const best = findBestDelta([{ val: x1, edge: "x1" }], xTargets, threshX);
            if (best && best.target < x2 - 0.04) { x1 = best.target; snappedX.push(best.target); }
        }
        if (hStr.includes("e")) {
            const best = findBestDelta([{ val: x2, edge: "x2" }], xTargets, threshX);
            if (best && best.target > x1 + 0.04) { x2 = best.target; snappedX.push(best.target); }
        }
        if (hStr.includes("n")) {
            const best = findBestDelta([{ val: y1, edge: "y1" }], yTargets, threshY);
            if (best && best.target < y2 - 0.04) { y1 = best.target; snappedY.push(best.target); }
        }
        if (hStr.includes("s")) {
            const best = findBestDelta([{ val: y2, edge: "y2" }], yTargets, threshY);
            if (best && best.target > y1 + 0.04) { y2 = best.target; snappedY.push(best.target); }
        }
    }

    return { coords: [x1, y1, x2, y2], snappedX, snappedY };
}

export function snapBoxToPlaneGeometry(
    box,
    { dimensions, floors, stride = 8, seed = 1, indexInPlane = 0, planeCount = 1 } = {}
) {
    if (!box || !Array.isArray(box.coords) || box.coords.length !== 4) return;
    const activeStride = (stride === 8 || stride === 16) ? stride : 8;
    const plane = String(box.depth || "FG").toUpperCase();
    const spec = PLANE_STAGE_SPECS[plane] || PLANE_STAGE_SPECS.FG;
    const floor = floors?.[plane] || floors?.FG;
    const scale = (typeof box.stature_scale === "number" && Number.isFinite(box.stature_scale)) ? box.stature_scale : 1.0;

    const minHNorm = Math.min(0.92, Math.max(0.10, floor.minH / Math.max(64, dimensions.height)));
    const minWNorm = Math.min(0.92, Math.max(0.10, floor.minW / Math.max(64, dimensions.width)));
    const stagger = computeStaggeredFootOffset(seed, box.id || 1, indexInPlane, planeCount);
    let y2 = Math.max(spec.minFloorY2, Math.min(spec.maxFloorY2, spec.floorY2 + stagger));
    y2 = Math.max(0.02 + minHNorm, Math.min(0.98, y2));

    let targetH = Math.max(minHNorm, spec.baseHeight * scale);
    let y1 = y2 - targetH;
    if (y1 < 0.02) {
        y1 = 0.02;
        y2 = Math.min(0.98, Math.max(y2, y1 + minHNorm));
    }
    let [x1, , x2] = box.coords.map(Number);
    if ((x2 - x1) < minWNorm) {
        const cx = (x1 + x2) / 2.0;
        x1 = Math.max(0.01, Math.min(0.99 - minWNorm, cx - minWNorm / 2.0));
        x2 = Math.min(0.99, x1 + minWNorm);
    }
    box.plane = plane;
    box.coords = snapCoordsToLatentGrid(
        [x1, y1, x2, y2],
        dimensions,
        activeStride,
        { minW: floor.minW, minH: floor.minH }
    );
    box.anchor_xy = migrateBoxToAnchorXY(box.coords);
}

export function revalidateBoxesGeometry(boxes, { dimensions, floors, stride = 8 } = {}) {
    if (!boxes || (boxes instanceof Map ? boxes.size === 0 : !Array.isArray(boxes) || boxes.length === 0)) {
        return false;
    }
    const iter = boxes instanceof Map ? boxes.values() : boxes;
    let changed = false;
    for (const box of iter) {
        if (!box) continue;
        const plane = String(box.depth || box.plane || "FG").toUpperCase();
        const baseFloor = floors[plane] || floors.FG;
        const minBoxPx = {
            minW: Math.min(dimensions.width, Math.max(floors.FG.minW, baseFloor.minW)),
            minH: Math.min(dimensions.height, Math.max(floors.FG.minH, baseFloor.minH))
        };
        const rawCoords = (Array.isArray(box.coords) && box.coords.length === 4)
            ? box.coords.map(Number)
            : deriveFootprintFromAnchorXY(migrateBoxToAnchorXY(box), plane, box.stature_scale || 1.0);
        const snapped = snapCoordsToLatentGrid(rawCoords, dimensions, stride, minBoxPx);
        if (!Array.isArray(box.coords) || box.coords.some((v, idx) => Math.abs(Number(v) - snapped[idx]) > 1e-5)) {
            box.coords = snapped;
            box.anchor_xy = migrateBoxToAnchorXY(snapped);
            changed = true;
        }
    }
    return changed;
}

export function clampStageCoords(coords, stageW = 340, stageH = 340) {
    let x1 = Math.min(coords[0], coords[2]);
    let y1 = Math.min(coords[1], coords[3]);
    let x2 = Math.max(coords[0], coords[2]);
    let y2 = Math.max(coords[1], coords[3]);

    const effW = (stageW && stageW > 0) ? stageW : 340;
    const effH = (stageH && stageH > 0) ? stageH : 340;

    // Minimum width and height lowered to 20px / 4% for freeform lying, seated, and compact subjects
    const minW = Math.min(0.85, Math.max(0.04, 20 / effW));
    const minH = Math.min(0.85, Math.max(0.04, 20 / effH));

    if (x2 - x1 < minW) {
        if (x1 + minW <= 1.0) {
            x2 = x1 + minW;
        } else {
            x1 = Math.max(0.0, 1.0 - minW);
            x2 = 1.0;
        }
    }
    if (y2 - y1 < minH) {
        if (y1 + minH <= 1.0) {
            y2 = y1 + minH;
        } else {
            y1 = Math.max(0.0, 1.0 - minH);
            y2 = 1.0;
        }
    }

    x1 = Math.max(0.0, Math.min(1.0 - minW, x1));
    y1 = Math.max(0.0, Math.min(1.0 - minH, y1));
    x2 = Math.max(x1 + minW, Math.min(1.0, x2));
    y2 = Math.max(y1 + minH, Math.min(1.0, y2));

    return [x1, y1, x2, y2];
}

export function autoArrangeBoxes(boxes, options = {}) {
    const boxesMap = boxes instanceof Map
        ? boxes
        : new Map(
            Array.isArray(boxes)
                ? boxes.filter(Boolean).map((b, idx) => [Number(b.id ?? (idx + 1)), b])
                : []
        );
    if (boxesMap.size === 0) return null;

    const {
        boxIds = null,
        maxBoxes = 6,
        seed = 1,
        aspectRatio = "1:1",
        nativePixels = null,
        hostNode = null,
        modelFamily = null,
        isDit: isDitOverride = null,
        stride: strideOverride = null,
        geom: geomOverride = null,
        respectManualGeometry = false,
        assignDepthPlanes = null
    } = options || {};

    let geom = geomOverride;
    if (!geom) {
        const dimensions = computeRealOutputDimensions(aspectRatio || "1:1", nativePixels || hostNode || null, 64);
        const floors = getPlanePixelFloors(dimensions.nativePixels);
        geom = { dimensions, floors };
    }
    const { dimensions, floors } = geom;
    const isDit = isDitOverride !== null ? Boolean(isDitOverride) : isDitRegionalHost(modelFamily || hostNode || null);
    const stride = (strideOverride === 8 || strideOverride === 16) ? strideOverride : (isDit ? 16 : 8);

    const candidateIds = Array.isArray(boxIds)
        ? boxIds.filter(id => boxesMap.has(id)).sort((a, b) => a - b)
        : Array.from(boxesMap.keys())
            .filter(id => id >= 1 && id <= maxBoxes)
            .sort((a, b) => a - b)
            .filter(id => {
                const b = boxesMap.get(id);
                return b && (!respectManualGeometry || !b.isManualGeometry);
            });

    if (candidateIds.length === 0) return geom;

    const shouldAssignPlanes = assignDepthPlanes !== null ? Boolean(assignDepthPlanes) : isDit;
    const defaultPlanes = getDefaultDepthPlanesForCount(candidateIds.length);
    candidateIds.forEach((id, idx) => {
        const b = boxesMap.get(id);
        if (!b) return;
        if (shouldAssignPlanes && (!respectManualGeometry || !b.isManualGeometry)) {
            b.depth = defaultPlanes[idx] || "FG";
        }
        b.plane = String(b.depth || "FG").toUpperCase();
    });

    const margin = 0.02;
    const reqWidths = candidateIds.map(id => {
        const b = boxesMap.get(id);
        const fl = floors[String(b?.depth || "FG").toUpperCase()] || floors.FG;
        return Math.min(0.92, Math.max(0.10, fl.minW / Math.max(64, dimensions.width)));
    });
    const sumReq = reqWidths.reduce((a, v) => a + v, 0);

    if (candidateIds.length === 1) {
        const b = boxesMap.get(candidateIds[0]);
        const w = Math.max(reqWidths[0], Math.min(0.62, 0.50));
        const x1 = (1.0 - w) / 2.0;
        b.coords = [x1, b.coords[1], x1 + w, b.coords[3]];
    } else {
        // UNet: slight shoulder-seam overlap (~3%-5%); DiT: clean margin separation (~1.5%-2.5%)
        const stepPx = isDit
            ? Math.max(stride, Math.round((dimensions.width * 0.02) / stride) * stride)
            : Math.max(stride, Math.round((dimensions.width * 0.04) / stride) * stride);
        const seamNorm = isDit
            ? Math.max(0.015, Math.min(0.025, stepPx / Math.max(64, dimensions.width)))
            : -Math.min(0.05, Math.max(0.03, stepPx / Math.max(64, dimensions.width)));
        const budget = (1.0 - margin * 2) - seamNorm * (candidateIds.length - 1);

        if (sumReq <= budget) {
            const extra = (budget - sumReq) / candidateIds.length;
            let cursorX = margin;
            candidateIds.forEach((id, i) => {
                const b = boxesMap.get(id);
                const w = Math.min(isDit ? 0.55 : 0.60, reqWidths[i] + extra);
                const x1 = Math.max(0.01, Math.min(0.99 - w, cursorX));
                const x2 = Math.min(0.99, x1 + w);
                b.coords = [x1, b.coords[1], x2, b.coords[3]];
                cursorX = x2 + seamNorm;
            });
        } else {
            const step = (0.96 - reqWidths[candidateIds.length - 1]) / Math.max(1, candidateIds.length - 1);
            candidateIds.forEach((id, i) => {
                const b = boxesMap.get(id);
                const w = reqWidths[i];
                const x1 = Math.max(0.02, Math.min(0.98 - w, 0.02 + i * step));
                b.coords = [x1, b.coords[1], Math.min(0.98, x1 + w), b.coords[3]];
            });
        }
    }

    const planeGroups = { FG: [], MG: [], BG: [] };
    candidateIds.forEach(id => {
        const b = boxesMap.get(id);
        const p = String(b?.depth || "FG").toUpperCase();
        (planeGroups[p] || planeGroups.FG).push(b);
    });
    for (const pKey of ["FG", "MG", "BG"]) {
        const grp = planeGroups[pKey];
        grp.sort((a, b) => a.coords[0] - b.coords[0]);
        grp.forEach((b, idxInPlane) => {
            snapBoxToPlaneGeometry(b, {
                dimensions,
                floors,
                stride,
                seed,
                indexInPlane: idxInPlane,
                planeCount: grp.length
            });
        });
    }

    if (candidateIds.length > 1 && !isDit) {
        const sortedBoxes = candidateIds.map(id => boxesMap.get(id)).filter(Boolean);
        for (let i = 0; i < sortedBoxes.length - 1; i++) {
            const leftB = sortedBoxes[i];
            const rightB = sortedBoxes[i + 1];
            if (leftB.coords[2] < rightB.coords[0]) {
                const snapped = snapCoordsToLatentGrid(
                    [leftB.coords[0], leftB.coords[1], rightB.coords[0], leftB.coords[3]],
                    dimensions,
                    stride
                );
                leftB.coords = [leftB.coords[0], leftB.coords[1], snapped[2], leftB.coords[3]];
                leftB.anchor_xy = migrateBoxToAnchorXY(leftB.coords);
            }
        }
    }

    return geom;
}

