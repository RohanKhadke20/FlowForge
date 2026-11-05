# FlowForge — Security Architecture & Threat Model (Remediated)

**Document Version:** 1.1.0  
**Date:** 2026-10-31  
**Classification:** Baseline Security Model  
**Framework Alignment:** TMASM-017 (Testing, monitoring, system maintenance & threat modeling), AST-006 (Agent systems, tooling & application security testing), IAM-013 (Identity and access management), POSRE-003 (Project security and risk engineering)  
**Lifecycle Stage:** Stage 0 Remediation & Stage 1 Foundation  
**Remediation Note:** Supersedes v1.0.0. Removes LLM prompt injection scenarios. Corrects inaccurate sandbox claims. Defers credential vault to later stages pending key-management review. Establishes realistic threat boundaries for Stage 1.

---

## 1. Security Philosophy & Threat Boundaries

FlowForge is a **local-first desktop automation platform**. Its security posture centers on:

1. **Zero Cloud Egress:** No telemetry, no remote analytics, no cloud AI API keys, no external database connections.
2. **Local Surface Minimization:** The backend service binds exclusively to loopback (`127.0.0.1`) on an ephemeral port.
3. **Local Request Authentication:** All inter-process communication between Tauri and FastAPI requires an ephemeral in-memory session token (`X-FlowForge-Token`).
4. **Realistic Sandboxing Assessment:** Python subprocess execution and static AST inspection do **not** constitute an airtight security sandbox on Windows. In Stage 1, **no arbitrary code execution is permitted**. Future script execution (Stage 2) will document exact OS boundary limitations.
5. **No Premature Cryptography:** Credential vault implementation is deferred until a formal key-management design (DPAPI vs user passphrase) is reviewed and approved.

---

## 2. Threat Analysis & Mitigation Matrix (Stage 1 Scope)

| Threat ID | Threat Category | Threat Description | Attack Vector / Scenario | Impact | Preventive & Detective Controls | Residual Risk & Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **THREAT-01** | **Unauthorized Local Access** | Other local processes or malicious local software attempt to control FlowForge backend. | Rogue local software connects to `http://127.0.0.1:<port>` to query or manipulate workflows. | Tampering with stored workflows or querying local automation metadata. | **1.** Backend binds strictly to `127.0.0.1`.<br/>**2.** Ephemeral port allocated dynamically.<br/>**3.** All endpoints (except `/health`) require `X-FlowForge-Token` header. | Low. An attacker with full user-level memory inspection can read the token; this is bounded by standard OS user-space permissions. |
| **THREAT-02** | **Cross-Site Scripting (XSS) / WebView Hijacking** | Malicious workflow data or crafted JSON triggers script execution inside WebView. | User imports a workflow JSON containing malicious `<script>` tags in node labels or property fields. | Execution of malicious JS within WebView context. | **1.** Restrictive Tauri Content Security Policy (CSP).<br/>**2.** React automatic DOM string escaping.<br/>**3.** Tauri capabilities restricted to minimal required APIs. | Low. React escapes strings; strict CSP prevents unauthorized remote script loading. |
| **THREAT-03** | **Orphaned Background Process Accumulation** | Desktop window closes but Python backend processes remain running, exhausting system resources. | User opens and closes desktop application repeatedly or encounters an abnormal window crash. | RAM/CPU exhaustion from zombie Python processes. | **1.** Tauri Rust process supervisor tracks backend PID.<br/>**2.** Window close event sends graceful shutdown signal.<br/>**3.** 2.5-second timeout triggers forced process tree termination (`CommandChild::kill`). | Low. Verified via orphan process detection test. |
| **THREAT-04** | **Database Tampering & SQL Injection** | Malformed input parameters corrupt SQLite database or inject unauthorized queries. | Workflow name or setting values contain crafted SQL strings. | Data loss, schema corruption. | **1.** Parameterized queries used exclusively (`aiosqlite` / `sqlite3`).<br/>**2.** Pydantic v2 input schema validation.<br/>**3.** `PRAGMA foreign_keys = ON;` and startup `PRAGMA integrity_check;`. | Negligible. Zero raw string concatenation in SQL queries. |
| **THREAT-05** | **Supply Chain Vulnerability** | Malicious or vulnerable dependencies introduced in npm or Python packages. | Compromised third-party library introduced during development. | Supply chain vulnerability, remote code execution. | **1.** Pinned lockfiles (`package-lock.json`, strict Python requirements).<br/>**2.** Automated SAST and dependency audits (`npm audit`, `pip-audit`).<br/>**3.** Zero optional dependencies. | Low. Audited during CI release gate. |

---

## 3. Sandboxing Limitations & Realistic Security Posture

### Clarification on Code Execution Sandboxing (Planned for Stage 2)
In early architecture drafts, claims were made regarding "ironclad sandboxing" via Python AST parsing and Windows Job Objects. To maintain scientific accuracy and engineering integrity:

1. **AST Filtering Limitations:** Python's dynamic runtime allows reflection, `builtins` manipulation, and obfuscated imports (`getattr(__import__('o' + 's'), 'sys' + 'tem')`) that AST inspection cannot completely prevent without severely crippling the Python language.
2. **Windows Job Objects Limitations:** Windows Job Objects effectively constrain resource usage (memory caps, CPU quotas, process tree termination), but do **not** provide filesystem, network, or registry sandboxing without containerization (Windows Containers / AppContainer), which requires administrative privileges or Hyper-V.
3. **Stage 1 Posture:** **Zero arbitrary code execution exists in Stage 1.** Code execution nodes are strictly prohibited until an evaluated security model is approved for Stage 2.

---

## 4. Tauri Security Capabilities & Content Security Policy (CSP)

Tauri v2 enforces fine-grained permissions via capability files. For Stage 1:

- **Enabled Capabilities:** Core window management, basic event listening.
- **Disabled Capabilities:** Shell execution from frontend (`tauri-plugin-shell` execute is NOT exposed to frontend JS), filesystem write access outside app data directory, arbitrary network fetch.
- **CSP Configuration:**
  ```text
  default-src 'self'; connect-src 'self' http://127.0.0.1:* ws://127.0.0.1:*; img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self';
  ```
