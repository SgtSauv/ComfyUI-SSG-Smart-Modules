// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_lora_classifier.js
// Status: Architecture-Aware LoRA Folder Classifier, Searchable Folder Popup, Category Badges & Upstream Wire/Peer Visibility Helpers
// ==========================================================================

import { app } from "../../../../scripts/app.js";
import { AW_BLUE, sniffUpstreamModel } from "../ssg_module_ui.js";
import { ensureTreeExplorerStyles, renderTreePreviewPane } from "./ssg_tree_explorer.js";
import {
    fetchLoraMetadata,
    closeQuickHud
} from "./ssg_lora_inspector.js";
import {
    SSGBusEngine,
    getTaxonomySpec,
    getSocketNodeForChannel,
    SSG_TAXONOMY_CACHE,
    sniffModelArchitecture,
    getActiveRouterModelInputs,
    resolveModelVariantBadge,
    createVariantBadgeElement
} from "../ssg_bus.js";

let _loraVariantMapPromise = null;

export async function hydrateLoraVariantMap(forceRefresh = false) {
    if (typeof window === "undefined") return {};
    window.SSG_LoraVariantMap = window.SSG_LoraVariantMap || {};
    if (!forceRefresh && Object.keys(window.SSG_LoraVariantMap).length > 0) {
        return window.SSG_LoraVariantMap;
    }
    if (!forceRefresh && _loraVariantMapPromise) {
        return _loraVariantMapPromise;
    }
    _loraVariantMapPromise = (async () => {
        try {
            const url = forceRefresh ? "/ssg/lora/variant_map?refresh=1" : "/ssg/lora/variant_map";
            const res = await fetch(url);
            if (res.ok) {
                const data = await res.json();
                if (data && typeof data === "object" && !data.error) {
                    const normalized = {};
                    for (const [k, v] of Object.entries(data)) {
                        if (!k || !v || typeof v !== "object") continue;
                        const normK = String(k).replace(/\\/g, "/").trim();
                        normalized[normK] = v;
                        if (normK !== k) normalized[k] = v;
                    }
                    window.SSG_LoraVariantMap = normalized;
                    return window.SSG_LoraVariantMap;
                }
            }
        } catch (err) {
            console.warn("[SSG LoRA Classifier] Failed hydrating /ssg/lora/variant_map:", err);
        } finally {
            _loraVariantMapPromise = null;
        }
        return window.SSG_LoraVariantMap || {};
    })();
    return _loraVariantMapPromise;
}

export function inferFamilyFromDirectoryPath(normalizedPath) {
    if (!normalizedPath) return null;
    const parts = normalizedPath.replace(/\\/g, "/").split("/");
    const dirSegments = parts.slice(0, -1).map(s => s.toLowerCase().trim());
    const dirPathLower = dirSegments.join("/");
    const hasFlux3InPath = dirPathLower.includes("flux3") || dirPathLower.includes("flux.3") || dirPathLower.includes("flux-3") || dirPathLower.includes("flux_3");

    for (let i = dirSegments.length - 1; i >= 0; i--) {
        const seg = dirSegments[i];
        if (!seg) continue;
        if (seg.includes("wan")) return "wan";
        if (seg.includes("hunyuan_video") || seg.includes("hunyuanvideo") || (seg.includes("hunyuan") && seg.includes("video"))) return "hunyuan_video";
        if (seg.includes("ltx")) return "ltxv";
        if (seg.includes("minimax") || seg.includes("hailuo")) return "minimax_h3";
        if (seg.includes("kandinsky") && seg.includes("6")) return "kandinsky6";
        if (seg.includes("kandinsky") && seg.includes("5")) return "kandinsky5";
        if (seg.includes("cogvideo")) return "cogvideox";
        if (seg.includes("mochi")) return "mochi";
        if (seg.includes("cosmos")) return "cosmos";
        if (seg.includes("animatediff")) return "animatediff";
        if (seg.includes("moss")) return "moss_image";
        if (seg.includes("hunyuan")) return "hunyuan_dit";
        if (seg.includes("sana")) return "sana";
        if (seg.includes("z_image") || seg.includes("z-image") || seg.includes("zimage")) return "z_image";
        if (seg.includes("qwen_image") || seg.includes("qwen-image") || seg.includes("qwen2.1") || seg.includes("qwen_2.1")) return "qwen_image";
        if (seg.includes("ernie")) return "ernie_image";
        if (seg.includes("ideogram")) return "ideogram4";
        if (seg.includes("newbie")) return "newbie_image";
        if (seg.includes("anima") && !seg.includes("animatediff") && !seg.includes("animagine") && !seg.includes("animal") && !seg.includes("animation")) return "anima";
        if (seg.includes("chroma")) return "chroma";
        if (seg.includes("krea")) return "krea2";
        if (seg.includes("flux3") || seg.includes("flux.3") || seg.includes("flux-3") || seg.includes("flux_3")) return "flux3_klein";
        if (seg.includes("flux2") || seg.includes("flux.2") || seg.includes("flux-2") || seg.includes("flux_2")) {
            if (seg.includes("klein") || dirPathLower.includes("klein")) return "flux2_klein";
            return "flux2";
        }
        if (seg.includes("klein")) {
            return hasFlux3InPath ? "flux3_klein" : "flux2_klein";
        }
        if (seg.includes("flux")) return "flux";
        if (seg.includes("sd3") || seg.includes("sd_3")) return "sd3";
        if (seg.includes("illustrious") || seg.includes("noob")) return "illustrious";
        if (seg.includes("pony") || seg.includes("pdxl") || seg.includes("autism")) return "pony";
        if (seg.includes("sdxl")) return "sdxl";
        if (seg.includes("lumina")) return "lumina2";
        if (seg.includes("pixart")) return "pixart";
        if (seg.includes("auraflow")) return "auraflow";
        if (seg.includes("kolors")) return "kolors";
        if (seg.includes("sd15") || seg.includes("sd1.5") || seg.includes("v1-5") || seg === "1.5") return "sd15";
        if (seg.includes("sd2") || seg.includes("sd2.1")) return "sd2";
    }
    return null;
}

export function resolveLoraKeyForArch(activeArch) {
    const clean = (activeArch || "").toLowerCase().trim();
    if (!clean || clean === "unfiltered") return clean || "sdxl";

    const cachedSpec = SSG_TAXONOMY_CACHE[clean];
    if (cachedSpec && (cachedSpec.target_lora_key || cachedSpec.lora_key)) {
        return String(cachedSpec.target_lora_key || cachedSpec.lora_key).toLowerCase().trim();
    }

    // Fallback mapping when /ssg/matrix has not finished hydrating yet
    if (clean.startsWith("flux3")) return "flux3_klein";
    if (clean.startsWith("flux2_klein") || (clean.startsWith("flux2") && clean.includes("klein"))) return "flux2_klein";
    if (clean.startsWith("flux2")) return "flux2";
    if (clean.includes("chroma")) return "chroma";
    if (clean.startsWith("flux")) return "flux";
    if (clean.startsWith("krea")) return "krea2";
    if (clean.startsWith("illustrious")) return "illustrious";
    if (clean.startsWith("pony")) return "pony";
    if (clean.startsWith("sd3")) return "sd3";
    if (clean.startsWith("z_image")) return "z_image";
    if (clean.startsWith("qwen_image")) return "qwen_image";
    if (clean.startsWith("ernie")) return "ernie_image";
    if (clean.startsWith("moss")) return "moss_image";
    if (clean.startsWith("hunyuan_video")) return "hunyuan_video";
    if (clean.startsWith("hunyuan")) return "hunyuan_dit";
    if (clean.startsWith("ltx")) return "ltxv";
    if (clean.startsWith("wan")) return "wan";
    if (clean.startsWith("animatediff")) return "animatediff";
    if (clean.startsWith("anima")) return "anima";
    if (clean.startsWith("cosmos")) return "cosmos";
    if (clean.startsWith("kandinsky_6")) return "kandinsky6";
    if (clean.startsWith("kandinsky_5")) return "kandinsky5";
    if (clean.startsWith("sdxl")) return "sdxl";
    if (clean.startsWith("sd15")) return "sd15";
    if (clean.startsWith("sd2")) return "sd2";
    return clean;
}

