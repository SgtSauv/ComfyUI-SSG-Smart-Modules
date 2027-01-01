// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lora_inspector.js
// Status: LoRA Metadata Fetcher, Media Preview Builder, Trigger Deck, Quick-HUD Card & Modal Tab Renderers
// ==========================================================================

import {
    AW_BLUE,
    AW_EMERALD,
    createStandardChassis,
    createStackBankCockpit,
    attachInlineNumericEditor,
    clampFloatingOverlayToViewport
} from "../ssg_module_ui.js";
import {
    SSGBusEngine,
    SSG_TAXONOMY_CACHE,
    ensureModelMatrixLoaded,
    resolveModelVariantBadge,
    buildVariantBadgeHtml,
    getVariantMismatchAdvisory
} from "../ssg_bus.js";
import { buildCategoryBadgeHtml } from "./ssg_lora_classifier.js";
import {
    applySavedOverrideToSlot,
    buildRegionalCapNoticeBanner,
    persistSlotWeightOverride
} from "./ssg_lora_cap_ui.js";

const AW_TEXT_MUTED = "#94A3B8";
const AW_AMBER_WARNING = "#F59E0B";
const MAX_PHYSICAL_DESCRIPTORS = 6;

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

const PHYS_EXCLUDED_RE = /(?:\b(?:outfit|outfits|costume|costumes|attire|clothing|clothes|uniform|armor|armour|dress|skirt|shirt|blouse|jacket|coat|hoodie|sweater|cardigan|vest|suit|blazer|pants|trousers|jeans|shorts|leggings|bikini|swimsuit|lingerie|underwear|panties|bra|leotard|bodysuit|catsuit|kimono|yukata|qipao|cheongsam|apron|cloak|cape|scarf|gloves|sleeves|boots|shoes|heels|sneakers|sandals|socks|stockings|thighhighs|pantyhose|belt|strap|buckles?|zippers?|pockets?|buttons?|collar|choker|necktie|bowtie|tie)\b|\b(?:glasses|sunglasses|goggles|eyepatch|mask|earrings?|necklace|pendant|bracelet|ring|jewelry|jewellery|tiara|crown|halo|veil|hat|cap|beret|beanie|helmet|headband|hairband|hair\s*(?:ornament|clip|pin|ribbon|bow|flower|tie|bell|ring|tube)|ribbon|bow|barrette|brooch|badge|watch|piercing|makeup|lipstick|eyeshadow|mascara)\b|\b(?:holding|wearing|carrying|wielding|using|eating|drinking|reading|playing|sitting|standing|lying|laying|kneeling|crouching|leaning|walking|running|jumping|pointing|waving|hugging|looking\s+at|looking\s+away|looking\s+back|from\s+above|from\s+below|from\s+behind|from\s+side)\b|\b(?:sword|katana|dagger|knife|spear|lance|axe|hammer|mace|rifle|pistol|shotgun|gun|weapon|shield|staff|wand|scythe|polearm|bow|arrow|umbrella|bag|backpack|purse|phone|book|cup|mug|glass|bottle|microphone|guitar|cigarette|flower|bouquet|prop|props)\b|\b(?:smile|smiling|grin|grinning|frown|frowning|pout|pouting|blush|blushing|crying|tears|angry|sad|happy|surprised|smirk|wink|winking|laughing|yawning|screaming|glaring|open\s+mouth|closed\s+mouth|closed\s+eyes|one\s+eye\s+closed|expression|expressionless|tongue\s+out|drooling)\b|\b(?:background|indoors|outdoors|room|street|forest|beach|sky|clouds?|night|day|sunset|sunlight|moonlight|shadow|lighting|bokeh|depth\s+of\s+field|portrait|full\s+body|upper\s+body|cowboy\s+shot|close[\s-]*up|wide\s+shot|dutch\s+angle|low\s+angle|high\s+angle|solo|1girl|1boy|\d+\s*(?:girls?|boys?))\b)/i;
const PHYS_CORE_RE = /(?:\b(?:(?:blue|red|green|yellow|purple|violet|pink|brown|hazel|orange|amber|golden|gold|grey|gray|black|white|silver|aqua|cyan|teal|crimson|emerald|turquoise|indigo|magenta|ruby|sapphire|dark\s+\w+|light\s+\w+|pale\s+\w+|bright\s+\w+|deep\s+\w+|multicolored|mismatched)\s+eyes|heterochromia)\b|\b(?:(?:blonde|blond|platinum\s+blonde|strawberry\s+blonde|black|jet\s+black|white|snow\s+white|silver|grey|gray|ash\s+grey|red|crimson|scarlet|ginger|copper|auburn|blue|dark\s+blue|light\s+blue|navy\s+blue|aqua|cyan|teal|pink|pastel\s+pink|purple|violet|lavender|green|dark\s+green|light\s+green|mint\s+green|emerald|brown|chestnut|brunette|dark\s+brown|light\s+brown|orange|multicolored|two[\s-]tone|gradient|streaked|split[\s-]color|ombre)\s+hair|blonde|brunette|redhead|ginger)\b|\b(?:petite(?:\s+(?:stature|frame|build))?|short(?:\s+stature)?|miniature(?:\s+stature)?|small\s+(?:stature|frame|build)|diminutive|compact\s+frame|tall(?:\s+(?:stature|frame|build))?|very\s+tall|towering|giant(?:ess)?|statuesque|amazonesque|lanky|muscular(?:\s+female|\s+male|\s+build)?|athletic(?:\s+(?:build|frame|body))?|toned(?:\s+(?:body|build))?|slender(?:\s+(?:frame|build|body))?|slim(?:\s+(?:frame|build|body))?|lean(?:\s+build)?|lithe|curvy|voluptuous|plump|chubby|broad[\s-]+shoulders?|bulky|burly|stocky|skinny|thick\s+thighs|wide\s+hips|narrow\s+waist|abs|flat\s+chest|(?:small|medium|large|huge)\s+breasts)\b)/i;
const PHYS_SECONDARY_RE = /(?:\b(?:(?:very\s+long|absurdly\s+long|long|short|medium|shoulder[\s-]+length|waist[\s-]+length|hip[\s-]+length|wavy|curly|straight|spiky|messy|fluffy|flowing|slicked[\s-]+back|parted|braided|tied)\s+hair|(?:long\s+)?twin\s*tails?|twintails?|low\s+twintails?|high\s+ponytail|side\s+ponytail|low\s+ponytail|ponytail|twin\s+braids?|french\s+braid|side\s+braid|single\s+braid|braid|braids|bob\s+cut|hime\s+cut|pixie\s+cut|wolf\s+cut|undercut|drill\s+hair|ringlets|hair\s+bun|double\s+bun|single\s+hair\s+bun|side\s+bun|topknot|ahoge|blunt\s+bangs|swept\s+bangs|parted\s+bangs|crossed\s+bangs|bangs|sidelocks|hair\s+over\s+(?:one\s+)?eye|hair\s+between\s+eyes|hair\s+intakes|dreadlocks|cornrows|afro|mohawk|mullet|buzz\s+cut|bald|chignon)\b|\b(?:freckles|mole(?:\s+under\s+(?:eye|mouth))?|beauty\s+mark|(?:pointy|pointed|elf|elven|cat|fox|wolf|dog|rabbit|bunny|animal|horse|mouse|bear|sheep|goat|cow|bat|dragon|demon|long)\s+ears|(?:cat|fox|wolf|dog|rabbit|bunny|demon|dragon|horse|lizard|reptile|animal)\s+tail|horns|(?:demon|dragon|oni|ram|goat|curved|small)\s+horns|(?:angel|demon|bat|dragon|fairy|feathered|black|white)\s+wings|wings|fangs?|skin\s+fang|sharp\s+teeth|slit\s+pupils|symbol[\s-]+shaped\s+pupils|ringed\s+eyes|glowing\s+eyes|colored\s+sclera|black\s+sclera|tareme|tsurime|sanpaku|long\s+eyelashes|thick\s+eyebrows|(?:pale|fair|light|dark|tan|tanned|olive|brown|ebony|blue|green|red|purple|grey|gray|colored)\s+skin|tanlines|scar(?:\s+across\s+\w+|\s+on\s+\w+)?|facial\s+scar|tattoo|facial\s+tattoo|beard|mustache|stubble|goatee|sideburns|claws|sharp\s+fingernails|scales|feathers|antennae)\b)/i;

window.SSG_LoraMetaCache = window.SSG_LoraMetaCache || {};

export function isCharacterLoraSlot(slot) {
    return String(slot?.classification || "").trim() === "Subject/Character";
}

export function classifyPhysicalDescriptorTag(tagStr) {
    const norm = String(tagStr || "").trim().toLowerCase().replace(/[\s_]+/g, " ");
    if (!norm || PHYS_EXCLUDED_RE.test(norm)) return null;
    if (PHYS_CORE_RE.test(norm)) return "core";
    if (PHYS_SECONDARY_RE.test(norm)) return "secondary";
    return null;
}

export function inferStatureTierFromTags(tags = []) {
    const blob = (Array.isArray(tags) ? tags : []).join(" ");
    if (/\b(?:tall(?:\s+stature)?|very[\s_]+tall|towering|giant(?:ess)?|statuesque|amazonesque|lanky)\b/i.test(blob)) return "tall";
    if (/\b(?:petite|short(?:\s+stature)?|miniature|small\s+stature|diminutive|extremely[\s_]+short)\b/i.test(blob)) return "petite";
    return "standard";
}

export function normalizeSlotPhysicalDescriptors(slot) {
    if (!slot || !isCharacterLoraSlot(slot)) {
        return { core: [], secondary: [], all: [] };
    }
    const anchorLow = String(slot.primary_anchor || "").trim().toLowerCase();
    const core = [];
    const secondary = [];
    const seen = new Set();

    const addTag = (raw, hintedTier = null) => {
        const clean = String(raw || "").trim();
        if (!clean) return;
        const low = clean.toLowerCase();
        if (low === anchorLow || seen.has(low) || (core.length + secondary.length) >= MAX_PHYSICAL_DESCRIPTORS) return;
        const autoTier = classifyPhysicalDescriptorTag(clean);
        if (!autoTier) return;
        const tier = autoTier || hintedTier;
        seen.add(low);
        if (tier === "core") core.push(clean);
        else secondary.push(clean);
    };

    const existing = slot.physical_descriptors;
    if (existing && typeof existing === "object" && ((existing.core?.length || 0) + (existing.secondary?.length || 0) + (existing.all?.length || 0)) > 0) {
        (existing.core || []).forEach(t => addTag(t, "core"));
        (existing.secondary || []).forEach(t => addTag(t, "secondary"));
        (existing.all || []).forEach(t => addTag(t, null));
    } else if (Array.isArray(slot.structured_triggers)) {
        slot.structured_triggers.forEach(tObj => {
            if (typeof tObj === "object" && tObj && tObj.is_physical_descriptor && tObj.tag) {
                addTag(tObj.tag, tObj.physical_tier || null);
            }
        });
        if (core.length + secondary.length === 0) {
            slot.structured_triggers.forEach(tObj => {
                const tagStr = typeof tObj === "string" ? tObj : tObj?.tag;
                if (tagStr) addTag(tagStr, null);
            });
        }
    }

    const result = { core, secondary, all: [...core, ...secondary] };
    slot.physical_descriptors = result;
    slot.stature_tier = inferStatureTierFromTags(result.all);
    return result;
}

async function persistSlotPhysicalDescriptors(slot) {
    if (!slot || !slot.name || slot.name === "None" || !isCharacterLoraSlot(slot)) return;
    try {
        const res = await fetch("/ssg/lora/physical_tags", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name: slot.name,
                classification: slot.classification,
                primary_anchor: slot.primary_anchor || null,
                physical_descriptors: slot.physical_descriptors || { core: [], secondary: [], all: [] }
            })
        });
        if (res.ok) {
            const data = await res.json();
            if (data?.physical_descriptors) {
                slot.physical_descriptors = data.physical_descriptors;
                slot.stature_tier = data.stature_tier || inferStatureTierFromTags(data.physical_descriptors.all);
                if (window.SSG_LoraMetaCache?.[slot.name]) {
                    window.SSG_LoraMetaCache[slot.name].physical_descriptors = data.physical_descriptors;
                    window.SSG_LoraMetaCache[slot.name].stature_tier = slot.stature_tier;
                }
            }
        }
    } catch (e) {
        console.warn("[SSG LoRA Inspector] Failed persisting ◆ physical descriptors:", e);
    }
}

export async function fetchLoraMetadata(loraName, autoFetch = false, provider = "civitai") {
    if (!loraName || loraName === "None") return null;
    if (window.SSG_LoraMetaCache[loraName]) {
        return window.SSG_LoraMetaCache[loraName];
    }
    const normalized = loraName.replace(/\\/g, "/");
    const filenameOnly = normalized.split("/").pop();

    for (const lookupId of [normalized, filenameOnly]) {
        try {
            const res = await fetch(`/ssg/lora/metadata?name=${encodeURIComponent(lookupId)}`);
            if (res.ok) {
                const data = await res.json();
                if (data && (data.structured_triggers?.length > 0 || data.raw_triggers?.length > 0 || data.hero_preview_url || data.carousel_previews?.length > 0)) {
                    window.SSG_LoraMetaCache[loraName] = data;
                    return data;
                }
            }
        } catch (_) { }
    }

    if (autoFetch) {
        try {
            const remoteRes = await fetch("/ssg/lora/civitai", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name: loraName, provider: provider })
            });
            if (remoteRes.ok) {
                const remoteData = await remoteRes.json();
                window.SSG_LoraMetaCache[loraName] = remoteData;
                return remoteData;
            }
        } catch (_) { }
    }

    return null;
}

export function createMediaElement(url, isHero = false) {
    const lowerUrl = (url || "").toLowerCase();
    const isVideo = lowerUrl.includes(".mp4") || lowerUrl.includes(".webm");
    let el;
    if (isVideo) {
        el = document.createElement("video");
        el.autoplay = true;
        el.loop = true;
        el.muted = true;
        el.defaultMuted = true;
        el.playsInline = true;
        el.setAttribute("playsinline", "");
        el.setAttribute("muted", "");
        el.src = url;
    } else {
        el = document.createElement("img");
        el.src = url;
    }

    if (isHero) {
        el.style.maxHeight = "100%";
        el.style.maxWidth = "100%";
        el.style.objectFit = "contain";
    } else {
        el.style.width = "100%";
        el.style.height = "100%";
        el.style.objectFit = "cover";
    }
    return el;
}

export function resolveLiveSlotInCore(loraCore, slot) {
    if (!loraCore || !slot || typeof slot !== "object") return null;
    const stacks = [
        ...(typeof loraCore.getGlobalLoras === "function" ? loraCore.getGlobalLoras() : []),
        ...(typeof loraCore.getRegionalLoras === "function" ? loraCore.getRegionalLoras() : []),
        ...(typeof loraCore.getDetailerLoras === "function" ? loraCore.getDetailerLoras() : [])
    ];
    if (slot.id) {
        const byId = stacks.find(s => s && s.id === slot.id);
        if (byId) return byId;
    }
    const targetName = String(slot.name || "").replace(/\\/g, "/").trim().toLowerCase();
    if (targetName && targetName !== "none") {
        const byName = stacks.find(s => s && String(s.name || "").replace(/\\/g, "/").trim().toLowerCase() === targetName);
        if (byName) return byName;
    }
    return null;
}

export function dispatchLoraTriggersChanged(detail) {
    if (typeof window === "undefined" || typeof window.dispatchEvent !== "function") return;
    try {
        const evt = typeof CustomEvent === "function"
            ? new CustomEvent("ssg:lora_triggers_changed", { detail })
            : Object.assign(new Event("ssg:lora_triggers_changed"), { detail });
        window.dispatchEvent(evt);
    } catch (_) { }
}

