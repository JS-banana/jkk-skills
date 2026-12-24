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

Follow the requested outcome. “How could we polish this?” asks for a
review. “Polish this screen and verify it” authorizes implementation.

| Request | Scope and reading |
| --- | --- |
| Review or consistency audit | Stay read-only. [Diagnose](references/process.md#diagnose) the flow and check the [quality bar](references/quality-bar.md). |
| Clear fix | Use the relevant [pattern](references/patterns.md). Follow the existing system and verify the affected states. |
| New UI, redesign or open-ended polish | Use [visual judgment](references/visual-judgment.md) to set a direction, the [process](references/process.md) to compare it and [foundations](references/foundations.md) for platform conventions and missing tokens. |
| Icon, character or mockup | Compare [directions in context](references/process.md#directions-and-mockups). Keep previews separate until implementation is requested. |
| Animation or changing data | Read [motion](references/foundations.md#motion) and [inspect the transition](references/process.md#review-motion). |
| Design handoff | Update the [design record](references/design-record.md) within scope. Separate decisions, proposals and evidence. |

Continue through routine choices within the authorized scope. Ask before
creating a new design record, using an external image service or seeking
an independent agent review unless already authorized. Follow the user's
instructions for commits and publication.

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
2. **Explain the cause.** Name what works and what competes with the
   user's task. For subjective feedback, [compare the relationships](references/visual-judgment.md)
   at actual size. Check related screens for the same cause.
3. **Subtract before styling.** Keep the main action and the context
   needed to interpret it. [Move or combine](references/process.md#reduce-the-interface)
   secondary controls and verify the original tasks remain possible.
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

- Set hierarchy with type, alignment and space. Balance icons against text.
- Give selection, activity, urgency and focus distinct cues. Check each
  theme in context, including increased contrast.
- Keep the reading position steady as data changes. Tie feedback to real
  outcomes and let idle screens rest.
- Follow [platform conventions](references/foundations.md#platform-idioms)
  for navigation, focus and input. Use `native-mac-app` for Mac engineering
  and preview mechanics when available.
- Give the product a recognizable detail where people will notice it
  without interrupting the task. Carry that care into less common states.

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
