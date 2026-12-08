# Examples

Reusable shapes across repository sizes and lifecycle stages. Omit any heading
that has no real non-inferable content.

## Before / After Rewrite (Deletion Test)

Before — generic, discoverable, and unactionable:

```md
# CLAUDE.md

This project is a web application built with modern technologies. The codebase
is organized as follows:
- src/ — source code
- tests/ — tests
- docs/ — documentation

Please write clean, maintainable code and follow best practices. Be careful
when modifying database-related code. Always make sure the code works before
committing. We use React for the frontend.
```

After — every surviving line names a command, file, or boundary the agent
cannot infer:

```md
# CLAUDE.md

## Toolchain
- React 19 / Vite 6 / pnpm 9 / PostgreSQL 16.

## Commands
- Test one file: `pnpm vitest run path/to/file.test.ts`
- Before finishing: `pnpm lint && pnpm typecheck && pnpm test`

## Non-Obvious Patterns
- DB access only through `src/db/queries.ts`; raw SQL elsewhere fails review.

## Boundaries
### Ask First
- Edit already-applied migrations in `migrations/`.
```

Why: the directory tree is discoverable, "best practices" and "be careful"
change no behavior, and "make sure the code works" became a concrete command.

## Minimal Greenfield Root `AGENTS.md`

```md
# AGENTS.md

## Toolchain
- Node 22 / pnpm 10 / TypeScript strict / PostgreSQL 16.

## Commands
- Install: `pnpm install`
- Dev: `pnpm dev`
- Build: `pnpm build`
- Test all: `pnpm test`
- Test one: `pnpm vitest run path/to/file.test.ts`
- Typecheck: `pnpm typecheck`
- Lint: `pnpm lint`

## Non-Obvious Patterns
- API helpers return `ApiResult`; do not wrap them in try/catch unless the
  function explicitly throws.
- `packages/sdk/generated/*` is generated; change OpenAPI specs and run
  `pnpm sdk:gen`.

## Boundaries
- **Always**: Read files, run focused tests, and update tests when behavior changes.
- **Ask First**: Add dependencies, alter DB schemas/migrations, or delete files.
- **Never**: Commit secrets or `.env` files; hand-edit `dist/` or `vendor/`.

## Verification
- Run the smallest relevant check before finishing; if a check cannot run,
  report the command and failure reason.
```

## Evolving Multi-Module / Task-Routed Root `AGENTS.md`

Every rule lives once: path-bound rules in the Map, action-bound rules in
Boundaries, and verifiable checks in Done Gate.

```md
# AGENTS.md

Canonical entry point for all agents (`CLAUDE.md` imports this file).
Live status & active plans: read `docs/status.md` before multi-step work and
update it when a milestone lands; Git is truth for commits and branches.

## Commands
- Repo verify: `pnpm verify`
- Regenerate SDK: `pnpm sdk:gen`

## Module & Boundary Map

| Area | Role | Read-Write Rule |
| --- | --- | --- |
| `archive/` | Completed specs and legacy plans | Read-only |
| `apps/web/` | Frontend app (`apps/web/AGENTS.md`) | Never hand-edit `dist/` |
| `packages/sdk/generated/` | Generated TypeScript client | Never hand-edit; run `pnpm sdk:gen` |

## Task Routing

| Task | Read First | Skill / Command | Done Gate |
| --- | --- | --- | --- |
| Web UI / routing | `apps/web/AGENTS.md` | `pnpm --filter web test` | Focused test + `pnpm verify` pass |
| Schema / migration | `docs/data-model.md` | `pnpm db:check` | `alembic check` + `pytest tests/db` pass |
| Release | `docs/release.md` | `.agents/skills/release/SKILL.md` | Release smoke check passes |

## Boundaries & Triggers
- **Proactive trigger**: When changes touch `specs/openapi.yaml`, run
  `pnpm sdk:gen` and verify zero diff drift before finishing.
- **Same-change update**: When adding, renaming, or removing top-level modules,
  manifest scripts, nested `AGENTS.md`, or skills, update the matching
  Map/Routing row in the same change; propose new rules or sections to the user
  first.
- **Ask First**: Editing already-applied migrations, deleting source assets,
  committing, pushing, or deploying.
- **Never**: Commit secrets or `.env` files.
```

## Nested Package Context

```md
# apps/web/AGENTS.md

## Web Rules
- Run focused tests with `pnpm --filter web test -- path/to/file.test.ts`.
- Run Playwright only when UI behavior, routing, or accessibility changes.
- Never hand-edit generated route manifests; run `pnpm --filter web routes`.
```

## Multi-Tool Adapter (`CLAUDE.md`)

Root adapter (and optional nested adapter `apps/web/CLAUDE.md` with the same
one-line import where nested `AGENTS.md` exists):

```md
@AGENTS.md
```

## Review Findings & Change Ledger

```md
Findings
- High: `pnpm test` is listed, but `package.json` defines `test:unit`. Replace
  with `pnpm test:unit` and include the single-test command.
- High: `apps/worker/AGENTS.md` exists on disk but is missing from root Task
  Routing.
- Medium: "Be careful with migrations" is vague. Replace with `alembic check`
  and an Ask First boundary for applied migrations.

Change Ledger (Section/Global edit)
- Removed: `docs/old-plan.md` pointer (file archived in commit `abc1234`).
- Merged: 3 repeated "do not edit generated SDK" lines → Map row for
  `packages/sdk/generated/`.
- Moved: Playwright rules → `apps/web/AGENTS.md`.
- Kept (needs confirmation): "Do not bump Node past 22.18" (no local evidence
  proving obsolete).
```