export function createTriggerSelectionDeck(slot, onSelectionChanged = null, options = {}) {
    const showAllRaw = Boolean(options?.showAllRaw);
    const hostNode = options?.hostNode || null;
    const syncMirrorSlot = options?.syncMirrorSlot || null;
    const sourceTag = options?.source || (showAllRaw ? "modal_tab" : "quick_hud");
    const deckToken = `deck_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    const container = document.createElement("div");
    container.style.display = "flex";
    container.style.flexDirection = "column";
    container.style.gap = "6px";

    const filteredTags = (Array.isArray(slot.structured_triggers) ? slot.structured_triggers : [])
        .filter(tObj => !(typeof tObj === "object" && tObj && tObj.is_bonus_tag));
    const structuredLookup = new Map();
    filteredTags.forEach(tObj => {
        const tagStr = typeof tObj === "string" ? tObj.trim() : String(tObj?.tag || "").trim();
        if (!tagStr) return;
        structuredLookup.set(tagStr.toLowerCase(), typeof tObj === "object" && tObj ? tObj : { tag: tagStr });
    });

    let tags;
    if (showAllRaw && Array.isArray(slot.raw_triggers) && slot.raw_triggers.length > 0) {
        const seenRaw = new Set();
        const merged = [];
        slot.raw_triggers.forEach(rObj => {
            if (typeof rObj === "object" && rObj && rObj.is_bonus_tag) return;
            const tagStr = typeof rObj === "string" ? rObj.trim() : String(rObj?.tag || "").trim();
            if (!tagStr) return;
            const low = tagStr.toLowerCase();
            if (seenRaw.has(low)) return;
            seenRaw.add(low);
            const matchStruct = structuredLookup.get(low);
            merged.push({
                tag: tagStr,
                count: typeof rObj === "object" && rObj ? (rObj.count ?? matchStruct?.count ?? null) : (matchStruct?.count ?? null),
                is_author: Boolean((typeof rObj === "object" && rObj?.is_author) || matchStruct?.is_author),
                is_bonus_tag: false,
                source: (typeof rObj === "object" && rObj?.source) || matchStruct?.source || null,
                is_primary_anchor: Boolean((typeof rObj === "object" && rObj?.is_primary_anchor) || matchStruct?.is_primary_anchor || slot.primary_anchor === tagStr),
                is_physical_descriptor: Boolean((typeof rObj === "object" && rObj?.is_physical_descriptor) || matchStruct?.is_physical_descriptor),
                physical_tier: (typeof rObj === "object" && rObj?.physical_tier) || matchStruct?.physical_tier || null,
                _wasFilteredOut: !matchStruct
            });
        });
        const anchorIdx = merged.findIndex(t => t.is_primary_anchor);
        if (anchorIdx > 0) {
            const [anchorItem] = merged.splice(anchorIdx, 1);
            merged.unshift(anchorItem);
        }
        tags = merged;
    } else {
        tags = filteredTags;
    }
    const canonicalTagByLower = new Map();
    tags.forEach(tObj => {
        const tagStr = typeof tObj === "string" ? tObj.trim() : String(tObj?.tag || "").trim();
        if (tagStr) canonicalTagByLower.set(tagStr.toLowerCase(), tagStr);
    });
    if (typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
        const pa = slot.primary_anchor.trim();
        if (!canonicalTagByLower.has(pa.toLowerCase())) {
            canonicalTagByLower.set(pa.toLowerCase(), pa);
        }
    }

    if (!slot._selected_triggers || !(slot._selected_triggers instanceof Set)) {
        const hasExplicitList = Array.isArray(slot._selected_triggers) || Array.isArray(slot.selected_triggers);
        const initialList = Array.isArray(slot._selected_triggers)
            ? slot._selected_triggers
            : (Array.isArray(slot.selected_triggers) ? slot.selected_triggers : []);
        const hydrated = new Set(initialList.map(t => String(t || "").trim()).filter(Boolean));
        if (!hasExplicitList && hydrated.size === 0 && tags.length > 0) {
            // Manual Mode Preservation: ★ Primary Anchor is the sole auto-selected trigger
            tags.forEach(tObj => {
                const tagStr = typeof tObj === "string" ? tObj : tObj.tag;
                if (tObj.is_primary_anchor || slot.primary_anchor === tagStr) {
                    hydrated.add(tagStr);
                }
            });
            if (hydrated.size === 0 && tags.length > 0) {
                const first = typeof tags[0] === "string" ? tags[0] : tags[0].tag;
                hydrated.add(first);
            }
        }
        slot._selected_triggers = hydrated;
        slot.selected_triggers = Array.from(hydrated);
    } else {
        slot.selected_triggers = Array.from(slot._selected_triggers);
    }

    const syncSlotAndBroadcast = () => {
        const normalizedArr = Array.from(slot._selected_triggers)
            .map(t => String(t || "").trim())
            .filter(Boolean);
        slot._selected_triggers = new Set(normalizedArr);
        slot.selected_triggers = [...normalizedArr];

        if (syncMirrorSlot && syncMirrorSlot !== slot) {
            syncMirrorSlot._selected_triggers = new Set(normalizedArr);
            syncMirrorSlot.selected_triggers = [...normalizedArr];
        }
        if (hostNode?.loraCore) {
            const liveSlot = resolveLiveSlotInCore(hostNode.loraCore, slot);
            if (liveSlot && liveSlot !== slot) {
                liveSlot._selected_triggers = new Set(normalizedArr);
                liveSlot.selected_triggers = [...normalizedArr];
            }
        }
        if (onSelectionChanged) onSelectionChanged();
        dispatchLoraTriggersChanged({
            slotId: slot.id || null,
            loraName: slot.name || "",
            selectedTriggers: [...normalizedArr],
            source: sourceTag,
            deckToken,
            lane: hostNode?.loraCore?.getBusLane?.() ?? null,
            nodeId: hostNode?.id ?? null
        });
    };

    const toolbar = document.createElement("div");
    toolbar.className = "ssg-trigger-toolbar";
    const btnGroup = document.createElement("div");
    btnGroup.className = "ssg-trigger-toolbar-btns";

    const selAllBtn = document.createElement("button");
    selAllBtn.className = "ssg-deck-chip";
    selAllBtn.textContent = "Select All";
    selAllBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        tags.forEach(tObj => {
            const tagStr = typeof tObj === "string" ? tObj : tObj.tag;
            if (tagStr) slot._selected_triggers.add(tagStr);
        });
        slot.selected_triggers = Array.from(slot._selected_triggers);
        refreshView();
        syncSlotAndBroadcast();
    });

    const clearBtn = document.createElement("button");
    clearBtn.className = "ssg-deck-chip";
    clearBtn.textContent = "Clear";
    clearBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        slot._selected_triggers.clear();
        slot.selected_triggers = [];
        refreshView();
        syncSlotAndBroadcast();
    });

    const bonusTagsList = tags
        .filter(tObj => typeof tObj === "object" && tObj && tObj.is_bonus_tag && tObj.tag)
        .map(tObj => String(tObj.tag).trim())
        .filter(Boolean);

    btnGroup.appendChild(selAllBtn);
    if (bonusTagsList.length > 0) {
        const bonusToggleBtn = document.createElement("button");
        bonusToggleBtn.className = "ssg-deck-chip";
        bonusToggleBtn.title = "Toggle all Civitai description bonus chips";
        const updateBonusBtnLabel = () => {
            const allChecked = bonusTagsList.every(t => slot._selected_triggers.has(t));
            bonusToggleBtn.textContent = allChecked
                ? `− Bonus (${bonusTagsList.length})`
                : `+ Bonus (${bonusTagsList.length})`;
        };
        updateBonusBtnLabel();
        bonusToggleBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const allChecked = bonusTagsList.every(t => slot._selected_triggers.has(t));
            bonusTagsList.forEach(t => {
                if (allChecked) slot._selected_triggers.delete(t);
                else slot._selected_triggers.add(t);
            });
            slot.selected_triggers = Array.from(slot._selected_triggers);
            updateBonusBtnLabel();
            refreshView();
            syncSlotAndBroadcast();
        });
        btnGroup.appendChild(bonusToggleBtn);
    }
    btnGroup.appendChild(clearBtn);

    const copyBtn = document.createElement("button");
    copyBtn.className = "ssg-deck-chip";
    copyBtn.style.color = "#FFFFFF";
    copyBtn.style.borderColor = AW_BLUE;
    copyBtn.style.fontWeight = "bold";

    const updateCopyBtnText = () => {
        copyBtn.textContent = `📋 Copy Selected (${slot._selected_triggers.size})`;
    };
    updateCopyBtnText();

    copyBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const selectedList = [];
        const seenCopied = new Set();
        tags.forEach(tObj => {
            const tagStr = typeof tObj === "string" ? tObj : tObj.tag;
            if (slot._selected_triggers.has(tagStr) && !seenCopied.has(tagStr)) {
                seenCopied.add(tagStr);
                selectedList.push(tagStr);
            }
        });
        slot._selected_triggers.forEach(tagStr => {
            if (!seenCopied.has(tagStr)) {
                seenCopied.add(tagStr);
                selectedList.push(tagStr);
            }
        });
        const promptString = selectedList.join(", ");
        if (typeof navigator !== "undefined" && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            try { navigator.clipboard.writeText(promptString); } catch (_) { }
        }
        copyBtn.textContent = `✔ Copied (${selectedList.length})`;
        setTimeout(() => { updateCopyBtnText(); }, 1200);
    });

    toolbar.appendChild(btnGroup);
    toolbar.appendChild(copyBtn);
    container.appendChild(toolbar);

    const cloud = document.createElement("div");
    cloud.className = `ssg-hud-tag-cloud ${showAllRaw ? "ssg-modal-tag-cloud" : ""}`.trim();

    const refreshView = () => {
        const prevScrollTop = cloud.scrollTop;
        cloud.innerHTML = "";
        if (tags.length === 0) {
            cloud.innerHTML = `<span style="color:#64748B; font-style:italic; font-size:10px;">No triggers dispatched</span>`;
            updateCopyBtnText();
            return;
        }

        tags.forEach(tObj => {
            const tagStr = typeof tObj === "string" ? tObj : tObj.tag;
            const isAnchor = Boolean(tObj.is_primary_anchor || slot.primary_anchor === tagStr);
            const isAuthor = Boolean(tObj.is_author);
            const wasFilteredOut = Boolean(showAllRaw && tObj._wasFilteredOut);
            const tagCount = (typeof tObj === "object" && tObj && tObj.count !== null && tObj.count !== undefined) ? tObj.count : null;
            const isSelected = slot._selected_triggers.has(tagStr);
            const isCharLora = isCharacterLoraSlot(slot);
            const physNorm = isCharLora ? normalizeSlotPhysicalDescriptors(slot) : { core: [], secondary: [], all: [] };
            const tagLow = String(tagStr || "").trim().toLowerCase();
            const isCorePhys = isCharLora && !isAnchor && physNorm.core.some(t => t.toLowerCase() === tagLow);
            const isSecPhys = isCharLora && !isAnchor && !isCorePhys && physNorm.secondary.some(t => t.toLowerCase() === tagLow);
            const isPhys = isCorePhys || isSecPhys;
            const eligibleTier = (isCharLora && !isAnchor) ? classifyPhysicalDescriptorTag(tagStr) : null;

            const chip = document.createElement("span");
            const physCls = isCorePhys ? "ssg-physical-core" : (isSecPhys ? "ssg-physical-secondary" : "");
            const rawFilteredCls = wasFilteredOut ? "ssg-chip-raw-filtered" : "";
            const authorCls = isAuthor ? "ssg-chip-author-tag" : "";
            const isBonusTag = Boolean(typeof tObj === "object" && tObj && tObj.is_bonus_tag);
            const bonusCls = isBonusTag ? "ssg-chip-bonus-tag" : "";

            const physHint = isCorePhys
                ? " [Core ◆ Physical — Generator Auto]"
                : (isSecPhys ? " [Secondary ◆ Physical — Generator Auto]" : (eligibleTier ? " [Shift+Click to mark ◆ Physical]" : ""));
            const countHint = tagCount !== null ? ` [Freq: ${tagCount}]` : "";
            const filteredHint = wasFilteredOut ? " [Auto-Filtered — Click to Include]" : "";
            const bonusHint = isBonusTag ? " [Civitai Description Bonus Tag]" : "";
            chip.className = `ssg-hud-tag-chip ${isAnchor ? "ssg-primary-anchor" : ""} ${physCls} ${rawFilteredCls} ${authorCls} ${bonusCls} ${isSelected ? "ssg-chip-selected" : ""}`.replace(/\s+/g, " ").trim();
            const prefix = isAnchor ? "★ " : (isPhys ? "◆ " : (isBonusTag ? "+ " : ""));
            chip.textContent = `${prefix}${tagStr}`;
            chip.title = `${isSelected ? "Click to Deselect" : "Click to Select"}${isAuthor ? " [Author Tag]" : ""}${bonusHint}${countHint}${filteredHint}${physHint}`;

            const togglePhysicalMarker = () => {
                if (!isCharLora || isAnchor || !eligibleTier) return;
                const cur = normalizeSlotPhysicalDescriptors(slot);
                let nextCore = [...cur.core];
                let nextSec = [...cur.secondary];
                if (isPhys) {
                    nextCore = nextCore.filter(t => t.toLowerCase() !== tagLow);
                    nextSec = nextSec.filter(t => t.toLowerCase() !== tagLow);
                } else {
                    if ((nextCore.length + nextSec.length) >= MAX_PHYSICAL_DESCRIPTORS) return;
                    if (eligibleTier === "core") nextCore.push(tagStr);
                    else nextSec.push(tagStr);
                }
                slot.physical_descriptors = { core: nextCore, secondary: nextSec, all: [...nextCore, ...nextSec] };
                slot.stature_tier = inferStatureTierFromTags(slot.physical_descriptors.all);
                const syncList = (list) => {
                    if (!Array.isArray(list)) return;
                    list.forEach(st => {
                        if (typeof st === "object" && st && st.tag) {
                            const sl = st.tag.trim().toLowerCase();
                            const inC = nextCore.some(x => x.toLowerCase() === sl);
                            const inS = !inC && nextSec.some(x => x.toLowerCase() === sl);
                            st.is_physical_descriptor = inC || inS;
                            st.physical_tier = inC ? "core" : (inS ? "secondary" : null);
                        }
                    });
                };
                syncList(slot.structured_triggers);
                syncList(slot.raw_triggers);
                persistSlotPhysicalDescriptors(slot);
                refreshView();
                if (onSelectionChanged) onSelectionChanged();
            };

            if (isCharLora && !isAnchor && eligibleTier) {
                const diamBtn = document.createElement("span");
                diamBtn.className = "ssg-phys-toggle";
                diamBtn.textContent = isPhys ? "◆" : "◇";
                diamBtn.title = isPhys
                    ? `Remove ◆ ${isCorePhys ? "Core" : "Secondary"} Physical Tag`
                    : `Mark as ◆ ${eligibleTier === "core" ? "Core" : "Secondary"} Physical Tag (max ${MAX_PHYSICAL_DESCRIPTORS})`;
                diamBtn.addEventListener("click", (e) => {
                    e.stopPropagation();
                    togglePhysicalMarker();
                });
                chip.appendChild(diamBtn);
            }

            chip.addEventListener("click", (e) => {
                e.stopPropagation();
                if (e.shiftKey && isCharLora && !isAnchor && eligibleTier) {
                    togglePhysicalMarker();
                    return;
                }
                if (slot._selected_triggers.has(tagStr)) {
                    slot._selected_triggers.delete(tagStr);
                } else {
                    slot._selected_triggers.add(tagStr);
                }
                slot.selected_triggers = Array.from(slot._selected_triggers);
                refreshView();
                updateCopyBtnText();
                syncSlotAndBroadcast();
            });
            cloud.appendChild(chip);
        });
        updateCopyBtnText();
        cloud.scrollTop = prevScrollTop;
    };

    let wasConnected = false;
    const onExternalTriggerSync = (e) => {
        if (container.isConnected) {
            wasConnected = true;
        } else if (wasConnected) {
            window.removeEventListener("ssg:lora_triggers_changed", onExternalTriggerSync);
            return;
        }
        const detail = e?.detail;
        if (!detail || detail.deckToken === deckToken) return;
        const dSlotId = detail.slotId ? String(detail.slotId).trim() : "";
        const mySlotId = slot?.id ? String(slot.id).trim() : "";
        const dName = String(detail.loraName || "").replace(/\\/g, "/").trim().toLowerCase();
        const myName = String(slot?.name || "").replace(/\\/g, "/").trim().toLowerCase();
        const idMatches = Boolean(dSlotId && mySlotId && dSlotId === mySlotId);
        const nameMatches = Boolean((!dSlotId || !mySlotId) && dName && myName && dName === myName);
        if (!idMatches && !nameMatches) return;

        const incoming = Array.isArray(detail.selectedTriggers) ? detail.selectedTriggers : [];
        const nextSet = new Set();
        incoming.forEach(rawT => {
            const clean = String(rawT || "").trim();
            if (!clean) return;
            nextSet.add(canonicalTagByLower.get(clean.toLowerCase()) || clean);
        });
        slot._selected_triggers = nextSet;
        slot.selected_triggers = Array.from(nextSet);
        if (syncMirrorSlot && syncMirrorSlot !== slot) {
            syncMirrorSlot._selected_triggers = new Set(nextSet);
            syncMirrorSlot.selected_triggers = Array.from(nextSet);
        }
        refreshView();
    };
    if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
        window.addEventListener("ssg:lora_triggers_changed", onExternalTriggerSync);
    }
    container._ssgCleanupTriggerSync = () => {
        if (typeof window !== "undefined" && typeof window.removeEventListener === "function") {
            window.removeEventListener("ssg:lora_triggers_changed", onExternalTriggerSync);
        }
    };
    container._ssgRefreshTriggerDeck = refreshView;

    refreshView();
    container.appendChild(cloud);
    return container;
}

let activeQuickHudEl = null;
let activeQuickHudCleanup = null;

export function closeQuickHud() {
    if (activeQuickHudCleanup) {
        activeQuickHudCleanup();
        activeQuickHudCleanup = null;
    }
    if (activeQuickHudEl) {
        activeQuickHudEl.remove();
        activeQuickHudEl = null;
    }
}

export function openQuickHud(anchorEvent, slot, hostNode = null) {
    closeQuickHud();
    const liveSlot = resolveLiveSlotInCore(hostNode?.loraCore, slot) || slot;
    const mirrorSlot = liveSlot !== slot ? slot : null;
    const hud = document.createElement("div");
    hud.className = "ssg-quick-hud";
    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
        hud.addEventListener(evtName, (e) => e.stopPropagation());
    });

    const rectX = Math.min(Math.max(16, window.innerWidth - 350), Math.max(16, (anchorEvent?.clientX || 200) + 10));
    const rectY = Math.min(Math.max(72, window.innerHeight - 440), Math.max(72, (anchorEvent?.clientY || 140) - 40));
    hud.style.left = `${rectX}px`;
    hud.style.top = `${rectY}px`;

    const heroBox = document.createElement("div");
    heroBox.className = "ssg-hud-hero";
    const heroUrl = liveSlot.hero_preview_url || slot.hero_preview_url;
    if (heroUrl) {
        const media = createMediaElement(heroUrl, true);
        heroBox.appendChild(media);
    } else {
        heroBox.innerHTML = `<span style="color:#64748B; font-style:italic; font-size:11px;">No Preview Found on Disk</span>`;
    }

    const closeBtn = document.createElement("button");
    closeBtn.className = "ssg-hud-close";
    closeBtn.innerHTML = "✖";
    closeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        closeQuickHud();
    });
    heroBox.appendChild(closeBtn);
    hud.appendChild(heroBox);

    const body = document.createElement("div");
    body.className = "ssg-hud-body";

    const titleWrap = document.createElement("div");
    titleWrap.className = "ssg-hud-title-wrap";
    const nameEl = document.createElement("div");
    nameEl.className = "ssg-hud-name";
    nameEl.textContent = (liveSlot.name || "").split(/[/\\]/).pop().replace(/\.[^/.]+$/, "");
    titleWrap.appendChild(nameEl);

    if (liveSlot.civitai_id) {
        const civBtn = document.createElement("a");
        civBtn.className = "ssg-hud-civ-btn";
        civBtn.href = `https://civitai.com/models/${liveSlot.civitai_id}`;
        civBtn.target = "_blank";
        civBtn.innerHTML = `🌐 Civitai`;
        titleWrap.appendChild(civBtn);
    }
    body.appendChild(titleWrap);

    const metaRow = document.createElement("div");
    metaRow.className = "ssg-hud-meta-row";
    metaRow.style.flexWrap = "wrap";
    const catBadgeHtml = buildCategoryBadgeHtml(liveSlot.classification);
    const loraVariant = resolveModelVariantBadge("", liveSlot);
    const loraVariantHtml = buildVariantBadgeHtml(loraVariant, "full");
    metaRow.innerHTML = `
        <span style="display:inline-flex;align-items:center;gap:4px;">Base: <b style="color:#FFFFFF;">${escapeHtml(liveSlot.base_model || "Unknown")}</b>${loraVariantHtml}</span>
        <span>|</span>
        <span>Hash: <b style="color:${AW_BLUE};">${escapeHtml((liveSlot.hash || "N/A").substring(0, 8))}...</b></span>
        ${catBadgeHtml ? `<span>|</span>${catBadgeHtml}` : ""}
    `;
    body.appendChild(metaRow);

    if (hostNode) {
        const activeArch = hostNode.loraCore?.resolveActiveArchitecture?.() || "";
        const highway = SSGBusEngine.getHighwaySignal(hostNode, hostNode.loraCore?.getBusLane?.());
        const modelVariant = resolveModelVariantBadge(activeArch, highway?.model_name || "");
        const advisoryMsg = getVariantMismatchAdvisory(loraVariant, modelVariant);
        if (advisoryMsg) {
            const advisoryEl = document.createElement("div");
            advisoryEl.className = "ssg-hud-variant-advisory";
            advisoryEl.textContent = advisoryMsg;
            body.appendChild(advisoryEl);
        }
    }

    const triggerDeck = createTriggerSelectionDeck(liveSlot, () => {
        if (hostNode?.loraCore) {
            hostNode.loraCore.commitState();
        }
    }, { hostNode, source: "quick_hud", syncMirrorSlot: mirrorSlot });
    body.appendChild(triggerDeck);

    hud.appendChild(body);
    document.body.appendChild(hud);
    activeQuickHudEl = hud;

    const onOutsideClick = (e) => {
        if (!hud.contains(e.target)) {
            closeQuickHud();
        }
    };
    const onEscapeKey = (e) => {
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            closeQuickHud();
        }
    };
    activeQuickHudCleanup = () => {
        document.removeEventListener("pointerdown", onOutsideClick, true);
        window.removeEventListener("keydown", onEscapeKey, true);
        triggerDeck._ssgCleanupTriggerSync?.();
    };
    window.addEventListener("keydown", onEscapeKey, true);
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(() => {
            if (activeQuickHudEl === hud && hud.isConnected) {
                clampFloatingOverlayToViewport(hud, { minTop: 72, margin: 16, fallbackWidth: 330, fallbackHeight: 380 });
                document.addEventListener("pointerdown", onOutsideClick, true);
            }
        });
    } else {
        document.addEventListener("pointerdown", onOutsideClick, true);
    }
}

