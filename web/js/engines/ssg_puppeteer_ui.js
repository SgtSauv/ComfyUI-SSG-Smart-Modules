// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_puppeteer_ui.js
// Status: Left-Rail ControlNet & Box Layers, Pose Library / Modality Stack / Import Staging UI, Right-Rail Architecture & ControlNet Auto-Download Card, Master Controls, and Quick Guide Builders for SSG Puppeteer.
// ==========================================================================

import {
    AW_BLUE,
    AW_EMERALD
} from "../ssg_module_ui.js";
import {
    SSG_TAXONOMY_CACHE
} from "../ssg_bus.js";
import {
    BOX_PALETTE,
    BOX_LABELS,
    DEPTH_OPTIONS,
    DEPTH_TO_ZINDEX,
    CN_TYPES,
    CN_SOURCES,
    MODALITY_ORDER,
    ASPECT_RATIOS,
    isCapGlobalEndActive,
    isImageRefLinked,
    hasActiveImageRefSlot,
    isHmbIngestActiveOnLane,
    selectClosestAspectForResolution,
    getModalityMeta,
    buildModalitiesForAsset,
    waterfallSearchPoses,
    formatPoseCategoryLabel,
    isPoseAssetNsfw,
    findPoseAssetForBox,
    createDefaultControlNetSlot,
    buildRankedControlNetOptions,
    resolveAutoControlNetFromScan
} from "./ssg_puppeteer_helpers.js";

const INITIAL_THUMB_BATCH = 120;
const NEXT_THUMB_BATCH = 100;

async function saveControlNetPairing(ctx, cnName) {
    const cleanCn = String(cnName || "").trim();
    if (!cleanCn) return;
    const info = ctx?.node?.sniffArchitecture?.() || {};
    const familyKey = String(info.familyKey || "").trim().toLowerCase();
    const modelName = (info.sourceMode === "bus" || info.sourceMode === "wire")
        ? String(info.modelName || "").trim()
        : "";
    if (ctx?.scanData && typeof ctx.scanData === "object") {
        if (modelName) ctx.scanData.model_pairing = cleanCn;
        if (familyKey && familyKey !== "unfiltered" && familyKey !== "auto") {
            ctx.scanData.family_default = cleanCn;
        }
        ctx.scanData.recommended_controlnet = cleanCn;
        ctx.scanData.recommended_source = modelName ? "model_pairing" : "family_default";
    }
    try {
        await fetch("/ssg/puppeteer/controlnet_memory/save", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                model_name: modelName,
                family_key: familyKey,
                controlnet_name: cleanCn
            })
        });
    } catch (err) {
        console.warn("[SSG Puppeteer] Failed saving ControlNet pairing:", err);
    }
}

