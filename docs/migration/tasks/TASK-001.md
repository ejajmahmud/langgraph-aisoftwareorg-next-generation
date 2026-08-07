# TASK-001: Target Repository Directory Structure Setup

## Description
Create the standardized folder structure in the flagship repository `AISoftwareOrg` to house the incoming migrated modules. Ensure that new paths match the defined target architecture and do not clash with existing folders.

## Files Affected
- Create directory [core/chat/](file:///Users/long/Desktop/AI_/AISoftwareOrg/core/chat)
- Create directory [core/auth/](file:///Users/long/Desktop/AI_/AISoftwareOrg/core/auth)
- Create directory [plugins/flutter/](file:///Users/long/Desktop/AI_/AISoftwareOrg/plugins/flutter)
- Create directory [plugins/telegram/](file:///Users/long/Desktop/AI_/AISoftwareOrg/plugins/telegram)
- Create directory [prompts/flutter/](file:///Users/long/Desktop/AI_/AISoftwareOrg/prompts/flutter)
- Create directory [experiments/event_log/](file:///Users/long/Desktop/AI_/AISoftwareOrg/experiments/event_log)
- Create directory [archive/](file:///Users/long/Desktop/AI_/archive) (at the workspace root)

## Dependencies
None.

## Acceptance Criteria
- All newly requested directories are successfully created in `AISoftwareOrg`.
- A temporary `.gitkeep` file is placed in any empty directory to ensure paths can be tracked by git.
- Makefile has targets to verify directory paths.

## Risk Level
Low (No existing file content is modified).

## Estimated Hours
1.0 Hours
