# Rolling it out across a team

Installing the skill takes a minute. Getting a team to file consistently ready tickets takes a few weeks of small adjustments. This is the sequence that tends to work.

## 1. Agree on what "ready" means

Before changing any tooling, get the people who write tickets and the people who implement them in a room for 30 minutes. Pull five recent tickets that caused back-and-forth and ask: what decision was missing? You'll usually find the same few categories every time (permissions, existing data, what the user sees on failure). Those are the questions you want the skill to prioritize.

Write the outcome down in a short doc, for example `docs/engineering/ticket-guidelines.md`, and point the config at it.

## 2. Commit a config

Ask your agent to "set up ticket-writer" and choose **this repo** when it asks where to save. It detects your tracker and writes the file. Or write it by hand:

```yaml
# .ticket-writer.yml
tracker: jira
jira:
  site: acme.atlassian.net
  project: ENG
  issue_types: { feature: Story, bug: Bug, task: Task, spike: Spike, epic: Epic }
labels: [ticket-writer]
max_questions: 3
required_sections:
  feature: [Out of scope, Test plan]
conventions:
  - docs/engineering/ticket-guidelines.md
```

The `ticket-writer` label lets you compare tickets written with the skill against everything else later.

## 3. Install it in the repo

```bash
./scripts/install.sh --project
git add .claude/skills .agents/skills .ticket-writer.yml
```

Now everyone who opens the repo in Claude Code, Codex, Cursor or Copilot has the same skill and the same conventions. Updating it is a normal pull request.

## 4. Turn on the Action, gently

Start with `comment: below-threshold`, a low `min-score` (around 50) and `fail-on-low-score: false`. The goal is a helpful nudge on obviously thin issues. Raise the bar once people are used to it.

## 5. Measure something

Pick one or two numbers before the pilot so you can tell whether it helped. Good candidates:

- Clarifying comments per ticket in the first week after it's picked up
- Tickets reopened or sent back during review because the requirement was misunderstood
- For agent-implemented work: share of agent PRs merged without a rework round
- Time from ticket created to first commit

Compare tickets carrying the `ticket-writer` label against the rest over two to four weeks. Expect noise; look for direction.

## 6. Review the decisions in your retro

Every ticket written with the skill has a Decisions table that marks which choices were assumed. In your next retro, look at a few: were the assumptions right? Did a question get asked that nobody needed? Feed that back into your guidelines doc. That's how the skill gets tuned to your team.

## Where teams usually need more

The skill is general. The places teams tend to want something specific:

- **Custom fields and workflows.** Mapping acceptance criteria, components, fix versions or required fields in Jira or Azure DevOps.
- **Where decisions actually live.** Connecting the investigation step to Confluence, ADRs, Slack threads or design docs, so the skill finds past decisions instead of asking about them again.
- **Handoff to coding agents.** Shaping tickets for the specific agent your team uses, and checking agent output against the acceptance criteria.
- **Evidence.** Setting up the measurement above and deciding whether the change is worth keeping.

I help engineering teams with this kind of work. If that would be useful, [get in touch](https://markfick.com).