export function renderLoraOverviewTab(core, container) {
    const capBanner = buildRegionalCapNoticeBanner(core, {
        onRefresh: () => core.renderActiveTabContent()
    });
    if (capBanner) {
        container.appendChild(capBanner);
    }

    const card = document.createElement("div");
    card.className = "ssg-deck-card";

    const title = document.createElement("div");
    title.className = "ssg-deck-card-title";
    title.textContent = "GLOBAL STACK PARAMETERS & GAIN MULTIPLEXER";
    card.appendChild(title);

    const archRow = document.createElement("div");
    archRow.className = "ssg-deck-row";
    archRow.innerHTML = `<label>Target Architecture / Filter Mode <br><small style="color:#64748B;">Auto-detects from bus lane or upstream model wire, or locks manually.</small></label>`;

    const archSelect = document.createElement("select");
    archSelect.className = "ssg-deck-input-text";
    archSelect.style.maxWidth = "260px";

    const curOverride = String(core.state.arch_override || "AUTO").trim();
    const taxonomyMap = (SSG_TAXONOMY_CACHE && Object.keys(SSG_TAXONOMY_CACHE).length > 0)
        ? SSG_TAXONOMY_CACHE
        : (window.SSG_TAXONOMY_CACHE || {});
    const archEntries = Object.entries(taxonomyMap);

    const baseOptions = [
        { value: "AUTO", label: "AUTO (Bus / Wire Sniffed)" },
        { value: "unfiltered", label: "Unfiltered (Show All LoRAs)" }
    ];
    baseOptions.forEach(opt => {
        const el = document.createElement("option");
        el.value = opt.value;
        el.textContent = opt.label;
        archSelect.appendChild(el);
    });
    archEntries.forEach(([key, spec]) => {
        const el = document.createElement("option");
        el.value = key;
        el.textContent = spec?.display_name || key;
        archSelect.appendChild(el);
    });
    if (curOverride && !Array.from(archSelect.options).some(o => o.value === curOverride)) {
        const customOpt = document.createElement("option");
        customOpt.value = curOverride;
        customOpt.textContent = curOverride;
        archSelect.appendChild(customOpt);
    }
    archSelect.value = curOverride || "AUTO";

    archSelect.addEventListener("change", (e) => {
        core.state.arch_override = e.target.value;
        core.rebalanceRegionalWeights?.();
        core.commitState();
        if (typeof core._updateModalArchBadge === "function") {
            core._updateModalArchBadge();
        }
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
        if (core.node.recalculateSize) core.node.recalculateSize();
        core.renderActiveTabContent();
    });
    archRow.appendChild(archSelect);
    card.appendChild(archRow);

    if (archEntries.length <= 1 && !core._taxonomyRefreshRequested) {
        core._taxonomyRefreshRequested = true;
        ensureModelMatrixLoaded().then((loaded) => {
            if (loaded && Object.keys(loaded).length > archEntries.length && core.modalElement && core.activeTab === "overview") {
                core.renderActiveTabContent();
            }
        }).catch(() => { });
    }

    const mRow = document.createElement("div");
    mRow.className = "ssg-deck-row";
    mRow.innerHTML = `<label>Global Master Strength Multiplier (0.00 to 2.00) <br><small style="color:#64748B;">Applies strictly to Global Stack. Regional &amp; Detailer Stacks retain independent weights.</small></label>`;

    const sliderWrap = document.createElement("div");
    sliderWrap.className = "ssg-deck-slider-wrap";

    const mSlider = document.createElement("input");
    mSlider.type = "range";
    mSlider.min = "0.00";
    mSlider.max = "2.00";
    mSlider.step = "0.05";
    mSlider.value = Number(core.state.master_strength).toFixed(2);

    const mVal = document.createElement("span");
    mVal.className = "ssg-deck-slider-val";
    mVal.textContent = Number(core.state.master_strength).toFixed(2);

    mSlider.addEventListener("input", () => {
        core.state.master_strength = parseFloat(mSlider.value);
        mVal.textContent = core.state.master_strength.toFixed(2);
        core.commitState();
    });

    attachInlineNumericEditor(mVal, mSlider, (val) => {
        core.state.master_strength = val;
        core.commitState();
    });

    sliderWrap.appendChild(mSlider);
    sliderWrap.appendChild(mVal);
    mRow.appendChild(sliderWrap);
    card.appendChild(mRow);

    const fRow = document.createElement("div");
    fRow.className = "ssg-deck-row";
    fRow.innerHTML = `<label>Force Single Strength (LTX / Multi-Modal) <br><small style="color:#64748B;">Collapse VID/V2A/AUD/A2V/OTH sliders back to a single STR + CLIP pair.</small></label>`;
    const fToggle = document.createElement("input");
    fToggle.type = "checkbox";
    fToggle.checked = Boolean(core.state.force_single_strength);
    fToggle.style.cursor = "pointer";
    fToggle.addEventListener("change", () => {
        core.state.force_single_strength = Boolean(fToggle.checked);
        core.commitState();
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
        if (core.node.recalculateSize) core.node.recalculateSize();
    });
    fRow.appendChild(fToggle);
    card.appendChild(fRow);

    const pRow = document.createElement("div");
    pRow.className = "ssg-deck-row";
    pRow.innerHTML = `<label>Civitai Web & API Service Provider:</label>`;

    const pSelect = document.createElement("select");
    pSelect.className = "ssg-deck-input-text";
    pSelect.style.maxWidth = "220px";
    pSelect.innerHTML = `
        <option value="civitai">Civitai Standard (civitai.com)</option>
        <option value="civitai_red">Civitai Red (civitai.red)</option>
    `;
    pSelect.value = core.state.civitai_provider || "civitai";
    pSelect.addEventListener("change", (e) => {
        core.state.civitai_provider = e.target.value;
        core.commitState();
    });
    pRow.appendChild(pSelect);
    card.appendChild(pRow);

    const metaWrap = document.createElement("div");
    metaWrap.style.marginTop = "8px";
    const metaRow = document.createElement("div");
    metaRow.className = "ssg-deck-row";
    const metaChecked = core.state.auto_fetch_civitai_meta !== false;
    metaRow.innerHTML = `
        <label for="ssg_auto_fetch_meta_cb" style="cursor:pointer;">Auto-Fetch Civitai Metadata on Run<br><small style="color:#64748B;">Populates missing <code>.metadata.json</code> sidecars by SHA-256 for executed Global, Regional, and Detailer LoRAs.</small></label>
        <input type="checkbox" id="ssg_auto_fetch_meta_cb" style="accent-color:${AW_BLUE}; cursor:pointer;" ${metaChecked ? "checked" : ""}>
    `;
    const metaCb = metaRow.querySelector("#ssg_auto_fetch_meta_cb");
    metaCb.addEventListener("change", (e) => {
        core.state.auto_fetch_civitai_meta = Boolean(e.target.checked);
        core.commitState();
    });
    metaWrap.appendChild(metaRow);

    const metaWarn = document.createElement("div");
    metaWarn.style.cssText = "margin-top:6px; padding:7px 10px; border-radius:4px; background:rgba(245, 158, 11, 0.10); border:1px solid rgba(245, 158, 11, 0.45); color:#F59E0B; font-size:11px; line-height:1.45;";
    metaWarn.innerHTML = "&#9888; Disabling this degrades architecture auto-detection and sampling calibration when local <code>.metadata.json</code> sidecars are missing.";
    metaWrap.appendChild(metaWarn);
    card.appendChild(metaWrap);

    const prevRow = document.createElement("div");
    prevRow.className = "ssg-deck-row";
    prevRow.style.marginTop = "10px";
    const prevChecked = Boolean(core.state.auto_download_civitai_preview);
    prevRow.innerHTML = `
        <label for="ssg_auto_dl_preview_cb" style="cursor:pointer;">Auto-Download Civitai Preview on Run<br><small style="color:#64748B;">Opt-in: saves a local preview image alongside <code>.metadata.json</code> if no local preview exists on disk.</small></label>
        <input type="checkbox" id="ssg_auto_dl_preview_cb" style="accent-color:${AW_BLUE}; cursor:pointer;" ${prevChecked ? "checked" : ""}>
    `;
    const prevCb = prevRow.querySelector("#ssg_auto_dl_preview_cb");
    prevCb.addEventListener("change", (e) => {
        core.state.auto_download_civitai_preview = Boolean(e.target.checked);
        core.commitState();
    });
    card.appendChild(prevRow);

    container.appendChild(card);

    const mountedGlobalLoras = (core.getGlobalLoras?.() || []).filter(s => s && s.name && s.name !== "None");
    const mountedCard = document.createElement("div");
    mountedCard.className = "ssg-deck-card";
    mountedCard.style.marginTop = "12px";

    const mountedTitle = document.createElement("div");
    mountedTitle.className = "ssg-deck-card-title";
    mountedTitle.textContent = `MOUNTED GLOBAL LORA STACK (${mountedGlobalLoras.length})`;
    mountedCard.appendChild(mountedTitle);

    if (mountedGlobalLoras.length === 0) {
        const emptyEl = document.createElement("div");
        emptyEl.style.cssText = "padding:8px 10px; font-size:11px; color:#64748B; font-style:italic;";
        emptyEl.textContent = "No Global LoRAs mounted in this bank.";
        mountedCard.appendChild(emptyEl);
    } else {
        const rowsWrap = document.createElement("div");
        rowsWrap.style.cssText = "display:flex; flex-direction:column; gap:4px;";
        mountedGlobalLoras.forEach((slot, idx) => {
            const row = document.createElement("div");
            row.style.cssText = "display:flex; align-items:center; justify-content:space-between; gap:8px; padding:6px 9px; border-radius:4px; background:#090c10; border:1px solid #1e242c; cursor:pointer;";
            if (slot.enabled === false) {
                row.style.opacity = "0.48";
            }
            const stem = String(slot.name || "").split(/[/\\]/).pop().replace(/\.[^/.]+$/, "");
            const vTag = resolveModelVariantBadge("", slot);
            const vBadgeHtml = buildVariantBadgeHtml(vTag, "full");
            const catHtml = buildCategoryBadgeHtml(slot.classification);
            const strVal = Number(slot.str ?? slot.model_weight ?? 1.0).toFixed(2);
            const clipVal = Number(slot.clip ?? slot.clip_weight ?? 1.0).toFixed(2);
            const safeStem = escapeHtml(stem);
            row.innerHTML = `
                <div style="display:flex; align-items:center; gap:6px; min-width:0; flex:1 1 auto;">
                    <span style="width:7px; height:7px; border-radius:50%; flex-shrink:0; background:${slot.enabled === false ? "#475569" : AW_EMERALD};"></span>
                    <span style="color:#E2E8F0; font-family:monospace; font-size:11px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${idx + 1}. ${safeStem}</span>
                    ${vBadgeHtml}
                    ${catHtml}
                </div>
                <div style="display:inline-flex; align-items:center; gap:6px; flex-shrink:0; font-family:monospace; font-size:10px; color:#94A3B8;">
                    <span>STR <b style="color:${AW_BLUE};">${strVal}</b></span>
                    <span>CLIP <b style="color:#E2E8F0;">${clipVal}</b></span>
                </div>
            `;
            row.title = `Inspect ${slot.name}`;
            row.addEventListener("click", () => {
                core.activeTab = `lora_${slot.id}`;
                core.renderActiveTabContent();
            });
            rowsWrap.appendChild(row);
        });
        mountedCard.appendChild(rowsWrap);
    }
    container.appendChild(mountedCard);

    const guideCard = document.createElement("div");
    guideCard.className = "ssg-deck-card";
    guideCard.style.marginTop = "12px";
    guideCard.innerHTML = `
        <div class="ssg-deck-card-title">QUICK REFERENCE — STACK ROUTING &amp; WEIGHT CONTROLS</div>
        <div style="background:#090c10; border:1px solid #1e242c; border-radius:4px; padding:10px 12px; font-size:11px; color:#94a3b8; line-height:1.5; display:flex; flex-direction:column; gap:7px;">
            <div>
                <b style="color:#00E5FF;">Global vs. Regional vs. Detailer Stacks:</b><br>
                • <b style="color:#ffffff;">Global Stack:</b> Patches the entire scene (styles, lighting, aesthetics) and scales by <code>Global Master Strength</code>.<br>
                • <b style="color:#ffffff;">Regional Stack:</b> Isolates character LoRAs per Lip Service bounding box so multiple characters never bleed together.<br>
                • <b style="color:#ffffff;">Detailer Stack:</b> Routes exclusively to <code>SSG Catfishin'</code> face/detail crops without altering Pass 0 composition.
            </div>
            <div>
                <b style="color:#00E5FF;">Model (<code>STR</code>) vs. CLIP Strength &amp; LTX Multi-Modal Sliders:</b> <code>STR</code> controls visual/structural weight; <code>CLIP</code> controls trigger-word sensitivity. On LTX-Video models, <code>VID / V2A / AUD / A2V / OTH</code> let you balance video motion vs. audio generation independently.
            </div>
        </div>
    `;
    container.appendChild(guideCard);
}

