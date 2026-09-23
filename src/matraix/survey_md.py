"""Parse a human-authored Markdown survey into a MatrAIx survey task bundle.

Lets a researcher who does not want to hand-write ``task.toml`` /
``questionnaire.yaml`` describe a survey once, in Markdown, and get a
runnable ``application/tasks/<slug>/`` bundle for the ``shared-survey-form``
runtime (see ``application/task-spec/survey/README.md``).

Markdown contract
------------------

```markdown
---
title: Обратная связь по мобильному приложению Kaspi
language: ru
description: Optional one-line summary.
askRationale: true
askConfidence: false
---

# Введение

Free-form scenario/context text shown to the persona before question 1.
Becomes `input/context.md`. Optional.

## Вопрос 1 [single_choice]
Как часто вы пользуетесь Kaspi?
- Каждый день
- Несколько раз в неделю
- Раз в неделю
- Реже

## Вопрос 2 [open]
Что вам больше всего нравится в приложении?

## Вопрос 3 [scale 1-10]
Насколько вы готовы рекомендовать Kaspi друзьям?

## Вопрос 4 [nps]
Насколько вероятно, что вы порекомендуете нас другу?

## Вопрос 5 [multi_choice]
Какими продуктами Kaspi вы пользуетесь?
- Kaspi Pay
- Kaspi Магазин
- Kaspi Депозит
- Kaspi Кредит
```

Question headings are ``## <text> [<type>]``. Supported types:

- ``single_choice`` / ``multi_choice`` — bullet list below the prompt becomes
  ``options`` (auto-generated stable ids).
- ``open`` — free text, mapped to questionnaire type ``free_text``.
- ``scale N-M`` — numeric Likert scale with ``minValue=N`` / ``maxValue=M``
  (defaults to 1-5 when the range is omitted).
- ``nps`` — shorthand for a 0-10 Net Promoter Score scale.

Anything before the first ``## `` heading that is not the YAML front matter
is treated as free-form context and written to ``input/context.md``.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

_FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
_HEADING_RE = re.compile(r"^##\s+(?P<title>.+?)\s*\[(?P<type>[^\]]+)\]\s*$")
_BULLET_RE = re.compile(r"^[-*]\s+(.+)$")

_TYPE_ALIASES = {
    "single_choice": "single_choice",
    "single-choice": "single_choice",
    "choice": "single_choice",
    "multi_choice": "multi_choice",
    "multi-choice": "multi_choice",
    "multiple_choice": "multi_choice",
    "open": "free_text",
    "free_text": "free_text",
    "text": "free_text",
    "scale": "likert",
    "likert": "likert",
    "nps": "likert",
}

_DEFAULT_SCALE_MIN = 1
_DEFAULT_SCALE_MAX = 5


class SurveyMarkdownError(ValueError):
    """Raised when the input Markdown does not match the survey contract."""


@dataclass
class SurveyQuestion:
    id: str
    prompt: str
    type: str
    options: list[dict[str, str]] = field(default_factory=list)
    min_value: int | None = None
    max_value: int | None = None
    construct: str | None = None

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "id": self.id,
            "prompt": self.prompt,
            "type": self.type,
            "required": True,
        }
        if self.construct:
            out["construct"] = self.construct
        if self.type in {"single_choice", "multi_choice"}:
            out["options"] = self.options
        if self.type == "likert":
            out["minValue"] = self.min_value if self.min_value is not None else _DEFAULT_SCALE_MIN
            out["maxValue"] = self.max_value if self.max_value is not None else _DEFAULT_SCALE_MAX
        return out


@dataclass
class SurveyDocument:
    survey_id: str
    title: str
    language: str
    description: str
    ask_rationale: bool
    ask_confidence: bool
    context: str
    questions: list[SurveyQuestion]
    audience: dict[str, object] = field(default_factory=dict)


def _slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text).strip("-").lower()
    return slug or "survey"


def _parse_question_type(raw: str) -> tuple[str, int | None, int | None]:
    parts = raw.strip().lower().split()
    if not parts:
        raise SurveyMarkdownError(f"Empty question type in heading tag: [{raw}]")
    key = parts[0].replace("-", "_")
    if key not in _TYPE_ALIASES:
        raise SurveyMarkdownError(
            f"Unknown question type '{raw}'. Supported: single_choice, "
            "multi_choice, open, scale N-M, nps."
        )
    qtype = _TYPE_ALIASES[key]
    min_value: int | None = None
    max_value: int | None = None
    if key == "nps":
        min_value, max_value = 0, 10
    elif key in {"scale", "likert"} and len(parts) > 1:
        range_match = re.match(r"^(-?\d+)-(-?\d+)$", parts[1])
        if not range_match:
            raise SurveyMarkdownError(
                f"Scale range must look like 'scale 1-10', got '[{raw}]'"
            )
        min_value, max_value = int(range_match.group(1)), int(range_match.group(2))
    return qtype, min_value, max_value


def _parse_front_matter(text: str) -> tuple[dict[str, object], str]:
    match = _FRONT_MATTER_RE.match(text)
    if not match:
        raise SurveyMarkdownError(
            "Markdown survey must start with a '---' YAML front matter block "
            "(title, language, ...)."
        )
    raw_meta, body = match.group(1), match.group(2)
    meta = yaml.safe_load(raw_meta) or {}
    if not isinstance(meta, dict):
        raise SurveyMarkdownError("Front matter must be a YAML mapping.")
    return meta, body


def parse_survey_markdown(text: str, *, default_id: str | None = None) -> SurveyDocument:
    """Parse the contract described in this module's docstring."""
    meta, body = _parse_front_matter(text)

    title = str(meta.get("title") or "").strip()
    if not title:
        raise SurveyMarkdownError("Front matter must set 'title'.")
    language = str(meta.get("language") or "en").strip().lower()
    description = str(meta.get("description") or "").strip()
    ask_rationale = bool(meta.get("askRationale", False))
    ask_confidence = bool(meta.get("askConfidence", False))
    audience = meta.get("audience") or {}
    if not isinstance(audience, dict):
        raise SurveyMarkdownError("Front matter 'audience' must be a mapping when set.")
    survey_id = str(meta.get("id") or default_id or _slugify(title))

    lines = body.splitlines()
    context_lines: list[str] = []
    questions: list[SurveyQuestion] = []

    index = 0
    seen_heading = False
    while index < len(lines):
        line = lines[index]
        heading_match = _HEADING_RE.match(line)
        if heading_match is None:
            if not seen_heading and not line.startswith("# "):
                context_lines.append(line)
            index += 1
            continue

        seen_heading = True
        raw_title = heading_match.group("title").strip()
        qtype, min_value, max_value = _parse_question_type(heading_match.group("type"))
        index += 1

        prompt_lines: list[str] = []
        bullets: list[str] = []
        while index < len(lines) and not _HEADING_RE.match(lines[index]):
            candidate = lines[index]
            bullet_match = _BULLET_RE.match(candidate)
            if bullet_match:
                bullets.append(bullet_match.group(1).strip())
            elif candidate.strip():
                prompt_lines.append(candidate.strip())
            index += 1

        prompt = " ".join(prompt_lines).strip() or raw_title
        if qtype in {"single_choice", "multi_choice"} and not bullets:
            raise SurveyMarkdownError(
                f"Question '{raw_title}' is {qtype} but has no bullet-list options."
            )

        question_number = len(questions) + 1
        question_id = f"q{question_number}"
        options = [
            {"id": f"{question_id}_opt{opt_index}", "label": label}
            for opt_index, label in enumerate(bullets, start=1)
        ]
        questions.append(
            SurveyQuestion(
                id=question_id,
                prompt=prompt,
                type=qtype,
                options=options,
                min_value=min_value,
                max_value=max_value,
            )
        )

    if not questions:
        raise SurveyMarkdownError("No questions found (expected '## <prompt> [<type>]' headings).")

    context_text = "\n".join(context_lines).strip()

    return SurveyDocument(
        survey_id=survey_id,
        title=title,
        language=language,
        description=description,
        ask_rationale=ask_rationale,
        ask_confidence=ask_confidence,
        context=context_text,
        questions=questions,
        audience=audience,
    )


