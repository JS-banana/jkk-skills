# Scale: Growing Without Collapsing

Read when a project has many similar components, when an index stops being
scannable, or during Lint. A knowledge base rarely fails by being wrong; it
fails by becoming unnavigable, repeating itself, and reading as authoritative
after it stopped being true.

- [Keeping the index loadable](#keeping-the-index-loadable)
- [Splitting when one index is not enough](#splitting-when-one-index-is-not-enough)
- [Many similar things](#many-similar-things)
- [Knowing when a page has gone stale](#knowing-when-a-page-has-gone-stale)
- [Retiring and deleting pages](#retiring-and-deleting-pages)
- [When to reach for a search tool](#when-to-reach-for-a-search-tool)

## Keeping the index loadable

The root index is loaded every time the wiki opens, so it has a hard budget:
roughly **200 lines or 25 KB** (a pragmatic default drawn from tool load caps;
if a project's index remains cleanly scannable beyond that, treat it as a local
signal rather than a dogma).

1. **One line per entry** — detail belongs in the page.
2. **Routing hints, not summaries** — carry the entity names, mechanisms, and
   competing terms someone will search for (`Plugin lifecycle — register/mount,
   host API, permission model`, not `Notes about plugins`).
3. **Compact on overflow** — merge related entries, tighten wording, drop
   retired entries, or split into per-directory indexes in the same pass.
4. **One hop from an index** — pages buried two hops deep get skimmed or missed.

## Splitting when one index is not enough

Escalate one rung at a time only when the current symptom appears:

| Symptom | Move to | Cost |
| --- | --- | --- |
| Within budget and scannable | One flat index | None |
| Over budget or section hard to scan | Per-directory indexes; root routes only to area indexes | One extra hop |
| Areas diverge in conventions | Per-area `owner` + `reviewed`; cross-cutting rules at root only | Maintenance ownership |
| Vocabulary unknown across hundreds of pages | Search tool layered over the same Markdown | Extra tooling |

Put a one-line scope statement at the top of every directory index so a grep
hit mid-tree is immediately interpretable.

## Many similar things

For dozens of plugins, providers, or services built on one pattern, never write
N near-identical pages. Factor into three parts:

1. **One concept page per shared mechanism** — explain the shared lifecycle,
   dispatch, or permission contract once from source.
2. **One table of all instances** — name, responsibility, code path, and
   applied concepts. For ordinary instances, this row is the entire doc.
3. **Individual pages only for exceptions** — create a page only when an
   instance is surprising, risky, complex, or volatile. State only what differs
   and link back to the concept page.

Mark each instance with the concepts it applies so "which components touch
permissions" is answerable by grep.

## Knowing when a page has gone stale

Three distinct signals — never conflate them:

- **`updated`** — last write (agent edits bump this without verifying truth).
- **`reviewed`** — last human confirmation (only a human sets this).
- **`watch`** — source paths described by the page. Lint resolves each path to
  its nearest enclosing git repo (including cloned upstream repos inside a
  workspace) and flags commits newer than `reviewed` / `updated`. Note: on
  upstream clones where old commits arrive via fast-forward or merge, a commit
  date can predate the pull; pair `watch` with `repo@rev` pins in the prose so
  revisions remain auditable.

Use `stale_after` for claims with a known horizon (pricing, version surveys).
Keep large raw artifacts (benchmarks, transcripts, datasets) outside the wiki
under a stable path/ID and cite only a bounded excerpt.

## Retiring and deleting pages

Follow the page's lifecycle (see [schema.md](schema.md#page-lifecycles)):

- **Record pages (`research`, `decision`) — retire visibly, never delete.**
  Mark `superseded` (with a forward link to the replacement) or `archived`,
  remove inbound links from Living pages and indexes, and keep the file so past
  reasoning remains auditable.
- **Living pages (`study`, `concept`, `reference`) — merge or archive.** When
  merged into another page, remove stale inbound links and index entries;
  archive if the system itself is decommissioned.
- **Scratch pages (`capture`, `session-state`) — delete once absorbed.** Do not
  keep spent scratch notes or one-off working drafts in the tree; git preserves
  history without polluting grep.

During Lint, inspect orphan pages and unreferenced one-off notes: merge into a
read page, retire visibly, or delete if scratch.

## When to reach for a search tool

Deterministic navigation (index names + grep) handles almost all queries with
zero false positives. Add semantic search only when the corpus reaches hundreds
of pages whose vocabulary you do not know — and always as a replaceable layer
over plain Markdown, git, and grep.
