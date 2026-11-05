import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';
import { apiClient } from '../../services/api';
import { WorkflowResponseDTO } from '../../types/workflow';

describe('Workflow Persistence, Serialization and History Integration', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
    vi.clearAllMocks();
  });

  it('serializes graph cleanly and calls updateWorkflow on save', async () => {
    const mockSaveResponse: WorkflowResponseDTO = {
      metadata: {
        id: 'wf_proj_1',
        name: 'Customer Pipeline',
        description: 'Auto ingest and filter',
        created_at: '2026-11-04T00:00:00Z',
        updated_at: '2026-11-04T00:00:00Z',
        is_archived: false,
      },
      active_version: 2,
      graph: {
        schema_version: '1.0.0',
        nodes: [],
        edges: [],
      },
    };

    const updateSpy = vi.spyOn(apiClient, 'updateWorkflow').mockResolvedValue(mockSaveResponse);

    const store = useWorkflowStore.getState();
    store.setWorkflowMeta('wf_proj_1', 'Customer Pipeline', 'Auto ingest and filter');
    store.addNode('start', 'Start Entry', { x: 50, y: 100 });
    store.addNode('end', 'End Terminal', { x: 300, y: 100 });

    expect(useWorkflowStore.getState().isDirty).toBe(true);

    await useWorkflowStore.getState().saveWorkflow();

    expect(updateSpy).toHaveBeenCalledWith(
      'wf_proj_1',
      expect.objectContaining({
        name: 'Customer Pipeline',
        description: 'Auto ingest and filter',
        graph: expect.objectContaining({
          schema_version: '1.0.0',
          nodes: expect.arrayContaining([
            expect.objectContaining({ type: 'start', position: { x: 50, y: 100 } }),
            expect.objectContaining({ type: 'end', position: { x: 300, y: 100 } }),
          ]),
        }),
      })
    );

    expect(useWorkflowStore.getState().isDirty).toBe(false);
    expect(useWorkflowStore.getState().activeVersion).toBe(2);
  });

  it('loads workflow from backend, populates canvas and preserves layout', async () => {
    const mockLoadedWorkflow: WorkflowResponseDTO = {
      metadata: {
        id: 'wf_loaded_99',
        name: 'Production Pipeline',
        description: 'Loaded from persistence',
        created_at: '2026-11-04T00:00:00Z',
        updated_at: '2026-11-04T00:00:00Z',
        is_archived: false,
      },
      active_version: 3,
      graph: {
        schema_version: '1.0.0',
        nodes: [
          {
            id: 'n_start',
            type: 'start',
            label: 'Start Node',
            position: { x: 120, y: 240 },
            inputs: [],
            outputs: [{ name: 'output', port_type: 'any', required: true }],
            config: { default_payload: { active: true } },
          },
          {
            id: 'n_end',
            type: 'end',
            label: 'End Node',
            position: { x: 500, y: 240 },
            inputs: [{ name: 'input', port_type: 'any', required: false }],
            outputs: [{ name: 'result', port_type: 'any', required: true }],
            config: {},
          },
        ],
        edges: [
          {
            id: 'edge_1',
            source: 'n_start',
            source_handle: 'output',
            target: 'n_end',
            target_handle: 'input',
          },
        ],
      },
    };

    vi.spyOn(apiClient, 'getWorkflow').mockResolvedValue(mockLoadedWorkflow);

    await useWorkflowStore.getState().loadWorkflow('wf_loaded_99');

    const state = useWorkflowStore.getState();
    expect(state.workflowId).toBe('wf_loaded_99');
    expect(state.workflowName).toBe('Production Pipeline');
    expect(state.nodes.length).toBe(2);
    expect(state.nodes[0].position).toEqual({ x: 120, y: 240 });
    expect(state.nodes[1].position).toEqual({ x: 500, y: 240 });
    expect(state.edges.length).toBe(1);
    expect(state.edges[0].source).toBe('n_start');
    expect(state.edges[0].target).toBe('n_end');
    expect(state.isDirty).toBe(false);
  });

  it('supports undo and redo for node additions, mutations and deletions', () => {
    const store = useWorkflowStore.getState();
    expect(store.canUndo).toBe(false);

    // 1. Add node
    store.addNode('start', 'Start Node', { x: 10, y: 10 });
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
    expect(useWorkflowStore.getState().canUndo).toBe(true);

    const firstNodeId = useWorkflowStore.getState().nodes[0].id;

    // 2. Add second node
    store.addNode('end', 'End Node', { x: 200, y: 10 });
    expect(useWorkflowStore.getState().nodes.length).toBe(2);

    // 3. Undo addition of second node
    useWorkflowStore.getState().undo();
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
    expect(useWorkflowStore.getState().nodes[0].id).toBe(firstNodeId);
    expect(useWorkflowStore.getState().canRedo).toBe(true);

    // 4. Redo addition
    useWorkflowStore.getState().redo();
    expect(useWorkflowStore.getState().nodes.length).toBe(2);

    // 5. Delete first node
    useWorkflowStore.getState().deleteNode(firstNodeId);
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
    expect(useWorkflowStore.getState().nodes[0].data.type).toBe('end');

    // 6. Undo deletion
    useWorkflowStore.getState().undo();
    expect(useWorkflowStore.getState().nodes.length).toBe(2);
  });
});
