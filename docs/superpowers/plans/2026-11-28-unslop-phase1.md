# Unslop phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the cheap, mechanical duplication found by the unslop audit (steps 0–7 of the architecture plan) without changing behaviour, except the fixed RFC 2231 attachment filenames.

**Architecture:** Each task lives in its own branch `refactor/unslop-<step>` cut from local `main`, is verified, then merged into local `main` with `--no-ff`. Shared knowledge moves to the module that already owns the topic (`utils/subscription_usage.py`, `utils/email_outgoing.py`, `useApi`, `shared/types/ui.ts`); no new layers.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy async, Celery, pytest, Ruff (backend); Nuxt 4, @nuxt/ui v4, ESLint, node:test (frontend).

**Spec:** `docs/superpowers/specs/2026-11-28-unslop-phase1-design.md` (findings: `docs/plans/2026-11-28-unslop-architecture.md`)

## Global Constraints

- Work locally; never `git push`. Merges into local `main` only, `git merge --no-ff`.
- No new dependencies. No renamed Celery task names (`mail.reply`, `mail.send_custom`, `mail.forward`, `mail.send`) or API routes.
- Behaviour unchanged except attachment filenames, which become RFC 2231 encoded: `add_header("Content-Disposition", "attachment", filename=("utf-8", "", name))`.
- Python: `uv` only; style by `uv run ruff check --fix .` and `uv run ruff format .` (line-length 79); loguru with kwargs.
- Commits: `refactor(<scope>): ...`, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Never read or change `.env*`.
- Backend gate before every merge (from `services/backend`): `uv run ruff check . && uv run ruff format --check . && uv run pytest -q` → 0 failed, 0 errors. Frontend gate (from `services/frontend`): `npx eslint .` → no errors, and `node --import ./tests/register-alias.mjs --test tests/*.test.ts` → all pass.
- Merge procedure at the end of each task: `git checkout main && git merge --no-ff refactor/unslop-<step> -m "Merge refactor/unslop-<step>"`; the next task branches from that `main`.

## Review Focus

- Attachment named `Счёт №5 "итог".pdf` → the receiver decodes exactly that name (Task 7 test).
- Reply in a thread with no earlier letters → threads onto the RFQ's Message-ID exactly as today, and an absent threading value means no header, never an empty one (Task 7 `test_none_header_is_skipped`, Task 8 `test_reply_without_thread_history`).
- Letter without attachments and without HTML → stays a single `text/plain` part, not an empty multipart (Task 7 test).
- Stored upload `<32 hex>_Смета.xlsx` → attached as `Смета.xlsx`; a path missing on disk → letter goes without it (Task 7 test).
- A DAO write fails and the caller keeps the session → the session was rolled back, the error re-raised (Task 3 test).

## Dropped from the architecture plan after a closer look

- Step 7, merging `useSearchPolling` into `useRunStatusPolling`: they differ in interval (5 s / 3 s), in-progress status (`searching` / `processing`), immediate first poll and the `finalizing` flag. A shared composable would need four more parameters: the interface grows instead of shrinking.
- Step 8, one domain normalizer in the parser: `normalize_domain` keeps path and case, `_clean_domain` returns a lowercase host, `_normalize_link` dedupes URLs. Merging them changes how contacts are matched to search results, in code without tests.

---

### Task 1: Test suite collects without a real env (step 0)

Branch: `refactor/unslop-0-test-env`

**Files:**
- Create: `services/backend/tests/conftest.py`

**Interfaces:**
- Produces: every test module imports `backend.*` with dummy settings; later tasks rely on `uv run pytest -q` showing 0 errors.

- [ ] **Step 1: Confirm the failure**

Run: `uv run pytest -q` → `11 errors during collection` (pydantic `ValidationError`).

- [ ] **Step 2: Write `tests/conftest.py`**

Module docstring: dummy settings so `Config` validates in tests; real `.env` is not read for these keys. At import time, `os.environ.setdefault` for each required `Config` field (`core/config.py:39-72`): `REDIS_HOST=localhost`, `REDIS_PORT=6379`, `REDIS_PASSWORD=test`, `POSTGRES_USER=test`, `POSTGRES_PASSWORD=test`, `POSTGRES_DB=test`, `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5432`, `LOG_LEVEL=INFO`, `APP_ENVIRONMENT=dev`, `SECRET_KEY=test-secret`, `ALGHORITM=HS256`, `PARSER_URL=http://localhost:8010/search`, `OPENAI_API_KEY=test`, `OPENAI_MODEL=test-model`, `OPENAI_BASE_URL=http://localhost:9/v1`. No `backend` import in this file before the `setdefault` calls.

