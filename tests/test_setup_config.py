"""Tests for skills/ticket-writer/scripts/setup_config.py."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "ticket-writer" / "scripts"))

import setup_config as sc  # noqa: E402

try:
    import yaml  # optional: only used to prove the output is valid YAML
except ImportError:  # pragma: no cover
    yaml = None


def git_repo(remote: str = None) -> Path:
    d = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    if remote:
        subprocess.run(["git", "remote", "add", "origin", remote], cwd=d, check=True)
    return d


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = sc.main(list(args))
    return code, out.getvalue(), err.getvalue()


class ParseRemoteTest(unittest.TestCase):
    def test_github_ssh_and_https(self):
        for url in ("git@github.com:acme/web.git", "https://github.com/acme/web", "ssh://git@github.com/acme/web.git"):
            with self.subTest(url=url):
                r = sc.parse_remote(url)
                self.assertEqual(r["tracker_hint"], "github")
                self.assertEqual(r["github"]["repo"], "acme/web")

    def test_gitlab_nested_groups(self):
        r = sc.parse_remote("git@gitlab.example.com:platform/team/api.git")
        self.assertEqual(r["tracker_hint"], "gitlab")
        self.assertEqual(r["gitlab"]["project"], "platform/team/api")

    def test_azure_devops(self):
        r = sc.parse_remote("https://acme@dev.azure.com/acme/Payments/_git/payments-api")
        self.assertEqual(r["tracker_hint"], "azure-devops")
        self.assertEqual(r["azure-devops"], {"organization": "https://dev.azure.com/acme", "project": "Payments"})
        r = sc.parse_remote("git@ssh.dev.azure.com:v3/acme/Payments/payments-api")
        self.assertEqual(r["azure-devops"]["project"], "Payments")

    def test_bitbucket_suggests_jira(self):
        self.assertEqual(sc.parse_remote("git@bitbucket.org:acme/web.git")["tracker_hint"], "jira")

    def test_unknown(self):
        self.assertIsNone(sc.parse_remote("not a url")["tracker_hint"])


class DetectTest(unittest.TestCase):
    def test_detect_in_github_repo(self):
        repo = git_repo("git@github.com:acme/web.git")
        (repo / ".ticket-writer.yml").write_text("tracker: github\n")
        with mock.patch.object(sc.shutil, "which", side_effect=lambda n: "/usr/bin/gh" if n == "gh" else None), \
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tempfile.mkdtemp()}):
            d = sc.detect(repo)
        self.assertEqual(Path(d["repo_root"]).resolve(), repo.resolve())
        self.assertTrue(d["existing_config"]["repo"].endswith(".ticket-writer.yml"))
        self.assertIsNone(d["existing_config"]["user"])
        self.assertEqual(d["suggestions"][0]["tracker"], "github")
        self.assertIn("gh CLI", d["suggestions"][0]["reason"])
        self.assertEqual(len(d["suggestions"]), 1)

    def test_detect_outside_repo(self):
        with mock.patch.object(sc.shutil, "which", side_effect=lambda n: "/x" if n == "jira" else None):
            d = sc.detect(Path(tempfile.mkdtemp()))
        self.assertIsNone(d["repo_root"])
        self.assertEqual(d["suggestions"], [{"tracker": "jira", "reason": "jira CLI installed"}])

    def test_detect_cli_json(self):
        code, out, _ = run("--cwd", str(git_repo()), "detect")
        self.assertEqual(code, 0)
        self.assertIn("clis", json.loads(out))


class WriteTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        patcher = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self.home})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_repo_config_round_trip(self):
        repo = git_repo()
        code, out, err = run("--cwd", str(repo), "write", "--scope", "repo",
                             "--set", "tracker=jira", "--set", "jira.site=acme.atlassian.net",
                             "--set", "jira.project=ENG", "--set", "jira.issue_types.spike=Research",
                             "--set", "max_questions=3", "--set", "labels=ticket-writer, triage",
                             "--set", "estimate=false")
        self.assertEqual(code, 0, err)
        text = (repo / ".ticket-writer.yml").read_text()
        self.assertTrue(text.startswith("# ticket-writer settings"))
        if yaml:
            data = yaml.safe_load(text)
            self.assertEqual(data["jira"], {"site": "acme.atlassian.net", "project": "ENG",
                                            "issue_types": {"spike": "Research"}})
            self.assertEqual(data["max_questions"], 3)
            self.assertEqual(data["labels"], ["ticket-writer", "triage"])
            self.assertIs(data["estimate"], False)

    def test_user_config_path(self):
        code, _, err = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "user",
                           "--set", "tracker=linear", "--set", "linear.team=ENG")
        self.assertEqual(code, 0, err)
        self.assertTrue((Path(self.home) / "ticket-writer" / "config.yml").exists())

    def test_no_overwrite_without_force(self):
        repo = git_repo()
        args = ["--cwd", str(repo), "write", "--scope", "repo", "--set", "tracker=github"]
        self.assertEqual(run(*args)[0], 0)
        code, _, err = run(*args)
        self.assertEqual(code, 3)
        self.assertIn("already exists", err)
        self.assertEqual(run(*args, "--force")[0], 0)

    def test_existing_alternate_repo_config_blocks_write(self):
        repo = git_repo()
        (repo / ".github").mkdir()
        (repo / ".github" / "ticket-writer.yml").write_text("tracker: github\n")
        code, _, err = run("--cwd", str(repo), "write", "--scope", "repo", "--set", "tracker=github")
        self.assertEqual(code, 3)
        self.assertIn(".github", err)

    def test_repo_scope_outside_repo(self):
        code, _, err = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "repo", "--set", "tracker=github")
        self.assertEqual(code, 2)
        self.assertIn("--scope user", err)

    def test_dry_run_writes_nothing(self):
        code, out, _ = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "user",
                           "--set", "tracker=markdown", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("Would write", out)
        self.assertFalse((Path(self.home) / "ticket-writer" / "config.yml").exists())

    def test_validation_errors(self):
        bad = [
            ["--set", "tracker=trello"],
            ["--set", "max_questions=many"],
            ["--set", "max_questions=20"],
            ["--set", "default_mode=fast"],
            ["--set", "jira.colour=blue"],
            ["--set", "tracker=jira"],          # missing jira.project
            ["--set", "tracker=linear"],        # missing linear.team
            ["--set", "noequals"],
        ]
        for extra in bad:
            with self.subTest(args=extra):
                code, _, _ = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "user", *extra)
                self.assertEqual(code, 2)

    def test_files_tracker(self):
        code, out, err = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "user", "--dry-run",
                             "--set", "tracker=files", "--set", "files.dir=docs/tickets", "--set", "files.prefix=WEB")
        self.assertEqual(code, 0, err)
        self.assertIn('tracker: "files"', out)
        self.assertIn('dir: "docs/tickets"', out)

    def test_values_are_quoted_safely(self):
        code, out, _ = run("--cwd", tempfile.mkdtemp(), "write", "--scope", "user", "--dry-run",
                           "--set", "tracker=linear", "--set", "linear.team=Eng: Core #1")
        self.assertEqual(code, 0)
        self.assertIn('team: "Eng: Core #1"', out)


if __name__ == "__main__":
    unittest.main()
