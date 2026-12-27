// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lora_cap_ui.js
// Status: UNet/SDXL Regional LoRA Cap UI, Interactive Stacking & Per-Hash Overrides
// ==========================================================================

import { getTaxonomySpec } from "../ssg_bus.js";

export const REGIONAL_LORA_DEFAULT_WEIGHT = 0.90;

export const UNET_SDXL_CAP_FAMILIES = new Set([
    "sd15",
    "sd2",
    "sdxl",
    "sdxl_base",
    "sdxl_turbo",
    "sdxl_lightning",
    "pony",
    "pony_v6",
    "illustrious",
    "illustrious_finetune",
    "illustrious_pie"
]);

const UNET_SDXL_CAP_PREFIXES = [
    "sd15_",
    "sd2_",
    "sd21",
    "sdxl_",
    "pony_",
    "illustrious_"
];

export function normalizeLoraHash(rawHash) {
    const clean = String(rawHash || "").trim().toLowerCase();
    return clean.length >= 8 ? clean : "";
}

export function isUnetSdxlCapFamily(archKey) {
    const raw = String(archKey || "").trim().toLowerCase();
    if (!raw || raw === "unfiltered" || raw === "unknown" || raw === "auto" || raw === "none") {
        return false;
    }
    if (UNET_SDXL_CAP_FAMILIES.has(raw)) return true;
    if (UNET_SDXL_CAP_PREFIXES.some(p => raw.startsWith(p))) return true;
    try {
        const spec = getTaxonomySpec(archKey);
        const lKey = String(spec?.target_lora_key || "").trim().toLowerCase();
        if (lKey && UNET_SDXL_CAP_FAMILIES.has(lKey)) return true;
    } catch (_) { }
    return false;
}

export function getRegionalCapWeightForCount(count, archKey) {
    if (!isUnetSdxlCapFamily(archKey)) return null;
    const n = Number(count) || 0;
    if (n <= 0) return null;
    if (n === 1) return REGIONAL_LORA_DEFAULT_WEIGHT;
    if (n === 2) return 0.85;
    if (n === 3) return 0.75;
    return 0.65;
}

export function isRegionalCharacterSlot(slot) {
    if (!slot || typeof slot !== "object") return false;
    if (slot.enabled === false) return false;
    const name = String(slot.name || "").trim();
    if (!name || name === "None") return false;
    const cls = String(slot.classification || "").trim().toLowerCase();
    if (!cls) return true;
    return cls === "subject/character" || cls === "character" || cls === "subject"
        || cls.includes("character") || cls.includes("subject");
}

export function isSlotWeightOverridden(slot) {
    if (!slot || typeof slot !== "object") return false;
    return Boolean(
        slot._manualWeight
        || slot.manual_weight
        || slot.weight_locked
        || slot.user_locked
        || slot.lock_weight
        || slot.cap_override
        || slot._hasSavedWeightOverride
        || slot.has_saved_weight_override
    );
}

export function getWeightOverrideCache() {
    if (typeof window === "undefined") return {};
    window.SSG_LoraWeightOverrides = window.SSG_LoraWeightOverrides || {};
    return window.SSG_LoraWeightOverrides;
}

export function lookupCachedWeightOverride(rawHash) {
    const clean = normalizeLoraHash(rawHash);
    if (!clean) return null;
    const rec = getWeightOverrideCache()[clean];
    if (!rec || typeof rec !== "object") return null;
    const m = Number(rec.model_weight);
    if (!Number.isFinite(m)) return null;
    const c = Number(rec.clip_weight);
    return {
        hash: clean,
        model_weight: m,
        clip_weight: Number.isFinite(c) ? c : m,
        name_hint: rec.name_hint || null
    };
}

export async function hydrateLoraWeightOverrides() {
    try {
        const res = await fetch("/ssg/lora/weight_overrides");
        if (!res.ok) return {};
        const data = await res.json();
        const cache = getWeightOverrideCache();
        if (data && data.overrides && typeof data.overrides === "object") {
            Object.entries(data.overrides).forEach(([k, v]) => {
                const norm = normalizeLoraHash(k);
                if (norm && v && typeof v === "object") {
                    cache[norm] = Object.assign({ hash: norm }, v);
                }
            });
        }
        return cache;
    } catch (_) {
        return getWeightOverrideCache();
    }
}