_TASK_TOML_TEMPLATE = """\
version = "1.0"
artifacts = [ "/app/output",]

[task]
name = "application/{slug}"

[metadata]
title = {title}
difficulty = "easy"
type = "survey"
domain = "software"
language = "{language}"
tags = [ "markdown-import", "{slug}",]

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = 600.0

[environment]
definition = "application/shared-survey-form"
build_timeout_sec = 600.0
cpus = 1
memory_mb = 2048
storage_mb = 10240
gpus = 0
"""

_INSTRUCTION_TEMPLATES = {
    "ru": """\
# {title}

{description}

Прочитайте вводный материал (если он есть), затем ответьте на каждый вопрос анкеты.

## Как отвечать

- Ответьте на все обязательные вопросы.
- Для вопросов с вариантами ответа используйте идентификаторы предложенных опций.
- Для шкал используйте целое число в указанном диапазоне.
- Давайте только ответ, если вопрос не просит дополнительно указать причину или уверенность.
""",
    "en": """\
# {title}

{description}

Read the intro material if present, then answer every question in the questionnaire.

## How to answer

- Answer every required question.
- For multiple-choice, use the listed option ids.
- For rating scales, use a whole number in the given range.
- Give the answer alone unless a question also asks for a short reason or confidence.
""",
}


