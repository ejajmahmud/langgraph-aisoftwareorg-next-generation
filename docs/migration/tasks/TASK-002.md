# TASK-002: WebSocket & Chat UI Integration

> [!NOTE]
> **STATUS: POSTPONED (FUTURE INTEGRATION)**
> Module này hiện tại chưa cần làm ngay. Sẽ được phát triển và tối ưu hóa riêng biệt sau đó tích hợp vào `AISoftwareOrg` ở giai đoạn sau.

## Description
Extract and consolidate the websocket real-time streaming capability and session routing helper from `Ai-Agent-Chat` into `AISoftwareOrg/core/chat/`. Additionally, extract the Glassmorphism CSS styling and frontend dashboard concepts to refactor them as React components in `AISoftwareOrg/apps/dashboard/`.

## Files Affected
- **Source Files:**
  - `Ai-Agent-Chat/backend/main.py` (WebSocket server endpoint logic)
  - `Ai-Agent-Chat/backend/chat_room.py` (WS connection registry & broadcasting)
  - `Ai-Agent-Chat/backend/models_helper.py` (Multi-provider routing)
  - `Ai-Agent-Chat/frontend/` (Glassmorphism layout, CSS, & app JS logic)
- **Target Files:**
  - `AISoftwareOrg/core/chat/ws.py` [NEW]
  - `AISoftwareOrg/core/chat/chat_room.py` [NEW]
  - `AISoftwareOrg/core/chat/models_helper.py` [NEW]
  - `AISoftwareOrg/dashboard/` (Merge styling into frontend template)

## Dependencies
- TASK-001 (Requires directory structure setup).

## Acceptance Criteria
- WebSocket router in `core/chat/ws.py` successfully boots up using FastAPI.
- Chat session streaming is functional without dropping packet lines.
- Frontend dashboard inherits the premium CSS theme (Glassmorphism, dark mode gradients).
- Unit tests added in `tests/test_chat_ws.py` pass cleanly.

## Risk Level
Medium (Refactoring Vanilla JS into React elements has dependency risks).

## Estimated Hours
8.0 Hours
