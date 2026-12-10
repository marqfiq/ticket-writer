#!/usr/bin/env python3
"""
Measure how often the ticket-writer skill triggers, using Claude Code in headless mode.

Each query runs RUNS times. A should-trigger query passes when its trigger rate is
above 0.5; a should-not-trigger query passes when it is at or below 0.5.

Usage (from the repo root, with the skill installed for Claude Code):
    python3 evals/triggering/run_triggers.py evals/triggering/train_queries.json
    python3 evals/triggering/run_triggers.py evals/triggering/validation_queries.json --runs 3

These are real, billed model runs: 24 queries x 3 runs = 72 short sessions.
Each run stops after a couple of turns, since only the first tool calls matter.

For another agent, replace `triggered()` with whatever its logs or JSON output
expose about which skills were loaded.
"""
import argparse
import json
import subprocess
import sys

SKILL = "ticket-writer"


def triggered(query: str, max_turns: int) -> bool:
    """True if Claude Code called the Skill tool for ticket-writer during this run."""
    proc = subprocess.run(
        ["claude", "-p", query, "--output-format", "stream-json", "--verbose",
         "--max-turns", str(max_turns)],
        capture_output=True, text=True, timeout=300,
    )
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get("message") or {}
        for block in message.get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name = block.get("name", "")
            payload = json.dumps(block.get("input", {}))
            # Plugin installs may namespace the skill as "ticket-writer:ticket-writer".
            if name == "Skill" and SKILL in payload:
                return True
            # Some versions read SKILL.md directly instead of calling the Skill tool.
            if name == "Read" and f"{SKILL}/SKILL.md" in payload:
                return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("queries")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--max-turns", type=int, default=2)
    ap.add_argument("--threshold", type=float, default=0.5)
    args = ap.parse_args()

    with open(args.queries, encoding="utf-8") as fh:
        queries = json.load(fh)

    results, passed = [], 0
    for q in queries:
        hits = sum(triggered(q["query"], args.max_turns) for _ in range(args.runs))
        rate = hits / args.runs
        ok = rate > args.threshold if q["should_trigger"] else rate <= args.threshold
        passed += ok
        results.append({**q, "triggers": hits, "runs": args.runs, "trigger_rate": round(rate, 2), "pass": ok})
        mark = "pass" if ok else "FAIL"
        want = "should" if q["should_trigger"] else "should not"
        print(f"[{mark}] {rate:.2f} ({want} trigger) {q['query'][:70]!r}", file=sys.stderr)

    print(json.dumps({"passed": passed, "total": len(queries),
                      "pass_rate": round(passed / len(queries), 2), "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
