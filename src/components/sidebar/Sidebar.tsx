import React from 'react';
import { GitBranch, History, ShieldCheck } from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';

interface SidebarProps {
  currentTab: string;
  onTabChange: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentTab, onTabChange }) => {
  const { toggleWorkflowsModal, setActiveDrawerTab, isLogDrawerOpen, toggleLogDrawer } =
    useWorkflowStore();

  const handleNavClick = (id: string) => {
    onTabChange(id);
    if (id === 'workflows') {
      toggleWorkflowsModal(true);
    } else if (id === 'history') {
      setActiveDrawerTab('history');
      if (!isLogDrawerOpen) toggleLogDrawer();
    }
  };

  return (
    <aside className="w-14 bg-slate-900 border-r border-slate-800 flex flex-col justify-between items-center py-3 select-none z-20">
      {/* Brand Icon */}
      <div className="flex flex-col items-center gap-4">
        <div className="w-9 h-9 rounded bg-cyan-600/20 border border-cyan-500/40 flex items-center justify-center text-cyan-400 font-mono font-bold text-sm shadow-sm">
          FF
        </div>

        {/* Navigation Items */}
        <nav className="flex flex-col gap-2 mt-2">
          <button
            onClick={() => handleNavClick('workflows')}
            title="Workflow Projects (Open/Create)"
            className={`w-9 h-9 rounded flex items-center justify-center transition-colors ${
              currentTab === 'workflows'
                ? 'bg-slate-800 text-cyan-400 border border-slate-700'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            <GitBranch className="w-4 h-4" />
          </button>

          <button
            onClick={() => handleNavClick('history')}
            title="Execution History & Runs"
            className={`w-9 h-9 rounded flex items-center justify-center transition-colors ${
              currentTab === 'history'
                ? 'bg-slate-800 text-cyan-400 border border-slate-700'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            <History className="w-4 h-4" />
          </button>
        </nav>
      </div>

      {/* Security & Local-First Indicator */}
      <div className="flex flex-col items-center gap-1">
        <div
          title="Air-Gapped & Local-First: Zero Cloud Egress"
          className="w-7 h-7 rounded-full bg-emerald-950/60 border border-emerald-800/60 flex items-center justify-center text-emerald-400 shadow-sm"
        >
          <ShieldCheck className="w-3.5 h-3.5" />
        </div>
        <span className="text-[9px] font-mono text-slate-500">LOCAL</span>
      </div>
    </aside>
  );
};
