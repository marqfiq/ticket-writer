# Changelog

## Unreleased

- First-run setup: after the first ticket in a repo with no config, the skill offers once to save the tracker and preferences. "Set up ticket-writer" runs it directly.
- Personal settings in `~/.config/ticket-writer/config.yml`, used in any repo and outside one. The repo config wins where both set a key.
- `setup_config.py`: detects the tracker from the git remote and installed CLIs, and writes either config file without overwriting an existing one.
- New eval case: `first-ticket-offers-setup`.
- `tickets/` folder tracker (`tracker: files`): each ticket is a Markdown file with an ID like `T-007`, plus an index. `local_tickets.py` handles new, search, list and status changes.
- With no tracker, the skill still delivers the full ticket as Markdown, then offers once to help connect a tracker, switch to the `tickets/` folder, or keep Markdown.
- `references/connect.md`: current connection steps for Jira, Linear, GitHub, GitLab and Azure DevOps in Claude Code, Codex, Cursor and the Claude apps.
- The readiness checker reads front matter, so saved ticket files score correctly.
- New eval case: `no-tracker-still-works`.

## 1.0.0

First release.

- `ticket-writer` skill: single, quick, batch and refine modes; templates for features, bugs, tasks, spikes and epics; tracker guidance for Jira, Linear, GitHub, GitLab, Azure DevOps and Shortcut; `.ticket-writer.yml` team config
- `check_ticket.py`: dependency-free readiness checker with text, JSON and Markdown output
- GitHub Action that scores issues and keeps one comment and label current
- Claude Code plugin and marketplace manifests, install script, release zip for the Claude apps
- Eight behavior evals and unit tests for the checker and the Action
- Trigger evals (24 labeled requests and a runner) for tuning when agents load the skill
- `install.sh --project` adds a one-line pointer to AGENTS.md and CLAUDE.md so agents use the skill reliably
