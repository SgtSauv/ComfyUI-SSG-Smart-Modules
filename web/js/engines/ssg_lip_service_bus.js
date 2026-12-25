// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lip_service_bus.js
// Status: Lip Service Bus Lane Sync, LoRA Trigger Harvester & Highway Sniffer
// ==========================================================================

/**
 * SSG Smart Modules - Lip Service Telemetry & Bus Hooks
 * File: ./web/js/engines/ssg_lip_service_bus.js
 */

import { app } from "../../../../scripts/app.js";
import {
    SSGBusEngine,
    getTaxonomySpec,
    getSocketNodeForChannel,
    sniffPhysicalModelWireThroughRouter,
    clearOwnedBusEntries,
    isEventForNodeCanvas,
    isCanvasHydrating,
    isRedundantFlushNetworkEvent
} from "../ssg_bus.js";
import { annotateSamePlaneNeighbors } from "./ssg_regional_engine.js";

const STANDALONE_LANE_ROSTER = {
    1: "sdxl_base",
    2: "flux_dev",
    3: "illustrious",
    4: "pony_v6",
    5: "krea2_turbo"
};

export function normalizeLoraFileKey(filePath) {
    if (!filePath || typeof filePath !== "string") return "";
    const norm = filePath.replace(/\\/g, "/").trim().toLowerCase();
    return norm === "none" ? "" : norm;
}

export function normalizeLoraVaultKey(rawKey) {
    if (rawKey === null || rawKey === undefined) return "";
    const trimmed = String(rawKey).trim();
    if (!trimmed || trimmed.toLowerCase() === "none") return "";
    if (trimmed.startsWith("slot_") || trimmed.startsWith("slot:")) {
        return trimmed;
    }
    if (/[\\/]/.test(trimmed) || /\.(safetensors|pt|ckpt|bin)$/i.test(trimmed)) {
        return normalizeLoraFileKey(trimmed);
    }
    return trimmed;
}

function buildSelectedTriggerSignature(selectedTriggers) {
    if (!Array.isArray(selectedTriggers) || selectedTriggers.length === 0) return "";
    return Array.from(
        new Set(
            selectedTriggers
                .map(t => String(t || "").trim().toLowerCase())
                .filter(Boolean)
        )
    ).sort().join("|");
}

function sanitizeBoxList(boxes) {
    if (!Array.isArray(boxes) && !(boxes instanceof Set)) return [];
    const seen = new Set();
    const clean = [];
    for (const raw of boxes) {
        const num = Number(raw);
        if (Number.isInteger(num) && num >= 0 && num <= 6 && !seen.has(num)) {
            seen.add(num);
            clean.push(num);
        }
    }
    return clean;
}

export function clonePersistedLoraTriggers(vault) {
    const cloned = {};
    if (!vault || typeof vault !== "object") return cloned;
    for (const [rawKey, entry] of Object.entries(vault)) {
        const key = normalizeLoraVaultKey(rawKey);
        if (!key || !entry || typeof entry !== "object") continue;
        const anchorBoxes = sanitizeBoxList(entry.anchorBoxes);
        const tagBoxes = {};
        if (entry.tagBoxes && typeof entry.tagBoxes === "object") {
            for (const [tagStr, bList] of Object.entries(entry.tagBoxes)) {
                const cleanTag = String(tagStr || "").trim();
                if (!cleanTag) continue;
                const cleanBoxes = sanitizeBoxList(bList);
                if (cleanBoxes.length > 0) {
                    tagBoxes[cleanTag] = cleanBoxes;
                }
            }
        }
        const record = { anchorBoxes, tagBoxes };
        if (typeof entry.seedSignature === "string") {
            record.seedSignature = entry.seedSignature;
        }
        if (Array.isArray(entry.lastTargetBoxes)) {
            const cleanLast = sanitizeBoxList(entry.lastTargetBoxes);
            if (cleanLast.length > 0) record.lastTargetBoxes = cleanLast;
        }
        if (typeof entry._lora_file === "string" && entry._lora_file.trim()) {
            record._lora_file = normalizeLoraFileKey(entry._lora_file);
        }
        cloned[key] = record;
    }
    return cloned;
}

export function cloneMutedRegionalBoxes(stash) {
    const cloned = {};
    if (!stash || typeof stash !== "object") return cloned;
    for (const [rawKey, snap] of Object.entries(stash)) {
        const key = normalizeLoraVaultKey(rawKey);
        if (!key || !snap || typeof snap !== "object") continue;
        const boxId = Number(snap.id);
        const cleanId = (Number.isInteger(boxId) && boxId >= 1 && boxId <= 6) ? boxId : 1;
        const record = {
            id: cleanId,
            owner_slot_id: snap.owner_slot_id ? normalizeLoraVaultKey(snap.owner_slot_id) : key,
            anchor_xy: Array.isArray(snap.anchor_xy) && snap.anchor_xy.length >= 2
                ? [Number(snap.anchor_xy[0]), Number(snap.anchor_xy[1])]
                : [0.5, 0.38],
            coords: Array.isArray(snap.coords) && snap.coords.length === 4
                ? snap.coords.map(Number)
                : [0.28, 0.12, 0.72, 0.94],
            plane: String(snap.plane || snap.depth || "FG").toUpperCase(),
            depth: String(snap.depth || snap.plane || "FG").toUpperCase(),
            position: String(snap.position || "AUTO"),
            slot_style: String(snap.slot_style || "match_scene"),
            actor: String(snap.actor || "none"),
            dna_payload: snap.dna_payload ? JSON.parse(JSON.stringify(snap.dna_payload)) : null,
            stature: String(snap.stature || "standard"),
            stature_scale: (typeof snap.stature_scale === "number" && Number.isFinite(snap.stature_scale)) ? snap.stature_scale : 1.0,
            feather: Number(snap.feather || 24),
            inverted: Boolean(snap.inverted),
            prompt: String(snap.prompt || ""),
            user_prompt: String(snap.user_prompt !== undefined ? snap.user_prompt : (snap.prompt || "")),
            isManualGeometry: Boolean(snap.isManualGeometry),
            isAutoActor: Boolean(snap.isAutoActor),
            isAutoCast: Boolean(snap.isAutoCast)
        };
        if (snap.trigger_selections && typeof snap.trigger_selections === "object") {
            record.trigger_selections = clonePersistedLoraTriggers({ [key]: snap.trigger_selections })[key] || null;
        }
        if (Array.isArray(snap.chip_selections)) {
            record.chip_selections = snap.chip_selections.map(c => String(c || "").trim()).filter(Boolean);
        }
        if (typeof snap._lora_file === "string" && snap._lora_file.trim()) {
            record._lora_file = normalizeLoraFileKey(snap._lora_file);
        }
        cloned[key] = record;
    }
    return cloned;
}

function remapBoxListThroughMap(boxes, idRemap) {
    if (!Array.isArray(boxes) || !(idRemap instanceof Map)) return sanitizeBoxList(boxes);
    const out = [];
    const seen = new Set();
    for (const raw of boxes) {
        const b = Number(raw);
        if (!Number.isInteger(b) || b < 0 || b > 6) continue;
        const mapped = (b === 0) ? 0 : (idRemap.has(b) ? idRemap.get(b) : null);
        if (mapped !== null && !seen.has(mapped)) {
            seen.add(mapped);
            out.push(mapped);
        }
    }
    return out;
}

function remapVaultBoxIds(vault, idRemap) {
    if (!vault || typeof vault !== "object" || !(idRemap instanceof Map)) return;
    for (const entry of Object.values(vault)) {
        if (!entry || typeof entry !== "object") continue;
        if (Array.isArray(entry.anchorBoxes)) {
            entry.anchorBoxes = remapBoxListThroughMap(entry.anchorBoxes, idRemap);
        }
        if (entry.tagBoxes && typeof entry.tagBoxes === "object") {
            const nextTagBoxes = {};
            for (const [tagStr, bList] of Object.entries(entry.tagBoxes)) {
                const remapped = remapBoxListThroughMap(bList, idRemap);
                if (remapped.length > 0) {
                    nextTagBoxes[tagStr] = remapped;
                }
            }
            entry.tagBoxes = nextTagBoxes;
        }
    }
}

function remapTriggerRecordBoxId(record, oldBoxId, newBoxId) {
    if (!record || typeof record !== "object") return record;
    const cloned = clonePersistedLoraTriggers({ _tmp: record })._tmp;
    if (!cloned || oldBoxId === newBoxId) return cloned;
    const remapSingle = (list) => {
        const out = [];
        const seen = new Set();
        for (const b of sanitizeBoxList(list)) {
            const mapped = (b === oldBoxId) ? newBoxId : b;
            if (!seen.has(mapped)) {
                seen.add(mapped);
                out.push(mapped);
            }
        }
        return out;
    };
    cloned.anchorBoxes = remapSingle(cloned.anchorBoxes);
    if (cloned.tagBoxes && typeof cloned.tagBoxes === "object") {
        const nextTagBoxes = {};
        for (const [tagStr, bList] of Object.entries(cloned.tagBoxes)) {
            const mapped = remapSingle(bList);
            if (mapped.length > 0) nextTagBoxes[tagStr] = mapped;
        }
        cloned.tagBoxes = nextTagBoxes;
    }
    return cloned;
}

function isRegionalSubjectItem(item) {
    if (!item || !item.name) return false;
    if (item._from_regional_stack === false) return false;
    const cls = String(item.classification || "").trim().toLowerCase();
    return cls !== "detail/concept" && cls !== "attire/clothing";
}

function resolveRegionalSlotKey(item) {
    if (!item || typeof item !== "object") return "";
    if (item.id) return normalizeLoraVaultKey(item.id);
    return normalizeLoraFileKey(item.file || item.name);
}

function bindUnownedLegacyBoxes(node, regionalEngine, mountedRegionalSubjects, activeRegionalSubjects) {
    const alreadyOwnedKeys = new Set();
    for (const box of regionalEngine.boxes.values()) {
        if (box?.owner_slot_id) alreadyOwnedKeys.add(box.owner_slot_id);
    }
    for (const item of mountedRegionalSubjects) {
        const sKey = resolveRegionalSlotKey(item);
        if (!sKey || alreadyOwnedKeys.has(sKey) || node._mutedRegionalBoxes[sKey]) continue;
        const saved = node._persistedLoraTriggers?.[sKey];
        const savedBoxIds = sanitizeBoxList(saved?.anchorBoxes).filter(b => b > 0);
        for (const bid of savedBoxIds) {
            const bx = regionalEngine.boxes.get(bid);
            if (bx && !bx.owner_slot_id) {
                bx.owner_slot_id = sKey;
                alreadyOwnedKeys.add(sKey);
                break;
            }
        }
    }
    const unownedBoxIds = Array.from(regionalEngine.boxes.keys())
        .filter(id => id >= 1 && id <= regionalEngine.maxBoxes && !regionalEngine.boxes.get(id)?.owner_slot_id)
        .sort((a, b) => a - b);
    let uIdx = 0;
    for (const item of activeRegionalSubjects) {
        const sKey = resolveRegionalSlotKey(item);
        if (!sKey || alreadyOwnedKeys.has(sKey) || node._mutedRegionalBoxes[sKey]) continue;
        if (uIdx < unownedBoxIds.length) {
            const bx = regionalEngine.boxes.get(unownedBoxIds[uIdx++]);
            if (bx) {
                bx.owner_slot_id = sKey;
                alreadyOwnedKeys.add(sKey);
            }
        }
    }
}

