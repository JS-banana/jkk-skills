# Process

How to go from "it looks a bit off" to an agreed, built design. Scale it to
the change: a spacing fix needs Diagnose and the quality bar; a redesign
uses all of it.

## 1. Diagnose

1. **Capture** every affected screen as it really renders (see
   [Capture](#capture)) and read the code that draws it.
2. **Inventory** the visible elements: sizes, colors, weights, borders,
   states. Note duplicates and anything without a job.
3. **Classify** each finding as semantics, information, system fit, or
   finish, with evidence (file:line or screen region) and user impact.
4. **Map the user's points.** Every issue the user raised gets its root
   cause and the target state; none disappears into a summary.
5. **Prioritize**: blockers; quick wins that delete or unify; foundation and
   structure (tokens, layout, the signature surface); requested features;
   delight.

## 2. Brief

Before exploring, write five lines, then store the stable parts in the
[design record](design-record.md):

- Personality in three adjectives, plus one anti-reference.
- Primary user and their main job.
- References the user admires.
- Hard constraints: platform, performance, accessibility, brand mark.
- The one surface that should become the signature.

From each reference extract transferable traits (grouping, row anatomy,
control choice, spacing rhythm, materials, motion, copy tone), never assets.
Crop reference screenshots to the relevant panel.

## 3. Directions and Mockups

Mock up only when the decision is visual: identity, layout metaphor,
character, theme. Consistency fixes need no mockups.

- **Code prototypes** (HTML/CSS, SwiftUI previews, the app's own snapshot
  mode) rendered to PNG are accurate for layout and text. Prefer them.
- **Concept images** from an image model are fast for direction and
  character but not pixel-accurate. Generating them costs money and sends
  material to an outside service, so ask the user first. Another local
  agent CLI is reached through `$agent-dispatch`, which the user invokes.

Concept image brief:

```
Goal: concept images of <product> for the owner to choose a direction.
Concepts only, no product code.
Rules: write only in <out dir>; synthetic data only (<names to use>); do
not recreate existing characters, brands, or games; short, large UI text;
<platform> look; aspect <16:10>; check each image against its MUST items
and regenerate at most twice; at most <N> generations in total.
References: <file> for <what to take: layout | palette | character>; do
not copy anything else from it.
Design language: <roles + hex>, <type>, <radius>, <grid>; <signal map>.
Deliverables (fixed names):
 01-<name>.png: <content>. MUST: <checkable items>.
Final answer: one line per file; failed MUSTs and why; your recommendation
in three lines or fewer.
```

- Once a direction is approved, pass the approved image as the reference
  for the next ones so the set stays one family.
- For characters: a sheet of directions by states (idle, working, needs
  you, done, resting) with a 24px sample, then the chosen one in context.
- Review every image before showing it, and say where it departs from the
  spec ("the header is drawn taller than the real one").

## 4. Second Opinion

For large or taste-heavy changes, an independent view is worth it. Ask the
user first; dispatch through `$agent-dispatch`, which handles sealing your
own draft before others answer and sending identical input to each.

What is specific to design:

- **Fact pack**: product and boundaries, hard constraints, current facts
  including those the images do not show, the user's questions, and exact
  image file names (some agents cannot list directories). No conclusions of
  your own, no real user data.
- **Ask for**: the one thing to keep; positions with their costs; two or
  three alternatives for the key choice; the top three issues; one place
  where the user's idea deserves pushback; what only the user can decide.
- **Reconcile** in a table: source, adopted / partly / rejected, reason.
  Settle disputes with measurement ("the header is 28pt, not 44"), not
  authority.

## 5. Decide and Record

Present at most five decisions, each with options, a recommendation, and
the trade-off in one line. Anything with an objective answer is already
decided.

Record outcomes in the design record and wherever the project tracks work:
decisions with reasons, specs they overturn, compressed mockups (JPEG about
q82, under ~200KB each), and the implementation plan. Keep raw drafts and
prompts local unless the project wants them.

## 6. Implement and Verify

Slice work so each slice can be tried alone, usually: quick wins → states →
settings → tokens and theming → the signature surface → delight. For a
signature surface (mascot, hero), approve a static sheet at real sizes on
both themes before animating.

Each slice ships with captures of both themes at narrow and wide sizes, the
relevant states, a quality-bar pass, contrast checks, keyboard and
reduced-motion checks, idle cost for anything animated, and a short list of
things for the user to try.

### Capture

- **Web**: Playwright. `page.setViewportSize()` for widths;
  `page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce',
  contrast: 'more' })`; `page.screenshot({ path, fullPage: true })`.
- **SwiftUI**: `ImageRenderer` or the app's snapshot mode for offscreen
  renders; set `.environment(\.colorScheme, .dark)` and
  `.dynamicTypeSize(...)` per capture.
- **iOS Simulator**: `xcrun simctl ui booted appearance dark`,
  `xcrun simctl ui booted increase_contrast enabled`,
  `xcrun simctl io booted screenshot out.png`.
- **Android**: `adb shell cmd uimode night yes`,
  `adb shell settings put system font_scale 1.3`,
  `adb exec-out screencap -p > out.png`.
- **Desktop apps without automation**: ask the user for screenshots of the
  named states rather than describing them from code.
