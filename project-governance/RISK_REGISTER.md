# FlowForge — Engineering Risk Register (Stage 2 Audit Remediation)

**Document Version:** 1.4.0  
**Date:** 2026-10-31  
**Classification:** Baseline Risk Register  
**Lifecycle Stage:** Stage 2 Independent Acceptance Audit & Remediation  
**Remediation Note:** Supersedes v1.3.0. Reclassifies RSK-007 from CLOSED to OPEN / PARTIALLY MITIGATED following Section 2 independent audit. Accurately distinguishes application-level binding validation from operating-system-level network isolation (ADR-019).

---

## 1. Risk Priority Matrix

$$\text{Severity} = \text{Likelihood (1–5)} \times \text{Impact (1–5)}$$
- **15–25 (Critical / Red):** Immediate architectural mitigation required.
- **8–14 (Moderate / Amber):** Active monitoring and planned contingency required.
- **1–7 (Low / Green):** Standard procedural controls.

---

## 2. Risk Register Matrix

| Risk ID | Risk Category | Description & Cause | Likelihood | Impact | Severity | Preventive Mitigation Strategy | Contingency Plan | Owner | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| **RSK-001** | **Build & Environment** | **Rust/Cargo missing on host.** Tauri v2 compilation requires Rust toolchain. | 1 | 4 | **4 (Low)** | Toolchain verified on host (`rustc 1.99.1`, `cargo 1.99.1` at `C:\Users\admin\.cargo\bin`, MSVC 14.51.36231). | Prepend `.cargo\bin` to PATH in build scripts. | Lead Architect | **CLOSED / RESOLVED** |
| **RSK-002** | **Process Lifecycle** | **Orphaned Python backend process.** If Tauri window closes or is killed abruptly, Python backend could remain running. | 1 | 3 | **3 (Low)** | Implemented Win32 Job Object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`. Verified via `tests/integration/test_job_object_forced_kill.py` that forced hard kill (`taskkill /F /PID`) of parent synchronously terminates child. | Kernel-level cascade kill guaranteed. | Desktop Engineer | **CLOSED / RESOLVED** |
| **RSK-003** | **Network & IPC** | **Port collision on localhost.** If backend attempts to bind a hardcoded port that is already in use. | 1 | 3 | **3 (Low)** | Tauri dynamically allocates an ephemeral port (`127.0.0.1:0`), binds briefly, releases, and passes the port to the Python backend via CLI argument `--port`. | Polling health check verifies backend is listening on assigned port. | Desktop Engineer | **CLOSED / RESOLVED** |
| **RSK-004** | **Persistence** | **SQLite write lock contention under Windows indexing or antivirus.** | 1 | 3 | **3 (Low)** | Configured SQLite with `PRAGMA busy_timeout = 10000;` on all connections. | Automatically retries for up to 10 seconds. Verified in automated persistence tests. | Database Engineer | **CLOSED / RESOLVED** |
| **RSK-005** | **Packaging & Distribution** | **End-user Python environment fragmentation.** Different end-user systems may have varying Python versions or missing packages. | 3 | 3 | **9 (Moderate)** | For development, use managed development virtual environment. For Stage 5 production, package Python runtime into a self-contained Tauri sidecar binary (ADR-010). | Document exact Python prerequisites and provide automated setup scripts. | Platform Engineer | **ACTIVE (Stage 5 Target)** |
| **RSK-006** | **Supply Chain** | **Vulnerabilities in npm or Python dependencies.** | 2 | 3 | **6 (Low)** | Pin exact dependency versions in lockfiles. Zero unnecessary external dependencies. | Regular scheduled dependency audits. | Security Architect | **ACTIVE** |
| **RSK-007** | **Zero-Egress Security** | **Potential outbound network egress by runtime components or future node handlers.** | 2 | 4 | **8 (Moderate)** | Application-level loopback binding policy enforced in code (`ValueError: Security Violation`). Netstat socket sampling and DNS monkeypatching pass cleanly. Operating-system-level packet filtering remains unverified on host without admin firewall modification (ADR-019). | Retained as OPEN. Host firewall remains unmodified. Genuine OS network isolation deferred to isolated container/VM test harness. | Security Architect | **OPEN / PARTIALLY MITIGATED** |
| **RSK-008** | **System Crash / Interrupted Run** | **Stale running states remaining after power loss or abrupt shutdown.** | 1 | 3 | **3 (Low)** | Startup audit in `RunRepository.recover_interrupted_runs()` automatically transitions any non-terminal runs to `FAILED` with explicit recovery metadata (ADR-017). | Clean startup state guaranteed. | Database Engineer | **CLOSED / RESOLVED** |
| **RSK-009** | **Host Application Control** | **Windows Smart App Control (SAC) blocks running unsigned debug binaries directly.** | 2 | 3 | **6 (Low)** | Cargo compilation and all application logic verified through automated Vitest and Python integration suites. Release binaries require code-signing certificates. | Document in `KNOWN_ISSUES.md` (ISSUE-012) and configure code signing in Stage 5 packaging pipeline. | Lead Architect | **ACTIVE (Stage 5 Packaging Target)** |