function processRegionalOverwritesAndDeletes(node, regionalEngine, ctx) {
    const {
        hasLiveChannel, isDormantChannel, publisherChanged,
        activeSubjectKeySet, mountedSubjectKeySet,
        removedSlotIdSet, removedNormFileSet, replacedSlotMap
    } = ctx;
    let boxesMutated = false;
    let didDeleteOwnedBox = false;

    for (const [oldKey, newKey] of replacedSlotMap.entries()) {
        if (Object.prototype.hasOwnProperty.call(node._mutedRegionalBoxes, oldKey)) {
            delete node._mutedRegionalBoxes[oldKey];
        }
        const ownedId = regionalEngine.findBoxIdByOwnerSlotId(oldKey);
        if (ownedId !== null) {
            const bx = regionalEngine.boxes.get(ownedId);
            if (bx) {
                bx.owner_slot_id = activeSubjectKeySet.has(newKey) ? newKey : null;
                boxesMutated = true;
            }
        }
    }

    for (const deadSlotKey of removedSlotIdSet) {
        if (replacedSlotMap.has(deadSlotKey)) continue;
        if (Object.prototype.hasOwnProperty.call(node._mutedRegionalBoxes, deadSlotKey)) {
            delete node._mutedRegionalBoxes[deadSlotKey];
            didDeleteOwnedBox = true;
        }
        const ownedId = regionalEngine.findBoxIdByOwnerSlotId(deadSlotKey);
        if (ownedId !== null) {
            regionalEngine.boxes.delete(ownedId);
            didDeleteOwnedBox = true;
        }
    }
    if (removedNormFileSet.size > 0) {
        for (const [stashKey, snap] of Object.entries(node._mutedRegionalBoxes)) {
            if (mountedSubjectKeySet.has(stashKey)) continue;
            const snapFile = normalizeLoraFileKey(snap?._lora_file);
            if (snapFile && removedNormFileSet.has(snapFile)) {
                delete node._mutedRegionalBoxes[stashKey];
                didDeleteOwnedBox = true;
            }
        }
    }
    if (hasLiveChannel && !isDormantChannel && !publisherChanged) {
        for (const [boxId, box] of Array.from(regionalEngine.boxes.entries())) {
            const ownerKey = box?.owner_slot_id;
            if (!ownerKey) continue;
            if (!mountedSubjectKeySet.has(ownerKey) && !Object.prototype.hasOwnProperty.call(node._mutedRegionalBoxes, ownerKey)) {
                regionalEngine.boxes.delete(boxId);
                didDeleteOwnedBox = true;
            }
        }
        for (const stashKey of Object.keys(node._mutedRegionalBoxes)) {
            if (!mountedSubjectKeySet.has(stashKey)) {
                delete node._mutedRegionalBoxes[stashKey];
                didDeleteOwnedBox = true;
            }
        }
    }

    if (didDeleteOwnedBox) {
        const idRemap = regionalEngine.compactBoxes();
        if (typeof node.chipEngine?.remapBoxSelections === "function") {
            node.chipEngine.remapBoxSelections(idRemap, true);
        }
        remapVaultBoxIds(node._persistedLoraTriggers, idRemap);
        boxesMutated = true;
    }
    return { boxesMutated, didDeleteOwnedBox };
}

function processRegionalMuteAndUnmute(node, regionalEngine, activeRegionalSubjects, mutedRegionalSubjects) {
    let didMuteOrUnmute = false;
    for (const mutedItem of mutedRegionalSubjects) {
        const sKey = resolveRegionalSlotKey(mutedItem);
        if (!sKey) continue;
        const ownedId = regionalEngine.findBoxIdByOwnerSlotId(sKey);
        if (ownedId !== null) {
            const snap = regionalEngine.snapshotBoxState(ownedId);
            if (snap) {
                snap.owner_slot_id = sKey;
                snap._lora_file = normalizeLoraFileKey(mutedItem.file || mutedItem.name);
                if (node._persistedLoraTriggers?.[sKey]) {
                    snap.trigger_selections = clonePersistedLoraTriggers({ [sKey]: node._persistedLoraTriggers[sKey] })[sKey] || null;
                }
                snap.chip_selections = typeof node.chipEngine?.extractBoxSelections === "function"
                    ? node.chipEngine.extractBoxSelections(ownedId, true)
                    : [];
                node._mutedRegionalBoxes[sKey] = snap;
            }
            regionalEngine.boxes.delete(ownedId);
            didMuteOrUnmute = true;
        }
    }
    if (regionalEngine.activeBoxIndex > 0 && !regionalEngine.boxes.has(regionalEngine.activeBoxIndex)) {
        const sortedRem = Array.from(regionalEngine.boxes.keys()).sort((a, b) => a - b);
        regionalEngine.activeBoxIndex = sortedRem.length > 0 ? sortedRem[0] : 0;
    }
    for (const activeItem of activeRegionalSubjects) {
        const sKey = resolveRegionalSlotKey(activeItem);
        if (!sKey) continue;
        if (Object.prototype.hasOwnProperty.call(node._mutedRegionalBoxes, sKey) && regionalEngine.findBoxIdByOwnerSlotId(sKey) === null) {
            const stash = node._mutedRegionalBoxes[sKey];
            const restoredId = regionalEngine.restoreBoxFromSnapshot(stash, stash?.id);
            if (restoredId !== null) {
                const restoredBox = regionalEngine.boxes.get(restoredId);
                if (restoredBox) restoredBox.owner_slot_id = sKey;
                if (stash?.trigger_selections) {
                    node._persistedLoraTriggers[sKey] = remapTriggerRecordBoxId(stash.trigger_selections, stash.id, restoredId);
                }
                if (Array.isArray(stash?.chip_selections) && stash.chip_selections.length > 0) {
                    node.chipEngine?.restoreBoxSelections?.(restoredId, stash.chip_selections, true);
                }
                delete node._mutedRegionalBoxes[sKey];
                didMuteOrUnmute = true;
            }
        }
    }
    return didMuteOrUnmute;
}

function syncRegionalBoxLifecycle(node, ctx) {
    const regionalEngine = node?.regionalEngine;
    if (!regionalEngine || !(regionalEngine.boxes instanceof Map)) {
        return { ownedBoxIdBySlotKey: new Map(), boxesMutated: false };
    }
    if (!node._mutedRegionalBoxes || typeof node._mutedRegionalBoxes !== "object") {
        node._mutedRegionalBoxes = {};
    }

    const {
        isDormantChannel, publisherChanged, hasLiveChannel,
        activeRegionalSubjects, mutedRegionalSubjects, mountedRegionalSubjects,
        removedSlotIdSet, removedNormFileSet, replacedSlotMap, syncAutoBoxesFallback
    } = ctx;

    const activeSubjectKeySet = new Set(activeRegionalSubjects.map(resolveRegionalSlotKey).filter(Boolean));
    const mountedSubjectKeySet = new Set(mountedRegionalSubjects.map(resolveRegionalSlotKey).filter(Boolean));

    bindUnownedLegacyBoxes(node, regionalEngine, mountedRegionalSubjects, activeRegionalSubjects);

    const delRes = processRegionalOverwritesAndDeletes(node, regionalEngine, {
        hasLiveChannel, isDormantChannel, publisherChanged,
        activeSubjectKeySet, mountedSubjectKeySet,
        removedSlotIdSet, removedNormFileSet, replacedSlotMap
    });
    let boxesMutated = delRes.boxesMutated;
    const didDeleteOwnedBox = delRes.didDeleteOwnedBox;
    let didMuteOrUnmute = false;
    let didSpawnNewBox = false;

    if (hasLiveChannel && !isDormantChannel) {
        didMuteOrUnmute = processRegionalMuteAndUnmute(
            node, regionalEngine, activeRegionalSubjects, mutedRegionalSubjects
        );
        if (didMuteOrUnmute) boxesMutated = true;
    }

    const isAutoCastUnlocked = !node._manualCastSizeLock && String(node.castSize || "AUTO").toUpperCase() === "AUTO";
    const hasGlobalLock = Boolean(
        node.generatorEngine?.isArmed && (
            (typeof node.hasGlobalCharLoraOnly === "function" && node.hasGlobalCharLoraOnly())
            || (typeof node.hasManualGlobalDnaLock === "function" && node.hasManualGlobalDnaLock())
        )
    );
    const totalActiveReg = activeRegionalSubjects.length;
    const totalMutedReg = Object.keys(node._mutedRegionalBoxes).length;
    if (isAutoCastUnlocked && !hasGlobalLock) {
        if (totalActiveReg >= 2 || (totalActiveReg >= 1 && totalMutedReg > 0)) {
            for (const activeItem of activeRegionalSubjects) {
                const sKey = resolveRegionalSlotKey(activeItem);
                if (!sKey || regionalEngine.findBoxIdByOwnerSlotId(sKey) !== null) continue;
                const freeId = regionalEngine.getLowestFreeBoxId();
                if (freeId === null) break;
                regionalEngine.boxes.set(freeId, {
                    id: freeId, owner_slot_id: sKey,
                    anchor_xy: [0.5, 0.38], coords: [0.28, 0.12, 0.72, 0.94],
                    feather: 24, inverted: false, depth: "FG", plane: "FG",
                    position: "AUTO", slot_style: "match_scene", actor: "none", dna_payload: null,
                    prompt: "", user_prompt: "", compiled_prompt: "",
                    isManualGeometry: false, isAutoActor: false, isAutoCast: true
                });
                didSpawnNewBox = true;
                boxesMutated = true;
            }
        } else if (totalActiveReg === 0 && totalMutedReg === 0 && !didDeleteOwnedBox) {
            if (typeof syncAutoBoxesFallback === "function") syncAutoBoxesFallback(0);
        }
    }

    if (didMuteOrUnmute || didSpawnNewBox || didDeleteOwnedBox) {
        regionalEngine.reflowNonManualBoxes();
        regionalEngine.renderCanvas();
        regionalEngine._updatePromptBarState();
    }

    const ownedBoxIdBySlotKey = new Map();
    for (const [bid, bx] of regionalEngine.boxes.entries()) {
        if (bx?.owner_slot_id) ownedBoxIdBySlotKey.set(bx.owner_slot_id, bid);
    }
    return { ownedBoxIdBySlotKey, boxesMutated };
}

