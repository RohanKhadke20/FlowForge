# FlowForge — System Architecture Specification (Remediated)

**Document Version:** 1.1.0  
**Date:** 2026-10-31  
**Classification:** Baseline System Architecture  
**Lifecycle Stage:** Stage 0 Remediation & Stage 1 Foundation  
**Remediation Note:** Supersedes v1.0.0. Excludes all AI/LLM/Ollama and Docker components. Establishes native Tauri v2 desktop architecture, Rust-managed Python process lifecycle, local authentication boundary, and explicit SQLite persistence.

---

## 1. System Overview & Architectural Style

FlowForge is architected as a **decoupled, local-first hybrid desktop application**. It cleanly separates the native presentation layer from the workflow backend service, guaranteeing headless execution capability, deterministic automation, and clean process lifecycle management.

```mermaid
flowchart TB
    subgraph Native_Desktop_Layer["A. Native Desktop Shell (Tauri v2 + Rust)"]
        TauriCore["Tauri Application Host (src-tauri/src/main.rs)"]
        ProcessManager["Rust Backend Process Manager (Spawn, Health Poll, Terminate)"]
        WebViewHost["Native Window Host (WebView2 on Windows)"]
    end

    subgraph Presentation_Layer["B. Frontend Layer (React 18/19 + TypeScript + Vite)"]
        ReactApp["React Application Shell"]
        CanvasView["React Flow (@xyflow/react) Canvas"]
        InspectorPanel["Node Properties Inspector Drawer"]
        LogDrawer["Execution & System Log Panel"]
        ZustandStore["Zustand Client Store"]
    end

    subgraph Communication_Boundary["C. Local Communication Boundary"]
        LocalREST["Localhost REST API (http://127.0.0.1:<ephemeral_port>)"]
        AuthHeader["Token Auth: X-FlowForge-Token"]
        LocalWS["Localhost WebSocket Stream (ws://127.0.0.1:<ephemeral_port>/ws)"]
    end

    subgraph Backend_Service_Layer["D. Python Backend Foundation (FastAPI + Pydantic v2)"]
        FastAPIService["FastAPI Application (engine/main.py)"]
        ConfigManager["Configuration & Port/Token Manager"]
        HealthRouter["Health & Version Endpoints (/health, /version)"]
        WorkflowRouter["Workflow CRUD & Schema Router"]
        MigrationEngine["SQLite Schema Migration Engine"]
    end

    subgraph Persistence_Layer["E. Local Persistence (SQLite 3)"]
        SQLiteDB[("SQLite 3 Database (flowforge.db)")]
        Tables["Tables: workflows, workflow_versions, application_settings"]
    end

    TauriCore --> ProcessManager
    TauriCore --> WebViewHost
    WebViewHost --> ReactApp
    ReactApp --> CanvasView
    ReactApp --> InspectorPanel
    ReactApp --> LogDrawer
    ReactApp --> ZustandStore

    ProcessManager -- "1. Spawns with --port & --token" --> FastAPIService
    ProcessManager -- "2. Readiness Check: GET /health" --> FastAPIService
    ProcessManager -- "3. Clean Process Kill on Exit" --> FastAPIService

    ReactApp -- "HTTP REST + Auth Token" --> LocalREST
    ReactApp -- "WebSocket Stream" --> LocalWS
    LocalREST --> FastAPIService
    LocalWS --> FastAPIService

    FastAPIService --> ConfigManager
    FastAPIService --> HealthRouter
    FastAPIService --> WorkflowRouter
    FastAPIService --> MigrationEngine

    MigrationEngine --> SQLiteDB
    WorkflowRouter --> SQLiteDB
```

---

## 2. Component Decomposition

### 2.1 Native Desktop Shell (Tauri v2 + Rust)
- **Host Binary:** Rust application compiled against `x86_64-pc-windows-msvc`.
- **Primary Duties:**
  1. Window lifecycle: creation, sizing, menu bar, tray icon, and close event interception.
  2. Subprocess supervision: manages the Python backend process lifecycle from cold start to clean termination.
  3. Security boundaries: enforces strict Tauri capabilities and Content Security Policy (CSP).

### 2.2 Frontend Presentation Layer
- **Stack:** React, TypeScript, Vite, Tailwind CSS, Lucide icons, `@xyflow/react` (v12), Zustand.
- **Layout Architecture:**
  - *Left Sidebar:* Navigation (Workflows, History, Settings).
  - *Top Toolbar:* Workflow title, Save, Run/Pause/Stop, Add Node palette dropdown, Zoom controls.
  - *Center Canvas:* React Flow canvas with custom node components, typed handles, and minimap.
  - *Right Inspector:* Collapsible panel for configuring the selected node's properties and code.
  - *Bottom Drawer:* Collapsible log viewer and execution event output.