def _instruction_markdown(doc: SurveyDocument) -> str:
    template = _INSTRUCTION_TEMPLATES.get(doc.language, _INSTRUCTION_TEMPLATES["en"])
    description = doc.description or (
        "Пожалуйста, поделитесь своим мнением, отвечая как можно честнее."
        if doc.language == "ru"
        else "Please share your honest reaction to every question below."
    )
    return template.format(title=doc.title, description=description)


def _questionnaire_yaml(doc: SurveyDocument) -> str:
    payload: dict[str, object] = {
        "schemaVersion": "1.0",
        "id": doc.survey_id,
        "title": doc.title,
    }
    if doc.description:
        payload["description"] = doc.description
    if doc.ask_rationale:
        payload["askRationale"] = True
    if doc.ask_confidence:
        payload["askConfidence"] = True
    payload["questions"] = [question.to_dict() for question in doc.questions]
    return yaml.safe_dump(payload, allow_unicode=True, sort_keys=False)


# ``audience.country`` is not a persona dimension (the global schema has no
# country field), so it selects a country-specific persona pool instead of
# becoming a filter that would match nobody.
COUNTRY_PERSONA_POOLS: dict[str, str] = {
    "KZ": "persona/datasets/matraix-persona-kz-dev-sample",
}


def _audience_pool(audience: dict[str, object]) -> str | None:
    explicit = str(audience.get("pool") or "").strip()
    if explicit:
        return explicit
    country = audience.get("country")
    if country is None:
        return None
    codes = [str(code).strip().upper() for code in (country if isinstance(country, list) else [country])]
    codes = [code for code in codes if code]
    if len(codes) != 1 or codes[0] not in COUNTRY_PERSONA_POOLS:
        supported = ", ".join(sorted(COUNTRY_PERSONA_POOLS))
        raise SurveyMarkdownError(
            f"audience.country: no persona pool for {codes or country!r}; "
            f"supported: {supported}. Set audience.pool to use another dataset."
        )
    return COUNTRY_PERSONA_POOLS[codes[0]]


