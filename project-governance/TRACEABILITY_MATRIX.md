# FlowForge — Requirements Traceability Matrix (RTM) (Stage 3 Verified)

**Document Version:** 1.5.0  
**Date:** 2026-11-05  
**Classification:** Baseline Governance Traceability  
**Framework Alignment:** 360° Project Engineering Framework v2.0, ATQE-001, AST-006, TMASM-017, DSE-008, POSRE-003, FBEE-018, PEDX-019, AE-020  
**Lifecycle Stage:** Stage 3 Visual Canvas, Node Configuration & Workflow Editing (VERIFIED & COMPLETED)  
**Evidence Standard:** Every requirement verified with passing automated test logs, inspectable source code, and clean native builds.

---

## 1. Traceability Standard

$$\text{Framework} \longrightarrow \text{Requirement ID} \longrightarrow \text{Architecture Component} \longrightarrow \text{Implementation Module} \longrightarrow \text{Automated Test} \longrightarrow \text{Evidence}$$

*Status Legend:*
- **SPECIFIED:** Defined in requirements; architecture contract established.
- **VERIFIED:** Validated by automated tests with passing test logs.
- **PARTIALLY VERIFIED:** Application-level controls verified; OS-level platform controls unverified or bounded by host safety constraints.
- **DEFERRED (Stage 4+):** Explicitly scheduled for later stages (Plugins, Script Sandboxes).

---

## 2. Requirements Traceability Matrix

