# Example 5: checking an existing ticket before handing it to an agent

## What the user typed

> /ticket-writer is HUD-340 ready to hand to an agent?

## The verdict the agent gave first

```
Not ready (score 29/100). The three biggest gaps:

1. No acceptance criteria. "Fast" and "work properly" can't be tested.
2. "Their data" is undefined. The reports page shows four reports; it's unclear which ones export.
3. No decisions about permissions or large exports. An agent would pick these on its own.
```

The checker output on the original ticket:

```
$ python3 skills/ticket-writer/scripts/check_ticket.py examples/05-refine-csv-export/before.md
Ticket readiness: 29/100  NOT READY
```

## What the agent found

- `web/src/features/reports/ReportsPage.tsx` renders four reports: Participation, Action items, Sentiment, Retro history.
- Action items already have a CSV export in `web/src/features/actions/exportActions.ts`, which builds the file in the browser.
- The largest team in staging has 48,000 action items.

## The questions it asked

```
1. Which reports should export?
   a) All four, one CSV per report (recommended: same button pattern on each)
   b) Only Retro history
   c) One combined file

2. Who can export?
   a) Anyone who can see the report (recommended: matches the existing action item export)
   b) Admins only

3. Very large exports (the biggest team has 48k rows):
   a) Generate in the browser like the existing action item export, up to 100k rows; above that, show a message (recommended)
   b) Always generate on the server and email a link
```

The user replied "1a 2a 3a".

## The result

The revised ticket is in [after.md](after.md). The agent kept the author's original sentence in the Why section and summarized what it changed in a comment on HUD-340.