export function resetSlotMetadataAndTriggers(slot, stackType = "global") {
    if (!slot || typeof slot !== "object") return;
    slot.classification = stackType === "regional"
        ? "Subject/Character"
        : (stackType === "detailer" ? "Detail/Concept" : "Style/Aesthetic");
    slot._manualClassification = false;
    slot.manual_classification = false;
    slot._classificationSynced = false;
    slot._manualWeight = false;
    slot.manual_weight = false;
    slot._hasSavedWeightOverride = false;
    slot.has_saved_weight_override = false;
    slot._autoRegionalCapWeight = false;
    slot.recommended_weight = null;
    slot.creator_weight_raw = null;
    slot.recommended_weight_clamped = false;
    slot.recommended_weight_source = null;
    slot.description_tags = [];
    slot.bonus_triggers = [];
    slot.base_model = "Unknown";
    slot.variant_badge = null;
    slot.primary_anchor = null;
    slot.all_triggers = [];
    slot.author_triggers = [];
    slot.triggers = [];
    slot.raw_triggers = [];
    slot.structured_triggers = [];
    slot.physical_descriptors = { core: [], secondary: [], all: [] };
    slot.stature_tier = "standard";
    slot.selected_triggers = [];
    slot._selected_triggers = null;
    slot.context_buckets = { attire: [], scene: [], optics: [] };
    slot.provenance = { gender: "unknown", cast: null, is_multi: false };
    slot.metadata_tier = "None";
    slot.civitai_id = null;
    slot.civitai_version_id = null;
    slot.hash = null;
    slot.notes = "";
    slot.raw_json = null;
    slot.hero_preview_url = null;
    slot.carousel_previews = [];
}

export function applyLoraMetadataToSlot(slot, meta, tierFallback = "Local Disk", options = {}) {
    if (!slot || !meta) return;
    const isManualClass = Boolean(slot._manualClassification || slot.manual_classification);
    if (isManualClass) {
        slot._manualClassification = true;
        slot.manual_classification = true;
    }
    const isManualWeight = Boolean(slot._manualWeight || slot.manual_weight);
    if (isManualWeight) {
        slot._manualWeight = true;
        slot.manual_weight = true;
    }
    slot.description_tags = Array.isArray(meta.description_tags) ? [...meta.description_tags] : [];
    slot.bonus_triggers = Array.isArray(meta.bonus_triggers) ? [...meta.bonus_triggers] : [...slot.description_tags];
    const recW = (meta.recommended_weight !== undefined && meta.recommended_weight !== null && Number.isFinite(Number(meta.recommended_weight)))
        ? Number(meta.recommended_weight)
        : null;
    slot.recommended_weight = recW;
    slot.creator_weight_raw = (meta.creator_weight_raw !== undefined && meta.creator_weight_raw !== null && Number.isFinite(Number(meta.creator_weight_raw)))
        ? Number(meta.creator_weight_raw)
        : null;
    slot.recommended_weight_clamped = Boolean(meta.recommended_weight_clamped);
    slot.recommended_weight_source = meta.recommended_weight_source || null;
    slot.hash = meta.hash || slot.hash || null;
    const appliedSavedOverride = applySavedOverrideToSlot(slot, meta.user_weight_override || null);
    if (!appliedSavedOverride && options?.applyRecommendedWeight && recW !== null && !isManualWeight) {
        slot.model_weight = recW;
        slot.str = recW;
        slot.clip_weight = recW;
        slot.clip = recW;
    }
    const cloneTriggerEntry = (entry) => (entry && typeof entry === "object" ? Object.assign({}, entry) : entry);
    slot.base_model = meta.base_model || "Unknown";
    slot.variant_badge = meta.variant_badge || resolveModelVariantBadge("", Object.assign({}, meta, { name: slot.name }));
    slot.primary_anchor = meta.primary_anchor || null;
    slot.structured_triggers = Array.isArray(meta.structured_triggers)
        ? meta.structured_triggers.map(cloneTriggerEntry)
        : [];
    slot.raw_triggers = Array.isArray(meta.raw_triggers)
        ? meta.raw_triggers.map(cloneTriggerEntry)
        : [];
    // Always clear stale derived trigger arrays before rebuilding from fresh metadata
    slot.all_triggers = [];
    slot.triggers = [];
    const authorFromStructured = slot.structured_triggers
        .filter(t => typeof t === "object" && t && t.is_author && t.tag)
        .map(t => String(t.tag).trim())
        .filter(Boolean);
    slot.author_triggers = authorFromStructured.length > 0
        ? authorFromStructured
        : (slot.primary_anchor ? [slot.primary_anchor] : []);
    slot.all_triggers = extractSlotAllTriggers(slot);
    slot.provenance = (meta.provenance && typeof meta.provenance === "object")
        ? Object.assign({}, meta.provenance)
        : { gender: "unknown", cast: null, is_multi: false };
    slot.context_buckets = (meta.context_buckets && typeof meta.context_buckets === "object")
        ? {
            attire: [...(meta.context_buckets.attire || [])],
            scene: [...(meta.context_buckets.scene || [])],
            optics: [...(meta.context_buckets.optics || [])]
        }
        : { attire: [], scene: [], optics: [] };
    if (slot._selected_triggers instanceof Set) {
        slot._selected_triggers = new Set(slot._selected_triggers);
        slot.selected_triggers = Array.from(slot._selected_triggers);
    } else if (Array.isArray(slot._selected_triggers)) {
        slot._selected_triggers = new Set(slot._selected_triggers);
        slot.selected_triggers = Array.from(slot._selected_triggers);
    } else if (Array.isArray(slot.selected_triggers)) {
        slot._selected_triggers = new Set(slot.selected_triggers);
        slot.selected_triggers = Array.from(slot._selected_triggers);
    } else {
        slot._selected_triggers = new Set();
        slot.selected_triggers = [];
    }
    if (meta.classification && !isManualClass) {
        slot.classification = meta.classification;
    }
    if (isCharacterLoraSlot(slot)) {
        slot.physical_descriptors = (meta.physical_descriptors && typeof meta.physical_descriptors === "object")
            ? {
                core: [...(meta.physical_descriptors.core || [])],
                secondary: [...(meta.physical_descriptors.secondary || [])],
                all: [...(meta.physical_descriptors.all || [])]
            }
            : normalizeSlotPhysicalDescriptors(slot);
        slot.stature_tier = meta.stature_tier || inferStatureTierFromTags(slot.physical_descriptors.all);
    } else {
        slot.physical_descriptors = { core: [], secondary: [], all: [] };
        slot.stature_tier = "standard";
    }
    slot._classificationSynced = true;
    slot.metadata_tier = meta.tier || tierFallback;
    slot.hero_preview_url = meta.hero_preview_url || null;
    slot.carousel_previews = Array.isArray(meta.carousel_previews) ? [...meta.carousel_previews] : [];
    slot.civitai_id = meta.civitai_id || null;
    slot.civitai_version_id = meta.civitai_version_id || null;
    slot.hash = meta.hash || slot.hash || null;
    if (typeof meta.notes === "string") {
        slot.notes = meta.notes;
    } else if (meta.raw_json && typeof meta.raw_json.notes === "string") {
        slot.notes = meta.raw_json.notes;
    } else {
        slot.notes = "";
    }
    slot.raw_json = meta.raw_json || null;
}

function _appendPossibleBonusTagsSection(metaCard, slot, core, triggerDeck) {
    const bonusTagsDeduped = [];
    const seenLow = new Set();
    const anchorLow = String(slot.primary_anchor || "").trim().toLowerCase();
    const pushBonus = (raw) => {
        const clean = typeof raw === "string" ? raw.trim() : (raw?.tag ? String(raw.tag).trim() : "");
        if (!clean) return;
        const low = clean.toLowerCase();
        if (low === anchorLow || seenLow.has(low)) return;
        seenLow.add(low);
        bonusTagsDeduped.push(clean);
    };
    if (Array.isArray(slot.description_tags)) slot.description_tags.forEach(pushBonus);
    if (Array.isArray(slot.bonus_triggers)) slot.bonus_triggers.forEach(pushBonus);
    if (Array.isArray(slot.raw_triggers)) {
        slot.raw_triggers.forEach(rObj => {
            if (rObj && typeof rObj === "object" && rObj.is_bonus_tag) pushBonus(rObj.tag);
        });
    }
    if (bonusTagsDeduped.length === 0) return;

    const section = document.createElement("div");
    section.className = "ssg-bonus-tags-section";
    section.style.cssText = "margin-top:12px; padding-top:10px; border-top:1px dashed rgba(245, 158, 11, 0.35); display:flex; flex-direction:column; gap:6px;";

    const title = document.createElement("div");
    title.style.cssText = "font-size:10px; font-weight:bold; letter-spacing:0.04em; color:#F59E0B;";
    title.textContent = "Possible Bonus Tags (Sniffed from Civitai — may or may not be correct)";
    section.appendChild(title);

    const cloud = document.createElement("div");
    cloud.className = "ssg-hud-tag-cloud ssg-modal-tag-cloud";

    const ensureSelectedSet = () => {
        if (!(slot._selected_triggers instanceof Set)) {
            const initArr = Array.isArray(slot._selected_triggers)
                ? slot._selected_triggers
                : (Array.isArray(slot.selected_triggers) ? slot.selected_triggers : []);
            slot._selected_triggers = new Set(initArr.map(t => String(t || "").trim()).filter(Boolean));
        }
        return slot._selected_triggers;
    };

    const renderChips = () => {
        const selSet = ensureSelectedSet();
        cloud.innerHTML = "";
        bonusTagsDeduped.forEach(tagStr => {
            const isSelected = selSet.has(tagStr);
            const chip = document.createElement("span");
            chip.className = `ssg-hud-tag-chip ssg-chip-bonus-tag ${isSelected ? "ssg-chip-selected" : ""}`.trim();
            chip.style.borderStyle = "dashed";
            if (!isSelected) {
                chip.style.borderColor = "rgba(245, 158, 11, 0.45)";
                chip.style.color = "#FCD34D";
            }
            chip.textContent = `+ ${tagStr}`;
            chip.title = `${isSelected ? "Click to Deselect" : "Click to Select"} [Possible Bonus Tag — Sniffed from Civitai description]`;
            chip.addEventListener("click", (e) => {
                e.stopPropagation();
                const curSet = ensureSelectedSet();
                if (curSet.has(tagStr)) curSet.delete(tagStr);
                else curSet.add(tagStr);
                const normalizedArr = Array.from(curSet);
                slot._selected_triggers = new Set(normalizedArr);
                slot.selected_triggers = [...normalizedArr];
                if (core.node?.loraCore) {
                    const liveSlot = resolveLiveSlotInCore(core.node.loraCore, slot);
                    if (liveSlot && liveSlot !== slot) {
                        liveSlot._selected_triggers = new Set(normalizedArr);
                        liveSlot.selected_triggers = [...normalizedArr];
                    }
                }
                renderChips();
                triggerDeck._ssgRefreshTriggerDeck?.();
                core.commitState();
                dispatchLoraTriggersChanged({
                    slotId: slot.id || null,
                    loraName: slot.name || "",
                    selectedTriggers: [...normalizedArr],
                    source: "modal_bonus_tags",
                    lane: core.node?.loraCore?.getBusLane?.() ?? null,
                    nodeId: core.node?.id ?? null
                });
            });
            cloud.appendChild(chip);
        });
    };

    let wasConnected = false;
    const onExternalSync = (e) => {
        if (section.isConnected) wasConnected = true;
        else if (wasConnected) {
            window.removeEventListener("ssg:lora_triggers_changed", onExternalSync);
            return;
        }
        const detail = e?.detail;
        if (!detail || detail.source === "modal_bonus_tags") return;
        const dId = detail.slotId ? String(detail.slotId).trim() : "";
        const myId = slot?.id ? String(slot.id).trim() : "";
        const dName = String(detail.loraName || "").replace(/\\/g, "/").trim().toLowerCase();
        const myName = String(slot?.name || "").replace(/\\/g, "/").trim().toLowerCase();
        if (!(dId && myId && dId === myId) && !((!dId || !myId) && dName && myName && dName === myName)) return;
        renderChips();
    };
    if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
        window.addEventListener("ssg:lora_triggers_changed", onExternalSync);
    }

    renderChips();
    section.appendChild(cloud);
    metaCard.appendChild(section);
}

function _applySavedNotesToSlot(slot, savedNotes, provenance) {
    slot.notes = savedNotes;
    if (provenance && typeof provenance === "object") {
        slot.provenance = Object.assign({}, slot.provenance, provenance);
    }
    if (!slot.raw_json || typeof slot.raw_json !== "object") {
        slot.raw_json = {};
    }
    slot.raw_json.notes = savedNotes;
    const cached = window.SSG_LoraMetaCache?.[slot.name];
    if (cached) {
        cached.notes = savedNotes;
        if (provenance && typeof provenance === "object") {
            cached.provenance = Object.assign({}, cached.provenance, provenance);
        }
        if (cached.raw_json && typeof cached.raw_json === "object") {
            cached.raw_json.notes = savedNotes;
        }
    }
}