export function renderLeftRail(ctx) {
    ctx.leftRail.innerHTML = "";
    const bank = ctx.node.getActiveBank();
    const rankedCns = buildRankedControlNetOptions(ctx.scanData);
    const autoCn = resolveAutoControlNetFromScan(ctx.scanData);

    const layersCard = document.createElement("div");
    layersCard.className = "ssg-pup-rail-card";
    const layersHead = document.createElement("div");
    layersHead.className = "ssg-pup-rail-header";
    layersHead.innerHTML = `<span>CONTROLNET LAYERS (${bank.controlnet_slots.length})</span>`;

    const addBtn = document.createElement("button");
    addBtn.className = "ssg-pup-btn";
    addBtn.textContent = "+ Add ControlNet";
    addBtn.style.cssText += `border-color:${AW_EMERALD}; color:${AW_EMERALD}; background:rgba(0,255,102,0.12); padding:2px 6px; font-size:9px;`;
    addBtn.onclick = () => {
        const nextType = bank.controlnet_slots.length === 0 ? "pose" : "canny";
        const slot = createDefaultControlNetSlot(bank.controlnet_slots.length + 1, nextType);
        if (autoCn) slot.controlnet_name = autoCn;
        bank.controlnet_slots.push(slot);
        ctx.node.onEngineStateSync();
        ctx.renderLeftRail();
        ctx.renderRightRail();
        ctx.bankCockpit.updateVisuals();
    };
    layersHead.appendChild(addBtn);
    layersCard.appendChild(layersHead);

    if (bank.controlnet_slots.length === 0) {
        const emptyHint = document.createElement("div");
        emptyHint.style.cssText = "font-family:monospace; font-size:9px; color:#64748B; text-align:center; padding:8px 4px; border:1px dashed #1E293B; border-radius:4px;";
        emptyHint.textContent = "No ControlNet layers · Click + Add ControlNet to add one";
        layersCard.appendChild(emptyHint);
    }

    bank.controlnet_slots.forEach((slot, idx) => {
        const sCard = document.createElement("div");
        sCard.className = `ssg-pup-slot-card${slot.muted || !slot.enabled ? " muted" : ""}`;

        const topRow = document.createElement("div");
        topRow.className = "ssg-pup-row";
        const typeMeta = CN_TYPES.find(t => t.value === slot.type) || CN_TYPES[0];
        const titleEl = document.createElement("span");
        titleEl.style.cssText = `font-weight:800; color:${slot.muted ? "#64748B" : AW_BLUE};`;
        titleEl.textContent = `Layer ${idx + 1}: ${typeMeta.label}`;

        const actWrap = document.createElement("div");
        actWrap.style.cssText = "display:flex; align-items:center; gap:4px;";
        const muteBtn = document.createElement("button");
        muteBtn.className = "ssg-pup-btn";
        const isActive = slot.enabled && !slot.muted;
        muteBtn.textContent = isActive ? "ACTIVE" : "MUTED";
        muteBtn.style.cssText += `padding:1px 5px; font-size:9px; border-color:${isActive ? AW_EMERALD : "#F59E0B"}; color:${isActive ? AW_EMERALD : "#F59E0B"};`;
        muteBtn.onclick = () => {
            slot.muted = !slot.muted;
            slot.enabled = !slot.muted;
            ctx.node.onEngineStateSync();
            ctx.renderLeftRail();
            ctx.renderRightRail();
        };
        const delBtn = document.createElement("button");
        delBtn.className = "ssg-pup-btn";
        delBtn.textContent = "×";
        delBtn.style.cssText += "padding:1px 5px; font-size:10px; border-color:#EF4444; color:#EF4444;";
        delBtn.onclick = () => {
            bank.controlnet_slots.splice(idx, 1);
            ctx.node.onEngineStateSync();
            ctx.renderLeftRail();
            ctx.renderRightRail();
            ctx.bankCockpit.updateVisuals();
        };
        actWrap.appendChild(muteBtn);
        actWrap.appendChild(delBtn);
        topRow.appendChild(titleEl);
        topRow.appendChild(actWrap);
        sCard.appendChild(topRow);

        const tsRow = document.createElement("div");
        tsRow.className = "ssg-pup-row";
        const typeSel = document.createElement("select");
        typeSel.className = "ssg-pup-select";
        typeSel.style.flex = "1";
        for (const t of CN_TYPES) {
            const o = document.createElement("option");
            o.value = t.value; o.textContent = t.label;
            if (t.value === slot.type) o.selected = true;
            typeSel.appendChild(o);
        }
        typeSel.onchange = (e) => {
            slot.type = e.target.value;
            if (slot.type === "pose" && slot.source !== "asset") slot.source = "stage_canvas";
            ctx.node.onEngineStateSync();
            ctx.renderLeftRail();
            ctx.renderRightRail();
        };
        const srcSel = document.createElement("select");
        srcSel.className = "ssg-pup-select";
        srcSel.style.flex = "1";
        for (const sc of CN_SOURCES) {
            const o = document.createElement("option");
            o.value = sc.value; o.textContent = sc.label;
            if (sc.value === slot.source) o.selected = true;
            srcSel.appendChild(o);
        }
        srcSel.onchange = (e) => {
            slot.source = e.target.value;
            ctx.node.onEngineStateSync();
            ctx.renderLeftRail();
            ctx.renderRightRail();
        };
        tsRow.appendChild(typeSel);
        tsRow.appendChild(srcSel);
        sCard.appendChild(tsRow);

        const cnSel = document.createElement("select");
        cnSel.className = "ssg-pup-select";
        cnSel.style.width = "100%";
        const emptyOpt = document.createElement("option");
        emptyOpt.value = "";
        emptyOpt.textContent = rankedCns.length ? "-- Select ControlNet Model --" : "-- No ControlNets Installed --";
        cnSel.appendChild(emptyOpt);
        for (const item of rankedCns) {
            const o = document.createElement("option");
            o.value = item.value;
            o.textContent = item.label;
            if (item.value === slot.controlnet_name) o.selected = true;
            cnSel.appendChild(o);
        }
        if (slot.controlnet_name && !rankedCns.some(x => x.value === slot.controlnet_name)) {
            const customO = document.createElement("option");
            customO.value = slot.controlnet_name;
            customO.textContent = slot.controlnet_name;
            customO.selected = true;
            cnSel.appendChild(customO);
        }
        cnSel.onchange = (e) => {
            slot.controlnet_name = e.target.value;
            if (slot.controlnet_name) {
                saveControlNetPairing(ctx, slot.controlnet_name);
            }
            ctx.node.onEngineStateSync();
            ctx.bankCockpit.updateVisuals();
        };
        sCard.appendChild(cnSel);

        if (slot.source === "asset") {
            const assetSel = document.createElement("select");
            assetSel.className = "ssg-pup-select";
            assetSel.style.width = "100%";
            assetSel.innerHTML = `<option value="">-- Choose Library Asset --</option>`;
            for (const a of ctx.poseAssets) {
                const o = document.createElement("option");
                o.value = `${a.source}::${a.name}`;
                o.textContent = `[${a.source === "user" ? "MY" : "LIB"}] ${a.name}`;
                if (slot.asset_name === a.name && (!slot.asset_source || slot.asset_source === a.source)) o.selected = true;
                assetSel.appendChild(o);
            }
            assetSel.onchange = (e) => {
                const [src, ...rest] = String(e.target.value || "").split("::");
                slot.asset_source = src || "builtin";
                slot.asset_name = rest.join("::");
                ctx.node.onEngineStateSync();
            };
            sCard.appendChild(assetSel);
        }

        const mkSlotSlider = (lbl, field, min, max, step) => {
            const row = document.createElement("div");
            row.className = "ssg-pup-row";
            const lEl = document.createElement("span");
            lEl.style.cssText = "color:#94A3B8; width:40px; flex-shrink:0;";
            lEl.textContent = lbl;
            const rng = document.createElement("input");
            rng.type = "range"; rng.min = String(min); rng.max = String(max); rng.step = String(step);
            rng.value = String(Number(slot[field] ?? 0));
            rng.style.flex = "1";
            const valEl = document.createElement("span");
            valEl.style.cssText = `color:${AW_BLUE}; width:28px; text-align:right;`;
            valEl.textContent = Number(slot[field] ?? 0).toFixed(2);
            rng.oninput = (e) => {
                const nv = Number(e.target.value);
                slot[field] = nv;
                valEl.textContent = nv.toFixed(2);
                ctx.node.onEngineStateSync();
            };
            row.appendChild(lEl);
            row.appendChild(rng);
            row.appendChild(valEl);
            return row;
        };
        sCard.appendChild(mkSlotSlider("Str", "strength", 0.0, 2.0, 0.05));
        sCard.appendChild(mkSlotSlider("Start", "start_step", 0.0, 1.0, 0.05));
        sCard.appendChild(mkSlotSlider("End", "end_step", 0.0, 1.0, 0.05));

        if (slot.type === "canny" && slot.source === "image_ref") {
            const preRow = document.createElement("label");
            preRow.style.cssText = "display:flex; align-items:center; gap:5px; color:#94A3B8; font-size:9px; cursor:pointer;";
            const cb = document.createElement("input");
            cb.type = "checkbox";
            cb.checked = slot.auto_preprocess !== false;
            cb.onchange = () => { slot.auto_preprocess = cb.checked; ctx.node.onEngineStateSync(); };
            preRow.appendChild(cb);
            preRow.appendChild(document.createTextNode("Auto Canny Edge Extract"));
            sCard.appendChild(preRow);
        }
        layersCard.appendChild(sCard);
    });

    ctx.leftRail.appendChild(layersCard);
    const boxesCard = document.createElement("div");
    boxesCard.className = "ssg-pup-rail-card";
    boxesCard.innerHTML = `<div class="ssg-pup-rail-header"><span>STAGE BOX LAYERS</span></div>`;

    const orderedBoxes = [...(bank.boxes || [])].sort((a, b) => Number(a.id) - Number(b.id));
    for (const box of orderedBoxes) {
        const bid = Number(box.id);
        const col = BOX_PALETTE[bid] || "#FFFFFF";
        const isSel = Number(bank.active_box || 0) === bid;

        const row = document.createElement("div");
        row.style.cssText = `display:flex; align-items:center; gap:5px; padding:4px 5px; border-radius:4px; background:${isSel ? "rgba(0,229,255,0.10)" : "#0B0F15"}; border:1px solid ${isSel ? col : "#1E293B"}; font-family:monospace; font-size:10px; cursor:pointer;`;
        row.onclick = () => {
            bank.active_box = bid;
            ctx.renderCenterCanvas();
            ctx.renderLeftRail();
            ctx.renderPoseLibrary();
        };

        const badge = document.createElement("span");
        badge.style.cssText = `background:${col}; color:#000000; font-weight:900; font-size:9px; padding:1px 4px; border-radius:2px; flex-shrink:0;`;
        badge.textContent = bid === 0 ? "G" : BOX_LABELS[bid];

        const nameEl = document.createElement("span");
        nameEl.style.cssText = `flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:${box.pose_file ? "#F1F5F9" : "#64748B"};`;
        nameEl.title = box.pose_file || "No pose assigned";
        nameEl.textContent = box.pose_file ? box.pose_file : (bid === 0 ? "Global (BG) — empty" : `Box ${BOX_LABELS[bid]} — empty`);

        row.appendChild(badge);
        row.appendChild(nameEl);

        const enabledMods = Object.entries(box.modalities && typeof box.modalities === "object" ? box.modalities : {})
            .filter(([, cfg]) => cfg && cfg.enabled && cfg.file)
            .map(([mk]) => mk);
        if (enabledMods.length > 0) {
            const modBadge = document.createElement("span");
            modBadge.style.cssText = "font-size:8px; font-weight:800; color:#00E1FF; background:rgba(0,225,255,0.12); border:1px solid rgba(0,225,255,0.35); border-radius:2px; padding:0 3px; flex-shrink:0;";
            modBadge.textContent = enabledMods.map(m => getModalityMeta(m).short).join("+");
            modBadge.title = `Active Modalities: ${enabledMods.map(m => getModalityMeta(m).label).join(", ")}`;
            row.appendChild(modBadge);
        }

        if (bid > 0) {
            const depthSel = document.createElement("select");
            depthSel.className = "ssg-pup-select";
            depthSel.style.cssText += "padding:1px 3px; font-size:9px; width:44px;";
            for (const d of DEPTH_OPTIONS) {
                const o = document.createElement("option");
                o.value = d; o.textContent = d;
                if ((box.depth || "FG") === d) o.selected = true;
                depthSel.appendChild(o);
            }
            depthSel.onclick = (e) => e.stopPropagation();
            depthSel.onchange = (e) => {
                e.stopPropagation();
                box.depth = e.target.value;
                box.z_index = DEPTH_TO_ZINDEX[box.depth] ?? 30;
                ctx.node.onEngineStateSync();
                ctx.node.pushBoxesToBus();
                ctx.renderCenterCanvas();
            };
            row.appendChild(depthSel);
        }

        if (box.pose_file) {
            const clrBtn = document.createElement("button");
            clrBtn.className = "ssg-pup-btn";
            clrBtn.textContent = "×";
            clrBtn.title = "Clear assigned pose";
            clrBtn.style.cssText += "padding:0 4px; font-size:10px; border-color:#EF4444; color:#EF4444;";
            clrBtn.onclick = (e) => {
                e.stopPropagation();
                box.pose_file = "";
                box.modalities = {};
                ctx.node.onEngineStateSync();
                ctx.node.pushBoxesToBus();
                ctx.renderCenterCanvas();
                ctx.renderLeftRail();
                ctx.renderPoseLibrary();
                ctx.bankCockpit.updateVisuals();
            };
            row.appendChild(clrBtn);
        }

        boxesCard.appendChild(row);
    }
    ctx.leftRail.appendChild(boxesCard);
}

export function getVisibleTiers(ctx) {
    const map = new Map();
    for (const t of (Array.isArray(ctx.poseTiers) ? ctx.poseTiers : [])) {
        const tid = String(t?.id || "").trim().toLowerCase();
        if (!tid) continue;
        if (!ctx.showNsfwPoses && (t.is_nsfw || tid.includes("nsfw"))) continue;
        map.set(tid, { id: tid, label: formatPoseCategoryLabel(tid, t.label), is_nsfw: Boolean(t.is_nsfw || tid.includes("nsfw")), count: Number(t.count || 0) });
    }
    if (map.size === 0) {
        for (const a of ctx.poseAssets) {
            if (!ctx.showNsfwPoses && isPoseAssetNsfw(a)) continue;
            const tid = String(a?.tier || "").trim().toLowerCase();
            if (!tid) continue;
            if (!map.has(tid)) map.set(tid, { id: tid, label: formatPoseCategoryLabel(tid), is_nsfw: tid.includes("nsfw") || isPoseAssetNsfw(a), count: 0 });
            map.get(tid).count += 1;
        }
    }
    return [...map.values()].filter(t => t.count > 0);
}

export function getVisibleModalities(ctx) {
    const counts = new Map();
    for (const a of ctx.poseAssets) {
        if (!ctx.showNsfwPoses && isPoseAssetNsfw(a)) continue;
        if (ctx.activeTier === "user" && a.source !== "user") continue;
        if (ctx.activeTier !== "all" && ctx.activeTier !== "user" && String(a.tier || "").toLowerCase() !== ctx.activeTier) continue;
        const mod = String(a.modality || "").trim().toLowerCase();
        if (!mod) continue;
        counts.set(mod, (counts.get(mod) || 0) + 1);
    }
    return [...counts.entries()]
        .map(([id, count]) => ({ id, label: getModalityMeta(id).label, count }))
        .sort((a, b) => {
            const ia = MODALITY_ORDER.indexOf(a.id);
            const ib = MODALITY_ORDER.indexOf(b.id);
            return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.label.localeCompare(b.label);
        });
}

