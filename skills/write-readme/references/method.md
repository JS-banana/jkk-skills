# Writing Method

## Start With the Reader's Next Action

Project technology is supporting evidence, not the primary layout selector.
Decide who the README mainly serves and what they should be able to do next.
Use the existing project and user request to infer this before asking questions.

| Reader's intent | Useful leading content | Usually linked elsewhere |
|---|---|---|
| Try a finished app | What it helps with, real interface, download or live entry, essential compatibility | Source setup, architecture, release procedure |
| Use a library or SDK | Concrete capability, supported install, smallest meaningful API example | Full API reference, advanced integration |
| Run a CLI | The command's job, installation, first useful invocation and result | Exhaustive flags, completion, uncommon troubleshooting |
| Self-host a service | What becomes available, prerequisites, deployment path, consequential data/auth constraints | Every environment option and operations procedure |
| Explore research, data, or a collection | Subject, scope, status, how to navigate or reproduce what exists | Detailed methodology, individual entries |
| Contribute across a repository | Project/package map and relevant development entry points | Per-package manuals and internal implementation detail |

These are priorities, not required sections or exclusive categories. For a
public repository with a live app, tool, or showcase, default to a first-time
visitor unless the repository clearly serves contributors or operators (for
example, a desktop app before its first downloadable release, or an internal
monorepo). Say what is available and provide that path; do not fabricate a
consumer installation experience.

When another README the user or organization already accepts is available, treat
it as the strongest cue for tone, density, and structure—prefer it over generic
defaults while keeping every claim grounded in the current repository.

## Select Before Collecting Deeply

Sketch the reading path before auditing every script and configuration file.
Broad up-front inspection creates pressure to include verified internals simply
because you spent effort checking them.

For each candidate piece of information, ask:

- Does it help this reader understand, decide, or start?
- Is it already conveyed by the introduction, visual, or another paragraph?
- Does it need to be visible here, or would a specific link serve better?
- Would omitting or moving it hide a condition that changes the reader's decision?

When the user has not asked for a thorough manual, default to the smallest
entrance that works: the core promise, one credible entry path, essential
limitations, and appropriate support/license information.

When the primary reader is not a maintainer, internal verification scripts, CI
sub-steps, build internals, and deployment mechanics belong in the codebase and
workflows. Omitting them from the README is not losing information, and you do
not need to create a new document merely to park them. Move extended user or
contributor material to a fitting existing document when one exists, and create
a new document only when the content genuinely merits one. Fix inbound links or
heading references affected by a move.

Do not erase qualifications that keep a promise accurate: importing items and
receiving completion updates, for example, do not by themselves justify claiming
complete two-way sync.

## Verify Only What the Page Claims

Start with the existing README, related docs, manifests, license, source entry
points, and assets needed by the planned reading path. Follow claims to their
owners rather than reading the entire repository without a purpose.

For current download, package, or hosted-service claims, check the authoritative
release or deployment source when available. A local package name does not prove
publication; the default branch may be ahead of the downloadable app. For
screenshots, compare the demonstrated version with what readers can obtain.
Explain meaningful uncertainty in the delivery, and keep public wording within
the evidence.

Do not execute installation, migrations, deployment, or destructive examples
merely to validate documentation. Use existing safe checks and the user's
scope; distinguish an inspected command from one actually run.

## Write in Reader Order

Compose the opening around the concrete job, then choose what helps the reader
trust and try it. A live link or download can be a finished app's quick start. A
library may need a code example near the top. Installation and quick start need
not be two separate sections when they describe the same path.

Use familiar, specific language. Explain a feature at the capability level—what
someone can do with it—and leave self-evident UI mechanics (buttons, drawers,
tabs, shortcuts) to the product unless omitting them blocks first use. Avoid
internal status reports, generic promotional adjectives, and invented community
or roadmap sections. Keep terminology consistent with the product. Match the
user's requested language, otherwise the existing README.

Each paragraph or bullet should have one coherent purpose; an item needing
several clauses usually carries detail the entrance does not need. Use lists for
parallel choices or steps and tables for actual comparisons or compact reference
maps; do not convert ordinary explanation into a feature inventory merely to
look organized. When a prose tour and a feature or coverage table describe the
same capabilities, merge them into one compact overview instead of keeping both.

Examples of editorial decisions (adapt the purpose, not the wording):

- A published app: lead with the live entry or download and a real use scene.
  Put compiler or release setup in development docs rather than making it the
  default installation.
- A library: show a verified minimal call instead of replacing the useful API
  example with a decorative hero or product slogan.
- A short launch caveat: "If the system blocks the first launch, see installation
  help" can link to the full explanation. One sentence does not benefit from a
  disclosure widget. Keep a consequential prerequisite directly visible.

## Interpret Feedback Before Editing

"Too repetitive" calls for choosing which occurrence does the job best, not
merely shortening every occurrence. "Too wordy" or "is all this necessary" calls
for cutting and merging at the section or item level—combining parallel lists,
folding short command notes into code comments, and dropping prose that repeats
the tagline or primary visual; after tightening, re-check for accidentally
dropped qualifications (such as platform differences) and cross-language parity.
"Too dense" may require separating topics, reducing emphasis and links, or
shortening a heading; fewer words crammed into one paragraph can make it worse.
"Too much like a manual" calls for changing content priority and cutting or
moving internal detail, not decorating the same instructions. "Images scattered
across sections" calls for consolidating essential views into the opening visual
unit (see [presentation](presentation.md)).

Identify what the user accepted, what failed, and what the next revision should
make observable. Apply a local edit for a local issue. For composition feedback,
review the related region as a whole and remove obsolete compensations, such as
an unnecessary table or disclosure. Reinspect the affected rendering instead of
repeating checks unrelated to the change.
