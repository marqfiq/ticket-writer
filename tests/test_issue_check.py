"""Tests for the GitHub Action entry point, using a fake API."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "action"))

import issue_check  # noqa: E402

GOOD = (ROOT / "examples" / "02-bug-duplicate-emails" / "ticket.md").read_text()


class FakeGitHub:
    def __init__(self, comments=None):
        self.comments = comments or []
        self.calls = []

    def request(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if method == "GET":
            return self.comments
        return {}


class ActionTest(unittest.TestCase):
    def run_action(self, issue, action="opened", comments=None, **inputs):
        tmp = tempfile.mkdtemp()
        event = Path(tmp, "event.json")
        event.write_text(json.dumps({"action": action, "issue": issue}))
        out = Path(tmp, "out.txt")
        env = {
            "GITHUB_EVENT_PATH": str(event), "GITHUB_REPOSITORY": "acme/app",
            "GITHUB_OUTPUT": str(out), "INPUT_MIN_SCORE": "70",
            "INPUT_COMMENT": "below-threshold", "INPUT_LABEL": "needs-detail",
            "INPUT_SKIP_LABELS": "question,duplicate", "INPUT_FOOTER": "true",
            "INPUT_GITHUB_TOKEN": "x",
        }
        env.update({f"INPUT_{k.upper()}": v for k, v in inputs.items()})
        fake = FakeGitHub(comments)
        with mock.patch.dict(os.environ, env, clear=False), \
                mock.patch.object(issue_check.GitHub, "request", side_effect=fake.request), \
                redirect_stdout(io.StringIO()):
            code = issue_check.main()
        outputs = dict(line.split("=", 1) for line in out.read_text().splitlines()) if out.exists() else {}
        return code, fake.calls, outputs

    def issue(self, title, body, labels=()):
        return {"number": 7, "title": title, "body": body, "labels": [{"name": n} for n in labels]}

    def test_weak_issue_gets_comment_and_label(self):
        code, calls, outputs = self.run_action(self.issue("Fix bug", "export broken pls fix"))
        self.assertEqual(code, 0)
        methods = [(m, p) for m, p, _ in calls]
        self.assertIn(("POST", "/repos/acme/app/issues/7/comments"), methods)
        self.assertIn(("POST", "/repos/acme/app/issues/7/labels"), methods)
        body = [p for m, path, p in calls if path.endswith("/comments") and m == "POST"][0]["body"]
        self.assertIn(issue_check.MARKER, body)
        self.assertIn("Checked by", body)
        self.assertEqual(outputs["verdict"], "not_ready")

    def test_good_issue_no_comment(self):
        _, calls, outputs = self.run_action(self.issue("Fix duplicate invoice emails when retried", GOOD))
        self.assertEqual([m for m, _, _ in calls], ["GET"])
        self.assertEqual(outputs["verdict"], "ready")

    def test_good_issue_updates_old_comment_and_removes_label(self):
        old = [{"id": 99, "body": issue_check.MARKER + " old"}]
        _, calls, _ = self.run_action(
            self.issue("Fix duplicate invoice emails when retried", GOOD, labels=["needs-detail"]),
            action="edited", comments=old)
        methods = [(m, p) for m, p, _ in calls]
        self.assertIn(("PATCH", "/repos/acme/app/issues/comments/99"), methods)
        self.assertIn(("DELETE", "/repos/acme/app/issues/7/labels/needs-detail"), methods)

    def test_skip_labels(self):
        _, calls, _ = self.run_action(self.issue("Fix bug", "x", labels=["question"]))
        self.assertEqual(calls, [])

    def test_pull_requests_skipped(self):
        issue = self.issue("Fix bug", "x")
        issue["pull_request"] = {}
        _, calls, _ = self.run_action(issue)
        self.assertEqual(calls, [])

    def test_fail_on_low_score(self):
        code, _, _ = self.run_action(self.issue("Fix bug", "x"), fail_on_low_score="true")
        self.assertEqual(code, 1)

    def test_comment_never(self):
        _, calls, _ = self.run_action(self.issue("Fix bug", "x"), comment="never")
        self.assertFalse(any(p.endswith("/comments") and m == "POST" for m, p, _ in calls))

    def test_no_footer(self):
        _, calls, _ = self.run_action(self.issue("Fix bug", "x"), footer="false")
        body = [p for m, path, p in calls if path.endswith("/comments") and m == "POST"][0]["body"]
        self.assertNotIn("Checked by", body)


if __name__ == "__main__":
    unittest.main()
