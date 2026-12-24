# From a reference to a working interface

Choose the parts that answer the current question. A correction with a
clear target can go straight from diagnosis to verification. Keep a
review read-only and use existing evidence before asking for new captures.

## Diagnose

- Identify the user's primary task, target platform idiom and the surface
  where they most often perform it. Start by naming what already works
  (restraint, signature details, working hierarchy) so later polish does
  not flatten the product's character. For a redesign, write a short
  working brief covering the intended character, an unwanted feel,
  constraints, reference traits and the one surface that should carry the
  identity.
- Observe the current flow. Include the state before and after an action,
  such as opening a detail pane while data refreshes. Look at the matching
  component and its callers. Record the version or build if the installed
  product and source differ.
- Audit for cross-surface dialect drift on products with multiple
  iterations: compare modal shells and confirm/close placement, sibling
  control chrome, icon slots, categorical color collisions, terminology
  and setting scopes across screens. Whenever a user points out one
  instance (a misplaced sheet button, noisy hover fill, redundant reorder
  arrow), sweep every sibling surface for the same pattern.
- Classify each symptom by meaning, information priority, platform fit or
  finish. Tie it to evidence such as a screen region or source location.
  Group repeated causes and keep each user concern traceable to a fix.

## Study a reference

Use the product the owner pointed to first. For an open-ended design,
use a relevant mature product or a platform example when it clarifies a
decision. A long competitor survey rarely helps a small change.

1. Match the task, layout width and information density. Inspect the live
   flow when authorized and available. Compare the initial view, one
   meaningful action and its result. Check what disappears when space
   shrinks. Keep existing accounts and settings intact, stop before
   authorization or destructive actions, and restore temporary navigation.
2. If direct inspection is unavailable, use supplied media or first-party
   examples. Label what these show. A still cannot establish motion, and a
   visible login button cannot establish the authentication mechanism.
3. Convert observations into decisions. Name the visible trait, the problem
   it solves here, what to adapt or omit, and the test that would prove
   the change helps. Borrow principles. Do not copy proprietary assets,
   recognizable characters or a whole screen.
4. Keep captures local and limited to the relevant area. Use synthetic
   content for proposals and external reviews. Remove private data from
   anything shared.

For example, an inspector may free the list from row-level action buttons.
Test whether users can still find the action, whether the list reflows
without moving the selected row out of view, and whether closing the
inspector restores focus. A narrow layout may need a detail screen instead.

## Reduce the interface

Walk the path once as a new user and once as a frequent user. For each
element ask what would become harder if it disappeared.

- **Keep** the main value or action and the context needed to interpret it.
  Check units, period, account, freshness and errors where relevant.
- **Combine** repeated titles, duplicate reading panels and controls that
  lead to the same result. Try one aligned group before giving each number
  its own card.
