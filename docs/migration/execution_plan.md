# Execution Plan

The sequential plan to merge the codebase and ensure zero regressions. We target high business value and low risk items first.

---

## 📅 Step-by-Step Sequence

### 1. [TASK-001: Target Repository Directory Structure Setup](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-001.md)
* **Goal:** Initialize directories and paths.
* **Risk:** Low.
* **Action:** Run command scripts to generate the target folder structure inside `AISoftwareOrg`.

### 2. [TASK-002: WebSocket & Chat UI Integration](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-002.md)
* **Goal:** Merge WebSocket real-time log engine and fallback router. 
* **Risk:** Medium.
* **Action:** Refactor `Ai-Agent-Chat` backend endpoint and inject UI assets.

### 3. [TASK-003: Flutter Code Gen Pipeline & Prompts Migration](file:///Users/long/.gemini/antigravity/brain/58e0039d-ea8f-4f20-831d-c03c423eb923/tasks/TASK-003.md)
* **Goal:** Merge 12-phase pipeline and template rules.
* **Risk:** High.
* **Action:** Extract python agent files and static markdown prompts.

### 4. Integration Verification & Testing
* **Goal:** Run complete test suite.
* **Action:** Run `make test` or `pytest` to assert everything compiles and passes in `AISoftwareOrg`.

### 5. Repository Archiving Execution
* **Goal:** Clear workspace congestion.
* **Action:** Execute the local file moving commands to archive deprecated folders into a dedicated `archive/` folder.
