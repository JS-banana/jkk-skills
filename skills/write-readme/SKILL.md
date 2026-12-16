---
name: write-readme
description: >
  Create, review, rewrite, or polish a project's README, including product
  introductions, real interface demos, and bilingual READMEs, and keep a public
  repository's About description and topics consistent with it. Use for
  requests such as "帮我写 README", "优化 README", "完善仓库的 About 和 topics",
  or "make the README clearer". Not for general documentation generation or
  agent instructions such as AGENTS.md and CLAUDE.md.
license: MIT
---

# Write README

Help the intended reader understand the project, decide whether it fits, and
find a credible next step. A README is an entrance to the project; what belongs
there depends on its readers, not on how much the repository can document.

## Scope and Reference Routing

Respect the user's current scope and existing authorization. Reviews are
read-only. Apply requested edits directly; do not introduce a separate approval
gate for a rewrite already authorized. Publishing, committing, editing remote
repository settings, and opening a PR follow the user's instructions, not this
skill's invocation alone.

- For a new README, a rewrite, or structural feedback, read
  [Writing method](references/method.md).
- For layout, screenshots, demos, rendering previews, bilingual work, or a
  public repository's About description and topics, also read
  [Presentation](references/presentation.md).
- Before delivering a substantial change or audit, read
  [Review checks](references/review-rubric.md).
- Read [Badge rules](references/badges.md) only when badges are relevant.
- A small correction needs the existing content and its owning evidence, not
  every reference. Judge scope by meaning, not changed-line count.

## Working Method

1. **Understand the reader, style cues, and current page.** Read the existing
   README and related entry documents in full. Identify the primary reader's
   decision and next action; on a public repository with a user-facing product,
   tool, or showcase, assume a first-time visitor unless the repo primarily
   serves contributors. Check for accepted style cues—such as another README
   the user or organization already likes—before choosing tone and density.
   Preserve what the user has accepted; ask only when an unresolved audience,
   depth, or scope choice would materially change the result.
2. **Plan a minimal reading path.** Decide what stays, what moves to an
   existing document, what to omit, and how many visuals (and where) the page
   needs before inspecting every internal file or capturing screenshots.
   When the user has not asked for an exhaustive manual, start with the
   smallest entrance that covers what the project is, why it fits, how to try
   it, and where to go next; adding detail later is cheaper than cutting bloat.
3. **Verify only the facts the page needs.** Follow the planned claims to
   their owning source, manifests, docs, assets, and authoritative release or
   deployment sources. Distinguish implemented, released, and runtime-verified
   behavior; a successful build does not establish all three. Passing
   verification makes a claim eligible, not mandatory—keep qualifications close
   enough to prevent misunderstanding, and leave out detail that does not help
   the reader.
4. **Draft in reader order.** Lead with purpose and a suitable way to try the
   project. Use natural prose, concrete examples, and visual evidence where
   helpful. Choose sections around reader questions, not a template checklist.
5. **Verify the result.** Check facts and references, run the static helper
   for checks it covers, inspect final media files at full size, and check the
   rendered page—including the first screen at desktop and narrow widths—when
   presentation changed. On a public repository whose opening changed, also
   compare it with the About description and topics. Report consequential
   validation gaps honestly without implying full acceptance.
6. **Integrate feedback.** Reassess the affected composition when feedback is
   about density, repetition, or hierarchy. Preserve accepted areas and remove
   superseded fixes instead of accumulating patches.

## Evidence and Restraint

Never invent install methods, publication status, commands, integrations,
metrics, badges, screenshots, or support channels. Existing text is evidence to
check, not proof that a changeable fact is still current. Use user-provided
facts with their stated scope; ask or omit when uncertainty matters.

Preserve useful accurate information where it belongs, not automatically in the
README; [Writing method](references/method.md#select-before-collecting-deeply)
covers what to omit, move, or link instead. Do not turn one task's aesthetic
preferences into universal rules for all projects.

## Validation and Delivery

The [static helper](scripts/validate.py) runs with Python 3 and no dependencies.
Resolve its path from this skill's directory, not the project working directory:

```bash
python3 /path/to/write-readme/scripts/validate.py --readme /path/to/project/README.md
```

For edits, report the material changes, notable intentional omissions (and
where those details live), checks actually performed, and remaining
limitations. For audits, lead with actionable findings and source references.
Use scores only if requested; do not require a scorecard or ceremony for an
ordinary edit. A static pass is not proof of readability, rendering, external
links, factual accuracy, or successful installation.
