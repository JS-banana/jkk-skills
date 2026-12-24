# Patterns

Use the project's design record first. See [Foundations](foundations.md#state-signals)
for hover, focus, selection and activity.

## Choosing controls

Start with the task and what the user can recognize at a glance.

| Situation | Prefer | Check |
| --- | --- | --- |
| Familiar, frequent command in a clear scope | A platform symbol such as Add in a collection toolbar | Can someone predict what it adds without hovering? |
| The row and a button both open the same detail | One activatable row with a disclosure cue | Preserve keyboard activation and a way back. Keep separate row actions independent. |
| Infrequent commands on one item | A More menu on that item, with short verb labels | Keep the target unambiguous and the menu available to keyboard and touch users. |
| A visual choice such as list density | A small sample of the result inside each option | Show the selected state and give each sample a meaningful accessible name. |
| The same items can appear in several places | Group choices by item. Use columns when people compare destinations. | Hide a choice only when no decision remains. If a saved selection becomes unavailable, keep a way to recover even with one option left. |
| Unknown action, competing scopes, permission, payment or deletion | A visible label naming the action and object | Show the target, consequence and recovery path before commitment. |

Keep the glyph optically balanced and its hit area large enough. Supply
an accessible action name and a tooltip with any shortcut on pointer
platforms. Never make a tooltip the only way to learn a consequence.
Distinguish similar commands with different scopes by placement and name.
Keep long explanations in the row's detail when the row already opens it,
but keep decision-critical terms (such as price, limits, or cancellation
rules) visible before selection.
Offer sorting or reordering when order matters to the task.

## App Chrome (title bar / toolbar / header)

- Use the platform's toolbar layout. Keep the current location visible,
  add live context only when useful and group commands by scope.
- Group peer commands consistently. As space shrinks, tighten gaps,
  shorten familiar labels, then move secondary actions to an accessible
  menu. Keep the primary action reachable. Check focus and loading
  feedback as controls collapse and return. Preserve user choices.

## Sidebar and Navigation

- Quiet section headers: small, secondary color, add action at the end.
  Show a count only when the user acts on it.
- Selection and activity (running, waiting, unread) never share a channel:
  activity uses status dots, badges, or a connector light.
- Reveal secondary actions on hover or focus where appropriate. Keep
  an obvious route on touch devices and for the selected row.
- Decorative lines (tree connectors, rails) carry state or stay hairline
  neutral.
- A parent level reads at least as strong as its children.
- Keep global controls in predictable positions. Changing the number of
  lines in a nearby status message must not push Settings up or down.
- Prefer native selection. If drawing it yourself, preserve keyboard
  navigation, focus and the accessible selection state.
- Sidebar size reads against the content beside it: weigh row text,
  icon, and row height against the page title and the sidebar's width,
  not against the system default alone.

## Lists and Rows

- Fixed leading icon slot; title on line one; metadata on line two in
  secondary color; trailing value right-aligned in tabular figures.
