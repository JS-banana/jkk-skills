# Foundations

Defaults that give a project a credible floor when it has none. Order of
preference: the project's own tokens, then the platform's semantic system,
then the fallback values here. Values marked *convention* have no standard
behind them; keep them unless the design record says otherwise.

## Platform Defaults

| | Web | macOS | iOS | Android | Windows |
| --- | --- | --- | --- | --- | --- |
| Body text | 14–16px (convention) | 13pt | 17pt, Dynamic Type | 14–16sp (M3 body) | 14px Segoe UI Variable |
| Smallest text | 12px (convention) | 10pt (HIG); 11pt preferred | 11pt | 11sp (M3 label small) | 12px regular, 14px semibold |
| Target size | 24×24 CSS px minimum | 28×28pt default, 20×20 minimum | 44×44pt default, 28×28 minimum | 48×48dp | ~40×40 epx for touch |
| Color source | tokens below | system semantic colors | system semantic colors | M3 color roles, dynamic color | theme resources |
| Appearance | follow `color-scheme` | follow system | follow system | offer Light / Dark / System default | follow system; Light / Dark / Use system setting if offered |
| Contrast setting | `prefers-contrast`, `forced-colors` | Increase Contrast | Increase Contrast | M3 medium/high contrast | contrast themes |
| Radius | scale below | concentric, continuous corners | concentric, continuous corners | M3 shape scale | 4px controls, 8px windows and overlays |

Mini-programs and embedded apps inherit their host mobile platform's
type and touch minimums while reserving space for host chrome.

### Platform Idioms

- **Native desktop.** Use platform menus, shortcuts, window controls and
  pointer-first density (inline inspectors, hover and context commands).
  On Mac let system materials distinguish chrome from content and keep
  focus visible as people resize panes and switch windows.
- **Web.** Preserve reading order, keyboard focus and link/URL
  shareability across narrow to ultrawide viewports. Support pointer and
  touch without assuming hover.
- **Mobile.** Keep primary actions within thumb reach. Follow native
  navigation transitions (tab bars, bottom sheets, edge-swipe back),
  safe areas and Dynamic Type or font scaling.
- **Mini-programs and embedded apps.** Leave room for the host capsule
  and safe areas, avoid duplicate navigation bars, rely on the host's
  native pickers, half-sheets and payment flows, and keep primary actions
  clear of the software keyboard and bottom bar.

## Color

Name colors by role. Prefer system semantic colors on Apple platforms,
Material roles on Android and theme resources on Windows. Define custom
brand or data colors centrally with variants for supported appearances.
Never hard-code colors in views.

For web or custom drawing, use the palette below as a starting point.
Check each foreground on its actual background with `scripts/contrast.py`.

| Role | Light | Dark | Use |
| --- | --- | --- | --- |
| `canvas` | `#FFFFFF` | `#121214` | Window and page background |
| `surface` | `#F6F6F7` | `#18181B` | Sidebars, secondary panels |
| `elevated` | `#FFFFFF` + stroke | `#1F1F23` | Cards, popovers, sheets |
| `fill.hover` | `rgba(0,0,0,.04)` | `rgba(255,255,255,.05)` | Hover background |
| `fill.pressed` | `rgba(0,0,0,.08)` | `rgba(255,255,255,.09)` | Pressed background |
| `fill.selected` | accent @ 12% | accent @ 18% | Selected background (needs a second cue) |
| `stroke.subtle` | `#E6E6E9` | `rgba(255,255,255,.08)` | Decorative dividers |
| `stroke.control` | `#8A8A8F` | `rgba(255,255,255,.35)` | A control's only visible boundary |
| `text.primary` | `#1D1D1F` | `#ECECEF` | Titles, body |
| `text.secondary` | `#5F5F64` | `#A1A1AA` | Metadata, descriptions, placeholders |
| `text.disabled` | `#A1A1A6` | `#6B6B73` | Disabled controls only |
| `accent` | `#2357D9` | `#6B9BFF` | Primary action, focus, links, selection cue |
| `accent.text` | `#2357D9` | `#6B9BFF` | Accent-colored text and icons, including on `fill.selected` |
| `on.accent` | `#FFFFFF` | `#0B1020` | Text on an accent fill |
| `status.success` | `#1A7D44` | `#4CC38A` | Done, healthy |
| `status.active` | `#0B7A83` | `#5FD4DC` | Running, in progress |
| `status.attention` | `#A35700` | `#F5B04C` | Needs the user |
| `status.danger` | `#D1362F` | `#FF6B63` | Error, destructive |

