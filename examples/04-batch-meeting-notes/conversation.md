# Example 4: meeting notes become several tickets

## What the user pasted

> /ticket-writer turn these into tickets
>
> Eng sync Dec 9
> - exports keep dying for Acme, they have like 12k cards in one retro
> - Priya: can admins pick a default template for new retros? 3 customers asked
> - we said we'd kill the v1 webhooks after the Nov deprecation email, nobody's on them anymore?
> - keep planning on Mondays
> - ask Sam about Q1 budget

## What the agent showed first

```
I found 5 items in these notes:

1. [bug] Retro export fails for very large retros  ("exports keep dying for Acme, they have like 12k cards")
2. [feature] Let admins set a default retro template  ("can admins pick a default template")
3. [task] Remove the legacy v1 webhook endpoints  ("we said we'd kill the v1 webhooks")
4. Not a ticket: decision to keep planning on Mondays
5. Not a ticket: question for Sam about Q1 budget

Item 1 overlaps with the open spike HUD-301 (moving PDF export to a background job).
Should I link it there instead of filing a separate bug?

Which should I write up? (default: 2 and 3, and link 1 to HUD-301)
```

The user replied "yes, default".

## One combined round of questions

```
3 decisions across the two tickets:

[Ticket 2: default template]
1. Who can set the default?
   a) Team admins (recommended: matches who can edit templates today)
   b) Any team member
2. Does the default apply to retros that already exist?
   a) No, only to new retros (recommended)
   b) Yes, offer to re-template existing retros

[Ticket 3: remove v1 webhooks]
3. Usage logs show 2 requests to v1 endpoints in the last 30 days, both from one team.
   a) Contact that team first and remove after they confirm (recommended)
   b) Remove now; they were warned in November

Reply like "1a 2a 3a".
```

The user replied "1a 2a 3a".

## The tickets

- Ticket 2 was drafted as a feature (not shown here, it follows the same shape as example 1).
- Ticket 3: [ticket-remove-v1-webhooks.md](ticket-remove-v1-webhooks.md)
- Item 1 became a comment on HUD-301 with Acme's retro size as a test case.
