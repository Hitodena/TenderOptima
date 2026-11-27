# Unslop: план снижения сложности TenderOptima

Дата: 2026-11-28. Метод: `.claude/skills/unslop-architecture/SKILL.md`. Только план, код не менялся.

## Карта

- **backend** (~59k строк Python): `api/<domain>/router.py` → `services/*` → `db/dao/*` (BaseDAO[T]) → `db/models`. Celery-задачи в `celery_app/tasks/*` ходят в те же DAO через `WorkerContext`. `utils/` (38 файлов) смешивает настоящие утилиты с доменной логикой: почта, цены, требования ТЗ, подписки.
- **parser** (1.6k строк): изолированный FastAPI `/search`, с backend связан только HTTP-контрактом (`schemas/parser.py`).
- **frontend** (~41k строк): страницы-монолиты (`requests/[id]/responses/index.vue` 2723 строки, `tz-analysis/[id].vue` 2842) над `useApi` и ручными типами `shared/types/api.ts`.
- **Горячие точки** (последние 200 коммитов): `shared/types/api.ts` 51 правка, `responses/index.vue` 44, `translations.ts` 37, `tz-analysis/[id].vue` 35, `api/responses/router.py` 18, `email_tasks.py` 15, `email_message_dao.py` 15. Почти каждая фича правит одновременно Pydantic-схему и `api.ts`: это change amplification.
- **Тесты**: backend 530 passed, 24 skipped, **11 модулей не собираются** без полного env (`Config` валидирует 16 переменных при импорте). Frontend `node --test`: 99/99.

## Находки (по приоритету)

### P1. Утечка информации (одно знание в нескольких местах)

1. `services/frontend/shared/types/api.ts` (1344 строки, ручной) — **Information leakage** — каждая схема ответа описана дважды, в Pydantic и в TS; это самый часто правящийся файл репозитория — **генерировать из OpenAPI** (`openapi-typescript`, dev-зависимость), оставив ручными только алиасы.
2. `backend/utils/requirements_struct.py` ↔ `frontend/shared/utils/requirementsStruct.ts` — **Information leakage** — normalize / merge / canonicalize / enrichRefs / resolveLetterTzFields реализованы дважды. Фронт заново нормализует иерархию, которую бэкенд уже нормализовал (`requirementsStruct.ts:206,471,501,509,603,664,1103`) — **бэкенд отдаёт каноническую иерархию с готовыми ref**; на фронте остаются только операции редактора (rows ↔ tree, reorder, renumber, toggle).
3. `backend/utils/subscription_catalog.py:40-81` ↔ `frontend/shared/constants/pricing.ts:72+` — **Information leakage** — цены тарифов (65/160/250/400…) захардкожены в двух языках — **отдавать цены из `GET /subscriptions/plans`**; во фронте оставить только маркетинговые тексты и матрицу фич.
4. Отправка почты — **Repetition + Information leakage** — сборка MIME и SMTP-отправка скопированы:
   - `celery_app/tasks/email_tasks.py:94` (`_build_rfq_mime`), `:350` (`send_reply`), `:480` (`send_custom_email`), `:617` (`send_forward`) — четыре копии цикла по вложениям;
   - `consultation_tasks.py:32` (`_send`), `security_tasks.py:23` (`_send_alert`), `billing_tasks.py:30` (`_send_mime`), `admin_cooperation_tasks.py` — отдельные мини-отправители.
   - **Копии уже разошлись**: `send_forward` кодирует имя вложения по RFC 2231, а `send_reply`, `send_custom_email` и `_build_rfq_mime` подставляют `filename="{...}"` f-строкой. Кириллические имена и кавычки в них ломаются (**латентный баг**).
   - Ход: один модуль `services/mail/outgoing.py` с глубоким интерфейсом `build_message(body, *, html=None, attachments=(), headers={})` и `send(msg, recipient, creds)`; задачи только собирают данные.
5. `send_reply` (`email_tasks.py:298`) и `send_custom_email` (`:420`) — **Repetition** — ~110 строк почти дословно одинаковы (квота → creds → MIME → тред-заголовки → SMTP → запись EmailMessage → статус REPLIED); отличаются только темой и полем `subject` в ответе — **одна внутренняя `_send_thread_letter(rs_id, body, attachments, subject=None)`**, обе задачи остаются тонкими входами (имена задач Celery не меняются).