### 2.3 Python Backend Foundation
- **Stack:** Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLite (`aiosqlite` for async I/O).
- **Core Responsibilities:**
  1. Serves REST API for workflow schemas, metadata, settings, and health monitoring.
  2. Enforces Pydantic schema validation for all workflow definitions.
  3. Manages SQLite database initialization and versioned migrations.
  4. Structured logging output formatting with timestamps and levels.

---

## 3. Backend Process Lifecycle Management (Tauri/Rust)

To eliminate orphaned processes and avoid port collisions:

```mermaid
sequenceDiagram
    autonumber
    actor User as User
    participant Tauri as Tauri Host (Rust)
    participant OS as Operating System
    participant Python as Python Backend (FastAPI)
    participant React as React UI

    User->>Tauri: Launch Desktop Application
    Tauri->>OS: Find Available Ephemeral Port (e.g. 52341)
    Tauri->>Tauri: Generate Random 32-Byte Hex Token
    Tauri->>OS: Spawn Process `python -m engine.main --port 52341 --token <secret>`
    OS-->>Python: Process Initialized (PID recorded)
    
    loop Health Check Poll (Max 15 attempts, 200ms interval)
        Tauri->>Python: GET http://127.0.0.1:52341/health
        Python-->>Tauri: HTTP 200 {"status": "healthy"}
    end
    
    Tauri->>React: Inject Connection Details (Port + Token)
    Tauri->>React: Display Native Window
    React->>Python: GET /version (with X-FlowForge-Token)
    Python-->>React: HTTP 200 {"version": "0.1.0"}

    User->>Tauri: Close Window (App Exit)
    Tauri->>Tauri: Intercept CloseRequested Event
    Tauri->>Python: POST /shutdown (or SIGTERM / Process::kill)
    Tauri->>OS: Terminate Process Tree (ensure child PIDs dead)
    Tauri-->>User: Application Exits (Zero Residual PIDs)
```

### Process Supervision Safeguards
1. **Dynamic Port Allocation:** Rust binds an ephemeral TCP listener on `127.0.0.1:0` to retrieve an unoccupied port, closes the listener, and passes that port to Python via `--port`.
2. **Session Token Injection:** Rust generates a cryptographically secure random session token (`X-FlowForge-Token`) passed via environment variable `FLOWFORGE_AUTH_TOKEN` or CLI flag.
3. **Graceful Shutdown + Force Kill Timeout:** When the native window closes, Tauri sends a shutdown request. If the backend does not terminate within 2,500 ms, Tauri executes a force kill on the process tree (`CommandChild::kill()` / `taskkill /F /T /PID`).

---

## 4. Local Communication & Security Boundary

- **Binding Address:** Strictly `127.0.0.1` (IPv4 loopback). Binding to `0.0.0.0` is prevented in configuration and verified in unit tests.
- **Request Authentication:** All non-health endpoints mandate the `X-FlowForge-Token` header.
- **CORS / Origin Validation:** FastAPI CORS middleware restricts `allow_origins` strictly to `["http://localhost:*", "tauri://localhost", "http://127.0.0.1:*"]`.
- **Content Security Policy (CSP):** Configured in `tauri.conf.json`:
  ```
  default-src 'self'; connect-src 'self' http://127.0.0.1:* ws://127.0.0.1:*; img-src 'self' data:; style-src 'self' 'unsafe-inline';
  ```

---

## 5. Persistence Architecture (SQLite)

Persistence in Stage 1 provides a clean, versioned relational schema:

```mermaid
erDiagram
    WORKFLOW ||--o{ WORKFLOW_VERSION : contains
    WORKFLOW {
        string workflow_id PK
        string name
        string description
        string created_at
        string updated_at
        int is_archived
    }

    WORKFLOW_VERSION {
        string version_id PK
        string workflow_id FK
        int version_number
        json graph_definition
        string created_at
    }

    APPLICATION_SETTINGS {
        string setting_key PK
        text setting_value
        string updated_at
    }
```

### Concurrency and Journaling Strategy
- **Stage 1 Baseline:** SQLite starts with `PRAGMA foreign_keys = ON;` and `PRAGMA busy_timeout = 10000;`.
- **Journal Mode Analysis:** WAL mode provides concurrent read-while-write throughput, but creates auxiliary files (`-wal`, `-shm`) which require checkpoint flushing before file backups. In Stage 1, WAL mode is enabled conditionally after verifying that shutdown hooks execute `PRAGMA wal_checkpoint(TRUNCATE);`.
- **Schema Migrations:** Managed through an explicit migration runner executing numbered SQL files (`001_initial_schema.sql`).
