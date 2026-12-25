// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_omnibus_taxonomy.js
// Status: Pure Model Omnibus Taxonomy Helpers, Encoder/VAE Highlight Matchers & HUD Family Badge Formatter (Zero Runtime Dependencies)
// ==========================================================================

export const OMNIBUS_CLIP_TYPE_OPTIONS = [
    { id: "AUTO", label: "AUTO (Infer from Model Architecture)" },
    { id: "stable_diffusion", label: "Stable Diffusion (SD 1.5 / 2.x)" },
    { id: "sdxl", label: "SDXL / Pony / Illustrious" },
    { id: "sd3", label: "SD3 / SD3.5 (Triple CLIP / T5)" },
    { id: "flux", label: "Flux.1 / Chroma (CLIP-L + T5 / Single T5)" },
    { id: "flux2", label: "Flux.2 Klein & Dev (Qwen3-4B / 8B / Mistral 3)" },
    { id: "flux3", label: "FLUX.3 Image Klein (Qwen3-VL-4B)" },
    { id: "moss_image", label: "MOSS-Image (Qwen3.5-9B)" },
    { id: "ernie_image", label: "ERNIE-Image (Ministral-3-3B)" },
    { id: "qwen_image", label: "Qwen-Image 2.1 / Edit (Qwen3-VL-8B / Qwen2.5-VL-7B)" },
    { id: "ideogram4", label: "Ideogram 4.0 / 4.6 (Qwen3-VL-8B)" },
    { id: "anima", label: "Anima 2B (Qwen3-0.6B)" },
    { id: "newbie", label: "NewBie-Image (Gemma3-4B + Jina CLIP v2)" },
    { id: "sana", label: "Sana (Gemma 2 2B / Linear DiT)" },
    { id: "lumina2", label: "Lumina 2 / Z-Image (Gemma 2 2B / Qwen3-4B)" },
    { id: "hunyuan_dit", label: "HunyuanDiT (mT5-XXL + CLIP-L)" },
    { id: "pixart", label: "PixArt Alpha / Sigma (T5-XXL)" },
    { id: "auraflow", label: "AuraFlow (T5-XXL)" },
    { id: "kolors", label: "Kolors (ChatGLM3-6B)" },
    { id: "wan", label: "Wan 2.1 / 2.2 (UMT5-XXL)" },
    { id: "hunyuan_video", label: "HunyuanVideo (1.0 / 1.5)" },
    { id: "ltx", label: "LTX-Video / LTX-2.3 / LTX-2.5" },
    { id: "minimax", label: "MiniMax H3 (Qwen3-VL)" },
    { id: "kandinsky_5", label: "Kandinsky 5.0 Video (Qwen2.5-VL + CLIP)" },
    { id: "kandinsky_6", label: "Kandinsky 6.0 Audio-Visual (Qwen2.5-VL + CLIP)" },
    { id: "cogvideox", label: "CogVideoX (T5-XXL)" },
    { id: "mochi", label: "Mochi 1 (T5-XXL)" },
    { id: "cosmos", label: "Cosmos (T5-XXL)" }
];