- [ ] **Step 3: Verify**

Run: `uv run pytest -q` → `0 errors`; passed count ≥ 530 (the 11 modules now run). If a newly collected test fails, stop and report it: it is a pre-existing failure, not part of this task.

- [ ] **Step 4: Gate, commit, merge**

`git commit -m "test(backend): dummy settings so every test module collects"`, then the merge procedure.

---

### Task 2: Quota checks out of the API layer (step 1)

Branch: `refactor/unslop-1-subscriptions`

**Files:**
- Modify: `services/backend/utils/subscription_usage.py` (add functions, reuse in `pages_analysis_remaining_for_user`)
- Modify: `services/backend/api/subscriptions/enforcement.py` (import instead of define)
- Modify: `services/backend/celery_app/tasks/email_tasks.py:322,449,585,691` (drop the four in-function imports, one module-level import)
- Delete: `services/backend/api/subscriptions/usage.py` (no importers)

**Interfaces:**
- Produces (in `backend.utils.subscription_usage`):
  - `subscription_is_usable(subscription: Subscription) -> bool` (renamed from `_subscription_is_usable`; the copy in `enforcement.py:45` is deleted)
  - `subscription_limits(subscription: Subscription) -> tuple[int | None, int | None, int | None, int | None]` (moved `enforcement._resolved_limits`; `pages_analysis_remaining_for_user` uses it instead of its inline `resolve_subscription_limits` call)
  - `async outbound_email_remaining(session: AsyncSession, user: User) -> int | None` and `async worker_can_send_emails(session: AsyncSession, user: User, *, count: int = 1) -> bool`, moved verbatim from `enforcement.py:190-221`. Load the subscription with `select(Subscription).where(Subscription.user_id == user.id)` as `pages_analysis_remaining_for_user` does (avoids importing `backend.db.dao` into utils).
- Task 8 monkeypatches `backend.celery_app.tasks.email_tasks.worker_can_send_emails`, so it must be a module-level name there.

- [ ] **Step 1: Move the functions** as listed; `enforcement.py` imports `subscription_is_usable`, `subscription_limits`, `outbound_email_remaining` from `backend.utils.subscription_usage`.
- [ ] **Step 2: Delete `api/subscriptions/usage.py`.**
- [ ] **Step 3: Verify the layer rule**

Run: `grep -rn "backend.api" celery_app services utils --include=*.py` → no output. `grep -rn "_subscription_is_usable\|_resolved_limits" --include=*.py .` (excluding `.venv`) → no output.

- [ ] **Step 4: Gate, commit, merge**

`refactor(subscriptions): quota checks live in subscription_usage, not the API layer`.

---

### Task 3: BaseDAO without per-method log wrappers (step 2)

Branch: `refactor/unslop-2-base-dao`

**Files:**
- Modify: `services/backend/db/dao/base_dao.py`
- Test: `services/backend/tests/test_base_dao.py`

**Interfaces:**
- Public methods and signatures of `BaseDAO` unchanged: `get_by_id`, `create`, `get_all`, `get_page`, `update_fields`, `delete`.
- New module-level `@asynccontextmanager async def _rollback_on_error(session: AsyncSession, model: type[Base], action: str)`: on exception → `await session.rollback()`, `logger.exception("DAO operation failed", action=action, model=model.__name__)`, re-raise. Each method body runs inside it. Rollback is kept: a caller that catches the error and keeps using the session needs it.
- Removed: every `logger.debug` / `logger.info` per call. Kept: the comment about `session.get` + `refresh` in `update_fields` and its behaviour.

- [ ] **Step 1: Write the failing test**

```python
class Boom(Exception): ...

async def test_create_rolls_back_and_reraises():
    session = FakeSession(flush_error=Boom())   # AsyncMock-based: add, flush, refresh, commit, rollback
    with pytest.raises(Boom):
        await UserDAO.create(session, email="a@b.c")
    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()

async def test_update_fields_with_no_values_returns_row():
    session = FakeSession(get_result=sentinel_row)
    assert await UserDAO.update_fields(session, uuid4()) is sentinel_row

async def test_delete_missing_row_returns_false():
    session = FakeSession(get_result=None)
    assert await UserDAO.delete(session, uuid4()) is False
```

