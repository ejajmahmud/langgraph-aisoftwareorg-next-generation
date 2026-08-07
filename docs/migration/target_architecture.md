# Target Architecture

The unified system architecture for the **`AISoftwareOrg`** Monorepo. All migrated code and future expansions will be organized according to this structure.

---

## 🏛️ Directory Tree

```text
AISoftwareOrg
├── core/                       # The system engine (Kernel)
│   ├── agents/                 # Base agent schemas & LangGraph state definitions
│   │   ├── planner.py
│   │   └── base.py
│   ├── workflows/              # LangGraph orchestration state machine graph
│   │   ├── graph.py
│   │   └── retry.py            # [PORTED] Superpower retry logic from AI-Projects
│   ├── chat/                   # [PORTED] WebSocket server & room management
│   │   ├── ws.py               # From Ai-Agent-Chat backend/main.py
│   │   └── chat_room.py        # From Ai-Agent-Chat backend/chat_room.py
│   └── auth/                   # [PORTED] RBAC auth systems
│       ├── access.py
│       └── logs.py             # Audit logging schemas from AISoftwareOrg_v0
├── plugins/                    # Independent domain generators and interfaces
│   ├── flutter/                # [PORTED] 12-phase pipeline engine
│   │   ├── orchestrator.py     # From flutter_ai_factory
│   │   ├── agents/             # dev_agent.py, ba_agent.py, etc.
│   │   └── templates/          # Flutter MVP app boilerplate templates
│   └── telegram/               # [PORTED] Telegram bot API interface
│       ├── listener.py
│       └── sender.py
├── apps/                       # Front-end interfaces
│   └── dashboard/              # React 19 + Vite dashboard portal
│       ├── src/
│       │   ├── components/     # [PORTED/REWRITTEN] Glassmorphism chat views
│       │   └── App.tsx
│       └── package.json
├── prompts/                    # Consolidated Prompt assets directory
│   ├── core/                   # Planner and general orchestrator prompts
│   └── flutter/                # [PORTED] ba.md, dev.md, uiux.md, etc.
├── sandbox/                    # Secure environment code executor
│   ├── Dockerfile
│   └── runner.py               # [PORTED] Subprocess sandbox execution from v0
├── memory/                     # Shared memory database & retrieval
│   └── SQLite/Vector DB connectors
├── generated_projects/         # Target output directory for generated applications
└── experiments/                # Research and experimental concepts
    └── event_log/              # [PORTED] Event logging schema concepts from Superpower
```

---

## 🗺️ Module Destination Map

1. **WebSocket & Chat Room:** 
   - *Source:* `Ai-Agent-Chat/backend/chat_room.py` & `main.py`
   - *Destination:* `core/chat/`
2. **Flutter Code Generation:**
   - *Source:* `flutter_ai_factory/agents/` & `prompts/`
   - *Destination:* `plugins/flutter/` & `prompts/flutter/`
3. **Superpower Retry Loop:**
   - *Source:* `AI-Projects/orchestrator.py`
   - *Destination:* `core/workflows/retry.py`
4. **Audit Logging & RBAC:**
   - *Source:* `AISoftwareOrg_v0/` (permissions logic)
   - *Destination:* `core/auth/`
5. **Docker Execution Runner:**
   - *Source:* `AISoftwareOrg_v0/sandbox/`
   - *Destination:* `sandbox/`
6. **Telegram Integration Bot:**
   - *Source:* `AI-Projects/telegram_bot/`
   - *Destination:* `plugins/telegram/`
