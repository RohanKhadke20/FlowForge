import React from 'react';
import { ConditionNodeConfig, ConditionOperator } from '../../../types/workflow';

interface ConditionInspectorProps {
  config: ConditionNodeConfig;
  onChange: (config: Partial<ConditionNodeConfig>) => void;
}

const OPERATORS: Array<{ value: ConditionOperator; label: string; description: string }> = [
  { value: 'eq', label: 'Equals (==)', description: 'Values are strictly equal' },
  { value: 'neq', label: 'Not Equals (!=)', description: 'Values are not equal' },
  { value: 'gt', label: 'Greater Than (>)', description: 'Left value is greater than right' },
  { value: 'gte', label: 'Greater Than or Equal (>=)', description: 'Left is greater or equal' },
  { value: 'lt', label: 'Less Than (<)', description: 'Left value is less than right' },
  { value: 'lte', label: 'Less Than or Equal (<=)', description: 'Left is less or equal' },
  { value: 'contains', label: 'Contains', description: 'Left collection contains right value' },
  { value: 'in', label: 'In', description: 'Left value exists in right collection' },
  { value: 'is_null', label: 'Is Null', description: 'Left value is null' },
  { value: 'not_null', label: 'Not Null', description: 'Left value is not null' },
  { value: 'is_empty', label: 'Is Empty', description: 'Left collection/string length is zero' },
  { value: 'not_empty', label: 'Not Empty', description: 'Left collection/string is non-empty' },
];

export const ConditionInspector: React.FC<ConditionInspectorProps> = ({ config, onChange }) => {
  const currentOp = config.operator || 'eq';
  const requiresRightOperand = !['is_null', 'not_null', 'is_empty', 'not_empty'].includes(
    currentOp
  );

  return (
    <div className="space-y-4" data-testid="condition-inspector">
      {/* Operator Selection */}
      <div className="space-y-1.5">
        <label className="text-[11px] font-medium text-slate-300 block">Comparison Operator</label>
        <select
          value={currentOp}
          onChange={(e) => onChange({ operator: e.target.value as ConditionOperator })}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
        >
          {OPERATORS.map((op) => (
            <option key={op.value} value={op.value}>
              {op.label}
            </option>
          ))}
        </select>
        <p className="text-[10px] text-slate-500">
          {OPERATORS.find((op) => op.value === currentOp)?.description}
        </p>
      </div>

      {/* Right Operand Fallback */}
      {requiresRightOperand && (
        <div className="space-y-1.5">
          <label className="text-[11px] font-medium text-slate-300 block">
            Baseline Comparison Value
          </label>
          <input
            type="text"
            value={
              typeof config.right_operand === 'object'
                ? JSON.stringify(config.right_operand)
                : config.right_operand !== undefined
                ? String(config.right_operand)
                : ''
            }
            onChange={(e) => {
              const raw = e.target.value;
              let parsed: any = raw;
              if (raw === 'true') parsed = true;
              else if (raw === 'false') parsed = false;
              else if (!isNaN(Number(raw)) && raw.trim() !== '') parsed = Number(raw);
              onChange({ right_operand: parsed });
            }}
            placeholder="Constant value or threshold"
            className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
          />
          <p className="text-[10px] text-slate-500">
            Used as value_b if no incoming edge is connected to the value_b input port.
          </p>
        </div>
      )}

      {/* Branch Explanation */}
      <div className="p-2.5 bg-slate-950 border border-slate-800 rounded space-y-1">
        <span className="text-[10px] font-mono uppercase text-slate-400 block font-semibold">
          Branch Output Routes
        </span>
        <div className="text-[10px] text-slate-400 space-y-1 font-mono">
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <span>true: executes if condition passes</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-purple-400" />
            <span>false: executes if condition fails</span>
          </div>
        </div>
      </div>
    </div>
  );
};
