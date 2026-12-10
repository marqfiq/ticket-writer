# How it works, and why it asks questions

## The problem it targets

Most tickets start as one line written by someone in the middle of something else. That line is enough for the author, because the author has the context in their head. A week later the context is gone, and whoever implements the ticket has to rebuild it or guess.

Coding agents make this sharper. A human engineer who hits an ambiguous point usually stops and asks. An agent tends to pick an answer and keep going, and its pick is often reasonable on its own terms and wrong for your product. You find out in review, or in production.

## What the experiment showed

I had a coding agent implement the same feature (recurring retrospectives in RetroFlow, a retro app I build) four times, once from each version of the ticket:

1. A one-line request.
2. A conventional spec with requirements and three acceptance criteria.
3. A ticket prepared by an agent: code pointers, implementation notes, test ideas and six open questions.
4. Version 3 plus my answers to the six questions.

What I saw:

- The one-line ticket produced a working feature that missed behavior I expected. Retros could only repeat if repeat was chosen at creation, and at the free-tier limit it skipped retros without telling anyone.
- The conventional spec met every acceptance criterion and still left gaps in how permissions were enforced and how users were told about skipped retros.
- The agent-prepared ticket produced a sturdier implementation, including server-side permission checks. It also answered all six open questions by itself and kept going. Some of its answers were fine. Some I didn't like once I saw them, such as an awkward date format in generated titles.
- With my answers added, the result matched what I wanted most closely, though it wasn't better in every respect.

The part that changed how I think about tickets: I hadn't considered most of those six questions when I wrote the request. They weren't details I forgot to write down. They were decisions I hadn't realized I needed to make. Answering them took a few seconds each once someone put them in front of me.

This was one implementation per ticket, so it's a strong hint more than proof. The [evals](../evals/) in this repo are where I'm turning hints like this into repeatable checks.

## The design that follows from it

**Find decisions, then ask.** The skill spends its effort finding choices that have more than one reasonable answer and would change what users see. Existing data, permissions, failure and limit states, and interactions with existing features come up again and again.

**Look things up first.** If the code, the tracker or the docs answer something, the skill settles it and records the source. You only see questions that need your judgment.

**Ask at the moment of writing.** The cheapest time to answer is when the idea is fresh. That's why quick mode exists: one question at most, so capturing an idea doesn't pull you out of what you were doing.

**Multiple choice with a recommendation.** Picking from concrete options is faster than writing an answer, and a recommendation grounded in the codebase ("matches how notices already work") is usually right. Saying "skip" accepts all of them.

**Write the decisions down where the implementer will see them.** Every ticket gets a Decisions table with the source of each choice: `requester`, `assumed`, `team convention`, or `existing behavior`. An implementer can tell at a glance which choices were made by a person and which were guesses.

**Keep rejected options.** The options you didn't pick go into Out of scope, which stops an implementer from building them.

**Tell the implementer what to do at the edge.** Every ticket ends with a note asking whoever implements it to raise any product decision the ticket doesn't cover, or record it in the PR. That's aimed at agents as much as people.

## The loop

```
capture  ->  investigate  ->  find gaps  ->  ask (1 round)  ->  draft  ->  check  ->  approve  ->  create
```

Each step is described in [SKILL.md](../skills/ticket-writer/SKILL.md). The question heuristics are in [question-guide.md](../skills/ticket-writer/references/question-guide.md) and the readiness bar in [readiness-rubric.md](../skills/ticket-writer/references/readiness-rubric.md).

## What it doesn't do

- It doesn't estimate or prioritize unless your config asks it to. That belongs to your planning process.
- It doesn't pick libraries or architecture. It may suggest an approach, clearly labeled as a suggestion.
- It can't tell you whether your decisions are good. It makes sure they're made on purpose and written down.
