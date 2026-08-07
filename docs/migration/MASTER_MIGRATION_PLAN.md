# MASTER MIGRATION PLAN
**Consolidation of the AI Ecosystem into `AISoftwareOrg`**

---

## 1. Executive Summary

### Mission
Transform **`AISoftwareOrg`** into the single flagship repository (Single Source of Truth) for the entire AI Software Factory platform.

### Strategic Directives
- **Single Mainline**: Deprecate all parallel repository versions.
- **Consolidation**: Extract valuable features (WebSocket streaming, 12-phase linear pipeline, prompts) and integrate them as modular plugins.
- **De-clutter**: Move deprecated assets to a local `/archive/` directory to clear workspace congestion.
- **Satellite Autonomy**: Keep `AIGameAssetTool` completely independent to focus on short-term monetization.

---

## 2. Repo Inventory

| Repository | Status | Priority | Value | Tech Stack | Architecture Pattern |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **`AISoftwareOrg`** | **KEEP** | P0 | **CRITICAL**| Python, FastAPI, LangGraph, Vite | StateGraph Monorepo |
| **`Ai-Agent-Chat`** | **MERGE** | P0 | **HIGH** | FastAPI, WebSocket, Vanilla JS | WS Client-Server |
| **`flutter_ai_factory`**| **MERGE** | P0 | **HIGH** | Python, FastAPI, CLI | Phase-based Pipeline |
| **`AI-Projects`** | **REWRITE**| P1 | **MEDIUM**| Python, FastAPI, Telegram API | Orchestrator-Workers |
| **`AIGameAssetTool`** | **KEEP** | P2 | **HIGH** | FastAPI, Vite, Vanilla JS | Standalone API |
| **`AISoftwareOrg_v0`** | **ARCHIVE**| P1 | **LOW** | Python, Click CLI, Jinja2 | CLI Wrapper |
| **`unified-ai-software-org`**|**ARCHIVE**| P0 | **LOW** | Python, SQLite, Vite | Clone of Mainline |
| **`Superpower-AI-Dev-System`**|**ARCHIVE**| P2 | **LOW** | Python, Clean Architecture | Hexagonal Event Sourcing |

---

## 3. Migration Matrix

| Module | Source Repository | Action | Destination in `AISoftwareOrg` | Justification |
| :--- | :--- | :---: | :--- | :--- |
| **WebSocket Chat Server** | `Ai-Agent-Chat` | **MERGE** | `core/chat/` | Live execution log endpoints. |
| **Glassmorphism UI UI/UX** | `Ai-Agent-Chat` | **REWRITE** | `frontend/src/` | Refactor Vanilla JS to React components. |
| **12-Phase Flutter Pipeline** | `flutter_ai_factory` | **MERGE** | `plugins/flutter/` | Core app generator logic. |
| **Prompt Markdown Assets** | `flutter_ai_factory` | **MERGE** | `prompts/flutter/` | Developer, architect and reviewer prompts. |
| **Superpower Loop & Retry** | `AI-Projects` | **REWRITE** | `core/workflows/retry.py` | Add retry/self-healing nodes in LangGraph. |
| **Docker Sandbox** | `AISoftwareOrg_v0` | **MERGE** | `sandbox/` | Stable subprocess runner. |

---

## 4. Target Architecture

```text
AISoftwareOrg
├── core/
│   ├── agents/                 # LangGraph Agent states
│   ├── workflows/
│   │   └── retry.py            # [PORTED] Superpower retry logic
│   ├── chat/                   # [PORTED] WebSocket endpoints & connection registry
│   └── auth/                   # [PORTED] RBAC permissions & V0 log audit schemas
├── plugins/
│   ├── flutter/                # [PORTED] 12-phase compiler engine & app templates
│   └── telegram/               # [PORTED] Command line bots
├── apps/
│   └── dashboard/              # React 19 / Vite client dashboard UI
├── prompts/
│   └── flutter/                # [PORTED] ba.md, dev.md, uiux.md prompts
└── sandbox/                    # [PORTED] Subprocess runner sandbox
```

---

## 5. Execution Plan

1. **Phase 1: Setup Target Folders** (Execute [TASK-001](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-001.md)) - Create directories, templates, `.gitkeep`.
2. **Phase 2: Port WebSocket & UI** (Execute [TASK-002](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-002.md) - **POSTPONED**) - Module này tạm thời được dời lại để làm riêng và tích hợp sau này.
3. **Phase 3: Port Flutter pipeline** (Execute [TASK-003](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-003.md)) - Move generator scripts and markdown prompts.
4. **Phase 4: Run test suites** - Execute `make test` inside `AISoftwareOrg`.
5. **Phase 5: Archival Migration** - Relocate obsolete repository directories to `/Users/long/Desktop/AI_/archive/`.

---

## 6. Technical Debt

- **🔴 Plaintext Keys**: Found in `agent_library.json` inside `Ai-Agent-Chat`. *Solution:* Move to environment configs.
- **🔴 Missing Pipeline Tests**: Flutter generation code has no coverage. *Solution:* Write mocks for agent outputs.
- **🔴 Fake Checklist**: `astom/Testing_Checklist.md` contains false pass assertions. *Solution:* Delete `astom` and replace with real Pytest outputs.
- **🟠 Giant Monolith JS**: Frontend SPA in `Ai-Agent-Chat` is a 75KB monolithic script. *Solution:* Break down into modular React hooks.

---

## 7. Archive Plan

* **Archived Directories:** `AISoftwareOrg_v0`, `unified-ai-software-org`, `AI-Agent`, `AI-Chat-Org`.
* **Archiving Strategy:** Move folders into `/Users/long/Desktop/AI_/archive/`. Write `MIGRATION_ARCHIVE_NOTICE.md` in each to state they are read-only. Add `archive/` path to `.gitignore` at workspace level.
* **Retention:** Keep for 12 months, then compress into static zip files.

---

## 8. Risk Register

| Risk | Impact | Likelihood | Mitigation |
| :--- | :---: | :---: | :--- |
| **Vanilla JS → React refactor failure** | High | Medium | Keep raw HTML files in templates as backup, port styling sheets first. |
| **LangGraph loop deadlock** | Critical | Low | Add a hard runtime counter limit on retry loops ported from superpower. |
| **LLM rate limiting on pipeline testing**| High | High | Integrate static `mock_llm.py` from V0 to prevent calling real APIs in test. |

---

## 9. 30 Day Plan

- [ ] Complete directory setups and target configurations.
- [ ] Move prompts from `flutter_ai_factory` to `prompts/flutter/`.
- [ ] Integrate mock LLM suite to run development pipelines in mock mode.
- [ ] **[POSTPONED]** Migrate WebSocket routing and connect to dashboard apps.
- [ ] Relocate all obsolete directories to `archive/`.

---

## 10. 90 Day Plan

- [ ] **[POSTPONED]** Complete React 19 dashboard rewrite integrating Glassmorphism styles.
- [ ] Implement secure sandbox environment running within Docker container wrappers.
- [ ] Add vector databases and Few-shot context memory connectors.
- [ ] Hook the Telegram bot interface as notification dispatcher.

---

## 11. 12 Month Roadmap

* **Q2**: Stabilization of core pipeline, cost tracking charts integration, local model support.
* **Q3**: Multi-project code generator plugins (Next.js, FastAPI targets), SaaS enterprise portal public beta.
* **Q4**: AI agent marketplace API opening, observability stack integration.
