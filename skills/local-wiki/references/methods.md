# Methods: Choosing the Layers

Read during Init or when a knowledge base has outgrown its structure. For
detailed evaluation of rejected organizing methods and primary sources, see
[evidence.md](evidence.md).

## The skeleton

Every knowledge base starts with only four elements:

- **An index** — always-read routing map (`index.md`, or a declared `--index` file).
- **A change-record channel** — `log.md` (default when agents ingest without immediate commits) or structured git commit bodies (`--no-log`).
- **A capture area** — zero-ceremony inbox for links and half-thoughts (`capture/`).
- **Actual note types** — created only when the first page needs them.

## Signals to layers

Add optional layers strictly against observed project signals; never create
empty directories ahead of need.

| Signal | Add | Why |
| --- | --- | --- |
| Options compared and one chosen | ADR-shaped `decisions/` | Captures hard-to-reverse choices, alternatives, and rationale |
| Cloned upstream repos studied read-only | `study/<repo>/` with one entry page each | Prevents codebases from blurring; pin `repo@rev` |
| Time-bound comparisons or surveys | Dated `research/` pages | Date is part of the claim; never silently reads as current |
| Durable facts that must stay accurate | Living `reference/` pages with `owner` + `reviewed` | Ownership makes freshness actionable |
| Facts observed from running / external systems | Probe command + observation date inside the relevant page | Avoids hand-copied volatile readings that rot within days |
| Multiple interacting systems or repos | System-context and container-level `architecture/` only | Deeper levels cost more to maintain than generating from code |
| Many near-identical components | 1 concept page + 1 inventory table + pages only for exceptions | Prevents N near-identical pages; see [scale.md](scale.md#many-similar-things) |
| Index approaching load budget | Per-directory indexes; root routes to areas only | Keeps always-loaded root short; see [scale.md](scale.md#keeping-the-index-loadable) |
| Code-coupled conclusions | `watch:` paths in frontmatter | Invalidates on commits touching the code, not calendar time |
| Cross-session task handoff state | Separate `session-state.md` excluded from index & lint (`--exclude`) | Prevents transient task state from polluting durable knowledge |
| External reader documentation | Nothing in the wiki | Hand off to `write-readme` or a separate docs artifact |

## Agent-memory anti-patterns (avoid by default)

- **Fixed 5-file memory banks** — cannot express dozens of components; use a budgeted index over topic pages instead.
- **Eager full-wiki reads** — degrades recall and burns context; load the index and read pages on decision.
- **Unbounded append-only knowledge stores** — fine only for logs/session state with an explicit rotation or deletion trigger.
- **Database or vector store as primary substrate** — keep plain Markdown + git + grep as the source of truth; layer search only on top.
- **Splitting into `@import` to save tokens** — imports load eagerly with their parent; only routed links save context.
- **Prose inventories of derivable code facts** — directory trees and API lists rot silently; derive from source on demand.

For why Zettelkasten, PARA, Johnny Decimal, Digital Garden, Diátaxis, and
GitHub Wiki were rejected as defaults — plus primary sources — read
[evidence.md](evidence.md).

## Worked shapes

Illustrations, not templates to copy verbatim:

- **Multi-repo study workspace**: wiki at workspace root outside read-only clones; `study/<repo>/` per clone with `repo@rev` pins; `research/` for cross-repo comparisons; `decisions/` when study drives a build choice.
- **Multi-plugin platform**: wiki outside all repos; shared `concepts/` for lifecycle/host contracts; one plugin table with one-line differentiators; individual pages only for surprising exceptions; per-directory indexes from the start.
- **Pre-build product investigation**: `capture/` + dated `research/`; add `decisions/` only when options settle.
- **Unbounded personal accumulation**: skeleton only; let types emerge from content.
