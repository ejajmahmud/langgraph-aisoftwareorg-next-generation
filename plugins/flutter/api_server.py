from __future__ import annotations

import argparse
import json
import os
import sqlite3
import threading
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from app import (
    GENERATED_APPS_DIR,
    ROOT_DIR,
    create_app_workspace,
    infer_features,
    mark_pipeline_done,
    slugify,
    split_csv,
)
from agents.orchestrator import run_full_pipeline


DB_PATH = ROOT_DIR / "workspace" / "jobs.sqlite3"
QUEUE_BACKEND = os.getenv("JOB_QUEUE_BACKEND", "thread").strip().lower()
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
RQ_QUEUE_NAME = os.getenv("RQ_QUEUE_NAME", "flutter_ai_factory")
EXPORT_PHASE_FILES = {
    "create": ["docs/input.json", "docs/app_brief.md", "docs/plane.md"],
    "ba": [
        "docs/requirements.md",
        "docs/user_stories.md",
        "docs/feature_list.md",
        "docs/acceptance_criteria.md",
    ],
    "architect": [
        "docs/architecture.md",
        "docs/folder_structure.md",
        "docs/state_management.md",
        "docs/api_strategy.md",
        "docs/database_strategy.md",
    ],
    "uiux": [
        "docs/design.md",
        "docs/screen_list.md",
        "docs/theme_config.dart",
        "docs/component_spec.md",
    ],
    "dev": ["source/pubspec.yaml", "source/lib/main.dart", "source/lib/app.dart"],
    "qa": ["docs/test_report.md", "docs/bug_list.md"],
    "refactor": ["docs/refactor_report.md"],
    "repair": ["docs/repair_history.md"],
    "runtime": ["docs/runtime_report.md"],
    "security": [
        "docs/security_report.md",
        "docs/deployment_plan.md",
        "docs/env_contract.md",
        "docs/production_release_checklist.md",
    ],
    "reviewer": ["docs/final_review.md", "docs/release_checklist.md"],
    "export": ["docs/export_report.md"],
}


@dataclass(frozen=True)
class JobRequest:
    name: str
    description: str
    platform: str = "android,ios"
    style: str = "modern"
    backend: str = "none"
    features: str = ""
    slug: str = ""


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
          slug TEXT PRIMARY KEY,
          name TEXT NOT NULL,
          description TEXT NOT NULL,
          status TEXT NOT NULL,
          features_json TEXT NOT NULL,
          app_dir TEXT NOT NULL,
          export_path TEXT,
          error TEXT,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def _upsert_job(
    *,
    slug: str,
    name: str,
    description: str,
    status: str,
    features: list[str],
    app_dir: Path,
    export_path: Path | None = None,
    error: str | None = None,
) -> None:
    with _connect() as connection:
        existing = connection.execute(
            "SELECT created_at FROM jobs WHERE slug = ?",
            (slug,),
        ).fetchone()
        created_at = existing["created_at"] if existing else _now()
        connection.execute(
            """
            INSERT INTO jobs (
              slug, name, description, status, features_json, app_dir,
              export_path, error, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
              name = excluded.name,
              description = excluded.description,
              status = excluded.status,
              features_json = excluded.features_json,
              app_dir = excluded.app_dir,
              export_path = excluded.export_path,
              error = excluded.error,
              updated_at = excluded.updated_at
            """,
            (
                slug,
                name,
                description,
                status,
                json.dumps(features, ensure_ascii=False),
                str(app_dir),
                str(export_path) if export_path else None,
                error,
                created_at,
                _now(),
            ),
        )
        connection.commit()


def _job_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["features"] = json.loads(data.pop("features_json") or "[]")
    data["phases"] = phase_status(data["slug"])
    data["download_url"] = (
        f"/jobs/{data['slug']}/download" if data.get("export_path") else None
    )
    return data


def list_jobs() -> list[dict[str, Any]]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC",
        ).fetchall()
    return [_job_row_to_dict(row) for row in rows]


def get_job(slug: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM jobs WHERE slug = ?",
            (slug,),
        ).fetchone()
    return _job_row_to_dict(row) if row else None


def phase_status(slug: str) -> dict[str, str]:
    app_dir = GENERATED_APPS_DIR / slug
    statuses: dict[str, str] = {}
    for phase, files in EXPORT_PHASE_FILES.items():
        statuses[phase] = (
            "done" if all((app_dir / filename).exists() for filename in files) else "pending"
        )
    export_dir = app_dir / "exports"
    if export_dir.exists() and any(export_dir.glob("*_source.zip")):
        statuses["export"] = "done"
    return statuses