export function snapshotLoraTriggersToVault(node, options = {}) {
    if (!node || !node.chipEngine) return node?._persistedLoraTriggers || {};
    if (!node._persistedLoraTriggers || typeof node._persistedLoraTriggers !== "object") {
        node._persistedLoraTriggers = {};
    }

    const resolveCardVaultKey = (card, section = null) => {
        if (!card || typeof card !== "object") return "";
        if (card._lora_vault_key) return normalizeLoraVaultKey(card._lora_vault_key);
        if (section?._lora_vault_key) return normalizeLoraVaultKey(section._lora_vault_key);
        if (card._lora_slot_id) return normalizeLoraVaultKey(card._lora_slot_id);
        if (section?.section_id) return normalizeLoraVaultKey(`slot:${section.section_id}`);
        return normalizeLoraFileKey(card._lora_file);
    };

    const coveredKeys = new Set();
    const existingDeck = node.chipEngine.decks?.get("deck_lora_triggers");
    if (existingDeck && Array.isArray(existingDeck.sections) && existingDeck.sections.length > 0) {
        const perSlotRecords = new Map();
        for (const section of existingDeck.sections) {
            for (const card of section.cards || []) {
                const cId = card?.card_id;
                if (!cId || !cId.startsWith("card_lora_")) continue;
                const vaultKey = resolveCardVaultKey(card, section);
                if (!vaultKey) continue;
                coveredKeys.add(vaultKey);
                if (!perSlotRecords.has(vaultKey)) {
                    const prevRec = node._persistedLoraTriggers[vaultKey];
                    const rec = { anchorBoxes: [], tagBoxes: {} };
                    if (typeof card._seed_signature === "string") {
                        rec.seedSignature = card._seed_signature;
                    } else if (typeof prevRec?.seedSignature === "string") {
                        rec.seedSignature = prevRec.seedSignature;
                    }
                    const fallbackTargetBoxes = sanitizeBoxList(
                        card._target_boxes || section?._target_boxes || prevRec?.lastTargetBoxes
                    );
                    if (fallbackTargetBoxes.length > 0) {
                        rec.lastTargetBoxes = fallbackTargetBoxes;
                    }
                    const fileNorm = normalizeLoraFileKey(card._lora_file || prevRec?._lora_file);
                    if (fileNorm) rec._lora_file = fileNorm;
                    perSlotRecords.set(vaultKey, rec);
                }
                const rec = perSlotRecords.get(vaultKey);
                const bSet = node.chipEngine.selections.get(cId);
                const boxes = bSet ? sanitizeBoxList(bSet) : [];
                if (cId.endsWith("_anchor")) {
                    rec.anchorBoxes = boxes;
                    if (boxes.length > 0) rec.lastTargetBoxes = [...boxes];
                } else if (cId.match(/_tag_(\d+)$/)) {
                    const tagString = String(card.tokens?.natural || card.tokens?.prose || card.label || "").trim();
                    if (tagString && boxes.length > 0) {
                        rec.tagBoxes[tagString] = boxes;
                        if (!Array.isArray(rec.lastTargetBoxes) || rec.lastTargetBoxes.length === 0) {
                            rec.lastTargetBoxes = [...boxes];
                        }
                    }
                }
            }
        }
        for (const [vaultKey, rec] of perSlotRecords.entries()) {
            node._persistedLoraTriggers[vaultKey] = rec;
        }
    }

    // Fallback sweep for any card_lora_* selections not yet represented in deck_lora_triggers.sections
    for (const [cId, bSet] of node.chipEngine.selections.entries()) {
        if (!cId || !cId.startsWith("card_lora_")) continue;
        const existingData = node.chipEngine.cardLookup.get(cId);
        const card = existingData?.card;
        const vaultKey = resolveCardVaultKey(card, existingData?.section);
        if (!vaultKey || coveredKeys.has(vaultKey)) continue;
        if (!node._persistedLoraTriggers[vaultKey]) {
            node._persistedLoraTriggers[vaultKey] = { anchorBoxes: [], tagBoxes: {} };
        }
        const fileNorm = normalizeLoraFileKey(card?._lora_file);
        if (fileNorm) node._persistedLoraTriggers[vaultKey]._lora_file = fileNorm;
        const boxes = sanitizeBoxList(bSet);
        if (cId.endsWith("_anchor")) {
            node._persistedLoraTriggers[vaultKey].anchorBoxes = boxes;
            if (boxes.length > 0) node._persistedLoraTriggers[vaultKey].lastTargetBoxes = [...boxes];
        } else if (cId.match(/_tag_(\d+)$/)) {
            const tagString = String(card.tokens?.natural || card.tokens?.prose || card.label || "").trim();
            if (tagString && boxes.length > 0) {
                node._persistedLoraTriggers[vaultKey].tagBoxes[tagString] = boxes;
                if (!Array.isArray(node._persistedLoraTriggers[vaultKey].lastTargetBoxes) || node._persistedLoraTriggers[vaultKey].lastTargetBoxes.length === 0) {
                    node._persistedLoraTriggers[vaultKey].lastTargetBoxes = [...boxes];
                }
            }
        }
    }

    if (options?.mirrorToToolbox && !node._isSyncingFromLoraBus) {
        mirrorLoraTriggersToToolbox(node);
    }

    return node._persistedLoraTriggers;
}

function findOwningLoraToolboxCore(node, lane, ownerNodeId = null) {
    const cores = [];
    if (typeof window !== "undefined" && window.SSG_LoraToolboxCores) {
        for (const c of window.SSG_LoraToolboxCores) {
            if (c && c.node) cores.push(c);
        }
    }
    const graphNodes = node?.graph?._nodes || app?.graph?._nodes || [];
    for (const n of graphNodes) {
        if (n && (n.comfyClass === "SSGLoraToolbox" || n.type === "SSGLoraToolbox") && n.loraCore) {
            if (!cores.includes(n.loraCore)) cores.push(n.loraCore);
        }
    }
    if (ownerNodeId !== null && ownerNodeId !== undefined) {
        const ownerIdStr = String(ownerNodeId);
        const exact = cores.find(c => String(c.node?.id) === ownerIdStr && c.getBusLane?.() === lane);
        if (exact) return exact;
    }
    return cores.find(c => c.getBusLane?.() === lane) || null;
}

export function mirrorLoraTriggersToToolbox(node) {
    if (!node || !node.chipEngine || node._isSyncingFromLoraBus || node._isConfiguring || !node._isHydrated) {
        return false;
    }
    const lane = resolveLiveLipServiceLane(node);
    if (lane <= 0) return false;

    const loraChannel = window.SSG_BUS?.channels?.[lane]?.loras;
    if (!loraChannel || loraChannel.is_dormant === true) return false;

    const ownerCore = findOwningLoraToolboxCore(node, lane, loraChannel.node_id);
    if (!ownerCore || typeof ownerCore.applyExternalTriggerSelection !== "function") return false;

    const existingDeck = node.chipEngine.decks?.get("deck_lora_triggers");
    if (!existingDeck || !Array.isArray(existingDeck.sections) || existingDeck.sections.length === 0) {
        return false;
    }

    let didMirrorAny = false;
    for (const section of existingDeck.sections) {
        const cards = Array.isArray(section?.cards) ? section.cards : [];
        if (cards.length === 0) continue;

        let slotId = null;
        let loraFile = "";
        let vaultKey = section?._lora_vault_key ? normalizeLoraVaultKey(section._lora_vault_key) : "";
        const selectedTags = [];
        const seenLower = new Set();

        for (const card of cards) {
            const cId = card?.card_id;
            if (!cId || !cId.startsWith("card_lora_")) continue;
            if (!slotId && card._lora_slot_id) slotId = card._lora_slot_id;
            if (!loraFile && card._lora_file) loraFile = card._lora_file;
            if (!vaultKey && card._lora_vault_key) vaultKey = normalizeLoraVaultKey(card._lora_vault_key);

            const bSet = node.chipEngine.selections.get(cId);
            if (bSet && bSet.size > 0) {
                const rawText = String(card.tokens?.natural || card.tokens?.prose || card.label || "")
                    .replace(/^[★◆]\s*/, "")
                    .trim();
                if (rawText) {
                    const low = rawText.toLowerCase();
                    if (!seenLower.has(low)) {
                        seenLower.add(low);
                        selectedTags.push(rawText);
                    }
                }
            }
        }

        if (!slotId && !loraFile) continue;
        const nextSig = buildSelectedTriggerSignature(selectedTags);
        for (const card of cards) {
            if (card && typeof card === "object") {
                card._seed_signature = nextSig;
            }
        }
        if (vaultKey && node._persistedLoraTriggers?.[vaultKey]) {
            node._persistedLoraTriggers[vaultKey].seedSignature = nextSig;
        }

        const changed = ownerCore.applyExternalTriggerSelection(slotId, loraFile, selectedTags, {
            origin: "lip_service_mirror",
            originNodeId: node.id,
            source: "lip_service"
        });
        if (changed) didMirrorAny = true;
    }
    return didMirrorAny;
}

export function getEmptySlotPayload() {
    return {
        chip_state: {
            selections: [], active_themes: [], theme_selection_mode: "SCOPED",
            idle_selected_medium: null,
            armed_medium_pool: [
                "medium_photorealistic",
                "medium_semirealistic_3d",
                "medium_anime_illustrated",
                "medium_painterly_graphic"
            ],
            armed_candidate_pools: {},
            customized_armed_pools: [],
            content_rating: "SFW Only", cast_pairing: "Auto/Any", lead_gender: "AUTO",
            cast_size: "AUTO",
            generator_armed: false, active_target_box: 0
        },
        regional_state: { active_box: 0, aspect_ratio: "1:1", global_actor: "none", global_dna_payload: null, manifest: { count: 0, global_actor: "none", global_dna_payload: null, boxes: [] } },
        generator_state: { is_armed: false, mode: "harmony", detail_level: "Balanced", rng_mode: "Session No-Repeat", zero_roll_probability: 0.25, cast_size: "AUTO", locked_sections: [], excluded_cards: [] },
        virtual_lora_cards: {}, persisted_lora_triggers: {}, muted_regional_boxes: {}, positive_text: "", negative_text: "", lens_aperture: "None", quality_pills: { pos: [], neg: [] },
        cond_mode: "AUTO", symbiosis_active: true, cast_pairing: "Auto/Any", lead_gender: "AUTO", cast_size: "AUTO", manual_cast_size_lock: false, timestamp: 0
    };
}

export function resolveLiveLipServiceLane(node) {
    if (!node) return 1;
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    if (targetSocket && targetSocket !== "None" && targetSocket !== "No Sockets Available" && targetSocket !== "Unbound") {
        const sockNode = getSocketNodeForChannel(targetSocket);
        if (sockNode) {
            const rawLane = sockNode._isDormant ? 0 : sockNode.properties?.bus_lane;
            const numLane = Number(rawLane);
            if (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) {
                const cleanLane = Math.trunc(numLane);
                node.lane = cleanLane;
                node.properties = node.properties || {};
                node.properties.bus_lane = cleanLane;
                const primaryRec = window.SSG_SocketRegistry?.[targetSocket];
                const legacyRec = window.SSG_SOCKET_REGISTRY?.[targetSocket];
                const nextDormant = Boolean(sockNode._isDormant) || cleanLane === 0;
                for (const rec of [primaryRec, legacyRec]) {
                    if (!rec) continue;
                    rec.node = sockNode;
                    rec.bus_lane = cleanLane;
                    rec.is_dormant = nextDormant;
                    if ("bus_role" in rec) {
                        rec.bus_role = nextDormant ? "PARKED" : "ACTIVE";
                    }
                }
                return cleanLane;
            }
        }
    }
    const fallback = Number(node.lane !== undefined ? node.lane : (node.properties?.bus_lane ?? 1));
    return (Number.isFinite(fallback) && fallback >= 0 && fallback <= 5) ? Math.trunc(fallback) : 1;
}