export function classifyFolderTier(folderOrFileName, activeArch, slotBaseModel = null) {
    const activeArchLower = (activeArch || "").toLowerCase().trim();
    if (activeArchLower === "unfiltered") {
        return "direct";
    }
    const normalized = (folderOrFileName || "").replace(/\\/g, "/").trim();
    const loraKey = resolveLoraKeyForArch(activeArchLower);

    const folderFamily = inferFamilyFromDirectoryPath(normalized);
    if (folderFamily) {
        if (folderFamily === loraKey) {
            return "direct";
        }
        // Chroma shares target_lora_key="flux" in ssg_model_matrix
        if ((loraKey === "flux" && folderFamily === "chroma") || (loraKey === "chroma" && folderFamily === "flux")) {
            return (activeArchLower.includes("chroma") && folderFamily === "chroma") ? "direct" : "compatible";
        }
        if (loraKey === "flux2_klein" && folderFamily === "flux2") {
            return "compatible";
        }
        if (loraKey === "sdxl" && folderFamily === "sdxl") {
            return "direct";
        }
        return "incompatible";
    }

    const cleanMeta = (slotBaseModel || "").toLowerCase().trim();
    const parts = normalized.split("/");
    const fileName = (parts[parts.length - 1] || "").toLowerCase().trim();

    const matchesQuery = (...terms) => {
        return terms.some(t => cleanMeta.includes(t) || fileName.includes(t));
    };

    if (loraKey === "sana") {
        if (matchesQuery("sana", "dc-ae", "dcae")) return "direct";
        return "incompatible";
    }
    if (loraKey === "z_image") {
        if (matchesQuery("z_image", "z-image", "zimage")) return "direct";
        return "incompatible";
    }
    if (loraKey === "qwen_image") {
        if (matchesQuery("qwen", "qwen_image", "qwen2.1")) return "direct";
        return "incompatible";
    }
    if (loraKey === "ernie_image") {
        if (matchesQuery("ernie")) return "direct";
        return "incompatible";
    }
    if (loraKey === "ideogram4") {
        if (matchesQuery("ideogram")) return "direct";
        return "incompatible";
    }
    if (loraKey === "newbie_image") {
        if (matchesQuery("newbie")) return "direct";
        return "incompatible";
    }
    if (loraKey === "anima") {
        if (matchesQuery("animatediff", "animagine")) return "incompatible";
        if (matchesQuery("anima")) return "direct";
        return "incompatible";
    }
    if (loraKey === "chroma") {
        if (matchesQuery("chroma")) return "direct";
        if (matchesQuery("flux")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "illustrious") {
        if (matchesQuery("illustrious", "illust", "il_")) return "direct";
        if (matchesQuery("noob", "danbooru", "animagine", "booru")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "pony") {
        if (matchesQuery("pony", "pdxl")) return "direct";
        if (matchesQuery("autism")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "flux3_klein") {
        if (matchesQuery("flux3", "flux.3", "flux-3", "flux_3")) return "direct";
        return "incompatible";
    }
    if (loraKey === "flux2_klein") {
        if (matchesQuery("flux3", "flux.3", "flux-3", "flux_3")) return "incompatible";
        if (matchesQuery("klein")) return "direct";
        if (matchesQuery("flux2", "flux.2", "flux-2", "flux_2")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "flux2") {
        if (matchesQuery("klein", "flux3", "flux.3", "flux-3", "flux_3")) return "incompatible";
        if (matchesQuery("flux2", "flux.2", "flux-2", "flux_2")) return "direct";
        return "incompatible";
    }
    if (loraKey === "flux") {
        if (matchesQuery("flux3", "flux.3", "flux-3", "flux_3", "flux2", "flux.2", "flux-2", "flux_2", "klein")) return "incompatible";
        if (matchesQuery("flux")) return "direct";
        if (matchesQuery("chroma")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "krea2") {
        if (matchesQuery("krea", "krea2")) return "direct";
        return "incompatible";
    }
    if (loraKey === "sd3") {
        if (matchesQuery("sd3", "sd_3")) return "direct";
        return "incompatible";
    }
    if (loraKey === "lumina2") {
        if (matchesQuery("lumina")) return "direct";
        return "incompatible";
    }
    if (loraKey === "pixart") {
        if (matchesQuery("pixart")) return "direct";
        return "incompatible";
    }
    if (loraKey === "auraflow") {
        if (matchesQuery("auraflow")) return "direct";
        return "incompatible";
    }
    if (loraKey === "kolors") {
        if (matchesQuery("kolors", "chatglm")) return "direct";
        return "incompatible";
    }
    if (loraKey === "sd15") {
        if (matchesQuery("1.5", "v1-5", "sd15")) return "direct";
        if (matchesQuery("standard")) return "compatible";
        return "incompatible";
    }
    if (loraKey === "sd2") {
        if (matchesQuery("sd2", "2.1", "768-v")) return "direct";
        return "incompatible";
    }
    if (loraKey === "ltxv") {
        if (matchesQuery("ltx")) return "direct";
        return "incompatible";
    }
    if (loraKey === "wan") {
        if (matchesQuery("wan", "skyreels")) return "direct";
        return "incompatible";
    }
    if (loraKey === "hunyuan_video") {
        if (matchesQuery("hunyuan")) return "direct";
        return "incompatible";
    }
    if (loraKey === "minimax_h3") {
        if (matchesQuery("minimax", "hailuo", "h3")) return "direct";
        return "incompatible";
    }
    if (loraKey === "kandinsky5" || loraKey === "kandinsky6") {
        if (matchesQuery("kandinsky")) return "direct";
        return "incompatible";
    }
    if (loraKey === "cogvideox") {
        if (matchesQuery("cogvideo")) return "direct";
        return "incompatible";
    }
    if (loraKey === "mochi") {
        if (matchesQuery("mochi")) return "direct";
        return "incompatible";
    }
    if (loraKey === "cosmos") {
        if (matchesQuery("cosmos")) return "direct";
        return "incompatible";
    }
    if (loraKey === "animatediff") {
        if (matchesQuery("animatediff")) return "direct";
        return "incompatible";
    }
    if (loraKey === "moss_image") {
        if (matchesQuery("moss")) return "direct";
        return "incompatible";
    }
    if (loraKey === "hunyuan_dit") {
        if (matchesQuery("hunyuan")) return "direct";
        return "incompatible";
    }
    if (loraKey === "sdxl") {
        if (matchesQuery("sdxl", "turbo", "lightning")) return "direct";
        if (matchesQuery("illustrious", "pony", "flux", "krea", "sana", "z_image", "qwen")) {
            return "incompatible";
        }
        return "compatible";
    }
    return "incompatible";
}

let activeSearchableMenu = null;

export function closeSearchableMenu() {
    closeQuickHud();
    if (activeSearchableMenu) {
        if (activeSearchableMenu.keyHandler) {
            window.removeEventListener("keydown", activeSearchableMenu.keyHandler, true);
        }
        if (activeSearchableMenu.backdrop?.parentNode) {
            activeSearchableMenu.backdrop.parentNode.removeChild(activeSearchableMenu.backdrop);
        }
        activeSearchableMenu = null;
    }
}

function _lookupLoraVariantEntry(fullPath, fileName) {
    const vMap = (typeof window !== "undefined" && window.SSG_LoraVariantMap) ? window.SSG_LoraVariantMap : {};
    const normFull = String(fullPath || "").replace(/\\/g, "/").trim();
    return vMap[normFull] || vMap[fullPath] || vMap[fileName] || null;
}

function _resolveLoraRowVariantBadge(f, activeArch) {
    const normFull = String(f.fullPath || "").replace(/\\/g, "/").trim();
    const metaCache = (typeof window !== "undefined" && window.SSG_LoraMetaCache) ? window.SSG_LoraMetaCache : {};
    const cachedMeta = metaCache[f.fullPath] || metaCache[normFull] || metaCache[f.name] || null;
    const preEntry = _lookupLoraVariantEntry(normFull, f.name);
    const folderFamily = inferFamilyFromDirectoryPath(normFull);
    const variantFamilyHint = folderFamily || (String(activeArch || "").toLowerCase() !== "unfiltered" ? activeArch : "");
    const probeObj = Object.assign({}, preEntry || {}, cachedMeta || {}, { name: f.name, path: normFull });
    return resolveModelVariantBadge(variantFamilyHint, probeObj);
}

function _normalizeLoraPreviewMeta(fileObj, meta, activeArch) {
    const normFull = String(fileObj?.normPath || fileObj?.fullPath || "").replace(/\\/g, "/").trim();
    const fileName = fileObj?.name || normFull.split("/").pop() || normFull;
    const preEntry = _lookupLoraVariantEntry(normFull, fileName);
    const cleanArchVal = (v) => {
        const s = String(v || "").replace(/[\[\]]/g, "").trim();
        return (!s || s.toLowerCase() === "unknown") ? "" : s;
    };
    const folderFam = inferFamilyFromDirectoryPath(normFull);
    const famHint = folderFam || (String(activeArch || "").toLowerCase() !== "unfiltered" ? activeArch : "");
    const spec = famHint ? getTaxonomySpec(famHint) : null;
    const fallbackArch = cleanArchVal(spec?.display_name || famHint);
    const trigList = Array.isArray(meta?.structured_triggers) && meta.structured_triggers.length > 0
        ? meta.structured_triggers
        : (Array.isArray(meta?.raw_triggers) && meta.raw_triggers.length > 0
            ? meta.raw_triggers
            : (Array.isArray(meta?.triggers) ? meta.triggers : []));
    const resolvedBase = cleanArchVal(meta?.base_model) || cleanArchVal(preEntry?.base_model) || cleanArchVal(meta?.arch_label) || fallbackArch;
    const resolvedArch = cleanArchVal(meta?.arch_label) || resolvedBase;
    const recStrength = typeof meta?.recommended_strength === "number"
        ? meta.recommended_strength
        : (typeof meta?.recommended_weight === "number" ? meta.recommended_weight : null);
    return {
        display_name: meta?.model_name || meta?.display_name || fileName.replace(/\.[^/.]+$/, ""),
        hero_preview_url: meta?.hero_preview_url || meta?.carousel_previews?.[0]?.url || null,
        base_model: resolvedBase,
        arch_label: resolvedArch,
        recommended_strength: recStrength,
        file_size_bytes: Number(meta?.file_size_bytes || 0),
        hash: meta?.hash || meta?.sha256 || "",
        triggers: trigList,
        description: meta?.description || meta?.usage_tips || "",
        has_civitai: Boolean(meta?.civitai_id || meta?.hero_preview_url || (meta?.carousel_previews && meta.carousel_previews.length) || meta?.hash)
    };
}

export function openSearchableLoraMenu(clickEvent, fileList, activeArch, onSelectFile, options = {}) {
    closeSearchableMenu();
    ensureTreeExplorerStyles();

    const opts = (options && typeof options === "object") ? options : {};
    const hostNode = opts.hostNode || null;
    const provider = hostNode?.loraCore?.state?.civitai_provider || "civitai";
    const rawCurrentPath = typeof opts.currentLoraPath === "string" ? opts.currentLoraPath.trim() : "";
    const currentPathNorm = (rawCurrentPath && rawCurrentPath !== "None") ? rawCurrentPath.replace(/\\/g, "/") : "";

    const directTree = {};
    const compatibleTree = {};
    const incompatibleTree = {};
    const fileObjByNorm = new Map();

    function insertPath(tree, parts, fullPath) {
        let curr = tree;
        for (let i = 0; i < parts.length - 1; i++) {
            const part = parts[i];
            curr[part] = curr[part] || {};
            curr = curr[part];
        }
        curr._files = curr._files || [];
        const fileObj = {
            name: parts[parts.length - 1],
            fullPath: fullPath,
            normPath: parts.join("/")
        };
        curr._files.push(fileObj);
        fileObjByNorm.set(fileObj.normPath, fileObj);
    }

    let activeTierKey = null;
    const activeAncestorFolders = new Set();

    fileList.forEach(rawPath => {
        if (!rawPath || rawPath === "None") return;
        const normalized = rawPath.replace(/\\/g, "/");
        const parts = normalized.split("/");
        const preEntry = _lookupLoraVariantEntry(normalized, parts[parts.length - 1]);
        const tier = classifyFolderTier(normalized, activeArch, preEntry?.base_model || null);

        if (currentPathNorm && normalized === currentPathNorm) {
            activeTierKey = tier;
            let acc = "";
            for (let i = 0; i < parts.length - 1; i++) {
                acc += `${parts[i]}/`;
                activeAncestorFolders.add(`${tier}:${acc}`);
            }
        }

        if (tier === "direct") {
            insertPath(directTree, parts, rawPath);
        } else if (tier === "compatible") {
            insertPath(compatibleTree, parts, rawPath);
        } else {
            insertPath(incompatibleTree, parts, rawPath);
        }
    });

    const backdrop = document.createElement("div");
    backdrop.className = "ssg-tree-explorer-modal";

    const box = document.createElement("div");
    box.className = "ssg-tree-explorer-box ssg-tree-has-preview";

    const header = document.createElement("div");
    header.className = "ssg-tree-header";
    const archTagLabel = formatArchBadgeLabel(activeArch);
    const titleEl = document.createElement("div");
    titleEl.className = "ssg-tree-title";
    titleEl.innerHTML = `<span>Select LoRA</span><span class="ssg-tree-title-tag">${archTagLabel}</span>`;

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "ssg-tree-close-btn";
    closeBtn.innerHTML = "&times;";
    closeBtn.addEventListener("click", () => closeSearchableMenu());
    header.appendChild(titleEl);
    header.appendChild(closeBtn);
    box.appendChild(header);

    const searchBar = document.createElement("div");
    searchBar.className = "ssg-tree-search-bar";

    const scopeStrip = document.createElement("div");
    scopeStrip.className = "ssg-tree-scope-strip";
    searchBar.appendChild(scopeStrip);

    const searchInput = document.createElement("input");
    searchInput.type = "text";
    searchInput.className = "ssg-tree-search-input";
    searchInput.placeholder = "🔍 Search downward across LoRAs and folders...";
    searchBar.appendChild(searchInput);
    box.appendChild(searchBar);

    const viewport = document.createElement("div");
    viewport.className = "ssg-tree-viewport";

    const splitBody = document.createElement("div");
    splitBody.className = "ssg-tree-body-split";
    const previewPane = document.createElement("div");
    previewPane.className = "ssg-tree-preview-pane";
    splitBody.appendChild(viewport);
    splitBody.appendChild(previewPane);
    box.appendChild(splitBody);

    const initialStagedFile = currentPathNorm ? (fileObjByNorm.get(currentPathNorm) || {
        name: currentPathNorm.split("/").pop() || currentPathNorm,
        fullPath: rawCurrentPath,
        normPath: currentPathNorm
    }) : null;
    let stagedFileObj = initialStagedFile;
    let activePreviewNorm = "";
    let previewReqToken = 0;
    const rowElMap = new Map();

    const footer = document.createElement("div");
    footer.className = "ssg-tree-footer";

    const footerSelectionEl = document.createElement("div");
    footerSelectionEl.className = "ssg-tree-footer-selection";
    footerSelectionEl.textContent = stagedFileObj ? stagedFileObj.normPath : "No file selected";
    footerSelectionEl.title = stagedFileObj ? stagedFileObj.normPath : "";
    if (stagedFileObj) footerSelectionEl.classList.add("has-value");

    const footerActions = document.createElement("div");
    footerActions.className = "ssg-tree-footer-actions";

    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "ssg-tree-btn-cancel";
    cancelBtn.textContent = "Cancel";
    cancelBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        closeSearchableMenu();
    });

    const okBtn = document.createElement("button");
    okBtn.type = "button";
    okBtn.className = "ssg-tree-btn-ok";
    okBtn.textContent = "OK / Select";
    okBtn.disabled = !stagedFileObj;
    okBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        commitStagedLora();
    });

    footerActions.append(cancelBtn, okBtn);
    footer.append(footerSelectionEl, footerActions);
    box.appendChild(footer);

    backdrop.appendChild(box);
    document.body.appendChild(backdrop);

    function commitStagedLora() {
        if (!stagedFileObj?.fullPath) return;
        const chosen = stagedFileObj.fullPath;
        closeSearchableMenu();
        onSelectFile(chosen);
    }

    function syncStagedRowsAndFooter() {
        const stagedNorm = stagedFileObj?.normPath || "";
        rowElMap.forEach((rowEl, normKey) => {
            const isStaged = Boolean(stagedNorm && normKey === stagedNorm);
            rowEl.classList.toggle("ssg-tree-staged-row", isStaged);
            rowEl.classList.toggle("ssg-tree-active-row", isStaged);
        });
        footerSelectionEl.textContent = stagedNorm ? stagedNorm : "No file selected";
        footerSelectionEl.title = stagedNorm || "";
        footerSelectionEl.classList.toggle("has-value", Boolean(stagedNorm));
        okBtn.disabled = !stagedFileObj;
    }

    function updateLoraPreviewPane(fileObj, force = false) {
        if (!fileObj?.normPath) {
            activePreviewNorm = "";
            renderTreePreviewPane(previewPane, "", "", null, null, null);
            return;
        }
        if (!force && activePreviewNorm === fileObj.normPath) return;
        activePreviewNorm = fileObj.normPath;
        const token = ++previewReqToken;
        const variantCheck = () => _resolveLoraRowVariantBadge(fileObj, activeArch);
        renderTreePreviewPane(previewPane, fileObj.normPath, fileObj.name, undefined, variantCheck, null);
        Promise.resolve(fetchLoraMetadata(fileObj.fullPath, false, provider)).then((meta) => {
            if (token !== previewReqToken || !previewPane.isConnected) return;
            const normalizedMeta = _normalizeLoraPreviewMeta(fileObj, meta || null, activeArch);
            renderTreePreviewPane(previewPane, fileObj.normPath, fileObj.name, normalizedMeta, variantCheck, null);
        }).catch(() => {
            if (token !== previewReqToken || !previewPane.isConnected) return;
            const normalizedMeta = _normalizeLoraPreviewMeta(fileObj, null, activeArch);
            renderTreePreviewPane(previewPane, fileObj.normPath, fileObj.name, normalizedMeta, variantCheck, null);
        });
    }

    function stageLoraSelection(fileObj, forcePreview = false) {
        stagedFileObj = fileObj;
        syncStagedRowsAndFooter();
        updateLoraPreviewPane(fileObj, forcePreview);
    }

    renderTreePreviewPane(previewPane, "", "", null, null, null);

    const keyHandler = (e) => {
        if (!backdrop.isConnected) {
            closeSearchableMenu();
            return;
        }
        if (e.key === "Escape") {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .ssg-quick-hud, .ssg-model-quick-hud, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            closeSearchableMenu();
        } else if (e.key === "Enter" && !e.isComposing && stagedFileObj?.fullPath) {
            if (document.querySelector(".ssg-elevated-prompt-backdrop, .ssg-quick-hud, .ssg-model-quick-hud, .liteprompt, .graphdialog, .litedialog")) return;
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            commitStagedLora();
        }
    };
    window.addEventListener("keydown", keyHandler, true);
    ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
        backdrop.addEventListener(evtName, (e) => {
            e.stopPropagation();
            if (evtName === "wheel" || evtName === "keydown" || evtName === "keyup") {
                e.stopImmediatePropagation();
            }
        }, { passive: false });
    });
    activeSearchableMenu = { backdrop, menu: box, keyHandler };

    backdrop.addEventListener("pointerdown", (e) => {
        if (e.target === backdrop) {
            closeSearchableMenu();
        }
    });

    const tierOpenState = {
        direct: true,
        compatible: true,
        incompatible: activeTierKey === "incompatible"
    };
    let didInitialScroll = false;

    function countTreeFiles(treeObj) {
        if (!treeObj) return 0;
        let total = Array.isArray(treeObj._files) ? treeObj._files.length : 0;
        Object.keys(treeObj).filter(k => !k.startsWith("_")).forEach(k => {
            total += countTreeFiles(treeObj[k]);
        });
        return total;
    }

    function updateScopeStrip() {
        scopeStrip.innerHTML = "";
        const label = document.createElement("span");
        label.textContent = "Target Architecture:";
        scopeStrip.appendChild(label);

        const pill = document.createElement("span");
        pill.className = "ssg-tree-scope-pill";
        pill.textContent = currentPathNorm ? `${archTagLabel} • Active: ${currentPathNorm}` : archTagLabel;
        scopeStrip.appendChild(pill);
    }

    function buildLoraFileRow(f) {
        const isActive = Boolean(stagedFileObj?.normPath && f.normPath === stagedFileObj.normPath);
        const fRow = document.createElement("div");
        fRow.className = `ssg-tree-file-row${isActive ? " ssg-tree-active-row ssg-tree-staged-row" : ""}`;
        fRow.dataset.fullPath = f.normPath;
        fRow.title = f.fullPath;
        rowElMap.set(f.normPath, fRow);

        const left = document.createElement("div");
        left.style.cssText = "display:flex;align-items:center;gap:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:1 1 auto;";
        const iconSpan = document.createElement("span");
        iconSpan.textContent = "📄";
        const nameSpan = document.createElement("span");
        nameSpan.textContent = f.name;
        nameSpan.style.cssText = "overflow:hidden;text-overflow:ellipsis;";
        left.appendChild(iconSpan);
        left.appendChild(nameSpan);
        fRow.appendChild(left);

        const variantTag = _resolveLoraRowVariantBadge(f, activeArch);
        if (variantTag) {
            const rightGroup = document.createElement("span");
            rightGroup.className = "ssg-tree-badges-right";
            const vBadge = createVariantBadgeElement(variantTag, "letter");
            if (vBadge) rightGroup.appendChild(vBadge);
            fRow.appendChild(rightGroup);
        }

        fRow.addEventListener("click", (e) => {
            e.stopPropagation();
            stageLoraSelection(f, false);
        });
        fRow.addEventListener("dblclick", (e) => {
            e.preventDefault();
            e.stopPropagation();
            stagedFileObj = f;
            commitStagedLora();
        });

        return { row: fRow, isActive };
    }

    function renderMenu() {
        viewport.innerHTML = "";
        rowElMap.clear();
        const query = searchInput.value.toLowerCase().trim();
        const isFiltering = query.length > 0;
        let activeRowToScroll = null;

        const clearRow = document.createElement("div");
        clearRow.className = "ssg-tree-file-row";
        clearRow.innerHTML = `<span>[None / Clear]</span>`;
        clearRow.addEventListener("click", () => {
            closeSearchableMenu();
            onSelectFile("None");
        });
        viewport.appendChild(clearRow);

        function renderBranch(container, branchObj, tierKey, pathAcc, depth = 0) {
            let hasVisible = false;
            const folderKeys = Object.keys(branchObj).filter(k => !k.startsWith("_")).sort();

            folderKeys.forEach(folder => {
                const folderFullPath = `${pathAcc}${folder}/`;
                const folderKey = `${tierKey}:${folderFullPath}`;
                const folderWrap = document.createElement("div");

                const row = document.createElement("div");
                row.className = "ssg-tree-folder-row";

                const left = document.createElement("div");
                left.className = "ssg-tree-folder-left";

                const caret = document.createElement("span");
                caret.className = "ssg-tree-folder-caret";
                let isOpen = isFiltering || activeAncestorFolders.has(folderKey);
                caret.textContent = isOpen ? "▼" : "▶";

                const icon = document.createElement("span");
                icon.textContent = "📁";
                const name = document.createElement("span");
                name.textContent = folder;

                left.appendChild(caret);
                left.appendChild(icon);
                left.appendChild(name);
                row.appendChild(left);

                const contentWrap = document.createElement("div");
                contentWrap.className = `ssg-tree-folder-content ${isOpen ? "open" : ""}`;

                row.addEventListener("click", (e) => {
                    e.stopPropagation();
                    isOpen = !isOpen;
                    contentWrap.classList.toggle("open", isOpen);
                    caret.textContent = isOpen ? "▼" : "▶";
                });

                folderWrap.appendChild(row);
                folderWrap.appendChild(contentWrap);

                const childVisible = renderBranch(contentWrap, branchObj[folder], tierKey, folderFullPath, depth + 1);
                if (childVisible || !isFiltering) {
                    container.appendChild(folderWrap);
                    hasVisible = true;
                }
            });

            if (Array.isArray(branchObj._files)) {
                branchObj._files.sort((a, b) => a.name.localeCompare(b.name)).forEach(f => {
                    if (isFiltering && !f.normPath.toLowerCase().includes(query) && !f.name.toLowerCase().includes(query)) {
                        return;
                    }
                    hasVisible = true;
                    const { row: fRow, isActive } = buildLoraFileRow(f);
                    if (isActive) activeRowToScroll = fRow;
                    container.appendChild(fRow);
                });
            }

            return hasVisible;
        }

        const tiers = [
            { key: "direct", label: "Direct Match", cls: "tier-direct", tree: directTree },
            { key: "compatible", label: "Compatible", cls: "tier-compatible", tree: compatibleTree },
            { key: "incompatible", label: "Incompatible / Other", cls: "tier-incompatible", tree: incompatibleTree }
        ];

        let totalVisibleTiers = 0;
        tiers.forEach(t => {
            const count = countTreeFiles(t.tree);
            if (count === 0) return;

            const sectionWrap = document.createElement("div");
            const tierHeader = document.createElement("div");
            tierHeader.className = `ssg-tree-tier-header ${t.cls}`;

            const isOpen = isFiltering ? true : Boolean(tierOpenState[t.key]);
            const caretSpan = document.createElement("span");
            caretSpan.textContent = isOpen ? "▼" : "▶";
            const leftTier = document.createElement("span");
            leftTier.style.cssText = "display:inline-flex;align-items:center;gap:6px;";
            leftTier.appendChild(caretSpan);
            const lblSpan = document.createElement("span");
            lblSpan.textContent = t.label;
            leftTier.appendChild(lblSpan);

            const countSpan = document.createElement("span");
            countSpan.style.cssText = "opacity:0.75;font-size:9px;";
            countSpan.textContent = `${count}`;

            tierHeader.appendChild(leftTier);
            tierHeader.appendChild(countSpan);

            const tierContent = document.createElement("div");
            tierContent.className = `ssg-tree-tier-content ${isOpen ? "open" : ""}`;

            tierHeader.addEventListener("click", (e) => {
                e.stopPropagation();
                tierOpenState[t.key] = !tierContent.classList.contains("open");
                tierContent.classList.toggle("open", tierOpenState[t.key]);
                caretSpan.textContent = tierOpenState[t.key] ? "▼" : "▶";
            });

            const branchHasVisible = renderBranch(tierContent, t.tree, t.key, "", 0);
            if (branchHasVisible || !isFiltering) {
                sectionWrap.appendChild(tierHeader);
                sectionWrap.appendChild(tierContent);
                viewport.appendChild(sectionWrap);
                totalVisibleTiers++;
            }
        });

        if (isFiltering && totalVisibleTiers === 0) {
            const emptyRow = document.createElement("div");
            emptyRow.className = "ssg-tree-file-row";
            emptyRow.style.color = "#64748B";
            emptyRow.style.fontStyle = "italic";
            emptyRow.textContent = "No matching LoRAs found.";
            viewport.appendChild(emptyRow);
        }

        if (!didInitialScroll && activeRowToScroll) {
            didInitialScroll = true;
            if (typeof requestAnimationFrame === "function") {
                requestAnimationFrame(() => {
                    try { activeRowToScroll.scrollIntoView({ block: "center" }); } catch (_) { }
                });
            }
        }
    }

    searchInput.addEventListener("input", () => {
        renderMenu();
    });

    searchInput.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            if (!document.querySelector(".ssg-elevated-prompt-backdrop, .ssg-quick-hud, .ssg-model-quick-hud, .liteprompt, .graphdialog, .litedialog")) {
                e.preventDefault();
                e.stopPropagation();
                e.stopImmediatePropagation();
                closeSearchableMenu();
                return;
            }
        }
        e.stopPropagation();
    });

    updateScopeStrip();
    renderMenu();
    if (stagedFileObj) {
        updateLoraPreviewPane(stagedFileObj, true);
    }
    searchInput.focus();
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(() => {
            if (searchInput.isConnected) searchInput.focus();
        });
    }

    if (typeof window !== "undefined" && (!window.SSG_LoraVariantMap || Object.keys(window.SSG_LoraVariantMap).length === 0)) {
        hydrateLoraVariantMap().then(() => {
            if (activeSearchableMenu?.backdrop === backdrop && backdrop.isConnected) {
                renderMenu();
            }
        });
    }
}

