// ==========================================================================
// SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
// File: web/js/engines/ssg_lip_companion_gate.js
// Status: Shared Lip Service Companion Gate (Classic LiteGraph + Nodes 2.0 + Subgraphs)
// ==========================================================================

export const LIP_SERVICE_REQUIRED_COMPANIONS = [
    { type: "SSGModelOmnibus", modId: "ssg_module_model_omnibus", label: "Model Omnibus" },
    { type: "SSGLoraToolbox", modId: "ssg_module_lora_toolbox", label: "LoRA Toolbox" },
    { type: "SSGHoldMyBeer", modId: "ssg_module_hold_my_beer", label: "Hold My Beer" }
];

const UNBOUND_SOCKET_VALUES = new Set(["", "None", "No Sockets Available", "Unbound"]);

export function extractGraphNodes(graphRef) {
    if (!graphRef || typeof graphRef !== "object") return [];
    if (Array.isArray(graphRef._nodes)) return graphRef._nodes;
    if (Array.isArray(graphRef.nodes)) return graphRef.nodes;
    return [];
}

function collectGraphRoots(node, fallbackGraph = null, resolveRootGraph = null) {
    const roots = [];
    const seen = new Set();
    const addGraph = (g) => {
        if (!g || typeof g !== "object" || seen.has(g)) return;
        seen.add(g);
        roots.push(g);
    };

    for (const seed of [node?.graph, fallbackGraph]) {
        if (!seed || typeof seed !== "object") continue;
        addGraph(seed);
        if (typeof resolveRootGraph === "function") {
            try {
                const resolved = resolveRootGraph(seed);
                if (resolved) addGraph(resolved);
            } catch (_) {}
        }
        let curr = seed;
        const walkVisited = new Set();
        while (curr && typeof curr === "object" && !walkVisited.has(curr)) {
            walkVisited.add(curr);
            const parentGraph =
                curr._subgraph_node?.graph ||
                curr.parent_node?.graph ||
                curr._parent_graph ||
                (curr.rootGraph && curr.rootGraph !== curr ? curr.rootGraph : null);
            if (!parentGraph || parentGraph === curr) break;
            addGraph(parentGraph);
            curr = parentGraph;
        }
    }
    return roots;
}

export function collectAccessibleGraphNodes(node, { fallbackGraph = null, resolveRootGraph = null } = {}) {
    const roots = collectGraphRoots(node, fallbackGraph, resolveRootGraph);
    const allNodes = [];
    const visitedGraphs = new Set();
    const seenNodes = new Set();

    const walk = (g) => {
        if (!g || typeof g !== "object" || visitedGraphs.has(g)) return;
        visitedGraphs.add(g);
        for (const n of extractGraphNodes(g)) {
            if (!n) continue;
            if (!seenNodes.has(n)) {
                seenNodes.add(n);
                allNodes.push(n);
            }
            if (n.subgraph) walk(n.subgraph);
            if (n.innerGraph) walk(n.innerGraph);
        }
    };

    for (const root of roots) walk(root);
    return allNodes;
}


export function resolveLiveTargetSocket(n) {
    if (!n) return "";
    const widgetVal = Array.isArray(n.widgets)
        ? n.widgets.find(w => w?.name === "target_socket")?.value
        : undefined;
    const raw = (widgetVal !== undefined && widgetVal !== null && String(widgetVal).trim() !== "")
        ? widgetVal
        : n.properties?.target_socket;
    const val = raw !== undefined && raw !== null ? String(raw).trim() : "";
    return UNBOUND_SOCKET_VALUES.has(val) ? "" : val;
}

export function resolveLipCompanionLane(n, { getSocketNodeForChannel = null } = {}) {
    if (!n) return null;
    const ts = resolveLiveTargetSocket(n);
    if (ts && typeof getSocketNodeForChannel === "function") {
        try {
            const sock = getSocketNodeForChannel(ts, n);
            if (sock) {
                if (sock._isDormant) return 0;
                const sockLane = sock.properties?.bus_lane;
                if (sockLane !== undefined && sockLane !== null && Number.isFinite(Number(sockLane))) {
                    return Number(sockLane);
                }
            }
        } catch (_) {}
    }
    const rawLane = n.properties?.bus_lane ?? n.lane;
    if (rawLane !== undefined && rawLane !== null && Number.isFinite(Number(rawLane))) {
        return Number(rawLane);
    }
    return null;
}

export function matchesLipCompanion(n, req) {
    if (!n || !req) return false;
    return (
        n.type === req.type ||
        n.comfyClass === req.type ||
        (Boolean(req.modId) && n._ssgModuleId === req.modId)
    );
}

export function isLipCompanionHardBypassed(n, { isNodeHardBypassed = null } = {}) {
    if (!n) return true;
    if (Number(n.mode) === 4) return true;
    if (typeof isNodeHardBypassed === "function") {
        try {
            if (isNodeHardBypassed(n)) return true;
        } catch (_) {}
    }
    return false;
}

export function diagnoseLipServiceCompanions(node, options = {}) {
    const nodes = collectAccessibleGraphNodes(node, options);
    const lipLane = resolveLipCompanionLane(node, options);
    const missing = [];
    const reasons = {};

    for (const req of LIP_SERVICE_REQUIRED_COMPANIONS) {
        const matched = nodes.filter(n => n && matchesLipCompanion(n, req));
        if (matched.length === 0) {
            missing.push(req.label);
            reasons[req.label] = "not found in graph or subgraphs";
            continue;
        }
        const activeCandidates = matched.filter(n => !isLipCompanionHardBypassed(n, options));
        if (activeCandidates.length === 0) {
            const allMode4 = matched.every(n => Number(n.mode) === 4);
            missing.push(req.label);
            reasons[req.label] = allMode4
                ? "bypassed (mode === 4)"
                : "socket hard-bypassed (isNodeHardBypassed)";
            continue;
        }
        if (lipLane === null || lipLane <= 0) continue;

        const matchesLaneOrUnscoped = activeCandidates.some(n => {
            const cLane = resolveLipCompanionLane(n, options);
            return cLane === null || cLane <= 0 || cLane === lipLane;
        });
        if (matchesLaneOrUnscoped) continue;

        // Avoid false lockout when a companion is active on the same graph/subgraph
        // purely due to a stale bus_lane / n.lane mismatch and no match exists on lipLane.
        if (activeCandidates.some(n => !node?.graph || !n.graph || n.graph === node.graph)) {
            continue;
        }
        const foundLanes = activeCandidates
            .map(n => resolveLipCompanionLane(n, options))
            .filter(l => l !== null);
        missing.push(req.label);
        reasons[req.label] = `lane mismatch (lip lane ${lipLane}, found ${foundLanes.join(",") || "unknown"})`;
    }

    return { missing, reasons };
}

export function getMissingLipServiceCompanions(node, options = {}) {
    return diagnoseLipServiceCompanions(node, options).missing;
}
