# TenderOptima

TenderOptima is a B2B procurement assistant (RU market). A buyer creates a request, the parser finds suppliers through Yandex Search and scrapes their contacts, the platform mails an RFQ from the buyer's mailbox, polls IMAP for answers, and an LLM compares each commercial offer (KP) against the technical specification (TZ). A second module drafts a TZ from scratch. Subscriptions (module 1: supplier search and mailing, module 2: TZ/KP analysis, bundle) are paid through bePaid.

## Models per kind of work

- Plans, design, reviews and discussion with the owner: Opus (the main session; pick it with `/model`).
- Code changes from an approved plan: Sonnet. Spawn implementation subagents with `model: "sonnet"`.
- File and code search (codegraph queries, grep sweeps, Explore agents): Haiku. Spawn them with `model: "haiku"`.

## Navigating the code (token economy)

- A codegraph index lives in `.codegraph/` (gitignored), served as the MCP server `codegraph` (`.mcp.json`, enabled in `.claude/settings.json`). Tool-by-question guide: `.claude/rules/codegraph.md`. For "how does X work / what touches Y" questions, query it before opening files: `codegraph_context` first for the area, then `codegraph_callers` / `codegraph_callees` / `codegraph_impact` for the blast radius, `codegraph_search` for a symbol by name. CLI equivalents: `codegraph context "<task>"`, `codegraph query "<symbol>"`.
- Refresh it after big changes with `codegraph sync .` (only changed files). Full rebuild: `codegraph index .`.
- For one literal lookup (a string, a log message, one symbol), use grep. That costs less than a graph query.

## Layout

```
services/backend/   FastAPI + Celery + SQLAlchemy (async, asyncpg) + Alembic, Python 3.12, uv. Importable as package `backend.*` (pytest pythonpath = "..")
  main.py                app factory, routers mounted under /api
  api/<domain>/          router.py + schemas.py per domain: auth, user_requests (requests), suppliers, responses (inbox threads), response_analysis, tz_analysis, tz_creation, billing, subscriptions, mail_accounts, email_templates, supplier_bookmarks, supplier_preferences, blacklist_domains, search_history, consultations, cooperation, feedback, news, admin
  api/deps.py            get_session, get_current_user, get_request_or_404
  api/subscriptions/     enforcement.py (ensure_* guards for routes, worker_can_* for tasks), helpers.py (subscription_to_response)
  db/dao/                DAO layer (BaseDAO[T] classmethods -> RequestDAO, SupplierDAO, EmailMessageDAO, TZAnalysisDAO, ...). DB access goes through DAOs
  db/models/             ORM models (Base). Core: User, Request, RequestSupplier, Supplier, EmailMessage, MailAccount, TZAnalysis, TZAnalysisSupplier, TZCreation, Subscription
  services/db_service.py DatabaseSessionManager: session() context manager rolls back on exceptions
  services/analysis/     tz.py (TZ/KP analysis pipeline), tz_creation*.py, email*.py (letter analysis, attachments), docx_export.py
  services/kp_compare/   KP vs TZ comparison pipeline: segments, align, verdicts, second_look, calls (LLM)
  services/tz_structure/ Word TZ outline extraction (docx_reader, numbering, outline, tables). CLI: python -m backend.services.tz_structure
  services/extraction/   document text extraction (pdf/docx/xlsx/OCR) per file type
  services/llm/          LLMClient (OpenAI SDK), prompts/
  services/billing/      bepaid client, payment activation, invoice/act docs, billing profile extraction
  services/correspondence.py, mail_account_*.py   inbox feed, SMTP/IMAP account checks
  celery_app/            celery_config.py (app, beat), context/ (WorkerContext: db manager per worker), utils.py (@async_task, get_db_manager)
  celery_app/tasks/      email_tasks (mail.send RFQ, mail.reply, mail.send_custom, mail.forward, mail.poll IMAP), analysis_tasks, tz_creation_tasks, parser_tasks, billing_tasks, consultation_tasks, security_tasks, retention_tasks, admin_cooperation_tasks
  utils/                 mixed helpers and domain logic: email_* (content, matching, threading headers), user_email_credentials (SMTP/IMAP creds + smtp_connection), price_units / price_reconcile, requirements_struct, subscription_* (catalog, usage, carryover), secret_encryption, upload_validation
  enums.py               all status enums (RequestStatus, RequestSupplierStatus, TZAnalysisRunStatus, ...)
  migration/             Alembic (alembic.ini in services/backend). One SQL statement per op.execute (asyncpg rejects multi-statement)
  scripts/               initial_data (run by the migrate container), seed_subscriptions, basic_email_templates, backfills
  tests/                 pytest: billing/, kp_compare/, tz_structure/, test_*.py; fixtures/
services/parser/    standalone FastAPI on :8010, POST /search: Yandex Search API (yandex_parser, search_manager) -> contact scraping (site_contact_scrapper) -> orchestrator.main_search. Flat modules, no `parser.` prefix, no imports from backend
services/frontend/  Nuxt 4 (SSR) + Vue 3 + @nuxt/ui v4 + Tailwind 4
  app/pages/             index (landing), requests/ (list, [id], [id]/responses inbox), tz-analysis/, tz-creation/, subscription/, profile, admin, legal/
  app/components/        flat feature components + home/, inbox/, landing/, onboarding/, requests/, subscription/, tz-analysis/, tz-creation/
  app/composables/       useApi (axios wrapper: get/post/put/del), useAuth, useCurrentUser, useRequestDetail, useRunStatusPolling, useSearchPolling, useTzAnalysisFiles, useFormatDate
  app/plugins/axios.ts   $axios instance (baseURL /api, auth header)
  app/constants/translations.ts   UI strings (Russian); add new strings here, not inline
  server/routes/api/[...path].ts  Nitro proxy /api/* -> backend (NUXT_BACKEND_INTERNAL_URL)
  shared/types/          api.ts (hand-written mirror of backend schemas), enums.ts, ui.ts (status label/color helpers)
  shared/utils/          requirementsStruct.ts (requirement tree ops, mirrors backend utils/requirements_struct.py), tzRequirementDisplay, emailThread
  shared/constants/      pricing.ts (plan prices, mirrors backend utils/subscription_catalog.py), landing.ts
  design-system/tenderoptima/MASTER.md   design tokens and rules
  tests/*.test.ts        node:test unit tests of shared/utils
```

