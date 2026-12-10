#!/usr/bin/env python3
"""
setup_config.py: first-run helper for the ticket-writer skill.

  detect  Print what can be learned without asking: the repo's git remote and
          which tracker it suggests, which tracker CLIs are installed, and any
          config files that already exist. Output is JSON.

  write   Write a config file from --set key=value pairs, either for this repo
          (.ticket-writer.yml, shared with the team) or for the current user
          (~/.config/ticket-writer/config.yml, personal defaults).

No dependencies. Python 3.10+.

Examples:
  python3 setup_config.py detect
  python3 setup_config.py write --scope repo --set tracker=jira \\
      --set jira.site=acme.atlassian.net --set jira.project=ENG --set max_questions=3
  python3 setup_config.py write --scope user --set tracker=linear --set linear.team=ENG --dry-run

MCP tools (Jira, Linear and GitHub servers) can't be seen from a script; the
agent adds what it knows about its own tools to this script's findings.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TRACKERS = ("jira", "linear", "github", "gitlab", "azure-devops", "shortcut", "files", "markdown")
REPO_CONFIG_NAMES = (".ticket-writer.yml", ".ticket-writer.yaml", ".github/ticket-writer.yml")
CLIS = {"gh": "github", "glab": "gitlab", "jira": "jira", "az": "azure-devops", "linear": "linear"}

# Keys the writer accepts. Nested keys use dots, e.g. jira.project.
TOP_LEVEL = {
    "tracker": str, "labels": list, "max_questions": int, "default_mode": str,
    "refine_output": str, "language": str, "conventions": list, "estimate": bool,
    "min_score": int,
}
NESTED = {
    "jira": {"site", "project", "acceptance_criteria_field"},
    "jira.issue_types": {"feature", "bug", "task", "spike", "epic"},
    "linear": {"team"},
    "github": {"repo"},
    "gitlab": {"project"},
    "azure-devops": {"organization", "project"},
    "shortcut": {"workspace"},
    "files": {"dir", "prefix"},
}
CHOICES = {
    "tracker": TRACKERS,
    "default_mode": ("single", "quick"),
    "refine_output": ("edit", "comment"),
}

HEADER = (
    "# ticket-writer settings. Written by the first-run setup; edit freely.\n"
    "# Every key is optional. Reference: "
    "https://github.com/marqfiq/ticket-writer/blob/main/skills/ticket-writer/references/config.md\n"
)


# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
def user_config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "ticket-writer" / "config.yml"


def run_git(args: List[str], cwd: Path) -> Optional[str]:
    try:
        out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None


def repo_root(cwd: Path) -> Optional[Path]:
    top = run_git(["rev-parse", "--show-toplevel"], cwd)
    return Path(top) if top else None


# --------------------------------------------------------------------------
# Remote parsing
# --------------------------------------------------------------------------
def parse_remote(url: str) -> Dict[str, Any]:
    """Turn a git remote URL into host, path and a tracker hint."""
    url = url.strip()
    m = re.match(r"^(?:[\w.-]+@)?([\w.-]+):(?!//)(.+)$", url)  # scp-like: git@host:path
    if m and not url.startswith(("http://", "https://", "ssh://", "git://")):
        host, path = m.group(1), m.group(2)
    else:
        m = re.match(r"^[a-z+]+://(?:[^@/]+@)?([^/:]+)(?::\d+)?/(.+)$", url)
        if not m:
            return {"url": url, "host": None, "path": None, "tracker_hint": None}
        host, path = m.group(1), m.group(2)
    path = re.sub(r"\.git$", "", path.strip("/"))
    host = host.lower()
    info: Dict[str, Any] = {"url": url, "host": host, "path": path, "tracker_hint": None}

    if host.endswith("github.com") or host == "github.com":
        info["tracker_hint"] = "github"
        info["github"] = {"repo": "/".join(path.split("/")[-2:])}
    elif "gitlab" in host:
        info["tracker_hint"] = "gitlab"
        info["gitlab"] = {"project": path}
    elif host in ("dev.azure.com", "ssh.dev.azure.com") or host.endswith("visualstudio.com"):
        parts = [p for p in path.split("/") if p and p not in ("_git", "v3")]
        info["tracker_hint"] = "azure-devops"
        if host.endswith("visualstudio.com"):
            org = host.split(".")[0]
            project = parts[0] if parts else None
        else:
            org = parts[0] if parts else None
            project = parts[1] if len(parts) > 1 else None
        info["azure-devops"] = {
            "organization": f"https://dev.azure.com/{org}" if org else None,
            "project": project,
        }
    elif "bitbucket" in host:
        # Bitbucket teams usually track work in Jira.
        info["tracker_hint"] = "jira"
        info["note"] = "Bitbucket remote; teams on Bitbucket usually track work in Jira."
    return info


# --------------------------------------------------------------------------
# detect
# --------------------------------------------------------------------------
def detect(cwd: Path) -> Dict[str, Any]:
    root = repo_root(cwd)
    result: Dict[str, Any] = {
        "repo_root": str(root) if root else None,
        "remote": None,
        "clis": {name: bool(shutil.which(name)) for name in CLIS},
        "existing_config": {"repo": None, "user": None},
        "suggestions": [],
    }
    if root:
        for name in REPO_CONFIG_NAMES:
            if (root / name).exists():
                result["existing_config"]["repo"] = str(root / name)
                break
        url = run_git(["remote", "get-url", "origin"], root)
        if url:
            result["remote"] = parse_remote(url)
    up = user_config_path()
    if up.exists():
        result["existing_config"]["user"] = str(up)

    # Ranked suggestions: the remote's own tracker first, then installed CLIs.
    seen = set()
    hint = (result["remote"] or {}).get("tracker_hint")
    if hint:
        reason = "git remote host"
        if hint == "github" and result["clis"]["gh"]:
            reason += " and the gh CLI is installed"
        result["suggestions"].append({"tracker": hint, "reason": reason})
        seen.add(hint)
    for cli, tracker in CLIS.items():
        if result["clis"][cli] and tracker not in seen:
            result["suggestions"].append({"tracker": tracker, "reason": f"{cli} CLI installed"})
            seen.add(tracker)
    return result


# --------------------------------------------------------------------------
# write
# --------------------------------------------------------------------------
def coerce(key: str, raw: str, kind: type) -> Any:
    if kind is bool:
        if raw.lower() in ("true", "yes", "1", "on"):
            return True
        if raw.lower() in ("false", "no", "0", "off"):
            return False
        raise ValueError(f"{key} must be true or false")
    if kind is int:
        if not re.fullmatch(r"\d+", raw):
            raise ValueError(f"{key} must be a whole number")
        return int(raw)
    if kind is list:
        return [x.strip() for x in raw.split(",") if x.strip()]
    return raw


def build_config(pairs: List[str]) -> Dict[str, Any]:
    cfg: Dict[str, Any] = {}
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"expected key=value, got {pair!r}")
        key, raw = (s.strip() for s in pair.split("=", 1))
        if key in TOP_LEVEL:
            value = coerce(key, raw, TOP_LEVEL[key])
            if key in CHOICES and value not in CHOICES[key]:
                raise ValueError(f"{key} must be one of: {', '.join(CHOICES[key])}")
            if key == "max_questions" and not 0 <= value <= 8:
                raise ValueError("max_questions must be between 0 and 8")
            cfg[key] = value
            continue
        section, _, leaf = key.rpartition(".")
        if section not in NESTED or leaf not in NESTED[section]:
            raise ValueError(f"unknown key {key!r}. See references/config.md for the keys")
        node = cfg
        for part in section.split("."):
            node = node.setdefault(part, {})
        node[leaf] = raw
    if "tracker" in cfg and cfg["tracker"] not in ("markdown",):
        needs = {"jira": "jira.project", "linear": "linear.team"}.get(cfg["tracker"])
        if needs:
            section, leaf = needs.split(".")
            if leaf not in cfg.get(section, {}):
                raise ValueError(f"tracker {cfg['tracker']} needs {needs}")
    return cfg


def to_yaml(data: Dict[str, Any], indent: int = 0) -> str:
    """Emit a small, safe YAML subset. Strings are double-quoted JSON strings, which YAML accepts."""
    lines = []
    pad = "  " * indent
    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"{pad}{key}:")
            lines.append(to_yaml(value, indent + 1))
        elif isinstance(value, bool):
            lines.append(f"{pad}{key}: {'true' if value else 'false'}")
        elif isinstance(value, int):
            lines.append(f"{pad}{key}: {value}")
        elif isinstance(value, list):
            lines.append(f"{pad}{key}: [{', '.join(json.dumps(v) for v in value)}]")
        else:
            lines.append(f"{pad}{key}: {json.dumps(value)}")
    return "\n".join(lines)


def write(scope: str, pairs: List[str], cwd: Path, force: bool, dry_run: bool) -> Tuple[int, str]:
    cfg = build_config(pairs)
    if not cfg:
        return 2, "Nothing to write. Pass at least one --set key=value."
    if scope == "repo":
        root = repo_root(cwd)
        if not root:
            return 2, "Not inside a git repository. Use --scope user for personal settings."
        target = root / ".ticket-writer.yml"
        others = [root / n for n in REPO_CONFIG_NAMES[1:] if (root / n).exists()]
        if others and not force:
            return 3, f"A config already exists at {others[0]}. Edit it, or pass --force to write a new one."
    else:
        target = user_config_path()
    if target.exists() and not force:
        return 3, f"{target} already exists. Edit it, or pass --force to replace it."
    text = HEADER + "\n" + to_yaml(cfg) + "\n"
    if dry_run:
        return 0, f"Would write {target}:\n\n{text}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return 0, f"Wrote {target}:\n\n{text}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="setup_config.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect", help="Print what can be detected, as JSON")
    w = sub.add_parser("write", help="Write a config file")
    w.add_argument("--scope", choices=("repo", "user"), required=True)
    w.add_argument("--set", dest="pairs", action="append", default=[], metavar="KEY=VALUE")
    w.add_argument("--force", action="store_true", help="Replace an existing config")
    w.add_argument("--dry-run", action="store_true", help="Print the file instead of writing it")
    ap.add_argument("--cwd", default=".", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    cwd = Path(args.cwd).resolve()

    if args.cmd == "detect":
        print(json.dumps(detect(cwd), indent=2))
        return 0
    try:
        code, msg = write(args.scope, args.pairs, cwd, args.force, args.dry_run)
    except ValueError as e:
        print(f"setup_config.py: {e}", file=sys.stderr)
        return 2
    print(msg, file=sys.stdout if code == 0 else sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
