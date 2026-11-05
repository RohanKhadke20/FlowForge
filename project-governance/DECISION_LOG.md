# FlowForge — Architecture Decision Log (ADR Repository) (Remediated)

**Document Version:** 1.2.0  
**Date:** 2026-11-04  
**Classification:** Baseline Architecture Decisions  
**Lifecycle Stage:** Stage 3 Visual Canvas & Node Configuration  

---

## Index of Architecture Decision Records

- [ADR-001: Desktop Application Architecture (Tauri v2 vs Electron vs Pure Browser)](#adr-001-desktop-application-architecture) *(Active)*
- [ADR-002: Execution Engine Runtime (Python 3.13 + FastAPI vs Rust vs Node.js)](#adr-002-execution-engine-runtime) *(Active)*
- [ADR-003: Visual Workflow Canvas Library (@xyflow/react vs Rete.js vs Custom SVG)](#adr-003-visual-workflow-canvas-library) *(Active)*
- [ADR-004: Local AI Inference Integration (Ollama REST Adapter)](#adr-004-local-ai-inference-integration-superseded) *(SUPERSEDED by ADR-009)*
- [ADR-005: Local State & Execution Persistence (SQLite with WAL Evaluation vs Flat Files)](#adr-005-local-state--execution-persistence) *(Active)*
- [ADR-006: Python Script Execution Sandboxing Limitations](#adr-006-python-script-execution-sandboxing-limitations) *(Active)*
- [ADR-007: UI-to-Engine Inter-Process Communication (Localhost REST + WebSockets)](#adr-007-ui-to-engine-inter-process-communication) *(Active)*
- [ADR-008: Local Secret Management & Vault Encryption](#adr-008-local-secret-management--vault-encryption-superseded) *(SUPERSEDED by ADR-012)*
- [ADR-009: Permanent Exclusion of AI/LLMs & Cloud Dependencies](#adr-009-permanent-exclusion-of-aillms--cloud-dependencies) *(Active)*
- [ADR-010: Python Distribution & Packaging Strategy Investigation](#adr-010-python-distribution--packaging-strategy-investigation) *(Active)*
- [ADR-011: Backend Process Lifecycle Management](#adr-011-backend-process-lifecycle-management) *(Active)*
- [ADR-012: Credential Vault Implementation Postponement](#adr-012-credential-vault-implementation-postponement) *(Active)*
- [ADR-013: Deterministic Kahn's Algorithm DAG Scheduling & Cycle Detection](#adr-013-deterministic-kahns-algorithm-dag-scheduling--cycle-detection) *(Active)*
- [ADR-014: Dual-Level State Machine Architecture (WorkflowRun and NodeRun)](#adr-014-dual-level-state-machine-architecture-workflowrun-and-noderun) *(Active)*
- [ADR-015: Bounded Asyncio Execution Coordinator & Cooperative Cancellation](#adr-015-bounded-asyncio-execution-coordinator--cooperative-cancellation) *(Active)*
- [ADR-016: Structured Execution Event Broadcasting & WebSocket Transport](#adr-016-structured-execution-event-broadcasting--websocket-transport) *(Active)*
- [ADR-017: Interrupted Run Recovery Policy](#adr-017-interrupted-run-recovery-policy) *(Active)*
- [ADR-018: Multi-Tier Determinism Semantics and Non-Deterministic Feature Classification](#adr-018-multi-tier-determinism-semantics-and-non-deterministic-feature-classification) *(Active)*
- [ADR-019: Application-Level Network Boundary Scope & Windows OS Firewall Audit Limitation](#adr-019-application-level-network-boundary-scope--windows-os-firewall-audit-limitation) *(Active)*
- [ADR-020: Stage 3 Visual Canvas Architecture, Pure Immutable History, and Execution State Decoupling](#adr-020-stage-3-visual-canvas-architecture-pure-immutable-history-and-execution-state-decoupling) *(Active)*
- [ADR-021: Controlled Python Subprocess Runner Architecture & Security Isolation Boundaries](#adr-021-controlled-python-subprocess-runner-architecture--security-isolation-boundaries) *(Active)*
- [ADR-022: In-Memory / Subprocess JavaScript Execution Engine & Sandboxing](#adr-022-in-memory--subprocess-javascript-execution-engine--sandboxing) *(Active)*
- [ADR-023: Node Handler Plugin Architecture & Manifest Specification](#adr-023-node-handler-plugin-architecture--manifest-specification) *(Active)*

---

### ADR-001: Desktop Application Architecture

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Context:** FlowForge requires a desktop application shell capable of native window management, local system integration, low memory consumption, and high responsiveness.
- **Decision:** Adopt **Tauri v2** with Rust host and Windows WebView2.
- **Consequences:** Native executable size < 15 MB, idle RAM footprint ~50-80 MB, secure capability-based permission model.
- **Compliance:** FBEE-018, PE-009.

---

### ADR-002: Execution Engine Runtime

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Context:** The workflow backend must handle data parsing, schema validation, and persistence, decoupled from the UI.
- **Decision:** Use **Python 3.13 + FastAPI** for the core execution engine and DAG runtime.
- **Consequences:** Native asyncio event loop, robust Pydantic schemas, rich scientific and automation ecosystem.
- **Compliance:** APIEG-016, FBEE-018.

---

### ADR-003: Visual Workflow Canvas Library

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Context:** The user interface requires a highly performant, customizable node-based diagramming canvas for designing automation graphs.
- **Decision:** Adopt **@xyflow/react** (React Flow).
- **Consequences:** Excellent React integration, native custom node/edge support, built-in zoom/pan, minimap, and snap-to-grid.
- **Compliance:** FBEE-018, PEDX-019.

---

### ADR-004: Local AI Inference Integration (SUPERSEDED)
- **Status:** Superseded by ADR-009.

---

### ADR-005: Local State & Execution Persistence

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Use **SQLite (WAL mode)** via `aiosqlite` with foreign key enforcement and busy timeouts.
- **Compliance:** DEDA-002, POSRE-003.

---

### ADR-006: Python Script Execution Sandboxing Limitations

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Stage 2 and Stage 3 strictly implement built-in deterministic nodes; arbitrary Python execution sandboxing is deferred to Stage 4.
- **Compliance:** AST-006, TMASM-017.

---

### ADR-007: UI-to-Engine Inter-Process Communication

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Localhost REST + WebSockets with dynamic ephemeral port binding and session authentication tokens.
- **Compliance:** APIEG-016, IAM-013.

---

### ADR-008: Local Secret Management & Vault Encryption (SUPERSEDED)
- **Status:** Superseded by ADR-012.

---

### ADR-009: Permanent Exclusion of AI/LLMs & Cloud Dependencies

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Permanent exclusion of Ollama, Docker, and cloud AI APIs from FlowForge platform architecture.
- **Compliance:** CAIEF-004, AST-006.

---

### ADR-010: Python Distribution & Packaging Strategy Investigation

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Evaluate PyInstaller / python-build-standalone for self-contained native distribution in Stage 5.
- **Compliance:** PEDX-019.

---

### ADR-011: Backend Process Lifecycle Management

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Win32 Job Objects with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` in Rust process supervisor.
- **Compliance:** POSRE-003, DSE-008.

---

### ADR-012: Credential Vault Implementation Postponement

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Postpone credential vault implementation until formal cryptographic key management review in future stage.
- **Compliance:** POSRE-003.

---

### ADR-013: Deterministic Kahn's Algorithm DAG Scheduling & Cycle Detection

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Kahn's topological sort with alphabetical tie-breaking on zero-in-degree nodes.
- **Compliance:** DSE-008, POSRE-003.

---

### ADR-014: Dual-Level State Machine Architecture (WorkflowRun and NodeRun)

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Explicit state machines with validated transition matrices and immutable terminal states.
- **Compliance:** POSRE-003, TMASM-017.

---

### ADR-015: Bounded Asyncio Execution Coordinator & Cooperative Cancellation

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Semaphore-bounded concurrency, immediate worker task cancellation, and orphan-free task cleanup.
- **Compliance:** FBEE-018, AE-020.

---

### ADR-016: Structured Execution Event Broadcasting & WebSocket Transport

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** In-memory async pub-sub bus with SQLite persistence and real-time WebSocket broadcasting.
- **Compliance:** APIEG-016, DFIR-010.

---

### ADR-017: Interrupted Run Recovery Policy

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Startup audit transitions non-terminal runs to `FAILED` with recovery metadata.
- **Compliance:** DFIR-010, DSE-008.

---

### ADR-018: Multi-Tier Determinism Semantics and Non-Deterministic Feature Classification

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Define 4 determinism tiers; classify `first_completed` as `nondeterministic_race_winner`.
- **Compliance:** DSE-008, POSRE-003, ATQE-001.

---

### ADR-019: Application-Level Network Boundary Scope & Windows OS Firewall Audit Limitation

- **Status:** Approved / Active
- **Decision Date:** 2026-10-31
- **Decision:** Scope zero-egress to application-level verification; host firewall mutation is prohibited.
- **Compliance:** AST-006, TMASM-017.

---

### ADR-020: Stage 3 Visual Canvas Architecture, Pure Immutable History, and Execution State Decoupling

- **Status:** Approved / Active
- **Decision Date:** 2026-11-04
- **Context:** Stage 3 implements visual workflow editing, node configuration, serialization, undo/redo, and live execution progress. Mixing live execution runtime updates with editable graph history would pollute the undo/redo stack and corrupt saved workflows.
- **Decision:**
  1. **Strict State Decoupling:** Decouple editable graph state (`nodes`, `edges`, `config`, `position`) from execution state (`activeRunId`, `status`, `logs`, `events`). Execution polling and WebSocket updates must never push snapshots to the undo/redo history or trigger `isDirty`.
  2. **Bounded Pure History Manager:** Implement `HistoryManager` as a bounded (max 50) stack of immutable graph snapshots (`{ nodes, edges }`). Operations that mutate graph structure or parameters (add, remove, position move end, edge connect, config change) push a snapshot; undo/redo restores layout without affecting active backend executions.
  3. **Strict Port & Connection Validation:** Prohibit self-loops and duplicate edges at the UI connection boundary with visual feedback. The backend remains the authoritative schema validator.
  4. **Contract-Compliant Inspector Panels:** Build specialized, type-safe configuration panels for the exact 5 built-in node handlers (`start`, `set`, `condition`, `merge`, `end`), adhering strictly to backend execution parameters with zero eval/exec capabilities.
  5. **Persistence Schema Compatibility:** Graph serialization directly produces `WorkflowGraphDTO` adhering to `engine/schemas/workflow.py`, preserving node positions and port handles across save, reload, and restart cycles.
- **Consequences:** Robust workstation editing; zero risk of undoing past execution runs; clean layout persistence; zero schema drift.
- **Compliance:** FBEE-018, PEDX-019, AE-020, DEDA-002, ATQE-001.

---

### ADR-021: Controlled Python Subprocess Runner Architecture & Security Isolation Boundaries

- **Status:** Approved / Active
- **Decision Date:** 2026-11-05
- **Context:** Stage 4 introduces custom user script execution. In accordance with ADR-006 and SECURITY_MODEL.md, arbitrary Python execution in the main process would compromise engine integrity, crash resilience, and concurrency guarantees.
- **Decision:**
  1. **Dual-Layer Defense:** Enforce static AST validation before execution and isolated subprocess execution (`python -I -B`) during runtime.
  2. **Static AST Safety Policy:** Prohibit imports of system/networking modules (`os`, `sys`, `subprocess`, `socket`, `http`, `urllib`, `requests`, `ctypes`, `winreg`, `pathlib`, etc.), prohibited builtins (`eval`, `exec`, `open`, `compile`, `__import__`), and sandbox-escape attribute introspection (`__subclasses__`, `__bases__`, `__mro__`, `__code__`).
  3. **Standardized Subprocess IPC:** Communicate exclusively via stdin/stdout using ephemeral JSON payloads. Standard output and standard error are captured with a 1 MB buffer ceiling.
  4. **Strict Timeout & Cancellation:** Wrap subprocess communication in `asyncio.wait_for`. On timeout or cancellation, immediately kill the child process and return structured failure records.
- **Consequences:** Safe, bounded, multi-tenant resilient Python script execution without risking backend crash or host compromise.
- **Compliance:** AST-006, TMASM-017, DSE-008, POSRE-003.

---

### ADR-022: In-Memory / Subprocess JavaScript Execution Engine & Sandboxing

- **Status:** Approved / Active
- **Decision Date:** 2026-11-05
- **Context:** Workflows frequently require lightweight JavaScript transformations, JSON reshaping, and functional array logic alongside Python pipelines.
- **Decision:**
  1. **Host Node.js Subprocess Runtime:** Utilize the verified host Node.js runtime (`node.exe`) executing an ephemeral sandbox harness script.
  2. **VM Context Sandboxing (`node:vm`):** Execute script code inside an isolated `vm.createContext()` containing safe standard primitives (`JSON`, `Math`, `Date`, `Object`, `Array`, `String`, `Number`, `RegExp`, `Map`, `Set`) and a captured `console` logger. Access to `process`, `fs`, `child_process`, and `require()` is prohibited both statically and at runtime.
  3. **Declarative Entrypoint Resolution:** Resolve entrypoint functions via `vm.runInContext(entrypoint, context)` to support `function`, `const`, and `let` declarations equally.
  4. **Timeout Enforcement:** Enforce both VM script runtime timeout and parent `asyncio.wait_for` wall-clock timeout.
- **Consequences:** Polyglot pipeline capability allowing seamless data handoff between Python and JavaScript nodes within the same DAG.
- **Compliance:** FBEE-018, AST-006, TMASM-017, DSE-008.

---

### ADR-023: Node Handler Plugin Architecture & Manifest Specification

- **Status:** Approved / Active
- **Decision Date:** 2026-11-05
- **Context:** As FlowForge scales beyond built-in nodes, a modular, declarative plugin architecture is required to define, discover, and register custom node types without hardcoding them into engine core loops.
- **Decision:**
  1. **Declarative Manifest Schema (`PluginManifest`):** Define plugins using a typed Pydantic schema specifying `id`, `name`, `version`, `node_type`, `category`, `runner` (`native`, `python`, `javascript`), default input/output ports, and `default_config`.
  2. **Central Plugin Registry (`PluginRegistry`):** Provide an extensible registry supporting in-memory registration and filesystem loading from directory paths (`plugin.json`).
  3. **Unified REST API Discovery:** Expose `GET /api/plugins` and `POST /api/runners/validate` to provide frontend palettes and editors with dynamic node contracts and live code verification.
  4. **DAG Validator Integration:** Ensure `DAGValidator` and `ExecutionCoordinator` look up handlers dynamically from the registry.
- **Consequences:** Clean open-closed architecture; built-in script nodes (`python_script`, `javascript_script`) and third-party plugins share identical, verifiable lifecycle interfaces.
- **Compliance:** APIEG-016, FBEE-018, DSE-008, ATQE-001.
