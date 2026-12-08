---
name: write-agent-context
description: >
  Create, evolve, audit, and maintain agent context files such as AGENTS.md,
  CLAUDE.md, GEMINI.md, Cursor rules, Copilot instructions, and repo-level AI
  coding guidance. Use when creating context from scratch, updating context as
  project structure/modules/workflows/plans evolve, consolidating multi-tool
  instructions, or fixing stale, bloated, vague, or repeated-mistake rules.
  Trigger on "帮我写 CLAUDE.md", "优化 AGENTS.md", "项目结构/脚本变了，更新 AGENTS.md",
  "上下文文件怎么写", "给仓库加 agent 规则", or /write-agent-context. Not for
  human-facing README or project docs — use write-readme for those.
license: MIT
---

# Write Agent Context

Every line in a root context file is paid in tokens on every session, so keep
only non-inferable operating facts: exact commands, module/data boundaries,
on-demand routing, verification gates, and pointers to live state. Apply the
deletion test to every line: if removing it would not change agent behavior,
remove it.

## Load Rules

- **Local or Section update**: this file only.
- **Create, Global consolidation, or Multi-tool consolidation**: also read
  [method.md](references/method.md).
- **Formal audit**: also read [review-rubric.md](references/review-rubric.md).
- **Choosing a structure**: read [examples.md](references/examples.md) after
  picking scope.
- **Research or platform-discovery claims**: read
  [evidence.md](references/evidence.md); do not browse external sites unless
  asked to refresh sources.

## Operating Principles

1. Ground every command, path, and boundary in local source truth; label
   unverified assumptions.
2. Apply the deletion test and give each rule **one** canonical home.
3. Separate durable operating rules from live project state (point to one
   stable status index; Git owns commits and branches).
4. Prefer task-driven routing over inline manuals (`@import` is eager, not
   progressive disclosure).
5. Pair every prohibition with the working command, path, or alternative.

## Workflows

### 1. Create New Context (Greenfield)

1. Inspect manifests, CI, test/lint configs, canonical docs, repo-local skills,
   existing tool files, and user global config (for dedup).
2. Start minimal (commands + boundaries); expand from observed friction rather
   than speculative architecture rules for code that does not exist yet.
3. Ask the user for non-inferable policies (Ask First boundaries, approval
   gates); never invent them from code.
4. Draft using [method.md](references/method.md) and
   [examples.md](references/examples.md), then run step 5 of Update below.

### 2. Update Existing Context (Evolution, Review, Repeated Mistake)

1. Re-inventory what changed (paths, scripts, modules, skills, plans, policies)
   from the repo itself, not from the context file.
2. **Sweep**: grep every changed noun across all context files (root, nested,
   adapters, rule dirs). Every hit is in scope.
3. **Home test**:
   - **Local**: the fact fits an existing section → edit in place.
   - **Section**: the section no longer matches reality → rewrite it from facts.
   - **Global**: no natural home (needs a parenthetical, a "Notes" block, or an
     appended tail) or the outline no longer mirrors current modules/tasks →
     consolidate holistically via [method.md](references/method.md#5-maintenance-and-evolution).
   At any level, merge any rule found in 2+ places into one home.
4. Reviews stop here: report severity-ordered findings; edit only when
   authorized.
5. **Verify**: every referenced path and listed script exists; every nested
   context file on disk is named in root routing; each changed noun has one
   home; combined root-to-deepest-nested byte size stays well under the
   strictest target tool limit. For Section/Global edits, report a change ledger
   (`removed → evidence`, `moved → destination`, `merged → target`). Never drop
   a rule you cannot show is obsolete—ask first.

### 3. Consolidate Multi-Tool Instructions

1. Collect unique instructions across all tool files before replacing anything.
2. Pick one canonical cross-tool source (usually `AGENTS.md`) and move shared
   rules there.
3. Replace parallel copies with thin adapters (e.g., `@AGENTS.md` in
   `CLAUDE.md`) unless unique syntax/scoping is required; note session-restart
   expectations.

## Output

Provide: (1) updated content or severity-ordered findings; (2) short rationale
tied to verified local files (plus change ledger for Section/Global edits);
(3) unexecuted commands, assumptions, or open policy questions. Include a
numerical scorecard only for formal audits or when requested.