export function getVisiblePoseCategories(ctx) {
    const byId = new Map();
    for (const asset of ctx.poseAssets) {
        if (!ctx.showNsfwPoses && isPoseAssetNsfw(asset)) continue;
        if (ctx.activeTier === "user" && asset.source !== "user") continue;
        if (ctx.activeTier !== "all" && ctx.activeTier !== "user" && String(asset.tier || "").toLowerCase() !== ctx.activeTier) continue;
        if (ctx.activeModality !== "all" && String(asset.modality || "").toLowerCase() !== ctx.activeModality) continue;
        const cid = String(asset?.category || "").trim().toLowerCase();
        if (!cid) continue;
        if (!byId.has(cid)) {
            byId.set(cid, {
                id: cid,
                label: formatPoseCategoryLabel(cid, asset.display_category),
                is_nsfw: cid.includes("nsfw") || isPoseAssetNsfw(asset),
                count: 0
            });
        }
        byId.get(cid).count += 1;
    }
    return [...byId.values()].filter(e => e.count > 0).sort((a, b) => {
        if (a.is_nsfw !== b.is_nsfw) return a.is_nsfw ? 1 : -1;
        return a.label.localeCompare(b.label);
    });
}

export function renderModalityStackBar(ctx, activeBox, activeBoxId) {
    if (!activeBox || !activeBox.pose_file) return null;
    const matchedAsset = findPoseAssetForBox(ctx.poseAssets, activeBox);
    if (matchedAsset && (!activeBox.modalities || Object.keys(activeBox.modalities).length === 0)) {
        activeBox.modalities = buildModalitiesForAsset(matchedAsset, null);
    }
    const modsObj = activeBox.modalities && typeof activeBox.modalities === "object" ? activeBox.modalities : {};
    const modKeys = Object.keys(modsObj).sort((a, b) => {
        const ia = MODALITY_ORDER.indexOf(a);
        const ib = MODALITY_ORDER.indexOf(b);
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
    });
    if (modKeys.length === 0) return null;

    const bar = document.createElement("div");
    bar.className = "ssg-pup-mod-bar";
    const head = document.createElement("span");
    head.style.cssText = `color:${AW_BLUE}; font-weight:800; letter-spacing:0.04em;`;
    head.textContent = `${activeBoxId === 0 ? "GLOBAL" : "BOX " + BOX_LABELS[activeBoxId]} STACK:`;
    bar.appendChild(head);

    for (const mk of modKeys) {
        const cfg = modsObj[mk];
        const meta = getModalityMeta(mk);
        const pill = document.createElement("div");
        pill.className = `ssg-pup-mod-pill${cfg.enabled ? " active" : ""}`;
        pill.title = `${meta.label}: ${cfg.file || "missing"}`;

        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = Boolean(cfg.enabled);
        cb.style.accentColor = meta.color;
        cb.onchange = () => {
            cfg.enabled = cb.checked;
            ctx.node.onEngineStateSync();
            ctx.node.pushBoxesToBus();
            ctx.renderCenterCanvas();
            ctx.renderLeftRail();
            ctx.renderPoseLibrary();
        };

        const lbl = document.createElement("span");
        lbl.style.cssText = `font-weight:700; color:${cfg.enabled ? meta.color : "#64748B"}; cursor:pointer;`;
        lbl.textContent = meta.label;
        lbl.onclick = () => { cb.checked = !cb.checked; cb.onchange(); };

        const rng = document.createElement("input");
        rng.type = "range";
        rng.min = "0.0";
        rng.max = "1.5";
        rng.step = "0.05";
        rng.value = String(Number(cfg.strength ?? meta.strength));
        rng.disabled = !cfg.enabled;

        const num = document.createElement("span");
        num.style.cssText = "color:#94A3B8; width:26px; text-align:right; font-size:9px;";
        num.textContent = Number(cfg.strength ?? meta.strength).toFixed(2);
        rng.oninput = (e) => {
            const nv = Number(e.target.value);
            cfg.strength = nv;
            num.textContent = nv.toFixed(2);
            ctx.node.onEngineStateSync();
        };

        pill.appendChild(cb);
        pill.appendChild(lbl);
        pill.appendChild(rng);
        pill.appendChild(num);
        bar.appendChild(pill);
    }

    if (modKeys.length > 1) {
        const allOn = modKeys.every(k => modsObj[k]?.enabled);
        const stackBtn = document.createElement("button");
        stackBtn.className = "ssg-pup-btn";
        stackBtn.textContent = allOn ? "Primary Only" : "Stack All";
        stackBtn.style.cssText += `padding:1px 6px; font-size:9px; border-color:${allOn ? "#64748B" : AW_EMERALD}; color:${allOn ? "#CBD5E1" : AW_EMERALD};`;
        stackBtn.onclick = () => {
            const primaryMod = String(matchedAsset?.modality || modKeys[0]).toLowerCase();
            for (const k of modKeys) {
                modsObj[k].enabled = allOn ? (k === primaryMod) : true;
            }
            ctx.node.onEngineStateSync();
            ctx.node.pushBoxesToBus();
            ctx.renderCenterCanvas();
            ctx.renderLeftRail();
            ctx.renderPoseLibrary();
        };
        bar.appendChild(stackBtn);
    }
    return bar;
}

export async function uploadPoseFilesForBox(ctx, fileList, activeBoxId, onProgress) {
    const files = Array.from(fileList || []).filter(f => f && /\.(png|jpe?g|webp)$/i.test(f.name || ""));
    if (files.length === 0) return;
    let okCount = 0;
    let failCount = 0;
    let lastAsset = null;
    let lastErr = "";
    try {
        for (let i = 0; i < files.length; i++) {
            if (onProgress) onProgress(`Converting ${i + 1}/${files.length} (${ctx.convertMode.toUpperCase()})...`);
            const fd = new FormData();
            fd.append("file", files[i]);
            fd.append("convert_mode", ctx.convertMode);
            fd.append("tier", ctx.uploadTier);
            const resp = await fetch("/ssg/puppeteer/upload_pose", { method: "POST", body: fd });
            const payload = await resp.json();
            if (resp.ok && payload?.status === "success" && payload.asset) {
                okCount += 1;
                lastAsset = payload.asset;
            } else {
                failCount += 1;
                lastErr = payload?.error || "Unknown server error";
            }
        }
        if (okCount > 0) {
            await ctx.fetchPoseAssets();
            if (lastAsset) {
                const targetBox = ctx.ensureBox(activeBoxId);
                targetBox.pose_file = lastAsset.name;
                targetBox.pose_source = "user";
                targetBox.modalities = buildModalitiesForAsset(lastAsset, null);
                if (ctx.uploadTier === "NSFW") {
                    ctx.showNsfwPoses = true;
                    ctx.node.properties = ctx.node.properties || {};
                    ctx.node.properties.pose_lib_show_nsfw = true;
                }
                ctx.node.onEngineStateSync();
                ctx.node.pushBoxesToBus();
            }
            ctx.batchConvertStatus = `Imported ${okCount} ${ctx.convertMode.toUpperCase()} file${okCount === 1 ? "" : "s"} into ${ctx.uploadTier}/${ctx.convertMode}${failCount ? ` (${failCount} failed)` : ""}.`;
            ctx.renderAll();
        } else {
            ctx.batchConvertStatus = `Upload failed: ${lastErr || "No valid images processed."}`;
            ctx.renderPoseLibrary();
        }
    } catch (err) {
        console.error("[SSG Puppeteer] Pose upload error:", err);
        ctx.batchConvertStatus = `Upload error: ${err?.message || err}`;
        ctx.renderPoseLibrary();
    }
}

export function renderPoseImportControlsRow(ctx, activeBoxId) {
    const importRow = document.createElement("div");
    importRow.className = "ssg-pup-import-row";

    const modeLbl = document.createElement("span");
    modeLbl.style.cssText = `color:${AW_BLUE}; font-weight:800;`;
    modeLbl.textContent = "DROP TYPE:";

    const dropModalities = [
        { value: "dwpose", label: "DWPose" },
        { value: "depth", label: "Depth" },
        { value: "canny", label: "Canny" },
        { value: "lineart", label: "LineArt" }
    ];
    const modeSelect = document.createElement("select");
    modeSelect.className = "ssg-pup-select";
    modeSelect.title = "Pick the asset modality first before dropping or picking files";
    for (const dm of dropModalities) {
        const opt = document.createElement("option");
        opt.value = dm.value;
        opt.textContent = dm.label;
        if (ctx.convertMode === dm.value) opt.selected = true;
        modeSelect.appendChild(opt);
    }

    const tierSelect = document.createElement("select");
    tierSelect.className = "ssg-pup-select";
    tierSelect.title = "Target user folder tier (SFW or NSFW)";
    tierSelect.innerHTML = `<option value="SFW" ${ctx.uploadTier === "SFW" ? "selected" : ""}>SFW</option><option value="NSFW" ${ctx.uploadTier === "NSFW" ? "selected" : ""}>NSFW</option>`;
    tierSelect.onchange = (e) => { ctx.uploadTier = e.target.value === "NSFW" ? "NSFW" : "SFW"; };

    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.accept = "image/png,image/jpeg,image/webp";
    fileInput.multiple = true;
    fileInput.style.display = "none";

    const dropZone = document.createElement("div");
    dropZone.className = "ssg-pup-dropzone";
    const updateDropLabel = () => {
        const mLabel = (dropModalities.find(d => d.value === ctx.convertMode) || dropModalities[0]).label;
        dropZone.textContent = `⬇ Drop ${mLabel} file(s) here or click to browse`;
    };
    updateDropLabel();
    modeSelect.onchange = (e) => {
        ctx.convertMode = e.target.value || "dwpose";
        updateDropLabel();
    };

    const handleFiles = async (fileList) => {
        dropZone.style.pointerEvents = "none";
        try {
            await uploadPoseFilesForBox(ctx, fileList, activeBoxId, (msg) => { dropZone.textContent = msg; });
        } finally {
            fileInput.value = "";
            dropZone.style.pointerEvents = "auto";
            updateDropLabel();
        }
    };
    dropZone.onclick = () => fileInput.click();
    dropZone.addEventListener("dragenter", (e) => { e.preventDefault(); e.stopPropagation(); dropZone.classList.add("drag-over"); });
    dropZone.addEventListener("dragover", (e) => { e.preventDefault(); e.stopPropagation(); dropZone.classList.add("drag-over"); });
    dropZone.addEventListener("dragleave", (e) => { e.preventDefault(); e.stopPropagation(); dropZone.classList.remove("drag-over"); });
    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove("drag-over");
        handleFiles(e.dataTransfer?.files);
    });
    fileInput.onchange = () => handleFiles(fileInput.files);

    importRow.appendChild(modeLbl);
    importRow.appendChild(modeSelect);
    importRow.appendChild(tierSelect);
    importRow.appendChild(dropZone);
    importRow.appendChild(fileInput);
    return importRow;
}

