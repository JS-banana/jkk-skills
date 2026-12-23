---
name: give-name
description: >
  Manual-only naming for companies, brands, products, services, projects,
  repositories, packages, websites, communities, publications, events, and
  naming systems. Use only when the user explicitly invokes $give-name
  (or /give-name). Create or change a name, explore abstract naming
  directions, name something from a favorite image, object, mascot, or logo,
  compare or validate candidates, develop Chinese/English counterparts, or
  explain a chosen name. Excludes logo production and routine code identifiers.
license: MIT
disable-model-invocation: true
---

# Give Name

Give a thing a name it can grow into. Start with what should endure. A name can
describe the work, evoke how it feels, or simply come from an image the owner
loves. Explore distinct directions, then test the names before recommending one.

## Load Rules

- For a tiny internal codename, use this file only unless the user asks for
  research or validation.
- For new directions or names, read
  [Creative Territories](references/creative-territories.md).
- For a full run, comparison, or validation, read
  [Evaluation](references/evaluation.md).
- For validation and before recommending public, long-lived, or commercial
  names, read [Clearance](references/clearance.md).
- For any cross-language work, read
  [Cross-Language Naming](references/cross-language.md).

## Choose the Branch

- **Create** names from a Brief through to a recommendation.
- **Expand** an initial idea or an existing Brief. If the user is choosing
  imagery or mood, offer a few distinct directions and stop there. If they
  want more names, return a fresh longlist within the directions still in play.
- **Compare** the supplied candidates using the same evidence and criteria.
  Explain the tradeoffs.
- **Validate** one candidate's provenance, pronunciation, collisions, and
  relevant namespaces. Keep comparisons and validation to the supplied names
  unless the user requests alternatives.
- **System** work starts once the parent identity and member roles are clear.
  Design a naming family around them.
- **Explain** a selected name in an origin story, tagline, or README copy
  after verifying provenance.

## Workflow

1. Lock the Brief.
   - Identify the Naming Subject: what is being named, where the name appears,
     who must say or type it, and how long it should last.
   - State the positioning or job in one sentence, the desired and rejected
     feelings, target languages/markets, existing parent names, and hard
     constraints such as package syntax, domain needs, length, or legal scope.
   - For a rename, distinguish what still fits from what the old name gets
     wrong. Separate the enduring experience from features likely to change.
     A subtitle or short description can carry the current feature list.
   - Rank the three criteria that matter most for this subject. Infer from
     available project evidence; ask only for an unknown that would reverse the
     direction.
   - Completion: the subject, audience, context, stakes, top criteria, and hard
     constraints are explicit, with consequential assumptions labeled.

2. Map the Landscape for public name generation or requested research.
   - Use live research to find category patterns, close competitors, crowded
     word families, and conventions worth following or breaking.
   - Treat competitor names as boundary evidence, never as a style template.
   - A conversation about visual taste alone can stay with the user's
     preferences. Resume research when forming public name candidates.

3. Open Territories.
   - When the user dislikes literal names, expects the scope to grow, or
     already likes a motif, consider
     [starting from an image](references/creative-territories.md#start-with-an-image).
     A chosen image can inspire several ways of naming the same thing.
   - For a broad public search, explore 4-7 distinct Territories internally.
     Narrow the search when the user has already picked a direction. Honor
     a specific motif without asking the user to choose it again.
   - Keep each direction distinct in imagery, feeling, or construction.
     Record what the user liked and rejected before the next round.

4. Build the Longlist before judging it.
   - Generate within each Territory independently. In a full public run, try
     at least three structurally different candidates per Territory before
     evaluation. In deep mode, explore 20 or more raw candidates. Respect a
     narrower request.
   - Record each candidate's Territory, construction type, provenance class,
     intended pronunciation, and one-line rationale.
   - Do not announce a favorite while generating. Show the user the useful
     range, not every discarded fragment.
   - Check for repeated roots, suffixes, or fashionable patterns. Keep a
     shared root when it is an explicit part of the Brief.

5. Run the Kill Screen.
   - Read `references/evaluation.md`.
   - Remove candidates with subject mismatch, likely reading or spelling
     failure, false provenance, unwanted meaning, category imitation,
     restrictive scope, or an obvious live collision.
   - Keep a compact reject log. Do not rescue a weak name with a long story.
   - Completion: every survivor passes all hard gates; unknowns remain labeled
     instead of being scored as safe.

6. Preflight the provisional Shortlist.
   - Read `references/clearance.md` and search only as deeply as the subject's
     stakes require.
   - For coined names, distinguish intended pronunciation from likely first
     readings. For cross-language names, apply `references/cross-language.md`.
   - When a visual identity matters, test the
     [name and image](references/evaluation.md#names-and-images) separately
     and together.
   - Timestamp dynamic evidence. Never equate an empty exact-match search with
     availability or legal clearance.
   - Completion: each finalist is labeled `no obvious blocker`, `crowded`,
     `blocker`, or `unknown`, with evidence and scope.

7. Recommend with tradeoffs.
   - Return one lead and up to two alternatives that represent meaningfully
     different choices, not spelling variants.
   - Explain what each gains and sacrifices against the ranked Brief criteria.
   - Include pronunciation, provenance, fit, risk, realistic written forms,
     and the next validation step. Use a weighted score only when the Brief
     supplies meaningful weights; never hide judgment behind fake precision.
   - Completion: the user can choose, reject a Territory, or request another
     round without reconstructing the reasoning.

## Rules

- Separate **source** from **story**. Say `derived from` only for an attested
  derivation; otherwise say `inspired by`, `coined from`, or `brand-assigned`.
- No naming style is universally superior. Descriptive, suggestive,
  metaphorical, arbitrary, and coined names trade clarity, distinction,
  extensibility, and protectability differently.
- Foreign roots do not automatically make a name premium, technical, or
  tasteful. Verify the language and use it only when the Brief earns it.
- A Chinese counterpart is not automatically a translation. It may be a direct
  carryover, transliteration, semantic rendering, phono-semantic recreation, or
  independent parallel name.
- Keep the user's stated preferences distinct from your interpretation of
  them. Liking an animal silhouette does not commit the user to its name.
- Write the polished origin story or naming system only after selection unless
  the user explicitly asks to explore those artifacts early.

## Output

For a direction-only round, show two or three contrasting ideas in concrete
terms. With a single chosen image, explore its details instead. Ask only a
question that would change the next round. When asked for names now, provide
them in the same response. For each image-inspired finalist, show the detail
behind the name and how it would read beside a short description.

For a full run, include the following where relevant.

1. Brief and consequential assumptions
2. Landscape and avoid zones when researched
3. Territory map
4. Shortlist with provenance, pronunciation, rationale, and risk
5. Lead recommendation plus distinct alternatives
6. Reject log and next validation steps

For Compare, Validate, System, or Explain branches, return only the sections
needed for that branch.
