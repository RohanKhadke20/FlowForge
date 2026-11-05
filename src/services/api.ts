/**
 * Localhost REST API client with in-memory token authentication.
 * Binds strictly to 127.0.0.1 loopback.
 */

import {
  WorkflowRunRecord,
  NodeRunRecord,
  ExecutionEventPayload,
  ValidationResponse,
  WorkflowMetadata,
  WorkflowResponseDTO,
  WorkflowGraphDTO,
  PluginManifestDTO,
  ValidateScriptResult,
} from '../types/workflow';

export interface SystemVersionInfo {
  version: string;
  schema_version: string;
  python_version: string;
  host: string;
  port: number;
}

export class FlowForgeApiClient {
  private baseUrl: string;
  private token: string | null;

  constructor(port = 8008, token: string | null = null) {
    this.baseUrl = `http://127.0.0.1:${port}`;
    this.token = token;
  }

  setConnection(port: number, token: string | null) {
    this.baseUrl = `http://127.0.0.1:${port}`;
    this.token = token;
  }

  getToken(): string | null {
    return this.token;
  }

  getPort(): number {
    const match = this.baseUrl.match(/:(\d+)$/);
    return match ? parseInt(match[1], 10) : 8008;
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    if (this.token) {
      headers['X-FlowForge-Token'] = this.token;
    }
    return headers;
  }

  async checkHealth(): Promise<{ status: string; service: string; version: string }> {
    const res = await fetch(`${this.baseUrl}/health`);
    if (!res.ok) {
      throw new Error(`Health check failed with status: ${res.status}`);
    }
    return res.json();
  }

  async getVersion(): Promise<SystemVersionInfo> {
    const res = await fetch(`${this.baseUrl}/version`, { headers: this.getHeaders() });
    if (!res.ok) {
      throw new Error(`Version check failed with status: ${res.status}`);
    }
    return res.json();
  }

  // ==========================================
  // Workflow CRUD & Persistence APIs
  // ==========================================

  async listWorkflows(): Promise<WorkflowMetadata[]> {
    const res = await fetch(`${this.baseUrl}/api/workflows`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`List workflows failed with status: ${res.status}`);
    }
    return res.json();
  }

  async createWorkflow(
    name: string,
    description = '',
    graph?: WorkflowGraphDTO
  ): Promise<WorkflowResponseDTO> {
    const res = await fetch(`${this.baseUrl}/api/workflows`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ name, description, graph }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Create workflow failed with status: ${res.status}`);
    }
    return res.json();
  }

  async getWorkflow(workflowId: string): Promise<WorkflowResponseDTO> {
    const res = await fetch(`${this.baseUrl}/api/workflows/${workflowId}`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`Get workflow failed with status: ${res.status}`);
    }
    return res.json();
  }

  async updateWorkflow(
    workflowId: string,
    updates: { name?: string; description?: string; graph?: WorkflowGraphDTO; is_archived?: boolean }
  ): Promise<WorkflowResponseDTO> {
    const res = await fetch(`${this.baseUrl}/api/workflows/${workflowId}`, {
      method: 'PUT',
      headers: this.getHeaders(),
      body: JSON.stringify(updates),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Update workflow failed with status: ${res.status}`);
    }
    return res.json();
  }

  // ==========================================
  // Workflow Validation & Execution APIs
  // ==========================================

  async validateWorkflow(workflowId: string, graph?: WorkflowGraphDTO): Promise<ValidationResponse> {
    const body = graph ? JSON.stringify({ graph }) : undefined;
    const res = await fetch(`${this.baseUrl}/api/workflows/${workflowId}/validate`, {
      method: 'POST',
      headers: this.getHeaders(),
      body,
    });
    if (!res.ok) {
      throw new Error(`Validation failed with status: ${res.status}`);
    }
    return res.json();
  }

  async startRun(
    workflowId: string,
    inputs: Record<string, unknown> = {},
    maxConcurrency = 4
  ): Promise<{ run_id: string; status: string; workflow_id: string }> {
    const res = await fetch(`${this.baseUrl}/api/workflows/${workflowId}/runs`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ inputs, max_concurrency: maxConcurrency }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Run trigger failed with status: ${res.status}`);
    }
    return res.json();
  }

  async getRun(runId: string): Promise<WorkflowRunRecord> {
    const res = await fetch(`${this.baseUrl}/api/runs/${runId}`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`Fetch run failed with status: ${res.status}`);
    }
    return res.json();
  }

  async getRunNodes(runId: string): Promise<NodeRunRecord[]> {
    const res = await fetch(`${this.baseUrl}/api/runs/${runId}/nodes`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`Fetch run nodes failed with status: ${res.status}`);
    }
    return res.json();
  }

  async getRunEvents(runId: string): Promise<ExecutionEventPayload[]> {
    const res = await fetch(`${this.baseUrl}/api/runs/${runId}/events`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`Fetch run events failed with status: ${res.status}`);
    }
    return res.json();
  }

  async cancelRun(runId: string): Promise<{ run_id: string; status: string }> {
    const res = await fetch(`${this.baseUrl}/api/runs/${runId}/cancel`, {
      method: 'POST',
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`Cancel run failed with status: ${res.status}`);
    }
    return res.json();
  }

  async listWorkflowRuns(workflowId: string): Promise<WorkflowRunRecord[]> {
    const res = await fetch(`${this.baseUrl}/api/workflows/${workflowId}/runs`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`List runs failed with status: ${res.status}`);
    }
    return res.json();
  }

  async listPlugins(): Promise<PluginManifestDTO[]> {
    const res = await fetch(`${this.baseUrl}/api/plugins`, {
      headers: this.getHeaders(),
    });
    if (!res.ok) {
      throw new Error(`List plugins failed with status: ${res.status}`);
    }
    return res.json();
  }

  async validateScript(
    language: 'python' | 'javascript',
    code: string,
    entrypoint: string = 'main'
  ): Promise<ValidateScriptResult> {
    const res = await fetch(`${this.baseUrl}/api/runners/validate`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ language, code, entrypoint }),
    });
    if (!res.ok) {
      throw new Error(`Script validation request failed with status: ${res.status}`);
    }
    return res.json();
  }
}

export const apiClient = new FlowForgeApiClient();
