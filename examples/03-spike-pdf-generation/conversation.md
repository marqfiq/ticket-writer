# Example 3: a spike with a real question and a real deadline

## What the user typed

> /ticket-writer quick: spike on moving pdf export to a background job, it keeps timing out

## What happened

The user said "quick", so the agent used quick mode: a short investigation, at most one question.

- It found the export route (`functions/src/export/pdf.ts`) and two recent latency alerts that mention it.
- The one question it asked: "What decision should this spike feed, and when?" with options "sprint planning Dec 16 (recommended: next planning date on the team calendar)" and "no deadline".
- The user answered "a".

Everything else (timebox, deliverable format) was filled from the team's convention doc, which says spikes default to 2 days and end with a decision doc in `docs/decisions/`.

See [ticket.md](ticket.md).
