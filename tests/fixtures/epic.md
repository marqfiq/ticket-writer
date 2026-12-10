# Let teams run recurring retros without manual setup

<!-- ticket-writer: type=epic -->
## Goal
Teams that run retros on a fixed cadence never have to create one by hand, and nobody misses a retro because someone forgot to set it up.

## Why now
Three of our five largest customers asked for this in the last quarter, and manual setup is the most common reason a scheduled retro doesn't happen.

## Success measures
- 40% of teams with 4 or more retros a month turn on repeat within 60 days of launch
- Support tickets tagged "forgot to create retro" drop to zero

## Scope
1. Weekly and biweekly repeat on any retro (first slice, useful on its own)
2. Notices for skipped occurrences at plan limits
3. Custom frequencies

## Decisions
| Decision | Choice | Source |
|---|---|---|
| Who controls repeat | Team admins | requester |

## Out of scope
- Calendar integrations

## Open questions
- [non-blocking] Do we need a pricing change for custom frequencies?