function openUserNotesModal({ slot, cleanStem, onSaved }) {
    const backdrop = document.createElement("div");
    backdrop.style.cssText = "position:fixed;inset:0;z-index:10050;background:rgba(3,6,12,0.72);display:flex;align-items:center;justify-content:center;padding:16px;";
    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evt) => {
        backdrop.addEventListener(evt, (e) => e.stopPropagation());
    });

    const dialog = document.createElement("div");
    dialog.style.cssText = `width:min(460px,92vw);background:#0d1117;border:1px solid ${AW_BLUE};border-radius:8px;box-shadow:0 18px 48px rgba(0,0,0,0.75);padding:16px;display:flex;flex-direction:column;gap:10px;`;

    const header = document.createElement("div");
    header.style.cssText = "display:flex;flex-direction:column;gap:3px;";
    const titleEl = document.createElement("div");
    titleEl.style.cssText = `color:${AW_BLUE};font-size:12px;font-weight:bold;letter-spacing:0.06em;text-transform:uppercase;`;
    titleEl.textContent = "User Notes";
    const subEl = document.createElement("div");
    subEl.style.cssText = "color:#94A3B8;font-size:11px;font-family:monospace;word-break:break-word;";
    subEl.textContent = cleanStem;
    header.append(titleEl, subEl);

    const textarea = document.createElement("textarea");
    textarea.rows = 5;
    textarea.maxLength = 2000;
    textarea.placeholder = "Add notes or gender overrides (e.g. male, 1boy, female, 1girl)...";
    textarea.value = typeof slot.notes === "string"
        ? slot.notes
        : (slot.raw_json && typeof slot.raw_json.notes === "string" ? slot.raw_json.notes : "");
    textarea.style.cssText = "width:100%;box-sizing:border-box;resize:vertical;min-height:96px;max-height:240px;padding:9px 10px;border-radius:6px;border:1px solid #334155;background:#07090C;color:#E2E8F0;font-size:12px;line-height:1.45;font-family:inherit;outline:none;";
    textarea.addEventListener("focus", () => { textarea.style.borderColor = AW_BLUE; });
    textarea.addEventListener("blur", () => { textarea.style.borderColor = "#334155"; });

    const errEl = document.createElement("div");
    errEl.style.cssText = "display:none;color:#F87171;font-size:11px;";

    const btnRow = document.createElement("div");
    btnRow.style.cssText = "display:flex;justify-content:flex-end;gap:8px;margin-top:2px;";

    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-deck-chip";
    cancelBtn.textContent = "Cancel";

    const doneBtn = document.createElement("button");
    doneBtn.type = "button";
    doneBtn.className = "ssg-deck-chip";
    doneBtn.textContent = "Done";
    doneBtn.style.cssText = `border-color:${AW_BLUE};color:#FFFFFF;font-weight:bold;`;

    const closePopup = () => {
        window.removeEventListener("keydown", onEsc, true);
        backdrop.remove();
    };
    const onEsc = (e) => {
        if (e.key === "Escape") {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            closePopup();
        }
    };
    window.addEventListener("keydown", onEsc, true);
    backdrop.addEventListener("click", (e) => { if (e.target === backdrop) closePopup(); });
    cancelBtn.addEventListener("click", closePopup);

    doneBtn.addEventListener("click", async () => {
        doneBtn.disabled = true;
        cancelBtn.disabled = true;
        errEl.style.display = "none";
        doneBtn.textContent = "Saving...";
        try {
            const res = await fetch("/api/ssg/lora/notes", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ lora_name: slot.name, notes: textarea.value })
            });
            let data = {};
            try { data = await res.json(); } catch (_) { }
            if (!res.ok) {
                errEl.textContent = data?.error || `Failed to save notes (HTTP ${res.status})`;
                errEl.style.display = "block";
                doneBtn.disabled = false;
                cancelBtn.disabled = false;
                doneBtn.textContent = "Done";
                return;
            }
            const savedNotes = typeof data.notes === "string" ? data.notes : textarea.value.trim();
            _applySavedNotesToSlot(slot, savedNotes, data.provenance);
            if (onSaved) onSaved(savedNotes);
            closePopup();
        } catch (e) {
            errEl.textContent = `Network error saving notes: ${e.message}`;
            errEl.style.display = "block";
            doneBtn.disabled = false;
            cancelBtn.disabled = false;
            doneBtn.textContent = "Done";
        }
    });

    btnRow.append(cancelBtn, doneBtn);
    dialog.append(header, textarea, errEl, btnRow);
    backdrop.appendChild(dialog);
    document.body.appendChild(backdrop);
    textarea.focus();
}