export async function persistSlotWeightOverride(slot, { clear = false } = {}) {
    if (!slot || !slot.name || slot.name === "None") return null;
    const mVal = Number(slot.model_weight ?? slot.str ?? REGIONAL_LORA_DEFAULT_WEIGHT);
    const cVal = Number(slot.clip_weight ?? slot.clip ?? mVal);
    try {
        const res = await fetch("/ssg/lora/weight_override", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name: slot.name,
                hash: normalizeLoraHash(slot.hash) || null,
                model_weight: Number.isFinite(mVal) ? mVal : REGIONAL_LORA_DEFAULT_WEIGHT,
                clip_weight: Number.isFinite(cVal) ? cVal : mVal,
                clear: Boolean(clear)
            })
        });
        if (!res.ok) return null;
        const data = await res.json();
        const savedHash = normalizeLoraHash(data?.hash || slot.hash);
        if (savedHash) {
            slot.hash = savedHash;
            const cache = getWeightOverrideCache();
            if (clear) {
                delete cache[savedHash];
                slot._hasSavedWeightOverride = false;
                slot.has_saved_weight_override = false;
            } else if (data?.override) {
                cache[savedHash] = Object.assign({ hash: savedHash }, data.override);
                slot._hasSavedWeightOverride = true;
                slot.has_saved_weight_override = true;
            }
        }
        return data;
    } catch (_) {
        return null;
    }
}

export function applySavedOverrideToSlot(slot, metaOverride = null) {
    if (!slot || typeof slot !== "object") return false;
    if (slot._manualWeight || slot.manual_weight) return false;
    const candidate = (metaOverride && typeof metaOverride === "object")
        ? metaOverride
        : lookupCachedWeightOverride(slot.hash);
    if (!candidate) return false;
    const m = Number(candidate.model_weight);
    if (!Number.isFinite(m)) return false;
    const c = Number(candidate.clip_weight);
    const clipVal = Number.isFinite(c) ? c : m;
    slot.model_weight = m;
    slot.str = m;
    slot.clip_weight = clipVal;
    slot.clip = clipVal;
    slot._hasSavedWeightOverride = true;
    slot.has_saved_weight_override = true;
    slot._autoRegionalCapWeight = false;
    const h = normalizeLoraHash(candidate.hash || slot.hash);
    if (h) {
        slot.hash = h;
        getWeightOverrideCache()[h] = Object.assign({ hash: h }, candidate);
    }
    return true;
}

export function rebalanceRegionalCapWeights(core, { freshSlot = null } = {}) {
    if (!core) return false;
    const activeArch = core.resolveActiveArchitecture?.() || "unfiltered";
    if (!isUnetSdxlCapFamily(activeArch)) return false;
    const regionalLoras = core.getRegionalLoras?.() || [];
    const activeChars = regionalLoras.filter(isRegionalCharacterSlot);
    const count = activeChars.length;
    if (count === 0) return false;

    const targetW = getRegionalCapWeightForCount(count, activeArch);
    if (targetW === null) return false;

    let changed = false;
    for (const slot of activeChars) {
        if (applySavedOverrideToSlot(slot)) continue;
        if (isSlotWeightOverridden(slot)) continue;

        const curM = Number(slot.model_weight ?? slot.str ?? 1.0);
        const curC = Number(slot.clip_weight ?? slot.clip ?? curM);
        const shouldApply = (slot === freshSlot)
            || Boolean(slot._autoRegionalCapWeight)
            || (curM >= targetW - 1e-6)
            || (curC >= targetW - 1e-6);

        if (shouldApply) {
            const nextM = (slot === freshSlot || slot._autoRegionalCapWeight) ? targetW : Math.min(curM, targetW);
            const nextC = (slot === freshSlot || slot._autoRegionalCapWeight) ? targetW : Math.min(curC, targetW);
            if (Math.abs(curM - nextM) > 1e-6 || Math.abs(curC - nextC) > 1e-6) {
                changed = true;
            }
            slot.model_weight = nextM;
            slot.str = nextM;
            slot.clip_weight = nextC;
            slot.clip = nextC;
            slot._autoRegionalCapWeight = true;
        }
    }
    return changed;
}


