# FlowForge — Project Brief & Charter (Remediated)

**Document Version:** 1.1.0  
**Date:** 2026-10-31  
**Classification:** Internal Engineering Specification  
**Status:** Approved for Stage 1 Foundation  
**Remediation Note:** Supersedes v1.0.0. Removes all references to Ollama, local LLMs, and multi-agent AI. Establishes FlowForge strictly as a deterministic local-first visual workflow automation platform.

---

## 1. Executive Summary

**FlowForge** is an open-source, local-first visual workflow automation and orchestration desktop platform engineered for software engineers, security researchers, data practitioners, and privacy-conscious enterprises.

FlowForge provides a desktop-native visual Directed Acyclic Graph (DAG) editor, deterministic execution orchestration, controlled Python and JavaScript task nodes, local file and structured data processing, conditional branching, parallel workflow branches, and persistent SQLite-backed state and audit logging.

FlowForge is **not an AI chatbot or LLM platform**. It operates with complete determinism, 100% offline and locally on the host machine.

---

## 2. Permanent Exclusions

The following technologies, runtimes, and architectural patterns are **strictly and permanently prohibited** from FlowForge:

- **Ollama** (No local LLM daemon or inference calls).
- **Docker** (No container daemon dependencies; lightweight local native execution only).
- **Cloud AI APIs** (No OpenAI, Anthropic, Google Gemini, or remote inference).
- **Hosted LLM Services** (Zero cloud-hosted language models).
- **Cloud Databases** (No remote operational databases).
- **Supabase / Firebase** (Zero reliance on third-party cloud BaaS).
- **Hosted Vector Databases** (Zero remote vector search infrastructure).
- **Mandatory Online Authentication** (Zero remote user logins, accounts, or licensing checks).
- **Mandatory Cloud Telemetry** (Zero telemetry, tracking pings, or analytics).
- **External AI Inference Dependencies** (Zero runtime AI packages or dependencies).

FlowForge does not introduce these technologies through dependencies, sample code, configurations, environment variables, or documentation.

---

## 3. Core Value Propositions & Strategic Differentiators

| Dimension | Cloud SaaS Competitors (Zapier, Make, Workato) | FlowForge Desktop Platform |
| :--- | :--- | :--- |
| **Data Privacy & Perimeter** | Payloads and credentials leave the corporate network; exposed to cloud multi-tenancy risks. | **Zero egress by default.** All data, files, and state remain strictly inside the local host machine. |
| **Operational Continuity** | Vulnerable to internet outages, cloud service disruptions, vendor pricing shifts. | **100% Offline-capable.** Operates in air-gapped enclaves, high-security zones, and disconnected field environments. |
| **Execution Determinism** | Opaque rate limits, arbitrary timeouts, black-box queueing. | **Deterministic local DAG execution.** Explicit scheduling, predictable latency, reproducible runs. |
| **Extensibility** | Closed proprietary connector models. | **Controlled local plugin architecture** and typed node contracts. |
| **Cost Structure** | Recurring subscription tiers, pay-per-execution fees. | **Free and open-source.** Zero cloud consumption or licensing costs. |

---

## 4. Product Scope Boundaries

### 4.1 In Scope (Target Architecture)
- **Native Desktop Shell:** Tauri v2 application wrapper running on Windows 11 x64 (with cross-platform macOS/Linux target architecture).
- **Visual Graph Canvas:** React Flow (`@xyflow/react`) canvas supporting drag-and-drop node placement, typed port connections, live cycle detection, and execution state visualization.
- **Node Catalog (Deterministic Core):**
  - *Trigger Nodes:* Manual trigger, file-watch trigger, cron/interval schedule trigger.
  - *Data & File Nodes:* CSV/JSON read, JSON transform (filter, map, reshape), file write.
  - *Controlled Script Nodes:* Python 3 task node, JavaScript task node (controlled execution environments).
  - *Logic & Control Flow Nodes:* Conditional branch (`if/else`), loop / iterator, parallel fork/join, error catch / fallback.
  - *Network Utility Nodes:* Local HTTP request (restricted to local network/REST destinations defined by user).
- **Execution Engine:** Decoupled Python 3.13 backend (FastAPI, Uvicorn, Pydantic v2, SQLite), managed directly by the Tauri desktop process.
- **State & Storage:** Local SQLite database with explicit versioned migrations, foreign-key enforcement, and transactional integrity.

### 4.2 Strict Scope Limit for Stage 1
In Stage 1, implementation is restricted to:
- Native desktop shell (Tauri v2 + React 18/19 + TypeScript + Tailwind CSS).
- Python backend foundation (FastAPI, Uvicorn, SQLite connection, versioned migrations, health & version endpoints).
- Backend process manager (Tauri launches, monitors, and terminates the backend process on an ephemeral port).
- Versioned workflow JSON schema definition and serialization/deserialization verification.
- Initial database schema (`workflows`, `workflow_versions`, `application_settings`).

*Explicitly Excluded from Stage 1:* DAG execution engine, script execution, plugins, credential vault, and scheduling.

---

## 5. Stakeholders & Personas

- **Automation Engineer:** Designs recurring data processing, file conversion, and integration pipelines on local workstations.
- **Security & Privacy Practitioner:** Builds deterministic audit, parsing, and data sanitization workflows without exposing proprietary data.
- **Platform Developer:** Contributes custom node types and plugins adhering to typed node contracts.
