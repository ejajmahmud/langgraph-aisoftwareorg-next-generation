from __future__ import annotations

import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from dashboard.app import create_app
from dashboard.jwt_utils import encode_hs256


SECRET = "test-secret"
ADMIN_KEY = "test-admin-key"


def _make_client(tmp_path: Path) -> TestClient:
    os.environ["APP_ENV"] = "development"
    os.environ["DASHBOARD_SECRET"] = SECRET
    os.environ["ADMIN_API_KEY"] = ADMIN_KEY
    os.environ["DASHBOARD_DB_PATH"] = str(tmp_path / "dashboard.db")
    return TestClient(create_app())


def _token(role: str = "admin") -> str:
    now = int(time.time())
    return encode_hs256(
        {
            "team_id": "test",
            "role": role,
            "iat": now,
            "exp": now + 3600,
        },
        SECRET,
    )


def test_project_mutation_routes_require_auth():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))

        assert client.get("/api/projects/example").status_code == 401
        assert client.put("/api/projects/example", json={}).status_code == 401
        assert client.patch("/api/projects/example", json={}).status_code == 401
        assert client.delete("/api/projects/example").status_code == 401


def test_provider_mutation_routes_require_auth():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))

        assert client.get("/api/models").status_code == 401
        assert client.post("/api/providers", json={}).status_code == 401
        assert client.post("/api/providers/openrouter", json={}).status_code == 401
        assert client.post("/api/providers/openrouter/test").status_code == 401
        assert client.patch("/api/providers/openrouter", json={}).status_code == 401
        assert client.delete("/api/providers/openrouter").status_code == 401


def test_agent_and_settings_routes_require_auth():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))

        assert client.get("/api/agents/some-agent").status_code == 401
        assert client.post("/api/agents/some-agent/test").status_code == 401
        assert client.get("/api/settings").status_code == 401
        assert client.get("/api/system/settings").status_code == 401
        assert client.patch("/api/system/settings", json={}).status_code == 401
        assert client.post("/api/settings", json={}).status_code == 401
        assert client.post("/api/settings/wipe").status_code == 401


def test_admin_can_access_protected_system_status():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))
        response = client.get(
            "/api/system/status",
            headers={"Authorization": f"Bearer {_token('admin')}"},
        )
        assert response.status_code == 200


def test_factory_routes_require_auth():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))

        assert client.get("/api/factory/modules").status_code == 401
        assert client.get("/api/factory/workflows").status_code == 401
        assert client.post("/api/factory/pipeline/preview", json={}).status_code == 401


def test_observability_endpoints_require_auth():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))
        # Anonymous users get 401
        for endpoint in [
            "/api/tasks",
            "/api/agents",
            "/api/permissions",
            "/api/costs",
            "/api/costs/summary",
            "/api/costs/by-agent",
            "/api/costs/by-job",
            "/api/costs/daily",
            "/api/kpis",
        ]:
            assert client.get(endpoint).status_code == 401

        # Non-admin users get 403 on admin-only observability endpoints
        non_admin_headers = {"Authorization": f"Bearer {_token('user')}"}
        for endpoint in [
            "/api/permissions",
            "/api/costs",
            "/api/costs/summary",
            "/api/costs/by-agent",
            "/api/costs/by-job",
            "/api/costs/daily",
            "/api/kpis",
        ]:
            assert client.get(endpoint, headers=non_admin_headers).status_code == 403


def test_hitl_endpoints_require_auth_and_roles():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))
        # Anonymous users get 401
        for endpoint in [
            "/api/hitl/queue",
            "/api/experiences",
            "/api/checkpoints",
        ]:
            assert client.get(endpoint).status_code == 401

        for endpoint in [
            "/api/hitl/test-item/approve",
            "/api/hitl/test-item/reject",
            "/api/experiences/test-exp/approve",
            "/api/experiences/test-exp/reject",
            "/api/checkpoints/test-cp/approve",
            "/api/checkpoints/test-cp/reject",
        ]:
            assert client.post(endpoint).status_code == 401

        # Non-admin users get 403 on approve/reject
        non_admin_headers = {"Authorization": f"Bearer {_token('user')}"}
        for endpoint in [
            "/api/hitl/test-item/approve",
            "/api/hitl/test-item/reject",
            "/api/experiences/test-exp/approve",
            "/api/experiences/test-exp/reject",
            "/api/checkpoints/test-cp/approve",
            "/api/checkpoints/test-cp/reject",
        ]:
            assert client.post(endpoint, headers=non_admin_headers).status_code == 403


def test_api_models_ssrf_protection():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))
        
        # 1. Non-admin gets 403 when passing base_url
        headers = {"Authorization": f"Bearer {_token('user')}"}
        response = client.get("/api/models?base_url=http://example.com", headers=headers)
        assert response.status_code == 403
        
        # 2. Admin gets 400 (SSRF blocked) when passing loopback/private base_url
        admin_headers = {"Authorization": f"Bearer {_token('admin')}"}
        for bad_url in [
            "http://localhost",
            "http://127.0.0.1",
            "http://192.168.1.1",
            "http://10.0.0.1",
            "ftp://example.com",
        ]:
            response = client.get(f"/api/models?base_url={bad_url}", headers=admin_headers)
            assert response.status_code == 400


def test_duplicate_job_slug_conflict():
    with TemporaryDirectory() as tmp:
        client = _make_client(Path(tmp))
        headers = {"Authorization": f"Bearer {_token('admin')}"}

        payload = {
            "name": "Pantry App",
            "description": "App for tracking pantry items",
            "slug": "pantry-app-slug",
        }

        # First request succeeds (returns 202)
        response1 = client.post("/api/jobs", json=payload, headers=headers)
        assert response1.status_code == 202

        # Second request with duplicate slug returns 409
        response2 = client.post("/api/jobs", json=payload, headers=headers)
        assert response2.status_code == 409

        # Clean history request as admin allows override
        response3 = client.post("/api/jobs?clean_history=true", json=payload, headers=headers)
        assert response3.status_code == 202

        # Clean history request as non-admin returns 403
        user_headers = {"Authorization": f"Bearer {_token('user')}"}
        response4 = client.post("/api/jobs?clean_history=true", json=payload, headers=user_headers)
        assert response4.status_code == 403

