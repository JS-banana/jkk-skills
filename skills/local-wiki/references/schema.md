# Schema: Project Contract and Page Shapes

Read this during Init, when editing a project's schema, or when adding a page
type. Once a project schema exists, it outranks this Skill.

- [What the schema must state](#what-the-schema-must-state)
- [Page lifecycles](#page-lifecycles)
- [Frontmatter](#frontmatter)
- [Page shapes](#page-shapes)
- [Index format](#index-format)
- [Change-record channel and log format](#change-record-channel-and-log-format)

## What the schema must state

Write the schema against what is actually on disk — never copy a generic
template unchanged. Place it in the **knowledge base's own `README.md`** (or
schema file) and add only a **one-line pointer** in root `AGENTS.md` so root
context stays lean.

A working schema answers nine concrete questions:

1. **Read-only sources**: exact directory names (e.g., "`upstream-a/`,
   `upstream-b/` are read-only clones — never edit or write notes inside them").
2. **Knowledge location & boundaries**: where the wiki lives and which sibling
   doc trees belong to other schemas.
3. **Directories & exclusions**: table of directory, `type`, what belongs,
   **what does not**, and filename convention.
4. **Page lifecycles**: which types are Record, Living, or Scratch.
5. **Frontmatter contract**: required vs optional fields (or explicit
   no-frontmatter convention for lightweight wikis).
6. **Change-record channel**: `log.md` (with rotation threshold) **or** git
   commit bodies (`--no-log`).
7. **Lint command**: the exact `scripts/wiki_lint.py` invocation with project
   flags (`--types`, `--project-root`, `--index`, `--no-log`,
   `--no-frontmatter`, `--exclude`), or the project's own check script.
8. **Workflow notes**: what Ingest updates, what Query reads first, and what
   Sweep excludes.
9. **Project conventions**: source-pin format (`repo@rev:path:line`),
   unverified marker, and archive path.

## Page lifecycles

Every page belongs to one lifecycle. Mixing them causes either patch-rot in
living pages or silent rewriting of historical decisions.

| Lifecycle | Default types | Correction rule | Retirement rule |
| --- | --- | --- | --- |
| **Record** | `research`, `decision` | Do not rewrite original claim: add top erratum / supersede (`research`) or append amendment (`decision`) | Mark `superseded` or `archived`; keep permanently |
| **Living** | `study`, `concept`, `reference` | Rewrite affected sections cleanly in place; no dated patch blocks; record what changed in the change-record channel | Merge into another page or archive |
| **Scratch** | `capture`, `session-state` | Edit freely | Delete once absorbed; git retains history |

## Frontmatter

Tiered so ordinary pages stay cheap to write while high-risk pages remain
checkable. Only `type` is mandatory when frontmatter is enabled.

**Required on every page**

```yaml
type: research | study | decision | reference | concept | capture
```

Pass the project's chosen type list to lint via `--types` so typos surface
immediately.

**Recommended on Record and Living pages**

```yaml
title: Human-readable title
updated: 2026-09-01          # last write; agent sets this
status: draft                # vocabulary depends on type
tags: [agents, tools]
```

**Separate `status` vocabularies prevent findings from reading as commitments:**

| Types | Vocabulary | Question answered |
| --- | --- | --- |
| `research`, `study`, `reference`, `concept` | `draft` → `verified` → `stale` → `superseded` → `archived` | Checked against its claimed boundary? |
| `decision` | `proposed` → `accepted` → `rejected` → `superseded` | Actually settled on? |

A `verified` research page is never a project commitment; promoting a finding
into a commitment produces an `accepted` decision page.

**Conditional fields**

```yaml
sources:                     # pages citing documents
  - https://example.com/spec
owner: <handle>              # living reference pages someone owns
reviewed: 2026-08-20         # last human confirmation — never set by agent
watch:                       # pages describing specific source paths
  - upstream-repo/src/registry.ts
stale_after: 2026-12-31      # pages with a known truth horizon
```

- `updated` records a write; an agent edit bumps it without verifying anything.
- `reviewed` records human verification; never set or backfill it automatically.
- `watch` measures drift against commits on those paths (supports nested git
  repos), compared to `reviewed` or fallback `updated`.

**OKF compatibility**: `type`, `index.md`, `log.md`, relative Markdown links,
and `sources` / `status` / `stale_after` follow the Open Knowledge Format. Lint
accepts `updated`, `timestamp`, and `generated.at` interchangeably.

## Page shapes

Shapes, not mandatory checklists — omit sections a page does not need.

- **Research** *(Record)* — `YYYY-MM-DD-topic.md`. Question & boundary, cited
  findings, comparison, conclusion, and explicit unverified points. Date is part
  of the claim.
- **Decision** *(Record)* — `NNNN-title.md` (numbers never reused). Context,
  considered alternatives & trade-offs, outcome, consequences, and **what this
  decision does not settle**. Record later corrections as appended amendments;
  mark superseded decisions and link forward.
- **Study** *(Living)* — grouped per repo. Explain mechanisms in your own words,
  pin sources as `repo@rev:path:line`, note differences from sibling repos, and
  set `watch`.
- **Concept** *(Living)* — one shared mechanism explained once so N similar
  components reference it instead of repeating it (see
  [scale.md](scale.md#many-similar-things)).
- **Reference** *(Living)* — durable conventions, glossaries, or stable system
  facts; pair with `owner` and `reviewed`. For external systems, record probe
  commands and observation dates rather than volatile readings.
- **Capture** *(Scratch)* — a link and a sentence (`type: capture` only;
  exempt from `updated`, `orphan`, and `index-drift` in lint). Review
  periodically: promote what earns a page, delete the rest.

## Index format

Always-loaded routing map, budgeted to ~200 lines / 25 KB. Entries are one-line
routing hints (entity names, mechanisms, competing options), not prose
summaries:

```markdown
# Index

> Schema: see README.md. Updated with every change.

## Research
- [2026-08-26-kb-methods.md](research/2026-08-26-kb-methods.md) — LLM Wiki, OKF, C4, ADR, PARA, Zettelkasten trade-offs

## Study
- [study/runtime-a/](study/runtime-a/index.md) — plugin lifecycle, tool registry, daemon supervisor
```

When a section stops being scannable, give it a per-directory index and let the
root index route only to area indexes.

## Change-record channel and log format

Declare **one** channel in the project schema:

1. **`log.md` (default for agent-maintained wikis)** — needed because agents
   typically do not commit on every ingest. Append-only with uniform headings so
   `grep "^## \["` works:

   ```markdown
   # Log

   ## [2026-09-01] ingest | Runtime A vs B comparison
   - Added `research/2026-08-31-runtime-comparison.md`
   - Rewrote `study/runtime-a/tools.md` to reflect unified control plane
   - Resolved open question in `concepts/dispatch.md`
   ```

   **Rotation**: when `log.md` grows past ~500 lines, rotate older entries into
   `log-YYYY.md` (exclude rotated logs via `--exclude 'log-*.md'`). **Sweep
   scope**: never include `log.md` or Record pages in living-page terminology
   sweeps.
2. **Git commit bodies (`--no-log`)** — for repos where every change is
   committed immediately with a structured commit body. Omit `log.md` entirely
   and pass `--no-log` to `wiki_lint.py`.
