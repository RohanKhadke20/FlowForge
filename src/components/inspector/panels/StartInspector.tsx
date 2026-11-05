import React, { useState } from 'react';
import { StartNodeConfig } from '../../../types/workflow';

interface StartInspectorProps {
  config: StartNodeConfig;
  onChange: (config: Partial<StartNodeConfig>) => void;
}

export const StartInspector: React.FC<StartInspectorProps> = ({ config, onChange }) => {
  const [jsonText, setJsonText] = useState(
    JSON.stringify(config.default_payload || {}, null, 2)
  );
  const [jsonError, setJsonError] = useState<string | null>(null);

  const handleJsonChange = (val: string) => {
    setJsonText(val);
    try {
      const parsed = JSON.parse(val);
      setJsonError(null);
      onChange({ default_payload: parsed });
    } catch (e: any) {
      setJsonError(e.message || 'Invalid JSON format');
    }
  };

  return (
    <div className="space-y-3" data-testid="start-inspector">
      <div className="space-y-1">
        <label className="text-[11px] font-medium text-slate-300 block">
          Default Trigger Payload (JSON)
        </label>
        <p className="text-[10px] text-slate-500 leading-normal">
          Initial data provided to downstream nodes when no external trigger payload is supplied.
        </p>
      </div>

      <div className="space-y-1.5">
        <textarea
          value={jsonText}
          onChange={(e) => handleJsonChange(e.target.value)}
          rows={6}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded p-2 font-mono text-[11px] text-slate-200 outline-none resize-none leading-relaxed"
          placeholder="{}"
        />
        {jsonError && (
          <p className="text-[10px] font-mono text-rose-400 bg-rose-950/40 border border-rose-900/50 p-1.5 rounded">
            {jsonError}
          </p>
        )}
      </div>
    </div>
  );
};