### P2. Pass-through слои и обёртки

6. `backend/db/dao/base_dao.py` (все 6 методов) — **try/except на каждом уровне** — каждый метод логирует, делает rollback и re-raise, хотя `DatabaseSessionManager.session()` (`services/db_service.py:61`) уже откатывает транзакцию при исключении. Плюс info-лог на каждый `get_by_id` — **убрать обёртки**; методы станут по 2–4 строки. Поведение исключений не меняется.
7. `backend/api/subscriptions/usage.py` — **Pass-through module** — реэкспорт из `utils/subscription_usage`, импортёров нет — **удалить**.
8. `celery_app/tasks/email_tasks.py:323,450,586,693` (в четырёх задачах, внутри функций) импортирует `backend.api.subscriptions.enforcement.worker_can_send_emails` — **слой задач зависит от HTTP-слоя** — перенести `worker_can_*` и общую логику квот в `services/subscriptions.py`; `api/subscriptions/enforcement.py` оставляет только HTTP-обёртки `ensure_*` (они бросают HTTPException).
9. `frontend`: 5 мест ходят в `$axios` напрямую за blob (`AdminAnalysisDebugPanel.vue:420,493`, `InboxAttachmentThumb.vue:58`, `InboxFilePreviewModal.vue:86`, `ProfileBillingPanel.vue:31`), плюс 14 `URL.createObjectURL` с ручной загрузкой файлов — **добавить в `useApi` `getBlob()` / `download(url, filename)`**, заменить вызовы.

### P3. Повтор нетривиальной логики

10. `api/tz_analysis/router.py` — 35 ручных `raise HTTPException(404)`; хелпер `_get_owned_analysis` (`:214`) уже есть, но рядом его тело повторено инлайном (`:320`, `:390` и др.). Аналогично `_get_owned_session` в tz_creation (`:95`) и `_get_owned_incoming_message` в response_analysis (`:35`) — **использовать хелперы везде**. Отдельно: `update_fields(...)` после уже загруженной строки возвращает None → снова 404 (`:198`, `:377`, `:508`) — **определить ошибку вне существования**: если строка уже загружена и принадлежит пользователю, повторная 404 не нужна.
11. `frontend`: `statusDotClass` определён в трёх страницах (`requests/history.vue:355`, `requests/[id]/index.vue:1097`, `tz-analysis/history.vue:227`; дубль имени уже ронял сборку, коммит 27c367b), плюс локальные `statusColor` / `leadStatusColor` / `runStatusColor` / `comparisonStatus*` — **свести в `shared/types/ui.ts`**, где уже живут `get*StatusLabel/Color`.
12. `frontend`: `useRunStatusPolling` и `useSearchPolling` — два цикла опроса с разной семантикой остановки — **`useSearchPolling` строить поверх `useRunStatusPolling`** (через `keepPolling` и колбэки), тосты оставить в нём.
13. `parser`: нормализация домена в трёх местах (`orchestrator.normalize_domain:49`, `search_manager._clean_domain:51`, `search_manager._normalize_link:42`) — **одна функция**.

### P4. Смешение общего и частного, размещение кода

14. `backend/utils/` — **свалка**: доменная логика (почта ~1.1k строк в 7 файлах, цены `price_units` + `price_reconcile` ~1.5k, `requirements_struct` 1k, `subscription_*` 0.7k) рядом с настоящими утилитами (`short_id`, `amount_words`). Ход: доменные пакеты `services/mail/`, `services/pricing/`, `services/requirements/`, `services/subscriptions/`; в `utils/` остаются только безразличные к домену функции. Делать **после** P1–P3: переезд затрагивает импорты почти везде.
15. Страницы-монолиты `requests/[id]/responses/index.vue` (2723), `tz-analysis/[id].vue` (2842), `tz-creation/[id].vue` (1064), `admin/index.vue` (1014) — резать **по знанию**, не по длине: состояние и действия в composable (`useResponsesInbox`, `useTzAnalysisRun`), независимые блоки (сравнение, файлы, письма) в компоненты. Только после п.1 и п.2, иначе придётся переносить ручные типы и дубли нормализации.

### P5. Тестовая инфраструктура (предусловие)

