import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { GraphCanvas } from '../GraphCanvas';
import { useWorkflowStore } from '../../../store/workflowStore';

describe('GraphCanvas Component', () => {
  it('renders empty canvas state when no nodes exist', () => {
    useWorkflowStore.setState({ nodes: [], edges: [] });
    render(<GraphCanvas />);
    expect(screen.getByText('Empty Workflow Canvas')).toBeInTheDocument();
    expect(screen.getByText('Add Start Node')).toBeInTheDocument();
  });

  it('allows clicking Add Start Node to populate the canvas', () => {
    useWorkflowStore.setState({ nodes: [], edges: [] });
    render(<GraphCanvas />);
    const addBtn = screen.getByText('Add Start Node');
    fireEvent.click(addBtn);
    expect(useWorkflowStore.getState().nodes.length).toBe(1);
    expect(useWorkflowStore.getState().nodes[0].data.label).toBe('Start Entry');
  });
});