export async function renderDedicatedLoraInspectorTab(core, container, slot, stackTypeOrRegional = "global") {
    const stackType = typeof stackTypeOrRegional === "string"
        ? stackTypeOrRegional
        : (stackTypeOrRegional ? "regional" : "global");
    const isRegional = stackType === "regional";
    const isDetailer = stackType === "detailer";
    const normPath = (slot.name || "").replace(/\\/g, "/");
    const lastSlash = normPath.lastIndexOf("/");
    const dirPart = lastSlash !== -1 ? normPath.substring(0, lastSlash + 1) : "";
    const filePart = lastSlash !== -1 ? normPath.substring(lastSlash + 1) : normPath;
    const cleanStem = filePart.replace(/\.[^/.]+$/, "");
    const activeDomain = core.state.civitai_provider === "civitai_red" ? "civitai.red" : "civitai.com";

    const isManualClass = Boolean(slot._manualClassification || slot.manual_classification);
    if (isManualClass) {
        slot._manualClassification = true;
        slot.manual_classification = true;
    }
    const needsMetaRefresh = !slot.hero_preview_url
        || !slot.base_model
        || slot.base_model === "Unknown"
        || !slot.civitai_id
        || (!isManualClass && !slot._classificationSynced)
        || !Array.isArray(slot.raw_triggers)
        || slot.notes === undefined;
    if (needsMetaRefresh && slot.name && slot.name !== "None") {
        const meta = await fetchLoraMetadata(slot.name, false, core.state.civitai_provider);
        if (meta) {
            applyLoraMetadataToSlot(slot, meta, "Local Disk");
            core.commitState();
        }
    }

    if (isRegional) {
        const capBanner = buildRegionalCapNoticeBanner(core, {
            onRefresh: () => core.renderActiveTabContent()
        });
        if (capBanner) {
            container.appendChild(capBanner);
        }
    }

    const card = document.createElement("div");
    card.className = "ssg-deck-card";

    const titleWrap = document.createElement("div");
    titleWrap.className = "ssg-deck-card-title";
    titleWrap.style.display = "flex";
    titleWrap.style.justifyContent = "space-between";
    titleWrap.style.alignItems = "center";

    const bannerCls = isDetailer ? "ssg-banner-detailer" : (isRegional ? "ssg-banner-regional" : "ssg-banner-global");
    const bannerLabel = isDetailer ? "DETAILER STACK" : (isRegional ? "REGIONAL STACK" : "GLOBAL STACK");
    const accentColor = isDetailer ? AW_AMBER_WARNING : (isRegional ? AW_EMERALD : AW_BLUE);
    const nameEl = document.createElement("div");
    nameEl.innerHTML = `
        <span class="ssg-section-banner ${bannerCls}" style="margin-right:6px;">
            ${bannerLabel}
        </span>
        <span style="color:#64748B;">${escapeHtml(dirPart)}</span><span style="color:${accentColor}; font-weight:bold;">${escapeHtml(filePart)}</span>
    `;

    const btnActions = document.createElement("div");
    btnActions.style.display = "flex";
    btnActions.style.gap = "8px";

    let notesDisplayBlock = null;
    let notesDisplayBody = null;
    const syncNotesDisplay = () => {
        if (!notesDisplayBlock || !notesDisplayBody) return;
        const val = typeof slot.notes === "string"
            ? slot.notes.trim()
            : (slot.raw_json && typeof slot.raw_json.notes === "string" ? slot.raw_json.notes.trim() : "");
        if (val) {
            notesDisplayBody.textContent = val;
            notesDisplayBlock.style.display = "flex";
        } else {
            notesDisplayBody.textContent = "";
            notesDisplayBlock.style.display = "none";
        }
    };

    const notesBtn = document.createElement("button");
    notesBtn.type = "button";
    notesBtn.className = "ssg-deck-chip";
    notesBtn.textContent = "User Notes";
    notesBtn.title = "Edit user notes saved in this LoRA's .metadata.json sidecar";
    notesBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        openUserNotesModal({
            slot,
            cleanStem,
            onSaved: () => {
                syncNotesDisplay();
                core.commitState();
            }
        });
    });

    const fetchBtn = document.createElement("button");
    fetchBtn.className = "ssg-deck-chip";
    fetchBtn.innerHTML = `<span>⬇ Fetch from ${core.state.civitai_provider === "civitai_red" ? "CivitaiRed" : "Civitai"}</span>`;
    fetchBtn.addEventListener("click", async () => {
        fetchBtn.disabled = true;
        fetchBtn.innerHTML = `<span>⏳ Downloading...</span>`;
        try {
            const res = await fetch("/ssg/lora/civitai", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name: slot.name, provider: core.state.civitai_provider })
            });
            if (res.ok) {
                const data = await res.json();
                applyLoraMetadataToSlot(slot, data, "Civitai Remote");
                window.SSG_LoraMetaCache[slot.name] = data;
                core.commitState();
                if (core.node.rebuildDomRows) core.node.rebuildDomRows();
                core.renderActiveTabContent();
            } else {
                const err = await res.json();
                console.warn(`Civitai Fetch Notice: ${err.error || "Model not found by hash"}`);
                fetchBtn.disabled = false;
                fetchBtn.innerHTML = `<span>⬇ Fetch from ${core.state.civitai_provider === "civitai_red" ? "CivitaiRed" : "Civitai"}</span>`;
            }
        } catch (e) {
            console.error(`Network error fetching from Civitai: ${e.message}`);
            fetchBtn.disabled = false;
            fetchBtn.innerHTML = `<span>⬇ Fetch from ${core.state.civitai_provider === "civitai_red" ? "CivitaiRed" : "Civitai"}</span>`;
        }
    });

    const viewCivBtn = document.createElement("button");
    viewCivBtn.className = "ssg-deck-chip";
    viewCivBtn.innerHTML = `<span>🌐 Open on ${core.state.civitai_provider === "civitai_red" ? "CivitaiRed" : "Civitai"}</span>`;
    viewCivBtn.addEventListener("click", () => {
        if (slot.civitai_id) {
            window.open(`https://${activeDomain}/models/${slot.civitai_id}`, "_blank");
        } else {
            const searchParam = encodeURIComponent(cleanStem);
            window.open(`https://${activeDomain}/search/models?query=${searchParam}`, "_blank");
        }
    });

    btnActions.appendChild(notesBtn);
    btnActions.appendChild(fetchBtn);
    btnActions.appendChild(viewCivBtn);

    titleWrap.appendChild(nameEl);
    titleWrap.appendChild(btnActions);
    card.appendChild(titleWrap);

    const strGrid = document.createElement("div");
    strGrid.style.display = "grid";
    strGrid.style.gridTemplateColumns = "1fr 1fr";
    strGrid.style.gap = "16px";

    const mRow = document.createElement("div");
    mRow.className = "ssg-deck-row";
    mRow.innerHTML = `<label>Model Strength (-20.0 to +20.0):</label>`;
    const mWrap = document.createElement("div");
    mWrap.className = "ssg-deck-slider-wrap";

    const currentModelVal = slot.model_weight !== undefined ? slot.model_weight : (slot.str !== undefined ? slot.str : 1.0);
    const mSlider = document.createElement("input");
    mSlider.type = "range";
    mSlider.min = "-20.00";
    mSlider.max = "20.00";
    mSlider.step = "0.05";
    mSlider.value = Number(currentModelVal).toFixed(2);

    const mVal = document.createElement("span");
    mVal.className = "ssg-deck-slider-val";
    mVal.textContent = Number(currentModelVal).toFixed(2);

    const persistIfRegionalChar = () => {
        if (isRegional && isCharacterLoraSlot(slot)) {
            persistSlotWeightOverride(slot);
        }
    };

    mSlider.addEventListener("input", () => {
        const val = parseFloat(mSlider.value);
        slot.model_weight = val;
        slot.str = val;
        slot._manualWeight = true;
        slot.manual_weight = true;
        slot._autoRegionalCapWeight = false;
        mVal.textContent = val.toFixed(2);
        core.commitState();
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
    });
    mSlider.addEventListener("change", () => {
        persistIfRegionalChar();
    });

    attachInlineNumericEditor(mVal, mSlider, (val) => {
        slot.model_weight = val;
        slot.str = val;
        slot._manualWeight = true;
        slot.manual_weight = true;
        slot._autoRegionalCapWeight = false;
        persistIfRegionalChar();
        core.commitState();
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
    });

    mWrap.appendChild(mSlider);
    mWrap.appendChild(mVal);
    mRow.appendChild(mWrap);
    strGrid.appendChild(mRow);

    const cRow = document.createElement("div");
    cRow.className = "ssg-deck-row";
    cRow.innerHTML = `<label>CLIP Strength (-20.0 to +20.0):</label>`;
    const cWrap = document.createElement("div");
    cWrap.className = "ssg-deck-slider-wrap";

    const currentClipVal = slot.clip_weight !== undefined ? slot.clip_weight : (slot.clip !== undefined ? slot.clip : 1.0);
    const cSlider = document.createElement("input");
    cSlider.type = "range";
    cSlider.min = "-20.00";
    cSlider.max = "20.00";
    cSlider.step = "0.05";
    cSlider.value = Number(currentClipVal).toFixed(2);

    const cVal = document.createElement("span");
    cVal.className = "ssg-deck-slider-val";
    cVal.textContent = Number(currentClipVal).toFixed(2);

    cSlider.addEventListener("input", () => {
        const val = parseFloat(cSlider.value);
        slot.clip_weight = val;
        slot.clip = val;
        slot._manualWeight = true;
        slot.manual_weight = true;
        slot._autoRegionalCapWeight = false;
        cVal.textContent = val.toFixed(2);
        core.commitState();
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
    });
    cSlider.addEventListener("change", () => {
        persistIfRegionalChar();
    });

    attachInlineNumericEditor(cVal, cSlider, (val) => {
        slot.clip_weight = val;
        slot.clip = val;
        slot._manualWeight = true;
        slot.manual_weight = true;
        slot._autoRegionalCapWeight = false;
        persistIfRegionalChar();
        core.commitState();
        if (core.node.rebuildDomRows) core.node.rebuildDomRows();
    });

    cWrap.appendChild(cSlider);
    cWrap.appendChild(cVal);
    cRow.appendChild(cWrap);
    strGrid.appendChild(cRow);

    card.appendChild(strGrid);

    if (isRegional && isCharacterLoraSlot(slot) && (slot._hasSavedWeightOverride || slot.has_saved_weight_override)) {
        const ovBar = document.createElement("div");
        ovBar.style.cssText = "display:flex; align-items:center; justify-content:space-between; gap:8px; margin-top:8px; padding:5px 9px; border-radius:4px; background:rgba(56, 189, 248, 0.08); border:1px solid rgba(56, 189, 248, 0.30); color:#94A3B8; font-size:10px;";
        ovBar.innerHTML = `<span>Saved per-hash weight override active (bypasses automatic UNet/SDXL cap).</span>`;
        const resetOvBtn = document.createElement("button");
        resetOvBtn.type = "button";
        resetOvBtn.className = "ssg-deck-chip";
        resetOvBtn.style.cssText = "padding:2px 7px; font-size:10px;";
        resetOvBtn.textContent = "Reset to Auto";
        resetOvBtn.addEventListener("click", async () => {
            await persistSlotWeightOverride(slot, { clear: true });
            slot._manualWeight = false;
            slot.manual_weight = false;
            slot._hasSavedWeightOverride = false;
            slot.has_saved_weight_override = false;
            slot._autoRegionalCapWeight = true;
            core.rebalanceRegionalWeights?.(slot);
            core.commitState();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            core.renderActiveTabContent();
        });
        ovBar.appendChild(resetOvBtn);
        card.appendChild(ovBar);
    }

    const classRow = document.createElement("div");
    classRow.className = "ssg-deck-row";
    classRow.style.marginTop = "12px";
    classRow.style.paddingTop = "10px";
    classRow.style.borderTop = "1px solid #1E293B";
    classRow.innerHTML = `<label>LoRA Classification (Generator Hint):</label>`;

    const classSelect = document.createElement("select");
    classSelect.className = "ssg-deck-input-text";
    classSelect.style.maxWidth = "220px";
    const options = ["None", "Subject/Character", "Attire/Clothing", "Style/Aesthetic", "Detail/Concept"];
    options.forEach(opt => {
        const el = document.createElement("option");
        el.value = opt;
        el.textContent = opt;
        classSelect.appendChild(el);
    });
    classSelect.value = slot.classification || (isRegional ? "Subject/Character" : (isDetailer ? "Detail/Concept" : "Style/Aesthetic"));
    classSelect.addEventListener("change", (e) => {
        slot.classification = e.target.value;
        slot._manualClassification = true;
        slot.manual_classification = true;
        if (isCharacterLoraSlot(slot)) {
            normalizeSlotPhysicalDescriptors(slot);
        } else {
            slot.physical_descriptors = { core: [], secondary: [], all: [] };
            slot.stature_tier = "standard";
        }
        core.commitState();
        const pillSlot = container.querySelector(".ssg-inspector-cat-pill");
        if (pillSlot) {
            pillSlot.innerHTML = buildCategoryBadgeHtml(slot.classification)
                || `<span style="color:#64748B; font-family:monospace;">Unclassified</span>`;
        }
    });
    classRow.appendChild(classSelect);
    card.appendChild(classRow);

    container.appendChild(card);

    const mediaCard = document.createElement("div");
    mediaCard.className = "ssg-deck-card";

    const mediaTitle = document.createElement("div");
    mediaTitle.className = "ssg-deck-card-title";
    mediaTitle.textContent = "VISUAL PREVIEW MEDIA & CATALOG CAROUSEL";
    mediaCard.appendChild(mediaTitle);

    const heroBox = document.createElement("div");
    heroBox.style.width = "100%";
    heroBox.style.height = "340px";
    heroBox.style.backgroundColor = "#07090C";
    heroBox.style.border = "1px solid #1E293B";
    heroBox.style.borderRadius = "6px";
    heroBox.style.display = "flex";
    heroBox.style.alignItems = "center";
    heroBox.style.justifyContent = "center";
    heroBox.style.overflow = "hidden";
    heroBox.style.position = "relative";

    const metaHud = document.createElement("div");
    metaHud.style.position = "absolute";
    metaHud.style.bottom = "0";
    metaHud.style.left = "0";
    metaHud.style.right = "0";
    metaHud.style.backgroundColor = "rgba(7, 9, 12, 0.94)";
    metaHud.style.borderTop = `1px solid ${AW_BLUE}`;
    metaHud.style.padding = "8px 12px";
    metaHud.style.display = "flex";
    metaHud.style.flexDirection = "column";
    metaHud.style.gap = "6px";
    metaHud.style.opacity = "0";
    metaHud.style.pointerEvents = "none";
    metaHud.style.transition = "opacity 0.2s ease";
    metaHud.style.maxHeight = "180px";
    metaHud.style.overflowY = "auto";
    metaHud.style.userSelect = "text";
    metaHud.style.zIndex = "10";

    heroBox.addEventListener("mouseenter", () => {
        if (metaHud.dataset.hasMeta === "true") {
            metaHud.style.opacity = "1";
            metaHud.style.pointerEvents = "auto";
        }
    });
    heroBox.addEventListener("mouseleave", () => {
        metaHud.style.opacity = "0";
        metaHud.style.pointerEvents = "none";
    });

    const updateMetaHudContent = (metaObj) => {
        metaHud.innerHTML = "";
        if (!metaObj) {
            metaHud.dataset.hasMeta = "false";
            return;
        }
        metaHud.dataset.hasMeta = "true";

        const hudHeader = document.createElement("div");
        hudHeader.style.display = "flex";
        hudHeader.style.justifyContent = "space-between";
        hudHeader.style.alignItems = "center";

        const hudTitle = document.createElement("span");
        hudTitle.style.color = AW_BLUE;
        hudTitle.style.fontWeight = "bold";
        hudTitle.style.fontSize = "11px";
        hudTitle.textContent = "GENERATION PARAMETERS";

        const copyRawLink = document.createElement("span");
        copyRawLink.style.fontSize = "10px";
        copyRawLink.style.color = "#64748B";
        copyRawLink.style.cursor = "pointer";
        copyRawLink.style.textDecoration = "underline";
        copyRawLink.textContent = "Copy All RAW";
        copyRawLink.addEventListener("click", (e) => {
            e.stopPropagation();
            const dump = `Positive: ${metaObj.prompt || ""}\nNegative: ${metaObj.negative || ""}\nSeed: ${metaObj.seed || ""}, Steps: ${metaObj.steps || ""}, Sampler: ${metaObj.sampler || ""}, CFG: ${metaObj.cfg || ""}`;
            navigator.clipboard.writeText(dump);
            copyRawLink.textContent = "✔ Copied!";
            setTimeout(() => { copyRawLink.textContent = "Copy All RAW"; }, 1500);
        });

        hudHeader.appendChild(hudTitle);
        hudHeader.appendChild(copyRawLink);
        metaHud.appendChild(hudHeader);

        if (metaObj.prompt) {
            const posWrap = document.createElement("div");
            posWrap.style.display = "flex";
            posWrap.style.justifyContent = "space-between";
            posWrap.style.alignItems = "flex-start";
            posWrap.style.gap = "8px";
            posWrap.style.fontSize = "10px";
            posWrap.style.backgroundColor = "rgba(15, 23, 42, 0.6)";
            posWrap.style.padding = "4px 6px";
            posWrap.style.borderRadius = "3px";

            const posText = document.createElement("div");
            posText.style.color = "#E2E8F0";
            posText.style.lineHeight = "1.3";
            posText.style.wordBreak = "break-word";
            posText.innerHTML = `<span style="color:${AW_BLUE}; font-weight:bold;">POS:</span> `;
            posText.appendChild(document.createTextNode(String(metaObj.prompt)));

            const copyPosBtn = document.createElement("button");
            copyPosBtn.className = "ssg-deck-chip";
            copyPosBtn.style.padding = "2px 6px";
            copyPosBtn.style.fontSize = "9px";
            copyPosBtn.style.flexShrink = "0";
            copyPosBtn.textContent = "📋 Copy";
            copyPosBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                navigator.clipboard.writeText(metaObj.prompt);
                copyPosBtn.textContent = "✔ Copied";
                setTimeout(() => { copyPosBtn.textContent = "📋 Copy"; }, 1500);
            });

            posWrap.appendChild(posText);
            posWrap.appendChild(copyPosBtn);
            metaHud.appendChild(posWrap);
        }

        if (metaObj.negative) {
            const negWrap = document.createElement("div");
            negWrap.style.display = "flex";
            negWrap.style.justifyContent = "space-between";
            negWrap.style.alignItems = "flex-start";
            negWrap.style.gap = "8px";
            negWrap.style.fontSize = "10px";
            negWrap.style.backgroundColor = "rgba(15, 23, 42, 0.6)";
            negWrap.style.padding = "4px 6px";
            negWrap.style.borderRadius = "3px";

            const negText = document.createElement("div");
            negText.style.color = "#E2E8F0";
            negText.style.lineHeight = "1.3";
            negText.style.wordBreak = "break-word";
            negText.innerHTML = `<span style="color:#F59E0B; font-weight:bold;">NEG:</span> `;
            negText.appendChild(document.createTextNode(String(metaObj.negative)));

            const copyNegBtn = document.createElement("button");
            copyNegBtn.className = "ssg-deck-chip";
            copyNegBtn.style.padding = "2px 6px";
            copyNegBtn.style.fontSize = "9px";
            copyNegBtn.style.flexShrink = "0";
            copyNegBtn.textContent = "📋 Copy";
            copyNegBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                navigator.clipboard.writeText(metaObj.negative);
                copyNegBtn.textContent = "✔ Copied";
                setTimeout(() => { copyNegBtn.textContent = "📋 Copy"; }, 1500);
            });

            negWrap.appendChild(negText);
            negWrap.appendChild(copyNegBtn);
            metaHud.appendChild(negWrap);
        }

        const techRow = document.createElement("div");
        techRow.style.fontSize = "10px";
        techRow.style.color = AW_TEXT_MUTED;
        techRow.style.display = "flex";
        techRow.style.gap = "8px";
        techRow.style.alignItems = "center";
        techRow.style.flexWrap = "wrap";

        if (metaObj.seed) {
            const seedBadge = document.createElement("button");
            seedBadge.className = "ssg-deck-chip";
            seedBadge.style.padding = "1px 6px";
            seedBadge.style.fontSize = "9px";
            seedBadge.style.color = "#FFFFFF";
            seedBadge.style.backgroundColor = "rgba(30, 41, 59, 0.8)";
            seedBadge.innerHTML = `Seed: <b style="color:${AW_BLUE}; margin-left:3px;">${escapeHtml(metaObj.seed)}</b> 📋`;
            seedBadge.addEventListener("click", (e) => {
                e.stopPropagation();
                navigator.clipboard.writeText(String(metaObj.seed).trim());
                seedBadge.innerHTML = `Seed: <b style="color:#00FF66; margin-left:3px;">Copied!</b>`;
                setTimeout(() => {
                    seedBadge.innerHTML = `Seed: <b style="color:${AW_BLUE}; margin-left:3px;">${escapeHtml(metaObj.seed)}</b> 📋`;
                }, 1500);
            });
            techRow.appendChild(seedBadge);
        }

        if (metaObj.steps) {
            techRow.appendChild(document.createTextNode(`Steps: ${metaObj.steps}`));
        }
        if (metaObj.sampler) {
            techRow.appendChild(document.createTextNode(`Sampler: ${metaObj.sampler}`));
        }
        if (metaObj.cfg) {
            techRow.appendChild(document.createTextNode(`CFG: ${metaObj.cfg}`));
        }
        metaHud.appendChild(techRow);
    };

    const allPreviews = slot.carousel_previews || [];
    const activeHeroObj = allPreviews.find(p => (typeof p === "string" ? p : p.url) === slot.hero_preview_url) || (allPreviews[0] || null);

    if (slot.hero_preview_url) {
        const heroMedia = createMediaElement(slot.hero_preview_url, true);
        heroBox.appendChild(heroMedia);
        updateMetaHudContent(activeHeroObj && typeof activeHeroObj === "object" ? activeHeroObj.meta : null);
    } else {
        heroBox.innerHTML = `<span style="color:#64748B; font-style:italic;">No preview images/videos found on disk or catalog.</span>`;
    }

    heroBox.appendChild(metaHud);
    mediaCard.appendChild(heroBox);

    const carouselTrack = document.createElement("div");
    carouselTrack.style.display = "flex";
    carouselTrack.style.gap = "8px";
    carouselTrack.style.overflowX = "auto";
    carouselTrack.style.padding = "6px 2px";
    carouselTrack.style.marginTop = "4px";

    if (allPreviews.length > 0) {
        allPreviews.forEach((previewItem) => {
            const imgUrl = typeof previewItem === "string" ? previewItem : previewItem.url;
            const metaData = typeof previewItem === "object" ? previewItem.meta : null;

            const thumbWrap = document.createElement("div");
            thumbWrap.style.width = "64px";
            thumbWrap.style.height = "64px";
            thumbWrap.style.flexShrink = "0";
            thumbWrap.style.borderRadius = "4px";
            thumbWrap.style.border = imgUrl === slot.hero_preview_url ? `2px solid ${AW_BLUE}` : "1px solid #242C37";
            thumbWrap.style.overflow = "hidden";
            thumbWrap.style.cursor = "pointer";
            thumbWrap.style.backgroundColor = "#161B22";
            thumbWrap.style.transition = "border-color 0.15s ease";

            const thumb = createMediaElement(imgUrl, false);
            thumbWrap.appendChild(thumb);

            thumbWrap.addEventListener("click", () => {
                slot.hero_preview_url = imgUrl;
                heroBox.querySelectorAll("img, video").forEach(el => el.remove());
                const newHero = createMediaElement(imgUrl, true);
                heroBox.insertBefore(newHero, metaHud);
                updateMetaHudContent(metaData);
                carouselTrack.querySelectorAll("div").forEach(d => d.style.border = "1px solid #242C37");
                thumbWrap.style.border = `2px solid ${AW_BLUE}`;
                core.commitState();
            });

            carouselTrack.appendChild(thumbWrap);
        });
        mediaCard.appendChild(carouselTrack);
    }

    container.appendChild(mediaCard);

    const metaCard = document.createElement("div");
    metaCard.className = "ssg-deck-card";

    const metaHeader = document.createElement("div");
    metaHeader.className = "ssg-deck-card-title";
    const totalRawTriggers = Array.isArray(slot.raw_triggers) && slot.raw_triggers.length > 0
        ? slot.raw_triggers.length
        : (Array.isArray(slot.structured_triggers) ? slot.structured_triggers.length : 0);
    metaHeader.textContent = `ALL SHIPPED TRIGGER TAGS — UNFILTERED (${totalRawTriggers} • ${slot.metadata_tier || "Local"})`;
    metaCard.appendChild(metaHeader);

    const triggerDeck = createTriggerSelectionDeck(slot, () => {
        core.commitState();
    }, { showAllRaw: true, hostNode: core.node, source: "modal_tab" });
    metaCard.appendChild(triggerDeck);
    _appendPossibleBonusTagsSection(metaCard, slot, core, triggerDeck);

    notesDisplayBlock = document.createElement("div");
    notesDisplayBlock.className = "ssg-inspector-notes-block";
    notesDisplayBlock.style.cssText = "margin-top:12px; padding:8px 10px; border-radius:6px; background:#090c10; border:1px solid #1e293b; display:none; flex-direction:column; gap:4px;";
    const notesDisplayTitle = document.createElement("div");
    notesDisplayTitle.style.cssText = `font-size:10px; font-weight:bold; letter-spacing:0.05em; color:${AW_BLUE}; text-transform:uppercase;`;
    notesDisplayTitle.textContent = "Notes";
    notesDisplayBody = document.createElement("div");
    notesDisplayBody.style.cssText = "font-size:11px; color:#E2E8F0; line-height:1.45; white-space:pre-wrap; word-break:break-word;";
    notesDisplayBlock.appendChild(notesDisplayTitle);
    notesDisplayBlock.appendChild(notesDisplayBody);
    syncNotesDisplay();
    metaCard.appendChild(notesDisplayBlock);

    container.appendChild(metaCard);

    const infoCard = document.createElement("div");
    infoCard.className = "ssg-deck-card";

    const infoTitle = document.createElement("div");
    infoTitle.className = "ssg-deck-card-title";
    infoTitle.style.display = "flex";
    infoTitle.style.justifyContent = "space-between";
    infoTitle.style.alignItems = "center";

    const infoLabel = document.createElement("span");
    infoLabel.textContent = "LOCAL SIDECAR METADATA & SCHEMA INSPECTOR";

    const copyJsonBtn = document.createElement("button");
    copyJsonBtn.className = "ssg-deck-chip";
    copyJsonBtn.textContent = "📋 Copy JSON";
    copyJsonBtn.addEventListener("click", () => {
        navigator.clipboard.writeText(JSON.stringify(slot.raw_json || slot, null, 2));
        copyJsonBtn.textContent = "✔ Copied!";
        setTimeout(() => { copyJsonBtn.textContent = "📋 Copy JSON"; }, 1500);
    });

    infoTitle.appendChild(infoLabel);
    infoTitle.appendChild(copyJsonBtn);
    infoCard.appendChild(infoTitle);

    const detailsTable = document.createElement("div");
    detailsTable.style.display = "grid";
    detailsTable.style.gridTemplateColumns = "160px 1fr";
    detailsTable.style.gap = "8px 12px";
    detailsTable.style.fontSize = "11px";
    detailsTable.style.padding = "4px 0";
    const detectedCatBadge = buildCategoryBadgeHtml(slot.classification)
        || `<span style="color:#64748B; font-family:monospace;">Unclassified</span>`;
    const inspectorVariantBadge = buildVariantBadgeHtml(resolveModelVariantBadge("", slot), "full");
    const recWeightLabel = Number.isFinite(Number(slot.recommended_weight))
        ? `${Number(slot.recommended_weight).toFixed(2)}${slot.recommended_weight_clamped && Number.isFinite(Number(slot.creator_weight_raw)) ? ` (clamped from ${Number(slot.creator_weight_raw).toFixed(2)})` : ""}`
        : "Default (1.00)";
    detailsTable.innerHTML = `
        <span style="color:#64748B;">Base Model:</span>
        <span style="color:#FFFFFF; font-family:monospace; display:inline-flex; align-items:center; gap:6px;">${escapeHtml(slot.base_model || "Unknown / Not Indexed")}${inspectorVariantBadge}</span>
        <span style="color:#64748B;">Detected Category:</span>
        <span class="ssg-inspector-cat-pill">${detectedCatBadge}</span>
        <span style="color:#64748B;">Primary Anchor:</span>
        <span style="color:#00FF66; font-family:monospace; font-weight:bold;">${escapeHtml(slot.primary_anchor || "None Isolated")}</span>
        <span style="color:#64748B;">Creator Default Weight:</span>
        <span style="color:${AW_BLUE}; font-family:monospace;">${recWeightLabel}</span>
        <span style="color:#64748B;">Civitai Model Version:</span>
        <span style="color:#FFFFFF; font-family:monospace;">${escapeHtml(slot.civitai_version_id || "None")}</span>
        <span style="color:#64748B;">Civitai Model ID:</span>
        <span style="color:#FFFFFF; font-family:monospace;">${escapeHtml(slot.civitai_id || "None")}</span>
        <span style="color:#64748B;">SHA256 Hash:</span>
        <span style="color:${AW_BLUE}; font-family:monospace; word-break:break-all;">${escapeHtml(slot.hash || "Not Computed")}</span>
    `;
    infoCard.appendChild(detailsTable);

    const jsonDetails = document.createElement("details");
    jsonDetails.style.marginTop = "8px";
    jsonDetails.style.fontSize = "11px";

    const summary = document.createElement("summary");
    summary.textContent = "View Formatted .metadata.json Payload";
    summary.style.cursor = "pointer";
    summary.style.color = AW_BLUE;
    summary.style.outline = "none";

    const codeBlock = document.createElement("pre");
    codeBlock.style.background = "#07090C";
    codeBlock.style.border = "1px solid #1E293B";
    codeBlock.style.padding = "10px";
    codeBlock.style.borderRadius = "4px";
    codeBlock.style.maxHeight = "220px";
    codeBlock.style.overflow = "auto";
    codeBlock.style.color = "#94A3B8";
    codeBlock.style.marginTop = "8px";
    codeBlock.textContent = slot.raw_json ? JSON.stringify(slot.raw_json, null, 2) : "// No sidecar JSON found on disk.";

    jsonDetails.appendChild(summary);
    jsonDetails.appendChild(codeBlock);
    infoCard.appendChild(jsonDetails);

    container.appendChild(infoCard);
}

