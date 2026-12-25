// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_modules_client.js
// Status: Zero-Race Deserialization Latch, Non-Destructive Target Preservation, Chameleon Proxy Socket Morphing, & Automatic Pin Stripping
// ==========================================================================

import { app } from "../../../scripts/app.js";
import { openGlobalAssetTreeExplorer } from "./engines/ssg_tree_explorer.js";
import { getCanvasIdForGraph } from "./ssg_bus.js";
window.SSG_MODULES_INSTALLED = true;

const SETTING_ID_GLOBAL_TREE_EXPLORER = "SSGSuite.GlobalTreeExplorer";
const STORAGE_KEY_GLOBAL_TREE_EXPLORER = "ssg_setting_global_tree_explorer";
const MODEL_FILE_EXT_RE = /\.(safetensors|ckpt|pt|pth|gguf|bin|sft)$/i;
const MODEL_WIDGET_NAME_HINT_RE = /(ckpt|checkpoint|lora|vae|control|unet|model|clip|diffusion|upscale|gguf)/i;

let globalTreeExplorerPref = (() => {
    try {
        return localStorage.getItem(STORAGE_KEY_GLOBAL_TREE_EXPLORER) === "true";
    } catch (_) {
        return false;
    }
})();
let globalTreeSettingRegistered = false;
let globalTreeDomListenerBound = false;

function isGlobalTreeExplorerEnabled(appInst = app) {
    const getter = appInst?.ui?.settings?.getSettingValue;
    if (typeof getter === "function") {
        try {
            const val = getter.call(appInst.ui.settings, SETTING_ID_GLOBAL_TREE_EXPLORER);
            if (typeof val === "boolean") return val;
        } catch (_) {}
    }
    return Boolean(globalTreeExplorerPref);
}

function isSSGNativeNode(node) {
    const cls = String(node?.comfyClass || node?.type || "");
    return cls.startsWith("SSG") || cls === "TheBigRedButton";
}

function resolveComboWidgetValues(widget) {
    if (!widget || !widget.options) return [];
    const raw = typeof widget.options.values === "function"
        ? widget.options.values(widget)
        : widget.options.values;
    if (Array.isArray(raw)) return raw;
    if (raw && typeof raw === "object") return Object.values(raw);
    return [];
}

function isEligibleModelComboWidget(node, widget) {
    if (!node || !widget || isSSGNativeNode(node)) return false;
    if (String(widget.type || "").toLowerCase() !== "combo") return false;
    const vals = resolveComboWidgetValues(widget);
    if (!Array.isArray(vals) || vals.length === 0) return false;

    let nonEmptyCount = 0;
    let modelExtCount = 0;
    for (const entry of vals) {
        if (typeof entry !== "string") continue;
        const trimmed = entry.trim();
        if (!trimmed || trimmed === "None" || trimmed === "none") continue;
        nonEmptyCount++;
        if (MODEL_FILE_EXT_RE.test(trimmed)) modelExtCount++;
    }
    if (modelExtCount === 0 || nonEmptyCount === 0) return false;
    const wName = String(widget.name || "");
    const nType = String(node.comfyClass || node.type || "");
    if (MODEL_WIDGET_NAME_HINT_RE.test(wName) || MODEL_WIDGET_NAME_HINT_RE.test(nType)) {
        return true;
    }
    return (modelExtCount / nonEmptyCount) >= 0.4;
}

function inferComboAssetKind(node, widget) {
    const sig = `${widget?.name || ""} ${node?.comfyClass || node?.type || ""}`.toLowerCase();
    if (sig.includes("lora")) return { kind: "lora", tag: "LORA" };
    if (sig.includes("control")) return { kind: "controlnet", tag: "CONTROLNET" };
    if (sig.includes("vae")) return { kind: "vae", tag: "VAE" };
    if (sig.includes("clip") || sig.includes("text_encoder")) return { kind: "clip", tag: "CLIP" };
    if (sig.includes("unet") || sig.includes("diffusion") || sig.includes("gguf")) return { kind: "model", tag: "DIFFUSION" };
    return { kind: "model", tag: "CHECKPOINT" };
}

