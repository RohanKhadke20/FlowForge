import { describe, it, expect, vi, beforeEach } from 'vitest';
import { FlowForgeApiClient } from '../api';

describe('FlowForgeApiClient Integration & Error Handling', () => {
  let client: FlowForgeApiClient;

  beforeEach(() => {
    client = new FlowForgeApiClient(8008, 'test-token-123');
    vi.restoreAllMocks();
  });

  it('includes X-FlowForge-Token header when token is set', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'healthy', service: 'flowforge-backend', version: '0.1.0' }),
    });
    global.fetch = mockFetch;

    await client.getVersion();

    expect(mockFetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8008/version',
      expect.objectContaining({
        headers: expect.objectContaining({
          'X-FlowForge-Token': 'test-token-123',
        }),
      })
    );
  });

  it('validates workflow with POST request', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ is_valid: true, topological_order: ['s1'], execution_levels: [], errors: [] }),
    });
    global.fetch = mockFetch;

    const res = await client.validateWorkflow('wf_1', { schema_version: '1.0.0', nodes: [], edges: [] });
    expect(res.is_valid).toBe(true);
    expect(mockFetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8008/api/workflows/wf_1/validate',
      expect.objectContaining({ method: 'POST' })
    );
  });

  it('triggers workflow run and handles 404 error detail', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      statusText: 'Not Found',
      json: async () => ({ detail: "Workflow 'wf_missing' has no published version to run." }),
    });
    global.fetch = mockFetch;

    await expect(client.startRun('wf_missing')).rejects.toThrow(
      "Workflow 'wf_missing' has no published version to run."
    );
  });

  it('cancels workflow run via POST request', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ run_id: 'run_123', status: 'CANCELLING' }),
    });
    global.fetch = mockFetch;

    const res = await client.cancelRun('run_123');
    expect(res.status).toBe('CANCELLING');
    expect(mockFetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8008/api/runs/run_123/cancel',
      expect.objectContaining({ method: 'POST' })
    );
  });

  it('fetches run events and nodes', async () => {
    const mockFetch = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: 'nr_1', node_id: 'start', status: 'completed' }],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: 'evt_1', event_type: 'RUN_STARTED' }],
      });
    global.fetch = mockFetch;

    const nodes = await client.getRunNodes('run_1');
    expect(nodes.length).toBe(1);

    const events = await client.getRunEvents('run_1');
    expect(events.length).toBe(1);
  });
});
