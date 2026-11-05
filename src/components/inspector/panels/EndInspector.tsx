import React from 'react';
import { EndNodeConfig } from '../../../types/workflow';

interface EndInspectorProps {
  config: EndNodeConfig;
  onChange: (config: Partial<EndNodeConfig>) => void;
}

export const EndInspector: React.FC<EndInspectorProps> = ({ config, onChange }) => {
  return (
    <div className="space-y-4" data-testid="end-inspector">
      <div className="space-y-1">
        <label className="text-[11px] font-medium text-slate-300 block">
          Terminal Packaging Note
        </label>
        <p className="text-[10px] text-slate-500 leading-normal">
          The End node marks the deterministic completion of a workflow branch and packages final
          payloads for caller inspection.
        </p>
      </div>

      <div className="space-y-1.5">
        <label className="text-[11px] font-medium text-slate-300 block">
          Result Description (Optional)
        </label>
        <input
          type="text"
          value={config.description || ''}
          onChange={(e) => onChange({ description: e.target.value })}
          placeholder="e.g. Primary Pipeline Result"
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
        />
      </div>

      <div className="p-2.5 bg-slate-950 border border-slate-800 rounded space-y-1">
        <span className="text-[10px] font-mono uppercase text-slate-400 block font-semibold">
          Terminal Output Contract
        </span>
        <div className="text-[10px] text-slate-400 font-mono">
          Final outputs emitted from this node are exposed in the execution API as{' '}
          <code className="text-emerald-400">outputs.result</code>.
        </div>
      </div>
    </div>
  );
};