let cachedAvailableLoraFiles = null;

export async function getAvailableLoraList() {
    if (cachedAvailableLoraFiles && cachedAvailableLoraFiles.length > 0) {
        return cachedAvailableLoraFiles;
    }
    try {
        const res = await fetch("/object_info/LoraLoader");
        if (res.ok) {
            const info = await res.json();
            const loraList = info?.LoraLoader?.input?.required?.lora_name?.[0];
            if (Array.isArray(loraList)) {
                cachedAvailableLoraFiles = ["None", ...loraList.filter(f => f && f !== "None")];
                return cachedAvailableLoraFiles;
            }
        }
    } catch (e) {
        console.warn("[SSG LoRA Toolbox] Failed to fetch lora list from ComfyUI:", e);
    }
    return ["None"];
}

export function buildCategoryBadgeHtml(classification) {
    const raw = String(classification || "").trim().toLowerCase();
    if (!raw || raw === "none") return "";
    let label = "";
    let color = "#F59E0B";
    let bg = "rgba(245, 158, 11, 0.14)";
    let border = "rgba(245, 158, 11, 0.45)";
    if (raw.includes("character") || raw.includes("subject")) {
        label = "CHARACTER";
        color = "#00FF66";
        bg = "rgba(0, 255, 102, 0.14)";
        border = "rgba(0, 255, 102, 0.45)";
    } else if (raw.includes("style") || raw.includes("aesthetic")) {
        label = "STYLE";
        color = "#00E5FF";
        bg = "rgba(0, 229, 255, 0.14)";
        border = "rgba(0, 229, 255, 0.45)";
    } else if (raw.includes("attire") || raw.includes("clothing")) {
        label = "ATTIRE";
    } else if (raw.includes("concept") || raw.includes("detail")) {
        label = "CONCEPT";
    } else {
        return "";
    }
    return `<span style="display:inline-block; padding:1px 6px; border-radius:999px; font-family:monospace; font-size:9px; font-weight:700; letter-spacing:0.04em; color:${color}; background:${bg}; border:1px solid ${border}; line-height:1.4; vertical-align:middle;">${label}</span>`;
}