When no brand palette is set, use one primary accent and reserve status
colors for status. Check accent text on its actual tint and hover fills,
adjusting lightness to improve contrast against each background. Dark
themes use a dark gray canvas rather than pure black and off-white text
rather than pure white (unless a media-canvas or OLED design record calls
for true black). Test light, dark and increased contrast separately.

Compare chart series with each other and with nearby brand and status
colors. Include both tiny marks and large filled areas. Add direct labels,
shapes or patterns where color carries meaning. Give embedded editors and
terminals a palette per theme, including cursor, selection and ANSI colors.
Answer terminal color queries with the active palette.

## State Signals

Each state gets its own channel, and none relies on color alone:

- **Hover and press.** Highlight a row when it helps target a command.
  In a compact chart, highlight the point under the pointer. Make
  actions discoverable without hover, keep press feedback immediate and
  provide keyboard and touch access to the same information.
- **Selected**: either `fill.selected` *plus* a non-color cue (a 2–3px
  accent leading bar, a checkmark, or a filled icon), or a solid accent
  fill with `on.accent` text. A soft fill alone sits near 1.2:1 against
  its neighbors and fails WCAG 1.4.1. Text on the soft fill uses
  `accent.text`.
- **Focus**: a visible ring of at least 2px in `accent`, 3:1 against what
  surrounds it, never clipped by its container.
- **Activity** (running, unread, needs you): status dots, badges, or text
  in status colors, never the selection channel.
- **Finished or archived but still openable**: recede by role, not opacity:
  the title moves to `text.secondary` and the icon may fade, while
  metadata keeps its color. All text stays at 4.5:1 or more.
- **Disabled**: `text.disabled` and no hover; it is exempt from contrast.

## Typography

- **Families**: system first for application chrome and utilities
  (expressive or editorial surfaces may pair a display or serif face
  recorded in the design record). Web stack `system-ui, -apple-system,
  "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei",
  "Noto Sans SC", sans-serif`; mono `ui-monospace, "SF Mono", "JetBrains
  Mono", Menlo, monospace`.
- **Platform styles**: macOS text styles (`.body` 13pt, `.callout`,
  `.subheadline`, `.headline`, `.title3`...; no Dynamic Type); iOS Dynamic
  Type styles only; Android M3 type scale in sp; Windows type ramp
  (Caption 12, Body 14, Subtitle 20, Title 28).
- **Web scale** (convention): 12 · 13 · 14 · 16 · 20 · 24 · 32 · 40px.
  Headings line height 1.2–1.3; Latin body 1.5; CJK body 1.6–1.75 (inside
  the 1.5–2.0 range of W3C jlreq).
- **Weights**: regular, medium, semibold; bold is reserved for clear
  hierarchy and avoided in dense CJK. Avoid ultralight, thin, and light
  for UI text.
- **CJK**: no added letter spacing in body text; no synthesized bold.
- **Numbers**: tabular figures for anything that updates live
  (`font-variant-numeric: tabular-nums`, `.monospacedDigit()`).

## Space, Size, Radius

- **Spacing** (convention): 2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64. Row
  padding 8–12, card padding 16–20, section gaps 24–32.
- **Row heights** (convention): compact 28–32, regular 36–44, two-line
  52–60 (pt/px); never below the platform target size for touch.
- **Radius** (web, convention): 4 chips, 6 controls, 10 cards and rows, 14
  panels and popovers, 20 sheets. On Apple platforms keep nested corners
  concentric (inner = outer − padding; SwiftUI `ConcentricRectangle`). On
  Windows use the platform's 4 and 8.
- **Grouping.** Use proximity for a phrase and aligned columns for
  comparison. Reserve room for changing digits at the group boundary
  so the value stays visually attached to its label.
