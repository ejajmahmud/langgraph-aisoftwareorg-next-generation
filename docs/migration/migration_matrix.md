# Migration Matrix

This matrix classifies the migration path for each high-value module discovered in the workspace.

| Module | Source Repository | Action | Destination in `AISoftwareOrg` | Justification |
| :--- | :--- | :---: | :--- | :--- |
| **WebSocket Chat Server** | `Ai-Agent-Chat` | **MERGE** | `core/chat/` | Enables live execution logs and multi-agent chat room endpoints. |
| **Glassmorphism UI UI/UX** | `Ai-Agent-Chat` | **REWRITE** | `frontend/src/` | Port CSS & JS logic to modular React 19 / Vite components. |
| **12-Phase Flutter Pipeline** | `flutter_ai_factory` | **MERGE** | `plugins/flutter/` | Main generator engine for Flutter. Keep template files. |
| **Prompt Markdown Assets** | `flutter_ai_factory` | **MERGE** | `prompts/flutter/` | Port developer, architect, and reviewer prompts. |
| **Superpower Loop & Retry** | `AI-Projects` | **REWRITE** | `core/workflows/retry.py` | Convert orchestrator loop into a standard node in LangGraph. |
| **Telegram Bot listener** | `AI-Projects` | **MERGE** | `plugins/telegram/` | Keep as optional notification channel plugin. |
| **Docker Sandbox** | `AISoftwareOrg_v0` | **MERGE** | `sandbox/` | Recover stable execution environment with full logging. |
| **RBAC / Audit logs** | `AISoftwareOrg_v0` | **MERGE** | `core/auth/` | Recover missing permission validations from V0. |
| **Event Sourcing Logger** | `Superpower-AI-Dev-System`|**ARCHIVE**| `experiments/event_log/`| Read-only architectural pattern. Do NOT merge database models. |
| **2D Game Asset Pipeline** | `AIGameAssetTool` | **KEEP** | `N/A` (Standalone) | Different product domain. Keep completely separate. |
| **Jinja2 Web Dashboard** | `AISoftwareOrg_v0` | **DELETE** | `N/A` | Outdated dashboard stack, replaced by React frontend. |
| **Legacy alita & astraflow** | `AI-Agent` | **DELETE** | `N/A` | Obsolete prototypes. Archived in local directory. |
| **Thin React Interface** | `AI-Chat-Org` | **DELETE** | `N/A` | Stubs and mock views. We build UI on top of `Ai-Agent-Chat`. |