export function formatOmnibusHudFamilyBadge(familyKey, spec) {
    const raw = String(spec?.display_name || familyKey || "")
        .replace(/[\[\]]/g, "")
        .trim();
    if (!raw || raw.toLowerCase() === "none" || raw.toLowerCase() === "unfiltered") {
        return "";
    }
    const upper = raw.toUpperCase();
    if (upper.includes("ANIMATEDIFF")) {
        return upper.includes("SDXL") ? "ADIF XL" : "ADIF 15";
    }
    if (upper.includes("FLUX.2") && upper.includes("KLEIN")) {
        const sz = upper.match(/\b(\d+B)\b/);
        return sz ? `F2 ${sz[1]}` : "FLUX.2";
    }
    if (upper.includes("FLUX.2")) return "FLUX.2";
    if (upper.includes("FLUX.3") && upper.includes("KLEIN")) {
        return upper.includes("DISTILLED") ? "F3 K D" : "F3 K";
    }
    if (upper.includes("FLUX")) {
        if (upper.includes("KONTEXT")) return "KONTEXT";
        if (upper.includes("SCHNELL")) return "FLUX S";
        if (upper.includes("FAST") || upper.includes("HYPER")) return "FLUX F";
        return "FLUX";
    }
    if (upper.includes("ILLUSTRIOUS")) return "ILXL";
    if (upper.includes("NOOB")) return "NOOBAI";
    if (upper.includes("PONY")) return "PONY";
    if (upper.includes("SDXL")) {
        if (upper.includes("TURBO")) return "SDXL T";
        if (upper.includes("LIGHTNING")) return "SDXL L";
        return "SDXL";
    }
    if (upper.includes("SD 3.5") || upper.includes("SD3.5") || upper.includes("SD35")) {
        if (upper.includes("TURBO")) return "SD3.5 T";
        if (upper.includes("MEDIUM")) return "SD3.5 M";
        return "SD3.5";
    }
    if (upper.includes("SD 2.0") || upper.includes("SD 2.1") || upper.includes("SD2.1") || upper.includes("SD21")) return "SD2.1";
    if (upper.includes("SD 1.5") || upper.includes("SD1.5") || upper.includes("SD15")) return "SD1.5";
    if (upper.includes("Z-IMAGE") || upper.includes("Z IMAGE")) return upper.includes("TURBO") ? "Z-IMG T" : "Z-IMG";
    if (upper.includes("QWEN") && upper.includes("EDIT")) return "QWEN-E";
    if (upper.includes("QWEN")) return upper.includes("TURBO") ? "QWEN T" : "QWEN";
    if (upper.includes("CHROMA")) return (upper.includes("TURBO") || upper.includes("FLASH")) ? "CHROMA T" : "CHROMA";
    if (upper.includes("KREA 2") || upper.includes("KREA2")) {
        if (upper.includes("TURBO")) return "KREA2 T";
        if (upper.includes("RAW")) return "KREA2 R";
        return "KREA2";
    }
    if (upper.includes("MOSS")) return upper.includes("TURBO") ? "MOSS T" : "MOSS";
    if (upper.includes("ERNIE")) return upper.includes("TURBO") ? "ERNIE T" : "ERNIE";
    if (/\bANIMA\b/.test(upper)) return upper.includes("TURBO") ? "ANIMA T" : "ANIMA";
    if (upper.includes("IDEOGRAM")) {
        const ver = upper.match(/\b(\d+(?:\.\d+)?)\b/);
        return ver ? `IDEO ${ver[1]}` : "IDEO";
    }
    if (upper.includes("NEWBIE")) return "NEWBIE";
    if (upper.includes("HUNYUANDIT") || upper.includes("HUNYUAN DIT")) return "HYDIT";
    if (upper.includes("HUNYUANVIDEO") || upper.includes("HUNYUAN VIDEO")) {
        const ver = upper.match(/\b(\d+\.\d+)\b/);
        return ver ? `HYV ${ver[1]}` : "HYVID";
    }
    if (upper.includes("COGVIDEO")) return "COGV";
    if (upper.includes("KANDINSKY")) {
        const ver = upper.match(/\b(\d+)(?:\.\d+)?\b/);
        return ver ? `KAND ${ver[1]}` : "KAND";
    }
    if (upper.includes("COSMOS")) {
        if (upper.includes("14B")) return "COSM 14B";
        if (upper.includes("7B")) return "COSM 7B";
        return "COSMOS";
    }
    if (upper.includes("MINIMAX")) return "MINIMAX";
    if (upper.includes("MOCHI")) {
        const ver = upper.match(/\b(\d+)\b/);
        return ver ? `MOCHI ${ver[1]}` : "MOCHI";
    }
    if (upper.includes("SANA")) return "SANA";
    if (upper.includes("LUMINA")) {
        const ver = upper.match(/\b(\d+)\b/);
        return ver ? `LUMINA ${ver[1]}` : "LUMINA";
    }
    if (upper.includes("PIXART")) return "PIXART";
    if (upper.includes("AURAFLOW")) return "AURAFLOW";
    if (upper.includes("KOLORS")) return "KOLORS";
    if (upper.includes("WAN")) {
        const ver = upper.match(/\b(\d+\.\d+)\b/);
        return ver ? `WAN ${ver[1]}` : "WAN";
    }
    if (upper.includes("LTX")) {
        const ver = upper.match(/\b(\d+\.\d+)\b/);
        return ver ? `LTX ${ver[1]}` : "LTXV";
    }
    if (upper.includes("HIDREAM")) return "HIDREAM";
    return upper.replace(/\s*\([^)]*\)/g, "").trim().slice(0, 8).trim();
}