export function refreshModalAfterLoraSync(node, prevBoxCount = null, prevBoxIds = null, forceRebuildCenter = false) {
    if (!node) return;
    if (!node._activeChassisModal) {
        if (typeof node.updateAccordionBadges === "function") {
            node.updateAccordionBadges();
        }
        return;
    }

    if (typeof node.renderAccordionNavTree === "function") {
        node.renderAccordionNavTree();
    }
    if (typeof node.updateAccordionBadges === "function") {
        node.updateAccordionBadges();
    }

    const nextBoxCount = node.regionalEngine?.boxes?.size || 0;
    const nextBoxIds = node.regionalEngine?.boxes
        ? Array.from(node.regionalEngine.boxes.keys()).sort((a, b) => a - b).join(",")
        : "";
    const boxesChanged = Boolean(
        forceRebuildCenter
        || (prevBoxCount !== null && nextBoxCount !== prevBoxCount)
        || (prevBoxIds !== null && nextBoxIds !== prevBoxIds)
    );
    if (boxesChanged && node._centerBayEl && typeof node.buildCenterStudio === "function") {
        node.buildCenterStudio(node._centerBayEl);
    }
    if (boxesChanged && node._rightRailEl && typeof node.buildSettingsDeck === "function") {
        node.buildSettingsDeck(node._rightRailEl);
    }

    node.regionalEngine?._updatePromptBarState?.();
    if (typeof node.renderPreviewDeck === "function") {
        node.renderPreviewDeck();
    }
    if (typeof node.updateTokenHealthMeter === "function") {
        node.updateTokenHealthMeter();
    }
    if (node._activeChassisModal?.win && typeof node.chipEngine?.refreshVisibleBadges === "function") {
        node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
    }
}

export function syncBusLaneFromSocket(node, targetSocket) {
    if (!targetSocket || targetSocket === "None" || targetSocket === "Unbound" || targetSocket === "No Sockets Available") {
        clearOwnedBusEntries(node, null);
        return;
    }
    const sNode = getSocketNodeForChannel(targetSocket);
    if (sNode) {
        const liveLane = (sNode._isDormant || sNode.properties?.bus_lane === 0)
            ? 0
            : (sNode.properties?.bus_lane !== undefined ? sNode.properties.bus_lane : 1);
        node.lane = liveLane;
        node.properties = node.properties || {};
        node.properties.bus_lane = node.lane;
        clearOwnedBusEntries(node, liveLane > 0 ? liveLane : null);
        node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
        if (typeof node.clearLiveExecutedCache === "function") {
            node.clearLiveExecutedCache();
        } else {
            node._liveExecutedPositive = null;
            node._liveExecutedNegative = null;
            node._liveExecutedRegionalPrompts = null;
        }
        node.sniffUpstreamHighway();
        node.syncLoraTriggersFromBus();
        node.onEngineStateSync();
        if (node._activeChassisModal) {
            refreshModalAfterLoraSync(node, null, null, true);
        }
    } else {
        clearOwnedBusEntries(node, null);
    }
}

