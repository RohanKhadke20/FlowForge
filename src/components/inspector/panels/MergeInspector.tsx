import React from 'react';
import { MergeNodeConfig, MergePolicy, MergeConflictPolicy } from '../../../types/workflow';

interface MergeInspectorProps {
  config: MergeNodeConfig;
  onChange: (config: Partial<MergeNodeConfig>) => void;
}

const POLICIES: Array<{ value: MergePolicy; label: string; desc: string; warning?: boolean }> = [
  {
    value: 'combine_keys',
    label: 'Combine Keys (Dictionary)',
    desc: 'Merges dictionary keys from all completed upstream dependencies.',
  },
  {
    value: 'as_list',
    label: 'As List (Array)',
    desc: 'Collects all upstream dependency outputs into an ordered array.',
  },
  {
    value: 'first_completed',
    label: 'First Completed (Race Winner)',
    desc: 'Passes the first completed dependency payload. Nondeterministic race winner.',
    warning: true,
  },
];

const CONFLICT_POLICIES: Array<{ value: MergeConflictPolicy; label: string; desc: string }> = [
  {
    value: 'fail',
    label: 'Fail On Conflict',
    desc: 'Throws an execution error if duplicate keys are encountered across inputs.',
  },
  {
    value: 'keep_first',
    label: 'Keep First',
    desc: 'Retains the key value from the earliest dependency port.',
  },
  {
    value: 'overwrite_with_last',
    label: 'Overwrite With Last',
    desc: 'Overwrites existing keys with values from later dependency ports.',
  },
];

export const MergeInspector: React.FC<MergeInspectorProps> = ({ config, onChange }) => {
  const currentPolicy = config.policy || 'combine_keys';
  const currentConflict = config.conflict_policy || 'fail';

  return (
    <div className="space-y-4" data-testid="merge-inspector">
      {/* Merge Strategy */}
      <div className="space-y-1.5">
        <label className="text-[11px] font-medium text-slate-300 block">Merge Strategy</label>
        <select
          value={currentPolicy}
          onChange={(e) => onChange({ policy: e.target.value as MergePolicy })}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
        >
          {POLICIES.map((p) => (
            <option key={p.value} value={p.value}>
              {p.label}
            </option>
          ))}
        </select>
        <p className="text-[10px] text-slate-500">
          {POLICIES.find((p) => p.value === currentPolicy)?.desc}
        </p>

        {currentPolicy === 'first_completed' && (
          <div className="p-2 bg-amber-950/40 border border-amber-900/60 rounded text-[10px] text-amber-300 font-mono">
            <strong>ADR-018 Advisory:</strong> First Completed is a runtime race winner and is
            nondeterministic across parallel branches.
          </div>
        )}
      </div>

      {/* Conflict Policy (for combine_keys) */}
      {currentPolicy === 'combine_keys' && (
        <div className="space-y-1.5">
          <label className="text-[11px] font-medium text-slate-300 block">
            Key Collision Resolution
          </label>
          <select
            value={currentConflict}
            onChange={(e) => onChange({ conflict_policy: e.target.value as MergeConflictPolicy })}
            className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
          >
            {CONFLICT_POLICIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
          <p className="text-[10px] text-slate-500">
            {CONFLICT_POLICIES.find((c) => c.value === currentConflict)?.desc}
          </p>
        </div>
      )}
    </div>
  );
};
