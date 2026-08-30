# Обратная связь по мобильному приложению Kaspi.kz

Survey task generated from a Markdown source with
`application/scripts/build_task_from_md.py`. Uses the shared
`application/shared-survey-form` runtime — see
[Application Tasks](../README.md).

## Smoke run

```bash
uv run matraix smoke application/tasks/example-survey-ru_kaspi-app-feedback
```

## Regenerate

```bash
uv run python application/scripts/build_task_from_md.py \
  <source.md> --out application/tasks/example-survey-ru_kaspi-app-feedback --force
```
