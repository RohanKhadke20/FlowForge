import React, { useState } from 'react';
import {
  Save,
  Plus,
  PanelRight,
  Terminal,
  Play,
  Square,
  CheckSquare,
  GitFork,
  Merge,
  ArrowRightCircle,
  Sliders,
  Undo2,
  Redo2,
  FolderOpen,
  Code2,
  FileCode,
} from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';

export const Toolbar: React.FC = () => {
  const {
    workflowName,
    setWorkflowMeta,
    workflowId,
    workflowDescription,
    addNode,
    toggleInspector,
    toggleLogDrawer,
    isInspectorOpen,
    isLogDrawerOpen,
    backendStatus,
    isExecuting,
    startExecution,
    cancelExecution,
    validateCurrentGraph,
    saveWorkflow,
    isSaving,
    isDirty,
    canUndo,
    canRedo,
    undo,
    redo,
    toggleWorkflowsModal,
    activeVersion,
  } = useWorkflowStore();

  const [isAddMenuOpen, setIsAddMenuOpen] = useState(false);

  // Built-in node types and Stage 4 script nodes
  const nodeCatalog = [
    { type: 'start', label: 'Start Entry', icon: Play },
    { type: 'set', label: 'Set / Transform', icon: Sliders },
    { type: 'condition', label: 'Condition Branch', icon: GitFork },
    { type: 'merge', label: 'Merge Streams', icon: Merge },
    { type: 'end', label: 'End Terminal', icon: ArrowRightCircle },
    { type: 'python_script', label: 'Python Script', icon: Code2 },
    { type: 'javascript_script', label: 'JavaScript Script', icon: FileCode },
  ];

  const handleAddNode = (type: string, label: string) => {
    addNode(type, label);
    setIsAddMenuOpen(false);
  };

  const handleSave = async () => {
    await saveWorkflow();
  };

  return (
    <header className="h-12 bg-slate-900 border-b border-slate-800 flex items-center justify-between px-3 select-none z-20">
      {/* Left: Project title, Save, Open & Undo/Redo */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => toggleWorkflowsModal(true)}
          title="Open Workflows Manager"
          className="px-2 py-1 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded flex items-center gap-1.5 transition-colors"
        >
          <FolderOpen className="w-3.5 h-3.5 text-cyan-400" />
          <span className="hidden sm:inline">Projects</span>
        </button>

        <div className="flex items-center gap-1.5 pl-1">
          <input
            type="text"
            value={workflowName}
            onChange={(e) => setWorkflowMeta(workflowId, e.target.value, workflowDescription)}
            className="bg-transparent border border-transparent hover:border-slate-700 focus:border-cyan-500 rounded px-2 py-1 text-xs font-semibold text-slate-100 outline-none w-44 transition-colors"
            placeholder="Workflow Title"
          />
          <span className="text-[10px] font-mono text-slate-500 bg-slate-950 px-1.5 py-0.5 rounded border border-slate-800">
            v{activeVersion}
          </span>
          {isDirty && (
            <span
              title="Unsaved changes in graph"
              className="w-2 h-2 rounded-full bg-amber-400 animate-pulse"
            />
          )}
        </div>

        <button
          onClick={handleSave}
          disabled={isSaving || !isDirty}
          className="px-2.5 py-1 text-xs font-medium bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 border border-slate-700 rounded flex items-center gap-1.5 transition-colors"
        >
          <Save className="w-3.5 h-3.5 text-slate-400" />
          <span>{isSaving ? 'Saving...' : 'Save'}</span>
        </button>

        {/* Undo / Redo */}
        <div className="flex items-center border-l border-slate-800 pl-2 gap-1">
          <button
            onClick={undo}
            disabled={!canUndo || isExecuting}
            title="Undo (Ctrl+Z)"
            className="p-1.5 rounded text-slate-400 hover:text-slate-200 hover:bg-slate-800 disabled:opacity-30 disabled:pointer-events-none transition-colors"
          >
            <Undo2 className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={redo}
            disabled={!canRedo || isExecuting}
            title="Redo (Ctrl+Shift+Z)"
            className="p-1.5 rounded text-slate-400 hover:text-slate-200 hover:bg-slate-800 disabled:opacity-30 disabled:pointer-events-none transition-colors"
          >
            <Redo2 className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Add Node Dropdown */}
        <div className="relative border-l border-slate-800 pl-2">
          <button
            disabled={isExecuting}
            onClick={() => setIsAddMenuOpen(!isAddMenuOpen)}
            className="px-2.5 py-1 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white rounded flex items-center gap-1.5 transition-colors shadow-sm"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Node
          </button>

          {isAddMenuOpen && (
            <div className="absolute top-full left-2 mt-1 w-52 bg-slate-900 border border-slate-800 rounded shadow-xl py-1 z-50">
              <div className="px-3 py-1 text-[10px] font-mono uppercase text-slate-500 border-b border-slate-800">
                Stage 2/3 Builtin Handlers
              </div>
              {nodeCatalog.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.type}
                    onClick={() => handleAddNode(item.type, item.label)}
                    className="w-full px-3 py-1.5 text-left text-xs text-slate-300 hover:text-white hover:bg-slate-800 flex items-center gap-2 transition-colors"
                  >
                    <Icon className="w-3.5 h-3.5 text-cyan-400" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Right: Validation, Run Controls & Panels */}
      <div className="flex items-center gap-2">
        {/* Backend Status Chip */}
        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[11px] font-mono">
          <div
            className={`w-2 h-2 rounded-full ${
              backendStatus.connected ? 'bg-emerald-400' : 'bg-amber-400'
            }`}
          />
          <span className="text-slate-400">
            {backendStatus.connected ? `Core :${backendStatus.port}` : 'Local Core'}
          </span>
        </div>

        {/* Validate DAG */}
        <button
          onClick={() => validateCurrentGraph()}
          disabled={isExecuting}
          className="px-2.5 py-1 text-xs font-medium bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 border border-slate-700 rounded flex items-center gap-1.5 transition-colors"
        >
          <CheckSquare className="w-3.5 h-3.5 text-cyan-400" />
          Validate
        </button>

        {/* Execution Control */}
        {isExecuting ? (
          <button
            onClick={() => cancelExecution()}
            className="px-3 py-1 text-xs font-medium bg-rose-600 hover:bg-rose-500 text-white rounded flex items-center gap-1.5 transition-colors shadow-sm"
          >
            <Square className="w-3.5 h-3.5" />
            Cancel Run
          </button>
        ) : (
          <button
            onClick={() => startExecution()}
            className="px-3 py-1 text-xs font-medium bg-emerald-600 hover:bg-emerald-500 text-white rounded flex items-center gap-1.5 transition-colors shadow-sm"
          >
            <Play className="w-3.5 h-3.5" />
            Execute
          </button>
        )}

        <div className="h-4 w-px bg-slate-800 mx-1" />

        {/* View Toggles */}
        <button
          onClick={toggleLogDrawer}
          title="Toggle System / Execution Logs"
          className={`p-1.5 rounded transition-colors ${
            isLogDrawerOpen
              ? 'bg-slate-800 text-cyan-400 border border-slate-700'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Terminal className="w-4 h-4" />
        </button>

        <button
          onClick={toggleInspector}
          title="Toggle Node Inspector"
          className={`p-1.5 rounded transition-colors ${
            isInspectorOpen
              ? 'bg-slate-800 text-cyan-400 border border-slate-700'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <PanelRight className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
};