Core abstractions: `DatabaseSessionManager`, `Config` / `get_config()` in `core/config.py`, `BaseDAO`, `RequestSupplier` (the request x supplier pair every letter hangs on), `EmailMessageDAO`, `WorkerContext`, `LLMClient`, `useApi`.

## Commands

```bash
docker compose up -d --build                # redis, migrate (alembic upgrade + initial_data), backend :8000, parser :8010, worker, beat, frontend :3000. Postgres is remote (not in compose)
cd services/backend && uv run uvicorn backend.main:app --reload --port 8000
cd services/backend && uv run alembic -c alembic.ini upgrade head
cd services/backend && uv run alembic -c alembic.ini revision -m "msg"
cd services/backend && uv run ruff check --fix . && uv run ruff format .
cd services/backend && uv run pytest -q     # 11 modules need full settings env to import; the rest runs without Docker
cd services/parser && uv run uvicorn main:app --reload --port 8010
cd services/parser && uv run ruff check --fix . && uv run ruff format .
cd services/frontend && npm run dev
cd services/frontend && npx eslint .        # what CI runs
cd services/frontend && node --import ./tests/register-alias.mjs --test tests/*.test.ts   # shared/utils unit tests
```

## Rules

- Branches: never commit or push to `main` directly. CI (`.github/workflows/ci.yml`) runs ruff (backend, parser) and ESLint (frontend) on PRs; a push to `main` builds the site on GitHub and deploys over SSH (`git pull` + `docker compose up -d --build`). Every commit to main ships. Work in `feat/*` / `fix/*` branches, open a PR to `main`; only the owner merges.
- Commits only when the user asks. Style: conventional commits with a scope, e.g. `fix(inbox): ...`, `feat(parser): ...`.
- Never commit or look into `.env*` files without user permission.
- Python: uv only (no pip). Ruff owns style (line-length 79, double quotes): run `ruff check --fix` and `ruff format`, never fix style by hand.
- Logging: loguru, a short message plus keyword arguments: `logger.info("Search complete", found_domains=len(results))`. No `{}` formatting in the message.
- Backend layers: routers -> services -> DAO. Celery tasks and services do not import from `backend.api.*` (the existing `worker_can_*` import in email_tasks is debt, see the unslop plan).
- Sessions: `DatabaseSessionManager.session()` already rolls back on error. Do not add try/except + log + re-raise around DAO calls.
- Ownership checks: load user-owned rows through one `get_*_or_404` helper per entity (`get_request_or_404` in `api/deps.py`, `_get_owned_analysis` in tz_analysis); do not inline `if not row: raise HTTPException(404)` again.
- Outgoing mail: build attachments with RFC 2231 filenames (`add_header("Content-Disposition", "attachment", filename=("utf-8", "", name))`); an f-string filename breaks Cyrillic names.
- Requirement trees and plan prices exist in both Python and TypeScript. Until they are unified, a change to one side must be mirrored in the other (`utils/requirements_struct.py` <-> `shared/utils/requirementsStruct.ts`, `utils/subscription_catalog.py` <-> `shared/constants/pricing.ts`).
- A backend schema change needs the matching edit in `services/frontend/shared/types/api.ts` (hand-written).
- Frontend API calls go only through `useApi()`. No direct `$axios` / `$fetch` in components.
- Status labels and badge colors live in `shared/types/ui.ts` (`get*StatusLabel` / `get*StatusColor`); do not define another `statusDotClass` in a page.
- UI: @nuxt/ui v4 components and semantic colors (`text-default`, `bg-elevated`), icons `i-lucide-*`. Read `services/frontend/design-system/tenderoptima/MASTER.md` before UI work. User-facing strings go into `app/constants/translations.ts`.
- Shell: the dev machine is Windows with Git Bash; prod is Linux. Use POSIX syntax.
- Tone in replies: concise, technical, no emojis, no filler.
- Architecture cleanup follows `.claude/skills/unslop-architecture/SKILL.md`; the current plan is `docs/plans/2026-11-28-unslop-architecture.md`.
