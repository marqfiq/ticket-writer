# Trackers

How to search for duplicates, create tickets and format content for each tracker. Tool names and flags change between versions, so always inspect the real tool schema or run `--help` before the first call. Never guess field IDs.

## Choosing the tracker

1. `tracker` in `.ticket-writer.yml`
2. What the user said ("put it in Linear")
3. What you can reach in this session: MCP tools first, then CLIs
4. Ask once
5. Fallback: Markdown in the chat, ready to paste. If the user wants tickets kept in the repo, use the local files tracker below.

Confirm the project, team or repository before creating. Never create in a guessed project.

## Field mapping

| Ticket part | Jira | Linear | GitHub | GitLab | Azure DevOps |
|---|---|---|---|---|---|
| Title | Summary | Title | Title | Title | Title |
| Body | Description | Description | Body | Description | Description (HTML) |
| Type | Issue type (Story, Bug, Task, Spike, Epic if the project has them) | Label, or the team's issue template | Label (`bug`, `enhancement`) or issue type if the org uses them | Label or issue type | Work item type (User Story, Bug, Task, Epic) |
| Acceptance criteria | In the description, or a custom field if the config names one | Description | Body | Description | Acceptance Criteria field when the process template has it |
| Parent | Parent / Epic link | Parent issue or project | Sub-issue parent or task list in the parent | Epic or parent | Parent link |
| Labels | Labels | Labels | Labels | Labels | Tags |

Leave priority, assignee, sprint, estimate and due date empty unless the user, the config or a verified team rule provides them.

## Jira

**MCP (for example the Atlassian Rovo MCP server):** look for tools named like `searchJiraIssuesUsingJql`, `createJiraIssue`, `editJiraIssue`, `getJiraIssue`, `getVisibleJiraProjects`. You may need a `cloudId` first (often from a tool like `getAccessibleAtlassianResources`).

Duplicate search JQL:

```
project = KEY AND statusCategory != Done AND text ~ "keyword1 keyword2" ORDER BY updated DESC
```

Check which issue types the project allows before creating. If `Story` or `Spike` does not exist, use the closest allowed type and tell the user.

**CLI (`jira` from ankitpokhrel/jira-cli):**

```bash
jira issue list -q 'project = KEY AND text ~ "keyword"' --plain
jira issue create -p KEY -t Story -s "Title" -b "$(cat draft.md)" --no-input
```

**Formatting:** many MCP tools accept Markdown and convert it. If the tool expects wiki markup, convert `## Heading` to `h2. Heading`, `- item` to `* item`, `` `code` `` to `{{code}}` and tables to `||header||` rows. If it expects ADF JSON, build ADF nodes rather than pasting Markdown into a text node. Remove the `<!-- ticket-writer -->` comment for Jira.

## Linear

**MCP (Linear's official server):** look for tools like `list_issues` or `search_issues`, `create_issue`, `update_issue`, `list_teams`, `list_issue_labels`. Linear needs a team; resolve its ID from `list_teams` if the config only gives a name or key.

**Formatting:** Markdown as written. Checkboxes render.

## GitHub Issues

**CLI:**

```bash
gh issue list --repo OWNER/REPO --state all --search "keyword1 keyword2" --limit 10
gh issue create --repo OWNER/REPO --title "Title" --body-file draft.md --label bug
gh issue edit 123 --repo OWNER/REPO --body-file draft.md
gh issue comment 123 --repo OWNER/REPO --body-file note.md
```

Only pass labels that exist in the repository (`gh label list`). If the repo uses issue forms, keep the template's section headings so the form-based automation still works.

**MCP (GitHub's server):** tools like `search_issues`, `create_issue`, `update_issue`.

**Formatting:** Markdown as written. The type comment is invisible when rendered and lets the ticket-writer GitHub Action recognize the ticket.

## GitLab

```bash
glab issue list --search "keyword" --all
glab issue create --title "Title" --description "$(cat draft.md)" --label "type::feature" --yes
```

Markdown as written.

## Azure DevOps

```bash
az boards query --wiql "SELECT [System.Id],[System.Title],[System.State] FROM workitems WHERE [System.TeamProject] = @project AND [System.Title] CONTAINS 'keyword'"
az boards work-item create --project PROJECT --type "User Story" --title "Title" \
  --description "<h2>Why</h2><p>...</p>" \
  --fields "Microsoft.VSTS.Common.AcceptanceCriteria=<ul><li>...</li></ul>"
```

Convert Markdown to HTML. Put acceptance criteria in the Acceptance Criteria field when the work item type has it and leave them out of the description to avoid duplication.

## Shortcut

Use the Shortcut MCP server or REST API if available. Story types are `feature`, `bug` and `chore`. Markdown as written.

## Local files (`tickets/` folder)

For teams with no tracker, or people who want tickets next to the code. Set by `tracker: files` in the config, or used when the user asks to "save it in the repo". Each ticket is one Markdown file with a short ID, and `tickets/README.md` is an index that is rebuilt on every change. Coding agents can read the folder directly, and the files show up in pull requests like any other change.

Use the bundled script so IDs and the index stay consistent:

```bash
S=<this-skill-dir>/scripts/local_tickets.py
python3 $S search csv export                     # duplicate check before drafting
python3 $S new --title "Add CSV export to reports" --type feature --body-file draft.md
python3 $S list                                  # open tickets
python3 $S set-status T-007 done
```

- `new` prints the new ID and path as JSON. Report both to the user.
- `--dir` changes the folder (config key `files.dir`, default `tickets`), and `--prefix` changes the ID prefix (`files.prefix`, default `T`).
- Pass the ticket body without front matter. The script adds the front matter (id, title, type, status, created, labels) and the `# Title` line.
- In refine mode, edit the ticket file directly and keep its front matter.
- Don't commit the files yourself unless the user asks. Tell them the files are ready to commit.

If you can't run scripts but can write files, follow the same layout by hand: `tickets/T-001-short-slug.md` with front matter, and add a row to `tickets/README.md`.

## No tracker

Output the full ticket as Markdown in a single code block with the title on the first line as `# Title`. This always works, and the ticket is just as complete.

After handing it over, if no config exists yet, make one offer per session (see "After the ticket" in SKILL.md): connect their tracker ([connect.md](connect.md)), save tickets to a `tickets/` folder, or keep using Markdown. Whatever they pick, offer to save it with setup so they aren't asked again.

## After creating

Report the key and URL returned by the tracker. If you created several tickets, list them in order with their relationships. If anything failed or a field was dropped, say exactly what.