export function syncLoraTriggersFromBus(node, options = {}) {
    if (node._isConfiguring || !node._isHydrated) return false;
    const prevSyncingFromLoraBus = Boolean(node._isSyncingFromLoraBus);
    node._isSyncingFromLoraBus = true;
    try {
    const lane = resolveLiveLipServiceLane(node);
    const rawLoraChannel = lane > 0 ? window.SSG_BUS?.channels?.[lane]?.loras : null;
    const isDormantChannel = (lane === 0) || !rawLoraChannel || rawLoraChannel.is_dormant === true;
    const loraChannel = isDormantChannel ? null : rawLoraChannel;

    const currentPublisherId = (!isDormantChannel && loraChannel?.node_id !== undefined && loraChannel?.node_id !== null)
        ? `${loraChannel.node_id}::${loraChannel.active_slot || "A"}::L${lane}`
        : null;
    const prevPublisherId = node._lastLoraPublisherId ?? null;
    const publisherChanged = Boolean(
        prevPublisherId !== null && prevPublisherId !== currentPublisherId
    );
    node._lastLoraPublisherId = currentPublisherId;

    const prevBoxCount = node.regionalEngine?.boxes?.size || 0;
    const prevBoxIds = node.regionalEngine?.boxes
        ? Array.from(node.regionalEngine.boxes.keys()).sort((a, b) => a - b).join(",")
        : "";

    if (!node.generatorEngine?.isArmed || publisherChanged) {
        if (typeof node.clearLiveExecutedCache === "function") {
            node.clearLiveExecutedCache();
        } else {
            node._liveExecutedPositive = null;
            node._liveExecutedNegative = null;
            node._liveExecutedRegionalPrompts = null;
        }
    }

    const globalStack = isDormantChannel
        ? []
        : (Array.isArray(loraChannel?.stack) ? loraChannel.stack : [])
            .filter(item => item && item.bypass !== true && item.enabled !== false)
            .map(item => Object.assign({}, item, { _from_regional_stack: false }));
    const regionalStack = isDormantChannel
        ? []
        : (Array.isArray(loraChannel?.regional_stack) ? loraChannel.regional_stack : [])
            .filter(item => item && item.bypass !== true && item.enabled !== false)
            .map(item => Object.assign({}, item, { _from_regional_stack: true }));
    const mountedRegionalStack = isDormantChannel
        ? []
        : (Array.isArray(loraChannel?.mounted_regional_stack)
            ? loraChannel.mounted_regional_stack
            : (Array.isArray(loraChannel?.regional_stack) ? loraChannel.regional_stack : []))
            .filter(item => item && item.name)
            .map(item => Object.assign({}, item, { _from_regional_stack: true }));
    const loraStack = [...globalStack, ...regionalStack];

    const evictedAnchors = (!isDormantChannel && Array.isArray(loraChannel?.evicted_anchors)) ? loraChannel.evicted_anchors : [];
    const removedLoraFiles = (!isDormantChannel && Array.isArray(loraChannel?.removed_lora_files)) ? loraChannel.removed_lora_files : [];
    const removedSlotIds = (!isDormantChannel && Array.isArray(loraChannel?.removed_slot_ids)) ? loraChannel.removed_slot_ids : [];
    const rawReplacedSlotMap = (!isDormantChannel && loraChannel?.replaced_slot_map && typeof loraChannel.replaced_slot_map === "object")
        ? loraChannel.replaced_slot_map
        : {};
    const virtualDeckId = "deck_lora_triggers";

    if (evictedAnchors.length > 0) {
        for (const deadAnchor of evictedAnchors) {
            const regex = new RegExp(`\\b${deadAnchor.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')}\\b,?\\s*`, "gi");
            if (node.regionalEngine?.boxes) {
                for (const box of node.regionalEngine.boxes.values()) {
                    if (box.prompt && typeof box.prompt === "string") {
                        box.prompt = box.prompt.replace(regex, "").trim();
                    }
                    if (box.user_prompt && typeof box.user_prompt === "string") {
                        box.user_prompt = box.user_prompt.replace(regex, "").trim();
                    }
                }
            }
        }
    }

    if (!node._persistedLoraTriggers || typeof node._persistedLoraTriggers !== "object") {
        node._persistedLoraTriggers = {};
    }
    if (!node._mutedRegionalBoxes || typeof node._mutedRegionalBoxes !== "object") {
        node._mutedRegionalBoxes = {};
    }

    // 1. Bulletproof Backup: Snapshot active card_lora_* selections before rebuilding deck.
    // Never snapshot/carry over outgoing publisher selections when the LoRA publisher ID changed
    // across a Router bank flip (e.g. Bank B's LoRA Toolbox -> Bank A's LoRA Toolbox or empty Bank A).
    const skipBackup = Boolean(options?.skipBackup || node._skipNextLoraVaultBackup || publisherChanged);
    if (!skipBackup) {
        snapshotLoraTriggersToVault(node);
    }

    const removedSlotIdSet = new Set(
        removedSlotIds.map(id => normalizeLoraVaultKey(id)).filter(Boolean)
    );
    const removedNormFileSet = new Set(
        removedLoraFiles.map(f => normalizeLoraFileKey(f)).filter(Boolean)
    );
    const replacedSlotMap = new Map();
    for (const [rawOld, rawNew] of Object.entries(rawReplacedSlotMap)) {
        const oldK = normalizeLoraVaultKey(rawOld);
        const newK = normalizeLoraVaultKey(rawNew);
        if (oldK && newK && oldK !== newK) {
            replacedSlotMap.set(oldK, newK);
            removedSlotIdSet.add(oldK);
        }
    }

    // 1B. Purge replaced or permanently deleted LoRAs (by slot.id and filename) from vault & muted stash
    if (removedSlotIdSet.size > 0 || removedNormFileSet.size > 0) {
        const activeSlotIds = new Set(
            loraStack.map(s => (s?.id ? normalizeLoraVaultKey(s.id) : "")).filter(Boolean)
        );
        for (const deadId of removedSlotIdSet) {
            if (Object.prototype.hasOwnProperty.call(node._persistedLoraTriggers, deadId)) {
                delete node._persistedLoraTriggers[deadId];
            }
            if (replacedSlotMap.has(deadId) && Object.prototype.hasOwnProperty.call(node._mutedRegionalBoxes, deadId)) {
                delete node._mutedRegionalBoxes[deadId];
            }
        }
        for (const removedFile of removedLoraFiles) {
            const normKey = normalizeLoraFileKey(removedFile);
            if (normKey && Object.prototype.hasOwnProperty.call(node._persistedLoraTriggers, normKey)) {
                delete node._persistedLoraTriggers[normKey];
            }
            if (removedFile && Object.prototype.hasOwnProperty.call(node._persistedLoraTriggers, removedFile)) {
                delete node._persistedLoraTriggers[removedFile];
            }
        }
        for (const [vKey, rec] of Object.entries(node._persistedLoraTriggers)) {
            if (activeSlotIds.has(vKey)) continue;
            const recFile = normalizeLoraFileKey(rec?._lora_file);
            if (removedSlotIdSet.has(vKey) || (recFile && removedNormFileSet.has(recFile))) {
                delete node._persistedLoraTriggers[vKey];
            }
        }
    }

    // 2. Purge ghost keys from active selections
    for (const cId of Array.from(node.chipEngine.selections.keys())) {
        if (cId.startsWith("card_lora_")) {
            node.chipEngine.selections.delete(cId);
        }
    }

    // 3. Delete existing virtual deck
    const existingDeck = node.chipEngine.decks.get(virtualDeckId);
    if (existingDeck) {
        for (const section of existingDeck.sections || []) {
            for (const card of section.cards || []) {
                node.chipEngine.cardLookup.delete(card.card_id);
            }
        }
        node.chipEngine.decks.delete(virtualDeckId);
    }

    const syncAutoBoxesForCurrentMode = (charCount) => {
        const prevCharCount = typeof node._lastBusRegionalCharCount === "number" ? node._lastBusRegionalCharCount : 0;
        node._lastBusRegionalCharCount = charCount;
        if (node._manualCastSizeLock) return;
        const effectiveCast = String(node.castSize || "AUTO").toUpperCase();
        if (effectiveCast !== "AUTO") return;

        if (!node.generatorEngine?.isArmed) {
            if (typeof node.syncAutoCastSizeIdle === "function") {
                node.syncAutoCastSizeIdle(charCount);
            } else if (typeof node.regionalEngine?.syncAutoBoxes === "function") {
                node.regionalEngine.syncAutoBoxes(charCount >= 2 ? Math.min(6, charCount) : 0);
            }
            return;
        }

        const hasGlobalLock = Boolean(
            (typeof node.hasGlobalCharLoraOnly === "function" && node.hasGlobalCharLoraOnly())
            || (typeof node.hasManualGlobalDnaLock === "function" && node.hasManualGlobalDnaLock())
        );
        if (hasGlobalLock) return;

        const currentBoxes = node.regionalEngine?.boxes ? Array.from(node.regionalEngine.boxes.values()) : [];
        const currentAutoN = currentBoxes.length;
        const cappedChar = Math.min(6, Math.max(0, charCount));
        let targetArmedCount = currentAutoN;
        if (cappedChar < prevCharCount || (cappedChar === 0 && publisherChanged)) {
            targetArmedCount = cappedChar >= 2 ? cappedChar : 0;
        } else if (cappedChar >= 2) {
            targetArmedCount = Math.max(currentAutoN, cappedChar);
        }
        if (targetArmedCount !== currentAutoN && typeof node.regionalEngine?.syncAutoBoxes === "function") {
            node.regionalEngine.syncAutoBoxes(targetArmedCount);
        }
    };

    const mountedRegionalSubjects = mountedRegionalStack.filter(isRegionalSubjectItem);
    const activeRegionalSubjects = regionalStack.filter(isRegionalSubjectItem);
    const mutedRegionalSubjects = mountedRegionalSubjects.filter(it => it.enabled === false || it.bypass === true);
    const totalRegionalCharCount = activeRegionalSubjects.length;
    node._lastBusRegionalCharCount = totalRegionalCharCount;

    // 3B. Run owner_slot_id-aware mute stash, unmute restore, delete compaction & auto-spawn BEFORE empty-stack exit
    const { ownedBoxIdBySlotKey, boxesMutated } = syncRegionalBoxLifecycle(node, {
        isDormantChannel,
        publisherChanged,
        hasLiveChannel: Boolean(loraChannel),
        activeRegionalSubjects,
        mutedRegionalSubjects,
        mountedRegionalSubjects,
        removedSlotIdSet,
        removedNormFileSet,
        replacedSlotMap,
        syncAutoBoxesFallback: syncAutoBoxesForCurrentMode
    });

    // If the model temporarily disconnected, LoRAs are muted/parked on B0, or bus hasn't broadcasted yet, do not wipe saved vault
    if (!loraStack || loraStack.length === 0) {
        if (!node._isConfiguring) {
            node.onEngineStateSync();
            if (!options?.deferModalRefresh) {
                refreshModalAfterLoraSync(node, prevBoxCount, prevBoxIds, boxesMutated);
            }
        }
        return false;
    }

    node._skipNextLoraVaultBackup = false;

    const activeRegionalBoxes = node.regionalEngine?.boxes;
    const remapRestoredBoxes = (boxList, fallbackBox) => {
        const clean = sanitizeBoxList(boxList);
        if (!activeRegionalBoxes || activeRegionalBoxes.size === 0) return clean;
        const remapped = [];
        const seen = new Set();
        for (const b of clean) {
            const target = (b > 0 && !activeRegionalBoxes.has(b)) ? fallbackBox : b;
            if (Number.isInteger(target) && target >= 0 && target <= 6 && !seen.has(target)) {
                seen.add(target);
                remapped.push(target);
            }
        }
        return remapped;
    };

    const sections = [];
    let charIndex = 0;
    const migratedLegacyFileKeys = new Set();
    const nameOccurrences = new Map();
    const nameTotals = new Map();
    for (const it of loraStack) {
        if (!it || !it.name) continue;
        const nKey = `${it._from_regional_stack ? "R" : "G"}::${String(it.name).toLowerCase()}`;
        nameTotals.set(nKey, (nameTotals.get(nKey) || 0) + 1);
    }

    loraStack.forEach((item, loraIdx) => {
        if (!item || !item.name) return;

        const isFromRegional = Boolean(item._from_regional_stack);
        const clsLower = String(item.classification || "").trim().toLowerCase();
        const isExcludedRegionalClass = (
            clsLower === "detail/concept" ||
            clsLower === "attire/clothing"
        );
        const isStyleLora = isFromRegional
            ? isExcludedRegionalClass
            : (
                clsLower === "style/aesthetic" ||
                clsLower === "style" ||
                clsLower === "detail/concept" ||
                clsLower === "attire/clothing" ||
                (!clsLower && /style|aesthetic|art|concept|lighting|render/i.test(item.name))
            );

        const slotKey = item.id ? normalizeLoraVaultKey(item.id) : "";
        const fileKey = normalizeLoraFileKey(item.file || item.name);
        let defaultTargetBox = 0;
        if (isFromRegional && !isExcludedRegionalClass) {
            charIndex++;
            const ownedId = (slotKey && ownedBoxIdBySlotKey.has(slotKey))
                ? ownedBoxIdBySlotKey.get(slotKey)
                : (fileKey && ownedBoxIdBySlotKey.has(fileKey) ? ownedBoxIdBySlotKey.get(fileKey) : null);
            defaultTargetBox = ownedId !== null ? ownedId : Math.min(6, charIndex);
        } else if (!isFromRegional && !isStyleLora) {
            defaultTargetBox = 0;
        }

        const stackLabel = (isFromRegional || item.classification === "Subject/Character") ? "[R]" : "[G]";
        const nKey = `${isFromRegional ? "R" : "G"}::${String(item.name).toLowerCase()}`;
        const isDuplicateSlot = (nameTotals.get(nKey) || 0) > 1;
        const effectiveSlotKey = slotKey || (isDuplicateSlot ? `slot_${isFromRegional ? "r" : "g"}_idx${loraIdx}_${fileKey || "lora"}` : "");
        const vaultKey = effectiveSlotKey || fileKey;
        const safeSlotToken = effectiveSlotKey
            ? effectiveSlotKey.replace(/[^a-zA-Z0-9_-]/g, "_")
            : `idx${loraIdx}`;

        const sectionId = `sec_lora_${loraIdx}_${safeSlotToken}_${item.name.replace(/[^a-zA-Z0-9_-]/g, "_")}`;
        const weightStr = Number(item.model_weight || 1.0).toFixed(2);

        const occNum = (nameOccurrences.get(nKey) || 0) + 1;
        nameOccurrences.set(nKey, occNum);
        const dupSuffix = isDuplicateSlot ? ` #${occNum}` : "";
        const sectionLabel = `${stackLabel} ${item.name}${dupSuffix} (STR: ${weightStr})`;

        const cards = [];
        const seenTokens = new Set();
        let anchorText = "";

        if (item.primary_anchor && item.primary_anchor.trim()) {
            anchorText = item.primary_anchor.trim();
        } else if (item.name) {
            anchorText = item.name.replace(/\.[^/.]+$/, "").replace(/[_-]/g, " ").trim();
        }

        const section = {
            section_id: sectionId,
            section_label: sectionLabel,
            mutually_exclusive: false,
            _lora_vault_key: vaultKey,
            cards: cards
        };

        // Load persistent memory keyed strictly by per-slot key (migrating legacy file-keyed entry once only for non-duplicate slots)
        let hasHistory = Boolean(effectiveSlotKey && Object.prototype.hasOwnProperty.call(node._persistedLoraTriggers, effectiveSlotKey));
        let savedMemory = hasHistory ? node._persistedLoraTriggers[effectiveSlotKey] : null;
        if (!hasHistory && !isDuplicateSlot && fileKey && !migratedLegacyFileKeys.has(fileKey) && Object.prototype.hasOwnProperty.call(node._persistedLoraTriggers, fileKey)) {
            const migrated = clonePersistedLoraTriggers({ [fileKey]: node._persistedLoraTriggers[fileKey] })[fileKey];
            savedMemory = migrated || { anchorBoxes: [], tagBoxes: {} };
            hasHistory = true;
            migratedLegacyFileKeys.add(fileKey);
            if (effectiveSlotKey) {
                node._persistedLoraTriggers[effectiveSlotKey] = savedMemory;
                delete node._persistedLoraTriggers[fileKey];
            }
        }
        if (!savedMemory) {
            savedMemory = { anchorBoxes: [], tagBoxes: {} };
            if (effectiveSlotKey) {
                node._persistedLoraTriggers[effectiveSlotKey] = savedMemory;
            }
        }

        const currentSeedSignature = buildSelectedTriggerSignature(item.selected_triggers);
        const toolboxTriggersChanged = Boolean(
            hasHistory
            && typeof savedMemory.seedSignature === "string"
            && currentSeedSignature !== savedMemory.seedSignature
        );

        let effectiveTargetBoxes = [defaultTargetBox];
        if (toolboxTriggersChanged) {
            const existingBoxes = new Set(sanitizeBoxList(savedMemory.anchorBoxes));
            if (savedMemory.tagBoxes && typeof savedMemory.tagBoxes === "object") {
                for (const bList of Object.values(savedMemory.tagBoxes)) {
                    for (const b of sanitizeBoxList(bList)) existingBoxes.add(b);
                }
            }
            if (existingBoxes.size === 0 && Array.isArray(savedMemory.lastTargetBoxes)) {
                for (const b of sanitizeBoxList(savedMemory.lastTargetBoxes)) existingBoxes.add(b);
            }
            if (existingBoxes.size > 0) {
                const remappedExisting = remapRestoredBoxes(Array.from(existingBoxes), defaultTargetBox);
                if (remappedExisting.length > 0) {
                    effectiveTargetBoxes = remappedExisting;
                }
            }
            hasHistory = false;
        }
        section._target_boxes = [...effectiveTargetBoxes];
        savedMemory.lastTargetBoxes = [...effectiveTargetBoxes];

        const savedTagBoxesLower = new Map();
        if (hasHistory && savedMemory?.tagBoxes && typeof savedMemory.tagBoxes === "object") {
            for (const [savedTag, boxes] of Object.entries(savedMemory.tagBoxes)) {
                const cleanBoxes = sanitizeBoxList(boxes);
                if (cleanBoxes.length > 0) {
                    savedTagBoxesLower.set(String(savedTag || "").trim().toLowerCase(), cleanBoxes);
                }
            }
        }

        const seedSelectedLower = new Set(
            Array.isArray(item.selected_triggers)
                ? item.selected_triggers.map(t => String(t || "").trim().toLowerCase()).filter(Boolean)
                : []
        );

        const isCharLora = String(item.classification || "").trim() === "Subject/Character";
        const physCoreSource = isCharLora
            ? (Array.isArray(item.physical_descriptors?.core) && item.physical_descriptors.core.length > 0
                ? item.physical_descriptors.core
                : (Array.isArray(item.core_physical_triggers) ? item.core_physical_triggers : []))
            : [];
        const physSecSource = isCharLora
            ? (Array.isArray(item.physical_descriptors?.secondary) && item.physical_descriptors.secondary.length > 0
                ? item.physical_descriptors.secondary
                : (Array.isArray(item.secondary_physical_triggers) ? item.secondary_physical_triggers : []))
            : [];
        const physCoreLower = new Set(physCoreSource.map(t => String(t || "").trim().toLowerCase()).filter(Boolean));
        const physSecLower = new Set(physSecSource.map(t => String(t || "").trim().toLowerCase()).filter(Boolean));
        const seenNormalizedStems = new Set();
        const loraVersionSuffixRe = /(?:[\s_-]+(?:v\d+(?:\.\d+)?|ver\d+|ilxl|il|xl|sdxl|pony|pdxl|noob|noobai|flux|lora|ckpt|fp16|bf16|final|beta|alpha|rev\d+|r\d+))+$/i;
        const normLoraKey = (raw) => String(raw || "").trim().toLowerCase().replace(/[_\s-]+/g, " ").trim();
        const normLoraStem = (raw) => {
            const n = normLoraKey(raw);
            return n.replace(loraVersionSuffixRe, "").replace(/[_\s-]+/g, " ").trim() || n;
        };

        if (anchorText) {
            const cardId = `card_lora_${loraIdx}_${safeSlotToken}_anchor`;
            seenTokens.add(normLoraKey(anchorText));
            seenNormalizedStems.add(normLoraStem(anchorText));
            const cardObj = {
                card_id: cardId,
                label: `★ ${anchorText}`,
                tokens: { natural: anchorText, prose: anchorText },
                _lora_file: item.file || item.name,
                _lora_slot_id: effectiveSlotKey || null,
                _lora_vault_key: vaultKey,
                _seed_signature: currentSeedSignature,
                _target_boxes: [...effectiveTargetBoxes],
                _from_regional_stack: isFromRegional,
                _is_primary_anchor: true,
                _lora_classification: item.classification || ""
            };
            cards.push(cardObj);
            node.chipEngine.cardLookup.set(cardId, {
                card: cardObj,
                section,
                deck_id: virtualDeckId
            });

            if (hasHistory) {
                const savedAnchorBoxes = remapRestoredBoxes(savedMemory.anchorBoxes, defaultTargetBox);
                if (savedAnchorBoxes.length > 0) {
                    node.chipEngine.selections.set(cardId, new Set(savedAnchorBoxes));
                }
            } else if (toolboxTriggersChanged) {
                if (seedSelectedLower.has(anchorText.toLowerCase())) {
                    node.chipEngine.selections.set(cardId, new Set(effectiveTargetBoxes));
                }
            } else {
                const shouldSeedAnchor = seedSelectedLower.size === 0 || seedSelectedLower.has(anchorText.toLowerCase());
                if (shouldSeedAnchor) {
                    node.chipEngine.selections.set(cardId, new Set(effectiveTargetBoxes));
                }
            }
        }

        // Ingest all_triggers (falling back to author_triggers / triggers) so every LoRA Toolbox chip renders
        const primaryTagSource = (Array.isArray(item.all_triggers) && item.all_triggers.length > 0)
            ? item.all_triggers
            : (Array.isArray(item.author_triggers) && item.author_triggers.length > 0
                ? item.author_triggers
                : (Array.isArray(item.triggers) ? item.triggers : []));
        const combinedTagCandidates = [
            ...physCoreSource,
            ...physSecSource,
            ...primaryTagSource,
            ...(Array.isArray(item.author_triggers) ? item.author_triggers : []),
            ...(Array.isArray(item.selected_triggers) ? item.selected_triggers : [])
        ];

        combinedTagCandidates.forEach((tagStr, tagIdx) => {
            if (!tagStr || typeof tagStr !== "string") return;
            const cleanTag = tagStr.trim();
            const cleanLower = cleanTag.toLowerCase();
            const normKey = normLoraKey(cleanTag);
            const stemKey = normLoraStem(cleanTag);
            if (!cleanTag || !normKey || seenTokens.has(normKey)) return;
            if (stemKey && seenNormalizedStems.has(stemKey)) return;
            seenTokens.add(normKey);
            if (stemKey && (stemKey !== normKey || stemKey.length >= 3)) {
                seenNormalizedStems.add(stemKey);
            }

            const physTier = isCharLora
                ? (physCoreLower.has(cleanLower) ? "core" : (physSecLower.has(cleanLower) ? "secondary" : null))
                : null;
            const isPhysicalDesc = Boolean(physTier);

            const cardId = `card_lora_${loraIdx}_${safeSlotToken}_tag_${tagIdx}`;
            const cardObj = {
                card_id: cardId,
                label: isPhysicalDesc ? `◆ ${cleanTag}` : cleanTag,
                tokens: { natural: cleanTag, prose: cleanTag },
                _lora_file: item.file || item.name,
                _lora_slot_id: effectiveSlotKey || null,
                _lora_vault_key: vaultKey,
                _seed_signature: currentSeedSignature,
                _target_boxes: [...effectiveTargetBoxes],
                _from_regional_stack: isFromRegional,
                _is_physical_descriptor: isPhysicalDesc,
                _physical_tier: physTier,
                _lora_classification: item.classification || ""
            };
            cards.push(cardObj);
            node.chipEngine.cardLookup.set(cardId, {
                card: cardObj,
                section,
                deck_id: virtualDeckId
            });

            // Reconcile tags: Character/Subject LoRAs always auto-select ★ Primary Anchor + ◆ physical triggers
            // (Global & Regional, armed or disarmed); non-Character LoRAs keep ★ Primary Anchor only on initial seed.
            if (hasHistory) {
                const exactBoxes = savedMemory?.tagBoxes?.[cleanTag];
                const restoredBoxes = remapRestoredBoxes(exactBoxes || savedTagBoxesLower.get(cleanLower), defaultTargetBox);
                if (restoredBoxes.length > 0) {
                    node.chipEngine.selections.set(cardId, new Set(restoredBoxes));
                }
            } else if (toolboxTriggersChanged) {
                if (seedSelectedLower.has(cleanLower)) {
                    node.chipEngine.selections.set(cardId, new Set(effectiveTargetBoxes));
                }
            } else if (isCharLora && isPhysicalDesc) {
                node.chipEngine.selections.set(cardId, new Set(effectiveTargetBoxes));
            } else if (!isPhysicalDesc && seedSelectedLower.size > 0 && seedSelectedLower.has(cleanLower)) {
                node.chipEngine.selections.set(cardId, new Set(effectiveTargetBoxes));
            }
        });
        sections.push(section);
    });

    const virtualDeck = {
        deck_id: virtualDeckId,
        name: "LoRA Triggers",
        tab_label: "LoRA Triggers",
        target_scopes: ["all", "lip_service"],
        sections: sections
    };
    node.chipEngine.decks.set(virtualDeckId, virtualDeck);

    // Record newly seeded LoRAs into the persistent vault immediately
    snapshotLoraTriggersToVault(node);

    // Force immediate UI Sync to redraw the canvas prompt box with the recovered tokens
    node.onEngineStateSync();
    if (!options?.deferModalRefresh) {
        refreshModalAfterLoraSync(node, prevBoxCount, prevBoxIds, boxesMutated);
    }

    return true;
    } finally {
        node._isSyncingFromLoraBus = prevSyncingFromLoraBus;
    }
}

