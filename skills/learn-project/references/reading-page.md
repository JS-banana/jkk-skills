# The project-learning reader

The Skill owns `scripts/render.py` and `assets/reader.*`. One study JSON generates
both the offline HTML reader and complete Markdown export. Research determines
facts and learning order; the renderer determines reusable presentation.

## Build a reading path

Start with what someone can do with the project and one useful mental model.
Keep the overview summary short enough to leave room for the system map; defer
ports, flags and function names until they answer a question. Do not duplicate
that summary in a longer introduction. Introduce unfamiliar concepts before
using them, in the reader's language.

Use short navigation labels that describe the reader's question. Explanations
remain continuous within a chapter; the chapter outline scrolls to steps without
hiding their neighbors. Put constraints and trade-offs near the relevant behavior.
Source details expand beside the explanation instead of replacing it.

A system map answers where responsibilities live and how they connect. Use
explicit groups for real runtime or ownership boundaries; put protocols on the
relationships when they describe communication rather than a component. Separate
startup from request execution, and local state from external services. The
renderer shows a directed SVG overview with authored labels, automatic label
avoidance, and focus-on-click for one node's direct connections. Keep one
central collaboration path readable before auxiliary startup and state flows.
A task selector may highlight existing edges with local step numbers; do not
number the complete architecture as if it were one global execution sequence.
Use concise `diagram_label` text on dense edges and expand full relationship
labels and evidence on demand.

When useful, add one concrete task journey connecting the overview to mechanisms.
Track the input, the participating components, an observable result, and a
decisive failure or branch. A source-based walkthrough must not claim to be an
executed run. Do not force every project into an application/server/database
template.

## Bind explanation to evidence

A source record must support the nearby claim, not merely mention its subsystem.
For a consequential connection, inspect caller, registration/assembly, callee
and important guards. Reusing an import block for several mechanisms is not
evidence of those mechanisms. Keep measured numbers, guarantees and author
intent only when the associated evidence establishes them; otherwise narrow or
label the claim. For decisive excerpts, add a reading goal and a few line-range
notes explaining guards, state, or failure behavior. Keep notes separate from
the exact source; never inject AI comments into an excerpt presented as original
code. Exact excerpts do not establish semantic coverage. Reader confidence comes
from this reasoning, not the count of green source badges.

Use explicit inline code for symbols and commands, emphasis for a small number
of key distinctions, and term references for concepts that need a short local
explanation. Do not classify arbitrary English words as code or color every
acronym. Read [study-format.md](study-format.md) for the additive version-1
fields and safe grammar. Keep omitted optional content empty rather than
inventing it.

## Render and inspect

Follow the commands and destination rules in
[Deliver a browser-readable study](../SKILL.md#deliver-a-browser-readable-study).
Keep JSON with the outputs, author optional `frontmatter` in JSON (never hand-edit
generated Markdown), and regenerate after corrections.

The overview diagram is never scaled below its designed size — a diagram wider
than the reading column scrolls instead, so its 12px edge labels stay legible.
When `--check` reports a layout note (excess width or residual edge-label
overlap), shorten `diagram_label`, group nodes, or adjust `nodes[].position`.

Before finishing a rendered study, verify:
1. `--check --source-root <repo>` passes with zero source mismatches, and any
   advisories (orphan evidence, URL `#L`/commit mismatch, layout overlaps) are
   resolved or intentionally explained.
2. Both `study.html` and `study.md` exist and are non-empty beside `study.json`.
3. When browser tools are available, spot-check overview → mechanism → source
   disclosure and diagram legibility; distinguish UI inspection from target
   project runtime verification.

Deliver the HTML link with a short substantive update and precise verification
boundaries. Do not duplicate the whole study in chat or publish it merely to
preview it.
