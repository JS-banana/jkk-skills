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

After a large build, a read-only review of the diff against the plan
catches what the builder's own captures miss: motion that still moves
under reduced motion, layout math off by an inset, copy whose numbers
count the wrong thing, contrast on tinted fills.

- **Give**: the diff range, the plan files, the invariants that must not
  break (save and dismiss rules, data rules), and what was verified in
  the running app.
- **Ask for**: a coverage table (each plan item done / partial / not
  done, with locations), then findings ranked by severity, each with how
  it happens, what else shares it, and a suggested fix.
- **Close**: verify each finding in code before fixing it; findings left
  unfixed go to the user with a reason; a second round reviews only the
  fix diff.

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
both themes before animating. A slice the user cannot see (shared tokens,
motion levels, a contrast fix) either ships with the first visible change
or is announced as invisible before the user tries a build.

Each slice ships with captures of both themes at narrow and wide sizes, the
relevant states, a quality-bar pass, contrast checks, keyboard checks, idle
cost for anything animated, and a short list of things for the user to try.

- **Comparisons**: before and after side by side, cropped to the changed
  element at 1:1. A downscaled full window hides a 20% color shift or a
  4pt change, and the user will say they see no difference.
- **Rarely used system settings** (reduced motion, increased contrast):
  route their handling through one place, review that no view bypasses
  it, and report the live look as unverified, unless capturing it costs
  little (web emulation, a simulator toggle). Changing a setting for the
  whole machine needs the user's consent.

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
- **macOS native apps**: run an isolated build against a separate data
  store seeded with synthetic items, and pass appearance through launch
  arguments rather than writing the user's preferences. Capture a window
  with `screencapture -l <windowID>` (look up the ID by process and
  window title; `-o` drops the shadow). For motion, record it with
  `screencapture -v -V 2 -l <windowID> clip.mov` and extract frames
  (`ffmpeg -i clip.mov -vf fps=30 f%03d.png`), or take a burst of stills
  when the screen may go static, since a static screen emits no frames. Drive the UI through
  accessibility actions, and post real mouse events (CGEvent) when the
  behavior depends on clicks, hovers, or drags: System Events
  `click at` is an accessibility press, not a click. Watch for an input
  method turning typed Latin letters into candidates (type digits),
  Stage Manager taking the window away, and a recording that silently
  keeps an old file because `screencapture` will not overwrite it. Warn the user that automation takes the foreground.
- **Desktop apps without automation**: ask the user for screenshots of the
  named states rather than describing them from code.