function applyComboWidgetSelection(node, widget, chosenPath, appInst = app) {
    const vals = resolveComboWidgetValues(widget);
    let finalVal = chosenPath;
    if (Array.isArray(vals) && !vals.includes(chosenPath)) {
        const normChosen = String(chosenPath || "").replace(/\\/g, "/");
        const exact = vals.find(v => typeof v === "string" && v.replace(/\\/g, "/") === normChosen);
        if (exact !== undefined) finalVal = exact;
    }
    if (typeof widget.setValue === "function") {
        try {
            widget.setValue(finalVal, { node, canvas: appInst?.canvas });
        } catch (_) {
            widget.value = finalVal;
        }
    } else {
        widget.value = finalVal;
    }
    if (typeof widget.callback === "function") {
        try {
            widget.callback(finalVal, appInst?.canvas, node, undefined, undefined);
        } catch (_) {}
    }
    if (typeof node.onWidgetChanged === "function") {
        try {
            node.onWidgetChanged(widget.name, finalVal, widget.value, widget);
        } catch (_) {}
    }
    if (node.graph && typeof node.graph.setDirtyCanvas === "function") {
        node.graph.setDirtyCanvas(true, true);
    }
    if (appInst?.canvas && typeof appInst.canvas.setDirty === "function") {
        appInst.canvas.setDirty(true, true);
    }
}

function openTreeExplorerForComboWidget(node, widget, appInst = app) {
    const vals = resolveComboWidgetValues(widget);
    const { kind, tag } = inferComboAssetKind(node, widget);
    const hasNone = vals.some(v => v === "None" || v === "none");
    const nodeTitle = node.title || node.comfyClass || node.type || "Node";
    document.querySelectorAll(".litecontextmenu").forEach((m) => m.remove());
    openGlobalAssetTreeExplorer({
        title: `${nodeTitle} • ${widget.label || widget.name || "Select"}`,
        tagLabel: tag,
        rawList: vals,
        currentPath: String(widget.value || ""),
        assetKind: kind,
        allowNone: hasNone,
        onSelect: (chosen) => applyComboWidgetSelection(node, widget, chosen, appInst)
    });
}

function attachGlobalTreeHooksToNode(node, appInst = app) {
    if (!node || isSSGNativeNode(node) || !Array.isArray(node.widgets)) return;
    for (const widget of node.widgets) {
        if (!widget || widget._ssgGlobalTreeHooked) continue;
        if (!isEligibleModelComboWidget(node, widget)) continue;
        widget._ssgGlobalTreeHooked = true;

        if (typeof widget.onClick === "function") {
            const origOnClick = widget.onClick;
            widget.onClick = function () {
                if (isGlobalTreeExplorerEnabled(appInst) && isEligibleModelComboWidget(node, widget)) {
                    openTreeExplorerForComboWidget(node, widget, appInst);
                    return;
                }
                return origOnClick.apply(this, arguments);
            };
        }

        const origMouse = widget.mouse;
        widget.mouse = function (event, pos, targetNode) {
            const activeNode = targetNode || node;
            const evtType = event?.type || "";
            if (
                (evtType === "pointerdown" || evtType === "mousedown") &&
                (event?.button === undefined || event.button === 0) &&
                isGlobalTreeExplorerEnabled(appInst) &&
                isEligibleModelComboWidget(activeNode, widget)
            ) {
                const nodeW = Number(activeNode?.size?.[0] || 220);
                const localX = Array.isArray(pos) ? Number(pos[0]) : nodeW / 2;
                if (localX > 32 && localX < (nodeW - 32)) {
                    event.preventDefault?.();
                    event.stopPropagation?.();
                    openTreeExplorerForComboWidget(activeNode, widget, appInst);
                    queueMicrotask(() => {
                        document.querySelectorAll(".litecontextmenu").forEach((m) => m.remove());
                    });
                    return true;
                }
            }
            return typeof origMouse === "function" ? origMouse.apply(this, arguments) : false;
        };
    }
}

function findGraphNodeByIdRecursive(graph, rawId) {
    if (!graph || rawId === null || rawId === undefined) return null;
    const idStr = String(rawId);
    for (const n of (graph._nodes || graph.nodes || [])) {
        if (!n) continue;
        if (String(n.id) === idStr) return n;
        const sub = n.subgraph || n.inner_graph;
        if (sub) {
            const hit = findGraphNodeByIdRecursive(sub, idStr);
            if (hit) return hit;
        }
    }
    return null;
}

