# Quality Bar

The rubric for shipping a UI change and for audits. "Cheap" is rarely one
big mistake; it is many small inconsistencies.

- **Hard checks** are the floor: standards, platform requirements, and
  defects that break meaning. A failure is a blocker. No deviation.
- **Default checks** are this skill's taste. A miss is major when it is
  visible inconsistency or a missing state, minor when it is polish. The
  design record may overrule one with a stated reason.

## Hard Checks

### Perceivable
- Text contrast ≥ 4.5:1; large text (≥ 24px, or ≥ 18.5px bold) ≥ 3:1
  (WCAG 1.4.3). Apple platforms also allow 3:1 for bold text. Disabled
  controls, decoration, and logos are exempt.
- Text on a tinted fill (selected, hover, badge) is measured against the
  worst fill it sits on, usually accent text on an accent tint. Hover
  fills are exempt; the text on them is not.
- ≥ 3:1 against neighbors for anything needed to identify a control or its
  state: a control's only boundary, focus indicators, selection and check
  indicators, meaningful icons and chart marks (1.4.11). Decorative
  dividers are exempt.
- Color is never the only carrier of meaning (1.4.1): selection, status,
  errors, and links each have a second cue: text, shape, icon, or weight.
- Text never falls below the platform floor: macOS 10pt, iOS 11pt with
  Dynamic Type supported, Windows 12px regular or 14px semibold.
- Layouts survive larger text: user text-spacing overrides on the web
  (1.4.12), Dynamic Type on iOS, font scale on Android.

### Operable
- Every interactive element is reachable and usable by keyboard, with a
  visible focus indicator (2.4.7) that its container never hides (2.4.11).
- Targets meet the platform minimum: web 24×24 CSS px or the 2.5.8
  spacing exception; iOS 28×28pt; macOS 20×20pt; Android 48×48dp; Windows
  touch about 40×40 epx.
- Icon-only controls have an accessible name (4.1.2): `aria-label`,
  `accessibilityLabel`, `contentDescription`, `AutomationProperties.Name`.
- Reduced-motion and increased-contrast settings are honored. Under
  reduced motion, nothing that moves still moves: slides, offsets, and
  matched-geometry or shared-element moves become a fade or an instant
  change; a shorter duration is not enough.

### Correct
- Every surface defines empty, loading, error, and finished states, plus
  overflow, zero, and unknown data. No placeholder ("—", "N/A", lorem
  ipsum) ships to users; unknown values hide or explain themselves.
- Blocking or data-integrity failures stay visible in-page with a clear
  next step; never hide an error by swapping out a primary toolbar action
  icon.
- Hiding scrollbars never causes silent overflow truncation below the
  fold; full-load content remains discoverable.
- Changing values have reserved width; data updates and transient sample
  gaps cause no layout shift or flicker.
- Every supported theme renders every screen legibly, including
  high-contrast modes; no hard-coded color bypasses the theme.
- Destructive actions state consequence and scope, and the default choice
  is the safe one.

## Default Checks

### Meaning
- Each signal (color, glow, weight, motion, badge) means one thing
  product-wide, as listed in the design record's signal map.
- Decorative marks encode data or go.
- Status uses one vocabulary: same words, colors, and icons everywhere.

### Hierarchy and information
- Give the main reading or action clear priority. A monitoring view may
  need no prominent button.
- About three text levels per view: title, body, secondary.
- Remove redundant toggles, headings, helper paragraphs, repeated global
  filters and copied summaries. Keep context when a separate pane or
  preview needs it.
- Keep one chrome dialect across sibling screens, sheets, pickers and
  disclosure rows; keep every setting under the surface it actually
  governs.
- Icon-only commands remain understandable without hovering. Check that
  shrinking a glyph has preserved the target size and focus indicator.
- Counts, reorder controls and metrics appear only if they change what
  the user does.

### Layout
- Spacing comes from one scale; equal things get equal padding.
- In compact bars and readings, keep `icon < intra-group < inter-group`.
- Edges align to a few vertical lines; icons center optically on text.
- Group with proximity and fills; no box-in-box, no doubled borders.
- Radii come from one scale; nested corners are concentric where the
  platform does that.
