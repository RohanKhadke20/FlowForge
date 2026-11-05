import React, { useState } from 'react';
import { X, Plus, FolderOpen, GitBranch, Calendar } from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';

export const WorkflowsModal: React.FC = () => {
  const {
    isWorkflowsModalOpen,
    toggleWorkflowsModal,
    availableWorkflows,
    loadWorkflow,
    createWorkflow,
    workflowId,
  } = useWorkflowStore();

  const [newWfName, setNewWfName] = useState('');
  const [newWfDesc, setNewWfDesc] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isWorkflowsModalOpen) return null;

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWfName.trim()) return;
    setIsCreating(true);
    setError(null);
    try {
      await createWorkflow(newWfName.trim(), newWfDesc.trim());
      setNewWfName('');
      setNewWfDesc('');
    } catch (err: any) {
      setError(err.message || 'Failed to create workflow');
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-xl bg-slate-900 border border-slate-800 rounded-lg shadow-2xl flex flex-col overflow-hidden text-xs">
        {/* Header */}
        <div className="h-11 px-4 bg-slate-850 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2 text-slate-200 font-semibold">
            <GitBranch className="w-4 h-4 text-cyan-400" />
            <span>Workflow Projects & Persistence</span>
          </div>
          <button
            onClick={() => toggleWorkflowsModal(false)}
            className="text-slate-400 hover:text-slate-200 transition-colors p-1"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4 max-h-[70vh] overflow-y-auto">
          {/* Create Form */}
          <form onSubmit={handleCreate} className="p-3 bg-slate-950 border border-slate-800 rounded space-y-2">
            <span className="text-[11px] font-semibold text-slate-300 block">Create New Workflow</span>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              <input
                type="text"
                value={newWfName}
                onChange={(e) => setNewWfName(e.target.value)}
                placeholder="Workflow Name (e.g. Daily Data Ingest)"
                className="bg-slate-900 border border-slate-800 focus:border-cyan-500 rounded px-2.5 py-1.5 text-slate-200 outline-none"
                required
              />
              <input
                type="text"
                value={newWfDesc}
                onChange={(e) => setNewWfDesc(e.target.value)}
                placeholder="Description (Optional)"
                className="bg-slate-900 border border-slate-800 focus:border-cyan-500 rounded px-2.5 py-1.5 text-slate-200 outline-none"
              />
            </div>
            {error && <p className="text-rose-400 text-[10px] font-mono">{error}</p>}
            <button
              type="submit"
              disabled={isCreating || !newWfName.trim()}
              className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white rounded font-medium flex items-center gap-1.5 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              {isCreating ? 'Creating...' : 'Create Workflow'}
            </button>
          </form>

          {/* List Workflows */}
          <div className="space-y-2">
            <span className="text-[11px] font-semibold text-slate-300 block">
              Saved Local Workflows ({availableWorkflows.length})
            </span>
            <div className="space-y-1.5">
              {availableWorkflows.length === 0 ? (
                <div className="p-4 text-center text-slate-500 bg-slate-950/40 rounded border border-slate-800">
                  No workflows found. Create one above to get started.
                </div>
              ) : (
                availableWorkflows.map((wf) => {
                  const isCurrent = wf.id === workflowId;
                  return (
                    <div
                      key={wf.id}
                      className={`p-2.5 rounded border transition-colors flex items-center justify-between ${
                        isCurrent
                          ? 'bg-cyan-950/30 border-cyan-800/80'
                          : 'bg-slate-950 border-slate-800 hover:border-slate-700'
                      }`}
                    >
                      <div className="space-y-0.5 overflow-hidden pr-2">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-slate-200 truncate">{wf.name}</span>
                          {isCurrent && (
                            <span className="text-[9px] uppercase px-1 py-0.2 rounded bg-cyan-900/60 text-cyan-300 border border-cyan-700 font-mono">
                              Active
                            </span>
                          )}
                        </div>
                        {wf.description && (
                          <p className="text-[10px] text-slate-500 truncate">{wf.description}</p>
                        )}
                        <div className="flex items-center gap-3 text-[9px] text-slate-600 font-mono">
                          <span>ID: {wf.id}</span>
                          <span className="flex items-center gap-1">
                            <Calendar className="w-2.5 h-2.5" />
                            {new Date(wf.updated_at).toLocaleDateString()}
                          </span>
                        </div>
                      </div>

                      <button
                        onClick={() => loadWorkflow(wf.id)}
                        disabled={isCurrent}
                        className={`px-2.5 py-1 rounded text-[11px] font-medium flex items-center gap-1 transition-colors ${
                          isCurrent
                            ? 'bg-slate-800 text-slate-500 cursor-default'
                            : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                        }`}
                      >
                        <FolderOpen className="w-3.5 h-3.5" />
                        {isCurrent ? 'Loaded' : 'Open'}
                      </button>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