export function computeBusTickFingerprint(node) {
    const lane = resolveLiveLipServiceLane(node);
    const ch = lane > 0 ? window.SSG_BUS?.channels?.[lane] : null;
    const signal = SSGBusEngine.getHighwaySignal(node);
    const detectedFamily = (signal && signal.is_bound && !signal.is_dormant && signal.family_key && signal.family_key !== "UNKNOWN")
        ? signal.family_key
        : (node.upstreamFamily || "");
    const nagEnabled = Boolean(ch?.sampling?.nag_enabled);
    const rawLoras = lane > 0 ? ch?.loras : null;
    const isDormantLoras = (lane === 0) || !rawLoras || rawLoras.is_dormant === true;
    const mapStack = (arr) => {
        if (!Array.isArray(arr) || arr.length === 0) return "";
        return arr.map((it) => {
            if (!it || typeof it !== "object") return "";
            const selTrig = buildSelectedTriggerSignature(it.selected_triggers);
            const w = Number(it.model_weight ?? 1.0);
            const wStr = Number.isFinite(w) ? w.toFixed(3) : "1.000";
            return [
                it.id || "",
                normalizeLoraFileKey(it.file || it.name || ""),
                wStr,
                it.bypass === true ? "1" : "0",
                it.enabled === false ? "0" : "1",
                selTrig
            ].join("~");
        }).join(";");
    };
    const stackSig = isDormantLoras ? "" : mapStack(rawLoras.stack);
    const regStackSig = isDormantLoras ? "" : mapStack(rawLoras.regional_stack);
    const mountedRegSig = isDormantLoras ? "" : mapStack(rawLoras.mounted_regional_stack);
    const evictedSig = (!isDormantLoras && Array.isArray(rawLoras.evicted_anchors))
        ? rawLoras.evicted_anchors.map(a => String(a || "").trim().toLowerCase()).filter(Boolean).sort().join(",")
        : "";
    const removedIdsSig = (!isDormantLoras && Array.isArray(rawLoras.removed_slot_ids))
        ? rawLoras.removed_slot_ids.map(id => String(id || "").trim()).filter(Boolean).sort().join(",")
        : "";
    const removedFilesSig = (!isDormantLoras && Array.isArray(rawLoras.removed_lora_files))
        ? rawLoras.removed_lora_files.map(f => normalizeLoraFileKey(f)).filter(Boolean).sort().join(",")
        : "";
    const pubSig = (!isDormantLoras && rawLoras?.node_id !== undefined && rawLoras?.node_id !== null)
        ? `${rawLoras.node_id}:${rawLoras.active_slot || "A"}`
        : "";
    return `L${lane}|F:${detectedFamily}|U:${node.upstreamFamily || ""}|N:${nagEnabled ? 1 : 0}|P:${pubSig}|S:${stackSig}|R:${regStackSig}|MR:${mountedRegSig}|E:${evictedSig}|RI:${removedIdsSig}|RF:${removedFilesSig}`;
}

