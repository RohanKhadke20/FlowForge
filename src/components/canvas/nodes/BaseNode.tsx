import { memo } from 'react';
import { Handle, Position, NodeProps, Node } from '@xyflow/react';
import { Play, Sliders, GitFork, Merge, ArrowRightCircle, Cpu, Trash2, Code2, FileCode } from 'lucide-react';
import { FlowForgeNodeData, NodeExecutionState } from '../../../types/workflow';
import { useWorkflowStore } from '../../../store/workflowStore';

export type FlowForgeNodeType = Node<FlowForgeNodeData, 'flowForgeNode'>;

function getNodeIcon(type: string) {
  switch (type) {
    case 'start':
      return <Play className="w-3.5 h-3.5 text-emerald-400" />;
    case 'set':
      return <Sliders className="w-3.5 h-3.5 text-cyan-400" />;
    case 'condition':
      return <GitFork className="w-3.5 h-3.5 text-purple-400" />;
    case 'merge':
      return <Merge className="w-3.5 h-3.5 text-amber-400" />;
    case 'end':
      return <ArrowRightCircle className="w-3.5 h-3.5 text-emerald-400" />;
    case 'python_script':
      return <Code2 className="w-3.5 h-3.5 text-blue-400" />;
    case 'javascript_script':
      return <FileCode className="w-3.5 h-3.5 text-yellow-400" />;
    default:
      return <Cpu className="w-3.5 h-3.5 text-slate-400" />;
  }
}

function getStatusBadge(status?: NodeExecutionState) {
  switch (status) {
    case 'running':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 animate-pulse">
          Running
        </span>
      );
    case 'completed':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
          Done
        </span>
      );
    case 'failed':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-rose-950 text-rose-400 border border-rose-800">
          Failed
        </span>
      );
    case 'skipped':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-slate-900 text-slate-500 border border-slate-800">
          Skipped
        </span>
      );
    case 'cancelled':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-800">
          Cancelled
        </span>
      );
    case 'ready':
      return (
        <span className="font-mono text-[9px] uppercase px-1 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
          Ready
        </span>
      );
    default:
      return <span className="font-mono text-[9px] text-slate-500">Idle</span>;
  }
}

function getBorderClass(status?: NodeExecutionState, selected?: boolean) {
  if (selected) {
    return 'border-cyan-500 shadow-lg shadow-cyan-500/25 ring-1 ring-cyan-500/60';
  }
  switch (status) {
    case 'running':
      return 'border-cyan-400 shadow-lg shadow-cyan-500/20 ring-1 ring-cyan-400/50';
    case 'completed':
      return 'border-emerald-600/80 hover:border-emerald-500';
    case 'failed':
      return 'border-rose-600 shadow-md shadow-rose-500/20 ring-1 ring-rose-500/40';
    case 'skipped':
      return 'border-slate-800 opacity-60';
    case 'cancelled':
      return 'border-amber-600';
    default:
      return 'border-slate-700 hover:border-slate-600';
  }
}

export const BaseNode = memo(({ id, data, selected }: NodeProps<FlowForgeNodeType>) => {
  const { deleteNode, isExecuting } = useWorkflowStore();

  return (
    <div
      className={`min-w-[190px] bg-slate-900 border rounded shadow-md transition-all duration-150 select-none ${getBorderClass(
        data.status,
        selected
      )}`}
      data-testid={`node-${id}`}
    >
      {/* Node Header */}
      <div className="px-2.5 py-1.5 bg-slate-850 border-b border-slate-700/60 rounded-t flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 overflow-hidden">
          {getNodeIcon(data.type)}
          <span className="text-xs font-medium text-slate-200 truncate">{data.label}</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="text-[9px] font-mono uppercase px-1 py-0.2 bg-slate-950/80 text-slate-400 rounded border border-slate-800">
            {data.type}
          </span>
          {selected && !isExecuting && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                deleteNode(id);
              }}
              title="Delete node"
              className="text-slate-500 hover:text-rose-400 transition-colors p-0.5 rounded hover:bg-slate-800"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>

      {/* Node Body & Handles */}
      <div className="p-2 space-y-1.5 relative text-xs">
        {/* Input Handles */}
        {data.inputs && data.inputs.length > 0 && (
          <div className="space-y-1">
            {data.inputs.map((port, idx) => (
              <div
                key={port.name}
                className="flex items-center gap-1 text-[11px] text-slate-400 relative py-0.5"
              >
                <Handle
                  type="target"
                  position={Position.Left}
                  id={port.name}
                  style={{ top: `${(idx + 1) * 20 + 12}px` }}
                  className="w-2.5 h-2.5 !bg-cyan-500 border-2 !border-slate-900 hover:!bg-cyan-300 transition-transform hover:scale-125"
                />
                <span className="font-mono text-[10px] ml-1.5">{port.name}</span>
                <span className="text-[9px] text-slate-600 font-mono">({port.port_type})</span>
              </div>
            ))}
          </div>
        )}

        {/* Node Status Indicator */}
        <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] text-slate-500">
          <span className="font-mono">Status</span>
          {getStatusBadge(data.status)}
        </div>

        {/* Output Handles */}
        {data.outputs && data.outputs.length > 0 && (
          <div className="space-y-1">
            {data.outputs.map((port, idx) => (
              <div
                key={port.name}
                className="flex items-center justify-end gap-1 text-[11px] text-slate-400 relative py-0.5"
              >
                <span className="text-[9px] text-slate-600 font-mono">({port.port_type})</span>
                <span className="font-mono text-[10px] mr-1.5">{port.name}</span>
                <Handle
                  type="source"
                  position={Position.Right}
                  id={port.name}
                  style={{ top: `${(idx + 1) * 20 + 12}px` }}
                  className="w-2.5 h-2.5 !bg-emerald-500 border-2 !border-slate-900 hover:!bg-emerald-300 transition-transform hover:scale-125"
                />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
});

BaseNode.displayName = 'BaseNode';
