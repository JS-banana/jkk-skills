---
name: design-taste
description: >
  Design, review, and refine product interfaces on desktop, mobile, web,
  and mini-programs. Use for UI feel, cross-screen consistency, reference
  comparisons, visual mockups, product icons in context, themes, states,
  and motion ("不够精致", "不统一", "参考这个应用", "动效").
  Excludes naming alone (give-name), copy, README layout, Markdown conversion,
  article illustrations, and standalone diagrams.
license: MIT
---

# Design Taste

Start with what people need to see or do. Make that easy to recognize in
the real interface, remove competing signals, and give the product one
distinctive detail worth remembering.

## Choose the work

| Request | Scope and reading |
| --- | --- |
| Review, polish, or consistency audit | Stay read-only. Inspect affected states, sibling surfaces and implementation where available. Use the [quality bar](references/quality-bar.md) and [diagnose](references/process.md#diagnose). |
| Small fix | Check the matching [pattern](references/patterns.md), sweep sibling surfaces for the same defect, and verify the changed state. Skip a design round for a clear correction. |
| New UI, redesign, or “make it feel better” | Use the [process](references/process.md) to study references and compare alternatives. Use [foundations](references/foundations.md) for tokens and [platform idioms](references/foundations.md#platform-idioms). |
| Icon, character, or visual direction | Compare [directions in context](references/process.md#directions-and-mockups). Use the owner's taste and the smallest placement. |
| Animation or changing data | Read [motion design](references/foundations.md#motion) and [inspect the transition](references/process.md#review-motion). |
| Design handoff | Update the project's [design record](references/design-record.md) within scope. Separate approved decisions, open proposals and implementation evidence. |

A mockup request authorizes a preview. Keep it separate from the product
until implementation is requested. When a build is already authorized,
continue through routine choices. Ask before creating a new design record,
using an external image service, or seeking an independent agent review
unless the user already authorized that step. Follow the user's instructions
for commits and publication.

## How to decide

- **Floor.** Apply the hard checks in the quality bar for correctness,
  access and legibility. Report a conflict instead of silently breaking one.
- **Project.** Read the existing design record or agreed plan first,
  including rejected choices and their reasons. Keep preferences scoped to
  this product unless the owner explicitly generalizes them.
- **Defaults.** Use this skill's defaults for gaps. Use native components,
  existing tokens and platform conventions. Explain a consequential
  departure in terms of the user's task.

## Working method

1. **Look first.** Inspect the running screen, captures or a render with
   realistic fixtures. Check which version the user actually sees. When
   they point to a product, follow the same action there and identify the
   specific relationship worth adopting. Label a code-only diagnosis as
   provisional.
2. **Explain the cause and preserve what works.** Before critiquing, note
   the restraint or signature details worth keeping. For each complaint,
   connect what is visible to the cost to the user and a target state.
   Compare a “small” label with its icon, surrounding space and neighbors;
   point size alone cannot settle how it feels. Whenever one surface shows
   a defect (a misplaced dialog button, inconsistent chrome, extra
   controls), sweep sibling surfaces for the same cause.
3. **Subtract before styling.** Identify the main reading or action,
   what someone needs next, and what can move to details. Remove redundant
   controls, repeated global filters, decorative containers and
   engineering-defensive clutter (per-row info icons on clickable lists,
   bolted-on alarm badges, verbose status text in tight chrome, gratuitous
   reorder controls). Preserve units, real errors, scope and consequences.
   Use the [control choices](references/patterns.md#choosing-controls)
   across the flow.
4. **Resolve real choices.** For an open direction, show two or three
   materially different options at comparable scale and recommend one.
   If a direction is settled, refine it. Handle alignment, contrast and
   consistency directly. Surface at most five consequential decisions.
5. **Apply the design consistently.** Carry the choice through related screens,
   compact layouts, themes and transitions. Reuse shared roles and
   components. Avoid a styling dependency for a local change.
6. **Verify and hand off.** Check the changed path at the sizes and in the
   states that stress it. Compare with the accepted reference. Report what
   was proposed, rendered, exercised or left unverified. Keep editable
   sources for iterations and record the reason for accepted decisions.

## Taste defaults

- Separate selection, activity, attention and focus. Use one accent and
  purposeful status colors. Give each theme its own legible values,
  including high-contrast variants.
- Encode state in the primary mark or visualization first (color shift,
  label, micro-motion) instead of bolting warning icons onto calm visuals;
  match hover weight to surface density.
- Establish hierarchy with type, alignment and breathing room before
  adding borders. Keep intra-group spacing tighter than inter-group
  spacing, and balance visual weight across icons and text.
- Reserve space for changing readings and distinguish cold start,
  transient gaps and confirmed failure so live values never flicker.
- Tie motion to real events and state changes, with entry delays and
  cooldowns where appropriate. Idle screens stay still.
- Fit the platform's [design idiom](references/foundations.md#platform-idioms),
  navigation, focus behavior, menus and shortcuts. For native Mac
  engineering and preview mechanics use `native-mac-app` when available.
- Spend personality on a signature surface, meaningful illustration or
  brand gesture. A marketing page rarely needs more than one display face.
  Check empty, error, overflow and finished states as carefully as the
  main screen.

## Delivery

In a review, prioritize blockers, simple removals, structural changes and
polish. Address every point raised. For a visual change show comparable
before and after crops when available. For a build, name the exercised
states, remaining gaps and evidence. For a large change, offer an
[optional independent review](references/process.md#second-opinion).

Run the bundled contrast check from this skill's directory. It exits 1
when a pair misses the threshold.

```bash
python3 scripts/contrast.py "#5f5f64" "#ffffff"           # text, 4.5:1
python3 scripts/contrast.py --ui "#8a8a8f" "#f6f6f7"      # UI parts, 3:1
python3 scripts/contrast.py --base "#fff" "#5f5f64" "rgba(35,87,217,.12)"
```
