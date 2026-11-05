import React, { useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  BackgroundVariant,
  NodeMouseHandler,
  EdgeMouseHandler,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { useWorkflowStore } from '../../store/workflowStore';
import { BaseNode } from './nodes/BaseNode';
import { CustomEdge } from './edges/CustomEdge';
import { Layers, Plus } from 'lucide-react';

export const GraphCanvas: React.FC = () => {
  const {
    nodes,
    edges,
    onNodesChange,
    onEdgesChange,
    onConnect,
    selectNode,
    selectEdge,
    addNode,
    isExecuting,
  } = useWorkflowStore();

  const nodeTypes = useMemo(() => ({ flowForgeNode: BaseNode as any }), []);
  const edgeTypes = useMemo(() => ({ flowForgeEdge: CustomEdge as any }), []);

  const handleNodeClick: NodeMouseHandler = (_, node) => {
    selectNode(node.id);
  };

  const handleEdgeClick: EdgeMouseHandler = (_, edge) => {
    selectEdge(edge.id);
  };

  const handlePaneClick = () => {
    selectNode(null);
    selectEdge(null);
  };

  const isValidConnection = (connection: any) => {
    if (connection.source === connection.target) return false;
    const sourceNode = nodes.find((n) => n.id === connection.source);
    const targetNode = nodes.find((n) => n.id === connection.target);
    if (!sourceNode || !targetNode) return false;

    const sourceHandle = connection.sourceHandle || (sourceNode.data.outputs?.[0]?.name ?? '');
    const targetHandle = connection.targetHandle || (targetNode.data.inputs?.[0]?.name ?? '');

    const sourcePort = sourceNode.data.outputs?.find((p) => p.name === sourceHandle);
    const targetPort = targetNode.data.inputs?.find((p) => p.name === targetHandle);

    if (sourcePort && targetPort) {
      return (
        sourcePort.port_type === 'any' ||
        targetPort.port_type === 'any' ||
        sourcePort.port_type === targetPort.port_type
      );
    }
    return true;
  };

  return (
    <div className="relative w-full h-full bg-slate-950 overflow-hidden" data-testid="graph-canvas">
      {nodes.length === 0 ? (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center pointer-events-none">
          <div className="max-w-md p-6 rounded-lg border border-slate-800 bg-slate-900/80 backdrop-blur text-center space-y-3 pointer-events-auto shadow-2xl">
            <div className="w-10 h-10 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center mx-auto text-cyan-400">
              <Layers className="w-5 h-5" />
            </div>
            <h3 className="text-sm font-semibold text-slate-200">Empty Workflow Canvas</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Design a deterministic automation graph by connecting typed ports between trigger and processing nodes.
            </p>
            <div className="pt-2 flex justify-center gap-2">
              <button
                onClick={() => addNode('start', 'Start Entry')}
                className="px-3 py-1.5 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded flex items-center gap-1.5 transition-colors shadow-md"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Start Node
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange as any}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        isValidConnection={isValidConnection}
        onNodeClick={handleNodeClick}
        onEdgeClick={handleEdgeClick}
        onPaneClick={handlePaneClick}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        snapToGrid
        snapGrid={[16, 16]}
        nodesDraggable={!isExecuting}
        elementsSelectable={!isExecuting}
        className="flowforge-canvas"
        minZoom={0.2}
        maxZoom={2.0}
        defaultEdgeOptions={{
          type: 'flowForgeEdge',
          style: { stroke: '#64748b', strokeWidth: 1.5 },
        }}
      >
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} color="#334155" />
        <Controls
          className="!bg-slate-900 !border-slate-800 !shadow-lg [&>button]:!bg-slate-900 [&>button]:!border-slate-800 [&>button]:!text-slate-300 [&>button:hover]:!bg-slate-800"
          showInteractive={false}
        />
        <MiniMap
          nodeStrokeColor="#475569"
          nodeColor="#1e293b"
          maskColor="rgba(10, 15, 29, 0.7)"
          className="!bg-slate-900 !border-slate-800 !rounded !overflow-hidden"
          style={{ width: 130, height: 90 }}
        />
      </ReactFlow>
    </div>
  );
};
