# Contributing

Thanks for helping. The most valuable contributions are real cases where the skill did the wrong thing.

## Reporting a bad question or a missed decision

Open an issue with:

1. The prompt you gave (remove anything private).
2. What the skill asked or wrote.
3. What it should have asked or written instead, and why.

If you can, turn it into an eval case under `evals/` (see [evals/README.md](evals/README.md)). A failing case is the fastest way to get a fix merged.

## Changing the skill

- Keep `SKILL.md` under 500 lines. Put detail in `references/` and link to it from `SKILL.md`.
- Keep instructions agent-neutral. If something only works in one agent, say so and give a fallback.
- Run `python3 scripts/validate_skill.py skills/ticket-writer` before opening a PR.
- If you change behavior, add or update an eval that shows the change.

## Changing the checker or the Action

- No third-party dependencies. Python 3.10+ standard library only, so it runs anywhere the skill does.
- Add tests in `tests/`. Run them with `python3 -m unittest discover -s tests`.
- Every example ticket must still score 90 or more. CI enforces this.

## Writing style for docs and tickets

Plain, specific sentences. Say what something does. Avoid marketing language.

## Code of conduct

Be kind and assume good intent. Maintainers may remove comments or contributors that make the project unwelcoming. This project follows the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
