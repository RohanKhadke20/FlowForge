import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BaseNode } from '../BaseNode';
import { ReactFlowProvider } from '@xyflow/react';

describe('BaseNode Execution States Rendering', () => {
  const renderNode = (status: any = 'idle', type: string = 'start', label: string = 'Test Node') => {
    const mockData: any = {
      label,
      type,
      inputs: type === 'start' ? [] : [{ name: 'input', port_type: 'any', required: true }],
      outputs: [{ name: 'output', port_type: 'any', required: true }],
      config: {},
      status,
    };

    return render(
      <ReactFlowProvider>
        <BaseNode
          id="test_node_1"
          data={mockData}
          selected={false}
          type="flowForgeNode"
          zIndex={1}
          isConnectable={true}
          positionAbsoluteX={0}
          positionAbsoluteY={0}
          dragging={false}
          draggable={false}
          selectable={false}
          deletable={false}
        />
      </ReactFlowProvider>
    );
  };

  it('renders running node state with pulsing Running indicator and cyan border', () => {
    const { container } = renderNode('running', 'set', 'Transform Node');
    expect(screen.getByText('Running')).toBeInTheDocument();
    expect(screen.getByText('Transform Node')).toBeInTheDocument();
    const nodeWrapper = container.firstChild as HTMLElement;
    expect(nodeWrapper.className).toContain('border-cyan-400');
  });

  it('renders completed node state with Done badge and emerald border', () => {
    const { container } = renderNode('completed', 'set', 'Transform Done');
    expect(screen.getByText('Done')).toBeInTheDocument();
    const nodeWrapper = container.firstChild as HTMLElement;
    expect(nodeWrapper.className).toContain('border-emerald-600');
  });

  it('renders failed node state with Failed badge and rose border', () => {
    const { container } = renderNode('failed', 'condition', 'Condition Failed');
    expect(screen.getByText('Failed')).toBeInTheDocument();
    const nodeWrapper = container.firstChild as HTMLElement;
    expect(nodeWrapper.className).toContain('border-rose-600');
  });

  it('renders skipped node state with Skipped badge and muted opacity', () => {
    const { container } = renderNode('skipped', 'merge', 'Merge Skipped');
    expect(screen.getByText('Skipped')).toBeInTheDocument();
    const nodeWrapper = container.firstChild as HTMLElement;
    expect(nodeWrapper.className).toContain('opacity-60');
  });

  it('renders cancelled node state with Cancelled badge', () => {
    renderNode('cancelled', 'end', 'End Cancelled');
    expect(screen.getByText('Cancelled')).toBeInTheDocument();
  });
});
