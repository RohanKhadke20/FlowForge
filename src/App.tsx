import React, { useEffect } from 'react';
import { AppLayout } from './components/layout/AppLayout';
import { useWorkflowStore } from './store/workflowStore';
import { apiClient } from './services/api';

export const App: React.FC = () => {
  const { setBackendStatus, addLog } = useWorkflowStore();

  useEffect(() => {
    const initBackend = async () => {
      let targetPort = 8008;
      let targetToken: string | null = null;

      // Check if running inside native Tauri runtime
      if (typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window) {
        try {
          const { invoke } = await import('@tauri-apps/api/core');
          for (let i = 0; i < 25; i++) {
            try {
              const info = await invoke<{ port: number; token: string; connected: boolean }>('get_backend_info');
              if (info && info.connected) {
                targetPort = info.port;
                targetToken = info.token;
                break;
              }
            } catch {
              await new Promise((r) => setTimeout(r, 200));
            }
          }
        } catch (e) {
          console.warn('Tauri invoke not available:', e);
        }
      }

      apiClient.setConnection(targetPort, targetToken);

      try {
        const health = await apiClient.checkHealth();
        if (health.status === 'healthy') {
          setBackendStatus({ connected: true, port: targetPort, version: health.version });
          addLog('info', `Connected to FlowForge Backend (v${health.version}) on port ${targetPort}.`);
        }
      } catch {
        setBackendStatus({ connected: false, port: targetPort });
        addLog('error', `Failed to connect to backend on port ${targetPort}.`);
      }
    };

    initBackend();
  }, []);

  return <AppLayout />;
};

export default App;
