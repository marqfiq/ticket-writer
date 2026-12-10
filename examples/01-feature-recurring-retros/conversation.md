# Example 1: one line in, a ready feature ticket out

All examples use **Huddle**, a fictional team retrospective app (React front end, Firebase back end). File paths refer to that fictional codebase.

## What the user typed

> /ticket-writer let teams make retros repeat weekly or every 2 weeks

## What the agent did before asking anything

- Searched the tracker for "repeat", "recurring", "schedule". Found nothing open.
- Read `functions/src/retros/createRetro.ts` (how retros are created and which checks run), `functions/src/billing/limits.ts` (free tier allows 5 retros a month), and `web/src/features/notifications/` (the existing in-app notice pattern).
- Noticed retros have a `facilitatorId` and that facilitators can leave a team.
- Checked CODEOWNERS: `functions/src/retros/` is owned by `@huddle/core`.

## The questions it asked

```
Before I write this up, 4 decisions that will change how this gets built:

1. Can an existing retro be set to repeat, or only new ones?
   a) Any retro, including existing ones (recommended: the settings screen already edits existing retros)
   b) Only when creating a new retro

2. If the person who set up the repeat leaves the team, what happens?
   a) Keep repeating; ownership moves to the team owner (recommended)
   b) Stop repeating and notify the team
   c) Stop silently

3. Free-tier team at its 5-retro limit when the next repeat is due:
   a) Skip it and show a notice until someone dismisses it (recommended: matches the existing notice pattern)
   b) Create it anyway
   c) Skip silently

4. Title for generated retros:
   a) Same title as the original, with the new date appended: "Sprint Retro - Dec 14, 2026" (recommended)
   b) Let the user set a title pattern

Reply like "1a 2a 3a 4a", or "skip" to accept my recommendations.
```

## The user's reply

> 1a 2a 3a 4a. also only team admins should be able to turn it on

## The ticket

See [ticket.md](ticket.md). The readiness checker output:

```
$ python3 skills/ticket-writer/scripts/check_ticket.py examples/01-feature-recurring-retros/ticket.md
Ticket readiness: 100/100  READY
```

## Why this example

This mirrors an experiment where the same feature was implemented by a coding agent from four versions of a ticket. The one-line version shipped something that worked but made several decisions nobody asked for, including skipping retros silently at the plan limit. The questions above are the kind that changed the outcome most, and most of them were decisions the requester had not realized they needed to make.
