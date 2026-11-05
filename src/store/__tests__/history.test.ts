import { describe, it, expect } from 'vitest';
import { HistoryManager, GraphSnapshot } from '../history';

describe('HistoryManager (Undo / Redo Stack)', () => {
  it('initializes with empty past and future and reports canUndo/canRedo as false', () => {
    const history = new HistoryManager(10);
    expect(history.canUndo()).toBe(false);
    expect(history.canRedo()).toBe(false);
  });

  it('records snapshots and enables undo', () => {
    const history = new HistoryManager(10);
    const state0: GraphSnapshot = { nodes: [], edges: [] };
    const state1: GraphSnapshot = {
      nodes: [
        {
          id: 'node_1',
          position: { x: 0, y: 0 },
          data: { label: 'Start', type: 'start', inputs: [], outputs: [], config: {} },
        },
      ],
      edges: [],
    };

    history.push(state0);
    expect(history.canUndo()).toBe(true);
    expect(history.canRedo()).toBe(false);

    const undone = history.undo(state1);
    expect(undone).toEqual(state0);
    expect(history.canUndo()).toBe(false);
    expect(history.canRedo()).toBe(true);

    const redone = history.redo(state0);
    expect(redone).toEqual(state1);
    expect(history.canUndo()).toBe(true);
    expect(history.canRedo()).toBe(false);
  });

  it('clears future redo history when a new action is pushed', () => {
    const history = new HistoryManager(10);
    const s0: GraphSnapshot = { nodes: [], edges: [] };
    const s1: GraphSnapshot = {
      nodes: [{ id: 'n1', position: { x: 10, y: 10 }, data: { label: 'N1', type: 'start', inputs: [], outputs: [], config: {} } }],
      edges: [],
    };
    const s2: GraphSnapshot = {
      nodes: [{ id: 'n2', position: { x: 20, y: 20 }, data: { label: 'N2', type: 'end', inputs: [], outputs: [], config: {} } }],
      edges: [],
    };

    history.push(s0);
    history.undo(s1);
    expect(history.canRedo()).toBe(true);

    // Push new branch
    history.push(s2);
    expect(history.canRedo()).toBe(false);
  });

  it('bounds history size to maxDepth', () => {
    const history = new HistoryManager(3);
    for (let i = 0; i < 5; i++) {
      history.push({
        nodes: [{ id: `n_${i}`, position: { x: i, y: i }, data: { label: `N${i}`, type: 'start', inputs: [], outputs: [], config: {} } }],
        edges: [],
      });
    }

    // Since maxDepth is 3, we can only undo 3 times
    let count = 0;
    let curr: GraphSnapshot = { nodes: [], edges: [] };
    while (history.canUndo()) {
      const prev = history.undo(curr);
      if (prev) {
        curr = prev;
        count++;
      }
    }
    expect(count).toBe(3);
  });
});
