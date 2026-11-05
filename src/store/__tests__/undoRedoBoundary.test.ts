import { describe, it, expect, beforeEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';
import { WorkflowRunRecord } from '../../types/workflow';

describe('Audit C — Advanced Undo and Redo Boundaries', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
  });

  it('verifies that live execution updates NEVER enter the graph editing history', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');
    expect(useWorkflowStore.getState().canUndo).toBe(true);

    // Simulate real-time execution run state changes
    const mockRun: WorkflowRunRecord = {
      id: 'run_exec_live_1',
      workflow_id: 'wf_default',
      version_number: 1,
      status: 'RUNNING',
      trigger_source: 'manual',
      created_at: new Date().toISOString(),
      duration_ms: 120,
    };

    // Simulate polling update
    useWorkflowStore.setState({
      activeRun: mockRun,
      isExecuting: true,
      nodes: useWorkflowStore.getState().nodes.map((n) => ({
        ...n,
        data: { ...n.data, status: 'running' },
      })),
    });

    // Verify undo stack was not touched by execution status change
    store.undo();
    // Undoing should undo the actual node creation, returning canvas to empty
    expect(useWorkflowStore.getState().nodes.length).toBe(0);
  });

  it('handles rapid consecutive edits and undoes back to initial empty state', () => {
    const store = useWorkflowStore.getState();

    // 10 consecutive node additions
    for (let i = 0; i < 10; i++) {
      store.addNode('set', `Transform_${i}`);
    }
    expect(useWorkflowStore.getState().nodes.length).toBe(10);

    // Undo all 10
    for (let i = 0; i < 10; i++) {
      expect(useWorkflowStore.getState().canUndo).toBe(true);
      store.undo();
    }

    expect(useWorkflowStore.getState().nodes.length).toBe(0);
    expect(useWorkflowStore.getState().canUndo).toBe(false);
    expect(useWorkflowStore.getState().canRedo).toBe(true);

    // Redo all 10
    for (let i = 0; i < 10; i++) {
      expect(useWorkflowStore.getState().canRedo).toBe(true);
      store.redo();
    }
    expect(useWorkflowStore.getState().nodes.length).toBe(10);
    expect(useWorkflowStore.getState().canRedo).toBe(false);
  });
});
