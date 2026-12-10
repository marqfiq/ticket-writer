#!/usr/bin/env python3
"""
check_ticket.py: a heuristic readiness checker for engineering tickets.

Scores a ticket written in Markdown (Jira, Linear, GitHub, GitLab or plain text
with Markdown-style headings) and lists concrete gaps: missing acceptance
criteria, vague language, unfilled placeholders, bugs without reproduction
steps, spikes without a timebox, and so on.

No dependencies. Python 3.10+.

Usage:
    python3 check_ticket.py ticket.md
    python3 check_ticket.py ticket.md --title "Add CSV export" --type feature
    cat ticket.md | python3 check_ticket.py - --format json
    python3 check_ticket.py ticket.md --min-score 80   # exit 1 if below

It is a heuristic. A high score means the ticket has the shape of a ready
ticket; it cannot tell whether the decisions in it are the right ones.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

VERSION = "1.0.0"

TICKET_TYPES = ("feature", "bug", "task", "spike", "epic")

# --------------------------------------------------------------------------
# Section names and their synonyms. Keys are canonical section ids.
# --------------------------------------------------------------------------
SECTION_ALIASES: Dict[str, Tuple[str, ...]] = {
    "why": (
        "why", "context", "background", "problem", "problem statement",
        "motivation", "user story", "rationale", "summary and user outcome",
        "user outcome", "the problem", "why is this needed",
        "is your feature request related to a problem",
        "is your feature request related to a problem please describe",
    ),
    "what": (
        "what", "proposal", "proposed solution", "solution", "requirements",
        "proposed change", "change", "details", "describe the solution you'd like",
        "describe the solution youd like", "feature description",
    ),
    "summary": ("summary", "description", "overview", "tldr", "tl dr", "describe the bug", "bug description"),
    "decisions": (
        "decisions", "decisions made", "decision log", "assumptions",
        "assumptions and decisions", "decisions and assumptions", "key decisions",
    ),
    "ac": (
        "acceptance criteria", "ac", "definition of done", "done when",
        "success criteria", "acceptance tests", "acceptance", "dod",
    ),
    "out_of_scope": (
        "out of scope", "non goals", "nongoals", "not in scope", "out-of-scope",
        "exclusions", "not included", "what this is not",
    ),
    "impl": (
        "implementation notes", "technical notes", "relevant context",
        "relevant code", "code pointers", "technical context", "dependencies",
        "dependencies or implementation considerations",
        "implementation considerations", "implementation", "technical details",
        "notes", "additional context", "context and links",
    ),
    "test": (
        "test plan", "testing", "testing guidance", "verification",
        "how to test", "qa", "qa notes", "testing notes", "tests",
    ),
    "open": (
        "open questions", "questions", "open questions not confirmed",
        "unknowns", "unresolved", "open items", "outstanding questions",
    ),
    "implementer": ("notes for the implementer", "notes for implementer", "for the implementer"),
    "repro": (
        "steps to reproduce", "reproduction steps", "repro steps",
        "reproduction", "repro", "how to reproduce", "to reproduce",
        "current behavior reproduction", "steps",
    ),
    "expected": ("expected behavior", "expected behaviour", "expected result", "expected", "expected outcome"),
    "actual": (
        "actual behavior", "actual behaviour", "actual result", "actual",
        "current behavior", "current behaviour", "observed behavior",
        "observed behaviour", "what happened",
    ),
    "env": (
        "environment", "env", "version", "versions", "system info",
        "platform", "affected versions", "browser",
    ),
    "impact": ("impact", "severity", "business impact", "who is affected", "priority and impact"),
    "question": ("question", "research question", "question to answer", "hypothesis", "the question"),
    "timebox": ("timebox", "time box", "time-box", "time limit"),
    "deliverable": ("deliverable", "deliverables", "output", "expected output", "outputs"),
    "approach": ("approach", "method", "proposed approach"),
    "goal": ("goal", "goals", "objective", "objectives", "outcome"),
    "why_now": ("why now",),
    "success": ("success measures", "success metrics", "metrics", "measures of success", "kpis"),
    "scope": ("scope", "child tickets", "slices", "milestones", "breakdown", "work breakdown", "stories"),
    "risks": ("risks", "risks and rollback", "rollback", "rollback plan", "risk"),
}

# Display names used in messages.
SECTION_NAMES = {
    "why": "Why", "what": "What", "summary": "Summary", "decisions": "Decisions",
    "ac": "Acceptance criteria", "out_of_scope": "Out of scope",
    "impl": "Implementation notes", "test": "Test plan", "open": "Open questions",
    "implementer": "Notes for the implementer", "repro": "Steps to reproduce",
    "expected": "Expected behavior", "actual": "Actual behavior",
    "env": "Environment", "impact": "Impact", "question": "Question",
    "timebox": "Timebox", "deliverable": "Deliverable", "approach": "Approach",
    "goal": "Goal", "why_now": "Why now", "success": "Success measures",
    "scope": "Scope", "risks": "Risks and rollback",
}

VAGUE_TERMS = (
    r"fast(er)?", r"quick(ly)?", r"slow(er)?", r"efficient(ly)?", r"performant",
    r"scalable", r"robust", r"intuitive(ly)?", r"user[- ]friendly", r"seamless(ly)?",
    r"easy", r"easily", r"simple", r"simply", r"clean(er)?", r"nice(r)?",
    r"better", r"improve[ds]?", r"optimi[sz]e[ds]?", r"appropriate(ly)?",
    r"proper(ly)?", r"correct(ly)?", r"as expected", r"works", r"working",
    r"work as expected", r"gracefully", r"reasonabl[ey]", r"sufficient(ly)?",
    r"adequate(ly)?", r"etc\.?", r"and so on", r"flexible", r"modern",
    r"smooth(ly)?", r"somehow", r"various", r"stuff", r"things",
)
VAGUE_RE = re.compile(r"(?<![\w-])(" + "|".join(VAGUE_TERMS) + r")(?![\w-])", re.IGNORECASE)

# Something measurable: a number, a quoted string, a code span, or a unit word.
MEASURABLE_RE = re.compile(
    r"\d|[\"'`].+?[\"'`]|\b(ms|seconds?|minutes?|hours?|days?|percent|p\d\d)\b",
    re.IGNORECASE,
)

EDGE_RE = re.compile(
    r"\b(error|errors|fail|fails|failed|failure|empty|invalid|limit|limits|exceed|exceeds|"
    r"denied|unauthori[sz]ed|forbidden|permission|permissions|timeout|times out|missing|"
    r"no results|zero|offline|retry|retries|duplicate|conflict|edge|over the|"
    r"not allowed|cannot|can't|without access|expired|deleted|removed|leaves|too large|"
    r"too many|too long|no rows|no data|no items|headers only|above|maximum|max|"
    r"rejects?|rejected|declined|unavailable|rate limit(ed)?|4\d\d|5\d\d)\b",
    re.IGNORECASE,
)

PLACEHOLDER_RE = re.compile(
    r"\bTBD\b|\bTODO\b|\bFIXME\b|\bXXX\b|\?{3,}|lorem ipsum|\[insert[^\]]*\]|\[placeholder[^\]]*\]",
    re.IGNORECASE,
)
ANGLE_RE = re.compile(r"<(?!!--)(?!/)([a-zA-Z][^<>\n]{0,60})>")
HTML_TAGS = {
    "br", "p", "ul", "ol", "li", "details", "summary", "img", "a", "b", "i",
    "u", "code", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "table", "tr",
    "td", "th", "thead", "tbody", "sub", "sup", "kbd", "div", "span", "hr",
    "em", "strong", "blockquote", "s", "del", "ins", "mark", "small", "picture",
    "source", "video", "input", "label", "dl", "dt", "dd",
}

GENERIC_TITLE_RE = re.compile(
    r"^(fix|update|change|improve|improvements?|bug|issue|feature|task|refactor|"
    r"cleanup|clean up|misc|todo|ticket|new feature|enhancement|problem|help|"
    r"question|request|feature request|bug report)"
    r"(\s+(it|this|that|bug|issue|stuff|things|needed|request))?[.!?]*$",
    re.IGNORECASE,
)

TYPE_COMMENT_RE = re.compile(r"<!--\s*ticket-writer:\s*type\s*=\s*([a-z]+)\s*-->", re.IGNORECASE)
TYPE_LINE_RE = re.compile(r"^\s*(?:\*\*)?(?:type|issue type)(?:\*\*)?\s*:\s*(?:\*\*)?\s*([a-zA-Z]+)", re.IGNORECASE | re.MULTILINE)
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
BOLD_HEADING_RE = re.compile(r"^\s{0,3}\*\*([^*]{2,60}?)\*\*\s*:?\s*$")
COLON_HEADING_RE = re.compile(r"^\s{0,3}([A-Za-z][A-Za-z /&'()-]{1,50}):\s*$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.*\S)")
GWT_RE = re.compile(r"^\s*(?:[-*+]\s+)?(?:\*\*)?(given|scenario)\b", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s{0,3}(```|~~~)")
NO_RESPONSE_RE = re.compile(r"^\s*_?no response_?\s*$", re.IGNORECASE)


# --------------------------------------------------------------------------
# Data structures
# --------------------------------------------------------------------------
@dataclass
class Finding:
    id: str
    severity: str  # "error" | "warning" | "info"
    message: str
    hint: str = ""


@dataclass
class Report:
    score: int
    verdict: str  # "ready" | "almost" | "not_ready" | "blocked"
    ticket_type: str
    type_source: str
    title: Optional[str]
    word_count: int
    sections_found: List[str]
    findings: List[Finding] = field(default_factory=list)
    passed: List[str] = field(default_factory=list)
    blocking_questions: int = 0
    version: str = VERSION

    def to_dict(self) -> dict:
        d = asdict(self)
        d["findings"] = [asdict(f) for f in self.findings]
        return d


@dataclass
class Section:
    key: Optional[str]
    heading: str
    lines: List[str]

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()

    @property
    def is_empty(self) -> bool:
        t = strip_noise(self.text)
        return not t or bool(NO_RESPONSE_RE.match(t))


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def normalize_heading(raw: str) -> str:
    s = raw.strip()
    s = re.sub(r"[*_`]", "", s)
    s = re.sub(r"\((required|optional|if any|if known|recommended)\)", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^[\W\d]+", "", s)  # leading emoji, numbering, punctuation
    s = s.lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[/:?.,!()\[\]]", " ", s)
    s = s.replace("'", "").replace("’", "")
    s = s.replace("-", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


_ALIAS_LOOKUP: List[Tuple[str, str]] = sorted(
    ((normalize_heading(alias), key) for key, aliases in SECTION_ALIASES.items() for alias in aliases),
    key=lambda pair: -len(pair[0]),
)


def classify_heading(raw: str) -> Optional[str]:
    norm = normalize_heading(raw)
    if not norm:
        return None
    for alias, key in _ALIAS_LOOKUP:
        if norm == alias:
            return key
    for alias, key in _ALIAS_LOOKUP:
        # "acceptance criteria for export" -> ac; require a word boundary.
        if (" " in alias or len(alias) >= 8) and (
                norm.startswith(alias + " ") or norm.endswith(" " + alias)):
            return key
    return None


def strip_noise(text: str) -> str:
    """Remove HTML comments and surrounding whitespace."""
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).strip()


def parse_sections(body: str) -> Tuple[Optional[str], List[Section]]:
    """Split a Markdown body into sections. Returns (h1_title, sections)."""
    h1_title: Optional[str] = None
    sections: List[Section] = [Section(key=None, heading="", lines=[])]
    in_fence = False
    seen_content = False

    for line in body.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            sections[-1].lines.append(line)
            continue
        if in_fence:
            sections[-1].lines.append(line)
            continue

        heading_text: Optional[str] = None
        level = 0
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            heading_text = m.group(2)
        else:
            m2 = BOLD_HEADING_RE.match(line) or COLON_HEADING_RE.match(line)
            if m2 and classify_heading(m2.group(1)):
                heading_text = m2.group(1)
                level = 3

        if heading_text is not None:
            key = classify_heading(heading_text)
            if level == 1 and key is None and h1_title is None and not seen_content:
                h1_title = re.sub(r"[*_`]", "", heading_text).strip()
                continue
            sections.append(Section(key=key, heading=heading_text.strip(), lines=[]))
            continue

        if line.strip() and not line.strip().startswith("<!--"):
            seen_content = True
        sections[-1].lines.append(line)

    return h1_title, sections


def first_by_key(sections: Sequence[Section]) -> Dict[str, Section]:
    found: Dict[str, Section] = {}
    for s in sections:
        if s.key and s.key not in found and not s.is_empty:
            found[s.key] = s
    return found


def list_items(text: str) -> List[str]:
    items: List[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = LIST_ITEM_RE.match(line)
        if m:
            items.append(m.group(1).strip())
    return items


def criteria_items(text: str) -> List[str]:
    """Acceptance criteria as individual items: list items, Given/When/Then blocks, or lines."""
    items = list_items(text)
    if items:
        return items
    lines = [ln.strip() for ln in strip_noise(text).splitlines() if ln.strip()]
    gwt_blocks: List[str] = []
    current: List[str] = []
    for ln in lines:
        if GWT_RE.match(ln) and current:
            gwt_blocks.append(" ".join(current))
            current = []
        current.append(ln)
    if current:
        gwt_blocks.append(" ".join(current))
    if any(GWT_RE.match(b) for b in gwt_blocks):
        return gwt_blocks
    return [ln for ln in lines if not ln.startswith("|---")]


def table_rows(text: str) -> List[str]:
    rows = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("|") and not re.match(r"^\|[\s:|-]+\|?$", s):
            rows.append(s)
    return rows[1:] if len(rows) > 1 else []  # drop header row


def words(text: str) -> List[str]:
    clean = strip_noise(text)
    clean = re.sub(r"```.*?```", " ", clean, flags=re.DOTALL)
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'_-]*", clean)


def remove_code(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", " ", text, flags=re.DOTALL)
    return re.sub(r"`[^`\n]*`", " ", text)


# --------------------------------------------------------------------------
# Type detection
# --------------------------------------------------------------------------
TYPE_SYNONYMS = {
    "feature": "feature", "story": "feature", "user story": "feature",
    "enhancement": "feature", "improvement": "feature", "request": "feature",
    "bug": "bug", "defect": "bug", "incident": "bug", "regression": "bug",
    "task": "task", "chore": "task", "tech debt": "task", "techdebt": "task",
    "maintenance": "task", "refactor": "task", "dependencies": "task",
    "spike": "spike", "research": "spike", "investigation": "spike",
    "epic": "epic", "initiative": "epic",
}


def normalize_type(value: str) -> Optional[str]:
    v = value.strip().lower().replace("_", " ").replace("-", " ")
    v = v.split(":")[-1].strip()  # "type: bug", "type::bug"
    return TYPE_SYNONYMS.get(v)


def detect_type(body: str, title: str, sections: Dict[str, Section],
                labels: Sequence[str]) -> Tuple[str, str]:
    m = TYPE_COMMENT_RE.search(body)
    if m and normalize_type(m.group(1)):
        return normalize_type(m.group(1)), "type comment"  # type: ignore[return-value]
    m = TYPE_LINE_RE.search(body)
    if m and normalize_type(m.group(1)):
        return normalize_type(m.group(1)), "type line"  # type: ignore[return-value]
    for label in labels:
        t = normalize_type(label)
        if t:
            return t, f"label '{label}'"

    t = (title or "").strip().lower()
    if {"repro", "expected", "actual"} & set(sections):
        return "bug", "sections"
    if "timebox" in sections or ("question" in sections and "deliverable" in sections):
        return "spike", "sections"
    if "goal" in sections and ("success" in sections or "scope" in sections):
        return "epic", "sections"
    if re.match(r"^(investigate|spike|research|explore|evaluate|assess)\b", t):
        return "spike", "title"
    if re.match(r"^(fix|hotfix)\b", t) or re.search(
        r"\b(crash(es|ing)?|broken|error|exception|regression|doesn't work|does not work|"
        r"not working|fails?|failing|500|404)\b", t):
        return "bug", "title"
    if re.match(r"^(upgrade|bump|remove|delete|migrate|refactor|clean ?up|rename|deprecate|"
                r"update dependenc|rotate|archive)\b", t):
        return "task", "title"
    if re.match(r"^epic\b", t):
        return "epic", "title"
    opening = (t + " " + strip_noise(body)[:300]).lower()
    if re.search(r"\b(can'?t|cannot|unable to|is broken|stopped working|not working|doesn'?t work|"
                 r"does not work|crash(es|ed)?|throws|exception|stack trace|regression)\b", opening):
        return "bug", "keywords"
    return "feature", "default"


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------
class Scorer:
    def __init__(self) -> None:
        self.earned = 0.0
        self.possible = 0.0
        self.findings: List[Finding] = []
        self.passed: List[str] = []

    def add(self, check_id: str, weight: float, fraction: float,
            finding: Optional[Finding] = None) -> None:
        self.possible += weight
        self.earned += weight * max(0.0, min(1.0, fraction))
        if finding:
            self.findings.append(finding)
        elif weight > 0:
            self.passed.append(check_id)

    def info(self, finding: Finding) -> None:
        self.findings.append(finding)


def check_title(sc: Scorer, title: Optional[str]) -> None:
    if not title:
        sc.add("title", 10, 0, Finding(
            "title", "error", "No title found.",
            "Pass --title, or start the ticket with '# <Verb> <specific change>'."))
        return
    t = title.strip()
    n_words = len(t.split())
    if GENERIC_TITLE_RE.match(t):
        sc.add("title", 10, 0.2, Finding(
            "title", "error", f"Title is too generic: \"{t}\".",
            "Name the specific change, e.g. 'Add weekly repeat option to retros'."))
    elif n_words < 3:
        sc.add("title", 10, 0.5, Finding(
            "title", "warning", f"Title is very short: \"{t}\".",
            "Use a verb plus the specific change so it reads clearly in a list of tickets."))
    elif len(t) > 100:
        sc.add("title", 10, 0.6, Finding(
            "title", "warning", f"Title is {len(t)} characters long.",
            "Keep titles under 80 characters; move detail into the body."))
    elif t.isupper():
        sc.add("title", 10, 0.7, Finding("title", "warning", "Title is all caps.", "Use sentence case."))
    else:
        sc.add("title", 10, 1)


def check_length(sc: Scorer, n_words: int) -> None:
    if n_words < 30:
        sc.add("length", 5, 0, Finding(
            "length", "error", f"Body has only {n_words} words.",
            "A ticket someone can start without asking questions almost always needs more context."))
    elif n_words < 60:
        sc.add("length", 5, 0.5, Finding(
            "length", "warning", f"Body is short ({n_words} words).",
            "Check that the why, the expected outcome and the edge cases are all covered."))
    elif n_words > 1500:
        sc.add("length", 5, 0.6, Finding(
            "length", "warning", f"Body is long ({n_words} words).",
            "Consider splitting, or moving background material to a linked doc."))
    else:
        sc.add("length", 5, 1)


def check_present(sc: Scorer, secs: Dict[str, Section], key: str, weight: float,
                  severity: str, hint: str, alternatives: Sequence[str] = (),
                  min_words: int = 1, intro: Optional[Section] = None) -> Optional[Section]:
    for k in (key, *alternatives):
        if k in secs:
            n = len(words(secs[k].text))
            if n < min_words:
                sc.add(key, weight, 0.5, Finding(
                    key, "warning", f"{SECTION_NAMES[key]} section is very thin ({n} words).", hint))
            else:
                sc.add(key, weight, 1)
            return secs[k]
    if key == "why" and intro is not None and len(words(intro.text)) >= 15:
        sc.add(key, weight, 0.5, Finding(
            key, "warning", "No explicit Why section; the opening paragraph may cover it.",
            "Add a '## Why' heading so readers and tools can find the reason quickly. " + hint))
        return intro
    sc.add(key, weight, 0, Finding(key, severity, f"Missing section: {SECTION_NAMES[key]}.", hint))
    return None


REGRESSION_PHRASE_RE = re.compile(
    r"\b(still|keeps?|continues? to|continue)\s+(work|works|working)\b", re.IGNORECASE)


def vague_hits(text: str) -> List[str]:
    text = REGRESSION_PHRASE_RE.sub(" ", remove_code(text))
    return [m.group(0) for m in VAGUE_RE.finditer(text)]


def check_acceptance(sc: Scorer, secs: Dict[str, Section], ticket_type: str,
                     weight: float, alternatives: Sequence[str] = ()) -> None:
    sec = None
    for k in ("ac", *alternatives):
        if k in secs:
            sec = secs[k]
            break
    if sec is None:
        sc.add("acceptance-criteria", weight, 0, Finding(
            "acceptance-criteria", "error", "No acceptance criteria found.",
            "Add '## Acceptance criteria' with 2 to 8 observable outcomes, including at least one "
            "failure or edge state."))
        if ticket_type == "feature":
            sc.possible += 5  # edge-case coverage can't be earned without criteria
        return

    items = criteria_items(sec.text)
    fraction = 1.0
    problems: List[Finding] = []

    if len(items) < 2 and ticket_type != "bug":
        fraction -= 0.4
        problems.append(Finding(
            "acceptance-criteria", "warning", f"Only {len(items)} acceptance criterion.",
            "Most tickets need 2 to 8. Cover the main path, a failure or edge state, and "
            "interaction with existing behavior."))
    if len(items) > 10:
        fraction -= 0.2
        problems.append(Finding(
            "acceptance-criteria", "warning", f"{len(items)} acceptance criteria.",
            "This is probably more than one ticket. Look for parts that could ship separately."))

    vague_items = []
    for it in items:
        hits = vague_hits(it)
        if hits and not MEASURABLE_RE.search(remove_code(it)):
            vague_items.append((it, hits))
    if items and vague_items:
        share = len(vague_items) / len(items)
        fraction -= 0.6 * share
        example, hits = vague_items[0]
        short = example if len(example) <= 90 else example[:87] + "..."
        problems.append(Finding(
            "acceptance-criteria", "warning",
            f"{len(vague_items)} of {len(items)} acceptance criteria use unmeasurable words "
            f"(e.g. \"{hits[0]}\" in: {short}).",
            "Replace with something observable: a number, a visible state, an exact message, "
            "or a test that passes."))

    sc.add("acceptance-criteria", weight, fraction, problems[0] if problems else None)
    for p in problems[1:]:
        sc.info(p)

    if ticket_type == "feature":
        if EDGE_RE.search(sec.text):
            sc.add("edge-cases", 5, 1)
        else:
            sc.add("edge-cases", 5, 0, Finding(
                "edge-cases", "warning", "Acceptance criteria don't cover any failure, empty, limit or "
                "permission state.",
                "Add at least one criterion for what happens when things go wrong or hit a limit."))


def check_placeholders(sc: Scorer, sections: Sequence[Section]) -> None:
    hits: List[str] = []
    for s in sections:
        if s.key == "open":
            continue
        text = remove_code(strip_noise(s.text))
        hits += [m.group(0) for m in PLACEHOLDER_RE.finditer(text)]
        for m in ANGLE_RE.finditer(text):
            inner = m.group(1).strip()
            first = re.split(r"[\s/>]", inner)[0].lower()
            if first in HTML_TAGS or inner.lower().startswith(("http", "mailto", "@")) or "@" in inner:
                continue
            hits.append(m.group(0))
    if hits:
        uniq = list(dict.fromkeys(hits))[:4]
        sc.add("placeholders", 10, 0, Finding(
            "placeholders", "error",
            f"Unfilled placeholders: {', '.join(uniq)}.",
            "Fill them in, or move the unknown into '## Open questions' so it's visible."))
    else:
        sc.add("placeholders", 10, 1)


def check_vague_body(sc: Scorer, sections: Sequence[Section]) -> None:
    hits: List[str] = []
    n_words = 0
    for s in sections:
        if s.key in ("ac", "open", "decisions", "out_of_scope"):
            continue
        hits += vague_hits(strip_noise(s.text))
        n_words += len(words(s.text))
    if len(hits) > 4 or (len(hits) >= 2 and len(hits) / max(n_words, 1) > 0.03):
        uniq = list(dict.fromkeys(h.lower() for h in hits))[:5]
        sc.add("vague-language", 5, 0.4, Finding(
            "vague-language", "warning",
            f"Vague wording appears {len(hits)} times ({', '.join(uniq)}).",
            "Say what specifically should be true. 'Loads in under 2 seconds on a 10k-row "
            "workspace' instead of 'loads fast'."))
    else:
        sc.add("vague-language", 5, 1)


def count_blocking(secs: Dict[str, Section]) -> int:
    if "open" not in secs:
        return 0
    items = list_items(secs["open"].text) or [
        ln for ln in secs["open"].text.splitlines() if ln.strip()]
    return sum(1 for it in items if re.search(r"\bblocking\b", it, re.IGNORECASE)
               and not re.search(r"\bnon[- ]?blocking\b", it, re.IGNORECASE))


def check_decisions(sc: Scorer, secs: Dict[str, Section], weight: float) -> None:
    if "decisions" in secs:
        sec = secs["decisions"]
        n = len(table_rows(sec.text)) or len(list_items(sec.text))
        if n == 0 and len(words(sec.text)) < 5:
            sc.add("decisions", weight, 0.5, Finding(
                "decisions", "warning", "Decisions section is empty.",
                "List each decision with its choice and who made it (requester, assumed, convention)."))
        else:
            sc.add("decisions", weight, 1)
    elif "open" in secs:
        sc.add("decisions", weight, 0.6, Finding(
            "decisions", "info", "Open questions are listed, but no decisions are recorded.",
            "Record the decisions already made in a '## Decisions' section so the implementer "
            "doesn't re-decide them."))
    else:
        sc.add("decisions", weight, 0, Finding(
            "decisions", "warning", "No decisions or open questions recorded.",
            "Most tickets leave product decisions open (existing data, permissions, failure "
            "states). Record them in '## Decisions' or the implementer will make them silently."))


def check_required(sc: Scorer, secs: Dict[str, Section], required: Sequence[str]) -> None:
    for name in required:
        key = classify_heading(name)
        present = (key in secs) if key else any(
            normalize_heading(s.heading) == normalize_heading(name) for s in secs.values())
        if present:
            sc.add(f"required:{name}", 5, 1)
        else:
            sc.add(f"required:{name}", 5, 0, Finding(
                "required-section", "error", f"Team-required section missing: {name}.",
                "Your team config requires this section."))


# --------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------
def check(body: str, title: Optional[str] = None, ticket_type: Optional[str] = None,
          labels: Sequence[str] = (), required: Sequence[str] = ()) -> Report:
    body = body.replace("\r\n", "\n")
    # Front matter (tickets saved by local_tickets.py): use its title and type, then drop it.
    if body.startswith("---\n"):
        end = body.find("\n---", 4)
        if end != -1:
            for line in body[4:end].splitlines():
                key, sep, value = line.partition(":")
                value = value.strip()
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    pass
                if sep and key.strip() == "title" and not title and isinstance(value, str):
                    title = value
                if sep and key.strip() == "type" and not ticket_type and isinstance(value, str) \
                        and normalize_type(value):
                    ticket_type = value
            body = body[end + 4:].lstrip("\n")
    h1, sections = parse_sections(body)
    title = (title or h1 or "").strip() or None
    if title is None:
        m = re.search(r"^\s*(?:\*\*)?title(?:\*\*)?\s*:\s*(.+)$", body, re.IGNORECASE | re.MULTILINE)
        if m:
            title = m.group(1).strip().strip("*").strip()
    if title is None and sections and sections[0].key is None:
        # Plain-text tickets: treat a short first line as the title.
        first = next((ln.strip() for ln in strip_noise(sections[0].text).splitlines() if ln.strip()), "")
        if first and len(first) <= 100 and not LIST_ITEM_RE.match(first) and not first.endswith((".", ":")):
            title = first
            sections[0].lines = sections[0].text.split(first, 1)[1].splitlines()
    secs = first_by_key(sections)

    if ticket_type:
        t = normalize_type(ticket_type)
        if not t:
            raise ValueError(f"Unknown ticket type '{ticket_type}'. Use one of: {', '.join(TICKET_TYPES)}")
        ttype, source = t, "argument"
    else:
        ttype, source = detect_type(body, title or "", secs, labels)

    n_words = len(words(body))
    sc = Scorer()
    check_title(sc, title)
    check_length(sc, n_words)
    check_placeholders(sc, sections)
    check_vague_body(sc, sections)

    why_hint = "Explain who has the problem and why it matters, in 2 to 4 sentences."
    intro = sections[0] if sections and sections[0].key is None and not sections[0].is_empty else None
    if ttype == "feature":
        check_present(sc, secs, "why", 10, "error", why_hint, alternatives=("summary", "what"),
                      min_words=8, intro=intro)
        check_acceptance(sc, secs, ttype, 20)
        check_decisions(sc, secs, 10)
        check_present(sc, secs, "out_of_scope", 5, "warning",
                      "List what is deliberately not included, especially options that were considered "
                      "and rejected.")
        check_present(sc, secs, "test", 5, "warning",
                      "Name the happy path, an edge case and the regression risk.",
                      alternatives=("implementer",))
    elif ttype == "bug":
        check_present(sc, secs, "summary", 5, "warning", "One or two sentences on what is broken and for whom.",
                      alternatives=("why", "actual"))
        repro = check_present(sc, secs, "repro", 15, "error",
                              "Add numbered steps someone else can follow to see the bug.")
        if repro is not None:
            steps = list_items(repro.text) or [ln for ln in repro.text.splitlines() if ln.strip()]
            if len(steps) < 2:
                sc.info(Finding("repro", "warning", "Steps to reproduce has fewer than 2 steps.",
                                "Write each action as its own numbered step."))
        check_present(sc, secs, "expected", 10, "error", "Say what should have happened.")
        check_present(sc, secs, "actual", 10, "error",
                      "Say what happened instead. Include the exact error message, with secrets removed.")
        check_present(sc, secs, "env", 5, "warning",
                      "Version, platform, browser or plan, and how often it happens.")
        check_acceptance(sc, secs, ttype, 10)
        check_present(sc, secs, "test", 5, "info",
                      "Name how to verify the fix and what to regression test.")
    elif ttype == "task":
        check_present(sc, secs, "why", 10, "error", why_hint, alternatives=("summary",),
                      min_words=6, intro=intro)
        check_present(sc, secs, "what", 5, "warning", "Describe the change and what must stay the same.",
                      alternatives=("summary", "scope"))
        check_acceptance(sc, secs, ttype, 20)
        check_present(sc, secs, "test", 5, "info", "Say how you'll prove behavior is unchanged.",
                      alternatives=("risks",))
    elif ttype == "spike":
        check_present(sc, secs, "question", 15, "error", "State the one question this spike answers.",
                      alternatives=("summary",))
        check_present(sc, secs, "why", 5, "warning", "Name the decision this informs and who makes it.")
        tb = check_present(sc, secs, "timebox", 15, "error",
                           "Add a timebox, e.g. '2 days'. Stop and report at the timebox.")
        if tb is not None and not re.search(r"\d|\b(one|two|three|half|a)\s+(day|week|hour|sprint)",
                                             tb.text, re.IGNORECASE):
            sc.info(Finding("timebox", "warning", "Timebox has no concrete duration.",
                            "Use a number of hours or days."))
        check_present(sc, secs, "deliverable", 15, "error",
                      "Say what the output is (recommendation doc, prototype, comparison) and where it goes.",
                      alternatives=("ac",))
        check_present(sc, secs, "out_of_scope", 5, "info", "Say what the spike will not do.")
    elif ttype == "epic":
        check_present(sc, secs, "goal", 15, "error", "State the outcome in one or two sentences.",
                      alternatives=("why", "summary"))
        check_present(sc, secs, "success", 15, "error", "How will we know it worked?",
                      alternatives=("ac",))
        scope = check_present(sc, secs, "scope", 10, "warning",
                              "List the slices, starting with the first one that delivers value alone.")
        if scope is not None and len(list_items(scope.text)) < 2:
            sc.info(Finding("scope", "warning", "Scope lists fewer than 2 slices.",
                            "An epic with one slice is probably a single ticket."))
        check_present(sc, secs, "out_of_scope", 5, "warning", "List what this epic deliberately excludes.")
        check_decisions(sc, secs, 5)

    if required:
        check_required(sc, secs, required)

    blocking = count_blocking(secs)
    score = int(round(100 * sc.earned / sc.possible)) if sc.possible else 0
    has_error = any(f.severity == "error" for f in sc.findings)
    if blocking:
        verdict = "blocked"
        sc.info(Finding("open-questions", "warning",
                        f"{blocking} blocking open question(s).",
                        "Answer these before work starts, or mark them non-blocking."))
    elif score >= 80 and not has_error:
        verdict = "ready"
    elif score >= 60:
        verdict = "almost"
    else:
        verdict = "not_ready"

    order = {"error": 0, "warning": 1, "info": 2}
    sc.findings.sort(key=lambda f: order.get(f.severity, 3))

    return Report(
        score=score, verdict=verdict, ticket_type=ttype, type_source=source,
        title=title, word_count=n_words,
        sections_found=[SECTION_NAMES.get(k, k) for k in secs],
        findings=sc.findings, passed=sc.passed, blocking_questions=blocking,
    )


VERDICT_LABEL = {
    "ready": "READY",
    "almost": "ALMOST READY",
    "not_ready": "NOT READY",
    "blocked": "BLOCKED BY OPEN QUESTIONS",
}
SEVERITY_MARK = {"error": "x", "warning": "!", "info": "i"}


def format_text(r: Report) -> str:
    out = [f"Ticket readiness: {r.score}/100  {VERDICT_LABEL[r.verdict]}",
           f"Type: {r.ticket_type} (from {r.type_source})   Words: {r.word_count}"]
    if r.title:
        out.append(f"Title: {r.title}")
    if r.findings:
        out.append("")
        for f in r.findings:
            out.append(f"  {SEVERITY_MARK[f.severity]} [{f.id}] {f.message}")
            if f.hint:
                out.append(f"      {f.hint}")
    if r.passed:
        out.append("")
        out.append("Passed: " + ", ".join(dict.fromkeys(r.passed)))
    return "\n".join(out)


def format_markdown(r: Report) -> str:
    icon = {"ready": "✅", "almost": "\U0001F7E1", "not_ready": "\U0001F534", "blocked": "⛔"}[r.verdict]
    out = [f"### {icon} Ticket readiness: {r.score}/100 ({VERDICT_LABEL[r.verdict].lower()})",
           f"Detected type: **{r.ticket_type}**", ""]
    if r.findings:
        sev_icon = {"error": "\U0001F534", "warning": "\U0001F7E1", "info": "ℹ️"}
        for f in r.findings:
            line = f"- {sev_icon[f.severity]} **{f.message}**"
            if f.hint:
                line += f" {f.hint}"
            out.append(line)
    else:
        out.append("No gaps found.")
    return "\n".join(out)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(
        prog="check_ticket.py",
        description="Score an engineering ticket for readiness and list concrete gaps.")
    p.add_argument("file", nargs="?", default="-", help="Markdown file, or - for stdin (default)")
    p.add_argument("--title", help="Ticket title, if not the first '# ' heading")
    p.add_argument("--type", dest="ticket_type", help="feature | bug | task | spike | epic")
    p.add_argument("--labels", default="", help="Comma-separated labels, used for type detection")
    p.add_argument("--require", default="", help="Comma-separated extra required section names")
    p.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    p.add_argument("--min-score", type=int, help="Exit with status 1 if the score is below this")
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = p.parse_args(argv)

    try:
        if args.file == "-":
            body = sys.stdin.read()
        else:
            with open(args.file, encoding="utf-8") as fh:
                body = fh.read()
    except OSError as e:
        print(f"check_ticket.py: cannot read {args.file}: {e}", file=sys.stderr)
        return 2

    labels = [x.strip() for x in args.labels.split(",") if x.strip()]
    required = [x.strip() for x in args.require.split(",") if x.strip()]
    try:
        report = check(body, title=args.title, ticket_type=args.ticket_type,
                       labels=labels, required=required)
    except ValueError as e:
        print(f"check_ticket.py: {e}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    elif args.format == "markdown":
        print(format_markdown(report))
    else:
        print(format_text(report))

    if args.min_score is not None and report.score < args.min_score:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
