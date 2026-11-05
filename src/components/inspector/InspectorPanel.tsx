import React from 'react';
import { X, Sliders, ArrowDownRight, ArrowUpRight } from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';
import { StartInspector } from './panels/StartInspector';
import { SetTransformInspector } from './panels/SetTransformInspector';
import { ConditionInspector } from './panels/ConditionInspector';
import { MergeInspector } from './panels/MergeInspector';
import { EndInspector } from './panels/EndInspector';
import { PythonScriptInspector } from './panels/PythonScriptInspector';
import { JavaScriptScriptInspector } from './panels/JavaScriptScriptInspector';

export const InspectorPanel: React.FC = () => {
  const {
    nodes,
    selectedNodeId,
    isInspectorOpen,
    toggleInspector,
    updateNodeConfig,
    updateNodeLabel,
  } = useWorkflowStore();

  if (!isInspectorOpen) return null;

  const selectedNode = nodes.find((n) => n.id === selectedNodeId);

  const renderNodeConfigInspector = () => {
    if (!selectedNode) return null;

    const config = selectedNode.data.config || {};
    const handleConfigChange = (updatedConfig: Record<string, unknown>) => {
      updateNodeConfig(selectedNode.id, updatedConfig);
    };

    switch (selectedNode.data.type) {
      case 'start':
        return <StartInspector config={config} onChange={handleConfigChange} />;
      case 'set':
        return <SetTransformInspector config={config} onChange={handleConfigChange} />;
      case 'condition':
        return <ConditionInspector config={config} onChange={handleConfigChange} />;
      case 'merge':
        return <MergeInspector config={config} onChange={handleConfigChange} />;
      case 'end':
        return <EndInspector config={config} onChange={handleConfigChange} />;
      case 'python_script':
        return <PythonScriptInspector config={config as any} onChange={handleConfigChange} />;
      case 'javascript_script':
        return <JavaScriptScriptInspector config={config as any} onChange={handleConfigChange} />;
      default:
        return (
          <div className="p-3 bg-slate-950 border border-slate-800 rounded text-slate-500 font-mono text-[11px]">
            No specialized configuration panel for node type '{selectedNode.data.type}'.
          </div>
        );
    }
  };

  return (
    <aside
      className="w-80 bg-slate-900 border-l border-slate-800 flex flex-col z-20 select-none overflow-hidden"
      data-testid="inspector-panel"
    >
      {/* Inspector Header */}
      <div className="h-10 px-3 bg-slate-850 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
          <Sliders className="w-3.5 h-3.5 text-cyan-400" />
          <span>Node Configuration</span>
        </div>
        <button
          onClick={toggleInspector}
          className="text-slate-500 hover:text-slate-300 transition-colors p-1"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Inspector Body */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4 text-xs">
        {selectedNode ? (
          <>
            {/* Identity & Label Group */}
            <div className="space-y-2">
              <label className="text-[10px] font-mono uppercase text-slate-400 font-bold">
                Node Properties
              </label>
              <div className="space-y-2">
                <div>
                  <span className="text-[11px] text-slate-400 block mb-1">Display Label</span>
                  <input
                    type="text"
                    value={selectedNode.data.label}
                    onChange={(e) => updateNodeLabel(selectedNode.id, e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 focus:border-cyan-500 rounded px-2 py-1 font-mono text-[11px] text-slate-200 outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <span className="text-[10px] text-slate-500 block">Identifier</span>
                    <span className="font-mono text-slate-300 text-[10px] bg-slate-950 px-2 py-1 rounded block border border-slate-800 truncate">
                      {selectedNode.id}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Handler</span>
                    <span className="font-mono text-cyan-400 text-[10px] bg-slate-950 px-2 py-1 rounded block border border-slate-800">
                      {selectedNode.data.type}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Ports Specification */}
            <div className="space-y-2 border-t border-slate-800/80 pt-3">
              <label className="text-[10px] font-mono uppercase text-slate-400 font-bold">
                Port Contracts
              </label>
              <div className="space-y-1.5">
                {selectedNode.data.inputs.map((port) => (
                  <div
                    key={port.name}
                    className="flex items-center justify-between text-[11px] bg-slate-950 px-2 py-1 rounded border border-slate-800"
                  >
                    <span className="flex items-center gap-1 text-slate-300">
                      <ArrowDownRight className="w-3 h-3 text-cyan-400" />
                      {port.name}
                    </span>
                    <span className="font-mono text-[10px] text-slate-500">{port.port_type}</span>
                  </div>
                ))}

                {selectedNode.data.outputs.map((port) => (
                  <div
                    key={port.name}
                    className="flex items-center justify-between text-[11px] bg-slate-950 px-2 py-1 rounded border border-slate-800"
                  >
                    <span className="flex items-center gap-1 text-slate-300">
                      <ArrowUpRight className="w-3 h-3 text-emerald-400" />
                      {port.name}
                    </span>
                    <span className="font-mono text-[10px] text-slate-500">{port.port_type}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Specialized Config Inspector */}
            <div className="space-y-2 border-t border-slate-800/80 pt-3">
              <label className="text-[10px] font-mono uppercase text-slate-400 font-bold">
                Behavior Parameters
              </label>
              {renderNodeConfigInspector()}
            </div>
          </>
        ) : (
          <div className="h-48 flex flex-col items-center justify-center text-center text-slate-500 space-y-2">
            <Sliders className="w-6 h-6 text-slate-600" />
            <p className="text-[11px]">Select a node on the canvas to configure its behavior and properties.</p>
          </div>
        )}
      </div>
    </aside>
  );
};