function bindGlobalTreeNodes2DomInterceptor(appInst = app) {
    if (globalTreeDomListenerBound || typeof document === "undefined") return;
    globalTreeDomListenerBound = true;

    document.addEventListener("pointerdown", (e) => {
        if (!isGlobalTreeExplorerEnabled(appInst)) return;
        if (e.button !== undefined && e.button !== 0) return;
        const target = e.target;
        if (!(target instanceof Element)) return;
        if (target.closest(".ssg-tree-explorer-modal, .ssg-hud-container, .ssg-docs-window, .p-dialog, .comfy-modal")) return;

        const comboTrigger = target.closest(".p-select, [role='combobox'], .comfy-combo, select, button[aria-haspopup='listbox']");
        if (!comboTrigger) return;
        const nodeEl = comboTrigger.closest("[data-node-id], .lg-node, .vue-node");
        if (!nodeEl) return;

        const rawNodeId = nodeEl.getAttribute("data-node-id") || nodeEl.dataset?.nodeId || nodeEl.getAttribute("data-id");
        const activeGraph = appInst?.canvas?.subgraph || appInst?.canvas?.graph || appInst?.graph;
        let node = rawNodeId ? findGraphNodeByIdRecursive(activeGraph, rawNodeId) : null;
        if (!node && appInst?.graph && activeGraph !== appInst.graph) {
            node = rawNodeId ? findGraphNodeByIdRecursive(appInst.graph, rawNodeId) : null;
        }
        if (!node || isSSGNativeNode(node) || !Array.isArray(node.widgets)) return;

        const widgetWrap = comboTrigger.closest("[data-widget-name], .lg-node-widget, .dom-widget");
        const explicitWName = comboTrigger.getAttribute("data-widget-name") || widgetWrap?.getAttribute("data-widget-name") || comboTrigger.getAttribute("aria-label") || "";
        const triggerText = String(comboTrigger.textContent || comboTrigger.value || "").trim();

        let matchedWidget = explicitWName
            ? node.widgets.find(w => w && (w.name === explicitWName || w.label === explicitWName) && isEligibleModelComboWidget(node, w))
            : null;
        if (!matchedWidget && triggerText) {
            matchedWidget = node.widgets.find(w => {
                if (!isEligibleModelComboWidget(node, w)) return false;
                const valStr = String(w.value || "").trim();
                const baseName = valStr.replace(/\\/g, "/").split("/").pop();
                return valStr === triggerText || baseName === triggerText || triggerText.includes(valStr);
            });
        }
        if (!matchedWidget) {
            const eligible = node.widgets.filter(w => isEligibleModelComboWidget(node, w));
            if (eligible.length === 1) matchedWidget = eligible[0];
        }
        if (!matchedWidget) return;

        e.preventDefault();
        e.stopPropagation();
        e.stopImmediatePropagation();
        openTreeExplorerForComboWidget(node, matchedWidget, appInst);
    }, true);
}
const SSG_KNOWN_MODULES = new Set([
    "SSGModelOmnibus",
    "SSGMugshot",
    "SSGLipService",
    "SSGLoraToolbox",
    "SSGHoldMyBeer",
    "SSGCatfishin",
    "SSGSpitShine",
    "SSGMoneyShot",
    "SSGBuildABae",
    "SSGCopycat",
    "SSGPuppeteer",
    "SSGChoreographer",
    "SSGUnwireIt"
]);
function isSocketLeasedByAnotherNode(appInstance, socketChanId, currentNode) {
    if (!socketChanId || socketChanId === "None" || socketChanId === "No Sockets Available") {
        return false;
    }
    const graph = appInstance?.graph || app?.graph;
    if (!graph?._nodes) return false;
    for (const node of graph._nodes) {
        if (!node || node === currentNode) continue;
        const targetSocket = node.properties?.target_socket || node.widgets?.find(w => w.name === "target_socket")?.value;
        if (targetSocket && String(targetSocket).trim() === socketChanId) {
            return true;
        }
    }
    return false;
}
export function refreshAllModuleSocketDropdowns(appInstance) {
    const graph = appInstance?.graph || app?.graph;
    if (!graph?._nodes) return;
    for (const node of graph._nodes) {
        if (node && typeof node._ssgRefreshSocketDropdown === "function") {
            node._ssgRefreshSocketDropdown();
        }
    }
}
function shaveModulePins(node) {
    while (node.inputs && node.inputs.length > 0) {
        node.removeInput(0);
    }
    while (node.outputs && node.outputs.length > 0) {
        node.removeOutput(0);
    }
}
async function fetchAndRegisterModuleSchemas() {
    try {
        const res = await fetch("/ssg/modules");
        if (!res.ok) return;
        const schemas = await res.json();
        if (!window.SSG_ModuleRegistry) {
            window.SSG_ModuleRegistry = {};
        }
        for (const [modId, schema] of Object.entries(schemas)) {
            window.SSG_ModuleRegistry[modId] = schema;
        }
        if (typeof window.SSG_forceNetworkUpdate === "function") {
            window.SSG_forceNetworkUpdate(app);
        }
    } catch (e) {
        console.warn("[SSG Modules] Error fetching schema registry:", e);
    }
}
function resolveModuleIdForNode(nodeData) {
    if (!nodeData) return null;
    const rawName = nodeData.name || nodeData.type || "";
    if (rawName === "SSGModelOmnibus") return "ssg_module_model_omnibus";
    if (rawName === "SSGMugshot") return "ssg_module_mug_shot";
    if (rawName === "SSGLipService") return "ssg_module_lip_service";
    if (rawName === "SSGLoraToolbox") return "ssg_module_lora_toolbox";
    if (rawName === "SSGHoldMyBeer") return "ssg_module_hold_my_beer";
    if (rawName === "SSGCatfishin") return "ssg_module_catfishin";
    if (rawName === "SSGSpitShine") return "ssg_module_spit_shine";
    if (rawName === "SSGMoneyShot") return "ssg_module_money_shot";
    if (rawName === "SSGBuildABae") return "ssg_module_build_a_bae";
    if (rawName === "SSGCopycat") return "ssg_module_copycat";
    if (rawName === "SSGPuppeteer") return "ssg_module_puppeteer";
    if (rawName === "SSGChoreographer") return "ssg_module_choreographer";
    if (rawName === "SSGUnwireIt") return "ssg_module_unwire_it";
    return `ssg_module_${rawName.replace(/^SSG/, "").replace(/([A-Z])/g, "_$1").toLowerCase().replace(/^_/, "")}`;
}
export function setupGenericModuleController(nodeType, nodeData, appInstance) {
    const origOnNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
        if (origOnNodeCreated) origOnNodeCreated.apply(this, arguments);
        const node = this;
        node.properties = node.properties || {};
        node.properties.target_socket = node.properties.target_socket || "None";
        const resolvedModId = resolveModuleIdForNode(nodeData) || node._ssgModuleId;
        node._ssgModuleId = resolvedModId;
        shaveModulePins(node);
        function getAvailableSocketList() {
            const socketRegistry = window.SSG_SocketRegistry || {};
            const availableSockets = new Set();
            const activeModId = node._ssgModuleId || resolvedModId;
            const currentTarget = node.properties?.target_socket;
            // Retain the current assigned socket in the list so it is never dropped during a race
            if (currentTarget && currentTarget !== "None" && currentTarget !== "No Sockets Available") {
                availableSockets.add(currentTarget);
            }
            for (const [chanId, record] of Object.entries(socketRegistry)) {
                if (!record) continue;
                const boundMod = record.module_id || record.node?.properties?.module_id;
                if (!boundMod || boundMod === activeModId) {
                    if (!isSocketLeasedByAnotherNode(appInstance, chanId, node)) {
                        availableSockets.add(chanId);
                    }
                }
            }
            const graph = appInstance?.graph || app?.graph;
            if (graph?._nodes) {
                for (const candidate of graph._nodes) {
                    if (candidate?.type === "SSGSmartSocket") {
                        const chanId = candidate.properties?.channel_id;
                        if (!chanId) continue;
                        const boundMod = candidate.properties?.module_id;
                        if (!boundMod || boundMod === activeModId) {
                            if (!isSocketLeasedByAnotherNode(appInstance, chanId, node)) {
                                availableSockets.add(chanId);
                            }
                        }
                    }
                }
            }
            const result = Array.from(availableSockets);
            if (result.length === 0) {
                if (currentTarget && currentTarget !== "None" && currentTarget !== "No Sockets Available") {
                    return ["None", currentTarget];
                }
                return ["No Sockets Available"];
            }
            return ["None", ...result.sort()];
        }
        function handleSocketSelectionChange(cleanVal) {
            node.properties.target_socket = cleanVal;
            if (cleanVal && cleanVal !== "None" && cleanVal !== "No Sockets Available") {
                const socketRegistry = window.SSG_SocketRegistry || {};
                let socketRecord = socketRegistry[cleanVal];
                let socketNode = socketRecord?.node;
                if (!socketNode && (appInstance?.graph || app?.graph)) {
                    const g = appInstance?.graph || app?.graph;
                    socketNode = (g._nodes || []).find(n => n?.type === "SSGSmartSocket" && n.properties?.channel_id === cleanVal);
                }
                if (socketNode) {
                    const activeModId = node._ssgModuleId || resolvedModId;
                    if (!socketNode.properties?.module_id || socketNode.properties.module_id === activeModId) {
                        socketNode.properties.module_id = activeModId;
                        if (typeof socketNode.morphSchema === "function") {
                            socketNode.morphSchema(activeModId);
                        }
                    }
                }
            }
            refreshAllModuleSocketDropdowns(appInstance);
            if (typeof window.SSG_forceNetworkUpdate === "function") {
                window.SSG_forceNetworkUpdate(appInstance);
            }
            window.dispatchEvent(new CustomEvent("ssg:network_updated"));
            if (node.graph) node.graph.setDirtyCanvas(true, true);
        }
        let socketWidget = node.widgets?.find(w => w.name === "target_socket");
        if (!socketWidget) {
            socketWidget = node.addWidget(
                "combo",
                "target_socket",
                node.properties.target_socket || "None",
                (val) => {
                    const cleanVal = (val || "").trim();
                    handleSocketSelectionChange(cleanVal);
                },
                { values: getAvailableSocketList }
            );
        } else {
            const originalCallback = socketWidget.callback;
            socketWidget.callback = function (val) {
                if (originalCallback) originalCallback.apply(this, arguments);
                const cleanVal = (val || "").trim();
                handleSocketSelectionChange(cleanVal);
            };
            socketWidget.options = socketWidget.options || {};
            socketWidget.options.values = getAvailableSocketList;
        }
        node._ssgRefreshSocketDropdown = function () {
            if (!socketWidget) return;
            const menuOptions = getAvailableSocketList();
            socketWidget.options.values = menuOptions;
            const currentVal = node.properties.target_socket;
            // PRESERVATION LATCH: If we have an active target_socket, NEVER wipe it to None on cold start
            if (currentVal && currentVal !== "None" && currentVal !== "No Sockets Available") {
                if (!menuOptions.includes(currentVal)) {
                    menuOptions.push(currentVal);
                }
                socketWidget.value = currentVal;
                return;
            }
            if (menuOptions.length === 1 && menuOptions[0] === "No Sockets Available") {
                socketWidget.value = "No Sockets Available";
            } else {
                socketWidget.value = "None";
            }
        };
        node._ssgRefreshSocketDropdown();
    };
    const origOnConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function (info) {
        if (origOnConfigure) origOnConfigure.apply(this, arguments);
        const node = this;
        node.properties = node.properties || {};
        shaveModulePins(node);
        // Lock in the serialized socket from saved graph file
        if (info?.properties?.target_socket) {
            node.properties.target_socket = info.properties.target_socket;
        }
        const sockW = node.widgets?.find(w => w.name === "target_socket");
        if (sockW && node.properties.target_socket) {
            sockW.value = node.properties.target_socket;
        }
        if (node._ssgRefreshSocketDropdown) {
            node._ssgRefreshSocketDropdown();
        }
    };
}
function attachGlobalTreeHooksToAllGraphNodes(appInst = app) {
    const walk = (g) => {
        if (!g) return;
        for (const n of (g._nodes || g.nodes || [])) {
            if (!n) continue;
            attachGlobalTreeHooksToNode(n, appInst);
            const sub = n.subgraph || n.inner_graph;
            if (sub) walk(sub);
        }
    };
    walk(appInst?.graph || app?.graph);
}

