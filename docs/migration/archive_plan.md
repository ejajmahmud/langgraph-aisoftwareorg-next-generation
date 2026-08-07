# Archive Plan

This document details the strategy for deprecating, cleaning, and archiving obsolete repositories to clean up the workspace.

---

## 🏛️ Target Repositories for Archiving

### 1. `unified-ai-software-org`
* **Reason:** It is a direct Vietnamese clone of `AISoftwareOrg` with older commit history (4 hours slower) and fewer test files (24 vs 40).
* **Strategy:** Copy any unique Vietnamese documentation assets to `AISoftwareOrg/docs/` if necessary, then move the entire directory to `archive/unified-ai-software-org/`.

### 2. `AISoftwareOrg_v0`
* **Reason:** Legacy codebase. It contains deprecated Click CLI and Jinja2 UI elements. 
* **Strategy:** Port Docker execution sandbox and permission access files to `AISoftwareOrg`, then archive the folder to `archive/AISoftwareOrg_v0/`.

### 3. `AI-Agent`
* **Reason:** Graveyard of ancient CLI prototypes (`alita`, `astraflow`, `ai-dev-cli`).
* **Strategy:** Archive folder directly without modifications to `archive/AI-Agent/`.

### 4. `AI-Chat-Org`
* **Reason:** Obsolete Frontend and Backend server structure. Fully superseded by `Ai-Agent-Chat`.
* **Strategy:** Move directory to `archive/AI-Chat-Org/`.

---

## 🗄️ Archival Structure & Process

### Local Workspace Execution
1. Create a root directory: `/Users/long/Desktop/AI_/archive/`.
2. Move each target repository directory inside it.
3. Add a `MIGRATION_ARCHIVE_NOTICE.md` inside each folder stating:
   > "This repository is ARCHIVED. No further commits are allowed. Core capabilities have been consolidated into AISoftwareOrg."
4. Git ignore the `archive/` folder in the main monorepo git configurations.

### Data Retention
* Code history is retained locally in its archived folder for up to **12 months** for emergency reference, after which it may be compressed into a single ZIP archive to save drive space.