def _report_status(path: Path) -> str:
    if not path.exists():
        return "MISSING"
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- Status:"):
            return stripped.removeprefix("- Status:").strip()
        if stripped.startswith("Status:"):
            return stripped.removeprefix("Status:").strip()
    return "UNKNOWN"


def _quality_gate_status(app_dir: Path) -> tuple[bool, str | None]:
    docs_dir = app_dir / "docs"
    checks = {
        "qa": _report_status(docs_dir / "test_report.md"),
        "production_qa": _report_status(docs_dir / "production_qa_report.md"),
        "repair": _report_status(docs_dir / "repair_history.md"),
        "refactor": _report_status(docs_dir / "refactor_report.md"),
        "runtime": _report_status(docs_dir / "runtime_report.md"),
        "security": _report_status(docs_dir / "security_report.md"),
        "reviewer": _report_status(docs_dir / "final_review.md"),
    }
    passed = (
        checks["qa"] == "PASS"
        and checks["production_qa"] == "PASS"
        and checks["repair"] == "PASS"
        and checks["refactor"] == "PASS"
        and checks["runtime"] == "PASS"
        and checks["security"] == "PASS"
        and checks["reviewer"] == "READY_FOR_MVP_HANDOFF"
    )
    if passed:
        return True, None
    return False, "Quality gates failed: " + ", ".join(
        f"{name}={status}" for name, status in checks.items()
    )


def _build_args(request: JobRequest, slug: str) -> argparse.Namespace:
    return argparse.Namespace(
        name=request.name,
        description=request.description,
        platform=request.platform,
        style=request.style,
        backend=request.backend,
        features=request.features,
        slug=slug,
    )


def _run_job(request: JobRequest, slug: str) -> None:
    features = split_csv(request.features) or infer_features(request.description)
    app_dir = GENERATED_APPS_DIR / slug
    try:
        _upsert_job(
            slug=slug,
            name=request.name,
            description=request.description,
            status="running",
            features=features,
            app_dir=app_dir,
        )
        app_dir, docs_dir, _source_dir, data = create_app_workspace(
            _build_args(request, slug),
            slug,
        )
        result = run_full_pipeline(data, app_dir)
        mark_pipeline_done(docs_dir)
        quality_passed, quality_error = _quality_gate_status(app_dir)
        _upsert_job(
            slug=slug,
            name=request.name,
            description=request.description,
            status="succeeded" if quality_passed else "failed",
            features=list(data["features"]),
            app_dir=app_dir,
            export_path=result.export_path,
            error=quality_error,
        )
    except Exception as error:  # pragma: no cover - recorded for API clients.
        _upsert_job(
            slug=slug,
            name=request.name,
            description=request.description,
            status="failed",
            features=features,
            app_dir=app_dir,
            error=f"{error}\n{traceback.format_exc()}",
        )


def run_generation_job_payload(payload: dict[str, Any], slug: str) -> None:
    request = JobRequest(
        name=str(payload["name"]),
        description=str(payload["description"]),
        platform=str(payload.get("platform") or "android,ios"),
        style=str(payload.get("style") or "modern"),
        backend=str(payload.get("backend") or "none"),
        features=str(payload.get("features") or ""),
        slug=str(payload.get("slug") or slug),
    )
    _run_job(request, slug)


def _enqueue_thread(payload: dict[str, Any], slug: str) -> None:
    thread = threading.Thread(
        target=run_generation_job_payload,
        args=(payload, slug),
        daemon=True,
    )
    thread.start()


def _enqueue_rq(payload: dict[str, Any], slug: str) -> str:
    try:
        from redis import Redis
        from rq import Queue
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "RQ backend requires `redis` and `rq`. Run `.venv/bin/python -m pip install -r requirements.txt`."
        ) from error

    redis_connection = Redis.from_url(REDIS_URL)
    queue = Queue(RQ_QUEUE_NAME, connection=redis_connection)
    job = queue.enqueue(
        "api_server.run_generation_job_payload",
        payload,
        slug,
        job_timeout="30m",
        result_ttl=86400,
        failure_ttl=86400,
    )
    return job.id