- Finished or archived items stay visible but recede (see
  [State Signals](foundations.md#state-signals)), with a bulk "clear
  finished" action when they pile up.
- Truncate paths and IDs in the middle and titles at the end; keep the
  full text reachable on hover, focus, or tap/detail on touch platforms.

## Detail Panels and Inspectors

- In a rounded window, a secondary detail or inspector panel either uses
  a native split/inspector pane or floats as an inset card in the same
  radius and shadow family as other floating surfaces (input bar,
  popovers). Avoid a square slab cut awkwardly into a rounded window edge.
- One visual language, behavior by job: short pickers stay native
  popovers that close on outside click; a long editing panel closes on
  outside click, Esc, or × without losing input (drafts persist, failed
  saves keep the panel open); a panel the user works alongside (drop
  targets, a day list) closes only explicitly.
- Let adjacent content reflow with the panel. Include its insets in
  the width needed to sit side by side.
- Group controls with their targets. Separate destructive actions.
  Avoid crowding unrelated commands into a footer.

## Compact Overlays and Glance Panels

- Decide what someone needs to learn at a glance. Keep the main reading
  and its scope together. Group comparable items with spacing or dividers.
- Make the frequent action direct. Open the relevant detail with the
  selected item and filters intact when more space is needed.
- Prefer native scrolling. If the edge hides content, use a partial row
  or a short fade only while more remains. Check that the last item is
  discoverable and reachable with each supported input method.

## Settings

- **macOS**: a Settings window opened from the app menu with ⌘, (no
  toolbar settings button), or a clean grouped settings view when a
  menu-bar-only app manages its own window. Several panes switch through
  a toolbar that marks the current one; the title follows the pane;
  minimize and zoom are disabled; reopening restores the last pane.
- **Windows**: a full-page Settings item at the foot of the navigation
  pane; one scrolling column up to about 1000px wide; settings cards with
  controls at the trailing edge.
- **iOS and Android**: an in-app settings screen of grouped rows.
- **Web**: a settings route; left navigation for several groups, a content
  column around 640–720px (convention).
- Match the control to the choice. Use switches for independent
  booleans and single selection for mutually exclusive options. Explain
  limits or replacements before they take effect.
- Keep global preferences together and item-specific choices near the
  item. If two paths edit the same preference, use one source of truth.
  Explain global overrides inline and let users reach the controlling
  setting without losing their local choice.
- Use consistent labels, trailing controls and navigation cues. Add a
  description only for a non-obvious effect. Apply reversible changes
  immediately, validate inline and preview appearance choices in context.

## Appearance and Theming

- Follow the system appearance by default, and design both themes from the
  same roles; never derive one by inverting the other.
- **Apple platforms**: no app-specific appearance setting (HIG); people
  think the app is broken when it ignores the system choice. Exceptions
  need a reason in the design record: immersive media may be dark-only,
  and content-centric professional tools (terminals, editors, readers) may
  offer System / Light / Dark for their content.
- **Android and Windows**: offering Light / Dark / System is the platform
  norm, with System as the default.
- **Web**: follow `prefers-color-scheme`; a manual override is fine for
  apps people live in, defaulting to System.
- Color themes beyond light and dark (warm paper, sage, graphite) are a
  whole look: accent, canvas, surfaces, and any texture change together.
  Prefer a few complete themes over independent axes that multiply into
  combinations. Texture belongs on the canvas, never under text; surfaces
  take a light tint of the theme instead.
- Embedded content (terminal, code, charts, web views) gets a palette per
  theme. Say where third-party content adapts only after a restart.
- Test increased-contrast or high-contrast modes as well.

## Status and Activity

- Use consistent words and cues for the same state. Integrate warnings
  into the affected item with a visible label, symbol or shape that
  remains clear without color, hover or motion. Put the cause and
  recovery nearby when action is needed.
- Keep ongoing attention cues steady until resolved instead of pulsing or
  blinking. Reserve brief motion for transitions, and when several items
  need attention, offer a summary that leads to the next one.

## Metrics, Quotas, Usage

- Keep scope, units and direction clear (for example, whether a bar or
  percentage shows remaining or used). Preserve a pinned period or
  account when unavailable. Never silently substitute another.
- Keep estimates, bounds and partial totals distinguishable at a glance.
  “At least 12” and “12” convey different facts. Move the calculation
  method into details. Show observation time for stale data.
- Distinguish zero, missing and partial values across labels, charts,
  accessible descriptions and exports. Leave a gap for an unknown
  interval. Avoid averages with mismatched coverage.
- Use digits for exact values, aligned bars for comparison and trends
  for change. Label a key point directly when it fits. Test both ends
  of the plot for clipping. A ring needs a track, value and scope.

## Empty, Loading, Error, Finished

- **Empty.** Show the purpose and next step. Distinguish a first visit
  from a filter with no matches. Offer to clear the filter in place.
- **Loading.** Preserve useful content. Use a skeleton when the layout
  is known, a progress value when measurable and a spinner otherwise.
- **Error.** Show what failed, why if known and a way to recover, in
  plain language without raw stack traces.
- **Finished.** State the outcome, including any partial failure, and
  give the most useful next action priority.

## Dialogs and Confirmation

- Name the action, its scope and consequences. Prefer undo when possible.
- Use the platform's button roles, ordering and dismissal conventions
  consistently for comparable flows. Make cancellation clear and guard
  against accidental confirmation by keyboard.

## Forms

- Visible labels, never placeholder-only. Mark the rarer case: optional or
  required, whichever is fewer.
- Validate after the user edits a field (on blur or submit) rather than
  on initial focus, and place the message under the field in plain
  language.
- Prefill what can be inferred.

## Onboarding

- Detect instead of asking: installed tools, existing projects, permissions.
- One primary action, with readiness shown as found, missing, or needs
  setup, each with a next step.

## Landing Pages

- Give each section a purpose. Use a real product moment to support
  the main claim. Include social proof only when genuine.
- Match the type and imagery to the intended character. Keep the next
  action clear as assets load and the layout narrows.

## Dashboards

- Top-line numbers first, each with its comparison (previous period or
  target).
- Sparklines in dense views; no 3D; consistent units and decimals.

## Characters and Mascots

- Preserve the chosen silhouette and expression in the smallest placement.
  Check both themes and any monochrome treatment in context.
- Let a brief response to a real event carry personality. Return to
  the recognizable resting pose, keep the reading area clear and make
  an optional companion easy to hide. See [motion](foundations.md#motion).
