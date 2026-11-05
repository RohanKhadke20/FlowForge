import { create } from 'zustand';
import {
  Node,
  Edge,
  OnNodesChange,
  OnEdgesChange,
  OnConnect,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
  Connection,
} from '@xyflow/react';
import {
  FlowForgeNodeData,
  BackendStatus,
  WorkflowRunRecord,
  ValidationResponse,
  WorkflowMetadata,
  WorkflowGraphDTO,
  PortDefinition,
} from '../types/workflow';
import { apiClient } from '../services/api';
import { HistoryManager } from './history';

export interface SystemLog {
  id: string;
  timestamp: string;
  level: 'info' | 'warn' | 'error' | 'debug';
  message: string;
}

const historyManager = new HistoryManager(50);

// Default port definitions matching the exact 5 Stage 2 built-in node handlers
export const DEFAULT_NODE_PORT_CONTRACTS: Record<
  string,
  { inputs: PortDefinition[]; outputs: PortDefinition[]; defaultLabel: string }
> = {
  start: {
    defaultLabel: 'Start Entry',
    inputs: [
      {
        name: 'trigger_data',
        port_type: 'any',
        description: 'External trigger payload passed to workflow',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'output',
        port_type: 'any',
        description: 'Initial workflow execution payload',
        required: true,
      },
    ],
  },
  set: {
    defaultLabel: 'Set / Transform',
    inputs: [
      {
        name: 'input',
        port_type: 'any',
        description: 'Source data payload to transform',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'output',
        port_type: 'any',
        description: 'Transformed output data payload',
        required: true,
      },
    ],
  },
  condition: {
    defaultLabel: 'Condition Branch',
    inputs: [
      {
        name: 'value_a',
        port_type: 'any',
        description: 'Primary value to test',
        required: true,
      },
      {
        name: 'value_b',
        port_type: 'any',
        description: 'Comparison baseline',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'true',
        port_type: 'any',
        description: 'Emitted if condition evaluates to true',
        required: false,
      },
      {
        name: 'false',
        port_type: 'any',
        description: 'Emitted if condition evaluates to false',
        required: false,
      },
    ],
  },
  merge: {
    defaultLabel: 'Merge Streams',
    inputs: [
      { name: 'in_1', port_type: 'any', description: 'First input stream', required: false },
      { name: 'in_2', port_type: 'any', description: 'Second input stream', required: false },
      { name: 'in_3', port_type: 'any', description: 'Third input stream', required: false },
    ],
    outputs: [
      { name: 'merged', port_type: 'any', description: 'Consolidated output', required: true },
    ],
  },
  end: {
    defaultLabel: 'End Terminal',
    inputs: [
      {
        name: 'input',
        port_type: 'any',
        description: 'Final workflow output payload',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'result',
        port_type: 'any',
        description: 'Final workflow execution result',
        required: true,
      },
    ],
  },
  python_script: {
    defaultLabel: 'Python Script',
    inputs: [
      {
        name: 'input',
        port_type: 'any',
        description: 'Payload passed as input dictionary to main(inputs)',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'output',
        port_type: 'any',
        description: 'Dictionary returned by main(inputs)',
        required: true,
      },
    ],
  },
  javascript_script: {
    defaultLabel: 'JavaScript Script',
    inputs: [
      {
        name: 'input',
        port_type: 'any',
        description: 'Payload passed as input object to main(inputs)',
        required: false,
      },
    ],
    outputs: [
      {
        name: 'output',
        port_type: 'any',
        description: 'Object returned by main(inputs)',
        required: true,
      },
    ],
  },
};

interface WorkflowState {
  workflowId: string;
  workflowName: string;
  workflowDescription: string;
  isDirty: boolean;
  isSaving: boolean;
  activeVersion: number;
  availableWorkflows: WorkflowMetadata[];
  isWorkflowsModalOpen: boolean;

  nodes: Node<FlowForgeNodeData>[];
  edges: Edge[];
  selectedNodeId: string | null;
  selectedEdgeId: string | null;
  isInspectorOpen: boolean;
  isLogDrawerOpen: boolean;
  activeDrawerTab: 'logs' | 'validation' | 'history' | 'outputs';
  backendStatus: BackendStatus;
  systemLogs: SystemLog[];

  // Undo / Redo
  canUndo: boolean;
  canRedo: boolean;

  // Validation & Execution state
  validationResult: ValidationResponse | null;
  activeRunId: string | null;
  isExecuting: boolean;
  activeRun: WorkflowRunRecord | null;
  runHistory: WorkflowRunRecord[];

