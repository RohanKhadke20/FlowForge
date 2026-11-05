import React from 'react';
import {
  Terminal,
  X,
  AlertTriangle,
  History,
  FileJson,
  CheckCircle2,
  Clock,
} from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';

export const LogDrawer: React.FC = () => {
  const {
    systemLogs,
    isLogDrawerOpen,
    toggleLogDrawer,
    activeDrawerTab,
    setActiveDrawerTab,
    validationResult,
    runHistory,
    activeRun,
  } = useWorkflowStore();

  if (!isLogDrawerOpen) return null;

  return (
    <div
      className="h-56 bg-slate-900 border-t border-slate-800 flex flex-col z-30 select-none font-mono text-xs shadow-2xl"
      data-testid="log-drawer"
    >
      {/* Header & Tabs */}
      <div className="h-8 px-3 bg-slate-850 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-1">
          <button
            onClick={() => setActiveDrawerTab('logs')}
            className={`px-2.5 py-1 text-[11px] rounded flex items-center gap-1.5 transition-colors ${
              activeDrawerTab === 'logs'
                ? 'bg-slate-800 text-cyan-400 font-semibold border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Terminal className="w-3 h-3" />
            <span>Logs ({systemLogs.length})</span>
          </button>

          <button
            onClick={() => setActiveDrawerTab('validation')}
            className={`px-2.5 py-1 text-[11px] rounded flex items-center gap-1.5 transition-colors ${
              activeDrawerTab === 'validation'
                ? 'bg-slate-800 text-cyan-400 font-semibold border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {validationResult?.is_valid === false ? (
              <AlertTriangle className="w-3 h-3 text-rose-400" />
            ) : (
              <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            )}
            <span>Validation</span>
            {validationResult && !validationResult.is_valid && (
              <span className="text-[9px] px-1 py-0.2 rounded bg-rose-950 text-rose-400 font-bold">
                {validationResult.errors.length}
              </span>
            )}
          </button>

          <button
            onClick={() => setActiveDrawerTab('outputs')}
            className={`px-2.5 py-1 text-[11px] rounded flex items-center gap-1.5 transition-colors ${
              activeDrawerTab === 'outputs'
                ? 'bg-slate-800 text-cyan-400 font-semibold border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileJson className="w-3 h-3" />
            <span>Outputs & Payloads</span>
          </button>

          <button
            onClick={() => setActiveDrawerTab('history')}
            className={`px-2.5 py-1 text-[11px] rounded flex items-center gap-1.5 transition-colors ${
              activeDrawerTab === 'history'
                ? 'bg-slate-800 text-cyan-400 font-semibold border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <History className="w-3 h-3" />
            <span>Runs ({runHistory.length})</span>
          </button>
        </div>

        <button
          onClick={toggleLogDrawer}
          className="text-slate-500 hover:text-slate-300 transition-colors p-1"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Tab Panels */}
      <div className="flex-1 overflow-y-auto p-2.5 bg-slate-950/80 select-text">
        {/* Tab 1: System Logs */}
        {activeDrawerTab === 'logs' && (
          <div className="space-y-1">
            {systemLogs.map((log) => (
              <div key={log.id} className="flex items-start gap-2 text-[11px] leading-relaxed">
                <span className="text-slate-600 select-none">[{log.timestamp}]</span>
                <span
                  className={`uppercase text-[9px] px-1 py-0.2 rounded font-bold select-none ${
                    log.level === 'error'
                      ? 'bg-rose-950 text-rose-400 border border-rose-800'
                      : log.level === 'warn'
                      ? 'bg-amber-950 text-amber-400 border border-amber-800'
                      : 'bg-slate-800 text-cyan-400 border border-slate-700'
                  }`}
                >
                  {log.level}
                </span>
                <span className="text-slate-300 flex-1">{log.message}</span>
              </div>
            ))}
          </div>
        )}

        {/* Tab 2: Validation Diagnostics */}
        {activeDrawerTab === 'validation' && (
          <div className="space-y-2">
            {validationResult ? (
              validationResult.is_valid ? (
                <div className="p-3 bg-emerald-950/20 border border-emerald-900/60 rounded space-y-2">
                  <div className="flex items-center gap-2 text-emerald-400 font-semibold">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>DAG Validation Succeeded</span>
                  </div>
                  <div className="text-[11px] text-slate-300 space-y-1">
                    <div>
                      <span className="text-slate-500">Topological Scheduling Order: </span>
                      <span className="text-cyan-400 font-mono">
                        [{validationResult.topological_order.join(' -> ')}]
                      </span>
                    </div>
                    {validationResult.execution_levels && (
                      <div>
                        <span className="text-slate-500">Parallel Execution Levels: </span>
                        <span className="text-slate-300 font-mono">
                          {JSON.stringify(validationResult.execution_levels)}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              ) : (
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2 text-rose-400 font-semibold p-1">
                    <AlertTriangle className="w-4 h-4" />
                    <span>{validationResult.errors.length} Validation Violation(s)</span>
                  </div>
                  {validationResult.errors.map((err, idx) => (
                    <div
                      key={idx}
                      className="p-2 bg-rose-950/30 border border-rose-900/50 rounded text-slate-300 space-y-0.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-rose-400 font-mono">[{err.code}]</span>
                        {err.node_id && (
                          <span className="text-slate-500 text-[10px]">Node: {err.node_id}</span>
                        )}
                      </div>
                      <p className="text-[11px]">{err.message}</p>
                    </div>
                  ))}
                </div>
              )
            ) : (
              <div className="p-4 text-center text-slate-500">
                Click 'Validate' in the top toolbar to run Kahn's topological and contract validation.
              </div>
            )}
          </div>
        )}

        {/* Tab 3: Outputs & Payloads */}
        {activeDrawerTab === 'outputs' && (
          <div className="space-y-3">
            {activeRun ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between border-b border-slate-800 pb-1">
                  <span className="text-slate-400">Run ID: {activeRun.id}</span>
                  <span className="uppercase text-[9px] px-1 py-0.2 rounded bg-slate-800 text-cyan-400">
                    Status: {activeRun.status}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] mb-1">Final Workflow Outputs:</span>
                  <pre className="p-2 bg-slate-900 rounded border border-slate-800 text-[11px] text-emerald-400 overflow-x-auto">
                    {JSON.stringify(activeRun.outputs || {}, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="p-4 text-center text-slate-500">
                No active execution payload. Trigger execution to view live node outputs.
              </div>
            )}
          </div>
        )}

        {/* Tab 4: Execution Run History */}
        {activeDrawerTab === 'history' && (
          <div className="space-y-1.5">
            {runHistory.length === 0 ? (
              <div className="p-4 text-center text-slate-500">
                No past runs recorded for this workflow in SQLite persistence.
              </div>
            ) : (
              runHistory.map((run) => (
                <div
                  key={run.id}
                  className="p-2 bg-slate-900 border border-slate-800 rounded flex items-center justify-between"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-300 font-mono">{run.id}</span>
                      <span
                        className={`text-[9px] uppercase px-1 py-0.2 rounded font-bold ${
                          run.status === 'COMPLETED'
                            ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                            : run.status === 'RUNNING'
                            ? 'bg-cyan-950 text-cyan-400 border border-cyan-800'
                            : 'bg-rose-950 text-rose-400 border border-rose-800'
                        }`}
                      >
                        {run.status}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-slate-500 text-[10px]">
                      <span className="flex items-center gap-1">
                        <Clock className="w-2.5 h-2.5" />
                        {run.duration_ms}ms
                      </span>
                      <span>Trigger: {run.trigger_source}</span>
                      <span>Created: {new Date(run.created_at).toLocaleTimeString()}</span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
};
