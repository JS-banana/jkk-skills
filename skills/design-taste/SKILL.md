---
name: design-taste
description: >
  Raise the visual and interaction quality of a product interface (app,
  desktop, mobile, web app, or marketing page) so it feels crafted, calm,
  and native. Use when creating or changing screens and components, setting
  up tokens or light/dark themes, or reviewing or redesigning a UI, and for
  requests like "做得好看点", "有设计感", "不要廉价感", "UI 改版", "界面评审",
  "polish the UI", or "design review". Not for HTML reading pages from
  Markdown (to-html), diagrams (to-excalidraw), article images
  (article-visuals, to-illustration), README presentation (write-readme),
  naming, or copy-only work.
license: MIT
---

# Design Taste

Taste is **consistent meaning, restraint, and finished edges**, built on the
platform instead of against it. This skill sets a quality floor for any UI
work and a repeatable path to a distinctive result.

## Three Layers of Rules

Know which layer a rule belongs to before applying or arguing it:

1. **Floor**: standards and correctness, in the hard checks of
   [Quality bar](references/quality-bar.md). Never traded away.
2. **Defaults**: this skill's taste, in the principles below,
   [Foundations](references/foundations.md), and
   [Patterns](references/patterns.md). Deviate when the product has a
   reason, and state the reason.
3. **Project**: the project's [design record](references/design-record.md):
   character, references, signal map, settled decisions, corrections. It
   overrides the defaults, and it is how a preference stated once is never
   restated.

A choice made for one product belongs in that product's record, not in
this skill.

## Scope and Consent

Reviews and audits are read-only; edit only when asked. Ask before creating
a design record, generating images through an outside service, or sending
material to another agent for a second opinion. Commits and publishing
follow the user's instructions.

Read only what the task needs: a small fix needs the screen, its code, the
design record, and the quality bar. Foundations is for tokens, themes, and
new projects; Patterns for a specific surface; [Process](references/process.md)
for redesigns, mockups, second opinions, and capture commands.

## Working Method

1. **Load the project's taste.** Read the design record if it exists,
   including its No-Go list: never re-propose what the owner already tried
   and reverted. If there is no record and the work is more than a one-off
   fix, offer to create one. Then look at the real interface (running app,
   screenshots, or offscreen renders) and the code that draws it. Never
   design from memory of code.
2. **Diagnose causes, not symptoms.** Sort findings into *semantics* (one
   signal, one meaning), *information* (what earns space), *system fit*
   (platform conventions, tokens, materials), and *finish* (states,
   alignment, copy), each with evidence. Twenty symptoms usually share
   three causes; fix the causes, and still answer every point the user
   raised with its cause and target.
   - A complaint about feel ("looks small", "empty", "crowded", "sharp",
     "stiff") is about relationships, not absolute values. Measure the
     element against its neighbors, its container, and the space around
     it, and answer with an A/B capture, not a number that says it is fine.
   - Before fixing one surface, list every surface of the same kind (all
     empty states, all panels, all selected states, every surface a theme
     should reach) and fix the class in one pass.
3. **Repair the foundation before decorating.** Route type, spacing,
   radius, color, elevation, and motion through tokens. Prefer native
   controls and system materials so the product inherits platform polish;
   spend personality on accent, imagery, and one signature surface.
   *New project*: start from the platform's components or one mature
   component system, choose one accent and the signature surface, and give
   a marketing page at most one display face.
4. **Ask only real taste questions.** Contrast, alignment, consistency, and
   states have right answers; just fix them. For direction (identity,
   layout metaphor, character), offer two or three distinct options with a
   recommendation, shown visually when the change is visual. At most five
   decisions reach the user.
5. **Build through the system.** Tokens and shared components, not one-off
   values; no styling dependency the stack does not already use. Keep
   accepted decisions intact.
6. **Verify by looking.** Capture both themes, narrow and wide sizes, and
   every state (empty, loading, error, finished, long text, zero, huge
   numbers, unknown), then run the quality bar. For motion, capture
   intermediate frames and confirm idle UI is still and idle cost is near
   zero. Show before and after as 1:1 crops of what changed; when a slice
   changes nothing visible (a refactor, a contrast fix), say so before the
   user looks. For large changes, offer an independent post-build review
   ([Process](references/process.md#4-second-opinion)).
7. **Record.** Write new decisions and the user's corrections into the
   design record, and update any spec they overturn.

## Taste Defaults

- **Every element earns its place.** It informs, enables an action, or
  orients; otherwise remove it. Subtract before adding.
- **One signal, one meaning.** Each color, glow, weight, and motion means
  one thing product-wide; selection, activity, unread, and attention never
  share a signal.
- **Hierarchy before boxes.** Separate with size, weight, contrast, and
  space before borders; fills group more quietly than outlines.
- **Color is for meaning.** Neutral base, one accent, semantic status
  colors; each theme tuned on its own.
- **Optical, not mathematical, balance.** Size and align by visual weight;
  a parent never reads lighter than its child.
- **Calm by default, alive on change.** Motion marks transitions and
  feedback; idle UI is still and nothing moves where the user reads.
- **Finish the edges.** No dead ends, blank voids, or bare placeholders;
  every end state says what happened and what to do next.
- **Belong to the platform.** Windows, navigation, settings, keyboard, and
  focus behave the way the platform's users expect.
- **Stable geometry.** Changing values have reserved space; nothing jumps.
- **Earned personality.** Characters and brand moments derive from the
  brand, reflect real state, and stay out of the way of work.
- **Not the generic default.** Before styling, name the product's
  character; if the result could be any product's template, it is not done.

## Evidence and Restraint

Check platform API availability against SDK headers or official docs before
recommending it. Extract transferable traits from references; never copy
proprietary designs, characters, or assets. Use synthetic data in mockups
and anything sent outside. Concept images show direction; the written spec
and design record are the source of truth.

## Delivery

For reviews: root causes with evidence, then fixes in order (blockers,
quick wins that delete or unify, structural work, delight), each user point
answered, then the few decisions the user must make with a recommendation.
For builds: what changed, which captures and states were checked, and what
remains unverified.

Check color pairs with the bundled script (path relative to this skill's
directory); it exits 1 when any pair misses the threshold:

```bash
python3 scripts/contrast.py "#5f5f64" "#ffffff"           # text, 4.5:1
python3 scripts/contrast.py --ui "#8a8a8f" "#f6f6f7"      # UI parts, 3:1
python3 scripts/contrast.py --base "#fff" "#5f5f64" "rgba(35,87,217,.12)"
```
