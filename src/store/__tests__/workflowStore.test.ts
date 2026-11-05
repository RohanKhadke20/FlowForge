import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { useWorkflowStore } from '../workflowStore';
import { apiClient } from '../../services/api';
import { ValidationResponse, WorkflowRunRecord, NodeRunRecord } from '../../types/workflow';

describe('WorkflowStore Execution & State Machine Integration', () => {
  beforeEach(() => {
    useWorkflowStore.getState().clearWorkflow();
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('validates a valid graph successfully', async () => {
    const mockValidationRes: ValidationResponse = {
      is_valid: true,
      topological_order: ['s1', 't1', 'e1'],
      execution_levels: [['s1'], ['t1'], ['e1']],
      errors: [],
    };

    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue(mockValidationRes);

    const store = useWorkflowStore.getState();
    store.addNode('start', 'Start Entry');
    store.addNode('set', 'Transform');
    store.addNode('end', 'End Terminal');

    const result = await useWorkflowStore.getState().validateCurrentGraph();

    expect(result.is_valid).toBe(true);
    expect(result.topological_order).toEqual(['s1', 't1', 'e1']);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Graph validation succeeded'))).toBe(true);
  });

  it('handles invalid graph validation and logs errors', async () => {
    const mockValidationRes: ValidationResponse = {
      is_valid: false,
      topological_order: [],
      execution_levels: [],
      errors: [{ code: 'CYCLE_DETECTED', message: 'Cycle detected in DAG' }],
    };

    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue(mockValidationRes);

    const result = await useWorkflowStore.getState().validateCurrentGraph();

    expect(result.is_valid).toBe(false);
    expect(result.errors.length).toBe(1);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Cycle detected'))).toBe(true);
  });

  it('aborts execution when validation fails', async () => {
    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue({
      is_valid: false,
      topological_order: [],
      execution_levels: [],
      errors: [{ code: 'NO_START_NODE', message: 'Missing start node' }],
    });

    const startRunSpy = vi.spyOn(apiClient, 'startRun');

    await useWorkflowStore.getState().startExecution();

    expect(startRunSpy).not.toHaveBeenCalled();
    expect(useWorkflowStore.getState().isExecuting).toBe(false);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Execution aborted: graph validation failed'))).toBe(true);
  });

  it('executes workflow, polls progress, and maps running, completed node states', async () => {
    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue({
      is_valid: true,
      topological_order: ['node_1'],
      execution_levels: [['node_1']],
      errors: [],
    });

    vi.spyOn(apiClient, 'startRun').mockResolvedValue({
      run_id: 'run_test_123',
      status: 'PENDING',
      workflow_id: 'wf_default',
    });

    const mockRunRunning: WorkflowRunRecord = {
      id: 'run_test_123',
      workflow_id: 'wf_default',
      version_number: 1,
      status: 'RUNNING',
      trigger_source: 'manual',
      created_at: '2026-10-31T00:00:00Z',
      started_at: '2026-10-31T00:00:00Z',
      duration_ms: 100,
    };

    const mockRunCompleted: WorkflowRunRecord = {
      ...mockRunRunning,
      status: 'COMPLETED',
      ended_at: '2026-10-31T00:00:01Z',
      duration_ms: 250,
    };

    const mockNodeRunning: NodeRunRecord[] = [
      {
        id: 'nr_1',
        run_id: 'run_test_123',
        node_id: 'node_1',
        node_type: 'start',
        status: 'running',
        attempt_count: 1,
        inputs: {},
        outputs: {},
        duration_ms: 50,
      },
    ];

    const mockNodeCompleted: NodeRunRecord[] = [
      {
        id: 'nr_1',
        run_id: 'run_test_123',
        node_id: 'node_1',
        node_type: 'start',
        status: 'completed',
        attempt_count: 1,
        inputs: {},
        outputs: {},
        duration_ms: 80,
      },
    ];

    vi.spyOn(apiClient, 'getRun')
      .mockResolvedValueOnce(mockRunRunning)
      .mockResolvedValueOnce(mockRunCompleted);

    vi.spyOn(apiClient, 'getRunNodes')
      .mockResolvedValueOnce(mockNodeRunning)
      .mockResolvedValueOnce(mockNodeCompleted);

    vi.spyOn(apiClient, 'listWorkflowRuns').mockResolvedValue([mockRunCompleted]);

    // Pre-seed node_1 in store
    useWorkflowStore.setState({
      nodes: [
        {
          id: 'node_1',
          type: 'flowForgeNode',
          position: { x: 0, y: 0 },
          data: {
            label: 'Start Node',
            type: 'start',
            inputs: [],
            outputs: [],
            config: {},
            status: 'idle',
          },
        },
      ],
    });

    await useWorkflowStore.getState().startExecution();

    expect(useWorkflowStore.getState().isExecuting).toBe(false);
    expect(useWorkflowStore.getState().activeRun?.status).toBe('COMPLETED');
    expect(useWorkflowStore.getState().nodes[0].data.status).toBe('completed');
  });

  it('handles execution failure and updates node status to failed', async () => {
    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue({
      is_valid: true,
      topological_order: ['node_fail'],
      execution_levels: [['node_fail']],
      errors: [],
    });

    vi.spyOn(apiClient, 'startRun').mockResolvedValue({
      run_id: 'run_fail_123',
      status: 'PENDING',
      workflow_id: 'wf_default',
    });

    const mockRunFailed: WorkflowRunRecord = {
      id: 'run_fail_123',
      workflow_id: 'wf_default',
      version_number: 1,
      status: 'FAILED',
      trigger_source: 'manual',
      created_at: '2026-10-31T00:00:00Z',
      error: 'Division by zero in transform',
      duration_ms: 120,
    };

    const mockNodeFailed: NodeRunRecord[] = [
      {
        id: 'nr_f1',
        run_id: 'run_fail_123',
        node_id: 'node_fail',
        node_type: 'set',
        status: 'failed',
        error: 'Key not found',
        attempt_count: 1,
        inputs: {},
        outputs: {},
        duration_ms: 40,
      },
    ];

    vi.spyOn(apiClient, 'getRun').mockResolvedValue(mockRunFailed);
    vi.spyOn(apiClient, 'getRunNodes').mockResolvedValue(mockNodeFailed);
    vi.spyOn(apiClient, 'listWorkflowRuns').mockResolvedValue([mockRunFailed]);

    useWorkflowStore.setState({
      nodes: [
        {
          id: 'node_fail',
          type: 'flowForgeNode',
          position: { x: 0, y: 0 },
          data: {
            label: 'Failing Node',
            type: 'set',
            inputs: [],
            outputs: [],
            config: {},
            status: 'idle',
          },
        },
      ],
    });

    await useWorkflowStore.getState().startExecution();

    expect(useWorkflowStore.getState().isExecuting).toBe(false);
    expect(useWorkflowStore.getState().activeRun?.status).toBe('FAILED');
    expect(useWorkflowStore.getState().nodes[0].data.status).toBe('failed');
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('FAILED'))).toBe(true);
  });

  it('delivers cancellation signal and stops execution', async () => {
    vi.spyOn(apiClient, 'cancelRun').mockResolvedValue({
      run_id: 'run_cancel_123',
      status: 'CANCELLING',
    });

    useWorkflowStore.setState({
      activeRunId: 'run_cancel_123',
      isExecuting: true,
    });

    await useWorkflowStore.getState().cancelExecution();

    expect(apiClient.cancelRun).toHaveBeenCalledWith('run_cancel_123');
    expect(useWorkflowStore.getState().isExecuting).toBe(false);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Cancellation signal delivered'))).toBe(true);
  });

  it('handles backend API failure gracefully during startExecution', async () => {
    vi.spyOn(apiClient, 'validateWorkflow').mockResolvedValue({
      is_valid: true,
      topological_order: ['s1'],
      execution_levels: [['s1']],
      errors: [],
    });

    vi.spyOn(apiClient, 'startRun').mockRejectedValue(new Error('Network error: Connection refused'));

    await useWorkflowStore.getState().startExecution();

    expect(useWorkflowStore.getState().isExecuting).toBe(false);
    const logs = useWorkflowStore.getState().systemLogs;
    expect(logs.some((l) => l.message.includes('Connection refused'))).toBe(true);
  });

  it('fetches run history and updates store', async () => {
    const mockHistory: WorkflowRunRecord[] = [
      {
        id: 'run_h1',
        workflow_id: 'wf_default',
        version_number: 1,
        status: 'COMPLETED',
        trigger_source: 'manual',
        created_at: '2026-10-31T00:00:00Z',
        duration_ms: 300,
      },
      {
        id: 'run_h2',
        workflow_id: 'wf_default',
        version_number: 1,
        status: 'FAILED',
        trigger_source: 'manual',
        created_at: '2026-10-31T00:00:00Z',
        duration_ms: 150,
      },
    ];

    vi.spyOn(apiClient, 'listWorkflowRuns').mockResolvedValue(mockHistory);

    await useWorkflowStore.getState().fetchRunHistory();

    expect(useWorkflowStore.getState().runHistory.length).toBe(2);
    expect(useWorkflowStore.getState().runHistory[0].id).toBe('run_h1');
  });
});