Use `pytest.mark.asyncio` the way existing async tests in `tests/` do.

- [ ] **Step 2: Run** `uv run pytest tests/test_base_dao.py -q` → the rollback test passes already (characterizes current behaviour); keep it green through the rewrite.
- [ ] **Step 3: Rewrite `base_dao.py`** as above; target ≲ 90 lines.
- [ ] **Step 4: Gate, commit, merge**

`refactor(dao): one rollback guard in BaseDAO instead of six log wrappers`.

---

### Task 4: Ownership and update helpers in the TZ routers (step 5)

Branch: `refactor/unslop-5-owned-helpers`

**Files:**
- Modify: `services/backend/api/tz_analysis/router.py`
- Modify: `services/backend/api/tz_creation/router.py`
- Test: `services/backend/tests/test_owned_helpers.py`

**Interfaces (private to each router):**
- tz_analysis: existing `_get_owned_analysis(session, analysis_id, user_id) -> TZAnalysis` replaces every inline `TZAnalysisDAO.get_by_id_and_user` + 404 (`:320, :390, :522, :595, :652, :705, :812, :861, :1045, :1153, :1289, :1330, :1381, :1430, :1481`).
- tz_analysis: `async _update_analysis(session, analysis_id: uuid.UUID, **values) -> TZAnalysis` — `TZAnalysisDAO.update_fields`, 404 `"Analysis not found"` on `None` (replaces `:190-202, :358-381, :492-512, :613-622, :676-685, :774-790, :842-854`).
- tz_analysis: `async _get_analysis_supplier(session, analysis_id, supplier_id) -> TZAnalysisSupplier` — `TZAnalysisSupplierDAO.get_by_id_and_analysis`, 404 `"Supplier not found"` (replaces `:1070-1077, :1124-1131, :1176-1184, :1239-1246` and the `get_by_id_and_analysis` lookups in `run_tz_supplier_kp_analysis`).
- tz_analysis: `async _update_supplier(session, supplier_id, **values) -> TZAnalysisSupplier` — 404 `"Supplier not found"` on `None` (replaces `:969-978, :1089-1098, :1137-1146`).
- tz_creation: `async _update_owned_session(session, session_id, **values) -> TZCreationSession` — `TZCreationSessionDAO.update_fields`, 404 `"TZ creation session not found"` (replaces `:329-338, :436-445, :638-647, :669-678, :694-703, :822-831`).
- `set_primary_kp` (`:721-730`) keeps its own DAO method; only its 404 stays inline.
- Status codes, `detail` strings and response bodies stay byte-identical.

- [ ] **Step 1: Write the tests**

```python
async def test_update_analysis_missing_row_is_404(monkeypatch):
    monkeypatch.setattr(router.TZAnalysisDAO, "update_fields", AsyncMock(return_value=None))
    with pytest.raises(HTTPException) as exc:
        await router._update_analysis(object(), uuid4(), status="active")
    assert exc.value.status_code == 404
    assert exc.value.detail == "Analysis not found"

async def test_get_analysis_supplier_missing_is_404(...):   # detail == "Supplier not found"
async def test_update_owned_session_missing_is_404(...):    # tz_creation, detail == "TZ creation session not found"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_owned_helpers.py -q` → FAIL (`_update_analysis` not defined).
- [ ] **Step 3: Add the helpers and replace the call sites** listed above.
- [ ] **Step 4: Verify**

`uv run pytest tests/test_owned_helpers.py -q` → PASS. `grep -c "HTTP_404_NOT_FOUND" api/tz_analysis/router.py` → drops from 35 to about 10 (the file-not-found, set_primary_kp and helper ones).

- [ ] **Step 5: Gate, commit, merge**

`refactor(tz-analysis,tz-creation): one helper per not-found case`.

---

### Task 5: Blob downloads through useApi (step 6)

Branch: `refactor/unslop-6-blob`

**Files:**
- Modify: `services/frontend/app/composables/useApi.ts`
- Create: `services/frontend/app/utils/saveBlob.ts` (auto-imported by Nuxt)
- Modify (replace direct `$axios` and hand-rolled anchors): `app/components/AdminAnalysisDebugPanel.vue:322,420,493`, `app/components/inbox/InboxAttachmentThumb.vue:36,58`, `app/components/inbox/InboxFilePreviewModal.vue:62,86`, `app/components/ProfileBillingPanel.vue:5,31-44`, `app/components/BillingInvoiceModal.vue:145-150`, `app/composables/useTzAnalysisFiles.ts:40,53,85`, `app/pages/requests/[id]/responses/index.vue:1314,2399-2411,2509,2626`, `app/pages/tz-analysis/[id].vue:873,2787-2798,2813`, `app/pages/tz-creation/[id].vue:530,996-1007`, `app/pages/admin/index.vue:793`.

