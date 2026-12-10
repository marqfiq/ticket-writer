# Add weekly and biweekly repeat option to retros

<!-- ticket-writer: type=feature -->
## Why
Teams that run a retro every sprint recreate it by hand each time, and when someone forgets, the retro doesn't happen. Letting a retro repeat on a schedule removes that manual step for the teams who use Huddle most.

## What
A team admin can set any retro to repeat weekly or every 2 weeks. A scheduled server function creates the next retro on the right date with the same settings and template.

## Decisions
| Decision | Choice | Source |
|---|---|---|
| Can existing retros be set to repeat? | Yes, any retro in the series can turn repeat on or off | requester |
| Who can turn repeat on or off? | Team admins only | requester |
| Repeat owner leaves the team | Keep repeating; ownership moves to the team owner | requester |
| Free tier at its monthly retro limit | Skip that occurrence and show a notice until dismissed | requester |
| Title of generated retros | Original title plus the new date, e.g. "Sprint Retro - Dec 14, 2026" | requester |
| Which date the next retro is scheduled from | The scheduled date of the previous occurrence, not the day it was created | assumed |
| Repeat frequencies | Weekly and every 2 weeks only | requester |

## Acceptance criteria
- [ ] A team admin can turn on "Repeat weekly" or "Repeat every 2 weeks" from a retro's settings, including on retros that already exist
- [ ] A non-admin does not see the repeat control, and the server rejects a repeat change from a non-admin with a 403
- [ ] The next retro is created on the previous occurrence's scheduled date plus 7 or 14 days, with the same template and participants
- [ ] Generated retros are titled with the original title and the new date ("Sprint Retro - Dec 14, 2026") and carry no older dates in the title
- [ ] When the repeat owner leaves the team, the series keeps repeating and ownership moves to the team owner
- [ ] When a free-tier team is at its monthly limit, that occurrence is skipped and a notice explaining why stays on the team dashboard until someone dismisses it
- [ ] Turning repeat off stops future occurrences and leaves existing retros untouched

## Out of scope
- Custom frequencies (monthly, every 3 weeks, specific weekdays)
- A user-defined title pattern (considered and rejected)
- Email notifications for new occurrences; the existing in-app notification is enough for now
- Stopping the series when the owner leaves (considered and rejected)

## Implementation notes
- `functions/src/retros/createRetro.ts`: existing creation path and permission checks. The scheduled function should call the same logic so plan limits and validation stay in one place.
- `functions/src/billing/limits.ts`: free tier allows 5 retros a month. Reuse `getRetroLimit()` rather than duplicating the number.
- `web/src/features/notifications/`: existing dismissible notice pattern to follow for the skipped-retro notice.
- Suggested approach (suggestion, not a decision): store `repeat: { frequency, ownerId, nextRunAt }` on the original retro and run one scheduled function hourly that picks up due series.
- Suggested reviewers: `@huddle/core` (CODEOWNERS for `functions/src/retros/`).

## Test plan
- Emulator test: a weekly series creates the next retro exactly 7 days after the previous scheduled date.
- Permission test: a member's request to enable repeat returns 403.
- Limit test: a free-tier team at 5 retros skips the occurrence and a notice is written.
- Ownership test: removing the owner from the team moves ownership to the team owner and the next occurrence is still created.
- Regression: creating a one-off retro behaves exactly as before.

## Open questions
- [non-blocking] Should the skipped-retro notice also list the date that was skipped? Default: yes, if it is cheap.

## Notes for the implementer
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
