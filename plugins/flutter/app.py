from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from agents.architect_agent import write_architect_documents
from agents.ba_agent import write_ba_documents
from agents.backend_agent import write_backend_source
from agents.dev_agent import expected_source_paths, write_flutter_source
from agents.orchestrator import export_source_archive, run_full_pipeline
from agents.openrouter_client import OpenRouterError, chat_completion, load_dotenv
from agents.openrouter_runner import write_openrouter_files, write_openrouter_source_files
from agents.qa_agent import run_qa_checks
from agents.refactor_agent import run_refactor
from agents.reviewer_agent import write_review_documents
from agents.runtime_agent import run_runtime_verification
from agents.security_agent import write_security_documents
from agents.uiux_agent import write_uiux_documents


ROOT_DIR = Path(__file__).resolve().parent
GENERATED_APPS_DIR = ROOT_DIR / "workspace" / "generated_apps"
load_dotenv(ROOT_DIR / ".env")


PHASE_OUTPUTS = {
    "ba": [
        "requirements.md",
        "user_stories.md",
        "feature_list.md",
        "acceptance_criteria.md",
        "product_spec.json",
        "data_model.json",
        "user_flows.md",
        "acceptance_tests.md",
        "non_functional_requirements.md",
    ],
    "architect": [
        "architecture.md",
        "folder_structure.md",
        "state_management.md",
        "api_strategy.md",
        "database_strategy.md",
    ],
    "backend": [
        "openapi.yaml",
        "database_schema.sql",
        "backend_report.md",
    ],
    "uiux": [
        "design.md",
        "screen_list.md",
        "theme_config.dart",
        "component_spec.md",
    ],
    "reviewer": [
        "final_review.md",
        "release_checklist.md",
    ],
    "runtime": [
        "runtime_report.md",
    ],
    "production_qa": [
        "production_qa_report.md",
    ],
    "repair": [
        "repair_history.md",
    ],
    "security": [
        "security_report.md",
        "deployment_plan.md",
        "env_contract.md",
        "production_release_checklist.md",
    ],
}


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    slug = slug.strip("_")
    return slug or "flutter_app"


def split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def infer_features(description: str) -> list[str]:
    normalized = description.lower()
    known_features = [
        ("playlist", ["playlist", "danh sách phát"]),
        ("player", ["player", "nghe nhạc", "phát nhạc", "audio"]),
        ("favorite", ["favorite", "yêu thích", "favourite"]),
        ("search", ["search", "tìm kiếm"]),
        ("profile", ["profile", "hồ sơ", "tài khoản"]),
        ("chat", ["chat", "nhắn tin", "message"]),
        ("notification", ["notification", "thông báo"]),
        ("cart", ["cart", "giỏ hàng"]),
        ("checkout", ["checkout", "thanh toán"]),
        ("product", ["product", "sản phẩm"]),
        ("todo", ["todo", "công việc", "task"]),
        ("calendar", ["calendar", "lịch"]),
        ("map", ["map", "bản đồ"]),
    ]
    inferred: list[str] = []
    for feature, keywords in known_features:
        if any(keyword in normalized for keyword in keywords):
            inferred.append(feature)

    if inferred:
        return inferred

    words = re.findall(r"[a-zA-ZÀ-ỹ0-9]+", description.lower())
    stop_words = {
        "app",
        "mobile",
        "có",
        "và",
        "cho",
        "người",
        "dùng",
        "ứng",
        "dụng",
        "the",
        "with",
        "and",
        "for",
    }
    candidates = [word for word in words if len(word) >= 4 and word not in stop_words]
    return candidates[:3] or ["home"]


