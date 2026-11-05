# FlowForge — Engineering Requirements Specification (Stage 3 Complete)

**Document Version:** 1.4.0  
**Date:** 2026-11-04  
**Classification:** Baseline Requirements Specification  
**Framework Alignment:** Master Framework Registry v3.0, 360° Project Engineering Framework v2.0  
**Lifecycle Stage:** Stage 3 Visual Canvas, Node Configuration & Workflow Editing (COMPLETED & VERIFIED)  
**Evidence Standard:** Every acceptance criterion must be verifiable by passing automated tests, inspectable source code, and recorded evidence logs.

---

## 1. Requirements Governance & Priority Model

Requirements are categorized using the standard engineering priority model:
- **P0 (Critical / Blocker):** Foundational architecture, core security boundaries, persistence, process lifecycle, deterministic execution engine, visual canvas workstation, and node configuration.
- **P1 (High):** Standard node handlers, live canvas highlighting, cancellation controls, and audit logs.
- **P2 (Medium):** Advanced canvas UX, node library expansion, scheduling.
- **P3 (Low / Polish):** Theming, export/import packaging, performance micro-optimizations.

---

## 2. Detailed Functional Requirements

### 2.1 System Architecture & Runtime (SYS)

#### REQ-SYS-001: Native Desktop Shell (Tauri v2 + React)
- **Priority:** P0 (Stage 1 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Desktop Architecture (FBEE-018, PEDX-019)
- **Rationale:** FlowForge runs as a lightweight native desktop application on Windows 11 without cloud dependencies.
- **Verification Method:** Clean cargo check/build and 3-cycle native runtime test.

#### REQ-SYS-002: Headless Python Backend Foundation
- **Priority:** P0 (Stage 1 / Stage 2 Verified)
- **Status:** **VERIFIED**
- **Category:** Architecture & Platform (FBEE-018, APIEG-016)
- **Rationale:** Decoupled Python 3.13 backend providing typed REST and WebSocket services.
- **Verification Method:** Pytest unit and integration test suite via HTTPX client.

#### REQ-SYS-003: Zero Cloud Runtime Egress Enforcement
- **Priority:** P0 (Stage 1 / Stage 2 Verified)
- **Status:** **PARTIALLY VERIFIED (Application-Level Verified; OS-Level Isolation NOT VERIFIED per ADR-019)**
- **Category:** Security & Compliance (CAIEF-004, TMASM-017)
- **Rationale:** Total offline capability and privacy guarantee; zero telemetry, zero cloud APIs, zero external AI calls.
- **Verification Method:** Loopback binding validation (`127.0.0.1`), DNS monkeypatch blocks, and `netstat` socket sampling (`tests/integration/test_genuine_zero_egress.py`). Host-level Windows Firewall packet filtering remains unverified to preserve user's global host system integrity per ADR-019.

#### REQ-SYS-004: Native Backend Process Lifecycle Management
- **Priority:** P0 (Stage 1 / Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Systems & Reliability (POSRE-003, DSE-008)
- **Rationale:** Win32 Job Objects with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` in Rust process supervisor.
- **Verification Method:** 3-cycle native runtime supervisor test (`tests/integration/test_native_runtime_loop.py`).

---

### 2.2 Visual Canvas & Workflow Editing (DAG / UIX)

#### REQ-DAG-001: Interactive Visual Canvas & Node Management
- **Priority:** P0 (Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Canvas Engineering (FBEE-018, AE-020, PEDX-019)
- **Rationale:** Full interactive visual workflow editor supporting node creation, dragging, snap-to-grid, selection, deletion, and minimap.
- **Acceptance Criteria:**
  1. Add, move, select, and delete nodes on the canvas.
  2. Empty canvas state with direct action to insert a Start node.
  3. Snap-to-grid alignment (16x16) and minimap navigation.
- **Verification Method:** Vitest unit test suite in `src/components/canvas/__tests__/GraphCanvas.test.tsx` and `src/components/toolbar/__tests__/ToolbarExecution.test.tsx`.

#### REQ-DAG-002: Live DAG Validation & Structured Diagnostics
- **Priority:** P0 (Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Graph Theory & Validation (FBEE-018, DSE-008)
- **Rationale:** Live Kahn cycle detection, type matching, and topological sorting exposed directly to the user interface.
- **Acceptance Criteria:**
  1. Detects cycles, self-loops, and duplicate edges.
  2. UI displays structured error list or topological execution order in drawer.
- **Verification Method:** `tests/unit/test_dag_validator.py` and `src/store/__tests__/workflowStore.test.ts`.

#### REQ-DAG-003: Typed Port Connection UX & Error Prevention
- **Priority:** P0 (Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Interaction Design & Safety (FBEE-018, AE-020)
- **Rationale:** Prohibits invalid visual connections (self-loops, duplicate edges) with immediate feedback.
- **Acceptance Criteria:**
  1. Prevents connecting a node to itself.
  2. Prevents connecting identical source and target handles twice.
  3. Custom deletable edges with interactive hover actions.
- **Verification Method:** Store connection logic in `src/store/workflowStore.ts` and `src/components/canvas/edges/CustomEdge.tsx`.

#### REQ-UIX-001: Technical Engineering Workstation Layout
- **Priority:** P0 (Stage 1 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** UI Design System (FBEE-018, PEDX-019)
- **Rationale:** Dark technical workstation layout with navigation sidebar, toolbar, canvas, collapsible node inspector, and multi-tab execution drawer.
- **Verification Method:** Vitest component tests in `src/components/layout/__tests__/AppLayout.test.tsx`.

#### REQ-UIX-002: Reusable Node Inspector Configuration Suite
- **Priority:** P0 (Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** UX & Configuration (FBEE-018, PEDX-019)
- **Rationale:** Type-safe, dedicated configuration panels for all 5 built-in node handlers (`start`, `set`, `condition`, `merge`, `end`).
- **Acceptance Criteria:**
  1. Start: Default JSON payload editor with real-time format validation.
  2. Set: Pass-through toggle, static field injection, dot-path extraction, pick/omit keys.
  3. Condition: Operator dropdown (12 backend-supported ops), baseline value input, branch descriptions.
  4. Merge: Strategies (`combine_keys`, `as_list`, `first_completed`) with ADR-018 non-determinism advisory, collision resolution.
  5. End: Terminal packaging description and result contracts.
- **Verification Method:** Vitest suite in `src/components/inspector/__tests__/NodeInspectors.test.tsx`.

#### REQ-UIX-003: Pure Immutable Undo/Redo & Keyboard Shortcuts
- **Priority:** P0 (Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Productivity & Architecture (PEDX-019, DEDA-002)
- **Rationale:** Bounded (max 50) history stack capturing structural edits without polluting history with live execution updates.
- **Acceptance Criteria:**
  1. Undo/redo for node additions, removals, movement, edge creation, and configuration updates.
  2. Keyboard shortcuts: `Ctrl+S` (Save), `Ctrl+Z` (Undo), `Ctrl+Shift+Z` (Redo), `Delete`/`Backspace` (Delete selected), `Escape` (Deselect).
- **Verification Method:** Vitest suites in `src/store/__tests__/history.test.ts` and `src/store/__tests__/persistenceHistory.test.ts`.

---

### 2.3 Persistence & Serialization (DAT)

#### REQ-DAT-001: SQLite Local Database Persistence
- **Priority:** P0 (Stage 1 / Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Data & Storage (DEDA-002, POSRE-003)
- **Rationale:** Local persistence with WAL mode, foreign keys, and atomic transactions.
- **Verification Method:** Pytest suite in `tests/backend/test_persistence.py`.

#### REQ-DAT-002: Versioned Workflow Model Serialization & Layout Preservation
- **Priority:** P0 (Stage 1 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Data Engineering (DEDA-002, APIEG-016)
- **Rationale:** Bidirectional graph serialization between visual canvas and backend Pydantic models preserving node positions `(x, y)` and edge handles across saves and reloads.
- **Acceptance Criteria:**
  1. Graph serialization adheres to `WorkflowGraphDTO` schema.
  2. Saving increments version number and updates timestamp.
  3. Reopening restores node positions and edge handles exactly.
- **Verification Method:** Vitest integration test in `src/store/__tests__/persistenceHistory.test.ts`.

#### REQ-DAT-003: Execution Run and Event Persistence
- **Priority:** P0 (Stage 2 Verified)
- **Status:** **VERIFIED**
- **Category:** Persistence & Auditing (DSE-008, DFIR-010)
- **Rationale:** Captures run records, node attempts, and events for post-execution audit and UI replay.
- **Verification Method:** `tests/backend/test_runs_persistence.py`.

---

### 2.4 Execution Engine & Visualization (RUN)

#### REQ-RUN-003: Async Execution Coordinator & Live Visualization
- **Priority:** P0 (Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Execution Engine (FBEE-018, AE-020)
- **Rationale:** Real-time polling and status mapping reflecting node execution progress on the visual canvas.
- **Acceptance Criteria:**
  1. Visual node styling: idle, ready, running (pulsing cyan), completed (emerald), failed (rose), skipped (muted), cancelled (amber).
  2. Start execution triggers backend run and tracks live progress until completion.
  3. Interactive cancellation halts active execution.
- **Verification Method:** `tests/unit/test_execution_coordinator.py` and `src/store/__tests__/workflowStore.test.ts`.

#### REQ-RUN-004: Dual-Level State Machine & Execution Audit Trail
- **Priority:** P0 (Stage 2 Verified)
- **Status:** **VERIFIED**
- **Category:** Engine & Architecture (POSRE-003, TMASM-017)
- **Verification Method:** `tests/unit/test_state_machines.py`.

#### REQ-RUN-005: Deterministic Built-in Node Handlers
- **Priority:** P0 (Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Execution Engine (AST-006, AE-020)
- **Verification Method:** `tests/unit/test_builtin_nodes.py` and `tests/backend/test_determinism.py`.

#### REQ-RUN-006: Cooperative Cancellation and Timeout Enforcement
- **Priority:** P0 (Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Engine & Reliability (POSRE-003, TMASM-017)
- **Verification Method:** `tests/unit/test_execution_coordinator.py` and `tests/backend/test_recovery_and_cancellation.py`.

---

### 2.5 Security, Authentication & Boundaries (SEC)

#### REQ-SEC-001: Local IPC Session Authentication
- **Priority:** P0 (Stage 1 / Stage 2 / Stage 3 Verified)
- **Status:** **VERIFIED**
- **Category:** Security (IAM-013, TMASM-017)
- **Rationale:** Strict `X-FlowForge-Token` session authentication across all API calls.
- **Verification Method:** `tests/backend/test_auth.py` and `src/services/__tests__/api.test.ts`.

#### REQ-SEC-002: Restrictive Tauri Content Security Policy (CSP)
- **Priority:** P0 (Stage 1 / Stage 2 Verified)
- **Status:** **VERIFIED**
- **Category:** Security (TMASM-017, AST-006)
- **Verification Method:** Tauri configuration audit in `tests/backend/test_security_boundary.py`.