function registerGlobalTreeExplorerSetting(appInst = app) {
    if (globalTreeSettingRegistered) return;
    const settingsApi = appInst?.ui?.settings;
    if (!settingsApi || typeof settingsApi.addSetting !== "function") return;
    globalTreeSettingRegistered = true;

    try {
        settingsApi.addSetting({
            id: SETTING_ID_GLOBAL_TREE_EXPLORER,
            name: "Use SSG Tree Explorer for Standard Model & LoRA Dropdowns",
            category: ["SSG Suite", "Tree Explorer", "Use SSG Tree Explorer for Standard Model & LoRA Dropdowns"],
            type: "boolean",
            defaultValue: false,
            tooltip: "Replaces ComfyUI's stock flat COMBO file dropdowns (Checkpoints, LoRAs, Diffusion Models, VAEs, ControlNets) across Classic LiteGraph and Nodes 2.0 widgets with the SSG folder-tree explorer complete with .preview.png thumbnails, model family badges, and sidecar metadata.",
            onChange(newVal) {
                globalTreeExplorerPref = Boolean(newVal);
                try {
                    localStorage.setItem(STORAGE_KEY_GLOBAL_TREE_EXPLORER, String(globalTreeExplorerPref));
                } catch (_) {}
                if (globalTreeExplorerPref) {
                    attachGlobalTreeHooksToAllGraphNodes(appInst);
                }
            }
        });
    } catch (err) {
        console.warn("[SSG Modules] Failed registering GlobalTreeExplorer setting:", err);
    }

    globalTreeExplorerPref = isGlobalTreeExplorerEnabled(appInst);
}