def start_generation_job(payload: dict[str, Any]) -> dict[str, Any]:
    request = JobRequest(
        name=str(payload["name"]),
        description=str(payload["description"]),
        platform=str(payload.get("platform") or "android,ios"),
        style=str(payload.get("style") or "modern"),
        backend=str(payload.get("backend") or "none"),
        features=str(payload.get("features") or ""),
        slug=str(payload.get("slug") or ""),
    )
    slug = request.slug or slugify(request.name)
    features = split_csv(request.features) or infer_features(request.description)
    app_dir = GENERATED_APPS_DIR / slug
    _upsert_job(
        slug=slug,
        name=request.name,
        description=request.description,
        status="queued",
        features=features,
        app_dir=app_dir,
    )
    payload = {
        "name": request.name,
        "description": request.description,
        "platform": request.platform,
        "style": request.style,
        "backend": request.backend,
        "features": request.features,
        "slug": slug,
    }
    if QUEUE_BACKEND == "rq":
        try:
            _enqueue_rq(payload, slug)
        except Exception as error:
            _upsert_job(
                slug=slug,
                name=request.name,
                description=request.description,
                status="failed",
                features=features,
                app_dir=app_dir,
                error=f"Queue enqueue failed: {error}",
            )
    else:
        _enqueue_thread(payload, slug)
    job = get_job(slug)
    if job is None:
        raise RuntimeError(f"Không tạo được job: {slug}")
    return job