export function renderPoseImportPanel(ctx, activeBoxId) {
    const importPanel = document.createElement("div");
    importPanel.className = "ssg-pup-import-panel";

    const importRow = renderPoseImportControlsRow(ctx, activeBoxId);

    const batchBtn = document.createElement("button");
    batchBtn.className = "ssg-pup-btn";
    batchBtn.textContent = "⚡ Convert User Folder";
    batchBtn.title = "Batch-convert pre-sorted files inside your SFW/NSFW modality folders to RGBA PNG";
    batchBtn.style.cssText += `border-color:${AW_BLUE}; color:${AW_BLUE}; background:rgba(0,225,255,0.12);`;
    batchBtn.onclick = async () => {
        batchBtn.disabled = true;
        batchBtn.textContent = "Converting Folder...";
        try {
            const resp = await fetch("/ssg/puppeteer/batch_convert_user_folders", { method: "POST" });
            const payload = await resp.json();
            if (resp.ok && payload?.status === "success") {
                if (payload.user_poses_dir) ctx.userPosesDir = payload.user_poses_dir;
                const pCnt = Number(payload.processed || 0);
                const sCnt = Number(payload.skipped || 0);
                const eCnt = Number(payload.errors || 0);
                ctx.batchConvertStatus = `User Folder Converted: ${pCnt} processed · ${sCnt} already clean${eCnt ? ` · ${eCnt} errors` : ""}.`;
                await ctx.fetchPoseAssets();
                ctx.renderAll();
            } else {
                ctx.batchConvertStatus = `Batch convert failed: ${payload?.error || "Unknown server error"}`;
                ctx.renderPoseLibrary();
            }
        } catch (err) {
            console.error("[SSG Puppeteer] Batch convert error:", err);
            ctx.batchConvertStatus = `Batch convert error: ${err?.message || err}`;
            ctx.renderPoseLibrary();
        } finally {
            batchBtn.disabled = false;
            batchBtn.textContent = "⚡ Convert User Folder";
        }
    };
    importRow.appendChild(batchBtn);
    importPanel.appendChild(importRow);

    const helpBox = document.createElement("div");
    helpBox.className = "ssg-pup-import-help";
    const resolvedPath = ctx.userPosesDir || "ComfyUI/user/ssg_suite/poses";
    const pathRow = document.createElement("div");
    pathRow.className = "ssg-pup-path-row";
    const pathLbl = document.createElement("span");
    pathLbl.style.color = "#CBD5E1";
    pathLbl.textContent = "User Pose Folders:";
    const pathCode = document.createElement("code");
    pathCode.className = "ssg-pup-path-code";
    pathCode.textContent = resolvedPath;
    const copyPathBtn = document.createElement("button");
    copyPathBtn.className = "ssg-pup-btn";
    copyPathBtn.textContent = "Copy Path";
    copyPathBtn.style.cssText += "padding:1px 5px; font-size:9px;";
    copyPathBtn.onclick = async () => {
        try {
            await navigator.clipboard.writeText(resolvedPath);
            copyPathBtn.textContent = "Copied ✓";
        } catch (_) {}
    };
    const subHint = document.createElement("span");
    subHint.style.color = "#64748B";
    subHint.textContent = "(SFW & NSFW → dwpose / depth / canny / lineart)";
    pathRow.appendChild(pathLbl);
    pathRow.appendChild(pathCode);
    pathRow.appendChild(copyPathBtn);
    pathRow.appendChild(subHint);
    helpBox.appendChild(pathRow);

    const tipLine = document.createElement("div");
    tipLine.innerHTML = `<b style="color:#E2E8F0;">1)</b> Pick a type above &amp; drop files for that one type, or <b style="color:#E2E8F0;">2)</b> Pre-sort multi-type packs into the <b style="color:#00E1FF;">SFW/NSFW</b> modality subfolders and click <b style="color:#00E1FF;">Convert User Folder</b>.`;
    helpBox.appendChild(tipLine);

    if (ctx.batchConvertStatus) {
        const statusLine = document.createElement("div");
        statusLine.style.cssText = `color:${AW_EMERALD}; font-weight:700;`;
        statusLine.textContent = ctx.batchConvertStatus;
        helpBox.appendChild(statusLine);
    }
    importPanel.appendChild(helpBox);
    return importPanel;
}

