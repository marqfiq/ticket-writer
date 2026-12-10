# Connecting a tracker

Use this when no tracker is reachable and the user wants tickets filed directly. Everything here is optional: without a connection the skill still writes the full ticket and hands it over as Markdown, or saves it to a `tickets/` folder.

## Rules

- **The user signs in, never you.** Every option below ends in a browser sign-in or a token the user creates. Never ask for a password, API token or personal access token in the chat. If a step needs a token, tell the user where to put it themselves (an environment variable or their agent's settings).
- **Ask before changing the agent's configuration.** Commands like `claude mcp add` or `codex mcp add` change the user's setup. Show the command and run it only if they say so; otherwise let them run it.
- **Connections often need a restart.** Most agents load new MCP servers when a session starts. Say so, and offer to file the ticket you just wrote once they're back. Keep the Markdown in the reply so nothing is lost.
- **Commands change.** If a command below fails, check the tracker's official setup page (linked in each section) rather than guessing.

## Pick the route

| The team uses | Easiest route | Fallback |
|---|---|---|
| GitHub Issues | The `gh` CLI | GitHub's remote MCP server |
| Jira | Atlassian's remote MCP server | The `jira` CLI (ankitpokhrel/jira-cli) |
| Linear | Linear's remote MCP server | None needed |
| GitLab | The `glab` CLI | |
| Azure DevOps | The `az` CLI with the `azure-devops` extension | |
| Nothing yet | The `tickets/` folder (no connection needed) | Markdown |

If you can tell which one they use (a Jira key like `ENG-123` in their message, a GitHub remote, a Linear link), suggest that one. Otherwise ask with the options above.

## GitHub Issues

The `gh` CLI is the simplest and works in every agent that can run commands.

1. Install it: `brew install gh` on macOS, `winget install GitHub.cli` on Windows, or see [cli.github.com](https://cli.github.com) for Linux.
2. The user runs `gh auth login` and follows the browser prompt.
3. Check: `gh auth status`.

No restart needed. You can file the ticket right away with `gh issue create`.

Remote MCP alternative, for hosts without a shell: GitHub's server URL is `https://api.githubcopilot.com/mcp/`. Setup varies by host; see [GitHub's MCP setup docs](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp/set-up-the-github-mcp-server).

## Jira (Atlassian Rovo MCP server)

Server URL: `https://mcp.atlassian.com/v2/mcp`. Setup guide: [Atlassian's getting started page](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/getting-started-with-the-atlassian-remote-mcp-server/).

- **Claude Code:** `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp`, then the user runs `/mcp` inside Claude Code to sign in.
- **Codex:** `codex mcp add atlassian --url https://mcp.atlassian.com/v2/mcp`, then `codex mcp login atlassian`.
- **Cursor:** install the Atlassian plugin from Cursor's marketplace, or add the server URL in Cursor's MCP settings.
- **VS Code / GitHub Copilot:** search `@mcp Atlassian` in the Extensions view and install.
- **Claude apps (claude.ai, desktop, mobile):** add the Atlassian connector from Claude's connector settings.

Some Atlassian sites require an admin to allow the MCP server. If sign-in fails with a permissions error, tell the user their Jira admin needs to enable it.

CLI alternative: [jira-cli](https://github.com/ankitpokhrel/jira-cli). The user runs `jira init` and supplies an API token through its prompt, not through you.

## Linear (remote MCP server)

Server URL: `https://mcp.linear.app/mcp`. Setup guide: [linear.app/docs/mcp](https://linear.app/docs/mcp).

- **Claude Code:** `claude mcp add --transport http linear-server https://mcp.linear.app/mcp`, then `/mcp` inside Claude Code to sign in.
- **Codex:** `codex mcp add linear --url https://mcp.linear.app/mcp`, then `codex mcp login linear` if it doesn't prompt.
- **Cursor:** search for Linear on Cursor's MCP tools page.
- **Claude apps:** add the Linear connector from Claude's connector settings.

## GitLab

1. Install `glab`: `brew install glab`, or see [gitlab.com/gitlab-org/cli](https://gitlab.com/gitlab-org/cli).
2. The user runs `glab auth login`.

## Azure DevOps

1. Install the Azure CLI, then `az extension add --name azure-devops`.
2. The user runs `az login`.
3. Set defaults so commands know where to go: `az devops configure --defaults organization=https://dev.azure.com/ORG project="PROJECT"`.

## After connecting

1. Confirm the connection works with a read-only call: list projects or teams, or `gh issue list --limit 1`.
2. Offer to file the ticket you already wrote.
3. Offer to save the tracker and project with the first-run setup ([setup.md](setup.md)) so it isn't asked again.

## If they'd rather not connect anything

That's fine and fully supported. Offer the `tickets/` folder ([trackers.md](trackers.md#local-files-tickets-folder)) if they're in a repo and want tickets kept, or Markdown if they paste tickets elsewhere. Save the choice with setup so they aren't asked again.
