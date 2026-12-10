# Question guide

The point of asking is to surface decisions the requester has not made yet. Good questions feel easy to answer and make the requester think "oh, I hadn't thought about that." Bad questions make them do your research for you.

## What counts as an open decision

Ask about something only when all three are true:

1. There is more than one reasonable answer.
2. The choice changes behavior that a user, customer, reviewer or operator would notice.
3. You could not settle it from the code, the tracker, the docs or the team config.

If only the first two are true, settle it yourself and record the source (`existing behavior` or `team convention`).

## Gap checklist

Walk through these categories and note which apply. Most tickets touch three or four.

### Scope and entry points
- Which users, roles, plans or tenants get this? All of them, or a subset?
- Where does it appear? Web, mobile, API, admin, email, all of them?
- Does it apply to new items only, or to items that already exist?
- Is there a smaller version that would deliver most of the value?

### Existing data and migration
- What happens to records created before this ships?
- Is a backfill or migration needed? Can it run in place?
- If a setting is added, what is its default for existing users?

### Permissions and ownership
- Who can perform the action? Who can see the result?
- What happens when the owner of something leaves, is removed or loses access?
- Should the server enforce the rule, or is a UI restriction enough? (Usually the server; ask only if there is a real reason not to.)

### Failure, empty and limit states
- What does the user see when it fails? Is the failure retried?
- What does the empty state look like?
- Plan limits, quotas, rate limits, size limits: what happens at the edge? Silent skip, warning, hard stop?
- Partial success: some items succeed and some fail.

### Interaction with existing features
- Which existing features does this touch? Search, notifications, exports, billing, audit logs, analytics, permissions, integrations.
- Does an existing pattern already solve part of this? Should the new work follow it?
- Does it change any behavior that existing users rely on?

### Communication and feedback
- Is anyone notified? Who, through which channel, and how often?
- Does the user get confirmation? Can they undo?
- Is there copy that someone outside engineering needs to approve?

### Rollout and operations
- Feature flag, staged rollout, or straight to everyone?
- Does support or documentation need to know before release?
- Is there anything to monitor or alert on after release?
- Rollback: is the change reversible?

### Data, privacy and compliance
- Does this collect, show, export or log personal data?
- Retention or deletion rules?
- Any audit trail requirement?

### Measurement
- How will we know it worked? Is there an analytics event or metric the team expects?

## Type-specific gaps

**Bug**
- If the user did not say what happened and what should have happened, ask exactly that first.
- Is it happening for everyone or a subset (browser, plan, region, account age)?
- Since when? Was there a recent deploy? (Check the git log yourself if you can.)
- Is there a workaround users rely on that the fix must not break?
- Do we need to repair data that was corrupted while the bug was live?

**Spike**
- What decision will the spike inform, and who makes it?
- What is the timebox?
- What should the output be: a recommendation doc, a prototype, a comparison table, a go or no-go?

**Task or tech debt**
- How will we know it is done? (Upgrades and refactors often have no visible "done".)
- Must behavior stay identical? How will we prove it?
- Any freeze windows or coordination with other teams?

**Epic**
- What is the outcome, and how will we know we reached it?
- What is explicitly not part of this epic?
- What is the first slice that delivers value on its own?

## Writing good options

- Give 2 to 4 options. Each must be a real, distinct choice.
- Put the recommended option first and say why in under 15 words. Ground the reason in something you found: "matches how invites already work", "keeps the current API stable".
- Include the "do nothing special" option when it is plausible (for example "stop silently"). Seeing it written down often makes the requester reject it, which is useful.
- Phrase options as observable behavior, not code: "Show a banner until dismissed", not "Add a `dismissed_at` column".
- If you genuinely have no recommendation, say so instead of inventing one.

## Questions to avoid

- Anything you could look up: "Which file handles exports?" Go find it.
- Implementation choices: "Should we use a queue or a cron job?" That belongs to the implementer unless the user raised it.
- Estimates and priority: leave them to the team's planning process unless the config asks for them.
- Wording and cosmetics, unless the ticket is about UI copy.
- Leading questions with one sensible answer. Settle those and record them.
- Compound questions. One decision per question.

## How many to ask

| Situation | Questions |
|---|---|
| Quick mode | 0 to 1 |
| Small, well-understood change | 1 to 2 |
| Normal feature or bug | 2 to 4 |
| Large feature (consider splitting) | 4, then a second round only if needed |

If you find more than four high-value decisions, ask the four that matter most, record the rest as assumptions in the Decisions table, and list them in the review so the requester can overrule any of them.