export function renderPoseLibrary(ctx) {
    ctx.libraryBottomBay.innerHTML = "";
    const bank = ctx.node.getActiveBank();
    const activeBoxId = Number(bank.active_box || 0);
    const activeBox = ctx.getBoxById(activeBoxId);

    const visibleTiers = getVisibleTiers(ctx);
    if (ctx.activeTier !== "all" && ctx.activeTier !== "user" && !visibleTiers.some(t => t.id === ctx.activeTier)) ctx.activeTier = "all";
    const visibleModalities = getVisibleModalities(ctx);
    if (ctx.activeModality !== "all" && !visibleModalities.some(m => m.id === ctx.activeModality)) ctx.activeModality = "all";
    const visibleCategories = getVisiblePoseCategories(ctx);
    if (ctx.activeFilter !== "all" && !visibleCategories.some(c => c.id === ctx.activeFilter)) ctx.activeFilter = "all";

    const toolbar = document.createElement("div");
    toolbar.style.cssText = "display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:6px; flex-shrink:0;";
    const filterWrap = document.createElement("div");
    filterWrap.style.cssText = "display:flex; align-items:center; gap:4px; flex-wrap:wrap;";

    const addChip = (label, isSel, onClick, accent = AW_BLUE, title = "") => {
        const btn = document.createElement("button");
        btn.className = "ssg-pup-btn";
        btn.textContent = label;
        if (title) btn.title = title;
        btn.style.borderColor = isSel ? accent : "#2A3444";
        btn.style.color = isSel ? accent : "#94A3B8";
        btn.style.background = isSel ? `${accent}22` : "#131922";
        btn.onclick = onClick;
        filterWrap.appendChild(btn);
    };

    addChip("All", ctx.activeTier === "all" && ctx.activeModality === "all" && ctx.activeFilter === "all", () => {
        ctx.activeTier = "all"; ctx.activeModality = "all"; ctx.activeFilter = "all"; ctx.renderPoseLibrary();
    });
    addChip("My Poses", ctx.activeTier === "user", () => {
        ctx.activeTier = "user"; ctx.activeModality = "all"; ctx.activeFilter = "all"; ctx.renderPoseLibrary();
    }, AW_EMERALD);

    for (const t of visibleTiers) {
        addChip(`${t.label} (${t.count})`, ctx.activeTier === t.id, () => {
            ctx.activeTier = ctx.activeTier === t.id ? "all" : t.id;
            ctx.activeFilter = "all";
            ctx.renderPoseLibrary();
        }, t.is_nsfw ? "#F87171" : AW_BLUE, `Tier: ${t.label} (${t.count})`);
    }

    if (visibleModalities.length > 0) {
        const modSel = document.createElement("select");
        modSel.className = "ssg-pup-select";
        modSel.style.maxWidth = "130px";
        if (ctx.activeModality !== "all") { modSel.style.borderColor = AW_BLUE; modSel.style.color = AW_BLUE; }
        modSel.innerHTML = `<option value="all">Modality (${visibleModalities.length})</option>`;
        for (const m of visibleModalities) {
            const o = document.createElement("option");
            o.value = m.id;
            o.textContent = `${m.label} (${m.count})`;
            if (ctx.activeModality === m.id) o.selected = true;
            modSel.appendChild(o);
        }
        modSel.onchange = (e) => { ctx.activeModality = e.target.value || "all"; ctx.renderPoseLibrary(); };
        filterWrap.appendChild(modSel);
    }

    if (visibleCategories.length > 6) {
        const catSelect = document.createElement("select");
        catSelect.className = "ssg-pup-select";
        catSelect.style.maxWidth = "170px";
        if (ctx.activeFilter !== "all") { catSelect.style.borderColor = AW_BLUE; catSelect.style.color = AW_BLUE; }
        catSelect.innerHTML = `<option value="all">Folders (${visibleCategories.length})</option>`;
        for (const cat of visibleCategories) {
            const opt = document.createElement("option");
            opt.value = cat.id;
            opt.textContent = `${cat.label} (${cat.count})`;
            if (ctx.activeFilter === cat.id) opt.selected = true;
            catSelect.appendChild(opt);
        }
        catSelect.onchange = (e) => { ctx.activeFilter = e.target.value || "all"; ctx.renderPoseLibrary(); };
        filterWrap.appendChild(catSelect);
    } else {
        for (const cat of visibleCategories) {
            addChip(cat.label, ctx.activeFilter === cat.id, () => {
                ctx.activeFilter = ctx.activeFilter === cat.id ? "all" : cat.id;
                ctx.renderPoseLibrary();
            }, cat.is_nsfw ? "#F87171" : AW_BLUE, `${cat.label} (${cat.count})`);
        }
    }

    const nsfwBtn = document.createElement("button");
    nsfwBtn.className = "ssg-pup-btn";
    nsfwBtn.textContent = ctx.showNsfwPoses ? "NSFW" : "SFW";
    nsfwBtn.title = ctx.showNsfwPoses
        ? "Pose Library NSFW Mode ON — Click to switch back to SFW only"
        : "Pose Library SFW Mode (Default) — Click to reveal NSFW pose categories & thumbnails";
    nsfwBtn.style.borderColor = ctx.showNsfwPoses ? "#EF4444" : "rgba(34,197,94,0.55)";
    nsfwBtn.style.color = ctx.showNsfwPoses ? "#FCA5A5" : "#4ADE80";
    nsfwBtn.style.background = ctx.showNsfwPoses ? "rgba(239,68,68,0.20)" : "rgba(34,197,94,0.12)";
    nsfwBtn.onclick = () => {
        ctx.showNsfwPoses = !ctx.showNsfwPoses;
        ctx.node.properties = ctx.node.properties || {};
        ctx.node.properties.pose_lib_show_nsfw = ctx.showNsfwPoses;
        if (!ctx.showNsfwPoses) {
            if (ctx.activeTier.includes("nsfw")) ctx.activeTier = "all";
            if (ctx.activeFilter.includes("nsfw")) ctx.activeFilter = "all";
        }
        ctx.renderPoseLibrary();
    };
    filterWrap.appendChild(nsfwBtn);

    const searchInput = document.createElement("input");
    searchInput.type = "text";
    searchInput.className = "ssg-pup-input";
    searchInput.placeholder = "Search tier / folder / pose...";
    searchInput.value = ctx.searchQuery;
    searchInput.style.width = "165px";
    searchInput.oninput = (e) => { ctx.searchQuery = e.target.value || ""; renderThumbGrid(); };
    filterWrap.appendChild(searchInput);

    const refreshBtn = document.createElement("button");
    refreshBtn.className = "ssg-pup-btn";
    refreshBtn.textContent = "↻";
    refreshBtn.title = "Rescan data/assets/poses/ folder tree live";
    refreshBtn.onclick = async () => {
        refreshBtn.disabled = true;
        await ctx.fetchPoseAssets();
        ctx.renderPoseLibrary();
    };
    filterWrap.appendChild(refreshBtn);

    toolbar.appendChild(filterWrap);
    ctx.libraryBottomBay.appendChild(toolbar);

    const modStackBar = renderModalityStackBar(ctx, activeBox, activeBoxId);
    if (modStackBar) ctx.libraryBottomBay.appendChild(modStackBar);

    const scrollWrap = document.createElement("div");
    scrollWrap.style.cssText = "flex:1; min-height:0; overflow-y:auto; padding-right:2px;";
    const grid = document.createElement("div");
    grid.className = "ssg-pup-thumb-grid";
    scrollWrap.appendChild(grid);
    ctx.libraryBottomBay.appendChild(scrollWrap);

    if (typeof ctx._cleanupThumbScroll === "function") {
        ctx._cleanupThumbScroll();
        ctx._cleanupThumbScroll = null;
    }

    let currentFiltered = [];
    let renderedCount = 0;
    let isAppending = false;
    let thumbObserver = null;
    let sentinelEl = null;

    const detachObserver = () => {
        if (thumbObserver) {
            thumbObserver.disconnect();
            thumbObserver = null;
        }
        if (sentinelEl && sentinelEl.parentNode) {
            sentinelEl.parentNode.removeChild(sentinelEl);
        }
        sentinelEl = null;
    };

    const appendNextBatch = (batchSize = NEXT_THUMB_BATCH) => {
        if (isAppending || renderedCount >= currentFiltered.length) return;
        isAppending = true;
        try {
            const autoCn = resolveAutoControlNetFromScan(ctx.scanData);
            const end = Math.min(currentFiltered.length, renderedCount + batchSize);
            const frag = document.createDocumentFragment();
            for (let i = renderedCount; i < end; i++) {
                frag.appendChild(buildThumbCard(currentFiltered[i], autoCn));
            }
            if (sentinelEl && sentinelEl.parentNode === grid) {
                grid.insertBefore(frag, sentinelEl);
            } else {
                grid.appendChild(frag);
            }
            renderedCount = end;
            if (renderedCount >= currentFiltered.length) {
                detachObserver();
            } else if (sentinelEl) {
                sentinelEl.textContent = `Showing ${renderedCount} / ${currentFiltered.length} poses…`;
            }
        } finally {
            isAppending = false;
        }
    };

    const observeSentinel = () => {
        detachObserver();
        if (renderedCount >= currentFiltered.length) return;
        sentinelEl = document.createElement("div");
        sentinelEl.className = "ssg-pup-thumb-sentinel";
        sentinelEl.style.cssText = "grid-column:1/-1; height:22px; display:flex; align-items:center; justify-content:center; font-family:monospace; font-size:9px; color:#64748B; pointer-events:none;";
        sentinelEl.textContent = `Showing ${renderedCount} / ${currentFiltered.length} poses…`;
        grid.appendChild(sentinelEl);
        if (typeof IntersectionObserver === "function") {
            thumbObserver = new IntersectionObserver((entries) => {
                if (entries.some(e => e.isIntersecting)) appendNextBatch(NEXT_THUMB_BATCH);
            }, { root: scrollWrap, rootMargin: "200px 0px", threshold: 0.01 });
            thumbObserver.observe(sentinelEl);
        }
    };

    const onScrollCheck = () => {
        if (renderedCount >= currentFiltered.length) return;
        if (scrollWrap.scrollHeight - scrollWrap.scrollTop - scrollWrap.clientHeight < 220) {
            appendNextBatch(NEXT_THUMB_BATCH);
        }
    };
    scrollWrap.addEventListener("scroll", onScrollCheck, { passive: true });
    ctx._cleanupThumbScroll = () => {
        detachObserver();
        scrollWrap.removeEventListener("scroll", onScrollCheck);
    };

    function buildThumbCard(asset, autoCn) {
        const card = document.createElement("div");
        const isAssigned = Boolean(activeBox && activeBox.pose_file === asset.name && (!activeBox.pose_source || activeBox.pose_source === asset.source));
        const assetCatLabel = formatPoseCategoryLabel(asset.category, asset.display_category);
        const assetNsfw = isPoseAssetNsfw(asset);
        const sibKeys = Object.keys(asset.siblings && typeof asset.siblings === "object" ? asset.siblings : {});
        const sibHint = sibKeys.length > 0 ? `\nStackable siblings: ${sibKeys.map(k => getModalityMeta(k).label).join(", ")}` : "";
        card.className = `ssg-pup-thumb-card${isAssigned ? " active" : ""}`;
        card.title = `${asset.name} (${asset.tier || asset.source} / ${assetCatLabel})${sibHint}\nClick to assign to ${activeBoxId === 0 ? "Global" : "Box " + BOX_LABELS[activeBoxId]}`;

        const imgWrap = document.createElement("div");
        imgWrap.className = "ssg-pup-thumb-img-wrap";
        const img = document.createElement("img");
        img.loading = "lazy";
        img.decoding = "async";
        img.src = `/ssg/puppeteer/thumb?name=${encodeURIComponent(asset.name)}&source=${encodeURIComponent(asset.source)}`;
        img.alt = asset.label || asset.name;
        imgWrap.appendChild(img);

            if (asset.modality) {
                const modMeta = getModalityMeta(asset.modality);
                const mBadge = document.createElement("span");
                mBadge.className = "ssg-pup-thumb-mod";
                mBadge.textContent = modMeta.short;
                mBadge.style.color = modMeta.color;
                mBadge.style.borderColor = `${modMeta.color}66`;
                imgWrap.appendChild(mBadge);
            }

            const badge = document.createElement("span");
            badge.className = "ssg-pup-thumb-src";
            badge.textContent = asset.source === "user" ? "MY" : (assetNsfw ? "NSFW" : (asset.tier ? String(asset.tier).slice(0, 4).toUpperCase() : "LIB"));
            badge.style.color = asset.source === "user" ? AW_EMERALD : (assetNsfw ? "#F87171" : AW_BLUE);
            imgWrap.appendChild(badge);

            if (sibKeys.length > 0) {
                const sBadge = document.createElement("span");
                sBadge.className = "ssg-pup-thumb-sibs";
                sBadge.textContent = `+${sibKeys.length}`;
                sBadge.title = `Includes ${sibKeys.map(k => getModalityMeta(k).label).join(" + ")}`;
                imgWrap.appendChild(sBadge);
            }

            if (String(asset.modality || "").toLowerCase() === "depth" && asset.multi_safe === false) {
                const solidBadge = document.createElement("span");
                solidBadge.className = "ssg-pup-thumb-solid";
                solidBadge.textContent = "SOLID";
                solidBadge.title = "Solid background — may clip overlapping poses.";
                imgWrap.appendChild(solidBadge);
            }

            const lbl = document.createElement("div");
            lbl.className = "ssg-pup-thumb-label";
            lbl.textContent = asset.label || asset.name;

            card.appendChild(imgWrap);
            card.appendChild(lbl);

        card.onclick = () => {
            const targetBox = ctx.ensureBox(activeBoxId);
            targetBox.pose_file = asset.name;
            targetBox.pose_source = asset.source;
            targetBox.modalities = buildModalitiesForAsset(asset, targetBox.modalities);
            if (Array.isArray(bank.controlnet_slots) && bank.controlnet_slots.length > 0) {
                const firstSlot = bank.controlnet_slots[0];
                if (firstSlot && !firstSlot.controlnet_name && autoCn) {
                    firstSlot.controlnet_name = autoCn;
                }
            }
            ctx.node.onEngineStateSync();
            ctx.node.pushBoxesToBus();
            ctx.renderCenterCanvas();
            ctx.renderLeftRail();
            ctx.renderPoseLibrary();
            ctx.bankCockpit.updateVisuals();
        };
        return card;
    }

    function renderThumbGrid() {
        detachObserver();
        grid.innerHTML = "";
        scrollWrap.scrollTop = 0;
        renderedCount = 0;

        const qTrim = ctx.searchQuery.trim();
        const explicitNsfwQuery = /\bnsfw\b/i.test(qTrim);

        let filtered = ctx.poseAssets.filter(asset => {
            if (!ctx.showNsfwPoses && !explicitNsfwQuery && isPoseAssetNsfw(asset)) return false;
            if (ctx.activeTier === "user") {
                if (asset.source !== "user") return false;
            } else if (ctx.activeTier !== "all") {
                if (String(asset.tier || "").toLowerCase() !== ctx.activeTier) return false;
            }
            if (ctx.activeModality !== "all") {
                if (String(asset.modality || "").toLowerCase() !== ctx.activeModality) return false;
            }
            if (ctx.activeFilter !== "all") {
                if (String(asset.category || "").toLowerCase() !== ctx.activeFilter) return false;
            }
            return true;
        });

        if (qTrim) {
            filtered = waterfallSearchPoses(filtered, qTrim);
        }

        currentFiltered = filtered;

        if (filtered.length === 0) {
            const empty = document.createElement("div");
            empty.style.cssText = "grid-column:1/-1; padding:18px; text-align:center; font-family:monospace; font-size:11px; color:#64748B; border:1px dashed #1E293B; border-radius:4px;";
            empty.textContent = ctx.poseAssets.length === 0
                ? "No poses found yet. Pick a modality and drop files above, or pre-sort packs into your SFW/NSFW user folders and click 'Convert User Folder'."
                : "No poses match the active filter / waterfall search query.";
            grid.appendChild(empty);
            return;
        }

        appendNextBatch(INITIAL_THUMB_BATCH);
        observeSentinel();
    }

    renderThumbGrid();
}