| Requirement ID | Priority | Primary Framework | Architecture Component | Target Code Module | Verification Method | Associated Test Suite | Current Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **REQ-SYS-001** | P0 | FBEE-018, PEDX-019 | Desktop Shell | `src-tauri/` & `src/` | Tauri cargo check, desktop window launch, 3-cycle runtime supervisor verification | `tests/integration/test_native_runtime_loop.py`, `cargo check` | **VERIFIED** |
| **REQ-SYS-002** | P0 | FBEE-018, APIEG-016 | Python Backend Foundation | `engine/main.py`, `engine/routers/` | FastAPI health/version tests via HTTPX | `tests/backend/test_health.py` | **VERIFIED** |
| **REQ-SYS-003** | P0 | CAIEF-004, TMASM-017 | Security Boundary | `engine/main.py`, `engine/config.py` | Loopback socket binding, non-loopback rejection, zero-cloud dependency audit | `tests/backend/test_security_boundary.py`, `tests/integration/test_genuine_zero_egress.py` | **PARTIALLY VERIFIED** (OS-Level Unverified; App-Level Verified per ADR-019) |
| **REQ-SYS-004** | P0 | POSRE-003, DSE-008 | Process Manager | `src-tauri/src/process_manager.rs` | Spawn, health poll, Job Object kill, clean exit, crash supervision | `tests/integration/test_job_object_forced_kill.py`, `src-tauri/src/process_manager.rs (tests)` | **VERIFIED** |
| **REQ-DAG-001** | P0 | FBEE-018, AE-020, PEDX-019 | Visual Canvas Shell | `src/components/canvas/GraphCanvas.tsx` | Vitest React component test, node palette insertion, drag and snap-to-grid | `src/components/canvas/__tests__/GraphCanvas.test.tsx`, `src/components/toolbar/__tests__/ToolbarExecution.test.tsx` | **VERIFIED** |
| **REQ-DAG-002** | P0 | FBEE-018, DSE-008 | Live DAG Validator | `engine/dag/validator.py` | Kahn cycle detection, type matching, UI diagnostics drawer integration | `tests/unit/test_dag_validator.py`, `tests/backend/test_determinism.py`, `src/store/__tests__/workflowStore.test.ts` | **VERIFIED** |
| **REQ-DAG-003** | P0 | FBEE-018, AE-020 | Connection UX & Edge Deletion | `src/components/canvas/edges/CustomEdge.tsx` | Self-loop and duplicate edge rejection, deletable custom edge | `src/store/workflowStore.ts`, `src/components/canvas/edges/CustomEdge.tsx` | **VERIFIED** |
| **REQ-DAT-001** | P0 | DEDA-002, POSRE-003 | SQLite Persistence | `engine/persistence/db.py`, `migrations/` | Schema migration & CRUD unit test, foreign key strictness | `tests/backend/test_persistence.py`, `tests/backend/test_security_audit.py` | **VERIFIED** |
| **REQ-DAT-002** | P0 | DEDA-002, APIEG-016 | Versioned Workflow Serialization | `engine/schemas/workflow.py`, `src/services/api.ts` | Full graph serialization, position preservation `(x, y)` across save/load | `tests/backend/test_workflow_schema.py`, `src/store/__tests__/persistenceHistory.test.ts` | **VERIFIED** |
| **REQ-DAT-003** | P0 | DSE-008, DFIR-010 | Execution Run Persistence | `engine/persistence/runs.py`, `migrations/` | Migration 002, foreign key integrity, restart recovery & crash audit tests | `tests/backend/test_runs_persistence.py`, `tests/backend/test_recovery_and_cancellation.py` | **VERIFIED** |
| **REQ-RUN-001** | P1 | TMASM-017, AST-006 | Python Task Runner | `engine/runners/python_runner.py` | Subprocess isolation, AST safety visitor, timeout enforcement | `tests/unit/test_python_runner.py`, `tests/backend/test_script_nodes_execution.py` | **VERIFIED** |
| **REQ-RUN-002** | P1 | FBEE-018, AST-006 | JS Task Runner | `engine/runners/js_runner.py` | Node.js VM context sandbox, security token filter, timeout test | `tests/unit/test_js_runner.py`, `tests/backend/test_script_nodes_execution.py` | **VERIFIED** |
| **REQ-PLG-001** | P1 | APIEG-016, FBEE-018 | Plugin Registry & Manifest Loader | `engine/plugins/` | Dynamic manifest loading, REST discovery endpoint, inspector suite | `tests/unit/test_plugin_registry.py`, `tests/backend/test_plugins_api.py`, `src/components/inspector/__tests__/ScriptInspectors.test.tsx` | **VERIFIED** |
| **REQ-RUN-003** | P0 | FBEE-018, AE-020 | Async Execution Coordinator & UI | `engine/execution/coordinator.py`, `src/store/` | Live execution progress polling, status mapping on nodes | `tests/unit/test_execution_coordinator.py`, `tests/backend/test_runs_api.py`, `src/store/__tests__/workflowStore.test.ts` | **VERIFIED** |
| **REQ-RUN-004** | P0 | POSRE-003, TMASM-017 | State Machine & Audit | `engine/execution/state.py` | WorkflowRun & NodeRun transition matrix, terminal state lock | `tests/unit/test_state_machines.py`, `tests/backend/test_recovery_and_cancellation.py` | **VERIFIED** |
| **REQ-RUN-005** | P0 | AST-006, AE-020 | Builtin Deterministic Nodes | `engine/nodes/builtin/` | 5 deterministic node handlers, multi-tier determinism, merge collision semantics | `tests/unit/test_builtin_nodes.py`, `tests/backend/test_determinism.py` | **VERIFIED** |
| **REQ-RUN-006** | P0 | POSRE-003, TMASM-017 | Cancellation & Timeouts | `engine/execution/coordinator.py`, `src/components/toolbar/` | Immediate worker task cancellation, UI cancel button | `tests/unit/test_execution_coordinator.py`, `tests/backend/test_recovery_and_cancellation.py`, `src/store/__tests__/workflowStore.test.ts` | **VERIFIED** |
| **REQ-SEC-001** | P0 | IAM-013, TMASM-017 | IPC Session Auth | `engine/auth.py`, `src/services/api.ts` | 401 unauthorized on missing/invalid token, header injection | `tests/backend/test_auth.py`, `tests/backend/test_security_audit.py`, `src/services/__tests__/api.test.ts` | **VERIFIED** |
| **REQ-SEC-002** | P0 | TMASM-017, AST-006 | Tauri Security CSP | `src-tauri/tauri.conf.json` | CSP header inspection, capability audit, token hygiene in events | `tests/backend/test_security_boundary.py`, `tests/backend/test_security_audit.py` | **VERIFIED** |
| **REQ-UIX-001** | P0 | FBEE-018, PEDX-019 | Workstation Layout System | `src/components/layout/` | Desktop layout render, sidebar, toolbar, canvas, inspector, log drawer | `src/components/layout/__tests__/AppLayout.test.tsx`, `src/components/canvas/nodes/__tests__/BaseNode.test.tsx` | **VERIFIED** |
| **REQ-UIX-002** | P0 | FBEE-018, PEDX-019 | Node Inspector Suite | `src/components/inspector/` | Dedicated panels for 5 node handlers, input validation, live config sync | `src/components/inspector/__tests__/NodeInspectors.test.tsx` | **VERIFIED** |
| **REQ-UIX-003** | P0 | PEDX-019, DEDA-002 | Pure Undo/Redo & Shortcuts | `src/store/history.ts`, `src/components/layout/AppLayout.tsx` | Bounded immutable history (50), Ctrl+S/Z/Shift+Z, Delete/Backspace, Escape | `src/store/__tests__/history.test.ts`, `src/store/__tests__/persistenceHistory.test.ts`, `src/store/__tests__/undoRedoBoundary.test.ts` | **VERIFIED** |
| **REQ-UIX-004** | P0 | FBEE-018, AE-020 | Port Connection Safety & Type Validation | `src/store/workflowStore.ts`, `src/components/canvas/GraphCanvas.tsx` | Strict port type matching, self-loop and duplicate edge rejection with user warnings | `src/store/__tests__/connectionValidation.test.ts` | **VERIFIED** |
| **REQ-UIX-005** | P0 | FBEE-018, AE-020, PEDX-019 | Accessibility & Keyboard UX | `src/components/canvas/nodes/BaseNode.tsx`, `src/components/layout/AppLayout.tsx` | Keyboard shortcuts, focus safety in inputs, textual execution status badges | `src/components/__tests__/accessibilityKeyboard.test.tsx` | **VERIFIED** |
| **REQ-UIX-006** | P0 | DEDA-002, POSRE-003 | Save Concurrency & Data Integrity | `src/store/workflowStore.ts`, `engine/routers/workflows.py` | Concurrency lock on save, stale response protection, dirty state preservation on error | `src/store/__tests__/saveDataIntegrity.test.ts`, `tests/backend/test_workflow_lifecycle_persistence.py` | **VERIFIED** |
| **REQ-UIX-007** | P0 | DSE-008, APIEG-016 | WebSocket Streaming & Event Recovery | `engine/routers/runs.py`, `engine/events/bus.py` | Authenticated WebSocket streaming (1008 on failure), REST `/api/runs/{id}/events` chronological recovery | `tests/backend/test_websocket_and_event_recovery.py` | **VERIFIED** |