export function formatArchBadgeLabel(archKey) {
    if (!archKey || String(archKey).toLowerCase().trim() === "unfiltered") {
        return "UNFILTERED (NO MODEL)";
    }
    const cleanKey = String(archKey).toLowerCase().trim();
    const spec = SSG_TAXONOMY_CACHE[cleanKey] || (cleanKey === "sdxl_base" ? getTaxonomySpec(cleanKey) : null);
    return (spec?.display_name || archKey).replace(/[\[\]]/g, "").trim().toUpperCase();
}

export function getDetailerSectionVisibility(node, appInstance, myLane) {
    const graph = node?.graph || appInstance?.graph || app?.graph;
    if (!graph || !Array.isArray(graph._nodes) || myLane === 0) {
        return { visible: false, dimmed: false };
    }

    let foundActive = false;
    let foundSoftBypassed = false;

    for (const cfNode of graph._nodes) {
        if (!cfNode || (cfNode.comfyClass !== "SSGCatfishin" && cfNode.type !== "SSGCatfishin")) {
            continue;
        }

        const cfTargetSocket = cfNode.properties?.target_socket
            || cfNode.widgets?.find(w => w.name === "target_socket")?.value;
        const hasPairedSocket = Boolean(
            cfTargetSocket &&
            cfTargetSocket !== "None" &&
            cfTargetSocket !== "No Sockets Available" &&
            cfTargetSocket !== "Unbound"
        );

        let socketNode = null;
        let cfLane = 1;
        if (hasPairedSocket) {
            const socketRecord = window.SSG_SOCKET_REGISTRY?.[cfTargetSocket]
                || window.SSG_SocketRegistry?.[cfTargetSocket]
                || null;
            socketNode = socketRecord?.node || getSocketNodeForChannel(cfTargetSocket);
            if (socketNode || socketRecord) {
                const isDormant = !!socketNode?._isDormant
                    || socketNode?.properties?.bus_lane === 0
                    || socketRecord?.bus_lane === 0;
                const rawLane = isDormant ? 0 : (socketNode?.properties?.bus_lane ?? socketRecord?.bus_lane ?? 1);
                const numLane = Number(rawLane);
                cfLane = (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) ? Math.trunc(numLane) : 1;
            }
        } else {
            const salonWidget = cfNode.widgets?.find(w => w.name === "salon_config");
            if (salonWidget?.value) {
                try {
                    const sCfg = typeof salonWidget.value === "string"
                        ? JSON.parse(salonWidget.value)
                        : salonWidget.value;
                    const numLane = Number(sCfg?.bus_lane);
                    if (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) {
                        cfLane = Math.trunc(numLane);
                    }
                } catch (_) { }
            }
        }

        if (cfLane !== myLane) {
            continue;
        }

        // Tier 1: Hard bypass (ComfyUI node.mode === 4) on Catfishin' OR its paired Smart Socket -> Hidden
        const isHardBypassed = (cfNode.mode === 4) || (socketNode && socketNode.mode === 4);
        if (isHardBypassed) {
            continue;
        }

        // Tier 2: Module-level bypass widget / HUD toggle -> Visible & Dimmed
        const bypassWidget = cfNode.widgets?.find(w => w.name === "bypass");
        const rawBypass = bypassWidget ? bypassWidget.value : false;
        const isSoftBypassed = rawBypass === true
            || rawBypass === 1
            || String(rawBypass ?? "").trim().toLowerCase() === "true";

        if (isSoftBypassed) {
            foundSoftBypassed = true;
        } else {
            foundActive = true;
            break;
        }
    }

    if (foundActive) return { visible: true, dimmed: false };
    if (foundSoftBypassed) return { visible: true, dimmed: true };
    return { visible: false, dimmed: false };
}

