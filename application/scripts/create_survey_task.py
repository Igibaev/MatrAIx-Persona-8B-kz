#!/usr/bin/env python3
"""Scaffold a new local Survey task by copying an existing one.

Copies every file from ``--template`` (default: ``survey_ru-streaming-pricing``,
a full Russian-language example) into ``application/tasks/<prefix>_<slug>/``,
then rewrites the questionnaire
``id`` and (optionally) ``title`` so the new task does not collide with the
template's instrument id. Everything else — ``instruction.md``,
``input/context.md``, ``input/questionnaire.yaml`` question text,
``persona_strategy.json`` filters — is yours to edit afterward; this script
only handles the copy + id bookkeeping.

MatrAIx is not accepting upstream contributions of new
``application/tasks/...`` scenarios right now (see
``application/tasks/README.md``), so this is meant for **local / private**
survey tasks on your own fork or checkout — not for a PR back to the
upstream project.

Usage:
    uv run python application/scripts/create_survey_task.py my-brand-pricing \\
        --title "Мой опрос про цены"

    # Fully custom folder name / different template:
    uv run python application/scripts/create_survey_task.py \\
        --task-name survey_my-brand-pricing \\
        --template example-survey_product-feedback

Naming: this writes to ``application/tasks/<prefix>_<slug>``
(default ``--prefix survey``), matching existing non-reference survey tasks
like ``survey_annual-checkup-habits``. ``example-survey_product-feedback``
stays the repo's canonical **reference** task (see
``application/tasks/README.md``); use it as ``--template`` too if you want
English-only scaffolding instead.
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

import yaml

from _repo_imports import REPO_ROOT

TASKS_DIR = REPO_ROOT / "application" / "tasks"
DEFAULT_TEMPLATE = "survey_ru-streaming-pricing"


def _slug(value: str) -> str:
    """Lowercase slug; keeps ``_`` so ``<prefix>_<slug>`` folder names round-trip."""
    slug = re.sub(r"[^a-z0-9_]+", "-", value.lower()).strip("-")
    if not slug:
        raise SystemExit(f"could not derive a slug from {value!r}")
    return slug


def _rewrite_questionnaire(
    path: Path, *, instrument_id: str, title: str | None
) -> None:
    if not path.is_file():
        return
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return
    data["id"] = instrument_id
    if title:
        data["title"] = title
        data["description"] = str(data.get("description") or title)
    path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def _rewrite_task_toml(path: Path, *, task_name: str) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    text = re.sub(
        r'(\[task\]\s*\nname\s*=\s*)"[^"]*"',
        r'\1"application/{}"'.format(task_name),
        text,
        count=1,
    )
    path.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "slug",
        nargs="?",
        default=None,
        help="Short id for the new survey (e.g. my-brand-pricing)",
    )
    parser.add_argument(
        "--prefix",
        default="survey",
        help='Folder prefix — task lands at application/tasks/<prefix>_<slug> (default: "survey")',
    )
    parser.add_argument(
        "--task-name",
        default=None,
        help="Full application/tasks/<name> folder name, overrides --slug/--prefix",
    )
    parser.add_argument(
        "--template",
        default=DEFAULT_TEMPLATE,
        help=f"Template task under application/tasks/ to copy (default: {DEFAULT_TEMPLATE})",
    )
    parser.add_argument("--title", default=None, help="Russian (or any language) survey title")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the destination if it already exists",
    )
    args = parser.parse_args()

    if args.task_name:
        task_name = _slug(args.task_name)
    elif args.slug:
        task_name = f"{_slug(args.prefix)}_{_slug(args.slug)}"
    else:
        raise SystemExit("Provide a slug, or --task-name")

    template_dir = TASKS_DIR / args.template
    if not template_dir.is_dir():
        raise SystemExit(f"Template task not found: {template_dir}")

    dest_dir = TASKS_DIR / task_name
    if dest_dir.exists():
        if not args.force:
            raise SystemExit(f"{dest_dir} already exists (pass --force to overwrite)")
        shutil.rmtree(dest_dir)

    shutil.copytree(template_dir, dest_dir)
    print(f"[create-survey-task] copied {args.template} -> application/tasks/{task_name}")

    instrument_id = _slug(task_name).replace("-", "_") + "_v1"
    _rewrite_questionnaire(
        dest_dir / "input" / "questionnaire.yaml",
        instrument_id=instrument_id,
        title=args.title,
    )
    _rewrite_task_toml(dest_dir / "task.toml", task_name=task_name)

    print(f"[create-survey-task] set questionnaire id -> {instrument_id}")
    print("[create-survey-task] next steps:")
    print(f"  1. Edit application/tasks/{task_name}/instruction.md")
    print(f"  2. Edit application/tasks/{task_name}/input/context.md")
    print(f"  3. Edit application/tasks/{task_name}/input/questionnaire.yaml (questions + options)")
    print(f"  4. Adjust application/tasks/{task_name}/persona_strategy.json for your target cohort")
    print(
        "  5. Smoke-test: uv run harbor run -p application/tasks/{} -a oracle "
        "(only works if solution/solve.sh answers match your new question ids)".format(task_name)
    )
    print(
        "  6. Run with a persona agent: uv run python application/scripts/generate_application_job.py "
        f"--task application/tasks/{task_name} --execution-mode auto --persona-ids 0042"
    )


if __name__ == "__main__":
    main()
