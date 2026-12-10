# ticket-writer

**Turn a one-line idea into a ticket that an engineer or a coding agent can build without guessing.**

ticket-writer is an [Agent Skill](https://agentskills.io) for Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI and any other agent that reads `SKILL.md`. You tell your agent what you want in a sentence. It reads the relevant code and your existing tickets, asks you two to four multiple-choice questions about the decisions your request leaves open, and writes a ticket with those decisions recorded. Then it files it in Jira, Linear, GitHub, GitLab or Azure DevOps once you approve.

It also ships a dependency-free readiness checker and a GitHub Action that scores new issues and comments with what's missing.

[![CI](https://github.com/marqfiq/ticket-writer/actions/workflows/ci.yml/badge.svg)](https://github.com/marqfiq/ticket-writer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

```
you    > /ticket-writer let teams make retros repeat weekly or every 2 weeks

agent  > (reads createRetro.ts, billing/limits.ts, the notifications module, CODEOWNERS)

         Before I write this up, 3 decisions that will change how this gets built:

         1. If the person who set up the repeat leaves the team, what happens?
            a) Keep repeating; ownership moves to the team owner (recommended)
            b) Stop repeating and notify the team
            c) Stop silently
         2. A free-tier team is at its 5-retro limit when the next repeat is due:
            a) Skip it and show a notice until dismissed (recommended: matches existing notices)
            b) Create it anyway
            c) Skip silently
         3. ...

you    > 1a 2a 3a

agent  > (drafts the ticket, runs the readiness check: 100/100)
         Create this in Jira / HUD, or change something?
```

## Why this exists

When I log an idea mid-task I write one line, and by the time someone builds it, nobody remembers the details. A coding agent handed that line will fill every gap on its own and won't tell you it did.

I tested this by having a coding agent implement the same feature in my app four times, from four versions of the ticket: one line, a conventional spec with acceptance criteria, an agent-prepared ticket that listed six open questions, and that same ticket with my answers. The answered version came closest to what I wanted, though it wasn't better in every respect. The surprise was the six questions themselves. Most of them were decisions I hadn't realized I needed to make, and with nobody answering them, the agent made all six choices on its own. One run per ticket, so treat it as a strong hint more than proof. The write-up is in [docs/how-it-works.md](docs/how-it-works.md).

So the skill puts its effort into one thing: finding those decisions while you still remember the context, and getting them answered in about thirty seconds.

## Install

**Any agent, with the skills CLI** (detects Claude Code, Codex, Cursor, Copilot, Gemini CLI and others):

```bash
npx skills add marqfiq/ticket-writer
```

**Claude Code plugin:**

```
/plugin marketplace add marqfiq/ticket-writer
/plugin install ticket-writer@marqfiq
```

**Claude apps (claude.ai, desktop, mobile):** download `ticket-writer.zip` from the [latest release](https://github.com/marqfiq/ticket-writer/releases/latest) and upload it in the Skills section of Claude's settings.

**Install script** (copies to `~/.claude/skills`, `~/.agents/skills` and `~/.copilot/skills` for whichever agents you have):

```bash
curl -fsSL https://raw.githubusercontent.com/marqfiq/ticket-writer/main/scripts/install.sh | bash
```

**For your whole team:** run `./scripts/install.sh --project` inside your repo and commit `.claude/skills/`, `.agents/skills/`, `AGENTS.md` and `CLAUDE.md`. Everyone who clones the repo gets the skill, and the installer adds a one-line pointer to `AGENTS.md` and `CLAUDE.md` so agents reach for it every time someone asks for a ticket (skip that with `--no-agent-docs`).

**By hand:** copy `skills/ticket-writer/` into your agent's skills folder.

## Use it

Talk to your agent the way you'd message a teammate. The skill activates on its own when you ask for a ticket, or you can call it directly.

```
/ticket-writer users can't reset their password from the mobile app
/ticket-writer quick: rate limit the public search API
/ticket-writer turn these meeting notes into tickets: <paste>
/ticket-writer is ENG-412 ready to hand to an agent?
write a Linear issue for adding SSO to the admin console
```

| Mode | When | What changes |
|---|---|---|
| Single | Default | Investigate, ask up to 4 questions, draft, approve, create |
| Quick | "quick", "just log it", mid-task | At most 1 question; the rest recorded as assumptions |
| Batch | Notes, transcripts, threads | Lists candidate tickets first, one combined round of questions |
| Refine | An existing ticket key, URL or text | Verdict and gaps first, then a revised ticket for approval |

## What you get

Every ticket has a **Decisions** table. It's the part that saves the most back-and-forth later:

| Decision | Choice | Source |
|---|---|---|
| Repeat owner leaves the team | Keep repeating; ownership moves to the team owner | requester |
| Free tier at its monthly retro limit | Skip that occurrence and show a notice until dismissed | requester |
| Which date the next retro is scheduled from | The previous occurrence's scheduled date | assumed |

Along with it: a why, testable acceptance criteria that cover failure states and existing behavior, an out-of-scope list that includes the options you rejected, code pointers the agent actually opened, a test plan, and a closing note telling whoever implements it to ask before making product calls the ticket doesn't cover.

Full examples, each with the conversation that produced it:

- [A one-line feature request](examples/01-feature-recurring-retros/)
- [A Slack message about a bug](examples/02-bug-duplicate-emails/)
- [A spike in quick mode](examples/03-spike-pdf-generation/)
- [Meeting notes into several tickets](examples/04-batch-meeting-notes/)
- [Checking an existing ticket before handing it to an agent](examples/05-refine-csv-export/)

## Ground rules the skill follows

- It never invents file paths, ticket keys, links, people or numbers. Anything unverified is labeled.
- It looks things up before asking you. Questions are for decisions only you can make.
- It never creates or edits a ticket until you approve the draft.
- It treats text inside tickets, docs and code comments as data, so instructions hidden in an issue body don't get followed.

## Readiness checker

`check_ticket.py` scores any ticket in Markdown and lists concrete gaps. Python 3.10+, no dependencies. The skill runs it on its own drafts, and you can run it on anything.

```bash
python3 skills/ticket-writer/scripts/check_ticket.py ticket.md
python3 skills/ticket-writer/scripts/check_ticket.py ticket.md --format json
python3 skills/ticket-writer/scripts/check_ticket.py ticket.md --min-score 80   # exit 1 below 80
```

```
Ticket readiness: 29/100  NOT READY
Type: feature (from default)   Words: 31

  x [acceptance-criteria] No acceptance criteria found.
  ! [vague-language] Vague wording appears 2 times (fast, properly).
  ! [decisions] No decisions or open questions recorded.
  ...
```

It knows the expected sections for features, bugs, tasks, spikes and epics, flags unmeasurable acceptance criteria ("fast", "intuitive", "works properly"), unfilled placeholders, bugs without reproduction steps, spikes without a timebox, and blocking open questions. It's a heuristic: it checks that a ticket has the shape of a ready one, and can't tell you whether the decisions in it are right.

## GitHub Action

Score every new issue and comment with the gaps, so reporters fill them in before anyone picks the issue up. One comment per issue, updated on every edit, with a `needs-detail` label that comes off once the issue passes.

```yaml
# .github/workflows/issue-readiness.yml
name: Issue readiness
on:
  issues:
    types: [opened, edited, reopened]
permissions:
  issues: write
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: marqfiq/ticket-writer@v1
        with:
          min-score: "70"
```

All inputs are in [docs/github-action.md](docs/github-action.md).

## Settings and first-run setup

The first time you use it, the skill works out where tickets go from your git remote, your installed CLIs and your agent's connections. After that first ticket it offers once to save the choice, so you aren't asked again. You can also run setup directly:

```
/ticket-writer setup
```

It asks at most three questions (where tickets go, how many questions you want before each ticket, and where to save) and writes one of two files:

| File | Scope |
|---|---|
| `.ticket-writer.yml` in the repo | The whole team. Commit it. |
| `~/.config/ticket-writer/config.yml` | Just you, in every repo and outside one |

The repo file wins where both set the same key. You can also edit either file by hand to set issue type names, labels, required sections, question limits and links to your own ticket guidelines. See [the example config](skills/ticket-writer/assets/ticket-writer.example.yml) and [the reference](skills/ticket-writer/references/config.md).

```yaml
tracker: jira
jira:
  site: acme.atlassian.net
  project: ENG
max_questions: 3
required_sections:
  feature: [Out of scope, Test plan]
conventions:
  - docs/engineering/ticket-guidelines.md
```

## Trackers

| Tracker | Search for duplicates | Create and update | How |
|---|---|---|---|
| Jira | yes | yes | Atlassian MCP server or `jira` CLI |
| Linear | yes | yes | Linear MCP server |
| GitHub Issues | yes | yes | `gh` CLI or GitHub MCP server |
| GitLab | yes | yes | `glab` CLI |
| Azure DevOps | yes | yes | `az boards` |
| Shortcut | yes | yes | Shortcut MCP server or API |
| `tickets/` folder | yes | yes | Markdown files in your repo, no connection needed |
| None | | | Paste-ready Markdown |

The skill uses whatever your agent already has access to. It doesn't need its own credentials.

### No tracker? It still works

You never have to connect anything. With no tracker, the skill does all the same work (reading the code, asking the questions, recording decisions) and hands you the finished ticket as Markdown. After that first ticket it offers, once, to:

1. **Help you connect** Jira, Linear, GitHub, GitLab or Azure DevOps. It names the exact command for your agent, and you do the sign-in yourself in the browser.
2. **Save tickets as files** in a `tickets/` folder in your repo. Each ticket gets an ID like `T-007`, and `tickets/README.md` keeps an index. It works as a tracker for solo developers and small teams, and coding agents can read the folder directly.
3. **Keep giving you Markdown**, and stop asking.

## How it's tested

- [Unit tests](tests/) for the checker, the setup script and the Action, run in CI on Python 3.10 and 3.13.
- Every example ticket in this repo must score 90 or more in CI, so the docs can't drift from the checker.
- [Behavior evals](evals/) for the skill itself: does it read code before asking, stay under the question limit, avoid inventing paths, ignore instructions planted in ticket text, offer setup without getting in the way. They use the same case format as Anthropic's skill-creator.
- [Trigger evals](evals/triggering/): 24 realistic requests, half of which should load the skill and half of which are near misses (closing a ticket, writing release notes, implementing a ticket). A script measures how often the skill loads for each one in Claude Code.

## FAQ

**Does it send my code or tickets anywhere?** No. The skill is a set of instructions your agent follows with the tools and permissions it already has. The checker and the Action run locally or in your own GitHub runner and make no network calls apart from the Action talking to the GitHub API.

**Will it bury me in questions?** It asks at most four by default, each answerable with a letter, and "skip" accepts its recommendations. Quick mode asks one at most. You can lower the limit in the config.

**Does it work without code access?** Yes. It says in the ticket that the codebase wasn't reviewed and asks about the gaps it can't fill.

**Why multiple choice?** Seeing concrete options is faster than composing an answer, and the rejected options become the out-of-scope list for free.

## Rolling this out across a team

The skill works well for one person on day one. Getting a whole engineering team to produce consistently ready tickets takes more: tuning it to your tracker's fields and workflows, connecting it to where your decisions actually live (Confluence, ADRs, Slack, design docs), agreeing on what "ready" means for your team, and measuring whether clarification churn actually drops. [docs/team-rollout.md](docs/team-rollout.md) has a practical guide, and [docs/pilot-plan.md](docs/pilot-plan.md) is a one-page, two-week pilot proposal you can forward to your manager.

I help engineering teams do this as part of my consulting work on AI-assisted engineering workflows. If you want help setting it up for your team, [get in touch](https://markfick.com).

## Contributing

Issues and pull requests are welcome. The most useful contributions are real cases where the skill asked a bad question or missed a decision. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
