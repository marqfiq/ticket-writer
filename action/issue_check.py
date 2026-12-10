#!/usr/bin/env python3
"""
GitHub Action entry point: score the issue from the triggering event and keep a
single readiness comment and label up to date.

Reads inputs from INPUT_* environment variables (set in action.yml).
Set TICKET_WRITER_DRY_RUN=1 to print the API calls instead of making them.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills" / "ticket-writer" / "scripts"))

from check_ticket import Report, check, format_markdown  # noqa: E402

MARKER = "<!-- ticket-writer-check -->"
PROJECT_URL = "https://github.com/marqfiq/ticket-writer"
CHECKED_EVENTS = {"opened", "edited", "reopened", "labeled", "unlabeled"}


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def truthy(value: str) -> bool:
    return value.lower() in {"1", "true", "yes", "on"}


def log(msg: str) -> None:
    print(msg, flush=True)


def warn(msg: str) -> None:
    print(f"::warning::{msg}", flush=True)


class GitHub:
    def __init__(self, token: str, repo: str, dry_run: bool) -> None:
        self.token = token
        self.repo = repo
        self.dry_run = dry_run
        self.api = env("GITHUB_API_URL", "https://api.github.com").rstrip("/")

    def request(self, method: str, path: str, payload: Optional[dict] = None) -> Any:
        url = f"{self.api}{path}"
        if self.dry_run and method != "GET":
            log(f"[dry-run] {method} {url} {json.dumps(payload) if payload else ''}")
            return None
        if self.dry_run and method == "GET":
            return []
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "ticket-writer-action")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
            return json.loads(body) if body else None

    def find_comment(self, number: int) -> Optional[dict]:
        for page in range(1, 6):
            comments = self.request(
                "GET", f"/repos/{self.repo}/issues/{number}/comments?per_page=100&page={page}") or []
            for c in comments:
                if MARKER in (c.get("body") or ""):
                    return c
            if len(comments) < 100:
                break
        return None

    def upsert_comment(self, number: int, existing: Optional[dict], body: str) -> None:
        if existing:
            self.request("PATCH", f"/repos/{self.repo}/issues/comments/{existing['id']}", {"body": body})
        else:
            self.request("POST", f"/repos/{self.repo}/issues/{number}/comments", {"body": body})

    def add_label(self, number: int, label: str) -> None:
        self.request("POST", f"/repos/{self.repo}/issues/{number}/labels", {"labels": [label]})

    def remove_label(self, number: int, label: str) -> None:
        quoted = urllib.parse.quote(label, safe="")
        self.request("DELETE", f"/repos/{self.repo}/issues/{number}/labels/{quoted}")


def build_comment(report: Report, min_score: int, footer: bool) -> str:
    parts = [MARKER, format_markdown(report)]
    if report.score >= min_score and report.verdict != "blocked":
        parts.append("\nThis issue now passes the readiness check. Thanks for filling it in.")
    else:
        parts.append(
            "\nThese gaps tend to turn into questions once someone starts work. "
            "Editing the issue to cover them updates this comment.")
    parts.append(
        "\n<details><summary>How this is scored</summary>\n\n"
        "The score is a heuristic based on the sections a ready ticket usually has for its type "
        "(for a bug: steps to reproduce, expected and actual behavior; for a feature: why, "
        "acceptance criteria, decisions, edge cases). It can't judge whether the content is right, "
        "only whether it's there and specific.\n</details>")
    if footer:
        parts.append(
            f"\n<sub>Checked by [ticket-writer]({PROJECT_URL}). Using Claude Code, Codex, Cursor or "
            f"Copilot? The ticket-writer skill asks you the missing questions and writes the ticket "
            f"for you.</sub>")
    return "\n".join(parts)


def write_output(name: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def write_summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def main() -> int:
    event_path = env("GITHUB_EVENT_PATH")
    if not event_path or not Path(event_path).exists():
        log("No GitHub event payload found; nothing to check.")
        return 0
    event: Dict[str, Any] = json.loads(Path(event_path).read_text(encoding="utf-8"))
    issue = event.get("issue")
    action = event.get("action", "")
    if not issue:
        log("This event has no issue. Trigger the action on `issues` events.")
        return 0
    if "pull_request" in issue:
        log("Skipping pull request.")
        return 0
    if action and action not in CHECKED_EVENTS:
        log(f"Skipping issues.{action} event.")
        return 0

    labels: List[str] = [lb.get("name", "") for lb in issue.get("labels", [])]
    skip = {s.strip().lower() for s in env("INPUT_SKIP_LABELS").split(",") if s.strip()}
    label = env("INPUT_LABEL")
    hits = [lb for lb in labels if lb.lower() in skip]
    if hits:
        log(f"Skipping: issue has label(s) {', '.join(hits)}.")
        return 0
    if action in ("labeled", "unlabeled"):
        changed = (event.get("label") or {}).get("name", "")
        if changed == label:
            log("Label change made by this action; nothing to do.")
            return 0

    try:
        min_score = int(env("INPUT_MIN_SCORE", "70"))
    except ValueError:
        warn("min-score is not a number; using 70.")
        min_score = 70
    required = [s.strip() for s in env("INPUT_REQUIRED_SECTIONS").split(",") if s.strip()]
    mode = env("INPUT_COMMENT", "below-threshold").lower()
    footer = truthy(env("INPUT_FOOTER", "true"))
    dry_run = truthy(env("TICKET_WRITER_DRY_RUN"))

    report = check(issue.get("body") or "", title=issue.get("title") or "",
                   labels=[lb for lb in labels if lb != label], required=required)
    passing = report.score >= min_score and report.verdict != "blocked"
    number = int(issue["number"])

    log(f"Issue #{number}: {report.score}/100 ({report.verdict}), type {report.ticket_type}")
    write_output("score", str(report.score))
    write_output("verdict", report.verdict)
    write_output("type", report.ticket_type)
    write_summary(f"## Issue #{number}\n\n{format_markdown(report)}")

    repo = env("GITHUB_REPOSITORY")
    gh = GitHub(env("INPUT_GITHUB_TOKEN"), repo, dry_run)
    try:
        existing = gh.find_comment(number)
        should_comment = mode == "always" or (mode == "below-threshold" and not passing)
        if existing or should_comment:
            if mode != "never" or existing:
                gh.upsert_comment(number, existing, build_comment(report, min_score, footer))
        if label:
            if not passing and label not in labels:
                gh.add_label(number, label)
            elif passing and label in labels:
                gh.remove_label(number, label)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        if e.code in (401, 403, 404):
            warn(f"GitHub API returned {e.code}. Does the job have `permissions: issues: write`? {detail}")
        else:
            warn(f"GitHub API error {e.code}: {detail}")
    except urllib.error.URLError as e:
        warn(f"Could not reach the GitHub API: {e.reason}")

    if truthy(env("INPUT_FAIL_ON_LOW_SCORE")) and not passing:
        print(f"::error::Issue #{number} scored {report.score}, below the minimum of {min_score}.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
