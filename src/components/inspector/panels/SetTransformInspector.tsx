import React, { useState } from 'react';
import { SetTransformConfig } from '../../../types/workflow';

interface SetTransformInspectorProps {
  config: SetTransformConfig;
  onChange: (config: Partial<SetTransformConfig>) => void;
}

export const SetTransformInspector: React.FC<SetTransformInspectorProps> = ({
  config,
  onChange,
}) => {
  const [passThrough, setPassThrough] = useState(config.pass_through !== false);
  const [setFieldsJson, setSetFieldsJson] = useState(
    JSON.stringify(config.set_fields || {}, null, 2)
  );
  const [extractFieldsJson, setExtractFieldsJson] = useState(
    JSON.stringify(config.extract_fields || {}, null, 2)
  );
  const [pickKeysText, setPickKeysText] = useState((config.pick_keys || []).join(', '));
  const [omitKeysText, setOmitKeysText] = useState((config.omit_keys || []).join(', '));

  const [setError, setSetError] = useState<string | null>(null);
  const [extractError, setExtractError] = useState<string | null>(null);

  const handlePassThroughToggle = (checked: boolean) => {
    setPassThrough(checked);
    onChange({ pass_through: checked });
  };

  const handleSetFieldsChange = (val: string) => {
    setSetFieldsJson(val);
    try {
      const parsed = JSON.parse(val);
      if (typeof parsed !== 'object' || Array.isArray(parsed) || parsed === null) {
        throw new Error('Must be a JSON object of key-value pairs');
      }
      setSetError(null);
      onChange({ set_fields: parsed });
    } catch (e: any) {
      setSetError(e.message || 'Invalid JSON object');
    }
  };

  const handleExtractFieldsChange = (val: string) => {
    setExtractFieldsJson(val);
    try {
      const parsed = JSON.parse(val);
      if (typeof parsed !== 'object' || Array.isArray(parsed) || parsed === null) {
        throw new Error('Must be a JSON object mapping target_key to dot_path');
      }
      setExtractError(null);
      onChange({ extract_fields: parsed });
    } catch (e: any) {
      setExtractError(e.message || 'Invalid JSON object');
    }
  };

  const handlePickKeysChange = (val: string) => {
    setPickKeysText(val);
    const keys = val
      .split(',')
      .map((k) => k.trim())
      .filter((k) => k.length > 0);
    onChange({ pick_keys: keys });
  };

  const handleOmitKeysChange = (val: string) => {
    setOmitKeysText(val);
    const keys = val
      .split(',')
      .map((k) => k.trim())
      .filter((k) => k.length > 0);
    onChange({ omit_keys: keys });
  };

  return (
    <div className="space-y-4" data-testid="set-transform-inspector">
      {/* Pass-through Toggle */}
      <div className="flex items-center justify-between p-2 bg-slate-950 rounded border border-slate-800">
        <div>
          <span className="text-[11px] font-medium text-slate-300 block">Pass-Through Source</span>
          <span className="text-[10px] text-slate-500 block">Include unmodified incoming fields</span>
        </div>
        <input
          type="checkbox"
          checked={passThrough}
          onChange={(e) => handlePassThroughToggle(e.target.checked)}
          className="accent-cyan-500 w-4 h-4 rounded cursor-pointer"
        />
      </div>

      {/* Set Fields */}
      <div className="space-y-1.5">
        <label className="text-[11px] font-medium text-slate-300 block">
          Set Static Fields (JSON Object)
        </label>
        <textarea
          value={setFieldsJson}
          onChange={(e) => handleSetFieldsChange(e.target.value)}
          rows={3}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded p-2 font-mono text-[10px] text-slate-200 outline-none resize-none leading-relaxed"
          placeholder='{"status": "processed"}'
        />
        {setError && (
          <p className="text-[10px] font-mono text-rose-400 bg-rose-950/40 border border-rose-900/50 p-1.5 rounded">
            {setError}
          </p>
        )}
      </div>

      {/* Extract Fields */}
      <div className="space-y-1.5">
        <label className="text-[11px] font-medium text-slate-300 block">
          Extract Dot Paths (JSON Object)
        </label>
        <textarea
          value={extractFieldsJson}
          onChange={(e) => handleExtractFieldsChange(e.target.value)}
          rows={3}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded p-2 font-mono text-[10px] text-slate-200 outline-none resize-none leading-relaxed"
          placeholder='{"user_id": "data.user.id"}'
        />
        {extractError && (
          <p className="text-[10px] font-mono text-rose-400 bg-rose-950/40 border border-rose-900/50 p-1.5 rounded">
            {extractError}
          </p>
        )}
      </div>

      {/* Pick Keys */}
      <div className="space-y-1">
        <label className="text-[11px] font-medium text-slate-300 block">
          Pick Keys (Comma Separated)
        </label>
        <input
          type="text"
          value={pickKeysText}
          onChange={(e) => handlePickKeysChange(e.target.value)}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
          placeholder="id, name, score"
        />
      </div>

      {/* Omit Keys */}
      <div className="space-y-1">
        <label className="text-[11px] font-medium text-slate-300 block">
          Omit Keys (Comma Separated)
        </label>
        <input
          type="text"
          value={omitKeysText}
          onChange={(e) => handleOmitKeysChange(e.target.value)}
          className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1.5 font-mono text-[11px] text-slate-200 outline-none"
          placeholder="secret, internal_token"
        />
      </div>
    </div>
  );
};
