# FlowForge — Multi-Agent Engineering Governance & Protocols

**Document Version:** 1.0.0  
**Date:** 2026-10-31  
**Classification:** Baseline Agent Operations Guide  
**Governance Conformance:** Master Framework Registry v3.0, 360° Project Engineering Framework v2.0  

---

## 1. Multi-Agent Operational Principles

When AI coding assistants or subagents collaborate on FlowForge, they must operate under strict engineering discipline:

1. **Separation of Concerns:** Each agent must operate within a clearly assigned subsystem or lifecycle boundary.
2. **No Silent Overwrites:** Agents are prohibited from modifying or overwriting files outside their designated operational scope without explicit coordination.
3. **Evidence-Based Reporting:** Every pull request, file edit, or task completion report must cite concrete empirical evidence: created files, passed test cases, execution logs, and remaining gaps.
4. **Preservation of Governance & Integrity:** Agents must respect existing framework IDs, statuses, and ADRs. Unread or unavailable framework specifications must not be claimed as implemented.

---

## 2. Agent Permission Tiers

FlowForge enforces a four-tier privilege model governing automated agent capabilities:

| Permission Tier | Title | Authorized Actions | Prohibited Actions | Required Approver |
| :---: | :--- | :--- | :--- | :--- |
| **Tier 0** | **Read-Only / Auditor** | Codebase inspection, research, log reading, static analysis, running non-destructive audit commands (`git status`, `read_file`, `search_web`). | Creating or modifying any repository file; executing state-mutating shell commands. | None (Passive) |
| **Tier 1** | **Bounded Reversible Changes** | Editing documentation, formatting markdown, updating scratch notes, authoring tests, fixing localized non-breaking bugs within a single module. | Architectural changes, database schema modifications, modifying shared interfaces or ADRs. | Autonomous within assigned module |
| **Tier 2** | **Approved Implementation** | Implementing functional features, creating new node handlers, writing unit and integration tests, updating UI components within approved specifications. | Changing core security boundaries, altering credential vault encryption, publishing public releases. | Peer Agent Review or Lead Architect Agent |
| **Tier 3** | **High-Impact Operations** | Database schema migrations, security model revisions, dependency upgrades with breaking changes, destructive git operations (`rebase -i`, `push --force`), release tagging. | Unsupervised execution; bypassing test suite gates; unverified claims of completion. | **Human Review & Approval Mandatory** |

---

## 3. Agent Coordination & Conflict Prevention Protocols

### 3.1 Work Unit Allocation (Single-Writer Rule)
To prevent collision and race conditions:
- Only **one agent** may possess write authority over a specific source file at any given moment.
- Shared governance files (`TRACEABILITY_MATRIX.md`, `IMPLEMENTATION_PROGRESS.md`, `KNOWN_ISSUES.md`) must be updated sequentially, not concurrently.

### 3.2 Change Reporting Contract
Upon completing any work session, an agent must submit a structured report containing:
1. **Scope of Changes:** Exact file paths created or edited.
2. **Framework Alignment:** Applicable framework IDs (e.g., `ATQE-001`, `FBEE-018`).
3. **Automated Verification:** Command executed, test output, pass/fail counts, and coverage.
4. **Known Gaps & Unresolved Issues:** Transparently noted limitations or blockers.
5. **Next Recommended Action:** Explicit, single-command next step.

### 3.3 Conflict Escalation Protocol
If an agent discovers a conflict between an approved requirement and an architectural constraint:
1. Cease execution immediately.
2. Do not silently weaken security controls or bypass validation logic.
3. Record the conflict in `project-state/KNOWN_ISSUES.md`.
4. Escalate the decision to Tier 3 (Human Review) with clear options and trade-off analysis.

---

## 4. Subagent Catalog & Specialized Roles

The following specialized subagent roles are approved for FlowForge development:

- **`LeadArchitectAgent` (Tier 2/3):** Supervises system contracts, ADR adherence, cross-component interfaces, and project state documentation.
- **`SecurityArchitectAgent` (Tier 2/3):** Oversees threat models, sandbox boundaries, vault encryption, path containment, and SAST security scans (TMASM-017, AST-006).
- **`EngineEngineerAgent` (Tier 2):** Implements DAG parser, topological validator, state machine, and async execution coordinator (DSE-008, POSRE-003).
- **`FrontendEngineerAgent` (Tier 2):** Implements React Flow visual canvas, custom node visual templates, properties panels, and accessibility controls (FBEE-018, AE-020).
- **`QualityAuditorAgent` (Tier 0/1):** Executes test suites, validates test coverage, verifies traceability, and reports evidence without modifying functional code (ATQE-001).
