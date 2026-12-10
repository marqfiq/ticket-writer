# Ticket templates

Use the template that matches the ticket type. Sections marked **(required)** stay even when short. Drop any other section that would only hold filler. Headings use `##` so they survive conversion to every tracker; the readiness checker recognizes these names and common synonyms.

Put this HTML comment on the first line of the body. It is invisible once rendered and lets the checker and the GitHub Action identify the type:

```
<!-- ticket-writer: type=feature -->
```

Valid types: `feature`, `bug`, `task`, `spike`, `epic`.

Use `- [ ]` checkboxes for acceptance criteria in trackers that render them (GitHub, GitLab, Linear, Jira with Markdown input). Use plain bullets elsewhere.

---

## Feature

Title: `<Verb> <specific change>`, e.g. "Add weekly repeat option to retros"

```markdown
<!-- ticket-writer: type=feature -->
## Why (required)
<Who has the problem, what it costs them, what changes when this ships. 2 to 4 sentences.>

## What (required)
<The change in plain language. What the user can do afterwards that they cannot do now.>

## Decisions (required)
| Decision | Choice | Source |
|---|---|---|
| <question in a few words> | <the answer> | requester / assumed / team convention / existing behavior |

## Acceptance criteria (required)
- [ ] <Observable outcome for the main path>
- [ ] <Edge, empty or failure state and what the user sees>
- [ ] <Interaction with existing behavior that must keep working or must change>
- [ ] <Permission rule, enforced on the server>

## Out of scope
- <Things explicitly not included, including options the requester rejected>

## Implementation notes
- `<path/verified/in/session>`: <why it matters, e.g. "existing notification pattern to follow">
- Suggested approach (suggestion, not a decision): <...>
- Suggested reviewers: <only if found in CODEOWNERS or history>

## Test plan
- <Happy path check>
- <Edge case check>
- <Regression check on the existing behavior named above>

## Open questions
- [blocking] <question> (owner: <name if known>)
- [non-blocking] <question>

## Notes for the implementer (required)
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
```

---

## Bug

Title: `Fix <symptom> when <condition>`, e.g. "Fix duplicate invoice emails when payment retries"

```markdown
<!-- ticket-writer: type=bug -->
## Summary (required)
<One or two sentences: what is broken, for whom, since when if known.>

## Steps to reproduce (required)
1. <step>
2. <step>
3. <step>

## Expected behavior (required)
<What should happen.>

## Actual behavior (required)
<What happens instead. Include the error message verbatim if there is one. Redact secrets and personal data.>

## Environment
- Version / commit / deploy: <...>
- Platform, browser, plan, account type: <...>
- Frequency: always / intermittent (<rate if known>)

## Impact
<Who is affected and how badly. Workarounds users rely on.>

## Decisions
| Decision | Choice | Source |
|---|---|---|
| Repair data affected while the bug was live? | <...> | <...> |

## Acceptance criteria (required)
- [ ] Following the steps above produces the expected behavior
- [ ] <Related edge case>
- [ ] A regression test covers this case

## Implementation notes
- Suspected cause (unverified unless stated): <...>
- `<path/verified/in/session>`: <why it matters>
- Related: <links to similar issues, recent deploys, logs you actually found>

## Test plan
- <How to verify the fix>
- <What else to regression test>

## Open questions
- [blocking] <...>

## Notes for the implementer (required)
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
```

---

## Task (chores, tech debt, upgrades, refactors)

Title: `<Verb> <thing>`, e.g. "Upgrade Postgres client from 14 to 16"

```markdown
<!-- ticket-writer: type=task -->
## Why (required)
<Why this matters now. Risk of not doing it.>

## What (required)
<The change. Name what stays the same.>

## Done when (required)
- [ ] <Verifiable completion condition>
- [ ] <Behavior that must stay identical, and how we prove it>

## Implementation notes
- `<path>`: <why it matters>

## Risks and rollback
- <What could go wrong, how to undo it>

## Test plan
- <...>

## Open questions
- <...>

## Notes for the implementer (required)
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
```

---

## Spike

Title: `Investigate <question>`, e.g. "Investigate whether we can move PDF generation off the API servers"

```markdown
<!-- ticket-writer: type=spike -->
## Question (required)
<The one question this spike answers.>

## Why (required)
<The decision this informs and who makes it.>

## Timebox (required)
<e.g. 2 days. Stop and report at the timebox even if unfinished.>

## Approach
- <What to try or compare>

## Deliverable (required)
<Recommendation doc / prototype branch / comparison table / go or no-go, and where it goes.>

## Out of scope
- <Building the real thing; anything beyond the question>

## Open questions
- <...>
```

---

## Epic

Title: `<Outcome>`, e.g. "Let teams run recurring retros without manual setup"

```markdown
<!-- ticket-writer: type=epic -->
## Goal (required)
<The outcome in one or two sentences.>

## Why now (required)
<What changed, what it costs to wait.>

## Success measures (required)
- <How we will know it worked. Observable or measurable.>

## Scope (required)
1. <First slice that delivers value on its own>
2. <Next slice>
3. <...>

## Decisions
| Decision | Choice | Source |
|---|---|---|

## Out of scope
- <...>

## Open questions
- [blocking] <...>
```

---

## Tracker formatting notes

- **Jira:** title goes in Summary. If the tool accepts Markdown, send Markdown. If it needs wiki markup or ADF, convert (`##` becomes `h2.`, `- [ ]` becomes `* ( )` or a plain bullet). Keep the type comment out of Jira; use a label `ticket-writer` instead if the team wants tracking.
- **Linear, GitHub, GitLab, Shortcut:** Markdown as written.
- **Azure DevOps:** description is HTML. Convert headings to `<h2>` and lists to `<ul>`. Put acceptance criteria in the Acceptance Criteria field when the process template has one.
