// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/engines/ssg_cockpit_bank.js
// Status: Standardized A-E Serialization, Multi-Tier Label Resolution, Persistent Host State Synchronization & Deep Tooltip Telemetry
// ==========================================================================

import { openNativeTreeExplorer } from "./ssg_tree_explorer.js";
import { openElevatedPromptDialog, clampFloatingOverlayToViewport } from "./ssg_chassis_factory.js";
export const AW_BLUE = "#00E5FF";
export const AW_EMERALD = "#00FF66";
let activeBankContextMenu = null;
let activeBankContextMenuCleanup = null;
export function closeGlobalBankContextMenu() {
    if (typeof activeBankContextMenuCleanup === "function") {
        activeBankContextMenuCleanup();
        activeBankContextMenuCleanup = null;
    }
    if (activeBankContextMenu) {
        if (activeBankContextMenu.parentNode) {
            activeBankContextMenu.parentNode.removeChild(activeBankContextMenu);
        }
        activeBankContextMenu = null;
    }
}
/**
 * Universal Stack Bank Cockpit Factory
 * Standardized across all SSG Modules (Lip Service, Catfishin', Spit Shine, Side Piece, etc.)
 */
export function createStackBankCockpit({
    moduleType,
    state,
    onSlotSwitch,
    onStateChange,
    checkSlotHasData,
    getEmptySlotPayload = null,
    getTargetArch = null,
    hostNode = null
}) {
    const cleanType = (moduleType || "unknown_module").trim().toLowerCase();
    const container = document.createElement("div");
    container.className = "ssg-cockpit-bank-group";
    Object.assign(container.style, {
        display: "flex",
        alignItems: "center",
        gap: "6px"
    });
    function resolveSlotLabel(slot, slotKey, hasData) {
        if (slot.loaded_file && typeof slot.loaded_file === "string" && slot.loaded_file.trim().length > 0) {
            return slot.loaded_file.trim();
        }
        if (slot.name && typeof slot.name === "string") {
            const trimmedName = slot.name.trim();
            const defaultPatterns = [`prompt ${slotKey.toLowerCase()}`, `prompt ${slotKey.toUpperCase()}`, `bank ${slotKey.toLowerCase()}`, `bank ${slotKey.toUpperCase()}`];
            if (!defaultPatterns.includes(trimmedName.toLowerCase()) && trimmedName.length > 0) {
                return trimmedName.endsWith(".json") ? trimmedName : `${trimmedName}.json`;
            }
        }
        if (hasData) {
            return "[Active Preset]";
        }
        return "[Empty]";
    }
    function syncHostNodeState() {
        if (!hostNode) return;
        hostNode.properties = hostNode.properties || {};
        hostNode.properties.slots = state.slots;
        hostNode.properties.active_slot = state.active_slot;

        if (typeof hostNode.onEngineStateSync === "function") {
            hostNode.onEngineStateSync();
            return;
        }

        if (Array.isArray(hostNode.widgets)) {
            const configWidget = hostNode.widgets.find(w => 
                w.name === "deck_config" || 
                w.name === "salon_config" || 
                w.name === "stack_config"
            );
            if (configWidget) {
                let parsedExisting = {};
                try {
                    parsedExisting = JSON.parse(configWidget.value || "{}");
                } catch (e) {
                    parsedExisting = {};
                }

                parsedExisting.slots = state.slots;
                parsedExisting.active_slot = state.active_slot;
                if (state.target_model) {
                    parsedExisting.target_model = state.target_model;
                }

                configWidget.value = JSON.stringify(parsedExisting);
                if (typeof configWidget.callback === "function") {
                    configWidget.callback(configWidget.value);
                }
            }
        }
        if (hostNode.graph) {
            hostNode.graph._version = (hostNode.graph._version || 0) + 1;
            hostNode.setDirtyCanvas(true, true);
        }
    }
    function openContextMenu(e, slotKey) {
        closeGlobalBankContextMenu();
        const menu = document.createElement("div");
        menu.className = "ssg-bank-context-menu";
        const initLeft = Math.min(Math.max(16, (window.innerWidth || 1280) - 180), Math.max(16, e?.clientX ?? 200));
        const initTop = Math.min(Math.max(72, (window.innerHeight || 720) - 130), Math.max(72, e?.clientY ?? 120));
        Object.assign(menu.style, {
            position: "fixed",
            left: `${initLeft}px`,
            top: `${initTop}px`,
            width: "160px",
            backgroundColor: "#0D1117",
            border: "1px solid #1E293B",
            borderRadius: "6px",
            boxShadow: "0 10px 25px rgba(0,0,0,0.95)",
            zIndex: "100140",
            display: "flex",
            flexDirection: "column",
            padding: "4px",
            gap: "2px",
            fontFamily: "monospace",
            fontSize: "11px"
        });
        ["pointerdown", "mousedown", "click", "wheel", "keydown", "keyup"].forEach((evtName) => {
            menu.addEventListener(evtName, (evt) => evt.stopPropagation());
        });
        const makeItem = (label, icon, onClick) => {
            const item = document.createElement("div");
            Object.assign(item.style, {
                padding: "6px 8px",
                display: "flex",
                alignItems: "center",
                gap: "6px",
                cursor: "pointer",
                borderRadius: "4px",
                color: "#E2E8F0"
            });
            item.innerHTML = `<span>${icon}</span> <span>${label}</span>`;
            item.addEventListener("mouseenter", () => {
                item.style.backgroundColor = "rgba(0, 229, 255, 0.15)";
                item.style.color = AW_BLUE;
            });
            item.addEventListener("mouseleave", () => {
                item.style.backgroundColor = "transparent";
                item.style.color = "#E2E8F0";
            });
            item.addEventListener("click", (evt) => {
                evt.stopPropagation();
                closeGlobalBankContextMenu();
                onClick();
            });
            return item;
        };
        // 1. SAVE TO JSON
        menu.appendChild(makeItem(`Save Bank ${slotKey}`, "💾", () => {
            openElevatedPromptDialog({
                title: `Save Bank [${slotKey}]`,
                label: `Enter filename for Bank [${slotKey}] JSON:`,
                defaultValue: `bank_${slotKey.toLowerCase()}_stack`,
                placeholder: `bank_${slotKey.toLowerCase()}_stack`,
                confirmText: "Save Bank",
                onConfirm: async (rawFilename) => {
                    const filename = String(rawFilename || "").trim();
                    if (!filename) return;
                    try {
                        const curSlot = state.slots?.[slotKey] || {};
                        const cleanBase = filename.endsWith(".json") ? filename.slice(0, -5) : filename;
                        const fullFileName = `${cleanBase}.json`;
                        const currentArch = typeof getTargetArch === "function" ? getTargetArch() : (state.target_model || "SDXL");
                        curSlot.has_data = true;
                        curSlot.is_custom_saved = true;
                        curSlot.loaded_file = fullFileName;
                        curSlot.name = cleanBase;
                        const envelope = {
                            ssg_signature: {
                                module_type: cleanType,
                                schema_version: 1,
                                created_at: Date.now(),
                                target_arch: currentArch
                            },
                            metadata: {
                                name: cleanBase,
                                filename: fullFileName,
                                slot_key: slotKey
                            },
                            slot_data: curSlot
                        };
                        const res = await fetch("/ssg/stacks/save", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                type: cleanType,
                                name: cleanBase,
                                data: envelope,
                                overwrite: true
                            })
                        });
                        if (res.ok) {
                            syncHostNodeState();
                            renderButtons();
                            if (typeof onStateChange === "function") {
                                onStateChange(slotKey, "save");
                            }
                        } else {
                            const errData = await res.json();
                            alert(`[SSG STACK SAVE FAILED]\n${errData.error || "Unknown server fault"}`);
                        }
                    } catch (err) {
                        console.error(`[SSG Stack Cockpit] Save fault in ${cleanType}:`, err);
                    }
                }
            });
        }));
        // 2. LOAD FROM JSON
        menu.appendChild(makeItem(`Load into Bank ${slotKey}`, "📂", async () => {
            try {
                const res = await fetch(`/ssg/stacks?type=${encodeURIComponent(cleanType)}`);
                let fileList = [];
                if (res.ok) {
                    const jsonRes = await res.json();
                    fileList = jsonRes.files || [];
                }
                openNativeTreeExplorer(
                    `Load JSON into Bank [${slotKey}]`,
                    cleanType.toUpperCase(),
                    fileList,
                    async (chosenFile) => {
                        if (!chosenFile || chosenFile === "None") return;
                        try {
                            const loadRes = await fetch(`/ssg/stacks/load?type=${encodeURIComponent(cleanType)}&name=${encodeURIComponent(chosenFile)}`);
                            if (!loadRes.ok) return;
                            const loadJson = await loadRes.json();
                            const payload = loadJson.data;
                            const sig = payload?.ssg_signature;
                            if (!sig || sig.module_type !== cleanType) {
                                const detectedType = sig?.module_type || "UNKNOWN / LEGACY";
                                alert(`[SSG STACK REJECTED]\nPreset signature '${detectedType}' does not match module '${cleanType}'.`);
                                return;
                            }
                            const extractedData = payload.slot_data || {};
                            const detectedFile = chosenFile || (payload.metadata?.name ? `${payload.metadata.name}.json` : null);
                            if (state.slots?.[slotKey]) {
                                state.slots[slotKey] = Object.assign({}, state.slots[slotKey], extractedData, {
                                    has_data: true,
                                    is_custom_saved: true,
                                    loaded_file: detectedFile,
                                    name: payload.metadata?.name || extractedData.name || chosenFile
                                });
                                syncHostNodeState();
                                renderButtons();
                                if (typeof onStateChange === "function") {
                                    onStateChange(slotKey, "load");
                                }
                            }
                        } catch (err) {
                            console.error(`[SSG Stack Cockpit] Load fault in ${cleanType}:`, err);
                        }
                    }
                );
            } catch (err) {
                console.error(`[SSG Stack Cockpit] Stack list retrieval fault in ${cleanType}:`, err);
            }
        }));
        // 3. EMPTY BANK
        menu.appendChild(makeItem(`Empty Bank ${slotKey}`, "🗑", () => {
            if (state.slots?.[slotKey]) {
                const baseEmpty = typeof getEmptySlotPayload === "function" 
                    ? getEmptySlotPayload(slotKey) 
                    : { name: `Prompt ${slotKey}`, has_data: false, is_custom_saved: false };
                baseEmpty.loaded_file = null;
                baseEmpty.has_data = false;
                baseEmpty.is_custom_saved = false;
                state.slots[slotKey] = baseEmpty;
                syncHostNodeState();
                renderButtons();
                if (typeof onStateChange === "function") {
                    onStateChange(slotKey, "empty");
                }
            }
        }));
        document.body.appendChild(menu);
        activeBankContextMenu = menu;
        const onDocClick = (evt) => {
            if (activeBankContextMenu && !activeBankContextMenu.contains(evt.target)) {
                closeGlobalBankContextMenu();
            }
        };
        const onEscKey = (evt) => {
            if (evt.key === "Escape") {
                if (document.querySelector(".ssg-elevated-prompt-backdrop, .liteprompt, .graphdialog, .litedialog")) return;
                evt.preventDefault();
                evt.stopPropagation();
                evt.stopImmediatePropagation();
                closeGlobalBankContextMenu();
            }
        };
        activeBankContextMenuCleanup = () => {
            document.removeEventListener("pointerdown", onDocClick, true);
            window.removeEventListener("keydown", onEscKey, true);
        };
        window.addEventListener("keydown", onEscKey, true);
        if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(() => {
                if (activeBankContextMenu === menu && menu.isConnected) {
                    clampFloatingOverlayToViewport(menu, { minTop: 72, margin: 16, fallbackWidth: 160, fallbackHeight: 112 });
                    document.addEventListener("pointerdown", onDocClick, true);
                }
            });
        } else {
            document.addEventListener("pointerdown", onDocClick, true);
        }
    }
    function renderButtons() {
        container.innerHTML = "";
        ["A", "B", "C", "D", "E"].forEach(slotKey => {
            const slot = state.slots?.[slotKey] || {};
            const isActive = (state.active_slot === slotKey);
            const hasData = typeof checkSlotHasData === "function" ? checkSlotHasData(slot) : Boolean(slot.has_data);
            const btn = document.createElement("button");
            btn.className = "ssg-bank-badge";
            Object.assign(btn.style, {
                width: "22px",
                height: "22px",
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                borderRadius: "4px",
                fontSize: "11px",
                fontFamily: "monospace",
                fontWeight: "bold",
                cursor: "pointer",
                transition: "all 0.15s ease",
                border: "1px solid",
                padding: "0"
            });
            if (isActive) {
                btn.style.color = "#0B0D10";
                btn.style.backgroundColor = AW_EMERALD;
                btn.style.borderColor = AW_EMERALD;
                btn.style.boxShadow = "0 0 8px rgba(0, 255, 102, 0.4)";
            } else if (hasData) {
                btn.style.color = AW_BLUE;
                btn.style.backgroundColor = "rgba(0, 229, 255, 0.12)";
                btn.style.borderColor = "rgba(0, 229, 255, 0.4)";
            } else {
                btn.style.color = "#475569";
                btn.style.backgroundColor = "rgba(71, 85, 105, 0.1)";
                btn.style.borderColor = "rgba(71, 85, 105, 0.25)";
            }
            btn.textContent = slotKey;
            const resolvedLabel = resolveSlotLabel(slot, slotKey, hasData);
            btn.title = `Bank ${slotKey}: [${resolvedLabel}]\nLeft-click: Select | Right-click: Options`;
            btn.addEventListener("click", () => {
                closeGlobalBankContextMenu();
                state.active_slot = slotKey;
                syncHostNodeState();
                if (typeof onSlotSwitch === "function") {
                    onSlotSwitch(slotKey);
                }
                renderButtons();
            });
            btn.addEventListener("contextmenu", (e) => {
                e.preventDefault();
                e.stopPropagation();
                openContextMenu(e, slotKey);
            });
            container.appendChild(btn);
        });
    }
    renderButtons();
    return {
        element: container,
        updateVisuals: renderButtons
    };
}
