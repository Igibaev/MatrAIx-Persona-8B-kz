<div align="center">
  <h1>MatrAIx</h1>
  <p><strong>Сначала симуляция — потом реальность.</strong></p>
  <p>
    Тестирование продуктов, опросов и чат-ботов на тысячах симулированных
    пользователей — до того, как вы потратите деньги на реальных.
  </p>
  <p>
    <a href="../../README.md">English</a> |
    <strong>Русский</strong> |
    <a href="README.zh-CN.md">简体中文</a> |
    <a href="README.zh-TW.md">繁體中文</a> |
    <a href="README.ko.md">한국어</a> |
    <a href="README.ja.md">日本語</a> |
    <a href="README.es.md">Español</a> |
    <a href="README.pt-BR.md">Português</a>
  </p>
  <p>
    <a href="https://matraix.ai/"><img alt="Сайт" src="https://img.shields.io/badge/Website-matraix.ai-4f7cff?style=for-the-badge"></a>
    <a href="https://discord.gg/knVyQQnRFa"><img alt="Discord" src="https://img.shields.io/badge/Discord-join%20MatrAIx-5865F2?style=for-the-badge&logo=discord&logoColor=white"></a>
    <a href="../README.md"><img alt="Документация" src="https://img.shields.io/badge/Docs-Handbook-5b5b5b?style=for-the-badge"></a>
    <a href="https://huggingface.co/datasets/MatrAIx2026/MatrAIx_Persona_1M_Public_Release"><img alt="Hugging Face" src="https://img.shields.io/badge/Hugging%20Face-Persona%201M-ffcc4d?style=for-the-badge"></a>
    <a href="../../LICENSE"><img alt="Лицензия" src="https://img.shields.io/badge/License-MIT-c33b32?style=for-the-badge"></a>
  </p>
</div>

<div align="center">
  <a href="https://www.youtube.com/watch?v=cNFkz9Wo1y4&t=15s">
    <img src="https://img.youtube.com/vi/cNFkz9Wo1y4/maxresdefault.jpg" alt="Демо MatrAIx на YouTube" width="900">
  </a>
</div>

---

## За 30 секунд: что это и кому

**Проблема.** Чтобы узнать, как люди отреагируют на новый экран, тариф,
опрос или чат-бота, обычно нужна фокус-группа или полевое исследование:
в Алматы и Астане это $2 000–5 000 и 1–3 недели. Для узких сегментов
(«пенсионеры из области, которые платят через Kaspi») — ещё дороже и дольше.

**Что делает MatrAIx.** Берёт выборку «персон» — синтетических людей с
возрастом, регионом, языком, доходом, характером, цифровыми привычками —
и прогоняет каждую как ИИ-агента через ваш опрос, чат-бот, сайт или
приложение. На выходе — ответы и поведение с разбивкой по сегментам:
по регионам, возрасту, языку и т. д.

**Кому полезно:**

| Кто вы | Что можно проверить |
|---|---|
| Продакт-менеджер | Какие формулировки/экраны непонятны каким сегментам — до релиза |
| Исследователь / агентство | Отладить анкету и гипотезы до дорогого полевого этапа |
| Команда чат-бота / LLM | Где бот ломается на разных пользователях, в т. ч. на смеси русского и казахского |

**Чем MatrAIx не является.** Это **не замена** реальным людям. Симуляция
хороша для быстрых черновых выводов, поиска слабых мест и отбора гипотез.
Решения с высокой ценой ошибки проверяйте на реальной выборке — MatrAIx
делает этот этап дешевле, потому что до него доходят уже отобранные варианты.

## Что добавлено в этой версии для Казахстана и СНГ

| Возможность | Как пользоваться |
|---|---|
| **Интерфейс Playground на русском** | Открывается на русском автоматически, если браузер на русском или казахском. Переключатель языка — в правом верхнем углу |
| **Признаки персон на русском** | Все 1 290 признаков (возраст, регион, привычки…) и их значения подписаны по-русски в фильтрах и карточках |
| **Опрос из обычного текстового файла** | Пишете вопросы в Markdown → одна команда → готовая задача. Пример: [`examples/surveys/kaspi-app-feedback.ru.md`](../../examples/surveys/kaspi-app-feedback.ru.md) |
| **Персоны Казахстана** | Выборка из 40 персон с регионом РК, этничностью, языком дома, доходом в тенге, привычками Kaspi.kz — [`persona/datasets/matraix-persona-kz-dev-sample`](../../persona/datasets/matraix-persona-kz-dev-sample) |

Ограничения честно: переводы интерфейса и признаков сделаны с помощью
машинного перевода и ещё не вычитаны носителем; казахстанский слой персон —
первая версия с приблизительными весами (подробности —
[`docs/persona/localization-kz.md`](../persona/localization-kz.md)).

## Быстрый старт: свой опрос за 10 минут