export async function runStagingCreate(savedParentDir) {
    const resp = await fetch("/ssg/puppeteer/create_staging_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ initial_dir: savedParentDir || "" })
    });
    return { ok: resp.ok, data: await resp.json() };
}

export async function runStagingConvert(node, savedParentDir) {
    const resp = await fetch("/ssg/puppeteer/convert_staging_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            parent_dir: savedParentDir,
            delete_after: Boolean(node.properties?.delete_staging_after_convert)
        })
    });
    return { ok: resp.ok, data: await resp.json() };
}

export function renderConversionCard(ctx) {
    const convCard = document.createElement("div");
    convCard.className = "ssg-pup-rail-card";
    convCard.innerHTML = `<div class="ssg-pup-rail-header"><span>Conversion</span></div>`;
    ctx.node.properties = ctx.node.properties || {};
    const savedParentDir = String(ctx.node.properties.staging_parent_dir || "").trim();
    const savedStagingPath = savedParentDir ? `${savedParentDir.replace(/[\\/]+$/, "")}/SSG_Pose_Staging` : "";

    const createBtn = document.createElement("button");
    createBtn.type = "button";
    createBtn.className = "ssg-pup-btn";
    createBtn.textContent = "Create Staging Folder";
    createBtn.title = "Pick a parent directory to build SSG_Pose_Staging/ with SFW & NSFW -> dwpose, canny, lineart, depth";
    createBtn.style.cssText += "width:100%; padding:4px 6px;";
    createBtn.onclick = async () => {
        createBtn.disabled = true; createBtn.textContent = "Selecting Folder...";
        try {
            const { ok, data } = await runStagingCreate(savedParentDir);
            if (ok && data?.status === "success" && data.parent_dir) {
                ctx.node.properties.staging_parent_dir = data.parent_dir;
                ctx.batchConvertStatus = `Ready: ${data.staging_dir}`;
                ctx.node.onEngineStateSync();
            } else if (data?.status !== "cancelled") {
                ctx.batchConvertStatus = `Error: ${data?.error || "Could not create staging folder"}`;
            }
        } catch (err) { ctx.batchConvertStatus = `Error: ${err?.message || err}`; }
        finally { ctx.renderRightRail(); }
    };

    const convBtn = document.createElement("button");
    convBtn.type = "button";
    convBtn.className = "ssg-pup-btn";
    convBtn.textContent = "⚡ Convert";
    convBtn.disabled = !savedParentDir;
    convBtn.title = savedParentDir
        ? `Scan ${savedStagingPath}, convert maps to RGBA PNG, and save to ComfyUI/user/ssg_suite/poses/`
        : "Create a staging folder first to enable conversion";
    convBtn.style.cssText += `width:100%; padding:4px 6px; border-color:${savedParentDir ? AW_BLUE : "#334155"}; color:${savedParentDir ? AW_BLUE : "#64748B"}; background:${savedParentDir ? "rgba(0,225,255,0.12)" : "#111827"}; opacity:${savedParentDir ? "1" : "0.45"}; cursor:${savedParentDir ? "pointer" : "not-allowed"};`;
    convBtn.onclick = async () => {
        if (!savedParentDir) return;
        convBtn.disabled = true; convBtn.textContent = "Converting...";
        try {
            const { ok, data } = await runStagingConvert(ctx.node, savedParentDir);
            if (ok && data?.status === "success") {
                ctx.batchConvertStatus = `Converted ${Number(data.processed || 0)}${data.errors ? ` · ${data.errors} err` : ""}${data.deleted_staging ? " · staging deleted" : ""}`;
                if (data.deleted_staging) ctx.node.properties.staging_parent_dir = "";
                await ctx.fetchPoseAssets(); ctx.renderPoseLibrary(); ctx.node.onEngineStateSync();
            } else {
                ctx.batchConvertStatus = `Error: ${data?.error || "Conversion failed"}`;
            }
        } catch (err) { ctx.batchConvertStatus = `Error: ${err?.message || err}`; }
        finally { ctx.renderRightRail(); }
    };

    const delRow = document.createElement("label");
    delRow.style.cssText = "display:flex; align-items:center; gap:6px; font-family:monospace; font-size:9px; color:#CBD5E1; cursor:pointer; user-select:none;";
    const delCb = document.createElement("input");
    delCb.type = "checkbox"; delCb.style.accentColor = AW_BLUE;
    delCb.checked = Boolean(ctx.node.properties.delete_staging_after_convert);
    delCb.onchange = () => { ctx.node.properties.delete_staging_after_convert = delCb.checked; ctx.node.onEngineStateSync(); };
    delRow.append(delCb, document.createTextNode("Delete after conversion finishes"));

    const pathLine = document.createElement("div");
    pathLine.title = savedStagingPath || "No staging folder selected";
    pathLine.style.cssText = "font-family:monospace; font-size:9px; color:#64748B; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;";
    pathLine.textContent = savedStagingPath || "No staging folder selected";
    convCard.append(createBtn, convBtn, delRow, pathLine);
    if (ctx.batchConvertStatus) {
        const sEl = document.createElement("div");
        sEl.style.cssText = `font-family:monospace; font-size:9px; color:${ctx.batchConvertStatus.startsWith("Error:") ? "#F87171" : AW_EMERALD}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;`;
        sEl.title = ctx.batchConvertStatus; sEl.textContent = ctx.batchConvertStatus;
        convCard.appendChild(sEl);
    }
    return convCard;
}