def _persona_strategy_json(doc: SurveyDocument) -> str:
    pool = _audience_pool(doc.audience)
    dimension_filters = {
        key: value if isinstance(value, list) else [value]
        for key, value in doc.audience.items()
        if key not in {"sampleSize", "country", "pool"}
    }
    sample_size = doc.audience.get("sampleSize", 20)
    payload: dict[str, object] = {"schemaVersion": "1.0"}
    if pool:
        payload["pool"] = pool
    payload.update(
        {
            "sources": [],
            "dimensionFilters": dimension_filters,
            "sampling": {
                "mode": "random",
                "sampleSize": int(sample_size) if isinstance(sample_size, (int, float)) else 20,
            },
        }
    )
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


_REPORTING_JSON = json.dumps({"schemaVersion": "1.0", "contextRules": []}, indent=2) + "\n"


def _solve_sh(doc: SurveyDocument) -> str:
    """Generic oracle: answers every question with a plausible default value."""
    lines = [
        "#!/bin/bash",
        "set -euo pipefail",
        "",
        "mkdir -p /app/output",
        "",
        "python3 <<'PY'",
        "from __future__ import annotations",
        "",
        "import json",
        "from datetime import datetime, timedelta, timezone",
        "from pathlib import Path",
        "",
        'OUTPUT = Path("/app/output/survey_result.json")',
        'QUESTIONNAIRE_CANDIDATES = (',
        '    Path("/app/input/questionnaire.yaml"),',
        '    Path("/app/input/input/questionnaire.yaml"),',
        ")",
        "",
        "try:",
        "    import yaml",
        "except ImportError:",
        "    yaml = None",
        "",
        "",
        "def _load_instrument() -> dict:",
        "    for path in QUESTIONNAIRE_CANDIDATES:",
        "        if path.is_file() and yaml is not None:",
        "            data = yaml.safe_load(path.read_text(encoding='utf-8')) or {}",
        "            if isinstance(data, dict) and data.get('questions'):",
        "                return data",
        "    return {}",
        "",
        "",
        "def _default_value(question: dict) -> object:",
        "    qtype = str(question.get('type') or '')",
        "    if qtype == 'likert':",
        "        lo = int(question.get('minValue', 1))",
        "        hi = int(question.get('maxValue', 5))",
        "        return (lo + hi) // 2",
        "    if qtype == 'single_choice':",
        "        options = question.get('options') or []",
        "        return str(options[0].get('id')) if options else ''",
        "    if qtype == 'multi_choice':",
        "        options = question.get('options') or []",
        "        return [str(options[0].get('id'))] if options else []",
        "    return 'This is a placeholder oracle answer.'",
        "",
        "",
        "def _ts(base: datetime, offset: int) -> str:",
        "    return (base + timedelta(seconds=offset)).isoformat().replace('+00:00', 'Z')",
        "",
        "",
        "instrument = _load_instrument()",
        "questions = list(instrument.get('questions') or [])",
        "answers = []",
        "for question in questions:",
        "    qid = str(question.get('id') or '').strip()",
        "    if not qid:",
        "        continue",
        "    answers.append({",
        "        'questionId': qid,",
        "        'prompt': str(question.get('prompt') or qid),",
        "        'value': _default_value(question),",
        "    })",
        "",
        "base = datetime.now(timezone.utc).replace(microsecond=0)",
        "instrument_id = str(instrument.get('id') or 'survey')",
        "trajectory = [{",
        "    'timestamp': _ts(base, 0),",
        "    'actor': 'system',",
        "    'action': 'survey_started',",
        "    'context': {'instrumentId': instrument_id, 'numQuestions': len(questions)},",
        "    'outcome': {'status': 'started'},",
        "}]",
        "offset = 1",
        "for index, question in enumerate(questions, start=1):",
        "    qid = str(question.get('id') or '').strip()",
        "    if not qid:",
        "        continue",
        "    qctx = {",
        "        'instrumentId': instrument_id,",
        "        'questionId': qid,",
        "        'questionIndex': index,",
        "        'questionType': str(question.get('type') or ''),",
        "    }",
        "    trajectory.append({",
        "        'timestamp': _ts(base, offset),",
        "        'actor': 'assistant',",
        "        'action': 'ask_question',",
        "        'context': qctx,",
        "        'outcome': {'prompt': str(question.get('prompt') or qid)},",
        "    })",
        "    offset += 1",
        "    value = _default_value(question)",
        "    trajectory.append({",
        "        'timestamp': _ts(base, offset),",
        "        'actor': 'user',",
        "        'action': 'answer_question',",
        "        'context': qctx,",
        "        'outcome': {'questionId': qid, 'value': value},",
        "    })",
        "    offset += 1",
        "",
        "trajectory.append({",
        "    'timestamp': _ts(base, offset),",
        "    'actor': 'system',",
        "    'action': 'survey_completed',",
        "    'context': {'instrumentId': instrument_id},",
        "    'outcome': {'numAnswered': len(answers), 'missingRequiredQuestionIds': [], 'valid': True},",
        "})",
        "",
        "payload = {",
        "    'instrument': {'id': instrument_id, 'title': str(instrument.get('title') or '')},",
        "    'answers': answers,",
        "    'trajectory': trajectory,",
        "}",
        "OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\\n', encoding='utf-8')",
        "PY",
        "",
    ]
    return "\n".join(lines)


