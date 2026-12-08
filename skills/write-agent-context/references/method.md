# Method

Use this guide when creating, consolidating, or deeply evolving agent context
files. For concrete shapes, see [examples.md](examples.md).

## 1. Framing and Language

An agent context file is a compact runtime entry point, not a human README,
onboarding guide, or changelog. Match the language of the repository's existing
context files and team communication; keep commands, paths, and identifiers
verbatim.

## 2. Source Discovery

Inspect local source-of-truth files before drafting:

- Existing context files: root and nested `AGENTS.md`, `AGENTS.override.md`,
  `CLAUDE.md`, `.cursor/rules/*`, `.github/copilot-instructions.md`, `GEMINI.md`.
- User global config (e.g., `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`) to
  avoid copying personal preferences into repo files.
- Manifests & runners: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`,
  `Makefile`, `justfile`, `Taskfile.yml`.
- Verification & CI: `.github/workflows/*`, test/lint/typecheck/formatter
  configs, codegen/sync/release scripts.
- Canonical docs, repo-local skills/templates, and live status docs.

Never invent commands from ecosystem defaults when a manifest or CI file exists.

## 3. Layering and Loading

### Three-Layer Loading Model

| Layer | Loading Behavior | What Belongs Here |
| --- | --- | --- |
| Always-loaded | Root file + `@import` files, paid on every session | Project frame, boundary map, task routing, cross-cutting commands & boundaries |
| Directory-scoped | Nested context files (auto-load mechanics vary by tool) | Extra rules specific to that subtree |
| On-demand | Routed docs; skills loaded via their own descriptions | Deep contracts, schemas, release runbooks, checklists |

- **`@import` is eager, not progressive disclosure**—split for readability only,
  not token savings.
- **Route every nested file from root**: tools differ on nested discovery (see
  `evidence.md`), so name every nested context file once in root routing.
- **Skills vs docs vs nested files**: put reusable procedures in repo-local
  skills (name a skill in root only when its trigger is non-obvious or
  mandatory, without copying its description); put stable specs/runbooks in
  docs; create a nested context file only when a subtree has its own toolchain
  or distinct rule set.

### What Belongs in Root (Canonical Building Blocks)

Include only blocks that carry real non-inferable signal:

- **Project Frame & Live-State Pointer**: 1–2 sentences + live-state contract.
- **Module & Boundary Map** (only when non-obvious): areas with non-inferable
  read-only, generated, gitignored, or single-owner rules.
- **On-Demand Task Routing**: task type → doc/nested file to read first →
  skill/command → verifiable done gate.
- **Commands, Verification Gates & Non-Default Toolchain**: exact scripts,
  single-test invocations, and non-default runtime versions.
- **Boundaries**: Always / Ask First / Never, plus proactive triggers ("when
  touching X, also run/remind Y").

**Link instead of inlining**: long testing/release playbooks, domain specs,
architecture notes. **Exclude**: discoverable folder trees (`src/ — source`),
generic slogans ("be careful"), formatter-enforced style rules, README prose,
completed plans, and one-off bug notes.

### Scope, Dedup, and Budget

- **Nested files**: write only what *adds* to root; if overriding a root rule,
  mark the override explicitly. Embedded independent checkouts or sub-repos own
  their own context; the parent records only boundary + route.
- **Global vs repo dedup**: personal cross-repo habits (tone, commit style)
  stay in global config; repo policies stay complete in the repo even if also in
  your global config, because collaborators and other tools do not read your
  global config.
- **Size budget**: ~60–150 lines is a readability heuristic (250–300 is a warning);
  combined root-to-deepest-nested **byte size** is the real truncation limit for
  tools with fixed byte caps.

### Live-State Read/Write Contract

Keep durable rules in `AGENTS.md` and rotating execution state outside it:

- Root holds **one line**: a stable status/index path + when to read (before
  multi-step work) + when to update (when a step lands) + Git is truth for
  commits and branches.
- Do not name rotating individual plan files in `AGENTS.md`; rotate them inside
  the stable index so `AGENTS.md` does not churn every sprint.
- On plan close: promote durable conclusions (new commands, modules, boundaries)
  into `AGENTS.md`/docs via Update, archive the plan, and grep its name to sweep
  stale mentions.
- Keep temporary constraints inside their plan. If one must stay always-loaded,
  tag it with an explicit exit condition—e.g. `(until docs/plans/v2.md closes)`—
  so closing grep catches it mechanically.

## 4. Writing High-Signal Rules

- **Single-home ownership**: path-bound rules live **only** in the Map row;
  action-bound rules (secrets, deps, push, migrations) live **only** in
  Boundaries; Done Gate holds **only** verifiable completion checks.
- **Narrow + positive alternative**:
  - Weak: "Do not edit generated SDK files."
  - Strong: "Never hand-edit `packages/sdk/generated/`; edit the OpenAPI spec
    and run `pnpm sdk:gen`."
- **Explicit priority on conflicts**: when goals trade off (speed vs
  correctness, minimal diff vs refactor), state numbered priority explicitly.

## 5. Maintenance and Evolution

Use the Sweep + Home Test in `SKILL.md` to decide Local vs Section vs Global
scope. For **Global consolidation**:

1. Re-read manifests, directory boundaries, CI, skills, and the live status
   index as if entering the repo fresh.
2. Delete provably obsolete paths, commands, and closed-plan references; never
   drop a rule you cannot show is obsolete—preserve it or ask the user.
3. Re-organize sections around current modules and tasks (never append new
   architecture onto an outdated outline).
4. Merge duplicates into their single canonical home and move subtree specifics
   into nested context files or linked docs.
5. Check root + nested files together for overlap and deliver a change ledger
   (`removed → evidence`, `moved → destination`, `merged → target`).

**Mistake-triggered update**: `observed mistake → missing/vague/stale/conflict
→ narrowest durable rule + working alternative → verify`.

**Self-maintaining rule to put in generated `AGENTS.md`**: *"When adding,
renaming, or removing top-level modules, manifest scripts, nested `AGENTS.md`,
or skills, update the matching Map/Routing row in the same change. Updating
existing factual rows is part of the change; propose new rules or sections to
the user first."*

## 6. Multi-Tool Strategy and Platform Notes

Keep `AGENTS.md` canonical across tools; collect unique rules from all tool
files before consolidating parallel copies.

- **Claude Code**: use a one-line `@AGENTS.md` adapter in `CLAUDE.md` (and
  optionally in nested `apps/web/CLAUDE.md` where nested `AGENTS.md` exists;
  verify current Claude Code discovery docs). `.claude/rules/` supports modular
  topic rules; treat `/init` output as an unpruned draft.
- **Codex**: layers global and repo `AGENTS.md` from root to cwd
  (`AGENTS.override.md` takes precedence at the same level; subject to byte
  limits). Restart the session to verify edits.
- **Cursor / Copilot**: keep separate files only for genuine glob-scoping or
  frontmatter syntax.

Markdown headings are flexible—there is no mandatory schema, and unnumbered
headings avoid renumbering churn. Context files are guidance, not hard security
controls; enforce real invariants with linters, hooks, CI, and sandboxing.