**Interfaces:**
- `useApi()` also returns `getBlob(url: string, config?: AxiosRequestConfig): Promise<Blob>` and `postBlob(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<Blob>` (both `responseType: 'blob'` merged into `config`).
- `saveBlob(blob: Blob, filename: string): void` in `app/utils/saveBlob.ts`: object URL → hidden `<a download>` appended to `document.body` → click → remove → revoke. The pages' local `downloadBlob` functions are deleted; call `saveBlob(await getBlob(url), name)`.
- Kept as is: `useTzAnalysisFiles`' PDF-in-new-tab behaviour and MIME retyping (`saveBlobAsFile` stays private there, only the fetch moves to `getBlob`); preview/thumbnail code that keeps an object URL (thumb cache, preview modal, admin debug thumbs) uses `getBlob` and keeps its own `createObjectURL`.

- [ ] **Step 1: Add `getBlob`, `postBlob`, `saveBlob`.**
- [ ] **Step 2: Replace the call sites.**
- [ ] **Step 3: Verify**

`grep -rn '\$axios' app shared | grep -v "plugins/axios.ts\|composables/useApi.ts"` → no output. Frontend gate passes. Manual check (owner): download a billing PDF, export comparison XLSX, open an inbox attachment preview and thumbnail, export TZ docx/xlsx.

- [ ] **Step 4: Commit, merge**

`refactor(frontend): blob requests and file saving through useApi`.

---

### Task 6: Status dot helper (step 7, without the polling merge)

Branch: `refactor/unslop-7-status-helpers`

**Files:**
- Modify: `services/frontend/shared/types/ui.ts`
- Modify: `app/pages/requests/history.vue:355-364`, `app/pages/tz-analysis/history.vue:227-235`, `app/pages/requests/[id]/responses/index.vue:2461-2466`

**Interfaces:**
- `export function badgeDotClass(color: BadgeColor): string` in `ui.ts`: `success→'bg-success'`, `warning→'bg-warning'`, `error→'bg-error'`, `primary→'bg-primary'`, `info→'bg-info'`, anything else `'bg-dimmed'`.
- `requests/history.vue` and `tz-analysis/history.vue`: delete `statusDotClass`; templates call `badgeDotClass(getRequestStatusColor(s))` / `badgeDotClass(getTzRunStatusColor(s))`.
- `responses/index.vue`: delete `comparisonStatusColor`, use `getTzItemStatusColor` (identical mapping). `comparisonStatusLabel` stays: its copy differs from `TZ_ITEM_STATUS_LABEL`.
- `requests/[id]/index.vue:1097` `statusDotClass` stays: it maps supplier statuses to different colors than `SUPPLIER_STATUS_COLOR`.

- [ ] **Step 1: Add `badgeDotClass`, replace the three local functions.**
- [ ] **Step 2: Verify** frontend gate; `grep -rn "function statusDotClass" app` → only `requests/[id]/index.vue`.
- [ ] **Step 3: Commit, merge**

`refactor(frontend): shared badge dot class for status lists`.

---

### Task 7: One outgoing-mail builder with RFC 2231 filenames (step 3)

Branch: `refactor/unslop-3-mail-builder`

**Files:**
- Modify: `services/backend/utils/email_outgoing.py` (owns outgoing letters already: forward text, attachment records)
- Modify: `services/backend/celery_app/tasks/email_tasks.py` (`_build_rfq_mime:94`, `_prepare_attachments:237`, `_send_mime:267`, `send_reply`, `send_custom_email`, `send_forward`, `send_emails`)
- Modify: `services/backend/celery_app/tasks/admin_cooperation_tasks.py:16-19,103-142`, `billing_tasks.py:30-67,126-137`, `consultation_tasks.py:32-38`, `security_tasks.py:23-29`
- Test: `services/backend/tests/test_outgoing_message.py`

