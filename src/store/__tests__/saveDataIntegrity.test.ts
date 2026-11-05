import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';
import { apiClient } from '../../services/api';

describe('Audit B — Data Integrity, Stale Saves & Concurrent Protections', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
    vi.clearAllMocks();
  });

  it('rejects rapid concurrent saves while isSaving is true', async () => {
    let resolveSave: any;
    const savePromise = new Promise((resolve) => {
      resolveSave = resolve;
    });

    const updateSpy = vi.spyOn(apiClient, 'updateWorkflow').mockReturnValue(savePromise as any);

    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');

    // Trigger first save (in-flight)
    const firstSave = store.saveWorkflow();
    expect(useWorkflowStore.getState().isSaving).toBe(true);

    // Trigger rapid concurrent save
    await store.saveWorkflow();

    // Verify updateWorkflow only called once
    expect(updateSpy).toHaveBeenCalledTimes(1);

    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Save operation already in progress'))).toBe(true);

    // Resolve first save
    resolveSave({ active_version: 2 });
    await firstSave;
    expect(useWorkflowStore.getState().isSaving).toBe(false);
  });

  it('handles save network failure without losing dirty state', async () => {
    vi.spyOn(apiClient, 'updateWorkflow').mockRejectedValue(new Error('Disk I/O error'));

    const store = useWorkflowStore.getState();
    store.addNode('set', 'Set Node');
    expect(useWorkflowStore.getState().isDirty).toBe(true);

    await expect(store.saveWorkflow()).rejects.toThrow('Disk I/O error');

    // Data integrity check: isSaving must reset to false, isDirty must remain true
    expect(useWorkflowStore.getState().isSaving).toBe(false);
    expect(useWorkflowStore.getState().isDirty).toBe(true);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Failed to save workflow'))).toBe(true);
  });

  it('maintains dirty state correctly after undoing saved changes', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');

    useWorkflowStore.setState({ isDirty: false }); // simulate saved state
    expect(useWorkflowStore.getState().isDirty).toBe(false);

    // Make an edit
    store.addNode('end', 'End Node');
    expect(useWorkflowStore.getState().isDirty).toBe(true);

    // Undo edit
    store.undo();
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
    expect(useWorkflowStore.getState().isDirty).toBe(true); // marked dirty as graph layout changed from saved state
  });
});