app.registerExtension({
    name: "SSG.SmartModules.V4",
    async setup(appInstance) {
        const activeApp = appInstance || app;
        registerGlobalTreeExplorerSetting(activeApp);
        bindGlobalTreeNodes2DomInterceptor(activeApp);
        attachGlobalTreeHooksToAllGraphNodes(activeApp);
        await fetchAndRegisterModuleSchemas();
        window.dispatchEvent(new CustomEvent("ssg:modules_ready", { detail: { modules: true } }));
        const refreshHandler = (node) => {
            const hydrationEngine = window.SSG_HydrationEngine;
            if (hydrationEngine?.isHydratingCanvas?.(node, activeApp)) {
                return;
            }
            if (node && !isSSGNativeNode(node)) {
                attachGlobalTreeHooksToNode(node, activeApp);
            }
            if (node?.type && (node.type.startsWith("SSG") || node.type.includes("Detailer"))) {
                if (typeof hydrationEngine?.requestCoalescedRefresh === "function") {
                    hydrationEngine.requestCoalescedRefresh(
                        node,
                        { network: true, hud: true, dropdowns: true },
                        activeApp
                    );
                } else {
                    queueMicrotask(() => {
                        refreshAllModuleSocketDropdowns(activeApp);
                        if (typeof window.SSG_forceNetworkUpdate === "function") {
                            window.SSG_forceNetworkUpdate(activeApp);
                        }
                        window.dispatchEvent(new CustomEvent("ssg:network_updated"));
                    });
                }
            }
        };
        if (!window._ssgModulesCanvasHydratedBound) {
            window._ssgModulesCanvasHydratedBound = true;
            window.addEventListener("ssg:canvas_hydrated", (e) => {
                const evtCanvasId = e?.detail?.canvas_id;
                const activeCanvasId = activeApp?.graph ? getCanvasIdForGraph(activeApp.graph) : null;
                if (evtCanvasId && activeCanvasId && evtCanvasId !== activeCanvasId) {
                    return;
                }
                attachGlobalTreeHooksToAllGraphNodes(activeApp);
                refreshAllModuleSocketDropdowns(activeApp);
            });
        }
        const origOnNodeAdded = activeApp.graph.onNodeAdded;
        activeApp.graph.onNodeAdded = function (node) {
            if (origOnNodeAdded) origOnNodeAdded.apply(this, arguments);
            refreshHandler(node);
        };
        const origOnNodeRemoved = activeApp.graph.onNodeRemoved;
        activeApp.graph.onNodeRemoved = function (node) {
            if (origOnNodeRemoved) origOnNodeRemoved.apply(this, arguments);
            refreshHandler(node);
        };
    },
    nodeCreated(node, appInstance) {
        const activeApp = appInstance || app;
        if (window.SSG_HydrationEngine?.isHydratingCanvas?.(node, activeApp)) return;
        attachGlobalTreeHooksToNode(node, activeApp);
    },
    afterConfigureGraph() {
        if (window.SSG_HydrationEngine) {
            return;
        }
        queueMicrotask(() => {
            attachGlobalTreeHooksToAllGraphNodes(app);
            refreshAllModuleSocketDropdowns(app);
            if (typeof window.SSG_forceNetworkUpdate === "function") {
                window.SSG_forceNetworkUpdate(app);
            }
            window.dispatchEvent(new CustomEvent("ssg:network_updated"));
        });
    },
    async beforeRegisterNodeDef(nodeType, nodeData, appInstance) {
        const cat = nodeData.category || "";
        const name = nodeData.name || "";
        const isSSGModule = cat === "SSG Network Logic/Modules" ||
                            (cat.startsWith("SSG") && cat.includes("Modules")) ||
                            SSG_KNOWN_MODULES.has(name);
        if (isSSGModule) {
            setupGenericModuleController(nodeType, nodeData, appInstance || app);
        }
    }
});
