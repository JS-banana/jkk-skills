# Project Design Record

Keep a short record of what the owner chose, why it matters and how to
recognize it in the finished product. One page is usually enough.

## Find or create

Look in the project's agent guidance, design docs, implementation plan
and decision log. Reuse the place the next agent will actually read. If
work will span iterations and there is no record, offer to create one
with the owner's agreement. When authorized, link to it from the project's
agent instructions. A read-only review can return proposed entries in chat.

## Template

Use only the sections the project needs. Link to existing specifications
and capture locations. Avoid copying an entire plan into this record.

```markdown
# Design record

## Character and references
- The user needs to <task> on <surface>.
- Preserve <qualities>. Avoid <unwanted effect>.
- In <reference and state> we observed <trait>. Adopt <decision> because
  <user benefit>. Omit <inapplicable detail>.

## System
- <Platform and stack>, <token and component paths>, <theme policy>.
- <Accent role and value>, <native controls or interaction conventions>.

| Signal | Meaning | Never used for |
| --- | --- | --- |
| Accent fill + weight | Selected | Activity |
| Steady amber dot | Needs attention | Decoration |

## Decisions
| Status | Choice and reason | Scope and evidence |
| --- | --- | --- |
| Approved | <what to preserve and why> | <surfaces and approved reference> |
| Proposed | <one unresolved choice> | <what would settle it> |
| Rejected | <what was tried and why it failed> | <where this applies> |

## Handoff
- Edit <source> with <fixture>. Reproduce with <command or steps>.
- Check <interaction and states> at <size and theme>.
- Verified <build and observation>. Still unverified <behavior>.
```

## Keep it useful

- Capture the owner's correction and its reason. Approval of a silhouette
  settles that choice only. Colors, behavior and implementation may still
  be open. Keep approval separate from verification.
- When a decision changes, replace the obsolete rule in the affected spec.
  Keep the reason for a rejected approach so it does not return next time.
  A recurring choice across projects can be proposed as a general default.
- For repeatable visual work keep the editable source, inputs and replay
  steps beside the accepted preview or in the owner's agreed workspace.
  Include the target size, appearance and motion trigger when relevant.
  Generated assets need their brief, reference roles and selected output.
  Keep raw drafts and prompts local unless requested. Never depend on
  a temporary directory, a chat-only path or private screenshots for a
  repository handoff.
- Use small, sanitized review copies for routine discussion. Preserve
  original resolution for pixel comparisons and timing for animation.
  Confirm a future reader can follow the links and reproduce the result.
