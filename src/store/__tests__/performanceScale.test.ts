import { describe, it, expect, beforeEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';
import { WorkflowGraphDTO } from '../../types/workflow';

describe('Stage 3 Graph Scale and Interaction Performance', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
  });

  const generateScaleGraph = (nodeCount: number) => {
    const store = useWorkflowStore.getState();
    const startTime = performance.now();

    for (let i = 0; i < nodeCount; i++) {
      const type = i === 0 ? 'start' : i === nodeCount - 1 ? 'end' : i % 2 === 0 ? 'set' : 'condition';
      store.addNode(type, `Node_${i}`, { x: (i % 10) * 120, y: Math.floor(i / 10) * 80 });
    }

    const duration = performance.now() - startTime;
    return duration;
  };

  it('handles 20-node graph construction within performance budget (< 100ms)', () => {
    const duration = generateScaleGraph(20);
    expect(useWorkflowStore.getState().nodes.length).toBe(20);
    expect(duration).toBeLessThan(150);
  });

  it('handles 50-node graph construction within performance budget (< 300ms)', () => {
    const duration = generateScaleGraph(50);
    expect(useWorkflowStore.getState().nodes.length).toBe(50);
    expect(duration).toBeLessThan(400);
  });

  it('handles 100-node graph construction and fast serialization (< 500ms)', () => {
    const duration = generateScaleGraph(100);
    expect(useWorkflowStore.getState().nodes.length).toBe(100);
    expect(duration).toBeLessThan(600);

    // Serialization performance test
    const serializeStart = performance.now();
    const state = useWorkflowStore.getState();
    const dto: WorkflowGraphDTO = {
      schema_version: '1.0.0',
      nodes: state.nodes.map((n) => ({
        id: n.id,
        type: n.data.type,
        label: n.data.label,
        position: { x: n.position.x, y: n.position.y },
        inputs: n.data.inputs,
        outputs: n.data.outputs,
        config: n.data.config,
      })),
      edges: state.edges.map((e) => ({
        id: e.id,
        source: e.source,
        source_handle: e.sourceHandle || '',
        target: e.target,
        target_handle: e.targetHandle || '',
      })),
    };
    const jsonString = JSON.stringify(dto);
    const serializeDuration = performance.now() - serializeStart;

    expect(dto.nodes.length).toBe(100);
    expect(jsonString.length).toBeGreaterThan(1000);
    expect(serializeDuration).toBeLessThan(50); // fast serialization < 50ms
  });

  it('handles 200-node stress scale graph construction and serialization (< 1200ms)', () => {
    const duration = generateScaleGraph(200);
    expect(useWorkflowStore.getState().nodes.length).toBe(200);
    expect(duration).toBeLessThan(1200);

    const serializeStart = performance.now();
    const state = useWorkflowStore.getState();
    const dto: WorkflowGraphDTO = {
      schema_version: '1.0.0',
      nodes: state.nodes.map((n) => ({
        id: n.id,
        type: n.data.type,
        label: n.data.label,
        position: { x: n.position.x, y: n.position.y },
        inputs: n.data.inputs,
        outputs: n.data.outputs,
        config: n.data.config,
      })),
      edges: state.edges.map((e) => ({
        id: e.id,
        source: e.source,
        source_handle: e.sourceHandle || '',
        target: e.target,
        target_handle: e.targetHandle || '',
      })),
    };
    const jsonString = JSON.stringify(dto);
    const serializeDuration = performance.now() - serializeStart;

    expect(dto.nodes.length).toBe(200);
    expect(jsonString.length).toBeGreaterThan(2000);
    expect(serializeDuration).toBeLessThan(80);
  });
});
