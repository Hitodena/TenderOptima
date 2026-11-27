# Unslop, phase 1 (steps 0–8): design

Approved by the owner on 2026-11-28. Source findings and step list: `docs/plans/2026-11-28-unslop-architecture.md`.

## Intent

The codebase has a lot of repeated, unoptimized code. A change has to be made in several places, and the copies already drift apart: outgoing mail encodes attachment filenames correctly in one task and breaks Cyrillic names in three others. Phase 1 removes the cheap, mechanical part of that duplication without changing behaviour.

## Goals

- Steps 0–8 of the plan: test env (0), the dead `api/subscriptions/usage.py` and `worker_can_*` moved out of the API layer (1), `BaseDAO` without try/except/log wrappers (2), one outgoing-mail module with RFC 2231 filenames (3), `_send_thread_letter` instead of two copies (4), ownership/404 helpers (5), `useApi.getBlob` (6), status helpers in `ui.ts` and `useSearchPolling` built on `useRunStatusPolling` (7), one domain normalizer in the parser (8).

Dropped while planning (2026-11-28, see the plan's "Dropped" section): the polling merge in step 7 and step 8 (parser domains). Neither makes an interface simpler, and step 8 would change contact matching in untested code.

## Non-goals

- Steps 9–13 (OpenAPI types, plan prices from the backend, a canonical requirement tree, `utils/` into domain packages, splitting page monoliths). These wait for the owner's answers to the questions in the plan.
- New dependencies, renames that add no clarity, new features.

## Anti-goals

- Any change in what users or suppliers see, except the fixed attachment filename encoding.
- Changed Celery task names or API routes.

## Constraints

- The prod server is down: work locally, no `push`. Every merge into `main` stays local.
- CLAUDE.md rules: uv, Ruff owns style, loguru kwargs, conventional commits with a scope.

## Approaches

1. **A branch per step, merged into local `main` with `--no-ff` after checks (picked).** Each step can be rolled back on its own, and the owner asked for work in branches.
2. One branch with all the steps: rejected. It is harder to roll back one step, and the owner asked for branches.
3. A PR per step on GitHub: rejected. The server is down, and a merge into `main` would trigger the deploy.

## Decided

- Order: 0, 1, 2, 5, 6, 7, 8, then mail 3 and 4 last (they touch what goes out to suppliers).
- Branches `refactor/unslop-<step>`, each cut from the current local `main`. Commits `refactor(<scope>): ...`.
- Checks before every merge: backend/parser `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest -q`; frontend `npx eslint .` and `node --import ./tests/register-alias.mjs --test tests/*.test.ts`.
- Before step 3, characterization tests pin the MIME of reply, custom, forward and RFQ letters with a Cyrillic attachment: headers (From, To, Subject, Message-ID, In-Reply-To, References, List-Unsubscribe), body parts and attachment filename (the filename expectation is the corrected RFC 2231 form).
- The Claude/codegraph setup (CLAUDE.md, `.claude/`, `.mcp.json`, plan, removal of `.cursor`) goes into `main` first as one `chore(claude)` commit.

## Left to the builder

- The exact module and function names inside each step, as long as the interface for the typical call gets simpler (verification questions in `.claude/skills/unslop-architecture/SKILL.md`).
- How the test env in step 0 supplies the required settings (dummy values only; the real `.env` is not read or changed).
