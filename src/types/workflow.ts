export type PortType = 'string' | 'number' | 'boolean' | 'json_object' | 'json_array' | 'any';

export interface PortDefinition {
  name: string;
  port_type: PortType;
  description?: string;
  required?: boolean;
  default_value?: unknown;
}

export interface NodePosition {
  x: number;
  y: number;
}

export type NodeExecutionState = 'idle' | 'ready' | 'running' | 'completed' | 'failed' | 'skipped' | 'cancelled';

export interface FlowForgeNodeData extends Record<string, unknown> {
  label: string;
  type: string;
  inputs: PortDefinition[];
  outputs: PortDefinition[];
  config: Record<string, unknown>;
  status?: NodeExecutionState;
}

export interface FlowForgeEdgeData extends Record<string, unknown> {
  sourceHandle?: string;
  targetHandle?: string;
}

export interface WorkflowMetadata {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  updated_at: string;
  is_archived: boolean;
}

export interface BackendStatus {
  connected: boolean;
  port: number;
  version?: string;
  error?: string;
}

export type WorkflowRunState = 'PENDING' | 'VALIDATING' | 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED' | 'TIMED_OUT';

export interface WorkflowRunRecord {
  id: string;
  workflow_id: string;
  version_number: number;
  status: WorkflowRunState;
  trigger_source: string;
  inputs?: Record<string, unknown>;
  outputs?: Record<string, unknown>;
  error?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  duration_ms: number;
  created_at: string;
}

export interface NodeRunRecord {
  id: string;
  run_id: string;
  node_id: string;
  node_type: string;
  status: NodeExecutionState;
  inputs: Record<string, unknown>;
  outputs: Record<string, unknown>;
  error?: string | null;
  attempt_count: number;
  started_at?: string | null;
  ended_at?: string | null;
  duration_ms: number;
}

export interface ExecutionEventPayload {
  run_id: string;
  event_type: string;
  node_id?: string | null;
  timestamp: string;
  payload: Record<string, unknown>;
}

export interface ValidationErrorItem {
  code: string;
  message: string;
  node_id?: string;
  edge_id?: string;
  details?: Record<string, string>;
}

export interface ValidationResponse {
  is_valid: boolean;
  topological_order: string[];
  execution_levels: string[][];
  errors: ValidationErrorItem[];
}

// ==========================================
// Stage 3 Persistence & Serialization Types
// ==========================================

export interface WorkflowGraphDTO {
  schema_version: string;
  nodes: Array<{
    id: string;
    type: string;
    label: string;
    position: { x: number; y: number };
    inputs: PortDefinition[];
    outputs: PortDefinition[];
    config: Record<string, unknown>;
  }>;
  edges: Array<{
    id: string;
    source: string;
    source_handle: string;
    target: string;
    target_handle: string;
  }>;
}

export interface WorkflowResponseDTO {
  metadata: WorkflowMetadata;
  active_version: number;
  graph: WorkflowGraphDTO;
}

// ==========================================
// Stage 3 Node Configuration Contracts
// ==========================================

export interface StartNodeConfig {
  default_payload?: Record<string, unknown> | unknown[] | string | number | boolean;
}

export interface SetTransformConfig {
  pass_through?: boolean;
  set_fields?: Record<string, unknown>;
  extract_fields?: Record<string, string>;
  pick_keys?: string[];
  omit_keys?: string[];
}

export type ConditionOperator =
  | 'eq'
  | 'neq'
  | 'gt'
  | 'gte'
  | 'lt'
  | 'lte'
  | 'contains'
  | 'in'
  | 'is_null'
  | 'not_null'
  | 'is_empty'
  | 'not_empty';

export interface ConditionNodeConfig {
  operator?: ConditionOperator;
  left_operand_path?: string;
  right_operand?: unknown;
}

export type MergePolicy = 'combine_keys' | 'as_list' | 'first_completed';
export type MergeConflictPolicy = 'fail' | 'overwrite_with_last' | 'keep_first';

export interface MergeNodeConfig {
  policy?: MergePolicy;
  conflict_policy?: MergeConflictPolicy;
}

export interface EndNodeConfig {
  description?: string;
}

export interface ScriptNodeConfig {
  code: string;
  entrypoint: string;
  timeout_seconds?: number;
}

export interface PluginManifestDTO {
  id: string;
  name: string;
  version: string;
  node_type: string;
  category: string;
  description: string;
  runner: 'native' | 'python' | 'javascript';
  inputs: PortDefinition[];
  outputs: PortDefinition[];
  default_config: Record<string, unknown>;
}

export interface ValidateScriptResult {
  valid: boolean;
  errors: string[];
}