export function bindBusHooks(node) {
    if (node._ssgBusHooksBound) return;
    node._ssgBusHooksBound = true;

    const runBusRefreshPass = () => {
        const liveLane = resolveLiveLipServiceLane(node);
        const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
        const isUnbound = !targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound";
        if (isUnbound || liveLane === 0) {
            clearOwnedBusEntries(node, null);
        } else {
            clearOwnedBusEntries(node, liveLane);
        }
        node.sniffUpstreamHighway();
        node.syncLoraTriggersFromBus();
        node.updateCondModeVisibility();
        node._lastBusTickFingerprint = computeBusTickFingerprint(node);
        if (typeof node._syncLipSettingsGate === "function") {
            node._syncLipSettingsGate();
        }
    };

    const cancelSettledRefresh = () => {
        if (node._settledBusRefreshTimer) {
            clearTimeout(node._settledBusRefreshTimer);
            node._settledBusRefreshTimer = null;
        }
    };

    const scheduleSettledRefresh = () => {
        cancelSettledRefresh();
        if (isCanvasHydrating(node)) return;
        node._settledBusRefreshTimer = setTimeout(() => {
            node._settledBusRefreshTimer = null;
            if (!node._ssgBusHooksBound || isCanvasHydrating(node)) return;
            runBusRefreshPass();
        }, 25);
    };

    node._busUnsubscribe = SSGBusEngine.subscribeToBus(node, (signal, detail) => {
        if (detail?.source === "canvas_hydrated") {
            return;
        }
        if (isCanvasHydrating(node)) {
            cancelSettledRefresh();
            return;
        }
        resolveLiveLipServiceLane(node);
        node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
        if (signal.lane !== null) {
            node.lane = signal.lane;
            node.properties = node.properties || {};
            node.properties.bus_lane = node.lane;
        }
        if (detail?.source === "sampling") {
            const lane = node.lane !== undefined ? node.lane : 1;
            const nagNow = Boolean(
                detail?.nag_enabled !== undefined
                    ? detail.nag_enabled
                    : window.SSG_BUS?.channels?.[lane]?.sampling?.nag_enabled
            );
            if (node._lastNagEnabled !== nagNow) {
                node._lastNagEnabled = nagNow;
                if (node.condMode === "AUTO") {
                    node.updateCondModeVisibility();
                    node.seedQualityPills();
                }
                node.onEngineStateSync();
            }
        }
        if (
            detail?.source === "model_loader"
            || detail?.source === "highway"
            || detail?.source === "initial_subscription"
            || (signal?.family_key && signal.family_key !== "UNKNOWN" && signal.family_key !== node.upstreamFamily)
        ) {
            resolveLiveLipServiceLane(node);
            if (!node.generatorEngine?.isArmed && typeof node.clearLiveExecutedCache === "function") {
                node.clearLiveExecutedCache();
            }
            node.sniffUpstreamHighway();
        }
        if (detail?.source === "loras") {
            if (detail?.origin === "lip_service_mirror" && detail?.origin_node_id === node.id) {
                return;
            }
            resolveLiveLipServiceLane(node);
            if (!node.generatorEngine?.isArmed && typeof node.clearLiveExecutedCache === "function") {
                node.clearLiveExecutedCache();
            }
            node.syncLoraTriggersFromBus();
        }
    });

    const onMatrixHydrated = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (isCanvasHydrating(node)) {
            cancelSettledRefresh();
            return;
        }
        runBusRefreshPass();
    };

    const onBusRefresh = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (isCanvasHydrating(node) || isRedundantFlushNetworkEvent(node, e)) {
            cancelSettledRefresh();
            return;
        }
        node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
        runBusRefreshPass();
        scheduleSettledRefresh();
    };

    const onBusSyncTick = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (isCanvasHydrating(node)) {
            cancelSettledRefresh();
            return;
        }
        const fp = computeBusTickFingerprint(node);
        if (node._lastBusTickFingerprint === fp) {
            return;
        }
        node._lastBusTickFingerprint = fp;
        node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
        runBusRefreshPass();
        scheduleSettledRefresh();
    };

    const onBusLaneFlushed = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (isCanvasHydrating(node)) {
            cancelSettledRefresh();
            return;
        }
        const liveLane = resolveLiveLipServiceLane(node);
        if (e.detail?.lane === undefined || e.detail?.lane === liveLane) {
            node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
            if (typeof node.clearLiveExecutedCache === "function") {
                node.clearLiveExecutedCache();
            } else {
                node._liveExecutedPositive = null;
                node._liveExecutedNegative = null;
                node._liveExecutedRegionalPrompts = null;
            }
            // We intentionally DO NOT wipe the workspace (importSlotPayload) here.
            // A momentary model swap or unplugged wire should never destroy manual work.
            node.sniffUpstreamHighway();
            node.syncLoraTriggersFromBus();
            node._lastBusTickFingerprint = computeBusTickFingerprint(node);
            if (node._activeChassisModal) {
                refreshModalAfterLoraSync(node, null, null, true);
            }
            if (typeof node._syncLipSettingsGate === "function") {
                node._syncLipSettingsGate();
            }
        }
    };

    const onCanvasHydrated = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        cancelSettledRefresh();
        node._busTelemetrySeq = (node._busTelemetrySeq || 0) + 1;
        runBusRefreshPass();
        if (typeof node.updateTelemetryWidget === "function") {
            node.updateTelemetryWidget();
        }
        if (typeof node.onEngineStateSync === "function") {
            node.onEngineStateSync();
        }
        if (typeof node._syncLipSettingsGate === "function") {
            node._syncLipSettingsGate(true);
        }
        node._workflowHydrated = false;
    };

    const onAspectRatioUpdated = (e) => {
        if (!isEventForNodeCanvas(node, e)) return;
        if (isCanvasHydrating(node)) return;
        if (e?.detail?.source !== "puppeteer") return;
        if (node._isSyncingAspectFromPuppeteer) return;
        const liveLane = resolveLiveLipServiceLane(node);
        if (liveLane <= 0 || e?.detail?.lane !== liveLane) return;
        if (typeof node.applyAspectFromPuppeteer === "function") {
            node.applyAspectFromPuppeteer(e.detail.aspect_ratio || "1:1", {
                clearFramingCombo: Boolean(e.detail.clear_framing_combo)
            });
        }
    };

    node._busWindowListeners = [
        ["ssg:matrix_hydrated", onMatrixHydrated],
        ["ssg:network_updated", onBusRefresh],
        ["ssg:socket_lane_changed", onBusRefresh],
        ["ssg:bus_sync_tick", onBusSyncTick],
        ["ssg:bus_lane_flushed", onBusLaneFlushed],
        ["ssg:canvas_hydrated", onCanvasHydrated],
        ["ssg:aspect_ratio_updated", onAspectRatioUpdated]
    ];

    for (const [evtName, handler] of node._busWindowListeners) {
        window.addEventListener(evtName, handler);
    }
}

export function unbindBusHooks(node) {
    if (node._settledBusRefreshTimer) {
        clearTimeout(node._settledBusRefreshTimer);
        node._settledBusRefreshTimer = null;
    }
    if (Array.isArray(node._busWindowListeners)) {
        for (const [evtName, handler] of node._busWindowListeners) {
            window.removeEventListener(evtName, handler);
        }
        node._busWindowListeners = [];
    }
    node._lastBusTickFingerprint = null;
    node._ssgBusHooksBound = false;
    clearOwnedBusEntries(node, null);
}