Нужны: [Docker](https://docs.docker.com/get-docker/),
[uv](https://docs.astral.sh/uv/) с Python 3.12, Node.js 20+ (только для
визуального интерфейса) и API-ключ модели для настоящих запусков.

> **Windows**: всё запускайте внутри
> [WSL2](https://learn.microsoft.com/windows/wsl/install) — в PowerShell
> выполните `wsl --install`, клонируйте репозиторий **внутрь файловой
> системы WSL** (например, `~/MatrAIx`, а не `/mnt/c/…`) и включите
> *WSL integration* в Docker Desktop → Settings → Resources. Обычный
> PowerShell/cmd не поддерживается.

**1. Установка**

```bash
git clone <repo-url> && cd MatrAIx
uv venv --python 3.12
uv pip install -e .
uv pip install pytest pytest-asyncio httpx
uv pip install -e packages/playground
uv pip install -e packages/harbor-langsmith
uv pip install -e packages/rewardkit
```

**2. Проверка, что всё работает** (ключ не нужен, занимает секунды):

```bash
uv run matraix smoke application/tasks/example-survey_product-feedback
# ожидаемый вывод: Smoke: ok
```

**3. Свой опрос из Markdown.** Скопируйте пример и замените вопросы на свои:

```bash
cp examples/surveys/kaspi-app-feedback.ru.md my-survey.md
# отредактируйте my-survey.md: вопрос — это заголовок «## Вопрос N [тип]»,
# типы: single_choice, multi_choice, open (и другие, см. task-guide.md)
uv run matraix survey-from-md my-survey.md --out application/tasks/my-survey
uv run matraix smoke application/tasks/my-survey
```

Чтобы опрос сразу шёл на казахстанских персонах, укажите в шапке файла
`audience: {country: [KZ], sampleSize: 30}` — в Playground при выборе задачи
автоматически подставится датасет `matraix-persona-kz-dev-sample`.

**4. Настоящий запуск на персонах** — укажите ключ модели:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."   # модели anthropic/claude-*
# export OPENAI_API_KEY="sk-..."        # модели openai/gpt-*
```

Дальше — удобнее через визуальный интерфейс (шаг 5) или командой из
[docs/quickstart.md](../quickstart.md). Сводка результатов с разбивкой по
регионам Казахстана:

```bash
uv run matraix results <прогон> --group-by kz_region
```

**5. Визуальный интерфейс Playground** (два терминала):

```bash
# Терминал A — сервер
VENV=.venv bash application/playground/backend/run_dev.sh

# Терминал B — интерфейс
cd application/playground/frontend && npm ci && npm run dev
```

Откройте **http://localhost:5173** → выберите когорту персон → выберите
задачу (опрос, чат, веб, приложение) → зафиксируйте конвейер → запустите
оценку.

### Полная база персон (рекомендуется)

Встроенная выборка `matraix-persona-dev-sample` (~200 персон) — только для
проверок. Для настоящих когорт скачайте публичный миллион:

```bash
huggingface-cli download MatrAIx2026/MatrAIx_Persona_1M_Public_Release \
  --repo-type dataset \
  --local-dir persona/datasets/matraix-persona-1m/release
```

В Playground: датасет **`matraix-persona-1m`**. В CLI:
`--dataset persona/datasets/matraix-persona-1m`.

## Четыре типа задач

| Тип | Что проверяется | Эталонная задача | Нужен Docker |
|---|---|---|---|
| Опрос | Ответы на анкету | `application/tasks/example-survey-ru_kaspi-app-feedback` | Нет |
| Чат | Диалог с вашим чат-ботом | `application/tasks/example-chat-api_support_chatbot` | Нет |
| Веб | Поведение на сайте (клики, выбор) | `application/tasks/example-web-playwright_quote-choice` | Да |
| Приложение | Работа в десктопном/мобильном приложении | `application/tasks/example-computer-use-linux_note-to-csv` | Да |

Проверка Веб и Приложений без ключа:
`uv run matraix run -c configs/jobs/example-job-recipe/harbor-smoke-local.yaml`.

Как сделать свою задачу любого типа — [task-guide.md](../application/task-guide.md).

## Как это устроено (для технических специалистов)

- **Схема персон** — 1 290 категориальных признаков: происхождение,
  психология, способности, поведение. Персоны генерируются с учётом
  зависимостей между признаками и сверяются с реальными данными;
  публичный набор — **1 млн персон** на
  [Hugging Face](https://huggingface.co/datasets/MatrAIx2026/MatrAIx_Persona_1M_Public_Release).
- **Задачи** описываются контрактами (`application/task-spec/`) и
  запускаются в среде выполнения Harbor.
- **Проверка и отчёты**: у каждой задачи своя автоматическая проверка;
  общая телеметрия связывает ответы отдельных персон с выводами по
  подгруппам и всей выборке.

<p align="center">
  <img src="../assets/matraix-architecture.png" alt="Архитектура MatrAIx" width="900">
</p>

```text
MatrAIx/
├── persona/        Схема признаков, датасеты персон, пайплайны генерации и проверки
├── application/    Задачи (опросы, чат, веб, приложения), контракты, Playground
├── environment/    Среда выполнения, агенты-персоны, Docker-окружения
├── packages/       playground · rewardkit · harbor-langsmith
├── configs/jobs/   Готовые рецепты запусков
├── docs/           Документация (Handbook)
├── examples/       Примеры, в т. ч. опросы на русском
└── src/matraix/    Python-пакет и команда matraix
```

Документация: **[MatrAIx Handbook](../README.md)** (на английском) ·
бизнес-стратегия для КЗ/СНГ: [`docs/business/strategy-ru.md`](../business/strategy-ru.md).

## Научная основа и цитирование

Технический отчёт: [MatrAIx: Simulating the World with 8.3 Billion Persona
Agents](https://arxiv.org/abs/2608.04205) (arXiv:2608.04205). Если вы
используете MatrAIx, датасет Persona 1M или результаты из репозитория,
пожалуйста, цитируйте:

```bibtex
@article{li2026matraix,
  title         = {MatrAIx: Simulating the World with 8.3 Billion Persona Agents},
  author        = {Li, Xiaomin and Hao, Yuexing and Hou, Jianheng and Huang, Jintao
                   and Wen, Qianfeng and Huang, Shirley and Liu, Yifan and Liu, Xiaoyi
                   and Fan, Yilan and Wang, Yijun and others},
  year          = {2026},
  eprint        = {2608.04205},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  url           = {https://arxiv.org/abs/2608.04205}
}
```

## Лицензия

MIT — см. [LICENSE](../../LICENSE).
