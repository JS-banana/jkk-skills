# Review Checks

Review the result against the reader's task. These checks support judgment;
they are not a required section list or a default numerical scorecard.

## Content and Restraint

- The opening explains a concrete purpose and the intended reader has an honest
  next step: download, use, deploy, explore, or contribute as appropriate.
- Claims and examples have evidence. Source capability, release availability,
  and observed runtime behavior are not conflated. Important limitations are
  findable where they qualify a promise.
- **Maintainer and UI-tour tests**: If you removed maintainer/ops paragraphs
  and self-evident UI walk-throughs (buttons, drawers, and details obvious on
  first use), would a first-time visitor lose anything needed to decide or
  start? Unless the primary audience is contributors, trim or relocate what
  fails these tests.
- Each section earns its place. Repeated ideas, duplicate overview/inventory
  lists, and duplicate visuals have been consolidated; compared with the
  previous accepted version, newly added blocks answer new questions rather
  than inflating length.
- Changes preserve accepted content and layout where the user wanted them kept.
  Referenced guides and language variants stay aligned in counts, links,
  images, and qualifications. On a public
  repository, the About description and topics agree with the opening (see
  [Repository Facade](presentation.md#repository-facade)).

## Reading and Presentation

For presentation work, inspect the rendered result using the guidance in
[presentation](presentation.md). Check the body as well as the opening:

- Does the first screen show name, purpose, primary action, and a legible
  primary visual at both desktop and narrow widths?
- Can a reader scan the main groups and find how to start?
- Does each paragraph have a coherent topic, with distinct topics separated?
- Do headings, emphasis, links, and whitespace convey priority without
  competing, and do feature lists avoid mirroring product navigation as
  redundant deep links?
- Are visuals concentrated near the opening rather than scattered through the
  body, with each panel understandable at its shown size?
- Are short instructions directly readable, with disclosures reserved for
  genuinely substantial optional material?
- Does the narrow layout remain readable without overflow, awkward CJK or
  table-column wraps, or link walls?

An attractive hero does not establish that the whole page works. A shorter file
does not guarantee lower reading effort, and a longer file does not guarantee
completeness.

## Static Checks and Their Limits

Run [the helper](../scripts/validate.py) against the actual README path when
useful, using its resolved absolute script path regardless of working directory.
It performs conservative offline checks on a supported subset of local
Markdown/HTML links, anchors, and common structural issues; it does not fetch
remote URLs, prove factual claims, execute examples, or render GitHub.

Fix definite errors and judge warnings in context—an intentional template
example, plain-text code block, or deliberate badge treatment is not
automatically a defect. Do not delete useful content merely to silence a
heuristic, and manually verify destinations or syntax outside the helper's
coverage (see the docstring in `scripts/validate.py` for exact parser bounds).
When maintaining this skill itself, run `validate.py --skill` and
[the CLI regression tests](../scripts/test_validate.py).

## Report What Was Established

For an audit, lead with actionable findings, locations, consequences, and
focused recommendations. For an edit, state what changed, notable intentional
omissions (and where those details live), how it was checked, and material work
still unverified. Distinguish local preview from target-host verification, and
inspected commands from executed ones.

Do not add a score, grade, long checklist, or unsupported-facts inventory to
every response. If a scored comparison is requested, define criteria
appropriate to the reader and keep evidence failures explicit; a total cannot
compensate for fabricated claims, exposed private data, or a broken essential
entry path.
