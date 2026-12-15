# Presentation and Real Media

Treat layout as part of reading. Preserve the project's recognizable identity
and the user's accepted areas. Work within the target renderer's capabilities;
GitHub Markdown is not a custom website with arbitrary CSS.

## Hierarchy and Reading Rhythm

The first view should establish the name, purpose, and a credible next action.
A logo and centered header can suit an established visual identity; plain
Markdown can do the same job. For apps, sites, and showcases, check whether the
repository already has an existing icon, logo, or cover visual before skipping a
lightweight identity mark, rather than inventing new branding as a side effect
of README work.

Make the body as deliberate as the opening. Use short, informative headings and
coherent paragraphs, with space separating different purposes. Judge line length
and density in the rendered result, including a narrow viewport; a source-line
or character limit cannot guarantee readable paragraphs.

Use emphasis to identify what matters, not to highlight every feature name.
Avoid switching repeatedly among bold text, inline code, links, and callouts in
ordinary prose. File types and app names do not automatically need code styling.
Give supplementary links a quiet, specific destination; place one after a
paragraph when inline links interrupt the explanation.

Use ordinary prose for explanation, lists for parallel facts or real sequences,
and tables for comparisons or compact reference maps. Keep table key columns
short (such as top-level directories or short labels); when entries are long
file paths, code symbols, or sentences, use a bulleted list so narrow viewports
do not crush or hide adjacent columns. Headings already create grouping; extra
rules, cards, badges, or emoji need a reason. These elements are independent
choices, not a style package that must be adopted all at once.

A short useful caveat should remain a short sentence. Use details/summary only
for substantial optional material that belongs on the same page. Essential
requirements and the primary try/install path stay visible. If information has
a better home in a guide, link there instead of creating a hidden mini-manual.
A table of contents is useful only when the page's length and navigation need it.

When asked to research open-source conventions, inspect comparable projects
with similar readers and distribution. Borrow the reason a pattern works, not
its ornaments. Do not rely on an unattributed survey or frozen popularity/line
counts as evidence for a universal style rule.

## Select a Visual With a Job

For visual products, default to one primary demonstration area near the opening.
Choose a screenshot when readers need to see the interface, and a short demo
when the interaction is what explains the product. An additional image should
answer a different important question; do not include every asset produced.
CLI output, a diagram, or a minimal code example may be the better evidence for
other projects. Do not force media into an already clear README.

Use informative alternative text and a size that keeps the interface legible
without dominating the page. Check animation pacing, looping, first-frame
usefulness, and file weight. The adjacent prose must still explain the value
without requiring someone to watch the animation.

Prefer stable repository assets or the project's established media hosting.
Verify relative paths and linked remote assets. Dark/light variants are useful
when available and necessary, not mandatory. Remove only newly produced assets
that have become unused; check references before deleting existing files.

## Capture Real Product Evidence

When media creation is authorized and useful:

- Establish what version and configuration will be shown and how they relate to
  the distributed product. A source build can demonstrate implemented UI but
  does not prove acceptance of a particular released binary.
- Choose one representative workflow with believable sample content. Prefer
  an isolated demo account or library so recording does not expose or alter
  personal data. Do not enable real external integrations just to fill a shot.
- Capture actual application states using available supported tools. Never
  present a generated mockup or redrawn UI as a real screenshot. Identify a
  prototype or illustration when one is intentionally requested.
- Keep private data out of published assets and inspect the final files, not
  just the capture command's success. Distinguish a continuous recording from
  an animation assembled from real operation frames when relevant.
- Track temporary app/system changes and restore what was changed. Follow the
  environment's permission rules; do not disable protections or change unrelated
  settings to obtain a cleaner shot. Clean up only task-owned temporary data.

Retain useful capture provenance in a suitable ignored working location or an
existing asset record, without adding operational logs to the public README.
If capture is blocked, report the missing evidence rather than substituting a
fabricated interface or calling unfinished media complete.

## Render Where It Will Be Read

For a substantial presentation change, inspect the complete page at its intended
renderer and at a representative narrow width. Look beyond the hero: check topic
grouping, long paragraphs, heading weight, table wrapping, inline-link clutter,
and page ending. Verify any interactive HTML introduced, such as disclosures,
and meaningful media states. Check dark mode if the change adds theme-dependent
assets.

For public GitHub repositories, tools such as `gh api /markdown -f mode=markdown`
can approximate GitHub's HTML output and sanitization without publishing; avoid
`mode=gfm` for READMEs (it applies comment-style hard line breaks), pair the
output with GitHub-like Markdown CSS to inspect layout, and avoid sending
unpublished private text to external APIs. A local preview can approximate
layout, but cannot prove the target host's CSS, HTML sanitization, or anchor
behavior. State that boundary when using a fallback. Do not publish just to
obtain a preview. If tools are unavailable, inspect the source and disclose
that visual rendering remains unverified.

## Bilingual Pages

Create a second language version only when requested or already part of the
project. Keep the primary README in its audience's language, with symmetrical
language links near the top of each version. Keep factual scope, install paths,
badge scope notes, and links aligned; write naturally in each language rather
than forcing identical sentence structures. When a translated README links to a
product, live site, or documentation that only exists in another language, note
that language expectation near the link. Report any translation left stale by
the change.

## Repository Facade

On a public repository, visitors meet the README together with the About
description, website link, topics, and published media. When the work changes
the project's entrance, or the user asks about these settings, check them as
one surface:

- The About description says what the README opening says, in a sentence or
  two. When the README has language versions, the description can carry the
  same languages, leading with the default README's language.
- Topics name what people would search for: the problem, platform, and main
  technologies. Drop vague or inaccurate ones.
- The website field points to the live entry when one exists.
- Screenshots and demos look like the released product: no debug panels, dev
  badges, or test and personal data. Neither the media nor the README exposes
  internal admin paths or staging URLs.

Read the current values with
`gh repo view --json description,homepageUrl,repositoryTopics`. Changing them
with `gh repo edit` (`--description`, `--homepage`, `--add-topic`,
`--remove-topic`) edits public remote settings: unless the user asked for that
change, list the proposed values in the delivery for confirmation instead of
applying them.
