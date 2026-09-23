# MatrAIx — сводка проекта для LLM-контекста

## Что это
**MatrAIx** — инфраструктура для тестирования AI-систем и интерактивных продуктов
на популяции симулированных пользователей ("персон"), а не на одном обобщённом
юзере. Вместо реальных людей продукт прогоняется через LLM-агентов,
инстанциированных из семплированных записей персон, по воспроизводимым задачам
в четырёх средах: **Survey** (опросы), **AI Chatbot**, **Web**, **App**
(нативные desktop/mobile, включая macOS и iOS).

Название — отсылка к "Матрице": симулированный мир для исследования и
стресс-тестирования, **не замена** данным от реальных людей.

Статус: научный проект (Harvard/MIT-аффилиация), есть arXiv-препринт
(arXiv:2608.04205, "MatrAIx: Simulating the World with 8.3 Billion Persona
Agents"), открытый датасет Persona 1M на Hugging Face, лицензия MIT.

## Ключевая архитектура
- **Схема персон**: 1290 категориальных измерений (демография, психология,
  способности, поведение).
- **Персоны**: синтетическая генерация с учётом зависимостей между полями +
  заземление на реальных данных ("evidence-aware human grounding").
  Публичный релиз — детерминированный quality-filtered корсет из **1M персон**
  (Hugging Face: `MatrAIx2026/MatrAIx_Persona_1M_Public_Release`).
- **Задачи (tasks)**: определены контрактами в `application/task-spec/`,
  запускаются через раннер "Matraix Playground" / Harbor runtime.
- **Телеметрия и верификация**: общая система логирования + верификаторы,
  привязанные к задачам, связывают отдельные ответы/траектории агентов с
  выводами на уровне подгрупп и популяции.

## Структура репозитория
```
persona/         Схема, датасеты, пайплайны synthesis/curation/validation
application/     tasks/ (survey/chat/web/os-app), task-spec/, playground/ (UI), scripts/
environment/     runtime, персона-агенты, docker-окружения задач, adapters
packages/        playground, rewardkit, harbor-langsmith
apps/viewer/     фронтенд для `harbor view`
configs/jobs/    YAML job-рецепты
docs/            Handbook (docs/README.md — точка входа)
src/matraix/     Python-пакет, CLI entrypoint
tests/           тесты
jobs/            локальные результаты запусков (gitignored)
```

## Технологии
- Python 3.12, менеджер пакетов **uv**.
- CLI: `matraix` (свой) + `harbor`/`hr`/`hb` (runtime под капотом).
- Backend: FastAPI + uvicorn (Playground API), pydantic, litellm (мультипровайдерный доступ к LLM), claude-agent-sdk, supabase.
- Frontend Playground: Node.js 20+ (npm ci / npm run dev, порт 5173).
- Docker нужен для задач Web и OS-app (GUI-агенты, компьютерное управление).
- Датасеты через `datasets`/`huggingface-hub`.

## Как запускается (кратко)
```bash
uv venv --python 3.12
uv pip install -e .
uv run matraix run -c configs/jobs/<recipe>.yaml
uv run matraix results <job>
```
Smoke-тесты без API-ключа:
- без Docker: `uv run matraix smoke application/tasks/example-survey_product-feedback`
- с Docker: `uv run matraix run -c configs/jobs/example-job-recipe/harbor-smoke-local.yaml`

API-ключи моделей задаются через `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` и т.д.
(см. `docs/environment/agents.md`).

Разработка новой задачи: копируется `application/tasks/example-*`, правится
`task.toml`/`instruction.md`/`input/`/verifier, задача регистрируется для
Playground.

## Важные ссылки/файлы для ориентации
- `README.md` — общий обзор, установка, quickstart.
- `docs/README.md` — Handbook, три "столпа": Persona / Application / Environment.
- `application/task-spec/README.md` — контракты задач.
- `pyproject.toml` — зависимости и точки входа CLI.
- `CITATION.cff` — авторы (Li, Xiaomin и др.), arXiv 2608.04205.

## Локальные доработки в этом форке (СНГ/Казахстан)

- `uv run matraix survey-from-md <source.md> --out application/tasks/<slug>` —
  генерирует полноценный survey-таск (task.toml, questionnaire.yaml,
  persona_strategy.json, verifier, oracle-решение) из простого Markdown-файла
  с YAML front matter и заголовками `## <вопрос> [<тип>]`. Контракт формата и
  парсер — `src/matraix/survey_md.py`; CLI-обёртка —
  `application/scripts/build_task_from_md.py`. Документация: раздел
  «Быстрый способ: из Markdown» в `docs/application/task-guide.md`.
- Референсная русскоязычная задача: `application/tasks/example-survey-ru_kaspi-app-feedback/`
  (сгенерирована из `examples/surveys/kaspi-app-feedback.ru.md` — опрос про
  Kaspi.kz для аудитории Казахстана), зарегистрирована в Playground.
- Локализация персон под Казахстан/СНГ: `persona/scripts/generate_kz_cohort.py`
  генерирует поверх существующих (валидных по схеме) персон дополнительный
  слой `kz_*`-полей (регион РК, этничность, язык дома, религия, доход в
  тенге, занятость, привычки Kaspi.kz, мессенджер) — без изменения
  глобальной схемы `dimensions.json`/DAG (это осознанно; см. обоснование и
  план полноценного расширения схемы в `docs/persona/localization-kz.md`).
  Готовый сэмпл (40 персон): `persona/datasets/matraix-persona-kz-dev-sample/`.
  `kz_*`-поля автоматически попадают в промпт агента (раздел "Other
  attributes") и работают с `matraix results --group-by kz_region`.
- Русский язык: интерфейс Playground (`application/playground/frontend/src/i18n/messages/ru.json`,
  включается автоматически для браузеров на русском/казахском/узбекском/кыргызском/таджикском),
  подписи всех 1290 признаков персон (`persona/schema/labels/sources/ru/`),
  README на русском (`docs/i18n/README.ru.md`). Переводы машинные, помечены
  `machine-assisted` — нужна вычитка носителем.
- KZ-персоны v2: признаки согласованы между собой (возраст → занятость,
  этничность → язык и религия, соцстатус → доход в тенге), противоречащие
  «западные» поля удаляются.
- Стратегия на 90 дней (один сегмент, консьерж-пилоты, проверка точности на
  реальном опросе до продаж) — `docs/business/strategy-ru.md`.
- Инвестиционная сводка (проблема, рынки, конкуренты, демо-сценарии,
  бизнес-модель, roadmap, риски) — `docs/business/investor-brief.md`.
- Полный план доработок (локализация персон под КЗ/СНГ, MD-опросы,
  инвесторская упаковка) — `PROMPT_FOR_ADVANCED_MODEL.md`.

## На что обратить внимание при работе с кодом
- Это research-инфраструктура с многослойной архитектурой (persona schema →
  task contracts → runtime/agents → telemetry/reporting), не типичный
  веб-проект — изменения часто затрагивают несколько слоёв сразу.
- In-repo сэмпл персон (`matraix-persona-dev-sample`, ~200) — только для smoke-
  тестов, не для реальных прогонов (нужен полный Persona 1M с Hugging Face).
- Windows поддерживается только через WSL2 (таск-верификаторы требуют bash).
