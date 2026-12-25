// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_module_telemetry.js
// Status: Pure Telemetry Domain, Bus-First Sniffing & Highway Sync
// ==========================================================================

import { SSGBusEngine, getTaxonomySpec, sniffModelArchitecture, getActiveRouterModelInputs, extractOmnibusModelInfo, resolvePairedOmnibusForSocket } from "../ssg_bus.js";
import { app } from "../../../../scripts/app.js";
export const AW_BLUE = "#00E5FF";
export const ARCH_KEYS = {
    DIT_NATURAL: "DiT_Natural",
    STANDARD_DIFFUSION: "Standard_Diffusion",
    BOORU_ANIME: "Booru_Anime",
    PONY_SCORE: "Pony_Score"
};
export const ARCH_LABELS = {
    [ARCH_KEYS.DIT_NATURAL]: "DiT / Natural Prose",
    [ARCH_KEYS.STANDARD_DIFFUSION]: "Standard Diffusion (SDXL/1.5)",
    [ARCH_KEYS.BOORU_ANIME]: "Booru Anime (Illustrious/Noob)",
    [ARCH_KEYS.PONY_SCORE]: "Pony Score Stack"
};
export const TELEMETRY_STATES = {
    LOCKED: { color: "#00FF66", label: "LOCKED", desc: "Confirmed active highway model signal." },
    FALLBACK: { color: "#FF7700", label: "FALLBACK", desc: "Default baseline active. Select model on socket." },
    FAULT: { color: "#FF3333", label: "FAULT", desc: "No upstream socket assigned to this module." },
    MANUAL: { color: "#64748B", label: "MANUAL", desc: "Manual architecture override active." },
    STANDALONE: { color: "#94A3B8", label: "STANDALONE", desc: "Self-standing appliance operating decoupled from highway bus." },
    PARKED: { color: "#94A3B8", label: "PARKED", desc: "Socket is currently shunted to Lane 0 (B0 Parking)." }
};
export function normalizeArchitectureKey(rawKey) {
    if (!rawKey || typeof rawKey !== "string") return ARCH_KEYS.STANDARD_DIFFUSION;
    const clean = rawKey.trim();
    if (clean === "AUTO") return "AUTO";
    if (clean === ARCH_KEYS.DIT_NATURAL || clean === ARCH_KEYS.STANDARD_DIFFUSION ||
        clean === ARCH_KEYS.BOORU_ANIME || clean === ARCH_KEYS.PONY_SCORE) {
        return clean;
    }
    const lower = clean.toLowerCase();
    if (lower.includes("animatediff")) {
        return ARCH_KEYS.STANDARD_DIFFUSION;
    }
    if (lower.includes("pony") || lower.includes("pdxl") || lower.includes("autism")) {
        return ARCH_KEYS.PONY_SCORE;
    }
    if (lower.includes("illustrious") || lower.includes("noob") || lower.includes("animagine")) {
        return ARCH_KEYS.BOORU_ANIME;
    }
    const KNOWN_DIT_FAMILIES = [
        "krea", "flux", "chroma", "sd3", "ltx", "wan", "hunyuan", "minimax",
        "cogvideo", "mochi", "pixart", "auraflow", "kolors",
        "ernie", "anima", "ideogram", "newbie", "moss", "z_image", "qwen",
        "sana", "lumina", "kandinsky", "cosmos"
    ];
    if (KNOWN_DIT_FAMILIES.some(f => lower.includes(f))) {
        return ARCH_KEYS.DIT_NATURAL;
    }
    const spec = getTaxonomySpec(clean);
    if (spec && typeof spec === "object") {
        const dist = (spec.format_distribution || "").toLowerCase();
        const cat = (spec.prompt_category || "").toLowerCase();
        const fam = (spec.family_key || "").toLowerCase();
        if (fam.includes("animatediff")) {
            return ARCH_KEYS.STANDARD_DIFFUSION;
        }
        if (dist.includes("dit") || (cat.includes("prose") && !cat.includes("hybrid")) || KNOWN_DIT_FAMILIES.some(f => fam.includes(f))) {
            return ARCH_KEYS.DIT_NATURAL;
        }
        if (cat.includes("booru") || fam.includes("illustrious") || fam.includes("noob")) {
            return ARCH_KEYS.BOORU_ANIME;
        }
        if (cat.includes("score") || fam.includes("pony")) {
            return ARCH_KEYS.PONY_SCORE;
        }
    }
    return ARCH_KEYS.STANDARD_DIFFUSION;
}
export function isDitArchitecture(archKey) {
    const canonical = normalizeArchitectureKey(archKey);
    return canonical === ARCH_KEYS.DIT_NATURAL;
}
export function sniffUpstreamModel(node, targetSocket, appInstance) {
    const activeApp = appInstance || app;
    if (!targetSocket || targetSocket === "None" || targetSocket === "No Sockets Available" || targetSocket === "Unbound") {
        return {
            arch: ARCH_KEYS.STANDARD_DIFFUSION,
            family_key: "sdxl",
            spec: getTaxonomySpec("sdxl"),
            state: "FAULT",
            telemetry: TELEMETRY_STATES.FAULT,
            banner_text: "UNPAIRED (No Socket)"
        };
    }
    const socketRegistry = window.SSG_SocketRegistry || {};
    const socketRecord = socketRegistry[targetSocket];
    const isUtilitySocket = socketRecord && socketRecord.is_transceiver === false;
    const moduleRegistry = window.SSG_ModuleRegistry || {};
    const modSchema = node?._ssgModuleId ? moduleRegistry[node._ssgModuleId] : null;
    const isUtilityModule = modSchema ? (modSchema.is_bus_transceiver === false) : false;
    if (!isUtilitySocket && !isUtilityModule && node) {
        const signal = SSGBusEngine.getHighwaySignal(node);
        if (signal && signal.is_bound) {
            if (signal.is_dormant) {
                return {
                    arch: normalizeArchitectureKey(signal.family_key || "sdxl"),
                    family_key: signal.family_key || "sdxl",
                    spec: signal.spec || getTaxonomySpec("sdxl"),
                    state: "PARKED",
                    telemetry: TELEMETRY_STATES.PARKED,
                    banner_text: "[B0: PARKED]"
                };
            }
            if (signal.model_state && signal.family_key && signal.family_key !== "UNKNOWN") {
                const spec = signal.spec || getTaxonomySpec(signal.family_key);
                return {
                    arch: normalizeArchitectureKey(signal.family_key),
                    family_key: signal.family_key,
                    spec: spec,
                    state: "LOCKED",
                    telemetry: TELEMETRY_STATES.LOCKED,
                    banner_text: signal.banner_text
                };
            }
        }
    }
    let startNode = socketRecord?.node || node;
    if (!activeApp?.graph || !startNode) {
        return {
            arch: ARCH_KEYS.STANDARD_DIFFUSION,
            family_key: "sdxl",
            spec: getTaxonomySpec("sdxl"),
            state: "STANDALONE",
            telemetry: TELEMETRY_STATES.STANDALONE,
            banner_text: "STANDALONE"
        };
    }
    const visited = new Set();
    function drill(currentNode) {
        if (!currentNode || visited.has(currentNode.id)) return null;
        visited.add(currentNode.id);
        const currentType = String(currentNode.type || currentNode.comfyClass || "");
        if (currentType === "SSGModelOmnibus" || currentNode.properties?.is_model_publisher === true) {
            const omInfo = extractOmnibusModelInfo(currentNode);
            if (omInfo?.family_key) return omInfo.family_key;
        }
        if (currentType === "SSGSmartSocket") {
            const pairedOmnibus = resolvePairedOmnibusForSocket(currentNode, currentNode.graph || activeApp.graph);
            if (pairedOmnibus) {
                const omInfo = extractOmnibusModelInfo(pairedOmnibus);
                if (omInfo?.family_key) return omInfo.family_key;
            }
        }
        const ckptWidget = currentNode.widgets?.find(w => w.name === "ckpt_name" || w.name === "unet_name" || w.name === "model_name");
        const ckptVal = (ckptWidget && typeof ckptWidget.value === "string" && ckptWidget.value !== "None") ? ckptWidget.value : "";
        if (ckptVal || currentType.toLowerCase().includes("loader")) {
            return sniffModelArchitecture(ckptVal || currentType);
        }
        const inputsToFollow = (currentType === "SSGSmartRouter")
            ? getActiveRouterModelInputs(currentNode)
            : (currentNode.inputs || []);
        for (const input of inputsToFollow) {
            if (!input || input.link == null) continue;
            const linkInfo = currentNode.graph?.links?.[input.link] || activeApp.graph?.links?.[input.link];
            if (!linkInfo) continue;
            const originNode = currentNode.graph?.getNodeById?.(linkInfo.origin_id) || activeApp.graph.getNodeById(linkInfo.origin_id);
            const res = drill(originNode);
            if (res) return res;
        }
        return null;
    }
    const physicalFamily = drill(startNode);
    if (physicalFamily) {
        const spec = getTaxonomySpec(physicalFamily);
        return {
            arch: normalizeArchitectureKey(physicalFamily),
            family_key: physicalFamily,
            spec: spec,
            state: "LOCKED",
            telemetry: TELEMETRY_STATES.LOCKED,
            banner_text: spec.display_name
        };
    }
    const defaultSpec = getTaxonomySpec("sdxl");
    return {
        arch: ARCH_KEYS.STANDARD_DIFFUSION,
        family_key: "sdxl",
        spec: defaultSpec,
        state: "STANDALONE",
        telemetry: TELEMETRY_STATES.STANDALONE,
        banner_text: "STANDALONE"
    };
}
export function createArchSelectorTelemetry(initialTarget, initialOverride, onTargetChange) {
    const wrap = document.createElement("div");
    wrap.className = "ssg-header-telemetry-group";
    Object.assign(wrap.style, {
        display: "flex",
        alignItems: "center",
        gap: "8px"
    });
    const pill = document.createElement("div");
    pill.className = "ssg-header-telemetry-pill";
    Object.assign(pill.style, {
        display: "flex",
        alignItems: "center",
        gap: "6px",
        padding: "3px 8px",
        borderRadius: "4px",
        backgroundColor: "#161b22",
        border: "1px solid #242c37",
        fontSize: "11px",
        fontFamily: "monospace"
    });
    const led = document.createElement("span");
    Object.assign(led.style, {
        width: "8px",
        height: "8px",
        borderRadius: "50%",
        display: "inline-block",
        transition: "background-color 0.2s, box-shadow 0.2s"
    });
    const statusText = document.createElement("span");
    statusText.style.color = "#d1d5db";
    pill.appendChild(led);
    pill.appendChild(statusText);
    const select = document.createElement("select");
    select.className = "ssg-deck-input-text";
    Object.assign(select.style, {
        flex: "none",
        width: "160px",
        padding: "4px 8px",
        color: AW_BLUE,
        cursor: "pointer"
    });
    const options = [
        { value: "AUTO", text: "AUTO (Sniffed / Highway)" },
        { value: ARCH_KEYS.DIT_NATURAL, text: "DiT / Natural Prose" },
        { value: ARCH_KEYS.STANDARD_DIFFUSION, text: "Standard Diffusion" },
        { value: ARCH_KEYS.BOORU_ANIME, text: "Booru Anime" },
        { value: ARCH_KEYS.PONY_SCORE, text: "Pony Score Stack" }
    ];
    options.forEach(opt => {
        const el = document.createElement("option");
        el.value = opt.value;
        el.textContent = opt.text;
        select.appendChild(el);
    });
    select.value = initialOverride || "AUTO";
    function updateVisuals(telemetryState, currentArch) {
        const isOverride = select.value !== "AUTO";
        if (isOverride) {
            led.style.backgroundColor = "#ffaa00";
            led.style.boxShadow = "0 0 6px #ffaa00";
            statusText.textContent = "OVERRIDE";
            pill.title = `Manual Override Active: ${currentArch || "Unknown"}`;
        } else {
            led.style.backgroundColor = "#00FF66";
            led.style.boxShadow = "0 0 6px #00FF66";
            statusText.textContent = "AUTO";
            pill.title = `Auto-Detected Architecture: ${currentArch || "Unknown"}`;
        }
    }
    select.addEventListener("change", (e) => {
        const selectedMode = e.target.value;
        onTargetChange(selectedMode);
    });
    wrap.appendChild(pill);
    wrap.appendChild(select);
    return {
        element: wrap,
        select,
        updateVisuals
    };
}
