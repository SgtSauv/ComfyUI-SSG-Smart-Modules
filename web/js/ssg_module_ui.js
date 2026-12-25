// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// Designation: SgtSauv & Gemini (Joint Architecture)
// File: web/js/ssg_module_ui.js
// Status: Modular Barrel Architecture (Non-Breaking Re-Exporter)
// ==========================================================================

export {
    AW_BLUE,
    ARCH_KEYS,
    ARCH_LABELS,
    TELEMETRY_STATES,
    normalizeArchitectureKey,
    isDitArchitecture,
    sniffUpstreamModel,
    createArchSelectorTelemetry
} from "./engines/ssg_module_telemetry.js";
export {
    AW_EMERALD,
    AW_DARK,
    AW_BORDER,
    AW_TEXT_MUTED,
    BUS_LANE_PALETTE,
    getBusLanePalette,
    applyBusLaneChipState,
    SSG_MODULE_SIDEBAR_WIDTH,
    CHASSIS_WIDTH_STANDARD,
    CHASSIS_WIDTH_DECK,
    CHASSIS_WIDTH_LTX,
    ensureAlienwareModalStyles,
    closeActiveModal,
    openElevatedPromptDialog,
    hasActiveChildOverlay,
    clampFloatingOverlayToViewport,
    SSG_CHILD_OVERLAY_SELECTOR,
    applyLiteGraphGuard,
    applyGraphGuard,
    createModalShell,
    createMatrixResetConfirmModal,
    createStandardChassis,
    suppressDomManifest,
    updateHUDState,
    configureStandardChassis,
    isNodeHardBypassed,
    applyHardBypassVisualState,
    clearHardBypassState,
    syncAllHardBypassVisuals,
    updateWeightGating,
    createStyledButton,
    createChip,
    createHeaderComponent,
    openManualViewer,
    closeManualViewer
} from "./engines/ssg_chassis_factory.js";
export {
    attachInlineNumericEditor
} from "./engines/ssg_tree_explorer.js";
export {
    openNativeTreeExplorer
} from "./engines/ssg_tree_explorer.js";
export {
    closeGlobalBankContextMenu,
    createStackBankCockpit
} from "./engines/ssg_cockpit_bank.js";
export {
    TOKEN_ZONES,
    TOKEN_LIMITS,
    resolveEffectiveArchAndDialect,
    estimateTokenCount,
    evaluateCombinedTokenBudget,
    SSGTokenHealthMeter
} from "./engines/ssg_token_telemetry_engine.js";
