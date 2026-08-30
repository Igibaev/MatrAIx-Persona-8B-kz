#!/bin/bash
set -euo pipefail

mkdir -p /app/output

python3 <<'PY'
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT = Path("/app/output/survey_result.json")
QUESTIONNAIRE_CANDIDATES = (
    Path("/app/input/questionnaire.yaml"),
    Path("/app/input/input/questionnaire.yaml"),
)

try:
    import yaml
except ImportError:
    yaml = None


def _load_instrument() -> dict:
    for path in QUESTIONNAIRE_CANDIDATES:
        if path.is_file() and yaml is not None:
            data = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
            if isinstance(data, dict) and data.get('questions'):
                return data
    return {}


def _default_value(question: dict) -> object:
    qtype = str(question.get('type') or '')
    if qtype == 'likert':
        lo = int(question.get('minValue', 1))
        hi = int(question.get('maxValue', 5))
        return (lo + hi) // 2
    if qtype == 'single_choice':
        options = question.get('options') or []
        return str(options[0].get('id')) if options else ''
    if qtype == 'multi_choice':
        options = question.get('options') or []
        return [str(options[0].get('id'))] if options else []
    return 'This is a placeholder oracle answer.'


def _ts(base: datetime, offset: int) -> str:
    return (base + timedelta(seconds=offset)).isoformat().replace('+00:00', 'Z')


instrument = _load_instrument()
questions = list(instrument.get('questions') or [])
answers = []
for question in questions:
    qid = str(question.get('id') or '').strip()
    if not qid:
        continue
    answers.append({
        'questionId': qid,
        'prompt': str(question.get('prompt') or qid),
        'value': _default_value(question),
    })

base = datetime.now(timezone.utc).replace(microsecond=0)
instrument_id = str(instrument.get('id') or 'survey')
trajectory = [{
    'timestamp': _ts(base, 0),
    'actor': 'system',
    'action': 'survey_started',
    'context': {'instrumentId': instrument_id, 'numQuestions': len(questions)},
    'outcome': {'status': 'started'},
}]
offset = 1
for index, question in enumerate(questions, start=1):
    qid = str(question.get('id') or '').strip()
    if not qid:
        continue
    qctx = {
        'instrumentId': instrument_id,
        'questionId': qid,
        'questionIndex': index,
        'questionType': str(question.get('type') or ''),
    }
    trajectory.append({
        'timestamp': _ts(base, offset),
        'actor': 'assistant',
        'action': 'ask_question',
        'context': qctx,
        'outcome': {'prompt': str(question.get('prompt') or qid)},
    })
    offset += 1
    value = _default_value(question)
    trajectory.append({
        'timestamp': _ts(base, offset),
        'actor': 'user',
        'action': 'answer_question',
        'context': qctx,
        'outcome': {'questionId': qid, 'value': value},
    })
    offset += 1

trajectory.append({
    'timestamp': _ts(base, offset),
    'actor': 'system',
    'action': 'survey_completed',
    'context': {'instrumentId': instrument_id},
    'outcome': {'numAnswered': len(answers), 'missingRequiredQuestionIds': [], 'valid': True},
})

payload = {
    'instrument': {'id': instrument_id, 'title': str(instrument.get('title') or '')},
    'answers': answers,
    'trajectory': trajectory,
}
OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
PY