def create_app():
    try:
        from fastapi import Body, FastAPI, HTTPException
        from fastapi.responses import FileResponse, HTMLResponse
        from fastapi.staticfiles import StaticFiles
        from pydantic import BaseModel, Field
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Thiếu FastAPI dependency. Chạy `pip install -r requirements.txt` trước."
        ) from error

    class GenerateRequest(BaseModel):
        name: str = Field(min_length=1)
        description: str = Field(min_length=1)
        platform: str = "android,ios"
        style: str = "modern"
        backend: str = "none"
        features: str = ""
        slug: str = ""

    api = FastAPI(title="Flutter AI Factory API", version="0.1.0")
    dashboard_build_dir = ROOT_DIR / "dashboard" / "build" / "web"
    if dashboard_build_dir.exists():
        api.mount(
            "/dashboard-app",
            StaticFiles(directory=dashboard_build_dir, html=True),
            name="dashboard_app",
        )

    @api.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "queue_backend": QUEUE_BACKEND,
            "rq_queue": RQ_QUEUE_NAME,
        }

    @api.get("/dashboard", response_class=HTMLResponse)
    def dashboard() -> HTMLResponse:
        if dashboard_build_dir.exists():
            return HTMLResponse(
                content="""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="0; url=/dashboard-app/">
  <title>Flutter AI Factory Dashboard</title>
  <style>
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #f6f8fb;
      color: #0f172a;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    .shell {
      width: min(420px, calc(100vw - 32px));
      padding: 24px;
      border: 1px solid #e5e7eb;
      border-radius: 8px;
      background: white;
      box-shadow: 0 20px 50px rgba(15, 23, 42, 0.08);
    }
    h1 { margin: 0 0 8px; font-size: 20px; }
    p { margin: 0; color: #64748b; line-height: 1.5; }
    a { color: #2563eb; font-weight: 700; }
  </style>
</head>
<body>
  <div class="shell">
    <h1>Flutter AI Factory</h1>
    <p>Opening the production dashboard. <a href="/dashboard-app/">Continue manually</a>.</p>
  </div>
  <script>window.location.replace('/dashboard-app/');</script>
</body>
</html>""",
                headers={"Cache-Control": "no-store"},
            )
        return HTMLResponse(
            content="""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Flutter AI Factory</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 32px; background: #f8fafc; color: #0f172a; }
    main { max-width: 1120px; margin: 0 auto; }
    form, section { background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin-bottom: 16px; }
    label { display: block; font-weight: 650; margin-top: 12px; }
    input, textarea { width: 100%; box-sizing: border-box; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; }
    button { margin-top: 12px; padding: 10px 14px; border: 0; border-radius: 6px; background: #2563eb; color: white; font-weight: 700; }
    code { background: #e2e8f0; padding: 2px 4px; border-radius: 4px; }
    .job { border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; margin-top: 12px; }
    .job-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .job-title { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .status { border-radius: 999px; padding: 3px 8px; font-size: 12px; font-weight: 750; text-transform: uppercase; }
    .status.queued { background: #e0f2fe; color: #0369a1; }
    .status.running { background: #fef3c7; color: #92400e; }
    .status.succeeded { background: #dcfce7; color: #166534; }
    .status.failed { background: #fee2e2; color: #991b1b; }
    .meta { color: #475569; font-size: 13px; margin-top: 6px; }
    .progress { height: 10px; background: #e2e8f0; border-radius: 999px; overflow: hidden; margin-top: 12px; }
    .progress-bar { height: 100%; background: #2563eb; border-radius: 999px; transition: width 180ms ease; }
    .phase-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 8px; margin-top: 12px; }
    .phase { border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; font-size: 12px; font-weight: 650; text-align: center; color: #475569; }
    .phase.done { border-color: #86efac; background: #f0fdf4; color: #166534; }
    .phase.pending { background: #f8fafc; }
    .actions { display: flex; align-items: center; gap: 10px; }
    a { color: #2563eb; font-weight: 650; }
  </style>
</head>
<body>
<main>
  <h1>Flutter AI Factory</h1>
  <form id="job-form">
    <label>Name</label>
    <input name="name" value="Music App" required>
    <label>Description</label>
    <textarea name="description" rows="3" required>App nghe nhạc mobile có playlist, player, favorite</textarea>
    <label>Slug</label>
    <input name="slug" placeholder="optional">
    <button>Create job</button>
  </form>
  <section>
    <h2>Jobs</h2>
    <div id="jobs"></div>
  </section>
</main>
<script>
const phaseOrder = ['create', 'ba', 'architect', 'uiux', 'dev', 'qa', 'refactor', 'repair', 'runtime', 'security', 'reviewer', 'export'];

function progressFor(job) {
  const phases = job.phases || {};
  const done = phaseOrder.filter(phase => phases[phase] === 'done').length;
  return Math.round(done / phaseOrder.length * 100);
}

function renderPhases(job) {
  const phases = job.phases || {};
  return phaseOrder.map(phase => {
    const status = phases[phase] || 'pending';
    return `<div class="phase ${status}">${phase}<br>${status}</div>`;
  }).join('');
}

async function loadJobs() {
  const jobs = await fetch('/jobs').then(r => r.json());
  document.querySelector('#jobs').innerHTML = jobs.map(job => {
    const progress = progressFor(job);
    return `
      <article class="job">
        <div class="job-head">
          <div>
            <div class="job-title">
              <a href="/jobs/${job.slug}"><code>${job.slug}</code></a>
              <span class="status ${job.status}">${job.status}</span>
            </div>
            <div class="meta">${job.name} · ${job.features.join(', ') || 'no features'} · ${progress}%</div>
          </div>
          <div class="actions">
            ${job.download_url ? `<a href="${job.download_url}">Download zip</a>` : ''}
          </div>
        </div>
        <div class="progress"><div class="progress-bar" style="width: ${progress}%"></div></div>
        <div class="phase-grid">${renderPhases(job)}</div>
        ${job.error ? `<pre>${job.error}</pre>` : ''}
      </article>`;
  }).join('') || '<p>No jobs yet.</p>';
}
document.querySelector('#job-form').addEventListener('submit', async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target).entries());
  await fetch('/jobs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
  event.target.reset();
  await loadJobs();
});
loadJobs();
setInterval(loadJobs, 3000);
</script>
</body>
</html>""",
            headers={"Cache-Control": "no-store"},
        )

    @api.post("/jobs", status_code=202)
    def create_job(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        request = GenerateRequest(**payload)
        payload = request.model_dump() if hasattr(request, "model_dump") else request.dict()
        return start_generation_job(payload)

    @api.get("/jobs")
    def jobs() -> list[dict[str, Any]]:
        return list_jobs()

    @api.get("/jobs/{slug}")
    def job_detail(slug: str) -> dict[str, Any]:
        job = get_job(slug)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    @api.get("/jobs/{slug}/phases")
    def job_phases(slug: str) -> dict[str, str]:
        if get_job(slug) is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return phase_status(slug)

    @api.get("/jobs/{slug}/download")
    def job_download(slug: str):
        job = get_job(slug)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        export_path = job.get("export_path")
        if not export_path or not Path(export_path).exists():
            raise HTTPException(status_code=404, detail="Export not ready")
        return FileResponse(
            export_path,
            filename=Path(export_path).name,
            media_type="application/zip",
        )

    return api


app = create_app()


def run_api(host: str = "127.0.0.1", port: int = 8000, reload: bool = False) -> None:
    try:
        import uvicorn
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Thiếu uvicorn dependency. Chạy `pip install -r requirements.txt` trước."
        ) from error

    uvicorn.run("api_server:app", host=host, port=port, reload=reload)


def run_queue_worker() -> None:
    try:
        from redis import Redis
        from rq import Queue, Worker
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "RQ worker requires `redis` and `rq`. Run `.venv/bin/python -m pip install -r requirements.txt`."
        ) from error

    redis_connection = Redis.from_url(REDIS_URL)
    queue = Queue(RQ_QUEUE_NAME, connection=redis_connection)
    worker = Worker([queue], connection=redis_connection)
    worker.work()
