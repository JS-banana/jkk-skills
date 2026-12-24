# Patterns

Default treatments for common surfaces: what reads as crafted, and how it
usually goes wrong. They are defaults, not law; the project's design record
wins, and a deviation needs a stated reason. Signal rules (selection, hover,
focus, dimming) live in [Foundations](foundations.md#state-signals).

## Choosing controls

Start with the task and what the user can recognize at a glance.

| Situation | Prefer | Check |
| --- | --- | --- |
| Familiar, frequent command in a clear scope | A platform symbol such as Add in a collection toolbar | Can someone predict what it adds without hovering? |
| The row and a button both open the same detail | One activatable row with a disclosure cue | Preserve keyboard activation and a way back. Keep separate row actions independent. |
| Infrequent commands on one item | A More menu on that item, with short verb labels | Keep the target unambiguous and the menu available to keyboard and touch users. |
| A visual choice such as list density | A small sample of the result inside each option | Show the selected state and give each sample a meaningful accessible name. |
| Dual-surface visibility (e.g. detail panel and compact bar) | One shared table with a conditional second column shown only when enabled and items > 1 | Enforce caps and non-empty guards inline instead of duplicating a second checklist. |
| Unknown action, competing scopes, permission, payment or deletion | A visible label naming the action and object | Show the target, consequence and recovery path before commitment. |

Keep the glyph optically balanced and its hit area large enough. Supply
an accessible action name and a tooltip with any shortcut on pointer
platforms. Never make a tooltip the only way to learn a consequence.
If two refresh actions affect different data, distinguish them by placement
and name or move one into its own scope. Avoid stacking permanent `ⓘ`
badges on every row of an already-clickable list; let row activation and
detail views carry methodology. Prefer a sensible fixed order over per-row
reorder arrows (`^ v`) or oversized pinned-item exceptions when item count
is small and stable.

## App Chrome (title bar / toolbar / header)

- Use the platform's toolbar layout. Keep the current location visible,
  add live context only when useful and group commands by scope.
- Keep one presentation style within a group (do not mix bare and
  bordered pickers side by side). Reserve width for live values and
  degrade constrained horizontal chrome in stages: tighten spacing first,
  shorten labels and units next, then collapse secondary groups while
  keeping the primary anchor intact. Never let temporary visual collapse
  halt the underlying data updates, and recheck focus and loading feedback
  after collapse.

## Sidebar and Navigation

- Quiet section headers: small, secondary color, add action at the end.
  Show a count only when the user acts on it.
- Selection and activity (running, waiting, unread) never share a channel:
  activity uses status dots, badges, or a connector light.
- Row actions appear on hover or focus, and stay visible on the selected row.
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
- Finished or archived items stay visible but recede (see dimming in
  Foundations), with a bulk "clear finished" action when they pile up.
- Truncate paths and IDs in the middle and titles at the end; show the full
  text on hover or focus.

## Detail Panels and Inspectors

- In a rounded window, a detail or editor panel either is the system
  inspector or floats as a card: inset from the window edges, in the same
  radius and shadow family as the other floating surfaces (input bar,
  popovers). A square slab cut out of the window edge reads as harsh.
- One visual language, behavior by job: short pickers stay native
  popovers that close on outside click; a long editing panel closes on
  outside click, Esc, or × without losing input (drafts persist, failed
  saves keep the panel open); a panel the user works alongside (drop
  targets, a day list) closes only explicitly.
- When the panel sits beside content, the content's width changes in the
  same transition as the panel, including when the panel's content type
  and width change; otherwise the panel seems to jump out. Wait for actual
  available width before increasing grid columns on close so adjacent
  cards never squeeze or truncate mid-animation.
- Flow inspector controls naturally from top to bottom in grouped
  sections (display/state, grouped actions, separated destructive card)
  rather than leaving an empty middle void with cramped footer icons.
- The side-by-side threshold counts the panel's insets, not just its
  width.

## Compact Overlays and Glance Panels

- Group sibling items inside one divided card with clear canvas-vs-card
  tonal separation rather than giving every item its own card or making a
  popover look like a shrunken opaque copy of the main window.
- Keep top chrome light: direct jump-to-app and refresh actions beat
  nested dropdown menus; keep configuration inside the main app.
- On pointer platforms, keep hover quiet inside compact glance cards and
  mini-charts (use press states and focal point callouts instead of gray
  hover blocks across every row).
- If scrollbars are hidden for visual calm, test maximum-load content to
  ensure lower sections are not silently truncated; use a tight bottom
  edge fade (~16–20pt) rather than a wide washout or a floating
  "scroll down" button.
- Small and medium glance cards or widgets focus on one decisive reading
  with clear scope; avoid nested containers, dense toolbars or tiny
  inline action buttons.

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
- Give each row a clear label and a trailing control. Keep icon slots and
  navigation cues consistent across groups (a disclosure chevron should
  not open a modal on one row and switch tabs on the next). Add a
  description only for a non-obvious effect, dependency or trade-off. Use
  segments or radio buttons for a few choices, switches for booleans and
  a stepper or field for numbers.
  Item editors (accounts, presets) get their own page, apart from global
  toggles. Never duplicate a system-wide setting.
- Keep scope honest: place each setting under the surface it actually
  governs. When a preference can be toggled from two surfaces (global
  settings and an item inspector), back both by one source of truth with
  bidirectional sync. When a global mode masks a local option (such as
  "icon only"), explain it inline with a quick way to turn the override
  off instead of silently changing unrelated settings.
- Apply immediately, validate inline, and confirm only destructive changes.
  Show a live preview for visual settings, kept on the same page as the
  options it previews.
- A settings page that feels crowded is usually heavy, not tight: several
  solid selected segments plus outlined swatches. Use a tint with accent
  text for selection, group related rows, and keep one solid accent area
  at most.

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

- One status vocabulary for the whole product (for example idle, running,
  needs you, done, failed, ended), each a fixed word, color, and icon,
  recorded in the design record's signal map.
- Encode state into the primary visual element first (chart stroke or bar
  color, subtle terminal pulse, mark posture) instead of bolting red `!`
  alarm icons onto a calm-colored visualization; keep the non-color cue
  (numeric threshold, label or on-demand detail) intact.
- Motion only while something is in progress or at an active critical
  threshold. "Needs you" is steady, not blinking.
- When several items can need attention, a summary ("1 needs you · 2
  running") that jumps to the next item by priority beats scanning.

## Metrics, Quotas, Usage

- Each number has one semantic everywhere: if a budget shows "remaining" in
  one place, it never shows "used" in another. Pick the one users reason
  in, and record it.
- Keep pinned readings and their periods stable. Without a chosen order,
  surface a limiting value when it changes the user's next action.
- Pair threshold colors with a number and an additional cue. Mark a stale
  value with its observation time. Never silently substitute a different
  period, account or zero for a missing value.
- Keep primary scanning slots clean: place methodology footnotes, `≥`/`~`
  qualifiers and per-row `ⓘ` explanations in details unless they change
  the user's immediate action. Global filters belong once at global scope,
  never duplicated inside individual card headers.
- Use digits for exact readings, aligned bars for comparison and short
  trends for change over time. Label peaks or hovered points directly on
  the mark (clamped inside the plot bounds so edge labels never clip)
  rather than adding a separate `"Peak:"` metadata row. Hide redundant
  axis gridlines on simple bar charts, enforce spacing on dense axis
  labels, and avoid zero-value clutter or orphan legend rows. A ring
  needs a visible track, readable value and scope. Show units and
  distinguish estimates from actual amounts.

## Empty, Loading, Error, Finished

- **Empty**: what this place is for and one primary action, placed near
  the optical center (about 40% down) rather than pinned to the top. One
  shared component across pages, so every empty page gets the same
  care. Personality is welcome when it stays calm: a symbol effect once
  on appear and on hover, never looping; warm copy (time of day); still
  under reduced motion. Any fact the copy states must be true.
- **Loading**: nothing for very short waits, then a skeleton matching the
  final layout; spinners only for indeterminate background work; a progress
  value for long work.
- **Error**: what failed, why if known, how to fix it, and a retry. No stack
  traces in the main UI.
- **Finished** (a process, session, or job ended): what happened (outcome,
  duration, source) and the next actions in clear priority. Never a blank
  void.

## Dialogs and Confirmation

- Title the dialog with the action; the body states the consequence and its
  scope ("Ends the session and 2 running tasks").
- Follow the platform's confirmation and dismiss placement consistently
  across every dialog and sheet in the product (for example trailing
  bottom-right actions with Return/Esc on desktop; bottom primary bar or
  consistent sheet header on mobile and mini-programs).
- The default button is the safe one; button order follows the platform.
- Prefer undo or soft delete over confirmation.

## Forms

- Visible labels, never placeholder-only. Mark the rarer case: optional or
  required, whichever is fewer.
- Validate on blur and place the message under the field in plain language.
- Prefill what can be inferred.

## Onboarding

- Detect instead of asking: installed tools, existing projects, permissions.
- One primary action, with readiness shown as found, missing, or needs
  setup, each with a next step.

## Landing Pages

- One message per section. Show the real product (screenshot or recording),
  not stock art.
- Few, decisive type steps; one display face at most; generous whitespace;
  neutral base plus one accent.
- Social proof only if real. No layout shift; optimized images.

## Dashboards

- Top-line numbers first, each with its comparison (previous period or
  target).
- Sparklines in dense views; no 3D; consistent units and decimals.

## Characters and Mascots

- Preserve the chosen silhouette and expression in the smallest placement.
  Check both themes and any monochrome treatment in context.
- Map micro-gestures to real product events (open, loading, fresh update,
  alert, wake) following [event-driven micro-motion](foundations.md#motion):
  keep the resting pose identical to the static mark, add cooldowns and
  entry delays, run zero idle timers, honor reduced motion and make an
  optional companion easy to hide.