export function renderControlNetDownloadButton(ctx, item, familyKey, installedLower) {
    const dlId = String(item?.id || "").trim();
    const dlLabel = String(item?.label || dlId).trim();
    const dlFile = String(item?.filename || "").trim();
    const dlSize = String(item?.size_label || "").trim();
    const dlKind = String(item?.kind || "discrete").trim().toLowerCase();
    const dlNote = String(item?.note || "").trim();
    if (!dlId || !dlFile) return null;

    const isInst = installedLower.has(dlFile.toLowerCase());
    const isBusy = ctx.downloadingCnIds.has(dlId);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "ssg-pup-btn";
    btn.disabled = isInst || isBusy;
    btn.title = [
        `File: ${dlFile}`,
        dlSize ? `Size: ${dlSize}` : "",
        `Kind: ${dlKind}`,
        `Dest: models/controlnet/${dlFile}`,
        isInst ? "Status: Installed" : (isBusy ? "Status: Downloading..." : ""),
        dlNote ? `Note: ${dlNote}` : ""
    ].filter(Boolean).join("\n");
    const tint = isInst
        ? `border-color:rgba(0,255,102,0.4);color:${AW_EMERALD};background:rgba(0,255,102,0.08);opacity:0.72;cursor:default;`
        : isBusy
            ? `border-color:${AW_BLUE};color:${AW_BLUE};background:rgba(0,225,255,0.12);cursor:wait;`
            : (dlKind === "union" ? `border-color:${AW_EMERALD};color:${AW_EMERALD};background:rgba(0,255,102,0.10);` : "");
    btn.style.cssText += `width:100%;display:flex;align-items:center;justify-content:space-between;gap:6px;padding:3px 6px;font-size:9px;text-align:left;${tint}`;

    const lhs = document.createElement("span");
    lhs.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    lhs.textContent = isInst ? `✓ ${dlLabel}` : (isBusy ? "Downloading..." : `↓ ${dlLabel}`);
    const rhs = document.createElement("span");
    rhs.style.cssText = "flex-shrink:0;font-size:8px;opacity:0.85;";
    rhs.textContent = dlSize || (isInst ? "Installed" : "");
    btn.append(lhs, rhs);

    if (!isInst && !isBusy) {
        btn.onclick = async () => {
            ctx.cnDownloadError = "";
            ctx.downloadingCnIds.add(dlId);
            ctx.renderRightRail();
            try {
                const r = await fetch("/ssg/puppeteer/download_controlnet", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ family_key: familyKey, download_id: dlId })
                });
                let payload = {};
                try { payload = await r.json(); } catch (_) {}
                if (!r.ok || !payload?.ok) {
                    ctx.cnDownloadError = `Download failed (${dlLabel}): ${payload?.error || `HTTP ${r.status}`}`;
                } else {
                    const archNow = ctx.node.sniffArchitecture();
                    await ctx.fetchScanData(archNow.familyKey, archNow.modelName);
                    ctx.renderLeftRail();
                }
            } catch (err) {
                ctx.cnDownloadError = `Download error (${dlLabel}): ${err?.message || err}`;
            } finally {
                ctx.downloadingCnIds.delete(dlId);
                ctx.renderRightRail();
            }
        };
    }
    return btn;
}

