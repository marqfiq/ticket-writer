# Remove the legacy v1 webhook endpoints

<!-- ticket-writer: type=task -->
## Why
The v1 webhook endpoints were deprecated in November with an email to all integrators. Keeping them means maintaining two payload formats and a separate auth path that has no rate limiting. Usage has dropped to 2 requests in the last 30 days, both from one team.

## What
Remove the `/hooks/v1/*` routes, their handlers and the v1 payload serializer. The v2 endpoints and their payloads stay exactly as they are.

## Decisions
| Decision | Choice | Source |
|---|---|---|
| The one team still calling v1 | Contact them first; remove only after they confirm they've moved to v2 | requester |
| Response for v1 calls after removal | `410 Gone` with a link to the v2 migration guide | assumed |

## Done when
- [ ] The remaining v1 caller has confirmed in writing that they've moved to v2 (link the confirmation here)
- [ ] Requests to any `/hooks/v1/*` path return `410 Gone` with a JSON body linking to the v2 migration guide
- [ ] The v2 webhook test suite passes unchanged
- [ ] v1 code, the v1 serializer and their tests are deleted
- [ ] The API changelog lists the removal with the date

## Implementation notes
- `functions/src/hooks/v1/`: everything to delete.
- `functions/src/hooks/router.ts`: replace the v1 mount with a small handler that returns 410.
- Usage numbers come from the API request logs for the last 30 days.

## Risks and rollback
- Risk: an integrator we couldn't see in the logs still relies on v1. Rollback is a revert of the PR; the code is self-contained.

## Test plan
- Request each former v1 path and confirm a 410 with the documented body.
- Run the v2 integration tests.

## Notes for the implementer
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
