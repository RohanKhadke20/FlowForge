# FlowForge — Known Issues & Environmental Nuances (Stage 3 Complete)

**Document Version:** 1.5.0  
**Date:** 2026-11-05  
**Classification:** Baseline Technical Tracking  
**Lifecycle Stage:** Stage 3 Visual Canvas, Node Configuration & Workflow Editing  

---

## 1. Environment & Infrastructure Issues

### ISSUE-001: Rust Toolchain PATH in Agent Shell (Resolved)
- **Severity:** Low (Procedural)
- **Description:** Rust 1.99.1 and Cargo 1.99.1 are installed at `C:\Users\admin\.cargo\bin`, and MSVC compiler 14.51.36231 is installed in Visual Studio 18 Community. In some subshells, `C:\Users\admin\.cargo\bin` is not yet loaded into the current process PATH.
- **Workaround / Resolution:** Prepend `$env:USERPROFILE\.cargo\bin` to `$env:PATH` in build and execution commands.
- **Status:** **RESOLVED / CLOSED** (Verified working).

---

## 2. Platform & OS-Specific Nuances

### ISSUE-002: Windows Process Tree Termination & Cleanup (Resolved)
- **Severity:** High $\rightarrow$ Closed
- **Description:** Spawning child processes via Python or Rust does not terminate grandchild processes when the parent is killed unless a Windows Job Object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` is configured.
- **Engineering Resolution:** Implemented native Win32 Job Object supervisor (`win32_job::Win32Job`) in `src-tauri/src/process_manager.rs`.
- **Status:** **RESOLVED / CLOSED** (Verified in `test_native_runtime_loop.py` and `test_job_object_forced_kill.py`).

---

### ISSUE-003: SQLite Transient Locking under Windows File Indexing
- **Severity:** Low
- **Description:** Windows Search Indexer or real-time antivirus scanners can momentarily lock SQLite database files.
- **Workaround / Resolution:** Set `PRAGMA busy_timeout = 10000;` on all SQLite connections to retry automatically for up to 10 seconds. Implement WAL mode with clean `PRAGMA wal_checkpoint(TRUNCATE);` upon shutdown.
- **Status:** **MITIGATED / VERIFIED** (Passed all SQLite persistence tests).

---

### ISSUE-004: WebView2 User Data Directory Lock Contention on Rapid Relaunch
- **Severity:** Low (Test/Development Nuance)
- **Description:** During rapid consecutive programmatic launches of `flowforge.exe` in automated test loops, if a new instance is spawned within milliseconds of closing the prior instance, WebView2 can briefly encounter `HRESULT(0x800700AA) "The requested resource is in use"` because `msedgewebview2.exe` background helper processes take a fraction of a second to release file locks on the `EBWebView` cache directory.
- **Workaround / Resolution:** Introduce a 1.0s cooldown pause between test cycles in `test_native_runtime_loop.py`.
- **Status:** **MITIGATED / VERIFIED** (3/3 consecutive cycles pass cleanly with 1s cooldown).

---

### ISSUE-008: Zero-Egress Kernel Enforcement vs. Application-Level Socket Auditing (Open / Partially Mitigated)
- **Severity:** Medium (Architectural / Governance Scope)
- **Description:** In Stage 2, `tests/integration/test_genuine_zero_egress.py` verified application-level loopback binding (`127.0.0.1`), non-loopback host binding rejection, and took instantaneous snapshots of active Python sockets via `psutil.net_connections()`. It does not configure Windows Filtering Platform (WFP) rules or verify OS kernel-level network isolation.
- **Root Cause & Safety Constraint:** Modifying global Windows Firewall rules or installing WFP kernel filters from automated test suites carries severe risks of disrupting host connectivity or damaging user security configuration.
- **Engineering Resolution & Governance:** Documented in ADR-019 that genuine OS kernel-level isolation is NOT VERIFIED in the local test suite. Reclassified `RSK-007` as **OPEN / PARTIALLY MITIGATED**.
- **Status:** **OPEN / PARTIALLY MITIGATED** (Documented in ADR-019 and Risk Register v1.4.0).

---

## 3. Execution Engine & DAG Scheduling Nuances

### ISSUE-005: Multi-Edge Fan-In to Single Handle Overwrite (Resolved)
- **Severity:** Medium
- **Description:** In wide parallel fan-out / fan-in workflows, storing inputs keyed strictly by handle name resulted in successive worker outputs overwriting previous ones.
- **Engineering Resolution:** Enhanced `ExecutionContext.get_inputs_for_node` to aggregate multiple upstream outputs targeting the same input handle into a structured list.
- **Status:** **RESOLVED / CLOSED** (Verified in `test_wide_parallel_fan_out_fan_in`).

---

### ISSUE-006: Root Node Starvation in Conditional Branch Gating (Resolved)
- **Severity:** High
- **Description:** When evaluating branch gating, the absence of incoming edge values could cause root nodes (`start`) with zero dependencies to be mistakenly identified as unreachable.
- **Engineering Resolution:** Enforced explicit dependency check in `ExecutionContext.should_skip_node`.
- **Status:** **RESOLVED / CLOSED** (Verified across all DAG execution tests).

---

### ISSUE-007: Event Bus Persistence Hook in ASGI Test Contexts (Resolved)
- **Severity:** Medium
- **Description:** FastAPI lifespan handlers are not executed by default in synchronous `httpx.Client(transport=ASGITransport(app=...))` test fixtures.
- **Engineering Resolution:** Registered `_sqlite_persistence_hook` on `default_event_bus` directly upon instantiation in `engine/events/bus.py`.
- **Status:** **RESOLVED / CLOSED** (Verified in `test_execution_api_lifecycle`).

---

### ISSUE-009: Worker Task Cancellation Propagation & Orphan Prevention (Resolved)
- **Severity:** High
- **Description:** When a workflow run was cancelled, active worker tasks were not cancelled immediately and retry backoffs blocked cancellation.
- **Engineering Resolution:** Added active worker task cancellation, cooperative sleep backoffs, and `finally` gather cancellation in `ExecutionCoordinator`.
- **Status:** **RESOLVED / CLOSED** (Verified in `tests/backend/test_recovery_and_cancellation.py`).

---

## 4. UI Canvas & Workstation Nuances

### ISSUE-010: Undo/Redo Pollution from Execution State Updates (Resolved)
- **Severity:** High
- **Description:** When execution progress events (e.g. node status updating to `running` or `completed`) triggered state updates in the canvas store, storing full canvas state in history caused live execution progress to push snapshots onto the undo/redo stack. Pressing `Ctrl+Z` would "undo" past execution states rather than graph edits.
- **Engineering Resolution:** Decoupled editable graph structure (`nodes` positions/config/ports, `edges`) from execution state. `HistoryManager` pushes snapshots strictly on user edit operations (`onNodesChange` on drag end / remove, `onEdgesChange` on remove, `onConnect`, `addNode`, `deleteNode`, `deleteEdge`, `updateNodeConfig`). Live execution polling and WebSocket progress never push to history (ADR-020).
- **Status:** **RESOLVED / CLOSED** (Verified in `src/store/__tests__/history.test.ts` and `src/store/__tests__/persistenceHistory.test.ts`).

---

### ISSUE-011: React Flow Edge Hover Interaction & Deletion in High-DPI Canvas (Resolved)
- **Severity:** Low
- **Description:** Standard SVG path selection for thin edges (1.5px) is difficult for users to target with a mouse pointer.
- **Engineering Resolution:** Implemented `CustomEdge.tsx` using `BaseEdge` with an invisible interactive bounding box and an `EdgeLabelRenderer` delete button that appears cleanly on edge selection, enabling one-click deletion.
- **Status:** **RESOLVED / CLOSED** (Verified in `CustomEdge.tsx`).

---

### ISSUE-012: Windows Smart App Control Host Blocking of Unsigned Debug Binaries (Open)
- **Severity:** Medium (Host Environmental Constraint)
- **Description:** On Windows 11 systems with Smart App Control (SAC) enabled in enforcement mode (`HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy\VerifiedAndReputablePolicyState = 1`), running newly built, unsigned `.exe` binaries directly from `src-tauri\target\debug\flowforge.exe` or executing them via Python `subprocess.Popen` or PowerShell triggers `OSError: [WinError 4551] An Application Control policy has blocked this file`. Rust compilation (`cargo check`, `cargo build`) passes with zero errors, and all frontend/backend application layers function cleanly.
- **Engineering Impact:** Native integration tests that attempt to directly spawn the newly compiled unsigned `flowforge.exe` in debug mode fail at the Windows kernel process creation boundary unless the binary is code-signed, an AppLocker exclusion rule is defined, or the binary is executed in a developer-mode bypass context.
- **Workaround / Resolution:** Production releases require authentic code-signing certificates. For automated local regression testing, API integration suites test the Python backend, React frontend, and Job Object lifecycle directly. Documented as active host environmental nuance.
- **Status:** **OPEN / DOCUMENTED**