export function buildRegionalCapNoticeBanner(core, { onRefresh = null } = {}) {
    if (!core) return null;
    const activeArch = core.resolveActiveArchitecture?.() || "unfiltered";
    if (!isUnetSdxlCapFamily(activeArch)) return null;
    const regionalLoras = core.getRegionalLoras?.() || [];
    const activeChars = regionalLoras.filter(isRegionalCharacterSlot);
    if (activeChars.length < 2) return null;

    const cap = getRegionalCapWeightForCount(activeChars.length, activeArch);
    if (cap === null) return null;

    const overriddenCount = activeChars.filter(isSlotWeightOverridden).length;
    const archLabel = core.formatArchBadgeLabel ? core.formatArchBadgeLabel(activeArch) : activeArch;

    if (core._regionalCapNoticeDismissed) {
        const pill = document.createElement("button");
        pill.type = "button";
        pill.style.cssText = "display:inline-flex; align-items:center; gap:6px; margin-bottom:10px; padding:4px 9px; border-radius:4px; background:rgba(0, 225, 255, 0.08); border:1px solid rgba(0, 225, 255, 0.32); color:#00E1FF; font-size:11px; cursor:pointer;";
        pill.textContent = `ℹ UNet/SDXL Multi-Char Cap (${activeChars.length} LoRAs → ${cap.toFixed(2)} default) — Details`;
        pill.addEventListener("click", () => {
            core._regionalCapNoticeDismissed = false;
            if (typeof onRefresh === "function") onRefresh();
        });
        return pill;
    }

    const banner = document.createElement("div");
    banner.className = "ssg-regional-cap-notice";
    banner.style.cssText = "display:flex; align-items:flex-start; justify-content:space-between; gap:10px; margin-bottom:10px; padding:8px 11px; border-radius:5px; background:rgba(0, 225, 255, 0.08); border:1px solid rgba(0, 225, 255, 0.38); color:#E2E8F0; font-size:11px; line-height:1.45;";

    const overrideNote = overriddenCount > 0
        ? ` <span style="color:#38bdf8;">(${overriddenCount} custom/saved weight${overriddenCount === 1 ? "" : "s"} preserved.)</span>`
        : "";
    const safeArch = String(archLabel || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

    const body = document.createElement("div");
    body.innerHTML = `
        <div style="color:#00E1FF; font-weight:700; margin-bottom:2px;">
            ℹ Regional Multi-Character Weight Cap Active — ${safeArch} (${activeChars.length} LoRAs → ${cap.toFixed(2)} default)
        </div>
        <div style="color:#CBD5E1;">
            Stacking 2+ character LoRAs on UNet/SDXL families automatically defaults un-overridden weights
            (<code>1→0.90</code>, <code>2→0.85</code>, <code>3→0.75</code>, <code>4+→0.65</code>) to prevent
            multi-character/multi-region collapse. DiT/Flux/Krea/Moss models are never capped.
            You are free to adjust any LoRA's weight — custom edits save by file hash and stay protected on future runs.${overrideNote}
        </div>
    `;

    const dismissBtn = document.createElement("button");
    dismissBtn.type = "button";
    dismissBtn.textContent = "✕";
    dismissBtn.title = "Dismiss notice";
    dismissBtn.style.cssText = "background:transparent; border:none; color:#94A3B8; font-size:12px; cursor:pointer; padding:0 2px; line-height:1; flex-shrink:0;";
    dismissBtn.addEventListener("click", () => {
        core._regionalCapNoticeDismissed = true;
        if (typeof onRefresh === "function") onRefresh();
    });

    banner.appendChild(body);
    banner.appendChild(dismissBtn);
    return banner;
}

export function buildRegionalHeaderCapPill(node, activeArch, regionalLoras) {
    if (!isUnetSdxlCapFamily(activeArch)) return null;
    const activeChars = (regionalLoras || []).filter(isRegionalCharacterSlot);
    if (activeChars.length < 2) return null;
    const cap = getRegionalCapWeightForCount(activeChars.length, activeArch);
    if (cap === null) return null;

    const pill = document.createElement("span");
    pill.style.cssText = "display:inline-flex; align-items:center; padding:1px 5px; margin-left:4px; border-radius:3px; background:rgba(0, 225, 255, 0.12); border:1px solid rgba(0, 225, 255, 0.38); color:#00E1FF; font-size:9px; font-weight:700; font-family:monospace; cursor:pointer; flex-shrink:0;";
    pill.textContent = `CAP ${cap.toFixed(2)}`;
    pill.title = `UNet/SDXL Multi-Character Cap (${activeChars.length} LoRAs → ${cap.toFixed(2)} default) prevents multi-region collapse. Adjust any LoRA freely — edits save by file hash. Click for details.`;
    pill.addEventListener("click", (e) => {
        e.stopPropagation();
        if (node?.loraCore) {
            node.loraCore._regionalCapNoticeDismissed = false;
            node.loraCore.mountModal("overview");
        }
    });
    return pill;
}