const COMMON_SAMPLER_CLASSES = new Set([
    "KSampler",
    "KSamplerAdvanced",
    "SamplerCustom",
    "SamplerCustomAdvanced"
]);

const NON_SAMPLER_UTILITY_RE = /^(SSG|.*SamplerSelect$|.*SelectSampler$|.*Sampler(?:Preset|Settings|Config|Info|Bridge|Pipe|Bus|Manager|Switch|Router|Loader).*)/i;

function _isStockSamplerNode(graphNode) {
    if (!graphNode) return false;
    const cls = String(graphNode.comfyClass || "").trim();
    const typ = String(graphNode.type || "").trim();
    if (!cls && !typ) return false;
    if (COMMON_SAMPLER_CLASSES.has(cls) || COMMON_SAMPLER_CLASSES.has(typ)) {
        return true;
    }
    const candidate = cls || typ;
    if (/^SSG/i.test(cls) || /^SSG/i.test(typ) || NON_SAMPLER_UTILITY_RE.test(candidate)) {
        return false;
    }
    return /sampler/i.test(cls) || /sampler/i.test(typ);
}

function _isSoftBypassedNode(targetNode) {
    const bypassWidget = targetNode?.widgets?.find(w => w.name === "bypass");
    const rawBypass = bypassWidget ? bypassWidget.value : false;
    return rawBypass === true
        || rawBypass === 1
        || String(rawBypass ?? "").trim().toLowerCase() === "true";
}