- **Reveal on demand** secondary settings, help and infrequent commands.
  Keep a discoverable route for touch, keyboard and assistive technology.
  Use [control choices](patterns.md#choosing-controls) to decide between an
  icon, a labeled action, an interactive row and a menu.
- **Test what remains.** Hide the explanations and try the primary task.
  If the scope, consequence or route is now unclear, restore the smallest
  useful label. Check first use, narrow width, long labels and changed data.

## Directions and mockups

Pick the lightest artifact that can resolve the decision.

| Decision | Useful evidence |
| --- | --- |
| Spacing, text or color | Matched crops at actual size, with a wider view for context |
| Navigation or disclosure | A short path through open, closed and constrained layouts with identical fixture data |
| Identity | Distinct silhouettes at their smallest size, then color and material in their actual placements |
| Timing or continuity | A playable transition with a clearly visible trigger and settled state |
| Native behavior | Exercise the isolated development app on the target platform |

For brand work, the owner's favorite object or animal can be a starting
point. A mark need not depict the feature list. If the name is open,
use a working label unless the user explicitly invokes `give-name`.
Vary silhouette, posture or expression before comparing finishes.
Contrast the small monochrome mark
with the full-color version beside real neighboring content. Once chosen,
record which details must survive simplification. Compare static poses in
light and dark before introducing motion. Animate only states the product
actually has.

Prefer the project's own preview path for product UI. A separate HTML,
SwiftUI or native drawing prototype can test a direction before building
it. Check the output yourself. Explain any departures from the intended
behavior, including simulated controls and links that only change pages.
A working renderer is evidence for its own output.

For authorized image generation, include these details in the brief.

- The asset, intended size, context, fixture content and output location.
- Each reference's role, such as palette, silhouette or style. Pass the
  approved image to later iterations when consistency matters.
- The distinguishing features, legibility requirements and exclusions.
  Use short, large UI text in concept images. Check the result against
  those requirements and correct a named defect before retrying.
- The requested variants and any agreed limit on generation. Return the
  useful candidates with the trade-off and a recommendation.

## Review motion

Describe the trigger, what moves, what stays anchored, the order of
changes, and the final state. Use the project's timing roles or the
[motion defaults](foundations.md#motion). For example, when a bar becomes
a ring beside a label, make room before revealing the ring. On the way
back, hide the ring before reclaiming the space.

1. Watch at normal speed. Does feedback start promptly? Can the next
   action begin without waiting? A preview movie can settle the intended
   feel. Record the implemented interaction separately for acceptance.
2. Inspect the first response, intermediate frames where elements share
   space, and the settled state. Step through the original frames around
   the risky instant. Look for overlaps, mid-transition grid column
   squeezes, duplicated labels, clipped content, transient zeroes or
   blinking live readings, focus jumps and a one-frame flash.
3. Reverse or interrupt the action midway, repeat it quickly, and let an
   update arrive while the view closes. Confirm the latest valid state
   wins and input, selection and scroll position survive as intended.
4. Replay the same path with reduced motion. Check that the final state
   and accessible feedback are equivalent. Verify that idle, hidden and
   resumed views perform only necessary work. A simulated preference or
   an offscreen render cannot establish real idle cost.

### Inspect a recording

When Python 3 and FFmpeg with `-fps_mode` are available, run the bundled
[frame extractor](../scripts/motion-frames.py) from the skill directory
on a trusted local clip. Choose a short
interval in seconds around the change and a **new** output directory.
The optional crop uses source pixels in width:height:left:top order.
Check the rectangle against the recording first.

```sh
python3 scripts/motion-frames.py clip.mov frames --start 1.2 --duration 0.30 --crop 320:180:40:80
```

Read the numbered sheets left to right, top to bottom. Inspect suspicious
`frame-*.png` files at 1:1. The command preserves the decoded frame
sequence in the interval, with no fixed-rate resampling. Frame numbers
are local to the extraction. For timing, use the original recording,
especially with variable frame rates. If the clip lacks the transition,
record it again. Without FFmpeg, step through the video in a player.

## Second opinion

Use a second agent only with permission. When requested and available,
`agent-dispatch` can keep the initial judgment independent. Supply the
same user questions, constraints, current facts, exact files and synthetic
captures to each reviewer. Withhold your own conclusions.

- For a direction, ask what to preserve, which trade-offs matter, the
  leading issues and one assumption to challenge. Compare differing
  recommendations against the same measurements and task.
- For implementation, give the diff range, accepted design, invariants
  and completed checks. Request coverage by location and rank remaining
  findings by harm. Verify them in code and on screen. Recheck only what
  changed and explain unresolved disagreements.

## Decide and implement

Use the [design record](design-record.md) for accepted decisions and
the existing project plan for execution. Proceed in small runnable
slices. Include foundations with a visible improvement when possible.
Explain invisible changes before the user tries them.

Check each affected state against the [quality bar](quality-bar.md).
Compare the same fixture at the same scale, theme and width. For a
redesign, include light and dark, high-contrast, narrow and wide, and
representative failure and overflow cases. Add contrast and keyboard
checks and the motion review when relevant. Also check daily-driver
frictions that static screenshots miss: pointer hover noise on compact
surfaces, scrollbar behavior with an external mouse or "always show"
preference, full-load overflow below the fold, and window or focus
handoff. Show the difference and label anything unverified. Avoid
changing machine-wide preferences without consent.

## Capture

Use the available, permitted tools. If automation takes the foreground,
warn the user. Choose a fresh output path and verify that the result
shows the intended window, state and time interval.

- **Web.** With Playwright use `page.setViewportSize()`,
  `page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce',
  contrast: 'more' })`, and `page.screenshot({ path, fullPage: true })`.
- **SwiftUI.** Render supported content using `ImageRenderer` or the app's
  snapshot mode. Set the color scheme per preview and vary Dynamic Type
  where supported.
- **iOS Simulator.** Use `xcrun simctl ui booted appearance dark`,
  `xcrun simctl ui booted increase_contrast enabled`, and
  `xcrun simctl io booted screenshot out.png` in an isolated simulator.
  Restore changed preferences.
- **Android.** Use `adb shell cmd uimode night yes` and
  `adb exec-out screencap -p > out.png` on an authorized test device.
  Restore changed preferences.
- **Native Mac.** Use `native-mac-app` verification guidance when
  available. Capture an isolated development window with fixture data.
  Use the actual pointer path for hover or drag. An accessibility press
  cannot establish pointer behavior. Check the focused window, Stage
  Manager and input method if a capture or typed value looks wrong.
- **When blocked.** Use existing captures or ask for the specific missing
  state. State which decisions the available evidence can support.