  // Actions
  setWorkflowMeta: (id: string, name: string, description?: string) => void;
  onNodesChange: OnNodesChange<Node<FlowForgeNodeData>>;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;
  addNode: (type: string, label?: string, position?: { x: number; y: number }) => void;
  deleteNode: (nodeId: string) => void;
  deleteEdge: (edgeId: string) => void;
  deleteSelectedElements: () => void;
  selectNode: (nodeId: string | null) => void;
  selectEdge: (edgeId: string | null) => void;
  updateNodeConfig: (nodeId: string, config: Record<string, unknown>) => void;
  updateNodeLabel: (nodeId: string, label: string) => void;
  toggleInspector: () => void;
  toggleLogDrawer: () => void;
  setActiveDrawerTab: (tab: 'logs' | 'validation' | 'history' | 'outputs') => void;
  setBackendStatus: (status: Partial<BackendStatus>) => void;
  addLog: (level: SystemLog['level'], message: string) => void;
  clearWorkflow: () => void;
  toggleWorkflowsModal: (open?: boolean) => void;

  // History Actions
  undo: () => void;
  redo: () => void;

  // Persistence Actions
  saveWorkflow: () => Promise<void>;
  loadWorkflow: (workflowId: string) => Promise<void>;
  createWorkflow: (name: string, description?: string) => Promise<string>;
  refreshWorkflowsList: () => Promise<void>;

  // Execution actions
  validateCurrentGraph: () => Promise<ValidationResponse>;
  startExecution: (inputs?: Record<string, unknown>) => Promise<void>;
  cancelExecution: () => Promise<void>;
  fetchRunHistory: () => Promise<void>;
}

