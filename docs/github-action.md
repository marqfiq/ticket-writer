# GitHub Action

`marqfiq/ticket-writer@v1` scores new and edited issues with the same checker the skill uses, then keeps one comment and one label up to date on each issue.

## Setup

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
```

The job needs `issues: write` to comment and label. No checkout step is required. The action runs on the runner's built-in Python 3 and installs nothing.

## Inputs

| Input | Default | Description |
|---|---|---|
| `min-score` | `70` | Issues below this get a comment and the label |
| `comment` | `below-threshold` | `below-threshold`, `always` or `never`. An existing comment is always kept current, so it never shows a stale score. |
| `label` | `needs-detail` | Added below the threshold, removed once the issue passes. Empty string disables labeling. |
| `skip-labels` | `question,duplicate,invalid,wontfix,discussion` | Issues with any of these labels are not checked |
| `required-sections` | | Comma-separated section names every issue must have, e.g. `Acceptance criteria,Test plan` |
| `fail-on-low-score` | `false` | Fail the job below the threshold, for teams that gate on it |
| `footer` | `true` | Show the one-line "Checked by ticket-writer" footer |
| `github-token` | `${{ github.token }}` | Token for comments and labels |

## Outputs

| Output | Example |
|---|---|
| `score` | `64` |
| `verdict` | `ready`, `almost`, `not_ready` or `blocked` |
| `type` | `feature`, `bug`, `task`, `spike` or `epic` |

Use them in later steps, for example to route `not_ready` bugs to a triage project.

## How the type is detected

In order: a `<!-- ticket-writer: type=... -->` comment in the body, a `Type:` line, the issue's labels (`bug`, `enhancement`, `type::bug` and similar), section headings, then the title ("Fix ...", "Investigate ...", "Upgrade ..."). Features are the default.

## Works well with issue forms

The checker recognizes common section names and their synonyms ("Describe the bug", "Steps to reproduce", "Expected behavior", "Acceptance criteria", "Done when" and more), and treats GitHub's `_No response_` as empty. If your issue forms use those headings, the score reflects what reporters actually filled in.

## Trying it without a repo

```bash
GITHUB_EVENT_PATH=event.json GITHUB_REPOSITORY=you/repo TICKET_WRITER_DRY_RUN=1 \
INPUT_MIN_SCORE=70 INPUT_COMMENT=below-threshold INPUT_LABEL=needs-detail \
python3 action/issue_check.py
```

`TICKET_WRITER_DRY_RUN=1` prints the API calls instead of making them.
