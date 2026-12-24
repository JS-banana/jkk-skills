# Quality Bar

The rubric for shipping a UI change and for audits. Report blockers first,
and separate failures of meaning, access or operation from taste.

- **Hard checks** are the floor: standards, platform requirements, and
  defects that break meaning. A failure is a blocker; do not silently
  deviate.
- **Default checks** are this skill's neutral utility baseline. A miss is
  major when it causes visible inconsistency or a missing state, and minor
  when it is polish. The [design record](design-record.md) may overrule a
  default check with a stated reason; for subjective concerns, use
  [visual judgment](visual-judgment.md).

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
- Check [platform target sizes](foundations.md#platform-defaults).
  On the web, apply the 24×24 CSS px minimum with the applicable
  [WCAG 2.5.8 exceptions](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).
- Icon-only controls have an accessible name (4.1.2): `aria-label`,
  `accessibilityLabel`, `contentDescription`, `AutomationProperties.Name`.
- Honor increased contrast and reduced motion. Replace nonessential
  movement, including slides and shared-element transitions, with a
  fade or an instant change. Keep the same information and controls.

### Correct
- Test the relevant empty, loading, error, finished and overflow states.
  Reach the last item with each supported input, including when scroll
  indicators are hidden.
- A missing value may use a symbol such as “—” when the surrounding
  context explains it and assistive technology receives its meaning.
  Compare [zero, unknown and partial data](patterns.md#metrics-quotas-usage)
  across representations.
- Keep blocking errors and risks to data visible with a next step.
  An icon change alone is insufficient.
- After simplifying, verify the displaced commands and the way back.
  Check recovery if a saved option disappears.
- Check slow, failed and cancelled actions for premature success.
  Refreshing must preserve the reading position and active controls.
- Every supported theme—including increased contrast—renders legibly; no
  hard-coded color bypasses the theme.
- Make destructive consequences and scope clear. Provide a safe way
  out. Follow platform conventions and weigh intent and reversibility
  when choosing a default action. Leave it unset if needed to prevent
  accidental confirmation.

## Default Checks

### Meaning
- Use the same words and signals for equivalent states, matching the
  [design record](design-record.md)'s signal map. Keep selection, activity,
  focus and urgency distinguishable.
- Check the instant before an action. Can someone predict its target
  and the effect on other items?

### Hierarchy and information
- Give the main reading or action clear priority. A monitoring view may
  need no prominent button.
- Keep the main task clear when titles, controls or summaries repeat.
  Retain the context needed in a separate preview or panel.
- Check that equivalent controls behave consistently across screens and
  each setting describes what it changes.
- Icon-only commands remain understandable without hovering. Preserve
  the hit area and focus indicator when shrinking a glyph.

### Layout
- Check grouping at actual size with short and long values. Align edges to
  a few clear vertical lines, align comparable items, and center icons
  optically against text.
- Use consistent spacing and radii. Avoid nested boxes, doubled borders
  and shadows that compete with content.
- Check the width during a drawer or inspector transition for clipping.

### Typography
- Sizes, weights, line heights, and CJK setting follow
  [Typography](foundations.md#typography); two weights plus one emphasis
  weight per view unless the design record sets an editorial or display
  voice.
- Tabular figures for changing numbers.
- Deliberate truncation: middle for paths and IDs, end for titles; keep
  full text reachable via hover, focus, or tap/detail on touch platforms.

### Color
- Check the [palette](foundations.md#color) on the actual canvas,
  controls, charts and embedded content. Fix failing colors by role, and
  make sure a theme reaches every surface it claims (a near-white card on
  a tinted canvas reads as unthemed).
- Compare adjacent categories, status and brand colors in each theme.
  Check text on tinted, selected and hover backgrounds.

### Icons and imagery
- One icon family and stroke weight per surface; filled versus outline
  only when it means selected or active.
- Solid glyphs drawn smaller than open ones to balance optically.
- Parent icons at least as heavy as children; controls quieter than
  content.
- No emoji standing in for product icons; no stock-illustration clichés.

### Motion
- Review [motion](process.md#review-motion) at normal speed and through
  interruption. Check that data, input and focus survive. Avoid distracting
  motion near the caret or reading position.
- Use shared timing, delay brief loading indicators and stop decorative
  work while idle, hidden or occluded.

### Platform fit
- Windows, navigation, settings, menus, shortcuts, and control order
  follow platform conventions (see [Patterns](patterns.md)).
- Appearance follows the system unless the platform and product justify
  an override (see [Appearance](patterns.md#appearance-and-theming)).

### Copy
- Action labels name the outcome with a verb ("继续对话", "移入历史").
  Follow the [control choices](patterns.md#choosing-controls) for icons.
- Keep terms and unit spacing consistent within each locale. Avoid
  internal jargon.
- Warm or playful copy that states a fact ("3 done today", "all done")
  uses the right data semantic; check what the count actually counts.
- Chinese UI uses full-width punctuation and natural word order; mixed
  Chinese and Latin text stays readable.

## What Reads as Cheap

"Cheap" is rarely one big mistake; it is piled-on chrome, small
inconsistencies, or borrowed template clichés. Check what repeats, then
compare with one layer removed and keep only what aids recognition,
hierarchy or character.

- Borders around everything; cards inside cards; heavy drop shadows.
- Several solid accent blocks or multiple primary buttons competing in one
  view; rainbow accents, gradients on every surface, or decorative glow.
- Square-cornered slabs cut into rounded windows or beside rounded cards;
  radii and spacing that are almost—but not quite—the same.
- Mixed icon styles, sizes or stroke weights; tiny gray text for important
  information; walls of equal-weight text.
- Meaningless counts, duplicated controls, or labels that restate the
  obvious; animated decoration that never stops; spinners for instant work.
- Custom controls that drop platform behavior (focus, keyboard, menus).
- The generic template look: purple-blue gradient meshes, a centered hero
  over a dark mesh, three equal feature cards, glass on everything,
  gradient text, and buzzword copy ("Elevate", "Seamless", "Unleash").
