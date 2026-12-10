# Two-week pilot plan

A one-page proposal you can forward to your manager or team lead. Edit the bracketed parts.

## The ask

Let one team of [N] engineers use ticket-writer for two weeks on new tickets, then decide whether to keep it, based on two numbers.

## Why

Our tickets often start as one line, and the missing decisions show up later as clarification threads, rework in review, or coding agents making product calls on their own. ticket-writer asks the requester two to four multiple-choice questions when the ticket is written and records the answers in it.

## What it costs

- Setup: about an hour. Commit a `.ticket-writer.yml` and install the skill into the repo (`./scripts/install.sh --project`).
- Per ticket: about two minutes of the requester's time to answer questions and approve the draft.
- Money: nothing. The skill is MIT-licensed and runs inside the coding agents we already use. It adds no servers and no credentials.

## What we measure

Pick two, and record a baseline from the two weeks before the pilot:

1. Clarifying comments per ticket in the first week after it's picked up
2. Tickets sent back during review because the requirement was misunderstood
3. Agent-written PRs merged without a rework round
4. Time from ticket created to first commit

Tickets written with the skill get a `ticket-writer` label, so we can compare them with the rest.

## How we decide

At the end of the two weeks, compare the labeled tickets with the baseline and ask the implementers one question: "Did the Decisions section save you a conversation?" Keep it, adjust the config, or drop it.

## Help

If we want help setting this up across more teams, connecting it to Confluence or our design docs, or measuring the results properly, the maintainer does this as consulting work: [markfick.com](https://markfick.com).
