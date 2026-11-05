import React, { useState, useEffect } from 'react';
import { Sidebar } from '../sidebar/Sidebar';
import { Toolbar } from '../toolbar/Toolbar';
import { GraphCanvas } from '../canvas/GraphCanvas';
import { InspectorPanel } from '../inspector/InspectorPanel';
import { LogDrawer } from '../logs/LogDrawer';
import { WorkflowsModal } from '../sidebar/WorkflowsModal';
import { useWorkflowStore } from '../../store/workflowStore';

export const AppLayout: React.FC = () => {
  const [currentTab, setCurrentTab] = useState('workflows');
  const {
    saveWorkflow,
    undo,
    redo,
    deleteSelectedElements,
    selectNode,
    selectEdge,
    isExecuting,
  } = useWorkflowStore();

  // Global Keyboard Navigation & Shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't intercept inputs inside textareas or input fields
      const target = e.target as HTMLElement;
      const isInput =
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.isContentEditable;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        saveWorkflow().catch(() => {});
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (!isExecuting) redo();
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (!isExecuting) undo();
        return;
      }

      if ((e.key === 'Delete' || e.key === 'Backspace') && !isInput) {
        if (!isExecuting) {
          e.preventDefault();
          deleteSelectedElements();
        }
        return;
      }

      if (e.key === 'Escape') {
        selectNode(null);
        selectEdge(null);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [saveWorkflow, undo, redo, deleteSelectedElements, selectNode, selectEdge, isExecuting]);

  return (
    <div
      className="flex h-screen w-screen bg-slate-950 text-slate-100 overflow-hidden font-sans"
      data-testid="app-layout"
    >
      {/* 1. Global Navigation Sidebar */}
      <Sidebar currentTab={currentTab} onTabChange={setCurrentTab} />

      {/* 2. Primary Technical Workstation Container */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        {/* Top Header / Action Toolbar */}
        <Toolbar />

        {/* Central Workspace Area: Canvas + Inspector */}
        <div className="flex-1 flex min-h-0 relative">
          <main className="flex-1 relative h-full">
            <GraphCanvas />
          </main>

          {/* Contextual Node Inspector Panel */}
          <InspectorPanel />
        </div>

        {/* Collapsible Execution & System Log Drawer */}
        <LogDrawer />
      </div>

      {/* Workflow Projects Modal */}
      <WorkflowsModal />
    </div>
  );
};
