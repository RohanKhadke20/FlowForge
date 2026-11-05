import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Toolbar } from '../Toolbar';
import { useWorkflowStore } from '../../../store/workflowStore';

describe('Toolbar Execution Controls & Node Palette', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
    vi.clearAllMocks();
  });

  it('renders the 5 deterministic node types when Add Node menu is opened', () => {
    render(<Toolbar />);

    const addNodeBtn = screen.getByText('Add Node');
    fireEvent.click(addNodeBtn);

    expect(screen.getByText('Stage 2/3 Builtin Handlers')).toBeInTheDocument();
    expect(screen.getByText('Start Entry')).toBeInTheDocument();
    expect(screen.getByText('Set / Transform')).toBeInTheDocument();
    expect(screen.getByText('Condition Branch')).toBeInTheDocument();
    expect(screen.getByText('Merge Streams')).toBeInTheDocument();
    expect(screen.getByText('End Terminal')).toBeInTheDocument();
  });

  it('adds a selected node to the graph from the palette', () => {
    render(<Toolbar />);

    fireEvent.click(screen.getByText('Add Node'));
    fireEvent.click(screen.getByText('Set / Transform'));

    const nodes = useWorkflowStore.getState().nodes;
    expect(nodes.length).toBe(1);
    expect(nodes[0].data.type).toBe('set');
    expect(nodes[0].data.label).toBe('Set / Transform');
  });

  it('calls validateCurrentGraph when clicking Validate', async () => {
    const validateSpy = vi.spyOn(useWorkflowStore.getState(), 'validateCurrentGraph').mockResolvedValue({
      is_valid: true,
      topological_order: [],
      execution_levels: [],
      errors: [],
    });

    render(<Toolbar />);
    const validateBtn = screen.getByText('Validate');
    fireEvent.click(validateBtn);

    expect(validateSpy).toHaveBeenCalled();
  });

  it('displays Cancel Run button when workflow is executing', () => {
    useWorkflowStore.setState({ isExecuting: true });

    render(<Toolbar />);

    expect(screen.getByText('Cancel Run')).toBeInTheDocument();
  });
});
