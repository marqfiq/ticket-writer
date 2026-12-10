# Modes

## Quick mode

For when the requester is in the middle of something else and wants to capture an idea without losing focus.

Triggers: "quick ticket", "just log it", "jot this down", "remind me to", "don't let me forget", or the config sets `default_mode: quick`.

- Investigate as usual but keep it short (a few tool calls).
- Ask at most one question: the decision with the highest cost if guessed wrong. If none clears that bar, ask nothing.
- Record every other open decision in the Decisions table as `assumed`.
- Add an Open questions section listing the assumptions that most deserve a second look, so whoever picks up the ticket knows where the soft spots are.
- Still show the draft and ask for approval unless the user said to create it directly.

## Batch mode

For meeting notes, transcripts, Slack threads, feedback dumps or a list of ideas.

1. **Extract** every candidate work item. Quote the source line for each so the user can check you read it right.
2. **Group and dedupe.** Merge items that describe the same work. Separate items that only share a topic.
3. **Classify** each item by type and note which ones are not tickets at all (decisions already made, FYIs, questions for someone else).
4. **Show the list** before doing anything else:

   ```
   I found 5 possible tickets in these notes:
   1. [bug] Export times out for workspaces over 10k rows  ("exports keep dying for Acme")
   2. [feature] Let admins set a default retro template  ("can admins pick the template?")
   3. [task] Remove the legacy v1 webhook endpoint  ("we said we'd kill v1 hooks")
   4. Not a ticket: decision to keep weekly planning on Mondays
   5. Not a ticket: question for Priya about Q3 budget

   Which should I write up? (default: 1 to 3)
   ```

5. **Investigate** each selected item, then ask **one combined round** of questions across all of them, at most 2 per ticket and 6 total. Prefix each question with the ticket number.
6. **Draft** all tickets, show them together, and get one approval for the set. Let the user approve some and drop others.
7. **Create** in a sensible order (epics or parents first) and link related tickets.

## Refine mode

For an existing ticket: "is PROJ-123 ready?", "improve this ticket", "check this issue before I hand it to an agent".

1. **Fetch** the ticket, its comments, and linked issues. If you only have pasted text, work from that.
2. **Assess** it against the readiness rubric. Run `scripts/check_ticket.py` if you can. Start your reply with a short verdict: ready, almost ready, or not ready, plus the two or three biggest gaps.
3. **Investigate** the gaps the same way as for a new ticket.
4. **Ask** about open decisions, same rules as Step 4 in SKILL.md.
5. **Propose** a revised ticket. Preserve the author's original content and intent. Keep their wording where it was already clear. Show what changed with a short summary (sections added, decisions recorded, criteria tightened).
6. **Apply** only after approval. If the config sets `refine_output: comment`, post the suggested revision as a comment instead of editing the description. This is the polite default when the ticket belongs to someone else.

Never remove information from an existing ticket without saying so. If you think something in it is wrong, raise it as a question.
