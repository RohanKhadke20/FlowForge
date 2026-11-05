import React, { useState } from 'react';
import { Play, CheckCircle2, ShieldAlert } from 'lucide-react';
import { ScriptNodeConfig } from '../../../types/workflow';
import { apiClient } from '../../../services/api';

interface JavaScriptScriptInspectorProps {
  config: ScriptNodeConfig;
  onChange: (config: Partial<ScriptNodeConfig>) => void;
}

const JS_TEMPLATES: Record<string, string> = {
  echo: `function main(inputs) {
    // Receives input payload from upstream nodes
    const val = inputs.input || {};
    return { result: val };
}
`,
  transform: `function main(inputs) {
    // String and object transformation
    const input = inputs.input || {};
    const text = input.text || '';
    return {
        uppercase: text.toUpperCase(),
        length: text.length,
        timestamp: Date.now()
    };
}
`,
  aggregate: `function main(inputs) {
    // Array aggregation example
    const items = Array.isArray(inputs.input) ? inputs.input : [inputs.input];
    const total = items.reduce((acc, curr) => acc + (Number(curr) || 0), 0);
    return {
        count: items.length,
        total: total
    };
}
`,
};

export const JavaScriptScriptInspector: React.FC<JavaScriptScriptInspectorProps> = ({
  config,
  onChange,
}) => {
  const [code, setCode] = useState(config.code || JS_TEMPLATES.echo);
  const [entrypoint, setEntrypoint] = useState(config.entrypoint || 'main');
  const [timeoutSecs, setTimeoutSecs] = useState<number>(config.timeout_seconds || 5.0);
  const [isValidating, setIsValidating] = useState(false);
  const [validationErrors, setValidationErrors] = useState<string[] | null>(null);

  const handleCodeChange = (newCode: string) => {
    setCode(newCode);
    setValidationErrors(null);
    onChange({ code: newCode, entrypoint, timeout_seconds: timeoutSecs });
  };

  const handleEntrypointChange = (newEntrypoint: string) => {
    setEntrypoint(newEntrypoint);
    setValidationErrors(null);
    onChange({ code, entrypoint: newEntrypoint, timeout_seconds: timeoutSecs });
  };

  const handleTimeoutChange = (newTimeout: number) => {
    setTimeoutSecs(newTimeout);
    onChange({ code, entrypoint, timeout_seconds: newTimeout });
  };

  const handleApplyTemplate = (key: string) => {
    const templateCode = JS_TEMPLATES[key];
    if (templateCode) {
      handleCodeChange(templateCode);
    }
  };

  const handleValidate = async () => {
    setIsValidating(true);
    setValidationErrors(null);
    try {
      const res = await apiClient.validateScript('javascript', code, entrypoint);
      if (res.valid) {
        setValidationErrors([]);
      } else {
        setValidationErrors(res.errors || ['Validation failed']);
      }
    } catch (e: any) {
      setValidationErrors([e.message || 'API validation request failed']);
    } finally {
      setIsValidating(false);
    }
  };

  return (
    <div className="space-y-3.5" data-testid="javascript-script-inspector">
      <div className="space-y-1">
        <label className="text-[11px] font-medium text-slate-300 block">
          Controlled JavaScript Script
        </label>
        <p className="text-[10px] text-slate-500 leading-normal">
          Executes in an isolated Node.js VM context. Access to <code className="text-slate-400">process</code>, <code className="text-slate-400">fs</code>, and <code className="text-slate-400">require()</code> is prohibited.
        </p>
      </div>

      {/* Quick Templates */}
      <div className="space-y-1">
        <span className="text-[10px] font-medium text-slate-400">Starter Templates:</span>
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => handleApplyTemplate('echo')}
            className="px-2 py-0.5 text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700 transition-colors"
          >
            Echo
          </button>
          <button
            type="button"
            onClick={() => handleApplyTemplate('transform')}
            className="px-2 py-0.5 text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700 transition-colors"
          >
            Transform
          </button>
          <button
            type="button"
            onClick={() => handleApplyTemplate('aggregate')}
            className="px-2 py-0.5 text-[10px] bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700 transition-colors"
          >
            Aggregate
          </button>
        </div>
      </div>

      {/* Code Editor Area */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-mono text-cyan-400">function {entrypoint}(inputs)</span>
          <button
            type="button"
            onClick={handleValidate}
            disabled={isValidating}
            className="px-2 py-0.5 text-[10px] font-medium bg-cyan-950 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 rounded flex items-center gap-1 transition-colors"
          >
            <Play className="w-2.5 h-2.5" />
            {isValidating ? 'Validating...' : 'Validate Code'}
          </button>
        </div>

        <textarea
          value={code}
          onChange={(e) => handleCodeChange(e.target.value)}
          rows={9}
          spellCheck={false}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded p-2.5 font-mono text-[11px] text-slate-200 outline-none resize-y leading-relaxed"
          placeholder="function main(inputs) { ... }"
        />

        {/* Validation Status Feedback */}
        {validationErrors !== null && (
          <div>
            {validationErrors.length === 0 ? (
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-emerald-400 bg-emerald-950/40 border border-emerald-900/50 p-1.5 rounded">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                <span>JavaScript code syntax and security rules passed.</span>
              </div>
            ) : (
              <div className="space-y-1 text-[10px] font-mono text-rose-400 bg-rose-950/40 border border-rose-900/50 p-2 rounded">
                <div className="flex items-center gap-1.5 font-semibold text-rose-300">
                  <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                  <span>Validation Violations:</span>
                </div>
                <ul className="list-disc list-inside space-y-0.5 pl-1">
                  {validationErrors.map((err, idx) => (
                    <li key={idx}>{err}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Configuration Controls: Entrypoint & Timeout */}
      <div className="grid grid-cols-2 gap-2 pt-1 border-t border-slate-800">
        <div className="space-y-1">
          <label className="text-[10px] font-medium text-slate-400 block">Entrypoint</label>
          <input
            type="text"
            value={entrypoint}
            onChange={(e) => handleEntrypointChange(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1 font-mono text-[11px] text-slate-200 outline-none"
            placeholder="main"
          />
        </div>
        <div className="space-y-1">
          <label className="text-[10px] font-medium text-slate-400 block">Timeout (sec)</label>
          <input
            type="number"
            min={0.5}
            max={60}
            step={0.5}
            value={timeoutSecs}
            onChange={(e) => handleTimeoutChange(parseFloat(e.target.value) || 5.0)}
            className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1 font-mono text-[11px] text-slate-200 outline-none"
          />
        </div>
      </div>
    </div>
  );
};