16. 11 тестовых модулей падают при сборке: `Config` требует полный env при импорте. Без них нельзя безопасно трогать kp_compare, email analysis, tz pipeline и news — **`tests/conftest.py`, который до импорта `backend` подставляет фиктивные значения обязательных переменных** (через `os.environ.setdefault`; реальный `.env` не читается и не меняется).

## План (каждый шаг проверяется отдельно, отдельный PR)

| # | Шаг | Находки | Проверка | Риск |
|---|-----|---------|----------|------|
| 0 | conftest с тестовым env, все 33 модуля собираются | 16 | `uv run pytest -q`: 0 errors | низкий |
| 1 | Удалить `api/subscriptions/usage.py`; перенести `worker_can_*` в `services/subscriptions.py` | 7, 8 | pytest, ruff, grep `backend.api` в `celery_app/` и `services/` пусто | низкий |
| 2 | Снять try/except/log с `BaseDAO` | 6 | pytest; поведение исключений то же | низкий |
| 3 | `services/mail/outgoing.py`: одна сборка MIME (RFC 2231) + одна отправка; перевести все 8 отправителей | 4 | characterization-тесты: MIME для reply/custom/forward/RFQ с кириллическим вложением, заголовки In-Reply-To/References/List-Unsubscribe | средний (почта в проде) |
| 4 | `_send_thread_letter` вместо двух копий reply/custom | 5 | те же тесты + имена задач Celery не меняются | низкий после шага 3 |
| 5 | Хелперы владения в tz_analysis / tz_creation / response_analysis | 10 | pytest, ручная проверка 404 на чужой id | низкий |
| 6 | `useApi.getBlob/download`, убрать прямые `$axios` | 9 | eslint, ручная проверка скачивания счёта, превью вложений | низкий |
| 7 | Статус-хелперы в `ui.ts`, `useSearchPolling` поверх `useRunStatusPolling` | 11, 12 | eslint, node-тесты, ручной проход списков | низкий |
| 8 | Нормализация домена в parser | 13 | ruff + smoke `/search` | низкий |
| 9 | Генерация `api.ts` из OpenAPI (скрипт дампа схемы + `npm run gen:api`), ручные алиасы в `shared/types/index.ts` | 1 | eslint, `nuxi build` | средний: расхождения ручных типов всплывут разом |
| 10 | Цены тарифов из backend (`GET /subscriptions/plans`) | 3 | лендинг и страница подписки показывают те же цифры | низкий |
| 11 | Каноническая иерархия требований с бэкенда, удалить дубли normalize/enrich во фронте | 2 | node-тесты `requirementsStruct.test.ts` + golden-ответ API | средний: сначала design-it-twice |
| 12 | Доменные пакеты вместо `utils/` | 14 | ruff, pytest | средний: широкий diff импортов, механический |
| 13 | Нарезка страниц-монолитов | 15 | eslint, ручная проверка экранов | средний |

Шаги 0–8 независимы и дёшевы, их можно отдавать Sonnet-сабагентам по одному. Шаги 9–13 требуют решения владельца.

## Статус (2026-11-28)

Фаза 1 выполнена, слита в локальный `main` (не запушено). План: `docs/superpowers/plans/2026-11-28-unslop-phase1.md`.

- Сделано: шаги 0, 1, 2, 3, 4, 5, 6 и 7 (без polling). Итоговые места: квоты в `utils/subscription_usage.py`, сборка и отправка писем в `utils/email_outgoing.py` (`build_message`, `load_attachments`, `send_message`), `_send_thread_letter` в `email_tasks.py`, `useApi().getBlob/postBlob` + `app/utils/saveBlob.ts`, `badgeDotClass` в `shared/types/ui.ts`.
- Снято после разбора: объединение `useSearchPolling`/`useRunStatusPolling` (интерфейс стал бы сложнее, а не проще) и шаг 8 (три нормализатора домена делают разное; объединение меняет сопоставление контактов в коде без тестов).
- Дальше: шаги 9–13, после ответов на вопросы ниже.

## Вопросы владельцу

- Шаг 9 добавляет dev-зависимость `openapi-typescript`. Согласовать.
- Шаг 10: публичный endpoint тарифов или цены зашиваются в build-time JSON из backend?
- Шаг 11: можно ли менять формат ответа API с иерархией требований (фронт и бэк деплоятся вместе, так что окно несовместимости — один деплой)?
