# Example 2: a Slack message becomes a bug ticket

## What the user pasted

> /ticket-writer from support: "Acme says their finance team got the same invoice email 3 times this morning, they're annoyed. Can someone look?"

## What the agent did before asking anything

- Searched the tracker for "duplicate invoice email". Found HUD-212 (closed 4 months ago, "Invoice email sent twice on manual resend"), which touched the same code.
- Read `functions/src/billing/sendInvoiceEmail.ts` and `functions/src/billing/onPaymentRetry.ts`. The retry handler calls `sendInvoiceEmail` on every retry attempt, and nothing records that an email was already sent.
- Checked `git log` for the billing folder: payment retries were enabled 6 days ago in a commit titled "Enable Stripe smart retries".

## The questions it asked

```
I think I see the cause, but 2 things decide what the fix should be:

1. When a payment is retried, who should get an invoice email?
   a) One email when the invoice is first issued, and one more only when payment finally succeeds (recommended)
   b) Only the first email, never again
   c) An email on every retry (current behavior, likely the bug)

2. Customers who already got duplicates in the last 6 days:
   a) Nothing to repair, emails can't be unsent; just fix it going forward (recommended)
   b) Send an apology email to affected billing contacts

Reply like "1a 2a", or "skip".
```

## The user's reply

> 1a. 2a but give support a list of affected accounts so they can reach out

## The ticket

See [ticket.md](ticket.md).

Note how the suspected cause is labeled as suspected. The agent read the code and the cause looks likely, but nobody has reproduced it in a test yet, so the ticket says so.