export function mountLoraModal(core, initialTab = "overview") {
    core.activeTab = initialTab;
    const activeArch = core.resolveActiveArchitecture();
    const currentLane = core.getBusLane();
    const cleanArch = core.formatArchBadgeLabel(activeArch);

    if (core._modalBusUnsub) {
        core._modalBusUnsub();
        core._modalBusUnsub = null;
    }

    const chassis = createStandardChassis({
        moduleName: "SSG LORA TOOLBOX",
        manualId: "lora_toolbox",
        manualTitle: "LoRA Toolbox",
        busLane: currentLane,
        modelFamily: cleanArch,
        showNav: true,
        hostNode: core.node,
        onClose: () => {
            if (core._modalBusUnsub) {
                core._modalBusUnsub();
                core._modalBusUnsub = null;
            }
            core._updateModalArchBadge = null;
            core.commitState();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            if (core.node.recalculateSize) core.node.recalculateSize();
            core.modalElement = null;
        },
        onReset: () => {
            if (typeof core.node?._ssgFactoryReset === "function") {
                core.node._ssgFactoryReset();
            } else {
                const bank = core.getActiveBank();
                const clearedSlots = [
                    ...(bank.global_loras || []),
                    ...(bank.regional_loras || []),
                    ...(bank.detailer_loras || [])
                ];
                bank.global_loras.length = 0;
                bank.regional_loras.length = 0;
                bank.detailer_loras.length = 0;
                clearedSlots.forEach(s => {
                    if (s?.id && typeof core.recordRemovedSlotId === "function") {
                        core.recordRemovedSlotId(s.id);
                    }
                    if (s?.name && s.name !== "None" && typeof core.recordRemovedLoraFile === "function") {
                        core.recordRemovedLoraFile(s.name);
                    }
                });
                core.state.master_strength = 1.0;
                core.state.arch_override = "AUTO";
                core.state.target_model = "unfiltered";
                core.state.force_single_strength = false;
                core.state.dispatch_mode = "auto";
                core.commitState();
                if (core.node.rebuildDomRows) core.node.rebuildDomRows();
                if (core.node.recalculateSize) core.node.recalculateSize();
            }
            core.rebuildSidebarTabs(chassis);
            core.renderActiveTabContent(chassis.mainStage);
        },
        onMatrixReset: async () => {
            await ensureModelMatrixLoaded();
            core.state.master_strength = 1.0;
            core.commitState();
            core._updateModalArchBadge?.();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            if (core.node.recalculateSize) core.node.recalculateSize();
            core.rebuildSidebarTabs(chassis);
            core.renderActiveTabContent(chassis.mainStage);
        },
        matrixResetDescription: "This will refresh Central Model Matrix architecture specs for LoRA Toolbox, re-sync variant compatibility badges, and reset Master Strength back to 1.00 without deleting your loaded LoRA slots.\n\nYour standard bank reset (↺ RESET) remains separate on the right side of the header."
    });

    const { centerBay, busBtn, archBadge, mainStage } = chassis;
    core.modalElement = chassis.win;

    core._updateModalArchBadge = () => {
        if (archBadge) {
            archBadge.textContent = core.formatArchBadgeLabel(core.resolveActiveArchitecture());
        }
    };
    core._updateModalArchBadge();
    core._modalBusUnsub = SSGBusEngine.subscribeToBus(core.node, () => {
        core._updateModalArchBadge?.();
    }, () => core.getBusLane());
    if (busBtn) {
        busBtn.addEventListener("click", () => {
            core._updateModalArchBadge?.();
        });
    }

    const bankCockpit = createStackBankCockpit({
        moduleType: "lora",
        state: core.state,
        onSlotSwitch: (slotKey) => {
            core.switchSlot(slotKey);
            core.rebuildSidebarTabs(chassis);
            core.renderActiveTabContent(mainStage);
        },
        onStateChange: () => {
            core.commitState();
            if (core.node.rebuildDomRows) core.node.rebuildDomRows();
            if (core.node.recalculateSize) core.node.recalculateSize();
            core.rebuildSidebarTabs(chassis);
            core.renderActiveTabContent(mainStage);
        },
        checkSlotHasData: (slot) => {
            return (Array.isArray(slot?.global_loras) && slot.global_loras.length > 0) ||
                (Array.isArray(slot?.regional_loras) && slot.regional_loras.length > 0) ||
                (Array.isArray(slot?.detailer_loras) && slot.detailer_loras.length > 0);
        },
        getEmptySlotPayload: (slotKey) => ({
            name: `Stack ${slotKey}`,
            global_loras: [],
            regional_loras: [],
            detailer_loras: []
        }),
        getTargetArch: () => core.resolveActiveArchitecture()
    });

    centerBay.appendChild(bankCockpit.element);
    core.rebuildSidebarTabs(chassis);
    core.renderActiveTabContent(mainStage);
}

export function rebuildLoraSidebarTabs(core, chassis) {
    const { navRail, createTab } = chassis;
    if (!navRail) return;
    navRail.innerHTML = "";
    navRail.classList.add("ssg-lora-nav-rail");
    navRail.style.display = "flex";
    navRail.style.flexDirection = "column";
    navRail.style.overflow = "hidden";
    navRail.style.minHeight = "0";

    const overviewTab = createTab("overview", "Stack Overview & Global", "⚙");
    if (overviewTab) {
        overviewTab.element.style.flex = "0 0 auto";
        overviewTab.element.classList.toggle("active", core.activeTab === "overview");
        overviewTab.element.addEventListener("click", () => {
            navRail.querySelectorAll(".ssg-deck-tab-btn").forEach(b => b.classList.remove("active"));
            overviewTab.element.classList.add("active");
            core.activeTab = "overview";
            core.renderActiveTabContent(chassis.mainStage);
        });
    }

    const sectionsContainer = document.createElement("div");
    sectionsContainer.className = "ssg-lora-nav-sections";
    sectionsContainer.style.flex = "1 1 0";
    sectionsContainer.style.minHeight = "0";
    sectionsContainer.style.display = "flex";
    sectionsContainer.style.flexDirection = "column";
    sectionsContainer.style.gap = "8px";
    sectionsContainer.style.overflow = "hidden";
    navRail.appendChild(sectionsContainer);

    const appendStackSection = (stackArray, prefix, labelTitle, icon) => {
        if (!stackArray || stackArray.length === 0) return;

        const variantCls = prefix === "g"
            ? "ssg-nav-global"
            : (prefix === "d" ? "ssg-nav-detailer" : "ssg-nav-regional");

        const sectionEl = document.createElement("div");
        sectionEl.className = `ssg-lora-nav-section ${variantCls}`;
        sectionEl.dataset.stackSection = prefix;
        // Adaptive flex sizing: fits item count naturally without clipping or pushing sibling stacks off-screen
        const adaptiveMinHeight = Math.min(28 + (stackArray.length * 36), 112);
        sectionEl.style.flex = `0 1 auto`;
        sectionEl.style.minHeight = `${adaptiveMinHeight}px`;
        sectionEl.style.display = "flex";
        sectionEl.style.flexDirection = "column";
        sectionEl.style.overflow = "hidden";

        const header = document.createElement("div");
        header.className = "ssg-lora-nav-section-header";
        const headerLabel = document.createElement("span");
        headerLabel.textContent = labelTitle;
        const countBadge = document.createElement("span");
        countBadge.className = "ssg-lora-nav-section-count";
        countBadge.textContent = String(stackArray.length);
        header.appendChild(headerLabel);
        header.appendChild(countBadge);
        sectionEl.appendChild(header);

        const listEl = document.createElement("div");
        listEl.className = "ssg-lora-nav-section-list";
        listEl.style.flex = "1 1 auto";
        listEl.style.minHeight = "0";
        listEl.style.overflowY = "auto";
        sectionEl.appendChild(listEl);

        stackArray.forEach((slot, idx) => {
            const tabId = `lora_${slot.id}`;
            const cleanStem = slot.name && slot.name !== "None"
                ? slot.name.split(/[/\\]/).pop().replace(/\.[^/.]+$/, "")
                : `Slot ${idx + 1} (Empty)`;

            const slotTab = createTab(tabId, `${idx + 1}. ${cleanStem}`, icon);
            if (slotTab) {
                slotTab.element.classList.toggle("active", core.activeTab === tabId);
                slotTab.element.addEventListener("click", () => {
                    navRail.querySelectorAll(".ssg-deck-tab-btn").forEach(b => b.classList.remove("active"));
                    slotTab.element.classList.add("active");
                    core.activeTab = tabId;
                    core.renderActiveTabContent(chassis.mainStage);
                });
                listEl.appendChild(slotTab.element);
            }
        });

        sectionsContainer.appendChild(sectionEl);
    };

    const gLoras = core.getGlobalLoras();
    const rLoras = core.getRegionalLoras();
    const dLoras = core.getDetailerLoras();

    if (gLoras.length > 0) {
        appendStackSection(gLoras, "g", "GLOBAL STACK", "🌐");
    }
    if (rLoras.length > 0) {
        appendStackSection(rLoras, "r", "REGIONAL STACK", "📍");
    }
    if (dLoras.length > 0) {
        appendStackSection(dLoras, "d", "DETAILER STACK", "🔍");
    }
}

export function renderLoraActiveTabContent(core, stageEl) {
    const body = stageEl || core.modalElement?.querySelector(".ssg-chassis-stage");
    if (!body) return;
    body.innerHTML = "";
    body.style.overflowY = "auto";
    body.style.padding = "16px";

    if (core.activeTab === "overview") {
        core.renderOverviewTab(body);
    } else if (core.activeTab.startsWith("lora_")) {
        const slotId = core.activeTab.replace("lora_", "");
        const gLoras = core.getGlobalLoras();
        const rLoras = core.getRegionalLoras();
        const dLoras = core.getDetailerLoras();
        const gMatch = gLoras.find(s => s.id === slotId);
        const rMatch = rLoras.find(s => s.id === slotId);
        const dMatch = dLoras.find(s => s.id === slotId);
        const slot = gMatch || rMatch || dMatch;
        const stackType = dMatch ? "detailer" : (rMatch ? "regional" : "global");

        if (slot) {
            core.renderDedicatedLoraTab(body, slot, stackType).catch(err => {
                console.error("[SSG LoRA Toolbox] Render tab fault:", err);
            });
        } else {
            core.activeTab = "overview";
            core.renderOverviewTab(body);
        }
    }
}

export function normalizeDetailerSlotTriggers(slot) {
    if (!slot || typeof slot !== "object") return;
    if (slot._selected_triggers instanceof Set) {
        slot.selected_triggers = Array.from(slot._selected_triggers);
        return;
    }
    if (Array.isArray(slot._selected_triggers)) {
        slot._selected_triggers = new Set(slot._selected_triggers);
        slot.selected_triggers = Array.from(slot._selected_triggers);
        return;
    }
    if (Array.isArray(slot.selected_triggers)) {
        // Respect explicit arrays verbatim (including intentional empty [])
        slot._selected_triggers = new Set(slot.selected_triggers);
        return;
    }
    if (slot.selected_triggers === undefined || slot.selected_triggers === null) {
        if (isCharacterLoraSlot(slot)) {
            const autoList = _buildCharacterAutoSelectedTriggers(slot);
            slot._selected_triggers = new Set(autoList);
            slot.selected_triggers = autoList;
        } else {
            const seeded = new Set();
            if (typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
                seeded.add(slot.primary_anchor.trim());
            }
            slot._selected_triggers = seeded;
            slot.selected_triggers = Array.from(seeded);
        }
    }
}

export function extractSlotAllTriggers(slot) {
    if (!slot || typeof slot !== "object") return [];
    const seen = new Set();
    const result = [];
    const pushTag = (raw) => {
        const clean = typeof raw === "string"
            ? raw.trim()
            : (raw && typeof raw.tag === "string" ? raw.tag.trim() : "");
        if (!clean) return;
        const key = clean.toLowerCase();
        if (!seen.has(key)) {
            seen.add(key);
            result.push(clean);
        }
    };
    if (typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
        pushTag(slot.primary_anchor);
    }
    if (Array.isArray(slot.structured_triggers)) {
        slot.structured_triggers.forEach(pushTag);
    }
    if (Array.isArray(slot.all_triggers)) {
        slot.all_triggers.forEach(pushTag);
    }
    if (Array.isArray(slot.triggers)) {
        slot.triggers.forEach(pushTag);
    }
    return result;
}

const _INSPECTOR_VERSION_SUFFIX_RE = /(?:[\s_-]+(?:v\d+(?:\.\d+)?|ver\d+|ilxl|il|xl|sdxl|pony|pdxl|noob|noobai|flux|lora|ckpt|fp16|bf16|final|beta|alpha|rev\d+|r\d+))+$/i;

function _dedupeSlotTriggerList(tags = [], primaryAnchor = "") {
    const out = [];
    const seenNorm = new Set();
    const seenStems = new Set();
    const pushOne = (raw, isAnchor = false) => {
        if (!raw || typeof raw !== "string") return;
        for (const seg of raw.split(",")) {
            const clean = seg.trim();
            if (!clean) continue;
            const norm = clean.toLowerCase().replace(/[_\s-]+/g, " ").trim();
            const stem = norm.replace(_INSPECTOR_VERSION_SUFFIX_RE, "").replace(/[_\s-]+/g, " ").trim() || norm;
            if (!norm || seenNorm.has(norm)) continue;
            if (stem && seenStems.has(stem)) continue;
            seenNorm.add(norm);
            if (stem && (isAnchor || stem !== norm || stem.length >= 3)) {
                seenStems.add(stem);
            }
            out.push(clean);
        }
    };
    if (primaryAnchor && typeof primaryAnchor === "string" && primaryAnchor.trim()) {
        pushOne(primaryAnchor, true);
    }
    for (const t of (Array.isArray(tags) ? tags : [])) {
        pushOne(t, false);
    }
    return out;
}