- Toggling an inspector or drawer does not squeeze adjacent grid columns
  mid-transition.

### Typography
- Sizes, weights, line heights, and CJK setting follow Foundations ›
  Typography; two weights plus one emphasis weight per view.
- Tabular figures for changing numbers.
- Deliberate truncation: middle for paths and IDs, end for titles, full
  text on hover or focus.

### Color
- One accent; status colors for status only.
- Each theme tuned on its own per Foundations › Color, including
  high-contrast variants; no inverted brand colors and no hard-coded RGB
  literals in views.
- Multi-series and category colors stay perceptually distinct from one
  another and from adjacent brand or status colors on the same screen.
- Accent-colored text and icons use one accent-text role per theme; a
  failing pair is fixed in that role, not per view.
- A color theme reaches every surface it claims (canvas, cards, panels,
  inputs, calendar cells); a near-white card on a tinted canvas reads as
  unthemed.

### Icons and imagery
- One icon family and stroke weight per surface; filled versus outline
  only when it means selected or active.
- Solid glyphs drawn smaller than open ones to balance optically.
- Parent icons at least as heavy as children; controls quieter than
  content.
- No emoji standing in for product icons; no stock-illustration clichés.

### Motion
- Motion only for state change or direct feedback; idle screens are still.
- Durations and curves come from shared motion levels; no literal
  durations or transitions in views.
- Durations within the Foundations defaults; nothing animates near the
  caret or reading position.
- Intermediate frames preserve legibility. Reversing or interrupting the
  action keeps the latest data, input and focus. See the
  [motion review](process.md#review-motion).
- No decorative work while idle, hidden or occluded. Avoid redraws when
  the displayed value is unchanged.
- Loading indicators wait out short delays; skeletons only for page or
  panel loads.

### Platform fit
- Windows, navigation, settings, menus, shortcuts, and control order
  follow platform conventions (see Patterns).
- Appearance follows the system unless the platform and product justify
  an override (see Patterns › Appearance).

### Copy
- Action labels name the outcome with a verb ("继续对话", "移入历史").
  Follow the [control choices](patterns.md#choosing-controls) for icons.
- One term per concept across the whole product (no mixing synonyms or
  inconsistent unit spacing like `18 %` vs `18%`); no internal jargon in
  the UI.
- Warm or playful copy that states a fact ("3 done today", "all done")
  uses the right data semantic; check what the count actually counts.
- Chinese UI uses full-width punctuation and natural word order; mixed
  Chinese and Latin text stays readable.

## What Reads as Cheap

- Borders around everything; cards in cards; heavy drop shadows.
- Several solid accent blocks in one view: every selected segment, chip,
  and button filled.
- A square-cornered slab butted against a rounded window or beside
  rounded cards.
- Rainbow accents, gradients on every surface, glow as decoration.
- Three primary buttons in one view; tiny gray text for important
  information; walls of equal-weight text.
- Engineering-defensive clutter: permanent `ⓘ` badges on every clickable
  row, red `!` alarms bolted onto green charts, verbose `"Updating..."` or
  `"Sampling..."` text in tight chrome, detached `"Peak:"` captions or
  `≥` caveats on routine readings.
- Design dialect drift across screens: inconsistent modal confirm/close
  placement, bare and bordered pickers side by side, chevrons with
  conflicting behaviors, or gratuitous `^ v` reorder buttons on tiny
  fixed lists.
- Noisy gray hover slabs across compact glance popovers or mini-chart
  columns, and hidden scrollbars that silently cut off content below the
  fold.
- Mixed icon styles, sizes, and stroke weights.
- Meaningless counts, duplicated controls, labels that restate the obvious.
- Animated decoration that never stops; spinners for instant actions.
- Custom controls that miss platform behavior (focus, keyboard, menus).
- Radii and spacing that are almost, but not quite, the same.
- The generic template look: purple-blue gradient meshes, a centered hero
  over a dark mesh, three equal feature cards, glass on everything,
  gradient text, and copy like "Elevate", "Seamless", "Unleash".