**Interfaces (in `backend.utils.email_outgoing`):**
- `load_attachments(paths: list[str] | None) -> list[dict]` — moved `_prepare_attachments` verbatim: dicts `{"filename", "data", "path"}`, 32-hex upload prefix stripped, missing/unreadable files skipped with a warning.
- `build_message(plain: str, *, html: str | None = None, attachments: Sequence[dict] = (), headers: Mapping[str, str | None] = {}) -> email.message.Message`:
  - body: `MIMEText(plain, "plain", "utf-8")`, or `multipart/alternative` [plain, html] when `html` is given;
  - with attachments: `multipart/mixed` [body, *attachments]; each part `MIMEBase("application", att.get("subtype", "octet-stream"))`, base64, `Content-Disposition` RFC 2231 as in Global Constraints;
  - headers set in the given order; a `None` value is skipped (no empty header).
- `send_message(msg: email.message.Message, recipient: str, creds: SmtpCredentials) -> None` — moved `_send_mime` (`encode_recipient_for_smtp` + `smtp_connection` + `sendmail`).
- `email_tasks` keeps `_build_rfq_mime` (footer and preference URLs are RFQ knowledge) but builds through `build_message(plain_with_footer, html=html_body, attachments=..., headers={"List-Unsubscribe": ..., "List-Unsubscribe-Post": ...})`. `send_emails` keeps its single SMTP connection for the batch.
- Billing passes `{"filename": path.with_suffix(".pdf").name, "data": path.read_bytes(), "subtype": "pdf"}`. Consultation and security build `build_message(body, headers={"From", "To", "Subject"})` and call `send_message` via `asyncio.to_thread`; their local `_send` / `_send_alert` are deleted.
- `admin_cooperation_tasks` imports `load_attachments`, `send_message` from `backend.utils.email_outgoing` (no more private imports from `email_tasks`).
- Header values (`From` as `f"{company} <{addr}>"`, subjects, Message-ID) are passed exactly as today.

- [ ] **Step 1: Write the tests**

```python
def test_plain_letter_is_single_part():
    msg = build_message("Текст", headers={"Subject": "Тема"})
    assert msg.get_content_type() == "text/plain"
    assert msg.get_payload(decode=True).decode() == "Текст"

def test_cyrillic_filename_roundtrips():
    name = 'Счёт №5 "итог".pdf'
    msg = build_message("x", attachments=[{"filename": name, "data": b"%PDF"}])
    parsed = email.message_from_string(msg.as_string())
    att = [p for p in parsed.walk() if p.get_filename()]
    assert [p.get_filename() for p in att] == [name]
    assert att[0].get_payload(decode=True) == b"%PDF"

def test_html_with_attachment_is_mixed_over_alternative():
    msg = build_message("p", html="<p>p</p>", attachments=[{"filename": "a.txt", "data": b"a"}])
    assert msg.get_content_type() == "multipart/mixed"
    assert msg.get_payload()[0].get_content_type() == "multipart/alternative"

def test_none_header_is_skipped():
    msg = build_message("x", headers={"In-Reply-To": None, "References": None, "Subject": "S"})
    assert "In-Reply-To" not in msg and "References" not in msg and msg["Subject"] == "S"

def test_load_attachments_strips_upload_prefix_and_skips_missing(tmp_path):
    f = tmp_path / ("a" * 32 + "_Смета.xlsx"); f.write_bytes(b"x")
    got = load_attachments([str(f), str(tmp_path / "missing.pdf")])
    assert [(a["filename"], a["data"]) for a in got] == [("Смета.xlsx", b"x")]

def test_subtype_is_used():
    msg = build_message("x", attachments=[{"filename": "d.pdf", "data": b"1", "subtype": "pdf"}])
    assert msg.get_payload()[1].get_content_type() == "application/pdf"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_outgoing_message.py -q` → FAIL (`build_message` not defined).
- [ ] **Step 3: Implement `load_attachments`, `build_message`, `send_message`.** Run the test → PASS.
- [ ] **Step 4: Move the eight senders onto them** as listed under Interfaces; delete `_prepare_attachments`, `_send_mime`, `_attach_pdf`, `_send`, `_send_alert` and the now-unused `MIMEBase` / `encoders` imports.
- [ ] **Step 5: Verify**

`grep -rn "filename=\"{" celery_app utils` → no output. `grep -rn "MIMEBase" celery_app` → no output. Backend gate passes.

- [ ] **Step 6: Commit, merge**

`fix(mail): one letter builder for every sender; RFC 2231 attachment names`.

---

### Task 8: One thread-letter path for reply and custom email (step 4)