- **Icons**: 12 inline meta, 16 rows and buttons, 20 primary navigation,
  24 toolbar or hero; strokes about 1.5px at 16–20. On a 24 grid a circle
  spans 20, a square 18; solid full-bleed glyphs drop one step smaller.

## Elevation and Materials

Prefer fills and spacing to shadows; shadows are for floating layers.

- Light popover: `0 1px 2px rgba(0,0,0,.08), 0 8px 24px rgba(0,0,0,.12)`.
- Dark popover: `elevated` fill, `stroke.subtle` border, `0 8px 24px
  rgba(0,0,0,.40)`.
- System materials (macOS vibrancy, Windows Mica) go on long-lived window
  backgrounds, once per window, and must still read when they fall back to
  a solid color.
- No glow except on something genuinely live.

## Motion

- **Levels**: define motion once and name it by job: hover feedback,
  in-place state change, layout change (content moves or reflows), and an
  edge slide. Views use the levels, never literal durations, so reduced
  motion and tuning live in one place.
- **Durations** (NN/g; convention): about 100ms for direct feedback,
  200–300ms for show, hide, and expand, up to 400ms for large layout
  moves; exits a little shorter than entrances. Platforms have their own
  tokens: M3 short 50–200 / medium 250–400ms; Windows 167 / 250 / 333ms.
- **Easing** (M3): standard `cubic-bezier(.2,0,0,1)`, enter
  `cubic-bezier(0,0,0,1)`, exit `cubic-bezier(.3,0,1,1)`. Springs for
  direct manipulation.
- **Reduced motion**: replace movement with a fade or an instant change,
  inside the motion levels, so transitions (slide, move) and matched
  geometry degrade too. Layout changes complete instantly; in-place
  changes may keep a short fade.
- **Continuity.** Identify the stable anchor before moving anything.
  Keep the target and focus reachable. Make space before inserting content,
  reverse the sequence on dismissal and accept new input mid-transition.
  Reflow before an opening panel squeezes the grid. On close, wait for
  usable width before restoring columns.
- **Live values.** Leave optional readings out until available. Give a
  required reading a stable slot and a loading state. During a brief gap,
  retain a value only if its source, scope and baseline still match and
  its age is acceptable for the task. Never plot a held value as a fresh
  sample. Only interpolate comparable readings. On a reset, account
  switch or expiry, immediately show the new value or its absence.
- **Feedback.** Acknowledge input immediately. Delay busy indicators for
  short waits and combine frequent updates. Show success only after the
  promised action completes. Preserve the outcome under reduced motion.
  Stop decorative timers when idle or hidden and skip missed animations
  on return. [Review the transition](process.md#review-motion).

## Implementation Starters

**Web** (`light-dark()` resolves from each element's color scheme, so the
override works whichever theme the system uses; Baseline since 2024):

```css
:root {
  color-scheme: light dark;
  --canvas: light-dark(#ffffff, #121214);
  --surface: light-dark(#f6f6f7, #18181b);
  --text: light-dark(#1d1d1f, #ececef);
  --text-2: light-dark(#5f5f64, #a1a1aa);
  --accent: light-dark(#2357d9, #6b9bff);
  --radius-control: 6px; --radius-card: 10px;
  --ease: cubic-bezier(.2, 0, 0, 1);
}
:root[data-theme="light"] { color-scheme: light; }
:root[data-theme="dark"] { color-scheme: dark; }
```

Add `<meta name="color-scheme" content="light dark">` to avoid a flash on
load. Map these variables into Tailwind or the component library's theme;
components never use raw palette classes.

**Apple**: system semantic colors first; brand roles as asset-catalog
color sets with Any and Dark appearances, named by role (`BrandAccent`,
`StatusAttention`) and reached through one `Theme` type. Leave
`NSApp.appearance` unset unless the app has an explicit appearance setting.

**Android**: Material 3 theme with dynamic color where the brand allows,
`DayNight` themes, and the M3 contrast variants.

**Windows**: WinUI theme resources (`TextFillColorPrimaryBrush`,
`ControlCornerRadius`) rather than literal colors, so contrast themes work.
