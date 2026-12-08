# Review Rubric

Use these checks for formal audits or before delivering a substantial rewrite.
Score numerically only during formal audits or when the user asks for a score.

## Critical Failures

Any critical failure blocks acceptance until fixed:

- Commands, paths, or script names are invented, stale, or contradict local
  manifests/CI.
- File contains secrets, credentials, tokens, or private endpoints that should
  not be committed.
- Rules permit destructive, external, or irreversible actions without
  confirmation.
- Instructions conflict without explicit priority.
- Combined root-to-nested guidance likely exceeds tool byte limits and truncates
  critical rules.
- File cites external research numbers without a local evidence source.

## Review Dimensions (Optional 100-Point Scorecard)

| Dimension | Optional Pts | What to Verify |
| --- | ---: | --- |
| Source Truth & Freshness | 20 | Commands, paths, and skills trace to local files; closed plans removed; live state behind one stable pointer |
| Signal Density & Non-Duplication | 20 | Every line passes the deletion test; each rule has one home (path rules in Map, action rules in Boundaries); no patch tail |
| Progressive Disclosure & Scope | 20 | Root stays lean; every nested context file on disk is routed from root; nested files only add/override; multi-tool adapters do not drift |
| Actionability | 15 | Concrete, narrow rules paired with working commands, files, or positive alternatives |
| Safety Boundaries | 15 | Always / Ask First / Never cover deps, deletion, secrets, DB/schema, git/remote, and generated outputs |
| Verification | 10 | Verifiable completion gates (not policy rules) and honest fallback reporting when a check cannot run |

Optional grades: S (90–100, usable as-is) · A (80–89, minor edits) · B (70–79,
missing precision) · C (60–69, focused rewrite) · D (40–59, noisy/harmful) ·
F (<40, rebuild from source truth).

## Review Procedure

1. **Inventory**: root and nested context files, tool adapters, manifests, CI,
   repo-local skills, and live status docs.
2. **Verify claims**: inspect scripts for every command, confirm all referenced
   paths exist, and verify every nested context file on disk is named in root.
3. **Classify findings**:
   - **Severity**: `critical` / `high` / `medium` / `low` (root omitting a
     nested context file or a Section/Global rewrite without a change ledger is
     at least `high`).
   - **Category**: `stale`, `vague`, `redundant`, `missing`, `overbroad`,
     `conflict`, `unsafe`, `patch-debt`.
   - **Fix verb**: `delete`, `narrow`, `replace`, `merge`, `move-down`, `link`.
4. **Report**: findings first ordered by severity, then proposed edit or
   consolidation (plus optional scorecard if formal audit/requested).

## Common Fix Patterns

- **Patch debt → single home**: repeated warnings or parenthetical add-ons in
  `Never` → move path rule into one Map row and delete duplicates elsewhere.
- **Inline progress log → stable status pointer**: dated sprint bullets in
  `AGENTS.md` → one line naming `docs/status.md`, when to read, when to update,
  and Git as commit/branch truth.
- **Vague → actionable**: "Be careful with migrations" → "Run `alembic check`
  and `pytest tests/db` for new migrations; ask before editing an applied
  migration."
- **Redundant summary → task pointer**: 50 lines of release steps → "For
  releases, follow `docs/release.md` and `.agents/skills/release/SKILL.md`."
- **Negative-only → positive alternative**: "Do not edit generated clients" →
  "Never hand-edit `packages/sdk/generated/`; update the schema and run
  `pnpm sdk:gen`."
- **Overbroad → scoped**: "Always run the full test suite" → "Run the smallest
  relevant test first; run `pnpm test` before finishing changes to shared
  packages or public APIs."
- **Conflict → priority**: "Ship quickly" + "Never finish until all tests pass"
  → "Priority 1: correctness and required checks. Priority 2: small diff.
  Priority 3: speed."
- **Discoverable tree → non-inferable boundary map**: `src/ — source; tests/ —
  tests` → list only areas with hidden rules (`archive/` read-only,
  `packages/sdk/generated/` codegen-only).
- **Auto-generated draft / parallel copies**: prune boilerplate from `/init`
  output; replace drifting `CLAUDE.md` / Cursor prose copies with thin adapters
  pointing to `AGENTS.md`.
