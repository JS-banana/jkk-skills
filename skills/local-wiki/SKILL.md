---
name: local-wiki
description: >-
  Build and maintain a local, git-versioned Markdown wiki / knowledge base for
  research, source-code study, and architecture decisions: initialize a
  project-fitted structure, file finished investigations, answer questions by
  name, and lint for drift. Trigger on "建个知识库", "本地 wiki",
  "把这份调研归档进知识库", "整理源码学习笔记", "知识库体检", "查漂移",
  or /local-wiki. Do not use for user-facing READMEs (write-readme), standalone
  AGENTS.md / repo operating rules (write-agent-context), live-system
  infrastructure or ops repos whose source of truth is running hosts/configs,
  or published documentation sites.
license: MIT
---

# Local Wiki

Maintain a local Markdown knowledge base an agent keeps coherent and a human
curates. Follow the user's language for content and conversation; keep
identifiers (paths, `repo@rev`, symbols, URLs) verbatim.

## Load Rules

- **Ingest or Query**: this file + the project's schema only.
- **Init or restructure**: also read [references/methods.md](references/methods.md)
  and [references/schema.md](references/schema.md).
- **Add page types or edit schema**: read [references/schema.md](references/schema.md).
- **Lint, index over budget, or many similar components**: read
  [references/scale.md](references/scale.md) and run the lint command recorded
  in the project schema.
- **User questions organizing methods or trade-offs**: read
  [references/evidence.md](references/evidence.md).

## Defer to the Project's Own Schema First

Before creating anything, check for an existing knowledge base: `index.md` +
`log.md`, a `knowledge/` or `docs/` wiki tree, `.serena/memories/`,
`memory-bank/`, or a schema pointer in `AGENTS.md` / `README.md`.

If one exists, **its conventions outrank this Skill** (naming, frontmatter,
directory roles, change log, lint command). Propose a schema change only on a
real conflict, apply it in its own step, and **apply schema changes forward
only** — never bulk-rewrite older pages to match a new contract; migrate pages
only when already editing them.

## Modes

- **Init** — no knowledge base yet, or user asks to set one up.
- **Ingest** — land finished research, source-code findings, or a decision.
- **Query** — answer a question from the knowledge base.
- **Lint** — check structural and semantic health.

Do not narrate the mode; work in it.

## Invariants

1. **Raw sources are read-only.** Never edit or write notes inside cloned
   upstream repos, clipped articles, or exported material.
2. **One change is one transaction.** Land the page, cross-links, index entry,
   and schema-declared change record in the same pass.
3. **Single home, non-derivable only.** Keep each fact in one canonical page
   and link elsewhere. Omit derivable trees, dependency lists, or signatures.
   For external/running systems, record the probe command and observation date,
   not volatile readings.
4. **Edit and retire by page lifecycle** (see [references/schema.md](references/schema.md#page-lifecycles)):
   - **Record** (`research`, `decision`): never silently rewrite the original
     claim; add an erratum, append an amendment, or supersede and keep forever.
   - **Living** (`study`, `concept`, `reference`): rewrite affected sections
     cleanly in place — no dated patch blocks or contradicting old prose; log
     what changed in the change-record channel. Merge or archive when retired.
   - **Scratch** (`capture`, `session-state`): edit freely; delete once
     absorbed (git keeps history).
5. **Provenance travels with the claim.** Cite URLs for documents,
   `repo@rev:path:line` for code, and observation dates for external checks.
   Mark unverified points explicitly in the page.
6. **Completeness is not adoption.** Keep evidence status (`draft` → `verified`)
   separate from adoption status (`proposed` → `accepted` on decisions only).
7. **Never store credentials.** Record locations, names, and IDs only — never
   secrets, tokens, passwords, partial key prefixes, or unredacted backups.
8. **Respect coexisting schemas.** Never write personal research into a repo's
   own governed documentation tree; state boundaries explicitly in the schema.

## Init

1. Inspect the workspace first (single vs multi-repo, existing `docs/`,
   read-only clones, repeated components). Ask at most one short round of
   questions only on structural forks.
2. Place the wiki where it cannot collide: workspace root outside cloned repos
   in a multi-repo workspace, or `knowledge/` when a repo already owns `docs/`.
3. Select layers strictly from observed signals via `references/methods.md`.
   Create only files/directories that have content (`index.md` and, if chosen,
   `log.md` first).
4. Write the project's concrete schema into the **knowledge base's own README**
   (never inline a full schema into root `AGENTS.md` — add only a one-line
   pointer in `AGENTS.md`). The schema must state the change-record channel
   (`log.md` or git commit bodies), page lifecycles, and the exact
   `scripts/wiki_lint.py` invocation (or project check script).
5. Confirm with the user before running `git init` or committing; summarize how
   to ingest going forward.

## Ingest

Read the project schema, then:

1. **Search before writing.** Check the index and grep existing Living pages
   for the entities and terms involved.
2. **Choose the action**:
   - **Extend** an existing Living page (default) — rewrite affected sections
     cleanly so the page reads as current truth.
   - **Create** a new page only when it clears the write threshold (surprising,
     hard-won, or decision-bearing; decisions require hard-to-reverse +
     non-obvious why + real alternatives).
   - **Supersede** a Record page when contradicted: mark `superseded`, link
     forward to the replacement, keep the old reasoning.
   - **Capture** a one-liner or drop it when below threshold.
3. **Reconcile in the same pass**:
   - When renaming or reversing a concept, **grep-sweep Living pages and
     indexes** (do not sweep immutable Record pages or `log.md`).
   - Resolve open/unverified questions elsewhere that this answers; update
     bidirectional links.
   - When knowledge graduates into an executable artifact (script, linter, or
     policy rule), make the artifact the source of truth; the page keeps only
     the rationale and links to it.
4. **Record.** Update the index with a one-line search-oriented routing entry
   (compact or split immediately if over budget) and write the entry to the
   schema-declared change-record channel.

## Query

Read the index and navigate by page name; grep for terms not in the index. Read
only the pages needed for the answer. Cite pages and distinguish established
claims from inference. If answering required substantial new investigation,
offer to ingest it before it vanishes in chat.

## Lint

1. **Mechanical first.** Run the project's own check script if it has one,
   otherwise run the exact `scripts/wiki_lint.py` command recorded in the
   schema (e.g. passing `--types`, `--project-root`, `--index`, `--no-log`,
   `--no-frontmatter`, `--exclude`). It reports; it does not edit.
2. **Judgment second.** Scan for contradicting pages, redundant coverage,
   misfiled types, missing concepts, and overtaken conclusions.
3. Report severity-ordered findings and get agreement before broad rewrites.

## Work with Other Skills & Boundaries

- **Upstream inputs**: `deep-learn`, `deep-analysis`, and similar research
  skills expect a destination contract — pass them the schema path and naming
  rule up front, then ingest their pack through the flow above. Raw web/search
  dumps (`agent-reach`, etc.) land in `capture/` until worth a page.
- **Out of scope**: user-facing READMEs (`write-readme`), agent operating rules
  (`write-agent-context`), live-system ops/infrastructure repos whose truth
  lives on running hosts, and published doc sites.
