# First-run setup

Setup saves the answers that would otherwise be asked again every session: which tracker, which project, and a couple of preferences. It should take the user under a minute and never get in the way of the ticket they came to write.

## When to run it

- **Asked for directly:** "set up ticket-writer", "configure ticket-writer", "/ticket-writer setup", "change my ticket settings". Run the full flow below, then stop. Don't draft a ticket unless they also asked for one.
- **After a first ticket with no config:** Step 9 in SKILL.md makes the offer once per session, after the ticket is delivered. Run setup only if the user says yes.
- **Never** run setup in quick mode before the ticket. Quick mode exists so the user can get back to work.

## Where settings live

| Scope | File | Use it for |
|---|---|---|
| This repo | `.ticket-writer.yml` at the repo root | Team settings everyone who clones the repo should share. Commit it. |
| Just me | `~/.config/ticket-writer/config.yml` (or `$XDG_CONFIG_HOME/ticket-writer/config.yml`) | Personal defaults that follow the user across repos and work outside any repo. |

When both exist, the repo file wins for every key it sets, and the user file fills in the rest. Recommend **this repo** when the remote is a shared team repo and the user can commit to it. Recommend **just for me** when there's no repo, the repo isn't theirs, or they're only trying the skill.

In hosts without file access (for example the Claude apps without a connected folder), you can't save settings. Say so in one line and tell the user they can name the tracker and project at the start of a request.

## The flow

### 1. Detect

If you can run commands, run:

```bash
python3 <this-skill-dir>/scripts/setup_config.py detect
```

It returns JSON with the repo root, the git remote and the tracker it suggests (GitHub, GitLab or Azure DevOps from the host; Bitbucket suggests Jira), which tracker CLIs are installed, any existing config files, and a ranked list of suggestions.

Add what only you know: which MCP tools you have (Jira, Linear, GitHub, Shortcut and so on). Then use those tools to fill in specifics without asking. List the Jira projects you can see, list the Linear teams, check the repo's labels with `gh label list`, check which issue types the Jira project allows.

If a config already exists, show its current values and ask what they want to change instead of starting over.

### 2. Ask (at most 3 questions, one round)

Use the same multiple-choice format as ticket questions, with your recommendation first and the reason grounded in what you detected.

1. **Where should tickets go?** Offer the detected options, each with its project or team filled in: "Jira, project ENG (the only project you can see)", "GitHub Issues in acme/web (this repo's remote)". Always include the options that need no connection: "Save them as files in this repo's `tickets/` folder" (inside a repo) and "Just give me Markdown". If nothing is connected and they want a tracker, add "Connect Jira, Linear or GitHub (I'll walk you through it)" and follow [connect.md](connect.md) before writing the config.
2. **How much should I ask before writing a ticket?**
   - Up to 4 questions (recommended: the default)
   - Up to 2 questions
   - Quick by default: at most 1 question, more assumptions recorded
3. **Save for this repo or just for you?** With your recommendation from the table above.

Skip any question whose answer is already clear. If there is exactly one tracker and one project, don't ask question 1; state it and let them correct it.

Don't ask about labels, required sections or conventions docs during setup. Mention in one line that those can be added to the file later.

### 3. Write

```bash
python3 <this-skill-dir>/scripts/setup_config.py write --scope repo \
  --set tracker=jira --set jira.site=acme.atlassian.net --set jira.project=ENG \
  --set max_questions=4
```

- Quick by default means `--set default_mode=quick`.
- Files in the repo means `--set tracker=files` (add `--set files.dir=docs/tickets` only if they want another folder). Markdown only means `--set tracker=markdown`.
- For GitHub, set `github.repo=owner/name` only if it differs from the current repo.
- Jira issue type names, when the project uses non-default ones: `--set jira.issue_types.feature=Story` and so on.
- The script refuses to overwrite an existing file. Only pass `--force` after the user confirms they want to replace it.
- If you can't run scripts but can write files, write the same YAML yourself. The keys are in [config.md](config.md).

### 4. Confirm

Show the file you wrote in a code block, say where it is, and for a repo config remind them to commit it. Offer the AGENTS.md pointer if the repo doesn't have one yet:

> Should I add a one-line note to AGENTS.md and CLAUDE.md telling agents to use ticket-writer for tickets? It makes the skill load more reliably for everyone on the repo.

Add it only if they say yes, using this exact block:

```markdown
<!-- ticket-writer:start -->
## Tickets

When writing, filing, splitting or improving a ticket, issue, bug report or user story, use the ticket-writer skill. Team settings are in `.ticket-writer.yml`.
<!-- ticket-writer:end -->
```

## Changing settings later

"Use Linear from now on", "stop asking so many questions", "make quick mode the default": edit the relevant config file directly, show the change as a short diff, and confirm. Edit the repo file only if the user can commit to it and the change is meant for the team; otherwise edit the user file.
