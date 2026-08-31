"""Tests for application/scripts/create_survey_task.py."""

from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "application" / "scripts"


@pytest.fixture()
def create_survey_task_module():
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    module = importlib.import_module("create_survey_task")
    return importlib.reload(module)


def _seed_template(tasks_dir: Path, template_name: str) -> None:
    tasks_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        REPO_ROOT / "application" / "tasks" / template_name,
        tasks_dir / template_name,
    )


def test_create_survey_task_copies_template_and_rewrites_ids(
    tmp_path, create_survey_task_module, monkeypatch
) -> None:
    module = create_survey_task_module
    tasks_dir = tmp_path / "application" / "tasks"
    _seed_template(tasks_dir, module.DEFAULT_TEMPLATE)
    monkeypatch.setattr(module, "TASKS_DIR", tasks_dir)
    monkeypatch.setattr(
        sys, "argv", ["create_survey_task.py", "my-brand", "--title", "Мой опрос"]
    )

    module.main()

    dest = tasks_dir / "survey_my-brand"
    assert dest.is_dir()
    assert (dest / "instruction.md").is_file()
    assert (dest / "tests" / "test_state.py").is_file()

    questionnaire = yaml.safe_load(
        (dest / "input" / "questionnaire.yaml").read_text(encoding="utf-8")
    )
    assert questionnaire["id"] == "survey_my_brand_v1"
    assert questionnaire["title"] == "Мой опрос"

    toml_text = (dest / "task.toml").read_text(encoding="utf-8")
    assert 'name = "application/survey_my-brand"' in toml_text


def test_create_survey_task_custom_task_name_and_template(
    tmp_path, create_survey_task_module, monkeypatch
) -> None:
    module = create_survey_task_module
    tasks_dir = tmp_path / "application" / "tasks"
    _seed_template(tasks_dir, "example-survey_product-feedback")
    monkeypatch.setattr(module, "TASKS_DIR", tasks_dir)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "create_survey_task.py",
            "--task-name",
            "survey_custom-name",
            "--template",
            "example-survey_product-feedback",
        ],
    )

    module.main()

    assert (tasks_dir / "survey_custom-name").is_dir()


def test_create_survey_task_refuses_existing_dir_without_force(
    tmp_path, create_survey_task_module, monkeypatch
) -> None:
    module = create_survey_task_module
    tasks_dir = tmp_path / "application" / "tasks"
    _seed_template(tasks_dir, module.DEFAULT_TEMPLATE)
    (tasks_dir / "survey_taken").mkdir()
    monkeypatch.setattr(module, "TASKS_DIR", tasks_dir)
    monkeypatch.setattr(sys, "argv", ["create_survey_task.py", "taken"])

    with pytest.raises(SystemExit, match="already exists"):
        module.main()


def test_create_survey_task_missing_template_raises(
    tmp_path, create_survey_task_module, monkeypatch
) -> None:
    module = create_survey_task_module
    tasks_dir = tmp_path / "application" / "tasks"
    tasks_dir.mkdir(parents=True)
    monkeypatch.setattr(module, "TASKS_DIR", tasks_dir)
    monkeypatch.setattr(sys, "argv", ["create_survey_task.py", "anything"])

    with pytest.raises(SystemExit, match="Template task not found"):
        module.main()
