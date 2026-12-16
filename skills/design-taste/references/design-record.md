# Project Design Record

The design record is the project layer of taste: what this product wants,
which signals mean what, and which choices are settled. It exists so that no
agent has to be told the same preference twice.

## Find or Create

- Look for an existing record first: a path named in `AGENTS.md` or
  `CLAUDE.md`, then `DESIGN.md`, `docs/design*.md`, or a decision log.
- If none exists and the work is more than a one-off fix, propose creating
  one. Create it only after the user agrees, in the place the project keeps
  durable docs that agents read.
- Add one line to the project's agent context file so every agent finds it,
  for example: `UI work: read DESIGN.md before changing any screen.`

## Template

Keep it under about a page. Fill what is known; leave a field out rather
than guessing.

```markdown
# Design Record

## Character
- Three adjectives: <calm, precise, warm>
- Anti-reference: <what it must not feel like>
- References: <product> for <trait>; <product> for <trait>

## System
- Platform and stack: <macOS SwiftUI / web React + Tailwind / ...>
- Tokens live in: <path>; components in: <path>
- Accent: <role name + value>; theme policy: <follow system / override because ...>

## Signal Map
| Signal | Meaning | Never used for |
| --- | --- | --- |
| Accent fill + weight | Selected | Activity |
| Steady amber dot | Needs the user | Decoration |

## Decisions
- D-01 <date>: <decision>. Why: <reason>. Overturns: <spec or none>.

## No-Go
- <things the owner rejected, or tried and reverted, with the reason>

## Corrections
- <date>: "<the owner's words>" -> rule: <what to do from now on>
```

## Keep It Alive

- Read it at the start of UI work; follow it over this skill's defaults.
- When the owner corrects a taste choice, add the correction as a rule in the
  same session. The same correction twice means the record was incomplete.
- When the owner says they tried something and undid it, add it to No-Go
  with their reason; do not propose it again.
- When a decision overturns an older one or a spec, update both in place.
- If a correction recurs across projects, it is a candidate for this skill's
  defaults; mention it to the user rather than changing the skill silently.
