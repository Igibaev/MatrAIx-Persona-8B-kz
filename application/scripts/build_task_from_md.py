#!/usr/bin/env python3
"""Build a runnable survey task bundle from a Markdown survey source.

See ``src/matraix/survey_md.py`` for the Markdown contract, and
``docs/application/task-guide.md`` ("Быстрый способ: из Markdown") for a
worked example. Typical usage::

    uv run python application/scripts/build_task_from_md.py \\
      examples/surveys/kaspi-feedback.ru.md \\
      --out application/tasks/example-survey-ru_kaspi-app-feedback

Also reachable as ``uv run matraix survey-from-md <file> --out <task-dir>``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _repo_imports import REPO_ROOT, ensure_application_script_imports

ensure_application_script_imports()

from matraix.survey_md import (
    SurveyMarkdownError,
    parse_survey_markdown,
    render_task_bundle,
)


def build_task_from_md(source: Path, out_dir: Path, *, force: bool = False) -> list[Path]:
    text = source.read_text(encoding="utf-8")
    doc = parse_survey_markdown(text, default_id=out_dir.name)
    if out_dir.exists() and any(out_dir.iterdir()) and not force:
        raise SystemExit(
            f"error: {out_dir} already exists and is not empty. Pass --force to overwrite."
        )
    return render_task_bundle(doc, out_dir)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the Markdown survey source")
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Destination task directory (e.g. application/tasks/<slug>)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing non-empty destination directory",
    )
    args = parser.parse_args(argv)

    source = args.source if args.source.is_absolute() else (Path.cwd() / args.source)
    out_dir = args.out if args.out.is_absolute() else (Path.cwd() / args.out)

    try:
        written = build_task_from_md(source, out_dir, force=args.force)
    except SurveyMarkdownError as exc:
        sys.exit(f"error: {exc}")
    except FileNotFoundError as exc:
        sys.exit(f"error: {exc}")

    rel_out = out_dir.relative_to(REPO_ROOT) if REPO_ROOT in out_dir.parents or out_dir == REPO_ROOT else out_dir
    print(f"Wrote {len(written)} files to {rel_out}/")
    for path in written:
        print(f"  {path.relative_to(out_dir)}")
    print()
    print("Smoke test with:")
    print(f"  uv run matraix smoke {rel_out}")


if __name__ == "__main__":
    main()
