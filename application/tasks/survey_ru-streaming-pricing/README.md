# Опрос о подписке (RU / СНГ)

MatrAIx **survey** task с вопросами и брифом на русском языке — образец для
собственных опросов на рынок СНГ. Тема: цены и тарифы стримингового сервиса
«КиноПоток» (вымышленный продукт). Используется как шаблон по умолчанию для
`application/scripts/create_survey_task.py`.

Структура задачи:

- `instruction.md`, `task.toml`, `tests/` — на русском / без изменений
  (генерик-верификатор из `example-survey_product-feedback`)
- `input/context.md`, `input/questionnaire.yaml` — русский бриф и анкета
- `persona_strategy.json`, `reporting.json` — фильтр `primary_language: Russian`
  + стратификация по `economic_motivation`

Копирует и переиспользует всё то же самое `application/shared-survey-form` —
никаких изменений платформенного кода не требуется: язык опроса определяется
только содержимым `instruction.md` / `input/context.md` /
`input/questionnaire.yaml`. `option.id` остаются ASCII-слагами (контракт
ответа), `option.label` — на русском.

## Быстрый прогон (без модели)

```bash
uv run harbor run -p application/tasks/survey_ru-streaming-pricing -a oracle
```

## С персона-агентом

```bash
uv run python application/scripts/generate_application_job.py \
  --task application/tasks/survey_ru-streaming-pricing \
  --execution-mode auto \
  --persona-ids 0042

export ANTHROPIC_API_KEY="sk-ant-..."   # или другой ключ — см. docs/configuration.md
export MATRIX_SURVEY_TASK_PATH=application/tasks/survey_ru-streaming-pricing
uv run harbor run -c configs/jobs/application-task-job-recipe/<сгенерированный-файл>.yaml
```

## С персонами, локализованными на СНГ

Сначала сгенерируй пул персон с привязкой к странам СНГ (страна/город/валюта
в системном промпте — см. `docs/persona/README.md` → «CIS-localized pools»):

```bash
uv run python persona/scripts/generate_cis_personas.py --count 60 --countries ru,kz,by
```

Затем укажи `persona_pool: persona/datasets/cis-personas-60` в Playground
(Setup → Dataset) или в job YAML — персона будет отвечать по-русски, думая в
своей местной валюте (тенге, белорусский рубль и т. д.).

## Как сделать свой опрос

Не копируй этот файл вручную — используй скаффолдер:

```bash
uv run python application/scripts/create_survey_task.py my-survey-slug \
  --title "Мой опрос"
```

(This task is the script's default `--template`.)

См. `application/scripts/create_survey_task.py --help` и
[Application Tasks](../README.md).
