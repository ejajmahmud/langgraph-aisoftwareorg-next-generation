# AISoftwareOrg Consolidation & Migration Plan

This plan details the systematic consolidation of the fragmented AI ecosystem (10 repositories) into the single flagship repository: **`AISoftwareOrg`**.

## User Review Required

> [!IMPORTANT]
> - **Mainline Selection**: Confirming `AISoftwareOrg` as the single source of truth. The repository `unified-ai-software-org` (Vietnamese clone) will be completely archived and deprecated.
> - **Code Preservation vs Deletion**: Unused experimental codes from legacy repos like `AI-Agent/astom`, `AI-software-company`, `alita`, and `astraflow` will be deleted, preserving only historical references in the archived copies.
> - **No Event Sourcing Implementation Merge**: We will **NOT** merge the current hexagonal event sourcing code from `Superpower-AI-Dev-System` to avoid architecture over-engineering, preserving only its "observability log concept".
> - **Game Asset Tool Autonomy**: Confirming `AIGameAssetTool` remains a completely standalone satellite project (domain separation).

## Open Questions

- Should the archived repositories be moved to a subdirectory `/archive/` in the local workspace `/Users/long/Desktop/AI_/`, or should we archive them in-place by renaming the folders (e.g., adding `.archived` suffix) and keeping them git-ignored?
  *(Recommendation: Move them to a dedicated `/Users/long/Desktop/AI_/archive/` directory to clean up the workspace root).*

---

## Proposed Changes

We will execute the migration sequentially through the 10 defined phases. The files generated will be created both in the agent's artifacts directory and within the flagship workspace at `AISoftwareOrg/docs/migration/`.

### Flagship Repository Configuration

#### [MODIFY] [CLAUDE.md](file:///Users/long/Desktop/AI_/AISoftwareOrg/CLAUDE.md)
Update CLI command list, make targets, and validation rules to include new modules.

#### [NEW] [docs/migration/](file:///Users/long/Desktop/AI_/AISoftwareOrg/docs/migration)
Create migration documentation directory to host all deliverables.

### Migrations & Merges

#### [NEW] [core/chat/](file:///Users/long/Desktop/AI_/AISoftwareOrg/core/chat)
Integrate WebSocket streaming, session management, and UI logic extracted from `Ai-Agent-Chat/backend/` and `Ai-Agent-Chat/frontend/`.

#### [NEW] [plugins/flutter/](file:///Users/long/Desktop/AI_/AISoftwareOrg/plugins/flutter)
Integrate the 12-phase pipeline, template engine, and prompt sets extracted from `flutter_ai_factory/`.

#### [NEW] [plugins/superpower/](file:///Users/long/Desktop/AI_/AISoftwareOrg/plugins/superpower)
Integrate the hybrid model router and self-improving superpower loop logic extracted from `AI-Projects/`.

---

## Verification Plan

### Automated Tests
- Run `pytest` on `AISoftwareOrg` before and after migration to ensure zero regressions.
- Execute validation checks to verify that Ruff linting and Makefile checks pass successfully.

### Manual Verification
- Deploy dashboard locally and verify that the merged websocket server streams chat responses without connection drops.
- Manually run mock-LLM pipeline generations using the newly integrated Flutter templates.