export const useWorkflowStore = create<WorkflowState>((set, get) => ({
  workflowId: 'wf_default',
  workflowName: 'Untitled Workflow',
  workflowDescription: 'A deterministic local automation graph',
  isDirty: false,
  isSaving: false,
  activeVersion: 1,
  availableWorkflows: [],
  isWorkflowsModalOpen: false,

  nodes: [],
  edges: [],
  selectedNodeId: null,
  selectedEdgeId: null,
  isInspectorOpen: true,
  isLogDrawerOpen: false,
  activeDrawerTab: 'logs',
  backendStatus: {
    connected: false,
    port: 8008,
  },
  systemLogs: [
    {
      id: 'log_init',
      timestamp: new Date().toLocaleTimeString(),
      level: 'info',
      message: 'FlowForge Workstation initialized. Ready.',
    },
  ],

  canUndo: false,
  canRedo: false,

  validationResult: null,
  activeRunId: null,
  isExecuting: false,
  activeRun: null,
  runHistory: [],

  setWorkflowMeta: (id, name, description = '') => {
    set({
      workflowId: id,
      workflowName: name,
      workflowDescription: description,
      isDirty: true,
    });
  },

  onNodesChange: (changes) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;

    // Check if any change actually mutates position or removes nodes
    const hasPositionOrRemove = changes.some(
      (c) => (c.type === 'position' && !c.dragging) || c.type === 'remove'
    );

    if (hasPositionOrRemove) {
      historyManager.push({ nodes: prevNodes, edges: prevEdges });
    }

    const nextNodes = applyNodeChanges(changes, prevNodes);
    set({
      nodes: nextNodes,
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });
  },

  onEdgesChange: (changes) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;

    const hasRemove = changes.some((c) => c.type === 'remove');
    if (hasRemove) {
      historyManager.push({ nodes: prevNodes, edges: prevEdges });
    }

    const nextEdges = applyEdgeChanges(changes, prevEdges);
    set({
      edges: nextEdges,
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });
  },

  onConnect: (connection: Connection) => {
    if (!connection.source || !connection.target) return;

    // Disallow self-loops
    if (connection.source === connection.target) {
      get().addLog('warn', `Rejected connection: self-loops are disallowed on '${connection.source}'.`);
      return;
    }

    const sourceNode = get().nodes.find((n) => n.id === connection.source);
    const targetNode = get().nodes.find((n) => n.id === connection.target);

    if (!sourceNode || !targetNode) {
      get().addLog('warn', `Rejected connection: missing endpoint nodes (${connection.source} -> ${connection.target}).`);
      return;
    }

    // Port handle existence & type compatibility validation
    const sourceHandle = connection.sourceHandle || (sourceNode.data.outputs?.[0]?.name ?? '');
    const targetHandle = connection.targetHandle || (targetNode.data.inputs?.[0]?.name ?? '');

    const sourcePort = sourceNode.data.outputs?.find((p) => p.name === sourceHandle);
    const targetPort = targetNode.data.inputs?.find((p) => p.name === targetHandle);

    if (sourceNode.data.outputs && sourceNode.data.outputs.length > 0 && !sourcePort) {
      get().addLog('warn', `Rejected connection: source node '${sourceNode.id}' has no output handle '${sourceHandle}'.`);
      return;
    }

    if (targetNode.data.inputs && targetNode.data.inputs.length > 0 && !targetPort) {
      get().addLog('warn', `Rejected connection: target node '${targetNode.id}' has no input handle '${targetHandle}'.`);
      return;
    }

    // Type compatibility checking
    if (sourcePort && targetPort) {
      const isCompatible =
        sourcePort.port_type === 'any' ||
        targetPort.port_type === 'any' ||
        sourcePort.port_type === targetPort.port_type;

      if (!isCompatible) {
        get().addLog(
          'warn',
          `Rejected connection: Port type mismatch. Cannot connect ${sourcePort.port_type} ('${sourceNode.id}.${sourceHandle}') to ${targetPort.port_type} ('${targetNode.id}.${targetHandle}').`
        );
        return;
      }
    }

    // Disallow duplicate edges
    const exists = get().edges.some(
      (e) =>
        e.source === connection.source &&
        e.target === connection.target &&
        e.sourceHandle === connection.sourceHandle &&
        e.targetHandle === connection.targetHandle
    );

    if (exists) {
      get().addLog('warn', `Rejected connection: duplicate edge already exists between ${connection.source} and ${connection.target}.`);
      return;
    }

    const prevNodes = get().nodes;
    const prevEdges = get().edges;
    historyManager.push({ nodes: prevNodes, edges: prevEdges });

    const newEdge: Edge = {
      ...connection,
      id: `edge_${Date.now().toString(36)}_${Math.random().toString(36).substring(2, 6)}`,
      type: 'flowForgeEdge',
      animated: false,
    };

    set({
      edges: addEdge(newEdge, get().edges),
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });

    get().addLog('info', `Connected '${connection.source}' -> '${connection.target}'.`);
  },

  addNode: (type, label, position) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;
    historyManager.push({ nodes: prevNodes, edges: prevEdges });

    const contract = DEFAULT_NODE_PORT_CONTRACTS[type] || {
      inputs: [{ name: 'input', port_type: 'any', required: true }],
      outputs: [{ name: 'output', port_type: 'any', required: true }],
      defaultLabel: type.toUpperCase(),
    };

    const id = `${type}_${Date.now().toString(36)}`;
    const finalLabel = label || contract.defaultLabel;
    const finalPos = position || {
      x: 180 + (get().nodes.length % 5) * 50,
      y: 120 + (get().nodes.length % 5) * 50,
    };

    let defaultConfig: Record<string, unknown> = {};
    if (type === 'python_script') {
      defaultConfig = {
        code: 'def main(inputs):\n    # Custom Python logic\n    val = inputs.get("input", {})\n    return {"result": val}\n',
        entrypoint: 'main',
        timeout_seconds: 5.0,
      };
    } else if (type === 'javascript_script') {
      defaultConfig = {
        code: 'function main(inputs) {\n    // Custom JavaScript logic\n    const val = inputs.input || {};\n    return { result: val };\n}\n',
        entrypoint: 'main',
        timeout_seconds: 5.0,
      };
    }

    const newNode: Node<FlowForgeNodeData> = {
      id,
      type: 'flowForgeNode',
      position: finalPos,
      data: {
        label: finalLabel,
        type,
        inputs: contract.inputs,
        outputs: contract.outputs,
        config: defaultConfig,
        status: 'idle',
      },
    };

    set({
      nodes: [...get().nodes, newNode],
      selectedNodeId: id,
      selectedEdgeId: null,
      isInspectorOpen: true,
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });

    get().addLog('info', `Added node '${finalLabel}' (${type}) to graph.`);
  },

  deleteNode: (nodeId) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;
    historyManager.push({ nodes: prevNodes, edges: prevEdges });

    const nextNodes = prevNodes.filter((n) => n.id !== nodeId);
    const nextEdges = prevEdges.filter((e) => e.source !== nodeId && e.target !== nodeId);

    set({
      nodes: nextNodes,
      edges: nextEdges,
      selectedNodeId: get().selectedNodeId === nodeId ? null : get().selectedNodeId,
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });

    get().addLog('info', `Deleted node '${nodeId}' and connected edges.`);
  },

  deleteEdge: (edgeId) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;
    historyManager.push({ nodes: prevNodes, edges: prevEdges });

    const nextEdges = prevEdges.filter((e) => e.id !== edgeId);
    set({
      edges: nextEdges,
      selectedEdgeId: get().selectedEdgeId === edgeId ? null : get().selectedEdgeId,
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });

    get().addLog('info', `Deleted edge '${edgeId}'.`);
  },

  deleteSelectedElements: () => {
    const selectedNodeId = get().selectedNodeId;
    const selectedEdgeId = get().selectedEdgeId;

    if (selectedNodeId) {
      get().deleteNode(selectedNodeId);
    } else if (selectedEdgeId) {
      get().deleteEdge(selectedEdgeId);
    }
  },

  selectNode: (nodeId) => {
    set({
      selectedNodeId: nodeId,
      selectedEdgeId: null,
      isInspectorOpen: nodeId ? true : get().isInspectorOpen,
    });
  },

  selectEdge: (edgeId) => {
    set({
      selectedEdgeId: edgeId,
      selectedNodeId: null,
    });
  },

  updateNodeConfig: (nodeId, config) => {
    const prevNodes = get().nodes;
    const prevEdges = get().edges;
    historyManager.push({ nodes: prevNodes, edges: prevEdges });

    set({
      nodes: get().nodes.map((n) =>
        n.id === nodeId
          ? { ...n, data: { ...n.data, config: { ...n.data.config, ...config } } }
          : n
      ),
      isDirty: true,
      canUndo: historyManager.canUndo(),
      canRedo: historyManager.canRedo(),
    });
  },

  updateNodeLabel: (nodeId, label) => {
    set({
      nodes: get().nodes.map((n) =>
        n.id === nodeId ? { ...n, data: { ...n.data, label } } : n
      ),
      isDirty: true,
    });
  },

  toggleInspector: () => set({ isInspectorOpen: !get().isInspectorOpen }),
  toggleLogDrawer: () => set({ isLogDrawerOpen: !get().isLogDrawerOpen }),
  setActiveDrawerTab: (tab) => set({ activeDrawerTab: tab, isLogDrawerOpen: true }),

  setBackendStatus: (status) =>
    set({
      backendStatus: { ...get().backendStatus, ...status },
    }),

  addLog: (level, message) => {
    const newLog: SystemLog = {
      id: `log_${Date.now()}_${Math.random().toString(36).substring(2, 5)}`,
      timestamp: new Date().toLocaleTimeString(),
      level,
      message,
    };
    set({ systemLogs: [newLog, ...get().systemLogs].slice(0, 200) });
  },

  clearWorkflow: () => {
    historyManager.clear();
    set({
      nodes: [],
      edges: [],
      selectedNodeId: null,
      selectedEdgeId: null,
      isDirty: false,
      canUndo: false,
      canRedo: false,
      validationResult: null,
    });
    get().addLog('info', 'Canvas cleared.');
  },

  toggleWorkflowsModal: (open) => {
    const nextState = open !== undefined ? open : !get().isWorkflowsModalOpen;
    set({ isWorkflowsModalOpen: nextState });
    if (nextState) {
      get().refreshWorkflowsList();
    }
  },

  // History Actions
  undo: () => {
    const currentSnapshot = { nodes: get().nodes, edges: get().edges };
    const previousSnapshot = historyManager.undo(currentSnapshot);
    if (previousSnapshot) {
      set({
        nodes: previousSnapshot.nodes,
        edges: previousSnapshot.edges,
        isDirty: true,
        canUndo: historyManager.canUndo(),
        canRedo: historyManager.canRedo(),
      });
      get().addLog('info', 'Action undone (Ctrl+Z).');
    }
  },

  redo: () => {
    const currentSnapshot = { nodes: get().nodes, edges: get().edges };
    const nextSnapshot = historyManager.redo(currentSnapshot);
    if (nextSnapshot) {
      set({
        nodes: nextSnapshot.nodes,
        edges: nextSnapshot.edges,
        isDirty: true,
        canUndo: historyManager.canUndo(),
        canRedo: historyManager.canRedo(),
      });
      get().addLog('info', 'Action redone (Ctrl+Shift+Z).');
    }
  },

  // Persistence Actions
  saveWorkflow: async () => {
    if (get().isSaving) {
      get().addLog('warn', 'Save operation already in progress. Ignoring duplicate request.');
      return;
    }

    const { workflowId, workflowName, workflowDescription, nodes, edges } = get();
    set({ isSaving: true });
    try {
      const graphDTO: WorkflowGraphDTO = {
        schema_version: '1.0.0',
        nodes: nodes.map((n) => ({
          id: n.id,
          type: n.data.type,
          label: n.data.label,
          position: { x: n.position.x, y: n.position.y },
          inputs: n.data.inputs || [],
          outputs: n.data.outputs || [],
          config: n.data.config || {},
        })),
        edges: edges.map((e) => ({
          id: e.id,
          source: e.source,
          source_handle: e.sourceHandle || '',
          target: e.target,
          target_handle: e.targetHandle || '',
        })),
      };

      const res = await apiClient.updateWorkflow(workflowId, {
        name: workflowName,
        description: workflowDescription,
        graph: graphDTO,
      });

      // Guard against stale response if another save was issued
      if (get().workflowId === workflowId) {
        set({
          isDirty: false,
          isSaving: false,
          activeVersion: res.active_version,
        });
      } else {
        set({ isSaving: false });
      }

      get().addLog('info', `Workflow '${workflowName}' (v${res.active_version}) saved successfully.`);
    } catch (err: any) {
      set({ isSaving: false });
      const msg = err.message || 'Unknown error while saving';
      get().addLog('error', `Failed to save workflow: ${msg}`);
      throw err;
    }
  },

  loadWorkflow: async (id: string) => {
    try {
      get().addLog('info', `Loading workflow '${id}'...`);
      const wf = await apiClient.getWorkflow(id);
      historyManager.clear();

      const nodes: Node<FlowForgeNodeData>[] = wf.graph.nodes.map((n) => ({
        id: n.id,
        type: 'flowForgeNode',
        position: { x: n.position.x, y: n.position.y },
        data: {
          label: n.label,
          type: n.type,
          inputs: n.inputs,
          outputs: n.outputs,
          config: n.config,
          status: 'idle',
        },
      }));

      const edges: Edge[] = wf.graph.edges.map((e) => ({
        id: e.id,
        source: e.source,
        sourceHandle: e.source_handle,
        target: e.target,
        targetHandle: e.target_handle,
        type: 'flowForgeEdge',
        animated: false,
      }));

      set({
        workflowId: wf.metadata.id,
        workflowName: wf.metadata.name,
        workflowDescription: wf.metadata.description || '',
        nodes,
        edges,
        activeVersion: wf.active_version,
        isDirty: false,
        canUndo: false,
        canRedo: false,
        selectedNodeId: null,
        selectedEdgeId: null,
        isWorkflowsModalOpen: false,
      });

      get().addLog('info', `Workflow '${wf.metadata.name}' loaded (v${wf.active_version}).`);
    } catch (err: any) {
      const msg = err.message || 'Unknown error';
      get().addLog('error', `Failed to load workflow '${id}': ${msg}`);
      throw err;
    }
  },

  createWorkflow: async (name: string, description = '') => {
    try {
      const created = await apiClient.createWorkflow(name, description, {
        schema_version: '1.0.0',
        nodes: [],
        edges: [],
      });
      await get().loadWorkflow(created.metadata.id);
      return created.metadata.id;
    } catch (err: any) {
      get().addLog('error', `Failed to create workflow: ${err.message}`);
      throw err;
    }
  },

  refreshWorkflowsList: async () => {
    try {
      const list = await apiClient.listWorkflows();
      set({ availableWorkflows: list });
    } catch (err: any) {
      get().addLog('error', `Failed to list workflows: ${err.message}`);
    }
  },

  // Execution actions
  validateCurrentGraph: async () => {
    const { workflowId, nodes, edges } = get();
    get().addLog('info', `Validating graph for workflow '${workflowId}'...`);

    const graphDTO: WorkflowGraphDTO = {
      schema_version: '1.0.0',
      nodes: nodes.map((n) => ({
        id: n.id,
        type: n.data.type,
        label: n.data.label,
        position: { x: n.position.x, y: n.position.y },
        inputs: n.data.inputs || [],
        outputs: n.data.outputs || [],
        config: n.data.config || {},
      })),
      edges: edges.map((e) => ({
        id: e.id,
        source: e.source,
        source_handle: e.sourceHandle || '',
        target: e.target,
        target_handle: e.targetHandle || '',
      })),
    };

    try {
      const res = await apiClient.validateWorkflow(workflowId, graphDTO);
      set({ validationResult: res });
      if (res.is_valid) {
        get().addLog('info', `Graph validation succeeded. Topological order: [${res.topological_order.join(' -> ')}]`);
      } else {
        const errorDetails = res.errors.map((e) => `${e.code}: ${e.message}`).join('; ');
        get().addLog('error', `Graph validation failed with ${res.errors.length} error(s): ${errorDetails}`);
        set({ activeDrawerTab: 'validation', isLogDrawerOpen: true });
      }
      return res;
    } catch (err: any) {
      get().addLog('error', `Validation call failed: ${err.message}`);
      throw err;
    }
  },

  startExecution: async (inputs = {}) => {
    const { workflowId } = get();
    get().addLog('info', `Validating and starting execution for workflow '${workflowId}'...`);

    // Run preliminary validation
    let validation: ValidationResponse;
    try {
      validation = await get().validateCurrentGraph();
      if (!validation.is_valid) {
        get().addLog('error', 'Execution aborted: graph validation failed.');
        set({ isExecuting: false });
        return;
      }
    } catch {
      get().addLog('error', 'Execution aborted: validation call failed.');
      set({ isExecuting: false });
      return;
    }

    // Reset node statuses to 'ready'
    set({
      isExecuting: true,
      activeRun: null,
      nodes: get().nodes.map((n) => ({
        ...n,
        data: { ...n.data, status: 'ready' },
      })),
      activeDrawerTab: 'logs',
      isLogDrawerOpen: true,
    });

    try {
      const startRes = await apiClient.startRun(workflowId, inputs);
      set({ activeRunId: startRes.run_id });
      get().addLog('info', `Run queued with ID: ${startRes.run_id}`);

      let pollInterval: any = null;

      const pollExecution = async () => {
        try {
          const run = await apiClient.getRun(startRes.run_id);
          const nodeRuns = await apiClient.getRunNodes(startRes.run_id);

          // Update individual node states
          const statusMap = new Map(nodeRuns.map((nr) => [nr.node_id, nr.status]));
          set({
            activeRun: run,
            nodes: get().nodes.map((n) => ({
              ...n,
              data: {
                ...n.data,
                status: statusMap.get(n.id) || n.data.status,
              },
            })),
          });

          if (['COMPLETED', 'FAILED', 'CANCELLED', 'TIMED_OUT'].includes(run.status)) {
            if (pollInterval) clearInterval(pollInterval);
            set({ isExecuting: false });
            get().addLog(
              run.status === 'COMPLETED' ? 'info' : 'error',
              `Workflow run ${run.id} finished with status: ${run.status}`
            );
            get().fetchRunHistory();
          }
        } catch {
          if (pollInterval) clearInterval(pollInterval);
          set({ isExecuting: false });
        }
      };

      await pollExecution();

      // If execution hasn't finished in the initial poll, loop until terminal
      if (get().isExecuting) {
        pollInterval = setInterval(pollExecution, 100);
        // Wait until completion so callers awaiting startExecution see final status
        while (get().isExecuting) {
          await new Promise((r) => setTimeout(r, 50));
        }
      }
    } catch (err: any) {
      set({
        isExecuting: false,
        nodes: get().nodes.map((n) => ({
          ...n,
          data: { ...n.data, status: 'failed' },
        })),
      });
      get().addLog('error', `Execution failed: ${err.message}`);
    }
  },

  cancelExecution: async () => {
    const { activeRunId } = get();
    if (!activeRunId) return;

    get().addLog('warn', `Cancelling execution for run '${activeRunId}'...`);
    try {
      await apiClient.cancelRun(activeRunId);
      set({ isExecuting: false });
      get().addLog('info', `Cancellation signal delivered. Run '${activeRunId}' marked cancelled.`);
    } catch (err: any) {
      set({ isExecuting: false });
      get().addLog('error', `Failed to cancel run: ${err.message}`);
    }
  },

  fetchRunHistory: async () => {
    const { workflowId } = get();
    try {
      const history = await apiClient.listWorkflowRuns(workflowId);
      set({ runHistory: history });
    } catch (err: any) {
      get().addLog('warn', `Failed to fetch run history: ${err.message}`);
    }
  },
}));
