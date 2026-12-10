# Readiness rubric

Run through this before showing a draft. Each item is pass or fail. A ticket is ready when every **must** passes and there are no blocking open questions. If blocking questions remain, the ticket can still be filed, but say plainly in the review that it is not ready to start.

## Must

1. **Title is specific.** Starts with a verb, names the change, under 80 characters, understandable out of context in a list of fifty tickets.
2. **Why is stated.** Someone outside the conversation can tell who has the problem and why it matters.
3. **Decisions are visible.** Every open decision you found appears in the Decisions table with its source. Nothing an implementer would need to decide on product grounds is left implicit.
4. **Acceptance criteria are testable.** Each one describes something a person or a test can observe. No unmeasured adjectives ("fast", "intuitive", "robust", "properly", "seamless", "user-friendly").
5. **Edges are covered.** At least one criterion covers a failure, empty or limit state, and at least one covers interaction with existing behavior. (Skip for spikes and pure chores where neither applies.)
6. **Nothing is invented.** Every path, key, link, name and number was supplied by the user or verified in this session. Suggestions are labeled.
7. **Type-specific essentials exist.**
   - Bug: steps to reproduce, expected behavior, actual behavior.
   - Spike: question, timebox, deliverable.
   - Epic: goal, success measures, first slice.
8. **No placeholders.** No `TBD`, `TODO`, `???` or template text outside the Open questions section.

## Should

9. Out of scope lists what was considered and rejected.
10. Implementation notes point to the existing pattern the change should follow, when one exists.
11. A test plan names the regression risk.
12. Open questions are marked blocking or non-blocking.
13. The body is under about 600 words for a normal ticket.

## The new-hire test

Imagine an engineer who joined last week, is good at their job, and knows nothing about this conversation. Read the ticket as them and ask:

- Could I start today without messaging anyone?
- Would I know when I am done?
- Is there any point where I would have to guess what the product should do?

Any "no" or "yes, I'd have to guess" is a gap. Fix it or move it to Open questions.

## The agent test

Imagine a coding agent with repository access and no chat history picks this up. It will make every decision the ticket leaves open, and it will make them silently. Ask:

- Which choices would it make on its own? Are any of them choices the requester would care about?
- Could it verify its own work against the acceptance criteria by running tests or checking behavior?
- Would it know which existing pattern to follow, or would it invent a new one?

## When to split

Propose splitting when any of these apply:

- More than 8 acceptance criteria.
- Parts could ship and deliver value independently.
- Parts touch different systems or need different owners.
- One part is blocked on a question and the rest is not.
- Backend and frontend could merge separately behind a flag, and the team works that way.

A good split gives each child ticket its own Why, its own acceptance criteria and a clear order. Name the first slice that delivers value alone. Ask before creating more than one ticket.

## Sizing (only if the team wants it)

Do not estimate unless the config or the user asks. If asked, give a T-shirt size with a one-line reason and flag it as a suggestion.