function _buildCharacterAutoSelectedTriggers(slot) {
    const anchor = typeof slot?.primary_anchor === "string" ? slot.primary_anchor.trim() : "";
    const phys = normalizeSlotPhysicalDescriptors(slot);
    const core = Array.isArray(phys?.core) && phys.core.length > 0
        ? phys.core
        : (Array.isArray(slot?.core_physical_triggers) ? slot.core_physical_triggers : []);
    const secondary = Array.isArray(phys?.secondary) && phys.secondary.length > 0
        ? phys.secondary
        : (Array.isArray(slot?.secondary_physical_triggers) ? slot.secondary_physical_triggers : []);
    return _dedupeSlotTriggerList([...core, ...secondary], anchor);
}

export function seedStackSlotTriggers(slot, stackType) {
    if (!slot || typeof slot !== "object") return;
    if (stackType === "detailer") {
        slot._selected_triggers = new Set();
        if (typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
            slot._selected_triggers.add(slot.primary_anchor.trim());
        } else if (Array.isArray(slot.structured_triggers) && slot.structured_triggers.length > 0) {
            const authorEntry = slot.structured_triggers.find(
                t => t && typeof t === "object" && t.is_author && typeof t.tag === "string" && t.tag.trim()
            );
            const firstEntry = authorEntry || slot.structured_triggers[0];
            const firstTag = typeof firstEntry === "string"
                ? firstEntry.trim()
                : (typeof firstEntry?.tag === "string" ? firstEntry.tag.trim() : "");
            if (firstTag) {
                slot._selected_triggers.add(firstTag);
            }
        }
        slot.selected_triggers = Array.from(slot._selected_triggers);
    } else if (stackType === "regional" || stackType === "global") {
        if (isCharacterLoraSlot(slot)) {
            // Character / Subject LoRAs always auto-select ★ Primary Anchor + ◆ physical triggers (Global & Regional)
            const autoList = _buildCharacterAutoSelectedTriggers(slot);
            slot._selected_triggers = new Set(autoList);
            slot.selected_triggers = autoList;
        } else {
            // Non-Character LoRAs (style, clothing, scene, action, concept): ★ Primary Anchor only
            slot._selected_triggers = new Set();
            if (typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
                slot._selected_triggers.add(slot.primary_anchor.trim());
            }
            slot.selected_triggers = Array.from(slot._selected_triggers);
        }
    }
}

export function serializeLoraBusSlot(slot, applyMaster, masterStr, defaultClassification = null) {
    const cleanStem = slot.name.split(/[/\\]/).pop().replace(/\.[^/.]+$/, "");
    const rawTriggers = Array.isArray(slot.structured_triggers) ? slot.structured_triggers : [];
    const authorTags = rawTriggers
        .filter(t => typeof t === "object" && t && t.is_author && t.tag)
        .map(t => String(t.tag).trim())
        .filter(Boolean);
    const allTags = extractSlotAllTriggers(slot);

    const modelW = Number(slot.model_weight !== undefined ? slot.model_weight : (slot.str !== undefined ? slot.str : 1.0));
    const clipW = Number(slot.clip_weight !== undefined ? slot.clip_weight : (slot.clip !== undefined ? slot.clip : 1.0));
    const effectiveM = applyMaster ? modelW * masterStr : modelW;
    const effectiveC = applyMaster ? clipW * masterStr : clipW;
    const fallbackClass = defaultClassification || (applyMaster ? "Style/Aesthetic" : "Subject/Character");
    const effectiveClassification = slot.classification || fallbackClass;
    const isChar = effectiveClassification === "Subject/Character";
    const phys = isChar
        ? normalizeSlotPhysicalDescriptors(Object.assign({}, slot, { classification: effectiveClassification }))
        : { core: [], secondary: [], all: [] };
    const statureTier = isChar ? (slot.stature_tier || inferStatureTierFromTags(phys.all)) : "standard";

    let serializedSelected;
    if (slot._selected_triggers instanceof Set) {
        serializedSelected = Array.from(slot._selected_triggers);
    } else if (Array.isArray(slot._selected_triggers)) {
        serializedSelected = [...slot._selected_triggers];
    } else if (Array.isArray(slot.selected_triggers)) {
        serializedSelected = [...slot.selected_triggers];
    } else if (defaultClassification === "Detail/Concept" && typeof slot.primary_anchor === "string" && slot.primary_anchor.trim()) {
        serializedSelected = [slot.primary_anchor.trim()];
    } else {
        serializedSelected = [];
    }

    return {
        id: slot.id,
        name: cleanStem,
        file: slot.name,
        hash: slot.hash || null,
        enabled: slot.enabled !== false,
        model_weight: effectiveM,
        clip_weight: effectiveC,
        manual_weight: Boolean(slot._manualWeight || slot.manual_weight),
        has_saved_weight_override: Boolean(slot._hasSavedWeightOverride || slot.has_saved_weight_override),
        weight_locked: Boolean(slot.weight_locked),
        user_locked: Boolean(slot.user_locked),
        lock_weight: Boolean(slot.lock_weight),
        cap_override: Boolean(slot.cap_override),
        primary_anchor: slot.primary_anchor || null,
        physical_descriptors: phys,
        core_physical_triggers: phys.core,
        secondary_physical_triggers: phys.secondary,
        stature_tier: statureTier,
        author_triggers: authorTags.length > 0 ? authorTags : [slot.primary_anchor].filter(Boolean),
        all_triggers: allTags,
        selected_triggers: serializedSelected,
        classification: effectiveClassification,
        _manualClassification: Boolean(slot._manualClassification || slot.manual_classification),
        manual_classification: Boolean(slot._manualClassification || slot.manual_classification),
        provenance: slot.provenance || { gender: "unknown", cast: null, is_multi: false },
        context_buckets: slot.context_buckets || { attire: [], scene: [], optics: [] }
    };
}


function _deepCloneJsonSafe(value) {
    if (value === null || value === undefined) return value;
    try {
        return JSON.parse(JSON.stringify(value));
    } catch (_) {
        if (Array.isArray(value)) return value.map(_deepCloneJsonSafe);
        if (typeof value === "object") {
            const copy = {};
            for (const [k, v] of Object.entries(value)) {
                if (v instanceof Set) copy[k] = Array.from(v);
                else if (typeof v !== "function") copy[k] = _deepCloneJsonSafe(v);
            }
            return copy;
        }
        return value;
    }
}

export function cloneLoraSlotSnapshot(slot) {
    if (!slot || typeof slot !== "object") return null;
    let selectedTriggers = [];
    if (slot._selected_triggers instanceof Set) {
        selectedTriggers = Array.from(slot._selected_triggers);
    } else if (Array.isArray(slot._selected_triggers)) {
        selectedTriggers = [...slot._selected_triggers];
    } else if (Array.isArray(slot.selected_triggers)) {
        selectedTriggers = [...slot.selected_triggers];
    }

    const strengthModel = Number(slot.str !== undefined ? slot.str : (slot.model_weight !== undefined ? slot.model_weight : 1.0));
    const strengthClip = Number(slot.clip !== undefined ? slot.clip : (slot.clip_weight !== undefined ? slot.clip_weight : 1.0));
    const allTriggers = extractSlotAllTriggers(slot);
    const resolvedVariant = slot.variant_badge ? _deepCloneJsonSafe(slot.variant_badge) : resolveModelVariantBadge("", slot);

    const snapshot = {};
    for (const [k, v] of Object.entries(slot)) {
        if (k === "_selected_triggers" || typeof v === "function") continue;
        snapshot[k] = _deepCloneJsonSafe(v);
    }

    snapshot.name = slot.name || "None";
    snapshot.enabled = slot.enabled !== false;
    snapshot.str = strengthModel;
    snapshot.clip = strengthClip;
    snapshot.model_weight = strengthModel;
    snapshot.clip_weight = strengthClip;
    snapshot.strength_model = strengthModel;
    snapshot.strength_clip = strengthClip;
    snapshot.selected_triggers = [...selectedTriggers];
    snapshot.all_triggers = [...allTriggers];
    snapshot.triggers = Array.isArray(slot.triggers) && slot.triggers.length > 0 ? _deepCloneJsonSafe(slot.triggers) : [...allTriggers];
    snapshot.trigger_words = [...allTriggers];
    snapshot.base_model = slot.base_model || "Unknown";
    snapshot.arch = slot.base_model || "Unknown";
    snapshot.variant_badge = resolvedVariant ? _deepCloneJsonSafe(resolvedVariant) : null;
    snapshot.variant = snapshot.variant_badge;
    snapshot.civitai_meta = {
        civitai_id: slot.civitai_id || null,
        civitai_version_id: slot.civitai_version_id || null,
        hash: slot.hash || null,
        metadata_tier: slot.metadata_tier || "None",
        hero_preview_url: slot.hero_preview_url || null,
        carousel_previews: Array.isArray(slot.carousel_previews) ? _deepCloneJsonSafe(slot.carousel_previews) : [],
        raw_json: slot.raw_json ? _deepCloneJsonSafe(slot.raw_json) : null
    };

    return _deepCloneJsonSafe(snapshot);
}



export function hydrateDroppedLoraSlot(slotData, targetStackType = "global", mintIdFn = null) {
    const raw = _deepCloneJsonSafe(slotData || {});
    const defaultClass = targetStackType === "regional"
        ? "Subject/Character"
        : (targetStackType === "detailer" ? "Detail/Concept" : "Style/Aesthetic");

    const modelW = Number(
        raw.str !== undefined ? raw.str
            : (raw.model_weight !== undefined ? raw.model_weight
                : (raw.strength_model !== undefined ? raw.strength_model : 1.0))
    );
    const clipW = Number(
        raw.clip !== undefined ? raw.clip
            : (raw.clip_weight !== undefined ? raw.clip_weight
                : (raw.strength_clip !== undefined ? raw.strength_clip : 1.0))
    );

    const safeModelW = Number.isFinite(modelW) ? modelW : 1.0;
    const safeClipW = Number.isFinite(clipW) ? clipW : 1.0;
    const civMeta = (raw.civitai_meta && typeof raw.civitai_meta === "object") ? raw.civitai_meta : {};
    const isManualClass = Boolean(raw._manualClassification || raw.manual_classification);
    const isSyncedClass = Boolean(raw._classificationSynced);
    const effectiveClassification = (isManualClass || isSyncedClass) && raw.classification
        ? raw.classification
        : defaultClass;

    const initialSelected = Array.isArray(raw.selected_triggers) ? [...raw.selected_triggers] : [];
    const rawAllTriggers = Array.isArray(raw.all_triggers) && raw.all_triggers.length > 0
        ? [...raw.all_triggers]
        : (Array.isArray(raw.trigger_words) && raw.trigger_words.length > 0
            ? [...raw.trigger_words]
            : (Array.isArray(raw.triggers) ? [...raw.triggers] : []));

    const newSlot = {
        id: typeof mintIdFn === "function"
            ? mintIdFn(targetStackType)
            : `slot_${targetStackType}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        name: raw.name || "None",
        enabled: raw.enabled !== false,
        str: safeModelW,
        clip: safeClipW,
        model_weight: safeModelW,
        clip_weight: safeClipW,
        classification: effectiveClassification,
        _manualClassification: isManualClass,
        manual_classification: isManualClass,
        _classificationSynced: isSyncedClass,
        primary_anchor: raw.primary_anchor || null,
        all_triggers: rawAllTriggers,
        author_triggers: Array.isArray(raw.author_triggers) ? [...raw.author_triggers] : [],
        triggers: Array.isArray(raw.triggers) ? [...raw.triggers] : [...rawAllTriggers],
        physical_descriptors: (raw.physical_descriptors && typeof raw.physical_descriptors === "object")
            ? {
                core: Array.isArray(raw.physical_descriptors.core) ? [...raw.physical_descriptors.core] : [],
                secondary: Array.isArray(raw.physical_descriptors.secondary) ? [...raw.physical_descriptors.secondary] : [],
                all: Array.isArray(raw.physical_descriptors.all) ? [...raw.physical_descriptors.all] : []
            }
            : { core: [], secondary: [], all: [] },
        stature_tier: raw.stature_tier || "standard",
        base_model: raw.base_model || raw.arch || "Unknown",
        variant_badge: raw.variant_badge || raw.variant || null,
        structured_triggers: Array.isArray(raw.structured_triggers) ? raw.structured_triggers : [],
        raw_triggers: Array.isArray(raw.raw_triggers) ? raw.raw_triggers : [],
        selected_triggers: initialSelected,
        _selected_triggers: initialSelected.length > 0 ? new Set(initialSelected) : null,
        provenance: (raw.provenance && typeof raw.provenance === "object")
            ? Object.assign({ gender: "unknown", cast: null, is_multi: false }, raw.provenance)
            : { gender: "unknown", cast: null, is_multi: false },
        context_buckets: (raw.context_buckets && typeof raw.context_buckets === "object")
            ? {
                attire: Array.isArray(raw.context_buckets.attire) ? [...raw.context_buckets.attire] : [],
                scene: Array.isArray(raw.context_buckets.scene) ? [...raw.context_buckets.scene] : [],
                optics: Array.isArray(raw.context_buckets.optics) ? [...raw.context_buckets.optics] : []
            }
            : { attire: [], scene: [], optics: [] },
        metadata_tier: raw.metadata_tier || civMeta.metadata_tier || "Pending",
        hero_preview_url: raw.hero_preview_url || civMeta.hero_preview_url || null,
        carousel_previews: Array.isArray(raw.carousel_previews)
            ? raw.carousel_previews
            : (Array.isArray(civMeta.carousel_previews) ? civMeta.carousel_previews : []),
        civitai_id: raw.civitai_id || civMeta.civitai_id || null,
        civitai_version_id: raw.civitai_version_id || civMeta.civitai_version_id || null,
        hash: raw.hash || civMeta.hash || null,
        raw_json: raw.raw_json || civMeta.raw_json || null
    };

    ["v2a", "aud", "a2v", "oth"].forEach(k => {
        if (raw[k] !== undefined && Number.isFinite(Number(raw[k]))) {
            newSlot[k] = Number(raw[k]);
        }
    });

    newSlot.all_triggers = extractSlotAllTriggers(newSlot);
    if (!newSlot.variant_badge && newSlot.name && newSlot.name !== "None") {
        newSlot.variant_badge = resolveModelVariantBadge("", newSlot);
    }
    if (isCharacterLoraSlot(newSlot)) {
        normalizeSlotPhysicalDescriptors(newSlot);
    }
    if (targetStackType === "detailer") {
        if (!newSlot._selected_triggers || newSlot._selected_triggers.size === 0) {
            seedStackSlotTriggers(newSlot, "detailer");
        }
        normalizeDetailerSlotTriggers(newSlot);
    } else if (targetStackType === "regional" || targetStackType === "global") {
        if (!newSlot._selected_triggers || newSlot._selected_triggers.size === 0) {
            seedStackSlotTriggers(newSlot, targetStackType);
        }
    }

    return newSlot;
}

export function resetLoraSlotToEmpty(slot, stackType = "global", mintIdFn = null) {
    if (!slot || typeof slot !== "object") return;
    resetSlotMetadataAndTriggers(slot, stackType);
    slot.name = "None";
    slot.enabled = true;
    slot.str = 1.0;
    slot.clip = 1.0;
    slot.model_weight = 1.0;
    slot.clip_weight = 1.0;
    ["v2a", "aud", "a2v", "oth"].forEach(k => {
        if (slot[k] !== undefined) slot[k] = 1.0;
    });
    slot.id = typeof mintIdFn === "function"
        ? mintIdFn(stackType)
        : `slot_${stackType}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
}

export async function rehydrateSlotMetadataIfNeeded(slot, targetStackType = "global", provider = "civitai") {
    if (!slot || !slot.name || slot.name === "None") return false;
    const needsFetch = !slot.base_model
        || slot.base_model === "Unknown"
        || !slot.variant_badge
        || slot.metadata_tier === "Pending"
        || (!Array.isArray(slot.structured_triggers) || slot.structured_triggers.length === 0);
    if (!needsFetch) return false;

    const expectedId = slot.id;
    const expectedName = slot.name;
    const preservedSelected = slot._selected_triggers instanceof Set
        ? Array.from(slot._selected_triggers)
        : (Array.isArray(slot.selected_triggers) ? [...slot.selected_triggers] : []);

    const meta = await fetchLoraMetadata(slot.name, false, provider);
    if (!meta || slot.id !== expectedId || slot.name !== expectedName) return false;

    applyLoraMetadataToSlot(slot, meta, "Local Disk");
    if (preservedSelected.length > 0) {
        slot._selected_triggers = new Set(preservedSelected);
        slot.selected_triggers = [...preservedSelected];
    } else {
        seedStackSlotTriggers(slot, targetStackType);
    }
    return true;
}
