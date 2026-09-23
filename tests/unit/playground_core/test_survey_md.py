"""Tests for the Markdown-survey-to-task-bundle parser (matraix.survey_md)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from matraix.survey_md import (
    SurveyMarkdownError,
    parse_survey_markdown,
    render_task_bundle,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
KASPI_MD = REPO_ROOT / "examples" / "surveys" / "kaspi-app-feedback.ru.md"

_MINIMAL_MD = """\
---
title: Sample Survey
language: en
---

# Intro

Some context text.

## How often do you use it? [single_choice]
Pick one.
- Daily
- Weekly
- Never

## Anything else? [open]
Tell us more.

## Rate it [scale 1-7]
Give a rating.

## Would you recommend us? [nps]
0-10 please.
"""


def test_parse_minimal_markdown() -> None:
    doc = parse_survey_markdown(_MINIMAL_MD)
    assert doc.title == "Sample Survey"
    assert doc.language == "en"
    assert doc.context == "Some context text."
    assert [q.id for q in doc.questions] == ["q1", "q2", "q3", "q4"]

    q1 = doc.questions[0]
    assert q1.type == "single_choice"
    assert [opt["label"] for opt in q1.options] == ["Daily", "Weekly", "Never"]
    assert q1.options[0]["id"] == "q1_opt1"

    q2 = doc.questions[1]
    assert q2.type == "free_text"
    assert q2.options == []

    q3 = doc.questions[2]
    assert q3.type == "likert"
    assert (q3.min_value, q3.max_value) == (1, 7)

    q4 = doc.questions[3]
    assert q4.type == "likert"
    assert (q4.min_value, q4.max_value) == (0, 10)


def test_missing_front_matter_raises() -> None:
    with pytest.raises(SurveyMarkdownError):
        parse_survey_markdown("## Question [open]\nPrompt\n")


def test_missing_title_raises() -> None:
    with pytest.raises(SurveyMarkdownError):
        parse_survey_markdown("---\nlanguage: en\n---\n## Q [open]\nPrompt\n")


def test_choice_question_without_options_raises() -> None:
    bad_md = "---\ntitle: X\n---\n## Pick one [single_choice]\nNo bullets here.\n"
    with pytest.raises(SurveyMarkdownError):
        parse_survey_markdown(bad_md)


def test_unknown_question_type_raises() -> None:
    bad_md = "---\ntitle: X\n---\n## Q [not_a_type]\nPrompt\n"
    with pytest.raises(SurveyMarkdownError):
        parse_survey_markdown(bad_md)


def test_no_questions_raises() -> None:
    with pytest.raises(SurveyMarkdownError):
        parse_survey_markdown("---\ntitle: X\n---\nJust prose, no headings.\n")


def test_parse_russian_reference_survey() -> None:
    text = KASPI_MD.read_text(encoding="utf-8")
    doc = parse_survey_markdown(text)
    assert doc.language == "ru"
    assert doc.ask_rationale is True
    assert doc.audience["country"] == ["KZ"]
    assert doc.audience["sampleSize"] == 30
    assert len(doc.questions) == 7
    types = [q.type for q in doc.questions]
    assert types == [
        "single_choice",
        "multi_choice",
        "free_text",
        "free_text",
        "likert",
        "likert",
        "single_choice",
    ]
    nps_question = doc.questions[5]
    assert (nps_question.min_value, nps_question.max_value) == (0, 10)


def test_render_task_bundle_writes_expected_files(tmp_path: Path) -> None:
    doc = parse_survey_markdown(_MINIMAL_MD, default_id="sample-survey")
    task_dir = tmp_path / "sample-survey"
    written = render_task_bundle(doc, task_dir)

    names = {path.relative_to(task_dir).as_posix() for path in written}
    assert "task.toml" in names
    assert "instruction.md" in names
    assert "input/questionnaire.yaml" in names
    assert "input/context.md" in names
    assert "persona_strategy.json" in names
    assert "reporting.json" in names
    assert "tests/test_state.py" in names
    assert "tests/test.sh" in names
    assert "solution/solve.sh" in names

    questionnaire = yaml.safe_load((task_dir / "input" / "questionnaire.yaml").read_text(encoding="utf-8"))
    assert questionnaire["id"] == "sample-survey"
    assert len(questionnaire["questions"]) == 4
    assert questionnaire["questions"][0]["options"][0]["id"] == "q1_opt1"

    solve_sh = (task_dir / "solution" / "solve.sh").read_text(encoding="utf-8")
    assert solve_sh.startswith("#!/bin/bash")

    task_toml = (task_dir / "task.toml").read_text(encoding="utf-8")
    assert 'type = "survey"' in task_toml
    assert 'language = "en"' in task_toml


def test_render_task_bundle_without_context_skips_context_file(tmp_path: Path) -> None:
    md_no_context = "---\ntitle: No Context\nlanguage: en\n---\n## Q [open]\nPrompt\n"
    doc = parse_survey_markdown(md_no_context, default_id="no-context")
    task_dir = tmp_path / "no-context"
    render_task_bundle(doc, task_dir)
    assert not (task_dir / "input" / "context.md").exists()


def test_render_task_bundle_records_title_for_display(tmp_path: Path) -> None:
    import tomllib

    md = _MINIMAL_MD.replace("title: Sample Survey", 'title: Опрос "Kaspi" \\ тест')
    doc = parse_survey_markdown(md, default_id="sample-survey")
    task_dir = tmp_path / "sample-survey"
    render_task_bundle(doc, task_dir)
    parsed = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))
    assert parsed["metadata"]["title"] == doc.title


def test_audience_country_selects_country_pool_not_a_filter() -> None:
    import json

    from matraix.survey_md import _persona_strategy_json

    md = _MINIMAL_MD.replace("title: Sample Survey", "title: Sample Survey\naudience:\n  country: [KZ]\n  sampleSize: 12")
    strategy = json.loads(_persona_strategy_json(parse_survey_markdown(md, default_id="s")))
    assert strategy["pool"] == "persona/datasets/matraix-persona-kz-dev-sample"
    assert "country" not in strategy["dimensionFilters"]
    assert strategy["sampling"]["sampleSize"] == 12


def test_audience_unknown_country_fails_loudly() -> None:
    from matraix.survey_md import SurveyMarkdownError, _persona_strategy_json

    md = _MINIMAL_MD.replace("title: Sample Survey", "title: Sample Survey\naudience:\n  country: [FR]")
    with pytest.raises(SurveyMarkdownError, match="supported: KZ"):
        _persona_strategy_json(parse_survey_markdown(md, default_id="s"))
