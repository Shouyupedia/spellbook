#!/usr/bin/env python3
"""Lint Markdown prose against Google developer documentation style rules.

Usage:
    python lint_docs.py PATH [PATH ...] [--json] [--strict] [--ignore-rules IDS]

YAML frontmatter, fenced code blocks, inline code, and link destinations are
skipped. Each finding names the rule, the matched text, and the preferred wording.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

RULES = [
    {
        "id": "GDG-001",
        "name": "Filler adverbs",
        "severity": "WARNING",
        "regex": r"\b(simply|just|easily|easy|obviously|of course|clearly|very simple|a breeze|quickly)\b",
        "guidance": "Use a direct imperative or a measurable estimate of the work.",
    },
    {
        "id": "GDG-002",
        "name": "Hype",
        "severity": "WARNING",
        "regex": r"\b(robust|powerful|blazing[- ]fast|cutting-edge|industry-leading|ultra-fast|ultra-secure|seamless(?:ly)?|magic|super easy|best-in-class|world-class)\b",
        "guidance": "State a specification, number, or concrete capability.",
    },
    {
        "id": "GDG-010",
        "name": "Terminology: allowlist and denylist",
        "severity": "ERROR",
        "regex": r"\b(whitelist(?:ed|ing|s)?|blacklist(?:ed|ing|s)?)\b",
        "guidance": "Use 'allowlist' and 'denylist', or describe the allow and block behavior directly.",
    },
    {
        "id": "GDG-011",
        "name": "Terminology: primary and replica",
        "severity": "WARNING",
        "regex": r"\b(master|slave)\b",
        "guidance": "Use the technical relationship that fits the context, such as 'primary' / 'replica', 'main' / 'worker', or 'leader' / 'follower'. Preserve exact external identifiers in code font.",
    },
    {
        "id": "GDG-012",
        "name": "Terminology: other",
        "severity": "ERROR",
        "regex": r"\b(sanity check|dummy (?:data|value|values)|grandfathered|man-hours|manpower|tribal knowledge)\b",
        "guidance": "Choose the precise term for the context: 'smoke test', 'sample value', 'placeholder', 'legacy', 'person-hours', or 'institutional knowledge'.",
    },
    {
        "id": "GDG-020",
        "name": "Time-bound words",
        "severity": "WARNING",
        "regex": r"\b(currently|at present|as of now|at this time|in the future|soon|upcoming|recently|newly)\b",
        "guidance": "Describe stable behavior in present tense. State the version or date when timing carries meaning.",
    },
    {
        "id": "GDG-030",
        "name": "Link text",
        "severity": "ERROR",
        "regex": r"\[(click here|here|link|this link|this page|this doc|this document|read more|learn more|more info|more)\]\([^)]+\)",
        "guidance": "Use the title or subject of the destination as the link text.",
        # This rule matches the whole link, so it reads the line with destinations kept.
        "keep_link_destinations": True,
    },
    {
        "id": "GDG-040",
        "name": "Word list: cannot",
        "severity": "WARNING",
        "regex": r"\bcan not\b(?! only\b)",
        "guidance": "Write 'cannot' as one word.",
    },
    {
        "id": "GDG-041",
        "name": "Word list: Latin abbreviations",
        "severity": "WARNING",
        "regex": r"(?<![\w.])(e\.g\.|i\.e\.|etc\.|vs\.)(?!\w)",
        "guidance": "Use 'for example', 'such as', 'that is', a complete list, or 'versus', according to the meaning.",
    },
    {
        "id": "GDG-042",
        "name": "Word list: and/or",
        "severity": "WARNING",
        "regex": r"\band/or\b",
        "guidance": "Write 'or', or state the inclusive choices as 'A, B, or both'.",
    },
    {
        "id": "GDG-043",
        "name": "Word list: filename",
        "severity": "WARNING",
        "regex": r"\bfile name\b",
        "guidance": "Write 'filename' as one word.",
    },
]

BACKTICK_RUN = re.compile(r"`+")
# An opening backtick fence has no backtick after the marker; "```code``` text" is inline code.
FENCE_OPEN = re.compile(r"^(\s*)(`{3,}(?!.*`)|~{3,})")
# A closing fence has nothing after the marker; "```python" inside a block is content.
FENCE_CLOSE = re.compile(r"^\s*(`{3,}|~{3,})\s*$")
BLOCKQUOTE = re.compile(r"^\s*(?:> ?)+")
# Four or more leading spaces make an indented code line, where "# text" is a comment.
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*$")
# A list marker with the spaces after it, in group 2.
LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])( +)")


def strip_inline_code(line: str) -> str:
    """Replace each inline code span with a space.

    A span ends at the next backtick run as long as the run that opened it, so
    ``a ` b`` is one span.
    """
    runs = list(BACKTICK_RUN.finditer(line))
    kept: List[str] = []
    position = 0
    opener = 0
    while opener < len(runs):
        width = len(runs[opener].group())
        closer = next((k for k in range(opener + 1, len(runs)) if len(runs[k].group()) == width), None)
        if closer is None:
            opener += 1
            continue
        kept.append(line[position:runs[opener].start()])
        kept.append(" ")
        position = runs[closer].end()
        opener = closer + 1
    kept.append(line[position:])
    return "".join(kept)


def strip_link_destinations(line: str) -> str:
    """Replace each inline link destination, "](...)", with "]()".

    Parentheses inside a destination nest, so "](a(b(c)))" is one destination.
    An unclosed destination is left as it is.
    """
    kept: List[str] = []
    position = 0
    start = line.find("](")
    while start != -1:
        depth = 0
        end = -1
        for index in range(start + 1, len(line)):
            if line[index] == "(":
                depth += 1
            elif line[index] == ")":
                depth -= 1
                if depth == 0:
                    end = index
                    break
        if end == -1:
            break
        kept.append(line[position:start])
        kept.append("]()")
        position = end + 1
        start = line.find("](", position)
    kept.append(line[position:])
    return "".join(kept)


def frontmatter_length(lines: List[str]) -> int:
    """Return how many leading lines belong to YAML frontmatter, or 0 without one."""
    if lines and lines[0].rstrip() == "---":
        for index in range(1, len(lines)):
            if lines[index].rstrip() in ("---", "..."):
                return index + 1
    return 0


def check_heading(line: str, line_num: int, ignored: Set[str]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    match = HEADING.match(line)
    if not match:
        return issues

    heading_text = match.group(2).strip()

    if "GDG-061" not in ignored and heading_text.endswith((".", ":", ";", "!")):
        issues.append({
            "rule_id": "GDG-061",
            "rule_name": "Heading punctuation",
            "severity": "WARNING",
            "line_number": line_num,
            "matched_text": heading_text,
            "guidance": "Use a short heading that ends with its final word. A genuine reader question can end with a question mark.",
        })

    return issues


def path_error(path: Path, rule_name: str, guidance: str) -> Dict[str, Any]:
    return {
        "rule_id": "GDG-ERR",
        "rule_name": rule_name,
        "severity": "ERROR",
        "file": str(path),
        "line_number": 0,
        "matched_text": "",
        "guidance": guidance,
    }


def lint_file(path: Path, ignored: Set[str]) -> List[Dict[str, Any]]:
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [path_error(path, "File read", f"Provide a readable path. The file operation returned: {exc}")]
    except UnicodeDecodeError as exc:
        return [path_error(path, "File encoding", f"Save the file as UTF-8. The decoder returned: {exc}")]

    issues: List[Dict[str, Any]] = []
    lines = content.splitlines()
    for line_num, line in prose_lines(lines, frontmatter_length(lines)):
        for issue in check_heading(line, line_num, ignored):
            issue["file"] = str(path)
            issues.append(issue)
        issues.extend(check_prose(strip_inline_code(line), line_num, path, ignored))

    return issues


def prose_lines(lines: List[str], skip: int) -> List[Tuple[int, str]]:
    """Return the numbered lines outside frontmatter and fenced code.

    A fence marker opens a fence when it is indented at most three columns past
    the content of the list item it sits in, or past the margin outside a list.
    Deeper, it is a line of indented code, and the lines after it stay prose.
    """
    kept: List[Tuple[int, str]] = []
    fence_char = ""
    fence_len = 0
    # Content columns of the open list items, innermost last.
    items: List[int] = []

    for line_num, line in enumerate(lines, start=1):
        if line_num <= skip:
            continue
        # A fence can sit inside a blockquote, behind its "> " markers.
        unquoted = BLOCKQUOTE.sub("", line).expandtabs(4)
        if fence_char:
            closing = FENCE_CLOSE.match(unquoted)
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_len:
                fence_char, fence_len = "", 0
            continue
        if not unquoted.strip():
            continue
        indent = len(unquoted) - len(unquoted.lstrip())
        # A line that starts left of an item's content is outside that item.
        while items and indent < items[-1]:
            items.pop()
        margin = items[-1] if items else 0
        opening = FENCE_OPEN.match(unquoted)
        if opening and indent - margin <= 3:
            fence_char, fence_len = opening.group(2)[0], len(opening.group(2))
            continue
        item = LIST_ITEM.match(unquoted)
        if item and indent - margin <= 3:
            # Content starts after the marker and its spaces; five or more spaces
            # start indented code one column after the marker instead.
            spaces = len(item.group(2))
            items.append(item.end() if spaces <= 4 else item.end() - spaces + 1)
        kept.append((line_num, line))
    return kept


def check_prose(with_destinations: str, line_num: int, path: Path, ignored: Set[str]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    # A link destination is an address, not wording the writer can change.
    prose = strip_link_destinations(with_destinations)
    for rule in RULES:
        if rule["id"] in ignored:
            continue
        text = with_destinations if rule.get("keep_link_destinations") else prose
        for match in re.finditer(rule["regex"], text, re.IGNORECASE):
            issues.append({
                "rule_id": rule["id"],
                "rule_name": rule["name"],
                "severity": rule["severity"],
                "file": str(path),
                "line_number": line_num,
                "matched_text": match.group(0),
                "guidance": rule["guidance"],
            })
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Lint Markdown prose against Google developer documentation style rules.")
    parser.add_argument("paths", nargs="+", help="Markdown files or directories")
    parser.add_argument("--json", action="store_true", help="Print results as JSON")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 on warnings as well as errors")
    parser.add_argument("--ignore-rules", default="", help="Comma-separated rule IDs to skip")
    args = parser.parse_args()

    ignored = {r.strip() for r in args.ignore_rules.split(",") if r.strip()}

    files: List[Path] = []
    issues: List[Dict[str, Any]] = []
    for raw in args.paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".md"))
        elif path.is_file() and path.suffix.lower() == ".md":
            files.append(path)
        elif path.is_file():
            issues.append(path_error(path, "Path", "Pass a Markdown (.md) file or a directory."))
        else:
            issues.append(path_error(path, "Path", "The path does not exist. Check it for typos."))

    if not files and not issues:
        print("No Markdown files found." if not args.json else json.dumps({"scanned_files": 0, "total_issues": 0, "errors": 0, "warnings": 0, "issues": []}))
        sys.exit(0)

    for file in files:
        issues.extend(lint_file(file, ignored))

    errors = sum(1 for i in issues if i["severity"] == "ERROR")
    warnings = sum(1 for i in issues if i["severity"] == "WARNING")

    if args.json:
        print(json.dumps({"scanned_files": len(files), "total_issues": len(issues), "errors": errors, "warnings": warnings, "issues": issues}, indent=2))
    else:
        print(f"Checked {len(files)} Markdown file(s).")
        for issue in issues:
            badge = "ERROR  " if issue["severity"] == "ERROR" else "WARNING"
            print(f"\n{badge} {issue['file']}:{issue['line_number']} [{issue['rule_id']} {issue['rule_name']}]")
            print(f"  Match:    {issue['matched_text']}")
            print(f"  Guidance: {issue['guidance']}")
        print(f"\n{errors} error(s), {warnings} warning(s).")

    if errors or (args.strict and warnings):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