function _readFallbackNodeBusLane(peerNode) {
    if (peerNode?.properties?.bus_lane !== undefined && peerNode?.properties?.bus_lane !== null) {
        const numLane = Number(peerNode.properties.bus_lane);
        if (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) {
            return Math.trunc(numLane);
        }
    }
    const cfgWidget = peerNode?.widgets?.find(w => w.name === "deck_config");
    if (cfgWidget?.value) {
        try {
            const cfg = typeof cfgWidget.value === "string"
                ? JSON.parse(cfgWidget.value)
                : cfgWidget.value;
            const numLane = Number(cfg?.bus_lane);
            if (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) {
                return Math.trunc(numLane);
            }
        } catch (_) { }
    }
    return 1;
}

function _resolvePeerBusLane(peerNode) {
    const targetSocket = peerNode.properties?.target_socket
        || peerNode.widgets?.find(w => w.name === "target_socket")?.value;
    const hasPairedSocket = Boolean(
        targetSocket &&
        targetSocket !== "None" &&
        targetSocket !== "No Sockets Available" &&
        targetSocket !== "Unbound"
    );

    let socketNode = null;
    let peerLane = 1;
    if (hasPairedSocket) {
        const reg = (typeof window !== "undefined")
            ? (window.SSG_SOCKET_REGISTRY?.[targetSocket] || window.SSG_SocketRegistry?.[targetSocket] || null)
            : null;
        socketNode = reg?.node || getSocketNodeForChannel(targetSocket);
        if (socketNode || reg) {
            const isDormant = !!socketNode?._isDormant
                || socketNode?.properties?.bus_lane === 0
                || socketNode?.properties?.bus_role === "PARKED"
                || reg?.is_dormant === true
                || reg?.bus_lane === 0
                || reg?.bus_role === "PARKED";
            const rawLane = isDormant ? 0 : (socketNode?.properties?.bus_lane ?? reg?.bus_lane ?? 1);
            const numLane = Number(rawLane);
            peerLane = (Number.isFinite(numLane) && numLane >= 0 && numLane <= 5) ? Math.trunc(numLane) : 1;
        } else {
            peerLane = _readFallbackNodeBusLane(peerNode);
        }
    } else {
        peerLane = _readFallbackNodeBusLane(peerNode);
    }

    return { lane: peerLane, socketNode };
}