export function renderRightRail(ctx) {
    ctx.rightRail.innerHTML = "";
    const bank = ctx.node.getActiveBank();
    const info = ctx.node.sniffArchitecture();
    const isBus = info.isBound;

    const archCard = document.createElement("div");
    archCard.className = "ssg-pup-rail-card";
    archCard.innerHTML = `<div class="ssg-pup-rail-header"><span>Target Architecture</span></div>`;

    const archSelect = document.createElement("select");
    archSelect.className = "ssg-pup-select";
    archSelect.style.width = "100%";
    const curVal = bank.standalone_family || "AUTO";
    const imageFamilies = Object.entries(SSG_TAXONOMY_CACHE || {})
        .filter(([k]) => !["wan_", "ltx_", "hunyuan_video", "cogvideo", "mochi", "cosmos", "minimax", "kandinsky"].some(p => k.startsWith(p)));
    const archOpts = [
        { value: "AUTO", label: isBus ? `AUTO (Bus: ${info.displayName})` : (info.wireFamily ? `AUTO (Wired: ${info.displayName})` : "AUTO (Bus / Model Wire)") },
        { value: "unfiltered", label: "Unfiltered (All ControlNets)" },
        ...imageFamilies.map(([k, v]) => ({ value: k, label: v.display_name || k }))
    ];
    for (const o of archOpts) {
        const opt = document.createElement("option");
        opt.value = o.value;
        opt.textContent = o.label;
        if (o.value.toLowerCase() === curVal.toLowerCase()) opt.selected = true;
        archSelect.appendChild(opt);
    }
    archSelect.onchange = async (e) => {
        const prevFamily = ctx.node._resolvedArchInfo?.familyKey || info.familyKey;
        bank.standalone_family = e.target.value;
        const nextInfo = ctx.node.sniffArchitecture();
        await ctx.fetchScanData(nextInfo.familyKey, nextInfo.modelName);
        if (typeof ctx.node.reconcileControlNetsForArch === "function") {
            ctx.node.reconcileControlNetsForArch(ctx.scanData, {
                familyChanged: prevFamily !== nextInfo.familyKey,
                modelChanged: false,
                forceSwap: prevFamily !== nextInfo.familyKey
            });
        }
        if (ctx.chassis.archBadge) ctx.chassis.archBadge.textContent = String(ctx.scanData?.display_name || nextInfo.displayName).toUpperCase();
        ctx.node.onEngineStateSync();
        ctx.renderLeftRail();
        ctx.renderRightRail();
        ctx.bankCockpit.updateVisuals();
    };
    archCard.appendChild(archSelect);

    const compatBox = document.createElement("div");
    compatBox.style.cssText = "font-family:monospace; font-size:10px; color:#CBD5E1; line-height:1.45; display:flex; flex-direction:column; gap:5px; background:#0B0F15; border:1px solid #1E293B; border-radius:4px; padding:6px;";
    const recMode = ctx.scanData
        ? String(ctx.scanData.recommended_mode || "discrete").toUpperCase()
        : (info.sourceMode === "default" ? "NO MODEL" : "DISCRETE");
    const modeCol = recMode === "UNION" ? AW_EMERALD : (recMode === "UNSUPPORTED" ? "#F59E0B" : (recMode === "NO MODEL" ? "#64748B" : AW_BLUE));

    const modeRow = document.createElement("div");
    const modeLbl = document.createElement("span");
    modeLbl.style.color = "#94A3B8";
    modeLbl.textContent = "Mode: ";
    const modeVal = document.createElement("b");
    modeVal.style.color = modeCol;
    modeVal.textContent = recMode;
    modeRow.append(modeLbl, modeVal);
    compatBox.appendChild(modeRow);

    if (ctx.scanData?.guidance_hint) {
        const hintEl = document.createElement("div");
        hintEl.style.cssText = "color:#94A3B8; font-size:9px;";
        hintEl.textContent = String(ctx.scanData.guidance_hint);
        compatBox.appendChild(hintEl);
    }

    const recDownloads = Array.isArray(ctx.scanData?.recommended_downloads) ? ctx.scanData.recommended_downloads : [];
    if (recDownloads.length > 0) {
        const installedLower = new Set(
            (Array.isArray(ctx.scanData?.installed_controlnets) ? ctx.scanData.installed_controlnets : [])
                .map(fn => String(fn || "").replace(/\\/g, "/").split("/").pop().toLowerCase())
        );
        const dlHead = document.createElement("div");
        dlHead.style.cssText = "color:#94A3B8; font-size:9px; font-weight:700; margin-top:2px;";
        dlHead.textContent = "Quick Download:";
        compatBox.appendChild(dlHead);

        const dlGrid = document.createElement("div");
        dlGrid.style.cssText = "display:flex; flex-direction:column; gap:3px;";
        const dlFamily = ctx.scanData?.family_key || info.familyKey;
        for (const item of recDownloads) {
            const btn = renderControlNetDownloadButton(ctx, item, dlFamily, installedLower);
            if (btn) dlGrid.appendChild(btn);
        }
        compatBox.appendChild(dlGrid);
    }

    if (ctx.cnDownloadError) {
        const errEl = document.createElement("div");
        errEl.style.cssText = "color:#F87171; font-size:9px; line-height:1.35; word-break:break-word; border-top:1px solid rgba(248,113,113,0.25); padding-top:4px;";
        errEl.textContent = ctx.cnDownloadError;
        compatBox.appendChild(errEl);
    }

    if (ctx.scanData?.union_repo_url) {
        const repoLink = document.createElement("a");
        repoLink.href = String(ctx.scanData.union_repo_url);
        repoLink.target = "_blank";
        repoLink.rel = "noopener";
        repoLink.style.cssText = `color:${AW_BLUE}; font-size:9px; word-break:break-all;`;
        repoLink.textContent = "Union Repo ↗";
        compatBox.appendChild(repoLink);
    }
    archCard.appendChild(compatBox);
    ctx.rightRail.appendChild(archCard);

    const masterCard = document.createElement("div");
    masterCard.className = "ssg-pup-rail-card";
    masterCard.innerHTML = `<div class="ssg-pup-rail-header"><span>Master Controls</span></div>`;

    const masterW = ctx.node.widgets?.find(w => w.name === "master_strength");
    const endW = ctx.node.widgets?.find(w => w.name === "ending_step");

    const makeSliderRow = (labelText, widget, min, max, step, fallback, disabled = false) => {
        const rawVal = widget?.value;
        const parsedVal = (rawVal === null || rawVal === undefined || rawVal === "") ? NaN : Number(rawVal);
        const val = Number.isFinite(parsedVal) ? parsedVal : fallback;
        const wrap = document.createElement("div");
        wrap.style.cssText = `display:flex; flex-direction:column; gap:3px; font-family:monospace; font-size:10px; opacity:${disabled ? "0.4" : "1"}; pointer-events:${disabled ? "none" : "auto"};`;
        const top = document.createElement("div");
        top.className = "ssg-pup-row";
        const lbl = document.createElement("span");
        lbl.style.color = "#94A3B8";
        lbl.textContent = labelText;
        const num = document.createElement("span");
        num.style.cssText = `color:${AW_BLUE}; font-weight:700;`;
        num.textContent = val.toFixed(2);
        top.appendChild(lbl);
        top.appendChild(num);

        const slider = document.createElement("input");
        slider.type = "range";
        slider.min = String(min);
        slider.max = String(max);
        slider.step = String(step);
        slider.value = String(val);
        slider.disabled = disabled;
        slider.style.width = "100%";
        slider.oninput = (e) => {
            const nv = Number(e.target.value);
            num.textContent = nv.toFixed(2);
            if (widget) widget.value = nv;
            ctx.node.onEngineStateSync();
        };
        wrap.appendChild(top);
        wrap.appendChild(slider);
        return { wrap, slider };
    };

    const capActive = isCapGlobalEndActive(bank);
    const masterRowObj = makeSliderRow("Master Strength", masterW, 0.0, 2.0, 0.05, 1.0, false);
    const endRowObj = makeSliderRow("Global End Step", endW, 0.0, 1.0, 0.05, 0.60, !capActive);
    masterCard.appendChild(masterRowObj.wrap);
    masterCard.appendChild(endRowObj.wrap);

    const capRow = document.createElement("label");
    capRow.style.cssText = "display:flex; align-items:center; gap:6px; font-family:monospace; font-size:10px; color:#CBD5E1; cursor:pointer; user-select:none; margin-top:2px;";
    const capCb = document.createElement("input");
    capCb.type = "checkbox";
    capCb.style.accentColor = AW_BLUE;
    capCb.checked = capActive;
    capCb.onchange = () => {
        const nextVal = capCb.checked;
        const curSlots = Array.isArray(bank.controlnet_slots) ? bank.controlnet_slots : [];
        const curActive = curSlots.filter(s => s && s.enabled !== false);
        const writeTargets = curActive.length > 0 ? curActive : curSlots;
        for (const s of writeTargets) {
            if (s) s.use_global_end_step = nextVal;
        }
        endRowObj.slider.disabled = !nextVal;
        endRowObj.wrap.style.opacity = nextVal ? "1" : "0.4";
        endRowObj.wrap.style.pointerEvents = nextVal ? "auto" : "none";
        ctx.node.syncEndingStepDimState();
        ctx.node.onEngineStateSync();
    };
    capRow.appendChild(capCb);
    capRow.appendChild(document.createTextNode("Cap Slots at Global End"));
    masterCard.appendChild(capRow);

    const refLinked = isImageRefLinked(ctx.node);
    const refActive = refLinked && hasActiveImageRefSlot(bank);
    const refMode = bank.image_ref_mode === "character_mask" ? "character_mask" : "ratio_lock";
    const ratioLockedNow = refActive && refMode === "ratio_lock";

    const aspectRow = document.createElement("div");
    aspectRow.className = "ssg-pup-row";
    aspectRow.style.cssText += `margin-top:4px; opacity:${ratioLockedNow ? "0.45" : "1"};`;
    const aspectLbl = document.createElement("span");
    aspectLbl.style.cssText = "font-family:monospace; font-size:10px; color:#94A3B8;";
    aspectLbl.textContent = ratioLockedNow ? "Stage Aspect (Lock):" : "Stage Aspect:";
    const aspectSel = document.createElement("select");
    aspectSel.className = "ssg-pup-select";
    aspectSel.disabled = ratioLockedNow;
    for (const ar of ASPECT_RATIOS) {
        const opt = document.createElement("option");
        opt.value = ar;
        opt.textContent = ar;
        if (ar === (bank.aspect_ratio || "1:1")) opt.selected = true;
        aspectSel.appendChild(opt);
    }
    aspectSel.onchange = (e) => {
        const nextRatio = e.target.value;
        if (typeof ctx.node.applyPuppeteerAspectSync === "function") {
            ctx.node.applyPuppeteerAspectSync(nextRatio, { clearFramingCombo: nextRatio === "1:1" });
        } else {
            bank.aspect_ratio = nextRatio;
            ctx.node.onEngineStateSync();
        }
        ctx.renderCenterCanvas();
    };
    aspectRow.appendChild(aspectLbl);
    aspectRow.appendChild(aspectSel);
    masterCard.appendChild(aspectRow);

    // Single Ref Mode selector row directly under Stage Aspect
    const refModeRow = document.createElement("div");
    refModeRow.className = "ssg-pup-row";
    refModeRow.style.cssText += "margin-top:2px; gap:4px;";
    const refModeLbl = document.createElement("span");
    refModeLbl.style.cssText = "font-family:monospace; font-size:10px; color:#94A3B8; flex-shrink:0;";
    refModeLbl.textContent = "Ref Mode:";
    const mkModeBtn = (modeVal, labelText, titleText) => {
        const isSel = refMode === modeVal;
        const b = document.createElement("button");
        b.type = "button";
        b.className = "ssg-pup-btn";
        b.textContent = labelText;
        b.title = titleText;
        b.style.cssText += `flex:1; padding:2px 4px; font-size:9px; border-color:${isSel ? AW_BLUE : "#334155"}; color:${isSel ? AW_BLUE : "#94A3B8"}; background:${isSel ? "rgba(0,225,255,0.14)" : "#111827"};`;
        b.onclick = () => {
            bank.image_ref_mode = modeVal;
            if (modeVal === "ratio_lock" && refActive) {
                const inputRes = window.SSG_BUS?.channels?.[info.lane]?.input?.resolution;
                const closest = selectClosestAspectForResolution(info.familyKey, inputRes);
                if (closest) ctx.node.applyPuppeteerAspectSync(closest, { clearFramingCombo: closest === "1:1", skipEngineSync: true });
            }
            ctx.node.onEngineStateSync();
            ctx.renderCenterCanvas();
            ctx.renderRightRail();
        };
        return b;
    };
    refModeRow.append(
        refModeLbl,
        mkModeBtn("ratio_lock", "Ratio-Lock", "Mode 1 (Full Frame): locks Stage & Lip Service aspect ratio to closest native Model Matrix bucket and center-crops image_ref"),
        mkModeBtn("character_mask", "Char Mask", "Mode 2 (Cutout): signals Mugshot to auto-mask person onto #000000 black for free aspect ratio, zoom & pan")
    );
    masterCard.appendChild(refModeRow);

    const hmbIngestNow = info.isBound && isHmbIngestActiveOnLane(info.lane, ctx.app);
    if (hmbIngestNow && refMode === "character_mask") {
        const guardNote = document.createElement("div");
        guardNote.style.cssText = "font-family:monospace; font-size:9px; color:#FBBF24; background:rgba(245,158,11,0.12); border:1px solid rgba(245,158,11,0.45); border-radius:3px; padding:3px 5px; line-height:1.3;";
        guardNote.textContent = "⚠ Hold My Beer INGEST active — HMB owns Mugshot mask/latent pipeline.";
        masterCard.appendChild(guardNote);
    }

    ctx.rightRail.appendChild(masterCard);
    ctx.rightRail.appendChild(renderConversionCard(ctx));

    const guideCard = document.createElement("div");
    guideCard.className = "ssg-pup-rail-card";
    guideCard.innerHTML = `
        <div class="ssg-pup-rail-header"><span>Quick Guide</span></div>
        <div style="background:#090c10; border:1px solid #1E293B; border-radius:4px; padding:6px 7px; font-size:10px; color:#94A3B8; line-height:1.45; display:flex; flex-direction:column; gap:6px;">
            <div><b style="color:#00E5FF;">Read the Manual First:</b> We strongly recommend reading the full Puppeteer <a href="#" data-pup-open-manual="1" style="color:#FFFFFF; font-weight:700; text-decoration:underline; cursor:pointer;">User Manual</a> before building poses or running conversions.</div>
            <div><b style="color:#00E5FF;">Aspect Sync &amp; Ref Pin:</b> When <b style="color:#FFFFFF;">image_ref</b> is wired, <b style="color:#FFFFFF;">Ratio-Lock</b> locks Puppeteer &amp; Lip Service aspect ratios to the closest native Model Matrix bucket and center-crops the frame. <b style="color:#FFFFFF;">Character Mask</b> signals Mugshot to isolate the person onto pure black so any aspect ratio, zoom, or pan works without borders or bleed.</div>
            <div><b style="color:#00E5FF;">&#9889; Conversion:</b> Puppeteer uses background-stripped <b style="color:#FFFFFF;">DWPose / Pose</b>, <b style="color:#FFFFFF;">Canny</b>, <b style="color:#FFFFFF;">LineArt</b>, and <b style="color:#FFFFFF;">Depth</b> maps for regional prompting. The built-in converter turns standard maps into the clean format needed for regional box building &mdash; read the <a href="#" data-pup-open-manual="1" style="color:#FFFFFF; font-weight:700; text-decoration:underline; cursor:pointer;">Puppeteer manual</a> first to see how it works.</div>
        </div>
    `;
    for (const link of guideCard.querySelectorAll("[data-pup-open-manual]")) {
        link.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            ctx.openManual();
        });
    }
    ctx.rightRail.appendChild(guideCard);
}