def build_app_data(args: argparse.Namespace, slug: str) -> dict[str, object]:
    features = split_csv(args.features)
    if not features:
        features = infer_features(args.description)

    return {
        "name": args.name,
        "slug": slug,
        "description": args.description,
        "platforms": split_csv(args.platform),
        "style": args.style,
        "backend": args.backend,
        "features": features,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def render_app_brief(data: dict[str, object]) -> str:
    features = data["features"] or []
    feature_lines = "\n".join(f"- {feature}" for feature in features) or "- Chưa khai báo"

    return f"""# App Brief

## Thông Tin Chung

- Tên app: {data["name"]}
- Slug: `{data["slug"]}`
- Platform: {", ".join(data["platforms"])}
- Style UI: {data["style"]}
- Backend: {data["backend"]}
- Ngày tạo: {data["created_at"]}

## Mô Tả

{data["description"]}

## Tính Năng Chính

{feature_lines}
"""


def render_initial_plan(data: dict[str, object]) -> str:
    return f"""# Plan: {data["name"]}

## Trạng Thái Pipeline

- [x] Nhận input app từ user
- [ ] BA tạo spec
- [ ] Backend tạo API contract
- [ ] Architect tạo architecture
- [ ] UI/UX tạo design
- [ ] DEV generate Flutter source
- [ ] QA kiểm tra
- [ ] Refactor sửa lỗi
- [ ] Repair loop xác minh
- [ ] Runtime verify
- [ ] Security/Release kiểm tra
- [ ] Reviewer duyệt cuối
- [ ] Export source

## Input Đã Nhận

- App: {data["name"]}
- Platform: {", ".join(data["platforms"])}
- Style UI: {data["style"]}
- Backend: {data["backend"]}

## Bước Tiếp Theo

Chạy BA Agent để tạo:

- `requirements.md`
- `user_stories.md`
- `feature_list.md`
- `acceptance_criteria.md`
"""


def create_app(args: argparse.Namespace) -> int:
    slug = args.slug or slugify(args.name)
    app_dir, docs_dir, source_dir, data = create_app_workspace(args, slug)

    print(f"Created app workspace: {app_dir}")
    print(f"- {docs_dir / 'app_brief.md'}")
    print(f"- {docs_dir / 'plane.md'}")
    print(f"- {docs_dir / 'input.json'}")
    print(f"- {source_dir}")
    print(f"features: {', '.join(data['features'])}")

    return 0


def create_app_workspace(
    args: argparse.Namespace,
    slug: str,
) -> tuple[Path, Path, Path, dict[str, object]]:
    app_dir = GENERATED_APPS_DIR / slug
    docs_dir = app_dir / "docs"
    source_dir = app_dir / "source"

    docs_dir.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)

    data = build_app_data(args, slug)
    (docs_dir / "app_brief.md").write_text(render_app_brief(data), encoding="utf-8")
    (docs_dir / "plane.md").write_text(render_initial_plan(data), encoding="utf-8")
    (docs_dir / "input.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return app_dir, docs_dir, source_dir, data


def load_app_input(slug: str) -> tuple[dict[str, object], Path, Path]:
    app_dir = GENERATED_APPS_DIR / slug
    docs_dir = app_dir / "docs"
    input_path = docs_dir / "input.json"

    if not input_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy input.json cho app '{slug}': {input_path}"
        )

    data = json.loads(input_path.read_text(encoding="utf-8"))
    return data, app_dir, docs_dir