function _scanPeerClassVisibility(graph, myLane, className) {
    let foundActive = false;
    let foundSoftBypassed = false;

    for (const peerNode of graph._nodes) {
        if (!peerNode || (peerNode.comfyClass !== className && peerNode.type !== className)) {
            continue;
        }

        const { lane, socketNode } = _resolvePeerBusLane(peerNode);
        if (lane !== myLane) {
            continue;
        }

        // Tier 1: Hard bypass (ComfyUI node.mode === 4) on peer node OR its paired Smart Socket -> Hidden
        const isHardBypassed = (peerNode.mode === 4) || (socketNode && socketNode.mode === 4);
        if (isHardBypassed) {
            continue;
        }

        // Tier 2: Module-level bypass widget -> Visible & Dimmed
        if (_isSoftBypassedNode(peerNode)) {
            foundSoftBypassed = true;
        } else {
            foundActive = true;
            break;
        }
    }

    return { foundActive, foundSoftBypassed };
}

export function getGlobalSectionVisibility(node, appInstance, myLane) {
    const graph = node?.graph || appInstance?.graph || app?.graph;
    if (!graph || !Array.isArray(graph._nodes) || myLane === 0) {
        return { visible: false, dimmed: false };
    }

    let foundActive = false;
    let foundSoftBypassed = false;

    // 1. Compatible SSG bus hosts on the same lane
    const hmbState = _scanPeerClassVisibility(graph, myLane, "SSGHoldMyBeer");
    const lsState = _scanPeerClassVisibility(graph, myLane, "SSGLipService");

    if (hmbState.foundActive || lsState.foundActive) {
        return { visible: true, dimmed: false };
    }
    if (hmbState.foundSoftBypassed || lsState.foundSoftBypassed) {
        foundSoftBypassed = true;
    }

    // 2. Stock/common sampler nodes anywhere in the graph
    for (const graphNode of graph._nodes) {
        if (!_isStockSamplerNode(graphNode)) {
            continue;
        }

        // Tier 1: Hard bypass (ComfyUI node.mode === 4) -> Hidden
        if (graphNode.mode === 4) {
            continue;
        }

        // Tier 2: Module-level bypass widget -> Visible & Dimmed
        if (_isSoftBypassedNode(graphNode)) {
            foundSoftBypassed = true;
        } else {
            foundActive = true;
            break;
        }
    }

    if (foundActive) return { visible: true, dimmed: false };
    if (foundSoftBypassed) return { visible: true, dimmed: true };
    return { visible: false, dimmed: false };
}

export function getRegionalSectionVisibility(node, appInstance, myLane) {
    const graph = node?.graph || appInstance?.graph || app?.graph;
    if (!graph || !Array.isArray(graph._nodes) || myLane === 0) {
        return { visible: false, dimmed: false };
    }

    const lsState = _scanPeerClassVisibility(graph, myLane, "SSGLipService");
    const hmbState = _scanPeerClassVisibility(graph, myLane, "SSGHoldMyBeer");

    const lsPresent = lsState.foundActive || lsState.foundSoftBypassed;
    const hmbPresent = hmbState.foundActive || hmbState.foundSoftBypassed;

    // Regional Stack requires BOTH SSGLipService and SSGHoldMyBeer on myLane (not hard-bypassed)
    if (!lsPresent || !hmbPresent) {
        return { visible: false, dimmed: false };
    }
    if (lsState.foundActive && hmbState.foundActive) {
        return { visible: true, dimmed: false };
    }
    return { visible: true, dimmed: true };
}

export function extractModelFamilyFromOmnibus(omnibusNode) {
    if (!omnibusNode) return null;
    const modelWidget = omnibusNode.widgets?.find(w => ["model_name", "ckpt_name", "unet_name"].includes(w.name));
    const liveWidgetModel = (modelWidget?.value && typeof modelWidget.value === "string" && modelWidget.value !== "None")
        ? modelWidget.value
        : null;

    const sig = SSGBusEngine.getHighwaySignal(omnibusNode);
    if (
        sig &&
        sig.is_bound &&
        !sig.is_dormant &&
        sig.model_state &&
        sig.model_state.node_id !== undefined &&
        sig.model_state.node_id === omnibusNode.id &&
        (!liveWidgetModel || !sig.model_state.model_name || sig.model_state.model_name === liveWidgetModel) &&
        sig.family_key &&
        sig.family_key !== "UNKNOWN"
    ) {
        return sig.family_key;
    }
    const cfgWidget = omnibusNode.widgets?.find(w => w.name === "deck_config");
    if (cfgWidget?.value) {
        try {
            const cfg = typeof cfgWidget.value === "string" ? JSON.parse(cfgWidget.value) : cfgWidget.value;
            if (cfg && typeof cfg === "object") {
                const manualTarget = String(cfg.target_model || "").trim();
                if (manualTarget && !["AUTO", "UNKNOWN"].includes(manualTarget.toUpperCase())) {
                    return manualTarget;
                }
                const slotModel = cfg.slots?.[cfg.active_slot || "A"]?.model_name;
                if (slotModel && slotModel !== "None") {
                    if (!liveWidgetModel || slotModel === liveWidgetModel) {
                        const hint = String(cfg.sniffed_family_hint || "").trim();
                        if (hint && hint.toUpperCase() !== "UNKNOWN") return hint;
                    }
                    const sniffed = sniffModelArchitecture(liveWidgetModel || slotModel);
                    if (sniffed && sniffed !== "UNKNOWN") return sniffed;
                }
            }
        } catch (_) { }
    }
    if (liveWidgetModel) {
        const sniffed = sniffModelArchitecture(liveWidgetModel);
        if (sniffed && sniffed !== "UNKNOWN") return sniffed;
    }
    return null;
}

