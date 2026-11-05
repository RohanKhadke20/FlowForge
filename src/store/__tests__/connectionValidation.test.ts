import { describe, it, expect, beforeEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';

describe('Audit A — Typed Port and Connection Validation', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
  });

  it('allows valid connections between compatible ports (any to string)', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');
    store.addNode('set', 'Set Node');

    const [startNode, setNode] = useWorkflowStore.getState().nodes;

    useWorkflowStore.getState().onConnect({
      source: startNode.id,
      sourceHandle: 'output',
      target: setNode.id,
      targetHandle: 'input',
    });

    const edges = useWorkflowStore.getState().edges;
    expect(edges.length).toBe(1);
    expect(edges[0].source).toBe(startNode.id);
    expect(edges[0].target).toBe(setNode.id);
  });

  it('rejects self-loops and logs a warning', () => {
    const store = useWorkflowStore.getState();
    store.addNode('set', 'Self Looper');
    const node = useWorkflowStore.getState().nodes[0];

    useWorkflowStore.getState().onConnect({
      source: node.id,
      sourceHandle: 'output',
      target: node.id,
      targetHandle: 'input',
    });

    expect(useWorkflowStore.getState().edges.length).toBe(0);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('self-loops are disallowed'))).toBe(true);
  });

  it('rejects duplicate edges between identical handles', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');
    store.addNode('end', 'End Node');

    const [startNode, endNode] = useWorkflowStore.getState().nodes;

    const connection = {
      source: startNode.id,
      sourceHandle: 'output',
      target: endNode.id,
      targetHandle: 'input',
    };

    useWorkflowStore.getState().onConnect(connection);
    expect(useWorkflowStore.getState().edges.length).toBe(1);

    // Attempt second connection
    useWorkflowStore.getState().onConnect(connection);
    expect(useWorkflowStore.getState().edges.length).toBe(1);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('duplicate edge already exists'))).toBe(true);
  });

  it('rejects connections with non-existent handles', () => {
    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Node');
    store.addNode('end', 'End Node');

    const [startNode, endNode] = useWorkflowStore.getState().nodes;

    useWorkflowStore.getState().onConnect({
      source: startNode.id,
      sourceHandle: 'non_existent_output',
      target: endNode.id,
      targetHandle: 'input',
    });

    expect(useWorkflowStore.getState().edges.length).toBe(0);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('has no output handle'))).toBe(true);
  });

  it('rejects port type mismatches when types are strictly incompatible', () => {
    // Insert node with custom strict types
    useWorkflowStore.setState({
      nodes: [
        {
          id: 'node_num',
          type: 'flowForgeNode',
          position: { x: 0, y: 0 },
          data: {
            label: 'Number Out',
            type: 'set',
            inputs: [],
            outputs: [{ name: 'out_num', port_type: 'number', required: true }],
            config: {},
          },
        },
        {
          id: 'node_str',
          type: 'flowForgeNode',
          position: { x: 200, y: 0 },
          data: {
            label: 'String In',
            type: 'set',
            inputs: [{ name: 'in_str', port_type: 'string', required: true }],
            outputs: [],
            config: {},
          },
        },
      ],
    });

    useWorkflowStore.getState().onConnect({
      source: 'node_num',
      sourceHandle: 'out_num',
      target: 'node_str',
      targetHandle: 'in_str',
    });

    expect(useWorkflowStore.getState().edges.length).toBe(0);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Port type mismatch'))).toBe(true);
  });
});
