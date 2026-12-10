# Fix duplicate invoice emails when a payment is retried

<!-- ticket-writer: type=bug -->
## Summary
Billing contacts receive the same invoice email once per payment retry. Acme's finance team received 3 copies of one invoice on the morning of Dec 9. This likely started when payment retries were enabled 6 days ago.

## Steps to reproduce
1. In staging, create a team on a paid plan and attach a Stripe test card that declines charges.
2. Issue an invoice for the team.
3. Let the payment retry twice, then swap in a test card that succeeds.
4. Check the email log for the billing contact.

## Expected behavior
One invoice email when the invoice is issued, and one payment confirmation email when payment succeeds.

## Actual behavior
An invoice email is sent when the invoice is issued and again on every retry attempt. Acme received 3 identical invoice emails.

## Environment
- Production, since the deploy that enabled Stripe smart retries (6 days ago)
- All paid plans; only affects invoices where the first charge fails
- Frequency: every retried payment

## Impact
Any paid team whose first charge fails gets repeated invoice emails. It looks like we are charging them several times, which generates support tickets and erodes trust in billing.

## Decisions
| Decision | Choice | Source |
|---|---|---|
| Emails during retries | One invoice email at issue, one confirmation on success, nothing in between | requester |
| Customers already affected | No automated message; support gets a list of affected accounts to contact manually | requester |

## Acceptance criteria
- [ ] Following the steps above sends exactly one invoice email and one confirmation email
- [ ] A retry that fails again sends no email
- [ ] If the invoice email fails to send, it is retried without creating duplicates (idempotent by invoice ID)
- [ ] A manual resend from the admin panel still sends one email per click (regression check for HUD-212)
- [ ] Support receives a list of teams that got more than one invoice email for the same invoice since the retry deploy

## Implementation notes
- Suspected cause (from reading the code, not yet reproduced in a test): `functions/src/billing/onPaymentRetry.ts` calls `sendInvoiceEmail()` on every retry attempt.
- `functions/src/billing/sendInvoiceEmail.ts`: no record of whether an email was already sent for an invoice. An idempotency key on invoice ID would prevent repeats.
- Related: HUD-212 (closed) fixed a similar double send on manual resend in the same file.
- Recent change: commit "Enable Stripe smart retries" 6 days ago.

## Test plan
- Unit test: three retry events for one invoice produce one invoice email.
- Integration test in staging with the failing test card flow above.
- Regression: manual resend still works, one email per click.
- Query for the support list: count invoice emails grouped by invoice ID since the retry deploy, filter to count > 1.

## Open questions
- [non-blocking] Should the support list include the billing contact's email, or only the team name and ID? Default: team name and ID; support can look up contacts.

## Notes for the implementer
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