export function isClipHighlighted(familyKey, slotNum, fileName) {
    const name = fileName.toLowerCase();
    const fKey = (familyKey || "").toLowerCase();

    // Single LLM / T5 architectures -> Slot 2 is never valid
    if (slotNum !== 1 && (fKey.startsWith("flux2") || fKey.startsWith("flux3") || fKey.includes("klein") || fKey.startsWith("krea") ||
        fKey.includes("chroma") || fKey.includes("z_image") || fKey.includes("qwen") || fKey.includes("moss") ||
        fKey.includes("ernie") || fKey.includes("anima") || fKey.includes("ideogram") ||
        fKey.includes("sana") || fKey.includes("lumina") || fKey.includes("pixart") || fKey.includes("auraflow") || fKey.includes("kolors") ||
        fKey.startsWith("wan") || fKey.includes("minimax") || fKey.includes("cogvideo") || fKey.includes("mochi") || fKey.includes("cosmos") ||
        fKey === "ltx_video_1" || fKey === "ltx_video_2")) {
        return false;
    }
    if (fKey.startsWith("wan")) return name.includes("umt5");
    if (fKey === "hunyuan_video_15") {
        return slotNum === 1 ? (name.includes("qwen") && (name.includes("2.5") || name.includes("2_5"))) : name.includes("byt5");
    }
    if (fKey === "hunyuan_video") {
        return slotNum === 1 ? (name.includes("clip_l") || name.includes("clip-l")) : (name.includes("llava") || name.includes("llama"));
    }
    if (fKey === "ltx_video_25") {
        return slotNum === 1
            ? (
                name.includes("gemma") &&
                (name.includes("gemma4") || name.includes("gemma-4") || name.includes("gemma_4") || (name.includes("4") && name.includes("12b"))) &&
                !name.includes("4b") && !name.includes("-2b") && !name.includes("_2b") &&
                !name.includes("gemma-3") && !name.includes("gemma3") && !name.includes("gemma_3") &&
                !name.includes("gemma-2") && !name.includes("gemma2") && !name.includes("gemma_2")
            )
            : ((name.includes("proj") || (name.includes("ltx") && !name.includes("gemma"))) && !name.includes("2.3") && !name.includes("2_3"));
    }
    if (fKey === "ltx_video_23") {
        return slotNum === 1
            ? (
                name.includes("gemma") &&
                (name.includes("gemma3") || name.includes("gemma-3") || name.includes("gemma_3") || (name.includes("3") && name.includes("12b"))) &&
                name.includes("12b") &&
                !name.includes("4b") && !name.includes("-2b") && !name.includes("_2b") &&
                !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4") &&
                !name.includes("gemma2") && !name.includes("gemma-2") && !name.includes("gemma_2")
            )
            : ((name.includes("proj") || (name.includes("ltx") && !name.includes("gemma"))) && !name.includes("2.5") && !name.includes("2_5"));
    }
    if (fKey.startsWith("ltx") || fKey.includes("cogvideo") || fKey.includes("mochi") || fKey.includes("cosmos")) {
        return name.includes("t5") && !name.includes("umt5") && !name.includes("byt5") && !name.includes("mt5");
    }
    if (fKey.includes("minimax")) return (name.includes("qwen") && name.includes("vl")) || name.includes("minimax") || name.includes("h3");
    if (fKey.includes("kandinsky")) {
        return slotNum === 1 ? (name.includes("qwen") && (name.includes("2.5") || name.includes("2_5"))) : (name.includes("clip_l") || name.includes("clip-l"));
    }
    if (fKey.includes("moss")) {
        return name.includes("moss") || ((name.includes("qwen3.5") || name.includes("qwen_3.5") || name.includes("qwen3_5")) && !name.includes("flux3"));
    }
    if (fKey.includes("newbie")) {
        return slotNum === 1
            ? (name.includes("gemma") && (name.includes("3") || name.includes("4b")) && !name.includes("gemma-2") && !name.includes("gemma2") && !name.includes("gemma_2") && !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4") && !name.includes("12b") && !name.includes("2b"))
            : name.includes("jina");
    }
    if (fKey.includes("ernie")) {
        return name.includes("ministral") || name.includes("ernie");
    }
    if (fKey.includes("anima")) {
        return name.includes("qwen") && (name.includes("0.6b") || name.includes("0_6b") || name.includes("06b"));
    }
    if (fKey.includes("ideogram")) {
        return name.includes("qwen") && name.includes("vl") && name.includes("8b");
    }
    if (fKey.includes("hunyuan")) {
        return slotNum === 1
            ? (name.includes("mt5") || name.includes("t5"))
            : (name.includes("clip_l") || name.includes("clip-l") || name.includes("vi-l"));
    }

    if (fKey.startsWith("flux3")) {
        return (name.includes("qwen") && name.includes("vl") && name.includes("4b")) || (name.includes("flux3") && !name.includes("9b") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("upsampler"));
    }
    if (fKey === "flux2_dev") {
        return name.includes("mistral") && !name.includes("ministral");
    }
    if (fKey === "flux2_klein_4b") {
        return name.includes("qwen") && name.includes("4b") && !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("8b") && !name.includes("9b") && !name.includes("0.6b") && !name.includes("0_6b");
    }
    if (fKey.startsWith("flux2") || fKey.includes("klein")) {
        return name.includes("qwen") && name.includes("8b") && !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("4b");
    }
    if (fKey.includes("z_image")) {
        return name.includes("z_image") || (
            (name.includes("qwen3") || name.includes("qwen_3") || name.includes("qwen-3")) &&
            name.includes("4b") &&
            !name.includes("vl") && !name.includes("3.5") && !name.includes("3_5") && !name.includes("8b") && !name.includes("9b") && !name.includes("0.6b") && !name.includes("0_6b")
        );
    }
    if (fKey === "qwen_image_edit") {
        if (
            name.includes("32b") || name.includes("minimax") || name.includes("h3") ||
            name.includes("4b") || name.includes("0.6b") || name.includes("0_6b") ||
            name.includes("flux3") || name.includes("3.5") || name.includes("3_5") ||
            name.includes("9b") || name.includes("8b") || name.includes("pe_t2i") ||
            name.includes("pe_i2i") || name.includes("upsampler")
        ) {
            return false;
        }
        return name.includes("qwen") && (name.includes("2.5") || name.includes("2_5") || name.includes("7b"));
    }
    if (fKey.includes("qwen_image")) {
        if (
            name.includes("32b") || name.includes("minimax") || name.includes("h3") ||
            name.includes("4b") || name.includes("0.6b") || name.includes("0_6b") ||
            name.includes("flux3") || name.includes("3.5") || name.includes("3_5") ||
            name.includes("9b") || name.includes("pe_t2i") || name.includes("pe_i2i") || name.includes("upsampler")
        ) {
            return false;
        }
        if (name.includes("qwen2.5-vl-7b") || name.includes("qwen_2.5_vl_7b")) {
            return true;
        }
        if (name.includes("2.5") || name.includes("2_5")) {
            return false;
        }
        return name.includes("qwen") && (
            name.includes("8b") || name.includes("qwen_image") || name.includes("qwen-image")
        );
    }
    if (fKey.includes("chroma")) {
        return (name.includes("t5") || name.includes("t5xxl")) && !name.includes("umt5") && !name.includes("byt5") && !name.includes("mt5");
    }
    if (fKey.includes("sana") || fKey.includes("lumina")) {
        return name.includes("gemma") && (name.includes("2b") || name.includes("gemma-2") || name.includes("gemma2") || name.includes("gemma_2")) && !name.includes("12b") && !name.includes("4b") && !name.includes("gemma3") && !name.includes("gemma-3") && !name.includes("gemma_3") && !name.includes("gemma4") && !name.includes("gemma-4") && !name.includes("gemma_4");
    }
    if (fKey.startsWith("flux")) {
        return slotNum === 1
            ? (name.includes("clip_l") || name.includes("vi-l"))
            : (name.includes("t5") || name.includes("t5xxl"));
    }
    if (fKey.startsWith("sd3")) {
        if (slotNum === 1) return name.includes("clip_l");
        if (slotNum === 2) return name.includes("clip_g") || name.includes("openclip") || name.includes("bigg");
        if (slotNum === 3) return name.includes("t5") || name.includes("t5xxl");
        return false;
    }
    if (fKey.startsWith("krea")) {
        return name.includes("krea") || (name.includes("qwen") && name.includes("vl") && name.includes("4b"));
    }
    if (fKey.startsWith("sdxl") || fKey.startsWith("sd15") || fKey.startsWith("sd2") ||
        fKey.startsWith("pony") || fKey.startsWith("illustrious")) {
        return slotNum === 1
            ? (name.includes("clip_l") || name.includes("clip_g") || name.includes("openai"))
            : (name.includes("clip_g") || name.includes("vit-bigg") || name.includes("big_g"));
    }
    if (fKey.startsWith("kolors")) {
        return name.includes("chatglm") || name.includes("glm");
    }
    if (fKey.startsWith("pixart") || fKey.startsWith("auraflow")) {
        return name.includes("t5");
    }
    return false;
}

export function isVaeHighlighted(familyKey, fileName) {
    const name = fileName.toLowerCase();
    const baseName = name.replace(/\\/g, "/").split("/").pop();
    const fKey = (familyKey || "").toLowerCase();

    if (baseName.includes("audio") || baseName.includes("vocoder")) {
        return false;
    }
    if (fKey.includes("sana")) {
        return baseName.includes("sana") || baseName.includes("dc-ae") || baseName.includes("dcae");
    }
    if (fKey.includes("anima")) {
        return (baseName.includes("anima") || baseName.includes("qwen_image_vae")) &&
            !baseName.includes("2.1") && !baseName.includes("2_1");
    }
    if (fKey === "qwen_image_edit") {
        return (baseName.includes("qwen_image_vae") || (baseName.includes("qwen") && baseName.includes("vae"))) &&
            !baseName.includes("2.1") && !baseName.includes("2_1") &&
            !baseName.includes("4b") && !baseName.includes("0.6b") && !baseName.includes("7b") && !baseName.includes("8b");
    }
    if (fKey.includes("qwen_image")) {
        return (baseName.includes("qwen") || baseName.includes("qwen_image_vae")) &&
            !baseName.includes("4b") && !baseName.includes("0.6b");
    }
    if (fKey.startsWith("flux2") || fKey.startsWith("flux3") || fKey.includes("moss") || fKey.includes("ernie") || fKey.includes("ideogram")) {
        return (baseName.includes("flux2") || baseName.includes("flux_2") || baseName.includes("flux.2") || baseName.includes("flux-2") || baseName.includes("full_encoder_small_decoder")) &&
            !baseName.includes("ltx") && !baseName.includes("qwen") && !baseName.includes("wan");
    }
    if (fKey.startsWith("flux") || fKey.includes("chroma") || fKey.includes("z_image") || fKey.includes("newbie") || fKey.includes("auraflow")) {
        const isFlux1Ae = (
            baseName === "ae.safetensors" ||
            baseName === "ae.sft" ||
            baseName.startsWith("ae.") ||
            baseName.includes("flux1") ||
            baseName.includes("flux_1") ||
            baseName.includes("flux-1") ||
            baseName === "flux_vae.safetensors"
        );
        return isFlux1Ae && !baseName.includes("flux2") && !baseName.includes("flux_2") && !baseName.includes("flux.2") && !baseName.includes("flux-2") &&
            !baseName.includes("ltx") && !baseName.includes("qwen") && !baseName.includes("wan");
    }
    if (fKey.startsWith("sd3")) {
        return baseName.includes("sd3");
    }
    if (fKey.startsWith("krea")) {
        return (baseName.includes("krea") || baseName.includes("qwen_image_vae")) && !baseName.includes("2.1") && !baseName.includes("2_1");
    }
    if (fKey.startsWith("lumina")) {
        return baseName.includes("lumina");
    }
    if (fKey === "wan_22_ti2v_5b") return baseName.includes("wan2.2") || baseName.includes("wan_2.2");
    if (fKey.startsWith("wan")) return baseName.includes("wan") && !baseName.includes("2.2");
    if (fKey === "hunyuan_video_15") return baseName.includes("hunyuan") && baseName.includes("1.5");
    if (fKey.includes("hunyuan") || fKey.includes("kandinsky")) return baseName.includes("hunyuan") && !baseName.includes("1.5");
    if (fKey === "ltx_video_25") return baseName.includes("ltx") && (baseName.includes("2.5") || baseName.includes("2_5"));
    if (fKey === "ltx_video_23") return baseName.includes("ltx") && (baseName.includes("2.3") || baseName.includes("2_3"));
    if (fKey.startsWith("ltx")) return baseName.includes("ltx");
    if (fKey.includes("minimax")) return baseName.includes("h3") || baseName.includes("minimax");
    if (fKey.includes("cogvideo")) return baseName.includes("cogvideo");
    if (fKey.includes("mochi")) return baseName.includes("mochi");
    if (fKey.includes("cosmos")) return baseName.includes("cosmos");
    if (fKey.startsWith("sdxl") || fKey.startsWith("sd15") || fKey.startsWith("sd2") ||
        fKey.startsWith("pony") || fKey.startsWith("illustrious") || fKey.startsWith("kolors") ||
        fKey.startsWith("pixart")) {
        return (
            baseName.includes("sdxl") ||
            baseName.includes("mse") ||
            baseName.includes("vae-ft") ||
            baseName.includes("sd15")
        ) && !baseName.includes("flux") && !baseName.includes("wan") && !baseName.includes("ltx");
    }
    return false;
}

export function isAudioVaeHighlighted(familyKey, fileName) {
    const baseName = fileName.toLowerCase().replace(/\\/g, "/").split("/").pop();
    const fKey = (familyKey || "").toLowerCase();
    if (!baseName.includes("audio") && !baseName.includes("vocoder") && !baseName.includes("mmaudio")) return false;
    if (fKey === "ltx_video_25") return baseName.includes("ltx") && (baseName.includes("2.5") || baseName.includes("2_5"));
    if (fKey === "ltx_video_23") return baseName.includes("ltx") && (baseName.includes("2.3") || baseName.includes("2_3"));
    if (fKey.includes("minimax")) return baseName.includes("h3") || baseName.includes("minimax");
    if (fKey.includes("kandinsky_6")) return (baseName.includes("kandinsky") || baseName.includes("mmaudio")) && !baseName.includes("ltx") && !baseName.includes("minimax") && !baseName.includes("h3");
    return false;
}

const DEFAULT_INCOMPATIBLE_FOLDER_PREFIX = "Incompatible (Flagged)/";
const DEFAULT_INCOMPATIBLE_PREFIX_RE = /^Incompatible \(Flagged\)\//;

function _stripOmnibusFlaggedPrefix(modelPath) {
    if (typeof modelPath !== "string") return modelPath;
    return modelPath.replace(/\\/g, "/").replace(DEFAULT_INCOMPATIBLE_PREFIX_RE, "");
}

function _isNodeHardBypassed(n) {
    return Boolean(n && Number(n.mode) === 4);
}

function _extractGraphNodes(graphRef) {
    if (!graphRef || typeof graphRef !== "object") return [];
    if (Array.isArray(graphRef._nodes)) return graphRef._nodes;
    if (Array.isArray(graphRef.nodes)) return graphRef.nodes;
    return [];
}

/**
 * Detects whether SSG Model Omnibus is running standalone in the active workflow/graph.
 * Returns isStandalone=false (SSG suite mode) ONLY when both SSGLipService and SSGHoldMyBeer
 * are present and not hard-bypassed (mode === 4) in the graph.
 */
export function detectOmnibusSuiteContext(node, graphFallback = null) {
    const graphRef = node?.graph || graphFallback || null;
    const nodes = _extractGraphNodes(graphRef);
    let hasLipService = false;
    let hasHoldMyBeer = false;

    for (const n of nodes) {
        if (!n || _isNodeHardBypassed(n)) continue;
        const type = String(n.type || "");
        const comfyClass = String(n.comfyClass || "");
        const modId = String(n._ssgModuleId || "");
        if (type === "SSGLipService" || comfyClass === "SSGLipService" || modId === "ssg_module_lip_service") {
            hasLipService = true;
        } else if (type === "SSGHoldMyBeer" || comfyClass === "SSGHoldMyBeer" || modId === "ssg_module_hold_my_beer") {
            hasHoldMyBeer = true;
        }
        if (hasLipService && hasHoldMyBeer) break;
    }

    const isStandalone = !(hasLipService && hasHoldMyBeer);
    return {
        isStandalone,
        mode: isStandalone ? "standalone" : "ssg_suite",
        hasLipService,
        hasHoldMyBeer
    };
}

/**
 * Formats the display list for Model Omnibus's directory tree:
 *  - Standalone mode: keeps ALL entries in their natural folders (no Incompatible prefix)
 *    so users retain full access while rows still show requirement badges/tooltips.
 *  - SSG suite mode: prefixes flagged entries under `incompatiblePrefix`.
 */
export function buildOmnibusModelDisplayList(
    fileEntries,
    warningLookup,
    isStandalone = false,
    incompatiblePrefix = DEFAULT_INCOMPATIBLE_FOLDER_PREFIX
) {
    const list = Array.isArray(fileEntries) ? fileEntries : [];
    const lookup = typeof warningLookup === "function" ? warningLookup : (() => null);
    return list.map(entry => {
        if (!entry || entry === "None") return entry;
        const normalized = String(entry).replace(/\\/g, "/").trim();
        const stripped = _stripOmnibusFlaggedPrefix(normalized);
        if (!isStandalone && lookup(stripped)) {
            return `${incompatiblePrefix}${stripped}`;
        }
        return stripped;
    });
}

/**
 * Resolves the warning/requirement badge payload for a tree row.
 * In standalone mode, extra-loader / wrapper / dual-loader warnings remain visible
 * so users know what extra node or checkpoint is required while keeping full access.
 */
export function resolveOmnibusWarningDisplay(warningInfo, isStandalone = false) {
    if (!warningInfo || typeof warningInfo !== "object") return null;
    const badge = String(warningInfo.badge || "INCOMPATIBLE").trim();
    const rawReason = String(warningInfo.reason || "").trim();
    if (!isStandalone) {
        return {
            compatible: warningInfo.compatible !== false,
            badge,
            reason: rawReason,
            requirement: String(warningInfo.requirement || ""),
            ssg_workflow_supported: warningInfo.ssg_workflow_supported !== false
        };
    }
    const prefixNote = "Standalone — selectable, extra requirement: ";
    const reason = rawReason
        ? (rawReason.startsWith("Standalone —") ? rawReason : `${prefixNote}${rawReason}`)
        : `${prefixNote}${badge}`;
    return {
        compatible: warningInfo.compatible !== false,
        badge,
        reason,
        requirement: String(warningInfo.requirement || ""),
        ssg_workflow_supported: warningInfo.ssg_workflow_supported !== false,
        standalone_visible: true
    };
}


