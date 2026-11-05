# Master Framework Mapping & Governance Alignment (Remediated)

**Registry Reference:** `Master_Framework_Registry_v3.0_Complete_Framework_Compendium.pdf`  
**Registry Version:** 3.0 (31 October 2026)  
**Lifecycle Standard:** 360° Project Engineering Framework v2.0  
**Project:** FlowForge (Local-First Deterministic Workflow Automation Platform)  
**Stage:** Stage 0 Remediation & Stage 1 Foundation  
**Document Status:** Reconciled Canonical Baseline  

---

## 1. Governance Principles & Canonical Registry Rules

Per **Master Framework Registry v3.0**, FlowForge strictly enforces the following normative principles:

1. **Canonical Identifier & Status Preservation:** Every framework ID (`ATQE-001` through `AE-020`) preserves its exact canonical designation and inventory classification from the registry compendium.
2. **Operational Maturity Attestation:** The inventory classification "Established" designates inclusion in the compendium inventory; it does **not** assert operational maturity, regulatory compliance, or full implementation. Operational maturity is **TBD until substantiated by automated tests, execution logs, and audit records**.
3. **Strict Prohibition on Promoting Proposed Frameworks:** Framework candidates marked Proposed (`REQ-021` through `KME-051` and unnumbered candidates) remain strictly Proposed. FlowForge does not promote proposed candidates to Established status.
4. **Lifecycle Progression Gates (G0–G8):** All project deliverables progress through canonical lifecycle gates:
   $$\text{Discovery (G0)} \longrightarrow \text{Design (G1)} \longrightarrow \text{Build (G2)} \longrightarrow \text{Verify (G3)} \longrightarrow \text{Release (G4)} \longrightarrow \text{Operate (G5)} \longrightarrow \text{Improve (G6-G8)}$$
5. **Traceability Guarantee:**
   $$\text{Framework} \longrightarrow \text{Control} \longrightarrow \text{Requirement} \longrightarrow \text{Architecture} \longrightarrow \text{Implementation} \longrightarrow \text{Test} \longrightarrow \text{Evidence}$$
6. **Zero-Cloud & Permanent Exclusion Compliance:** All references to Ollama, Docker, cloud AI APIs, hosted LLMs, and cloud databases are eradicated from the project scope.

---

## 2. Framework Verification & Reconciliation Matrix

The table below reconciles the **Canonical Registry Title** (from `Master_Framework_Registry_v3.0_Complete_Framework_Compendium.pdf`) with the **FlowForge Project Functional Scope**:

| Framework ID | Canonical Title (Registry v3.0) | Registry Status | Functional Mapping in FlowForge | Authoritative Control Area & Stage 1 Deliverable |
| :--- | :--- | :--- | :--- | :--- |
| **ID TBD** | **360 deg Project Engineering Framework (v2.0)** | Established; Name only | Master end-to-end engineering lifecycle governance. | `PROJECT_BRIEF.md`, `ARCHITECTURE.md`, `TRACEABILITY_MATRIX.md`. |
| **ATQE-001** | **Advanced Testing & Quality Engineering** | Established; Name only | Testing and quality engineering: Pytest, Vitest, Cargo check/test, integration tests. | Test suites, test runners, assertion logs. |
| **DEDA-002** | **Database Engineering & Data Architecture** | Established; Name only | Architecture, database design, schema migrations, and relational integrity. | SQLite schema, migration scripts, persistence manager. |
| **POSRE-003** | **Production Operations, SRE & Disaster Recovery** | Established; Name only | Project security, risk engineering, desktop reliability, and crash recovery. | `RISK_REGISTER.md`, clean process shutdown, DB integrity checks. |
| **CAIEF-004** | **Cloud Architecture, Infrastructure Engineering & FinOps** | Established; Name only | *Tailored Application:* Governs strict zero-cloud runtime policy and local resource economics. Zero cloud egress. | Network egress audit, localhost binding enforcement. |
| **AST-006** | **Application Security Testing** | Established; Name only | Agent systems and tooling: AST static analysis, process security, SAST scanning. | Static code analysis rules, process isolation config. |
| **CIRE-007** | **CI/CD & Release Engineering** | Established; Name only | Context and information retrieval / build & release pipelines for native desktop. | Tauri build scripts, Git workflow, versioning scripts. |
| **DSE-008** | **Distributed Systems Engineering** | Established; Name only | Data and storage engineering: Local async process coordination, IPC communication. | Localhost REST/WebSocket bridge, async Uvicorn loop. |
| **PE-009** | **Performance Engineering** | Established; Name only | Project engineering: Desktop startup latency, canvas frame rate, SQLite throughput. | Performance profiling benchmarks, memory audits. |
| **DFIR-010** | **Digital Forensics & Incident Response** | Established; Name only | Failure investigation and recovery: Execution crash logs, error diagnosis, recovery bundles. | Structured logging, diagnostic endpoints. |
| **MAE-011** | **Mobile App Engineering** | Established; Name only | *Scope Boundary:* Mobile runtime is out of scope for desktop platform. Multi-process lifecycle supervision. | Architecture boundary record in `PROJECT_BRIEF.md`. |
| **DEA-012** | **Data Engineering & Analytics** | Established; Name only | Data engineering: Workflow payload transformations, JSON/CSV streaming data nodes. | Data serialization/deserialization schemas. |
| **IAM-013** | **Identity & Access Management** | Established; Name only | Identity and access management: Local session token auth between Tauri and Python. | In-memory token verification (`X-FlowForge-Token`). |
| **OSSG-014** | **Open-Source & Software Supply-Chain Governance** | Established; Name only | Open-source security governance: Dependency lockfiles, permissive licensing (MIT/Apache 2.0). | `package-lock.json`, pinned Python dependencies. |
| **PMBO-015** | **Product Management & Business Operations** | Established; Name only | Project management and backlog ownership: Requirements, milestones, priority schema. | `REQUIREMENTS.md`, `IMPLEMENTATION_PROGRESS.md`. |
| **APIEG-016** | **API Engineering & Governance** | Established; Name only | API engineering: FastAPI REST contract design, Pydantic v2 schemas, OpenAPI specs. | OpenAPI schema, Pydantic models, health/version endpoints. |
| **TMASM-017** | **Threat Modeling & Attack Surface Management** | Established; Name only | Testing, monitoring and system maintenance / Threat modeling: STRIDE analysis, least privilege. | `SECURITY_MODEL.md`, Content Security Policy. |
| **FBEE-018** | **Frontend & Backend Application Engineering** | Established; Name only | Frontend/backend engineering: Tauri v2 + React 18/19 + TypeScript + FastAPI + SQLite. | Desktop shell, React canvas, FastAPI service. |
| **PEDX-019** | **Platform Engineering & Developer Experience** | Established; Name only | Product engineering and developer experience: Scaffolding, dev scripts, local environment tooling. | npm run scripts, virtualenv config, contributor guide. |
| **AE-020** | **Accessibility Engineering** | Established; Name only | Automation engineering & Accessibility: Deterministic automation models & WCAG 2.2 AA. | Keyboard navigation, ARIA semantics, high-contrast theme. |

---

## 3. Explicit Gap & Limitation Records

Per Master Framework Registry v3.0 rules:
- Framework entries in the canonical compendium are **Name only**; no per-framework control catalogs or numeric weights are asserted.
- Operational maturity of all frameworks in FlowForge is currently **Level 1 (Specification / Initial Implementation)** and will only advance when verified by automated test suites and runtime evidence.
- The 12 completeness dimensions in FlowForge documentation are an explicit structural reconstruction from the registry profile schema.
