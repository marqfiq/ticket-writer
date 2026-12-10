#!/usr/bin/env python3
"""
Validate a skill folder against the Agent Skills spec (agentskills.io/specification)
and check that every file SKILL.md links to exists.

Usage: python3 scripts/validate_skill.py skills/ticket-writer
"""
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a '---' frontmatter block")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter block is not closed")
    block, body = text[4:end], text[end + 4:]
    fields, current, folding = {}, None, None
    for line in block.splitlines():
        if folding is not None:
            if line.startswith((" ", "\t")) or not line.strip():
                fields[folding] = (fields[folding] + " " + line.strip()).strip()
                continue
            folding = None
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            if current is None:
                raise ValueError(f"indented line outside a mapping: {line!r}")
            k, _, v = line.strip().partition(":")
            fields[current][k.strip()] = v.strip().strip('"\'')
            continue
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if v in (">", ">-", "|", "|-"):
            fields[k], folding, current = "", k, None
            continue
        if v == "":
            fields[k] = {}
            current = k
        else:
            quoted = v[:1] in ("'", '"')
            if not quoted and (": " in v or " #" in v):
                raise ValueError(f"field {k!r}: an unquoted value containing ': ' or ' #' is invalid YAML. "
                                 "Quote it or use a '>-' block scalar")
            fields[k] = v.strip('"\'')
            current = None
    return fields, body


def main(path: str) -> int:
    skill_dir = Path(path)
    skill_md = skill_dir / "SKILL.md"
    errors = []
    if not skill_md.exists():
        print(f"error: {skill_md} not found")
        return 1
    text = skill_md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as e:
        print(f"error: {e}")
        return 1

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name:
        errors.append("missing required field: name")
    elif len(name) > 64 or not NAME_RE.match(name):
        errors.append(f"invalid name {name!r}: lowercase letters, digits and single hyphens, max 64")
    elif name != skill_dir.resolve().name:
        errors.append(f"name {name!r} must match the folder name {skill_dir.resolve().name!r}")
    if not desc:
        errors.append("missing required field: description")
    elif len(desc) > 1024:
        errors.append(f"description is {len(desc)} characters; max is 1024")
    if "compatibility" in fm and not (1 <= len(fm["compatibility"]) <= 500):
        errors.append("compatibility must be 1 to 500 characters")
    if "metadata" in fm and not isinstance(fm["metadata"], dict):
        errors.append("metadata must be a mapping")
    known = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    for k in fm:
        if k not in known:
            errors.append(f"unknown frontmatter field: {k}")

    n_lines = body.count("\n")
    if n_lines > 500:
        errors.append(f"SKILL.md body is {n_lines} lines; keep it under 500")

    # Every relative link in SKILL.md and references must resolve.
    for md in [skill_md, *sorted((skill_dir / "references").glob("*.md"))]:
        content = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.DOTALL)
        for target in re.findall(r"\]\(([^)#\s]+)\)", content):
            if re.match(r"^[a-z]+:", target):
                continue
            if not (md.parent / target).exists():
                errors.append(f"{md.relative_to(skill_dir)} links to missing file: {target}")

    if errors:
        for e in errors:
            print(f"error: {e}")
        return 1
    print(f"ok: {name} ({len(desc)}-char description, {n_lines}-line body)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "skills/ticket-writer"))