Branch: `refactor/unslop-4-thread-letter`

**Files:**
- Modify: `services/backend/celery_app/tasks/email_tasks.py` (`send_reply:298`, `send_custom_email:416`)
- Test: `services/backend/tests/test_thread_letter.py`

**Interfaces:**
- Consumes: `build_message`, `load_attachments`, `send_message` (Task 7); module-level `worker_can_send_emails` (Task 2).
- `async _send_thread_letter(task, rs_id: str, body: str, attachment_paths: list[str] | None, *, label: str) -> dict` — the shared body of both tasks: load rs → recipient → quota → account/creds → thread → `resolve_reply_subject` → threading headers → `send_message` (retry via `task.retry` on `SMTPException | UnicodeEncodeError | ValueError`) → `EmailMessageDAO.create` → `_mark_rs_status(REPLIED)`. `label` ("reply" / "custom email") goes into log messages only. Returns `{"status": "sent", "rs_id", "message_id", "subject"}` or the existing error dicts (`rs_not_found`, `no_recipient`, `subscription_limit`, `exc.reason`).
- `send_reply` returns that dict without `"subject"` (as today); `send_custom_email` returns it whole. `send_custom_email` keeps its `subject` parameter, still unused: today the thread subject always wins (`resolve_reply_subject`); changing that is a behaviour change for the owner to decide.

- [ ] **Step 1: Write the characterization test (before touching the tasks)**

Fakes: `smtplib.SMTP` replaced by a recorder of `sendmail(from, to, msg_string)` (supports `ehlo`, `starttls`, `login`, `quit`); `get_db_manager` → object whose `session()` is an async context manager yielding `object()`; `RequestSupplierDAO.get_by_id` → rs stub (`id`, `tracking_id="TID-T1"`, `smtp_message_id="<m1@x>"`, `sent_to_email="s@x.ru"`, `supplier`, `request.user` with `company_name="ООО Тест"`, `mail_account_id`); `worker_can_send_emails` → `True`; `MailAccountDAO.get_by_id` → account stub with `id`; `resolve_smtp_credentials` → `SmtpCredentials("smtp.x", 587, "me@x.ru", "p")`; `EmailMessageDAO.get_thread_by_request_supplier_id` → `[]`; `EmailMessageDAO.create` and `_mark_rs_status` → recorders. Call through `send_reply.run.__wrapped__(FakeTask(), ...)` / `send_custom_email.run.__wrapped__(...)` with `asyncio.run`, or await it under `pytest.mark.asyncio`.

```python
async def test_reply_without_thread_history(...):
    result = await call(send_reply, str(rs.id), "Ответ", None)
    assert result["status"] == "sent" and "subject" not in result
    sent = parse(smtp.sent[0].msg)
    assert sent["To"] == "s@x.ru" and sent["In-Reply-To"] == "<m1@x>"   # thread empty → rs.smtp_message_id
    assert created["direction"] == EmailMessageDirection.OUTGOING
    assert marked == [RequestSupplierStatus.REPLIED]

async def test_custom_email_ignores_custom_subject(...):
    result = await call(send_custom_email, str(rs.id), "Моя тема", "Текст", None)
    assert result["subject"] == parse(smtp.sent[0].msg)["Subject"] != "Моя тема"

async def test_quota_exhausted_sends_nothing(...):   # worker_can_send_emails → False
    assert (await call(send_reply, ...))["reason"] == "subscription_limit"
    assert smtp.sent == []
```

Pin `In-Reply-To` / `References` to whatever `build_threading_headers([], "<m1@x>")` returns today: read it in `utils/email_utils.py:184` and assert that value, including "header absent" when it returns `None`.

- [ ] **Step 2: Run** `uv run pytest tests/test_thread_letter.py -q` → PASS on the current code (characterization).
- [ ] **Step 3: Extract `_send_thread_letter`**, reduce both tasks to calling it.
- [ ] **Step 4: Run** the test again → PASS; backend gate passes.
- [ ] **Step 5: Commit, merge**

`refactor(mail): reply and custom email share one thread-letter path`.

---

## After the last merge

- [ ] `codegraph sync .` from the repo root.
- [ ] Update `docs/plans/2026-11-28-unslop-architecture.md`: mark steps 0–7 done, steps 7 (polling) and 8 dropped with the reasons above.
- [ ] Report to the owner: merges on local `main` (not pushed), the manual checks from Task 5, and the open question on the unused custom subject.