export function sniffUpstreamHighway(node) {
    resolveLiveLipServiceLane(node);
    const signal = SSGBusEngine.getHighwaySignal(node);
    let detectedFamily = null;
    let detectedCheckpoint = "";

    if (signal && signal.is_bound && !signal.is_dormant && signal.model_state && signal.family_key && signal.family_key !== "UNKNOWN") {
        detectedFamily = signal.family_key;
        detectedCheckpoint = signal.banner_text || "";
    } else if (app.graph) {
        const wireInfo = sniffPhysicalModelWireThroughRouter(node, app);
        if (wireInfo?.family_key) {
            detectedFamily = wireInfo.family_key;
            detectedCheckpoint = wireInfo.model_name || "";
        } else if (signal && signal.is_bound && signal.family_key && signal.family_key !== "UNKNOWN") {
            detectedFamily = signal.family_key;
            detectedCheckpoint = signal.banner_text || "";
        }
    } else if (signal && signal.is_bound && signal.family_key && signal.family_key !== "UNKNOWN") {
        detectedFamily = signal.family_key;
        detectedCheckpoint = signal.banner_text || "";
    }

    // If the signal is temporarily dead during a swap/unplug, do not fall back 
    // and trigger a destructive cross-cluster wipe. Just hold the current state.
    if (!detectedFamily) {
        return;
    }

    const newFamily = detectedFamily;

    // Comprehensive Architecture Family Clustering (Synced with ssg_model_matrix.py)
    const CLUSTERS = {
        SD15: ["sd15", "sd2"],
        SDXL: ["sdxl_base", "sdxl_turbo", "sdxl_lightning", "pony_v6", "illustrious", "illustrious_finetune", "illustrious_pie", "pixart", "auraflow", "kolors"],
        FLUX: ["flux_dev", "flux_schnell", "flux_fast", "flux_kontext", "flux2_klein_4b", "flux2_klein_9b", "flux2_dev", "flux3_klein", "flux3_klein_distilled", "chroma", "chroma_turbo"],
        KREA: ["krea2_raw", "krea2_turbo"],
        SD3: ["sd35_large", "sd35_large_turbo", "sd35_medium"],
        SANA: ["sana", "lumina2", "newbie_image"],
        ZIMAGE: ["z_image_base", "z_image_turbo"],
        MOSS: ["moss_image_base", "moss_image_turbo"],
        ERNIE: ["ernie_image", "ernie_image_turbo"],
        ANIMA: ["anima", "anima_turbo"],
        IDEOGRAM: ["ideogram4", "ideogram46"],
        QWEN: ["qwen_image_21", "qwen_image_21_turbo", "qwen_image_edit"],
        HUNYUAN_DIT: ["hunyuan_dit", "hunyuan_dit_turbo"],
        VIDEO: ["wan_21_t2v", "wan_21_i2v", "wan_22", "wan_22_ti2v_5b", "hunyuan_video", "hunyuan_video_15", "minimax_h3", "cogvideox", "mochi", "kandinsky_5", "kandinsky_6", "cosmos_7b", "cosmos_14b", "ltx_video_1", "ltx_video_2", "ltx_video_23", "ltx_video_25", "animatediff_sd15", "animatediff_sdxl"]
    };

    const getCluster = (family) => {
        for (const [clusterName, families] of Object.entries(CLUSTERS)) {
            if (families.includes(family)) return clusterName;
        }
        return family; // fallback
    };

    const oldCluster = getCluster(node.upstreamFamily);
    const newCluster = getCluster(newFamily);

    // Architecture Differential Check:
    if (node.upstreamFamily === newFamily && node.upstreamFamily !== undefined) {
        node._activeCheckpointName = detectedCheckpoint;
        if (node._activeChassisModal && node._activeChassisModal.archBadge) {
            const spec = getTaxonomySpec(node.upstreamFamily);
            node._activeChassisModal.archBadge.textContent = (spec?.display_name || node.upstreamFamily).toUpperCase();
        }
        return;
    }

    // Startup & Hydration Immunity: NEVER trigger a cross-cluster wipe on page reload!
    if (node._isConfiguring || node._workflowHydrated) {
        node.upstreamFamily = newFamily;
        node._activeCheckpointName = detectedCheckpoint;
        if (node._activeChassisModal && node._activeChassisModal.archBadge) {
            const spec = getTaxonomySpec(node.upstreamFamily);
            node._activeChassisModal.archBadge.textContent = (spec?.display_name || node.upstreamFamily).toUpperCase();
        }
        if (typeof node.updateTokenHealthMeter === "function") {
            node.updateTokenHealthMeter();
        }
        return;
    }

    // Intra-Cluster Swap (Same Family): Preserve everything, but re-seed dialect/DNA/Generator if dialect shifted
    if (oldCluster === newCluster && node.upstreamFamily !== undefined) {
        const prevDialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : null;
        node.upstreamFamily = newFamily;
        node._activeCheckpointName = detectedCheckpoint;
        const nextDialect = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : null;

        if (prevDialect !== nextDialect) {
            snapshotLoraTriggersToVault(node);
            node.seedQualityPills();
            if (typeof node.recompileAttachedDNA === "function") {
                node.recompileAttachedDNA(nextDialect);
            } else if (typeof node.regionalEngine?.recompileAttachedDNA === "function") {
                node.regionalEngine.recompileAttachedDNA(nextDialect);
            }
            if (node.generatorEngine?.isArmed) {
                const lane = node.lane !== undefined ? node.lane : 1;
                const loraChannel = window.SSG_BUS?.channels?.[lane]?.loras;
                const loraStack = [
                    ...(Array.isArray(loraChannel?.stack) ? loraChannel.stack : []),
                    ...(Array.isArray(loraChannel?.regional_stack) ? loraChannel.regional_stack.map(x => Object.assign({}, x, { _from_regional_stack: true })) : [])
                ];
                node.generatorEngine.arm();
                node.generatorEngine.roll(loraStack, node);
            }
            node.onEngineStateSync();
            if (node._activeChassisModal) {
                node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
                node.renderPreviewDeck();
                node.updateAccordionBadges();
                node.applyArmedDimmingRules();
            }
        }
        if (node._activeChassisModal && node._activeChassisModal.archBadge) {
            const spec = getTaxonomySpec(node.upstreamFamily);
            node._activeChassisModal.archBadge.textContent = (spec?.display_name || node.upstreamFamily).toUpperCase();
        }
        if (typeof node.updateTokenHealthMeter === "function") {
            node.updateTokenHealthMeter();
        }
        return;
    }

    // Hard Architecture Shift (Cross-Cluster):
    // Backup active card_lora_* selections BEFORE rebuilding chip_state.selections
    snapshotLoraTriggersToVault(node);
    const preservedLoraVault = clonePersistedLoraTriggers(node._persistedLoraTriggers);

    const wasGeneratorArmed = Boolean(node.generatorEngine?.isArmed);
    node.upstreamFamily = newFamily;
    node._activeCheckpointName = detectedCheckpoint;

    // Cross-Family Migration Policy: Preserve raw user text, regional boxes, and aspect framing,
    // while wiping only incompatible model-specific chips (like Booru quality tags or dialect tokens)
    if (typeof node.importSlotPayload === "function" && node.activeSlot) {
        const curPayload = node.exportSlotPayload ? node.exportSlotPayload() : {};
        const posW = node.widgets?.find(w => w.name === "positive_prompt");
        const negW = node.widgets?.find(w => w.name === "negative_prompt");

        const preservedPos = posW?.value || node.regionalEngine?.globalPrompt || curPayload.positive_text || "";
        const preservedNeg = negW?.value || node.regionalEngine?.globalNegative || curPayload.negative_text || "";

        // Retain full regional state (coordinates, positions, actors, manual prompts, and parametric DNA attachments)
        const preservedRegional = node.regionalEngine?.serialize ? node.regionalEngine.serialize() : curPayload.regional_state;

        // Retain Generator settings & Chip Engine pools/filters
        const preservedGenerator = node.generatorEngine?.serialize ? node.generatorEngine.serialize() : curPayload.generator_state;
        const preservedArmedMediumPool = node.chipEngine?.armedMediumPool
            ? Array.from(node.chipEngine.armedMediumPool)
            : (curPayload.chip_state?.armed_medium_pool || []);
        const preservedActiveThemes = node.chipEngine?.activeThemeFilters
            ? Array.from(node.chipEngine.activeThemeFilters)
            : (curPayload.chip_state?.active_themes || []);
        const preservedThemeMode = node.chipEngine?.themeSelectionMode || curPayload.chip_state?.theme_selection_mode || "ALL";
        const preservedContentRating = node.contentRating || node.chipEngine?.contentRating || curPayload.chip_state?.content_rating || "SFW Only";
        const preservedCastPairing = node.castPairing || node.chipEngine?.castPairing || curPayload.chip_state?.cast_pairing || "Auto/Any";
        const preservedLeadGender = node.leadGender || node.chipEngine?.leadGender || curPayload.chip_state?.lead_gender || "AUTO";
        const preservedCastSize = node.castSize || node.generatorEngine?.castSize || curPayload.cast_size || "AUTO";

        // ── Preserve Global Canvas Selections (Framing, Medium, Perspective) ──
        const preservedGlobalChips = [];
        const currentMedium = node.chipEngine?.idleSelectedMedium || null;

        if (node.chipEngine?.selections) {
            for (const [cId, bSet] of node.chipEngine.selections.entries()) {
                if (bSet.has(0)) {
                    const item = node.chipEngine.cardLookup?.get(cId);
                    const dId = (item?.deck_id || "").toLowerCase();
                    const sId = (item?.section?.section_id || "").toLowerCase();
                    // Retain Global Canvas deck chips across any model change
                    if (dId.includes("global_canvas") || sId === "framing_ratios" || sId === "shot_framing" || sId === "vantage_composition" || sId === "base_mediums") {
                        preservedGlobalChips.push({
                            card_id: cId,
                            target_box: 0,
                            token: sId === "framing_ratios" ? "" : (item?.card?.tokens?.prose || item?.card?.tokens?.natural || item?.card?.label || cId),
                            locked: true
                        });
                    }
                }
            }
        }

        const cleanPayload = getEmptySlotPayload();
        cleanPayload.persisted_lora_triggers = preservedLoraVault;
        cleanPayload.positive_text = preservedPos;
        cleanPayload.negative_text = preservedNeg;
        cleanPayload.cast_pairing = preservedCastPairing;
        cleanPayload.lead_gender = preservedLeadGender;
        cleanPayload.cast_size = preservedCastSize;
        cleanPayload.cond_mode = node.condMode || "AUTO";
        cleanPayload.symbiosis_active = Boolean(node.symbiosisActive);
        if (preservedRegional) {
            cleanPayload.regional_state = preservedRegional;
        }
        if (node.properties?.global_actor && cleanPayload.regional_state) {
            cleanPayload.regional_state.global_actor = node.properties.global_actor;
        }
        if (node.regionalEngine?.aspectRatio && cleanPayload.regional_state) {
            cleanPayload.regional_state.aspect_ratio = node.regionalEngine.aspectRatio;
        }
        if (preservedGenerator) {
            cleanPayload.generator_state = Object.assign({}, preservedGenerator, { is_armed: wasGeneratorArmed, cast_size: preservedCastSize });
        }

        if (cleanPayload.chip_state) {
            cleanPayload.chip_state.selections = preservedGlobalChips;
            cleanPayload.chip_state.idle_selected_medium = currentMedium;
            cleanPayload.chip_state.generator_armed = wasGeneratorArmed;
            cleanPayload.chip_state.armed_medium_pool = preservedArmedMediumPool;
            cleanPayload.chip_state.active_themes = preservedActiveThemes;
            cleanPayload.chip_state.theme_selection_mode = preservedThemeMode;
            cleanPayload.chip_state.content_rating = preservedContentRating;
            cleanPayload.chip_state.cast_pairing = preservedCastPairing;
            cleanPayload.chip_state.lead_gender = preservedLeadGender;
            cleanPayload.chip_state.cast_size = preservedCastSize;
        }

        node.importSlotPayload(cleanPayload);
        node.syncLoraTriggersFromBus({ skipBackup: true });

        // Keep the combo widget UI states synced on the front panel
        if (typeof node.syncFrontCombosFromEngine === "function") {
            node.syncFrontCombosFromEngine();
        }

        // Ensure the preserved text is pushed back into the regional engine source of truth
        if (node.regionalEngine) {
            node.regionalEngine.globalPrompt = preservedPos;
            node.regionalEngine.globalNegative = preservedNeg;
        }
        if (posW) posW.value = preservedPos;
        if (negW) negW.value = preservedNeg;
    }

    if (node.condMode === "AUTO") {
        node.updateCondModeVisibility();
    }

    const resolvedDialectKey = typeof node.resolveDialectKey === "function" ? node.resolveDialectKey() : "STANDARD";

    node.seedQualityPills();

    if (typeof node.recompileAttachedDNA === "function") {
        node.recompileAttachedDNA(resolvedDialectKey);
    } else if (typeof node.regionalEngine?.recompileAttachedDNA === "function") {
        node.regionalEngine.recompileAttachedDNA(resolvedDialectKey);
    }

    // Generator Auto-Reboot: keep armed and immediately roll in the new model's dialect
    if (wasGeneratorArmed && node.generatorEngine) {
        node.generatorEngine.arm();
        const lane = node.lane !== undefined ? node.lane : 1;
        const loraChannel = window.SSG_BUS?.channels?.[lane]?.loras;
        const loraStack = [
            ...(Array.isArray(loraChannel?.stack) ? loraChannel.stack : []),
            ...(Array.isArray(loraChannel?.regional_stack) ? loraChannel.regional_stack.map(x => Object.assign({}, x, { _from_regional_stack: true })) : [])
        ];
        node.generatorEngine.roll(loraStack, node);
    }

    if (typeof node.syncFrontCombosFromEngine === "function") {
        node.syncFrontCombosFromEngine();
    }

    node.onEngineStateSync();

    if (node._activeChassisModal) {
        if (node._activeChassisModal.archBadge) {
            const spec = getTaxonomySpec(node.upstreamFamily);
            node._activeChassisModal.archBadge.textContent = (spec?.display_name || node.upstreamFamily).toUpperCase();
        }
        node.chipEngine.refreshVisibleBadges(node._activeChassisModal.win);
        node.renderPreviewDeck();
        node.updateAccordionBadges();
        node.applyArmedDimmingRules();
    }
}

export function broadcastBusTelemetry(node, payload) {
    if (!window.SSG_BUS) {
        window.SSG_BUS = { channels: { 0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {} } };
    }
    const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
    const isUnbound = !targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound";
    const lane = isUnbound ? 0 : resolveLiveLipServiceLane(node);
    if (isUnbound || lane === 0) {
        clearOwnedBusEntries(node, null);
        return;
    }
    clearOwnedBusEntries(node, lane);
    if (!window.SSG_BUS.channels[lane]) {
        window.SSG_BUS.channels[lane] = {};
    }
    const compiledPos = node.compilePositivePrompt();
    const compiledNeg = node.compileNegativePrompt();
    const manifest = node.regionalEngine.exportManifest();
    if (manifest && Array.isArray(manifest.boxes)) {
        annotateSamePlaneNeighbors(manifest.boxes);
    }
    const neighborFramingByBox = {};
    for (const b of (manifest?.boxes || [])) {
        if (b && b.id !== undefined) {
            neighborFramingByBox[b.id] = {
                plane: b.plane || b.depth || "FG",
                stature: b.stature || "standard",
                stature_scale: Number(b.stature_scale || 1.0),
                same_plane_neighbors: Array.isArray(b.same_plane_neighbors) ? b.same_plane_neighbors : [],
                neighbor_framing: b.neighbor_framing || null
            };
        }
    }
    const catfishManifest = node.compileCatfishManifest();
    const resolvedFacePrompts = node.lastExpressionIntent || "";
    const currentRatio = node.regionalEngine.aspectRatio || "1:1";

    const promptTelemetry = {
        node_id: node.id,
        active_dialect: node.activeDialect || "AUTO",
        positive_prompt: compiledPos,
        negative_prompt: compiledNeg,
        cond_mode: node.resolveEffectiveCondMode(),
        catfish_face_prompts: resolvedFacePrompts,
        catfish_manifest: catfishManifest,
        aspect_ratio: currentRatio,
        regional_manifest: manifest,
        slot_style_map: manifest?.slot_style_map || {},
        has_2d_in_photo_mode: Boolean(manifest?.has_2d_in_photo_mode),
        neighbor_framing_by_box: neighborFramingByBox,
        generator_armed: Boolean(node.generatorEngine?.isArmed),
        symbiosis_active: Boolean(node.symbiosisActive),
        active_themes: Array.from(node.chipEngine?.activeThemeFilters || []),
        theme_selection_mode: node.chipEngine?.themeSelectionMode || "SCOPED",
        idle_selected_medium: node.chipEngine?.idleSelectedMedium || null,
        armed_medium_pool: Array.from(node.chipEngine?.armedMediumPool || []),
        rolled_medium: node.chipEngine?.rolledMedium || null,
        content_rating: node.contentRating,
        cast_size: node.castSize || "AUTO",
        lora_mute_overrides: Object.fromEntries(node.generatorEngine?.activeLoraMuteMap || []),
        timestamp: Date.now()
    };

    window.SSG_BUS.channels[lane].prompting = { ...promptTelemetry };
    window.SSG_BUS.channels[lane].aspect_ratio = currentRatio;
    if (!window.SSG_BUS.channels[lane].optics) {
        window.SSG_BUS.channels[lane].optics = {};
    }
    window.SSG_BUS.channels[lane].optics.aspect_ratio = currentRatio;
    window.SSG_BUS.channels[lane].metadata = { ...promptTelemetry };

    window.dispatchEvent(new CustomEvent("ssg:bus_lane_updated", {
        detail: { lane: lane, source: "prompting" }
    }));
    window.dispatchEvent(new CustomEvent("ssg:aspect_ratio_updated", {
        detail: { lane: lane, aspect_ratio: currentRatio, source: "lip_service_telemetry", origin_node_id: node.id }
    }));
}