def mark_ba_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] BA tạo spec", "- [x] BA tạo spec")
    content = content.replace(
        """## Bước Tiếp Theo

Chạy BA Agent để tạo:

- `requirements.md`
- `user_stories.md`
- `feature_list.md`
- `acceptance_criteria.md`
""",
        """## Bước Tiếp Theo

Chạy Backend Agent để tạo:

- `openapi.yaml`
- `database_schema.sql`
- `backend_report.md`
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_backend_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace(
        "- [ ] Backend tạo API contract",
        "- [x] Backend tạo API contract",
    )
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Backend Agent để tạo:

- `openapi.yaml`
- `database_schema.sql`
- `backend_report.md`
""",
        """## Bước Tiếp Theo

Chạy Architect Agent để tạo:

- `architecture.md`
- `folder_structure.md`
- `state_management.md`
- `api_strategy.md`
- `database_strategy.md`
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_architect_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace(
        "- [ ] Architect tạo architecture",
        "- [x] Architect tạo architecture",
    )
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Architect Agent để tạo:

- `architecture.md`
- `folder_structure.md`
- `state_management.md`
- `api_strategy.md`
- `database_strategy.md`
""",
        """## Bước Tiếp Theo

Chạy UI/UX Agent để tạo:

- `design.md`
- `screen_list.md`
- `theme_config.dart`
- `component_spec.md`
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_uiux_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] UI/UX tạo design", "- [x] UI/UX tạo design")
    content = content.replace(
        """## Bước Tiếp Theo

Chạy UI/UX Agent để tạo:

- `design.md`
- `screen_list.md`
- `theme_config.dart`
- `component_spec.md`
""",
        """## Bước Tiếp Theo

Chạy DEV Agent để generate Flutter source code.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_dev_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace(
        "- [ ] DEV generate Flutter source",
        "- [x] DEV generate Flutter source",
    )
    content = content.replace(
        """## Bước Tiếp Theo

Chạy DEV Agent để generate Flutter source code.
""",
        """## Bước Tiếp Theo

Chạy QA/Test Agent để kiểm tra source code Flutter.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_qa_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] QA kiểm tra", "- [x] QA kiểm tra")
    content = content.replace(
        """## Bước Tiếp Theo

Chạy QA/Test Agent để kiểm tra source code Flutter.
""",
        """## Bước Tiếp Theo

Chạy Refactor Agent để xử lý bug list và tối ưu source code.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_refactor_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] Refactor sửa lỗi", "- [x] Refactor sửa lỗi")
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Refactor Agent để xử lý bug list và tối ưu source code.
""",
        """## Bước Tiếp Theo

Chạy Runtime Agent để verify build/runtime smoke.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_repair_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace(
        "- [ ] Repair loop xác minh",
        "- [x] Repair loop xác minh",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_runtime_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    if "- [ ] Runtime verify" in content:
        content = content.replace("- [ ] Runtime verify", "- [x] Runtime verify")
    elif "- [x] Refactor sửa lỗi" in content and "- [x] Runtime verify" not in content:
        content = content.replace(
            "- [x] Refactor sửa lỗi",
            "- [x] Refactor sửa lỗi\n- [x] Runtime verify",
        )
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Runtime Agent để verify build/runtime smoke.
""",
        """## Bước Tiếp Theo

Chạy Security/Release Agent để kiểm tra bảo mật và kế hoạch release.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_security_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    if "- [ ] Security/Release kiểm tra" in content:
        content = content.replace(
            "- [ ] Security/Release kiểm tra",
            "- [x] Security/Release kiểm tra",
        )
    elif "- [x] Runtime verify" in content and "- [x] Security/Release kiểm tra" not in content:
        content = content.replace(
            "- [x] Runtime verify",
            "- [x] Runtime verify\n- [x] Security/Release kiểm tra",
        )
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Security/Release Agent để kiểm tra bảo mật và kế hoạch release.
""",
        """## Bước Tiếp Theo

Chạy Reviewer Agent để review cuối và tạo release checklist.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_reviewer_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] Reviewer duyệt cuối", "- [x] Reviewer duyệt cuối")
    content = content.replace(
        """## Bước Tiếp Theo

Chạy Reviewer Agent để review cuối và tạo release checklist.
""",
        """## Bước Tiếp Theo

Export source để bàn giao app MVP.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def mark_export_done(plan_path: Path) -> None:
    if not plan_path.exists():
        return

    content = plan_path.read_text(encoding="utf-8")
    content = content.replace("- [ ] Export source", "- [x] Export source")
    content = content.replace(
        """## Bước Tiếp Theo

Export source để bàn giao app MVP.
""",
        """## Bước Tiếp Theo

Pipeline MVP đã hoàn tất.
""",
    )
    plan_path.write_text(content, encoding="utf-8")


def run_ba(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    if args.mode == "openrouter":
        written_paths = write_openrouter_files(
            agent_name="ba",
            prompt_path=ROOT_DIR / "prompts" / "ba.md",
            app_input=data,
            docs_dir=docs_dir,
            context_filenames=[],
            expected_files=PHASE_OUTPUTS["ba"],
        )
    else:
        written_paths = write_ba_documents(data, docs_dir)
    mark_ba_done(docs_dir / "plane.md")

    print(f"BA Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def ensure_ba_outputs(docs_dir: Path) -> None:
    required_files = [
        "requirements.md",
        "user_stories.md",
        "feature_list.md",
        "acceptance_criteria.md",
        "product_spec.json",
        "data_model.json",
        "user_flows.md",
        "acceptance_tests.md",
        "non_functional_requirements.md",
    ]
    missing_files = [filename for filename in required_files if not (docs_dir / filename).exists()]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output BA Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-ba --slug <slug>` trước."
        )


def ensure_architect_outputs(docs_dir: Path) -> None:
    required_files = [
        "architecture.md",
        "folder_structure.md",
        "state_management.md",
        "api_strategy.md",
        "database_strategy.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Architect Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-architect --slug <slug>` trước."
        )


def ensure_backend_outputs(docs_dir: Path, app_dir: Path) -> None:
    required_docs = [
        "openapi.yaml",
        "database_schema.sql",
        "backend_report.md",
    ]
    required_backend_files = [
        "requirements.txt",
        "app/main.py",
        "app/schemas.py",
        "app/database.py",
        "tests/test_contract.py",
    ]
    backend_dir = app_dir / "backend"
    missing_files = [
        f"docs/{filename}" for filename in required_docs if not (docs_dir / filename).exists()
    ]
    missing_files.extend(
        f"backend/{filename}"
        for filename in required_backend_files
        if not (backend_dir / filename).exists()
    )
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Backend Agent trong {app_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-backend --slug <slug>` trước."
        )


def ensure_uiux_outputs(docs_dir: Path) -> None:
    required_files = [
        "design.md",
        "screen_list.md",
        "theme_config.dart",
        "component_spec.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output UI/UX Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-uiux --slug <slug>` trước."
        )


def ensure_dev_outputs(source_dir: Path) -> None:
    required_files = [
        ".env.example",
        "pubspec.yaml",
        "lib/main.dart",
        "lib/app.dart",
        "lib/core/api/api_client.dart",
        "lib/core/config/app_config.dart",
        "lib/core/di/app_dependencies.dart",
    ]
    missing_files = [
        filename for filename in required_files if not (source_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output DEV Agent trong {source_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-dev --slug <slug>` trước."
        )


def ensure_qa_outputs(docs_dir: Path) -> None:
    required_files = [
        "test_report.md",
        "bug_list.md",
        "production_qa_report.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output QA/Test Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-qa --slug <slug>` trước."
        )


def ensure_refactor_outputs(docs_dir: Path) -> None:
    required_files = [
        "refactor_report.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Refactor Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-refactor --slug <slug>` trước."
        )


def ensure_runtime_outputs(docs_dir: Path) -> None:
    required_files = [
        "runtime_report.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Runtime Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-runtime --slug <slug>` trước."
        )


def ensure_repair_outputs(docs_dir: Path) -> None:
    required_files = [
        "repair_history.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Repair Loop trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-all --slug <slug>` hoặc chạy lại pipeline."
        )


def ensure_security_outputs(docs_dir: Path) -> None:
    required_files = PHASE_OUTPUTS["security"]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Security/Release Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-security --slug <slug>` trước."
        )


def ensure_reviewer_outputs(docs_dir: Path) -> None:
    required_files = [
        "final_review.md",
        "release_checklist.md",
    ]
    missing_files = [
        filename for filename in required_files if not (docs_dir / filename).exists()
    ]
    if missing_files:
        missing_text = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Thiếu output Reviewer Agent trong {docs_dir}: {missing_text}. "
            "Hãy chạy `python3 app.py run-reviewer --slug <slug>` trước."
        )


def run_architect(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    ensure_ba_outputs(docs_dir)
    ensure_backend_outputs(docs_dir, app_dir)
    if args.mode == "openrouter":
        written_paths = write_openrouter_files(
            agent_name="architect",
            prompt_path=ROOT_DIR / "prompts" / "architect.md",
            app_input=data,
            docs_dir=docs_dir,
            context_filenames=[*PHASE_OUTPUTS["ba"], *PHASE_OUTPUTS["backend"]],
            expected_files=PHASE_OUTPUTS["architect"],
        )
    else:
        written_paths = write_architect_documents(data, docs_dir)
    mark_architect_done(docs_dir / "plane.md")

    print(f"Architect Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_backend(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    backend_dir = app_dir / "backend"
    ensure_ba_outputs(docs_dir)
    written_paths = write_backend_source(data, docs_dir, backend_dir)
    mark_backend_done(docs_dir / "plane.md")

    print(f"Backend Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def mark_pipeline_done(docs_dir: Path) -> None:
    plan_path = docs_dir / "plane.md"
    mark_ba_done(plan_path)
    mark_backend_done(plan_path)
    mark_architect_done(plan_path)
    mark_uiux_done(plan_path)
    mark_dev_done(plan_path)
    mark_qa_done(plan_path)
    mark_refactor_done(plan_path)
    mark_repair_done(plan_path)
    mark_runtime_done(plan_path)
    mark_security_done(plan_path)
    mark_reviewer_done(plan_path)
    mark_export_done(plan_path)


def run_all(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    result = run_full_pipeline(data, app_dir)
    mark_pipeline_done(docs_dir)

    print(f"Full pipeline completed: {app_dir}")
    for path in result.written_paths:
        print(f"- {path}")

    return 0


def run_export_source(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_dev_outputs(source_dir)
    ensure_reviewer_outputs(docs_dir)
    ensure_security_outputs(docs_dir)
    written_paths = export_source_archive(data, app_dir)
    mark_export_done(docs_dir / "plane.md")

    print(f"Export completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_openrouter_test(args: argparse.Namespace) -> int:
    response = chat_completion(
        model=args.model,
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: OpenRouter OK",
            }
        ],
        max_tokens=20,
    )
    print(response.content.strip())
    print(f"model: {response.model}")
    if response.usage:
        print(f"usage: {response.usage}")
    return 0


def run_serve_api(args: argparse.Namespace) -> int:
    try:
        from api_server import run_api
    except RuntimeError as error:
        raise ValueError(str(error)) from error

    run_api(host=args.host, port=args.port, reload=args.reload)
    return 0


def run_queue_worker_command(args: argparse.Namespace) -> int:
    try:
        from api_server import run_queue_worker
    except RuntimeError as error:
        raise ValueError(str(error)) from error

    run_queue_worker()
    return 0


def run_generate(args: argparse.Namespace) -> int:
    slug = args.slug or slugify(args.name)
    app_dir, docs_dir, _source_dir, data = create_app_workspace(args, slug)
    result = run_full_pipeline(data, app_dir)
    mark_pipeline_done(docs_dir)

    print(f"Generated app: {app_dir}")
    print(f"features: {', '.join(data['features'])}")
    if result.export_path:
        print(f"export: {result.export_path}")
    for path in result.written_paths:
        print(f"- {path}")

    return 0


def run_reviewer(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_dev_outputs(source_dir)
    ensure_qa_outputs(docs_dir)
    ensure_refactor_outputs(docs_dir)
    ensure_runtime_outputs(docs_dir)
    ensure_repair_outputs(docs_dir)
    ensure_security_outputs(docs_dir)
    if args.mode == "openrouter":
        written_paths = write_openrouter_files(
            agent_name="reviewer",
            prompt_path=ROOT_DIR / "prompts" / "reviewer.md",
            app_input=data,
            docs_dir=docs_dir,
            context_filenames=[
                "requirements.md",
                "architecture.md",
                "design.md",
                "test_report.md",
                "bug_list.md",
                "refactor_report.md",
                "runtime_report.md",
                "repair_history.md",
                *PHASE_OUTPUTS["security"],
            ],
            expected_files=PHASE_OUTPUTS["reviewer"],
        )
    else:
        written_paths = write_review_documents(data, docs_dir, source_dir)
    mark_reviewer_done(docs_dir / "plane.md")

    print(f"Reviewer Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_security(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    backend_dir = app_dir / "backend"
    ensure_dev_outputs(source_dir)
    ensure_backend_outputs(docs_dir, app_dir)
    ensure_qa_outputs(docs_dir)
    ensure_runtime_outputs(docs_dir)
    written_paths = write_security_documents(data, docs_dir, source_dir, backend_dir)
    mark_security_done(docs_dir / "plane.md")

    print(f"Security/Release Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_runtime(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_dev_outputs(source_dir)
    ensure_qa_outputs(docs_dir)
    ensure_refactor_outputs(docs_dir)
    written_paths = run_runtime_verification(data, docs_dir, source_dir)
    mark_runtime_done(docs_dir / "plane.md")

    print(f"Runtime Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_refactor_command(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_dev_outputs(source_dir)
    ensure_qa_outputs(docs_dir)
    written_paths = run_refactor(data, docs_dir, source_dir)
    mark_refactor_done(docs_dir / "plane.md")

    print(f"Refactor Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_qa(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_dev_outputs(source_dir)
    written_paths = run_qa_checks(data, docs_dir, source_dir)
    mark_qa_done(docs_dir / "plane.md")

    print(f"QA/Test Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_dev(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    source_dir = app_dir / "source"
    ensure_ba_outputs(docs_dir)
    ensure_architect_outputs(docs_dir)
    ensure_uiux_outputs(docs_dir)
    if args.mode == "openrouter":
        written_paths = write_openrouter_source_files(
            agent_name="dev",
            prompt_path=ROOT_DIR / "prompts" / "dev.md",
            app_input=data,
            docs_dir=docs_dir,
            source_dir=source_dir,
            context_filenames=[
                *PHASE_OUTPUTS["architect"],
                *PHASE_OUTPUTS["uiux"],
                "requirements.md",
                "feature_list.md",
                "acceptance_criteria.md",
            ],
            allowed_paths=expected_source_paths(data),
            max_repairs=1,
        )
    else:
        written_paths = write_flutter_source(data, docs_dir, source_dir)
    mark_dev_done(docs_dir / "plane.md")

    print(f"DEV Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def run_uiux(args: argparse.Namespace) -> int:
    data, app_dir, docs_dir = load_app_input(args.slug)
    ensure_ba_outputs(docs_dir)
    ensure_architect_outputs(docs_dir)
    if args.mode == "openrouter":
        written_paths = write_openrouter_files(
            agent_name="uiux",
            prompt_path=ROOT_DIR / "prompts" / "uiux.md",
            app_input=data,
            docs_dir=docs_dir,
            context_filenames=[
                *PHASE_OUTPUTS["ba"],
                *PHASE_OUTPUTS["architect"],
            ],
            expected_files=PHASE_OUTPUTS["uiux"],
        )
    else:
        written_paths = write_uiux_documents(data, docs_dir)
    mark_uiux_done(docs_dir / "plane.md")

    print(f"UI/UX Agent completed: {app_dir}")
    for path in written_paths:
        print(f"- {path}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flutter-ai-factory",
        description="Generate Flutter mobile apps with an AI agent pipeline.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser(
        "create",
        help="Create a generated app workspace from user input.",
    )
    create_parser.add_argument("--name", required=True, help="App name.")
    create_parser.add_argument("--description", required=True, help="App description.")
    create_parser.add_argument(
        "--platform",
        default="android,ios",
        help='Target platform list, for example "android,ios".',
    )
    create_parser.add_argument(
        "--style",
        default="modern",
        help="UI style preference.",
    )
    create_parser.add_argument(
        "--backend",
        default="none",
        help="Backend requirement.",
    )
    create_parser.add_argument(
        "--features",
        default="",
        help="Comma-separated feature list.",
    )
    create_parser.add_argument(
        "--slug",
        default="",
        help="Optional output folder slug.",
    )
    create_parser.set_defaults(func=create_app)

    generate_parser = subparsers.add_parser(
        "generate",
        help="Create an app workspace, run the full pipeline, and export source.",
    )
    generate_parser.add_argument("--name", required=True, help="App name.")
    generate_parser.add_argument(
        "--description",
        required=True,
        help="App description.",
    )
    generate_parser.add_argument(
        "--platform",
        default="android,ios",
        help='Target platform list, for example "android,ios".',
    )
    generate_parser.add_argument(
        "--style",
        default="modern",
        help="UI style preference.",
    )
    generate_parser.add_argument(
        "--backend",
        default="none",
        help="Backend requirement.",
    )
    generate_parser.add_argument(
        "--features",
        default="",
        help="Comma-separated feature list. If omitted, inferred from description.",
    )
    generate_parser.add_argument(
        "--slug",
        default="",
        help="Optional output folder slug.",
    )
    generate_parser.set_defaults(func=run_generate)

    ba_parser = subparsers.add_parser(
        "run-ba",
        help="Run Phase 1 BA Agent for a generated app workspace.",
    )
    ba_parser.add_argument("--slug", required=True, help="Generated app slug.")
    ba_parser.add_argument(
        "--mode",
        choices=["rule", "openrouter"],
        default="rule",
        help="Generation mode.",
    )
    ba_parser.set_defaults(func=run_ba)

    backend_parser = subparsers.add_parser(
        "run-backend",
        help="Run Phase I Backend Agent for a generated app workspace.",
    )
    backend_parser.add_argument("--slug", required=True, help="Generated app slug.")
    backend_parser.set_defaults(func=run_backend)

    architect_parser = subparsers.add_parser(
        "run-architect",
        help="Run Phase 2 Architect Agent for a generated app workspace.",
    )
    architect_parser.add_argument("--slug", required=True, help="Generated app slug.")
    architect_parser.add_argument(
        "--mode",
        choices=["rule", "openrouter"],
        default="rule",
        help="Generation mode.",
    )
    architect_parser.set_defaults(func=run_architect)

    uiux_parser = subparsers.add_parser(
        "run-uiux",
        help="Run Phase 3 UI/UX Agent for a generated app workspace.",
    )
    uiux_parser.add_argument("--slug", required=True, help="Generated app slug.")
    uiux_parser.add_argument(
        "--mode",
        choices=["rule", "openrouter"],
        default="rule",
        help="Generation mode.",
    )
    uiux_parser.set_defaults(func=run_uiux)

    dev_parser = subparsers.add_parser(
        "run-dev",
        help="Run Phase 4 DEV Agent for a generated app workspace.",
    )
    dev_parser.add_argument("--slug", required=True, help="Generated app slug.")
    dev_parser.add_argument(
        "--mode",
        choices=["rule", "openrouter"],
        default="rule",
        help="Generation mode.",
    )
    dev_parser.set_defaults(func=run_dev)

    qa_parser = subparsers.add_parser(
        "run-qa",
        help="Run Phase 5 QA/Test Agent for a generated app workspace.",
    )
    qa_parser.add_argument("--slug", required=True, help="Generated app slug.")
    qa_parser.set_defaults(func=run_qa)

    refactor_parser = subparsers.add_parser(
        "run-refactor",
        help="Run Phase 6 Refactor Agent for a generated app workspace.",
    )
    refactor_parser.add_argument("--slug", required=True, help="Generated app slug.")
    refactor_parser.set_defaults(func=run_refactor_command)

    runtime_parser = subparsers.add_parser(
        "run-runtime",
        help="Run Phase F Runtime Verification for a generated app workspace.",
    )
    runtime_parser.add_argument("--slug", required=True, help="Generated app slug.")
    runtime_parser.set_defaults(func=run_runtime)

    security_parser = subparsers.add_parser(
        "run-security",
        help="Run Phase L Security & Release Agent for a generated app workspace.",
    )
    security_parser.add_argument("--slug", required=True, help="Generated app slug.")
    security_parser.set_defaults(func=run_security)

    reviewer_parser = subparsers.add_parser(
        "run-reviewer",
        help="Run Phase 7 Reviewer Agent for a generated app workspace.",
    )
    reviewer_parser.add_argument("--slug", required=True, help="Generated app slug.")
    reviewer_parser.add_argument(
        "--mode",
        choices=["rule", "openrouter"],
        default="rule",
        help="Generation mode.",
    )
    reviewer_parser.set_defaults(func=run_reviewer)

    run_all_parser = subparsers.add_parser(
        "run-all",
        help="Run all implemented phases and export source.",
    )
    run_all_parser.add_argument("--slug", required=True, help="Generated app slug.")
    run_all_parser.set_defaults(func=run_all)

    export_parser = subparsers.add_parser(
        "export-source",
        help="Export generated Flutter source and handoff docs as a zip archive.",
    )
    export_parser.add_argument("--slug", required=True, help="Generated app slug.")
    export_parser.set_defaults(func=run_export_source)

    openrouter_parser = subparsers.add_parser(
        "openrouter-test",
        help="Test OpenRouter API connectivity using OPENROUTER_API_KEY.",
    )
    openrouter_parser.add_argument(
        "--model",
        default="openai/gpt-oss-120b:free",
        help="OpenRouter model id.",
    )
    openrouter_parser.set_defaults(func=run_openrouter_test)

    api_parser = subparsers.add_parser(
        "serve-api",
        help="Start the FastAPI dashboard/API server.",
    )
    api_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="API bind host.",
    )
    api_parser.add_argument(
        "--port",
        default=8000,
        type=int,
        help="API bind port.",
    )
    api_parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable uvicorn reload.",
    )
    api_parser.set_defaults(func=run_serve_api)

    queue_worker_parser = subparsers.add_parser(
        "work-queue",
        help="Run the RQ worker for distributed API generation jobs.",
    )
    queue_worker_parser.set_defaults(func=run_queue_worker_command)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except FileNotFoundError as error:
        parser.error(str(error))
        return 2
    except OpenRouterError as error:
        parser.error(str(error))
        return 2
    except ValueError as error:
        parser.error(str(error))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
