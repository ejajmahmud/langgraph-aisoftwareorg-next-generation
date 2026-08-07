# Module Inventory

This inventory documents all the high-value modules, services, workflows, and prompts identified across the source repositories that are candidates for sáp nhập or reference.

---

## 💬 Chat UI & Communication Modules (from `Ai-Agent-Chat`)

### 1. WebSocket Streaming Server
* **Location:** `Ai-Agent-Chat/backend/main.py`
* **Dependencies:** `fastapi`, `websockets`, `chat_room.py`
* **Complexity:** Medium (Asynchronous connection handling and client registry)
* **Reuse Score:** 8.5/10 (Critical for real-time agent visibility)

### 2. Multi-provider Route Helper
* **Location:** `Ai-Agent-Chat/backend/models_helper.py`
* **Dependencies:** `openai`, `anthropic`, `openrouter` APIs
* **Complexity:** Low (Fallback logic and token calculation)
* **Reuse Score:** 7.5/10 (Provides reliable fallback routing)

### 3. Glassmorphism Web App UI
* **Location:** `Ai-Agent-Chat/frontend/` (`app.js`, `index.html`, `styles.css`)
* **Dependencies:** Vanilla JS SPA, Tailwind (CSS)
* **Complexity:** High (Large 75KB monolithic client file containing rendering, WS callbacks, and layout rules)
* **Reuse Score:** 8.0/10 (Needs to be refactored into modular components or React before merging)

---

## 🛠️ Code Generation Pipelines (from `flutter_ai_factory`)

### 4. 12-Phase Orchestrator
* **Location:** `flutter_ai_factory/agents/orchestrator.py` & `openrouter_runner.py`
* **Dependencies:** `ba_agent`, `architect_agent`, `dev_agent`, `qa_agent`
* **Complexity:** High (Linear pipeline managing state transition, code generation, compilation checks, and retry loops)
* **Reuse Score:** 9.5/10 (The core asset for Flutter MVP generation)

### 5. Flutter Coding Agents (BA, Dev, QA, UIUX)
* **Location:** `flutter_ai_factory/agents/` (e.g., `ba_agent.py`, `dev_agent.py`, `qa_agent.py`, `uiux_agent.py`)
* **Dependencies:** `openrouter_client.py`, prompt assets
* **Complexity:** High (Dev agent is 54KB and manages template injection and file structure)
* **Reuse Score:** 9.0/10 (Must be integrated as plugins)

### 6. Phase Prompts
* **Location:** `flutter_ai_factory/prompts/` (`ba.md`, `architect.md`, `dev.md`, `qa.md`, `uiux.md`, `reviewer.md`, `refactor.md`)
* **Dependencies:** None
* **Complexity:** Low (Static Markdown prompt instructions)
* **Reuse Score:** 10/10 (Highly optimized prompts from empirical tests)

---

## 🤖 Orchestration & Integrations (from `AI-Projects`)

### 7. Superpower Loop
* **Location:** `AI-Projects/orchestrator.py`
* **Dependencies:** `agents/base.py`, `pipeline_queue/`
* **Complexity:** Medium (Iterative verification and correction loop)
* **Reuse Score:** 7.0/10 (Useful logic for self-healing, can be ported as utility)

### 8. Telegram Bot Interface
* **Location:** `AI-Projects/telegram_bot/` (`listener.py`, `sender.py`)
* **Dependencies:** `python-telegram-bot`, `AI-Projects/agents/pool.py`
* **Complexity:** Medium (Long-polling listener, command handler, notification router)
* **Reuse Score:** 6.0/10 (Optional UI channel, keep as separate plugin in the future)

---

## 🏗️ Architecture & Sandbox Reference (from `AISoftwareOrg_v0` & `Superpower-AI-Dev-System`)

### 9. Docker Execution Sandbox
* **Location:** `AISoftwareOrg_v0/sandbox/` (or `docker/`)
* **Dependencies:** Docker daemon, Python docker SDK
* **Complexity:** Medium (Secure subprocess code execution containerization)
* **Reuse Score:** 8.5/10 (Critical for QA compilation checks without compromising the host machine)

### 10. Event Sourcing Observability Logger
* **Location:** `Superpower-AI-Dev-System/src/`
* **Dependencies:** Custom event system
* **Complexity:** High (Event sourcing domain model)
* **Reuse Score:** 3.0/10 (Too complex; DO NOT MERGE the database/hexagonal architecture. Extract ONLY the log schemas for debug visualization)
