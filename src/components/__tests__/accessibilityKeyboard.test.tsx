import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { AppLayout } from '../layout/AppLayout';
import { useWorkflowStore } from '../../store/workflowStore';

describe('Audit E — Accessibility & Keyboard Interactions', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
  });

  it('triggers saveWorkflow on Ctrl+S shortcut', async () => {
    const saveSpy = vi.fn().mockResolvedValue(undefined);
    useWorkflowStore.setState({ saveWorkflow: saveSpy });

    render(<AppLayout />);

    fireEvent.keyDown(window, { key: 's', ctrlKey: true });
    expect(saveSpy).toHaveBeenCalledTimes(1);
  });

  it('triggers undo on Ctrl+Z and redo on Ctrl+Shift+Z', () => {
    const undoSpy = vi.fn();
    const redoSpy = vi.fn();
    useWorkflowStore.setState({ undo: undoSpy, redo: redoSpy, isExecuting: false });

    render(<AppLayout />);

    fireEvent.keyDown(window, { key: 'z', ctrlKey: true, shiftKey: false });
    expect(undoSpy).toHaveBeenCalledTimes(1);

    fireEvent.keyDown(window, { key: 'z', ctrlKey: true, shiftKey: true });
    expect(redoSpy).toHaveBeenCalledTimes(1);
  });

  it('triggers Escape to clear selected node and edge', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node', { x: 0, y: 0 });
    const nodeId = useWorkflowStore.getState().nodes[0].id;

    useWorkflowStore.getState().selectNode(nodeId);
    expect(useWorkflowStore.getState().selectedNodeId).toBe(nodeId);

    render(<AppLayout />);

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(useWorkflowStore.getState().selectedNodeId).toBeNull();
  });

  it('deletes selected node on Delete key when focus is outside inputs', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Node to Delete', { x: 0, y: 0 });
    const nodeId = useWorkflowStore.getState().nodes[0].id;
    store.selectNode(nodeId);

    render(<AppLayout />);

    fireEvent.keyDown(window, { key: 'Delete' });
    expect(useWorkflowStore.getState().nodes.length).toBe(0);
  });

  it('preserves node when Delete key is pressed inside an input field', () => {
    const store = useWorkflowStore.getState();
    store.addNode('set', 'Set Variables', { x: 0, y: 0 });
    const nodeId = useWorkflowStore.getState().nodes[0].id;
    store.selectNode(nodeId);

    render(<AppLayout />);

    // Target an input inside inspector
    const input = screen.getByDisplayValue('Set Variables');
    input.focus();

    fireEvent.keyDown(input, { key: 'Delete' });
    // Node should still exist because typing in input must not trigger graph deletion
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
  });

  it('displays readable textual status badges alongside color indicators', () => {
    useWorkflowStore.getState().addNode('start', 'Status Test Node', { x: 0, y: 0 });
    useWorkflowStore.setState((s) => ({
      nodes: s.nodes.map((n, idx) => (idx === 0 ? { ...n, data: { ...n.data, status: 'running' } } : n)),
    }));

    render(<AppLayout />);

    // Text status chip must be rendered for accessibility (not relying solely on color)
    expect(screen.getByText('Running')).toBeInTheDocument();
  });
});