export function resolveUpstreamNodeFamily(node, curr, graph) {
    if (!curr) return null;
    if (curr.type === "SSGSmartSocket" || curr.comfyClass === "SSGSmartSocket") {
        // 1. Check the socket's own paired or directly wired Model Omnibus node FIRST
        let pairedMod = null;
        const chanId = curr.properties?.channel_id;
        if (chanId && Array.isArray(graph?._nodes)) {
            pairedMod = graph._nodes.find(n => {
                if (!n || n === node) return false;
                const isOmnibus = n.comfyClass === "SSGModelOmnibus" || n.type === "SSGModelOmnibus" || n.properties?.is_model_publisher === true;
                if (!isOmnibus) return false;
                const ts = n.properties?.target_socket || n.widgets?.find(w => w.name === "target_socket")?.value;
                return ts && String(ts).trim() === String(chanId).trim();
            }) || null;
        }
        if (!pairedMod && Array.isArray(curr.inputs)) {
            for (const inp of curr.inputs) {
                if (!inp || inp.link === null || inp.link === undefined) continue;
                const inpName = String(inp.name || "").toLowerCase();
                const isModelPin = inp.type === "MODEL" || inpName === "model" || inp.type === "*";
                if (!isModelPin) continue;
                const linkInfo = curr.graph?.links?.[inp.link] || graph?.links?.[inp.link];
                if (!linkInfo) continue;
                const originNode = curr.graph?.getNodeById?.(linkInfo.origin_id)
                    || graph?.getNodeById?.(linkInfo.origin_id)
                    || (Array.isArray(graph?._nodes) ? graph._nodes.find(n => n && n.id === linkInfo.origin_id) : null);
                if (originNode && (originNode.comfyClass === "SSGModelOmnibus" || originNode.type === "SSGModelOmnibus" || originNode.properties?.is_model_publisher === true)) {
                    pairedMod = originNode;
                    break;
                }
            }
        }
        if (pairedMod) {
            const fam = extractModelFamilyFromOmnibus(pairedMod);
            if (fam && fam !== "UNKNOWN") {
                return { state: "LOCKED", family_key: fam, source: "upstream_omnibus_socket" };
            }
        }

        // 2. Shared Bus Channel Fallback (only when no paired/wired Model Omnibus is attached)
        const isDormant = !!curr._isDormant || curr.properties?.bus_lane === 0;
        const sockLane = isDormant ? 0 : (curr.properties?.bus_lane ?? 1);
        if (!isDormant && sockLane > 0) {
            const busModel = window.SSG_BUS?.channels?.[sockLane]?.model;
            if (busModel && busModel.family_key && busModel.family_key !== "UNKNOWN") {
                return { state: "LOCKED", family_key: busModel.family_key, source: "upstream_socket_bus" };
            }
        }
    }

    if (curr.comfyClass === "SSGModelOmnibus" || curr.type === "SSGModelOmnibus" || curr.properties?.is_model_publisher === true) {
        const fam = extractModelFamilyFromOmnibus(curr);
        if (fam && fam !== "UNKNOWN") return { state: "LOCKED", family_key: fam, source: "upstream_omnibus_node" };
    }

    const currTargetSocket = curr.properties?.target_socket || curr.widgets?.find(w => w.name === "target_socket")?.value;
    if (currTargetSocket && !["None", "No Sockets Available", "Unbound"].includes(currTargetSocket)) {
        const currSig = SSGBusEngine.getHighwaySignal(curr);
        if (currSig && currSig.is_bound && currSig.model_state && currSig.family_key && currSig.family_key !== "UNKNOWN") {
            return { state: "LOCKED", family_key: currSig.family_key, source: "upstream_ssg_bus" };
        }
    }

    const propFamily = typeof curr.properties?.family_key === "string" ? curr.properties.family_key.trim() : "";
    if (propFamily && !["UNKNOWN", "AUTO", "UNFILTERED"].includes(propFamily.toUpperCase())) {
        return { state: "LOCKED", family_key: propFamily, source: "upstream_node_property" };
    }

    const LOADER_WIDGETS = new Set(["ckpt_name", "unet_name", "model_name", "diffusion_model", "gguf_name", "checkpoint_name"]);
    const loaderWidget = curr.widgets?.find(w => LOADER_WIDGETS.has(w.name) && typeof w.value === "string" && w.value.trim() && w.value !== "None");
    if (loaderWidget) {
        const sniffed = sniffModelArchitecture(loaderWidget.value);
        if (sniffed && sniffed !== "UNKNOWN") {
            return { state: "LOCKED", family_key: sniffed, source: "upstream_loader_widget" };
        }
    }
    return null;
}

export function traceUpstreamModelWire(node, appInstance, targetSocket) {
    const activeApp = appInstance || app;
    const graph = node?.graph || activeApp?.graph;
    const isBoundSocket = Boolean(
        targetSocket &&
        targetSocket !== "None" &&
        targetSocket !== "No Sockets Available" &&
        targetSocket !== "Unbound"
    );
    if (!graph) return { state: "STANDALONE", family_key: null };

    const socketNode = isBoundSocket
        ? (getSocketNodeForChannel(targetSocket)
            || (Array.isArray(graph._nodes)
                ? graph._nodes.find(n => n && (n.type === "SSGSmartSocket" || n.comfyClass === "SSGSmartSocket") && n.properties?.channel_id === targetSocket)
                : null))
        : null;
    const startNodes = [socketNode, node].filter((n, idx, arr) => n && arr.indexOf(n) === idx);
    const visited = new Set(startNodes.map(n => n.id).filter(id => id !== undefined));
    const queue = [];

    const enqueueModelInputs = (srcNode, depth) => {
        if (!srcNode || !Array.isArray(srcNode.inputs)) return;
        const srcType = String(srcNode.type || srcNode.comfyClass || "");
        const isRouter = srcType === "SSGSmartRouter";
        const candidateInputs = isRouter ? getActiveRouterModelInputs(srcNode) : srcNode.inputs;
        for (const inp of candidateInputs) {
            if (!inp || inp.link === null || inp.link === undefined) continue;
            const inpName = String(inp.name || "").toLowerCase();
            const inpLabel = String(inp.label || "").toLowerCase();
            const isModelPin = isRouter || inp.type === "MODEL" || inpName === "model" || inpLabel === "model" || inp.type === "*"
                || srcType.toLowerCase().includes("reroute");
            if (!isModelPin) continue;
            const linkInfo = srcNode.graph?.links?.[inp.link] || graph.links?.[inp.link] || activeApp?.graph?.links?.[inp.link];
            if (!linkInfo) continue;
            const originNode = srcNode.graph?.getNodeById?.(linkInfo.origin_id)
                || graph.getNodeById?.(linkInfo.origin_id)
                || activeApp?.graph?.getNodeById?.(linkInfo.origin_id);
            if (originNode && !visited.has(originNode.id)) {
                visited.add(originNode.id);
                queue.push({ node: originNode, depth });
            }
        }
    };

    startNodes.forEach(sn => enqueueModelInputs(sn, 1));

    while (queue.length > 0) {
        const { node: curr, depth } = queue.shift();
        if (!curr || depth > 24) continue;

        const resolved = resolveUpstreamNodeFamily(node, curr, graph);
        if (resolved) return resolved;

        const currTargetSocket = curr.properties?.target_socket || curr.widgets?.find(w => w.name === "target_socket")?.value;
        if (currTargetSocket && !["None", "No Sockets Available", "Unbound"].includes(currTargetSocket)) {
            const currSock = getSocketNodeForChannel(currTargetSocket);
            if (currSock) enqueueModelInputs(currSock, depth + 1);
        }
        enqueueModelInputs(curr, depth + 1);
    }

    if (isBoundSocket) {
        const socketRecord = window.SSG_SocketRegistry?.[targetSocket];
        if (socketRecord && socketRecord.is_transceiver === false) {
            const fallbackAnalysis = sniffUpstreamModel(node, targetSocket, activeApp);
            if (fallbackAnalysis && fallbackAnalysis.state === "LOCKED" && fallbackAnalysis.family_key && fallbackAnalysis.family_key !== "UNKNOWN") {
                return fallbackAnalysis;
            }
        }
    }
    return { state: "STANDALONE", family_key: null };
}
