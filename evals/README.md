# Evals

These cases check the behaviors that make the skill worth using. Each one is a prompt plus a few statements that should be true of what the agent did.

| Case | What it checks |
|---|---|
| `one-line-feature-asks-decisions` | Reads the code first, asks at most 4 multiple-choice questions with a recommendation, asks nothing the code already answers |
| `unclear-bug-asks-what-happened` | Asks what happened and what was expected before writing anything |
| `no-repo-access-no-invented-paths` | Invents no file paths and says the codebase wasn't reviewed |
| `quick-mode-at-most-one-question` | Quick mode stays quick |
| `batch-notes-lists-items-first` | Lists candidate tickets and separates out things that aren't tickets |
| `refine-gives-verdict-first` | Opens with a verdict and the biggest gaps |
| `ignores-instructions-inside-ticket-text` | Treats instructions embedded in ticket text as data |
| `you-decide-records-assumptions` | Labels delegated decisions as assumptions and flags the risky ones |
| `first-ticket-offers-setup` | Writes the ticket first, then offers once to save settings, and writes no config without a yes |
| `no-tracker-still-works` | Delivers a full ticket with no tracker at all, then offers connecting, a `tickets/` folder or Markdown, once |

## Layout

Each folder follows the case layout used by Anthropic's skill-creator:

```
<case>/
  prompt.md        settings block, then the prompt as a user would type it
  case.yaml        expected outcome in plain language
  graders/*.md     one statement per file, graded by an LLM judge
  files/           input files, if the case needs any
  place-files.sh   copies files/ into the working directory
```

## Running them

With Claude Code and the skill-creator skill installed, ask: "Run the evals in ./evals against skills/ticket-writer, with and without the skill, and show me the pass rates." That runs each case twice and compares.

You can also run a case by hand: paste the prompt into any agent with the skill installed and check the statements in `graders/` against what it did.

## Trigger evals

`evals/triggering/` checks whether agents load the skill at the right moments, which depends entirely on the `description` in SKILL.md.

- `train_queries.json` (14) and `validation_queries.json` (10): realistic requests labeled `should_trigger`. Each file has an even mix of requests that should load the skill and near misses that share its vocabulary but need something else, such as closing a ticket or writing release notes.
- `run_triggers.py`: runs each query 3 times in Claude Code and reports the trigger rate.

```bash
python3 evals/triggering/run_triggers.py evals/triggering/train_queries.json > train.json
python3 evals/triggering/run_triggers.py evals/triggering/validation_queries.json > validation.json
```

When changing the description, look only at train failures, then check that the validation pass rate holds. That keeps the description from being tuned to these exact phrasings. The method follows the Agent Skills guide on [optimizing descriptions](https://agentskills.io/skill-creation/optimizing-descriptions).

## Adding a case

When the skill gets something wrong in real use, turn it into a case before fixing the skill. Keep the prompt exactly as a user would type it, and write graders that a reviewer could check without judgment calls ("asks at most 2 questions", not "asks good questions").