_TASK_README_TEMPLATE = """\
# {title}

Survey task generated from a Markdown source with
`application/scripts/build_task_from_md.py`. Uses the shared
`application/shared-survey-form` runtime — see
[Application Tasks](../README.md).

## Smoke run

```bash
uv run matraix smoke application/tasks/{slug}
```

## Regenerate

```bash
uv run python application/scripts/build_task_from_md.py \\
  <source.md> --out application/tasks/{slug} --force
```
"""


def render_task_bundle(doc: SurveyDocument, task_dir: Path) -> list[Path]:
    """Write a full survey task bundle for ``doc`` under ``task_dir``.

    Returns the list of files written.
    """
    slug = task_dir.name
    input_dir = task_dir / "input"
    tests_dir = task_dir / "tests"
    solution_dir = task_dir / "solution"
    for directory in (task_dir, input_dir, tests_dir, solution_dir):
        directory.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []

    def _write(path: Path, content: str, *, executable: bool = False) -> None:
        path.write_text(content, encoding="utf-8")
        if executable:
            path.chmod(path.stat().st_mode | 0o111)
        written.append(path)

    _write(
        task_dir / "task.toml",
        _TASK_TOML_TEMPLATE.format(
            slug=slug, language=doc.language, title=json.dumps(doc.title, ensure_ascii=False)
        ),
    )
    _write(task_dir / "instruction.md", _instruction_markdown(doc))
    _write(input_dir / "questionnaire.yaml", _questionnaire_yaml(doc))
    if doc.context:
        _write(input_dir / "context.md", doc.context + "\n")
    _write(task_dir / "persona_strategy.json", _persona_strategy_json(doc))
    _write(task_dir / "reporting.json", _REPORTING_JSON)
    _write(task_dir / "README.md", _TASK_README_TEMPLATE.format(title=doc.title, slug=slug))

    repo_root = Path(__file__).resolve().parents[2]
    shared_dir = repo_root / "application" / "task-spec" / "shared"
    reference_task = (
        repo_root / "application" / "tasks" / "example-survey_product-feedback"
    )
    verifier_env_src = shared_dir / "verifier_env_with_tests_dir.sh"
    if not verifier_env_src.is_file():
        verifier_env_src = reference_task / "tests" / "verifier_env.sh"
    if verifier_env_src.is_file():
        _write(tests_dir / "verifier_env.sh", verifier_env_src.read_text(encoding="utf-8"))
    test_state_src = reference_task / "tests" / "test_state.py"
    if test_state_src.is_file():
        _write(tests_dir / "test_state.py", test_state_src.read_text(encoding="utf-8"))
    test_sh_src = reference_task / "tests" / "test.sh"
    if test_sh_src.is_file():
        _write(tests_dir / "test.sh", test_sh_src.read_text(encoding="utf-8"), executable=True)

    _write(solution_dir / "solve.sh", _solve_sh(doc), executable=True)

    return written
