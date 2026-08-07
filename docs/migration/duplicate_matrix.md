# Duplicate Matrix

This matrix documents code duplication and overlapping architectural components across the repository list.

| Module A | Module B | Similarity % | Recommendation |
| :--- | :--- | :---: | :--- |
| `unified-ai-software-org/factory_core/` | `flutter_ai_factory/agents/` | 95% | **Keep `AISoftwareOrg/factory_core/`**. Deeply audit prompts in `flutter_ai_factory` and sync any updates. Remove unified. |
| `AISoftwareOrg/core/graph.py` (LangGraph) | `AI-Projects/orchestrator.py` (Custom) | 50% | **Keep LangGraph**. Port the self-healing superpower/retry logic from `AI-Projects` as a custom Node inside the LangGraph state machine. |
| `Ai-Agent-Chat/frontend/` (Vanilla JS) | `AI-Chat-Org/src/` (React) | 40% | **Delete `AI-Chat-Org`**. It is incomplete and has mostly empty mock views. Refactor `Ai-Agent-Chat` components into modular React blocks inside `AISoftwareOrg/frontend/`. |
| `AISoftwareOrg/core/auth.py` | `Ai-Agent-Chat/backend/auth.py` | 65% | **Keep `AISoftwareOrg/core/auth.py`**. It contains more mature Role-Based Access Control (RBAC) schemas. Migrate WebSocket connection-guard logic from `Ai-Agent-Chat` into it. |
| `AISoftwareOrg_v0/sandbox/` | `AISoftwareOrg/sandbox/` | 80% | **Merge**. The docker sandbox execution logic in `v0` is more stable and contains better error capture. Port it to `AISoftwareOrg/sandbox/`. |
