# TASK-003: Flutter Code Gen Pipeline & Prompts Migration

## Description
Port the 12-phase linear code generation pipeline from `flutter_ai_factory` into the plugin architecture at `AISoftwareOrg/plugins/flutter/`. This includes moving the specialized developer, architect, review agents, prompts, and application template files.

## Files Affected
- **Source Files:**
  - `flutter_ai_factory/agents/` (All python files: ba_agent.py, dev_agent.py, etc.)
  - `flutter_ai_factory/prompts/` (ba.md, architect.md, dev.md, uiux.md, reviewer.md, refactor.md)
  - `flutter_ai_factory/app.py` & `api_server.py` (Pipeline entrypoints)
- **Target Files:**
  - `AISoftwareOrg/plugins/flutter/agents/` [NEW]
  - `AISoftwareOrg/plugins/flutter/orchestrator.py` [NEW]
  - `AISoftwareOrg/prompts/flutter/` [NEW]

## Dependencies
- TASK-001 (Requires directory structure setup).

## Acceptance Criteria
- All 12-phase pipeline agents are successfully migrated under `plugins/flutter/`.
- Prompt markdown assets are correctly relocated to `prompts/flutter/`.
- All functions inside `plugins/flutter/` run using the common model router of `AISoftwareOrg`.
- A dry-run pipeline compilation passes without missing template parameters.

## Risk Level
High (Complex linear agent logic with potential dependency clashes in the new pyproject.toml environment).

## Estimated Hours
12.0 Hours
